"""Asset pipeline for the portfolio.

Copies ONLY curated images from E:\\DevSecOps\\Assignments into src/assets,
redacting IPs/hostnames and cropping browser chrome on the way.
Run from the portfolio folder:  python -I scripts/assets.py [--check]

--check  only prints source dimensions and writes zoomed verification crops
         of every redaction box into _raw/checks (git-ignored).
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(r"E:\DevSecOps\Assignments")
CAP = SRC / "Capstan Project" / "book"
OUT = ROOT / "src" / "assets" / "projects"
CHECKS = ROOT / "_raw" / "checks"
# The source diagrams were drawn with matplotlib, so its bundled DejaVu fonts match them.
MPL_FONTS = Path(sys.base_prefix) / "Lib" / "site-packages" / "matplotlib" / "mpl-data" / "fonts" / "ttf"

# Left out on purpose because they show public, pod or Service IP addresses:
#   fig13-request-path.png, 11-01-all-ready.png (capstone), request-flow.png (Module 14).

# Lines of diagram text that are blanked and redrawn with the address generalised.
# destination -> [(blank box, text, anchor xy, anchor, font file, size, colour)]
TEXT_FIXES: dict[str, list[tuple[tuple[int, int, int, int], str, tuple[int, int], str, str, float, tuple[int, int, int]]]] = {
    "aws-vpc-reverse-proxy-tls/cover.png": [
        ((820, 490, 1250, 513), "Public IP  •  Private 10.0.1.x", (1039, 508), "ms", "DejaVuSans.ttf", 17, (35, 47, 62)),
        ((1297, 800, 1452, 816), "10.0.2.x:5000", (1295, 815), "ls", "DejaVuSans-Bold.ttf", 16, (199, 81, 31)),
        ((885, 1053, 1195, 1079), "Private 10.0.2.x  •  NO public IP", (1039, 1072), "ms", "DejaVuSans.ttf", 17, (35, 47, 62)),
    ],
}

# (source, destination relative to OUT, redaction boxes [(box, fill)], crop box or None)
JOBS: list[tuple[Path, str, list[tuple[tuple[int, int, int, int], tuple[int, int, int]]], tuple[int, int, int, int] | None]] = [
    # --- Capstone: GitOps on Kubernetes ---
    (CAP / "figures" / "fig20-commit-to-pod.png", "gitops-kubernetes-cicd-capstone/cover.png", [], None),
    (CAP / "figures" / "fig01-big-picture.png", "gitops-kubernetes-cicd-capstone/big-picture.png",
     [((786, 1636, 1032, 1693), None)], None),
    (CAP / "figures" / "fig15-ci-jobs.png", "gitops-kubernetes-cicd-capstone/ci-jobs.png", [], None),
    (CAP / "figures" / "fig18-argocd-loop.png", "gitops-kubernetes-cicd-capstone/argocd-loop.png", [], None),
    (CAP / "figures" / "fig21-rollback.png", "gitops-kubernetes-cicd-capstone/rollback.png", [], None),
    (CAP / "figures" / "fig22-failed-gate.png", "gitops-kubernetes-cicd-capstone/failed-gate.png", [], None),
    (CAP / "screenshots" / "12-08-gate-fail-run.png", "gitops-kubernetes-cicd-capstone/gate-fail-run.png", [], (0, 88, 1895, 955)),
    # --- AWS Auto Scaling + Blue/Green CI/CD (Bitopi work, documented as Module 9) ---
    (SRC / "Module-9 New folder" / "diagrams" / "part1_architecture.png", "aws-autoscaling-bluegreen-cicd/cover.png", [], None),
    (SRC / "9_Module_Assignment" / "diagrams" / "part2_cicd_architecture.png", "aws-autoscaling-bluegreen-cicd/cicd-pipeline.png",
     [((2750, 1553, 2933, 1591), None)], None),
    # --- Kubernetes observability (Module 13) ---
    (SRC / "13_Module_Assignment" / "SS" / "15_metrics_overview.png", "kubernetes-observability-terraform/cover.png", [], (316, 85, 1910, 760)),
    # --- Docker -> Docker Hub -> Kubernetes (Modules 12 + 14) ---
    (SRC / "14_Module_Assignment" / "Module-3-deployment" / "docs" / "diagrams" / "architecture-overview.png",
     "docker-kubernetes-nodejs-deployment/cover.png", [], None),
    (SRC / "14_Module_Assignment" / "Module-3-deployment" / "docs" / "diagrams" / "cluster-components.png",
     "docker-kubernetes-nodejs-deployment/cluster-components.png", [], None),
    # --- SSC result day (Module 7) ---
    (SRC / "7_Module_Assignment" / "architecture-diagram.png", "ssc-result-day-autoscaling/cover.png", [], None),
    # --- AWS VPC reverse proxy (Bitopi work, documented as Module 4) ---
    (SRC / "4_Module_Assignment" / "architecture-diagram.png", "aws-vpc-reverse-proxy-tls/cover.png",
     [((913, 487, 1055, 514), None),
      ((1595, 589, 1729, 614), None),
      ((182, 666, 420, 703), None)], None),
]


def main() -> int:
    check_only = "--check" in sys.argv
    CHECKS.mkdir(parents=True, exist_ok=True)
    missing = 0
    for src, dst, boxes, crop in JOBS:
        if not src.exists():
            print(f"MISSING  {src}")
            missing += 1
            continue
        im = Image.open(src).convert("RGB")
        print(f"{im.width:>5}x{im.height:<5} {src.name} -> {dst}")
        for i, (box, fill) in enumerate(boxes):
            pad = (max(box[0] - 160, 0), max(box[1] - 50, 0), min(box[2] + 160, im.width), min(box[3] + 50, im.height))
            stem = dst.replace("/", "__").removesuffix(".png")
            im.crop(pad).save(CHECKS / f"{stem}.before{i}.png")
        if check_only:
            continue
        draw = ImageDraw.Draw(im)
        for box, fill in boxes:
            if fill is None:
                # background = most common colour inside the box (text covers far fewer pixels)
                colours = im.crop(box).getcolors(maxcolors=1 << 20) or []
                fill = max(colours)[1]
            draw.rectangle(box, fill=fill)
        for box, text, xy, anchor, font, size, colour in TEXT_FIXES.get(dst, []):
            fill = max(im.crop(box).getcolors(maxcolors=1 << 20) or [(0, (255, 255, 255))])[1]
            draw.rectangle(box, fill=fill)
            draw.text(xy, text, font=ImageFont.truetype(str(MPL_FONTS / font), size), fill=colour, anchor=anchor)
            stem = dst.replace("/", "__").removesuffix(".png")
            im.crop((box[0] - 120, box[1] - 40, box[2] + 120, box[3] + 40)).save(CHECKS / f"{stem}.text{box[1]}.png")
        for i, (box, fill) in enumerate(boxes):
            pad = (max(box[0] - 160, 0), max(box[1] - 50, 0), min(box[2] + 160, im.width), min(box[3] + 50, im.height))
            stem = dst.replace("/", "__").removesuffix(".png")
            im.crop(pad).save(CHECKS / f"{stem}.after{i}.png")
        if crop:
            im = im.crop(crop)
        out = OUT / dst
        out.parent.mkdir(parents=True, exist_ok=True)
        im.save(out, optimize=True)
    print(f"done, {missing} missing")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
