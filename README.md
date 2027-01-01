# 巨大ターミナルは、なぜ生まれたのか？ — 新宿駅 40秒 3Dジオラマ Shorts（v3.2）

Blender 4.5 LTS（Eevee Next）＋ Python だけで、40秒・1080×1920・30fps の歴史解説 YouTube Shorts を自動生成するプロジェクトです。

- **v3 改訂（2026-12-26）**：ChatGPT による台本レビュー（`docs/chatgpt_review.md`、総合 6.5/10・因果関係 5/10）を反映し、ナレーション・字幕・画面テキストを改訂。**因果構造を「交通の結節点化→商業集積→都市機能の拡大」の3段階で明示**し、Cut 1を「世界最大級のターミナル駅」、Cut 3を「2つの鉄道を結ぶ駅になりました」、Cut 4を郊外路線→西郊への人口移動→駅前商業集積の流れに、Cut 5を人口集中→1964年駅ビル／西新宿副都心開発の2文構成に変更。曖昧だった「地下鉄の建設」のナレーションを削除（地下断面は映像のみ）。3Dシーン・カメラ・レンダリングはv2と同一で、音声・字幕・UIのみ再合成。
- **v2 改訂**：ユーザーフィードバック（「最初から新宿駅と明かさない」「戦後の復興と都市開発の説明が一瞬すぎる」）と AI レビューを踏まえ、**Cut 1は駅名を伏せたミステリー導入**、**Cut 2で「その名は、新宿駅。」と明かす**構成に変更しました。**Cut 5は8秒→11秒**に拡大し、戦後の人の流入・1964年駅ビル・1970年代西新宿の高層ビル・地下鉄建設の進展を3文で説明します。
- 3D模型（地形、駅、線路、列車、建物、樹木、地下断面）、ライティング、カメラ、アニメーションは **すべて `scripts/build_shorts.py` が Blender Python API で生成**します。GUIでの手動配置、有料API・有料アセット・画像生成AI・外部3Dモデルは不使用です。
- 史実（1885年日本鉄道品川線の途中駅開業、1889年甲武鉄道の新宿〜立川間開業と日本鉄道への接続）と、模型としての推測・様式化を明確に区別しています（`docs/history_research.md`、`sources_and_credits.txt`）。

---

## 第2弾：秋葉原「焼け野原からオタクの聖地へ」（2026-12-30・v3.3）

同じパイプラインで制作した2本目のShorts。**`output/akihabara_shorts_1080x1920.mp4`**
（40.000秒・1080×1920・30fps・H.264/AAC・-15.27 LUFS・28,026,294 bytes）。

- テーマ：1945年焼け野原 → 1949–50年ガード下露店街 → 1950–60年代電気街 →
  1970–80年代量販店 → 1990年代PC店 → 現在のオタクの聖地、の6時代。
- 台本はChatGPTレビュー（`docs/chatgpt_review_akihabara.md`、6.5/10「要修正」）を反映したv2.1、
  音声・字幕はGoogle AIレビュー（`docs/google_ai_review_akihabara.md`、6.2/10）を反映したv2.2。
  史実リサーチは `docs/akihabara_research.md`。
- 3Dシーンは `scripts/build_akihabara.py`（`build_shorts.py` の素材・Era・カメラ・
  レンダリング基盤を再利用し、秋葉原固有の小物を追加）。Blenderシーンは
  `output/akihabara_diorama.blend`。
- **v3.0（映像改訂）**：Google AI指摘の映像面を対応するため全1200フレームを再レンダリング。
  時代シルエット差（露店列→店舗列の置き換わり・瓦礫増量・時代別ライティンググレード）、
  ネオン強化（ブレード大型化・ダブルブレード・看板15基・ヒーロータワー2基・人通り40人）、
  カメラワーク差別化（時代ごとのアングル）＋ループ設計（cut6終了ポーズ＝cut1開始ポーズ）。
- **v3.1（映像改訂2回目）**：v3.0のGoogle AIレビュー（約6.5/10）を反映し再レンダリング。
  1990sの建物密度回復（高層PC店バリアント追加・散布増）、ネオン全基をファサード密着配置に
  作り替え（発光柱化の解消・多色パネル12基・ポール付き看板19基）、ループのカメラポーズを
  完全一致に修正、タイトル文字被りをpostprocessで解消。
- **v3.2（映像改訂3回目）**：v3.1のGoogle AIレビュー（6.8/10）を反映し再レンダリング。
  ヒーロー発光タワー撤去→建物屋上の横看板7基に置換（発光柱の解消）、ガード下露店を
  38基・群衆27人に増量、1980s/現在に屋上看板・車両増・色温度差で時代記号を強化、
  タイトル英字を右上隅へ移動。詳細は `docs/phase_report.md` の「秋葉原動画 v3.2」節。
- **v3.3（映像改訂4回目・最終）**：v3.2のGoogle AIレビュー（7.2/10）を反映し再レンダリング。
  cut6カメラが終盤18%でループポーズに到達しホールド（知覚ループ強化）、cut2に高架下への
  寄りカメラ追加、1980s屋上看板を6基に増量、cut3/5の上部fact行を削除して文字層を2層化。
  詳細は `docs/phase_report.md` の「秋葉原動画 v3.3」節。
- 字幕・UI・ガード下ラベル等は `scripts/postprocess.py` を秋葉原用に更新済み
  （カット境界 0–5.2 / 5.2–13.2 / 13.2–20.2 / 20.2–26.2 / 26.2–34.2 / 34.2–40.0）。
