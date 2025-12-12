#!/usr/bin/env python3
"""
Live Thai teacher CLI using memory + ChatGPT (optional) + Botnoi TTS.
"""

from __future__ import annotations

import argparse
import sys
from typing import Optional

from agents.audio_player import AudioPlayer
from agents.chat_agent import ChatAgent
from agents.conversation import ConversationAgent, append_transcript
from agents.memory_agent import TeacherMemory
from agents.tts_agent import TTSAgent
from agents.voice_config import VoiceConfig


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Live Thai teacher with voice playback.")
    parser.add_argument("--speaker", default="1", help="Botnoi speaker ID (e.g., 1, 2, 3).")
    parser.add_argument("--speed", type=float, default=1.0, help="Speech speed multiplier.")
    parser.add_argument("--volume", type=float, default=1.0, help="Volume multiplier.")
    parser.add_argument("--media", choices=["wav", "mp3"], default="wav", help="Requested media type.")
    parser.add_argument("--api-url", default=VoiceConfig().api_url, help="Botnoi Voice endpoint.")
    parser.add_argument("--transcript-file", default=None, help="Path to append chat transcript.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = VoiceConfig.from_env(
        speaker=args.speaker,
        speed=args.speed,
        volume=args.volume,
        media=args.media,
        api_url=args.api_url,
    )

    chat_agent = ChatAgent.from_env()
    memory = TeacherMemory()
    conversation = ConversationAgent(chat_agent=chat_agent, memory=memory)
    tts = TTSAgent(config)
    player = AudioPlayer()

    intro = (
        "สวัสดี! I'm your Thai teacher. Tell me what you want to practice "
        "(greetings, restaurant, travel). Type 'exit' to quit. "
        + ("Dynamic replies enabled (ChatGPT)." if chat_agent else "Using built-in phrases; set OPENAI_API_KEY for LLM replies.")
    )
    print(intro)
    append_transcript(args.transcript_file, "Teacher", intro)

    while True:
        try:
            user_text = input("\nYou: ").strip()
        except EOFError:
            break
        if not user_text:
            continue
        if user_text.lower() in {"exit", "quit"}:
            goodbye = "ขอบคุณครับ แล้วเจอกันนะ (khop-khun khráp, see you!)"
            print(f"Teacher: {goodbye}")
            append_transcript(args.transcript_file, "Teacher", goodbye)
            break

        append_transcript(args.transcript_file, "You", user_text)

        reply = conversation.reply(user_text)
        teacher_text = reply.chat_text
        print(f"Teacher: {teacher_text}")
        append_transcript(args.transcript_file, "Teacher", teacher_text)

        if config.media != "wav":
            print("[info] Local playback expects wav. Set --media wav if you hear nothing.")
            continue

        try:
            audio_bytes = tts.synthesize(reply.thai)
            player.play_now(audio_bytes)
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] Could not get/play audio: {exc}", file=sys.stderr)

    player.stop()


if __name__ == "__main__":
    main()
