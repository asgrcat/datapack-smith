# Changelog

このファイルは、スキルと付属ハーネスの利用者へ影響する変更を記録します。

## 2026.12.12

- Minecraft Java Edition `26.4.1`の正式プロファイルを追加（正式26.4を継承、data pack format 129.0、Java 25）
- 公式JARの生成物が26.4とRC 4に一致することを検証し、旧チャンクの修正と構造NBTのDataVersion 5141を記録
- 26.4からの移行とRC 4から正式リリースへの切り替え手順を追加

## 2026.12.11

- Minecraft Java Edition `26.4.1-rc-4`の開発プロファイルを追加（RC 3を継承、data pack format 129.0、Java 25）
- 公式JARの生成物がRC 3と一致することを検証し、Realmsのワールドリセット修正と構造NBTのDataVersion 5140を記録
- 開発索引と、RC 4を明示指定した場合の移行経路・project設定の検査を更新

## 2026.12.10

- Minecraft Java Edition `26.4.1-rc-3`の開発プロファイルを追加（RC 2を継承、data pack format 129.0、Java 25）
- 公式JARの生成物がRC 2と一致することを検証し、ソウルスピード装備時の表示修正と構造NBTのDataVersion 5139を記録
- 開発索引と、RC 3を明示指定した場合の移行経路・project設定の検査を更新

## 2026.12.9

- Minecraft Java Edition `26.4.1-rc-2`の開発プロファイルを追加（RC 1を継承、data pack format 129.0、Java 25）
- 公式JARの生成物がRC 1と一致することを検証し、旧チャンク移行の修正と構造NBTのDataVersion 5138を記録
- 開発索引と、RC 2を明示指定した場合の移行経路・project設定の検査を更新

## 2026.12.8

- Minecraft Java Edition `26.4.1-rc-1`の開発プロファイルを追加（正式26.4を継承、data pack format 129.0、Java 25）
- 公式JARの生成物が正式26.4と一致することを検証し、構造NBTのDataVersion更新を記録
- 開発索引と、RCを明示指定した場合の移行経路・project設定の検査を更新

## 2026.12.7

- 開発バージョンの列挙を簡潔にし、正確なランチャーIDと継承元を開発バージョン索引で確認できるように変更

## 2026.12.6

- Minecraft Java Edition `26.4`（Deep Freeze）の正式プロファイルを追加（data pack format 129.0、Java 25）
- 26.3からの移行表に、コマンド・loot context、Dispenser、fluid、worldgenの確定差分を収録
- 公式JARでRC 2との一致を確認し、正式リリースの索引と移行経路の検査を更新

## 2026.12.5

- Java Edition `26.4-rc-2`プロファイルを追加（data pack format 129.0、Release Candidate 1を継承）
- block破壊速度の修正と構造NBTのDataVersion差分を収録
- OKF索引と、同じformatの開発バージョンを個別に解決する検査を更新

## 2026.12.4

- バニラのデータパック向けにGameTestの作成手順と実行コマンドを追加。対象バージョンの一時ワールドで実行し、結果をJUnit XMLへ保存
- GameTestの失敗、実行0件、タイムアウトなどを検査
- データパック全体や差分を読み取り専用でレビューし、位置・発火条件・根拠を添えて不具合を報告する手順を追加

## 2026.12.3

- 既存データパックを次の正式リリースや指定された新しいバージョンへ移行する手順を追加
- `migration-path`で各バージョン間のformat、ディレクトリ形式、互換性分類、JSON差分を表示
- 収録済みの全80区間と、正式リリース・開発バージョンの分岐をテスト

## 2026.12.2

- Java Edition `26.4-rc-1`プロファイルを追加（data pack format 129.0、Pre-Release 3を継承）
- `shoot_projectile`の`uncertainty`・`power`の値域とStraw Bedの破壊音の差分を収録
- OKF索引と開発バージョンの検査を更新

## 2026.12.1

- Java Edition `26.4-pre-3`プロファイルを追加（data pack format 128.2、Pre-Release 2を継承）
- Dispenserの対象面、jigsawのpool参照、Sulfur Cubeの位置依存効果、コンテナ付き乗り物のdrop処理を収録
- OKF索引と、同一formatの開発バージョンを個別に解決する検査を更新

## 2026.11.8

