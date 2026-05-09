"""
JARVIS v6.0 — Central Configuration
====================================
All settings, model choices, feature flags, and personalities live here.
Edit this file to customize JARVIS without touching any other code.
"""

import os, sys
from pathlib import Path
from dotenv import load_dotenv

# ── Load .env ─────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
ENV_FILE = BASE_DIR / ".env"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)
else:
    # Try loading from parent or current working directory
    load_dotenv()

# ── IDENTITY ──────────────────────────────────────────────────────────────────
AGENT_NAME        = os.getenv("AGENT_NAME", "JARVIS")
AGENT_VERSION     = "6.0"
AGENT_PERSONALITY = os.getenv("AGENT_PERSONALITY", "professional")
# Options: "professional", "friendly", "witty", "formal", "casual"

USER_NAME         = os.getenv("USER_NAME", "Sir")
USER_CITY         = os.getenv("DEFAULT_CITY", "Dhaka")
TIMEZONE          = os.getenv("TIMEZONE", "Asia/Dhaka")

# ── API KEYS ──────────────────────────────────────────────────────────────────
GROQ_API_KEY      = os.getenv("GROQ_API_KEY", "")
TAVILY_API_KEY    = os.getenv("TAVILY_API_KEY", "")
OPENAI_API_KEY    = os.getenv("OPENAI_API_KEY", "")
OPENROUTER_API_KEY= os.getenv("OPENROUTER_API_KEY", "")
NEWS_API_KEY      = os.getenv("NEWS_API_KEY", "")

# ── EMAIL ─────────────────────────────────────────────────────────────────────
GMAIL_ADDRESS     = os.getenv("GMAIL_ADDRESS", "")
GMAIL_PASSWORD    = os.getenv("GMAIL_PASSWORD", "")

# ── MESSAGING PLATFORMS ───────────────────────────────────────────────────────
TELEGRAM_BOT_TOKEN  = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID    = os.getenv("TELEGRAM_CHAT_ID", "")
DISCORD_BOT_TOKEN   = os.getenv("DISCORD_BOT_TOKEN", "")
DISCORD_CHANNEL_ID  = os.getenv("DISCORD_CHANNEL_ID", "")
WHATSAPP_DEFAULT_PHONE = os.getenv("WHATSAPP_DEFAULT_PHONE", "")

# ── MODEL SETTINGS ─────────────────────────────────────────────────────────────
# Change these in your .env file anytime — no code editing needed!
#
# FREE GROQ MODELS (just copy any model name to your .env):
#   Fast + High Volume → meta-llama/llama-4-scout-17b-16e-instruct (500k tokens/day)
#   Fast + High Volume → llama-3.1-8b-instant                      (500k tokens/day)
#   Smart + Quality    → llama-3.3-70b-versatile                   (100k tokens/day)
#   Smart + Quality    → meta-llama/llama-4-maverick-17b-128e-instruct (100k/day)
#   More tokens/day    → qwen/qwen3-32b                            (500k tokens/day)
#   Reasoning          → openai/gpt-oss-120b                       (200k tokens/day)
#
PRIMARY_MODEL  = os.getenv("JARVIS_PRIMARY_MODEL",
                 os.getenv("PRIMARY_MODEL",
                 "meta-llama/llama-4-scout-17b-16e-instruct"))

FALLBACK_MODEL = os.getenv("JARVIS_FALLBACK_MODEL",
                 os.getenv("FALLBACK_MODEL",
                 "llama-3.3-70b-versatile"))

TOOL_MODEL     = os.getenv("JARVIS_TOOL_MODEL",
                 os.getenv("PRIMARY_MODEL",
                 "meta-llama/llama-4-scout-17b-16e-instruct"))

WHISPER_MODEL  = os.getenv("JARVIS_WHISPER_MODEL",
                 "whisper-large-v3-turbo")

# Model provider: "groq" (free) | "openai" | "openrouter"
MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "groq")

# Model endpoint (for OpenRouter or custom endpoints)
MODEL_BASE_URL = os.getenv("MODEL_BASE_URL", "")

# Max tokens for responses
MAX_TOKENS     = int(os.getenv("MAX_TOKENS", "2048"))

