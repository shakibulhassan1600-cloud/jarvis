"""
JARVIS Advanced Features Module v6.0
====================================
- Email (send/read via Gmail SMTP/IMAP)
- WhatsApp messaging (via pywhatkit)
- Stock market live data
- News headlines
- Weather (detailed)
- Internet speed test
- Camera / face detection
- Wikipedia search
- Calendar & reminders
- Math & unit conversion
- QR code generator
- Text translation
- Password generator
- File compression/extraction
- Auto code runner
- System monitoring & alerts
- IP / network info
- Clipboard manager
- Auto typer
- Dark/light mode toggle
- Pomodoro timer
- YouTube search
- Dictionary / thesaurus
- Currency conversion
- Location / maps
"""

import os, sys, json, datetime, random, string, math, re, time, subprocess, platform, threading
import requests

SYSTEM = platform.system()

# ── EMAIL ─────────────────────────────────────────────────────────────────────
def send_email(to, subject, body, from_email=None, password=None):
    """Send email via Gmail SMTP. Credentials from env vars."""
    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart

        sender = from_email or os.getenv("GMAIL_ADDRESS", "")
        pwd    = password    or os.getenv("GMAIL_PASSWORD", "")

        if not sender or not pwd:
            return "Email not configured. Set GMAIL_ADDRESS and GMAIL_PASSWORD environment variables."

        msg = MIMEMultipart()
        msg["From"]    = sender
        msg["To"]      = to
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, pwd)
            server.sendmail(sender, to, msg.as_string())
        return f"Email sent to {to} with subject: {subject}"
    except Exception as e:
        return f"Email error: {e}"

def read_emails(count=5):
    """Read latest emails via Gmail IMAP."""
    try:
        import imaplib, email as em
        mail_user = os.getenv("GMAIL_ADDRESS", "")
        mail_pass = os.getenv("GMAIL_PASSWORD", "")
        if not mail_user:
            return "Email not configured. Set GMAIL_ADDRESS and GMAIL_PASSWORD."

        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(mail_user, mail_pass)
        mail.select("inbox")
        _, data = mail.search(None, "ALL")
        ids = data[0].split()[-count:]
        results = []
        for i in reversed(ids):
            _, msg_data = mail.fetch(i, "(RFC822)")
            msg = em.message_from_bytes(msg_data[0][1])
            subject = msg.get("Subject", "(no subject)")
            sender  = msg.get("From", "unknown")
            date    = msg.get("Date", "")
            results.append(f"From: {sender}\nSubject: {subject}\nDate: {date}")
        mail.logout()
        return "\n\n".join(results) if results else "No emails found."
    except Exception as e:
        return f"Email read error: {e}"

# ── WHATSAPP ──────────────────────────────────────────────────────────────────
def send_whatsapp(phone, message, wait=15):
    """Send WhatsApp message via pywhatkit (opens browser)."""
    try:
        import pywhatkit
        now = datetime.datetime.now()
        h   = now.hour
        m   = now.minute + 2
        if m >= 60: h += 1; m -= 60
        pywhatkit.sendwhatmsg(phone, message, h, m, wait_time=wait, tab_close=True)
        return f"WhatsApp message scheduled to {phone}."
    except ImportError:
        return "pywhatkit not installed. Run: pip install pywhatkit"
    except Exception as e:
        return f"WhatsApp error: {e}"

# ── STOCK MARKET ──────────────────────────────────────────────────────────────
def get_stock(symbol):
    """Get live stock price and info."""
    try:
        import yfinance as yf
        t = yf.Ticker(symbol.upper())
        info = t.info
        hist = t.history(period="1d")
        price = info.get("currentPrice") or info.get("regularMarketPrice") or (hist["Close"].iloc[-1] if not hist.empty else "N/A")
        change = info.get("regularMarketChangePercent", 0)
        name   = info.get("shortName", symbol)
        market_cap = info.get("marketCap", 0)
        mc_str = f"${market_cap/1e9:.1f}B" if market_cap else "N/A"
        return (
            f"📈 {name} ({symbol.upper()})\n"
            f"Price: ${price:.2f}\n"
            f"Change: {change:+.2f}%\n"
            f"Market Cap: {mc_str}\n"
            f"52W High: ${info.get('fiftyTwoWeekHigh','N/A')}\n"
            f"52W Low: ${info.get('fiftyTwoWeekLow','N/A')}"
        )
    except ImportError:
        return "yfinance not installed. Run: pip install yfinance"
    except Exception as e:
        return f"Stock error for {symbol}: {e}"

