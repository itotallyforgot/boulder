#!/usr/bin/env bash
# transcribe.sh: turn an interview recording into a speaker-labeled transcript.
#
# CONSENT FIRST. Recording laws vary by place, and many places require every
# party to agree before you record. Ask at the start of the call and get the
# "yes" on the recording itself. If anyone says no, don't record. This is not
# legal advice; check the rules where you and the other people are.
#
# Usage: transcribe.sh RECORDING [OUTDIR]
#   Stereo recordings are split: left channel = you, right channel = them.
#   Mono recordings are transcribed as one unlabeled speaker.
#   OUTDIR defaults to a folder next to the recording. Keep raw audio out of
#   your vault; only the transcript.md belongs there.
#
# Needs: ffmpeg (with ffprobe) and whisper-cli from whisper.cpp.
# Model: $WHISPER_MODEL, default ~/.local/share/whisper-models/ggml-medium.en.bin
set -euo pipefail

if [[ $# -lt 1 || "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  echo "usage: $0 RECORDING [OUTDIR]" >&2
  exit 2
fi

rec="$1"
[[ -f "$rec" ]] || { echo "recording not found: $rec" >&2; exit 2; }
base="$(basename "${rec%.*}")"
outdir="${2:-$(dirname "$rec")/${base}-transcript}"
model="${WHISPER_MODEL:-$HOME/.local/share/whisper-models/ggml-medium.en.bin}"
boulder="$(cd "$(dirname "$0")/.." && pwd)/boulder.py"

missing=0
for tool in ffmpeg ffprobe whisper-cli; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "missing: $tool" >&2
    missing=1
  fi
done
if [[ "$missing" -ne 0 ]]; then
  echo "install: macOS: brew install ffmpeg whisper-cpp" >&2
  echo "         Debian/Ubuntu: sudo apt install ffmpeg, then build whisper.cpp (https://github.com/ggml-org/whisper.cpp)" >&2
  exit 1
fi

if [[ ! -f "$model" ]]; then
  echo "whisper model not found: $model" >&2
  echo "download one from https://huggingface.co/ggerganov/whisper.cpp (files named ggml-*.bin):" >&2
  echo "  medium.en is the minimum for a transcript you'll actually read; large-v3 is better." >&2
  echo "  small models are for quick tests only." >&2
  echo "  mkdir -p \"$(dirname "$model")\" && curl -L -o \"$model\" https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-medium.en.bin" >&2
  echo "or point WHISPER_MODEL at a model you already have." >&2
  exit 1
fi

mkdir -p "$outdir"
channels="$(ffprobe -v error -select_streams a:0 -show_entries stream=channels -of csv=p=0 "$rec" | head -n1)"
echo "recording: $rec ($channels channel(s)) -> $outdir"

# No --prompt: long prompts make whisper loop over silence.
transcribe() {
  local wav="$1" out="$2"
  whisper-cli -m "$model" -f "$wav" -osrt -of "$out"
}

if [[ "$channels" == "2" ]]; then
  ffmpeg -v error -y -i "$rec" -af "pan=mono|c0=c0" -ar 16000 -ac 1 "$outdir/me.wav"
  ffmpeg -v error -y -i "$rec" -af "pan=mono|c0=c1" -ar 16000 -ac 1 "$outdir/them.wav"
  transcribe "$outdir/me.wav" "$outdir/me"
  transcribe "$outdir/them.wav" "$outdir/them"
  python3 "$boulder" transcript merge "$outdir/them.srt" "$outdir/me.srt" -o "$outdir/transcript.md"
else
  ffmpeg -v error -y -i "$rec" -ar 16000 -ac 1 "$outdir/mono.wav"
  transcribe "$outdir/mono.wav" "$outdir/mono"
  python3 "$boulder" transcript merge --mono "$outdir/mono.srt" -o "$outdir/transcript.md"
fi

echo "done: $outdir/transcript.md"
echo "Copy the transcript into your vault (applications/<slug>/). Leave the audio and wav files out of it."
