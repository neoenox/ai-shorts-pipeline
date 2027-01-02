# Phase別 作業・検証報告

プロジェクト：新宿駅は、なぜ巨大ターミナルになったのか？（40秒・1080×1920・30fps）
実施日：2026-12-25／環境：Windows 11、AMD Radeon Vega 8（統合GPU）、16GB RAM、Blender 4.5.18 LTS（ポータブル）、FFmpeg 9.1

---

## Phase 1：歴史資料の調査と台本の確定 — 完了

### 実施内容
- 公的・事業者資料を優先して調査。JR東日本「駅の情報（新宿駅）」のインターネット・アーカイブ版で開業年月日「明治18年3月1日」を確認した。
- 国立国会図書館サーチ（NDL Search）で「甲武鉄道 新宿 立川」を検索し、書誌説明・目次・要約から「1889（明治22）年4月、新宿〜立川間開業」「甲武鐵道新宿・立川間開業 四月十一日」を確認した。
- 国立国会図書館デジタルコレクション『東京府統計書 明治23年』の該当ページ画像を取得した。
- 新宿区公式サイトで区の概要・歴史関連ページの所在を確認した。
- 日本語版Wikipediaを索引として使い、上記資料と主要日程を突合した。

### 確定した史実（台本・映像で史実として提示）
- 1885年3月1日：日本鉄道 品川線（品川〜赤羽間）開業。新宿駅はその途中駅として開業。
- 1889年4月11日：甲武鉄道が新宿〜立川間を開業し、新宿駅で日本鉄道と接続。甲武鉄道の起点は新宿であり、東京市街方面への延伸は1894〜1895年。
- 内藤新宿（江戸の宿場町）と1885年開業の新宿駅は別の場所。

### 未確認として明示した事項
- 1885年当時の駅舎・ホーム・線形の正確な外観／配置
- 1889年の接続配線・分岐形状
- 蒸気機関車・電車の形式・塗装
- 1920〜30年代の街並み・駅舎意匠、1960〜70年代の駅ビル・高層ビル群の意匠、現代の超高層ビルの意匠
- 地下3層の断面構造・トンネル配置・列車の色
- 1925年駅舎、京王1915年、小田急1927年、百貨店開業年などは二次資料のみ（一次資料未確認）
- 現代の利用者数・ギネス認定は二次資料のみ

### 成果物
- `docs/history_research.md`（確認済み事実／未確認事項／台本との関係）
- `narration.txt`（ナレーション原稿＋史実確認メモ）
- `docs/sources/`（取得した公開資料の保存テキスト・HTML）
- `docs/ndlsearch_visible.txt`、`docs/ndl/p139.jpg`、`docs/wiki_*.txt`
- `sources_and_credits.txt`

### 動作確認
- 取得資料を読み、1885年と1889年の混同がないこと、甲武鉄道の延伸時期（1894〜1895年）を1889年と混同していないことを確認。
- 提示ナレーションの「乗り入れ」は、直通運転開始ではなく「新宿を起点に開業し接続した」意味であることを画面上の表記と資料メモに明記した。

---

## Phase 2：3Dシーンの設計と座標系の決定 — 完了

### 実施内容
- 全年代共通の座標系（X＝東西、Y＝南北、Z＝上）、地形プレート（X∈[-7.6,7.6], Y∈[-12,12], z=0）、台座、地下断面の位置を決定。
- 6カットのフレーム割当（30fps・1200フレーム）、カメラの移動方針、年代別の建物・路線・列車・地下構造の構成を設計。
- 3Dには日本語文字を置かず、字幕・凡例・年代表記はすべてポスト処理で合成する方針を確定。
- ライティング（暖色Sun＋寒色Fill＋暖色Rim＋天面ソフト）、AgX、Eevee、DOF、パレット、マテリアル方式（プロシージャルNoise＋Bump）を設計。

### 成果物
- `docs/scene_design.md`

### 動作確認
- 設計した座標・台座寸法・カット尺が後述の実装およびプレビューと一致していることを確認。

---

## Phase 3：Blender Python スクリプトの実装 — 完了

### 実施内容
- `scripts/build_shorts.py` を新規実装（単一ファイルでシーン構築〜レンダリングまで実行可能）。
- 要件の推奨関数構成に対応：`build_shared`, `create_terrain`相当（地形プレート・台座）, `track_mb`/`build_era_*` 内の線路生成, `station_*_mb`（駅舎生成）, `make_steam_train`/`make_emu_mb`/`make_commuter_train`（列車生成）, `make_town_variants_*`/`make_modern_variants`（建物生成）, `build_era_1885`, `build_era_1889`, `build_era_1920`, `build_era_1960`, `build_era_modern`, `setup_camera`, `setup_world_and_lights`, スケール／ルート／カメラの各アニメーション関数, `render_frames`。
- Collectionは `00_SHARED`, `01_1885_Meiji18`, `02_1889_Meiji22`, `03_1920s_Taisho_Showa`, `04_1960s_Postwar`, `05_Modern`, `06_Camera_Lights`。
- オブジェクト名は `1885__Station_1885_Wooden` のように年代・カテゴリ付きで命名。
- `scripts/make_narration.py`、`scripts/postprocess.py`、`scripts/validate_output.py` も実装。
- `.blend` を保存（1080×1920、Eevee、TAA 4、フレーム1–1200、カメラキーフレーム入り）。

### 成果物
- `scripts/build_shorts.py`（本体・約3,100行）
- `scripts/make_narration.py`、`scripts/postprocess.py`、`scripts/validate_output.py`、`run_all.ps1`、`requirements.txt`
- `output/shinjuku_diorama.blend`（約13MB）
- `docs/build_final.log`

### 動作確認
- 構文チェック（`python -m py_compile`）合格。
- Blender 4.5.18 LTS ヘッドレスでビルド成功（`build_seconds` 1.5〜2.1秒）。
- ビルド統計：オブジェクト447、メッシュ243、マテリアル149、推定三角形数104,632。
- スクリプトからの再実行で同一シーンが再現できることを確認（乱数は固定シード）。

---

## Phase 4：低解像度プレビューの生成 — 完了（初回通し）

### 実施内容
- 540×960・TAA 6で主要カットの静止画をレンダリングし、構図・ライティング・地下断面を確認。
- 360×640・TAA 4で全1200フレームをレンダリング（`output/preview_360/`）。
- ナレーション・字幕・UIを合成したプレビューMP4（`output/preview_360_with_audio.mp4`、360×640、40.000秒、H.264/AAC）を生成。
- 1fpsコンタクトシートおよびカット境界の高フレームレートコンタクトシートでモーションを確認。

### 成果物
- `output/preview_360/frame_0001.png`〜`frame_1200.png`（1200枚）
- `output/preview_360_with_audio.mp4`（2.5MB、360×640、40.000秒）
- `docs/preview_render.log`（1200フレーム、971.2秒）
- `docs/preview_mux.log`、`output/previews/contact_sheet_1fps.jpg` ほか
- `output/previews_hd/`（1080×1920の確認用スチルとUI合成確認 `comp_*.jpg`）

### 動作確認
- プレビューMP4をffprobeで確認：H.264、360×640、30fps、AAC、40.000秒。
- コンタクトシートで全カットが連続した3Dアニメーションとして進行し、年代ごとの変化が視覚的に理解できることを確認。

