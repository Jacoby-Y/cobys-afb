"""Cinema shell kit (Big Boy Movies theater): brick walls, broken back wall, dividing wall, ceilings, roof,
marble / carpet floors, stepped (raked) auditorium floor, stage, acoustic panels, aisle light strip.

Brief
- Seen from the car park (brick exterior, pressure washed), from inside the lobby (marble, carpet, light ceiling)
  and the dark auditorium (black walls / ceiling, fabric panels, carpeted stepped rows, wood stage). Avatar ~5 tall.
- Sizes from the measured theater (scratchpad theater_dims.md): exterior walls 1.0 thick, lobby 15.4 tall,
  auditorium 25.4 tall; back wall hole ~19 x 17.6; loose bricks 1.86 x 0.92 x 1.0; divider 1.0 x 25.4 black with
  8-wide doorways (clear ~8.4); auditorium 78 wide; stage 72 x 3 x 14 + gold lip 0.4; acoustic panels 8 x 17 x 0.4;
  aisle light strip 0.3 wide; marble tile 3 x 2.9 x 0.04.
- Kit grid (kit/KIT_SPEC.md): wall lengths centre-line to centre-line, pivot = wall line at the base (bbox centred
  on the wall line), front / exterior = -Y, z = 0 = top of the floor structure.
- Brick: module 2.0 x 1.0 (brick 1.86 x 0.90 face, 0.14 head joint, 0.10 bed joint), running bond anchored at the
  piece's -X end so every even-length piece tiles. A 0.4 stone plinth at the base, then whole courses (15 lobby,
  25 auditorium), so lobby and auditorium courses line up. Bricks are shallow relief (0.06 proud of the mortar,
  chamfered by a slanted inset), so a 16 x 25.4 wall stays ~2,200 tris. The loose brick matches the wall brick.
- Stepped floor: tread 3.8 deep, rise 0.7 per row; aisle 3 wide each side with two 0.35 steps per row.
- Budgets: wall pieces <= 2,500 (broken wall is a hero piece <= 4,000), floor / ceiling tiles <= 600.
"""

import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Asset, Library  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402

PALETTE.update({
    "cin_brick_dk": ("6F3A2E", 0.85, 0.0, "SmoothPlastic", 0),      # quoins
    "cin_core": ("5A5552", 0.9, 0.0, "SmoothPlastic", 0),           # hidden wall structure
    "cin_plaster_dk": ("3B3A3E", 0.85, 0.0, "SmoothPlastic", 0),    # inside face of the brick walls
    "cin_plinth": ("5E5B57", 0.6, 0.0, "SmoothPlastic", 0),         # stone base course
    "cin_wall_blk": ("1C1C20", 0.85, 0.0, "SmoothPlastic", 0),      # auditorium / divider paint
    "cin_ceiling": ("EEE8DC", 0.8, 0.0, "SmoothPlastic", 0),        # lobby ceiling plaster
    "cin_roof": ("464A50", 0.5, 0.6, "SmoothPlastic", 0),           # metal roof deck
    "cin_marble": ("E9E2D4", 0.25, 0.0, "SmoothPlastic", 0),
    "cin_marble_dk": ("2E3B37", 0.25, 0.0, "SmoothPlastic", 0),
    "cin_grout": ("9D978C", 0.8, 0.0, "SmoothPlastic", 0),
    "cin_carpet": ("6E1E29", 0.95, 0.0, "SmoothPlastic", 0),        # burgundy cinema carpet
    "cin_gold": ("C8A052", 0.3, 0.9, "SmoothPlastic", 0),
    "cin_riser": ("252428", 0.7, 0.0, "SmoothPlastic", 0),
    "cin_stage": ("6A4930", 0.5, 0.0, "SmoothPlastic", 0),
    "cin_fabric": ("3A3842", 0.95, 0.0, "SmoothPlastic", 0),
    "cin_neon": ("FFC873", 0.3, 0.0, "Neon", 0),
})
REFLECTANCE.update({"cin_gold": 0.15, "cin_roof": 0.05})


# ------------------------------------------------------------------ fuse kept roles (as kit_walls.py)
def fuse_kept(asset):
    groups = {}
    for ob in asset.parts:
        if ob["keep"]:
            groups.setdefault(ob.name.split(".")[0], []).append(ob)
    for name, obs in groups.items():
        if len(obs) > 1:
            with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs,
                                           selected_objects=obs):
                bpy.ops.object.join()
            for o in obs[1:]:
                asset.parts.remove(o)
        obs[0].name = obs[0].data.name = name


_asset_exit = Asset.__exit__


def _exit(self, et, ev, tb):
    if not et:
        fuse_kept(self)
    return _asset_exit(self, et, ev, tb)


Asset.__exit__ = _exit


