"""
JARVIS Hermes Engine v6.0
==========================
Hermes-style self-improvement system:
- Autonomous skill creation from experience
- Skill self-improvement during use
- Conversation trajectory saving (for RL/training)
- Deep user modeling (Honcho-style)
- Closed learning loop
- Cron scheduler for automations
- Multi-platform messaging gateway
"""

import os, sys, json, datetime, time, threading, hashlib, sqlite3, re
from pathlib import Path

try:
    from config import (
        BASE_DIR, TRAJECTORY_DIR, TRAJECTORY_SAVE,
        SKILL_AUTO_CREATE, SKILL_AUTO_IMPROVE, SKILL_SAVE_THRESHOLD,
        USER_MODEL_ENABLED, SCHEDULER_ENABLED, SCHEDULER_TICK,
        TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID,
        DISCORD_BOT_TOKEN, DISCORD_CHANNEL_ID,
        AGENT_NAME, USER_NAME
    )
except ImportError:
    BASE_DIR = Path(__file__).parent
    TRAJECTORY_DIR = str(BASE_DIR / "trajectories")
    TRAJECTORY_SAVE = True
    SKILL_AUTO_CREATE = True
    SKILL_AUTO_IMPROVE = True
    SKILL_SAVE_THRESHOLD = 3
    USER_MODEL_ENABLED = True
    SCHEDULER_ENABLED = True
    SCHEDULER_TICK = 60
    TELEGRAM_BOT_TOKEN = ""
    TELEGRAM_CHAT_ID = ""
    DISCORD_BOT_TOKEN = ""
    DISCORD_CHANNEL_ID = ""
    AGENT_NAME = "JARVIS"
    USER_NAME = "Sir"

# ── PATHS ─────────────────────────────────────────────────────────────────────
SKILLS_DIR      = Path(BASE_DIR) / "skills"
TRAJ_DIR        = Path(TRAJECTORY_DIR)
HERMES_DB       = Path(BASE_DIR) / "hermes.db"

SKILLS_DIR.mkdir(exist_ok=True)
TRAJ_DIR.mkdir(exist_ok=True)

# ── DATABASE ──────────────────────────────────────────────────────────────────
def init_hermes_db():
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE,
        description TEXT,
        code TEXT,
        use_count INTEGER DEFAULT 0,
        success_count INTEGER DEFAULT 0,
        last_used TEXT,
        created_date TEXT,
        tags TEXT,
        version INTEGER DEFAULT 1
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS automations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE,
        description TEXT,
        cron_expr TEXT,
        command TEXT,
        enabled INTEGER DEFAULT 1,
        last_run TEXT,
        next_run TEXT,
        run_count INTEGER DEFAULT 0,
        platform TEXT DEFAULT 'cli'
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS user_model (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        dimension TEXT,
        value TEXT,
        confidence REAL DEFAULT 0.5,
        updated_date TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS trajectories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT,
        turn_index INTEGER,
        role TEXT,
        content TEXT,
        tool_calls TEXT,
        tool_results TEXT,
        timestamp TEXT
    )""")
    conn.commit(); conn.close()

init_hermes_db()

# ── SKILLS ENGINE ─────────────────────────────────────────────────────────────
def save_skill(name, description, code, tags=None):
    """Save a skill to DB and disk."""
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("""INSERT OR REPLACE INTO skills
        (name, description, code, tags, created_date, last_used)
        VALUES (?, ?, ?, ?, ?, ?)""",
        (name, description, code, json.dumps(tags or []),
         datetime.datetime.now().isoformat(),
         datetime.datetime.now().isoformat()))
    conn.commit(); conn.close()

    # Also write to disk as .py file
    skill_file = SKILLS_DIR / f"{name.lower().replace(' ','_')}.py"
    with open(skill_file, "w") as f:
        f.write(f'"""\nSkill: {name}\nDescription: {description}\nTags: {tags}\n"""\n\n')
        f.write(code)
    return f"Skill '{name}' saved."

def list_skills():
    """List all saved skills."""
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("SELECT name, description, use_count, version FROM skills ORDER BY use_count DESC")
    rows = c.fetchall(); conn.close()
    if not rows:
        return "No skills saved yet."
    result = f"📚 Saved Skills ({len(rows)}):\n"
    for name, desc, uses, ver in rows:
        result += f"  • {name} v{ver} (used {uses}x) — {desc[:60]}\n"
    return result

def get_skill(name):
    """Get a skill's code."""
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("SELECT code, description FROM skills WHERE name=?", (name,))
    row = c.fetchone(); conn.close()
    if row:
        return {"code": row[0], "description": row[1]}
    return None