- フレーム：`output/frames_akiba_v6/`（v3.3用）。旧版は `output/frames_akiba_v5/` 他。
- プレビュー：`output/preview_akiba_540p.mp4`。検証は `docs/validation_report.json`（全PASS）。
- SHA-256：`86a821a1a988746af1706bc97b29f85cb85ddbb9223fc0e644fe64b532a60dc1`

---

## 第3弾：東京湾岸「海を陸に変えてきた東京」（2026-12-30・v2）

同じパイプラインで制作した3本目のShorts。**`output/tokyo_shorts_1080x1920.mp4`**
（40.000秒・1080×1920・30fps・H.264/AAC・-15.79 LUFS・14,212,062 bytes）。

- テーマ：東京湾岸の埋め立て400年。現在の湾岸 → 1590年の日比谷入江 → 1655年永代浦の
  ごみ捨て場 → 江戸の新田開発 → 幕末砲台・明治〜高度成長の工業埋立 → 現在の湾岸、の6時代。
- 台本はChatGPTレビュー（`docs/chatgpt_review_tokyo.md`、4.5/10「要修正」）を反映したv2.1。
  「23区の4割は海」「280年・3km南下」等の誤りを修正し「湾の水面の約2割」に。
  史実リサーチと訂正メモは `docs/tokyo_research.md`。
- 3Dシーンは `scripts/build_tokyo.py`（新規）。**v2の目玉は海岸線モーフアニメーション**：
  共有メッシュ3枚（Land/Shallows/Foam）の頂点Y座標をフレーム毎に更新し、
  カット3〜5の途中で海岸線が実際に海側へ前進する（`coast_at(x, frame)` が
  時代別 coast_fn を smoothstep 補間。各カット開始で時代の海岸線に一致）。
  城・五重塔・町家・田んぼ・海上砲台・工場・港湾クレーン・レインボーブリッジ・
  お台場の観覧車などをプロシージャル生成。Blenderシーンは `output/tokyo_diorama.blend`。
- 音声・字幕・時代ヘッダー・タイトルカード・日比谷入江ラベルは `scripts/postprocess.py`
  を東京用に更新済み（カット境界は第2弾と同じ 0–5.2 / 5.2–13.2 / 13.2–20.2 / 20.2–26.2 /
  26.2–34.2 / 34.2–40.0）。
- フレーム：`output/frames_tokyo_v2/`（全1200フレーム）。v1は `output/frames_tokyo/`。
- プレビュー：`output/preview_tokyo_540p.mp4`。検証は `docs/validation_report.json` 系
  チェックを `--video output/tokyo_shorts_1080x1920.mp4 --frames-dir output/frames_tokyo_v2`
  で実行し全PASS。
- SHA-256：`61ca42a364ee2b6e67dd09da3ce2c045dc1cbfc999621025e78d54c7a8585606`

## 第5弾：皇居「日本一の城に天守がない理由」（2026-12-31）

同じパイプラインで制作した5本目のShorts。**`output/kokujo_shorts_1080x1920.mp4`**
（40.000秒・1080×1920・30fps・H.264/AAC・-15.95 LUFS・-4.09 dBTP・13,539,093 bytes）。
Google AIレビュー（`docs/google_ai_review_kokujo.md`）の指摘を受け、初回版から限定修正した改訂版
（さらに再レビューの残課題のうち低リスクなものを追補＝v3）。

- テーマ：皇居＝旧江戸城。現在の緑あふれる庭園 → 1607年 江戸開府と天守（日本一の天守）→
  1657年 明暦の大火で天守焼失 → 以後210年 天守台だけが残る → 明治〜1945年 宮殿の時代
  （天守台に気象観測塔、空襲で焼失）→ 1968年 東御苑公開、の6カット。
- 史実リサーチは `docs/kokujo_research.md`。台本は校閲メモ（「その後260年」→約210年、
  「1607年の築城」→天守完成、「戦時中は宮殿が置かれ」→「その後は宮殿が置かれ」等）を反映。
- 3Dシーンは `scripts/build_kokujo.py`（`build_shorts.py` の素材・Era・カメラ・レンダリング基盤を
  再利用）。Blenderシーンは `output/kokujo_diorama.blend`。
- カット境界：0–5.2 / 5.2–13.2 / 13.2–20.2 / 20.2–27.2 / 27.2–34.8 / 34.8–40.0 秒。
  各境界に0.15秒の暗転ディップを `scripts/postprocess.py` の mux フィルタで合成（`enable` 付き fade）。
- **Cut 3（1657 明暦の大火）の映像を全面改修**（`build_fire()` を書き直し、フレーム397–606の
  210枚を再レンダリング）：
  - 炎・火の粉・煙を専用マテリアル（`flame_a/b/c`, `ember`, `smoke_dark/pale`）と
    専用メッシュ（`make_flame_mb`, `make_puff_mb`）で生成。AgXで脱色しない発光強度（0.9–2.4）。
  - 天守は炎上 → 3.55秒で傾いて崩落（`topple`）→ 焼け跡の残骸（倒れた金の鯱つき `BurntTenshu`、
    `BurntGoten`、`BurntYagura`、瓦礫5個）へ。御殿と左奥の櫓は倒壊し、火の粉18・上昇スパーク20・
    立ちのぼる煙柱と側煙が残墟から上がる。
  - Cut 2からは同一乱数（seed 1638）で城を `instant=True` 構築し、Cut 2最終フレームと連続する構図。
  - Cut 1/2/4/6 は既存フレームを維持（Cut 4は更地からの再構築）。
