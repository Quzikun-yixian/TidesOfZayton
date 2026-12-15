"""Pack all external textures into a copy of the hero .blend for delivery."""
import sys
from pathlib import Path
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = Path(argv[0]) if argv else Path("deliverables/blend/ZaytonHarbor_Quanzhou.blend")
out = out if out.is_absolute() else (Path.cwd() / out)
out.parent.mkdir(parents=True, exist_ok=True)
try:
    bpy.ops.file.pack_all()
    print("[pack] packed all external files")
except Exception as e:
    print("[pack] warning:", e)
try:
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print("[pack] saved", out)
except Exception as e:
    print("[pack] save failed:", e)
