---
type: "Playbook"
title: "開発バージョン索引"
description: "収録済み開発バージョンの公開日、data pack formatと完全一致プロファイルの対応表。"
tags: ["minecraft-java", "snapshots"]
sources: [{"id": "source-9c296fb69d", "resource": "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json", "title": "Mojang 公式 version manifest v2"}, {"id": "source-e83de81a07", "resource": "https://minecraft.wiki/w/Java_Edition_26.3", "title": "Minecraft Wiki: Java Edition 26.3"}]
---

# 開発バージョン索引

正式リリース向け生成は[正式リリース索引](../versions/catalog.md)から対象を選びます。26.4.1の開発系列は履歴として参照できます。[正式26.4.1](../versions/26.4.1.md)に切り替える手順も収録しています。最新収録開発バージョンは [`26.4.1-rc-4`](26.4.1-rc-4.md) です。明示指定されたlauncher IDを下表から選びます。26.3開発バージョンは再現・移行用の履歴として保存しています。[^source-9c296fb69d][^source-e83de81a07]

このディレクトリは Java Editionの収録済みsnapshot、pre-release、release candidateを、Mojang 公式 version manifest の ID へ完全一致させて扱います。開発バージョンは仕様変更・削除や world 破損の可能性があるため、正式リリースの [`../versions/catalog.md`](../versions/catalog.md) とは分離しています。version manifestではいずれも`type: snapshot`です。

各開発系列の最初のファイルは直前の正式リリースを、後続は直前の開発プロファイルを `inherits` し、その開発バージョンでの累積仕様を解決できます。`release_date` はこのディレクトリでは対象開発バージョンの公開日を表します。

## 26.4.1 開発バージョン

| launcher ID | 公開日 | data pack format | 継承元 |
|---|---:|---:|---|
| [`26.4.1-rc-1`](26.4.1-rc-1.md) | 2026-12-10 | 129.0 | [26.4](../versions/26.4.md) |
| [`26.4.1-rc-2`](26.4.1-rc-2.md) | 2026-12-14 | 129.0 | [26.4.1-rc-1](26.4.1-rc-1.md) |
| [`26.4.1-rc-3`](26.4.1-rc-3.md) | 2026-12-15 | 129.0 | [26.4.1-rc-2](26.4.1-rc-2.md) |
| [`26.4.1-rc-4`](26.4.1-rc-4.md) | 2026-12-16 | 129.0 | [26.4.1-rc-3](26.4.1-rc-3.md) |

## 26.4 開発バージョン

| launcher ID | 公開日 | data pack format | 継承元 |
|---|---:|---:|---|
| [`26.4-snapshot-1`](26.4-snapshot-1.md) | 2026-09-22 | 122.0 | 26.3 |
| [`26.4-snapshot-2`](26.4-snapshot-2.md) | 2026-09-29 | 122.1 | 26.4-snapshot-1 |
| [`26.4-snapshot-3`](26.4-snapshot-3.md) | 2026-10-06 | 123.0 | 26.4-snapshot-2 |
| [`26.4-snapshot-4`](26.4-snapshot-4.md) | 2026-10-13 | 124.0 | 26.4-snapshot-3 |
| [`26.4-snapshot-5`](26.4-snapshot-5.md) | 2026-10-20 | 125.0 | 26.4-snapshot-4 |
| [`26.4-snapshot-6`](26.4-snapshot-6.md) | 2026-10-27 | 125.1 | 26.4-snapshot-5 |
| [`26.4-snapshot-7`](26.4-snapshot-7.md) | 2026-11-03 | 126.0 | 26.4-snapshot-6 |
| [`26.4-snapshot-8`](26.4-snapshot-8.md) | 2026-11-10 | 127.0 | 26.4-snapshot-7 |
| [`26.4-snapshot-9`](26.4-snapshot-9.md) | 2026-11-17 | 128.0 | 26.4-snapshot-8 |
| [`26.4-snapshot-10`](26.4-snapshot-10.md) | 2026-11-17 | 128.0 | 26.4-snapshot-9 |
| [`26.4-pre-1`](26.4-pre-1.md) | 2026-11-24 | 128.1 | 26.4-snapshot-10 |
| [`26.4-pre-2`](26.4-pre-2.md) | 2026-11-27 | 128.2 | 26.4-pre-1 |
| [`26.4-pre-3`](26.4-pre-3.md) | 2026-12-01 | 128.2 | 26.4-pre-2 |
| [`26.4-rc-1`](26.4-rc-1.md) | 2026-12-03 | 129.0 | 26.4-pre-3 |
| [`26.4-rc-2`](26.4-rc-2.md) | 2026-12-07 | 129.0 | 26.4-rc-1 |

