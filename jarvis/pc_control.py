"""
JARVIS PC Control Module — Ultra Edition
Full system access: apps, browser, files, terminal, mouse, keyboard, system
"""

import os, sys, subprocess, platform, shutil, datetime, tempfile, json, glob, webbrowser

SYSTEM = platform.system()  # Windows / Linux / Darwin

# ── WEBSITE / URL MAP ─────────────────────────────────────────────────────────
WEBSITE_MAP = {
    # Social / Video
    "youtube": "https://www.youtube.com",
    "yt": "https://www.youtube.com",
    "facebook": "https://www.facebook.com",
    "fb": "https://www.facebook.com",
    "instagram": "https://www.instagram.com",
    "insta": "https://www.instagram.com",
    "twitter": "https://www.twitter.com",
    "x": "https://www.x.com",
    "tiktok": "https://www.tiktok.com",
    "reddit": "https://www.reddit.com",
    "linkedin": "https://www.linkedin.com",
    "snapchat": "https://www.snapchat.com",
    "pinterest": "https://www.pinterest.com",
    "twitch": "https://www.twitch.tv",
    "whatsapp": "https://web.whatsapp.com",
    "telegram": "https://web.telegram.org",
    "discord": "https://discord.com/app",
    # Productivity / Work
    "gmail": "https://mail.google.com",
    "google": "https://www.google.com",
    "google drive": "https://drive.google.com",
    "drive": "https://drive.google.com",
    "docs": "https://docs.google.com",
    "google docs": "https://docs.google.com",
    "sheets": "https://sheets.google.com",
    "slides": "https://slides.google.com",
    "meet": "https://meet.google.com",
    "calendar": "https://calendar.google.com",
    "outlook": "https://outlook.live.com",
    "office": "https://www.office.com",
    "notion": "https://www.notion.so",
    "trello": "https://trello.com",
    "github": "https://github.com",
    "stackoverflow": "https://stackoverflow.com",
    "chatgpt": "https://chatgpt.com",
    "claude": "https://claude.ai",
    "gemini": "https://gemini.google.com",
    # Shopping / Finance
    "amazon": "https://www.amazon.com",
    "ebay": "https://www.ebay.com",
    "daraz": "https://www.daraz.com.bd",
    "binance": "https://www.binance.com",
    "coinbase": "https://www.coinbase.com",
    # News / Info
    "bbc": "https://www.bbc.com",
    "cnn": "https://www.cnn.com",
    "prothomalo": "https://www.prothomalo.com",
    "bdnews": "https://bdnews24.com",
    "wikipedia": "https://www.wikipedia.org",
    # Streaming
    "netflix": "https://www.netflix.com",
    "spotify": "https://open.spotify.com",
    "primevideo": "https://www.primevideo.com",
    "prime": "https://www.primevideo.com",
    "disneyplus": "https://www.disneyplus.com",
}

