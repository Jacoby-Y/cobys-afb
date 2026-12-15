"""D2 potted plants: indoor floor / table / hanging plants, succulent, cactus, snake plant, patio planters
(ASSET_LIB.md 4.3).

Sizes copy the old Suburban House: HouseFurniture.py plant() (pot r 0.42 -> 0.64, 1.6 tall, size 0.7-1.0;
tall = fiddle-leaf to ~5.3, short = bush to ~3.2), the small pot on Family_TVUnit (r 0.25, 0.5 tall) and
HouseYard.py Patio_Pots (r 0.75 -> 1.15, 2.25 tall, shrub to ~4.3). Front = -Y, 1 unit = 1 stud.

Brief
- Seen at standing height (avatar ~5) in rooms and on the patio, players walk past and vacuum around them.
- Style A, clean realistic: lathed pots with a foot chamfer, rolled rim and a sunk soil top (soil swatch);
  leaves are shaped plates (tapered outline, lens-section thickness, midrib fold, cupping, droop, twist), never
  blobs. Stems / petioles are tapered tubes; every leaf base starts inside its stem, the soil or the trunk.
- Silhouettes: FiddleLeaf = one bare trunk with big violin-shaped leaves clustered up top; Monstera = wide
  fountain of long petioles carrying split heart leaves; PeaceLily = dense arching lance leaves with white
  spathes; TablePothos = low mound of heart leaves spilling over a small pot; Hanging = pot on three rods
  from a ring, vines trailing below; Succulent = tight rosette; Cactus = ribbed column with one arm;
  SnakePlant = upright twisted swords; patio = big terracotta pot with a geranium mound and red heads, glazed
  urn with an arching fountain grass.
- Parts: Pot (+ Saucer), Soil, Trunk / Stems, Leaves<green> (non-colliding), flowers. Collision Hull.
- Budget <= 2,500 tris per plant.
"""

import math
import os
import random
import sys

import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
sys.path.insert(0, HERE)
from lib_common import Library, R, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_trees import add_tube  # noqa: E402

# same values as gen_shrubs.py (flowers, twine) so the two generators share swatches
PALETTE.update({
    "fl_red": ("D93F4A", 0.8, 0.0, "SmoothPlastic", 0),
    "fl_wht": ("F5F1E8", 0.8, 0.0, "SmoothPlastic", 0),
    "fl_yel": ("F3C93A", 0.8, 0.0, "SmoothPlastic", 0),
    "grass_plume": ("D9C89C", 0.9, 0.0, "SmoothPlastic", 0),
})

UP = Vector((0, 0, 1))


# ------------------------------------------------------------------ frames and curves
def frame(pos, yaw, pitch, roll=0.0):
    """Local +X points along (yaw, pitch); local Z is the leaf's face normal (before roll)."""
    return (Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(-pitch, 4, "Y")
            @ Matrix.Rotation(roll, 4, "X"))


def direction(yaw, pitch):
    return Vector((math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch)))


def bez(pts, n):
    """Bezier (any order) sampled at n points."""
    out = []
    for i in range(n):
        t = i / (n - 1)
        p = [Vector(q) for q in pts]
        while len(p) > 1:
            p = [p[k].lerp(p[k + 1], t) for k in range(len(p) - 1)]
        out.append(p[0])
    return out


# ------------------------------------------------------------------ leaf outlines (half width 0..1 along t)
def _norm(fn):
    m = max(fn(i / 200) for i in range(201))
    return lambda t: fn(t) / m


FIDDLE = _norm(lambda t: min(1.0, 2.2 * t) ** 0.7 * (0.5 + 0.6 * t) * (1 - t ** 5) ** 0.6)
LANCE = _norm(lambda t: math.sin(math.pi * t ** 0.85) ** 0.85)
HEART = _norm(lambda t: math.sin(math.pi * t ** 0.62) ** 0.75)
ROUND = _norm(lambda t: math.sin(math.pi * t) ** 0.55)
SPATULA = _norm(lambda t: math.sin(math.pi * t ** 1.35) ** 0.55)
SWORD = _norm(lambda t: math.sin(math.pi * t ** 0.7) ** 0.6 * (1 - 0.25 * t))
BLADE = _norm(lambda t: min(1.0, 6 * t) ** 0.5 * (1 - t) ** 0.7)
LOBE = _norm(lambda t: min(1.0, 3.5 * t) ** 0.6 * (1 - t ** 3) ** 0.5)
OVAL = _norm(lambda t: math.sin(math.pi * t ** 0.9) ** 0.7)


