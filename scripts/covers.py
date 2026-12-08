"""Draw architecture covers for projects that have no diagram of their own.

Same visual language as the capstone figures: white canvas, rounded boxes with a
pastel fill and a coloured border, bold title + small subtitle, labelled arrows.
Run from the portfolio folder:  python -I scripts/covers.py
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "assets" / "projects"
FONTS = ROOT / "node_modules" / "@fontsource-variable"
SANS = FONTS / "plus-jakarta-sans" / "files" / "plus-jakarta-sans-latin-wght-normal.woff2"
MONO = FONTS / "jetbrains-mono" / "files" / "jetbrains-mono-latin-wght-normal.woff2"

S = 2  # supersampling factor; everything is drawn at 2x then downscaled
W, H = 1600, 1000

PAL = {
    "slate": ((71, 85, 105), (241, 245, 249), (15, 23, 42)),
    "orange": ((194, 65, 12), (255, 237, 213), (124, 45, 18)),
    "purple": ((109, 40, 217), (237, 233, 254), (76, 29, 149)),
    "blue": ((29, 78, 216), (219, 234, 254), (30, 58, 138)),
    "teal": ((15, 118, 110), (204, 251, 241), (19, 78, 74)),
    "green": ((21, 128, 61), (220, 252, 231), (20, 83, 45)),
    "yellow": ((161, 98, 7), (254, 249, 195), (113, 63, 18)),
    "white": ((148, 163, 184), (255, 255, 255), (15, 23, 42)),
}
ARROW = (71, 85, 105)
MUTED = (100, 116, 139)


def font(path: Path, size: int, weight: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(path), size * S)
    f.set_variation_by_axes([weight])
    return f


TITLE = font(SANS, 27, 750)
SUB = font(SANS, 18, 500)
GROUP = font(SANS, 22, 750)
LABEL = font(SANS, 17, 600)
CAPTION = font(MONO, 17, 500)


class Canvas:
    def __init__(self) -> None:
        self.im = Image.new("RGB", (W * S, H * S), (255, 255, 255))
        self.d = ImageDraw.Draw(self.im)

    @staticmethod
    def _s(*v: float) -> list[float]:
        return [x * S for x in v]

    def _lines(self, cx: float, top: float, lines: list[tuple[str, ImageFont.FreeTypeFont, tuple]], gap: float = 6) -> None:
        y = top
        for text, f, colour in lines:
            bb = self.d.textbbox((0, 0), text, font=f)
            w = bb[2] - bb[0]
            self.d.text((cx * S - w / 2 - bb[0], y * S - bb[1]), text, font=f, fill=colour)
            y += (bb[3] - bb[1]) / S + gap

    def _block_height(self, lines: list[tuple[str, ImageFont.FreeTypeFont, tuple]], gap: float = 6) -> float:
        total = 0.0
        for text, f, _ in lines:
            bb = self.d.textbbox((0, 0), text, font=f)
            total += (bb[3] - bb[1]) / S + gap
        return total - gap

    def group(self, x: float, y: float, w: float, h: float, label: str, colour: str, dashed: bool = False) -> None:
        border, fill, ink = PAL[colour]
        self.d.rounded_rectangle(self._s(x, y, x + w, y + h), radius=22 * S, fill=fill, outline=border, width=3 * S)
        bb = self.d.textbbox((0, 0), label, font=GROUP)
        self.d.text(((x + 24) * S - bb[0], (y + h - 22) * S - bb[3]), label, font=GROUP, fill=border)

    def box(self, x: float, y: float, w: float, h: float, title: str, subs: list[str] | str = (), colour: str = "slate") -> tuple[float, float, float, float]:
        border, fill, ink = PAL[colour]
        self.d.rounded_rectangle(self._s(x, y, x + w, y + h), radius=18 * S, fill=fill, outline=border, width=3 * S)
        subs = [subs] if isinstance(subs, str) else list(subs)
        lines = [(title, TITLE, (15, 23, 42))] + [(s, SUB, ink) for s in subs]
        bh = self._block_height(lines)
        self._lines(x + w / 2, y + (h - bh) / 2, lines)
        return (x, y, w, h)

    def cylinder(self, x: float, y: float, w: float, h: float, title: str, subs: list[str] | str = (), colour: str = "teal") -> tuple[float, float, float, float]:
        border, fill, ink = PAL[colour]
        e = 18  # ellipse half-height
        d, s = self.d, self._s
        d.rectangle(s(x, y + e, x + w, y + h - e), fill=fill)
        d.ellipse(s(x, y + h - 2 * e, x + w, y + h), fill=fill, outline=border, width=3 * S)
        d.rectangle(s(x + 2, y + e, x + w - 2, y + h - e), fill=fill)
        d.line(s(x, y + e, x, y + h - e), fill=border, width=3 * S)
        d.line(s(x + w, y + e, x + w, y + h - e), fill=border, width=3 * S)
        d.ellipse(s(x, y, x + w, y + 2 * e), fill=fill, outline=border, width=3 * S)
        subs = [subs] if isinstance(subs, str) else list(subs)
        lines = [(title, TITLE, (15, 23, 42))] + [(t, SUB, ink) for t in subs]
        bh = self._block_height(lines)
        self._lines(x + w / 2, y + 2 * e + (h - 3 * e - bh) / 2, lines)
        return (x, y, w, h)

    def arrow(self, pts: list[tuple[float, float]], label: str = "", colour: tuple = ARROW, dashed: bool = False,
              label_at: int = 0, label_dx: float = 10, label_dy: float = -28, both: bool = False) -> None:
        d = self.d
        sp = [(px * S, py * S) for px, py in pts]
        for (x1, y1), (x2, y2) in zip(sp, sp[1:]):
            if dashed:
                length = math.hypot(x2 - x1, y2 - y1)
                n = max(int(length / (14 * S)), 1)
                for i in range(0, n, 2):
                    a, b = i / n, min((i + 1) / n, 1)
                    d.line((x1 + (x2 - x1) * a, y1 + (y2 - y1) * a, x1 + (x2 - x1) * b, y1 + (y2 - y1) * b), fill=colour, width=3 * S)
            else:
                d.line((x1, y1, x2, y2), fill=colour, width=3 * S)
        self._head(sp[-2], sp[-1], colour)
        if both:
            self._head(sp[1], sp[0], colour)
        if label:
            (lx, ly) = pts[label_at]
            (nx, ny) = pts[label_at + 1]
            mx, my = (lx + nx) / 2, (ly + ny) / 2
            bb = d.textbbox((0, 0), label, font=LABEL)
            tw = (bb[2] - bb[0]) / S
            if abs(ny - ly) > abs(nx - lx):  # vertical segment: label to the right
                tx, ty = mx + label_dx, my - 10
            else:
                tx, ty = mx - tw / 2, my + label_dy
            d.text((tx * S - bb[0], ty * S - bb[1]), label, font=LABEL, fill=colour)

    def _head(self, p1: tuple[float, float], p2: tuple[float, float], colour: tuple) -> None:
        ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        size = 16 * S
        left = (p2[0] - size * math.cos(ang - 0.42), p2[1] - size * math.sin(ang - 0.42))
        right = (p2[0] - size * math.cos(ang + 0.42), p2[1] - size * math.sin(ang + 0.42))
        self.d.polygon([p2, left, right], fill=colour)

    def caption(self, text: str, y: float = 950) -> None:
        bb = self.d.textbbox((0, 0), text, font=CAPTION)
        w = (bb[2] - bb[0]) / S
        self.d.text(((W - w) / 2 * S - bb[0], y * S - bb[1]), text, font=CAPTION, fill=MUTED)

    def save(self, rel: str) -> None:
        out = OUT / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        self.im.resize((W, H), Image.LANCZOS).save(out, optimize=True)
        print("wrote", out.relative_to(ROOT))


def rag() -> None:
    c = Canvas()
    c.group(370, 50, 880, 680, "Docker Compose · 4 services from one image · company server", "yellow")
    c.box(40, 110, 270, 120, "Company PDFs", ["PyMuPDF · Tesseract OCR", "English + Bangla"], "slate")
    c.cylinder(40, 370, 270, 230, "17 SQL Server", ["databases", "read-only login"], "slate")
    c.box(420, 100, 320, 120, "ingest worker", "SHA-256 change detection", "orange")
    c.cylinder(420, 300, 320, 150, "ChromaDB + BM25", "bge-m3 embeddings", "teal")
    c.box(870, 100, 340, 150, "Streamlit app", ["hybrid search + int8 ONNX rerank", "guarded text-to-SQL", "cited answer on every reply"], "blue")
    c.box(420, 530, 320, 110, "aggregates refresh", "nightly pre-computed copies", "orange")
    c.box(870, 530, 340, 110, "watcher", "hourly scheduled task", "orange")
    c.box(1300, 100, 260, 120, "Staff", ["browser · Active Directory", "LDAPS sign-in"], "white")
    c.box(1300, 330, 260, 130, "LLM API", ["Google Gemini", "provider swappable"], "purple")
    c.arrow([(310, 170), (420, 170)], "files")
    c.arrow([(580, 220), (580, 300)], "chunks + vectors", label_dx=12)
    c.arrow([(740, 375), (960, 375), (960, 250)], "retrieve", label_at=0)
    c.arrow([(310, 480), (1120, 480), (1120, 250)], "read-only SQL", label_at=0, label_dy=8)
    c.arrow([(310, 585), (420, 585)])
    c.arrow([(1300, 160), (1210, 160)], "ask")
    c.arrow([(1210, 215), (1255, 215), (1255, 395), (1300, 395)], "prompt + context", label_at=1, label_dx=12)
    c.group(40, 770, 1520, 140, "", "green")
    c.d.text((70 * S, 795 * S), "Release gate", font=TITLE, fill=(15, 23, 42))
    c.d.text((70 * S, 838 * S), "475 pytest tests  ·  62-case golden set: 90% correct, 98% faithful, 96% retrieval hit",
             font=SUB, fill=PAL["green"][2])
    c.d.text((70 * S, 868 * S), "any release whose quality drops by more than 5 points is blocked  ·  14 releases in two weeks",
             font=SUB, fill=PAL["green"][2])
    c.caption("Python · Streamlit · ChromaDB · BM25 · bge-m3 · ONNX · Gemini · Docker Compose")
    c.save("bitopi-knowledge-assistant-rag/cover.png")


def vistaq() -> None:
    c = Canvas()
    c.box(60, 120, 330, 150, "Admin portal", ["Next.js", "targets · tasks · reports"], "blue")
    c.box(635, 120, 330, 150, ".NET Core Web API", ["REST · line-wise DHU", "aggregation"], "orange")
    c.cylinder(1210, 95, 330, 210, "SQL Server", ["30 tables: styles, QC,", "defects, cutting, plans"], "teal")
    c.arrow([(390, 195), (635, 195)], "REST", both=True)
    c.arrow([(965, 195), (1210, 195)], "", both=True)
    c.group(60, 420, 1480, 420, "Factory floor · 120 production lines · 3 factories", "yellow")
    c.box(140, 490, 520, 200, "Line tablets", ["Flutter Android app", "defects · rejects · rework · WIP"], "teal")
    c.box(940, 490, 520, 200, "Floor dashboards", ["Kotlin Android TV", "live line-wise DHU + production"], "purple")
    c.arrow([(400, 490), (400, 360), (720, 360), (720, 270)], "inspections", label_at=1)
    c.arrow([(880, 270), (880, 360), (1200, 360), (1200, 490)], "live DHU", label_at=1)
    c.d.text((140 * S, 720 * S), "DHU = defects ÷ units inspected × 100", font=LABEL, fill=PAL["yellow"][2])
    c.caption("VistaQ · Next.js · Flutter · Kotlin (Android TV) · .NET Core Web API · SQL Server")
    c.save("vistaq-dhu-monitoring/cover.png")


def bis() -> None:
    c = Canvas()
    c.box(60, 150, 260, 120, "Staff", "browser", "white")
    c.group(400, 60, 1140, 560, "Bitopi on-premise servers", "yellow")
    c.box(450, 140, 320, 150, "BIS web app", ["Next.js / React"], "blue")
    c.box(860, 140, 320, 150, "BIS API", [".NET Core Web API"], "orange")
    c.cylinder(1250, 110, 250, 220, "SQL Server", ["schemas +", "reporting queries"], "teal")
    c.box(1250, 420, 250, 130, "Python jobs", ["data processing", "and migration"], "slate")
    c.arrow([(320, 210), (450, 210)])
    c.arrow([(770, 215), (860, 215)], "REST")
    c.arrow([(1180, 215), (1250, 215)], both=True)
    c.arrow([(1375, 420), (1375, 330)])
    c.group(60, 680, 1480, 200, "Warehouses · 3 sites", "teal")
    c.box(140, 715, 420, 110, "Bimob app", "Flutter · factory operations", "white")
    c.box(640, 715, 420, 110, "PPC app", "Flutter · pre-production stores", "white")
    c.arrow([(350, 715), (350, 650), (1000, 650), (1000, 290)], "REST APIs", label_at=2)
    c.arrow([(850, 715), (850, 650)])
    c.caption("BIS (Bitopi Information System) · team lead · from requirements to live on-prem deployment")
    c.save("bis-erp/cover.png")


def compose() -> None:
    c = Canvas()
    c.box(30, 470, 260, 140, "Browser", "localhost:8088", "white")
    c.group(450, 340, 1090, 420, "docker compose · app-network", "blue")
    c.box(520, 450, 380, 180, "nginx-proxy", ["nginx:alpine", "listens :80", "only published port"], "green")
    c.box(1080, 450, 380, 180, "express-app", ["Node.js / Express", "PORT=5000", "not published"], "orange")
    c.arrow([(290, 540), (520, 540)], "8088:80", label_dy=-30)
    c.arrow([(900, 540), (1080, 540)], "app:5000")
    c.box(1080, 150, 380, 120, "Docker Hub", "joyantasarkerjoy/express-nginx-app:v1", "purple")
    c.box(520, 150, 380, 120, "Developer", "docker build · docker push", "white")
    c.arrow([(900, 210), (1080, 210)], "push v1")
    c.arrow([(1270, 270), (1270, 450)], "image pull", label_dx=12)
    c.caption("Dockerfile · Docker Compose · Nginx reverse proxy · versioned images on Docker Hub", y=850)
    c.save("express-nginx-docker-compose/cover.png")


if __name__ == "__main__":
    rag()
    vistaq()
    bis()
    compose()
