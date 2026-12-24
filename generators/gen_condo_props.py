"""Ocean Condo props (Ocean map pack): a light, modern beachfront condo after a work van fell through the roof.

Everything ordinary that already suits the place (toilets, range, fridge, washer, sofa, lamps...) is reused from
the library; this family holds the fitted kitchen, the coastal pieces and the storm damage.

Style: clean realistic, light oak (birch), white quartz, aqua and navy accents, linen soft goods.
Scale: the plan is 1 ft = 1.5 studs for footprints; heights follow CONVENTIONS.md (counter 3.6, seats ~1.7), so
the reused library appliances line up.
Fitted sizes: CondoCounterLeft / Right flank a 3.0-wide RangeA; CondoIsland has a 2.48-wide slot for DishwasherA.
Front = -Y everywhere.
"""
import math
import os
import random
import sys

import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
from lib_common import Library, R, smooth_profile  # noqa: E402
from cafe_geo import add_box, mesh, prism  # noqa: E402
from gen_upholstery import put, soft_box  # noqa: E402

CAT = "Condo"
TOP = 3.6


# ------------------------------------------------------------------ helpers
def box(a, role, c, size, sw, bev=0.03, seg=1, rot=(0, 0, 0), keep=False, taper=None):
    """rbox by centre-bottom (x, y, z0) and (w, d, h)."""
    x, y, z = c
    w, d, h = size
    return a.rbox(role, (x - w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z + h), sw, bev=bev, seg=seg, rot=rot,
                  keep=keep, taper=taper)


def move(a, n0, m):
    """Apply matrix m to every part added since index n0."""
    for ob in a.parts[n0:]:
        ob.matrix_basis = m @ ob.matrix_basis


def ground(a, n0, z=0.0):
    """Drop the parts added since n0 so their lowest point sits at z."""
    lo = min((ob.matrix_basis @ v.co).z for ob in a.parts[n0:] for v in ob.data.vertices)
    move(a, n0, T(0, 0, z - lo))


def T(x, y, z):
    return Matrix.Translation((x, y, z))


def rot(deg, axis):
    return Matrix.Rotation(R(deg), 4, axis)


def pull(a, role, p0, p1, sw="blk_metal", out=0.1):
    """Slim bar handle standing off a -Y front, from p0 to p1 (on the face)."""
    p0, p1 = Vector(p0), Vector(p1)
    o = Vector((0, -out, 0))
    a.tube(role, p0 + o, p1 + o, 0.028, 0.028, sw, seg=8)
    d = (p1 - p0) * 0.12
    for k, p in enumerate((p0 + d, p1 - d)):
        a.tube(f"{role}P{k}", p - o * 0.3, p + o, 0.02, 0.02, sw, seg=6)


