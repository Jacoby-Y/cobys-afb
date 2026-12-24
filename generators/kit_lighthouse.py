"""Lighthouse shell kit: one tapering masonry tower with everything needed to walk up inside it.

Every piece is modelled around the tower axis in PLAN coordinates (vault Assets/floorplans/lighthouse_plan.py):
angle 0 = east, 90 = sea, 270 = front doors, clockwise from above; 1 ft = 1.5 studs. P() turns that into
Blender space so that a piece placed unrotated in Studio lands with plan east on +X and the doors on -Z.
The pivot is each piece's own bottom centre, so its manifest note gives `offset`: where that pivot sits
relative to the tower axis at the piece's floor level (Studio x, y, z). Tower axis -> offset -> done.

Collision is Hull per mesh, so everything a player touches is cut into nearly convex cells (wall cells,
floor sectors, treads, rail panels); trim and the outside skin do not collide.
Run: blender --background --factory-startup --python generators/kit_lighthouse.py
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "lighthouse_rock_wet": ("3B3E3F", 0.7, 0.0, "Slate", 0),
    # panes that look out on the sea: Roblox Glass hides the see-through water part, plain plastic does not
    "lighthouse_pane": ("CFE3EA", 0.05, 0.0, "SmoothPlastic", 0.75),
})

CAT = "ShellLighthouse"
RI = 16.5            # inside face
RW = 17.1            # back of the inner wall cells (inside the outer skin)
RS0 = 10.5           # inner edge of the stair
DOOR_HW, DOOR_SPRING, DOOR_RISE = 6.75, 10.6, 1.8
WIN_HW, WIN_H, WIN_RISE = 1.5, 4.6, 0.45   # WIN_H = sill to crown
STEP = 3.75          # angular facet of round surfaces
TOP = 54.0           # where the taper ends and the corbel starts
# (floor z, height to the next floor's underside, [(window angle, sill)], stair opening in this floor)
LEVELS = {
    "Ground": (0.0, 14.3, [(20, 8.2), (90, 4.6), (160, 4.6)], None),
    "Office": (15.0, 14.3, [(135, 4.6), (255, 3.0), (25, 4.6)], (0, 120)),
    "Bunk": (30.0, 14.3, [(20, 6.2), (165, 4.6), (245, 4.6)], (190, 310)),
    "Watch": (45.0, 13.4, [(0, 3.2), (75, 3.2), (180, 3.2), (285, 3.2)], (20, 140)),
    "Lantern": (58.5, 0, [], (210, 305)),
}

lib = Library("kit_lighthouse")


def skin_r(z):
    """Outside radius: broad at the foot, straightening towards the gallery."""
    t = min(1.0, max(0.0, z / TOP))
    return 18.5 + 3.3 * (1 - t) ** 1.7


def P(r, a, z):
    return Vector((-r * math.cos(R(a)), r * math.sin(R(a)), z))


def deg_asin(x, r):
    return math.degrees(math.asin(max(-1, min(1, x / r))))


# ------------------------------------------------------------------ mesh helpers
def cell(bm, a0, a1, z0, z1, r0, r1, na=None, nz=1):
    """Curved block. a0/a1: angle or f(r); z0/z1: height or f(r, a); r0/r1: radius or f(z)."""
    fa = [(v if callable(v) else (lambda _r, v=v: v)) for v in (a0, a1)]
    fz = [(v if callable(v) else (lambda _r, _a, v=v: v)) for v in (z0, z1)]
    fr = [(v if callable(v) else (lambda _z, v=v: v)) for v in (r0, r1)]
    rm = fr[0](0)
    na = na or max(1, math.ceil((fa[1](rm) - fa[0](rm)) / STEP - 1e-6))
    V = {}
    for s in (0, 1):
        for k in range(nz + 1):
            for i in range(na + 1):
                rr = fr[s](0)
                for _ in range(2):
                    a = fa[0](rr) + (fa[1](rr) - fa[0](rr)) * i / na
                    zz = fz[0](rr, a) + (fz[1](rr, a) - fz[0](rr, a)) * k / nz
                    rr = fr[s](zz)
                V[s, k, i] = bm.verts.new(P(rr, a, zz))
    faces = []
    for k in range(nz):
        for i in range(na):
            faces.append(bm.faces.new((V[0, k, i], V[0, k, i + 1], V[0, k + 1, i + 1], V[0, k + 1, i])))
            faces.append(bm.faces.new((V[1, k, i], V[1, k + 1, i], V[1, k + 1, i + 1], V[1, k, i + 1])))
        for i in (0, na):
            q = (V[0, k, i], V[0, k + 1, i], V[1, k + 1, i], V[1, k, i])
            faces.append(bm.faces.new(q if i == 0 else q[::-1]))
    for i in range(na):
        faces.append(bm.faces.new((V[0, 0, i], V[1, 0, i], V[1, 0, i + 1], V[0, 0, i + 1])))
        faces.append(bm.faces.new((V[0, nz, i], V[0, nz, i + 1], V[1, nz, i + 1], V[1, nz, i])))
    return faces


def prism(bm, pts, lo, hi, to):
    """Extrude the outline pts [(u, z)] from depth lo to hi; to(u, w, z) -> Vector."""
    a = [bm.verts.new(to(u, lo, z)) for u, z in pts]
    b = [bm.verts.new(to(u, hi, z)) for u, z in pts]
    n = len(pts)
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(n):
        bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))


def frame(ang):
    """Local frame at a plan angle: u along the wall, w outward from the axis."""
    def to(u, w, z):
        c, s = math.cos(R(ang)), math.sin(R(ang))
        x, y = w * c - u * s, w * s + u * c
        return Vector((-x, y, z))
    return to


def boxf(bm, to, u0, u1, w0, w1, z0, z1):
    prism(bm, [(u0, z0), (u1, z0), (u1, z1), (u0, z1)], w0, w1, to)


def arch(hw, z0, spring, rise, n=10):
    """Closed outline of an opening with a segmental-arch head."""
    pts = [(-hw, z0), (hw, z0)]
    rad = (hw * hw + rise * rise) / (2 * rise)
    t = math.asin(hw / rad)
    for i in range(n + 1):
        b = t - 2 * t * i / n
        pts.append((rad * math.sin(b), spring + rad * math.cos(b) - (rad - rise)))
    return pts


def arch_z(x, hw, spring, rise):
    rad = (hw * hw + rise * rise) / (2 * rise)
    return spring + math.sqrt(max(0, rad * rad - min(abs(x), hw) ** 2)) - (rad - rise)


def bevel(bm, w):
    es = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.6]
    bmesh.ops.bevel(bm, geom=es, offset=w, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES",
                    clamp_overlap=True)


def round_normals(ob, slope=None):
    """Exact normals on the round faces, so neighbouring cells and the booleaned skin shade as one surface."""
    me = ob.data
    out = []
    for p in me.polygons:
        n = p.normal
        flat = Vector((n.x, n.y, 0))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            rad = Vector((co.x, co.y, 0)).normalized()
            d = flat.dot(rad)
            if d > 0.93:
                dz = 0.05
                s = (skin_r(co.z + dz) - skin_r(co.z - dz)) / (2 * dz) if slope else 0
                out.append((rad + Vector((0, 0, -s))).normalized())
            elif d < -0.93:
                out.append(-rad)
            else:
                out.append(n.copy())
    me.normals_split_custom_set(out)


def add(a, role, bm, swatch, **kw):
    if role in ("Dry", "Wet", "SkinWhite", "SkinRed"):   # cut meshes: no slivers (zero normals break the import)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-3)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=2e-3)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-6], context="FACES_ONLY")
    return a._finish(role, bm, swatch, **kw)


offsets = {}


def done(a, floor=0.0):
    """Record where the piece's pivot goes, relative to the tower axis at height `floor` (Studio axes)."""
    lo, hi = bbox(a.rec["objects"])
    off = (-(lo.x + hi.x) / 2, lo.z, (lo.y + hi.y) / 2)
    a.rec["notes"] = (a.rec["notes"] + f" offset=({off[0]:.4f}, {off[1]:.4f}, {off[2]:.4f})").strip()
    offsets[a.name] = off


