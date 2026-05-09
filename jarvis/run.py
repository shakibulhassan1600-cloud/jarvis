#!/usr/bin/env python3
"""
JARVIS v8.0 — Launcher
=======================
Usage:
  python run.py          → GUI (Iron Man HUD)
  python run.py --web    → Web UI at http://localhost:8000
  python run.py --setup  → Setup wizard
"""

import os, sys, argparse, subprocess
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

# ── 1. python-dotenv ─────────────────────────────────────────────────────────
try:
    from dotenv import load_dotenv
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "python-dotenv", "-q"])
    from dotenv import load_dotenv

# ── 2. Load .env ──────────────────────────────────────────────────────────────
env_file = ROOT / ".env"
if not env_file.exists():
    example = ROOT / ".env.example"
    if example.exists():
        import shutil; shutil.copy(example, env_file)
        print("✅ Created .env — open it, fill in your API keys, then re-run.")
        sys.exit(0)
    else:
        print("❌ No .env file found. Create one with your API keys.")
        sys.exit(1)

load_dotenv(env_file)

# ── 3. Check required key ────────────────────────────────────────────────────
if not os.getenv("GROQ_API_KEY", "").strip():
    print("\n❌ GROQ_API_KEY missing in .env")
    print("   Get a free key → https://console.groq.com")
    sys.exit(1)

# ── 4. Args ───────────────────────────────────────────────────────────────────
parser = argparse.ArgumentParser(description="JARVIS v8.0")
parser.add_argument("--web",   action="store_true", help="Web UI mode")
parser.add_argument("--gui",   action="store_true", help="GUI (Iron Man HUD)")
parser.add_argument("--setup", action="store_true", help="Setup wizard")
parser.add_argument("--port",  type=int, default=8000, help="Web port (default 8000)")
args = parser.parse_args()

# ── 5. Install dependencies ───────────────────────────────────────────────────
req = ROOT / "requirements.txt"
if req.exists():
    print("📦 Checking dependencies...")
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(req), "-q"])
    print("✅ Dependencies ready.")

# ── 6. Banner ─────────────────────────────────────────────────────────────────
print("""
  ╔══════════════════════════════════════════════╗
  ║   J.A.R.V.I.S  v8.0  —  Quantum HUD         ║
  ║   Neural AI · Full PC Control · Always On    ║
  ╚══════════════════════════════════════════════╝
""")

# ── 7. Setup wizard ───────────────────────────────────────────────────────────
if args.setup:
    keys = {
        "GROQ_API_KEY":   "Groq API key  →  console.groq.com  (REQUIRED)",
        "TAVILY_API_KEY": "Tavily API key →  tavily.com        (for web search)",
        "GMAIL_ADDRESS":  "Gmail address                       (optional)",
        "GMAIL_PASSWORD": "Gmail App Password                  (optional)",
    }
    lines = []
    print("🔧 Setup Wizard\n" + "─"*45)
    for key, desc in keys.items():
        cur = os.getenv(key, "")
        masked = cur[:6] + "..." if cur else "not set"
        val = input(f"\n{desc}\n[{masked}]: ").strip()
        lines.append(f"{key}={val or cur}")
    with open(env_file, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n✅ Config saved! Run: python run.py")
    sys.exit(0)

# ── 8. Launch ─────────────────────────────────────────────────────────────────
if args.web:
    print(f"🌐 Starting Web UI → http://localhost:{args.port}")
    from server import app
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=args.port)

else:
    # Default: GUI
    print("🖥️  Launching Iron Man HUD...")
    try:
        from gui import main
        main()
    except Exception as e:
        print(f"❌ GUI failed: {e}")
        print("Try: python run.py --web")
        sys.exit(1)
