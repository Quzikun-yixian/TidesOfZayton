"""Terrain, sea, seawalls, wharves and distant mountains."""
from __future__ import annotations

import math
import random

import bmesh
import bpy
from mathutils import Vector

import harbor_lib as lib


# ---------------------------------------------------------------------------
# Water
# ---------------------------------------------------------------------------
def build_water():
    if lib.LOD == "web":
        return None
    # A large, dense-ish plane: wave shading is done in the Cycles material, but the
    # grid still helps the sun glints break up over distance.
    nx = 64
    ny = 64
    x0, x1 = -700.0, 700.0
    y0, y1 = -900.0, 1500.0
    verts = []
    faces = []
    for iy in range(ny + 1):
        v = iy / ny
        # denser near the harbour, sparser out toward the horizon
        y = y0 + (y1 - y0) * (v ** 1.7)
        for ix in range(nx + 1):
            u = ix / nx
            x = x0 + (x1 - x0) * u
            verts.append((x, y, lib.WATER_Z))
    for iy in range(ny):
        for ix in range(nx):
            a = iy * (nx + 1) + ix
            b = a + 1
            c = a + (nx + 1) + 1
            d = a + (nx + 1)
            faces.append((a, b, c, d))
    ob = lib.mesh_obj("Bay_Water", verts, faces, "water_cycles", "WATER", smooth=True, recalc=False)
    try:
        ob.visible_shadow = False
        ob.visible_diffuse = False
        ob.visible_glossy = True
    except Exception:
        pass
    return ob


# ---------------------------------------------------------------------------
# Quay foundations, paving and steps
# ---------------------------------------------------------------------------
def cap_row_x(prefix, x0, x1, y, z_top=2.60, width=2.42, depth=1.3, height=0.46, mat="stone_blocks",
              coll_name="ARCH_Quay", rng=None, y_jitter=0.02, gap=0.025, parent=None):
    rng = rng or random.Random(1)
    n = max(1, int(round((x1 - x0) / width)))
    w = (x1 - x0) / n
    for i in range(n):
        x = x0 + (i + 0.5) * w
        jz = rng.uniform(-0.018, 0.018)
        jy = rng.uniform(-y_jitter, y_jitter)
        lib.box(f"{prefix}_{i:02d}", (w - gap, depth + rng.uniform(-0.05, 0.06), height),
                (x, y + jy, z_top - height / 2 + jz), (0, 0, rng.uniform(-0.008, 0.008)),
                mat, coll_name, tile=2.0, bevel=0.075 if lib.LOD == "hero" else 0.0, parent=parent)


def cap_row_y(prefix, y0, y1, x, z_top=2.60, width=2.42, depth=1.3, height=0.46, mat="stone_blocks",
              coll_name="ARCH_Quay", rng=None, x_jitter=0.02, gap=0.025, parent=None):
    rng = rng or random.Random(2)
    n = max(1, int(round((y1 - y0) / width)))
    w = (y1 - y0) / n
    for i in range(n):
        y = y0 + (i + 0.5) * w
        jz = rng.uniform(-0.018, 0.018)
        jx = rng.uniform(-x_jitter, x_jitter)
        lib.box(f"{prefix}_{i:02d}", (depth + rng.uniform(-0.05, 0.06), w - gap, height),
                (x + jx, y, z_top - height / 2 + jz), (0, 0, rng.uniform(-0.008, 0.008)),
                mat, coll_name, tile=2.0, bevel=0.075 if lib.LOD == "hero" else 0.0, parent=parent)


