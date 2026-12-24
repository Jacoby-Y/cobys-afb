"""Ocean Condo scenery (Ocean map pack): the beachfront tower under the condo, its balcony and roof, the beach,
the sea, the town behind, and a few dressing pieces for inside.

Brief
- Seen from the condo's glass (eye height ~94 studs above the sand, so mostly from above and far), from its small
  windows, and by a thumbnail camera ~150 studs out. Big clear shapes, value contrast, no fine detail far away.
- Modern coastal: white stucco tower with glass balcony rails, teak boardwalk, curved beach palms, coral / aqua /
  yellow umbrellas, a timber pier with a hut, white sails, pastel neighbour towers, green hills and islands.
- Nothing here is walkable: every part is collide-off in Studio (the placement script does it).
- Authoring: map-relative coordinates. box(x0, x1, y0, y1, z0, z1) takes Studio map x, height and map z (+z = sea);
  an asset placed with yaw 180 at map centre + its bottom centre lands exactly where it was drawn.
"""
import math
import os
import random
import sys

import bmesh
from mathutils import Vector, noise

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "condosc_stucco": ("EFEAE0", 0.8, 0.0, "SmoothPlastic", 0),
    "condosc_sand": ("D9C3A0", 0.8, 0.0, "SmoothPlastic", 0),
    "condosc_coral": ("D98B74", 0.8, 0.0, "SmoothPlastic", 0),
    "condosc_aqua": ("8FBFBC", 0.8, 0.0, "SmoothPlastic", 0),
    "condosc_sun": ("E8C55B", 0.8, 0.0, "SmoothPlastic", 0),
    "condosc_pane": ("456579", 0.15, 0.2, "SmoothPlastic", 0),
    "condosc_pane_lt": ("7FA0B2", 0.15, 0.2, "SmoothPlastic", 0),
    "condosc_rail": ("B9D6DC", 0.05, 0.0, "SmoothPlastic", 0.6),
    "condosc_roof": ("8B8F93", 0.9, 0.0, "SmoothPlastic", 0),
    "condosc_foam": ("F4F9F8", 0.9, 0.0, "SmoothPlastic", 0),
    "condosc_swell": ("5FB3C0", 0.6, 0.0, "SmoothPlastic", 0.25),
    "condosc_trunk": ("8A6E4F", 0.9, 0.0, "SmoothPlastic", 0),
    "condosc_trunk_dk": ("6F563D", 0.9, 0.0, "SmoothPlastic", 0),
    "condosc_frond": ("3F7D35", 0.9, 0.0, "SmoothPlastic", 0),
    "condosc_frond_lt": ("66A044", 0.9, 0.0, "SmoothPlastic", 0),
    "condosc_hill": ("5F8148", 0.95, 0.0, "SmoothPlastic", 0),
    "condosc_hill_dk": ("46663B", 0.95, 0.0, "SmoothPlastic", 0),
    "condosc_cliff": ("BBA884", 0.95, 0.0, "SmoothPlastic", 0),
    "condosc_grass": ("9CA65C", 0.95, 0.0, "SmoothPlastic", 0),
    "condosc_rattan": ("B68C55", 0.8, 0.0, "SmoothPlastic", 0),
})

CAT = "CondoScenery"
lib = Library("gen_condo_scenery")


def V(x, y, z):
    """map (x, height y, z) -> Blender."""
    return Vector((x, -z, y))


# ------------------------------------------------------------------ batched geometry
class Batch:
    """Collects boxes and faces per swatch, then writes one mesh per swatch into the asset."""

    def __init__(self):
        self.bms = {}

    def bm(self, sw):
        if sw not in self.bms:
            self.bms[sw] = bmesh.new()
        return self.bms[sw]

    def box(self, sw, x0, x1, y0, y1, z0, z1, yaw=0.0):
        bm = self.bm(sw)
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        c, s = math.cos(yaw), math.sin(yaw)

        def p(x, y, z):
            dx, dz = x - cx, z - cz
            return V(cx + dx * c - dz * s, y, cz + dx * s + dz * c)
        v = [bm.verts.new(p(x, y, z)) for y in (y0, y1) for z in (z0, z1) for x in (x0, x1)]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            bm.faces.new([v[i] for i in f])

    def face(self, sw, pts):
        bm = self.bm(sw)
        bm.faces.new([bm.verts.new(V(*p)) for p in pts])

    def rod(self, sw, p0, p1, r0, r1, seg=8):
        """Capped tapered prism from map point p0 to p1."""
        bm = self.bm(sw)
        a, b = V(*p0), V(*p1)
        d = (b - a).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        rings = [[bm.verts.new(c + (u * math.cos(k / seg * math.tau) + w * math.sin(k / seg * math.tau)) * r)
                  for k in range(seg)] for c, r in ((a, r0), (b, r1))]
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((rings[0][k], rings[0][j], rings[1][j], rings[1][k]))
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[1])

    def blob(self, sw, c, rx, ry, rz, seed=0, rough=0.18, sub=2, flat_base=None):
        """Lumpy icosphere (rocks, tree clumps, coconuts)."""
        bm = self.bm(sw)
        tmp = bmesh.new()
        bmesh.ops.create_icosphere(tmp, subdivisions=sub, radius=1.0)
        idx = {}
        cv = V(*c)
        for v in tmp.verts:
            n = 1 + rough * noise.noise(v.co * 1.7 + Vector((seed * 7.3, seed * 3.1, seed)))
            p = Vector((v.co.x * rx * n, v.co.y * rz * n, v.co.z * ry * n))
            if flat_base is not None:
                p.z = max(p.z, flat_base)
            idx[v] = bm.verts.new(cv + p)
        for f in tmp.faces:
            bm.faces.new([idx[v] for v in f.verts])
        tmp.free()

    def emit(self, a, double=(), smooth=False):
        for i, (sw, bm) in enumerate(self.bms.items()):
            ds = sw in double
            a._finish(f"{sw.replace('_', '')}{i}", bm, sw, smooth=smooth, recalc=not ds, collide=False,
                      double_sided=ds, sharp=35)


def asset(name, fill, double=(), smooth=False, notes=""):
    b = Batch()
    fill(b)
    with lib.asset(name, CAT, collision="Box", notes=notes) as a:
        b.emit(a, double=double, smooth=smooth)


