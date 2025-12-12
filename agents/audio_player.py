"""Background WAV playback queue to keep UI responsive."""

from __future__ import annotations

import io
import platform
import queue
import sys
import threading
import wave
from typing import Callable, Optional


def _play_wav_bytes(audio_bytes: bytes) -> None:
    """Play WAV bytes using winsound on Windows, simpleaudio elsewhere if available."""
    try:
        if platform.system() == "Windows":
            import winsound

            winsound.PlaySound(audio_bytes, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
            return
    except Exception:
        pass

    try:
        import simpleaudio as sa

        with wave.open(io.BytesIO(audio_bytes), "rb") as wav_file:
            wave_obj = sa.WaveObject.from_wave_read(wav_file)
        play_obj = wave_obj.play()
        play_obj.wait_done()
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] Could not play audio locally: {exc}", file=sys.stderr)


class AudioPlayer:
    def __init__(self, state_callback: Optional[Callable[[str], None]] = None) -> None:
        self._queue: "queue.Queue[Optional[bytes]]" = queue.Queue()
        self._stop = threading.Event()
        self._state_callback = state_callback
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _notify(self, state: str) -> None:
        if self._state_callback:
            try:
                self._state_callback(state)
            except Exception:
                pass

    def enqueue(self, audio_bytes: bytes) -> None:
        if not audio_bytes:
            return
        self._queue.put(audio_bytes)
        self._notify("queued")

    def play_now(self, audio_bytes: bytes) -> None:
        if not audio_bytes:
            return
        self._notify("playing")
        _play_wav_bytes(audio_bytes)
        self._notify("idle")

    def _loop(self) -> None:
        while not self._stop.is_set():
            audio = self._queue.get()
            if audio is None:
                break
            self._notify("playing")
            try:
                _play_wav_bytes(audio)
            except Exception as exc:  # noqa: BLE001
                print(f"[warn] Playback failed: {exc}", file=sys.stderr)
                self._notify("error")
            else:
                self._notify("idle")

    def stop(self) -> None:
        self._stop.set()
        self._queue.put(None)
        if self._thread.is_alive():
            self._thread.join(timeout=2)
