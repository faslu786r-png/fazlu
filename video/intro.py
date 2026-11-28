"""Render the Fazlu channel intro (1920x1080, 30 fps, 6 s) to video/fazlu-intro.mp4.

Frames are drawn with Pillow and piped straight into ffmpeg, then a short
synthesized sound is added. Usage:  python video/intro.py [--frame SECONDS]
"""
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, DUR = 1920, 1080, 30, 6.0
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "fazlu-intro.mp4")

BG = (13, 13, 15)
RED = (255, 59, 48)
TEXT = (242, 239, 233)
MUTED = (161, 157, 150)

F_BOLD = os.path.join(HERE, "fonts", "Poppins-Bold.ttf")
F_MED = os.path.join(HERE, "fonts", "Poppins-Medium.ttf")
title_font = ImageFont.truetype(F_BOLD, 230)
tag_font = ImageFont.truetype(F_MED, 54)
btn_font = ImageFont.truetype(F_BOLD, 44)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def prog(t, start, end):
    return clamp((t - start) / (end - start))


def ease_out(x):
    return 1 - (1 - x) ** 3


def ease_back(x):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


# Pre-render the soft red glow once.
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse((W * 0.18, H * 0.05, W * 0.82, H * 0.95), fill=RED + (70,))
glow = glow.filter(ImageFilter.GaussianBlur(160))

# Layout: [play icon] [Fazlu][.] centred as one group.
ICON = 190
GAP = 60
title_w = title_font.getbbox("Fazlu")[2]
dot_r = 26
group_w = ICON + GAP + title_w + 18 + dot_r * 2
gx = (W - group_w) // 2
cy = int(H * 0.44)


def play_icon(scale):
    size = max(1, int(ICON * scale))
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = size
    ring = max(2, int(s * 0.07))
    d.ellipse((0, 0, s - 1, s - 1), outline=RED, width=ring)
    d.polygon([(s * 0.41, s * 0.31), (s * 0.41, s * 0.69), (s * 0.71, s * 0.50)], fill=RED)
    return im


def frame(t):
    img = Image.new("RGBA", (W, H), BG + (255,))

    # Glow fades in, then breathes slowly.
    g = ease_out(prog(t, 0.0, 1.2)) * (0.85 + 0.15 * math.sin(t * 2.2))
    gl = glow.copy()
    gl.putalpha(gl.getchannel("A").point(lambda a: int(a * g)))
    img.alpha_composite(gl)

    d = ImageDraw.Draw(img)

    # Play icon pops in.
    p = prog(t, 0.15, 0.75)
    if p > 0:
        ic = play_icon(ease_back(p))
        img.alpha_composite(ic, (gx + (ICON - ic.width) // 2, cy - ic.height // 2))

    # "Fazlu" slides in from the left with a fade.
    p = ease_out(prog(t, 0.45, 1.25))
    if p > 0:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        x = gx + ICON + GAP - int(80 * (1 - p))
        ld.text((x, cy), "Fazlu", font=title_font, fill=TEXT + (int(255 * p),), anchor="lm")
        img.alpha_composite(layer)

    # Red dot pops after the name.
    p = prog(t, 1.25, 1.6)
    if p > 0:
        r = dot_r * ease_back(p)
        dx = gx + ICON + GAP + title_w + 18 + dot_r
        dy = cy + 62
        d.ellipse((dx - r, dy - r, dx + r, dy + r), fill=RED)

    # Underline grows from the centre.
    p = ease_out(prog(t, 1.5, 2.3))
    if p > 0:
        half = int(group_w * 0.5 * p)
        y = cy + 165
        d.rounded_rectangle((W // 2 - half, y, W // 2 + half, y + 6), radius=3, fill=RED)

    # Tagline fades up.
    p = ease_out(prog(t, 1.8, 2.6))
    if p > 0:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.text((W // 2, cy + 250 + int(30 * (1 - p))), "AI  ·  Mobile Video  ·  Malayalathil",
                font=tag_font, fill=MUTED + (int(255 * p),), anchor="mm")
        img.alpha_composite(layer)

    # Subscribe pill pops in.
    p = prog(t, 3.0, 3.5)
    if p > 0:
        s = ease_back(p)
        bw, bh = int(420 * s), int(96 * s)
        bx, by = W // 2 - bw // 2, int(H * 0.86) - bh // 2
        d.rounded_rectangle((bx, by, bx + bw, by + bh), radius=bh // 2, fill=RED)
        if p > 0.6:
            tri = 22
            tx = W // 2 - 128
            ty = int(H * 0.86)
            d.polygon([(tx, ty - tri * 0.6), (tx, ty + tri * 0.6), (tx + tri, ty)], fill=(255, 255, 255))
            d.text((W // 2 + 22, ty), "Subscribe", font=btn_font, fill=(255, 255, 255), anchor="mm")

    # Fade to black at the end.
    p = prog(t, DUR - 0.7, DUR)
    if p > 0:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * ease_out(p)))))

    return img.convert("RGB")


def render():
    tmp = OUT.replace(".mp4", ".tmp-video.mp4")
    enc = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", tmp,
    ], stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        enc.stdin.write(frame(i / FPS).tobytes())
    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit("video encode failed")

    # Soft sound: a low swell under the logo, a bright chime on the red dot.
    audio = (
        "sine=f=110:d=6[a];[a]volume='1.0*min(t/0.6,1)*max(0,1-(t-0.6)/1.6)':eval=frame[low];"
        "sine=f=1320:d=6[b];[b]volume='0.8*gt(t,1.25)*exp(-4*max(t-1.25,0))':eval=frame[hi];"
        "sine=f=880:d=6[c];[c]volume='0.6*gt(t,3.0)*exp(-5*max(t-3.0,0))':eval=frame[sub];"
        "[low][hi][sub]amix=inputs=3:normalize=0,afade=t=out:st=5.3:d=0.7[aout]"
    )
    tmp2 = OUT.replace(".mp4", ".tmp-final.mp4")
    r = subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", tmp,
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-filter_complex", audio, "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", tmp2,
    ])
    if r.returncode != 0:
        sys.exit("audio mux failed")
    os.replace(tmp2, OUT)
    os.remove(tmp)
    print("wrote", OUT)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--frame":
        t = float(sys.argv[2])
        frame(t).save(os.path.join(HERE, f"frame-{t:.1f}.png"))
    else:
        render()