# ── WINDOWS APP MAP ───────────────────────────────────────────────────────────
WINDOWS_APPS = {
    # Browsers
    "chrome": ["chrome", "google chrome"],
    "firefox": ["firefox"],
    "edge": ["msedge", "microsoft edge"],
    "brave": ["brave"],
    "opera": ["opera"],
    # Dev tools
    "vscode": ["code"],
    "vs code": ["code"],
    "visual studio code": ["code"],
    "visual studio": ["devenv"],
    "notepad": ["notepad"],
    "notepad++": ["notepad++"],
    "sublime": ["sublime_text"],
    "android studio": ["studio64"],
    "pycharm": ["pycharm64"],
    "git bash": ["git-bash"],
    "cmd": ["cmd"],
    "powershell": ["powershell"],
    "terminal": ["wt", "cmd"],
    "windows terminal": ["wt"],
    # Office
    "word": ["winword", "WINWORD"],
    "excel": ["excel", "EXCEL"],
    "powerpoint": ["powerpnt", "POWERPNT"],
    "outlook": ["outlook", "OUTLOOK"],
    "onenote": ["onenote"],
    "teams": ["teams"],
    # Media
    "spotify": ["spotify"],
    "vlc": ["vlc"],
    "media player": ["wmplayer"],
    "windows media player": ["wmplayer"],
    "obs": ["obs64", "obs32"],
    "audacity": ["audacity"],
    # System
    "calculator": ["calc"],
    "paint": ["mspaint"],
    "snipping tool": ["SnippingTool", "SnipSketch"],
    "task manager": ["taskmgr"],
    "control panel": ["control"],
    "settings": ["ms-settings:"],
    "device manager": ["devmgmt.msc"],
    "event viewer": ["eventvwr"],
    "registry": ["regedit"],
    "explorer": ["explorer"],
    "file explorer": ["explorer"],
    # Communication
    "discord": ["discord"],
    "telegram": ["telegram"],
    "whatsapp": ["whatsapp"],
    "skype": ["skype"],
    "zoom": ["zoom"],
    "slack": ["slack"],
    # Games
    "steam": ["steam"],
    "epic": ["epicgameslauncher"],
    "epic games": ["epicgameslauncher"],
    "minecraft": ["javaw", "minecraft"],
    "roblox": ["robloxplayerlauncher"],
}

# ── OPEN APP — SMART ENGINE ───────────────────────────────────────────────────
def open_app(app_name):
    """
    Smart app opener:
    1. Check website map → open in default browser
    2. Check known Windows apps → launch via name
    3. Try direct subprocess (user-installed apps)
    4. Try Windows 'start' command (works for most installed apps)
    5. Search Start Menu and registry
    6. Fall back to web search in browser
    """
    name = app_name.lower().strip()

    # ── 1. Website / web app? ─────────────────────────────────────────────────
    if name in WEBSITE_MAP:
        url = WEBSITE_MAP[name]
        webbrowser.open(url)
        return f"Opened {app_name} in your browser → {url}"

    # Also catch things like "open facebook.com" or "go to youtube"
    if any(tld in name for tld in [".com", ".org", ".net", ".io", ".co", ".bd"]):
        url = name if name.startswith("http") else "https://" + name
        webbrowser.open(url)
        return f"Opened {url} in browser."

    if SYSTEM == "Windows":
        return _open_windows(name, app_name)
    elif SYSTEM == "Darwin":
        return _open_mac(name, app_name)
    else:
        return _open_linux(name, app_name)