def build_quay():
    rng = random.Random(113)
    # ---- main land block -------------------------------------------------
    lib.box("Quay_LandFoundation", (242, 169, 4.85), (3, 80.5, 0.15), material="stone_blocks",
            coll_name="ARCH_Quay", tile=2.4)
    # paving surface of the waterfront street (ends at the city wall)
    lib.box("Quay_Paving", (230, 96, 0.08), (3, 44, 2.56), material="stone_flag",
            coll_name="ARCH_Quay", tile=3.0)
    # central street raised a little above the paving
    lib.box("Street_Central", (25.0, 92, 0.035), (11.2, 48.0, 2.615), material="stone_flag",
            coll_name="ARCH_Quay", tile=2.2, uv_offset=(0.3, 0.2))
    lib.box("Street_West", (10, 58, 0.03), (-46, 30, 2.61), material="brick_dust",
            coll_name="ARCH_Quay", tile=2.2, uv_offset=(0.1, 0.7))

    # ---- continuous stone curb along the whole waterfront ----------------
    cap_row_x("QuayCap_Front", -112, 118, -4.32, z_top=2.70, rng=rng)
    # a second, lower scattered course of larger footing stones at the waterline
    for i in range(40):
        x = rng.uniform(-112, 117)
        if -50 < x < -30 or 68 < x < 78:
            continue
        w = rng.uniform(1.1, 2.2)
        lib.box(f"QuayFooting_{i:02d}", (w, rng.uniform(0.6, 1.0), rng.uniform(0.45, 0.7)),
                (x, -4.20, rng.uniform(-0.05, 0.22)), material="stone_blocks",
                coll_name="ARCH_Quay", tile=1.6, bevel=0.06 if lib.LOD == "hero" else 0.0)

    # wet, mossy waterline band (dark, glossy)
    lib.box("Quay_WetBand", (230, 0.06, 0.55), (3, -4.06, 0.18), material="moss",
            coll_name="ARCH_Quay", tile=2.0)

    # ---- main T-shaped wharf --------------------------------------------
    wx0, wx1, wy0 = lib.WHARF_X0, lib.WHARF_X1, lib.WHARF_Y0
    wy1 = lib.QUAY_FRONT_Y
    wcx, wcy = (wx0 + wx1) / 2, (wy0 + wy1) / 2
    wlen, wdep = wx1 - wx0, wy1 - wy0
    lib.box("Wharf_Foundation", (wlen, wdep, 4.7), (wcx, wcy, 2.55 - 2.35), material="stone_blocks",
            coll_name="ARCH_Quay", tile=2.4)
    lib.box("Wharf_Paving", (wlen - 0.2, wdep - 0.2, 0.10), (wcx, wcy, 2.55), material="stone_flag",
            coll_name="ARCH_Quay", tile=2.8, uv_offset=(0.4, 0.1))
    cap_row_x("WharfCap_South", wx0, wx1, wy0 - 0.22, z_top=2.70, rng=rng)
    cap_row_y("WharfCap_West", wy0, wy1, wx0 - 0.22, z_top=2.70, rng=rng)
    cap_row_y("WharfCap_East", wy0, wy1, wx1 + 0.22, z_top=2.70, rng=rng)

    # ---- east cargo pier -------------------------------------------------
    ex0, ex1, ey0, ey1 = 50.0, 72.0, -21.0, -4.0
    ecx, ecy = (ex0 + ex1) / 2, (ey0 + ey1) / 2
    lib.box("EastPier_Foundation", (ex1 - ex0, ey1 - ey0, 4.7), (ecx, ecy, 0.2), material="stone_blocks",
            coll_name="ARCH_Quay", tile=2.4)
    lib.box("EastPier_Paving", (ex1 - ex0 - 0.2, ey1 - ey0 - 0.2, 0.10), (ecx, ecy, 2.55), material="stone_flag",
            coll_name="ARCH_Quay", tile=2.8, uv_offset=(0.2, 0.6))
    cap_row_x("EastPierCap_South", ex0, ex1, ey0 - 0.22, z_top=2.70, rng=rng)
    cap_row_y("EastPierCap_West", ey0, ey1, ex0 - 0.22, z_top=2.70, rng=rng)
    cap_row_y("EastPierCap_East", ey0, ey1, ex1 + 0.22, z_top=2.70, rng=rng)

    # ---- west ferry landing ---------------------------------------------
    lx0, lx1, ly0, ly1 = -86.0, -70.0, -16.0, -4.0
    lcx, lcy = (lx0 + lx1) / 2, (ly0 + ly1) / 2
    lib.box("WestLanding_Foundation", (lx1 - lx0, ly1 - ly0, 4.4), (lcx, lcy, 0.35), material="stone_blocks",
            coll_name="ARCH_Quay", tile=2.2)
    lib.box("WestLanding_Paving", (lx1 - lx0 - 0.2, ly1 - ly0 - 0.2, 0.10), (lcx, lcy, 2.55), material="stone_flag",
            coll_name="ARCH_Quay", tile=2.6, uv_offset=(0.7, 0.2))
    cap_row_x("WestLandingCap", lx0, lx1, ly0 - 0.2, z_top=2.68, rng=rng, width=2.1, depth=1.1)
    cap_row_y("WestLandingCapW", ly0, ly1, lx0 - 0.2, z_top=2.68, rng=rng, width=2.1, depth=1.1)
    cap_row_y("WestLandingCapE", ly0, ly1, lx1 + 0.2, z_top=2.68, rng=rng, width=2.1, depth=1.1)

    # ---- grand stone stairs descending into the water --------------------
    build_stairs("QuayStairs_West", center_x=-43.0, width=9.0, y_top=-4.05, z_top=2.60,
                 steps=10, step_h=0.26, step_d=0.72)
    build_stairs("QuayStairs_East", center_x=96.0, width=7.0, y_top=-4.05, z_top=2.60,
                 steps=10, step_h=0.26, step_d=0.72)
    # steps from the wharf down to the water (on the east side, next to the junk)
    build_stairs("WharfStairs", center_x=11.3, width=3.6, y_top=lib.WHARF_Y0 - 0.25, z_top=2.60,
                 steps=9, step_h=0.29, step_d=0.62, axis="y", side_rails=True)

    # ---- extra rough footing stones + seaside boulders --------------------
    for i in range(26):
        side = rng.choice([-1, 1])
        if side == -1:
            bx, by = rng.uniform(-105, 112), -4.9 - rng.uniform(0.0, 1.2)
        else:
            bx, by = rng.uniform(-108, 114), -5.5 - rng.uniform(0.0, 1.6)
        if (-52 < bx < -34) or (60 < bx < 74):
            continue
        lib.sphere(f"ShoreRock_{i:02d}", rng.uniform(0.35, 0.95), (bx, by, rng.uniform(-0.1, 0.25)),
                   scale=(rng.uniform(0.8, 1.5), rng.uniform(0.7, 1.2), rng.uniform(0.5, 0.9)),
                   rot=(rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, 3.14)),
                   material="stone_blocks", coll_name="ARCH_Quay", segments=10, rings=6, tile=1.2)

    # ---- bollards (stone posts) along edges ------------------------------
    main_quay_bollards = [-104, -88, -74, -58, -30, -20, 4, 24, 34, 42, 82, 88, 108]
    for i, x in enumerate(main_quay_bollards):
        build_bollard(f"Bollard_Quay_{i:02d}", (x, -2.8, 2.62))
    wharf_bollards = [(-16.8, -26.2), (-8.2, -26.2), (1.2, -26.2), (8.6, -26.2), (-18.0, -19.0), (12.0, -22.0)]
    for i, (x, y) in enumerate(wharf_bollards):
        build_bollard(f"Bollard_Wharf_{i:02d}", (x, y, 2.62))
    for i, (x, y) in enumerate([(52, -19.2), (62, -19.2), (70, -19.2)]):
        build_bollard(f"Bollard_EastPier_{i:02d}", (x, y, 2.62))
    for i, (x, y) in enumerate([(-84.0, -14.2), (-78.0, -14.2), (-72.0, -14.2)]):
        build_bollard(f"Bollard_Landing_{i:02d}", (x, y, 2.62))

    # ---- iron rings & coiled ropes at a few bollards ----------------------
    for i, (x, y) in enumerate([(-30, -2.4), (4, -2.4), (34, -2.4), (8.6, -25.8), (-16.8, -25.8)]):
        lib.torus(f"MooringRing_{i}", 0.22, 0.045, (x + 0.3, y - 0.15, 2.42), (math.radians(90), 0, 0),
                  "iron", "ARCH_Quay", major_seg=16, minor_seg=6)
    rope_spots = [(-28.4, -2.3, 2.63), (2.2, -24.7, 2.63), (9.2, -24.9, 2.63), (35.5, -2.0, 2.63),
                  (54.0, -17.8, 2.63)]
    for i, p in enumerate(rope_spots):
        coil = lib.spiral_points((p[0], p[1]), 0.16, 0.55, 0.02, 0.12, 3.4, n=70)
        lib.curve_tube(f"RopeCoil_{i}", [(x, y, p[2] + z) for x, y, z in coil], 0.038, "rope",
                       "ARCH_Quay", bevel_res=2)

    # ---- sea wall buttresses, drains, small details -----------------------
    for i, x in enumerate([-92, -64, -18, 30, 78, 104]):
        lib.box(f"SeawallButtress_{i}", (1.3, 1.0, 3.6), (x, -4.55, 0.6), material="stone_blocks",
                coll_name="ARCH_Quay", tile=1.8, bevel=0.08 if lib.LOD == "hero" else 0.0)
        lib.box(f"SeawallDrain_{i}", (0.35, 0.08, 0.3), (x + 1.8, -4.06, 1.35), material="ink",
                coll_name="ARCH_Quay", tile=1.0)