- Java Edition `26.4-pre-2`プロファイルを追加（data pack format 128.2、Pre-Release 1を継承）
- 壁用の`#minecraft:wall_side_shape_override`とjigsaw、block state provider、効果コマンドの修正を収録
- OKF索引と開発バージョンの検査を更新

## 2026.11.7

- Java Edition `26.4-pre-1`プロファイルを追加（data pack format 128.1、Snapshot 10を継承）
- tooltipの`split_lines`、upscale補間順、座標・loot・Dispenserの修正と検証結果を収録
- OKF索引と開発バージョンの検査を更新

## 2026.11.6

- Java Edition `26.4-snapshot-10`プロファイルを追加（data pack format 128.0、Snapshot 9を継承）
- マルチプレイ画面の修正とバニラ構造NBTのDataVersion更新を記録し、OKF索引と対象バージョンの検査を更新

## 2026.11.5

- SnykのW011に対応し、スキルが外部仕様を確認するときの参照先を対象バージョンのMojang一次資料に限定
- Minecraft Wikiのリンクを保守時の照合と出典記録に位置づけ、実装・調査・検証手順からコミュニティ編集ページの取得を除外

## 2026.11.4

- Java Edition `26.4-snapshot-9`プロファイルを追加（data pack format 128.0）
- Dispenserのデータ駆動registry／component、24 behavior typeと27 vanilla entry、必須fieldと停止条件を収録
- Boat／Minecartのentity_data、2D local座標、particle field、honeycomb transformerとcommand／slot source修正を反映
- OKFの出典・knowledge履歴・索引、バージョン継承と実験利用・metadata境界の検査を更新

## 2026.11.3

- 日本語仕様資料をOKF v0.2 knowledge bundleへ移行し、全conceptへtype・title・description・tags・sourcesを追加
- metadataから生成する各階層のindex.mdを追加し、スキルの参照経路をOKF索引へ変更
- bundle内のREADME.mdを役割に応じたguide.md／catalog.mdへ改名し、参照リンクと検査を更新
- Minecraftプロファイルの既存field・本文・継承を維持し、OKF拡張metadataと予約ファイルに対応
- OKFの必須適合検査と保守規約の検査を分離し、予約ファイル・出典ID・脚注・任意metadataの検査をCIと単体testへ組み込み
- 出典の取り込み漏れを修正してID脚注へ統一し、bundle内のlog.mdへ変更履歴を追加

## 2026.11.2

- Java Edition `26.4-snapshot-8`プロファイルを追加（data pack format 127.0）
- loot系resourceの再帰・context検証、コマンドのcompile error、`loot_context_requirements.json`と新しいcommand reportの読み方を収録
- 氷の環境音tag、Freezing耐性、Ice Ball、Cold Sulfur Cubeの浮力と水源判定の変更を反映
- 開発索引・AI生成規則・継承と実験利用・metadata境界の検査を更新

## 2026.11.1

- Java Edition `26.4-snapshot-7`プロファイルを追加（data pack format 126.0）
- `effect give`／`effect clear`の効果tag、時間引数のtick上限、equipment predicateの`saddle`を収録
- Calcite系建材、Chiseled Soulshale、Flurry discとsong、recipe／loot／archetype tagを追加
- `swimming`／`flying` entity type tagと`twisting_vines` block sound setの削除、Freezing・変換・spawn・worldgen・debug worldの変更を記録
- 開発索引・AI生成規則・継承と実験利用・metadata境界の検査を更新

## 2026.10.4

- Java Edition `26.4-snapshot-6`プロファイルを追加（data pack format 125.1）
- Snow Bricks系、Cold Sulfur Cube、archetypeの`location_based_effects`と関連tagを収録
- `gradient`のY軸Vertical Anchor、`domain_warp`、pool elementの`corner_constraint`の型・既定値・制約と例を追加
- Freezingのadvancement条件、氷・playlist・NBTと音の移行修正、worldgenのfeature順序・重複修正を記録
- 開発索引・AI生成規則・継承と実験利用の検査を更新

## 2026.10.3

- `SKILL.md`全体を英語化し、既存の実装・検証規則と日本語仕様資料への参照を維持
- 日英READMEへskills CLIの導入方法、skills.shバッジ、掲載の仕組みを追加
- 公開後のローカルスキル更新と、Node.jsのセキュリティ修正確認を作業ルールへ追加

## 2026.10.2