- **改訂（AIレビュー指摘への限定修正）**：

  - **Cut 5（明治〜1945）を全面再構築**（フレーム817–1044、228枚を再レンダリング）：
    気象観測塔は天守台の上に `grow_z` で建ち、台詞「その後は宮殿が置かれ」の間に撤去
    （1.95秒、空襲より前）。明治宮殿の3棟は天守台の**手前の本丸地面**（左右の翼 y 3.50–5.20、
    中央の正殿 y 3.28–4.83／天守台の裾は y 5.5）に建て、天守台とは重ならない。
    1945年の空襲は宮殿のみを焼く：屋根の炎（`add_flame`）→ 3.45秒から崩落（`topple`）→
    焼け跡 `BurntPalace_0..2`・瓦礫・火の粉18・上昇スパーク18・3本の煙柱。天守台（石垣）は無傷のまま。
    櫓は奥の左右隅（±5.7, 8.6）へ移設、城壁・石垣・天守台はカット冒頭から静的（ポップインなし）。
    観測塔・宮殿は `grow_z`（地面から立ち上がる）で登場。人物は堀の外（南側の土手）へ。
  - **Cut 1 と Cut 6 の東御苑を共通ヘルパ `_garden()` で刷新**（フレーム1–156・1045–1200を再レンダリング）：
    池2つ（西の主池＋東の小池）、十字の園路、樹木26本（経路・池を避けて配置）、松6本、
    花灌木（ツツジ・白・黄）18株、芝6区画。Cut 1 と Cut 6 は同一配置でループが一致。
  - **注釈ラベル**「天守閣と天守台（模式）」を画面中央付近（y 1080–1198）から左下の余白
    （y 1178–1296）へ移動し、引き出し線を天守の土台（天守台の上の天守基部）へ真上に伸ばした。
  - ナレーション・音声・字幕・タイミングは初回版から変更なし。
- **追補（v3・再レビュー残課題の低リスク分。3Dフレームはv2のまま、オーバーレイと音声ミックスのみ再生成）**：

  - **Shorts下部UI回避（セーフエリア）**：字幕の中心を y 1480→**1404**（2行字幕の下端 ≈1506）、
    フッターの注記を y 1748/1752→**1548/1552** へ引き上げ。ラベル（y 1178–1296）はそのまま。
  - **年号テロップを上部カードに追記**：Cut 2「1607年 天守完成、のち1623・1638年に再建」、
    Cut 4「1658年 天守台が完成（加賀藩が寄進）」。
  - **表記統一**：オーバーレイ内の「天守閣」を「天守」に（ラベル＝「天守と天守台（模式）」、Cut 6カード）。
  - **BGMを約2dB下げる**：ミックスのBGM音量 0.30→0.24（ラウドネスは loudnorm で -15.95 LUFS に正規化）。
  - 冒頭フックの再構成（台本・ナレーション・Cut 1/2の再設計が必要）は未実施。
- フレーム：`output/frames_kokujo/`（全1200フレーム。157–816は初回版のまま、1–156・817–1200が改訂版）。
- プレビュー：`output/preview_kokujo_540p.mp4`。検証は `docs/validation_report.json`（17チェック全PASS）。
- ナレーション原稿：`narration.txt`（コピー：`output/narration.txt`）。
- SHA-256：`22d39731033ffb175c4926fd250b953696ff90678fced4d5221e4cc1f8727e5d`
  （v2：`a73a5a6b1a96dfd81fef423823e886b4e7cec6246fee08c5de9479bbda726e62`／
  初回版：`db708af1413dab92474cfb5cd1f28a9092bdd01ab0408187ffad3f8d9e25452d`）

---

以下は新宿駅動画（v3.2）の詳細です。

---

## 1. 完成動画（v3.2）

| 項目 | 値 |
|---|---|
| ファイル | **`output/shinjuku_shorts_1080x1920.mp4`** |
| 尺 | **40.000秒**（1200フレーム、30fps） |
| 解像度・アスペクト比 | **1080×1920（9:16・縦型）** |
| 映像 | H.264 High / yuv420p / 30fps / 約9.18Mbps / 1200フレーム |
| 音声 | AAC 192kbps / 48kHz / ステレオ（日本語ナレーション＋自作BGM） |
| サイズ | **45,971,373 bytes（約43.8MiB）** |
| ラウドネス | **-15.55 LUFS**、True Peak **-4.47 dBTP**、LRA 1.6 |
| SHA-256 | `F6ED2C16DC8C3CEE6102AA02E2307B10180C5139EC596FFEE713894B098FD137` |
| レンダラー | Blender 4.5.18 LTS・Eevee Next（TAA 4サンプル、1080×1920） |
| 動画タイトルメタデータ | 「巨大ターミナルは、なぜ生まれたのか？」 |
| 字幕 | 日本語10エントリー（`subtitles.srt`）。3Dには文字を置かずポスト処理で合成 |

### プレビュー・確認用

- `output/preview_540p.mp4` — **v3最終版**から作成した540×960の縮小プレビュー（約4.9MB、40.000秒）
- `output/preview_v2_concept.mp4` — v2改訂直後のコンセプト版（540×960）。既存フレームを新タイミングへ再編集したアニマティックで、**Cut 3の新配線とCut 5の新規11秒カメラは未反映**
- `output/preview_360_with_audio.mp4` — v1初回通し検証版（360×640、修正前の記録）
- `output/validation/final_contact_sheet.jpg`、`output/validation/final_t*.jpg` — v3最終MP4から抽出した確認用画像

