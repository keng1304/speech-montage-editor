#!/usr/bin/env python3
"""Combine whisper-cli SRT timing with Breeze-ASR-26 segment text."""

from __future__ import annotations

import argparse
import dataclasses
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MODEL_ID = "MediaTek-Research/Breeze-ASR-26"
DEFAULT_WHISPER_MODEL = (
    Path.home() / "Documents/影像流自動化/.models/whisper/ggml-small.bin"
)


@dataclasses.dataclass
class Segment:
    index: int
    start: str
    end: str
    text: str


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=True, text=True, capture_output=True)


def srt_to_seconds(value: str) -> float:
    hours, minutes, rest = value.split(":")
    seconds, millis = rest.split(",")
    return int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(millis) / 1000


def parse_srt(path: Path) -> list[Segment]:
    raw = path.read_text(encoding="utf-8-sig")
    blocks = re.split(r"\n\s*\n", raw.strip())
    segments: list[Segment] = []
    for block in blocks:
        lines = [line.strip("\ufeff") for line in block.splitlines() if line.strip()]
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        start, end = [part.strip() for part in lines[1].split("-->", 1)]
        segments.append(Segment(int(lines[0]), start, end, " ".join(lines[2:]).strip()))
    return segments


def write_srt(segments: list[Segment], path: Path) -> None:
    chunks = []
    for idx, seg in enumerate(segments, start=1):
        chunks.append(f"{idx}\n{seg.start} --> {seg.end}\n{seg.text.strip()}\n")
    path.write_text("\n".join(chunks), encoding="utf-8")


def run_whisper(audio: Path, out_base: Path, model: Path, language: str) -> Path:
    cmd = [
        "whisper-cli",
        "-m",
        str(model),
        "-l",
        language,
        "-osrt",
        "-of",
        str(out_base),
        str(audio),
    ]
    run(cmd)
    srt = out_base.with_suffix(".srt")
    if not srt.exists():
        alt = Path(str(out_base) + ".srt")
        if alt.exists():
            return alt
        raise FileNotFoundError(f"whisper-cli did not create SRT near {out_base}")
    return srt


def cut_segment(audio: Path, seg: Segment, out_path: Path) -> None:
    start = srt_to_seconds(seg.start)
    end = srt_to_seconds(seg.end)
    duration = max(0.01, end - start)
    run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{start:.3f}",
            "-i",
            str(audio),
            "-t",
            f"{duration:.3f}",
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            str(out_path),
        ]
    )


def select_device() -> tuple[str, int | str]:
    import torch

    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps", "mps"
    if torch.cuda.is_available():
        return "cuda", 0
    return "cpu", -1


def make_breeze_pipeline():
    from transformers import pipeline

    device_name, device_arg = select_device()
    return device_name, pipeline(
        task="automatic-speech-recognition",
        model=MODEL_ID,
        device=device_arg,
    )


def breeze_text(pipe, audio_path: Path) -> str:
    result = pipe(str(audio_path))
    if isinstance(result, dict):
        return str(result.get("text", "")).strip()
    return str(result).strip()


def write_diff_report(
    path: Path,
    original: list[Segment],
    updated: list[Segment],
    metadata: dict[str, object],
) -> None:
    lines = ["# Whisper x Breeze Diff Report", "", "## Metadata"]
    for key, value in metadata.items():
        lines.append(f"- {key}: {value}")
    lines += ["", "## Segment Diff"]
    for old, new in zip(original, updated):
        changed = old.text.strip() != new.text.strip()
        lines.append(f"### Segment {old.index} {old.start} --> {old.end}")
        lines.append(f"- changed: {changed}")
        lines.append(f"- whisper: {old.text.strip()}")
        lines.append(f"- breeze: {new.text.strip()}")
        if changed:
            diff = " ".join(
                difflib.ndiff([old.text.strip()], [new.text.strip()])
            )
            lines.append(f"- diff: `{diff}`")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def dual_from_srt(
    audio: Path,
    source_srt: Path,
    out_srt: Path,
    diff_path: Path,
    mock: bool,
) -> None:
    original = parse_srt(source_srt)
    updated = [dataclasses.replace(seg) for seg in original]
    started = time.perf_counter()
    metadata: dict[str, object] = {
        "engine": "dual",
        "model": MODEL_ID,
        "source_srt": str(source_srt),
        "mock": mock,
    }
    if mock:
        for seg in updated:
            seg.text = f"[MOCK Breeze] {seg.text}".strip()
        metadata["device"] = "mock"
    else:
        device, pipe = make_breeze_pipeline()
        metadata["device"] = device
        with tempfile.TemporaryDirectory(prefix="breeze_segments_") as tmp:
            tmpdir = Path(tmp)
            for seg in updated:
                segment_audio = tmpdir / f"segment_{seg.index:04d}.wav"
                cut_segment(audio, seg, segment_audio)
                seg.text = breeze_text(pipe, segment_audio) or seg.text

    metadata["segments"] = len(updated)
    metadata["processing_time_sec"] = round(time.perf_counter() - started, 3)
    write_srt(updated, out_srt)
    write_diff_report(diff_path, original, updated, metadata)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", type=Path)
    parser.add_argument("--engine", choices=["breeze", "whisper", "dual"], default="dual")
    parser.add_argument("--out-dir", type=Path, default=Path("output"))
    parser.add_argument("--whisper-model", type=Path, default=DEFAULT_WHISPER_MODEL)
    parser.add_argument("--language", default="zh")
    parser.add_argument("--source-srt", type=Path)
    parser.add_argument("--diff", action="store_true")
    parser.add_argument("--mock-breeze", action="store_true")
    args = parser.parse_args()

    if not args.audio.exists():
        print(f"audio not found: {args.audio}", file=sys.stderr)
        return 2
    args.out_dir.mkdir(parents=True, exist_ok=True)

    stem = args.audio.stem
    out_srt = args.out_dir / f"{stem}.{args.engine}.srt"
    diff_path = args.out_dir / f"{stem}.diff.md"

    if args.engine == "whisper":
        if not args.whisper_model.exists():
            print(f"whisper model not found: {args.whisper_model}", file=sys.stderr)
            return 2
        srt = run_whisper(args.audio, args.out_dir / f"{stem}.whisper", args.whisper_model, args.language)
        print(json.dumps({"engine": "whisper", "srt": str(srt)}, ensure_ascii=False))
        return 0

    if args.engine == "breeze":
        from breeze_test import transcribe

        payload = transcribe(args.audio, None)
        txt = args.out_dir / f"{stem}.breeze.txt"
        txt.write_text(str(payload.get("text", "")), encoding="utf-8")
        print(json.dumps({"engine": "breeze", "text": str(txt)}, ensure_ascii=False))
        return 0

    source_srt = args.source_srt
    if source_srt is None:
        if not args.whisper_model.exists():
            print(f"whisper model not found: {args.whisper_model}", file=sys.stderr)
            return 2
        source_srt = run_whisper(
            args.audio,
            args.out_dir / f"{stem}.whisper",
            args.whisper_model,
            args.language,
        )
    dual_from_srt(args.audio, source_srt, out_srt, diff_path, args.mock_breeze)
    print(
        json.dumps(
            {"engine": "dual", "srt": str(out_srt), "diff": str(diff_path)},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
