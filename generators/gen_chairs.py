"""F3 chairs and benches: everything people sit on that is not upholstery (ASSET_LIB.md 4.1).

Sizes, colours and cleaning parts match the Suburban House (reference/suburban-house/HouseFurniture.py, HouseYard.py).
Front faces -Y; back legs / backrests are at +Y. 1 unit = 1 stud. Category "Seating".

Brief (seen from standing height, 5-stud avatar; players steam-clean the seats)
- DiningChairA 1.9 x 1.9 x 4.4 (Dining_Chair*): walnut. Square tapered front legs, one-piece raked back
  legs that become the back posts, seat aprons tenoned into the legs, H stretcher of turned rods, curved
  crest rail + lower back rail with 3 slats between them. Upholstered linen seat = DiningChairA_CleanSeat
  (CA_Steam_DiningSeat: 1.78 x 1.66, z 1.7-2.2).
- BarStoolA 1.5 x 1.5 x 2.9 (Kitchen_Stool*): turned oak seat with a dished top on a black metal plate,
  4 splayed tubular legs welded to the plate, footring at z 0.85, rubber glides.
- DeskChairA 1.8 x 1.8 x 4.0 (Bedroom2_DeskChair): birch. Round tapered splayed legs, aprons, seat board,
  green seat pad (DeskChairA_CleanSeat), round back posts with a bent-ply curved backrest and a back rail.
- OfficeChairA 2.3 x 2.2 x 4.6 (Office_Chair): 5-star black base with casters, black telescoping shroud
  and chrome gas lift, tilt mechanism, black seat shell, padded grey seat = OfficeChairA_CleanSeat
  (CA_Steam_OfficeChairSeat: 1.9 x 1.8 x 0.45, z 1.8-2.25), padded back with lumbar on a back shell and
  spine, T armrests.
- PatioChairA 2.1 x 2.1 x 4.3 (Patio_Chair*, outdoor): bent dark metal tube frame (front leg -> arm ->
  back post loops, U back frame), seat rails + slats, curved back slats, cream seat cushion
  (PatioChairA_CleanCushion), rubber glides.
- FoyerBenchA 3.4 x 1.5 x 1.9 (oak, terra cushion, woven basket on the shelf), LaundryBenchA 3.3 x 1.6 x 1.9
  (birch, green), WindowBenchA 6.0 x 1.4 x 1.9 (walnut, linen, centre legs, 2 cushions): tapered legs, aprons,
  end stretchers carrying a slatted shelf, seat board, cushion(s) = <Asset>_CleanCushion[1|2].
Budget <= 2,500 tris each. Collision Hull (chairs, stool), Box (benches).
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "cafe_shell": ("D9A441", 0.45, 0.0, "SmoothPlastic", 0),
})

TAU = math.tau
UP = Vector((0, 0, 1))


# ------------------------------------------------------------------ local shape helpers
def rrect(w, d, r, segs):
    """Rounded rectangle outline (CCW), 4 * (segs + 1) points."""
    r = max(0.004, min(r, 0.49 * w, 0.49 * d))
    pts = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180),
                       (w / 2 - r, -d / 2 + r, 270)):
        for k in range(segs + 1):
            ang = R(a0 + 90 * k / segs)
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def bridge(bm, l1, l2):
    n = len(l1)
    for k in range(n):
        bm.faces.new((l1[k], l1[(k + 1) % n], l2[(k + 1) % n], l2[k]))


def bar(a, role, pts, sec, swatch, hint=(0, 0, 1), corner=0.03, cseg=2, cap=0.02, keep=False):
    """Rounded-rect section lofted along a polyline. sec = (w, d) or one per point; w lies across
    (perpendicular to hint), d lies along hint. Ends get a small chamfer (cap)."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    secs = sec if isinstance(sec[0], (tuple, list)) else [sec] * n
    hint = Vector(hint)
    bm = bmesh.new()
    loops = []

    def ring(p, u, v, w, d, c):
        return [bm.verts.new(p + u * x + v * y) for x, y in rrect(w, d, c, cseg)]

    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        u = t.cross(hint)
        if u.length < 1e-6:
            u = t.cross(Vector((1, 0, 0)))
        u.normalize()
        v = u.cross(t)
        w, d = secs[i]
        if cap and i == 0:
            loops.append(ring(p, u, v, w - 2 * cap, d - 2 * cap, corner - cap * 0.5))
            p = p + t * cap
        if cap and i == n - 1:
            loops.append(ring(p - t * cap, u, v, w, d, corner))
            loops.append(ring(p, u, v, w - 2 * cap, d - 2 * cap, corner - cap * 0.5))
        else:
            loops.append(ring(p, u, v, w, d, corner))
    for l1, l2 in zip(loops, loops[1:]):
        bridge(bm, l1, l2)
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1][::-1])
    return a._finish(role, bm, swatch, keep=keep)


