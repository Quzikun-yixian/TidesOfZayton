"""Render one or more cameras from an existing .blend for quick visual QA.

blender -b blend/foo.blend --python scripts/preview_from_blend.py -- Cam_Hero,Cam_Ship 960x540 24
"""
import sys
from pathlib import Path
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
cams = argv[0].split(",") if len(argv) > 0 else ["Cam_Hero"]
res = argv[1] if len(argv) > 1 else "960x540"
samples = int(argv[2]) if len(argv) > 2 else 24
tag = argv[3] if len(argv) > 3 else "view"
rw, rh = [int(v) for v in res.lower().split("x")]
sc = bpy.context.scene
outdir = Path(bpy.data.filepath).resolve().parents[1] / "work" / "previews"
outdir.mkdir(parents=True, exist_ok=True)
sc.render.resolution_x, sc.render.resolution_y = rw, rh
sc.render.resolution_percentage = 100
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.06
sc.render.image_settings.file_format = "PNG"
for name in cams:
    cam = bpy.data.objects.get(name)
    if cam is None:
        print("no camera", name)
        continue
    sc.camera = cam
    sc.render.filepath = str(outdir / f"preview_{name}_{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", sc.render.filepath)
