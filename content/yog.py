"""Builds a yog (formulation) reel script for any record of data/yogas.json.

Every script follows the schema in textutil.py and is checked by validate_script().
Wording is always "ग्रंथों में ... बताया गया है"; no doses, no cure claims, always "वैद्य की सलाह".
Run `python -m content.yog` to validate every usable record.
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from textutil import validate_script  # noqa: E402

DATA = ROOT / "data" / "yogas.json"

NUM = ("शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस इक्कीस बाईस तेईस "
       "चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस "
       "इकतालीस बयालीस तैंतालीस चौवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास").split()


def num_words(n: int) -> str:
    return NUM[n] if n < len(NUM) else "पचास से ज़्यादा"


FRIENDLY = {
    "त्वक": "दालचीनी", "एला": "इलायची", "सूक्ष्मैला": "छोटी इलायची", "मरिच": "काली मिर्च", "शुण्ठी": "सोंठ", "हरीतकी": "हरड़",
    "आमलकी": "आंवला", "बिभीतक": "बहेड़ा", "पिप्पली": "पीपली", "हरिद्रा": "हल्दी", "गुडूची": "गिलोय", "यष्टी": "मुलेठी",
    "तेजपत्र": "तेजपत्ता", "सैन्धव लवण": "सेंधा नमक", "गोघृत": "गाय का घी", "श्वेत जीरक": "सफ़ेद जीरा", "कृष्ण जीरक": "काला जीरा",
    "द्राक्षा": "मुनक्का", "गुड": "गुड़", "मधु": "शहद", "शर्करा": "शक्कर", "तिल": "तिल", "तैल": "तेल", "धान्यक": "धनिया",
    "जीरक": "जीरा", "हिङ्गु": "हींग", "यव": "जौ", "लवङ्ग": "लौंग", "जातीफल": "जायफल", "नागकेशर": "नागकेसर", "अश्वगन्धा": "अश्वगंधा",
    "शतावरी": "शतावरी", "वासा": "अडूसा", "कण्टकारी": "कटेरी", "चित्रक": "चित्रक", "देवदारु": "देवदार", "मुस्ता": "नागरमोथा",
}
USE_FRIENDLY = {
    "कास": "खाँसी", "श्वास": "साँस की तकलीफ़", "अग्निमान्द्य": "कमज़ोर पाचन", "मन्दाग्नि": "कमज़ोर पाचन", "ज्वर": "बुखार",
    "शूल": "दर्द", "शोथ": "सूजन", "शोफ": "सूजन", "वातरोग": "वात के विकार", "दौर्बल्य": "कमज़ोरी", "अतीसार": "दस्त", "छर्दि": "उलटी",
    "कार्श्य": "दुबलापन", "अजीर्ण": "अपच", "हिक्का": "हिचकी", "नेत्ररोग": "आँखों के विकार", "अश्मरी": "पथरी", "कण्डू": "खुजली",
    "दाह": "जलन", "व्रण": "घाव", "अरुचि": "भोजन में अरुचि", "अम्लपित्त": "अम्लपित्त", "ग्रहणी": "ग्रहणी", "कृमि": "पेट के कृमि",
    "भगन्दर": "भगंदर", "शिरोरुजा": "सिरदर्द", "केशपात": "बाल झड़ना", "पलित": "बाल सफ़ेद होना", "कर्ण स्राव": "कान से स्राव",
    "कर्ण रोग": "कान के विकार", "श्वित्ररोग": "सफ़ेद दाग", "गण्डमाला": "गले की गाँठें", "मुख रोग": "मुँह के रोग",
    "दन्त रोग": "दाँतों के रोग", "अर्शोरोग": "अर्श", "शूलरोग": "दर्द", "बस्तिरोग": "मूत्राशय के विकार", "त्वग्दोष": "त्वचा के विकार",
    "दुष्टनाडीव्रण": "पुराने घाव", "कफवातज नाडी व्रण": "कफ वात वाले पुराने घाव", "नाडी व्रण": "पुराने घाव", "अवबाहुक": "कंधे की जकड़न",
    "वातरक्तरुजा": "वातरक्त का दर्द", "रक्तगत वात": "वातरक्त", "वातरक्त": "वातरक्त", "पित्त दाह": "पित्त की जलन",
    "पाण्डु": "पांडु", "कामला": "कामला", "आमवात": "आमवात", "गुल्म": "गुल्म", "अर्श": "अर्श", "उदर": "पेट के विकार",
}
SEVERE = {"क्षय", "राजयक्ष्मा", "कुष्ठ", "अपस्मार", "उन्माद", "विष", "विषूचिका", "विद्रधि", "हृद्रोग", "वन्ध्यत्व", "शुक्रक्षय",
          "प्रमेह", "मेह", "रक्तपित्त", "सन्निपात ज्वर", "वातरक्त", "मूर्च्छा", "प्लीहा रोग", "प्लीहा"}

# form -> (vaid explanation, card title, 3 card rows, hook question, banner text, hashtag)
FORM_INFO = {
    "asava_arishta": ("इसे जड़ी बूटियों के रस या काढ़े में गुड़ और शहद मिलाकर, खमीर उठाकर बनाते हैं।",
                      "आसव और अरिष्ट", ["आसव: बिना पकाए खमीर उठाना", "अरिष्ट: काढ़ा पकाकर खमीर उठाना", "इस क्रिया को संधान कहते हैं"],
                      "गुरुजी, आसव और अरिष्ट में फ़र्क क्या होता है?", "आसव और अरिष्ट का फ़र्क", "#आसव"),
    "arka": ("अर्क में जड़ी बूटियों को पानी के साथ भाप से खींचकर उसका सार निकालते हैं।", "अर्क क्या है?",
             ["द्रव्य को पानी में भिगोना", "भाप बनाकर ठंडा करना", "टपका हुआ सार ही अर्क"],
             "गुरुजी, अर्क काढ़े से अलग कैसे बनता है?", "अर्क बनने का तरीका", "#अर्क"),
    "avaleha": ("अवलेह गाढ़ा चाटने वाला पाक है, जो काढ़े को चाशनी में पकाकर बनता है।", "अवलेह क्या है?",
                ["अवलेह यानी चाटने योग्य", "काढ़ा और चाशनी में पाक", "शहद अक्सर बाद में मिलाते हैं"],
                "गुरुजी, अवलेह को चाटने वाली औषधि क्यों कहते हैं?", "अवलेह, यानी चाटने की औषधि", "#अवलेह"),
    "kvatha": ("क्वाथ यानी काढ़ा, जिसमें जड़ी बूटियों को पानी में उबालकर छान लेते हैं।", "क्वाथ क्या है?",
               ["क्वाथ यानी काढ़ा", "कूटे द्रव्य पानी में उबालें", "पानी घटाकर छान लें"],
               "गुरुजी, क्वाथ और चूर्ण में क्या फ़र्क है?", "क्वाथ यानी काढ़ा", "#क्वाथ"),
    "guggulu": ("इसमें शुद्ध गुग्गुलु को जड़ी बूटियों के साथ कूटकर गोली या वटी बनाते हैं।", "गुग्गुलु कल्प",
                ["शुद्ध गुग्गुलु मुख्य द्रव्य", "जड़ी बूटियों के साथ कूटना", "घी मिलाकर गोली बनाना"],
                "गुरुजी, गुग्गुलु वाले योग इतने प्रसिद्ध क्यों हैं?", "गुग्गुलु की ख़ासियत", "#गुग्गुलु"),
    "ghrita": ("घृत कल्प में काढ़े और कल्क के साथ घी को धीमी आँच पर पकाया जाता है।", "घृत कल्प",
               ["घी, काढ़ा और कल्क", "धीमी आँच का पाक", "इसे स्नेह पाक कहते हैं"],
               "गुरुजी, घी में जड़ी बूटियाँ क्यों पकाई जाती हैं?", "औषधीय घृत का राज़", "#घृत"),
    "churna": ("चूर्ण में सूखी जड़ी बूटियों को कूटकर कपड़े से छान लिया जाता है।", "चूर्ण कल्पना",
               ["सूखे द्रव्य कूटना", "कपड़े से छानना", "महीन चूर्ण तैयार"],
               "गुरुजी, चूर्ण बनाने का शास्त्रीय तरीका क्या है?", "चूर्ण का शास्त्रीय तरीका", "#चूर्ण"),
    "taila": ("तैल कल्प में तिल या सरसों का तेल, काढ़े और कल्क के साथ पकाया जाता है।", "तैल कल्प",
              ["तेल, काढ़ा और कल्क", "धीमी आँच पर पाक", "ज़्यादातर बाहरी प्रयोग"],
              "गुरुजी, औषधीय तेल बनाने में इतना समय क्यों लगता है?", "औषधीय तेल का राज़", "#तैल"),
    "dravaka": ("द्रावक वह रूप है, जिसमें ठोस द्रव्य को घोलकर तरल बनाया जाता है।", "द्रावक क्या है?",
                ["ठोस द्रव्य", "घोलकर तरल रूप", "विशेष विधि वाला योग"],
                "गुरुजी, द्रावक किसे कहते हैं?", "द्रावक का अर्थ जानिए", "#द्रावक"),
    "kshara": ("क्षार में पौधे को जलाकर राख को पानी में घोलते और छानकर सुखाते हैं।", "क्षार कल्पना",
               ["पौधे की राख", "पानी में घोलकर छानना", "सुखाने पर क्षार"],
               "गुरुजी, राख से भी औषधि बनती है क्या?", "राख से बनी औषधि", "#क्षार"),
    "lepa": ("लेप बाहरी प्रयोग का रूप है, जिसमें जड़ी बूटियों की लुगदी त्वचा पर लगाते हैं।", "लेप क्या है?",
             ["जड़ी बूटियों की लुगदी", "सिर्फ़ बाहरी प्रयोग", "खाने के लिए नहीं"],
             "गुरुजी, लेप किसे कहते हैं?", "लेप यानी बाहरी औषधि", "#लेप"),
    "vati": ("वटी या गुटिका में चूर्ण को रस या चाशनी से गूँथकर गोली बनाते हैं।", "वटी और गुटिका",
             ["चूर्ण तैयार करना", "रस या चाशनी से गूँथना", "गोली बनाकर सुखाना"],
             "गुरुजी, वटी और गुटिका में क्या फ़र्क है?", "वटी और गुटिका का राज़", "#वटी"),
    "netra": ("नेत्र योग आँखों में बाहरी प्रयोग के लिए बनते हैं और बेहद सावधानी माँगते हैं।", "नेत्र योग",
              ["आँखों के लिए बाहरी प्रयोग", "बहुत सूक्ष्म तैयारी", "आँखों में अपने आप न डालें"],
              "गुरुजी, आँखों की औषधियाँ अलग क्यों होती हैं?", "आँखों की औषधि का सच", "#नेत्र"),
    "rasa": ("रस औषधियों में पारद और गंधक जैसे द्रव्यों को शुद्ध करके विशेष संस्कार दिए जाते हैं।", "रस औषधि",
             ["पारद और गंधक आधारित", "शुद्धि और संस्कार ज़रूरी", "सिर्फ़ वैद्य की देखरेख में"],
             "गुरुजी, क्या रस औषधियाँ घर पर बनाई जा सकती हैं?", "घर पर बनाएँ? रुकिए!", "#रसशास्त्र"),
    "parpati": ("पर्पटी में शुद्ध पारद और गंधक की कज्जली को गरम करके पतली परत की तरह जमाते हैं।", "पर्पटी कल्प",
                ["पारद गंधक की कज्जली", "गरम कर परत जमाना", "विशेष वैद्य की निगरानी"],
                "गुरुजी, पर्पटी नाम क्यों पड़ा?", "पर्पटी नाम का राज़", "#पर्पटी"),
    "pishti": ("पिष्टी में मोती या रत्न जैसे द्रव्य को गुलाबजल में घोटकर बारीक रूप देते हैं।", "पिष्टी क्या है?",
               ["रत्न या मोती जैसा द्रव्य", "गुलाबजल में घोटना", "बारीक पिसा रूप"],
               "गुरुजी, पिष्टी किस चीज़ से बनती है?", "पिष्टी का रहस्य", "#पिष्टी"),
    "bhasma": ("भस्म में धातु या खनिज को शुद्ध करके अग्नि में बार बार तपाकर राख जैसा बनाते हैं।", "भस्म परीक्षा",
               ["वारितर: पानी पर तैरे", "रेखापूर्ण: रेखाओं में समाए", "निश्चंद्र: चमक न बचे"],
               "गुरुजी, भस्म की असली पहचान क्या है?", "भस्म की असली पहचान", "#भस्म"),
    "mandura": ("मंडूर में लौह के मल को शुद्ध करके छाछ जैसे द्रव्यों के साथ संस्कारित करते हैं।", "मंडूर कल्प",
                ["लौह का मंडूर", "शुद्धि और संस्कार", "वैद्य की देखरेख ज़रूरी"],
                "गुरुजी, मंडूर किसे कहते हैं?", "मंडूर का रहस्य", "#मंडूर"),
    "lauha": ("लौह योग में शुद्ध किए गए लौह को जड़ी बूटियों के साथ संस्कारित किया जाता है।", "लौह कल्प",
              ["शुद्ध किया हुआ लौह", "जड़ी बूटियों से संस्कार", "वैद्य की सलाह से ही"],
              "गुरुजी, लौह वाले योग कैसे बनते हैं?", "लौह योग का रहस्य", "#लौह"),
}
TAGS = ["रुकिए! पहले ये जानिए", "ज्यादातर लोग नहीं जानते", "असली सच सुनिए!", "ध्यान से सुनिए!", "क्या आप जानते हैं?", "ज़रूर सेव कीजिए!", "बड़ी काम की बात!"]
REACT1 = ["अरे वाह! इसमें कौन कौन सी चीज़ें पड़ती हैं?", "सच में? इसके मुख्य घटक क्या हैं गुरुजी?", "सुनने में दिलचस्प है! इसमें क्या क्या डलता है?"]
REACT2 = ["तो क्या इसे घर पर खुद ही बना सकते हैं?", "गुरुजी, क्या इसे बिना पूछे लेना सही होगा?", "अरे, इसे तो खुद भी ट्राई कर लें क्या?"]
ASK_USE = ["और ग्रंथों में इसका असली प्रयोग किसलिए बताया है?", "इसे किन बातों में याद रखना सबसे ज़रूरी है?", "गुरुजी, छात्र और दर्शक इसे किस संदर्भ में जानें?"]
_DEVA = re.compile(r"^[ऀ-ॿ\s\-]+$")


def clean_name(n: str) -> str:
    n = re.sub(r"\([^)]*\)", "", n)
    n = re.sub(r"\(.*$", "", n)
    return re.sub(r"\s+", " ", n).strip(" -")


def friendly_ing(n: str) -> str:
    return FRIENDLY.get(n.strip(), n.strip())


def safe_uses(rec) -> list[str]:
    out = []
    for u in rec["uses"]:
        hi = u["hi"].strip().strip(".,;:।").strip()
        words = hi.split()
        if hi in SEVERE or any(w in SEVERE or w.endswith("कुष्ठ") for w in words) or not _DEVA.match(hi) or len(hi) > 20:
            continue
        f = USE_FRIENDLY.get(hi, hi)
        if f not in out:
            out.append(f)
    return out


def load() -> list[dict]:
    return json.load(open(DATA, encoding="utf-8"))


def usable(recs: list[dict]) -> list[dict]:
    out, seen = [], set()
    for r in recs:
        name = clean_name(r["spoken"])
        if not name or not _DEVA.match(name) or len(name) > 26 or any(len(w) > 17 for w in name.split()):
            continue
        if r["form"] not in FORM_INFO or (name, r["form"]) in seen or not safe_uses(r):
            continue
        seen.add((name, r["form"]))
        r = dict(r, _name=name)
        out.append(r)
    return out


def _rows_join(items: list[str], limit=4, width=36) -> list[str]:
    rows, cur = [], ""
    for it in items:
        nxt = f"{cur} • {it}" if cur else it
        if len(nxt) <= width:
            cur = nxt
        else:
            if cur:
                rows.append(cur)
            cur = it
        if len(rows) == limit:
            break
    if cur and len(rows) < limit:
        rows.append(cur)
    return rows[:limit]


def _patterns(rec, uses):
    """(id, chhatra hook line, banner text) candidates that fit this record."""
    name, f = rec["_name"], FORM_INFO[rec["form"]]
    n = len(rec["ingredients"])
    c = [("name", f"गुरुजी, {name} का नाम सुना है, आख़िर यह है क्या?", f"{name} का रहस्य जानिए"),
         ("form", f[3], f[4])]
    if 8 <= n <= 50:
        c.append(("count", f"गुरुजी, एक ही योग में {num_words(n)} द्रव्य, यह कैसे बनता होगा?", f"एक योग में {num_words(n)} द्रव्य!"))
    if uses:
        c.append(("use", f"गुरुजी, {uses[0]} के लिए ग्रंथों में कौन सा योग बताया गया है?", f"{uses[0]} पर ग्रंथों की राय"))
    if rec.get("supervised"):
        c.append(("safe", f"गुरुजी, क्या {name} जैसा योग घर पर बनाया जा सकता है?", "घर पर बनाएँ? रुकिए!"))
    if "रसायन" in (rec.get("special") or []):
        c.append(("rasayana", f"गुरुजी, {name} को रसायन क्यों कहा जाता है?", "रसायन का मतलब जानिए"))
    return c


def build(rec: dict, seed: int = 0, avoid_hooks: set | None = None) -> dict:
    """rec must come from usable(). Retries with progressively shorter wording until the script fits."""
    s = None
    for trim in range(4):
        s = _build(rec, seed, avoid_hooks, trim)
        if not validate(s):
            break
    return s


def _build(rec, seed, avoid_hooks, trim):
    rng = random.Random(f"{rec['id']}-{seed}")
    f = FORM_INFO[rec["form"]]
    name, form_hi = rec["_name"], rec["form_hi"]
    uses = safe_uses(rec)
    ings = [i for i in rec["ingredients"] if _DEVA.match(i["name"])]
    herbs = [friendly_ing(i["name"]) for i in ings]
    pats = _patterns(rec, uses)
    fresh = [p for p in pats if not avoid_hooks or p[2] not in avoid_hooks]
    pid, hook_q, hook_banner = rng.choice(fresh or pats)

    lines = [("chhatra", hook_q, "intro"),
             ("vaid", f"यह है {name}, {form_hi} रूप का शास्त्रीय योग।", "intro"),
             ("vaid", f[0], "form"),
             ("chhatri", rng.choice(REACT1), "")]
    if len(herbs) >= 3:
        k = len(ings)
        tail = f" कुल {num_words(k)} घटक गिने गए हैं।" if 6 <= k <= 50 and trim < 1 else ""
        lines.append(("vaid", f"{herbs[0]}, {herbs[1]} और {herbs[2]} जैसे द्रव्य पड़ते हैं।{tail}", "ing"))
    elif herbs:
        lines.append(("vaid", f"इसमें {' और '.join(herbs[:2])} जैसे द्रव्य मिलते हैं।", "ing"))
    else:
        lines.append(("vaid", "इसके सभी घटक ग्रंथ में विस्तार से लिखे गए हैं।", "ing"))
    lines.append(("chhatra2", rng.choice(ASK_USE), ""))
    ext = " में बाहरी रूप से" if rec["form"] in ("taila", "lepa", "netra") else " में"
    if len(uses) >= 3 and trim < 2:
        lines.append(("vaid", f"ग्रंथों में इसे {uses[0]}, {uses[1]} और {uses[2]} जैसी स्थितियों{ext} बताया गया है।", "uses"))
    elif uses:
        lines.append(("vaid", f"ग्रंथों में इसे {' और '.join(uses[:2])} जैसी स्थितियों{ext} बताया गया है।", "uses"))
    else:
        lines.append(("vaid", "इसके प्रयोग की सूची लंबी है, और उसे वैद्य ही परखकर तय करते हैं।", "uses"))
    lines.append(("chhatri", rng.choice(REACT2), ""))
    if rec.get("supervised"):
        safe = ("नहीं! ऐसे योग में शुद्धि और विशेष विधि लगती है। इसे घर पर कभी न बनाएँ, केवल वैद्य की देखरेख में लें।",
                ["घर पर कभी न बनाएँ", "विशेष शुद्धि ज़रूरी", "केवल वैद्य की देखरेख में"])
    elif rec.get("external_only") or rec["form"] in ("lepa", "netra"):
        safe = ("नहीं! यह बाहरी प्रयोग का योग है, और विधि सावधानी माँगती है। वैद्य की सलाह से ही लगाएँ।",
                ["केवल बाहरी प्रयोग", "खाने के लिए नहीं", "वैद्य की सलाह से ही"])
    else:
        safe = ("नहीं! मात्रा और विधि व्यक्ति के अनुसार तय होती है। इसलिए वैद्य की सलाह से ही लें।",
                ["मात्रा व्यक्ति पर निर्भर", "अपने आप न शुरू करें", "वैद्य की सलाह ज़रूरी"])
    if trim >= 3:
        safe = ("नहीं! इसे वैद्य की सलाह और देखरेख में ही लें।", safe[1])
    lines.append(("vaid", safe[0], "safe"))

    ing_rows = _rows_join(herbs[:10]) or ["घटक ग्रंथ में देखें"]
    if len(ings) > 10 and len(ing_rows) == 4:
        ing_rows[3] = "और भी कई द्रव्य"
    use_rows = []
    for u in uses[:4]:
        use_rows.append(u[:38])
    cards = {
        "intro": (form_hi[:18], [name, f"रूप: {form_hi}", "स्रोत: आयुर्वेदिक फार्मूलरी"]),
        "form": (f[1], f[2]),
        "ing": ("मुख्य घटक", ing_rows),
        "uses": ("ग्रंथों में उपयोग", use_rows or ["सूची वैद्य परखते हैं"]),
        "safe": ("सावधानी", safe[1]),
    }
    title = name
    s = {
        "id": "yog_" + rec["id"].replace(":", "_"), "kind": "yog", "form": rec["form"], "title": title,
        "subtitle": form_hi[:34], "hook_text": hook_banner, "hook_tag": rng.choice(TAGS), "board_art": "form_" + rec["form"],
        "cards": cards, "lines": lines, "hook_id": pid,
        "caption": f"{name} ({form_hi}) — घटक ट्रिक: {ghatak_trick(herbs, 6)[0] or 'ग्रंथ अनुसार'}\nघर पर आज़माने से पहले वैद्य की सलाह ज़रूर लें।",
        "hashtags": ["#आयुर्वेद", "#आयुर्वेदिकऔषधि", f[5], "#आयुर्वेदज्ञान"],
    }
    return s


def find(recs: list[dict], query: str) -> list[dict]:
    q = query.strip()
    if re.fullmatch(r"\d+:\d+", q):
        return [r for r in recs if r["id"] == q]
    return [r for r in recs if q in r["_name"]]


def validate(s):
    return validate_script(s, words_min=48, words_max=104)


def _first_akshar(word: str) -> str:
    """Extract the first clean Devanagari syllable/akshar for a memory trick."""
    w = re.sub(r"[^\u0900-\u097F]", "", str(word or "")).strip()
    if not w:
        return ""
    # Take first consonant/vowel + any combining matras/virama-joined second consonant
    m = re.match(r"^[\u0904-\u0939\u0958-\u0961](?:[\u093A-\u094F\u0951-\u0957\u0901-\u0903\u093C])*(?:\u094D[\u0915-\u0939][\u093A-\u094F\u0901-\u0903]*)?", w)
    return m.group(0) if m else w[0]


def ghatak_trick(herbs: list[str], max_n: int = 8) -> tuple[str, list[str]]:
    """Build a crisp Devanagari acronym trick & short decode rows for yog ingredients."""
    uniq = []
    for h in herbs:
        hh = h.strip()
        if hh and hh not in uniq:
            uniq.append(hh)
    picked = uniq[:max_n]
    if not picked:
        return "", []
    aks = [_first_akshar(h) for h in picked]
    code = " - ".join(a for a in aks if a)
    pairs = [f"{a} से {h}" for a, h in zip(aks, picked) if a]
    # Pack 2 pairs per row so card has <= 4 neat rows, each <= 36 chars
    rows = [f"ट्रिक: {code}"[:36]]
    for i in range(0, len(pairs), 2):
        row = " | ".join(pairs[i:i+2])
        rows.append(row[:36])
        if len(rows) >= 4:
            break
    return code, rows


if __name__ == "__main__":
    recs = usable(load())
    bad = 0
    pat = {}
    for r in recs:
        for seed in range(3):
            s = build(r, seed)
            errs = validate(s)
            pat[s["hook_id"]] = pat.get(s["hook_id"], 0) + 1
            if errs:
                bad += 1
                if bad <= 25:
                    print("\n".join(errs))
    print(f"{len(recs)} usable of 443; {bad} problem scripts over {len(recs) * 3}; patterns {pat}")



def build_full(rec: dict, seed: int = 0, avoid_hooks: set | None = None) -> dict:
    """Complete, attractive, hooky multi-minute script covering ALL ingredients & uses of a yog."""
    rng = random.Random(f"{rec['id']}-full-{seed}")
    f = FORM_INFO[rec["form"]]
    name, form_hi = rec["_name"], rec["form_hi"]
    uses = safe_uses(rec)
    ings = [i for i in rec["ingredients"] if _DEVA.match(i["name"])]
    herbs = [friendly_ing(i["name"]) for i in ings]
    pats = _patterns(rec, uses)
    fresh = [p for p in pats if not avoid_hooks or p[2] not in avoid_hooks]
    pid, hook_q, hook_banner = rng.choice(fresh or pats)

    cards: dict[str, tuple[str, list[str]]] = {}
    intro_rows = [name, f"रूप: {form_hi}", "स्रोत: आयुर्वेदिक फार्मूलरी"]
    if rec.get("special"):
        intro_rows.append("विशेष: " + ", ".join(str(x) for x in rec["special"][:2]))
    cards["intro"] = (form_hi[:18], intro_rows[:4])
    cards["form"] = (f[1], f[2])

    lines: list[tuple[str, str, str]] = [
        ("chhatra", hook_q, "intro"),
        ("vaid", f"बहुत बढ़िया सवाल! आज हम {name} की संपूर्ण शास्त्रीय जानकारी समझेंगे।", "intro"),
        ("vaid", f"यह {form_hi} वर्ग का प्रसिद्ध आयुर्वेदिक योग है।", "intro"),
        ("vaid", f[0], "form"),
    ]

    # ALL Ingredients grouped cleanly (up to 10 herbs per card, spoken in groups of 4-5)
    if herbs:
        lines.append(("chhatri", "गुरुजी, इसमें कौन-कौन से मुख्य घटक पड़ते हैं?", "ing"))
        total_n = len(ings)
        if total_n >= 4:
            lines.append(("vaid", f"सुनिए, इसमें कुल {num_words(total_n)} घटक द्रव्य बताए गए हैं।", "ing"))
        for idx in range(0, len(herbs), 8):
            chunk = herbs[idx: idx + 8]
            part = (idx // 8) + 1
            ckey = "ing" if part == 1 else f"ing_{part}"
            ctitle = "मुख्य घटक" if part == 1 else f"मुख्य घटक ({part})"
            cards[ckey] = (ctitle, _rows_join(chunk, limit=4, width=36) or ["घटक ग्रंथ में देखें"])
            for j in range(0, len(chunk), 3):
                sub = chunk[j: j + 3]
                if len(sub) == 1:
                    lines.append(("vaid", f"इसमें {sub[0]} भी प्रमुख घटक है।", ckey))
                else:
                    lines.append(("vaid", f"इसमें {', '.join(sub[:-1])} और {sub[-1]} पड़ते हैं।", ckey))
            if idx + 8 < len(herbs):
                lines.append(("chhatra2", "वाह गुरुजी, और कौन से द्रव्य मिलाए जाते हैं?", ckey))
        t_code, t_rows = ghatak_trick(herbs, max_n=6)
        if t_code and len(herbs) >= 2:
            cards["trick"] = ("घटक याद ट्रिक", t_rows)
            sample_pairs = ", ".join(
                f"{_first_akshar(h)} से {h}" for h in herbs[:4] if _first_akshar(h)
            )
            lines.append(("chhatri", "गुरुजी, इतने सारे घटक कैसे याद रखें? कोई आसान ट्रिक बताइए!", "trick"))
            lines.append(("vaid", f"बहुत आसान ट्रिक है — {t_code} याद रखो! जैसे {sample_pairs}।", "trick"))
    else:
        cards["ing"] = ("मुख्य घटक", ["घटक ग्रंथ में देखें"])
        lines.append(("vaid", "इसके सभी घटक ग्रंथ में विस्तार से लिखे गए हैं।", "ing"))

    # ALL Classical Uses grouped cleanly (4 per card)
    lines.append(("chhatra2", rng.choice(ASK_USE), "uses"))
    ext = " में बाहरी रूप से" if rec["form"] in ("taila", "lepa", "netra") else " में"
    if uses:
        for idx in range(0, len(uses), 3):
            chunk = uses[idx: idx + 3]
            part = (idx // 4) + 1
            ckey = "uses" if part == 1 else f"uses_{part}"
            ctitle = "ग्रंथों में उपयोग" if part == 1 else f"ग्रंथों में उपयोग ({part})"
            cards[ckey] = (ctitle, [u[:38] for u in chunk])
            if len(chunk) == 1:
                lines.append(("vaid", f"ग्रंथों में इसे {chunk[0]} जैसी स्थिति{ext} बताया गया है।", ckey))
            else:
                lines.append(("vaid", f"ग्रंथों में इसे {', '.join(chunk[:-1])} और {chunk[-1]}{ext} उपयोगी बताया गया है।", ckey))
        if len(uses) > 4:
            lines.append(("chhatri", "अरे वाह! इसके उपयोग तो बहुत व्यापक हैं!", "uses"))
    else:
        cards["uses"] = ("ग्रंथों में उपयोग", ["सूची वैद्य परखते हैं"])
        lines.append(("vaid", "इसके प्रयोग की सूची लंबी है, और उसे वैद्य ही परखकर तय करते हैं।", "uses"))

    # Safety & Supervision
    lines.append(("chhatri", rng.choice(REACT2), "safe"))
    if rec.get("supervised"):
        safe_txt = "नहीं! ऐसे योग में शुद्धि और विशेष विधि लगती है। इसे घर पर कभी न बनाएँ, केवल वैद्य की देखरेख में लें।"
        safe_rows = ["घर पर कभी न बनाएँ", "विशेष शुद्धि ज़रूरी", "केवल वैद्य की देखरेख में"]
    elif rec.get("external_only") or rec["form"] in ("lepa", "netra"):
        safe_txt = "नहीं! यह बाहरी प्रयोग का योग है, और विधि सावधानी माँगती है। वैद्य की सलाह से ही लगाएँ।"
        safe_rows = ["केवल बाहरी प्रयोग", "खाने के लिए नहीं", "वैद्य की सलाह से ही"]
    else:
        safe_txt = "नहीं! मात्रा, अनुपान और अवधि व्यक्ति की प्रकृति पर निर्भर करती है। इसलिए वैद्य की सलाह से ही लें।"
        safe_rows = ["मात्रा व अनुपान महत्वपूर्ण", "अपने आप न शुरू करें", "वैद्य की सलाह ज़रूरी"]
    cards["safe"] = ("सावधानी", safe_rows)
    lines.append(("vaid", safe_txt, "safe"))
    lines.append(("vaid", f"यही है {name} का पूरा शास्त्रीय परिचय, इसे अच्छे से याद रखिए।", "intro"))

    return {
        "id": "yog_" + rec["id"].replace(":", "_"),
        "kind": "yog",
        "form": rec["form"],
        "title": name,
        "subtitle": form_hi[:34],
        "hook_text": hook_banner,
        "hook_tag": rng.choice(TAGS),
        "board_art": "form_" + rec["form"],
        "cards": cards,
        "lines": lines,
        "hook_id": pid,
        "caption": f"{name} ({form_hi}) — घटक याद ट्रिक ({ghatak_trick(herbs, 6)[0] or 'ग्रंथ अनुसार'}), सभी घटक, उपयोग और सावधानियाँ।",
        "hashtags": ["#आयुर्वेद", "#आयुर्वेदिकऔषधि", f[5], "#आयुर्वेदज्ञान"],
    }
