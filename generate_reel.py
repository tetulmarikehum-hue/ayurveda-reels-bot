"""
Ayurveda Reels Generator
------------------------
Aap script.txt mein roz ki script likhte hain -> bot kam se kam 30 sec ki
9:16 reel bana deta hai (Hindi voice + speech bubbles + 2D characters).

Run:
    python generate_reel.py              # script.txt padhega
    python generate_reel.py meri.txt     # kisi aur script file se
    python generate_reel.py --topic "Amla ke fayde"   # (optional) AI se script
"""
import os
import re
import sys
import json
import time
import html
import asyncio
import urllib.parse
import io
import requests
import numpy as np
from PIL import Image
if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.Resampling.LANCZOS
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
TG_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

ASSETS_DIR = "assets"
OUTPUT_DIR = "output"
TEMP_DIR = "temp_build"
os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)

MIN_DURATION = 30.0   # reel kam se kam itne second ki hogi
PAUSE = 0.35          # do dialogues ke beech chhota gap (sec)
MAX_SLOW_PCT = 15     # script chhoti ho to awaaz max itni % dheemi hogi
SAMPLE_RATE = 22050

# Assets folder ke ready characters: id -> (gender, Hindi naam)
KNOWN_CHARS = {
    "vaidya": ("male", "वैद्य जी"),
    "ramu": ("male", "रामू"),
    "rohan": ("male", "रोहन"),
    "sharma": ("male", "शर्मा जी"),
    "student": ("male", "स्टूडेंट"),
    "priya": ("female", "प्रिया"),
    "meera": ("female", "मीरा"),
    "dadi": ("female", "दादी"),
    "dr_kavita": ("female", "डॉ. कविता"),
}

LINE_RE = re.compile(
    r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*(?:\((male|female)\))?\s*[:：]\s*(.*?)\s*$",
    re.IGNORECASE,
)


# --------------------------------------------------------------------------
# 1. SCRIPT PARSING (manual script.txt)
# --------------------------------------------------------------------------
def parse_script(path: str) -> dict:
    """
    script.txt format:

        TITLE: Subah khali pet amla
        NEW: kisan | male | Indian farmer with a white turban     (optional)

        ramu: वैद्य जी, सुबह खाली पेट *आंवला* खाना सही है क्या?
        vaidya: हाँ, बिल्कुल! ...
        ramu(male): ...

    * word * ko *star* mein likhne se bubble mein wo word laal ho jata hai.
    """
    title = ""
    new_chars = {}
    lines = []

    with open(path, "r", encoding="utf-8") as f:
        raw_lines = f.read().splitlines()

    for raw in raw_lines:
        s = raw.strip()
        if not s or s.startswith("#"):
            continue

        m = LINE_RE.match(s)
        if m:
            key, gender, text = m.group(1).lower(), m.group(2), m.group(3)
            if key == "title":
                title = text
                continue
            if key == "new":
                parts = [p.strip() for p in text.split("|")]
                if len(parts) != 3 or parts[1].lower() not in ("male", "female"):
                    raise ValueError(f"NEW line aise likhein: NEW: id | male/female | English description\nMila: {s}")
                new_chars[parts[0].lower()] = (parts[1].lower(), parts[2])
                continue
            lines.append({"id": key, "gender": gender.lower() if gender else None, "text": text})
        elif lines:
            # pichli line ka continuation (agar aapne line todi ho)
            lines[-1]["text"] += " " + s
        else:
            raise ValueError(f"Script ki line 'naam: dialogue' format mein honi chahiye.\nMila: {s}")

    if not lines:
        raise ValueError(f"{path} mein koi dialogue nahi mila.")

    for ln in lines:
        if not ln["text"]:
            raise ValueError(f"'{ln['id']}' ka dialogue khali hai.")
        cid = ln["id"]
        if ln["gender"] is None:
            if cid in new_chars:
                ln["gender"] = new_chars[cid][0]
            elif cid in KNOWN_CHARS:
                ln["gender"] = KNOWN_CHARS[cid][0]
            else:
                raise ValueError(
                    f"'{cid}' naya character hai. Script ke upar likhein:\n"
                    f"NEW: {cid} | male/female | English description\n"
                    f"Ya in mein se koi use karein: {', '.join(KNOWN_CHARS)}"
                )

    return {"title": title or os.path.splitext(os.path.basename(path))[0], "lines": lines, "new_chars": new_chars}


