# Knowledge更新履歴

## 2026-12-18

- **追加**: [正式26.4.1](versions/26.4.1.md)（format 129.0）を正式26.4の後継として収録。旧チャンクの修正とRC 4からの切り替え手順を記録。
- **検証**: 26.4およびRC 4と生成物10,466件が一致し、構造NBT 1,511件のDataVersionが5141へ更新されたことを確認。

## 2026-12-17

- **追加**: [26.4.1 Release Candidate 4](snapshots/26.4.1-rc-4.md)（format 129.0）をRC 3の後継として収録。Realmsのワールドリセット修正を記録。
- **検証**: RC 3と生成物10,466件が一致し、構造NBT 1,511件はDataVersionのみ5139から5140へ更新されたことを確認。

## 2026-12-16

- **追加**: [26.4.1 Release Candidate 3](snapshots/26.4.1-rc-3.md)（format 129.0）をRC 2の後継として収録。ソウルスピード装備時の画面表示修正を記録。
- **検証**: RC 2と生成物10,466件が一致し、構造NBT 1,511件はDataVersionのみ5138から5139へ更新されたことを確認。

## 2026-12-15

- **追加**: [26.4.1 Release Candidate 2](snapshots/26.4.1-rc-2.md)（format 129.0）をRC 1からの開発プロファイルとして収録。旧チャンクの天候・自然スポーン・地図表示の修正を記録。
- **検証**: RC 1と生成物10,466件が一致し、構造NBT 1,511件はDataVersionのみ5137から5138へ更新されたことを確認。チャンクの高さマップのdata fixを照合。

## 2026-12-11

- **追加**: [26.4.1 Release Candidate 1](snapshots/26.4.1-rc-1.md)（format 129.0）を正式26.4からの開発プロファイルとして収録。
- **検証**: 正式26.4と生成物10,466件が一致し、構造NBT 1,511件はDataVersionのみ5136から5137へ更新されたことを確認。

## 2026-12-09

- **追加**: [正式26.4](versions/26.4.md)（format 129.0）と[26.3からの移行](reference/26.4-migration.md)を収録。正式系列の継承を26.3からつなげ、開発IDは履歴として維持。
- **検証**: 26.3とRC 2の公式server JARを比較し、RC 2の生成物10,466ファイルと一致することを確認。構造NBT 1,511件のDataVersion更新（5135 → 5136）、射出codecの値域とMinecraft Wikiを照合。

## 2026-12-08

- **追加**: [26.4 Release Candidate 2](snapshots/26.4-rc-2.md)（format 129.0）を収録。block破壊速度の修正と、RC 1のコマンド・JSON仕様の継承を記録。
- **検証**: 公式JARの生成物10,466件がRC 1と一致し、構造NBT 1,511件のDataVersionが5134から5135へ更新されたことを確認。

## 2026-12-06

- **追加**: [バグのレビュー手順](bug-review.md)を収録。静的検査、呼び出し元からの挙動確認、GameTestを組み合わせてバグと未確認候補を報告する。
- **追加**: [バニラGameTestの作成・実行手順](gametest.md)と、対象バージョンの公式JARを一時worldで実行してJUnit XMLを検査する `gametest` コマンドを追加。
- **追加**: [既存データパックの移行手順](migration.md)を収録。`migration-path`が収録済みプロファイルから次の正式リリースまたは指定バージョンまでの差分を列挙する。
- **追加**: [26.4 Release Candidate 1](snapshots/26.4-rc-1.md)（format 129.0）を収録。射出behaviorの値域、Straw Bedの破壊音を記録。
- **検証**: 公式JARの生成reportとMinecraft Wikiを照合し、構造NBT 1,511件のDataVersion更新（5133 → 5134）を確認。

## 2026-12-02

- **追加**: [26.4 Pre-Release 3](snapshots/26.4-pre-3.md)（format 128.2）を収録。Dispenserの面判定、jigsawのpool参照、Sulfur Cubeの移動時の位置依存効果を記録。
- **検証**: 生成物10,466ファイルの一致と、構造NBT 1,511件のDataVersion更新（5132 → 5133）を確認。公式記事とJARの比較に基づき、Pre-Release 1から再掲された2件の修正箇所を明記。

## 2026-11-28

- **追加**: [26.4 Pre-Release 2](snapshots/26.4-pre-2.md)（format 128.2）を収録。壁形状tag、jigsawの候補配置、block state provider、効果コマンドの失敗表示を記録。
- **検証**: 公式JARの生成report・バニラデータとMinecraft Wikiを照合し、構造NBT 1,511件のDataVersion更新（5131 → 5132）を確認。

## 2026-11-25

- **追加**: [26.4 Pre-Release 1](snapshots/26.4-pre-1.md)（format 128.1）を収録。tooltipの折り返し、upscale補間順、Dispenser・loot・コマンドの修正を記録。
- **検証**: 公式JARとMinecraft Wikiを照合し、Snapshot 10のWiki再照合結果も追記。

## 2026-11-19

- **追加**: [26.4 Snapshot 10](snapshots/26.4-snapshot-10.md)（format 128.0）を収録。マルチプレイ画面の修正と、バニラ構造NBT 1,511件のDataVersion更新（5129 → 5130）を記録。

## 2026-11-18

- **参照手順**: スキルが外部仕様を確認する際の取得先をMojangの一次資料に限定。コミュニティ編集ページのリンクは保守時の照合と出典記録に使用。
- **追加**: [26.4 Snapshot 9](snapshots/26.4-snapshot-9.md)（format 128.0）と[Dispenser behavior](reference/dispense-behaviors.md)を収録。公式JARの生成物・codecを照合。
- **更新**: 2D local座標、文字列引数report、particle field、entity_data、honeycomb transformerとslot sourceの修正を各referenceへ反映。
- **検証範囲**: 2D parserとbehaviorのlist codecをserver起動なしで確認。server reload／ゲーム内動作と、取得できなかったMinecraft Wikiの照合は未実施。

## 2026-11-17

- **移行**: 既存の日本語仕様資料125 conceptをOKF v0.2へ移行し、metadataと各階層の[index.md](index.md)を整備。
- **整理**: 案内文書を`guide.md`、正式／開発バージョンの対応表を`catalog.md`へ改名し、[スキルの参照手順](ai-authoring.md)を更新。
- **改善**: 取り込み漏れの出典と内部出典・生成物の参照範囲を`sources`へ記録し、本文の出典参照を安定したIDの脚注へ変更。ゲーム内挙動を新たに検証した記録ではない。
- **検査**: [OKF運用規約](okf.md)の検査を、必須要件への適合とこのbundleの保守規約に分離。予約ファイル、出典ID、脚注、任意の信頼・鮮度metadataも検査。
