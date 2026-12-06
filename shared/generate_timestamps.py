"""Local Whisper word-level timestamp generator for AHMED LABS Desk Reel.

Supports `whisper-timestamped` (preferred when available) and falls back
automatically to `faster-whisper` (`word_timestamps=True`), writing
`public/assets/narration.words.json` for `src/utils/useTimestamps.ts`.

Usage:
    python generate_timestamps.py
    python generate_timestamps.py --audio public/assets/narration.mp3 --model base --language en
"""

import argparse
import json
import sys
from pathlib import Path

DEFAULT_AUDIO = Path("public/assets/narration.mp3")
DEFAULT_OUTPUT = Path("public/assets/narration.words.json")


def normalize_output(result: dict) -> dict:
    """Normalize Whisper output into a clean segment + word schema."""
    segments = []
    for idx, seg in enumerate(result.get("segments", [])):
        words = []
        for w in seg.get("words", []):
            token = (w.get("text") or w.get("word") or "").strip()
            if not token:
                continue
            words.append(
                {
                    "word": token,
                    "start": round(float(w["start"]), 3),
                    "end": round(float(w["end"]), 3),
                    "confidence": round(float(w.get("confidence", w.get("probability", 1.0))), 3),
                }
            )
        segments.append(
            {
                "id": seg.get("id", idx),
                "start": round(float(seg.get("start", 0.0)), 3),
                "end": round(float(seg.get("end", 0.0)), 3),
                "text": (seg.get("text") or "").strip(),
                "words": words,
            }
        )

    return {
        "text": (result.get("text") or "").strip(),
        "language": result.get("language", "en"),
        "segments": segments,
    }


def transcribe_with_whisper_timestamped(audio_path: Path, model_name: str, language: str, device: str) -> dict:
    import whisper_timestamped as whisper

    print(f"Loading whisper-timestamped model '{model_name}' on {device}...")
    audio = whisper.load_audio(str(audio_path))
    model = whisper.load_model(model_name, device=device)
    print(f"Transcribing {audio_path} with whisper-timestamped...")
    raw_result = whisper.transcribe(model, audio, language=language)
    return normalize_output(raw_result)


def load_audio_16k_mono(audio_path: Path):
    """Decode any audio file to a 16kHz mono float32 numpy array using ffmpeg."""
    import subprocess
    import numpy as np

    cmd = [
        "ffmpeg",
        "-nostdin",
        "-threads",
        "0",
        "-i",
        str(audio_path),
        "-f",
        "s16le",
        "-ac",
        "1",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "-",
    ]
    proc = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return np.frombuffer(proc.stdout, np.int16).astype(np.float32) / 32768.0


def transcribe_with_faster_whisper(audio_path: Path, model_name: str, language: str, device: str) -> dict:
    from faster_whisper import WhisperModel

    compute_type = "int8" if device == "cpu" else "float16"
    print(f"Loading faster-whisper model '{model_name}' on {device} ({compute_type})...")
    model = WhisperModel(model_name, device=device, compute_type=compute_type)
    print(f"Transcribing {audio_path} with faster-whisper word timestamps...")
    audio_array = load_audio_16k_mono(audio_path)
    segments_iter, info = model.transcribe(
        audio_array,
        language=language,
        word_timestamps=True,
    )

    segments = []
    full_text_parts = []
    for idx, seg in enumerate(segments_iter):
        seg_text = (seg.text or "").strip()
        if seg_text:
            full_text_parts.append(seg_text)
        words = []
        for w in seg.words or []:
            token = (w.word or "").strip()
            if not token:
                continue
            words.append(
                {
                    "word": token,
                    "start": round(float(w.start), 3),
                    "end": round(float(w.end), 3),
                    "confidence": round(float(getattr(w, "probability", 1.0)), 3),
                }
            )
        segments.append(
            {
                "id": idx,
                "start": round(float(seg.start), 3),
                "end": round(float(seg.end), 3),
                "text": seg_text,
                "words": words,
            }
        )

    return {
        "text": " ".join(full_text_parts).strip(),
        "language": getattr(info, "language", language),
        "segments": segments,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate word-level Whisper timestamps for AHMED LABS Remotion reels."
    )
    parser.add_argument(
        "--audio",
        type=Path,
        default=DEFAULT_AUDIO,
        help=f"Path to input audio file (default: {DEFAULT_AUDIO})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Path to output JSON file (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--model",
        default="base",
        help="Whisper model size: tiny, base, small, medium, large (default: base)",
    )
    parser.add_argument(
        "--language",
        default="en",
        help="Spoken language code (default: en)",
    )
    parser.add_argument(
        "--device",
        default="cpu",
        help="Inference device: cpu or cuda (default: cpu)",
    )
    args = parser.parse_args()

    if not args.audio.exists():
        print(f"Error: Audio file not found: {args.audio}", file=sys.stderr)
        return 1

    normalized = None
    wt_error = None
    try:
        normalized = transcribe_with_whisper_timestamped(
            args.audio, args.model, args.language, args.device
        )
    except Exception as exc:
        wt_error = exc
        print(f"whisper-timestamped unavailable ({exc}); falling back to faster-whisper...")

    if normalized is None:
        try:
            normalized = transcribe_with_faster_whisper(
                args.audio, args.model, args.language, args.device
            )
        except Exception as fw_exc:
            print(
                "Error: Neither whisper-timestamped nor faster-whisper could run.\n"
                f"  whisper-timestamped error: {wt_error}\n"
                f"  faster-whisper error:      {fw_exc}\n"
                "Install locally with:\n"
                "  pip install faster-whisper  (or whisper-timestamped openai-whisper)",
                file=sys.stderr,
            )
            return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(normalized, indent=2), encoding="utf-8")

    word_count = sum(len(s["words"]) for s in normalized["segments"])
    print(f"Saved {word_count} word timestamps to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