# ------------------------------------------------------------------ towers
def wall_bays(b, axis, line, a0, a1, y0, y1, out, bay=9.0, pane="condosc_pane", trim="trim", seed=0):
    """Windows along one face. axis 'x': face at z=line running in x; 'z': face at x=line running in z."""
    n = max(1, round((a1 - a0) / bay))
    w = (a1 - a0) / n
    rng = random.Random(seed)

    def bx(sw, p, q, r, t, d0, d1):
        lo, hi = sorted((line + out * d0, line + out * d1))
        if axis == "x":
            b.box(sw, p, q, r, t, lo, hi)
        else:
            b.box(sw, lo, hi, r, t, p, q)
    for i in range(n):
        p, q = a0 + i * w + w * 0.17, a0 + (i + 1) * w - w * 0.17
        bx("condosc_pane_lt" if rng.random() < 0.28 else pane, p, q, y0, y1, -0.05, 0.12)
        for r, t in ((y0 - 0.35, y0), (y1, y1 + 0.3)):
            bx(trim, p - 0.35, q + 0.35, r, t, -0.05, 0.4)
        for u, v in ((p - 0.3, p), (q, q + 0.3), ((p + q) / 2 - 0.1, (p + q) / 2 + 0.1)):
            bx(trim, u, v, y0, y1, -0.05, 0.25)


def rail(b, x0, x1, z, y, along="x", h=3.6, step=6.0):
    """Glass balustrade with posts and a handrail. along 'z': x0,x1 are z values and z is the x line."""
    def bx(sw, p, q, r, t, d):
        if along == "x":
            b.box(sw, p, q, r, t, z - d, z + d)
        else:
            b.box(sw, z - d, z + d, r, t, p, q)
    n = max(1, round((x1 - x0) / step))
    w = (x1 - x0) / n
    for i in range(n + 1):
        bx("blk_metal", x0 + i * w - 0.14, x0 + i * w + 0.14, y, y + h, 0.14)
    for i in range(n):
        bx("condosc_rail", x0 + i * w + 0.1, x0 + (i + 1) * w - 0.1, y, y + h + 0.05, 0.05)
    bx("trim", x0 - 0.2, x1 + 0.2, y + h, y + h + 0.3, 0.22)


def lounger(b, x, y, z, yaw=0.0, cushion="condosc_aqua"):
    c, s = math.cos(yaw), math.sin(yaw)

    def local(sw, lx0, lx1, ly0, ly1, lz0, lz1):
        mx, mz = (lx0 + lx1) / 2, (lz0 + lz1) / 2
        ox, oz = x + mx * c - mz * s, z + mx * s + mz * c
        hx, hz = (lx1 - lx0) / 2, (lz1 - lz0) / 2
        b.box(sw, ox - hx, ox + hx, y + ly0, y + ly1, oz - hz, oz + hz, yaw)
    for lx in (-1.1, 0.9):
        for lz in (-2.6, 2.4):
            local("teak", lx, lx + 0.2, 0, 0.8, lz, lz + 0.2)
    local("teak", -1.2, 1.2, 0.8, 1.05, -2.8, 2.8)
    local(cushion, -1.05, 1.05, 1.05, 1.45, -1.2, 2.7)
    for k in range(3):  # stepped backrest
        local(cushion, -1.05, 1.05, 1.2 + k * 0.45, 1.65 + k * 0.45, -1.7 - k * 0.45, -1.2 - k * 0.45)
    local("condosc_foam", -0.7, 0.7, 2.45, 2.75, -2.55, -2.0)


def planter(b, x, y, z, seed):
    b.box("condosc_roof", x - 1.1, x + 1.1, y, y + 1.6, z - 1.1, z + 1.1)
    b.box("soil", x - 0.9, x + 0.9, y + 1.55, y + 1.68, z - 0.9, z + 0.9)
    b.rod("condosc_trunk_dk", (x, y + 1.6, z), (x, y + 2.9, z), 0.25, 0.15, seg=6)
    for k in range(3):
        rng = random.Random(seed + k)
        b.blob("condosc_frond" if k % 2 else "condosc_frond_lt",
               (x + rng.uniform(-0.4, 0.4), y + 2.3 + rng.uniform(0, 0.7), z + rng.uniform(-0.4, 0.4)),
               0.95, 0.9, 0.95, seed=seed + k, rough=0.45)


# the condo's footprint: x -38..38, z -32..32, with the sea-side notch x>16.8, z>17
FOOT = [("x", -32, -38, 38, -1), ("z", -38, -32, 32, -1), ("z", 38, -32, 17, 1), ("x", 32, -38, 16.8, 1),
        ("z", 16.8, 17, 32, 1), ("x", 17, 16.8, 38, 1)]


def tower_floor(name, variant):
    H = 16.6

    def fill(b):
        b.box("condosc_stucco", -37.8, 37.8, 0, H - 0.8, -31.8, 16.8)
        b.box("condosc_stucco", -37.8, 16.6, 0, H - 0.8, 16.8, 31.8)
        b.box("trim", -38.8, 38.8, H - 0.8, H, -32.8, 17.8)
        b.box("trim", -38.8, 17.6, H - 0.8, H, 17.8, 32.8)
        for i, (axis, line, a0, a1, out) in enumerate(FOOT):
            wall_bays(b, axis, line, a0 + 0.6, a1 - 0.6, 4.2, 12.6, out, seed=variant * 10 + i)
        # sea-side balconies
        for x0, x1, z0, z1 in (((-36, -13, 32, 39), (-9, 14, 32, 39), (19, 37, 17, 25)) if variant == 0 else
                               ((-37, -20, 32, 38), (-14, 6, 32, 40), (20, 36, 17, 26))):
            b.box("trim", x0, x1, -0.1, 0.55, z0 - 0.4, z1)
            rail(b, x0 + 0.2, x1 - 0.2, z1 - 0.3, 0.55)
            for x in (x0 + 0.2, x1 - 0.2):
                rail(b, z0, z1 - 0.3, x, 0.55, along="z")
            b.box("condosc_pane", x0 + 2, x1 - 2, 0.55, 11.5, z0 - 0.2, z0 + 0.2)
            for x in (x0 + 2, (x0 + x1) / 2, x1 - 2):
                b.box("trim", x - 0.2, x + 0.2, 0.55, 11.8, z0 - 0.1, z0 + 0.35)
            mid = (x0 + x1) / 2
            if variant == 0:
                lounger(b, mid - 3, 0.55, z0 + 3.6, 0.3, "condosc_coral")
                planter(b, x1 - 2, 0.55, z1 - 2, int(x1) + 50)
            else:
                b.box("teak", mid - 1.4, mid + 1.4, 2.6, 2.9, z0 + 2.4, z0 + 5.2)
                b.box("blk_metal", mid - 0.15, mid + 0.15, 0.55, 2.6, z0 + 3.65, z0 + 3.95)
                for s in (-3.2, 2.2):
                    b.box("condosc_sun", mid + s, mid + s + 1.2, 1.9, 2.2, z0 + 3.2, z0 + 4.4)
                    b.box("condosc_sun", mid + s + (0 if s < 0 else 1.0), mid + s + (0.2 if s < 0 else 1.2), 2.2, 4.0,
                          z0 + 3.2, z0 + 4.4)
                    b.box("blk_metal", mid + s + 0.5, mid + s + 0.7, 0.55, 1.9, z0 + 3.7, z0 + 3.9)
                planter(b, x0 + 2, 0.55, z1 - 2, int(x0) + 90)
    asset(name, fill, double=())


