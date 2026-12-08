import os
import io
import sys
import json
import time
import random
import asyncio
import urllib.parse
import requests
import numpy as np
from PIL import Image
if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.Resampling.LANCZOS
from rembg import remove
from dotenv import load_dotenv
import edge_tts
from playwright.async_api import async_playwright
from moviepy.editor import (
    ImageClip,
    AudioFileClip,
    CompositeVideoClip,
    concatenate_videoclips,
)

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

DEFAULT_TOPICS = [
    "Raat ko neend na aane ka ayurvedic ilaj",
    "Subah khali pet amla khane ke fayde",
    "Ashwagandha kab aur kaise lena chahiye",
    "Pet ki gas aur acidity ka gharelu ayurvedic upay",
    "Baalon ka jhadna rokne ke liye bhringraj aur nariyal tel",
    "Thakan aur kamzori door karne ka ayurvedic nuskha",
]


def generate_script(topic: str) -> dict:
    prompt = f"""
    Create a 30-second viral Hindi Ayurveda Q&A Reel script on the topic: "{topic}".
    Pick the best questioner character for this topic (for example: ramu = village man, priya = office woman, dadi = grandmother, rohan = gym boy, student = college student).
    Vaidya Ji will answer the question.

    Return ONLY valid JSON with these exact keys:
    - "top_label": short 2-4 word Hindi label (e.g. "रामू का सवाल" or "प्रिया का सवाल")
    - "questioner_id": lowercase single word id (e.g. "ramu", "priya", "dadi", "rohan")
    - "questioner_gender": "male" or "female"
    - "questioner_prompt": short English visual description if new character needs to be generated (e.g. "curious Indian gym boy in t-shirt")
    - "questioner_line": questioner's dialogue in Devanagari Hindi (1 short sentence, max 16 words)
    - "highlight_word_q": 1-2 Hindi words from questioner_line to highlight in red
    - "vaidya_line": Vaidya Ji's practical Ayurvedic answer in simple everyday spoken Hindi (Devanagari, 2 short sentences, max 22 words, NO difficult Sanskrit words)
    - "highlight_word_v": 1-2 Hindi words from vaidya_line to highlight in red
    """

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
                    },
                    timeout=60,
                )
                r.raise_for_status()
                return json.loads(r.json()["choices"][0]["message"]["content"])
            except Exception as e:
                last_err = e
                continue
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
                continue
        raise last_err

    raise ValueError("GROQ_API_KEY ya GEMINI_API_KEY mein se koi ek GitHub Secrets mein daalein.")


def ensure_transparent(img_path: str) -> str:
    img = Image.open(img_path).convert("RGBA")
    r, g, b, a = img.getpixel((5, 5))
    if a > 200 and r > 235 and g > 235 and b > 235:
        print(f"[INFO] Background hata rahe hain: {img_path}")
        clean = remove(img)
        clean.save(img_path)
    return img_path


def get_or_create_character(char_id: str, visual_prompt: str) -> str:
    path = os.path.join(ASSETS_DIR, f"{char_id}.png")
    if os.path.exists(path):
        return ensure_transparent(path)

    print(f"[INFO] Naya 2D character generate kar rahe hain: {char_id} ...")
    full_prompt = (
        f"2D flat vector cartoon illustration of {visual_prompt}, "
        "waist-up portrait, isolated on a plain solid white background, "
        "clean bold outlines, warm earthy tones, no text"
    )
    encoded = urllib.parse.quote(full_prompt)
    url = f"https://image.pollinations.ai/prompt/{encoded}?width=768&height=1024&nologo=true"
    resp = requests.get(url, timeout=90)
    resp.raise_for_status()

    clean_img = remove(Image.open(io.BytesIO(resp.content)).convert("RGBA"))
    clean_img.save(path)
    return path


async def make_tts(text: str, out_path: str, gender: str, is_vaidya: bool = False):
    if is_vaidya:
        voice = "hi-IN-MadhurNeural"
        pitch = "-8Hz"
    elif gender.lower() == "female":
        voice = "hi-IN-SwaraNeural"
        pitch = "+4Hz"
    else:
        voice = "hi-IN-MadhurNeural"
        pitch = "+10Hz"

    for attempt in range(3):
        try:
            use_pitch = pitch if attempt == 0 else "+0Hz"
            communicate = edge_tts.Communicate(text, voice, pitch=use_pitch)
            await communicate.save(out_path)
            return
        except Exception as e:
            print(f"[WARN] edge-tts attempt {attempt + 1} failed: {e}")
            await asyncio.sleep(2)

    print("[INFO] edge-tts fail hua, gTTS fallback use kar rahe hain...")
    from gtts import gTTS
    gTTS(text=text, lang="hi").save(out_path)