# ------------------------------------------------------------------ rails
def rail_panel(a, role, p0, p1, h=3.0, n=2):
    """Iron rail panel between two foot points (its own convex mesh, so it collides)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0)
    side = Vector((-d.y, d.x, 0)).normalized()
    up = Vector((0, 0, 1))
    bm = bmesh.new()

    def bar(q0, q1, w, t):
        ax = (q1 - q0).normalized()
        s = side
        o = ax.cross(s).normalized()
        vs = [bm.verts.new(q + s * i * w / 2 + o * j * t / 2) for q in (q0, q1)
              for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            bm.faces.new([vs[i] for i in f])
    bar(p0 + up * (h - .12), p1 + up * (h - .12), .16, .1)
    bar(p0 + up * .32, p1 + up * .32, .12, .1)
    for i in range(n):
        q = p0 + d * (i + .5) / n
        w = .2 if i == 0 else .11
        bar(q - up * .06, q + up * (h - .1), w, w)
    add(a, role, bm, "sea_iron", keep=True, smooth=False)


def tube_path(bm, pts, r, n=8):
    """Round bar through pts with mitred corners and closed ends."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        s = t.cross(Vector((0, 0, 1)))
        s = s.normalized() if s.length > 1e-4 else Vector((1, 0, 0))
        o = s.cross(t)
        rings.append([bm.verts.new(p + (s * math.cos(k * math.tau / n) + o * math.sin(k * math.tau / n)) * r)
                      for k in range(n)])
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((A[k], B[k], B[(k + 1) % n], A[(k + 1) % n]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])


# ------------------------------------------------------------------ inner walls (what the player sees and touches)
def inner_wall(name, level, door=False):
    fz, height, wins, _op = LEVELS[level]
    bottom = -1.0 if level == "Ground" else -0.7
    with lib.asset(name, CAT, "Hull", notes=f"Inside wall of the {level} level, floor level at y=0.") as a:
        ops = [(w, WIN_HW, "win", sill) for w, sill in wins]
        if door:
            ops.append((270, DOOR_HW, "door", 0))
        ops.sort()
        n = 0
        trim = bmesh.new()
        dado = bmesh.new()

        def put(*args, **kw):
            nonlocal n
            bm = bmesh.new()
            cell(bm, *args, **kw)
            ob = add(a, f"Wall{n:02d}", bm, "caf_plaster", keep=True)
            round_normals(ob)
            n += 1

        for i, (c, hw, kind, sill) in enumerate(ops):
            c2, hw2 = ops[(i + 1) % len(ops)][:2]
            if i == len(ops) - 1:
                c2 += 360
            s = c + deg_asin(hw, RI)
            e = c2 - deg_asin(hw2, RI)
            m = max(1, math.ceil((e - s) / 12))
            for k in range(m):
                a0 = (lambda r, c=c, hw=hw: c + deg_asin(hw, r)) if k == 0 else s + (e - s) * k / m
                a1 = (lambda r, c2=c2, hw2=hw2: c2 - deg_asin(hw2, r)) if k == m - 1 else s + (e - s) * (k + 1) / m
                put(a0, a1, bottom, height, RI, RW)
            if level != "Ground":
                cell(dado, s, e, 0, 2.9, RI - .02, RI + .1)
            xs = [-hw, hw] if kind == "win" else [-hw + 2 * hw * q / 4 for q in range(5)]
            spring, rise = (sill + WIN_H - WIN_RISE, WIN_RISE) if kind == "win" else (DOOR_SPRING, DOOR_RISE)
            for x0, x1 in zip(xs, xs[1:]):
                f0 = (lambda r, x=x0, c=c: c + deg_asin(x, r))
                f1 = (lambda r, x=x1, c=c: c + deg_asin(x, r))
                put(f0, f1, lambda r, an, c=c, hw=hw, sp=spring, ri=rise:
                    arch_z(r * math.sin(R(an - c)), hw, sp, ri), height, RI, RW, na=3)
                if kind == "win":
                    put(f0, f1, bottom, sill, RI, RW, na=2)
                    if level != "Ground":
                        cell(dado, c - deg_asin(hw, RI), c + deg_asin(hw, RI), 0, 2.9, RI - .02, RI + .1)
            if kind == "win":   # oak sill board, runs back under the window unit
                boxf(trim, frame(c), -hw - .18, hw + .18, RI - .3, RI + .06, sill - .16, sill + .03)
                boxf(trim, frame(c), -hw + .01, hw - .01, RI, 17.6, sill - .16, sill + .03)
        if trim.verts:
            bevel(trim, .03)
            add(a, "Sills", trim, "teak", collide=False)
        if dado.verts:
            ob = add(a, "Dado", dado, "cab_sage", collide=False, keep=True)
            round_normals(ob)
        else:
            dado.free()
    done(a)


# ------------------------------------------------------------------ floors
def arcs(op):
    """Solid part of the outer ring as (start, end) degrees."""
    return (0, 360) if op is None else (op[1], op[0] + 360)


