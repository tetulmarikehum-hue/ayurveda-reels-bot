# Ayurveda Reels Generator (Computer Setup)

Is folder mein aapke liye starter 2D assets (`assets/bg.png`, `vaidya.png`, `ramu.png`, `priya.png`) pehle se maujood hain. Naye characters topic ke hisaab se apne aap AI se generate ho jayenge.

## Setup Kaise Karein (Windows / Mac / Linux)

1. **Python 3.10+ install karein** (agar pehle se nahi hai).
2. Terminal/CMD mein is folder ke andar jayein aur dependencies install karein:
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```
3. `.env.example` file ko rename karke `.env` banayein aur usmein apni free **Groq API Key** (`console.groq.com`) daalein.
4. Video banane ke liye run karein:
   ```bash
   python generate_reel.py "Subah khali pet amla khane ke fayde"
   ```
5. Banaya gaya video `output/` folder mein save ho jayega!
