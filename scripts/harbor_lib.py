"""Shared modelling, material and scene helpers for the Zayton Harbour build."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
TEX_DIR = ROOT / "textures"
SCRIPTS_DIR = ROOT / "scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

LOD = "hero"          # 'hero' or 'web'
DETAIL = 1.0          # 1.0 = hero, ~0.55 = web
WEB_TEXTURES = False
COLL = {}
MATS = {}
MAT_SPECS = {}

WATER_Z = 0.0
QUAY_Z = 2.6
QUAY_FRONT_Y = -4.0
WHARF_X0, WHARF_X1 = -20.0, 14.0
WHARF_Y0 = -28.5


# ---------------------------------------------------------------------------
# Small maths helpers
# ---------------------------------------------------------------------------
def srgb(r, g=None, b=None):
    if g is None:
        r, g, b = r
    def f(c):
        c = c / 255.0 if c > 1.0 else c
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), 1.0)


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0 + 1e-12)))
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, a, b):
    return max(a, min(b, x))


def R(seed):
    return random.Random(seed)


# ---------------------------------------------------------------------------
# Collections
# ---------------------------------------------------------------------------
def init_collections():
    names = [
        "ARCH_Quay", "ARCH_Buildings", "ARCH_City", "ARCH_Gates", "ARCH_Pagodas",
        "ARCH_Hills", "SHIP_Main", "SHIP_Rigging", "SHIP_Other", "SHIP_Small",
        "PROPS_Cargo", "PROPS_Street", "PROPS_Lanterns", "PROPS_Crane", "PROPS_Signs",
        "NATURE_Trees", "NATURE_Plants", "NATURE_Birds", "PEOPLE", "WATER", "FX",
        "LIGHTS", "CAMERAS", "HELPERS", "DETAILS_WEB_SKIP",
    ]
    for n in names:
        c = bpy.data.collections.get(n)
        if c is None:
            c = bpy.data.collections.new(n)
            bpy.context.scene.collection.children.link(c)
        COLL[n] = c
        c.hide_render = False
        c.hide_viewport = False
    return COLL


def coll(name):
    if name in COLL:
        return COLL[name]
    raise KeyError(f"Unknown collection {name}")


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), coll_name="HELPERS", parent=None, scale=(1, 1, 1)):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = 0.6
    coll(coll_name).objects.link(ob)
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    return ob


# ---------------------------------------------------------------------------
# Material library
# ---------------------------------------------------------------------------
_PBR_SPECS = {
    # name: (texture prefix, has roughness, has normal, roughness default)
    "wood_weathered": ("wood_weathered", True, True, 0.7),
    "wood_red": ("wood_red", True, True, 0.55),
    "wood_deck": ("wood_deck", True, True, 0.7),
    "wood_teak": ("wood_teak", True, True, 0.62),
    "stone_blocks": ("stone_blocks", True, True, 0.8),
    "stone_flag": ("stone_flag", True, True, 0.8),
    "roof_tile": ("roof_tile", True, True, 0.62),
    "red_brick": ("red_brick", True, True, 0.82),
    "lime_plaster": ("lime_plaster", True, True, 0.85),
    "burlap": ("burlap", True, True, 0.92),
    "fabric_red": ("fabric_red", True, True, 0.85),
    "fabric_indigo": ("fabric_indigo", True, True, 0.86),
    "fabric_cream": ("fabric_cream", True, True, 0.88),
    "fabric_teal": ("fabric_teal", True, True, 0.85),
    "fabric_ochre": ("fabric_ochre", True, True, 0.86),
    "fabric_black": ("fabric_black", True, True, 0.88),
    "awning_stripe": ("awning_stripe", True, True, 0.9),
    "awning_red": ("awning_red", True, True, 0.9),
    "rope": ("rope", True, True, 0.82),
    "bark": ("bark", True, True, 0.88),
    "ceramic_blue": ("ceramic_blue", True, True, 0.18),
    "celadon": ("celadon", True, True, 0.2),
    "bronze": ("bronze", True, True, 0.42),
    "iron": ("iron", True, True, 0.6),
    "ground_grass": ("ground_grass", True, True, 0.9),
    "cliff_rock": ("cliff_rock", True, True, 0.82),
}

_IMAGE_MATS = {
    # name: (texture, roughness, metallic, emission texture, emission strength)
    "sail_main": ("sail_main", 0.82, 0.0, None, 0.0),
    "sail_plain": ("sail_plain", 0.82, 0.0, None, 0.0),
    "sail_red": ("sail_red", 0.82, 0.0, None, 0.0),
    "lantern_red": ("lantern_red", 0.45, 0.0, "lantern_red_emit", 7.0),
    "lantern_gold": ("lantern_gold", 0.45, 0.0, "lantern_gold_emit", 7.0),
    "plaque_shibosi": ("plaque_shibosi", 0.58, 0.0, None, 0.0),
    "plaque_citong_city": ("plaque_citong_city", 0.58, 0.0, None, 0.0),
    "sign_citong_silk": ("sign_citong_silk", 0.58, 0.0, None, 0.0),
    "sign_dehua_ware": ("sign_dehua_ware", 0.58, 0.0, None, 0.0),
    "sign_anxi_tea": ("sign_anxi_tea", 0.58, 0.0, None, 0.0),
    "sign_spice": ("sign_spice", 0.58, 0.0, None, 0.0),
    "sign_fanhuo": ("sign_fanhuo", 0.58, 0.0, None, 0.0),
    "sign_tavern": ("sign_tavern", 0.58, 0.0, None, 0.0),
    "sign_haihuo": ("sign_haihuo", 0.58, 0.0, None, 0.0),
    "banner_citong": ("banner_citong", 0.85, 0.0, None, 0.0),
    "banner_shunfeng": ("banner_shunfeng", 0.85, 0.0, None, 0.0),
    "banner_quan": ("banner_quan", 0.85, 0.0, None, 0.0),
    "banner_flag_stripe": ("banner_flag_stripe", 0.85, 0.0, None, 0.0),
    "flag_citong": ("flag_citong", 0.85, 0.0, None, 0.0),
    "flag_shunfeng": ("flag_shunfeng", 0.85, 0.0, None, 0.0),
    "label_ci": ("label_ci", 0.82, 0.0, None, 0.0),
    "label_cha": ("label_cha", 0.82, 0.0, None, 0.0),
    "label_si": ("label_si", 0.82, 0.0, None, 0.0),
    "label_xiang": ("label_xiang", 0.82, 0.0, None, 0.0),
    "label_bo": ("label_bo", 0.82, 0.0, None, 0.0),
    "crate_atlas": ("crate_atlas", 0.82, 0.0, None, 0.0),
    "smoke": ("smoke", 1.0, 0.0, None, 0.0),
    "foam": ("foam", 0.8, 0.0, None, 0.0),
}

_LEAF_MATS = {
    "leaf_banyan": "leaf_banyan.png",
    "leaf_banyan_dark": "leaf_banyan_dark.png",
    "leaf_flame": "leaf_flame.png",
    "leaf_palm": "leaf_palm.png",
}

_FLAT_COLORS = {
    # sRGB 0-255 values, roughness, metallic, emission strength
    "window_glow": ((255, 168, 82), 0.6, 0.0, 2.2),
    "window_dim": ((188, 108, 48), 0.6, 0.0, 0.7),
    "lantern_core": ((255, 150, 55), 0.4, 0.0, 12.0),
    "smoke_light": ((180, 170, 160), 1.0, 0.0, 0.0),
    "skin_1": ((196, 146, 106), 0.62, 0.0, 0.0),
    "skin_2": ((162, 112, 76), 0.62, 0.0, 0.0),
    "skin_3": ((126, 86, 58), 0.62, 0.0, 0.0),
    "hair_black": ((20, 17, 15), 0.55, 0.0, 0.0),
    "straw": ((176, 142, 82), 0.85, 0.0, 0.0),
    "straw_dark": ((116, 88, 48), 0.85, 0.0, 0.0),
    "bamboo": ((150, 142, 76), 0.6, 0.0, 0.0),
    "bamboo_dark": ((92, 82, 42), 0.65, 0.0, 0.0),
    "gold": ((196, 150, 60), 0.3, 1.0, 0.0),
    "brass": ((150, 112, 52), 0.38, 1.0, 0.0),
    "ink": ((16, 14, 12), 0.7, 0.0, 0.0),
    "paper": ((212, 196, 160), 0.9, 0.0, 0.0),
    "white_porcelain": ((224, 222, 214), 0.15, 0.0, 0.0),
    "green_porcelain": ((110, 146, 124), 0.16, 0.0, 0.0),
    "brown_glaze": ((87, 56, 34), 0.22, 0.0, 0.0),
    "black_glaze": ((22, 20, 18), 0.15, 0.0, 0.0),
    "blue_glaze": ((44, 78, 128), 0.18, 0.0, 0.0),
    "spice_red": ((162, 48, 28), 0.85, 0.0, 0.0),
    "spice_yellow": ((210, 154, 38), 0.85, 0.0, 0.0),
    "spice_brown": ((94, 60, 32), 0.85, 0.0, 0.0),
    "spice_dark": ((46, 32, 24), 0.85, 0.0, 0.0),
    "spice_green": ((86, 96, 42), 0.85, 0.0, 0.0),
    "tea_green": ((64, 82, 36), 0.8, 0.0, 0.0),
    "silk_red": ((152, 34, 28), 0.48, 0.0, 0.0),
    "silk_gold": ((190, 146, 58), 0.46, 0.0, 0.0),
    "silk_blue": ((36, 66, 112), 0.46, 0.0, 0.0),
    "silk_green": ((46, 104, 84), 0.46, 0.0, 0.0),
    "silk_pink": ((180, 104, 100), 0.48, 0.0, 0.0),
    "silk_cream": ((208, 188, 148), 0.48, 0.0, 0.0),
    "brick_dust": ((110, 72, 50), 0.9, 0.0, 0.0),
    "earth": ((86, 68, 46), 0.95, 0.0, 0.0),
    "moss": ((58, 68, 32), 0.95, 0.0, 0.0),
    "dull_green": ((72, 82, 48), 0.9, 0.0, 0.0),
    "dull_blue": ((48, 62, 76), 0.88, 0.0, 0.0),
    "dull_brown": ((96, 70, 48), 0.9, 0.0, 0.0),
    "dull_white": ((176, 168, 150), 0.9, 0.0, 0.0),
    "charcoal": ((34, 32, 30), 0.85, 0.0, 0.0),
    "leaf_bright": ((92, 120, 48), 0.7, 0.0, 0.0),
    "flower_red": ((200, 58, 36), 0.7, 0.0, 0.0),
    "flower_yellow": ((224, 178, 62), 0.7, 0.0, 0.0),
    "fish": ((150, 144, 130), 0.5, 0.0, 0.0),
    "meat": ((128, 52, 40), 0.65, 0.0, 0.0),
    "dough": ((208, 180, 130), 0.8, 0.0, 0.0),
    "water_dark": ((14, 36, 40), 0.1, 0.0, 0.0),
    "hill_far": ((62, 78, 78), 0.95, 0.0, 0.0),
    "hill_mid": ((52, 68, 58), 0.95, 0.0, 0.0),
    "hill_near": ((58, 72, 46), 0.95, 0.0, 0.0),
    "earth_red": ((96, 68, 50), 0.95, 0.0, 0.0),
    "white_lacquer": ((206, 194, 168), 0.5, 0.0, 0.0),
    "cinnabar": ((158, 42, 28), 0.5, 0.0, 0.0),
    "mountain_1": ((105, 118, 128), 0.95, 0.0, 0.0),
    "mountain_2": ((78, 92, 104), 0.95, 0.0, 0.0),
    "mountain_3": ((56, 72, 82), 0.95, 0.0, 0.0),
    "mountain_4": ((42, 58, 62), 0.95, 0.0, 0.0),
}


def _img(filename, color=True):
    path = None
    if WEB_TEXTURES:
        cand = TEX_DIR / "web" / filename
        if cand.exists():
            path = cand
    if path is None:
        path = TEX_DIR / filename
    if not path.exists():
        print("  [warn] missing texture", path)
        img = bpy.data.images.new(filename, 4, 4)
    else:
        img = bpy.data.images.load(str(path), check_existing=True)
    try:
        img.colorspace_settings.name = "sRGB" if color else "Non-Color"
    except Exception:
        pass
    return img


def _tex_node(nt, img, label, loc, is_color=True):
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = img
    n.label = label
    n.location = loc
    n.interpolation = "Linear"
    if not is_color:
        img.colorspace_settings.name = "Non-Color"
    return n


def _new_mat(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    MATS[name] = mat
    return mat, nt, bsdf


def build_materials(web=False):
    """Create every material.  web=True simplifies a few expensive materials."""
    global WEB_TEXTURES
    WEB_TEXTURES = bool(web)
    # PBR families
    for name, (prefix, has_r, has_n, default_r) in _PBR_SPECS.items():
        mat, nt, bsdf = _new_mat(name)
        base = _tex_node(nt, _img(f"{prefix}_basecolor.jpg", True), "Base Color", (-420, 200))
        nt.links.new(base.outputs["Color"], bsdf.inputs["Base Color"])
        if has_r:
            rgh = _tex_node(nt, _img(f"{prefix}_roughness.jpg", False), "Roughness", (-420, -40), False)
            nt.links.new(rgh.outputs["Color"], bsdf.inputs["Roughness"])
        else:
            bsdf.inputs["Roughness"].default_value = default_r
        if has_n and not web:
            nfile = f"{prefix}_normal.png"
            if web and (TEX_DIR / "web" / f"{prefix}_normal.jpg").exists():
                nfile = f"{prefix}_normal.jpg"
            nrm = _tex_node(nt, _img(nfile, False), "Normal", (-720, -320), False)
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.location = (-380, -300)
            nm.inputs["Strength"].default_value = 1.0
            nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        elif has_n and web:
            # keep normal maps for the web model: they are what sells PBR in WebGL
            nfile = f"{prefix}_normal.jpg"
            nrm = _tex_node(nt, _img(nfile, False), "Normal", (-720, -320), False)
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.location = (-380, -300)
            nm.inputs["Strength"].default_value = 1.0
            nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        if name in ("bronze", "gold_like"):
            bsdf.inputs["Metallic"].default_value = 1.0
        if name in ("ceramic_blue", "celadon"):
            bsdf.inputs["Coat Weight"].default_value = 0.45
            bsdf.inputs["Coat Roughness"].default_value = 0.05
        mat.use_backface_culling = True

    # Image-driven special materials
    for name, (prefix, rgh, metal, emit, estr) in _IMAGE_MATS.items():
        mat, nt, bsdf = _new_mat(name)
        is_special = name in ("crate_atlas", "smoke", "foam")
        if name == "crate_atlas":
            base_path = "crate_atlas.jpg"
        elif name in ("smoke", "foam"):
            base_path = "smoke.png" if name == "smoke" else "foam.png"
        elif name.startswith(("plaque_", "sign_", "banner_", "label_", "flag_")):
            base_path = f"{name}.jpg"
        else:
            base_path = f"{prefix}_basecolor.jpg"
        base = _tex_node(nt, _img(base_path, True), "Base Color", (-420, 200))
        if name in ("smoke", "foam"):
            nt.links.new(base.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(base.outputs["Alpha"], bsdf.inputs["Alpha"])
            bsdf.inputs["Roughness"].default_value = 1.0
            if name == "smoke":
                bsdf.inputs["Base Color"].default_value = srgb(180, 170, 160)
                # emission is not needed, diffuse+slight translucency via alpha
            try:
                mat.surface_render_method = "DITHERED"
            except Exception:
                pass
            try:
                mat.blend_method = "CLIP"
            except Exception:
                pass
            mat.use_backface_culling = False
            mat.use_transparent_shadow = True
            try:
                mat.shadow_method = "HASHED"
            except Exception:
                pass
            continue
        if name == "crate_atlas":
            nt.links.new(base.outputs["Color"], bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = rgh
            mat.use_backface_culling = True
            continue
        nt.links.new(base.outputs["Color"], bsdf.inputs["Base Color"])
        p = prefix
        rpath = TEX_DIR / f"{p}_roughness.jpg"
        npath = TEX_DIR / f"{p}_normal.png"
        if rpath.exists() and name not in ("plaque_shibosi",):
            if not name.startswith(("sign_", "banner_", "label_", "flag_")):
                rghn = _tex_node(nt, _img(f"{p}_roughness.jpg", False), "Roughness", (-420, -40), False)
                nt.links.new(rghn.outputs["Color"], bsdf.inputs["Roughness"])
            else:
                bsdf.inputs["Roughness"].default_value = rgh
        else:
            bsdf.inputs["Roughness"].default_value = rgh
        if npath.exists() and not name.startswith(("sign_", "banner_", "label_", "flag_")):
            nname = f"{p}_normal.png"
            if WEB_TEXTURES and (TEX_DIR / "web" / f"{p}_normal.jpg").exists():
                nname = f"{p}_normal.jpg"
            nrm = _tex_node(nt, _img(nname, False), "Normal", (-720, -320), False)
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.location = (-380, -300)
            nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        if emit:
            en = _tex_node(nt, _img(f"{emit}.jpg", True), "Emission", (-420, -280))
            nt.links.new(en.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = estr
        mat.use_backface_culling = name in ("plaque_shibosi",) or name.startswith("label_")
        if name.startswith(("sign_", "banner_", "sail_", "flag_")):
            mat.use_backface_culling = False

    # Leaf cards
    for name, fname in _LEAF_MATS.items():
        mat, nt, bsdf = _new_mat(name)
        img = _img(fname, True)
        tex = _tex_node(nt, img, "Leaf", (-420, 160))
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        bsdf.inputs["Roughness"].default_value = 0.62
        # soft translucency for backlit foliage
        try:
            bsdf.inputs["Subsurface Weight"].default_value = 0.05
            bsdf.inputs["Subsurface Radius"].default_value = (0.1, 0.2, 0.05)
        except Exception:
            pass
        mat.use_backface_culling = False
        try:
            mat.surface_render_method = "DITHERED"
        except Exception:
            pass
        try:
            mat.blend_method = "HASHED"
        except Exception:
            pass
        try:
            mat.shadow_method = "HASHED"
        except Exception:
            pass
        mat.use_transparent_shadow = True

    # Flat colour materials
    for name, (rgb, rgh, metal, estr) in _FLAT_COLORS.items():
        mat, nt, bsdf = _new_mat(name)
        bsdf.inputs["Base Color"].default_value = srgb(*rgb)
        bsdf.inputs["Roughness"].default_value = rgh
        bsdf.inputs["Metallic"].default_value = metal
        if estr > 0:
            bsdf.inputs["Emission Color"].default_value = srgb(*rgb)
            bsdf.inputs["Emission Strength"].default_value = estr
        mat.use_backface_culling = False

    # Special materials that need a little extra love
    make_water_material(web=web)
    make_people_robes()
    make_sail_variants()
    make_smoke_material()
    if web:
        # glTF/WebGL needs double-sided cloth, roof and leaf surfaces (many meshes
        # are single-layer shells); export everything double-sided for safety.
        for m in MATS.values():
            m.use_backface_culling = False
    return MATS


def make_water_material(web=False):
    mat, nt, bsdf = _new_mat("water_cycles")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.052, 0.060, 1)
    bsdf.inputs["Roughness"].default_value = 0.055
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Coat Weight"].default_value = 0.25
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1100, -200)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-900, -200)
    mp.inputs["Scale"].default_value = (0.045, 0.035, 0.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-680, -120)
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    noise2 = nt.nodes.new("ShaderNodeTexNoise")
    noise2.location = (-680, -420)
    noise2.inputs["Scale"].default_value = 8.0
    noise2.inputs["Detail"].default_value = 3.0
    noise2.inputs["Roughness"].default_value = 0.6
    mp2 = nt.nodes.new("ShaderNodeMapping")
    mp2.location = (-900, -480)
    mp2.inputs["Scale"].default_value = (0.11, 0.16, 0.0)
    mp2.inputs["Rotation"].default_value = (0, 0, 0.5)
    nt.links.new(tc.outputs["Object"], mp2.inputs["Vector"])
    nt.links.new(mp2.outputs["Vector"], noise2.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "ADD"
    mix.inputs["Fac"].default_value = 0.38
    mix.location = (-430, -260)
    nt.links.new(noise.outputs["Fac"], mix.inputs["Color1"])
    nt.links.new(noise2.outputs["Fac"], mix.inputs["Color2"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-150, -260)
    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.35
    nt.links.new(mix.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    # a little warm scattering tint in the water highlights
    bsdf.inputs["Specular IOR Level"].default_value = 0.6
    mat.use_backface_culling = False
    return mat


def make_smoke_material():
    # translucent billboard smoke for the food stalls
    name = "smoke_volume"
    if name in MATS:
        return MATS[name]
    mat, nt, bsdf = _new_mat(name)
    img = _img("smoke.png", True)
    tex = _tex_node(nt, img, "Smoke", (-420, 160))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Emission Color"].default_value = srgb(170, 160, 150)
    bsdf.inputs["Emission Strength"].default_value = 0.12
    mat.use_backface_culling = False
    try:
        mat.surface_render_method = "DITHERED"
    except Exception:
        pass
    try:
        mat.blend_method = "HASHED"
    except Exception:
        pass
    mat.use_transparent_shadow = True
    return mat


def make_people_robes():
    """Slightly translucent hem variants are not needed; ensure cloth materials exist."""
    return


def make_sail_variants():
    # Back-face duplicate colours read better when sails are lit from behind;
    # the same material is double sided, which is enough for both renders and glTF.
    return


def mat(name):
    m = MATS.get(name)
    if m is None:
        raise KeyError(f"Unknown material {name!r}")
    return m


# ---------------------------------------------------------------------------
# Mesh & UV helpers
# ---------------------------------------------------------------------------
def _link_mesh(ob, coll_name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    coll(coll_name).objects.link(ob)
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    return ob


def uv_box_mesh(mesh, tile=1.0, offset=(0.0, 0.0)):
    if tile <= 0:
        tile = 1.0
    uv = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            co = mesh.vertices[vi].co
            if az >= ax and az >= ay:
                u, v = co.x, co.y
            elif ay >= ax:
                u, v = co.x, co.z
            else:
                u, v = co.y, co.z
            uv.data[li].uv = (u / tile + offset[0], v / tile + offset[1])
    return uv


def mesh_obj(name, verts, faces, material, coll_name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0),
             scale=(1, 1, 1), smooth=False, tile=1.0, uv=None, bevel=0.0, bevel_segs=2,
             uv_offset=(0.0, 0.0), flat_faces=None, recalc=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
    if uv is not None:
        layer = mesh.uv_layers.new(name="UVMap")
        for poly in mesh.polygons:
            for li in poly.loop_indices:
                vi = mesh.loops[li].vertex_index
                layer.data[li].uv = uv[vi]
    else:
        uv_box_mesh(mesh, tile, uv_offset)
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    if flat_faces:
        for idx in flat_faces:
            if 0 <= idx < len(mesh.polygons):
                mesh.polygons[idx].use_smooth = False
    if material:
        mesh.materials.append(mat(material))
    if bevel > 0:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=bevel_segs, profile=0.5,
                        affect="EDGES", clamp_overlap=True, loop_slide=True)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv_box_mesh(mesh, tile, uv_offset)
        if smooth:
            for p in mesh.polygons:
                p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    _link_mesh(ob, coll_name, parent, loc, rot, scale)
    return ob


def box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), material="wood_weathered", coll_name="PROPS_Street",
        parent=None, tile=1.0, bevel=0.0, bevel_segs=2, uv_offset=(0.0, 0.0), origin="center",
        smooth=False):
    sx, sy, sz = size
    ox, oy, oz = (0, 0, 0) if origin == "center" else (0, 0, sz / 2.0)
    verts = [
        (-sx / 2, -sy / 2, -sz / 2 + oz), (sx / 2, -sy / 2, -sz / 2 + oz),
        (sx / 2, sy / 2, -sz / 2 + oz), (-sx / 2, sy / 2, -sz / 2 + oz),
        (-sx / 2, -sy / 2, sz / 2 + oz), (sx / 2, -sy / 2, sz / 2 + oz),
        (sx / 2, sy / 2, sz / 2 + oz), (-sx / 2, sy / 2, sz / 2 + oz),
    ]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return mesh_obj(name, verts, faces, material, coll_name, parent, loc, rot, smooth=smooth, tile=tile,
                    bevel=bevel, bevel_segs=bevel_segs, uv_offset=uv_offset)


def box_between(name, p1, p2, width, height, material="wood_weathered", coll_name="PROPS_Street",
                parent=None, tile=1.0, bevel=0.0, thickness=None, roll=0.0, origin="center"):
    """A rectangular beam running between two points (p1 -> p2)."""
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    L = d.length
    if L < 1e-6:
        L = 1e-4
        d = Vector((0, 0, L))
    if thickness is None:
        thickness = width
    ob = box(name, (width, thickness, L), (0, 0, 0), material=material, coll_name=coll_name, tile=tile,
             bevel=bevel)
    q = d.to_track_quat("Z", "Y")
    if roll:
        q = q @ Euler((0, 0, roll), "XYZ").to_quaternion()
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = q
    ob.location = (p1 + p2) * 0.5
    if parent is not None:
        ob.parent = parent
    return ob


def cylinder(name, radius, depth, loc=(0, 0, 0), rot=(0, 0, 0), radius2=None, material="wood_weathered",
             coll_name="PROPS_Street", parent=None, segments=16, tile=1.0, smooth=True, caps=True,
             uv_offset=(0.0, 0.0), top_caps=True, bottom_caps=True):
    if radius2 is None:
        radius2 = radius
    seg = max(3, segments)
    hz = depth / 2.0
    verts = []
    for j in range(seg):
        a = math.tau * j / seg
        verts.append((math.cos(a) * radius, math.sin(a) * radius, -hz))
    for j in range(seg):
        a = math.tau * j / seg
        verts.append((math.cos(a) * radius2, math.sin(a) * radius2, hz))
    faces = []
    flat_faces = []
    for j in range(seg):
        j2 = (j + 1) % seg
        faces.append((j, j2, seg + j2, seg + j))
    if caps:
        if bottom_caps:
            faces.append(tuple(reversed(range(seg))))
        if top_caps:
            faces.append(tuple(range(seg, 2 * seg)))
    ob = mesh_obj(name, verts, faces, material, coll_name, parent, loc, rot, smooth=False, tile=tile,
                  uv_offset=uv_offset)
    mesh = ob.data
    if smooth:
        for p in mesh.polygons[:seg]:
            p.use_smooth = True
    return ob


def cylinder_between(name, p1, p2, r1, r2=None, material="wood_weathered", coll_name="PROPS_Street",
                     parent=None, segments=16, tile=1.0, smooth=True, caps=True):
    """Tapered cylinder running from p1 to p2 (local coords when parent is supplied)."""
    if r2 is None:
        r2 = r1
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    length = d.length
    if length < 1e-6:
        length = 1e-4
        d = Vector((0, 0, length))
    ob = cylinder(name, r1, length, (0, 0, 0), radius2=r2, material=material, coll_name=coll_name,
                  parent=parent, segments=segments, tile=tile, smooth=smooth, caps=caps)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    ob.location = (p1 + p2) * 0.5
    return ob


def sphere(name, radius, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), material="skin_1",
           coll_name="PROPS_Street", parent=None, segments=16, rings=10, tile=0.6, smooth=True,
           uv_offset=(0.0, 0.0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=max(6, int(segments * DETAIL)), v_segments=max(4, int(rings * DETAIL)),
                              radius=radius)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    uv_box_mesh(mesh, tile, uv_offset)
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    if material:
        mesh.materials.append(mat(material))
    ob = bpy.data.objects.new(name, mesh)
    _link_mesh(ob, coll_name, parent, loc, rot, scale)
    return ob


def torus(name, major_r, minor_r, loc=(0, 0, 0), rot=(0, 0, 0), material="rope", coll_name="PROPS_Street",
          parent=None, major_seg=24, minor_seg=8, tile=0.5, scale=(1, 1, 1)):
    ms = max(8, int(major_seg * (0.6 + 0.4 * DETAIL)))
    ns = max(5, int(minor_seg * (0.6 + 0.5 * DETAIL)))
    verts = []
    for i in range(ms):
        a = math.tau * i / ms
        ca, sa = math.cos(a), math.sin(a)
        for j in range(ns):
            b = math.tau * j / ns
            rr = major_r + minor_r * math.cos(b)
            verts.append((ca * rr, sa * rr, minor_r * math.sin(b)))
    faces = []
    for i in range(ms):
        i2 = (i + 1) % ms
        for j in range(ns):
            j2 = (j + 1) % ns
            faces.append((i * ns + j, i2 * ns + j, i2 * ns + j2, i * ns + j2))
    return mesh_obj(name, verts, faces, material, coll_name, parent, loc, rot, scale, smooth=True, tile=tile)


def lathe(name, profile, loc=(0, 0, 0), rot=(0, 0, 0), material="ceramic_blue", coll_name="PROPS_Cargo",
          parent=None, segments=24, tile=0.5, u_scale=None, v_scale=None, smooth=True, cap_top=False,
          cap_bottom=False, uv_offset=(0.0, 0.0)):
    """Revolve a (radius, z) profile around Z. Profile must be bottom -> top."""
    seg = max(6, int(segments * (0.55 + 0.45 * DETAIL)))
    n = len(profile)
    max_r = max(r for r, z in profile)
    if max_r < 1e-5:
        max_r = 1.0
    if v_scale is None:
        total_h = max(1e-5, profile[-1][1] - profile[0][1])
        v_scale = max(0.05, total_h / max(tile, 1e-4))
    if u_scale is None:
        u_scale = max(1, int(round(math.tau * max_r / max(tile, 1e-4))))
    verts = []
    # cumulative arc length for V
    arc = [0.0]
    for i in range(1, n):
        dr = profile[i][0] - profile[i - 1][0]
        dz = profile[i][1] - profile[i - 1][1]
        arc.append(arc[-1] + math.hypot(dr, dz))
    total_arc = max(arc[-1], 1e-5)
    uvs = []
    for i, (r, z) in enumerate(profile):
        for j in range(seg):
            a = math.tau * j / seg
            verts.append((math.cos(a) * r, math.sin(a) * r, z))
            uvs.append((u_scale * j / seg + uv_offset[0], v_scale * arc[i] / total_arc + uv_offset[1]))
    faces = []
    for i in range(n - 1):
        for j in range(seg):
            j2 = (j + 1) % seg
            a = i * seg + j
            b = i * seg + j2
            c = (i + 1) * seg + j2
            d = (i + 1) * seg + j
            faces.append((a, b, c, d))
    if cap_top:
        faces.append(tuple((n - 1) * seg + j for j in range(seg)))
    if cap_bottom:
        faces.append(tuple(reversed(range(seg))))
    ob = mesh_obj(name, verts, faces, material, coll_name, parent, loc, rot, smooth=False, uv=uvs)
    mesh = ob.data
    if smooth:
        for p in mesh.polygons[: (n - 1) * seg]:
            p.use_smooth = True
    return ob


def quad(name, corners, material="white_porcelain", coll_name="PROPS_Signs", parent=None,
         loc=(0, 0, 0), rot=(0, 0, 0), uv_rect=(0, 0, 1, 1), double_sided=False, tile=0.0):
    """Quad from four explicit corners in local space, uv_rect=(u0,v0,u1,v1)."""
    u0, v0, u1, v1 = uv_rect
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    ob = mesh_obj(name, list(corners), [(0, 1, 2, 3)], material, coll_name, parent, loc, rot,
                  smooth=False, uv=uvs, recalc=False)
    if double_sided:
        # add a reversed second face with same material
        me = ob.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        f = bm.faces[0]
        r = bm.faces.new(tuple(reversed([v.index for v in f.verts])))
        for l in r.loops:
            l[bm.loops.layers.uv.active].uv = (uv_rect[0], uv_rect[1])
        bm.to_mesh(me)
        bm.free()
    return ob


def plane(name, width, height, loc=(0, 0, 0), rot=(0, 0, 0), material="white_porcelain",
          coll_name="PROPS_Signs", parent=None, uv_rect=(0, 0, 1, 1), double_sided=False, anchor="center"):
    """Plane in local XZ, facing -Y. anchor='top' puts local z=0 at the top edge."""
    w2 = width / 2.0
    if anchor == "top":
        corners = [(-w2, 0, -height), (w2, 0, -height), (w2, 0, 0), (-w2, 0, 0)]
    elif anchor == "bottom":
        corners = [(-w2, 0, 0), (w2, 0, 0), (w2, 0, height), (-w2, 0, height)]
    else:
        corners = [(-w2, 0, -height / 2), (w2, 0, -height / 2), (w2, 0, height / 2), (-w2, 0, height / 2)]
    return quad(name, corners, material, coll_name, parent, loc, rot, uv_rect, double_sided)


def cloth_panel(name, width, height, loc=(0, 0, 0), rot=(0, 0, 0), material="banner_citong",
                coll_name="PROPS_Signs", parent=None, nx=10, ny=10, amp=0.12, freq=2.2, phase=0.0,
                anchor="top", texture=None, tile=0.0):
    """A rippling rectangular cloth in XZ with top edge at local z=0 (anchor top)."""
    nx = max(2, int(nx * (0.5 + 0.5 * DETAIL)))
    ny = max(2, int(ny * (0.5 + 0.5 * DETAIL)))
    verts = []
    uvs = []
    for iy in range(ny + 1):
        v = iy / ny
        for ix in range(nx + 1):
            u = ix / nx
            x = (u - 0.5) * width
            z = -v * height if anchor == "top" else v * height
            # cloth hangs free of its corners: edges move less? actually top corners fixed
            y = amp * math.sin(freq * math.tau * v + phase + math.sin(u * math.pi) * 1.1) * (0.25 + 0.75 * v)
            y += 0.35 * amp * math.sin(u * math.pi * 2 + phase * 0.7) * v
            verts.append((x, y, z))
            uvs.append((u, 1.0 - v))
    faces = []
    for iy in range(ny):
        for ix in range(nx):
            a = iy * (nx + 1) + ix
            b = a + 1
            c = a + (nx + 1) + 1
            d = a + (nx + 1)
            faces.append((a, b, c, d))
    ob = mesh_obj(name, verts, faces, material, coll_name, parent, loc, rot, smooth=True, uv=uvs, recalc=False)
    return ob


def curve_tube(name, pts, radius=0.03, material="rope", coll_name="PROPS_Street", parent=None,
               cyclic=False, bevel_res=2, resolution=1, radii=None):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = 1
    cu.bevel_depth = radius
    cu.bevel_resolution = max(1, int(bevel_res * (0.5 + 0.5 * DETAIL)))
    cu.use_fill_caps = True
    cu.resolution_u = resolution
    if pts and isinstance(pts[0], (list, tuple)) and isinstance(pts[0][0], (list, tuple)):
        for sub in pts:
            sp = cu.splines.new("POLY")
            sp.points.add(len(sub) - 1)
            for i, p in enumerate(sub):
                sp.points[i].co = (p[0], p[1], p[2], 1.0)
            sp.use_cyclic_u = cyclic
    else:
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.points[i].co = (p[0], p[1], p[2], 1.0)
        sp.use_cyclic_u = cyclic
    ob = bpy.data.objects.new(name, cu)
    coll(coll_name).objects.link(ob)
    if parent is not None:
        ob.parent = parent
    cu.materials.append(mat(material))
    return ob


def catenary(p1, p2, sag, n=14):
    p1 = Vector(p1)
    p2 = Vector(p2)
    pts = []
    for i in range(n + 1):
        t = i / n
        p = p1.lerp(p2, t)
        p.z -= sag * 4.0 * t * (1.0 - t)
        pts.append((p.x, p.y, p.z))
    return pts


def rope(name, p1, p2, sag=0.0, radius=0.025, material="rope", coll_name="RIG_RIG", parent=None,
         n=10, bevel_res=1):
    if sag > 0:
        pts = catenary(p1, p2, sag, n=n)
    else:
        pts = [p1, p2]
    return curve_tube(name, pts, radius, material, coll_name, parent, bevel_res=bevel_res)


def spiral_points(center, r0, r1, z0, z1, turns, n=40):
    cx, cy = center
    pts = []
    for i in range(n + 1):
        t = i / n
        a = t * turns * math.tau
        r = lerp(r0, r1, t)
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r, lerp(z0, z1, t)))
    return pts


def grid_mesh(name, nx, ny, fn, material, coll_name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0),
              tile=1.0, smooth=True, uv_fn=None, uv_offset=(0.0, 0.0)):
    """Parametric surface fn(u,v) -> (x,y,z), with u,v in [0,1]."""
    verts = []
    uvs = []
    for iy in range(ny + 1):
        v = iy / ny
        for ix in range(nx + 1):
            u = ix / nx
            verts.append(tuple(fn(u, v)))
            if uv_fn:
                uvs.append(tuple(uv_fn(u, v)))
            else:
                uvs.append((u, v))
    faces = []
    for iy in range(ny):
        for ix in range(nx):
            a = iy * (nx + 1) + ix
            b = a + 1
            c = a + (nx + 1) + 1
            d = a + (nx + 1)
            faces.append((a, b, c, d))
    if uv_fn:
        return mesh_obj(name, verts, faces, material, coll_name, parent, loc, rot, smooth=smooth, uv=uvs)
    else:
        ob = mesh_obj(name, verts, faces, material, coll_name, parent, loc, rot, smooth=smooth, tile=tile,
                      uv_offset=uv_offset)
        return ob


def join_objects(objs, name, keep_parent=False):
    """Join a list of mesh objects into the first one (keeps material slots)."""
    objs = [o for o in objs if o and o.type == "MESH"]
    if not objs:
        return None
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    return ob


def apply_modifier(ob, mod):
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=mod.name)


# ---------------------------------------------------------------------------
# World, lighting, render
# ---------------------------------------------------------------------------
SUN_AZ = 152.0
SUN_EL = 6.5


def sun_direction():
    az = math.radians(SUN_AZ)
    el = math.radians(SUN_EL)
    return Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))


def setup_world_and_sun(web=False, world_strength=0.75, sun_strength=5.2):
    scene = bpy.context.scene
    # remove all old worlds
    for w in list(bpy.data.worlds):
        if w.users == 0:
            bpy.data.worlds.remove(w)
    world = bpy.data.worlds.get("ZaytonSky") or bpy.data.worlds.new("ZaytonSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (420, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (160, 0)
    bg.inputs["Strength"].default_value = world_strength
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.location = (-180, 0)
    env.image = _img("sky_golden.jpg", True)
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    # lighting-only ambient tweak (camera rays see the exact sky)
    return world


def add_sun_lamp(strength=5.2, color=(1.0, 0.590, 0.335), angle_deg=2.2, name="Sun_Key"):
    sd = sun_direction()
    light = bpy.data.lights.new(name, "SUN")
    light.energy = strength
    light.color = color
    light.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new(name, light)
    coll("LIGHTS").objects.link(ob)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = sd.to_track_quat("Z", "Y")
    ob.location = sd * 150.0
    return ob


def add_area_light(name, loc, target, power, color=(1.0, 0.58, 0.30), size=4.0, size_y=None,
                   coll_name="LIGHTS", parent=None):
    light = bpy.data.lights.new(name, "AREA")
    light.energy = power
    light.color = color
    light.shape = "RECTANGLE" if size_y else "SQUARE"
    light.size = size
    if size_y:
        light.size_y = size_y
    ob = bpy.data.objects.new(name, light)
    coll(coll_name).objects.link(ob)
    if parent is not None:
        ob.parent = parent
    v = Vector(target) - Vector(loc)
    ob.location = loc
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = v.to_track_quat("-Z", "Y")
    return ob


def add_point_light(name, loc, energy=50.0, color=(1.0, 0.5, 0.24), radius=0.25, power=None,
                    coll_name="LIGHTS", parent=None):
    light = bpy.data.lights.new(name, "POINT")
    light.energy = power if power is not None else energy
    light.color = color
    light.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, light)
    coll(coll_name).objects.link(ob)
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    return ob


def setup_render(engine="CYCLES", samples=64, res=(1920, 1080), resolution_percentage=100, denoise=True,
                 exposure=0.0, look="AgX - Medium High Contrast", transparent=False, threads=0):
    scene = bpy.context.scene
    scene.render.engine = engine
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = resolution_percentage
    scene.render.film_transparent = transparent
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 30
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = look
    except Exception:
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception as e:
            print("look error", e)
    scene.view_settings.exposure = exposure
    scene.view_settings.gamma = 1.0
    if engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.035
        scene.cycles.use_denoising = denoise
        try:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
            scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
            scene.cycles.denoising_prefilter = "ACCURATE"
        except Exception as e:
            print("denoise settings:", e)
        scene.cycles.max_bounces = 5
        scene.cycles.diffuse_bounces = 3
        scene.cycles.glossy_bounces = 4
        scene.cycles.transmission_bounces = 4
        scene.cycles.transparent_max_bounces = 12
        scene.cycles.volume_bounces = 0
        scene.cycles.caustics_reflective = False
        scene.cycles.caustics_refractive = False
        scene.cycles.use_fast_gi = False
        scene.cycles.sample_clamp_indirect = 4.0
        scene.cycles.sample_clamp_direct = 0.0
        scene.cycles.blur_glossy = 1.0
        if threads:
            scene.render.threads_mode = "FIXED"
            scene.render.threads = threads
        else:
            scene.render.threads_mode = "AUTO"
    elif engine == "BLENDER_EEVEE":
        try:
            scene.eevee.taa_render_samples = samples
        except Exception:
            pass
    scene.render.use_file_extension = True
    return scene


def make_camera(name, loc, target, lens=35.0, fstop=None, focus=None, sensor=36.0, shift_y=0.0,
                roll=0.0, coll_name="CAMERAS"):
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.sensor_width = sensor
    cam.sensor_fit = "HORIZONTAL"
    cam.shift_y = shift_y
    if fstop is not None:
        cam.dof.use_dof = True
        cam.dof.aperture_fstop = fstop
        cam.dof.focus_distance = focus if focus is not None else (Vector(target) - Vector(loc)).length
        cam.dof.aperture_blades = 7
    ob = bpy.data.objects.new(name, cam)
    coll(coll_name).objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    q = d.to_track_quat("-Z", "Y")
    if roll:
        q = q @ Euler((0, 0, roll), "XYZ").to_quaternion()
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = q
    return ob


def set_active_camera(camera):
    bpy.context.scene.camera = camera


def look_at_quat(loc, target):
    return (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")


def clear_scene_objects():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections):
        if c.name in COLL.values():
            pass


def make_text_obj(name, text, loc, rot=(0, 0, 0), size=0.5, material="gold", coll_name="PROPS_Signs",
                  parent=None, extrude=0.01, align="CENTER", font_path=None):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = extrude
    if font_path and Path(font_path).exists():
        try:
            cu.font = bpy.data.fonts.load(font_path, check_existing=True)
        except Exception:
            pass
    ob = bpy.data.objects.new(name, cu)
    coll(coll_name).objects.link(ob)
    if parent:
        ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    cu.materials.append(mat(material))
    return ob


def setup_city_lights(web=False):
    """Warm practical pools along the quay and inside the city. Web build uses emissive only."""
    if web:
        return
    # hero lamps to complement lantern emissive meshes
    add_area_light("Quay_Warm_Fill", (18, -20, 10), (2, -10, 3), 4200, color=(1.0, 0.50, 0.24), size=14, size_y=6)
    add_area_light("Quay_Water_Fill", (-30, -16, 9), (-8, -30, 2), 3800, color=(1.0, 0.52, 0.26), size=12, size_y=5)
    add_area_light("Warehouse_Warm", (-28, 10, 8.5), (-24, 12, 5), 1800, color=(1.0, 0.52, 0.28), size=8, size_y=4)
    add_area_light("Gatehouse_Warm", (12, 64, 15), (12, 80, 12), 3000, color=(1.0, 0.48, 0.22), size=10, size_y=6)


def setup_fog(web=False, density=0.0018, color=(1.0, 0.70, 0.48), height=75.0, scale_height=14.0):
    """Height-falling atmospheric haze for Cycles. Web uses scene fog instead."""
    if web:
        return None
    mat_name = "fog_volume"
    if mat_name in bpy.data.materials:
        m = bpy.data.materials[mat_name]
        nt = m.node_tree
        mul = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeMath" and n.operation == "MULTIPLY"), None)
        if mul is not None:
            mul.inputs[1].default_value = density
        pv = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeVolumePrincipled"), None)
        if pv is not None:
            pv.inputs["Color"].default_value = (
                clamp(color[0], 0.0, 1.0), clamp(color[1], 0.0, 1.0), clamp(color[2], 0.0, 1.0), 1.0)
    else:
        m = bpy.data.materials.new(mat_name)
        m.use_nodes = True
        nt = m.node_tree
        for nd in list(nt.nodes):
            nt.nodes.remove(nd)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        pv = nt.nodes.new("ShaderNodeVolumePrincipled")
        pv.inputs["Color"].default_value = (
            clamp(color[0], 0.0, 1.0), clamp(color[1], 0.0, 1.0), clamp(color[2], 0.0, 1.0), 1.0)
        pv.inputs["Density"].default_value = density
        pv.inputs["Anisotropy"].default_value = 0.55
        nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
        # World-space height falloff: no hard top border visible, and looking up
        # from the camera passes through very little haze while horizon rays get
        # a rich, warm atmospheric perspective.
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
        div = nt.nodes.new("ShaderNodeMath")
        div.operation = "DIVIDE"
        div.inputs[1].default_value = height
        nt.links.new(sep.outputs["Z"], div.inputs[0])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "LINEAR"
        stops = [(0.0, 1.0), (0.10, math.exp(-0.10 * height / scale_height)),
                 (0.22, math.exp(-0.22 * height / scale_height)),
                 (0.40, math.exp(-0.40 * height / scale_height)),
                 (0.60, math.exp(-0.60 * height / scale_height)),
                 (0.80, math.exp(-0.80 * height / scale_height)), (1.0, 0.0)]
        ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
        first = ramp.color_ramp.elements[0]
        first.position = stops[0][0]
        first.color = (stops[0][1], stops[0][1], stops[0][1], 1.0)
        for pos, val in stops[1:]:
            el = ramp.color_ramp.elements.new(pos)
            el.color = (val, val, val, 1.0)
        nt.links.new(div.outputs[0], ramp.inputs["Fac"])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = density
        nt.links.new(ramp.outputs["Color"], mul.inputs[0])
        nt.links.new(mul.outputs[0], pv.inputs["Density"])
    verts = [(-300, -200, 0.05), (300, -200, 0.05), (300, 280, 0.05), (-300, 280, 0.05),
             (-300, -200, height), (300, -200, height), (300, 280, height), (-300, 280, height)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    me = bpy.data.meshes.new("Fog_Volume")
    me.from_pydata(verts, [], faces)
    me.materials.append(m)
    ob = bpy.data.objects.new("Fog_Volume", me)
    coll("LIGHTS").objects.link(ob)
    ob.display_type = "WIRE"
    ob.visible_shadow = False
    return ob


def check_scene_stats():
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    tris = 0
    for o in meshes:
        try:
            tris += sum(max(1, len(p.vertices) - 2) for p in o.data.polygons)
        except Exception:
            pass
    print(f"[STATS] objects={len(bpy.data.objects)} meshes={len(meshes)} tris~{tris} "
          f"materials={len(bpy.data.materials)} images={len(bpy.data.images)}")
    return tris
