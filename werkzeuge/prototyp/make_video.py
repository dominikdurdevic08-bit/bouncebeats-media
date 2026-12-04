import os, math, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1]
W, H, FPS = 1080, 1920, 30
SS = 2  # supersampling
DUR = float(__import__("os").environ.get("DUR","30"))

random.seed(int(__import__("os").environ.get("SEED","7")))
CX, CY = W / 2, H * 0.53
NR = int(os.environ.get("NR","14"))
radii = [110 + i * int(os.environ.get("STEP","27")) for i in range(NR)]
import os
GAP = math.radians(float(os.environ.get("GAPDEG","34")))
SEED=int(os.environ.get("SEED","7"))
COLORS = [(255, 70, 90), (60, 220, 130), (255, 210, 80), (90, 180, 255), (255, 255, 255)]

# Jingle Bells (public domain) in C5
N = dict(C=523.25, D=587.33, E=659.25, F=698.46, G=783.99)
MEL = "EEE EEE EGCDE FFFFFEEEEDDEDG EEE EEE EGCDE FFFFFEEEGGFDC".replace(" ", "")

rings = []
for i, r in enumerate(radii):
    rings.append(dict(r=r, ang=random.uniform(0, 2 * math.pi),
                      spd=(0.9 + 0.12 * i) * (1 if i % 2 else -1),
                      col=COLORS[i % len(COLORS)], alive=True))

ball = dict(x=CX, y=CY - 20, vx=230.0, vy=-80.0, r=22)
G = 1100.0
particles, events, flashes = [], [], []
note_i = 0
escaped_at = None
dt_sub = 1 / (FPS * 8)

def bell(freq, dur=0.9, sr=44100, vol=0.35):
    t = np.arange(int(sr * dur)) / sr
    env = np.exp(-t * 4.5) * np.minimum(1, t * 400)
    s = (np.sin(2 * np.pi * freq * t) + 0.45 * np.sin(2 * np.pi * freq * 2.01 * t) * np.exp(-t * 3)
         + 0.2 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t * 6))
    return s * env * vol

def step(t, dt):
    global note_i, escaped_at
    ball["vy"] += G * dt
    ball["x"] += ball["vx"] * dt
    ball["y"] += ball["vy"] * dt
    for rg in rings:
        rg["ang"] = (rg["ang"] + rg["spd"] * dt) % (2 * math.pi)
    inner = next((rg for rg in rings if rg["alive"]), None)
    if inner is None:
        return
    dx, dy = ball["x"] - CX, ball["y"] - CY
    d = math.hypot(dx, dy)
    if d + ball["r"] >= inner["r"]:
        a = math.atan2(dy, dx) % (2 * math.pi)
        rel = (a - inner["ang"]) % (2 * math.pi)
        if rel < GAP:  # through the gap
            if d - ball["r"] > inner["r"]:
                inner["alive"] = False
                k = rings.index(inner)
                events.append((t, "break", k))
                flashes.append([t, inner["col"]])
                for j in range(140):
                    th = random.uniform(0, 2 * math.pi)
                    if (th - inner["ang"]) % (2 * math.pi) < GAP:
                        continue
                    sp = random.uniform(150, 650)
                    particles.append([CX + inner["r"] * math.cos(th), CY + inner["r"] * math.sin(th),
                                      math.cos(th) * sp, math.sin(th) * sp - 200, t, inner["col"]])
                if all(not r["alive"] for r in rings):
                    escaped_at = t
            return
        nx, ny = dx / d, dy / d
        vn = ball["vx"] * nx + ball["vy"] * ny
        if vn > 0:
            ball["vx"] -= 2 * vn * nx
            ball["vy"] -= 2 * vn * ny
            sp = math.hypot(ball["vx"], ball["vy"])
            target = max(sp, 720)
            ball["vx"] *= target / sp; ball["vy"] *= target / sp
            # small tangential kick for chaos
            ball["vx"] += -ny * random.uniform(-90, 90); ball["vy"] += nx * random.uniform(-90, 90)
            ball["x"] = CX + nx * (inner["r"] - ball["r"] - 0.5)
            ball["y"] = CY + ny * (inner["r"] - ball["r"] - 0.5)
            events.append((t, "note", MEL[note_i % len(MEL)]))
            note_i += 1
            ball["r"] = min(34, ball["r"] + 0.15)

