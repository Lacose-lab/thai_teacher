# Thai Teacher (Botnoi Voice + Optional ChatGPT)

Live Thai language teacher with Botnoi Voice TTS, memory, and optional ChatGPT for dynamic replies.

## Setup
- Python 3.9+
- Install deps: `pip install -r requirements.txt`
- Set Botnoi token: PowerShell `$env:BOTNOI_TOKEN="your_botnoi_voice_token"`
- (Optional) Dynamic replies: set `OPENAI_API_KEY`
- (Optional) Mic: `pip install speechrecognition pyaudio` (Windows helper: `pip install pipwin && pipwin install pyaudio`)

## Tools
- `live_teacher.py` — CLI live loop with memory and voice playback.
- `live_teacher_ui.py` — Tkinter chat with mic toggle, status, and transcript option.
- `thai_teacher.py` — Basic lesson generator with optional audio export.

## Usage
- GUI: `python live_teacher_ui.py`
- CLI: `python live_teacher.py --media wav --transcript-file chat.txt`
- Lessons: `python thai_teacher.py --lesson greetings --auto-audio`

Notes: Playback expects `wav`; `mp3` will fetch audio but not play locally. ChatGPT is used if `OPENAI_API_KEY` is set; otherwise the app falls back to curated phrases.
