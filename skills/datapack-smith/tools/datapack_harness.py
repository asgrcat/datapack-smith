#!/usr/bin/env python3
"""Datapack Smith profile and validation harness.

The standard library is sufficient. Network access is used only by ``fetch`` and
commands that call it. Minecraft itself remains the authority for Brigadier and
codec validation; this tool deliberately reports when a check is only static.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Iterable


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
VERSIONS_DIR = REPOSITORY_ROOT / "docs" / "versions"
SNAPSHOTS_DIR = REPOSITORY_ROOT / "docs" / "snapshots"
PROFILE_SCHEMA_PATH = VERSIONS_DIR / "profile.schema.json"
PROJECT_SCHEMA_PATH = REPOSITORY_ROOT / "schemas" / "datapack-project.schema.json"
VERSION_PATH = REPOSITORY_ROOT / "VERSION"
VERSION_MANIFEST_URL = (
    "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
)
RESOURCE_LOCATION_SCAN = re.compile(r"(?<![#A-Za-z0-9_.-])([a-z0-9_.-]+:[a-z0-9/._-]+)")
PATH_PART = re.compile(r"^[a-z0-9/._-]+$")
FUNCTION_REFERENCE = re.compile(
    r"(?:^|\s)(?:function|schedule\s+function)\s+"
    r"(#?[a-z0-9_.-]+:[a-z0-9/._-]+)(?=\s|$)"
)
ERROR_LOG_PATTERNS = (
    "couldn't load",
    "couldn't parse",
    "failed to load",
    "failed to parse",
    "unknown function",
    "error loading",
    "error parsing",
    "exception loading",
    "not a json",
    "syntax error",
    "errors in currently selected datapacks",
    "failed to validate datapack",
    "failed to execute reload",
    "failed to reload",
)
ENABLED_PACK_ID = "file/pack-under-test"
ENABLED_LIST_PATTERN = re.compile(
    r"\bdata pack(?:\(s\)|s)? enabled:",
    re.IGNORECASE,
)
RELOAD_STARTED_PATTERN = re.compile(r"\bReloading!\s*$", re.IGNORECASE | re.MULTILINE)
RELOAD_COMPLETED_PATTERN = re.compile(
    r"\bLoaded\s+\d+\s+advancements\b",
    re.IGNORECASE,
)
MAX_MINOR_VERSION = 0x7FFFFFFF
REPORT_PROVENANCE_FILE = ".datapack-harness-report.json"
JSON_PARAMETER_FAMILIES = (
    "item",
    "dimension/worldgen",
    "enchantment",
    "variant",
    "predicate",
    "advancement",
    "loot_table",
    "recipe",
    "item_modifier",
)
JSON_PARAMETER_BULLET = re.compile(
    r"^- (?:\*\*)?"
    r"(item|dimension/worldgen|enchantment|variant|predicate|advancement|"
    r"loot_table|recipe|item_modifier)"
    r"(?:\*\*)?:\s+(.+)$"
)


class HarnessError(RuntimeError):
    """Expected command-line failure."""


class ServerTestError(HarnessError):
    """Server-test failure with the collected disposable-server log."""

    def __init__(self, message: str, log: str) -> None:
        super().__init__(message)
        self.log = append_harness_error(log, message)


def append_harness_error(log: str, message: str) -> str:
    separator = "" if not log or log.endswith("\n") else "\n"
    return f"{log}{separator}[HARNESS] ERROR: {message}\n"


def load_profile_schema() -> dict[str, Any]:
    try:
        return json.loads(PROFILE_SCHEMA_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise HarnessError(f"missing schema: {PROFILE_SCHEMA_PATH}") from error
    except json.JSONDecodeError as error:
        raise HarnessError(f"{PROFILE_SCHEMA_PATH}: invalid JSON: {error}") from error


PROFILE_SCHEMA = load_profile_schema()
PROFILE_REQUIRED = set(PROFILE_SCHEMA["required"])
COMPATIBILITY_CLASSES = set(
    PROFILE_SCHEMA["properties"]["compatibility"]["enum"]
)
COMPATIBILITY_TAGS = set(
    PROFILE_SCHEMA["properties"]["compatibility_tags"]["items"]["enum"]
)


def load_project_schema() -> dict[str, Any]:
    try:
        return json.loads(PROJECT_SCHEMA_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise HarnessError(f"missing schema: {PROJECT_SCHEMA_PATH}") from error
    except json.JSONDecodeError as error:
        raise HarnessError(f"{PROJECT_SCHEMA_PATH}: invalid JSON: {error}") from error


def load_harness_version() -> str:
    try:
        version = VERSION_PATH.read_text(encoding="utf-8").strip()
    except FileNotFoundError as error:
        raise HarnessError(f"missing harness version: {VERSION_PATH}") from error
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise HarnessError(f"{VERSION_PATH}: expected semantic version")
    return version


def installed_git_commit() -> str | None:
    if not (REPOSITORY_ROOT / ".git").exists():
        return None
    try:
        completed = subprocess.run(
            ["git", "-C", str(REPOSITORY_ROOT), "rev-parse", "HEAD"],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError:
        return None
    commit = completed.stdout.strip()
    if completed.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", commit):
        return commit
    return None


PROJECT_SCHEMA = load_project_schema()
PROJECT_REQUIRED = set(PROJECT_SCHEMA["required"])
PROJECT_ALLOWED = set(PROJECT_SCHEMA["properties"])
VALIDATION_LEVELS = tuple(
    PROJECT_SCHEMA["properties"]["validation_level"]["enum"]
)
HARNESS_VERSION = load_harness_version()


def parse_scalar(raw: str) -> Any:
    value = raw.strip()
    if value == "null":
        return None
    if value.startswith(('"', "[", "{")):
        try:
            return json.loads(value)
        except json.JSONDecodeError as error:
            raise HarnessError(f"invalid front matter value {value!r}: {error}") from error
    return value


def read_profile(path: Path) -> dict[str, Any]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---":
        raise HarnessError(f"{path}: front matter must start with ---")
    try:
        end = lines.index("---", 1)
    except ValueError as error:
        raise HarnessError(f"{path}: front matter is not closed") from error

    profile: dict[str, Any] = {}
    for number, line in enumerate(lines[1:end], start=2):
        if not line.strip():
            continue
        if ":" not in line:
            raise HarnessError(f"{path}:{number}: expected key: value")
        key, raw = line.split(":", 1)
        key = key.strip()
        if key in profile:
            raise HarnessError(f"{path}:{number}: duplicate field {key}")
        profile[key] = parse_scalar(raw)
    profile["_path"] = path
    return profile


def extract_ai_rules(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    rules: list[str] = []
    active = False
    for line in lines:
        if line == "## AI 生成規則":
            active = True
            continue
        if active and line.startswith("## "):
            break
        if active and line.startswith("- "):
            rules.append(line[2:].strip())
        elif active and line.strip() and not line.startswith("#"):
            rules.append(line.strip())
    return rules


def extract_markdown_section(path: Path, heading: str) -> str | None:
    lines = path.read_text(encoding="utf-8").splitlines()
    matches = [index for index, line in enumerate(lines) if line == heading]
    if len(matches) != 1:
        return None
    start = matches[0] + 1
    end = next(
        (
            index
            for index in range(start, len(lines))
            if lines[index].startswith("## ")
        ),
        len(lines),
    )
    return "\n".join(lines[start:end]).strip()


def extract_json_parameter_changes(path: Path) -> list[tuple[str, str]]:
    section = extract_markdown_section(path, "## JSONパラメータ差分")
    if section is None:
        return []
    changes: list[tuple[str, str]] = []
    for line in section.splitlines():
        match = JSON_PARAMETER_BULLET.fullmatch(line)
        if match:
            changes.append((match.group(1), match.group(2).strip()))
    return changes


def profile_files() -> list[Path]:
    paths: list[Path] = []
    for directory in (VERSIONS_DIR, SNAPSHOTS_DIR):
        if not directory.is_dir():
            continue
        paths.extend(
            path
            for path in directory.glob("*.md")
            if path.name not in {"catalog.md", "index.md", "log.md"}
        )
    return sorted(paths)


def load_profiles() -> dict[str, dict[str, Any]]:
    profiles: dict[str, dict[str, Any]] = {}
    for path in profile_files():
        profile = read_profile(path)
        version_value = profile.get("version")
        version = (
            version_value
            if isinstance(version_value, str)
            else f"<invalid:{path.name}>"
        )
        if version in profiles:
            raise HarnessError(f"duplicate profile version: {version}")
        profiles[version] = profile
    return profiles


def validate_profile(
    profile: dict[str, Any],
    profiles: dict[str, dict[str, Any]],
) -> list[str]:
    path = Path(profile["_path"])
    errors: list[str] = []
    public = set(profile) - {"_path"}
    missing = PROFILE_REQUIRED - public
    if missing:
        errors.append(f"{path}: missing fields: {', '.join(sorted(missing))}")
    # OKF allows additional producer-defined metadata. Validate the Minecraft
    # contract below without discarding or rejecting unknown OKF extensions.
    if not isinstance(profile.get("type"), str) or not profile["type"].strip():
        errors.append(f"{path}: type must be a non-empty OKF concept type")

    version = profile.get("version")
    version_pattern = PROFILE_SCHEMA["properties"]["version"]["pattern"]
    if not isinstance(version, str) or not re.fullmatch(version_pattern, version):
        errors.append(f"{path}: invalid version")
    elif path.stem != version:
        errors.append(f"{path}: filename and version differ")
    channel = profile.get("channel", "release")
    if channel not in {"release", "snapshot"}:
        errors.append(f"{path}: invalid channel")
    snapshot_for = profile.get("snapshot_for")
    is_snapshot_path = path.parent == SNAPSHOTS_DIR
    if is_snapshot_path:
        if channel != "snapshot":
            errors.append(
                f"{path}: development profile must set channel: snapshot"
            )
        if not isinstance(snapshot_for, str):
            errors.append(f"{path}: development profile must set snapshot_for")
        if isinstance(version, str) and not re.search(
            r"(?:-snapshot-|-pre-|-rc-)[1-9][0-9]*$",
            version,
        ):
            errors.append(
                f"{path}: development profile version must use "
                "-snapshot-N, -pre-N or -rc-N"
            )
    else:
        if channel != "release":
            errors.append(f"{path}: release profile channel must be release")
        if snapshot_for is not None:
            errors.append(f"{path}: release profile must not set snapshot_for")
    if profile.get("edition") != "java":
        errors.append(f"{path}: edition must be java")
    directory_schema = profile.get("directory_schema")
    if not isinstance(directory_schema, str) or directory_schema not in {
        "plural",
        "singular",
    }:
        errors.append(f"{path}: invalid directory_schema")
    compatibility = profile.get("compatibility")
    if (
        not isinstance(compatibility, str)
        or compatibility not in COMPATIBILITY_CLASSES
    ):
        errors.append(f"{path}: invalid compatibility class")

    tags = profile.get("compatibility_tags", [])
    if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
        errors.append(f"{path}: compatibility_tags must be a string array")
    else:
        invalid_tags = set(tags) - COMPATIBILITY_TAGS
        if invalid_tags:
            errors.append(
                f"{path}: invalid compatibility_tags: "
                f"{', '.join(sorted(invalid_tags))}"
            )
        if len(tags) != len(set(tags)):
            errors.append(f"{path}: compatibility_tags contains duplicates")

    release_date = profile.get("release_date")
    try:
        if not isinstance(release_date, str):
            raise ValueError
        datetime.date.fromisoformat(release_date)
    except ValueError:
        errors.append(f"{path}: release_date must be YYYY-MM-DD")
    pack_format = profile.get("data_pack_format")
    if not isinstance(pack_format, str) or not re.fullmatch(
        r"\d+(?:\.\d+)?", pack_format
    ):
        errors.append(f"{path}: invalid data_pack_format")

    parent = profile.get("inherits")
    if parent is not None and not isinstance(parent, str):
        errors.append(f"{path}: inherits must be a version string or null")
    elif parent is not None and parent not in profiles:
        errors.append(f"{path}: inherits missing profile {parent}")
    if (
        channel == "release"
        and isinstance(parent, str)
        and parent in profiles
        and profiles[parent].get("channel", "release") != "release"
    ):
        errors.append(f"{path}: release profile must inherit a release profile")
    if not extract_ai_rules(path):
        errors.append(f"{path}: AI 生成規則 must contain at least one rule")
    json_parameters = extract_markdown_section(path, "## JSONパラメータ差分")
    if json_parameters is None:
        errors.append(f"{path}: expected exactly one JSONパラメータ差分 section")
    elif not json_parameters:
        errors.append(f"{path}: JSONパラメータ差分 must not be empty")
    else:
        changes = extract_json_parameter_changes(path)
        counts = {
            family: sum(label == family for label, _ in changes)
            for family in JSON_PARAMETER_FAMILIES
        }
        invalid_families = [
            family for family, count in counts.items() if count != 1
        ]
        if invalid_families:
            errors.append(
                f"{path}: JSONパラメータ差分 must contain exactly one "
                f"labeled bullet for: {', '.join(invalid_families)}"
            )
    return errors


def resolve_chain(
    version: str,
    profiles: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    if version not in profiles:
        raise HarnessError(f"unsupported version profile: {version}")
    chain: list[dict[str, Any]] = []
    seen: set[str] = set()
    current: str | None = version
    while current is not None:
        if current in seen:
            raise HarnessError(f"inheritance cycle at {current}")
        seen.add(current)
        profile = profiles[current]
        chain.append(profile)
        current = profile["inherits"]
    chain.reverse()
    return chain


def ordered_versions(profiles: dict[str, dict[str, Any]]) -> list[str]:
    if not profiles:
        return []
    # Listing order is chronological; inheritance is a separate branching graph.
    roots = [v for v, p in profiles.items() if p.get("inherits") is None]
    if len(roots) != 1:
        raise HarnessError("profiles must have exactly one inheritance root")
    for version, profile in profiles.items():
        parent = profile.get("inherits")
        if parent is not None and (not isinstance(parent, str) or parent not in profiles):
            raise HarnessError(f"{version}: missing inheritance parent {parent!r}")
    for version in profiles:
        resolve_chain(version, profiles)  # Detect cycles, including disconnected ones.
    remaining = set(profiles)
    order: list[str] = []
    emitted: set[str] = set()
    while remaining:
        ready = [
            v for v in remaining
            if profiles[v].get("inherits") is None or profiles[v]["inherits"] in emitted
        ]
        version = min(ready, key=lambda v: (str(profiles[v].get("release_date", "")), v))
        remaining.remove(version)
        emitted.add(version)
        order.append(version)
    return order


def validate_all_profiles(profiles: dict[str, dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    for profile in profiles.values():
        errors.extend(validate_profile(profile, profiles))
    try:
        order = ordered_versions(profiles)
        if len(order) != len(profiles):
            errors.append("not every profile is reachable from the latest version")
    except HarnessError as error:
        errors.append(str(error))
    return errors


def public_profile(profile: dict[str, Any]) -> dict[str, Any]:
    result = {key: value for key, value in profile.items() if key != "_path"}
    result.setdefault("compatibility_tags", [])
    result.setdefault("channel", "release")
    return result


def resolved_profile_payload(
    version: str,
    profiles: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    chain = resolve_chain(version, profiles)
    target = chain[-1]
    return {
        "profile": public_profile(target),
        "inheritance_chain": [profile["version"] for profile in chain],
        "active_ai_rules": extract_ai_rules(Path(target["_path"])),
        "rule_history": [
            {
                "version": profile["version"],
                "rules": extract_ai_rules(Path(profile["_path"])),
            }
            for profile in chain[:-1]
        ],
        "json_parameter_history": [
            {
                "version": profile["version"],
                "changes": dict(
                    extract_json_parameter_changes(Path(profile["_path"]))
                ),
            }
            for profile in chain
        ],
        "capability_authority": {
            "commands": "generated/reports/commands.json",
            "registries": "generated/reports/registries.json",
            "vanilla_data": "generated/data/minecraft",
        },
        "required_java_major": required_java_major(version, profiles),
    }


def migration_path_payload(
    from_version: str,
    to_version: str | None,
    profiles: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    if from_version not in profiles:
        raise HarnessError(f"unsupported version profile: {from_version}")
    if to_version is None:
        if profiles[from_version].get("channel", "release") != "release":
            raise HarnessError("a development source requires an explicit target version")
        successors = sorted(
            version
            for version, profile in profiles.items()
            if profile["inherits"] == from_version
            and profile.get("channel", "release") == "release"
        )
        if not successors:
            raise HarnessError(f"no bundled next official release after {from_version}")
        if len(successors) > 1:
            raise HarnessError(
                f"multiple official successors for {from_version}: "
                f"{', '.join(successors)}; specify a target version"
            )
        to_version = successors[0]

    chain = resolve_chain(to_version, profiles)
    ancestor_versions = [profile["version"] for profile in chain[:-1]]
    if from_version not in ancestor_versions:
        raise HarnessError(f"no forward migration path from {from_version} to {to_version}")
    path = chain[ancestor_versions.index(from_version) :]
    steps = []
    for source, target in zip(path, path[1:]):
        reference = Path(target["_path"])
        steps.append(
            {
                "from_version": source["version"],
                "to_version": target["version"],
                "profile": reference.relative_to(REPOSITORY_ROOT).as_posix(),
                "data_pack_format": {
                    "from": source["data_pack_format"],
                    "to": target["data_pack_format"],
                },
                "directory_schema": {
                    "from": source["directory_schema"],
                    "to": target["directory_schema"],
                },
                "compatibility": target["compatibility"],
                "compatibility_tags": target.get("compatibility_tags", []),
                "json_parameter_changes": dict(extract_json_parameter_changes(reference)),
            }
        )
    return {"from_version": from_version, "to_version": to_version, "steps": steps}


def fetch_json(url: str) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "datapack-smith/1"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def sha1_file(path: Path) -> str:
    digest = hashlib.sha1()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def download_file(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "datapack-smith/1"},
    )
    temporary = destination.with_suffix(destination.suffix + ".part")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            with temporary.open("wb") as output:
                shutil.copyfileobj(response, output)
        temporary.replace(destination)
    finally:
        if temporary.exists():
            temporary.unlink()


def fetch_release(version: str, cache_dir: Path) -> tuple[Path, dict[str, Any]]:
    manifest = fetch_json(VERSION_MANIFEST_URL)
    expected_type = (
        "snapshot"
        if re.search(r"(?:-snapshot-|-pre-|-rc-)[1-9][0-9]*$", version)
        else "release"
    )
    matches = [
        item
        for item in manifest.get("versions", [])
        if item.get("id") == version and item.get("type") == expected_type
    ]
    if len(matches) != 1:
        raise HarnessError(
            f"official manifest has {len(matches)} exact {expected_type} "
            f"matches for {version}"
        )
    metadata = fetch_json(matches[0]["url"])
    server = metadata.get("downloads", {}).get("server")
    if not server:
        raise HarnessError(f"{version}: official metadata has no server download")

    version_dir = cache_dir / version
    jar_path = version_dir / "server.jar"
    metadata_path = version_dir / "version.json"
    if not jar_path.exists() or sha1_file(jar_path) != server["sha1"]:
        download_file(server["url"], jar_path)
    actual = sha1_file(jar_path)
    if actual != server["sha1"]:
        raise HarnessError(
            f"{version}: SHA-1 mismatch: expected {server['sha1']}, got {actual}"
        )
    version_dir.mkdir(parents=True, exist_ok=True)
    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return jar_path, metadata


def required_java_major(version: str, profiles: dict[str, dict[str, Any]]) -> int:
    order = ordered_versions(profiles)
    index = order.index(version)
    if index >= order.index("26.1"):
        return 25
    if index >= order.index("1.20.5"):
        return 21
    if index >= order.index("1.18"):
        return 17
    if index >= order.index("1.17"):
        return 16
    return 8


def run_reports(
    version: str,
    java: str,
    cache_dir: Path,
    output: Path,
    profiles: dict[str, dict[str, Any]],
) -> None:
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise HarnessError("report output must be a new or empty directory; use a version-specific output path")
    jar_path, _ = fetch_release(version, cache_dir)
    jar_path = jar_path.resolve()
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    order = ordered_versions(profiles)
    if order.index(version) <= order.index("1.17.1"):
        command = [
            java,
            "-cp",
            str(jar_path),
            "net.minecraft.data.Main",
            "--reports",
            "--server",
            "--output",
            str(output),
        ]
    else:
        command = [
            java,
            "-DbundlerMainClass=net.minecraft.data.Main",
            "-jar",
            str(jar_path),
            "--reports",
            "--server",
            "--output",
            str(output),
        ]
    print(
        f"running data generator with Java {required_java_major(version, profiles)} "
        f"target: {' '.join(command)}",
        file=sys.stderr,
    )
    with tempfile.TemporaryDirectory(
        prefix="mc-datapack-reports-"
    ) as working_directory:
        completed = subprocess.run(
            command,
            cwd=working_directory,
            check=False,
        )
    if completed.returncode:
        raise HarnessError(f"data generator exited with {completed.returncode}")
    output.mkdir(parents=True, exist_ok=True)
    (output / REPORT_PROVENANCE_FILE).write_text(
        json.dumps(
            {
                "schema_version": 1,
                "version": version,
                "server_sha1": sha1_file(jar_path),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def format_tuple(raw: str) -> tuple[int, int]:
    major, dot, minor = raw.partition(".")
    return int(major), int(minor) if dot else 0


def metadata_format_tuple(
    value: Any,
    *,
    integer_is_major_maximum: bool = False,
) -> tuple[int, int] | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value, MAX_MINOR_VERSION if integer_is_major_maximum else 0
    if (
        isinstance(value, list)
        and len(value) in {1, 2}
        and all(isinstance(part, int) and not isinstance(part, bool) for part in value)
    ):
        if len(value) == 2:
            return value[0], value[1]
        return (
            value[0],
            MAX_MINOR_VERSION if integer_is_major_maximum else 0,
        )
    return None


def contains_target_format(pack: dict[str, Any], target: tuple[int, int]) -> bool:
    minimum = metadata_format_tuple(pack.get("min_format"))
    maximum = metadata_format_tuple(
        pack.get("max_format"),
        integer_is_major_maximum=True,
    )
    if minimum is not None and maximum is not None:
        return minimum <= target <= maximum

    supported = pack.get("supported_formats")
    if isinstance(supported, int) and not isinstance(supported, bool):
        return target == (supported, 0)
    if isinstance(supported, list) and len(supported) == 2:
        low = metadata_format_tuple(supported[0])
        high = metadata_format_tuple(supported[1])
        return low is not None and high is not None and low <= target <= high
    if isinstance(supported, dict):
        low = metadata_format_tuple(supported.get("min_inclusive"))
        high = metadata_format_tuple(supported.get("max_inclusive"))
        return low is not None and high is not None and low <= target <= high

    legacy = metadata_format_tuple(pack.get("pack_format"))
    return legacy == target


def generated_root(reports: Path) -> Path:
    if (reports / "reports").is_dir() or (reports / "data").is_dir():
        return reports
    if (reports / "generated").is_dir():
        return reports / "generated"
    return reports


def json_value_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def observe_json_fields(
    value: Any,
    path: str,
    observations: dict[str, set[str]],
) -> None:
    observations.setdefault(path, set()).add(json_value_type(value))
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}" if path else key
            observe_json_fields(child, child_path, observations)
    elif isinstance(value, list):
        for child in value:
            observe_json_fields(child, f"{path}[]", observations)


def observed_json_shape(files: Iterable[Path], root: Path) -> dict[str, Any]:
    observations: dict[str, set[str]] = {}
    examples: list[str] = []
    invalid: list[str] = []
    for path in sorted(files):
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            invalid.append(path.relative_to(root).as_posix())
            continue
        examples.append(path.relative_to(root).as_posix())
        observe_json_fields(value, "$", observations)
    payload: dict[str, Any] = {
        "file_count": len(examples),
        "examples": examples[:5],
        "fields": {
            path: sorted(types)
            for path, types in sorted(observations.items())
        },
    }
    if invalid:
        payload["invalid_json"] = invalid
    return payload


def observed_item_defaults(reports_dir: Path, root: Path) -> dict[str, Any]:
    legacy_items = reports_dir / "items.json"
    if legacy_items.is_file():
        try:
            items = json.loads(legacy_items.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise HarnessError(f"{legacy_items}: invalid JSON: {error}") from error
        if not isinstance(items, dict):
            raise HarnessError(f"{legacy_items}: expected an item ID map")
        observations: dict[str, set[str]] = {}
        for value in items.values():
            observe_json_fields(value, "$", observations)
        return {
            "file_count": 1,
            "record_count": len(items),
            "layout": "reports/items.json item ID map",
            "examples": sorted(items)[:5],
            "fields": {
                path: sorted(types)
                for path, types in sorted(observations.items())
            },
        }

    component_reports = reports_dir / "minecraft" / "components" / "item"
    files = (
        list(component_reports.rglob("*.json"))
        if component_reports.is_dir()
        else []
    )
    payload = observed_json_shape(files, root)
    payload["record_count"] = payload["file_count"]
    payload["layout"] = "reports/<namespace>/components/item/<path>.json"
    return payload


def registry_entry_ids(
    registries: dict[str, Any],
    registry_id: str,
) -> list[str]:
    registry = registries.get(registry_id, {})
    entries = registry.get("entries", {}) if isinstance(registry, dict) else {}
    return sorted(entries) if isinstance(entries, dict) else []


def build_json_catalog(version: str, reports: Path) -> dict[str, Any]:
    root = generated_root(reports).resolve()
    reports_dir = root / "reports"
    data_root = root / "data" / "minecraft"
    generated_registry_roots = [
        data_root,
        reports_dir / "worldgen" / "minecraft",
        reports_dir / "minecraft",
    ]
    provenance_path = root / REPORT_PROVENANCE_FILE
    registries_path = reports_dir / "registries.json"
    datapack_path = reports_dir / "datapack.json"
    if not provenance_path.is_file():
        raise HarnessError(
            "missing report provenance; generate this directory with the "
            f"`reports` command: {provenance_path}"
        )
    try:
        provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise HarnessError(f"{provenance_path}: invalid JSON: {error}") from error
    if (
        not isinstance(provenance, dict)
        or provenance.get("schema_version") != 1
        or not isinstance(provenance.get("server_sha1"), str)
    ):
        raise HarnessError(f"{provenance_path}: invalid report provenance")
    report_version = provenance.get("version")
    if report_version != version:
        raise HarnessError(
            f"report version {report_version!r} does not match requested "
            f"version {version!r}"
        )
    if not registries_path.is_file():
        raise HarnessError(f"missing generated registry report: {registries_path}")
    if not data_root.is_dir():
        raise HarnessError(f"missing generated vanilla data: {data_root}")

    try:
        registries = json.loads(registries_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise HarnessError(f"{registries_path}: invalid JSON: {error}") from error
    if not isinstance(registries, dict):
        raise HarnessError(f"{registries_path}: expected an object")

    datapack_registries: dict[str, Any] = {}
    if datapack_path.is_file():
        try:
            datapack = json.loads(datapack_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise HarnessError(f"{datapack_path}: invalid JSON: {error}") from error
        raw = datapack.get("registries", {}) if isinstance(datapack, dict) else {}
        if isinstance(raw, dict):
            datapack_registries = raw

    registry_groups = {
        "item_component_types": ["minecraft:data_component_type"],
        "item_component_predicate_types": [
            "minecraft:data_component_predicate_type"
        ],
        "enchantment_effect_component_types": [
            "minecraft:enchantment_effect_component_type"
        ],
        "enchantment_entity_effect_types": [
            "minecraft:enchantment_entity_effect_type"
        ],
        "enchantment_location_effect_types": [
            "minecraft:enchantment_location_based_effect_type"
        ],
        "enchantment_value_effect_types": [
            "minecraft:enchantment_value_effect_type"
        ],
        "enchantment_level_value_types": [
            "minecraft:enchantment_level_based_value_type"
        ],
        "enchantment_provider_types": [
            "minecraft:enchantment_provider_type"
        ],
        "predicate_block_types": ["minecraft:block_predicate_type"],
        "predicate_entity_sub_types": [
            "minecraft:entity_sub_predicate_type"
        ],
        "predicate_item_sub_types": [
            "minecraft:item_sub_predicate_type"
        ],
        "loot_condition_types": ["minecraft:loot_condition_type"],
        "loot_function_types": ["minecraft:loot_function_type"],
        "loot_entry_types": ["minecraft:loot_pool_entry_type"],
        "loot_number_provider_types": [
            "minecraft:loot_number_provider_type"
        ],
        "loot_nbt_provider_types": ["minecraft:loot_nbt_provider_type"],
        "loot_score_provider_types": [
            "minecraft:loot_score_provider_type"
        ],
        "advancement_trigger_types": ["minecraft:trigger_type"],
        "recipe_serializer_types": ["minecraft:recipe_serializer"],
        "recipe_types": ["minecraft:recipe_type"],
    }
    registry_ids: dict[str, list[str]] = {}
    registry_sources: dict[str, dict[str, str]] = {}
    for label, candidates in registry_groups.items():
        values: set[str] = set()
        registry_sources[label] = {
            candidate: (
                "present" if candidate in registries else "unknown"
            )
            for candidate in candidates
        }
        for candidate in candidates:
            values.update(registry_entry_ids(registries, candidate))
        registry_ids[label] = sorted(values)

    worldgen_dispatchers: dict[str, list[str]] = {}
    for registry_id in sorted(registries):
        if registry_id.startswith("minecraft:worldgen/"):
            entries = registry_entry_ids(registries, registry_id)
            if entries:
                worldgen_dispatchers[registry_id] = entries

    data_driven_registries = sorted(
        registry_id
        for registry_id, metadata in datapack_registries.items()
        if isinstance(metadata, dict) and metadata.get("elements") is True
    )
    generated_variant_registries = {
        f"minecraft:{path.name}"
        for path in data_root.iterdir()
        if path.is_dir() and "variant" in path.name
    }
    data_driven_variant_registries = sorted(
        {
            registry_id
            for registry_id in data_driven_registries
            if "variant" in registry_id
        }
        | generated_variant_registries
    )
    variant_registries = sorted(
        {
            registry_id
            for registry_id in registries
            if "variant" in registry_id
        }
        | {
            registry_id
            for registry_id in datapack_registries
            if "variant" in registry_id
        }
        | generated_variant_registries
    )

    family_directories: dict[str, list[Path]] = {
        "advancement": [
            data_root / "advancement",
            data_root / "advancements",
        ],
        "predicate": [
            data_root / "predicate",
            data_root / "predicates",
        ],
        "loot_table": [
            data_root / "loot_table",
            data_root / "loot_tables",
        ],
        "recipe": [
            data_root / "recipe",
            data_root / "recipes",
        ],
        "item_modifier": [
            data_root / "item_modifier",
            data_root / "item_modifiers",
        ],
        "dimension": [
            source_root / "dimension"
            for source_root in generated_registry_roots
        ],
        "dimension_type": [
            source_root / "dimension_type"
            for source_root in generated_registry_roots
        ],
        "enchantment": [data_root / "enchantment"],
        "variants": [
            path
            for path in data_root.iterdir()
            if path.is_dir() and "variant" in path.name
        ],
        "worldgen": [
            source_root / "worldgen"
            for source_root in generated_registry_roots
        ],
    }
    shapes: dict[str, Any] = {}
    for family, directories in family_directories.items():
        files = [
            path
            for directory in directories
            if directory.is_dir()
            for path in directory.rglob("*.json")
        ]
        shapes[family] = observed_json_shape(files, root)

    shapes["item_defaults"] = observed_item_defaults(reports_dir, root)

    return {
        "version": version,
        "source": {
            "generated_root": str(root),
            "provenance": str(provenance_path),
            "server_sha1": provenance["server_sha1"],
            "registries": str(registries_path),
            "datapack": str(datapack_path) if datapack_path.is_file() else None,
            "vanilla_data": str(data_root),
            "generated_registry_roots": [
                str(path) for path in generated_registry_roots if path.is_dir()
            ],
        },
        "registry_ids": registry_ids,
        "registry_sources": registry_sources,
        "worldgen_dispatchers": worldgen_dispatchers,
        "data_driven_registries": data_driven_registries,
        "variant_registries": variant_registries,
        "data_driven_variant_registries": data_driven_variant_registries,
        "observed_shapes": shapes,
        "coverage": {
            "registry_ids": "complete for entries exposed by registries.json",
            "registry_sources": (
                "present means the source registry is exposed by registries.json; "
                "unknown means this report does not expose it"
            ),
            "observed_shapes": (
                "fields observed in generated vanilla JSON; not a complete codec schema"
            ),
        },
    }


def load_command_roots(reports: Path | None) -> set[str] | None:
    if reports is None:
        return None
    root = generated_root(reports)
    commands_path = root / "reports" / "commands.json"
    if not commands_path.is_file():
        raise HarnessError(f"commands report not found: {commands_path}")
    try:
        commands = json.loads(commands_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise HarnessError(f"invalid commands report: {commands_path}: {error}") from error
    if not isinstance(commands, dict) or not isinstance(commands.get("children"), dict):
        raise HarnessError(f"invalid command root/children object: {commands_path}")
    return set(commands["children"])


def load_registry_ids(reports: Path | None) -> set[str]:
    if reports is None:
        return set()
    root = generated_root(reports)
    registries_path = root / "reports" / "registries.json"
    if not registries_path.is_file():
        raise HarnessError(f"registries report not found: {registries_path}")
    try:
        registries = json.loads(registries_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise HarnessError(f"invalid registries report: {registries_path}: {error}") from error
    if not isinstance(registries, dict):
        raise HarnessError(f"invalid registry report object: {registries_path}")
    values: set[str] = set()
    for registry in registries.values():
        entries = registry.get("entries", {}) if isinstance(registry, dict) else {}
        values.update(entries)
    return values


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)


def read_project_config(
    project_path: Path,
) -> tuple[dict[str, Any] | None, ValidationResult]:
    result = ValidationResult()
    try:
        value = json.loads(project_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        result.error(f"project configuration is missing: {project_path}")
        return None, result
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        result.error(f"{project_path}: invalid UTF-8/JSON: {error}")
        return None, result
    if not isinstance(value, dict):
        result.error(f"{project_path}: top level must be an object")
        return None, result
    return value, result


def valid_project_relative_path(value: Any) -> bool:
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and all(part not in {"", ".", ".."} for part in path.parts)


def normalize_project_config(config: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(config)
    target = normalized.get("target_version")
    normalized.setdefault("edition", "java")
    normalized.setdefault(
        "supported_versions",
        {"min": target, "max": target},
    )
    normalized.setdefault("experimental_features", False)
    normalized.setdefault("server_type", "vanilla")
    normalized.setdefault("cache_dir", ".cache/minecraft")
    normalized.setdefault(
        "report_dir",
        f"build/minecraft/{target}/generated",
    )
    return normalized


def validate_project_config(
    project_path: Path,
    profiles: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any] | None, ValidationResult]:
    project_path = project_path.resolve()
    config, result = read_project_config(project_path)
    if config is None:
        return None, result

    public = set(config)
    missing = PROJECT_REQUIRED - public
    unknown = public - PROJECT_ALLOWED
    if missing:
        result.error(
            f"{project_path}: missing fields: {', '.join(sorted(missing))}"
        )
    if unknown:
        result.error(
            f"{project_path}: unknown fields: {', '.join(sorted(unknown))}"
        )

    config = normalize_project_config(config)

    if config.get("schema_version") != 1 or isinstance(
        config.get("schema_version"), bool
    ):
        result.error(f"{project_path}: schema_version must be 1")
    if config.get("edition") != "java":
        result.error(f"{project_path}: edition must be java")

    target = config.get("target_version")
    if not isinstance(target, str) or target not in profiles:
        result.error(f"{project_path}: unsupported target_version {target!r}")

    namespace = config.get("namespace")
    if not isinstance(namespace, str) or not re.fullmatch(
        r"[a-z0-9_.-]+", namespace
    ):
        result.error(f"{project_path}: invalid namespace")

    for field_name in ("pack_root", "cache_dir", "report_dir"):
        if not valid_project_relative_path(config.get(field_name)):
            result.error(
                f"{project_path}: {field_name} must be a non-escaping "
                "POSIX relative path"
            )

    if not isinstance(config.get("experimental_features"), bool):
        result.error(f"{project_path}: experimental_features must be boolean")
    elif (
        isinstance(target, str)
        and target in profiles
        and profiles[target].get("channel", "release") == "snapshot"
        and not config["experimental_features"]
    ):
        result.error(
            f"{project_path}: development target_version requires "
            "experimental_features: true"
        )
    if config.get("server_type") != "vanilla":
        result.error(f"{project_path}: server_type must be vanilla")
    if config.get("validation_level") not in VALIDATION_LEVELS:
        result.error(
            f"{project_path}: validation_level must be one of "
            f"{', '.join(VALIDATION_LEVELS)}"
        )

    harness = config.get("harness")
    if "harness" in config and not isinstance(harness, dict):
        result.error(f"{project_path}: harness must be an object")
    elif isinstance(harness, dict):
        harness_fields = {"version", "source", "commit"}
        unknown_harness = set(harness) - harness_fields
        if unknown_harness:
            result.error(
                f"{project_path}: harness unknown fields: "
                f"{', '.join(sorted(unknown_harness))}"
            )
        version = harness.get("version")
        if "version" in harness and version != HARNESS_VERSION:
            result.error(
                f"{project_path}: harness.version {version!r} does not match "
                f"installed VERSION {HARNESS_VERSION!r}"
            )
        source = harness.get("source")
        if "source" in harness and (
            not isinstance(source, str) or not source.strip()
        ):
            result.error(f"{project_path}: harness.source must be a non-empty string")
        commit = harness.get("commit")
        if "commit" in harness and commit is not None and (
            not isinstance(commit, str)
            or not re.fullmatch(r"[0-9a-f]{40}", commit)
        ):
            result.error(
                f"{project_path}: harness.commit must be null or a 40-character "
                "lowercase SHA"
            )
        elif isinstance(commit, str):
            installed_commit = installed_git_commit()
            if installed_commit is not None and commit != installed_commit:
                result.error(
                    f"{project_path}: harness.commit {commit} does not match "
                    f"installed harness commit {installed_commit}"
                )

    supported = config.get("supported_versions")
    if not isinstance(supported, dict):
        result.error(f"{project_path}: supported_versions must be an object")
    else:
        expected_supported = {"min", "max"}
        if set(supported) != expected_supported:
            result.error(
                f"{project_path}: supported_versions must contain only min and max"
            )
        minimum = supported.get("min")
        maximum = supported.get("max")
        minimum_valid = isinstance(minimum, str) and minimum in profiles
        maximum_valid = isinstance(maximum, str) and maximum in profiles
        if not minimum_valid:
            result.error(
                f"{project_path}: unsupported supported_versions.min {minimum!r}"
            )
        if not maximum_valid:
            result.error(
                f"{project_path}: unsupported supported_versions.max {maximum!r}"
            )
        if (
            isinstance(target, str)
            and target in profiles
            and minimum_valid
            and maximum_valid
        ):
            order = [p["version"] for p in resolve_chain(maximum, profiles)]
            if minimum not in order or target not in order:
                result.error(
                    f"{project_path}: supported_versions must follow one inheritance branch"
                )
            elif order.index(target) < order.index(minimum):
                result.error(
                    f"{project_path}: target_version is outside supported_versions"
                )

    schema_reference = config.get("$schema")
    if "$schema" in config and not isinstance(schema_reference, str):
        result.error(f"{project_path}: $schema must be a string")

    return config, result


def project_path(
    config_path: Path,
    config: dict[str, Any],
    field_name: str,
) -> Path:
    return (config_path.resolve().parent / config[field_name]).resolve()


def print_project_validation(
    project_file: Path,
    config: dict[str, Any] | None,
    result: ValidationResult,
) -> int:
    for message in result.errors:
        print(f"ERROR: {message}", file=sys.stderr)
    for message in result.warnings:
        print(f"WARN: {message}", file=sys.stderr)
    if result.errors or config is None:
        print(
            f"project check failed: {len(result.errors)} error(s)",
            file=sys.stderr,
        )
        return 1
    payload = {
        "project": str(project_file.resolve()),
        "harness_version": HARNESS_VERSION,
        "target_version": config["target_version"],
        "namespace": config["namespace"],
        "pack_root": str(project_path(project_file, config, "pack_root")),
        "validation_level": config["validation_level"],
        "warnings": len(result.warnings),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def resource_id_for_file(path: Path, pack_root: Path, schema: str) -> str | None:
    relative = path.relative_to(pack_root)
    parts = relative.parts
    if len(parts) < 4 or parts[0] != "data":
        return None
    namespace = parts[1]
    kind = parts[2]
    expected = "function" if schema == "singular" else "functions"
    if kind != expected or path.suffix != ".mcfunction":
        return None
    resource_path = Path(*parts[3:]).with_suffix("").as_posix()
    return f"{namespace}:{resource_path}"


def logical_function_lines(text: str) -> Iterable[tuple[int, str]]:
    buffer = ""
    start = 0
    for number, physical in enumerate(text.splitlines(), start=1):
        stripped_right = physical.rstrip()
        if not buffer:
            start = number
        if (
            stripped_right.endswith("\\")
            and not stripped_right.lstrip().startswith("#")
        ):
            buffer += stripped_right[:-1].strip() + " "
            continue
        logical = (buffer + physical.strip()).strip()
        buffer = ""
        if logical:
            yield start, logical
    if buffer:
        yield start, buffer.rstrip()


def validate_json_version(
    value: Any, relative: Path, chain: set[str], result: ValidationResult
) -> None:
    """Check known breaking keys in their consumer, never pretend to be a codec."""
    parts = relative.parts
    if len(parts) < 4 or parts[0] != "data":
        return
    family = parts[2]
    components = "1.20.5" in chain
    simple_ingredients = "1.21.2" in chain
    common_result = "26.1" in chain
    entity_map = "26.2" in chain
    unified_loot = bool(chain & {"26.3", "26.3-snapshot-4"})

    def error(path: str, message: str) -> None:
        result.error(f"{relative}:{path}: {message}")

    def condition(node: Any, path: str) -> None:
        if isinstance(node, list):
            if unified_loot:
                error(path, "26.3 predicate requires explicit all_of, not an implicit array")
            for index, child in enumerate(node):
                condition(child, f"{path}[{index}]")
            return
        if isinstance(node, str):
            if not unified_loot:
                error(path, "predicate ID shorthand requires 26.3 registry references")
            return
        if not isinstance(node, dict):
            return  # Full shape/type validation belongs to Minecraft.
        discriminator = "type" if unified_loot else "condition"
        obsolete = "condition" if unified_loot else "type"
        if obsolete in node:
            error(path, f"loot condition discriminator must be {discriminator!r}, not {obsolete!r}")
        kind = str(node.get(discriminator, "")).removeprefix("minecraft:")
        if kind == "entity_properties" and isinstance(node.get("predicate"), dict):
            predicate = node["predicate"]
            # Unqualified registered IDs such as flags remain valid in 26.2.
            old_fields = {"type", "type_specific"}
            new_fields = {"minecraft:entity_type", "minecraft:distance", "minecraft:effects", "minecraft:equipment", "minecraft:flags", "minecraft:location", "minecraft:nbt", "minecraft:passenger", "minecraft:slots", "minecraft:team", "minecraft:vehicle", "minecraft:type_specific/player"}
            invalid = (old_fields if entity_map else new_fields) & predicate.keys()
            if invalid:
                error(path + ".predicate", "entity predicate keys cross the 26.2 boundary: " + ", ".join(sorted(invalid)))
        if kind in {"all_of", "any_of", "alternative"}:
            for index, term in enumerate(node.get("terms", []) if isinstance(node.get("terms"), list) else []):
                condition(term, f"{path}.terms[{index}]")
        if kind == "inverted" and "term" in node:
            condition(node["term"], path + ".term")

    def modifier(node: Any, path: str) -> None:
        if isinstance(node, list):
            for index, child in enumerate(node):
                modifier(child, f"{path}[{index}]")
        elif isinstance(node, dict):
            discriminator = "type" if unified_loot else "function"
            obsolete = "function" if unified_loot else "type"
            # Historical set_loot_table/set_contents also have a legitimate type field.
            if unified_loot and obsolete in node:
                error(path, "loot function discriminator must be 'type', not 'function'")
            elif not unified_loot and "function" not in node and "type" in node:
                error(path, "loot function discriminator must be 'function' before 26.3")
            if unified_loot and "conditions" in node:
                error(path, "26.3 loot function uses singular condition, not conditions")
            if unified_loot and "condition" in node:
                condition(node["condition"], path + ".condition")
            elif isinstance(node.get("conditions"), list):
                for index, child in enumerate(node["conditions"]):
                    condition(child, f"{path}.conditions[{index}]")
            if str(node.get(discriminator, "")).removeprefix("minecraft:") == "sequence":
                modifier(node.get("functions"), path + ".functions")

    if family in {"predicates", "predicate"}:
        if "1.15" not in chain:
            error("$", "standalone predicates require 1.15 or later")
        condition(value, "$")
    elif family in {"item_modifiers", "item_modifier"}:
        if "1.17" not in chain:
            error("$", "item modifiers require 1.17 or later")
        modifier(value, "$")
    elif family in {"recipes", "recipe"} and isinstance(value, dict):
        kind = str(value.get("type", "")).removeprefix("minecraft:")
        cooking = {"smelting", "blasting", "smoking", "campfire_cooking"}
        crafting = {"crafting_shaped", "crafting_shapeless", "smithing_transform"}
        ingredients: list[tuple[str, Any]] = []
        if kind == "crafting_shaped" and isinstance(value.get("key"), dict):
            ingredients = [(f"$.key.{key}", item) for key, item in value["key"].items()]
        elif kind == "crafting_shapeless" and isinstance(value.get("ingredients"), list):
            ingredients = [(f"$.ingredients[{i}]", item) for i, item in enumerate(value["ingredients"])]
        elif kind in cooking | {"stonecutting"} and "ingredient" in value:
            ingredients = [("$.ingredient", value["ingredient"])]
        for path, ingredient in ingredients:
            values = ingredient if isinstance(ingredient, list) else [ingredient]
            if simple_ingredients and any(isinstance(item, dict) for item in values):
                error(path, "1.21.2+ ingredient uses item/tag strings, not item/tag objects")
            elif not simple_ingredients and any(isinstance(item, str) for item in values):
                error(path, "pre-1.21.2 ingredient requires item/tag objects")
        if kind in crafting | cooking | {"stonecutting"} and "result" in value:
            output = value["result"]
            if isinstance(output, dict):
                if components and "item" in output:
                    error("$.result.item", "1.20.5+ result uses id, not item")
                elif not components and kind in crafting and "id" in output:
                    error("$.result.id", "pre-1.20.5 crafting result uses item, not id")
                if not components and kind in cooking | {"stonecutting"}:
                    error("$.result", "pre-1.20.5 cooking/stonecutting result is an item ID string")
                if components and not common_result and kind in cooking and "count" in output:
                    error("$.result.count", "cooking result count requires 26.1 common item stack")
            elif isinstance(output, str) and not common_result and (components or kind in crafting):
                error("$.result", "this recipe requires a result object in the target version")
        cooking_time_required = bool(chain & {"26.3", "26.3-pre-1"})
        if cooking_time_required and kind in cooking and "cookingtime" not in value:
            error("$.cookingtime", "26.3 cooking recipes require explicit cookingtime")


def validate_pack(
    version: str,
    pack_root: Path,
    reports: Path | None,
    profiles: dict[str, dict[str, Any]],
) -> ValidationResult:
    result = ValidationResult()
    profile = profiles[version]
    chain = {entry["version"] for entry in resolve_chain(version, profiles)}
    schema = profile["directory_schema"]
    pack_root = pack_root.resolve()
    if not pack_root.is_dir():
        result.error(f"pack path is not a directory: {pack_root}")
        return result

    metadata_path = pack_root / "pack.mcmeta"
    metadata: Any = None
    metadata_parsed = False
    if not metadata_path.is_file():
        result.error("pack.mcmeta is missing")
    else:
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            metadata_parsed = True
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            result.error(f"pack.mcmeta: invalid UTF-8/JSON: {error}")
    if metadata_parsed and not isinstance(metadata, dict):
        result.error("pack.mcmeta: top level must be an object")
    elif metadata_parsed:
        if "overlays" in metadata:
            result.error(
                "overlay resolution is not supported by validate-pack; validate a "
                "separate effective pack for each target and server-test the original pack"
            )
            return result
        pack = metadata.get("pack")
        if not isinstance(pack, dict):
            result.error("pack.mcmeta: pack must be an object")
        else:
            if "description" not in pack:
                result.error("pack.mcmeta: pack.description is required")
            target_format = format_tuple(str(profile["data_pack_format"]))
            order = ordered_versions(profiles)
            uses_minor_schema = order.index(version) >= order.index("1.21.9")
            if uses_minor_schema and (
                metadata_format_tuple(pack.get("min_format")) is None
                or metadata_format_tuple(
                    pack.get("max_format"),
                    integer_is_major_maximum=True,
                )
                is None
            ):
                result.error(
                    "pack.mcmeta: 1.21.9 or later target requires valid "
                    "min_format and max_format"
                )
            elif not uses_minor_schema and metadata_format_tuple(
                pack.get("pack_format")
            ) is None:
                result.error(
                    "pack.mcmeta: pre-1.21.9 target requires numeric pack_format"
                )
            elif not contains_target_format(pack, target_format):
                result.error(
                    "pack.mcmeta: declared formats do not contain target "
                    f"{profile['data_pack_format']}"
                )

    for json_path in sorted(pack_root.rglob("*.json")):
        try:
            value = json.loads(json_path.read_text(encoding="utf-8"))
            validate_json_version(value, json_path.relative_to(pack_root), chain, result)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            result.error(f"{json_path.relative_to(pack_root)}: invalid JSON: {error}")

    for path in sorted(pack_root.rglob("*")):
        relative = path.relative_to(pack_root)
        if path.is_file() and any(
            not PATH_PART.fullmatch(part)
            for part in relative.parts
            if part not in {"pack.mcmeta", "pack.png"}
        ):
            result.error(f"{relative}: path contains invalid characters")
        if len(relative.parts) >= 2 and relative.parts[0] == "data":
            namespace = relative.parts[1]
            if not re.fullmatch(r"[a-z0-9_.-]+", namespace):
                result.error(f"{relative}: invalid namespace {namespace!r}")

    plural_types = {
        "advancements",
        "functions",
        "item_modifiers",
        "loot_tables",
        "predicates",
        "recipes",
        "structures",
    }
    singular_types = {
        "advancement",
        "function",
        "item_modifier",
        "loot_table",
        "predicate",
        "recipe",
        "structure",
    }
    forbidden_types = singular_types if schema == "plural" else plural_types
    expected_function_dir = "functions" if schema == "plural" else "function"
    tag_directory_pairs = {
        "block": "blocks",
        "entity_type": "entity_types",
        "fluid": "fluids",
        "function": "functions",
        "game_event": "game_events",
        "item": "items",
    }
    wrong_tag_dirs = (
        set(tag_directory_pairs)
        if schema == "plural"
        else set(tag_directory_pairs.values())
    )
    for namespace_dir in (pack_root / "data").glob("*") if (pack_root / "data").is_dir() else []:
        if not namespace_dir.is_dir():
            continue
        for forbidden in sorted(forbidden_types):
            if (namespace_dir / forbidden).exists():
                result.error(
                    f"{(namespace_dir / forbidden).relative_to(pack_root)}: "
                    f"wrong {schema} directory schema"
                )
        for wrong_tag_dir in sorted(wrong_tag_dirs):
            wrong_tag = namespace_dir / "tags" / wrong_tag_dir
            if wrong_tag.exists():
                result.error(
                    f"{wrong_tag.relative_to(pack_root)}: "
                    f"wrong {schema} tag directory schema"
                )

    if reports is not None:
        provenance_path = generated_root(reports) / REPORT_PROVENANCE_FILE
        if provenance_path.is_file():
            try:
                provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
                if not isinstance(provenance, dict) or provenance.get("version") != version:
                    result.error("report version does not match target; regenerate reports for " + version)
                    return result
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
                result.error(f"invalid report provenance: {error}")
                return result
        else:
            result.warn("report provenance is missing; target version of supplied reports is unverified")
    command_roots = load_command_roots(reports)
    registry_ids = load_registry_ids(reports)
    functions: set[str] = set()
    function_files = sorted(pack_root.rglob("*.mcfunction"))
    for path in function_files:
        resource = resource_id_for_file(path, pack_root, schema)
        if resource:
            functions.add(resource)
        else:
            result.error(
                f"{path.relative_to(pack_root)}: expected data/<namespace>/"
                f"{expected_function_dir}/<path>.mcfunction"
            )

    local_namespaces = {
        path.name for path in (pack_root / "data").glob("*") if path.is_dir()
    }
    function_tags: dict[str, tuple[Path, Any]] = {}
    for path in sorted((pack_root / "data").glob(f"*/tags/{expected_function_dir}/**/*.json")):
        relative = path.relative_to(pack_root / "data")
        identifier = relative.parts[0] + ":" + Path(*relative.parts[3:]).with_suffix("").as_posix()
        try:
            function_tags[identifier] = (path, json.loads(path.read_text(encoding="utf-8")))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue  # Already reported by the JSON pass.

    def check_function_reference(reference: str, location: str, required: bool = True) -> None:
        identifier = reference.removeprefix("#")
        if ":" not in identifier:
            identifier = "minecraft:" + identifier
        available = function_tags if reference.startswith("#") else functions
        if identifier in available or not required:
            return
        namespace = identifier.split(":", 1)[0]
        kind = "function tag" if reference.startswith("#") else "function"
        if namespace in local_namespaces and namespace != "minecraft":
            result.error(f"{location}: missing local {kind} {reference}")
        else:
            result.warn(f"{location}: external {kind} {reference} requires its dependency pack/vanilla data")

    for path, tag in function_tags.values():
        relative = str(path.relative_to(pack_root))
        if not isinstance(tag, dict) or not isinstance(tag.get("values"), list):
            result.error(f"{relative}: function tag requires a values array")
            continue
        for index, entry in enumerate(tag["values"]):
            reference = entry.get("id") if isinstance(entry, dict) else entry
            required = entry.get("required", True) if isinstance(entry, dict) else True
            if not isinstance(reference, str) or not isinstance(required, bool):
                result.error(f"{relative}:values[{index}]: invalid function tag entry")
                continue
            check_function_reference(reference, f"{relative}:values[{index}]", required)

    order = ordered_versions(profiles)
    supports_macro = order.index(version) >= order.index("1.20.2")
    supports_line_continuation = supports_macro
    for path in function_files:
        relative = path.relative_to(pack_root)
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as error:
            result.error(f"{relative}: invalid UTF-8: {error}")
            continue
        if text.startswith("\ufeff"):
            result.error(f"{relative}: UTF-8 BOM is not allowed")
            continue
        if not supports_line_continuation:
            for number, physical in enumerate(text.splitlines(), start=1):
                stripped = physical.rstrip()
                if (
                    stripped.endswith("\\")
                    and not stripped.lstrip().startswith("#")
                ):
                    result.error(
                        f"{relative}:{number}: line continuation requires "
                        "1.20.2 or later"
                    )
        for number, line in logical_function_lines(text):
            if line.startswith("#"):
                continue
            if line.startswith("/"):
                result.error(f"{relative}:{number}: function command starts with /")
                continue
            if line.startswith("$") and not supports_macro:
                result.error(f"{relative}:{number}: macro requires 1.20.2 or later")
                continue
            parse_line = line[1:].lstrip() if line.startswith("$") else line
            root = parse_line.split(maxsplit=1)[0] if parse_line else ""
            if command_roots is not None and "$(" not in root and root not in command_roots:
                result.error(
                    f"{relative}:{number}: command root {root!r} absent from commands.json"
                )
            # Macro substitutions and message/SNBT text are not static references.
            if root not in {"function", "schedule", "execute", "return"}:
                continue
            reference_line = re.sub(
                r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*' ''',
                '""', parse_line, flags=re.VERBOSE,
            )
            while reference_line:
                nested_root = reference_line.split(maxsplit=1)[0]
                if nested_root == "execute":
                    branches = re.split(r"\s+run\s+", reference_line, maxsplit=1)
                    # Conditions may themselves call a function. Only inspect
                    # execute's prefix; the nested command may contain free text.
                    matches = FUNCTION_REFERENCE.finditer(branches[0])
                    reference_line = branches[1] if len(branches) == 2 else ""
                elif nested_root == "return":
                    branches = re.split(r"\s+", reference_line, maxsplit=2)
                    reference_line = branches[2] if len(branches) == 3 and branches[1] == "run" else ""
                    continue
                elif nested_root in {"function", "schedule"}:
                    match = FUNCTION_REFERENCE.match(reference_line)
                    matches = [match] if match is not None else []
                    reference_line = ""
                else:
                    break
                for match in matches:
                    check_function_reference(match.group(1), f"{relative}:{number}")

    local_resources: set[str] = set(functions)
    data_root = pack_root / "data"
    if data_root.is_dir():
        for path in data_root.rglob("*"):
            if not path.is_file() or path.suffix not in {".json", ".nbt"}:
                continue
            relative = path.relative_to(data_root)
            if len(relative.parts) >= 3:
                local_resources.add(
                    f"{relative.parts[0]}:"
                    f"{Path(*relative.parts[2:]).with_suffix('').as_posix()}"
                )
    if registry_ids:
        unknown: set[str] = set()
        for json_path in sorted(pack_root.rglob("*.json")):
            try:
                text = json_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for identifier in RESOURCE_LOCATION_SCAN.findall(text):
                if (
                    identifier.startswith("minecraft:")
                    and identifier not in registry_ids
                    and identifier not in local_resources
                ):
                    unknown.add(identifier)
        for identifier in sorted(unknown):
            result.warn(
                f"{identifier}: not found in registry report; it may be a "
                "serializer or vanilla data resource and requires codec/reload validation"
            )

    if reports is None:
        result.warn(
            "commands.json and registries.json were not supplied; command roots and "
            "registry IDs were not checked"
        )
    result.warn(
        "static validation cannot prove Brigadier argument parsing, Minecraft codecs, "
        "loot context, or runtime behavior; JSON version checks cover selected breaking keys only"
    )
    return result


def copy_pack(pack: Path, destination: Path) -> None:
    if not pack.is_dir():
        raise HarnessError("server-test currently requires an unpacked pack directory")
    shutil.copytree(pack, destination)


def server_log_errors(log: str) -> list[str]:
    lower = log.lower()
    return [pattern for pattern in ERROR_LOG_PATTERNS if pattern in lower]


def enabled_list_completed(log: str) -> bool:
    return ENABLED_LIST_PATTERN.search(log) is not None


def tested_pack_is_enabled(log: str) -> bool:
    return enabled_list_completed(log) and ENABLED_PACK_ID in log


def reload_started(log: str) -> bool:
    return RELOAD_STARTED_PATTERN.search(log) is not None


def reload_completed(log: str) -> bool:
    return RELOAD_COMPLETED_PATTERN.search(log) is not None


def server_test(
    version: str,
    pack: Path,
    java: str,
    cache_dir: Path,
    timeout: int,
    accept_eula: bool,
    expected_logs: Iterable[str] = (),
) -> tuple[int, str]:
    if not accept_eula:
        raise HarnessError("server-test requires explicit --accept-eula")
    jar_path, _ = fetch_release(version, cache_dir)
    with tempfile.TemporaryDirectory(prefix="datapack-smith-") as temporary:
        server_dir = Path(temporary)
        (server_dir / "eula.txt").write_text("eula=true\n", encoding="utf-8")
        (server_dir / "server.properties").write_text(
            "\n".join(
                (
                    "level-name=world",
                    "online-mode=false",
                    "spawn-protection=0",
                    "function-permission-level=2",
                    "enable-command-block=true",
                    "",
                )
            ),
            encoding="utf-8",
        )
        destination = server_dir / "world" / "datapacks" / "pack-under-test"
        destination.parent.mkdir(parents=True, exist_ok=True)
        copy_pack(pack.resolve(), destination)

        process = subprocess.Popen(
            [java, "-jar", str(jar_path), "--nogui"],
            cwd=server_dir,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        output: list[str] = []
        started = threading.Event()
        output_changed = threading.Condition()

        def read_output() -> None:
            assert process.stdout is not None
            for line in process.stdout:
                with output_changed:
                    output.append(line)
                    output_changed.notify_all()
                if re.search(r'Done \([0-9.]+s\)!', line):
                    started.set()
            with output_changed:
                output_changed.notify_all()

        def send_command(command: str) -> int:
            assert process.stdin is not None
            with output_changed:
                start_index = len(output)
            process.stdin.write(command + "\n")
            process.stdin.flush()
            return start_index

        def wait_for_output(
            start_index: int,
            predicate: Any,
            description: str,
        ) -> str:
            deadline = time.monotonic() + timeout
            with output_changed:
                while True:
                    segment = "".join(output[start_index:])
                    if predicate(segment):
                        return segment
                    errors = server_log_errors(segment)
                    if errors:
                        raise HarnessError(
                            f"server log reported error(s) before {description}: "
                            + ", ".join(errors)
                        )
                    if process.poll() is not None:
                        raise HarnessError(
                            f"server exited before {description}"
                        )
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise HarnessError(
                            f"server did not report {description} within {timeout}s"
                        )
                    output_changed.wait(remaining)

        reader = threading.Thread(target=read_output, daemon=True)
        reader.start()
        interaction_error: Exception | None = None
        try:
            if not started.wait(timeout):
                raise HarnessError(f"server did not finish startup within {timeout}s")

            enabled_start = send_command("datapack list enabled")
            enabled_log = wait_for_output(
                enabled_start,
                enabled_list_completed,
                "the enabled data pack list",
            )
            if not tested_pack_is_enabled(enabled_log):
                raise HarnessError(
                    f"{ENABLED_PACK_ID} is absent from the enabled data pack list"
                )

            reload_start = send_command("reload")
            wait_for_output(
                reload_start,
                reload_started,
                "reload start",
            )
            reload_log = wait_for_output(
                reload_start,
                reload_completed,
                "reload completion",
            )
            expected_logs = tuple(expected_logs)
            if expected_logs:
                reload_log = wait_for_output(
                    reload_start,
                    lambda log: reload_completed(log)
                    and all(marker in log for marker in expected_logs),
                    "reload completion and expected log marker(s)",
                )

            recheck_start = send_command("datapack list enabled")
            recheck_log = wait_for_output(
                recheck_start,
                enabled_list_completed,
                "the post-reload enabled data pack list",
            )
            if not tested_pack_is_enabled(recheck_log):
                raise HarnessError(
                    f"{ENABLED_PACK_ID} is not enabled after reload"
                )

            send_command("stop")
            process.wait(timeout=timeout)
        except (HarnessError, OSError, subprocess.SubprocessError) as error:
            interaction_error = error
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
            reader.join(timeout=2)

        log = "".join(output)
        if interaction_error is not None:
            raise ServerTestError(str(interaction_error), log) from interaction_error
        failures = server_log_errors(log)
        if process.returncode != 0:
            failures.append(f"server exit {process.returncode}")
        if failures:
            log = append_harness_error(
                log,
                "server log/process failure(s): " + ", ".join(failures),
            )
            return 1, log
        return 0, log


def print_validation(result: ValidationResult) -> int:
    for message in result.errors:
        print(f"ERROR: {message}")
    for message in result.warnings:
        print(f"WARN: {message}")
    if result.errors:
        print(f"validation failed: {len(result.errors)} error(s)")
        return 1
    print(f"validation passed with {len(result.warnings)} warning(s)")
    return 0


def stage_gametest_packs(packs: Iterable[Path], directory: Path) -> None:
    directory.mkdir()
    for index, pack in enumerate(packs):
        destination = directory / f"{index}-{pack.name}"
        if (pack / "pack.mcmeta").is_file():
            copy_pack(pack, destination)
        elif pack.is_file() and pack.suffix == ".zip":
            try:
                with zipfile.ZipFile(pack) as archive:
                    if not archive.getinfo("pack.mcmeta").is_dir():
                        shutil.copyfile(pack, destination)
                        continue
            except (KeyError, zipfile.BadZipFile):
                pass
            raise HarnessError(
                f"invalid GameTest ZIP pack: {pack}; expected pack.mcmeta at the root"
            )
        else:
            raise HarnessError(f"invalid GameTest pack: {pack}; expected a pack directory or ZIP")


def gametest_report_count(report: bytes) -> int:
    try:
        suite = ET.fromstring(report)
    except ET.ParseError as error:
        raise HarnessError(f"invalid GameTest XML report: {error}") from error
    if suite.tag != "testsuite":
        raise HarnessError("invalid GameTest XML report: expected testsuite")
    cases = suite.findall("testcase")
    if not cases:
        raise HarnessError("GameTest ran no tests; check the test selector and test packs")
    # Mojang's reporter uses <skipped> for optional tests that failed.
    failures = [
        case.get("name", "<unnamed>")
        for case in cases
        if any(child.tag in {"failure", "error", "skipped"} for child in case)
    ]
    if failures:
        raise HarnessError(f"GameTest failed ({len(failures)}/{len(cases)}): {', '.join(failures)}")
    return len(cases)


def run_gametest(args: argparse.Namespace, profiles: dict[str, dict[str, Any]]) -> int:
    chain = resolve_chain(args.version, profiles)
    if not any(profile["version"] == "1.21.5" for profile in chain):
        raise HarnessError("gametest requires Java Edition 1.21.5 or newer")
    if not args.accept_eula:
        raise HarnessError("gametest requires explicit --accept-eula")
    if not args.tests.strip() or args.timeout <= 0:
        raise HarnessError("gametest requires a non-empty --tests selector and a positive --timeout")
    java = shutil.which(args.java)
    if java is None:
        raise HarnessError(f"Java executable not found: {args.java}")

    packs = [path.resolve() for path in (args.pack, *args.test_pack)]
    report = args.report.resolve()
    log = args.log.resolve() if args.log else None
    pack_inputs = set(packs) | {pack / "pack.mcmeta" for pack in packs if pack.is_dir()}
    if report == log or report in pack_inputs or log in pack_inputs:
        raise HarnessError("GameTest inputs, XML report and log must have distinct paths")

    with tempfile.TemporaryDirectory(prefix="datapack-smith-gametest-") as temporary:
        root = Path(temporary)
        pack_dir = root / "packs"
        stage_gametest_packs(packs, pack_dir)
        jar, _ = fetch_release(args.version, args.cache_dir)
        raw_report = root / "gametest.xml"
        (root / "eula.txt").write_text("eula=true\n", encoding="utf-8")
        command = [
            str(Path(java).resolve()),
            "-DbundlerMainClass=net.minecraft.gametest.Main",
            "-jar", str(jar.resolve()),
            "--packs", str(pack_dir),
            "--tests", args.tests,
            "--report", str(raw_report),
            "--universe", str(root / "world"),
        ]
        try:
            completed = subprocess.run(
                command,
                cwd=root,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=args.timeout,
                check=False,
            )
            output = completed.stdout
            process_error = (
                f"GameTest exited with {completed.returncode}" if completed.returncode else None
            )
        except subprocess.TimeoutExpired as error:
            output = error.output or b""
            process_error = f"GameTest timed out after {args.timeout}s"

        log_text = output.decode("utf-8", errors="replace")
        if log:
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_bytes(output)
        elif log_text:
            print(log_text, file=sys.stderr, end="")

        if not raw_report.is_file():
            detail = f"{process_error}; " if process_error else ""
            raise HarnessError(f"{detail}no fresh GameTest XML report; check the test selector and log")
        xml = raw_report.read_bytes()
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_bytes(xml)
        count = gametest_report_count(xml)
        if process_error:
            raise HarnessError(process_error)
        load_errors = server_log_errors(log_text)
        if load_errors:
            raise HarnessError(f"GameTest log contains load errors: {', '.join(load_errors)}")
        print(f"GameTest passed on {args.version}: {count} test(s); XML report: {args.report}")
        return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {HARNESS_VERSION}",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("profiles", help="validate all version profiles")

    project_check = subparsers.add_parser(
        "project-check",
        help="validate a consumer datapack-project.json",
    )
    project_check.add_argument(
        "--project",
        type=Path,
        default=Path("datapack-project.json"),
    )

    validate_project = subparsers.add_parser(
        "validate-project",
        help="validate the pack selected by datapack-project.json",
    )
    validate_project.add_argument(
        "--project",
        type=Path,
        default=Path("datapack-project.json"),
    )
    validate_project.add_argument(
        "--reports",
        type=Path,
        help="override report_dir from the project configuration",
    )

    resolve = subparsers.add_parser("resolve", help="resolve one version profile")
    resolve.add_argument("version")

    migration_path = subparsers.add_parser(
        "migration-path", help="list forward migration steps between exact versions"
    )
    migration_path.add_argument("version", metavar="from_version")
    migration_path.add_argument(
        "to_version", nargs="?", help="defaults to the next official release"
    )

    fetch = subparsers.add_parser("fetch", help="download and SHA-1 verify server JAR")
    fetch.add_argument("version")
    fetch.add_argument("--cache-dir", type=Path, default=Path(".cache/minecraft"))

    reports = subparsers.add_parser("reports", help="run the official data generator")
    reports.add_argument("version")
    reports.add_argument("--cache-dir", type=Path, default=Path(".cache/minecraft"))
    reports.add_argument("--output", type=Path, required=True)
    reports.add_argument("--java", default="java")

    json_catalog = subparsers.add_parser(
        "json-catalog",
        help="summarize JSON registries and vanilla fields from generated reports",
    )
    json_catalog.add_argument("version")
    json_catalog.add_argument("--reports", type=Path, required=True)
    json_catalog.add_argument("--output", type=Path)

    validate = subparsers.add_parser("validate-pack", help="run static pack checks")
    validate.add_argument("version")
    validate.add_argument("pack", type=Path)
    validate.add_argument("--reports", type=Path)

    server = subparsers.add_parser(
        "server-test",
        help="start the exact server, issue reload, and inspect logs",
    )
    server.add_argument("version")
    server.add_argument("pack", type=Path)
    server.add_argument("--cache-dir", type=Path, default=Path(".cache/minecraft"))
    server.add_argument("--java", default="java")
    server.add_argument("--timeout", type=int, default=120)
    server.add_argument("--accept-eula", action="store_true")
    server.add_argument(
        "--expect-log",
        action="append",
        default=[],
        help="require this literal marker in the reload log; repeatable",
    )
    server.add_argument("--log", type=Path)

    gametest = subparsers.add_parser(
        "gametest", help="run vanilla data pack GameTests in a disposable world"
    )
    gametest.add_argument("version")
    gametest.add_argument("pack", type=Path)
    gametest.add_argument(
        "--test-pack", type=Path, action="append", default=[],
        help="load an additional test pack alongside the primary pack; repeatable",
    )
    gametest.add_argument(
        "--tests", required=True, help="vanilla GameTest selection, e.g. 'example:*'"
    )
    gametest.add_argument("--report", type=Path, required=True, help="JUnit XML output path")
    gametest.add_argument("--log", type=Path)
    gametest.add_argument("--java", default="java")
    gametest.add_argument("--cache-dir", type=Path, default=Path(".cache/minecraft"))
    gametest.add_argument("--timeout", type=int, default=120)
    gametest.add_argument("--accept-eula", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        profiles = load_profiles()
        profile_errors = validate_all_profiles(profiles)
        if profile_errors:
            for error in profile_errors:
                print(f"ERROR: {error}", file=sys.stderr)
            return 1

        if args.command == "profiles":
            order = ordered_versions(profiles)
            print(f"validated {len(order)} profiles: {order[0]} .. {order[-1]}")
            return 0
        if args.command == "project-check":
            config, result = validate_project_config(args.project, profiles)
            return print_project_validation(
                args.project,
                config,
                result,
            )
        if args.command == "validate-project":
            config, project_result = validate_project_config(
                args.project,
                profiles,
            )
            if project_result.errors or config is None:
                return print_project_validation(
                    args.project,
                    config,
                    project_result,
                )
            for warning in project_result.warnings:
                print(f"WARN: {warning}")
            pack_root = project_path(args.project, config, "pack_root")
            reports = args.reports
            if reports is None:
                configured_reports = project_path(
                    args.project,
                    config,
                    "report_dir",
                )
                reports = configured_reports if configured_reports.is_dir() else None
            validation = validate_pack(
                config["target_version"],
                pack_root,
                reports,
                profiles,
            )
            namespace_root = pack_root / "data" / config["namespace"]
            if not namespace_root.is_dir():
                validation.error(
                    f"configured namespace directory is missing: "
                    f"{namespace_root.relative_to(pack_root) if pack_root.is_dir() else namespace_root}"
                )
            status = print_validation(validation)
            if status == 0:
                requested = config["validation_level"]
                print("completed validation level: static")
                print(f"requested validation level: {requested}")
                if requested in {"server", "functional"}:
                    print(
                        "remaining validation: "
                        + (
                            "server, functional"
                            if requested == "functional"
                            else "server"
                        )
                    )
            return status
        if args.command == "migration-path":
            payload = migration_path_payload(args.version, args.to_version, profiles)
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0
        if args.version not in profiles:
            raise HarnessError(f"unsupported version profile: {args.version}")

        if args.command == "resolve":
            payload = resolved_profile_payload(args.version, profiles)
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0
        if args.command == "fetch":
            jar, metadata = fetch_release(args.version, args.cache_dir)
            print(
                json.dumps(
                    {
                        "version": args.version,
                        "server_jar": str(jar),
                        "sha1": metadata["downloads"]["server"]["sha1"],
                    },
                    indent=2,
                )
            )
            return 0
        if args.command == "reports":
            run_reports(
                args.version,
                args.java,
                args.cache_dir,
                args.output,
                profiles,
            )
            return 0
        if args.command == "json-catalog":
            payload = build_json_catalog(args.version, args.reports)
            rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(rendered, encoding="utf-8")
            else:
                print(rendered, end="")
            return 0
        if args.command == "validate-pack":
            return print_validation(
                validate_pack(
                    args.version,
                    args.pack,
                    args.reports,
                    profiles,
                )
            )
        if args.command == "gametest":
            return run_gametest(args, profiles)
        if args.command == "server-test":
            try:
                status, log = server_test(
                    args.version,
                    args.pack,
                    args.java,
                    args.cache_dir,
                    args.timeout,
                    args.accept_eula,
                    args.expect_log,
                )
            except ServerTestError as error:
                print(f"ERROR: {error}", file=sys.stderr)
                status, log = 1, error.log
            if args.log:
                args.log.parent.mkdir(parents=True, exist_ok=True)
                args.log.write_text(log, encoding="utf-8")
            else:
                print(log)
            return status
        raise HarnessError(f"unhandled command: {args.command}")
    except (HarnessError, OSError, subprocess.SubprocessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
