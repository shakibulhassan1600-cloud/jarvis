"""
JARVIS v6.0 — Local Web Server (Advanced Edition)
===================================================
Endpoints:
  GET  /          → Web UI
  POST /chat      → Chat (streaming SSE)
  GET  /stats     → Live system stats
  GET  /tts?text= → Free TTS via espeak/pyttsx3 → WAV stream
  GET  /health    → Status check
"""

import os, sys, json, threading, time, sqlite3, re, io, wave
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

# ── Load .env ─────────────────────────────────────────────
try:
    from dotenv import load_dotenv
    if (ROOT/".env").exists(): load_dotenv(ROOT/".env")
except ImportError:
    pass

# ── Config ────────────────────────────────────────────────
from config import (
    get_system_prompt, PRIMARY_MODEL, FALLBACK_MODEL,
    GROQ_API_KEY, AGENT_NAME, USER_NAME,
    MAX_TOKENS, TEMPERATURE
)
DEFAULT_CITY = os.getenv("DEFAULT_CITY", "Dhaka")

# ── Feature imports ───────────────────────────────────────
from pc_control import PC_TOOLS, handle_pc_tool
from features   import FEATURE_TOOLS, handle_feature_tool
from hermes     import HERMES_TOOLS, handle_hermes_tool, init_hermes_db
from memory     import init_memory, save_message, load_recent_history, build_memory_context

import requests as _req
import psutil
from groq import Groq

groq_client = Groq(api_key=GROQ_API_KEY)
ALL_TOOLS   = FEATURE_TOOLS + PC_TOOLS + HERMES_TOOLS

init_hermes_db()
init_memory()

# ── Conversation history ──────────────────────────────────
history     = []
MAX_HISTORY = 30

# ── Weather cache ─────────────────────────────────────────
_weather_cache = {}
_weather_ts    = 0

def get_cached_weather():
    global _weather_cache, _weather_ts
    if time.time() - _weather_ts < 600:
        return _weather_cache
    try:
        url = f"https://wttr.in/{DEFAULT_CITY.replace(' ','+')}?format=j1"
        r   = _req.get(url, timeout=6)
        d   = r.json()["current_condition"][0]
        _weather_cache = {
            "temp":     d["temp_C"],
            "feels":    d["FeelsLikeC"],
            "humidity": d["humidity"],
            "wind":     d["windspeedKmph"],
            "desc":     d["weatherDesc"][0]["value"],
        }
        _weather_ts = time.time()
    except:
        pass
    return _weather_cache

threading.Thread(target=get_cached_weather, daemon=True).start()

# ── Tool router ───────────────────────────────────────────
def route_tool(name, args):
    r = handle_hermes_tool(name, args)
    if r.startswith("Unknown"): r = handle_feature_tool(name, args)
    if r.startswith("Unknown"): r = handle_pc_tool(name, args)
    return r

# ── Sentence splitter ─────────────────────────────────────
def split_sentences(text):
    parts = re.split(r'(?<=[.!?])\s+', text.strip())
    chunks, buf = [], ""
    for p in parts:
        buf = (buf + " " + p).strip() if buf else p
        if len(buf) >= 35:
            chunks.append(buf); buf = ""
    if buf: chunks.append(buf)
    return chunks or [text]

# ── Free TTS (pyttsx3 → WAV bytes) ───────────────────────
def text_to_wav(text):
    """Convert text to WAV bytes using pyttsx3. Returns bytes or None."""
    try:
        import pyttsx3, tempfile
        engine = pyttsx3.init()
        engine.setProperty("rate", 185)
        engine.setProperty("volume", 1.0)
        voices = engine.getProperty("voices")
        for v in voices:
            if any(n in v.name.lower() for n in ["david","mark","george","james"]):
                engine.setProperty("voice", v.id); break
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp.close()
        engine.save_to_file(text, tmp.name)
        engine.runAndWait()
        with open(tmp.name,"rb") as f: data = f.read()
        os.unlink(tmp.name)
        return data if len(data) > 100 else None
    except Exception as e:
        print(f"[TTS] pyttsx3 error: {e}")
        return None