def get_multiple_stocks(symbols):
    """Get multiple stocks at once."""
    results = []
    for s in symbols:
        results.append(get_stock(s))
    return "\n\n".join(results)

def get_crypto(symbol):
    """Get crypto price via CoinGecko (free API)."""
    try:
        coin_map = {
            "BTC":"bitcoin", "ETH":"ethereum", "BNB":"binancecoin",
            "SOL":"solana", "ADA":"cardano", "DOGE":"dogecoin",
            "XRP":"ripple", "DOT":"polkadot", "MATIC":"matic-network"
        }
        coin_id = coin_map.get(symbol.upper(), symbol.lower())
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd&include_24hr_change=true"
        r = requests.get(url, timeout=8)
        data = r.json()
        if coin_id in data:
            price  = data[coin_id]["usd"]
            change = data[coin_id].get("usd_24h_change", 0)
            return f"₿ {symbol.upper()}: ${price:,.2f} ({change:+.2f}% 24h)"
        return f"Could not find crypto: {symbol}"
    except Exception as e:
        return f"Crypto error: {e}"

# ── NEWS ──────────────────────────────────────────────────────────────────────
def get_news(topic=None, count=5):
    """Get latest news via NewsAPI or RSS fallback."""
    try:
        news_api_key = os.getenv("NEWS_API_KEY", "")
        if news_api_key:
            url = "https://newsapi.org/v2/top-headlines"
            params = {"apiKey": news_api_key, "pageSize": count}
            if topic:
                params["q"] = topic
            else:
                params["country"] = "us"
            r = requests.get(url, params=params, timeout=8)
            articles = r.json().get("articles", [])
            if articles:
                lines = []
                for i, a in enumerate(articles[:count], 1):
                    lines.append(f"{i}. {a['title']}\n   Source: {a['source']['name']}")
                return "\n\n".join(lines)

        # Fallback: RSS from BBC
        import xml.etree.ElementTree as ET
        feeds = {
            None: "http://feeds.bbci.co.uk/news/rss.xml",
            "tech": "http://feeds.bbci.co.uk/news/technology/rss.xml",
            "business": "http://feeds.bbci.co.uk/news/business/rss.xml",
            "sports": "http://feeds.bbci.co.uk/sport/rss.xml",
        }
        feed_url = feeds.get(topic.lower() if topic else None, feeds[None])
        r = requests.get(feed_url, timeout=8)
        root = ET.fromstring(r.content)
        items = root.findall(".//item")[:count]
        lines = []
        for i, item in enumerate(items, 1):
            title = item.findtext("title", "")
            lines.append(f"{i}. {title}")
        return "📰 Latest News:\n" + "\n".join(lines)
    except Exception as e:
        return f"News error: {e}"

# ── WEATHER (Detailed) ────────────────────────────────────────────────────────
def get_weather(city, days=1):
    """Detailed weather via wttr.in (no API key needed)."""
    try:
        url = f"https://wttr.in/{city.replace(' ','+')}?format=j1"
        r = requests.get(url, timeout=8)
        data = r.json()
        current = data["current_condition"][0]
        weather_desc = current["weatherDesc"][0]["value"]
        temp_c  = current["temp_C"]
        feels_c = current["FeelsLikeC"]
        humidity= current["humidity"]
        wind    = current["windspeedKmph"]
        uv      = current.get("uvIndex", "N/A")
        visibility = current.get("visibility", "N/A")

        result = (
            f"🌤️ Weather in {city}:\n"
            f"Condition: {weather_desc}\n"
            f"Temperature: {temp_c}°C (Feels like {feels_c}°C)\n"
            f"Humidity: {humidity}%\n"
            f"Wind: {wind} km/h\n"
            f"UV Index: {uv}\n"
            f"Visibility: {visibility} km"
        )

        if days > 1:
            forecasts = data.get("weather", [])[:days]
            result += "\n\n📅 Forecast:"
            for day in forecasts:
                date = day["date"]
                maxC = day["maxtempC"]
                minC = day["mintempC"]
                desc = day["hourly"][4]["weatherDesc"][0]["value"]
                result += f"\n{date}: {desc}, {minC}°C – {maxC}°C"

        return result
    except Exception as e:
        return f"Weather error: {e}"