def tower_lobby():
    H = 20.0

    def fill(b):
        b.box("condosc_roof", -44, 44, 0, 1.0, -38, 46)                       # plinth
        b.box("condosc_stucco", -37.8, 37.8, 1.0, H - 3, -31.8, 16.8)
        b.box("condosc_stucco", -34, 14, 1.0, H - 3, 16.8, 27)                # glazed lobby set back
        for axis, line, a0, a1, out in (("x", 27, -32, 12, 1), ("x", 17, 16, 36, 1), ("x", -32, -36, -8, -1),
                                        ("x", -32, 8, 36, -1), ("z", -38, -28, 14, -1), ("z", 38, -28, 14, 1)):
            wall_bays(b, axis, line, a0, a1, 3.0, 14.0, out, bay=7.0, seed=int(a0))
        b.box("trim", -39, 39, H - 3, H, -33, 17.8)
        b.box("trim", -40, 20, H - 3, H, 16, 35)                              # canopy slab over the terrace
        b.box("sea_navy", -36, 16, H - 2.6, H - 0.9, 34.9, 35.3)
        for x in (-37, -24, -11, 2, 15):
            b.rod("trim", (x, 1.0, 33), (x, H - 3, 33), 0.8, 0.8, seg=12)
        b.box("condosc_pane", -5.5, 5.5, 1.0, 12, -32.3, -31.7)               # street entrance
        b.box("trim", -8, 8, 12.4, 13.4, -38, -31.8)
        for x in (-7.4, 7.4):
            b.rod("blk_metal", (x, 1, -37), (x, 12.4, -37), 0.25, 0.25)
        for x in (-41, -12, 24, 41):
            planter(b, x, 1.0, 42, x + 60)
    asset("CondoTowerLobby", fill)


def balcony():
    """The condo's own balcony, outside its sea glass (scenery: nobody can reach it). y = map height."""
    def fill(b):
        for x0, x1, z0, z1 in ((-38.6, 16.7, 33.1, 40.6), (16.7, 38.6, 17.2, 26), (16.7, 17.6, 26, 33.1)):
            b.box("trim", x0, x1, -1.55, -0.55, z0, z1)
        for i in range(36):
            x = -38.3 + i * 1.53
            b.box("sea_teak_deck", x, x + 1.45, -0.55, -0.35, 33.2, 40.0)
        for i in range(14):
            x = 17.0 + i * 1.53
            b.box("sea_teak_deck", x, x + 1.45, -0.55, -0.35, 17.4, 25.4)
        rail(b, -38.3, 16.4, 40.2, -0.55)
        rail(b, 33.2, 40.2, -38.3, -0.55, along="z")
        rail(b, 33.2, 40.2, 16.4, -0.55, along="z")
        rail(b, 17.4, 38.3, 25.6, -0.55)
        rail(b, 17.4, 25.6, 38.3, -0.55, along="z")
        lounger(b, -31, -0.35, 36.6, math.radians(-12), "condosc_aqua")
        lounger(b, -25.5, -0.35, 36.8, math.radians(8), "condosc_aqua")
        b.rod("teak", (-28.2, -0.35, 37.6), (-28.2, 0.9, 37.6), 0.15, 0.15)
        b.rod("teak", (-28.2, 0.9, 37.6), (-28.2, 1.1, 37.6), 0.9, 0.9, seg=14)
        b.rod("condosc_coral", (-28.2, 1.1, 37.6), (-28.2, 1.9, 37.6), 0.22, 0.28)
        planter(b, -36.5, -0.35, 38.4, 3)
        planter(b, 14.4, -0.35, 38.4, 8)
        planter(b, -6, -0.35, 38.6, 12)
        # cafe table and two chairs
        b.rod("blk_metal", (5, -0.35, 37), (5, 2.0, 37), 0.18, 0.18)
        b.rod("condosc_foam", (5, 2.0, 37), (5, 2.2, 37), 1.4, 1.4, seg=18)
        for s in (-1, 1):
            x = 5 + s * 2.4
            b.box("condosc_coral", x - 0.8, x + 0.8, 1.05, 1.4, 36.2, 37.8)
            b.box("condosc_coral", x + s * 0.8 - 0.15, x + s * 0.8 + 0.15, 1.4, 3.2, 36.2, 37.8)
            for dx in (-0.65, 0.65):
                for dz in (-0.65, 0.65):
                    b.rod("blk_metal", (x + dx, -0.35, 37 + dz), (x + dx, 1.05, 37 + dz), 0.08, 0.08, seg=6)
        planter(b, 36, -0.35, 23.4, 21)
        lounger(b, 25, -0.35, 21.6, math.radians(78), "condosc_sun")
        # beach towel over the rail
        b.box("condosc_coral", -18, -15, 0.9, 3.45, 40.35, 40.5)
        b.box("condosc_foam", -18, -15, 1.5, 1.9, 40.5, 40.54)
        b.box("condosc_coral", -18, -15, 3.3, 3.5, 39.9, 40.5)
    asset("CondoBalcony", fill)


