from __future__ import annotations

import contextlib
import importlib.util
import hashlib
import io
import json
import queue
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from typing import Any
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "datapack-smith"
SPEC = importlib.util.spec_from_file_location(
    "datapack_harness",
    SKILL / "tools" / "datapack_harness.py",
)
assert SPEC is not None and SPEC.loader is not None
HARNESS = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = HARNESS
SPEC.loader.exec_module(HARNESS)


class ProfileTests(unittest.TestCase):
    def test_all_profiles_validate_and_are_listed_once(self) -> None:
        profiles = HARNESS.load_profiles()
        self.assertEqual([], HARNESS.validate_all_profiles(profiles))
        order = HARNESS.ordered_versions(profiles)
        self.assertEqual(88, len(order))
        self.assertEqual("1.13", order[0])
        self.assertEqual(
            ["26.4.1-rc-2", "26.4.1-rc-3", "26.4.1-rc-4", "26.4.1"], order[-4:]
        )

    def test_release_chain_excludes_development_history(self) -> None:
        profiles = HARNESS.load_profiles()
        payload = HARNESS.resolved_profile_payload("26.4.1", profiles)
        chain = HARNESS.resolve_chain("26.4.1", profiles)
        self.assertEqual(53, len(chain))
        self.assertEqual(["26.4", "26.4.1"], [p["version"] for p in chain[-2:]])
        self.assertTrue(all(p.get("channel", "release") == "release" for p in chain))
        self.assertEqual("release", payload["profile"]["channel"])
        self.assertEqual("129.0", payload["profile"]["data_pack_format"])
        self.assertEqual(25, HARNESS.required_java_major("26.4.1", profiles))
        self.assertEqual(25, HARNESS.required_java_major("26.3-rc-3", profiles))

    def test_migration_path_covers_every_bundled_forward_step(self) -> None:
        profiles = HARNESS.load_profiles()
        for version, profile in profiles.items():
            parent = profile["inherits"]
            if parent is None:
                continue
            with self.subTest(source=parent, target=version):
                target = version if profile.get("channel") == "snapshot" else None
                route = HARNESS.migration_path_payload(parent, target, profiles)
                self.assertEqual(version, route["to_version"])
                (step,) = route["steps"]
                self.assertEqual(parent, step["from_version"])
                self.assertEqual(version, step["to_version"])
                self.assertTrue((SKILL / step["profile"]).is_file())
                self.assertEqual(
                    {
                        "from": profiles[parent]["data_pack_format"],
                        "to": profile["data_pack_format"],
                    },
                    step["data_pack_format"],
                )
                self.assertEqual(
                    set(HARNESS.JSON_PARAMETER_FAMILIES),
                    set(step["json_parameter_changes"]),
                )

    def test_migration_path_cli_keeps_every_boundary_and_directory_change(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()) as stdout:
            status = HARNESS.main(["migration-path", "1.20.4", "1.21"])
        self.assertEqual(0, status)
        route = json.loads(stdout.getvalue())
        self.assertEqual("1.20.4", route["from_version"])
        self.assertEqual("1.21", route["to_version"])
        self.assertEqual(
            ["1.20.5", "1.20.6", "1.21"],
            [step["to_version"] for step in route["steps"]],
        )
        self.assertEqual(
            {"from": "plural", "to": "singular"},
            route["steps"][-1]["directory_schema"],
        )

    def test_migration_path_rejects_unknown_or_non_forward_destinations(self) -> None:
        profiles = HARNESS.load_profiles()
        latest_release = next(
            version
            for version in reversed(HARNESS.ordered_versions(profiles))
            if profiles[version].get("channel", "release") == "release"
        )
        cases = (
            (latest_release, None, "no bundled next official release"),
            ("26.3", "1.26.3", "unsupported version profile"),
            ("26.3-rc-3", None, "requires an explicit target version"),
            ("26.3-rc-3", "26.3", "no forward migration path"),
            ("26.4-rc-2", "26.4", "no forward migration path"),
            ("26.4-rc-2", "26.4.1-rc-1", "no forward migration path"),
            ("26.4.1-rc-2", "26.4.1-rc-1", "no forward migration path"),
            ("26.4.1-rc-3", "26.4.1-rc-2", "no forward migration path"),
            ("26.4.1-rc-4", "26.4.1-rc-3", "no forward migration path"),
            ("26.4.1-rc-4", "26.4.1", "no forward migration path"),
            ("1.21", "1.20.4", "no forward migration path"),
            ("1.21", "1.21", "no forward migration path"),
        )
        for source, target, message in cases:
            with self.subTest(source=source, target=target):
                with self.assertRaisesRegex(HARNESS.HarnessError, message):
                    HARNESS.migration_path_payload(source, target, profiles)

    def test_graph_rejects_missing_parents_cycles_and_multiple_roots(self) -> None:
        for mutation in ("missing", "cycle", "root"):
            with self.subTest(mutation=mutation):
                profiles = HARNESS.load_profiles()
                if mutation == "missing":
                    profiles["26.3"]["inherits"] = "missing"
                elif mutation == "cycle":
                    profiles["26.3"]["inherits"] = "26.3-rc-3"
                    profiles["26.3-rc-3"]["inherits"] = "26.3"
                else:
                    profiles["26.3"]["inherits"] = None
                with self.assertRaises(HARNESS.HarnessError):
                    HARNESS.ordered_versions(profiles)

    def test_release_cannot_inherit_snapshot_and_invalid_date_reports_errors(self) -> None:
        profiles = HARNESS.load_profiles()
        profiles["26.3"]["inherits"] = "26.3-rc-3"
        errors = HARNESS.validate_all_profiles(profiles)
        self.assertTrue(any("release profile must inherit" in e for e in errors))
        profiles = HARNESS.load_profiles()
        del profiles["26.3"]["release_date"]
        self.assertTrue(HARNESS.validate_all_profiles(profiles))

    def test_new_development_series_inherits_latest_release(self) -> None:
        profiles = HARNESS.load_profiles()
        chain = HARNESS.resolve_chain("26.4-snapshot-1", profiles)
        self.assertEqual(52, len(chain))
        self.assertEqual(["26.3", "26.4-snapshot-1"], [p["version"] for p in chain[-2:]])
        self.assertTrue(all(p.get("channel", "release") == "release" for p in chain[:-1]))
        payload = HARNESS.resolved_profile_payload("26.4-snapshot-1", profiles)
        self.assertEqual("snapshot", payload["profile"]["channel"])
        self.assertEqual("26.4", payload["profile"]["snapshot_for"])
        self.assertEqual("122.0", payload["profile"]["data_pack_format"])
        self.assertEqual(25, HARNESS.required_java_major("26.4-snapshot-1", profiles))

    def test_snapshot_two_preserves_minor_format_and_series(self) -> None:
        profiles = HARNESS.load_profiles()
        chain = HARNESS.resolve_chain("26.4-snapshot-2", profiles)
        self.assertEqual(53, len(chain))
        self.assertEqual(["26.3", "26.4-snapshot-1", "26.4-snapshot-2"],
                         [p["version"] for p in chain[-3:]])
        profile = HARNESS.resolved_profile_payload("26.4-snapshot-2", profiles)["profile"]
        self.assertEqual("122.1", profile["data_pack_format"])
        self.assertEqual("snapshot", profile["channel"])
        self.assertEqual("26.4", profile["snapshot_for"])
        self.assertEqual(25, HARNESS.required_java_major("26.4-snapshot-2", profiles))

    def test_snapshot_three_resolves_major_format_and_series(self) -> None:
        profiles = HARNESS.load_profiles()
        chain = HARNESS.resolve_chain("26.4-snapshot-3", profiles)
        self.assertEqual(54, len(chain))
        self.assertEqual(["26.3", "26.4-snapshot-1", "26.4-snapshot-2", "26.4-snapshot-3"],
                         [p["version"] for p in chain[-4:]])
        payload = HARNESS.resolved_profile_payload("26.4-snapshot-3", profiles)
        self.assertEqual("123.0", payload["profile"]["data_pack_format"])
        self.assertEqual("snapshot", payload["profile"]["channel"])
        self.assertEqual("26.4", payload["profile"]["snapshot_for"])
        self.assertEqual(25, HARNESS.required_java_major("26.4-snapshot-3", profiles))

    def test_snapshot_four_resolves_format_rules_and_family_history(self) -> None:
        profiles = HARNESS.load_profiles()
        chain = HARNESS.resolve_chain("26.4-snapshot-4", profiles)
        self.assertEqual(55, len(chain))
        self.assertEqual(
            ["26.3", "26.4-snapshot-1", "26.4-snapshot-2", "26.4-snapshot-3", "26.4-snapshot-4"],
            [p["version"] for p in chain[-5:]],
        )
        payload = HARNESS.resolved_profile_payload("26.4-snapshot-4", profiles)
        self.assertEqual("124.0", payload["profile"]["data_pack_format"])
        self.assertEqual("snapshot", payload["profile"]["channel"])
        self.assertEqual("26.4", payload["profile"]["snapshot_for"])
        self.assertEqual(25, HARNESS.required_java_major("26.4-snapshot-4", profiles))
        self.assertIn("124.0", "\n".join(payload["active_ai_rules"]))
        history = payload["json_parameter_history"][-1]
        self.assertEqual("26.4-snapshot-4", history["version"])
        self.assertIn("matching_fluids", history["changes"]["predicate"])

    def test_snapshot_five_resolves_format_and_preserves_history(self) -> None:
        profiles = HARNESS.load_profiles()
        chain = HARNESS.resolve_chain("26.4-snapshot-5", profiles)
        self.assertEqual(56, len(chain))
        self.assertEqual(
            ["26.4-snapshot-4", "26.4-snapshot-5"],
            [p["version"] for p in chain[-2:]],
        )
        payload = HARNESS.resolved_profile_payload("26.4-snapshot-5", profiles)
        self.assertEqual("125.0", payload["profile"]["data_pack_format"])
        self.assertEqual("snapshot", payload["profile"]["channel"])
        self.assertEqual("26.4", payload["profile"]["snapshot_for"])
        self.assertEqual(25, HARNESS.required_java_major("26.4-snapshot-5", profiles))
        self.assertEqual(
            ["26.4-snapshot-4", "26.4-snapshot-5"],
            [h["version"] for h in payload["json_parameter_history"][-2:]],
        )
        self.assertIn("upscale", payload["json_parameter_history"][-1]["changes"]["dimension/worldgen"])

    def test_snapshot_six_resolves_minor_format_on_its_own_branch(self) -> None:
        profiles = HARNESS.load_profiles()
        payload = HARNESS.resolved_profile_payload("26.4-snapshot-6", profiles)
        chain = HARNESS.resolve_chain("26.4-snapshot-6", profiles)
        self.assertEqual(57, len(chain))
        self.assertEqual(
            ["26.4-snapshot-5", "26.4-snapshot-6"],
            [p["version"] for p in chain[-2:]],
        )
        self.assertEqual("125.1", payload["profile"]["data_pack_format"])
        self.assertEqual("snapshot", payload["profile"]["channel"])
        self.assertEqual("26.4", payload["profile"]["snapshot_for"])
        self.assertEqual(25, HARNESS.required_java_major("26.4-snapshot-6", profiles))
        self.assertEqual("26.4-snapshot-6", payload["json_parameter_history"][-1]["version"])
        self.assertNotIn("26.3-rc-3", [p["version"] for p in chain])

    def test_snapshot_seven_resolves_major_format_on_its_own_branch(self) -> None:
        profiles = HARNESS.load_profiles()
        payload = HARNESS.resolved_profile_payload("26.4-snapshot-7", profiles)
        chain = HARNESS.resolve_chain("26.4-snapshot-7", profiles)
        self.assertEqual(58, len(chain))
        self.assertEqual(
            ["26.4-snapshot-6", "26.4-snapshot-7"],
            [p["version"] for p in chain[-2:]],
        )
        self.assertEqual("126.0", payload["profile"]["data_pack_format"])
        self.assertEqual("snapshot", payload["profile"]["channel"])
        self.assertEqual("26.4", payload["profile"]["snapshot_for"])
        self.assertEqual(25, HARNESS.required_java_major("26.4-snapshot-7", profiles))
        self.assertEqual("26.4-snapshot-7", payload["json_parameter_history"][-1]["version"])
        self.assertNotIn("26.3-rc-3", [p["version"] for p in chain])

    def test_snapshot_eight_resolves_context_rules_without_altering_snapshot_seven(self) -> None:
        profiles = HARNESS.load_profiles()
        previous = HARNESS.resolved_profile_payload("26.4-snapshot-7", profiles)
        payload = HARNESS.resolved_profile_payload("26.4-snapshot-8", profiles)
        self.assertEqual(
            previous["inheritance_chain"] + ["26.4-snapshot-8"],
            payload["inheritance_chain"],
        )
        self.assertEqual("127.0", payload["profile"]["data_pack_format"])
        self.assertEqual("snapshot", payload["profile"]["channel"])
        self.assertEqual(25, payload["required_java_major"])
        self.assertTrue(any("loot_context_requirements.json" in rule for rule in payload["active_ai_rules"]))
        self.assertFalse(any("loot_context_requirements.json" in rule for rule in previous["active_ai_rules"]))

    def test_snapshot_nine_resolves_the_next_format_and_rule_history(self) -> None:
        profiles = HARNESS.load_profiles()
        previous = HARNESS.resolved_profile_payload("26.4-snapshot-8", profiles)
        payload = HARNESS.resolved_profile_payload("26.4-snapshot-9", profiles)
        self.assertEqual(
            previous["inheritance_chain"] + ["26.4-snapshot-9"],
            payload["inheritance_chain"],
        )
        self.assertEqual("128.0", payload["profile"]["data_pack_format"])
        self.assertEqual("snapshot", payload["profile"]["channel"])
        self.assertEqual("26.4", payload["profile"]["snapshot_for"])
        self.assertEqual(25, payload["required_java_major"])
        self.assertIn("dispense_behavior", payload["json_parameter_history"][-1]["changes"]["item"])
        self.assertFalse(any("dispense" in rule for rule in previous["active_ai_rules"]))

    def test_compatibility_is_normalized(self) -> None:
        profiles = HARNESS.load_profiles()
        for profile in profiles.values():
            self.assertIn(
                profile["compatibility"],
                HARNESS.COMPATIBILITY_CLASSES,
            )

    def test_resolve_chain_reaches_origin(self) -> None:
        profiles = HARNESS.load_profiles()
        chain = HARNESS.resolve_chain("26.2", profiles)
        self.assertEqual("1.13", chain[0]["version"])
        self.assertEqual("26.2", chain[-1]["version"])
        self.assertEqual(50, len(chain))

    def test_development_chain_and_channel_are_explicit(self) -> None:
        profiles = HARNESS.load_profiles()
        chain = HARNESS.resolve_chain("26.3-rc-3", profiles)
        self.assertEqual(66, len(chain))
        self.assertEqual("26.2", chain[-17]["version"])
        self.assertEqual("26.3-rc-2", chain[-2]["version"])
        self.assertEqual("26.3-rc-3", chain[-1]["version"])
        payload = HARNESS.resolved_profile_payload(
            "26.3-rc-3",
            profiles,
        )
        self.assertEqual("snapshot", payload["profile"]["channel"])
        self.assertEqual("26.3", payload["profile"]["snapshot_for"])
        self.assertEqual("121.0", payload["profile"]["data_pack_format"])

    def test_release_candidate_aliases_and_unbundled_ids_are_rejected(self) -> None:
        profiles = HARNESS.load_profiles()
        for version in ("26.4-rc2", "26.3-rc1", "26.3-rc2", "26.3-rc3", "26.3-rc-0", "26.3-rc-01", "26.3-rc-4"):
            with self.subTest(version=version):
                with self.assertRaises(HARNESS.HarnessError):
                    HARNESS.resolve_chain(version, profiles)

    def test_resolve_separates_active_rules_from_history(self) -> None:
        profiles = HARNESS.load_profiles()
        payload = HARNESS.resolved_profile_payload("1.20.5", profiles)
        active = "\n".join(payload["active_ai_rules"])
        history = "\n".join(
            rule
            for entry in payload["rule_history"]
            for rule in entry["rules"]
        )
        self.assertIn("旧 `{tag}` item suffixを出力しない", active)
        self.assertNotIn("1.14 以降の `/data modify`", active)
        self.assertIn("1.14 以降の `/data modify`", history)
        self.assertNotIn("ai_rules", payload)
        parameter_history = payload["json_parameter_history"]
        self.assertEqual("1.13", parameter_history[0]["version"])
        self.assertEqual("1.20.5", parameter_history[-1]["version"])
        self.assertEqual(
            len(payload["inheritance_chain"]),
            len(parameter_history),
        )
        self.assertIn(
            "dimension/worldgen",
            parameter_history[-1]["changes"],
        )

    def test_known_boundaries_are_documented(self) -> None:
        commands = (SKILL / "docs" / "commands.md").read_text(encoding="utf-8")
        formats = (SKILL / "docs" / "json-formats.md").read_text(encoding="utf-8")
        self.assertIn("1.13〜1.20.6 では `data/<namespace>/functions/", commands)
        self.assertIn("`@n` | 最寄り entity。1.21 以降", commands)
        self.assertIn("| trial_spawner | 1.21.2 |", formats)

    def test_json_parameter_changes_require_labeled_family_bullets(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "profile.md"
            path.write_text(
                "\n".join(
                    (
                        "# Test",
                        "",
                        "## JSONパラメータ差分",
                        "",
                        "- item: item change",
                        "- **dimension/worldgen**: worldgen change",
                        "- enchantment: enchantment change",
                        "- **variant**: variant change",
                        "- predicate: predicate change",
                        "- advancement: advancement change",
                        "- loot_table: loot change",
                        "- recipe: recipe change",
                        "- item_modifier: modifier change",
                        "",
                        "## AI 生成規則",
                        "",
                        "- rule",
                    )
                ),
                encoding="utf-8",
            )
            self.assertEqual(
                {
                    "item": "item change",
                    "dimension/worldgen": "worldgen change",
                    "enchantment": "enchantment change",
                    "variant": "variant change",
                    "predicate": "predicate change",
                    "advancement": "advancement change",
                    "loot_table": "loot change",
                    "recipe": "recipe change",
                    "item_modifier": "modifier change",
                },
                dict(HARNESS.extract_json_parameter_changes(path)),
            )


class PackValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.profiles = HARNESS.load_profiles()

    def make_pack(self, root: Path, metadata: Any) -> None:
        (root / "pack.mcmeta").write_text(
            json.dumps(metadata),
            encoding="utf-8",
        )

    def test_snapshot_metadata_distinguishes_major_and_minor_formats(self) -> None:
        cases = (
            ("26.4-snapshot-6", [125, 0], False),
            ("26.4-snapshot-6", [125, 1], True),
            ("26.4-snapshot-7", [125, 1], False),
            ("26.4-snapshot-7", [126, 0], True),
            ("26.4-snapshot-8", [126, 0], False),
            ("26.4-snapshot-8", [127, 0], True),
            ("26.4-snapshot-9", [127, 0], False),
            ("26.4-snapshot-9", [128, 0], True),
            ("26.4-snapshot-10", [128, 0], True),
            ("26.4-snapshot-10", [128, 1], False),
            ("26.4-pre-1", [128, 0], False),
            ("26.4-pre-1", [128, 1], True),
            ("26.4-pre-2", [128, 1], False),
            ("26.4-pre-2", [128, 2], True),
            ("26.4-pre-3", [128, 2], True),
            ("26.4-pre-3", [128, 3], False),
            ("26.4-rc-1", [128, 2], False),
            ("26.4-rc-1", [129, 0], True),
            ("26.4-rc-2", [129, 0], True),
            ("26.4-rc-2", [129, 1], False),
            ("26.4", [129, 0], True),
            ("26.4", [121, 0], False),
            ("26.4.1-rc-1", [129, 0], True),
            ("26.4.1-rc-1", [129, 1], False),
            ("26.4.1-rc-2", [129, 0], True),
            ("26.4.1-rc-2", [129, 1], False),
            ("26.4.1-rc-3", [129, 0], True),
            ("26.4.1-rc-3", [129, 1], False),
            ("26.4.1-rc-4", [129, 0], True),
            ("26.4.1-rc-4", [129, 1], False),
            ("26.4.1", [129, 0], True),
            ("26.4.1", [129, 1], False),
        )
        for version, pack_format, accepted in cases:
            with self.subTest(version=version, pack_format=pack_format), tempfile.TemporaryDirectory() as temporary:
                pack = Path(temporary)
                self.make_pack(pack, {"pack": {
                    "description": "snapshot test",
                    "min_format": pack_format,
                    "max_format": pack_format,
                }})
                result = HARNESS.validate_pack(version, pack, None, self.profiles)
                self.assertEqual(accepted, not result.errors, result.errors)

    def test_plural_pack_passes_static_checks(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pack = Path(temporary)
            self.make_pack(
                pack,
                {"pack": {"pack_format": 41, "description": "test"}},
            )
            function = pack / "data" / "example" / "functions" / "load.mcfunction"
            function.parent.mkdir(parents=True)
            function.write_text("say loaded\n", encoding="utf-8")
            result = HARNESS.validate_pack(
                "1.20.6",
                pack,
                None,
                self.profiles,
            )
            self.assertEqual([], result.errors)

    def test_plural_pack_rejects_singular_function_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pack = Path(temporary)
            self.make_pack(
                pack,
                {"pack": {"pack_format": 41, "description": "test"}},
            )
            function = pack / "data" / "example" / "function" / "load.mcfunction"
            function.parent.mkdir(parents=True)
            function.write_text("say loaded\n", encoding="utf-8")
            result = HARNESS.validate_pack(
                "1.20.6",
                pack,
                None,
                self.profiles,
            )
            self.assertTrue(
                any("wrong plural directory schema" in error for error in result.errors)
            )

    def test_singular_pack_rejects_plural_function_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pack = Path(temporary)
            self.make_pack(
                pack,
                {
                    "pack": {
                        "description": "test",
                        "min_format": [107, 1],
                        "max_format": [107, 1],
                    }
                },
            )
            function = pack / "data" / "example" / "functions" / "load.mcfunction"
            function.parent.mkdir(parents=True)
            function.write_text("say loaded\n", encoding="utf-8")
            result = HARNESS.validate_pack(
                "26.2",
                pack,
                None,
                self.profiles,
            )
            self.assertTrue(
                any("wrong singular directory schema" in error for error in result.errors)
            )

    def test_singular_pack_rejects_plural_tag_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pack = Path(temporary)
            self.make_pack(
                pack,
                {
                    "pack": {
                        "description": "test",
                        "min_format": [107, 1],
                        "max_format": [107, 1],
                    }
                },
            )
            tag = pack / "data" / "example" / "tags" / "items" / "test.json"
            tag.parent.mkdir(parents=True)
            tag.write_text('{"values":[]}', encoding="utf-8")
            result = HARNESS.validate_pack(
                "26.2",
                pack,
                None,
                self.profiles,
            )
            self.assertTrue(
                any("wrong singular tag directory schema" in error for error in result.errors)
            )

    def test_minor_target_requires_min_and_max_format(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pack = Path(temporary)
            self.make_pack(
                pack,
                {"pack": {"description": "test", "pack_format": 88}},
            )
            result = HARNESS.validate_pack(
                "1.21.9",
                pack,
                None,
                self.profiles,
            )
            self.assertTrue(
                any("requires valid min_format" in error for error in result.errors)
            )

    def test_pack_metadata_top_level_must_be_an_object(self) -> None:
        invalid_values = ([], 0, "metadata", None)
        for value in invalid_values:
            with self.subTest(value=value), tempfile.TemporaryDirectory() as temporary:
                pack = Path(temporary)
                self.make_pack(pack, value)
                result = HARNESS.validate_pack(
                    "1.20.6",
                    pack,
                    None,
                    self.profiles,
                )
                self.assertIn(
                    "pack.mcmeta: top level must be an object",
                    result.errors,
                )

        with tempfile.TemporaryDirectory() as temporary:
            pack = Path(temporary)
            (pack / "pack.mcmeta").write_text("", encoding="utf-8")
            result = HARNESS.validate_pack(
                "1.20.6",
                pack,
                None,
                self.profiles,
            )
            self.assertTrue(
                any("invalid UTF-8/JSON" in error for error in result.errors)
            )

    def test_line_continuation_requires_1_20_2(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pack = Path(temporary)
            self.make_pack(
                pack,
                {"pack": {"pack_format": 15, "description": "test"}},
            )
            function = pack / "data" / "example" / "functions" / "load.mcfunction"
            function.parent.mkdir(parents=True)
            function.write_text("say first \\\nsecond\n", encoding="utf-8")
            result = HARNESS.validate_pack(
                "1.20.1",
                pack,
                None,
                self.profiles,
            )
            self.assertTrue(
                any(
                    "line continuation requires 1.20.2" in error
                    for error in result.errors
                )
            )

    def test_function_encoding_errors_do_not_abort_validation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pack = Path(temporary)
            self.make_pack(
                pack,
                {"pack": {"pack_format": 41, "description": "test"}},
            )
            functions = pack / "data" / "example" / "functions"
            functions.mkdir(parents=True)
            (functions / "invalid.mcfunction").write_bytes(b"say ok\n\xff\n")
            (functions / "other.mcfunction").write_text(
                "function example:missing\n",
                encoding="utf-8",
            )
            result = HARNESS.validate_pack(
                "1.20.6",
                pack,
                None,
                self.profiles,
            )
            self.assertTrue(
                any("invalid.mcfunction: invalid UTF-8" in error for error in result.errors)
            )
            self.assertTrue(
                any("missing local function example:missing" in error for error in result.errors)
            )

    def test_empty_function_is_valid_but_utf8_bom_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pack = Path(temporary)
            self.make_pack(
                pack,
                {"pack": {"pack_format": 41, "description": "test"}},
            )
            functions = pack / "data" / "example" / "functions"
            functions.mkdir(parents=True)
            (functions / "empty.mcfunction").write_bytes(b"")
            (functions / "bom.mcfunction").write_bytes(
                b"\xef\xbb\xbfsay loaded\n"
            )
            result = HARNESS.validate_pack(
                "1.20.6",
                pack,
                None,
                self.profiles,
            )
            self.assertEqual(
                1,
                sum("UTF-8 BOM is not allowed" in error for error in result.errors),
            )
            self.assertFalse(
                any("empty.mcfunction" in error for error in result.errors)
            )

    def test_invalid_utf8_json_with_reports_is_a_validation_error(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pack = root / "pack"
            pack.mkdir()
            self.make_pack(
                pack,
                {"pack": {"pack_format": 41, "description": "test"}},
            )
            invalid = pack / "data" / "example" / "predicates" / "invalid.json"
            invalid.parent.mkdir(parents=True)
            invalid.write_bytes(b'{"condition":"minecraft:random_chance",\xff}')

            reports = root / "generated" / "reports"
            reports.mkdir(parents=True)
            (reports / "commands.json").write_text(
                '{"children":{}}',
                encoding="utf-8",
            )
            (reports / "registries.json").write_text("{}", encoding="utf-8")

            result = HARNESS.validate_pack(
                "1.20.6",
                pack,
                root / "generated",
                self.profiles,
            )
            self.assertTrue(
                any(
                    "invalid.json: invalid JSON" in error
                    for error in result.errors
                )
            )

    def test_missing_local_function_is_error(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pack = Path(temporary)
            self.make_pack(
                pack,
                {"pack": {"pack_format": 41, "description": "test"}},
            )
            function = pack / "data" / "example" / "functions" / "load.mcfunction"
            function.parent.mkdir(parents=True)
            function.write_text(
                "function example:missing\n",
                encoding="utf-8",
            )
            result = HARNESS.validate_pack(
                "1.20.6",
                pack,
                None,
                self.profiles,
            )
            self.assertIn(
                "data/example/functions/load.mcfunction:1: "
                "missing local function example:missing",
                result.errors,
            )

    def test_command_root_is_checked_against_report(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pack = root / "pack"
            pack.mkdir()
            self.make_pack(
                pack,
                {"pack": {"pack_format": 41, "description": "test"}},
            )
            function = pack / "data" / "example" / "functions" / "load.mcfunction"
            function.parent.mkdir(parents=True)
            function.write_text("unknown_command\n", encoding="utf-8")
            reports = root / "generated" / "reports"
            reports.mkdir(parents=True)
            (reports / "commands.json").write_text(
                json.dumps({"children": {"say": {"type": "literal"}}}),
                encoding="utf-8",
            )
            (reports / "registries.json").write_text("{}", encoding="utf-8")
            result = HARNESS.validate_pack(
                "1.20.6",
                pack,
                root / "generated",
                self.profiles,
            )
            self.assertTrue(
                any("absent from commands.json" in error for error in result.errors)
            )

    def test_minor_pack_format_range_contains_target(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pack = Path(temporary)
            self.make_pack(
                pack,
                {
                    "pack": {
                        "description": "test",
                        "min_format": [88, 0],
                        "max_format": [94, 1],
                    }
                },
            )
            function = pack / "data" / "example" / "function" / "load.mcfunction"
            function.parent.mkdir(parents=True)
            function.write_text("say loaded\n", encoding="utf-8")
            result = HARNESS.validate_pack(
                "1.21.11",
                pack,
                None,
                self.profiles,
            )
            self.assertFalse(
                any("declared formats" in error for error in result.errors)
            )

    def test_integer_max_format_includes_all_minor_versions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pack = Path(temporary)
            self.make_pack(
                pack,
                {
                    "pack": {
                        "description": "test",
                        "min_format": 107,
                        "max_format": 107,
                    }
                },
            )
            result = HARNESS.validate_pack(
                "26.2",
                pack,
                None,
                self.profiles,
            )
            self.assertFalse(
                any("declared formats" in error for error in result.errors)
            )

    def test_supported_formats_object_contains_target(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pack = Path(temporary)
            self.make_pack(
                pack,
                {
                    "pack": {
                        "description": "test",
                        "pack_format": 18,
                        "supported_formats": {
                            "min_inclusive": 18,
                            "max_inclusive": 48,
                        },
                    }
                },
            )
            result = HARNESS.validate_pack(
                "1.20.5",
                pack,
                None,
                self.profiles,
            )
            self.assertFalse(
                any("declared formats" in error for error in result.errors)
            )


class FetchTests(unittest.TestCase):
    def test_fetch_uses_exact_release_and_verifies_sha1(self) -> None:
        payload = b"server jar fixture"
        digest = hashlib.sha1(payload).hexdigest()
        manifest = {
            "versions": [
                {"id": "1.20.5", "type": "release", "url": "metadata"},
                {"id": "1.20.5-rc1", "type": "snapshot", "url": "wrong"},
            ]
        }
        metadata = {
            "id": "1.20.5",
            "downloads": {
                "server": {
                    "url": "server",
                    "sha1": digest,
                }
            },
        }
        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary)

            def fake_download(_url: str, destination: Path) -> None:
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(payload)

            with (
                mock.patch.object(
                    HARNESS,
                    "fetch_json",
                    side_effect=[manifest, metadata],
                ),
                mock.patch.object(
                    HARNESS,
                    "download_file",
                    side_effect=fake_download,
                ),
            ):
                jar, fetched = HARNESS.fetch_release("1.20.5", cache)
            self.assertEqual(payload, jar.read_bytes())
            self.assertEqual(digest, HARNESS.sha1_file(jar))
            self.assertEqual("1.20.5", fetched["id"])

    def test_fetch_uses_exact_development_channel(self) -> None:
        for version in ("26.3-snapshot-10", "26.3-pre-3", "26.3-rc-3"):
            with self.subTest(version=version):
                self.check_fetch_development_channel(version)

    def check_fetch_development_channel(self, version: str) -> None:
        payload = b"development server jar fixture"
        digest = hashlib.sha1(payload).hexdigest()
        manifest = {
            "versions": [
                {
                    "id": version,
                    "type": "release",
                    "url": "wrong",
                },
                {
                    "id": version,
                    "type": "snapshot",
                    "url": "metadata",
                },
            ]
        }
        metadata = {
            "id": version,
            "downloads": {
                "server": {
                    "url": "server",
                    "sha1": digest,
                }
            },
        }
        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary)

            def fake_download(_url: str, destination: Path) -> None:
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(payload)

            with (
                mock.patch.object(
                    HARNESS,
                    "fetch_json",
                    side_effect=[manifest, metadata],
                ),
                mock.patch.object(
                    HARNESS,
                    "download_file",
                    side_effect=fake_download,
                ),
            ):
                jar, fetched = HARNESS.fetch_release(
                    version,
                    cache,
                )
            self.assertEqual(payload, jar.read_bytes())
            self.assertEqual(digest, HARNESS.sha1_file(jar))
            self.assertEqual(version, fetched["id"])


class ReportTests(unittest.TestCase):
    def test_reports_use_temporary_working_directory(self) -> None:
        profiles = HARNESS.load_profiles()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            jar = root / "server.jar"
            jar.write_bytes(b"jar")
            output = root / "generated"
            captured: dict[str, Any] = {}

            def fake_run(command: list[str], **kwargs: Any) -> mock.Mock:
                captured["command"] = command
                captured["cwd"] = Path(kwargs["cwd"])
                captured["cwd_existed"] = captured["cwd"].is_dir()
                captured["check"] = kwargs["check"]
                return mock.Mock(returncode=0)

            with (
                mock.patch.object(
                    HARNESS,
                    "fetch_release",
                    return_value=(jar, {}),
                ),
                mock.patch.object(
                    HARNESS.subprocess,
                    "run",
                    side_effect=fake_run,
                ),
            ):
                HARNESS.run_reports(
                    "26.2",
                    "java",
                    root / "cache",
                    output,
                    profiles,
                )

            self.assertTrue(captured["cwd_existed"])
            self.assertFalse(captured["cwd"].exists())
            self.assertFalse(captured["check"])
            output_index = captured["command"].index("--output") + 1
            self.assertEqual(str(output.resolve()), captured["command"][output_index])
            self.assertEqual(str(jar.resolve()), captured["command"][3])
            provenance = json.loads(
                (output / HARNESS.REPORT_PROVENANCE_FILE).read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual("26.2", provenance["version"])
            self.assertEqual(HARNESS.sha1_file(jar), provenance["server_sha1"])


class JsonCatalogTests(unittest.TestCase):
    def test_catalog_separates_registry_ids_from_observed_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            generated = Path(temporary) / "generated"
            reports = generated / "reports"
            data = generated / "data" / "minecraft"
            reports.mkdir(parents=True)
            (data / "dimension").mkdir(parents=True)
            (data / "dimension_type").mkdir(parents=True)
            (data / "enchantment").mkdir()
            (data / "cat_variant").mkdir()
            (data / "worldgen" / "configured_feature").mkdir(parents=True)
            (generated / HARNESS.REPORT_PROVENANCE_FILE).write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "version": "test",
                        "server_sha1": "fixture",
                    }
                ),
                encoding="utf-8",
            )
            (reports / "registries.json").write_text(
                json.dumps(
                    {
                        "minecraft:data_component_type": {
                            "entries": {
                                "minecraft:custom_name": {},
                                "minecraft:max_stack_size": {},
                            }
                        },
                        "minecraft:enchantment_value_effect_type": {
                            "entries": {"minecraft:add": {}}
                        },
                        "minecraft:loot_condition_type": {
                            "entries": {"minecraft:random_chance": {}}
                        },
                        "minecraft:loot_function_type": {
                            "entries": {"minecraft:set_count": {}}
                        },
                        "minecraft:recipe_serializer": {
                            "entries": {"minecraft:crafting_shaped": {}}
                        },
                        "minecraft:trigger_type": {
                            "entries": {"minecraft:tick": {}}
                        },
                        "minecraft:frog_variant": {
                            "entries": {"minecraft:temperate": {}}
                        },
                        "minecraft:worldgen/feature": {
                            "entries": {"minecraft:ore": {}}
                        },
                        "minecraft:worldgen/structure_processor": {
                            "entries": {"minecraft:block_ignore": {}}
                        },
                    }
                ),
                encoding="utf-8",
            )
            (reports / "datapack.json").write_text(
                json.dumps(
                    {
                        "registries": {
                            "minecraft:cat_variant": {
                                "elements": True,
                                "tags": True,
                            },
                            "minecraft:dimension_type": {
                                "elements": True,
                                "tags": False,
                            },
                        }
                    }
                ),
                encoding="utf-8",
            )
            (reports / "items.json").write_text(
                json.dumps(
                    {
                        "minecraft:stick": {
                            "components": [
                                {
                                    "type": "minecraft:max_stack_size",
                                    "value": 64,
                                }
                            ]
                        },
                        "minecraft:stone": {
                            "components": [
                                {
                                    "type": "minecraft:max_stack_size",
                                    "value": 64,
                                }
                            ]
                        },
                    }
                ),
                encoding="utf-8",
            )
            (data / "dimension" / "overworld.json").write_text(
                json.dumps(
                    {
                        "type": "minecraft:overworld",
                        "generator": {"type": "minecraft:noise"},
                    }
                ),
                encoding="utf-8",
            )
            (data / "dimension_type" / "overworld.json").write_text(
                json.dumps(
                    {
                        "ambient_light": 0.0,
                        "monster_spawn_light_level": {
                            "min_inclusive": 0,
                            "max_inclusive": 7,
                        },
                    }
                ),
                encoding="utf-8",
            )
            (data / "enchantment" / "test.json").write_text(
                json.dumps({"max_level": 2, "effects": {}}),
                encoding="utf-8",
            )
            (data / "cat_variant" / "test.json").write_text(
                json.dumps({"asset_id": "example:test"}),
                encoding="utf-8",
            )
            (data / "worldgen" / "configured_feature" / "test.json").write_text(
                json.dumps({"type": "minecraft:ore", "config": {}}),
                encoding="utf-8",
            )
            (data / "advancement").mkdir()
            (data / "advancement" / "test.json").write_text(
                json.dumps(
                    {
                        "criteria": {
                            "tick": {"trigger": "minecraft:tick"}
                        }
                    }
                ),
                encoding="utf-8",
            )
            (data / "loot_table").mkdir()
            (data / "loot_table" / "test.json").write_text(
                json.dumps({"type": "minecraft:generic", "pools": []}),
                encoding="utf-8",
            )
            (data / "recipe").mkdir()
            (data / "recipe" / "test.json").write_text(
                json.dumps(
                    {
                        "type": "minecraft:crafting_shaped",
                        "pattern": ["#"],
                        "key": {"#": "minecraft:stick"},
                        "result": {"id": "minecraft:stick"},
                    }
                ),
                encoding="utf-8",
            )

            catalog = HARNESS.build_json_catalog("test", generated)

            self.assertEqual(
                ["minecraft:custom_name", "minecraft:max_stack_size"],
                catalog["registry_ids"]["item_component_types"],
            )
            self.assertEqual(
                ["minecraft:ore"],
                catalog["worldgen_dispatchers"]["minecraft:worldgen/feature"],
            )
            self.assertEqual(
                ["minecraft:block_ignore"],
                catalog["worldgen_dispatchers"][
                    "minecraft:worldgen/structure_processor"
                ],
            )
            self.assertEqual(
                ["minecraft:random_chance"],
                catalog["registry_ids"]["loot_condition_types"],
            )
            self.assertEqual(
                ["minecraft:tick"],
                catalog["registry_ids"]["advancement_trigger_types"],
            )
            self.assertEqual(
                ["minecraft:cat_variant", "minecraft:frog_variant"],
                catalog["variant_registries"],
            )
            self.assertEqual(
                ["minecraft:cat_variant"],
                catalog["data_driven_variant_registries"],
            )
            dimension_fields = catalog["observed_shapes"]["dimension"]["fields"]
            self.assertEqual(["string"], dimension_fields["$.type"])
            self.assertEqual(["object"], dimension_fields["$.generator"])
            dimension_fields = catalog["observed_shapes"]["dimension_type"]["fields"]
            self.assertEqual(["number"], dimension_fields["$.ambient_light"])
            self.assertEqual(
                ["integer"],
                dimension_fields[
                    "$.monster_spawn_light_level.max_inclusive"
                ],
            )
            self.assertIn(
                "not a complete codec schema",
                catalog["coverage"]["observed_shapes"],
            )
            item_defaults = catalog["observed_shapes"]["item_defaults"]
            self.assertEqual(2, item_defaults["record_count"])
            self.assertEqual(
                ["integer"],
                item_defaults["fields"]["$.components[].value"],
            )
            self.assertEqual(
                ["string"],
                catalog["observed_shapes"]["advancement"]["fields"][
                    "$.criteria.tick.trigger"
                ],
            )
            self.assertEqual(
                ["array"],
                catalog["observed_shapes"]["loot_table"]["fields"]["$.pools"],
            )
            self.assertEqual(
                ["array"],
                catalog["observed_shapes"]["recipe"]["fields"]["$.pattern"],
            )
            self.assertFalse(
                any("minecraft:stick" in path for path in item_defaults["fields"])
            )

            with self.assertRaisesRegex(
                HARNESS.HarnessError,
                "does not match requested version",
            ):
                HARNESS.build_json_catalog("other", generated)

    def test_catalog_distinguishes_empty_and_unpublished_registries(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            generated = Path(temporary) / "generated"
            reports = generated / "reports"
            data = generated / "data" / "minecraft"
            reports.mkdir(parents=True)
            data.mkdir(parents=True)
            (generated / HARNESS.REPORT_PROVENANCE_FILE).write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "version": "test",
                        "server_sha1": "fixture",
                    }
                ),
                encoding="utf-8",
            )
            (reports / "registries.json").write_text(
                json.dumps(
                    {
                        "minecraft:loot_pool_entry_type": {
                            "entries": {}
                        }
                    }
                ),
                encoding="utf-8",
            )

            catalog = HARNESS.build_json_catalog("test", generated)

            self.assertEqual([], catalog["registry_ids"]["loot_entry_types"])
            self.assertEqual([], catalog["registry_ids"]["recipe_types"])
            self.assertEqual(
                {"minecraft:loot_pool_entry_type": "present"},
                catalog["registry_sources"]["loot_entry_types"],
            )
            self.assertEqual(
                {"minecraft:recipe_type": "unknown"},
                catalog["registry_sources"]["recipe_types"],
            )

    def test_catalog_reads_split_item_component_reports(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            generated = Path(temporary) / "generated"
            reports = generated / "reports"
            data = generated / "data" / "minecraft"
            item_reports = reports / "minecraft" / "components" / "item"
            item_reports.mkdir(parents=True)
            data.mkdir(parents=True)
            (generated / HARNESS.REPORT_PROVENANCE_FILE).write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "version": "26.2",
                        "server_sha1": "fixture",
                    }
                ),
                encoding="utf-8",
            )
            (reports / "registries.json").write_text("{}", encoding="utf-8")
            (item_reports / "stick.json").write_text(
                json.dumps(
                    {
                        "minecraft:max_stack_size": 64,
                        "minecraft:item_name": {
                            "translate": "item.minecraft.stick"
                        },
                    }
                ),
                encoding="utf-8",
            )
            (item_reports / "stone.json").write_text(
                json.dumps({"minecraft:max_stack_size": 64}),
                encoding="utf-8",
            )

            catalog = HARNESS.build_json_catalog("26.2", generated)
            item_defaults = catalog["observed_shapes"]["item_defaults"]
            self.assertEqual(2, item_defaults["file_count"])
            self.assertEqual(2, item_defaults["record_count"])
            self.assertEqual(
                "reports/<namespace>/components/item/<path>.json",
                item_defaults["layout"],
            )
            self.assertEqual(
                ["integer"],
                item_defaults["fields"]["$.minecraft:max_stack_size"],
            )

    def test_catalog_reads_legacy_worldgen_report_layout(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            generated = Path(temporary) / "generated"
            reports = generated / "reports"
            data = generated / "data" / "minecraft"
            legacy = reports / "worldgen" / "minecraft"
            transitional = reports / "minecraft"
            (legacy / "dimension").mkdir(parents=True)
            (legacy / "dimension_type").mkdir(parents=True)
            (legacy / "worldgen" / "configured_structure_feature").mkdir(
                parents=True
            )
            (transitional / "dimension").mkdir(parents=True)
            data.mkdir(parents=True)
            (generated / HARNESS.REPORT_PROVENANCE_FILE).write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "version": "1.18.2",
                        "server_sha1": "fixture",
                    }
                ),
                encoding="utf-8",
            )
            (reports / "registries.json").write_text("{}", encoding="utf-8")
            (legacy / "dimension" / "overworld.json").write_text(
                json.dumps(
                    {
                        "type": "minecraft:overworld",
                        "generator": {"type": "minecraft:noise"},
                    }
                ),
                encoding="utf-8",
            )
            (transitional / "dimension" / "the_end.json").write_text(
                json.dumps(
                    {
                        "type": "minecraft:the_end",
                        "generator": {"type": "minecraft:noise"},
                    }
                ),
                encoding="utf-8",
            )
            (legacy / "dimension_type" / "overworld.json").write_text(
                json.dumps({"ambient_light": 0.0}),
                encoding="utf-8",
            )
            (
                legacy
                / "worldgen"
                / "configured_structure_feature"
                / "village.json"
            ).write_text(
                json.dumps({"type": "minecraft:jigsaw"}),
                encoding="utf-8",
            )

            catalog = HARNESS.build_json_catalog("1.18.2", generated)
            self.assertEqual(
                2,
                catalog["observed_shapes"]["dimension"]["file_count"],
            )
            self.assertEqual(
                ["string"],
                catalog["observed_shapes"]["dimension"]["fields"]["$.type"],
            )
            self.assertEqual(
                ["number"],
                catalog["observed_shapes"]["dimension_type"]["fields"][
                    "$.ambient_light"
                ],
            )
            self.assertEqual(
                ["string"],
                catalog["observed_shapes"]["worldgen"]["fields"]["$.type"],
            )