def leaf_z(L, bend, t):
    return -bend * L * t * t


def leaf(bm, M, L, W, outline, n=6, cols=2, fold=0.2, cup=0.0, bend=0.15, thick=0.03, twist=0.0, ts=None):
    """Closed leaf plate along local +X: lens section (edges shared top/bottom), V-fold along the midrib
    (edges lifted fold * half-width), cupping, quadratic droop (bend) and twist about the midrib."""
    us = [-1 + k / cols for k in range(2 * cols + 1)]

    def pos(t, u, s):
        w = W * outline(t)
        y = u * w
        z = leaf_z(L, bend, t) + w * (fold * abs(u) + cup * u * u)
        z += s * thick * 0.5 * (1 - u * u) * (1 - 0.55 * t)
        a = twist * t
        z0 = leaf_z(L, bend, t)
        dz = z - z0
        y, dz = y * math.cos(a) - dz * math.sin(a), y * math.sin(a) + dz * math.cos(a)
        return M @ Vector((t * L, y, z0 + dz))

    b0 = bm.verts.new(pos(0, 0, 0))
    b1 = bm.verts.new(pos(1, 0, 0))
    rows = []
    for t in (ts or [i / n for i in range(1, n)]):
        top = [bm.verts.new(pos(t, u, 1)) for u in us]
        bot = [top[0]] + [bm.verts.new(pos(t, u, -1)) for u in us[1:-1]] + [top[-1]]
        rows.append((top, bot))
    for top, bot in (rows[0],):
        for k in range(len(us) - 1):
            bm.faces.new((b0, top[k + 1], top[k]))
            bm.faces.new((b0, bot[k], bot[k + 1]))
    for (t0, s0), (t1, s1) in zip(rows, rows[1:]):
        for k in range(len(us) - 1):
            bm.faces.new((t0[k], t0[k + 1], t1[k + 1], t1[k]))
            bm.faces.new((s0[k + 1], s0[k], s1[k], s1[k + 1]))
    top, bot = rows[-1]
    for k in range(len(us) - 1):
        bm.faces.new((b1, top[k], top[k + 1]))
        bm.faces.new((b1, bot[k + 1], bot[k]))


def flower(bm, M, r, petals=5, cup=0.35, thick=0.025):
    """Flat star floret facing local +Z: rim alternates petal tip / notch, centre cupped down."""
    ct = bm.verts.new(M @ Vector((0, 0, -cup * r * 0.5 + thick * 0.5)))
    cb = bm.verts.new(M @ Vector((0, 0, -cup * r * 0.5 - thick)))
    rim = []
    for k in range(petals * 2):
        a = math.tau * k / (petals * 2)
        rr = r if k % 2 == 0 else r * 0.5
        rim.append(bm.verts.new(M @ Vector((rr * math.cos(a), rr * math.sin(a), cup * r * (rr / r) * 0.6))))
    m = len(rim)
    for k in range(m):
        bm.faces.new((ct, rim[k], rim[(k + 1) % m]))
        bm.faces.new((cb, rim[(k + 1) % m], rim[k]))


class Bag:
    """bmeshes per (role, swatch, collide); finished into the asset at the end."""

    def __init__(self):
        self.bms = {}

    def __call__(self, role, sw, collide=False):
        key = (role, sw, collide)
        if key not in self.bms:
            self.bms[key] = bmesh.new()
        return self.bms[key]

    def finish(self, a):
        for (role, sw, collide), bm in self.bms.items():
            if len(bm.verts):
                a._finish(f"{role}{sw}", bm, sw, collide=collide)


def tube(bm, pts, r0, r1, seg=5):
    n = len(pts)
    add_tube(bm, [Vector(p) for p in pts], [r0 + (r1 - r0) * i / (n - 1) for i in range(n)], seg)


