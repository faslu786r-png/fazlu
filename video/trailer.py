"""Render the 30-second Fazlu channel trailer (1920x1080, 30 fps) to video/fazlu-trailer.mp4.

Each scene is drawn with Pillow, piped into ffmpeg as its own MP4, the scenes are
joined with the concat demuxer, and a music bed made with numpy is added.
Usage:
  python video/trailer.py                 # full render
  python video/trailer.py --frame 12.5    # save one frame (seconds) as PNG
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1920, 1080, 30
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "fazlu-trailer.mp4")
WORK = os.path.join(HERE, ".trailer-build")

BG = (13, 13, 15)
PANEL = (24, 24, 29)
RED = (255, 59, 48)
AMBER = (255, 179, 71)
TEXT = (242, 239, 233)
MUTED = (161, 157, 150)

BOLD = os.path.join(HERE, "fonts", "Poppins-Bold.ttf")
MED = os.path.join(HERE, "fonts", "Poppins-Medium.ttf")


def font(path, size, _cache={}):
    key = (path, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(path, size)
    return _cache[key]


# ---------- easing ----------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def prog(t, s, e):
    return clamp((t - s) / (e - s))


def ease_out(x):
    return 1 - (1 - x) ** 3


def ease_in(x):
    return x ** 3


def ease_back(x):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


# ---------- shared drawing ----------
def make_glow(cx, cy, rx, ry, alpha):
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=RED + (alpha,))
    return g.filter(ImageFilter.GaussianBlur(170))


GLOW_C = make_glow(W // 2, H // 2, 640, 430, 70)
GLOW_R = make_glow(int(W * 0.72), H // 2, 520, 420, 60)


def base(t, glow, strength=1.0):
    img = Image.new("RGBA", (W, H), BG + (255,))
    k = strength * (0.85 + 0.15 * math.sin(t * 2.0))
    g = glow.copy()
    g.putalpha(g.getchannel("A").point(lambda a: int(a * k)))
    img.alpha_composite(g)
    return img


def text(img, xy, s, f, color, alpha=1.0, anchor="mm", dx=0, dy=0):
    if alpha <= 0:
        return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((xy[0] + dx, xy[1] + dy), s, font=f,
                               fill=color + (int(255 * clamp(alpha)),), anchor=anchor)
    img.alpha_composite(layer)


def fade_black(img, a):
    if a > 0:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * clamp(a)))))


def play_ring(size, color=RED):
    s = max(2, int(size))
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, s - 1, s - 1), outline=color, width=max(2, int(s * 0.07)))
    d.polygon([(s * 0.41, s * 0.31), (s * 0.41, s * 0.69), (s * 0.71, s * 0.50)], fill=color)
    return im


def logo(img, cx, cy, scale, t_icon, t_name, t_dot):
    """Play ring + 'Fazlu' + red dot, centred on (cx, cy)."""
    tf = font(BOLD, int(200 * scale))
    icon = int(170 * scale)
    gap = int(52 * scale)
    tw = tf.getbbox("Fazlu")[2]
    dot = int(23 * scale)
    gw = icon + gap + tw + int(16 * scale) + dot * 2
    gx = cx - gw // 2
    p = prog(t_icon, 0, 0.55)
    if p > 0:
        ic = play_ring(icon * ease_back(p))
        img.alpha_composite(ic, (gx + (icon - ic.width) // 2, cy - ic.height // 2))
    p = ease_out(prog(t_name, 0, 0.7))
    text(img, (gx + icon + gap, cy), "Fazlu", tf, TEXT, p, anchor="lm", dx=-int(70 * (1 - p)))
    p = prog(t_dot, 0, 0.35)
    if p > 0:
        r = dot * ease_back(p)
        x = gx + icon + gap + tw + int(16 * scale) + dot
        y = cy + int(55 * scale)
        ImageDraw.Draw(img).ellipse((x - r, y - r, x + r, y + r), fill=RED)


def pill(img, cx, cy, w, h, label, s, color=RED, fg=(255, 255, 255), play=False, fsize=44):
    if s <= 0:
        return
    bw, bh = int(w * s), int(h * s)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((cx - bw // 2, cy - bh // 2, cx + bw // 2, cy + bh // 2), radius=bh // 2, fill=color)
    if s > 0.75:
        f = font(BOLD, fsize)
        if play:
            tw = f.getbbox(label)[2]
            tri = int(fsize * 0.5)
            tx = cx - (tw + tri + 22) // 2
            d.polygon([(tx, cy - tri * 0.6), (tx, cy + tri * 0.6), (tx + tri, cy)], fill=fg)
            d.text((tx + tri + 22, cy), label, font=f, fill=fg, anchor="lm")
        else:
            d.text((cx, cy), label, font=f, fill=fg, anchor="mm")


# ---------- icons for the topic cards ----------
def icon_chat(s):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((s * 0.06, s * 0.14, s * 0.94, s * 0.72), radius=int(s * 0.14), fill=RED)
    d.polygon([(s * 0.24, s * 0.70), (s * 0.24, s * 0.90), (s * 0.44, s * 0.70)], fill=RED)
    for i in range(3):
        x = s * (0.32 + i * 0.18)
        r = s * 0.055
        d.ellipse((x - r, s * 0.43 - r, x + r, s * 0.43 + r), fill=(255, 255, 255))
    return im


def icon_phone(s):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((s * 0.26, s * 0.04, s * 0.74, s * 0.96), radius=int(s * 0.09), outline=RED, width=int(s * 0.06))
    d.rounded_rectangle((s * 0.43, s * 0.10, s * 0.57, s * 0.13), radius=4, fill=RED)
    r = s * 0.09
    d.ellipse((s * 0.5 - r, s * 0.5 - r, s * 0.5 + r, s * 0.5 + r), fill=RED)
    d.text((s * 0.5, s * 0.74), "REC", font=font(BOLD, int(s * 0.1)), fill=RED, anchor="mm")
    return im


def icon_bolt(s):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(0.58, 0.04), (0.22, 0.56), (0.47, 0.56), (0.38, 0.96), (0.78, 0.40), (0.53, 0.40), (0.62, 0.04)]
    d.polygon([(x * s, y * s) for x, y in pts], fill=AMBER)
    return im


# ---------- scenes (each gets local time t, duration d) ----------
def scene_hook(t, d):
    img = base(t, GLOW_C, ease_out(prog(t, 0, 1.0)))
    f1, f2 = font(BOLD, 86), font(BOLD, 100)
    p1 = ease_out(prog(t, 0.2, 0.9))
    text(img, (W // 2, H // 2 - 90), "AI-ne kurichu ellaarum parayunnu.", f1, TEXT, p1, dy=int(30 * (1 - p1)))
    p2 = ease_out(prog(t, 1.5, 2.2))
    text(img, (W // 2, H // 2 + 70), "Pakshe engane upayogikkum?", f2, RED, p2, dy=int(30 * (1 - p2)))
    fade_black(img, ease_in(prog(t, d - 0.4, d)))
    return img


def scene_intro(t, d):
    img = base(t, GLOW_C)
    fade_black(img, 1 - ease_out(prog(t, 0, 0.35)))
    logo(img, W // 2, int(H * 0.42), 1.0, t - 0.2, t - 0.5, t - 1.2)
    p = ease_out(prog(t, 1.6, 2.3))
    text(img, (W // 2, int(H * 0.64)), "AI-um mobile video-um, Malayalathil.", font(MED, 62), MUTED, p, dy=int(24 * (1 - p)))
    p = ease_out(prog(t, 1.4, 2.1))
    if p > 0:
        half = int(470 * p)
        ImageDraw.Draw(img).rounded_rectangle((W // 2 - half, int(H * 0.56), W // 2 + half, int(H * 0.56) + 6), radius=3, fill=RED)
    fade_black(img, ease_in(prog(t, d - 0.4, d)))
    return img


CARDS = [
    (icon_chat, "AI tools, step by step", "Claude, ChatGPT, Gemini — daily life-il"),
    (icon_phone, "Mobile video making", "Phone-il shoot, edit, reels & shorts"),
    (icon_bolt, "AI updates", "Puthiya maattangal, Malayalathil, chuzhukki"),
]


def scene_card(i):
    icon_fn, title, sub = CARDS[i]
    icon_img = icon_fn(300)

    def draw(t, d):
        img = base(t, GLOW_R)
        enter = ease_out(prog(t, 0, 0.6))
        leave = ease_in(prog(t, d - 0.5, d))
        shift = int(260 * (1 - enter)) - int(260 * leave)
        a = enter * (1 - leave)
        # card panel
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        x0, y0, x1, y1 = 130 + shift, 250, W - 130 + shift, H - 250
        ld.rounded_rectangle((x0, y0, x1, y1), radius=44, fill=PANEL + (int(235 * a),), outline=(44, 44, 52, int(255 * a)), width=2)
        img.alpha_composite(layer)
        # icon
        if a > 0:
            ic = icon_img.copy()
            ic.putalpha(ic.getchannel("A").point(lambda v: int(v * a)))
            img.alpha_composite(ic, (x0 + 110, (y0 + y1) // 2 - 150))
        # counter, title, subtitle
        text(img, (x0 + 500, (y0 + y1) // 2 - 120), f"{i + 1} / 3", font(MED, 40), AMBER, a, anchor="lm")
        pt = ease_out(prog(t, 0.25, 0.85)) * (1 - leave)
        text(img, (x0 + 500, (y0 + y1) // 2 - 20), title, font(BOLD, 92), TEXT, pt, anchor="lm", dx=shift + int(40 * (1 - pt)) - shift)
        ps = ease_out(prog(t, 0.6, 1.2)) * (1 - leave)
        text(img, (x0 + 500, (y0 + y1) // 2 + 85), sub, font(MED, 42), MUTED, ps, anchor="lm")
        if i == 0:
            fade_black(img, 1 - ease_out(prog(t, 0, 0.3)))
        return img

    return draw


def scene_schedule(t, d):
    img = base(t, GLOW_C)
    p = ease_out(prog(t, 0.1, 0.7))
    text(img, (W // 2, int(H * 0.36)), "Aazhchayil 2 puthiya videos", font(BOLD, 110), TEXT, p, dy=int(30 * (1 - p)))
    pill(img, W // 2 - 260, int(H * 0.6), 420, 120, "Video 1", ease_back(prog(t, 0.9, 1.35)), color=PANEL, fg=TEXT, fsize=52)
    pill(img, W // 2 + 260, int(H * 0.6), 420, 120, "Video 2", ease_back(prog(t, 1.3, 1.75)), color=RED, fsize=52)
    p = ease_out(prog(t, 2.0, 2.6))
    text(img, (W // 2, int(H * 0.76)), "Ellaam phone-il undaakkunnathu", font(MED, 50), MUTED, p)
    fade_black(img, ease_in(prog(t, d - 0.4, d)))
    return img


def scene_end(t, d):
    img = base(t, GLOW_C)
    fade_black(img, 1 - ease_out(prog(t, 0, 0.35)))
    logo(img, W // 2, int(H * 0.34), 0.85, t - 0.1, t - 0.3, t - 0.8)
    p = ease_out(prog(t, 1.0, 1.6))
    text(img, (W // 2, int(H * 0.56)), "Subscribe cheyyu, bell icon-um amarthu!", font(BOLD, 70), TEXT, p, dy=int(24 * (1 - p)))
    pulse = 1 + 0.04 * math.sin(max(0, t - 2.2) * 6) if t > 2.2 else 1
    pill(img, W // 2, int(H * 0.75), 520, 120, "Subscribe", ease_back(prog(t, 1.6, 2.1)) * pulse, play=True, fsize=54)
    fade_black(img, ease_in(prog(t, d - 0.8, d)))
    return img


SCENES = [
    ("hook", 4.5, scene_hook),
    ("intro", 4.5, scene_intro),
    ("card1", 4.0, scene_card(0)),
    ("card2", 4.0, scene_card(1)),
    ("card3", 4.0, scene_card(2)),
    ("schedule", 4.0, scene_schedule),
    ("end", 5.0, scene_end),
]
TOTAL = sum(d for _, d, _ in SCENES)  # 30.0


def frame_at(T):
    start = 0.0
    for _, d, fn in SCENES:
        if T < start + d or fn is SCENES[-1][2]:
            return fn(T - start, d).convert("RGB")
        start += d


# ---------- music bed ----------
def music(path):
    sr = 48000
    n = int(TOTAL * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)
    bpm = 96
    beat = 60 / bpm
    # A minor - F - C - G, one chord per bar (4 beats)
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [196.0, 261.63, 329.63], [196.0, 246.94, 293.66]]
    bar = 4 * beat
    for b in range(int(TOTAL / bar) + 1):
        s0 = b * bar
        ch = chords[b % 4]
        i0, i1 = int(s0 * sr), min(n, int((s0 + bar) * sr))
        if i0 >= n:
            break
        tt = t[i0:i1] - s0
        env = np.minimum(tt / 0.4, 1) * np.minimum((bar - tt) / 0.4, 1)
        for f in ch:  # soft pad
            out[i0:i1] += 0.05 * env * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt))
        for k in range(8):  # plucked arpeggio, eighth notes
            ps = s0 + k * beat / 2
            j0 = int(ps * sr)
            if j0 >= n:
                break
            j1 = min(n, j0 + int(0.6 * sr))
            pt = t[j0:j1] - ps
            f = ch[k % 3] * 2
            out[j0:j1] += 0.06 * np.exp(-6 * pt) * (np.sin(2 * np.pi * f * pt) + 0.4 * np.sin(2 * np.pi * 2 * f * pt))
        for k in range(4):  # soft kick on each beat
            ks = s0 + k * beat
            j0 = int(ks * sr)
            if j0 >= n:
                break
            j1 = min(n, j0 + int(0.25 * sr))
            kt = t[j0:j1] - ks
            out[j0:j1] += 0.22 * np.exp(-18 * kt) * np.sin(2 * np.pi * (55 + 90 * np.exp(-30 * kt)) * kt)
    # whoosh at each scene change
    rng = np.random.default_rng(7)
    start = 0.0
    for _, d, _ in SCENES[:-1]:
        start += d
        j0, j1 = int((start - 0.35) * sr), int((start + 0.25) * sr)
        wt = np.linspace(0, 1, j1 - j0)
        noise = np.convolve(rng.standard_normal(j1 - j0), np.ones(24) / 24, mode="same")
        out[j0:j1] += 0.12 * noise * np.sin(np.pi * wt) ** 2
    # fade in/out and normalise to about -3 dB
    out *= np.minimum(t / 0.5, 1) * np.minimum((TOTAL - t) / 1.5, 1)
    out = out / np.max(np.abs(out)) * 0.7
    st = (np.stack([out, out], axis=1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(st.tobytes())


ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS)]


def render():
    os.makedirs(WORK, exist_ok=True)
    parts = []
    for name, d, fn in SCENES:
        final = os.path.join(WORK, f"{name}.mp4")
        tmp = os.path.join(WORK, f"{name}.tmp.mp4")
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + ENC + [tmp], stdin=subprocess.PIPE)
        for i in range(int(round(d * FPS))):
            p.stdin.write(fn(i / FPS, d).convert("RGB").tobytes())
        p.stdin.close()
        if p.wait() != 0:
            sys.exit(f"scene {name} failed")
        os.replace(tmp, final)
        parts.append(final)
        print("scene", name, "done")
    lst = os.path.join(WORK, "list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{x}'\n" for x in parts)
    joined = os.path.join(WORK, "joined.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined], check=True)
    wav = os.path.join(WORK, "music.wav")
    music(wav)
    tmp = OUT.replace(".mp4", ".tmp.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", joined, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", tmp], check=True)
    os.replace(tmp, OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--frame":
        T = float(sys.argv[2])
        frame_at(T).save(os.path.join(HERE, f"trailer-{T:.1f}.png"))
    else:
        render()
