"""
JARVIS Memory Engine — Never Forgets Anything
- Stores every conversation permanently
- Auto-extracts facts from conversations
- Summarizes old conversations for long-term recall
- Intelligent memory retrieval
"""

import sqlite3
import datetime
import os
import json

MEMORY_FILE = os.path.join(os.path.dirname(__file__), "jarvis_memory.db")

def init_memory():
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()

    # Every single message ever — never deleted
    c.execute("""CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        session_id TEXT
    )""")

    # Key facts about the user — auto-extracted + manually saved
    c.execute("""CREATE TABLE IF NOT EXISTS facts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT,
        key TEXT UNIQUE,
        value TEXT,
        confidence INTEGER DEFAULT 1,
        times_confirmed INTEGER DEFAULT 1,
        first_seen TEXT,
        last_updated TEXT
    )""")

    # Reminders
    c.execute("""CREATE TABLE IF NOT EXISTS reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        text TEXT,
        remind_at TEXT,
        done INTEGER DEFAULT 0,
        created_at TEXT
    )""")

    # Daily summaries — compressed memory of each day
    c.execute("""CREATE TABLE IF NOT EXISTS daily_summaries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT UNIQUE,
        summary TEXT,
        message_count INTEGER,
        created_at TEXT
    )""")

    # Important events — things Jarvis deems worth remembering long-term
    c.execute("""CREATE TABLE IF NOT EXISTS important_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event TEXT,
        context TEXT,
        timestamp TEXT,
        tags TEXT
    )""")

    conn.commit()
    conn.close()

# ── session management ────────────────────────────────────────────────────────
_session_id = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

def current_session():
    return _session_id

# ── save messages (NEVER deletes) ────────────────────────────────────────────
def save_message(role, content):
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("""INSERT INTO conversations (role, content, timestamp, session_id)
                 VALUES (?, ?, ?, ?)""",
              (role, content, datetime.datetime.now().isoformat(), _session_id))
    conn.commit()
    conn.close()

# ── load recent history for context window ────────────────────────────────────
def load_recent_history(limit=30):
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("""SELECT role, content FROM conversations
                 ORDER BY id DESC LIMIT ?""", (limit,))
    rows = c.fetchall()
    conn.close()
    return [{"role": r[0], "content": r[1]} for r in reversed(rows)]

# ── facts ─────────────────────────────────────────────────────────────────────
def save_fact(key, value, category="general"):
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    now = datetime.datetime.now().isoformat()
    # If fact exists, update and increment confidence
    c.execute("SELECT id, times_confirmed FROM facts WHERE key=?", (key,))
    row = c.fetchone()
    if row:
        c.execute("""UPDATE facts SET value=?, last_updated=?,
                     times_confirmed=times_confirmed+1, category=?
                     WHERE key=?""",
                  (value, now, category, key))
    else:
        c.execute("""INSERT INTO facts (category, key, value, first_seen, last_updated)
                     VALUES (?,?,?,?,?)""",
                  (category, key, value, now, now))
    conn.commit()
    conn.close()

def get_fact(key):
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("SELECT value FROM facts WHERE key=?", (key,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

def get_all_facts():
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("SELECT category, key, value, times_confirmed FROM facts ORDER BY times_confirmed DESC")
    rows = c.fetchall()
    conn.close()
    return rows

def format_facts_for_prompt():
    rows = get_all_facts()
    if not rows:
        return "No facts learned yet."
    lines = []
    for cat, key, value, conf in rows:
        lines.append(f"• [{cat}] {key}: {value}")
    return "\n".join(lines)

# ── reminders ─────────────────────────────────────────────────────────────────
def save_reminder(text, minutes_from_now):
    remind_at = (datetime.datetime.now() +
                 datetime.timedelta(minutes=minutes_from_now)).isoformat()
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("""INSERT INTO reminders (text, remind_at, created_at)
                 VALUES (?,?,?)""",
              (text, remind_at, datetime.datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return remind_at

def check_reminders():
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    now = datetime.datetime.now().isoformat()
    c.execute("SELECT id, text FROM reminders WHERE remind_at <= ? AND done=0", (now,))
    rows = c.fetchall()
    for row in rows:
        c.execute("UPDATE reminders SET done=1 WHERE id=?", (row[0],))
    conn.commit()
    conn.close()
    return [r[1] for r in rows]

def get_pending_reminders():
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("SELECT text, remind_at FROM reminders WHERE done=0 ORDER BY remind_at")
    rows = c.fetchall()
    conn.close()
    return rows

# ── important events ──────────────────────────────────────────────────────────
def save_important_event(event, context="", tags=""):
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("""INSERT INTO important_events (event, context, timestamp, tags)
                 VALUES (?,?,?,?)""",
              (event, context, datetime.datetime.now().isoformat(), tags))
    conn.commit()
    conn.close()

def get_recent_events(limit=10):
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("SELECT event, context, timestamp FROM important_events ORDER BY id DESC LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    return rows

# ── daily summaries ───────────────────────────────────────────────────────────
def save_daily_summary(date, summary, msg_count):
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    now = datetime.datetime.now().isoformat()
    c.execute("""INSERT OR REPLACE INTO daily_summaries (date, summary, message_count, created_at)
                 VALUES (?,?,?,?)""",
              (date, summary, msg_count, now))
    conn.commit()
    conn.close()

def get_recent_summaries(limit=7):
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("""SELECT date, summary FROM daily_summaries
                 ORDER BY date DESC LIMIT ?""", (limit,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_today_message_count():
    today = datetime.date.today().isoformat()
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("""SELECT COUNT(*) FROM conversations
                 WHERE timestamp LIKE ?""", (f"{today}%",))
    count = c.fetchone()[0]
    conn.close()
    return count

# ── full memory context for LLM ───────────────────────────────────────────────
def build_memory_context():
    """Build a rich memory context string to inject into every prompt."""
    lines = []

    # Facts
    facts = format_facts_for_prompt()
    lines.append(f"=== WHAT I KNOW ABOUT YOU ===\n{facts}")

    # Recent important events
    events = get_recent_events(5)
    if events:
        lines.append("\n=== RECENT IMPORTANT EVENTS ===")
        for e, ctx, ts in events:
            date = ts[:10]
            lines.append(f"• [{date}] {e}" + (f" ({ctx})" if ctx else ""))

    # Recent daily summaries
    summaries = get_recent_summaries(3)
    if summaries:
        lines.append("\n=== RECENT DAYS SUMMARY ===")
        for date, summary in summaries:
            lines.append(f"• {date}: {summary}")

    # Pending reminders
    pending = get_pending_reminders()
    if pending:
        lines.append("\n=== PENDING REMINDERS ===")
        for text, remind_at in pending:
            lines.append(f"• {remind_at[:16].replace('T',' ')}: {text}")

    return "\n".join(lines)

# ── stats ─────────────────────────────────────────────────────────────────────
def get_stats():
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM conversations")
    total_msgs = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM facts")
    total_facts = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM important_events")
    total_events = c.fetchone()[0]
    c.execute("SELECT COUNT(DISTINCT session_id) FROM conversations")
    total_sessions = c.fetchone()[0]
    c.execute("SELECT MIN(timestamp) FROM conversations")
    first = c.fetchone()[0]
    conn.close()
    return {
        "total_messages": total_msgs,
        "total_facts": total_facts,
        "total_events": total_events,
        "total_sessions": total_sessions,
        "first_conversation": first[:10] if first else "today"
    }
