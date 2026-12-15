"""Cinematic post-processing for the Cycles stills (pure Pillow + numpy)."""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


def srgb_to_lin(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def grade_image(img, bloom=0.20, contrast=0.14, saturation=1.09, warmth=0.045, shadow_teal=0.04,
                vignette=0.26, grain=0.007, exposure=0.0, bloom_threshold=0.72, clarity=0.10):
    arr = np.asarray(img.convert("RGB"), dtype=np.float64) / 255.0
    h, w = arr.shape[:2]
    # ---------------- exposure ----------------
    if exposure != 0.0:
        arr = np.clip(arr * (2.0 ** exposure), 0, 1)
    # ---------------- soft highlight bloom ----------------
    if bloom > 0:
        lum = arr @ np.array([0.2126, 0.7152, 0.0722])
        mask = np.clip((lum - bloom_threshold) / max(1e-4, 1 - bloom_threshold), 0, 1) ** 1.2
        blur_src = np.clip(arr * mask[..., None], 0, 1)
        # work at half resolution for a soft, large-radius glow
        small = Image.fromarray((blur_src * 255).astype(np.uint8)).resize((w // 2, h // 2), Image.BILINEAR)
        r1 = max(2.0, w / 170.0)
        small = small.filter(ImageFilter.GaussianBlur(r1))
        halo = np.asarray(small.resize((w, h), Image.BICUBIC), dtype=np.float64) / 255.0
        arr = 1 - (1 - arr) * (1 - np.clip(halo * bloom, 0, 1))
    # ---------------- local contrast / clarity ----------------
    if clarity > 0:
        u8 = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
        blurc = u8.filter(ImageFilter.GaussianBlur(max(1.0, w / 520.0)))
        ba = np.asarray(blurc, dtype=np.float64) / 255.0
        arr = np.clip(arr + (arr - ba) * clarity, 0, 1)
    # ---------------- filmic contrast S-curve ----------------
    if contrast > 0:
        # smooth S curve pivoted at mid grey
        x = np.clip(arr, 0, 1)
        curve = x * x * (3 - 2 * x)
        arr = np.clip(x * (1 - contrast) + curve * contrast, 0, 1)
    # ---------------- teal shadows / warm highlights ----------------
    lum = (arr @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
    shadow_w = np.clip(1.0 - lum * 2.2, 0, 1) ** 1.5
    high_w = np.clip((lum - 0.45) * 1.8, 0, 1) ** 1.2
    # lift blue-green in the shadows (split-tone)
    arr[..., 0] += shadow_w[..., 0] * (-shadow_teal * 0.45)
    arr[..., 1] += shadow_w[..., 0] * (shadow_teal * 0.55)
    arr[..., 2] += shadow_w[..., 0] * (shadow_teal * 0.95)
    # warm the highlights
    arr[..., 0] += high_w[..., 0] * warmth
    arr[..., 1] += high_w[..., 0] * warmth * 0.45
    arr[..., 2] += high_w[..., 0] * (-warmth * 0.45)
    arr = np.clip(arr, 0, 1)
    # ---------------- saturation ----------------
    if saturation != 1.0:
        lum = (arr @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
        arr = np.clip(lum + (arr - lum) * saturation, 0, 1)
    # ---------------- vignette ----------------
    if vignette > 0:
        yy, xx = np.mgrid[0:h, 0:w]
        nx = (xx - w / 2) / (w / 2)
        ny = (yy - h / 2) / (h / 2)
        r = np.sqrt(nx * nx * 0.85 + ny * ny * 0.65)
        vig = 1.0 - vignette * np.clip((r - 0.45) / 0.85, 0, 1) ** 1.7
        arr = arr * vig[..., None]
    # ---------------- fine film grain ----------------
    if grain > 0:
        rng = np.random.default_rng(12345 + w + h)
        n = rng.normal(0, grain, (h, w, 1))
        # grain slightly stronger in midtones/shadows
        arr = np.clip(arr + n * (1.0 - arr * 0.35), 0, 1)
    return Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")


def process_file(src, dst, max_side=None, quality=92, **kw):
    img = Image.open(src).convert("RGB")
    out = grade_image(img, **kw)
    if max_side and max(out.size) > max_side:
        s = max_side / max(out.size)
        out = out.resize((round(out.size[0] * s), round(out.size[1] * s)), Image.LANCZOS)
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    out.save(dst, quality=quality, subsampling=1, optimize=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--max-side", type=int, default=None)
    ap.add_argument("--quality", type=int, default=92)
    args = ap.parse_args()
    process_file(args.src, args.dst, args.max_side, args.quality)


if __name__ == "__main__":
    main()