class GameTestTests(unittest.TestCase):
    def test_xml_requires_tests_and_rejects_vanilla_failure_markers(self) -> None:
        cases = (
            (b"<testsuite/>", "ran no tests"),
            (b"<testsuite>", "invalid GameTest XML report"),
            (b"<other><testcase/></other>", "expected testsuite"),
            (b'<testsuite><testcase name="example:required"><failure/></testcase></testsuite>',
             "example:required"),
            (b'<testsuite><testcase name="example:optional"><skipped/></testcase></testsuite>',
             "example:optional"),
        )
        for xml, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(HARNESS.HarnessError, message):
                    HARNESS.gametest_report_count(xml)
        self.assertEqual(
            2, HARNESS.gametest_report_count(b"<testsuite><testcase/><testcase/></testsuite>")
        )

    def test_cli_runs_the_exact_game_test_launcher_in_a_disposable_world(self) -> None:
        xml = b'<testsuite><testcase name="example:smoke"/></testsuite>'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pack = root / "pack"
            pack.mkdir()
            (pack / "pack.mcmeta").write_text("{}", encoding="utf-8")
            tests = root / "tests.zip"
            with zipfile.ZipFile(tests, "w") as archive:
                archive.writestr("pack.mcmeta", "{}")
            jar = root / "server.jar"
            report = root / "build" / "gametest.xml"
            log = root / "build" / "gametest.log"

            def launch(command, *, cwd, **options):
                self.assertNotEqual(root, cwd)
                self.assertIn("-DbundlerMainClass=net.minecraft.gametest.Main", command)
                self.assertEqual(str(jar), command[command.index("-jar") + 1])
                self.assertEqual("example:*", command[command.index("--tests") + 1])
                self.assertEqual(120, options["timeout"])
                packs = Path(command[command.index("--packs") + 1])
                self.assertEqual(cwd, packs.parent)
                self.assertTrue((packs / "0-pack" / "pack.mcmeta").is_file())
                self.assertTrue((packs / "1-tests.zip").is_file())
                self.assertEqual(cwd / "world", Path(command[command.index("--universe") + 1]))
                self.assertFalse((cwd / "world").exists())
                Path(command[command.index("--report") + 1]).write_bytes(xml)
                return HARNESS.subprocess.CompletedProcess(command, 0, b"GameTest log\n")

            with (
                mock.patch.object(HARNESS, "fetch_release", return_value=(jar, {})) as fetch,
                mock.patch.object(HARNESS.subprocess, "run", side_effect=launch),
                contextlib.redirect_stdout(io.StringIO()) as stdout,
            ):
                status = HARNESS.main([
                    "gametest", "1.21.5", str(pack), "--test-pack", str(tests),
                    "--tests", "example:*", "--report", str(report), "--log", str(log),
                    "--java", sys.executable, "--accept-eula",
                ])
            fetch.assert_called_once_with("1.21.5", Path(".cache/minecraft"))
            self.assertEqual(0, status)
            self.assertIn("passed on 1.21.5: 1 test(s)", stdout.getvalue())
            self.assertEqual(xml, report.read_bytes())
            self.assertEqual(b"GameTest log\n", log.read_bytes())

    def test_gametest_rejects_early_errors_before_fetching(self) -> None:
        calls = (
            ("1.21.4", ["--accept-eula"], "1.21.5 or newer"),
            ("26.3", [], "requires explicit --accept-eula"),
            ("26.4-rc-1", ["--accept-eula"], "invalid GameTest pack"),
        )
        for version, flags, message in calls:
            with (
                self.subTest(version=version),
                mock.patch.object(HARNESS, "fetch_release") as fetch,
                contextlib.redirect_stderr(io.StringIO()) as stderr,
            ):
                status = HARNESS.main([
                    "gametest", version, "absent-pack", "--tests", "example:smoke",
                    "--report", "unused.xml", "--java", sys.executable, *flags,
                ])
                self.assertEqual(1, status)
                self.assertIn(message, stderr.getvalue())
                fetch.assert_not_called()

    def test_fresh_report_and_process_status_are_required(self) -> None:
        xml = b'<testsuite><testcase name="example:smoke"/></testsuite>'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pack = root / "pack"
            pack.mkdir()
            (pack / "pack.mcmeta").write_text("{}", encoding="utf-8")
            report = root / "report.xml"
            report.write_bytes(xml)
            log = root / "gametest.log"

            def exit_game(command, **options):
                Path(command[command.index("--report") + 1]).write_bytes(xml)
                return HARNESS.subprocess.CompletedProcess(command, 7, b"Java error\n")

            cases = (
                (mock.Mock(return_value=HARNESS.subprocess.CompletedProcess([], 0, b"")),
                 "no fresh GameTest XML report"),
                (exit_game, "GameTest exited with 7"),
                (mock.Mock(side_effect=HARNESS.subprocess.TimeoutExpired([], 1, output=b"starting\n")),
                 "GameTest timed out after 1s"),
            )
            for launch, message in cases:
                with (
                    self.subTest(message=message),
                    mock.patch.object(HARNESS, "fetch_release", return_value=(root / "server.jar", {})),
                    mock.patch.object(HARNESS.subprocess, "run", side_effect=launch),
                    contextlib.redirect_stderr(io.StringIO()) as stderr,
                ):
                    status = HARNESS.main([
                        "gametest", "26.3", str(pack), "--tests", "example:smoke",
                        "--report", str(report), "--log", str(log), "--timeout", "1",
                        "--java", sys.executable, "--accept-eula",
                    ])
                self.assertEqual(1, status)
                self.assertIn(message, stderr.getvalue())
            self.assertEqual(b"starting\n", log.read_bytes())


