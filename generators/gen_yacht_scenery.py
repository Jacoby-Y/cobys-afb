"""Mini Yacht open-ocean scenery and a few nautical dressing pieces.

Brief
- Scenery is seen from the yacht's decks and windows (50-800 studs) and by the thumbnail camera: clear
  silhouettes, flat-shaded rock and water, no fine detail that would not read at distance.
- Silhouettes: palm island = low sand disc with leaning palms and a red-roofed hut; rocky island = craggy
  grey stack with a green cap and a white beacon; range = long mountain ridge; buoy = float, lattice cage,
  light; gull = bent-wing M; dolphin = arched leap.
- Water: one tileable 96-stud swell (periodic, so copies meet exactly), laid over a flat plane 0.5 below.
- Joins: parts overlap into each other; islands sit on a skirt that goes below the waterline (z < 0).
- Budget: tile 1200, island <= 18000, boats <= 6000, buoys/gulls <= 2000.
"""
import math
import os
import random
import sys

import bmesh
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
from lib_common import Library, PALETTE, R  # noqa: E402

PALETTE.update({
    "yacht_shallow": ("3E9BAE", 0.25, 0.0, "SmoothPlastic", 0),
    "yacht_water": ("286EA0", 0.25, 0.0, "SmoothPlastic", 0),
    "yacht_foam": ("E6F1F4", 0.8, 0.0, "SmoothPlastic", 0),
    "yacht_hill": ("4F7350", 0.95, 0.0, "SmoothPlastic", 0),
    "yacht_hill_far": ("6C8894", 0.95, 0.0, "SmoothPlastic", 0),
    "yacht_dolphin": ("68808F", 0.4, 0.0, "SmoothPlastic", 0),
    "yacht_sea_sky": ("A9CCE0", 0.6, 0.0, "SmoothPlastic", 0),
})

CAT = "YachtScenery"
lib = Library("gen_yacht_scenery")


# ------------------------------------------------------------------ helpers
def mesh(a, role, verts, faces, sw, smooth=False, recalc=True, collide=True, double=False):
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    return a._finish(role, bm, sw, smooth=smooth, recalc=recalc, collide=collide, double_sided=double)


def solid_loft(a, role, rings, sw, smooth=False):
    """Skin through equal-length closed rings, ends capped."""
    n, m = len(rings[0]), len(rings)
    verts = [p for r in rings for p in r]
    faces = []
    for i in range(m - 1):
        for j in range(n):
            faces.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
    faces.append(tuple(range(n))[::-1])
    faces.append(tuple(range((m - 1) * n, m * n)))
    return mesh(a, role, verts, faces, sw, smooth=smooth)


