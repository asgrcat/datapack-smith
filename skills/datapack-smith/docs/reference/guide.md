---
type: "Playbook"
title: "データパック書式リファレンス"
description: "データ種別ごとの配置、field、値型、既定値と参照関係を調べる入口。"
tags: ["minecraft-java", "reference"]
sources: [{"resource": "/sources.md", "title": "資料と検証方針", "id": "source-d11281c5d9"}]
---

# データパック書式リファレンス

26.4開発バージョンを明示指定する場合は対象に応じて[Snapshot 1](../snapshots/26.4-snapshot-1.md)、[Snapshot 2](../snapshots/26.4-snapshot-2.md)、[Snapshot 3](../snapshots/26.4-snapshot-3.md)、[Snapshot 4](../snapshots/26.4-snapshot-4.md)、[Snapshot 5](../snapshots/26.4-snapshot-5.md)、[Snapshot 6](../snapshots/26.4-snapshot-6.md)、[Snapshot 7](../snapshots/26.4-snapshot-7.md)、[Snapshot 8](../snapshots/26.4-snapshot-8.md)、[Snapshot 9](../snapshots/26.4-snapshot-9.md)、[Snapshot 10](../snapshots/26.4-snapshot-10.md)、[Pre-Release 1](../snapshots/26.4-pre-1.md)、[Pre-Release 2](../snapshots/26.4-pre-2.md)、[Pre-Release 3](../snapshots/26.4-pre-3.md)、[Release Candidate 1](../snapshots/26.4-rc-1.md)、[Release Candidate 2](../snapshots/26.4-rc-2.md)の差分を追加適用します。正式リリースの仕様とは区別します。

このディレクトリは、Java Edition 1.13から26.4までの正式リリースを対象に、データパックの配置、書式、パラメータ、参照関係を人間が追える形でまとめます。対象バージョンの差分は [`../versions/catalog.md`](../versions/catalog.md)、完全なコマンド木とregistry IDは対象バージョンの公式server JARが生成するreportを正本とします。

正式26.4は[確定仕様と移行表](26.4-migration.md)、正式26.3は[26.3の確定仕様](26.3-migration.md)を入口に、下記の専門ページを使います。各例は記載された対象バージョンに従います。

正式26.4とSnapshot 9以降のDispenserは[データ駆動behavior](dispense-behaviors.md)を参照します。registry、item componentと動作順序をここで確認します。

## 読み方

1. [`../versions/catalog.md`](../versions/catalog.md) で対象バージョンを完全一致させる
2. 対象バージョンファイルでdata pack formatと単数形・複数形のディレクトリ境界を確定する
3. このリファレンスで配置、共通構造、パラメータの意味を確認する
4. `type`で分岐するcodecは、対象バージョンの同じ`type`を持つvanilla JSONと照合する
5. `/reload`、server再起動、必要なら新規worldまたは未生成chunkで検証する

「26.2の例」は、そのまま古い正式リリースへコピーしません。各ページの「バージョン境界」を先に適用します。

## 文書一覧

