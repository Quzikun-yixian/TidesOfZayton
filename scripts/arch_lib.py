"""Architectural helpers shared by the city, wharves and ships."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

import harbor_lib as lib


def make_gable_roof(name, width, depth, rise, loc=(0, 0, 0), rot=(0, 0, 0), parent=None,
                    coll_name="ARCH_Buildings", material="roof_tile", tile_period=0.225,
                    tile_amp=0.035, eave_upturn=0.45, ridge_upturn=0.8, ornament=True,
                    rafters=False, ridge_mat="roof_tile", fascia_mat="wood_weathered",
                    quality=1.0, name_suffix=""):
    """Min-nan style curved, tiled, swallow-tail roof.

    Local origin is at the centre of the body, on the eave plane (z=0).  The ridge
    runs along local X.  width/depth describe the *roof* extents including
    overhangs.  Returns the roof group empty.
    """
    root = lib.empty(f"{name}{name_suffix}_Root", loc, rot, coll_name, parent)
    q = lib.DETAIL * quality
    if lib.LOD == "web":
        q *= 0.82
    nx = max(8, int(round(width / (tile_period / 3.6) * (0.58 + 0.42 * q))))
    ny = max(3, int(round(4 * (0.6 + 0.4 * q))))
    hw = width / 2.0
    hd = depth / 2.0
    slope_len = math.hypot(hd, rise * 1.1)

    def z_ridge(x):
        return rise + ridge_upturn * (abs(x) / hw) ** 5

    def z_eave(x):
        return eave_upturn * (abs(x) / hw) ** 5

    for sign, side in ((1, "S"), (-1, "N")):
        def fn(u, v, sign=sign):
            x = (u - 0.5) * width
            t = v
            y = sign * hd * t
            zr = z_ridge(x)
            ze = z_eave(x)
            z = zr - (zr - ze) * (t ** 1.2)
            z += tile_amp * math.cos(math.tau * x / tile_period) * (0.35 + 0.65 * t)
            # slight organic sag in the middle of each course
            z -= 0.035 * math.sin(math.pi * t) * (1.0 if abs(x) < hw * 0.7 else 0.5)
            return (x, y, z)

        def uvf(u, v):
            x = (u - 0.5) * width
            return (x / (4.0 * tile_period), v * slope_len / (4.0 * tile_period))

        lib.grid_mesh(f"{name}{name_suffix}_Tiles_{side}", nx, ny, fn, material, coll_name,
                      parent=root, smooth=True, uv_fn=uvf)
        # eave fascia
        if q > 0.55:
            pts = []
            nseg = 14 if q > 0.9 else 8
            for k in range(nseg + 1):
                x = -hw + 2 * hw * k / nseg
                pts.append((x, sign * (hd - 0.02), z_eave(x) - 0.04 + tile_amp * 0.4))
            lib.curve_tube(f"{name}{name_suffix}_Fascia_{side}", pts, 0.085, fascia_mat, coll_name,
                           parent=root, bevel_res=1)
        if rafters and q > 0.7:
            nraft = max(3, int(width / 0.55))
            for k in range(nraft + 1):
                x = -hw + 0.25 + (width - 0.5) * k / max(1, nraft)
                # short projecting rafter tails below the eave
                y_in = sign * (hd - 0.55)
                y_out = sign * (hd + 0.12)
                z_in = z_ridge(x) - (z_ridge(x) - z_eave(x)) * (0.82 ** 1.2) - 0.16
                z_out = z_eave(x) - 0.13
                lib.curve_tube(f"{name}{name_suffix}_Rafter_{side}_{k:02d}",
                               [(x, y_in, z_in), (x, y_out, z_out)], 0.055, fascia_mat, coll_name,
                               parent=root, bevel_res=1)
        # second decorative eave rib just above the fascia
        if q > 0.75:
            pts = []
            for k in range(11):
                x = -hw + 2 * hw * k / 10
                pts.append((x, sign * (hd * 0.955), z_eave(x) + 0.06 + 0.03 * tile_amp))
            lib.curve_tube(f"{name}{name_suffix}_EaveRib_{side}", pts, 0.055, fascia_mat, coll_name,
                           parent=root, bevel_res=1)

    # main ridge
    if q > 0.35:
        nseg = max(8, int(width / 0.6))
        pts = []
        for k in range(nseg + 1):
            x = -hw + 2 * hw * k / nseg
            pts.append((x, 0.0, z_ridge(x) + 0.11))
        lib.curve_tube(f"{name}{name_suffix}_Ridge", pts, 0.15 if q > 0.6 else 0.11, ridge_mat,
                       coll_name, parent=root, bevel_res=2 if q > 0.6 else 1)
        # centre ridge crest / small ornament
        if q > 0.75 and ornament:
            lib.box(f"{name}{name_suffix}_RidgeCrest", (0.34, 0.24, 0.32),
                    (0, 0, rise + 0.28), material="roof_tile", coll_name=coll_name, parent=root, tile=0.6,
                    bevel=0.05)
    # swallow-tail ridge ends
    if ornament and q > 0.45:
        for sgn in (-1, 1):
            x_end = sgn * (hw + 0.10)
            base_z = z_ridge(hw) + 0.12
            pts = [
                (x_end, 0, base_z - 0.05),
                (x_end + sgn * 0.34, 0, base_z + 0.20),
                (x_end + sgn * 0.58, 0, base_z + 0.56),
                (x_end + sgn * 0.60, 0, base_z + 0.95),
            ]
            lib.curve_tube(f"{name}{name_suffix}_Tail_{'W' if sgn < 0 else 'E'}", pts, 0.115,
                           ridge_mat, coll_name, parent=root, bevel_res=2 if q > 0.7 else 1)
            # forked prong
            pts2 = [
                (x_end + sgn * 0.46, 0, base_z + 0.42),
                (x_end + sgn * 0.82, 0, base_z + 0.61),
                (x_end + sgn * 0.94, 0, base_z + 0.82),
            ]
            if q > 0.75:
                lib.curve_tube(f"{name}{name_suffix}_Fork_{'W' if sgn < 0 else 'E'}", pts2, 0.075,
                               ridge_mat, coll_name, parent=root, bevel_res=1)
    return root


def window_figure(name, loc, width=0.9, height=1.2, rot=(0, 0, 0), parent=None,
                  coll_name="ARCH_Buildings", glowing=True, lattice=True, frame_mat="wood_weathered",
                  orientation="front"):
    """A simple timber lattice window set into a south-facing (-Y) wall."""
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    # glow panel slightly behind the lattice
    lib.quad(name + "_Pane",
             [(-width / 2, 0.0, -height / 2), (width / 2, 0.0, -height / 2),
              (width / 2, 0.0, height / 2), (-width / 2, 0.0, height / 2)],
             "window_glow" if glowing else "window_dim", coll_name, parent=root)
    # frame
    t = 0.09
    for i, (sx, sz, z, x) in enumerate([
        (width + t * 2, t, height / 2 + t / 2, 0), (width + t * 2, t, -height / 2 - t / 2, 0),
        (t, height, 0, -width / 2 - t / 2), (t, height, 0, width / 2 + t / 2)]):
        lib.box(f"{name}_FrameT{i}", (sx, 0.12, sz), (x, -0.035, z), material=frame_mat,
                coll_name=coll_name, parent=root, tile=0.8, bevel=0.02 if lib.LOD == "hero" else 0.0)
    if lattice:
        # vertical mullions & horizontal bars
        nv = max(2, int(width / 0.22))
        for k in range(1, nv):
            x = -width / 2 + width * k / nv
            lib.box(f"{name}_MullionV{k}", (0.035, 0.055, height), (x, -0.075, 0), material=frame_mat,
                    coll_name=coll_name, parent=root, tile=0.5)
        nh = max(2, int(height / 0.26))
        for k in range(1, nh):
            z = -height / 2 + height * k / nh
            lib.box(f"{name}_MullionH{k}", (width, 0.05, 0.035), (0, -0.078, z), material=frame_mat,
                    coll_name=coll_name, parent=root, tile=0.5)
    return root


def door_figure(name, loc, width=2.0, height=3.0, rot=(0, 0, 0), parent=None,
                coll_name="ARCH_Buildings", open_angle=0.0, material="wood_red",
                frame_mat="wood_weathered", has_step=True, glowing_inside=True):
    """Double-leaf timber door facing -Y, with a dark/warm interior and frame."""
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    # dark/warm doorway behind leaves
    lib.quad(name + "_Interior",
             [(-width / 2, -0.02, -height), (width / 2, -0.02, -height),
              (width / 2, -0.02, 0), (-width / 2, -0.02, 0)],
             "window_dim" if glowing_inside else "ink", coll_name, parent=root)
    # door leaves
    for sgn in (-1, 1):
        ang = open_angle * sgn
        leaf = lib.empty(f"{name}_LeafRoot_{'L' if sgn < 0 else 'R'}",
                         (sgn * width / 2, -0.06, 0), (0, 0, ang if sgn > 0 else ang), coll_name)
        leaf.parent = root
        # hinge at the outer edge, leaf extends toward centre when closed
        w = width / 2
        lib.box(f"{name}_Leaf_{'L' if sgn < 0 else 'R'}", (w, 0.075, height),
                (-sgn * w / 2, 0, -height / 2), material=material, coll_name=coll_name, parent=leaf,
                tile=1.1, bevel=0.025 if lib.LOD == "hero" else 0.0)
        # horizontal battens and studs
        for k in range(4):
            z = -height + (k + 0.6) * height / 4.2
            lib.box(f"{name}_Batten_{'L' if sgn < 0 else 'R'}{k}", (w * 0.92, 0.045, 0.10),
                    (-sgn * w / 2, -0.06, z), material="wood_weathered", coll_name=coll_name, parent=leaf,
                    tile=0.8)
        # ring knocker
        lib.torus(f"{name}_Knocker_{'L' if sgn < 0 else 'R'}", 0.11, 0.022,
                  (-sgn * w * 0.78, -0.09, -height * 0.52), (math.radians(90), 0, 0), "brass",
                  coll_name, parent=leaf, major_seg=14, minor_seg=6)
    # frame posts + lintel
    t = 0.20
    for k, (sx, sz, z, x) in enumerate([(t, height + 0.2, -height / 2 + 0.1, -width / 2 - t / 2),
                                        (t, height + 0.2, -height / 2 + 0.1, width / 2 + t / 2),
                                        (width + 2 * t, t * 1.1, 0.08, 0)]):
        lib.box(f"{name}_Frame{k}", (sx, 0.32, sz), (x, -0.03, z), material=frame_mat,
                coll_name=coll_name, parent=root, tile=1.0, bevel=0.03 if lib.LOD == "hero" else 0.0)
    if has_step:
        lib.box(name + "_Threshold", (width + 0.5, 0.6, 0.16), (0, -0.22, -height - 0.08), material="stone_flag",
                coll_name=coll_name, parent=root, tile=1.0, bevel=0.03 if lib.LOD == "hero" else 0.0)
    return root


def awning(name, width, depth, loc, rot=(0, 0, 0), parent=None, coll_name="PROPS_Street",
           material="awning_stripe", drop=0.5, wave=0.07, poles=True, pole_mat="bamboo_dark",
           tile=1.0, uv_scale=None):
    """A canvas awning sloping down away from a shopfront (toward local -Y)."""
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    nx = max(4, int(width / 1.2 * (0.5 + 0.5 * lib.DETAIL)))
    ny = 4

    def fn(u, v):
        x = (u - 0.5) * width
        # v=0 at wall, v=1 at outer edge
        y = -depth * v
        z = -drop * v + wave * math.sin(u * math.pi * 2.5 + v * 1.5) * v
        return (x, y, z)

    def uvf(u, v):
        if uv_scale:
            return (u * uv_scale[0], v * uv_scale[1])
        return (u * max(1, width / tile), v * max(1, depth / tile))

    lib.grid_mesh(name + "_Canvas", nx, ny, fn, material, coll_name, parent=root, smooth=True, uv_fn=uvf)
    # front valance
    lib.box(name + "_Valance", (width, 0.035, 0.32), (0, -depth, -drop - 0.14), material=material,
            coll_name=coll_name, parent=root, tile=tile)
    if poles:
        for sgn in (-1, 1):
            lib.cylinder(f"{name}_Pole_{'L' if sgn < 0 else 'R'}", 0.055, drop + 2.65 + abs(drop) * 0.3,
                         (sgn * (width / 2 - 0.08), -depth + 0.12, -drop - (drop + 2.65) / 2 + 0.1),
                         material=pole_mat, coll_name=coll_name, parent=root, segments=8, tile=0.8)
    return root


def sign_board(name, text_material, width=1.0, height=0.6, loc=(0, 0, 0), rot=(0, 0, 0),
               parent=None, coll_name="PROPS_Signs", back_mat="wood_weathered", lit=False):
    """A fake-carved plaque: a textured image plane on a slim timber backing."""
    root = lib.empty(name + "_Root", loc, rot, coll_name, parent)
    lib.box(name + "_Backing", (width + 0.10, 0.08, height + 0.10), (0, 0.04, 0), material=back_mat,
            coll_name=coll_name, parent=root, tile=0.8, bevel=0.025 if lib.LOD == "hero" else 0.0)
    lib.plane(name + "_Face", width, height, (0, -0.012, 0), material=text_material,
              coll_name=coll_name, parent=root)
    return root


def pagoda(name, loc, height=46.0, levels=5, base_r=3.2, coll_name="ARCH_Pagodas", parent=None,
           material="stone_blocks", glow=True, small=False):
    """Octagonal stone pagoda in the Quanzhou style (Kaiyuan / Wanshou inspiration).

    Returns root empty.  Built along local Z, loc is the bottom of the plinth.
    """
    root = lib.empty(name + "_Root", loc, coll_name=coll_name, parent=parent)
    tiers = levels
    plinth_h = 1.6 if not small else 1.0
    # stepped octagonal plinth
    for i in range(2):
        rr = base_r * (1.55 - 0.18 * i)
        hh = plinth_h / 2
        lib.cylinder(f"{name}_Plinth{i}", rr, hh, (0, 0, hh / 2 + i * hh), material=material,
                     coll_name=coll_name, parent=root, segments=8, tile=1.8, smooth=False)
    z = plinth_h
    body_h_total = height - plinth_h - 0.12 * height
    tier_h = body_h_total / tiers
    r0 = base_r
    for t in range(tiers):
        r = r0 * (1.0 - 0.11 * t)
        bh = tier_h * 0.62
        eh = tier_h * 0.38
        # body octagonal prism
        lib.cylinder(f"{name}_Tier{t}_Body", r, bh, (0, 0, z + bh / 2), material=material,
                     coll_name=coll_name, parent=root, segments=8, tile=2.0, smooth=False)
        # corner pilasters (little engaged columns) on the 8 faces corners
        for k in range(8):
            a = math.tau * (k + 0.5) / 8
            lib.cylinder(f"{name}_Tier{t}_Pil{k}", r * 0.065, bh * 0.96, (math.cos(a) * r * 1.04, math.sin(a) * r * 1.04, z + bh / 2),
                         material=material, coll_name=coll_name, parent=root, segments=6, tile=1.2, smooth=False)
        # niche / window on each face
        for k in range(8):
            a = math.tau * (k + 0.5) / 8
            face_dist = r * math.cos(math.pi / 8.0) * 1.012
            x, y = math.cos(a) * face_dist, math.sin(a) * face_dist
            # orient a small plane tangent to the face: default plane normal -Y, rotate about Z
            rot_z = a + math.pi / 2  # normal = angle a + pi/2?? compute below
            # We want local -Y to point outward (cos a, sin a).  Rotating -Y by rz gives (sin rz, -cos rz).
            rot_z = a + math.pi / 2
            w = r * 0.35
            h = bh * 0.42
            lib.plane(f"{name}_Tier{t}_Niche{k}", w, h, (x, y, z + bh * 0.55), rot=(0, 0, rot_z),
                      material="window_glow" if (glow and (k + t) % 3 == 0) else "ink",
                      coll_name=coll_name, parent=root)
            # tiny arched lintel above the niche
            lib.box(f"{name}_Tier{t}_NicheLintel{k}", (w * 1.25, 0.08, 0.12),
                    (x, y, z + bh * 0.55 + h * 0.5 + 0.08), rot=(0, 0, rot_z), material=material,
                    coll_name=coll_name, parent=root, tile=1.2)
        # bracket sets under the eave
        for k in range(16):
            a = math.tau * k / 16
            rr = r * (1.05 + 0.07 * (k % 2))
            lib.box(f"{name}_Tier{t}_Bracket{k}", (r * 0.16, r * 0.22, bh * 0.12),
                    (math.cos(a) * rr, math.sin(a) * rr, z + bh + eh * 0.06), rot=(0, 0, a + math.pi / 2),
                    material=material, coll_name=coll_name, parent=root, tile=1.2, bevel=0.02 if lib.LOD == "hero" else 0.0)
        # eave roof: octagonal flared cone made of two stages (underside + roof slope)
        # An 8-sided "cylinder" tapered: radius r*1.35 at bottom, r*0.72 at top, height eh*0.75
        eave_z0 = z + bh + eh * 0.10
        lib.cylinder(f"{name}_Tier{t}_Eave", r * 1.42, eh * 0.32, (0, 0, eave_z0 + eh * 0.16), radius2=r * 0.86,
                     material=material, coll_name=coll_name, parent=root, segments=8, tile=2.2, smooth=False)
        # upturned eave corners
        for k in range(8):
            a = math.tau * k / 8 + math.pi / 8
            rr = r * 1.36
            p0 = (math.cos(a) * rr, math.sin(a) * rr, eave_z0 + eh * 0.12)
            p1 = (math.cos(a) * (rr + r * 0.20), math.sin(a) * (rr + r * 0.20), eave_z0 + eh * 0.28)
            p2 = (math.cos(a) * (rr + r * 0.30), math.sin(a) * (rr + r * 0.30), eave_z0 + eh * 0.50)
            lib.curve_tube(f"{name}_Tier{t}_EaveTip{k}", [p0, p1, p2], 0.10 if not small else 0.07,
                           material, coll_name, parent=root, bevel_res=1)
            if lib.LOD == "hero" and not small:
                # small wind bell
                lib.sphere(f"{name}_Tier{t}_Bell{k}", 0.13, (p2[0], p2[1], p2[2] - 0.28),
                           material="bronze", coll_name=coll_name, parent=root, segments=8, rings=6)
        # upper octagonal shoulder connecting to the next tier
        lib.cylinder(f"{name}_Tier{t}_Shoulder", r * 0.83, eh * 0.45, (0, 0, eave_z0 + eh * 0.34 + eh * 0.225),
                     radius2=r * 0.9, material=material, coll_name=coll_name, parent=root, segments=8, tile=2.0, smooth=False)
        z += bh + eh * 0.86
    # finial: stacked rings and a spire
    spire_h = height * 0.12
    lib.cylinder(f"{name}_SpireBase", r0 * 0.36, spire_h * 0.25, (0, 0, z + spire_h * 0.125), radius2=r0 * 0.22,
                 material="bronze" if not small else material, coll_name=coll_name, parent=root, segments=10, tile=1.0)
    for k in range(4):
        rr = r0 * (0.48 - 0.08 * k)
        lib.torus(f"{name}_SpireRing{k}", rr, rr * 0.16, (0, 0, z + spire_h * (0.38 + 0.13 * k)),
                  material="bronze" if not small else material, coll_name=coll_name, parent=root, major_seg=18, minor_seg=7)
    lib.cylinder(f"{name}_Spire", r0 * 0.10, spire_h * 0.55, (0, 0, z + spire_h * 0.72), radius2=r0 * 0.02,
                 material="bronze" if not small else material, coll_name=coll_name, parent=root, segments=8, tile=0.8)
    lib.sphere(f"{name}_SpireJewel", r0 * 0.17, (0, 0, z + spire_h * 0.99), material="gold" if not small else material,
               coll_name=coll_name, parent=root, segments=10, rings=8)
    return root