def strips(bm, outline, width, gap, z0, z1):
    """Boards along X: clip the outline into strips with a gap between them."""
    ys = [p.y for p in outline]
    for k in range(math.floor(min(ys) / width), math.ceil(max(ys) / width)):
        y0, y1 = k * width + gap / 2, (k + 1) * width - gap / 2
        t = bmesh.new()
        t.faces.new([t.verts.new((p.x, p.y, 0)) for p in outline])
        for y, s in ((y0, -1), (y1, 1)):
            bmesh.ops.bisect_plane(t, geom=t.verts[:] + t.edges[:] + t.faces[:], dist=1e-5,
                                   plane_co=(0, y, 0), plane_no=(0, s, 0), clear_outer=True)
        for f in t.faces:
            if f.calc_area() < .002:
                continue
            lo = [bm.verts.new((v.co.x, v.co.y, z0)) for v in f.verts]
            hi = [bm.verts.new((v.co.x, v.co.y, z1)) for v in f.verts]
            m = len(lo)
            bm.faces.new(lo[::-1])
            bm.faces.new(hi)
            for i in range(m):
                bm.faces.new((lo[i], lo[(i + 1) % m], hi[(i + 1) % m], hi[i]))
        t.free()


def upper_floor(name, level, board, width):
    _fz, _h, _w, op = LEVELS[level]
    s, e = arcs(op)
    R1 = 16.62
    with lib.asset(name, CAT, "Hull", notes=f"{level} level floor with its stair opening and guard rail; "
                   "walking surface at y=0.") as a:
        # core disc and ring sectors: boards on top (collide), dark carcass in the joints, painted soffit
        bm = bmesh.new()
        strips(bm, [P(RS0, i * STEP, 0) for i in range(96)], width, .07, -.45, 0)
        add(a, "BoardsCore", bm, board, keep=True, smooth=False)
        m = math.ceil((e - s) / 12)
        for k in range(m):
            a0, a1 = s + (e - s) * k / m, s + (e - s) * (k + 1) / m
            pts = [P(RS0, a0 + (a1 - a0) * i / 4, 0) for i in range(5)] + \
                  [P(R1, a1 + (a0 - a1) * i / 4, 0) for i in range(5)]
            bm = bmesh.new()
            strips(bm, pts, width, .07, -.45, 0)
            add(a, f"Boards{k:02d}", bm, board, keep=True, smooth=False)
        for role, z0, z1, sw, r in (("Carcass", -.62, -.08, "wood_dk", 0), ("Soffit", -.7, -.55, "paint_cr", .02)):
            bm = bmesh.new()
            cell(bm, 0, 360, z0, z1, .001, RS0 - .01 + r, na=96)
            cell(bm, s + .02 - r, e - .02 + r, z0, z1, RS0 - .05, R1 - .02)
            add(a, role, bm, sw, collide=False, smooth=False)
        # joists under the soffit, stopping short of the stair opening
        bm = bmesh.new()
        for k in range(-5, 5):
            y = 1.6 + k * 3.2
            run = None
            xs = [i * .2 for i in range(-90, 91)]
            for x in xs + [99]:
                r = math.hypot(x, y)
                ang = math.degrees(math.atan2(y, -x)) % 360
                ok = r < 16.45 and not (r > RS0 - .35 and op[0] - 3 < ang < op[1] + 3)
                if ok and run is None:
                    run = x
                elif not ok and run is not None:
                    if x - .2 - run > 1.5:
                        prism(bm, [(run, -1.15), (x - .2, -1.15), (x - .2, -.68), (run, -.68)], y - .2, y + .2,
                              lambda u, w, z: Vector((u, w, z)))
                    run = None
        bevel(bm, .04)
        add(a, "Joists", bm, "wood_dk", collide=False)
        # iron kerb round the opening, then the guard rail
        bm = bmesh.new()
        cell(bm, op[0], op[1], -.72, .1, RS0 - .22, RS0 - .02)
        cell(bm, lambda r: op[0] - deg_asin(.2, r), op[0], -.72, .1, RS0 - .22, RI, na=1)
        add(a, "Kerb", bm, "sea_iron", collide=False, smooth=False)
        rg = RS0 - .13
        m = round((op[1] - op[0]) / 10)
        ang = [op[0] + (op[1] - op[0]) * i / m for i in range(m + 1)]
        for i in range(m):
            rail_panel(a, f"Guard{i:02d}", P(rg, ang[i], .02), P(rg, ang[i + 1], .02), n=3)
        edge = op[0] - .4
        rs = [rg, 12.4, 14.45, RI + .05]
        for i in range(3):
            rail_panel(a, f"GuardEnd{i}", P(rs[i], edge, .02), P(rs[i + 1], edge, .02), n=3)
        bm = bmesh.new()
        tube_path(bm, [P(RI + .1, edge, 3), P(12, edge, 3), P(rg + .3, edge, 3), P(rg, edge + 1.6, 3)] +
                  [P(rg, x, 3) for x in (op[0] + 3 + (op[1] - op[0] - 3) * i / 30 for i in range(31))], .13)
        add(a, "Handrail", bm, "teak", collide=False)
        bm = bmesh.new()   # newel at the head of the stair
        cell(bm, op[1] - .8, op[1] + .8, 0, 3.3, rg - .17, rg + .4, na=1)
        bevel(bm, .04)
        add(a, "Newel", bm, "sea_iron", keep=True)
    done(a)


def ground_floor():
    with lib.asset("LighthouseFloorGround", CAT, "Hull",
                   notes="Flagstone ground floor and the front door threshold; walking surface at y=0.") as a:
        def stone(bm, a0, a1, r0, r1, g=.045):
            cell(bm, lambda r: a0 + math.degrees(g / max(r, .5)), lambda r: a1 - math.degrees(g / max(r, .5)),
                 -.7, 0, r0 + g, r1 - g)
        bm = bmesh.new()
        cell(bm, 0, 360, -.7, 0, .001, 2.95, na=24)
        for r0, r1, k in ((3, 6.6, 10), (6.6, 10.5, 16)):
            for i in range(k):
                stone(bm, i * 360 / k + r0 * 5, (i + 1) * 360 / k + r0 * 5, r0, r1)
        add(a, "FlagsCore", bm, "stone_grey", keep=True, smooth=False)
        for i in range(30):
            bm = bmesh.new()
            mid = 13.3 if i % 2 else 14.0
            stone(bm, i * 12, i * 12 + 12, 10.5, mid)
            stone(bm, i * 12, i * 12 + 12, mid, 16.65)
            add(a, f"Flags{i:02d}", bm, "stone_grey", keep=True, smooth=False)
        bm = bmesh.new()
        cell(bm, 0, 360, -1, -.09, .001, 16.65, na=96)
        boxf(bm, frame(270), -6.72, 6.72, 14.9, 19.8, -1, -.09)
        add(a, "Bed", bm, "sea_stone", smooth=False)   # collides: rays between the flags still find the floor
        # threshold slabs fill from the round floor out to the back of the van
        bm = bmesh.new()
        for u0, u1 in ((-6.75, -2.27), (-2.23, 2.23), (2.27, 6.75)):
            o = [(u0 + (u1 - u0) * i / 4) for i in range(5)]
            pts = [(u, -math.sqrt(16.62 ** 2 - u * u)) for u in o] + [(u1, -19.9), (u0, -19.9)]
            lo = [bm.verts.new((-x, y, -.7)) for x, y in pts]
            hi = [bm.verts.new((-x, y, 0)) for x, y in pts]
            bm.faces.new(lo)
            bm.faces.new(hi[::-1])
            for i in range(len(pts)):
                j = (i + 1) % len(pts)
                bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        add(a, "Threshold", bm, "granite_lt", keep=True, smooth=False)
    done(a)