def use_skill(name, success=True):
    """Track skill usage."""
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("""UPDATE skills SET
        use_count = use_count + 1,
        success_count = success_count + ?,
        last_used = ?
        WHERE name = ?""",
        (1 if success else 0, datetime.datetime.now().isoformat(), name))
    conn.commit(); conn.close()

def improve_skill(name, new_code, reason="improved"):
    """Update a skill with better code."""
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("""UPDATE skills SET
        code = ?,
        version = version + 1,
        description = description || ' [' || ? || ']'
        WHERE name = ?""",
        (new_code, reason, name))
    conn.commit(); conn.close()
    # Update disk file
    skill_file = SKILLS_DIR / f"{name.lower().replace(' ','_')}.py"
    with open(skill_file, "w") as f:
        f.write(f'# Skill: {name} (auto-improved: {reason})\n\n')
        f.write(new_code)
    return f"Skill '{name}' improved (v+1)."

def delete_skill(name):
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("DELETE FROM skills WHERE name=?", (name,))
    conn.commit(); conn.close()
    sf = SKILLS_DIR / f"{name.lower().replace(' ','_')}.py"
    if sf.exists(): sf.unlink()
    return f"Skill '{name}' deleted."

# ── AUTO SKILL CREATOR ────────────────────────────────────────────────────────
def maybe_create_skill_from_conversation(messages, tool_calls_made, groq_client=None):
    """
    After a complex task, auto-create a reusable skill (Hermes-style).
    Triggered when 3+ tool calls were made in one session.
    """
    if not SKILL_AUTO_CREATE:
        return None
    if len(tool_calls_made) < 3:
        return None

    # Build skill name from the task
    task_summary = " ".join([m.get("content","") for m in messages if m.get("role")=="user"])[:200]
    skill_name = f"auto_{hashlib.md5(task_summary.encode()).hexdigest()[:8]}"

    # Create skill code from the tool calls
    code_lines = [
        f'"""Auto-generated skill from task: {task_summary[:80]}"""\n',
        "import subprocess, os\n\n",
        "def run_skill():\n"
    ]
    for tc in tool_calls_made[:10]:
        code_lines.append(f"    # {tc.get('name','?')}({tc.get('args',{})})\n")

    code = "".join(code_lines)

    # Save it
    save_skill(
        skill_name,
        f"Auto-created from: {task_summary[:60]}",
        code,
        tags=["auto-generated"]
    )
    return skill_name

