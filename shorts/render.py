import math, os, random, subprocess, wave, zlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import render3d, voice

W, H, FPS = 1080, 1920, 30
FPS_3D = 24  # keeps 3D render time reasonable on a CI runner
INK, WHITE, YELLOW, GREEN, RED = (30, 24, 40), (255, 255, 255), (255, 208, 40), (46, 170, 90), (214, 62, 62)
SKIES = [((110, 190, 255), (210, 238, 255)), ((255, 160, 110), (255, 226, 180)),
         ((120, 110, 220), (215, 200, 255)), ((60, 180, 170), (200, 245, 225))]
FONTS = {"en": ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
         "te": ["/usr/share/fonts/truetype/noto/NotoSansTelugu-Bold.ttf"]}

def find_font(lang):
    import os
    for p in [os.getenv("FONT_PATH", "")] + FONTS[lang]:
        if p and Path(p).exists():
            return p
    raise FileNotFoundError(f"no font for {lang}; install fonts-noto-core or set FONT_PATH")

def ease(x):
    """ease-out-back: overshoots slightly, used for every pop-in."""
    x = min(max(x, 0.0), 1.0) - 1
    return 1 + 2.7 * x ** 3 + 1.7 * x ** 2

def group(words, size):
    """Caption lines of up to `size` words that never run across a pause."""
    out = []
    for w in words:
        if out and len(out[-1]) < size and w[1] - out[-1][-1][2] < 0.2:
            out[-1].append(w)
        else:
            out.append([w])
    return out