def _open_windows(name, original):
    # ── 2. Known apps dict ────────────────────────────────────────────────────
    if name in WINDOWS_APPS:
        exes = WINDOWS_APPS[name]
        for exe in exes:
            try:
                if exe.startswith("ms-") or exe.endswith(":"):
                    os.system(f"start {exe}")
                    return f"Opened {original}."
                result = subprocess.Popen(exe, shell=True,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return f"Opened {original}."
            except Exception:
                continue

    # ── 3. Try direct start command (catches most installed apps by name) ─────
    try:
        result = subprocess.run(
            f'start "" "{name}"', shell=True,
            capture_output=True, timeout=4
        )
        if result.returncode == 0:
            return f"Opened {original}."
    except Exception:
        pass

    # ── 4. Try as executable directly ────────────────────────────────────────
    common_exts = ["", ".exe", ".bat", ".cmd", ".lnk"]
    for ext in common_exts:
        try:
            subprocess.Popen(name + ext, shell=True,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return f"Launched {original}."
        except Exception:
            pass

    # ── 5. Search common install locations ────────────────────────────────────
    search_dirs = [
        os.environ.get("PROGRAMFILES", "C:\\Program Files"),
        os.environ.get("PROGRAMFILES(X86)", "C:\\Program Files (x86)"),
        os.environ.get("LOCALAPPDATA", ""),
        os.environ.get("APPDATA", ""),
        "C:\\Windows",
        "C:\\Windows\\System32",
    ]
    for d in search_dirs:
        if not d: continue
        for root, dirs, files in os.walk(d):
            for f in files:
                if name in f.lower() and f.endswith(".exe"):
                    full = os.path.join(root, f)
                    try:
                        subprocess.Popen(f'"{full}"', shell=True,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        return f"Found and launched {original} at {full}"
                    except Exception:
                        pass
            # Don't recurse too deep in program files
            if root.count(os.sep) > d.count(os.sep) + 2:
                break

    # ── 6. Try Windows Search / Shell ─────────────────────────────────────────
    try:
        os.system(f'start "" /B "{name}"')
        return f"Attempted to open {original} via Windows shell."
    except Exception:
        pass

    # ── 7. Last resort — web search ───────────────────────────────────────────
    search_url = f"https://www.google.com/search?q={name.replace(' ', '+')}"
    webbrowser.open(search_url)
    return (f"Could not find '{original}' installed. "
            f"Opened a Google search for it instead. "
            f"If it's installed, try telling me the exact app name.")


def _open_mac(name, original):
    mac_map = {
        "chrome": "Google Chrome", "firefox": "Firefox", "safari": "Safari",
        "terminal": "Terminal", "vscode": "Visual Studio Code",
        "spotify": "Spotify", "discord": "Discord", "calculator": "Calculator",
        "finder": "Finder", "xcode": "Xcode", "notes": "Notes",
        "messages": "Messages", "facetime": "FaceTime",
    }
    app_real = mac_map.get(name, original)
    result = subprocess.run(["open", "-a", app_real],
        capture_output=True, text=True)
    if result.returncode == 0:
        return f"Opened {app_real} on macOS."
    # Try spotlight-style search
    os.system(f"open -a '{original}'")
    return f"Attempted to open {original} on macOS."


def _open_linux(name, original):
    linux_map = {
        "chrome": "google-chrome", "firefox": "firefox",
        "terminal": "x-terminal-emulator", "vscode": "code",
        "spotify": "spotify", "discord": "discord",
        "calculator": "gnome-calculator", "files": "nautilus",
    }
    cmd = linux_map.get(name, name)
    try:
        subprocess.Popen([cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return f"Opened {original} on Linux."
    except Exception as e:
        return f"Could not open {original}: {e}"


# ── OPEN URL IN BROWSER ───────────────────────────────────────────────────────
def open_url(url):
    """Open any URL in the default browser."""
    if not url.startswith("http"):
        url = "https://" + url
    webbrowser.open(url)
    return f"Opened {url} in browser."


# ── WEB SEARCH ────────────────────────────────────────────────────────────────
def browser_search(query):
    """Search Google in the default browser."""
    url = "https://www.google.com/search?q=" + query.replace(" ", "+")
    webbrowser.open(url)
    return f"Searching Google for: {query}"


# ── CLOSE APP ─────────────────────────────────────────────────────────────────
def close_app(app_name):
    try:
        if SYSTEM == "Windows":
            name = app_name.lower()
            # Map friendly name to process
            process_map = {
                "chrome": "chrome.exe", "firefox": "firefox.exe",
                "edge": "msedge.exe", "spotify": "spotify.exe",
                "discord": "discord.exe", "teams": "teams.exe",
                "vscode": "code.exe", "vs code": "code.exe",
                "notepad": "notepad.exe", "calculator": "calculator.exe",
                "word": "winword.exe", "excel": "excel.exe",
                "powerpoint": "powerpnt.exe", "zoom": "zoom.exe",
                "vlc": "vlc.exe", "obs": "obs64.exe",
            }
            exe = process_map.get(name, app_name + ".exe")
            result = subprocess.run(f"taskkill /f /im {exe}",
                shell=True, capture_output=True, text=True)
            if result.returncode == 0:
                return f"Closed {app_name}."
            return f"Could not close {app_name} — it may not be running."
        elif SYSTEM == "Darwin":
            os.system(f"pkill -x '{app_name}'")
            return f"Closed {app_name}."
        else:
            os.system(f"pkill -f {app_name}")
            return f"Closed {app_name}."
    except Exception as e:
        return f"Error closing {app_name}: {e}"


# ── FILE SYSTEM ───────────────────────────────────────────────────────────────
def list_files(path=None):
    path = path or os.path.expanduser("~")
    try:
        items = os.listdir(path)
        files = [f for f in items if os.path.isfile(os.path.join(path, f))]
        dirs  = [f for f in items if os.path.isdir(os.path.join(path, f))]
        result = f"📁 Path: {path}\n"
        result += f"Folders ({len(dirs)}): " + ", ".join(dirs[:15]) + "\n"
        result += f"Files ({len(files)}): "  + ", ".join(files[:15])
        return result
    except Exception as e:
        return f"Error listing {path}: {e}"

def read_file(path):
    try:
        path = os.path.expanduser(path)
        size = os.path.getsize(path)
        if size > 50000:
            return f"File too large ({size} bytes). Reading first 5000 chars..."
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()[:5000]
    except Exception as e:
        return f"Error reading {path}: {e}"

def write_file(path, content):
    try:
        path = os.path.expanduser(path)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Written to {path} successfully."
    except Exception as e:
        return f"Error writing {path}: {e}"

def search_files(pattern, directory=None):
    directory = directory or os.path.expanduser("~")
    try:
        matches = glob.glob(os.path.join(directory, "**", pattern), recursive=True)[:20]
        if not matches:
            return f"No files found matching '{pattern}' in {directory}"
        return f"Found {len(matches)} files:\n" + "\n".join(matches)
    except Exception as e:
        return f"Search error: {e}"

def delete_file(path):
    try:
        path = os.path.expanduser(path)
        if os.path.isfile(path):
            os.remove(path)
            return f"Deleted file: {path}"
        elif os.path.isdir(path):
            shutil.rmtree(path)
            return f"Deleted folder: {path}"
        return f"Not found: {path}"
    except Exception as e:
        return f"Error deleting: {e}"

def create_folder(path):
    try:
        path = os.path.expanduser(path)
        os.makedirs(path, exist_ok=True)
        return f"Folder created: {path}"
    except Exception as e:
        return f"Error creating folder: {e}"


# ── TERMINAL ──────────────────────────────────────────────────────────────────
def run_command(command, timeout=15):
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True,
            text=True, timeout=timeout
        )
        out = result.stdout.strip()
        err = result.stderr.strip()
        if out:   return f"Output:\n{out[:2000]}"
        elif err: return f"Error:\n{err[:1000]}"
        return "Command executed (no output)."
    except subprocess.TimeoutExpired:
        return "Command timed out."
    except Exception as e:
        return f"Error: {e}"

def run_python_script(code):
    try:
        tmp = tempfile.NamedTemporaryFile(suffix=".py", mode="w",
                                          delete=False, encoding="utf-8")
        tmp.write(code); tmp.close()
        result = subprocess.run(
            [sys.executable, tmp.name],
            capture_output=True, text=True, timeout=20
        )
        os.unlink(tmp.name)
        return result.stdout[:2000] or result.stderr[:1000] or "Done."
    except Exception as e:
        return f"Script error: {e}"


# ── SYSTEM INFO ───────────────────────────────────────────────────────────────
def get_system_info():
    try:
        import psutil
        cpu  = psutil.cpu_percent(interval=1)
        ram  = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        battery = None
        try:
            b = psutil.sensors_battery()
            battery = f"{b.percent:.0f}% {'(charging)' if b.power_plugged else '(on battery)'}" if b else "N/A"
        except: pass
        return (
            f"System: {platform.system()} {platform.release()}\n"
            f"CPU Usage: {cpu}%\n"
            f"RAM: {ram.used/1e9:.1f}GB / {ram.total/1e9:.1f}GB ({ram.percent}%)\n"
            f"Disk: {disk.used/1e9:.1f}GB / {disk.total/1e9:.1f}GB ({disk.percent}%)\n"
            f"Battery: {battery or 'N/A'}\n"
            f"CPU Cores: {psutil.cpu_count()}\n"
            f"Time: {datetime.datetime.now().strftime('%H:%M:%S')}"
        )
    except ImportError:
        disk = shutil.disk_usage("/")
        return (
            f"System: {platform.system()} {platform.release()}\n"
            f"Disk: {disk.used/1e9:.1f}GB / {disk.total/1e9:.1f}GB\n"
            f"Python: {sys.version}\n"
            f"Time: {datetime.datetime.now().strftime('%H:%M:%S')}"
        )

def get_running_processes():
    try:
        import psutil
        procs = [(p.name(), p.pid, p.cpu_percent())
                 for p in psutil.process_iter(['name','pid','cpu_percent'])]
        procs.sort(key=lambda x: x[2], reverse=True)
        return "Top processes:\n" + "\n".join(
            f"  {p[0]} (PID {p[1]}) — {p[2]}% CPU" for p in procs[:15])
    except ImportError:
        return run_command("tasklist | head -20" if SYSTEM=="Windows" else "ps aux --sort=-%cpu | head -15")


# ── SCREENSHOT ────────────────────────────────────────────────────────────────
def take_screenshot(save_path=None):
    try:
        import pyautogui
        save_path = save_path or os.path.join(
            os.path.expanduser("~"),
            f"jarvis_screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
        pyautogui.screenshot().save(save_path)
        return f"Screenshot saved: {save_path}"
    except ImportError:
        return "pyautogui not installed. Run: pip install pyautogui pillow"
    except Exception as e:
        return f"Screenshot error: {e}"


# ── MOUSE & KEYBOARD ──────────────────────────────────────────────────────────
def move_mouse(x, y):
    try:
        import pyautogui
        pyautogui.moveTo(x, y, duration=0.3)
        return f"Mouse moved to ({x}, {y})"
    except Exception as e:
        return f"Error: {e}"

def click_mouse(x=None, y=None, button="left"):
    try:
        import pyautogui
        if x and y: pyautogui.click(x, y, button=button)
        else:        pyautogui.click(button=button)
        return f"Clicked {button}" + (f" at ({x},{y})" if x else "")
    except Exception as e:
        return f"Error: {e}"

def type_text(text):
    try:
        import pyautogui
        pyautogui.write(text, interval=0.03)
        return f"Typed: {text}"
    except Exception as e:
        return f"Error: {e}"

def press_key(key):
    try:
        import pyautogui
        pyautogui.press(key)
        return f"Pressed key: {key}"
    except Exception as e:
        return f"Error: {e}"

def hotkey(*keys):
    try:
        import pyautogui
        pyautogui.hotkey(*keys)
        return f"Hotkey: {'+'.join(keys)}"
    except Exception as e:
        return f"Error: {e}"

def scroll(direction="down", amount=3):
    try:
        import pyautogui
        clicks = -amount if direction == "down" else amount
        pyautogui.scroll(clicks)
        return f"Scrolled {direction}"
    except Exception as e:
        return f"Error: {e}"


# ── VOLUME ────────────────────────────────────────────────────────────────────
def set_volume(level):
    """Set volume 0-100"""
    try:
        level = max(0, min(100, int(level)))
        if SYSTEM == "Windows":
            script = f"""
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
import math
devices = AudioUtilities.GetSpeakers()
interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volume = cast(interface, POINTER(IAudioEndpointVolume))
volume.SetMasterVolumeLevelScalar({level/100}, None)
"""
            run_python_script(script)
            return f"Volume set to {level}%"
        elif SYSTEM == "Darwin":
            os.system(f"osascript -e 'set volume output volume {level}'")
            return f"Volume set to {level}%"
        else:
            os.system(f"amixer set Master {level}%")
            return f"Volume set to {level}%"
    except Exception as e:
        # Fallback for Windows
        try:
            from ctypes import cast, POINTER
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            vol = cast(interface, POINTER(IAudioEndpointVolume))
            vol.SetMasterVolumeLevelScalar(level/100, None)
            return f"Volume set to {level}%"
        except:
            return f"Could not set volume: {e}"

def mute_volume():
    try:
        if SYSTEM == "Windows":
            os.system("nircmd mutesysvolume 1")
        elif SYSTEM == "Darwin":
            os.system("osascript -e 'set volume with output muted'")
        return "Muted."
    except Exception as e:
        return f"Error: {e}"

def unmute_volume():
    try:
        if SYSTEM == "Windows":
            os.system("nircmd mutesysvolume 0")
        elif SYSTEM == "Darwin":
            os.system("osascript -e 'set volume without output muted'")
        return "Unmuted."
    except Exception as e:
        return f"Error: {e}"


# ── CLIPBOARD ─────────────────────────────────────────────────────────────────
def get_clipboard():
    try:
        import pyperclip
        return pyperclip.paste() or "(empty)"
    except Exception as e:
        return f"Error: {e}"

def set_clipboard(text):
    try:
        import pyperclip
        pyperclip.copy(text)
        return f"Copied to clipboard: {text[:80]}"
    except Exception as e:
        return f"Error: {e}"


# ── POWER MANAGEMENT ──────────────────────────────────────────────────────────
def lock_screen():
    try:
        if SYSTEM == "Windows":
            import ctypes; ctypes.windll.user32.LockWorkStation()
        elif SYSTEM == "Darwin":
            os.system("pmset displaysleepnow")
        else:
            os.system("gnome-screensaver-command -l")
        return "Screen locked."
    except Exception as e:
        return f"Error: {e}"

def sleep_system():
    if SYSTEM == "Windows":
        os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
    elif SYSTEM == "Darwin":
        os.system("pmset sleepnow")
    else:
        os.system("systemctl suspend")
    return "Sleeping..."

def shutdown_system():
    if SYSTEM == "Windows":
        os.system("shutdown /s /t 30")
        return "Shutting down in 30 seconds. Say 'cancel shutdown' to abort."
    elif SYSTEM == "Darwin":
        os.system("sudo shutdown -h +1")
    else:
        os.system("sudo shutdown -h +1")
    return "Shutdown scheduled."

def cancel_shutdown():
    if SYSTEM == "Windows":
        os.system("shutdown /a")
        return "Shutdown cancelled."
    return "No shutdown to cancel."

def restart_system():
    if SYSTEM == "Windows":
        os.system("shutdown /r /t 30")
        return "Restarting in 30 seconds."
    elif SYSTEM == "Darwin":
        os.system("sudo shutdown -r +1")
    return "Restart scheduled."


# ── TOOL DEFINITIONS (for Groq function calling) ───────────────────────────────
PC_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "open_app",
            "description": (
                "Open any app, website, or URL on the user's PC. "
                "Works for: desktop apps (chrome, spotify, vscode, discord, notepad, calculator, etc.), "
                "websites (youtube, facebook, instagram, google, github, etc.), "
                "ANY URL or domain name. "
                "If the app is not found, opens a Google search for it."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "app_name": {
                        "type": "string",
                        "description": "App name, website name, or URL. Examples: 'youtube', 'chrome', 'spotify', 'facebook', 'github.com', 'vs code'"
                    }
                },
                "required": ["app_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "open_url",
            "description": "Open a specific URL in the default browser.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "Full URL like https://example.com"}
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "browser_search",
            "description": "Search Google in the browser for any query.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "close_app",
            "description": "Close/kill a running application.",
            "parameters": {
                "type": "object",
                "properties": {
                    "app_name": {"type": "string", "description": "App name to close"}
                },
                "required": ["app_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run any terminal/shell command on the PC.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Shell command"},
                    "timeout": {"type": "integer", "description": "Timeout in seconds", "default": 15}
                },
                "required": ["command"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_python_script",
            "description": "Execute Python code on the PC and return output.",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Python code to run"}
                },
                "required": ["code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "take_screenshot",
            "description": "Take a screenshot of the current screen.",
            "parameters": {
                "type": "object",
                "properties": {
                    "save_path": {"type": "string", "description": "Optional file path to save screenshot"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "type_text",
            "description": "Type text using keyboard automation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text to type"}
                },
                "required": ["text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "press_key",
            "description": "Press a keyboard key (e.g. enter, escape, f5, ctrl, win).",
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {"type": "string", "description": "Key name"}
                },
                "required": ["key"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "hotkey",
            "description": "Press a keyboard shortcut combination like ctrl+c, alt+tab, win+d.",
            "parameters": {
                "type": "object",
                "properties": {
                    "keys": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Keys to press together e.g. ['ctrl', 'c']"
                    }
                },
                "required": ["keys"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_volume",
            "description": "Set system volume level 0-100.",
            "parameters": {
                "type": "object",
                "properties": {
                    "level": {"type": "integer", "description": "Volume level 0-100"}
                },
                "required": ["level"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_system_info",
            "description": "Get current CPU, RAM, disk, battery usage and system information.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_running_processes",
            "description": "Get list of running processes sorted by CPU usage.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files and folders in a directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory path (default: home folder)"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read contents of a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path"}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write content to a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path"},
                    "content": {"type": "string", "description": "Content to write"}
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search for files by name pattern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Search pattern e.g. '*.pdf'"},
                    "directory": {"type": "string", "description": "Directory to search in"}
                },
                "required": ["pattern"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_clipboard",
            "description": "Read current clipboard content.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_clipboard",
            "description": "Copy text to clipboard.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text to copy"}
                },
                "required": ["text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "lock_screen",
            "description": "Lock the computer screen.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "scroll",
            "description": "Scroll the screen up or down.",
            "parameters": {
                "type": "object",
                "properties": {
                    "direction": {"type": "string", "enum": ["up","down"]},
                    "amount": {"type": "integer", "description": "Number of scroll clicks"}
                },
                "required": ["direction"]
            }
        }
    },
]


# ── TOOL ROUTER ───────────────────────────────────────────────────────────────
def handle_pc_tool(name, args):
    fn_map = {
        "open_app":            lambda a: open_app(a["app_name"]),
        "open_url":            lambda a: open_url(a["url"]),
        "browser_search":      lambda a: browser_search(a["query"]),
        "close_app":           lambda a: close_app(a["app_name"]),
        "run_command":         lambda a: run_command(a["command"], a.get("timeout",15)),
        "run_python_script":   lambda a: run_python_script(a["code"]),
        "take_screenshot":     lambda a: take_screenshot(a.get("save_path")),
        "type_text":           lambda a: type_text(a["text"]),
        "press_key":           lambda a: press_key(a["key"]),
        "hotkey":              lambda a: hotkey(*a["keys"]),
        "scroll":              lambda a: scroll(a.get("direction","down"), a.get("amount",3)),
        "set_volume":          lambda a: set_volume(a["level"]),
        "mute_volume":         lambda a: mute_volume(),
        "unmute_volume":       lambda a: unmute_volume(),
        "get_system_info":     lambda a: get_system_info(),
        "get_running_processes":lambda a: get_running_processes(),
        "list_files":          lambda a: list_files(a.get("path")),
        "read_file":           lambda a: read_file(a["path"]),
        "write_file":          lambda a: write_file(a["path"], a["content"]),
        "search_files":        lambda a: search_files(a["pattern"], a.get("directory")),
        "delete_file":         lambda a: delete_file(a["path"]),
        "create_folder":       lambda a: create_folder(a["path"]),
        "get_clipboard":       lambda a: get_clipboard(),
        "set_clipboard":       lambda a: set_clipboard(a["text"]),
        "lock_screen":         lambda a: lock_screen(),
        "sleep_system":        lambda a: sleep_system(),
        "shutdown_system":     lambda a: shutdown_system(),
        "cancel_shutdown":     lambda a: cancel_shutdown(),
        "restart_system":      lambda a: restart_system(),
        "move_mouse":          lambda a: move_mouse(a["x"], a["y"]),
        "click_mouse":         lambda a: click_mouse(a.get("x"), a.get("y"), a.get("button","left")),
    }
    fn = fn_map.get(name)
    if fn:
        try:   return fn(args)
        except Exception as e: return f"Tool error ({name}): {e}"
    return f"Unknown PC tool: {name}"
