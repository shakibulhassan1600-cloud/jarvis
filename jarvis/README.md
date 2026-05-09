# J.A.R.V.I.S v9.0 — Free Edition

> Neural AI Assistant · Full PC Control · Iron Man HUD · Always-On Voice
> **100% FREE — No credit card, no subscriptions, no hidden costs**

---

## 💸 Cost: $0.00/month

| Component | Technology | Cost |
|-----------|-----------|------|
| AI Brain | Groq Llama-4-Scout (free tier) | **FREE** |
| Voice Input | Groq Whisper (free tier) | **FREE** |
| Voice Output | Kokoro-ONNX (runs offline) | **FREE** |
| Wake Word | openWakeWord (runs offline) | **FREE** |
| Web Search | Tavily (1000/month free) | **FREE** |
| Phone Messaging | Telegram Bot API | **FREE** |
| Memory & Storage | SQLite (local) | **FREE** |
| GUI | Tkinter (built into Python) | **FREE** |

---

## 📁 File Structure

```
jarvis/
├── run.py            ← START HERE
├── config.py         ← settings
├── gui.py            ← Iron Man HUD
├── server.py         ← web UI server
├── web/index.html    ← browser UI
├── brain.py          ← learning brain
├── memory.py         ← persistent memory (SQLite)
├── hermes.py         ← self-improvement engine
├── features.py       ← weather, crypto, news, calc
├── pc_control.py     ← open apps, files, volume, browser
├── requirements.txt  ← all free dependencies
└── .env              ← your API keys
```

---

## 🚀 Quick Start (5 minutes)

**Step 1 — Get your free API keys**

| Key | Where | Time |
|-----|-------|------|
| GROQ_API_KEY | [console.groq.com](https://console.groq.com) | 30 seconds |
| TAVILY_API_KEY | [tavily.com](https://tavily.com) | 30 seconds |

**Step 2 — Setup**
```bash
cp .env.example .env
# Open .env and paste your keys
```

**Step 3 — Run**
```bash
python run.py          # Iron Man GUI (default)
python run.py --web    # Browser UI at http://localhost:8000
python run.py --setup  # Interactive setup wizard
```

---

## 📱 Telegram Setup (talk to JARVIS from your phone — FREE)

1. Open Telegram → search **@BotFather** → type `/newbot`
2. Give it a name (e.g. "MyJarvis") and username
3. Copy the **token** BotFather gives you → paste as `TELEGRAM_BOT_TOKEN`
4. Message your bot, then open: `https://api.telegram.org/bot<TOKEN>/getUpdates`
5. Find your `chat_id` number → paste as `TELEGRAM_CHAT_ID`

Done. Now say "Jarvis, send me a Telegram message" and it works.

---

## 🎙️ Voice Setup

Wake word: say **"Jarvis"** to activate (customizable via `JARVIS_WAKE_WORD` in `.env`)

- First run: openWakeWord model downloads automatically (~15MB)
- Kokoro TTS voice model downloads on first use (~90MB)
- After that: **everything runs offline**

---

## 🤖 Free Groq Models Used

| Model | Use | Free Limit |
|-------|-----|-----------|
| `llama-4-scout-17b` | Primary brain | 500k tokens/day |
| `llama-3.3-70b-versatile` | Fallback | 100k tokens/day |
| `whisper-large-v3` | Voice-to-text | 2000 req/day |

---

## ⚡ Features

- 🎤 Always-on wake word detection (openWakeWord — offline, accurate)
- 🔊 Neural voice output (Kokoro-ONNX — offline, human quality)
- 🌐 Live web search (Tavily)
- 💻 Full PC control — open apps, browser, files, volume, screenshots
- 🧠 Persistent memory across all sessions
- 📚 Self-learning brain — learns your habits every conversation
- 🖥️ Iron Man HUD with animated arc reactor
- 📱 Telegram bridge — chat with JARVIS from your phone
- 📅 Reminder & scheduler panel
- 🔌 Plugin store (15 plugins)
- 🌙 Auto-start on Windows boot

---

## 🛠️ Troubleshooting

**pyaudio fails on Windows:**
```bash
pip install pipwin && pipwin install pyaudio
```

**Kokoro voice files missing:**
```
# They download automatically on first run.
# If it fails, place kokoro-v1.0.onnx and voices-v1.0.bin in the jarvis/ folder
```

**No sound on Linux:**
```bash
sudo apt-get install espeak portaudio19-dev
```