### 初回プレビューで発見した映像の欠陥
1. 現代の俯瞰で被写体が画面左上に偏り、右・下に大きな余白が出ていた。
2. 現代の色調が濃紺中心で夜間のように暗く、依頼の「柔らかい自然光」「彩度を抑えた自然な色調」から外れていた。
3. 現代の駅キャノピーが無地の灰色の大きな屋根に見え、簡素だった。
4. Cut 2開始直後（5.0秒）に地面と伸びる線路だけの空白時間がやや長かった。
5. Cut 3で西から伸びる甲武鉄道の線と列車が画面左端で切れ、接続の瞬間が分かりにくかった。
6. Cut 4開始直後に地面・線路だけで建物が少なく、街の発展が伝わりにくい瞬間があった。
7. Cut 5開始時に駅・線路以外がほぼ何もなく、白い更地のように見える時間が長かった。また高層ビルが立ち上がる前に画面が空いていた。
8. Cut 5終盤〜Cut 6序盤で地下断面が画面下端に小さく、見切れていた。また地下鉄列車がカットの見せ場で画面端に位置し、ほとんど見えなかった。
9. 一部の字幕・凡例・注記がカードや画面幅からはみ出していた（タイトルカード、Cut 3凡例の注記、字幕の左右余白）。
10. Cut 5・6のヘッダーが高層ビルの窓の上に重なり、可読性が低かった。
11. BGMがナレーションに対して大きすぎた（初回ミックスでBGM -22.9 LUFS相当）。
12. 地上・高架上の車や列車がカット境界で画面外に飛び出さないよう、軌跡を画面内に収める必要があった（初回実装で概ね対応済み）。

---

## Phase 5：映像の欠陥を検証し、修正 — 完了

### 修正内容
- **カメラ／構図**：投影計算で被写体の画面占有を確認し、俯瞰の目標Xを約-1.5へ移動。Cut 1終盤は駅キャノピーとプラットフォームが主役になるよう高い角度（仰角42°）へ変更。Cut 3は西の甲武鉄道と駅の両方が入るよう目標X=-1.8・距離33へ変更。Cut 4は全体が収まるよう距離42→35、目標X=-0.8〜-0.7へ変更。Cut 5終盤〜Cut 6序盤は低いアングル（仰角26°、ターゲット高さ-1.5）で地下断面が画面中央下に大きく入るよう再設計。
- **ライティング／色調**：Sunを5.8、Fillを1350、Rimを1300、Topを520へ調整し、露出0.28、ワールド0.60、テーブル色を濃いスレートに変更。塔・窓・路面などのパレットを明るく暖色寄りに更新。点灯窓の割合と発光強度を下げ、昼の自然光の模型に近づけた。
- **現代駅**：キャノピー両斜面にガラス天窓ストリップと棟・軒の鋼材リブを追加。南側複合施設の塔を低く細くし、駅と地下断面を見やすくした。プラザに街路樹を追加。北西に中層ビルのインフィルを1棟追加。
- **Cut 2**：青い路線の伸長を0.95秒に短縮し、駅舎・ホーム・農家・樹木の出現を前倒し。列車到着を2.0秒に短縮し、煙突の煙を小さめのパフに変更。
- **Cut 3**：甲武鉄道の伸長を0.15〜1.45秒に短縮し、列車到着を2.93秒へ前倒し。接続リングと分岐器の出現を早めた。甲武鉄道の路線帯をより鮮やかなオレンジに変更。
- **Cut 4**：駅・ホーム・上屋・路面電停をカット開始時から表示し、商業建築と周辺建物の出現を0〜1.5秒に集中。甲武鉄道の色を鮮やかなオレンジに調整。
- **Cut 5**：駅ビル、ターミナル、ホーム、上屋、高架道路を開始時から表示。東側の街並み13棟を明示的に配置して右半分の空白を解消し、周辺中層ビルの出現を0〜0.8秒に前倒し。高層ビル群は0.72〜1.64秒から立ち上がるよう調整。東側の街並みが確実に並ぶよう、インスタンス配置を明示配置に変更。
- **地下断面**：B2（赤）・B3（マゼンタ）の地下鉄列車の軌跡を変更し、Cut 5終盤とCut 6序盤で画面中央付近に見えるようにした。Cut 5の地下ラベル表示開始を26.85秒から28.15秒へ遅らせ、断面が画面に入ってからラベルが付くようにした。
- **UI／字幕**：上部スクリムをヘッダー部分でより濃く、長く変更。タイトルカードの幅を814pxに広げ、タイトルを86pxに調整してはみ出しを解消。Cut 3凡例の注記を短縮。字幕の最大幅を900pxに制限。
- **音声**：BGMのミックス音量を0.62から0.30へ下げ、ナレーションに対するBGMを約-29 LUFS相当に。最終ミックスは-15.81 LUFS、True Peak -4.42 dBTP。
- **列車・車両**：カット内の移動範囲を地形内に収め、非表示区間（Cut 1とCut 6の間）は親Emptyごと画面外へ移動する設計を維持。

### 成果物
- 修正版 `scripts/build_shorts.py`、`scripts/postprocess.py`
- 再確認用スチル：`output/previews/p2_*`〜`p6_*`、`output/previews_hd/comp2_*`、`output/previews/final_check_*`
- 修正版 `.blend`：`output/shinjuku_diorama.blend`

### 動作確認
- 修正後に主要フレーム（カット開始直後、中間、終端、地下断面、俯瞰）を540×960および1080×1920で再レンダリングし、構図・露出・オブジェクト出現・地下断面の見え方を確認。
- UI合成後のスチルで、タイトル・ヘッダー・凡例・地下ラベル・字幕の可読性とはみ出し解消を確認。
- 1080×1920・TAA 4の所要時間を実測（1.77〜1.93秒/フレーム、初回のみ6.27秒）。

---

## Phase 6：ナレーション・字幕の追加 — 完了

### 実施内容
- Edge TTS（ja-JP-NanamiNeural）で8つの音声ピースを生成（`audio/pieces/`）。
- 無音をトリムし、カットごとの指定位置（リード0.30〜0.60秒）に配置。40.000秒のナレーショントラック `audio/narration.wav` を構成。
- 発話ピースの実測長から字幕タイミングを算出。`subtitles.srt`（8エントリー）と字幕PNG（`overlays/sub_*.png`）を同一タイミングで生成。
- オリジナルのアンビエントBGMをPython（NumPy）で合成（`audio/bgm.wav`）。Dm(add9)→B♭maj7→F(add9)→C(add9)のパッドと疎らな高音。
- ナレーション＋BGMをミックスし、`-15.81 LUFS`、True Peak `-4.42 dBTP` に収めた。
- 1080×1920のUIオーバーレイ（タイトルカード、各カットのヘッダー、凡例、地下断面ラベル、フッター）をPillowで生成。

### 成果物
- `audio/narration.wav`、`audio/narration.m4a`、`audio/bgm.wav`、`audio/mix.wav`
- `audio/pieces/*_raw.mp3`、`*_trim.wav`、`audio/pieces/` の各ピース
- `audio/narration_timing.json`、`audio/timings_raw.json`
- `subtitles.srt`、`output/subtitles.srt`
- `overlays/ui_cut*.png`、`ui_cut1_title.png`、`label_underground.png`、`sub_*.png`
- `docs/final_post.log`、`docs/audio_stage.log`

### 動作確認（自動検証より）
- SRT 8件の時刻・テキストが `narration_timing.json` と一致（差0.000秒）。
- `narration.wav` の10ms RMS音量解析による発話開始／終了は、全8件で期待時刻との誤差 **0.01秒**（開始・終了とも）。
- 各カットのナレーションは枠内に収まり、末尾に0.15秒以上の余白あり。
- 例：Cut 1 0.30–4.17秒、Cut 2 5.35–10.85秒、Cut 3 12.35–17.28秒、Cut 4 18.55–23.26秒、Cut 5 25.60–29.41秒、Cut 6 33.50–37.93秒。