# ── Main chat — streaming SSE ─────────────────────────────
def process_chat_stream(user_message, write_chunk, flush):
    """
    Streams the response as Server-Sent Events (SSE).
    Each event: data: {"type":"token","text":"..."}\n\n
    Final:       data: {"type":"done","full":"..."}\n\n
    """
    global history

    history.append({"role":"user","content":user_message})
    if len(history) > MAX_HISTORY*2:
        history = history[-MAX_HISTORY*2:]

    system   = get_system_prompt()
    messages = [{"role":"system","content":system}] + history

    full_text  = ""
    tool_used  = None

    def send(obj):
        write_chunk(f"data: {json.dumps(obj)}\n\n".encode())
        flush()

    try:
        # ── Step 1: Tool detection (non-streaming) ────────────────────────
        resp = groq_client.chat.completions.create(
            model=PRIMARY_MODEL,
            messages=messages,
            tools=ALL_TOOLS,
            tool_choice="auto",
            max_tokens=512,
            temperature=TEMPERATURE,
        )
        msg = resp.choices[0].message

        if msg.tool_calls:
            # Resolve tools
            tool_msgs = []
            for tc in msg.tool_calls:
                fn_name  = tc.function.name
                fn_args  = json.loads(tc.function.arguments)
                tool_used = fn_name
                send({"type":"tool","name":fn_name})
                result   = route_tool(fn_name, fn_args)
                tool_msgs.append({
                    "tool_call_id": tc.id,
                    "role":"tool","name":fn_name,
                    "content": str(result)
                })

            # Build messages with tool results
            asst_msg = {
                "role":"assistant","content":None,
                "tool_calls":[{
                    "id":tc.id,"type":"function",
                    "function":{"name":tc.function.name,"arguments":tc.function.arguments}
                } for tc in msg.tool_calls]
            }
            messages2 = messages + [asst_msg] + tool_msgs

            # Stream the final answer
            stream = groq_client.chat.completions.create(
                model=PRIMARY_MODEL,
                messages=messages2,
                max_tokens=MAX_TOKENS,
                temperature=TEMPERATURE,
                stream=True,
            )
        else:
            # No tools — stream directly
            stream = groq_client.chat.completions.create(
                model=PRIMARY_MODEL,
                messages=messages,
                max_tokens=MAX_TOKENS,
                temperature=TEMPERATURE,
                stream=True,
            )

        # ── Step 2: Stream tokens + emit sentence boundaries ──────────────
        buffer = ""
        for chunk in stream:
            delta = chunk.choices[0].delta.content or ""
            if not delta: continue
            full_text += delta
            buffer    += delta
            send({"type":"token","text":delta})

            # Emit sentence boundaries for client-side TTS
            while True:
                m = re.search(r'(?<=[.!?])\s', buffer)
                if m and m.start() >= 20:
                    sentence = buffer[:m.start()+1].strip()
                    buffer   = buffer[m.end():]
                    if sentence:
                        send({"type":"sentence","text":sentence})
                else:
                    break

        # Flush remaining
        if buffer.strip():
            send({"type":"sentence","text":buffer.strip()})

        send({"type":"done","full":full_text,"tool":tool_used})

        # Save
        history.append({"role":"assistant","content":full_text})
        save_message("user",      user_message)
        save_message("assistant", full_text)

    except Exception as e:
        # Try fallback model
        try:
            send({"type":"info","text":f"Switching to fallback model..."})
            resp2 = groq_client.chat.completions.create(
                model=FALLBACK_MODEL,
                messages=messages,
                max_tokens=MAX_TOKENS,
                stream=True,
            )
            for chunk in resp2:
                delta = chunk.choices[0].delta.content or ""
                if delta:
                    full_text += delta
                    send({"type":"token","text":delta})
            send({"type":"done","full":full_text,"tool":None})
            history.append({"role":"assistant","content":full_text})
            save_message("user", user_message)
            save_message("assistant", full_text)
        except Exception as e2:
            send({"type":"error","text":str(e2)})