def build_stairs(name, center_x, width, y_top, z_top, steps=10, step_h=0.27, step_d=0.72,
                 axis="y", side_rails=False):
    """Stone steps descending from a quay edge (top edge at y_top)."""
    for i in range(steps):
        top = z_top - i * step_h
        y = y_top - (i + 0.5) * step_d
        lib.box(f"{name}_Step_{i:02d}", (width, step_d + 0.03, step_h + 0.25),
                (center_x, y, top - (step_h + 0.25) / 2), material="stone_flag",
                coll_name="ARCH_Quay", tile=2.2, bevel=0.035 if lib.LOD == "hero" else 0.0,
                uv_offset=(0.13 * i, 0.07 * i))
    # cheek walls
    for s, dx in (("L", -width / 2 - 0.35), ("R", width / 2 + 0.35)):
        if side_rails:
            continue
        lib.box(f"{name}_Cheek_{s}", (0.7, steps * step_d + 1.3, 3.8),
                (center_x + dx, y_top - steps * step_d / 2, z_top - 1.3), material="stone_blocks",
                coll_name="ARCH_Quay", tile=2.0, bevel=0.08 if lib.LOD == "hero" else 0.0)
    if side_rails:
        # short stone newel posts and a rope handrail
        for s, dx in (("L", -width / 2 - 0.28), ("R", width / 2 + 0.28)):
            p_top = (center_x + dx, y_top - 0.3, z_top + 0.9)
            p_bot = (center_x + dx, y_top - steps * step_d + 0.4, z_top - steps * step_h + 0.9)
            for k, p in enumerate((p_top, p_bot)):
                lib.cylinder(f"{name}_Newel_{s}_{k}", 0.22, 1.45, (p[0], p[1], p[2] - 0.3), material="stone_blocks",
                             coll_name="ARCH_Quay", tile=1.0, segments=10)
            lib.rope(f"{name}_Rail_{s}", (p_top[0], p_top[1], p_top[2] - 0.02),
                     (p_bot[0], p_bot[1], p_bot[2] - 0.02), sag=0.35, radius=0.045,
                     coll_name="ARCH_Quay", n=10)


