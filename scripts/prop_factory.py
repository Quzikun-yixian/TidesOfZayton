"""Reusable harbour props: lanterns, cargo, ceramics, baskets, crates, barrels, sacks."""
from __future__ import annotations

import math
import random

from mathutils import Vector

import harbor_lib as lib


LABEL_MATS = {"ci": "label_ci", "cha": "label_cha", "si": "label_si", "xiang": "label_xiang",
              "bo": "label_bo"}


# ---------------------------------------------------------------------------
# Lanterns
# ---------------------------------------------------------------------------
def make_lantern(name, loc, scale=1.0, color="lantern_red", parent=None, coll_name="PROPS_Lanterns",
                 hang=0.35, tassel=True, cord=True, point_energy=0.0, rot=(0, 0, 0)):
    """loc = hanging point.  Body hangs below it by `hang`."""
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    s = scale
    if cord and hang > 0.01:
        lib.curve_tube(f"{name}_Cord", [(0, 0, 0), (0, 0, -hang)], 0.018 * s, "rope", coll_name,
                       parent=root, bevel_res=1)
    top = -max(hang, 0.0)
    r = 0.32 * s
    prof = [(r * 0.42, top - 0.02 * s), (r * 0.78, top - 0.06 * s), (r * 1.00, top - 0.20 * s),
            (r * 1.05, top - 0.34 * s), (r * 0.96, top - 0.49 * s), (r * 0.72, top - 0.60 * s),
            (r * 0.44, top - 0.66 * s)]
    seg_body = 14 if lib.LOD == "web" else 20
    seg_cap = 10 if lib.LOD == "web" else 14
    lib.lathe(name + "_Body", prof, (0, 0, 0), material=color, coll_name=coll_name, parent=root,
              segments=seg_body, u_scale=1.0, v_scale=1.0, smooth=True, cap_top=False, cap_bottom=False)
    # lacquered caps
    lib.cylinder(name + "_CapTop", r * 0.50, 0.075 * s, (0, 0, top + 0.005 * s), material="charcoal",
                 coll_name=coll_name, parent=root, segments=seg_cap, tile=0.5)
    lib.cylinder(name + "_CapBottom", r * 0.48, 0.065 * s, (0, 0, top - 0.675 * s), material="charcoal",
                 coll_name=coll_name, parent=root, segments=seg_cap, tile=0.5)
    # tiny gold bead ring around caps
    lib.torus(name + "_RingTop", r * 0.50, 0.018 * s, (0, 0, top - 0.035 * s), material="gold",
              coll_name=coll_name, parent=root, major_seg=12, minor_seg=5)
    if tassel:
        lib.curve_tube(name + "_TasselCore", [(0, 0, top - 0.70 * s), (0, 0, top - 1.06 * s)], 0.035 * s,
                       "fabric_red", coll_name, parent=root, bevel_res=1)
        if lib.LOD != "web":
            for k in range(4):
                ang = k * math.pi / 2 + 0.3
                p0 = (math.cos(ang) * 0.03 * s, math.sin(ang) * 0.03 * s, top - 0.78 * s)
                p1 = (math.cos(ang) * 0.085 * s, math.sin(ang) * 0.085 * s, top - 1.10 * s)
                lib.curve_tube(f"{name}_Tassel{k}", [p0, p1], 0.020 * s, "fabric_red", coll_name, parent=root,
                               bevel_res=1)
        lib.sphere(name + "_TasselBead", 0.045 * s, (0, 0, top - 0.72 * s), material="gold",
                   coll_name=coll_name, parent=root, segments=8, rings=6)
    if point_energy > 0:
        lib.add_point_light(name + "_Light", (loc[0], loc[1], loc[2] - max(hang, 0) - 0.33 * s),
                            energy=point_energy, color=(1.0, 0.52, 0.24), radius=0.25, parent=None)
    return root