# ------------------------------------------------------------------ pots
def pot(a, swatch, rb, rt, h, lip=0.1, rim=0.05, wall=0.05, soil_drop=0.12, belly=0.0, seg=20, foot=0.04,
        wallfn=None, saucer=None, soil=True):
    """Lathed pot: chamfered foot, wall (linear + belly, or wallfn(f) -> r), rolled rim, inner lip and a
    sunk soil disc. Returns (soil_z, inner radius at the soil)."""
    zt = h - lip

    def outer(z):
        f = max(0.0, min(1.0, (z - foot) / (zt - foot)))
        return wallfn(f) if wallfn else rb + (rt - rb) * f + belly * math.sin(math.pi * f)

    nw = 5 if (wallfn or belly) else 2
    wallpts = [(outer(foot + (zt - foot) * k / nw), foot + (zt - foot) * k / nw) for k in range(nw + 1)]
    rr = lip / 2
    cx = rt + rim - rr * 0.6
    roll = [(cx + rr * math.cos(R(a)), zt + rr + rr * math.sin(R(a))) for a in (-100, -45, 0, 45, 90)]
    ri_top = rt - wall
    soil_z = h - soil_drop - lip * 0.3
    ri_soil = outer(soil_z) - wall
    prof = ([(0, 0), (rb - foot, 0)] + wallpts + roll[1:] +
            [(ri_top + 0.02, h - 0.005), (ri_top, h - 0.04), (ri_soil, soil_z - 0.02), (0, soil_z - 0.04)])
    a.lathe("Pot", prof, swatch, seg=seg)
    if saucer:
        sr, sh, ssw = saucer
        a.lathe("Saucer", [(0, -sh), (sr - 0.06, -sh), (sr, -sh + 0.03), (sr + 0.04, 0.02), (sr + 0.02, 0.05),
                           (sr - 0.03, 0.03), (rb, 0.02), (0, 0.02)], ssw, seg=seg)
    if soil:
        # top edge tucked into the inner wall; bottom stays inside the pot wall (tapered pots narrow downward)
        sr = ri_soil + min(0.015, wall * 0.4)
        zb = soil_z - 0.05
        rbot = outer(zb) - wall * 0.7
        a.lathe("Soil", [(0, zb), (rbot, zb), (sr, soil_z), (sr * 0.55, soil_z + 0.03), (0, soil_z + 0.035)],
                "soil", seg=seg)
    return soil_z, ri_soil



# ------------------------------------------------------------------ plants
def frame_vec(pos, xdir, zhint):
    """Leaf frame from vectors: local +X along xdir, local +Z (face) as close to zhint as possible."""
    x = Vector(xdir).normalized()
    y = Vector(zhint).cross(x)
    y = y.normalized() if y.length > 1e-4 else Vector((0, 1, 0))
    z = x.cross(y)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = pos
    return m


def at(pts, s):
    idx = s * (len(pts) - 1)
    j = min(int(idx), len(pts) - 2)
    return pts[j].lerp(pts[j + 1], idx - j)


def fiddle_leaf(lib):
    rng = random.Random(7)
    with lib.asset("PlantFiddleLeafA", "Plants", "Hull",
                   notes="tall floor plant (fiddle-leaf fig), ~5.6 tall, terracotta pot r 0.62 x 1.6. Replaces the "
                         "old tall plant(); leaves don't collide") as a:
        sz, _ = pot(a, "ceramic_terra", 0.42, 0.62, 1.6, lip=0.12, rim=0.05)
        bag = Bag()
        trunk = bez([(0, 0, sz - 0.2), (0.05, 0.08, 2.6), (-0.12, 0.0, 3.8), (0.06, -0.04, 5.0)], 9)
        tube(bag("Trunk", "bark", True), trunk, 0.075, 0.035, seg=6)
        b0 = at(trunk, 0.45)
        branch = bez([b0, b0 + Vector((0.3, -0.18, 0.35)), b0 + Vector((0.65, -0.4, 1.0))], 5)
        tube(bag("Trunk", "bark", True), branch, 0.045, 0.028, seg=5)
        i = 0
        for pts, s0, s1, count in ((trunk, 0.34, 1.0, 17), (branch, 0.25, 1.0, 7)):
            for k in range(count):
                s = s0 + (s1 - s0) * k / (count - 1)
                p = at(pts, s)
                yaw = i * R(137.5) + rng.uniform(-0.25, 0.25)
                top = k >= count - 2
                pitch = R(68 + rng.uniform(-8, 8)) if top else R(rng.uniform(-5, 20) + 30 * s)
                L = (0.85 + 0.3 * math.sin(math.pi * s) + rng.uniform(-0.08, 0.08)) * (0.7 if top else 1.0)
                d = direction(yaw, pitch + R(30))
                q = p + d * 0.13
                tube(bag("Stems", "leaf_dk"), [p - d * 0.02, q], 0.022, 0.016, seg=3)
                sw = "leaf_lt" if top else ("leaf" if s > 0.62 or rng.random() < 0.3 else "leaf_dk")
                leaf(bag("Leaves", sw), frame(q - d * 0.03, yaw, pitch, rng.uniform(-0.35, 0.35)), L, L * 0.33,
                     FIDDLE, n=7, cols=1, fold=0.16, bend=0.24 if not top else 0.06, thick=0.035,
                     twist=rng.uniform(-0.3, 0.3))
                i += 1
        bag.finish(a)


