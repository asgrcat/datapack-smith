---
type: "Playbook"
title: "バニラのデータパックをGameTestで検証する"
description: "Java Editionのデータパック向けにGameTestを作り、隔離した環境で実行して、機能や移行後の振る舞いを検証する手順。"
tags: ["minecraft-java", "gametest", "validation", "migration"]
sources: [{"id": "mojang-java-1-21-5-gametest", "resource": "https://www.minecraft.net/en-us/article/minecraft-java-edition-1-21-5", "title": "Mojang: Java Edition 1.21.5 — Game Tests"}, {"resource": "/reference/recipes-loot-and-tests.md", "title": "recipe、loot、item modifier、GameTest"}, {"resource": "/harness.md", "title": "実行ハーネス"}]
---

# バニラのデータパックをGameTestで検証する

Java Edition 1.21.5以降では、テストをデータパックに含め、公式server JARで実行できます。`test_instance`、構造NBT、Test Blockを使って、特定のfunctionを実行した後のblockやscoreなど、再現可能な期待結果を調べます。対象の収録済みゲームIDを確定し、[GameTestの書式](reference/recipes-loot-and-tests.md#gametest)でそのバージョンのfieldを選びます。[^mojang-java-1-21-5-gametest]

## テストを作る

1. 1件のテストにつき、前提・操作・期待結果を決めます。移行の場合は、同じ条件で何が維持されるべきかを先に決めます。たとえば初期化を2回呼び、保存済みスコアが初期値で上書きされないことを確認します。
2. `data/<namespace>/test_instance/<id>.json` と `data/<namespace>/structure/<path>.nbt` を置きます。構造NBTは対象バージョンの隔離したクリエイティブworldで作り、構造ブロックなどで保存します。配布packと分ける場合はテスト用packにも対象バージョンに合う `pack.mcmeta` を置き、実行時に両方を渡します。
3. `minecraft:block_based` の構造内にStartとAcceptのTest Blockを置きます。Startのレッドストーン信号で操作を始め、期待結果を満たした場合だけAcceptを給電します。Failブロックを使えば不一致を即時に報告できます。前処理や後片付けが必要な場合は対象バージョンの `test_environment` を使い、他のテストとscoreboardやstorageを共有する場合は相互に影響しないようにします。[^mojang-java-1-21-5-gametest]

### 1.21.5向けの最小例

`data/example/test_instance/smoke.json` の例です。

```json
{
  "type": "minecraft:block_based",
  "environment": "minecraft:default",
  "structure": "example:tests/smoke",
  "max_ticks": 100
}
```

`data/example/structure/tests/smoke.nbt` は、同じ高さで西から東へStart、インパルス型コマンドブロック、空き1マス、Acceptが並ぶ構造として保存します。コマンドブロックは動力が必要な設定にして `function example:tests/smoke` を指定します。`data/example/function/tests/smoke.mcfunction` は次の1行です。Startで起動し、コマンドブロックの東隣に置いたレッドストーンブロックがAcceptへ給電すれば成功です。

```mcfunction
setblock ~1 ~ ~ minecraft:redstone_block
```

この構造を機能テストに使う場合は、functionで対象の処理を呼び、期待値を調べる `execute if` を通過した場合に給電します。対象コマンドの実行位置はコマンドブロックの位置に基づくため、相対座標を変更した場合は給電位置も確認します。誤った期待値でも失敗することを一度確かめると、Acceptが操作と無関係に動いていないことを確認できます。

## 実行して結果を確認する

[ハーネスの設定](harness.md)に従って `DATAPACK_SMITH_ROOT` を設定し、対象バージョン用のJavaを選びます。利用者が実サーバーを使う検証とEULAへの同意を判断した場合に `--accept-eula` を付けます。

```bash
python3 "$DATAPACK_SMITH_ROOT/tools/datapack_harness.py" gametest 1.21.5 path/to/pack \
  --test-pack path/to/test-pack \
  --tests 'example:smoke' \
  --report build/gametest.xml \
  --log build/gametest.log \
  --accept-eula
```

テストを同じpackに含める場合は `--test-pack` を省略します。複数件の実行には `--tests 'example:*'` のように名前空間を絞ります。判定には今回の終了コードとJUnit XMLを使います。0件、XMLが出ていない場合、テストの失敗は成功として扱いません。移行の前後で同じ期待値を検証できる場合は、各ゲームバージョン用にテストを用意し、別々のreport pathへ保存します。旧ワールドの状態引き継ぎやマルチプレイを確認する場合は、対応する専用テストも実行します。

[^mojang-java-1-21-5-gametest]: [Mojang: Java Edition 1.21.5 — Game Tests](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-21-5)