| 文書 | 対象 |
|---|---|
| [`versioned-json.md`](versioned-json.md) | 対象versionとconsumerからJSONキー・値型・配置を選ぶ境界表と対比例 |
| [`26.3-migration.md`](26.3-migration.md) | 正式26.3のfield・配置・recipe・worldgen確定仕様、26.2からの移行 |
| [`pack-and-paths.md`](pack-and-paths.md) | `pack.mcmeta`、namespace、resource location、ディレクトリ、tag、overlay |
| [`command-tree.md`](command-tree.md) | `commands.json`、argument parser、構文分岐、result検証 |
| [`command-arguments-and-selectors.md`](command-arguments-and-selectors.md) | 座標、範囲、resource location、selector、block state、item stack、macro |
| [`scoreboards-and-results.md`](scoreboards-and-results.md) | objective、score holder、整数演算、success、result、`execute store` |
| [`nbt-snbt-and-data.md`](nbt-snbt-and-data.md) | NBT型、SNBT、NBT path、`/data`、storage、item境界 |
| [`text-components.md`](text-components.md) | text componentの内容、style、event、JSON／SNBT境界 |
| [`registry-elements.md`](registry-elements.md) | registry ID、tag、inline entry、list、holder set、参照の安定性 |
| [`number-providers.md`](number-providers.md) | 正式26.3のcontext依存number provider、四則演算、丸め、三角関数、分岐、失敗条件とpre-3の演算変更 |
| [`slot-sources.md`](slot-sources.md) | 1.21.11／26.3のslot source、command・lootとの接続、全type |
| [`block-transformation.md`](block-transformation.md) | block transformer、block state provider、rule、配置、migration |
| [`damage-system.md`](damage-system.md) | damage type、分類tag、source、predicate、item・enchantmentとの接続 |
| [`structures-and-jigsaw.md`](structures-and-jigsaw.md) | structure NBT、template pool、processor、structure set、jigsaw、GameTest |
| [`dialogs-and-actions.md`](dialogs-and-actions.md) | 1.21.6以降のdialog、body、input、button、dynamic action、安全性 |
| [`sounds-and-particles.md`](sounds-and-particles.md) | `playsound`、`stopsound`、`particle`、resource pack境界、負荷 |
| [`world-and-environment.md`](world-and-environment.md) | `dimension`、`dimension_type`、biome、environment attributes、timeline、world clock |
| [`registry-formats.md`](registry-formats.md) | 26.2でデータパックから定義できるregistry entryの配置とパラメータ |
| [`components-and-predicates.md`](components-and-predicates.md) | item stack、data component、entity component、predicate、advancement条件 |
| [`recipes-loot-and-tests.md`](recipes-loot-and-tests.md) | recipe、loot table、item modifier、GameTest |
| [`worldgen.md`](worldgen.md) | biome、feature、placement、noise、structure、dimension generator |
| [`coverage.md`](coverage.md) | 26.3の全データ種別、26.2履歴、説明先・正本・検証方法の対応表 |

コマンドの字句、引数、実行文脈は [`../commands.md`](../commands.md) と [`../execution-model.md`](../execution-model.md) を使います。状態の保存は [`../state-management.md`](../state-management.md)、バージョンをまたぐpackは [`../compatibility.md`](../compatibility.md) を使います。

## パラメータ表の規則

各表では次の表記を使います。

| 表記 | 意味 |
|---|---|
| 必須 | 省略すると対象codecを読み込めない |
| 任意 | 省略可能。既定値が分かる場合は表へ記載 |
| 条件付き | `type`や別フィールドにより必要性が変わる |
| ID | `namespace:path`形式のresource location |
| ID／list／tag | 単一ID、IDの配列、または`#namespace:path`のtag参照 |
| text component | 対象バージョンのtext component表現。1.21.5以降のcommandとJSONを混同しない |
| item stack | item ID、count、data component mapを持つ対象バージョン固有のitem stack |
| number provider | 定数または`type`付きの数値provider。利用可能な型はregistry reportで制限する |

必須性や既定値をvanilla JSONの出現頻度だけで推測しません。公式リリースノートに明記がないcodecは、同型のvanilla JSONを最小化し、対象serverのreload結果で確定します。

## 網羅性の層

このリファレンスは、次の3層を組み合わせます。

1. **人間向け説明**: 配置、fieldの役割、値の型、既定値、相互参照、代表例
2. **機械生成された正本**: `commands.json`、`registries.json`、`datapack.json`、block/component report
3. **実際にcodecを通る例**: `generated/data/minecraft/`のvanilla JSON

Minecraftのcodecは`type`ごとに分岐し、正式リリース間でfieldが変わります。Markdownだけへ全分岐を複製すると正本と乖離するため、各ページは「構造と意味」を説明し、利用可能なIDと最終的な分岐は公式server JARの生成物で閉じます。

## 26.3の正本を生成する

```bash
python3 "$DATAPACK_SMITH_ROOT/tools/datapack_harness.py" reports 26.3 \
  --cache-dir .cache/minecraft \
  --output build/minecraft/26.3/generated \
  --java /path/to/java25
```

重要な出力:

| 出力 | 確定できる内容 |
|---|---|
| `reports/datapack.json` | データパックから要素を定義できるregistry、tag対応、安定性 |
| `reports/commands.json` | 全コマンド分岐、argument parser、実行可能node |
| `reports/registries.json` | 全registryとentry ID |
| `reports/minecraft/components/item/` | vanilla itemの既定component |
| `data/minecraft/` | 26.3のcodecで生成されたvanilla resource |

生成物は文書へcommitしません。対象バージョンごとに再生成します。