# ------------------------------------------------------------------ stairs (start angle 0, rising clockwise)
def flight(name, n, sweep, rise, rails):
    da = sweep / n
    with lib.asset(name, CAT, "Hull", notes=f"Curved stair, {n} steps, {rise} rise over {sweep} degrees. Turn about "
                   "the tower axis to the start angle.") as a:
        nose = bmesh.new()
        for k in range(1, n + 1):
            top = rise * k / n
            bm = bmesh.new()
            cell(bm, (k - 1) * da - (.45 if k > 1 else 0), k * da, max(top - 1.1, -.02), top, RS0, RI + .06, na=3)
            add(a, f"Step{k:02d}", bm, "sea_stone", keep=True, smooth=False)
            f = (k - 1) * da - (.45 if k > 1 else 0)
            cell(nose, f - .12, f + 1.05, top - .16, top + .02, RS0 + .22, RI - .02, na=1)
        add(a, "Nosing", nose, "sea_iron", collide=False, smooth=False)

        def line(x):
            return rise * x / sweep

        def foot(x):   # rail foot: nosing line, levelling off at the floor above
            return min(line(x) + rise / n, rise) + .02
        soff = bmesh.new()
        cell(soff, 0, sweep, lambda r, x: max(line(x) - 1.35, -.05), lambda r, x: max(line(x) - .95, .02), RS0 + .02, RI + .05)
        add(a, "Soffit", soff, "paint_cr", collide=False)
        st = bmesh.new()
        cell(st, -.6, sweep, lambda r, x: max(line(x) - 1.5, -.05), lambda r, x: max(min(line(x) + rise / n + .16, rise + .1), .3),
             RS0 - .14, RS0 + .1)
        add(a, "Stringer", st, "sea_iron", collide=False)
        rg = RS0 + .1
        pts = []
        for k in range(rails[0], rails[1] + 1):
            x0, x1 = (k - 1) * da, k * da
            rail_panel(a, f"Rail{k:02d}", P(rg, x0, foot(x0)), P(rg, x1, foot(x1)), n=2)
        x0, x1 = (rails[0] - 1) * da - .8, rails[1] * da
        z = lambda x: foot(x) + 2.98  # noqa: E731
        m = 36
        pts = [P(rg, x0 - .5, z(x0) - .5), P(rg, x0 - .3, z(x0) - .12)] + [P(rg, x0 + (x1 - x0) * i / m, z(x0 + (x1 - x0) * i / m)) for i in range(m + 1)]
        bm = bmesh.new()
        tube_path(bm, pts, .13)
        add(a, "Handrail", bm, "teak", collide=False)
        bm = bmesh.new()
        k = rails[0]
        cell(bm, (k - 1) * da - .3, (k - 1) * da + 1.2, rise * k / n - .3, rise * k / n + 3.25, rg - .15, rg + .15, na=1)
        bevel(bm, .04)
        add(a, "Newel", bm, "sea_iron", keep=True)
    done(a)


# ------------------------------------------------------------------ windows and doors
def window():
    """Deep-set iron-barred sash for the tower openings; front (outside) = -Y, x = 0 on the opening's centre."""
    with lib.asset("LighthouseWindow", CAT, "Hull", notes="Fits the 3.0 x 4.6 arched tower openings; pivot at the "
                   "sill, 17.6 from the tower axis.") as a:
        def to(u, w, z):
            return Vector((u, -w, z))
        o = arch(WIN_HW + .04, -.05, WIN_H - WIN_RISE, WIN_RISE + .04)
        i = arch(WIN_HW - .2, .2, WIN_H - WIN_RISE - .12, WIN_RISE - .1)
        bm = bmesh.new()
        for k in range(len(o)):
            k2 = (k + 1) % len(o)
            prism(bm, [o[k], o[k2], i[k2], i[k]], -.18, .18, to)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        inner = [f for f in bm.faces if len(f.verts) == 4 and all(len([g for g in e.link_faces]) > 2 for e in f.edges)]
        bmesh.ops.delete(bm, geom=inner, context="FACES_ONLY")
        add(a, "Frame", bm, "paint_w")
        bm = bmesh.new()
        boxf(bm, to, -.06, .06, -.1, .1, .15, WIN_H - .1)
        for z in (1.55, 2.95):
            boxf(bm, to, -WIN_HW + .15, WIN_HW - .15, -.09, .09, z - .055, z + .055)
        bevel(bm, .02)
        add(a, "Bars", bm, "paint_w")
        bm = bmesh.new()
        prism(bm, arch(WIN_HW - .12, .12, WIN_H - WIN_RISE - .08, WIN_RISE - .06), -.04, .04, to)
        add(a, "CleanGlass", bm, "lighthouse_pane", smooth=False)
        bm = bmesh.new()   # brass stay on the inside
        boxf(bm, to, -.5, .5, -.3, -.2, .28, .36)
        boxf(bm, to, -.07, .07, -.26, -.12, .1, .42)
        bevel(bm, .015)
        add(a, "Stay", bm, "brass", collide=False)
    done(a)


