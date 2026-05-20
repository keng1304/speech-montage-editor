---
name: speech-montage-editor
description: 🎙️ Speech Montage Editor — 從多場記者會 / 多人致詞 / 跨日訪談原始素材，找出指定主題的金句 sound bite，拼接成通順的政策片 / 形象片 / 頒獎影片。完整 5 階段：① ffmpeg 切音檔 + whisper-cli 抽逐字稿 ② 主題對位精選 sound bite ③ 三方角色 review 修內容通順 ④ 多輪修訂 V1→V2 ⑤ 產 FCP7 多來源 XML + 配套 SRT，Premiere/DaVinci 一鍵 import。觸發關鍵字：「長官致詞」「VIP 致詞」「政府影片」「政策片」「企業形象片」「致詞蒙太奇」「多訪談剪接」「金句編輯」「總統發言剪」「院長致詞」「主委訪談」「頒獎影片」「年會影片」「校長致詞」「創辦人發言」「多場合 mix 剪接」「source bin 一次調色」「FCP7 XML 怎麼寫」「PR import XML」「multi-source montage」「political speech edit」。
---

# Speech Montage Editor — 致詞蒙太奇編輯器

從一堆記者會 / 訪談 / 致詞影片，找出主題金句，拼成 1-3 分鐘通順的影片，最後產 **FCP7 多來源 XML** 給 Premiere / DaVinci 一鍵 import。

## 適用 / 不適用

✅ **適用**：
- 政策片（總統 / 院長 / 部會首長 / 召集人 多人接力）
- 企業形象片（CEO / 高管 / 客戶 多人致詞）
- 頒獎/年會影片（主辦方致詞 + 評審講評 + 得獎感言 mix）
- 紀錄片（多場合採訪精華蒙太奇）
- 校友 / 校史片（校長 + 教授 + 校友訪談 mix）

❌ **不適用**：
- 單人單場 talk → 用其他單來源剪接工具
- 純 AI 生成內容
- 短於 30 秒 IG Reels
- 不需要主題挑選的純活動回顧 → 直接 ffmpeg concat

---

## 流程 SOP（5 階段）

### Phase 1 · 素材接收 + 規格盤點

收齊每個 source 檔案的：
- 路徑（本地 / 外接硬碟）
- 解析度 / fps / codec / pix_fmt / colorspace
- 總時長
- 客戶標的「重點段落時間範圍」（如「19:00-26:00 = 委員 A 致詞」）

**確認指令**：
```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height,r_frame_rate,codec_name,pix_fmt,color_space \
  -of default=noprint_wrappers=1 "/path/to/source.mp4"
```

**判斷**：
- 4K HEVC 10bit slog3 / s-log2 → 標記「需套 LUT 還原色彩」
- 1080p H.264 yuv420p bt709 → 標記「標準色不套 LUT」
- 不同 fps mix → 確認 sequence rate 用最高 fps（通常 60p NTSC = 60000/1001）

### Phase 2 · 切音檔 + 抽逐字稿

對每段「重點時間範圍」用 ffmpeg 切音檔：
```bash
ffmpeg -y -ss <in_sec> -i "$SRC" -t <duration_sec> \
  -vn -ac 1 -ar 16000 -c:a libmp3lame -b:a 64k \
  output.mp3
```

跑 whisper-cli 抽 SRT（**必須 -osrt 拿 timecode**，不只 -otxt）：
```bash
WHISPER_MODEL="$HOME/.models/whisper/ggml-small.bin"
whisper-cli -m "$WHISPER_MODEL" -l zh -osrt -of clip_srt path/to/clip.mp3
```

#### 台語場景選配：Whisper timestamps + Breeze-ASR-26 文字

Breeze-ASR-26 適合台語語音辨識，但模型輸出是華語字元，且 pipeline 本身不提供 SRT timecode。speech-montage-editor 的 FCP7 XML / SRT 流程仍以 timecode 為核心，所以台語素材改走雙引擎：

1. 中文為主：維持預設 `whisper-cli -l zh -osrt`，直接取得 SRT。
2. 台語為主或台華混雜：先用 `whisper-cli -l zh -osrt` 取得 timestamps，再用 `templates/whisper_breeze_combo.py --engine dual` 逐段切音檔給 Breeze 重轉文字，保留原 SRT 時間碼。
3. Breeze 結果只替換字幕文字，不改 segment start/end；若文字長度明顯不合音檔，回 Phase 4 做人工校對，不直接交付。

```bash
python3 templates/whisper_breeze_combo.py "$AUDIO" \
  --engine dual \
  --whisper-model "$HOME/Documents/影像流自動化/.models/whisper/ggml-small.bin" \
  --out-dir output \
  --diff
```