# ------------------------------------------------------------------ geometry helpers
def ext(a, role, prof, t0, t1, swatch, axis="x", collide=True, keep=False):
    """Extrude a 2D profile from t0 to t1 along axis. Profile is (y, z) for x, (x, z) for y, (x, y) for z.
    Ends are left unbevelled so pieces tile."""
    def P(t, u, v):
        return {"x": (t, u, v), "y": (u, t, v), "z": (u, v, t)}[axis]
    bm = bmesh.new()
    A = [bm.verts.new(P(t0, u, v)) for u, v in prof]
    B = [bm.verts.new(P(t1, u, v)) for u, v in prof]
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bm.faces.new(A)
    bm.faces.new(list(reversed(B)))
    return a._finish(role, bm, swatch, keep=keep, collide=collide)


def box(a, role, lo, hi, swatch, collide=True, keep=False):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    return ext(a, role, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, swatch, collide=collide, keep=keep)


def oface(bm, vs, out):
    """New face wound so its normal points along out."""
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.dot(Vector(out)) < 0:
        f.normal_flip()
    return f


def hull(a, role, pts, swatch, collide=True):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    res = bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.delete(bm, geom=[g for g in res["geom_interior"] + res["geom_unused"]
                               if isinstance(g, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=0.01, verts=bm.verts[:], edges=bm.edges[:])
    return a._finish(role, bm, swatch, collide=collide, sharp=12)


def rects_minus(x0, x1, z0, z1, holes):
    """Rectangle [x0,x1] x [z0,z1] minus holes (hx0, hx1, hz0, hz1) -> rectangles (copied from kit_walls.py)."""
    xs = sorted({x0, x1} | {min(max(h[i], x0), x1) for h in holes for i in (0, 1)})
    cols = []
    for a, b in zip(xs, xs[1:]):
        if b - a < 1e-6:
            continue
        m = (a + b) / 2
        iv = [[z0, z1]]
        for hx0, hx1, hz0, hz1 in holes:
            if hx0 < m < hx1:
                nv = []
                for r0, r1 in iv:
                    if hz1 <= r0 or hz0 >= r1:
                        nv.append([r0, r1])
                        continue
                    if hz0 > r0:
                        nv.append([r0, hz0])
                    if hz1 < r1:
                        nv.append([hz1, r1])
                iv = nv
        iv = [tuple(r) for r in iv if r[1] - r[0] > 1e-4]
        if cols and cols[-1][2] == iv and abs(cols[-1][1] - a) < 1e-6:
            cols[-1][1] = b
        else:
            cols.append([a, b, iv])
    return [(a, b, za, zb) for a, b, iv in cols for za, zb in iv]


def h01(i, j, k=0):
    """Deterministic 0..1 hash (deliberate variation, same every build)."""
    v = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791)
    return (v % 1000) / 1000.0


# ------------------------------------------------------------------ brick walls
T = 1.0
PLINTH = 0.4
BX, BZ = 2.0, 1.0            # brick module (stretcher + head joint, course)
JX, JZ = 0.14, 0.10          # head / bed joint
Y_FACE, Y_MORT = -0.50, -0.44
INS = 0.03                   # relief chamfer inset
CORE_Y = (-0.41, 0.46)
H_LOBBY, H_AUD = 15.4, 25.4


def course_cells(c, x0, x1):
    """Brick cells of course c on a piece spanning x0..x1 (running bond anchored at x0).
    Returns (xa, xb, joint_left, joint_right): joint_* False where the piece end cuts a brick (no joint, open end)."""
    off = (c % 2) * 1.0
    js = [x0 + off + BX * k for k in range(int((x1 - x0) / BX) + 2)]
    js = [j for j in js if x0 - 1e-6 <= j <= x1 + 1e-6]
    cuts = sorted(set([round(x0, 6), round(x1, 6)] + [round(j, 6) for j in js]))
    jset = set(round(j, 6) for j in js)
    return [(xa, xb, xa in jset, xb in jset) for xa, xb in zip(cuts, cuts[1:]) if xb - xa > 1e-6]


def relief_brick(bm, xa, xb, za, zb, yb, yf, open_l, open_r):
    """Brick face relief from the mortar plane yb out to yf (-Y), edges chamfered by a slanted inset.
    Open ends (piece boundary inside a brick) have no inset and no side face, so the brick runs on into the
    neighbouring piece."""
    il = 0 if open_l else INS
    ir = 0 if open_r else INS
    c = Vector(((xa + xb) / 2, (yb + yf) / 2, (za + zb) / 2))
    b = [bm.verts.new(p) for p in ((xa, yb, za), (xb, yb, za), (xb, yb, zb), (xa, yb, zb))]
    f = [bm.verts.new(p) for p in ((xa + il, yf, za + INS), (xb - ir, yf, za + INS), (xb - ir, yf, zb - INS),
                                   (xa + il, yf, zb - INS))]

    def add(vs):
        fc = sum((v.co for v in vs), Vector()) / len(vs)
        oface(bm, vs, fc - c)
    add(f)
    add([b[0], b[1], f[1], f[0]])        # bottom
    add([b[3], b[2], f[2], f[3]])        # top
    if not open_l:
        add([b[0], b[3], f[3], f[0]])
    if not open_r:
        add([b[1], b[2], f[2], f[1]])


def bricks_course(bm, c, x0, x1, keep_iv=None, skip_cells=()):
    """Relief bricks of course c on piece x0..x1; keep_iv = (ia, ib) limits to cells inside that interval."""
    z0 = PLINTH + c * BZ
    za, zb = z0 + JZ / 2, z0 + BZ - JZ / 2
    for xa, xb, jl, jr in course_cells(c, x0, x1):
        if keep_iv and (xa < keep_iv[0] - 1e-6 or xb > keep_iv[1] + 1e-6):
            continue
        open_l = abs(xa - x0) < 1e-6 and not jl
        open_r = abs(xb - x1) < 1e-6 and not jr
        ba = xa if open_l else xa + JX / 2
        bb = xb if open_r else xb - JX / 2
        # deliberate variation: about one brick in nine sits 0.015 back
        yf = Y_FACE + (0.015 if h01(c, int(round(xa * 2))) < 0.11 else 0.0)
        relief_brick(bm, ba, bb, za, zb, Y_MORT, yf, open_l, open_r)


def plinth(a, xa, xb):
    ext(a, "CleanPlinth", [(-0.40, 0.0), (Y_FACE, 0.0), (Y_FACE, PLINTH - 0.04), (Y_FACE + 0.04, PLINTH),
                           (-0.40, PLINTH)], xa, xb, "cin_plinth")


def brick_wall(a, L, h):
    x0, x1 = -L / 2, L / 2
    box(a, "Core", (x0, CORE_Y[0], 0), (x1, CORE_Y[1], h), "cin_core")
    box(a, "Plaster", (x0, CORE_Y[1], 0), (x1, 0.5, h), "cin_plaster_dk")
    box(a, "CleanMortar", (x0, Y_MORT, PLINTH), (x1, -0.40, h), "mortar")
    plinth(a, x0, x1)
    bm = bmesh.new()
    for c in range(round((h - PLINTH) / BZ)):
        bricks_course(bm, c, x0, x1)
    a._finish("CleanBrick", bm, "brick", recalc=False)


def brick_corner(a, h):
    """Corner pier: mortar column on the corner point, quoins wrapping the -Y and +X faces, plinth wrap."""
    box(a, "Column", (-0.48, -0.48, 0), (0.48, 0.48, h), "mortar")
    for nm, lo, hi in (("CleanPlinth", (-1.4, -0.6, 0), (0.6, -0.3, PLINTH)),
                       ("CleanPlinth", (0.3, -0.6, 0), (0.6, 1.4, PLINTH))):
        a.rbox(nm, lo, hi, "cin_plinth", bev=0.03, seg=1)
    for c in range(round((h - PLINTH) / BZ)):
        za, zb = PLINTH + c + JZ / 2, PLINTH + c + BZ - JZ / 2
        lx, ly = (1.4, 0.4) if c % 2 == 0 else (0.4, 1.4)
        a.rbox("CleanQuoin", (-lx, -0.6, za), (0.6, -0.3, zb), "cin_brick_dk", bev=0.03, seg=1)
        a.rbox("CleanQuoin", (0.3, -0.6, za), (0.6, ly, zb), "cin_brick_dk", bev=0.03, seg=1)


# ------------------------------------------------------------------ broken back wall
BROKEN_L = 24
# hole interval per course (left joint, right joint); even courses sit on even x, odd courses on odd x
HOLE = [(-10, 10), (-9, 9), (-10, 10), (-9, 9), (-10, 8), (-9, 9), (-10, 10), (-9, 9), (-8, 10), (-9, 9),
        (-10, 8), (-9, 9), (-8, 8), (-7, 7), (-6, 6), (-5, 3), (-2, 2)]


def broken_brick(a, x_joint, direction, za, zb, seed):
    """Full-depth brick next to the hole edge: starts at the joint, broken end slanted (convex hull)."""
    s = x_joint + direction * JX / 2
    f = 0.35 + 0.6 * h01(seed, 7)
    pts = []
    for y in (Y_FACE, 0.47):
        for z in (za, zb):
            e = 1.86 * min(1.0, f + 0.25 * (h01(seed, int(y * 10), int(z * 10)) - 0.5))
            pts += [(s, y, z), (s + direction * e, y, z)]
    # chamfer the intact front edges a hair so the face matches the relief bricks
    pts = [(x, y, z) for x, y, z in pts]
    hull(a, "CleanBrick", pts, "brick")


def broken_wall(a):
    L, h = BROKEN_L, H_AUD
    x0, x1 = -L / 2, L / 2
    n = round((h - PLINTH) / BZ)
    bm = bmesh.new()
    for c in range(n):
        z0 = PLINTH + c
        za, zb = z0 + JZ / 2, z0 + BZ - JZ / 2
        if c < len(HOLE):
            hl, hr = HOLE[c]
            pr_l = (0.0, 0.3, 0.6, 0.9)[int(h01(c, 1) * 4)]       # interior plaster broken back further
            pr_r = (0.0, 0.3, 0.6, 0.9)[int(h01(c, 2) * 4)]
            for ia, ib, brk_at, d in ((x0, hl, hl, 1), (hr, x1, hr, -1)):
                if ib - ia > 1e-6:
                    bricks_course(bm, c, x0, x1, keep_iv=(ia, ib))
                    box(a, "Core", (ia - (0.12 if d < 0 else 0), CORE_Y[0], z0),
                        (ib + (0.12 if d > 0 else 0), CORE_Y[1], z0 + 1), "cin_core")
                    box(a, "CleanMortar", (ia, Y_MORT, z0), (ib, -0.40, z0 + 1), "mortar")
                    pa, pb = (ia, ib - pr_l) if d > 0 else (ia + pr_r, ib)
                    if pb - pa > 0.05:
                        box(a, "Plaster", (pa, CORE_Y[1], z0), (pb, 0.5, z0 + 1), "cin_plaster_dk")
                broken_brick(a, brk_at, d, za, zb, c * 10 + (1 if d > 0 else 2))
            if c == 0:
                plinth(a, x0, hl)
                plinth(a, hr, x1)
                box(a, "Core", (x0, CORE_Y[0], 0), (hl, CORE_Y[1], PLINTH), "cin_core")
                box(a, "Core", (hr, CORE_Y[0], 0), (x1, CORE_Y[1], PLINTH), "cin_core")
                box(a, "Plaster", (x0, CORE_Y[1], 0), (hl, 0.5, PLINTH), "cin_plaster_dk")
                box(a, "Plaster", (hr, CORE_Y[1], 0), (x1, 0.5, PLINTH), "cin_plaster_dk")
        else:
            bricks_course(bm, c, x0, x1)
    top = PLINTH + len(HOLE)
    box(a, "Core", (x0, CORE_Y[0], top), (x1, CORE_Y[1], h), "cin_core")
    box(a, "CleanMortar", (x0, Y_MORT, top), (x1, -0.40, h), "mortar")
    box(a, "Plaster", (x0, CORE_Y[1], top), (x1, 0.5, h), "cin_plaster_dk")
    a._finish("CleanBrick", bm, "brick", recalc=False)


def loose_brick(a):
    """1.86 x 1.0 x 0.92 brick, chamfered, with one chipped corner (hull of the chamfer points)."""
    hx, hy, hz, c = 0.93, 0.5, 0.46, 0.05
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                if (sx, sy, sz) == (1, -1, 1):        # chipped corner
                    cx, cy, cz = 0.24, 0.16, 0.14
                else:
                    cx = cy = cz = c
                pts += [(sx * (hx - cx), sy * hy, sz * (hz - cz)),
                        (sx * hx, sy * (hy - cy), sz * (hz - cz)),
                        (sx * (hx - cx), sy * (hy - cy), sz * hz)]
    pts = [(x, y, z + hz) for x, y, z in pts]
    hull(a, "Body", pts, "brick")


# ------------------------------------------------------------------ dividing wall (black, 1.0 thick)
def div_wall(a, L, holes):
    h = H_AUD
    x0, x1 = -L / 2, L / 2
    for xa, xb, za, zb in rects_minus(x0, x1, 0, h, holes):
        box(a, "Core", (xa, -0.46, za), (xb, 0.46, zb), "cin_core")
        box(a, "Paint", (xa, -0.5, za), (xb, -0.46, zb), "cin_wall_blk")
        box(a, "Paint", (xa, 0.46, za), (xb, 0.5, zb), "cin_wall_blk")
    # dark base both sides, stopping at the door casing
    base_holes = [(hx0 - 0.3, hx1 + 0.3, hz0, hz1) for hx0, hx1, hz0, hz1 in holes]
    for xa, xb, za, zb in rects_minus(x0, x1, 0, 0.5, base_holes):
        for s in (-1, 1):
            prof = [(0.48, 0.0), (0.55, 0.0), (0.55, 0.46), (0.52, 0.5), (0.48, 0.5)]
            ext(a, "Base", [(s * y, z) for y, z in prof], xa, xb, "blk_metal", collide=False)


def div_door_trim(a):
    """8.4 x 8.6 rough opening: black metal jamb liner (clear 8.0 x 8.4), gold casing, steel lintel band."""
    box(a, "Jamb", (-4.2, -0.5, 0), (-4.0, 0.5, 8.6), "blk_metal")
    box(a, "Jamb", (4.0, -0.5, 0), (4.2, 0.5, 8.6), "blk_metal")
    box(a, "Jamb", (-4.2, -0.5, 8.4), (4.2, 0.5, 8.6), "blk_metal")
    for s in (-1, 1):
        y0, y1 = (-0.56, -0.49) if s < 0 else (0.49, 0.56)
        a.rbox("Casing", (-4.45, y0, 0), (-4.15, y1, 8.85), "cin_gold", bev=0.02, seg=1)
        a.rbox("Casing", (4.15, y0, 0), (4.45, y1, 8.85), "cin_gold", bev=0.02, seg=1)
        a.rbox("Casing", (-4.45, y0, 8.55), (4.45, y1, 8.85), "cin_gold", bev=0.02, seg=1)
        a.rbox("Lintel", (-5.0, y0, 8.85), (5.0, y1, 9.45), "blk_metal", bev=0.02, seg=1)


# ------------------------------------------------------------------ floors
def frustum(bm, x0, y0, x1, y1, z0, z1, ins):
    lo = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0))]
    hi = [bm.verts.new(p) for p in ((x0 + ins, y0 + ins, z1), (x1 - ins, y0 + ins, z1), (x1 - ins, y1 - ins, z1),
                                    (x0 + ins, y1 - ins, z1))]
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    for i in range(4):
        j = (i + 1) % 4
        vs = (lo[i], lo[j], hi[j], hi[i])
        oface(bm, vs, sum((v.co for v in vs), Vector()) / 4 - c)
    oface(bm, hi, (0, 0, 1))


