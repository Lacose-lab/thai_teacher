"""Botnoi Voice text-to-speech client with light retries."""

from __future__ import annotations

import base64
import time
from typing import Optional

import requests

from .voice_config import VoiceConfig


class TTSAgent:
    def __init__(
        self,
        config: VoiceConfig,
        *,
        session: Optional[requests.Session] = None,
        timeout: int = 20,
        max_retries: int = 2,
    ) -> None:
        self.config = config
        self.session = session or requests.Session()
        self.timeout = timeout
        self.max_retries = max_retries

    def synthesize(self, text: str) -> bytes:
        token = self.config.require_token()
        payload = {
            "text": text,
            "speaker": self.config.speaker,
            "speed": self.config.speed,
            "volume": self.config.volume,
            "type_media": self.config.media,
            "save": False,
        }
        headers = {"Botnoi-Token": token}

        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self.session.post(
                    self.config.api_url,
                    json=payload,
                    headers=headers,
                    timeout=self.timeout,
                )
                response.raise_for_status()
                data = response.json()
                audio_b64 = data.get("audio") or data.get("result") or data.get("data", {}).get("audio")
                if not audio_b64:
                    raise RuntimeError(f"Unexpected API response keys: {list(data.keys())}")
                return base64.b64decode(audio_b64)
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                if attempt >= self.max_retries:
                    break
                time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"TTS failed after retries: {last_error}")