### カット構成（v3・40.0秒）

| Cut | 時間 | フレーム | 尺 | 見出し | ナレーション |
|---|---|---|---|---|---|
| 1 | 0:00–0:04 | 1–120 | 4.0s | **PROLOGUE**「巨大ターミナルは、なぜ生まれたのか？」（駅名を伏せる） | 世界最大級の駅。始まりは、小さな停車場でした。 |
| 2 | 0:04–0:10.5 | 121–315 | 6.5s | **新宿駅、開業**（1885／明治18年） | その名は、新宿駅。1885年、日本鉄道品川線の途中駅として開業しました。 |
| 3 | 0:10.5–0:17 | 316–510 | 6.5s | **二つの鉄道が接続**（1889／明治22年） | 1889年、甲武鉄道が新宿〜立川間で開業。新宿は二つの鉄道を結ぶ駅に。 |
| 4 | 0:17–0:23 | 511–690 | 6.0s | **駅前が商業地に**（1920s–1930s／大正〜昭和初期） | 京王・小田急が郊外と結び、震災後は西へ人が移動。駅前に商業が発展。 |
| 5 | 0:23–0:34 | 691–1020 | **11.0s** | **駅はさらに巨大化**（1950s–1970s／戦後・高度成長期） | 戦後は東京に人が集まり、1964年に駅ビルが完成。西新宿では副都心開発で高層ビル街が形成。 |
| 6 | 0:34–0:40 | 1021–1200 | 6.0s | **現代**（PRESENT DAY） | 鉄道が集まり、人が集まり、街が育つ。小さな停車場は、世界最大級のターミナルへ。 |

- **v3の狙い（ChatGPTレビュー反映）**：因果を「①郊外⇔都心の路線集結による結節点化 → ②鉄道利用者を背景にした百貨店・繁華街の集積 → ③戦後の人口集中と西新宿副都心開発による都市機能の拡大」の3段階で説明。Cut 4の「西へ移る人々」は**東京西郊への移住**を指し、新宿駅周辺への人口流入ではない（画面の街並み拡大とあわせて西部郊外の住宅地拡大として表現）。
- 画面ヘッダーにも説明を補足（例：Cut 4「京王・小田急が郊外と結び、震災後は西へ人が移り駅前に商業が集積」、Cut 5「1964年 東口に駅ビル／1970年代 西新宿の副都心開発で高層ビル街（概括）」、Cut 6「JR・京王・小田急・東京メトロ・都営の5社局が乗り入れる（模型）」）。
- Cut 3のナレーションは「2つの鉄道を結ぶ駅になりました」とし、ターミナル化の第一段階を明示。
- 右上の「CUT n/6」表記は削除。地下断面ラベルはCut 5のみ（Cut 6での重複を解消）。

---

## 2. 納品物一覧

| # | 納品物 | パス | 備考 |
|---|---|---|---|
| 1 | Blender Python スクリプト（本体） | `scripts/build_shorts.py` | シーン生成〜PNG連番レンダリングまで完全実行可能 |
| 1b | 付随スクリプト | `scripts/make_narration.py`, `scripts/postprocess.py`, `scripts/validate_output.py` | TTS生成、音声編集・BGM、字幕/UI合成、MP4出力、自動検証 |
| 2 | Blender プロジェクト | `output/shinjuku_diorama.blend` | 全年代・カメラ・ライト・アニメーション（448オブジェクト）。v3で3D変更なし |
| 3 | 完成動画（v3.2） | `output/shinjuku_shorts_1080x1920.mp4` | 40.000秒・1080×1920・30fps・H.264/AAC |
| 4 | ナレーション原稿（v3.2） | `narration.txt`（コピー：`output/narration.txt`） | カット別＋史実確認メモ＋字幕分割＋v2→v3変更点 |
| 5 | 字幕ファイル（v3.2） | `subtitles.srt`（コピー：`output/subtitles.srt`） | 10エントリー |
| 6 | 使用素材・出典一覧 | `sources_and_credits.txt`（コピー：`output/sources_and_credits.txt`） | 史料URL・未確認事項・クレジット・改訂履歴 |
| 7 | README | `README.md` | 本ファイル |
| 追加 | 歴史調査メモ | `docs/history_research.md` | 確認済み事実／未確認事項／v2変更メモ |
| 追加 | シーン設計書 | `docs/scene_design.md` | 座標系・v2カット設計・ライティング・ポスト処理 |
| 追加 | v2改訂メモ | `docs/revision_v2_from_review.md` | ユーザー要望・AIレビューへの対応一覧 |
| 追加 | v3改訂メモ | `docs/revision_v3_from_chatgpt.md` | ChatGPT台本レビューへの対応一覧 |
| 追加 | Google AIレビュー（v1） | `docs/google_ai_review.md` | v1動画に対する第三者AIレビュー全文（総合5/10） |
| 追加 | ChatGPT台本レビュー | `docs/chatgpt_review.md` | v2台本に対する第三者AIレビュー全文（総合6.5/10） |
| 追加 | Phase別報告 | `docs/phase_report.md` | Phase 1〜8＋v2/v3改訂の記録 |
| 追加 | 自動検証結果 | `docs/validation_report.json`、`docs/final_v3_post.log`、`docs/blend_check.txt` | v3最終MP4の検証（全項目PASS） |
| 追加 | プレビュー | `output/preview_540p.mp4`（v3.2）、`output/preview_v2_concept.mp4`（コンセプト版）、`output/preview_360_with_audio.mp4`（v1記録） | |
| 追加 | 素材・中間生成物 | `audio/`, `overlays/`, `assets/`, `docs/sources/`, `docs/ndl/`, `docs/wiki_*.txt` | 音声ピース、合成用PNG、取得資料 |
| 追加 | ソースフレーム | `output/frames_final/`（v2/v3共用・1200 PNG）、`output/frames_final_v1/`（v1アーカイブ） | 再合成・再開用 |
| 追加 | 一括実行 | `run_all.ps1`, `requirements.txt` | Windows PowerShell用 |