def marble_panel(a, n=8, s=2.0):
    box(a, "Base", (-n / 2, -n / 2, 0), (n / 2, n / 2, 0.15), "cin_grout")
    k = round(n / s)
    for dark, role, sw in ((0, "CleanFloor", "cin_marble"), (1, "CleanFloorDark", "cin_marble_dk")):
        bm = bmesh.new()
        for i in range(k):
            for j in range(k):
                if (i + j) % 2 == dark:
                    x0, y0 = -n / 2 + i * s, -n / 2 + j * s
                    frustum(bm, x0 + 0.03, y0 + 0.03, x0 + s - 0.03, y0 + s - 0.03, 0.12, 0.2, 0.02)
        a._finish(role, bm, sw, recalc=False)


# ------------------------------------------------------------------ stepped auditorium floor
TREAD, RISE, FIN = 3.8, 0.7, 0.2
ROWS = "ABCDEFGH"
AISLE = 3.0


def row_top(k):
    return FIN + RISE * k


def nosing(a, x0, x1, yf, top, neon=False):
    """Gold nosing on a step front edge (front at yf, 0.18 deep, 0.1 tall); neon=True adds a glowing slot."""
    if neon:
        prof = [(yf + 0.18, top - 0.1), (yf, top - 0.1), (yf, top - 0.075), (yf + 0.035, top - 0.075),
                (yf + 0.035, top - 0.04), (yf, top - 0.04), (yf, top - 0.015), (yf + 0.015, top),
                (yf + 0.18, top)]
        ext(a, "Nosing", prof, x0, x1, "cin_gold")
        ext(a, "StepLight", [(yf + 0.045, top - 0.08), (yf + 0.02, top - 0.08), (yf + 0.02, top - 0.035),
                             (yf + 0.045, top - 0.035)], x0 + 0.05, x1 - 0.05, "cin_neon", collide=False)
    else:
        prof = [(yf + 0.18, top - 0.1), (yf, top - 0.1), (yf, top - 0.015), (yf + 0.015, top),
                (yf + 0.18, top)]
        ext(a, "Nosing", prof, x0, x1, "cin_gold")