def plain_text(t: str) -> str:
    return t.replace("*", "")


def bubble_html_text(t: str) -> str:
    esc = html.escape(t)
    return re.sub(r"\*(.+?)\*", r'<span style="color:#D9534F;">\1</span>', esc)


def has_devanagari(t: str) -> bool:
    return bool(re.search(r"[\u0900-\u097F]", t))


def word_count(t: str) -> int:
    return len(plain_text(t).split())


# --------------------------------------------------------------------------
# 2. OPTIONAL LLM HELPERS (Roman Hindi -> Devanagari, AI script mode)
# --------------------------------------------------------------------------
def call_llm_json(prompt: str) -> dict:
    if GROQ_API_KEY:
        last_err = None
        for model_id in ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"]:
            try:
                r = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                    json={
                        "model": model_id,
                        "messages": [{"role": "user", "content": prompt}],
                        "response_format": {"type": "json_object"},
                        "temperature": 0.4,
                    },
                    timeout=60,
                )
                r.raise_for_status()
                return json.loads(r.json()["choices"][0]["message"]["content"])
            except Exception as e:
                last_err = e
        raise last_err

    if GEMINI_API_KEY:
        last_err = None
        for model_id in ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-2.5-flash"]:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={GEMINI_API_KEY}"
                r = requests.post(
                    url,
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json"},
                    },
                    timeout=60,
                )
                r.raise_for_status()
                return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            except Exception as e:
                last_err = e
        raise last_err

    raise ValueError("GROQ_API_KEY ya GEMINI_API_KEY chahiye.")


def ensure_devanagari(lines: list):
    """Hindi voice Devanagari mein sabse achhi bolti hai. Roman Hindi mili to
    (agar API key ho) usse Devanagari mein badal dete hain."""
    todo = [i for i, ln in enumerate(lines) if not has_devanagari(ln["text"])]
    if not todo:
        return
    if not (GROQ_API_KEY or GEMINI_API_KEY):
        print(f"[WARNING] {len(todo)} line(s) Roman/English mein hain. Hindi voice unhe theek se nahi bolegi. "
              "Script Devanagari mein likhein ya GROQ_API_KEY set karein (auto-convert ke liye).")
        return
    print(f"[INFO] {len(todo)} line(s) ko Devanagari Hindi mein convert kar rahe hain...")
    prompt = (
        "Convert each of these Hinglish/Roman-script Hindi lines into natural Devanagari Hindi. "
        "Keep the meaning, keep any *word* markers exactly as they are, do not add or remove sentences. "
        'Return ONLY JSON: {"lines": [...]} with the same number of items in the same order.\n'
        + json.dumps([lines[i]["text"] for i in todo], ensure_ascii=False)
    )
    try:
        out = call_llm_json(prompt)["lines"]
        if len(out) != len(todo):
            raise ValueError("line count mismatch")
        for i, new_text in zip(todo, out):
            lines[i]["text"] = new_text.strip()
    except Exception as e:
        print(f"[WARNING] Auto-convert nahi ho paya ({e}). Original text hi use hoga.")


def generate_script_with_ai(topic: str) -> dict:
    prompt = f"""
    Create a viral Hindi Ayurveda Q&A Reel script on the topic: "{topic}".
    It is a conversation between ONE questioner and Vaidya Ji. 4 to 6 dialogue lines, alternating,
    starting with the questioner. TOTAL spoken length 80-90 words (so the reel lasts 30+ seconds).
    Each line max 18 words in simple, natural everyday spoken Hindi (Devanagari).
    Use ONLY real, common household Ayurvedic remedies (like हल्दी दूध, तिल का तेल, अश्वगंधा, आंवला, त्रिफला, तुलसी, अदरक, अनुलोम-विलोम).
    NEVER invent fake or awkward Sanskrit words. Wrap 1-2 key words per line in *stars* to highlight them.
    Pick questioner from: ramu (village man), priya (office woman), dadi (grandmother), rohan (gym boy),
    student (college boy), meera (woman), sharma (older man), dr_kavita (woman doctor).
    Return ONLY valid JSON:
    {{"questioner_id": "ramu", "lines": [{{"who": "questioner", "text": "..."}}, {{"who": "vaidya", "text": "..."}}]}}
    """
    data = call_llm_json(prompt)
    qid = data["questioner_id"].lower()
    if qid not in KNOWN_CHARS:
        qid = "ramu"
    lines = []
    for item in data["lines"]:
        cid = "vaidya" if item["who"] == "vaidya" else qid
        lines.append({"id": cid, "gender": KNOWN_CHARS[cid][0], "text": item["text"].strip()})
    return {"title": topic, "lines": lines, "new_chars": {}}


