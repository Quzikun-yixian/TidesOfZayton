#!/usr/bin/env python3
"""Grade the raw Cycles stills, export web-size copies and a contact sheet."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from postprocess import grade_image  # noqa: E402

ITEMS = [
    # raw stem, final file stem, web key, grade overrides
    ("01_hero_tides_of_zayton", "01_hero_tides_of_zayton", "hero", dict(bloom=0.20, contrast=0.15, saturation=1.08, clarity=0.10)),
    ("02_market_on_the_quay", "02_market_on_the_quay", "quay", dict(bloom=0.18, contrast=0.14, saturation=1.07, clarity=0.10)),
    ("03_junk_against_the_sunset", "03_junk_against_the_sunset", "ship", dict(bloom=0.24, contrast=0.15, saturation=1.10, clarity=0.10, exposure=0.10)),
    ("04_maritime_trade_office", "04_maritime_trade_office", "office", dict(bloom=0.18, contrast=0.14, saturation=1.07, clarity=0.09, exposure=0.06)),
    ("05_zayton_from_above", "05_zayton_from_above", "aerial", dict(bloom=0.16, contrast=0.15, saturation=1.08, clarity=0.11, exposure=0.05)),
    ("06_two_junks_at_dusk", "06_two_junks_at_dusk", "sunset", dict(bloom=0.22, contrast=0.15, saturation=1.09, clarity=0.10, exposure=0.05)),
]

BASE = dict(bloom=0.20, contrast=0.14, saturation=1.08, warmth=0.05, shadow_teal=0.04, vignette=0.24,
            grain=0.0055, exposure=0.0, bloom_threshold=0.73, clarity=0.10)


def main(only_missing=False):
    raw_dir = ROOT / "renders" / "raw"
    fin_dir = ROOT / "renders"
    web_dir = ROOT / "web_src" / "renders"
    web_dir.mkdir(parents=True, exist_ok=True)
    done = []
    for raw_stem, fin_stem, key, overrides in ITEMS:
        src = raw_dir / f"{raw_stem}_raw.png"
        if not src.exists():
            print("[skip] missing raw", src)
            continue
        dst = fin_dir / f"{fin_stem}.jpg"
        if only_missing and dst.exists():
            done.append(fin_stem)
            continue
        img = Image.open(src).convert("RGB")
        params = dict(BASE)
        params.update(overrides)
        if key == "ship":
            params["bloom"] = 0.22
        out = grade_image(img, **params)
        out.save(dst, quality=93, subsampling=1, optimize=True)
        web = out.resize((1600, 900), Image.LANCZOS)
        web.save(web_dir / f"{key}.jpg", quality=83, subsampling=1, optimize=True)
        done.append(fin_stem)
        print("[final]", dst.name, web_dir.name + "/" + key + ".jpg")
    # contact sheet of everything available
    thumbs = []
    for raw_stem, fin_stem, key, _ in ITEMS:
        p = fin_dir / f"{fin_stem}.jpg"
        if p.exists():
            thumbs.append((p, fin_stem))
    if thumbs:
        cols, rows = 3, 2
        tw, th = 720, 405
        pad = 18
        sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * th + (rows + 1) * pad), (10, 14, 16))
        d = ImageDraw.Draw(sheet)
        try:
            font = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 20)
        except Exception:
            font = ImageFont.load_default()
        for i, (p, stem) in enumerate(thumbs[:6]):
            im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
            x = pad + (i % cols) * (tw + pad)
            y = pad + (i // cols) * (th + pad)
            sheet.paste(im, (x, y))
            d.rectangle([x, y + th - 34, x + 70, y + th], fill=(9, 13, 15))
            d.text((x + 12, y + th - 32), stem[:2], font=font, fill=(238, 200, 140))
        sheet.save(fin_dir / "00_contact_sheet.jpg", quality=90, subsampling=1)
        print("[final] contact sheet with", len(thumbs), "frames")


if __name__ == "__main__":
    main(only_missing="--only-missing" in sys.argv)