def blob(a, role, c, r, sw, seed=0, rough=0.3, sub=3, floor=None):
    """Craggy rock / bush: a noise-displaced icosphere with flat facets."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    off = Vector((seed * 7.31, seed * 3.17, seed * 1.73))
    for v in bm.verts:
        d = v.co.normalized()
        k = 1 + rough * (noise.noise(d * 1.6 + off) * 1.4 + 0.5 * noise.noise(d * 4.0 + off))
        p = Vector((d.x * r[0] * k, d.y * r[1] * k, d.z * r[2] * k)) + Vector(c)
        if floor is not None:
            p.z = max(p.z, floor)
        v.co = p
    return a._finish(role, bm, sw, smooth=False)


def ellipse(cx, cy, z, rx, ry, n=28, seed=0, rough=0.0):
    out = []
    for i in range(n):
        t = math.tau * i / n
        k = 1 + rough * noise.noise(Vector((math.cos(t) * 2.2 + seed, math.sin(t) * 2.2, seed * 0.7)))
        out.append((cx + math.cos(t) * rx * k, cy + math.sin(t) * ry * k, z))
    return out


def surf(a, role, cx, cy, rx, ry, seed, rough):
    """Turquoise shallows with a foam line at the shore; z = 0 is the waterline."""
    solid_loft(a, role + "Shallow", [ellipse(cx, cy, -1, rx * 1.3, ry * 1.34, 36, seed, rough),
                                     ellipse(cx, cy, 0.22, rx * 1.26, ry * 1.3, 36, seed, rough)], "yacht_shallow")
    solid_loft(a, role + "Foam", [ellipse(cx, cy, -0.8, rx * 1.09, ry * 1.1, 36, seed, rough),
                                  ellipse(cx, cy, 0.45, rx * 1.05, ry * 1.06, 36, seed, rough)], "yacht_foam")


def palm(a, k, x, y, z, h, lean, az, scale=1.0):
    """Curved tapered trunk plus seven drooping fronds with a folded mid-rib."""
    rnd = random.Random(k)
    d = Vector((math.cos(az), math.sin(az), 0))
    pts = [Vector((x, y, z)) + d * lean * (t * t) + Vector((0, 0, h * t)) for t in (0, 0.25, 0.5, 0.75, 1.0)]
    for i in range(4):
        r0 = (0.95 - 0.12 * i) * scale
        a.tube(f"Trunk{k}x{i}", pts[i] - Vector((0, 0, 0.3)), pts[i + 1], r0, r0 * 0.82, "bark", seg=7)
    top = pts[-1]
    for f in range(7):
        ang = math.tau * f / 7 + rnd.uniform(-0.2, 0.2)
        u = Vector((math.cos(ang), math.sin(ang), 0))
        side = Vector((-u.y, u.x, 0))
        ln = rnd.uniform(7.5, 10) * scale
        verts, faces = [], []
        steps = 6
        for i in range(steps + 1):
            t = i / steps
            c = top + u * ln * t + Vector((0, 0, ln * (0.45 * t - 0.75 * t * t)))
            w = (1.7 * math.sin(math.pi * min(0.95, t * 0.85 + 0.12))) * scale
            verts += [c + side * w + Vector((0, 0, -0.35 * w)), c + Vector((0, 0, 0.12)),
                      c - side * w + Vector((0, 0, -0.35 * w)), c + Vector((0, 0, -0.18))]
        for i in range(steps):
            b, n = i * 4, (i + 1) * 4
            for j in range(4):
                faces.append((b + j, b + (j + 1) % 4, n + (j + 1) % 4, n + j))
        faces += [(0, 1, 2, 3)[::-1], tuple(range(steps * 4, steps * 4 + 4))]
        mesh(a, f"Frond{k}x{f}", verts, faces, "leaf_lt" if f % 2 else "leaf")
    for f in range(3):
        ang = math.tau * f / 3
        blob(a, f"Nut{k}x{f}", top + Vector((math.cos(ang) * 0.6, math.sin(ang) * 0.6, -0.5)), (0.55,) * 3,
             "bark", seed=f, rough=0.05, sub=1)


# ------------------------------------------------------------------ water
with lib.asset("YachtSwellTile", CAT, collision="Box") as a:
    N, S = 24, 96.0
    rnd = random.Random(4)
    jit = [[(rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(N)] for _ in range(N)]

    def wave(x, y):
        u, v = math.tau * x / S, math.tau * y / S
        return (0.17 * math.sin(3 * u + 2 * v) + 0.10 * math.sin(-2 * u + 5 * v + 1.3)
                + 0.08 * math.sin(7 * u - 3 * v + 0.4) + 0.05 * math.sin(5 * u + 9 * v + 2.1))

    verts = []
    for j in range(N + 1):
        for i in range(N + 1):
            jx, jy = jit[j % N][i % N]
            x = -S / 2 + S * i / N + (0 if i in (0, N) else jx * 1.2)
            y = -S / 2 + S * j / N + (0 if j in (0, N) else jy * 1.2)
            verts.append((x, y, 0.45 + wave(x + S / 2, y + S / 2)))
    faces = []
    for j in range(N):
        for i in range(N):
            p = j * (N + 1) + i
            q = p + N + 1
            faces += [(p, p + 1, q + 1), (p, q + 1, q)]
    mesh(a, "Swell", verts, faces, "yacht_water", recalc=False, collide=False)


# ------------------------------------------------------------------ foam
def fleck(a, role, cx, cy, rx, ry, seed, z=0.0):
    ring = ellipse(cx, cy, z, rx, ry, n=9, seed=seed, rough=0.6)
    solid_loft(a, role, [ring, [(cx + (x - cx) * 0.75, cy + (y - cy) * 0.75, z + 0.07) for x, y, _ in ring]],
               "yacht_foam")


for k, (nm, seed) in enumerate((("YachtFoamPatchA", 3), ("YachtFoamPatchB", 11), ("YachtFoamPatchC", 23))):
    with lib.asset(nm, CAT) as a:
        rnd = random.Random(seed)
        for i in range(7):
            t = i / 6
            fleck(a, f"F{i}", (t - 0.5) * 9 + rnd.uniform(-0.6, 0.6), rnd.uniform(-1.4, 1.4),
                  rnd.uniform(0.5, 1.5) * (1.2 - abs(t - 0.5)), rnd.uniform(0.25, 0.7), seed + i)

# hull waterline, in yacht plan space: x = world x + 1185, y = -(world z - 5000)
HULL = [(-57, 17.6), (-42, 18.3), (33, 18.3), (43, 16.6), (51, 12.8), (58, 7.0), (63.8, 0.0),
        (58, -7.0), (51, -12.8), (43, -16.6), (33, -18.3), (-42, -18.3), (-57, -17.6)]


def ribbon(a, role, pts, width, seed, z=0.0, closed=False):
    rnd = random.Random(seed)
    dense = []
    for i in range(len(pts) - (0 if closed else 1)):
        p, q = Vector((*pts[i], 0)), Vector((*pts[(i + 1) % len(pts)], 0))
        n = max(1, int((q - p).length / 3))
        dense += [p.lerp(q, k / n) for k in range(n)]
    if not closed:
        dense.append(Vector((*pts[-1], 0)))
    c = Vector((sum(p.x for p in dense) / len(dense), sum(p.y for p in dense) / len(dense), 0))
    inner, outer = [], []
    for i, p in enumerate(dense):
        t = (dense[(i + 1) % len(dense)] - dense[i - 1]).normalized()
        n = Vector((t.y, -t.x, 0))
        if n.dot(p - c) < 0:
            n = -n
        w = width * (0.45 + rnd.random() * 0.9)
        inner.append(p - n * 0.3 + Vector((0, 0, z + 0.12)))
        outer.append(p + n * w + Vector((0, 0, z)))
    m = len(dense)
    verts = inner + outer
    faces = [(i, m + i, m + (i + 1) % m, (i + 1) % m) for i in range(m if closed else m - 1)]
    mesh(a, role, verts, faces, "yacht_foam", recalc=False, double=True, collide=False)
    for i in range(0, m, 3):
        o = outer[i] + (outer[i] - inner[i]) * rnd.uniform(0.3, 1.1)
        fleck(a, f"{role}Bit{i}", o.x, o.y, rnd.uniform(0.4, 1.1), rnd.uniform(0.3, 0.8), seed + i, z)


with lib.asset("YachtHullFoam", CAT) as a:
    ribbon(a, "Hull", HULL, 2.0, 7)

with lib.asset("YachtFloatyFoam", CAT) as a:
    ribbon(a, "Ring", [(-14, 6.6), (13, 6.6), (14.6, 4), (14.6, -4), (13, -6.6), (-14, -6.6), (-15.4, -4),
                       (-15.4, 4)], 1.4, 9, closed=True)

with lib.asset("YachtWakeTrail", CAT) as a:
    # two diverging broken streaks trailing toward -x, 120 long
    rnd = random.Random(31)
    for s in (-1, 1):
        for i in range(30):
            t = i / 29
            fleck(a, f"S{s + 1}x{i}", 60 - 120 * t + rnd.uniform(-1.5, 1.5),
                  s * (4 + 20 * t) + rnd.uniform(-1.2, 1.2), 3.2 - 2.2 * t, 1.3 - 0.9 * t, i + 40 * (s + 2))
    for i in range(22):
        t = i / 21
        fleck(a, f"M{i}", 60 - 90 * t, rnd.uniform(-3.5, 3.5) * (1 + t), rnd.uniform(0.8, 2.4) * (1 - 0.6 * t),
              rnd.uniform(0.4, 1.1) * (1 - 0.5 * t), 200 + i)


# ------------------------------------------------------------------ buoys (z = 0 is the waterline)
def channel_buoy(name, sw):
    with lib.asset(name, CAT) as a:
        a.lathe("Float", [(0, -1.6), (2.0, -1.4), (2.7, -0.4), (2.8, 0.8), (2.5, 1.4), (1.4, 1.8), (0, 1.9)], sw,
                seg=18, smooth=True)
        a.lathe("Band", [(2.6, 0.2), (2.95, 0.3), (2.95, 0.65), (2.6, 0.75)], "black", seg=18, closed=True)
        for i in range(4):
            t = math.tau * (i + 0.5) / 4
            c, s = math.cos(t), math.sin(t)
            a.tube(f"Leg{i}", (c * 1.7, s * 1.7, 1.4), (c * 0.55, s * 0.55, 8.2), 0.17, 0.15, sw, seg=8)
            t2 = math.tau * (i + 1.5) / 4
            for z, rr in ((3.6, 1.34), (6.0, 0.93)):
                a.tube(f"Ring{i}z{int(z)}", (c * rr, s * rr, z),
                       (math.cos(t2) * rr, math.sin(t2) * rr, z), 0.11, 0.11, sw, seg=6)
        a.lathe("Cap", [(0, 7.9), (0.95, 8.0), (0.95, 8.35), (0, 8.4)], sw, seg=14)
        a.lathe("Lamp", [(0, 8.3), (0.42, 8.3), (0.42, 9.1), (0.3, 9.35), (0, 9.4)], "c_yellow", seg=12)
        a.lathe("Lid", [(0, 9.3), (0.55, 9.3), (0.1, 9.75), (0, 9.8)], "black", seg=12)
        a.rbox("Mark", (-0.95, -0.95, 4.3), (0.95, -0.7, 5.6), sw, bev=0.06)


channel_buoy("YachtBuoyRed", "sea_red")
channel_buoy("YachtBuoyGreen", "c_green")

with lib.asset("YachtBuoyMooring", CAT) as a:
    a.lathe("Ball", [(0, -0.9), (1.0, -0.7), (1.45, 0.2), (1.35, 1.0), (0.8, 1.55), (0, 1.7)], "orange", seg=18)
    a.lathe("Band", [(1.36, 0.25), (1.56, 0.35), (1.54, 0.6), (1.34, 0.7)], "paint_w", seg=18, closed=True)
    a.sweep("Eye", [(-0.3, 0, 1.55), (-0.22, 0, 2.05), (0.22, 0, 2.05), (0.3, 0, 1.55)], 0.09, "steel_dk")


# ------------------------------------------------------------------ islands
def skirt(a, role, cx, cy, rx, ry, top, sw, seed, rough=0.22):
    solid_loft(a, role, [ellipse(cx, cy, -3, rx * 1.12, ry * 1.12, 36, seed, rough),
                         ellipse(cx, cy, 0.4, rx, ry, 36, seed, rough),
                         ellipse(cx, cy, top * 0.7, rx * 0.8, ry * 0.8, 36, seed + 1, rough),
                         ellipse(cx, cy, top, rx * 0.45, ry * 0.45, 36, seed + 2, rough)], sw)


with lib.asset("YachtIslandPalm", CAT) as a:
    skirt(a, "Beach", 0, 0, 52, 36, 4.0, "sea_sand", 2)
    skirt(a, "Spit", 40, -14, 22, 11, 1.6, "sea_sand", 8)
    surf(a, "Surf", 0, 0, 52, 36, 2, 0.22)
    blob(a, "MoundA", (-6, 6, 2.6), (24, 17, 6.5), "yacht_hill", seed=1, rough=0.22, floor=1.0)
    blob(a, "MoundB", (14, 8, 2.4), (14, 11, 4.5), "yacht_hill", seed=5, rough=0.22, floor=1.0)
    rnd = random.Random(12)
    for k in range(16):
        x, y = rnd.uniform(-26, 22), rnd.uniform(-2, 18)
        blob(a, f"Bush{k}", (x, y, 7.2 - abs(x + 6) * 0.12 - abs(y - 6) * 0.12), (3.2, 3.0, 2.3),
             "leaf" if k % 2 else "leaf_dk", seed=k, rough=0.3, sub=2)
    spots = [(-28, -12, 16, 5, 3.6), (-22, -18, 13, 6, 4.4), (-34, -2, 19, 4, 3.0), (26, -8, 15, 5, 5.6),
             (32, -2, 12, 6, 0.3), (6, 10, 20, 3, 1.6), (-12, 8, 22, 4, 2.3), (18, 14, 17, 4, 0.8),
             (-4, -20, 12, 7, 4.7)]
    for k, (x, y, h, lean, az) in enumerate(spots):
        palm(a, k, x, y, 2.4, h, lean, az, scale=1.05)
    for k, (x, y, rr) in enumerate(((44, -6, 4), (49, -10, 2.4), (-46, 14, 6), (-50, 6, 3), (-40, 22, 4),
                                    (8, -36, 2.5))):
        blob(a, f"Rock{k}", (x, y, 0.6), (rr, rr * 0.8, rr * 0.75), "sea_rock", seed=20 + k, rough=0.35, sub=2)
    # beach hut with a red hip roof, and a short jetty
    a.rbox("Hut", (3, -20, 2.0), (13, -12, 8.0), "paint_cr", bev=0.15)
    a.rbox("HutDoor", (6.6, -20.25, 2.0), (9.4, -19.9, 6.4), "wood_dk", bev=0.05)
    for x in (4.2, 10.2):
        a.rbox(f"HutWin{int(x)}", (x, -20.2, 4.2), (x + 1.6, -19.9, 6.0), "sea_navy", bev=0.04)
    solid_loft(a, "Roof", [[(1.6, -21.6, 7.8), (14.4, -21.6, 7.8), (14.4, -10.4, 7.8), (1.6, -10.4, 7.8)],
                           [(6.5, -16.1, 12), (9.5, -16.1, 12), (9.5, -15.9, 12), (6.5, -15.9, 12)]], "sea_red")
    for i in range(14):
        a.rbox(f"Plank{i}", (-14, -34 - i * 1.55, 1.3), (-9, -32.6 - i * 1.55, 1.65), "teak", bev=0.05)
    for i in range(4):
        for x in (-13.6, -9.4):
            a.tube(f"Pile{i}x{int(-x)}", (x, -34 - i * 6, -2.5), (x, -34 - i * 6, 2.4), 0.4, 0.4, "wood_dk", seg=7)

with lib.asset("YachtIslandRocky", CAT) as a:
    surf(a, "Surf", 0, 0, 60, 42, 5, 0.3)
    skirt(a, "Base", 0, 0, 60, 42, 6, "sea_rock", 5, 0.3)
    rocks = [(-14, 4, 10, 24, 20, 30), (6, 0, 8, 26, 22, 22), (26, 6, 4, 20, 18, 16), (-34, -6, 3, 18, 14, 14),
             (40, -8, 1, 10, 9, 9), (-48, 6, 0, 9, 8, 8), (-4, -26, 1, 11, 8, 10), (16, 24, 2, 12, 10, 13),
             (58, 24, -1, 6, 5, 9), (-60, -22, -1, 5, 5, 7)]
    for k, (x, y, z, rx, ry, rz) in enumerate(rocks):
        blob(a, f"Crag{k}", (x, y, z), (rx, ry, rz), "sea_stone" if k % 3 == 1 else "sea_rock", seed=40 + k,
             rough=0.34, floor=-3)
        if rz >= 14:  # grass sits on the crag: the same blob shape, only its top
            blob(a, f"Cap{k}", (x, y, z + rz * 0.34), (rx * 0.82, ry * 0.82, rz * 0.78), "yacht_hill", seed=40 + k,
                 rough=0.34, floor=z + rz * 0.72)
    rnd = random.Random(8)
    for k in range(14):
        x, y = rnd.uniform(-26, 14), rnd.uniform(-4, 14)
        z = max(30 * (1.12 - 0.5 * ((x + 14) / 24) ** 2 - 0.5 * ((y - 4) / 20) ** 2) + 6, 16)
        a.tube(f"PineT{k}", (x, y, z - 6), (x, y, z + 1), 0.6, 0.5, "bark", seg=6)
        for i in range(3):
            a.lathe(f"Pine{k}x{i}", [(0, z + i * 2.0), (3.4 - i * 0.8, z + i * 2.0), (0, z + i * 2.0 + 4.2)],
                    "leaf_dk" if k % 2 else "leaf", seg=8, loc=(x, y, 0), smooth=False)
    # white beacon on the east shoulder
    a.lathe("Beacon", [(0, 18), (3.4, 18), (2.3, 36), (0, 36)], "paint_w", seg=16, loc=(28, 6, 0))
    a.lathe("BeaconBand", [(2.75, 26), (2.95, 26), (2.75, 29), (2.55, 29)], "sea_red", seg=16, closed=True,
            loc=(28, 6, 0))
    a.lathe("BeaconLamp", [(0, 36), (1.8, 36), (1.8, 39), (0, 39)], "c_yellow", seg=12, loc=(28, 6, 0))
    a.lathe("BeaconDome", [(0, 39), (2.4, 39), (1.6, 40.6), (0, 41.6)], "sea_red", seg=12, loc=(28, 6, 0))
    a.lathe("BeaconDeck", [(0, 35.4), (3.0, 35.4), (3.0, 36.2), (0, 36.2)], "black", seg=16, loc=(28, 6, 0))


def ridge(a, role, length, depth, height, sw, seed, base=-4):
    """Long mountain: cross-sections along X with a noisy crest."""
    rings, n = [], 28
    for i in range(n + 1):
        t = i / n
        env = max(0.02, math.sin(math.pi * t)) ** 0.6
        h = height * env * (0.72 + 0.55 * noise.noise(Vector((t * 6 + seed, seed, 0))))
        d = depth * env * (0.85 + 0.3 * noise.noise(Vector((t * 4, seed * 2, 1))))
        x = (t - 0.5) * length
        ring = []
        for u, w in ((-1, 0), (-0.68, 0.3), (-0.33, 0.66), (0, 1), (0.36, 0.7), (0.7, 0.34), (1, 0)):
            j = noise.noise(Vector((t * 11 + u * 3, w * 5, seed))) * height * 0.09 * (1 if 0 < w < 1 else 0)
            ring.append((x, u * d / 2, base + max(0, w * h + j - base * w)))
        rings.append(ring)
    verts = [p for r in rings for p in r]
    m = 7
    faces = []
    for i in range(n):
        for j in range(m - 1):
            faces.append((i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1))
        faces.append((i * m + m - 1, (i + 1) * m + m - 1, (i + 1) * m, i * m))
    faces += [tuple(range(m)), tuple(range(n * m, n * m + m))[::-1]]
    mesh(a, role, verts, faces, sw)


with lib.asset("YachtIslandRange", CAT) as a:
    ridge(a, "Back", 560, 110, 95, "yacht_hill_far", 3)
    a.lib  # front ridge sits inside the back one's footprint
    bm_before = len(a.parts)
    ridge(a, "Front", 380, 80, 46, "yacht_hill", 9)
    for ob in a.parts[bm_before:]:
        ob.location = (-40, -48, 0)
    for k, (x, y) in enumerate(((-150, -86), (-96, -90), (-30, -88), (30, -84), (92, -76))):
        a.rbox(f"House{k}", (x, y, -1), (x + 11, y + 9, 8 + k % 2 * 3), "paint_w", bev=0.3)
        solid_loft(a, f"HRoof{k}", [[(x - 1, y - 1, 7.8 + k % 2 * 3), (x + 12, y - 1, 7.8 + k % 2 * 3),
                                     (x + 12, y + 10, 7.8 + k % 2 * 3), (x - 1, y + 10, 7.8 + k % 2 * 3)],
                                    [(x + 4, y + 4, 13 + k % 2 * 3), (x + 7, y + 4, 13 + k % 2 * 3),
                                     (x + 7, y + 5, 13 + k % 2 * 3), (x + 4, y + 5, 13 + k % 2 * 3)]], "sea_red")
    skirt(a, "Shore", -40, -66, 205, 34, 2.0, "sea_sand", 4, 0.3)

with lib.asset("YachtRockStack", CAT) as a:
    for k, (x, y, z, rx, ry, rz) in enumerate(((0, 0, 4, 7, 6, 17), (9, -4, 1, 6, 5, 7), (-10, 3, 0, 5, 5, 5),
                                               (4, 9, 0, 4, 3, 4), (-4, -10, -0.5, 2.5, 2.5, 2.5))):
        blob(a, f"Rock{k}", (x, y, z), (rx, ry, rz), "sea_rock", seed=80 + k, rough=0.35, floor=-3)
    for k, (x, y, rr) in enumerate(((0, 0, 11), (9, -4, 8), (-10, 3, 7))):
        solid_loft(a, f"Surf{k}", [ellipse(x, y, -0.4, rr, rr * 0.8, 16, k, 0.4),
                                   ellipse(x, y, 0.35, rr * 0.8, rr * 0.62, 16, k, 0.4)], "yacht_foam")


# ------------------------------------------------------------------ boats (bow toward +X, z = 0 waterline)
def hull_shape(a, role, ln, beam, free, sw, x0=0.0, draft=1.5, sheer=0.25):
    rings = []
    for i in range(11):
        t = i / 10
        w = beam / 2 * (1 - max(0, t - 0.45) ** 2 / 0.3025 * 0.97) * (0.86 + 0.14 * min(1, t * 4))
        top = free * (1 + sheer * (t - 0.4) ** 2 * 4)
        x = x0 + (t - 0.5) * ln
        rings.append([(x, -w, top), (x, -w * 0.9, 0.2), (x, -w * 0.45, -draft), (x, w * 0.45, -draft),
                      (x, w * 0.9, 0.2), (x, w, top)])
    solid_loft(a, role, rings, sw)


with lib.asset("YachtSailboatFar", CAT) as a:
    hull_shape(a, "Hull", 40, 11, 3.4, "paint_w")
    hull_shape(a, "Stripe", 40.3, 11.2, 1.3, "sea_navy", draft=1.6, sheer=0.1)
    a.rbox("Cabin", (-10, -3, 3.0), (4, 3, 5.6), "paint_w", bev=0.5, seg=2)
    a.rbox("CabinWin", (-8, -3.1, 4.0), (2, 3.1, 4.8), "sea_navy", bev=0.1)
    a.tube("Mast", (3, 0, 3), (3, 0, 54), 0.45, 0.3, "chrome", seg=8)
    a.tube("Boom", (3, 0, 9), (-16, 0, 9), 0.3, 0.25, "chrome", seg=8)
    for role, pts in (("Main", [(2.7, 9.2), (-15.6, 9.2), (-10, 22), (-4.5, 37), (2.7, 53)]),
                      ("Jib", [(3.6, 50), (19.3, 4.2), (6, 7.5), (4.2, 25)])):
        n = len(pts)
        verts = [(x, y, z) for y in (-0.12, 0.12) for x, z in pts]
        faces = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        mesh(a, role, verts, faces, "sea_canvas")
    a.tube("Stay", (3, 0, 53), (20, 0, 4.2), 0.08, 0.08, "steel_dk", seg=5)
    a.tube("BackStay", (3, 0, 53), (-19.5, 0, 3.6), 0.08, 0.08, "steel_dk", seg=5)
    a.rbox("Flag", (3.1, -0.08, 50.5), (7, 0.08, 53), "sea_red", bev=0.02)

with lib.asset("YachtSpeedboatFar", CAT) as a:
    hull_shape(a, "Hull", 26, 9, 3.0, "paint_w", draft=1.0)
    hull_shape(a, "Stripe", 26.3, 9.2, 1.2, "sea_red", draft=1.1, sheer=0.1)
    a.rbox("Deck", (-8, -3.4, 2.6), (3, 3.4, 4.2), "paint_w", bev=0.7, seg=2)
    a.rbox("Screen", (0.4, -3.0, 4.0), (2.4, 3.0, 5.8), "sea_navy", bev=0.4, taper=(0.5, 0.85))
    a.rbox("Seat", (-7, -2.6, 4.0), (-4.5, 2.6, 5.4), "sea_canvas", bev=0.4, seg=2)
    a.rbox("Engine", (-14.6, -1.2, 0.2), (-12.6, 1.2, 3.4), "black", bev=0.35, seg=2)
    rnd = random.Random(5)
    for i in range(26):
        t = i / 25
        fleck(a, f"Wake{i}", -13 - 46 * t, rnd.uniform(-1, 1) + (1 if i % 2 else -1) * (2 + 9 * t),
              3.0 - 2.0 * t, 1.4 - 0.9 * t, 90 + i, z=0.55)

with lib.asset("YachtCargoShipFar", CAT) as a:
    hull_shape(a, "Hull", 260, 38, 16, "sea_navy", draft=4, sheer=0.12)
    hull_shape(a, "Boot", 261, 38.6, 3.2, "sea_red", draft=4.2, sheer=0.02)
    a.rbox("House", (-116, -14, 15), (-90, 14, 46), "paint_w", bev=0.8)
    a.rbox("Bridge", (-112, -18, 40), (-94, 18, 47), "paint_w", bev=0.8)
    a.rbox("BridgeWin", (-112.2, -18.2, 42.5), (-93.8, 18.2, 45), "black", bev=0.1)
    a.lathe("Funnel", [(0, 44), (5, 44), (4.4, 58), (0, 58)], "sea_red", seg=14, loc=(-108, 0, 0))
    rnd = random.Random(2)
    cols = ("sea_red", "sea_aqua", "c_yellow", "paint_w", "orange", "c_blue")
    i = 0
    for x in range(-82, 84, 22):
        for z in range(rnd.randint(2, 3)):
            for y in (-16, -5.4, 5.2):
                a.rbox(f"Box{i}", (x, y, 15 + z * 8.4), (x + 20.5, y + 10.4, 23.2 + z * 8.4),
                       cols[rnd.randrange(len(cols))], bev=0.25)
                i += 1
    a.tube("ForeMast", (106, 0, 18), (106, 0, 36), 0.8, 0.6, "paint_w", seg=8)


# ------------------------------------------------------------------ wildlife
def bird_wing(a, role, s, pts, sw):
    """pts: (spread, fore edge x, chord, z) stations from shoulder to tip."""
    rings = []
    for y, x, ch, z in pts:
        rings.append([(x, s * y, z), (x - ch * 0.4, s * y, z + ch * 0.07), (x - ch, s * y, z),
                      (x - ch * 0.4, s * y, z - ch * 0.05)])
    solid_loft(a, role, rings, sw)


def gull_body(a, z):
    body = [(-1.25, 0.04, 0.02), (-0.9, 0.2, 0.14), (-0.3, 0.38, 0.34), (0.35, 0.34, 0.33), (0.7, 0.22, 0.26),
            (0.98, 0.24, 0.27), (1.2, 0.15, 0.16), (1.28, 0.05, 0.05)]
    rings = []
    for x, ry, rz in body:
        rings.append([(x, math.cos(t) * ry, z + math.sin(t) * rz + (0.1 if x > 0.6 else 0))
                      for t in (math.tau * i / 10 for i in range(10))])
    solid_loft(a, "Body", rings, "paint_w", smooth=True)
    a.tube("Beak", (1.2, 0, z + 0.1), (1.62, 0, z + 0.03), 0.09, 0.03, "c_yellow", seg=7)
    for s in (-1, 1):
        a.tube(f"Eye{s + 1}", (1.02, s * 0.2, z + 0.2), (1.04, s * 0.26, z + 0.2), 0.045, 0.045, "black", seg=6)
    solid_loft(a, "Tail", [[(-0.9, -0.16, z + 0.05), (-0.9, 0.16, z + 0.05), (-0.9, 0.16, z - 0.03),
                            (-0.9, -0.16, z - 0.03)],
                           [(-1.75, -0.42, z + 0.02), (-1.75, 0.42, z + 0.02), (-1.75, 0.42, z - 0.02),
                            (-1.75, -0.42, z - 0.02)]], "paint_w")


for name, st in (("YachtGullGlide", [(0.25, 0.45, 0.85, 0.75), (1.3, 0.62, 0.78, 1.1), (2.1, 0.45, 0.55, 1.05),
                                     (3.1, -0.15, 0.14, 0.95)]),
                 ("YachtGullFlap", [(0.25, 0.45, 0.85, 0.75), (1.1, 0.6, 0.78, 1.6), (1.85, 0.4, 0.55, 2.05),
                                    (2.6, -0.15, 0.14, 2.5)])):
    with lib.asset(name, CAT) as a:
        gull_body(a, 0.6)
        for s in (-1, 1):
            bird_wing(a, f"Wing{s + 1}", s, [(y, x, c, z - 0.05) for y, x, c, z in st[:3]], "steel")
            y0, x0, c0, z0 = st[2]
            y1, x1, c1, z1 = st[3]
            bird_wing(a, f"Tip{s + 1}", s, [(y0 - 0.05, x0, c0, z0 - 0.05), (y1, x1, c1, z1 - 0.05)], "black")

with lib.asset("YachtGullPerched", CAT) as a:
    gull_body(a, 1.05)
    for s in (-1, 1):
        blob(a, f"Wing{s + 1}", (-0.35, s * 0.31, 1.17), (0.85, 0.13, 0.25), "steel", seed=s + 2, rough=0.05, sub=2)
        a.tube(f"Tip{s + 1}", (-1.0, s * 0.22, 1.18), (-1.8, s * 0.08, 1.12), 0.1, 0.02, "black", seg=7)
        a.tube(f"Leg{s + 1}", (0.05, s * 0.16, 0.02), (0.0, s * 0.16, 0.85), 0.055, 0.055, "orange", seg=7)
        a.rbox(f"Foot{s + 1}", (-0.1, s * 0.16 - 0.14, 0), (0.34, s * 0.16 + 0.14, 0.07), "orange", bev=0.02)

with lib.asset("YachtDolphin", CAT) as a:
    rings = []
    for i in range(13):
        t = i / 12
        x = (t - 0.5) * 9
        z = 3.2 * math.sin(math.pi * (0.1 + 0.8 * t)) - 0.6
        r = [0.12, 0.3, 0.55, 0.78, 0.92, 0.98, 0.95, 0.85, 0.68, 0.55, 0.3, 0.17, 0.07][::-1][i]
        rings.append([(x, math.cos(u) * r * 0.85, z + math.sin(u) * r) for u in
                      (math.tau * k / 10 for k in range(10))])
    solid_loft(a, "Body", rings, "yacht_dolphin", smooth=True)

    def fin(role, pts, th, sw="yacht_dolphin"):
        n = len(pts)
        verts = [(x, y + d, z) for d in (-th, th) for x, y, z in pts]
        faces = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        mesh(a, role, verts, faces, sw)

    fin("Dorsal", [(0.9, 0, 3.2), (-0.1, 0, 4.4), (-0.6, 0, 4.35), (-0.5, 0, 3.2)], 0.09)
    for s in (-1, 1):
        fin(f"Flipper{s + 1}", [(1.7, s * 0.6, 2.2), (0.6, s * 1.7, 1.1), (0.9, s * 0.7, 2.0)], 0.07)
        solid_loft(a, f"Fluke{s + 1}", [[(-4.2, 0, 0.55), (-4.6, 0, 0.45), (-4.2, 0, 0.3), (-3.9, 0, 0.45)],
                                        [(-4.9, s * 1.3, 0.2), (-5.3, s * 1.3, 0.12), (-5.1, s * 1.3, 0.05),
                                         (-4.8, s * 1.3, 0.12)]], "yacht_dolphin")


# ------------------------------------------------------------------ nautical dressing (front -Y, wall pivot)
with lib.asset("YachtLifeRing", CAT, pivot="wall") as a:
    def torus(role, R0, r, a0, a1, sw, n=8):
        rings = []
        for i in range(n + 1):
            t = a0 + (a1 - a0) * i / n
            c = Vector((math.cos(t), 0, math.sin(t)))
            rings.append([tuple(c * (R0 + r * math.cos(u)) + Vector((0, r * math.sin(u) * 0.8, 1.6)))
                          for u in (math.tau * k / 10 for k in range(10))])
        solid_loft(a, role, rings, sw, smooth=True)

    for q in range(4):
        a0 = R(45 + q * 90)
        torus(f"Seg{q}", 1.2, 0.34, a0, a0 + R(90), "orange" if q % 2 else "paint_w")
        torus(f"Band{q}", 1.2, 0.37, a0 - R(4), a0 + R(4), "sea_navy", n=2)
    pts = []
    for q in range(5):
        t = R(45 + q * 90)
        pts.append((math.cos(t) * 1.52, -0.05, 1.6 + math.sin(t) * 1.52))
        if q < 4:
            tm = t + R(45)
            pts.append((math.cos(tm) * 1.68, -0.05, 1.6 + math.sin(tm) * 1.68))
    a.sweep("Line", pts, 0.05, "sea_canvas")
    a.rbox("Hook", (-0.14, 0.05, 2.7), (0.14, 0.34, 3.0), "chrome", bev=0.03)


def picture(name, w, h, paint):
    with lib.asset(name, CAT, pivot="wall") as a:
        hw = w / 2
        for role, lo, hi in (("T", (-hw, -0.14, h - 0.22), (hw, 0.06, h)), ("B", (-hw, -0.14, 0), (hw, 0.06, 0.22)),
                             ("L", (-hw, -0.13, 0.15), (-hw + 0.22, 0.05, h - 0.15)),
                             ("Rt", (hw - 0.22, -0.13, 0.15), (hw, 0.05, h - 0.15))):
            a.rbox("Frame" + role, lo, hi, "walnut", bev=0.05)
        a.rbox("Mat", (-hw + 0.15, -0.03, 0.15), (hw - 0.15, 0.06, h - 0.15), "paint_w", bev=0.01)
        paint(a, hw, h)


def poly(a, role, pts, y, sw, th=0.032):
    n = len(pts)
    verts = [(x, yy, z) for yy in (y - th, y + th) for x, z in pts]
    faces = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    mesh(a, role, verts, faces, sw)


def paint_sail(a, hw, h):
    poly(a, "Sky", [(-hw + 0.4, 0.4), (hw - 0.4, 0.4), (hw - 0.4, h - 0.4), (-hw + 0.4, h - 0.4)], -0.05,
         "yacht_sea_sky")
    poly(a, "Sea", [(-hw + 0.4, 0.4), (hw - 0.4, 0.4), (hw - 0.4, 1.2), (0.6, 1.3), (-0.5, 1.15),
                    (-hw + 0.4, 1.28)], -0.075, "yacht_water")
    poly(a, "Hull", [(-0.9, 1.02), (0.8, 1.02), (1.1, 1.38), (-1.1, 1.38)], -0.1, "walnut")
    poly(a, "Main", [(-0.05, 1.44), (-1.0, 1.52), (-0.05, h - 0.45)], -0.1, "paint_w")
    poly(a, "Jib", [(0.1, 1.44), (0.95, 1.5), (0.1, h - 0.65)], -0.1, "sea_red")
    poly(a, "Head", [(1.2, 1.3), (hw - 0.4, 1.25), (hw - 0.4, 1.85), (1.75, 1.6)], -0.095, "yacht_hill")


def paint_chart(a, hw, h):
    poly(a, "Sea", [(-hw + 0.35, 0.35), (hw - 0.35, 0.35), (hw - 0.35, h - 0.35), (-hw + 0.35, h - 0.35)],
         -0.05, "yacht_sea_sky")
    for k, (cx, cz, r) in enumerate(((-1.1, 1.0, 0.5), (0.9, 1.65, 0.42), (1.45, 0.8, 0.22), (-0.2, 1.9, 0.18))):
        poly(a, f"Isle{k}", [(cx + math.cos(t) * r * (1 + 0.3 * math.sin(3 * t + k)),
                              cz + math.sin(t) * r * 0.7) for t in (math.tau * i / 10 for i in range(10))],
             -0.075, "sea_sand")
    for k in range(7):
        t = k / 6
        x, z = -0.55 + 1.05 * t, 1.05 + 0.5 * t + 0.18 * math.sin(t * 6)
        poly(a, f"Dot{k}", [(x - 0.05, z - 0.04), (x + 0.05, z - 0.04), (x + 0.05, z + 0.04),
                            (x - 0.05, z + 0.04)], -0.085, "sea_red")
    for k in range(4):
        t = math.tau * k / 4
        poly(a, f"Rose{k}", [(1.35 + math.cos(t) * 0.36, 2.1 + math.sin(t) * 0.36),
                             (1.35 + math.cos(t + 1.57) * 0.08, 2.1 + math.sin(t + 1.57) * 0.08),
                             (1.35, 2.1),
                             (1.35 + math.cos(t - 1.57) * 0.08, 2.1 + math.sin(t - 1.57) * 0.08)], -0.09, "sea_navy")


picture("YachtPaintingSail", 3.6, 2.9, paint_sail)
picture("YachtPaintingChart", 4.2, 2.8, paint_chart)

with lib.asset("YachtFender", CAT) as a:
    a.lathe("Body", [(0, 0), (0.3, 0.05), (0.55, 0.35), (0.55, 2.0), (0.3, 2.35), (0, 2.4)], "paint_w", seg=16)
    for z in (0.3, 2.1):
        a.lathe(f"Cap{int(z)}", [(0.45, z - 0.22), (0.585, z - 0.15), (0.585, z + 0.1), (0.45, z + 0.18)],
                "sea_navy", seg=16, closed=True)
    a.sweep("Eye", [(-0.12, 0, 2.3), (-0.1, 0, 2.6), (0.1, 0, 2.6), (0.12, 0, 2.3)], 0.06, "sea_navy")
    a.tube("Rope", (0, 0, 2.6), (0, 0, 4.2), 0.05, 0.05, "sea_canvas", seg=6)

lib.finish()
