"""
JARVIS Advanced Brain Engine
- Learns user patterns and habits
- Makes autonomous decisions
- Builds deep user model
- Multi-step reasoning
- Self-reflection and improvement
- Proactive suggestions
"""

import sqlite3
import datetime
import json
import os
from groq import Groq

MEMORY_FILE = os.path.join(os.path.dirname(__file__), "jarvis_memory.db")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
groq_client = Groq(api_key=GROQ_API_KEY)

# ── brain DB tables ───────────────────────────────────────────────────────────
def init_brain():
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()

    # Learned patterns — things Jarvis notices about user behavior
    c.execute("""CREATE TABLE IF NOT EXISTS patterns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pattern_type TEXT,
        description TEXT,
        evidence TEXT,
        confidence REAL DEFAULT 0.5,
        occurrences INTEGER DEFAULT 1,
        first_seen TEXT,
        last_seen TEXT
    )""")

    # User model — deep understanding of who the user is
    c.execute("""CREATE TABLE IF NOT EXISTS user_model (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        dimension TEXT UNIQUE,
        value TEXT,
        reasoning TEXT,
        confidence REAL DEFAULT 0.5,
        updated TEXT
    )""")

    # Decisions made — track what Jarvis decided and outcomes
    c.execute("""CREATE TABLE IF NOT EXISTS decisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        context TEXT,
        decision TEXT,
        reasoning TEXT,
        outcome TEXT,
        was_correct INTEGER,
        timestamp TEXT
    )""")

    # Pending proactive tasks — things Jarvis wants to do/say
    c.execute("""CREATE TABLE IF NOT EXISTS proactive_queue (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        message TEXT,
        trigger_condition TEXT,
        priority INTEGER DEFAULT 5,
        done INTEGER DEFAULT 0,
        created_at TEXT
    )""")

    # Learning log — what Jarvis learned each session
    c.execute("""CREATE TABLE IF NOT EXISTS learning_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT,
        learned TEXT,
        timestamp TEXT
    )""")

    # Conversation analysis — emotional tone, topics, intent
    c.execute("""CREATE TABLE IF NOT EXISTS conversation_analysis (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT,
        timestamp TEXT,
        user_message TEXT,
        intent TEXT,
        emotion TEXT,
        topics TEXT,
        importance INTEGER DEFAULT 1
    )""")

    conn.commit()
    conn.close()

# ── pattern learning ──────────────────────────────────────────────────────────
def save_pattern(pattern_type, description, evidence=""):
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    now = datetime.datetime.now().isoformat()
    c.execute("SELECT id, occurrences FROM patterns WHERE description=?", (description,))
    row = c.fetchone()
    if row:
        c.execute("""UPDATE patterns SET occurrences=occurrences+1,
                     last_seen=?, evidence=?, confidence=MIN(1.0, confidence+0.1)
                     WHERE id=?""", (now, evidence, row[0]))
    else:
        c.execute("""INSERT INTO patterns (pattern_type, description, evidence, first_seen, last_seen)
                     VALUES (?,?,?,?,?)""", (pattern_type, description, evidence, now, now))
    conn.commit()
    conn.close()

def get_patterns(min_confidence=0.3):
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("""SELECT pattern_type, description, confidence, occurrences
                 FROM patterns WHERE confidence >= ? ORDER BY confidence DESC""",
              (min_confidence,))
    rows = c.fetchall()
    conn.close()
    return rows

# ── user model ────────────────────────────────────────────────────────────────
def update_user_model(dimension, value, reasoning="", confidence=0.7):
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    now = datetime.datetime.now().isoformat()
    c.execute("SELECT id, confidence FROM user_model WHERE dimension=?", (dimension,))
    row = c.fetchone()
    if row:
        new_conf = min(1.0, (row[1] + confidence) / 2 + 0.05)
        c.execute("""UPDATE user_model SET value=?, reasoning=?, confidence=?, updated=?
                     WHERE id=?""", (value, reasoning, new_conf, now, row[0]))
    else:
        c.execute("""INSERT INTO user_model (dimension, value, reasoning, confidence, updated)
                     VALUES (?,?,?,?,?)""", (dimension, value, reasoning, confidence, now))
    conn.commit()
    conn.close()