def pipe(a, role, pts, r, swatch, fillet=0.22, seg=8, arc=4, keep=False):
    """Round tube along a polyline with rounded (filleted) corners, parallel-transport frames,
    chamfered ends."""
    P = [Vector(p) for p in pts]
    path = [P[0]]
    for i in range(1, len(P) - 1):
        A, B, C = P[i - 1], P[i], P[i + 1]
        L = min(fillet, (A - B).length * 0.45, (C - B).length * 0.45)
        q1, q2 = B + (A - B).normalized() * L, B + (C - B).normalized() * L
        for k in range(arc + 1):
            s = k / arc
            path.append(q1 * (1 - s) ** 2 + B * 2 * s * (1 - s) + q2 * s * s)
    path.append(P[-1])
    n = len(path)
    tans = [(path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized() for i in range(n)]
    nrm = tans[0].cross(UP if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))).normalized()
    bm = bmesh.new()
    loops = []
    c = r * 0.3

    def ring(p, nv, bv, rr):
        return [bm.verts.new(p + (nv * math.cos(TAU * k / seg) + bv * math.sin(TAU * k / seg)) * rr)
                for k in range(seg)]

    prev = tans[0]
    for i, p in enumerate(path):
        t = tans[i]
        nrm = prev.rotation_difference(t) @ nrm
        prev = t
        b = t.cross(nrm)
        if i == 0:
            loops.append(ring(p, nrm, b, r - c))
            loops.append(ring(p + t * c, nrm, b, r))
        elif i == n - 1:
            loops.append(ring(p - t * c, nrm, b, r))
            loops.append(ring(p, nrm, b, r - c))
        else:
            loops.append(ring(p, nrm, b, r))
    for l1, l2 in zip(loops, loops[1:]):
        bridge(bm, l1, l2)
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1][::-1])
    return a._finish(role, bm, swatch, keep=keep)


def slab(a, role, w, d, t, swatch, r=0.15, rb=0.03, rt=0.06, segs=3, inner=(0.72, 0.45, 0.2), bseg=1, tseg=2,
         shape=None, loc=(0, 0, 0), rot=(0, 0, 0), keep=False):
    """Seat / cushion / board: rounded-rect outline, bottom roll rb, top roll rt, flat bottom at z = 0,
    top at z = t made of concentric rings: shape(x, y) -> dz dishes or wraps it; shape.dome (set by crown())
    lifts each ring evenly so the crown has no diagonal creases."""
    prof = []
    if rb > 0:
        for k in range(bseg + 1):
            ang = (math.pi / 2) * k / bseg
            prof.append((rb * (1 - math.sin(ang)), rb * (1 - math.cos(ang))))
    else:
        prof.append((0.0, 0.0))
    for k in range(tseg + 1):
        ang = (math.pi / 2) * k / tseg
        prof.append((rt * (1 - math.cos(ang)), t - rt + rt * math.sin(ang)))
    bm = bmesh.new()
    loops = []
    dome = getattr(shape, "dome", 0.0)

    def mk(x, y, z, wgt):
        dz = shape(x, y) * wgt if shape else 0.0
        return bm.verts.new((x, y, z + dz))

    for ins, z in prof:
        wgt = max(0.0, min(1.0, (z - t * 0.5) / (t * 0.5))) ** 2
        loops.append([mk(x, y, z, wgt) for x, y in rrect(w - 2 * ins, d - 2 * ins, r - ins, segs)])
    tw, td, tr = w - 2 * prof[-1][0], d - 2 * prof[-1][0], r - prof[-1][0]
    for s in inner:
        # inner rings get rounder toward the middle so the crown has no diagonal creases
        sw, sd = tw * s, td * s
        rk = tr * s + (0.49 * min(sw, sd) - tr * s) * (1 - s)
        loops.append([mk(x, y, t + dome * (1 - s * s), 1.0) for x, y in rrect(sw, sd, rk, segs)])
    for l1, l2 in zip(loops, loops[1:]):
        bridge(bm, l1, l2)
    bm.faces.new(loops[0])
    c = mk(0.0, 0.0, t + dome, 1.0)
    last = loops[-1]
    for k in range(len(last)):
        bm.faces.new((last[k], last[(k + 1) % len(last)], c))
    return a._finish(role, bm, swatch, loc=loc, rot=rot, keep=keep)


