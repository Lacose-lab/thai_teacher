#!/usr/bin/env python3
"""
Simple Thai teacher that uses the Botnoi Voice API to read phrases aloud.
"""

import argparse
import base64
import os
import sys
from pathlib import Path

import requests

from agents.conversation import LESSONS

BOTNOI_VOICE_URL = "https://api-voice.botnoi.ai/api/service/generate_lite"


def slugify(text: str) -> str:
    cleaned = []
    for char in text:
        if char.isalnum():
            cleaned.append(char.lower())
        elif char.isspace():
            cleaned.append("-")
    slug = "".join(cleaned).strip("-") or "thai_phrase"
    return slug[:50]


def fetch_voice_clip(
    thai_text: str,
    output_dir: Path,
    *,
    speaker: str,
    speed: float,
    volume: float,
    media: str,
    api_url: str,
) -> Path:
    token = os.getenv("BOTNOI_TOKEN")
    if not token:
        raise RuntimeError("Missing BOTNOI_TOKEN environment variable.")

    payload = {
        "text": thai_text,
        "speaker": speaker,
        "speed": speed,
        "volume": volume,
        "type_media": media,
        "save": False,
    }

    headers = {"Botnoi-Token": token}
    response = requests.post(api_url, json=payload, headers=headers, timeout=20)
    response.raise_for_status()
    data = response.json()

    audio_b64 = data.get("audio") or data.get("result") or data.get("data", {}).get("audio")
    if not audio_b64:
        raise RuntimeError(f"Unexpected API response keys: {list(data.keys())}")

    audio_bytes = base64.b64decode(audio_b64)
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{slugify(thai_text)}.{media}"
    path = output_dir / filename
    path.write_bytes(audio_bytes)
    return path


def teach_lesson(
    lesson_key: str,
    *,
    auto_audio: bool,
    output_dir: Path,
    speaker: str,
    speed: float,
    volume: float,
    media: str,
    api_url: str,
) -> None:
    phrases = LESSONS[lesson_key]
    print(f"\nLesson: {lesson_key}")
    for idx, phrase in enumerate(phrases, start=1):
        print(f"\n[{idx}] {phrase['en']}")
        print(f"    Thai : {phrase['th']}")
        print(f"    Roman: {phrase['roman']}")

        should_fetch = auto_audio
        if not auto_audio:
            user_choice = input("Generate audio? (y/N) ").strip().lower()
            should_fetch = user_choice == "y"

        if should_fetch:
            try:
                clip_path = fetch_voice_clip(
                    phrase["th"],
                    output_dir,
                    speaker=speaker,
                    speed=speed,
                    volume=volume,
                    media=media,
                    api_url=api_url,
                )
                print(f"    Saved: {clip_path}")
            except Exception as exc:  # noqa: BLE001
                print(f"    Audio failed: {exc}", file=sys.stderr)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="CLI Thai teacher that generates speech via Botnoi Voice."
    )
    parser.add_argument("--lesson", choices=LESSONS.keys(), default="greetings")
    parser.add_argument("--list-lessons", action="store_true", help="List lesson keys and exit.")
    parser.add_argument("--auto-audio", action="store_true", help="Generate audio without prompting.")
    parser.add_argument("--output-dir", default="audio_clips", help="Directory to store audio files.")
    parser.add_argument("--speaker", default="1", help="Botnoi speaker ID (e.g., 1, 2, 3).")
    parser.add_argument("--speed", type=float, default=1.0, help="Speech speed multiplier.")
    parser.add_argument("--volume", type=float, default=1.0, help="Volume multiplier.")
    parser.add_argument("--media", choices=["wav", "mp3"], default="wav", help="Audio file format.")
    parser.add_argument("--api-url", default=BOTNOI_VOICE_URL, help="Override Botnoi endpoint.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.list_lessons:
        print("Available lessons:")
        for key in LESSONS:
            print(f"- {key}")
        return

    teach_lesson(
        args.lesson,
        auto_audio=args.auto_audio,
        output_dir=Path(args.output_dir),
        speaker=args.speaker,
        speed=args.speed,
        volume=args.volume,
        media=args.media,
        api_url=args.api_url,
    )


if __name__ == "__main__":
    main()
