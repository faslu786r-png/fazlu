"""NIGHT GUARD — Episode 1: Shakthi.  An original superhero cartoon, 1920x1080, 30 fps, ~57 s.

A Malayali security supervisor in Abu Dhabi gets a power from the CCTV control room,
becomes Night Guard and stops a thief in the parking lot.
Everything is drawn in code (Pillow, 2x supersampled characters), each scene is piped to
ffmpeg as its own MP4, the scenes are joined, and a sound design made with numpy is added.
Usage:
  python video/nightguard.py               # full render -> video/nightguard-ep1.mp4
  python video/nightguard.py --frame 27    # save one frame (seconds) as PNG
"""
import math
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1920, 1080, 30
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "nightguard-ep1.mp4")
WORK = os.path.join(HERE, ".nightguard-build")

CYAN = (70, 210, 255)
CYAN_D = (20, 120, 200)
RED = (255, 59, 48)
WHITE = (255, 255, 255)
DARK = (14, 16, 24)
SKIN = (196, 137, 98)
SKIN_SH = (172, 114, 80)
HAIR = (34, 26, 24)
GOLD = (232, 186, 74)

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


# ======================= characters =======================
CW, CH, SS = 720, 1240, 2
OUTFITS = {
    "uniform": dict(body=(40, 54, 88), arm=(46, 62, 100), legs=(30, 34, 46), shoe=(20, 20, 24)),
    "suit": dict(body=(16, 22, 42), arm=(20, 28, 52), legs=(14, 18, 34), shoe=(10, 12, 20)),
    "thief": dict(body=(52, 52, 58), arm=(58, 58, 64), legs=(34, 34, 40), shoe=(20, 20, 22)),
}


def P(x, y):
    return (x * SS, y * SS)


def limb(d, a, b, width, color):
    d.line([P(*a), P(*b)], fill=color, width=int(width * SS))
    r = width / 2
    for x, y in (a, b):
        d.ellipse([P(x - r, y - r), P(x + r, y + r)], fill=color)


def arm_points(shoulder, side, a1, a2, l1=150, l2=140):
    sx, sy = shoulder
    r1 = math.radians(a1)
    ex, ey = sx + side * l1 * math.sin(r1), sy + l1 * math.cos(r1)
    r2 = math.radians(a1 + a2)
    return (ex, ey), (ex + side * l2 * math.sin(r2), ey + l2 * math.cos(r2))


