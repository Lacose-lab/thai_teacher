"""Teacher memory agent to track conversation turns for prompting the LLM."""

from __future__ import annotations

from typing import List, Tuple


class TeacherMemory:
    def __init__(self, max_turns: int = 12) -> None:
        self.max_turns = max_turns
        self.history: List[Tuple[str, str]] = []

    def add_turn(self, role: str, content: str) -> None:
        """Append a turn and trim to the last N turns."""
        self.history.append((role, content))
        if len(self.history) > self.max_turns:
            self.history = self.history[-self.max_turns :]

    def as_messages(self) -> List[dict]:
        """Return history as OpenAI-style messages."""
        messages: List[dict] = []
        for role, content in self.history:
            msg_role = "assistant" if role == "assistant" else "user"
            messages.append({"role": msg_role, "content": content})
        return messages

    def clear(self) -> None:
        self.history.clear()
