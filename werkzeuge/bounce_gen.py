"""BounceBeats generator: a ball escapes rotating rings, every bounce plays the next note of a melody.

Usage: python3 bounce_gen.py <config.json> <out.mp4> [--sim]
"""
import json, math, os, random, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

cfg = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
SIM = "--sim" in sys.argv

W, H, FPS = 1080, 1920, 30
SS = 2
MAXDUR = cfg.get("maxdur", 45.0)
NR = cfg.get("rings", 11)
STEP = cfg.get("step", 36)
GAP = math.radians(cfg.get("gap", 52))
PAL = [tuple(c) for c in cfg["palette"]]
BALL = tuple(cfg.get("ball", (255, 255, 255)))
BG_TOP, BG_BOT = cfg.get("bg_top", (10, 14, 40)), cfg.get("bg_bot", (30, 24, 70))
SNOW = cfg.get("snow", True)
HOOK, SUB = cfg.get("hook", "Every bounce = 1 note"), cfg.get("sub", "Can you name the song?")
COUNTER, ESC, END1, END2 = cfg.get("counter", "Rings left: {}"), cfg.get("escaped", "ESCAPED!"), cfg.get("end1", "Did you get it?"), cfg.get("end2", "Comment the song!")
TAIL = cfg.get("tail", 2.6)  # seconds after escape before loop crossfade
XF = 0.45
WAVE = cfg.get("wave", "bell")

# --- melody -------------------------------------------------------------
SEMI = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def freq(n):
    m = re.fullmatch(r"([A-G])([#b]?)(\d)", n)
    s = SEMI[m[1]] + (1 if m[2] == "#" else -1 if m[2] == "b" else 0)
    midi = 12 * (int(m[3]) + 1) + s
    return 440.0 * 2 ** ((midi - 69) / 12)
MEL = [freq(n) for n in cfg["melody"].split()]

# --- physics (own RNG so rendering doesn't change the outcome) ------------
prng = random.Random(cfg["seed"])
vrng = random.Random(1)
CX, CY = W / 2, H * 0.53
radii = [110 + i * STEP for i in range(NR)]
rings = [dict(r=r, ang=prng.uniform(0, 2 * math.pi), spd=(0.9 + 0.12 * i) * (1 if i % 2 else -1),
              col=PAL[i % len(PAL)], alive=True) for i, r in enumerate(radii)]
ball = dict(x=CX, y=CY - 20, vx=230.0, vy=-80.0, r=22)
G = 1100.0
particles, events, flashes = [], [], []
note_i = 0
escaped_at = None
SUBS = 8
dt = 1 / (FPS * SUBS)

def step(t):
    global note_i, escaped_at
    ball["vy"] += G * dt; ball["x"] += ball["vx"] * dt; ball["y"] += ball["vy"] * dt
    for rg in rings:
        rg["ang"] = (rg["ang"] + rg["spd"] * dt) % (2 * math.pi)
    if escaped_at is not None:
        return
    inner = next((rg for rg in rings if rg["alive"]), None)
    dx, dy = ball["x"] - CX, ball["y"] - CY
    d = math.hypot(dx, dy)
    if d + ball["r"] < inner["r"]:
        return
    a = math.atan2(dy, dx) % (2 * math.pi)
    if (a - inner["ang"]) % (2 * math.pi) < GAP:
        if d - ball["r"] > inner["r"]:
            inner["alive"] = False
            events.append((t, "break")); flashes.append((t, inner["col"]))
            for _ in range(140):
                th = vrng.uniform(0, 2 * math.pi)
                if (th - inner["ang"]) % (2 * math.pi) < GAP: continue
                sp = vrng.uniform(150, 650)
                particles.append([CX + inner["r"] * math.cos(th), CY + inner["r"] * math.sin(th),
                                  math.cos(th) * sp, math.sin(th) * sp - 200, t, inner["col"]])
            if all(not r["alive"] for r in rings):
                escaped_at = t
        return
    nx, ny = dx / d, dy / d
    vn = ball["vx"] * nx + ball["vy"] * ny
    if vn > 0:
        ball["vx"] -= 2 * vn * nx; ball["vy"] -= 2 * vn * ny
        sp = math.hypot(ball["vx"], ball["vy"]); tg = max(sp, 720)
        ball["vx"] *= tg / sp; ball["vy"] *= tg / sp
        ball["vx"] += -ny * prng.uniform(-90, 90); ball["vy"] += nx * prng.uniform(-90, 90)
        ball["x"] = CX + nx * (inner["r"] - ball["r"] - 0.5); ball["y"] = CY + ny * (inner["r"] - ball["r"] - 0.5)
        events.append((t, "note", MEL[note_i % len(MEL)])); note_i += 1
        ball["r"] = min(34, ball["r"] + 0.15)

