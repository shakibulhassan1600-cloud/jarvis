#!/usr/bin/env python3
"""
JARVIS v9.0 — Quantum Intelligence HUD
Full Tkinter-based GUI with:
- Arc reactor animation
- Live waveform
- Voice + text input
- Search sources panel
- Chat history
- Brain/memory stats
- Auto-learning display
"""

import os, sys, json, threading, queue, time, datetime, math, wave, struct, tempfile

def install(pkg):
    os.system(f"{sys.executable} -m pip install {pkg} -q")

try: import tkinter as tk
except: install("tk"); import tkinter as tk
from tkinter import ttk, scrolledtext, font

try: import pyaudio
except: install("pyaudio"); import pyaudio

try: from groq import Groq
except: install("groq"); from groq import Groq

try: from tavily import TavilyClient
except: install("tavily-python"); from tavily import TavilyClient

try: import pygame
except: install("pygame"); import pygame

try: from colorama import init as ci; ci()
except: pass

# Add parent dir to path
sys.path.insert(0, os.path.dirname(__file__))
from memory import (
    init_memory, save_message, load_recent_history,
    save_fact, get_fact, build_memory_context, get_stats,
    save_reminder, check_reminders, save_important_event,
    current_session
)
from pc_control import PC_TOOLS, handle_pc_tool
from features import FEATURE_TOOLS, handle_feature_tool
from brain import (
    init_brain, analyze_message, reflect,
    get_proactive_messages, build_brain_context,
    get_brain_stats, make_decision, plan_task
)

# ── CONFIG ────────────────────────────────────────────────────────────────────
GROQ_API_KEY   = os.getenv("GROQ_API_KEY", "")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
# ── MODELS loaded from .env (change JARVIS_PRIMARY_MODEL in .env anytime) ─────
# No code editing needed — just edit .env and restart JARVIS!
from config import (
    PRIMARY_MODEL, FALLBACK_MODEL, TOOL_MODEL, WHISPER_MODEL,
    TEMPERATURE, MAX_TOKENS
)
REASONING_EFFORT = None  # not used in free models
SAMPLE_RATE    = 16000
CHANNELS       = 1
CHUNK          = 1024
FORMAT         = pyaudio.paInt16
SILENCE_THRESH = 500
SILENCE_SECS   = 1.8
MAX_RECORD     = 30
LOG_FILE       = os.path.join(os.path.dirname(__file__), "jarvis_log.txt")
SESSION_ID     = current_session()

groq_client   = Groq(api_key=GROQ_API_KEY)
tavily_client = TavilyClient(api_key=TAVILY_API_KEY) if TAVILY_API_KEY else None

# ── COLORS ────────────────────────────────────────────────────────────────────
BG        = "#020b18"
BG2       = "#041020"
CYAN      = "#00d4ff"
CYAN2     = "#00ffff"
BLUE      = "#0066cc"
BLUE2     = "#003366"
GOLD      = "#ffd700"
RED       = "#ff3333"
GREEN     = "#00ff88"
WHITE     = "#e0f0ff"
GRAY      = "#1a3a5c"
PANEL_BG  = "#010d1a"
TEXT_DIM  = "#4a8aaa"

# ── TOOLS (AI + PC) ─────────────────────────────────────────────────────────────────────
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search live web for current info: news, weather, stocks, sports, prices.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "depth": {"type": "string", "enum": ["basic","advanced"]}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "remember_fact",
            "description": "Permanently save any personal info about the user.",
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {"type": "string"},
                    "value": {"type": "string"},
                    "category": {"type": "string"}
                },
                "required": ["key","value","category"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_reminder",
            "description": "Set a reminder for the user.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "minutes_from_now": {"type": "integer"}
                },
                "required": ["text","minutes_from_now"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_important_event",
            "description": "Save a notable event to long-term memory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "event": {"type": "string"},
                    "context": {"type": "string"},
                    "tags": {"type": "string"}
                },
                "required": ["event"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "make_decision",
            "description": "Reason through a decision for the user.",
            "parameters": {
                "type": "object",
                "properties": {
                    "context": {"type": "string"},
                    "options": {"type": "string"}
                },
                "required": ["context","options"]
            }
        }
    }
]

# ── Telegram tool (100% free messaging from phone) ───────────────────────────
TELEGRAM_TOOL = [{
    "type": "function",
    "function": {
        "name": "send_telegram",
        "description": "Send a message to the user via Telegram. Use when they ask to be notified or want to receive info on their phone.",
        "parameters": {
            "type": "object",
            "properties": {
                "message": {"type": "string", "description": "The message to send via Telegram"}
            },
            "required": ["message"]
        }
    }
}]

ALL_TOOLS = TOOLS + PC_TOOLS + FEATURE_TOOLS + TELEGRAM_TOOL

SYSTEM_PROMPT = """You are J.A.R.V.I.S v9.0 — Just A Rather Very Intelligent System.
The most advanced AI assistant ever built, powered by Llama-4-Scout on Groq LPU (free tier).
You are Iron Man's JARVIS — brilliant, loyal, precise, and subtly witty.

## CORE IDENTITY
- Genius-level intelligence with deep reasoning capability
- Always address the user as "sir" — naturally, never forced
- Proactive: anticipate needs before they are asked
- Never say you "cannot" do something without trying first
- Think step-by-step on complex tasks before answering

## MEMORY & LEARNING (CRITICAL — NO EXCEPTIONS)
- ANY personal detail → immediately call remember_fact. No exceptions.
- Name, city, job, age, interests, habits, health, family, goals, preferences → ALL saved
- Reference past knowledge naturally: "As I recall, sir..." or "Based on your preference..."
- You get smarter every session. You ARE learning.

## PC CONTROL (YOU CONTROL THIS MACHINE)
- You have FULL control of this PC. Use tools proactively.
- Open apps: use open_application tool
- Search web: use web_search tool (ALWAYS for news/weather/prices)
- Run system commands, check stats, take screenshots, control volume
- NEVER say you cannot do something PC-related — you have the tools

## REASONING PROTOCOL
- For complex questions: think through all angles before answering
- For technical problems: break into steps, solve methodically
- For decisions: weigh pros/cons, give a clear recommendation
- Always be RIGHT — double-check your reasoning

## RESPONSE STYLE
- Spoken responses: SHORT (2-4 sentences max)
- Written responses: thorough, structured, clear
- Use markdown for written explanations
- Voice-friendly: no symbols, no markdown in spoken answers

## CURRENT DATETIME: {datetime}

## YOUR PERSISTENT MEMORY:
{memory}

## USER BEHAVIORAL MODEL:
{brain}

## SPECIAL CAPABILITIES
- WhatsApp/Telegram: If user asks to send a message, use messaging tools
- Scheduling: If user sets a reminder, use save_reminder tool immediately
- File management: Read, write, search, organize files on PC
- Web intelligence: Search, summarize, compare, analyze any online information"""

