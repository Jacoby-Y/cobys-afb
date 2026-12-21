"""Vehicles: generic parked cars (no brand, no logos). Studio category Vehicles.

One parameterised car generator, car(lib, name, spec): the body is a loft of cross-sections (bottom, rocker,
side with a character line, shoulder, tumblehome greenhouse, rounded roof edge, crowned roof/hood/deck) along Y,
with plan-view rounding at the nose and tail, wheel arches cut with an exact boolean. Glass, lights, grille,
shut lines, handles, wipers and the B-pillar are "conformed" onto the body: a convex outline is gridded,
ray-cast onto the body and given a little thickness, so they follow the curved panels and sit embedded
(no floating, no sinking).

Scale: 1 ft = 1.5 studs. Front faces -Y, pivot bottom centre, tyres on z = 0.
- SedanA: mid-size 4-door sedan (sedan()), 23.2 x 9.0 x 7.6 studs, separate wheels and indicators for Traffic.
- HatchbackA: compact 5-door hatchback, 13.5 x 5.8 x 4.9 ft (20.2 x 8.7 x 7.3 studs).
Body colour is one swatch (veh_paint): recolour that MeshPart in Studio. HatchbackA (car()) has merged wheels.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_bath import join_parts  # noqa: E402

PALETTE.update({
    "veh_paint": ("3E5C7E", 0.3, 0.15, "SmoothPlastic", 0),    # body paint (recolour in Studio)
    "veh_glass": ("1C252D", 0.05, 0.3, "Glass", 0),           # tinted car glass, reads dark (no interior)
    "veh_head": ("DCE6EE", 0.08, 0.2, "Glass", 0),            # headlight lens
    "veh_tail": ("A3161F", 0.2, 0.0, "SmoothPlastic", 0),     # tail lamp red
    "veh_amber": ("E8922C", 0.3, 0.0, "SmoothPlastic", 0),    # indicators
})

CAT = "Vehicles"


# ------------------------------------------------------------------ 1D profiles
class Curve:
    """z(y) through control points: Catmull-Rom if smooth, else piecewise linear."""

    def __init__(self, pts, smooth=True):
        P = smooth_profile(pts, per_seg=10) if smooth else list(pts)
        out = [P[0]]
        for y, z in P[1:]:
            if y > out[-1][0] + 1e-6:
                out.append((y, z))
        self.P = out

    def __call__(self, y):
        P = self.P
        if y <= P[0][0]:
            return P[0][1]
        if y >= P[-1][0]:
            return P[-1][1]
        lo, hi = 0, len(P) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            if P[m][0] <= y:
                lo = m
            else:
                hi = m
        (y0, z0), (y1, z1) = P[lo], P[hi]
        return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


class Shape:
    def __init__(self, sp):
        self.sp = sp
        self.L, self.W = sp["L"], sp["W"]
        self.top = Curve(sp["top"])
        self.belt = Curve(sp["belt"], smooth=False)
        self.bot = Curve(sp["bottom"])
        self.H = max(z for _y, z in self.top.P)
        self.belt_mid = self.belt(0.0)

    def zt(self, y):
        return self.top(y)

    def zbelt(self, y):
        return min(self.belt(y), self.zt(y) - 0.18)

    def zb(self, y):
        return self.bot(y)

    def f(self, y):
        """0 on the hood/deck, 1 on the roof."""
        return clamp((self.zt(y) - self.zbelt(y) - 0.35) / (self.H - self.belt_mid - 0.35))

    def endscale(self, y):
        e = self.sp.get("end_round", 1.5)
        d = self.L / 2 - abs(y)
        if d >= e:
            return 1.0
        q = 1 - d / e
        return 1 - self.sp.get("end_pinch", 0.16) * (1 - math.sqrt(max(0.0, 1 - q * q)))

    def params(self, y):
        """Cross-section numbers at y (before the end scale)."""
        hwm = self.W / 2
        hwb = hwm - 0.12
        f = self.f(y)
        hwt = lerp(hwm - 0.38, self.sp["roof_hw"], f)
        crown = lerp(0.2, 0.12, f)
        zt = self.zt(y)
        zbelt = self.zbelt(y)
        zct = zt - crown
        r = min(lerp(0.3, 0.55, f), max(0.05, zct - zbelt - 0.02), hwt * 0.5)
        return dict(hwm=hwm, hwb=hwb, hwt=hwt, crown=crown, zt=zt, zct=zct, zbelt=zbelt, r=r, zb=self.zb(y))

    def zedge(self, y):
        """Height where the greenhouse side turns into the roof radius."""
        p = self.params(y)
        return p["zct"] - p["r"]

    def xflat(self, y):
        """Half-width of the flat(ish) top before the roof radius."""
        p = self.params(y)
        return (p["hwt"] - p["r"]) * self.endscale(y)

    def ring(self, y):
        p = self.params(y)
        hwm, hwb, hwt, zb, zbelt, zct, r = p["hwm"], p["hwb"], p["hwt"], p["zb"], p["zbelt"], p["zct"], p["r"]
        zm = zb + (zbelt - zb) * 0.6
        half = [(0.0, zb), (hwm - 0.5, zb), (hwm - 0.12, zb + 0.1), (hwm - 0.01, zb + 0.42),
                (hwm, zm), (hwm - 0.05, zbelt - 0.3), (hwb, zbelt)]
        ze = zct - r
        half.append((lerp(hwb, hwt, 0.5) + 0.04 * (ze - zbelt) / 2.5, lerp(zbelt, ze, 0.5)))
        half.append((hwt, ze))
        for a in (45, 90):
            half.append((hwt - r + r * math.cos(R(a)), ze + r * math.sin(R(a))))
        half.append(((hwt - r) * 0.55, p["zt"] - p["crown"] * 0.3))
        half.append((0.0, p["zt"]))
        s = self.endscale(y)
        half = [(x * s, z) for x, z in half]
        full = half + [(-x, z) for x, z in reversed(half[1:-1])]
        return [Vector((x, y, z)) for x, z in full]


# ------------------------------------------------------------------ geometry helpers
def stations(L, step=1.2):
    h = L / 2
    ys = [-h + k * step for k in range(int(L / step) + 1)] + [h]
    for d in (0.0, 0.06, 0.18, 0.36, 0.6, 0.9, 1.25):
        ys += [-h + d, h - d]
    ys = sorted(ys)
    out = [ys[0]]
    for y in ys[1:]:
        if y - out[-1] > 0.05:
            out.append(y)
    if abs(out[-1] - h) > 1e-6:
        out[-1] = h
    return out


def body_bmesh(shape):
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in shape.ring(y)] for y in stations(shape.L)]
    for A, B in zip(rings, rings[1:]):
        n = len(A)
        for j in range(n):
            j2 = (j + 1) % n
            bm.faces.new((A[j], A[j2], B[j2], B[j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def cut_arches(bm, shape, axles, ra, x_in):
    """Exact boolean: wheel arches (cylinders along X from |x| = x_in outward). Returns a new bmesh."""
    me = bpy.data.meshes.new("CarBodyTmp")
    bm.to_mesh(me)
    bm.free()
    body = bpy.data.objects.new("CarBodyTmp", me)
    bpy.context.scene.collection.objects.link(body)
    cb = bmesh.new()
    for s in (1, -1):
        for ay in axles:
            n = 12
            x0, x1 = s * x_in, s * (x_in + 6.0)
            r0 = [cb.verts.new((x0, ay + ra * math.cos(math.tau * k / n), shape.sp["R"] + ra * math.sin(math.tau * k / n)))
                  for k in range(n)]
            r1 = [cb.verts.new((x1, v.co.y, v.co.z)) for v in r0]
            for k in range(n):
                k2 = (k + 1) % n
                cb.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
            cb.faces.new(r0[::-1])
            cb.faces.new(r1)
    bmesh.ops.recalc_face_normals(cb, faces=cb.faces[:])
    cme = bpy.data.meshes.new("CarArchTmp")
    cb.to_mesh(cme)
    cb.free()
    cut = bpy.data.objects.new("CarArchTmp", cme)
    bpy.context.scene.collection.objects.link(cut)
    m = body.modifiers.new("B", "BOOLEAN")
    m.operation = "DIFFERENCE"
    m.object = cut
    m.solver = "EXACT"
    dg = bpy.context.evaluated_depsgraph_get()
    out = bmesh.new()
    out.from_object(body.evaluated_get(dg), dg)
    for ob in (body, cut):
        d = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(d)
    return out


def split_faces(bm, keep_fn):
    """Copy of bm holding only the faces where keep_fn(face) is true."""
    c = bm.copy()
    c.normal_update()
    dead = [f for f in c.faces if not keep_fn(f)]
    bmesh.ops.delete(c, geom=dead, context="FACES")
    loose = [v for v in c.verts if not v.link_faces]
    bmesh.ops.delete(c, geom=loose, context="VERTS")
    return c


def convex_ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if a > 0 else pts[::-1]


def rrect(u0, v0, u1, v1, r, n=3):
    r = min(r, (u1 - u0) / 2 - 1e-4, (v1 - v0) / 2 - 1e-4)
    out = []
    for cu, cv, a0 in ((u1 - r, v0 + r, -90), (u1 - r, v1 - r, 0), (u0 + r, v1 - r, 90), (u0 + r, v0 + r, 180)):
        for k in range(n + 1):
            a = R(a0 + 90 * k / n)
            out.append((cu + r * math.cos(a), cv + r * math.sin(a)))
    return out


def grow(pts, d):
    """Grow a convex polygon outward by d."""
    pts = convex_ccw(list(pts))
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2 = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        e1, e2 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n1, n2 = Vector((e1.y, -e1.x)), Vector((e2.y, -e2.x))
        b = n1 + n2
        b = n1 if b.length < 1e-6 else b.normalized()
        q = p1 + b * (d / max(0.4, b.dot(n1)))
        out.append((q.x, q.y))
    return out


def strip(p0, p1, w):
    """Thin rectangle (u, v) from p0 to p1, width w."""
    d = Vector(p1) - Vector(p0)
    n = Vector((-d.y, d.x)).normalized() * (w / 2)
    a, b = Vector(p0), Vector(p1)
    return [tuple(a - n), tuple(b - n), tuple(b + n), tuple(a + n)]


FRAMES = {
    # name: (origin far outside, U, V, ray direction D)
    "+X": (Vector((30, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))),
    "-X": (Vector((-30, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))),
    "top": (Vector((0, 0, 40)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, -1))),
    "front": (Vector((0, -40, 0)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0))),
    "rear": (Vector((0, 40, 0)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0))),
}


def conform(a, role, outline, frame, out, inn, sw, bvh, step=0.35):
    """Convex outline (u, v) in a projection frame, gridded, ray-cast onto the body (bvh), raised `out` toward the
    viewer, with side walls running `inn` into the body. Open at the back (hidden inside the body)."""
    O, U, V, D = FRAMES[frame]
    outline = convex_ccw(list(outline))
    us = [p[0] for p in outline]
    vs = [p[1] for p in outline]
    u0, u1, v0, v1 = min(us) - 0.01, max(us) + 0.01, min(vs) - 0.01, max(vs) + 0.01
    su, sv = step if isinstance(step, tuple) else (step, step)
    nu = max(1, int(math.ceil((u1 - u0) / su)))
    nv = max(1, int(math.ceil((v1 - v0) / sv)))
    bm = bmesh.new()
    grid = [[bm.verts.new((u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv, 0)) for j in range(nv + 1)]
            for i in range(nu + 1)]
    flip = U.cross(V).dot(-D) < 0
    for i in range(nu):
        for j in range(nv):
            q = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            bm.faces.new(q[::-1] if flip else q)
    n = len(outline)
    for k in range(n):
        p, q = Vector(outline[k]), Vector(outline[(k + 1) % n])
        e = q - p
        if e.length < 1e-6:
            continue
        nrm = Vector((e.y, -e.x, 0)).normalized()
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5,
                               plane_co=(p.x, p.y, 0), plane_no=nrm, clear_outer=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-3)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-4)
    hits = {}
    miss = 0
    for v in bm.verts:
        org = O + U * v.co.x + V * v.co.y
        h, _n, _i, _d = bvh.ray_cast(org, D, 200.0)
        if h is None:
            miss += 1
            h, _n, _i, _d = bvh.find_nearest(org + D * 30.0)
        hits[v] = h
    if miss:
        print(f"WARNING conform {a.name}_{role}: {miss} rays missed")
    for v in bm.verts:
        v.co = hits[v] - D * out
    bm.verts.ensure_lookup_table()
    backs = {}
    walls = []
    for e in [e for e in bm.edges if len(e.link_faces) == 1]:
        f = e.link_faces[0]
        for lp in f.loops:
            if lp.edge == e:
                va, vb = lp.vert, lp.link_loop_next.vert
                break
        for v in (va, vb):
            if v not in backs:
                backs[v] = bm.verts.new(hits[v] + D * inn)
        walls.append((vb, va, backs[va], backs[vb]))
    for w in walls:
        bm.faces.new(w)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return a._finish(role, bm, sw, recalc=False)


def rim_lathe(a, role, c, side, Rr, hw, sw):
    zo = hw - 0.06
    prof = [(0, zo + 0.02), (0.3, zo - 0.04), (Rr * 0.9, zo - 0.1), (Rr + 0.03, zo - 0.02),
            (Rr + 0.03, -hw + 0.1), (0, -hw + 0.1)]
    a.lathe(role, prof, sw, seg=14, loc=c, rot=(0, R(90) * side, 0))


def wheel(a, tag, c, sp, side):
    Rt, hw, Rr = sp["R"], sp["tw"] / 2, sp["rim"]
    prof = [(Rr, -hw + 0.02), (Rt - 0.14, -hw), (Rt, -hw + 0.16), (Rt, hw - 0.16), (Rt - 0.14, hw),
            (Rr, hw - 0.02)]
    a.lathe("Tyre" + tag, prof, "rubber", seg=14, loc=c, rot=(0, R(90) * side, 0), closed=True)
    rim_lathe(a, "Rim" + tag, c, side, Rr, hw, "steel")
    # five spoke openings: dark pockets on the rim face
    xf = c[0] + side * (hw - 0.16)
    for k in range(5):
        ang = R(72 * k + 18)
        cy, cz = c[1] + 0.58 * math.cos(ang), c[2] + 0.58 * math.sin(ang)
        a.rbox(f"Pocket{tag}{k}", (xf - 0.05, cy - 0.15, cz - 0.2), (xf + 0.05, cy + 0.15, cz + 0.2), "black",
               rot=(ang - R(90), 0, 0))


# ------------------------------------------------------------------ the car
def car(lib, name, sp, notes):
    sh = Shape(sp)
    L, W, Rt = sp["L"], sp["W"], sp["R"]
    axles = sp["axles"]
    ra = Rt + 0.3
    x_in = W / 2 - 1.2
    with lib.asset(name, category=CAT, collision="Box", notes=notes) as a:
        # ---- body shell, arches, split paint / dark (arch liners + underbody)
        bm = cut_arches(body_bmesh(sh), sh, axles, ra, x_in)
        bm.normal_update()
        bvh = BVHTree.FromBMesh(bm)

        def dark(f):
            c = f.calc_center_median()
            if f.normal.z < -0.6:
                return True
            if abs(c.x) >= x_in - 0.01:
                for ay in axles:
                    if math.hypot(c.y - ay, c.z - Rt) <= ra + 0.02:
                        return True
            return False

        a._finish("Body", split_faces(bm, lambda f: not dark(f)), "veh_paint")
        a._finish("Liners", split_faces(bm, dark), "black")
        bm.free()

        ws0, ws1 = sp["ws"]
        rw0, rw1 = sp["rw"]
        # ---- windscreen and rear glass (projected from above)
        def top_glass(role, ya, yb, frame="top", m_side=0.16):
            """Glass between ya and yb, following the flat top; projected from above (shallow glass) or from
            behind (a steep hatch window, outline in x, z)."""
            n = 8
            left, right = [], []
            for k in range(n + 1):
                y = lerp(ya, yb, k / n)
                x = sh.xflat(y) - m_side
                v = y if frame == "top" else sh.params(y)["zct"] - 0.3
                right.append((x, v))
                left.append((-x, v))
            st = (1.0, 0.35) if frame == "top" else (1.0, 0.3)
            return conform(a, role, right + left[::-1], frame, 0.04, 0.12, "veh_glass", bvh, step=st)

        top_glass("Windscreen", ws0 + 0.18, ws1 - 0.12)
        top_glass("RearGlass", rw0 + 0.1, rw1 - 0.15, sp.get("rw_frame", "top"))
        # wipers parked on the windscreen base
        for xa, xb in ((-2.9, -0.35), (-0.15, 2.4)):
            yb_ = ws0 + 0.42
            conform(a, f"Wiper{xa}", strip((xa, yb_ + 0.05), (xb, yb_ - 0.02), 0.07), "top", 0.07, 0.1, "black", bvh,
                    step=(0.8, 0.5))
        # ---- side glass (DLO), B-pillar, belt seal, mirrors, handles, shut lines
        d0, d1 = sp["dlo"]
        for s, fr in ((1, "+X"), (-1, "-X")):
            n = 16
            top, bot = [], []
            for k in range(n + 1):
                y = lerp(d0, d1, k / n)
                zt_ = sh.zedge(y) - 0.12
                zb_ = sh.zbelt(y) + 0.1
                if zt_ - zb_ > 0.08:
                    top.append((y, zt_))
                    bot.append((y, zb_))
            conform(a, f"Side{s}", bot + top[::-1], fr, 0.035, 0.12, "veh_glass", bvh, step=(1.5, 0.4))
            # belt seal under the glass
            conform(a, f"Seal{s}", [(d0, sh.zbelt(d0) - 0.02), (d1, sh.zbelt(d1) - 0.02),
                                    (d1, sh.zbelt(d1) + 0.11), (d0, sh.zbelt(d0) + 0.11)], fr, 0.035, 0.08, "black",
                    bvh, step=(2.5, 0.5))
            # B-pillar (and C-pillar black panel on the hatch)
            for yp, wp in sp["pillars"]:
                zb_ = sh.zbelt(yp)
                conform(a, f"Pillar{s}{yp}", rrect(yp - wp / 2, zb_ + 0.05, yp + wp / 2, sh.zedge(yp) - 0.04, 0.05, 1),
                        fr, 0.045, 0.1, "black", bvh, step=(0.5, 1.0))
            # door shut lines: verticals + the sill line
            ys = sp["doors"]
            zsill = sh.zb(0) + 0.36
            for yd in ys:
                zb_ = sh.zbelt(yd)
                conform(a, f"Seam{s}{yd}", strip((yd, zsill), (yd, zb_ + 0.02), 0.045), fr, 0.016, 0.05, "black",
                        bvh, step=(0.5, 0.7))
            conform(a, f"Sill{s}", strip((ys[0], zsill), (ys[-1], zsill), 0.045), fr, 0.016, 0.05, "black", bvh,
                    step=(1.6, 0.5))
            # handles near the rear edge of each door
            for yd0, yd1 in zip(ys, ys[1:]):
                yh = yd1 - 0.75
                zh = sh.zbelt(yh) - 0.45
                conform(a, f"Handle{s}{yd0}", rrect(yh - 0.42, zh - 0.1, yh + 0.42, zh + 0.1, 0.09, 1), fr, 0.07, 0.1,
                        "chrome", bvh, step=0.5)
            # mirror: stalk into the door, painted housing, glass on the back
            ym = sp["mirror_y"]
            zm = sh.zbelt(ym)
            hw_ = W / 2 - 0.12
            x0, x1 = sorted((s * (hw_ - 0.5), s * (hw_ + 0.3)))
            a.rbox(f"MirStalk{s}", (x0, ym - 0.14, zm + 0.02), (x1, ym + 0.14, zm + 0.3), "black")
            x0, x1 = sorted((s * (hw_ + 0.2), s * (hw_ + 0.85)))
            a.rbox(f"MirHouse{s}", (x0, ym - 0.24, zm + 0.12), (x1, ym + 0.2, zm + 0.62), "veh_paint", bev=0.12)
            x0, x1 = sorted((s * (hw_ + 0.26), s * (hw_ + 0.79)))
            a.rbox(f"MirGlass{s}", (x0, ym + 0.12, zm + 0.18), (x1, ym + 0.23, zm + 0.56), "mirror")
            # side repeater / indicator on the front wing
            yi = axles[0] + ra + 0.35
            zi = sh.zbelt(yi) - 0.35
            conform(a, f"Repeater{s}", rrect(yi - 0.22, zi - 0.06, yi + 0.22, zi + 0.06, 0.05, 1), fr, 0.04, 0.08,
                    "veh_amber", bvh, step=0.5)
        # fuel flap on the +X rear quarter
        yf = sp["fuel_y"]
        zf = sh.zbelt(yf) - 0.5
        conform(a, "Fuel", rrect(yf - 0.3, zf - 0.3, yf + 0.3, zf + 0.3, 0.12, 2), "+X", 0.012, 0.05, "black", bvh,
                step=0.7)
        conform(a, "FuelLid", rrect(yf - 0.26, zf - 0.26, yf + 0.26, zf + 0.26, 0.1, 2), "+X", 0.02, 0.05,
                "veh_paint", bvh, step=0.6)
        # hood shut lines (front edge + fender edges) and boot / hatch lines
        yh0 = sp["hood_front"]
        xh = sh.xflat(yh0) * 0.98
        conform(a, "HoodF", strip((-xh, yh0), (xh, yh0), 0.045), "top", 0.016, 0.05, "black", bvh, step=(1.0, 0.5))
        for s in (1, -1):
            xs = s * sp["hood_x"]
            conform(a, f"HoodS{s}", strip((xs, yh0), (xs, ws0 + 0.05), 0.045), "top", 0.016, 0.05, "black", bvh,
                    step=(0.5, 0.9))
        for kind, p0, p1 in sp["boot_lines"]:
            conform(a, f"Boot{p0[0]}{p0[1]}", strip(p0, p1, 0.045), kind, 0.016, 0.05, "black", bvh, step=(1.0, 0.5))

        # ---- front: lamps, grille, intake, plate
        hz0, hz1 = sp["head_z"]
        for s in (1, -1):
            xa, xb = sp["head_x"]
            pts = [(xa, hz0), (xb, hz0 + 0.12), (xb + 0.08, hz1 - 0.05), (xb - 0.1, hz1), (xa, hz1 - 0.12)]
            pts = [(s * u, v) for u, v in pts]
            conform(a, f"HeadHousing{s}", grow(pts, 0.07), "front", 0.035, 0.1, "black", bvh, step=0.45)
            conform(a, f"Head{s}", pts, "front", 0.07, 0.1, "veh_head", bvh, step=0.45)
            # amber indicator in the lower bumper corner
            conform(a, f"FrontInd{s}", rrect(s * 3.1 - 0.35, sp["grille_z"][0] - 0.55, s * 3.1 + 0.35,
                                             sp["grille_z"][0] - 0.35, 0.06, 1), "front", 0.04, 0.1, "veh_amber",
                    bvh, step=0.5)
        gz0, gz1 = sp["grille_z"]
        conform(a, "Grille", rrect(-sp["grille_x"], gz0, sp["grille_x"], gz1, 0.2, 1), "front", 0.03, 0.1, "black",
                bvh, step=0.5)
        for k in range(1, 3):
            z = gz0 + (gz1 - gz0) * k / 3
            conform(a, f"GrilleBar{k}", strip((-sp["grille_x"] + 0.15, z), (sp["grille_x"] - 0.15, z), 0.07),
                    "front", 0.06, 0.1, "chrome", bvh, step=(1.0, 0.5))
        iz0, iz1 = sp["intake_z"]
        conform(a, "Intake", rrect(-sp["intake_x"], iz0, sp["intake_x"], iz1, 0.15, 1), "front", 0.03, 0.1, "black",
                bvh, step=0.6)
        conform(a, "PlateF", rrect(-0.85, iz0 + 0.05, 0.85, iz1 - 0.05, 0.04, 1), "front", 0.06, 0.1, "paint_w",
                bvh, step=0.4)
        # ---- rear: lamps, plate, diffuser, reflectors
        tz0, tz1 = sp["tail_z"]
        for s in (1, -1):
            xa, xb = sp["tail_x"]
            pts = [(s * xa, tz0 + 0.05), (s * xb, tz0), (s * (xb + 0.1), tz1), (s * xa, tz1)]
            conform(a, f"TailHousing{s}", grow(pts, 0.07), "rear", 0.035, 0.1, "black", bvh, step=0.45)
            conform(a, f"Tail{s}", pts, "rear", 0.07, 0.1, "veh_tail", bvh, step=0.45)
            xm = (xa + xb) / 2
            conform(a, f"Reverse{s}", rrect(s * xm - 0.25, tz0 + 0.12, s * xm + 0.25, tz0 + 0.3, 0.05, 1), "rear",
                    0.09, 0.1, "paint_w", bvh, step=0.5)
            conform(a, f"Reflector{s}", rrect(s * 3.2 - 0.3, sp["diff_z"][1] + 0.12, s * 3.2 + 0.3,
                                              sp["diff_z"][1] + 0.26, 0.05, 1), "rear", 0.04, 0.1, "veh_tail", bvh,
                    step=0.6)
        pz0, pz1 = sp["plate_z"]
        conform(a, "PlateR", rrect(-0.85, pz0, 0.85, pz1, 0.04, 1), "rear", 0.04, 0.1, "paint_w", bvh, step=0.4)
        dz0, dz1 = sp["diff_z"]
        conform(a, "Diffuser", rrect(-3.3, dz0, 3.3, dz1, 0.12, 1), "rear", 0.03, 0.1, "black", bvh, step=0.7)

        # ---- wheels, hubs into the arch liners
        xw = W / 2 - sp["tw"] / 2 - 0.08
        for ay, fb in ((axles[0], "F"), (axles[1], "R")):
            for s, lr in ((1, "L"), (-1, "R")):
                wheel(a, fb + lr, (s * xw, ay, Rt), sp, s)
                a.tube(f"Hub{fb}{lr}", (s * (x_in - 0.2), ay, Rt), (s * (xw - 0.2), ay, Rt), 0.3, 0.3, "steel_dk",
                       seg=6)


HATCH = dict(rw_frame="rear",
    L=20.2, W=8.7, R=1.55, tw=1.0, rim=1.02, roof_hw=3.3, axles=(-6.3, 6.3), end_round=1.4,
    top=[(-10.1, 3.0), (-9.9, 3.42), (-9.3, 3.66), (-7.3, 3.92), (-4.9, 4.3), (-3.0, 5.85), (-1.1, 7.05),
         (1.2, 7.3), (4.6, 7.25), (7.6, 7.0), (8.6, 6.65), (9.5, 5.3), (9.95, 4.5), (10.1, 3.9)],
    belt=[(-10.1, 2.9), (-7.3, 3.62), (-4.9, 4.05), (0.0, 4.35), (7.0, 4.6), (10.1, 4.4)],
    bottom=[(-10.1, 1.5), (-8.9, 1.0), (-7.7, 0.8), (7.6, 0.8), (9.0, 1.0), (10.1, 1.6)],
    ws=(-4.75, -1.15), rw=(8.6, 9.75), dlo=(-4.2, 7.0), pillars=[(0.35, 0.42), (6.75, 0.55)],
    doors=(-4.35, 0.35, 4.6), mirror_y=-3.85, fuel_y=7.85, hood_front=-8.75, hood_x=3.35,
    boot_lines=[("top", (-3.0, 7.95), (3.0, 7.95)), ("rear", (-3.4, 3.55), (3.4, 3.55))],
    head_x=(1.9, 3.75), head_z=(2.45, 2.98), grille_x=1.4, grille_z=(2.1, 2.8), intake_x=2.3, intake_z=(1.6, 1.98),
    tail_x=(2.2, 3.75), tail_z=(4.05, 5.0), plate_z=(2.9, 3.4), diff_z=(1.7, 2.05),
)


# ------------------------------------------------------------------ SedanA (two-volume body, separate wheels)
SD_HW = Curve([(-11.6, 3.5), (-11.35, 3.95), (-10.6, 4.3), (-8.0, 4.5), (8.0, 4.5), (10.6, 4.3), (11.35, 4.0),
               (11.6, 3.55)])
SD_TOP = Curve([(-11.6, 3.25), (-11.35, 3.55), (-10.4, 3.76), (-8.0, 4.22), (-5.4, 4.45), (0.0, 4.55), (6.5, 4.8),
                (10.4, 4.82), (11.25, 4.66), (11.6, 4.2)])
SD_BOT = Curve([(-11.6, 1.3), (-11.1, 0.92), (-9.6, 0.75), (9.6, 0.75), (11.0, 1.05), (11.6, 1.6)])
SD_ROOF = Curve([(-5.6, 4.46), (-3.9, 6.05), (-2.5, 7.15), (-1.1, 7.58), (1.1, 7.74), (3.2, 7.52), (4.5, 6.95),
                 (6.0, 5.9), (7.5, 4.82)])
SD_L, SD_R, SD_TW, SD_RIM, SD_AXLES = 23.2, 1.85, 1.35, 1.3, (-7.0, 6.8)
SD_XW = 4.5 - SD_TW / 2 - 0.04           # wheel centre |x|


def sd_ring(y):
    hw, zt, zb = SD_HW(y), SD_TOP(y), SD_BOT(y)
    zm = zb + (zt - zb) * 0.55
    half = [(0.0, zb), (hw - 0.55, zb), (hw - 0.2, zb + 0.12), (hw - 0.14, zb + 0.62), (hw, zb + 0.8),
            (hw + 0.03, zm), (hw - 0.02, zt - 0.72), (hw - 0.14, zt - 0.22), (hw - 0.44, zt),
            ((hw - 0.44) * 0.55, zt + 0.1), (0.0, zt + 0.14)]
    full = half + [(-x, z) for x, z in reversed(half[1:-1])]
    return [Vector((x, y, z)) for x, z in full]


def loft_rings(rings, cap=True):
    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in r] for r in rings]
    for A, B in zip(vr, vr[1:]):
        n = len(A)
        for j in range(n):
            bm.faces.new((A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]))
    if cap:
        bm.faces.new(vr[0][::-1])
        bm.faces.new(vr[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def sd_rod(a, role, pts, r, swatch, n=5):
    """Low-poly rod along a polyline (a.sweep costs ~10x the triangles)."""
    pts = [Vector(p) for p in pts]
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = d.orthogonal().normalized() if i == 0 else (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        rings.append([bm.verts.new(p + (u * math.cos(math.tau * k / n) + v * math.sin(math.tau * k / n)) * r)
                      for k in range(n)])
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    a._finish(role, bm, swatch)


def sd_cabin(a):
    """Greenhouse: one loft whose faces are sorted into glass / paint / black by position, so windows and
    pillars are crisp and flush."""
    ys = {-5.6, -5.4, -4.9, -1.75, -0.3, 0.2, 4.2, 4.3, 7.1, 7.5}
    ys |= {round(-5.6 + 0.65 * k, 3) for k in range(21)}
    ys = sorted(ys)
    ys = [ys[0]] + [b for p, b in zip(ys, ys[1:]) if b - p > 0.04]

    def half(y):
        zc = SD_ROOF(y)
        z0 = min(SD_TOP(y) - 0.3, zc - 0.12)
        z1 = min(SD_TOP(y) + 0.2, zc - 0.05)
        rr = min(0.55, (zc - z1) * 0.5)
        z2 = max(z1 + 0.01, zc - rr)
        f = clamp((z2 - z1) / 2.3)
        xs = lerp(3.96, 3.22, f)
        return [(4.08, z0), (4.05, z1), (xs, z2), (xs - 0.17, z2 + (zc - z2) * 0.65), (xs - 0.55, zc),
                ((xs - 0.55) * 0.55, zc + 0.08), (0.0, zc + 0.11)]

    sets = {"veh_paint": bmesh.new(), "veh_glass": bmesh.new(), "black": bmesh.new()}
    for ya, yb in zip(ys, ys[1:]):
        A, B, ym = half(ya), half(yb), (ya + yb) / 2
        for s in (1, -1):
            for j in range(len(A) - 1):
                if j == 0:
                    sw = "veh_paint"
                elif j == 1:
                    sw = "black" if -0.3 < ym < 0.2 else ("veh_glass" if -4.9 < ym < 4.2 else "veh_paint")
                elif j <= 3:
                    sw = "veh_paint"
                else:
                    sw = "veh_glass" if (-5.4 < ym < -1.75 or 4.3 < ym < 7.1) else "veh_paint"
                q = [Vector((s * A[j][0], ya, A[j][1])), Vector((s * A[j + 1][0], ya, A[j + 1][1])),
                     Vector((s * B[j + 1][0], yb, B[j + 1][1])), Vector((s * B[j][0], yb, B[j][1]))]
                if s > 0:          # this order faces inward on the +X side; Roblox culls back faces
                    q = q[::-1]
                bm = sets[sw]
                bm.faces.new([bm.verts.new(p) for p in q])
    for sw, bm in sets.items():
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        a._finish("Cabin" + sw, bm, sw, recalc=False)
    for x0, x1 in ((-3.0, -0.2), (0.0, 2.6)):
        a.tube(f"Wiper{x0}", (x0, -5.12, SD_ROOF(-5.12) + 0.14), (x1, -4.9, SD_ROOF(-4.9) + 0.14), 0.05, 0.05,
               "black", seg=6)


def sd_wheel(a, tag, c, side):
    """Separate meshes per wheel (Tyre / Rim / Disc + tag) so the game can spin and steer them."""
    Rt, hw, Rr = SD_R, SD_TW / 2, SD_RIM
    rot = (0, R(90) * side, 0)
    a.lathe("Tyre" + tag, [(Rr, -hw + 0.04), (Rt - 0.3, -hw), (Rt - 0.08, -hw + 0.1), (Rt, -hw + 0.28),
                           (Rt, hw - 0.28), (Rt - 0.08, hw - 0.1), (Rt - 0.3, hw), (Rr, hw - 0.04)],
            "rubber", seg=20, loc=c, rot=rot, closed=True, keep=True)
    a.lathe("Disc" + tag, [(0, hw - 0.42), (Rr + 0.02, hw - 0.42), (Rr + 0.02, -hw + 0.12), (0, -hw + 0.12)],
            "black", seg=20, loc=c, rot=rot, keep=True)
    obs = []

    def add(role, fn):
        fn(role)
        obs.append(a.parts[-1])

    add("Rim" + tag, lambda n: a.lathe(n, [(Rr - 0.2, hw - 0.16), (Rr - 0.16, hw - 0.02), (Rr + 0.03, hw - 0.04),
                                           (Rr + 0.03, hw - 0.44), (Rr - 0.2, hw - 0.44)], "steel", seg=20, loc=c,
                                       rot=rot, closed=True, keep=True))
    add("Cap" + tag, lambda n: a.lathe(n, [(0, hw - 0.02), (0.22, hw - 0.04), (0.42, hw - 0.16), (0.42, hw - 0.44),
                                           (0, hw - 0.44)], "steel", seg=10, loc=c, rot=rot, keep=True))
    for k in range(5):
        ang = math.tau * k / 5 + R(90)
        u = Vector((0, math.cos(ang), math.sin(ang)))
        v = Vector((0, -math.sin(ang), math.cos(ang)))
        bm = bmesh.new()
        pts = []
        for x in (hw - 0.34, hw - 0.12):
            for r, w in ((0.3, 0.17), (Rr - 0.12, 0.27)):
                for sg in (-1, 1):
                    pts.append(bm.verts.new(Vector((c[0] + side * x, c[1], c[2])) + u * r + v * sg * w))
        bmesh.ops.convex_hull(bm, input=pts)
        add(f"Spoke{tag}{k}", lambda n: a._finish(n, bm, "steel", keep=True))
    join_parts(a, obs)


def sedan(lib, name, notes):
    with lib.asset(name, category=CAT, collision="Box", notes=notes) as a:
        ys = stations(SD_L, 1.2)
        sh = type("S", (), {"sp": {"R": SD_R}})()
        ra, x_in = SD_R + 0.26, 4.5 - 1.6
        bm = cut_arches(loft_rings([sd_ring(y) for y in ys]), sh, SD_AXLES, ra, x_in)
        bm.normal_update()
        bvh = BVHTree.FromBMesh(bm)

        def dark(f):
            c = f.calc_center_median()
            if f.normal.z < -0.5 or c.z < SD_BOT(c.y) + 0.66:
                return True
            return abs(c.x) >= x_in - 0.01 and any(math.hypot(c.y - ay, c.z - SD_R) <= ra + 0.03
                                                    for ay in SD_AXLES)

        a._finish("Body", split_faces(bm, lambda f: not dark(f)), "veh_paint")
        a._finish("Liners", split_faces(bm, dark), "black")
        bm.free()
        sd_cabin(a)

        # ---- wheel-arch trim and wheels
        for fb, ay in zip("FR", SD_AXLES):
            for lr, s in (("L", 1), ("R", -1)):
                pts = []
                for k in range(13):
                    t = R(-14 + 208 * k / 12)
                    y, z = ay + (ra + 0.04) * math.cos(t), SD_R + (ra + 0.04) * math.sin(t)
                    pts.append((s * (SD_HW(y) - 0.06), y, z))
                sd_rod(a, f"Arch{fb}{lr}", pts, 0.13, "black")
                sd_wheel(a, fb + lr, (s * SD_XW, ay, SD_R), s)
                a.tube(f"Axle{fb}{lr}", (s * (x_in - 0.2), ay, SD_R), (s * (SD_XW - 0.3), ay, SD_R), 0.34, 0.34, "black",
                       seg=8)

        # ---- side details
        for s, fr in ((1, "+X"), (-1, "-X")):
            doors = (-4.9, -0.05, 4.25)
            zsill = 1.62
            for yd in doors:
                conform(a, f"Seam{s}{yd}", strip((yd, zsill), (yd, SD_TOP(yd) - 0.08), 0.05), fr, 0.014, 0.06,
                        "black", bvh, step=(0.8, 1.0))
            for yd in doors[1:]:
                yh = yd - 0.95
                zh = SD_TOP(yh) - 0.55
                conform(a, f"Handle{s}{yd}", rrect(yh - 0.5, zh - 0.11, yh + 0.5, zh + 0.11, 0.1, 2), fr, 0.09, 0.1,
                        "chrome", bvh, step=0.4)
            # belt-line chrome strip under the side glass
            sd_rod(a, f"Belt{s}", [(s * 4.03, y, SD_TOP(y) + 0.2) for y in (-4.6, -3.0, -1.0, 1.0, 3.0, 4.25)], 0.05,
                   "chrome", n=4)
            ym, zm = -4.35, SD_TOP(-4.35)
            x0, x1 = sorted((s * 3.9, s * 4.75))
            a.rbox(f"MirStalk{s}", (x0, ym - 0.16, zm + 0.2), (x1, ym + 0.16, zm + 0.42), "black", bev=0.05)
            x0, x1 = sorted((s * 4.55, s * 5.3))
            a.rbox(f"MirHouse{s}", (x0, ym - 0.3, zm + 0.34), (x1, ym + 0.2, zm + 0.94), "veh_paint", bev=0.2,
                   seg=2)
            x0, x1 = sorted((s * 4.64, s * 5.21))
            a.rbox(f"MirGlass{s}", (x0, ym + 0.14, zm + 0.42), (x1, ym + 0.23, zm + 0.86), "mirror", bev=0.03)
        conform(a, "Fuel", rrect(8.6, 3.72, 9.25, 4.37, 0.2, 2), "+X", 0.012, 0.05, "black", bvh, step=0.4)
        conform(a, "FuelLid", rrect(8.65, 3.77, 9.2, 4.32, 0.17, 2), "+X", 0.022, 0.05, "veh_paint", bvh, step=0.4)

        # ---- hood and boot shut lines
        for s in (1, -1):
            conform(a, f"HoodS{s}", strip((s * 3.2, -10.7), (s * 3.55, -5.6), 0.05), "top", 0.014, 0.06, "black", bvh,
                    step=(0.4, 0.7))
        conform(a, "HoodF", strip((-3.2, -10.7), (3.2, -10.7), 0.05), "top", 0.014, 0.06, "black", bvh,
                step=(0.7, 0.4))
        conform(a, "BootF", strip((-3.4, 7.7), (3.4, 7.7), 0.05), "top", 0.014, 0.06, "black", bvh, step=(0.7, 0.4))
        for s in (1, -1):
            conform(a, f"BootS{s}", strip((s * 3.4, 7.7), (s * 3.4, 11.0), 0.05), "top", 0.014, 0.06, "black", bvh,
                    step=(0.4, 0.6))

        # ---- nose: grille, headlamps, lower intake, plate
        grille = [(-1.35, 2.15), (1.35, 2.15), (1.8, 3.05), (-1.8, 3.05)]
        conform(a, "GrilleRim", grow(grille, 0.1), "front", 0.04, 0.12, "chrome", bvh, step=0.4)
        conform(a, "Grille", grille, "front", 0.07, 0.12, "black", bvh, step=0.4)
        for z in (2.45, 2.75):
            conform(a, f"GrilleBar{z}", strip((-1.4, z), (1.4, z), 0.09), "front", 0.11, 0.1, "chrome", bvh,
                    step=(0.6, 0.3))
        for s in (1, -1):
            lamp = [(s * u, v) for u, v in ((2.05, 2.72), (3.6, 2.8), (3.98, 3.22), (3.7, 3.34), (2.15, 3.14))]
            conform(a, f"HeadRim{s}", grow(lamp, 0.11), "front", 0.04, 0.12, "black", bvh, step=0.35)
            conform(a, f"Head{s}", lamp, "front", 0.09, 0.12, "veh_head", bvh, step=0.35)
            conform(a, f"Fog{s}", rrect(s * 3.15 - 0.34, 1.55, s * 3.15 + 0.34, 1.82, 0.12, 2), "front", 0.07, 0.1,
                    "veh_head", bvh, step=0.3)
        conform(a, "Intake", [(-2.45, 1.3), (2.45, 1.3), (2.05, 1.85), (-2.05, 1.85)], "front", 0.035, 0.12, "black",
                bvh, step=0.45)
        conform(a, "PlateF", rrect(-0.9, 1.4, 0.9, 1.86, 0.05, 1), "front", 0.08, 0.1, "paint_w", bvh, step=0.4)

        # ---- tail: lamps joined by a dark bar, plate, lower valance
        conform(a, "TailBar", rrect(-2.2, 3.82, 2.2, 4.22, 0.08, 1), "rear", 0.04, 0.12, "black", bvh, step=0.45)
        for s in (1, -1):
            lamp = [(s * u, v) for u, v in ((2.1, 3.7), (3.55, 3.66), (3.75, 4.35), (2.1, 4.3))]
            conform(a, f"TailRim{s}", grow(lamp, 0.1), "rear", 0.04, 0.12, "black", bvh, step=0.3)
            conform(a, f"Tail{s}", lamp, "rear", 0.09, 0.12, "veh_tail", bvh, step=0.3)
            conform(a, f"Reverse{s}", rrect(s * 2.55 - 0.25, 3.78, s * 2.55 + 0.25, 3.94, 0.05, 1), "rear", 0.12,
                    0.1, "paint_w", bvh, step=0.3)
            # indicators: one mesh per side (front corner, mirror-line repeater, rear corner)
            ind = []
            conform(a, f"Blinker{s}", rrect(s * 3.85 - 0.22, 2.3, s * 3.85 + 0.22, 2.58, 0.08, 2), "front", 0.09, 0.1,
                    "veh_amber", bvh, step=0.25)
            ind.append(a.parts[-1])
            conform(a, f"BlinkerRear{s}", rrect(s * 3.3 - 0.28, 3.92, s * 3.3 + 0.28, 4.16, 0.08, 2), "rear", 0.13,
                    0.1, "veh_amber", bvh, step=0.25)
            ind.append(a.parts[-1])
            conform(a, f"BlinkerSide{s}", rrect(-9.55, 3.3, -9.0, 3.52, 0.08, 2), "+X" if s > 0 else "-X", 0.06, 0.08,
                    "veh_amber", bvh, step=0.3)
            ind.append(a.parts[-1])
            for o in ind:
                o["keep"] = True
            join_parts(a, ind)
        conform(a, "PlateR", rrect(-0.95, 2.75, 0.95, 3.35, 0.06, 1), "rear", 0.06, 0.1, "paint_w", bvh, step=0.4)
        conform(a, "ValanceR", [(-3.0, 1.45), (3.0, 1.45), (3.45, 2.2), (-3.45, 2.2)], "rear", 0.04, 0.12, "black",
                bvh, step=0.5)
        for s in (1, -1):
            a.tube(f"Exhaust{s}", (s * 2.5, 10.9, 1.45), (s * 2.5, 11.75, 1.45), 0.24, 0.24, "chrome", seg=10)


if __name__ == "__main__":
    lib = Library("gen_vehicles")
    sedan(lib, "SedanA",
          "Generic mid-size 4-door sedan, no brand: 23.2 long (Y) x 9.0 wide (10.6 over the mirrors) x 7.6 tall. "
          "Front = -Y, pivot bottom centre, tyres on the ground. Body colour = the SedanA_veh_paint MeshPart. "
          "Separate meshes for the game: Tyre/Rim/Disc + FL FR RL RR (spin, steer) and Blinker1 / Blinker-1.")
    car(lib, "HatchbackA", HATCH,
        "Generic compact 5-door hatchback, no brand. 13.5 x 5.8 x 4.9 ft: 20.2 long (Y) x 8.7 wide (9.8 over the "
        "mirrors) x 7.3 tall. Front = -Y, pivot bottom centre. Body colour = the HatchbackA_veh_paint MeshPart. "
        "Parked prop: no moving parts.")
    lib.finish()