def step_block(a, x0, x1, y0, y1, top, neon=False, nose=True):
    """Riser body + carpet tread (CleanFloor) + nosing, front edge at y0."""
    if top > 0.1 + 1e-6:
        box(a, "Body", (x0, y0, 0), (x1, y1, top - 0.1), "cin_riser")
    yc = y0 + 0.18 if nose else y0
    ext(a, "CleanFloor", [(y1, top - 0.1), (yc, top - 0.1), (yc, top), (y1, top)], x0, x1, "cin_carpet")
    if nose:
        nosing(a, x0, x1, y0, top, neon)


# ------------------------------------------------------------------ build
lib = Library("kit_cinema")
CAT = "ShellCinema"
PCD = "PreciseConvexDecomposition"

for tag, h, label in (("Lobby", H_LOBBY, "lobby"), ("Aud", H_AUD, "auditorium")):
    for L in (4, 8, 16):
        with lib.asset(f"CinemaBrickWall{tag}{L}", CAT, "Box",
                       notes=f"Exterior brick wall {L} long (centre-line to centre-line), {label} height {h}, 1.0 "
                             "thick. Pivot = wall line at the base; exterior (brick) = -Y, interior dark plaster = "
                             "+Y. Running bond on a 2 x 1 module anchored at the piece's -X end, 0.4 stone plinth "
                             f"then {round(h - PLINTH)} courses (lobby and auditorium courses line up). Pressure-wash "
                             f"surfaces: CinemaBrickWall{tag}{L}_CleanBrick (brick relief), _CleanMortar (joints) and "
                             "_CleanPlinth. Chain pieces at (L1 + L2) / 2.") as a:
            brick_wall(a, L, h)
    with lib.asset(f"CinemaBrickCorner{tag}", CAT, "Box",
                   notes=f"Outside corner pier, {label} height {h}: mortar column 0.96 square on the corner point "
                         "with dark brick quoins (alternating 2.0 / 1.0 long, 0.1 proud of the wall face) on the -Y "
                         "and +X faces and a stone plinth wrap. As built it is the right-hand corner of a wall facing "
                         "-Y (wall A runs to -X, wall B to +Y); rotate -90 deg about Z for the left-hand corner. "
                         "The bbox is not centred on the corner point: corner point = pivot + (+0.4, -0.4) in "
                         "Blender x / y (Roblox local X -0.4, Z -0.4). Walls run to the corner point. Quoins and "
                         "plinth are _CleanQuoin / _CleanPlinth (pressure wash).") as a:
        brick_corner(a, h)

