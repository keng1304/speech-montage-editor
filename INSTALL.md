# Install

## Base install

```bash
git clone https://github.com/keng1304/speech-montage-editor.git
cd speech-montage-editor
./install.sh
./preflight.sh
```

## Breeze-ASR-26 local setup

```bash
python3.13 -m venv ~/.venvs/breeze-asr
source ~/.venvs/breeze-asr/bin/activate
python -m pip install --upgrade pip
python -m pip install "transformers" "torch" "torchaudio" "accelerate"
```

`ffmpeg`, `ffprobe`, and `whisper-cli` must also be available:

```bash
brew install ffmpeg whisper-cpp
```

Smoke test without downloading the Breeze model:

```bash
~/.venvs/breeze-asr/bin/python templates/breeze_test.py sample.wav --dry-run --json
```

Dual-engine dry run with an existing SRT:

```bash
~/.venvs/breeze-asr/bin/python templates/whisper_breeze_combo.py sample.wav \
  --engine dual \
  --source-srt sample.srt \
  --mock-breeze \
  --out-dir output
```

## Manual actions for Keng

- Review the Breeze section before editing any live Claude skill install.
- Push the GitHub branch and open the PR by hand.
- Run the first real Breeze inference only when the 2B model download is acceptable.
