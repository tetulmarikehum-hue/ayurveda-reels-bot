"""Board pictures (one per key in textutil.BOARD_ART_KEYS), 1040x680 RGBA, no text."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from artlib import *  # noqa: F401,F403
from artlib import Art, panel, shade

W, H = 520, 340
CX, CY = 260, 190

PAL = {
    "concept": ((255, 244, 214), (246, 214, 160)),
    "herb": ((236, 246, 210), (190, 222, 150)),
    "form": ((250, 236, 200), (232, 196, 140)),
    "night": ((60, 70, 120), (30, 36, 80)),
    "mystic": ((92, 62, 120), (44, 30, 70)),
    "sky": ((255, 226, 170), (250, 170, 120)),
    "water": ((214, 238, 250), (150, 200, 230)),
    "warn": ((255, 232, 190), (244, 170, 110)),
    "kitchen": ((255, 236, 200), (236, 190, 130)),
}


def new(pal="concept", seed=1):
    c1, c2 = PAL[pal]
    a = Art(W, H, ss=3)
    p = panel(W, H, c1, c2, seed=seed, rings=pal not in ("night",))
    a.img = p.resize((W * 3, H * 3), Image.LANCZOS)
    a.d = ImageDraw.Draw(a.img)
    return a


def ground(a, y=270, col=(190, 140, 90)):
    a.ell([CX - 190, y, CX + 190, y + 40], shade(col, 0.8), outline=False)


def sparkle(a, x, y, r=8, col=(255, 240, 160)):
    a.poly([(x, y - r), (x + r * 0.3, y - r * 0.3), (x + r, y), (x + r * 0.3, y + r * 0.3), (x, y + r), (x - r * 0.3, y + r * 0.3), (x - r, y), (x - r * 0.3, y - r * 0.3)], col, ow=1.5)


# ---------------------------------------------------------------- concepts
def tridosha(a):
    for x, kind in ((110, "v"), (260, "p"), (410, "k")):
        a.ell([x - 70, CY - 70, x + 70, CY + 70], (255, 250, 235), ow=4)
        if kind == "v":
            a.swirl(x, CY, 46, (110, 180, 220))
        elif kind == "p":
            a.glow(x, CY, 60, ORANGE, 120)
            a.flame(x, CY + 40, 90)
        else:
            a.drop(x, CY + 6, 34, BLUE)
            a.lotus(x, CY + 52, 28, PINK)
    for x in (185, 335):
        a.ell([x - 5, CY - 5, x + 5, CY + 5], GOLD, ow=2)


def vata(a):
    a.cloud(180, 90, 150)
    a.swirl(260, 190, 90, (110, 180, 220), 2.6, 9)
    for i, (x, y, ang) in enumerate(((90, 220, 20), (420, 120, -30), (400, 250, 200), (120, 140, -50))):
        a.leaf(x, y, 40, 17, ang, (LGREEN, GREEN, GOLD, ORANGE)[i])


def pitta(a):
    a.glow(CX, CY, 150, ORANGE, 160)
    a.flame(CX, 260, 190, RED, ORANGE)
    a.flame(CX, 260, 120, ORANGE, YELLOW)
    for x, y in ((130, 110), (400, 100), (110, 220), (420, 230)):
        sparkle(a, x, y, 12, YELLOW)


def kapha(a):
    a.ell([60, 230, 460, 310], (120, 190, 220), ow=3)
    a.ell([110, 245, 410, 290], (150, 210, 235), outline=False)
    a.lotus(CX, 240, 80, PINK)
    for x, y in ((120, 120), (400, 130), (80, 190)):
        a.drop(x, y, 14, BLUE)


def agni(a):
    a.glow(CX, 160, 140, ORANGE, 150)
    a.lamp(CX, 270, 190)
    for x, y in ((120, 110), (410, 120), (380, 60)):
        sparkle(a, x, y, 10, YELLOW)


def ojas(a):
    a.glow(CX, CY, 150, GOLD, 170)
    a.drop(CX, CY + 10, 70, GOLD)
    for x, y, r in ((120, 100, 12), (410, 90, 10), (90, 230, 9), (430, 230, 13), (330, 50, 8), (190, 50, 8)):
        sparkle(a, x, y, r)


def prakriti(a):
    cols = [(110, 180, 220), ORANGE, (100, 180, 120)]
    for i, c in enumerate(cols):
        a.d.pieslice([(CX - 120) * 3, (CY - 120) * 3, (CX + 120) * 3, (CY + 120) * 3], -90 + i * 120, 30 + i * 120, fill=(*c, 255), outline=(50, 30, 18, 255), width=12)
    a.ell([CX - 36, CY - 36, CX + 36, CY + 36], (255, 246, 220), ow=4)
    a.swirl(CX + 0, CY - 150 + 108, 0.1, (0, 0, 0), 0.1, 1)
    a.flame(CX + 60, CY + 95, 40)
    a.drop(CX - 66, CY + 60, 15, (240, 250, 255))
    a.swirl(CX, CY - 78, 22, (240, 250, 255), 1.8, 5)


def shadrasa(a):
    cols = [(255, 250, 235), (240, 220, 120), (230, 90, 70), (250, 160, 60), (120, 170, 80), (160, 120, 80)]
    for i, c in enumerate(cols):
        x = 110 + (i % 3) * 150
        y = 140 + (i // 3) * 115
        a.bowl(x, y, 90, 46, CLAY, "paste", c)


def dhatu(a):
    cols = [(200, 60, 60), (230, 120, 90), (240, 190, 120), (250, 240, 200), (170, 150, 120), (140, 110, 90), (230, 215, 190)]
    for i, c in enumerate(cols):
        y = 50 + i * 38
        a.rect([CX - 150 + i * 5, y, CX + 150 - i * 5, y + 32], c, ow=3, r=10)


def dinacharya(a):
    a.d.pieslice([(CX - 150) * 3, (CY - 40) * 3, (CX + 150) * 3, (CY + 260) * 3], 180, 360, fill=(255, 190, 90, 255), outline=(50, 30, 18, 255), width=12)
    a.sun(CX, CY - 10, 40)
    a.moon(70, 80, 26)
    a.lamp(450, 130, 60)
    a.rect([40, 240, 480, 280], (150, 100, 50), r=10)


def ritucharya(a):
    import math as m
    items = [lambda x, y: a.sun(x, y, 18, 8), lambda x, y: a.cloud(x, y, 56), lambda x, y: a.leaf(x - 20, y + 14, 44, 20, -40, ORANGE),
             lambda x, y: a.lotus(x, y + 16, 28), lambda x, y: a.drop(x, y, 14, BLUE), lambda x, y: a.moon(x, y, 20)]
    for i, f in enumerate(items):
        ang = -90 + i * 60
        x, y = CX + 165 * m.cos(m.radians(ang)), CY - 8 + 96 * m.sin(m.radians(ang))
        a.ell([x - 46, y - 40, x + 46, y + 40], (255, 250, 235), ow=3)
        f(x, y)
    a.glow(CX, CY, 50, GOLD, 120)
    a.ell([CX - 30, CY - 30, CX + 30, CY + 30], GOLD, ow=3)


def ahara(a):
    a.plate(CX, CY + 20, 380, 220)
    for i, (x, y, c) in enumerate(((190, 150, GOLD), (330, 150, (230, 90, 70)), (150, 220, (120, 170, 80)), (370, 220, (250, 240, 220)))):
        a.bowl(x, y, 80, 40, BRASS, "paste", c)
    a.ell([CX - 50, CY + 5, CX + 50, CY + 65], (232, 190, 120), ow=3)
    a.ell([CX - 30, CY + 18, CX + 30, CY + 48], (244, 210, 150), outline=False)


def nidra(a):
    a.moon(110, 90, 44)
    for x, y in ((220, 60), (320, 90), (410, 50), (180, 130)):
        sparkle(a, x, y, 9)
    a.rect([90, 220, 430, 270], (170, 110, 70), r=10)
    a.rect([100, 190, 430, 230], (230, 230, 245), r=14)
    a.rect([110, 168, 190, 212], (255, 255, 255), r=16)
    a.rect([90, 262, 110, 300], DBROWN, r=3)
    a.rect([410, 262, 430, 300], DBROWN, r=3)


def _figure(a, pose="stand", col=(236, 140, 50)):
    if pose == "sit":
        a.glow(CX, 150, 120, GOLD, 130)
        a.ell([CX - 80, 220, CX + 80, 270], col, ow=3)       # crossed legs
        a.poly([(CX - 42, 230), (CX - 30, 120), (CX + 30, 120), (CX + 42, 230)], col, ow=3)
        a.ell([CX - 26, 66, CX + 26, 120], (232, 184, 140), ow=3)
        a.line([(CX - 40, 140), (CX - 80, 210)], OUT, 18)
        a.line([(CX - 40, 140), (CX - 80, 210)], (232, 184, 140), 11)
        a.line([(CX + 40, 140), (CX + 80, 210)], OUT, 18)
        a.line([(CX + 40, 140), (CX + 80, 210)], (232, 184, 140), 11)
    else:
        a.ell([CX - 24, 40, CX + 24, 88], (232, 184, 140), ow=3)
        a.line([(CX, 90), (CX, 190)], OUT, 36)
        a.line([(CX, 90), (CX, 190)], col, 28)
        for sx in (-1, 1):
            a.line([(CX, 105), (CX + sx * 90, 50)], OUT, 18)
            a.line([(CX, 105), (CX + sx * 90, 50)], (232, 184, 140), 11)
            a.line([(CX + sx * 10, 190), (CX + sx * 60, 280)], OUT, 22)
            a.line([(CX + sx * 10, 190), (CX + sx * 60, 280)], shade(col, 0.8), 15)


def vyayama(a):
    a.rect([80, 280, 440, 300], (200, 80, 80), r=8)
    _figure(a, "stand")
    for x, y in ((100, 100), (420, 120)):
        sparkle(a, x, y, 11)


def yoga(a):
    a.rect([100, 262, 420, 285], (200, 80, 80), r=8)
    _figure(a, "sit")
    sparkle(a, 120, 90, 12)
    sparkle(a, 400, 100, 10)


def pranayama(a):
    _figure(a, "sit", (110, 170, 150))
    a.swirl(CX - 120, 100, 34, (150, 210, 235), 1.6, 5)
    a.swirl(CX + 120, 100, 34, (150, 210, 235), 1.6, 5)


def panchakarma(a):
    a.jar(80, 250, 56, 90, (200, 150, 90))
    a.matka(180, 260, 80, 90, CLAY, cloth=False)
    a.bottle(280, 260, 50, 110, (120, 80, 40))
    a.bowl(370, 215, 80, 40, COPPER, "liquid", GHEE)
    a.lamp(450, 250, 70)


def abhyanga(a):
    a.glow(CX, 200, 120, GOLD, 90)
    a.bowl(CX, 200, 190, 80, BRASS, "liquid", GHEE)
    a.drop(CX, 120, 22, GHEE)
    a.lamp(100, 270, 70)
    a.sprig(430, 280, 400, 130, 5, 36, 16)


def ushapana(a):
    a.sun(110, 90, 30)
    a.matka(CX - 20, 270, 100, 120, BRASS, cloth=False)
    a.rect([CX + 80, 190, CX + 150, 270], (210, 235, 250), r=10)
    a.rect([CX + 86, 218, CX + 144, 266], (150, 200, 235), outline=False, r=6)
    a.swirl(CX + 115, 160, 16, (255, 255, 255), 1.5, 4)


def sutra(a):
    a.scroll(CX, CY, 330, 190)
    a.lamp(90, 290, 60)
    a.sprig(440, 300, 420, 190, 4, 32, 14)


def warning(a):
    a.poly([(CX, 36), (CX + 150, 290), (CX - 150, 290)], YELLOW, ow=7)
    a.poly([(CX, 70), (CX + 118, 272), (CX - 118, 272)], (255, 226, 100), outline=False)
    a.rect([CX - 12, 130, CX + 12, 220], DBROWN, r=8)
    a.ell([CX - 13, 236, CX + 13, 262], DBROWN, ow=2)


def herbs_general(a):
    a.sprig(150, 290, 130, 90, 6, 44, 20)
    a.sprig(260, 290, 280, 70, 6, 44, 20, color=LGREEN)
    a.sprig(380, 290, 410, 110, 5, 40, 18, color=DGREEN, stem=DBROWN)
    a.bowl(260, 280, 150, 40, CLAY, "powder", GREEN)


def sunrise(a):
    a.d.pieslice([(CX - 220) * 3, 150 * 3, (CX + 220) * 3, 420 * 3], 180, 360, fill=(110, 160, 90, 255), outline=(50, 30, 18, 255), width=12)
    a.sun(CX, 168, 56, 14)
    a.cloud(110, 70, 100)
    a.cloud(420, 90, 90)


def moon(a):
    a.moon(CX, CY - 10, 80)
    for x, y, r in ((100, 70, 10), (420, 60, 12), (90, 240, 9), (440, 230, 10), (330, 40, 8), (170, 40, 8)):
        sparkle(a, x, y, r)
    a.cloud(110, 270, 110, (200, 210, 235))
    a.cloud(420, 280, 100, (200, 210, 235))


def water(a):
    a.matka(CX - 80, 270, 110, 130, BRASS, cloth=False)
    a.drop(CX + 90, 150, 30, BLUE)
    a.drop(CX + 150, 210, 18, BLUE)
    a.drop(CX + 40, 220, 14, BLUE)
    a.arc([60, 270, 460, 330], 200, 340, (70, 130, 190), 6)


def spice_box(a):
    a.ell([CX - 150, CY - 120, CX + 150, CY + 130], (190, 120, 60), ow=4)
    a.ell([CX - 128, CY - 100, CX + 128, CY + 110], (156, 96, 48), ow=3)
    cols = [RED, GOLD, (110, 80, 40), (230, 120, 40), GREEN, (250, 240, 220), (60, 40, 30)]
    pts = [(CX, CY + 5)] + [(CX + 78 * math.cos(math.radians(i * 60)), CY + 5 + 64 * math.sin(math.radians(i * 60))) for i in range(6)]
    for (x, y), c in zip(pts, cols):
        a.ell([x - 28, y - 25, x + 28, y + 25], (210, 150, 80), ow=2)
        a.ell([x - 22, y - 19, x + 22, y + 19], c, outline=False)


def rasoi(a):
    a.matka(CX - 100, 270, 120, 130, CLAY, cloth=False)
    a.bowl(CX + 80, 250, 130, 60, COPPER, "liquid", (230, 150, 60))
    a.flame(CX + 80, 300, 50)
    a.line([(CX + 160, 180), (CX + 200, 280)], DBROWN, 8)
    a.ell([CX + 135, 150, CX + 185, 200], BRASS)


def kalpana(a):
    a.bowl(150, 240, 150, 70, (120, 120, 130), "powder", (110, 150, 70))
    a.line([(190, 180), (230, 80)], DBROWN, 14)
    a.bowl(370, 220, 160, 70, COPPER, "liquid", (150, 90, 40))
    a.swirl(370, 120, 20, (255, 255, 255), 1.5, 4)
    a.sprig(260, 300, 255, 190, 4, 30, 14)


def marma(a):
    a.glow(CX, CY, 140, (255, 100, 80), 90)
    col = (232, 184, 140)
    a.ell([CX - 30, 30, CX + 30, 90], col)
    a.rect([CX - 50, 92, CX + 50, 210], col, r=24)
    for sx in (-1, 1):
        a.line([(CX + sx * 54, 110), (CX + sx * 110, 200)], OUT, 28)
        a.line([(CX + sx * 54, 110), (CX + sx * 110, 200)], col, 20)
        a.line([(CX + sx * 20, 210), (CX + sx * 38, 310)], OUT, 32)
        a.line([(CX + sx * 20, 210), (CX + sx * 38, 310)], col, 24)
    for x, y in ((CX, 70), (CX, 120), (CX, 170), (CX - 54, 150), (CX + 54, 150), (CX - 30, 250), (CX + 30, 250), (CX - 100, 190), (CX + 100, 190)):
        a.ell([x - 8, y - 8, x + 8, y + 8], RED, ow=2)


def rasashastra(a):
    a.glow(CX, 180, 140, (200, 140, 255), 130)
    a.bowl(CX, 220, 200, 80, (110, 110, 120), "powder", (230, 230, 240))
    a.line([(CX + 70, 150), (CX + 110, 70)], DBROWN, 14)
    a.flame(CX, 320, 80, (160, 100, 230), (230, 200, 255))
    for x, y in ((110, 90), (420, 110), (90, 230), (430, 240)):
        sparkle(a, x, y, 11, (240, 220, 255))


# ---------------------------------------------------------------- herbs
def triphala(a):
    a.fruit(CX - 80, 220, 52, (130, 170, 80), spot=(100, 140, 60))
    a.fruit(CX + 80, 220, 52, (150, 110, 60), spot=(110, 80, 40))
    a.fruit(CX, 130, 56, (230, 190, 70), spot=(190, 150, 40))
    a.sprig(60, 300, 90, 170, 3, 30, 14)


def ghee(a):
    a.glow(CX, CY, 130, GOLD, 100)
    a.matka(CX, 280, 190, 170, BRASS, cloth=False)
    a.ell([CX - 70, 118, CX + 70, 150], GHEE, ow=3)
    a.drop(CX + 150, 120, 18, GHEE)


def haldi(a):
    a.root(110, 120, 150, 25, (232, 150, 40), 22)
    a.root(130, 180, 150, 10, (240, 170, 50), 22)
    a.bowl(380, 230, 150, 70, CLAY, "powder", (246, 190, 30))
    a.leaf(420, 100, 110, 36, -100, GREEN)
    a.leaf(420, 100, 90, 30, -60, LGREEN)


def tulsi(a):
    a.rect([CX - 70, 220, CX + 70, 300], CLAY, r=8)
    a.rect([CX - 85, 200, CX + 85, 228], shade(CLAY, 1.15), r=8)
    a.sprig(CX, 205, CX - 10, 50, 7, 46, 20, GREEN)
    a.sprig(CX, 205, CX + 70, 80, 5, 40, 18, LGREEN)
    a.sprig(CX, 205, CX - 80, 90, 5, 40, 18, DGREEN)


def neem(a):
    a.sprig(70, 300, 450, 90, 9, 56, 22, GREEN, DBROWN)
    for x, y in ((200, 190), (300, 150), (380, 120)):
        a.ell([x - 6, y - 6, x + 6, y + 6], (255, 250, 235), ow=1.5)


def ashwagandha(a):
    a.root(130, 120, 190, 80, SAND, 26)
    a.root(190, 120, 170, 90, (220, 190, 140), 22)
    a.sprig(380, 300, 360, 130, 5, 40, 18)
    for x, y in ((340, 180), (385, 160), (365, 210)):
        a.fruit(x, y, 14, RED, stem=False)


def amla(a):
    a.sprig(60, 300, 460, 100, 8, 50, 16, GREEN, DBROWN)
    for x, y in ((150, 230), (230, 190), (300, 215), (360, 150), (200, 260), (400, 190)):
        a.fruit(x, y, 26, (150, 200, 90), stem=False)


def giloy(a):
    a.line([(70, 300), (160, 220), (230, 230), (310, 140), (400, 120), (450, 60)], OUT, 8)
    a.line([(70, 300), (160, 220), (230, 230), (310, 140), (400, 120), (450, 60)], DGREEN, 4)
    for x, y, ang in ((160, 220, -60), (230, 230, 60), (310, 140, -70), (390, 120, 70), (260, 220, 20), (440, 70, -20), (120, 255, 150)):
        a.leaf(x, y, 62, 46, ang, GREEN)


def honey(a):
    a.glow(CX, CY, 120, GOLD, 90)
    a.jar(CX, 290, 170, 190, (240, 170, 40), (150, 90, 40), (255, 240, 200))
    a.line([(CX + 110, 120), (CX + 150, 260)], DBROWN, 10)
    a.ell([CX + 95, 100, CX + 135, 140], (210, 150, 50))
    a.drop(CX + 150, 280, 12, (240, 170, 40))


def _bowl_seeds(color, ccol, spr=GREEN):
    def f(a):
        a.bowl(CX, 230, 210, 80, color, "seeds", ccol)
        a.sprig(110, 150, 70, 60, 4, 34, 14, spr)
        a.line([(CX + 110, 130), (CX + 170, 220)], DBROWN, 8)
    return f


def adrak(a):
    a.root(100, 160, 150, 15, (214, 170, 110), 30)
    a.root(160, 220, 150, -10, (200, 156, 98), 26)
    a.root(300, 120, 130, 40, (220, 176, 116), 28)
    a.leaf(420, 220, 110, 24, -110, GREEN)


def aloe(a):
    a.rect([CX - 60, 230, CX + 60, 300], CLAY, r=8)
    for ang, ln in ((-90, 170), (-60, 150), (-120, 150), (-35, 120), (-145, 120)):
        a.leaf(CX, 235, ln, 40, ang, (110, 180, 110))


def brahmi(a):
    a.line([(70, 300), (460, 120)], DGREEN, 5)
    for i in range(8):
        t = (i + 0.5) / 8
        x, y = 70 + 390 * t, 300 - 180 * t
        for sgn in (-1, 1):
            a.ell([x + sgn * 20 - 20, y - 20 - (sgn < 0) * 20, x + sgn * 20 + 20, y + 20 - (sgn < 0) * 20], LGREEN, ow=2)


def haritaki(a):
    for x, y, r in ((CX - 90, 210, 50), (CX + 70, 200, 56), (CX, 120, 52)):
        a.ell([x - r * 0.8, y - r, x + r * 0.8, y + r], (200, 170, 70))
        a.line([(x, y - r * 0.9), (x, y + r * 0.9)], (150, 110, 40), 2)
        a.line([(x - r * 0.4, y - r * 0.8), (x - r * 0.4, y + r * 0.8)], (150, 110, 40), 2)
    a.sprig(60, 300, 80, 170, 3, 30, 14)


def hing(a):
    a.rect([CX - 90, 190, CX + 90, 290], BRASS, r=14)
    a.rect([CX - 100, 170, CX + 100, 200], shade(BRASS, 1.15), r=10)
    for x, y in ((CX - 40, 150), (CX + 20, 140), (CX + 60, 158)):
        a.ell([x - 22, y - 14, x + 22, y + 14], (200, 150, 40))


def dalchini(a):
    for i in range(5):
        x = 120 + i * 60
        a.rect([x, 90 + (i % 2) * 20, x + 34, 280], (170, 100, 50), r=16)
        a.rect([x + 8, 100 + (i % 2) * 20, x + 16, 270], (210, 140, 80), outline=False, r=4)
    a.leaf(430, 270, 60, 24, -100, GREEN)


def shatavari(a):
    for i in range(7):
        a.root(150 + i * 25, 150, 150, 80 + (i - 3) * 6, (240, 230, 200), 12)
    a.sprig(380, 300, 370, 90, 8, 32, 8, (110, 170, 110))


def arjuna(a):
    a.poly([(CX - 24, 300), (CX - 14, 150), (CX + 14, 150), (CX + 24, 300)], (170, 120, 80))
    for x, y, r in ((CX, 100, 70), (CX - 70, 140, 55), (CX + 72, 140, 55), (CX, 150, 50)):
        a.ell([x - r, y - r, x + r, y + r], GREEN)
    a.rect([CX + 80, 250, CX + 160, 280], (150, 100, 60), r=6)


def guggulu_herb(a):
    a.sprig(60, 300, 440, 110, 8, 40, 14, (130, 150, 90), DBROWN)
    for x, y, r in ((190, 240, 22), (260, 255, 28), (330, 235, 20)):
        a.ell([x - r, y - r * 0.8, x + r, y + r * 0.8], (214, 140, 40))
        a.ell([x - r * 0.5, y - r * 0.6, x - r * 0.1, y - r * 0.2], (250, 200, 100), outline=False)


def lauki(a):
    a.ell([100, 120, 430, 230], (130, 190, 100), ow=4)
    a.ell([130, 135, 260, 165], (170, 215, 140), outline=False)
    a.leaf(420, 190, 70, 40, -30, GREEN)


def chhaachh(a):
    a.rect([CX - 55, 80, CX + 55, 290], (245, 250, 255), r=14)
    a.rect([CX - 47, 120, CX + 47, 282], (255, 255, 250), outline=False, r=10)
    a.sprig(CX + 20, 90, CX + 60, 30, 3, 26, 12)


def dahi(a):
    a.bowl(CX, 220, 230, 90, CLAY, "paste", (255, 252, 244))
    a.line([(CX + 90, 120), (CX + 150, 210)], DBROWN, 9)


def til(a):
    _bowl_seeds(BRASS, (235, 220, 180))(a)


def mung(a):
    _bowl_seeds(CLAY, (110, 160, 70), GREEN)(a)


def khichdi(a):
    a.bowl(CX, 235, 220, 90, BRASS, "paste", (246, 214, 110))
    for x in (CX - 40, CX, CX + 40):
        a.swirl(x, 120, 16, (255, 255, 255), 1.4, 4)


def pippali(a):
    for i in range(4):
        x = 120 + i * 80
        a.root(x, 90, 150, 70 + i * 5, (110, 70, 50), 20)
    a.sprig(430, 300, 410, 130, 4, 34, 16)


# ---------------------------------------------------------------- forms
def f_asava(a):
    a.matka(CX, 285, 190, 210, CLAY, tap=True)
    for x, y, r in ((CX - 150, 130, 14), (CX - 130, 90, 9), (CX + 140, 100, 12), (CX + 160, 150, 8)):
        a.ell([x - r, y - r, x + r, y + r], (255, 240, 200, 200), ow=2)
    a.sprig(70, 300, 80, 200, 3, 30, 14)


def f_arka(a):
    a.ell([100, 120, 270, 290], COPPER, ow=4)
    a.rect([150, 70, 220, 130], COPPER, r=6)
    a.line([(210, 80), (330, 60), (430, 130)], OUT, 18)
    a.line([(210, 80), (330, 60), (430, 130)], BRASS, 11)
    a.bottle(430, 290, 70, 140, (180, 220, 240), cork=BROWN, label=(255, 255, 255))


def f_avaleha(a):
    a.jar(CX - 20, 290, 200, 170, (130, 70, 40), BROWN, (230, 180, 100))
    a.line([(CX + 100, 110), (CX + 170, 220)], DBROWN, 10)
    a.ell([CX + 70, 90, CX + 120, 130], (90, 50, 30))


def f_kvatha(a):
    a.flame(CX, 320, 60)
    a.bowl(CX, 220, 230, 100, (120, 120, 130), "liquid", (150, 100, 50))
    a.sprig(CX - 100, 140, CX - 130, 60, 3, 30, 14)
    a.swirl(CX + 40, 120, 18, (255, 255, 255), 1.4, 4)


def f_guggulu(a):
    a.pills(CX, 180, 14, 14, (200, 130, 40))
    for x, y, r in ((90, 270, 24), (440, 260, 28)):
        a.ell([x - r, y - r * 0.8, x + r, y + r * 0.8], (214, 140, 40))
    a.sprig(430, 150, 440, 50, 3, 30, 12)


def f_ghrita(a):
    ghee(a)


def f_churna(a):
    a.bowl(CX, 230, 220, 90, CLAY, "powder", (190, 150, 80))
    a.line([(CX + 100, 90), (CX + 160, 210)], DBROWN, 9)
    a.sprig(80, 290, 90, 170, 3, 30, 14)


def f_taila(a):
    a.bottle(CX - 60, 290, 90, 190, (200, 150, 40), label=CREAM)
    a.lamp(CX + 90, 290, 90)
    a.drop(CX + 180, 130, 16, GHEE)


def f_dravaka(a):
    a.ell([CX - 90, 150, CX + 90, 300], (190, 225, 245), ow=4)
    a.ell([CX - 80, 215, CX + 80, 290], (110, 190, 130), outline=False)
    a.rect([CX - 24, 70, CX + 24, 160], (190, 225, 245), r=6)
    a.rect([CX - 28, 62, CX + 28, 78], BROWN, r=3)


def f_kshara(a):
    a.poly([(60, 290), (150, 200), (230, 290)], (160, 150, 140))
    a.bowl(370, 240, 170, 70, CLAY, "powder", (240, 240, 235))
    a.glow(150, 230, 70, ORANGE, 70)


def f_lepa(a):
    a.rect([80, 230, 440, 290], (150, 150, 160), r=18)
    a.ell([140, 200, 380, 250], (130, 170, 80))
    a.sprig(430, 200, 470, 90, 4, 30, 14)
    a.leaf(90, 210, 90, 30, -60, GREEN)


def f_vati(a):
    a.plate(CX, 220, 400, 160, BRASS)
    a.pills(CX, 200, 15, 15, (150, 100, 50))


def f_netra(a):
    a.ell([CX - 130, CY - 55, CX + 130, CY + 55], WHITE, ow=4)
    a.ell([CX - 42, CY - 42, CX + 42, CY + 42], (90, 60, 40), ow=3)
    a.ell([CX - 18, CY - 18, CX + 18, CY + 18], (20, 14, 10), outline=False)
    a.ell([CX - 26, CY - 30, CX - 10, CY - 14], (255, 255, 255), outline=False)
    a.line([(CX - 140, CY - 40), (CX - 190, CY - 70)], OUT, 6)
    a.line([(CX + 140, CY - 40), (CX + 190, CY - 70)], OUT, 6)
    a.jar(CX + 150, 310, 60, 60, (40, 30, 30), BRASS)


def f_rasa(a):
    rasashastra(a)


def f_parpati(a):
    a.plate(CX, 230, 420, 150, (210, 214, 220))
    for i, (x, y, ang) in enumerate(((CX - 80, 200, -8), (CX, 190, 4), (CX + 90, 205, 12))):
        a.rect([x - 55, y - 28, x + 55, y + 28], (230, 190, 90), r=6)
        a.rect([x - 45, y - 20, x + 10, y - 6], (255, 240, 170), outline=False, r=4)


def f_pishti(a):
    a.bowl(CX, 235, 220, 80, (200, 200, 210), "powder", (250, 248, 250))
    a.glow(CX + 80, 110, 50, (255, 255, 255), 130)
    a.ell([CX + 60, 90, CX + 100, 130], (255, 252, 252), ow=3)
    a.ell([CX + 66, 96, CX + 78, 108], (255, 255, 255), outline=False)


def f_bhasma(a):
    for i in range(10):
        ang = math.radians(i * 36)
        a.leaf(CX + 95 * math.cos(ang), 215 + 55 * math.sin(ang), 46, 20, math.degrees(ang), (PINK, ORANGE, GOLD)[i % 3])
    a.jar(CX, 290, 150, 180, (210, 190, 220), (180, 120, 40), (150, 110, 190))
    a.glow(CX, 150, 80, (200, 160, 255), 100)


def f_mandura(a):
    a.bowl(CX, 230, 230, 90, (80, 80, 90), "grain", (150, 80, 50))
    for x, y in ((90, 250), (430, 260)):
        a.ell([x - 18, y - 12, x + 18, y + 12], (140, 80, 50))


def f_lauha(a):
    a.bowl(CX, 230, 240, 90, IRON, "grain", (50, 50, 56))
    a.line([(CX + 110, 80), (CX + 170, 210)], (110, 110, 120), 10)
    a.glow(CX, 150, 70, (200, 200, 230), 70)


# ---------------------------------------------------------------- registry
SPEC = {
    # key: (palette, drawer)
    "tridosha": ("concept", tridosha), "vata": ("water", vata), "pitta": ("sky", pitta), "kapha": ("water", kapha),
    "agni": ("sky", agni), "ojas": ("night", ojas), "prakriti": ("concept", prakriti), "shadrasa": ("kitchen", shadrasa),
    "dhatu": ("concept", dhatu), "dinacharya": ("sky", dinacharya), "ritucharya": ("concept", ritucharya),
    "ahara": ("kitchen", ahara), "nidra": ("night", nidra), "vyayama": ("herb", vyayama), "yoga": ("sky", yoga),
    "pranayama": ("water", pranayama), "panchakarma": ("form", panchakarma), "abhyanga": ("form", abhyanga),
    "ushapana": ("sky", ushapana), "sutra": ("concept", sutra), "warning": ("warn", warning),
    "herbs_general": ("herb", herbs_general), "sunrise": ("sky", sunrise), "moon": ("night", moon), "water": ("water", water),
    "spice_box": ("kitchen", spice_box), "rasoi": ("kitchen", rasoi), "kalpana": ("form", kalpana), "marma": ("concept", marma),
    "rasashastra": ("mystic", rasashastra),
    "triphala": ("herb", triphala), "ghee": ("form", ghee), "haldi": ("kitchen", haldi), "tulsi": ("herb", tulsi),
    "neem": ("herb", neem), "ashwagandha": ("herb", ashwagandha), "amla": ("herb", amla), "giloy": ("herb", giloy),
    "honey": ("sky", honey), "jeera": ("kitchen", _bowl_seeds(CLAY, (170, 140, 80))),
    "adrak": ("kitchen", adrak), "methi": ("herb", _bowl_seeds(CLAY, (210, 170, 60), LGREEN)), "aloe": ("herb", aloe),
    "brahmi": ("herb", brahmi), "pippali": ("kitchen", pippali), "haritaki": ("herb", haritaki),
    "ajwain": ("kitchen", _bowl_seeds(CLAY, (150, 120, 70))), "saunf": ("herb", _bowl_seeds(CLAY, (170, 190, 100))),
    "hing": ("kitchen", hing), "dalchini": ("kitchen", dalchini), "kali_mirch": ("kitchen", _bowl_seeds(CLAY, (40, 36, 34))),
    "shatavari": ("herb", shatavari), "arjuna": ("herb", arjuna), "guggulu_herb": ("herb", guggulu_herb), "lauki": ("herb", lauki),
    "chhaachh": ("water", chhaachh), "dahi": ("kitchen", dahi), "til": ("kitchen", til), "mung": ("herb", mung),
    "khichdi": ("kitchen", khichdi),
    "form_asava_arishta": ("form", f_asava), "form_arka": ("form", f_arka), "form_avaleha": ("form", f_avaleha),
    "form_kvatha": ("form", f_kvatha), "form_guggulu": ("form", f_guggulu), "form_ghrita": ("form", f_ghrita),
    "form_churna": ("form", f_churna), "form_taila": ("form", f_taila), "form_dravaka": ("water", f_dravaka),
    "form_kshara": ("form", f_kshara), "form_lepa": ("herb", f_lepa), "form_vati": ("form", f_vati),
    "form_netra": ("water", f_netra), "form_rasa": ("mystic", f_rasa), "form_parpati": ("form", f_parpati),
    "form_pishti": ("water", f_pishti), "form_bhasma": ("mystic", f_bhasma), "form_mandura": ("form", f_mandura),
    "form_lauha": ("night", f_lauha),
}


def make_board(key: str) -> Image.Image:
    pal, fn = SPEC[key]
    a = new(pal, seed=sum(map(ord, key)))
    fn(a)
    return a.finish(2.0)


def build(out_dir: Path, only=None) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    for key in SPEC:
        if only and key not in only:
            continue
        make_board(key).save(out_dir / f"{key}.png", optimize=True)
        n += 1
    return n