def rrect(w, d, r, n=5):
    """Rounded rectangle outline, counter-clockwise."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180),
                       (w / 2 - r, -d / 2 + r, 270)):
        for k in range(n + 1):
            t = R(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


def loft(a, role, rings, sw, keep=False, cap=(True, True), **kw):
    """rings: lists of equal-length 3D point loops."""
    def build(bm):
        rows = [[bm.verts.new(p) for p in ring] for ring in rings]
        n = len(rows[0])
        for A, B in zip(rows, rows[1:]):
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((A[i], A[j], B[j], B[i]))
        if cap[0]:
            bm.faces.new(list(reversed(rows[0])))
        if cap[1]:
            bm.faces.new(rows[-1])
    bm = bmesh.new()
    build(bm)
    return a._finish(role, bm, sw, keep=keep, **kw)


def chunk(a, role, c, size, sw, rng, n=11, rot_=(0, 0, 0), keep=False):
    """Broken flat slab: irregular polygon with thickness, snapped (bevelled) edges."""
    w, d, h = size
    pts = []
    for k in range(n):
        t = math.tau * (k + rng.uniform(-0.3, 0.3)) / n
        r = rng.uniform(0.62, 1.0) if n > 5 else rng.uniform(0.75, 1.0)
        pts.append((w / 2 * r * math.cos(t), d / 2 * r * math.sin(t)))
    rings = [[(x * s, y * s, z) for x, y in pts] for s, z in ((0.95, -h / 2), (1, -h * 0.3), (0.97, h / 2))]
    ob = loft(a, role, rings, sw, keep=keep)
    ob.location = c
    ob.rotation_euler = [R(v) for v in rot_]
    return ob


def splinter(a, role, p, d, length, r, sw, rng):
    """Flat wood sliver from p along d, tapering to a point."""
    d = Vector(d).normalized()
    side = d.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 0.05 else Vector((1, 0, 0))
    up = side.cross(d)
    p = Vector(p)
    q = p + d * length + side * rng.uniform(-0.12, 0.12) * length
    ring = lambda c, s: [c + side * r * s + up * r * 0.5 * s, c - side * r * s + up * r * 0.5 * s,
                         c - side * r * s - up * r * 0.5 * s, c + side * r * s - up * r * 0.5 * s]
    return loft(a, role, [ring(p, 1), ring(p.lerp(q, 0.5), 0.75), ring(q, 0.06)], sw)


def dust(a, role, w, d, h, sw, rng, seg=18):
    """Low lumpy heap that grounds a pile of debris."""
    ph = [rng.uniform(0, 6.28) for _ in range(3)]
    rings = []
    for f, z in ((1.0, 0.0), (0.93, 0.25), (0.7, 0.62), (0.4, 0.9), (0.14, 1.0)):
        ring = []
        for k in range(seg):
            t = math.tau * k / seg
            w_ = 1 + 0.13 * math.sin(3 * t + ph[0]) + 0.08 * math.sin(5 * t + ph[1])
            ring.append((w / 2.3 * f * w_ * math.cos(t), d / 2.3 * f * w_ * math.sin(t),
                         z * h * (1 + 0.15 * math.sin(2 * t + ph[2]) * f)))
        rings.append(ring)
    return loft(a, role, rings, sw)


def folded(a, role, x, y, z, w, d, sws, h=0.17):
    """Stack of folded towels / linen: soft slabs with a visible front fold."""
    for k, sw in enumerate(sws):
        box(a, f"{role}{k}", (x, y, z + k * h), (w - 0.05 * (k % 2), d, h + 0.01), sw, bev=0.055)


def rolled(a, role, x, y, z, r, length, sw, sw2="bed_w"):
    """Rolled towel lying front-to-back (-Y end shows the roll)."""
    a.lathe(role, [(0, 0), (r * 0.85, 0), (r, 0.06), (r, length - 0.06), (r * 0.85, length), (0, length)], sw, seg=12,
            loc=(x, y - length / 2, z + r), rot=(R(-90), 0, 0))
    a.lathe(role + "Sp", [(r * 0.42, -0.012), (r * 0.6, -0.012), (r * 0.6, 0.02), (r * 0.42, 0.02)], sw2, seg=12,
            loc=(x, y - length / 2, z + r), rot=(R(-90), 0, 0), closed=True)


def bottle(a, role, x, y, z, r, h, sw, cap="trim"):
    a.lathe(role, [(0, 0), (r * 0.92, 0), (r, 0.04), (r, h * 0.68), (r * 0.45, h * 0.8), (0, h * 0.8)], sw, seg=10,
            loc=(x, y, z))
    a.tube(role + "Cap", (x, y, z + h * 0.78), (x, y, z + h), r * 0.42, r * 0.36, cap, seg=8)


def basket(a, role, x, y, z, w, d, h, sw="wicker", band="canvas"):
    """Open woven basket: ribbed walls, rolled rim, liner."""
    n = 4
    rings = []
    for k in range(n * 2 + 1):
        f = k / (n * 2)
        g = 0.9 + 0.1 * f + (0.02 if k % 2 else 0)
        rings.append([(x + px * g, y + py * g, z + h * f) for px, py in rrect(w, d, min(w, d) * 0.18, 2)])
    rings += [[(x + px * 0.9, y + py * 0.9, zz) for px, py in rrect(w, d, min(w, d) * 0.18, 2)]
              for zz in (z + h, z + h * 0.8)]
    loft(a, role, rings, sw)
    folded(a, role + "In", x, y, z + h * 0.72, w * 0.78, d * 0.75, [band, "bed_w"], h=h * 0.16)


# ------------------------------------------------------------------ kitchen
def cab_front(a, tag, x0, x1, yf, z0, z1, kind, sw):
    """Slab fronts on a carcass: 'door', 'pair' or 'drawers'. yf = carcass face."""
    g = 0.025
    if kind == "drawers":
        hs = [0.24, 0.38, 0.38]
        z = z1
        for k, f in enumerate(hs):
            h = (z1 - z0) * f
            a.rbox(f"{tag}D{k}", (x0 + g, yf - 0.09, z - h + g), (x1 - g, yf + 0.02, z - g), sw, bev=0.018)
            m, hw = (x0 + x1) / 2, (x1 - x0) * 0.25
            pull(a, f"{tag}P{k}", (m - hw, yf - 0.09, z - 0.2), (m + hw, yf - 0.09, z - 0.2))
            z -= h
        return
    xs = [x0, x1] if kind == "door" else [x0, (x0 + x1) / 2, x1]
    for k in range(len(xs) - 1):
        a.rbox(f"{tag}D{k}", (xs[k] + g, yf - 0.09, z0 + g), (xs[k + 1] - g, yf + 0.02, z1 - g), sw, bev=0.018)
        px = xs[k + 1] - 0.16 if k == 0 else xs[k] + 0.16
        pull(a, f"{tag}P{k}", (px, yf - 0.09, z1 - 0.95), (px, yf - 0.09, z1 - 0.2))


def counter(lib, name, W, mods, blind=0.0, notes=""):
    """Wall run, depth 2.85, back at y = +1.425. blind = width at the left end hidden in the corner."""
    D = 2.85
    hw, yb, yf = W / 2, D / 2, -D / 2 + 0.22
    with lib.asset(name, CAT, notes=notes) as a:
        a.rbox("Toe", (-hw + 0.02 + blind * 0.9, yf + 0.25, 0), (hw - 0.02, yb, 0.36), "wood_dk", bev=0.0)
        a.rbox("Carcass", (-hw, yf, 0.34), (hw, yb, 3.42), "birch", bev=0.015)
        a.rbox("Top", (-hw, -D / 2, 3.4), (hw, yb, TOP), "quartz", bev=0.03, seg=2)
        a.rbox("Upstand", (-hw, yb - 0.09, TOP - 0.02), (hw, yb, TOP + 0.55), "quartz", bev=0.02)
        x = -hw + blind
        s = (W - blind) / sum(w for _k, w in mods)
        for k, (kind, w) in enumerate(mods):
            cab_front(a, f"M{k}", x, x + w * s, yf, 0.38, 3.34, kind, "birch")
            x += w * s


def island(lib):
    """9 x 4.13 island: sink and dishwasher on the work side (-Y), knee overhang on the living side (+Y)."""
    W, D = 9.0, 4.12
    hw, hd = W / 2, D / 2
    yf, yb = -hd + 0.2, 1.25
    s0, s1 = 1.275, 3.755     # dishwasher slot
    cx, cy, cw, cd = -1.85, -0.35, 2.7, 1.7   # sink cut-out
    with lib.asset("CondoIsland", CAT, notes="DishwasherA goes in the slot: centre x = +2.515, front face at the cabinet "
                   "fronts (-Y). CleanSink = the basin.") as a:
        z0, z1 = 0.34, 3.42
        a.rbox("Toe", (-hw + 0.2, yf + 0.25, 0), (s0 - 0.05, yb - 0.15, 0.36), "wood_dk")
        a.rbox("ToeR", (s1 + 0.05, yf + 0.25, 0), (hw - 0.2, yb - 0.15, 0.36), "wood_dk")
        # body round the sink void and the dishwasher slot
        sx0, sx1 = cx - cw / 2 - 0.12, cx + cw / 2 + 0.12
        for tag, lo, hi in (("BodyL", (-hw + 0.17, yf, z0), (sx0, yb, z1)),
                            ("BodySink", (sx0 - 0.01, yf, z0), (sx1 + 0.01, yb, 2.3)),
                            ("Apron", (sx0 - 0.01, yf, 2.28), (sx1 + 0.01, yf + 0.1, z1)),
                            ("BodyR", (sx1, yf, z0), (s0, yb, z1)),
                            ("SlotBack", (s0 - 0.01, 0.95, z0), (s1 + 0.01, yb, z1)),
                            ("BodyEnd", (s1, yf, z0), (hw - 0.17, yb, z1))):
            a.rbox(tag, lo, hi, "sea_aqua", bev=0.0)
        cab_front(a, "F1", -hw + 0.2, sx0, yf, 0.38, 3.34, "drawers", "sea_aqua")
        cab_front(a, "F2", sx0, sx1, yf, 0.38, 3.34, "pair", "sea_aqua")
        cab_front(a, "F3", sx1, s0, yf, 0.38, 3.34, "door", "sea_aqua")
        # living side: upright boards with shadow gaps
        n = 14
        x0, x1 = -hw + 0.2, hw - 0.2
        for k in range(n):
            xa = x0 + (x1 - x0) * k / n
            a.rbox(f"Slat{k}", (xa + 0.02, yb - 0.02, 0.3), (xa + (x1 - x0) / n - 0.02, yb + 0.07, 3.41), "sea_aqua",
                   bev=0.025)
        # quartz: waterfall ends, top in four slabs round the sink
        for sd in (-1, 1):
            a.rbox(f"Fall{sd}", (min(sd * hw, sd * (hw - 0.2)), -hd, 0), (max(sd * hw, sd * (hw - 0.2)), hd, 3.41),
                   "quartz", bev=0.02)
        tx0, tx1, ty0, ty1 = cx - cw / 2, cx + cw / 2, cy - cd / 2, cy + cd / 2
        for k, (lo, hi) in enumerate((((-hw, -hd), (tx0, hd)), ((tx1, -hd), (hw, hd)), ((tx0, -hd), (tx1, ty0)),
                                      ((tx0, ty1), (tx1, hd)))):
            a.rbox(f"Top{k}", (*lo, 3.4), (*hi, TOP), "quartz")
        # basin: one formed shell
        rr = lambda w, d, z, r: [(cx + x, cy + y, z) for x, y in rrect(w, d, r, 3)]
        loft(a, "CleanSink", [rr(cw + 0.12, cd + 0.12, 3.41, 0.1), rr(cw - 0.04, cd - 0.04, 3.41, 0.12),
                              rr(cw - 0.1, cd - 0.1, 2.65, 0.16), rr(cw - 0.4, cd - 0.4, 2.52, 0.2),
                              rr(0.3, 0.3, 2.49, 0.14)], "steel", cap=(False, True), recalc=False)
        a.lathe("Drain", [(0, 0.03), (0.1, 0.03), (0.13, 0.05), (0.17, 0.05), (0.18, 0), (0, 0)], "steel_dk", seg=16,
                loc=(cx, cy, 2.48))
        fy = ty1 + 0.22
        a.lathe("FBase", [(0, 0), (0.15, 0), (0.15, 0.05), (0.09, 0.1), (0, 0.1)], "blk_metal", seg=16,
                loc=(cx, fy, TOP - 0.01))
        a.sweep("Faucet", [(cx, fy, TOP), (cx, fy, TOP + 1.05), (cx, fy - 0.38, TOP + 1.45), (cx, fy - 0.78, TOP + 1.1),
                           (cx, fy - 0.8, TOP + 0.85)], 0.055, "blk_metal", res=6)
        a.tube("Lever", (cx + 0.03, fy, TOP + 0.3), (cx + 0.36, fy - 0.03, TOP + 0.42), 0.035, 0.025, "blk_metal", seg=8)
        a.lathe("Soap", [(0, 0), (0.12, 0), (0.13, 0.03), (0.13, 0.4), (0.05, 0.47), (0.05, 0.56), (0, 0.56)],
                "sea_navy", seg=12, loc=(cx + 0.95, fy, TOP - 0.01))
        a.tube("SoapN", (cx + 0.95, fy + 0.02, TOP + 0.56), (cx + 0.95, fy - 0.2, TOP + 0.6), 0.03, 0.025, "blk_metal", seg=6)


def dual_bin(lib):
    """Pull-up pedal bin with two compartments: trash + recycling."""
    W, D, H = 3.2, 1.9, 2.75
    with lib.asset("CondoDualBin", CAT, notes="Bin for trash runs (left trash, right recycling).") as a:
        loft(a, "Base", [[(x, y, z) for x, y in rrect(W * s, D * s, 0.24, 4)] for s, z in ((0.96, 0), (1, 0.04), (1, 0.24))],
             "black")
        loft(a, "Body", [[(x, y, z) for x, y in rrect(W * 0.985 * s, D * 0.985 * s, 0.24, 4)]
                         for s, z in ((1, 0.22), (1, H - 0.34), (0.99, H - 0.3))], "steel")
        for sd, sw in ((-1, "black"), (1, "bin_rec")):
            cx = sd * W / 4
            loft(a, f"Lid{sd}", [[(cx + x, y, z) for x, y in rrect(W / 2 * s - 0.03, D * s, 0.2, 4)]
                                 for s, z in ((1, H - 0.31), (1, H - 0.14), (0.95, H - 0.05), (0.8, H))], sw)
            box(a, f"Pedal{sd}", (cx, -D / 2 - 0.09, 0.07), (0.62, 0.34, 0.07), "steel_dk", bev=0.02)
            box(a, f"Tag{sd}", (cx, -D / 2 + 0.005, H - 0.75), (0.5, 0.03, 0.2), "paint_w" if sd < 0 else "bin_rec", bev=0.008)
        box(a, "Split", (0, -D / 2 + 0.01, 0.3), (0.03, 0.02, H - 0.7), "steel_dk", bev=0)


# ------------------------------------------------------------------ dining, living
def dining_table(lib):
    W, D, H = 9.0, 4.5, 3.3
    with lib.asset("CondoDiningTable", CAT, collision="Default") as a:
        for k in range(5):
            y0 = -D / 2 + D * k / 5
            a.rbox(f"Plank{k}", (-W / 2 + 0.52, y0 + 0.008, H - 0.24), (W / 2 - 0.52, y0 + D / 5 - 0.008, H), "birch", bev=0.025)
        for sd in (-1, 1):
            a.rbox(f"Bread{sd}", (min(sd * W / 2, sd * (W / 2 - 0.53)), -D / 2, H - 0.25),
                   (max(sd * W / 2, sd * (W / 2 - 0.53)), D / 2, H + 0.005), "birch", bev=0.035)
            x = sd * 3.0
            box(a, f"Foot{sd}", (x, 0, 0), (0.42, 3.1, 0.3), "paint_w", bev=0.07)
            box(a, f"Head{sd}", (x, 0, H - 0.5), (0.4, 3.3, 0.28), "paint_w", bev=0.05)
            for s2 in (-1, 1):   # splayed legs
                n0 = len(a.parts)
                a.rbox(f"Leg{sd}{s2}", (-0.17, -0.2, -0.05), (0.17, 0.2, 2.65), "paint_w", bev=0.04)
                move(a, n0, T(x, s2 * 1.05, 0.25) @ rot(s2 * 12, "X"))
        box(a, "Stretcher", (0, 0, 1.35), (6.0, 0.24, 0.42), "paint_w", bev=0.04)
        for sd in (-1, 1):
            box(a, f"Cross{sd}", (sd * 3.0, 0, 1.3), (0.3, 1.75, 0.5), "paint_w", bev=0.04)


def dining_chair(lib):
    """Light oak frame, woven cord back, linen seat pad."""
    with lib.asset("CondoDiningChair", CAT, collision="Hull") as a:
        w, yb = 0.86, 0.82
        for sd in (-1, 1):
            a.tube(f"FL{sd}", (sd * (w + 0.06), -0.86, 0), (sd * w, -0.76, 1.6), 0.06, 0.09, "birch", seg=10)
            a.sweep(f"BL{sd}", [(sd * (w + 0.03), yb + 0.13, 0.0), (sd * w, yb, 1.55), (sd * w, yb + 0.06, 2.6),
                                (sd * (w - 0.03), yb + 0.24, 3.75)], 0.08, "birch", res=4)
            a.tube(f"RailS{sd}", (sd * w, -0.76, 1.45), (sd * w, yb, 1.45), 0.07, 0.07, "birch", seg=8)
        a.tube("RailF", (-w, -0.76, 1.45), (w, -0.76, 1.45), 0.07, 0.07, "birch", seg=8)
        a.tube("RailB", (-w, yb, 1.45), (w, yb, 1.45), 0.07, 0.07, "birch", seg=8)
        a.sweep("Crest", [(-w - 0.02, yb + 0.22, 3.68), (0, yb + 0.4, 3.78), (w + 0.02, yb + 0.22, 3.68)], 0.1, "birch", res=6)
        a.sweep("BackLow", [(-w, yb + 0.05, 2.35), (0, yb + 0.2, 2.35), (w, yb + 0.05, 2.35)], 0.065, "birch", res=5)
        for k in range(13):   # upright cords between the two back rails, following their curve
            t = -0.9 + 1.8 * k / 12
            bow = 1 - t * t
            a.tube(f"Cord{k}", (t * w, yb + 0.05 + 0.15 * bow, 2.33), (t * w, yb + 0.22 + 0.18 * bow, 3.7), 0.042, 0.042,
                   "twine", seg=5)
        put(a, "CleanSeat", soft_box((1.84, 1.72, 0.3), 0.12, n=(3, 3, 1), crown=0.07, bulge=0.02, pipe=0.022,
                                     pipe_pts=(3, 3)), "sea_canvas", (0, 0.02, 1.64))


def rug(lib):
    """Flat-woven rug, 24 x 11.1, with a broad aqua border and fringed ends."""
    W, D = 23.6, 11.1
    with lib.asset("CondoRug", CAT) as a:
        a.rbox("CleanRug", (-W / 2, -D / 2, 0), (W / 2, D / 2, 0.1), "rug_cream", bev=0.03, keep=True)

        def frame(bm, i, t):
            x, y = W / 2 - i, D / 2 - i
            for lo, hi in (((-x, -y), (x, -y + t)), ((-x, y - t), (x, y)), ((-x, -y + t), (-x + t, y - t)),
                           ((x - t, -y + t), (x, y - t))):
                add_box(bm, (*lo, 0.05), (*hi, 0.115))
        mesh(a, "Border", "sea_aqua", lambda bm: (frame(bm, 0.45, 0.55), frame(bm, 1.25, 0.12)))

        def lines(bm):
            for k in range(17):
                x = -9.6 + 19.2 * k / 16
                add_box(bm, (x - 0.06, -D / 2 + 1.9, 0.05), (x + 0.06, D / 2 - 1.9, 0.112))
        mesh(a, "Lines", "fab_linen", lines)

        def fringe(bm):
            for sd in (-1, 1):
                for k in range(56):
                    y = -D / 2 + 0.1 + (D - 0.2) * k / 55
                    add_box(bm, (min(sd * (W / 2 - 0.04), sd * (W / 2 + 0.2)), y - 0.045, 0),
                            (max(sd * (W / 2 - 0.04), sd * (W / 2 + 0.2)), y + 0.045, 0.045))
        mesh(a, "Fringe", "rug_bord", fringe)


def coffee_table(lib):
    """Oak drum-edged slab on rounded legs, slatted shelf with books and a shell bowl."""
    W, D, H = 6.3, 2.7, 1.55
    with lib.asset("CondoCoffeeTable", CAT) as a:
        loft(a, "Top", [[(x, y, z) for x, y in rrect(W * 1 - e, D - e, 0.55, 6)]
                        for e, z in ((0.12, H - 0.24), (0, H - 0.18), (0, H - 0.05), (0.08, H))], "birch")
        for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            a.tube(f"Leg{k}", (sx * 2.55, sy * 0.88, 0), (sx * 2.45, sy * 0.8, H - 0.2), 0.1, 0.15, "birch", seg=12)
        for sy in (-1, 1):
            a.tube(f"Rail{sy}", (-2.5, sy * 0.84, 0.5), (2.5, sy * 0.84, 0.5), 0.06, 0.06, "birch", seg=8)
        for k in range(18):
            x = -2.3 + 4.6 * k / 17
            box(a, f"Slat{k}", (x, 0, 0.52), (0.18, 1.86, 0.06), "wicker", bev=0.02)
        for k, (sw, w) in enumerate((("sea_navy", 1.3), ("rug_cream", 1.2), ("fab_terra", 1.05))):
            box(a, f"Book{k}", (-1.4, 0.05 * k, H - 0.01 + k * 0.13), (w, 0.9, 0.135), sw, bev=0.02, rot=(0, 0, R(6 * k - 5)))
        a.lathe("Bowl", smooth_profile([(0, 0), (0.25, 0), (0.55, 0.18), (0.72, 0.42)], 3) +
                smooth_profile([(0.67, 0.42), (0.48, 0.2), (0.2, 0.08), (0, 0.08)], 3), "sea_aqua", seg=20, loc=(1.3, 0, H - 0.01))
        for k, (x, y) in enumerate(((1.15, 0.12), (1.45, -0.1), (1.32, 0.22))):
            a.lathe(f"Shell{k}", smooth_profile([(0, 0), (0.17, 0.05), (0.12, 0.2), (0, 0.36)], 2), "sea_sand", seg=8,
                    loc=(x, y, H + 0.12), rot=(R(50 + 30 * k), R(20 * k), 0))


def palm(lib):
    """Kentia-style palm in a woven basket pot: upright stems, arching feather fronds."""
    rng = random.Random(5)
    with lib.asset("CondoPalm", CAT, collision="Hull", notes="Leaves do not collide.") as a:
        prof = [(0, 0), (0.72, 0)]
        for k in range(9):
            prof.append((0.74 + 0.028 * k + (0.03 if k % 2 else 0), 0.05 + 0.16 * k))
        prof += [(1.0, 1.42), (0.9, 1.42), (0.86, 1.2), (0, 1.2)]
        a.lathe("Pot", prof, "wicker", seg=22)
        a.lathe("Band", [(0.84, 0.72), (0.95, 0.72), (1.0, 1.0), (0.86, 1.0)], "sea_canvas", seg=22, closed=True)
        a.lathe("Soil", [(0, 1.28), (0.5, 1.26), (0.88, 1.21), (0.88, 1.15), (0, 1.15)], "soil", seg=16)
        verts, faces = [], []
        n = 13
        for f in range(n):
            ang = f * 137.5
            up = 0.15 + 0.85 * f / (n - 1)          # inner fronds stand taller
            reach = 1.75 - 0.75 * up
            h = 1.7 + 3.0 * up
            base = Vector((0.16 * math.cos(R(ang)), 0.16 * math.sin(R(ang)), 1.2))
            out = Vector((math.cos(R(ang)), math.sin(R(ang)), 0))
            side = Vector((-out.y, out.x, 0))
            c = lambda t: base + Vector((0, 0, h * (1.35 * t - 0.42 * t ** 3))) + out * reach * t ** 1.8
            a.sweep(f"Stem{f}", [c(k / 6) for k in range(7)], 0.028, "leaf_lt", res=2)
            m = 15
            for k in range(m):
                t = 0.36 + 0.64 * k / (m - 1)
                p = c(t)
                d = (c(min(1, t + 0.03)) - c(t - 0.03)).normalized()
                L = 0.95 * math.sin(math.pi * (0.16 + 0.76 * (k / (m - 1)))) ** 0.8
                for sd in (-1, 1):
                    g_ = k / (m - 1)
                    dirv = (side * sd * (0.85 - 0.55 * g_ ** 3) + d * (0.5 + 0.6 * g_ ** 2)).normalized()
                    q1 = p + dirv * L * 0.5 + Vector((0, 0, 0.03))
                    q2 = p + dirv * L - Vector((0, 0, 0.3 * L + rng.uniform(0, 0.08)))
                    wv = d * 0.075
                    i = len(verts)
                    verts += [p, q1 - wv, q2, q1 + wv]
                    faces.append(((i, i + 1, i + 2, i + 3), f % 3))
        for g, sw in enumerate(("leaf", "leaf_dk", "leaf_lt")):
            bm = bmesh.new()
            for idx, gg in faces:
                if gg == g:
                    bm.faces.new([bm.verts.new(verts[i]) for i in idx])
            a._finish(f"Fronds{g}", bm, sw, keep=True, recalc=False, collide=False, double_sided=True, sharp=None)


# ------------------------------------------------------------------ storm damage
def beam_piece(a, tag, L, s, rng, ends):
    """Roof timber along Y, from y = 0 to L, standing on z = 0, broken ends = splinters of raw wood."""
    a.rbox(f"{tag}B", (-s / 2, 0, 0), (s / 2, L, s), "board", bev=0.05)
    for k in range(3):    # checks (drying cracks) along the faces
        y0 = rng.uniform(0.6, max(0.7, L - 2.6))
        z = s * rng.uniform(0.25, 0.75)
        for sd in (-1, 1):
            a.rbox(f"{tag}C{k}{sd}", (sd * s / 2 - 0.012, y0, z), (sd * s / 2 + 0.012, y0 + rng.uniform(1, 1.8), z + 0.035),
                   "wood_dk")
    for y, d in ends:
        for k in range(11):
            x, z = rng.uniform(-0.42, 0.42) * s, rng.uniform(0.1, 0.92) * s
            splinter(a, f"{tag}S{y:.0f}{k}", (x, y - d * 0.12, z), (rng.uniform(-0.12, 0.12), d, rng.uniform(-0.1, 0.12)),
                     rng.uniform(0.35, 1.15), rng.uniform(0.07, 0.15), "birch" if k % 3 else "board", rng)


def beam(lib, name, L, broken_at, seed):
    """Roof beam snapped part-way: the short piece kicks up over a lump of plaster."""
    rng = random.Random(seed)
    s = 0.85
    with lib.asset(name, CAT, collision="Hull", notes="Length runs along Y (front/back). One mesh per wood colour.") as a:
        n0 = len(a.parts)
        L1 = broken_at
        beam_piece(a, "A", L1, s, rng, [(L1, 1)])
        # joist hanger still bolted to the far end
        for sd in (-1, 1):
            box(a, f"Plate{sd}", (sd * (s / 2 + 0.02), 0.65, 0.12), (0.05, 1.0, 0.62), "steel", bev=0.01)
            for k in range(4):
                a.tube(f"Bolt{sd}{k}", (sd * s / 2, 0.35 + 0.6 * (k % 2), 0.28 + 0.3 * (k // 2)),
                       (sd * (s / 2 + 0.09), 0.35 + 0.6 * (k % 2), 0.28 + 0.3 * (k // 2)), 0.06, 0.05, "steel_dk", seg=6)
        box(a, "Strap", (0, 0.65, s - 0.01), (s + 0.08, 1.0, 0.045), "steel", bev=0.01)
        n1 = len(a.parts)
        L2 = L - L1 - 0.25
        beam_piece(a, "B", L2, s, rng, [(0, -1), (L2, 1)])
        move(a, n1, T(0.12, L1 + 0.35, 0.04) @ rot(-7, "Z") @ rot(7, "X"))
        zt = 0.04 + math.sin(R(7)) * L2 * 0.72
        chunk(a, "Prop1", (0.45, L1 + 0.35 + L2 * 0.72, zt * 0.5 + 0.01), (1.5, 1.2, zt + 0.08), "drywall", rng)
        for k in range(6):    # slivers bridging the break and lying round it
            splinter(a, f"Loose{k}", (rng.uniform(-0.6, 0.6), L1 - 0.5 + rng.uniform(0, 0.8), 0.05),
                     (rng.uniform(-0.6, 0.6), 1, 0), rng.uniform(0.7, 1.3), 0.07, "birch", rng)
        move(a, n0, T(0, -L / 2, 0))


def ceiling_fan(lib):
    """Fallen fan lying on its side: bent downrod, one blade snapped off."""
    rng = random.Random(3)
    with lib.asset("CondoFallenFan", CAT, collision="Hull") as a:
        n0 = len(a.parts)
        a.lathe("Motor", [(0, -0.3), (0.28, -0.3), (0.46, -0.2), (0.5, 0.0), (0.48, 0.18), (0.3, 0.3), (0.12, 0.36), (0, 0.36)],
                "trim", seg=24)
        a.lathe("Ring", [(0.49, -0.05), (0.53, -0.05), (0.53, 0.06), (0.49, 0.06)], "brass", seg=24, closed=True)
        a.lathe("Lens", smooth_profile([(0.3, -0.28), (0.29, -0.4), (0.16, -0.5), (0, -0.52)], 3), "frosted", seg=20)
        a.sweep("Rod", [(0, 0, 0.3), (0.02, 0, 0.8), (0.22, 0.05, 1.2), (0.55, 0.1, 1.45)], 0.055, "trim", res=5)
        a.lathe("Canopy", [(0, 0), (0.1, 0), (0.34, 0.2), (0.36, 0.28), (0, 0.28)], "trim", seg=20, loc=(0.5, 0.09, 1.4),
                rot=(0, R(55), 0))
        a.sweep("Wire", [(0.72, 0.1, 1.55), (0.95, 0.2, 1.75), (1.15, 0.1, 1.55), (1.35, 0.25, 1.7)], 0.022, "c_red", res=5)
        a.sweep("Wire2", [(0.72, 0.06, 1.52), (1.0, -0.1, 1.6), (1.1, -0.25, 1.85)], 0.022, "black", res=5)

        def blade(tag, L, broken):
            prof = [(0.0, 0.17), (0.25, 0.24), (0.7, 0.31), (0.93, 0.3), (1.0, 0.18)]
            up, dn = [], []
            for t, hw in prof:
                up.append((0.75 + t * L, hw))
                dn.append((0.75 + t * L, -hw))
            if broken:
                up[-1], dn[-1] = (0.75 + L * 1.05, 0.12), (0.75 + L * 0.86, -0.27)
            pts = up + list(reversed(dn))
            loft(a, tag, [[(x, y, z) for x, y in pts] for z in (-0.03, 0.03)], "birch")
            box(a, tag + "Arm", (0.68, 0, 0.0), (0.66, 0.13, 0.07), "brass", bev=0.015)
        for k in range(5):
            m0 = len(a.parts)
            blade(f"Bl{k}", 0.55 if k == 1 else 1.75, k == 1)
            if k == 1:
                for j in range(4):
                    splinter(a, f"BS{j}", (1.22, -0.2 + 0.13 * j, 0), (1, rng.uniform(-0.2, 0.2), 0), rng.uniform(0.2, 0.45), 0.05,
                             "board", rng)
            droop = {0: 6, 1: 0, 2: 2, 3: -5, 4: 3}[k]
            move(a, m0, rot(72 * k + 20, "Z") @ rot(droop, "Y") @ rot(10, "X"))
        move(a, n0, rot(15, "X") @ rot(9, "Y"))
        ground(a, n0)
        # the snapped half of the blade on the floor, against the motor
        m0 = len(a.parts)
        loft(a, "Snap", [[(x, y, z) for x, y in ((0, 0.28), (0.95, 0.3), (1.2, 0.18), (1.2, -0.18), (0.95, -0.3), (0.2, -0.29))]
                         for z in (0, 0.06)], "birch")
        for j in range(4):
            splinter(a, f"SS{j}", (0.1, -0.2 + 0.13 * j, 0.035), (-1, rng.uniform(-0.2, 0.2), 0), rng.uniform(0.2, 0.4), 0.05, "board", rng)
        move(a, m0, T(-0.95, 1.05, 0.0) @ rot(-38, "Z"))
        ground(a, m0)


def crushed_armchair(lib):
    """Linen armchair pinned by the van (its back is against the van): back folded down, one arm burst."""
    rng = random.Random(8)
    with lib.asset("CondoCrushedArmchair", CAT, collision="Hull", notes="Back (+Y) goes against the van side.") as a:
        F, C = "fab_linen", "sea_aqua"
        a.rbox("Deck", (-1.45, -1.45, 0.3), (1.45, 1.3, 0.95), F, bev=0.1, seg=2, cuts=0)
        for sd in (-1, 1):
            put(a, f"Arm{sd}", soft_box((0.74, 1.95, 3.2), 0.2, n=(2, 4, 5), crown=0.03, bottom_crown=0, pipe=0.03,
                                        pipe_pts=(2, 4)), F, (sd * 1.68, 0, 1.27), rot=(R(90), 0, 0))
        put(a, "Back", soft_box((2.9, 0.75, 2.3), 0.2, n=(6, 2, 5), crown=0.04), F, (0, 1.2, 1.5))
        put(a, "CleanSeat", soft_box((2.72, 2.5, 0.78), 0.18, n=(6, 5, 1), crown=0.12, bulge=0.03, pipe=0.032, pipe_pts=(6, 5)), C,
            (0, -0.35, 1.3))
        # deform: everything drops and folds towards the back-right corner
        import bpy
        bpy.context.view_layer.update()
        for ob in a.parts:
            m = ob.matrix_basis
            inv = m.inverted()
            for v in ob.data.vertices:
                p = m @ v.co
                back = max(0.0, min(1.0, (p.y + 1.2) / 2.8))
                right = max(0.0, min(1.0, (p.x + 2.0) / 4.0))
                k = 1 - 0.34 * back ** 1.5 - 0.22 * right * (0.4 + 0.6 * back)
                crease = 0.1 * math.sin(p.x * 3.1 + p.y * 1.7) * back * min(1.0, p.z)
                p.z = max(0.0 if p.z < 0.32 else 0.02, p.z * k + crease)
                p.x += 0.22 * right * p.z * back - 0.1 * (1 - right) * p.z
                p.y = p.y - 0.16 * p.z * back
                v.co = inv @ p
        # torn cushion: stuffing and springs
        for k, (x, y, z, r) in enumerate(((0.75, 0.35, 1.32, 0.34), (1.08, 0.12, 1.24, 0.28), (0.45, 0.62, 1.27, 0.27), (1.55, -0.3, 1.5, 0.26),
                                          (1.75, -0.02, 1.42, 0.22))):
            pts = [(0, -0.8 * r), (0.8 * r, -0.45 * r), (r, 0.0), (0.72 * r, 0.42 * r), (0, 0.62 * r)]
            ob = a.lathe(f"Stuff{k}", smooth_profile(pts, 2), "bed_w", seg=10, loc=(x, y, z), rot=(0.3 * k, 0.2, k))
            for v in ob.data.vertices:
                v.co *= 1 + 0.16 * math.sin(9 * v.co.x / r + 5 * v.co.z / r + k)
        for k, (x, y) in enumerate(((0.95, 0.45), (0.3, 0.9))):
            pts = [(x + 0.11 * math.cos(t * 1.57), y + 0.11 * math.sin(t * 1.57), 1.05 + 0.055 * t) for t in range(15)]
            a.sweep(f"Spring{k}", pts, 0.018, "steel_dk", res=2)
        # legs: two standing, two snapped
        for x, y in ((-1.5, -1.35), (1.45, -1.35)):
            a.tube(f"Leg{x}", (x * 1.03, y * 1.03, 0), (x, y, 0.45), 0.06, 0.1, "birch", seg=8)
        m0 = len(a.parts)
        a.tube("LegLoose", (1.0, -1.95, 0.09), (1.55, -1.75, 0.1), 0.06, 0.1, "birch", seg=8)
        ground(a, m0)
        chunk(a, "Plaster", (-0.7, 0.2, 1.5), (1.15, 0.9, 0.13), "drywall", rng, rot_=(-14, 5, 20))
        m0 = len(a.parts)
        chunk(a, "Plaster2", (-1.35, -1.9, 0.07), (0.8, 0.5, 0.13), "drywall", rng, rot_=(0, 0, 20))
        ground(a, m0)


def smashed_tv(lib):
    """Big flat TV on its back, screen spider-cracked and one corner broken away."""
    rng = random.Random(21)
    W, D = 4.6, 2.7
    with lib.asset("CondoSmashedTV", CAT, notes="Lies on its back, screen up.") as a:
        n0 = len(a.parts)
        out = [(-W / 2, -D / 2), (W / 2 - 1.05, -D / 2), (W / 2 - 0.8, -D / 2 + 0.28), (W / 2 - 0.42, -D / 2 + 0.3), (W / 2 - 0.3, -D / 2 + 0.72),
               (W / 2, -D / 2 + 0.85), (W / 2, D / 2), (-W / 2, D / 2)]
        s = lambda f: [(x * f, y * (1 - (1 - f) * W / D)) for x, y in out]
        loft(a, "Shell", [[(x, y, z) for x, y in o] for o, z in ((s(0.9), 0.0), (s(0.99), 0.12), (s(1), 0.3), (s(0.995), 0.33))], "black")
        loft(a, "Screen", [[(x, y, z) for x, y in s(0.965)] for z in (0.3, 0.345)], "screen")
        box(a, "Hump", (0, 0.2, -0.13), (2.2, 1.2, 0.2), "panel_dk", bev=0.05)
        cx, cy = 0.75, -0.25
        rays = 11
        ang = [math.tau * (k + rng.uniform(-0.3, 0.3)) / rays for k in range(rays)]

        def crack(bm):
            def strip(p, q, w0, w1):
                p, q = Vector((*p, 0.349)), Vector((*q, 0.349))
                n = (q - p).cross(Vector((0, 0, 1))).normalized()
                bm.faces.new([bm.verts.new(v) for v in (p + n * w0, p - n * w0, q - n * w1, q + n * w1)])
            lim = lambda x, y: (max(-W * 0.475, min(W * 0.475, x)), max(-D * 0.46, min(D * 0.46, y)))
            nodes = []
            for t in ang:
                row, r, tt = [(cx, cy)], 0, t
                for k in range(4):
                    r += rng.uniform(0.3, 0.6) * (1 + 0.4 * k)
                    tt += rng.uniform(-0.12, 0.12)
                    x, y = lim(cx + r * math.cos(tt), cy + r * math.sin(tt))
                    if x > W / 2 - 1.2 and y < -D / 2 + 0.95:   # the missing corner
                        break
                    row.append((x, y))
                nodes.append(row)
                for k, (p, q) in enumerate(zip(row, row[1:])):
                    if (Vector(q) - Vector(p)).length > 0.05:
                        strip(p, q, 0.028 / (k + 1) + 0.006, 0.02 / (k + 1) + 0.004)
            for k in range(rays):
                A, B = nodes[k], nodes[(k + 1) % rays]
                for j in (1, 2):
                    if len(A) > j and len(B) > j and (Vector(A[j]) - Vector(B[j])).length > 0.05:
                        strip(A[j], B[j], 0.012, 0.012)
        bm = bmesh.new()
        crack(bm)
        for f in bm.faces:
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
        a._finish("Cracks", bm, "chrome", recalc=False, collide=False)
        a.lathe("Impact", [(0, 0.35), (0.16, 0.35), (0.12, 0.365), (0, 0.362)], "steel", seg=9, loc=(cx, cy, 0))
        box(a, "Board", (W / 2 - 0.75, -D / 2 + 0.45, 0.13), (0.6, 0.4, 0.05), "leaf_dk", bev=0)
        move(a, n0, T(0, 0, 0.17) @ rot(3, "Y"))
        ground(a, n0)
        m0 = len(a.parts)
        for k in range(12):   # glass shards on the floor round the broken corner
            x, y = W / 2 - 0.5 + rng.uniform(-0.5, 0.55), -D / 2 + 0.1 + rng.uniform(-0.45, 0.45)
            chunk(a, f"Shard{k}", (x, y, 0.02), (rng.uniform(0.12, 0.34), rng.uniform(0.1, 0.22), 0.03), "panel_dk" if k % 2 else "steel", rng, n=4,
                  rot_=(0, 0, rng.uniform(0, 360)))
        ground(a, m0)


def splintered_table(lib):
    """Round side table snapped in two, legs splayed out, lying where the van pushed it."""
    rng = random.Random(14)
    with lib.asset("CondoSplinteredTable", CAT, collision="Hull") as a:
        r = 1.05
        for sd in (-1, 1):
            n0 = len(a.parts)
            pts = [(sd * r * math.cos(R(t)), r * math.sin(R(t))) for t in range(-84, 85, 12)]
            jag = [(sd * rng.uniform(-0.02, 0.24), y) for y in (0.75, 0.45, 0.2, -0.1, -0.4, -0.7)]
            loop = pts + jag
            loft(a, f"Half{sd}", [[(x, y, z) for x, y in loop] for z in (-0.07, 0.07)], "birch")
            for k in range(7):
                splinter(a, f"S{sd}{k}", (sd * 0.2, -0.75 + 0.25 * k, 0), (-sd, rng.uniform(-0.25, 0.25), 0), rng.uniform(0.12, 0.6), rng.uniform(0.05, 0.12),
                         "board" if k % 3 == 0 else "birch", rng)
            a.rbox(f"Apron{sd}", (min(sd * 0.35, sd * 0.8), -0.55, -0.3), (max(sd * 0.35, sd * 0.8), 0.55, -0.05), "birch", bev=0.03)
            if sd < 0:
                a.tube("LegStuck", (-0.35, 0.3, -0.2), (-0.37, 0.32, -0.5), 0.08, 0.072, "birch", seg=8)
                move(a, n0, T(-0.75, 0.05, 0.62) @ rot(-28, "Y"))
                ground(a, n0)
            else:
                move(a, n0, T(0.75, 0.0, 0.42) @ rot(14, "Z") @ rot(16, "Y"))
                ground(a, n0)
        m0 = len(a.parts)
        a.tube("Leg1", (-0.55, -0.85, 0.07), (0.95, -1.0, 0.09), 0.055, 0.085, "birch", seg=8)
        a.tube("Leg2", (0.1, 0.9, 0.07), (1.6, 0.72, 0.09), 0.055, 0.085, "birch", seg=8)
        for k in range(5):
            splinter(a, f"L{k}", (rng.uniform(-0.6, 0.6), rng.uniform(-0.7, 0.7), 0.05), (rng.uniform(-1, 1), rng.uniform(-1, 1), 0), 0.6, 0.07, "board", rng)
        ground(a, m0)


def debris(lib):
    """Three roof-debris heaps: ceiling drywall, shingles + lath, mixed with insulation."""
    for i, name in enumerate(("CondoRoofDebrisA", "CondoRoofDebrisB", "CondoRoofDebrisC")):
        rng = random.Random(40 + i)
        with lib.asset(name, CAT, collision="Hull", notes="Crash scenery.") as a:
            W, D = ((2.2, 1.8), (2.3, 1.7), (2.5, 2.0))[i]
            dust(a, "Dust", W, D, 0.2, "drywall", rng)
            nd, ns, nl = ((5, 1, 1), (1, 7, 3), (3, 3, 2))[i]
            for k in range(nd):
                t = math.tau * k / nd + 0.5
                rr = 0.18 if k == 0 else 0.55
                w = rng.uniform(0.75, 1.15)
                c = (rr * math.cos(t) * W / 2, rr * math.sin(t) * D / 2, 0.17 + 0.05 * (nd - k))
                r_ = (rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 360))
                n0 = len(a.parts)
                state = rng.getstate()   # the paint face repeats the core's outline, slightly smaller
                chunk(a, f"Core{k}", (0, 0, 0), (w, w * 0.75, 0.12), "drywall", rng)
                rng2 = random.Random(0)
                rng2.setstate(state)
                chunk(a, f"Paint{k}", (0.02, 0.0, 0.066), (w * 0.9, w * 0.68, 0.03), "ceiling", rng2)
                move(a, n0, T(*c) @ rot(r_[2], "Z") @ rot(r_[0], "X") @ rot(r_[1], "Y"))
            for k in range(ns):    # three-tab shingles, some torn
                n0 = len(a.parts)
                w = rng.uniform(0.7, 1.15)
                tabs = 3 if w > 0.9 else 2
                pts = [(-w / 2, 0.3), (-w / 2, -0.3)]
                for j in range(1, tabs):
                    x = -w / 2 + w * j / tabs
                    pts += [(x - 0.015, -0.3), (x - 0.015, -0.02), (x + 0.015, -0.02), (x + 0.015, -0.3)]
                pts += [(w / 2, -0.3 + 0.12 * (k % 3)), (w / 2 - 0.1 * (k % 2), 0.3)]
                loft(a, f"Sh{k}", [[(x, y, z) for x, y in pts] for z in (-0.022, 0.022)], "shingle" if k % 3 else "shingle_br")
                t = math.tau * k / ns + 0.9
                f = 0.5 if k % 2 else 0.24
                move(a, n0, T(f * W / 2 * math.cos(t) * 1.3, f * D / 2 * math.sin(t) * 1.3, 0.2 + 0.05 * (k % 4)) @ rot(rng.uniform(0, 360), "Z") @
                     rot(rng.uniform(-13, 13), "X") @ rot(rng.uniform(-13, 13), "Y"))
            for k in range(nl):    # snapped roof lath
                n0 = len(a.parts)
                L = rng.uniform(1.2, 1.7)
                a.rbox(f"Lath{k}", (-L / 2, -0.11, -0.055), (L / 2, 0.11, 0.055), "board", bev=0.015)
                for j in range(3):
                    splinter(a, f"LS{k}{j}", (L / 2 - 0.05, -0.07 + 0.07 * j, 0), (1, rng.uniform(-0.2, 0.2), 0), rng.uniform(0.15, 0.35), 0.045, "birch", rng)
                move(a, n0, T(rng.uniform(-0.2, 0.2), rng.uniform(-0.3, 0.3), 0.3 + 0.08 * k) @ rot(rng.uniform(0, 180), "Z") @ rot(rng.uniform(7, 13), "Y"))
            if i == 2:             # insulation batt
                for tag, size, c, r_ in (("Batt", (1.2, 0.8, 0.3), (0.5, 0.35, 0.3), (7, -9, 28)), ("Batt2", (0.6, 0.5, 0.24), (-0.75, -0.5, 0.16), (0, 8, -20))):
                    # torn fibreglass: ragged slab, kraft facing underneath
                    ob = put(a, tag, soft_box(size, 0.07, n=(7, 5, 2), crown=0.05), "hyd_pink", c, rot=[R(v) for v in r_])
                    for v in ob.data.vertices:
                        x, y, z = v.co
                        v.co += Vector((math.sin(13 * y + 7 * z), math.sin(11 * x + 9 * z + 1), math.sin(9 * x + 12 * y) * 0.7)) * 0.05
                    n0 = len(a.parts)
                    box(a, tag + "K", (0, 0, -size[2] / 2 - 0.03), (size[0] * 1.02, size[1] * 1.02, 0.05), "kraft", bev=0.01)
                    move(a, n0, T(*c) @ rot(r_[2], "Z") @ rot(r_[1], "Y") @ rot(r_[0], "X"))


# ------------------------------------------------------------------ bedrooms, closets
def bed(lib, name, W, L, twin, throw):
    """Low oak platform bed, cane headboard at +Y, separate mattress / duvet / pillow surfaces."""
    hw, hl = W / 2, L / 2
    head = hl - 0.24
    with lib.asset(name, CAT, notes="Head at +Y (back). CleanMattress, CleanDuvet, CleanPillow* are the cleanable surfaces.") as a:
        a.rbox("Plinth", (-hw + 0.45, -hl + 0.5, 0), (hw - 0.45, head, 0.5), "wood_dk")
        a.rbox("Platform", (-hw, -hl, 0.45), (hw, head + 0.05, 0.95), "birch", bev=0.06, seg=2)
        # headboard: frame + cane panels
        H = 4.1
        for k, x in enumerate((-hw + 0.13, hw - 0.13)):
            box(a, f"Post{k}", (x, hl - 0.13, 0), (0.26, 0.26, H), "birch", bev=0.05, seg=2)
        box(a, "HTop", (0, hl - 0.13, H - 0.28), (W - 0.02, 0.24, 0.28), "birch", bev=0.05, seg=2)
        box(a, "HLow", (0, hl - 0.13, 0.8), (W - 0.1, 0.2, 0.9), "birch", bev=0.03)
        np_ = 1 if twin else 3
        x0, x1 = -hw + 0.24, hw - 0.24
        for k in range(np_):
            xa, xb = x0 + (x1 - x0) * k / np_, x0 + (x1 - x0) * (k + 1) / np_
            box(a, f"Cane{k}", ((xa + xb) / 2, hl - 0.12, 1.65), (xb - xa, 0.06, H - 1.9), "wicker", bev=0)
            if k:
                box(a, f"Stile{k}", (xa, hl - 0.13, 1.6), (0.2, 0.2, H - 1.8), "birch", bev=0.03)
        m = int((x1 - x0) / 0.34)

        def weave(bm):
            for k in range(1, m):
                x = x0 + (x1 - x0) * k / m
                add_box(bm, (x - 0.022, hl - 0.175, 1.65), (x + 0.022, hl - 0.06, H - 0.25))
            for k in range(1, 7):
                z = 1.68 + (H - 1.95) * k / 7
                add_box(bm, (x0, hl - 0.17, z - 0.022), (x1, hl - 0.06, z + 0.022))
        mesh(a, "Weave", "birch", weave)
        mw = W - 0.3
        ml0, ml1 = -hl + 0.15, head - 0.02
        put(a, "CleanMattress", soft_box((mw, ml1 - ml0, 1.05), 0.2, n=(4, 5, 1), crown=0.03, pipe=0.035, pipe_pts=(4, 5)),
            "bed_w", (0, (ml0 + ml1) / 2, 1.43))
        # duvet: hangs over the sides, turned back at the pillows
        d1 = ml1 - 2.35
        dl = d1 - (ml0 - 0.1)
        duvet = put(a, "CleanDuvet", soft_box((mw + 0.24, dl, 0.92), 0.18, n=(7, 8, 1), crown=0.07, bulge=0.02), "sea_canvas",
                    (0, (d1 + ml0 - 0.1) / 2, 1.68))
        for v in duvet.data.vertices:   # soft folds: small waves on top, ripples on the hanging edge
            x, y, z = v.co
            if z > 0.3:
                v.co.z += (0.0 if y < -dl / 2 + 2.7 else 1.0) * 0.022 * math.sin(2.1 * x + 1.3 * y) + 0.008 * math.sin(3.3 * y - 1.1 * x)
            else:
                v.co.x += 0.03 * math.sin(3.4 * y) * (1 if x > 0 else -1) * (abs(x) > mw / 2 - 0.2)
        put(a, "Turnback", soft_box((mw + 0.27, 0.95, 0.3), 0.12, n=(6, 2, 1), crown=0.03), "bed_w", (0, d1 - 0.35, 2.09))
        put(a, "CleanThrow", soft_box((mw + 0.36, 1.75, 0.9), 0.17, n=(6, 2, 1), crown=0.09), throw, (0, ml0 + 1.45, 1.755))
        for k in (0.12, 1.55):
            put(a, f"Stripe{k}", soft_box((mw + 0.4, 0.14, 0.9), 0.06, n=(6, 1, 1), crown=0.09), "sea_canvas",
                (0, ml0 + 0.6 + k, 1.78))
        px = [0] if twin else [-mw / 4 - 0.02, mw / 4 + 0.02]
        for k, x in enumerate(px):
            pw = mw * 0.8 if twin else mw * 0.45
            put(a, f"CleanPillow{k + 1}", soft_box((pw, 1.45, 0.62), 0.28, n=(4, 3, 1), crown=0.16, bottom_crown=0.4, bulge=0.05), "bed_w",
                (x, ml1 - 0.85, 2.3), rot=(R(24), 0, 0))
            put(a, f"Sham{k}", soft_box((pw * 0.6, 0.95, 0.42), 0.19, n=(4, 3, 1), crown=0.14, bottom_crown=0.4), throw,
                (x, ml1 - 1.62, 2.42), rot=(R(38), 0, R(4 - 8 * k)))


def louvre_closet(lib, name, W, D, H, doors):
    """Closet with white louvred bifold doors on the front."""
    hw, hd = W / 2, D / 2
    with lib.asset(name, CAT, notes="Doors are fixed shut (one mesh with the case).") as a:
        a.rbox("Case", (-hw, -hd + 0.14, 0), (hw, hd, H), "paint_w", bev=0.02)
        a.rbox("Void", (-hw + 0.25, -hd + 0.12, 0.1), (hw - 0.25, -hd + 0.2, H - 0.3), "plastic_g")
        for k, (lo, hi) in enumerate((((-hw, 0), (-hw + 0.28, H)), ((hw - 0.28, 0), (hw, H)), ((-hw, H - 0.35), (hw, H)))):
            a.rbox(f"Casing{k}", (lo[0], -hd, lo[1]), (hi[0], -hd + 0.2, hi[1]), "trim", bev=0.025)
        x0, w = -hw + 0.3, (W - 0.6) / doors
        z0, z1 = 0.08, H - 0.38
        for k in range(doors):
            xa, xb = x0 + w * k + 0.015, x0 + w * (k + 1) - 0.015
            y0, y1 = -hd + 0.03, -hd + 0.16
            st = 0.2
            for j, (lo, hi) in enumerate((((xa, z0), (xa + st, z1)), ((xb - st, z0), (xb, z1)), ((xa, z0), (xb, z0 + 0.5)),
                                          ((xa, z1 - 0.3), (xb, z1)), ((xa, 3.6), (xb, 3.9)))):
                a.rbox(f"D{k}{j}", (lo[0], y0, lo[1]), (hi[0], y1, hi[1]), "paint_w", bev=0.02)

            def slats(bm):
                for a0, a1 in ((z0 + 0.5, 3.6), (3.9, z1 - 0.3)):
                    n = round((a1 - a0) / 0.27)
                    for s in range(n):
                        z = a0 + (a1 - a0) * (s + 0.5) / n
                        c = Vector(((xa + xb) / 2, (y0 + y1) / 2 + 0.01, z))
                        m = Matrix.Translation(c) @ Matrix.Rotation(R(-38), 4, "X") @ Matrix.Diagonal((xb - xa - 2 * st + 0.04, 0.17, 0.035, 1))
                        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
            mesh(a, f"Slats{k}", "paint_w", slats)
            kx = xb - 0.1 if k % 2 == 0 else xa + 0.1
            a.lathe(f"Knob{k}", [(0, 0.16), (0.06, 0.15), (0.085, 0.1), (0.035, 0.04), (0.035, 0), (0, 0)], "blk_metal", seg=12,
                    loc=(kx, y0 + 0.01, 3.75), rot=(R(90), 0, 0))


# ------------------------------------------------------------------ bathrooms
def tub_shower(lib):
    """Alcove tub 10.86 x 4.13 for the kit's tiled Bath2 alcove: tiled ledge, glass screen, rain shower.
    The fittings and glass channel meet the alcove walls, so they only touch something in place."""
    W, D = 10.86, 4.13
    hw, hd = W / 2, D / 2
    with lib.asset("CondoTubShower", CAT, collision="Default", notes="Back at +Y, shower on the left end wall (-X); needs walls on three sides. CleanTub = the tub, CleanGlass = the screen.") as a:
        # tub shell: outer apron, rolled rim, sloped basin
        x0, x1 = -hw, hw - 2.3
        cx, tw, td = (x0 + x1) / 2, x1 - x0, D
        cy = 0.0
        ring = lambda w, d, z, r, dx=0.0: [(cx + dx + x, cy + y, z) for x, y in rrect(w, d, r, 5)]
        loft(a, "CleanTub", [ring(tw - 0.1, td - 0.1, 0, 0.06), ring(tw - 0.1, td - 0.1, 1.95, 0.06), ring(tw, td, 2.0, 0.08), ring(tw, td, 2.13, 0.1),
                             ring(tw - 0.08, td - 0.08, 2.18, 0.12), ring(tw - 0.62, td - 0.62, 2.18, 0.5), ring(tw - 0.74, td - 0.74, 2.1, 0.5),
                             ring(tw - 1.1, td - 1.0, 1.1, 0.6, -0.05), ring(tw - 1.7, td - 1.4, 0.55, 0.6, -0.15), ring(tw - 2.4, td - 2.0, 0.45, 0.5, -0.15)],
             "porcelain", keep=True)
        a.lathe("Waste", [(0, 0.04), (0.1, 0.04), (0.17, 0.02), (0.17, 0), (0, 0)], "chrome", seg=16, loc=(x0 + 1.9, cy, 0.44))
        # tiled ledge at the foot, with towels and bottles
        a.rbox("Ledge", (x1 - 0.02, -hd + 0.06, 0), (hw, hd, 2.1), "tile_bath", bev=0.0)
        a.rbox("LedgeTop", (x1 - 0.06, -hd + 0.01, 2.06), (hw, hd, 2.22), "quartz", bev=0.03, seg=2)
        folded(a, "Towels", hw - 1.2, -0.5, 2.2, 1.3, 1.0, ["bed_w", "sea_aqua", "bed_w"])
        for k, (sw, h) in enumerate((("sea_navy", 0.75), ("sea_canvas", 0.65), ("sea_aqua", 0.8))):
            bottle(a, f"B{k}", hw - 1.8 + 0.42 * k, 1.35, 2.21, 0.14, h, sw)
        # shower on the left end wall
        wx = -hw
        a.sweep("Riser", [(wx + 0.12, 0, 3.4), (wx + 0.12, 0, 7.0), (wx + 0.35, 0, 7.55), (wx + 1.3, 0, 7.6)], 0.045, "chrome", res=5)
        a.lathe("RainHead", [(0, 0), (0.52, 0), (0.55, 0.03), (0.52, 0.07), (0.12, 0.1), (0.08, 0.2), (0, 0.2)], "chrome", seg=24, loc=(wx + 1.3, 0, 7.42))
        a.tube("Mixer", (wx + 0.13, -0.48, 3.4), (wx + 0.13, 0.48, 3.4), 0.09, 0.09, "chrome", seg=12, cap_round=0.4)
        for k, z in enumerate((3.4, 6.6)):
            a.tube(f"Fix{k}", (wx - 0.06, 0, z), (wx + 0.14, 0, z), 0.09, 0.05, "chrome", seg=10)
        a.tube("Spout", (wx - 0.05, 0, 2.62), (wx + 0.55, 0, 2.55), 0.1, 0.08, "chrome", seg=12)
        # screen: glass on the rim, chrome wall channel and stay bar
        gy = -hd + 0.32
        a.rbox("CleanGlass", (-hw + 0.05, gy - 0.03, 2.17), (-hw + 4.4, gy + 0.03, 7.4), "glass", keep=True)
        a.rbox("Channel", (-hw, gy - 0.07, 2.16), (-hw + 0.12, gy + 0.07, 7.45), "chrome", bev=0.015)
        a.rbox("Seal", (-hw + 0.02, gy - 0.05, 2.14), (-hw + 4.4, gy + 0.05, 2.21), "chrome", bev=0.01)
        a.tube("Stay", (-hw + 4.1, gy, 7.3), (-hw + 4.1, hd, 7.3), 0.035, 0.035, "chrome", seg=8)


def double_vanity(lib):
    W, D, H = 8.7, 2.85, 3.3
    hw, hd = W / 2, D / 2
    yf = -hd + 0.18
    with lib.asset("CondoDoubleVanity", CAT, notes="Wall-hung, back at +Y; includes both mirrors. CleanTop / CleanMirror1-2 separate.") as a:
        a.rbox("Body", (-hw + 0.06, yf, 0.95), (hw - 0.06, hd, H - 0.15), "birch", bev=0.02)
        a.rbox("Shadow", (-hw + 0.5, yf + 0.7, 0), (hw - 0.5, hd, 0.97), "wood_dk")
        n = 4
        for k in range(n):
            x0 = -hw + 0.08 + (W - 0.16) * k / n
            x1 = x0 + (W - 0.16) / n
            for j, (z0, z1) in enumerate(((0.98, 2.02), (2.02, 3.1))):
                a.rbox(f"Dr{k}{j}", (x0 + 0.02, yf - 0.08, z0 + 0.02), (x1 - 0.02, yf + 0.02, z1 - 0.02), "birch", bev=0.018)
                pull(a, f"P{k}{j}", ((x0 + x1) / 2 - 0.35, yf - 0.08, z1 - 0.18), ((x0 + x1) / 2 + 0.35, yf - 0.08, z1 - 0.18), "brass")
        a.rbox("CleanTop", (-hw, -hd, H - 0.18), (hw, hd, H), "quartz", bev=0.03, seg=2, keep=True)
        a.rbox("Splash", (-hw, hd - 0.1, H - 0.02), (hw, hd, H + 0.95), "quartz", bev=0.02)
        for k, sx in enumerate((-1, 1)):
            x = sx * 2.15
            a.lathe(f"Basin{k}", smooth_profile([(0, 0), (0.45, 0), (0.72, 0.16), (0.82, 0.42)], 3) + [(0.8, 0.46), (0.75, 0.44)] +
                    smooth_profile([(0.72, 0.4), (0.6, 0.16), (0.3, 0.08), (0, 0.07)], 3), "porcelain", seg=28, loc=(x, -0.1, H - 0.01))
            a.lathe(f"Drain{k}", [(0, 0.03), (0.07, 0.03), (0.09, 0), (0, 0)], "brass", seg=12, loc=(x, -0.1, H + 0.055))
            fy = hd - 0.36
            a.lathe(f"FB{k}", [(0, 0), (0.11, 0), (0.11, 0.04), (0.06, 0.08), (0, 0.08)], "brass", seg=14, loc=(x, fy, H - 0.01))
            a.sweep(f"Fa{k}", [(x, fy, H), (x, fy, H + 0.85), (x, fy - 0.3, H + 1.05), (x, fy - 0.62, H + 0.85)], 0.045, "brass", res=6)
            a.tube(f"Lv{k}", (x, fy, H + 0.3), (x + 0.3, fy, H + 0.36), 0.03, 0.022, "brass", seg=8)
            # arched mirror
            mw, z0, z1 = 1.35, H + 0.85, H + 4.1
            arc = lambda r, zb: [(x - r, zb), (x + r, zb)] + [(x + r * math.cos(R(t)), z1 - mw + r * math.sin(R(t))) for t in range(0, 181, 12)]
            prism(a, f"MFrame{k}", arc(mw, z0), hd - 0.13, hd, "brass")
            prism(a, f"CleanMirror{k + 1}", arc(mw - 0.08, z0 + 0.08), hd - 0.15, hd - 0.05, "mirror", keep=True)
        folded(a, "Towel", 0, 0.55, H - 0.01, 1.1, 0.75, ["sea_aqua", "bed_w"])
        for k, (sw, x, h) in enumerate((("sea_navy", -0.35, 0.6), ("sea_canvas", 0.35, 0.5))):
            bottle(a, f"Bt{k}", x, -0.35, H - 0.01, 0.13, h, sw, "brass")
        a.lathe("Cup", [(0, 0), (0.13, 0), (0.15, 0.36), (0.12, 0.36), (0.1, 0.05), (0, 0.05)], "ceramic_sage", seg=14, loc=(3.75, 0.5, H - 0.01))
        for k, sw in enumerate(("sea_navy", "c_red")):
            a.tube(f"Br{k}", (3.72 + 0.05 * k, 0.5, H + 0.04), (3.62 + 0.22 * k, 0.45, H + 0.62), 0.02, 0.028, sw, seg=6)


def mats(lib):
    with lib.asset("CondoBathMat", CAT) as a:
        a.rbox("CleanMat", (-3, -1.2, 0), (3, 1.2, 0.12), "bed_w", bev=0.04, seg=2, keep=True)

        def ribs(bm):
            for k in range(24):
                x = -2.35 + 4.7 * k / 23
                add_box(bm, (x - 0.07, -1.05, 0.08), (x + 0.07, 1.05, 0.155))
        mesh(a, "Ribs", "sea_canvas", ribs)

        def bands(bm):
            for sd in (-1, 1):
                for x, w in ((2.75, 0.08), (2.56, 0.05)):
                    add_box(bm, (sd * x - w, -1.1, 0.08), (sd * x + w, 1.1, 0.14))
        mesh(a, "Bands", "sea_aqua", bands)
    with lib.asset("CondoDoormat", CAT) as a:
        a.rbox("CleanMat", (-2.17, -1.2, 0), (2.17, 1.2, 0.11), "wicker", bev=0.03, keep=True)

        def frame(bm):
            for lo, hi in (((-2.0, -1.05), (2.0, -0.95)), ((-2.0, 0.95), (2.0, 1.05)), ((-2.0, -0.95), (-1.9, 0.95)), ((1.9, -0.95), (2.0, 0.95))):
                add_box(bm, (*lo, 0.06), (*hi, 0.125))
        mesh(a, "Frame", "sea_navy", frame)
        for r in range(3):    # three rolling waves
            y0 = 0.45 - 0.45 * r

            def wave(bm):
                n = 40
                top, bot = [], []
                for k in range(n + 1):
                    x = -1.55 + 3.1 * k / n
                    y = y0 + 0.13 * math.sin(k / n * math.tau * 3 + r * 0.9)
                    top.append((x, y + 0.055))
                    bot.append((x, y - 0.055))
                for k in range(n):
                    vs = [bm.verts.new((*p, 0.12)) for p in (bot[k], bot[k + 1], top[k + 1], top[k])]
                    bm.faces.new(vs)
                    for p, q in ((bot[k], bot[k + 1]), (top[k + 1], top[k])):
                        bm.faces.new([bm.verts.new(v) for v in ((*q, 0.12), (*p, 0.12), (*p, 0.08), (*q, 0.08))])
            bm = bmesh.new()
            wave(bm)
            a._finish(f"Wave{r}", bm, "sea_navy", recalc=False)


# ------------------------------------------------------------------ entry, laundry, beach gear
def flipflop(a, tag, x, y, z, sw, ang=0):
    n0 = len(a.parts)
    out = [(-0.13, -0.42), (0.02, -0.5), (0.16, -0.4), (0.18, -0.15), (0.12, 0.15), (0.13, 0.4), (0.0, 0.48), (-0.12, 0.4), (-0.12, 0.1), (-0.17, -0.15)]
    loft(a, tag, [[(px, py, pz) for px, py in out] for pz in (0, 0.09)], sw)
    for sd in (-1, 1):
        a.sweep(f"{tag}T{sd}", [(0, -0.3, 0.08), (sd * 0.09, -0.12, 0.2), (sd * 0.14, 0.08, 0.08)], 0.022, "sea_canvas", res=3)
    move(a, n0, T(x, y, z) @ rot(ang, "Z"))


def entry_bench(lib):
    W, D, H = 5.4, 1.75, 1.75
    with lib.asset("CondoEntryBench", CAT, notes="CleanCushion = seat pad. Shoes merged in.") as a:
        t = 0.13
        a.rbox("Top", (-W / 2, -D / 2, H - 0.3), (W / 2, D / 2, H - 0.3 + t), "birch", bev=0.025)
        a.rbox("Low", (-W / 2 + 0.02, -D / 2 + 0.04, 0.16), (W / 2 - 0.02, D / 2, 0.16 + t), "birch", bev=0.02)
        a.rbox("Kick", (-W / 2 + 0.12, -D / 2 + 0.2, 0), (W / 2 - 0.12, D / 2 - 0.05, 0.18), "wood_dk")
        a.rbox("Back", (-W / 2 + 0.05, D / 2 - 0.07, 0.2), (W / 2 - 0.05, D / 2, H - 0.25), "paint_w")
        for k in range(4):
            x = -W / 2 + t / 2 + 0.02 + (W - t - 0.04) * k / 3
            a.rbox(f"Up{k}", (x - t / 2, -D / 2 + 0.04, 0.2), (x + t / 2, D / 2, H - 0.25), "birch", bev=0.02)
        z = 0.285
        c = W / 3
        put(a, "CleanCushion", soft_box((W - 0.1, D - 0.1, 0.32), 0.12, n=(6, 3, 1), crown=0.05, pipe=0.025, pipe_pts=(6, 3)), "sea_navy", (0, 0, H - 0.03))
        basket(a, "Bsk", 0, -0.05, z, 1.35, 1.3, 0.75)
        for k, (x, sw) in enumerate(((-c - 0.42, "sea_aqua"), (-c - 0.02, "sea_aqua"), (c - 0.3, "sea_red"), (c + 0.12, "sea_red"))):
            flipflop(a, f"F{k}", x, -0.2 + 0.1 * (k % 2), z - 0.005, sw, 4 - 8 * (k % 2))
        # a pair of deck shoes beside them
        for k in range(2):
            x = -c + 0.42 + 0.0 * k
            n0 = len(a.parts)
            box(a, f"Sole{k}", (0, 0, 0), (0.34, 0.95, 0.09), "sea_canvas", bev=0.04)
            box(a, f"Vamp{k}", (0, -0.22, 0.08), (0.31, 0.46, 0.2), "sea_navy", bev=0.09, seg=2)
            box(a, f"Heel{k}", (0, 0.24, 0.08), (0.31, 0.42, 0.28), "sea_navy", bev=0.06, seg=2, taper=(0.9, 0.95))
            move(a, n0, T(x, 0.05, z - 0.005) if k == 0 else T(c + 0.55, -0.02, z - 0.005) @ rot(-6, "Z"))


def shelf_frame(a, W, D, zs, H, wood="birch"):
    """Open shelving: ladder uprights at the ends (and middle on long units), planks, back rails."""
    ends = [-W / 2 + 0.1, W / 2 - 0.1] + ([0.0] if W > 7 else [])
    for k, x in enumerate(ends):
        for y in (-D / 2 + 0.1, D / 2 - 0.1):
            box(a, f"U{k}{y:.1f}", (x, y, 0), (0.2, 0.2, H), "paint_w", bev=0.03)
        for j, z in enumerate(zs):
            box(a, f"X{k}{j}", (x, 0, z - 0.2), (0.12, D - 0.2, 0.16), "paint_w", bev=0.02)
    for j, z in enumerate(zs):
        a.rbox(f"S{j}", (-W / 2 + 0.02, -D / 2 + 0.02, z - 0.05), (W / 2 - 0.02, D / 2 - 0.02, z + 0.07), wood, bev=0.02)


def laundry_shelf(lib):
    W, D, H = 5.55, 1.65, 7.5
    zs = [0.45, 2.3, 4.15, 6.0]
    with lib.asset("CondoLaundryShelf", CAT) as a:
        shelf_frame(a, W, D, zs, H)
        z = [q + 0.065 for q in zs]
        basket(a, "Bk1", -1.35, 0, z[0], 2.3, 1.35, 1.15)
        basket(a, "Bk2", 1.35, 0, z[0], 2.3, 1.35, 1.15, band="sea_aqua")
        for k, (x, sw, h) in enumerate(((-2.1, "sea_navy", 1.15), (-1.65, "c_blue", 1.0), (-1.2, "orange", 1.1))):
            box(a, f"Jug{k}", (x, 0, z[1]), (0.38, 0.75, h * 0.8), sw, bev=0.08, seg=2)
            a.tube(f"JugC{k}", (x, -0.15, z[1] + h * 0.78), (x, -0.15, z[1] + h), 0.12, 0.11, "trim", seg=10)
            box(a, f"JugL{k}", (x, -0.37, z[1] + 0.2), (0.28, 0.03, 0.4), "rug_cream", bev=0.01)
        box(a, "Powder", (-0.4, 0, z[1]), (0.75, 0.6, 1.0), "sea_aqua", bev=0.02)
        box(a, "PowderL", (-0.4, -0.3, z[1] + 0.3), (0.5, 0.03, 0.4), "trim", bev=0.01)
        folded(a, "T1", 1.45, 0, z[1], 1.5, 1.15, ["bed_w", "sea_aqua", "bed_w", "sea_navy", "bed_w"])
        folded(a, "T2", -1.6, 0, z[2], 1.6, 1.15, ["sea_canvas", "sea_canvas", "fab_linen", "sea_canvas"])
        folded(a, "T3", 0.25, 0, z[2], 1.5, 1.15, ["sea_aqua", "bed_w", "sea_aqua"])
        for k in range(3):
            rolled(a, f"R{k}", 1.5 + 0.44 * (k % 2) + 0.22 * (k // 2), 0, z[2] - 0.01 + (0.345 if k == 2 else 0), 0.21, 1.15, "bed_w", "fab_linen")
        basket(a, "Bk3", -1.5, 0, z[3], 1.8, 1.3, 0.85)
        basket(a, "Bk4", 0.9, 0, z[3], 1.8, 1.3, 0.85, band="sea_navy")


def mask(a, tag, x, y, z, sw):
    """Dive mask + snorkel leaning on the shelf."""
    n0 = len(a.parts)
    loft(a, tag, [[(px, py, pz) for px, pz in rrect(1.0 * s, 0.56 * s, 0.2, 4)] for s, py in ((0.9, -0.12), (1, -0.08), (1, 0.06), (0.86, 0.2))], sw)
    loft(a, tag + "L", [[(px, py, pz) for px, pz in rrect(0.84, 0.4, 0.15, 4)] for py in (-0.145, -0.1)], "glass")
    a.sweep(tag + "St", [(-0.48, 0.02, 0), (-0.35, 0.4, 0.03), (0.35, 0.4, 0.03), (0.48, 0.02, 0)], 0.035, "rubber", res=4)
    a.sweep(tag + "Sn", [(0.1, -0.06, -0.24), (0.55, -0.1, -0.24), (0.68, 0.0, 0.1), (0.72, 0.05, 1.0)], 0.06, sw, res=3)
    a.tube(tag + "Tip", (0.72, 0.05, 0.95), (0.725, 0.055, 1.18), 0.072, 0.072, "orange", seg=10)
    move(a, n0, T(x, y, z + 0.31))


def gear_shelving(lib):
    W, D, H = 9.3, 1.95, 8.0
    zs = [0.45, 2.55, 4.6, 6.5]
    with lib.asset("CondoGearShelving", CAT, notes="Beach gear: towels, buckets, snorkels, fins, ball.") as a:
        shelf_frame(a, W, D, zs, H, "birch")
        z = [q + 0.065 for q in zs]
        # bottom: crates + beach ball
        for k, (x, sw) in enumerate(((-3.4, "sea_aqua"), (-1.35, "sea_navy"))):
            loft(a, f"Tub{k}", [[(x + px * s, py * s, z[0] + zz) for px, py in rrect(1.85, 1.6, 0.18, 3)]
                                for s, zz in ((0.88, 0), (0.98, 1.0), (1.03, 1.02), (1.03, 1.1))], sw)
            box(a, f"TubLid{k}", (x, 0, z[0] + 1.09), (1.95, 1.7, 0.1), "trim", bev=0.04)
        r = 0.72
        for k in range(6):
            bm = bmesh.new()
            sw = ("sea_canvas", "sea_red", "sea_canvas", "fab_mustard", "sea_canvas", "sea_aqua")[k]
            g = [[bm.verts.new((r * math.sin(R(th)) * math.cos(R(ph)), r * math.sin(R(th)) * math.sin(R(ph)), r * math.cos(R(th))))
                  for ph in (60 * k, 60 * k + 20, 60 * k + 40, 60 * k + 60)] for th in range(4, 177, 172 // 8)]
            for A, B in zip(g, g[1:]):
                for j in range(3):
                    bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
            a._finish(f"Ball{k}", bm, sw, loc=(1.4, 0, z[0] + r - 0.01), rot=(R(35), R(25), 0), recalc=False)
        folded(a, "Tw0", 3.4, 0, z[0], 1.7, 1.4, ["sea_navy", "sea_canvas", "sea_aqua", "sea_canvas", "sea_navy"], h=0.2)
        # second: buckets + spades
        for k, (x, sw) in enumerate(((-3.8, "sea_red"), (-2.55, "fab_mustard"), (-1.3, "sea_aqua"))):
            a.lathe(f"Bu{k}", [(0, 0), (0.36, 0), (0.48, 0.78), (0.53, 0.8), (0.53, 0.86), (0.45, 0.86), (0.33, 0.08), (0, 0.08)], sw, seg=18, loc=(x, 0, z[1]))
            a.sweep(f"BuH{k}", [(x - 0.5, 0, z[1] + 0.8), (x - 0.34, -0.3, z[1] + 0.98), (x + 0.34, -0.3, z[1] + 0.98), (x + 0.5, 0, z[1] + 0.8)], 0.025, "trim", res=2)
        a.tube("Spade", (-2.5, 0.05, z[1] + 0.05), (-2.2, 0.1, z[1] + 1.25), 0.04, 0.04, "sea_red", seg=8)
        box(a, "SpadeG", (-2.18, 0.11, z[1] + 1.2), (0.36, 0.08, 0.1), "sea_red", bev=0.03)
        for k in range(5):
            rolled(a, f"Ro{k}", 0.9 + 0.62 * (k % 3) + 0.31 * (k // 3), 0, z[1] + (0.5 if k > 2 else 0), 0.3, 1.5, ("sea_aqua", "sea_canvas", "sea_navy", "sea_canvas", "sea_aqua")[k])
        for k, (x, sw) in enumerate(((3.1, "orange"), (3.45, "fab_mustard"), (3.8, "sea_canvas"), (4.12, "orange"))):
            bottle(a, f"Sun{k}", x, -0.1 + 0.15 * (k % 2), z[1], 0.15, 0.78, sw)
        # third: masks and fins
        mask(a, "M1", -3.75, -0.2, z[2], "sea_navy")
        mask(a, "M2", -2.2, -0.2, z[2], "sea_aqua")
        for k, (x, sw) in enumerate(((0.75, "sea_aqua"), (1.45, "sea_aqua"), (2.5, "sea_navy"), (3.2, "sea_navy"))):
            n0 = len(a.parts)
            out = [(-0.17, -0.8), (0.17, -0.8), (0.2, -0.3), (0.32, 0.75), (0.12, 0.82), (-0.12, 0.82), (-0.32, 0.75), (-0.2, -0.3)]
            loft(a, f"Fin{k}", [[(px, py, pz) for px, py in out] for pz in (0, 0.07)], sw)
            for s2 in (-1, 1):
                a.tube(f"FinR{k}{s2}", (s2 * 0.15, -0.3, 0.07), (s2 * 0.26, 0.72, 0.07), 0.04, 0.025, "rubber", seg=6)
            put(a, f"Boot{k}", soft_box((0.42, 0.62, 0.3), 0.13, n=(1, 1, 1), crown=0.0), "rubber", (0, -0.55, 0.15))
            move(a, n0, T(x, 0, z[2] - 0.005))
        # top: folded parasol, basket, bodyboard laid flat
        basket(a, "Bk", -3.3, 0, z[3], 1.9, 1.5, 0.95, band="sea_aqua")
        a.lathe("Parasol", [(0, 0), (0.05, 0), (0.05, 0.35), (0.2, 0.42), (0.27, 1.1), (0.16, 2.9), (0.05, 3.05), (0.05, 3.7), (0, 3.7)], "sea_red", seg=12,
                loc=(-1.9, 0.45, z[3] + 0.25), rot=(0, R(90), 0))
        loft(a, "Body", [[(2.95 + px * s, py * s, z[3] - 0.005 + zz) for px, py in rrect(2.7, 1.55, 0.45, 5)] for s, zz in ((0.96, 0), (1, 0.05), (1, 0.13), (0.96, 0.18))],
             "sea_aqua")
        box(a, "BodyS", (2.95, 0, z[3] + 0.165), (2.45, 0.2, 0.025), "sea_canvas", bev=0)


def surfboard(a, tag, L, W, bands):
    """Board standing along +Z: outline, foil and rocker; bands = [(t0, t1, swatch)]. Bottom at z = 0, deck faces -Y."""
    def ring(t):
        hw = W / 2 * max(0.02, math.sin(math.pi * t ** 0.82) ** 0.62) * (1.0 if t > 0.1 else 0.95)
        th = 0.17 * max(0.12, math.sin(math.pi * min(0.98, max(0.02, t))) ** 0.5)
        yr = 0.22 * max(0, (t - 0.62) / 0.38) ** 2 * -1 - 0.06 * max(0, (0.18 - t) / 0.18) ** 2
        pts = []
        for k in range(12):
            q = math.tau * k / 12
            c, s = math.cos(q), math.sin(q)
            pts.append((hw * abs(c) ** 0.7 * (1 if c > 0 else -1), yr + th / 2 * s, L * t))
        return pts
    for k, (t0, t1, sw) in enumerate(bands):
        n = max(1, round((t1 - t0) * 16))
        ts = [t0 + (t1 - t0) * j / n for j in range(n + 1)]
        loft(a, f"{tag}{k}", [ring(max(0.004, min(0.997, t))) for t in ts], sw)
    for sd in (-1, 0, 1):    # thruster fins on the back
        x, z = sd * W * 0.24, L * (0.1 if sd else 0.06)
        bm = bmesh.new()
        prof = [(0.03, 0.5), (0.36, 0.12), (0.4, 0.0), (0.03, 0.06)]
        A = [bm.verts.new((x - 0.025, y, z + h)) for y, h in prof]
        B = [bm.verts.new((x + 0.025, y, z + h)) for y, h in prof]
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((A[i], A[j], B[j], B[i]))
        bm.faces.new(A)
        bm.faces.new(B[::-1])
        a._finish(f"{tag}Fin{sd}", bm, "rubber")


def surf_rack(lib):
    W, D, H = 6.9, 2.4, 6.4
    with lib.asset("CondoSurfboardRack", CAT, notes="Back at +Y (wall). Four boards.") as a:
        for sd in (-1, 1):
            x = sd * (W / 2 - 0.12)
            box(a, f"Post{sd}", (x, D / 2 - 0.15, 0), (0.24, 0.26, H), "birch", bev=0.04)
            box(a, f"Foot{sd}", (x, 0, 0), (0.24, D, 0.28), "birch", bev=0.04)
            n0 = len(a.parts)
            a.rbox(f"Brace{sd}", (-0.09, -0.1, 0), (0.09, 0.1, 2.35), "birch", bev=0.03)
            move(a, n0, T(x, -0.8, 0.15) @ rot(-42, "X"))
        for k, (y, z) in enumerate(((D / 2 - 0.17, 5.6), (D / 2 - 0.17, 2.2))):
            box(a, f"Rail{k}", (0, y, z), (W - 0.1, 0.22, 0.34), "birch", bev=0.04)
        # floor tray with padded slots, pegs between the boards on the top rail
        box(a, "Tray", (0, -0.35, 0.02), (W - 0.1, 1.05, 0.24), "birch", bev=0.03)
        box(a, "Pad", (0, -0.35, 0.24), (W - 0.4, 0.85, 0.05), "rubber", bev=0.01)
        box(a, "Lip", (0, -0.86, 0.02), (W - 0.1, 0.12, 0.48), "birch", bev=0.03)
        for k in range(5):
            x = -3.24 + 1.62 * k
            if 0 < k < 4:
                a.tube(f"Peg{k}", (x, D / 2 - 0.2, 5.77), (x, D / 2 - 1.0, 5.9), 0.085, 0.085, "canvas_dk", seg=10, cap_round=0.4)
                a.tube(f"Pin{k}", (x, D / 2 - 0.2, 5.77), (x, D / 2 - 1.12, 5.92), 0.045, 0.045, "birch", seg=8)
        boards = ((8.3, 1.42, [(0, 0.12, "sea_navy"), (0.12, 0.72, "sea_canvas"), (0.72, 0.78, "sea_navy"), (0.78, 1, "sea_canvas")]),
                  (7.5, 1.36, [(0, 0.5, "sea_aqua"), (0.5, 0.56, "sea_canvas"), (0.56, 1, "sea_aqua")]),
                  (8.6, 1.45, [(0, 0.6, "c_cream"), (0.6, 0.64, "sea_red"), (0.64, 0.68, "c_cream"), (0.68, 0.72, "sea_red"), (0.72, 1, "c_cream")]),
                  (7.1, 1.36, [(0, 0.3, "fab_mustard"), (0.3, 1, "bed_w")]))
        for k, (L, w, bands) in enumerate(boards):
            n0 = len(a.parts)
            surfboard(a, f"Bd{k}", L, w, bands)
            move(a, n0, T(-2.43 + 1.62 * k, -0.32, 0.2) @ rot(-10.5, "X"))


def cooler(lib):
    W, D, H = 2.8, 1.95, 1.95
    with lib.asset("CondoCooler", CAT, notes="Roto-moulded beach cooler.") as a:
        rr = lambda s, z, e=0.0: [(x, y, z) for x, y in rrect(W * s - e, D * s - e, 0.22, 4)]
        loft(a, "Body", [rr(0.88, 0.1), rr(0.9, 0.16), rr(0.97, H - 0.55), rr(0.97, H - 0.48)], "sea_aqua")
        loft(a, "Gasket", [rr(0.93, H - 0.5), rr(0.93, H - 0.42)], "rubber")
        loft(a, "Lid", [rr(0.985, H - 0.44), rr(1, H - 0.38), rr(1, H - 0.14), rr(0.97, H - 0.06), rr(0.9, H - 0.02), rr(0.86, H - 0.02), rr(0.84, H - 0.05)], "sea_canvas")
        for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            box(a, f"Foot{k}", (sx * (W / 2 - 0.42), sy * (D / 2 - 0.36), 0), (0.36, 0.3, 0.14), "rubber", bev=0.03)
        for sd in (-1, 1):
            x = sd * 0.72
            box(a, f"Latch{sd}", (x, -D / 2 + 0.0, H - 0.78), (0.24, 0.12, 0.56), "rubber", bev=0.04, seg=2)
            y = 0.62
            hx = sd * (W / 2 + 0.0)
            a.sweep(f"Rope{sd}", [(hx - sd * 0.06, -y, H - 0.75), (hx + sd * 0.09, -y * 0.8, H - 1.05), (hx + sd * 0.09, y * 0.8, H - 1.05), (hx - sd * 0.06, y, H - 0.75)], 0.045,
                    "canvas", res=5)
            a.tube(f"Grip{sd}", (hx + sd * 0.105, -0.36, H - 1.11), (hx + sd * 0.105, 0.36, H - 1.11), 0.085, 0.085, "rubber", seg=10)
        box(a, "Badge", (0, -D / 2 + 0.055, H - 0.98), (0.62, 0.05, 0.26), "sea_navy", bev=0.015)
        a.tube("Drain", (W / 2 - 0.12, -0.55, 0.36), (W / 2 + 0.03, -0.55, 0.36), 0.11, 0.09, "rubber", seg=10)


if __name__ == "__main__":
    lib = Library("gen_condo_props")
    counter(lib, "CondoCounterLeft", 7.36, [("pair", 2.6), ("drawers", 1.9)], blind=2.87, notes="Corner run left of RangeA (3.0 wide); the left 2.85 is the blind corner.")
    counter(lib, "CondoCounterRight", 5.6, [("drawers", 1.9), ("pair", 3.7)], notes="Between RangeA and the fridge.")
    counter(lib, "CondoCounterWest", 10.88, [("drawers", 2.0), ("pair", 3.4), ("pair", 3.4), ("drawers", 2.0)], notes="Side run meeting CondoCounterLeft in the corner.")
    island(lib)
    dual_bin(lib)
    dining_table(lib)
    dining_chair(lib)
    rug(lib)
    coffee_table(lib)
    palm(lib)
    beam(lib, "CondoFallenBeamLong", 13.0, 7.9, 11)
    beam(lib, "CondoFallenBeamShort", 7.9, 4.6, 12)
    ceiling_fan(lib)
    crushed_armchair(lib)
    smashed_tv(lib)
    splintered_table(lib)
    debris(lib)
    bed(lib, "CondoTwinBed", 4.88, 9.3, True, "sea_navy")
    bed(lib, "CondoKingBed", 9.49, 9.9, False, "sea_aqua")
    louvre_closet(lib, "CondoReachInCloset", 7.8, 3.0, 9.0, 4)
    louvre_closet(lib, "CondoEntryCloset", 9.0, 2.7, 9.0, 4)
    tub_shower(lib)
    double_vanity(lib)
    mats(lib)
    entry_bench(lib)
    laundry_shelf(lib)
    gear_shelving(lib)
    surf_rack(lib)
    cooler(lib)
    lib.finish()
