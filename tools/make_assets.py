"""Regenerate all procedural assets.  python tools/make_assets.py [--only board|bg|props|decor|fx]"""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import assets_board, assets_scenes as sc

A = Path(__file__).resolve().parent.parent / "assets"
p = argparse.ArgumentParser(); p.add_argument("--only", choices=["board", "bg", "props", "decor", "fx"])
o = p.parse_args().only
if o in (None, "board"): print("board", assets_board.build(A / "board"))
if o in (None, "bg"): print("bg", sc.build_backgrounds(A / "backgrounds"))
if o in (None, "props"): print("props", sc.build_props(A / "props"))
if o in (None, "decor"): print("decor", sc.build_decor(A / "decor"))
if o in (None, "fx"): print("fx", sc.build_effects(A / "effects"))