if SIM:
    t = 0.0
    while t < MAXDUR and escaped_at is None:
        step(t); t += dt
    print(json.dumps({"escaped_at": escaped_at, "notes": note_i, "melody_len": len(MEL)}))
    sys.exit()

# --- rendering ------------------------------------------------------------
FB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Inter-ExtraBold.otf")
if not os.path.exists(FB):
    FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
snow = [[vrng.uniform(0, W), vrng.uniform(0, H), vrng.uniform(1.5, 4.5), vrng.uniform(30, 90)] for _ in range(160)]

def fit(s, size, maxw=980):
    while size > 30 and ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(s, font=ImageFont.truetype(FB, size * SS)) > maxw * SS:
        size -= 2
    return ImageFont.truetype(FB, size * SS)

def text_c(d, y, s, font, fill=(255, 255, 255), stroke=8):
    w = d.textlength(s, font=font)
    d.text(((W * SS - w) / 2, y * SS), s, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))

f_cnt = ImageFont.truetype(FB, 56 * SS)
f_hook = fit(HOOK, 84)
f_sub = fit(SUB, 50)

yy = np.linspace(0, 1, H)[:, None, None]
bg = (np.array(BG_TOP)[None, None] * (1 - yy) + np.array(BG_BOT)[None, None] * yy).repeat(W, 1).astype(np.uint8)
BGS = Image.fromarray(bg).resize((W * SS, H * SS))

ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                       "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                       "-preset", "medium", OUT + ".v.mp4"], stdin=subprocess.PIPE)
t = 0.0
fi = 0
while True:
    ft = fi / FPS
    for _ in range(SUBS):
        step(t); t += dt
    if SNOW:
        for s in snow:
            s[1] += s[3] / FPS; s[0] += math.sin(ft + s[1] * 0.01) * 0.4
            if s[1] > H: s[1] = -5; s[0] = vrng.uniform(0, W)
    glow = Image.new("RGB", (W // 4, H // 4)); gd = ImageDraw.Draw(glow)
    img = BGS.copy(); d = ImageDraw.Draw(img)
    if SNOW:
        for s in snow:
            r = s[2] * SS
            d.ellipse([s[0] * SS - r, s[1] * SS - r, s[0] * SS + r, s[1] * SS + r], fill=(200, 210, 240))
    for rg in rings:
        if not rg["alive"]: continue
        st, en = math.degrees(rg["ang"] + GAP), math.degrees(rg["ang"] + 2 * math.pi)
        R = rg["r"] * SS
        d.arc([CX * SS - R, CY * SS - R, CX * SS + R, CY * SS + R], st, en, fill=rg["col"], width=9 * SS)
        R4 = rg["r"] / 4
        gd.arc([CX / 4 - R4, CY / 4 - R4, CX / 4 + R4, CY / 4 + R4], st, en, fill=rg["col"], width=4)
    keep = []
    for p in particles:
        age = ft - p[4]
        if age > 1.6: continue
        keep.append(p)
        if age < 0: continue
        x = p[0] + p[2] * age; y = p[1] + p[3] * age + 0.5 * G * age * age
        a = 1 - age / 1.6; r = 6 * SS
        d.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=tuple(int(v * a) for v in p[5]))
    particles = keep
    bx, by, br = ball["x"], ball["y"], ball["r"]
    if -100 < by < H + 100:
        gd.ellipse([bx / 4 - br / 2, by / 4 - br / 2, bx / 4 + br / 2, by / 4 + br / 2], fill=BALL)
        d.ellipse([(bx - br) * SS, (by - br) * SS, (bx + br) * SS, (by + br) * SS], fill=BALL)
        d.ellipse([(bx - br * .45) * SS, (by - br * .55) * SS, (bx - br * .05) * SS, (by - br * .15) * SS],
                  fill=tuple(min(255, int(c * 0.6 + 110)) for c in BALL))
    text_c(d, 140, HOOK, f_hook, stroke=10)
    text_c(d, 250, SUB, f_sub, fill=(255, 210, 80))
    text_c(d, 1650, COUNTER.format(sum(r['alive'] for r in rings)), f_cnt)
    if escaped_at is not None and ft > escaped_at:
        k = min(1, (ft - escaped_at) / 0.35)
        text_c(d, 820, ESC, ImageFont.truetype(FB, int(120 * SS * (0.6 + 0.4 * k))), fill=(60, 220, 130), stroke=12)
        if ft > escaped_at + 1.2:
            text_c(d, 1000, END1, f_sub); text_c(d, 1065, END2, f_sub, fill=(255, 210, 80))
    frame = np.asarray(img.resize((W, H), Image.LANCZOS), np.float32)
    frame += np.asarray(glow.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR), np.float32) * 0.9
    for (t0, col) in flashes:
        age = ft - t0
        if 0 <= age < 0.25:
            a = 0.25 * (1 - age / 0.25); frame = frame * (1 - a) + np.array(col, np.float32) * a
    if fi == 0:
        first = frame.copy()
    if escaped_at is not None and ft > escaped_at + TAIL:
        a = min(1.0, (ft - escaped_at - TAIL) / XF)
        frame = frame * (1 - a) + first * a
    ff.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
    fi += 1
    if (escaped_at is not None and ft >= escaped_at + TAIL + XF) or ft >= MAXDUR:
        break