def person(outfit="uniform", walk=0.0, bob=0.0, arm_r=(8, 6), arm_l=(8, 6), blink=False, mouth="smile",
           look=0.0, eyes_glow=0.0, cape=0.0, cape_phase=0.0, mask=False, emblem=0.0, bag=False):
    """Front-facing cartoon person, feet at bottom centre of a CW x CH RGBA image."""
    c = OUTFITS[outfit]
    img = Image.new("RGBA", (CW * SS, CH * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, oy = CW / 2, -bob
    swing = 20 * math.sin(walk)
    # cape behind everything
    if cape > 0:
        fl = 40 * math.sin(cape_phase)
        a = int(255 * cape)
        d.polygon([P(cx - 120, 480 + oy), P(cx + 120, 480 + oy), P(cx + 200 + fl, 1060 + oy),
                   P(cx + 40 + fl * 0.6, 1020 + oy), P(cx - 60 + fl * 0.4, 1070 + oy), P(cx - 200 + fl * 0.3, 1030 + oy)],
                  fill=(26, 52, 120, a))
    hip = (cx, 820 + oy)
    for side, sw in ((-1, swing), (1, -swing)):
        top = (hip[0] + side * 48, hip[1])
        r = math.radians(sw)
        foot = (top[0] + 330 * math.sin(r), top[1] + 330 * math.cos(r))
        limb(d, top, foot, 62, c["legs"])
        if outfit == "suit":
            d.line([P(top[0] + side * 18, top[1] + 30), P(foot[0] + side * 18, foot[1] - 30)], fill=CYAN_D, width=5 * SS)
        d.ellipse([P(foot[0] - 30, foot[1] - 22), P(foot[0] + 62, foot[1] + 26)], fill=c["shoe"])
    sh_l, sh_r = (cx - 112, 500 + oy), (cx + 112, 500 + oy)
    el, hl = arm_points(sh_l, -1, arm_l[0] - swing * 0.8, arm_l[1])
    limb(d, sh_l, el, 54, c["arm"])
    limb(d, el, hl, 46, c["arm"] if outfit == "suit" else SKIN)
    if bag:
        d.rounded_rectangle([P(hl[0] - 50, hl[1]), P(hl[0] + 40, hl[1] + 120)], radius=20 * SS, fill=(120, 84, 50))
        d.line([P(hl[0] - 30, hl[1] + 10), P(hl[0] + 20, hl[1] + 10)], fill=(90, 60, 36), width=6 * SS)
    # body
    d.rounded_rectangle([P(cx - 130, 460 + oy), P(cx + 130, 850 + oy)], radius=100 * SS, fill=c["body"])
    if outfit == "uniform":
        d.polygon([P(cx - 46, 462 + oy), P(cx, 520 + oy), P(cx + 46, 462 + oy)], fill=(220, 226, 236))
        d.rounded_rectangle([P(cx + 40, 560 + oy), P(cx + 96, 600 + oy)], radius=6 * SS, fill=GOLD)  # badge
        for s in (-1, 1):
            d.rounded_rectangle([P(cx + s * 130 - 34, 470 + oy), P(cx + s * 130 + 34, 492 + oy)], radius=8 * SS, fill=(28, 36, 60))
        d.rectangle([P(cx - 130, 790 + oy), P(cx + 130, 812 + oy)], fill=(20, 20, 26))
    if outfit == "suit":
        d.rectangle([P(cx - 130, 790 + oy), P(cx + 130, 806 + oy)], fill=CYAN_D)
    if outfit == "thief":
        d.rounded_rectangle([P(cx - 80, 680 + oy), P(cx + 80, 760 + oy)], radius=20 * SS, fill=(44, 44, 50))  # pocket
    if emblem > 0:
        a = int(255 * emblem)
        d.ellipse([P(cx - 58, 548 + oy), P(cx + 58, 664 + oy)], fill=CYAN + (a,))
        d.ellipse([P(cx - 44, 562 + oy), P(cx + 44, 650 + oy)], fill=(16, 22, 42, a))
        d.text(P(cx, 606 + oy), "N", font=font(BOLD, 64 * SS), fill=CYAN + (a,), anchor="mm")
    d.rounded_rectangle([P(cx - 34, 410 + oy), P(cx + 34, 480 + oy)], radius=18 * SS, fill=SKIN_SH)
    hx, hy = cx + look * 10, 300 + oy
    if outfit == "thief":
        d.ellipse([P(hx - 165, hy - 165), P(hx + 165, hy + 170)], fill=c["body"])
        d.ellipse([P(hx - 115, hy - 95), P(hx + 115, hy + 140)], fill=(58, 44, 40))
        for s in (-1, 1):
            x = hx + s * 48 + look * 14
            d.ellipse([P(x - 16, hy + 2), P(x + 16, hy + 26)], fill=WHITE)
            d.ellipse([P(x - 7 + look * 6, hy + 6), P(x + 7 + look * 6, hy + 22)], fill=DARK)
        if mouth == "open":
            d.ellipse([P(hx - 22, hy + 70), P(hx + 22, hy + 110)], fill=(30, 20, 20))
        else:
            d.arc([P(hx - 30, hy + 70), P(hx + 30, hy + 100)], 200, 340, fill=(30, 20, 20), width=6 * SS)
    else:
        d.ellipse([P(hx - 160, hy - 10), P(hx - 112, hy + 60)], fill=SKIN)
        d.ellipse([P(hx + 112, hy - 10), P(hx + 160, hy + 60)], fill=SKIN)
        d.ellipse([P(hx - 140, hy - 140), P(hx + 140, hy + 150)], fill=SKIN)
        d.pieslice([P(hx - 148, hy - 160), P(hx + 148, hy + 120)], 180, 360, fill=HAIR)
        d.ellipse([P(hx - 150, hy - 150), P(hx - 40, hy - 40)], fill=HAIR)
        d.polygon([P(hx - 140, hy - 20), P(hx - 60, hy - 90), P(hx + 30, hy - 60), P(hx + 140, hy - 30),
                   P(hx + 140, hy - 70), P(hx - 140, hy - 70)], fill=HAIR)
        d.chord([P(hx - 118, hy - 10), P(hx + 118, hy + 152)], 20, 160, fill=(60, 44, 40))
        d.ellipse([P(hx - 92, hy + 40), P(hx + 92, hy + 128)], fill=SKIN)
        if mask:
            d.rounded_rectangle([P(hx - 132, hy - 34), P(hx + 132, hy + 40)], radius=30 * SS, fill=(14, 18, 34))
        ex = look * 8
        for s in (-1, 1):
            x = hx + s * 52 + ex
            if mask or eyes_glow > 0:
                g = max(eyes_glow, 1.0 if mask else 0)
                col = tuple(int(DARK[i] + (CYAN[i] - DARK[i]) * g) for i in range(3))
                d.ellipse([P(x - 22, hy - 4), P(x + 22, hy + 22)], fill=col)
            elif blink:
                d.line([P(x - 16, hy + 12), P(x + 16, hy + 12)], fill=DARK, width=6 * SS)
            else:
                d.ellipse([P(x - 15, hy - 8), P(x + 15, hy + 30)], fill=DARK)
                d.ellipse([P(x - 6, hy - 2), P(x + 3, hy + 7)], fill=WHITE)
            if not mask:
                d.line([P(x - 22, hy - 30), P(x + 20, hy - 34)], fill=HAIR, width=8 * SS)
        d.arc([P(hx - 12 + ex, hy + 30), P(hx + 12 + ex, hy + 60)], 300, 90, fill=SKIN_SH, width=5 * SS)
        if mouth == "open":
            d.chord([P(hx - 38, hy + 62), P(hx + 38, hy + 118)], 0, 180, fill=(120, 30, 34))
        elif mouth == "firm":
            d.line([P(hx - 34, hy + 86), P(hx + 34, hy + 86)], fill=(120, 30, 34), width=7 * SS)
        else:
            d.arc([P(hx - 40, hy + 50), P(hx + 40, hy + 110)], 20, 160, fill=(120, 30, 34), width=7 * SS)
    er, hr = arm_points(sh_r, 1, arm_r[0] + swing * 0.8, arm_r[1])
    limb(d, sh_r, er, 54, c["arm"])
    limb(d, er, hr, 46, c["arm"] if outfit == "suit" else SKIN)
    if outfit == "suit":
        d.ellipse([P(hr[0] - 32, hr[1] - 32), P(hr[0] + 32, hr[1] + 32)], fill=CYAN_D)
    return img.resize((CW, CH), Image.LANCZOS)


def place(img, ch, cx, feet_y, scale=0.6, shadow=True, rotate=0.0):
    ch = ch.resize((int(CW * scale), int(CH * scale)), Image.LANCZOS)
    if rotate:
        ch = ch.rotate(rotate, expand=True, resample=Image.BICUBIC)
    if shadow:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sw = 240 * scale
        ImageDraw.Draw(sh).ellipse((cx - sw, feet_y - 22 * scale, cx + sw, feet_y + 22 * scale), fill=(0, 0, 0, 90))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    img.alpha_composite(ch, (int(cx - ch.width / 2), int(feet_y - ch.height + 8 * scale)))


# ======================= effects =======================
def glow_layer(layer, radius=18, strength=1.6):
    g = layer.filter(ImageFilter.GaussianBlur(radius))
    a = g.getchannel("A").point(lambda v: min(255, int(v * strength)))
    g.putalpha(a)
    return g


def bolt_points(p0, p1, seed, segs=12, jag=60):
    rnd = random.Random(seed)
    pts = [p0]
    for i in range(1, segs):
        f = i / segs
        x = p0[0] + (p1[0] - p0[0]) * f + rnd.uniform(-jag, jag)
        y = p0[1] + (p1[1] - p0[1]) * f + rnd.uniform(-jag, jag)
        pts.append((x, y))
    pts.append(p1)
    return pts


def lightning(img, p0, p1, seed, alpha=1.0, width=6):
    if alpha <= 0:
        return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pts = bolt_points(p0, p1, seed)
    d.line(pts, fill=CYAN + (int(255 * alpha),), width=width * 3, joint="curve")
    img.alpha_composite(glow_layer(layer, 16, 2.0))
    d2 = ImageDraw.Draw(layer)
    d2.line(pts, fill=WHITE + (int(255 * alpha),), width=width, joint="curve")
    img.alpha_composite(layer)


def flash(img, a, color=WHITE):
    if a > 0:
        img.alpha_composite(Image.new("RGBA", (W, H), color + (int(255 * clamp(a)),)))


def fade(img, a):
    flash(img, a, (0, 0, 0))


def edges(img, t, d, fin=0.35, fout=0.35):
    fade(img, 1 - ease_out(prog(t, 0, fin)))
    fade(img, ease_in(prog(t, d - fout, d)))


def text(img, xy, s, f, color, alpha=1.0, anchor="mm", glow=False):
    if alpha <= 0:
        return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text(xy, s, font=f, fill=color + (int(255 * clamp(alpha)),), anchor=anchor)
    if glow:
        img.alpha_composite(glow_layer(layer, 22, 1.4))
    img.alpha_composite(layer)


def caption(img, s, p, y=990):
    if p <= 0:
        return
    k = ease_out(p)
    f = font(BOLD, 48)
    tw = f.getbbox(s)[2]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((W / 2 - tw / 2 - 40, y - 44, W / 2 + tw / 2 + 40, y + 44), radius=22, fill=(0, 0, 0, int(190 * k)))
    d.text((W / 2, y), s, font=f, fill=WHITE + (int(255 * k),), anchor="mm")
    img.alpha_composite(layer)


def bubble(img, cx, cy, s, p, tail_x=None, fsize=54):
    if p <= 0:
        return
    k = ease_back(p)
    f = font(BOLD, fsize)
    tw = f.getbbox(s)[2]
    bw, bh = (tw + 80) * k, (fsize + 60) * k
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2), radius=int(bh / 2), fill=WHITE)
    if tail_x is not None:
        tx = cx + (tail_x - cx) * k
        d.polygon([(tx - 22 * k, cy + bh / 2 - 6), (tx + 22 * k, cy + bh / 2 - 6), (tx, cy + bh / 2 + 44 * k)], fill=WHITE)
    if p > 0.55:
        d.text((cx, cy), s, font=f, fill=DARK, anchor="mm")
    img.alpha_composite(layer)