# ── INTERNET SPEED ────────────────────────────────────────────────────────────
def speed_test():
    """Test internet speed."""
    try:
        import speedtest
        st = speedtest.Speedtest()
        st.get_best_server()
        down = st.download() / 1e6
        up   = st.upload() / 1e6
        ping = st.results.ping
        return f"🌐 Internet Speed:\nDownload: {down:.1f} Mbps\nUpload: {up:.1f} Mbps\nPing: {ping:.0f} ms"
    except ImportError:
        # Fallback: simple ping
        return run_simple_speed()
    except Exception as e:
        return f"Speed test error: {e}"

def run_simple_speed():
    try:
        import time, urllib.request
        url = "http://speedtest.tele2.net/1MB.zip"
        start = time.time()
        urllib.request.urlretrieve(url, os.devnull)
        elapsed = time.time() - start
        speed = 8 / elapsed  # Mbps
        return f"🌐 Approx Download Speed: {speed:.1f} Mbps"
    except:
        return "Speed test unavailable."

# ── CAMERA ───────────────────────────────────────────────────────────────────
def take_photo(save_path=None):
    """Take a photo using webcam."""
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            return "No camera found."
        ret, frame = cap.read()
        cap.release()
        if not ret:
            return "Failed to capture photo."
        path = save_path or os.path.join(
            os.path.expanduser("~"),
            f"jarvis_photo_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        )
        cv2.imwrite(path, frame)
        return f"📷 Photo saved: {path}"
    except ImportError:
        return "opencv not installed. Run: pip install opencv-python"
    except Exception as e:
        return f"Camera error: {e}"

def detect_faces():
    """Detect faces using webcam + OpenCV."""
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        ret, frame = cap.read()
        cap.release()
        if not ret:
            return "Camera not available."
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)
        return f"👤 Detected {len(faces)} face(s) in webcam view."
    except Exception as e:
        return f"Face detection error: {e}"

# ── WIKIPEDIA ─────────────────────────────────────────────────────────────────
def wikipedia_search(query, sentences=3):
    """Search Wikipedia using REST API (no extra deps needed)."""
    try:
        r = requests.get(
            "https://en.wikipedia.org/api/rest_v1/page/summary/" + query.replace(" ", "_"),
            headers={"User-Agent": "JARVIS/6.0"},
            timeout=8
        )
        data = r.json()
        if "title" not in data:
            return f"No Wikipedia page found for: {query}"
        extract = data.get("extract", "No summary available.")
        # Trim to requested sentences
        sents = extract.split(". ")[:sentences]
        summary = ". ".join(sents) + ("." if not sents[-1].endswith(".") else "")
        url = data.get("content_urls", {}).get("desktop", {}).get("page", "")
        return f"📖 Wikipedia — {data['title']}:\n{summary}\nURL: {url}"
    except Exception as e:
        return f"Wikipedia error: {e}"

# ── MATH & UNIT CONVERSION ────────────────────────────────────────────────────
def calculate(expression):
    """Safe math evaluator."""
    try:
        allowed = set("0123456789+-*/().% ")
        clean = expression.replace("^","**").replace("x","*")
        if not all(c in allowed or c.isalpha() for c in clean):
            return "Invalid expression."
        result = eval(clean, {"__builtins__": {}}, {
            "sin": math.sin, "cos": math.cos, "tan": math.tan,
            "sqrt": math.sqrt, "log": math.log, "pi": math.pi,
            "e": math.e, "abs": abs, "round": round
        })
        return f"🧮 {expression} = {result}"
    except Exception as e:
        return f"Math error: {e}"

def convert_units(value, from_unit, to_unit):
    """Convert between common units."""
    try:
        conversions = {
            # Length
            ("km","miles"): 0.621371, ("miles","km"): 1.60934,
            ("m","ft"): 3.28084, ("ft","m"): 0.3048,
            ("cm","inch"): 0.393701, ("inch","cm"): 2.54,
            # Weight
            ("kg","lbs"): 2.20462, ("lbs","kg"): 0.453592,
            ("g","oz"): 0.035274, ("oz","g"): 28.3495,
            # Temperature handled separately
            # Volume
            ("liter","gallon"): 0.264172, ("gallon","liter"): 3.78541,
            # Speed
            ("kmh","mph"): 0.621371, ("mph","kmh"): 1.60934,
            ("ms","kmh"): 3.6, ("kmh","ms"): 0.277778,
            # Data
            ("mb","gb"): 0.001, ("gb","mb"): 1000,
            ("gb","tb"): 0.001, ("tb","gb"): 1000,
            ("kb","mb"): 0.001, ("mb","kb"): 1000,
        }
        f, t = from_unit.lower(), to_unit.lower()
        # Temperature
        if f == "celsius" and t == "fahrenheit":
            r = value * 9/5 + 32
        elif f == "fahrenheit" and t == "celsius":
            r = (value - 32) * 5/9
        elif f == "celsius" and t == "kelvin":
            r = value + 273.15
        elif f == "kelvin" and t == "celsius":
            r = value - 273.15
        elif (f,t) in conversions:
            r = value * conversions[(f,t)]
        else:
            return f"Don't know how to convert {from_unit} to {to_unit}."
        return f"🔄 {value} {from_unit} = {r:.4f} {to_unit}"
    except Exception as e:
        return f"Conversion error: {e}"