# ── TRAJECTORY SAVING ─────────────────────────────────────────────────────────
def save_trajectory(session_id, turn_index, role, content,
                    tool_calls=None, tool_results=None):
    """Save each conversation turn (Hermes ShareGPT format)."""
    if not TRAJECTORY_SAVE:
        return
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("""INSERT INTO trajectories
        (session_id, turn_index, role, content, tool_calls, tool_results, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (session_id, turn_index,  role, content,
         json.dumps(tool_calls) if tool_calls else None,
         json.dumps(tool_results) if tool_results else None,
         datetime.datetime.now().isoformat()))
    conn.commit(); conn.close()

def export_trajectories(session_id=None):
    """Export trajectories to JSONL file (for RL training)."""
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    if session_id:
        c.execute("SELECT * FROM trajectories WHERE session_id=? ORDER BY turn_index", (session_id,))
    else:
        c.execute("SELECT * FROM trajectories ORDER BY session_id, turn_index")
    rows = c.fetchall(); conn.close()

    out_file = TRAJ_DIR / f"trajectories_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl"
    with open(out_file, "w") as f:
        for row in rows:
            f.write(json.dumps({
                "session_id": row[1], "turn": row[2], "role": row[3],
                "content": row[4], "tool_calls": row[5], "tool_results": row[6],
                "timestamp": row[7]
            }) + "\n")
    return f"Exported {len(rows)} turns to {out_file}"

# ── DEEP USER MODEL (Honcho-style) ────────────────────────────────────────────
def update_user_dimension(dimension, value, confidence=0.7):
    """Update a dimension of the user model."""
    if not USER_MODEL_ENABLED:
        return
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("""INSERT OR REPLACE INTO user_model (dimension, value, confidence, updated_date)
        VALUES (?, ?, ?, ?)""",
        (dimension, value, confidence, datetime.datetime.now().isoformat()))
    conn.commit(); conn.close()

def get_user_model():
    """Get the full user model."""
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("SELECT dimension, value, confidence FROM user_model ORDER BY confidence DESC")
    rows = c.fetchall(); conn.close()
    if not rows:
        return {}
    return {row[0]: {"value": row[1], "confidence": row[2]} for row in rows}

def build_user_model_context():
    """Build user model string for LLM context."""
    model = get_user_model()
    if not model:
        return ""
    lines = [f"## What I know about {USER_NAME}:"]
    for dim, data in list(model.items())[:15]:
        conf = "✓" if data["confidence"] > 0.7 else "~"
        lines.append(f"  {conf} {dim}: {data['value']}")
    return "\n".join(lines)

def analyze_and_update_user_model(user_message, assistant_response):
    """Auto-extract user facts from conversation."""
    patterns = [
        (r"i (am|work as|work in|live in|like|love|hate|prefer|use|study)", "preference"),
        (r"my (name|job|company|city|country|project|team|language)", "personal_info"),
        (r"(every day|every morning|always|usually|typically|mostly)", "habit"),
        (r"(python|javascript|react|django|flutter|android|ios|web)", "tech_stack"),
        (r"(deadline|meeting|project|client|boss|team)", "work_context"),
    ]
    msg = user_message.lower()
    for pattern, category in patterns:
        if re.search(pattern, msg):
            key = f"{category}_{hashlib.md5(user_message[:50].encode()).hexdigest()[:6]}"
            update_user_dimension(key, user_message[:100], confidence=0.6)
            break

# ── SCHEDULER / AUTOMATIONS ───────────────────────────────────────────────────
def add_automation(name, description, cron_expr, command, platform="cli"):
    """Add a scheduled automation."""
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    next_run = _calc_next_run(cron_expr)
    c.execute("""INSERT OR REPLACE INTO automations
        (name, description, cron_expr, command, next_run, platform)
        VALUES (?, ?, ?, ?, ?, ?)""",
        (name, description, cron_expr, command,
         next_run.isoformat() if next_run else None, platform))
    conn.commit(); conn.close()
    return f"Automation '{name}' scheduled: {cron_expr}"

def list_automations():
    """List all automations."""
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("SELECT name, description, cron_expr, enabled, last_run, run_count FROM automations")
    rows = c.fetchall(); conn.close()
    if not rows:
        return "No automations scheduled."
    result = f"⏰ Automations ({len(rows)}):\n"
    for name, desc, cron, enabled, last_run, runs in rows:
        status = "✅" if enabled else "⏸️"
        result += f"  {status} {name} [{cron}] — {desc[:50]} (ran {runs}x)\n"
    return result

def delete_automation(name):
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("DELETE FROM automations WHERE name=?", (name,))
    conn.commit(); conn.close()
    return f"Automation '{name}' deleted."

def _calc_next_run(cron_expr):
    """Simple next-run calculator for common patterns."""
    now = datetime.datetime.now()
    expr = cron_expr.lower().strip()
    if "daily" in expr or expr == "0 9 * * *":
        return now.replace(hour=9, minute=0, second=0) + datetime.timedelta(days=1)
    elif "hourly" in expr:
        return now + datetime.timedelta(hours=1)
    elif "every 30" in expr:
        return now + datetime.timedelta(minutes=30)
    return now + datetime.timedelta(hours=1)

def run_due_automations(execute_fn):
    """Check and run due automations. Pass execute_fn(command) -> result."""
    now = datetime.datetime.now()
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("SELECT id, name, command, cron_expr FROM automations WHERE enabled=1 AND next_run <= ?",
              (now.isoformat(),))
    due = c.fetchall()
    conn.close()
    ran = []
    for row_id, name, command, cron in due:
        try:
            result = execute_fn(command)
            next_run = _calc_next_run(cron)
            conn2 = sqlite3.connect(str(HERMES_DB))
            c2 = conn2.cursor()
            c2.execute("""UPDATE automations SET
                last_run=?, next_run=?, run_count=run_count+1 WHERE id=?""",
                (now.isoformat(), next_run.isoformat(), row_id))
            conn2.commit(); conn2.close()
            ran.append(f"✅ {name}: {str(result)[:80]}")
        except Exception as e:
            ran.append(f"❌ {name}: {e}")
    return ran

# ── MESSAGING GATEWAY ─────────────────────────────────────────────────────────
def send_telegram(message):
    """Send message via Telegram Bot."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return "Telegram not configured. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID."
    try:
        import requests
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        r = requests.post(url, json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": message,
            "parse_mode": "Markdown"
        }, timeout=10)
        if r.ok:
            return f"✅ Telegram message sent."
        return f"Telegram error: {r.text[:100]}"
    except Exception as e:
        return f"Telegram error: {e}"

