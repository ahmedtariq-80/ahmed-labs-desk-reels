"""Generate a free neural voiceover MP3 and exact word-level timestamps via edge-tts.

Usage:
    .venv\\Scripts\\python.exe generate_voice.py --text "Your script here..."
    .venv\\Scripts\\python.exe generate_voice.py --text-file script.txt --audio public/assets/narration.mp3 --words public/assets/narration.words.json
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

DEFAULT_AUDIO = Path("public/assets/narration.mp3")
DEFAULT_WORDS = Path("public/assets/narration.words.json")
DEFAULT_VOICE = "en-US-AndrewNeural"
DEFAULT_RATE = "-4%"


async def synthesize(
    text: str,
    voice: str,
    rate: str,
    audio_out: Path,
    words_out: Path,
) -> int:
    import edge_tts

    audio_out.parent.mkdir(parents=True, exist_ok=True)
    words_out.parent.mkdir(parents=True, exist_ok=True)

    communicate = edge_tts.Communicate(
        text,
        voice,
        rate=rate,
        boundary="WordBoundary",
    )
    words = []

    with open(audio_out, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = round(chunk["offset"] / 10_000_000, 3)
                dur_s = chunk["duration"] / 10_000_000
                end_s = round(start_s + max(0.08, dur_s), 3)
                words.append(
                    {
                        "word": chunk["text"],
                        "start": start_s,
                        "end": end_s,
                        "confidence": 1.0,
                    }
                )

    payload = {
        "text": text,
        "language": "en",
        "segments": [
            {
                "id": 0,
                "start": words[0]["start"] if words else 0.0,
                "end": words[-1]["end"] if words else 0.0,
                "text": text,
                "words": words,
            }
        ],
    }
    words_out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return len(words)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate spoken neural voiceover MP3 + exact WordBoundary timestamps."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text", help="Script text to synthesize.")
    group.add_argument("--text-file", type=Path, help="Path to a UTF-8 text file.")
    parser.add_argument("--voice", default=DEFAULT_VOICE, help=f"Edge TTS voice (default: {DEFAULT_VOICE})")
    parser.add_argument("--rate", default=DEFAULT_RATE, help=f"Speaking rate (default: {DEFAULT_RATE.replace('%', '%%')})")
    parser.add_argument("--audio", type=Path, default=DEFAULT_AUDIO, help=f"Output MP3 path (default: {DEFAULT_AUDIO})")
    parser.add_argument("--words", type=Path, default=DEFAULT_WORDS, help=f"Output words JSON path (default: {DEFAULT_WORDS})")
    args = parser.parse_args()

    if args.text_file is not None:
        if not args.text_file.exists():
            print(f"Error: Text file not found: {args.text_file}", file=sys.stderr)
            return 1
        text = args.text_file.read_text(encoding="utf-8").strip()
    else:
        text = args.text.strip()

    if not text:
        print("Error: Script text is empty.", file=sys.stderr)
        return 1

    try:
        count = asyncio.run(synthesize(text, args.voice, args.rate, args.audio, args.words))
    except ImportError:
        print("Error: 'edge-tts' is not installed. Run: pip install edge-tts", file=sys.stderr)
        return 1

    print(f"Saved {args.audio} and {count} word timestamps to {args.words}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