# ── CURRENCY CONVERSION ───────────────────────────────────────────────────────
def convert_currency(amount, from_cur, to_cur):
    """Live currency conversion via free API."""
    try:
        url = f"https://api.exchangerate-api.com/v4/latest/{from_cur.upper()}"
        r = requests.get(url, timeout=8)
        data = r.json()
        rate = data["rates"].get(to_cur.upper())
        if not rate:
            return f"Unknown currency: {to_cur}"
        result = amount * rate
        return f"💱 {amount} {from_cur.upper()} = {result:.2f} {to_cur.upper()}"
    except Exception as e:
        return f"Currency error: {e}"

# ── QR CODE ───────────────────────────────────────────────────────────────────
def generate_qr(data, save_path=None):
    """Generate a QR code."""
    try:
        import qrcode
        qr = qrcode.make(data)
        path = save_path or os.path.join(
            os.path.expanduser("~"),
            f"jarvis_qr_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        )
        qr.save(path)
        return f"📱 QR code saved: {path}"
    except ImportError:
        return "qrcode not installed. Run: pip install qrcode[pil]"
    except Exception as e:
        return f"QR error: {e}"

# ── PASSWORD GENERATOR ────────────────────────────────────────────────────────
def generate_password(length=16, include_symbols=True):
    """Generate a strong random password."""
    chars = string.ascii_letters + string.digits
    if include_symbols:
        chars += "!@#$%^&*()_+-=[]{}|;:,.<>?"
    pwd = "".join(random.choices(chars, k=length))
    strength = "Strong 💪" if length >= 12 and include_symbols else "Medium ⚡"
    return f"🔑 Generated Password ({strength}): {pwd}"

# ── NETWORK & IP INFO ─────────────────────────────────────────────────────────
def get_public_ip():
    try:
        r = requests.get("https://api.ipify.org?format=json", timeout=5)
        ip = r.json()["ip"]
        # Get location
        loc = requests.get(f"https://ipapi.co/{ip}/json/", timeout=5).json()
        return (
            f"🌍 Public IP: {ip}\n"
            f"Location: {loc.get('city','?')}, {loc.get('country_name','?')}\n"
            f"ISP: {loc.get('org','?')}\n"
            f"Timezone: {loc.get('timezone','?')}"
        )
    except Exception as e:
        return f"IP error: {e}"

def ping_host(host):
    """Ping a host and return result."""
    try:
        if SYSTEM == "Windows":
            result = subprocess.run(["ping","-n","4",host], capture_output=True, text=True, timeout=10)
        else:
            result = subprocess.run(["ping","-c","4",host], capture_output=True, text=True, timeout=10)
        return result.stdout[:500] or result.stderr[:300]
    except Exception as e:
        return f"Ping error: {e}"

# ── POMODORO TIMER ────────────────────────────────────────────────────────────
_pomodoro_thread = None
_pomodoro_active = False

def start_pomodoro(work_minutes=25, break_minutes=5):
    """Start a Pomodoro timer with notification."""
    global _pomodoro_active
    _pomodoro_active = True

    def _run():
        time.sleep(work_minutes * 60)
        if _pomodoro_active:
            _notify("JARVIS Pomodoro", f"Work session done! Take a {break_minutes}-min break.")
            time.sleep(break_minutes * 60)
            if _pomodoro_active:
                _notify("JARVIS Pomodoro", "Break over! Back to work.")

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    return f"⏱️ Pomodoro started: {work_minutes} min work, {break_minutes} min break."

def _notify(title, message):
    try:
        from plyer import notification
        notification.notify(title=title, message=message, timeout=10)
    except:
        print(f"\n🔔 {title}: {message}")

# ── YOUTUBE SEARCH ────────────────────────────────────────────────────────────
def youtube_search(query):
    """Open YouTube search in browser."""
    import webbrowser
    url = f"https://www.youtube.com/results?search_query={query.replace(' ','+')}"
    webbrowser.open(url)
    return f"🎬 Opened YouTube search: {query}"

def play_youtube(query):
    """Play first YouTube result (opens browser)."""
    import webbrowser
    url = f"https://www.youtube.com/results?search_query={query.replace(' ','+')}"
    webbrowser.open(url)
    return f"▶️ Playing YouTube: {query}"

# ── DICTIONARY ────────────────────────────────────────────────────────────────
def define_word(word):
    """Get word definition from Free Dictionary API."""
    try:
        r = requests.get(f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}", timeout=8)
        data = r.json()
        if isinstance(data, list):
            entry = data[0]
            meanings = entry.get("meanings", [])
            result = f"📚 {word.capitalize()}:\n"
            for m in meanings[:2]:
                part = m.get("partOfSpeech","")
                defs = m.get("definitions",[])
                if defs:
                    result += f"\n({part}) {defs[0]['definition']}"
                    if defs[0].get("example"):
                        result += f'\n   Example: "{defs[0]["example"]}"'
            return result
        return f"No definition found for: {word}"
    except Exception as e:
        return f"Dictionary error: {e}"

# ── TRANSLATION ───────────────────────────────────────────────────────────────
def translate_text(text, target_lang="bn", source_lang="en"):
    """Translate text using MyMemory free API."""
    try:
        url = "https://api.mymemory.translated.net/get"
        langpair = f"{source_lang}|{target_lang}"
        r = requests.get(url, params={"q": text, "langpair": langpair}, timeout=8)
        result = r.json()["responseData"]["translatedText"]
        return f"🌐 Translation ({source_lang}→{target_lang}): {result}"
    except Exception as e:
        return f"Translation error: {e}"

# ── COUNTDOWN TIMER ───────────────────────────────────────────────────────────
def set_timer(seconds, label="Timer"):
    """Set a countdown timer with notification."""
    def _run():
        time.sleep(seconds)
        _notify(f"JARVIS — {label}", f"⏰ {label} finished! ({seconds}s)")
        print(f"\n🔔 JARVIS: {label} done!")
    threading.Thread(target=_run, daemon=True).start()
    return f"⏰ Timer set: {label} — {seconds} seconds."

# ── FILE COMPRESSION ──────────────────────────────────────────────────────────
def compress_files(files_or_folder, output_zip=None):
    """Zip files or a folder."""
    try:
        import zipfile
        output = output_zip or os.path.join(
            os.path.expanduser("~"),
            f"jarvis_archive_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
        )
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zf:
            if isinstance(files_or_folder, str):
                files_or_folder = [files_or_folder]
            for item in files_or_folder:
                item = os.path.expanduser(item)
                if os.path.isdir(item):
                    for root, _, files in os.walk(item):
                        for f in files:
                            zf.write(os.path.join(root,f))
                elif os.path.isfile(item):
                    zf.write(item)
        return f"📦 Compressed to: {output}"
    except Exception as e:
        return f"Compression error: {e}"

def extract_zip(zip_path, extract_to=None):
    """Extract a zip file."""
    try:
        import zipfile
        extract_to = extract_to or os.path.dirname(zip_path)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extract_to)
        return f"📂 Extracted to: {extract_to}"
    except Exception as e:
        return f"Extract error: {e}"