def roof_gear():
    """On the roof (y = map height), all clear of the torn hole (x -20..16, z -5..21)."""
    Y = 17.3

    def fill(b):
        b.box("condosc_stucco", 22, 35, Y, Y + 9, -28, -14)                 # lift head house
        b.box("trim", 21.5, 35.5, Y + 9, Y + 9.8, -28.5, -13.5)
        b.box("blk_metal", 25, 29, Y, Y + 6.5, -13.9, -13.7)
        for x, z in ((-33, -26), (-26, -26), (-19, -26), (28, 0)):
            b.box("condosc_roof", x - 2.4, x + 2.4, Y + 0.4, Y + 3.0, z - 2.0, z + 2.0)
            for dx in (-1.8, 1.8):
                b.box("blk_metal", x + dx - 0.2, x + dx + 0.2, Y, Y + 0.4, z - 1.6, z + 1.6)
            b.rod("blk_metal", (x, Y + 3.0, z), (x, Y + 3.25, z), 1.3, 1.3, seg=14)
            b.rod("steel", (x, Y + 3.25, z), (x, Y + 3.3, z), 0.35, 0.35)
        b.rod("condosc_sand", (-30, Y + 4, -10), (-30, Y + 10, -10), 3.4, 3.4, seg=18)       # water tank
        b.rod("condosc_roof", (-30, Y + 10, -10), (-30, Y + 11.6, -10), 3.6, 0.3, seg=18)
        for dx, dz in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
            b.rod("blk_metal", (-30 + dx, Y, -10 + dz), (-30 + dx, Y + 4, -10 + dz), 0.22, 0.22)
        b.rod("steel", (31, Y + 9.8, -24), (31, Y + 20, -24), 0.18, 0.08)
        for h in (15, 17.5):
            b.box("steel", 29.8, 32.2, Y + h, Y + h + 0.15, -24.08, -23.92)
        for x, z in ((-10, -22), (6, -24), (30, 24)):
            if z < 17 or x > 17:
                b.rod("steel_dk", (x, Y, z if z < 17 else 10), (x, Y + 1.8, z if z < 17 else 10), 0.45, 0.45)
                b.rod("steel_dk", (x, Y + 1.8, z if z < 17 else 10), (x, Y + 2.2, z if z < 17 else 10), 0.8, 0.5)
    asset("CondoRoofGear", fill)


def neighbour(name, w, d, floors, wall, accent, variant):
    H = 12.0

    def fill(b):
        hw, hd = w / 2, d / 2
        b.box("condosc_roof", -hw - 3, hw + 3, 0, 2, -hd - 3, hd + 3)
        b.box(wall, -hw, hw, 2, floors * H, -hd, hd)
        for f in range(floors):
            y = 2 + f * H
            top = min(floors * H, y + H)
            b.box("trim", -hw - 0.6, hw + 0.6, top - 0.6, top, -hd - 0.6, hd + 0.6)
            for i, (axis, line, a0, a1, out) in enumerate((("x", -hd, -hw, hw, -1), ("z", -hw, -hd, hd, -1),
                                                          ("z", hw, -hd, hd, 1))):
                wall_bays(b, axis, line, a0 + 1, a1 - 1, y + 2.4, y + H - 2.4, out, bay=9, seed=f * 7 + i + variant)
            if variant == 0:                                       # full-width balconies
                b.box("trim", -hw + 1, hw - 1, y - 0.1, y + 0.4, hd, hd + 4.5)
                b.box("condosc_pane", -hw + 2, hw - 2, y + 0.4, y + H - 2, hd - 0.1, hd + 0.15)
                n = int(2 * (hw - 2) / 7)
                for k in range(n + 1):
                    x = -hw + 2 + k * 2 * (hw - 2) / n
                    b.box("trim", x - 0.25, x + 0.25, y + 0.4, y + H - 2, hd - 0.05, hd + 0.35)
                    if k % 3 == 1:
                        b.box("trim", x - 0.2, x + 0.2, y + 0.4, y + 3.4, hd + 0.3, hd + 4.2)
                b.box("condosc_rail", -hw + 1.2, hw - 1.2, y + 0.4, y + 3.4, hd + 4.2, hd + 4.3)
                b.box("trim", -hw + 1, hw - 1, y + 3.4, y + 3.7, hd + 4.1, hd + 4.5)
            else:                                                  # stacked bays with coloured fins
                for k, x in enumerate((-hw * 0.55, hw * 0.55)):
                    b.box("trim", x - 5, x + 5, y - 0.1, y + 0.4, hd, hd + 4)
                    b.box("condosc_pane", x - 4, x + 4, y + 0.4, y + H - 2.5, hd - 0.1, hd + 0.15)
                    b.box("condosc_rail", x - 4.8, x + 4.8, y + 0.4, y + 3.4, hd + 3.8, hd + 3.9)
                wall_bays(b, "x", hd, -hw * 0.25, hw * 0.25, y + 2.4, y + H - 2.4, 1, bay=6, seed=f)
        if variant == 1:
            for x in (-hw - 0.4, -hw * 0.2, hw * 0.2, hw + 0.4):
                b.box(accent, x - 0.5, x + 0.5, 2, floors * H + 2, hd - 0.1, hd + 1.2)
        top = floors * H
        b.box("trim", -hw - 0.8, hw + 0.8, top, top + 1.6, -hd - 0.8, hd + 0.8)
        b.box("condosc_roof", -hw + 1, hw - 1, top + 1.6, top + 1.8, -hd + 1, hd - 1)
        b.box(accent, -hw * 0.4, hw * 0.4, top + 1.8, top + 8, -hd * 0.6, hd * 0.1)
        for x, z in ((-hw * 0.7, hd * 0.5), (hw * 0.6, -hd * 0.4)):
            b.box("steel_dk", x - 2, x + 2, top + 1.8, top + 4.2, z - 1.6, z + 1.6)
        b.box("condosc_pane", -6, 6, 2, 11, hd - 0.1, hd + 0.2)
        b.box(accent, -9, 9, 11.5, 12.6, hd, hd + 6)
    asset(name, fill)