def monstera_leaf(bm, M, L, W, bend):
    """Split heart leaf in its own frame: solid central blade + broad fingers each side that overlap near the
    midrib and part toward the edge (the monstera slits)."""
    leaf(bm, M, L, W * 0.3, LANCE, n=6, cols=1, fold=0.1, bend=bend, thick=0.035)
    ts = (0.05, 0.21, 0.37, 0.53, 0.69)
    angs = (108, 84, 66, 52, 40)
    env = lambda t: math.sin(math.pi * min(1.0, 0.2 + t * 0.95) ** 0.8)  # noqa: E731
    for s in (-1, 1):
        for t0, ang in zip(ts, angs):
            base = Vector((t0 * L, 0, leaf_z(L, bend, t0) + 0.004))
            slope = math.atan(2 * bend * t0)
            ll = W * env(t0) * (1.1 if t0 < 0.1 else 1.0)
            Ml = M @ Matrix.Translation(base) @ Matrix.Rotation(-slope * math.cos(R(ang)), 4, "Y") \
                @ Matrix.Rotation(s * R(ang), 4, "Z") @ Matrix.Rotation(R(-6), 4, "Y")
            leaf(bm, Ml, ll, L * 0.13, LOBE, cols=1, fold=0.04, bend=0.1, thick=0.03, ts=(0.12, 0.8))


def monstera(lib):
    rng = random.Random(21)
    with lib.asset("PlantMonsteraA", "Plants", "Hull",
                   notes="tall floor plant (monstera), ~4.5 W x 3.4 H, sage ceramic pot r 0.58. Alternative for "
                         "the old tall plant(); leaves don't collide") as a:
        sz, ri = pot(a, "ceramic_sage", 0.48, 0.58, 1.45, lip=0.1, rim=0.04, seg=18,
                     wallfn=lambda f: 0.48 + 0.1 * f ** 0.6)
        bag = Bag()
        n = 7
        for k in range(n):
            yaw = k * math.tau / n + rng.uniform(-0.25, 0.25) + 0.3
            o = Vector((math.cos(yaw), math.sin(yaw), 0))
            p0 = Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), sz - 0.12)) + o * 0.08
            small = k == n - 1
            Lp = rng.uniform(1.6, 2.5) * (0.75 if small else 1.0)
            tip = p0 + o * Lp * 0.5 + UP * Lp * 0.85
            pts = bez([p0, p0 + UP * Lp * 0.7 + o * Lp * 0.05, tip], 7)
            tube(bag("Stems", "leaf"), pts, 0.04, 0.026, seg=4)
            L = rng.uniform(1.15, 1.4) * (0.75 if small else 1.0)
            pitch = R(rng.uniform(-30, -12))
            M = frame(tip - o * 0.03 + UP * 0.02, yaw + rng.uniform(-0.15, 0.15), pitch, rng.uniform(-0.2, 0.2))
            monstera_leaf(bag("Leaves", "leaf_dk" if k % 3 else "leaf"), M, L, L * 0.56, bend=0.12)
        bag.finish(a)