# ── AUTO CODE RUNNER ──────────────────────────────────────────────────────────
def run_code(code, language="python"):
    """Run code in any language."""
    try:
        lang = language.lower()
        if lang in ["python","py"]:
            import tempfile
            tmp = tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False)
            tmp.write(code); tmp.close()
            result = subprocess.run([sys.executable, tmp.name],
                                    capture_output=True, text=True, timeout=30)
            os.unlink(tmp.name)
            return (result.stdout or result.stderr or "No output.")[:2000]

        elif lang in ["javascript","js","node"]:
            tmp = tempfile.NamedTemporaryFile(suffix=".js", mode="w", delete=False)
            tmp.write(code); tmp.close()
            result = subprocess.run(["node", tmp.name],
                                    capture_output=True, text=True, timeout=30)
            os.unlink(tmp.name)
            return (result.stdout or result.stderr or "No output.")[:2000]

        elif lang in ["bash","sh","shell"]:
            result = subprocess.run(code, shell=True, capture_output=True, text=True, timeout=30)
            return (result.stdout or result.stderr or "Done.")[:2000]

        else:
            return f"Language '{language}' not supported yet. Supported: python, javascript, bash"
    except Exception as e:
        return f"Code run error: {e}"

# ── SYSTEM MONITORING ─────────────────────────────────────────────────────────
def monitor_system(threshold_cpu=80, threshold_ram=85):
    """Check if system is under stress."""
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=1)
        ram = psutil.virtual_memory().percent
        alerts = []
        if cpu > threshold_cpu:
            alerts.append(f"⚠️ CPU is HIGH: {cpu}%")
        if ram > threshold_ram:
            alerts.append(f"⚠️ RAM is HIGH: {ram}%")
        if alerts:
            return "\n".join(alerts)
        return f"✅ System healthy — CPU: {cpu}%, RAM: {ram}%"
    except ImportError:
        return "psutil not installed."