# ------------------------------------------------------------------ beach
def boardwalk():
    def fill(b):
        for i in range(52):
            x = -40 + i * 80 / 52
            b.box("teak" if i % 3 else "board", x + 0.05, x + 80 / 52 - 0.05, 0.6, 1.0, -7, 7)
        for z in (-6, 0, 6):
            b.box("board_dk", -40, 40, 0.0, 0.6, z - 0.4, z + 0.4)
        for i in range(10):
            x = -36 + i * 8
            b.box("condosc_foam", x - 0.25, x + 0.25, 1.0, 3.6, 6.4, 6.9)
        b.box("condosc_foam", -40, 40, 3.6, 4.0, 6.35, 6.95)
        b.box("condosc_foam", -40, 40, 2.3, 2.5, 6.55, 6.75)
        for x in (-20, 20):
            b.rod("blk_metal", (x, 1, -6), (x, 13, -6), 0.35, 0.22)
            b.box("blk_metal", x - 0.15, x + 0.15, 12.7, 13.0, -6, -3.6)
            b.rod("bulb", (x, 11.9, -3.8), (x, 12.7, -3.8), 0.55, 0.4)
            # bench facing the sea
            for dx in (6, 11):
                b.box("blk_metal", x + dx, x + dx + 0.3, 1.0, 2.4, -5.4, -3.6)
            for dx in (6, 11):
                b.box("blk_metal", x + dx, x + dx + 0.3, 2.3, 4.6, -5.55, -5.2)
            for k in range(3):
                b.box("teak", x + 5.6, x + 11.7, 2.4, 2.65, -5.4 + k * 0.65, -4.85 + k * 0.65)
                b.box("teak", x + 5.6, x + 11.7, 3.1 + k * 0.55, 3.5 + k * 0.55, -5.7, -5.45)
    asset("CondoBoardwalk", fill)


def palm(name, height, lean, seed):
    rng = random.Random(seed)

    def fill(b):
        def c(t):
            return Vector((lean * t ** 2, height * t, lean * 0.25 * math.sin(t * math.pi)))
        n = 16
        for k in range(n):
            p, q = c(k / n), c((k + 1) / n)
            r = 1.25 - 0.6 * (k / n)
            b.rod("condosc_trunk" if k % 2 else "condosc_trunk_dk", tuple(p), tuple(q), r * 1.12, r * 0.88, seg=9)
        top = c(1)
        b.rod("condosc_trunk_dk", tuple(c(0)), (0, 1.4, 0), 1.9, 1.2, seg=10)
        for k in range(4):
            a = k / 4 * math.tau + 0.4
            b.blob("leather", (top.x + math.cos(a) * 0.8, top.y - 0.5, top.z + math.sin(a) * 0.8), 0.65, 0.75, 0.65,
                   seed=k, rough=0.05, sub=1)
        nf = 11
        for f in range(nf):
            ang = f / nf * math.tau + rng.uniform(-0.2, 0.2)
            L = rng.uniform(10.5, 13.5)
            rise = rng.uniform(2.5, 5.5) if f % 2 else rng.uniform(0.5, 2.5)
            out = Vector((math.cos(ang), 0, math.sin(ang)))
            side = Vector((-out.z, 0, out.x))

            def s(t, out=out, L=L, rise=rise):
                return top + out * (L * t) + Vector((0, rise * math.sin(min(1.0, t * 1.5) * math.pi / 2) - 7.5 * t * t, 0))
            sw = "condosc_frond" if f % 3 else "condosc_frond_lt"
            for k in range(8):
                b.rod(sw, tuple(s(k / 8)), tuple(s((k + 1) / 8)), 0.2 - 0.018 * k, 0.18 - 0.018 * k, seg=4)
            m = 13
            for k in range(m):
                t = 0.08 + 0.9 * k / (m - 1)
                p = s(t)
                d = (s(min(1, t + 0.03)) - s(t - 0.03)).normalized()
                ln = 3.6 * math.sin(math.pi * (0.14 + 0.78 * k / (m - 1))) ** 0.7
                for sd in (-1, 1):
                    tip = p + side * sd * ln * 0.78 + d * ln * 0.55 + Vector((0, -ln * 0.42, 0))
                    mid = p + side * sd * ln * 0.45 + d * ln * 0.22 + Vector((0, 0.05, 0))
                    b.face(sw, [tuple(p - d * 0.34), tuple(mid - d * 0.3), tuple(tip), tuple(p + d * 0.34)])
    asset(name, fill, double=("condosc_frond", "condosc_frond_lt"))


def umbrella(name, sw, seed):
    def fill(b):
        b.box("condosc_sun" if sw != "condosc_sun" else "condosc_aqua", -4.6, -1.8, 0, 0.12, 2.2, 8.2, 0.2)
        b.rod("condosc_foam", (0, 0, 0), (0.5, 8.6, 0), 0.18, 0.18)
        n, R_ = 12, 6.0
        for i in range(n):
            a0, a1 = i / n * math.tau, (i + 1) / n * math.tau
            am = (a0 + a1) / 2
            col = sw if i % 2 else "condosc_foam"
            tip = (0.5, 9.2, 0)
            p = (0.5 + math.cos(a0) * R_, 6.9, math.sin(a0) * R_)
            q = (0.5 + math.cos(a1) * R_, 6.9, math.sin(a1) * R_)
            m = (0.5 + math.cos(am) * R_ * 0.93, 7.1, math.sin(am) * R_ * 0.93)
            b.face(col, [tip, p, m])
            b.face(col, [tip, m, q])
            b.face(col, [p, (p[0], 6.3, p[2]), (m[0], 6.6, m[2]), m])
            b.face(col, [m, (m[0], 6.6, m[2]), (q[0], 6.3, q[2]), q])
        b.rod("condosc_foam", (0.5, 9.2, 0), (0.52, 9.9, 0), 0.25, 0.05)
        lounger(b, -2.6, 0, -0.4, math.radians(8), sw)
        lounger(b, 3.0, 0, -0.2, math.radians(-10), sw)
        b.blob("condosc_coral" if seed % 2 else "condosc_aqua", (3.8, 0.75, 6.0), 0.75, 0.75, 0.75, seed=seed, rough=0.0)
    asset(name, fill, double=(sw, "condosc_foam"))