def tray(a, role, w, d, h, wall, swatch, r=0.12, flare=0.05, segs=2, ribs=4, loc=(0, 0, 0)):
    """Open container (woven basket): flared walls with woven ribs, a rim and a hollow inside."""
    bm = bmesh.new()
    loops = []
    nz = ribs * 2 + 1
    for k in range(nz + 1):
        z = h * k / nz
        f = flare * (1 - z / h)
        bump = 0.012 if (k % 2 and k < nz) else 0.0
        loops.append([bm.verts.new((x, y, z)) for x, y in rrect(w - 2 * f + 2 * bump, d - 2 * f + 2 * bump, r, segs)])
    loops.append([bm.verts.new((x, y, h)) for x, y in rrect(w - 2 * wall, d - 2 * wall, r - wall, segs)])
    fb = flare - wall
    loops.append([bm.verts.new((x, y, wall * 1.5)) for x, y in rrect(w - 2 * fb - 2 * flare, d - 2 * fb - 2 * flare,
                                                                       r - wall, segs)])
    for l1, l2 in zip(loops, loops[1:]):
        bridge(bm, l1, l2)
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1][::-1])
    return a._finish(role, bm, swatch, loc=loc)


def turned(a, role, p0, p1, prof, swatch, seg=10):
    """Turned rod from p0 to p1: prof = [(radius, fraction of length)] (ends closed automatically)."""
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    pr = [(0, 0)] + [(rr, f * L) for rr, f in prof] + [(0, L)]
    q = UP.rotation_difference((p1 - p0).normalized())
    return a.lathe(role, pr, swatch, seg=seg, loc=p0, rot=q.to_euler())


def along(pts, z):
    """Point on a polyline (sorted by z) at height z."""
    pts = [Vector(p) for p in pts]
    for p, q in zip(pts, pts[1:]):
        if p.z <= z <= q.z:
            s = (z - p.z) / (q.z - p.z)
            return p.lerp(q, s)
    return pts[0] if z < pts[0].z else pts[-1]


def crown(w, d, h, front_drop=0.0):
    hd = d / 2

    def f(x, y):
        if front_drop and y < -0.55 * hd:
            return -front_drop * ((-y / hd - 0.55) / 0.45) ** 2
        return 0.0
    f.dome = h
    return f


# ------------------------------------------------------------------ assets
def dining_chair(lib, name, wood="walnut", fab="fab_linen", w=1.9, d=1.9, h=4.4):
    hx, hy = w / 2, d / 2
    lx, fy = hx - 0.11, -hy + 0.11
    zs = 1.62  # top of legs / aprons
    with lib.asset(name, category="Seating", collision="Hull") as a:
        for sx in (-1, 1):
            # front leg: square, tapering toward the floor
            a.rbox(f"LegF{sx}", (sx * lx - 0.065, fy - 0.065, 0), (sx * lx + 0.065, fy + 0.065, zs), wood, bev=0.025,
                   seg=2, taper=(1.3, 1.3))
        # back legs: one piece each, kicked back at the foot and raked back above the seat
        post = [(0, 0.86, 0), (0, 0.81, 0.9), (0, 0.8, zs), (0, 0.83, 2.6), (0, 0.87, h)]
        for sx in (-1, 1):
            bar(a, f"Post{sx}", [(sx * lx, y, z) for _, y, z in post],
                [(0.13, 0.13), (0.15, 0.15), (0.16, 0.17), (0.155, 0.14), (0.15, 0.12)], wood, hint=(0, 1, 0),
                corner=0.035, cap=0.025)
        # seat aprons, ends buried in the legs
        a.rbox("ApronF", (-lx, fy - 0.045, 1.34), (lx, fy + 0.035, zs), wood, bev=0.02)
        a.rbox("ApronB", (-lx, 0.76, 1.34), (lx, 0.84, zs), wood, bev=0.02)
        for sx in (-1, 1):
            a.rbox(f"ApronS{sx}", (sx * lx - 0.04, fy, 1.34), (sx * lx + 0.04, 0.8, zs), wood, bev=0.02)
        # seat deck (wood rim shows under the cushion)
        slab(a, "Deck", w, d - 0.04, 0.12, wood, r=0.1, rb=0.025, rt=0.04, segs=2, inner=(), tseg=1,
             loc=(0, -0.02, 1.6))
        # H stretcher: turned rods
        tprof = [(0.04, 0.0), (0.04, 0.08), (0.05, 0.3), (0.055, 0.5), (0.05, 0.7), (0.04, 0.92), (0.04, 1.0)]
        for sx in (-1, 1):
            yb = along([(sx * lx, y, z) for _, y, z in post], 0.5).y
            turned(a, f"StretchS{sx}", (sx * lx, fy, 0.5), (sx * lx, yb, 0.5), tprof, wood)
        turned(a, "StretchH", (-lx, 0.0, 0.5), (lx, 0.0, 0.5), tprof, wood)
        # crest rail and lower back rail: curved in plan (concave toward the sitter)
        def rail(role, z0, ht, th, curve, arch=0.0):
            """Bottom edge flat at z0; top arches up by `arch` in the middle."""
            xs = [-lx + 2 * lx * k / 6 for k in range(7)]
            hs = [ht + arch * (1 - (x / lx) ** 2) for x in xs]
            pts = [(x, along(post, z0 + hh / 2).y + curve * (1 - (x / lx) ** 2), z0 + hh / 2) for x, hh in zip(xs, hs)]
            bar(a, role, pts, [(th, hh) for hh in hs], wood, hint=(0, 0, 1), corner=0.03, cap=0.0)
        rail("Crest", 3.84, 0.4, 0.11, 0.07, arch=0.1)
        rail("BackRail", 2.3, 0.13, 0.08, 0.07)
        for i, x in enumerate((-0.4, 0.0, 0.4)):
            cz = [2.3, 3.1, 3.95]
            bar(a, f"Slat{i}", [(x, along(post, z).y + 0.07 * (1 - (x / lx) ** 2), z) for z in cz],
                [(0.17, 0.055), (0.19, 0.055), (0.21, 0.055)], wood, hint=(0, 1, 0), corner=0.02, cap=0.0)
        # upholstered seat = cleaning surface (CA_Steam_DiningSeat)
        slab(a, "CleanSeat", 1.78, 1.66, 0.42, fab, r=0.2, rb=0.05, rt=0.13, segs=3,
             shape=crown(1.78, 1.66, 0.05, front_drop=0.04), loc=(0, -0.09, 1.7))


