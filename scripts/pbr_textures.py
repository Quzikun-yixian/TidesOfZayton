#!/usr/bin/env python3
"""Generate the complete procedural PBR texture library for Zayton Harbour.

Every texture is authored for this project (no downloaded assets) so the model
is self-contained and legally clean. Outputs live in ../textures.

Run:  python scripts/pbr_textures.py
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "textures"
TEX.mkdir(parents=True, exist_ok=True)

N = 1024
FONT_KAI = r"C:\Windows\Fonts\STKAITI.TTF"
FONT_SERIF = r"C:\Windows\Fonts\NotoSerifSC-VF.ttf"
FONT_SANS = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_FANG = r"C:\Windows\Fonts\simfang.ttf"


# ----------------------------------------------------------------------------
# Math helpers
# ----------------------------------------------------------------------------
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def mixc(c0, c1, t):
    c0 = np.asarray(c0, dtype=np.float64)
    c1 = np.asarray(c1, dtype=np.float64)
    if t.ndim == 2:
        t = t[..., None]
    return c0 * (1 - t) + c1 * t


def periodic_noise(n, seed, beta=1.8, aniso=(1.0, 1.0), lowcut=1.0, highcut=None):
    """Seamless spectral noise. aniso=(sx,sy) > 1 stretches features along x."""
    rng = np.random.default_rng(seed)
    white = rng.standard_normal((n, n))
    f = np.fft.fft2(white)
    fy = np.fft.fftfreq(n)[:, None] * n
    fx = np.fft.fftfreq(n)[None, :] * n
    fx = fx * aniso[0]
    fy = fy * aniso[1]
    rad = np.sqrt(fx * fx + fy * fy)
    rad[0, 0] = 1.0
    filt = 1.0 / np.power(rad, beta)
    filt[0, 0] = 0.0
    if lowcut > 0:
        filt *= 1.0 - np.exp(-(rad / lowcut) ** 2)
    if highcut is not None:
        filt *= np.exp(-(rad / highcut) ** 2)
    out = np.real(np.fft.ifft2(f * filt))
    lo, hi = np.percentile(out, [0.5, 99.5])
    return np.clip((out - lo) / (hi - lo + 1e-12), 0.0, 1.0)


def normal_from_height(h, strength=4.0):
    """Height in [0,1] -> OpenGL-style tangent normal map (wraps seamlessly)."""
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    # v runs opposite to image rows, hence +dy on the green (Y) channel.
    nx = -dx * strength * N / 256.0
    ny = dy * strength * N / 256.0
    nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx / ln, ny / ln, nz / ln], axis=-1) * 0.5 + 0.5
    return np.clip(rgb, 0, 1)


def save_rgb(name, arr, quality=92):
    arr = np.clip(arr, 0.0, 1.0)
    img = Image.fromarray((arr * 255.0 + 0.5).astype(np.uint8), "RGB")
    path = TEX / name
    if name.lower().endswith((".jpg", ".jpeg")):
        img.save(path, quality=quality, subsampling=1)
    else:
        img.save(path)
    print("  wrote", name, img.size)
    return img


def save_gray(name, arr, quality=92):
    arr = np.clip(arr, 0.0, 1.0)
    img = Image.fromarray((arr * 255.0 + 0.5).astype(np.uint8), "L")
    path = TEX / name
    if name.lower().endswith((".jpg", ".jpeg")):
        img.save(path, quality=quality)
    else:
        img.save(path)
    print("  wrote", name, img.size)
    return img


def save_pbr(name, base, rough, height, normal_strength=4.0):
    save_rgb(f"{name}_basecolor.jpg", base)
    save_gray(f"{name}_roughness.jpg", rough)
    save_rgb(f"{name}_normal.png", normal_from_height(height, normal_strength))


def uid():
    return np.linspace(0, 1, N, endpoint=False)


U, V = np.meshgrid(uid(), uid())  # V=0 is top row; v = 1-V is "up" in UV space


# ----------------------------------------------------------------------------
# Wood family
# ----------------------------------------------------------------------------
def make_wood(name, seed, base_lo, base_hi, planks=5, paint=None, rough_paint=0.5,
              tile_planks=True, wear=0.45, grain_scale=7.0, normal_strength=3.6):
    rng = np.random.default_rng(seed)
    grain1 = periodic_noise(N, seed + 1, beta=1.35, aniso=(grain_scale, 0.65), lowcut=1.0)
    grain2 = periodic_noise(N, seed + 2, beta=1.9, aniso=(grain_scale * 0.5, 1.2), lowcut=1.0)
    grain3 = periodic_noise(N, seed + 3, beta=1.0, aniso=(grain_scale * 1.7, 0.35), lowcut=3.0)
    fine = periodic_noise(N, seed + 4, beta=0.55, aniso=(2.0, 1.0), highcut=140.0)
    # long fine cracks aligned with grain
    ridge = periodic_noise(N, seed + 5, beta=1.6, aniso=(grain_scale * 2.2, 0.45), lowcut=2.0)
    cracks = 1.0 - smoothstep(0.0, 0.045, np.abs(ridge - 0.5))
    grain = 0.45 * grain1 + 0.30 * grain2 + 0.25 * grain3
    wood = mixc(base_lo, base_hi, np.clip(grain * 1.15 - 0.05, 0, 1))
    wood *= (0.86 + 0.28 * fine[..., None])
    wood *= (1.0 - 0.55 * cracks[..., None])

    seam = np.zeros((N, N))
    if tile_planks and planks > 0:
        count = V * planks
        pid = np.floor(count).astype(int) % planks
        local = count - np.floor(count)
        edge = np.minimum(local, 1 - local)
        seam = 1.0 - smoothstep(0.006, 0.036, edge)
        # per-plank tint & shift the grain so boards differ
        shift_lookup = rng.uniform(0.82, 1.14, 64)
        tint = shift_lookup[np.arange(N)[None, :] // 128 % 64]
        plank_tint = rng.uniform(0.86, 1.12, planks)[pid]
        wood *= (plank_tint * tint)[..., None]
        # butt joints staggered
        count_u = U * 2 + (pid * 0.37)
        bu = np.abs(count_u - np.round(count_u))
        butt = 1.0 - smoothstep(0.004, 0.013, bu)
        seam = np.maximum(seam, butt * 0.8)

    height = 0.35 + 0.22 * grain + 0.12 * fine - 0.30 * seam - 0.22 * cracks
    rough = 0.58 + 0.25 * (1 - grain) + 0.12 * cracks
    color = wood

    if paint is not None:
        paint_lo, paint_hi = paint
        chips = periodic_noise(N, seed + 11, beta=1.15, lowcut=4.0)
        chips2 = periodic_noise(N, seed + 12, beta=0.85, lowcut=18.0)
        flake = smoothstep(1.0 - wear - 0.16, 1.0 - wear - 0.02, chips * 0.7 + chips2 * 0.3)
        # scratches (elongated along grain)
        scr = periodic_noise(N, seed + 13, beta=1.2, aniso=(grain_scale * 2.0, 0.5), lowcut=5.0)
        scratches = smoothstep(0.70, 0.78, scr) * 0.6
        bare = np.clip(flake + scratches, 0, 1)
        pt = mixc(paint_lo, paint_hi, grain * 0.8 + 0.1)
        pt *= (0.9 + 0.2 * fine[..., None])
        pt *= (1.0 - 0.35 * seam[..., None])
        color = mixc(pt, wood, bare)
        rough = lerp(rough_paint + 0.16 * (1 - grain), rough, bare)
        height = 0.48 + 0.08 * grain + 0.05 * fine - 0.2 * seam - 0.12 * cracks - 0.11 * bare

    save_pbr(name, color, np.clip(rough, 0.25, 0.98), height, normal_strength)


# ----------------------------------------------------------------------------
# Stone family
# ----------------------------------------------------------------------------
def stone_pattern(rows, cols, seed, row_offsets=None, jitter=0.0):
    rng = np.random.default_rng(seed)
    r = np.floor(V * rows).astype(int)
    offs = np.zeros(rows)
    for i in range(rows):
        if row_offsets is not None:
            offs[i] = row_offsets[i % len(row_offsets)]
        else:
            offs[i] = (i % 2) * 0.5 + (rng.uniform(-jitter, jitter) if jitter else 0.0)
    cu = U * cols + offs[r % rows]
    c = np.floor(cu).astype(int)
    lu = cu - np.floor(cu)
    lv = V * rows - r
    return r, c, lu, lv


def make_stone_blocks(name, seed, rows=4, cols=2, base_lo=(0.36, 0.33, 0.29),
                      base_hi=(0.60, 0.56, 0.49), mortar=0.035, rough_lo=0.66,
                      rough_hi=0.92, moss=0.22, strength=5.0, block_v=1.0, flag=False):
    rng = np.random.default_rng(seed)
    r, c, lu, lv = stone_pattern(rows, cols, seed, jitter=0.16 if flag else 0.0)
    # per-block tint
    grid = rng.uniform(0.82, 1.16, (rows, cols))
    tint = grid[r % rows, c % cols]
    edge_u = np.minimum(lu, 1 - lu)
    edge_v = np.minimum(lv, 1 - lv)
    edge = np.minimum(edge_u, edge_v)
    joint = 1.0 - smoothstep(mortar * 0.55, mortar * (2.4 if flag else 1.5), edge)
    # rounded pillowed edges
    pillow = smoothstep(0.0, mortar * 4.5, edge)
    coarse = periodic_noise(N, seed + 1, beta=1.8, lowcut=1.0)
    medium = periodic_noise(N, seed + 2, beta=1.25, lowcut=2.0)
    fine = periodic_noise(N, seed + 3, beta=0.55, lowcut=10.0)
    speck = periodic_noise(N, seed + 4, beta=0.15, highcut=260.0)
    crystal = smoothstep(0.58, 0.84, speck)
    stone = mixc(base_lo, base_hi, np.clip(0.15 + 0.52 * coarse + 0.36 * medium, 0, 1))
    stone *= tint[..., None]
    stone *= (0.86 + 0.24 * fine[..., None])
    stone = mixc(stone, np.array([0.72, 0.70, 0.65]), crystal * 0.20)
    # micro cracks
    crk = periodic_noise(N, seed + 5, beta=1.5, lowcut=2.0, aniso=(1.0, 1.8))
    crack = (1 - smoothstep(0.0, 0.018, np.abs(crk - 0.52))) * 0.55
    stone *= (1 - crack[..., None])
    # weathering / water streaks
    streak = periodic_noise(N, seed + 6, beta=1.8, aniso=(1.0, 0.22), lowcut=1.5)
    stain = smoothstep(0.50, 0.82, streak)
    stone = mixc(stone, stone * np.array([0.55, 0.53, 0.46]), stain * 0.42)
    # moss in seams
    mossn = periodic_noise(N, seed + 7, beta=1.4, lowcut=2.5)
    seam_band = 1 - smoothstep(mortar * 1.2, mortar * 4.0, edge)
    moss_mask = np.clip((mossn - 0.38) * 2.4, 0, 1) * seam_band * moss
    stone = mixc(stone, np.array([0.20, 0.27, 0.12]), moss_mask)
    mortar_col = np.array([0.20, 0.18, 0.15]) * (0.8 + 0.4 * periodic_noise(N, seed + 8, beta=1.2)[..., None])
    color = mixc(stone, mortar_col, joint * 0.92)
    # edges darker due to cavity
    color *= (0.84 + 0.16 * pillow[..., None])

    height = 0.40 + 0.18 * coarse + 0.12 * medium + 0.10 * fine + 0.05 * crystal
    height = height * (0.55 + 0.45 * pillow) - joint * 0.36 - crack * 0.10
    rough = lerp(rough_lo, rough_hi, np.clip(0.25 + 0.5 * coarse + 0.3 * fine, 0, 1))
    rough = lerp(rough, 0.97, np.clip(moss_mask + joint * 0.7, 0, 1))
    save_pbr(name, color, rough, height, strength)


# ----------------------------------------------------------------------------
# Roof tile, brick, plaster
# ----------------------------------------------------------------------------
def make_roof_tile():
    n, seed = N, 201
    coarse = periodic_noise(n, seed, beta=1.6, lowcut=1.5)
    fine = periodic_noise(n, seed + 1, beta=0.7, lowcut=8.0)
    # 4 half-round tile ridges per tile, 4 overlapping courses per tile
    ridge = 0.5 + 0.5 * np.cos(U * math.tau * 4)
    groove = 1 - smoothstep(0.10, 0.34, ridge)
    course = V * 4
    lap = 1 - np.abs((course - np.floor(course)) - 0.5) * 2
    lap_line = 1 - smoothstep(0.02, 0.09, np.minimum((course - np.floor(course)), 1 - (course - np.floor(course))))
    base_lo = np.array([0.115, 0.135, 0.145])
    base_hi = np.array([0.25, 0.27, 0.26])
    col = mixc(base_lo, base_hi, np.clip(0.2 + 0.55 * coarse + 0.25 * ridge, 0, 1))
    col *= (0.86 + 0.22 * fine[..., None])
    col *= (1 - 0.40 * groove[..., None]) * (1 - 0.22 * lap_line[..., None])
    col = mixc(col, np.array([0.16, 0.24, 0.10]), smoothstep(0.68, 0.92, coarse) * 0.35)
    # lichen pale spots
    lich = smoothstep(0.68, 0.9, periodic_noise(n, seed + 3, beta=0.8, lowcut=22.0))
    col = mixc(col, np.array([0.54, 0.52, 0.43]), lich * 0.32)
    height = 0.32 + 0.36 * ridge + 0.09 * coarse + 0.05 * fine + 0.09 * lap - 0.17 * groove - 0.06 * lap_line
    rough = np.clip(0.55 + 0.25 * coarse + 0.15 * lich - 0.1 * ridge, 0.3, 0.96)
    save_pbr("roof_tile", col, rough, height, 4.2)


def make_brick():
    n, seed = N, 301
    rows, cols = 20, 5
    r = np.floor(V * rows).astype(int)
    cu = U * cols + (r % 2) * 0.5
    c = np.floor(cu).astype(int)
    lu = cu - np.floor(cu)
    lv = V * rows - r
    # edge distance expressed in tile units (tile = 1.2 m): bricks ~0.24 x 0.06 m
    edge = np.minimum(np.minimum(lu, 1 - lu) / cols, np.minimum(lv, 1 - lv) / rows)
    mortar = 1 - smoothstep(0.0025, 0.0085, edge)
    rng = np.random.default_rng(seed)
    grid = rng.uniform(0.76, 1.18, (rows, cols + 3))
    tint = grid[r % rows, c % (cols + 3)]
    coarse = periodic_noise(n, seed + 1, beta=1.5, lowcut=1.2)
    medium = periodic_noise(n, seed + 2, beta=1.0, lowcut=4.0)
    fine = periodic_noise(n, seed + 3, beta=0.5, lowcut=14.0)
    lo = np.array([0.34, 0.115, 0.070])
    hi = np.array([0.68, 0.265, 0.150])
    col = mixc(lo, hi, np.clip(0.2 + 0.55 * coarse + 0.4 * medium, 0, 1))
    col *= tint[..., None] * (0.84 + 0.28 * fine[..., None])
    # soot and age
    soot = periodic_noise(n, seed + 4, beta=1.7, aniso=(1.0, 0.35), lowcut=1.2)
    col = mixc(col, col * np.array([0.42, 0.40, 0.37]), smoothstep(0.52, 0.86, soot) * 0.5)
    # lime mortar
    mortar_col = np.array([0.62, 0.58, 0.50]) * (0.82 + 0.36 * medium[..., None])
    col = mixc(col, mortar_col, mortar * 0.94)
    col *= (1 - 0.12 * (1 - smoothstep(0.006, 0.022, edge))[..., None])
    height = 0.50 + 0.16 * coarse + 0.10 * medium + 0.08 * fine - 0.34 * mortar
    rough = 0.74 + 0.18 * medium + 0.08 * mortar
    save_pbr("red_brick", col, np.clip(rough, 0, 0.98), height, 3.6)


def make_plaster():
    n, seed = N, 401
    coarse = periodic_noise(n, seed, beta=2.0, lowcut=1.0)
    medium = periodic_noise(n, seed + 1, beta=1.4, lowcut=2.0)
    fine = periodic_noise(n, seed + 2, beta=0.65, lowcut=10.0)
    trowel = periodic_noise(n, seed + 3, beta=1.7, aniso=(3.5, 0.8), lowcut=2.0)
    base = np.array([0.74, 0.68, 0.56])
    col = base[None, None, :] * (0.80 + 0.34 * coarse[..., None]) * (0.92 + 0.16 * medium[..., None])
    # rain streaks
    streak = periodic_noise(n, seed + 4, beta=1.8, aniso=(1.0, 0.16), lowcut=1.2)
    wet = smoothstep(0.55, 0.85, streak)
    col = mixc(col, col * np.array([0.55, 0.55, 0.50]), wet * 0.45)
    # greenish mildew
    mildew = smoothstep(0.64, 0.9, periodic_noise(n, seed + 5, beta=1.3, lowcut=3.0))
    col = mixc(col, np.array([0.32, 0.36, 0.25]), mildew * 0.30)
    # cracks
    crk = periodic_noise(n, seed + 6, beta=1.9, lowcut=1.2)
    cracks = 1 - smoothstep(0.0, 0.016, np.abs(crk - 0.54))
    col *= (1 - 0.5 * cracks[..., None])
    col *= (0.92 + 0.16 * fine[..., None])
    # exposed patch at bottoms of broad trowel marks
    wear = smoothstep(0.72, 0.88, trowel) * 0.25
    col = mixc(col, np.array([0.48, 0.41, 0.31]), wear)
    height = 0.40 + 0.16 * trowel + 0.10 * coarse + 0.08 * fine - 0.30 * cracks + 0.06 * medium
    rough = np.clip(0.76 + 0.14 * medium + 0.1 * fine, 0.45, 0.98)
    save_pbr("lime_plaster", col, rough, height, 2.8)


# ----------------------------------------------------------------------------
# Fabrics, rope, bark
# ----------------------------------------------------------------------------
def weave_height(threads, seed, amp=0.5):
    u = U * threads
    v = V * threads
    iu = np.floor(u)
    iv = np.floor(v)
    wu = np.sin(math.pi * (u - iu)) ** 2
    wv = np.sin(math.pi * (v - iv)) ** 2
    over = ((iu + iv) % 2) == 0
    h = np.where(over, 0.55 * wu + 0.25 * wv, 0.25 * wu + 0.55 * wv)
    fuzz = periodic_noise(N, seed, beta=0.65, lowcut=14.0)
    return h + 0.5 * (fuzz - 0.5), fuzz


def make_fabric(name, seed, color, threads=64, weave_strength=0.7, stripes=None,
                rough=0.86, normal_strength=2.4, fade=None):
    h, fuzz = weave_height(threads, seed)
    lf = periodic_noise(N, seed + 1, beta=1.9, lowcut=1.0)
    col = np.array(color)[None, None, :] * (0.80 + 0.34 * lf[..., None]) * (0.9 + 0.2 * fuzz[..., None])
    if fade is not None:
        fade_mask = smoothstep(0.55, 0.9, periodic_noise(N, seed + 2, beta=1.5, lowcut=1.2))
        col = mixc(col, fade, fade_mask * 0.5)
    if stripes is not None:
        stripe_w = stripes.get("width", 0.5)
        s_axis = V if stripes.get("axis", "v") == "v" else U
        band = ((s_axis / stripe_w) % 1.0) < stripes.get("duty", 0.5)
        col = np.where(band[..., None], np.array(stripes["color"])[None, None, :] * (0.85 + 0.25 * lf[..., None]), col)
    height = 0.5 + weave_strength * (h - 0.5) + 0.1 * lf
    roughness = rough + 0.08 * (fuzz - 0.5)
    save_pbr(name, col, np.clip(roughness, 0, 0.99), height, normal_strength)


def make_rope():
    n, seed = N, 601
    twist = (U * 24 + V * 3.0) % 1.0
    strand = 0.5 + 0.5 * np.cos(twist * math.tau)
    fine = periodic_noise(n, seed, beta=0.7, lowcut=20.0, aniso=(6.0, 1.0))
    lf = periodic_noise(n, seed + 1, beta=1.8, lowcut=1.0)
    lo = np.array([0.35, 0.26, 0.15])
    hi = np.array([0.72, 0.58, 0.36])
    col = mixc(lo, hi, np.clip(0.25 + 0.55 * strand + 0.3 * fine, 0, 1))
    col *= (0.82 + 0.32 * lf[..., None])
    height = 0.25 + 0.55 * strand + 0.16 * fine
    rough = 0.80 + 0.15 * (1 - strand)
    save_pbr("rope", col, rough, height, 5.0)


def make_bark():
    n, seed = N, 701
    furrow = periodic_noise(n, seed, beta=1.45, aniso=(1.0, 6.5), lowcut=1.5)
    furrow2 = periodic_noise(n, seed + 1, beta=1.1, aniso=(1.0, 9.0), lowcut=4.0)
    fine = periodic_noise(n, seed + 2, beta=0.6, lowcut=16.0)
    cracks = 1 - smoothstep(0.0, 0.07, np.abs(furrow - 0.5))
    plate = smoothstep(0.25, 0.7, furrow2)
    lo = np.array([0.105, 0.085, 0.060])
    hi = np.array([0.36, 0.30, 0.22])
    col = mixc(lo, hi, np.clip(0.15 + 0.5 * plate + 0.35 * furrow2, 0, 1))
    col *= (0.84 + 0.30 * fine[..., None]) * (1 - 0.55 * cracks[..., None])
    moss = smoothstep(0.62, 0.9, periodic_noise(n, seed + 3, beta=1.4, lowcut=2.5))
    col = mixc(col, np.array([0.22, 0.30, 0.14]), moss * 0.38)
    height = 0.5 + 0.28 * plate + 0.2 * furrow2 - 0.35 * cracks + 0.08 * fine
    rough = np.clip(0.80 + 0.16 * plate, 0, 0.98)
    save_pbr("bark", col, rough, height, 6.0)


# ----------------------------------------------------------------------------
# Glazed ceramics & metals
# ----------------------------------------------------------------------------
def draw_wrapped(layer, draw_fn, shift=0.0):
    """Draw onto a layer assuming periodic; caller handles edge wrap by tiling."""
    draw_fn(layer, shift)


def make_ceramic_blue():
    n, seed = 1024, 801
    ss = 2
    big = Image.new("RGB", (n * ss, n * ss), (232, 231, 222))
    d = ImageDraw.Draw(big)
    rng = random.Random(seed)
    ink = (28, 58, 120)
    ink_soft = (70, 100, 160)
    # wrapped drawing helper
    def motif(cx, cy, fn):
        for ox in (-n * ss, 0, n * ss):
            for oy in (-n * ss, 0, n * ss):
                fn(cx + ox, cy + oy)

    step = n * ss // 4
    for gy in range(-1, 6):
        for gx in range(-1, 6):
            cx = gx * step + (gy % 2) * step // 2
            cy = gy * step
            # peony-ish flower
            def flower(x, y, r=46):
                for k in range(8):
                    a = k * math.tau / 8
                    px = x + math.cos(a) * 22
                    py = y + math.sin(a) * 22
                    d.ellipse([px - 17, py - 17, px + 17, py + 17], outline=ink, width=4)
                d.ellipse([x - r + 28, y - r + 28, x + r - 28, y + r - 28], outline=ink, width=5)
                for k in range(12):
                    a = k * math.tau / 12
                    d.ellipse([x + math.cos(a) * 9 - 4, y + math.sin(a) * 9 - 4,
                               x + math.cos(a) * 9 + 4, y + math.sin(a) * 9 + 4], fill=ink_soft)
            motif(cx, cy, flower)
            # scrolling vine
            def vine(x, y):
                for s in (-1, 1):
                    pts = []
                    for t in range(0, 25):
                        tt = t / 24.0
                        a = tt * math.pi * 1.4
                        px = x + s * (20 + 55 * tt) * math.cos(a * 0.8) + 30 * tt
                        py = y + s * 35 * math.sin(a) + (20 if s > 0 else -20)
                        pts.append((px, py))
                    d.line(pts, fill=ink_soft, width=4)
            motif(cx + step // 2, cy + step // 2, vine)
            # leaves / dots
            def dots(x, y):
                for k in range(6):
                    a = rng.random() * math.tau
                    rr = rng.uniform(45, 85)
                    d.ellipse([x + math.cos(a) * rr - 5, y + math.sin(a) * rr - 5,
                               x + math.cos(a) * rr + 5, y + math.sin(a) * rr + 5], fill=ink_soft)
            motif(cx, cy + step // 2, dots)
    # double blue rings top and bottom (on wrapped tile)
    for yy in (int(0.035 * n * ss), int(0.965 * n * ss)):
        d.line([(0, yy), (n * ss, yy)], fill=ink, width=8)
    for yy in (int(0.06 * n * ss), int(0.94 * n * ss)):
        d.line([(0, yy), (n * ss, yy)], fill=ink_soft, width=3)
    big = big.resize((n, n), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.5))
    col = np.asarray(big).astype(np.float64) / 255.0
    # subtle glaze pooling & yellowing
    lf = periodic_noise(n, seed + 1, beta=1.8, lowcut=1.2)
    col *= (0.92 + 0.12 * lf[..., None])
    # crackle
    cr = periodic_noise(n, seed + 2, beta=1.8, lowcut=1.2)
    crack = 1 - smoothstep(0.0, 0.012, np.abs(cr - 0.55))
    col *= (1 - 0.25 * crack[..., None])
    fine = periodic_noise(n, seed + 3, beta=0.7, lowcut=20.0)
    rough = np.clip(0.10 + 0.10 * lf + 0.22 * crack + 0.06 * fine, 0.04, 0.5)
    height = 0.5 + 0.10 * lf - 0.1 * crack + 0.04 * fine
    save_pbr("ceramic_blue", col, rough, height, 1.8)


def make_celadon():
    n, seed = 1024, 851
    lf = periodic_noise(n, seed, beta=1.9, lowcut=1.0)
    mf = periodic_noise(n, seed + 1, beta=1.2, lowcut=3.0)
    fine = periodic_noise(n, seed + 2, beta=0.65, lowcut=18.0)
    lo = np.array([0.40, 0.55, 0.47])
    hi = np.array([0.68, 0.79, 0.69])
    col = mixc(lo, hi, np.clip(0.25 + 0.55 * lf + 0.25 * mf, 0, 1))
    # crackle network
    c1 = periodic_noise(n, seed + 3, beta=1.7, lowcut=1.2)
    c2 = periodic_noise(n, seed + 4, beta=1.4, lowcut=3.0, aniso=(1.6, 1.0))
    crack = np.maximum(1 - smoothstep(0.0, 0.012, np.abs(c1 - 0.52)),
                       0.7 * (1 - smoothstep(0.0, 0.009, np.abs(c2 - 0.48))))
    col *= (1 - 0.38 * crack[..., None])
    col = mixc(col, np.array([0.26, 0.36, 0.28]), smoothstep(0.65, 0.9, mf) * 0.25)
    rough = np.clip(0.08 + 0.08 * lf + 0.3 * crack + 0.05 * fine, 0.04, 0.55)
    height = 0.5 + 0.15 * lf - 0.12 * crack + 0.05 * fine
    save_pbr("celadon", col, rough, height, 1.5)


def make_bronze():
    n, seed = 1024, 901
    lf = periodic_noise(n, seed, beta=1.7, lowcut=1.2)
    mf = periodic_noise(n, seed + 1, beta=1.1, lowcut=4.0)
    fine = periodic_noise(n, seed + 2, beta=0.6, lowcut=18.0)
    lo = np.array([0.16, 0.11, 0.045])
    hi = np.array([0.64, 0.45, 0.17])
    col = mixc(lo, hi, np.clip(0.2 + 0.55 * lf + 0.30 * mf, 0, 1))
    patina = smoothstep(0.62, 0.86, periodic_noise(n, seed + 3, beta=1.3, lowcut=2.5))
    col = mixc(col, np.array([0.18, 0.36, 0.28]), patina * 0.6)
    col *= (0.9 + 0.2 * fine[..., None])
    height = 0.5 + 0.15 * lf + 0.08 * mf + 0.08 * fine - 0.08 * patina
    rough = np.clip(0.28 + 0.30 * mf + 0.35 * patina + 0.15 * lf, 0.15, 0.9)
    save_pbr("bronze", col, rough, height, 2.6)


def make_iron():
    n, seed = 1024, 951
    lf = periodic_noise(n, seed, beta=1.6, lowcut=1.2)
    mf = periodic_noise(n, seed + 1, beta=1.0, lowcut=4.0)
    fine = periodic_noise(n, seed + 2, beta=0.5, lowcut=20.0)
    base = np.array([0.10, 0.105, 0.11]) * (0.7 + 0.7 * lf[..., None]) * (0.85 + 0.3 * fine[..., None])
    rust_mask = smoothstep(0.56, 0.82, periodic_noise(n, seed + 3, beta=1.35, lowcut=2.2))
    rust = mixc(np.array([0.24, 0.11, 0.05]), np.array([0.50, 0.25, 0.09]), mf)
    col = mixc(base, rust, rust_mask)
    height = 0.5 + 0.18 * lf + 0.12 * mf + 0.1 * fine + 0.08 * rust_mask
    rough = np.clip(0.45 + 0.2 * lf + 0.32 * rust_mask, 0.25, 0.95)
    save_pbr("iron", col, rough, height, 3.2)


# ----------------------------------------------------------------------------
# Terrain: grass/earth and natural cliff rock
# ----------------------------------------------------------------------------
def make_ground_grass():
    n, seed = 1024, 961
    lf = periodic_noise(n, seed, beta=2.0, lowcut=1.0)
    mf = periodic_noise(n, seed + 1, beta=1.35, lowcut=2.5, aniso=(1.4, 1.0))
    ff = periodic_noise(n, seed + 2, beta=0.7, lowcut=16.0)
    blades = periodic_noise(n, seed + 3, beta=0.95, aniso=(0.7, 2.6), lowcut=8.0)
    lo = np.array([0.10, 0.15, 0.055])
    hi = np.array([0.35, 0.40, 0.16])
    col = mixc(lo, hi, np.clip(0.15 + 0.55 * lf + 0.40 * mf, 0, 1))
    col *= (0.80 + 0.36 * blades[..., None]) * (0.88 + 0.2 * ff[..., None])
    # dry earth / dust patches
    earth = smoothstep(0.58, 0.84, periodic_noise(n, seed + 4, beta=1.65, lowcut=1.4))
    soil = np.array([0.34, 0.26, 0.16])[None, None, :] * (0.75 + 0.5 * mf[..., None])
    col = mixc(col, soil, earth * 0.72)
    # tiny flowers/dry stalks
    stalk = smoothstep(0.72, 0.86, periodic_noise(n, seed + 5, beta=0.9, aniso=(0.4, 2.0), lowcut=24.0))
    col = mixc(col, np.array([0.54, 0.46, 0.24]), stalk * 0.45)
    # dark damp hollows
    damp = smoothstep(0.68, 0.9, periodic_noise(n, seed + 6, beta=1.7, lowcut=1.4))
    col = mixc(col, np.array([0.07, 0.11, 0.055]), damp * 0.45)
    height = 0.45 + 0.22 * blades + 0.13 * mf + 0.1 * ff + 0.08 * lf
    rough = np.clip(0.84 + 0.12 * ff + 0.06 * lf, 0.55, 0.99)
    save_pbr("ground_grass", col, rough, height, 4.6)


def make_cliff_rock():
    n, seed = 1024, 971
    warp = periodic_noise(n, seed, beta=1.8, lowcut=1.2)
    strata = periodic_noise(n, seed + 1, beta=1.6, aniso=(2.2, 0.35), lowcut=1.2)
    layer = np.sin((V * 13.0 + strata * 2.4 + warp * 1.6) * math.tau)
    crackn = periodic_noise(n, seed + 2, beta=1.45, lowcut=1.6)
    cracks = 1 - smoothstep(0.0, 0.03, np.abs(crackn - 0.5))
    fine = periodic_noise(n, seed + 3, beta=0.65, lowcut=14.0)
    mf = periodic_noise(n, seed + 4, beta=1.3, lowcut=2.5)
    lo = np.array([0.16, 0.145, 0.125])
    hi = np.array([0.48, 0.43, 0.36])
    col = mixc(lo, hi, np.clip(0.25 + 0.35 * mf + 0.25 * layer + 0.2 * strata, 0, 1))
    col *= (0.84 + 0.28 * fine[..., None]) * (1 - 0.45 * cracks[..., None])
    moss = smoothstep(0.58, 0.84, periodic_noise(n, seed + 5, beta=1.5, lowcut=1.8))
    col = mixc(col, np.array([0.16, 0.23, 0.10]), moss * 0.55)
    # warm iron staining
    stain = smoothstep(0.62, 0.86, periodic_noise(n, seed + 6, beta=1.8, lowcut=1.2))
    col = mixc(col, np.array([0.36, 0.22, 0.12]), stain * 0.30)
    height = 0.45 + 0.15 * layer + 0.18 * strata + 0.13 * mf + 0.12 * fine - 0.32 * cracks
    rough = np.clip(0.78 + 0.15 * mf + 0.1 * cracks, 0.5, 0.99)
    save_pbr("cliff_rock", col, rough, height, 5.2)


# ----------------------------------------------------------------------------
# Sails with canvas stains, batten sleeves, emblem
# ----------------------------------------------------------------------------
def make_sail(name, seed, emblem=None, battens=10):
    n = 1024
    rng = np.random.default_rng(seed)
    lf = periodic_noise(n, seed, beta=1.9, lowcut=1.0)
    mf = periodic_noise(n, seed + 1, beta=1.3, lowcut=2.5)
    ff = periodic_noise(n, seed + 2, beta=0.7, lowcut=14.0)
    vv = np.linspace(0, 1, n)[:, None]
    uu = np.linspace(0, 1, n)[None, :]
    # cloth weave
    weave = 0.5 + 0.5 * np.sin(uu * n * 0.55) * np.sin(vv * n * 0.55)
    lo = np.array([0.56, 0.43, 0.25])
    hi = np.array([0.82, 0.69, 0.46])
    col = mixc(lo, hi, np.clip(0.15 + 0.55 * lf + 0.3 * mf, 0, 1))
    col *= (0.9 + 0.16 * ff[..., None]) * (0.94 + 0.09 * weave[..., None])
    # vertical panel seams
    panels = 6
    seam = np.zeros((n, n))
    for k in range(1, panels):
        d = np.abs(uu - k / panels)
        seam = np.maximum(seam, 1 - smoothstep(0.0, 0.0045, d))
    col *= (1 - 0.22 * seam[..., None])
    # horizontal batten sleeves
    batten = np.zeros((n, n))
    for k in range(1, battens):
        y = k / battens
        d = np.abs(vv - y)
        batten = np.maximum(batten, 1 - smoothstep(0.0, 0.011, d))
    col = mixc(col, col * np.array([0.62, 0.55, 0.38]), batten * 0.80)
    # stains and sun bleaching
    stain = smoothstep(0.58, 0.9, periodic_noise(n, seed + 5, beta=1.8, lowcut=1.0, aniso=(1.0, 1.4)))
    col = mixc(col, col * np.array([0.55, 0.48, 0.34]), stain * 0.5)
    # patches
    for _ in range(5):
        x0 = rng.integers(60, n - 200)
        y0 = rng.integers(60, n - 200)
        w, h = rng.integers(70, 160), rng.integers(60, 150)
        patch = np.zeros((n, n))
        patch[y0:y0 + h, x0:x0 + w] = 1
        patch = patch.astype(bool)
        col[patch] = col[patch] * rng.uniform(0.82, 1.15) + rng.uniform(-0.03, 0.03)
        border = np.zeros((n, n), bool)
        border[y0:y0 + 2, x0:x0 + w] = True
        border[y0 + h - 2:y0 + h, x0:x0 + w] = True
        border[y0:y0 + h, x0:x0 + 2] = True
        border[y0:y0 + h, x0 + w - 2:x0 + w] = True
        col[border] *= 0.58

    height = 0.45 + 0.12 * lf + 0.05 * ff + 0.08 * batten + 0.05 * seam + 0.04 * weave
    rough = np.clip(0.78 + 0.12 * mf + 0.08 * batten, 0.55, 0.97)
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(0.5))

    if emblem:
        ss = 2
        overlay = Image.new("RGBA", (n * ss, n * ss), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        cx, cy, r = int(n * ss * 0.5), int(n * ss * 0.47), int(n * ss * 0.255)
        # faded cinnabar disc
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(132, 35, 24, 205))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(74, 20, 14, 200), width=14)
        d.ellipse([cx - r + 24, cy - r + 24, cx + r - 24, cy + r - 24], outline=(220, 190, 140, 140), width=5)
        font = ImageFont.truetype(FONT_KAI, int(r * 1.22))
        text = emblem
        bbox = d.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        d.text((cx - tw / 2 - bbox[0], cy - th / 2 - bbox[1]), text, font=font, fill=(238, 216, 172, 235))
        overlay = overlay.resize((n, n), Image.LANCZOS)
        # wear the emblem
        arr = np.asarray(overlay).astype(np.float64) / 255.0
        wear_n = periodic_noise(n, seed + 9, beta=1.2, lowcut=6.0)
        arr[..., 3] *= np.clip(0.22 + 0.9 * wear_n, 0, 1)
        overlay = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGBA")
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        # darker ink weathering over print
        img = Image.blend(img, img.filter(ImageFilter.GaussianBlur(0.6)), 0.3)

    arr = np.asarray(img).astype(np.float64) / 255.0
    save_rgb(f"{name}_basecolor.jpg", arr, 95)
    save_gray(f"{name}_roughness.jpg", rough)
    save_rgb(f"{name}_normal.png", normal_from_height(height, 1.8))


# ----------------------------------------------------------------------------
# Lantern emission
# ----------------------------------------------------------------------------
def make_lantern(name, seed, base, glow, ribs=18, bg=(0.30, 0.05, 0.025)):
    n = 1024
    lf = periodic_noise(n, seed, beta=1.7, lowcut=1.5)
    ff = periodic_noise(n, seed + 1, beta=0.6, lowcut=16.0)
    u = np.linspace(0, 1, n)[None, :]
    v = np.linspace(0, 1, n)[:, None]
    rib = 0.5 + 0.5 * np.cos(u * math.tau * ribs)
    rib_line = 1 - smoothstep(0.02, 0.10, np.abs(np.sin(u * math.pi * ribs)))
    # emission is hottest mid-panel, cooler and darker at ribs and ends
    heat = (0.35 + 0.65 * rib**0.6) * (0.55 + 0.45 * np.sin(v * math.pi) ** 0.55)
    heat *= (0.82 + 0.3 * lf)
    heat = np.clip(heat * (1 - 0.55 * rib_line), 0, 1.6)
    glow_col = np.array(glow)[None, None, :] * heat[..., None]
    base_col = np.array(base)[None, None, :] * (0.65 + 0.5 * rib[..., None]) * (0.85 + 0.3 * lf[..., None])
    base_col *= (1 - 0.4 * rib_line[..., None])
    # top/bottom lacquer bands
    band = ((v < 0.085) | (v > 0.915)).astype(float)
    base_col = mixc(base_col, np.array(bg) * (0.8 + 0.4 * ff[..., None]), band * 0.96)
    glow_col = glow_col * (1 - band[..., None])
    # horizontal gold decorative stripe
    gold = ((np.abs(v - 0.5) < 0.016)).astype(float)
    base_col = mixc(base_col, np.array([0.55, 0.38, 0.12]), gold * 0.8)
    glow_col = glow_col * (1 - 0.65 * gold[..., None])
    save_rgb(f"{name}_basecolor.jpg", base_col, 93)
    save_rgb(f"{name}_emit.jpg", np.clip(glow_col, 0, 1), 95)
    save_gray(f"{name}_roughness.jpg", np.clip(0.35 + 0.25 * rib_line + 0.1 * lf, 0, 1))
    save_rgb(f"{name}_normal.png", normal_from_height(0.45 + 0.25 * rib + 0.1 * lf - 0.2 * rib_line, 2.6))


# ----------------------------------------------------------------------------
# Leaf cards (RGBA)
# ----------------------------------------------------------------------------
def make_leaf_card(name, seed, palette, flower=None, leaf_count=140, leaf_size=(26, 58),
                   shape="oval"):
    ss = 2
    S = 512 * ss
    rng = random.Random(seed)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # branch skeleton
    branches = []
    for b in range(5):
        ang = rng.uniform(0, math.tau)
        x0, y0 = S / 2, S / 2
        x1 = x0 + math.cos(ang) * rng.uniform(S * 0.25, S * 0.43)
        y1 = y0 + math.sin(ang) * rng.uniform(S * 0.25, S * 0.43)
        branches.append((x0, y0, x1, y1))
        d.line([(x0, y0), (x1, y1)], fill=(58, 41, 24, 255), width=11)
        # secondary branchlets
        for k in range(1, 5):
            t = k / 5.0
            xm = x0 + (x1 - x0) * t
            ym = y0 + (y1 - y0) * t
            a2 = ang + rng.uniform(-1.1, 1.1)
            ln = rng.uniform(S * 0.08, S * 0.20)
            d.line([(xm, ym), (xm + math.cos(a2) * ln, ym + math.sin(a2) * ln)],
                   fill=(64, 46, 26, 255), width=5)

    def leaf_poly(cx, cy, length, width, angle, col):
        pts = []
        steps = 12
        for i in range(steps + 1):
            t = i / steps
            w = math.sin(math.pi * t) ** 0.75 * width * (0.55 + 0.45 * (1 - t))
            x = t * length
            y = w
            ca, sa = math.cos(angle), math.sin(angle)
            pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
        for i in range(steps, -1, -1):
            t = i / steps
            w = math.sin(math.pi * t) ** 0.75 * width * (0.55 + 0.45 * (1 - t))
            x = t * length
            y = -w
            ca, sa = math.cos(angle), math.sin(angle)
            pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
        d.polygon(pts, fill=col)
        # midrib
        ca, sa = math.cos(angle), math.sin(angle)
        p0 = (cx + 0.08 * length * ca, cy + 0.08 * length * sa)
        p1 = (cx + 0.93 * length * ca, cy + 0.93 * length * sa)
        dark = (max(col[0] - 24, 0), max(col[1] - 26, 0), max(col[2] - 16, 0), 255)
        d.line([p0, p1], fill=dark, width=3)

    for _ in range(leaf_count):
        x0, y0, x1, y1 = rng.choice(branches)
        t = rng.uniform(0.08, 1.0)
        cx = x0 + (x1 - x0) * t + rng.uniform(-S * 0.08, S * 0.08)
        cy = y0 + (y1 - y0) * t + rng.uniform(-S * 0.08, S * 0.08)
        ang = rng.uniform(0, math.tau)
        ln = rng.uniform(*leaf_size) * ss
        wd = ln * rng.uniform(0.24, 0.36)
        c = rng.choice(palette)
        c = (max(0, min(255, c[0] + rng.randint(-14, 14))),
             max(0, min(255, c[1] + rng.randint(-16, 16))),
             max(0, min(255, c[2] + rng.randint(-12, 12))), 255)
        leaf_poly(cx, cy, ln, wd, ang, c)
    # keep the center dense, fade edge, make sure silhouette stays organic
    if flower:
        for _ in range(34):
            cx = rng.uniform(S * 0.16, S * 0.84)
            cy = rng.uniform(S * 0.14, S * 0.82)
            if math.hypot(cx - S / 2, cy - S / 2) > S * 0.40:
                continue
            for p in range(5):
                a = p * math.tau / 5 + rng.uniform(-0.1, 0.1)
                px, py = cx + math.cos(a) * 16 * ss, cy + math.sin(a) * 16 * ss
                c = rng.choice(flower)
                d.ellipse([px - 13 * ss, py - 9 * ss, px + 13 * ss, py + 9 * ss], fill=c + (255,))
            d.ellipse([cx - 6 * ss, cy - 6 * ss, cx + 6 * ss, cy + 6 * ss], fill=(246, 195, 64, 255))

    img = img.resize((512, 512), Image.LANCZOS)
    # trim alpha slightly and blur edge 0.3
    img = img.filter(ImageFilter.GaussianBlur(0.35))
    img.save(TEX / name)
    print("  wrote", name, img.size)


# ----------------------------------------------------------------------------
# Signage, plaques, cargo marks
# ----------------------------------------------------------------------------
def add_paper_noise(img, seed, strength=0.08):
    arr = np.asarray(img).astype(np.float64) / 255.0
    n = periodic_noise(512, seed, beta=1.3, lowcut=2.0)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((img.width, img.height), Image.BILINEAR)) / 255.0
    arr *= (1 - strength / 2 + strength * n[..., None])
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), img.mode)


def make_plaque(name, text, w=1024, h=320, bg=(28, 20, 14), fg=(212, 176, 104), border=(150, 110, 52),
                vertical=False, font_path=FONT_KAI, ornament=True, grain=0.10):
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    # subtle wood grain stripes
    rng = random.Random(hash(text) & 0xFFFF)
    for _ in range(70):
        y = rng.randint(0, h)
        c = tuple(max(0, min(255, int(v * rng.uniform(0.82, 1.18)))) for v in bg)
        d.line([(0, y), (w, y + rng.randint(-3, 3))], fill=c, width=rng.randint(1, 4))
    # border
    m = max(10, int(min(w, h) * 0.055))
    d.rectangle([m, m, w - m, h - m], outline=border, width=max(3, m // 3))
    if ornament:
        m2 = m + max(8, m // 2)
        d.rectangle([m2, m2, w - m2, h - m2], outline=tuple(int(v * 0.65) for v in border), width=2)
        for cx, cy in ((m2 + 14, m2 + 14), (w - m2 - 14, m2 + 14), (m2 + 14, h - m2 - 14), (w - m2 - 14, h - m2 - 14)):
            d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=border)
    # text layout
    margin = int(min(w, h) * 0.17)
    avail_w = w - margin * 2
    avail_h = h - margin * 2
    if vertical:
        font_size = int(min(avail_w * 0.92, avail_h / max(1, len(text)) * 0.95))
        font = ImageFont.truetype(font_path, font_size)
        total_h = 0
        boxes = []
        for ch in text:
            bb = d.textbbox((0, 0), ch, font=font)
            boxes.append(bb)
            total_h += (bb[3] - bb[1]) + font_size * 0.10
        y = (h - total_h) / 2
        for ch, bb in zip(text, boxes):
            tw = bb[2] - bb[0]
            th = bb[3] - bb[1]
            d.text(((w - tw) / 2 - bb[0], y - bb[1]), ch, font=font, fill=fg)
            y += th + font_size * 0.10
    else:
        # fit text horizontally
        fs = int(avail_h * 0.95)
        while True:
            font = ImageFont.truetype(font_path, fs)
            bb = d.textbbox((0, 0), text, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            if tw <= avail_w or fs <= 20:
                break
            fs -= 4
        d.text(((w - tw) / 2 - bb[0], (h - th) / 2 - bb[1]), text, font=font, fill=fg)
    img = add_paper_noise(img, seed=int(sum(ord(c) for c in text) + w + h), strength=grain)
    img.save(TEX / name, quality=94)
    print("  wrote", name, img.size)


def make_banner(name, text, w=360, h=1024, bg=(120, 26, 20), fg=(238, 208, 146),
                border=(212, 170, 92), vertical=True, font_path=FONT_KAI, seed=1, stripes=False):
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    if stripes:
        for k in range(-h, w + h, 46):
            d.polygon([(k, 0), (k + 20, 0), (k + 20 + h, h), (k + h, h)], fill=tuple(max(0, c - 25) for c in bg))
    # border bands
    d.rectangle([14, 14, w - 14, h - 14], outline=border, width=7)
    d.rectangle([28, 28, w - 28, h - 28], outline=tuple(int(c * 0.6) for c in border), width=2)
    # fitted vertical or horizontal text
    if vertical:
        fs = int(min(w * 0.62, (h - 140) / max(1, len(text)) * 0.92))
        font = ImageFont.truetype(font_path, fs)
        ys = []
        total = 0
        for ch in text:
            bb = d.textbbox((0, 0), ch, font=font)
            ys.append(bb)
            total += (bb[3] - bb[1]) + fs * 0.16
        y = (h - total) / 2
        for ch, bb in zip(text, ys):
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            d.text(((w - tw) / 2 - bb[0], y - bb[1]), ch, font=font, fill=fg)
            y += th + fs * 0.16
    else:
        fs = int(min((h - 140) * 0.85, (w - 120) / max(1, len(text)) * 0.92))
        font = ImageFont.truetype(font_path, fs)
        bb = d.textbbox((0, 0), text, font=font)
        d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), text, font=font, fill=fg)
    # fabric weave shading
    arr = np.asarray(img).astype(np.float64) / 255.0
    x = np.linspace(0, 1, w)[None, :]
    y = np.linspace(0, 1, h)[:, None]
    fold = 0.88 + 0.12 * np.sin(x * math.pi * 5) * 0.5 + 0.08 * np.sin(y * math.pi * 3)
    arr *= fold[..., None]
    arr *= (0.9 + 0.2 * np.random.default_rng(seed).random((h, w, 1)))
    img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
    img = img.filter(ImageFilter.GaussianBlur(0.35))
    img.save(TEX / name, quality=93)
    print("  wrote", name, img.size)


def make_label(name, text, w=512, h=512, paper=(0.83, 0.74, 0.56), ink=(0.13, 0.10, 0.08),
               font_path=FONT_KAI, border=True, bg_none=False, seal=True):
    if bg_none:
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    else:
        img = Image.new("RGB", (w, h), tuple(int(c * 255) for c in paper))
    d = ImageDraw.Draw(img)
    inkc = tuple(int(c * 255) for c in ink)
    if border and not bg_none:
        d.rectangle([18, 18, w - 18, h - 18], outline=inkc, width=7)
        d.rectangle([34, 34, w - 34, h - 34], outline=inkc, width=2)
    fs = int(min(w, h) * 0.56)
    font = ImageFont.truetype(font_path, fs)
    bb = d.textbbox((0, 0), text, font=font)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1] - (20 if seal else 0)),
           text, font=font, fill=inkc)
    if seal:
        sx, sy, sz = w * 0.70, h * 0.70, w * 0.14
        d.rectangle([sx, sy, sx + sz, sy + sz], fill=(150, 34, 24))
        f2 = ImageFont.truetype(FONT_KAI, int(sz * 0.62))
        d.text((sx + sz * 0.16, sy + sz * 0.10), "泉", font=f2, fill=(232, 214, 175))
    if not bg_none:
        img = add_paper_noise(img, seed=sum(ord(c) for c in text) + w, strength=0.10)
    img.save(TEX / name, quality=94)
    print("  wrote", name, img.size)


def make_crate_marks():
    """A single atlas of stencil-like cargo marks, mapped per crate face."""
    w, h = 1024, 1024
    img = Image.new("RGB", (w, h), (105, 75, 45))
    d = ImageDraw.Draw(img)
    rng = random.Random(77)
    # wood planks
    for y in range(0, h, 128):
        c = (rng.randint(80, 125), rng.randint(55, 90), rng.randint(32, 55))
        d.rectangle([0, y, w, y + 128], fill=c)
        d.line([(0, y), (w, y)], fill=(32, 22, 14), width=8)
        for _ in range(20):
            yy = y + rng.randint(8, 120)
            d.line([(rng.randint(0, w), yy), (rng.randint(0, w), yy + rng.randint(-4, 4))],
                   fill=tuple(max(0, v - rng.randint(8, 25)) for v in c), width=rng.randint(1, 3))
    cells = ["瓷", "茶", "丝", "香"]
    for i, ch in enumerate(cells):
        cx = w // 2
        cy = int((i + 0.5) * h / 4)
        # stencil ring
        d.ellipse([cx - 92, cy - 92, cx + 92, cy + 92], outline=(30, 22, 15), width=10)
        font = ImageFont.truetype(FONT_KAI, 150)
        bb = d.textbbox((0, 0), ch, font=font)
        d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], cy - (bb[3] - bb[1]) / 2 - bb[1]), ch, font=font, fill=(28, 20, 14))
        font2 = ImageFont.truetype(FONT_SANS, 28)
        d.text((30, cy + 80), "ZAYTON · QUANZHOU", font=font2, fill=(35, 24, 15))
        d.text((w - 250, cy - 104), f"No.{7 + i * 13}", font=font2, fill=(35, 24, 15))
    # iron corner straps
    for x0, y0, x1, y1 in ((0, 0, w, 26), (0, h - 26, w, h), (0, 0, 26, h), (w - 26, 0, w, h)):
        d.rectangle([x0, y0, x1, y1], fill=(34, 30, 27))
        for k in range(30, w, 90):
            d.ellipse([min(x1 - 12, x0 + 12) - 6, min(y0, y1) + 6, min(x1 - 12, x0 + 12) + 6, min(y0, y1) + 18],
                      fill=(90, 80, 68))
    arr = np.asarray(img).astype(np.float64) / 255.0
    arr *= (0.88 + 0.24 * periodic_noise(w, 123, beta=1.1, lowcut=3.0)[..., None])
    img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
    img.save(TEX / "crate_atlas.jpg", quality=93)
    print("  wrote crate_atlas.jpg")


# ----------------------------------------------------------------------------
# Water normal
# ----------------------------------------------------------------------------
def make_water_normal():
    n = 1024
    h = periodic_noise(n, 2001, beta=2.3, lowcut=1.5)
    waves = np.zeros((n, n))
    u = np.linspace(0, 1, n, endpoint=False)[None, :]
    v = np.linspace(0, 1, n, endpoint=False)[:, None]
    rng = np.random.default_rng(2002)
    for _ in range(9):
        kx, ky = rng.integers(-7, 8), rng.integers(-7, 8)
        if kx == 0 and ky == 0:
            kx = 3
        amp = rng.uniform(0.25, 0.8) / (abs(kx) + abs(ky)) ** 0.8
        waves += amp * np.sin(math.tau * (kx * u + ky * v) + rng.uniform(0, math.tau))
    waves = (waves - waves.min()) / (waves.max() - waves.min())
    height = 0.55 * h + 0.45 * waves
    nm = normal_from_height(height, 4.5)
    save_rgb("water_normal.jpg", nm, 95)
    save_rgb("water_height.jpg", np.repeat(height[..., None], 3, axis=2), 92)


# ----------------------------------------------------------------------------
# Golden-hour equirectangular sky
# ----------------------------------------------------------------------------
def srgb_to_lin(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def make_sky(name="sky_golden.jpg", W=4096, H=2048, sun_az=152.0, sun_el=6.5, seed=3001,
             dusk=True, save_png=False):
    """Equirectangular sky mapped for Blender: u = 0.5 + atan2(y,x)/tau."""
    lon = (np.linspace(0, 1, W, endpoint=False)[None, :] - 0.5) * math.tau
    elev = (0.5 - np.linspace(0, 1, H, endpoint=False)[:, None]) * math.pi
    el_deg = np.degrees(elev)
    lon_deg = np.degrees(lon)
    az_s = math.radians(sun_az)
    el_s = math.radians(sun_el)
    # angular distance to sun
    sx, sy, sz = math.cos(el_s) * math.cos(az_s), math.cos(el_s) * math.sin(az_s), math.sin(el_s)
    dx = np.cos(elev) * np.cos(lon)
    dy = np.cos(elev) * np.sin(lon)
    dz = np.sin(elev)
    cosang = np.clip(dx * sx + dy * sy + dz * sz, -1, 1)
    ang = np.degrees(np.arccos(cosang))

    # sky gradient in linear space
    zen = srgb_to_lin([0.075, 0.17, 0.38])
    high = srgb_to_lin([0.24, 0.35, 0.58])
    mid = srgb_to_lin([0.74, 0.47, 0.50])
    low = srgb_to_lin([1.0, 0.50, 0.22])
    horizon = srgb_to_lin([1.0, 0.67, 0.36])
    if not dusk:
        zen = srgb_to_lin([0.16, 0.36, 0.68])
        high = srgb_to_lin([0.38, 0.58, 0.84])
        mid = srgb_to_lin([0.68, 0.78, 0.90])
        low = srgb_to_lin([0.95, 0.84, 0.72])
        horizon = srgb_to_lin([1.0, 0.92, 0.80])
    sky = np.zeros((H, W, 3), dtype=np.float64) + horizon
    e = np.clip(el_deg, 0, 90)
    # piecewise blends by elevation
    t1 = smoothstep(0.0, 5.0, e)
    t2 = smoothstep(4.0, 16.0, e)
    t3 = smoothstep(16.0, 40.0, e)
    t4 = smoothstep(40.0, 90.0, e)
    g = horizon[None, None, :] * (1 - t1[..., None]) + low[None, None, :] * t1[..., None]
    g = g * (1 - t2[..., None]) + mid[None, None, :] * t2[..., None]
    g = g * (1 - t3[..., None]) + high[None, None, :] * t3[..., None]
    g = g * (1 - t4[..., None]) + zen[None, None, :] * t4[..., None]
    # warm horizon glow toward sun azimuth (wrap-aware)
    azdist = np.abs(np.degrees(np.angle(np.exp(1j * (lon - az_s)))))
    glow_az = np.exp(-(azdist / 55.0) ** 1.6)
    glow_el = np.exp(-np.clip(el_deg, 0, None) / 9.0)
    glow = glow_az * glow_el
    sky = g + (srgb_to_lin([1.0, 0.48, 0.16]) * 0.55)[None, None, :] * glow[..., None]
    # broad sun halo
    sky += srgb_to_lin([1.0, 0.56, 0.21])[None, None, :] * (np.exp(-ang / 7.0) * 0.80)[..., None]
    sky += srgb_to_lin([1.0, 0.68, 0.34])[None, None, :] * (np.exp(-ang / 22.0) * 0.24)[..., None]

    # clouds (periodic in u). Compute masks with wrapped 1D noise per elevation.
    rng = np.random.default_rng(seed)
    # create seam-free clouds by spectra on torus, then vertical bands
    fine_w = W // 2
    # periodic noise functions rendered at H/4 x W/4 then upsampled
    ch, cw = H // 4, W // 4
    c1 = periodic_noise(max(cw, ch), seed, beta=1.85, aniso=(3.0, 0.55), lowcut=1.2)
    c2 = periodic_noise(max(cw, ch), seed + 1, beta=1.35, aniso=(2.4, 0.65), lowcut=2.0)
    c3 = periodic_noise(max(cw, ch), seed + 2, beta=2.1, aniso=(3.6, 0.45), lowcut=1.0)
    def crop(arr):
        im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
        im = im.resize((W, H), Image.BICUBIC)
        return np.asarray(im).astype(np.float64) / 255.0
    # Need same width/height: resize square noise to (W,H) directly; anisotropy in image space
    def cloud_noise(arr):
        im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        return np.asarray(im).astype(np.float64) / 255.0
    n1, n2, n3 = cloud_noise(c1), cloud_noise(c2), cloud_noise(c3)
    # low cumulus band around horizon
    band_lo = np.exp(-((el_deg - 10.0) / 8.5) ** 2)
    band_mid = np.exp(-((el_deg - 21.0) / 12.0) ** 2)
    band_hi = np.exp(-((el_deg - 46.0) / 20.0) ** 2)
    cover = n1 * 0.70 + n2 * 0.30
    cum = smoothstep(0.43, 0.62, cover) * band_lo
    cum *= 1.0 - 0.38 * smoothstep(0.56, 0.88, n2)
    low_streak = smoothstep(0.50, 0.68, n2 * 0.60 + n1 * 0.40) * np.exp(-((el_deg - 5.8) / 2.6) ** 2) * 0.72
    cir = smoothstep(0.50, 0.72, n2 * 0.65 + n3 * 0.35) * (band_mid * 0.62 + band_hi * 0.42)
    # lit from sun side: brighter edges where n transitions, warmer near sun
    cloud_mask = np.clip(cum + low_streak + cir, 0, 1)
    cloud_mask *= smoothstep(0.4, 2.2, el_deg)  # keep clear at horizon line
    edge = np.clip(periodic_noise(1024, seed + 7, beta=1.6, aniso=(2.8, 0.5), lowcut=1.4) * 2 - 0.9, 0, 1)
    # cloud colours
    cool = srgb_to_lin([0.36, 0.34, 0.44])
    warm = srgb_to_lin([1.0, 0.64, 0.38])
    dark = srgb_to_lin([0.24, 0.22, 0.32])
    sun_side = np.exp(-ang / 70.0) * 0.85 + 0.15
    # fake internal shading using vertical gradient: tops warm, bottoms cool/dark
    shade = np.clip(0.35 + 0.55 * smoothstep(0.48, 0.72, n1) + 0.25 * (1 - smoothstep(0.5, 0.72, n2)), 0, 1)
    cloud_col = cool[None, None, :] * (1 - sun_side[..., None]) + warm[None, None, :] * sun_side[..., None]
    cloud_col = cloud_col * (0.65 + 0.55 * shade[..., None])
    # dark undersides near horizon band bottom
    under = smoothstep(0.62, 0.82, n2) * np.exp(-((el_deg - 6.5) / 4.0) ** 2)
    cloud_col = cloud_col * (1 - 0.52 * under[..., None])
    # thin bright rim for backlit clouds near sun
    rim = np.clip(cloud_mask * (1 - smoothstep(0.1, 0.75, cloud_mask)), 0, 1) * np.exp(-ang / 40.0)
    cloud_col += srgb_to_lin([1.0, 0.67, 0.33])[None, None, :] * (rim * 1.5)[..., None]
    sky = sky * (1 - cloud_mask[..., None] * 0.92) + cloud_col * (cloud_mask[..., None] * 0.92)

    # Sun disc + bloom (clipped to sRGB by save)
    disc = 1 - smoothstep(0.42, 0.62, ang)
    inner = np.exp(-(ang / 1.9) ** 2)
    corona = np.exp(-(ang / 3.6) ** 1.5)
    sun_col = np.array([1.0, 0.86, 0.62])
    sky += sun_col[None, None, :] * (disc * 8.0 + inner * 2.8 + corona * 0.8)[..., None]

    # horizon haze band
    haze = np.exp(-np.clip(el_deg, 0, None) / 2.0) * (0.8 + 0.3 * np.exp(-ang / 90.0))
    sky = sky * (1 - 0.30 * haze[..., None]) + srgb_to_lin([1.0, 0.66, 0.38])[None, None, :] * (0.66 * haze[..., None])

    # Below horizon: deep water / land darkness but with horizon glow continuation.
    below = el_deg < 0
    depth = np.clip(-el_deg / 14.0, 0, 1)
    water_col = srgb_to_lin([0.06, 0.13, 0.15])[None, None, :] * (1 - depth[..., None]) + \
                srgb_to_lin([0.02, 0.05, 0.07])[None, None, :] * depth[..., None]
    # blend at horizon over 2 degrees
    tbelow = smoothstep(0.0, 3.0, -el_deg)
    sky = sky * (1 - tbelow[..., None]) + (water_col + srgb_to_lin([0.9, 0.45, 0.22])[None, None, :] * (0.18 * np.exp(-np.clip(-el_deg, 0, None) / 2.5) * glow_az)[..., None]) * tbelow[..., None]

    out = lin_to_srgb(sky)
    # slight film grain/dither to avoid banding
    dither = (rng.random((H, W, 1)) - 0.5) / 255.0
    img = Image.fromarray((np.clip(out + dither, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
    # Blender's environment-texture lookup runs clockwise in longitude.  Mirror
    # the authored map so the painted sun lands at the intended compass azimuth
    # (152 degrees, WNW of the hero camera) and the 3D sun lamp agrees with it.
    img = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    img.save(TEX / name, quality=93, subsampling=1)
    if save_png:
        img.save(TEX / name.replace(".jpg", ".png"))
    print("  wrote", name, img.size)
    return img


def make_smoke():
    n = 512
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    arr = np.zeros((n, n, 4), dtype=np.float64)
    Y, X = np.mgrid[0:n, 0:n]
    cx = n * 0.5
    for i in range(28):
        rng = np.random.default_rng(5000 + i)
        rad = rng.uniform(30, 110)
        x = cx + rng.uniform(-0.28, 0.28) * n
        y = n * (0.78 - 0.62 * i / 28.0) + rng.uniform(-40, 40)
        alpha = rng.uniform(0.05, 0.16) * (1 - i / 34.0)
        d2 = ((X - x) ** 2 + (Y - y) ** 2) / (rad ** 2)
        arr[..., 3] += np.exp(-d2 * 2.2) * alpha
        arr[..., :3] = 0.85
    arr[..., 3] = np.clip(arr[..., 3], 0, 1)
    arr[..., 0] = arr[..., 1] = arr[..., 2] = 0.82
    im = Image.fromarray((arr * 255).astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(5))
    im.save(TEX / "smoke.png")
    print("  wrote smoke.png")


def make_foam_alpha():
    n = 512
    alpha = periodic_noise(n, 7001, beta=1.4, lowcut=2.0)
    fine = periodic_noise(n, 7002, beta=0.7, lowcut=20.0)
    alpha = smoothstep(0.45, 0.8, alpha * 0.7 + fine * 0.3)
    arr = np.ones((n, n, 3)) * 0.92
    rgba = np.dstack([arr, alpha])
    Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA").save(TEX / "foam.png")
    print("  wrote foam.png")


def make_contact_sheet():
    names = [
        "wood_weathered_basecolor.jpg", "wood_red_basecolor.jpg", "wood_deck_basecolor.jpg",
        "stone_blocks_basecolor.jpg", "stone_flag_basecolor.jpg", "roof_tile_basecolor.jpg",
        "red_brick_basecolor.jpg", "lime_plaster_basecolor.jpg", "burlap_basecolor.jpg",
        "fabric_red_basecolor.jpg", "awning_stripe_basecolor.jpg", "fabric_indigo_basecolor.jpg",
        "rope_basecolor.jpg", "bark_basecolor.jpg", "ceramic_blue_basecolor.jpg",
        "celadon_basecolor.jpg", "bronze_basecolor.jpg", "iron_basecolor.jpg",
        "sail_main_basecolor.jpg", "sail_plain_basecolor.jpg", "lantern_red_basecolor.jpg",
        "plaque_shibosi.jpg", "sign_citong_silk.jpg", "crate_atlas.jpg",
    ]
    cols, rows, cell = 6, 4, 256
    sheet = Image.new("RGB", (cols * cell, rows * cell), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(FONT_SANS, 16)
    except Exception:
        font = ImageFont.load_default()
    for i, nm in enumerate(names):
        p = TEX / nm
        x, y = (i % cols) * cell, (i // cols) * cell
        if p.exists():
            im = Image.open(p).convert("RGB").resize((cell, cell), Image.LANCZOS)
            sheet.paste(im, (x, y))
        d.rectangle([x, y + cell - 24, x + cell, y + cell], fill=(0, 0, 0))
        d.text((x + 6, y + cell - 22), nm.replace("_basecolor.jpg", ""), font=font, fill=(240, 225, 200))
    sheet.save(ROOT / "work" / "texture_contact_sheet.jpg", quality=90)
    print("  wrote work/texture_contact_sheet.jpg")


def main():
    (ROOT / "work").mkdir(exist_ok=True)
    print("Generating PBR texture library ->", TEX)
    make_wood("wood_weathered", 101, (0.12, 0.085, 0.055), (0.42, 0.31, 0.20), planks=5, wear=0.4)
    make_wood("wood_red", 111, (0.16, 0.09, 0.055), (0.44, 0.28, 0.16), planks=4,
              paint=((0.33, 0.065, 0.035), (0.62, 0.16, 0.085)), rough_paint=0.48, wear=0.44)
    make_wood("wood_deck", 121, (0.20, 0.16, 0.115), (0.48, 0.39, 0.28), planks=7, wear=0.4)
    make_wood("wood_teak", 131, (0.22, 0.14, 0.08), (0.52, 0.36, 0.21), planks=3, wear=0.3)
    make_stone_blocks("stone_blocks", 151, rows=4, cols=2, strength=5.2)
    make_stone_blocks("stone_flag", 161, rows=3, cols=2, base_lo=(0.34, 0.32, 0.29),
                      base_hi=(0.61, 0.57, 0.50), mortar=0.025, moss=0.28, strength=4.0, flag=True)
    make_roof_tile()
    make_brick()
    make_plaster()
    make_fabric("burlap", 501, (0.55, 0.44, 0.28), threads=48, weave_strength=0.9, rough=0.92, normal_strength=3.0,
                fade=np.array([0.44, 0.36, 0.24]))
    make_fabric("fabric_red", 511, (0.55, 0.11, 0.07), threads=72, weave_strength=0.55, rough=0.84,
                fade=np.array([0.68, 0.25, 0.16]))
    make_fabric("fabric_indigo", 521, (0.075, 0.14, 0.26), threads=72, weave_strength=0.55, rough=0.86,
                fade=np.array([0.20, 0.29, 0.42]))
    make_fabric("fabric_cream", 531, (0.70, 0.62, 0.48), threads=72, weave_strength=0.5, rough=0.88,
                fade=np.array([0.82, 0.76, 0.64]))
    make_fabric("fabric_teal", 541, (0.06, 0.28, 0.27), threads=72, weave_strength=0.5, rough=0.85,
                fade=np.array([0.22, 0.45, 0.42]))
    make_fabric("fabric_ochre", 551, (0.55, 0.36, 0.12), threads=72, weave_strength=0.5, rough=0.86,
                fade=np.array([0.70, 0.55, 0.30]))
    make_fabric("fabric_black", 561, (0.045, 0.05, 0.06), threads=72, weave_strength=0.5, rough=0.88,
                fade=np.array([0.16, 0.16, 0.17]))
    make_fabric("awning_stripe", 571, (0.72, 0.65, 0.50), threads=56, weave_strength=0.7, rough=0.90,
                stripes={"color": (0.12, 0.23, 0.36), "width": 0.5, "duty": 0.46, "axis": "u"})
    make_fabric("awning_red", 581, (0.72, 0.65, 0.50), threads=56, weave_strength=0.7, rough=0.90,
                stripes={"color": (0.50, 0.11, 0.07), "width": 0.5, "duty": 0.5, "axis": "u"})
    make_rope()
    make_bark()
    make_ceramic_blue()
    make_celadon()
    make_bronze()
    make_iron()
    make_ground_grass()
    make_cliff_rock()
    make_sail("sail_main", 1001, emblem="泉", battens=10)
    make_sail("sail_plain", 1002, emblem=None, battens=10)
    make_sail("sail_red", 1003, emblem="顺风", battens=9)
    make_lantern("lantern_red", 1101, (0.62, 0.10, 0.05), (1.0, 0.36, 0.12))
    make_lantern("lantern_gold", 1102, (0.70, 0.46, 0.16), (1.0, 0.68, 0.28), ribs=20)
    make_leaf_card("leaf_banyan.png", 2001,
                   [(46, 82, 30), (64, 102, 38), (86, 120, 44), (36, 66, 28), (112, 136, 54)],
                   leaf_count=150, leaf_size=(24, 52))
    make_leaf_card("leaf_banyan_dark.png", 2002,
                   [(28, 56, 26), (42, 74, 30), (58, 88, 34), (24, 48, 24), (72, 98, 40)],
                   leaf_count=150, leaf_size=(24, 52))
    make_leaf_card("leaf_flame.png", 2003,
                   [(54, 102, 42), (74, 122, 48), (96, 138, 52), (40, 84, 36)],
                   flower=[(224, 76, 28), (240, 112, 36), (206, 48, 30)],
                   leaf_count=100, leaf_size=(18, 34))
    make_leaf_card("leaf_palm.png", 2004,
                   [(50, 86, 34), (72, 106, 40), (94, 126, 48)],
                   leaf_count=100, leaf_size=(34, 70))
    # Signage
    make_plaque("plaque_shibosi.jpg", "泉州市舶司", 1024, 320)
    make_plaque("plaque_citong_city.jpg", "刺桐城", 1024, 320, bg=(25, 22, 20), fg=(218, 184, 110))
    make_plaque("sign_citong_silk.jpg", "刺桐绸庄", 320, 1024, vertical=True)
    make_plaque("sign_dehua_ware.jpg", "德化瓷行", 320, 1024, vertical=True)
    make_plaque("sign_anxi_tea.jpg", "安溪茶", 320, 1024, vertical=True)
    make_plaque("sign_spice.jpg", "香料舶货", 320, 1024, vertical=True)
    make_plaque("sign_fanhuo.jpg", "蕃货栈", 320, 1024, vertical=True, bg=(34, 30, 22), fg=(220, 196, 138))
    make_plaque("sign_tavern.jpg", "刺桐酒肆", 320, 1024, vertical=True, bg=(48, 22, 14), fg=(228, 186, 108))
    make_plaque("sign_haihuo.jpg", "海舶货栈", 320, 1024, vertical=True, bg=(22, 28, 26), fg=(206, 184, 120))
    make_banner("banner_citong.jpg", "刺桐港", 360, 1024, bg=(115, 24, 18), fg=(240, 212, 150))
    make_banner("banner_shunfeng.jpg", "顺风", 360, 1024, bg=(28, 32, 46), fg=(232, 206, 144))
    make_banner("banner_quan.jpg", "泉", 512, 512, bg=(126, 28, 20), fg=(240, 214, 156),
                border=(214, 174, 98), font_path=FONT_KAI)
    make_banner("banner_flag_stripe.jpg", "", 512, 512, bg=(116, 25, 19), fg=(240, 214, 156), stripes=True)
    make_banner("flag_citong.jpg", "刺桐港", 1200, 400, bg=(115, 24, 18), fg=(242, 214, 150),
                vertical=False, border=(212, 170, 92), seed=31)
    make_banner("flag_shunfeng.jpg", "顺风", 1200, 400, bg=(28, 32, 46), fg=(236, 210, 148),
                vertical=False, border=(196, 158, 88), seed=32)
    make_label("label_ci.jpg", "瓷", 512, 512)
    make_label("label_cha.jpg", "茶", 512, 512, paper=(0.78, 0.72, 0.56))
    make_label("label_si.jpg", "丝", 512, 512, paper=(0.82, 0.70, 0.57), ink=(0.4, 0.09, 0.07))
    make_label("label_xiang.jpg", "香", 512, 512, paper=(0.86, 0.78, 0.60), ink=(0.20, 0.14, 0.07))
    make_label("label_bo.jpg", "舶", 512, 512, paper=(0.80, 0.76, 0.66), ink=(0.08, 0.10, 0.16))
    make_crate_marks()
    make_water_normal()
    make_sky("sky_golden.jpg", 4096, 2048)
    make_smoke()
    make_foam_alpha()
    make_contact_sheet()
    print("Done.")


if __name__ == "__main__":
    main()