def shake(img, amt, t):
    if amt <= 0:
        return img
    dx, dy = int(amt * math.sin(t * 91)), int(amt * math.cos(t * 77))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    out.alpha_composite(img.transform(img.size, Image.AFFINE, (1, 0, -dx, 0, 1, -dy)))
    return out


# ======================= sets =======================
def night_city(width=W + 600):
    img = Image.new("RGBA", (width, H))
    top, bot = np.array([8, 12, 32]), np.array([30, 42, 86])
    g = np.linspace(0, 1, H)[:, None]
    col = (top * (1 - g) + bot * g).astype(np.uint8)
    img = Image.fromarray(np.repeat(col[:, None, :], width, axis=1)).convert("RGBA")
    d = ImageDraw.Draw(img)
    rnd = random.Random(3)
    for _ in range(160):
        x, y = rnd.uniform(0, width), rnd.uniform(0, H * 0.55)
        r = rnd.choice([1, 1, 2])
        d.ellipse((x - r, y - r, x + r, y + r), fill=(230, 236, 255, rnd.randint(120, 255)))
    moon = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(moon).ellipse((1380, 110, 1560, 290), fill=(244, 240, 220, 255))
    img.alpha_composite(glow_layer(moon, 40, 0.6))
    img.alpha_composite(moon)
    x = -40
    while x < width:
        w = rnd.randint(110, 230)
        h = rnd.randint(260, 640)
        y0 = 900 - h
        d.rectangle((x, y0, x + w, 900), fill=(18, 24, 48))
        if rnd.random() < 0.25:
            d.polygon([(x + w / 2 - 8, y0), (x + w / 2, y0 - 90), (x + w / 2 + 8, y0)], fill=(18, 24, 48))
        for wy in range(y0 + 24, 890, 46):
            for wx in range(x + 16, x + w - 20, 34):
                if rnd.random() < 0.38:
                    d.rectangle((wx, wy, wx + 16, wy + 24), fill=(255, 214, 140, rnd.randint(150, 255)))
        x += w + rnd.randint(6, 30)
    d.rectangle((0, 900, width, H), fill=(12, 14, 26))
    for lx in range(0, width, 260):
        ImageDraw.Draw(img).ellipse((lx, 896, lx + 18, 914), fill=(255, 200, 120))
    return img


