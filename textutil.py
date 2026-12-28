"""Hindi text helpers shared by every content module: TTS clean-up and script validation.

SCRIPT SCHEMA (used by content/gyan.py, content/tips.py and the generated yog scripts)
------------------------------------------------------------------------------------
{
  "id": "gyan_001",                 # unique
  "kind": "gyan" | "tips" | "yog",
  "title": "त्रिदोष क्या हैं?",       # on-screen title, Devanagari, max 26 characters
  "subtitle": "आयुर्वेद ज्ञान",        # small line under the title, max 34 characters (Devanagari or English)
  "hook_text": "वात पित्त कफ, आपका कौन?", # punchy on-screen hook, max 9 words, Devanagari only
  "hook_tag": "रुकिए!",              # optional short red pill text above the hook (max 22 chars)
  "board_art": "tridosha",          # a key from BOARD_ART_KEYS below
  "cards": {"intro": ("परिचय", ["पंक्ति एक", "पंक्ति दो"]), "c2": ("शीर्षक", [...])},   # 2-4 cards, <=4 rows, each row <= 38 chars
  "lines": [("chhatra", "हुक सवाल?", "intro"), ("vaid", "जवाब।", "c2"), ...],            # who, text, card key or ""
  "caption": "सोशल मीडिया के लिए 2 छोटी पंक्तियाँ",
  "hashtags": ["#आयुर्वेद", "#त्रिदोष"],
}
"""
from __future__ import annotations

import re

LATIN_TO_DEVANAGARI = {
    "ayurveda": "आयुर्वेद", "ayurvedic": "आयुर्वेदिक", "charaka": "चरक", "charak": "चरक", "samhita": "संहिता",
    "vata": "वात", "pitta": "पित्त", "kapha": "कफ", "dosha": "दोष", "agni": "अग्नि", "ojas": "ओज", "dhatu": "धातु",
    "ghee": "घी", "tulsi": "तुलसी", "amla": "आंवला", "haldi": "हल्दी", "vaidya": "वैद्य", "app": "ऐप",
    "ok": "ठीक", "wow": "वाह", "guru": "गुरु", "ji": "जी",
}

# wording that sounds like a cure or a guarantee
CLAIM_PATTERNS = ["इलाज", "ठीक हो", "ठीक कर", "दूर भगा", "जड़ से", "गारंटी", "कैंसर", "रामबाण", "चमत्कार", "100%",
                  "हमेशा के लिए", "पक्का", "बिल्कुल ठीक", "सारे रोग", "सभी रोग", "डॉक्टर की ज़रूरत नहीं", "दवा छोड़"]

HINDI_0_99 = [
    "शून्य", "एक", "दो", "तीन", "चार", "पाँच", "छह", "सात", "आठ", "नौ",
    "दस", "ग्यारह", "बारह", "तेरह", "चौदह", "पंद्रह", "सोलह", "सत्रह", "अठारह", "उन्नीस",
    "बीस", "इक्कीस", "बाईस", "तेईस", "चौबीस", "पच्चीस", "छब्बीस", "सत्ताईस", "अट्ठाईस", "उनतीस",
    "तीस", "इकतीस", "बत्तीस", "तैंतीस", "चौंतीस", "पैंतीस", "छत्तीस", "सैंतीस", "अड़तीस", "उनतालीस",
    "चालीस", "इकतालीस", "बयालीस", "तैंतालीस", "चौवालीस", "पैंतालीस", "छियालीस", "सैंतालीस", "अड़तालीस", "उनचास",
    "पचास", "इक्यावन", "बावन", "तिरेपन", "चौवन", "पचपन", "छप्पन", "सत्तावन", "अट्ठावन", "उनसठ",
    "साठ", "इकसठ", "बासठ", "तिरेसठ", "चौंसठ", "पैंसठ", "छियासठ", "सड़सठ", "अड़सठ", "उनहत्तर",
    "सत्तर", "इकहत्तर", "बहत्तर", "तिहत्तर", "चौहत्तर", "पचहत्तर", "छिहत्तर", "सतहत्तर", "अठहत्तर", "उनासी",
    "अस्सी", "इक्यासी", "बयासी", "तिरासी", "चौरासी", "पचासी", "छियासी", "सत्तासी", "अट्ठासी", "नवासी",
    "नब्बे", "इक्यानवे", "बानवे", "तिरानवे", "चौरानवे", "पचानवे", "छियानवे", "सत्तानवे", "अट्ठानवे", "निन्यानवे",
]
DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

