"""Conversation agent orchestrating memory + LLM + fallback lessons."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from typing import Dict, List, Optional

from .chat_agent import ChatAgent
from .memory_agent import TeacherMemory

# Core lesson snippets with Thai, romanization, and English gloss.
LESSONS: Dict[str, List[Dict[str, str]]] = {
    "greetings": [
        {"en": "Hello", "th": "สวัสดีครับ", "roman": "sa-wat-dee khráp"},
        {"en": "How are you?", "th": "สบายดีไหม", "roman": "sa-bai-dee mai"},
        {"en": "Thank you", "th": "ขอบคุณครับ", "roman": "khop-khun khráp"},
        {"en": "See you later", "th": "แล้วเจอกันนะ", "roman": "laeo jer gan na"},
    ],
    "restaurant": [
        {"en": "I would like this, please", "th": "ขออันนี้ครับ", "roman": "khor an-nee khráp"},
        {"en": "Not spicy", "th": "ไม่เผ็ดนะครับ", "roman": "mai phet na khráp"},
        {"en": "Check, please", "th": "คิดเงินด้วยครับ", "roman": "khit ngoen duay khráp"},
    ],
    "travel": [
        {"en": "Where is the bathroom?", "th": "ห้องน้ำอยู่ที่ไหน", "roman": "hong nam yoo tee nai"},
        {"en": "How much is it?", "th": "ราคาเท่าไหร่", "roman": "rakha thao-rai"},
        {"en": "Please help me", "th": "ช่วยด้วยครับ", "roman": "chuay duay khráp"},
    ],
}


@dataclass
class PhraseReply:
    thai: str
    roman: str
    english: str
    coach: Optional[str] = None

    @property
    def chat_text(self) -> str:
        coach_bit = f" Tip: {self.coach}" if self.coach else " Try repeating it."
        return f"{self.thai} ({self.roman}) — {self.english}.{coach_bit}"


class ConversationAgent:
    """Map user intent to Thai practice lines using memory + LLM fallback."""

    def __init__(
        self,
        lessons: Optional[Dict[str, List[Dict[str, str]]]] = None,
        chat_agent: Optional[ChatAgent] = None,
        memory: Optional[TeacherMemory] = None,
    ) -> None:
        self.lessons = lessons or LESSONS
        self.chat_agent = chat_agent
        self.memory = memory or TeacherMemory()

    def _choose_lesson(self, user_text: str) -> str:
        lowered = user_text.lower()
        if any(word in lowered for word in ["hello", "hi", "greet"]):
            return "greetings"
        if any(word in lowered for word in ["food", "eat", "restaurant", "spicy", "menu"]):
            return "restaurant"
        if any(word in lowered for word in ["travel", "hotel", "bathroom", "where", "airport", "taxi"]):
            return "travel"
        return random.choice(list(self.lessons.keys()))

    def _fallback_reply(self, user_text: str) -> PhraseReply:
        lesson_key = self._choose_lesson(user_text)
        phrase = random.choice(self.lessons[lesson_key])
        return PhraseReply(thai=phrase["th"], roman=phrase["roman"], english=phrase["en"])

    def _build_messages(self, user_text: str) -> List[Dict[str, str]]:
        system_prompt = (
            "You are a friendly Thai language coach. Always respond ONLY in JSON with keys: "
            '"thai" (Thai script), "roman" (romanization), "english" (short English gloss), '
            '"coach" (1 short practice tip). Keep it brief and suitable for speaking aloud.'
        )
        messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
        messages.extend(self.memory.as_messages())
        messages.append({"role": "user", "content": user_text})
        return messages

    def reply(self, user_text: str) -> PhraseReply:
        self.memory.add_turn("user", user_text)

        if self.chat_agent:
            messages = self._build_messages(user_text)
            chat_reply = self.chat_agent.generate_reply(messages)
            parsed = self._parse_chat_reply(chat_reply)
            if parsed:
                self.memory.add_turn("assistant", parsed.chat_text)
                return parsed

        fallback = self._fallback_reply(user_text)
        self.memory.add_turn("assistant", fallback.chat_text)
        return fallback

    def _parse_chat_reply(self, chat_reply: Optional[str]) -> Optional[PhraseReply]:
        if not chat_reply:
            return None
        try:
            data = json.loads(chat_reply)
            thai = str(data.get("thai") or "").strip()
            roman = str(data.get("roman") or "").strip()
            english = str(data.get("english") or "").strip()
            coach = str(data.get("coach") or "").strip()
            if thai and roman and english:
                return PhraseReply(thai=thai, roman=roman, english=english, coach=coach or None)
        except Exception:
            return None
        return None


def append_transcript(path: Optional[str], speaker: str, text: str) -> None:
    if not path:
        return
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"{speaker}: {text}\n")
