"""Headshot crops, favicon/app icons and the default Open Graph image.

Run from the portfolio folder:  python -I scripts/brand.py
The headshot source is git-ignored in _raw/headshot-src.jpg (extracted from the
trainer CV .docx, word/media/*.jpg, 450x570).
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "_raw" / "headshot-src.jpg"
FONTS = ROOT / "node_modules" / "@fontsource-variable"
SANS = FONTS / "plus-jakarta-sans" / "files" / "plus-jakarta-sans-latin-wght-normal.woff2"
MONO = FONTS / "jetbrains-mono" / "files" / "jetbrains-mono-latin-wght-normal.woff2"

ACCENT_DARK = (15, 118, 110)     # #0f766e
ACCENT_LIGHT = (45, 212, 191)    # #2dd4bf
BG = (11, 17, 32)                # #0b1120
SURFACE = (17, 26, 46)           # #111a2e
LINE = (31, 42, 68)              # #1f2a44
INK = (229, 231, 235)            # #e5e7eb
MUTED = (154, 165, 184)          # #9aa5b8


def font(path: Path, size: int, weight: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(path), size)
    f.set_variation_by_axes([weight])
    return f


def headshot() -> Image.Image:
    src = Image.open(RAW).convert("RGB")
    # add white headroom so the hair is not clipped by a circular mask
    canvas = Image.new("RGB", (src.width, src.height + 30), (255, 255, 255))
    canvas.paste(src, (0, 30))
    square = canvas.crop((0, 0, 450, 450))
    square.save(ROOT / "src" / "assets" / "headshot.jpg", quality=90, optimize=True)
    out = ROOT / "public" / "images"
    out.mkdir(parents=True, exist_ok=True)
    square.save(out / "joyanta-sarker-joy.jpg", quality=88, optimize=True)
    return square


def icon(size: int, rounded: bool = True) -> Image.Image:
    scale = 4  # supersample for smooth edges
    s = size * scale
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    radius = int(s * 0.22) if rounded else 0
    d.rounded_rectangle((0, 0, s - 1, s - 1), radius=radius, fill=ACCENT_DARK)
    f = font(MONO, int(s * 0.46), 800)
    text = ">_"
    box = d.textbbox((0, 0), text, font=f)
    w, h = box[2] - box[0], box[3] - box[1]
    d.text(((s - w) / 2 - box[0], (s - h) / 2 - box[1] - s * 0.02), text, font=f, fill=(255, 255, 255))
    return im.resize((size, size), Image.LANCZOS)


def icons() -> None:
    pub = ROOT / "public"
    icon(180).save(pub / "apple-touch-icon.png", optimize=True)
    icon(192).save(pub / "icon-192.png", optimize=True)
    icon(512).save(pub / "icon-512.png", optimize=True)
    icon(512, rounded=False).save(pub / "icon-maskable-512.png", optimize=True)
    icon(48).save(pub / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])


def og(face: Image.Image) -> None:
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # faint dot grid
    for x in range(12, W, 24):
        for y in range(12, H, 24):
            d.point((x, y), fill=LINE)
    # accent rule
    d.rectangle((0, 0, W, 8), fill=ACCENT_LIGHT)

    eyebrow = font(MONO, 22, 600)
    name = font(SANS, 74, 800)
    sub = font(SANS, 30, 500)
    chip = font(MONO, 19, 600)

    x = 72
    d.text((x, 118), "DEVOPS ENGINEER · DHAKA, BANGLADESH", font=eyebrow, fill=ACCENT_LIGHT)
    d.text((x, 160), "Joyanta", font=name, fill=INK)
    d.text((x, 245), "Sarker Joy", font=name, fill=INK)
    d.text((x, 352), "AWS · Terraform · Docker · Kubernetes", font=sub, fill=MUTED)
    d.text((x, 394), "GitHub Actions · Argo CD · Observability", font=sub, fill=MUTED)

    # pipeline chips
    steps = ["git push", "tests", "quality gate", "image", "argo cd", "pods"]
    cx, cy = x, 486
    for i, step in enumerate(steps):
        tb = d.textbbox((0, 0), step, font=chip)
        w = tb[2] - tb[0] + 28
        d.rounded_rectangle((cx, cy, cx + w, cy + 42), radius=10, fill=SURFACE, outline=LINE, width=2)
        d.text((cx + 14, cy + 9), step, font=chip, fill=INK if i < len(steps) - 1 else ACCENT_LIGHT)
        cx += w
        if i < len(steps) - 1:
            d.line((cx + 4, cy + 21, cx + 20, cy + 21), fill=ACCENT_LIGHT, width=3)
            cx += 24

    # circular headshot with ring
    size = 300
    face_r = face.resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    fx, fy = W - size - 90, 120
    d.ellipse((fx - 8, fy - 8, fx + size + 8, fy + size + 8), outline=ACCENT_LIGHT, width=4)
    im.paste(face_r, (fx, fy), mask)

    out = ROOT / "public" / "og"
    out.mkdir(parents=True, exist_ok=True)
    im.save(out / "default.jpg", quality=86, optimize=True, progressive=True)


if __name__ == "__main__":
    face = headshot()
    icons()
    og(face)
    print("brand assets written")