ALLOWED_WHO = {"vaid", "chhatra", "chhatra2", "chhatri"}
KINDS = {"gyan", "tips", "yog", "pharma"}

# every key below has a picture in assets/board/<key>.png (made by tools/make_assets.py)
BOARD_ART_KEYS = [
    # concepts
    "tridosha", "vata", "pitta", "kapha", "agni", "ojas", "prakriti", "shadrasa", "dhatu", "dinacharya", "ritucharya",
    "ahara", "nidra", "vyayama", "yoga", "pranayama", "panchakarma", "abhyanga", "ushapana", "sutra", "warning",
    "herbs_general", "sunrise", "moon", "water", "spice_box", "rasoi", "kalpana", "marma", "rasashastra",
    # single herbs / foods
    "triphala", "ghee", "haldi", "tulsi", "neem", "ashwagandha", "amla", "giloy", "honey", "jeera", "adrak",
    "methi", "aloe", "brahmi", "pippali", "haritaki", "ajwain", "saunf", "hing", "dalchini", "kali_mirch",
    "shatavari", "arjuna", "guggulu_herb", "lauki", "chhaachh", "dahi", "til", "mung", "khichdi",
    # formulation forms (used by yog reels)
    "form_asava_arishta", "form_arka", "form_avaleha", "form_kvatha", "form_guggulu", "form_ghrita", "form_churna",
    "form_taila", "form_dravaka", "form_kshara", "form_lepa", "form_vati", "form_netra", "form_rasa", "form_parpati",
    "form_pishti", "form_bhasma", "form_mandura", "form_lauha",
]
THEME_KEYS = ["gurukul", "garden", "rasoi", "aushadhalaya", "evening", "ghat"]


def digits_to_hindi(t: str) -> str:
    t = t.translate(DEVANAGARI_DIGITS)

    def repl(m):
        n = m.group(0)
        val = int(n)
        if val == 100:
            return "सौ"
        if 0 <= val < 100:
            return HINDI_0_99[val]
        return " ".join(HINDI_0_99[int(c)] for c in n)
    return re.sub(r"\d+", repl, t)


_TTS_PRONOUNCE = (
    ("विशेषतः", "विशेषतह"), ("सामान्यतः", "सामान्यतह"), ("प्रायः", "प्रायह"),
    ("अंततः", "अंततह"), ("पुनः", "पुनह"), ("दुःख", "दुख"), ("निः", "निह "),
    ("हृदय", "ह्रिदय"), ("हृद्य", "ह्रिद्य"), ("हृद्रोग", "ह्रिद्रोग"),
    ("गृध्रसी", "ग्रिध्रसी"), ("घृत", "घ्रित"), ("कृमि", "क्रिमि"),
    ("वृष्य", "व्रिश्य"), ("वृद्धि", "व्रिद्धि"), ("मृदु", "म्रिदु"),
    ("तृष्णा", "त्रिष्णा"), ("ऋतु", "रितु"), ("ऋषि", "रिषि"),
)


def tts_pronounce(text: str) -> str:
    t = text.replace("॰", "").replace("ऽ", "")
    for src, dst in _TTS_PRONOUNCE:
        t = t.replace(src, dst)
    t = re.sub(r"ः(?=\s|[।?!,]|$)", "ह", t)
    return t.replace("ः", "")


def normalize_for_tts(text: str) -> str:
    t = digits_to_hindi(text.replace("|", "।"))
    for src, dst in LATIN_TO_DEVANAGARI.items():
        t = re.sub(rf"\b{re.escape(src)}\b", dst, t, flags=re.IGNORECASE)
    t = re.sub(r"[​‌‍]", "", t)
    for ch in ("…", "...", "—", "–", ":", ";"):
        t = t.replace(ch, ", ")
    t = re.sub(r"[\"'“”‘’()\[\]{}*_#`~/\\<>@]", "", t)
    t = t.replace("\n", " ")
    t = re.sub(r"(?<=[ऀ-ॿ])\.(?=\s|$)", "।", t)
    t = re.sub(r"\s*,\s*", ", ", t)
    t = re.sub(r"(,\s*){2,}", ", ", t)
    t = re.sub(r"\s+([।?!,])", r"\1", t)
    t = re.sub(r"\s+", " ", t).strip(" ,")
    if t and t[-1] not in "।?!":
        t += "।"
    return t