# ---------------------------------------------------------------------------
# Ceramics
# ---------------------------------------------------------------------------
_VASE_PROFILES = {
    "meiping": [(0.055, 0.0), (0.085, 0.015), (0.12, 0.06), (0.155, 0.17), (0.165, 0.30),
                (0.14, 0.42), (0.085, 0.52), (0.048, 0.59), (0.055, 0.64), (0.068, 0.66), (0.060, 0.665)],
    "bottle": [(0.06, 0.0), (0.095, 0.02), (0.13, 0.08), (0.15, 0.20), (0.13, 0.33), (0.075, 0.44),
               (0.040, 0.53), (0.038, 0.64), (0.060, 0.69), (0.068, 0.70), (0.055, 0.705)],
    "jar": [(0.075, 0.0), (0.11, 0.02), (0.155, 0.10), (0.185, 0.24), (0.175, 0.37), (0.13, 0.47),
            (0.095, 0.50), (0.10, 0.53), (0.115, 0.55), (0.09, 0.56), (0.0, 0.575)],
    "bowl": [(0.05, 0.0), (0.075, 0.015), (0.11, 0.06), (0.14, 0.13), (0.15, 0.15), (0.14, 0.155)],
    "dish": [(0.06, 0.0), (0.14, 0.02), (0.19, 0.05), (0.20, 0.065), (0.185, 0.07)],
}


def porcelain_vase(name, loc, scale=1.0, style="meiping", material="ceramic_blue", parent=None,
                   coll_name="PROPS_Cargo", rot=(0, 0, 0), seed=0):
    prof = [(r * scale, z * scale) for r, z in _VASE_PROFILES[style]]
    # tiny random tilt for a lived-in look
    rng = random.Random(seed)
    rr = (rng.uniform(-0.015, 0.015), rng.uniform(-0.015, 0.015), rng.uniform(0, 6.28))
    if not isinstance(rot, tuple) or rot == (0, 0, 0):
        rot = rr
    return lib.lathe(name, prof, loc, rot, material=material, coll_name=coll_name, parent=parent,
                     segments=22, u_scale=1.0, v_scale=1.0, smooth=True, cap_top=False, cap_bottom=True)


def bowl_stack(name, loc, count=5, scale=1.0, material_a="ceramic_blue", material_b="white_porcelain",
               parent=None, coll_name="PROPS_Cargo", rot=(0, 0, 0)):
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    prof = [(r * scale, z * scale) for r, z in _VASE_PROFILES["bowl"]]
    step = 0.035 * scale
    for k in range(count):
        lib.lathe(f"{name}_Bowl{k}", prof, (0, 0, k * step), material=material_a if k % 2 == 0 else material_b,
                  coll_name=coll_name, parent=root, segments=18, u_scale=1.0, v_scale=1.0, smooth=True,
                  cap_bottom=True)
    return root


def jar_cluster(name, loc, parent=None, coll_name="PROPS_Cargo", seed=0, count=3, spread=0.55, scale=1.0):
    """A cluster of glazed storage jars, some with straw or cloth covers."""
    rng = random.Random(seed)
    root = lib.empty(name + "_Root", loc, coll_name=coll_name, parent=parent)
    for k in range(count):
        a = rng.uniform(0, 6.28)
        rad = rng.uniform(0, spread)
        s = scale * rng.uniform(0.8, 1.15)
        style = rng.choice(["jar", "jar", "meiping", "bottle"])
        material = rng.choice(["celadon", "celadon", "brown_glaze", "ceramic_blue", "black_glaze"])
        porcelain_vase(f"{name}_Jar{k}", (math.cos(a) * rad, math.sin(a) * rad, 0), s, style, material,
                       parent=root, coll_name=coll_name, rot=(0, 0, rng.uniform(0, 6.28)), seed=seed + k)
        if style == "jar" and k % 2 == 0:
            # burlap cover tied over the mouth
            lib.sphere(f"{name}_Cover{k}", 0.105 * s, (math.cos(a) * rad, math.sin(a) * rad, 0.555 * s),
                       scale=(1.0, 1.0, 0.45), material="burlap", coll_name=coll_name, parent=root, segments=10, rings=6)
            lib.torus(f"{name}_CoverTie{k}", 0.095 * s, 0.018 * s,
                      (math.cos(a) * rad, math.sin(a) * rad, 0.535 * s), material="rope", coll_name=coll_name,
                      parent=root, major_seg=14, minor_seg=5)
    return root