---

## Phase 7：1080×1920 の最終レンダリング — 完了

### 実施内容
- 1080×1920・30fps・Eevee Next・TAA 4サンプルで全1200フレームをPNG連番出力。
- バックグラウンド実行（`Start-Process`）で最終レンダリングを開始し、完了後に最終MP4を合成。
- FFmpegで3D映像にUI・字幕・BGM・ナレーションを合成。H.264 High / yuv420p / CRF 17 / preset slow / AAC 192k / faststart。

### 実行結果
- 最終レンダリング：**1200フレーム、2,229.3秒（約37.2分）**、エラーなし。
  - 最初の1フレーム：6.25秒（シェーダー準備込み）
  - 2フレーム目以降：約1.77〜1.93秒/フレーム
  - 出力：`output/frames_final/frame_0001.png`〜`frame_1200.png`（合計約2.7GB）
- 最終MP4：`output/shinjuku_shorts_1080x1920.mp4`
  - サイズ：44,031,690 bytes（約42.0MiB）
  - 総ビットレート：約8.81Mbps
  - 映像：H.264 High、1080×1920、yuv420p、30fps、1200フレーム
  - 音声：AAC、48kHz、ステレオ、約192kbps
  - 尺：40.000秒
  - ラウドネス：-15.81 LUFS、True Peak -4.42 dBTP、LRA 6.0
- 低解像度プレビュー（最新版）：`output/preview_540p.mp4`（540×960、3.1MB、40.000秒、最終フレームからの縮小合成）
- 初回プレビュー：`output/preview_360_with_audio.mp4`（360×640、2.5MB、修正前の記録）

### 成果物
- `output/shinjuku_shorts_1080x1920.mp4`
- `output/preview_540p.mp4`
- `output/frames_final/`（1200 PNG）
- `docs/final_render.log`、`docs/final_post.log`、`docs/final_mux2.log`、`docs/preview540_mux.log`

### 動作確認
- `ffprobe` で上記ストリーム・尺を確認。
- `ffmpeg -v error -i output/shinjuku_shorts_1080x1920.mp4 -f null -` でデコードエラーなし。
- 最終MP4から2.5秒間隔のコンタクトシートと8枚のスチルを抽出し、全カットのヘッダー・字幕・凡例・地下ラベルの表示を目視確認。
- 地下ラベルが断面出現前に浮かないよう、Cut 5の表示開始を28.15秒に修正したうえで再合成し、再検証した（27.6秒ではラベルなし、31.8秒で断面と一致）。

---

## Phase 8：納品物の動作確認 — 完了

### 自動検証（`python scripts/validate_output.py`）
- 結果：**PASS（17チェックすべて合格、エラー0件）**
- 主な確認：
  - 納品物の存在（スクリプト、.blend、動画、ナレーション原稿、SRT、出典一覧、README、歴史調査メモ）
  - 1200フレームの連番完成、欠落なし
  - 尺40.000秒、1080×1920、30fps、H.264 High、yuv420p、1200フレーム
  - 音声AAC 48kHz・ステレオ・約192kbps
  - 全尺デコードエラーなし
  - SRT 8件、字幕タイミング一致、ナレーション発話検出との誤差最大0.01秒
  - ナレーションが各カット内に収まる
  - ラウドネス -15.81 LUFS、True Peak -4.42 dBTP
  - サンプルフレームの最小平均輝度0.314（黒画面なし）
  - 最終MP4からのコンタクトシート・スチル生成

### 成果物
- `docs/validation_report.json`（検証結果の詳細）
- `docs/validate_output.log`
- `output/validation/final_contact_sheet.jpg`、`output/validation/final_t*.jpg`、`output/validation/check_*.jpg`

### 最終的な未確認・制約
- RTX 4060 8GB での実測は未実施（本環境は AMD Radeon Vega 8）。
- 歴史的な細部（1885年駅舎の外観・配線、1889年の接続配線、1920〜30年代の街並み、地下構造、現代の超高層ビルの意匠など）は未確認または様式化。
- 甲武鉄道の開業日（1889年4月11日）はNDLサーチの書誌説明・年表資料と二次資料に基づく確認であり、甲武鉄道の一次報告書そのものは未閲覧。
- Edge TTS はオンラインサービス。VOICEVOX音声への差し替えは `make_narration.py` のオプションで可能だが、本編では未使用。

---

## v2 改訂（2026-12-25 追加）：ユーザーフィードバック・AIレビュー対応

> 上記 Phase 1〜8 は v1 の記録。以下は v2 の追加作業と最終検証。v1 のソースフレームは `output/frames_final_v1/` に保持。

### 追加された要件
- ユーザー：「最初から新宿駅と明かさないほうがいいのでは？」
- ユーザー：「あともう少し解説が欲しい。戦後の復興と都市開発って一瞬で説明し過ぎ」
- 参考：Google AI（google.com/ai → Google検索AIモード）による v1 レビュー（総合5/10、`docs/google_ai_review.md`）

### 実施内容
- **台本 v2**（`narration.txt`）
  - Cut 1（0–4.0s）：「今や日本有数の巨大駅。でも、始まりは小さな駅でした。」駅名を伏せる。
  - Cut 2（4.0–10.5s）：「その名は、新宿駅。1885年、日本鉄道品川線の途中駅として開業しました。」で初提示。
  - Cut 3（10.5–17.0s）：「1889年、甲武鉄道が新宿〜立川間で開業し、日本鉄道と接続しました。」
  - Cut 4（17.0–23.0s）：「京王、小田急、百貨店が集まり、震災後は東京の西へ人口が移動しました。」
  - Cut 5（23.0–34.0s、11.0s）：「戦後の復興と高度成長で、東京へ人が集まりました。1964年、駅ビルが完成。1970年代、西新宿に高層ビルが並び、地下鉄の建設も進みました。」
  - Cut 6（34.0–40.0s）：「鉄道が集まり、人が集まり、街が育つ。小さな停車場は、世界最大級のターミナルへ。」
- **TTS再生成**：Edge TTS（Nanami）。短文〜中文で速度+28〜+36%。カット5は3ピース（c5a/c5b/c5c）。字幕は11エントリー。
- **3D更新**（`scripts/build_shorts.py`）
  - `CUTS`・`CUT1`・カメラキー（`CUT_POSES`）・Modernルート／地下ライト／カバーキーを新タイミングへ更新。
  - Cut 3の甲武鉄道線を「西からカーブ→日本鉄道の西側を並走→クロスオーバーで接続」に変更。接続リング・分岐器位置も変更。家屋・樹木の回避領域を追加。
  - オブジェクト448、メッシュ244、三角形104,968。
- **UI/字幕更新**（`scripts/postprocess.py`）
  - Cut 1タイトルカード：「巨大ターミナルは、なぜ生まれたのか？」「その始まりは、ひとつの小さな駅だった。」ブランドは「巨大ターミナル化の物語」、右上は「PROLOGUE」のみ。
  - Cut 2以降で「新宿駅」を表示。右上の「CUT n/6」を全削除。
  - ヘッダーに説明を追加（Cut 4/5/6）。Cut 3凡例は新配線に合わせ「配線・接続形状は模式表現」。
  - 地下断面ラベルは Cut 5 の 31.4〜34.0s のみ。Cut 6での重複を解消。
  - 字幕は最大3行対応（11エントリー）。字幕中心1605px、フッター約1800px。
  - 動画タイトルメタデータを「巨大ターミナルは、なぜ生まれたのか？」に変更。
- **v2コンセプト版**：既存フレームを新タイミングへ再編集した `output/preview_v2_concept.mp4`（540×960）を先に出力し、構成・尺・字幕を確認。