CITY = night_city()


def city_frame(pan):
    x = int(clamp(pan) * 600)
    return CITY.crop((x, 0, x + W, H))


def make_monitor(i):
    m = Image.new("RGBA", (300, 190), (30, 34, 42, 255))
    d = ImageDraw.Draw(m)
    rnd = random.Random(i)
    if i % 3 == 0:     # corridor
        d.polygon([(110, 40), (190, 40), (300, 190), (0, 190)], fill=(46, 52, 62))
        d.rectangle((130, 40, 170, 120), fill=(60, 66, 78))
    elif i % 3 == 1:   # parking
        for k in range(4):
            d.rounded_rectangle((20 + k * 70, 110, 70 + k * 70, 150), radius=10, fill=(70 + rnd.randint(0, 40), 74, 84))
        d.line((0, 160, 300, 160), fill=(90, 90, 70), width=3)
    else:              # gate
        d.rectangle((40, 60, 260, 170), outline=(70, 76, 88), width=6)
        d.line((40, 120, 260, 120), fill=(200, 60, 50), width=6)
    d.text((10, 8), f"CAM 0{i + 1}", font=font(BOLD, 20), fill=(220, 226, 236))
    d.text((290, 8), "02:13", font=font(MED, 18), fill=(220, 226, 236), anchor="ra")
    return m


MONITORS = [make_monitor(i) for i in range(6)]


def control_room(t, glitch=0.0, blue=0.0):
    img = Image.new("RGBA", (W, H), (16, 18, 26, 255))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 760, W, H), fill=(26, 28, 36))
    d.rectangle((0, 752, W, 766), fill=(40, 44, 56))
    # monitor wall
    x0, y0 = 860, 150
    d.rounded_rectangle((x0 - 30, y0 - 30, x0 + 3 * 330 + 10, y0 + 2 * 220 + 10), radius=18, fill=(8, 9, 14))
    rnd = random.Random(int(t * 30))
    for i, m in enumerate(MONITORS):
        mx, my = x0 + (i % 3) * 330, y0 + (i // 3) * 220
        mm = m.copy()
        if (i == 3 and glitch > 0) or (blue > 0 and rnd.random() < 0.3 + 0.5 * blue):
            md = ImageDraw.Draw(mm)
            for _ in range(int(60 * max(glitch, blue))):
                yy = rnd.randint(0, 189)
                md.line((0, yy, 300, yy), fill=(rnd.randint(120, 255),) * 3, width=rnd.randint(1, 3))
        if blue > 0:
            mm.alpha_composite(Image.new("RGBA", mm.size, CYAN + (int(200 * blue),)))
        img.alpha_composite(mm, (mx, my))
    if blue > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).rectangle((x0 - 30, y0 - 30, x0 + 1000, y0 + 450), fill=CYAN + (int(160 * blue),))
        img.alpha_composite(glow_layer(lay, 120, 1.0))
    # desk + chair
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((760, 640, 1900, 700), radius=10, fill=(52, 56, 68))
    d.rectangle((800, 700, 830, 900), fill=(40, 42, 52))
    d.rectangle((1820, 700, 1850, 900), fill=(40, 42, 52))
    d.rounded_rectangle((1150, 600, 1330, 640), radius=8, fill=(30, 32, 40))  # keyboard
    return img


