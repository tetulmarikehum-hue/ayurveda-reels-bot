"""Ayurveda reels bot (manual run).  Gyan + tips + classical formulations (yog) as animated classroom reels.

Usage (local or GitHub Actions):
    python main.py [mode] [query]       mode = rotate (default: yog→gyan→tips) | random | yog | gyan | tips | next
    MODE=yog QUERY="अभयारिष्ट" COUNT=2 python main.py
Env: DRY_RUN=1 (build only, no Telegram/history), OFFLINE_DEMO=1 (fake voice, no internet),
     TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID (optional), PLAY_STORE_URL, CUSTOM_TEXT.
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import random
import re
import subprocess
import sys
import time
import wave
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image

import animator
import audiomix
import themes
import visuals as V
from characters import build_all as build_characters
from content import gyan as C_GYAN, pharma as C_PHARMA, preloaded as C_PRE, tips as C_TIPS, yog as C_YOG
import requests
from textutil import normalize_for_tts, tts_pronounce, validate_line, validate_script

ROOT = Path(__file__).parent
HISTORY_FILE = ROOT / "history.json"
WORK_DIR = ROOT / "build"
ASSETS = ROOT / "assets"

DRY_RUN = os.getenv("DRY_RUN", "") == "1"
OFFLINE_DEMO = os.getenv("OFFLINE_DEMO", "") == "1"
SKIP_DELIVERY = DRY_RUN or OFFLINE_DEMO
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
PLAY_STORE_URL = os.getenv("PLAY_STORE_URL", "https://play.google.com/store/apps/details?id=com.theayurveda.app")
YOUTUBE_CHANNEL_URL = (os.getenv("YOUTUBE_CHANNEL_URL", "").strip() or "https://youtube.com/@ayur07verse")
VIDEO_MODE = os.getenv("VIDEO_MODE", "full").strip().lower()  # full (default, single video) | highlight | both
CUSTOM_TEXT = os.getenv("CUSTOM_TEXT", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free").strip()

VOICES = {
    "vaid": (os.getenv("TTS_VOICE_VAID", "hi-IN-MadhurNeural"), os.getenv("TTS_RATE_VAID", "-4%"), "-2Hz"),
    "chhatra": (os.getenv("TTS_VOICE_CHHATRA", "hi-IN-MadhurNeural"), "+5%", "+14Hz"),
    "chhatra2": (os.getenv("TTS_VOICE_CHHATRA2", "hi-IN-MadhurNeural"), "+3%", "+8Hz"),
    "chhatri": (os.getenv("TTS_VOICE_CHHATRI", "hi-IN-SwaraNeural"), "+4%", "+2Hz"),
}
TONE_PROSODY = {
    "hook": (6, 6), "curious": (4, 5), "excited": (8, 8),
    "warm": (-2, 0), "calm": (-4, -2), "serious": (-6, -4), "warning": (-7, -5),
}
ALLOWED_TONES = set(TONE_PROSODY)
ALLOWED_BGM = {"calm", "warm", "bright", "mystic"}
SR = 24000
LEAD_IN, GAP, TAIL = 0.45, 0.28, 0.9
MAX_REEL_SECONDS = 58.0
CTA_HIGHLIGHT = "कमेंट में अपनी राय लिखें और अगली वीडियो के लिए फॉलो करें!"
CTA_FULL = "इसे सेव कर लें और अगले भाग के लिए फॉलो करें!"
CTA_BAMS = "एग्ज़ाम और ओपीडी रिवीज़न के लिए सेव करें, और पूरे नोट्स के लिए आयुरवर्स ऐप डाउनलोड करें!"
CTA_PUBLIC = "अगले भाग के लिए फॉलो करें, और इसे उस दोस्त को शेयर करें जिसे यह जानना ज़रूरी है!"
BRAND = {
    "yog": "AyurVerse  |  शास्त्रीय योग (BAMS)",
    "gyan": "AyurVerse  |  आयुर्वेद ज्ञान",
    "tips": "AyurVerse  |  सरल स्वास्थ्य सुझाव",
    "pharma": "AyurVerse  |  फार्मा ट्रिक (BAMS)",
}
EMOJI = {"yog": "🪔", "gyan": "📖", "tips": "🌿", "pharma": "💊"}


# ---------------------------------------------------------------- data / history
def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def load_history() -> dict:
    h = load_json(HISTORY_FILE, {})
    h.setdefault("made", [])
    h.setdefault("recent_hooks", [])
    h.setdefault("next_index", {"yog": 0, "gyan": 0, "tips": 0, "pharma": 0})
    return h


def save_history(h: dict) -> None:
    HISTORY_FILE.write_text(json.dumps(h, ensure_ascii=False, indent=1), encoding="utf-8")


def catalogue():
    yogs = C_YOG.usable(C_YOG.load())
    return {"yog": yogs, "gyan": C_GYAN.SCRIPTS, "tips": C_TIPS.SCRIPTS, "pharma": C_PHARMA.load()}


def item_id(kind: str, item: dict) -> str:
    return "yog_" + item["id"].replace(":", "_") if kind == "yog" else item["id"]


def pick(kind: str, cat: dict, history: dict, query: str, mode: str, rng: random.Random):
    """Return (kind, item). Avoids repeats until everything of that kind was used once."""
    q = query.strip()
    if q:
        hits = []
        for k in ([kind] if kind in cat else list(cat)):
            for it in cat[k]:
                iid = item_id(k, it)
                name = it["_name"] if k == "yog" else (it["class_name"] + " " + it["class_hi"] if k == "pharma" else it["title"])
                if q == iid or q == it.get("id") or (q in name):
                    hits.append((k, it))
        if not hits:
            raise SystemExit(f"'{q}' ke liye koi gyan/tips/yog nahi mila.")
        return hits[0]
    if kind == "ig_bams":
        order = ["pharma", "yog", "gyan"]
        prev = history["_batch"][-1] if history.get("_batch") else (history["made"][-1]["kind"] if history["made"] else None)
        kind = order[(order.index(prev) + 1) % len(order)] if prev in order else "pharma"
    elif kind == "yt_public":
        order = ["tips", "gyan"]
        prev = history["_batch"][-1] if history.get("_batch") else (history["made"][-1]["kind"] if history["made"] else None)
        kind = order[(order.index(prev) + 1) % len(order)] if prev in order else "tips"
    elif kind == "growth":
        kind = rng.choices(["tips", "gyan"], weights=[70, 30])[0]
    elif kind == "rotate":
        order = ["yog", "gyan", "tips", "pharma"]
        last = history["made"][-1]["kind"] if history["made"] else None
        kind = order[(order.index(last) + 1) % len(order)] if last in order else "yog"
        if len(history.get("_batch", [])):  # count>1 in one run: keep rotating
            kind = order[(order.index(history["_batch"][-1]) + 1) % len(order)]
    elif kind == "random":
        kind = rng.choices(["yog", "gyan", "tips", "pharma"], weights=[3, 2, 3, 3])[0]
    items = cat[kind]
    done = [m["id"] for m in history["made"] if m.get("kind") == kind]
    if mode == "next":
        i = history["next_index"].get(kind, 0) % len(items)
        return kind, items[i]
    fresh = [it for it in items if item_id(kind, it) not in done]
    if not fresh:
        fresh = [it for it in items if item_id(kind, it) not in done[-max(1, len(items) // 2):]] or items
    # If any fresh item belongs to a numbered series, pick the next episode in sequence.
    def _ep_num(it):
        m = re.match(r"^(\d+)", str(it.get("series_ep", "")).strip())
        return int(m.group(1)) if m else 9999
    series_fresh = [it for it in fresh if it.get("series") and it.get("series_ep")]
    if series_fresh:
        series_fresh.sort(key=lambda it: (str(it.get("series")), _ep_num(it)))
        return kind, series_fresh[0]
    return kind, rng.choice(fresh)


def custom_script(raw: str) -> dict:
    lines = []
    for ln in re.split(r"\n|\|\|", raw):
        m = re.match(r"^\s*(vaid|chhatra2|chhatra|chhatri)\s*[:|]\s*(.+)$", ln.strip(), re.I)
        if m:
            lines.append((m.group(1).lower(), m.group(2).strip(), "intro"))
    if len(lines) < 2:
        raise SystemExit("CUSTOM_TEXT format: har line 'vaid: ...' / 'chhatra: ...' / 'chhatri: ...'")
    first = lines[0][1]
    return {"id": "custom", "kind": "gyan", "title": "आयुर्वेद ज्ञान", "subtitle": "आज का पाठ", "hook_text": first[:60],
            "hook_tag": "रुकिए!", "board_art": "herbs_general", "cards": {"intro": ("आज का पाठ", ["आयुर्वेद ज्ञान"])},
            "lines": lines, "caption": first, "hashtags": ["#आयुर्वेद"]}


# ---------------------------------------------------------------- audio
def probe_duration(path: Path) -> float:
    res = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1",
                          str(path)], capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def decode_pcm(path: Path) -> np.ndarray:
    res = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True)
    return np.frombuffer(res.stdout, dtype=np.int16).astype(np.float32) / 32768.0


async def _speak(text: str, path: Path, voice: str, rate: str, pitch: str) -> None:
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(str(path))


def fake_speech(text: str, who: str) -> np.ndarray:
    n_syll = max(3, len(text.replace(" ", "")) // 2)
    dur_s = 0.17
    out = []
    rnd = np.random.default_rng(len(text))
    base = {"vaid": 140, "chhatra": 210, "chhatra2": 185, "chhatri": 250}[who]
    for _ in range(n_syll):
        t = np.arange(int(SR * dur_s)) / SR
        env = np.sin(np.pi * t / dur_s) ** 2 * rnd.uniform(0.35, 0.9)
        out.append(0.5 * env * np.sin(2 * np.pi * base * rnd.uniform(0.9, 1.2) * t))
        if rnd.random() < 0.15:
            out.append(np.zeros(int(SR * 0.12)))
    return np.concatenate(out).astype(np.float32)


def _gtts_fallback(text: str, who: str, path: Path, rate_val: int) -> np.ndarray:
    from gtts import gTTS
    raw_mp3 = path.with_suffix(".gtts.mp3")
    gTTS(text=text, lang="hi").save(str(raw_mp3))
    pitch_mul = {"vaid": 0.94, "chhatra": 1.12, "chhatra2": 1.05, "chhatri": 1.18}.get(who, 1.0)
    tempo = max(0.8, min(1.5, (1.0 + rate_val / 100.0) / pitch_mul))
    af = f"asetrate={SR}*{pitch_mul:.3f},aresample={SR},atempo={tempo:.3f}"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_mp3), "-af", af, str(path)], check=True)
    raw_mp3.unlink(missing_ok=True)
    return decode_pcm(path)


def speak_line(text: str, who: str, path: Path, rate_bump: int = 0, tone: str = "") -> np.ndarray:
    text = normalize_for_tts(text)
    if OFFLINE_DEMO:
        return fake_speech(text, who)
    tts_text = tts_pronounce(text)
    voice, rate, pitch = VOICES[who]
    mr = re.match(r"^([+-]?\d+)%$", rate)
    mp_ = re.match(r"^([+-]?\d+)Hz$", pitch)
    dr, dp = TONE_PROSODY.get(str(tone or "").lower(), (0, 0))
    rate_val = max(-25, min(35, (int(mr.group(1)) if mr else 0) + rate_bump + dr))
    pitch_val = max(-20, min(25, (int(mp_.group(1)) if mp_ else 0) + dp))
    pitch_str = f"{pitch_val:+d}Hz"
    for retry, (v, r, p) in enumerate([(voice, f"{rate_val:+d}%", pitch_str), (voice, f"{rate_val:+d}%", pitch_str), (voice, "+0%", "+0Hz")], 1):
        try:
            asyncio.run(_speak(tts_text, path, v, r, p))
            if path.exists() and path.stat().st_size > 1000:
                return decode_pcm(path)
        except Exception as exc:  # noqa: BLE001
            print(f"edge-tts error (try {retry}): {exc}")
            time.sleep(2 * retry)
    print(f"edge-tts unavailable for '{who}', falling back to gTTS...")
    return _gtts_fallback(tts_text, who, path, rate_val)


def _extract_json(text: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip())
    cleaned = re.sub(r"\s*```$", "", cleaned)
    s, e = cleaned.find("{"), cleaned.rfind("}")
    if s == -1 or e == -1:
        raise ValueError("No JSON in LLM response")
    return json.loads(cleaned[s:e + 1])


def _call_ai_director(prompt: str) -> dict:
    sys_msg = (
        "You are an expert Hindi Ayurveda Reel Voice & Script Director. "
        "Analyze the topic and return ONLY valid JSON with bgm mood and per-line tone."
    )
    if OPENROUTER_API_KEY:
        try:
            r = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}", "Content-Type": "application/json"},
                json={"model": OPENROUTER_MODEL, "temperature": 0.4,
                      "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": prompt}]},
                timeout=60,
            )
            r.raise_for_status()
            return _extract_json(r.json()["choices"][0]["message"]["content"])
        except Exception as exc:  # noqa: BLE001
            print(f"OpenRouter director failed: {exc}")
    if GEMINI_API_KEY:
        models = [GEMINI_MODEL] + [m for m in ("gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-2.5-flash") if m != GEMINI_MODEL]
        for model_name in models:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
                r = requests.post(
                    url, headers={"x-goog-api-key": GEMINI_API_KEY},
                    json={"systemInstruction": {"parts": [{"text": sys_msg}]}, "contents": [{"parts": [{"text": prompt}]}],
                          "generationConfig": {"responseMimeType": "application/json", "temperature": 0.4}},
                    timeout=60,
                )
                if r.status_code in (404, 429, 500, 503):
                    continue
                r.raise_for_status()
                return _extract_json(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            except Exception as exc:  # noqa: BLE001
                print(f"Gemini director ({model_name}) failed: {exc}")
    return {}


def _default_tone(who: str, card: str, idx: int) -> str:
    if idx == 0:
        return "hook"
    if card == "safe":
        return "warning"
    if who == "chhatri":
        return "excited"
    if who in ("chhatra", "chhatra2"):
        return "curious"
    return "warm"


def ai_direct_lines(script: dict, lines: list[dict]) -> tuple[list[dict], str]:
    """Use Gemini/OpenRouter to assign per-line delivery tones & BGM mood (falls back cleanly)."""
    for i, l in enumerate(lines):
        l["tone"] = _default_tone(l["who"], l.get("card", ""), i)
    if OFFLINE_DEMO or not (GEMINI_API_KEY or OPENROUTER_API_KEY):
        return lines, ""
    payload = [{"idx": i, "who": l["who"], "card": l.get("card", ""), "text": l["text"]} for i, l in enumerate(lines)]
    prompt = (
        f"Topic: {script.get('title', '')} ({script.get('kind', '')})\n"
        "Pick the best 'bgm' mood (calm|warm|bright|mystic) and for EVERY line pick 'tone' "
        "(hook|curious|excited|warm|calm|serious|warning) so the Hindi TTS voice sounds natural and expressive.\n"
        'Return JSON: {"bgm": "...", "tones": ["hook", ...]} with the exact same length as lines.\n'
        f"Lines: {json.dumps(payload, ensure_ascii=False)}"
    )
    res = _call_ai_director(prompt)
    tones = res.get("tones") or []
    if isinstance(tones, list) and len(tones) == len(lines):
        for l, t in zip(lines, tones):
            t_low = str(t or "").strip().lower()
            if t_low in ALLOWED_TONES:
                l["tone"] = t_low
    bgm = str(res.get("bgm", "")).strip().lower()
    return lines, (bgm if bgm in ALLOWED_BGM else "")


def build_voice(lines: list[dict], rate_bump: int = 0):
    segs = [speak_line(l["text"], l["who"], WORK_DIR / f"line_{i}.mp3", rate_bump, l.get("tone", "")) for i, l in enumerate(lines)]
    chunks, timeline = [np.zeros(int(SR * LEAD_IN), dtype=np.float32)], []
    total = int(SR * LEAD_IN)
    for i, (l, seg) in enumerate(zip(lines, segs)):
        start = total / SR
        chunks.append(seg)
        total += len(seg)
        timeline.append((l, start, total / SR))
        gap = np.zeros(int(SR * (TAIL if i == len(lines) - 1 else GAP)), dtype=np.float32)
        chunks.append(gap)
        total += len(gap)
    audio = np.concatenate(chunks)
    audio = audio / (float(np.abs(audio).max()) or 1.0) * 0.92
    duration = len(audio) / SR
    win = SR // animator.FPS
    n = int(math.ceil(duration * animator.FPS))
    rms = np.array([np.sqrt(np.mean(audio[i * win:(i + 1) * win] ** 2)) if i * win < len(audio) else 0.0 for i in range(n)])
    speech = rms[rms > 0.02]
    ref = float(np.percentile(speech, 90)) if len(speech) else 1.0
    env = np.clip(rms / max(ref, 1e-4), 0, 1)
    env = np.convolve(env, np.array([0.25, 0.5, 0.25]), mode="same")
    return audio, timeline, duration, env


def write_wav(path: Path, audio: np.ndarray) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())


def sfx_plan(timeline, kind: str):
    ev = [(0.05, "whoosh", 0.45), (0.35, "ding", 0.4)]
    last_card = None
    for i, (l, start, _end) in enumerate(timeline):
        c = l.get("card") or ""
        if i == len(timeline) - 1:
            ev.append((start - 0.1, "chime", 0.5))
        elif c and c != last_card and i > 0:
            ev.append((start - 0.05, "swipe", 0.35))
            ev.append((start + 0.25, "pop", 0.25))
        if c:
            last_card = c
        if l["who"] in ("chhatri", "chhatra2") and i > 0:
            ev.append((start + 0.02, "sparkle", 0.25))
    return ev


# ---------------------------------------------------------------- phrases for captions
FUNCTION_WORDS = {"में", "को", "से", "के", "की", "का", "ने", "पर", "है", "हैं", "हो", "भी", "ही", "तो", "या"}


def split_into_phrases(text: str, max_words: int = 4) -> list[str]:
    phrases = []
    for part in re.split(r"(?<=[।?!,])\s+", text):
        words = part.strip(" ।?!,").split()
        if not words:
            continue
        k = math.ceil(len(words) / max_words)
        size = math.ceil(len(words) / k)
        chunks = [words[i:i + size] for i in range(0, len(words), size)]
        for a, b in zip(chunks, chunks[1:]):
            while len(b) > 1 and b[0] in FUNCTION_WORDS:
                a.append(b.pop(0))
        phrases.extend(" ".join(c) for c in chunks if c)
    return phrases


def plan_phrases(text: str, start: float, end: float):
    phrases = split_into_phrases(text)
    if not phrases:
        return []
    end = max(end - 0.03, start + 0.3)
    weights = [max(len(p.replace(" ", "")), 1) for p in phrases]
    total, t, plan = sum(weights), start, []
    for p, w in zip(phrases, weights):
        span = (end - start) * w / total
        plan.append((t, t + span, p))
        t += span
    return plan


# ---------------------------------------------------------------- images
def board_image(key: str) -> Image.Image:
    p = ASSETS / "board" / f"{key}.png"
    if p.exists():
        return Image.open(p).convert("RGBA")
    return V.procedural_herb(key, 0)


def theme_background(name: str) -> Image.Image:
    p = ASSETS / "backgrounds" / themes.THEMES[name]["bg"]
    return Image.open(p).convert("RGB") if p.exists() else V.procedural_background()


def app_images() -> list[Image.Image]:
    out = []
    for i in range(1, 6):
        p = ASSETS / "app" / f"{i}.png"
        if p.exists():
            out.append(Image.open(p).convert("RGBA"))
    return out


CARD_ART = {"yog": {"ing": "herbs_general", "uses": "kalpana", "safe": "warning"}}


def card_pictures(script: dict) -> dict:
    kind, art = script["kind"], script["board_art"]
    custom = script.get("card_art", {})
    pics = {}
    for k in script["cards"]:
        base_k = re.sub(r"_\d+$", "", k)
        key = custom.get(k) or custom.get(base_k) or CARD_ART.get(kind, {}).get(base_k) or art
        pics[k] = board_image(key)
    return pics


# ---------------------------------------------------------------- telegram
def _compress_for_telegram(video: Path) -> Path:
    """Re-encode video slightly smaller if Telegram upload hits SSL write timeout."""
    slim = video.with_name(video.stem + "_tg.mp4")
    cmd = [
        "ffmpeg", "-y", "-i", str(video),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
        "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart",
        str(slim),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return slim


def send_to_telegram(video: Path, caption: str) -> None:
    import requests
    if not (TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID):
        print("Telegram token/chat id nahi mila, delivery skip (video artifact me milega).")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendVideo"
    upload_path = video
    size_mb = video.stat().st_size / (1024 * 1024)
    if size_mb > 35:
        print(f"Video {size_mb:.1f} MB hai, Telegram ke liye compress kar rahe hain...")
        try:
            upload_path = _compress_for_telegram(video)
            print(f"Compressed: {upload_path.stat().st_size / (1024 * 1024):.1f} MB")
        except Exception as ce:
            print(f"Compression skip ({ce})")
            upload_path = video

    last_err = None
    for attempt in range(1, 4):
        try:
            with open(upload_path, "rb") as vf:
                r = requests.post(
                    url,
                    data={
                        "chat_id": TELEGRAM_CHAT_ID,
                        "caption": caption[:1024],
                        "supports_streaming": True,
                        "width": V.W,
                        "height": V.H,
                    },
                    files={"video": vf},
                    timeout=(30, 300),
                )
            r.raise_for_status()
            print(f"Telegram par bhej diya (try {attempt}, {upload_path.stat().st_size / (1024 * 1024):.1f} MB).")
            return
        except Exception as e:
            last_err = e
            print(f"Telegram upload error (try {attempt}/3): {e}")
            if attempt == 2 and upload_path == video:
                try:
                    upload_path = _compress_for_telegram(video)
                    print(f"Retry ke liye compress kiya: {upload_path.stat().st_size / (1024 * 1024):.1f} MB")
                except Exception as ce:
                    print(f"Compression skip ({ce})")
            if attempt < 3:
                time.sleep(6 * attempt)
    raise last_err


# ---------------------------------------------------------------- full script builder + one reel
def build_full_gyan_or_tips(item: dict) -> dict:
    """Clean 4-beat non-repetitive gyan/tips script (zero mechanical card-row echoing)."""
    s = dict(item)
    lines = list(item["lines"])
    title = item["title"]
    # Keep dialogue crisp and story-led; add at most 1 short takeaway line if under 6 lines.
    if len(lines) < 6:
        last_card = lines[-1][2] if lines else "intro"
        lines.append(("chhatri", f"वाह गुरुजी! मतलब {title} का यह सूत्र रोज़ की ज़िंदगी में बहुत काम का है।", last_card))
    s["lines"] = lines
    s.setdefault("caption", f"{title} — सरल हिंदी में शास्त्रीय जानकारी।")
    return s

def _ensure_telegram_size(video_path: Path, max_mb: float = 48.0) -> None:
    limit = int(max_mb * 1024 * 1024)
    if not video_path.exists() or video_path.stat().st_size <= limit:
        return
    tmp = video_path.with_suffix(".compressed.mp4")
    print(f"Compressing {video_path.name} ({video_path.stat().st_size / 1e6:.1f} MB) for Telegram...")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(video_path),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(tmp),
    ], check=True)
    tmp.replace(video_path)
    print(f"Compressed size: {video_path.stat().st_size / 1e6:.1f} MB")


def _render_variant(kind: str, item: dict, history: dict, seed: int, variant_type: str) -> tuple[Path, dict]:
    is_highlight = (variant_type == "highlight")
    pre = C_PRE.get(item_id(kind, item)) if kind in ("yog", "gyan", "tips", "pharma") and not is_highlight else None
    if item.get("id") == "custom" or kind == "custom":
        script = item
    elif pre is not None:
        script = pre
        print(f"source=preloaded ({script['id']})")
    elif kind == "yog":
        if is_highlight:
            script = C_YOG.build(item, seed, set(history["recent_hooks"][-12:]))
        else:
            script = C_YOG.build_full(item, seed, set(history["recent_hooks"][-12:]))
    elif kind == "pharma":
        if is_highlight:
            script = C_PHARMA.build(item, seed, set(history["recent_hooks"][-12:]))
        else:
            script = C_PHARMA.build_full(item, seed, set(history["recent_hooks"][-12:]))
    else:
        script = item if is_highlight else build_full_gyan_or_tips(item)

    if is_highlight and script["id"] != "custom":
        problems = C_YOG.validate(script) if script["kind"] == "yog" else (C_PHARMA.validate(script) if script["kind"] == "pharma" else validate_script(script))
        if problems:
            raise SystemExit("Script me galti:\n" + "\n".join(problems))

    sid = script["id"]
    print(f"== {sid}: {script['title']} [{script['kind']} | {variant_type.upper()}]")
    theme = themes.pick_theme(script, seed)
    th = themes.THEMES[theme]
    print(f"theme={theme}")

    if script["kind"] in ("pharma", "yog"):
        cta = CTA_BAMS
    elif script["kind"] == "tips":
        cta = CTA_PUBLIC
    else:
        cta = CTA_HIGHLIGHT if is_highlight else CTA_FULL
    lines = [{"who": w, "text": t, "card": c} for (w, t, c) in script["lines"]] + [{"who": "vaid", "text": cta, "card": "cta"}]
    lines, ai_bgm = ai_direct_lines(script, lines)
    for l in lines:
        print(f"  {l['who']:8s} [{l['card'] or '-':6s}] {l['text']}")

    WORK_DIR.mkdir(exist_ok=True)
    audio, timeline, duration, env = build_voice(lines)
    if is_highlight and duration > MAX_REEL_SECONDS:
        print(f"{duration:.1f}s lamba, thoda tez bol rahe hain...")
        audio, timeline, duration, env = build_voice(lines, rate_bump=12)
    form = script.get("form")
    bgm_name = ai_bgm or audiomix.pick_bgm(script["kind"], form, seed)
    mixed = audiomix.mix_reel(audio, SR, bgm=bgm_name, sfx_events=sfx_plan(timeline, script["kind"]),
                              speech_env=env, env_fps=animator.FPS, seed=seed)
    wav = WORK_DIR / f"voice_{variant_type}.wav"
    write_wav(wav, mixed)
    print(f"Audio ready ({variant_type}): {duration:.1f}s")

    line_objs = [animator.LineT(who=l["who"], start=s, end=e, card=l.get("card", ""), phrases=plan_phrases(l["text"], s, e))
                 for (l, s, e) in timeline]
    card_imgs = {k: V.make_card(t, rows) for k, (t, rows) in script["cards"].items()}
    if script.get("source_ref"):
        for ck, base_card in list(card_imgs.items()):
            stamp = V.make_citation_stamp(script["source_ref"], script.get("series_ep", ""), target_w=base_card.width)
            merged = Image.new("RGBA", (base_card.width, base_card.height + stamp.height), (0, 0, 0, 0))
            merged.paste(base_card, (0, 0), base_card)
            merged.paste(stamp, (0, base_card.height), stamp)
            card_imgs[ck] = merged
    card_imgs.setdefault("intro", V.make_card("आज का पाठ", [script["title"]]))
    pics = card_pictures(script)
    pics.setdefault("intro", board_image(script["board_art"]))
    if is_highlight:
        cta_card = V.make_card("AyurVerse ऐप", ["आयुर्वेद का मल्टीवर्स", "YouTube चैनल व ऐप पर"])
    else:
        cta_card = V.make_card("AyurVerse ऐप", ["आयुर्वेद का मल्टीवर्स", "YouTube चैनल सब्सक्राइब करें", "प्ले स्टोर से डाउनलोड करें"])
    fx = th.get("fx")
    scene = animator.Scene(
        lines=line_objs, envelope=env, duration=duration, background=theme_background(theme), herb=pics["intro"],
        title_layer=V.make_title(script["title"], script.get("subtitle", ""), ""),
        hook_layer=(
            V.make_editorial_hook_banner(script["hook_text"], script.get("hook_tag") or "शास्त्रीय सूत्र")
            if (theme in ("manuscript", "clinical") or script.get("source_ref"))
            else V.make_hook_banner(script["hook_text"], script.get("hook_tag") or "रुकिए! क्या आप जानते हैं?")
        ),
        cards=card_imgs, cta_images=app_images() or [pics["intro"]], cta_card=cta_card, cta_start=timeline[-1][1],
        brand=BRAND.get(script["kind"], "YouTube & AyurVerse"), props=th.get("props"), card_pics=pics, fx=fx if fx and "dust" not in fx else None,
    )
    out = WORK_DIR / f"reel_{sid}_{variant_type}.mp4"
    t0 = time.time()
    animator.render_video(scene, wav, out, crf=20)
    if not is_highlight:
        _ensure_telegram_size(out)
    print(f"Video ready: {out.name} ({duration:.1f}s, render {time.time() - t0:.0f}s)")

    tags = " ".join(script.get("hashtags", []))
    badge = "🔥 HIGHLIGHT" if is_highlight else "🎬 FULL VIDEO (Complete Info)"
    note = "\n⚠️ रस/भस्म जैसे योग वैद्य की देखरेख में ही।" if script["kind"] == "yog" and (item.get("supervised")) else ""
    caption = (
        f"{badge} | {EMOJI.get(script['kind'], '🌿')} {script['title']}\n{script['caption']}\n\n"
        f"📺 YouTube: {YOUTUBE_CHANNEL_URL}\n"
        f"📲 ऐप: {PLAY_STORE_URL}\n\n{tags}\n"
        f"ℹ️ शैक्षिक जानकारी, चिकित्सकीय सलाह नहीं।{note}"
    )
    (WORK_DIR / f"reel_{sid}_{variant_type}.txt").write_text(caption, encoding="utf-8")
    return out, script


def make_reel(kind: str, item: dict, history: dict, seed: int) -> list[Path]:
    variants = ["highlight", "full"] if VIDEO_MODE == "both" else ([VIDEO_MODE] if VIDEO_MODE in ("highlight", "full") else ["full"])
    produced = []
    last_script = None
    for vtype in variants:
        out, script = _render_variant(kind, item, history, seed, vtype)
        cap = (WORK_DIR / f"reel_{script['id']}_{vtype}.txt").read_text(encoding="utf-8")
        produced.append((out, cap))
        last_script = script

    if not SKIP_DELIVERY:
        for out, cap in produced:
            send_to_telegram(out, cap)
        sid = last_script["id"]
        entry = {"id": sid, "kind": last_script["kind"], "utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")}
        if last_script.get("hook_type"):
            entry["hook_type"] = last_script["hook_type"]
        if last_script.get("series"):
            entry["series"] = last_script["series"]
        if last_script.get("series_ep"):
            entry["series_ep"] = last_script["series_ep"]
        history["made"] = (history["made"] + [entry])[-400:]
        history["recent_hooks"] = (history["recent_hooks"] + [last_script["hook_text"]])[-30:]
        if last_script["kind"] in history["next_index"]:
            history["next_index"][last_script["kind"]] += 1
        save_history({k: v for k, v in history.items() if k != "_batch"})
    return [p for p, _ in produced]


def main() -> None:
    args = [a for a in sys.argv[1:] if a]
    mode = (args[0] if args else os.getenv("MODE", "rotate")).strip().lower() or "rotate"
    query = (args[1] if len(args) > 1 else os.getenv("QUERY", "")).strip()
    count = max(1, min(int(os.getenv("COUNT", "1") or 1), 5))
    if mode not in ("rotate", "random", "yog", "gyan", "tips", "pharma", "ig_bams", "yt_public", "growth", "next"):
        query, mode = mode, "rotate"  # a bare name/number
    if not (ASSETS / "characters" / "vaid_head.png").exists():
        print("Character sprites missing, generating...")
        build_characters(ASSETS / "characters")
    history = load_history()
    cat = catalogue()
    outs = []
    for n in range(count):
        seed = int(time.time()) % 100000 + n * 7
        if CUSTOM_TEXT and not query and mode == "rotate":
            kind, item = "custom", custom_script(CUSTOM_TEXT)
        else:
            kind, item = pick("rotate" if mode == "rotate" else "random" if mode in ("random", "next") else mode, cat, history, query if n == 0 else "", mode,
                              random.Random(seed))
        outs.extend(make_reel(kind, item, history, seed))
        history.setdefault("_batch", []).append(kind)
    print("Done:", ", ".join(o.name for o in outs))


if __name__ == "__main__":
    main()