### v2 最終レンダリング
- `.blend` 再保存（`output/shinjuku_diorama.blend`、1080×1920、TAA 4、448オブジェクト、画像0）。
- 1080×1920・TAA 4・1200フレーム：**2,262.6秒（約37.7分）**、エラーなし。
  - 1フレーム目6.40秒、2フレーム目以降約1.8〜1.9秒。
- 最終合成：`output/shinjuku_shorts_1080x1920.mp4`、**45,961,230 bytes**、40.000秒、1080×1920、30fps、H.264 High、AAC 48kHz stereo 192kbps、-15.59 LUFS、TP -3.85 dBTP。
- SHA-256：`979E17D885676D3D8DB7F08F0CD2B7931D2CEBFD78894AA1B62B8813FF957589`
- 540×960プレビュー更新：`output/preview_540p.mp4`（3.35MB）。

### v2 自動検証
- `python scripts/validate_output.py`：**PASS（17チェック、エラー0件）** → `docs/validation_report.json`、`docs/validate_output_v2.log`
- SRT 11件、字幕PNG・音声タイミング一致（差0.000秒）、発話検出との誤差最大0.01秒。
- ナレーションは各カット内（Cut 1 0.12–3.77、Cut 2 4.18–10.30、Cut 3 10.75–16.59、Cut 4 17.30–22.42、Cut 5 23.15–33.82、Cut 6 34.15–39.78秒）。
- 全尺デコードエラーなし。コンタクトシート・スチルを目視確認（`output/validation/final_contact_sheet.jpg`、`final_t*.jpg`）。
- v2をGoogle AIへ再アップロードしての再レビューは未実施。

---

## v3 改訂（2026-12-26）：ChatGPT台本レビュー反映

### 経緯
- ユーザー依頼により、chatgpt.com のログイン済みセッションへ v2 台本を投稿し第三者レビューを取得（`docs/chatgpt_review.md`）。総合 **6.5/10・要修正**。最大の指摘は「因果関係 5/10：出来事の羅列で『なぜ巨大ターミナルになったか』が弱い」。
- ユーザー承認のうえ、ChatGPT 提案の差し替え台本 v3 をほぼ採用して再制作。

### 実施内容
- **台本 v3**（`narration.txt`）：Cut 1「世界最大級のターミナル駅。でも、始まりは小さな停車場でした。」／Cut 3「…新宿は2つの鉄道を結ぶ駅になりました。」／Cut 4「京王、小田急が郊外と結び、震災後は西へ移る人々も増加。駅前には百貨店や繁華街が発展しました。」／Cut 5「戦後も東京への人口集中が進み、1964年には駅ビルが完成。西新宿では副都心開発が進み、高層ビル街が形成されました。」（地下鉄の言及を削除）。
- **TTS再生成**：Edge TTS（Nanami）。情報量増に対応し c1/c3/c4/c6 のレートを+75〜+95%に引き上げ、全ピースがカット尺内に収まることを確認。字幕は10エントリー（c5c廃止）。
- **UI/字幕更新**（`scripts/postprocess.py`）：CAPTIONS・タイトルカード副題・Cut 4/5ヘッダー文言をv3に合わせて更新。`scripts/validate_output.py` のSRT件数固定チェックを撤廃。
- **3D変更なし**：`output/frames_final/`（v2でレンダリング済み1200 PNG）を再利用し、音声・字幕・UIのみ再合成。再レンダリング不要と判断。

### v3 最終MP4
- `output/shinjuku_shorts_1080x1920.mp4`、**45,910,845 bytes**、40.000秒、1080×1920、30fps、H.264 High、AAC 48kHz stereo、-15.59 LUFS、TP -4.27 dBTP。
- SHA-256：`FAFCF05C96EFD795D4879E74140AA8729EF210404AEAC55D845B1F177DF21BD9`
- `output/preview_540p.mp4` をv3から再作成（約4.9MB）。

### v3 自動検証
- `python scripts/validate_output.py`：**PASS（全チェック合格、エラー0件）** → `docs/validation_report.json`（上書き）、合成ログ `docs/final_v3_post.log`。
- ナレーション区間：Cut1 0.12–2.93、Cut2 4.18–10.30、Cut3 10.72–16.19、Cut4 17.30–22.31、Cut5 23.22–31.75、Cut6 34.12–38.38秒（いずれもカット枠内）。
- 詳細：`docs/revision_v3_from_chatgpt.md`

---

## v3.1 改訂（2026-12-26）：聞きやすさ改善＋Google AIレビュー反映

### 経緯
- ユーザー指摘「一部で早口すぎる」を受け、TTSレートを+10〜+50%へ引き下げ、冗長な語尾を整理して再合成（映像フレームは再利用）。
- その後、google.com/ai（AI Mode）へ540pプレビューを添付して初見レビューを取得（`docs/google_ai_review_v31.md`）。**総合 7.5/10・公開可**。話速は「適切に緩和」と評価された一方、「人が」を「にんが」と誤読する箇所が3件（0:19・0:23・0:34）の最優先指摘。

### 実施内容
- `scripts/make_narration.py` のTTS入力3箇所を「人が」→「ひとが」に変更（c4・c5a・c6a）。字幕・画面表示は漢字「人が」のまま。
- Edge TTSで全ピース再生成 → `postprocess.py` で音声組立・字幕・オーバーレイ・最終MP4を再合成（3Dフレームはv2/v3と同一）。

### v3.1 最終MP4（音声誤読修正版）
- `output/shinjuku_shorts_1080x1920.mp4`、**45,916,661 bytes**、40.000秒、1080×1920、30fps、H.264 High、AAC 48kHz stereo、-15.56 LUFS、TP -4.38 dBTP、LRA 1.8。
- SHA-256：`22539257E57FB70C32ADC5F71DCEE961F448E038ABEA1CA2CA9B00F6B60A8265`
- `output/preview_540p.mp4` を本版から再作成。

### v3.1 自動検証
- `python scripts/validate_output.py`：**PASS（全チェック合格、エラー0件）** → `docs/validation_report.json`（上書き）。
- ナレーション区間：Cut1 0.12–3.24、Cut2 4.15–10.32、Cut3 10.65–16.81、Cut4 17.30–22.60、Cut5 23.22–32.46、Cut6 34.15–39.79秒（いずれもカット枠内）。

---

## v3.2 改訂（2026-12-27）：Shorts向けフック強化（競合調査＋Google AIアドバイス反映）

### 経緯
- ユーザー依頼で競合調査を実施（`docs/competitor_research.md`）。新宿駅系Shortsの勝ちパターンは「感情・数字フック」「短尺」「コメント誘発」。3D歴史ジオラマ系は競合不在のブルーオーシャンと判明。
- Google AIへの追加質問で「一般Shorts層は最初の1.5秒で離脱リスク大」との厳しい分析を取得。改善案のうち再レンダリング不要な範囲（音声・字幕・テロップ）を実施。

### 実施内容
- c1a「世界最大級の駅。」→「世界一の駅。」／タイトルカードに「1日 約350万人が行き交う、世界一の駅」追加。
- c5b「高層ビル街が形成。」→「形成されました。」（体言止め連続の解消）。
- c6b「世界最大級のターミナルへ」→「世界一のターミナルへ」。
- Cut6画面にコメント誘発文「あなたは新宿駅で迷ったことがありますか？」を追加。
- Cut4凡例のカッコ書きを削除（文字渋滞緩和）。
- Edge TTS全ピース再生成 → `postprocess.py` 再合成（3Dフレームは再利用）。