def peace_lily(lib):
    rng = random.Random(5)
    with lib.asset("PlantPeaceLilyA", "Plants", "Hull",
                   notes="medium floor plant (peace lily), ~3.3 tall, white pot r 0.6 x 1.5. Replaces the old short "
                         "plant() (foyer, living, bedrooms, half bath, upper hall)") as a:
        sz, ri = pot(a, "porcelain", 0.44, 0.6, 1.5, lip=0.1, rim=0.04, belly=0.04)
        bag = Bag()
        n = 17
        for k in range(n):
            yaw = k * R(137.5) + rng.uniform(-0.15, 0.15)
            o = Vector((math.cos(yaw), math.sin(yaw), 0))
            p0 = o * rng.uniform(0.0, 0.22) + Vector((0, 0, sz - 0.08))
            pp = R(rng.uniform(60, 82))
            d = direction(yaw, pp)
            p1 = p0 + d * rng.uniform(0.45, 0.9)
            tube(bag("Stems", "leaf"), [p0, p1], 0.022, 0.016, seg=3)
            L = rng.uniform(0.85, 1.1)
            leaf(bag("Leaves", "leaf_dk" if rng.random() < 0.6 else "leaf"),
                 frame(p1 - d * 0.04, yaw, pp - R(rng.uniform(15, 35)), rng.uniform(-0.3, 0.3)), L, L * 0.22, LANCE,
                 n=5, cols=2, fold=0.3, bend=0.4, thick=0.03, twist=rng.uniform(-0.3, 0.3))
        for k in range(3):
            yaw = R(40 + 125 * k + rng.uniform(-15, 15))
            o = Vector((math.cos(yaw), math.sin(yaw), 0))
            p0 = o * 0.1 + Vector((0, 0, sz - 0.08))
            h = rng.uniform(1.3, 1.65)
            p1 = p0 + o * 0.22 + UP * h
            tube(bag("Stems", "leaf"), bez([p0, p0 + UP * h * 0.6, p1], 4), 0.02, 0.016, seg=4)
            # spathe: white cupped hood standing up behind the spadix, its hollow facing outward
            sd = direction(yaw, R(76))
            leaf(bag("Spathe", "fl_wht"), frame_vec(p1 - sd * 0.04, sd, o), 0.55, 0.16, OVAL, n=5, cols=2, fold=0.05,
                 cup=0.9, bend=-0.08, thick=0.02)
            q = p1 + o * 0.03
            tube(bag("Spadix", "paint_cr"), [q, q + direction(yaw, R(62)) * 0.2], 0.03, 0.02, seg=5)
        bag.finish(a)


def snake_plant(lib):
    rng = random.Random(9)
    with lib.asset("PlantSnakeA", "Plants", "Hull",
                   notes="snake plant in a matte black planter r 0.45 x 1.0, ~2.8 tall. Corners, beside furniture") as a:
        sz, ri = pot(a, "black", 0.4, 0.45, 1.0, lip=0.06, rim=0.015, wall=0.04, soil_drop=0.08)
        bag = Bag()
        n = 12
        for k in range(n):
            yaw = k * R(137.5) + rng.uniform(-0.2, 0.2)
            o = Vector((math.cos(yaw), math.sin(yaw), 0))
            p0 = o * rng.uniform(0.02, 0.27) + Vector((0, 0, sz - 0.15))
            L = rng.uniform(1.6, 2.3) * (0.6 if k >= 9 else 1.0)
            pitch = R(rng.uniform(79, 87))
            leaf(bag("Leaves", "leaf_dk" if k % 3 else "leaf"), frame(p0, yaw, pitch, R(90) + rng.uniform(-0.6, 0.6)),
                 L, rng.uniform(0.09, 0.12), SWORD, n=7, cols=1, fold=0.3, bend=0.02, thick=0.05,
                 twist=rng.uniform(-0.7, 0.7))
        bag.finish(a)


def table_pothos(lib):
    rng = random.Random(3)
    with lib.asset("PlantTableA", "Plants", "Hull",
                   notes="small table / shelf plant (pothos), sage pot r 0.32 x 0.58, ~0.85 tall. Replaces the small "
                         "pot on the old Family_TVUnit shelf; counters, desks, side tables") as a:
        sz, ri = pot(a, "ceramic_sage", 0.24, 0.32, 0.58, lip=0.07, rim=0.03, wall=0.03, soil_drop=0.06, seg=16,
                     foot=0.025)
        bag = Bag()
        n = 18
        for k in range(n):
            yaw = k * R(137.5) + rng.uniform(-0.2, 0.2)
            o = Vector((math.cos(yaw), math.sin(yaw), 0))
            p0 = o * rng.uniform(0.0, 0.12) + Vector((0, 0, sz - 0.04))
            if k >= 11:  # spill over the rim
                p1 = o * (ri + 0.1) + Vector((0, 0, sz + 0.1))
                pts = bez([p0, p0 + UP * 0.14 + o * 0.08, p1], 4)
                d = (o - UP * rng.uniform(0.6, 1.4)).normalized()
            else:
                p1 = p0 + direction(yaw, R(rng.uniform(55, 80))) * rng.uniform(0.1, 0.28)
                pts = [p0, p1]
                d = direction(yaw + rng.uniform(-0.3, 0.3), R(rng.uniform(10, 45)))
            tube(bag("Stems", "leaf"), pts, 0.013, 0.01, seg=3)
            L = rng.uniform(0.28, 0.34)
            leaf(bag("Leaves", "leaf_lt" if rng.random() < 0.4 else "leaf"),
                 frame_vec(pts[-1] - d * 0.02, d, UP + o * 0.3), L, L * 0.38, HEART, n=5, cols=1, fold=0.22,
                 cup=0.1, bend=0.2, thick=0.02, twist=rng.uniform(-0.3, 0.3))
        bag.finish(a)