def door(name, side):
    """One leaf 6.65 wide, outside face = -Y, hinge edge at x = -side * 3.3."""
    W = 6.62
    with lib.asset(name, CAT, "Hull", notes="Front door leaf (outside face = front). Half of a 13.5 wide arched pair; "
                   f"hinge edge at x={-side * W / 2:.2f} (Blender).") as a:
        def to(u, w, z):
            return Vector((side * (u - W / 2), -w, z))

        def head(u):   # u from the hinge; the crown is at the meeting edge
            return arch_z(DOOR_HW - u, DOOR_HW, DOOR_SPRING, DOOR_RISE) - .1
        bm = bmesh.new()
        n = 8
        for k in range(n):
            u0, u1 = W * k / n + .025, W * (k + 1) / n - .025
            prism(bm, [(u0, .08), (u1, .08), (u1, head(u1)), ((u0 + u1) / 2, head((u0 + u1) / 2)), (u0, head(u0))],
                  -.12, .14, to)
        bevel(bm, .035)
        add(a, "Boards", bm, "cab_navy")
        bm = bmesh.new()
        prism(bm, [(0.03, .1), (W - .03, .1)] + [(W - .03 - (W - .06) * q / 8, head(W - .03 - (W - .06) * q / 8) - .03)
                                               for q in range(9)], -.05, .05, to)
        add(a, "Core", bm, "door_navy", smooth=False)
        # ledges and braces on the inside, a kick plate outside
        bm = bmesh.new()
        for z in (1.0, 5.2, 9.4):
            prism(bm, [(.12, z - .42), (W - .12, z - .42), (W - .12, z + .42), (.12, z + .42)], -.28, -.1, to)
        for z0, z1 in ((1.4, 4.8), (5.6, 9.0)):
            prism(bm, [(.35, z0), (1.15, z0), (W - .35, z1), (W - 1.15, z1)], -.24, -.1, to)
        bevel(bm, .035)
        add(a, "Ledges", bm, "door_navy")
        bm = bmesh.new()
        for z in (1.0, 5.2, 9.4):    # strap hinges with a spear end, and the pintle on the edge
            prism(bm, [(-.02, z - .2), (3.6, z - .14), (3.9, z - .3), (4.5, z), (3.9, z + .3), (3.6, z + .14), (-.02, z + .2)],
                  .12, .2, to)
            boxf(bm, to, -.14, .1, .0, .24, z - .34, z + .34)
            for u in (.5, 1.6, 2.7, 3.85):
                boxf(bm, to, u - .07, u + .07, .18, .25, z - .07, z + .07)
        prism(bm, [(.2, .16), (W - .1, .16), (W - .1, .62), (.2, .62)], .12, .17, to)
        bevel(bm, .02)
        add(a, "Iron", bm, "sea_iron")
        bm = bmesh.new()
        for s in (1, -1):            # ring pull and rose, both faces
            w = .13 if s > 0 else -.11
            c = Vector((W - .8, 0, 4.4))
            boxf(bm, to, c.x - .22, c.x + .22, min(w, w + s * .06), max(w, w + s * .06), c.z - .35, c.z + .35)
            tube_path(bm, [to(c.x + .26 * math.sin(q * math.tau / 14), w + s * .14, c.z - .16 + .26 * math.cos(q * math.tau / 14))
                           for q in range(15)], .045, 6)
            boxf(bm, to, c.x - .07, c.x + .07, min(w, w + s * .2), max(w, w + s * .2), c.z + .04, c.z + .18)
        add(a, "Pull", bm, "brass", collide=False)
    done(a)