## 26.3 開発バージョン履歴

| launcher ID | 公開日 | data pack format | 継承元 |
|---|---:|---:|---|
| [`26.3-snapshot-1`](26.3-snapshot-1.md) | 2026-06-23 | 108.0 | 26.2 |
| [`26.3-snapshot-2`](26.3-snapshot-2.md) | 2026-06-30 | 109.0 | 26.3-snapshot-1 |
| [`26.3-snapshot-3`](26.3-snapshot-3.md) | 2026-07-07 | 110.0 | 26.3-snapshot-2 |
| [`26.3-snapshot-4`](26.3-snapshot-4.md) | 2026-07-16 | 111.0 | 26.3-snapshot-3 |
| [`26.3-snapshot-5`](26.3-snapshot-5.md) | 2026-07-21 | 112.0 | 26.3-snapshot-4 |
| [`26.3-snapshot-6`](26.3-snapshot-6.md) | 2026-07-28 | 113.0 | 26.3-snapshot-5 |
| [`26.3-snapshot-7`](26.3-snapshot-7.md) | 2026-08-04 | 115.0 | 26.3-snapshot-6 |
| [`26.3-snapshot-8`](26.3-snapshot-8.md) | 2026-08-12 | 116.0 | 26.3-snapshot-7 |
| [`26.3-snapshot-9`](26.3-snapshot-9.md) | 2026-08-17 | 117.0 | 26.3-snapshot-8 |
| [`26.3-snapshot-10`](26.3-snapshot-10.md) | 2026-08-25 | 118.0 | 26.3-snapshot-9 |
| [`26.3-pre-1`](26.3-pre-1.md) | 2026-09-01 | 119.0 | 26.3-snapshot-10 |
| [`26.3-pre-2`](26.3-pre-2.md) | 2026-09-04 | 120.0 | 26.3-pre-1 |
| [`26.3-pre-3`](26.3-pre-3.md) | 2026-09-08 | 121.0 | 26.3-pre-2 |
| [`26.3-rc-1`](26.3-rc-1.md) | 2026-09-10 | 121.0 | 26.3-pre-3 |
| [`26.3-rc-2`](26.3-rc-2.md) | 2026-09-11 | 121.0 | 26.3-rc-1 |
| [`26.3-rc-3`](26.3-rc-3.md) | 2026-09-14 | 121.0 | 26.3-rc-2 |

## 使用上の制約

- `26.3`、`26.3-snapshot-10`、`26.3-pre-1`、`26.3-pre-2`、`26.3-pre-3`、`26.3-rc-1`、`26.3-rc-2`、`26.3-rc-3`を別のlauncher IDとして扱う
- 既存 world、本番 server、正式リリース用 pack の上書き検証に使わない
- `pack.mcmeta` は対象開発バージョンの format へ厳密に固定する
- 次の開発バージョンへ移るたびに公式 server JAR の report、reload、機能テストをやり直す
- 正式26.3は26.2から別の枝として確定済み。ここに保存したlauncher ID・format・仕様は上書きしない

## 出典

[^source-9c296fb69d]: [Mojang 公式 version manifest v2](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)
[^source-e83de81a07]: [Minecraft Wiki: Java Edition 26.3](https://minecraft.wiki/w/Java_Edition_26.3)
