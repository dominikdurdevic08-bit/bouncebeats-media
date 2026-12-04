"""Erzeugt Profilbild (800x800) und Banner (2560x1440) fuer den YouTube-Kanal BounceBeats.

Nutzung:  python3 kanal_grafiken.py [zielordner]
"""
import os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HIER = os.path.dirname(os.path.abspath(__file__))
FB = os.path.join(HIER, "fonts", "Inter-ExtraBold.otf")
ZIEL = sys.argv[1] if len(sys.argv) > 1 else "."
COL = [(255, 70, 90), (60, 220, 130), (255, 210, 80), (90, 180, 255), (255, 255, 255)]


def hintergrund(w, h, rng):
    im = Image.new("RGB", (w, h)); d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / h; d.line([(0, y), (w, y)], fill=(int(10 + 20 * t), int(14 + 10 * t), int(40 + 30 * t)))
    for _ in range(int(w * h / 9000)):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(1, 3.5)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(200, 210, 240))
    return im


def ringe(im, cx, cy, r0, step, n, width, rng, ball_r):
    glow = Image.new("RGB", im.size); g = ImageDraw.Draw(glow); d = ImageDraw.Draw(im)
    for i in range(n):
        r = r0 + i * step; a = rng.uniform(0, 360)
        for dd, wd in ((g, width * 2), (d, width)):
            dd.arc([cx - r, cy - r, cx + r, cy + r], a + 50, a + 360, fill=COL[i % 5], width=wd)
    for dd in (g, d):
        dd.ellipse([cx - ball_r, cy - ball_r, cx + ball_r, cy + ball_r], fill=(255, 255, 255))
    glow = glow.filter(ImageFilter.GaussianBlur(width * 1.5))
    return Image.fromarray(np.clip(np.asarray(im, int) + np.asarray(glow, int), 0, 255).astype("uint8"))


rng = random.Random(3)
p = hintergrund(800, 800, rng)
p = ringe(p, 400, 400, 110, 52, 6, 14, rng, 50)
p.save(os.path.join(ZIEL, "bouncebeats_profil.png"))

# Banner: Logo + Schrift liegen im Bereich, den YouTube auf allen Geraeten zeigt (1546x423 in der Mitte)
b = hintergrund(2560, 1440, rng)
b = ringe(b, 760, 720, 60, 32, 5, 9, rng, 26)
d = ImageDraw.Draw(b)
d.text((1010, 610), "BounceBeats", font=ImageFont.truetype(FB, 130), fill=(255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))
UNTERTITEL = os.environ.get("UNTERTITEL", "Jeder Aufprall = 1 Ton")  # z. B. UNTERTITEL="Every bounce = 1 note"
d.text((1016, 765), UNTERTITEL, font=ImageFont.truetype(FB, 50), fill=(255, 210, 80))
b.save(os.path.join(ZIEL, "bouncebeats_banner.png"))
print("gespeichert:", os.path.join(ZIEL, "bouncebeats_profil.png"), os.path.join(ZIEL, "bouncebeats_banner.png"))
