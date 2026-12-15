"""Render the final cinematic stills from the hero .blend.

blender -b blend/ZaytonHarbor_Quanzhou.blend --python scripts/render_stills.py -- --cams Cam_Hero,Cam_Quay
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]

CAM_SPECS = {
    "Cam_Hero": ("01_hero_tides_of_zayton", 64),
    "Cam_Quay": ("02_market_on_the_quay", 48),
    "Cam_Ship": ("03_junk_against_the_sunset", 48),
    "Cam_Warehouse": ("04_maritime_trade_office", 48),
    "Cam_Harbour": ("05_zayton_from_above", 48),
    "Cam_Sunset": ("06_two_junks_at_dusk", 56),
}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--cams", default=",".join(CAM_SPECS.keys()))
    ap.add_argument("--res", default="1920x1080")
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--out", default=str(ROOT / "renders" / "raw"))
    ap.add_argument("--suffix", default="_raw")
    args = ap.parse_args(argv)
    rw, rh = [int(v) for v in args.res.lower().split("x")]
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x = rw
    sc.render.resolution_y = rh
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.render.image_settings.compression = 20
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.render.use_persistent_data = True
    for cam_name in args.cams.split(","):
        cam_name = cam_name.strip()
        if cam_name not in CAM_SPECS:
            print("[render] unknown camera", cam_name)
            continue
        fname, default_samples = CAM_SPECS[cam_name]
        cam = bpy.data.objects.get(cam_name)
        if cam is None:
            print("[render] missing camera object", cam_name)
            continue
        sc.camera = cam
        sc.cycles.samples = args.samples if args.samples > 0 else default_samples
        sc.render.filepath = str(outdir / f"{fname}{args.suffix}.png")
        t0 = time.time()
        print(f"[render] {cam_name} -> {sc.render.filepath} ({rw}x{rh}, {sc.cycles.samples} samples)")
        bpy.ops.render.render(write_still=True)
        print(f"[render] {cam_name} done in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
