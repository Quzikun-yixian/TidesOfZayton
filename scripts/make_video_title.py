#!/usr/bin/env python3
"""Build the opening title lockup for the scenic film."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H = 1920, 1080
CREAM = (246, 232, 210)
GOLD = (235, 190, 130)
RED = (166, 54, 37)
CJK_FONT = r"C:\Windows\Fonts\STSONG.TTF"
LATIN_FONT = r"C:\Windows\Fonts\georgia.ttf"


def spaced_text(draw, xy, text, font, fill, spacing, anchor_y="ls"):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill, anchor=anchor_y)
        x += draw.textlength(ch, font=font) + spacing


def text_width(draw, text, font, spacing):
    return sum(draw.textlength(ch, font=font) + spacing for ch in text) - spacing


def make_title() -> Image.Image:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # soft lower-left cinematic bed so the lockup reads over bright water
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    lower = np.clip((yy - 610) / 440.0, 0, 1) ** 1.25
    left = np.clip(1.0 - xx / 1450.0, 0, 1)
    bottom = np.clip((yy - 900) / 180.0, 0, 1) ** 1.1
    alpha = np.clip(lower * (0.22 + 0.50 * left) + bottom * 0.20, 0, 0.72)
    bed = np.zeros((H, W, 4), dtype=np.uint8)
    bed[..., 0:3] = 5
    bed[..., 3] = (alpha * 255).astype(np.uint8)
    layer = Image.alpha_composite(layer, Image.fromarray(bed, "RGBA"))

    # shadows rendered on a separate layer
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(shadow)
    title_font = ImageFont.truetype(CJK_FONT, 108)
    sub_font = ImageFont.truetype(LATIN_FONT, 25)
    seal_font = ImageFont.truetype(CJK_FONT, 40)
    sub_font_small = ImageFont.truetype(CJK_FONT, 20)

    seal_xy = (152, 782)
    seal_size = 94
    title_x = 278
    title_baseline = 876
    spaced_text(ds, (title_x + 3, title_baseline + 4), "刺桐潮生", title_font, (0, 0, 0, 230), 14)
    spaced_text(ds, (title_x + 3, 939 + 3), "TIDES OF ZAYTON", sub_font, (0, 0, 0, 210), 7.2)
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    layer = Image.alpha_composite(layer, shadow)

    draw = ImageDraw.Draw(layer, "RGBA")
    # seal — vertical 刺/桐 in a warm vermilion square
    x, y = seal_xy
    draw.rounded_rectangle([x, y, x + seal_size, y + seal_size], radius=5, fill=RED + (255,))
    draw.rounded_rectangle([x + 5, y + 5, x + seal_size - 5, y + seal_size - 5], radius=3,
                           outline=CREAM + (120,), width=1)
    for ch, cy in (("刺", y + 14), ("桐", y + 52)):
        bbox = draw.textbbox((0, 0), ch, font=seal_font)
        cw = bbox[2] - bbox[0]
        draw.text((x + seal_size / 2 - cw / 2 - bbox[0], cy), ch, font=seal_font, fill=CREAM + (248,))

    # title and subtitle
    spaced_text(draw, (title_x, title_baseline), "刺桐潮生", title_font, CREAM + (252,), 14)
    # thin golden rule between title and English line
    rule_y = 902
    draw.rectangle([title_x + 2, rule_y, title_x + 238, rule_y + 1], fill=GOLD + (165,))
    spaced_text(draw, (title_x + 2, 941), "TIDES OF ZAYTON", sub_font, GOLD + (242,), 7.2)
    # tiny subline in the far margin, echoing the web brand lockup
    draw.text((title_x + 2, 978), "宋元泉州港 · 数字复原", font=sub_font_small, fill=CREAM + (172,))
    return layer


def main():
    title = make_title()
    out = ROOT / "work" / "video_title.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    title.save(out)
    # preview over the first captured frame if available
    sample = ROOT / "work" / "video_frames" / "test_shot0.jpg"
    if sample.exists():
        bg = Image.open(sample).convert("RGBA").resize((W, H), Image.LANCZOS)
        comp = Image.alpha_composite(bg, title).convert("RGB")
        comp.save(ROOT / "work" / "video_title_preview.jpg", quality=93, subsampling=1)
    print("[title] wrote", out)


if __name__ == "__main__":
    main()
