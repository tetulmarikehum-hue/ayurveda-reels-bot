"""Pharmacology drug-class + example-memory story script builder.

Reads curated drug classes and 1-to-1 Hindi example mnemonics from
data/pharmacology_classes.json (derived from data/raw/merged_pharmacology.json).
Generates engaging classroom reels that teach:
  1. Class suffix trick (e.g. -pril = ACE Inhibitor)
  2. Sticky Hindi mnemonic story for memorizing EVERY drug example
  3. 1-to-1 word -> drug decode on blackboard cards
  4. Interactive comment quiz based on the story
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

from textutil import BOARD_ART_KEYS

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "pharmacology_classes.json"

OPEN_PROMPTS = [
    "गुरुजी, {cls} का नाम तो याद हो गया, पर इसकी दवाइयाँ कैसे याद रखें?",
    "गुरुजी, {cls} के सारे उदाहरण बार-बार भूल जाते हैं! कोई कहानी ट्रिक बताइए।",
    "गुरुजी, परीक्षा के लिए {cls} और उसके उदाहरण एक साथ कैसे याद करें?",
]

REACT_LINES = [
    "हाहा वाह गुरुजी! यह कहानी तो दिमाग में चिपक गई, अब एक-एक शब्द खोलकर बताइए!",
    "अरे वाह, कितना मज़ेदार है! किस शब्द से कौन सी दवा है, बोर्ड पर दिखाइए।",
    "मज़ा आ गया गुरुजी! जल्दी से इस कहानी के सारे उदाहरण बताइए।",
]


def load() -> list[dict]:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def _clip(text: str, limit: int) -> str:
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    return t if len(t) <= limit else t[: max(1, limit - 1)].rstrip() + "…"


def _short_key_point(suffix: str, cls_en: str) -> str:
    return _clip(f"{suffix} = {cls_en}", 34)


def _split_map_cards(example_map: list[str]) -> tuple[list[str], list[str]]:
    first = [_clip(r, 34) for r in example_map[:4]]
    second = [_clip(r, 34) for r in example_map[4:8]]
    return first, second


def _wrap_story(story: str, max_len: int = 32, max_rows: int = 3) -> list[str]:
    words = story.split()
    rows, cur = [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= max_len:
            cur = cand
        else:
            if cur:
                rows.append(cur)
            cur = w
            if len(rows) >= max_rows - 1:
                break
    if cur and len(rows) < max_rows:
        leftover = words[sum(len(r.split()) for r in rows) :]
        rows.append(_clip(" ".join(leftover), max_len))
    return rows or [_clip(story, max_len)]


def _make_cards(item: dict) -> dict:
    story = item.get("example_mnemonic") or ""
    ex_map = item.get("example_map") or [f"• {d}" for d in item["drugs"]]
    m1, m2 = _split_map_cards(ex_map)

    cards = {
        "intro": (
            "फार्मा ट्रिक",
            [
                _clip(item["class_name"], 32),
                _clip(f"सिस्टम: {item.get('chapter', '')}", 32),
                _clip(f"पहचान: {item['suffix']}", 32),
            ],
        ),
        "story": (
            "याद करने की कहानी",
            [
                _short_key_point(item["suffix"], item["class_name"]),
                *_wrap_story(story, max_len=32, max_rows=3),
            ],
        ),
        "ex1": ("कहानी डिकोड (1)", m1),
    }
    if m2:
        cards["ex2"] = ("कहानी डिकोड (2)", m2)
    else:
        q_word = item.get("quiz_word") or item["quiz_drug"]
        cards["quiz"] = (
            "कमेंट क्विज़",
            [
                _clip(f"शब्द: '{q_word}'", 32),
                "इससे कौन सी दवा बनी?",
                "कमेंट में जवाब लिखें!",
            ],
        )
    return cards


def _build_script(item: dict, seed: int, full: bool = True) -> dict:
    rng = random.Random(seed)
    cls_hi = item["class_hi"]
    cls_en = item["class_name"]
    story = item.get("example_mnemonic") or ""
    ex_map = item.get("example_map") or item["drugs"]
    q_word = item.get("quiz_word") or item["quiz_drug"]
    cards = _make_cards(item)
    board_art = "kalpana" if "kalpana" in BOARD_ART_KEYS else "herbs_general"

    open_q = rng.choice(OPEN_PROMPTS).format(cls=cls_hi)
    react = rng.choice(REACT_LINES)

    decode_1 = ", ".join(r.replace("→", "से") for r in ex_map[:4])
    decode_2 = ", ".join(r.replace("→", "से") for r in ex_map[4:8])

    lines = [
        ("chhatra", open_q, "intro"),
        (
            "vaid",
            f"यह {item.get('target_system', item['chapter'])} पर काम करती है। पहचान सुनो — {item['trick_hi']} और उदाहरण याद करने की मज़ेदार लाइन है: {story}",
            "story",
        ),
        ("chhatri", react, "ex1"),
        ("vaid", f"देखो — {decode_1}।", "ex1"),
    ]

    if full and decode_2:
        lines.append(("chhatra2", "गुरुजी, कहानी के बाकी शब्दों से कौन सी दवाइयाँ हैं?", "ex2"))
        lines.append(("vaid", f"बाकी सुनो — {decode_2}।", "ex2"))

    if full:
        lines.append(("chhatri", f"वाह! बस एक लाइन याद रखो और {cls_hi} के सारे नाम पक्के!", "story"))
        quiz_card = "quiz" if "quiz" in cards else "intro"
        lines.append(
            (
                "vaid",
                f"बिल्कुल! अब कमेंट में बताइए — कहानी में {q_word} शब्द से कौन सी दवा थी? वीडियो सेव कर लें!",
                quiz_card,
            )
        )
    else:
        lines.append(
            (
                "vaid",
                f"कमेंट में बताइए — कहानी में {q_word} से कौन सी दवा थी? वीडियो सेव कर लें!",
                "intro",
            )
        )

    map_caption = "\n".join(f"• {r}" for r in ex_map)
    caption = (
        f"💊 {cls_en} ({cls_hi}) — पहचान + उदाहरण याद करने की ट्रिक!\n"
        f"🎯 सिस्टम/रोग: {item.get('target_system', item['chapter'])}\n"
        f"🔑 क्लास ट्रिक: {item['suffix']}\n"
        f"🧠 कहानी: {story}\n\n"
        f"{map_caption}\n\n"
        f"❓ क्विज़: कमेंट में बताएं — '{q_word}' से कौन सी दवा थी?"
    )

    return {
        "id": item["id"],
        "kind": "pharma",
        "title": _clip(cls_en, 26),
        "subtitle": _clip(f"ट्रिक: {item['suffix']} + कहानी", 34),
        "hook_text": _clip(item["hook_text"], 52),
        "hook_tag": _clip(item["hook_tag"], 24),
        "board_art": board_art,
        "cards": cards,
        "lines": lines,
        "caption": caption,
        "hashtags": ["#Pharmacology", "#PharmaTricks", "#MedicalMnemonics", "#BAMS", "#AIAPGET", "#StudyReels"],
    }


def build(item: dict, seed: int = 0, recent_hooks: set | None = None) -> dict:
    return _build_script(item, seed, full=False)


def build_full(item: dict, seed: int = 0, recent_hooks: set | None = None) -> dict:
    return _build_script(item, seed, full=True)


def validate(s: dict) -> list[str]:
    errs = []
    sid = s.get("id", "?")
    for key in ("id", "kind", "title", "hook_text", "board_art", "cards", "lines", "caption"):
        if not s.get(key):
            errs.append(f"[{sid}] missing '{key}'")
    if errs:
        return errs
    if s["kind"] != "pharma":
        errs.append(f"[{sid}] kind must be 'pharma'")
    if s["board_art"] not in BOARD_ART_KEYS:
        errs.append(f"[{sid}] invalid board_art '{s['board_art']}'")
    if not 1 <= len(s["cards"]) <= 5:
        errs.append(f"[{sid}] cards count must be 1..5")
    for k, (ctitle, rows) in s["cards"].items():
        if not 1 <= len(rows) <= 4:
            errs.append(f"[{sid}] card {k}: rows must be 1..4")
        for r in rows:
            if len(r) > 40:
                errs.append(f"[{sid}] card {k}: row too long ({len(r)}): {r}")
    if len(s["lines"]) < 5:
        errs.append(f"[{sid}] need at least 5 dialogue lines")
    for i, (who, text, card) in enumerate(s["lines"], 1):
        if who not in {"vaid", "chhatra", "chhatra2", "chhatri"}:
            errs.append(f"[{sid}] line {i}: invalid speaker '{who}'")
        if card and card not in s["cards"]:
            errs.append(f"[{sid}] line {i}: unknown card '{card}'")
        if not text.strip():
            errs.append(f"[{sid}] line {i}: empty text")
    return errs


if __name__ == "__main__":
    items = load()
    bad = 0
    for idx, it in enumerate(items):
        errs = validate(build_full(it, seed=idx))
        if errs:
            bad += 1
            print("\n".join(errs))
    print(f"pharma scripts: {len(items)}, problems: {bad}")
