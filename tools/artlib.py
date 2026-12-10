"""Tiny flat-vector drawing toolkit (Pillow only) used by tools/make_assets.py.

Everything is drawn in *logical* coordinates on an `Art` canvas that is supersampled and
downscaled in finish(), with the same thick dark-brown outline as the character sprites.
"""
from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw, ImageFilter

OUT = (50, 30, 18, 255)
CREAM = (252, 240, 208)
WHITE = (250, 246, 235)
GREEN = (86, 150, 70)
DGREEN = (48, 104, 52)
LGREEN = (150, 198, 96)
BROWN = (150, 92, 48)
DBROWN = (98, 58, 30)
CLAY = (198, 106, 60)
GOLD = (240, 190, 60)
ORANGE = (234, 128, 34)
RED = (196, 58, 50)
BLUE = (96, 156, 206)
PURPLE = (140, 90, 170)
YELLOW = (250, 212, 72)
GHEE = (250, 200, 52)
COPPER = (192, 112, 62)
BRASS = (214, 164, 52)
IRON = (84, 84, 96)
PINK = (236, 130, 160)
TEAL = (70, 158, 150)
SAND = (232, 206, 150)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


class Art:
    def __init__(self, w, h, bg=None, ss=3):
        self.w, self.h, self.ss = w, h, ss
        self.img = Image.new("RGBA", (w * ss, h * ss), bg or (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    # --- primitives -------------------------------------------------------
    def _p(self, pts):
        return [(x * self.ss, y * self.ss) for x, y in pts]

    def _col(self, c):
        return c if len(c) == 4 else (*c, 255)

    def ell(self, box, fill, ow=3, outline=True):
        s = self.ss
        b = [box[0] * s, box[1] * s, box[2] * s, box[3] * s]
        self.d.ellipse(b, fill=self._col(fill), outline=OUT if outline else None, width=int(ow * s) if outline else 0)

    def rect(self, box, fill, ow=3, r=0, outline=True):
        s = self.ss
        b = [box[0] * s, box[1] * s, box[2] * s, box[3] * s]
        self.d.rounded_rectangle(b, radius=r * s, fill=self._col(fill), outline=OUT if outline else None,
                                 width=int(ow * s) if outline else 0)

    def poly(self, pts, fill, ow=3, outline=True):
        p = self._p(pts)
        self.d.polygon(p, fill=self._col(fill))
        if outline:
            self.d.line(p + [p[0]], fill=OUT, width=int(ow * self.ss), joint="curve")

    def line(self, pts, fill, w=3):
        self.d.line(self._p(pts), fill=self._col(fill), width=max(1, int(w * self.ss)), joint="curve")

    def arc(self, box, a0, a1, fill, w=3):
        s = self.ss
        self.d.arc([box[0] * s, box[1] * s, box[2] * s, box[3] * s], a0, a1, fill=self._col(fill), width=max(1, int(w * s)))

    def glow(self, cx, cy, r, color, alpha=120):
        s = self.ss
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        for i in range(10):
            rr = r * (1 - i / 10)
            ld.ellipse([(cx - rr) * s, (cy - rr) * s, (cx + rr) * s, (cy + rr) * s],
                       fill=(*color[:3], int(alpha / 10 + i * alpha / 22)))
        layer = layer.filter(ImageFilter.GaussianBlur(r * s * 0.12))
        self.img = Image.alpha_composite(self.img, layer)
        self.d = ImageDraw.Draw(self.img)

    def paste(self, other: "Image.Image", xy):
        s = self.ss
        o = other.resize((int(other.width * s / 2), int(other.height * s / 2)), Image.LANCZOS) if False else other
        self.img.alpha_composite(o, (int(xy[0] * s), int(xy[1] * s)))
        self.d = ImageDraw.Draw(self.img)

    def finish(self, scale=1.0):
        w, h = int(self.w * scale), int(self.h * scale)
        return self.img.resize((w, h), Image.LANCZOS)

    # --- shapes -----------------------------------------------------------
    def leaf(self, cx, cy, length, width, ang, color, vein=True):
        """Leaf with its base at (cx, cy) pointing along `ang` degrees (0 = right)."""
        a = math.radians(ang)
        pts = []
        n = 14
        for i in range(n + 1):
            t = i / n
            hw = width / 2 * math.sin(math.pi * t) ** 0.85
            pts.append((t * length, -hw))
        for i in range(n, -1, -1):
            t = i / n
            hw = width / 2 * math.sin(math.pi * t) ** 0.85
            pts.append((t * length, hw))
        ca, sa = math.cos(a), math.sin(a)
        P = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]
        self.poly(P, color, ow=2.2)
        if vein:
            self.line([(cx, cy), (cx + length * 0.92 * ca, cy + length * 0.92 * sa)], shade(color, 0.7), 1.6)

    def sprig(self, x0, y0, x1, y1, n=6, ll=40, lw=18, color=GREEN, stem=DGREEN):
        self.line([(x0, y0), (x1, y1)], OUT, 6)
        self.line([(x0, y0), (x1, y1)], stem, 3.4)
        base = math.degrees(math.atan2(y1 - y0, x1 - x0))
        for i in range(n):
            t = (i + 1) / (n + 1)
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            side = 1 if i % 2 == 0 else -1
            self.leaf(px, py, ll * (1.05 - 0.35 * t), lw, base + side * 52, shade(color, 0.92 + 0.16 * (i % 2)))
        self.leaf(x1, y1, ll * 0.8, lw * 0.9, base, color)

    def fruit(self, cx, cy, r, color, stem=True, spot=None):
        self.ell([cx - r, cy - r, cx + r, cy + r], color, ow=3)
        self.ell([cx - r * 0.55, cy - r * 0.62, cx - r * 0.12, cy - r * 0.28], shade(color, 1.3), outline=False)
        if spot:
            for dx, dy in ((0.3, 0.2), (-0.1, 0.45), (0.45, -0.2)):
                self.ell([cx + dx * r - 3, cy + dy * r - 3, cx + dx * r + 3, cy + dy * r + 3], spot, outline=False)
        if stem:
            self.line([(cx, cy - r), (cx + 3, cy - r - r * 0.35)], OUT, 4)
            self.leaf(cx + 2, cy - r - r * 0.2, r * 0.8, r * 0.38, -30, GREEN)

    def root(self, x, y, length, ang, color=SAND, thick=16):
        a = math.radians(ang)
        pts = []
        for i in range(9):
            t = i / 8
            wob = math.sin(t * 5) * 4
            px = x + t * length * math.cos(a) - wob * math.sin(a)
            py = y + t * length * math.sin(a) + wob * math.cos(a)
            pts.append((px, py))
        self.line(pts, OUT, thick + 5)
        self.line(pts, color, thick)
        self.line(pts, shade(color, 1.15), thick * 0.35)
        for t in (0.25, 0.5, 0.75):
            px = x + t * length * math.cos(a)
            py = y + t * length * math.sin(a)
            self.line([(px - 3, py - thick * 0.45), (px + 3, py + thick * 0.45)], shade(color, 0.7), 1.6)

    def jar(self, cx, bottom, w, h, body=(200, 150, 90), lid=BROWN, band=None, glass=False):
        x0, x1 = cx - w / 2, cx + w / 2
        top = bottom - h
        self.rect([x0, top + h * 0.12, x1, bottom], body, ow=3, r=w * 0.14)
        self.rect([x0 + w * 0.12, top + h * 0.2, x0 + w * 0.26, bottom - h * 0.12], shade(body, 1.25), outline=False, r=6)
        self.rect([x0 + w * 0.12, top, x1 - w * 0.12, top + h * 0.17], lid, ow=3, r=5)
        if band:
            self.rect([x0 + w * 0.08, top + h * 0.45, x1 - w * 0.08, top + h * 0.72], band, ow=2, r=4)

    def matka(self, cx, bottom, w, h, body=CLAY, cloth=True, tap=False):
        pts = []
        for i in range(25):
            t = i / 24
            y = bottom - t * h
            hw = w / 2 * (0.52 + 0.48 * math.sin(math.pi * min(1, t * 1.05 + 0.02)) ** 0.7) * (1 - 0.35 * max(0, t - 0.78) / 0.22)
            pts.append((cx - hw, y))
        right = [(2 * cx - x, y) for x, y in reversed(pts)]
        self.poly(pts + right, body, ow=3)
        self.ell([cx - w * 0.30, bottom - h * 0.80, cx - w * 0.14, bottom - h * 0.62], shade(body, 1.3), outline=False)
        self.line([(cx - w * 0.40, bottom - h * 0.42), (cx + w * 0.40, bottom - h * 0.42)], shade(body, 0.7), 2)
        self.line([(cx - w * 0.36, bottom - h * 0.34), (cx + w * 0.36, bottom - h * 0.34)], shade(body, 0.7), 2)
        nw = w * 0.30
        self.rect([cx - nw, bottom - h - 6, cx + nw, bottom - h + 10], shade(body, 0.85), r=5)
        if cloth:
            self.poly([(cx - nw - 6, bottom - h + 2), (cx + nw + 6, bottom - h + 2), (cx + nw + 14, bottom - h - 24),
                       (cx, bottom - h - 36), (cx - nw - 14, bottom - h - 24)], WHITE, ow=2.5)
            self.line([(cx - nw - 2, bottom - h - 2), (cx + nw + 2, bottom - h - 2)], RED, 3)
        if tap:
            self.rect([cx + w * 0.42, bottom - h * 0.30, cx + w * 0.62, bottom - h * 0.24], BRASS, r=3)
            self.rect([cx + w * 0.56, bottom - h * 0.30, cx + w * 0.62, bottom - h * 0.12], BRASS, r=3)

    def bowl(self, cx, y, w, h, color=CLAY, content=None, ccol=GOLD, rng=None):
        rng = rng or random.Random(7)
        x0, x1 = cx - w / 2, cx + w / 2
        if content in ("powder", "paste", "seeds", "liquid", "grain"):
            top_y = y - h * 0.12
            if content == "powder":
                self.poly([(x0 + w * 0.08, y), (cx - w * 0.16, y - h * 0.75), (cx + w * 0.16, y - h * 0.75), (x1 - w * 0.08, y)], ccol)
                self.poly([(x0 + w * 0.2, y), (cx, y - h * 0.9), (x1 - w * 0.2, y)], shade(ccol, 1.1), outline=False)
            elif content == "paste":
                self.ell([x0 + w * 0.08, y - h * 0.55, x1 - w * 0.08, y + h * 0.1], ccol)
            elif content in ("seeds", "grain"):
                self.ell([x0 + w * 0.08, y - h * 0.5, x1 - w * 0.08, y + h * 0.1], ccol)
                for _ in range(26 if content == "seeds" else 40):
                    px = rng.uniform(x0 + w * 0.2, x1 - w * 0.2)
                    py = rng.uniform(y - h * 0.4, y)
                    self.ell([px - 3.5, py - 2, px + 3.5, py + 2], shade(ccol, rng.uniform(0.75, 1.2)), ow=1.2)
            else:
                self.ell([x0 + w * 0.05, y - h * 0.3, x1 - w * 0.05, y + h * 0.1], ccol)
        self.poly([(x0, y - h * 0.18), (x1, y - h * 0.18), (x1 - w * 0.14, y + h * 0.78), (x0 + w * 0.14, y + h * 0.78)], color, ow=3)
        self.rect([x0 - 4, y - h * 0.3, x1 + 4, y - h * 0.1], shade(color, 1.12), ow=3, r=6)
        self.rect([cx - w * 0.2, y + h * 0.78, cx + w * 0.2, y + h * 0.9], shade(color, 0.8), ow=2, r=3)

    def flame(self, cx, by, h, outer=ORANGE, inner=YELLOW):
        w = h * 0.55
        self.poly([(cx, by - h), (cx + w * 0.55, by - h * 0.35), (cx + w * 0.4, by), (cx - w * 0.4, by), (cx - w * 0.55, by - h * 0.35)], outer, ow=2.6)
        self.poly([(cx, by - h * 0.62), (cx + w * 0.28, by - h * 0.25), (cx + w * 0.2, by - 2), (cx - w * 0.2, by - 2), (cx - w * 0.28, by - h * 0.25)], inner, outline=False)

    def drop(self, cx, cy, r, color=BLUE):
        self.poly([(cx, cy - r * 1.7), (cx + r * 0.9, cy - r * 0.2), (cx + r, cy + r * 0.3), (cx + r * 0.5, cy + r * 0.9),
                   (cx, cy + r), (cx - r * 0.5, cy + r * 0.9), (cx - r, cy + r * 0.3), (cx - r * 0.9, cy - r * 0.2)], color)
        self.ell([cx - r * 0.55, cy - r * 0.1, cx - r * 0.2, cy + r * 0.45], shade(color, 1.4), outline=False)

    def sun(self, cx, cy, r, rays=12, color=YELLOW):
        for i in range(rays):
            a = 2 * math.pi * i / rays
            self.line([(cx + math.cos(a) * r * 1.25, cy + math.sin(a) * r * 1.25), (cx + math.cos(a) * r * 1.7, cy + math.sin(a) * r * 1.7)], OUT, 6)
            self.line([(cx + math.cos(a) * r * 1.25, cy + math.sin(a) * r * 1.25), (cx + math.cos(a) * r * 1.7, cy + math.sin(a) * r * 1.7)], ORANGE, 3)
        self.ell([cx - r, cy - r, cx + r, cy + r], color)
        self.ell([cx - r * 0.7, cy - r * 0.75, cx - r * 0.25, cy - r * 0.35], (255, 240, 160), outline=False)

    def moon(self, cx, cy, r, color=(250, 244, 200)):
        pts = []
        for i in range(21):
            a = math.radians(-100 + i * 10)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        inner = []
        for i in range(21):
            a = math.radians(80 - i * 10)
            inner.append((cx + r * 0.35 + r * 0.82 * math.cos(a), cy + r * 0.82 * math.sin(a)))
        self.poly(pts + inner, color, ow=3)

    def cloud(self, cx, cy, w, color=(240, 244, 250)):
        for dx, dy, r in ((-0.28, 0.05, 0.22), (0, -0.08, 0.3), (0.3, 0.03, 0.24), (0.08, 0.1, 0.26)):
            self.ell([cx + dx * w - r * w, cy + dy * w - r * w * 0.8, cx + dx * w + r * w, cy + dy * w + r * w * 0.8], color, ow=3)
        self.rect([cx - w * 0.45, cy + w * 0.02, cx + w * 0.55, cy + w * 0.2], color, outline=False)

    def swirl(self, cx, cy, r, color=(120, 190, 220), turns=2.2, w=7):
        pts = []
        for i in range(60):
            t = i / 59
            a = t * turns * 2 * math.pi
            rr = r * (0.15 + 0.85 * t)
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.8))
        self.line(pts, OUT, w + 4)
        self.line(pts, color, w)

    def lotus(self, cx, cy, r, color=PINK):
        for ang, sc in ((-70, 0.85), (70, 0.85), (-38, 1.0), (38, 1.0), (0, 1.1)):
            self.leaf(cx, cy, r * sc, r * 0.52 * sc, -90 + ang, shade(color, 1.0 + 0.04 * abs(ang) / 20))
        self.ell([cx - r * 0.18, cy - r * 0.1, cx + r * 0.18, cy + r * 0.14], GOLD, ow=2)

    def lamp(self, cx, by, w=70, flame=True, color=BRASS):
        self.poly([(cx - w / 2, by - w * 0.28), (cx + w / 2, by - w * 0.28), (cx + w * 0.3, by), (cx - w * 0.3, by)], color)
        self.poly([(cx + w / 2 - 4, by - w * 0.28), (cx + w * 0.72, by - w * 0.36), (cx + w * 0.5, by - w * 0.18)], color)
        if flame:
            self.glow(cx, by - w * 0.6, w * 0.8, YELLOW, 110)
            self.flame(cx, by - w * 0.26, w * 0.55)

    def pills(self, cx, cy, n=9, r=9, color=GOLD, rng=None):
        rng = rng or random.Random(3)
        cols = max(1, int(math.sqrt(n * 1.6)))
        for i in range(n):
            px = cx + (i % cols - (cols - 1) / 2) * r * 2.4 + rng.uniform(-3, 3)
            py = cy + (i // cols) * r * 2.1 + rng.uniform(-3, 3)
            self.ell([px - r, py - r, px + r, py + r], shade(color, rng.uniform(0.9, 1.1)), ow=2)
            self.ell([px - r * 0.5, py - r * 0.6, px - r * 0.1, py - r * 0.2], shade(color, 1.35), outline=False)

    def plate(self, cx, cy, w, h, color=(210, 214, 220)):
        self.ell([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], color, ow=3)
        self.ell([cx - w * 0.4, cy - h * 0.36, cx + w * 0.4, cy + h * 0.34], shade(color, 1.12), ow=2)

    def scroll(self, cx, cy, w, h, color=(244, 226, 170)):
        self.rect([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], color, r=6)
        for i in range(5):
            y = cy - h * 0.32 + i * h * 0.16
            self.line([(cx - w * 0.38, y), (cx + w * 0.38 - (i % 2) * w * 0.18, y)], BROWN, 3)
        for x in (cx - w / 2 - 4, cx + w / 2 - 4):
            self.rect([x, cy - h / 2 - 6, x + 8, cy + h / 2 + 6], BROWN, r=4)

    def bottle(self, cx, bottom, w, h, color=(120, 80, 40), cork=BROWN, label=CREAM):
        self.rect([cx - w / 2, bottom - h * 0.78, cx + w / 2, bottom], color, r=w * 0.2)
        self.rect([cx - w * 0.2, bottom - h, cx + w * 0.2, bottom - h * 0.72], shade(color, 0.9), r=4)
        self.rect([cx - w * 0.24, bottom - h - 4, cx + w * 0.24, bottom - h + 8], cork, r=3)
        self.rect([cx - w * 0.36, bottom - h * 0.52, cx + w * 0.36, bottom - h * 0.2], label, ow=2, r=3)
        self.rect([cx - w * 0.36, bottom - h * 0.74, cx - w * 0.22, bottom - h * 0.1], (255, 255, 255, 70), outline=False, r=4)


def panel(w, h, c1, c2, seed=1, rings=True):
    """Soft parchment/gradient scene background (RGBA, logical size)."""
    rng = random.Random(seed)
    im = Image.new("RGBA", (w, h))
    px = im.load()
    for y in range(h):
        t = y / (h - 1)
        col = tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3))
        for x in range(w):
            px[x, y] = (*col, 255)
    d = ImageDraw.Draw(im, "RGBA")
    if rings:
        cx, cy = w / 2, h * 0.52
        for i, r in enumerate((150, 120, 92)):
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, 60 - i * 12), width=3)
    for _ in range(40):
        x, y = rng.randint(0, w), rng.randint(0, h)
        rr = rng.randint(1, 3)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 255, 255, 50))
    d.rounded_rectangle([5, 5, w - 6, h - 6], radius=16, outline=(120, 80, 40, 150), width=3)
    return im