def bar_stool(lib, name, wood="oak", metal="blk_metal"):
    with lib.asset(name, category="Seating", collision="Hull") as a:
        top = smooth_profile([(0.0, 2.855), (0.3, 2.86), (0.55, 2.885), (0.69, 2.905)], 3)
        a.lathe("Seat", top + [(0.735, 2.895), (0.75, 2.86), (0.75, 2.72), (0.735, 2.66), (0.7, 2.635), (0, 2.635)],
                wood, seg=28)
        a.lathe("Plate", [(0, 2.56), (0.42, 2.56), (0.46, 2.6), (0.46, 2.64), (0, 2.64)], metal, seg=20)
        ft, tp, zt = 0.68, 0.37, 2.6
        rad = lambda z: ft + (tp - ft) * z / zt  # noqa: E731
        for k in range(4):
            ang = R(45 + 90 * k)
            cs, sn = math.cos(ang), math.sin(ang)
            a.tube(f"Leg{k}", (ft * cs, ft * sn, 0.03), (tp * cs, tp * sn, zt), 0.05, 0.045, metal, seg=10)
            a.lathe(f"Glide{k}", [(0, 0), (0.065, 0), (0.07, 0.025), (0.055, 0.07), (0, 0.07)], "rubber", seg=10,
                    loc=(ft * cs, ft * sn, 0))
        zr, rr = 0.85, 0.042
        R0 = rad(zr) - 0.01
        a.lathe("Footring", [(R0 + rr * math.cos(TAU * i / 6), zr + rr * math.sin(TAU * i / 6)) for i in range(6)],
                metal, seg=24, closed=True)


