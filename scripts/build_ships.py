"""Fuchuan junks, harbour craft and their rigging."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

import harbor_lib as lib
import arch_lib
import prop_factory as pf


# ---------------------------------------------------------------------------
# Junk hull mathematics (local coords: +X bow, +Y port, Z up, waterline z=0)
# ---------------------------------------------------------------------------
class JunkShape:
    def __init__(self, L=44.0, B=12.8, freeboard=4.0, bow_rise=2.9, stern_rise=3.3,
                 draft=3.15, bow_keel=4.5, stern_keel=1.9, bulwark_h=1.15):
        self.L, self.B = L, B
        self.fb, self.br, self.sr = freeboard, bow_rise, stern_rise
        self.draft, self.bk, self.sk = draft, bow_keel, stern_keel
        self.bulwark_h = bulwark_h

    def t_of_x(self, x):
        return lib.clamp((x + self.L / 2.0) / self.L, 0.0, 1.0)

    def x_of_t(self, t):
        return -self.L / 2.0 + self.L * t

    def half_beam(self, t):
        t = lib.clamp(t, 0.0, 1.0)
        if t < 0.46:
            f = 0.62 + 0.38 * (math.sin((t / 0.46) * math.pi / 2.0) ** 0.8)
        else:
            f = math.cos(((t - 0.46) / 0.54) * math.pi / 2.0) ** 0.62
        return max(0.025 * self.B, 0.5 * self.B * f)

    def sheer(self, t):
        return (self.fb + self.br * (lib.smoothstep(0.62, 1.0, t) ** 1.8)
                + self.sr * (lib.smoothstep(0.25, 0.0, t) ** 1.5))

    def keel(self, t):
        return (-self.draft + self.bk * (lib.smoothstep(0.70, 1.0, t) ** 2.1)
                + self.sk * (lib.smoothstep(0.25, 0.0, t) ** 1.6))

    @staticmethod
    def shape(s):
        s = lib.clamp(s, 0.0, 1.0)
        return 1.0 - (1.0 - s) ** 1.85

    def y_at(self, t, z, side=1, outward=0.0):
        zs, zk = self.sheer(t), self.keel(t)
        s = (z - zk) / max(zs - zk, 1e-5)
        return side * (self.half_beam(t) * self.shape(s) + outward)

    def deck_z(self, x, y=0.0, camber=0.16):
        t = self.t_of_x(x)
        hb = max(self.half_beam(t), 1e-4)
        cy = lib.clamp(y / hb, -1.0, 1.0)
        return self.sheer(t) + 0.10 + camber * (1.0 - cy * cy)


def build_hull_mesh(name, shape, parent, coll_name, material="wood_weathered", tile=2.2, quality=1.0):
    L = shape.L
    N = max(16, int(round(L * 1.3 * (0.55 + 0.45 * lib.DETAIL) * quality)))
    K = max(5, int(round(14 * (0.5 + 0.5 * lib.DETAIL) * quality)))
    R = 2 * K + 1
    verts = []
    for i in range(N + 1):
        t = i / N
        x = shape.x_of_t(t)
        zk, zs = shape.keel(t), shape.sheer(t)
        hb = shape.half_beam(t)
        # port sheer -> keel
        for k in range(K + 1):
            s = 1.0 - k / K
            y = hb * shape.shape(s)
            verts.append((x, y, zk + (zs - zk) * s))
        # starboard keel+1 -> sheer
        for k in range(1, K + 1):
            s = k / K
            y = -hb * shape.shape(s)
            verts.append((x, y, zk + (zs - zk) * s))
    faces = []
    for i in range(N):
        a0 = i * R
        b0 = (i + 1) * R
        for j in range(R - 1):
            faces.append((a0 + j, a0 + j + 1, b0 + j + 1, b0 + j))
        # top closure between port and starboard sheer
        faces.append((a0 + 0, a0 + R - 1, b0 + R - 1, b0 + 0))
    # caps
    faces.append(tuple(range(R)))
    faces.append(tuple(N * R + j for j in reversed(range(R))))
    ob = lib.mesh_obj(name, verts, faces, material, coll_name, parent=parent, smooth=True, tile=tile,
                      recalc=True)
    return ob


def add_curve_set(name, splines, radius, material, coll_name, parent, bevel_res=1):
    if not splines:
        return None
    return lib.curve_tube(name, splines, radius, material, coll_name, parent=parent, bevel_res=bevel_res)


def build_hull_details(name, shape, parent, coll_name, quality=1.0, ribs=22, red_wale=True):
    L, B = shape.L, shape.B
    q = quality
    # wales: upper red sheer wale and a lower dark wale
    for side, side_name in ((1, "P"), (-1, "S")):
        upper = []
        lower = []
        nseg = 26
        for k in range(nseg + 1):
            t = 0.015 + 0.97 * k / nseg
            zs = shape.sheer(t)
            zu = zs - 0.32
            upper.append((shape.x_of_t(t), shape.y_at(t, zu, side, outward=0.07), zu))
            zl = max(shape.keel(t) + 0.55, 0.12 * B)
            if 0.035 < t < 0.935:
                lower.append((shape.x_of_t(t), shape.y_at(t, zl, side, outward=0.07), zl))
        ct = "wood_red" if red_wale else "wood_weathered"
        lib.curve_tube(f"{name}_UpperWale_{side_name}", upper, 0.15 if q > 0.6 else 0.11, ct, coll_name,
                       parent=parent, bevel_res=2 if q > 0.7 else 1)
        if lower:
            lib.curve_tube(f"{name}_LowerWale_{side_name}", lower, 0.17 if q > 0.6 else 0.12, "wood_weathered",
                           coll_name, parent=parent, bevel_res=2 if q > 0.7 else 1)
    # vertical ribs
    nr = max(4, int(ribs * q))
    for side, side_name in ((1, "P"), (-1, "S")):
        splines = []
        for k in range(nr):
            t = 0.055 + 0.885 * (k + 0.5) / nr
            zk, zs = shape.keel(t), shape.sheer(t)
            pts = []
            for j in range(6):
                z = zk + 0.22 + (zs - zk) * (0.74 * j / 5.0)
                pts.append((shape.x_of_t(t), shape.y_at(t, z, side, outward=0.045), z))
            splines.append(pts)
        add_curve_set(f"{name}_Ribs_{side_name}", splines, 0.07 if q > 0.7 else 0.05, "wood_weathered",
                      coll_name, parent, bevel_res=1)
    # stem post (bow) and stern posts
    zs_bow = shape.sheer(1.0)
    xb = L / 2.0
    stem_pts = [(xb - 0.55, 0, shape.keel(1.0) + 0.05), (xb - 0.15, 0, shape.keel(1.0) + 0.8),
                (xb + 0.35, 0, zs_bow - 1.2), (xb + 1.0, 0, zs_bow + 0.8), (xb + 1.9, 0, zs_bow + 2.15),
                (xb + 2.55, 0, zs_bow + 2.7)]
    lib.curve_tube(f"{name}_StemPost", stem_pts, 0.30 if q > 0.6 else 0.22, "wood_red", coll_name, parent=parent,
                   bevel_res=2 if q > 0.7 else 1)
    # carved finial at the stem head
    if q > 0.55:
        head = stem_pts[-1]
        lib.sphere(f"{name}_StemJewel", 0.28 * (B / 12.8), (head[0] + 0.18, 0, head[2] + 0.22),
                   material="gold", coll_name=coll_name, parent=parent, segments=12, rings=8)
        lib.torus(f"{name}_StemCollar", 0.31 * (B / 12.8), 0.07 * (B / 12.8),
                  (head[0] - 0.08, 0, head[2] - 0.20), rot=(0.0, math.radians(52), 0), material="gold",
                  coll_name=coll_name, parent=parent, major_seg=16, minor_seg=6)
        # cloud-shaped red side fins at the bow
        for side in (-1, 1):
            lib.curve_tube(f"{name}_BowFin_{'P' if side > 0 else 'S'}",
                           [(xb + 0.25, side * 0.35, zs_bow + 0.15), (xb + 0.85, side * 0.65, zs_bow + 0.75),
                            (xb + 1.25, side * 0.55, zs_bow + 1.55), (xb + 1.05, side * 0.35, zs_bow + 2.05)],
                           0.16, "wood_red", coll_name, parent=parent, bevel_res=1)
    # stern transom fins / upswept tails
    xs = -L / 2.0
    zs_stern = shape.sheer(0.0)
    for side in (-1, 1):
        pts = [(xs + 0.15, side * shape.half_beam(0.0) * 0.86, zs_stern - 0.1),
               (xs - 0.35, side * shape.half_beam(0.0) * 0.90, zs_stern + 0.6),
               (xs - 0.95, side * shape.half_beam(0.0) * 0.88, zs_stern + 1.25),
               (xs - 1.35, side * shape.half_beam(0.0) * 0.80, zs_stern + 1.95)]
        lib.curve_tube(f"{name}_SternFin_{'P' if side > 0 else 'S'}", pts, 0.20 if q > 0.6 else 0.14,
                       "wood_red", coll_name, parent=parent, bevel_res=1)
        if q > 0.55:
            lib.sphere(f"{name}_SternFinJewel_{'P' if side > 0 else 'S'}", 0.20, (xs - 1.4, side * shape.half_beam(0.0) * 0.80, zs_stern + 2.15),
                       material="gold", coll_name=coll_name, parent=parent, segments=10, rings=6)
    # painted eyes at the bow on both sides
    t_eye = 0.885
    z_eye = shape.sheer(t_eye) - 1.25
    x_eye = shape.x_of_t(t_eye)
    for side, side_name in ((1, "P"), (-1, "S")):
        y_eye = shape.y_at(t_eye, z_eye, side, outward=0.03)
        if side < 0:
            # plane mirrored geometry still centered in X; discs are symmetric
            pass
        lib.cylinder(f"{name}_EyeWhite_{side_name}", 0.50 * (B / 12.8), 0.14, (x_eye, y_eye, z_eye),
                     rot=(math.radians(90), 0, 0), material="white_lacquer", coll_name=coll_name,
                     parent=parent, segments=24, tile=1.0)
        yo = y_eye + side * 0.085
        lib.cylinder(f"{name}_EyePupil_{side_name}", 0.26 * (B / 12.8), 0.12, (x_eye - 0.07, yo, z_eye),
                     rot=(math.radians(90), 0, 0), material="ink", coll_name=coll_name, parent=parent,
                     segments=20, tile=1.0)
        lib.torus(f"{name}_EyeRing_{side_name}", 0.40 * (B / 12.8), 0.055 * (B / 12.8),
                  (x_eye, y_eye + side * 0.09, z_eye), rot=(math.radians(90), 0, 0), material="cinnabar",
                  coll_name=coll_name, parent=parent, major_seg=22, minor_seg=6)
        # painted eyebrow
        lib.curve_tube(f"{name}_EyeBrow_{side_name}",
                       [(x_eye - 0.55, y_eye + side * 0.06, z_eye + 0.50), (x_eye - 0.1, y_eye + side * 0.09, z_eye + 0.66),
                        (x_eye + 0.55, y_eye + side * 0.05, z_eye + 0.55)], 0.075 * (B / 12.8), "ink",
                       coll_name, parent=parent, bevel_res=1)


def build_bulwark(name, shape, parent, coll_name, quality=1.0, ports=True, material="wood_red"):
    N = max(18, int(36 * (0.55 + 0.45 * lib.DETAIL) * quality))
    bh = shape.bulwark_h
    for side, side_name in ((1, "P"), (-1, "S")):
        verts = []
        for i in range(N + 1):
            t = 0.006 + 0.988 * i / N
            x = shape.x_of_t(t)
            hb = shape.half_beam(t)
            zs = shape.sheer(t)
            verts.append((x, side * hb * 0.995, zs - 0.06))
            verts.append((x, side * (hb * 1.015 + 0.06), zs + bh))
        faces = []
        for i in range(N):
            a, b = i * 2, i * 2 + 1
            c, d = (i + 1) * 2 + 1, (i + 1) * 2
            if side > 0:
                faces.append((a, b, c, d))
            else:
                faces.append((a, d, c, b))
        lib.mesh_obj(f"{name}_Bulwark_{side_name}", verts, faces, material, coll_name, parent=parent,
                     smooth=True, tile=2.4, recalc=False)
        # cap rail
        pts = []
        for i in range(N + 1):
            t = 0.006 + 0.988 * i / N
            pts.append((shape.x_of_t(t), side * (shape.half_beam(t) * 1.015 + 0.06), shape.sheer(t) + bh + 0.01))
        lib.curve_tube(f"{name}_CapRail_{side_name}", pts, 0.115 if quality > 0.6 else 0.085, "wood_teak",
                       coll_name, parent=parent, bevel_res=2 if quality > 0.7 else 1)
        # upper sheer stripe below the rail
        pts2 = [(p[0], p[1] * 0.992, p[2] - 0.28) for p in pts]
        lib.curve_tube(f"{name}_BulwarkStripe_{side_name}", pts2, 0.055, "gold", coll_name, parent=parent,
                       bevel_res=1) if quality > 0.75 and False else None
        # dark shuttering ports with timber surrounds
        if ports:
            for k in range(8 if quality > 0.6 else 5):
                t = 0.12 + 0.76 * (k + 0.5) / (8 if quality > 0.6 else 5)
                x = shape.x_of_t(t)
                y = side * (shape.half_beam(t) * 1.015 + 0.062)
                z = shape.sheer(t) + bh * 0.54
                if quality > 0.7:
                    rotz = 0.0 if side < 0 else math.pi
                    lib.plane(f"{name}_Port_{side_name}{k}", 0.52, 0.34, (x, y, z), rot=(0, 0, rotz),
                              material="ink", coll_name=coll_name, parent=parent)
                    # simple wood frame
                    for dz, hh in ((0.20, 0.045), (-0.20, 0.045)):
                        lib.box(f"{name}_PortFrmH_{side_name}{k}{dz}", (0.64, 0.035, hh), (x, y, z + dz),
                                material="wood_weathered", coll_name=coll_name, parent=parent, tile=0.5)
                    for dx in (-0.29, 0.29):
                        lib.box(f"{name}_PortFrmV_{side_name}{k}{dx}", (0.045, 0.035, 0.44), (x + dx, y, z),
                                material="wood_weathered", coll_name=coll_name, parent=parent, tile=0.5)


def build_deck(name, shape, parent, coll_name, camber=0.16, tile=1.9, quality=1.0):
    N = max(18, int(40 * (0.55 + 0.45 * lib.DETAIL) * quality))
    NY = max(4, int(10 * (0.55 + 0.45 * lib.DETAIL)))
    def fn(u, v):
        t = 0.015 + 0.97 * u
        x = shape.x_of_t(t)
        hb = shape.half_beam(t)
        y = (v - 0.5) * 2.0 * hb * 0.945
        cy = y / max(hb, 1e-4)
        z = shape.sheer(t) + 0.11 + camber * (1.0 - cy * cy)
        return (x, y, z)
    def uvf(u, v):
        # reference position for uv; deck tile is roughly 1.9m
        t = 0.015 + 0.97 * u
        x = shape.x_of_t(t)
        hb = shape.half_beam(t)
        y = (v - 0.5) * 2.0 * hb * 0.945
        return (x / tile, y / tile)
    return lib.grid_mesh(name, N, NY, fn, "wood_deck", coll_name, parent=parent, smooth=True, uv_fn=uvf)


# ---------------------------------------------------------------------------
# Masts, sails, furled sails
# ---------------------------------------------------------------------------
class Mast:
    def __init__(self, base, top, root, length, radius_base, radius_top):
        self.base = Vector(base)
        self.top = Vector(top)
        self.root = root
        self.length = length
        self.rb = radius_base
        self.rt = radius_top
        self.dir = (self.top - self.base).normalized()

    def at(self, frac):
        return self.base + (self.top - self.base) * frac


def build_mast(name, base, top, parent, coll_name, r_base=0.42, r_top=0.20, sleeve_mat="wood_red",
               deck_z=None, bands=6, quality=1.0, platform=False, top_finial=True, sleeve_len=2.2):
    base_v, top_v = Vector(base), Vector(top)
    d = top_v - base_v
    length = d.length
    mroot = lib.empty(name + "_Root", base, coll_name=coll_name, parent=parent)
    mroot.rotation_mode = "QUATERNION"
    mroot.rotation_quaternion = d.to_track_quat("Z", "Y")
    q = quality
    # trunk
    lib.cylinder(name + "_Trunk", r_base, length, (0, 0, length / 2), radius2=r_top, material="wood_weathered",
                 coll_name=coll_name, parent=mroot, segments=max(10, int(18 * (0.5 + 0.5 * lib.DETAIL))), tile=1.6)
    # painted sleeve at deck level
    if deck_z is None:
        zd_local = max(0.6, length * 0.10)
    else:
        zd_local = max(0.4, deck_z - base_v.z)
    sl = min(sleeve_len, length - zd_local - 1.0)
    sl = max(0.8, sl)
    lib.cylinder(name + "_Sleeve", r_base * 1.09, sl + 0.3, (0, 0, zd_local + sl / 2 - 0.15),
                 radius2=lib.lerp(r_base, r_top, (zd_local + sl) / length) * 1.07, material=sleeve_mat,
                 coll_name=coll_name, parent=mroot, segments=16, tile=1.2)
    # bands along the mast
    nb = max(2, int(bands * q))
    for k in range(nb):
        f = zd_local + sl + 0.8 + (length - zd_local - sl - 1.6) * k / max(1, nb - 1)
        rr = lib.lerp(r_base, r_top, f / length) * 1.06
        lib.torus(f"{name}_Band{k}", rr, 0.035 if q > 0.6 else 0.025, (0, 0, f), material="iron",
                  coll_name=coll_name, parent=mroot, major_seg=16, minor_seg=5)
    # collar where mast passes the deck
    # (placed in local mast coords using the sleeve end)
    lib.cylinder(name + "_Collar", r_base * 1.32, 0.26, (0, 0, zd_local + 0.04), material="wood_teak",
                 coll_name=coll_name, parent=mroot, segments=14, tile=1.0)
    if platform:
        lib.cylinder(name + "_Top", r_base * 3.0, 0.16, (0, 0, length * 0.80), material="wood_teak",
                     coll_name=coll_name, parent=mroot, segments=14, tile=1.2)
        for k in range(6):
            a = math.tau * k / 6
            lib.cylinder(f"{name}_TopRail{k}", 0.035, 0.8, (math.cos(a) * r_base * 2.8, math.sin(a) * r_base * 2.8, length * 0.80 + 0.45),
                         material="wood_red", coll_name=coll_name, parent=mroot, segments=6, tile=0.5)
        lib.torus(name + "_TopRing", r_base * 2.8, 0.045, (0, 0, length * 0.80 + 0.85), material="wood_red",
                  coll_name=coll_name, parent=mroot, major_seg=18, minor_seg=5)
    if top_finial:
        lib.sphere(name + "_Finial", max(0.16, r_top * 0.95), (0, 0, length + 0.05), material="gold",
                   coll_name=coll_name, parent=mroot, segments=12, rings=8)
        lib.cylinder(name + "_Truck", r_top * 0.55, 0.5, (0, 0, length + 0.22), radius2=r_top * 0.35,
                     material="wood_teak", coll_name=coll_name, parent=mroot, segments=8, tile=0.6)
    return Mast(base_v, top_v, mroot, length, r_base, r_top)


def lugsail(name, shape, mast, z_bottom, z_top, w_bottom, w_top, belly, material, yaw_deg,
            battens, parent, coll_name, quality=1.0, x_offset_bottom=-0.45, x_offset_top=-0.25,
            mast_x=None, rigging=True, wave_amp=0.07, emblem=None):
    """A battened Chinese lug sail hung on a yard, billowing toward local -Y."""
    q = quality
    if mast_x is None:
        mast_x = float(mast.base.x)
    sroot = lib.empty(name + "_Root", (mast_x, 0.0, 0.0), (0, 0, math.radians(yaw_deg)), coll_name, parent)
    nx = max(8, int(18 * (0.5 + 0.5 * lib.DETAIL) * q))
    ny = max(5, int(11 * (0.5 + 0.5 * lib.DETAIL) * q))

    def x_center(v):
        return lib.lerp(x_offset_bottom, x_offset_top, v)

    def width(v):
        return lib.lerp(w_bottom, w_top, v)

    def sail_fn(u, v, off=0.0):
        x = x_center(v) + (u - 0.5) * width(v)
        z = lib.lerp(z_bottom, z_top, v)
        # the foot and head have a little curvature while the edge is pinned
        z += 0.16 * math.sin(math.pi * u) * (1.0 - v * 0.3) * v
        # belly grows toward the foot and returns to zero at all edges
        b = (math.sin(math.pi * u) ** 0.78) * (math.sin(math.pi * v) ** 0.72)
        b += 0.16 * math.sin(math.pi * u) * (v ** 1.2)
        y = -belly * b
        y += -wave_amp * math.sin(math.pi * 4 * u + 3.0 * v) * math.sin(math.pi * v) * 0.45
        y += off
        return x, y, z

    def uvf(u, v):
        return (u, v)

    lib.grid_mesh(name + "_Canvas", nx, ny, lambda u, v: sail_fn(u, v), material, coll_name, parent=sroot,
                  smooth=True, uv_fn=uvf)
    # leech and luff bolt-ropes
    for u_edge, tag in ((0.012, "Luff"), (0.988, "Leech")):
        pts = []
        for k in range(13):
            v = k / 12.0
            x, y, z = sail_fn(u_edge, v, off=-0.035)
            pts.append((x, y, z))
        lib.curve_tube(f"{name}_{tag}Rope", pts, 0.035, "rope", coll_name, parent=sroot, bevel_res=1)
    # horizontal battens
    nb = max(3, int(battens * (0.7 + 0.3 * q)))
    batten_mat = "wood_teak"
    for k in range(nb + 1):
        v = k / nb
        if k == 0:
            v = 0.015
        if k == nb:
            v = 0.985
        pts = []
        for j in range(17):
            u = j / 16.0
            x, y, z = sail_fn(u, v, off=-0.06)
            pts.append((x, y, z))
        lib.curve_tube(f"{name}_Batten{k:02d}", pts, 0.056 if q > 0.6 else 0.045, batten_mat, coll_name,
                       parent=sroot, bevel_res=2 if q > 0.75 else 1)
    # yard at the head
    yard_z = z_top + 0.20
    y0 = -0.10
    xl = x_center(1.0) - w_top / 2.0 - 0.55
    xr = x_center(1.0) + w_top / 2.0 + 0.55
    lib.cylinder_between(name + "_Yard", (xl, y0, yard_z + 0.12), (xr, y0, yard_z + 0.12), 0.17, 0.12,
                         "wood_teak", coll_name, parent=sroot, segments=14, tile=1.4)
    # iron bands / bamboo lashings along the yard
    for k in range(5):
        x = lib.lerp(xl + 0.4, xr - 0.4, k / 4.0)
        lib.sphere(f"{name}_YardLash{k}", 0.20, (x, y0, yard_z + 0.12), scale=(0.42, 1.0, 0.95),
                   material="rope", coll_name=coll_name, parent=sroot, segments=10, rings=6)
    # halyard blocks at yard centre
    lib.sphere(name + "_YardBlock", 0.22, ((xl + xr) / 2, y0 - 0.15, yard_z + 0.25), scale=(0.8, 0.7, 1.0),
               material="wood_weathered", coll_name=coll_name, parent=sroot, segments=10, rings=6)
    # ribbons at the yard ends
    for sgn, tag in ((-1, "L"), (1, "R")):
        xe = xl if sgn < 0 else xr
        lib.cloth_panel(f"{name}_YardRibbon_{tag}", 0.34, 1.5, (xe, y0 - 0.04, yard_z - 0.02),
                        material="fabric_red" if tag == "L" else "fabric_red", coll_name=coll_name,
                        parent=sroot, nx=3, ny=6, amp=0.10, freq=1.6, phase=0.7, anchor="top")
    info = {"root": sroot, "xl": xl, "xr": xr, "z_bottom": z_bottom, "z_top": z_top, "yard_z": yard_z,
            "w_top": w_top, "w_bottom": w_bottom}
    return info


def furled_sail(name, mast_x, z_top, width, parent, coll_name, material="fabric_cream", yaw_deg=0.0,
                quality=1.0, sag=0.35):
    sroot = lib.empty(name + "_Root", (mast_x, 0.0, 0.0), (0, 0, math.radians(yaw_deg)), coll_name, parent)
    # yard
    yz = z_top
    lib.cylinder_between(name + "_Yard", (-width / 2 - 0.5, -0.05, yz), (width / 2 + 0.5, -0.05, yz), 0.16, 0.12,
                         "wood_teak", coll_name, parent=sroot, segments=12, tile=1.2)
    # lumpy furled bundle under the yard: 4 wavy cloth tubes
    for k in range(4):
        yy = -0.22 - k * 0.13
        zz = yz - 0.22 - k * 0.05
        pts = []
        for j in range(15):
            u = j / 14.0
            x = (u - 0.5) * width
            z = zz - sag * math.sin(math.pi * u) * 0.5 + 0.10 * math.sin(u * 23 + k)
            pts.append((x, yy - 0.05 * math.sin(u * 11 + k), z))
        lib.curve_tube(f"{name}_Bundle{k}", pts, 0.23 if k < 2 else 0.18, material, coll_name, parent=sroot,
                       bevel_res=2 if quality > 0.6 else 1)
    # red ties
    for k in range(6):
        x = -width / 2 + 0.7 + (width - 1.4) * k / 5.0
        lib.torus(f"{name}_Tie{k}", 0.34, 0.035, (x, -0.40, yz - 0.42 - sag * math.sin(math.pi * ((x / width) + 0.5)) * 0.5),
                  (math.radians(80), 0, 0), "fabric_red", coll_name, parent=sroot, major_seg=14, minor_seg=5,
                  scale=(1.0, 1.0, 0.85))
    lib.sphere(name + "_YardBlock", 0.2, (0, -0.18, yz + 0.22), scale=(0.8, 0.7, 1.0), material="wood_weathered",
               coll_name=coll_name, parent=sroot, segments=10, rings=6)
    return sroot


def flag_pennant(name, mast_top, parent, coll_name, length=4.2, height=1.25, texture="banner_citong",
                 align="aft", wave_amp=0.35, rot_z=0.0, material_override=None):
    """A wavy flag streaming aft (-X) from a masthead."""
    top = Vector(mast_top)
    root = lib.empty(name + "_Root", top, (0, 0, rot_z), coll_name, parent)
    nx = 14
    ny = 4
    L = length
    H = height
    mat = material_override or texture

    def fn(u, v):
        # u along length streaming aft (-X); v vertical (top at z=0)
        x = -L * u if align == "aft" else -L * u
        z = -H * (1 - v) + 0.15 * u * (-H * 0.25)
        # swallow tail cut at the fly end
        y = wave_amp * math.sin(u * 7.5 + v * 1.2) * (u ** 0.7)
        y += 0.25 * wave_amp * math.sin(u * 3.1 + 2.0) * u
        # taper flag height toward the fly
        z = z + (-H * (1 - v)) * 0.0
        return (x, y, z)

    def uvf(u, v):
        return (1.0 - u, v)

    lib.grid_mesh(name + "_Cloth", nx, ny, fn, mat, coll_name, parent=root, smooth=True, uv_fn=uvf)
    # two white streamers?  small red ribbon tails
    return root


def build_rigging(name, shape, masts, mainsail, foresail, parent, coll_name, quality=1.0,
                  shrouds_cfg=None, sheets=True):
    """Standing and running rigging for a three-masted junk.  masts = dict of Mast."""
    q = quality
    main = masts["main"]
    fore = masts["fore"]
    mizzen = masts["mizzen"]
    rope_objs = []
    # ---- shrouds + ratlines ------------------------------------------------
    def add_shrouds(mast, offsets, levels, anchors_z=None, tag="Main"):
        mx = mast.base.x
        top = mast.top
        top_pt = top + Vector((0, 0, -0.6))
        for side, side_name in ((1, "P"), (-1, "S")):
            anchors = []
            for dx in offsets:
                x = mx + dx
                t = shape.t_of_x(x)
                y = side * (shape.half_beam(t) * 1.03 + 0.10)
                z = shape.sheer(t) + shape.bulwark_h + 0.05
                anchors.append((x, y, z))
                # deadeye
                lib.sphere(f"{name}_{tag}_Deadeye_{side_name}_{dx:.1f}", 0.15, (x, y, z + 0.10),
                           material="wood_weathered", coll_name=coll_name, parent=parent, segments=10, rings=6)
                # chainplate
                lib.box(f"{name}_{tag}_Chain_{side_name}_{dx:.1f}", (0.14, 0.06, 0.45), (x, y, z - 0.20),
                        material="iron", coll_name=coll_name, parent=parent, tile=0.5)
            # shrouds
            splines = []
            for a in anchors:
                splines.append([tuple(top_pt), (lib.lerp(top_pt.x, a[0], 0.35), lib.lerp(top_pt.y, a[1], 0.35),
                                                   lib.lerp(top_pt.z, a[2], 0.35)), a])
            add_curve_set(f"{name}_{tag}_Shrouds_{side_name}", splines, 0.042, "rope", coll_name, parent, bevel_res=1)
            # ratlines
            rl = []
            for lv in range(levels):
                f = 0.10 + 0.78 * lv / max(1, levels - 1)
                # from top toward anchors
                def at(a):
                    return (lib.lerp(top_pt.x, a[0], f), lib.lerp(top_pt.y, a[1], f), lib.lerp(top_pt.z, a[2], f))
                for j in range(len(anchors) - 1):
                    rl.append([at(anchors[j]), at(anchors[j + 1])])
            if rl:
                add_curve_set(f"{name}_{tag}_Ratlines_{side_name}", rl, 0.022, "rope", coll_name, parent, bevel_res=1)

    # anchor offsets relative to mast x
    add_shrouds(main, (-1.7, 0.0, 1.7), 15 if q > 0.7 else 8, tag="Main")
    add_shrouds(fore, (-1.2, 0.05, 1.25), 11 if q > 0.7 else 6, tag="Fore")
    if q > 0.55:
        add_shrouds(mizzen, (-0.9, 0.9), 8 if q > 0.7 else 4, tag="Mizzen")
    # ---- stays -------------------------------------------------------------
    stays = []
    # main stay to foremast head, fore stay to bow stem, triatic stays
    stays.append(("MainStay", [tuple(main.top + Vector((0, 0, -1.2))), tuple(fore.top + Vector((0, 0, -2.2)))]))
    stays.append(("ForeStay", [tuple(fore.top + Vector((0, 0, -0.9))),
                               (shape.L / 2 + 1.9, 0, shape.sheer(1.0) + 2.35)]))
    stays.append(("MizzenStay", [tuple(mizzen.top + Vector((0, 0, -0.8))),
                                 tuple(main.top + Vector((0, 0, -4.5)))]))
    stays.append(("TriaticAft", [tuple(mizzen.top + Vector((0, 0, -0.7))),
                                 (-shape.L / 2 - 0.9, 0, shape.sheer(0.0) + 1.1)]))
    # bobstay
    stays.append(("BobStay", [(shape.L / 2 + 2.0, 0, shape.sheer(1.0) + 1.9),
                              (shape.L / 2 + 0.1, 0, 0.6)]))
    for tag, pts in stays:
        if len(pts) >= 2:
            lib.curve_tube(f"{name}_{tag}", pts, 0.048 if q > 0.6 else 0.035, "rope", coll_name, parent=parent,
                           bevel_res=1)
    # ---- halyards, lifts, sheets ------------------------------------------
    if mainsail:
        mroot = mainsail["root"]
        yard_z = mainsail["yard_z"]
        xl, xr = mainsail["xl"], mainsail["xr"]
        mx = float(main.base.x)
        # halyard from masthead down to yard
        lib.curve_tube(f"{name}_MainHalyard", [(mx + 0.3, -0.25, main.top.z - 0.6),
                                               (mx, -0.35, yard_z + 1.5), (mx - 0.25, -0.32, yard_z + 0.25)], 0.045,
                       "rope", coll_name, parent=parent, bevel_res=1)
        # lifts
        for xe, tag in ((xl, "L"), (xr, "R")):
            lib.curve_tube(f"{name}_MainLift_{tag}", [(mx + 0.15, -0.1, main.top.z - 1.8),
                                                     (xe, -0.16, yard_z + 0.25)], 0.034, "rope", coll_name,
                           parent=parent, bevel_res=1)
        # sheets from sail foot to deck
        for sgn, tag in ((-1, "L"), (1, "R")):
            x_foot = mx + sgn * (mainsail["w_bottom"] * 0.46 + 0.2)
            t = shape.t_of_x(x_foot)
            y_foot = sgn * (shape.half_beam(t) * 0.95)
            z_foot = shape.sheer(t) + shape.bulwark_h + 0.15
            p_sail = (mx + sgn * (mainsail["w_bottom"] * 0.44), -0.15, mainsail["z_bottom"] + 0.25)
            lib.curve_tube(f"{name}_MainSheet_{tag}", [p_sail, ((p_sail[0] + x_foot) / 2, (p_sail[1] + y_foot) / 2, (p_sail[2] + z_foot) / 2 - 0.5),
                                                       (x_foot, y_foot, z_foot)], 0.036, "rope", coll_name,
                           parent=parent, bevel_res=1)
    if foresail:
        mx = float(fore.base.x)
        yard_z = foresail["yard_z"]
        lib.curve_tube(f"{name}_ForeHalyard", [(mx + 0.2, -0.22, fore.top.z - 0.5),
                                              (mx, -0.30, yard_z + 1.1), (mx - 0.2, -0.30, yard_z + 0.2)], 0.04,
                       "rope", coll_name, parent=parent, bevel_res=1)
        for xe, tag in ((foresail["xl"], "L"), (foresail["xr"], "R")):
            lib.curve_tube(f"{name}_ForeLift_{tag}", [(mx + 0.1, -0.1, fore.top.z - 1.4),
                                                     (xe, -0.15, yard_z + 0.2)], 0.03, "rope", coll_name,
                           parent=parent, bevel_res=1)
        # sheets to the bow rail
        for sgn, tag in ((-1, "L"), (1, "R")):
            x_foot = mx + sgn * (foresail["w_bottom"] * 0.40)
            t = shape.t_of_x(x_foot)
            y_foot = sgn * (shape.half_beam(t) * 0.9)
            z_foot = shape.sheer(t) + shape.bulwark_h + 0.15
            p_sail = (mx + sgn * (foresail["w_bottom"] * 0.40), -0.12, foresail["z_bottom"] + 0.2)
            lib.curve_tube(f"{name}_ForeSheet_{tag}", [p_sail, ((p_sail[0] + x_foot) / 2, (p_sail[1] + y_foot) / 2, (p_sail[2] + z_foot) / 2 - 0.3),
                                                       (x_foot, y_foot, z_foot)], 0.032, "rope", coll_name,
                           parent=parent, bevel_res=1)
    # long backstays for visual richness
    if q > 0.6:
        for sgn, tag in ((-1, "L"), (1, "R")):
            t = 0.16
            x = shape.x_of_t(t)
            y = sgn * (shape.half_beam(t) * 1.03 + 0.1)
            z = shape.sheer(t) + shape.bulwark_h
            lib.curve_tube(f"{name}_Backstay_{tag}", [tuple(main.top + Vector((0, 0, -2.3))),
                                                      (x + 2.0, y * 0.8, (z + main.top.z) * 0.5), (x, y, z)],
                           0.035, "rope", coll_name, parent=parent, bevel_res=1)
    return rope_objs


def gable_triangle(name, x, yc, half_depth, z_eave, rise, thickness, material, coll_name, parent, facing=1):
    """Thin triangular gable infill under a roof whose ridge runs along X."""
    h = rise * 0.86
    x0, x1 = x - thickness / 2, x + thickness / 2
    verts = [(x0, yc - half_depth, z_eave), (x0, yc + half_depth, z_eave), (x0, yc, z_eave + h),
             (x1, yc - half_depth, z_eave), (x1, yc + half_depth, z_eave), (x1, yc, z_eave + h)]
    faces = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    return lib.mesh_obj(name, verts, faces, material, coll_name, parent=parent, smooth=False, tile=2.0, recalc=True)


def ship_deckhouse(name, x_center, y_center, wx, wy, base_z, wall_h, roof_rise, parent, coll_name,
                   wall_mat="wood_red", trim_mat="wood_teak", roof_overhang=0.75, windows=True,
                   door_pos=None, quality=1.0, sign_material=None, gable_mat="lime_plaster",
                   roof_quality=0.95, lantern=False, plinth=True):
    root = lib.empty(name + "_Root", (x_center, y_center, base_z), coll_name=coll_name, parent=parent)
    q = quality
    # main wall volume
    lib.box(name + "_Walls", (wx, wy, wall_h), (0, 0, wall_h / 2), material=wall_mat, coll_name=coll_name,
            parent=root, tile=1.8, bevel=0.03 if lib.LOD == "hero" else 0.0)
    # plinth and upper trim
    if plinth:
        lib.box(name + "_Plinth", (wx + 0.14, wy + 0.14, 0.32), (0, 0, 0.16), material="wood_weathered",
                coll_name=coll_name, parent=root, tile=1.2)
    lib.box(name + "_Lintel", (wx + 0.18, wy + 0.18, 0.20), (0, 0, wall_h - 0.04), material=trim_mat,
            coll_name=coll_name, parent=root, tile=1.2)
    # corner posts
    for ix in (-1, 1):
        for iy in (-1, 1):
            lib.box(f"{name}_Post_{ix}_{iy}", (0.18, 0.18, wall_h + 0.06),
                    (ix * (wx / 2 - 0.03), iy * (wy / 2 - 0.03), wall_h / 2), material=trim_mat,
                    coll_name=coll_name, parent=root, tile=1.0, bevel=0.025 if lib.LOD == "hero" else 0.0)
    # gable triangles
    for sx in (-1, 1):
        gable_triangle(f"{name}_Gable_{sx}", sx * wx / 2, 0, wy / 2, wall_h, roof_rise, 0.10, gable_mat,
                       coll_name, root)
    # roof
    arch_lib.make_gable_roof(name + "_Roof", wx + 2 * roof_overhang, wy + 2 * roof_overhang, roof_rise,
                             loc=(0, 0, wall_h + 0.03), parent=root, coll_name=coll_name, quality=roof_quality,
                             eave_upturn=0.28, ridge_upturn=0.42, rafters=True)
    # south-facing windows and door
    if windows:
        nwin = max(1, int((wx - 1.0) / 1.25))
        for k in range(nwin):
            x = -wx / 2 + (k + 0.5) * wx / nwin
            if door_pos is not None and abs(x - door_pos[0]) < 0.95:
                continue
            arch_lib.window_figure(f"{name}_Win_{k}", (x, -wy / 2 - 0.015, wall_h * 0.58), width=0.74,
                                   height=0.92, parent=root, coll_name=coll_name, glowing=True,
                                   frame_mat="wood_weathered")
            # small sill
            lib.box(f"{name}_Sill_{k}", (1.0, 0.14, 0.08), (x, -wy / 2 - 0.06, wall_h * 0.58 - 0.54),
                    material=trim_mat, coll_name=coll_name, parent=root, tile=0.8)
    if door_pos is not None:
        dx, dw, dh = door_pos
        # door figure hangs below its loc; threshold top at base_z
        arch_lib.door_figure(f"{name}_Door", (dx, -wy / 2 - 0.02, dh), width=dw, height=dh, parent=root,
                             coll_name=coll_name, material="wood_red", has_step=False)
    if sign_material:
        arch_lib.sign_board(f"{name}_Sign", sign_material, width=min(2.2, wx * 0.35), height=min(0.68, wx * 0.11),
                            loc=(0, -wy / 2 - 0.11, wall_h - 0.42), parent=root, coll_name=coll_name)
    if lantern and lib.LOD == "hero":
        for sgn in (-1, 1):
            pf.make_lantern(f"{name}_EaveLantern_{sgn}", (sgn * wx * 0.40, -wy / 2 - 0.7, wall_h + 0.25),
                            scale=0.72, color="lantern_red", parent=root, coll_name=coll_name, hang=0.25, tassel=True)
    return root


# ---------------------------------------------------------------------------
# The hero ship: a great three-masted Quanzhou ocean junk
# ---------------------------------------------------------------------------
def build_main_junk():
    root = lib.empty("MainJunk_ROOT", (0.0, -38.0, 0.0), coll_name="SHIP_Main")
    shape = JunkShape(L=44.0, B=12.8, freeboard=4.0, bow_rise=2.9, stern_rise=3.3,
                      draft=3.15, bow_keel=4.5, stern_keel=1.9, bulwark_h=1.15)
    coll = "SHIP_Main"
    build_hull_mesh("MainJunk_Hull", shape, root, coll, quality=1.0)
    build_hull_details("MainJunk", shape, root, coll, quality=1.0, ribs=26)
    build_bulwark("MainJunk", shape, root, coll, quality=1.0, ports=True)
    build_deck("MainJunk_Deck", shape, root, coll, quality=1.0)
    coll_rig = "SHIP_Rigging"

    # ------------------------------------------------------------------ masts
    deck_main = shape.deck_z(1.0, 0)
    deck_fore = shape.deck_z(14.2, 0)
    deck_miz = shape.deck_z(-10.6, 0)
    main_top = Vector((1.75, 0.0, 33.8))
    fore_top = Vector((14.65, 0.0, 26.6))
    miz_top = Vector((-10.95, 0.0, 21.8))
    main_mast = build_mast("MainMast", (1.0, 0, -3.0), main_top, root, coll, r_base=0.54, r_top=0.21,
                           deck_z=deck_main, bands=8, quality=1.0, platform=True, sleeve_len=2.4)
    fore_mast = build_mast("ForeMast", (14.2, 0, -2.45), fore_top, root, coll, r_base=0.43, r_top=0.18,
                           deck_z=deck_fore, bands=6, quality=1.0, platform=False, sleeve_len=2.0)
    miz_mast = build_mast("MizzenMast", (-10.6, 0, -2.8), miz_top, root, coll, r_base=0.37, r_top=0.16,
                          deck_z=deck_miz, bands=5, quality=1.0, platform=False, sleeve_len=1.8)
    masts = {"main": main_mast, "fore": fore_mast, "mizzen": miz_mast}

    # ------------------------------------------------------------------ sails
    mainsail = lugsail("MainSail", shape, main_mast, z_bottom=9.7, z_top=27.3, w_bottom=15.2, w_top=17.4,
                       belly=1.65, material="sail_main", yaw_deg=6.0, battens=10, parent=root, coll_name=coll,
                       quality=1.0, x_offset_bottom=-0.55, x_offset_top=-0.22, mast_x=1.0)
    foresail = lugsail("ForeSail", shape, fore_mast, z_bottom=8.5, z_top=23.9, w_bottom=10.0, w_top=12.2,
                       belly=1.15, material="sail_red", yaw_deg=9.0, battens=9, parent=root, coll_name=coll,
                       quality=1.0, x_offset_bottom=-0.50, x_offset_top=-0.20, mast_x=14.2)
    furled = furled_sail("MizzenSail", mast_x=-10.6, z_top=20.4, width=9.2, parent=root, coll_name=coll,
                         material="fabric_cream", yaw_deg=-5.0, quality=1.0, sag=0.28)

    # ------------------------------------------------------------------ rigging
    build_rigging("MainJunk", shape, masts, mainsail, foresail, root, coll_rig, quality=1.0)

    # ------------------------------------------------------------------ flags
    lib.cylinder("MainMast_Truck", 0.10, 2.0, (main_top.x, 0, main_top.z + 0.9), material="wood_teak",
                 coll_name=coll, parent=root, segments=8, tile=0.6)
    flag_pennant("MainFlag", (main_top.x, 0, main_top.z + 1.85), root, coll, length=5.4, height=1.8,
                 texture="flag_citong", wave_amp=0.42)
    flag_pennant("MainPennant", (main_top.x, -0.1, main_top.z + 0.85), root, coll, length=3.2, height=0.55,
                 texture="flag_shunfeng", wave_amp=0.35)
    lib.cylinder("ForeMast_Truck", 0.09, 1.5, (fore_top.x, 0, fore_top.z + 0.65), material="wood_teak",
                 coll_name=coll, parent=root, segments=8, tile=0.6)
    flag_pennant("ForeFlag", (fore_top.x, 0, fore_top.z + 1.4), root, coll, length=4.2, height=1.45,
                 texture="flag_shunfeng", wave_amp=0.38)
    flag_pennant("MizzenFlag", (miz_top.x, 0, miz_top.z + 0.9), root, coll, length=2.2, height=1.75,
                 texture="banner_quan", wave_amp=0.30)
    # small triangular streamers at the stem head and stern
    lib.cloth_panel("BowStreamer", 0.42, 3.4, (shape.L / 2 + 2.5, 0.0, shape.sheer(1.0) + 3.1),
                    material="fabric_red", coll_name=coll, parent=root, nx=3, ny=9, amp=0.35, freq=2.4,
                    phase=0.4, anchor="top")
    lib.cloth_panel("SternStreamer", 0.35, 2.6, (-shape.L / 2 - 1.1, 0.0, shape.sheer(0.0) + 2.1),
                    material="fabric_red", coll_name=coll, parent=root, nx=3, ny=8, amp=0.30, freq=2.2,
                    phase=1.2, anchor="top")

    # ------------------------------------------------------------------ raised stern
    poop_top = 7.27
    lib.box("MainJunk_PoopDeck", (7.9, 7.3, 0.22), (-16.65, 0, poop_top - 0.11), material="wood_deck",
            coll_name=coll, parent=root, tile=1.8, bevel=0.03 if lib.LOD == "hero" else 0.0)
    # beam ends showing under the deck lip
    for k in range(9):
        y = -3.3 + 6.6 * k / 8.0
        lib.box(f"MainJunk_PoopBeam{k}", (0.26, 0.24, 0.34), (-12.62, y, poop_top - 0.46), material="wood_teak",
                coll_name=coll, parent=root, tile=1.0)
    # bulkhead under the poop deck (leaves the visual gap dark like a real ship)
    lib.box("MainJunk_PoopBulkhead", (0.30, 6.6, 2.55), (-13.0, 0, 5.68), material="wood_weathered",
            coll_name=coll, parent=root, tile=1.8)
    # a closed cabin door under the poop overhang
    lib.plane("MainJunk_PoopUnderDoor", 0.95, 1.75, (-13.18, 1.5, 5.62), rot=(0, 0, -math.pi / 2),
              material="window_dim", coll_name=coll, parent=root)
    for sgn in (-1, 1):
        lib.box(f"MainJunk_PoopUnderDoorPost_{sgn}", (0.14, 0.14, 2.0), (-13.17, 1.5 + sgn * 0.58, 5.55),
                material="wood_red", coll_name=coll, parent=root, tile=1.0)
    # poop bulwark railings
    for side, sname in ((1, "P"), (-1, "S")):
        y = side * 3.42
        for k in range(7):
            x = -20.1 + 7.4 * k / 6.0
            lib.cylinder(f"MainJunk_PoopRailPost_{sname}{k}", 0.065, 1.12, (x, y, poop_top + 0.50),
                         material="wood_red", coll_name=coll, parent=root, segments=8, tile=0.8)
        lib.curve_tube(f"MainJunk_PoopRailTop_{sname}",
                       [(x, y, poop_top + 1.08) for x in [-20.25 + 7.55 * k / 8 for k in range(9)]], 0.075,
                       "wood_red", coll, parent=root, bevel_res=2)
        lib.curve_tube(f"MainJunk_PoopRailMid_{sname}",
                       [(x, y, poop_top + 0.62) for x in [-20.25 + 7.55 * k / 8 for k in range(9)]], 0.045,
                       "wood_red", coll, parent=root, bevel_res=1)
    # stern gable house
    ship_deckhouse("SternHouse", x_center=-16.2, y_center=0.0, wx=5.45, wy=4.75, base_z=poop_top,
                   wall_h=2.30, roof_rise=1.20, parent=root, coll_name=coll, wall_mat="wood_red",
                   trim_mat="wood_teak", roof_overhang=0.65, windows=True, door_pos=None, quality=1.0,
                   gable_mat="lime_plaster", roof_quality=0.95, lantern=True)
    # white plaster dado panels & a small name board on the stern house
    lib.box("SternHouse_Dado", (5.5, 4.80, 0.62), (-16.2, 0, poop_top + 0.48), material="lime_plaster",
            coll_name=coll, parent=root, tile=1.5)
    arch_lib.sign_board("SternHouse_Plaque", "banner_quan", width=1.35, height=1.35,
                        loc=(-16.2, -2.47, poop_top + 2.0), parent=root, coll_name=coll)
    # stern plaque on the transom
    lib.plane("MainJunk_TransomPlaque", 2.07, 2.07, (-22.02, 0.0, 5.35), rot=(0, 0, -math.pi / 2),
              material="banner_quan", coll_name=coll, parent=root)
    # triple stern lantern arms + large lanterns
    lantern_specs = []
    for side, sname in ((1, "P"), (-1, "S")):
        pts = [(-20.35, side * 2.95, 8.15), (-20.95, side * 2.65, 8.95), (-21.45, side * 2.28, 9.55),
               (-21.52, side * 2.05, 9.80)]
        lib.curve_tube(f"MainJunk_SternLanternArm_{sname}", pts, 0.085, "wood_red", coll, parent=root, bevel_res=2)
        pf.make_lantern(f"MainJunk_SternLantern_{sname}", (-21.52, side * 2.05, 9.80), scale=1.45,
                        color="lantern_red", parent=root, coll_name=coll, hang=0.45, tassel=True)
        lantern_specs.append(((-21.52, -38 + side * 2.05, 9.05), 240))
    # stern rail across the transom top (behind the house)
    lib.curve_tube("MainJunk_SternRailTop",
                   [(-20.55, -3.25 + 6.5 * k / 8, poop_top + 1.10) for k in range(9)], 0.075, "wood_red", coll,
                   parent=root, bevel_res=2)

    # ------------------------------------------------------------------ mid deckhouse
    mid_base = shape.deck_z(-5.0, 0) + 0.03
    ship_deckhouse("MidshipHouse", x_center=-5.0, y_center=0.0, wx=4.75, wy=4.45, base_z=mid_base,
                   wall_h=2.15, roof_rise=1.02, parent=root, coll_name=coll, wall_mat="wood_red",
                   trim_mat="wood_teak", roof_overhang=0.60, windows=True, door_pos=(-1.25, 0.92, 1.72),
                   quality=1.0, gable_mat="lime_plaster", roof_quality=0.95, lantern=True)
    lib.box("MidshipHouse_Dado", (4.80, 4.50, 0.54), (-5.0, 0, mid_base + 0.42), material="lime_plaster",
            coll_name=coll, parent=root, tile=1.4)
    # tiny galley chimney
    lib.box("MidshipHouse_Chimney", (0.36, 0.36, 1.15), (-6.35, 0.95, mid_base + 3.55),
            material="wood_weathered", coll_name=coll, parent=root, tile=0.8)
    lib.box("MidshipHouse_ChimneyCap", (0.52, 0.52, 0.10), (-6.35, 0.95, mid_base + 4.16),
            material="roof_tile", coll_name=coll, parent=root, tile=0.6)

    # ------------------------------------------------------------------ stairs to poop deck
    sy = 1.75
    x_bot, x_top = -9.35, -12.55
    z_bot = shape.deck_z(x_bot, sy) + 0.05
    nsteps = 8
    for i in range(nsteps):
        f = (i + 0.5) / nsteps
        x = lib.lerp(x_top, x_bot, f)
        z = lib.lerp(poop_top, z_bot, f)
        lib.box(f"PoopStairs_Tread{i}", ((x_bot - x_top) / nsteps + 0.05, 1.18, 0.075), (x, sy, z - 0.03),
                material="wood_deck", coll_name=coll, parent=root, tile=1.0)
    for sgn in (-1, 1):
        lib.box_between(f"PoopStairs_Stringer{sgn}", (x_bot + 0.05, sy + sgn * 0.63, z_bot - 0.18),
                        (x_top - 0.05, sy + sgn * 0.63, poop_top - 0.06), 0.15, 0.28, material="wood_red",
                        coll_name=coll, parent=root, tile=1.0)
    for k in range(4):
        f = k / 3.0
        x = lib.lerp(x_bot, x_top, f)
        z = lib.lerp(z_bot, poop_top, f)
        for sgn in (-1, 1):
            lib.cylinder(f"PoopStairs_RailPost{sgn}{k}", 0.05, 0.95, (x, sy + sgn * 0.66, z + 0.45),
                         material="wood_red", coll_name=coll, parent=root, segments=8, tile=0.6)
    for sgn in (-1, 1):
        lib.curve_tube(f"PoopStairs_RailRope{sgn}",
                       [(lib.lerp(x_bot, x_top, k / 8.0), sy + sgn * 0.66, lib.lerp(z_bot, poop_top, k / 8.0) + 0.90)
                        for k in range(9)], 0.035, "rope", coll, parent=root, bevel_res=1)

    # ------------------------------------------------------------------ foredeck windlass & hatch
    wx = 17.7
    wz = shape.deck_z(wx, 0) + 0.03
    for sgn in (-1, 1):
        lib.box(f"Windlass_Post{sgn}", (0.24, 0.24, 1.18), (wx, sgn * 1.0, wz + 0.59), material="wood_teak",
                coll_name=coll, parent=root, tile=1.0, bevel=0.03 if lib.LOD == "hero" else 0.0)
    lib.cylinder("Windlass_Barrel", 0.26, 2.5, (wx, 0, wz + 0.78), rot=(math.pi / 2, 0, 0), material="wood_teak",
                 coll_name=coll, parent=root, segments=16, tile=1.0)
    for k in range(5):
        lib.torus(f"Windlass_Rope{k}", 0.29, 0.042, (wx, -0.55 + 0.27 * k, wz + 0.78), rot=(math.pi / 2, 0, 0),
                  material="rope", coll_name=coll, parent=root, major_seg=16, minor_seg=6)
    # hatch grating
    hx, hy = 6.8, 0.0
    hz = shape.deck_z(hx, hy) + 0.05
    lib.box("Hatch_Frame", (2.9, 2.5, 0.42), (hx, hy, hz + 0.21), material="wood_teak", coll_name=coll, parent=root,
            tile=1.2, bevel=0.04 if lib.LOD == "hero" else 0.0)
    lib.box("Hatch_Recess", (2.35, 1.95, 0.05), (hx, hy, hz + 0.425), material="ink", coll_name=coll, parent=root,
            tile=1.0)
    for k in range(9):
        x = hx - 1.05 + 2.1 * k / 8.0
        lib.box(f"Hatch_Slat{k}", (0.12, 1.95, 0.07), (x, hy, hz + 0.46), material="wood_teak", coll_name=coll,
                parent=root, tile=0.8)
    # hatch cover leaning ajar
    lib.box("Hatch_Cover", (2.2, 1.8, 0.08), (hx + 0.2, hy + 0.35, hz + 0.62), rot=(math.radians(-18), 0, 0),
            material="wood_deck", coll_name=coll, parent=root, tile=1.2)

    # ------------------------------------------------------------------ deck cargo
    def dz(x, y):
        return shape.deck_z(x, y) + 0.02
    pf.crate("Deck_Crate1", (1.15, 0.82, 0.78), (4.0, -2.55, dz(4.0, -2.55)), rot=(0, 0, 0.18), label="ci",
             parent=root, coll_name=coll, seed=11)
    pf.crate("Deck_Crate2", (0.95, 0.75, 0.68), (4.15, -2.55, dz(4.0, -2.55) + 0.79), rot=(0, 0, -0.25),
             label="cha", parent=root, coll_name=coll, seed=12)
    pf.jar_cluster("Deck_JarsA", (7.7, -2.7, dz(7.7, -2.7)), parent=root, coll_name=coll, seed=21, count=4,
                   spread=0.55, scale=1.05)
    pf.bale("Deck_BaleA", (1.25, 0.78, 0.62), (10.4, -2.55, dz(10.4, -2.55)), rot=(0, 0, 0.1), label="si",
            parent=root, coll_name=coll, seed=31)
    pf.barrel("Deck_BarrelA", (12.4, -2.35, dz(12.4, -2.35)), radius=0.40, height=0.95, parent=root,
              coll_name=coll)
    pf.rope_coil("Deck_RopeA", (-1.3, -2.55, dz(-1.3, -2.55) + 0.02), radius=0.46, parent=root, coll_name=coll)
    pf.crate("Deck_Crate3", (1.2, 0.85, 0.8), (0.0, 2.75, dz(0.0, 2.75)), rot=(0, 0, -0.12), label="xiang",
             parent=root, coll_name=coll, seed=13)
    pf.jar_cluster("Deck_JarsB", (-2.0, 2.7, dz(-2.0, 2.7)), parent=root, coll_name=coll, seed=22, count=3,
                   spread=0.45, scale=0.95)
    pf.bale("Deck_BaleB", (1.3, 0.8, 0.65), (8.6, 2.65, dz(8.6, 2.65)), rot=(0, 0, -0.1), parent=root,
            coll_name=coll, seed=32, label="bo")
    pf.tea_chest("Deck_TeaChestA", (11.9, 2.55, dz(11.9, 2.55)), rot=(0, 0, 0.3), parent=root, coll_name=coll,
                 label="cha")
    pf.jar_crate("Deck_JarCrate", (16.3, 2.05, dz(16.3, 2.05)), rot=(0, 0, -0.08), parent=root, coll_name=coll,
                 seed=41)
    pf.rope_coil("Deck_RopeB", (18.9, -2.0, dz(18.9, -2.0) + 0.02), radius=0.42, parent=root, coll_name=coll)
    pf.barrel("Deck_BarrelB", (19.4, 2.2, dz(19.4, 2.2)), radius=0.36, height=0.85, parent=root, coll_name=coll)
    pf.sack("Deck_SacksA", (2.8, -2.75, dz(2.8, -2.75)), scale=1.0, rot=(0, 0, 1.2), parent=root, coll_name=coll,
            seed=3)
    pf.sack("Deck_SacksB", (3.25, -2.55, dz(3.25, -2.55)), scale=0.9, rot=(0, 0, 2.1), parent=root,
            coll_name=coll, seed=4)
    # poop deck cargo
    pf.tea_chest("Poop_TeaChest", (-19.3, 2.2, poop_top + 0.01), rot=(0, 0, 0.4), parent=root, coll_name=coll)
    pf.rope_coil("Poop_Rope", (-14.0, -2.4, poop_top + 0.02), radius=0.38, parent=root, coll_name=coll)

    # ------------------------------------------------------------------ rail lanterns & yard lanterns
    small_lantern_locs = []
    for x in (-20.0, -14.4, -8.2, -3.0, 5.4, 11.0, 16.4, 19.8):
        t = shape.t_of_x(x)
        z = shape.sheer(t) + shape.bulwark_h + 0.62
        y = -(shape.half_beam(t) * 1.015 + 0.32)
        pf.make_lantern(f"RailLantern_S_{x:.0f}", (x, y, z), scale=0.70, color="lantern_red" if int(abs(x)) % 2 else "lantern_gold",
                        parent=root, coll_name=coll, hang=0.32, tassel=True)
        small_lantern_locs.append((x, y, z))
    for x in (-18.0, -8.5, 3.5, 12.5, 18.5):
        t = shape.t_of_x(x)
        z = shape.sheer(t) + shape.bulwark_h + 0.62
        y = (shape.half_beam(t) * 1.015 + 0.32)
        pf.make_lantern(f"RailLantern_P_{x:.0f}", (x, y, z), scale=0.62, color="lantern_red",
                        parent=root, coll_name=coll, hang=0.30, tassel=True)
    # hanging lanterns from the main & fore yards
    for sroot_info, tag, sroot in ((mainsail, "Main", mainsail["root"]), (foresail, "Fore", foresail["root"])):
        yz = sroot_info["yard_z"]
        for xe, side_tag in ((sroot_info["xl"] + 0.45, "L"), (sroot_info["xr"] - 0.45, "R")):
            pf.make_lantern(f"{tag}YardLantern_{side_tag}", (xe, -0.15, yz + 0.10), scale=0.95,
                            color="lantern_red", parent=sroot, coll_name=coll, hang=0.55, tassel=True)
    # extra warm lanterns at deckhouse corners are created inside ship_deckhouse

    # ------------------------------------------------------------------ wharf connections & fenders
    build_wharf_connections(shape, root)

    # ------------------------------------------------------------------ practical lights for Cycles
    if lib.LOD == "hero":
        for k, (p, power) in enumerate(lantern_specs):
            lib.add_point_light(f"Ship_SternLanternLight_{k}", p, energy=power, color=(1.0, 0.50, 0.22), radius=0.35)
        # warm window spill from the two deckhouses
        lib.add_point_light("Ship_SternHouseSpill", (-16.2, -40.9, 9.1), energy=150, color=(1.0, 0.55, 0.28), radius=0.4)
        lib.add_point_light("Ship_MidHouseSpill", (-5.0, -41.0, 6.6), energy=160, color=(1.0, 0.55, 0.28), radius=0.4)
        lib.add_point_light("Ship_MainYardGlow", (-5.8, -38.8, 26.9), energy=110, color=(1.0, 0.5, 0.22), radius=0.35)
        lib.add_point_light("Ship_ForeYardGlow", (10.0, -38.8, 23.4), energy=80, color=(1.0, 0.5, 0.22), radius=0.3)
        lib.add_point_light("Ship_DeckWarmFill", (3.0, -41.0, 7.0), energy=190, color=(1.0, 0.56, 0.3), radius=0.6)
    return root


def build_wharf_connections(shape, root):
    """World-space gangplank, mooring hawsers and fenders between the junk and wharf."""
    WY = -38.0
    coll = "ARCH_Quay"
    # gangplank
    gx = 6.0
    run, rise = 3.45, 1.48
    ang = math.atan2(rise, run)
    length = math.hypot(run, rise)
    p1 = (gx, -27.75, 2.72)
    p2 = (gx, -31.2, 2.72 + rise)
    cx, cy, cz = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, (p1[2] + p2[2]) / 2
    lib.box("Gangplank", (1.65, length + 0.2, 0.13), (cx, cy, cz), rot=(-ang, 0, 0), material="wood_teak",
            coll_name=coll, tile=1.2, bevel=0.025 if lib.LOD == "hero" else 0.0)
    # cleats
    for k in range(6):
        f = (k + 0.5) / 6.0
        px = cx
        py = lib.lerp(p1[1], p2[1], f)
        pz = lib.lerp(p1[2], p2[2], f) + 0.09
        lib.box(f"Gangplank_Cleat{k}", (1.5, 0.09, 0.05), (px, py, pz), rot=(-ang, 0, 0), material="wood_teak",
                coll_name=coll, tile=0.8)
    # hand ropes and posts
    for sgn in (-1, 1):
        xs = gx + sgn * 0.82
        for idx, (py, pz) in enumerate(((p1[1] + 0.1, p1[2]), (p2[1] - 0.1, p2[2]))):
            lib.cylinder(f"Gangplank_Post_{sgn}_{idx}", 0.055, 1.05, (xs, py, pz + 0.52),
                         material="bamboo_dark", coll_name=coll, segments=8, tile=0.6)
        lib.rope(f"Gangplank_Rail_{sgn}", (xs, p1[1] + 0.1, p1[2] + 0.98), (xs, p2[1] - 0.1, p2[2] + 0.98),
                 sag=0.22, radius=0.036, coll_name=coll, n=12)
    # platform at the head of the gangplank on the wharf
    lib.box("Gangplank_Landing", (2.3, 1.4, 0.12), (gx, -27.5, 2.68), material="wood_teak", coll_name=coll,
            tile=1.2, bevel=0.02 if lib.LOD == "hero" else 0.0)
    # hanging fenders
    for i, x in enumerate((2.0, 9.5, 13.0)):
        t = shape.t_of_x(x)
        yw = WY + shape.half_beam(t) * 0.98
        z = shape.sheer(t) - 0.55
        lib.sphere(f"Fender_{i}", 1.0, (x, yw - 0.15, z), scale=(0.30, 0.42, 0.62), material="burlap",
                   coll_name=coll, segments=14, rings=8, tile=0.6)
        lib.rope(f"FenderRope_{i}", (x, yw - 0.18, z + 0.4), (x, yw - 0.18, z + 1.2), sag=0.0, radius=0.035,
                 coll_name=coll)
        lib.torus(f"FenderTie_{i}", 0.28, 0.035, (x, yw - 0.16, z + 0.12), (math.pi / 2, 0, 0), "rope", coll,
                  major_seg=14, minor_seg=5)
    # mooring hawsers from ship cleats to wharf bollards
    lines = [
        ((14.5, shape.half_beam(shape.t_of_x(14.5)) * 0.99, shape.sheer(shape.t_of_x(14.5)) + 0.55),
         (8.6, -26.2, 3.5), 0.35, 0.055),
        ((10.2, shape.half_beam(shape.t_of_x(10.2)) * 0.99, shape.sheer(shape.t_of_x(10.2)) + 0.5),
         (8.6, -26.2, 3.55), 0.45, 0.055),
        ((2.6, shape.half_beam(shape.t_of_x(2.6)) * 0.99, shape.sheer(shape.t_of_x(2.6)) + 0.5),
         (1.2, -26.2, 3.5), 0.38, 0.055),
        ((-6.5, shape.half_beam(shape.t_of_x(-6.5)) * 0.99, shape.sheer(shape.t_of_x(-6.5)) + 0.5),
         (-8.2, -26.2, 3.5), 0.42, 0.055),
        ((-13.5, shape.half_beam(shape.t_of_x(-13.5)) * 0.99, shape.sheer(shape.t_of_x(-13.5)) + 0.55),
         (-16.8, -26.2, 3.62), 0.6, 0.05),
    ]
    for i, (ship_local, bollard, sag, rad) in enumerate(lines):
        p_ship = (ship_local[0], WY + ship_local[1], ship_local[2])
        lib.rope(f"MooringHawser_{i}", p_ship, bollard, sag=sag, radius=rad, coll_name=coll, n=16, bevel_res=2)
        # a loop of rope round the bollard
        lib.torus(f"MooringLoop_{i}", 0.36, 0.045, (bollard[0], bollard[1], bollard[2] - 0.45),
                  material="rope", coll_name=coll, major_seg=16, minor_seg=6)


def build_secondary_junk(name, center, rot_deg, L, B, quality=0.7, scheme="plain", flag="flag_citong",
                         coll_name="SHIP_Other", distant=False, lanterns=True, sway=0.0):
    q = quality
    root = lib.empty(name + "_ROOT", center, (0, 0, math.radians(rot_deg)), coll_name=coll_name)
    ratio = B / 12.8
    shape = JunkShape(L=L, B=B, freeboard=4.0 * ratio, bow_rise=2.9 * ratio, stern_rise=3.3 * ratio,
                      draft=3.15 * ratio, bow_keel=4.5 * ratio, stern_keel=1.9 * ratio,
                      bulwark_h=max(0.72, 0.086 * B))
    s = L / 44.0
    build_hull_mesh(name + "_Hull", shape, root, coll_name, quality=q)
    build_hull_details(name, shape, root, coll_name, quality=q, ribs=int(26 * s), red_wale=True)
    build_bulwark(name, shape, root, coll_name, quality=max(0.5, q), ports=(q > 0.5))
    build_deck(name + "_Deck", shape, root, coll_name, quality=q)
    # masts scaled from the hero junk
    main_x, fore_x, miz_x = 1.0 * s, 14.2 * s, -10.6 * s
    fb = shape.fb
    main_top_z = fb + 0.677 * L + 0.4
    fore_top_z = fb + 0.514 * L + 0.3
    miz_top_z = fb + 0.405 * L + 0.2
    deck_main = shape.deck_z(main_x, 0)
    deck_fore = shape.deck_z(fore_x, 0)
    deck_miz = shape.deck_z(miz_x, 0)
    main_mast = build_mast(name + "_MainMast", (main_x, 0, shape.keel(shape.t_of_x(main_x)) + 0.15),
                           (main_x + 0.75 * s, 0, main_top_z), root, coll_name, r_base=0.54 * s, r_top=0.21 * s,
                           deck_z=deck_main, bands=int(7 * q) + 1, quality=q, platform=False, sleeve_len=1.8 * s + 0.3)
    fore_mast = build_mast(name + "_ForeMast", (fore_x, 0, shape.keel(shape.t_of_x(fore_x)) + 0.15),
                           (fore_x + 0.45 * s, 0, fore_top_z), root, coll_name, r_base=0.43 * s, r_top=0.18 * s,
                           deck_z=deck_fore, bands=int(5 * q) + 1, quality=q, platform=False, sleeve_len=1.5 * s + 0.3)
    miz_mast = build_mast(name + "_MizzenMast", (miz_x, 0, shape.keel(shape.t_of_x(miz_x)) + 0.15),
                          (miz_x - 0.35 * s, 0, miz_top_z), root, coll_name, r_base=0.37 * s, r_top=0.16 * s,
                          deck_z=deck_miz, bands=int(4 * q) + 1, quality=q, platform=False, sleeve_len=1.2 * s + 0.3)
    masts = {"main": main_mast, "fore": fore_mast, "mizzen": miz_mast}
    main_mat = "sail_red" if scheme in ("red",) else "sail_plain"
    fore_mat = "sail_plain"
    mainsail = lugsail(name + "_MainSail", shape, main_mast,
                       z_bottom=main_top_z - 0.545 * L, z_top=main_top_z - 0.147 * L,
                       w_bottom=0.345 * L, w_top=0.395 * L, belly=0.0375 * L, material=main_mat,
                       yaw_deg=6.0 + sway, battens=10, parent=root, coll_name=coll_name, quality=q,
                       x_offset_bottom=-0.0125 * L, x_offset_top=-0.005 * L, mast_x=main_x)
    foresail = lugsail(name + "_ForeSail", shape, fore_mast,
                       z_bottom=fore_top_z - 0.412 * L, z_top=fore_top_z - 0.0614 * L,
                       w_bottom=0.227 * L, w_top=0.277 * L, belly=0.0261 * L, material=fore_mat,
                       yaw_deg=9.0 - sway * 0.5, battens=9, parent=root, coll_name=coll_name, quality=q,
                       x_offset_bottom=-0.0113 * L, x_offset_top=-0.0045 * L, mast_x=fore_x)
    furled = furled_sail(name + "_MizzenSail", mast_x=miz_x, z_top=miz_top_z - 0.032 * L, width=0.209 * L,
                         parent=root, coll_name=coll_name, material="fabric_cream", yaw_deg=-5.0, quality=q,
                         sag=0.075 * L)
    if not distant:
        build_rigging(name, shape, masts, mainsail, foresail, root, coll_name, quality=max(0.45, q * 0.9))
    # flags
    flag_tex = flag
    if not distant:
        flag_pennant(name + "_Flag", (main_mast.top.x, 0, main_top_z + 1.45 * s + 0.3), root, coll_name,
                     length=5.0 * s + 0.6, height=1.65 * s + 0.35, texture=flag_tex, wave_amp=0.32 * s + 0.12)
        flag_pennant(name + "_ForeFlag", (fore_mast.top.x, 0, fore_top_z + 1.0 * s + 0.2), root, coll_name,
                     length=3.8 * s + 0.5, height=1.3 * s + 0.3, texture="flag_shunfeng" if flag_tex != "flag_shunfeng" else "flag_citong",
                     wave_amp=0.28 * s + 0.1)
        flag_pennant(name + "_MizzenFlag", (miz_mast.top.x, 0, miz_top_z + 0.8 * s + 0.1), root, coll_name,
                     length=1.6 * s + 0.4, height=1.3 * s + 0.4, texture="banner_quan", wave_amp=0.2 * s + 0.08)
    # deckhouse
    if not distant and q > 0.42:
        dh_x = -5.0 * s
        dh_z = shape.deck_z(dh_x, 0) + 0.04
        dh_wx = 4.6 * s
        dh_wy = min(4.2 * s + 0.3, shape.half_beam(shape.t_of_x(dh_x)) * 1.15)
        ship_deckhouse(name + "_House", x_center=dh_x, y_center=0.0, wx=dh_wx, wy=dh_wy, base_z=dh_z,
                       wall_h=max(1.65, 2.15 * s + 0.4), roof_rise=max(0.72, 1.0 * s + 0.2), parent=root,
                       coll_name=coll_name, wall_mat="wood_red", trim_mat="wood_teak",
                       roof_overhang=0.42 + 0.25 * s, windows=True, door_pos=None, quality=max(0.6, q),
                       gable_mat="lime_plaster", roof_quality=max(0.6, q), lantern=False, plinth=True)
    # deck cargo
    if not distant and q > 0.45:
        def dz(x, y):
            return shape.deck_z(x, y) + 0.02
        pf.crate(name + "_CrateA", (0.85 * s + 0.25, 0.65 * s + 0.2, 0.66 * s + 0.2),
                 (3.6 * s, -0.26 * B, dz(3.6 * s, -0.26 * B)), rot=(0, 0, 0.2), label="ci", parent=root,
                 coll_name=coll_name, detailed=False, seed=sum(ord(c) for c in name) & 0xFFFF)
        pf.jar_cluster(name + "_Jars", (6.9 * s, -0.26 * B, dz(6.9 * s, -0.26 * B)), parent=root,
                       coll_name=coll_name, seed=(sum(ord(c) for c in name) + 7) & 0xFFFF, count=3, spread=0.4 * s + 0.15,
                       scale=0.8 * s + 0.25)
        pf.rope_coil(name + "_Rope", (-1.6 * s, 1.6 * s, dz(-1.6 * s, 1.6 * s) + 0.02), radius=0.32 * s + 0.12,
                     parent=root, coll_name=coll_name)
    # lanterns
    if (not distant) and lanterns:
        lx_positions = [-0.43 * L, -0.25 * L, 0.02 * L, 0.22 * L, 0.39 * L]
        for k, lx in enumerate(lx_positions):
            t = shape.t_of_x(lx)
            yy = -(shape.half_beam(t) * 1.015 + 0.24)
            zz = shape.sheer(t) + shape.bulwark_h + 0.45
            pf.make_lantern(f"{name}_RailLantern{k}", (lx, yy, zz), scale=0.55, color="lantern_red" if k % 2 == 0 else "lantern_gold",
                            parent=root, coll_name=coll_name, hang=0.26, tassel=True)
        if q > 0.55:
            for sgn in (-1, 1):
                pf.make_lantern(f"{name}_SternLantern{sgn}", (-L / 2 - 0.2, sgn * 0.75 * shape.half_beam(0.02), shape.sheer(0.0) + 1.35),
                                scale=0.9, color="lantern_red", parent=root, coll_name=coll_name, hang=0.35, tassel=True)
    return {"root": root, "shape": shape, "masts": masts, "L": L, "B": B}


def build_east_pier_ramp(ship_center=(61.0, -29.5), L=26.0, B=7.2):
    """Short gangplank from the east pier to the junk moored beside it."""
    ratio = B / 12.8
    shape = JunkShape(L=L, B=B, freeboard=4.0 * ratio, bow_rise=2.9 * ratio, stern_rise=3.3 * ratio,
                      draft=3.15 * ratio, bow_keel=4.5 * ratio, stern_keel=1.9 * ratio, bulwark_h=0.72)
    t = 0.5
    world_side_y = ship_center[1] + shape.half_beam(t) * 0.98
    world_deck_z = shape.deck_z(0, 0) + 0.05
    p1 = (ship_center[0], -21.35, 2.72)
    p2 = (ship_center[0], world_side_y + 0.2, world_deck_z)
    dy = p2[1] - p1[1]
    dz = p2[2] - p1[2]
    # rises toward -Y (toward the ship)
    ang = math.atan2(dz, dy)
    length = math.hypot(dy, dz)
    cx, cy, cz = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, (p1[2] + p2[2]) / 2
    lib.box("EastPierJunk_Gangplank", (1.35, length + 0.1, 0.12), (cx, cy, cz), rot=(ang, 0, 0),
            material="wood_teak", coll_name="ARCH_Quay", tile=1.1,
            bevel=0.02 if lib.LOD == "hero" else 0.0)
    for sgn in (-1, 1):
        xs = cx + sgn * 0.72
        for idx, (py, pz) in enumerate(((-21.45, 2.72), (p2[1] - 0.1, p2[2]))):
            lib.cylinder(f"EastPierJunk_RampPost_{sgn}_{idx}", 0.045, 0.95, (xs, py, pz + 0.47), material="bamboo_dark",
                         coll_name="ARCH_Quay", segments=8, tile=0.6)
        lib.rope(f"EastPierJunk_RampRail_{sgn}", (xs, -21.45, 2.72 + 0.92), (xs, p2[1] - 0.1, p2[2] + 0.92),
                 sag=0.22, radius=0.03, coll_name="ARCH_Quay", n=10)


def build_sampan(name, center, rot_deg, L=8.6, B=2.35, canopy=True, cargo=True, lantern=True,
                 coll_name="SHIP_Small", quality=0.62, flag_mat=None, covered=True):
    q = quality
    root = lib.empty(name + "_ROOT", center, (0, 0, math.radians(rot_deg)), coll_name=coll_name)
    shape = JunkShape(L=L, B=B, freeboard=0.62, bow_rise=0.52, stern_rise=0.46, draft=0.42,
                      bow_keel=0.95, stern_keel=0.75, bulwark_h=0.30)
    build_hull_mesh(name + "_Hull", shape, root, coll_name, quality=q, tile=1.2)
    build_hull_details(name, shape, root, coll_name, quality=q, ribs=8, red_wale=False)
    build_deck(name + "_Deck", shape, root, coll_name, quality=q, tile=1.0, camber=0.05)
    # gunwale rails
    N = 20
    for side, sname in ((1, "P"), (-1, "S")):
        pts = []
        for i in range(21):
            t = 0.02 + 0.96 * i / 20
            pts.append((shape.x_of_t(t), side * (shape.half_beam(t) * 1.02 + 0.03), shape.sheer(t) + shape.bulwark_h * 0.5))
        lib.curve_tube(f"{name}_Gunwale_{sname}", pts, 0.065, "wood_red", coll_name, parent=root, bevel_res=1)
    if canopy:
        # woven mat canopy: bamboo hoops + arched mat
        x0, x1 = -0.28 * L, 0.14 * L
        R = B * 0.44
        zc = shape.deck_z(0, 0) + 0.05
        nhoop = 4
        for k in range(nhoop):
            x = lib.lerp(x0, x1, k / (nhoop - 1))
            pts = []
            for j in range(11):
                a = math.pi * j / 10
                pts.append((x, math.cos(a) * R, zc + 0.15 + math.sin(a) * R * 1.25))
            lib.curve_tube(f"{name}_Hoop{k}", pts, 0.036, "bamboo_dark", coll_name, parent=root, bevel_res=1)
        def fn(u, v):
            x = lib.lerp(x0, x1, u)
            a = math.pi * (1.0 - v)  # v=0 south side, v=1 north side
            y = math.cos(a) * R
            z = zc + 0.15 + math.sin(a) * R * 1.25
            # sag in the middle along length
            z -= 0.05 * math.sin(math.pi * u) * math.sin(a)
            return (x, y, z)
        def uvf(u, v):
            return (u * 3.0, v * 1.4)
        lib.grid_mesh(name + "_Mat", 10, 8, fn, "burlap", coll_name, parent=root, smooth=True, uv_fn=uvf)
        # little side posts supporting the hoops
        for sgn in (-1, 1):
            for k in range(4):
                x = lib.lerp(x0, x1, k / 3.0)
                lib.cylinder(f"{name}_CanopyPost_{sgn}_{k}", 0.035, 0.55, (x, sgn * R * 0.92, zc + 0.30),
                             material="bamboo_dark", coll_name=coll_name, parent=root, segments=6, tile=0.5)
    if cargo:
        dzc = shape.deck_z(0, 0) + 0.05
        pf.jar_cluster(name + "_Jars", (0.26 * L, 0, dzc + 0.02), parent=root, coll_name=coll_name,
                       seed=(sum(ord(c) for c in name) + 3) & 0xFFFF, count=3, spread=B * 0.22, scale=0.68)
        pf.basket(name + "_Basket", (0.34 * L, 0.22 * B, dzc + 0.02), radius=0.26, height=0.22, content="grain",
                  parent=root, coll_name=coll_name, seed=5, handles=True)
        pf.rope_coil(name + "_Rope", (-0.38 * L, 0, dzc + 0.03), radius=0.26, turns=3.0, parent=root,
                     coll_name=coll_name, height=0.07)
    if lantern:
        # curved bamboo pole at the stern with a lantern
        pole_pts = [(-0.44 * L, 0, shape.sheer(shape.t_of_x(-0.44 * L)) + 0.1),
                    (-0.47 * L, 0, shape.sheer(0.05) + 1.55), (-0.52 * L, 0, shape.sheer(0.05) + 1.95)]
        lib.curve_tube(name + "_LanternPole", pole_pts, 0.035, "bamboo_dark", coll_name, parent=root, bevel_res=1)
        pf.make_lantern(name + "_SternLantern", pole_pts[-1], scale=0.75, color="lantern_red", parent=root,
                        coll_name=coll_name, hang=0.28, tassel=True)
    if flag_mat:
        # small flag on a short staff at the bow
        px = 0.43 * L
        pz = shape.sheer(shape.t_of_x(px)) + 1.35
        lib.cylinder(name + "_FlagPole", 0.03, 1.7, (px, 0, pz - 0.85 + 0.2), material="bamboo_dark", coll_name=coll_name,
                     parent=root, segments=6, tile=0.5)
        flag_pennant(name + "_Flag", (px, 0, pz + 0.15), root, coll_name, length=1.45, height=0.78,
                     texture=flag_mat, wave_amp=0.16)
    return root


def build_distant_sail(name, center, rot_deg, L=18.0, B=5.0, scheme="plain", scale_masts=0.62):
    coll = "SHIP_Other"
    root = lib.empty(name + "_ROOT", center, (0, 0, math.radians(rot_deg)), coll_name=coll)
    ratio = B / 12.8
    shape = JunkShape(L=L, B=B, freeboard=4.0 * ratio, bow_rise=2.9 * ratio, stern_rise=3.3 * ratio,
                      draft=3.15 * ratio, bow_keel=4.5 * ratio, stern_keel=1.9 * ratio, bulwark_h=0.8)
    build_hull_mesh(name + "_Hull", shape, root, coll, quality=0.32)
    build_deck(name + "_Deck", shape, root, coll, quality=0.3)
    fb = shape.fb
    main_x, fore_x = 0.02 * L, 0.32 * L
    m1top = fb + 0.80 * L * scale_masts
    m2top = fb + 0.62 * L * scale_masts
    m1 = build_mast(name + "_M1", (main_x, 0, shape.keel(shape.t_of_x(main_x)) + 0.2), (main_x + 0.3, 0, m1top),
                    root, coll, r_base=0.33 * ratio + 0.08, r_top=0.12, deck_z=shape.deck_z(main_x, 0), bands=2,
                    quality=0.3, sleeve_len=1.0)
    m2 = build_mast(name + "_M2", (fore_x, 0, shape.keel(shape.t_of_x(fore_x)) + 0.2), (fore_x + 0.2, 0, m2top),
                    root, coll, r_base=0.26 * ratio + 0.07, r_top=0.10, deck_z=shape.deck_z(fore_x, 0), bands=2,
                    quality=0.3, sleeve_len=0.8)
    s1 = lugsail(name + "_S1", shape, m1, z_bottom=m1top - 0.60 * L, z_top=m1top - 0.18 * L,
                 w_bottom=0.34 * L, w_top=0.37 * L, belly=0.03 * L,
                 material="sail_red" if scheme == "red" else "sail_plain", yaw_deg=6.0, battens=7, parent=root,
                 coll_name=coll, quality=0.3, x_offset_bottom=-0.012 * L, x_offset_top=-0.004 * L, mast_x=main_x)
    s2 = lugsail(name + "_S2", shape, m2, z_bottom=m2top - 0.45 * L, z_top=m2top - 0.12 * L,
                 w_bottom=0.24 * L, w_top=0.27 * L, belly=0.022 * L, material="sail_plain", yaw_deg=8.0,
                 battens=6, parent=root, coll_name=coll, quality=0.3, x_offset_bottom=-0.011 * L,
                 x_offset_top=-0.004 * L, mast_x=fore_x)
    flag_pennant(name + "_Flag", (m1.top.x, 0, m1top + 0.9), root, coll, length=2.8, height=0.95,
                 texture="flag_citong", wave_amp=0.25)
    return root


def build_ships():
    build_main_junk()
    # ---- moored, anchored and distant vessels ------------------------------
    build_secondary_junk("Junk_EastPier", (61.0, -29.8, 0.0), 0.0, L=26.0, B=7.2, quality=0.78,
                         scheme="plain", flag="flag_shunfeng", coll_name="SHIP_Other", sway=1.5)
    build_east_pier_ramp(ship_center=(61.0, -29.8), L=26.0, B=7.2)
    build_secondary_junk("Junk_Anchored_A", (24.0, -148.0, 0.0), 22.0, L=31.0, B=8.4, quality=0.68,
                         scheme="red", flag="flag_citong", coll_name="SHIP_Other", sway=-1.0)
    build_secondary_junk("Junk_Anchored_B", (-32.0, -168.0, 0.0), -14.0, L=28.5, B=7.8, quality=0.62,
                         scheme="plain", flag="flag_shunfeng", coll_name="SHIP_Other", sway=2.0)
    if lib.LOD == "hero":
        build_secondary_junk("Junk_Anchored_C", (55.0, -120.0, 0.0), 38.0, L=24.5, B=6.8, quality=0.60,
                             scheme="plain", flag="flag_shunfeng", coll_name="SHIP_Other", lanterns=False)
    if lib.LOD == "hero":
        build_distant_sail("Junk_Far_A", (-6.0, -225.0, 0.0), 12.0, L=21.0, B=5.6, scheme="red", scale_masts=0.78)
        build_distant_sail("Junk_Far_B", (42.0, -205.0, 0.0), -25.0, L=19.0, B=5.2, scheme="plain", scale_masts=0.72)
        build_distant_sail("Junk_Far_C", (-58.0, -198.0, 0.0), 28.0, L=18.0, B=4.8, scheme="plain", scale_masts=0.72)
        build_distant_sail("Junk_Far_D", (78.0, -235.0, 0.0), -8.0, L=22.0, B=5.8, scheme="red", scale_masts=0.76)
        build_distant_sail("Junk_Far_E", (-16.0, -270.0, 0.0), 18.0, L=17.0, B=4.6, scheme="plain", scale_masts=0.66)
    # ---- small harbour craft ----------------------------------------------
    build_sampan("Sampan_Wharf", (27.5, -18.5, 0.05), -8.0, L=8.8, B=2.35, canopy=True, cargo=True, lantern=True,
                 coll_name="SHIP_Small", quality=0.62, flag_mat=None)
    build_sampan("Sampan_EastPier", (78.0, -14.5, 0.05), 82.0, L=7.5, B=2.1, canopy=True, cargo=True, lantern=True,
                 coll_name="SHIP_Small", quality=0.55, flag_mat=None)
    build_sampan("Sampan_WestLanding", (-78.0, -21.5, 0.05), 4.0, L=9.4, B=2.5, canopy=True, cargo=True, lantern=True,
                 coll_name="SHIP_Small", quality=0.58, flag_mat=None)
    build_sampan("Rowboat_Fore", (36.5, -11.0, 0.05), 15.0, L=6.4, B=1.8, canopy=False, cargo=True, lantern=True,
                 coll_name="SHIP_Small", quality=0.55, flag_mat=None)
    build_sampan("Rowboat_East", (88.0, -88.0, 0.05), -18.0, L=6.0, B=1.7, canopy=False, cargo=False, lantern=True,
                 coll_name="SHIP_Small", quality=0.5, flag_mat="flag_citong")