# --------------------------------------------------------------------------
# 3. CHARACTERS, VOICE, BUBBLES
# --------------------------------------------------------------------------
def ensure_transparent(img_path: str) -> str:
    img = Image.open(img_path).convert("RGBA")
    r, g, b, a = img.getpixel((5, 5))
    changed = False
    if a > 200 and r > 235 and g > 235 and b > 235:
        from rembg import remove
        print(f"[INFO] Background hata rahe hain: {img_path}")
        img = remove(img).convert("RGBA")
        changed = True
    bbox = img.getbbox()
    if bbox and bbox != (0, 0, img.width, img.height):
        img = img.crop(bbox)
        changed = True
    if changed:
        img.save(img_path)
    return img_path


def get_or_create_character(char_id: str, visual_prompt: str = "") -> str:
    path = os.path.join(ASSETS_DIR, f"{char_id}.png")
    if os.path.exists(path):
        return ensure_transparent(path)

    if not visual_prompt:
        raise ValueError(f"assets/{char_id}.png nahi mila aur NEW: line bhi nahi di.")

    from rembg import remove
    print(f"[INFO] Naya 2D character generate kar rahe hain: {char_id} ...")
    full_prompt = (
        f"2D flat vector cartoon illustration of {visual_prompt}, "
        "waist-up portrait, isolated on a plain solid white background, "
        "clean bold outlines, warm earthy tones, no text"
    )
    url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(full_prompt)}?width=768&height=1024&nologo=true"
    resp = requests.get(url, timeout=90)
    resp.raise_for_status()
    remove(Image.open(io.BytesIO(resp.content)).convert("RGBA")).save(path)
    return path


def get_or_create_bg() -> str:
    bg_path = os.path.join(ASSETS_DIR, "bg.png")
    if os.path.exists(bg_path):
        return bg_path
    print("[INFO] bg.png nahi mila, AI se generate kar rahe hain...")
    prompt = (
        "2D flat vector cartoon illustration of a cozy traditional Indian Ayurvedic clinic interior, "
        "wooden shelves with glass jars of herbs, warm cream and earthy brown tones, minimal background, no text"
    )
    url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}?width=1080&height=1920&nologo=true"
    resp = requests.get(url, timeout=90)
    resp.raise_for_status()
    Image.open(io.BytesIO(resp.content)).convert("RGB").resize((1080, 1920)).save(bg_path)
    return bg_path


def speaker_label(char_id: str) -> str:
    if char_id == "vaidya":
        return "वैद्य जी की सलाह"
    name = KNOWN_CHARS.get(char_id, (None, char_id))[1]
    return f"{name} का सवाल"


async def make_tts(text: str, out_path: str, gender: str, is_vaidya: bool, rate_pct: int):
    import edge_tts
    if is_vaidya:
        voice, pitch = "hi-IN-MadhurNeural", "-8Hz"
    elif gender == "female":
        voice, pitch = "hi-IN-SwaraNeural", "+4Hz"
    else:
        voice, pitch = "hi-IN-MadhurNeural", "+10Hz"
    rate = f"{-rate_pct:+d}%"

    for attempt in range(3):
        try:
            use_pitch = pitch if attempt == 0 else "+0Hz"
            await edge_tts.Communicate(text, voice, rate=rate, pitch=use_pitch).save(out_path)
            return
        except Exception as e:
            print(f"[WARN] edge-tts attempt {attempt + 1} failed: {e}")
            await asyncio.sleep(2)

    print("[INFO] edge-tts fail hua, gTTS fallback use kar rahe hain...")
    from gtts import gTTS
    gTTS(text=text, lang="hi").save(out_path)