# ---------------------------------------------------------------------------
# Crates, barrels, sacks, baskets, bales
# ---------------------------------------------------------------------------
def crate(name, size=(1.15, 0.82, 0.78), loc=(0, 0, 0), rot=(0, 0, 0), label="ci", parent=None,
          coll_name="PROPS_Cargo", material="wood_weathered", detailed=True, straps=True, seed=0):
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    sx, sy, sz = size
    bev = 0.025 if lib.LOD == "hero" else 0.0
    lib.box(name + "_Box", (sx, sy, sz), (0, 0, sz / 2), material=material, coll_name=coll_name,
            parent=root, tile=1.2, bevel=bev)
    if detailed and lib.LOD == "hero":
        # dark corner battens & top/bottom frame slats
        t = 0.055
        for ix in (-1, 1):
            for iy in (-1, 1):
                lib.box(f"{name}_Corner_{ix}_{iy}", (sx * 0.07, sy * 0.07, sz * 1.005),
                        (ix * (sx / 2 - sx * 0.033), iy * (sy / 2 - sy * 0.033), sz / 2),
                        material="wood_weathered", coll_name=coll_name, parent=root, tile=0.7)
        for z in (sz * 0.08, sz * 0.92):
            for iy in (-1, 1):
                lib.box(f"{name}_SlatX_{iy}_{z:.2f}", (sx * 0.98, 0.035, sz * 0.10),
                        (0, iy * (sy / 2 + 0.015), z), material="wood_weathered", coll_name=coll_name,
                        parent=root, tile=0.8)
            for ix in (-1, 1):
                lib.box(f"{name}_SlatY_{ix}_{z:.2f}", (0.035, sy * 0.98, sz * 0.10),
                        (ix * (sx / 2 + 0.015), 0, z), material="wood_weathered", coll_name=coll_name,
                        parent=root, tile=0.8)
        if straps:
            for ix in (-0.28, 0.28):
                lib.box(f"{name}_StrapX_{ix}", (0.06, sy + 0.08, 0.028), (ix * sx, 0, sz + 0.018),
                        material="iron", coll_name=coll_name, parent=root, tile=0.5)
                lib.box(f"{name}_StrapXf_{ix}", (0.06, 0.028, sz + 0.06), (ix * sx, -sy / 2 - 0.016, sz / 2),
                        material="iron", coll_name=coll_name, parent=root, tile=0.5)
        # rope handles
        for ix in (-1, 1):
            lib.curve_tube(f"{name}_Handle_{ix}",
                           [(ix * (sx / 2 + 0.03), -sy * 0.16, sz * 0.62), (ix * (sx / 2 + 0.11), 0, sz * 0.55),
                            (ix * (sx / 2 + 0.03), sy * 0.16, sz * 0.62)], 0.028, "rope", coll_name,
                           parent=root, bevel_res=1)
    if label:
        mat = LABEL_MATS.get(label)
        if mat:
            lw = min(sx, sz) * 0.62
            lib.plane(name + "_Label", lw, lw, (0.02, -sy / 2 - 0.012, sz * 0.52),
                      material=mat, coll_name=coll_name, parent=root)
    return root