# fonts
FB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../fonts", "Inter-ExtraBold.otf")
if not os.path.exists(FB):
    FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
f_hook = ImageFont.truetype(FB, 74 * SS)
f_sub = ImageFont.truetype(FB, 46 * SS)
f_big = ImageFont.truetype(FB, 120 * SS)
f_cnt = ImageFont.truetype(FB, 56 * SS)

# snow
snow = [[random.uniform(0, W), random.uniform(0, H), random.uniform(1.5, 4.5), random.uniform(30, 90)] for _ in range(160)]

def text_c(d, y, s, font, fill=(255, 255, 255), stroke=8):
    w = d.textlength(s, font=font)
    d.text(((W * SS - w) / 2, y * SS), s, font=font, fill=fill, stroke_width=stroke * SS // 2 * 2, stroke_fill=(0, 0, 0))

# background gradient
bg = np.zeros((H, W, 3), np.uint8)
yy = np.linspace(0, 1, H)[:, None]
bg[..., 0] = (10 + 20 * yy).astype(np.uint8)
bg[..., 1] = (14 + 10 * yy).astype(np.uint8)
bg[..., 2] = (40 + 30 * yy).astype(np.uint8)
BG = Image.fromarray(bg)

ff = None if os.environ.get("SIMONLY") else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                       "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                       "-crf", "18", "-preset", "medium", OUT + ".v.mp4"], stdin=subprocess.PIPE)

total = int(DUR * FPS)
t = 0.0
end_t = None
for fi in range(total):
    ft = fi / FPS
    if escaped_at is None:
        for _ in range(8):
            step(t, dt_sub); t += dt_sub
    else:
        for _ in range(8):
            ball["vy"] += G * dt_sub; ball["x"] += ball["vx"] * dt_sub; ball["y"] += ball["vy"] * dt_sub; t += dt_sub
    if os.environ.get("SIMONLY"):
        if escaped_at: break
        continue
    # snow update
    for s in snow:
        s[1] += s[3] / FPS; s[0] += math.sin(ft + s[1] * 0.01) * 0.4
        if s[1] > H: s[1] = -5; s[0] = random.uniform(0, W)

    glow = Image.new("RGB", (W // 4, H // 4))
    gd = ImageDraw.Draw(glow)
    img = Image.new("RGB", (W * SS, H * SS))
    img.paste(BG.resize((W * SS, H * SS)))
    d = ImageDraw.Draw(img)
    for s in snow:
        r = s[2] * SS
        d.ellipse([s[0] * SS - r, s[1] * SS - r, s[0] * SS + r, s[1] * SS + r], fill=(200, 210, 240))
    for rg in rings:
        if not rg["alive"]: continue
        start = math.degrees(rg["ang"] + GAP); end = math.degrees(rg["ang"] + 2 * math.pi)
        R = rg["r"] * SS
        box = [CX * SS - R, CY * SS - R, CX * SS + R, CY * SS + R]
        d.arc(box, start, end, fill=rg["col"], width=9 * SS)
        R4 = rg["r"] / 4
        gd.arc([CX / 4 - R4, CY / 4 - R4, CX / 4 + R4, CY / 4 + R4], start, end, fill=rg["col"], width=4)
    # particles
    alive_p = []
    for p in particles:
        age = ft - p[4]
        if age < 0 or age > 1.6: continue
        x = p[0] + p[2] * age; y = p[1] + p[3] * age + 0.5 * G * age * age
        a = 1 - age / 1.6
        c = tuple(int(v * a) for v in p[5])
        r = 6 * SS
        d.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=c)
        alive_p.append(p)
    particles = alive_p
    # ball (snowball)
    bx, by, br = ball["x"], ball["y"], ball["r"]
    if -100 < by < H + 100:
        gd.ellipse([bx / 4 - br / 2, by / 4 - br / 2, bx / 4 + br / 2, by / 4 + br / 2], fill=(255, 255, 255))
        d.ellipse([(bx - br) * SS, (by - br) * SS, (bx + br) * SS, (by + br) * SS], fill=(255, 255, 255))
        d.ellipse([(bx - br * 0.45) * SS, (by - br * 0.55) * SS, (bx - br * 0.05) * SS, (by - br * 0.15) * SS], fill=(210, 230, 255))
    # UI text
    remaining = sum(r["alive"] for r in rings)
    text_c(d, 150, "Jeder Aufprall = 1 Ton", f_hook)
    text_c(d, 245, "Erkennst du das Lied?", f_sub, fill=(255, 210, 80))
    text_c(d, 1650, f"Ringe übrig: {remaining}", f_cnt, fill=(255, 255, 255))
    if escaped_at is not None and ft > escaped_at:
        k = min(1, (ft - escaped_at) / 0.35)
        f_e = ImageFont.truetype(FB, int(120 * SS * (0.6 + 0.4 * k)))
        text_c(d, 820, "FREI!", f_e, fill=(60, 220, 130), stroke=12)
        if ft > escaped_at + 1.2:
            text_c(d, 1000, "Schreib den Song", f_sub)
            text_c(d, 1065, "in die Kommentare", f_sub)
    frame = img.resize((W, H), Image.LANCZOS)
    g = glow.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)
    frame = Image.fromarray(np.clip(np.asarray(frame, np.int16) + (np.asarray(g, np.int16) * 0.9).astype(np.int16), 0, 255).astype(np.uint8))
    # flash
    for fl in flashes:
        age = ft - fl[0]
        if 0 <= age < 0.25:
            a = 0.25 * (1 - age / 0.25)
            arr = np.asarray(frame, np.float32)
            frame = Image.fromarray(np.clip(arr * (1 - a) + np.array(fl[1]) * a, 0, 255).astype(np.uint8))
    ff.stdin.write(frame.tobytes())
    if escaped_at is not None and end_t is None:
        end_t = escaped_at + 3.5
    if end_t and ft >= end_t:
        break
if ff: ff.stdin.close(); ff.wait()
if os.environ.get("SIMONLY"):
    print(escaped_at, note_i, [round(e[0],1) for e in events if e[1]=="break"]); sys.exit()
vid_len = (fi + 1) / FPS
print("escaped_at", escaped_at, "len", vid_len, "notes", note_i, file=sys.stderr)

# audio
sr = 44100
audio = np.zeros(int(sr * (vid_len + 1)))
for (et, kind, val) in events:
    if kind == "note":
        s = bell(N[val])
    else:
        s = sum(bell(f, 1.4, vol=0.22) for f in (261.63, 329.63, 392.0, 523.25))
        noise = np.random.randn(int(sr * 0.3)) * np.exp(-np.arange(int(sr * 0.3)) / sr * 18) * 0.15
        s[:len(noise)] += noise
    i = int(et * sr)
    seg = s[: max(0, len(audio) - i)]
    audio[i:i + len(seg)] += seg
if escaped_at:
    i = int(escaped_at * sr)
    for k, f in enumerate([523.25, 659.25, 783.99, 1046.5]):
        s = bell(f, 1.5, vol=0.3); j = i + int(k * 0.09 * sr)
        seg = s[: max(0, len(audio) - j)]; audio[j:j + len(seg)] += seg
audio = audio / max(1e-9, np.abs(audio).max()) * 0.9
pcm = (audio * 32767).astype(np.int16)
with wave.open(OUT + ".wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", OUT + ".v.mp4", "-i", OUT + ".wav", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], check=True)
