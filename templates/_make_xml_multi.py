#!/usr/bin/env python3
"""
Speech Montage FCP7 XML Generator (Multi-source Edition)
========================================================
從 config.yaml 讀取多個原始 source + N 段 timeline 對照，
產 FCP7 XML 給 Premiere / DaVinci Resolve 一鍵 import。

特色：
- 多來源混合（不同 fps / 不同色域可共存）
- 引用原始 source（保留 10bit slog3 等高品質編碼）
- 在 NLE source bin 一次套 LUT / audio enhance 全段生效

用法：
    python3 _make_xml_multi.py config.yaml [--output timeline.xml]

config.yaml 範例：見 templates/config.example.yaml
"""
import argparse
import sys
from pathlib import Path
from urllib.parse import quote

try:
    import yaml
except ImportError:
    sys.exit("❌ 需要 PyYAML：pip install pyyaml")


def to_seq_frame(sec: float, seq_fps: float) -> int:
    return round(sec * seq_fps)


def to_src_frame(sec: float, fps_n: int, fps_d: int) -> int:
    return round(sec * fps_n / fps_d)


def src_rate_xml(fps_n: int, fps_d: int) -> str:
    if fps_d == 1001:
        return f"<rate><timebase>{fps_n//1000}</timebase><ntsc>TRUE</ntsc></rate>"
    elif fps_d == 1:
        return f"<rate><timebase>{fps_n}</timebase><ntsc>FALSE</ntsc></rate>"
    else:
        return f"<rate><timebase>{round(fps_n/fps_d)}</timebase><ntsc>FALSE</ntsc></rate>"


def file_xml(sid: str, src: dict, full: bool = True) -> str:
    if not full:
        return f'<file id="src-{sid}"/>'
    src_dur_frames = to_src_frame(src["duration_sec"], src["fps_n"], src["fps_d"])
    rate = src_rate_xml(src["fps_n"], src["fps_d"])
    fname = Path(src["path"]).name
    furl = "file://localhost" + quote(src["path"])
    return f"""<file id="src-{sid}">
            <name>{fname}</name>
            <pathurl>{furl}</pathurl>
            {rate}
            <duration>{src_dur_frames}</duration>
            <media>
              <video><samplecharacteristics><width>{src['width']}</width><height>{src['height']}</height></samplecharacteristics></video>
              <audio><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics><channelcount>2</channelcount></audio>
            </media>
          </file>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config", help="YAML 配置檔路徑")
    ap.add_argument("--output", "-o", default=None, help="輸出 XML 路徑（預設 <config_name>.xml）")
    ap.add_argument("--name", default="Speech_Montage_Timeline", help="Sequence 名稱")
    args = ap.parse_args()

    cfg_path = Path(args.config).expanduser().resolve()
    if not cfg_path.exists():
        sys.exit(f"❌ config 檔不存在：{cfg_path}")
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))

    seq = cfg["sequence"]
    sources = cfg["sources"]
    clips = cfg["clips"]

    seq_timebase = seq["timebase"]
    seq_ntsc = seq.get("ntsc", "FALSE")
    seq_w = seq.get("width", 3840)
    seq_h = seq.get("height", 2160)
    if str(seq_ntsc).upper() == "TRUE":
        seq_fps = (seq_timebase * 1000) / 1001
    else:
        seq_fps = float(seq_timebase)

    seen_sources = set()
    clipitems_v, clipitems_a = [], []
    cur = 0

    for i, c in enumerate(clips, start=1):
        name = c["name"]
        sid = c["source"]
        if sid not in sources:
            sys.exit(f"❌ clip {name} 引用未定義 source：{sid}")
        src = sources[sid]
        src_in_frame = to_src_frame(c["in_sec"], src["fps_n"], src["fps_d"])
        src_out_frame = to_src_frame(c["in_sec"] + c["dur_sec"], src["fps_n"], src["fps_d"])
        seq_dur_frame = to_seq_frame(c["dur_sec"], seq_fps)

        full = sid not in seen_sources
        seen_sources.add(sid)
        file_def = file_xml(sid, src, full=full)
        src_rate = src_rate_xml(src["fps_n"], src["fps_d"])

        clipitems_v.append(f"""<clipitem id="clipitem-v-{i}">
            <name>{name}</name>
            <duration>{seq_dur_frame}</duration>
            {src_rate}
            <start>{cur}</start>
            <end>{cur + seq_dur_frame}</end>
            <in>{src_in_frame}</in>
            <out>{src_out_frame}</out>
            {file_def}
            <link><linkclipref>clipitem-v-{i}</linkclipref><mediatype>video</mediatype><trackindex>1</trackindex><clipindex>{i}</clipindex></link>
            <link><linkclipref>clipitem-a-{i}</linkclipref><mediatype>audio</mediatype><trackindex>1</trackindex><clipindex>{i}</clipindex></link>
          </clipitem>""")

        clipitems_a.append(f"""<clipitem id="clipitem-a-{i}">
            <name>{name}</name>
            <duration>{seq_dur_frame}</duration>
            {src_rate}
            <start>{cur}</start>
            <end>{cur + seq_dur_frame}</end>
            <in>{src_in_frame}</in>
            <out>{src_out_frame}</out>
            <file id="src-{sid}"/>
            <sourcetrack><mediatype>audio</mediatype></sourcetrack>
          </clipitem>""")

        cur += seq_dur_frame

    total_frames = cur

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE xmeml>
<xmeml version="5">
  <sequence id="seq-1">
    <name>{args.name}</name>
    <duration>{total_frames}</duration>
    <rate><timebase>{seq_timebase}</timebase><ntsc>{seq_ntsc}</ntsc></rate>
    <media>
      <video>
        <format><samplecharacteristics><width>{seq_w}</width><height>{seq_h}</height><pixelaspectratio>square</pixelaspectratio><rate><timebase>{seq_timebase}</timebase><ntsc>{seq_ntsc}</ntsc></rate></samplecharacteristics></format>
        <track>
{chr(10).join(clipitems_v)}
        </track>
      </video>
      <audio>
        <format><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics></format>
        <track>
{chr(10).join(clipitems_a)}
        </track>
      </audio>
    </media>
  </sequence>
</xmeml>
"""

    out_path = Path(args.output) if args.output else cfg_path.with_suffix(".xml")
    out_path.write_text(xml, encoding="utf-8")
    print(f"✅ {out_path}")
    print(f"📐 sequence: {total_frames} frames @ {seq_fps:.4f}fps = {total_frames/seq_fps:.2f}s")
    print(f"📦 sources referenced: {len(seen_sources)} 個")
    for sid in seen_sources:
        print(f"   - {sid}: {sources[sid]['path']}")


if __name__ == "__main__":
    main()
