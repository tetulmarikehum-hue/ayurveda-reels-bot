# 🪔 Ayurveda Reels Bot (manual)

Animated classroom reels: **वैद्य गुरुजी + 3 विद्यार्थी**, lip-sync Hindi voice, hook banner, board cards, BGM + SFX.
Teen tarah ki reels:

| mode | kya banta hai | scripts |
|---|---|---|
| `yog` | Ayurvedic Formulary ke classical yog (asava, churna, vati, ghrita, taila, rasa, bhasma…) | 427 yog, har run me alag hook |
| `gyan` | Ayurveda ka general gyan (tridosha, agni, ojas, dinacharya…) | 36 hand-written |
| `tips` | Ghar ke aayurvedic tips (ushapana, chhaachh, triphala…) | 36 hand-written |

Koi cron/auto-run **nahi** hai. Aap khud chalate ho. Default `rotate` me har run **ek reel** banata hai, baari baari se **yog → gyan → tips → yog…** (history.json yaad rakhta hai ki pichli kaun si thi).

## GitHub se chalana
1. Repo me **Settings → Secrets and variables → Actions** me (optional) `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` daalo. Variable `PLAY_STORE_URL` bhi chaho to.
2. **Actions → "Ayurveda Reel (manual)" → Run workflow**.
   - `mode`: rotate (default) / yog / gyan / tips / random / next
   - `query`: khali chhodo (auto, repeat nahi hoga) ya naam/id likho: `अभयारिष्ट`, `च्यवनप्राश`, `yog_1_1`, `gyan_005`
   - `count`: ek baar me 1-5 reels
3. Video **Artifacts → reels** se download karo (mp4 + caption .txt). Telegram token ho to wahan bhi aa jayegi.
4. Aap Instagram/YouTube par **khud post** karte ho; caption `.txt` me ready hai.

`history.json` har run ke baad commit hota hai taki wahi topic dobara na aaye.

## Local run
```bash
pip install -r requirements.txt   # + ffmpeg, aur Noto Sans Devanagari font
python main.py yog                # random yog
python main.py yog "अभयारिष्ट"     # ek specific yog
python main.py gyan               # random gyan
COUNT=3 python main.py random     # 3 reels
DRY_RUN=1 python main.py tips     # sirf video, history/Telegram skip
OFFLINE_DEMO=1 python main.py     # nakli awaaz, internet ke bina test
```
Custom script: `CUSTOM_TEXT` me lines do (`vaid: ...`, `chhatra: ...`, `chhatri: ...`).

## Safety (important)
- Har reel "ग्रंथों में … बताया गया है" bhasha me hai; **koi dose/matra nahi**, koi "ilaaj/guarantee" shabd nahi (validator rokta hai).
- Har yog reel ka aakhri message: **वैद्य की सलाह से ही**.
- Rasa/bhasma/parpati/pishti jaise yog (167 records `supervised`) me alag line: *ghar par kabhi na banayein*.
- Gambhir bimariyon (kshay, kushth, apasmar…) ko spoken uses se hata diya gaya hai.
- Caption me "शैक्षिक जानकारी, चिकित्सकीय सलाह नहीं" hai.

## Folder
```
main.py            pipeline (pick → script → voice → mix → render → deliver)
content/           gyan.py, tips.py (hand-written), yog.py (generator)
data/yogas.json    443 cleaned formulations (data/raw = original batches; tools/merge_data.py)
themes.py          6+2 scene themes (garden, rasoi, aushadhalaya, ghat, evening, monsoon, dawn)
animator.py, visuals.py, characters.py   engine
audiomix.py        BGM ducking + SFX
assets/            backgrounds(9) props(48) decor(8) effects(15) board art(79) audio(14) characters
tools/make_assets.py   saare procedural assets dobara banata hai  (--only board|bg|props|decor|fx)
tools/make_audio.py    BGM/SFX dobara banata hai
```

## Naya content jodna
- `content/gyan.py` / `content/tips.py` me dict add karo (schema `textutil.py` ke docstring me), phir `python -m content.gyan` se validate.
- Yog ka text badalna ho to `FORM_INFO` / `REACT*` lists `content/yog.py` me hain; `python -m content.yog` sab 427 ko validate karta hai.
- Naya board picture: `tools/assets_board.py` me SPEC add karo, `BOARD_ART_KEYS` me key daalo.