def parking():
    img = city_frame(0.7).copy()
    d = ImageDraw.Draw(img)
    d.rectangle((0, 760, W, H), fill=(34, 36, 46))
    for x in range(-100, W, 360):
        d.polygon([(x, H), (x + 60, 760), (x + 72, 760), (x + 22, H)], fill=(200, 196, 150))
    # parked car
    d.rounded_rectangle((1380, 690, 1820, 860), radius=50, fill=(150, 28, 30))
    d.rounded_rectangle((1460, 610, 1720, 720), radius=40, fill=(130, 24, 26))
    d.rounded_rectangle((1490, 630, 1690, 700), radius=24, fill=(60, 90, 120))
    for wx in (1460, 1730):
        d.ellipse((wx - 55, 810, wx + 55, 920), fill=(16, 16, 20))
        d.ellipse((wx - 24, 841, wx + 24, 889), fill=(120, 120, 130))
    lamp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lamp).polygon([(760, 120), (500, 900), (1020, 900)], fill=(255, 220, 150, 40))
    img.alpha_composite(lamp.filter(ImageFilter.GaussianBlur(30)))
    d.rectangle((752, 120, 768, 900), fill=(50, 54, 66))
    d.rounded_rectangle((720, 100, 800, 130), radius=10, fill=(70, 74, 86))
    return img


PARKING = parking()


# ======================= scenes =======================
def s_title(t, d):
    img = Image.new("RGBA", (W, H), (4, 6, 14, 255))
    for at, seed in ((0.3, 1), (1.6, 2), (2.5, 3)):
        a = 1 - prog(t, at, at + 0.35)
        if at <= t:
            lightning(img, (300 + seed * 400, -20), (500 + seed * 330, 520), seed * 11, a, 5)
            flash(img, 0.25 * a, CYAN)
    p = ease_out(prog(t, 0.4, 1.2))
    f = font(BOLD, int(150 + 40 * p))
    text(img, (W / 2, H / 2 - 40), "NIGHT GUARD", f, (230, 244, 255), p, glow=True)
    p2 = ease_out(prog(t, 1.8, 2.5))
    text(img, (W / 2, H / 2 + 110), "Episode 1  ·  Shakthi", font(MED, 52), CYAN, p2)
    edges(img, t, d, fin=0.2, fout=0.5)
    return img


def s_city(t, d):
    img = city_frame(t / d * 0.5).copy()
    s = "Abu Dhabi  ·  Rathri 2:13"
    n = int(len(s) * prog(t, 0.8, 2.6))
    text(img, (120, 980), s[:n], font(BOLD, 56), WHITE, 1.0, anchor="lm")
    edges(img, t, d)
    return img


def blink(t):
    return any(abs(t - b) < 0.07 for b in (1.1, 3.4, 5.6))


def s_control(t, d):
    glitch = prog(t, 3.0, 3.2) * (1 - prog(t, 4.4, 4.6))
    blue = prog(t, 6.2, 8.0)
    img = control_room(t, glitch, blue)
    look = 1.0 if t > 2.6 else 0.0
    ch = person("uniform", blink=blink(t), look=look, mouth="open" if 4.2 < t < 5.2 and int(t * 8) % 2 else "smile",
                arm_r=(8, 6) if t < 5.5 else (8 + 60 * prog(t, 5.5, 6.2), 10))
    place(img, ch, 560, 1010, 0.66)
    bubble(img, 520, 230, "Ithenthaa...?", prog(t, 4.0, 4.4), tail_x=560)
    caption(img, "Control room-il Fazlu, night shift-il", prog(t, 0.4, 0.9) * (1 - prog(t, 2.6, 3.0)))
    edges(img, t, d, fout=0.01)
    return img


def s_surge(t, d):
    blue = 1.0
    img = control_room(t + 8, 0, blue)
    reach = ease_out(prog(t, 0, 0.6))
    glow_e = prog(t, 3.6, 4.4)
    ch = person("uniform", look=1.0, mouth="open" if t < 3.5 else "firm", arm_r=(68 + 22 * reach, 6), eyes_glow=glow_e)
    # aura
    if t > 3.6:
        aura = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        k = 0.6 + 0.4 * math.sin(t * 8)
        ImageDraw.Draw(aura).ellipse((340, 160, 780, 1040), fill=CYAN + (int(110 * k * glow_e),))
        img.alpha_composite(aura.filter(ImageFilter.GaussianBlur(60)))
    place(img, ch, 560, 1010, 0.66)
    hand = (560 + 0.66 * (112 + 290 * math.sin(math.radians(90))) - 30, 1010 - 0.66 * 1240 + 0.66 * 520)
    if 0.5 < t < 3.6:
        n = 3 if t > 2 else 2
        for k in range(n):
            lightning(img, (870 + k * 300, 260 + (k % 2) * 220), hand, int(t * 12) + k * 7, 0.9, 5)
    if t > 3.6:  # particles rising
        lay = ImageDraw.Draw(img)
        rnd = random.Random(5)
        for i in range(40):
            px = 400 + rnd.uniform(0, 320)
            py = 1000 - ((t - 3.6) * rnd.uniform(120, 260) + rnd.uniform(0, 600)) % 900
            r = rnd.choice([3, 4, 6])
            lay.ellipse((px - r, py - r, px + r, py + r), fill=CYAN + (200,))
    flash(img, 1 - prog(t, 3.45, 4.2) if t > 3.45 else 0)
    caption(img, "Oru puthiya shakthi ullil kayari...", prog(t, 4.6, 5.1))
    img = shake(img, 14 * prog(t, 0.6, 1.0) * (1 - prog(t, 3.4, 3.6)), t)
    fade(img, ease_in(prog(t, d - 0.3, d)))
    return img


