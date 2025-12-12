"""Speech-to-text helper built on SpeechRecognition (optional)."""

from __future__ import annotations

import threading
from typing import Callable, Optional

try:
    import speech_recognition as sr
except Exception:  # noqa: BLE001
    sr = None


class STTAgent:
    def __init__(self, language: str = "th-TH", ambient_duration: float = 0.4) -> None:
        self.language = language
        self.ambient_duration = ambient_duration
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    @property
    def available(self) -> bool:
        return sr is not None

    def listen_once(self, *, timeout: int = 6, phrase_time_limit: int = 6) -> Optional[str]:
        if not sr:
            return None
        recognizer = sr.Recognizer()
        try:
            mic = sr.Microphone()
        except Exception:  # noqa: BLE001
            return None

        try:
            with mic as source:
                recognizer.adjust_for_ambient_noise(source, duration=self.ambient_duration)
                audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            return recognizer.recognize_google(audio, language=self.language)
        except Exception:
            return None

    def start_background(
        self,
        on_transcript: Callable[[str], None],
        *,
        on_status: Optional[Callable[[str], None]] = None,
        timeout: int = 6,
        phrase_time_limit: int = 6,
    ) -> None:
        if not sr:
            raise RuntimeError("SpeechRecognition not installed.")
        if self._thread and self._thread.is_alive():
            return

        self._stop.clear()
        self._thread = threading.Thread(
            target=self._loop,
            args=(on_transcript, on_status, timeout, phrase_time_limit),
            daemon=True,
        )
        self._thread.start()

    def _loop(
        self,
        on_transcript: Callable[[str], None],
        on_status: Optional[Callable[[str], None]],
        timeout: int,
        phrase_time_limit: int,
    ) -> None:
        recognizer = sr.Recognizer() if sr else None
        try:
            mic = sr.Microphone() if sr else None
        except Exception as exc:  # noqa: BLE001
            if on_status:
                on_status(f"Mic unavailable: {exc}")
            return

        while not self._stop.is_set():
            try:
                if on_status:
                    on_status("listening")
                with mic as source:  # type: ignore[arg-type]
                    recognizer.adjust_for_ambient_noise(source, duration=self.ambient_duration)  # type: ignore[union-attr]
                    audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)  # type: ignore[union-attr]
                transcript = recognizer.recognize_google(audio, language=self.language)  # type: ignore[union-attr]
                on_transcript(transcript)
            except Exception as exc:  # noqa: BLE001
                if on_status:
                    on_status(f"stt_error:{exc}")
                continue

        if on_status:
            on_status("stopped")

    def stop(self) -> None:
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2)
