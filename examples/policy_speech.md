# 範例：政策片 · 多場合 5 講者接力

> 通用範例。改成你的實際接案情境即可。

## 案件情境

- **客戶**：政府單位（部會/委員會/大學/企業）
- **目標**：把 4 場記者會 / 訪談原檔，剪成 2 分鐘政策片
- **5 位講者**：總統 → 院長 → 主管首長 → 召集人 A → 召集人 B
- **總長**：120s（含 hook 字卡 + 接力 + outro 字卡）

## 5 階段實際產出

### Phase 1 · 素材接收
4 個 source（3 種 fps / 兩種色域）：

| Source ID | Spec | 講者 |
|-----------|------|------|
| `speaker_a_yt` | 1080p 30p（既有 YouTube 影片）| 總統 |
| `speaker_b_press` | 4K 60p slog3（記者會現場拍）| 院長 |
| `speaker_c_short` | 1080p 60p bt709（辦公室短致詞）| 主管首長段 1 |
| `speaker_d_press2` | 4K 60p slog3（第二場記者會）| 主管首長段 2 + 召集人 A + 召集人 B |

`config.yaml` 範例見 `templates/config.example.yaml`。

### Phase 2 · 切音檔 + 抽逐字稿
共 5 段音檔切片 + 1 支 YT：
```bash
# 4 個記者會段切音檔
for clip in zhuo yeh chiu huang yeh_short; do
  ffmpeg -y -ss <in_sec> -i "$SRC" -t <duration> \
    -vn -ac 1 -ar 16000 -c:a libmp3lame -b:a 64k \
    "audio_clips/${clip}.mp3"
done

# YouTube 抓
yt-dlp -x --audio-format mp3 "https://youtube.com/watch?v=xxx"

# Whisper 跑 SRT
for f in audio_clips/*.mp3; do
  base=$(basename "$f" .mp3)
  whisper-cli -m ~/.models/whisper/ggml-small.bin -l zh -osrt -of "transcripts/${base}_srt" "$f"
done
```

### Phase 3 · 主題對位精選
主軸（範例）：陪伴 / 扶持 / 國家是後盾 / 未來

每位講者主推 + 備用 sound bite 列在 `sound_bites_v1.md`。

呼應發現範例：
1. 兩位講者講同一件事 → 拼接強化
2. A 講者「孤獨但不孤單」呼應 B 講者「不孤軍奮戰」
3. C 講者「陪伴跟接軌」直接對應主軸「陪伴」
4. 系列名稱呼應金句（如「綻放」「萌芽」）

### Phase 4 · 三方角色 review
- **製作人**：節奏一氣呵成感、平衡
- **角色 A**（圈內人 = 服務對象）：金句被觸動
- **角色 B**（圈外人 = 想加入未加入）：被推一把感

V2 修訂常見 4 處：
1. 重複砍（兩位講者同義 → 留氣場最重的）
2. negative 詞替換（如「輸血」→「共同打造」）
3. 抽象金句砍（太政治話術）
4. 客戶可選版本並陳（保真 / 中性 / 省略 3 版 render 給挑）

### Phase 5 · XML + SRT 輸出
```bash
python3 templates/_make_xml_multi.py my_project.yaml --output policy_v2.xml --name "Policy_V2_Timeline"
```

輸出：
- `policy_v2.xml`（11 段 / 5108 frames @ 59.94p / 85.22s）
- `policy_v2_subtitle.srt`（20 句 / 對齊 timeline 0:00 起算）

PR 流程：
1. `File → Import → policy_v2.xml` — timeline 排好
2. 同 sequence 上 `File → Import → policy_v2_subtitle.srt` — Caption Track 自動對齊

## 經驗值

| 項 | 實際 |
|---|---|
| 5 段逐字稿抽取 | ~10 分鐘 |
| Sound bite 精選 + 三方 review | ~30 分鐘 |
| V2 修訂 + XML/SRT 產出 | ~15 分鐘 |
| **總前置製作** | **<1 小時** |
| 後續客戶審片 + 修改 | 看案件 |