> `.blend` には3Dシーン・カメラ・ライト・アニメーションのみが入っています。テロップ・字幕・音声は `scripts/postprocess.py` で合成します（`README` の手順どおり）。

---

## 3. 検証環境（依頼仕様との差異）

| 項目 | 依頼時の想定 | 実際に検証した環境 |
|---|---|---|
| OS | Windows 11 | Windows 11 |
| GPU | NVIDIA RTX 4060 8GB | **AMD Radeon(TM) Vega 8 Graphics（統合GPU、VRAM 2GB）** |
| RAM | 未確認 | 16GB（15,912,466,944 bytes） |
| Blender | 実行環境に合わせる | **4.5.18 LTS（公式ポータブル版を `tools/` に展開）** |
| レンダラー | Eevee | Eevee Next（`BLENDER_EEVEE_NEXT`、ヘッドレス実行） |

- このマシンには **RTX 4060 は搭載されておらず、Blender も未導入**だったため、公式ポータブル版 Blender 4.5.18 LTS をプロジェクト内 `tools/` に導入し、AMD GPU バックエンドで Eevee 描画を完了しました。
- **RTX 4060 8GB での実測は未実施（未確認）**。シーンは約10.5万三角形・ピークメモリ約163MB・画像テクスチャなしで、8GB VRAMに十分収まる規模です。
- ヘッドレス実行では `gpu.platform` によるGPU名取得はできないため、GPU名・RAMはWindowsの `Win32_VideoController` / `Win32_ComputerSystem` で確認しました。

---

## 4. Windows での実行方法（PowerShell）

プロジェクトルートで実行します。以下はポータブルBlenderを使う例です（PATHにBlenderがある場合は `$blender = "blender"`）。

```powershell
# 0) 初回のみ：Python依存関係（FFmpeg / FFprobe はPATHに必要）
python -m pip install -r requirements.txt
$blender = ".\tools\blender-4.5.18-windows-x64\blender.exe"

# 1) 3Dシーンをビルドして .blend を保存（約2秒）
& $blender -b --factory-startup -P scripts\build_shorts.py -- --mode build --samples 4

# 2) 日本語ナレーション生成（Edge TTS、要インターネット）
python scripts\make_narration.py --engine edge --voice nanami

# 3) 音声トリム・配置・字幕タイミング・BGM・ミックス
python scripts\postprocess.py --stage audio

# 4) 字幕・テロップ・凡例PNGの生成
python scripts\postprocess.py --stage overlays

# 5) 任意：低解像度プレビュー（例：360×640）
& $blender -b --factory-startup -P scripts\build_shorts.py -- --mode render --res 360x640 --samples 4 --outdir output\preview_360
python scripts\postprocess.py --stage mux --frames-dir output\preview_360 --out output\preview_360_with_audio.mp4 --res 360x640 --crf 24 --preset veryfast

# 6) 最終レンダリング（1080×1920、1200フレーム、TAA 4）
#    中断・失敗時は同じコマンドを再実行すれば既存PNGをスキップして再開します。
& $blender -b --factory-startup -P scripts\build_shorts.py -- --mode render --res 1080x1920 --samples 4 --outdir output\frames_final

# 7) 最終MP4の合成（音声・字幕・UI・BGM）
python scripts\postprocess.py --stage all --frames-dir output\frames_final --out output\shinjuku_shorts_1080x1920.mp4 --res 1080x1920 --crf 17 --preset slow

# 8) 自動検証
python scripts\validate_output.py
```

### 一括実行スクリプト

```powershell
.\run_all.ps1 -Step build
.\run_all.ps1 -Step narration
.\run_all.ps1 -Step audio
.\run_all.ps1 -Step overlays
.\run_all.ps1 -Step final-render      # 既存フレームをスキップして再開。最初からは -Overwrite
.\run_all.ps1 -Step final-post
.\run_all.ps1 -Step all               # 最初から最後まで（長時間）
.\run_all.ps1 -Step preview-render ; .\run_all.ps1 -Step preview-mux
```

- `output/frames_final` に既存PNGがあると `final-render` はスキップします。`-Overwrite` を付けるか、対象PNGを削除してから実行してください。
- v1のソースフレームは `output/frames_final_v1/` にアーカイブしています。

### `scripts/build_shorts.py` の主な引数（`--` の後）

| 引数 | 説明 |
|---|---|
| `--mode build` | シーン構築＋`output/shinjuku_diorama.blend` 保存 |
| `--mode stills` | 指定フレームの静止画（`--frames`、`--outdir`、`--prefix`） |
| `--mode render` | `--start`〜`--end` を `--step` ごとにPNG連番出力。既存ファイルはスキップ（`--overwrite` で上書き） |
| `--res WxH` | 解像度（例：`1080x1920`、`540x960`、`360x640`） |
| `--samples N` | Eevee TAAサンプル数（省略時：幅1000px以上は12、未満は8） |
| `--outdir`, `--prefix` | 出力先ディレクトリとファイル接頭辞 |
| `--blend` | `.blend` 保存先 |