def desk_chair(lib, name, wood="birch", fab="fab_green"):
    zs = 1.72
    with lib.asset(name, category="Seating", collision="Hull") as a:
        front = lambda sx: ((sx * 0.8, -0.8, 0), (sx * 0.72, -0.72, zs))  # noqa: E731
        back = lambda sx: [(sx * 0.8, 0.8, 0), (sx * 0.72, 0.72, zs), (sx * 0.72, 0.76, 2.8), (sx * 0.72, 0.8, 3.98)]  # noqa
        for sx in (-1, 1):
            f0, f1 = front(sx)
            a.tube(f"LegF{sx}", f0, f1, 0.055, 0.08, wood, seg=12, cap_round=0.0)
            bar(a, f"Post{sx}", back(sx), [(0.11, 0.11), (0.16, 0.16), (0.13, 0.13), (0.12, 0.12)], wood,
                hint=(0, 1, 0), corner=0.08, cseg=3, cap=0.025)
        # aprons between the leg tops
        a.rbox("ApronF", (-0.72, -0.76, 1.5), (0.72, -0.69, zs), wood, bev=0.02)
        a.rbox("ApronB", (-0.72, 0.69, 1.5), (0.72, 0.76, zs), wood, bev=0.02)
        for sx in (-1, 1):
            a.rbox(f"ApronS{sx}", (sx * 0.72 - 0.035, -0.72, 1.5), (sx * 0.72 + 0.035, 0.72, zs), wood, bev=0.02)
        slab(a, "Board", 1.8, 1.76, 0.14, wood, r=0.22, rb=0.03, rt=0.05, segs=3, inner=(), tseg=1,
             loc=(0, -0.02, 1.7))
        # stretchers (round), ends in the legs
        lp = lambda sx, sy, z: Vector((sx * 0.8, sy * 0.8, 0)).lerp(Vector((sx * 0.72, sy * 0.72, zs)), z / zs)  # noqa
        for sx in (-1, 1):
            a.tube(f"StretchS{sx}", lp(sx, -1, 0.55), lp(sx, 1, 0.55), 0.04, 0.04, wood, seg=8)
        a.tube("StretchF", lp(-1, -1, 0.75), lp(1, -1, 0.75), 0.04, 0.04, wood, seg=8)
        # bent-ply backrest and a round back rail between the posts
        for role, zc, ht, th in (("Backrest", 3.5, 0.62, 0.08),):
            yc = along(back(1), zc).y
            xs = [-0.82 + 1.64 * k / 6 for k in range(7)]
            bar(a, role, [(x, yc + 0.1 * (1 - (x / 0.72) ** 2), zc) for x in xs], (th, ht), wood, hint=(0, 0, 1),
                corner=0.035, cap=0.02)
        yr = along(back(1), 2.45).y
        a.tube("BackRail", (-0.72, yr, 2.45), (0.72, yr, 2.45), 0.04, 0.04, wood, seg=8)
        slab(a, "CleanSeat", 1.6, 1.48, 0.28, fab, r=0.22, rb=0.05, rt=0.1, segs=3, shape=crown(1.6, 1.48, 0.035),
             loc=(0, -0.04, 1.83))


def office_chair(lib, name, fab="fab_grey", base="black", metal="blk_metal"):
    with lib.asset(name, category="Seating", collision="Hull") as a:
        # 5-star base: hub + arms, casters at the tips
        a.lathe("Hub", [(0, 0.27), (0.2, 0.27), (0.23, 0.32), (0.21, 0.48), (0.13, 0.54), (0, 0.54)], base, seg=14)
        for k in range(5):
            ang = -math.pi / 2 + TAU * k / 5
            c, s = math.cos(ang), math.sin(ang)
            rp = lambda rr, z: (rr * c, rr * s, z)  # noqa: E731
            bar(a, f"Arm{k}", [rp(0.0, 0.41), rp(0.5, 0.36), rp(0.93, 0.29)], [(0.17, 0.15), (0.15, 0.12), (0.12, 0.1)],
                base, hint=(0, 0, 1), corner=0.04, cseg=1, cap=0.0)  # both ends hidden (hub, hood)
            # caster: hood over a rubber wheel (wheel axis across the arm)
            a.rbox(f"Hood{k}", (-0.08, -0.11, 0.1), (0.08, 0.11, 0.3), base, bev=0.05, rot=(0, 0, ang + math.pi / 2))
            hood = a.parts[-1]
            hood.location = rp(0.98, 0.2)
            axis = Vector((-s, c, 0))
            a.lathe(f"Wheel{k}", [(0, -0.075), (0.09, -0.075), (0.115, -0.03), (0.115, 0.03), (0.09, 0.075), (0, 0.075)],
                    "rubber", seg=8, loc=rp(1.0, 0.115), rot=UP.rotation_difference(axis).to_euler())
        # gas lift: telescoping black shroud, chrome cylinder
        a.lathe("Shroud", [(0, 0.5), (0.11, 0.5), (0.11, 0.98), (0.095, 1.0), (0.095, 1.14), (0.08, 1.16), (0, 1.16)],
                base, seg=16)
        a.tube("Lift", (0, 0, 1.1), (0, 0, 1.56), 0.065, 0.065, "chrome", seg=12)
        # tilt mechanism + paddle lever
        a.rbox("Mech", (-0.32, -0.38, 1.5), (0.32, 0.36, 1.7), metal, bev=0.04)
        a.tube("Lever", (0.25, -0.15, 1.58), (0.8, -0.32, 1.56), 0.025, 0.02, metal, seg=8)
        a.lathe("LeverKnob", [(0, -0.06), (0.04, -0.05), (0.045, 0.03), (0, 0.06)], base, seg=10, loc=(0.82, -0.33, 1.56),
                rot=UP.rotation_difference(Vector((0.95, -0.3, 0))).to_euler())
        # seat shell + padded seat (cleaning surface, CA_Steam_OfficeChairSeat)
        slab(a, "SeatShell", 1.82, 1.72, 0.12, base, r=0.32, rb=0.0, rt=0.04, segs=2, inner=(), tseg=1,
             loc=(0, -0.05, 1.68))
        slab(a, "CleanSeat", 1.9, 1.8, 0.43, fab, r=0.36, rb=0.08, rt=0.15, segs=4, inner=(0.7, 0.4),
             shape=crown(1.9, 1.8, 0.05, front_drop=0.07), loc=(0, -0.05, 1.79))
        # padded back on a shell, reclined a few degrees
        tilt = R(86)
        up = Vector((0, math.cos(tilt), math.sin(tilt)))
        nb = Vector((0, math.sin(tilt), -math.cos(tilt)))  # backward normal
        bl = Vector((0, 1.0, 2.42))  # back face, bottom centre of the cushion

        def back_shape(x, y):
            ly = y + 1.075  # 0 at the bottom edge
            return (0.06 * math.exp(-((ly - 0.62) / 0.38) ** 2) * max(0, 1 - (x / 0.92) ** 2)
                    + 0.05 * (x / 0.92) ** 4)
        slab(a, "BackPad", 1.85, 2.15, 0.24, fab, r=0.4, rb=0.05, rt=0.12, segs=4, inner=(0.7, 0.4), shape=back_shape,
             loc=bl + up * 1.075, rot=(tilt, 0, 0))
        slab(a, "BackShell", 1.74, 2.0, 0.08, base, r=0.34, rb=0.0, rt=0.03, segs=2, inner=(), tseg=1,
             loc=bl + up * 1.075 - nb * 0.02, rot=(tilt + math.pi, 0, 0))  # flipped: 0.02 inside the pad
        sp = lambda ly: bl + up * ly + nb * 0.1  # noqa: E731  (front face 0.01 into the shell)
        bar(a, "Spine", [(0, 0.2, 1.6), (0, 0.8, 1.62), sp(-0.25), sp(0.35), sp(1.0)],
            [(0.1, 0.3), (0.1, 0.28), (0.1, 0.26), (0.1, 0.26), (0.1, 0.24)], metal, hint=(1, 0, 0), corner=0.03,
            cseg=1, cap=0.02)
        # T armrests
        for sx in (-1, 1):
            bar(a, f"ArmPost{sx}", [(sx * 0.25, -0.05, 1.6), (sx * 0.88, -0.05, 1.62), (sx * 1.06, -0.05, 1.82),
                                    (sx * 1.06, 0.02, 2.84)], (0.09, 0.18), metal, hint=(0, 1, 0), corner=0.03,
                cseg=1, cap=0.02)
            slab(a, f"ArmPad{sx}", 0.26, 1.05, 0.11, base, r=0.11, rb=0.02, rt=0.04, segs=2, inner=(), tseg=1,
                 loc=(sx * 1.06, 0.06, 2.8))