def hanging(lib):
    rng = random.Random(11)
    with lib.asset("PlantHangingA", "Plants", "Hull",
                   notes="hanging pothos. Pivot = bottom (lowest vine tip); the hanger ring top is HOOK above the "
                         "pivot. Hang it from a ceiling hook at the ring") as a:
        sz, ri = pot(a, "porcelain", 0.3, 0.45, 0.7, lip=0.08, rim=0.035, wall=0.035, soil_drop=0.08, seg=18,
                     foot=0.03, belly=0.02)
        bag = Bag()
        ring_z = 0.7 + 1.45
        for k in range(3):  # three rods from eyelets on the rim to a ring
            ang = R(90 + 120 * k)
            e = Vector((math.cos(ang) * 0.49, math.sin(ang) * 0.49, 0.64))
            tube(bag("Hanger", "steel_dk", True), [e, Vector((0, 0, ring_z + 0.02))], 0.012, 0.012, seg=4)
            a.lathe(f"Eyelet{k}", [(0.035, 0.012), (0.045, 0.0), (0.035, -0.012), (0.025, 0.0)], "steel_dk", seg=8,
                    closed=True, loc=e, rot=(R(90), 0, ang))
        a.lathe("Ring", [(0.09, 0.018), (0.108, 0.0), (0.09, -0.018), (0.072, 0.0)], "steel_dk", seg=12,
                closed=True, loc=(0, 0, ring_z + 0.09), rot=(R(90), 0, 0))
        lowest = 0.0
        for k in range(6):  # trailing vines over the rim
            yaw = R(50 + 60 * k + rng.uniform(-12, 12))
            o = Vector((math.cos(yaw), math.sin(yaw), 0))
            side = Vector((-o.y, o.x, 0))
            p0 = o * 0.15 + Vector((0, 0, sz - 0.05))
            over = o * (ri + 0.08) + Vector((0, 0, 0.76))
            drop = (1.75 if k == 0 else rng.uniform(0.7, 1.6))
            tipp = o * (0.55 + rng.uniform(0, 0.12)) + side * rng.uniform(-0.12, 0.12) + Vector((0, 0, -drop))
            pts = bez([p0, p0 + UP * 0.25 + o * 0.12, over + UP * 0.1, over + o * 0.12, tipp + UP * 0.5, tipp], 12)
            tube(bag("Vines", "leaf"), pts, 0.014, 0.009, seg=3)
            lowest = min(lowest, tipp.z)
            for m, j in enumerate(range(3, 12, 1 if drop > 1.2 else 2)):
                if j > 4 and rng.random() < 0.3:
                    continue
                p = pts[j]
                sgn = 1 if m % 2 else -1
                d = (o * 0.55 + side * sgn * 0.6 - UP * rng.uniform(0.3, 0.9)).normalized()
                L = rng.uniform(0.25, 0.32) * (0.75 if j >= 10 else 1.0)
                leaf(bag("Leaves", "leaf_lt" if (j + k) % 3 == 0 else "leaf"), frame_vec(p - d * 0.01, d, o + UP * 0.2),
                     L, L * 0.4, HEART, n=4, cols=1, fold=0.2, cup=0.12, bend=0.15, thick=0.02)
        for k in range(6):  # crown on the soil
            yaw = k * R(60) + rng.uniform(-0.2, 0.2)
            p0 = Vector((math.cos(yaw) * 0.12, math.sin(yaw) * 0.12, sz - 0.04))
            leaf(bag("Leaves", "leaf"), frame(p0, yaw, R(rng.uniform(25, 45)), rng.uniform(-0.3, 0.3)), 0.3, 0.12,
                 HEART, n=4, cols=1, fold=0.2, cup=0.1, bend=0.2, thick=0.02)
        bag.finish(a)
        a.rec["notes"] = a.rec["notes"].replace("HOOK", f"{ring_z + 0.09 + 0.108 - lowest:.2f} (pot bottom {-lowest:.2f})")