### ナレーションの差し替え（VOICEVOX／オフラインSAPI）

```powershell
# VOICEVOX ENGINE をローカルで起動している場合（例：話者3）
python scripts\make_narration.py --engine voicevox --voicevox-url http://127.0.0.1:50021 --voicevox-speaker 3
# Windows内蔵の日本語音声でオフライン生成
python scripts\make_narration.py --engine sapi
# 生成後は audio → overlays → mux の順で再実行
python scripts\postprocess.py --stage audio
python scripts\postprocess.py --stage overlays
python scripts\postprocess.py --stage mux --frames-dir output\frames_final --out output\shinjuku_shorts_1080x1920.mp4
```

- **本編の音声は Edge TTS（ja-JP-NanamiNeural）**。VOICEVOXは本編未使用です。VOICEVOX音声に差し替える場合は利用規約と話者に応じたクレジット（例：「VOICEVOX:ずんだもん」）を確認・記載してください。
- Edge TTSは無料のオンラインサービスです。商用利用・再配布時は最新の利用条件を確認してください。
- 台本・読み速度は `scripts/make_narration.py` の `CUTS`、字幕文言は `scripts/postprocess.py` の `CAPTIONS` にあります。

---

## 5. シーン設計の要点（v2。v3で3D変更なし）

- 座標系：X＝東西（東が＋）、Y＝南北（北が＋）、Z＝上。全年代で同一の地形プレートと台座を使用。
- 台座はウォールナット調。前面中央の地下断面はCut 5で地層カバーが下へ縮んで開き、Cut 6でも開いた状態が続く。
- 年代ごとにCollectionと親Emptyを持ち、非表示時は親Emptyを画面外（z=-220）へ移動。同一カット内では建物・駅・路線が時間差で立ち上がり、列車・車・地下鉄・煙が連続移動。
- カメラは `CAM_Shorts` 1台（52mm、9:16）。全1200フレームに位置・回転・フォーカス距離・F値をキー設定。Cut 5は11秒かけて上空から地下断面の見える低い位置へゆっくり下降し、Cut 6は同じ低い位置から6秒で上昇・後退して街全体を俯瞰。
- ライティング：暖色Sun＋寒色Fill Area＋暖色Rim Area＋天面ソフトArea。AgX Medium High Contrast。
- マテリアルはすべてプロシージャル（Noise＋ColorRamp＋Bump）。画像テクスチャなし。
- 文字は3Dに置かず、Pillowで生成した1080×1920 RGBAオーバーレイ（タイトルカード、ブランド、年代キッカー、大見出し、説明、凡例、地下断面ラベル、字幕、フッター）をFFmpegで合成。
- 詳細：`docs/scene_design.md`

### v2で変更した3D

- **Cut 3**：西から来た甲武鉄道（橙）が駅の北側でカーブし、日本鉄道（青）の西側を並走。両線を結ぶ短いクロスオーバーと接続リングを追加（模式図）。周辺の家屋・樹木はこの並走路廊を避けるよう再配置。
- カット尺変更に合わせてカメラキー・ルート切替・建物の出現タイミングを再設定。Cut 5は330フレーム（11.0秒）、Cut 6は180フレーム（6.0秒）。
- オブジェクト448、メッシュ244、マテリアル149、推定三角形数104,968（v1から+1オブジェクト、+336三角形）。

---

## 6. 歴史的正確性の扱い（v3.2）

### 確認できた事実（映像・台本で史実として提示）
- **1885年（明治18年）3月1日**：日本鉄道**品川線**（品川〜赤羽間）開業。新宿駅はその途中駅として開業。  
  出典：JR東日本「駅の情報（新宿駅）」開業年月日（インターネット・アーカイブ取得）。
- **1889年（明治22年）4月11日**：**甲武鉄道**が**新宿〜立川間**を開業し、新宿駅で日本鉄道と接続。甲武鉄道の起点は新宿で、東京市街方面への延伸は1894〜1895年。  
  出典：国立国会図書館サーチの書誌説明・目次・要約（『鉄道ピクトリアル』2019年11月号ほか）と二次資料の一致。
- 江戸時代の内藤新宿（甲州街道の宿場町、現新宿1〜3丁目付近）と1885年開業の新宿駅（角筈村、宿場町の西）は別の場所。映像に江戸の宿場町は描いていません。
- 丸ノ内線の新宿駅開業は1959年、都営新宿線は1980年、都営大江戸線は1997年（二次資料）。v3ではナレーションから地下鉄への言及を削除し、地下断面は「模型による空間表現」として映像のみで示します（画面ラベル「地下断面（模式）」「B1 コンコース／B2・B3 地下鉄」）。

