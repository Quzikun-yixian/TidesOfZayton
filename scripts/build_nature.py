"""Banyans, flame trees, potted plants, hillside forest, gulls and shore greenery."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

import harbor_lib as lib
import prop_factory as pf


def _random_basis(rng, outward=None, tilt=0.5):
    """Random tangent vectors (u,v) for a leaf card."""
    if outward is None:
        n = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
    else:
        n = Vector(outward)
    if n.length < 1e-5:
        n = Vector((0, 0, 1))
    n.normalize()
    # jitter the card normal around the outward direction
    n = (n + Vector((rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), rng.uniform(-tilt * 0.6, tilt * 0.6)))).normalized()
    a = n.cross(Vector((0, 0, 1)))
    if a.length < 0.1:
        a = n.cross(Vector((0, 1, 0)))
    a.normalize()
    b = n.cross(a).normalized()
    ang = rng.uniform(0, math.tau)
    u = (a * math.cos(ang) + b * math.sin(ang)).normalized()
    v = n.cross(u).normalized()
    return u, v


def cards_mesh(name, cards, material, coll_name, parent=None, double=True):
    """cards = list of (center, u_halfvec, v_halfvec).  Returns one mesh object."""
    verts = []
    faces = []
    uvs = []
    for c, u, v in cards:
        c = Vector(c)
        u = Vector(u)
        v = Vector(v)
        base = len(verts)
        verts += [tuple(c - u - v), tuple(c + u - v), tuple(c + u + v), tuple(c - u + v)]
        uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]
        faces.append((base, base + 1, base + 2, base + 3))
        if double:
            verts += [tuple(c + u - v), tuple(c - u - v), tuple(c - u + v), tuple(c + u + v)]
            uvs += [(1, 0), (0, 0), (0, 1), (1, 1)]
            faces.append((base + 4, base + 5, base + 6, base + 7))
    return lib.mesh_obj(name, verts, faces, material, coll_name, parent=parent, smooth=False, uv=uvs, recalc=False)


def broadleaf_tree(name, loc, scale=1.0, seed=0, leaf_mat="leaf_banyan", leaf_mat2=None, height=9.5,
                   spread=7.0, trunk_r=0.55, roots=True, aerial_roots=8, card_size=(1.5, 2.2),
                   cards_per_lobe=16, lobes=7, coll="NATURE_Trees", parent=None, quality=1.0,
                   trunk_lean=0.28, canopy_low=0.58, branch_r=0.26, drop_branches=False):
    rng = random.Random(seed)
    root = lib.empty(name + "_ROOT", loc, coll_name=coll, parent=parent)
    H = height * scale
    R = spread * scale
    lean_x = rng.uniform(-trunk_lean, trunk_lean) * R
    lean_y = rng.uniform(-trunk_lean, trunk_lean) * R
    # trunk in two sections with a kink
    tz = H * 0.48
    mid = (lean_x * 0.35, lean_y * 0.35, tz * 0.6)
    top = (lean_x * 0.75, lean_y * 0.75, tz * 1.15)
    lib.cylinder_between(name + "_TrunkLow", (0, 0, 0), mid, trunk_r * 1.55 * scale, trunk_r * 1.12 * scale,
                         "bark", coll, parent=root, segments=14, tile=1.6)
    lib.cylinder_between(name + "_TrunkHigh", mid, top, trunk_r * 1.15 * scale, trunk_r * 0.78 * scale,
                         "bark", coll, parent=root, segments=14, tile=1.6)
    # buttress roots
    if roots:
        for k in range(5):
            a = math.tau * k / 5 + rng.uniform(-0.3, 0.3)
            base_r = trunk_r * 1.25 * scale
            p0 = (math.cos(a) * base_r * 0.5, math.sin(a) * base_r * 0.5, 1.0 * scale)
            p1 = (math.cos(a) * trunk_r * 2.0 * scale, math.sin(a) * trunk_r * 2.0 * scale, 0.55 * scale)
            p2 = (math.cos(a) * trunk_r * 3.0 * scale, math.sin(a) * trunk_r * 3.0 * scale, 0.02)
            lib.curve_tube(f"{name}_Root{k}", [p0, p1, p2], 0.30 * scale * (1.0 - k * 0.05), "bark", coll,
                           parent=root, bevel_res=2 if lib.LOD == "hero" else 1)
    # main branches / canopy lobes
    cards = []
    lobe_centers = []
    for k in range(lobes):
        a = math.tau * k / lobes + rng.uniform(-0.4, 0.4)
        if k == lobes - 1:
            # central crown
            cx, cy = rng.uniform(-0.2, 0.2) * R, rng.uniform(-0.2, 0.2) * R
            cz = H * (canopy_low + 0.30)
            rx, ry, rz = R * 0.55, R * 0.52, H * 0.18
        else:
            rr = R * rng.uniform(0.38, 0.62)
            cx, cy = lean_x * 0.7 + math.cos(a) * rr, lean_y * 0.7 + math.sin(a) * rr
            cz = H * rng.uniform(canopy_low + 0.03, canopy_low + 0.22)
            rx, ry, rz = R * rng.uniform(0.28, 0.38), R * rng.uniform(0.27, 0.36), H * rng.uniform(0.12, 0.17)
        lobe_centers.append((cx, cy, cz, rx, ry, rz))
        # branch from the trunk top to the lobe
        start = (top[0] if k != lobes - 1 else top[0], top[1], top[2])
        end = (cx, cy, cz - rz * 0.55)
        bend = ((start[0] + end[0]) * 0.5 + rng.uniform(-0.4, 0.4) * R * 0.2,
                (start[1] + end[1]) * 0.5 + rng.uniform(-0.4, 0.4) * R * 0.2,
                (start[2] + end[2]) * 0.5 + H * 0.06)
        lib.curve_tube(f"{name}_Branch{k}", [start, bend, end], branch_r * scale * (1.0 - 0.07 * k), "bark", coll,
                       parent=root, bevel_res=2 if lib.LOD == "hero" else 1)
        # sub-branches
        if lib.LOD == "hero":
            for j in range(2):
                a2 = rng.uniform(0, math.tau)
                sp = (end[0] + math.cos(a2) * rx * 0.5, end[1] + math.sin(a2) * ry * 0.5, end[2] + rz * 0.5)
                ep = (cx + math.cos(a2) * rx * 0.85, cy + math.sin(a2) * ry * 0.85, cz + rng.uniform(-0.2, 0.4) * rz)
                lib.curve_tube(f"{name}_Twig{k}_{j}", [end, sp, ep], branch_r * 0.45 * scale, "bark", coll,
                               parent=root, bevel_res=1)
        # leaf cards in the lobe
        n_cards = max(5, int(cards_per_lobe * (0.55 + 0.45 * lib.DETAIL) * quality))
        for j in range(n_cards):
            # random point inside ellipsoid, biased toward the shell
            while True:
                p = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
                if p.length <= 1.0:
                    break
            p *= rng.uniform(0.35, 0.96) ** (1.0 / 3.0)
            cc = Vector((cx + p.x * rx, cy + p.y * ry, cz + p.z * rz))
            outward = Vector((p.x / max(rx, 1e-3), p.y / max(ry, 1e-3), p.z / max(rz, 1e-3) + 0.25))
            u, v = _random_basis(rng, outward=outward, tilt=0.85)
            size = rng.uniform(*card_size) * scale * rng.uniform(0.85, 1.15)
            u *= size * 0.5
            v *= size * 0.5
            cards.append((cc, u, v))
    # some extra crown filler cards
    for j in range(max(6, int(10 * quality))):
        a = rng.uniform(0, math.tau)
        rr = R * rng.uniform(0.15, 0.55)
        cc = Vector((lean_x * 0.7 + math.cos(a) * rr, lean_y * 0.7 + math.sin(a) * rr, H * rng.uniform(canopy_low + 0.18, 0.94)))
        u, v = _random_basis(rng, outward=(math.cos(a), math.sin(a), 0.5), tilt=0.7)
        size = rng.uniform(*card_size) * scale
        cards.append((cc, u * size * 0.5, v * size * 0.5))
    # split cards between two leaf materials for tonal variety
    if leaf_mat2:
        cards_a = cards[0::2]
        cards_b = cards[1::2]
        if cards_a:
            cards_mesh(name + "_LeavesA", cards_a, leaf_mat, coll, parent=root)
        if cards_b:
            cards_mesh(name + "_LeavesB", cards_b, leaf_mat2, coll, parent=root)
    else:
        cards_mesh(name + "_Leaves", cards, leaf_mat, coll, parent=root)
    # aerial roots hanging from branches
    nroots = max(0, int(aerial_roots * (0.5 + 0.5 * lib.DETAIL)))
    for k in range(nroots):
        c = rng.choice(lobe_centers[: max(1, len(lobe_centers) - 1)])
        angle = rng.uniform(0, math.tau)
        x = c[0] + math.cos(angle) * c[3] * rng.uniform(0.2, 0.75)
        y = c[1] + math.sin(angle) * c[4] * rng.uniform(0.2, 0.75)
        ztop = c[2] - c[5] * rng.uniform(0.2, 0.5)
        drop = rng.uniform(0.55, 0.98) * ztop
        pts = [(x, y, ztop), (x + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.1, 0.1), ztop - drop * 0.55),
               (x + rng.uniform(-0.15, 0.15), y + rng.uniform(-0.15, 0.15), ztop - drop)]
        lib.curve_tube(f"{name}_AerialRoot{k}", pts, 0.035 * scale if k % 3 else 0.05 * scale, "bark", coll,
                       parent=root, bevel_res=1)
    return root


def banyan(name, loc, scale=1.0, seed=0, quality=1.0, coll="NATURE_Trees"):
    return broadleaf_tree(name, loc, scale=scale, seed=seed, leaf_mat="leaf_banyan",
                          leaf_mat2="leaf_banyan_dark", height=9.6, spread=7.2, trunk_r=0.62, roots=True,
                          aerial_roots=10, card_size=(1.55, 2.35), cards_per_lobe=17, lobes=7, coll=coll,
                          quality=quality, canopy_low=0.56, branch_r=0.27)


def flame_tree(name, loc, scale=1.0, seed=0, quality=1.0, coll="NATURE_Trees"):
    return broadleaf_tree(name, loc, scale=scale, seed=seed, leaf_mat="leaf_flame", leaf_mat2=None, height=8.2,
                          spread=6.2, trunk_r=0.38, roots=True, aerial_roots=0, card_size=(1.35, 2.0),
                          cards_per_lobe=15, lobes=8, coll=coll, quality=quality, canopy_low=0.60, branch_r=0.21)


def potted_plant(name, loc, scale=1.0, seed=0, leaf_mat="leaf_banyan", coll="NATURE_Plants", pot_mat="brown_glaze"):
    rng = random.Random(seed)
    root = lib.empty(name + "_ROOT", loc, coll_name=coll)
    prof = [(0.20, 0.0), (0.24, 0.05), (0.34, 0.42), (0.38, 0.50), (0.34, 0.52), (0.32, 0.48)]
    prof = [(r * scale, z * scale) for r, z in prof]
    lib.lathe(name + "_Pot", prof, material=pot_mat, coll_name=coll, parent=root, segments=18, u_scale=1.0,
              v_scale=1.0, smooth=True, cap_bottom=True)
    cards = []
    for k in range(9):
        a = rng.uniform(0, math.tau)
        rr = rng.uniform(0.05, 0.42) * scale
        cc = Vector((math.cos(a) * rr, math.sin(a) * rr, (0.7 + rng.uniform(0.0, 0.6)) * scale))
        u, v = _random_basis(rng, outward=(math.cos(a), math.sin(a), 0.7), tilt=0.8)
        s = rng.uniform(0.65, 1.05) * scale
        cards.append((cc, u * s * 0.5, v * s * 0.5))
    cards_mesh(name + "_Leaves", cards, leaf_mat, coll, parent=root)
    return root


def shrub(name, loc, scale=1.0, seed=0, leaf_mat="leaf_banyan", coll="NATURE_Plants"):
    rng = random.Random(seed)
    root = lib.empty(name + "_ROOT", loc, coll_name=coll)
    cards = []
    for k in range(10):
        a = rng.uniform(0, math.tau)
        rr = rng.uniform(0, 0.8) * scale
        cc = Vector((math.cos(a) * rr, math.sin(a) * rr, rng.uniform(0.45, 1.15) * scale))
        u, v = _random_basis(rng, outward=(math.cos(a), math.sin(a), 0.55), tilt=0.8)
        s = rng.uniform(0.9, 1.4) * scale
        cards.append((cc, u * s * 0.5, v * s * 0.5))
    cards_mesh(name + "_Leaves", cards, leaf_mat, coll, parent=root)
    return root


def hill_forest(name, height_fn, x0, x1, y0, y1, n_clumps, size_range, leaf_mat, seed, min_h=1.2,
                avoid=(), coll="NATURE_Trees", cards_per_clump=2, max_h=None, quality=1.0):
    rng = random.Random(seed)
    cards = []
    n = int(n_clumps * (0.55 + 0.45 * lib.DETAIL) * quality)
    tries = 0
    placed = 0
    while placed < n and tries < n * 30:
        tries += 1
        x = rng.uniform(x0, x1)
        y = rng.uniform(y0, y1)
        h = height_fn(x, y)
        if h < min_h or (max_h is not None and h > max_h):
            continue
        skip = False
        for ax, ay, ar in avoid:
            if (x - ax) ** 2 + (y - ay) ** 2 < ar * ar:
                skip = True
                break
        if skip:
            continue
        s = rng.uniform(*size_range)
        zc = h + s * rng.uniform(0.30, 0.48)
        # two or three cards per clump, crossed in different directions
        for k in range(cards_per_clump):
            yaw = rng.uniform(0, math.tau)
            tilt = rng.uniform(-0.25, 0.25)
            u = Vector((math.cos(yaw), math.sin(yaw), 0.0)) * (s * 0.5)
            v = Vector((-math.sin(yaw) * tilt, math.cos(yaw) * tilt, 1.0)).normalized() * (s * 0.5)
            cards.append(((x + rng.uniform(-0.3, 0.3) * s, y + rng.uniform(-0.3, 0.3) * s, zc), u, v))
        placed += 1
    if cards:
        ob = cards_mesh(name, cards, leaf_mat, coll)
        return placed
    return 0


def make_gull(name, loc, scale=1.0, rot=(0, 0, 0), coll="NATURE_Birds", flap=0.15, heading=0.0):
    """A stylised but convincing gull in flight; scale=1 is about 1.25 m wingspan."""
    root = lib.empty(name + "_ROOT", loc, (rot[0], rot[1], rot[2] + heading), coll_name=coll)
    s = scale
    white = "white_lacquer"
    grey = "dull_white"
    # body (elongated along Y, head toward +Y)
    lib.sphere(name + "_Body", 1.0, (0, 0, 0), scale=(0.075 * s, 0.26 * s, 0.075 * s), material=white,
               coll_name=coll, parent=root, segments=12, rings=8)
    lib.sphere(name + "_Head", 0.075 * s, (0, 0.25 * s, 0.035 * s), scale=(1.0, 1.25, 0.95), material=white,
               coll_name=coll, parent=root, segments=10, rings=7)
    # beak
    lib.cylinder_between(name + "_Beak", (0, 0.31 * s, 0.03 * s), (0, 0.41 * s, 0.0), 0.028 * s, 0.008 * s, "gold", coll,
                         parent=root, segments=8, tile=0.4)
    # tail wedge
    tv = [(-0.08 * s, -0.20 * s, 0), (0.08 * s, -0.20 * s, 0), (0.055 * s, -0.37 * s, 0), (-0.055 * s, -0.37 * s, 0)]
    lib.mesh_obj(name + "_Tail", tv, [(0, 1, 2, 3)], white, coll, parent=root, smooth=False, recalc=False, tile=0.5)
    # wings: each made of an inner and outer panel with a gentle dihedral / bend
    for sgn, tag in ((1, "R"), (-1, "L")):
        root_f = (sgn * 0.05 * s, 0.10 * s, 0.015 * s)
        root_b = (sgn * 0.05 * s, -0.13 * s, 0.015 * s)
        mid_f = (sgn * 0.34 * s, 0.07 * s, (0.10 + flap) * s)
        mid_b = (sgn * 0.34 * s, -0.15 * s, (0.06 + flap) * s)
        tip = (sgn * 0.68 * s, -0.08 * s, (0.225 + flap) * s)
        tip_b = (sgn * 0.63 * s, -0.19 * s, (0.18 + flap) * s)
        verts = [root_f, root_b, mid_b, mid_f, mid_f, mid_b, tip_b, tip]
        faces = [(0, 1, 2, 3), (4, 5, 6, 7)]
        ob = lib.mesh_obj(f"{name}_Wing{tag}", verts, faces, white, coll, parent=root, smooth=False, recalc=False, tile=0.5)
        # grey wingtip overlay
        tipv = [tip, tip_b, (sgn * 0.80 * s, -0.12 * s, (0.27 + flap) * s), (sgn * 0.78 * s, -0.05 * s, (0.285 + flap) * s)]
        lib.mesh_obj(f"{name}_WingTip{tag}", tipv, [(0, 1, 2, 3)], grey, coll, parent=root, smooth=False, recalc=False, tile=0.5)
    return root


def floating_flock(name, center, radius, count=28, seed=0, coll="NATURE_Birds"):
    """Tiny distant bird silhouettes merged into one mesh."""
    rng = random.Random(seed)
    verts = []
    faces = []
    for k in range(count):
        cx = center[0] + rng.uniform(-radius, radius)
        cy = center[1] + rng.uniform(-radius * 0.6, radius * 0.6)
        cz = center[2] + rng.uniform(-radius * 0.18, radius * 0.18)
        s = rng.uniform(0.25, 0.6)
        base = len(verts)
        # simple V silhouette
        verts += [(cx - s, cy, cz + s * 0.35), (cx, cy, cz - s * 0.12), (cx + s, cy, cz + s * 0.35),
                  (cx - s * 0.55, cy, cz + s * 0.12), (cx - s * 0.05, cy, cz - s * 0.05),
                  (cx + s * 0.55, cy, cz + s * 0.12), (cx + s * 0.05, cy, cz - s * 0.05)]
        faces += [(base, base + 1, base + 3), (base + 1, base + 2, base + 4), (base, base + 3, base + 4),
                  (base, base + 4, base + 1), (base + 1, base + 4, base + 2)]
    return lib.mesh_obj(name, verts, faces, "charcoal", coll, smooth=False, recalc=False, tile=1.0)


def build_nature():
    # ------------------------------------------------------------------ landmark trees on the quay
    banyan("Tree_Banyan_Shibosi", (-52.8, 6.6, 2.6), scale=1.08, seed=5101)
    banyan("Tree_Banyan_Plaza", (21.6, 8.2, 2.6), scale=1.15, seed=5102)
    banyan("Tree_Banyan_East", (109.8, 7.8, 2.6), scale=0.95, seed=5103)
    banyan("Tree_Banyan_West", (-101.0, 8.0, 2.6), scale=0.86, seed=5104, quality=0.9)
    banyan("Tree_Banyan_Street", (4.9, 34.0, 2.6), scale=0.75, seed=5105, quality=0.85)
    banyan("Tree_Banyan_Inner", (-17.5, 42.0, 2.6), scale=0.9, seed=5106, quality=0.85)
    banyan("Tree_Banyan_Temple", (-45.0, 116.2, 2.6), scale=1.05, seed=5107)
    banyan("Tree_Banyan_Gate", (26.0, 82.0, 2.6), scale=0.85, seed=5108, quality=0.85)
    flame_tree("Tree_Flame_Plaza", (27.6, 9.7, 2.6), scale=0.92, seed=5201)
    flame_tree("Tree_Flame_East", (86.0, 8.4, 2.6), scale=0.88, seed=5202)
    flame_tree("Tree_Flame_West", (-70.0, 7.9, 2.6), scale=0.8, seed=5203)
    flame_tree("Tree_Flame_Gate", (10.5, 82.5, 2.6), scale=0.8, seed=5204)
    flame_tree("Tree_Flame_Temple", (-28.0, 124.0, 2.6), scale=0.92, seed=5205, quality=0.85)
    # headland / hill top landmark trees near the lighthouses
    # (we avoid the pagoda footprints themselves)
    banyan("Tree_HeadlandLeft_A", (-176.0, 10.0, 32.2), scale=0.9, seed=5301, quality=0.85)
    banyan("Tree_HeadlandLeft_B", (-156.5, 14.0, 32.0), scale=0.85, seed=5302, quality=0.85)
    banyan("Tree_HeadlandRight_A", (187.0, 11.0, 18.4), scale=0.82, seed=5303, quality=0.85)
    banyan("Tree_Pagoda_A", (-64.5, 133.0, 2.6), scale=0.95, seed=5304, quality=0.85)
    flame_tree("Tree_Pagoda_B", (-27.5, 128.5, 2.6), scale=0.9, seed=5305, quality=0.85)
    # ------------------------------------------------------------------ potted plants & shrubs
    pots = [
        (-46.2, 9.8, 2.6, 1.0, "leaf_banyan"), (-30.4, 9.8, 2.6, 1.0, "leaf_banyan"),
        (-15.6, 9.8, 2.6, 0.9, "leaf_palm"), (25.2, 9.8, 2.6, 0.9, "leaf_palm"),
        (32.6, 9.8, 2.6, 1.0, "leaf_banyan"), (43.2, 9.8, 2.6, 0.9, "leaf_banyan"),
        (54.8, 9.8, 2.6, 0.95, "leaf_palm"), (66.2, 9.8, 2.6, 1.0, "leaf_banyan"),
        (77.6, 9.8, 2.6, 0.95, "leaf_banyan"), (89.0, 9.8, 2.6, 1.0, "leaf_palm"),
        (100.4, 9.8, 2.6, 0.95, "leaf_banyan"), (111.5, 9.8, 2.6, 0.95, "leaf_banyan"),
        (3.4, 42.5, 2.62, 0.9, "leaf_palm"), (19.8, 51.0, 2.62, 0.9, "leaf_banyan"),
        (3.4, 64.0, 2.62, 0.9, "leaf_banyan"), (19.8, 78.0, 2.62, 0.9, "leaf_palm"),
    ]
    for i, (x, y, z, sc, lm) in enumerate(pots):
        potted_plant(f"Pot_{i:02d}", (x, y, z), scale=sc, seed=6000 + i, leaf_mat=lm)
    shrubs = [(-31.2, 6.8, 0.8), (31.0, 7.1, 0.85), (56.5, 7.0, 0.8), (-63.5, 7.4, 0.85),
              (94.0, 6.9, 0.8), (-107.5, 7.0, 0.78), (-11.5, 114.5, 0.9), (-74.2, 131.0, 0.85)]
    for i, (x, y, sc) in enumerate(shrubs):
        shrub(f"Shrub_{i:02d}", (x, y, 2.6), scale=sc, seed=6100 + i,
              leaf_mat="leaf_banyan" if i % 2 == 0 else "leaf_flame")
    # ------------------------------------------------------------------ hillside forest masses
    import build_env
    avoid_left = [(-166.0, 4.0, 11.0)]
    avoid_right = [(196.0, 4.0, 10.0)]
    avoid_back = [(-55.0, 132.0, 13.0), (-35.0, 132.0, 13.0), (-45.0, 132.0, 14.0)]
    hill_forest("Forest_HeadlandLeft", build_env.headland_left, -226, -112, -78, 86, 460, (4.0, 7.0),
                "leaf_banyan_dark", 7001, min_h=1.8, avoid=avoid_left)
    hill_forest("Forest_HeadlandLeft_Light", build_env.headland_left, -226, -106, -80, 90, 150, (3.2, 5.6),
                "leaf_banyan", 7005, min_h=2.2, avoid=avoid_left)
    hill_forest("Forest_HeadlandRight", build_env.headland_right, 148, 246, -56, 64, 260, (4.0, 6.5),
                "leaf_banyan_dark", 7002, min_h=1.8, avoid=avoid_right)
    hill_forest("Forest_HeadlandRight_Light", build_env.headland_right, 152, 246, -56, 64, 80, (3.4, 5.2),
                "leaf_banyan", 7006, min_h=2.2, avoid=avoid_right)
    hill_forest("Forest_BackHills_A", build_env.back_hills, -320, 310, 160, 300, 520, (6.0, 10.0),
                "leaf_banyan_dark", 7003, min_h=6.0, avoid=avoid_back)
    hill_forest("Forest_BackHills_B", build_env.back_hills, -300, 300, 230, 360, 320, (7.0, 11.0),
                "leaf_banyan_dark", 7004, min_h=10.0)
    hill_forest("Forest_BackHills_Light_A", build_env.back_hills, -300, 300, 160, 260, 150, (5.0, 7.5),
                "leaf_banyan", 7007, min_h=6.5, avoid=avoid_back)
    hill_forest("Forest_BackHills_Light_B", build_env.back_hills, -300, 300, 230, 370, 90, (6.0, 9.0),
                "leaf_banyan", 7008, min_h=11.0)
    # reeds at the waterline, outside the stairs and bollards
    reed_locs = [(-110.0, -5.5), (-54.0, -5.0), (34.0, -5.2), (76.0, -5.4), (118.5, -5.2),
                 (-165.0, -80.0), (147.0, -56.0)]
    cards = []
    rng = random.Random(7100)
    for (rx, ry) in reed_locs:
        for k in range(14):
            x = rx + rng.uniform(-3.2, 3.2)
            y = ry + rng.uniform(-1.2, 1.2)
            h = rng.uniform(1.0, 1.9)
            yaw = rng.uniform(0, math.tau)
            u = Vector((math.cos(yaw), math.sin(yaw), 0)) * 0.35
            v = Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 1.0)).normalized() * (h * 0.5)
            cards.append(((x, y, 0.15 + h * 0.55), u, v))
    cards_mesh("Water_Reeds", cards, "leaf_palm", "NATURE_Plants")
    # ------------------------------------------------------------------ gulls
    gulls = [
        ((11.0, -45.0, 27.5), 2.0, 0.0), ((0.0, -50.0, 34.0), 1.8, 1.0), ((24.0, -52.0, 31.5), 1.7, -0.8),
        ((38.0, -60.0, 25.0), 1.6, 0.4), ((5.0, -79.0, 28.0), 1.5, 2.2), ((-16.0, -30.0, 26.0), 1.5, 1.5),
        ((29.0, -28.0, 23.8), 1.4, -0.5), ((58.0, -68.0, 26.5), 1.4, 1.0), ((-34.0, -55.0, 20.5), 1.3, 0.2),
        ((40.0, -100.0, 30.0), 1.6, 2.8), ((-5.0, -36.0, 19.2), 1.3, 0.6), ((72.0, -45.0, 31.0), 1.5, -0.3),
    ]
    for i, (pos, sc, hd) in enumerate(gulls):
        if lib.LOD != "hero" and i >= 8:
            continue
        make_gull(f"Gull_{i:02d}", pos, scale=sc, heading=hd, flap=0.12 + 0.08 * (i % 3))
    floating_flock("Gull_Flock_Far", (10.0, -140.0, 42.0), 55.0, count=34 if lib.LOD == "hero" else 20, seed=7200)
    floating_flock("Gull_Flock_High", (-35.0, -70.0, 48.0), 40.0, count=22 if lib.LOD == "hero" else 12, seed=7201)
    # small egrets near the stairs and shore rocks
    for i, (x, y, z) in enumerate([(-37.2, -6.2, 0.65), (30.5, -5.8, 0.6), (101.2, -5.3, 0.55)]):
        if lib.LOD == "hero":
            make_gull(f"Egret_{i}", (x, y, z), scale=1.25, heading=1.2 + i * 0.7, flap=-0.12, rot=(0.35, 0, 0))