with lib.asset("CinemaBrickWallBroken", CAT, PCD,
               notes=f"Auditorium back wall section {BROKEN_L} long x {H_AUD} tall x 1.0 with the jagged hole the work "
                     "van crashed through: stepped along the brick courses, ~20 wide at the floor (plinth broken "
                     "through too), narrowing over courses 12-16 to a top at 17.4 (~17.6 with the hanging bricks); "
                     "broken full-depth bricks (slanted ends) stick 0.6-1.8 into the hole on every course, interior "
                     "plaster broken back 0-0.9 from the edge. Hole centred on the piece. Exterior brick -Y. Build "
                     "the rest of the 80-long back wall with CinemaBrickWallAud16 / 8 (e.g. 16+16+16+8 + this 24). "
                     "Pressure wash: _CleanBrick, _CleanMortar, _CleanPlinth. PCD collision keeps the hole open. "
                     "Scatter CinemaLooseBrick around it.") as a:
    broken_wall(a)
with lib.asset("CinemaLooseBrick", CAT, "Hull",
               notes="Loose brick 1.86 x 1.0 x 0.92 (same brick as the walls), chamfered, one chipped corner. "
                     "For scattering by the broken back wall (rotate freely). Lean: under 60 tris.") as a:
    loose_brick(a)

