#!/bin/bash
# Speech Montage Editor · 環境檢查
set +e

echo "🔍 環境檢查"
echo "=============================="

PASS=0
FAIL=0

check() {
  local name=$1; local cmd=$2; local install_hint=$3
  if command -v "$cmd" &> /dev/null; then
    local ver=$($cmd --version 2>&1 | head -1)
    echo "✅ $name → $ver"
    PASS=$((PASS+1))
  else
    echo "❌ $name 未安裝"
    echo "   建議安裝：$install_hint"
    FAIL=$((FAIL+1))
  fi
}

check "ffmpeg"      "ffmpeg"      "brew install ffmpeg / apt install ffmpeg"
check "ffprobe"     "ffprobe"     "ffmpeg 套件附帶"
check "whisper-cli" "whisper-cli" "brew install whisper-cpp"
check "yt-dlp"      "yt-dlp"      "brew install yt-dlp / pip install yt-dlp（選用）"
check "python3"     "python3"     "macOS 內建 / brew install python"

echo ""
echo "🐍 Python 套件檢查"
if python3 -c "import yaml" 2>/dev/null; then
  echo "✅ pyyaml"
  PASS=$((PASS+1))
else
  echo "❌ pyyaml → pip install pyyaml"
  FAIL=$((FAIL+1))
fi

echo ""
echo "🎤 Whisper 模型檢查"
WHISPER_DIR="$HOME/.models/whisper"
if [ -d "$WHISPER_DIR" ] && [ "$(ls -A $WHISPER_DIR 2>/dev/null)" ]; then
  echo "✅ $WHISPER_DIR 模型已就緒："
  ls "$WHISPER_DIR" | sed 's/^/   - /'
  PASS=$((PASS+1))
else
  echo "⚠️  $WHISPER_DIR 沒有模型"
  echo "   建議下載 ggml-small.bin（中文夠用）："
  echo "     mkdir -p $WHISPER_DIR"
  echo "     curl -L https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin -o $WHISPER_DIR/ggml-small.bin"
fi

echo ""
echo "=============================="
echo "✅ 通過：$PASS  /  ❌ 缺少：$FAIL"

if [ $FAIL -gt 0 ]; then
  echo ""
  echo "⚠️  請補齊缺少項目後再使用"
  exit 1
fi
echo ""
echo "🎉 全部就緒！"
