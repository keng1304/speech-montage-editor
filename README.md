<div align="center">

<img src="assets/banner.svg" alt="Speech Montage Editor" width="100%" />

# 🎙️ Speech Montage Editor

**致詞蒙太奇編輯器 — 把多場記者會拼成 2 分鐘政策片**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-orange)](https://docs.claude.com/en/docs/claude-code)
[![Premiere](https://img.shields.io/badge/Premiere-Pro-9999ff)](https://www.adobe.com/products/premiere.html)
[![DaVinci](https://img.shields.io/badge/DaVinci-Resolve-ec1c24)](https://www.blackmagicdesign.com/products/davinciresolve)
[![Whisper](https://img.shields.io/badge/whisper-cpp-success)](https://github.com/ggerganov/whisper.cpp)

從多場記者會 / 多人致詞 / 跨日訪談原始素材，找出指定主題的金句 sound bite，<br>
拼接成通順的政策片 / 形象片 / 頒獎影片，產 FCP7 多來源 XML 給 Premiere/DaVinci 一鍵 import。

</div>

---

## ✨ 為什麼有這個 skill

剪過政策片 / 多訪談蒙太奇都知道痛點：

- 客戶丟 5 場記者會原檔（總長 8 小時）說「找出新創相關金句拼 2 分鐘」
- 每場原檔在外接硬碟，4K HEVC 10bit slog3，開 PR scrubbing 慢
- whisper 跑出來的逐字稿錯字一堆，還要對照原音校對
- 拼出來的 V1 像 5 個 quote 硬黏，**節奏一氣呵成感不夠**
- 客戶說「這句不能用」「這個順序要改」`→` 又要重新 export
- 想自己寫 FCP7 XML？跨不同 fps 的 source 規範查到吐血

這個 skill 把上述痛點包成 **5 階段 SOP**，從原始素材到 PR 一鍵 import 全自動。

---

## 🎯 5 階段流程

```
Phase 1 · 素材接收      → ffprobe 確認 fps / colorspace / slog3
Phase 2 · 切音檔抽逐字稿 → ffmpeg + whisper-cli (-osrt 拿 timecode)
Phase 3 · 主題對位金句   → 5 條精選原則 + 找呼應點
Phase 4 · 三方角色 review → 製作人 + 圈內人 + 圈外人 三視角審稿
Phase 5 · 產 FCP7 XML   → multi-source 規範 + 配套 SRT
```

最終交付：

- **`timeline.xml`**（FCP7 multi-source）— Premiere / DaVinci 一鍵 import，timeline 自動排好
- **`subtitle.srt`**（對齊 timeline 0:00 起算）— PR import 為 Caption Track，自套字型樣式
- 在 NLE 裡對 source bin 一次套 LUT / audio enhance — 全段自動同步

---

## 🚀 安裝

```bash
# 1. clone 到任何位置
git clone https://github.com/keng1304/speech-montage-editor.git
cd speech-montage-editor

# 2. 安裝（複製到 Claude Code skills 目錄）
./install.sh

# 3. 環境檢查
./preflight.sh
```

依賴：
- macOS / Linux
- [Claude Code](https://docs.claude.com/en/docs/claude-code) (CLI / VSCode plugin)
- `ffmpeg` (`brew install ffmpeg` / `apt install ffmpeg`)
- `whisper.cpp` (`brew install whisper-cpp` 或 [從 source build](https://github.com/ggerganov/whisper.cpp))
- `yt-dlp` 選用（YouTube source）
- Python 3.9+ + `pyyaml` (`pip install pyyaml`)

### 台語素材選配：Breeze-ASR-26

預設流程仍使用 `whisper-cli -osrt` 產生逐字稿與 SRT timecode。台語素材可改用雙引擎流程：先用 Whisper 產生 SRT 時間碼，再用 MediaTek Research `Breeze-ASR-26` 逐段重轉文字，最後輸出保留原時間碼的新 SRT 與逐段 diff report。

Breeze-ASR-26 的輸出是華語字元，不是台語正字；它適合用來改善台語語音的可讀字幕草稿，但仍需要人工校對。這個做法保留既有 XML / SRT 剪輯流程，也讓台語素材有更好的文字起點。

```bash
python3 templates/whisper_breeze_combo.py audio.wav \
  --engine dual \
  --out-dir output \
  --diff
```

English: for Taiwanese Hokkien audio, the optional dual-engine workflow keeps Whisper timestamps and replaces each segment's text with a Breeze-ASR-26 transcription. Treat the output as a better subtitle draft, not as a final transcript.

---

## 📂 結構

```
speech-montage-editor/
├── README.md
├── LICENSE
├── SKILL.md                   # Claude Code skill 主文件
├── install.sh                 # 安裝到 ~/.claude/skills/
├── preflight.sh               # 環境檢查
├── templates/
│   ├── _make_xml_multi.py     # FCP7 XML 生成主腳本
│   ├── breeze_test.py          # Breeze-ASR-26 smoke test
│   ├── whisper_breeze_combo.py # Whisper timestamps + Breeze text
│   └── config.example.yaml    # YAML 配置範例
└── examples/
    └── policy_speech.md       # 政策片 4 場合 5 講者範例
```

---

## ⚡ 快速範例

```bash
# 1. 改你的 config
cp templates/config.example.yaml my_project.yaml
vim my_project.yaml                        # 改 sources path + clips 列表

# 2. 產 XML
python3 templates/_make_xml_multi.py my_project.yaml

# 輸出：
# ✅ /path/to/my_project.xml
# 📐 sequence: 5108 frames @ 59.9401fps = 85.22s
# 📦 sources referenced: 4 個
```

3. **Premiere 流程**：
   - `File → Import → 選 my_project.xml` — timeline 自動排好
   - 同 sequence 上 `File → Import → 選 subtitle.srt` — 自動建 Caption Track
   - 在 source bin 對 slog3 source 套 LUT — 全段同步

---

## 🎨 為什麼用 multi-source XML 不切片？

| 方案 | 優點 | 缺點 |
|------|------|------|
| ffmpeg 切 N 段獨立 mp4 + concat | 單檔可播 | 已 re-encode 為 8bit yuv420p（套 LUT 會 banding）<br>修剪每段都要重 export<br>NLE 編輯時無原始素材彈性 |
| **Multi-source FCP7 XML** ✨ | 保留原始 10bit slog3 / HEVC<br>NLE 微調 in/out 即時生效<br>**一次套 LUT 到 source bin → 全段自動套用**<br>Source 換檔只要重連結 timeline 不變 | 需保留原始檔案（可在外接硬碟）|

---

## 🛡️ 誠實揭露

- whisper 中文字幕對人名 / 機構名 / 罕用字常錯，必須對照實際音檔校對
- YouTube 自動字幕有時被 spam 帳號污染（垃圾廣告字串重複），看到要重跑 whisper
- 30fps source 在 60p timeline 會 conform（PR 內建 frame interpolation 通常 OK，偶爾卡頓需手動切 frame sampling）
- multi-source XML 路徑指外接路徑時，硬碟拔掉 timeline missing
- FCP7 XML（2009 規範）沒有原生 caption 元素，字幕走 SRT 配套 import

---

## 📚 相關資源

- [Sony S-Log3 LUT 官方文件](https://pro.sony/en_HK/support-resources/digital-cinema-cameras)
- [Final Cut Pro 7 XML 規範](https://developer.apple.com/library/archive/documentation/AppleApplications/Reference/FinalCutPro_XML/)
- [whisper.cpp](https://github.com/ggerganov/whisper.cpp) — 本地中文逐字稿
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — YouTube source 抽取

---

## 🤝 貢獻

歡迎 PR / Issue。bug / feature request 請開 [GitHub Issue](https://github.com/keng1304/speech-montage-editor/issues)。

---

## 📄 LICENSE

MIT © 2026 — 致詞蒙太奇編輯器