class ServerLogTests(unittest.TestCase):
    def test_common_load_failures_are_detected(self) -> None:
        messages = (
            "Couldn't load function example:test",
            "Failed to parse data file example:test from example:test.json",
            "Unknown function example:test",
        )
        for message in messages:
            with self.subTest(message=message):
                self.assertTrue(HARNESS.server_log_errors(message))

    def test_positive_server_markers_are_recognized(self) -> None:
        boundary_cases = {
            "1.13": (
                "There are 2 data packs enabled: "
                "[vanilla], [file/pack-under-test]"
            ),
            "1.17": (
                "There are 2 data packs enabled: "
                "[vanilla], [file/pack-under-test]"
            ),
            "1.18": (
                "There are 2 data pack(s) enabled: "
                "[vanilla (built-in)], [file/pack-under-test (world)]"
            ),
            "1.20.5": (
                "There are 2 data pack(s) enabled: "
                "[vanilla (built-in)], [file/pack-under-test (world)]"
            ),
            "1.21.9": (
                "There are 2 data pack(s) enabled: "
                "[vanilla (built-in)], [file/pack-under-test (world)]"
            ),
            "26.2": (
                "There are 2 data pack(s) enabled: "
                "[vanilla (built-in)], [file/pack-under-test (world)]"
            ),
        }
        for version, enabled in boundary_cases.items():
            with self.subTest(version=version):
                self.assertTrue(HARNESS.enabled_list_completed(enabled))
                self.assertTrue(HARNESS.tested_pack_is_enabled(enabled))
        self.assertFalse(
            HARNESS.tested_pack_is_enabled(
                "There are 1 data pack(s) enabled: [vanilla (built-in)]"
            )
        )
        self.assertTrue(HARNESS.reload_started("Reloading!\n"))
        self.assertTrue(HARNESS.reload_completed("Loaded 1250 advancements\n"))

    def test_server_test_checks_enabled_pack_before_and_after_reload(self) -> None:
        class FakeProcess:
            def __init__(
                self,
                *,
                pack_enabled: bool = True,
                reload_lines: tuple[str, ...] | None = None,
            ) -> None:
                self.returncode: int | None = None
                self.lines: queue.Queue[str | None] = queue.Queue()
                self.lines.put('[Server thread/INFO]: Done (1.0s)! For help, type "help"\n')
                self.commands: list[str] = []
                self.pack_enabled = pack_enabled
                self.reload_lines = reload_lines or (
                    "Reloading!\n",
                    "[Server thread/INFO]: PACK_TEST_LOAD_OK\n",
                    "Loaded 1250 advancements\n",
                )
                self.stdout = self
                self.stdin = self

            def __iter__(self) -> Any:
                while True:
                    line = self.lines.get()
                    if line is None:
                        return
                    yield line

            def write(self, text: str) -> int:
                for command in text.splitlines():
                    self.commands.append(command)
                    if command == "datapack list enabled":
                        if self.pack_enabled:
                            self.lines.put(
                                "There are 2 data pack(s) enabled: "
                                "[vanilla (built-in)], "
                                "[file/pack-under-test (world)]\n"
                            )
                        else:
                            self.lines.put(
                                "There are 1 data pack(s) enabled: "
                                "[vanilla (built-in)]\n"
                            )
                    elif command == "reload":
                        for line in self.reload_lines:
                            self.lines.put(line)
                    elif command == "stop":
                        self.returncode = 0
                        self.lines.put("Stopping server\n")
                        self.lines.put(None)
                return len(text)

            def flush(self) -> None:
                return None

            def poll(self) -> int | None:
                return self.returncode

            def wait(self, timeout: int | None = None) -> int:
                if self.returncode is None:
                    raise AssertionError(f"process did not stop within {timeout}")
                return self.returncode

            def terminate(self) -> None:
                self.returncode = -15
                self.lines.put(None)

            def kill(self) -> None:
                self.returncode = -9
                self.lines.put(None)

        process = FakeProcess()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pack = root / "pack"
            pack.mkdir()
            jar = root / "server.jar"
            jar.write_bytes(b"jar")
            with (
                mock.patch.object(
                    HARNESS,
                    "fetch_release",
                    return_value=(jar, {}),
                ),
                mock.patch.object(
                    HARNESS.subprocess,
                    "Popen",
                    return_value=process,
                ),
            ):
                status, log = HARNESS.server_test(
                    "1.20.5",
                    pack,
                    "java",
                    root / "cache",
                    2,
                    True,
                    ["PACK_TEST_LOAD_OK"],
                )

        self.assertEqual(0, status)
        self.assertIn("PACK_TEST_LOAD_OK", log)
        self.assertEqual(
            [
                "datapack list enabled",
                "reload",
                "datapack list enabled",
                "stop",
            ],
            process.commands,
        )

        failed_process = FakeProcess(pack_enabled=False)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pack = root / "pack"
            pack.mkdir()
            jar = root / "server.jar"
            jar.write_bytes(b"jar")
            with (
                mock.patch.object(
                    HARNESS,
                    "fetch_release",
                    return_value=(jar, {}),
                ),
                mock.patch.object(
                    HARNESS.subprocess,
                    "Popen",
                    return_value=failed_process,
                ),
            ):
                with self.assertRaises(HARNESS.ServerTestError) as raised:
                    HARNESS.server_test(
                        "1.20.5",
                        pack,
                        "java",
                        root / "cache",
                        2,
                        True,
                    )

        self.assertIn("Done (1.0s)", raised.exception.log)
        self.assertIn(
            "file/pack-under-test is absent",
            raised.exception.log,
        )

        failure_cases = (
            (
                FakeProcess(reload_lines=("Reloading!\n",)),
                0.05,
                "reload completion",
            ),
            (
                FakeProcess(
                    reload_lines=(
                        "Reloading!\n",
                        "Couldn't load function example:test\n",
                    )
                ),
                2,
                "couldn't load",
            ),
        )
        for failed_process, timeout, expected in failure_cases:
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                pack = root / "pack"
                pack.mkdir()
                jar = root / "server.jar"
                jar.write_bytes(b"jar")
                with (
                    mock.patch.object(
                        HARNESS,
                        "fetch_release",
                        return_value=(jar, {}),
                    ),
                    mock.patch.object(
                        HARNESS.subprocess,
                        "Popen",
                        return_value=failed_process,
                    ),
                ):
                    with self.assertRaises(HARNESS.ServerTestError) as raised:
                        HARNESS.server_test(
                            "1.20.5",
                            pack,
                            "java",
                            root / "cache",
                            timeout,
                            True,
                        )
                self.assertIn(expected, raised.exception.log.lower())

    def test_main_saves_server_log_when_server_test_raises(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            log_path = Path(temporary) / "nested" / "server.log"
            error = HARNESS.ServerTestError(
                "reload completion timed out",
                "Reloading!\npartial server output\n",
            )
            with mock.patch.object(
                HARNESS,
                "server_test",
                side_effect=error,
            ), contextlib.redirect_stderr(io.StringIO()):
                status = HARNESS.main(
                    [
                        "server-test",
                        "1.20.5",
                        "unused-pack",
                        "--accept-eula",
                        "--log",
                        str(log_path),
                    ]
                )

            self.assertEqual(1, status)
            self.assertEqual(error.log, log_path.read_text(encoding="utf-8"))
            self.assertIn("partial server output", error.log)
            self.assertIn("reload completion timed out", error.log)


if __name__ == "__main__":
    unittest.main()