- Java Edition `26.4-snapshot-5`プロファイルを追加（data pack format 125.0）
- density functionの`upscale`改名・軸別補間、oreのrule選択、効果耐性・地下spawn tagの再編を反映
- item componentの消費・装備・剪毛音の旧既定廃止、Packed Ice Bricks系とIce Ball討伐advancementを収録
- Java Edition `26.4-snapshot-4`プロファイルを追加（data pack format 124.0）
- Brittle Ice、ジュークボックスplaylist、crevasseと関連tagを収録
- fluid ID・state再編、`matching_fluids.state`と水源判定の移行を反映
- 無音用sound event削除、音fieldとexplode effectの任意化、block sound set改名をreferenceへ追加
- 開発索引・AI生成規則・継承と実験利用のテストを更新

## 2026.10.1

- Java Edition `26.4-snapshot-3`プロファイルを追加（data pack format 123.0）
- ice caves、Frostbite、Freezing、Ice Ball、icicle／ice crystalと関連recipe・tag・particleを収録
- block sound set registryの配置、値型、既定値・値域をreferenceへ追加
- worldgenのplacement optionsとlarge feature改名を反映。記事とJARの相違を明記
- 開発索引・AI生成規則・継承と実験利用のテストを更新

## 2026.09.12

- Java Edition `26.4-snapshot-2`プロファイルを追加（data pack format 122.1）
- environment attribute `visual/has_sky_occluder`とworldgen block predicate `below_heightmap`を収録し、referenceに値型・配置例・比較条件を追加
- rule test registry名、キノコ配置、advancement icon、sound event、debug表示のJAR差分を記録
- 開発バージョン索引・AI生成規則を更新し、正式26.3と既存snapshotを保持

## 2026.09.11

- Java Edition `26.4-snapshot-1`を正式26.3から継承する開発プロファイルとして追加（data pack format 122.0）
- worldgenのfield削除・配置検証・サイズ変更、biome tag、fillbiome精度、NBT数値変換を収録
- 開発バージョン索引とworldgen／NBT referenceを更新し、正式26.3の入口と既存開発履歴を維持
- manifest指定の公式JARをSHA-1検証し、report／vanilla dataを26.3と比較

## 2026.09.10

- 対象バージョン・resource種別・consumer・JSON pathごとにキーと値型を選ぶガイドを追加し、AI生成手順へ組み込み
- 実装設計・受入条件・診断手順と、1.21.5専用のplayer別cooldown完全例を追加
- recipe、predicate、item modifierの既知の形式変更を静的検査し、異なる対象バージョンのreport使用や生成物の混在を防止
- function/tag参照の検査を強化し、macroやメッセージ本文の誤検出を抑制。overlay未対応を明示
- 公式JAR生成物に基づき、location参照先、enchantment tag配置、worldgen predicate、26.3 bed rule等の説明を訂正
- reload時の状態保持、実行文脈、旧新構文の適用範囲と、静的検査・server読込・機能検証の区別を明確化
- cooldown例のゲーム内動作検証は未実施。受入手順と期待値を同梱

## 2026.09.9

- Java Edition正式`26.3`（format 121.0）を追加し、26.2からの確定仕様を集約
- 正式26.3を26.2から分岐させ、snapshot／pre-release／RCの16プロファイルを履歴として保持
- 26.3移行リファレンスを追加し、number provider、slot source、block変換、registry参照、coverageを正式向けに整理
- 正式プロファイル・referenceを索引の入口にし、旧バージョンの例と開発履歴を区別
- ハーネスを分岐継承へ対応させ、対応範囲へ別枝の開発バージョンが混入しないよう検証

## 2026.09.8

- Java Edition `26.3-rc-3`プロファイルを追加（data pack format 121.0を継続）
- 対人sprint攻撃後の減速、VSync、server resource pack設定保存の修正を収録
- データパック仕様はRC2を継承し、索引、AI生成規則、ハーネステストをRelease Candidate 3へ更新

## 2026.09.7

- Java Edition `26.3-rc-2`プロファイルを追加（data pack format 121.0を継続）
- フォルダーを開くUIの停止修正（MC-311782）を収録し、データパック仕様はRC1を継承
- 最新収録開発バージョンの索引、AI生成規則、ハーネステストをRelease Candidate 2へ更新

## 2026.09.6

- Java Edition `26.3-rc-1`プロファイルを追加（data pack format 121.0を継続）
- profile schemaとハーネスへ`-rc-N`の完全一致・snapshot channel取得を追加
- 防御無効化と`match_block`の修正を収録し、component／predicate referenceへ確認項目を集約
- 開発バージョン索引、生成規則、実験利用条件、テストをRelease Candidate 1へ更新

