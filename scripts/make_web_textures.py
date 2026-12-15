#!/usr/bin/env python3
"""Create lightweight web versions of all textures used by the GLB."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "textures"
DST = SRC / "web"
DST.mkdir(exist_ok=True)

SPECIAL_PREFIXES = ("plaque_", "sign_", "banner_", "flag_", "label_")
SKIP = {"sky_golden.jpg", "water_height.jpg", "water_normal.jpg", "smoke.png"}


def resize_max(im, max_side):
    w, h = im.size
    if max(w, h) <= max_side:
        return im
    s = max_side / max(w, h)
    return im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)


def main():
    total = 0
    for p in sorted(SRC.glob("*")):
        if not p.is_file() or p.suffix.lower() not in (".jpg", ".jpeg", ".png"):
            continue
        name = p.name
        if name in SKIP:
            continue
        im = Image.open(p)
        if name.startswith("leaf_"):
            out = resize_max(im, 384).convert("RGBA")
            dst = DST / name
            out.save(dst, optimize=True)
        elif name.endswith("_normal.png"):
            out = resize_max(im.convert("RGB"), 512)
            dst = DST / (name[:-4] + ".jpg")
            out.save(dst, quality=86, subsampling=0)
        elif name.startswith(SPECIAL_PREFIXES) or name in ("crate_atlas.jpg",):
            if name.startswith("label_"):
                maxs = 448
            elif name.startswith(("plaque_", "flag_", "crate_atlas")):
                maxs = 768
            else:
                maxs = 640
            out = resize_max(im.convert("RGB"), maxs)
            dst = DST / name
            out.save(dst, quality=86, subsampling=1)
        elif name.endswith(("_basecolor.jpg", "_emit.jpg")):
            out = resize_max(im.convert("RGB"), 512)
            dst = DST / name
            out.save(dst, quality=82, subsampling=1)
        elif name.endswith(("_roughness.jpg",)):
            out = resize_max(im.convert("L"), 512)
            dst = DST / name
            out.save(dst, quality=80)
        else:
            # any other JPEG/PNG: downscale and copy
            out = resize_max(im.convert("RGB"), 512)
            dst = DST / (name if name.lower().endswith(".jpg") else name)
            out.save(dst, quality=82)
        total += dst.stat().st_size
    print(f"web textures: {len(list(DST.glob('*')))} files, {total/1024/1024:.2f} MB -> {DST}")


if __name__ == "__main__":
    main()