def lifeguard():
    def fill(b):
        for x in (-4, 4):
            for z in (-4, 4):
                b.rod("condosc_foam", (x * 1.25, 0, z * 1.25), (x, 9, z), 0.45, 0.4)
        for z in (-4.6, 4.6):
            b.rod("condosc_foam", (-4.8, 1.5, z), (4.4, 7.5, z * 0.92), 0.2, 0.2)
        b.box("teak", -5.2, 5.2, 9, 9.6, -5.2, 6.4)
        b.box("condosc_coral", -4, 4, 9.6, 16.2, -4, 2.4)
        b.box("condosc_pane", -2.8, 2.8, 11.8, 14.6, 2.3, 2.55)
        b.box("condosc_foam", -3.2, 3.2, 14.6, 15.0, 2.3, 2.9)
        b.box("condosc_foam", -5.6, 5.6, 16.2, 17.0, -5.6, 7.0)
        b.box("condosc_coral", -4.2, 4.2, 17.0, 17.5, -4.2, 5.0)
        rail_y = 9.6
        for x in (-5, 5):
            b.box("condosc_foam", x - 0.15, x + 0.15, rail_y + 2.6, rail_y + 2.9, -5, 6.2)
            for z in (-5, 0, 6):
                b.box("condosc_foam", x - 0.15, x + 0.15, rail_y, rail_y + 2.6, z - 0.15, z + 0.15)
        for i in range(12):  # ramp down toward the sea
            y = 9 - i * 0.75
            b.box("teak", -2.2, 2.2, y - 0.3, y, 6.4 + i * 0.9, 7.3 + i * 0.9)
        for x in (-1.9, 1.9):
            b.rod("condosc_foam", (x, 9.1, 6.0), (x, -0.1, 17.0), 0.25, 0.25, seg=6)
        b.rod("blk_metal", (4.6, 17, -4.6), (4.6, 23, -4.6), 0.15, 0.12)
        b.box("sea_red", 4.6, 8.0, 20.8, 22.8, -4.68, -4.52)
    asset("CondoLifeguardStand", fill)


def pier():
    """Runs from its own origin (shore end) toward +z (sea); deck at y 7."""
    L = 170

    def fill(b):
        for i in range(int(L / 2.4)):
            b.box("board" if i % 4 else "teak", -6, 6, 6.6, 7.2, i * 2.4, i * 2.4 + 2.25)
        for x in (-5, 0, 5):
            b.box("board_dk", x - 0.35, x + 0.35, 6.0, 6.7, 0, L + 30)
        for z in range(2, L, 14):
            for x in (-5, 5):
                b.rod("board_dk", (x, -4, z), (x, 6.6, z), 0.75, 0.65, seg=9)
            b.box("board_dk", -6.2, 6.2, 5.8, 6.6, z - 0.5, z + 0.5)
            b.rod("board_dk", (-5, 1, z), (5, 5.8, z), 0.25, 0.25, seg=6)
        for x in (-5.7, 5.7):
            for z in range(0, L, 6):
                b.box("condosc_foam", x - 0.2, x + 0.2, 7.2, 10.4, z, z + 0.4)
            b.box("condosc_foam", x - 0.25, x + 0.25, 10.4, 10.8, 0, L)
        for z in (40, 90, 140):
            b.rod("blk_metal", (5.6, 7.2, z), (5.6, 18, z), 0.28, 0.2)
            b.rod("bulb", (5.6, 18, z), (5.6, 19, z), 0.6, 0.45)
        # end platform and hut
        b.box("teak", -16, 16, 6.6, 7.2, L, L + 30)
        for x in (-14, 0, 14):
            for z in (L + 3, L + 27):
                b.rod("board_dk", (x, -4, z), (x, 6.6, z), 0.85, 0.75, seg=9)
        b.box("condosc_aqua", -9, 9, 7.2, 18, L + 8, L + 24)
        for x in (-5, 5):
            b.box("condosc_pane", x - 2.4, x + 2.4, 10, 14.5, L + 7.8, L + 8.1)
            b.box("condosc_foam", x - 2.8, x + 2.8, 14.5, 15.0, L + 7.4, L + 8.1)
        r = [(-11, 17.8, L + 6), (11, 17.8, L + 6), (11, 17.8, L + 26), (-11, 17.8, L + 26)]
        top = (0, 25, L + 16)
        for i in range(4):
            b.face("condosc_coral", [r[i], top, r[(i + 1) % 4]])
        b.face("condosc_coral", r)
        b.rod("blk_metal", (0, 24.8, L + 16), (0, 31, L + 16), 0.2, 0.15)
        b.box("sea_red", 0, 4.5, 28.4, 30.8, L + 15.9, L + 16.1)
        for x in (-15.5, 15.5):
            for z in range(L, L + 31, 6):
                b.box("condosc_foam", x - 0.2, x + 0.2, 7.2, 10.4, z, z + 0.4)
            b.box("condosc_foam", x - 0.25, x + 0.25, 10.4, 10.8, L, L + 30)
    asset("CondoPier", fill)


def surf(name, seed, width, sw="condosc_foam", blobs=True):
    """An 80-long ragged wave line lying flat (y 0..0.4), running along x."""
    rng = random.Random(seed)

    def fill(b):
        n = 40
        front, back = [], []
        for i in range(n + 1):
            x = -40 + i * 2
            end = min(1.0, min(i, n - i) / 6 + 0.12)
            z = 2.2 * math.sin(i * 0.33 + seed) + 1.1 * noise.noise(Vector((i * 0.4, seed, 0)))
            w = width * end * (0.75 + 0.6 * abs(noise.noise(Vector((i * 0.7, seed * 2.0, 1)))))
            front.append((x, 0.12, z + w / 2))
            back.append((x, 0.12, z - w / 2))
            if blobs and i % 3 == 0 and 2 < i < n - 2:
                b.blob(sw, (x + rng.uniform(-1, 1), 0.1, z + w * 0.8 + rng.uniform(0, 1.6)), rng.uniform(0.5, 1.4),
                       0.18, rng.uniform(0.3, 0.8), seed=i, rough=0.5, sub=1)
        for i in range(n):
            mid0 = (front[i][0], 0.45 if sw == "condosc_foam" else 0.8, (front[i][2] + back[i][2]) / 2)
            mid1 = (front[i + 1][0], mid0[1], (front[i + 1][2] + back[i + 1][2]) / 2)
            b.face(sw, [back[i], mid0, mid1, back[i + 1]])
            b.face(sw, [mid0, front[i], front[i + 1], mid1])
    asset(name, fill, double=(sw,))