## 2026.09.5

- Java Edition `26.3-pre-3`プロファイルとdata pack format 121.0を追加
- float `minecraft:mod`の剰余規則と`minecraft:pow`の`0^0`評価中止を収録
- number provider referenceへPre-Release 1〜3のバージョン境界、負数の剰余例、移行・検証項目を集約
- 最新収録開発バージョンの索引、AI生成規則、ハーネステストをPre-Release 3へ更新

## 2026.09.4

- Java Edition `26.3-pre-2`プロファイルとdata pack format 120.0を追加
- Abandoned Campのstructure tag `on_abandoned_camp_windswept`から`on_abandoned_camp_windswept_forest`への改名を収録
- 公式JARで確認した`context_key_set` registry、loot context／`compute`の修正、vanilla kelp配置条件の変更を収録
- Pre-Release 2を最新収録開発バージョンとして仕様索引、ハーネス、テストへ反映

## 2026.09.3

- プロジェクトとAgent Skillを`Datapack Smith`／`datapack-smith`へリブランド
- 正本ディレクトリ、明示呼び出し、導入URL、テンプレート内の配置先を新名称へ置換
- READMEへMojangおよびMicrosoftの公式・承認・提携製品ではない旨と管理者、問い合わせ先を明記
- GitHubリポジトリを`asgrcat/datapack-smith`へ改名

## 2026.09.2

- 26.3-pre-1のcontext依存number provider詳細リファレンスを追加
- integer 23 type／float 28 typeの四則演算、剰余、累乗、集約、丸め、型変換、三角関数、乱数、値取得、分岐を収録
- 公式server JARのregistryとvanilla JSONを照合し、`conditional`のfieldを実装どおり単数形の`condition`として明記
- registry element、slot source、block変換、コマンド引数、scoreboard／result、NBT／SNBT、text component、damage、structure／jigsaw、dialog／action、サウンド／パーティクルの専門リファレンスを追加
- 総合ページの重複する型一覧、field表、長い例を専門リファレンスへ集約し、入口文書を用途別の導線へ整理

## 2026.09.1

- Java Edition `26.3-pre-1`プロファイルとdata pack format 119.0を追加
- context依存number providerのinteger／float registry分割と、`/compute`／`data modify ... compute`の構文変更を収録
- item component、loot、predicate、cooking recipe、block state provider、villager tradeのprovider移行を収録
- `-pre-N` launcher IDを開発バージョンとして厳密に検証・取得できるようprofile schema、ハーネス、テスト、索引を更新

## 2026.08.3

- Java Edition `26.3-snapshot-10`プロファイルとdata pack format 118.0を追加
- `/compute`と`data modify ... compute`、command compute用loot contextを収録
- block transformer registry化、`set_loot_table`、animation component、noise settings／density function／material ruleの変更を収録
- block／structure／fluid tagの追加・renameを収録し、Snapshot 10を最新収録スナップショットとして索引、ハーネス、テストへ反映

## 2026.08.2

- Java Edition `26.3-snapshot-9`プロファイルとdata pack format 117.0を追加
- advancement背景検証、slot source／loot functionのトップレベル定義制約、number provider再編・追加を収録
- teleportation、brewing、potion挙動を制御するblock／item／potion tagとdamage type tagを収録
- Snapshot 9を最新収録スナップショットとして仕様索引、ハーネス、テストへ反映

## 2026.08.1

- 最初のGitHub Releaseとして、バージョン表記をCalVerの`YYYY.MM.N`へ移行
- Claude Code、Codex、Cursorで共有できる`minecraft-datapack` Agent Skillを配布
- Java Edition 1.13〜26.2の正式リリース50件と、`26.3-snapshot-1`〜`26.3-snapshot-8`のプロファイルを収録
- data pack format 4〜116.0のバージョン境界、コマンド、JSON、SNBT、ディレクトリ構造、互換性資料を収録
- 対象バージョンの完全一致解決、公式server JARの取得とSHA-1検証、report生成、pack静的検査、任意のserver reload検査を行うハーネスを同梱
- project設定、schema、導入template、consumer CI template、スキル内ライセンスを同梱
- 旧バージョン`0.1.0`〜`0.2.4`の開発内容を統合

## 0.2.4