def succulent(lib):
    rng = random.Random(2)
    with lib.asset("SucculentA", "Plants", "Hull",
                   notes="echeveria rosette in a small terracotta pot r 0.24, ~0.5 tall. Shelves, sills, desks") as a:
        sz, ri = pot(a, "ceramic_terra", 0.18, 0.24, 0.34, lip=0.06, rim=0.025, wall=0.025, soil_drop=0.04,
                     seg=16, foot=0.02)
        bag = Bag()
        c = Vector((0, 0, sz + 0.01))
        for ring, (cnt, L, pitch, sw) in enumerate(((8, 0.25, 14, "leaf_lt"), (7, 0.19, 36, "leaf_lt"),
                                                     (5, 0.13, 62, "leaf_hl"))):
            for k in range(cnt):
                yaw = math.tau * (k + 0.5 * ring) / cnt + rng.uniform(-0.1, 0.1)
                leaf(bag("Leaves", sw), frame(c + UP * 0.025 * ring, yaw, R(pitch + rng.uniform(-5, 5))), L, L * 0.34,
                     SPATULA, n=4, cols=2, fold=0.0, cup=0.4, bend=-0.1, thick=0.09)
        bag.finish(a)


def cactus(lib):
    with lib.asset("CactusA", "Plants", "Hull",
                   notes="ribbed column cactus with one arm and a bloom, sage pot r 0.26, ~1.2 tall. Sills, desks") as a:
        sz, ri = pot(a, "ceramic_sage", 0.2, 0.26, 0.4, lip=0.06, rim=0.025, wall=0.025, soil_drop=0.05,
                     seg=16, foot=0.02)
        bag = Bag()

        def ribs(ob, n, amp):
            for v in ob.data.vertices:
                if math.hypot(v.co.x, v.co.y) > 1e-4:
                    k = 1 + amp * math.cos(n * math.atan2(v.co.y, v.co.x))
                    v.co.x *= k
                    v.co.y *= k

        top = sz + 0.85
        ribs(a.lathe("Column", smooth_profile([(0.0, sz - 0.06), (0.12, sz - 0.06), (0.13, sz + 0.3),
                                                (0.125, sz + 0.6), (0.08, sz + 0.8), (0.0, top)], per_seg=2),
                     "leaf", seg=32), 8, 0.12)
        arm = bez([(0.04, 0, sz + 0.34), (0.26, 0, sz + 0.3), (0.26, 0, sz + 0.62)], 8)
        add_tube(bag("Arm", "leaf", True), arm, [0.066] * 8, 16, shape=lambda i, ang: 1 + 0.1 * math.cos(8 * ang))
        ribs(a.lathe("ArmTip", smooth_profile([(0.0, -0.03), (0.07, -0.03), (0.062, 0.03), (0.035, 0.07),
                                                (0.0, 0.08)], per_seg=2), "leaf", seg=16, loc=arm[-1]), 8, 0.08)
        flower(bag("Bloom", "fl_red"), Matrix.Translation((0, 0, top - 0.005)), 0.075, petals=6, cup=0.5,
               thick=0.03)
        bag.finish(a)


