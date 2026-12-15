"""Master builder for the Zayton Harbour (Quanzhou) scene.

Usage (from the project root):
  blender -b --factory-startup --python scripts/build_scene.py -- --lod hero --save blend/ZaytonHarbor.blend
  blender -b --factory-startup --python scripts/build_scene.py -- --lod web  --save blend/ZaytonHarbor_web.blend
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import harbor_lib as lib


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--lod", default="hero", choices=["hero", "web"])
    p.add_argument("--save", default=str(ROOT / "blend" / "ZaytonHarbor.blend"))
    p.add_argument("--stages", default="all")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--preview-cam", default="Cam_Hero")
    p.add_argument("--preview-res", default="960x540")
    p.add_argument("--preview-samples", type=int, default=24)
    p.add_argument("--fog", action="store_true", help="enable the Cycles fog volume")
    p.add_argument("--no-fog", action="store_true", help="disable the Cycles fog volume")
    p.add_argument("--no-save", action="store_true")
    return p.parse_args(argv)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "CYCLES"
    return scene


CAMERA_DEFS = {
    # name: (location, target, lens, fstop, focus_bias)
    "Cam_Hero": ((50.0, -88.0, 17.0), (0.0, -8.0, 14.0), 31.0, None, 0.0),
    "Cam_Quay": ((38.0, -7.0, 4.9), (-16.0, -2.0, 6.6), 34.0, None, 0.0),
    "Cam_Ship": ((37.0, -66.0, 5.2), (-2.0, -38.0, 15.5), 26.0, None, 0.0),
    "Cam_Harbour": ((78.0, -118.0, 42.0), (-2.0, 8.0, 13.0), 35.0, None, 0.0),
    "Cam_Warehouse": ((-52.0, -1.0, 5.0), (-25.0, 18.0, 8.2), 36.0, None, 0.0),
    "Cam_Sunset": ((98.0, -57.0, 8.0), (-5.0, -18.0, 9.5), 40.0, None, 0.0),
    "Cam_Stern": ((29.0, -51.0, 8.0), (-9.0, -39.0, 12.5), 48.0, None, 0.0),
}


def build_cameras():
    cams = {}
    for name, (loc, target, lens, fstop, bias) in CAMERA_DEFS.items():
        cams[name] = lib.make_camera(name, loc, target, lens=lens, fstop=fstop)
    lib.set_active_camera(cams["Cam_Hero"])
    return cams


def configure_world_light(preview=False):
    lib.setup_world_and_sun(world_strength=1.0, sun_strength=6.5)
    lib.add_sun_lamp(strength=6.5, color=(1.0, 0.62, 0.38), angle_deg=1.8)
    lib.setup_city_lights(web=(lib.LOD == "web"))


def main():
    args = parse_args()
    t0 = time.time()
    scene = reset_scene()
    lib.LOD = args.lod
    lib.DETAIL = 1.0 if args.lod == "hero" else 0.50
    print(f"[BUILD] lod={lib.LOD} detail={lib.DETAIL}")
    lib.init_collections()
    lib.build_materials(web=(args.lod == "web"))
    print(f"[BUILD] materials {time.time()-t0:.1f}s")

    stages = args.stages.split(",")
    if "all" in stages:
        stages = ["env", "ships", "city", "props", "nature", "people"]

    import build_env
    if "env" in stages:
        build_env.build_environment()
        print(f"[BUILD] environment {time.time()-t0:.1f}s")

    if "ships" in stages:
        try:
            import build_ships
            build_ships.build_ships()
            print(f"[BUILD] ships {time.time()-t0:.1f}s")
        except ModuleNotFoundError as e:
            print("[skip] ships:", e)
    if "city" in stages:
        try:
            import build_city
            build_city.build_city()
            print(f"[BUILD] city {time.time()-t0:.1f}s")
        except ModuleNotFoundError as e:
            print("[skip] city:", e)
    if "props" in stages:
        try:
            import build_props
            build_props.build_props()
            print(f"[BUILD] props {time.time()-t0:.1f}s")
        except ModuleNotFoundError as e:
            print("[skip] props:", e)
    if "nature" in stages:
        try:
            import build_nature
            build_nature.build_nature()
            print(f"[BUILD] nature {time.time()-t0:.1f}s")
        except ModuleNotFoundError as e:
            print("[skip] nature:", e)
    if "people" in stages:
        try:
            import build_people
            build_people.build_people()
            print(f"[BUILD] people {time.time()-t0:.1f}s")
        except ModuleNotFoundError as e:
            print("[skip] people:", e)

    configure_world_light(preview=args.preview)
    cams = build_cameras()
    if args.lod == "hero" and not args.no_fog:
        lib.setup_fog(web=False, density=0.0018, color=(1.0, 0.71, 0.50), height=75.0, scale_height=12.0)
    print(f"[BUILD] lights/cameras {time.time()-t0:.1f}s")

    scene = bpy.context.scene
    if args.lod == "hero":
        lib.setup_render(engine="CYCLES", samples=24 if args.preview else 128,
                         res=(1920, 1080), exposure=0.85, look="AgX - High Contrast")
    else:
        lib.setup_render(engine="CYCLES", samples=16, res=(640, 360), exposure=0.85,
                         look="AgX - High Contrast")
    bpy.context.scene.camera = cams.get(args.preview_cam, cams["Cam_Hero"])
    lib.check_scene_stats()

    if not args.no_save and args.save:
        outp = Path(args.save)
        outp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(outp), compress=False)
        print("[saved]", outp)

    if args.preview:
        rw, rh = [int(v) for v in args.preview_res.lower().split("x")]
        scene.render.resolution_x = rw
        scene.render.resolution_y = rh
        scene.cycles.samples = args.preview_samples
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.06
        scene.cycles.use_denoising = True
        outdir = ROOT / "work" / "previews"
        outdir.mkdir(parents=True, exist_ok=True)
        outp = outdir / f"preview_{lib.LOD}_{args.preview_cam}.png"
        scene.render.filepath = str(outp)
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[preview] {outp} in {time.time()-t1:.1f}s")
    print(f"[BUILD] done in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