def build_bollard(name, loc, height=1.0, radius=0.33):
    prof = [(radius * 1.15, 0.0), (radius * 1.12, 0.08), (radius, 0.16), (radius * 0.92, height - 0.22),
            (radius * 1.02, height - 0.10), (radius * 0.92, height - 0.02), (radius * 0.55, height + 0.04), (0.0, height + 0.05)]
    lib.lathe(name, prof, loc, material="stone_blocks", coll_name="ARCH_Quay", segments=14, tile=1.0,
              u_scale=2, v_scale=1.0, smooth=True)
    # a rope wrap near the neck
    for k in range(2):
        lib.torus(f"{name}_rope{k}", radius * 0.98, 0.045, (loc[0], loc[1], loc[2] + 0.62 + 0.08 * k),
                  material="rope", coll_name="ARCH_Quay", major_seg=18, minor_seg=7, tile=0.4)


# ---------------------------------------------------------------------------
# Headlands, back hills, distant ranges
# ---------------------------------------------------------------------------
def _noise2(x, y):
    return (math.sin(x * 0.19 + 1.3) * math.sin(y * 0.17 + 0.6)
            + 0.55 * math.sin(x * 0.41 - 0.2) * math.cos(y * 0.33 + 1.1)
            + 0.30 * math.sin(x * 0.87 + 0.4) * math.sin(y * 0.71 - 0.3))