def patio_chair(lib, name, frame="blk_metal", fab="bed_w"):
    xs, rr = 0.88, 0.055
    with lib.asset(name, category="Seating", collision="Hull") as a:
        postpts = lambda sx: [(sx * xs, 0.85, 0.05), (sx * xs, 0.86, 2.0), (sx * xs, 1.0, 4.18)]  # noqa: E731
        post = postpts(1)
        # U back frame: left foot -> up -> across the top -> right foot
        pipe(a, "BackFrame", postpts(-1) + postpts(1)[::-1], rr, frame, fillet=0.3)
        ya = along(post, 2.85).y
        for sx in (-1, 1):
            # front leg -> arm -> into the back post
            pipe(a, f"SideLoop{sx}", [(sx * xs, -0.85, 0.05), (sx * xs, -0.85, 2.85), (sx * xs, ya, 2.85)], rr, frame,
                 fillet=0.28)
            pipe(a, f"SeatRail{sx}", [(sx * xs, -0.85, 1.84), (sx * xs, along(post, 1.84).y, 1.84)], rr * 0.85, frame)
            for y in (-0.85, 0.855):
                a.lathe(f"Glide{sx}{y}", [(0, 0), (0.07, 0), (0.075, 0.03), (0.06, 0.085), (0, 0.085)], "rubber",
                        seg=10, loc=(sx * xs, y, 0))
        pipe(a, "RailF", [(-xs, -0.85, 1.84), (xs, -0.85, 1.84)], rr * 0.85, frame)
        pipe(a, "RailB", [(-xs, along(post, 1.84).y, 1.84), (xs, along(post, 1.84).y, 1.84)], rr * 0.85, frame)
        # seat slats on the side rails
        for i in range(5):
            y = -0.68 + 0.34 * i
            a.rbox(f"SeatSlat{i}", (-xs, y - 0.12, 1.86), (xs, y + 0.12, 1.94), frame, bev=0.025)
        # curved back slats between the posts
        for i, zc in enumerate((2.55, 2.95, 3.35, 3.75)):
            yc = along(post, zc).y
            xx = [-xs + 2 * xs * k / 6 for k in range(7)]
            bar(a, f"BackSlat{i}", [(x, yc + 0.06 * (1 - (x / xs) ** 2), zc) for x in xx], (0.05, 0.22), frame,
                hint=(0, 0, 1), corner=0.02, cseg=1, cap=0.0)
        slab(a, "CleanCushion", 1.66, 1.62, 0.27, fab, r=0.18, rb=0.06, rt=0.1, segs=3,
             shape=crown(1.66, 1.62, 0.035), loc=(0, -0.03, 1.93))