async def render_bubbles(items: list):
    """items: [(html_text, label, out_png), ...] -- ek hi browser session mein sab."""
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 980, "height": 900})
        for styled_text, label, out_png in items:
            doc = f"""
            <html>
            <head>
              <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@600;700;800&display=swap" rel="stylesheet">
            </head>
            <body style="margin:0;background:transparent;font-family:'Noto Sans Devanagari',sans-serif;">
              <div id="wrap" style="width:940px;display:flex;flex-direction:column;align-items:center;padding:20px;">
                <div style="background:#D9534F;color:#fff;padding:12px 38px;border-radius:50px;font-size:38px;font-weight:700;margin-bottom:22px;box-shadow:0 6px 15px rgba(0,0,0,0.22);">
                  {html.escape(label)}
                </div>
                <div style="background:#FFFDF7;color:#2B2118;padding:34px 42px;border-radius:32px;border:5px solid #8C5A3C;font-size:44px;font-weight:700;line-height:1.45;text-align:center;box-shadow:0 10px 25px rgba(0,0,0,0.18);">
                  {styled_text}
                </div>
              </div>
            </body>
            </html>
            """
            await page.set_content(doc, wait_until="networkidle")
            await page.locator("#wrap").screenshot(path=out_png, omit_background=True)
        await browser.close()


# --------------------------------------------------------------------------
# 4. VIDEO
# --------------------------------------------------------------------------
def load_samples(audio_path: str) -> np.ndarray:
    """Audio ko mono float array mein padhta hai (mouth-sync ke liye).
    moviepy ka to_soundarray naye numpy par toot jata hai, isliye seedha ffmpeg."""
    import subprocess
    import imageio_ffmpeg
    raw = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", audio_path,
         "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-"],
        capture_output=True, check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def build_segment(audio_path, char_img, bubble_img, bg_path, pad=PAUSE, extra_hold=0.0):
    from moviepy.editor import ImageClip, AudioFileClip, CompositeVideoClip

    audio = AudioFileClip(audio_path)
    speak = audio.duration
    total = speak + pad + extra_hold

    bg = ImageClip(bg_path).set_duration(total).resize((1080, 1920))
    bubble = ImageClip(bubble_img).set_duration(total).set_position(("center", 160))

    base_path, ext = os.path.splitext(char_img)
    open_path = f"{base_path}_open{ext}"
    if os.path.exists(open_path):
        ensure_transparent(open_path)
    else:
        open_path = char_img

    open_img = ImageClip(open_path).resize(height=1220).set_position(("center", 1920 - 1220))
    closed_img = ImageClip(char_img).resize(height=1200).set_position(("center", 1920 - 1200))

    samples = load_samples(audio_path)
    step = 0.14
    char_clips = []
    t = 0.0
    while t < speak:
        end = min(t + step, speak)
        chunk = samples[int(t * SAMPLE_RATE):int(end * SAMPLE_RATE)]
        vol = float(np.sqrt(np.mean(chunk ** 2))) if len(chunk) > 0 else 0.0
        base = open_img if vol > 0.025 else closed_img
        char_clips.append(base.set_start(t).set_duration(end - t))
        t = end
    # bolne ke baad ka gap / last hold: character chup khada rahega
    if total - speak > 0.001:
        char_clips.append(closed_img.set_start(speak).set_duration(total - speak))

    return CompositeVideoClip([bg, *char_clips, bubble], size=(1080, 1920)).set_duration(total).set_audio(audio)


def send_to_telegram(video_path: str, caption: str):
    if not (TG_TOKEN and TG_CHAT_ID):
        return
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendVideo"
    with open(video_path, "rb") as f:
        r = requests.post(url, data={"chat_id": TG_CHAT_ID, "caption": caption[:1000]}, files={"video": f})
    if not r.ok:
        print("[TELEGRAM ERROR]", r.status_code, r.text)
    r.raise_for_status()
    print("[INFO] Video Telegram par bhej diya gaya!")


def plan_durations(durations: list) -> float:
    return sum(d + PAUSE for d in durations)


