"""Loader and validator for pre-loaded complete scripts (data/preloaded_scripts.json)."""
from __future__ import annotations

import json
from pathlib import Path

from textutil import ALLOWED_WHO, BOARD_ART_KEYS, KINDS

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "preloaded_scripts.json"

_CACHE: dict[str, dict] | None = None


def load() -> dict[str, dict]:
    global _CACHE
    if _CACHE is None:
        if not DATA_FILE.exists():
            _CACHE = {}
        else:
            _CACHE = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return _CACHE


def get(script_id: str) -> dict | None:
    s = load().get(script_id)
    if s is None:
        return None
    # Return a fresh copy so callers can mutate safely
    return json.loads(json.dumps(s, ensure_ascii=False))


def validate_one(sid: str, s: dict) -> list[str]:
    errs: list[str] = []
    for k in ("id", "kind", "title", "hook_text", "board_art", "cards", "lines", "caption"):
        if not s.get(k):
            errs.append(f"[{sid}] missing '{k}'")
    if errs:
        return errs
    if s["kind"] not in KINDS:
        errs.append(f"[{sid}] invalid kind '{s['kind']}'")
    if s["board_art"] not in BOARD_ART_KEYS:
        errs.append(f"[{sid}] invalid board_art '{s['board_art']}'")
    if not isinstance(s["cards"], dict) or not s["cards"]:
        errs.append(f"[{sid}] cards empty")
    for ck, val in s["cards"].items():
        if not isinstance(val, (list, tuple)) or len(val) != 2:
            errs.append(f"[{sid}] card {ck} malformed")
            continue
        _ctitle, rows = val
        if not rows or len(rows) > 4:
            errs.append(f"[{sid}] card {ck}: rows={len(rows)} (need 1..4)")
    for i, ln in enumerate(s["lines"], 1):
        if len(ln) != 3:
            errs.append(f"[{sid}] line {i}: expected 3 items")
            continue
        who, text, ck = ln
        if who not in ALLOWED_WHO:
            errs.append(f"[{sid}] line {i}: invalid speaker '{who}'")
        if ck and ck not in s["cards"]:
            errs.append(f"[{sid}] line {i}: unknown card '{ck}'")
        if not str(text).strip():
            errs.append(f"[{sid}] line {i}: empty text")
    return errs


if __name__ == "__main__":
    data = load()
    bad = 0
    counts: dict[str, int] = {}
    for sid, s in data.items():
        counts[s.get("kind", "?")] = counts.get(s.get("kind", "?"), 0) + 1
        errs = validate_one(sid, s)
        if errs:
            bad += 1
            print("\n".join(errs))
    print(f"preloaded scripts: {len(data)} {counts}, problems: {bad}")
    raise SystemExit(1 if bad else 0)