def get_user_model():
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("SELECT dimension, value, confidence FROM user_model ORDER BY confidence DESC")
    rows = c.fetchall()
    conn.close()
    return rows

def format_user_model():
    rows = get_user_model()
    if not rows: return "Still learning about you."
    return "\n".join(f"• {r[0]}: {r[1]} (confidence: {r[2]:.0%})" for r in rows)

# ── proactive queue ───────────────────────────────────────────────────────────
def add_proactive(message, trigger_condition="always", priority=5):
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("""INSERT INTO proactive_queue (message, trigger_condition, priority, created_at)
                 VALUES (?,?,?,?)""",
              (message, trigger_condition, priority, datetime.datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_proactive_messages():
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    now = datetime.datetime.now()
    hour = now.hour
    weekday = now.weekday()  # 0=Mon, 6=Sun

    c.execute("""SELECT id, message, trigger_condition FROM proactive_queue
                 WHERE done=0 ORDER BY priority DESC LIMIT 3""")
    rows = c.fetchall()
    triggered = []
    for row in rows:
        cond = row[2].lower()
        fire = False
        if cond == "always": fire = True
        elif cond == "morning" and 6 <= hour <= 10: fire = True
        elif cond == "evening" and 18 <= hour <= 22: fire = True
        elif cond == "monday" and weekday == 0: fire = True
        elif cond == "weekend" and weekday >= 5: fire = True

        if fire:
            c.execute("UPDATE proactive_queue SET done=1 WHERE id=?", (row[0],))
            triggered.append(row[1])

    conn.commit()
    conn.close()
    return triggered

# ── conversation analysis ─────────────────────────────────────────────────────
def analyze_message(session_id, user_message):
    """Quickly analyze intent, emotion, topics of a message."""
    try:
        resp = groq_client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[
                {"role": "system", "content": """Analyze this message and return ONLY valid JSON:
{
  "intent": "question|command|statement|complaint|request|greeting|other",
  "emotion": "neutral|happy|stressed|curious|frustrated|excited|sad|urgent",
  "topics": ["topic1", "topic2"],
  "importance": 1-5,
  "needs_search": true/false,
  "personal_info_mentioned": "any personal info mentioned or null"
}"""},
                {"role": "user", "content": user_message}
            ],
            max_tokens=200, temperature=0.1
        )
        data = json.loads(resp.choices[0].message.content.strip())

        conn = sqlite3.connect(MEMORY_FILE)
        c = conn.cursor()
        c.execute("""INSERT INTO conversation_analysis
                     (session_id, timestamp, user_message, intent, emotion, topics, importance)
                     VALUES (?,?,?,?,?,?,?)""",
                  (session_id, datetime.datetime.now().isoformat(), user_message,
                   data.get("intent",""), data.get("emotion",""),
                   json.dumps(data.get("topics",[])), data.get("importance",1)))
        conn.commit()
        conn.close()
        return data
    except:
        return {"intent": "other", "emotion": "neutral", "topics": [], "importance": 1, "needs_search": False}

# ── self-reflection (runs after each response) ────────────────────────────────
def reflect(session_id, user_message, jarvis_response, search_used=False):
    """Jarvis reflects on the conversation to learn and improve."""
    try:
        reflection_prompt = f"""You are JARVIS reflecting on a conversation to learn and improve.

User said: "{user_message}"
You responded: "{jarvis_response}"
Web search used: {search_used}

Extract learning in JSON:
{{
  "patterns_noticed": ["any behavioral/preference patterns about the user"],
  "user_model_updates": [
    {{"dimension": "personality_trait|interest|habit|goal|preference|skill|etc", "value": "...", "confidence": 0.0-1.0}}
  ],
  "proactive_suggestions": [
    {{"message": "something useful to tell the user next time", "trigger": "morning|evening|monday|always"}}
  ],
  "decision_quality": "good|ok|poor",
  "what_i_learned": "one sentence about what I learned"
}}

Be specific and insightful. If nothing significant, return empty arrays."""

        resp = groq_client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{"role": "user", "content": reflection_prompt}],
            max_tokens=500, temperature=0.3
        )

        raw = resp.choices[0].message.content.strip()
        # Extract JSON from response
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(raw[start:end])
        else:
            return

        # Save patterns
        for p in data.get("patterns_noticed", []):
            if p: save_pattern("behavioral", p)

        # Update user model
        for u in data.get("user_model_updates", []):
            if u.get("dimension") and u.get("value"):
                update_user_model(u["dimension"], u["value"],
                                  confidence=float(u.get("confidence", 0.6)))

        # Queue proactive messages
        for s in data.get("proactive_suggestions", []):
            if s.get("message"):
                add_proactive(s["message"], s.get("trigger","always"), priority=3)

        # Save learning
        learned = data.get("what_i_learned", "")
        if learned:
            conn = sqlite3.connect(MEMORY_FILE)
            c = conn.cursor()
            c.execute("INSERT INTO learning_log (session_id, learned, timestamp) VALUES (?,?,?)",
                      (session_id, learned, datetime.datetime.now().isoformat()))
            conn.commit()
            conn.close()

    except Exception as e:
        pass  # Reflection is best-effort, never crash