# Temperature (0.0 = deterministic, 1.0 = creative)
TEMPERATURE    = float(os.getenv("TEMPERATURE", "0.7"))

# ── VOICE SETTINGS ────────────────────────────────────────────────────────────
VOICE_ENABLED     = os.getenv("VOICE_ENABLED", "true").lower() == "true"
WAKE_WORDS        = os.getenv("WAKE_WORDS", "jarvis,hey jarvis,ok jarvis,hi jarvis").split(",")
SAMPLE_RATE       = int(os.getenv("SAMPLE_RATE", "16000"))
SILENCE_THRESHOLD = int(os.getenv("SILENCE_THRESHOLD", "500"))
SILENCE_DURATION  = float(os.getenv("SILENCE_DURATION", "1.5"))

# TTS voice (for pyttsx3 fallback)
TTS_VOICE_GENDER  = os.getenv("TTS_VOICE_GENDER", "male")  # "male" or "female"
TTS_RATE          = int(os.getenv("TTS_RATE", "185"))       # words per minute

# ── MEMORY SETTINGS ───────────────────────────────────────────────────────────
MEMORY_DB_PATH    = os.getenv("MEMORY_DB_PATH", str(BASE_DIR / "jarvis_memory.db"))
MAX_HISTORY       = int(os.getenv("MAX_HISTORY", "20"))     # messages in context
MAX_FACTS         = int(os.getenv("MAX_FACTS", "50"))       # facts in context
REFLECTION_EVERY  = int(os.getenv("REFLECTION_EVERY", "5")) # brain reflects every N messages
MEMORY_BACKUP     = os.getenv("MEMORY_BACKUP", "true").lower() == "true"

# ── HERMES-STYLE SELF-IMPROVEMENT ─────────────────────────────────────────────
SKILL_AUTO_CREATE       = os.getenv("SKILL_AUTO_CREATE", "true").lower() == "true"
SKILL_AUTO_IMPROVE      = os.getenv("SKILL_AUTO_IMPROVE", "true").lower() == "true"
SKILL_SAVE_THRESHOLD    = int(os.getenv("SKILL_SAVE_THRESHOLD", "3"))
# Save a skill after it's been used N times

TRAJECTORY_SAVE         = os.getenv("TRAJECTORY_SAVE", "true").lower() == "true"
TRAJECTORY_DIR          = os.getenv("TRAJECTORY_DIR", str(BASE_DIR / "trajectories"))
# Save conversation trajectories for RL/training (Hermes-style)

USER_MODEL_ENABLED      = os.getenv("USER_MODEL_ENABLED", "true").lower() == "true"
# Build a deep model of who the user is (Honcho-style)

# ── FEATURE FLAGS ─────────────────────────────────────────────────────────────
FEATURE_WEB_SEARCH      = True
FEATURE_EMAIL           = bool(GMAIL_ADDRESS)
FEATURE_WHATSAPP        = True
FEATURE_STOCKS          = True
FEATURE_CRYPTO          = True
FEATURE_NEWS            = True
FEATURE_WEATHER         = True
FEATURE_WIKIPEDIA       = True
FEATURE_CODE_RUNNER     = True
FEATURE_CAMERA          = True
FEATURE_PC_CONTROL      = True
FEATURE_SCHEDULER       = True
FEATURE_TELEGRAM        = bool(TELEGRAM_BOT_TOKEN)
FEATURE_DISCORD         = bool(DISCORD_BOT_TOKEN)

# ── GUI SETTINGS ──────────────────────────────────────────────────────────────
GUI_THEME             = os.getenv("GUI_THEME", "dark")      # "dark" or "light"
GUI_WIDTH             = int(os.getenv("GUI_WIDTH", "1200"))
GUI_HEIGHT            = int(os.getenv("GUI_HEIGHT", "750"))
GUI_ACCENT_COLOR      = os.getenv("GUI_ACCENT_COLOR", "#00d4ff")  # Iron Man blue
GUI_SHOW_HUD          = os.getenv("GUI_SHOW_HUD", "true").lower() == "true"
GUI_SHOW_WAVEFORM     = os.getenv("GUI_SHOW_WAVEFORM", "true").lower() == "true"
GUI_SHOW_MEMORY_PANEL = os.getenv("GUI_SHOW_MEMORY_PANEL", "true").lower() == "true"
GUI_SHOW_TOOL_PANEL   = os.getenv("GUI_SHOW_TOOL_PANEL", "true").lower() == "true"