ff.stdin.close(); ff.wait()
vid_len = fi / FPS

# --- audio ------------------------------------------------------------------
sr = 44100
HUMAN = cfg.get("human", False)  # legato + leicht schwankender Anschlag
CHORD = [freq(n) for n in cfg.get("chord", "C4 E4 G4 C5").split()]  # Akkord beim Zerplatzen, passend zur Tonart
def tone(f, dur=0.9, vol=0.35, hold=None):
    if hold is not None:
        dur = hold + 0.3
    t = np.arange(int(sr * dur)) / sr
    env = np.exp(-t * 4.5) * np.minimum(1, t * 400)
    if WAVE == "pluck":
        s = sum(np.sin(2 * np.pi * f * k * t) / k * np.exp(-t * 2.5 * k) for k in range(1, 6))
    elif WAVE == "piano":
        s = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) * np.exp(-t * 4) + 0.25 * np.sin(6 * np.pi * f * t) * np.exp(-t * 7)
        env = np.exp(-t * 3.2) * np.minimum(1, t * 600)
    else:
        s = (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * f * 2.01 * t) * np.exp(-t * 3)
             + 0.2 * np.sin(2 * np.pi * f * 3.0 * t) * np.exp(-t * 6))
    if hold is not None:  # Ton klingt bis zum naechsten Aufprall, dann weich aus
        env = np.exp(-t * 1.9) * np.minimum(1, t * 250) * np.clip((dur - t) / 0.3, 0, 1)
    return s * env * vol
audio = np.zeros(int(sr * (vid_len + 2)))
def add(i, s):
    seg = s[: max(0, len(audio) - i)]; audio[i:i + len(seg)] += seg
hrng = random.Random(cfg["seed"] + 1000)
onsets = [ev[0] for ev in events if ev[1] == "note"]
ni = 0
for ev in events:
    i = int(ev[0] * sr)
    if ev[1] == "note" and HUMAN:
        ni += 1
        gap = (onsets[ni] if ni < len(onsets) else ev[0] + 1.8) - ev[0]
        i += int(hrng.uniform(0, 0.012) * sr)
        add(i, tone(ev[2], vol=0.35 * hrng.uniform(0.82, 1.0), hold=min(1.8, max(0.25, gap))))
    elif ev[1] == "note":
        add(i, tone(ev[2]))
    else:
        s = sum(tone(f, 1.4, 0.22) for f in CHORD)
        n = int(sr * 0.3); s[:n] += np.random.default_rng(0).standard_normal(n) * np.exp(-np.arange(n) / sr * 18) * 0.15
        add(i, s)
if escaped_at:
    for k, f in enumerate([2 * f for f in CHORD]):
        add(int((escaped_at + k * 0.09) * sr), tone(f, 1.5, 0.3))
audio = audio[: int(sr * vid_len)]
nf = int(sr * XF); audio[-nf:] *= np.linspace(1, 0, nf)
audio = audio / max(1e-9, np.abs(audio).max()) * 0.9
with wave.open(OUT + ".wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((audio * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", OUT + ".v.mp4", "-i", OUT + ".wav", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], check=True)
os.remove(OUT + ".v.mp4"); os.remove(OUT + ".wav")
print(json.dumps({"escaped_at": escaped_at, "len": vid_len, "notes": note_i}))