def barrel(name, loc, radius=0.42, height=1.0, rot=(0, 0, 0), parent=None, coll_name="PROPS_Cargo",
           material="wood_teak", hoops=True, filled_top=True):
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    r = radius
    h = height
    prof = [(r * 0.82, 0.0), (r * 0.95, h * 0.12), (r * 1.0, h * 0.5), (r * 0.95, h * 0.88),
            (r * 0.82, h), (r * 0.72, h)]
    lib.lathe(name + "_Staves", prof, material=material, coll_name=coll_name, parent=root, segments=20,
              u_scale=2, v_scale=1.0, smooth=True, cap_bottom=True)
    if filled_top:
        lib.cylinder(name + "_Lid", r * 0.80, 0.05, (0, 0, h - 0.025), material=material, coll_name=coll_name,
                     parent=root, segments=18, tile=0.8)
    if hoops:
        for k, zz in enumerate((h * 0.12, h * 0.35, h * 0.65, h * 0.88)):
            rr = r * (0.95 if k in (0, 3) else 1.0)
            lib.torus(f"{name}_Hoop{k}", rr, 0.028, (0, 0, zz), material="iron", coll_name=coll_name,
                      parent=root, major_seg=20, minor_seg=6)
    return root


def sack(name, loc, scale=1.0, rot=(0, 0, 0), parent=None, coll_name="PROPS_Cargo", material="burlap",
         lean=0.0, seed=0):
    rng = random.Random(seed)
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    sx = 0.48 * scale
    sy = 0.36 * scale
    sz = 0.30 * scale
    lib.sphere(name + "_Body", 1.0, (0, 0, sz), scale=(sx, sy, sz), rot=(math.radians(lean), 0, rng.uniform(-0.2, 0.2)),
               material=material, coll_name=coll_name, parent=root, segments=16, rings=10, tile=0.5)
    # tied neck at one end
    lib.sphere(name + "_Neck", 1.0, (sx * 0.75, 0, sz * 1.15), scale=(0.14 * scale, 0.15 * scale, 0.10 * scale),
               material=material, coll_name=coll_name, parent=root, segments=12, rings=8, tile=0.5)
    lib.torus(name + "_Tie", 0.09 * scale, 0.02 * scale, (sx * 0.64, 0, sz * 1.13),
              (0, math.radians(75), 0), material="rope", coll_name=coll_name, parent=root, major_seg=14, minor_seg=5)
    return root


def bale(name, size=(1.3, 0.8, 0.65), loc=(0, 0, 0), rot=(0, 0, 0), material="burlap",
         parent=None, coll_name="PROPS_Cargo", label=None, ropes=True, seed=0):
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    sx, sy, sz = size
    lib.box(name + "_Body", (sx, sy, sz), (0, 0, sz / 2), material=material, coll_name=coll_name,
            parent=root, tile=0.8, bevel=0.10 if lib.LOD == "hero" else 0.0, bevel_segs=3)
    if ropes:
        for ix in (-0.28, 0.28):
            x = ix * sx
            lib.curve_tube(f"{name}_RopeTop{ix}", [(x, -sy / 2 - 0.01, sz * 0.55), (x, 0, sz + 0.025),
                                                    (x, sy / 2 + 0.01, sz * 0.55)], 0.022, "rope",
                           coll_name, parent=root, bevel_res=1)
            lib.curve_tube(f"{name}_RopeSide{ix}", [(x, -sy / 2 - 0.02, sz * 0.05), (x, -sy / 2 - 0.02, sz * 0.92)],
                           0.022, "rope", coll_name, parent=root, bevel_res=1)
    if label:
        m = LABEL_MATS.get(label)
        if m:
            lw = min(sx, sz) * 0.45
            lib.plane(name + "_Tag", lw, lw, (0, -sy / 2 - 0.015, sz * 0.56), material=m,
                      coll_name=coll_name, parent=root)
    return root