for L in (8, 16):
    with lib.asset(f"CinemaDivWall{L}", CAT, "Box",
                   notes=f"Lobby / auditorium dividing wall {L} long x {H_AUD} tall x 1.0, painted black both "
                         "sides, dark metal base 0.5 tall on both faces (non-colliding). Pivot = wall line at the "
                         "base; bbox +-0.55 with the bases, so it stays centred on the wall line.") as a:
        div_wall(a, L, [])
with lib.asset("CinemaDivWallDoor12", CAT, PCD,
               notes=f"Dividing wall 12 long x {H_AUD} tall with a centred doorway: rough opening 8.4 x 8.6 lined "
                     "with a black metal jamb (clear 8.0 wide x 8.4 tall), gold casing on both faces and a black "
                     "metal lintel band (10 x 0.6) above; the wall above the opening is the 17-tall lintel. Doors, "
                     "if any, hang in the 8.0 clear opening at the wall line. PCD collision.") as a:
    div_wall(a, 12, [(-4.2, 4.2, -0.01, 8.6)])
    div_door_trim(a)

for nm, sw, what in (("CinemaCeilingLobby8", "cin_ceiling", "lobby, light plaster"),
                     ("CinemaCeilingAud8", "cin_wall_blk", "auditorium, matte black")):
    with lib.asset(nm, CAT, "Box",
                   notes=f"Ceiling tile 8 x 8 x 0.1 ({what}). Pivot = bottom = ceiling height (lobby 15.8, "
                         "auditorium 25.8 above the ground slab top in the old theater); keep its top 0.0-0.1 below "
                         "the roof slab so the faces never coincide. No bevel: tiles read as one ceiling.") as a:
        box(a, "Ceiling", (-4, -4, 0), (4, 4, 0.1), sw)
with lib.asset("CinemaRoofSlab8", CAT, "Box",
               notes="Flat roof deck tile 8 x 8, dark metal: 0.4 deck plus four trapezoid standing ribs 0.3 tall "
                     "running along Y every 2 studs (x = -3, -1, 1, 3), flush at the tile ends so they run on. "
                     "Pivot bottom; sits on the wall tops.") as a:
    box(a, "Deck", (-4, -4, 0), (4, 4, 0.4), "cin_roof")
    for x in (-3, -1, 1, 3):
        ext(a, "Rib", [(x - 0.3, 0.38), (x + 0.3, 0.38), (x + 0.12, 0.7), (x - 0.12, 0.7)], -4, 4, "cin_roof",
            axis="y")