async def render_bubble(text: str, highlight: str, label: str, out_png: str):
    styled_text = text
    if highlight and highlight in text:
        styled_text = text.replace(
            highlight, f'<span style="color:#D9534F;">{highlight}</span>', 1
        )

    html = f"""
    <html>
    <head>
      <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@600;700;800&display=swap" rel="stylesheet">
    </head>
    <body style="margin:0;background:transparent;font-family:'Noto Sans Devanagari',sans-serif;">
      <div style="width:940px;display:flex;flex-direction:column;align-items:center;padding:20px;">
        <div style="background:#D9534F;color:#fff;padding:12px 38px;border-radius:50px;font-size:38px;font-weight:700;margin-bottom:22px;box-shadow:0 6px 15px rgba(0,0,0,0.22);">
          {label}
        </div>
        <div style="background:#FFFDF7;color:#2B2118;padding:34px 42px;border-radius:32px;border:5px solid #8C5A3C;font-size:44px;font-weight:700;line-height:1.45;text-align:center;box-shadow:0 10px 25px rgba(0,0,0,0.18);">
          {styled_text}
        </div>
      </div>
    </body>
    </html>
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 980, "height": 680})
        await page.set_content(html, wait_until="networkidle")
        await page.screenshot(path=out_png, omit_background=True)
        await browser.close()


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


def build_segment(audio_path: str, char_img: str, bubble_img: str):
    audio = AudioFileClip(audio_path)
    duration = audio.duration
    bg_path = get_or_create_bg()
    bg = ImageClip(bg_path).set_duration(duration).resize((1080, 1920))
    bubble = ImageClip(bubble_img).set_duration(duration).set_position(("center", 160))

    base, ext = os.path.splitext(char_img)
    open_img = f"{base}_open{ext}"
    has_open = os.path.exists(open_img)
    if has_open:
        ensure_transparent(open_img)

    step = 0.12
    char_clips = []
    t = 0.0
    while t < duration:
        end = min(t + step, duration)
        chunk = audio.subclip(t, end).to_soundarray(fps=22050)
        vol = float(np.sqrt(np.mean(chunk ** 2))) if len(chunk) > 0 else 0.0
        is_talking = vol > 0.02
        img_to_use = open_img if (has_open and is_talking) else char_img
        h = 1140 if is_talking else 1120
        y_pos = 1920 - h
        c = (
            ImageClip(img_to_use)
            .set_start(t)
            .set_duration(end - t)
            .resize(height=h)
            .set_position(("center", y_pos))
        )
        char_clips.append(c)
        t = end

    return CompositeVideoClip([bg, *char_clips, bubble], size=(1080, 1920)).set_audio(audio)


def send_to_telegram(video_path: str, caption: str):
    if not (TG_TOKEN and TG_CHAT_ID):
        return
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendVideo"
    with open(video_path, "rb") as f:
        r = requests.post(url, data={"chat_id": TG_CHAT_ID, "caption": caption}, files={"video": f})
    if not r.ok:
        print("[TELEGRAM ERROR]", r.status_code, r.text)
    r.raise_for_status()
    print("[INFO] Video Telegram par bhej diya gaya!")


async def main():
    arg_topic = " ".join(sys.argv[1:]).strip() if len(sys.argv) > 1 else ""
    if arg_topic:
        topic = arg_topic
    elif os.getenv("GITHUB_ACTIONS") == "true" or not sys.stdin.isatty():
        topic = random.choice(DEFAULT_TOPICS)
    else:
        topic = input("Reel ka topic likhein (Enter dabayein auto-topic ke liye): ").strip() or random.choice(DEFAULT_TOPICS)

    print(f"[1/5] Script generate ho rahi hai: {topic}")
    script = generate_script(topic)
    print(json.dumps(script, ensure_ascii=False, indent=2))

    print("[2/5] Characters prepare ho rahe hain...")
    q_char = get_or_create_character(script["questioner_id"], script["questioner_prompt"])
    v_char = get_or_create_character("vaidya", "friendly Indian Ayurvedic Vaidya Ji with white beard and saffron turban")

    print("[3/5] Hindi voiceover ban raha hai...")
    q_audio = os.path.join(TEMP_DIR, "q.mp3")
    v_audio = os.path.join(TEMP_DIR, "v.mp3")
    await make_tts(script["questioner_line"], q_audio, script["questioner_gender"], is_vaidya=False)
    await make_tts(script["vaidya_line"], v_audio, "male", is_vaidya=True)

    print("[4/5] Hindi speech bubbles render ho rahe hain...")
    q_bubble = os.path.join(TEMP_DIR, "q_bubble.png")
    v_bubble = os.path.join(TEMP_DIR, "v_bubble.png")
    await render_bubble(script["questioner_line"], script.get("highlight_word_q", ""), script["top_label"], q_bubble)
    await render_bubble(script["vaidya_line"], script.get("highlight_word_v", ""), "वैद्य जी की सलाह", v_bubble)

    print("[5/5] Final 9:16 Reel render ho raha hai...")
    clip1 = build_segment(q_audio, q_char, q_bubble)
    clip2 = build_segment(v_audio, v_char, v_bubble)
    final = concatenate_videoclips([clip1, clip2], method="compose")

    out_file = os.path.join(OUTPUT_DIR, f"reel_{int(time.time())}.mp4")
    final.write_videofile(out_file, fps=24, codec="libx264", audio_codec="aac")
    print(f"\n[DONE] Video taiyar hai: {out_file}")

    send_to_telegram(out_file, f"Topic: {topic}\n\n{script['vaidya_line']}")


if __name__ == "__main__":
    asyncio.run(main())