def basket(name, loc, radius=0.42, height=0.36, content="spice", content_material=None, parent=None,
           coll_name="PROPS_Street", rot=(0, 0, 0), seed=0, material="burlap", handles=True):
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    r = radius
    h = height
    prof = [(r * 0.62, 0.0), (r * 0.75, h * 0.12), (r * 0.95, h * 0.75), (r * 1.0, h)]
    # open basket: build outer wall + rim; add contents slightly above
    lib.lathe(name + "_Weave", prof, material=material, coll_name=coll_name, parent=root, segments=18,
              u_scale=2, v_scale=1.0, smooth=True, cap_bottom=True)
    lib.torus(name + "_Rim", r * 0.98, r * 0.06, (0, 0, h), material="bamboo_dark", coll_name=coll_name,
              parent=root, major_seg=18, minor_seg=6)
    if content == "spice":
        col = content_material or "spice_yellow"
        lib.sphere(name + "_Mound", 1.0, (0, 0, h * 0.95),
                   scale=(r * 0.86, r * 0.86, r * 0.42), material=col, coll_name=coll_name, parent=root,
                   segments=16, rings=8)
        # wooden scoop
        lib.box(name + "_Scoop", (0.05, 0.34, 0.035), (r * 0.22, -r * 0.25, h + r * 0.24),
                rot=(math.radians(14), 0, math.radians(-35)), material="wood_teak", coll_name=coll_name, parent=root,
                tile=0.5)
    elif content == "grain":
        lib.sphere(name + "_Mound", 1.0, (0, 0, h * 0.93), scale=(r * 0.84, r * 0.84, r * 0.28),
                   material=content_material or "dough", coll_name=coll_name, parent=root, segments=16, rings=8)
    elif content == "fish":
        for k in range(5):
            a = k * 1.3 + seed
            lib.sphere(f"{name}_Fish{k}", 1.0, (math.cos(a) * r * 0.32, math.sin(a) * r * 0.32, h + 0.04),
                       scale=(0.22, 0.065, 0.045), rot=(0, 0, a + 0.5), material="fish", coll_name=coll_name,
                       parent=root, segments=12, rings=6)
        lib.sphere(name + "_Ice", 1.0, (0, 0, h * 0.98), scale=(r * 0.78, r * 0.78, 0.06), material="dull_white",
                   coll_name=coll_name, parent=root, segments=14, rings=6)
    elif content == "porcelain":
        bowl_stack(name + "_Bowls", (0, 0, h * 0.75), count=4, scale=0.85, parent=root, coll_name=coll_name)
    elif content == "fruit":
        rng = random.Random(seed)
        for k in range(10):
            a = rng.uniform(0, 6.28)
            rr = rng.uniform(0, r * 0.55)
            lib.sphere(f"{name}_Fruit{k}", r * rng.uniform(0.18, 0.23), (math.cos(a) * rr, math.sin(a) * rr, h * 0.9 + 0.03),
                       material=rng.choice(["spice_yellow", "spice_red", "dull_green"]), coll_name=coll_name,
                       parent=root, segments=12, rings=8)
    if handles:
        for sgn in (-1, 1):
            pts = [(sgn * r * 0.95, 0, h), (sgn * r * 1.14, 0, h * 0.8), (sgn * r * 1.05, 0, h * 0.52),
                   (sgn * r * 0.86, 0, h * 0.35)]
            lib.curve_tube(f"{name}_Handle{sgn}", pts, 0.026, "rope", coll_name, parent=root, bevel_res=1)
    return root