輸出：
- `output/<audio>.dual.srt`：保留 whisper timecode、文字改為 Breeze-ASR-26 重轉結果
- `output/<audio>.diff.md`：逐段列出 whisper vs Breeze 差異，Phase 4 校稿時必讀

限制揭露：
- Breeze-ASR-26 輸出華語字元，不是台語正字。
- 口音、領域詞、現場噪音會影響準確度。
- 台語段落一定保留 diff report 給 Keng / 剪輯者人工複核，不能當成免校字幕。

YouTube source 用 yt-dlp 抓字幕或音訊轉錄：
```bash
yt-dlp --write-sub --sub-lang zh "https://youtube.com/..."
# 字幕跑爛時補跑 whisper:
whisper-cli -m "$WHISPER_MODEL" -l zh -osrt -of "${vid}_srt" path/to/audio.mp3
```

⚠️ **whisper 中文小模型常見錯字**：同音字、罕用字、人名、機構名常錯。第 4 階段修正。
⚠️ **YouTube 字幕陷阱**：YT 自動字幕有時被 spam 帳號污染（垃圾廣告字串重複），看到要重跑 whisper。

#### 🔊 Phase 2.5 · SRT 時間戳波型校正（2026-05-05 加）

**痛點**：whisper / YT auto-caption 出來的 SRT 時間戳常有 0.5-3 秒偏移（尤其長片 / 多語切換 / 背景音樂強），多場記者會拼接時對齊會跳。

**核心原理**：
> SRT 時間戳是 STT 模型推測 / 響度經過 + VAD 是物理測量 — **物理永遠贏推測**

**4 步校正 SOP**：

```bash
# Step 1: ffmpeg silencedetect 抓 silence 邊界（粗校）
ffmpeg -i clip.mp3 -af silencedetect=noise=-30dB:d=0.3 -f null - 2>&1 \
  | grep -E "silence_(start|end)" > silence_log.txt

# Step 2: 算響度經過（dB profile per second）
ffmpeg -i clip.mp3 -af "loudnorm=print_format=json,astats=metadata=1:reset=1" \
  -f null - 2>loudness.log

# Step 3: VAD 抓 voice onset（細校 - 用 silero-vad 或 pyannote）
python -c "
import torch
model, utils = torch.hub.load('snakers4/silero-vad', 'silero_vad')
(get_speech_timestamps, _, read_audio, _, _) = utils
wav = read_audio('clip.mp3', sampling_rate=16000)
speech_timestamps = get_speech_timestamps(wav, model, sampling_rate=16000)
# 輸出 JSON: [{start: 480, end: 12800}, ...] (samples)
"

# Step 4: SRT 每段起點 snap 到最近 voice onset
# 容忍 ±0.3s；偏移 > 1s 段標 ⚠️ 給 Phase 4 人工 review
python templates/srt_align.py clip_srt.srt voice_segments.json -o clip_srt_aligned.srt
```

**何時必跑**：
- 多場記者會拼接（同講者跨日 timecode 必須準）
- 字幕燒進畫面（偏 0.5s 觀眾就感覺得到）
- 客戶用 SRT 自己剪（給未對齊版會被退）

**何時可跳**：
- 單場短片 < 60 秒（whisper 在短片偏移小）
- 純做 sound bite 挑選（剪輯時手工對齊更快）

**跟既有工具棧共用**：同一個 ffmpeg 跑既給 Phase 5 字幕配套用，也給此 Phase 2.5 校正用 — **一次跑兩用**，不額外加成本。

**對位 atom A042**：「不是進步，是更精確的失敗」— 校正只能修時間戳偏移，**改不了 whisper 同音錯字** + **判不到語氣 / 停頓含義**。Phase 4 三方角色 review 仍必須走。

### Phase 3 · 主題對位精選 sound bite

讀完所有 SRT 後，根據客戶 brief 的「主軸關鍵字」找金句。

**精選原則**：
1. **金句優先**（有畫面感、可截圖、能引用）
2. **短句>長句**（剪接靈活，便於拼接）
3. **避免口誤段**（whisper 顯示同句重複時 = 講者口誤，跳過中間）
4. **跨場合可拼接**（同一講者不同場合可混剪，畫面自然切換）
5. **找呼應點**（不同人講相似觀念 → 串成「集體共識」感）

**輸出**：每位講者「主推 sound bite + 1-2 個備用」表，附原始檔精準 timecode。

### Phase 4 · 三方角色 review + 內容通順

**這是最重要的一步**。Whisper 直接輸出 + 主題挑選後的 V1，常常**節奏一氣呵成感不夠**、**像 quote 硬黏**、**有空洞段**。

走「三方角色 roleplay」review：
- **製作人視角**：整體溝通效果、平衡、隱形風險
- **目標族群 A**（圈內人 = 案件直接服務對象）：被觸動感、會不會分享給夥伴
- **目標族群 B**（圈外人 = 想加入但還沒加入）：被推一把感、會不會 google「下一屆怎麼參加」