def s_transform(t, d):
    img = control_room(0, 0, 0.35)
    fade(img, 0.55)
    scan = ease_io(prog(t, 0.6, 3.2))
    uni = person("uniform", look=0, mouth="firm", eyes_glow=1.0, arm_r=(30, 10), arm_l=(30, 10))
    suit = person("suit", look=0, mouth="firm", mask=True, emblem=1.0, cape=prog(t, 3.0, 4.0),
                  cape_phase=t * 3, arm_r=(30, 10), arm_l=(30, 10))
    cut = int(CH * (1 - scan))
    comb = uni.copy()
    if cut < CH:
        comb.paste(suit.crop((0, cut, CW, CH)), (0, cut))
        comb.alpha_composite(Image.new("RGBA", (CW, CH), (0, 0, 0, 0)))
    if 3.2 < t:
        comb = suit
    aura = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(aura).ellipse((W / 2 - 300, 120, W / 2 + 300, 1060), fill=CYAN + (int(90 + 40 * math.sin(t * 6)),))
    img.alpha_composite(aura.filter(ImageFilter.GaussianBlur(70)))
    place(img, comb, W / 2, 1040, 0.78)
    if 0.6 < t < 3.2:  # scan line
        y = 1040 - 0.78 * CH + 0.78 * cut
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).rectangle((W / 2 - 330, y - 6, W / 2 + 330, y + 6), fill=WHITE + (255,))
        img.alpha_composite(glow_layer(lay, 20, 2.0))
        img.alpha_composite(lay)
    flash(img, 1 - prog(t, 3.2, 3.8) if t > 3.2 else 0, CYAN)
    p = ease_out(prog(t, 4.4, 5.2))
    text(img, (W / 2 - 520, 470), "NIGHT", font(BOLD, 150), (230, 244, 255), p, glow=True)
    text(img, (W / 2 + 520, 470), "GUARD", font(BOLD, 150), (230, 244, 255), p, glow=True)
    caption(img, "Night Guard janichu.", prog(t, 5.4, 5.9))
    edges(img, t, d, fin=0.2)
    return img


def s_alert(t, d):
    if t < 4.2:
        img = PARKING.copy()
        tx = 600 + 260 * prog(t, 0, 4.2)
        th = person("thief", walk=t * 7, bob=abs(math.sin(t * 7)) * 8, arm_l=(12, 8), bag=True, look=1.0)
        place(img, th, tx, 960, 0.55)
        # CCTV look
        gray = img.convert("L").convert("RGBA")
        img = Image.blend(img, gray, 0.55)
        d0 = ImageDraw.Draw(img)
        rnd = random.Random(int(t * 30))
        for _ in range(30):
            yy = rnd.randint(0, H)
            d0.line((0, yy, W, yy), fill=(255, 255, 255, 30), width=1)
        d0.rectangle((30, 30, W - 30, H - 30), outline=(240, 240, 240), width=4)
        d0.text((70, 60), "CAM 07  ·  PARKING", font=font(BOLD, 46), fill=WHITE)
        d0.text((W - 70, 60), "02:14:37", font=font(BOLD, 46), fill=WHITE, anchor="ra")
        if int(t * 3) % 2 == 0:
            d0.rounded_rectangle((W / 2 - 170, 50, W / 2 + 170, 130), radius=16, fill=RED)
            d0.text((W / 2, 90), "ALERT", font=font(BOLD, 54), fill=WHITE, anchor="mm")
        edges(img, t, d, fout=0.01)
        return img
    # flying across the city
    tt = t - 4.2
    img = city_frame(0.3 + 0.4 * prog(tt, 0, 5.8)).copy()
    x = -300 + (W + 600) * ease_io(prog(tt, 0.2, 5.2))
    y = 420 + 80 * math.sin(tt * 1.5)
    fly = person("suit", mask=True, emblem=1.0, cape=1.0, cape_phase=tt * 9, arm_r=(172, 0), arm_l=(172, 0), mouth="firm")
    trail = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(trail)
    for k in range(18):
        tx = x - 40 - k * 40
        td.ellipse((tx - 22 + k, y - 22 + k, tx + 22 - k, y + 22 - k), fill=CYAN + (max(0, 200 - k * 11),))
    img.alpha_composite(glow_layer(trail, 14, 1.2))
    img.alpha_composite(trail)
    place(img, fly, x, y + 220, 0.62, shadow=False, rotate=-90)
    caption(img, "Night Guard parakkunnu!", prog(tt, 1.0, 1.5) * (1 - prog(tt, 4.6, 5.0)))
    fade(img, ease_in(prog(t, d - 0.35, d)))
    return img


