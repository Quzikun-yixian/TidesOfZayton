"""A cast of dockers, merchants, sailors, officials, vendors and guards for the harbour."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

import harbor_lib as lib
import prop_factory as pf


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
def _arm(root, name, coll, S, H, L1, L2, hint, upper_mat, fore_mat, hand_mat, r_upper, r_fore,
         r_fore_end=None, wide=False, detail=1.0, hand=True):
    S, H, hint = Vector(S), Vector(H), Vector(hint)
    d = H - S
    dist = d.length
    maxd = L1 + L2 - 0.015
    if dist > maxd:
        H = S + d.normalized() * maxd
        d = H - S
        dist = maxd
    if dist < 1e-4:
        dist = 1e-4
        d = Vector((0, 0, -dist))
    dv = d.normalized()
    a = (L1 * L1 - L2 * L2 + dist * dist) / (2.0 * dist)
    h = math.sqrt(max(0.0, L1 * L1 - a * a))
    M = S + dv * a
    perp = hint - dv * hint.dot(dv)
    if perp.length < 1e-4:
        perp = Vector((1, 0, 0)) - dv * dv.x
    perp.normalize()
    E = M + perp * h
    # upper arm
    lib.cylinder_between(name + "_Upper", S, E, r_upper, (r_upper + r_fore) * 0.5, upper_mat, coll, parent=root,
                         segments=max(8, int(12 * detail)), tile=0.8)
    lib.sphere(name + "_Shoulder", r_upper * 1.08, tuple(S), material=upper_mat, coll_name=coll, parent=root,
               segments=12, rings=8, tile=0.8)
    # forearm
    re = r_fore_end if r_fore_end is not None else r_fore
    lib.cylinder_between(name + "_Fore", E, H, r_fore, re, fore_mat, coll, parent=root, segments=max(8, int(12 * detail)),
                         tile=0.8)
    lib.sphere(name + "_Elbow", r_fore * 1.04, tuple(E), material=fore_mat if wide else (upper_mat if r_fore > 0.07 else fore_mat),
               coll_name=coll, parent=root, segments=10, rings=7, tile=0.8)
    if wide:
        # decorative cuff ring on the sleeve
        lib.torus(name + "_Cuff", re * 0.95, 0.018, tuple(H - dv * 0.04), material=fore_mat, coll_name=coll, parent=root,
                  major_seg=14, minor_seg=5, tile=0.5)
    if hand:
        hc = H + dv * 0.035
        lib.sphere(name + "_Hand", 1.0, tuple(hc), scale=(0.045, 0.062, 0.036), rot=(0, 0, math.atan2(dv.x, dv.y) if abs(dv.z) < 0.9 else 0.0),
                   material=hand_mat, coll_name=coll, parent=root, segments=10, rings=7, tile=0.4)
    return H


def _head(root, name, coll, style, rng, detail=1.0):
    skin = style["skin"]
    head_c = (0, 0.0, 1.60)
    lib.sphere(name + "_Head", 0.108, head_c, scale=(0.88, 0.98, 1.13), material=skin, coll_name=coll, parent=root,
               segments=20, rings=14, tile=0.5)
    # jaw / chin small ellipsoid to give the face a less spherical profile
    lib.sphere(name + "_Jaw", 0.075, (0, 0.034, 1.545), scale=(0.86, 0.9, 0.8), material=skin, coll_name=coll,
               parent=root, segments=14, rings=10, tile=0.5)
    # neck
    lib.cylinder_between(name + "_Neck", (0, 0, 1.43), (0, 0, 1.54), 0.058, 0.055, skin, coll, parent=root, segments=12,
                         tile=0.5)
    # ears
    for sx in (-1, 1):
        lib.sphere(f"{name}_Ear{sx}", 0.023, (sx * 0.096, 0.0, 1.60), scale=(0.55, 0.9, 1.25), material=skin,
                   coll_name=coll, parent=root, segments=8, rings=6, tile=0.4)
    # eyes, brows, nose, mouth
    for sx in (-1, 1):
        lib.sphere(f"{name}_Eye{sx}", 0.0115, (sx * 0.036, 0.098, 1.617), scale=(1.0, 0.5, 0.72), material="hair_black",
                   coll_name=coll, parent=root, segments=8, rings=6, tile=0.3)
        lib.box(f"{name}_Brow{sx}", (0.042, 0.014, 0.009), (sx * 0.036, 0.103, 1.641), rot=(0, 0, sx * -0.10),
                material="hair_black", coll_name=coll, parent=root, tile=0.3)
    lib.sphere(name + "_Nose", 0.023, (0, 0.106, 1.596), scale=(0.78, 1.0, 1.25), material=skin, coll_name=coll,
               parent=root, segments=10, rings=8, tile=0.4)
    lib.box(name + "_Mouth", (0.044, 0.016, 0.008), (0, 0.103, 1.548), material=style.get("mouth_mat", "spice_brown"),
            coll_name=coll, parent=root, tile=0.3)
    # hair cap (sits behind the face)
    lib.sphere(name + "_Hair", 0.113, (0, -0.03, 1.628), scale=(0.92, 0.94, 1.06), material="hair_black", coll_name=coll,
               parent=root, segments=18, rings=12, tile=0.5)
    hat = style.get("hat", "topknot")
    hat_mat = style.get("hat_mat", "fabric_black")
    if hat == "topknot":
        lib.sphere(name + "_Bun", 0.055, (0, -0.035, 1.735), scale=(1.0, 1.0, 0.85), material="hair_black", coll_name=coll,
                   parent=root, segments=12, rings=8, tile=0.4)
        lib.torus(name + "_Headband", 0.104, 0.017, (0, -0.012, 1.675), rot=(0.16, 0, 0), material=hat_mat, coll_name=coll,
                  parent=root, major_seg=18, minor_seg=5, tile=0.4)
        lib.cylinder_between(name + "_Hairpin", (-0.11, -0.035, 1.735), (0.11, -0.035, 1.75), 0.008, 0.008, "wood_teak", coll,
                             parent=root, segments=6, tile=0.3)
    elif hat == "futou":
        lib.box(name + "_Cap", (0.235, 0.22, 0.115), (0, -0.01, 1.748), material=hat_mat, coll_name=coll, parent=root,
                tile=0.6, bevel=0.045 if lib.LOD == "hero" else 0.0, bevel_segs=3)
        lib.box(name + "_CapTop", (0.17, 0.15, 0.07), (0, -0.015, 1.815), material=hat_mat, coll_name=coll, parent=root,
                tile=0.6, bevel=0.035 if lib.LOD == "hero" else 0.0, bevel_segs=3)
        # back drape and two stiff wings
        lib.box(name + "_CapDrape", (0.18, 0.025, 0.20), (0, -0.115, 1.635), material=hat_mat, coll_name=coll, parent=root,
                tile=0.5)
        for sx in (-1, 1):
            lib.box(f"{name}_CapWing{sx}", (0.26, 0.022, 0.045), (sx * 0.155, -0.09, 1.735), rot=(0, 0, sx * -0.28),
                    material=hat_mat, coll_name=coll, parent=root, tile=0.5)
    elif hat == "turban":
        for k in range(4):
            lib.torus(f"{name}_Turban{k}", 0.112 - 0.006 * k, 0.045, (0, -0.005 + 0.004 * k, 1.69 + 0.038 * k),
                      rot=(0.10 * ((k % 2) * 2 - 1), 0.10 * (k - 1.5) * 0.4, 0.5 * k), material=hat_mat, coll_name=coll,
                      parent=root, major_seg=20, minor_seg=7, tile=0.5, scale=(0.95, 1.0, 0.84))
        lib.sphere(name + "_TurbanCrown", 0.088, (0, 0.0, 1.81), scale=(1.0, 1.0, 0.62), material=hat_mat, coll_name=coll,
                   parent=root, segments=14, rings=8, tile=0.5)
        lib.box(name + "_TurbanTail", (0.10, 0.035, 0.25), (0.06, -0.105, 1.57), rot=(0.18, 0.08, 0.1), material=hat_mat,
                coll_name=coll, parent=root, tile=0.5)
    elif hat == "scarf":
        lib.sphere(name + "_ScarfCap", 0.116, (0, -0.012, 1.65), scale=(0.96, 0.98, 0.96), material=hat_mat, coll_name=coll,
                   parent=root, segments=18, rings=11, tile=0.5)
        lib.box(name + "_ScarfDrapeBack", (0.22, 0.028, 0.27), (0, -0.115, 1.53), material=hat_mat, coll_name=coll,
                parent=root, tile=0.5)
        for sx in (-1, 1):
            lib.box(f"{name}_ScarfDrape{sx}", (0.025, 0.10, 0.25), (sx * 0.108, -0.03, 1.50), rot=(0.05, 0, 0), material=hat_mat,
                    coll_name=coll, parent=root, tile=0.5)
    elif hat == "straw":
        prof = [(0.36, 0.0), (0.33, 0.012), (0.17, 0.14), (0.05, 0.25), (0.0, 0.28)]
        lib.lathe(name + "_StrawHat", prof, (0, 0.0, 1.705), material=hat_mat, coll_name=coll, parent=root, segments=26,
                  u_scale=3, v_scale=1.0, smooth=True)
        lib.torus(name + "_HatBand", 0.115, 0.018, (0, 0, 1.79), material="fabric_black", coll_name=coll, parent=root,
                  major_seg=18, minor_seg=5, tile=0.4)
    elif hat == "helmet":
        lib.sphere(name + "_HelmetDome", 0.118, (0, -0.005, 1.655), scale=(0.92, 0.98, 0.90), material="iron", coll_name=coll,
                   parent=root, segments=18, rings=10, tile=0.5)
        lib.torus(name + "_HelmetBrim", 0.116, 0.022, (0, 0, 1.70), material="brass", coll_name=coll, parent=root,
                  major_seg=20, minor_seg=6, tile=0.5)
        lib.box(name + "_HelmetNeckGuard", (0.23, 0.035, 0.16), (0, -0.112, 1.57), material="iron", coll_name=coll,
                parent=root, tile=0.5)
        lib.torus(name + "_HelmetCrest", 0.05, 0.018, (0, 0, 1.785), rot=(0.0, math.pi / 2, 0), material="brass",
                  coll_name=coll, parent=root, major_seg=14, minor_seg=5, tile=0.4)
    elif hat == "cap":
        lib.sphere(name + "_Cap", 0.115, (0, 0.0, 1.68), scale=(1.0, 1.0, 0.68), material=hat_mat, coll_name=coll,
                   parent=root, segments=16, rings=8, tile=0.5)
        lib.torus(name + "_CapBand", 0.108, 0.016, (0, 0, 1.66), material="fabric_black", coll_name=coll, parent=root,
                  major_seg=18, minor_seg=5, tile=0.4)
    if style.get("beard"):
        bmat = style.get("beard_mat", "hair_black")
        lib.sphere(name + "_Beard", 0.058, (0, 0.085, 1.50), scale=(0.95, 0.62, 1.1), material=bmat, coll_name=coll,
                   parent=root, segments=12, rings=8, tile=0.4)
        lib.box(name + "_Moustache", (0.085, 0.025, 0.016), (0, 0.102, 1.566), material=bmat, coll_name=coll, parent=root,
                tile=0.3)


def make_person(name, loc, heading_deg=0.0, style=None, height=1.68, seed=0, pose="stand", coll_name="PEOPLE",
                parent=None, detail=1.0, accessories=(), point_light=False):
    # The web LOD keeps every landmark figure but thins out the supporting crowd
    # to keep the GLB light enough for mobile browsers.
    if lib.LOD == "web" and seed % 3 == 1 and not any(
            k in name for k in ("Shibosi_Official", "Shibosi_Foreign", "Crew_Captain", "Vendor_FoodWest",
                                "Vendor_FoodEast", "Vendor_Tea", "Watcher_WharfA", "Shopper_WomanA")):
        return None
    rng = random.Random(seed)
    style = style or {}
    style.setdefault("skin", "skin_1")
    style.setdefault("top", "fabric_indigo")
    style.setdefault("lower", "fabric_black")
    style.setdefault("sash", "fabric_ochre")
    style.setdefault("hat", "topknot")
    style.setdefault("robe", "long")
    style.setdefault("sleeve_len", "long")
    style.setdefault("wide", False)
    sf = height / 1.68
    root = lib.empty(name + "_ROOT", loc, (0, 0, math.radians(heading_deg - 90.0)), coll_name=coll_name, parent=parent,
                     scale=(sf, sf, sf))
    top = style["top"]
    lower = style["lower"]
    skin = style["skin"]
    wide = style.get("wide", False)
    slen = style["sleeve_len"]
    # ---- body / robe -------------------------------------------------------
    if style["robe"] == "long":
        prof = [(0.295, 0.105), (0.275, 0.24), (0.25, 0.42), (0.225, 0.66), (0.205, 0.88), (0.185, 1.00),
                (0.192, 1.11), (0.21, 1.25), (0.224, 1.36), (0.20, 1.405), (0.11, 1.44), (0.075, 1.50)]
        foot_z = 0.0
        legs_visible = False
    else:
        prof = [(0.215, 0.79), (0.205, 0.86), (0.185, 0.98), (0.192, 1.10), (0.21, 1.25), (0.224, 1.36),
                (0.20, 1.405), (0.11, 1.44), (0.075, 1.50)]
        legs_visible = True
    body = lib.lathe(name + "_Body", prof, material=top, coll_name=coll_name, parent=root, segments=20, u_scale=2,
                     v_scale=1.0, smooth=True)
    body.scale = (1.0, 0.70, 1.0)
    # belt / sash
    sash = lib.torus(name + "_Sash", 0.19, 0.028, (0, 0, 1.005), material=style["sash"], coll_name=coll_name, parent=root,
                     major_seg=20, minor_seg=7, tile=0.4)
    sash.scale = (1.0, 0.70, 1.0)
    # hanging sash ends
    lib.box(name + "_SashEndA", (0.055, 0.025, 0.42), (0.13, 0.135, 0.79), rot=(0, 0.10, 0.10), material=style["sash"],
            coll_name=coll_name, parent=root, tile=0.5)
    lib.box(name + "_SashEndB", (0.05, 0.025, 0.35), (0.17, 0.125, 0.82), rot=(0, 0.18, -0.06), material=style["sash"],
            coll_name=coll_name, parent=root, tile=0.5)
    # collar
    collar = lib.torus(name + "_Collar", 0.085, 0.020, (0, 0, 1.465), rot=(0.12, 0, 0), material=style.get("collar", "fabric_cream"),
                       coll_name=coll_name, parent=root, major_seg=18, minor_seg=5, tile=0.35)
    collar.scale = (1.0, 0.72, 1.0)
    # front lapel (crossed collar) for long robes & tunics
    lib.box(name + "_LapelA", (0.045, 0.018, 0.31), (-0.055, 0.153, 1.30), rot=(0.12, 0.38, 0.0), material=style.get("collar", "fabric_cream"),
            coll_name=coll_name, parent=root, tile=0.4)
    lib.box(name + "_LapelB", (0.045, 0.018, 0.27), (0.055, 0.158, 1.335), rot=(0.12, -0.36, 0.0), material=style.get("collar", "fabric_cream"),
            coll_name=coll_name, parent=root, tile=0.4)
    # ---- legs & feet -------------------------------------------------------
    if legs_visible:
        for sx in (-1, 1):
            lib.cylinder_between(f"{name}_Thigh{sx}", (sx * 0.085, 0, 0.88), (sx * 0.092, 0.015, 0.48), 0.083, 0.068,
                                 lower, coll_name, parent=root, segments=12, tile=0.8)
            lib.cylinder_between(f"{name}_Shin{sx}", (sx * 0.092, 0.015, 0.48), (sx * 0.09, 0.0, 0.09), 0.068, 0.052,
                                 lower, coll_name, parent=root, segments=12, tile=0.8)
            lib.sphere(f"{name}_Knee{sx}", 0.07, (sx * 0.092, 0.015, 0.48), material=lower, coll_name=coll_name, parent=root,
                       segments=10, rings=7, tile=0.6)
            lib.sphere(f"{name}_Foot{sx}", 1.0, (sx * 0.09, 0.045, 0.045), scale=(0.068, 0.13, 0.05), material="fabric_black",
                       coll_name=coll_name, parent=root, segments=12, rings=8, tile=0.4)
    else:
        for sx in (-1, 1):
            lib.sphere(f"{name}_Foot{sx}", 1.0, (sx * 0.085, 0.045, 0.045), scale=(0.065, 0.125, 0.05), material="fabric_black",
                       coll_name=coll_name, parent=root, segments=12, rings=8, tile=0.4)
    # ---- head --------------------------------------------------------------
    _head(root, name, coll_name, style, rng, detail)

    # ---- arms --------------------------------------------------------------
    L1, L2 = 0.29, 0.265
    shoulders = {"R": Vector((0.222, 0.0, 1.36)), "L": Vector((-0.222, 0.0, 1.36))}
    default_hands = {"R": Vector((0.262, 0.065, 0.93)), "L": Vector((-0.262, 0.065, 0.93))}
    hands = dict(default_hands)
    hints = {"R": Vector((0.9, -0.5, -0.25)), "L": Vector((-0.9, -0.5, -0.25))}
    # pose presets (hand targets in character-local coordinates)
    if pose == "pole":
        hands = {"R": Vector((0.33, 0.10, 1.42)), "L": Vector((-0.33, 0.10, 1.42))}
        hints = {"R": Vector((1.0, 0.1, -0.1)), "L": Vector((-1.0, 0.1, -0.1))}
    elif pose == "crate":
        hands = {"R": Vector((0.34, 0.16, 1.57)), "L": Vector((-0.25, 0.08, 1.03))}
        hints = {"R": Vector((1.0, 0.16, 0.2)), "L": Vector((-0.9, -0.5, -0.25))}
    elif pose == "gesture":
        hands["R"] = Vector((0.30, 0.38, 1.24))
        hints["R"] = Vector((0.75, -0.2, -0.5))
    elif pose == "point":
        hands["R"] = Vector((0.28, 0.46, 1.45))
        hints["R"] = Vector((0.7, -0.1, -0.3))
    elif pose == "behind_back":
        hands = {"R": Vector((0.14, -0.14, 1.04)), "L": Vector((-0.14, -0.14, 1.04))}
        hints = {"R": Vector((1.0, -0.4, 0.0)), "L": Vector((-1.0, -0.4, 0.0))}
    elif pose == "pull":
        hands["R"] = Vector((0.24, 0.37, 1.23))
        hands["L"] = Vector((-0.05, 0.42, 1.31))
        hints = {"R": Vector((0.8, -0.3, -0.4)), "L": Vector((-0.8, -0.2, -0.3))}
    elif pose == "basket":
        hands["R"] = Vector((0.32, 0.11, 0.93))
        hints["R"] = Vector((0.9, -0.4, -0.2))
    elif pose == "spear":
        hands["R"] = Vector((0.35, 0.12, 1.24))
        hints["R"] = Vector((0.9, -0.5, -0.2))
    elif pose == "scroll":
        hands["R"] = Vector((0.23, 0.30, 1.22))
        hints["R"] = Vector((0.8, -0.4, -0.3))
    elif pose == "bowl":
        hands["R"] = Vector((0.24, 0.30, 1.18))
        hands["L"] = Vector((-0.10, 0.33, 1.16))
        hints = {"R": Vector((0.8, -0.3, -0.4)), "L": Vector((-0.8, -0.3, -0.4))}
    elif pose == "wide":
        hands = {"R": Vector((0.42, 0.05, 1.05)), "L": Vector((-0.42, 0.05, 1.05))}
        hints = {"R": Vector((1.0, -0.2, -0.2)), "L": Vector((-1.0, -0.2, -0.2))}
    # materials & radii
    if wide:
        up_mat, fore_mat = top, top
        r_up, r_fore, r_end = 0.092, 0.10, 0.126
        wide_flag = True
    elif slen == "short":
        up_mat, fore_mat = top, skin
        r_up, r_fore, r_end = 0.078, 0.056, 0.043
        wide_flag = False
    else:
        up_mat, fore_mat = top, top
        r_up, r_fore, r_end = 0.078, 0.062, 0.058
        wide_flag = False
    for sd in ("R", "L"):
        _arm(root, f"{name}_Arm{sd}", coll_name, shoulders[sd], hands[sd], L1, L2, hints[sd], up_mat, fore_mat, skin,
             r_up, r_fore, r_end, wide=wide_flag, detail=detail)
        # a cuff/trim at the shoulder seam for long/wide sleeves
        if slen != "short":
            lib.torus(f"{name}_ArmTrim{sd}", r_up * 0.97, 0.018, tuple(shoulders[sd] + Vector((0, 0, -0.03))),
                      material=style.get("collar", "fabric_cream"), coll_name=coll_name, parent=root, major_seg=16,
                      minor_seg=5, tile=0.4)

    # ---- accessories -------------------------------------------------------
    for acc in accessories:
        if acc == "pole":
            pz = 1.47
            lib.cylinder(name + "_CarryPole", 0.038, 2.45, (0, -0.03, pz), rot=(0, math.pi / 2, 0), material="wood_teak",
                         coll_name=coll_name, parent=root, segments=10, tile=1.2)
            for sx in (-1, 1):
                bx, by = sx * 1.06, -0.03
                # ropes from pole to basket rim
                for dy in (-0.18, 0.18):
                    lib.curve_tube(f"{name}_PoleRope{sx}_{dy}", [(bx, by, pz), (bx, by + dy * 0.3, 0.96), (bx, by + dy, 0.63)],
                                   0.015, "rope", coll_name, parent=root, bevel_res=1)
                # basket loaded with goods
                pf.basket(f"{name}_PoleBasket{sx}", (bx, by, 0.30), radius=0.34, height=0.36,
                          content="porcelain" if sx > 0 else "grain", content_material="dough" if sx < 0 else None,
                          parent=root, coll_name=coll_name, seed=seed + sx + 5, handles=False)
                lib.torus(f"{name}_PoleBasketRing{sx}", 0.34, 0.022, (bx, by, 0.63), material="bamboo_dark",
                          coll_name=coll_name, parent=root, major_seg=18, minor_seg=5, tile=0.4)
            # shoulder pad / yoke across nape
            lib.box(name + "_Yoke", (0.30, 0.16, 0.07), (0, 0.05, 1.44), material="fabric_ochre", coll_name=coll_name,
                    parent=root, tile=0.5, bevel=0.025 if lib.LOD == "hero" else 0.0)
        elif acc == "crate":
            pf.crate(name + "_ShoulderCrate", (0.88, 0.62, 0.56), (0.26, 0.0, 1.425), rot=(0, 0, 0.12), label="ci",
                     parent=root, coll_name=coll_name, detailed=False, seed=seed + 9)
            lib.box(name + "_ShoulderPad", (0.30, 0.22, 0.06), (0.20, 0.0, 1.415), material=style["sash"], coll_name=coll_name,
                    parent=root, tile=0.5)
        elif acc == "spear":
            lib.cylinder(name + "_SpearShaft", 0.024, 3.15, (0.36, 0.12, 1.55), material="wood_teak", coll_name=coll_name,
                         parent=root, segments=8, tile=1.4)
            lib.cylinder_between(name + "_SpearBlade", (0.36, 0.12, 3.10), (0.36, 0.12, 3.47), 0.06, 0.004, "iron", coll_name,
                                 parent=root, segments=8, tile=0.6)
            lib.torus(name + "_SpearGuard", 0.06, 0.02, (0.36, 0.12, 3.08), material="brass", coll_name=coll_name, parent=root,
                      major_seg=12, minor_seg=5, tile=0.4)
            lib.curve_tube(name + "_SpearTassel", [(0.36, 0.12, 3.02), (0.30, 0.18, 2.82), (0.26, 0.20, 2.66)], 0.028,
                           "fabric_red", coll_name, parent=root, bevel_res=1)
            lib.curve_tube(name + "_SpearTasselB", [(0.36, 0.12, 3.02), (0.42, 0.18, 2.82), (0.44, 0.19, 2.68)], 0.026,
                           "fabric_red", coll_name, parent=root, bevel_res=1)
        elif acc == "hand_basket":
            pf.basket(name + "_HandBasket", (0.34, 0.11, 0.55), radius=0.225, height=0.25, content="fruit",
                      parent=root, coll_name=coll_name, seed=seed + 14, handles=True)
            lib.curve_tube(name + "_HandBasketHandle", [(0.34, 0.11, 0.80), (0.34, 0.11, 0.93), (0.34, 0.11, 0.80)], 0.022,
                           "rope", coll_name, parent=root, bevel_res=1)
        elif acc == "scroll":
            lib.cylinder(name + "_Scroll", 0.032, 0.34, (0.25, 0.38, 1.255), rot=(math.pi / 2, 0, 0.35), material="paper",
                         coll_name=coll_name, parent=root, segments=10, tile=0.4)
            lib.torus(name + "_ScrollTie", 0.036, 0.010, (0.25, 0.38, 1.255), rot=(math.pi / 2, 0, 0.35), material="fabric_red",
                      coll_name=coll_name, parent=root, major_seg=12, minor_seg=4, tile=0.3)
        elif acc == "sack":
            pf.sack(name + "_BackSack", (0, 0.16, 0.98), scale=0.92, rot=(0.22, 0, 0), parent=root, coll_name=coll_name,
                    seed=seed + 17)
            lib.curve_tube(name + "_SackStrapA", [(-0.11, 0.04, 1.42), (-0.16, 0.14, 1.15), (-0.12, 0.22, 0.94)], 0.028,
                           "rope", coll_name, parent=root, bevel_res=1)
            lib.curve_tube(name + "_SackStrapB", [(0.11, 0.04, 1.42), (0.16, 0.14, 1.15), (0.12, 0.22, 0.94)], 0.028,
                           "rope", coll_name, parent=root, bevel_res=1)
        elif acc == "fan":
            # a folding fan held forward in the right hand
            hx, hy, hz = hands["R"] if "R" in hands else (0.25, 0.3, 1.2)
            lib.cylinder(name + "_FanHandle", 0.016, 0.34, (hx + 0.05, hy + 0.16, hz + 0.10), rot=(1.15, 0, 0.3), material="wood_teak",
                         coll_name=coll_name, parent=root, segments=8, tile=0.4)
            lib.box(name + "_FanLeaf", (0.34, 0.016, 0.26), (hx + 0.06, hy + 0.24, hz + 0.23), rot=(1.0, 0, 0.35), material="paper",
                    coll_name=coll_name, parent=root, tile=0.4)
        elif acc == "lantern_staff":
            lib.cylinder(name + "_StaffPole", 0.028, 2.1, (0.37, 0.12, 1.12), material="bamboo_dark", coll_name=coll_name,
                         parent=root, segments=8, tile=1.0)
            lib.curve_tube(name + "_StaffArm", [(0.37, 0.12, 2.15), (0.48, 0.12, 2.32), (0.62, 0.12, 2.30)], 0.024,
                           "bamboo_dark", coll_name, parent=root, bevel_res=1)
            pf.make_lantern(name + "_StaffLantern", (0.62, 0.12, 2.28), scale=0.7, color="lantern_red", parent=root,
                            coll_name=coll_name, hang=0.25, tassel=True)
        elif acc == "bowl":
            prof = [(0.06, 0.0), (0.085, 0.018), (0.115, 0.065), (0.135, 0.125), (0.14, 0.14), (0.13, 0.145)]
            lib.lathe(name + "_HeldBowl", prof, (0.07, 0.35, 1.205), material="white_porcelain", coll_name=coll_name,
                      parent=root, segments=16, u_scale=1.0, v_scale=1.0, smooth=True, cap_bottom=True)
            lib.sphere(name + "_BowlFood", 1.0, (0.07, 0.35, 1.34), scale=(0.105, 0.105, 0.03), material="dough",
                       coll_name=coll_name, parent=root, segments=14, rings=6, tile=0.4)
    return root


# ---------------------------------------------------------------------------
# Cast styling presets
# ---------------------------------------------------------------------------
def style_porter(seed, top=None, lower=None):
    rng = random.Random(seed)
    return {
        "skin": rng.choice(["skin_2", "skin_2", "skin_3"]),
        "top": top or rng.choice(["burlap", "fabric_cream", "fabric_ochre", "fabric_teal"]),
        "lower": lower or rng.choice(["fabric_indigo", "fabric_black", "dull_brown", "fabric_teal"]),
        "sash": rng.choice(["fabric_ochre", "fabric_red", "fabric_black"]),
        "hat": rng.choice(["straw", "straw", "scarf", "topknot"]),
        "hat_mat": rng.choice(["straw", "straw", "fabric_indigo", "fabric_cream", "fabric_black"]),
        "robe": "tunic", "sleeve_len": "short", "wide": False, "collar": "burlap", "beard": rng.random() < 0.15,
    }


def style_sailor(seed):
    rng = random.Random(seed)
    return {
        "skin": rng.choice(["skin_2", "skin_3", "skin_2"]),
        "top": rng.choice(["fabric_cream", "fabric_teal", "burlap", "fabric_indigo"]),
        "lower": rng.choice(["fabric_black", "dull_brown", "fabric_indigo"]),
        "sash": rng.choice(["fabric_red", "fabric_ochre", "fabric_black"]),
        "hat": rng.choice(["scarf", "straw", "topknot", "none"]),
        "hat_mat": rng.choice(["fabric_red", "fabric_cream", "fabric_indigo", "fabric_teal"]),
        "robe": "tunic", "sleeve_len": "short", "wide": False, "collar": "burlap", "beard": rng.random() < 0.25,
    }


def style_merchant_cn(seed, rich=False):
    rng = random.Random(seed)
    return {
        "skin": rng.choice(["skin_1", "skin_1", "skin_2"]),
        "top": rng.choice(["fabric_teal", "fabric_indigo", "fabric_cream", "fabric_red", "fabric_ochre", "fabric_black"]),
        "lower": "fabric_black", "sash": rng.choice(["silk_gold", "fabric_ochre", "fabric_red", "fabric_teal"]),
        "hat": rng.choice(["futou", "futou", "topknot", "cap"]),
        "hat_mat": "fabric_black",
        "robe": "long", "sleeve_len": "long", "wide": True if rng.random() < 0.7 or rich else False,
        "collar": rng.choice(["fabric_cream", "fabric_ochre", "fabric_red"]),
        "beard": rng.random() < 0.35, "beard_mat": rng.choice(["hair_black", "dull_white", "dull_white"]),
    }


def style_official(seed):
    rng = random.Random(seed)
    return {
        "skin": "skin_1", "top": rng.choice(["fabric_red", "fabric_cream", "fabric_teal"]),
        "lower": "fabric_black", "sash": "silk_gold", "hat": "futou", "hat_mat": "fabric_black",
        "robe": "long", "sleeve_len": "long", "wide": True, "collar": "fabric_cream",
        "beard": True, "beard_mat": "hair_black",
    }


def style_foreign(seed, rich=True):
    rng = random.Random(seed)
    return {
        "skin": rng.choice(["skin_2", "skin_3", "skin_2"]),
        "top": rng.choice(["fabric_cream", "white_lacquer", "fabric_ochre", "fabric_teal", "fabric_red"]),
        "lower": "fabric_cream", "sash": rng.choice(["silk_gold", "fabric_ochre", "fabric_red", "fabric_teal"]),
        "hat": "turban", "hat_mat": rng.choice(["fabric_cream", "white_lacquer", "fabric_ochre", "fabric_red", "fabric_indigo"]),
        "robe": "long", "sleeve_len": "long", "wide": True, "collar": "silk_gold",
        "beard": True, "beard_mat": "hair_black",
    }


def style_woman(seed):
    rng = random.Random(seed)
    return {
        "skin": rng.choice(["skin_1", "skin_1", "skin_2"]),
        "top": rng.choice(["fabric_teal", "fabric_cream", "fabric_red", "fabric_ochre", "fabric_indigo"]),
        "lower": "fabric_cream", "sash": rng.choice(["fabric_red", "fabric_ochre", "silk_green", "silk_gold"]),
        "hat": "scarf", "hat_mat": rng.choice(["fabric_cream", "fabric_indigo", "fabric_ochre", "fabric_red", "fabric_teal"]),
        "robe": "long", "sleeve_len": "long", "wide": False, "collar": "fabric_cream", "beard": False,
    }


def style_vendor(seed, food=False):
    rng = random.Random(seed)
    return {
        "skin": rng.choice(["skin_1", "skin_2", "skin_2"]),
        "top": rng.choice(["fabric_cream", "fabric_ochre", "fabric_teal", "fabric_indigo"]),
        "lower": rng.choice(["fabric_black", "dull_brown", "fabric_indigo"]),
        "sash": rng.choice(["fabric_cream", "fabric_red", "fabric_ochre"]),
        "hat": rng.choice(["scarf", "cap", "topknot", "futou", "straw"]),
        "hat_mat": rng.choice(["fabric_cream", "fabric_indigo", "fabric_black", "fabric_red"]),
        "robe": "tunic" if food else rng.choice(["long", "tunic"]),
        "sleeve_len": "short" if food else rng.choice(["long", "short"]),
        "wide": rng.random() < 0.3, "collar": "fabric_cream", "beard": rng.random() < 0.2,
    }


def style_guard(seed):
    return {
        "skin": "skin_2", "top": "fabric_red", "lower": "fabric_black", "sash": "fabric_black",
        "hat": "helmet", "robe": "tunic", "sleeve_len": "long", "wide": False, "collar": "fabric_black",
        "beard": False,
    }


def style_captain(seed):
    return {
        "skin": "skin_1", "top": "fabric_red", "lower": "fabric_black", "sash": "silk_gold",
        "hat": "futou", "robe": "long", "sleeve_len": "long", "wide": True, "collar": "fabric_ochre",
        "beard": True, "beard_mat": "hair_black",
    }


# ---------------------------------------------------------------------------
# Main cast placement
# ---------------------------------------------------------------------------
def build_people():
    G = 2.62  # standing surface height on the quay (paving 2.6 + tiny offset)
    # ---- dock workers & porters on the wharf/waterfront ---------------------
    make_person("Porter_WharfA", (-6.4, -12.6, 2.62), heading_deg=172, style=style_porter(1), pose="pole",
                accessories=("pole",), seed=8401)
    make_person("Porter_WharfB", (-9.8, -21.6, 2.62), heading_deg=76, style=style_porter(2), pose="crate",
                accessories=("crate",), seed=8402)
    make_person("Porter_QuayA", (22.0, 6.2, G), heading_deg=168, style=style_porter(3), pose="pole",
                accessories=("pole",), seed=8403, height=1.72)
    make_person("Porter_QuayB", (-27.2, 7.6, G), heading_deg=25, style=style_porter(4), pose="crate",
                accessories=("crate",), seed=8404, height=1.70)
    make_person("Porter_QuayC", (48.8, 7.4, G), heading_deg=186, style=style_porter(5), pose="pole",
                accessories=("pole",), seed=8405)
    make_person("Docker_EastPier", (55.0, -6.2, G), heading_deg=95, style=style_porter(6), pose="crate",
                accessories=("crate",), seed=8406)
    make_person("Docker_WharfC", (10.8, -15.0, 2.62), heading_deg=250, style=style_sailor(7), pose="pull",
                accessories=("sack",), seed=8407)
    make_person("Docker_WharfD", (-3.2, -24.4, 2.62), heading_deg=300, style=style_porter(8), pose="stand",
                seed=8408)
    make_person("Docker_Gangway", (7.9, -27.0, 2.98), heading_deg=258, style=style_sailor(9), pose="gesture",
                accessories=("scroll",), seed=8409)
    # ---- 市舶司 officials, foreign merchants, guards ------------------------
    make_person("Shibosi_Official", (-39.3, 7.2, G), heading_deg=22, style=style_official(10), pose="gesture",
                accessories=("scroll",), seed=8410, height=1.72)
    make_person("Shibosi_ForeignMerchant", (-36.2, 6.6, G), heading_deg=196, style=style_foreign(11),
                pose="gesture", accessories=("fan",), seed=8411, height=1.76)
    make_person("Shibosi_Scribe", (-27.0, 8.0, G), heading_deg=290, style=style_merchant_cn(12), pose="scroll",
                accessories=("scroll",), seed=8412)
    make_person("Shibosi_GuardA", (-41.0, 9.4, G), heading_deg=265, style=style_guard(13), pose="spear",
                accessories=("spear",), seed=8413, height=1.76)
    make_person("Shibosi_GuardB", (-35.4, 9.4, G), heading_deg=265, style=style_guard(14), pose="spear",
                accessories=("spear",), seed=8414, height=1.74)
    make_person("Gate_GuardA", (8.6, 84.2, G), heading_deg=270, style=style_guard(15), pose="spear",
                accessories=("spear",), seed=8415, height=1.76)
    make_person("Gate_GuardB", (15.8, 84.2, G), heading_deg=270, style=style_guard(16), pose="spear",
                accessories=("spear",), seed=8416, height=1.74)
    # ---- shoppers browsing the shop displays -------------------------------
    make_person("Shopper_WomanA", (-73.0, 7.0, G), heading_deg=85, style=style_woman(21), pose="basket",
                accessories=("hand_basket",), seed=8421, height=1.60)
    make_person("Shopper_ManA", (30.6, 7.5, G), heading_deg=92, style=style_merchant_cn(22), pose="stand",
                seed=8422)
    make_person("Shopper_ForeignA", (41.6, 7.0, G), heading_deg=84, style=style_foreign(23), pose="gesture",
                accessories=("fan",), seed=8423, height=1.78)
    make_person("Shopper_WomanB", (63.6, 7.2, G), heading_deg=78, style=style_woman(24), pose="basket",
                accessories=("hand_basket",), seed=8424, height=1.58)
    make_person("Shopper_ManB", (86.2, 7.0, G), heading_deg=88, style=style_merchant_cn(25), pose="scroll",
                accessories=("scroll",), seed=8425)
    make_person("Shopper_ForeignB", (-18.0, 7.7, G), heading_deg=72, style=style_foreign(26), pose="gesture",
                accessories=("fan",), seed=8426, height=1.77)
    make_person("Shopper_ManC", (-8.3, 7.3, G), heading_deg=94, style=style_vendor(27), pose="stand", seed=8427)
    make_person("Shopper_ManD", (50.6, 7.1, G), heading_deg=86, style=style_merchant_cn(28), pose="stand", seed=8428)
    make_person("Shopper_ManE", (107.8, 7.2, G), heading_deg=80, style=style_vendor(29), pose="basket",
                accessories=("hand_basket",), seed=8429)
    make_person("Shopper_ManF", (-10.2, 7.8, G), heading_deg=100, style=style_vendor(30), pose="stand", seed=8430)
    # ---- market stall vendors and customers --------------------------------
    vendors = [
        ("Vendor_FoodWest", (-44.5, 6.2, 2.62), 270, style_vendor(41, food=True), "bowl", ("bowl",), 43),
        ("Vendor_FruitWest", (-66.5, 6.5, 2.62), 270, style_woman(42), "stand", ("hand_basket",), 44),
        ("Vendor_Fish", (35.2, 6.5, 2.62), 270, style_vendor(43, food=True), "bowl", ("bowl",), 45),
        ("Vendor_Porcelain", (43.8, 6.1, 2.62), 270, style_vendor(44), "gesture", (), 46),
        ("Vendor_Spice", (73.8, 6.5, 2.62), 270, style_vendor(45), "gesture", (), 47),
        ("Vendor_Tea", (98.5, 6.1, 2.62), 270, style_vendor(46), "bowl", ("bowl",), 48),
        ("Vendor_Baskets", (-22.0, 6.3, 2.62), 270, style_vendor(47), "gesture", (), 49),
        ("Vendor_Fan", (17.8, 5.3, 2.62), 270, style_foreign(48), "gesture", ("fan",), 50),
        ("Vendor_FoodEast", (82.0, 4.2, 2.62), 270, style_vendor(49, food=False), "bowl", ("bowl",), 51),
        ("Vendor_StreetFood", (6.0, 25.2, 2.62), 270, style_vendor(50, food=True), "bowl", ("bowl",), 52),
        ("Vendor_StreetTea", (17.2, 31.7, 2.62), 270, style_vendor(51), "gesture", (), 53),
        ("Vendor_StreetFruit", (6.5, 52.7, 2.62), 270, style_woman(52), "stand", (), 54),
    ]
    for name, loc, hd, st, pose, acc, seed in vendors:
        make_person(name, loc, heading_deg=hd, style=st, pose=pose, accessories=acc, seed=8440 + seed)
    customers = [
        ("Customer_FoodWestA", (-45.6, 3.1, 2.62), 85, style_porter(61), "stand", (), 61),
        ("Customer_FoodWestB", (-43.4, 3.0, 2.62), 95, style_merchant_cn(62), "stand", (), 62),
        ("Customer_FishA", (34.0, 3.8, 2.62), 80, style_woman(63), "basket", ("hand_basket",), 63),
        ("Customer_FishB", (36.5, 3.6, 2.62), 100, style_sailor(64), "stand", (), 64),
        ("Customer_TeaA", (97.2, 3.1, 2.62), 70, style_merchant_cn(65), "scroll", ("scroll",), 65),
        ("Customer_SpiceA", (73.0, 3.5, 2.62), 95, style_woman(66), "basket", ("hand_basket",), 66),
        ("Customer_FanA", (17.4, 2.6, 2.62), 80, style_foreign(67), "gesture", (), 67),
        ("Customer_StreetFoodA", (5.2, 22.4, 2.62), 75, style_vendor(68), "stand", (), 68),
        ("Customer_StreetTeaA", (18.4, 29.0, 2.62), 110, style_merchant_cn(69), "stand", (), 69),
    ]
    for name, loc, hd, st, pose, acc, seed in customers:
        make_person(name, loc, heading_deg=hd, style=st, pose=pose, accessories=acc, seed=8460 + seed)
    # ---- strollers along the central street --------------------------------
    street_people = [
        ("Walker_StreetA", (3.8, 18.0, G), 42, style_merchant_cn(71), "scroll", ("scroll",), 71),
        ("Walker_StreetB", (19.2, 22.0, G), 205, style_woman(72), "basket", ("hand_basket",), 72),
        ("Walker_StreetC", (4.6, 37.5, G), 72, style_foreign(73), "gesture", (), 73),
        ("Walker_StreetD", (19.0, 42.0, G), 250, style_porter(74), "pole", ("pole",), 74),
        ("Walker_StreetE", (4.2, 59.0, G), 50, style_official(75), "behind_back", (), 75),
        ("Walker_StreetF", (18.0, 63.5, G), 210, style_merchant_cn(76), "stand", (), 76),
        ("Walker_StreetG", (8.4, 72.0, G), 95, style_vendor(77), "basket", ("hand_basket",), 77),
        ("Walker_StreetH", (15.6, 77.5, G), 290, style_porter(78), "crate", ("crate",), 78),
    ]
    for name, loc, hd, st, pose, acc, seed in street_people:
        make_person(name, loc, heading_deg=hd, style=st, pose=pose, accessories=acc, seed=8480 + seed)
    # ---- watching the junk from the wharf ----------------------------------
    make_person("Watcher_WharfA", (1.4, -26.2, 2.62), heading_deg=255, style=style_merchant_cn(81), pose="behind_back",
                seed=8501)
    make_person("Watcher_WharfB", (-13.2, -25.6, 2.62), heading_deg=235, style=style_foreign(82), pose="gesture",
                accessories=("fan",), seed=8502, height=1.76)
    make_person("Watcher_WharfC", (12.6, -24.8, 2.62), heading_deg=260, style=style_woman(83), pose="basket",
                accessories=("hand_basket",), seed=8503, height=1.6)
    make_person("Docker_WharfE", (-17.8, -15.4, 2.62), heading_deg=130, style=style_sailor(84), pose="pull",
                seed=8504)
    make_person("Docker_WharfF", (-1.5, -11.0, 2.62), heading_deg=310, style=style_porter(85), pose="crate",
                accessories=("sack",), seed=8505)
    # ---- crew and passengers on the hero junk ------------------------------
    try:
        import build_ships
        shape = build_ships.JunkShape(L=44.0, B=12.8)
        ship_root = bpy.data.objects.get("MainJunk_ROOT")
    except Exception as e:
        shape = None
        ship_root = None
        print("[people] no ship for crew:", e)
    if ship_root is not None:
        def ship_z(x, y):
            return shape.deck_z(x, y) + 0.02
        crew = [
            ("Crew_Captain", (-15.3, 1.9, 7.29), 265, style_captain(91), "behind_back", (), 91, 1.75),
            ("Crew_Merchant", (2.4, -2.0, ship_z(2.4, -2.0)), 205, style_foreign(92), "gesture", ("fan",), 92, 1.77),
            ("Crew_SailorA", (5.1, 1.9, ship_z(5.1, 1.9)), 260, style_sailor(93), "pull", (), 93, 1.7),
            ("Crew_SailorB", (15.8, 1.2, ship_z(15.8, 1.2)), 315, style_sailor(94), "pull", (), 94, 1.71),
            ("Crew_SailorC", (18.6, -0.6, ship_z(18.6, -0.6)), 350, style_sailor(95), "point", (), 95, 1.69),
            ("Crew_Officer", (-1.6, 2.4, ship_z(-1.6, 2.4)), 230, style_merchant_cn(96), "behind_back", ("scroll",), 96, 1.73),
            ("Crew_SailorD", (-19.2, -1.7, 7.29), 283, style_sailor(97), "pull", (), 97, 1.68),
        ]
        for name, loc, hd, st, pose, acc, seed, h in crew:
            make_person(name, loc, heading_deg=hd, style=st, pose=pose, accessories=acc, seed=8520 + seed,
                        height=h, parent=ship_root, coll_name="PEOPLE")
    # crew on the east-pier junk
    try:
        eroot = bpy.data.objects.get("Junk_EastPier_ROOT")
        if eroot is not None and lib.LOD == "hero":
            eshape = build_ships.JunkShape(L=26.0, B=7.2, freeboard=4.0 * 7.2 / 12.8, bow_rise=2.9 * 7.2 / 12.8,
                                           stern_rise=3.3 * 7.2 / 12.8, draft=3.15 * 7.2 / 12.8,
                                           bow_keel=4.5 * 7.2 / 12.8, stern_keel=1.9 * 7.2 / 12.8, bulwark_h=0.72)
            for k, (x, y, hd, st, pose, acc) in enumerate([
                (1.0, 1.3, 280, style_sailor(101), "pull", ()),
                (4.8, -1.2, 180, style_merchant_cn(102), "stand", ()),
                (-0.6, -1.4, 330, style_porter(103), "crate", ("crate",)),
            ]):
                z = eshape.deck_z(x, y) + 0.02
                make_person(f"EastPierJunk_Crew{k}", (x, y, z), heading_deg=hd, style=st, pose=pose, accessories=acc,
                            seed=8560 + k, parent=eroot, coll_name="PEOPLE")
    except Exception as e:
        print("[people] east pier crew skipped:", e)
    # a few lantern-staff walkers after dusk
    make_person("LanternWalker_Quay", (-34.0, 5.4, G), heading_deg=15, style=style_vendor(111), pose="spear",
                accessories=("lantern_staff",), seed=8580)
    make_person("LanternWalker_Street", (14.8, 34.5, G), heading_deg=255, style=style_vendor(112), pose="spear",
                accessories=("lantern_staff",), seed=8581)