def headland_left(x, y):
    cx, cy, rx, ry, H = -166.0, 4.0, 64.0, 90.0, 34.0
    dx, dy = (x - cx) / rx, (y - cy) / ry
    r2 = dx * dx + dy * dy
    if r2 >= 1.0:
        return -1.0
    base = H * (max(0.0, 1.0 - r2) ** 1.28)
    n = _noise2(x, y) * (0.35 + 0.65 * min(1.0, r2 * 2.2))
    return base + n * 2.6 * (r2 ** 0.5)


def headland_right(x, y):
    cx, cy, rx, ry, H = 196.0, 4.0, 52.0, 68.0, 20.0
    dx, dy = (x - cx) / rx, (y - cy) / ry
    r2 = dx * dx + dy * dy
    if r2 >= 1.0:
        return -1.0
    base = H * (max(0.0, 1.0 - r2) ** 1.2)
    n = _noise2(x + 33.0, y - 7.0) * (0.3 + 0.7 * min(1.0, r2 * 2.2))
    return base + n * 1.8 * (r2 ** 0.5)


def back_hills(x, y):
    if y < 150.0:
        return -1.0
    s = lib.smoothstep(152.0, 214.0, y)
    ridge = 15.0 + 9.0 * math.sin(x * 0.022 + 0.4) + 6.0 * math.sin(x * 0.052 + 1.3) + 4.0 * math.cos(x * 0.115)
    bumps = (30.0 * math.exp(-(((x - 78) / 85) ** 2 + ((y - 268) / 62) ** 2))
             + 24.0 * math.exp(-(((x + 96) / 80) ** 2 + ((y - 255) / 58) ** 2))
             + 20.0 * math.exp(-(((x - 235) / 70) ** 2 + ((y - 280) / 55) ** 2))
             + 16.0 * math.exp(-(((x + 250) / 70) ** 2 + ((y - 270) / 50) ** 2)))
    n = _noise2(x * 1.2 + 50, y * 1.2) * 2.0
    return s * (ridge + bumps + n)