def s_confront(t, d):
    img = PARKING.copy()
    land = ease_in(prog(t, 0.4, 1.0))
    hero_y = -200 + (1000 + 200) * land
    frozen = t > 2.0
    th_x = 1180
    th = person("thief", look=-1.0 if t > 1.2 else 1.0, arm_l=(12 + 80 * prog(t, 1.3, 1.6), 30), arm_r=(8 + 70 * prog(t, 1.3, 1.6), 30),
                bag=t < 1.8, mouth="open" if t > 1.2 else "smile")
    if t >= 1.8:  # dropped bag
        dd = ImageDraw.Draw(img)
        by = min(990, 900 + 300 * prog(t, 1.8, 2.1))
        dd.rounded_rectangle((th_x - 210, by - 60, th_x - 120, by + 10), radius=18, fill=(120, 84, 50))
    place(img, th, th_x, 1000, 0.55)
    if frozen:  # energy ring
        k = ease_back(prog(t, 2.0, 2.5))
        ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring)
        rd.ellipse((th_x - 230 * k, 1000 - 720 * k, th_x + 230 * k, 1030), outline=CYAN + (230,), width=10)
        for i in range(12):
            a = t * 3 + i * math.pi / 6
            px, py = th_x + 230 * k * math.cos(a), 640 + 380 * k * math.sin(a)
            rd.ellipse((px - 6, py - 6, px + 6, py + 6), fill=WHITE)
        img.alpha_composite(glow_layer(ring, 14, 1.6))
        img.alpha_composite(ring)
    if t > 1.4:
        lightning(img, (640, 560), (th_x - 60, 640), int(t * 10), 0.6 * (1 - prog(t, 2.4, 2.8)), 5)
    hero = person("suit", mask=True, emblem=1.0, cape=1.0, cape_phase=t * 4, mouth="open" if 3.4 < t < 4.6 and int(t * 8) % 2 else "firm",
                  arm_r=(90, 0) if t > 1.3 else (150, 20), arm_l=(30, 10), look=1.0)
    place(img, hero, 520, hero_y, 0.6, shadow=land >= 1)
    if 1.0 <= t < 1.6:  # impact ring
        k = prog(t, 1.0, 1.6)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).ellipse((520 - 380 * k, 1000 - 60 * k, 520 + 380 * k, 1000 + 60 * k), outline=CYAN + (int(255 * (1 - k)),), width=12)
        img.alpha_composite(glow_layer(lay, 10, 1.5))
        img.alpha_composite(lay)
    bubble(img, 560, 170, "Ee city-yil ithu nadakkilla!", prog(t, 3.3, 3.7), tail_x=560, fsize=50)
    bubble(img, 1260, 240, "Sorry... sorry!", prog(t, 5.4, 5.8), tail_x=1200, fsize=50)
    img = shake(img, 16 * (prog(t, 1.0, 1.05) * (1 - prog(t, 1.05, 1.4))), t)
    edges(img, t, d)
    return img


def s_end(t, d):
    img = city_frame(0.85).copy()
    dd = ImageDraw.Draw(img)
    dd.rectangle((0, 900, W, H), fill=(10, 12, 22))
    dd.rectangle((0, 892, W, 906), fill=(30, 34, 52))
    hero = person("suit", mask=True, emblem=1.0, cape=1.0, cape_phase=t * 3, mouth="firm", arm_r=(24, 30), arm_l=(24, 30))
    aura = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(aura).ellipse((300, 250, 760, 920), fill=CYAN + (60,))
    img.alpha_composite(aura.filter(ImageFilter.GaussianBlur(60)))
    place(img, hero, 530, 905, 0.64)
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shade).rounded_rectangle((860, 250, 1730, 850), radius=60, fill=(6, 8, 18, int(200 * ease_out(prog(t, 0.4, 1.0)))))
    img.alpha_composite(shade.filter(ImageFilter.GaussianBlur(30)))
    p = ease_out(prog(t, 0.6, 1.3))
    text(img, (1290, 380), "NIGHT GUARD", font(BOLD, 120), (230, 244, 255), p, glow=True)
    p = ease_out(prog(t, 1.4, 2.0))
    text(img, (1290, 500), "Episode 2 udan varunnu...", font(MED, 54), CYAN, p)
    p = ease_out(prog(t, 2.4, 3.0))
    if p > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        a = int(255 * p)
        ld.rounded_rectangle((1290 - 210, 640, 1290 + 210, 730), radius=45, fill=RED + (a,))
        ld.polygon([(1290 - 150, 667), (1290 - 150, 703), (1290 - 122, 685)], fill=WHITE + (a,))
        ld.text((1290 + 30, 685), "Subscribe", font=font(BOLD, 46), fill=WHITE + (a,), anchor="mm")
        ld.text((1290, 790), "Fazlu  ·  AI · Mobile Video · Malayalathil", font=font(MED, 36), fill=(200, 206, 220, a), anchor="mm")
        img.alpha_composite(lay)
    edges(img, t, d, fout=1.0)
    return img


SCENES = [("title", 4.0, s_title), ("city", 5.0, s_city), ("control", 8.0, s_control), ("surge", 7.0, s_surge),
          ("transform", 8.0, s_transform), ("alert", 10.0, s_alert), ("confront", 9.0, s_confront), ("end", 6.0, s_end)]
