---
type: "Playbook"
title: "既存データパックのバージョン移行"
description: "次の正式リリースまたは指定バージョンまでの移行経路を解決し、既存packを更新・検証する手順。"
tags: ["minecraft-java", "migration", "compatibility"]
sources: [{"resource": "/versions/catalog.md", "title": "正式リリースプロファイル一覧"}, {"resource": "/snapshots/catalog.md", "title": "開発バージョンプロファイル一覧"}, {"resource": "/validation.md", "title": "公式JARによる検証"}]
---

# 既存データパックのバージョン移行

既存packを次の正式リリース、または指定された新しいバージョンへ移す手順です。同じpackを複数バージョンへ配る場合は、移行先の修正とあわせて[互換性と複数バージョン対応](compatibility.md)を確認します。

## 移行元と移行先を確定する

1. ユーザーの指定と、既存の `datapack-project.json`、リポジトリの文書や検証記録から、現在のpackが対象とするゲームIDを確認します。明示された移行元・移行先とproject設定が食い違う場合は、packと設定の履歴を調べます。`pack_format`しか手掛かりがなく移行元を一意に決められない場合は、確認を取ります。
2. 「次のバージョン」への移行は、次の収録済み正式リリースを選びます。具体的な移行先が指定されていれば、そのIDを完全一致で解決します。開発バージョンを含む経路では両端のゲームIDを指定します。
3. `migration-path` で移行経路を取得します。CLIを使えない場合は、[正式](versions/index.md)／[開発](snapshots/index.md)プロファイルの `inherits` をたどります。「次の正式リリース」は、移行元を直接の `inherits` とする正式プロファイルです。指定された移行先から移行元までさかのぼって順序を反転すると、適用する差分が揃います。経路がない場合は、その組み合わせの差分が未収録であることを伝えます。

コマンド例では、[ハーネスの手順](harness.md)に従って `DATAPACK_SMITH_ROOT` を設定します。

```bash
python3 "$DATAPACK_SMITH_ROOT/tools/datapack_harness.py" migration-path 1.20.4
python3 "$DATAPACK_SMITH_ROOT/tools/datapack_harness.py" migration-path 1.20.4 1.21
```

2つ目の例では `1.20.4 → 1.20.5 → 1.20.6 → 1.21` の順で確認します。[1.20.5](versions/1.20.5.md)のitem NBTからcomponentへの変更と、[1.21](versions/1.21.md)のディレクトリ名やJSONの変更の両方が対象です。途中の `1.20.6` も一つの段階として読みます。

## packに影響する変更を適用する

1. 移行元のpack構成を確認します。`pack.mcmeta`、overlay、`data/`、外部packへの依存、load/tickの入口、保存済みのscoreboardやstorageといった永続状態を調べます。
2. 各段階の移行先プロファイルを読み、実際に使っている構文・resourceと照合します。formatが同じ段階でも、コマンドやNBT、registry ID、配置、JSONの型・既定値、動作修正を確認します。[バージョン別JSON](reference/versioned-json.md)でconsumerとJSON pathを特定し、正式 `26.3` への段階では[26.2からの移行表](reference/26.3-migration.md)も参照します。詳細の確定には移行先のMojang公式資料と正確なバージョンのJARのreport・バニラデータを使います。
3. 確認した差分を反映し、最終バージョン向けのpackにします。既存のresource ID、依存関係、振る舞いをできる限り保ち、移動や名称変更に伴う参照元とmetadataも更新します。中間バージョンの制約は変更の経緯として使い、最終的な構文は移行先のプロファイルを適用します。仕様が確定できない箇所は未解決として示します。
4. pack固有の永続データ形式が変わる場合は、[状態管理](state-management.md#schema-versionとmigration)に従います。移行元から途中のバージョンを飛ばしても必要な変換が順に走り、reloadや中断後の再実行でも変換済みデータを壊さないようにします。旧ワールドでの挙動は隔離したコピーで確認します。

## 移行先で検証する

既存project設定はpackの変更とあわせて `target_version` を移行先へ更新し、対応範囲やreportの参照先も必要に応じて揃えます。開発バージョンを対象にする設定は[ハーネスのproject設定](harness.md#0-project設定)に従います。`project-check` と `validate-project` で移行先のpackを検査し、要求レベルと環境に応じて、同じゲームIDのserver reloadと、load/tick・主要機能・既存状態の引き継ぎを検証します。

結果には移行元と移行先、通過したバージョン、packへの変更、未解決箇所、実行済みの検証と実施できなかった検証を含めます。調査だけの依頼では、移行経路と対象ファイルへの影響を示します。

移行先が1.21.5以降で初期化や永続状態の振る舞いを確認する場合は、[GameTest](gametest.md)で同じ期待結果を再検証できます。