def hill_mesh(name, x0, x1, y0, y1, nx, ny, height_fn, coll_name="ARCH_Hills", mats=("ground_grass", "cliff_rock"),
              tile=11.0, min_height=0.05, smooth=True, slope_threshold=0.9):
    verts = []
    hs = []
    for iy in range(ny + 1):
        y = y0 + (y1 - y0) * iy / ny
        for ix in range(nx + 1):
            x = x0 + (x1 - x0) * ix / nx
            z = height_fn(x, y)
            verts.append((x, y, z))
            hs.append(z)
    faces = []
    fslope = []
    for iy in range(ny):
        for ix in range(nx):
            a = iy * (nx + 1) + ix
            b = a + 1
            c = a + (nx + 1) + 1
            d = a + (nx + 1)
            zs = [hs[a], hs[b], hs[c], hs[d]]
            if max(zs) < min_height:
                continue
            faces.append((a, b, c, d))
            p0 = Vector(verts[b]) - Vector(verts[a])
            p1 = Vector(verts[c]) - Vector(verts[a])
            nrm = p0.cross(p1)
            slope = 1.0 - (nrm.z / (nrm.length + 1e-9)) if nrm.length > 1e-9 else 0.0
            fslope.append(slope)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    # recalc outward
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    me.update()
    lib.uv_box_mesh(me, tile)
    me.materials.append(lib.mat(mats[0]))
    if len(mats) > 1:
        me.materials.append(lib.mat(mats[1]))
    for i, p in enumerate(me.polygons):
        p.use_smooth = smooth
        if len(mats) > 1 and i < len(fslope):
            slope = fslope[i]
            hcenter = sum(hs[vi] for vi in faces[i]) / len(faces[i])
            if slope > slope_threshold or (hcenter < 2.0 and slope > 0.35):
                p.material_index = 1
    ob = bpy.data.objects.new(name, me)
    lib.coll(coll_name).objects.link(ob)
    return ob


def mountain_ridge(name, y_center, depth, height, base, seed, material, nx=70, ny=6, x0=-760, x1=760):
    rng = random.Random(seed)
    waves = [(rng.uniform(0.003, 0.012), rng.uniform(0, 6.28), rng.uniform(0.2, 0.7)) for _ in range(4)]
    phase = rng.uniform(0, 6.28)
    def h(x, y):
        far = (y - (y_center - depth / 2)) / depth
        u = x
        prof = (0.55 + 0.25 * math.sin(u * waves[0][0] + waves[0][1])
                + 0.16 * math.sin(u * waves[1][0] + waves[1][1])
                + 0.10 * math.sin(u * waves[2][0] + waves[2][1])
                + 0.06 * math.sin(u * waves[3][0] + waves[3][1]))
        prof = max(0.08, prof)
        return base + height * prof * (math.sin(math.pi * max(0.0, min(1.0, far))) ** 0.85)
    return hill_mesh(name, x0, x1, y_center - depth / 2, y_center + depth / 2, nx, ny, h, coll_name="ARCH_Hills",
                     mats=(material,), tile=60.0, min_height=-100.0, smooth=True)


def build_hills():
    # left & right headlands
    hill_mesh("Headland_Left", -232.0, -100.0, -88.0, 96.0, 74 if lib.LOD == "hero" else 44, 92, headland_left,
              tile=14.0, slope_threshold=0.55)
    hill_mesh("Headland_Right", 142.0, 252.0, -66.0, 74.0, 60 if lib.LOD == "hero" else 36, 72, headland_right,
              tile=14.0, slope_threshold=0.55)
    # rolling hills behind the city
    hill_mesh("BackHills", -330.0, 330.0, 148.0, 430.0, 110 if lib.LOD == "hero" else 60, 66, back_hills,
              tile=18.0, slope_threshold=0.9, mats=("ground_grass", "cliff_rock"), min_height=1.0)
    # layered distant mountains, progressively hazier
    mountain_ridge("FarRidge_1", 500.0, 120.0, 95.0, 2.0, 31, "mountain_3", nx=72, ny=6)
    mountain_ridge("FarRidge_2", 660.0, 150.0, 135.0, 2.0, 32, "mountain_2", nx=72, ny=6)
    mountain_ridge("FarRidge_3", 860.0, 190.0, 170.0, 2.0, 33, "mountain_1", nx=72, ny=6)
    mountain_ridge("FarRidge_4", 1140.0, 210.0, 200.0, 2.0, 34, "mountain_1", nx=72, ny=6, x0=-1000, x1=1000)


def build_environment():
    build_water()
    build_quay()
    build_hills()