### v3.2 最終MP4
- `output/shinjuku_shorts_1080x1920.mp4`、**45,971,373 bytes**、40.000秒、1080×1920、30fps、H.264 High、AAC 48kHz stereo、-15.55 LUFS、TP -4.47 dBTP、LRA 1.6。
- SHA-256：`F6ED2C16DC8C3CEE6102AA02E2307B10180C5139EC596FFEE713894B098FD137`
- `output/preview_540p.mp4` を本版から再作成。

### v3.2 自動検証
- `python scripts/validate_output.py`：**PASS（全チェック合格、エラー0件）** → `docs/validation_report.json`（上書き）。
- ナレーション区間：Cut1 0.12–2.91、Cut2 4.15–10.31、Cut3 10.65–16.80、Cut4 17.30–22.60、Cut5 23.22–32.92、Cut6 34.12–39.58秒。

---

## 秋葉原動画（2026-12-28）：焼け野原からオタクの聖地へ

### 経緯
- ユーザーが次のネタとして秋葉原を選択。史実リサーチ `docs/akihabara_research.md`。
- 台本v1をChatGPTレビューにかけ **6.5/10「要修正」**（`docs/chatgpt_review_akihabara.md`）。
  主な指摘：闇市表現・三種の神器の年代・バブル崩壊単純化・PCマニア≠アニメファン。
- 台本v2（ChatGPT提案ベース）を採用し制作。ユーザー確認済み。

### 構成（6カット・新境界）
| Cut | 時間 | 時代 | 内容 |
|---|---|---|---|
| 1 | 0.0–5.2 | 1945 | 焼け野原（焦土・廃墟・線路跡）＋タイトルカード |
| 2 | 5.2–13.2 | 1949–50 | 高架ガード下の露店街（ラジオ部品） |
| 3 | 13.2–20.2 | 1950s–60s | 電気街（部品店・家電普及） |
| 4 | 20.2–26.2 | 1970s–80s | 量販店・家電の街（デパート風大型店） |
| 5 | 26.2–34.2 | 1990s | PC専門店・モニタ群・マニア |
| 6 | 34.2–40.0 | 現在 | ネオン看板・聖地・人波 |

### 実装
- `scripts/build_akihabara.py`（新規）：`build_shorts.py` を import して素材・Era・カメラ・
  レンダリング基盤を再利用。秋葉原固有の小物（露店・真空管・CRT・ネオンサイン・
  自販機・廃墟）を追加。高架ガード（ガード下）を新規メッシュで再現。
- `scripts/postprocess.py`：カット境界・字幕15件・時代ヘッダー・ガード下ラベル・
  タイトルカード「焼け野原からオタクの聖地へ」・メタデータを秋葉原用に更新。
- `scripts/make_narration.py`：台本v2.1を反映（Edge TTS rate +0〜+40%）。

### 秋葉原動画 最終MP4
- `output/akihabara_shorts_1080x1920.mp4`、**24,781,114 bytes**、40.000秒、1080×1920、
  30fps、H.264 High、AAC 48kHz stereo、-15.28 LUFS、TP -3.9 dBTP。
- SHA-256先頭：`870f727c81813454`
- `output/preview_akiba_540p.mp4` を作成。
- Blenderシーン：`output/akihabara_diorama.blend`（504 objects / 241 meshes / 180 materials）。

### 秋葉原動画 自動検証
- `python scripts/validate_output.py --video output/akihabara_shorts_1080x1920.mp4 --frames-dir output/frames_akiba`：**PASS（全チェック合格）** → `docs/validation_report.json`。
- ナレーション区間：Cut1 0.12–4.07、Cut2 5.38–10.97、Cut3 13.40–18.05、Cut4 20.40–24.53、
  Cut5 26.40–31.74、Cut6 34.34–38.59秒（すべてカット枠内）。

### 秋葉原動画 v2.2（2026-12-28）：Google AIレビュー反映（音声・オーバーレイのみ）
- Google AIレビュー（`docs/google_ai_review_akihabara.md`、総合6.2/10「条件付き再編集推奨」）を取得。
- 実施した修正（再レンダリング不要な範囲）：
  - c2c「露店撤廃令で」→「露店の撤廃令で」（発音の聞き取りにくさ対策）＋TTS再生成。
  - カット内文間gapを0.14秒に拡大（時代転換の「間」演出）。
  - UI削減：Cut2凡例カード削除、ヘッダーfact文短縮、ブランド名短縮、※注釈はCut1/6のみ、
    字幕をy1605→y1480へ上移動（Shortsセーフゾーン対策）。
- 未対応（要3D再レンダリング）：時代ごとのシルエット差・ネオン強化・中盤カメラ変化・ループ設計。
- `output/akihabara_shorts_1080x1920.mp4` 再合成（24.8MB→再エンコード）、`preview_akiba_540p.mp4` 更新。
- SHA-256：`5de5b3efa92e8b8f85b5d5d8bd1403a7abc7777843d76d31d141d0d66a688fdd`
- `validate_output.py`：**PASS（全チェック）** → `docs/validation_report.json`。
- ナレーション区間：Cut1 0.12–4.07、Cut2 5.38–11.22、Cut3 13.40–18.17、Cut4 20.40–24.58、
  Cut5 26.40–31.82、Cut6 34.34–38.64秒。

### 秋葉原動画 v3.0（2026-12-28）：3D再レンダリング（Google AI指摘の映像面を対応）
- v2.2で未対応だった3項目を `scripts/build_akihabara.py` 改修＋全1200フレーム再レンダリングで対応：
  1. **時代シルエット差**：焼け野原の瓦礫を16→26箇所に増量。ガード下を「露店の列」（1949、26基・
     北南方向の高密度マーケット列）から「小型店舗の列」（1960以降、14〜16軒）へ時代とともに置き換わる
     構成に変更。時代別グレーディング（`ERA_GRADE`：1945=寒色・減光、戦後=暖色、現代=夕景）を
     太陽光・ワールド背景にキーフレームで適用。
  2. **ネオン強化**：ネオンブレードを太く高く（w0.13-0.2→0.20-0.30, h0.9-1.7→1.1-1.9）＋
     ダブルブレード化・発光強度4-6→7-9、設置数23→36。水平「看板（kanban）」15基を新規追加
     （`make_kanban_mb`）。ヒーロー看板タワーを大型化（h5.75→7.55）＋2基目追加。人通り26→40人、
     自販機・乗用車も増強。
  3. **カメラワーク**：各カットでアングル・距離を差別化（1949=低い street-level プッシュ、
     1960=メインストリート沿いの横トラッキング、1980=俯瞰オブリーク、1990=PC店へのプッシュイン、
     現代=ネオンストリート→クレーン上昇）。**ループ設計**：cut6終了ポーズをcut1開始ポーズ
     （az20/el40/dist60）に合わせ、「同じ場所・違う時代」のマッチカットでループ。
- フレーム：`output/frames_akiba_v3/frame_0001-1200.png`（1080×1920, samples=12, 約77分）。
- シーン：`output/akihabara_diorama.blend`（555 objects / 245 meshes / 180 materials / ~63.9k tris）。
- `output/akihabara_shorts_1080x1920.mp4` 再合成（26,620,319 bytes）、`preview_akiba_540p.mp4` 更新。
- SHA-256：`f6a8014cef1606a1a36859c5e07019bc5bfd42294531479bdafe7601357bd675`
- `validate_output.py`：**PASS（全チェック）** → `docs/validation_report.json`。
- ナレーション・字幕・オーバーレイはv2.2から変更なし。