def bench(lib, name, w, d, wood, fab, basket=False, mid=False, cushions=1):
    lx, ly = w / 2 - 0.14, d / 2 - 0.12
    zt = 1.44  # leg tops (inside the seat board)
    with lib.asset(name, category="Seating", collision="Box") as a:
        xs = (-lx, 0.0, lx) if mid else (-lx, lx)
        for x in xs:
            for sy in (-1, 1):
                a.rbox(f"Leg{x:.1f}{sy}", (x - 0.07, sy * ly - 0.07, 0), (x + 0.07, sy * ly + 0.07, zt), wood, bev=0.025,
                       seg=2, taper=(1.22, 1.22))
            # end / mid stretcher carrying the shelf
            a.rbox(f"Stretch{x:.1f}", (x - 0.045, -ly, 0.34), (x + 0.045, ly, 0.47), wood, bev=0.02)
        for sy in (-1, 1):
            a.rbox(f"ApronL{sy}", (-lx, sy * ly - 0.04, 1.16), (lx, sy * ly + 0.04, zt), wood, bev=0.02)
        for sx in (-1, 1):
            a.rbox(f"ApronS{sx}", (sx * lx - 0.04, -ly, 1.16), (sx * lx + 0.04, ly, zt), wood, bev=0.02)
        # slatted shelf on the stretchers
        n = 4
        for i in range(n):
            y = -ly + 0.14 + (2 * ly - 0.28) * i / (n - 1)
            a.rbox(f"Shelf{i}", (-lx - 0.03, y - 0.1, 0.45), (lx + 0.03, y + 0.1, 0.52), wood, bev=0.02)
        slab(a, "Board", w, d, 0.17, wood, r=0.08, rb=0.025, rt=0.045, segs=2, inner=(), tseg=2, loc=(0, 0, 1.42))
        cw = (w - 0.12 - 0.04 * (cushions - 1)) / cushions
        for i in range(cushions):
            cx = -w / 2 + 0.06 + cw / 2 + i * (cw + 0.04)
            slab(a, f"CleanCushion{i + 1}" if cushions > 1 else "CleanCushion", cw, d - 0.1, 0.3, fab, r=0.14, rb=0.05,
                 rt=0.11, segs=3, shape=crown(cw, d - 0.1, 0.03), loc=(cx, 0, 1.57))
        if basket:
            tray(a, "Basket", 1.1, 0.95, 0.6, 0.05, "cardboard", loc=(0.8 if w > 3.2 else 0.7, 0.0, 0.51))


def waiting_bench(lib, name, w=8.0, d=2.5, fab="fab_blue", metal="blk_metal"):
    """Upholstered waiting bench: metal frame + legs, seat cushion (CleanSeat) and reclined back cushion (CleanBack)."""
    hx = w / 2
    with lib.asset(name, category="Seating", collision="Hull") as a:
        for sx in (-1, 0, 1):
            x = sx * (hx - 0.45)
            for sy in (-1, 1):
                y = sy * 0.95
                a.rbox(f"Leg{sx}{sy}", (x - 0.1, y - 0.1, 0.08), (x + 0.1, y + 0.1, 1.3), metal, bev=0.025, seg=2,
                       taper=(0.85, 0.85))
                a.rbox(f"Foot{sx}{sy}", (x - 0.2, y - 0.2, 0.0), (x + 0.2, y + 0.2, 0.1), "rubber", bev=0.03)
            # cross rail tying front and back legs
            a.rbox(f"Cross{sx}", (x - 0.06, -0.95, 0.5), (x + 0.06, 0.95, 0.62), metal, bev=0.02)
        for sy in (-1, 1):  # long rails under the seat
            a.rbox(f"Rail{sy}", (-hx + 0.1, sy * 0.95 - 0.09, 1.0), (hx - 0.1, sy * 0.95 + 0.09, 1.32), metal, bev=0.03,
                   seg=2)
        a.rbox("SeatBase", (-hx + 0.15, -1.1, 1.22), (hx - 0.15, 1.1, 1.32), metal, bev=0.03)
        slab(a, "CleanSeat", w - 0.3, 2.3, 0.36, fab, r=0.2, rb=0.06, rt=0.12, segs=3, inner=(0.75, 0.45),
             shape=crown(w - 0.3, 2.3, 0.04, front_drop=0.05), loc=(0, -0.05, 1.28))
        tilt = R(82)
        up = Vector((0, math.cos(tilt), math.sin(tilt)))
        bl = Vector((0, 0.95, 1.9))  # back plane, bottom centre
        bh = 1.7
        slab(a, "CleanBack", w - 0.6, bh, 0.4, fab, r=0.2, rb=0.06, rt=0.12, segs=3, inner=(0.75, 0.45),
             shape=crown(w - 0.6, bh, 0.04), loc=bl + up * (bh / 2), rot=(tilt, 0, 0))
        # back posts (behind the cushion) + rear rail
        for x in (-hx + 0.45, -1.35, 1.35, hx - 0.45):
            bar(a, f"Post{x:.1f}", [(x, 0.95, 1.2), (x, 1.1, 1.9), (x, 1.2, 3.3)], [(0.2, 0.18), (0.2, 0.2), (0.2, 0.2)],
                metal, hint=(0, 1, 0), corner=0.04, cseg=1, cap=0.02)
        a.rbox("BackRail", (-hx + 0.35, 1.05, 2.15), (hx - 0.35, 1.3, 2.35), metal, bev=0.04)


