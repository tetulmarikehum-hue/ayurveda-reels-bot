"""Merge + clean the 11 raw formulation batches (data/raw/*.json) into data/yogas.json.

The raw files come from an OCR of the Ayurvedic Formulary of India and contain broken characters
(® for े, Ê for ं, stray English, "Q.S for" notes...). This script repairs what can be repaired and
drops what cannot, then writes one tidy record per formulation:

{
  "id": "1:1", "chapter": 1, "form": "asava_arishta", "form_hi": "आसव-अरिष्ट",
  "name": "अभयारिष्ट", "spoken": "अभयारिष्ट", "variant": "", "synonyms": [],
  "ingredients": [{"name": "हरीतकी", "kind": "herb"}],
  "uses": [{"hi": "अर्श", "en": "Haemorrhoids"}],
  "special": ["रसायन"], "external_only": false, "supervised": false
}
Run:  python tools/merge_data.py
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "yogas.json"

FORMS = {
    1: ("asava_arishta", "आसव-अरिष्ट"), 2: ("arka", "अर्क"), 3: ("avaleha", "अवलेह-पाक"),
    4: ("kvatha", "क्वाथ चूर्ण"), 5: ("guggulu", "गुग्गुलु"), 6: ("ghrita", "घृत"), 7: ("churna", "चूर्ण"),
    8: ("taila", "तैल"), 9: ("dravaka", "द्रावक"), 10: ("kshara", "क्षार-लवण"), 11: ("lepa", "लेप"),
    12: ("vati", "वटी-गुटिका"), 13: ("netra", "नेत्र कल्प"), 15: ("rasa", "रस औषधि"), 16: ("parpati", "पर्पटी"),
    17: ("pishti", "पिष्टी"), 18: ("bhasma", "भस्म"), 19: ("mandura", "मण्डूर"), 20: ("rasa", "रस औषधि"),
    21: ("lauha", "लौह कल्प"),
}
SUPERVISED_FORMS = {"rasa", "parpati", "pishti", "bhasma", "mandura", "lauha"}
RISKY_WORDS = ["वत्सनाभ", "विष", "धत्तूर", "धुस्तूर", "उन्मत्त", "अहिफ", "जयपाल", "भल्लातक", "पारद", "हिङ्गुल", "हरिताल",
               "ताल", "मनंशिला", "मनह्शिला", "शिला", "गन्धक", "सर्प", "कनक (धत्तूर)", "विजया", "भङ्ग", "सूत"]
BASE_WORDS = {"गुड", "मधु", "जल", "शर्करा", "खण्ड", "सिता", "धातकी", "गोदुग्ध", "गोघृत", "तिल तैल", "तक्र", "गोमूत्र",
              "काञ्जिक", "काङ्जिक", "सैन्धव लवण", "घृत", "तैल"}

GARBAGE = re.compile(r"[A-Za-z0-9¾®Êêzq]|wद|\.\s")


def fix_chars(s: str) -> str:
    s = s.replace("D®", "दे").replace("R®", "रे").replace("k®", "के").replace("®", "े")
    s = re.sub(r"Ê\s*", "ं", s)
    s = re.sub(r"\(P\)", "", s)
    s = re.sub(r"\bqस\b", "", s)
    return re.sub(r"\s+", " ", s).strip()


# ----------------------------------------------------------------------------- names
def clean_name(raw: str):
    s = fix_chars(raw)
    syn: list[str] = []
    m = re.search(r"\(स्य्नोन्य्म[स]?:\s*([^)]*)\)", s)
    if m:
        syn += [x.strip() for x in m.group(1).split(",") if x.strip()]
        s = s.replace(m.group(0), "")
    m = re.search(r"[-\s]*स्य्नोन्य्म[:\-\s]*(.*)$", s)
    if m:
        syn += [x.strip(" .") for x in m.group(1).split(",") if x.strip(" .")]
        s = s[: m.start()]
    s = s.replace("रसयन", "रसायन").replace("कुzअम्बु", "कुझम्बु")
    s = re.sub(r"(?<=[ऀ-ॿ])\d+", "", s).strip(" .-")
    variant = ""
    m = re.search(r"\(([AB])\)\s*$", s)
    if m:
        variant = m.group(1)
        s = s[: m.start()].strip()
    qualifier = ""
    m = re.search(r"\(([^()]*)\)\s*$", s)
    if m:
        qualifier = m.group(1).strip()
        s = s[: m.start()].strip()
    spoken = s
    display = f"{s} ({variant})" if variant else s
    return display, spoken, variant, qualifier, syn


# ----------------------------------------------------------------------------- ingredients
SHUDDHA = ("शुद्ध", "सुद्ध", "शोधित", "शुद्धि")
MANUAL_ING = {
    "सैन्धव लवण इन एqउअल प्रोपोर्तिओन ओf": "सैन्धव लवण",
}


def clean_ing(raw: str):
    if raw in MANUAL_ING:
        return {"name": MANUAL_ING[raw], "kind": "base"}
    s = fix_chars(raw)
    if "क्वाथ चूर्णस रेतैन" in s or "गन्धमार्जार" in s:
        return None
    # cut notes such as "Q. S fओर मर्दन", "(र्त.&लf.)", "(ह्त. wद."
    s = re.sub(r"\s*Q\.\s*S.*$", "", s)
    s = re.sub(r"\s*\((?:र्त|ह्त)[^)]*\)?\s*$", "", s)
    s = re.sub(r"\s*\(ह्त\..*$", "", s)
    s = re.sub(r"\s*\(?\s*ह्त\.\s*wद\.?\s*$", "", s)
    s = re.sub(r"\s+\d+(?:\.\d+)?\s*क्ग.*$", "", s)
    if GARBAGE.search(s):
        m = re.match(r"^(.*?)\s*\(([^()]*)\)\s*(.*)$", s)
        if m and not GARBAGE.search(m.group(2)):
            s = f"({m.group(2)}) {re.sub(r'^[-\s]+', '', m.group(3))}".strip()
            s = f"X {s}"          # head is garbage, keep parenthetical (handled below)
        else:
            words = s.split()
            keep = []
            for w in words:
                if GARBAGE.search(w):
                    break
                keep.append(w)
            s = " ".join(keep).strip(" -,")
            if not s or s in ("इन",):
                return None
    if not s:
        return None
    m = re.match(r"^(.*?)\s*\(([^()]*)\)\s*(.*)$", s)
    if m:
        head, paren, tail = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        base = paren
    else:
        parts = re.split(r"\s*-\s*", s, maxsplit=1)
        head, base, tail = "", parts[0].strip(), (parts[1].strip() if len(parts) > 1 else "")
    modifier = tail.strip(" -,")
    modifier = re.sub(r"^-\s*", "", modifier)
    if base in ("X", "") or GARBAGE.search(base):
        return None
    if modifier in SHUDDHA:
        name = f"शुद्ध {base}"
    elif modifier == "भस्म" or modifier.endswith("भस्म"):
        name = base if base.endswith("भस्म") else f"{base} भस्म"
    elif modifier:
        if base == "पारद" and modifier not in SHUDDHA:
            name = modifier
        elif len(modifier.split()) <= 2:
            name = f"{base} {modifier}"
        else:
            name = base
    else:
        name = base
    name = re.sub(r"\s+", " ", name).strip(" -,")
    if base.endswith("भस्म") and not modifier:
        name = base
    if not name or GARBAGE.search(name):
        return None
    kind = "herb"
    if any(name == b or name.endswith(b) for b in BASE_WORDS):
        kind = "base"
    if any(w in name for w in ("भस्म", "शुद्ध पारद", "पारद", "गन्धक", "अभ्रक", "हिङ्गुल", "हरिताल", "शिलाजतु", "तङ्कण")):
        kind = "mineral"
    return {"name": name, "kind": kind}


# ----------------------------------------------------------------------------- uses
SPECIAL_RULES = [
    (r"रसायन", "रसायन"), (r"वाजीकर", "वाजीकर"), (r"वृष्य", "वृष्य"), (r"[Mm]edhya|मेध्य", "मेध्य"),
    (r"Balya|Improves Bala|Enhances Bala", "बल्य"),
]
USE_MANUAL = {
    "All types of ज्वर (Fever)": ("सर्व ज्वर", "All types of Fever"),
    "All किन्द्स of श्लीपद (Filariasis)": ("सर्व श्लीपद", "Filariasis"),
    "All वरिएतिएस of शोथ (Inflammation)": ("सर्व शोथ", "Inflammation"),
    "All पित्तरोग (All diseases due to Pitta doṣa)": ("सर्व पित्तरोग", "All diseases due to Pitta doṣa"),
    "प्रमेह and मूत्रमार्ग रोग (Polyurias and diseases of Urinary tract )": ("प्रमेह एवं मूत्रमार्ग रोग", "Polyuria and diseases of urinary tract"),
    "यकृद roga": ("यकृद्रोग", "Disease of liver"),
    "Improves वाक (Speech)": ("वाणी सुधार", "Improves speech"),
    "Improves भुज बल (Improves Physical Strength)": ("भुज बल वृद्धि", "Improves physical strength"),
    "Improves नेत्र दृष्टि (Eyesite)": ("नेत्र दृष्टि सुधार", "Improves eyesight"),
    "used in पुंसवनक्रिया": ("पुंसवन क्रिया", "Pumsavana"),
    "Good for children": ("बालकों के लिए हितकर", "Good for children"),
    "To prevent post delivery problems of impaired lactation": ("सूतिका में स्तन्यक्षय से बचाव", "Impaired lactation after delivery"),
    "body pains": ("देहशूल", "Body pains"),
    "arthritis": ("सन्धिवात", "Arthritis"),
    "fever": ("ज्वर", "Fever"),
    "oedema and कास": None,   # split below
    "शुक्रक्षय (Oligospermia) 17. पिष्टी": ("शुक्रक्षय", "Oligospermia"),
    "हृदयाग्र वृध्हि (Ventricular Hypertrophy)": ("हृदयाग्र वृद्धि", "Ventricular Hypertrophy"),
}
SKIP_USES = {"सर्व रोग", "जठर", "ऊसेद"}


def clean_uses(raw_uses: list[str]):
    uses, special, external = [], [], False
    seen = set()

    def add(hi, en):
        key = hi.strip()
        if key and key not in seen:
            seen.add(key)
            uses.append({"hi": key, "en": en.strip()})

    for u in raw_uses:
        u0 = u.strip()
        if "एxतेर्नल" in u0 or u0.lower().startswith("for external"):
            external = True
            continue
        if u0 == "oedema and कास":
            add("शोथ", "Oedema")
            add("कास", "Cough")
            continue
        if u0 in USE_MANUAL and USE_MANUAL[u0]:
            add(*USE_MANUAL[u0])
            continue
        if re.search(r"[A-Za-z]", re.sub(r"\([^)]*\)", "", u0)):
            flagged = False
            for pat, label in SPECIAL_RULES:
                if re.search(pat, u0):
                    if label not in special:
                        special.append(label)
                    flagged = True
            if flagged:
                continue
            continue
        if u0 in ("वाजीकर", "रसायन"):
            if u0 not in special:
                special.append(u0)
            continue
        m = re.match(r"^(.*?)\s*\((.*)\)\s*$", u0)
        hi, en = (m.group(1), m.group(2)) if m else (u0, "")
        hi = re.sub(r"\s+", " ", hi).strip()
        if hi in SKIP_USES:
            continue
        add(hi, re.sub(r"\s+", " ", en).strip(" ()"))
    return uses, special, external


# ----------------------------------------------------------------------------- main
def main() -> None:
    rows = []
    for f in sorted(glob.glob(str(RAW / "*.json")), key=lambda p: int(re.search(r"batch(\d+)", p).group(1))):
        rows += json.loads(Path(f).read_text(encoding="utf-8"))["formulations"]
    out, dropped = [], 0
    for r in rows:
        chapter = int(r["id"].split(":")[0])
        form, form_hi = FORMS.get(chapter, ("other", "योग"))
        display, spoken, variant, qualifier, syn = clean_name(r["name"])
        ings, seen = [], set()
        for g in r["ghatak_dravya"]:
            c = clean_ing(g)
            if c and c["name"] not in seen:
                seen.add(c["name"])
                ings.append(c)
            elif not c:
                dropped += 1
        uses, special, external = clean_uses(r["therapeutic_uses"])
        if chapter in (11, 13):
            external = True
        blob = " ".join(i["name"] for i in ings)
        supervised = form in SUPERVISED_FORMS or any(w in blob for w in RISKY_WORDS if len(w) > 3)
        out.append({
            "id": r["id"], "chapter": chapter, "form": form, "form_hi": form_hi,
            "name": display, "spoken": spoken, "variant": variant, "qualifier": qualifier, "synonyms": syn,
            "ingredients": ings, "uses": uses, "special": special,
            "external_only": external, "supervised": supervised,
        })
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    bad = [o for o in out if not o["ingredients"] or not o["uses"]]
    print(f"{len(out)} formulations written to {OUT.relative_to(ROOT)}; {dropped} unreadable ingredient lines dropped")
    for o in bad:
        print("  needs a look:", o["id"], o["name"], len(o["ingredients"]), len(o["uses"]))
    left = [(o["id"], i["name"]) for o in out for i in o["ingredients"] if GARBAGE.search(i["name"])]
    print("garbage left in ingredients:", left[:10])


if __name__ == "__main__":
    sys.exit(main())