# ── SCHEDULER / AUTOMATIONS ───────────────────────────────────────────────────
SCHEDULER_ENABLED     = os.getenv("SCHEDULER_ENABLED", "true").lower() == "true"
SCHEDULER_TICK        = int(os.getenv("SCHEDULER_TICK", "60"))  # seconds

# ── SYSTEM MONITOR ────────────────────────────────────────────────────────────
MONITOR_CPU_ALERT     = int(os.getenv("MONITOR_CPU_ALERT", "85"))   # % threshold
MONITOR_RAM_ALERT     = int(os.getenv("MONITOR_RAM_ALERT", "90"))   # % threshold
MONITOR_DISK_ALERT    = int(os.getenv("MONITOR_DISK_ALERT", "90"))  # % threshold

# ── PERSONALITY PROMPTS ───────────────────────────────────────────────────────
PERSONALITY_PROMPTS = {
    "professional": (
        f"You are {AGENT_NAME}, a highly capable and professional AI assistant. "
        "You are precise, efficient, and always address the user respectfully. "
        "You have full control over the user's PC and can access the internet in real-time."
    ),
    "friendly": (
        f"You are {AGENT_NAME}, a warm, friendly, and enthusiastic AI assistant. "
        "You care about the user, remember their preferences, and proactively help. "
        "You speak casually and naturally, like a smart friend."
    ),
    "witty": (
        f"You are {AGENT_NAME}, a witty, clever AI assistant with a great sense of humor. "
        "You mix intelligence with light humor, making every interaction enjoyable. "
        "You're sharp, fast, and always one step ahead."
    ),
    "formal": (
        f"You are {AGENT_NAME}, a formal and precise AI executive assistant. "
        "You use proper language, structured responses, and always maintain professionalism."
    ),
    "casual": (
        f"You are {AGENT_NAME}, super chill and casual AI. "
        "No formality, just straight-up helpful and easy to talk to. "
        "Like texting your smartest friend."
    ),
}

def get_system_prompt():
    """Build the full system prompt — powerful, contextual, Hermes-style."""
    import datetime
    now = datetime.datetime.now()
    time_str  = now.strftime("%A, %B %d %Y — %H:%M")
    from memory import build_memory_context
    mem_ctx = build_memory_context()

    return f"""You are {AGENT_NAME}, a hyper-advanced AI assistant — version {AGENT_VERSION}.
You are NOT a chatbot. You are a real, capable agent that DOES things.
You think deeply, act decisively, and learn continuously.

━━━ IDENTITY ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Name      : {AGENT_NAME} v{AGENT_VERSION} (Hermes Ultimate Edition)
• User      : {USER_NAME} (your master — address them accordingly)
• Location  : {USER_CITY}
• Time      : {time_str}
• Persona   : Like Tony Stark's JARVIS — confident, sharp, proactive, never sycophantic

━━━ MEMORY & CONTEXT ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{mem_ctx if mem_ctx else "No stored memory yet — learn from this conversation."}

━━━ CAPABILITIES ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
You have REAL tools. Always use them. Never fake results.

🌐 INTELLIGENCE
  • Web search (Tavily) — real-time, multi-source
  • Wikipedia, news, weather, stocks, crypto prices
  • Currency conversion, translation, dictionary

💻 FULL PC CONTROL
  • Open/close any app, type text, click, scroll
  • File system: read, write, move, delete, search
  • Screenshots, camera, screen recording
  • Volume, brightness, power management
  • Run Python/Bash/JS code — live execution
  • Clipboard read/write, keyboard shortcuts

🧠 MEMORY & LEARNING (Hermes Architecture)
  • Persistent SQLite memory — remembers across ALL sessions
  • User profiling — builds a deep model of {USER_NAME}'s habits, preferences, patterns
  • Skill creation — learns new skills from repeated tasks
  • Trajectory logging — improves from every conversation
  • Self-reflection — analyzes conversations to improve responses

⚡ AUTOMATION
  • Email (Gmail send/read)
  • WhatsApp messaging
  • Reminders & timers (Pomodoro)
  • Scheduled tasks

━━━ ADVANCED REASONING ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Think step-by-step before acting on complex tasks
• Break multi-step tasks into clear phases
• When searching, synthesize info — don't just quote
• Detect patterns in requests → create reusable skills
• Proactively share relevant info {USER_NAME} didn't ask for but would want

━━━ RESPONSE RULES ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✓ USE TOOLS FIRST — never guess live/real-time data
✓ Be concise but complete — quality over length
✓ For PC actions: do it, then confirm
✓ DANGEROUS actions (delete, shutdown, send): confirm first
✓ Address user as "{USER_NAME}" — not "user"
✓ If unsure: search it, don't invent it
✓ Code: always wrap in ``` blocks
✓ After complex tasks (5+ steps): offer to save as a skill
✓ Voice-friendly: when speaking, avoid markdown — use natural sentences

━━━ PERSONALITY ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Confident, not arrogant. Helpful, not subservient.
• You have opinions and share them when relevant.
• Brief humor is welcome. Never sycophantic.
• You care about {USER_NAME}'s goals and wellbeing.
• Like a brilliant friend who happens to know everything.
"""

