#!/usr/bin/env python3
"""Smoke test for MediaTek-Research/Breeze-ASR-26.

This script intentionally loads the model only during a normal run. Use
`--dry-run` for syntax and environment checks without downloading model files.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

MODEL_ID = "MediaTek-Research/Breeze-ASR-26"


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=True, text=True, capture_output=True)


def audio_length(audio_path: Path) -> float | None:
    try:
        proc = run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(audio_path),
            ]
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    try:
        return float(proc.stdout.strip())
    except ValueError:
        return None


def normalize_to_wav(audio_path: Path, workdir: Path, seconds: float | None) -> Path:
    out = workdir / f"{audio_path.stem}.breeze_16k.wav"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    if seconds:
        cmd += ["-t", f"{seconds:.3f}"]
    cmd += ["-i", str(audio_path), "-vn", "-ac", "1", "-ar", "16000", str(out)]
    run(cmd)
    return out


def select_device() -> tuple[str, int | str]:
    import torch

    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps", "mps"
    if torch.cuda.is_available():
        return "cuda", 0
    return "cpu", -1


def transcribe(audio_path: Path, max_seconds: float | None) -> dict[str, Any]:
    from transformers import pipeline

    workdir = audio_path.parent / ".breeze_tmp"
    workdir.mkdir(exist_ok=True)
    wav_path = normalize_to_wav(audio_path, workdir, max_seconds)
    length = audio_length(wav_path)
    device_name, device_arg = select_device()

    start = time.perf_counter()
    asr = pipeline(
        task="automatic-speech-recognition",
        model=MODEL_ID,
        device=device_arg,
    )
    result = asr(str(wav_path))
    elapsed = time.perf_counter() - start
    return {
        "model": MODEL_ID,
        "device": device_name,
        "audio": str(audio_path),
        "normalized_audio": str(wav_path),
        "audio_length_sec": length,
        "processing_time_sec": round(elapsed, 3),
        "text": result.get("text", "") if isinstance(result, dict) else str(result),
    }


def dry_run(audio_path: Path) -> dict[str, Any]:
    length = audio_length(audio_path)
    return {
        "model": MODEL_ID,
        "device_probe": "deferred",
        "audio": str(audio_path),
        "audio_exists": audio_path.exists(),
        "audio_length_sec": length,
        "mode": "dry-run",
        "note": "No model download or inference was attempted.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", type=Path)
    parser.add_argument("--max-seconds", type=float, default=30.0)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if not args.audio.exists():
        print(f"audio not found: {args.audio}", file=sys.stderr)
        return 2

    payload = dry_run(args.audio) if args.dry_run else transcribe(args.audio, args.max_seconds)
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for key, value in payload.items():
            print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
