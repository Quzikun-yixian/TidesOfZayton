"""Quanzhou waterfront quarter, city wall, gate tower, pagodas and background city."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

import harbor_lib as lib
import arch_lib
import prop_factory as pf


FOOTPRINTS = []


def reserve(x0, x1, y0, y1, label=""):
    FOOTPRINTS.append((x0, x1, y0, y1, label))


def is_free(x0, x1, y0, y1, margin=0.3):
    for a0, a1, b0, b1, _ in FOOTPRINTS:
        if x0 < a1 + margin and x1 > a0 - margin and y0 < b1 + margin and y1 > b0 - margin:
            return False
    return True


TILE = {
    "red_brick": 1.2, "lime_plaster": 2.5, "stone_blocks": 2.0, "stone_flag": 2.2,
    "wood_red": 1.4, "wood_teak": 1.2, "wood_weathered": 1.6, "wood_deck": 1.8,
    "roof_tile": 0.9, "burlap": 0.6, "plaster": 2.5,
}


def T(mat, default=1.5):
    return TILE.get(mat, default)


def gable_infill(name, x, yc, half_depth, z_eave, rise, thickness, material, parent, coll_name="ARCH_Buildings"):
    h = rise * 0.86
    x0, x1 = x - thickness / 2, x + thickness / 2
    verts = [(x0, yc - half_depth, z_eave), (x0, yc + half_depth, z_eave), (x0, yc, z_eave + h),
             (x1, yc - half_depth, z_eave), (x1, yc + half_depth, z_eave), (x1, yc, z_eave + h)]
    faces = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    return lib.mesh_obj(name, verts, faces, material, coll_name, parent=parent, smooth=False, tile=T(material),
                        recalc=True)


# ---------------------------------------------------------------------------
# Waterfront shop-houses
# ---------------------------------------------------------------------------
def front_house(name, xc, y_front, width, depth, storeys, wall_mat, sign_mat, awning_mat, seed,
                y_jitter=0.0, roof_rise=None, quality=0.93, base_z=2.6, balcony=None, lanterns=True,
                banner_mat=None, coll_name="ARCH_Buildings", shop_opening=True, reserve_=True,
                awning=True, signs=True, eave_lanterns=True):
    rng = random.Random(seed)
    y_front += y_jitter
    broot = lib.empty(name + "_ROOT", (xc, y_front, base_z), coll_name=coll_name)
    ground_h = 3.55
    upper_h = 2.85 if storeys == 2 else 0.0
    wall_h = ground_h + upper_h
    roof_rise = roof_rise or (2.15 if storeys == 2 else 1.85)
    if balcony is None:
        balcony = (storeys == 2 and rng.random() < 0.68)
    band_mat = "lime_plaster" if wall_mat == "red_brick" else "red_brick"
    yc = depth / 2.0
    bev = 0.035 if lib.LOD == "hero" else 0.0
    # plinth
    lib.box(name + "_Plinth", (width + 0.30, depth + 0.30, 0.80), (0, yc, 0.40), material="stone_blocks",
            coll_name=coll_name, parent=broot, tile=2.0, bevel=0.05 if lib.LOD == "hero" else 0.0)
    # walls
    lib.box(name + "_Body", (width, depth, wall_h - 0.55), (0, yc, 0.55 + (wall_h - 0.55) / 2),
            material=wall_mat, coll_name=coll_name, parent=broot, tile=T(wall_mat), bevel=bev)
    # horizontal stone/plaster bands
    for k, (zz, hh) in enumerate([(1.48, 0.20), (ground_h + 0.02, 0.24), (wall_h - 0.10, 0.22)]):
        lib.box(f"{name}_Band{k}", (width + 0.08, depth + 0.08, hh), (0, yc, zz), material=band_mat,
                coll_name=coll_name, parent=broot, tile=T(band_mat), bevel=0.015 if lib.LOD == "hero" else 0.0)
    # corner quoins on the street face
    for sgn in (-1, 1):
        lib.box(f"{name}_Quoin{sgn}", (0.32, 0.10, wall_h - 0.70), (sgn * (width / 2 - 0.13), -0.03, 0.68 + (wall_h - 0.70) / 2),
                material=band_mat, coll_name=coll_name, parent=broot, tile=T(band_mat))

    # ---- ground floor shopfront ------------------------------------------
    opening_w = width * 0.63
    opening_h = ground_h - 1.05
    glow_mat = "window_glow" if rng.random() < 0.55 else "window_dim"
    lib.plane(name + "_ShopGlow", opening_w, opening_h, (0, -0.018, 0.84 + opening_h / 2), material=glow_mat,
              coll_name=coll_name, parent=broot)
    if shop_opening:
        # timber posts and lintel in front of the glowing interior
        for k, px in enumerate((-opening_w / 2 - 0.06, 0.0, opening_w / 2 + 0.06)):
            lib.box(f"{name}_ShopPost{k}", (0.20, 0.25, ground_h - 0.45), (px, -0.14, 0.65 + (ground_h - 0.45) / 2),
                    material="wood_red", coll_name=coll_name, parent=broot, tile=T("wood_red"), bevel=bev)
        lib.box(name + "_ShopLintel", (opening_w + 0.55, 0.28, 0.28), (0, -0.14, ground_h - 0.08),
                material="wood_red", coll_name=coll_name, parent=broot, tile=T("wood_red"), bevel=bev)
        # a suggestion of shelving / interior clutter so the opening is not a flat panel
        for k in range(3):
            zz = 1.25 + k * 0.62
            lib.box(f"{name}_Shelf{k}", (opening_w * 0.88, 0.11, 0.055), (0, -0.085, zz), material="wood_weathered",
                    coll_name=coll_name, parent=broot, tile=T("wood_weathered"))
        # half-open shutter leaves
        for sgn in (-1, 1):
            lib.box(f"{name}_Shutter{sgn}", (opening_w * 0.25, 0.055, opening_h * 0.92),
                    (sgn * (opening_w / 2 + opening_w * 0.09), -0.20, 0.85 + opening_h * 0.46),
                    rot=(0, 0, sgn * 0.42), material="wood_teak", coll_name=coll_name, parent=broot,
                    tile=T("wood_teak"), bevel=0.02 if lib.LOD == "hero" else 0.0)
        # stone threshold
        lib.box(name + "_Threshold", (opening_w + 0.5, 0.55, 0.14), (0, -0.30, 0.68), material="stone_flag",
                coll_name=coll_name, parent=broot, tile=T("stone_flag"))

    # ---- upper storey windows and balcony --------------------------------
    if storeys == 2:
        nwin = 3 if width >= 9.5 else 2
        if balcony:
            xs = [(-width * 0.29 + width * 0.58 * (k + 0.5) / nwin) for k in range(nwin)]
        else:
            xs = [(-width * 0.31 + width * 0.62 * (k + 0.5) / nwin) for k in range(nwin)]
        for k, wx in enumerate(xs):
            glowing = rng.random() < 0.78
            arch_lib.window_figure(f"{name}_WinUp{k}", (wx, -0.045, ground_h + upper_h * 0.58 + 0.10), width=0.82,
                                   height=1.06, parent=broot, coll_name=coll_name, glowing=glowing,
                                   frame_mat="wood_weathered")
            # slim white surround
            lib.box(f"{name}_WinSurround{k}", (1.05, 0.06, 1.28), (wx, 0.012, ground_h + upper_h * 0.58 + 0.10),
                    material=band_mat, coll_name=coll_name, parent=broot, tile=T(band_mat))
        if balcony:
            bz = ground_h + 0.06
            lib.box(name + "_BalconySlab", (width * 0.95, 1.15, 0.15), (0, -0.56, bz), material="wood_teak",
                    coll_name=coll_name, parent=broot, tile=T("wood_teak"), bevel=0.035 if lib.LOD == "hero" else 0.0)
            for k in range(4):
                x = -width * 0.36 + width * 0.72 * k / 3.0
                lib.box(f"{name}_BalconyBeam{k}", (0.16, 1.2, 0.18), (x, -0.52, bz - 0.16), material="wood_red",
                        coll_name=coll_name, parent=broot, tile=T("wood_red"))
            # balustrade
            nb = max(7, int(width * 0.86 / 0.36))
            for k in range(nb + 1):
                x = -width * 0.43 + width * 0.86 * k / nb
                lib.box(f"{name}_Baluster{k}", (0.055, 0.055, 0.92), (x, -1.07, bz + 0.53), material="wood_red",
                        coll_name=coll_name, parent=broot, tile=0.6)
            lib.box(name + "_BalconyRail", (width * 0.90, 0.11, 0.11), (0, -1.07, bz + 1.02), material="wood_red",
                    coll_name=coll_name, parent=broot, tile=T("wood_red"), bevel=0.02 if lib.LOD == "hero" else 0.0)
            lib.box(name + "_BalconyRailMid", (width * 0.88, 0.055, 0.055), (0, -1.07, bz + 0.32), material="wood_red",
                    coll_name=coll_name, parent=broot, tile=0.8)
            # veranda posts rising to the eave
            for k, px in enumerate((-width * 0.42, 0.0, width * 0.42)):
                if abs(px) < 0.01 and width < 8.0:
                    continue
                lib.cylinder(f"{name}_VerandaPost{k}", 0.10, upper_h + 0.16, (px, -1.02, bz + 0.10 + (upper_h + 0.16) / 2),
                             material="wood_red", coll_name=coll_name, parent=broot, segments=10, tile=T("wood_red"))
    else:
        # one-storey shops get a broad blank frieze above the shopfront: add a row of small lattice vents
        for k in range(2):
            x = -width * 0.22 + width * 0.44 * k
            arch_lib.window_figure(f"{name}_Vent{k}", (x, -0.045, ground_h - 0.26), width=0.55, height=0.36,
                                   parent=broot, coll_name=coll_name, glowing=(k == 0 and rng.random() < 0.4),
                                   frame_mat="wood_weathered")

    # ---- roof -------------------------------------------------------------
    arch_lib.make_gable_roof(name + "_Roof", width + 1.55, depth + 1.85, roof_rise, loc=(0, yc, wall_h),
                             parent=broot, coll_name=coll_name, quality=quality, eave_upturn=0.52,
                             ridge_upturn=0.96, rafters=True, ornament=True)
    for sgn in (-1, 1):
        gable_infill(f"{name}_Gable{sgn}", sgn * width / 2, yc, depth / 2, wall_h, roof_rise, 0.12, band_mat, broot,
                     coll_name=coll_name)

    # ---- signage ----------------------------------------------------------
    if signs and sign_mat:
        sign_h = 2.05 if storeys == 2 else 1.70
        sign_w = 0.58 if storeys == 2 else 0.52
        if storeys == 2:
            zc = ground_h + upper_h * 0.58
        else:
            zc = wall_h * 0.65
        side = -1 if rng.random() < 0.5 else 1
        sx = side * (width / 2 - 0.44)
        arch_lib.sign_board(name + "_Sign", sign_mat, width=sign_w, height=sign_h,
                            loc=(sx, -0.30, zc), parent=broot, coll_name=coll_name)
        # bracket arm
        lib.box(name + "_SignBracket", (0.08, 0.42, 0.08), (sx, -0.18, zc + sign_h / 2 + 0.04), material="wood_weathered",
                coll_name=coll_name, parent=broot, tile=0.6)
    if storeys == 2 and balcony and banner_mat:
        bx = (-1 if rng.random() < 0.5 else 1) * width * 0.24
        lib.cloth_panel(name + "_BalconyBanner", 0.62, 1.85, (bx, -1.13, ground_h + 0.10),
                        material=banner_mat, coll_name=coll_name, parent=broot, nx=4, ny=8, amp=0.075,
                        freq=1.5, phase=rng.uniform(0, 3), anchor="top")
        lib.box(name + "_BannerRod", (0.74, 0.055, 0.055), (bx, -1.13, ground_h + 0.12), material="bamboo_dark",
                coll_name=coll_name, parent=broot, tile=0.5)

    # ---- awning -----------------------------------------------------------
    if awning:
        arch_lib.awning(name + "_Awning", width * 0.72, 2.05, (0, -0.015, ground_h - 0.27), parent=broot,
                        coll_name="PROPS_Street", material=awning_mat, drop=0.43, wave=0.06, poles=True,
                        tile=1.2, uv_scale=(width * 0.72 / 1.1, 2.05 / 1.1))

    # ---- eave lanterns ----------------------------------------------------
    if lanterns and eave_lanterns:
        for k, sgn in enumerate((-1, 1)):
            col = "lantern_red" if (k + seed) % 3 else "lantern_gold"
            pf.make_lantern(f"{name}_EaveLantern{k}", (sgn * width * 0.32, -0.74, wall_h - 0.04), scale=0.72,
                            color=col, parent=broot, coll_name="PROPS_Lanterns", hang=0.32, tassel=True)

    if reserve_:
        reserve(xc - width / 2 - 0.45, xc + width / 2 + 0.45, y_front - 0.6, y_front + depth + 0.9, name)
    return broot


# ---------------------------------------------------------------------------
# Simpler houses for the dense background city
# ---------------------------------------------------------------------------
def far_house(name, xc, y_front, width, depth, storeys, wall_mat, seed, quality=0.55, base_z=2.6,
              coll_name="ARCH_City", windows=True, lantern=False, reserve_=True, roof_rise=None):
    rng = random.Random(seed)
    broot = lib.empty(name + "_ROOT", (xc, y_front, base_z), coll_name=coll_name)
    ground_h = 3.45
    upper_h = 2.65 if storeys == 2 else 0.0
    wall_h = ground_h + upper_h
    roof_rise = roof_rise or (2.0 if storeys == 2 else 1.7)
    band_mat = "lime_plaster" if wall_mat == "red_brick" else "red_brick"
    yc = depth / 2.0
    lib.box(name + "_Plinth", (width + 0.25, depth + 0.25, 0.65), (0, yc, 0.325), material="stone_blocks",
            coll_name=coll_name, parent=broot, tile=2.0)
    lib.box(name + "_Body", (width, depth, wall_h - 0.4), (0, yc, 0.4 + (wall_h - 0.4) / 2), material=wall_mat,
            coll_name=coll_name, parent=broot, tile=T(wall_mat), bevel=0.025 if lib.LOD == "hero" else 0.0)
    if storeys == 2:
        lib.box(name + "_Band", (width + 0.10, depth + 0.10, 0.22), (0, yc, ground_h + 0.02), material=band_mat,
                coll_name=coll_name, parent=broot, tile=T(band_mat))
    if windows:
        if storeys == 2:
            nwin = 2 if width < 10 else 3
            for k in range(nwin):
                wx = -width * 0.28 + width * 0.56 * (k + 0.5) / nwin
                lib.plane(f"{name}_Win{k}", 0.72, 0.92, (wx, -0.025, ground_h + upper_h * 0.58 + 0.1),
                          material="window_glow" if rng.random() < 0.55 else "window_dim",
                          coll_name=coll_name, parent=broot)
                lib.box(f"{name}_WinFrame{k}", (0.88, 0.07, 0.11), (wx, -0.03, ground_h + upper_h * 0.58 + 0.62),
                        material="wood_weathered", coll_name=coll_name, parent=broot, tile=0.8)
                lib.box(f"{name}_WinFrameL{k}", (0.09, 0.07, 1.05), (wx - 0.39, -0.03, ground_h + upper_h * 0.58 + 0.1),
                        material="wood_weathered", coll_name=coll_name, parent=broot, tile=0.8)
                lib.box(f"{name}_WinFrameR{k}", (0.09, 0.07, 1.05), (wx + 0.39, -0.03, ground_h + upper_h * 0.58 + 0.1),
                        material="wood_weathered", coll_name=coll_name, parent=broot, tile=0.8)
        # ground-floor shop glow
        lib.plane(name + "_ShopGlow", width * 0.50, ground_h - 1.3, (0, -0.02, 0.9 + (ground_h - 1.3) / 2),
                  material="window_dim", coll_name=coll_name, parent=broot)
        for k, px in enumerate((-width * 0.27, 0.0, width * 0.27)):
            lib.box(f"{name}_ShopPost{k}", (0.17, 0.20, ground_h - 0.5), (px, -0.11, 0.72 + (ground_h - 0.5) / 2),
                    material="wood_red", coll_name=coll_name, parent=broot, tile=T("wood_red"))
        lib.box(name + "_ShopLintel", (width * 0.62, 0.22, 0.22), (0, -0.11, ground_h - 0.12), material="wood_red",
                coll_name=coll_name, parent=broot, tile=T("wood_red"))
    arch_lib.make_gable_roof(name + "_Roof", width + 1.35, depth + 1.65, roof_rise, loc=(0, yc, wall_h),
                             parent=broot, coll_name=coll_name, quality=quality, eave_upturn=0.45,
                             ridge_upturn=0.86, rafters=False, ornament=True)
    for sgn in (-1, 1):
        gable_infill(f"{name}_Gable{sgn}", sgn * width / 2, yc, depth / 2, wall_h, roof_rise, 0.11, band_mat,
                     broot, coll_name=coll_name)
    if lantern:
        for k, sgn in enumerate((-1, 1)):
            pf.make_lantern(f"{name}_Lantern{k}", (sgn * width * 0.31, -0.65, wall_h - 0.03), scale=0.62,
                            color="lantern_red", parent=broot, coll_name="PROPS_Lanterns", hang=0.28, tassel=True)
    if reserve_:
        reserve(xc - width / 2 - 0.35, xc + width / 2 + 0.35, y_front - 0.5, y_front + depth + 0.7, name)
    return broot


# ---------------------------------------------------------------------------
# 泉州市舶司 — the maritime trade superintendency hall
# ---------------------------------------------------------------------------
def build_shibosi(xc=-38.2, y_front=12.2, base_z=2.6):
    name = "Shibosi"
    root = lib.empty(name + "_ROOT", (xc, y_front, base_z), coll_name="ARCH_Buildings")
    main_w, main_d = 15.0, 12.2
    terrace_h = 0.95
    # stone terrace
    lib.box(name + "_Terrace", (17.2, 14.4, terrace_h), (0, main_d / 2 - 0.2, terrace_h / 2), material="stone_blocks",
            coll_name="ARCH_Buildings", parent=root, tile=2.2, bevel=0.08 if lib.LOD == "hero" else 0.0)
    lib.box(name + "_TerraceTop", (16.9, 14.1, 0.10), (0, main_d / 2 - 0.2, terrace_h + 0.05), material="stone_flag",
            coll_name="ARCH_Buildings", parent=root, tile=2.2)
    # stairs down to the street
    for i in range(4):
        lib.box(f"{name}_Step{i}", (5.4 - i * 0.15, 0.55, 0.24), (0, -1.15 - i * 0.50, terrace_h - 0.12 - i * 0.24),
                material="stone_flag", coll_name="ARCH_Buildings", parent=root, tile=1.8,
                bevel=0.03 if lib.LOD == "hero" else 0.0)
    for sgn in (-1, 1):
        lib.box(f"{name}_StepCheek{sgn}", (0.42, 2.5, 0.7), (sgn * 2.9, -2.0, 0.35), material="stone_blocks",
                coll_name="ARCH_Buildings", parent=root, tile=1.6, bevel=0.05 if lib.LOD == "hero" else 0.0)
        # terrace balustrade posts
        for k in range(5):
            yy = -0.9 + k * 3.3
            lib.box(f"{name}_TerrPost_{sgn}_{k}", (0.18, 0.18, 0.72), (sgn * 8.35, yy + 1.9, terrace_h + 0.4),
                    material="stone_flag", coll_name="ARCH_Buildings", parent=root, tile=1.0)
        lib.box(f"{name}_TerrRail_{sgn}", (0.15, 13.4, 0.16), (sgn * 8.35, 6.8, terrace_h + 0.78), material="stone_flag",
                coll_name="ARCH_Buildings", parent=root, tile=2.0)

    # lower storey
    lz0 = terrace_h + 0.08
    lower_h = 4.05
    lib.box(name + "_LowerBody", (main_w, main_d, lower_h), (0, main_d / 2, lz0 + lower_h / 2), material="lime_plaster",
            coll_name="ARCH_Buildings", parent=root, tile=T("lime_plaster"), bevel=0.04 if lib.LOD == "hero" else 0.0)
    lib.box(name + "_LowerDado", (main_w + 0.12, main_d + 0.12, 0.86), (0, main_d / 2, lz0 + 0.43), material="stone_blocks",
            coll_name="ARCH_Buildings", parent=root, tile=T("stone_blocks"))
    # red timber colonnade on the front
    for k, px in enumerate((-6.9, -3.9, -1.95, 1.95, 3.9, 6.9)):
        lib.cylinder(f"{name}_ColLower{k}", 0.22, lower_h, (px, -0.26, lz0 + lower_h / 2), material="wood_red",
                     coll_name="ARCH_Buildings", parent=root, segments=14, tile=T("wood_red"))
        lib.cylinder(f"{name}_ColBase{k}", 0.33, 0.28, (px, -0.26, lz0 + 0.14), material="stone_flag",
                     coll_name="ARCH_Buildings", parent=root, segments=14, tile=0.8)
    lib.box(name + "_LowerLintel", (main_w + 0.4, 0.45, 0.34), (0, -0.28, lz0 + lower_h - 0.18), material="wood_red",
            coll_name="ARCH_Buildings", parent=root, tile=T("wood_red"), bevel=0.04 if lib.LOD == "hero" else 0.0)
    # main doors
    arch_lib.door_figure(name + "_Door", (0, -0.05, lz0 + 3.30), width=3.15, height=3.30, parent=root,
                         coll_name="ARCH_Buildings", material="wood_red", has_step=True,
                         glowing_inside=True)
    # flanking lattice windows
    for k, wx in enumerate((-5.35, 5.35)):
        lib.box(f"{name}_LowerWinSurround{k}", (1.55, 0.07, 1.78), (wx, -0.02, lz0 + 2.15), material="red_brick",
                coll_name="ARCH_Buildings", parent=root, tile=T("red_brick"))
        arch_lib.window_figure(f"{name}_LowerWin{k}", (wx, -0.065, lz0 + 2.15), width=1.25, height=1.45,
                               parent=root, coll_name="ARCH_Buildings", glowing=True)
    # small plaque over the door
    arch_lib.sign_board(name + "_DoorPlaque", "plaque_shibosi", width=4.0, height=1.08,
                        loc=(0, -0.44, lz0 + 3.62), parent=root, coll_name="ARCH_Buildings")

    # upper storey
    uz0 = lz0 + lower_h + 0.05
    upper_h = 3.10
    lib.box(name + "_UpperBody", (main_w - 0.4, main_d - 0.4, upper_h), (0, main_d / 2 + 0.15, uz0 + upper_h / 2),
            material="lime_plaster", coll_name="ARCH_Buildings", parent=root, tile=T("lime_plaster"))
    lib.box(name + "_UpperBeam", (main_w + 0.25, 0.5, 0.34), (0, main_d / 2 - main_d / 2 + 0.15, uz0 - 0.03), material="wood_red",
            coll_name="ARCH_Buildings", parent=root, tile=T("wood_red"))
    # balcony
    lib.box(name + "_BalconySlab", (main_w + 0.6, 1.75, 0.16), (0, -0.72, uz0 + 0.05), material="wood_teak",
            coll_name="ARCH_Buildings", parent=root, tile=T("wood_teak"), bevel=0.04 if lib.LOD == "hero" else 0.0)
    # bracket beams under balcony
    for k in range(9):
        x = -main_w / 2 + 0.4 + (main_w - 0.8) * k / 8
        lib.box(f"{name}_BalcBeam{k}", (0.17, 1.8, 0.20), (x, -0.68, uz0 - 0.16), material="wood_red",
                coll_name="ARCH_Buildings", parent=root, tile=T("wood_red"))
    # balustrade
    nb = 34
    for k in range(nb + 1):
        x = -main_w * 0.48 + main_w * 0.96 * k / nb
        lib.box(f"{name}_Baluster{k}", (0.07, 0.07, 0.92), (x, -1.55, uz0 + 0.59), material="wood_red",
                coll_name="ARCH_Buildings", parent=root, tile=0.6)
    lib.box(name + "_BalconyRail", (main_w + 0.6, 0.14, 0.14), (0, -1.55, uz0 + 1.09), material="wood_red",
            coll_name="ARCH_Buildings", parent=root, tile=T("wood_red"), bevel=0.03 if lib.LOD == "hero" else 0.0)
    lib.box(name + "_BalconyRailLow", (main_w + 0.55, 0.08, 0.08), (0, -1.55, uz0 + 0.25), material="wood_red",
            coll_name="ARCH_Buildings", parent=root, tile=0.8)
    for k, px in enumerate((-7.1, -3.9, 3.9, 7.1)):
        lib.cylinder(f"{name}_BalconyPost{k}", 0.16, upper_h + 0.1, (px, -1.45, uz0 + 0.12 + (upper_h + 0.1) / 2),
                     material="wood_red", coll_name="ARCH_Buildings", parent=root, segments=12, tile=T("wood_red"))
    # windows of upper hall (sides of the plaque)
    for k, wx in enumerate((-5.2, -3.5, 3.5, 5.2)):
        arch_lib.window_figure(f"{name}_UpperWin{k}", (wx, 0.315, uz0 + upper_h * 0.57), width=1.02, height=1.38,
                               parent=root, coll_name="ARCH_Buildings", glowing=(k % 2 == 0))
    # grand plaque on the balustrade
    arch_lib.sign_board(name + "_MainPlaque", "plaque_shibosi", width=7.2, height=2.02,
                        loc=(0, -1.68, uz0 + 0.88), parent=root, coll_name="ARCH_Buildings")
    # banners
    for sgn, mat_b in ((-1, "banner_citong"), (1, "banner_shunfeng")):
        lib.cloth_panel(f"{name}_Banner{sgn}", 0.86, 3.15, (sgn * 6.05, -1.64, uz0 + 0.95),
                        material=mat_b, coll_name="ARCH_Buildings", parent=root, nx=5, ny=10, amp=0.09,
                        freq=1.7, phase=0.4 + 0.6 * sgn, anchor="top")
    # roof
    roof_w = main_w + 3.2
    roof_d = main_d + 2.8
    arch_lib.make_gable_roof(name + "_Roof", roof_w, roof_d, 2.75, loc=(0, main_d / 2 - 0.1, uz0 + upper_h + 0.02),
                             parent=root, coll_name="ARCH_Buildings", quality=1.0, eave_upturn=0.72,
                             ridge_upturn=1.15, rafters=True, ornament=True)
    for sgn in (-1, 1):
        gable_infill(f"{name}_Gable{sgn}", sgn * main_w / 2, main_d / 2 - 0.1, (main_d + 0.05) / 2,
                     uz0 + upper_h - 0.02, 2.75, 0.16, "lime_plaster", root, coll_name="ARCH_Buildings")
    # ridge jewel
    lib.sphere(name + "_RidgeJewel", 0.26, (0, main_d / 2 - 0.1, uz0 + upper_h + 2.75 + 0.38), material="gold",
               coll_name="ARCH_Buildings", parent=root, segments=12, rings=8)

    # side wings
    for sgn in (-1, 1):
        wx = sgn * 10.15
        lib.box(f"{name}_WingPlinth{sgn}", (5.0, 11.3, 0.75), (wx, 6.0, 0.375), material="stone_blocks",
                coll_name="ARCH_Buildings", parent=root, tile=2.0, bevel=0.05 if lib.LOD == "hero" else 0.0)
        lib.box(f"{name}_WingBody{sgn}", (4.8, 11.0, 3.9), (wx, 6.0, 0.65 + 1.95), material="red_brick",
                coll_name="ARCH_Buildings", parent=root, tile=T("red_brick"), bevel=0.03 if lib.LOD == "hero" else 0.0)
        lib.box(f"{name}_WingBand{sgn}", (4.9, 11.1, 0.22), (wx, 6.0, 3.45), material="lime_plaster",
                coll_name="ARCH_Buildings", parent=root, tile=T("lime_plaster"))
        arch_lib.make_gable_roof(f"{name}_WingRoof{sgn}", 6.1, 12.5, 1.62, loc=(wx, 6.0, 4.58), parent=root,
                                 coll_name="ARCH_Buildings", quality=0.9, eave_upturn=0.45, ridge_upturn=0.82,
                                 rafters=True, ornament=True)
        for sx in (-1, 1):
            gable_infill(f"{name}_WingGable{sgn}_{sx}", wx + sx * 2.4, 6.0, 5.5, 4.58, 1.62, 0.12, "lime_plaster",
                         root, coll_name="ARCH_Buildings")
        for k, wxx in enumerate((-1.1, 1.1)):
            arch_lib.window_figure(f"{name}_WingWin{sgn}_{k}", (wx + wxx, 0.46, 3.45), width=0.85, height=1.05,
                                   parent=root, coll_name="ARCH_Buildings", glowing=(k == 0))
        # door on each wing
        lib.plane(f"{name}_WingDoor{sgn}", 1.35, 2.25, (wx, 0.43, 1.85), material="window_dim",
                  coll_name="ARCH_Buildings", parent=root)
    # four big lanterns across the facade
    for k, (lx, lz) in enumerate([(-6.8, uz0 - 0.35), (-2.6, uz0 - 0.35), (2.6, uz0 - 0.35), (6.8, uz0 - 0.35)]):
        pf.make_lantern(f"{name}_Lantern{k}", (lx, -1.55, lz), scale=1.0, color="lantern_red", parent=root,
                        coll_name="PROPS_Lanterns", hang=0.45, tassel=True)
    # reserve: main building, terrace, wings
    reserve(xc - 12.9, xc + 12.9, y_front - 2.6, y_front + 14.3, "shibosi")
    return root


# ---------------------------------------------------------------------------
# City wall
# ---------------------------------------------------------------------------
def build_city_wall(base_z=2.6, y_center=92.0, thickness=4.2, height=7.2, gate_x0=2.2, gate_x1=21.8):
    coll = "ARCH_City"
    top_z = base_z + height
    ring_z = top_z + 0.45
    for seg, xa, xb in (("W", -118.0, gate_x0), ("E", gate_x1, 120.0)):
        length = xb - xa
        xc = (xa + xb) / 2
        lib.box(f"CityWall_{seg}", (length, thickness, height), (xc, y_center, base_z + height / 2), material="stone_blocks",
                coll_name=coll, tile=2.6)
        lib.box(f"CityWall_{seg}_Top", (length + 0.3, thickness + 0.35, 0.28), (xc, y_center, top_z + 0.14), material="stone_flag",
                coll_name=coll, tile=2.4)
        # merlons along outer (south) and inner edges
        n = int(length / 2.1)
        for k in range(n + 1):
            if (k % 2) == 0:
                x = xa + 0.9 + k * 2.1
                if x > xb - 0.4:
                    continue
                # south-side merlon
                lib.box(f"Merlon_{seg}_S{k}", (1.25, 0.55, 0.95), (x, y_center - thickness / 2 + 0.25, top_z + 0.28 + 0.475),
                        material="stone_blocks", coll_name=coll, tile=1.8, bevel=0.04 if lib.LOD == "hero" else 0.0)
                lib.box(f"Merlon_{seg}_N{k}", (1.25, 0.55, 0.95), (x, y_center + thickness / 2 - 0.25, top_z + 0.28 + 0.475),
                        material="stone_blocks", coll_name=coll, tile=1.8)
        # buttresses & arrow slits on the south face
        nb = int(length / 13.0)
        for k in range(nb + 1):
            x = xa + 3.0 + k * 13.0
            if x > xb - 1.5:
                continue
            lib.box(f"Buttress_{seg}_{k}", (1.4, 1.2, height * 0.85), (x, y_center - thickness / 2 - 0.3, base_z + height * 0.425),
                    material="stone_blocks", coll_name=coll, tile=2.0, bevel=0.07 if lib.LOD == "hero" else 0.0)
            for j in range(2):
                xx = x + 4.5 + j * 3.8
                if xx < xb - 1.0:
                    lib.plane(f"ArrowSlit_{seg}_{k}_{j}", 0.22, 1.15, (xx, y_center - thickness / 2 - 0.015, base_z + height * 0.62),
                              material="ink", coll_name=coll)
        # horizontal string course
        lib.box(f"CityWall_{seg}_String", (length + 0.1, 0.20, 0.24), (xc, y_center - thickness / 2 - 0.05, top_z - 0.65),
                material="stone_flag", coll_name=coll, tile=2.0)
    reserve(-120, 122, y_center - thickness / 2 - 0.9, y_center + thickness / 2 + 0.9, "citywall")


# ---------------------------------------------------------------------------
# Gate tower
# ---------------------------------------------------------------------------
def build_gate_tower(xc=12.0, y_root=91.0, base_z=2.6):
    name = "GateTower"
    root = lib.empty(name + "_ROOT", (xc, y_root, base_z), coll_name="ARCH_Gates")
    coll = "ARCH_Gates"
    bw, bd = 17.6, 11.0
    bh = 9.6
    lib.box(name + "_Base", (bw, bd, bh), (0, 0, bh / 2), material="stone_blocks", coll_name=coll, parent=root,
            tile=2.8, bevel=0.10 if lib.LOD == "hero" else 0.0)
    lib.box(name + "_BaseTop", (bw + 0.4, bd + 0.4, 0.30), (0, 0, bh + 0.15), material="stone_flag", coll_name=coll,
            parent=root, tile=2.4)
    # masonry bands
    for k, (zz, hh) in enumerate(((4.4, 0.26), (7.9, 0.24))):
        lib.box(f"{name}_BaseBand{k}", (bw + 0.14, bd + 0.14, hh), (0, 0, zz), material="lime_plaster", coll_name=coll,
                parent=root, tile=2.0)
    # crenellations round the top of the base
    top_cl = bh + 0.30
    for k in range(13):
        x = -bw / 2 + 0.9 + k * (bw - 1.8) / 12
        if abs(x) < 3.4:
            continue
        lib.box(f"{name}_BaseMerlonF{k}", (1.15, 0.6, 0.95), (x, -bd / 2 + 0.25, top_cl + 0.475), material="stone_blocks",
                coll_name=coll, parent=root, tile=1.8, bevel=0.04 if lib.LOD == "hero" else 0.0)
        lib.box(f"{name}_BaseMerlonB{k}", (1.15, 0.6, 0.95), (x, bd / 2 - 0.25, top_cl + 0.475), material="stone_blocks",
                coll_name=coll, parent=root, tile=1.8)
    for sgn in (-1, 1):
        for k in range(7):
            y = -bd / 2 + 1.1 + k * (bd - 2.2) / 6
            lib.box(f"{name}_BaseSideMerlon{sgn}_{k}", (0.6, 1.15, 0.95), (sgn * (bw / 2 - 0.25), y, top_cl + 0.475),
                    material="stone_blocks", coll_name=coll, parent=root, tile=1.8)

    # grand arched gateway (dark recess, stone voussoirs, open doors)
    aw = 4.8
    spring_z = 4.15
    yfront = -bd / 2 - 0.01
    n_arc = 18
    poly_xz = [(-aw / 2, 0.05), (aw / 2, 0.05), (aw / 2, spring_z)]
    for i in range(1, n_arc):
        a = math.pi * i / n_arc
        poly_xz.append((aw / 2 * math.cos(a), spring_z + aw / 2 * math.sin(a)))
    poly_xz.append((-aw / 2, spring_z))
    verts = [(x, yfront, z) for x, z in poly_xz]
    lib.mesh_obj(name + "_ArchDark", verts, [tuple(range(len(verts)))], "ink", coll, parent=root, smooth=False,
                 recalc=False, tile=1.0)
    # warm inner light panel further inside the tunnel
    lib.plane(name + "_ArchWarm", 2.4, 2.8, (0, yfront + 0.8, 2.2), material="window_dim", coll_name=coll, parent=root)
    # stone jambs
    for sgn in (-1, 1):
        lib.box(f"{name}_Jamb{sgn}", (0.42, 0.30, spring_z + 0.1), (sgn * (aw / 2 + 0.12), yfront - 0.06, spring_z / 2),
                material="stone_flag", coll_name=coll, parent=root, tile=1.8, bevel=0.04 if lib.LOD == "hero" else 0.0)
    # arch ring
    pts = []
    for i in range(17):
        a = math.pi * i / 16
        pts.append((math.cos(a) * (aw / 2 + 0.26), yfront - 0.12, spring_z + math.sin(a) * (aw / 2 + 0.26)))
    lib.curve_tube(name + "_ArchRing", pts, 0.20, "stone_flag", coll, parent=root, bevel_res=2)
    # decorative keystone
    lib.box(name + "_Keystone", (0.55, 0.36, 0.7), (0, yfront - 0.18, spring_z + aw / 2 + 0.3), material="stone_flag",
            coll_name=coll, parent=root, tile=1.0)
    # door leaves folded open into the tunnel
    for sgn in (-1, 1):
        lib.box(f"{name}_DoorLeaf{sgn}", (2.2, 0.14, 4.2), (sgn * 2.35, yfront + 0.75, 2.16), rot=(0, 0, sgn * 1.05),
                material="wood_red", coll_name=coll, parent=root, tile=1.3, bevel=0.03 if lib.LOD == "hero" else 0.0)
        for k in range(3):
            lib.sphere(f"{name}_DoorStud{sgn}_{k}", 0.075, (sgn * (1.9 + 0.22 * k), yfront + 0.42, 2.6 + k * 0.45),
                       material="brass", coll_name=coll, parent=root, segments=8, rings=6)

    # name plaques
    arch_lib.sign_board(name + "_Plaque", "plaque_citong_city", width=5.4, height=1.42, loc=(0, yfront - 0.24, 8.15),
                        parent=root, coll_name=coll)
    # long banners flanking the gate
    for sgn, mat_b in ((-1, "banner_citong"), (1, "banner_shunfeng")):
        lib.cloth_panel(f"{name}_GateBanner{sgn}", 0.96, 4.35, (sgn * 6.55, yfront - 0.18, 8.55), material=mat_b,
                        coll_name=coll, parent=root, nx=5, ny=12, amp=0.12, freq=1.8,
                        phase=0.5 + sgn * 0.7, anchor="top")
        lib.box(f"{name}_BannerRod{sgn}", (1.25, 0.10, 0.10), (sgn * 6.55, yfront - 0.18, 8.58), material="wood_red",
                coll_name=coll, parent=root, tile=0.8)
        # brackets holding the rods
        lib.box(f"{name}_BannerBracket{sgn}", (0.09, 0.55, 0.09), (sgn * 6.55, yfront - 0.42, 8.62), material="wood_red",
                coll_name=coll, parent=root, tile=0.6)

    # ---- lower pavilion on the gate base -----------------------------------
    top = bh + 0.32
    p1w, p1d, p1h = 12.8, 6.2, 3.85
    lib.box(name + "_Hall1", (p1w, p1d, p1h), (0, 0.0, top + p1h / 2), material="wood_red", coll_name=coll, parent=root,
            tile=T("wood_red"), bevel=0.04 if lib.LOD == "hero" else 0.0)
    lib.box(name + "_Hall1Dado", (p1w + 0.15, p1d + 0.15, 0.95), (0, 0, top + 0.48), material="lime_plaster", coll_name=coll,
            parent=root, tile=2.2)
    # red columns
    for k, px in enumerate((-5.8, -3.9, -2.0, 0.0, 2.0, 3.9, 5.8)):
        lib.cylinder(f"{name}_Hall1Col{k}", 0.19, p1h + 0.1, (px, -p1d / 2 - 0.16, top + p1h / 2 + 0.05), material="wood_red",
                     coll_name=coll, parent=root, segments=12, tile=T("wood_red"))
        lib.cylinder(f"{name}_Hall1ColBase{k}", 0.28, 0.28, (px, -p1d / 2 - 0.16, top + 0.14), material="stone_flag",
                     coll_name=coll, parent=root, segments=12, tile=0.8)
    # doors & windows
    lib.plane(name + "_Hall1Door", 1.65, 2.35, (0, -p1d / 2 - 0.025, top + 1.28), material="window_dim", coll_name=coll,
              parent=root)
    lib.box(name + "_Hall1DoorFrameH", (2.0, 0.16, 0.16), (0, -p1d / 2 - 0.07, top + 2.48), material="wood_teak",
            coll_name=coll, parent=root, tile=0.8)
    for sgn in (-1, 1):
        lib.box(f"{name}_Hall1DoorFrame{sgn}", (0.16, 0.16, 2.5), (sgn * 0.93, -p1d / 2 - 0.07, top + 1.3), material="wood_teak",
                coll_name=coll, parent=root, tile=0.8)
    for k, wx in enumerate((-4.85, -3.0, 3.0, 4.85)):
        arch_lib.window_figure(f"{name}_Hall1Win{k}", (wx, -p1d / 2 - 0.035, top + p1h * 0.60), width=0.95, height=1.22,
                               parent=root, coll_name=coll, glowing=(k % 2 == 0))
    # lower roof
    r1z = top + p1h
    arch_lib.make_gable_roof(name + "_Roof1", 16.6, 9.2, 2.0, loc=(0, 0, r1z + 0.03), parent=root, coll_name=coll,
                             quality=1.0, eave_upturn=0.82, ridge_upturn=1.25, rafters=True, ornament=True)
    for sgn in (-1, 1):
        gable_infill(f"{name}_Gable1_{sgn}", sgn * p1w / 2, 0.0, p1d / 2 + 0.25, r1z + 0.03, 2.0, 0.16,
                     "lime_plaster", root, coll_name=coll)
    # eave brackets
    for k in range(11):
        x = -6.4 + 12.8 * k / 10
        lib.box(f"{name}_Bracket1{k}", (0.18, 0.65, 0.24), (x, -p1d / 2 - 0.56, r1z - 0.20), material="wood_teal" if False else "wood_teak",
                coll_name=coll, parent=root, tile=0.8)

    # ---- upper pavilion ----------------------------------------------------
    top2 = r1z + 1.30
    p2w, p2d, p2h = 8.4, 4.6, 2.55
    lib.box(name + "_Hall2", (p2w, p2d, p2h), (0, 0, top2 + p2h / 2), material="wood_red", coll_name=coll, parent=root,
            tile=T("wood_red"), bevel=0.035 if lib.LOD == "hero" else 0.0)
    lib.box(name + "_Hall2Dado", (p2w + 0.12, p2d + 0.12, 0.72), (0, 0, top2 + 0.36), material="lime_plaster", coll_name=coll,
            parent=root, tile=2.0)
    for k, px in enumerate((-3.8, -2.0, 0.0, 2.0, 3.8)):
        lib.cylinder(f"{name}_Hall2Col{k}", 0.15, p2h + 0.08, (px, -p2d / 2 - 0.12, top2 + p2h / 2 + 0.03), material="wood_red",
                     coll_name=coll, parent=root, segments=10, tile=0.9)
    lib.plane(name + "_Hall2Door", 1.1, 1.65, (0, -p2d / 2 - 0.025, top2 + 1.05), material="window_dim", coll_name=coll,
              parent=root)
    for k, wx in enumerate((-2.85, 2.85)):
        arch_lib.window_figure(f"{name}_Hall2Win{k}", (wx, -p2d / 2 - 0.03, top2 + p2h * 0.58), width=0.8, height=1.0,
                               parent=root, coll_name=coll, glowing=True)
    r2z = top2 + p2h
    arch_lib.make_gable_roof(name + "_Roof2", 12.2, 7.2, 1.82, loc=(0, 0, r2z + 0.03), parent=root, coll_name=coll,
                             quality=1.0, eave_upturn=0.82, ridge_upturn=1.15, rafters=True, ornament=True)
    for sgn in (-1, 1):
        gable_infill(f"{name}_Gable2_{sgn}", sgn * p2w / 2, 0.0, p2d / 2 + 0.25, r2z + 0.03, 1.82, 0.14,
                     "lime_plaster", root, coll_name=coll)
    # roof ridge jewels
    for zz in (r2z + 1.82 + 0.55,):
        for k, xx in enumerate((-2.8, 0.0, 2.8)):
            lib.sphere(f"{name}_RoofJewel{k}", 0.22 if k == 1 else 0.16, (xx, 0, zz + (0.15 if k == 1 else 0.0)),
                       material="gold", coll_name=coll, parent=root, segments=10, rings=7)
    # corner wind bells / horns on the upper roof
    for sx in (-1, 1):
        for sy in (-1, 1):
            xe = sx * (12.2 / 2 + 0.55)
            ze = r2z + 0.03 + 0.82
            lib.curve_tube(f"{name}_RidgeHorn{sx}_{sy}", [(sx * 5.7, sy * 3.3, r2z + 1.80), (sx * 6.35, sy * 3.5, r2z + 2.25),
                                                           (sx * 6.75, sy * 3.55, r2z + 2.65)], 0.10, "roof_tile", coll,
                           parent=root, bevel_res=1)
    # lanterns and flags
    for k, (lx, ly, lz, sc) in enumerate([
        (-6.9, -4.05, r1z - 0.12, 1.05), (-3.0, -4.05, r1z - 0.12, 1.05),
        (3.0, -4.05, r1z - 0.12, 1.05), (6.9, -4.05, r1z - 0.12, 1.05),
        (-4.8, -3.15, r2z - 0.10, 0.92), (4.8, -3.15, r2z - 0.10, 0.92),
    ]):
        pf.make_lantern(f"{name}_Lantern{k}", (lx, ly, lz), scale=sc, color="lantern_red" if k % 2 == 0 else "lantern_gold",
                        parent=root, coll_name="PROPS_Lanterns", hang=0.42, tassel=True)
    reserve(xc - bw / 2 - 0.8, xc + bw / 2 + 0.8, y_root - bd / 2 - 1.0, y_root + bd / 2 + 1.0, "gate")
    return root


# ---------------------------------------------------------------------------
# Pagodas
# ---------------------------------------------------------------------------
def build_pagodas(base_z=2.6):
    specs = [("Pagoda_East", -55.0, 132.0, 46.5, 3.4), ("Pagoda_West", -35.0, 132.0, 44.5, 3.25)]
    for name, x, y, h, br in specs:
        # terraced courtyard platform
        lib.box(f"{name}_Terrace", (17.0, 17.0, 0.75), (x, y, base_z + 0.375), material="stone_blocks",
                coll_name="ARCH_Pagodas", tile=2.6, bevel=0.08 if lib.LOD == "hero" else 0.0)
        lib.box(f"{name}_TerraceTop", (16.6, 16.6, 0.10), (x, y, base_z + 0.80), material="stone_flag",
                coll_name="ARCH_Pagodas", tile=2.2)
        arch_lib.pagoda(name, (x, y, base_z + 0.85), height=h, levels=5, base_r=br, coll_name="ARCH_Pagodas")
        # corner stone lanterns / posts around the terrace
        for sx in (-1, 1):
            for sy in (-1, 1):
                lib.box(f"{name}_CourtPost_{sx}_{sy}", (0.35, 0.35, 1.25), (x + sx * 7.6, y + sy * 7.6, base_z + 0.6),
                        material="stone_flag", coll_name="ARCH_Pagodas", tile=1.2)
                lib.sphere(f"{name}_CourtFinial_{sx}_{sy}", 0.28, (x + sx * 7.6, y + sy * 7.6, base_z + 1.38),
                           material="stone_flag", coll_name="ARCH_Pagodas", segments=10, rings=6)
        reserve(x - 9.2, x + 9.2, y - 9.2, y + 9.2, name)
    # a low wall linking the temple courtyard
    lib.box("Pagoda_CourtWall_S", (34.0, 0.45, 2.1), (-45.0, 121.4, base_z + 1.05), material="red_brick",
            coll_name="ARCH_Pagodas", tile=1.2)
    lib.box("Pagoda_CourtWall_Coping", (34.3, 0.72, 0.22), (-45.0, 121.4, base_z + 2.16), material="roof_tile",
            coll_name="ARCH_Pagodas", tile=0.9)
    # gate in the low wall
    lib.box("Pagoda_CourtGate", (4.2, 0.9, 3.3), (-45.0, 121.3, base_z + 1.65), material="stone_blocks",
            coll_name="ARCH_Pagodas", tile=1.8, bevel=0.06 if lib.LOD == "hero" else 0.0)
    arch_lib.make_gable_roof("Pagoda_CourtGateRoof", 5.6, 2.3, 0.82, loc=(-45.0, 121.3, base_z + 3.3),
                             coll_name="ARCH_Pagodas", quality=0.8, eave_upturn=0.3, ridge_upturn=0.4, rafters=False)
    lib.plane("Pagoda_CourtGateDoor", 2.2, 2.3, (-45.0, 120.82, base_z + 1.25), material="window_dim",
              coll_name="ARCH_Pagodas")
    reserve(-63.0, -27.0, 120.6, 141.5, "pagoda_court")
    # ------------------------------------------------------------------ coastal beacon pagodas
    # Wanshou / Gusa Pagoda on the western headland and Liusheng Pagoda on the east.
    # Their real sites are further from Houzhu; here they are compressed toward the
    # harbour as silhouettes that give the bay its recognisable gateway.
    arch_lib.pagoda("Pagoda_Wanshou_Headland", (-166.0, 4.0, 33.85), height=19.5, levels=5, base_r=2.25,
                    coll_name="ARCH_Pagodas")
    arch_lib.pagoda("Pagoda_Liusheng_Headland", (196.0, 4.0, 19.75), height=20.5, levels=5, base_r=2.35,
                    coll_name="ARCH_Pagodas")
    # a bronze beacon brazier beside the western pagoda
    lib.cylinder("Headland_BeaconStand", 0.35, 1.0, (-160.8, 7.2, 34.2), material="stone_flag",
                 coll_name="ARCH_Pagodas", segments=12, tile=0.8)
    lib.sphere("Headland_BeaconFire", 0.55, (-160.8, 7.2, 34.95), scale=(1.0, 1.0, 0.7), material="lantern_core",
               coll_name="ARCH_Pagodas", segments=12, rings=8)


# ---------------------------------------------------------------------------
# Paifang (memorial archway) across the market street
# ---------------------------------------------------------------------------
def build_paifang(xc=11.2, y=46.0, base_z=2.6, span=16.5):
    name = "Paifang"
    root = lib.empty(name + "_ROOT", (xc, y, base_z), coll_name="ARCH_Buildings")
    coll = "ARCH_Buildings"
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx * span / 2, sy * 0.72
            lib.box(f"{name}_Foot_{sx}_{sy}", (1.15, 1.15, 0.85), (px, py, 0.425), material="stone_blocks",
                    coll_name=coll, parent=root, tile=1.6, bevel=0.05 if lib.LOD == "hero" else 0.0)
            lib.cylinder(f"{name}_Post_{sx}_{sy}", 0.32, 7.15, (px, py, 0.85 + 3.575), material="wood_red",
                         coll_name=coll, parent=root, segments=14, tile=1.2)
            lib.cylinder(f"{name}_PostBase_{sx}_{sy}", 0.44, 0.35, (px, py, 1.0), material="stone_flag",
                         coll_name=coll, parent=root, segments=14, tile=0.9)
    # cross beams
    for k, (zz, hh, ww) in enumerate(((6.25, 0.55, 0.38), (7.25, 0.42, 0.32), (8.05, 0.36, 0.32))):
        lib.box(f"{name}_Beam{k}", (span + 1.7, 0.50, hh), (0, 0, zz), material="wood_red", coll_name=coll, parent=root,
                tile=1.4, bevel=0.04 if lib.LOD == "hero" else 0.0)
    # decorative brackets / little blocks between beams
    for k in range(13):
        x = -span / 2 + 0.7 + (span - 1.4) * k / 12
        lib.box(f"{name}_Bracket{k}", (0.24, 0.62, 0.26), (x, 0, 6.82), material="wood_teak", coll_name=coll,
                parent=root, tile=0.8)
        lib.box(f"{name}_BracketTop{k}", (0.24, 0.82, 0.25), (x, 0, 7.62), material="wood_teak", coll_name=coll,
                parent=root, tile=0.8)
    # roof
    arch_lib.make_gable_roof(name + "_Roof", span + 3.2, 2.75, 0.86, loc=(0, 0, 8.20), parent=root, coll_name=coll,
                             quality=0.92, eave_upturn=0.48, ridge_upturn=0.62, rafters=True, ornament=True)
    for sgn in (-1, 1):
        gable_infill(f"{name}_Gable{sgn}", sgn * (span / 2 - 0.35), 0, 1.1, 8.20, 0.86, 0.12, "lime_plaster", root,
                     coll_name=coll)
    # plaque and lanterns
    arch_lib.sign_board(name + "_Plaque", "plaque_citong_city", width=3.5, height=0.95, loc=(0, -0.30, 6.82),
                        parent=root, coll_name=coll)
    for k, lx in enumerate((-5.0, -2.6, 2.6, 5.0)):
        pf.make_lantern(f"{name}_Lantern{k}", (lx, -0.30, 6.0), scale=0.82, color="lantern_red", parent=root,
                        coll_name="PROPS_Lanterns", hang=0.35, tassel=True)
    for sgn, matb in ((-1, "banner_citong"), (1, "banner_shunfeng")):
        lib.cloth_panel(f"{name}_Banner{sgn}", 0.72, 2.6, (sgn * 2.6, 0.5, 5.95), material=matb, coll_name=coll,
                        parent=root, nx=4, ny=10, amp=0.08, freq=1.6, phase=0.4 + sgn, anchor="top")
    reserve(xc - span / 2 - 1.0, xc + span / 2 + 1.0, y - 1.2, y + 1.2, name)
    return root


# ---------------------------------------------------------------------------
# Background rows
# ---------------------------------------------------------------------------
def fill_row(tag, y_front, x_start, x_end, depth_min, depth_max, storeys_choices, quality, seed,
             wall_mats=("red_brick", "red_brick", "lime_plaster"), coll_name="ARCH_City",
             width_min=7.8, width_max=11.8, lanterns=False, windows=True):
    rng = random.Random(seed)
    x = x_start
    idx = 0
    while x < x_end - 5.0:
        width = rng.uniform(width_min, width_max)
        depth = rng.uniform(depth_min, depth_max)
        xc = x + width / 2.0
        yf = y_front + rng.uniform(-0.5, 0.5)
        x0, x1 = xc - width / 2, xc + width / 2
        if is_free(x0, x1, yf, yf + depth, margin=0.35) and x1 < x_end:
            storeys = rng.choice(storeys_choices)
            wall = rng.choice(wall_mats)
            far_house(f"{tag}_{idx:03d}", xc, yf, width, depth, storeys, wall, seed * 1000 + idx,
                      quality=quality, coll_name=coll_name, windows=windows,
                      lantern=(lanterns and rng.random() < 0.25))
            idx += 1
            x = x1 + rng.uniform(0.55, 1.8)
        else:
            x += 1.3
    return idx


# ---------------------------------------------------------------------------
# Master city builder
# ---------------------------------------------------------------------------
def build_city():
    FOOTPRINTS.clear()
    # central street & forecourt reservations
    reserve(-2.4, 24.8, -4.0, 120.0, "central_street")
    # ---- waterfront front row: west side -----------------------------------
    front_house("Shop_W0", -96.2, 11.8, 9.5, 11.0, 2, "red_brick", "sign_anxi_tea", "awning_stripe", 101,
                banner_mat="banner_citong", balcony=True)
    front_house("Shop_W1", -85.9, 11.8, 9.8, 12.0, 1, "lime_plaster", "sign_dehua_ware", "awning_red", 102)
    front_house("Shop_W2", -75.2, 11.8, 10.0, 10.5, 2, "red_brick", "sign_spice", "awning_stripe", 103,
                banner_mat="banner_quan", balcony=True)
    front_house("Shop_W3", -64.7, 11.8, 9.4, 12.2, 2, "lime_plaster", "sign_citong_silk", "awning_red", 104,
                balcony=False, banner_mat="banner_shunfeng")
    front_house("Shop_W4", -55.5, 11.8, 7.4, 10.0, 1, "red_brick", "sign_tavern", "awning_red", 105)
    build_shibosi(xc=-38.2, y_front=12.2)
    front_house("Shop_W5", -20.05, 11.8, 9.1, 11.5, 2, "lime_plaster", "sign_fanhuo", "awning_stripe", 106,
                balcony=True, banner_mat="banner_citong")
    front_house("Shop_W6", -10.65, 11.8, 8.1, 12.0, 1, "red_brick", "sign_haihuo", "awning_stripe", 107)
    front_house("Shop_W7", -3.9, 11.8, 4.4, 10.8, 2, "red_brick", "sign_tavern", "awning_red", 108, balcony=False)
    # ---- east side ---------------------------------------------------------
    front_house("Shop_E0", 28.7, 11.8, 8.6, 11.0, 2, "red_brick", "sign_dehua_ware", "awning_stripe", 201,
                balcony=True, banner_mat="banner_quan")
    front_house("Shop_E1", 39.1, 11.8, 10.6, 12.5, 2, "lime_plaster", "sign_spice", "awning_red", 202,
                balcony=False, banner_mat="banner_citong")
    front_house("Shop_E2", 50.5, 11.8, 10.6, 10.5, 1, "red_brick", "sign_tavern", "awning_stripe", 203)
    front_house("Shop_E3", 61.9, 11.8, 10.6, 12.0, 2, "red_brick", "sign_citong_silk", "awning_red", 204,
                balcony=True, banner_mat="banner_shunfeng")
    front_house("Shop_E4", 73.3, 11.8, 10.6, 11.5, 2, "lime_plaster", "sign_fanhuo", "awning_stripe", 205,
                balcony=True, banner_mat="banner_citong")
    front_house("Shop_E5", 84.7, 11.8, 10.6, 10.8, 1, "red_brick", "sign_anxi_tea", "awning_red", 206)
    front_house("Shop_E6", 96.1, 11.8, 10.6, 12.0, 2, "red_brick", "sign_haihuo", "awning_stripe", 207,
                balcony=False, banner_mat="banner_quan")
    front_house("Shop_E7", 107.1, 11.8, 9.8, 11.0, 1, "lime_plaster", "sign_dehua_ware", "awning_red", 208)

    # ---- city wall, gate, pagodas, paifang ---------------------------------
    build_city_wall()
    build_gate_tower(xc=12.0, y_root=91.0)
    build_pagodas()
    build_paifang()

    # ---- south-of-wall background rows -------------------------------------
    row_specs = [
        ("RowA", 28.8, 10.2, 12.2, (1, 2), 0.62, 301, True),
        ("RowB", 41.4, 10.0, 12.2, (1, 2, 2), 0.58, 302, False),
        ("RowC", 54.0, 10.0, 12.0, (1, 2), 0.54, 303, False),
        ("RowD", 66.6, 10.0, 12.0, (1, 1, 2), 0.50, 304, False),
        ("RowE", 78.8, 9.6, 11.5, (1, 2), 0.48, 305, False),
    ]
    for tag, yf, dmin, dmax, choices, q, seed, lanterns in row_specs:
        if lib.LOD == "web" and tag == "RowE":
            continue
        fill_row(tag, yf, -101.0, 116.0, dmin, dmax, choices, q, seed, lanterns=lanterns)

    # ---- inside the city wall ----------------------------------------------
    inner_rows = [
        ("InnerA", 98.2, 9.8, 11.6, (2, 2, 1), 0.50, 401),
        ("InnerB", 110.4, 9.6, 11.8, (2, 1), 0.46, 402),
        ("InnerC", 122.6, 9.6, 11.5, (1, 2), 0.43, 403),
        ("InnerD", 135.2, 9.0, 11.0, (1, 2), 0.40, 404),
    ]
    for tag, yf, dmin, dmax, choices, q, seed in inner_rows:
        if lib.LOD == "web" and tag == "InnerD":
            continue
        fill_row(tag, yf, -107.0, 117.0, dmin, dmax, choices, q, seed, coll_name="ARCH_City")
    # extra row on the far east side beyond the wall
    if lib.LOD != "web":
        fill_row("RowEast", 30.0, 118.0, 136.0, 10.0, 12.0, (1, 2), 0.5, 501)
    return FOOTPRINTS
