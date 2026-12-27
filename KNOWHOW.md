# AI×Blenderで40秒歴史Shortsを全自動制作したノウハウ

新宿駅の成り立ちを解説する縦型（1080×1920）40秒YouTube Shortsを、
Blenderジオラマ＋音声合成＋画像合成＋FFmpegだけで制作し、
ChatGPT / Google AI のレビューを経て公開（ミニ雑学ラボ @mini-zatsugaku-labo）した記録です。

## 完成動画

- https://youtube.com/shorts/73IJ7CSR9kg
- 40.000秒 / 1080×1920 / 30fps / H.264 / AAC 48kHz / -15.5 LUFS
- 台本・音声・字幕・3Dシーン・サムネイル級のUIまで全て自作

## 全体パイプライン

```
[1] Blenderシーン構築   scripts/build_shorts.py      → output/frames_final/*.png (1200枚)
[2] ナレーション生成     scripts/make_narration.py    → audio/pieces/*.mp3 + timings_raw.json
[3] ポストプロダクション scripts/postprocess.py      → 字幕SRT・オーバーレイPNG・音声ミックス・最終MP4
[4] 検証                scripts/validate_output.py   → 17項目の自動チェック
[5] ブランディング       scripts/gen_branding.py     → チャンネルアイコン/バナーPNG
```

ポイント：**3Dシーンを一度レンダリングすれば、台本改訂は音声・字幕・UIだけの再合成で済む**。
実際に台本をv1→v3.2まで4回改訂しましたが、1200フレームの再レンダリング（約37分）は1回だけです。

## 1. Blenderジオラマ（映像）

- `scripts/build_shorts.py`：駅舎・線路・街並み・地下断面をプロシージャルに配置したジオラマを6カット分構築
- Eevee Next / TAA 4 / 1080×1920 で1200フレームを出力（`output/frames_final/`）
- **文字は3Dに一切入れない**。見出し・年号・凡例・字幕は全て後工程のPNG合成に回すのが鉄則
  （日本語フォントの3D化は潰れやすく、修正コストも高い）

## 2. ナレーション（Edge TTS）

- `scripts/make_narration.py`：カットごとにピース分割してEdge TTS（Nanami）で生成し、
  `ffprobe`で各ピースの実測秒数を `audio/timings_raw.json` に記録
- **話速のコツ**：40秒に情報を詰めるには `rate=+10〜+50%` が限界。
  +75%以上にすると「早口すぎる」と視聴者にバレる。収まらない場合は語尾を削る方が先
- **誤読対策**：Edge TTSは「人が」を「にんが」と読むことがある。
  表記を「ひとが」に変えるだけで直る（字幕側は漢字のまま維持できる）
- 各ピースは独立生成→無音トリム→`atempo`で微調整→カット枠内に配置、の順で組立

## 3. ポストプロダクション（scripts/postprocess.py）

- ナレーション組立：`timings_raw.json` の実測値から各ピースの開始/終了を決定し、
  字幕ウィンドウも音声タイミングから自動生成 → SRTと完全同期
- BGM：自作の淡いアンビエントをナレーションの隙間に敷く（-15 LUFS前後に正規化）
- オーバーレイ：Pillowで18枚のUI PNGを生成（タイトルカード・時代ヘッダー・凡例カード・
  地下断面ラベル等）。`draw_text` は影＋縁取りで可読性を確保
- 最終合成：ffmpegで1200フレーム＋17個のオーバーレイウィンドウ＋音声を1本にmux

## 4. 台本改訂：AIレビュー駆動ループ

外部AIに実際の動画ファイルを見せてレビューさせるのが最も効いた。

- **ChatGPT**：台本テキストのみでレビュー → 「因果関係が弱い（出来事の羅列）」と指摘
  → 「結節点化→商業集積→都市機能拡大」の3段階構造に書き換え
- **Google AI (AI Mode)**：540pプレビューMP4を添付してレビュー
  → 「人が→にんが」誤読3箇所、「上部テキスト過密」等を指摘 → 7.5→8.2点に改善
- **競合調査**：YouTubeで類似Shortsの再生数を調査
  → 「数字フック（1日350万人）」「コメント誘発の一言」「3D系は競合不在」の勝ちパターンを抽出

レビュー用ファイルはブラウザのファイル選択に `C:/Users/neoen/AppData/Local/Temp/` 配下を指定すると通る。

## 5. YouTube公開の実務

- アカウント：Google「全回」(lm15developers@gmail.com) に新規チャンネル「ミニ雑学ラボ」を作成
- **生成AI開示は正直に「はい」**：Blender+TTS+AIレビュー制作なので YouTube の
  「AIを使用しました」にチェック（透明性の観点でも推奨）
- タイトルは数字フック型「1日350万人が行き交う世界一の駅。140年前の新宿は『ただの畑』だった #shorts #歴史」
- アイコン・バナーは `scripts/gen_branding.py` で動画と同じ配色で自動生成

## Shorts設計で学んだこと（Google AI分析＋競合調査より）

1. **冒頭1.5秒が全て**：無関心層は0.5〜1.5秒でスワイプ判断する。
   静的な完成形を見せるより「正体を隠す」or「派手なカットのチラ見せ」が有効
2. **数字は具体的に**：「世界最大級」より「1日350万人・ギネス認定」
3. **体言止め連続は単調**：1〜2箇所は動詞で言い切ると抑揚が出る
4. **ラストにコメント誘発**：「あなたは新宿駅で迷ったことがありますか？」で
   コメント欄ループ（＝維持率）を稼ぐ
5. **文字情報は上下で棲み分け**：上部＝時代・解説、下部＝ナレーション字幕。
   凡例のカッコ書きは削って文字渋滞を防ぐ

## ファイル構成

```
scripts/
  build_shorts.py      Blenderシーン→1200フレーム
  make_narration.py    Edge TTSナレーション＋タイミング計測
  postprocess.py       音声組立・字幕・オーバーレイ・最終mux
  validate_output.py   17項目の出力検証
  gen_branding.py      チャンネルアイコン/バナー生成
docs/
  phase_report.md            制作フェーズ全記録
  history_research.md        史実リサーチ
  chatgpt_review.md          ChatGPTレビュー全文
  google_ai_review_v31.md    Google AIレビュー（7.5点版）
  google_ai_review_v31fix.md Google AI再レビュー（8.2点版）＋Shorts分析
  competitor_research.md     競合Shorts調査
  youtube_metadata.md        公開メタデータと結果
  revision_v3_from_chatgpt.md 台本v3改訂メモ
narration.txt          ナレーション原稿（v3.2・変更履歴付き）
sources_and_credits.txt 出典・クレジット
subtitles.srt          字幕ファイル
requirements.txt       pillow / numpy / edge-tts / requests
```

## 再現に必要なもの

- Blender 4.5.x（Eevee Next）
- Python 3.x + `pip install -r requirements.txt`
- ffmpeg / ffprobe（PATH通し）
- Windows の NotoSansJP/NotoSerifJP フォント（別OSはパス要変更）
- インターネット（Edge TTS使用時）

## ライセンス・注意

- 映像・音声・台本は全てこのプロジェクトで生成。第三者素材は未使用。
- 史実は `docs/history_research.md` の調査に基づくが、ジオラマは模式表現。
  公開動画にも「模式表現」の注記を入れて誤解を防いでいる。