def validate_line(text: str, check_claims: bool = True) -> None:
    latin = re.findall(r"[A-Za-z]+", text)
    if latin:
        raise ValueError(f"line still has Roman/English words {latin[:5]}. Use Devanagari only")
    for sentence in re.split(r"[।?!]", text):
        if len(sentence.split()) > 20:
            raise ValueError("a sentence is longer than 20 words. Use short spoken sentences")
    hits = [p for p in CLAIM_PATTERNS if p in text]
    if check_claims and hits:
        raise ValueError(f"contains cure/guarantee wording {hits}. Say 'ग्रंथों में बताया गया है' instead")


def validate_script(s: dict, words_min: int = 58, words_max: int = 100) -> list[str]:
    """Return a list of problems (empty list = the script is good)."""
    errs: list[str] = []
    sid = s.get("id", "?")

    def bad(msg):
        errs.append(f"[{sid}] {msg}")

    for key in ("id", "kind", "title", "hook_text", "board_art", "cards", "lines", "caption"):
        if not s.get(key):
            bad(f"missing '{key}'")
    if errs:
        return errs
    if s["kind"] not in KINDS:
        bad("kind must be gyan, tips or yog")
    if s["board_art"] not in BOARD_ART_KEYS:
        bad(f"board_art '{s['board_art']}' not in BOARD_ART_KEYS")
    if len(s["title"]) > 26:
        bad("title longer than 26 characters")
    if len(s.get("subtitle", "")) > 34:
        bad("subtitle longer than 34 characters")
    if re.search(r"[A-Za-z0-9]", s["hook_text"]) or len(s["hook_text"].split()) > 10:
        bad("hook_text must be Devanagari only (no digits) and at most 10 words")
    try:
        validate_line(s["hook_text"])
    except ValueError as exc:
        bad(f"hook_text: {exc}")
    if len(s.get("hook_tag", "")) > 24:
        bad("hook_tag longer than 24 characters")
    cards = s["cards"]
    if not 1 <= len(cards) <= 5:
        bad("need 1 to 5 cards")
    for k, v in cards.items():
        title, rows = v
        if not 1 <= len(rows) <= 4:
            bad(f"card {k}: 1 to 4 rows")
        if len(title) > 18:
            bad(f"card {k}: title longer than 18 characters")
        for r in rows:
            if len(r) > 40:
                bad(f"card {k}: row longer than 40 characters: {r[:20]}…")
    lines = s["lines"]
    if not 6 <= len(lines) <= 10:
        bad("need 6 to 10 lines")
        return errs
    words = 0
    for i, ln in enumerate(lines):
        who, text, card = ln
        if who not in ALLOWED_WHO:
            bad(f"line {i + 1}: who must be vaid/chhatra/chhatra2/chhatri")
        if card and card not in cards:
            bad(f"line {i + 1}: card '{card}' not in cards")
        t = normalize_for_tts(text)
        if t != text and re.sub(r"\s+", "", t) != re.sub(r"\s+", "", text):
            bad(f"line {i + 1}: contains characters/digits that get rewritten; write plain Devanagari, numbers in words")
        try:
            validate_line(t)
        except ValueError as exc:
            bad(f"line {i + 1}: {exc}")
        words += len(t.split())
    if lines[0][0] != "chhatra":
        bad("line 1 must be the student (chhatra) asking the hook question")
    if not any(l[0] == "vaid" for l in lines):
        bad("need vaid lines")
    if not any(l[0] == "chhatri" for l in lines):
        bad("need at least one chhatri reaction line")
    if not words_min <= words <= words_max:
        bad(f"dialogue has {words} words, must be {words_min} to {words_max}")
    return errs


def check_module(scripts: list[dict], kind: str) -> int:
    """Run from a content module's __main__: prints problems, returns the number of bad scripts."""
    seen, bad = set(), 0
    for s in scripts:
        errs = validate_script(s)
        if s.get("kind") != kind:
            errs.append(f"[{s.get('id')}] kind must be {kind}")
        if s.get("id") in seen:
            errs.append(f"[{s.get('id')}] duplicate id")
        seen.add(s.get("id"))
        if errs:
            bad += 1
            print("\n".join(errs))
    print(f"{len(scripts)} scripts, {bad} with problems")
    return bad

OPTIONAL_SCRIPT_META = ("source_ref", "series", "series_ep", "hook_type", "theme")