逐段討論 → 找出共識的 4-5 個改進點 → 出 V2 修訂稿

**常見修訂類型**：
1. **重複砍**（兩位講者講同一件事 → 留氣場最重的那位）
2. **negative 詞替換**（語境帶 negative 聯想的字眼）
3. **抽象金句砍**（太政治話術 / 太空洞）
4. **個人經驗段優先**（破政治話術用，但要在客戶順序限制內）
5. **客戶可選版本並陳**（如同一段「保真版 / 中性版 / 省略版」3 版 render 讓客戶挑）

### Phase 5 · 產 FCP7 多來源 XML + 配套 SRT

**腳本**：`templates/_make_xml_multi.py`（依 `config.example.yaml` 修改）

**關鍵邏輯**：
- 每個 source 第一次 reference 時包含完整 `<file>` 定義（含 path/rate/duration），後續用 `<file id="src-X"/>`
- 每個 clipitem 的 `in`/`out` 用 **source 自己的 frame rate** 計算
- `start`/`end` 用 **sequence rate**（4K 60p NTSC = 60000/1001）
- 跨不同 fps 的 source 在 mixed timeline 上 PR/DaVinci 會自動 conform

**字幕走 SRT 配套**（不嵌進 XML，FCP7 規範沒原生 caption）：
- SRT 時間軸對齊 timeline 0:00 起算
- 配合 XML 同 sequence import → PR 自動建 Caption Track
- 在 Caption Track 套自己的字型樣式

---

## 📂 工具總覽

| 工具 | 用途 |
|------|------|
| `templates/_make_xml_multi.py` | 多來源 FCP7 XML 生成主腳本 |
| `templates/config.example.yaml` | 範本配置（sources + clips）|
| `whisper-cli` (whisper.cpp) | 中文逐字稿（含 SRT timecode）|
| `ffmpeg` | 切片 / 抽音 / 規格檢查 |
| `yt-dlp` | YouTube source 抽取 |
| Sony 官方 LUT | slog3→bt709 還原色彩（DaVinci Resolve 內建提供）|

---

## 🚪 閘門規則

| 閘門 | 必過條件 | 風險級別 |
|------|---------|---------|
| **Gate 1 · M1 釐清** | 客戶確認接案結構 / 預算 / 截止日 / 受訪者名單 / 素材取得方式 | high |
| **Gate 2 · 結構鎖定** | 客戶拍板基調、順序、結尾形式、VO 來源（真人 / TTS）| high |
| **Gate 3 · sound bite V1 review** | 客戶看完逐字稿精選清單 + timecode 對照，三方角色 review 完出 V2 | medium |
| **Gate 4 · V2 拍板** | 客戶對 V2 修訂稿（含並陳版本選項）拍板 | high |
| **Gate 5 · A-roll 初剪預覽** | 出 mp4 給客戶看節奏，確認 OK 才出 XML | medium |
| **Gate 6 · 客戶第一次審片** | 客戶（端 + 承包方）對 V2 拍板 | critical |
| **Gate 7 · 終剪 master** | DCP 規格 + 字幕 burnt-in 版 + 多版渲染（如有並陳）| critical |

---

## 🛡️ 誠實揭露規則

每個對外輸出前必揭露：
1. **whisper 字幕落差**：明確標出 whisper 錯字段，請客戶對照實際音檔校對
2. **YT 影片畫質上限**：YouTube 最高解析度 + 是否符合客戶 4K 要求
3. **混合 fps 影響**：30fps source 在 60p timeline 會 conform（PR 內建 frame interpolation 通常 OK，但偶爾卡頓需手動 frame sampling）
4. **外接硬碟依賴**：multi-source XML 路徑指外接路徑時，硬碟拔掉 timeline missing
5. **AI 修正版 vs 原音對齊**：如有 TTS 補錄某句，標出哪幾秒是 AI VO

---

## 演進紀錄

- v1.0 — 多場記者會案首次驗證（4 source / 11 段 / 5 位接力 / 4K slog3 + 1080p bt709 mixed）。涵蓋多 fps mix / multi-source XML / 三方角色 review / 客戶並陳版本。
- v1.1（2026-05-05）— 加 Phase 2.5「SRT 時間戳波型校正」。痛點：whisper / YT auto-caption 時間戳偏 0.5-3s。解法：ffmpeg silencedetect + silero-vad 反推實際 voice onset → snap SRT 每段起點。同 ffmpeg 跑既給 Phase 5 字幕配套用，也給校正用，一次跑兩用。對位 atom A042 邊界：校正修不了 whisper 錯字，Phase 4 review 仍必走。
