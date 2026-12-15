"""Quayside commerce: market stalls, shop displays, cargo, crane, carts, lantern posts."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

import harbor_lib as lib
import arch_lib
import prop_factory as pf


def build_table(prefix, root, width, depth, height=0.86, coll="PROPS_Street", cloth_mat=None):
    top_t = 0.085
    lib.box(prefix + "_Top", (width, depth, top_t), (0, 0, height - top_t / 2), material="wood_teak",
            coll_name=coll, parent=root, tile=1.1, bevel=0.025 if lib.LOD == "hero" else 0.0)
    for ix in (-1, 1):
        for iy in (-1, 1):
            lib.box(f"{prefix}_Leg_{ix}_{iy}", (0.10, 0.10, height - top_t),
                    (ix * (width / 2 - 0.10), iy * (depth / 2 - 0.10), (height - top_t) / 2), material="wood_weathered",
                    coll_name=coll, parent=root, tile=0.9, bevel=0.02 if lib.LOD == "hero" else 0.0)
    # aprons / front rail
    lib.box(prefix + "_FrontApron", (width - 0.2, 0.045, 0.30), (0, -depth / 2 + 0.03, height - 0.24),
            material="wood_weathered", coll_name=coll, parent=root, tile=1.1)
    lib.box(prefix + "_Stretcher", (width - 0.2, 0.065, 0.065), (0, depth / 2 - 0.10, 0.24), material="wood_weathered",
            coll_name=coll, parent=root, tile=1.0)
    if cloth_mat:
        lib.box(prefix + "_ClothTop", (width * 0.96, depth * 0.96, 0.025), (0, 0, height + 0.012), material=cloth_mat,
                coll_name=coll, parent=root, tile=0.8)
        # draped front cloth
        lib.plane(prefix + "_ClothFront", width * 0.95, 0.55, (0, -depth / 2 - 0.012, height - 0.035),
                  material=cloth_mat, coll_name=coll, parent=root)
    return height


def goods_for(kind, name, root, width, depth, top_z, seed, coll, rng=None):
    """Populate a table top with trade goods.  Local coords, root at ground."""
    rng = rng or random.Random(seed)
    def px(frac):
        return (frac - 0.5) * width * 0.78
    sw = width * 0.78
    if kind == "porcelain":
        objs = []
        n = 3 if width < 2.4 else 4
        for k in range(n):
            style = rng.choice(["meiping", "bottle", "jar", "meiping", "bottle"])
            mat = rng.choice(["ceramic_blue", "ceramic_blue", "celadon", "celadon", "white_porcelain"])
            sc = rng.uniform(0.62, 0.8) if style != "jar" else rng.uniform(0.45, 0.6)
            x = -sw / 2 + sw * (k + 0.5) / n
            pf.porcelain_vase(f"{name}_Vase{k}", (x, rng.uniform(-0.05, 0.05), top_z), sc, style, mat, parent=root,
                              coll_name=coll, seed=seed + k)
        for k in range(2):
            pf.bowl_stack(f"{name}_Bowls{k}", (rng.uniform(-0.2, 0.2) * width, -depth * 0.28, top_z),
                          count=rng.randint(4, 7), scale=rng.uniform(0.75, 0.95), parent=root, coll_name=coll)
    elif kind == "spice":
        materials = ["spice_yellow", "spice_red", "spice_brown", "spice_green", "spice_dark", "spice_yellow"]
        n = 3 if width < 2.5 else 4
        for k in range(n):
            x = -sw / 2 + sw * (k + 0.5) / n
            pf.basket(f"{name}_Basket{k}", (x, rng.uniform(-0.05, 0.06), top_z), radius=rng.uniform(0.24, 0.30),
                      height=rng.uniform(0.20, 0.26), content="spice", content_material=materials[k % len(materials)],
                      parent=root, coll_name=coll, seed=seed + k, handles=False)
        # a couple of small sacks on the table
        for k in range(2):
            pf.sack(f"{name}_Sack{k}", (rng.uniform(-0.35, 0.35) * width, depth * 0.25, top_z + 0.01),
                    scale=rng.uniform(0.45, 0.55), parent=root, coll_name=coll, seed=seed + 10 + k)
    elif kind == "tea":
        n = 2 if width < 2.6 else 3
        for k in range(n):
            x = -sw / 2 + sw * (k + 0.5) / n
            pf.tea_chest(f"{name}_Chest{k}", (x, rng.uniform(-0.02, 0.04), top_z), rot=(0, 0, rng.uniform(-0.15, 0.15)),
                         parent=root, coll_name=coll, label="cha")
        pf.basket(f"{name}_LeafBasket", (rng.uniform(-0.25, 0.25) * width, -depth * 0.26, top_z), radius=0.27,
                  height=0.21, content="spice", content_material="tea_green", parent=root, coll_name=coll,
                  seed=seed, handles=False)
        pf.jar_cluster(f"{name}_TeaJars", (-sw * 0.32, depth * 0.22, top_z), parent=root, coll_name=coll, seed=seed + 4,
                       count=2, spread=0.10, scale=0.45)
    elif kind == "silk":
        cols = ["silk_red", "silk_gold", "silk_blue", "silk_green", "silk_pink", "silk_cream", "silk_red", "silk_gold"]
        nst = 3
        for k in range(nst):
            x = -sw / 2 + sw * (k + 0.5) / nst
            for j in range(rng.randint(3, 5)):
                mat = rng.choice(cols)
                lib.box(f"{name}_Cloth_{k}_{j}", (0.46, depth * 0.55, 0.075),
                        (x + rng.uniform(-0.04, 0.04), depth * 0.10, top_z + 0.04 + j * 0.078),
                        rot=(0, 0, rng.uniform(-0.10, 0.10)), material=mat, coll_name=coll, parent=root, tile=0.55,
                        bevel=0.025 if lib.LOD == "hero" else 0.0)
        # a roll across the front
        lib.cylinder(name + "_SilkRoll", 0.095, depth * 0.8, (-sw * 0.15, 0, top_z + 0.13),
                     rot=(math.pi / 2, 0, 0), material=rng.choice(cols), coll_name=coll, parent=root, segments=14, tile=0.6)
        lib.cylinder(name + "_SilkRoll2", 0.085, depth * 0.72, (sw * 0.22, 0.02, top_z + 0.115),
                     rot=(math.pi / 2, 0, 0), material=rng.choice(cols), coll_name=coll, parent=root, segments=14, tile=0.6)
    elif kind == "food":
        # bowls, bamboo steamers, a warm pot, jars
        for k in range(3):
            r = 0.22
            lib.cylinder(f"{name}_Steamer{k}", r, 0.13, (-sw * 0.26 + k * 0.03, -depth * 0.12, top_z + 0.065 + k * 0.135),
                         material="bamboo", coll_name=coll, parent=root, segments=18, tile=0.6)
            lib.torus(f"{name}_SteamerRim{k}", r * 0.98, 0.024, (-sw * 0.26 + k * 0.03, -depth * 0.12, top_z + 0.13 + k * 0.135),
                      material="bamboo_dark", coll_name=coll, parent=root, major_seg=18, minor_seg=5)
        pf.bowl_stack(name + "_Bowls", (sw * 0.05, -depth * 0.28, top_z), count=5, scale=0.85, parent=root, coll_name=coll)
        lib.sphere(name + "_PotLid", 1.0, (sw * 0.27, depth * 0.12, top_z + 0.13), scale=(0.26, 0.22, 0.09),
                   material="iron", coll_name=coll, parent=root, segments=16, rings=8)
        lib.cylinder(name + "_Pot", 0.25, 0.18, (sw * 0.27, depth * 0.12, top_z + 0.09), material="iron",
                     coll_name=coll, parent=root, segments=18, tile=0.6)
        pf.jar_cluster(name + "_SauceJars", (sw * 0.42, -depth * 0.18, top_z), parent=root, coll_name=coll, seed=seed, count=2,
                       spread=0.06, scale=0.38)
    elif kind == "fruit":
        mats = ["spice_yellow", "spice_red", "dull_green", "spice_yellow", "spice_red"]
        n = 3
        for k in range(n):
            x = -sw / 2 + sw * (k + 0.5) / n
            pf.basket(f"{name}_FruitBasket{k}", (x, 0.0, top_z), radius=0.27, height=0.20, content="fruit",
                      content_material=mats[k % len(mats)], parent=root, coll_name=coll, seed=seed + k, handles=False)
    elif kind == "fish":
        for k in range(2):
            pf.basket(f"{name}_FishBasket{k}", (-sw * 0.15 + k * sw * 0.36, -0.02, top_z), radius=0.28, height=0.2,
                      content="fish", parent=root, coll_name=coll, seed=seed + k, handles=False)
        lib.cylinder(name + "_Block", 0.32, 0.16, (sw * 0.20, depth * 0.1, top_z + 0.08), material="wood_teak",
                     coll_name=coll, parent=root, segments=18, tile=0.6)
    elif kind == "baskets":
        for k in range(3):
            x = -sw / 2 + sw * (k + 0.5) / 3.0
            content = ["grain", "spice", "grain"][k]
            pf.basket(f"{name}_Basket{k}", (x, 0.0, top_z), radius=0.27, height=0.24, content=content,
                      content_material=["dough", "spice_yellow", "tea_green"][k], parent=root, coll_name=coll, seed=seed + k,
                      handles=False)
        pf.sack(f"{name}_Sack", (sw * 0.22, depth * 0.24, top_z + 0.01), scale=0.5, parent=root, coll_name=coll,
                seed=seed + 3)
    elif kind == "fan":
        # 蕃货: mixed spices in baskets, brass ewers, bright cloth rolls and glassy jars
        mats = ["spice_red", "spice_yellow", "spice_brown", "spice_green"]
        for k in range(2):
            pf.basket(f"{name}_SpiceBasket{k}", (-sw * 0.28 + k * sw * 0.26, 0.02, top_z), radius=0.26, height=0.22,
                      content="spice", content_material=mats[(k + seed) % 4], parent=root, coll_name=coll, seed=seed + k,
                      handles=False)
        pf.bowl_stack(name + "_Bowls", (sw * 0.10, -depth * 0.22, top_z), count=4, scale=0.8,
                      material_a="blue_glaze", material_b="white_porcelain", parent=root, coll_name=coll)
        for k, (mat, x) in enumerate([("bronze", sw * 0.20), ("brass", sw * 0.31)]):
            prof = [(0.11, 0.0), (0.16, 0.04), (0.18, 0.15), (0.13, 0.28), (0.07, 0.34), (0.09, 0.40), (0.06, 0.41)]
            lib.lathe(f"{name}_Ewer{k}", [(r * 0.8, z * 0.8) for r, z in prof], (x, depth * 0.12, top_z), material=mat,
                      coll_name=coll, parent=root, segments=18, u_scale=1.0, v_scale=1.0, smooth=True)
        for k in range(3):
            lib.box(f"{name}_BrightCloth{k}", (0.32, depth * 0.46, 0.07), (sw * 0.36, depth * 0.20, top_z + 0.04 + k * 0.074),
                    rot=(0, 0, 0.2 * k), material=["silk_red", "silk_gold", "silk_teal" if False else "silk_green"][k],
                    coll_name=coll, parent=root, tile=0.5)
    elif kind == "cargo":
        pf.crate(name + "_SmallCrate", (0.85, 0.62, 0.56), (-sw * 0.2, 0.0, top_z), rot=(0, 0, 0.1), label="bo",
                 parent=root, coll_name=coll, detailed=False, seed=seed)
        pf.sack(name + "_Sack", (sw * 0.22, -0.04, top_z + 0.01), scale=0.55, parent=root, coll_name=coll, seed=seed + 1)
        pf.rope_coil(name + "_Rope", (sw * 0.5, -0.1, top_z + 0.02), radius=0.25, turns=3.0, parent=root, coll_name=coll)
    return root


def ground_goods(name, parent, kind, width, depth, seed, coll, rng=None, y=-0.85, x_center=0.0):
    """Goods on the ground in front/side of a stall or counter (local to parent at ground z=0)."""
    rng = rng or random.Random(seed)
    if kind in ("spice", "fan"):
        mats = ["spice_yellow", "spice_red", "spice_brown", "spice_green"]
        for k in range(2):
            pf.basket(f"{name}_GBasket{k}", (x_center + (-0.28 + 0.40 * k) * width, y - 0.24 * k, 0.0),
                      radius=0.34, height=0.34, content="spice", content_material=mats[(seed + k) % 4], parent=parent,
                      coll_name=coll, seed=seed + 20 + k, handles=True)
    elif kind in ("porcelain",):
        pf.jar_crate(name + "_GJarCrate", (x_center - width * 0.26, y, 0.0), rot=(0, 0, 0.12), parent=parent,
                     coll_name=coll, seed=seed + 30)
        pf.jar_cluster(name + "_GJars", (x_center + width * 0.28, y + 0.1, 0.0), parent=parent, coll_name=coll,
                       seed=seed + 31, count=3, spread=0.45, scale=0.95)
    elif kind in ("tea", "baskets"):
        pf.sack(name + "_GSackA", (x_center - width * 0.24, y, 0.0), scale=0.9, rot=(0, 0, 0.8), parent=parent,
                coll_name=coll, seed=seed + 32)
        pf.sack(name + "_GSackB", (x_center - width * 0.08, y - 0.1, 0.0), scale=0.8, rot=(0, 0, 2.0), parent=parent,
                coll_name=coll, seed=seed + 33)
        pf.tea_chest(name + "_GChest", (x_center + width * 0.25, y, 0.0), rot=(0, 0, -0.2), parent=parent,
                     coll_name=coll, label="cha")
    elif kind in ("silk",):
        pf.bale(name + "_GBaleA", (1.15, 0.75, 0.6), (x_center - width * 0.2, y, 0.0), rot=(0, 0, 0.15),
                material="fabric_red", label="si", parent=parent, coll_name=coll, seed=seed + 34)
        pf.bale(name + "_GBaleB", (1.05, 0.7, 0.55), (x_center - width * 0.18, y, 0.61), rot=(0, 0, -0.2),
                material="fabric_indigo", label="si", parent=parent, coll_name=coll, seed=seed + 35)
        pf.tea_chest(name + "_GChest", (x_center + width * 0.28, y, 0.0), rot=(0, 0, 0.25), parent=parent,
                     coll_name=coll, label="si")
    elif kind in ("food", "fruit"):
        pf.basket(name + "_GRectBasketA", (x_center - width * 0.26, y, 0.0), radius=0.33, height=0.3,
                  content="fruit" if kind == "fruit" else "grain", content_material="dough", parent=parent,
                  coll_name=coll, seed=seed + 36, handles=True)
        pf.basket(name + "_GRectBasketB", (x_center + width * 0.25, y, 0.0), radius=0.30, height=0.28,
                  content="grain", content_material="spice_yellow", parent=parent, coll_name=coll, seed=seed + 37,
                  handles=True)
    elif kind == "fish":
        pf.basket(name + "_GFishBasket", (x_center - width * 0.2, y, 0.0), radius=0.36, height=0.32, content="fish",
                  parent=parent, coll_name=coll, seed=seed + 38, handles=True)
        pf.barrel(name + "_GBarrel", (x_center + width * 0.26, y + 0.05, 0.0), radius=0.33, height=0.75, parent=parent,
                  coll_name=coll)
    else:
        pf.crate(name + "_GCrate", (1.0, 0.75, 0.7), (x_center - width * 0.22, y, 0.0), rot=(0, 0, 0.05),
                 label="bo", parent=parent, coll_name=coll, detailed=False, seed=seed + 39)
        pf.barrel(name + "_GBarrel", (x_center + width * 0.26, y, 0.0), radius=0.34, height=0.78, parent=parent,
                  coll_name=coll)
    return parent


def shop_display(name, xc, y_front, kind, shop_width, seed, coll="PROPS_Street", y_off=1.45, width=None, depth=0.78,
                 table_h=0.86, cloth_mat=None, ground=True):
    rng = random.Random(seed)
    width = width or min(shop_width * 0.58, 4.8)
    root = lib.empty(name + "_ROOT", (xc, y_front - y_off, 2.6), coll_name=coll)
    build_table(name, root, width, depth, table_h, coll, cloth_mat=cloth_mat)
    goods_for(kind, name, root, width, depth, table_h + 0.02, seed, coll, rng)
    if ground:
        ground_goods(name, root, kind, width, depth, seed, coll, rng, y=-depth / 2 - 0.65)
    return root


def market_stall(name, xc, yc, kind, seed, awning_mat="awning_stripe", width=3.2, depth=1.85, ground=True):
    coll = "PROPS_Street"
    root = lib.empty(name + "_ROOT", (xc, yc, 2.6), coll_name=coll)
    table_w = width * 0.88
    build_table(name, root, table_w, 0.82, 0.86, coll, cloth_mat="fabric_cream" if seed % 2 else None)
    goods_for(kind, name, root, table_w, 0.80, 0.88, seed, coll)
    if ground:
        ground_goods(name, root, kind, table_w, 0.8, seed, coll, y=-0.96)
    # awning over the stall (top back at local y=+0.95, front edge at y≈-1.0)
    arch_lib.awning(name + "_Awning", width + 0.35, depth + 0.15, (0, 0.92, 3.22), parent=root, coll_name=coll,
                    material=awning_mat, drop=0.36, wave=0.065, poles=True, tile=1.2,
                    uv_scale=((width + 0.35) / 1.1, (depth + 0.15) / 1.1))
    # lantern under the awning front
    pf.make_lantern(name + "_Lantern", (width * 0.32, -0.78, 2.78), scale=0.78, color="lantern_red", parent=root,
                    coll_name="PROPS_Lanterns", hang=0.28, tassel=True)
    # small hanging goods for food / fish stalls
    if kind == "food":
        pf.hanging_goods(name + "_Sausages", (0, -0.80, 0), parent=root, coll_name="PROPS_Street", kind="sausage", count=4,
                         width=1.0, top_z=2.55)
    elif kind == "fish":
        pf.hanging_goods(name + "_Fish", (0, -0.80, 0), parent=root, coll_name="PROPS_Street", kind="fish", count=4,
                         width=1.0, top_z=2.55)
    return root


def cargo_cluster(name, xc, yc, rot_deg, seed, variant=0, coll="PROPS_Cargo", scale=1.0):
    root = lib.empty(name + "_ROOT", (xc, yc, 2.6), (0, 0, math.radians(rot_deg)), coll_name=coll)
    rng = random.Random(seed)
    s = scale
    if variant == 0:
        pf.pallet_stack(name + "_Pallet", (-1.15 * s, 0.0, 0.0), rot=(0, 0, 0.02), parent=root, coll_name=coll,
                        seed=seed, labels=("ci", "cha", "si"))
        pf.jar_crate(name + "_JarCrate", (1.15 * s, 0.20 * s, 0.0), rot=(0, 0, -0.06), parent=root, coll_name=coll, seed=seed + 1)
        pf.jar_cluster(name + "_Jars", (2.65 * s, 0.35 * s, 0.0), parent=root, coll_name=coll, seed=seed + 2, count=4,
                       spread=0.5 * s, scale=1.0 * s)
        pf.barrel(name + "_Barrel", (0.8 * s, -1.15 * s, 0.0), radius=0.41 * s, height=0.95 * s, parent=root, coll_name=coll)
        pf.sack(name + "_Sack", (-0.3 * s, -1.1 * s, 0.0), scale=1.0 * s, rot=(0, 0, 1.0), parent=root, coll_name=coll, seed=seed + 3)
        pf.rope_coil(name + "_RopeCoil", (2.9 * s, -0.95 * s, 0.02), radius=0.46 * s, parent=root, coll_name=coll)
    elif variant == 1:
        pf.crate(name + "_CrateA", (1.18 * s, 0.84 * s, 0.80 * s), (-1.25 * s, 0.05, 0.0), rot=(0, 0, 0.06), label="cha",
                 parent=root, coll_name=coll, seed=seed)
        pf.crate(name + "_CrateB", (1.15 * s, 0.82 * s, 0.78 * s), (0.02 * s, 0.0, 0.0), rot=(0, 0, -0.08), label="ci",
                 parent=root, coll_name=coll, seed=seed + 1)
        pf.crate(name + "_CrateC", (1.02 * s, 0.76 * s, 0.70 * s), (-1.2 * s, 0.02, 0.81 * s), rot=(0, 0, -0.22), label="bo",
                 parent=root, coll_name=coll, seed=seed + 2)
        pf.bale(name + "_Bale", (1.28 * s, 0.78 * s, 0.64 * s), (1.55 * s, -0.05, 0.0), rot=(0, 0, 0.1), label="si",
                parent=root, coll_name=coll, seed=seed + 3)
        pf.bale(name + "_BaleTop", (1.1 * s, 0.7 * s, 0.56 * s), (1.52 * s, -0.03, 0.65 * s), rot=(0, 0, -0.12),
                material="fabric_indigo", parent=root, coll_name=coll, seed=seed + 4)
        pf.barrel(name + "_Barrel", (2.68 * s, 0.05 * s, 0.0), radius=0.41 * s, height=0.94 * s, parent=root, coll_name=coll)
        pf.sack(name + "_Sack", (0.2 * s, -1.0 * s, 0.0), scale=1.0 * s, rot=(0, 0, 2.0), parent=root, coll_name=coll, seed=seed + 5)
        pf.sack(name + "_Sack2", (2.2 * s, -0.85 * s, 0.0), scale=0.9 * s, rot=(0, 0, 0.3), parent=root, coll_name=coll, seed=seed + 6)
    elif variant == 2:
        pf.tea_chest(name + "_ChestA", (1.05 * s, 0.25 * s, 0.0), rot=(0, 0, -0.1), parent=root, coll_name=coll)
        pf.tea_chest(name + "_ChestB", (1.78 * s, 0.10 * s, 0.0), rot=(0, 0, 0.2), parent=root, coll_name=coll)
        pf.tea_chest(name + "_ChestC", (1.41 * s, 0.17 * s, 0.53 * s), rot=(0, 0, 0.06), parent=root, coll_name=coll)
        pf.crate(name + "_CrateA", (1.2 * s, 0.85 * s, 0.8 * s), (-1.25 * s, 0.1 * s, 0.0), rot=(0, 0, -0.04), label="xiang",
                 parent=root, coll_name=coll, seed=seed + 1)
        pf.jar_cluster(name + "_Jars", (0.0, 0.35 * s, 0.0), parent=root, coll_name=coll, seed=seed + 2, count=3, spread=0.35 * s, scale=0.95 * s)
        pf.basket(name + "_BasketA", (0.2 * s, -0.85 * s, 0.0), radius=0.42 * s, height=0.40 * s, content="spice",
                  content_material="spice_red", parent=root, coll_name=coll, seed=seed + 3)
        pf.basket(name + "_BasketB", (-0.55 * s, -0.95 * s, 0.0), radius=0.40 * s, height=0.38 * s, content="spice",
                  content_material="spice_yellow", parent=root, coll_name=coll, seed=seed + 4)
        pf.sack(name + "_Sack", (1.9 * s, -0.7 * s, 0.0), scale=1.0 * s, rot=(0, 0, 2.6), parent=root, coll_name=coll, seed=seed + 5)
    elif variant == 3:
        # timber and bulk goods
        for k in range(5):
            y = -0.55 * s + 0.28 * s * k
            lib.cylinder_between(f"{name}_Log{k}", (-2.4 * s, y, 0.23 * s + (0.20 if k in (1, 3) else 0.0)), (2.2 * s, y, 0.23 * s + (0.20 if k in (1, 3) else 0.0)),
                                 0.21 * s, 0.19 * s, "wood_weathered", coll, parent=root, segments=12, tile=1.2)
        for k in range(2):
            lib.box(f"{name}_PlankBundle{k}", (3.2 * s, 0.55 * s, 0.26 * s), (0.1 * s, 0.0, 0.2 + 0.36 * k * s + 0.4),
                    material="wood_teak", coll_name=coll, parent=root, tile=1.2)
            for j in range(2):
                lib.torus(f"{name}_PlankTie{k}{j}", 0.36 * s, 0.045, (-0.8 * s + 1.6 * s * j, 0.0, 0.6 + 0.36 * k * s),
                          rot=(math.pi / 2, 0, 0), material="rope", coll_name=coll, parent=root, major_seg=16, minor_seg=5)
        pf.jar_crate(name + "_JarCrate", (2.85 * s, 0.0, 0.0), rot=(0, 0, 0.08), parent=root, coll_name=coll, seed=seed + 1)
        pf.rope_coil(name + "_RopeCoil", (-2.9 * s, -0.8 * s, 0.02), radius=0.5 * s, parent=root, coll_name=coll)
    else:
        pf.jar_cluster(name + "_JarsA", (-1.5 * s, 0.0, 0.0), parent=root, coll_name=coll, seed=seed, count=5,
                       spread=0.75 * s, scale=1.08 * s)
        pf.jar_cluster(name + "_JarsB", (0.35 * s, 0.35 * s, 0.0), parent=root, coll_name=coll, seed=seed + 1, count=4,
                       spread=0.55 * s, scale=0.95 * s)
        pf.bale(name + "_Bale", (1.28 * s, 0.8 * s, 0.65 * s), (1.9 * s, -0.15 * s, 0.0), rot=(0, 0, 0.1), label="si",
                parent=root, coll_name=coll, seed=seed + 2)
        pf.crate(name + "_Crate", (1.15 * s, 0.82 * s, 0.78 * s), (2.6 * s, 0.35 * s, 0.0), rot=(0, 0, -0.12), label="ci",
                 parent=root, coll_name=coll, seed=seed + 3)
        pf.sack(name + "_Sack", (-0.2 * s, -0.95 * s, 0.0), scale=1.0 * s, rot=(0, 0, 1.4), parent=root, coll_name=coll, seed=seed + 4)
        pf.sack(name + "_Sack2", (0.8 * s, -1.0 * s, 0.0), scale=0.9 * s, rot=(0, 0, 2.2), parent=root, coll_name=coll, seed=seed + 5)
    return root


def handcart(name, loc, rot_deg, seed=0, coll="PROPS_Street", loaded=True):
    root = lib.empty(name + "_ROOT", loc, (0, 0, math.radians(rot_deg)), coll_name=coll)
    # wheels
    for sgn in (-1, 1):
        wy = sgn * 0.73
        lib.torus(f"{name}_WheelRim{sgn}", 0.59, 0.075, (0, wy, 0.61), rot=(math.pi / 2, 0, 0), material="wood_weathered",
                  coll_name=coll, parent=root, major_seg=24, minor_seg=7, tile=0.7)
        lib.torus(f"{name}_WheelInner{sgn}", 0.45, 0.035, (0, wy, 0.61), rot=(math.pi / 2, 0, 0), material="wood_weathered",
                  coll_name=coll, parent=root, major_seg=22, minor_seg=5, tile=0.7)
        lib.cylinder(f"{name}_Hub{sgn}", 0.13, 0.20, (0, wy, 0.61), rot=(math.pi / 2, 0, 0), material="iron",
                     coll_name=coll, parent=root, segments=12, tile=0.5)
        for k in range(4):
            a = k * math.pi / 4
            lib.box(f"{name}_Spoke{sgn}_{k}", (1.0, 0.07, 0.075), (0, wy, 0.61), rot=(0, a, 0), material="wood_weathered",
                    coll_name=coll, parent=root, tile=0.7)
    # axle
    lib.cylinder(f"{name}_Axle", 0.055, 1.65, (0, 0, 0.61), rot=(math.pi / 2, 0, 0), material="iron", coll_name=coll,
                 parent=root, segments=10, tile=0.5)
    # bed
    lib.box(name + "_Bed", (1.75, 1.38, 0.12), (0, 0, 0.86), material="wood_teak", coll_name=coll, parent=root, tile=1.1,
            bevel=0.025 if lib.LOD == "hero" else 0.0)
    for sgn in (-1, 1):
        lib.box(f"{name}_SideRail{sgn}", (1.75, 0.06, 0.30), (0, sgn * 0.68, 1.03), material="wood_teak", coll_name=coll,
                parent=root, tile=1.0)
        # handles
        lib.box_between(f"{name}_Handle{sgn}", (0.85, sgn * 0.42, 0.90), (2.15, sgn * 0.36, 1.15), 0.065, 0.075,
                        material="wood_weathered", coll_name=coll, parent=root, tile=0.9)
    lib.box(name + "_FrontBoard", (0.06, 1.38, 0.30), (0.88, 0, 1.03), material="wood_teak", coll_name=coll, parent=root,
            tile=1.0)
    if loaded:
        pf.crate(name + "_Crate", (1.0, 0.78, 0.70), (0.05, 0.0, 0.93), rot=(0, 0, 0.04), label="ci", parent=root,
                 coll_name=coll, seed=seed)
        pf.sack(name + "_Sack", (-0.38, 0.32, 0.93), scale=0.85, rot=(0, 0, 0.6), parent=root, coll_name=coll, seed=seed + 1)
        pf.basket(name + "_Basket", (-0.35, -0.32, 0.93), radius=0.28, height=0.25, content="spice",
                  content_material="spice_yellow", parent=root, coll_name=coll, seed=seed + 2, handles=False)
    return root


def lantern_post(name, x, y, base_z=2.6, height=3.9, arm_dir=1.0, banner_mat=None, lantern_scale=0.85,
                 coll="PROPS_Lanterns", arm_len=0.95, rot_z=0.0):
    """Timber post with curved arm and a big hanging lantern."""
    root = lib.empty(name + "_ROOT", (x, y, base_z), (0, 0, rot_z), coll_name=coll)
    lib.cylinder(name + "_Base", 0.27, 0.38, (0, 0, 0.19), material="stone_flag", coll_name=coll, parent=root,
                 segments=10, tile=0.9)
    lib.cylinder(name + "_Post", 0.085, height, (0, 0, height / 2 + 0.1), material="wood_weathered", coll_name=coll,
                 parent=root, segments=10, tile=1.3)
    lib.box(name + "_Bracket", (0.08, 0.08, 0.65), (0, 0.18, height - 0.45), rot=(math.radians(-32), 0, 0),
            material="wood_weathered", coll_name=coll, parent=root, tile=0.8)
    arm = [(0, 0, height + 0.02), (0, arm_dir * 0.30, height + 0.42), (0, arm_dir * 0.68, height + 0.55),
           (0, arm_dir * arm_len, height + 0.42)]
    lib.curve_tube(name + "_Arm", arm, 0.065, "wood_weathered", coll, parent=root, bevel_res=2)
    pf.make_lantern(name + "_Lantern", (0, arm_dir * arm_len, height + 0.40), scale=lantern_scale, color="lantern_red",
                    parent=root, coll_name=coll, hang=0.38, tassel=True)
    if banner_mat:
        lib.cloth_panel(name + "_Banner", 0.56, 2.25, (0.28, 0, height - 0.05), material=banner_mat, coll_name=coll,
                        parent=root, nx=4, ny=9, amp=0.08, freq=1.6, phase=0.7, anchor="top")
        lib.box(name + "_BannerArm", (0.62, 0.06, 0.06), (0.28, 0, height - 0.04), material="wood_red", coll_name=coll,
                parent=root, tile=0.6)
    return root


def small_swag_lanterns(name, p1, p2, sag=0.7, count=4, scale=0.42, coll="PROPS_Lanterns"):
    """A rope swag between two points with tiny paper lanterns hanging from it."""
    pts = lib.catenary(p1, p2, sag, n=24)
    lib.curve_tube(name + "_Rope", pts, 0.018, "rope", coll, bevel_res=1)
    for k in range(count):
        t = (k + 1) / (count + 1)
        idx = int(round(t * 24))
        p = pts[idx]
        pf.make_lantern(f"{name}_MiniLantern{k}", (p[0], p[1], p[2] - 0.02), scale=scale, color="lantern_red" if k % 2 == 0 else "lantern_gold",
                        coll_name=coll, hang=0.16, tassel=False, cord=True)
    return pts


def build_crane(name="Wharf_Crane", xc=-11.6, yc=-18.8, base_z=2.6):
    coll = "PROPS_Crane"
    root = lib.empty(name + "_ROOT", (xc, yc, base_z), coll_name=coll)
    # skid frame
    for sgn in (-1, 1):
        lib.box(f"{name}_Skid{sgn}", (0.35, 5.4, 0.25), (sgn * 1.15, 0, 0.125), material="wood_weathered", coll_name=coll,
                parent=root, tile=1.6)
    for iy in (-2.3, 0.0, 2.3):
        lib.box(f"{name}_CrossBeam{iy}", (2.75, 0.26, 0.24), (0, iy, 0.25), material="wood_teak", coll_name=coll,
                parent=root, tile=1.5)
    # A-frame legs (front & rear pairs)
    top = (0, 0.0, 14.2)
    for sx in (-1, 1):
        lib.box_between(f"{name}_LegFront{sx}", (sx * 1.1, -2.15, 0.35), (sx * 0.28, -0.15, 13.4), 0.26, 0.26,
                        material="wood_teak", coll_name=coll, parent=root, tile=1.5)
        lib.box_between(f"{name}_LegRear{sx}", (sx * 1.1, 2.15, 0.35), (sx * 0.28, 0.15, 13.4), 0.26, 0.26,
                        material="wood_teak", coll_name=coll, parent=root, tile=1.5)
        # diagonal braces
        lib.box_between(f"{name}_BraceA{sx}", (sx * 0.75, -0.25, 6.8), (sx * 0.85, 1.55, 3.0), 0.13, 0.16,
                        material="wood_weathered", coll_name=coll, parent=root, tile=1.2)
        lib.box_between(f"{name}_BraceB{sx}", (sx * 0.75, -0.25, 6.8), (sx * 0.85, -1.55, 3.0), 0.13, 0.16,
                        material="wood_weathered", coll_name=coll, parent=root, tile=1.2)
    # horizontal ties
    for z, w in ((4.0, 0.16), (7.4, 0.14), (10.6, 0.12)):
        # approximate half-spacing at that height
        f = (z - 0.35) / 13.05
        yspan = 2.15 * (1 - f) + 0.15 * f + 0.1
        xspan = 1.1 * (1 - f) + 0.28 * f
        lib.box(f"{name}_TieFront{z}", (xspan * 2 + 0.1, 0.12, w), (0, -yspan, z), material="wood_weathered",
                coll_name=coll, parent=root, tile=1.3)
        lib.box(f"{name}_TieRear{z}", (xspan * 2 + 0.1, 0.12, w), (0, yspan, z), material="wood_weathered",
                coll_name=coll, parent=root, tile=1.3)
    # cap
    lib.box(name + "_Cap", (0.95, 0.85, 0.36), (0, 0, 14.2), material="wood_red", coll_name=coll, parent=root, tile=1.0,
            bevel=0.04 if lib.LOD == "hero" else 0.0)
    # jib / boom reaching out over the water (local -Y)
    pivot = (0, -0.15, 6.6)
    tip = (0, -8.2, 13.2)
    lib.box_between(name + "_Boom", pivot, tip, 0.24, 0.30, material="wood_teak", coll_name=coll, parent=root, tile=1.5)
    lib.box_between(name + "_BoomFoot", (0, 1.9, 1.4), pivot, 0.20, 0.24, material="wood_teak", coll_name=coll,
                    parent=root, tile=1.4)
    # stay ropes
    lib.rope(name + "_StayL", (0.35, -0.1, 13.95), (0.95, -1.9, 0.7), sag=0.15, radius=0.045, coll_name=coll,
             parent=root, n=12)
    lib.rope(name + "_StayR", (-0.35, -0.1, 13.95), (-0.95, -1.9, 0.7), sag=0.15, radius=0.045, coll_name=coll,
             parent=root, n=12)
    lib.rope(name + "_BoomStayA", (0, 0.35, 13.9), (0, -5.6, 12.1), sag=0.12, radius=0.045, coll_name=coll,
             parent=root, n=12)
    lib.rope(name + "_BoomStayB", (0, 0.35, 13.9), (0, -8.0, 13.15), sag=0.10, radius=0.045, coll_name=coll,
             parent=root, n=12)
    # hoist rope and cargo
    lib.curve_tube(name + "_Hoist", [(0, -8.15, 13.1), (0, -8.15, 9.2), (0, -8.15, 5.2)], 0.036, "rope", coll,
                   parent=root, bevel_res=1)
    lib.torus(name + "_Pulley", 0.26, 0.065, (0, -8.15, 13.15), rot=(0, math.pi / 2, 0), material="wood_weathered",
              coll_name=coll, parent=root, major_seg=18, minor_seg=6)
    # cargo net with crate hanging at the hoist end
    lib.box(name + "_HangingCrate", (1.0, 0.8, 0.72), (0, -8.15, 4.32), material="wood_weathered", coll_name=coll,
            parent=root, tile=1.1, bevel=0.025 if lib.LOD == "hero" else 0.0)
    for ix in (-0.38, 0.38):
        for iy in (-0.28, 0.28):
            lib.curve_tube(f"{name}_NetRope_{ix}_{iy}", [(ix, -8.15 + iy, 4.68), (0.05 * ix, -8.15 + 0.06 * iy, 5.2)],
                           0.024, "rope", coll, parent=root, bevel_res=1)
    # treadwheel on the south side of the crane
    wc = Vector((0.0, -2.85, 3.45))
    R = 1.62
    for sgn in (-1, 1):
        lib.torus(f"{name}_WheelRim{sgn}", R, 0.085, (wc.x, wc.y + sgn * 0.24, wc.z), rot=(math.pi / 2, 0, 0),
                  material="wood_teak", coll_name=coll, parent=root, major_seg=30, minor_seg=7)
        lib.torus(f"{name}_WheelInnerRim{sgn}", R - 0.28, 0.055, (wc.x, wc.y + sgn * 0.24, wc.z),
                  rot=(math.pi / 2, 0, 0), material="wood_teak", coll_name=coll, parent=root, major_seg=28, minor_seg=6)
    # spokes
    for k in range(8):
        a = k * math.pi / 4
        dx, dz = math.cos(a) * (R - 0.1), math.sin(a) * (R - 0.1)
        lib.box_between(f"{name}_Spoke{k}", (wc.x - dx, wc.y - 0.24, wc.z - dz), (wc.x + dx, wc.y - 0.24, wc.z + dz),
                        0.10, 0.08, material="wood_teak", coll_name=coll, parent=root, tile=1.0)
        lib.box_between(f"{name}_SpokeBack{k}", (wc.x - dx, wc.y + 0.24, wc.z - dz), (wc.x + dx, wc.y + 0.24, wc.z + dz),
                        0.10, 0.08, material="wood_teak", coll_name=coll, parent=root, tile=1.0)
    lib.cylinder(f"{name}_WheelHub", 0.20, 0.72, (wc.x, wc.y, wc.z), rot=(math.pi / 2, 0, 0), material="iron",
                 coll_name=coll, parent=root, segments=14, tile=0.6)
    # tread boards around the rim
    for k in range(26):
        a = math.tau * k / 26
        x, z = wc.x + math.cos(a) * (R - 0.03), wc.z + math.sin(a) * (R - 0.03)
        lib.box(f"{name}_Tread{k}", (0.34, 0.72, 0.055), (x, wc.y, z), rot=(0, -a + math.pi / 2, 0), material="wood_weathered",
                coll_name=coll, parent=root, tile=0.7)
    # wheel support A-frames
    for sgn in (-1, 1):
        lib.box_between(f"{name}_WheelSupportA{sgn}", (sgn * 0.55, wc.y - 0.45, 0.6), (sgn * 0.55, wc.y, wc.z), 0.20, 0.20,
                        material="wood_teak", coll_name=coll, parent=root, tile=1.2)
        lib.box_between(f"{name}_WheelSupportB{sgn}", (sgn * 0.55, wc.y + 0.45, 0.6), (sgn * 0.55, wc.y, wc.z), 0.20, 0.20,
                        material="wood_teak", coll_name=coll, parent=root, tile=1.2)
    # windlass drum & rope
    lib.cylinder(name + "_Windlass", 0.30, 1.7, (0, 1.25, 1.35), rot=(0, math.pi / 2, 0), material="wood_teak",
                 coll_name=coll, parent=root, segments=16, tile=1.0)
    for k in range(4):
        lib.torus(f"{name}_DrumRope{k}", 0.33, 0.045, (-0.45 + 0.30 * k, 1.25, 1.35), rot=(0, math.pi / 2, 0), material="rope",
                  coll_name=coll, parent=root, major_seg=18, minor_seg=5)
    # hanging lantern on the crane
    pf.make_lantern(name + "_Lantern", (0.36, -0.15, 13.6), scale=0.95, color="lantern_red", parent=root, coll_name=coll,
                    hang=0.4, tassel=True)
    if lib.LOD == "hero":
        lib.add_point_light("Crane_LanternGlow", (xc + 0.36, yc - 0.15, base_z + 12.5), energy=130, color=(1.0, 0.5, 0.24), radius=0.3)
    return root


def banner_pole(name, x, y, base_z=2.6, height=9.5, banner_mat="banner_citong", rot_z=0.0, banner_w=1.0,
                banner_h=4.2, color_banner=True, coll="PROPS_Signs"):
    root = lib.empty(name + "_ROOT", (x, y, base_z), (0, 0, rot_z), coll_name=coll)
    lib.cylinder(name + "_Base", 0.24, 0.35, (0, 0, 0.175), material="stone_flag", coll_name=coll, parent=root, segments=10,
                 tile=0.9)
    lib.cylinder(name + "_Pole", 0.07, height, (0, 0, height / 2 + 0.1), material="bamboo_dark", coll_name=coll,
                 parent=root, segments=10, tile=1.6)
    # horizontal rod
    lib.cylinder(name + "_CrossRod", 0.045, banner_w + 0.45, (0, 0, height - 0.25), rot=(0, math.pi / 2, 0),
                 material="bamboo_dark", coll_name=coll, parent=root, segments=8, tile=0.8)
    lib.cloth_panel(name + "_Banner", banner_w, banner_h, (0, 0, height - 0.28), material=banner_mat, coll_name=coll,
                    parent=root, nx=6, ny=12, amp=0.13, freq=1.7, phase=0.3, anchor="top")
    return root


def net_rack(name, loc, rot_deg=0.0, seed=0, coll="PROPS_Street"):
    """A simple drying rack with a fishing net and floats; adds texture to the quay."""
    root = lib.empty(name + "_ROOT", loc, (0, 0, math.radians(rot_deg)), coll_name=coll)
    for sgn in (-1, 1):
        lib.cylinder(f"{name}_Post{sgn}", 0.065, 2.6, (sgn * 1.7, 0, 1.3), material="bamboo_dark", coll_name=coll,
                     parent=root, segments=8, tile=0.8)
    lib.curve_tube(name + "_Rod", [(-1.85, 0, 2.55), (1.85, 0, 2.55)], 0.055, "bamboo_dark", coll, parent=root, bevel_res=1)
    # net as a sagging grid of thin ropes
    for k in range(9):
        x = -1.5 + 0.375 * k
        pts = [(x, 0, 2.5), (x * 0.94, 0.05 * math.sin(k), 1.3 + 0.2 * math.cos(k)), (x * 0.86, 0, 0.35 + 0.2 * abs(math.sin(k)))]
        lib.curve_tube(f"{name}_NetV{k}", pts, 0.015, "rope", coll, parent=root, bevel_res=1)
    for k in range(5):
        z = 2.30 - k * 0.42
        pts = [(x, 0.02 * math.sin(k + x), z - 0.12 * (1 - (x / 1.7) ** 2) + 0.25 * (k / 5.0) * (1 - (x / 1.7) ** 2))
               for x in [-1.6 + 3.2 * j / 10 for j in range(11)]]
        lib.curve_tube(f"{name}_NetH{k}", pts, 0.015, "rope", coll, parent=root, bevel_res=1)
    for k in range(4):
        lib.sphere(f"{name}_Float{k}", 0.12, (-1.2 + 0.8 * k, -0.04, 0.55 + 0.1 * math.sin(k)), material="dough",
                   coll_name=coll, parent=root, segments=12, rings=8)
    return root


def build_props():
    rng = random.Random(90210)
    # ------------------------------------------------------------------ crane
    build_crane()
    # ------------------------------------------------------------------ shop-front displays under the awnings
    displays = [
        ("Disp_W0", -96.2, 11.8, "tea", 9.5, 1001),
        ("Disp_W1", -85.9, 11.8, "porcelain", 9.8, 1002),
        ("Disp_W2", -75.2, 11.8, "spice", 10.0, 1003),
        ("Disp_W3", -64.7, 11.8, "silk", 9.4, 1004),
        ("Disp_W4", -55.5, 11.8, "food", 7.4, 1005),
        ("Disp_W5", -20.05, 11.8, "fan", 9.1, 1006),
        ("Disp_W6", -10.65, 11.8, "cargo", 8.1, 1007),
        ("Disp_E0", 28.7, 11.8, "porcelain", 8.6, 2001),
        ("Disp_E1", 39.1, 11.8, "spice", 10.6, 2002),
        ("Disp_E2", 50.5, 11.8, "food", 10.6, 2003),
        ("Disp_E3", 61.9, 11.8, "silk", 10.6, 2004),
        ("Disp_E4", 73.3, 11.8, "fan", 10.6, 2005),
        ("Disp_E5", 84.7, 11.8, "tea", 10.6, 2006),
        ("Disp_E6", 96.1, 11.8, "porcelain", 10.6, 2007),
        ("Disp_E7", 107.1, 11.8, "silk", 9.8, 2008),
    ]
    for name, xc, yf, kind, sw, seed in displays:
        shop_display(name, xc, yf, kind, sw, seed, width=min(sw * 0.58, 4.9), cloth_mat=("fabric_cream" if seed % 2 else None))
    # ------------------------------------------------------------------ free-standing market stalls
    stalls = [
        ("Stall_FoodWest", -44.5, 5.4, "food", 3001, "awning_red", 3.2),
        ("Stall_Fruit", -66.5, 5.9, "fruit", 3002, "awning_stripe", 2.9),
        ("Stall_Fish", 35.2, 5.8, "fish", 3003, "awning_stripe", 3.0),
        ("Stall_Porcelain", 43.8, 5.4, "porcelain", 3004, "awning_red", 3.2),
        ("Stall_Spice", 73.8, 5.8, "spice", 3005, "awning_stripe", 3.2),
        ("Stall_Tea", 98.5, 5.4, "tea", 3006, "awning_red", 3.1),
        ("Stall_Baskets", -22.0, 5.6, "baskets", 3007, "awning_red", 2.9),
        ("Stall_Fan", 17.8, 4.6, "fan", 3008, "awning_stripe", 3.1),
        ("Stall_FoodEast", 82.0, 3.4, "food", 3009, "awning_red", 3.2),
    ]
    for name, xc, yc, kind, seed, aw, w in stalls:
        market_stall(name, xc, yc, kind, seed, awning_mat=aw, width=w)
    # central street stalls (visible in the tour and through the arch)
    market_stall("Stall_Street_Food", 6.0, 24.5, "food", 3101, awning_mat="awning_red", width=3.0)
    market_stall("Stall_Street_Tea", 17.2, 31.0, "tea", 3102, awning_mat="awning_stripe", width=2.8)
    market_stall("Stall_Street_Fruit", 6.5, 52.0, "fruit", 3103, awning_mat="awning_red", width=2.8)

    # ------------------------------------------------------------------ cargo clusters on the open quay
    cargo_clusters = [
        ("Cargo_Q0", 18.2, 1.6, 5.0, 4001, 0, 1.0),
        ("Cargo_Q1", 27.2, 3.4, -18.0, 4002, 1, 1.0),
        ("Cargo_Q2", -20.2, 1.8, 8.0, 4003, 2, 1.0),
        ("Cargo_Q3", -29.0, 3.2, -6.0, 4004, 1, 0.95),
        ("Cargo_Q4", 48.5, 2.0, 10.0, 4005, 0, 0.9),
        ("Cargo_Q5", 58.5, 2.0, 4.0, 4006, 4, 0.9),
        ("Cargo_Q6", 90.5, 2.0, -8.0, 4007, 2, 0.9),
        ("Cargo_Q7", -84.0, 1.2, 10.0, 4008, 0, 0.9),
        ("Cargo_Q8", -48.0, 12.0, 90.0, 4009, 3, 0.85),
        ("Cargo_Q9", 104.0, 4.5, 5.0, 4010, 2, 0.9),
    ]
    for name, xc, yc, rot, seed, variant, sc in cargo_clusters:
        cargo_cluster(name, xc, yc, rot, seed, variant=variant, coll="PROPS_Cargo", scale=sc)
    # cargo staging on the main wharf
    wharf_clusters = [
        ("Cargo_W0", -14.8, -12.0, 2.0, 4101, 1, 0.85),
        ("Cargo_W1", -7.9, -21.8, -4.0, 4102, 4, 0.82),
        ("Cargo_W2", 11.3, -12.5, -2.0, 4103, 2, 0.82),
        ("Cargo_W3", 0.4, -11.8, 6.0, 4104, 0, 0.82),
    ]
    for name, xc, yc, rot, seed, variant, sc in wharf_clusters:
        cargo_cluster(name, xc, yc, rot, seed, variant=variant, coll="PROPS_Cargo", scale=sc)
    # east pier and west landing cargo
    for name, xc, yc, rot, seed, variant, sc in [
        ("Cargo_EastPier0", 55.8, -9.3, 4.0, 4201, 0, 0.82),
        ("Cargo_EastPier1", 67.4, -11.0, -10.0, 4202, 1, 0.82),
        ("Cargo_EastPier2", 57.0, -14.5, 90.0, 4203, 3, 0.8),
        ("Cargo_WestLanding0", -81.5, -8.2, 0.0, 4301, 2, 0.82),
        ("Cargo_WestLanding1", -73.8, -8.5, 8.0, 4302, 4, 0.8),
    ]:
        cargo_cluster(name, xc, yc, rot, seed, variant=variant, coll="PROPS_Cargo", scale=sc)
    # ------------------------------------------------------------------ carts
    handcart("Cart_Quay0", (24.4, 6.4, 2.62), 155.0, seed=4401)
    handcart("Cart_Quay1", (-38.2, 2.2, 2.62), 20.0, seed=4402)
    handcart("Cart_Quay2", (78.2, 1.8, 2.62), -15.0, seed=4403)
    handcart("Cart_Wharf", (-15.2, -18.8, 2.62), 62.0, seed=4404, loaded=False)
    handcart("Cart_EastPier", (64.0, -8.3, 2.62), 12.0, seed=4405)
    # timber piles
    cargo_cluster("Timber_Quay", -64.0, 2.8, 90.0, 4501, variant=3, coll="PROPS_Cargo", scale=0.9)
    cargo_cluster("Timber_EastPier", 69.0, -14.6, 90.0, 4502, variant=3, coll="PROPS_Cargo", scale=0.82)
    # rope coils, nets
    net_rack("NetRack_Quay", (38.5, -1.4, 2.6), rot_deg=8.0, seed=4601)
    net_rack("NetRack_East", (66.0, -2.0, 2.6), rot_deg=-10.0, seed=4602)
    pf.rope_coil("RopePile_Quay0", (12.5, 6.0, 2.63), radius=0.65, turns=5.0, coll_name="PROPS_Cargo")
    pf.rope_coil("RopePile_Wharf", (-17.2, -9.0, 2.63), radius=0.56, turns=4.5, coll_name="PROPS_Cargo")

    # ------------------------------------------------------------------ lantern posts along the waterfront
    posts = [
        (-100.0, -2.25), (-79.0, -2.25), (-58.0, -2.25), (-26.2, -2.25), (-5.4, -2.25),
        (25.0, -2.25), (48.2, -2.25), (75.0, -2.25), (99.0, -2.25), (113.0, -2.25),
    ]
    for i, (x, y) in enumerate(posts):
        lantern_post(f"LampPost_Quay{i}", x, y, arm_dir=1.0, banner_mat=("banner_citong" if i % 3 == 0 else None))
    wharf_posts = [(-18.6, -26.6), (-8.8, -26.6), (11.7, -26.6)]
    for i, (x, y) in enumerate(wharf_posts):
        lantern_post(f"LampPost_Wharf{i}", x, y, height=3.6, arm_dir=1.0, banner_mat=("banner_shunfeng" if i == 1 else None))
    for i, (x, y) in enumerate([(52.5, -19.4), (69.5, -19.4), (-83.8, -14.4), (-71.8, -14.4)]):
        lantern_post(f"LampPost_Pier{i}", x, y, height=3.5, lantern_scale=0.74)
    # lantern swags between posts along the quay
    for i in range(len(posts) - 1):
        x1, y1 = posts[i]
        x2, y2 = posts[i + 1]
        # leave gaps for big features / to avoid too many mini lanterns
        if i in (2, 6):
            continue
        p1 = (x1, y1, 2.6 + 3.85)
        p2 = (x2, y2, 2.6 + 3.85)
        small_swag_lanterns(f"Swag_Quay{i}", p1, p2, sag=0.85, count=3 if lib.LOD == "hero" else 2, scale=0.36)
    # two swags across the main wharf
    small_swag_lanterns("Swag_Wharf0", (-18.6, -26.6, 6.2), (-8.8, -26.6, 6.2), sag=0.55, count=2, scale=0.34)
    small_swag_lanterns("Swag_Wharf1", (-8.8, -26.6, 6.2), (11.7, -26.6, 6.2), sag=0.85, count=3, scale=0.34)
    # festive strings of paper lanterns across the market street
    for i, yy in enumerate((17.5, 28.0, 39.0, 52.5, 64.0, 76.5)):
        small_swag_lanterns(f"Swag_Street{i}", (3.2, yy, 8.6), (20.9, yy, 8.6), sag=0.95,
                            count=3 if lib.LOD == "hero" else 2, scale=0.40)
    # two long swags along the waterfront before the 市舶司
    small_swag_lanterns("Swag_ShibosiA", (-52.0, -1.8, 6.9), (-38.0, -1.8, 6.9), sag=0.75, count=3, scale=0.4)
    small_swag_lanterns("Swag_ShibosiB", (-38.0, -1.8, 6.9), (-22.0, -1.8, 6.9), sag=0.75, count=3, scale=0.4)
    # ------------------------------------------------------------------ tall banner poles
    for name, x, y, mat, rz, h in [
        ("BannerPole_QuayW", -52.8, -0.8, "banner_citong", 0.0, 9.6),
        ("BannerPole_QuayE", 45.0, -0.7, "banner_shunfeng", 0.0, 9.2),
        ("BannerPole_Wharf", -19.2, -25.4, "banner_citong", 0.35, 8.4),
        ("BannerPole_EastPier", 51.0, -18.6, "banner_shunfeng", 0.1, 8.6),
        ("BannerPole_WestLanding", -84.8, -13.8, "banner_quan", -0.2, 8.0),
    ]:
        banner_pole(name, x, y, height=h, banner_mat=mat, rot_z=rz, banner_w=1.1, banner_h=min(4.6, h * 0.46))
    # ------------------------------------------------------------------ extra low props: barrels, jars, baskets, sacks near the water
    extra = [
        ("Extra_Barrel0", 4.0, -1.6, 2.62), ("Extra_Barrel1", 5.0, -1.8, 2.62),
        ("Extra_Basket0", -30.5, 1.2, 2.62), ("Extra_Basket1", 64.5, 1.0, 2.62),
        ("Extra_Jars0", -41.0, 1.2, 2.62), ("Extra_Jars1", 84.0, 0.7, 2.62),
    ]
    pf.barrel(extra[0][0], (extra[0][1], extra[0][2] + 0.0, extra[0][3]), radius=0.42, height=0.95)
    pf.barrel(extra[1][0], (extra[1][1], extra[1][2], extra[1][3]), radius=0.38, height=0.86)
    pf.basket(extra[2][0], (extra[2][1], extra[2][2], extra[2][3]), radius=0.45, height=0.40, content="grain",
              content_material="dough", coll_name="PROPS_Cargo", seed=71)
    pf.basket(extra[3][0], (extra[3][1], extra[3][2], extra[3][3]), radius=0.42, height=0.38, content="spice",
              content_material="spice_red", coll_name="PROPS_Cargo", seed=72)
    pf.jar_cluster(extra[4][0], (extra[4][1], extra[4][2], extra[4][3]), coll_name="PROPS_Cargo", seed=73, count=4,
                   spread=0.7, scale=1.05)
    pf.jar_cluster(extra[5][0], (extra[5][1], extra[5][2], extra[5][3]), coll_name="PROPS_Cargo", seed=74, count=3,
                   spread=0.5, scale=0.95)
    # ------------------------------------------------------------------ food-stall smoke
    for i, (x, y, z) in enumerate([(-44.5, 5.4, 5.9), (82.0, 3.4, 5.9), (6.0, 24.5, 5.9), (50.5, 10.4, 6.0)]):
        puff = ("smoke_puff_%d.png" % i)
        # billboard cards are simple textured quads; material created in harbor_lib
        for j, (dx, dz, w) in enumerate([(0.0, 0.0, 1.1), (0.4, 0.55, 1.5), (-0.2, 1.15, 1.9)]):
            lib.plane(f"Smoke_{i}_{j}", w, w * 1.25, (x + dx, y - 0.35, z + dz + w * 0.6), rot=(0, 0, rng.uniform(-0.3, 0.3)),
                      material="smoke_volume", coll_name="FX")