### 台本の表現について
- v3のCut 3は「1889年、甲武鉄道が新宿〜立川間で開業。新宿は二つの鉄道を結ぶ駅に。」と述べます。接続の事実（1889年4月11日）と、ターミナル化の第一段階という意味づけを分けて表現しています。画面上にも「甲武鉄道が新宿〜立川間で開業」「1889年4月11日／新宿駅で日本鉄道と接続。乗り換えの駅に」と明記。
- v3のCut 4「京王・小田急が郊外と結び、震災後は西へ人が移動。駅前に商業が発展。」は、京王電気軌道1915年、小田急1927年、関東大震災1923年後の東京西郊への人口移動、百貨店の進出1926〜33年を一つの因果の流れとして概括したもの。「西へ移る人々」は東京西郊への移住であり、新宿駅周辺への人口流入ではありません。個々の建物の建築年を断定するものではありません。
- v3のCut 5「戦後は東京に人が集まり、1964年に駅ビルが完成。西新宿では副都心開発で高層ビル街が形成。」は、戦後の人口集中・1964年の新宿ステーションビル（東口）・1970年代の新宿副都心計画に基づく高層ビル建設を指します。

### 未確認・推測（史実として提示しない）
- 1885年当時の初代駅舎・ホーム・線形の正確な外観と配置
- 1889年の接続配線・分岐形状
- 蒸気機関車・電車の形式・塗装
- 1920〜30年代の街並み、1960〜70年代の駅ビル・高層ビル群、現代の超高層ビルの意匠
- 地下3層の断面構造・トンネル配置・列車の色
- 1925年駅舎、京王1915年、小田急1927年、百貨店開業年などは二次資料のみで一次資料未確認
- 甲武鉄道の開業日はNDLサーチの書誌説明・年表資料と二次資料に基づく確認で、甲武鉄道の一次報告書は未閲覧
- 現代の1日平均乗降者数（約305万人）・2024年ギネス認定は二次資料のみ

路線配置・配色・地下断面は**説明用の模式表現**です（Cut 3の並走・クロスオーバー、Cut 4の山手線・中央線の平面交差を含む）。実際の配線図・測量図の再現ではありません。詳細は `docs/history_research.md` と `sources_and_credits.txt`。

---

## 7. ユーザーフィードバック・AIレビューへの対応

### ユーザーからの指摘
1. 「最初から新宿駅と明かさないほうがいいのでは？」  
   → Cut 1のタイトルカード・ブランド・ナレーションから駅名を外し、Cut 2の「その名は、新宿駅。」で初提示。
2. 「あともう少し解説が欲しい。戦後の復興と都市開発って一瞬で説明し過ぎ」  
   → Cut 5を8秒→11秒に拡大し3文に。Cut 4に震災後の人口移動、Cut 6に因果の要約を追加。ヘッダーにも説明を追加。

### Google AI（v1）レビューの主な指摘と対応
| v1レビューの指摘 | v2での対応 |
|---|---|
| タイトル「なぜ？」への理由がない | Cut 1で問い、Cut 2〜6で接続・人口移動・私鉄/百貨店・戦後の人流/再開発/地下鉄・5社局集結という因果を提示。Cut 6は「鉄道が集まり、人が集まり、街が育つ。」 |
| Cut 3のT字直交が誤解を招く／「乗り入れ」表現 | ナレーションを「開業し、日本鉄道と接続」に修正。線形を並走＋クロスオーバーの模式図に変更 |
| Cut 6で地下断面ラベルが重複／「CUT n/6」が不要 | ラベルはCut 5のみに。右上のCUT表記を削除（Cut 1はPROLOGUEのみ） |
| タイトルとナレーションの不一致 | Cut 1のタイトルを「巨大ターミナルは、なぜ生まれたのか？」に統一し、駅名を伏せる |
| Cut 5・6後半の無音の間延び | Cut 5を11秒化しナレーションを3文に。全カットでナレーション末尾をカット終了0.15〜0.5秒前に配置 |
| 字幕・注記とShorts下部UIの干渉 | 字幕中心を1605px、フッターを約1800pxへ移動。字幕は最大3行対応 |

- v1レビュー全文：`docs/google_ai_review.md`（総合5/10）
- v2の変更詳細：`docs/revision_v2_from_review.md`
- **v2をGoogle AIへ再アップロードしての再レビューは未実施**です。

### ChatGPT（v2台本）レビューの主な指摘と対応（v3.2）
| ChatGPTレビューの指摘 | v3での対応 |
|---|---|
| 因果関係の説明不足（5/10）：「出来事の羅列」で「なぜ巨大化したか」が伝わらない | Cut 4を「郊外路線→震災後の西郊への人口移動→駅前の商業集積」の因果に書き換え。Cut 3を「2つの鉄道を結ぶ駅に」で結節点化を明示。Cut 5を人口集中→駅ビル／副都心開発に再構成 |
| Cut 4が情報過多 | 京王・小田急・人口移動・百貨店/繁華街を因果の一文に整理（TTS速度+95%で6秒枠に収めた） |
| Cut 5「地下鉄の建設」が対象路線不明 | ナレーション・画面ヘッダーから削除。地下断面は映像のみ（「模型」表記あり） |
| 「日本有数」は弱い | Cut 1を「世界最大級のターミナル駅」に変更 |
| 「世界最大級」の基準が曖昧 | 「ターミナル駅」と対象を限定し、史実メモに「複数指標で使われる表現」と注記 |
| 導入で駅名を伏せる構成 | 維持（4秒でCut 2にて明かす）。タイトルカードの副題を「小さな停車場」に統一 |
| 差し替え台本v3の提案 | ほぼ採用。Cut 5は2文に分割して字幕同期を確保 |

- ChatGPTレビュー全文：`docs/chatgpt_review.md`（総合6.5/10・要修正）
- v3の変更詳細：`docs/revision_v3_from_chatgpt.md`

---

## 8. 性能・検証結果（v3.2）