### 秋葉原動画 v3.1（2026-12-29）：Google AI v3.0レビュー（約6.5/10）反映・3回目の3D改修
- v3.0のGoogle AIレビュー（`docs/google_ai_review_akihabara_v30.md`）で残った指摘に対応：
  1. **1990sの建物欠損**：1980s比で街区がスカスカに見えた問題を修正。PC専門店バリアントに
     高層タイプ（h2.5/5F・h3.1/6F）を追加し、北側rowに建物を2区画追加、散布数8→14に増量。
     「撤去・空き地化」ではなく「看板の多いPC店街」として密度を維持。
  2. **ネオンの「発光柱」化**：空間に浮いた光の帯に見えていたため、全サインを建物ファサードに
     密着配置する構成に作り替え。南row前面(y≈-5.3/-6.9)・北row前面(y≈5.6/6.7)の実在建物位置に
     ブレード15基・新規スクエアパネル12基（`make_neon_panel_mb`、多色レイヤー）・
     ポール付き櫛看板19基（`make_kanban_mb`にz0可変と支柱追加）を配置。開けた場所にあった
     ネオンは撤去し、ヒーロータワーのみに集約。
  3. **ループ強化**：cut6終了キーフレームをcut1開始ポーズと完全一致（az20/el40/dist62、
     target(0.6,-0.6,1.0)/focus(0.9,-0.7,0.8)/fstop0.60）に修正。前回はdist60・focusが微妙にずれていた。
  4. **postprocess**：cut6の「AKIHABARA TODAY」が「オタク文化の聖地」見出しに重なっていたのを
     右上（x=1016, anchor='ra'）へ移動。レンダリング不要の修正。
- フレーム：`output/frames_akiba_v4/frame_0001-1200.png`（1080×1920, samples=12, 約72分）。
- シーン：`output/akihabara_diorama.blend`（566 objects / 257 meshes / 180 materials / ~65.2k tris）。
- `output/akihabara_shorts_1080x1920.mp4` 再合成（27,134,487 bytes / 5.43Mbps / -15.27 LUFS）、
  `preview_akiba_540p.mp4` 更新。
- SHA-256：`52c3388f950f102a3b65b66ed6e8f5658fad215f9afeee728a87f72f8fd00c65`
- `validate_output.py --video output/akihabara_shorts_1080x1920.mp4 --frames-dir output/frames_akiba_v4`：
  **PASS（全チェック）**。
- ナレーション・字幕はv2.2から変更なし。

### 秋葉原動画 v3.1 Google AIレビュー（2026-12-29）：6.8/10
- `docs/google_ai_review_akihabara_v31.md`。1990s密度・タイトル被りは改善確認。
  残指摘：①カット6に巨大発光柱（ヒーロータワー）が残存 ②ループのカメラ一致が視覚的に未達
  ③カット2ガード下の密集度不足 ④カット4〜6の時代記号不足 ⑤上部UI過多。

### 秋葉原動画 v3.2（2026-12-29）：v3.1レビュー反映・4回目の3D改修
- `scripts/build_akihabara.py` 改修＋全1200フレーム再レンダリング（`output/frames_akiba_v5/`）：
  1. **発光柱の撤去**：MODERNのヒーロー看板タワー2基（h7.55/3.9の自立発光柱）を削除し、
     実在建物の屋上に載る横長屋上看板7基（`make_roofband_mb`、南row4基・奥row3基、
     建物バリアントの実高さに合わせたz配置・奥rowはπ回転で街側を向く）に置き換え。
  2. **ガード下の密集度**：露店スポットを3列×15→4列×16＋南縁前列6の計70候補に増やし
     露店26→38基、木箱・真空管小物10→16個、1949の群衆16→27人（高架下に11人追加）。
  3. **時代記号**：1980sの量販店2棟（h2.6/2.9）に屋上看板（sign_teal/awning_red）追加。
     MODERNの車両6→8台。色温度差を強調（1990s=蛍光灯っぽい寒色寄り、現在=マゼンタ系夕景）。
  4. **postprocess**：cut6の「AKIHABARA TODAY」を右上隅（y56）へ移動し上部の窮屈さを解消。
- ループのカメラポーズはv3.1で完全一致済み（照明は時代グレードのため意図的に異なる）。
- シーン：604 objects / 266 meshes / ~65.6k tris（`output/akihabara_diorama.blend`）。
- `output/akihabara_shorts_1080x1920.mp4` 再合成（27,165,190 bytes / -15.27 LUFS）、
  `preview_akiba_540p.mp4` 更新。
- SHA-256：`6bcddfdd9d57c9bd5e23dc967daa88eefb590e868c3b878559b08264cf1db4ea`
- `validate_output.py --video ... --frames-dir output/frames_akiba_v5`：**PASS（全チェック）**。
- 注：レンダリング中にフレーム216でBlenderが一度落ちたため、既存フレームスキップ機構で
  216〜1200を再開して完了（シーンはシード固定で決定的）。

### 秋葉原動画 v3.2 Google AIレビュー（2026-12-29）：7.2/10
- `docs/google_ai_review_akihabara_v32.md`。発光柱撤去・上部UI整理は「改善」判定。
  ガード下密集度・時代記号は「部分的」。ループは依然「未達」（最終フレームが斜め俯瞰に
  見え、開始フレームと一致しないと指摘——ポーズ値は一致済みだが、補間途中のフレームや
  コンテンツ差が知覚差になっている可能性）。残指摘：ループの物理一致＋トランジション、
  ガード下への寄りカメラ/リムライト、1970s-80sの屋上看板強化、上部3層テキストの整理。

### 秋葉原動画 v3.3（2026-12-30）：v3.2レビュー反映・5回目の改修（ユーザー許可の最終ラウンド）
- `scripts/build_akihabara.py` 改修＋全1200フレーム再レンダリング（`output/frames_akiba_v6/`）：
  1. **ループの知覚化**：cut6のカメラが t=0.82 で cut1 開始ポーズに到達し、t=1.00 まで
     同一キーをホールド（重複キーフレーム）。終盤18%で画角が固定され、
     「同じ場所・違う時代」のループが知覚しやすくなるようにした。
  2. **ガード下への寄り**：cut2 に t=0.70 の接近キーフレーム
     `(0.70, 10.0, 14.0, 16.0, 2.3, -0.6, 1.3, 2.5, -1.2, 1.1, 0.40)` を追加。
     露店群へカメラが寄り、高架下の密集感を強調。
  3. **1980s屋上看板の強化**：`roof80` の `make_roofband_mb` 看板を6基に増量
     （z≈2.62–4.35、sign_teal/awning_red/sign_red）。遠景rowは π 回転で街側を向く。
- `scripts/postprocess.py`：cut3/cut5 の `draw_era_header` の fact 引数を `''` に変更し、
  上部の文字層を3層→2層に削減（見出しのみに）。
- シーン：608 objects / 270 meshes / 180 materials / ~65.7k tris（`output/akihabara_diorama.blend`）。
- `output/akihabara_shorts_1080x1920.mp4` 再合成（28,026,294 bytes / -15.27 LUFS）、
  `preview_akiba_540p.mp4` 更新。
- SHA-256：`86a821a1a988746af1706bc97b29f85cb85ddbb9223fc0e644fe64b532a60dc1`
- `validate_output.py --video ... --frames-dir output/frames_akiba_v6`：**PASS（全チェック）**。

### 東京湾岸動画 v1（2026-12-30）：新規プロジェクト「海を陸に変えてきた東京」
- 史実リサーチ：`docs/tokyo_research.md`（出典：国土交通省・東京都港湾局・環境省資料等）。
- 台本：ChatGPTレビュー（`docs/chatgpt_review_tokyo.md`、4.5/10「要修正」）を反映したv2→v2.1。
  「23区の4割は海」（分子分母不一致）、「280年・3km南下・20km²」（出典の年代矛盾）、
  お台場砲台の時代誤り（実際は幕末1853–54）、「ごみが島になった」の短絡表現を修正。
  正しい比較は「東京湾の埋立地累計約250km²＝湾の水面の約2割」。
