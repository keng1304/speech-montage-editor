#!/bin/bash
# Speech Montage Editor · 安裝到 Claude Code skills 目錄
set -e

SKILL_NAME="speech-montage-editor"
TARGET="$HOME/.claude/skills/$SKILL_NAME"
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

echo "🎙️  Speech Montage Editor — 安裝中..."
echo ""

if [ -d "$TARGET" ]; then
  echo "⚠️  $TARGET 已存在"
  read -p "覆蓋？(y/N) " -n 1 -r
  echo
  if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "取消安裝"
    exit 0
  fi
  rm -rf "$TARGET"
fi

mkdir -p "$TARGET"
cp -R "$SCRIPT_DIR/SKILL.md" "$TARGET/"
cp -R "$SCRIPT_DIR/templates" "$TARGET/"
cp -R "$SCRIPT_DIR/examples" "$TARGET/"

echo "✅ 安裝完成 → $TARGET"
echo ""
echo "下一步："
echo "  1. ./preflight.sh        檢查依賴"
echo "  2. cp templates/config.example.yaml my_project.yaml"
echo "  3. 改 my_project.yaml 的 sources + clips"
echo "  4. python3 templates/_make_xml_multi.py my_project.yaml"
echo ""
echo "在 Claude Code 觸發此 skill：說「致詞蒙太奇」「政策片」「multi-source xml」等關鍵字"
