"""Branded 1200x630 Open Graph cards for every project and article.

Run from the portfolio folder after adding or renaming a project or post:
    python -I scripts/og_cards.py
Writes public/og/projects/<id>.jpg and public/og/blog/<id>.jpg. Pages use the
card when it exists and fall back to a resized cover image when it does not.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))  # `python -I` leaves the script folder off sys.path
from brand import ACCENT_LIGHT, BG, INK, LINE, MONO, MUTED, SANS, SURFACE, font

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "src" / "content"
HEADSHOT = ROOT / "src" / "assets" / "headshot.jpg"
OUT = ROOT / "public" / "og"
W, H = 1200, 630
SITE_LABEL = "portfolio.tourwithjoy.com"  # change together with `site` in astro.config.mjs

KIND = {"work": "WORK", "capstone": "CAPSTONE", "course-lab": "COURSE LAB"}


def frontmatter(md: Path) -> dict[str, str]:
    """Read the flat `key: value` lines of a Markdown file's frontmatter (no YAML library needed)."""
    text = md.read_text(encoding="utf-8")
    block = text.split("---", 2)[1]
    data: dict[str, str] = {}
    for line in block.splitlines():
        m = re.match(r'^([A-Za-z]+):\s*(.*)$', line)
        if m and m.group(2):
            data[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return data


def wrap(draw: ImageDraw.ImageDraw, text: str, f, width: int) -> list[str]:
    lines: list[str] = []
    cur = ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=f) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def circle(img: Image.Image, size: int) -> tuple[Image.Image, Image.Image]:
    face = img.resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    return face, mask.resize((size, size), Image.LANCZOS)


def card(eyebrow: str, title: str, cover: Path, out: Path) -> None:
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    for x in range(12, W, 24):
        for y in range(12, H, 24):
            d.point((x, y), fill=LINE)
    d.rectangle((0, 0, W, 8), fill=ACCENT_LIGHT)

    # right: cover in a white frame on a surface mat
    box = (650, 64, 1144, 566)
    d.rounded_rectangle(box, radius=22, fill=SURFACE, outline=LINE, width=2)
    inner = (box[0] + 16, box[1] + 16, box[2] - 16, box[3] - 16)
    d.rounded_rectangle(inner, radius=14, fill=(255, 255, 255))
    pic = Image.open(cover).convert("RGB")
    pad = 14
    max_w, max_h = inner[2] - inner[0] - 2 * pad, inner[3] - inner[1] - 2 * pad
    scale = min(max_w / pic.width, max_h / pic.height)
    pic = pic.resize((max(1, round(pic.width * scale)), max(1, round(pic.height * scale))), Image.LANCZOS)
    px = inner[0] + (inner[2] - inner[0] - pic.width) // 2
    py = inner[1] + (inner[3] - inner[1] - pic.height) // 2
    im.paste(pic, (px, py))

    # left: eyebrow, title, byline
    x, col = 64, 540
    d.text((x, 76), eyebrow, font=font(MONO, 20, 600), fill=ACCENT_LIGHT)
    for size in (52, 48, 44, 40, 37, 34):
        tf = font(SANS, size, 800)
        lines = wrap(d, title, tf, col)
        line_h = int(size * 1.18)
        if len(lines) * line_h <= 330:
            break
    y = 124
    for line in lines:
        d.text((x, y), line, font=tf, fill=INK)
        y += line_h

    face, mask = circle(Image.open(HEADSHOT).convert("RGB"), 64)
    by = H - 64 - 64
    d.ellipse((x - 3, by - 3, x + 67, by + 67), outline=ACCENT_LIGHT, width=2)
    im.paste(face, (x, by), mask)
    d.text((x + 84, by + 4), "Joyanta Sarker Joy", font=font(SANS, 26, 700), fill=INK)
    d.text((x + 84, by + 38), f"DevOps Engineer · {SITE_LABEL}", font=font(MONO, 17, 500), fill=MUTED)

    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=86, optimize=True, progressive=True)


def main() -> None:
    n = 0
    for md in sorted((CONTENT / "projects").glob("[!_]*.md")):
        fm = frontmatter(md)
        if fm.get("draft") == "true":
            continue
        origin = fm.get("origin", "").split("·")[0].strip().upper()
        eyebrow = f"{KIND.get(fm.get('kind', ''), 'PROJECT')} · {origin}" if origin else "PROJECT"
        card(eyebrow, fm["title"], (md.parent / fm["cover"]).resolve(), OUT / "projects" / f"{md.stem}.jpg")
        n += 1
    for md in sorted((CONTENT / "posts").glob("[!_]*.md")):
        fm = frontmatter(md)
        if fm.get("draft") == "true" or "cover" not in fm:
            continue
        card(f"ARTICLE · {fm.get('pubDate', '')[:4]}", fm["title"], (md.parent / fm["cover"]).resolve(), OUT / "blog" / f"{md.stem}.jpg")
        n += 1
    print(f"{n} cards written to {OUT}")


if __name__ == "__main__":
    main()