async def main():
    args = sys.argv[1:]
    if args and args[0] == "--topic":
        topic = " ".join(args[1:]).strip()
        if not topic:
            sys.exit("Topic likhein: python generate_reel.py --topic \"Amla ke fayde\"")
        print(f"[1/6] AI se script ban rahi hai: {topic}")
        script = generate_script_with_ai(topic)
    elif args and not os.path.exists(args[0]) and not args[0].endswith(".txt"):
        topic = " ".join(args).strip()
        print(f"[1/6] AI se script ban rahi hai: {topic}")
        script = generate_script_with_ai(topic)
    else:
        path = args[0] if args else "script.txt"
        if not os.path.exists(path):
            sys.exit(f"{path} nahi mili. Is folder mein script.txt banayein (example dekhein).")
        print(f"[1/6] Script padh rahe hain: {path}")
        script = parse_script(path)
        ensure_devanagari(script["lines"])

    lines = script["lines"]
    total_words = sum(word_count(l["text"]) for l in lines)
    print(f"      {len(lines)} dialogues, {total_words} words")
    for l in lines:
        if word_count(l["text"]) > 30:
            print(f"[WARNING] '{l['id']}' ki ek line {word_count(l['text'])} words ki hai -- bubble bahut bada ho sakta hai. "
                  "Use 2 lines mein todein.")

    print("[2/6] Characters prepare ho rahe hain...")
    char_imgs = {}
    for l in lines:
        cid = l["id"]
        if cid not in char_imgs:
            prompt = script["new_chars"].get(cid, ("", ""))[1]
            if cid == "vaidya" and not prompt:
                prompt = "friendly Indian Ayurvedic Vaidya Ji with white beard and saffron turban"
            char_imgs[cid] = get_or_create_character(cid, prompt)
    bg_path = get_or_create_bg()

    print("[3/6] Hindi voiceover ban raha hai...")
    from moviepy.editor import AudioFileClip, concatenate_videoclips

    async def synth_all(rate_pct):
        paths = []
        for i, l in enumerate(lines):
            p = os.path.join(TEMP_DIR, f"line_{i}.mp3")
            await make_tts(plain_text(l["text"]), p, l["gender"], l["id"] == "vaidya", rate_pct)
            paths.append(p)
        return paths

    audio_paths = await synth_all(0)
    durations = [AudioFileClip(p).duration for p in audio_paths]
    total = plan_durations(durations)

    if total < MIN_DURATION:
        pct = min(MAX_SLOW_PCT, int(round((1 - total / MIN_DURATION) * 100)))
        if pct >= 3:
            print(f"      Abhi {total:.1f}s hai (< {MIN_DURATION:.0f}s) -- awaaz {pct}% dheemi kar rahe hain")
            audio_paths = await synth_all(pct)
            durations = [AudioFileClip(p).duration for p in audio_paths]
            total = plan_durations(durations)

    extra_hold = max(0.0, MIN_DURATION + 0.1 - total)
    if extra_hold > 0:
        words_per_sec = total_words / max(total, 1)
        need = int(extra_hold * words_per_sec) + 1
        print(f"[WARNING] Script chhoti hai: {total:.1f}s. Last frame {extra_hold:.1f}s ruka rahega. "
              f"Behtar hoga ~{need} words aur likhein.")

    print("[4/6] Hindi speech bubbles render ho rahe hain...")
    bubble_items = []
    bubble_paths = []
    for i, l in enumerate(lines):
        out = os.path.join(TEMP_DIR, f"bubble_{i}.png")
        bubble_paths.append(out)
        bubble_items.append((bubble_html_text(l["text"]), speaker_label(l["id"]), out))
    await render_bubbles(bubble_items)

    print("[5/6] Final 9:16 Reel render ho raha hai...")
    clips = []
    for i, l in enumerate(lines):
        hold = extra_hold if i == len(lines) - 1 else 0.0
        clips.append(build_segment(audio_paths[i], char_imgs[l["id"]], bubble_paths[i], bg_path, extra_hold=hold))
    final = concatenate_videoclips(clips, method="compose")

    out_file = os.path.join(OUTPUT_DIR, f"reel_{int(time.time())}.mp4")
    final.write_videofile(out_file, fps=24, codec="libx264", audio_codec="aac")
    print(f"\n[DONE] Video taiyar hai: {out_file}  ({final.duration:.1f} sec)")

    print("[6/6] Telegram (agar set hai)...")
    send_to_telegram(out_file, f"{script['title']}\n\n" + "\n".join(plain_text(l["text"]) for l in lines))


if __name__ == "__main__":
    asyncio.run(main())