- Java Edition `26.3-snapshot-8`プロファイルとdata pack format 116.0を追加
- desert wellのデータ駆動化、placement modifier／block predicate追加、Explorer Map ID renameを収録
- 公式server JARのSnapshot 7／8比較を基に、command tree不変とvanilla JSON差分を記録
- Snapshot 8を最新収録スナップショットとして仕様索引、ハーネス、テストへ反映

## 0.2.3

- Java Edition `26.3-snapshot-7`プロファイルとdata pack format 115.0を追加
- block state field、item animation component、exploration map loot function、density function精度の変更を収録
- Snapshot 7を最新収録スナップショットとして仕様索引、ハーネス、テストへ反映

## 0.2.2

- Java Edition `26.3-snapshot-1`〜`26.3-snapshot-6`のプロファイルとdata pack format 108.0〜113.0を追加
- snapshotを正式リリース索引から分離しつつ、完全一致のresolve、公式JAR取得、report、静的検査へ対応
- slot source、block transformer、number provider、brewing recipe、loot／predicate／advancement再編、noise／density function再編を収録
- リポジトリ直下へ、スキル配下の正本を指す`LICENSE`を追加

## 0.2.1

- 文書、バージョンプロファイル、schema、template、検証ハーネス、`VERSION`、`LICENSE`の正本を`skills/minecraft-datapack`へ一本化
- リポジトリ直下の重複する配布物と同期処理を削除
- README、保守ガイド、CI、テストをスキル配下の正本へ直接接続

## 0.2.0

- Claude Code、Codex、Cursorで共有できるAgent Skills形式の`minecraft-datapack`スキルを追加
- 実装手順を`SKILL.md`へ集約し、詳細仕様、バージョンプロファイル、テンプレート、検証ハーネスを段階的に参照する構成へ変更
- 利用者向けREADMEを、AIへの依頼例から追加・利用できる案内へ刷新
- スキル配布物と正本の文書・ツール・テンプレートが一致することを検査する仕組みを追加
- 文書内の表現を「バージョン」「正式リリース」へ統一

## 0.1.4

- Java Edition 1.13から26.2までのバージョン境界と26.2の公式生成物を基準に、詳細なデータパック書式リファレンスを追加
- pack metadata、namespace、resource path、tag、overlayのパラメータと置換規則を追加
- command tree、argument parser、properties、構文と実行時意味の検証方法を追加
- dimension、dimension type、biome、environment attributes、timeline、world clockのパラメータ、優先順位、modifier、補間を追加
- 26.2の全データ駆動registry、item component、predicate、recipe、loot、GameTest、worldgenの配置とfield説明を追加
- 26.2の全resource種別を説明先と公式server JAR生成物へ対応付けるカバレッジ表を追加
- universal tagのバージョン別配置、歴史的worldgen path、mob variant／sound variantの種別別field、Sulfur Cube archetypeのnested fieldを補完
- 文書内の対象表現を「バージョン」「正式リリース」「Java Edition」へ統一

## 0.1.3

- item、dimension/worldgen、enchantment、variantのJSONパラメータ資料を追加
- 用語、gameplay上の意味、誤解、codec、バージョン境界、検証手順をfamily別リファレンスへ統合
- 全正式リリースから適用するJSON familyの境界を選べる索引を追加
- 全50正式リリースへ直前のバージョンからのJSONパラメータ差分と互換性を追加
- 公式JAR生成物からregistry IDとvanilla観測fieldを集約する`json-catalog`を追加
- predicate、advancement、loot table、recipe、item modifierのパラメータ資料とバージョン別履歴を追加

## 0.1.2

- Claude Code向けにroot `CLAUDE.md`を追加

## 0.1.1

- project設定を必須5 fieldへ簡素化し、バージョン依存pathを含む既定値を追加
- 配布元metadataを任意化し、導入済みversionの正本を `VERSION` に統一
- consumer CI templateをpull request時の静的検査1回へ簡素化
- AI向けの日常生成手順から重複するprofile単独検査を削除
- Pythonを付属CLI利用時だけの要件として明確化
- Minecraftのversion表記を「バージョン」「正式リリース」に統一
- rootに英語READMEを追加

## 0.1.0

- Java Edition 1.13〜26.2の正式リリースのprofileを追加
- 対象バージョンのresolve、公式JAR取得とSHA-1検証、report生成を追加
- pack静的検査と任意のserver検査を追加
- project設定、導入template、検証levelを追加
