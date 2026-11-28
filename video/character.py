"""Render the 'Fazlu character intro' animation for Shorts/Reels (1080x1920, 30 fps, 26 s)
to video/fazlu-character-short.mp4.

A cartoon character is drawn with Pillow shapes (2x supersampled for smooth edges),
each scene is piped into ffmpeg as its own MP4, scenes are joined with the concat
demuxer, and a music bed made with numpy is added.
Usage:
  python video/character.py               # full render
  python video/character.py --frame 7.5   # save one frame (seconds) as PNG
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "fazlu-character-short.mp4")
WORK = os.path.join(HERE, ".character-build")

RED = (255, 59, 48)
DARK = (22, 20, 24)
WHITE = (255, 255, 255)
CREAM = (255, 247, 236)
SKIN = (196, 137, 98)
SKIN_SH = (172, 114, 80)
HAIR = (34, 26, 24)
PANTS = (44, 52, 74)
SHOE = (30, 30, 34)
PHONE = (28, 28, 32)
AMBER = (255, 179, 71)

BOLD = os.path.join(HERE, "fonts", "Poppins-Bold.ttf")
MED = os.path.join(HERE, "fonts", "Poppins-Medium.ttf")


def font(path, size, _c={}):
    if (path, size) not in _c:
        _c[(path, size)] = ImageFont.truetype(path, size)
    return _c[(path, size)]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def prog(t, s, e):
    return clamp((t - s) / (e - s))


def ease_out(x):
    return 1 - (1 - x) ** 3


def ease_in(x):
    return x ** 3


def ease_io(x):
    return 3 * x * x - 2 * x * x * x


def ease_back(x):
    return 1 + 2.70158 * (x - 1) ** 3 + 1.70158 * (x - 1) ** 2


# ---------------- background ----------------
def make_city():
    img = Image.new("RGBA", (W, H))
    top, bot = np.array([255, 176, 120]), np.array([255, 232, 205])
    grad = np.linspace(0, 1, H)[:, None]
    col = (top * (1 - grad) + bot * grad).astype(np.uint8)
    img = Image.fromarray(np.repeat(col[:, None, :], W, axis=1)).convert("RGBA")
    d = ImageDraw.Draw(img)
    # sun
    sun = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sun).ellipse((640, 330, 940, 630), fill=(255, 236, 170, 255))
    img.alpha_composite(sun.filter(ImageFilter.GaussianBlur(2)))
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse((560, 250, 1020, 710), fill=(255, 240, 190, 90))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(50)))
    # far skyline
    far = (238, 172, 132)
    for x, w, h in [(-20, 150, 520), (120, 110, 640), (220, 160, 470), (370, 90, 760), (450, 170, 560),
                    (610, 120, 690), (720, 180, 500), (890, 120, 610), (1000, 120, 450)]:
        d.rectangle((x, 1500 - h, x + w, 1500), fill=far)
    d.polygon([(405, 1500 - 760), (415, 1500 - 880), (425, 1500 - 760)], fill=far)  # spire
    # near skyline
    near = (214, 140, 108)
    for x, w, h in [(-10, 200, 330), (170, 140, 420), (300, 210, 280), (500, 150, 380), (640, 230, 300),
                    (860, 130, 430), (980, 120, 300)]:
        d.rectangle((x, 1500 - h, x + w, 1500), fill=near)
        for wy in range(1500 - h + 40, 1490, 70):
            for wx in range(x + 24, x + w - 30, 52):
                d.rectangle((wx, wy, wx + 22, wy + 30), fill=(232, 168, 130))
    # ground
    d.rectangle((0, 1500, W, H), fill=(92, 72, 70))
    d.rectangle((0, 1500, W, 1516), fill=(120, 96, 92))
    return img


CITY = make_city()


def city(t):
    img = CITY.copy()
    d = ImageDraw.Draw(img)
    for i, (y, sp, w) in enumerate([(250, 28, 260), (470, 18, 200), (160, 12, 180)]):
        x = (i * 420 + t * sp) % (W + 400) - 300
        d.rounded_rectangle((x, y, x + w, y + 54), radius=27, fill=(255, 250, 240, 255))
        d.ellipse((x + w * 0.2, y - 34, x + w * 0.55, y + 30), fill=(255, 250, 240))
    return img


# ---------------- character ----------------
CW, CH, SS = 720, 1240, 2


def P(x, y):
    return (x * SS, y * SS)


def limb(d, a, b, width, color):
    d.line([P(*a), P(*b)], fill=color, width=int(width * SS))
    r = width / 2
    for x, y in (a, b):
        d.ellipse([P(x - r, y - r), P(x + r, y + r)], fill=color)


def arm_points(shoulder, side, a1, a2, l1=150, l2=140):
    """side=+1 right arm, -1 left arm. Angles in degrees from straight down, positive = outward/up."""
    sx, sy = shoulder
    r1 = math.radians(a1)
    ex, ey = sx + side * l1 * math.sin(r1), sy + l1 * math.cos(r1)
    r2 = math.radians(a1 + a2)
    hx, hy = ex + side * l2 * math.sin(r2), ey + l2 * math.cos(r2)
    return (ex, ey), (hx, hy)


def draw_phone(d, hx, hy, scale=1.0, rec=False, glow=False):
    pw, ph = 70 * scale, 128 * scale
    x0, y0 = hx - pw / 2, hy - ph * 0.95
    d.rounded_rectangle([P(x0, y0), P(x0 + pw, y0 + ph)], radius=int(14 * scale * SS), fill=PHONE)
    d.rounded_rectangle([P(x0 + 6 * scale, y0 + 10 * scale), P(x0 + pw - 6 * scale, y0 + ph - 10 * scale)],
                        radius=int(8 * scale * SS), fill=(70, 160, 220) if glow else (54, 58, 70))
    if rec:
        r = 9 * scale
        cx, cy = x0 + pw / 2, y0 + ph / 2
        d.ellipse([P(cx - r, cy - r), P(cx + r, cy + r)], fill=RED)


def character(walk=0.0, bob=0.0, arm_r=(8, 6), arm_l=(8, 6), blink=False, mouth="smile",
              phone=None, look=0.0):
    """Return the character as an RGBA image (CW x CH), feet at the bottom centre."""
    img = Image.new("RGBA", (CW * SS, CH * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = CW / 2
    oy = -bob
    hip = (cx, 820 + oy)
    swing = 20 * math.sin(walk)
    # legs
    for side, sw in ((-1, swing), (1, -swing)):
        top = (hip[0] + side * 48, hip[1])
        r = math.radians(sw)
        foot = (top[0] + 330 * math.sin(r), top[1] + 330 * math.cos(r))
        limb(d, top, foot, 62, PANTS)
        d.ellipse([P(foot[0] - 30, foot[1] - 22), P(foot[0] + 62, foot[1] + 26)], fill=SHOE)
    # back arm (left) drawn behind body
    sh_l, sh_r = (cx - 112, 500 + oy), (cx + 112, 500 + oy)
    el, hl = arm_points(sh_l, -1, arm_l[0] - swing * 0.8, arm_l[1])
    limb(d, sh_l, el, 54, (222, 50, 42))
    limb(d, el, hl, 46, SKIN)
    # body
    d.rounded_rectangle([P(cx - 130, 460 + oy), P(cx + 130, 850 + oy)], radius=100 * SS, fill=RED)
    d.polygon([P(cx - 46, 462 + oy), P(cx, 520 + oy), P(cx + 46, 462 + oy)], fill=CREAM)
    d.rectangle([P(cx - 130, 800 + oy), P(cx + 130, 850 + oy)], fill=PANTS)
    # neck + head
    d.rounded_rectangle([P(cx - 34, 410 + oy), P(cx + 34, 480 + oy)], radius=18 * SS, fill=SKIN_SH)
    hx, hy = cx + look * 10, 300 + oy
    d.ellipse([P(hx - 160, hy - 10), P(hx - 112, hy + 60)], fill=SKIN)       # ears
    d.ellipse([P(hx + 112, hy - 10), P(hx + 160, hy + 60)], fill=SKIN)
    d.ellipse([P(hx - 140, hy - 140), P(hx + 140, hy + 150)], fill=SKIN)     # face
    d.pieslice([P(hx - 148, hy - 160), P(hx + 148, hy + 120)], 180, 360, fill=HAIR)  # hair
    d.ellipse([P(hx - 150, hy - 150), P(hx - 40, hy - 40)], fill=HAIR)
    d.polygon([P(hx - 140, hy - 20), P(hx - 60, hy - 90), P(hx + 30, hy - 60), P(hx + 140, hy - 30),
               P(hx + 140, hy - 70), P(hx - 140, hy - 70)], fill=HAIR)
    # beard line (short stubble)
    d.chord([P(hx - 118, hy - 10), P(hx + 118, hy + 152)], 20, 160, fill=(60, 44, 40))
    d.ellipse([P(hx - 92, hy + 40), P(hx + 92, hy + 128)], fill=SKIN)
    # eyes
    ex = look * 8
    for side in (-1, 1):
        x = hx + side * 52 + ex
        if blink:
            d.line([P(x - 16, hy + 12), P(x + 16, hy + 12)], fill=DARK, width=6 * SS)
        else:
            d.ellipse([P(x - 15, hy - 8), P(x + 15, hy + 30)], fill=DARK)
            d.ellipse([P(x - 6, hy - 2), P(x + 3, hy + 7)], fill=WHITE)
        d.line([P(x - 22, hy - 30), P(x + 20, hy - 34)], fill=HAIR, width=8 * SS)
    # nose + mouth
    d.arc([P(hx - 12 + ex, hy + 30), P(hx + 12 + ex, hy + 60)], 300, 90, fill=SKIN_SH, width=5 * SS)
    if mouth == "open":
        d.chord([P(hx - 38, hy + 62), P(hx + 38, hy + 118)], 0, 180, fill=(120, 30, 34))
        d.chord([P(hx - 22, hy + 92), P(hx + 22, hy + 116)], 180, 360, fill=(230, 110, 110))
    else:
        d.arc([P(hx - 40, hy + 50), P(hx + 40, hy + 110)], 20, 160, fill=(120, 30, 34), width=7 * SS)
    # front arm (right)
    er, hr = arm_points(sh_r, 1, arm_r[0] + swing * 0.8, arm_r[1])
    limb(d, sh_r, er, 54, (236, 64, 54))
    limb(d, er, hr, 46, SKIN)
    if phone:
        draw_phone(d, hr[0], hr[1], **phone)
    d.ellipse([P(hr[0] - 30, hr[1] - 30), P(hr[0] + 30, hr[1] + 30)], fill=SKIN)
    return img.resize((CW, CH), Image.LANCZOS)


def place_char(img, ch, cx, feet_y, scale=1.0):
    if scale != 1.0:
        ch = ch.resize((int(CW * scale), int(CH * scale)), Image.LANCZOS)
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sw = int(240 * scale)
    ImageDraw.Draw(shadow).ellipse((cx - sw, feet_y - 26 * scale, cx + sw, feet_y + 26 * scale), fill=(0, 0, 0, 70))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)))
    img.alpha_composite(ch, (int(cx - ch.width / 2), int(feet_y - ch.height + 10 * scale)))


# ---------------- overlays ----------------
def text(img, xy, s, f, color, alpha=1.0, anchor="mm"):
    if alpha <= 0:
        return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text(xy, s, font=f, fill=color + (int(255 * clamp(alpha)),), anchor=anchor)
    img.alpha_composite(layer)


def bubble(img, cx, cy, s, p, tail_x=None, fsize=64, fill=WHITE, fg=DARK):
    """Speech bubble that pops in with progress p."""
    if p <= 0:
        return
    k = ease_back(p)
    f = font(BOLD, fsize)
    tw = f.getbbox(s)[2]
    bw, bh = (tw + 90) * k, (fsize + 70) * k
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((cx - bw / 2 + 8, cy - bh / 2 + 12, cx + bw / 2 + 8, cy + bh / 2 + 12), radius=int(bh / 2), fill=(0, 0, 0, 50))
    d.rounded_rectangle((cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2), radius=int(bh / 2), fill=fill)
    if tail_x is not None:
        tx = cx + (tail_x - cx) * k
        d.polygon([(tx - 26 * k, cy + bh / 2 - 6), (tx + 26 * k, cy + bh / 2 - 6), (tx - 4 * k, cy + bh / 2 + 50 * k)], fill=fill)
    if p > 0.55:
        d.text((cx, cy), s, font=f, fill=fg, anchor="mm")
    img.alpha_composite(layer)


def caption(img, s, p, y=1700):
    """Big caption on a dark band at the bottom."""
    if p <= 0:
        return
    size = 66
    while font(BOLD, size).getbbox(s)[2] > W - 160:
        size -= 2
    f = font(BOLD, size)
    tw = f.getbbox(s)[2]
    k = ease_out(p)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    bw = tw + 80
    d.rounded_rectangle((W / 2 - bw / 2, y - 62 + 40 * (1 - k), W / 2 + bw / 2, y + 62 + 40 * (1 - k)), radius=30, fill=(18, 16, 20, int(225 * k)))
    d.text((W / 2, y + 40 * (1 - k)), s, font=f, fill=WHITE + (int(255 * k),), anchor="mm")
    img.alpha_composite(layer)


def fade(img, a):
    if a > 0:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * clamp(a)))))


def blink_at(t):
    return any(abs(t - b) < 0.07 for b in (1.3, 3.6, 5.2))


def edges(img, t, d, fin=0.3, fout=0.3):
    fade(img, 1 - ease_out(prog(t, 0, fin)))
    fade(img, ease_in(prog(t, d - fout, d)))


# ---------------- scenes ----------------
CHAR_Y = 1620


def s_walk_in(t, d):
    img = city(t)
    pw = ease_io(prog(t, 0, 2.2))
    x = -300 + (W / 2 + 300) * pw
    walking = pw < 1
    walk = t * 9 if walking else 0
    bob = abs(math.sin(walk)) * 12 if walking else 0
    if t < 2.4:
        ar, al = (8, 6), (8, 6)
    else:  # wave
        wv = math.sin((t - 2.4) * 10) * 18
        up = ease_out(prog(t, 2.2, 2.6))
        ar = (8 + 150 * up, 6 + (30 + wv) * up)
        al = (8, 6)
    ch = character(walk=walk, bob=bob, arm_r=ar, arm_l=al, blink=blink_at(t), mouth="open" if 2.6 < t < 3.6 and int(t * 8) % 2 else "smile")
    place_char(img, ch, x, CHAR_Y)
    bubble(img, W / 2 - 40, 400, "Hi, njan Fazlu!", prog(t, 2.5, 3.0), tail_x=W / 2 + 30, fsize=72)
    edges(img, t, d, fin=0.4)
    return img


def s_phone_up(t, d):
    img = city(t + 4.5)
    up = ease_out(prog(t, 0.2, 0.9))
    rec = t > 1.2 and int(t * 3) % 2 == 0
    ch = character(arm_r=(8 + 112 * up, 6 + 40 * up), blink=blink_at(t + 2),
                   phone={"scale": 1.25, "rec": rec}, mouth="open" if 1.6 < t < 3.0 and int(t * 8) % 2 else "smile", look=0.6 * up)
    place_char(img, ch, W / 2, CHAR_Y)
    if t > 1.2:  # REC badge
        p = ease_back(prog(t, 1.2, 1.5))
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        bx, by = 90, 140
        ld.rounded_rectangle((bx, by, bx + 230 * p, by + 90 * p), radius=int(45 * p), fill=(18, 16, 20, 220))
        if p > 0.8:
            if rec:
                ld.ellipse((bx + 30, by + 28, bx + 64, by + 62), fill=RED)
            ld.text((bx + 84, by + 45), "REC", font=font(BOLD, 48), fill=WHITE, anchor="lm")
        img.alpha_composite(layer)
    caption(img, "Phone maathram mathi.", prog(t, 1.6, 2.2))
    edges(img, t, d)
    return img


CHAT = [
    ("me", "Oru video idea tharamo?", 0.6),
    ("ai", "Ithaa: 'Phone-il 3 AI tricks'", 2.3),
    ("ai", "60 second Short aakkaam!", 3.1),
    ("me", "Super!", 4.0),
]


def s_ai_chat(t, d):
    img = Image.new("RGBA", (W, H), (255, 214, 176, 255))
    # phone zooms in
    z = ease_out(prog(t, 0, 0.6))
    pw, ph = 600 + 260 * z, 1100 + 460 * z
    x0, y0 = W / 2 - pw / 2, H / 2 - ph / 2 - 40
    d0 = ImageDraw.Draw(img)
    d0.rounded_rectangle((x0 + 14, y0 + 24, x0 + pw + 14, y0 + ph + 24), radius=90, fill=(0, 0, 0, 60))
    d0.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), radius=90, fill=PHONE)
    sx0, sy0, sx1, sy1 = x0 + 26, y0 + 26, x0 + pw - 26, y0 + ph - 26
    d0.rounded_rectangle((sx0, sy0, sx1, sy1), radius=70, fill=(246, 244, 241))
    if z > 0.95:
        # header
        d0.rounded_rectangle((sx0, sy0, sx1, sy0 + 170), radius=70, fill=(255, 255, 255))
        d0.rectangle((sx0, sy0 + 100, sx1, sy0 + 170), fill=(255, 255, 255))
        d0.ellipse((sx0 + 50, sy0 + 55, sx0 + 140, sy0 + 145), fill=AMBER)
        d0.text((sx0 + 95, sy0 + 100), "AI", font=font(BOLD, 40), fill=DARK, anchor="mm")
        d0.text((sx0 + 170, sy0 + 100), "AI Assistant", font=font(BOLD, 50), fill=DARK, anchor="lm")
        y = sy0 + 240
        for who, msg, at in CHAT:
            if who == "ai" and at - 0.8 < t < at:  # typing dots
                for i in range(3):
                    a = 0.4 + 0.6 * abs(math.sin(t * 6 + i))
                    d0.ellipse((sx0 + 70 + i * 46, y + 40, sx0 + 100 + i * 46, y + 70), fill=(150, 150, 150, int(255 * a)))
                break
            p = prog(t, at, at + 0.35)
            if p <= 0:
                break
            f = font(MED, 46)
            tw = f.getbbox(msg)[2]
            bw, bh = tw + 80, 110
            k = ease_back(p)
            if who == "me":
                bx1 = sx1 - 50
                box = (bx1 - bw * k, y, bx1, y + bh * k)
                d0.rounded_rectangle(box, radius=50, fill=RED)
                if p > 0.6:
                    d0.text((bx1 - 40, y + bh / 2), msg, font=f, fill=WHITE, anchor="rm")
            else:
                bx0 = sx0 + 50
                box = (bx0, y, bx0 + bw * k, y + bh * k)
                d0.rounded_rectangle(box, radius=50, fill=(255, 255, 255))
                if p > 0.6:
                    d0.text((bx0 + 40, y + bh / 2), msg, font=f, fill=DARK, anchor="lm")
            y += bh + 40
    caption(img, "AI-ude help-ode ideas.", prog(t, 4.3, 4.8), y=1800)
    edges(img, t, d)
    return img


TOOLS = [("Shoot", (200, 300)), ("Edit", (W / 2, 190)), ("Upload", (W - 200, 300))]


def tool_icon(d, name, cx, cy, s):
    r = 95 * s
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE)
    k = s
    if name == "Shoot":
        d.rounded_rectangle((cx - 50 * k, cy - 32 * k, cx + 30 * k, cy + 32 * k), radius=int(12 * k), fill=RED)
        d.polygon([(cx + 30 * k, cy - 10 * k), (cx + 58 * k, cy - 28 * k), (cx + 58 * k, cy + 28 * k), (cx + 30 * k, cy + 10 * k)], fill=RED)
    elif name == "Edit":
        for sgn in (-1, 1):
            d.line([(cx - 40 * k, cy + sgn * 40 * k), (cx + 46 * k, cy - sgn * 30 * k)], fill=DARK, width=max(2, int(12 * k)))
            d.ellipse((cx - 66 * k, cy + sgn * 40 * k - 22 * k, cx - 22 * k, cy + sgn * 40 * k + 22 * k), outline=RED, width=max(2, int(10 * k)))
    else:
        d.polygon([(cx, cy - 52 * k), (cx - 44 * k, cy - 6 * k), (cx + 44 * k, cy - 6 * k)], fill=RED)
        d.rectangle((cx - 16 * k, cy - 10 * k, cx + 16 * k, cy + 36 * k), fill=RED)
        d.rectangle((cx - 50 * k, cy + 44 * k, cx + 50 * k, cy + 56 * k), fill=DARK)


def s_tools(t, d):
    img = city(t + 10)
    ch = character(arm_r=(118, 46), blink=blink_at(t + 1), phone={"scale": 1.25, "glow": True}, look=0.6,
                   bob=abs(math.sin(t * 5)) * 6)
    place_char(img, ch, W / 2, CHAR_Y)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for i, (name, (x, y)) in enumerate(TOOLS):
        p = prog(t, 0.4 + i * 0.6, 0.8 + i * 0.6)
        if p <= 0:
            continue
        s = ease_back(p)
        yy = y + 10 * math.sin(t * 3 + i)
        ld.ellipse((x - 100 * s + 8, yy - 100 * s + 14, x + 100 * s + 8, yy + 100 * s + 14), fill=(0, 0, 0, 40))
        tool_icon(ld, name, x, yy, s)
        if p > 0.7:
            ld.text((x, yy + 150), name, font=font(BOLD, 52), fill=DARK, anchor="mm")
    img.alpha_composite(layer)
    caption(img, "Shoot, edit, upload: ellaam phone-il!", prog(t, 2.4, 2.9))
    edges(img, t, d)
    return img


def s_outro(t, d):
    img = Image.new("RGBA", (W, H), (16, 14, 18, 255))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((W / 2 - 520, 700, W / 2 + 520, 1700), fill=RED + (80,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(140)))
    wv = math.sin(t * 10) * 18
    ch = character(arm_r=(158, 30 + wv), blink=blink_at(t + 3), mouth="open" if 0.5 < t < 1.6 and int(t * 8) % 2 else "smile")
    place_char(img, ch, W / 2, 1520, scale=0.82)
    bubble(img, W / 2 - 30, 430, "Subscribe cheyyu!", prog(t, 0.4, 0.9), tail_x=W / 2 + 60, fsize=70)
    # logo + tagline
    p = ease_out(prog(t, 1.2, 1.8))
    if p > 0:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        f = font(BOLD, 120)
        tw = f.getbbox("Fazlu")[2]
        gw = 110 + 34 + tw + 40
        gx, gy = W / 2 - gw / 2, 1630
        a = int(255 * p)
        ld.ellipse((gx, gy - 55, gx + 110, gy + 55), outline=RED + (a,), width=9)
        ld.polygon([(gx + 45, gy - 22), (gx + 45, gy + 22), (gx + 80, gy)], fill=RED + (a,))
        ld.text((gx + 144, gy), "Fazlu", font=f, fill=WHITE + (a,), anchor="lm")
        ld.ellipse((gx + 144 + tw + 10, gy + 18, gx + 144 + tw + 40, gy + 48), fill=RED + (a,))
        ld.text((W / 2, gy + 105), "AI · Mobile Video · Malayalathil", font=font(MED, 44), fill=(190, 186, 180, a), anchor="mm")
        img.alpha_composite(layer)
    # subscribe pill
    p = prog(t, 1.9, 2.4)
    if p > 0:
        s = ease_back(p) * (1 + 0.04 * math.sin(max(0, t - 2.6) * 6))
        ld = ImageDraw.Draw(img)
        bw, bh = 460 * s, 116 * s
        cy = 1830
        ld.rounded_rectangle((W / 2 - bw / 2, cy - bh / 2, W / 2 + bw / 2, cy + bh / 2), radius=int(bh / 2), fill=RED)
        if p > 0.75:
            f = font(BOLD, 52)
            tw = f.getbbox("Subscribe")[2]
            tx = W / 2 - (tw + 46) / 2
            ld.polygon([(tx, cy - 16), (tx, cy + 16), (tx + 26, cy)], fill=WHITE)
            ld.text((tx + 46, cy), "Subscribe", font=f, fill=WHITE, anchor="lm")
    edges(img, t, d, fout=0.8)
    return img


SCENES = [("walk", 4.5, s_walk_in), ("phone", 5.0, s_phone_up), ("chat", 6.0, s_ai_chat),
          ("tools", 5.0, s_tools), ("outro", 5.5, s_outro)]
TOTAL = sum(x[1] for x in SCENES)


def frame_at(T):
    start = 0.0
    for _, d, fn in SCENES:
        if T < start + d or fn is SCENES[-1][2]:
            return fn(T - start, d).convert("RGB")
        start += d


# ---------------- music ----------------
def music(path):
    sr = 48000
    n = int(TOTAL * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)
    beat = 60 / 112
    bar = 4 * beat
    chords = [[261.63, 329.63, 392.0], [196.0, 246.94, 293.66], [220.0, 261.63, 329.63], [174.61, 220.0, 261.63]]
    melody = [0, 2, 1, 2, 0, 1, 2, 1]
    for b in range(int(TOTAL / bar) + 1):
        s0 = b * bar
        ch = chords[b % 4]
        i0, i1 = int(s0 * sr), min(n, int((s0 + bar) * sr))
        if i0 >= n:
            break
        tt = t[i0:i1] - s0
        env = np.minimum(tt / 0.3, 1) * np.minimum((bar - tt) / 0.3, 1)
        for f in ch:
            out[i0:i1] += 0.035 * env * np.sin(2 * np.pi * f * tt)
        # bass on beats 1 and 3
        for k in (0, 2):
            j0 = int((s0 + k * beat) * sr)
            j1 = min(n, j0 + int(beat * sr))
            if j0 >= n:
                break
            bt = t[j0:j1] - (s0 + k * beat)
            out[j0:j1] += 0.12 * np.exp(-3 * bt) * np.sin(2 * np.pi * ch[0] / 2 * bt)
        # marimba-like melody, eighth notes
        for k in range(8):
            ps = s0 + k * beat / 2
            j0 = int(ps * sr)
            if j0 >= n:
                break
            j1 = min(n, j0 + int(0.4 * sr))
            pt = t[j0:j1] - ps
            f = ch[melody[k]] * 2
            out[j0:j1] += 0.07 * np.exp(-9 * pt) * (np.sin(2 * np.pi * f * pt) + 0.25 * np.sin(2 * np.pi * 4 * f * pt))
        # hand clap on 2 and 4
        rng = np.random.default_rng(b)
        for k in (1, 3):
            j0 = int((s0 + k * beat) * sr)
            j1 = min(n, j0 + int(0.12 * sr))
            if j0 >= n:
                break
            ct = t[j0:j1] - (s0 + k * beat)
            out[j0:j1] += 0.08 * np.exp(-35 * ct) * rng.standard_normal(j1 - j0)
    # pop sounds when bubbles / icons appear
    pops = [2.5, 4.5 + 1.2, 9.5 + 0.6, 9.5 + 2.3, 9.5 + 3.1, 9.5 + 4.0, 15.5 + 0.4, 15.5 + 1.0, 15.5 + 1.6, 20.5 + 0.4, 20.5 + 1.9]
    for ps in pops:
        j0 = int(ps * sr)
        j1 = min(n, j0 + int(0.15 * sr))
        pt = t[j0:j1] - ps
        out[j0:j1] += 0.18 * np.exp(-25 * pt) * np.sin(2 * np.pi * (900 + 1400 * pt) * pt)
    out *= np.minimum(t / 0.4, 1) * np.minimum((TOTAL - t) / 1.2, 1)
    out = out / np.max(np.abs(out)) * 0.7
    st = (np.stack([out, out], 1) * 32767).astype(np.int16)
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
        final, tmp = os.path.join(WORK, f"{name}.mp4"), os.path.join(WORK, f"{name}.tmp.mp4")
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + ENC + [tmp], stdin=subprocess.PIPE)
        for i in range(int(round(d * FPS))):
            p.stdin.write(fn(i / FPS, d).convert("RGB").tobytes())
        p.stdin.close()
        if p.wait() != 0:
            sys.exit(f"scene {name} failed")
        os.replace(tmp, final)
        parts.append(final)
        print("scene", name, "done", flush=True)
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
        frame_at(T).save(os.path.join(HERE, f"character-{T:.1f}.png"))
    else:
        render()