def patio_geranium(lib):
    rng = random.Random(41)
    with lib.asset("PlanterPatioA", "Plants", "Hull",
                   notes="large terracotta patio pot r 1.15 x 2.25 on a saucer, red geraniums, ~3.4 tall. Replaces "
                         "the old Patio_Pots (one asset per pot)") as a:
        sh = 0.12
        sz, ri = pot(a, "ceramic_terra", 0.78, 1.1, 2.25, lip=0.24, rim=0.06, wall=0.08, soil_drop=0.16, seg=18,
                     saucer=(0.92, sh, "ceramic_terra"))
        bag = Bag()
        # crown: the dense leafy centre the leaves grow out of
        a.lathe("Crown", [(0, sz - 0.05), (0.55, sz - 0.05), (0.5, sz + 0.2), (0.3, sz + 0.38), (0, sz + 0.43)],
                "leaf_dk", seg=10)
        layers = ((11, 0.42, 0.2, 20, 0.78), (8, 0.3, 0.33, 36, 0.64), (5, 0.1, 0.4, 58, 0.52))
        for li, (cnt, rr, zz, pitch, L0) in enumerate(layers):
            for k in range(cnt):
                yaw = math.tau * (k + 0.5 * li) / cnt + rng.uniform(-0.15, 0.15)
                p0 = Vector((math.cos(yaw) * rr, math.sin(yaw) * rr, sz + zz))
                L = L0 * rng.uniform(0.9, 1.08)
                leaf(bag("Leaves", "leaf" if rng.random() < 0.55 else "leaf_lt"),
                     frame(p0, yaw + rng.uniform(-0.25, 0.25), R(pitch + rng.uniform(-6, 6)), rng.uniform(-0.3, 0.3)),
                     L, L * 0.5, ROUND, n=5, cols=1, fold=0.1, cup=0.25, bend=0.22, thick=0.03)
        for k in range(5):
            yaw = R(30 + 72 * k + rng.uniform(-15, 15))
            o = Vector((math.cos(yaw), math.sin(yaw), 0))
            p0 = o * rng.uniform(0.1, 0.3) + Vector((0, 0, sz + 0.3))
            head = p0 + o * rng.uniform(0.25, 0.45) + UP * rng.uniform(0.55, 0.8)
            tube(bag("Stems", "leaf"), bez([p0, p0 + UP * 0.5, head + UP * 0.04], 4), 0.028, 0.02, seg=4)
            for j in range(6):
                d = UP.copy() if j == 0 else direction(math.tau * j / 5 + yaw, R(42))
                M = Matrix.Translation(head + d * 0.07) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
                flower(bag("Flowers", "fl_red"), M, 0.13, cup=0.35, thick=0.03)
        bag.finish(a)


def patio_grass(lib):
    rng = random.Random(17)
    with lib.asset("PlanterPatioB", "Plants", "Hull",
                   notes="glazed navy urn r 1.0 x 2.0 with arching fountain grass, ~3.8 tall. Patio, porch, deck") as a:
        sz, ri = pot(a, "cab_navy", 0.55, 0.92, 2.0, lip=0.14, rim=0.05, wall=0.07, soil_drop=0.14, seg=20,
                     wallfn=lambda f: 0.55 + 0.45 * math.sin(math.pi * min(1.0, f * 0.85)) ** 0.8 - 0.06 * f)
        bag = Bag()
        for k in range(32):
            yaw = k * R(137.5) + rng.uniform(-0.3, 0.3)
            rr = rng.uniform(0, 0.3)
            p0 = Vector((math.cos(yaw) * rr, math.sin(yaw) * rr, sz - 0.05))
            pitch = R(rng.uniform(52, 84))
            L = rng.uniform(1.5, 2.3)
            sw = ("leaf_lt", "leaf", "leaf_hl")[k % 3]
            leaf(bag("Blades", sw), frame(p0, yaw, pitch, rng.uniform(-0.4, 0.4)), L, 0.05, BLADE, n=5,
                 cols=1, fold=0.4, bend=0.5, thick=0.02, twist=rng.uniform(-0.6, 0.6))
        for k in range(5):  # nodding bottlebrush plumes on thin stalks
            yaw = R(72 * k + rng.uniform(-20, 20))
            o = Vector((math.cos(yaw), math.sin(yaw), 0))
            p0 = o * 0.12 + Vector((0, 0, sz - 0.05))
            hh = rng.uniform(1.7, 2.1)
            pts = bez([p0, p0 + UP * hh * 0.8 + o * 0.15, p0 + UP * hh + o * 0.75], 6)
            tube(bag("Stalks", "leaf_hl"), pts, 0.014, 0.01, seg=3)
            d = (pts[-1] - pts[-2]).normalized()
            plume = bez([pts[-1] - d * 0.06, pts[-1] + d * 0.3, pts[-1] + d * 0.45 - UP * 0.3], 6)
            add_tube(bag("Plumes", "grass_plume"), plume, [0.03, 0.045, 0.05, 0.045, 0.035, 0.015], 5)
        bag.finish(a)


if __name__ == "__main__":
    lib = Library("gen_plants")
    fiddle_leaf(lib)
    monstera(lib)
    peace_lily(lib)
    snake_plant(lib)
    table_pothos(lib)
    hanging(lib)
    succulent(lib)
    cactus(lib)
    patio_geranium(lib)
    patio_grass(lib)
    lib.finish(gap=2.0)