TOTAL = sum(s[1] for s in SCENES)
STARTS = {}
_acc = 0.0
for _n, _d, _ in SCENES:
    STARTS[_n] = _acc
    _acc += _d


def frame_at(T):
    for name, d, fn in SCENES:
        if T < STARTS[name] + d or name == SCENES[-1][0]:
            return fn(T - STARTS[name], d).convert("RGB")


# ======================= sound =======================
def sound(path):
    sr = 48000
    n = int(TOTAL * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)
    rng = np.random.default_rng(1)

    def add(at, sig):
        i = int(at * sr)
        j = min(n, i + len(sig))
        if i < n:
            out[i:j] += sig[: j - i]

    def tt(dur):
        return np.arange(int(dur * sr)) / sr

    def boom(at, gain=0.8):
        x = tt(1.6)
        sig = gain * np.exp(-2.5 * x) * np.sin(2 * np.pi * (40 + 60 * np.exp(-6 * x)) * x)
        sig += gain * 0.3 * np.exp(-8 * x) * np.convolve(rng.standard_normal(len(x)), np.ones(40) / 40, "same")
        add(at, sig)

    def whoosh(at, dur=1.0, gain=0.35):
        x = tt(dur)
        nz = np.convolve(rng.standard_normal(len(x)), np.ones(30) / 30, "same")
        add(at, gain * nz * np.sin(np.pi * x / dur) ** 2)

    def beep(at, f=1000, dur=0.18, gain=0.15):
        x = tt(dur)
        add(at, gain * np.sin(2 * np.pi * f * x) * np.minimum(1, (dur - x) * 40))

    # drone bed whole film, growing at the surge and the action
    level = np.interp(t, [0, 4, 17, 21, 24, 32, 42, 51, TOTAL], [0.15, 0.12, 0.14, 0.3, 0.25, 0.22, 0.28, 0.18, 0.0])
    out += level * (np.sin(2 * np.pi * 55 * t) + 0.6 * np.sin(2 * np.pi * 82.4 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * t)))
    # pulse drum (heartbeat) from the control room to the end of the action
    for bt in np.arange(9.0, 51.0, 60 / 90):
        x = tt(0.3)
        g = 0.35 if 32 <= bt < 51 else 0.18
        add(bt, g * np.exp(-14 * x) * np.sin(2 * np.pi * (60 + 50 * np.exp(-25 * x)) * x))
    S = STARTS
    for at in (0.3, 1.6, 2.5):                          # title thunder
        boom(S["title"] + at, 0.7)
    for k in range(6):                                  # glitch crackle
        x = tt(0.08)
        add(S["control"] + 3.0 + k * 0.22, 0.25 * rng.standard_normal(len(x)))
    x = tt(3.0)                                         # surge riser
    riser = 0.25 * np.convolve(rng.standard_normal(len(x)), np.ones(12) / 12, "same") * (x / 3.0) ** 2
    riser += 0.2 * np.sin(2 * np.pi * (200 + 600 * x / 3.0) * x) * (x / 3.0)
    add(S["surge"] + 0.5, riser)
    boom(S["surge"] + 3.5, 1.0)
    x = tt(2.6)                                         # transform shimmer
    add(S["transform"] + 0.6, 0.12 * np.sin(2 * np.pi * (500 + 900 * x / 2.6) * x) * np.sin(np.pi * x / 2.6))
    boom(S["transform"] + 3.2, 0.9)
    for k, f in enumerate((523.25, 659.25, 783.99)):    # heroic chord on the title
        x = tt(2.5)
        add(S["transform"] + 4.4, 0.09 * np.exp(-0.8 * x) * np.sin(2 * np.pi * f * x))
    for k in range(6):                                  # CCTV alert
        beep(S["alert"] + 0.2 + k * 0.66)
    whoosh(S["alert"] + 4.4, 1.6, 0.4)
    whoosh(S["alert"] + 7.0, 1.4, 0.3)
    whoosh(S["confront"] + 0.3, 0.8, 0.35)
    boom(S["confront"] + 1.0, 1.0)
    x = tt(2.6)                                         # energy net hum
    add(S["confront"] + 2.0, 0.1 * np.sin(2 * np.pi * 220 * x) * (0.6 + 0.4 * np.sin(2 * np.pi * 8 * x)) * np.minimum(1, (2.6 - x) * 2))
    for k, f in enumerate((261.63, 329.63, 392.0, 523.25)):  # ending chord
        x = tt(5.0)
        add(S["end"] + 0.5, 0.08 * np.minimum(x / 0.8, 1) * np.exp(-0.4 * x) * np.sin(2 * np.pi * f * x))
    out *= np.minimum(t / 0.2, 1) * np.minimum((TOTAL - t) / 1.2, 1)
    out = out / np.max(np.abs(out)) * 0.75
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
    wav = os.path.join(WORK, "sound.wav")
    sound(wav)
    tmp = OUT.replace(".mp4", ".tmp.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", joined, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", tmp], check=True)
    os.replace(tmp, OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--frame":
        T = float(sys.argv[2])
        frame_at(T).save(os.path.join(HERE, f"ng-{T:.1f}.png"))
    else:
        render()