class Scene:
    def __init__(self, ep, segs, words):
        self.ep, self.segs, self.words = ep, segs, words
        self.font_path, self.cache = find_font(ep["lang"]), {}
        top, bot = SKIES[zlib.crc32(ep["subject"].encode()) % len(SKIES)]
        k = np.linspace(0, 1, H)[:, None]
        col = (np.array(top) * (1 - k) + np.array(bot) * k).astype(np.uint8)
        self.bg = Image.fromarray(np.repeat(col[:, None, :], W, 1))
        ImageDraw.Draw(self.bg).rectangle([0, 1180, W, H], fill=(196, 150, 100))
        self.chunks = group(words, 4)

    def font(self, size):
        if size not in self.cache:
            self.cache[size] = ImageFont.truetype(self.font_path, size)
        return self.cache[size]

    def text(self, d, xy, s, size, fill=WHITE, maxw=960, stroke=6):
        while size > 24 and d.textlength(s, font=self.font(size)) > maxw:
            size -= 4
        d.text(xy, s, font=self.font(size), fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=INK)

    def prop(self, d, x, t):
        kind, o = self.ep["prop"], 8
        def box(a, b, c, e, fill, r=20):
            d.rounded_rectangle([x + a, b, x + c, e], r, fill=fill, outline=INK, width=o)
        def dot(a, b, r, fill):
            d.ellipse([x + a - r, b - r, x + a + r, b + r], fill=fill, outline=INK, width=o)
        ly = 780
        if kind == "train":
            box(-380, 620, 380, 960, (40, 80, 170), 40)
            for i in range(4):
                box(-330 + i * 175, 665, -200 + i * 175, 760, (190, 230, 255))
            for i in (-260, -130, 130, 260):
                dot(i, 975, 55, (70, 70, 80))
            ly = 870
        elif kind == "milestone":
            box(-180, 640, 180, 1080, WHITE, 40)
            box(-180, 600, 180, 760, YELLOW, 80)
            ly = 900
        elif kind == "station":
            box(-290, 940, -250, 1100, (90, 90, 100)); box(250, 940, 290, 1100, (90, 90, 100))
            box(-400, 660, 400, 950, YELLOW)
            ly = 805
        elif kind == "track":
            for i in range(7):
                box(-330, 700 + i * 65, 330, 725 + i * 65, (130, 85, 50), 6)
            for i in (-200, 180):
                box(i, 660, i + 30, 1140, (170, 175, 185), 8)
            random.seed(3)
            for _ in range(60):
                dot(random.randint(-380, 380), random.randint(1090, 1150), random.randint(10, 22), (140, 140, 145))
            ly = 630
        elif kind == "road":
            d.polygon([(x - 90, 640), (x + 90, 640), (x + 420, 1150), (x - 420, 1150)], fill=(70, 70, 80), outline=INK)
            for i in range(4):
                y = 680 + (i * 120 + t * 160) % 440
                box(-12, y, 12, y + 55, YELLOW, 4)
            ly = 600
        elif kind == "building":
            box(-260, 660, 260, 1120, (225, 190, 150), 8)
            d.polygon([(x - 310, 670), (x, 520), (x + 310, 670)], fill=RED, outline=INK)
            for i in range(3):
                for j in range(3):
                    box(-200 + i * 150, 740 + j * 110, -100 + i * 150, 810 + j * 110, (190, 230, 255), 6)
            ly = 700
        else:
            dot(0, 850, 250, WHITE); dot(0, 850, 190, (255, 232, 140))
            ly = 850
        self.text(d, (x, ly), self.ep["prop_label"], 70, maxw=330 if kind == "milestone" else 620)

    def detective(self, d, t, mood, talking):
        x, y = 190, 1350 + 8 * math.sin(t * 3) - (50 * abs(math.sin(t * 8)) if mood == "happy" else 0)
        def oval(a, b, c, e, fill):
            d.ellipse([x + a, y + b, x + c, y + e], fill=fill, outline=INK, width=8)
        d.rounded_rectangle([x - 100, y + 40, x + 100, y + 330], 60, fill=(150, 100, 60), outline=INK, width=8)
        oval(-125, -190, 125, 60, (255, 205, 160))
        d.pieslice([x - 135, y - 240, x + 135, y - 60], 180, 360, fill=(100, 65, 40), outline=INK, width=8)
        d.rounded_rectangle([x - 165, y - 158, x + 165, y - 130], 14, fill=(100, 65, 40), outline=INK, width=6)
        blink = (t % 3.1) < 0.12
        for ex in (-50, 50):
            if blink:
                d.line([x + ex - 22, y - 80, x + ex + 22, y - 80], fill=INK, width=8)
            else:
                oval(ex - 27, -110, ex + 27, -55, WHITE)
                oval(ex - 10, -96 - (10 if mood == "think" else 0), ex + 10, -74 - (10 if mood == "think" else 0), INK)
        if talking and int(t * 9) % 2:
            oval(-30, -30, 30, 25, (120, 30, 40))
        else:
            d.arc([x - 45, y - 45, x + 45, y + 15], 20, 160, fill=INK, width=8)
        gx, gy = x + 175, y + 90 + 25 * math.sin(t * 2.2)
        d.line([gx - 45, gy + 55, gx - 85, gy + 105], fill=INK, width=24)
        d.ellipse([gx - 62, gy - 62, gx + 62, gy + 62], outline=INK, width=16)

    def frame(self, t):
        img = self.bg.copy()
        d = ImageDraw.Draw(img)
        (_, hend, _), (gs, gend, gpause), (rs, rend, _) = self.segs["hook"], self.segs["guess"], self.segs["reveal"]
        for i in range(3):  # drifting clouds
            cx = (i * 430 + t * (18 + 6 * i)) % (W + 400) - 200
            for dx, r in ((-60, 45), (0, 65), (65, 45)):
                d.ellipse([cx + dx - r, 390 + i * 50 - r, cx + dx + r, 390 + i * 50 + r], fill=(255, 255, 255))
        self.prop(d, 540 - (1 - ease(t / 0.7)) * 900, t)
        self.text(d, (540, 200 + 6 * math.sin(t * 2)), self.ep["header"], 90, YELLOW, stroke=10)
        if gs <= t:  # option cards
            for i, opt in enumerate(self.ep["options"]):
                p = ease((t - gs - i * (gend - gs) / 4) / 0.35)
                if p <= 0:
                    continue
                right = i == self.ep["answer_index"]
                fill = WHITE if t < rs else (GREEN if right else (150, 150, 155))
                cx, cy = 690 + (1 - p) * 700, 1220 + i * 115
                grow = 14 * abs(math.sin((t - rs) * 6)) if right and rs <= t < rs + 1.5 else 0
                d.rounded_rectangle([cx - 320 - grow, cy - 48 - grow, cx + 320 + grow, cy + 48 + grow], 30, fill=fill, outline=INK, width=8)
                self.text(d, (cx, cy), f"{'ABC'[i]}. {opt}", 52, INK if t < rs else WHITE, 590, 0)
        mood = "think" if gend <= t < gpause else "happy" if rs <= t < rs + 2 else "normal"
        self.detective(d, t, mood, any(s <= t <= e for _, s, e in self.words))
        if mood == "think":
            left = gpause - t
            d.ellipse([440, 440, 640, 640], fill=WHITE, outline=INK, width=8)
            d.arc([455, 455, 625, 625], -90, -90 + 360 * left / (gpause - gend), fill=RED, width=22)
            self.text(d, (540, 540), str(math.ceil(left)), 90, INK, stroke=0)
        if rs <= t < rs + 1.6:  # confetti
            random.seed(7)
            for _ in range(90):
                a, v, k = random.uniform(0, 6.28), random.uniform(200, 900), t - rs
                px, py = 540 + math.cos(a) * v * k, 800 + math.sin(a) * v * k + 700 * k * k
                d.rectangle([px, py, px + 18, py + 28], fill=random.choice([YELLOW, GREEN, RED, WHITE]))
        self.captions(d, t)
        return img

    def captions(self, d, t):
        for n, chunk in enumerate(self.chunks):
            nxt = self.chunks[n + 1][0][1] if n + 1 < len(self.chunks) else chunk[-1][2] + 0.5
            if not (chunk[0][1] <= t < min(nxt, chunk[-1][2] + 0.6)):
                continue
            size = 68
            while size > 30 and sum(d.textlength(w + " ", font=self.font(size)) for w, _, _ in chunk) > 960:
                size -= 4
            widths = [d.textlength(w + " ", font=self.font(size)) for w, _, _ in chunk]
            x = 540 - sum(widths) / 2
            for (w, s, _), wd in zip(chunk, widths):
                nxt_word = t >= s
                d.text((x, 1620), w, font=self.font(size), fill=YELLOW if nxt_word else WHITE,
                       anchor="lm", stroke_width=8, stroke_fill=INK)
                x += wd

