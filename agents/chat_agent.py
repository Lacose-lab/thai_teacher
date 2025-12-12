"""Optional ChatGPT-powered responder for dynamic Thai teacher replies."""

from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

import requests


class ChatAgent:
    def __init__(
        self,
        api_key: str,
        *,
        model: str = "gpt-3.5-turbo",
        timeout: int = 20,
        max_tokens: int = 220,
        temperature: float = 0.6,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.session = requests.Session()

    @classmethod
    def from_env(cls) -> Optional["ChatAgent"]:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return None
        return cls(api_key=api_key)

    def generate_reply(self, messages: List[Dict[str, str]]) -> Optional[str]:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        try:
            response = self.session.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            content = content.strip()
            if content.startswith("```"):
                content = content.strip("`")
                lines = content.splitlines()
                if lines and lines[0].lower().startswith("json"):
                    lines = lines[1:]
                content = "\n".join(lines)
            json.loads(content)
            return content
        except Exception:
            return None