def cafe_chair(lib, name, shell="cafe_shell", metal="blk_metal"):
    """Simple cafe chair: dished moulded seat shell, curved moulded back, 4 thin splayed metal legs."""
    with lib.asset(name, category="Seating", collision="Hull") as a:
        def dish(x, y):
            return -0.05 * max(0.0, 1 - (x / 0.7) ** 2 - (y / 0.7) ** 2)
        for sx in (-1, 1):
            a.tube(f"LegF{sx}", (sx * 0.7, -0.7, 0.03), (sx * 0.56, -0.56, 1.48), 0.045, 0.04, metal, seg=8)
            a.lathe(f"GlideF{sx}", [(0, 0), (0.07, 0), (0.07, 0.03), (0.05, 0.07), (0, 0.07)], "rubber", seg=8,
                    loc=(sx * 0.7, -0.7, 0))
            post = [(sx * 0.7, 0.72, 0.03), (sx * 0.56, 0.56, 1.48), (sx * 0.56, 0.64, 2.5), (sx * 0.56, 0.7, 3.2)]
            bar(a, f"Post{sx}", post, [(0.09, 0.09)] * 4, metal, hint=(0, 1, 0), corner=0.04, cseg=2, cap=0.02)
            a.lathe(f"GlideB{sx}", [(0, 0), (0.07, 0), (0.07, 0.03), (0.05, 0.07), (0, 0.07)], "rubber", seg=8,
                    loc=(sx * 0.7, 0.72, 0))
            a.tube(f"Side{sx}", (sx * 0.56, -0.56, 1.3), (sx * 0.56, 0.56, 1.3), 0.04, 0.04, metal, seg=8)
        a.tube("Front", (-0.56, -0.56, 1.3), (0.56, -0.56, 1.3), 0.04, 0.04, metal, seg=8)
        a.tube("Stretch", (-0.65, 0.0, 0.55), (0.65, 0.0, 0.55), 0.035, 0.035, metal, seg=8)
        for sx in (-1, 1):
            a.tube(f"LowSide{sx}", (sx * 0.65, -0.66, 0.55), (sx * 0.65, 0.68, 0.55), 0.035, 0.035, metal, seg=8)
        slab(a, "Seat", 1.5, 1.5, 0.15, shell, r=0.3, rb=0.04, rt=0.07, segs=3, inner=(0.75, 0.45), shape=dish,
             loc=(0, 0, 1.38))
        xs = [-0.62 + 1.24 * k / 6 for k in range(7)]
        bar(a, "Back", [(x, 0.66 + 0.1 * (1 - (x / 0.62) ** 2), 2.85) for x in xs], (0.09, 0.7), shell, hint=(0, 0, 1),
            corner=0.04, cseg=2, cap=0.02)


if __name__ == "__main__":
    lib = Library("gen_chairs")
    dining_chair(lib, "DiningChairA")
    bar_stool(lib, "BarStoolA")
    desk_chair(lib, "DeskChairA")
    office_chair(lib, "OfficeChairA")
    patio_chair(lib, "PatioChairA")
    bench(lib, "FoyerBenchA", 3.4, 1.5, "oak", "fab_terra", basket=True)
    bench(lib, "LaundryBenchA", 3.3, 1.6, "birch", "fab_green")
    bench(lib, "WindowBenchA", 6.0, 1.4, "walnut", "fab_linen", mid=True, cushions=2)
    waiting_bench(lib, "WaitingBenchA")
    cafe_chair(lib, "CafeChairA")
    lib.finish()
