#!/usr/bin/env python3
"""
Tkinter UI for a live Thai teacher with mic toggle, memory, and optional ChatGPT.
"""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext

from agents.audio_player import AudioPlayer
from agents.chat_agent import ChatAgent
from agents.conversation import ConversationAgent, append_transcript
from agents.memory_agent import TeacherMemory
from agents.stt_agent import STTAgent
from agents.tts_agent import TTSAgent
from agents.voice_config import VoiceConfig


class LiveTeacherUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Thai Teacher (Botnoi Voice)")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.config = VoiceConfig.from_env()
        self.chat_agent = ChatAgent.from_env()
        self.memory = TeacherMemory()
        self.conversation = ConversationAgent(chat_agent=self.chat_agent, memory=self.memory)
        self.tts = TTSAgent(self.config)
        self.audio_player = AudioPlayer(state_callback=self._on_audio_state)
        self.stt = STTAgent()
        self.mic_active = False

        self.save_transcript = tk.BooleanVar(value=False)
        self.transcript_path = "chat_transcript.txt"

        self._build_layout()

        mode_note = "Dynamic replies (ChatGPT) enabled." if self.chat_agent else "Using built-in phrases; set OPENAI_API_KEY for LLM replies."
        self.append_chat(
            "System",
            "Welcome! Type a message or unmute the mic to speak. "
            "Try topics like greetings, restaurant, or travel. " + mode_note,
        )
        self.set_status("Ready")

    def _build_layout(self) -> None:
        self.chat = scrolledtext.ScrolledText(self.root, wrap=tk.WORD, width=72, height=18, state=tk.DISABLED)
        self.chat.grid(row=0, column=0, columnspan=3, padx=10, pady=(10, 5), sticky="nsew")

        self.entry = tk.Entry(self.root, width=60)
        self.entry.grid(row=1, column=0, padx=(10, 5), pady=5, sticky="ew")
        self.entry.bind("<Return>", lambda _: self.send_text())

        self.send_btn = tk.Button(self.root, text="Send", command=self.send_text)
        self.send_btn.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        self.mic_btn = tk.Button(self.root, text="Mic: Off", command=self.toggle_mic)
        self.mic_btn.grid(row=1, column=2, padx=(5, 10), pady=5, sticky="ew")

        self.status = tk.Label(self.root, text="Status", anchor="w")
        self.status.grid(row=2, column=0, columnspan=2, padx=10, pady=(0, 10), sticky="ew")

        self.transcript_chk = tk.Checkbutton(
            self.root,
            text=f"Save transcript to {self.transcript_path}",
            variable=self.save_transcript,
        )
        self.transcript_chk.grid(row=2, column=2, padx=(5, 10), pady=(0, 10), sticky="e")

        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

    def append_chat(self, speaker: str, text: str) -> None:
        self.chat.configure(state=tk.NORMAL)
        self.chat.insert(tk.END, f"{speaker}: {text}\n")
        self.chat.see(tk.END)
        self.chat.configure(state=tk.DISABLED)

    def set_status(self, text: str) -> None:
        self.status.configure(text=text)

    def _log(self, speaker: str, text: str) -> None:
        if self.save_transcript.get():
            append_transcript(self.transcript_path, speaker, text)

    def send_text(self) -> None:
        user_text = self.entry.get().strip()
        if not user_text:
            return
        self.entry.delete(0, tk.END)
        self._handle_user_text(user_text, source="You")

    def _handle_user_text(self, user_text: str, source: str = "You") -> None:
        self.append_chat(source, user_text)
        self._log(source, user_text)
        reply = self.conversation.reply(user_text)
        teacher_text = reply.chat_text
        self.append_chat("Teacher", teacher_text)
        self._log("Teacher", teacher_text)
        self.set_status("Fetching voice...")

        threading.Thread(target=self._speak_async, args=(reply.thai,), daemon=True).start()

    def _speak_async(self, thai_text: str) -> None:
        try:
            if self.config.media != "wav":
                self._queue_status("Local playback expects wav. Switch media to wav.")
                return
            audio = self.tts.synthesize(thai_text)
            self.audio_player.enqueue(audio)
        except Exception as exc:  # noqa: BLE001
            self._queue_status(f"Audio failed: {exc}")
            self._queue_chat("Warning", f"Audio failed: {exc}")
        finally:
            self.root.after(0, lambda: self.set_status("Ready"))

    def toggle_mic(self) -> None:
        if not self.stt.available:
            messagebox.showinfo(
                "Mic unavailable",
                "SpeechRecognition/PyAudio not installed. Install them to enable mic mode.",
            )
            return

        if self.mic_active:
            self.stt.stop()
            self.mic_active = False
            self.mic_btn.configure(text="Mic: Off")
            self.set_status("Mic stopped")
            return

        self.mic_active = True
        self.mic_btn.configure(text="Mic: On")
        self.set_status("Mic listening...")
        try:
            self.stt.start_background(
                self._on_mic_transcript,
                on_status=self._on_mic_status,
            )
        except Exception as exc:  # noqa: BLE001
            self.mic_active = False
            self.mic_btn.configure(text="Mic: Off")
            messagebox.showerror("Mic error", f"Could not start microphone: {exc}")

    def _on_mic_transcript(self, transcript: str) -> None:
        self.root.after(0, self._handle_user_text, transcript, "Mic")

    def _on_mic_status(self, status: str) -> None:
        if status == "listening":
            self.root.after(0, lambda: self.set_status("Mic listening..."))
        elif status.startswith("stt_error:"):
            self.root.after(0, lambda: self.append_chat("Warning", status.replace("stt_error:", "")))
        elif status == "stopped":
            self.root.after(0, lambda: self.set_status("Mic stopped"))

    def _on_audio_state(self, state: str) -> None:
        if state == "playing":
            self.root.after(0, lambda: self.set_status("Playing voice..."))
        elif state == "queued":
            self.root.after(0, lambda: self.set_status("Voice queued"))
        elif state == "error":
            self.root.after(0, lambda: self.set_status("Playback error"))
        else:
            self.root.after(0, lambda: self.set_status("Ready"))

    def _queue_status(self, text: str) -> None:
        self.root.after(0, lambda: self.set_status(text))

    def _queue_chat(self, speaker: str, text: str) -> None:
        self.root.after(0, lambda: self.append_chat(speaker, text))

    def on_close(self) -> None:
        if self.mic_active:
            self.stt.stop()
        self.audio_player.stop()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    LiveTeacherUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