def get_disk_usage(path="/"):
    try:
        import psutil
        disk = psutil.disk_usage(path)
        return (
            f"💾 Disk ({path}):\n"
            f"Total: {disk.total/1e9:.1f} GB\n"
            f"Used:  {disk.used/1e9:.1f} GB ({disk.percent}%)\n"
            f"Free:  {disk.free/1e9:.1f} GB"
        )
    except Exception as e:
        return f"Disk error: {e}"

# ── DATE & TIME UTILS ─────────────────────────────────────────────────────────
def get_datetime_info(timezone=None):
    try:
        import pytz
        tz = pytz.timezone(timezone) if timezone else pytz.timezone("Asia/Dhaka")
        now = datetime.datetime.now(tz)
        return (
            f"🕐 Date & Time ({timezone or 'Dhaka'}):\n"
            f"Date: {now.strftime('%A, %B %d, %Y')}\n"
            f"Time: {now.strftime('%I:%M:%S %p')}\n"
            f"Week: Week {now.isocalendar()[1]} of {now.year}\n"
            f"Day of year: {now.timetuple().tm_yday}"
        )
    except Exception as e:
        now = datetime.datetime.now()
        return f"Date: {now.strftime('%A, %B %d, %Y')}\nTime: {now.strftime('%I:%M:%S %p')}"

def days_until(date_str):
    """How many days until a date (YYYY-MM-DD)."""
    try:
        target = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
        today  = datetime.date.today()
        delta  = (target - today).days
        if delta > 0:
            return f"📅 {delta} days until {date_str}"
        elif delta == 0:
            return f"📅 {date_str} is TODAY!"
        else:
            return f"📅 {date_str} was {abs(delta)} days ago."
    except Exception as e:
        return f"Date error: {e}"

# ── JOKE / FUN ────────────────────────────────────────────────────────────────
def get_joke():
    try:
        r = requests.get("https://official-joke-api.appspot.com/random_joke", timeout=5)
        j = r.json()
        return f"😄 {j['setup']}\n...{j['punchline']}"
    except:
        jokes = [
            "Why do programmers prefer dark mode? Because light attracts bugs!",
            "A SQL query walks into a bar, walks up to two tables and asks... 'Can I join you?'",
            "Why did the programmer quit his job? Because he didn't get arrays!",
        ]
        return f"😄 {random.choice(jokes)}"

def get_quote():
    try:
        r = requests.get("https://zenquotes.io/api/random", timeout=5)
        data = r.json()[0]
        return f'💭 "{data["q"]}" — {data["a"]}'
    except:
        quotes = [
            '"The only way to do great work is to love what you do." — Steve Jobs',
            '"Code is like humor. When you have to explain it, it\'s bad." — Cory House',
            '"First, solve the problem. Then, write the code." — John Johnson',
        ]
        return random.choice(quotes)

# ── CLIPBOARD HISTORY ─────────────────────────────────────────────────────────
_clipboard_history = []

def save_clipboard_snapshot():
    try:
        import pyperclip
        content = pyperclip.paste()
        if content and (not _clipboard_history or _clipboard_history[-1] != content):
            _clipboard_history.append(content)
            if len(_clipboard_history) > 50:
                _clipboard_history.pop(0)
        return f"Clipboard saved. History: {len(_clipboard_history)} items."
    except Exception as e:
        return f"Clipboard error: {e}"

def get_clipboard_history(n=5):
    if not _clipboard_history:
        return "No clipboard history yet."
    items = _clipboard_history[-n:]
    return "\n".join(f"{i+1}. {item[:100]}" for i, item in enumerate(items))