def send_discord(message):
    """Send message via Discord webhook or bot."""
    if not DISCORD_BOT_TOKEN or not DISCORD_CHANNEL_ID:
        return "Discord not configured. Set DISCORD_BOT_TOKEN and DISCORD_CHANNEL_ID."
    try:
        import requests
        url = f"https://discord.com/api/v10/channels/{DISCORD_CHANNEL_ID}/messages"
        r = requests.post(url,
            headers={"Authorization": f"Bot {DISCORD_BOT_TOKEN}", "Content-Type": "application/json"},
            json={"content": message[:2000]}, timeout=10)
        if r.ok:
            return "✅ Discord message sent."
        return f"Discord error: {r.status_code} {r.text[:100]}"
    except Exception as e:
        return f"Discord error: {e}"

def notify_all_platforms(message):
    """Send notification to all connected platforms."""
    results = []
    if TELEGRAM_BOT_TOKEN:
        results.append(send_telegram(message))
    if DISCORD_BOT_TOKEN:
        results.append(send_discord(message))
    return "\n".join(results) if results else "No platforms configured."

# ── HERMES TOOLS LIST ─────────────────────────────────────────────────────────
HERMES_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "save_skill",
            "description": "Save a reusable skill/procedure for future use. Create this after completing any multi-step task.",
            "parameters": {"type":"object","properties":{
                "name":{"type":"string","description":"Short skill name"},
                "description":{"type":"string"},
                "code":{"type":"string","description":"Python code for the skill"},
                "tags":{"type":"array","items":{"type":"string"}}
            },"required":["name","description","code"]}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_skills",
            "description": "List all saved skills.",
            "parameters": {"type":"object","properties":{}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_skill",
            "description": "Get and run a saved skill by name.",
            "parameters": {"type":"object","properties":{"name":{"type":"string"}},"required":["name"]}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_automation",
            "description": "Schedule an automation to run on a cron schedule.",
            "parameters": {"type":"object","properties":{
                "name":{"type":"string"},
                "description":{"type":"string"},
                "cron_expr":{"type":"string","description":"e.g. 'daily', 'hourly', '0 9 * * *'"},
                "command":{"type":"string"},
                "platform":{"type":"string","description":"cli, telegram, discord"}
            },"required":["name","description","cron_expr","command"]}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_automations",
            "description": "List all scheduled automations.",
            "parameters": {"type":"object","properties":{}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_automation",
            "description": "Delete a scheduled automation.",
            "parameters": {"type":"object","properties":{"name":{"type":"string"}},"required":["name"]}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_telegram",
            "description": "Send a message to Telegram.",
            "parameters": {"type":"object","properties":{"message":{"type":"string"}},"required":["message"]}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_discord",
            "description": "Send a message to Discord.",
            "parameters": {"type":"object","properties":{"message":{"type":"string"}},"required":["message"]}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "export_trajectories",
            "description": "Export conversation trajectories to JSONL for training/analysis.",
            "parameters": {"type":"object","properties":{"session_id":{"type":"string"}}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "notify_all_platforms",
            "description": "Send a notification to all connected platforms (Telegram, Discord, etc.).",
            "parameters": {"type":"object","properties":{"message":{"type":"string"}},"required":["message"]}
        }
    }
]

def handle_hermes_tool(name, args):
    """Route Hermes tool calls."""
    mapping = {
        "save_skill":         lambda: save_skill(args.get("name",""), args.get("description",""), args.get("code",""), args.get("tags")),
        "list_skills":        lambda: list_skills(),
        "get_skill":          lambda: str(get_skill(args.get("name",""))),
        "add_automation":     lambda: add_automation(args.get("name",""), args.get("description",""), args.get("cron_expr","daily"), args.get("command",""), args.get("platform","cli")),
        "list_automations":   lambda: list_automations(),
        "delete_automation":  lambda: delete_automation(args.get("name","")),
        "send_telegram":      lambda: send_telegram(args.get("message","")),
        "send_discord":       lambda: send_discord(args.get("message","")),
        "export_trajectories":lambda: export_trajectories(args.get("session_id")),
        "notify_all_platforms":lambda: notify_all_platforms(args.get("message","")),
    }
    fn = mapping.get(name)
    if fn:
        return fn()
    return f"Unknown hermes tool: {name}"

# ── STATS ─────────────────────────────────────────────────────────────────────
def get_hermes_stats():
    conn = sqlite3.connect(str(HERMES_DB))
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM skills")
    skills_count = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM automations WHERE enabled=1")
    auto_count = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM trajectories")
    traj_count = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM user_model")
    user_dims = c.fetchone()[0]
    conn.close()
    return {
        "skills": skills_count,
        "automations": auto_count,
        "trajectory_turns": traj_count,
        "user_model_dimensions": user_dims
    }