with lib.asset("CinemaFloorMarble8", CAT, "Box",
               notes="Lobby marble floor panel 8 x 8 x 0.2: 4 x 4 polished 2 x 2 tiles in an art-deco checker "
                     "(cream / dark green-black) on fine grout (0.06 joints, chamfered tile edges). Chosen over "
                     "260 loose 3 x 2.9 tiles: one part per 64 sq studs, tiles on the 8 grid, the checker continues "
                     "across panels. Walkable tops _CleanFloor (cream) and _CleanFloorDark.") as a:
    marble_panel(a)
with lib.asset("CinemaMarbleTile", CAT, "Box",
               notes="Single loose marble tile 3 x 2.9 x 0.04 (old theater size), for patching / odd edges. "
                     "_CleanFloor.") as a:
    a.rbox("CleanFloor", (-1.5, -1.45, 0), (1.5, 1.45, 0.04), "cin_marble", bev=0.012, seg=1)
for n in (8, 4):
    with lib.asset(f"CinemaFloorCarpet{n}", CAT, "Box",
                   notes=f"Burgundy cinema carpet {n} x {n} x 0.2, slightly rounded edge. Whole tile = "
                         f"CinemaFloorCarpet{n}_CleanFloor (vacuum). Edge it with CinemaCarpetBorder8.") as a:
        a.rbox("CleanFloor", (-n / 2, -n / 2, 0), (n / 2, n / 2, 0.2), "cin_carpet", bev=0.03, seg=2)
with lib.asset("CinemaCarpetBorder8", CAT, "Box",
               notes="Gold metal carpet edge strip 8 long x 0.4 wide x 0.24 (0.04 above the carpet), rounded top, "
                     "runs along X; ends flush so strips tile end to end. Place it beside the carpet edge on the "
                     "slab (centre 0.2 outside the carpet edge). Corners: CinemaCarpetBorderCorner.") as a:
    ext(a, "Strip", [(-0.2, 0), (0.2, 0), (0.2, 0.19), (0.14, 0.235), (0.05, 0.245), (-0.05, 0.245),
                     (-0.14, 0.235), (-0.2, 0.19)], -4, 4, "cin_gold")
with lib.asset("CinemaCarpetBorderCorner", CAT, "Box",
               notes="0.4 x 0.4 gold corner block that fills the corner where two CinemaCarpetBorder8 runs meet.") as a:
    a.rbox("Block", (-0.2, -0.2, 0), (0.2, 0.2, 0.245), "cin_gold", bev=0.05, seg=2)

ROW_NOTE = ("Rows stack front (A, screen side, -Y) to back (H): each row is 3.8 deep and 0.7 higher than the row in "
            "front; tread tops above the wall base: " + ", ".join(f"{r} {row_top(k):.1f}" for k, r in
                                                                 enumerate(ROWS))
            + ". Row k sits 3.8 * k behind row A (pivot y). Each piece runs from the slab (z 0) up to its tread, so "
              "nothing floats. Across the 78-wide room: aisle 3 + 72 of rows (16 x 4 + 8) + aisle 3; the 68.7-long "
              "seat rows fit with 1.7 spare each side.")
for k, r in enumerate(ROWS):
    top = row_top(k)
    for W in (8, 16):
        with lib.asset(f"CinemaRiserRow{r}{W}", CAT, "Box",
                       notes=f"Stepped auditorium floor, row {r}, {W} wide x 3.8 deep, tread top {top:.1f}. "
                             + ("Row A is the flat front row: a 0.2 carpet slab, no riser. " if k == 0 else
                                "Black riser body, carpet tread with a gold nosing on the front (-Y) edge. ")
                             + f"Tread carpet = CinemaRiserRow{r}{W}_CleanFloor (vacuum). " + ROW_NOTE) as a:
            step_block(a, -W / 2, W / 2, -TREAD / 2, TREAD / 2, top, nose=k > 0)
    with lib.asset(f"CinemaAisleStep{r}", CAT, "Box",
                   notes=f"Side aisle beside row {r}, {AISLE} wide x 3.8 deep. "
                         + ("Flat carpet at 0.2 (row A level). " if k == 0 else
                            f"Two steps of 0.35 rise x 1.9 deep: front step top {top - RISE / 2:.2f}, back step top "
                            f"{top:.2f} (level with row {r}). Gold nosings with a thin amber neon slot. ")
                         + f"Treads = CinemaAisleStep{r}_CleanFloor (vacuum). Place on the same y as the row piece. "
                         + ROW_NOTE) as a:
        x0, x1 = -AISLE / 2, AISLE / 2
        if k == 0:
            step_block(a, x0, x1, -TREAD / 2, TREAD / 2, top, nose=False)
        else:
            step_block(a, x0, x1, -TREAD / 2, 0.0, top - RISE / 2, neon=True)
            step_block(a, x0, x1, 0.0, TREAD / 2, top, neon=True)