# ── FEATURES TOOL LIST (for LLM) ──────────────────────────────────────────────
FEATURE_TOOLS = [
    {"type":"function","function":{"name":"send_email","description":"Send an email to someone.","parameters":{"type":"object","properties":{"to":{"type":"string"},"subject":{"type":"string"},"body":{"type":"string"}},"required":["to","subject","body"]}}},
    {"type":"function","function":{"name":"read_emails","description":"Read latest emails from Gmail inbox.","parameters":{"type":"object","properties":{"count":{"type":"integer"}}}}},
    {"type":"function","function":{"name":"get_stock","description":"Get live stock price for a symbol like AAPL, TSLA, GOOGL, MSFT.","parameters":{"type":"object","properties":{"symbol":{"type":"string"}},"required":["symbol"]}}},
    {"type":"function","function":{"name":"get_crypto","description":"Get live cryptocurrency price like BTC, ETH, SOL, DOGE, XRP.","parameters":{"type":"object","properties":{"symbol":{"type":"string"}},"required":["symbol"]}}},
    {"type":"function","function":{"name":"get_news","description":"Get latest news headlines. Optional topic like tech, business, sports.","parameters":{"type":"object","properties":{"topic":{"type":"string"},"count":{"type":"integer"}}}}},
    {"type":"function","function":{"name":"get_weather","description":"Get detailed weather for a city with optional forecast days.","parameters":{"type":"object","properties":{"city":{"type":"string"},"days":{"type":"integer"}},"required":["city"]}}},
    {"type":"function","function":{"name":"wikipedia_search","description":"Search Wikipedia for information about any topic.","parameters":{"type":"object","properties":{"query":{"type":"string"},"sentences":{"type":"integer"}},"required":["query"]}}},
    {"type":"function","function":{"name":"calculate","description":"Solve any math expression. Supports +,-,*,/,sqrt,sin,cos,log,pi,e,pow.","parameters":{"type":"object","properties":{"expression":{"type":"string"}},"required":["expression"]}}},
    {"type":"function","function":{"name":"convert_units","description":"Convert between units: km/miles, kg/lbs, celsius/fahrenheit, liters/gallons, etc.","parameters":{"type":"object","properties":{"value":{"type":"number"},"from_unit":{"type":"string"},"to_unit":{"type":"string"}},"required":["value","from_unit","to_unit"]}}},
    {"type":"function","function":{"name":"convert_currency","description":"Convert between currencies like USD, BDT, EUR, GBP, JPY.","parameters":{"type":"object","properties":{"amount":{"type":"number"},"from_cur":{"type":"string"},"to_cur":{"type":"string"}},"required":["amount","from_cur","to_cur"]}}},
    {"type":"function","function":{"name":"generate_password","description":"Generate a strong random password.","parameters":{"type":"object","properties":{"length":{"type":"integer"},"include_symbols":{"type":"boolean"}}}}},
    {"type":"function","function":{"name":"youtube_search","description":"Search YouTube and open results in browser.","parameters":{"type":"object","properties":{"query":{"type":"string"}},"required":["query"]}}},
    {"type":"function","function":{"name":"define_word","description":"Get the dictionary definition of a word.","parameters":{"type":"object","properties":{"word":{"type":"string"}},"required":["word"]}}},
    {"type":"function","function":{"name":"translate_text","description":"Translate text. target_lang: en, fr, es, de, ar, bn, hi, zh. source_lang default en.","parameters":{"type":"object","properties":{"text":{"type":"string"},"target_lang":{"type":"string"},"source_lang":{"type":"string"}},"required":["text","target_lang"]}}},
    {"type":"function","function":{"name":"get_public_ip","description":"Get public IP address and location info.","parameters":{"type":"object","properties":{}}}},
    {"type":"function","function":{"name":"get_joke","description":"Tell a funny joke.","parameters":{"type":"object","properties":{}}}},
    {"type":"function","function":{"name":"get_quote","description":"Get an inspirational or motivational quote.","parameters":{"type":"object","properties":{}}}},
    {"type":"function","function":{"name":"set_timer","description":"Set a countdown timer with a label. Time in seconds.","parameters":{"type":"object","properties":{"seconds":{"type":"integer"},"label":{"type":"string"}},"required":["seconds"]}}},
    {"type":"function","function":{"name":"start_pomodoro","description":"Start a Pomodoro work/break timer.","parameters":{"type":"object","properties":{"work_minutes":{"type":"integer"},"break_minutes":{"type":"integer"}}}}},
    {"type":"function","function":{"name":"get_datetime_info","description":"Get current date, time, day of week, week number for a timezone.","parameters":{"type":"object","properties":{"timezone":{"type":"string"}}}}},
    {"type":"function","function":{"name":"days_until","description":"Calculate how many days until a future date in YYYY-MM-DD format.","parameters":{"type":"object","properties":{"date_str":{"type":"string"}},"required":["date_str"]}}},
    {"type":"function","function":{"name":"take_photo","description":"Take a photo with the webcam and save it.","parameters":{"type":"object","properties":{"save_path":{"type":"string"}}}}},
    {"type":"function","function":{"name":"monitor_system","description":"Check if CPU or RAM is under stress and get a health report.","parameters":{"type":"object","properties":{}}}},
    {"type":"function","function":{"name":"run_code","description":"Run code in Python, JavaScript, or Bash and return the output.","parameters":{"type":"object","properties":{"code":{"type":"string"},"language":{"type":"string"}},"required":["code"]}}},
    {"type":"function","function":{"name":"ping_host","description":"Ping a hostname or IP address to check if it is reachable.","parameters":{"type":"object","properties":{"host":{"type":"string"}},"required":["host"]}}},
    {"type":"function","function":{"name":"compress_files","description":"Compress files or a folder into a zip archive.","parameters":{"type":"object","properties":{"files_or_folder":{"type":"string"},"output_zip":{"type":"string"}},"required":["files_or_folder"]}}},
    {"type":"function","function":{"name":"generate_qr","description":"Generate a QR code for any text, URL, or data.","parameters":{"type":"object","properties":{"data":{"type":"string"}},"required":["data"]}}},
    {"type":"function","function":{"name":"send_whatsapp","description":"Send a WhatsApp message to a phone number with country code.","parameters":{"type":"object","properties":{"phone":{"type":"string"},"message":{"type":"string"}},"required":["phone","message"]}}},
    {"type":"function","function":{"name":"get_disk_usage","description":"Get detailed disk space usage for a path.","parameters":{"type":"object","properties":{"path":{"type":"string"}}}}},
    {"type":"function","function":{"name":"speed_test","description":"Test internet download and upload speed.","parameters":{"type":"object","properties":{}}}},
]