def sailboat():
    def fill(b):
        deck = [(-3.4, -9), (3.4, -9), (4.0, -2), (3.0, 6), (0, 12), (-3.0, 6), (-4.0, -2)]
        top = [(x, 2.6, z) for x, z in deck]
        bot = [(x * 0.62, 0, z * 0.88) for x, z in deck]
        b.face("sea_hull_w", top)
        b.face("sea_bottom", bot[::-1])
        for i in range(7):
            j = (i + 1) % 7
            b.face("sea_hull_w", [bot[i], bot[j], top[j], top[i]])
        b.box("sea_navy", -2.2, 2.2, 2.6, 3.8, -5, 1.5)
        b.rod("steel", (0, 2.6, 2), (0, 34, 2), 0.35, 0.18)
        b.rod("steel", (0, 6, 2), (0.4, 5.4, -8.5), 0.22, 0.2)
        for sw, pts in (("condosc_foam", [(0.05, 33, 1.7), (1.4, 16, -3.4), (0.4, 6.4, -8.2), (0.05, 6.6, 1.6)]),
                        ("condosc_coral", [(0.05, 28, 2.5), (1.0, 11, 6.5), (0.1, 3.4, 10.8), (0.05, 5, 3)])):
            b.face(sw, pts)
    asset("CondoSailboat", fill, double=("condosc_foam", "condosc_coral", "sea_hull_w", "sea_bottom"))


def buoy():
    def fill(b):
        b.rod("sea_red", (0, 0, 0), (0, 1.6, 0), 1.3, 1.6, seg=12)
        b.rod("condosc_foam", (0, 1.6, 0), (0, 2.6, 0), 1.6, 1.3, seg=12)
        b.rod("sea_red", (0, 2.6, 0), (0, 4.4, 0), 1.3, 0.4, seg=12)
        b.rod("blk_metal", (0, 4.4, 0), (0, 6, 0), 0.15, 0.15)
        b.rod("bulb", (0, 6, 0), (0, 6.6, 0), 0.4, 0.3)
    asset("CondoBuoy", fill)


def gull():
    def fill(b):
        b.blob("condosc_foam", (0, 0, 0), 0.45, 0.4, 1.3, rough=0.0)
        b.blob("condosc_foam", (0, 0.3, 1.2), 0.32, 0.3, 0.4, rough=0.0)
        b.rod("sea_red", (0, 0.25, 1.55), (0, 0.15, 2.0), 0.12, 0.03, seg=6)
        b.face("condosc_foam", [(0, 0, -1.0), (0.6, 0.05, -2.2), (-0.6, 0.05, -2.2)])
        for s in (-1, 1):
            b.face("condosc_foam", [(s * 0.3, 0.1, 0.6), (s * 2.0, 0.9, 0.5), (s * 1.8, 0.85, -0.5), (s * 0.3, 0.1, -0.5)])
            b.face("condosc_roof", [(s * 2.0, 0.9, 0.5), (s * 4.0, 0.55, -0.4), (s * 1.8, 0.85, -0.5)])
    asset("CondoGull", fill, double=("condosc_foam", "condosc_roof"))


def dune():
    rng = random.Random(9)

    def fill(b):
        b.blob("sea_sand", (0, -0.3, 0), 6.5, 1.6, 4.5, seed=2, rough=0.25, flat_base=0.0)
        for _ in range(130):
            x, z = rng.uniform(-4.8, 4.8), rng.uniform(-3, 3)
            y = 1.4 * max(0, 1 - (x / 6.5) ** 2 - (z / 4.5) ** 2) ** 0.5 - 0.2
            h, a = rng.uniform(1.0, 2.6), rng.uniform(0, math.tau)
            dx, dz = math.cos(a) * 0.14, math.sin(a) * 0.14
            b.face("condosc_grass", [(x - dx, y, z - dz), (x + dx, y, z + dz),
                                     (x + rng.uniform(-0.8, 0.8), y + h, z + rng.uniform(-0.8, 0.8))])
    asset("CondoDune", fill, double=("condosc_grass",))


def rocks():
    def fill(b):
        for i, (x, z, r) in enumerate(((0, 0, 4.5), (5, 1.5, 3), (-4.5, 2, 2.6), (2, -3.5, 2), (-2, -2.8, 1.4),
                                       (8, 3.4, 1.6))):
            b.blob("sea_stone" if i % 2 else "sea_rock", (x, r * 0.35, z), r, r * 0.7, r * 0.85, seed=i + 4,
                   rough=0.4, flat_base=-r * 0.35)
    asset("CondoBeachRock", fill)


