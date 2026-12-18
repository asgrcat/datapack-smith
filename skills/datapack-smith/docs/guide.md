---
type: "Playbook"
title: "Datapack Smith仕様リファレンス"
description: "対象バージョンの選択、仕様の参照順序、実装と検証の進め方。"
tags: ["minecraft-java", "guide"]
sources: [{"resource": "/sources.md", "title": "資料と検証方針", "id": "source-d11281c5d9"}]
---

# Datapack Smith仕様リファレンス

このディレクトリは、データパックが正式導入された Java Edition 1.13 から 26.4.1 までの正式リリースと、[開発バージョン索引](snapshots/catalog.md)に掲載した開発バージョンを対象にした実装用の仕様索引です。開発バージョンは収録済みlauncher IDへ完全一致する場合だけ扱い、正式リリースとは分離します。Bedrock Edition、Mod ローダー固有仕様、リソースパックだけの仕様は対象外です。

最新の正式リリースは [`26.4.1`](versions/26.4.1.md) です。[26.4とRC 4からの切り替え手順](versions/26.4.1.md#互換性)を参照できます。[26.3からの移行](reference/26.4-migration.md)と[26.3の確定仕様](reference/26.3-migration.md)を対象に応じて使います。開発バージョンは明示指定時だけ参照します。最新収録開発バージョンは [`26.4.1-rc-4`](snapshots/26.4.1-rc-4.md) です。
この`docs`は[OKF v0.2 knowledge bundle](okf.md)です。[index.md](index.md)から、各conceptの`title`・`description`・`tags`を使って参照先を選びます。正式／開発の発見には[正式索引](versions/index.md)と[開発索引](snapshots/index.md)、詳細には[書式索引](reference/index.md)と[JSON family索引](json-parameters/index.md)を使います。

## 最短の使い方

新規packを実際に組み立てる入口は[実装設計](implementation-contract.md)と[完全例](worked-example.md)、JSONキーを対象バージョンで選ぶ入口は[バージョン別JSON](reference/versioned-json.md)です。既存packの不具合は[診断手順](troubleshooting.md)から切り分けます。

特定の症状に限らず既存packや変更差分から不具合を探す場合は、[バグのレビュー手順](bug-review.md)を参照します。

既存packを次の正式リリース、または指定バージョンまで更新する場合は、[バージョン移行手順](migration.md)から始めます。

バニラのデータパックの振る舞いを自動検証する場合は、[GameTestの作成と実行](gametest.md)を参照します。

Agent Skillから参照する場合も、次の順序で対象仕様を決定します。

1. 利用者repositoryの `datapack-project.json` を `project-check` する
2. [`versions/catalog.md`](versions/catalog.md) または [`snapshots/catalog.md`](snapshots/catalog.md) から完全一致する対象ゲームバージョンを解決する
3. 対象バージョンファイルの `data_pack_format`、ディレクトリ名、破壊的変更を固定する
4. [`commands.md`](commands.md) と [`json-formats.md`](json-formats.md) のうち、対象バージョンで利用可能と明記された構文だけを使う
5. fieldの型、既定値、参照関係は [`reference/guide.md`](reference/guide.md) から該当する書式リファレンスを選ぶ
6. 複雑な処理では [`execution-model.md`](execution-model.md) と [`state-management.md`](state-management.md) で実行文脈・永続状態を設計する
7. 追加block/entityを企画へ使う場合は [`content-hooks.md`](content-hooks.md) から観測・制御手段を選ぶ
8. 複数バージョン対応なら [`compatibility.md`](compatibility.md) に従い、共通部分と overlay を分ける
9. project設定が要求する検証levelまで実行し、未実施の上位levelを明記する

「最新の構文を古いバージョン向けに書き戻す」より、対象バージョンの仕様を最初から選ぶことを優先してください。`pack_format` が同じでも、コマンド、NBT、レジストリ、JSON の意味が変わる場合があります。

## 文書の役割

| 文書 | 用途 |
|---|---|
| [`versions/catalog.md`](versions/catalog.md) | 全正式リリース、公開日、data pack format の対応表 |
| [`snapshots/catalog.md`](snapshots/catalog.md) | 収録済み開発バージョン、公開日、data pack format の対応表 |
| [`versions/<version>.md`](versions/catalog.md) | そのゲームバージョンの確定プロファイル、前バージョンとの差分、互換性 |
| [`ai-authoring.md`](ai-authoring.md) | AIがバージョンを解決し、ファイルを生成する決定手順 |
| [`implementation-contract.md`](implementation-contract.md) | 要件、入口、状態、resource依存、運用、受入条件の決定 |
| [`worked-example.md`](worked-example.md) | 全fileを同梱した1.21.5向けpack、実行手順、機能testの期待値 |
| [`troubleshooting.md`](troubleshooting.md) | load・実行・移行の症状から確認箇所を特定 |
| [`commands.md`](commands.md) | `.mcfunction` の書式、引数、実行文脈、コマンドのバージョン境界 |
| [`json-parameters/guide.md`](json-parameters/guide.md) | 主要なデータ駆動JSONの値の意味、全正式リリース境界、JARカタログ |
| [`execution-model.md`](execution-model.md) | executor、位置、分岐、function結果、load/tick/scheduleの細かな挙動 |
| [`reference/guide.md`](reference/guide.md) | 配置、field、値型、既定値、参照関係をデータ種別ごとに引く詳細リファレンス |
| [`state-management.md`](state-management.md) | scoreboard、storage、entity tag、永続性、migration |
| [`advancements.md`](advancements.md) | criteria、requirements、reward、grant/revoke、player event |
| [`json-formats.md`](json-formats.md) | `pack.mcmeta` と全データ種別の配置・JSON/SNBT の基本形 |
| [`content-hooks.md`](content-hooks.md) | 追加block/entity/itemと観測・制御手段、データパック企画の着眼点 |
| [`gameplay-requirements.md`](gameplay-requirements.md) | 共同eventを例にした複合要件の可否、状態遷移、競合、cleanup |
| [`implementation-patterns.md`](implementation-patterns.md) | 状態機械、timer、event queue、API、性能、testの実装パターン |
| [`harness.md`](harness.md) | バージョン解決、JAR/SHA-1、report生成、静的検査、server reloadの実行方法 |
| [`compatibility.md`](compatibility.md) | 後方互換、前方互換、overlay、移行方針 |
| [`validation.md`](validation.md) | 公式 JAR から正確なコマンド木・レジストリ・vanilla JSON を得る方法 |
| [`sources.md`](sources.md) | 採用した一次資料と Minecraft Wiki の使い分け |

`reference/guide.md`から、コマンド引数、scoreboard、NBT／SNBT、text component、registry、number provider、slot source、block変換、damage、structure、dialog、サウンド／パーティクルの専門ページを選びます。ここには個別referenceを重複掲載しません。

## 目的別の参照経路

### 最小pack

`versions/<version>.md` → `commands.md` → `json-formats.md` → `json-parameters/guide.md` → `reference/guide.md` → `validation.md`

対象バージョンで読み込める最小packを作り、構文・配置・JSON codecを確認します。各JSON familyは、パラメータ索引でデータ型とgameplay判定を分けてから対象バージョンのfieldを選びます。

### 状態を持つpack

上記に `execution-model.md`、`state-management.md`、`advancements.md` を加えます。

player別状態、event駆動、timer、function結果、reload・再起動後の永続性まで設計します。

### 複合要件を持つpack

`content-hooks.md` からvanilla gameplay要素を選び、複合要件は `gameplay-requirements.md` で可否を判定し、`implementation-patterns.md` に従ってmigration、API、性能上限、GameTestを含めます。

完了条件は「構文が通る」だけでなく、対象0件・複数対象・chunk unload・multiplayer・旧world更新で挙動が定義されていることです。

## 実行ハーネス

`DATAPACK_SMITH_ROOT`はこのskillの`SKILL.md`がある絶対pathです。利用者repositoryのrootで一度設定します。配布元をcheckoutした場合も、repository直下ではなく`skills/datapack-smith`を指定します。

```bash
DATAPACK_SMITH_ROOT='/absolute/path/to/datapack-smith'
```

以降のCLI例はこの変数を使い、project・pack・cache・reportの相対pathは利用者の作業先に置きます。`project-check`と`validate-project`で設定内のpathを解決する基準は、cwdではなくproject fileのあるdirectoryです。

最初にprofile schemaと継承を検査します。

```bash
python3 "$DATAPACK_SMITH_ROOT/tools/datapack_harness.py" profiles
python3 "$DATAPACK_SMITH_ROOT/tools/datapack_harness.py" resolve 1.20.5
```

project設定、公式JARの任意取得、report生成、pack静的検査、server reloadまでの手順は [`harness.md`](harness.md) を参照してください。

## AI が対象バージョンを決める規則

入力にゲームバージョンがある場合、次の順序を変えてはいけません。

1. 文字列を収録済みIDとして完全一致させる。`1.20` と `1.20.1`、`26.1` と `1.26.1`、`26.3` と `26.3-rc-3` は別物である
2. 対応するバージョンファイルの YAML front matter を読み、`data_pack_format` と `directory_schema` を採用する
3. `inherits` はmetadataと規則の履歴追跡に使い、生成へ適用するのは対象バージョン自体の `AI 生成規則` だけとする。コマンド・registry・vanilla JSONの機械判定は自然言語の見出しでなく、対象バージョンのJARのreport/dataで確定する
4. 未指定の機能を、対象バージョンより後に導入されたという理由だけで代替実装なしに使わない
5. 対象バージョンより新しい公式例を流用する場合、コマンド木、フォルダ名、JSON フィールド、ID、NBT、item component をすべて対象バージョンへ変換する
6. 検証できない構文を推測で出力せず、対象バージョン server JAR の `generated/reports/commands.json` または vanilla data を参照する

## 重要な境界

| ゲームバージョン | 形式 | 実装上の境界 |
|---|---:|---|
| 1.13 | 4 | データパック正式導入、Brigadier ベースのコマンド体系 |
| 1.15 | 5 | predicate JSON |
| 1.16 | 5 | カスタムdimension/dimension typeの初期experimental schema |
| 1.16.2 | 6 | カスタムworldgen registry folder群を拡大 |
| 1.17 | 7 | `/replaceitem` を `/item` へ置換 |
| 1.18.2 | 9 | configured structure と `/locate` の変更 |
| 1.19 | 10 | `pack.mcmeta` filter、`/place`、`/locatebiome` 統合 |
| 1.19.4 | 12 | damage type レジストリ |
| 1.20 | 15 | sign NBT、predicate/advancement の破壊的変更 |
| 1.20.2 | 18 | function macro、行継続、overlay |
| 1.20.3 | 26 | `return` と function の結果、厳格な text component |
| 1.20.5 | 41 | item NBT から structured data components へ |
| 1.21 | 48 | データフォルダ名を原則単数形へ変更、enchantment 等をデータ駆動化 |
| 1.21.5 | 71 | text component の SNBT 化、entity/equipment NBT の大改編 |
| 1.21.6 | 80 | dialog、waypoint、`/version`、`/datapack create` |
| 1.21.9 | 88.0 | pack format の minor バージョンと新しい `pack.mcmeta` 範囲指定 |
| 1.21.11 | 94.1 | gamerule の namespaced snake_case 化、timeline、slot source |
| 26.1 | 101.1 | 年ベースのゲームバージョン番号、world clock、trade/variant のデータ駆動化 |
| 26.2 | 107.1 | entity predicate の component-map 化と厳格化 |
| 26.3 | 121.0 | context依存integer／float provider、compute、brewing、参照統一、worldgen再編 |
| 26.4 | 129.0 | Dispenserのデータ駆動化、context検証、fluid state、Ice Cavesとworldgenの変更 |
| 26.4.1 | 129.0 | 旧チャンクの移行修正、構造NBTのDataVersion 5141 |
| 26.3-snapshot-1〜26.3-rc-3（履歴） | 108.0〜121.0 | slot source、worldgen再編、brewing、loot/predicate参照統一、block state／map／animation変更、block transformer registry化、computeコマンド、number providerの整数／float分割、structure tag改名（開発中） |

## 完全性の意味

このリポジトリで「網羅」は、正式リリースと収録済み開発バージョンごとに次を一意に決められることを指します。

- pack metadata とフォルダ構造
- `.mcfunction` の字句規則と、使用可能なコマンド/引数
- JSON データ種別、配置、主要な最小形
- バージョンをまたぐ追加・変更・削除と移行上の注意
- server JAR から、そのバージョンの完全なコマンド木・レジストリ・vanilla 例を再生成する方法

ゲーム内の全 block/item/entity ID や、worldgen の全組合せを Markdown に複製はしません。これらはバージョンごとに数と内容が変わるため、公式 JAR が生成するレポートと vanilla data を正本とします。