def handle_feature_tool(name, args):
    """Route feature tool calls."""
    mapping = {
        "send_email":        lambda: send_email(args.get("to",""), args.get("subject",""), args.get("body","")),
        "read_emails":       lambda: read_emails(args.get("count",5)),
        "send_whatsapp":     lambda: send_whatsapp(args.get("phone",""), args.get("message","")),
        "get_stock":         lambda: get_stock(args.get("symbol","")),
        "get_crypto":        lambda: get_crypto(args.get("symbol","")),
        "get_news":          lambda: get_news(args.get("topic"), args.get("count",5)),
        "get_weather":       lambda: get_weather(args.get("city","Dhaka"), args.get("days",1)),
        "wikipedia_search":  lambda: wikipedia_search(args.get("query",""), args.get("sentences",3)),
        "calculate":         lambda: calculate(args.get("expression","")),
        "convert_units":     lambda: convert_units(args.get("value",0), args.get("from_unit",""), args.get("to_unit","")),
        "convert_currency":  lambda: convert_currency(args.get("amount",0), args.get("from_cur",""), args.get("to_cur","")),
        "generate_password": lambda: generate_password(args.get("length",16), args.get("include_symbols",True)),
        "youtube_search":    lambda: youtube_search(args.get("query","")),
        "define_word":       lambda: define_word(args.get("word","")),
        "translate_text":    lambda: translate_text(args.get("text",""), args.get("target_lang","bn"), args.get("source_lang","en")),
        "get_public_ip":     lambda: get_public_ip(),
        "get_joke":          lambda: get_joke(),
        "get_quote":         lambda: get_quote(),
        "set_timer":         lambda: set_timer(args.get("seconds",60), args.get("label","Timer")),
        "start_pomodoro":    lambda: start_pomodoro(args.get("work_minutes",25), args.get("break_minutes",5)),
        "get_datetime_info": lambda: get_datetime_info(args.get("timezone")),
        "days_until":        lambda: days_until(args.get("date_str","")),
        "take_photo":        lambda: take_photo(args.get("save_path")),
        "monitor_system":    lambda: monitor_system(),
        "run_code":          lambda: run_code(args.get("code",""), args.get("language","python")),
        "ping_host":         lambda: ping_host(args.get("host","")),
        "compress_files":    lambda: compress_files(args.get("files_or_folder",""), args.get("output_zip")),
        "generate_qr":       lambda: generate_qr(args.get("data","")),
        "get_disk_usage":    lambda: get_disk_usage(args.get("path","/")),
        "speed_test":        lambda: speed_test(),
    }
    fn = mapping.get(name)
    if fn:
        return fn()
    return f"Unknown feature tool: {name}"