- ナレーション：Edge TTS（`scripts/make_narration.py` の CUTS を東京v2.1に書き換え、
  rate +40〜+70%で各カット枠に収めた。cut5 8.0s/7.62s・cut6 6.5s/5.5sは枠を僅かに超過するが
  postprocessのlead/gap調整で全カット枠内に収まることを確認）。
- 3D：`scripts/build_tokyo.py` 新規作成。`build_shorts.py` の素材・Era・カメラ・
  レンダリング基盤を再利用。湾岸シーンは x[-26,26]・海が -y 側、各時代が
  coast_fn(x) で海岸線を定義（COAST_EDO≈y8-13 → COAST_LATE東側前進 →
  COAST_SHOWA≈y1-6 → COAST_PRESENT≈y-1..3）。共有ステージは大判ウォールナット台＋
  深水面1枚。各時代は landmass（天面＋崖面メッシュ）・浅瀬帯・泡線・道路・
  時代別小物を持つ。城・五重塔・町家・新田区画・海上砲台・工場・煙突・
  クレーン・フェリー・レインボーブリッジ・観覧車をプロシージャル生成。
  cut1とcut6は同一「現在」シーン（PROLOGUE/PRESENTの2 Era）でループ設計、
  cut6は t=0.82 で cut1 開始ポーズに到達してホールド。
- シーン：226 objects / 199 meshes / ~42.0k tris（`output/tokyo_diorama.blend`）。
- カメラ：東京湾の広がりに合わせて dist 40–82・el 25–50 に再設定。
  江戸期は海が大部分を占める構図（低い el・target を岸寄り）に調整。
- レンダリング：全1200フレーム（`output/frames_tokyo/`、約65分、~3.3s/frame）。
- `output/tokyo_shorts_1080x1920.mp4`（14,126,664 bytes / -15.79 LUFS /
  true peak -4.43 dBTP）、`preview_tokyo_540p.mp4`。
- SHA-256：`4ae3fdcf07abdae5b22b12fe48ff0fa913c3e642d88e44b99711feca55f339dc`
- `validate_output.py --video output/tokyo_shorts_1080x1920.mp4
  --frames-dir output/frames_tokyo`：**PASS（全チェック）**。
- postprocess：カット境界・字幕13件・時代ヘッダー（1590｜江戸幕府／1655｜深川永代浦／
  江戸時代｜新田開発／幕末–昭和｜近代／PRESENT｜現在 湾岸の街）・タイトルカード
  「海を陸に変えてきた東京」・日比谷入江の模式ラベル（overlays/label_inlet.png）・
  フッター出典を国土交通省・東京都港湾局・環境省に更新。
- Google AIレビュー（`docs/google_ai_review_tokyo.md`）：**6.2/10**。
  最大指摘は「海岸線が実際に前進するアニメがなく、建物の差し替えだけで
  『海が陸になった』実感が弱い」こと。

### 東京湾岸動画 v2（2026-12-30）：海岸線モーフアニメーション
- v1の全時代 `add_coast`（静的 landmass/shallows/foam）を撤去し、共有コレクションに
  **モーフ海岸線メッシュ3枚**（Land/Shallows/Foam、計約220頂点）を新設。
  頂点Y座標を `frame_change_post` ハンドラ `_update_morph_coast` で毎フレーム更新し、
  `coast_at(x, frame)` が時代別 coast_fn の間を smoothstep 補間する。
- タイムライン設計：各カット開始フレームで海岸線がその時代の形に一致
  （157=EDO, 397=EDO, 607=LATE, 787=SHOWA, 1027=PRESENT）。
  モーフはカット3途中（430–607: EDO→LATE）・カット4途中（640–787: LATE→SHOWA）・
  カット5途中（850–1027: SHOWA→PRESENT）の3回、各約5–6秒。
  「まず土地が海に向かって伸び、次の時代の建物が載る」構成。
- 付随修正：干上がる船・はしけを海側へ再配置（江戸漁船・1655はしけ・江戸後期の船）、
  Present の地表色維持用に `urban_cap_mb`（ground_urban の薄板）を両 Present Era に追加。
- 検証：`coast_at` と頂点座標の一致を Blender 内で数値確認（F80=-0.3 → F300=11.1 →
  F606=9.4 → F786=3.75 → F1026=-0.3 @x=0）。
- レンダリング：全1200フレーム（`output/frames_tokyo_v2/`、3並列・約56分）。
- `output/tokyo_shorts_1080x1920.mp4`（14,212,062 bytes / -15.79 LUFS /
  true peak -4.43 dBTP）、`preview_tokyo_540p.mp4`。
- SHA-256：`61ca42a364ee2b6e67dd09da3ce2c045dc1cbfc999621025e78d54c7a8585606`
- `validate_output.py --video output/tokyo_shorts_1080x1920.mp4
  --frames-dir output/frames_tokyo_v2`：**PASS（全チェック）**。
- 注意：モーフは `frame_change_post` ハンドラ駆動のため .blend を単体で開いて
  アニメーションレンダリングするとハンドラが無く海岸線がビルド時形状のままになる
  （スクリプトからのビルド＋レンダーでは正常）。

## 築地→豊洲 v1 (2026-12-30)
- output/tsukiji_shorts_1080x1920.mp4 — 40.0s / 1080x1920 / 30fps / -15.63 LUFS / 11.8MB
- SHA-256: 331963785616762004e7da1f134014bf45a736c8e32496817cbf14c4b4ceed56
- 全量1200fレンダリング完了（3並列・途中プロセス死亡で163fずつ欠落→再開して補完）
- validate全PASS、preview_tsukiji_540p.mp4作成済み

## 築地→豊洲 v2 (2026-12-30)
- output/tsukiji_shorts_1080x1920.mp4 — 40.0s / -15.63 LUFS / SHA-256: 878068e1fa1ff59b469a3806af3a9507a2cc38dd90426be668b4d364c6b4f7bc
- Geminiレビュー: 4.3 → 6.4/10（要修正）。史実整合は7.0まで改善
- 残課題: 豊洲パート時系列の明確化、時代別色調の差拡大

## 東京駅・丸の内駅舎 v1 (2027-01-01)
- output/tokyoeki_shorts_1080x1920.mp4 — 40.000s / 1080x1920 / 30fps / 25,986,544 bytes / -16.14 LUFS / -4.07 dBTP / LRA 10.8
- SHA-256: c22768ecec12049ff375d109491843444d6427778de43dafd35fc80f0f35e839
- カット構成: 1 現在(プロローグ) 0–5.2 / 2 1914 開業 5.2–13.2 / 3 1945 空襲 13.2–20.2 / 4 1964 新幹線 20.2–27.2 / 5 2007–2012 復原 27.2–34.8 / 6 現在 34.8–40.0
- 構築: scripts/build_tokyoeki.py（543 objects / 299 meshes / 101,792 tris）。既存の build_shorts.py 基盤を再利用し、駅舎3階建て＋南北ドーム、1947年2階建て屋根、明治低層町家26棟、1964年高層ビル22棟、0系新幹線、復原足場、現在の超高層ビル群を追加。
- 1280→1200f レンダリング（1080x1920, samples 12）。実行環境側の ^C 割り込みで3ワーカーが2度停止し、欠落（177–400 / 578–800 / 1063–1200）を追加ワーカーで補完して完走（2363MB）。
- postprocess.py を東京駅版に更新（CAPTIONS 16文・UIヘッダー/ファクト・タイトルカード・凡例「1964年の丸の内（模式）」・cut6スクリム・メタデータ）。validate_output.py 17チェック全PASS。preview_tokyoeki_540p.mp4 作成（4,348,743 bytes）。
- Geminiレビュー（docs/google_ai_review_tokyoeki.md）: 初回 = 要修正。8/7/8/5/5/5/5。(4)「1914年カット背景に高層ビル」は実フレーム確認（output/qc_tokyoeki/cut2_check.png）の結果、Cut2は明治の低層煉瓦町家のみで誤読と確認。残課題: 冒頭フック、Cut1→Cut2の時代差の視覚化、炎・煙の質感、Cut4〜5の間。