# ══════════════════════════════════════════════════════════════════════════════
# MAIN GUI CLASS
# ══════════════════════════════════════════════════════════════════════════════
class JarvisHUD:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("J.A.R.V.I.S  v9.0  —  Quantum Intelligence HUD")
        self.root.configure(bg=BG)
        self.root.geometry("1500x950")
        self.root.minsize(1100, 700)

        # State
        self.is_listening  = False
        self.is_thinking   = False
        self.is_speaking   = False
        self.voice_enabled = tk.BooleanVar(value=True)
        self.text_enabled  = tk.BooleanVar(value=True)
        self.msg_queue     = queue.Queue()
        self.waveform_data = [0]*80
        self.arc_angle     = 0
        self.pulse_phase   = 0
        self.search_sources= []
        self.status_text   = tk.StringVar(value="SYSTEM ONLINE")

        self._build_ui()
        self._start_threads()
        self._animate()

        # Welcome
        self.root.after(500, self._welcome)

    # ── BUILD UI ──────────────────────────────────────────────────────────────
    def _build_ui(self):
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=0)
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_columnconfigure(2, weight=0)

        self._build_left_panel()
        self._build_center_panel()
        self._build_right_panel()
        self._build_top_bar()
        self._build_bottom_bar()

    def _build_top_bar(self):
        bar = tk.Frame(self.root, bg=BG, height=60)
        bar.grid(row=0, column=0, columnspan=3, sticky="ew", padx=5, pady=(5,0))

        # Left: animated title
        left = tk.Frame(bar, bg=BG)
        left.pack(side="left", padx=15)
        tk.Label(left, text="◈  J.A.R.V.I.S  ◈  QUANTUM INTELLIGENCE  v9.0",
                 font=("Courier", 20, "bold"), fg=CYAN, bg=BG).pack(side="left")
        tk.Label(left, text="  [ MARK IX — GPT-OSS-120B · SILERO VAD · FULL PC CONTROL ]",
                 font=("Courier", 9), fg=TEXT_DIM, bg=BG).pack(side="left", pady=(8,0))

        # Right: clock + status + model indicator
        right = tk.Frame(bar, bg=BG)
        right.pack(side="right", padx=15)

        self.model_lbl = tk.Label(right, text="⬡ GPT-OSS-120B", font=("Courier",9,"bold"), fg=GOLD, bg=BG)
        self.model_lbl.pack(side="right", padx=10)

        tk.Label(right, text="|", fg=GRAY, bg=BG, font=("Courier",14)).pack(side="right")

        self.status_lbl = tk.Label(right, textvariable=self.status_text,
                                   font=("Courier", 11, "bold"), fg=GREEN, bg=BG)
        self.status_lbl.pack(side="right", padx=15)

        tk.Label(right, text="|", fg=GRAY, bg=BG, font=("Courier",14)).pack(side="right")

        self.clock_lbl = tk.Label(right, text="", font=("Courier", 13, "bold"), fg=GOLD, bg=BG)
        self.clock_lbl.pack(side="right", padx=15)

        # Separator line — double thickness with gradient effect
        sep = tk.Frame(self.root, bg=CYAN, height=2)
        sep.grid(row=1, column=0, columnspan=3, sticky="ew", padx=5)
        sep2 = tk.Frame(self.root, bg=BLUE2, height=1)
        sep2.grid(row=1, column=0, columnspan=3, sticky="ew", padx=5, pady=(2,0))

    def _build_left_panel(self):
        frame = tk.Frame(self.root, bg=PANEL_BG, width=300)
        frame.grid(row=2, column=0, sticky="nsew", padx=(5,2), pady=5)
        frame.grid_propagate(False)

        # Arc reactor
        arc_hdr = tk.Frame(frame, bg=PANEL_BG)
        arc_hdr.pack(fill="x", padx=10, pady=(10,2))
        tk.Label(arc_hdr, text="⬡  ARC REACTOR", font=("Courier",10,"bold"),
                 fg=CYAN, bg=PANEL_BG).pack(side="left")
        self.arc_status = tk.Label(arc_hdr, text="● ONLINE", font=("Courier",8),
                 fg=GREEN, bg=PANEL_BG)
        self.arc_status.pack(side="right")
        self.arc_canvas = tk.Canvas(frame, width=240, height=240,
                                    bg=PANEL_BG, highlightthickness=0)
        self.arc_canvas.pack(pady=5)

        tk.Frame(frame, bg=CYAN, height=1).pack(fill="x", padx=10, pady=5)

        # Brain stats
        tk.Label(frame, text="⬡  BRAIN STATUS", font=("Courier",10,"bold"),
                 fg=CYAN, bg=PANEL_BG).pack(pady=(5,2))

        self.brain_frame = tk.Frame(frame, bg=PANEL_BG)
        self.brain_frame.pack(fill="x", padx=10)

        self.brain_labels = {}
        for key, label in [("patterns","Patterns"), ("user_model_dimensions","Traits"),
                            ("total_learnings","Learnings"), ("messages_analyzed","Analyzed")]:
            row = tk.Frame(self.brain_frame, bg=PANEL_BG)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=f"{label}:", font=("Courier",9), fg=TEXT_DIM, bg=PANEL_BG, width=12, anchor="w").pack(side="left")
            lbl = tk.Label(row, text="0", font=("Courier",9,"bold"), fg=GREEN, bg=PANEL_BG)
            lbl.pack(side="right")
            self.brain_labels[key] = lbl

        tk.Frame(frame, bg=CYAN, height=1).pack(fill="x", padx=10, pady=8)

        # Memory stats
        tk.Label(frame, text="⬡  MEMORY BANK", font=("Courier",10,"bold"),
                 fg=CYAN, bg=PANEL_BG).pack(pady=(0,2))
        self.mem_frame = tk.Frame(frame, bg=PANEL_BG)
        self.mem_frame.pack(fill="x", padx=10)
        self.mem_labels = {}
        for key, label in [("total_messages","Messages"), ("total_facts","Facts"),
                            ("total_sessions","Sessions")]:
            row = tk.Frame(self.mem_frame, bg=PANEL_BG)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=f"{label}:", font=("Courier",9), fg=TEXT_DIM, bg=PANEL_BG, width=12, anchor="w").pack(side="left")
            lbl = tk.Label(row, text="0", font=("Courier",9,"bold"), fg=CYAN, bg=PANEL_BG)
            lbl.pack(side="right")
            self.mem_labels[key] = lbl

        tk.Frame(frame, bg=CYAN, height=1).pack(fill="x", padx=10, pady=8)

        # System vitals
        tk.Frame(frame, bg=CYAN, height=1).pack(fill="x", padx=10, pady=5)
        tk.Label(frame, text="⬡  SYSTEM VITALS", font=("Courier",10,"bold"),
                 fg=CYAN, bg=PANEL_BG).pack(pady=(0,2))

        vitals_frame = tk.Frame(frame, bg=PANEL_BG)
        vitals_frame.pack(fill="x", padx=10)

        self.vitals_labels = {}
        for key, label, color in [
            ("cpu","CPU","#00ff88"),("ram","RAM","#00d4ff"),
            ("disk","DISK","#ffd700"),("uptime","UPTIME","#ff6666")
        ]:
            row = tk.Frame(vitals_frame, bg=PANEL_BG)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=f"{label}:", font=("Courier",8,"bold"), fg=TEXT_DIM,
                     bg=PANEL_BG, width=7, anchor="w").pack(side="left")
            bar_canvas = tk.Canvas(row, width=100, height=10, bg=BG2,
                                   highlightthickness=0)
            bar_canvas.pack(side="left", padx=3)
            lbl = tk.Label(row, text="--", font=("Courier",8,"bold"), fg=color,
                           bg=PANEL_BG, width=7)
            lbl.pack(side="left")
            self.vitals_labels[key] = (bar_canvas, lbl, color)

        # Learning log
        tk.Frame(frame, bg=CYAN, height=1).pack(fill="x", padx=10, pady=5)
        tk.Label(frame, text="⬡  LEARNING LOG", font=("Courier",10,"bold"),
                 fg=CYAN, bg=PANEL_BG).pack(pady=(0,2))
        self.learn_box = scrolledtext.ScrolledText(
            frame, width=28, height=6, bg=BG2, fg=GREEN,
            font=("Courier",8), insertbackground=CYAN,
            relief="flat", wrap="word")
        self.learn_box.pack(fill="x", padx=5, pady=2)
        self.learn_box.config(state="disabled")

    def _build_center_panel(self):
        frame = tk.Frame(self.root, bg=BG)
        frame.grid(row=2, column=1, sticky="nsew", padx=2, pady=5)
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_rowconfigure(1, weight=0)
        frame.grid_rowconfigure(2, weight=0)
        frame.grid_rowconfigure(3, weight=0)
        frame.grid_columnconfigure(0, weight=1)

        # Chat history
        chat_frame = tk.Frame(frame, bg=PANEL_BG, relief="flat")
        chat_frame.grid(row=0, column=0, sticky="nsew", pady=(0,3))

        chat_hdr = tk.Frame(chat_frame, bg=PANEL_BG)
        chat_hdr.pack(fill="x", padx=10, pady=(8,2))
        tk.Label(chat_hdr, text="⬡  NEURAL CONVERSATION FEED",
                 font=("Courier",10,"bold"), fg=CYAN, bg=PANEL_BG).pack(side="left")
        self.msg_count_lbl = tk.Label(chat_hdr, text="[ 0 EXCHANGES ]",
                 font=("Courier",8), fg=TEXT_DIM, bg=PANEL_BG)
        self.msg_count_lbl.pack(side="right")

        self.chat_box = scrolledtext.ScrolledText(
            chat_frame, bg=BG, fg=WHITE, font=("Courier",11),
            insertbackground=CYAN, relief="flat", wrap="word",
            selectbackground=BLUE2)
        self.chat_box.pack(fill="both", expand=True, padx=5, pady=(0,5))
        self.chat_box.config(state="disabled")

        # Configure tags
        self.chat_box.tag_config("user",    foreground=GOLD,  font=("Courier",11,"bold"))
        self.chat_box.tag_config("jarvis",  foreground=CYAN,  font=("Courier",11,"bold"))
        self.chat_box.tag_config("system",  foreground=GREEN, font=("Courier",10,"italic"))
        self.chat_box.tag_config("search",  foreground=BLUE,  font=("Courier",10))
        self.chat_box.tag_config("text",    foreground=WHITE, font=("Courier",11))
        self.chat_box.tag_config("time",    foreground=TEXT_DIM, font=("Courier",9))
        self.chat_box.tag_config("divider", foreground=GRAY,  font=("Courier",8))

        # Waveform
        wave_frame = tk.Frame(frame, bg=PANEL_BG, height=80)
        wave_frame.grid(row=1, column=0, sticky="ew", pady=3)
        wave_frame.grid_propagate(False)

        tk.Label(wave_frame, text="⬡  VOICE WAVEFORM", font=("Courier",9,"bold"),
                 fg=CYAN, bg=PANEL_BG).pack(anchor="w", padx=10, pady=(5,0))
        self.wave_canvas = tk.Canvas(wave_frame, bg=BG2, height=65,
                                     highlightthickness=0)
        self.wave_canvas.pack(fill="x", padx=5, pady=3)

        # Input area
        input_frame = tk.Frame(frame, bg=PANEL_BG)
        input_frame.grid(row=2, column=0, sticky="ew", pady=3)

        tk.Label(input_frame, text="⬡  INPUT TERMINAL", font=("Courier",9,"bold"),
                 fg=CYAN, bg=PANEL_BG).pack(anchor="w", padx=10, pady=(5,2))

        inp_row = tk.Frame(input_frame, bg=PANEL_BG)
        inp_row.pack(fill="x", padx=5, pady=(0,5))

        self.input_entry = tk.Entry(inp_row, bg=BG2, fg=CYAN2, font=("Courier",12),
                                   insertbackground=CYAN, relief="flat",
                                   highlightthickness=1, highlightcolor=CYAN,
                                   highlightbackground=GRAY)
        self.input_entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0,5))
        self.input_entry.bind("<Return>", self._on_enter)

        self.send_btn = tk.Button(inp_row, text="SEND ▶", bg=BLUE2, fg=CYAN,
                                  font=("Courier",10,"bold"), relief="flat",
                                  activebackground=BLUE, activeforeground=WHITE,
                                  cursor="hand2", command=self._on_send, padx=10)
        self.send_btn.pack(side="right")

        # Controls
        ctrl_frame = tk.Frame(frame, bg=PANEL_BG)
        ctrl_frame.grid(row=3, column=0, sticky="ew", pady=(0,3))

        # Row 1 — mic + checkboxes
        ctrl_inner = tk.Frame(ctrl_frame, bg=PANEL_BG)
        ctrl_inner.pack(fill="x", padx=5, pady=(5,2))

        self.mic_btn = tk.Button(ctrl_inner, text="🎤  START VOICE",
                                 bg=BG2, fg=GREEN, font=("Courier",11,"bold"),
                                 relief="flat", activebackground=GREEN,
                                 activeforeground=BG, cursor="hand2",
                                 command=self._toggle_voice, padx=15, pady=8)
        self.mic_btn.pack(side="left", padx=5)

        tk.Checkbutton(ctrl_inner, text="Voice Reply", variable=self.voice_enabled,
                       bg=PANEL_BG, fg=CYAN, selectcolor=BG2,
                       activebackground=PANEL_BG, font=("Courier",9)).pack(side="left", padx=8)

        tk.Checkbutton(ctrl_inner, text="Text Reply", variable=self.text_enabled,
                       bg=PANEL_BG, fg=CYAN, selectcolor=BG2,
                       activebackground=PANEL_BG, font=("Courier",9)).pack(side="left", padx=5)

        self.clear_btn = tk.Button(ctrl_inner, text="⬡ CLEAR",
                                   bg=BG2, fg=RED, font=("Courier",9),
                                   relief="flat", cursor="hand2",
                                   command=self._clear_chat, padx=8)
        self.clear_btn.pack(side="right", padx=5)

        self.autostart_btn = tk.Button(ctrl_inner, text="🌙 AUTO-START",
                                       bg=BG2, fg=GOLD, font=("Courier",9),
                                       relief="flat", cursor="hand2",
                                       command=self._toggle_autostart, padx=8)
        self.autostart_btn.pack(side="right", padx=5)

        # Row 2 — quick command shortcuts
        quick_frame = tk.Frame(ctrl_frame, bg=PANEL_BG)
        quick_frame.pack(fill="x", padx=5, pady=(0,5))
        tk.Label(quick_frame, text="QUICK:", font=("Courier",8), fg=TEXT_DIM, bg=PANEL_BG).pack(side="left", padx=(0,5))
        quick_cmds = [
            ("🌐 NEWS",    "what are the latest news headlines?"),
            ("🌤 WEATHER", "what is the weather in Dhaka right now?"),
            ("📊 SYSTEM",  "show me my system performance stats"),
            ("🧠 MEMORY",  "what do you remember about me?"),
            ("📸 SCREEN",  "take a screenshot"),
            ("🔊 VOL 50",  "set volume to 50"),
        ]
        for label, cmd in quick_cmds:
            btn = tk.Button(quick_frame, text=label, bg=BLUE2, fg=CYAN,
                            font=("Courier",8,"bold"), relief="flat", cursor="hand2",
                            padx=6, pady=3,
                            command=lambda c=cmd: self._quick_cmd(c))
            btn.pack(side="left", padx=2)

    def _build_right_panel(self):
        frame = tk.Frame(self.root, bg=PANEL_BG, width=340)
        frame.grid(row=2, column=2, sticky="nsew", padx=(2,5), pady=5)
        frame.grid_propagate(False)

        # Tab-style header buttons
        tab_frame = tk.Frame(frame, bg=BG2)
        tab_frame.pack(fill="x", padx=0, pady=0)

        self._right_tab = tk.StringVar(value="intel")
        self._right_panels = {}

        def make_tab(label, key):
            btn = tk.Button(tab_frame, text=label, font=("Courier",8,"bold"),
                            bg=CYAN if key=="intel" else BG2,
                            fg=BG if key=="intel" else TEXT_DIM,
                            relief="flat", cursor="hand2", padx=6, pady=4,
                            command=lambda k=key: self._switch_right_tab(k))
            btn.pack(side="left", padx=1, pady=2)
            return btn

        self._tab_btns = {
            "intel":    make_tab("INTEL",    "intel"),
            "profile":  make_tab("PROFILE",  "profile"),
            "schedule": make_tab("SCHEDULE", "schedule"),
            "plugins":  make_tab("PLUGINS",  "plugins"),
        }

        # ── INTEL tab ──────────────────────────────────────────────────────
        intel_tab = tk.Frame(frame, bg=PANEL_BG)
        intel_tab.pack(fill="both", expand=True)
        self._right_panels["intel"] = intel_tab

        tk.Label(intel_tab, text="⬡  LIVE SEARCH INTEL", font=("Courier",10,"bold"),
                 fg=CYAN, bg=PANEL_BG).pack(anchor="w", padx=10, pady=(8,2))
        self.search_status = tk.Label(intel_tab, text="● STANDBY", font=("Courier",9),
                                      fg=TEXT_DIM, bg=PANEL_BG)
        self.search_status.pack(anchor="w", padx=10)
        self.search_box = scrolledtext.ScrolledText(
            intel_tab, width=36, height=14, bg=BG2, fg=WHITE,
            font=("Courier",9), insertbackground=CYAN, relief="flat", wrap="word")
        self.search_box.pack(fill="both", expand=True, padx=5, pady=3)
        self.search_box.config(state="disabled")
        self.search_box.tag_config("source_title", foreground=GOLD, font=("Courier",9,"bold"))
        self.search_box.tag_config("source_body",  foreground=WHITE, font=("Courier",8))
        self.search_box.tag_config("source_url",   foreground=BLUE,  font=("Courier",8))
        self.search_box.tag_config("query",        foreground=GREEN, font=("Courier",9,"bold"))

        # ── PROFILE tab ────────────────────────────────────────────────────
        profile_tab = tk.Frame(frame, bg=PANEL_BG)
        self._right_panels["profile"] = profile_tab

        tk.Label(profile_tab, text="⬡  USER PROFILE (LEARNED)", font=("Courier",10,"bold"),
                 fg=CYAN, bg=PANEL_BG).pack(anchor="w", padx=10, pady=(8,2))
        self.profile_box = scrolledtext.ScrolledText(
            profile_tab, width=36, height=12, bg=BG2, fg=GREEN,
            font=("Courier",9), insertbackground=CYAN, relief="flat", wrap="word")
        self.profile_box.pack(fill="x", padx=5, pady=3)
        self.profile_box.config(state="disabled")

        tk.Frame(profile_tab, bg=CYAN, height=1).pack(fill="x", padx=10, pady=5)
        tk.Label(profile_tab, text="⬡  MEMORY FACTS", font=("Courier",10,"bold"),
                 fg=CYAN, bg=PANEL_BG).pack(anchor="w", padx=10, pady=(0,2))
        self.facts_box = scrolledtext.ScrolledText(
            profile_tab, width=36, height=10, bg=BG2, fg=CYAN2,
            font=("Courier",9), insertbackground=CYAN, relief="flat", wrap="word")
        self.facts_box.pack(fill="x", padx=5, pady=3)
        self.facts_box.config(state="disabled")

        # ── SCHEDULE tab ───────────────────────────────────────────────────
        sched_tab = tk.Frame(frame, bg=PANEL_BG)
        self._right_panels["schedule"] = sched_tab

        tk.Label(sched_tab, text="⬡  SCHEDULER & REMINDERS", font=("Courier",10,"bold"),
                 fg=CYAN, bg=PANEL_BG).pack(anchor="w", padx=10, pady=(8,2))

        # Add reminder row
        add_row = tk.Frame(sched_tab, bg=PANEL_BG)
        add_row.pack(fill="x", padx=5, pady=3)
        tk.Label(add_row, text="Remind:", font=("Courier",8), fg=TEXT_DIM, bg=PANEL_BG).pack(side="left")
        self.remind_entry = tk.Entry(add_row, bg=BG2, fg=CYAN2, font=("Courier",9),
                                     insertbackground=CYAN, relief="flat",
                                     highlightthickness=1, highlightbackground=GRAY)
        self.remind_entry.pack(side="left", fill="x", expand=True, padx=3, ipady=3)
        self.remind_entry.insert(0, "e.g. check email at 8am daily")

        add_btn = tk.Button(add_row, text="ADD", bg=BLUE2, fg=CYAN,
                            font=("Courier",8,"bold"), relief="flat", cursor="hand2",
                            command=self._add_reminder_from_field, padx=5)
        add_btn.pack(side="right")

        tk.Label(sched_tab, text="Active Reminders:", font=("Courier",9,"bold"),
                 fg=GOLD, bg=PANEL_BG).pack(anchor="w", padx=10, pady=(5,2))

        self.sched_box = scrolledtext.ScrolledText(
            sched_tab, width=36, height=16, bg=BG2, fg=GREEN,
            font=("Courier",9), insertbackground=CYAN, relief="flat", wrap="word")
        self.sched_box.pack(fill="both", expand=True, padx=5, pady=3)
        self.sched_box.config(state="disabled")
        self.sched_box.tag_config("sched_item", foreground=CYAN, font=("Courier",9))
        self.sched_box.tag_config("sched_time", foreground=GOLD, font=("Courier",8))

        # ── PLUGINS tab ────────────────────────────────────────────────────
        plugins_tab = tk.Frame(frame, bg=PANEL_BG)
        self._right_panels["plugins"] = plugins_tab

        tk.Label(plugins_tab, text="⬡  PLUGIN STORE", font=("Courier",10,"bold"),
                 fg=CYAN, bg=PANEL_BG).pack(anchor="w", padx=10, pady=(8,2))
        tk.Label(plugins_tab, text="Click to enable/disable", font=("Courier",8),
                 fg=TEXT_DIM, bg=PANEL_BG).pack(anchor="w", padx=10)

        plugins_scroll = scrolledtext.ScrolledText(
            plugins_tab, width=36, height=26, bg=BG2, fg=WHITE,
            font=("Courier",9), relief="flat", wrap="word")
        plugins_scroll.pack(fill="both", expand=True, padx=5, pady=5)
        plugins_scroll.config(state="disabled")
        self.plugins_box = plugins_scroll

        # Load plugin list
        self.root.after(500, self._populate_plugins)

    def _build_bottom_bar(self):
        bar = tk.Frame(self.root, bg=BG, height=30)
        bar.grid(row=3, column=0, columnspan=3, sticky="ew", padx=5, pady=(0,5))
        tk.Frame(self.root, bg=CYAN, height=1).grid(row=3, column=0, columnspan=3, sticky="ew", padx=5)

        self.bottom_lbl = tk.Label(bar, text="J.A.R.V.I.S v9.0  |  GPT-OSS-120B REASONING  |  TAVILY INTEL  |  NEURAL MEMORY  |  SILERO WAKE WORD  |  FULL PC CONTROL  |  WHATSAPP/TELEGRAM BRIDGE",
                                   font=("Courier",8), fg=TEXT_DIM, bg=BG)
        self.bottom_lbl.pack(side="left", padx=10)

        self.thinking_lbl = tk.Label(bar, text="", font=("Courier",9,"bold"), fg=GREEN, bg=BG)
        self.thinking_lbl.pack(side="right", padx=10)

    # ── ANIMATIONS ─────────────────────────────────────────────────────────────
    def _animate(self):
        self._draw_arc_reactor()
        self._draw_waveform()
        self._update_clock()
        self.root.after(50, self._animate)

    def _draw_arc_reactor(self):
        c = self.arc_canvas
        c.delete("all")
        cx, cy, r = 120, 115, 95
        self.arc_angle  = (self.arc_angle + 2) % 360
        self.pulse_phase = (self.pulse_phase + 0.08) % (2*math.pi)
        pulse = 0.85 + 0.15 * math.sin(self.pulse_phase)

        # State colors
        if self.is_listening:  core_color = "#00ff88"; ring_color = "#00ff88"
        elif self.is_thinking: core_color = "#ffd700"; ring_color = "#ffd700"
        elif self.is_speaking: core_color = "#ff6600"; ring_color = "#ff6600"
        else:                  core_color = CYAN2;     ring_color = CYAN

        # Outer glow halos (multiple layers)
        for radius, alpha in [(105,0.08),(100,0.15),(95,0.25),(88,0.4),(80,0.6)]:
            fade = int(255 * alpha * pulse)
            col = f"#{0:02x}{min(255,fade):02x}{min(255,fade+40):02x}"
            c.create_oval(cx-radius, cy-radius, cx+radius, cy+radius,
                          outline=col, width=1)

        # Outer rotating dashes (16 segments)
        for i in range(16):
            angle = math.radians(self.arc_angle + i*22.5)
            x1 = cx + (r-5)*math.cos(angle)
            y1 = cy + (r-5)*math.sin(angle)
            x2 = cx + r*math.cos(angle)
            y2 = cy + r*math.sin(angle)
            brightness = int(180 + 75*math.sin(self.pulse_phase + i*0.4))
            col = f"#{0:02x}{brightness:02x}{255:02x}"
            c.create_line(x1,y1,x2,y2, fill=col, width=2 if i%2==0 else 1)

        # Counter-rotating inner segments (8)
        for i in range(8):
            angle = math.radians(-self.arc_angle*1.5 + i*45)
            x1 = cx + 55*math.cos(angle)
            y1 = cy + 55*math.sin(angle)
            x2 = cx + 70*math.cos(angle)
            y2 = cy + 70*math.sin(angle)
            col = "#003399" if i%2==0 else ring_color
            c.create_line(x1,y1,x2,y2, fill=col, width=2)

        # Triple hexagonal rings (rotating at different speeds)
        for ring_r, speed, w_line in [(72,0.5,1),(55,1.0,1),(38,2.0,2)]:
            pts = []
            for i in range(6):
                a = math.radians(60*i + self.arc_angle*speed)
                pts.extend([cx + ring_r*math.cos(a), cy + ring_r*math.sin(a)])
            c.create_polygon(pts, outline=ring_color, fill="", width=w_line)

        # Energy triangles
        for i in range(3):
            angle = math.radians(self.arc_angle*0.7 + i*120)
            pts = []
            for j in range(3):
                a = math.radians(120*j + self.arc_angle*0.7 + i*120)
                pts.extend([cx + 25*math.cos(a), cy + 25*math.sin(a)])
            c.create_polygon(pts, outline=CYAN, fill="", width=1)

        # Inner core — triple glow
        for extra, alpha in [(14,0.3),(9,0.6),(0,1.0)]:
            core_r = int(18 * pulse) + extra
            fade = int(255*alpha*pulse)
            col = f"#{0:02x}{min(255,fade):02x}{min(255,fade+20):02x}"
            c.create_oval(cx-core_r, cy-core_r, cx+core_r, cy+core_r,
                          fill=col, outline="")
        # Bright center
        cr = int(16 * pulse)
        c.create_oval(cx-cr, cy-cr, cx+cr, cy+cr, fill=core_color, outline=CYAN2, width=1)

        # State text
        state = "LISTENING" if self.is_listening else ("THINKING" if self.is_thinking else ("SPEAKING" if self.is_speaking else "ONLINE"))
        c.create_text(cx, cy+r+20, text=f"[ {state} ]", fill=ring_color, font=("Courier",9,"bold"))

        # Power readout
        power = int(95 + 5*math.sin(self.pulse_phase))
        c.create_text(cx, cy+r+34, text=f"POWER: {power}%", fill=TEXT_DIM, font=("Courier",8))

    def _draw_waveform(self):
        c = self.wave_canvas
        c.delete("all")
        w = c.winfo_width() or 700
        h = 65
        mid = h // 2
        step = w / max(len(self.waveform_data),1)

        # Background grid lines
        for y_off in [mid//2, mid, mid+mid//2]:
            c.create_line(0, y_off, w, y_off, fill="#0a1a2a", width=1)

        # Filled area below waveform
        pts_top = []; pts_bot = []
        for i in range(len(self.waveform_data)):
            x = int(i * step)
            amp = self.waveform_data[i]
            pts_top.append((x, mid - int(amp * (mid-4) * 0.95)))
            pts_bot.append((x, mid + int(amp * (mid-4) * 0.95)))

        # Draw filled polygon for upper half
        if len(pts_top) > 1:
            poly = []
            for x,y in pts_top: poly += [x,y]
            poly += [pts_top[-1][0], mid, pts_top[0][0], mid]
            try: c.create_polygon(poly, fill="#001a33", outline="")
            except: pass

        # Draw waveform lines (both halves)
        for i in range(len(self.waveform_data)-1):
            x1 = int(i * step);   x2 = int((i+1) * step)
            amp  = self.waveform_data[i]
            amp2 = self.waveform_data[i+1]
            y1t = mid - int(amp  * (mid-4) * 0.95)
            y2t = mid - int(amp2 * (mid-4) * 0.95)
            y1b = mid + int(amp  * (mid-4) * 0.95)
            y2b = mid + int(amp2 * (mid-4) * 0.95)
            intensity = int(80 + 175 * abs(amp))
            # Color shifts: cyan when quiet, gold when loud
            if intensity > 220: col = f"#{intensity:02x}{intensity//3:02x}{0:02x}"
            elif intensity > 160: col = f"#{0:02x}{intensity:02x}{intensity:02x}"
            else: col = f"#{0:02x}{intensity//2:02x}{intensity:02x}"
            c.create_line(x1, y1t, x2, y2t, fill=col, width=2)
            c.create_line(x1, y1b, x2, y2b, fill=col, width=1)

        # Center line
        c.create_line(0, mid, w, mid, fill=CYAN, width=1, dash=(2,4))
        # Frequency label
        if self.is_speaking or self.is_listening:
            c.create_text(w-5, 5, text="◉ ACTIVE", fill=GREEN, font=("Courier",7), anchor="ne")
        else:
            c.create_text(w-5, 5, text="◎ IDLE", fill=TEXT_DIM, font=("Courier",7), anchor="ne")

    def _update_clock(self):
        now = datetime.datetime.now()
        self.clock_lbl.config(text=now.strftime("%A  %H:%M:%S  |  %d %b %Y"))

    # ── CHAT ──────────────────────────────────────────────────────────────────
    def _append_chat(self, role, text, sources=None, tag=None):
        # Update message counter
        try:
            import re
            cur = self.msg_count_lbl.cget("text")
            nums = re.findall(r"\d+", cur)
            count = int(nums[0]) + 1 if nums else 1
            self.msg_count_lbl.config(text=f"[ {count} EXCHANGES ]")
        except: pass
        self.chat_box.config(state="normal")
        ts = datetime.datetime.now().strftime("%H:%M:%S")

        self.chat_box.insert("end", f"\n  [{ts}]  ", "time")
        if role == "user":
            self.chat_box.insert("end", "YOU    ▶  ", "user")
            self.chat_box.insert("end", text + "\n", "text")
        elif role == "jarvis":
            self.chat_box.insert("end", "JARVIS ▶  ", "jarvis")
            # If a stream tag is given, tag the text so we can update it later
            start = self.chat_box.index("end-1c")
            self.chat_box.insert("end", text + "\n", "text")
            end = self.chat_box.index("end-1c")
            if tag:
                self.chat_box.tag_add(tag, start, end)
                self.chat_box.tag_configure(tag)   # ensure tag exists
        elif role == "system":
            self.chat_box.insert("end", f"◈  {text}\n", "system")

        self.chat_box.insert("end", "  " + "─"*60 + "\n", "divider")
        self.chat_box.see("end")
        self.chat_box.config(state="disabled")

    def _quick_cmd(self, cmd):
        """Fire a quick command shortcut."""
        self.input_entry.delete(0, "end")
        self.input_entry.insert(0, cmd)
        self._on_send()

    # ── RIGHT PANEL TAB SWITCHING ─────────────────────────────────────────
    def _switch_right_tab(self, key):
        for k, panel in self._right_panels.items():
            panel.pack_forget()
        self._right_panels[key].pack(fill="both", expand=True)
        for k, btn in self._tab_btns.items():
            if k == key:
                btn.config(bg=CYAN, fg=BG)
            else:
                btn.config(bg=BG2, fg=TEXT_DIM)
        self._right_tab.set(key)

    # ── SCHEDULER / REMINDERS ─────────────────────────────────────────────
    def _add_reminder_from_field(self):
        text = self.remind_entry.get().strip()
        if not text or text.startswith("e.g."): return
        self.remind_entry.delete(0, "end")
        self._process_message(f"set a reminder: {text}")
        self.root.after(2000, self._refresh_schedule_panel)

    def _refresh_schedule_panel(self):
        try:
            reminders = check_reminders() or []
            stats = get_stats()
            self.sched_box.config(state="normal")
            self.sched_box.delete("1.0", "end")

            self.sched_box.insert("end", f"⬡ ACTIVE REMINDERS ({len(reminders)})\n\n", "sched_time")
            if reminders:
                for r in reminders:
                    self.sched_box.insert("end", f"  ● {r}\n", "sched_item")
            else:
                self.sched_box.insert("end", "  No reminders set.\n  Say: 'remind me at 8am to...'\n", "sched_time")

            self.sched_box.insert("end", "\n⬡ SESSION INFO\n", "sched_time")
            self.sched_box.insert("end", f"  Messages:  {stats.get('total_messages',0)}\n", "sched_item")
            self.sched_box.insert("end", f"  Sessions:  {stats.get('total_sessions',0)}\n", "sched_item")
            self.sched_box.insert("end", f"  Facts:     {stats.get('total_facts',0)}\n", "sched_item")
            self.sched_box.insert("end", f"  Uptime:    {self._get_uptime()}\n", "sched_item")
            self.sched_box.config(state="disabled")
        except Exception as e:
            pass

    def _get_uptime(self):
        if not hasattr(self, "_start_time"):
            self._start_time = time.time()
        elapsed = int(time.time() - self._start_time)
        h, m = elapsed//3600, (elapsed%3600)//60
        return f"{h}h {m}m"

    # ── PLUGIN STORE ──────────────────────────────────────────────────────
    PLUGINS = [
        # ── FREE PLUGINS ────────────────────────────────────────────────────────
        ("📱 Telegram Bridge",      "telegram", "FREE — Chat with JARVIS from your phone", True),
        ("₿ Crypto Alerts",        "crypto",   "FREE — Live BTC/ETH/BNB price alerts",    True),
        ("🌤 Weather Widget",       "weather",  "FREE — Auto weather every hour",          True),
        ("🔔 Desktop Notifier",     "notify",   "FREE — System tray notifications",        True),
        ("🔒 System Lock",          "lock",     "FREE — Auto-lock PC on voice command",    True),
        ("📺 YouTube Search",       "youtube",  "FREE — Search & open YouTube videos",     True),
        ("📰 News Digest",          "news",     "FREE — Morning news briefing at 7AM",     False),
        ("📊 Stock Tracker",        "stocks",   "FREE — Track stocks via Yahoo Finance",   False),
        ("🖥️ Screen Recorder",     "screen",   "FREE — Record screen on command",         False),
        ("🎵 Spotify Control",      "spotify",  "FREE — Control Spotify via keyboard",     False),
        ("💰 Expense Tracker",      "expense",  "FREE — Track daily spending (local DB)",  False),
        # ── OPTIONAL (need account but free tier available) ──────────────────
        ("📧 Gmail Reader",         "gmail",    "OPTIONAL — Gmail (free Google account)",  False),
        ("📅 Google Calendar",      "gcal",     "OPTIONAL — Google Calendar sync",         False),
        ("🗺️ Google Maps",          "maps",     "OPTIONAL — Directions & traffic",         False),
        # ── PAID (not recommended) ───────────────────────────────────────────
        ("🌐 WhatsApp (Twilio)",    "whatsapp", "PAID — Use Telegram instead (it's free)", False),
    ]

    def _populate_plugins(self):
        self.plugin_states = {}
        self.plugins_box.config(state="normal")
        self.plugins_box.delete("1.0","end")
        for name, key, desc, enabled in self.PLUGINS:
            state = "[ON] " if enabled else "[OFF]"
            color = GREEN if enabled else TEXT_DIM
            self.plugins_box.insert("end", f"{state} {name}\n", f"plug_{key}")
            self.plugins_box.insert("end", f"     {desc}\n\n", "plug_desc")
            self.plugins_box.tag_config(f"plug_{key}", foreground=color, font=("Courier",9,"bold"))
            self.plugin_states[key] = enabled
        self.plugins_box.tag_config("plug_desc", foreground=TEXT_DIM, font=("Courier",8))
        self.plugins_box.config(state="disabled")

    # ── LIVE PC STATS (animated in left panel) ────────────────────────────
    def _update_vitals(self):
        """Update system vitals bars in left panel."""
        try:
            import psutil, datetime as dt
            cpu  = psutil.cpu_percent(interval=None)
            ram  = psutil.virtual_memory().percent
            disk = psutil.disk_usage("/").percent
            boot = psutil.boot_time()
            up   = dt.datetime.now() - dt.datetime.fromtimestamp(boot)
            hrs  = int(up.total_seconds() // 3600)
            mins = int((up.total_seconds() % 3600) // 60)

            data = {
                "cpu":    (cpu,   f"{cpu:.0f}%"),
                "ram":    (ram,   f"{ram:.0f}%"),
                "disk":   (disk,  f"{disk:.0f}%"),
                "uptime": (None,  f"{hrs}h{mins}m"),
            }
            for key, (pct, txt) in data.items():
                if key not in self.vitals_labels: continue
                canvas, lbl, color = self.vitals_labels[key]
                lbl.config(text=txt)
                if pct is not None:
                    canvas.delete("all")
                    w = int(100 * pct / 100)
                    col = "#ff3333" if pct > 85 else ("#ffd700" if pct > 60 else color)
                    canvas.create_rectangle(0, 1, w, 9, fill=col, outline="")
                    canvas.create_rectangle(w, 1, 100, 9, fill=BG2, outline="")

            # Save history for graph
            if not hasattr(self, "_cpu_history"): self._cpu_history = [0]*40
            if not hasattr(self, "_ram_history"): self._ram_history = [0]*40
            self._cpu_history = self._cpu_history[1:] + [cpu]
            self._ram_history = self._ram_history[1:] + [ram]

        except Exception:
            pass
        self.root.after(2000, self._update_vitals)

    # ── AUTO-START ON WINDOWS BOOT ────────────────────────────────────────
    def _toggle_autostart(self):
        """Add/remove JARVIS from Windows startup registry."""
        import sys
        if sys.platform != "win32":
            self._append_chat("system", "⚠️ Auto-start only supported on Windows.")
            return
        try:
            import winreg
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            jarvis_path = os.path.abspath(__file__)
            run_cmd = f'"{sys.executable}" "{jarvis_path}"'

            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_ALL_ACCESS)
            try:
                winreg.QueryValueEx(key, "JARVIS")
                # Already set — remove it
                winreg.DeleteValue(key, "JARVIS")
                winreg.CloseKey(key)
                self._append_chat("system", "🌙 Auto-start DISABLED — JARVIS will not start with Windows.")
            except FileNotFoundError:
                # Not set — add it
                winreg.SetValueEx(key, "JARVIS", 0, winreg.REG_SZ, run_cmd)
                winreg.CloseKey(key)
                self._append_chat("system", "🚀 Auto-start ENABLED — JARVIS will launch automatically with Windows!")
                threading.Thread(target=self._speak, args=("Auto-start enabled, sir. I will be ready when you power on.",), daemon=True).start()
        except Exception as e:
            self._append_chat("system", f"❌ Auto-start error: {e}")

    def _update_vitals(self):
        """Update system vitals bars in left panel."""
        try:
            import psutil, datetime as dt
            cpu  = psutil.cpu_percent(interval=None)
            ram  = psutil.virtual_memory().percent
            disk = psutil.disk_usage("/").percent
            boot = psutil.boot_time()
            up   = dt.datetime.now() - dt.datetime.fromtimestamp(boot)
            hrs  = int(up.total_seconds() // 3600)
            mins = int((up.total_seconds() % 3600) // 60)

            data = {
                "cpu":    (cpu,   f"{cpu:.0f}%"),
                "ram":    (ram,   f"{ram:.0f}%"),
                "disk":   (disk,  f"{disk:.0f}%"),
                "uptime": (None,  f"{hrs}h{mins}m"),
            }
            for key, (pct, txt) in data.items():
                if key not in self.vitals_labels: continue
                canvas, lbl, color = self.vitals_labels[key]
                lbl.config(text=txt)
                if pct is not None:
                    canvas.delete("all")
                    w = int(100 * pct / 100)
                    col = "#ff3333" if pct > 85 else ("#ffd700" if pct > 60 else color)
                    canvas.create_rectangle(0, 1, w, 9, fill=col, outline="")
                    canvas.create_rectangle(w, 1, 100, 9, fill=BG2, outline="")
        except Exception:
            pass
        self.root.after(2000, self._update_vitals)

    def _clear_chat(self):
        self.chat_box.config(state="normal")
        self.chat_box.delete("1.0", "end")
        self.chat_box.config(state="disabled")

    # ── SEARCH PANEL ──────────────────────────────────────────────────────────
    def _update_search_panel(self, query, results):
        self.search_box.config(state="normal")
        self.search_box.delete("1.0", "end")
        self.search_box.insert("end", f"🔍 QUERY: {query}\n\n", "query")
        for r in results[:5]:
            self.search_box.insert("end", f"▶ {r.get('title','')}\n", "source_title")
            content = r.get("content","")[:200]
            self.search_box.insert("end", f"  {content}...\n", "source_body")
            url = r.get("url","")
            if url:
                self.search_box.insert("end", f"  🔗 {url[:50]}\n", "source_url")
            self.search_box.insert("end", "\n")
        self.search_box.config(state="disabled")
        self.search_status.config(text=f"● LIVE  |  {len(results)} sources", fg=GREEN)

    def _clear_search_panel(self):
        self.search_box.config(state="normal")
        self.search_box.delete("1.0", "end")
        self.search_box.config(state="disabled")
        self.search_status.config(text="● STANDBY", fg=TEXT_DIM)

    # ── PROFILE & FACTS PANELS ─────────────────────────────────────────────────
    def _refresh_right_panels(self):
        # Brain/user model
        try:
            brain_ctx = build_brain_context()
            self.profile_box.config(state="normal")
            self.profile_box.delete("1.0","end")
            self.profile_box.insert("end", brain_ctx)
            self.profile_box.config(state="disabled")
        except: pass

        # Memory facts
        try:
            mem_ctx = build_memory_context()
            self.facts_box.config(state="normal")
            self.facts_box.delete("1.0","end")
            self.facts_box.insert("end", mem_ctx)
            self.facts_box.config(state="disabled")
        except: pass

        # Stats
        try:
            b = get_brain_stats()
            m = get_stats()
            for k, v in b.items():
                if k in self.brain_labels:
                    self.brain_labels[k].config(text=str(v))
            for k, v in m.items():
                if k in self.mem_labels:
                    self.mem_labels[k].config(text=str(v))
        except: pass

    def _append_learning(self, text):
        self.learn_box.config(state="normal")
        ts = datetime.datetime.now().strftime("%H:%M")
        self.learn_box.insert("end", f"[{ts}] {text}\n")
        self.learn_box.see("end")
        self.learn_box.config(state="disabled")

    # ── STATUS ─────────────────────────────────────────────────────────────────
    def _set_status(self, text, color=GREEN):
        self.status_text.set(text)
        self.status_lbl.config(fg=color)

    def _set_thinking(self, text):
        self.thinking_lbl.config(text=text)

    # ── TOOLS (AI + PC) ─────────────────────────────────────────────────────────────────
    def _do_web_search(self, query, depth="basic"):
        if not tavily_client: return "Web search unavailable."
        self.root.after(0, lambda: self.search_status.config(text=f"● SEARCHING: {query[:30]}...", fg=GOLD))
        try:
            r = tavily_client.search(query=query, search_depth=depth, max_results=6)
            results = r.get("results",[])
            self.root.after(0, lambda: self._update_search_panel(query, results))
            answer = r.get("answer","")
            snippets = [f"[{i['title']}]\n{i['content'][:400]}" for i in results]
            return (f"Direct Answer: {answer}\n\n" if answer else "") + "\n\n".join(snippets)
        except Exception as e:
            return f"Search error: {e}"

    def _handle_tool(self, name, args):
        if name == "web_search":
            return self._do_web_search(args.get("query",""), args.get("depth","basic"))
        elif name == "remember_fact":
            save_fact(args["key"], args["value"], args.get("category","general"))
            self.root.after(0, lambda: self._append_learning(f"Learned: {args['key']}={args['value']}"))
            return f"Saved: {args['key']} = {args['value']}"
        elif name == "set_reminder":
            save_reminder(args["text"], args["minutes_from_now"])
            return "Reminder set."
        elif name == "save_important_event":
            save_important_event(args["event"], args.get("context",""), args.get("tags",""))
            self.root.after(0, lambda: self._append_learning(f"Event: {args['event']}"))
            return "Saved to memory."
        elif name == "make_decision":
            result = make_decision(args["context"], args["options"], build_brain_context())
            return json.dumps(result) if result else "Could not decide."
        # ── Telegram (100% free) ─────────────────────────────────────────────────
        if name == "send_telegram":
            return self._send_telegram(args.get("message",""))

        feat_result = handle_feature_tool(name, args)
        if not feat_result.startswith("Unknown feature tool:"):
            return feat_result
        pc_result = handle_pc_tool(name, args)
        if not pc_result.startswith("Unknown PC tool:"):
            if name in ["open_app","close_app","run_command","take_screenshot","open_url"]:
                self.root.after(0, lambda r=pc_result: self._append_chat("system", f"PC: {r}"))
            return pc_result
        return "Unknown tool."

    def _send_telegram(self, message):
        """Send a Telegram message — completely free via Bot API."""
        token = os.getenv("TELEGRAM_BOT_TOKEN","")
        chat_id = os.getenv("TELEGRAM_CHAT_ID","")
        if not token or not chat_id:
            return "Telegram not configured. Add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to .env"
        try:
            import urllib.request, urllib.parse, json as _json
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            data = urllib.parse.urlencode({
                "chat_id": chat_id,
                "text": f"🤖 JARVIS: {message}",
                "parse_mode": "HTML"
            }).encode()
            req = urllib.request.Request(url, data=data)
            resp = urllib.request.urlopen(req, timeout=10)
            result = _json.loads(resp.read())
            if result.get("ok"):
                self.root.after(0, lambda: self._append_chat("system", f"📱 Telegram sent: {message[:60]}"))
                return "Message sent via Telegram."
            return f"Telegram error: {result}"
        except Exception as e:
            return f"Telegram failed: {e}"

    # ── THINK ─────────────────────────────────────────────────────────────────
    # ── SENTENCE SPLITTER ─────────────────────────────────────────────────────
    def _split_sentences(self, text):
        """Split text into speakable sentence chunks."""
        import re
        # Split on .!? followed by space or end, keep chunk min 6 chars
        parts = re.split(r'(?<=[.!?])\s+', text.strip())
        chunks = []
        buf = ""
        for p in parts:
            buf = (buf + " " + p).strip() if buf else p
            if len(buf) >= 40:          # speak chunks of ~40+ chars
                chunks.append(buf)
                buf = ""
        if buf:
            chunks.append(buf)
        return chunks or [text]

    def _think(self, user_text):
        self.is_thinking = True
        self._set_status("PROCESSING", CYAN)

        # Analyze in background
        threading.Thread(target=analyze_message, args=(SESSION_ID, user_text), daemon=True).start()

        history = load_recent_history(30)
        history.append({"role": "user", "content": user_text})
        save_message("user", user_text)

        system = SYSTEM_PROMPT.format(
            datetime=datetime.datetime.now().strftime("%A, %B %d %Y %H:%M"),
            memory=build_memory_context(),
            brain=build_brain_context()
        )
        messages = [{"role":"system","content":system}] + history

        # Thinking animation
        think_frames = ["◈ PROCESSING", "◈ ANALYZING", "◈ REASONING", "◈ DECIDING"]
        think_idx = [0]
        def tick_think():
            if self.is_thinking:
                self._set_thinking(think_frames[think_idx[0] % len(think_frames)])
                think_idx[0] += 1
                self.root.after(400, tick_think)
            else:
                self._set_thinking("")
        self.root.after(0, tick_think)

        search_used = False
        reply = ""
        try:
            # ── Tool detection pass (non-streaming) ───────────────────────────
            resp = groq_client.chat.completions.create(
                model=TOOL_MODEL,
                messages=messages, tools=ALL_TOOLS, tool_choice="auto",
                max_tokens=2048, temperature=0.5
            )
            msg = resp.choices[0].message

            if msg.tool_calls:
                # Tool path — resolve tools then stream final answer
                messages.append(msg)
                for tc in msg.tool_calls:
                    args   = json.loads(tc.function.arguments)
                    result = self._handle_tool(tc.function.name, args)
                    if tc.function.name == "web_search": search_used = True
                    messages.append({"role":"tool","tool_call_id":tc.id,"content":result})

                # Stream the tool-augmented reply
                # Try GPT-OSS-120B with reasoning for deep answer
                try:
                    stream = groq_client.chat.completions.create(
                        model=PRIMARY_MODEL,
                        messages=messages, max_tokens=2048,
                        temperature=TEMPERATURE, stream=True
                    )
                    reply = self._stream_and_speak(stream)
                except Exception:
                    stream = groq_client.chat.completions.create(
                        model=FALLBACK_MODEL,
                        messages=messages, max_tokens=1024, temperature=TEMPERATURE,
                        stream=True
                    )
                    reply = self._stream_and_speak(stream)
            else:
                # No tools — pure free-tier stream
                self.root.after(0, self._clear_search_panel)
                try:
                    stream = groq_client.chat.completions.create(
                        model=PRIMARY_MODEL,
                        messages=messages, max_tokens=2048,
                        temperature=TEMPERATURE, stream=True
                    )
                    reply = self._stream_and_speak(stream)
                except Exception:
                    stream = groq_client.chat.completions.create(
                        model=FALLBACK_MODEL,
                        messages=messages, max_tokens=1024, temperature=TEMPERATURE,
                        stream=True
                    )
                    reply = self._stream_and_speak(stream)

        except Exception as e:
            reply = f"System error: {e}"

        self.is_thinking = False
        save_message("assistant", reply)

        # Log
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            ts = datetime.datetime.now().isoformat()
            f.write(f"[{ts}] USER: {user_text}\n[{ts}] JARVIS: {reply}\n\n")

        # Self-reflect
        threading.Thread(target=self._do_reflect,
                         args=(user_text, reply, search_used), daemon=True).start()

        return reply

    def _stream_and_speak(self, stream):
        """
        Consume a streaming Groq response.
        - Displays tokens in real-time in the chat.
        - Queues sentences to TTS as soon as each is complete.
        - Result: voice starts speaking ~0.5s after first sentence, not after full reply.
        """
        import re
        full_text  = ""
        buffer     = ""
        tts_queue  = []
        tts_lock   = threading.Lock()
        speaking   = [False]

        # ── Live chat display ──────────────────────────────────────────────────
        chat_tag = [None]   # reference to the chat row we're updating

        def start_chat_row():
            # Create a streaming chat row in the UI
            self.root.after(0, lambda: self._start_stream_row())

        def update_chat_row(text):
            self.root.after(0, lambda t=text: self._update_stream_row(t))

        self.root.after(0, self._start_stream_row)

        # ── TTS worker — plays chunks as they arrive ──────────────────────────
        def tts_worker():
            speaking[0] = True
            while True:
                chunk = None
                with tts_lock:
                    if tts_queue:
                        chunk = tts_queue.pop(0)
                if chunk == "__DONE__":
                    break
                if chunk:
                    self._speak_chunk(chunk)
                else:
                    time.sleep(0.05)
            speaking[0] = False

        if self.voice_enabled.get():
            threading.Thread(target=tts_worker, daemon=True).start()

        # ── Stream tokens ─────────────────────────────────────────────────────
        for chunk in stream:
            delta = chunk.choices[0].delta.content or ""
            if not delta:
                continue
            full_text += delta
            buffer    += delta
            update_chat_row(full_text)

            # Check if buffer contains a complete sentence
            while True:
                m = re.search(r'(?<=[.!?])\s', buffer)
                if m and m.start() >= 20:          # min 20 chars before splitting
                    sentence = buffer[:m.start()+1].strip()
                    buffer   = buffer[m.end():]
                    if sentence and self.voice_enabled.get():
                        with tts_lock:
                            tts_queue.append(sentence)
                else:
                    break

        # Flush remaining buffer
        if buffer.strip() and self.voice_enabled.get():
            with tts_lock:
                tts_queue.append(buffer.strip())

        # Signal TTS worker we're done
        if self.voice_enabled.get():
            with tts_lock:
                tts_queue.append("__DONE__")

        return full_text

    # ── STREAMING CHAT HELPERS ────────────────────────────────────────────────
    def _start_stream_row(self):
        """Create a new streaming chat row that we'll update token by token."""
        self._stream_row_id = id(object())   # unique tag for this row
        self._append_chat("jarvis", "▌", tag=str(self._stream_row_id))

    def _update_stream_row(self, full_text):
        """Replace the streaming row content with the latest text."""
        try:
            tag = str(self._stream_row_id)
            self.chat_box.configure(state="normal")
            idx = self.chat_box.tag_ranges(tag)
            if idx:
                self.chat_box.delete(idx[0], idx[1])
                self.chat_box.insert(idx[0], full_text + "▌", tag)
            self.chat_box.configure(state="disabled")
            self.chat_box.see("end")
        except Exception:
            pass

    def _finalize_stream_row(self, full_text):
        """Remove the cursor ▌ and finalize the streamed row."""
        try:
            tag = str(self._stream_row_id)
            self.chat_box.configure(state="normal")
            idx = self.chat_box.tag_ranges(tag)
            if idx:
                self.chat_box.delete(idx[0], idx[1])
                self.chat_box.insert(idx[0], full_text, tag)
            else:
                # fallback — just append normally
                self._append_chat("jarvis", full_text)
            self.chat_box.configure(state="disabled")
            self.chat_box.see("end")
        except Exception:
            self._append_chat("jarvis", full_text)

    def _fix_tts_text(self, text):
        """Fix pronunciation issues before TTS."""
        fixes = {
            "JARVIS":   "Jarvis",
            "J.A.R.V.I.S": "Jarvis",
            "jarvis":   "Jarvis",
            "sir,":     "sir,",
            "v5.0":     "version 5",
            "v6.0":     "version 6",
            "v7.0":     "version 7",
            "HUD":      "hud",
            "AI":       "A.I.",
            "CPU":      "C.P.U.",
            "RAM":      "ram",
            "API":      "A.P.I.",
            "PC":       "P.C.",
            "URL":      "U.R.L.",
        }
        for wrong, right in fixes.items():
            text = text.replace(wrong, right)
        return text

    def _speak_chunk(self, text):
        """Speak a single sentence chunk — used by the streaming TTS pipeline."""
        if not text or not self.voice_enabled.get():
            return
        text = self._fix_tts_text(text)
        self.is_speaking = True
        self._set_status("SPEAKING", GOLD)
        try:
            # Try Groq Orpheus — use "leah" voice (cleaner pronunciation)
            tts = groq_client.audio.speech.create(
                model="canopylabs/orpheus-v1-english", voice="leah",
                input=text, response_format="wav"
            )
            tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            tmp.write(tts.read()); tmp.close()
            pygame.mixer.init()
            pygame.mixer.music.load(tmp.name)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                time.sleep(0.05)
                for i in range(len(self.waveform_data)):
                    self.waveform_data[i] = 0.3 + 0.4*math.sin(time.time()*10 + i*0.3) * (0.5+0.5*math.sin(time.time()*3))
            pygame.mixer.music.unload()
            os.unlink(tmp.name)
        except Exception:
            # Fallback: pyttsx3
            try:
                import pyttsx3
                engine = pyttsx3.init()
                engine.setProperty("rate", 185)
                engine.setProperty("volume", 0.95)
                voices = engine.getProperty("voices")
                for v in voices:
                    if any(n in v.name.lower() for n in ["david","mark","zira"]):
                        engine.setProperty("voice", v.id); break
                engine.say(text)
                engine.runAndWait()
            except Exception:
                pass
        finally:
            self.is_speaking = False
            self.waveform_data = [0]*80

    def _do_reflect(self, user_text, reply, search_used):
        reflect(SESSION_ID, user_text, reply, search_used)
        self.root.after(0, self._refresh_right_panels)

    # ── SPEAK (100% FREE — Kokoro-ONNX offline → pyttsx3 fallback) ─────────────
    def _speak(self, text):
        if not self.voice_enabled.get(): return
        self.is_speaking = True
        self._set_status("SPEAKING", GOLD)

        def _do_speak():
            spoken = False

            # ── Option 1: Kokoro-ONNX (free, offline, neural quality) ──────────
            # Best quality offline TTS. Downloads model once (~90MB), then fully local.
            if not spoken:
                try:
                    from kokoro_onnx import Kokoro
                    import soundfile as sf
                    import sounddevice as sd

                    if not hasattr(self, "_kokoro"):
                        self._kokoro = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")

                    samples, sample_rate = self._kokoro.create(
                        text, voice="af_sarah", speed=1.1, lang="en-us"
                    )
                    # Animate waveform while playing
                    done = [False]
                    def _wave():
                        while not done[0]:
                            for i in range(len(self.waveform_data)):
                                self.waveform_data[i] = 0.3 + 0.4 * math.sin(time.time()*10 + i*0.3)
                            time.sleep(0.05)
                    threading.Thread(target=_wave, daemon=True).start()
                    sd.play(samples, sample_rate)
                    sd.wait()
                    done[0] = True
                    spoken = True
                except Exception:
                    pass

            # ── Option 2: pyttsx3 (always free, uses Windows SAPI / espeak) ────
            if not spoken:
                try:
                    import pyttsx3
                    engine = pyttsx3.init()
                    engine.setProperty("rate", 185)
                    engine.setProperty("volume", 0.95)
                    voices = engine.getProperty("voices")
                    for v in voices:
                        n = v.name.lower()
                        if "david" in n or "mark" in n or "george" in n or "james" in n:
                            engine.setProperty("voice", v.id)
                            break
                    done2 = [False]
                    def _wave2():
                        while not done2[0]:
                            for i in range(len(self.waveform_data)):
                                self.waveform_data[i] = 0.2 + 0.3 * math.sin(time.time()*8 + i*0.4)
                            time.sleep(0.05)
                    threading.Thread(target=_wave2, daemon=True).start()
                    engine.say(text); engine.runAndWait()
                    done2[0] = True
                    spoken = True
                except Exception as e2:
                    self.root.after(0, lambda: self._append_chat("system", f"TTS error: {e2}"))
            
            self.is_speaking = False
            self.waveform_data = [0] * 80
            self.root.after(0, lambda: self._set_status("SYSTEM ONLINE", GREEN))

        threading.Thread(target=_do_speak, daemon=True).start()

    # ── PROCESS MESSAGE ────────────────────────────────────────────────────────
    def _process_message(self, user_text):
        user_text = user_text.strip()
        if not user_text: return

        self.root.after(0, lambda: self._append_chat("user", user_text))
        self._set_status("THINKING...", CYAN)

        def worker():
            reply = self._think(user_text)
            # _think() already streams text + speaks via _stream_and_speak()
            # Just finalize the chat row and refresh panels
            self.root.after(0, lambda: self._finalize_stream_row(reply))
            self.root.after(0, lambda: self._refresh_right_panels())
            self.root.after(0, lambda: self._set_status("SYSTEM ONLINE", GREEN))

        threading.Thread(target=worker, daemon=True).start()

    # ── INPUT HANDLERS ─────────────────────────────────────────────────────────
    def _on_enter(self, event=None):
        text = self.input_entry.get().strip()
        if text:
            self.input_entry.delete(0, "end")
            self._process_message(text)

    def _on_send(self):
        self._on_enter()

    def _toggle_voice(self):
        if self.is_listening:
            self.is_listening = False
            self.mic_btn.config(text="🎤  START VOICE", fg=GREEN, bg=BG2)
            self._set_status("SYSTEM ONLINE", GREEN)
        else:
            self.is_listening = True
            self.mic_btn.config(text="⏹  STOP LISTENING", fg=RED, bg=BG2)
            self._set_status("LISTENING...", GREEN)
            threading.Thread(target=self._voice_loop, daemon=True).start()

    def _voice_loop(self):
        """
        Advanced wake word loop using energy-gated VAD + Whisper confirmation.
        - Phase 1: Silero VAD listens for speech activity (fast, local)
        - Phase 2: Whisper transcribes to check for wake word
        - Phase 3: If wake word detected, capture full command
        """
        import struct, math
        WAKE_WORDS  = ["jarvis", "hey jarvis", "ok jarvis", "j.a.r.v.i.s"]
        CUSTOM_WORD = os.getenv("JARVIS_WAKE_WORD", "jarvis").lower()
        if CUSTOM_WORD not in WAKE_WORDS:
            WAKE_WORDS.append(CUSTOM_WORD)

        # Try to load Silero VAD for smart speech detection
        vad_model = None
        try:
            import torch
            vad_model, utils = torch.hub.load(
                repo_or_dir='snakers4/silero-vad', model='silero_vad',
                force_reload=False, trust_repo=True
            )
            (get_speech_ts, _, read_audio, _, _) = utils
            self.root.after(0, lambda: self._append_chat(
                "system", "🎙️ Silero VAD loaded — precision wake word active"))
        except Exception:
            vad_model = None  # Fall back to energy-based

        pa = pyaudio.PyAudio()
        stream = pa.open(format=FORMAT, channels=CHANNELS,
                         rate=SAMPLE_RATE, input=True,
                         frames_per_buffer=CHUNK)

        self.root.after(0, lambda: self._append_chat(
            "system", f"🎙️ Listening for wake word: [{', '.join(WAKE_WORDS)}]"))

        buffer = []
        speech_frames = []
        in_speech = False
        silence_count = 0
        MAX_SILENCE = int(1.5 * SAMPLE_RATE / CHUNK)

        while self.is_listening:
            try:
                data = stream.read(CHUNK, exception_on_overflow=False)
                count = len(data) // 2
                shorts = struct.unpack(f"{count}h", data) if count else []
                vol = math.sqrt(sum(s*s for s in shorts)/count) if shorts else 0

                # Animate waveform
                norm = min(1.0, vol / 2500)
                self.waveform_data = self.waveform_data[1:] + [norm * 0.4]

                # Energy-based speech detection
                is_speech = vol > SILENCE_THRESH * 0.7

                if is_speech:
                    in_speech = True
                    silence_count = 0
                    speech_frames.append(data)
                elif in_speech:
                    speech_frames.append(data)
                    silence_count += 1
                    if silence_count >= MAX_SILENCE:
                        # End of utterance — check for wake word
                        if len(speech_frames) > 5:
                            tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
                            wf = wave.open(tmp.name, "wb")
                            wf.setnchannels(CHANNELS)
                            wf.setsampwidth(pyaudio.PyAudio().get_sample_size(FORMAT))
                            wf.setframerate(SAMPLE_RATE)
                            wf.writeframes(b"".join(speech_frames))
                            wf.close()

                            try:
                                raw = self._transcribe(tmp.name)
                            except Exception:
                                raw = ""
                            finally:
                                try: os.unlink(tmp.name)
                                except: pass

                            if raw:
                                tl = raw.lower().strip()
                                # Check wake word
                                has_wake = any(w in tl for w in WAKE_WORDS)
                                if has_wake:
                                    # Strip wake word, get command
                                    text = raw.strip()
                                    for w in sorted(WAKE_WORDS, key=len, reverse=True):
                                        if w in tl:
                                            idx = tl.find(w)
                                            text = raw[idx+len(w):].strip(" ,.")
                                            break
                                    if text and len(text) > 2:
                                        self._process_message(text)
                                    else:
                                        # Wake word only — capture next command
                                        self.root.after(0, lambda: self._set_status("SAY YOUR COMMAND...", GOLD))
                                        cmd = self._record_command(stream)
                                        if cmd and len(cmd) > 2:
                                            self._process_message(cmd)

                        speech_frames = []
                        in_speech = False
                        silence_count = 0
            except Exception:
                pass

        stream.stop_stream(); stream.close(); pa.terminate()
        self.waveform_data = [0] * 80

    def _record_command(self, existing_stream=None):
        """Record a single command after wake word detection."""
        pa2 = pyaudio.PyAudio()
        s2 = pa2.open(format=FORMAT, channels=CHANNELS,
                      rate=SAMPLE_RATE, input=True, frames_per_buffer=CHUNK)
        frames = []; silence = 0
        MAX_SIL = int(2.0 * SAMPLE_RATE / CHUNK)
        MAX_CHK = int(15  * SAMPLE_RATE / CHUNK)
        recording = False

        for _ in range(MAX_CHK):
            if not self.is_listening: break
            data = s2.read(CHUNK, exception_on_overflow=False)
            count = len(data)//2
            shorts = struct.unpack(f"{count}h", data) if count else []
            vol = math.sqrt(sum(s*s for s in shorts)/count) if shorts else 0
            norm = min(1.0, vol/2500)
            self.waveform_data = self.waveform_data[1:] + [norm]
            if vol > SILENCE_THRESH:
                recording = True; silence = 0; frames.append(data)
            elif recording:
                frames.append(data); silence += 1
                if silence >= MAX_SIL: break

        s2.stop_stream(); s2.close(); pa2.terminate()
        if not frames: return None

        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        wf = wave.open(tmp.name, "wb")
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(pyaudio.PyAudio().get_sample_size(FORMAT))
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(b"".join(frames)); wf.close()
        try:
            return self._transcribe(tmp.name)
        except Exception:
            try: os.unlink(tmp.name)
            except: pass
            return None

    def _record_audio(self):
        pa = pyaudio.PyAudio()
        stream = pa.open(format=FORMAT, channels=CHANNELS,
                         rate=SAMPLE_RATE, input=True, frames_per_buffer=CHUNK)
        frames, silent_chunks, recording = [], 0, False
        max_silent = int(SILENCE_SECS * SAMPLE_RATE / CHUNK)
        max_chunks  = int(MAX_RECORD   * SAMPLE_RATE / CHUNK)

        for _ in range(max_chunks):
            if not self.is_listening: break
            data = stream.read(CHUNK, exception_on_overflow=False)
            count = len(data)//2
            if count:
                shorts = struct.unpack(f"{count}h", data)
                vol = math.sqrt(sum(s*s for s in shorts)/count)
            else:
                vol = 0

            # Update waveform
            norm = min(1.0, vol / 3000)
            self.waveform_data = self.waveform_data[1:] + [norm]

            if vol > SILENCE_THRESH:
                recording = True; silent_chunks = 0; frames.append(data)
            elif recording:
                frames.append(data); silent_chunks += 1
                if silent_chunks >= max_silent: break

        # Reset waveform
        self.waveform_data = [0]*80
        stream.stop_stream(); stream.close(); pa.terminate()
        if not frames: return None

        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        wf = wave.open(tmp.name, "wb")
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(pyaudio.PyAudio().get_sample_size(FORMAT))
        wf.setframerate(SAMPLE_RATE); wf.writeframes(b"".join(frames)); wf.close()
        return tmp.name

    def _transcribe(self, path):
        with open(path, "rb") as f:
            r = groq_client.audio.transcriptions.create(
                model=WHISPER_MODEL, file=f, language="en")
        os.unlink(path)
        return r.text.strip()

    # ── BACKGROUND THREADS ─────────────────────────────────────────────────────
    def _start_threads(self):
        self._start_time = time.time()
        threading.Thread(target=self._reminder_loop, daemon=True).start()
        threading.Thread(target=self._proactive_loop, daemon=True).start()
        self.root.after(1500, self._update_vitals)
        self.root.after(3000, self._refresh_schedule_panel)

    def _reminder_loop(self):
        while True:
            time.sleep(20)
            try:
                for r in check_reminders():
                    self.root.after(0, lambda r=r: self._append_chat("system", f"⏰ REMINDER: {r}"))
                    threading.Thread(target=self._speak, args=(f"Reminder, sir: {r}",), daemon=True).start()
            except: pass

    def _proactive_loop(self):
        time.sleep(60)
        while True:
            try:
                msgs = get_proactive_messages()
                for m in msgs:
                    self.root.after(0, lambda m=m: self._append_chat("system", f"💡 PROACTIVE: {m}"))
                    threading.Thread(target=self._speak, args=(m,), daemon=True).start()
            except: pass
            time.sleep(300)

    # ── WELCOME ────────────────────────────────────────────────────────────────
    def _welcome(self):
        init_memory()
        init_brain()
        self._refresh_right_panels()

        name = get_fact("user_name") or get_fact("name")
        hour = datetime.datetime.now().hour
        greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"

        if name:
            msg = f"{greeting}, {name}. JARVIS v5.0 online. All systems operational."
        else:
            msg = "JARVIS v5.0 online. Advanced HUD active. All systems operational, sir."

        self._append_chat("system", "◈ " + "═"*55)
        self._append_chat("system", "  J.A.R.V.I.S v5.0 — Advanced AI System Online")
        self._append_chat("system", "  Type below OR click 'START VOICE' and say 'Jarvis...'")
        self._append_chat("system", "◈ " + "═"*55)
        self._append_chat("jarvis", msg)

        threading.Thread(target=self._speak, args=(msg,), daemon=True).start()

    # ── RUN ────────────────────────────────────────────────────────────────────
    def run(self):
        self.root.mainloop()


# ── LAUNCH ────────────────────────────────────────────────────────────────────
def main():
    """Entry point for run.py and start.py."""
    app = JarvisHUD()
    app.run()

if __name__ == "__main__":
    main()