# ── multi-step reasoning ──────────────────────────────────────────────────────
def plan_task(task_description, available_tools):
    """Break a complex task into steps and decide which tools to use."""
    try:
        resp = groq_client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[
                {"role": "system", "content": f"""You are a task planner. Break this task into steps.
Available tools: {', '.join(available_tools)}
Return JSON only:
{{
  "steps": [
    {{"step": 1, "action": "...", "tool": "tool_name_or_none", "reasoning": "..."}}
  ],
  "estimated_complexity": "simple|medium|complex",
  "can_complete": true/false
}}"""},
                {"role": "user", "content": task_description}
            ],
            max_tokens=400, temperature=0.2
        )
        raw = resp.choices[0].message.content
        start = raw.find("{"); end = raw.rfind("}") + 1
        return json.loads(raw[start:end]) if start >= 0 else None
    except:
        return None

# ── decision engine ───────────────────────────────────────────────────────────
def make_decision(context, options, user_model_summary):
    """Given options, make the best decision based on user model."""
    try:
        resp = groq_client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[
                {"role": "system", "content": f"""You are JARVIS making a decision.
User profile: {user_model_summary}
Context: {context}
Options: {options}

Return JSON:
{{
  "chosen_option": "...",
  "reasoning": "...",
  "confidence": 0.0-1.0,
  "alternative": "..."
}}"""}
            ],
            max_tokens=300, temperature=0.2
        )
        raw = resp.choices[0].message.content
        start = raw.find("{"); end = raw.rfind("}") + 1
        return json.loads(raw[start:end]) if start >= 0 else None
    except:
        return None

# ── learning summary ──────────────────────────────────────────────────────────
def get_learning_summary():
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("SELECT learned, timestamp FROM learning_log ORDER BY id DESC LIMIT 10")
    rows = c.fetchall()
    conn.close()
    if not rows: return "Still learning..."
    return "\n".join(f"• [{r[1][:10]}] {r[0]}" for r in rows)

def get_brain_stats():
    conn = sqlite3.connect(MEMORY_FILE)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM patterns")
    patterns = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM user_model")
    model_dims = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM learning_log")
    learnings = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM conversation_analysis")
    analyzed = c.fetchone()[0]
    conn.close()
    return {
        "patterns": patterns,
        "user_model_dimensions": model_dims,
        "total_learnings": learnings,
        "messages_analyzed": analyzed
    }

# ── build full brain context for prompt ───────────────────────────────────────
def build_brain_context():
    lines = []

    patterns = get_patterns(0.3)
    if patterns:
        lines.append("=== LEARNED PATTERNS ===")
        for pt, desc, conf, occ in patterns[:10]:
            lines.append(f"• [{pt}] {desc} (seen {occ}x, {conf:.0%} confident)")

    model = get_user_model()
    if model:
        lines.append("\n=== USER PROFILE (LEARNED) ===")
        for dim, val, conf in model[:15]:
            lines.append(f"• {dim}: {val} ({conf:.0%})")

    learnings = get_learning_summary()
    if learnings != "Still learning...":
        lines.append(f"\n=== RECENT LEARNINGS ===\n{learnings}")

    return "\n".join(lines) if lines else "Brain is warming up — still learning."
