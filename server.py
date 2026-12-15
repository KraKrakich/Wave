#!/usr/bin/env python3
"""
wave · Тайный Санта — Telegram Mini App.

    pip install flask yt-dlp requests      (+ установить ffmpeg)

    export BOT_TOKEN="123456:ABC..."            # токен от @BotFather
    export PUBLIC_URL="https://xxxx.trycloudflare.com"   # https-адрес сервера
    export ALLOWED_IDS="111,222"                # (необязательно) только эти Telegram ID
    python server.py
"""
import hashlib
import hmac
import json
import os
import random
import time
from urllib.parse import parse_qsl, quote

import requests
from flask import Flask, abort, g, jsonify, request, send_file, send_from_directory
from yt_dlp import YoutubeDL

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
os.makedirs(CACHE, exist_ok=True)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
PUBLIC_URL = os.environ.get("PUBLIC_URL") or os.environ.get("RENDER_EXTERNAL_URL", "")
ALLOWED = {int(x) for x in os.environ.get("ALLOWED_IDS", "").split(",") if x.strip()}

RANDOM_QUERIES = [
    "tiktok viral song 2026", "tiktok trending song", "tiktok hits playlist",
    "новогодние песни тикток", "русские песни из тикток",
    "tiktok christmas songs", "tiktok sped up songs", "tiktok remix hit",
]

app = Flask(__name__)

# ytsearch — YouTube (лучше с домашнего IP), scsearch — SoundCloud (реже блокирует серверы)
SEARCH = os.environ.get("SEARCH_PROVIDER", "ytsearch")
if SEARCH not in ("ytsearch", "scsearch"):
    SEARCH = "ytsearch"


def base_opts():
    """Общие настройки yt-dlp; если есть cookies.txt — используем его."""
    opts = {"quiet": True, "no_warnings": True}
    for path in (os.path.join(HERE, "cookies.txt"), "/etc/secrets/cookies.txt"):
        if os.path.exists(path):
            opts["cookiefile"] = path
            break
    return opts


# ---------- проверка, что запрос пришёл из Telegram ----------
def check_init(init):
    data = dict(parse_qsl(init, keep_blank_values=True))
    got = data.pop("hash", "")
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    want = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(want, got):
        return None
    if time.time() - int(data.get("auth_date", 0)) > 86400:
        return None
    return json.loads(data.get("user", "{}"))


@app.before_request
def guard():
    if not request.path.startswith("/api/") or not BOT_TOKEN:
        return
    user = check_init(request.headers.get("X-Init", ""))
    if not user or (ALLOWED and user.get("id") not in ALLOWED):
        abort(401)
    g.user = user


# ---------- yt-dlp ----------
def yt_search(query, n=12):
    opts = {**base_opts(), "extract_flat": True}
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"{SEARCH}{n}:{query}", download=False)
    out = []
    for e in info.get("entries") or []:
        if not e or not e.get("url"):
            continue
        thumbs = e.get("thumbnails") or []
        out.append({
            "title": e.get("title") or "без названия",
            "artist": e.get("channel") or e.get("uploader") or "",
            "url": e["url"],
            "thumb": thumbs[-1]["url"] if thumbs else "",
            "dur": int(e["duration"]) if e.get("duration") else 0,
        })
    return out


def grab(url):
    """Скачивает звук в mp3, возвращает (путь, название, исполнитель, длительность)."""
    if not url.startswith(("http://", "https://")):
        abort(400)
    opts = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(CACHE, "%(id)s.%(ext)s"),
        "postprocessors": [{"key": "FFmpegExtractAudio",
                            "preferredcodec": "mp3", "preferredquality": "192"}],
        "noplaylist": True, **base_opts(),
    }
    try:
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except Exception:
        abort(502)
    return (os.path.join(CACHE, f"{info['id']}.mp3"),
            info.get("title") or "track",
            info.get("uploader") or info.get("channel") or "",
            int(info.get("duration") or 0))


# ---------- маршруты ----------
@app.get("/")
def index():
    return send_from_directory(HERE, "index.html")


@app.get("/health")
def health():
    return "ok"


@app.get("/api/search")
def api_search():
    q = request.args.get("q", "").strip()
    return jsonify(yt_search(q) if q else [])


@app.get("/api/random")
def api_random():
    found = yt_search(random.choice(RANDOM_QUERIES), n=30)
    if not found:
        abort(404)
    return jsonify(random.choice(found))


@app.get("/api/dl")
def api_dl():
    path, title, _, _ = grab(request.args.get("url", ""))
    resp = send_file(path, mimetype="audio/mpeg", download_name=f"{title}.mp3")
    resp.headers["X-Title"] = quote(title)
    resp.headers["Access-Control-Expose-Headers"] = "X-Title"
    return resp


@app.post("/api/send")
def api_send():
    """Бот присылает песню в личный чат с пользователем."""
    if not BOT_TOKEN or not getattr(g, "user", None):
        abort(400)
    path, title, artist, dur = grab((request.get_json(silent=True) or {}).get("url", ""))
    with open(path, "rb") as f:
        r = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendAudio",
            data={"chat_id": g.user["id"], "title": title,
                  "performer": artist, "duration": dur},
            files={"audio": (f"{title}.mp3", f, "audio/mpeg")},
            timeout=120,
        )
    if not r.ok:
        abort(502)
    return jsonify(ok=True)


def setup_menu_button():
    """Кнопка «🎅 wave» рядом с полем ввода в чате с ботом."""
    r = requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/setChatMenuButton",
        json={"menu_button": {"type": "web_app", "text": "🎅 wave",
                              "web_app": {"url": PUBLIC_URL}}},
        timeout=20,
    )
    print("Кнопка меню бота:", "ок" if r.ok else r.text)


if BOT_TOKEN and PUBLIC_URL:
    setup_menu_button()
elif not BOT_TOKEN:
    print("⚠️  BOT_TOKEN не задан — проверка Telegram выключена (режим теста).")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