### シーン規模・レンダリング
- オブジェクト **448**、メッシュ **244**、マテリアル **149**、推定三角形数 **104,968**
- ビルド時間：約1.6〜2.3秒（本環境）
- Blenderピークメモリ：約163MB
- 最終レンダリング（1080×1920・TAA 4）：**1200フレーム、2,262.6秒（約37.7分、平均1.89秒/フレーム）**。初回フレームのみシェーダー準備込み6.40秒、2フレーム目以降は約1.8〜1.9秒/フレーム。
- v1最終レンダリング（参考）：2,229.3秒（約37.2分）

### 自動検証（`python scripts/validate_output.py`）
**結果：PASS（17チェックすべて合格、エラー0件）** → `docs/validation_report.json`

| 検証項目 | 結果 |
|---|---|
| 納品物の存在（スクリプト・.blend・動画・原稿・SRT・出典・README・史料メモ） | PASS |
| フレーム連番 1200枚（v2/v3共用、欠落なし） | PASS |
| 動画尺 40.000秒 | PASS |
| 解像度 1080×1920、30fps | PASS |
| H.264 High / yuv420p / 1200フレーム | PASS |
| AAC 48kHz・ステレオ・約192kbps | PASS |
| 全尺デコード（`ffmpeg -v error -i ... -f null -`）でエラーなし | PASS |
| SRT **10エントリー**、字幕PNG・音声タイミングと一致（差 0.000秒） | PASS |
| narration.wav の音量解析による発話開始/終了と字幕タイミングの誤差（最大 **0.01秒**） | PASS |
| ナレーションが各カット枠内に収まる | PASS |
| ラウドネス -15.59 LUFS、True Peak -4.27 dBTP | PASS |
| サンプルフレームが黒画面でない | PASS |
| 最終MP4からのコンタクトシート・スチル生成 | PASS |

- `.blend` 読み込み確認：`Shinjuku_Shorts`、Eevee Next、1080×1920、30fps、フレーム1–1200、オブジェクト448、Collection 7、カメラ `CAM_Shorts`、画像テクスチャ0、TAA 4サンプル（`docs/blend_check.txt`）。
- 検証ログ：`docs/validate_output_v2.log`（v2）、`docs/final_v3_post.log`（v3合成）、`docs/final_v2_render.log`（v2レンダリング。v3は同一フレームを再利用）

---

## 9. 既知の制約・注意事項

1. **模型の細部は想像を含む**：低ポリの様式化模型であり、実在の駅舎・配線・街並みの測量図的再現ではありません。
2. **路線配置は模式図**：Cut 3の並走＋クロスオーバー、Cut 4の山手線・中央線の平面交差、私鉄路線の位置は理解用の模式表現です。
3. **時代区分は概括**：Cut 4「1920s–1930s」は京王1915年〜百貨店1933年頃の要素を一つの模型にまとめたものです。Cut 5「1950s–1970s」も同様に概括です。
4. **ナレーション音声**：Edge TTS（オンライン）。オフラインでは `--engine sapi`、またはVOICEVOXを利用してください。Edge TTSの商用利用条件は必要に応じて確認してください。
5. **最終MP4はBlender外で合成**：`.blend` には3Dシーン・カメラ・ライト・アニメーションのみ。テロップ・字幕・音声は `scripts/postprocess.py`（Pillow＋FFmpeg）で合成します。
6. **フォント**：Noto Serif JP / Noto Sans JP（SIL OFL 1.1）をWindows導入済みフォントとして使用。フォントファイルは同梱していません。別環境では `postprocess.py` の `FONT_SERIF` / `FONT_SANS` を調整するかフォントを導入してください。
7. **FFmpeg**：FFmpeg 9.1 の `-/filter_complex <file>` を使用。古いFFmpegでは `-filter_complex_script` 等への読み替えが必要な場合があります。
8. **RTX 4060での実測なし**：本環境は AMD Radeon Vega 8 のため、RTX 4060 8GB での速度・挙動は未確認です。
9. **プレビューの違い**：`preview_540p.mp4` はv3最終版の縮小版。`preview_v2_concept.mp4` はv2決定前のアニマティックで、Cut 3の新配線・Cut 5の新規11秒カメラは入っていません。`preview_360_with_audio.mp4` はv1の記録です。
10. **カット境界**：v2/v3とも0–4.0 / 4.0–10.5 / 10.5–17.0 / 17.0–23.0 / 23.0–34.0 / 34.0–40.0秒。v1とは境界が変わっています。

---

## 10. ライセンス・クレジット

- **Blender 4.5.18 LTS**：GNU General Public License（公式ポータブル版を `tools/` に展開）
- **FFmpeg 9.1 essentials build**：LGPL/GPL（ビルドによる）
- **Python / Pillow / NumPy / edge-tts / requests**：各ライセンスに従う
- **Noto Serif JP / Noto Sans JP**：SIL Open Font License 1.1
- **ナレーション**：Microsoft Edge TTS（ja-JP-NanamiNeural）。VOICEVOXは本編未使用（使用する場合はVOICEVOX規約・クレジットを記載）
- **BGM**：`scripts/postprocess.py` 内で数学的に合成したオリジナル曲（外部音源なし）
- **3Dモデル・テクスチャ・エフェクト**：すべて本プロジェクトのスクリプトで生成。外部アセット・画像生成AIは不使用
- 出典URL・利用条件・「未確認」の一覧：`sources_and_credits.txt`、`docs/history_research.md`