## 東京駅・丸の内駅舎 v2 (2027-01-02)
- output/tokyoeki_shorts_1080x1920.mp4 — 40.000s / 1080x1920 / 30fps / 28,465,278 bytes / -16.11 LUFS / -4.07 dBTP / LRA 10.7 / 5,693,055 bps
- SHA-256: b62df4e11bc70205f6f171fea290ce80b5850469f7904f8f95ec973a78020137
- 改訂（初回Geminiレビュー指摘対応）: 冒頭フック → Cut1 カメラを5キー化（0→約1.0秒で南ドームへ寄り保持→引き）／Cut2→Cut3 時代色対比 → Cut2 を明るい昼（sun_e 6.2・空 0.340,0.430,0.560）、Cut3 を暗い1945年固定（sun_e 3.4・空 0.045,0.022,0.014）＋Cut2 カメラ4キー化／炎・煙 → 屋根火13点・wob 0.26–0.32・炎色減衰（flame_a/b/c）・グローライト3基（820/820/600W）・半透明ディザ煙（smoke_soft_dark / smoke_soft_pale）・火の粉34／ナレーション間合い → Cut4 gap 0.10→0.22・lead 0.16、Cut5 gap 0.12→0.22・lead 0.26（timings_raw.json パッチ、audio・overlays 再生成、字幕 c4a–c5c 更新）。
- 再レンダ: frames 1–606 を5並列（launch_renders_v2.ps1、output/logs_tokyoeki/render_v2_1..5.log、全DONE・約1670s/ワーカー）。607–1200 は v1 のまま。全1200f・small=0・2336MB。
- mux（--stage mux）→ validate_output.py 17チェック全PASS → preview_tokyoeki_540p.mp4 再作成（4,615,438 bytes）。QCシート: output/qc_tokyoeki_v2/sheets/sheet_1..4.png。
- Gemini v2再レビュー（新規チャット・tokyoeki_upload_v2.mp4 crf28 6.69MB）: 要修正。8.5/8.0/8.0/7.5/5.5/6.5/6.0（v1: 8/7/8/5/5/5/5）。指摘: 冒頭の寄りが体感できない、Cut2がくすんで見える、炎の塊感、Cut4〜5の間は改善。Cut2の明るさ・表記揺れはこちらの実フレーム確認で反論材料あり。残課題: 冒頭0〜1.5秒の再設計、炎の塊感と2階建て遷移、Cut2彩度アップ、上部カード文字削減。

## 東京駅・丸の内駅舎 v3 (2026-01-02)
- output/tokyoeki_shorts_1080x1920.mp4 — 40.000s / 1080x1920 / 30fps / 28,912,488 bytes / -16.11 LUFS / -4.07 dBTP / LRA 10.7 / 5,782,497 bps
- SHA-256: 2462bf41c92831702b6e4ecbdf0ea532bfc7f6008d33041e0d24781cda2b2be2
- 改訂（v2 Geminiレビュー指摘対応）: 冒頭 → Cut1 初期フレームを南ドーム寄りに変更＋タイトルカードを1.09秒開始へ遅延、Cut6終端を同ポーズへループ／時代色 → ERA_GRADE に frame156 を追加して Cut1 を夕景固定、Cut2 を暖色の昼（sun_e 8.6・空 0.500,0.610,0.760・bg_s 1.30）、Cut3 を暗い夜（sun_e 1.9・空 0.018,0.012,0.010・bg_s 0.40）へ／炎・煙・遷移 → make_flame_v3_mb/add_flame_tok で細長い多舌状炎へ置換、炎色を黄橙寄り（flame_a #f2912a / flame_b #d85c18 / flame_c #8f2c0a）、Scorch 焦げ跡と SmokeCover_* 追加で2階建て復旧の唐突さを低減／上部カード → Cut2/5 の解説カード削減。
- 再レンダ: frames 1–606 と 1045–1200 を5並列（launch_renders_v3b.ps1、output/logs_tokyoeki/render_v3b_1..5.log、全DONE・約2250–2280s/ワーカー）。607–1044 は v2 のまま。全1200f・missing=0・small=0・2330MB。
- overlays 再生成（ui_cut2/5・ui_cut1_title 遅延）→ mux（--stage mux）→ validate_output.py 17チェック全PASS → preview_tokyoeki_540p.mp4 再作成（4,704,821 bytes）。QC: output/qc_tokyoeki_v3/（38フレーム）・sheets/sheet_1..4.png・スチル確認 output/qc_tokyoeki_v3_stills/。
- Gemini v3再レビュー（新規チャット・tokyoeki_upload_v3.mp4 crf28 7.29MB）: **条件付き公開可**。9/7/7/8/7/6/6（v2: 8.5/8/8/7.5/5.5/6.5/6）。残課題: 「復元/復原」の聞き取り（同音「ふくげん」のためASR推定の可能性）、Cut3炎サイズ、Cut5ドーム復原遷移、Cut1タイトルカードの縮小・透過、Cut6下部注釈のセーフゾーン、Cut4凡例の情報密度。
- YouTube 公開予約: **2027-01-03 (日) 20:30 JST**（皇居と同じ 20:30 JST 夜スロット）。
  チャンネル「ミニ雑学ラボ」(UCBGc4WnbiGJzceAI3OtR9dw / @mini-zatsugaku-labo / Google: lm15developers@gmail.com=authuser 1) に Studio からアップロード済み。
  動画ID `5ytDvxNfDV4`／`https://youtube.com/shorts/5ytDvxNfDV4`、タイトル「東京駅。赤レンガ駅舎が2度生まれた理由｜開業・戦災・復原の歴史【3Dジオラマ】」。
  子ども向け=いいえ／有料プロモーション=なし／AI使用=あり／タグ12件（東京駅, 歴史, 日本史, 鉄道, shorts, 3D, Blender, AI, 雑学, 丸の内, ジオラマ, 東京）。
  著作権・コミュニティガイドラインの初期チェックは問題なし。Studio ショート一覧で「公開予約 2027/01/03」を確認。
- チャンネル誤りの修正記録: 初回は「あのころ。」(UCBQ8nx5q0_P9NrtStUkSTEg / @anokoro_ch / gemienox003@gmail.com=authuser 2) に
  誤ってアップロード・予約設定（旧ID `gybW2KSR8So`）。ユーザー指摘により未公開のうちに完全削除し、ミニ雑学ラボへ再アップロード。
  アカウント対応表: neoenox@gmail.com=個人(@neoeno, authuser 0) / lm15developers@gmail.com=ミニ雑学ラボ(authuser 1) /
  gemienox003@gmail.com=あのころ。(authuser 2) / kaenozu@gmail.com=寄り道ラボ / doubutsu.dangi@gmail.com=AI談義。
  なお皇居(Nh7gn32oFLs)は「あのころ。」で公開済みのまま（本シリーズの他作品はミニ雑学ラボ）。
