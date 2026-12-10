"""Backgrounds, props, decor and effects (all procedural)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from artlib import *  # noqa: F401,F403
from artlib import Art, shade

W, H = 1080, 1920


# ============================================================ backgrounds
def _grad(top, bottom, h=H, w=W):
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3)))
    return im


def _calm_centre(img: Image.Image, strength=70) -> Image.Image:
    """Soft warm veil over the middle where board, teacher and captions live."""
    veil = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(veil)
    d.ellipse([-200, 380, W + 200, 1620], fill=(255, 236, 200, strength))
    veil = veil.filter(ImageFilter.GaussianBlur(120))
    return Image.alpha_composite(img.convert("RGBA"), veil).convert("RGB")


def _art_on(img: Image.Image) -> Art:
    a = Art(W, H, ss=1)
    a.img = img.convert("RGBA")
    a.d = ImageDraw.Draw(a.img)
    return a


def _tree(a, x, base, h, canopy=GREEN, trunk=(120, 80, 50)):
    a.rect([x - 18, base - h * 0.5, x + 18, base], trunk, r=6)
    for dx, dy, r in ((0, -h * 0.62, h * 0.3), (-h * 0.22, -h * 0.48, h * 0.22), (h * 0.22, -h * 0.5, h * 0.22), (0, -h * 0.42, h * 0.24)):
        a.ell([x + dx - r, base + dy - r, x + dx + r, base + dy + r], shade(canopy, 1.0 + dx / 600), ow=4)


def bg_garden():
    img = _grad((255, 214, 160), (200, 232, 210))
    a = _art_on(img)
    a.sun(820, 250, 90, 16)
    a.ell([-300, 560, 800, 1000], (150, 196, 120), ow=4)
    a.ell([300, 600, 1500, 1100], (120, 176, 100), ow=4)
    a.rect([0, 1000, W, H], (118, 170, 80), ow=0, outline=False)
    _tree(a, 90, 780, 520, (80, 140, 70))
    _tree(a, 1000, 820, 560, (70, 130, 70))
    for i, y in enumerate((1520, 1650, 1790)):
        a.rect([0, y, 190, y + 70], (120, 84, 50), r=10)
        a.rect([890, y, W, y + 70], (120, 84, 50), r=10)
        for x in range(20, 180, 40):
            a.sprig(x, y + 6, x + 6, y - 50, 3, 24, 11, GREEN)
        for x in range(910, 1070, 40):
            a.sprig(x, y + 6, x - 6, y - 50, 3, 24, 11, LGREEN)
    # tulsi vrindavan at right
    a.rect([930, 1180, 1050, 1300], CLAY, r=8)
    a.rect([915, 1160, 1065, 1190], shade(CLAY, 1.15), r=8)
    a.sprig(990, 1165, 985, 1030, 6, 40, 18)
    for x in range(0, W, 60):
        a.rect([x, 1030, x + 14, 1110], (180, 130, 80), r=4)
    a.rect([0, 1050, W, 1066], (180, 130, 80), r=4)
    return _calm_centre(a.img.convert("RGB"))


def bg_rasoi():
    img = _grad((236, 170, 110), (170, 100, 60))
    a = _art_on(img)
    for y in range(0, 1100, 90):
        for x in range(0, W, 90):
            a.rect([x + 2, y + 2, x + 88, y + 88], (226 - (x // 90 + y // 90) % 2 * 14, 150, 100), ow=1, outline=False, r=6)
    for y in (240, 470):
        a.rect([30, y, 330, y + 18], (110, 70, 40), r=6)
        a.rect([750, y, 1050, y + 18], (110, 70, 40), r=6)
        for i in range(4):
            a.jar(75 + i * 75, y, 60, 90 - (i % 2) * 14, [(214, 150, 90), (170, 190, 110), (230, 200, 120), (200, 110, 80)][i], BROWN, (250, 240, 210))
            a.jar(790 + i * 75, y, 60, 90 - (i % 2) * 14, [(200, 110, 80), (230, 200, 120), (170, 190, 110), (214, 150, 90)][i], BROWN, (250, 240, 210))
    a.rect([0, 100, W, 118], (90, 54, 30), r=2)
    for i, x in enumerate((140, 290, 540, 790, 940)):
        a.line([(x, 118), (x, 190 + (i % 2) * 40)], OUT, 4)
        a.ell([x - 40, 190 + (i % 2) * 40, x + 40, 250 + (i % 2) * 40], (190, 140, 60) if i % 2 else (180, 110, 70))
    a.rect([0, 1560, W, H], (140, 92, 58), ow=0, outline=False)
    a.rect([20, 1330, 250, 1560], (70, 60, 56), r=26)
    a.ell([60, 1290, 210, 1350], (150, 140, 130))
    a.flame(135, 1440, 90)
    a.matka(990, 1560, 150, 170, CLAY, cloth=False)
    return _calm_centre(a.img.convert("RGB"), 90)


def bg_aushadhalaya():
    img = _grad((120, 80, 52), (80, 52, 34))
    a = _art_on(img)
    for x in range(0, W, 54):
        a.line([(x, 0), (x, 1500)], (96, 64, 40), 2)
    cols = [(210, 160, 90), (150, 190, 110), (230, 200, 120), (200, 110, 80), (160, 200, 220), (230, 150, 150)]
    for y in (260, 470, 680):
        a.rect([0, y, 300, y + 16], (60, 36, 22), r=4)
        a.rect([780, y, W, y + 16], (60, 36, 22), r=4)
        for i in range(5):
            a.jar(36 + i * 58, y, 46, 70 + (i % 3) * 16, cols[(i + y) % 6], BROWN, (250, 240, 210), glass=False)
            a.jar(800 + i * 58, y, 46, 70 + ((i + 1) % 3) * 16, cols[(i + y + 2) % 6], BROWN, (250, 240, 210))
    for i, x in enumerate((120, 330, 540, 750, 960)):
        a.line([(x, 0), (x, 120 + (i % 2) * 50)], OUT, 4)
        for k in range(4):
            a.leaf(x, 120 + (i % 2) * 50, 70, 24, 70 + k * 15 - 20, (GREEN, LGREEN, DGREEN, (190, 170, 70))[k])
    a.rect([0, 1500, W, H], (70, 44, 28), ow=0, outline=False)
    a.rect([0, 1500, W, 1520], (200, 150, 80), outline=False)
    a.rect([20, 1260, 280, 1500], (90, 56, 34), r=8)
    a.rect([800, 1260, 1060, 1500], (90, 56, 34), r=8)
    for x in (60, 170):
        a.rect([x, 1290, x + 90, 1360], (170, 120, 70), r=6)
        a.rect([x + 800 - 20, 1290, x + 890 - 20, 1360], (170, 120, 70), r=6)
    return _calm_centre(a.img.convert("RGB"), 80)


def bg_ghat():
    img = _grad((84, 64, 130), (250, 160, 100))
    a = _art_on(img)
    a.ell([300, 600, 780, 1080], (255, 214, 130), ow=0, outline=False)
    a.glow(540, 800, 380, (255, 200, 120), 130)
    a.poly([(780, 700), (780, 420), (840, 360), (900, 420), (900, 700)], (62, 44, 84), ow=0, outline=False)
    a.poly([(820, 360), (840, 290), (860, 360)], (62, 44, 84), ow=0, outline=False)
    a.rect([0, 900, W, 1500], (70, 130, 170), ow=0, outline=False)
    for y in range(930, 1480, 38):
        a.line([(30, y), (230, y)], (130, 190, 220), 3)
        a.line([(820, y + 14), (1030, y + 14)], (130, 190, 220), 3)
    for i in range(7):
        y = 1500 + i * 60
        a.rect([0, y, W, y + 62], (200 - i * 12, 160 - i * 10, 120 - i * 8), ow=2, outline=True)
    for x, y in ((90, 1470), (210, 1480), (880, 1470), (990, 1485)):
        a.lamp(x, y, 56)
    for x in (100, 330):
        a.line([(x, 0), (x, 90)], OUT, 3)
    return _calm_centre(a.img.convert("RGB"), 60)


def bg_monsoon():
    img = _grad((120, 150, 170), (170, 200, 190))
    a = _art_on(img)
    a.cloud(220, 180, 360, (200, 212, 224))
    a.cloud(820, 290, 320, (190, 204, 218))
    for x in (0, 960):
        a.rect([x, 0, x + 120, 1560], (150, 100, 60), r=10)
        a.rect([x - 10 if x else 0, 1500, x + 130, 1560], (110, 70, 44), r=6)
    a.rect([0, 0, W, 90], (130, 84, 50), r=0, outline=False)
    a.rect([0, 1540, W, H], (118, 150, 130), ow=0, outline=False)
    a.ell([160, 1640, 920, 1840], (150, 190, 210), ow=3)
    rng = random.Random(4)
    for _ in range(190):
        x = rng.randint(130, 950)
        y = rng.randint(90, 1520)
        a.line([(x, y), (x - 10, y + 44)], (225, 238, 250, 200), 3)
    a.sprig(220, 1560, 170, 1330, 6, 60, 26, GREEN)
    a.sprig(870, 1560, 930, 1300, 6, 60, 26, LGREEN)
    return _calm_centre(a.img.convert("RGB"), 60)


def bg_dawn():
    img = _grad((255, 190, 120), (255, 236, 200))
    a = _art_on(img)
    a.sun(300, 330, 110, 16)
    a.glow(300, 330, 420, (255, 210, 120), 110)
    a.ell([-200, 700, 700, 1100], (210, 150, 100), ow=3)
    a.rect([700, 520, 1020, 960], (230, 190, 140), r=6)
    a.poly([(700, 520), (860, 330), (1020, 520)], (222, 170, 110))
    a.rect([840, 270, 880, 340], (200, 150, 90), r=4)
    a.rect([800, 700, 920, 960], (110, 70, 44), r=60)
    _tree(a, 130, 1000, 620, (110, 150, 80))
    a.rect([0, 960, W, H], (214, 176, 118), ow=0, outline=False)
    for x in range(60, W, 140):
        a.ell([x - 40, 1620, x + 40, 1650], (196, 150, 98), outline=False)
    a.line([(0, 960), (W, 960)], OUT, 4)
    return _calm_centre(a.img.convert("RGB"), 70)


BACKGROUNDS = {"garden": bg_garden, "rasoi": bg_rasoi, "aushadhalaya": bg_aushadhalaya, "ghat": bg_ghat,
               "monsoon": bg_monsoon, "dawn": bg_dawn}


# ============================================================ props
def _p(w, h):
    return Art(w, h, ss=3)


def pr_tulsi_pot():
    a = _p(200, 240); a.rect([50, 160, 150, 230], CLAY, r=8); a.rect([38, 144, 162, 170], shade(CLAY, 1.15), r=8)
    a.sprig(100, 150, 96, 30, 6, 40, 18); a.sprig(100, 150, 150, 60, 4, 34, 15, LGREEN); a.sprig(100, 150, 50, 66, 4, 34, 15, DGREEN); return a


def pr_neem_branch():
    a = _p(260, 200); a.sprig(20, 180, 240, 40, 8, 50, 20, GREEN, DBROWN); return a


def pr_amla_basket():
    a = _p(220, 190)
    for x, y in ((70, 70), (110, 60), (150, 74), (90, 96), (132, 98)):
        a.fruit(x, y, 24, (150, 200, 90), stem=False)
    a.poly([(20, 100), (200, 100), (178, 180), (42, 180)], (190, 140, 80)); a.rect([14, 90, 206, 108], (160, 110, 60), r=6)
    for x in range(50, 180, 24): a.line([(x, 108), (x - 4, 176)], (140, 96, 50), 2.5)
    return a


def pr_turmeric_roots():
    a = _p(240, 150); a.root(30, 50, 150, 12, (232, 150, 40), 24); a.root(50, 100, 150, 4, (240, 170, 50), 22); a.leaf(190, 100, 60, 26, -80, GREEN); return a


def pr_ginger_roots():
    a = _p(240, 150); a.root(20, 60, 120, 18, (214, 170, 110), 30); a.root(100, 100, 120, -12, (200, 156, 98), 28); a.leaf(200, 120, 70, 24, -100, GREEN); return a


def pr_honey_jar():
    a = _p(160, 200); a.jar(70, 190, 110, 140, (240, 170, 40), (150, 90, 40), (255, 240, 200)); a.line([(120, 40), (148, 150)], DBROWN, 7); a.ell([110, 26, 134, 52], (210, 150, 50)); return a


def pr_ghee_lota():
    a = _p(170, 190); a.matka(85, 180, 120, 120, BRASS, cloth=False); a.ell([42, 52, 128, 76], GHEE, ow=3); return a


def pr_copper_tumbler():
    a = _p(120, 190); a.poly([(24, 20), (96, 20), (86, 180), (34, 180)], COPPER); a.rect([20, 12, 100, 30], shade(COPPER, 1.2), r=6); a.rect([40, 40, 52, 160], shade(COPPER, 1.35), outline=False, r=4); return a


def pr_glass_jars_row():
    a = _p(330, 150)
    for i, c in enumerate(((220, 170, 80), (130, 180, 90), (210, 90, 70), (240, 210, 110))):
        a.jar(45 + i * 80, 140, 62, 100 + (i % 2) * 20, c, BROWN, (250, 240, 210))
    return a


def pr_clay_matka():
    a = _p(200, 210); a.matka(100, 200, 150, 160, CLAY, cloth=True); return a


def pr_kalash():
    a = _p(190, 240); a.matka(95, 200, 130, 130, BRASS, cloth=False)
    for i in range(5): a.leaf(95, 70, 56, 24, -150 + i * 30, GREEN)
    a.ell([68, 20, 122, 74], (240, 200, 90)); a.ell([84, 6, 106, 24], RED); return a


def pr_shankh():
    a = _p(200, 160)
    a.poly([(20, 110), (60, 40), (150, 40), (185, 100), (150, 140), (60, 142)], (250, 240, 222))
    for i in range(5): a.line([(60 + i * 20, 50), (50 + i * 22, 130)], (200, 180, 150), 3)
    a.ell([14, 92, 60, 140], (236, 214, 190)); return a


def pr_mala_beads():
    a = _p(180, 200)
    for i in range(20):
        ang = math.radians(i * 18)
        x, y = 90 + 62 * math.cos(ang), 90 + 70 * math.sin(ang)
        a.ell([x - 10, y - 10, x + 10, y + 10], (120, 70, 40) if i % 5 else (240, 190, 60), ow=2)
    a.ell([80, 150, 100, 190], RED, ow=2); return a


def pr_aloe_plant():
    a = _p(200, 240); a.rect([56, 180, 144, 232], CLAY, r=8)
    for ang, ln in ((-90, 130), (-60, 110), (-120, 110), (-35, 90), (-145, 90)): a.leaf(100, 185, ln, 34, ang, (110, 180, 110))
    return a


def pr_lotus_flower():
    a = _p(200, 190); a.ell([10, 130, 190, 180], (120, 190, 220), ow=3); a.lotus(100, 140, 70); return a


def pr_spice_dabba():
    a = _p(210, 210); a.ell([10, 20, 200, 200], (190, 120, 60)); a.ell([26, 36, 184, 184], (156, 96, 48))
    cols = [RED, GOLD, (110, 80, 40), (230, 120, 40), GREEN, (250, 240, 220), (60, 40, 30)]
    pts = [(105, 108)] + [(105 + 50 * math.cos(math.radians(i * 60)), 108 + 50 * math.sin(math.radians(i * 60))) for i in range(6)]
    for (x, y), c in zip(pts, cols): a.ell([x - 19, y - 19, x + 19, y + 19], c, ow=2)
    return a


def pr_mortar_stone():
    a = _p(210, 170); a.poly([(20, 70), (190, 70), (170, 150), (40, 150)], (150, 150, 160)); a.ell([20, 56, 190, 90], (176, 176, 186)); a.line([(120, 70), (176, 8)], DBROWN, 16); return a


def pr_brass_diya_stand():
    a = _p(130, 250); a.rect([55, 90, 75, 220], BRASS, r=6); a.rect([30, 220, 100, 240], BRASS, r=6); a.lamp(65, 100, 90); return a


def pr_bell_hanging():
    a = _p(130, 230); a.line([(65, 0), (65, 70)], OUT, 4); a.poly([(25, 170), (105, 170), (92, 100), (38, 100)], BRASS); a.rect([20, 165, 110, 182], shade(BRASS, 1.2), r=5); a.ell([54, 176, 76, 198], (160, 110, 40)); return a


def pr_hanging_herbs_bunch():
    a = _p(150, 230); a.line([(75, 0), (75, 70)], OUT, 4)
    for k in range(6): a.sprig(75, 70, 75 + (k - 2.5) * 22, 215, 4, 34, 13, (GREEN, LGREEN, DGREEN)[k % 3])
    a.rect([60, 64, 90, 82], RED, r=4); return a


def pr_rangoli_plate():
    a = _p(220, 220)
    cols = [RED, GOLD, ORANGE, (250, 240, 230), PINK, GREEN]
    for r, c in ((100, (250, 240, 220)), (86, RED), (70, GOLD), (54, ORANGE), (38, (250, 240, 230)), (22, PINK)): a.ell([110 - r, 110 - r, 110 + r, 110 + r], c, ow=2)
    for i in range(8):
        ang = math.radians(i * 45); a.leaf(110 + 30 * math.cos(ang), 110 + 30 * math.sin(ang), 52, 20, math.degrees(ang), cols[i % 6])
    return a


def pr_marigold_bowl():
    a = _p(200, 160); a.bowl(100, 110, 170, 60, BRASS, None)
    for i in range(7): a.ell([36 + i * 18, 50 + (i % 2) * 8, 76 + i * 18, 92 + (i % 2) * 8], (250, 160 - (i % 3) * 20, 20), ow=2.5)
    return a


def pr_banana_leaf():
    a = _p(260, 150); a.leaf(10, 90, 240, 120, -8, (110, 180, 90)); return a


def pr_wooden_stool():
    a = _p(180, 160); a.rect([20, 30, 160, 56], (180, 120, 70), r=8)
    for x in (34, 134): a.rect([x, 52, x + 14, 150], (150, 96, 56), r=3)
    a.line([(40, 110), (140, 110)], (120, 76, 44), 5); return a


def pr_floor_cushion():
    a = _p(200, 110); a.ell([10, 20, 190, 100], (210, 70, 70)); a.ell([30, 30, 170, 80], (230, 100, 90), outline=False)
    a.ell([90, 14, 110, 30], GOLD, ow=2); return a


def pr_wall_clock():
    a = _p(160, 160); a.ell([10, 10, 150, 150], (150, 96, 50)); a.ell([26, 26, 134, 134], (255, 248, 230))
    for i in range(12):
        ang = math.radians(i * 30); a.line([(80 + 48 * math.cos(ang), 80 + 48 * math.sin(ang)), (80 + 54 * math.cos(ang), 80 + 54 * math.sin(ang))], OUT, 3)
    a.line([(80, 80), (80, 44)], OUT, 5); a.line([(80, 80), (106, 90)], OUT, 4); a.ell([74, 74, 86, 86], RED, ow=2); return a


def pr_palm_leaf_manuscript():
    a = _p(250, 150); a.scroll(125, 75, 220, 100, (226, 200, 130)); a.line([(60, 20), (60, 130)], RED, 3); return a


def pr_sundial():
    a = _p(200, 170); a.ell([10, 80, 190, 160], (180, 176, 170)); a.ell([30, 90, 170, 144], (200, 196, 190), outline=False)
    a.poly([(100, 112), (100, 20), (136, 112)], (150, 146, 140)); return a


def pr_medicine_bottle_row():
    a = _p(320, 160)
    for i, c in enumerate(((120, 80, 40), (60, 120, 70), (150, 70, 60), (190, 150, 60))): a.bottle(40 + i * 78, 150, 52, 110 + (i % 2) * 20, c)
    return a


def pr_weighing_scale():
    a = _p(240, 200); a.line([(120, 30), (120, 180)], OUT, 8); a.line([(120, 30), (120, 180)], BRASS, 4); a.line([(30, 50), (210, 50)], OUT, 8); a.line([(30, 50), (210, 50)], BRASS, 4)
    for x in (30, 210):
        a.line([(x, 50), (x - 26, 120)], OUT, 3); a.line([(x, 50), (x + 26, 120)], OUT, 3); a.bowl(x, 118, 70, 22, BRASS, None)
    a.rect([90, 176, 150, 192], BRASS, r=4); return a


def pr_pestle_kharal():
    a = _p(200, 160); a.bowl(90, 90, 150, 60, (110, 110, 120), "powder", (110, 150, 70)); a.line([(120, 80), (176, 8)], DBROWN, 14); return a


def pr_charcoal_chulha():
    a = _p(220, 190); a.poly([(24, 70), (196, 70), (176, 176), (44, 176)], (90, 70, 60)); a.ell([24, 56, 196, 90], (110, 90, 80)); a.flame(110, 74, 70); a.ell([70, 110, 150, 150], (30, 24, 20)); return a


def pr_sunrise_sun():
    a = _p(200, 200); a.glow(100, 100, 98, (255, 210, 120), 140); a.sun(100, 100, 40, 14); return a


def pr_crescent_moon():
    a = _p(160, 180); a.glow(80, 90, 76, (240, 240, 255), 90); a.moon(80, 90, 56); return a


def pr_rain_cloud():
    a = _p(240, 190); a.cloud(120, 70, 190, (200, 210, 224))
    for x in (70, 110, 150, 190): a.line([(x, 120), (x - 10, 160)], (110, 170, 220), 5)
    return a


def pr_leaf_sprig_a():
    a = _p(120, 220); a.sprig(60, 215, 60, 20, 6, 46, 20, GREEN); return a


def pr_leaf_sprig_b():
    a = _p(180, 180); a.sprig(10, 170, 170, 20, 6, 50, 22, LGREEN, DBROWN); return a


def pr_leaf_sprig_c():
    a = _p(160, 200); a.sprig(30, 190, 130, 20, 5, 46, 18, DGREEN); a.sprig(30, 190, 20, 40, 3, 34, 14, GREEN); return a


PROPS = {n[3:] + ".png": f for n, f in list(globals().items()) if n.startswith("pr_")}


# ============================================================ decor
def dc_toran():
    a = Art(W, 170, ss=2); a.line([(0, 20), (W // 2, 60), (W, 20)], OUT, 8); a.line([(0, 20), (W // 2, 60), (W, 20)], (200, 150, 70), 4)
    for i in range(14):
        x = 40 + i * 74; y = 20 + 40 * (1 - abs(x - W / 2) / (W / 2)) ** 1.0 * 0.9 + 4
        a.leaf(x, y, 90, 36, 90, GREEN if i % 2 else LGREEN)
        if i % 2: a.ell([x - 10, y + 90, x + 10, y + 112], (250, 160, 20), ow=2)
    return a


def dc_rangoli_corner():
    a = Art(260, 260, ss=3)
    for r, c in ((120, (250, 240, 220)), (96, RED), (74, GOLD), (52, ORANGE), (30, (250, 240, 230))): a.ell([-r + 20, -r + 20, r + 20, r + 20], c, ow=2)
    a.d.rectangle([0, 0, 0, 0])
    for i in range(6): a.ell([30 + i * 34, 18 + (i % 2) * 8, 52 + i * 34, 40 + (i % 2) * 8], (RED, GOLD, PINK)[i % 3], ow=2)
    return a


def dc_lotus_border():
    a = Art(W, 120, ss=2)
    for i in range(9): a.lotus(60 + i * 120, 100, 50, PINK if i % 2 else (250, 190, 200))
    return a


def dc_diya_string():
    a = Art(W, 130, ss=2); a.line([(0, 14), (W // 2, 44), (W, 14)], OUT, 4)
    for i in range(11):
        x = 50 + i * 98; y = 14 + 30 * (1 - abs(x - W / 2) / (W / 2)) + 6
        a.glow(x, y + 50, 40, YELLOW, 100); a.lamp(x, y + 70, 50)
    return a


def dc_marigold_bunting():
    a = Art(W, 140, ss=2); a.line([(0, 10), (W, 10)], OUT, 4)
    for i in range(12):
        x = 45 + i * 88
        a.poly([(x - 36, 10), (x + 36, 10), (x, 120)], (250, 150 + (i % 3) * 30, 30))
        a.ell([x - 8, 48, x + 8, 64], (255, 240, 180), ow=1.5)
    return a


def dc_swastik():
    a = Art(160, 160, ss=3)
    for dx, dy, ex, ey in ((80, 20, 80, 140), (20, 80, 140, 80)):
        a.line([(dx, dy), (ex, ey)], OUT, 22); a.line([(dx, dy), (ex, ey)], RED, 14)
    for p in (((80, 20), (130, 20)), ((140, 80), (140, 130)), ((80, 140), (30, 140)), ((20, 80), (20, 30))):
        a.line(list(p), OUT, 22); a.line(list(p), RED, 14)
    for x, y in ((50, 50), (110, 50), (50, 110), (110, 110)): a.ell([x - 5, y - 5, x + 5, y + 5], GOLD, ow=1.5)
    return a


def dc_leaf_vine_corner():
    a = Art(300, 300, ss=3); a.line([(0, 20), (120, 40), (200, 120), (240, 300)], OUT, 8); a.line([(0, 20), (120, 40), (200, 120), (240, 300)], DGREEN, 4)
    for x, y, ang in ((60, 30, 40), (120, 40, -40), (160, 80, 50), (200, 120, -30), (215, 190, 40), (230, 250, -35), (110, 40, 80), (190, 150, 130)):
        a.leaf(x, y, 60, 28, ang, GREEN if (x // 10) % 2 else LGREEN)
    a.ell([100, 52, 118, 70], PINK, ow=2)
    return a


def dc_floral_divider():
    a = Art(700, 90, ss=3); a.line([(20, 45), (330, 45)], OUT, 4); a.line([(370, 45), (680, 45)], OUT, 4)
    a.lotus(350, 62, 40)
    for x in (80, 150, 230, 470, 550, 620): a.leaf(x, 45, 40, 16, -30 if x < 350 else 210, GREEN)
    return a


DECOR = {n[3:] + ".png": f for n, f in list(globals().items()) if n.startswith("dc_")}


# ============================================================ effects
def _layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def fx_petals(seed):
    rng = random.Random(seed)
    im = _layer(); d = ImageDraw.Draw(im)
    for _ in range(16):
        x, y = rng.randint(0, W), rng.randint(0, H)
        L, Wd = rng.randint(26, 46), rng.randint(14, 22)
        ang = rng.uniform(0, math.pi)
        col = rng.choice([(255, 170, 190), (255, 140, 60), (255, 200, 80), (255, 220, 230)])
        pts = []
        for i in range(13):
            t = i / 12; pts.append((t * L, -Wd / 2 * math.sin(math.pi * t)))
        for i in range(12, -1, -1):
            t = i / 12; pts.append((t * L, Wd / 2 * math.sin(math.pi * t)))
        P = [(x + px * math.cos(ang) - py * math.sin(ang), y + px * math.sin(ang) + py * math.cos(ang)) for px, py in pts]
        d.polygon(P, fill=(*col, 190), outline=(120, 60, 40, 150))
    return im


def fx_fireflies():
    rng = random.Random(9); im = _layer()
    for _ in range(36):
        x, y = rng.randint(0, W), rng.randint(200, H - 200)
        g = Image.new("RGBA", (60, 60), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        for r in range(26, 0, -2): gd.ellipse([30 - r, 30 - r, 30 + r, 30 + r], fill=(255, 240, 140, int(130 * (1 - r / 26) ** 1.6)))
        gd.ellipse([27, 27, 33, 33], fill=(255, 255, 220, 255))
        im.alpha_composite(g, (x - 30, y - 30))
    return im


def fx_steam():
    im = _layer(); d = ImageDraw.Draw(im)
    for k in range(6):
        x0 = 330 + k * 85; pts = []
        for i in range(40):
            t = i / 39; pts.append((x0 + math.sin(t * 6 + k) * 26, 1500 - t * 520))
        d.line(pts, fill=(255, 255, 255, 70), width=22, joint="curve")
    return im.filter(ImageFilter.GaussianBlur(14))


def fx_sparkle_dust():
    rng = random.Random(5); im = _layer(); d = ImageDraw.Draw(im)
    for _ in range(140):
        x, y, r = rng.randint(0, W), rng.randint(0, H), rng.choice([2, 2, 3, 4])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 226, 130, rng.randint(120, 220)))
    glow = im.filter(ImageFilter.GaussianBlur(5))
    return Image.alpha_composite(glow, im)


EFFECTS = {"petals_1.png": lambda: fx_petals(1), "petals_2.png": lambda: fx_petals(2), "petals_3.png": lambda: fx_petals(3),
           "fireflies.png": fx_fireflies, "steam_wisps.png": fx_steam, "golden_sparkle_dust.png": fx_sparkle_dust}


# ============================================================ build
def build_backgrounds(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in BACKGROUNDS.items():
        fn().save(out / f"{name}.png", optimize=True)
    return len(BACKGROUNDS)


def build_props(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in PROPS.items():
        fn().finish().save(out / name, optimize=True)
    return len(PROPS)


def build_decor(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in DECOR.items():
        fn().finish().save(out / name, optimize=True)
    return len(DECOR)


def build_effects(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in EFFECTS.items():
        fn().save(out / name, optimize=True)
    return len(EFFECTS)