def jar_crate(name, loc, rot=(0, 0, 0), parent=None, coll_name="PROPS_Cargo", seed=0):
    """Open wooden crate carrying four straw-packed porcelain jars."""
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    # open frame box: bottom, 4 sides (top open)
    W, D, H = 1.3, 0.9, 0.6
    lib.box(name + "_Bottom", (W, D, 0.06), (0, 0, 0.03), material="wood_weathered", coll_name=coll_name,
            parent=root, tile=1.0)
    for ix in (-1, 1):
        lib.box(f"{name}_SideX{ix}", (0.05, D, H), (ix * (W / 2 - 0.025), 0, H / 2), material="wood_weathered",
                coll_name=coll_name, parent=root, tile=1.0, bevel=0.012 if lib.LOD == "hero" else 0.0)
    for iy in (-1, 1):
        lib.box(f"{name}_SideY{iy}", (W, 0.05, H), (0, iy * (D / 2 - 0.025), H / 2), material="wood_weathered",
                coll_name=coll_name, parent=root, tile=1.0, bevel=0.012 if lib.LOD == "hero" else 0.0)
    # straw packing
    lib.box(name + "_Straw", (W - 0.12, D - 0.12, H * 0.55), (0, 0, H * 0.30), material="straw",
            coll_name=coll_name, parent=root, tile=0.5)
    rng = random.Random(seed)
    positions = [(-W * 0.23, -D * 0.2), (W * 0.23, -D * 0.2), (-W * 0.23, D * 0.2), (W * 0.23, D * 0.2)]
    for k, (x, y) in enumerate(positions):
        style = "meiping" if k % 2 == 0 else "bottle"
        porcelain_vase(f"{name}_Jar{k}", (x, y, H * 0.42), 0.74, style,
                       rng.choice(["ceramic_blue", "ceramic_blue", "celadon"]), parent=root,
                       coll_name=coll_name, seed=seed + k)
    # rope handles
    for sgn in (-1, 1):
        lib.curve_tube(f"{name}_Handle{sgn}", [(sgn * (W / 2 + 0.02), -D * 0.18, H * 0.72),
                                               (sgn * (W / 2 + 0.12), 0, H * 0.65),
                                               (sgn * (W / 2 + 0.02), D * 0.18, H * 0.72)], 0.028, "rope",
                       coll_name, parent=root, bevel_res=1)
    return root


def rope_coil(name, loc, radius=0.45, turns=4.0, parent=None, coll_name="PROPS_Cargo", rot=(0, 0, 0),
              height=0.12, tube=0.035):
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    pts = lib.spiral_points((0, 0), radius * 0.28, radius, 0.02, height, turns, n=80)
    lib.curve_tube(name + "_Coil", pts, tube, "rope", coll_name, parent=root, bevel_res=2)
    return root


def hanging_goods(name, loc, parent=None, coll_name="PROPS_Street", kind="fish", count=5, width=1.4,
                  top_z=2.6):
    """Hanging strings of dried fish or sausages under an eave."""
    root = lib.empty(name + "_Root", loc, coll_name=coll_name, parent=parent)
    for k in range(count):
        x = -width / 2 + width * k / max(1, count - 1)
        length = 0.8 + 0.25 * ((k * 7) % 3) / 2.0
        lib.curve_tube(f"{name}_String{k}", [(x, 0, top_z), (x, 0, top_z - length - 0.2)], 0.012, "rope",
                       coll_name, parent=root, bevel_res=1)
        for j in range(3):
            z = top_z - 0.25 - j * length / 3.2
            if kind == "fish":
                lib.sphere(f"{name}_Fish{k}_{j}", 1.0, (x, 0, z), scale=(0.065, 0.025, 0.18),
                           rot=(0, 0.1 * j, 0.25 * ((k + j) % 2)), material="fish", coll_name=coll_name,
                           parent=root, segments=10, rings=6)
            else:
                lib.sphere(f"{name}_Sausage{k}_{j}", 1.0, (x, 0, z), scale=(0.10, 0.05, 0.065),
                           material="meat", coll_name=coll_name, parent=root, segments=10, rings=6)
    return root


def banner_flag(name, text_material, loc, width=1.2, height=3.2, rot=(0, 0, 0), parent=None,
                coll_name="PROPS_Signs", amp=0.10, phase=0.0):
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    lib.cloth_panel(name + "_Cloth", width, height, (0, 0, 0), material=text_material,
                    coll_name=coll_name, parent=root, nx=8, ny=12, amp=amp, freq=1.8, phase=phase,
                    anchor="top")
    # top rod
    lib.cylinder(name + "_Rod", 0.035, width + 0.3, (0, 0, 0.0), rot=(0, math.radians(90), 0),
                 material="bamboo_dark", coll_name=coll_name, parent=root, segments=8, tile=0.5)
    return root


