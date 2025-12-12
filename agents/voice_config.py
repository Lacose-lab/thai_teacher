"""Shared voice configuration helpers for Botnoi Voice."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

DEFAULT_API_URL = "https://api-voice.botnoi.ai/api/service/generate_lite"


@dataclass
class VoiceConfig:
    speaker: str = "1"
    speed: float = 1.0
    volume: float = 1.0
    media: str = "wav"
    api_url: str = DEFAULT_API_URL
    token: Optional[str] = None

    @classmethod
    def from_env(cls, **overrides: object) -> "VoiceConfig":
        token_override = overrides.pop("token", None)
        token = token_override if token_override is not None else os.getenv("BOTNOI_TOKEN")
        return cls(token=token, **overrides)

    def require_token(self) -> str:
        if not self.token:
            raise RuntimeError("Missing BOTNOI_TOKEN environment variable.")
        return self.token