with lib.asset("CinemaStage8", CAT, "Box",
               notes="Stage section 8 wide x 14 deep x 3 tall (9 make the 72-wide stage). Black body, plank top: "
                     "boards along X 0.78 wide with staggered butt joints (flush at the tile ends, so boards run on "
                     "into the next section). Audience side = -Y. Plank top = CinemaStage8_CleanFloor (vacuum). "
                     "Front edge: CinemaStageLip8 with its pivot 0.2 in front of this piece's front face.") as a:
    box(a, "Body", (-4, -7, 0), (4, 7, 2.86), "cin_riser")
    box(a, "PlankBase", (-4, -7, 2.84), (4, 7, 2.9), "wood_dk")
    rows = round(14 / 0.8)
    w = 14 / rows
    g = 0.02
    joints = (-1.6, 2.4, -3.2, 0.8, 3.2, -0.8, 1.6, -2.4, 2.8, 0.0)
    for r in range(rows):
        ya, yb = -7 + r * w + g, -7 + (r + 1) * w - g
        prof = [(ya, 2.86), (yb, 2.86), (yb, 2.98), (yb - 0.02, 3.0), (ya + 0.02, 3.0), (ya, 2.98)]
        j = joints[r % len(joints)]
        ext(a, "CleanFloor", prof, -4, j - g, "cin_stage")
        ext(a, "CleanFloor", prof, j + g, 4, "cin_stage")
with lib.asset("CinemaStageLip8", CAT, "Box",
               notes="Gold stage lip 8 long x 0.4 deep x 3 tall (9 along the 72-wide stage front): art-deco reeded "
                     "face (three half-round reeds) and a rounded top nosing flush with the stage top (3.0). Back "
                     "face (+Y) against the stage front: place the pivot 0.2 in front (-Y) of the stage face.") as a:
    prof = [(0.2, 0.0), (-0.12, 0.0), (-0.15, 0.04), (-0.15, 0.7), (-0.18, 0.74), (-0.19, 0.8), (-0.18, 0.86),
            (-0.15, 0.9), (-0.15, 1.4), (-0.18, 1.44), (-0.19, 1.5), (-0.18, 1.56), (-0.15, 1.6), (-0.15, 2.1),
            (-0.18, 2.14), (-0.19, 2.2), (-0.18, 2.26), (-0.15, 2.3), (-0.15, 2.45), (-0.19, 2.52),
            (-0.2, 2.62), (-0.2, 2.9), (-0.18, 2.97), (-0.13, 3.0), (0.2, 3.0)]
    ext(a, "Lip", prof, -4, 4, "cin_gold")

with lib.asset("CinemaAcousticPanel", CAT, "Box", pivot="wall",
               notes="Auditorium acoustic wall panel 8 wide x 17 tall x 0.4: seven padded vertical fabric channels "
                     "(charcoal, pillowed cross-section) in a thin black metal frame, back plate on +Y. Wall-mounted "
                     "pivot (centre of the back face): hang on the wall face, bottom edge ~4 above the floor.") as a:
    box(a, "Back", (-4, 0.1, 0), (4, 0.2, 17), "blk_metal")
    for s in (-1, 1):
        a.rbox("Frame", (s * 4 - (0.15 if s > 0 else 0), -0.2, 0), (s * 4 + (0.15 if s < 0 else 0), 0.15, 17),
               "blk_metal", bev=0.03, seg=1)
    for z0 in (0, 16.82):
        a.rbox("Frame", (-3.86, -0.2, z0), (3.86, 0.15, z0 + 0.18), "blk_metal", bev=0.03, seg=1)
    n, xa0, xb0 = 7, -3.85, 3.85
    cw = (xb0 - xa0) / n
    for i in range(n):
        xa, xb = xa0 + i * cw, xa0 + (i + 1) * cw
        m = (xa + xb) / 2
        prof = [(xa, 0.12), (xb, 0.12), (xb, 0.0), (xb - 0.06 * cw, -0.09), (xb - 0.18 * cw, -0.145),
                (xb - 0.35 * cw, -0.17), (m, -0.18), (xa + 0.35 * cw, -0.17), (xa + 0.18 * cw, -0.145),
                (xa + 0.06 * cw, -0.09), (xa, 0.0)]
        ext(a, "Fabric", prof, 0.1, 16.9, "cin_fabric", axis="z")

with lib.asset("CinemaAisleLight8", CAT, "Box",
               notes="Aisle floor light strip 8 long x 0.3 wide x 0.08: brushed dark metal channel with a recessed "
                     "amber neon strip (the glow, non-colliding); ends flush so strips tile end to end along X. "
                     "Lies on the floor finish beside the aisle. No Roblox light (neon only).") as a:
    prof = [(-0.15, 0), (0.15, 0), (0.15, 0.06), (0.13, 0.08), (0.07, 0.08), (0.06, 0.05), (-0.06, 0.05),
            (-0.07, 0.08), (-0.13, 0.08), (-0.15, 0.06)]
    ext(a, "Channel", prof, -4, 4, "steel_dk")
    ext(a, "Glow", [(-0.062, 0.03), (0.062, 0.03), (0.062, 0.068), (-0.062, 0.068)], -4, 4, "cin_neon",
        collide=False)

lib.finish()