def pallet_stack(name, loc, rot=(0, 0, 0), parent=None, coll_name="PROPS_Cargo", seed=0, labels=("ci", "ci", "cha")):
    """A small pyramid of crates (with slight random offsets) for the quayside."""
    rng = random.Random(seed)
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    lib.box(name + "_Skid", (2.3, 1.25, 0.14), (0, 0, 0.07), material="wood_weathered", coll_name=coll_name,
            parent=root, tile=1.0, bevel=0.03 if lib.LOD == "hero" else 0.0)
    for iy in (-0.3, 0.3):
        lib.box(f"{name}_SkidBeam{iy}", (2.2, 0.14, 0.14), (0, iy, -0.01), material="wood_weathered",
                coll_name=coll_name, parent=root, tile=1.0)
    # three crates on the bottom, two on top
    for i, x in enumerate((-0.72, 0.02, 0.76)):
        crate(f"{name}_CrateA{i}", (0.72, 0.95, 0.72), (x, rng.uniform(-0.04, 0.04), 0.15),
              (0, 0, rng.uniform(-0.03, 0.03)), labels[i % len(labels)], parent=root, coll_name=coll_name,
              detailed=(i == 0), seed=seed + i)
    for i, x in enumerate((-0.56, 0.22)):
        crate(f"{name}_CrateB{i}", (0.68, 0.90, 0.66), (x + rng.uniform(-0.04, 0.04), -0.02, 0.88),
              (0, 0, rng.uniform(-0.06, 0.06)), labels[(i + 1) % len(labels)], parent=root, coll_name=coll_name,
              detailed=True, seed=seed + 10 + i)
    crate(f"{name}_CrateC", (0.62, 0.82, 0.58), (0.0, 0.0, 1.55), (0, 0, rng.uniform(-0.25, 0.25)), labels[0],
          parent=root, coll_name=coll_name, detailed=False, seed=seed + 20)
    return root


def make_tea_chest(name, loc, rot=(0, 0, 0), parent=None, coll_name="PROPS_Cargo", label="cha"):
    """Smaller square tea chest with paper labels and rope binding."""
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    lib.box(name + "_Chest", (0.62, 0.50, 0.52), (0, 0, 0.26), material="wood_teak", coll_name=coll_name,
            parent=root, tile=0.7, bevel=0.025 if lib.LOD == "hero" else 0.0)
    m = LABEL_MATS[label]
    lib.plane(name + "_LabelFront", 0.34, 0.34, (0, -0.256, 0.27), material=m, coll_name=coll_name, parent=root)
    lib.plane(name + "_LabelSide", 0.30, 0.30, (0.316, 0, 0.27), rot=(0, 0, math.pi / 2), material=m,
              coll_name=coll_name, parent=root)
    for sgn in (-1, 1):
        lib.box(f"{name}_Band{sgn}", (0.035, 0.54, 0.55), (sgn * 0.18, 0, 0.265), material="iron",
                coll_name=coll_name, parent=root, tile=0.5)
    return root


tea_chest = make_tea_chest


def make_silk_rolls(name, loc, rot=(0, 0, 0), parent=None, coll_name="PROPS_Street", count=7, seed=0,
                    colors=("silk_red", "silk_gold", "silk_blue", "silk_green", "silk_pink", "silk_cream")):
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    rng = random.Random(seed)
    # stacked triangular pyramid of rolls seen end-on
    rows = [count, count - 1, count - 2]
    z = 0.12
    idx = 0
    for r_i, n in enumerate(rows):
        if n <= 0:
            continue
        for k in range(n):
            x = (k - (n - 1) / 2.0) * 0.24
            mat = colors[idx % len(colors)]
            lib.cylinder(f"{name}_Roll{idx}", 0.105, 0.85, (x, 0, z + r_i * 0.175),
                         rot=(math.radians(90), 0, rng.uniform(-0.02, 0.02)), material=mat,
                         coll_name=coll_name, parent=root, segments=14, tile=0.6)
            # rolled cloth edge (a darker torus at the front)
            lib.torus(f"{name}_RollEnd{idx}", 0.085, 0.018, (x, -0.43, z + r_i * 0.175),
                      rot=(math.radians(90), 0, 0), material=mat, coll_name=coll_name, parent=root,
                      major_seg=14, minor_seg=5)
            idx += 1
    return root