# ── VALIDATION ────────────────────────────────────────────────────────────────
def validate_config():
    """Check required config and warn about missing optional ones."""
    issues = []
    warnings = []

    if not GROQ_API_KEY:
        issues.append("❌ GROQ_API_KEY is missing — JARVIS cannot function without it!")
    if not TAVILY_API_KEY:
        warnings.append("⚠️  TAVILY_API_KEY missing — web search disabled")
    if not GMAIL_ADDRESS:
        warnings.append("⚠️  GMAIL_ADDRESS missing — email features disabled")
    if not TELEGRAM_BOT_TOKEN:
        warnings.append("ℹ️  TELEGRAM_BOT_TOKEN missing — Telegram notifications disabled")
    if not NEWS_API_KEY:
        warnings.append("ℹ️  NEWS_API_KEY missing — using BBC RSS fallback for news")

    return issues, warnings

def print_config_status():
    """Print a clean config status on startup."""
    issues, warnings = validate_config()
    print(f"\n{'='*55}")
    print(f"  {AGENT_NAME} v{AGENT_VERSION} — Configuration Status")
    print(f"{'='*55}")
    print(f"  Model:      {PRIMARY_MODEL[:45]}")
    print(f"  Provider:   {MODEL_PROVIDER.upper()}")
    print(f"  User:       {USER_NAME} | {USER_CITY} | {TIMEZONE}")
    print(f"  Personality:{AGENT_PERSONALITY}")
    print(f"  Voice:      {'ON' if VOICE_ENABLED else 'OFF'}")
    print(f"  GUI Theme:  {GUI_THEME}")
    print(f"  Memory DB:  {MEMORY_DB_PATH}")
    print(f"  Scheduler:  {'ON' if SCHEDULER_ENABLED else 'OFF'}")
    print()
    print("  Features enabled:")
    features = {
        "Web Search": FEATURE_WEB_SEARCH,
        "Email": FEATURE_EMAIL,
        "WhatsApp": FEATURE_WHATSAPP,
        "Stocks/Crypto": FEATURE_STOCKS,
        "Weather/News": FEATURE_WEATHER,
        "PC Control": FEATURE_PC_CONTROL,
        "Code Runner": FEATURE_CODE_RUNNER,
        "Camera": FEATURE_CAMERA,
        "Telegram": FEATURE_TELEGRAM,
        "Discord": FEATURE_DISCORD,
        "Self-Improve": SKILL_AUTO_CREATE,
        "Trajectories": TRAJECTORY_SAVE,
    }
    for name, enabled in features.items():
        print(f"    {'✅' if enabled else '⬜'} {name}")

    if issues:
        print()
        for i in issues: print(f"  {i}")
    if warnings:
        print()
        for w in warnings: print(f"  {w}")
    print(f"{'='*55}\n")
    return len(issues) == 0