# ── Stats ─────────────────────────────────────────────────
def get_stats():
    try:
        cpu  = psutil.cpu_percent(interval=0.2)
        mem  = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
    except:
        cpu=0; mem=None; disk=None

    skills, mem_facts = [], []
    try:
        from hermes import HERMES_DB
        conn = sqlite3.connect(str(HERMES_DB))
        c = conn.cursor()
        c.execute("SELECT name FROM skills ORDER BY use_count DESC LIMIT 10")
        skills = [r[0] for r in c.fetchall()]
        conn.close()
    except: pass
    try:
        from memory import MEMORY_DB_PATH
        conn = sqlite3.connect(MEMORY_DB_PATH)
        c = conn.cursor()
        c.execute("SELECT key, value FROM facts LIMIT 8")
        mem_facts = [{"key":r[0],"value":str(r[1])[:40]} for r in c.fetchall()]
        conn.close()
    except: pass

    return {
        "cpu":     round(cpu),
        "ram":     round(mem.percent) if mem else 0,
        "disk":    round(disk.percent) if disk else 0,
        "weather": get_cached_weather(),
        "skills":  skills,
        "memory":  mem_facts,
        "model":   PRIMARY_MODEL.split("/")[-1],
    }

# ── HTTP Handler ──────────────────────────────────────────
class JarvisHandler(BaseHTTPRequestHandler):

    def log_message(self, fmt, *args): pass

    def send_json(self, data, code=200):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type",   "application/json")
        self.send_header("Content-Length", len(body))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path, mime="text/html"):
        try:
            with open(path,"rb") as f: data = f.read()
            self.send_response(200)
            self.send_header("Content-Type",   mime)
            self.send_header("Content-Length", len(data))
            self.end_headers()
            self.wfile.write(data)
        except FileNotFoundError:
            self.send_response(404); self.end_headers()

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin",  "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path   = parsed.path
        params = urllib.parse.parse_qs(parsed.query)

        if path in ("/","index.html"):
            self.send_file(ROOT/"web"/"index.html")

        elif path == "/stats":
            self.send_json(get_stats())

        elif path == "/health":
            self.send_json({"status":"ok","agent":AGENT_NAME,"model":PRIMARY_MODEL})

        elif path == "/tts":
            # Free TTS endpoint
            text = params.get("text",[""])[0][:500]
            if not text:
                self.send_response(400); self.end_headers(); return
            wav = text_to_wav(text)
            if wav:
                self.send_response(200)
                self.send_header("Content-Type",   "audio/wav")
                self.send_header("Content-Length", len(wav))
                self._cors()
                self.end_headers()
                self.wfile.write(wav)
            else:
                self.send_response(503); self.end_headers()

        elif path.startswith("/web/"):
            fp = ROOT / path.lstrip("/")
            ext = fp.suffix.lower()
            mime_map = {
                ".html":"text/html",".css":"text/css",
                ".js":"application/javascript",".json":"application/json",
                ".png":"image/png",".jpg":"image/jpeg",
                ".ico":"image/x-icon",".svg":"image/svg+xml",
            }
            self.send_file(fp, mime_map.get(ext,"application/octet-stream"))

        else:
            self.send_response(302)
            self.send_header("Location","/"); self.end_headers()

    def do_POST(self):
        path   = urllib.parse.urlparse(self.path).path
        length = int(self.headers.get("Content-Length",0))
        raw    = self.rfile.read(length)

        if path == "/chat":
            try:
                body    = json.loads(raw)
                message = body.get("message","").strip()
                if not message:
                    self.send_json({"error":"Empty message"},400); return

                # SSE streaming response
                self.send_response(200)
                self.send_header("Content-Type",  "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection",    "keep-alive")
                self._cors()
                self.end_headers()

                def write_chunk(data):
                    try: self.wfile.write(data)
                    except: pass
                def flush():
                    try: self.wfile.flush()
                    except: pass

                process_chat_stream(message, write_chunk, flush)

            except json.JSONDecodeError:
                self.send_json({"error":"Invalid JSON"},400)
            except Exception as e:
                self.send_json({"error":str(e)},500)
        else:
            self.send_json({"error":"Not found"},404)

# ── Launch ────────────────────────────────────────────────
def run(host="0.0.0.0", port=8080):
    print(f"""
  ╔══════════════════════════════════════════════════╗
  ║   JARVIS v6.0 — Advanced Web Server              ║
  ║   Model  : {PRIMARY_MODEL.split('/')[-1][:38]:<38}║
  ║   URL    : http://localhost:{port}                  ║
  ╚══════════════════════════════════════════════════╝
""")
    server = HTTPServer((host,port), JarvisHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 JARVIS stopped.")
        server.server_close()

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8080)
    p.add_argument("--host",default="0.0.0.0")
    args = p.parse_args()
    run(args.host,args.port)