# ------------------------------------------------------------------ far land
def mound(b, L, W, H, seed, nx=36, nz=14, z_off=0.0):
    """Lumpy ridge: sand/cliff skirt, two greens above."""
    def h(i, j):
        u, v = i / nx * 2 - 1, j / nz * 2 - 1
        env = max(0.0, 1 - abs(u) ** 3) * max(0.0, 1 - v * v)
        x, z = u * L / 2, v * W / 2
        n = 0.75 + 0.6 * noise.noise(Vector((x / (L / 6), z / (W / 2), seed)))
        return (x, max(0.0, H * env ** 0.7 * n), z + z_off + W * 0.12 * noise.noise(Vector((x / (L / 5), seed, 2))))
    g = [[h(i, j) for j in range(nz + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(nz):
            q = [g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j]]
            top = sum(p[1] for p in q) / 4
            sw = ("condosc_cliff" if top < H * 0.09 else
                  "condosc_hill_dk" if noise.noise(Vector((i * 0.17, j * 0.22, seed))) > 0.02 else "condosc_hill")
            b.face(sw, q)
    rng = random.Random(seed)
    for k in range(int(L / 9)):
        i, j = rng.randrange(3, nx - 3), rng.randrange(2, nz - 2)
        x, y, z = g[i][j]
        if y > H * 0.2:
            r = rng.uniform(0.045, 0.085) * H + 2
            b.blob("condosc_hill_dk" if k % 2 else "condosc_frond", (x, y + r * 0.4, z), r, r * 0.9, r, seed=k,
                   rough=0.35, sub=1)


def hill_ridge():
    def fill(b):
        mound(b, 420, 150, 70, 4)
    asset("CondoHillRidge", fill, double=("condosc_hill", "condosc_hill_dk", "condosc_cliff"))


def far_island():
    def fill(b):
        mound(b, 220, 110, 46, 11, nx=24, nz=10)
        mound(b, 90, 70, 24, 17, nx=14, nz=8, z_off=30)
    asset("CondoFarIsland", fill, double=("condosc_hill", "condosc_hill_dk", "condosc_cliff"))


def headland():
    def fill(b):
        mound(b, 360, 130, 52, 23)
        x, z = -120, 0
        b.rod("condosc_stucco", (x, 30, z), (x, 80, z), 6, 4, seg=12)
        b.rod("sea_red", (x, 62, z), (x, 68, z), 5.1, 4.8, seg=12)
        b.rod("sea_iron", (x, 80, z), (x, 81.5, z), 5.6, 5.6, seg=12)
        b.rod("bulb", (x, 81.5, z), (x, 86, z), 3, 3, seg=12)
        b.rod("sea_red", (x, 86, z), (x, 90, z), 4, 0.3, seg=12)
    asset("CondoHeadland", fill, double=("condosc_hill", "condosc_hill_dk", "condosc_cliff"))


# ------------------------------------------------------------------ inside dressing
def wall_surfboard():
    """Decor longboard hung flat on two pegs; wall at z = 0 (back), board faces +z."""
    with lib.asset("CondoWallSurfboard", "Condo", collision="Box", pivot="wall") as a:
        n = 26
        for role, sw, sx, sy, d0, d1 in (("Deck", "condosc_foam", 1.0, 1.0, 0.18, 0.42),
                                         ("Stripe", "condosc_aqua", 0.42, 0.9, 0.42, 0.45),
                                         ("Pin", "condosc_coral", 0.07, 0.94, 0.45, 0.47)):
            bm = bmesh.new()
            ring = []
            for i in range(n + 1):
                t = i / n
                w = 1.15 * math.sin(math.pi * min(0.985, max(0.015, t))) ** 0.55 * (0.82 + 0.3 * t)
                ring.append((w * sx, (t - 0.5) * 9.0 * sy))
            outline = ring + [(-w, y) for w, y in reversed(ring)]
            f0 = [bm.verts.new(V(x, y, d0)) for x, y in outline]
            f1 = [bm.verts.new(V(x, y, d1)) for x, y in outline]
            bm.faces.new(f0)
            bm.faces.new(list(reversed(f1)))
            for i in range(len(outline)):
                j = (i + 1) % len(outline)
                bm.faces.new((f0[i], f0[j], f1[j], f1[i]))
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
            a._finish(role, bm, sw, smooth=False)
        for i, y in enumerate((-2.6, 2.2)):
            a.rbox(f"Peg{i}", (-0.7, -0.22, y - 0.12), (0.7, 0.0, y + 0.12), "teak", bev=0.03)


def pendant():
    """Rattan dome pendant; origin at the bottom rim, cord runs up 5.5 studs to a ceiling rose."""
    with lib.asset("CondoRattanPendant", "Condo", collision="Box") as a:
        prof = smooth_profile([(1.55, 0.0), (1.42, 0.45), (1.05, 0.95), (0.5, 1.25), (0.18, 1.32)], 3)
        inner = [(max(0.05, r - 0.08), z - 0.05) for r, z in reversed(prof)]
        a.lathe("Shade", prof + inner, "condosc_rattan", seg=24, closed=True, smooth=False)
        for k, (r, z) in enumerate(((1.56, 0.02), (1.32, 0.66), (0.82, 1.1))):
            a.lathe(f"Band{k}", [(r - 0.06, z - 0.05), (r + 0.04, z - 0.05), (r + 0.04, z + 0.05), (r - 0.06, z + 0.05)],
                    "teak", seg=24, closed=True)
        a.tube("Cord", (0, 0, 1.28), (0, 0, 5.4), 0.05, 0.05, "blk_metal", seg=8)
        a.tube("Rose", (0, 0, 5.35), (0, 0, 5.55), 0.3, 0.3, "blk_metal", seg=16)
        a.lathe("Bulb", [(0, 0.45), (0.3, 0.6), (0.3, 0.85), (0.1, 1.1), (0.1, 1.35), (0, 1.35)], "bulb", seg=12)
        a.light("Bulb", brightness=0.3, range_=11)


tower_floor("CondoTowerFloorA", 0)
tower_floor("CondoTowerFloorB", 1)
tower_lobby()
balcony()
roof_gear()
neighbour("CondoNeighbourA", 46, 34, 9, "condosc_sand", "condosc_coral", 0)
neighbour("CondoNeighbourB", 56, 36, 6, "condosc_stucco", "condosc_aqua", 1)
neighbour("CondoNeighbourC", 40, 30, 5, "condosc_coral", "condosc_stucco", 0)
neighbour("CondoNeighbourD", 42, 32, 8, "condosc_aqua", "condosc_sun", 1)
boardwalk()
palm("CondoBeachPalmA", 30, 5.0, 3)
palm("CondoBeachPalmB", 24, 8.0, 8)
umbrella("CondoUmbrellaCoral", "condosc_coral", 1)
umbrella("CondoUmbrellaAqua", "condosc_aqua", 2)
umbrella("CondoUmbrellaSun", "condosc_sun", 3)
lifeguard()
pier()
surf("CondoSurfFoam", 2, 3.6)
surf("CondoSurfFoamB", 9, 2.2, blobs=False)
surf("CondoSwell", 5, 3.0, sw="condosc_swell", blobs=False)
sailboat()
buoy()
gull()
dune()
rocks()
hill_ridge()
far_island()
headland()
wall_surfboard()
pendant()
# authored origin -> bottom centre, in Studio (x, up, map z); finish() lays the models out in rows afterwards
import json  # noqa: E402
from lib_common import bbox  # noqa: E402
OFFSETS = {}
for rec in lib.assets:
    lo, hi = bbox(rec["objects"])
    OFFSETS[rec["name"]] = [round((lo.x + hi.x) / 2, 3), round(lo.z, 3), round(-(lo.y + hi.y) / 2, 3)]
lib.finish(gap=20)
with open(os.path.join(lib.out, "offsets.json"), "w") as fh:
    json.dump(OFFSETS, fh)