def srt(words):
    def ts(s):
        ms = int(round(s * 1000))
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    chunks = group(words, 6)
    return "".join(f"{i}\n{ts(c[0][1])} --> {ts(c[-1][2])}\n{' '.join(w for w, _, _ in c)}\n\n" for i, c in enumerate(chunks, 1))

def encode(out, duration, input_args, frames, fps=FPS):
    mp4 = out / "video.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", *input_args, "-r", str(fps), "-i", "pipe:0",
                           "-i", str(out / "audio.wav"), "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                           "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5", "-c:a", "aac", "-ar", "48000",
                           "-shortest", "-movflags", "+faststart", str(mp4)], stdin=subprocess.PIPE)
    for i in range(int(duration * fps)):
        ff.stdin.write(frames(i / fps))
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError("ffmpeg failed")
    return mp4

def video_3d(ep, segs, words, out, duration):
    with render3d.open_scene(ep, segs, group(words, 4), words) as frame:
        mp4 = encode(out, duration, ["-f", "image2pipe", "-c:v", "mjpeg"], frame, FPS_3D)
        render3d.as_image(frame(min(1.5, duration))).save(out / "thumbnail.jpg", quality=90)
    return mp4

def video_2d(ep, segs, words, out, duration):
    scene = Scene(ep, segs, words)
    mp4 = encode(out, duration, ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}"],
                 lambda t: scene.frame(t).tobytes())
    scene.frame(min(1.0, duration)).save(out / "thumbnail.jpg", quality=90)
    return mp4

def render(ep, speak, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    audio, segs, words = voice.narrate(ep, speak)
    duration = len(audio) / voice.SR
    if not 15 <= duration <= 59:
        raise ValueError(f"duration {duration:.1f}s is outside 15-59s")
    with wave.open(str(out / "audio.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(voice.SR)
        w.writeframes((voice.mix(audio, segs) * 32767).astype(np.int16).tobytes())
    if os.getenv("RENDER_STYLE") == "2d":
        mp4 = video_2d(ep, segs, words, out, duration)
    else:
        try:
            mp4 = video_3d(ep, segs, words, out, duration)
        except Exception as e:  # a browser problem should not cost the day's video
            if os.getenv("RENDER_STRICT"):
                raise
            print(f"[render] 3D failed, using 2D: {e}")
            mp4 = video_2d(ep, segs, words, out, duration)
    (out / "captions.srt").write_text(srt(words), encoding="utf-8")
    return [mp4, out / "thumbnail.jpg", out / "captions.srt"], duration
