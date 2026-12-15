"""Join the web LOD scene by category, dedupe materials and export a single GLB.

Usage:
  blender -b blend/web_scene.blend --python scripts/export_glb.py -- --out web/zayton_harbor.glb
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
import time
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]

GROUPS = [
    "ARCH_Quay", "ARCH_Buildings", "ARCH_City", "ARCH_Gates", "ARCH_Pagodas", "ARCH_Hills",
    "SHIP_Main", "SHIP_Rigging", "SHIP_Other", "SHIP_Small",
    "PROPS_Cargo", "PROPS_Street", "PROPS_Lanterns", "PROPS_Crane", "PROPS_Signs",
    "NATURE_Trees", "NATURE_Plants", "NATURE_Birds", "PEOPLE",
]

DECIMATE = {"ARCH_City": 0.68, "PROPS_Cargo": 0.78, "PROPS_Lanterns": 0.82, "SHIP_Other": 0.72}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=str(ROOT / "web" / "zayton_harbor.glb"))
    p.add_argument("--blend-out", default="")
    p.add_argument("--keep-groups", default="")
    return p.parse_args(argv)


def dedupe_materials(ob):
    me = ob.data
    mats = [m for m in me.materials if m is not None]
    uniq = []
    idx = {}
    remap = {}
    for i, m in enumerate(me.materials):
        if m is None:
            continue
        if m.name not in idx:
            idx[m.name] = len(uniq)
            uniq.append(m)
        remap[i] = idx[m.name]
    if len(uniq) == len(me.materials):
        return
    for p in me.polygons:
        p.material_index = remap.get(p.material_index, 0)
    me.materials.clear()
    for m in uniq:
        me.materials.append(m)


def process_group(coll_name):
    coll = bpy.data.collections.get(coll_name)
    if coll is None:
        print("[skip] no collection", coll_name)
        return 0
    objs = [o for o in coll.objects if o.type in ("MESH", "CURVE", "FONT")]
    if not objs:
        print("[skip] empty", coll_name)
        return 0
    n0 = len(objs)
    # Convert curves/text to meshes in one batch
    conv = [o for o in objs if o.type in ("CURVE", "FONT")]
    if conv:
        bpy.ops.object.select_all(action="DESELECT")
        for o in conv:
            o.select_set(True)
        bpy.context.view_layer.objects.active = conv[0]
        try:
            bpy.ops.object.convert(target="MESH")
        except Exception as e:
            print("[warn] batch convert failed", coll_name, e)
            for o in conv:
                try:
                    bpy.ops.object.select_all(action="DESELECT")
                    o.select_set(True)
                    bpy.context.view_layer.objects.active = o
                    bpy.ops.object.convert(target="MESH")
                except Exception as e2:
                    print("  convert fail", o.name, e2)
        objs = [o for o in coll.objects if o.type == "MESH"]
    if not objs:
        return 0
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    # detach from parents while keeping world transforms
    try:
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    except Exception as e:
        print("[warn] parent clear", coll_name, e)
    if len(objs) > 1:
        try:
            bpy.ops.object.join()
        except Exception as e:
            print("[error] join failed", coll_name, e)
            return 0
    ob = bpy.context.view_layer.objects.active
    ob.name = "WEB_" + coll_name
    ob.data.name = "WEB_" + coll_name
    dedupe_materials(ob)
    if coll_name in DECIMATE:
        try:
            mod = ob.modifiers.new("WebDecimate", "DECIMATE")
            mod.decimate_type = "COLLAPSE"
            mod.ratio = DECIMATE[coll_name]
            mod.use_collapse_triangulate = True
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.select_all(action="DESELECT")
            ob.select_set(True)
            bpy.ops.object.modifier_apply(modifier=mod.name)
            bind = None
        except Exception as e:
            print("[warn] decimate failed", coll_name, e)
    try:
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    except Exception:
        pass
    tris = sum(max(1, len(p.vertices) - 2) for p in ob.data.polygons)
    print(f"[group] {coll_name}: {n0} objs -> 1 mesh, {tris} tris, {len(ob.data.materials)} mats")
    return tris


def inspect_glb(path):
    data = Path(path).read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    print(f"[glb] {path} size={len(data)/1024/1024:.2f} MB magic={magic} version={version}")
    off = 12
    while off < length:
        clen, ctype = struct.unpack_from("<I4s", data, off)
        off += 8
        if ctype == b"JSON":
            js = json.loads(data[off:off + clen].decode("utf-8"))
            print(f"[glb] nodes={len(js.get('nodes', []))} meshes={len(js.get('meshes', []))} "
                  f"materials={len(js.get('materials', []))} images={len(js.get('images', []))} "
                  f"textures={len(js.get('textures', []))} accessors={len(js.get('accessors', []))}")
            prims = sum(len(m.get("primitives", [])) for m in js.get("meshes", []))
            print(f"[glb] primitives={prims}")
            alphas = [(m.get("name"), m.get("alphaMode", "OPAQUE"), m.get("doubleSided", False))
                      for m in js.get("materials", []) if m.get("name", "").startswith("leaf_") or
                      m.get("name", "") in ("smoke_volume",)]
            print("[glb] alpha materials:", alphas[:8])
            print(f"[glb] doubleSided count=", sum(1 for m in js.get("materials", []) if m.get("doubleSided")))
            return
        off += clen


def main():
    args = parse_args()
    t0 = time.time()
    print("[export] start")
    total = 0
    for g in GROUPS:
        total += process_group(g)
    print(f"[export] joined total tris={total} in {time.time()-t0:.1f}s")
    # collect joined objects for export
    export_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("WEB_")]
    print("[export] export objects", len(export_objs))
    bpy.ops.object.select_all(action="DESELECT")
    for o in export_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = export_objs[0]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    kwargs = dict(filepath=str(out), export_format="GLB", use_selection=True, export_apply=True,
                  export_yup=True, export_texcoords=True, export_normals=True, export_materials="EXPORT",
                  export_image_format="AUTO", export_jpeg_quality=82, export_cameras=False,
                  export_lights=False, export_animations=False, export_extras=False)
    try:
        bpy.ops.export_scene.gltf(**kwargs)
    except TypeError as e:
        print("[warn] export option mismatch, retry minimal:", e)
        kwargs.pop("export_jpeg_quality", None)
        kwargs.pop("export_image_format", None)
        kwargs.pop("export_apply", None)
        bpy.ops.export_scene.gltf(**kwargs)
    print(f"[export] gltf done in {time.time()-t0:.1f}s")
    inspect_glb(out)
    if args.blend_out:
        bpy.ops.wm.save_as_mainfile(filepath=args.blend_out)
        print("[export] saved joined blend", args.blend_out)


if __name__ == "__main__":
    main()