# ------------------------------------------------------------------ outside of the tower
def tower():
    with lib.asset("LighthouseTowerShell", CAT, "Hull",
                   notes="Outside of the tower in one skin: plinth, bands, window and door surrounds, corbel, gallery. "
                         "Does not collide (the inner wall cells do). Ground floor level at y=0.") as a:
        bands = [3.0, 13.2, 23.4, 33.6, 43.8, TOP]
        zs = sorted(set([-2.5, 0, 1.5] + bands + [b0 + (b1 - b0) / 2 for b0, b1 in zip(bands, bands[1:])]))
        bm = bmesh.new()
        out = [[bm.verts.new(P(skin_r(z), i * STEP, z)) for i in range(96)] for z in zs]
        inn = [[bm.verts.new(P(17.0, i * STEP, z)) for i in range(96)] for z in (zs[0], zs[-1])]
        for i in range(96):
            j = (i + 1) % 96
            for A, B in zip(out, out[1:]):
                bm.faces.new((A[i], A[j], B[j], B[i]))
            bm.faces.new((inn[0][i], inn[1][i], inn[1][j], inn[0][j]))
            bm.faces.new((inn[0][i], inn[0][j], out[0][j], out[0][i]))
            bm.faces.new((inn[1][i], out[-1][i], out[-1][j], inn[1][j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        cut = bmesh.new()
        wins = [(ang, fz + sill) for fz, _h, ws, _o in LEVELS.values() for ang, sill in ws]
        for ang, z in wins:
            prism(cut, arch(WIN_HW + .03, z - .03, z + WIN_H - WIN_RISE, WIN_RISE + .03), 15.0, 26, frame(ang))
        prism(cut, arch(DOOR_HW + .03, -3, DOOR_SPRING, DOOR_RISE + .03, 16), 12.0, 26, frame(270))
        bmesh.ops.recalc_face_normals(cut, faces=cut.faces[:])
        obs = []
        for nm, b in (("tmp_skin", bm), ("tmp_cut", cut)):
            me = bpy.data.meshes.new(nm)
            b.to_mesh(me)
            b.free()
            ob = bpy.data.objects.new(nm, me)
            lib.scene.collection.objects.link(ob)
            obs.append(ob)
        md = obs[0].modifiers.new("b", "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", obs[1]
        ev = obs[0].evaluated_get(bpy.context.evaluated_depsgraph_get())
        res = bpy.data.meshes.new_from_object(ev)
        for ob in obs:
            bpy.data.objects.remove(ob)
        groups = {}
        for p in res.polygons:
            z = p.center.z
            k = sum(z > b for b in bands[1:-1])
            radial = p.normal.dot(Vector((p.center.x, p.center.y, 0)).normalized())
            # reveals stay white: they show from inside past the window frames
            groups.setdefault("sea_red" if k % 2 and radial > .9 else "sea_white_tower", []).append(p.index)
        for sw, idx in groups.items():
            b = bmesh.new()
            b.from_mesh(res)
            keep = set(idx)
            bmesh.ops.delete(b, geom=[f for f in b.faces if f.index not in keep], context="FACES")
            ob = add(a, "Skin" + ("Red" if sw == "sea_red" else "White"), b, sw, keep=True, collide=False, recalc=False)
            round_normals(ob, slope=True)

        # ashlar plinth, stopping at the door surround
        bm = bmesh.new()
        s, e = 270 + 21.6, 270 + 338.4
        for c, (z0, z1) in enumerate(((-2.4, -.35), (-.3, 1.35), (1.4, 2.9))):
            m = 26
            half = .5 if c % 2 else 0
            ed = [s] + [s + (e - s) * (k + half) / m for k in range(1 if not half else 0, m)] + [e]
            for a0, a1 in zip(ed, ed[1:]):
                cell(bm, a0 + .07, a1 - .07, z0, z1, 21.2, 22.35 - c * .12, na=3)
        bevel(bm, .07)
        add(a, "Plinth", bm, "sea_stone", collide=False)
        bm = bmesh.new()
        cell(bm, s, e, -2.45, 2.85, 21.2, 21.98)
        add(a, "PlinthBed", bm, "granite_dk", collide=False)

        # door surround: quoins and voussoirs, plus a keystone
        bm = bmesh.new()
        to = frame(270)
        for sgn in (-1, 1):
            z = -2.4
            for k, h in enumerate((2.35, 2.1, 2.1, 2.1, 2.1, 2.1)):
                w = 1.95 if k % 2 else 1.5
                boxf(bm, to, *sorted((sgn * DOOR_HW, sgn * (DOOR_HW + w))), 18.4, 22.55, z + .03, min(z + h, DOOR_SPRING) - .03)
                z += h
        rad = (DOOR_HW ** 2 + DOOR_RISE ** 2) / (2 * DOOR_RISE)
        cz = DOOR_SPRING + DOOR_RISE - rad
        t = math.asin(DOOR_HW / rad)
        N = 11
        for k in range(N):
            b0, b1 = -t * 1.13 + 2.26 * t * k / N + .0025, -t * 1.13 + 2.26 * t * (k + 1) / N - .0025
            key = k == N // 2
            r1 = rad + (2.1 if key else 1.6)
            prism(bm, [(q * math.sin(b), cz + q * math.cos(b)) for q, b in
                       ((rad, b0), (rad, (b0 + b1) / 2), (rad, b1), (r1, b1), (r1, (b0 + b1) / 2), (r1, b0))],
                  18.4, 22.8 if key else 22.5, to)
        bevel(bm, .07)
        add(a, "DoorSurround", bm, "limestone", collide=False)

        # window surrounds with a projecting sill
        bm = bmesh.new()
        for ang, z in wins:
            to = frame(ang)
            f = max(skin_r(z), skin_r(z + WIN_H)) + .16
            o = arch(WIN_HW + .55, z, z + WIN_H - WIN_RISE + .1, WIN_RISE + .45, 9)
            i = arch(WIN_HW, z, z + WIN_H - WIN_RISE, WIN_RISE, 9)
            for k in range(1, len(o)):
                k2 = (k + 1) % len(o)
                prism(bm, [o[k], o[k2], i[k2], i[k]], f - 1.0, f, to)
            boxf(bm, to, -WIN_HW - .75, WIN_HW + .75, f - 1.4, f + .25, z - .5, z + .02)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        dead = [fc for fc in bm.faces if all(len(x.link_faces) > 2 for x in fc.edges)]
        bmesh.ops.delete(bm, geom=dead, context="FACES_ONLY")
        bevel(bm, .05)
        add(a, "WindowSurrounds", bm, "limestone", collide=False)

        # corbel: string course, cove, fascia; then the deck
        a.lathe("Corbel", [(17.0, TOP - .5), (18.45, TOP - .5), (18.95, TOP - .3), (18.95, TOP + .1), (18.6, TOP + .3),
                           (18.7, TOP + 1.0), (19.1, TOP + 1.8), (19.8, TOP + 2.5), (20.8, TOP + 3.05),
                           (21.5, TOP + 3.2), (21.5, TOP + 3.75), (17.0, TOP + 3.75)], "sea_white_tower", seg=96, closed=True)
        a.lathe("Deck", [(16.55, TOP + 3.7), (21.85, TOP + 3.7), (21.98, TOP + 3.82), (21.98, TOP + 4.28),
                         (21.88, TOP + 4.4), (16.55, TOP + 4.4)], "sea_iron", seg=96, closed=True)
        bm = bmesh.new()
        for k in range(24):    # curved iron brackets under the deck
            t2 = frame(k * 15 + 7.5)
            pr = [(18.55, .35), (18.9, .35)] + [(18.9 + 2.5 * (1 - math.cos(q)), .9 + 2.45 * math.sin(q))
                                               for q in (R(x) for x in (15, 40, 65, 90))] + [(21.4, 3.72), (18.55, 3.72)]
            A = [bm.verts.new(t2(-.16, w, TOP + z)) for w, z in pr]
            B = [bm.verts.new(t2(.16, w, TOP + z)) for w, z in pr]
            bm.faces.new(A)
            bm.faces.new(B[::-1])
            for i in range(len(pr)):
                j = (i + 1) % len(pr)
                bm.faces.new((A[i], B[i], B[j], A[j]))
        add(a, "Brackets", bm, "sea_iron", collide=False, smooth=False)
        # gallery rail: 24 posts with ball caps, balusters, three rings
        z = TOP + 4.4
        for k in range(24):
            p = P(21.5, k * 15, z - .1)
            a.lathe(f"GPost{k}", [(0, 0), (.2, 0), (.2, .3), (.11, .4), (.11, 3.2), (.2, 3.35), (.24, 3.5), (.17, 3.68), (0, 3.75)],
                    "sea_iron", seg=8, loc=p)
        for h, r in ((.45, .06), (1.7, .05), (3.1, .1)):
            a.lathe(f"GRing{h}", [(21.5 - r, z + h - r), (21.5 + r, z + h - r), (21.5 + r, z + h + r), (21.5 - r, z + h + r)],
                    "sea_iron", seg=96, closed=True)
        bm = bmesh.new()
        for k in range(24 * 4):
            if k % 4:
                boxf(bm, frame(k * 3.75), -.04, .04, 21.46, 21.54, z + .4, z + 3.05)
        add(a, "GBalusters", bm, "sea_iron", collide=False, smooth=False)
        for ob in a.parts:
            ob["collide"] = False
    done(a)


def lantern():
    """24-sided glazed lantern on a low iron wall; every pane and wall panel is its own mesh and collides."""
    N, RV, Z1, Z2 = 24, 17.05, 2.5, 11.0
    with lib.asset("LighthouseLantern", CAT, "Hull", notes="Lantern room wall: low panel wall, storm panes, astragals. "
                   "Lantern floor level at y=0.") as a:
        ap = RV * math.cos(math.pi / N)
        hw = RV * math.sin(math.pi / N)
        fr = bmesh.new()
        for k in range(N):
            to = frame((k + .5) * 360 / N)
            bm = bmesh.new()
            boxf(bm, to, -hw * 1.01, hw * 1.01, ap - .3, ap + .3, -.12, Z1)
            add(a, f"Panel{k:02d}", bm, "paint_w", keep=True, smooth=False)
            boxf(fr, to, -hw + .5, hw - .5, ap - .36, ap + .36, .55, 1.95)     # raised field, both faces
            bm = bmesh.new()
            boxf(bm, to, -hw, hw, ap - .05, ap + .05, Z1 - .05, Z2 + .05)
            add(a, f"CleanGlass{k:02d}", bm, "lighthouse_pane", smooth=False)
        bevel(fr, .05)
        add(a, "Fields", fr, "paint_cr", collide=False)
        bm = bmesh.new()
        for k in range(N):
            to = frame((k + .5) * 360 / N)
            L = lambda d: (ap + d) * math.tan(math.pi / N)  # noqa: E731
            for z0, z1, d in ((Z1 - .06, Z1 + .2, .42), (5.3, 5.46, .14), (8.1, 8.26, .14), (Z2 - .1, Z2 + .5, .4), (-.12, .3, .38)):
                # mitred ring segment
                pts = [(-L(-d), ap - d), (L(-d), ap - d), (L(d), ap + d), (-L(d), ap + d)]
                A = [bm.verts.new(to(u, w, z0)) for u, w in pts]
                B = [bm.verts.new(to(u, w, z1)) for u, w in pts]
                bm.faces.new(A)
                bm.faces.new(B[::-1])
                for i in range(4):
                    bm.faces.new((A[i], B[i], B[(i + 1) % 4], A[(i + 1) % 4]))
            t2 = frame(k * 360 / N)
            boxf(bm, t2, -.1, .1, RV - .22, RV + .2, Z1, Z2)
        add(a, "Astragals", bm, "sea_iron", collide=False, smooth=False)
    done(a)


def dome():
    with lib.asset("LighthouseDome", CAT, "Hull", notes="Lantern roof with vent ball and lightning rod; sits on the "
                   "lantern's top ring (11.4 above the lantern floor).") as a:
        prof = [(17.2, 0), (18.3, 0), (18.5, .18), (18.3, .42), (17.6, .6), (17.0, 1.25), (15.9, 2.6), (14.0, 4.1),
                (11.4, 5.5), (8.4, 6.7), (5.4, 7.7), (3.0, 8.7), (2.1, 9.6), (0, 9.6)]
        prof = prof[:4] + smooth_profile(prof[4:13], 3) + prof[13:]
        a.lathe("Roof", prof + [(0, 9.0)], "sea_red", seg=72)
        rib = prof[4:-1]
        bm = bmesh.new()
        for k in range(24):     # standing seams
            to = frame(k * 15)
            A = []
            for q, (w, z) in enumerate(rib):       # one continuous fin following the roof
                (wa, za), (wb, zb) = rib[max(q - 1, 0)], rib[min(q + 1, len(rib) - 1)]
                nr = Vector((zb - za, 0, wa - wb)).normalized()
                A.append([bm.verts.new(to(u, w + nr.x * h, z + nr.z * h)) for u, h in ((-.09, -.06), (-.07, .14), (.07, .14), (.09, -.06))])
            for A0, A1 in zip(A, A[1:]):
                for i in range(4):
                    bm.faces.new((A0[i], A1[i], A1[(i + 1) % 4], A0[(i + 1) % 4]))
            bm.faces.new(A[0])
            bm.faces.new(A[-1][::-1])
        add(a, "Seams", bm, "sea_red", smooth=False)
        a.lathe("Vent", [(0, 9.3), (2.25, 9.3), (2.45, 9.5), (2.25, 9.7), (1.75, 9.8), (1.75, 11.0), (2.5, 11.15),
                         (2.45, 11.35), (1.2, 12.0), (.55, 12.4), (.45, 12.8), (0, 12.8)], "sea_iron", seg=24)
        ball = [(.95 * math.cos(R(x)), 13.55 + .95 * math.sin(R(x))) for x in range(-90, 91, 18)]
        a.lathe("Ball", [(0, ball[0][1])] + ball[1:-1] + [(0, ball[-1][1])], "brass", seg=20)
        a.lathe("Rod", [(0, 14.3), (.16, 14.3), (.1, 16.0), (.2, 16.1), (.2, 16.25), (.07, 16.4), (.02, 18.2), (0, 18.2)],
                "sea_iron", seg=8)
        # lining seen from inside: shallow boarded cone with an iron collar
        a.lathe("Lining", [(.01, 4.6), (2.4, 4.6), (17.5, -.04), (17.5, .3), (2.4, 4.85), (.01, 4.85)],
                "paint_cr", seg=48, closed=True)
        a.lathe("Collar", [(2.2, 4.2), (2.8, 4.2), (2.9, 4.65), (2.2, 4.65)], "sea_iron", seg=24, closed=True)
        for ob in a.parts:
            if ob.name.split("_")[-1] in ("Lining", "Collar"):
                ob["collide"] = False
    done(a)


# ------------------------------------------------------------------ rock
def rock():
    edge = [(-12, -35), (12, -35), (17, -20), (22, -6), (21, 10), (13, 19), (1, 23), (-13, 19), (-21, 8), (-20, -8), (-15, -20)]
    edge = [(x * 1.5, y * 1.5) for x, y in edge]
    rng = random.Random(7)

    def radius(ang):   # distance to the outline along a plan angle
        dx, dy = math.cos(R(ang)), math.sin(R(ang))
        for (x0, y0), (x1, y1) in zip(edge, edge[1:] + edge[:1]):
            ex, ey = x1 - x0, y1 - y0
            det = dx * -ey + ex * dy
            if abs(det) < 1e-9:
                continue
            t = (x0 * -ey + ex * y0) / det
            s = (dx * y0 - dy * x0) / det
            if t > 0 and -1e-6 <= s <= 1 + 1e-6:
                return t
        raise ValueError(ang)
    with lib.asset("LighthouseRock", CAT, "Hull", notes="Rock islet with boulders and the granite pad the van stands on "
                   "(pad top 1 below the ground floor). Only the pad collides.") as a:
        bm = bmesh.new()
        n = 84
        fr = [0, .3, .52, .7, .84, .94, 1.0, 1.035, 1.1, 1.16, 1.27, 1.4]
        zz = [-1.25, -1.25, -1.3, -1.35, -1.3, -1.2, -1.9, -3.6, -4.3, -6.1, -7.0, -10]
        rings = []
        for j, (f, z) in enumerate(zip(fr, zz)):
            row = []
            for i in range(n):
                ang = (i + (.5 if j % 2 else 0)) * 360 / n
                rr = radius(ang) * f
                x, y = rr * math.cos(R(ang)), rr * math.sin(R(ang))
                v = Vector((x * .13, y * .13, j * .7))
                h = noise.noise(v) + .5 * noise.noise(v * 2.7)
                if f > .9:
                    # buttresses and gullies: push whole columns in and out
                    push = 3.2 * noise.noise(Vector((x / f * .09, y / f * .09, 5))) + .7 * noise.noise(Vector((x / f * .3, y / f * .3, j * .4)))
                    rr += push * min(1, (f - .9) * 9)
                zc = z + h * (1.3 if f > .8 else .55) + rng.uniform(-.15, .15)
                x, y = rr * math.cos(R(ang)), rr * math.sin(R(ang))
                if (abs(x) < 9.5 and -56 < y < -14) or math.hypot(x, y) < 25:
                    zc = min(zc, -1.3)
                row.append(bm.verts.new((-x, y, zc)))
                if f == 0:
                    break
            rings.append(row)
        for j, (A, B) in enumerate(zip(rings, rings[1:])):
            for i in range(n):
                i2 = (i + 1) % n
                if len(A) == 1:
                    bm.faces.new((A[0], B[i], B[i2]))
                elif j % 2:   # A is the shifted row
                    bm.faces.new((A[i], B[i], B[i2]))
                    bm.faces.new((A[i], B[i2], A[i2]))
                else:
                    bm.faces.new((A[i], B[i], A[i2]))
                    bm.faces.new((A[i2], B[i], B[i2]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if sum(f.normal.z for f in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])

        ground = BVHTree.FromBMesh(bm)

        def boulder(x, y, r, z=None):
            if z is None:      # bed it into the rock under it, or into the sea floor
                hit = ground.ray_cast(Vector((-x, y, 20)), Vector((0, 0, -1)))[0]
                z = (hit.z if hit else -7.5) + r * .25
            b = bmesh.new()
            sc = Vector((r * rng.uniform(.95, 1.2), r * rng.uniform(.8, 1), r * rng.uniform(.75, 1)))
            for _ in range(17):
                d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * rng.uniform(.88, 1.05)
                b.verts.new((d.x * sc.x, d.y * sc.y, d.z * sc.z))
            hull = bmesh.ops.convex_hull(b, input=b.verts[:])
            bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS")
            bmesh.ops.dissolve_limit(b, angle_limit=R(14), verts=b.verts[:], edges=b.edges[:])
            bmesh.ops.bevel(b, geom=b.edges[:], offset=r * .05, segments=1, affect="EDGES", clamp_overlap=True)
            q = rng.uniform(0, 6.28)
            mp = {}
            for v in b.verts:
                c = v.co
                mp[v] = bm.verts.new((-x + c.x * math.cos(q) - c.y * math.sin(q), y + c.x * math.sin(q) + c.y * math.cos(q), z + c.z))
            for f in b.faces:
                bm.faces.new([mp[v] for v in f.verts])
            b.free()
            del hull
        for x, y, rr in ((-17, -15, 2.2), (-19, 2, 2.4), (-16, 14, 1.9), (-6, 20, 2.3), (7, 20, 2.0), (17, 13, 2.6),
                         (21, 0, 1.9), (18, -13, 2.3), (13, -27, 1.6), (-12, -29, 1.8)):
            x, y, r = x * 1.5, y * 1.5, rr * 1.5
            boulder(x, y, r)
            t = math.atan2(y, x)
            for k in range(3):     # smaller ones tumbling down towards the water
                o = t + rng.uniform(-.75, .75)
                d = r * rng.uniform(1.1, 1.7)
                boulder(x + d * math.cos(o), y + d * math.sin(o), r * rng.uniform(.4, .62))
        for _ in range(26):        # skerries round the waterline
            ang = rng.uniform(0, 360)
            rr = radius(ang) * rng.uniform(1.12, 1.3)
            if 252 < ang < 288:
                continue
            boulder(rr * math.cos(R(ang)), rr * math.sin(R(ang)), rng.uniform(1.4, 2.8))
        # split dry / wet at the tide line
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-4, plane_co=(0, 0, -4.7), plane_no=(0, 0, 1))
        me = bpy.data.meshes.new("tmp_rock")
        bm.to_mesh(me)
        bm.free()
        for role, sw, wet in (("Dry", "sea_rock", False), ("Wet", "lighthouse_rock_wet", True)):
            b = bmesh.new()
            b.from_mesh(me)
            bmesh.ops.delete(b, geom=[f for f in b.faces if (f.calc_center_median().z < -4.7) != wet], context="FACES")
            add(a, role, b, sw, collide=False, smooth=False, recalc=False)
        # granite setts under the van
        bm = bmesh.new()
        for i in range(12):
            for j in range(5):
                x0 = -7.5 + 3 * j - (1.5 if i % 2 else 0)
                x1 = min(x0 + 3, 7.5)
                x0 = max(x0, -7.5)
                y0 = -22.9 - 2.4 * i
                if x1 - x0 > .3:
                    boxf(bm, lambda u, w, z: Vector((u, w, z)), x0 + .04, x1 - .04, y0 - 2.32, y0, -2.4, -1.0)
            if i % 2:
                boxf(bm, lambda u, w, z: Vector((u, w, z)), 6.04, 7.46, y0 - 2.32, y0, -2.4, -1.0)
        bevel(bm, .06)
        add(a, "Setts", bm, "granite_lt", collide=False)
        a.rbox("Pad", (-7.6, -51.8, -3), (7.6, -18.5, -1.08), "sea_stone", keep=True)
    done(a)


# ------------------------------------------------------------------ build
tower()
lantern()
dome()
inner_wall("LighthouseWallGround", "Ground", door=True)
inner_wall("LighthouseWallOffice", "Office")
inner_wall("LighthouseWallBunk", "Bunk")
inner_wall("LighthouseWallWatch", "Watch")
ground_floor()
upper_floor("LighthouseFloorOffice", "Office", "board", 1.5)
upper_floor("LighthouseFloorBunk", "Bunk", "board", 1.5)
upper_floor("LighthouseFloorWatch", "Watch", "board", 1.5)
upper_floor("LighthouseFloorLantern", "Lantern", "sea_float", 3.0)
flight("LighthouseStairFlight", 18, 150, 15.0, (3, 18))
flight("LighthouseStairFlightTop", 16, 125, 13.5, (3, 16))
window()
door("LighthouseDoorLeafL", 1)
door("LighthouseDoorLeafR", -1)
rock()
for k, v in offsets.items():
    print("OFFSET", k, tuple(round(c, 4) for c in v))
lib.finish(gap=4)
