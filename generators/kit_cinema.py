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

v2 single-screen theater (2026-12-14, ASSET_LIB.md section 13): lobby / back of house 18 tall, auditorium 42 tall,
stadium seating 11 deep x 1.6 rise, stage 10.5 deep, van hole through the screen wall. New assets only (the ones above
are unchanged):
  CinemaBrickWall18x4/8/16, CinemaBrickCorner18   18 tall: plinth, 17 courses, 0.6 stone coping
  CinemaBrickWall42x4/8/16, CinemaBrickCorner42   42 tall: plinth, 41 courses, coping; courses from 13.4 up use lean
                                                  bricks (face + bottom chamfer only, never seen from above)
  CinemaBrickWall42Door12 / CinemaBrickWall18Door8  9 x 9 / 4.5 x 9 door openings for the exit doors
  CinemaBrickWallBroken42 24 x 42                 van hole ~16-20 wide x 13.4 tall, broken bricks, bent rebar
  CinemaDivWall42x8/16, CinemaDivWall42Door12 (bare 9 x 9 opening), CinemaDivWall42Port8 (2.5 x 1.5 port, sill 4.0)
                                                  plaster both faces (_PaintFront / _PaintBack), rubber base
  CinemaRiser11{A-F}{8,16}, CinemaRiser11Walk8/16 11 deep, tread tops 1.8 .. 9.8 (1.6 per row over the 0.2 floor)
  CinemaAisleFlight11{A-F} 3 x 11                 four 2.75 x 0.4 steps per row, nosings, step lights
  CinemaAisleRail11                               brass handrail for one flight, chains 6 high
  CinemaStage10x8 8 x 10.5 x 3; CinemaStageBroken / CinemaStageBrokenMirror (smashed end at +X / -X, own lip)
  CinemaAudDoors9 9 x 9 unit                      walnut frame, padded leaves (moving: LeafL*/LeafR*, CleanGlassL/R)
  CinemaExitDoor 4.5 x 9, CinemaExitDoors9 9 x 9  painted steel, panic bars, closers (moving: Leaf* / LeafL*/LeafR*)
  CinemaProjectionPort 2.5 x 1.5 unit             wall pivot, glass _CleanGlass, fire shutter on the booth side
Budgets: 42 walls <= 2,200, broken wall 3,900, auditorium doors 3,900, exit doors <= 2,000.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Asset, Library, bbox  # noqa: E402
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
    # v2 single-screen theater pieces
    "cin_door_pad": ("5E1A24", 0.6, 0.0, "SmoothPlastic", 0),     # padded vinyl on the auditorium doors
    "cin_rebar": ("6B4636", 0.7, 0.3, "SmoothPlastic", 0),        # rusty rebar in the broken block core
    "cin_exit_paint": ("5A646C", 0.45, 0.1, "SmoothPlastic", 0),  # painted steel exit doors and frames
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


def carpet_tile(a, n, h=0.2):
    """Seamless n x n carpet slab (bug #56). The old rbox(bev=0.03, seg=2) rounded the top edge with 22.5-degree
    steps, under the 35-degree sharp angle, so the single 8 x 8 top quad shared smoothed corner normals with the bevel
    and shaded as a gradient across the whole tile: a seam at every tile join. Now the top is one flat face with
    sharp 90-degree edges (flush with its neighbours, no groove), only the 4 vertical corners are rounded."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(n, n, h), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    vert = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6]
    bmesh.ops.bevel(bm, geom=vert, offset=0.03, offset_type="OFFSET", segments=2, profile=0.5, affect="EDGES")
    a._finish("CleanFloor", bm, "cin_carpet")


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
                   notes=f"Burgundy cinema carpet {n} x {n} x 0.2: one flat matte top with square top edges, so tiles laid "
                         f"side by side read as one seamless carpet (rounded vertical corners only). Whole tile = "
                         f"CinemaFloorCarpet{n}_CleanFloor (vacuum). Edge it with CinemaCarpetBorder8.") as a:
        carpet_tile(a, n)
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


# ================================================================== v2 single-screen theater (2026-12-14)
COPE = 0.6                       # stone coping band on top of the 18 / 42 walls (0.6 to the top)
H18, H42 = 18.0, 42.0


LITE_Z = 13.4                    # courses from here up (out of reach, seen from below): lean bricks


def relief_brick_lite(bm, xa, xb, za, zb, yb, yf, open_l, open_r):
    """relief_brick for high courses: only the face and the bottom chamfer (seen from below); no top or end faces,
    which are never seen from the floor and cost 40% of the tris."""
    il = 0 if open_l else INS
    ir = 0 if open_r else INS
    c = Vector(((xa + xb) / 2, (yb + yf) / 2, (za + zb) / 2))
    b0, b1 = bm.verts.new((xa, yb, za)), bm.verts.new((xb, yb, za))
    f = [bm.verts.new(p) for p in ((xa + il, yf, za + INS), (xb - ir, yf, za + INS), (xb - ir, yf, zb - INS),
                                   (xa + il, yf, zb - INS))]
    oface(bm, f, (0, -1, 0))
    oface(bm, [b0, b1, f[1], f[0]], sum((v.co for v in (b0, b1, f[1], f[0])), Vector()) / 4 - c)


def n_courses(h):
    return int(round(h - PLINTH - COPE))


def relief_course_holes(bm, c, x0, x1, holes=(), keep_iv=None):
    """Course c on piece x0..x1 with openings cut out. A brick crossing an opening edge is cut there with an open
    end (the door / port casing laps over the cut); inside an opening, bricks overlapping it in z are dropped.
    keep_iv = (ia, ib) keeps only cells inside that interval (broken wall). Courses from LITE_Z up are lean."""
    z0 = PLINTH + c * BZ
    za, zb = z0 + JZ / 2, z0 + BZ - JZ / 2
    hs = [h for h in holes if za < h[3] and zb > h[2]]
    brick = relief_brick_lite if z0 >= LITE_Z - 1e-6 else relief_brick
    for xa, xb, jl, jr in course_cells(c, x0, x1):
        if keep_iv and (xa < keep_iv[0] - 1e-6 or xb > keep_iv[1] + 1e-6):
            continue
        open_l = abs(xa - x0) < 1e-6 and not jl
        open_r = abs(xb - x1) < 1e-6 and not jr
        ba = xa if open_l else xa + JX / 2
        bb = xb if open_r else xb - JX / 2
        yf = Y_FACE + (0.015 if h01(c, int(round(xa * 2))) < 0.11 else 0.0)
        segs = [(ba, bb, open_l, open_r)]
        for hx0, hx1, _, _ in hs:
            ns = []
            for sa, sb, ol, orr in segs:
                if sb <= hx0 or sa >= hx1:
                    ns.append((sa, sb, ol, orr))
                    continue
                if sa < hx0:
                    ns.append((sa, hx0, ol, True))
                if sb > hx1:
                    ns.append((hx1, sb, True, orr))
            segs = ns
        for sa, sb, ol, orr in segs:
            if sb - sa > 0.05:
                brick(bm, sa, sb, za, zb, Y_MORT, yf, ol, orr)


def coping(a, x0, x1, zc, h):
    """Stone coping band from the last bed joint to the wall top, 0.06 proud of the brick with a drip chamfer."""
    ext(a, "Coping", [(-0.40, zc), (-0.52, zc), (-0.56, zc + 0.05), (-0.56, h - 0.04), (-0.53, h), (-0.40, h)],
        x0, x1, "cin_plinth")


def brick_wall_v2(a, L, h, holes=()):
    """Brick wall of any height: plinth, whole courses on the same grid as the 15.4 / 25.4 walls, then the coping.
    holes = (x0, x1, z0, z1) openings (z0 -0.01 for doors), filled by a door / window unit."""
    x0, x1 = -L / 2, L / 2
    n = n_courses(h)
    zc = PLINTH + n
    for xa, xb, za, zb in rects_minus(x0, x1, 0, h, holes):
        box(a, "Core", (xa, CORE_Y[0], za), (xb, CORE_Y[1], zb), "cin_core")
        box(a, "Plaster", (xa, CORE_Y[1], za), (xb, 0.5, zb), "cin_plaster_dk")
    for xa, xb, za, zb in rects_minus(x0, x1, PLINTH, zc + 0.02, holes):
        box(a, "CleanMortar", (xa, Y_MORT, za), (xb, -0.40, zb), "mortar")
    for xa, xb, za, zb in rects_minus(x0, x1, 0, PLINTH, holes):
        plinth(a, xa, xb)
    bm = bmesh.new()
    for c in range(n):
        relief_course_holes(bm, c, x0, x1, holes)
    a._finish("CleanBrick", bm, "brick", recalc=False)
    coping(a, x0, x1, zc, h)


def qbox(a, lo, hi):
    """Quoin: chamfered within reach, a plain box from LITE_Z up (out of reach, a third of the tris)."""
    if lo[2] >= LITE_Z:
        box(a, "CleanQuoin", lo, hi, "cin_brick_dk")
    else:
        a.rbox("CleanQuoin", lo, hi, "cin_brick_dk", bev=0.03, seg=1)


def rebar(a, pts, r=0.045):
    """Bent bar as straight runs with kinks (how rebar bends), each run overrunning the kink by r so the corners
    close."""
    n = len(pts) - 1
    for i in range(n):
        p, q = Vector(pts[i]), Vector(pts[i + 1])
        d = (q - p).normalized() * r
        a.tube("Rebar", p - d if i > 0 else p, q + d if i < n - 1 else q, r, r, "cin_rebar", seg=6)


def brick_corner_v2(a, h):
    """As brick_corner (same footprint and corner point), any height, coping wrapped round the top."""
    n = n_courses(h)
    zc = PLINTH + n
    box(a, "Column", (-0.48, -0.48, 0), (0.48, 0.48, h), "mortar")
    for nm, lo, hi in (("CleanPlinth", (-1.4, -0.6, 0), (0.6, -0.3, PLINTH)),
                       ("CleanPlinth", (0.3, -0.6, 0), (0.6, 1.4, PLINTH))):
        a.rbox(nm, lo, hi, "cin_plinth", bev=0.03, seg=1)
    for c in range(n):
        za, zb = PLINTH + c + JZ / 2, PLINTH + c + BZ - JZ / 2
        lx, ly = (1.4, 0.4) if c % 2 == 0 else (0.4, 1.4)
        qbox(a, (-lx, -0.6, za), (0.6, -0.3, zb))
        qbox(a, (0.3, -0.6, za), (0.6, ly, zb))
    a.rbox("Coping", (-1.4, -0.6, zc), (0.6, -0.3, h), "cin_plinth", bev=0.03, seg=1)
    a.rbox("Coping", (0.3, -0.32, zc), (0.6, 1.4, h), "cin_plinth", bev=0.03, seg=1)


# van hole in the 42 screen wall, per course (left joint, right joint): ~16-20 wide at the floor, top at 13.4
HOLE42 = [(-10, 10), (-9, 9), (-10, 8), (-9, 9), (-8, 10), (-9, 9), (-10, 8), (-9, 7), (-8, 8), (-7, 7), (-6, 6),
          (-5, 3), (-2, 2)]


def broken_wall_v2(a, L, h, hole_tab):
    """As broken_wall (stepped hole along the courses, broken full-depth bricks, plaster broken back), any height,
    with the coping on top and rusty rebar bent inward (+Y) out of the block core at the hole edges."""
    x0, x1 = -L / 2, L / 2
    n = n_courses(h)
    zc = PLINTH + n
    bm = bmesh.new()
    for c in range(n):
        z0 = PLINTH + c
        za, zb = z0 + JZ / 2, z0 + BZ - JZ / 2
        if c < len(hole_tab):
            hl, hr = hole_tab[c]
            pr_l = (0.0, 0.3, 0.6, 0.9)[int(h01(c, 1) * 4)]
            pr_r = (0.0, 0.3, 0.6, 0.9)[int(h01(c, 2) * 4)]
            for ia, ib, brk_at, d in ((x0, hl, hl, 1), (hr, x1, hr, -1)):
                if ib - ia > 1e-6:
                    relief_course_holes(bm, c, x0, x1, keep_iv=(ia, ib))
                    box(a, "Core", (ia - (0.12 if d < 0 else 0), CORE_Y[0], z0),
                        (ib + (0.12 if d > 0 else 0), CORE_Y[1], z0 + 1), "cin_core")
                    box(a, "CleanMortar", (ia, Y_MORT, z0), (ib, -0.40, z0 + 1), "mortar")
                    pa, pb = (ia, ib - pr_l) if d > 0 else (ia + pr_r, ib)
                    if pb - pa > 0.05:
                        box(a, "Plaster", (pa, CORE_Y[1], z0), (pb, 0.5, z0 + 1), "cin_plaster_dk")
                broken_brick(a, brk_at, d, za, zb, c * 10 + (1 if d > 0 else 2) + 500)
            if c == 0:
                plinth(a, x0, hl)
                plinth(a, hr, x1)
                box(a, "Core", (x0, CORE_Y[0], 0), (hl, CORE_Y[1], PLINTH), "cin_core")
                box(a, "Core", (hr, CORE_Y[0], 0), (x1, CORE_Y[1], PLINTH), "cin_core")
                box(a, "Plaster", (x0, CORE_Y[1], 0), (hl, 0.5, PLINTH), "cin_plaster_dk")
                box(a, "Plaster", (hr, CORE_Y[1], 0), (x1, 0.5, PLINTH), "cin_plaster_dk")
        else:
            relief_course_holes(bm, c, x0, x1)
    top = PLINTH + len(hole_tab)
    box(a, "Core", (x0, CORE_Y[0], top), (x1, CORE_Y[1], h), "cin_core")
    box(a, "CleanMortar", (x0, Y_MORT, top), (x1, -0.40, zc + 0.02), "mortar")
    box(a, "Plaster", (x0, CORE_Y[1], top), (x1, 0.5, h), "cin_plaster_dk")
    a._finish("CleanBrick", bm, "brick", recalc=False)
    coping(a, x0, x1, zc, h)
    # rebar: horizontal bars out of the side edges, two hanging from the head; start 0.5 inside the core
    for c, d in ((1, 1), (3, -1), (6, -1), (8, 1), (10, 1)):
        xe = hole_tab[c][0] if d > 0 else hole_tab[c][1]
        zm = PLINTH + c + 0.5
        k = 0.6 + 0.5 * h01(c, 9)
        rebar(a, [(xe - d * 0.5, 0.02, zm), (xe + d * 0.3, 0.02, zm - 0.03),
                          (xe + d * (0.3 + 0.5 * k), 0.25 + 0.2 * k, zm - 0.2),
                          (xe + d * (0.4 + 0.9 * k), 0.5 + 0.5 * k, zm - 0.55 * k)])
    for x, k in ((-1.1, 1.0), (0.9, 0.7)):
        rebar(a, [(x, 0.02, top + 0.5), (x, 0.02, top - 0.3), (x + 0.1 * k, 0.3, top - 0.8 * k),
                          (x + 0.25 * k, 0.6 + 0.4 * k, top - 1.3 * k)])


def div_wall_v2(a, L, holes, h=H42):
    """Dividing wall 1.0 thick, plaster both faces (kept _PaintFront / _PaintBack so each room can be recoloured),
    dark rubber base 0.5 both sides stopping 0.35 short of each opening (the unit's casing covers that)."""
    x0, x1 = -L / 2, L / 2
    for xa, xb, za, zb in rects_minus(x0, x1, 0, h, holes):
        box(a, "Core", (xa, -0.46, za), (xb, 0.46, zb), "cin_core")
        box(a, "PaintFront", (xa, -0.5, za), (xb, -0.46, zb), "plaster", keep=True)
        box(a, "PaintBack", (xa, 0.46, za), (xb, 0.5, zb), "plaster", keep=True)
    base_holes = [(hx0 - 0.35, hx1 + 0.35, hz0, hz1) for hx0, hx1, hz0, hz1 in holes]
    for xa, xb, za, zb in rects_minus(x0, x1, 0, 0.5, base_holes):
        for s in (-1, 1):
            prof = [(0.48, 0.0), (0.55, 0.0), (0.55, 0.46), (0.52, 0.5), (0.48, 0.5)]
            ext(a, "Base", [(s * y, z) for y, z in prof], xa, xb, "rubber", collide=False)


# ------------------------------------------------------------------ stadium risers (11 tread, 1.6 rise)
TREAD11, RISE11, STEP11 = 11.0, 1.6, 0.4
ROWS11 = "ABCDEF"


def row11_top(k):
    """Tread top of row k (0 = A) above the wall base: 1.6 per row above the 0.2 carpet floor (1.8 .. 9.8)."""
    return FIN + RISE11 * (k + 1)


def step_light(a, x, y0, top):
    """Small step light on a riser face (front at y0): dark housing, brass hood, amber lens (non-colliding)."""
    a.rbox("StepLight", (x - 0.28, y0 - 0.05, top - 0.33), (x + 0.28, y0 + 0.02, top - 0.16), "blk_metal",
           bev=0.02, seg=1)
    a.rbox("StepLight", (x - 0.3, y0 - 0.1, top - 0.18), (x + 0.3, y0 + 0.02, top - 0.14), "cin_gold", bev=0.015,
           seg=1)
    ext(a, "StepGlow", [(y0 - 0.065, top - 0.3), (y0 - 0.04, top - 0.3), (y0 - 0.04, top - 0.19),
                        (y0 - 0.065, top - 0.19)], x - 0.22, x + 0.22, "cin_neon", collide=False)


def aisle_flight(a, k, w=3.0):
    base = FIN + RISE11 * k
    for i in range(4):
        y0 = -TREAD11 / 2 + 2.75 * i
        top = base + STEP11 * (i + 1)
        step_block(a, -w / 2, w / 2, y0, y0 + 2.75, top)
        step_light(a, 0.0, y0, top)


RAIL_H = 3.0          # handrail centre above the nosing line


def rail_z(y):
    return STEP11 + (y + TREAD11 / 2) * RISE11 / TREAD11 + RAIL_H


def aisle_rail(a):
    """One flight's handrail: brass rail 11 long rising 1.6, two posts (every other tread) cored 0.4 into the
    treads with floor flanges. z 0 = the flight's base level (row in front), tread i top = 0.4 (i + 1)."""
    y0, y1 = -TREAD11 / 2, TREAD11 / 2
    a.tube("Rail", (0, y0, rail_z(y0)), (0, y1, rail_z(y1)), 0.085, 0.085, "cin_gold", seg=14)
    for i in (0, 2):
        y = y0 + 2.75 * (i + 0.5)
        tz = STEP11 * (i + 1)
        a.tube("Post", (0, y, tz - 0.4), (0, y, rail_z(y) - 0.02), 0.06, 0.06, "cin_gold", seg=12)
        a.lathe("Flange", [(0, 0), (0.17, 0), (0.17, 0.02), (0.12, 0.05), (0.07, 0.07), (0, 0.07)], "cin_gold",
                seg=14, loc=(0, y, tz - 0.01))
        a.lathe("Collar", [(0, 0), (0.08, 0), (0.08, 0.12), (0, 0.12)], "cin_gold", seg=12,
                loc=(0, y, rail_z(y) - 0.2))




def hull2(a, role, pts, swatch, collide=True):
    """hull() with the interior / unused verts de-duplicated (convex_hull can list a vert in both)."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    res = bmesh.ops.convex_hull(bm, input=vs)
    dead = {g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)}
    bmesh.ops.delete(bm, geom=list(dead), context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=0.01, verts=bm.verts[:], edges=bm.edges[:])
    return a._finish(role, bm, swatch, collide=collide, sharp=12)
# ------------------------------------------------------------------ stage 10.5 deep + broken end
STAGE_JOINTS = (-1.6, 2.4, -3.2, 0.8, 3.2, -0.8, 1.6, -2.4, 2.8, 0.0)       # same as CinemaStage8
LIP_PROF = [(0.2, 0.0), (-0.12, 0.0), (-0.15, 0.04), (-0.15, 0.7), (-0.18, 0.74), (-0.19, 0.8), (-0.18, 0.86),
            (-0.15, 0.9), (-0.15, 1.4), (-0.18, 1.44), (-0.19, 1.5), (-0.18, 1.56), (-0.15, 1.6), (-0.15, 2.1),
            (-0.18, 2.14), (-0.19, 2.2), (-0.18, 2.26), (-0.15, 2.3), (-0.15, 2.45), (-0.19, 2.52),
            (-0.2, 2.62), (-0.2, 2.9), (-0.18, 2.97), (-0.13, 3.0), (0.2, 3.0)]      # = CinemaStageLip8


def plank_prof(ya, yb):
    return [(ya, 2.86), (yb, 2.86), (yb, 2.98), (yb - 0.02, 3.0), (ya + 0.02, 3.0), (ya, 2.98)]


def stage_deck(a, D):
    y0, y1 = -D / 2, D / 2
    box(a, "Body", (-4, y0, 0), (4, y1, 2.86), "cin_riser")
    box(a, "PlankBase", (-4, y0, 2.84), (4, y1, 2.9), "wood_dk")
    rows = round(D / 0.8)
    w, g = D / rows, 0.02
    for r in range(rows):
        prof = plank_prof(y0 + r * w + g, y0 + (r + 1) * w - g)
        j = STAGE_JOINTS[r % len(STAGE_JOINTS)]
        ext(a, "CleanFloor", prof, -4, j - g, "cin_stage")
        ext(a, "CleanFloor", prof, j + g, 4, "cin_stage")


PLANK_ENDS = (2.6, 1.3, 3.2, 2.1, 0.9, 3.0, 1.8, 2.8, 3.1, 1.5, 2.3, 3.2, 2.0)


def stage_broken(a, side):
    """Stage section 8 x 10.5 x 3 with its lip; the +X end (side -1: the -X end) smashed by the van: body cut back to
    x 0.4, exposed joists and posts (one joist snapped, half of it on the floor), planks broken off at different
    lengths with splintered tips, two planks fallen into the gap, front / back skirts and the lip torn."""
    D = 10.5
    y0, y1 = -D / 2, D / 2
    xb = 0.4
    box(a, "Body", (-4, y0, 0), (xb, y1, 2.86), "cin_riser")
    box(a, "PlankBase", (-4, y0, 2.84), (xb, y1, 2.9), "wood_dk")
    a.rbox("Frame", (xb - 0.1, y0 + 0.12, 2.3), (xb + 0.2, y1 - 0.12, 2.88), "wood_dk", bev=0.03)
    a.rbox("Frame", (1.6, y0 + 0.12, 2.3), (1.9, y1 - 0.12, 2.88), "wood_dk", bev=0.03)
    for y in (y0 + 0.2, -0.15, y1 - 0.5):
        a.rbox("Frame", (1.6, y, 0), (1.9, y + 0.3, 2.32), "wood_dk", bev=0.03)
    for y in (y0 + 0.2, y1 - 0.5):
        a.rbox("Frame", (2.9, y, 0), (3.2, y + 0.3, 2.32), "wood_dk", bev=0.03)
    # snapped joist: front half still on its post with the broken end sagging, back half fallen onto the floor
    hull2(a, "Frame", [(x, y, z) for x in (2.9, 3.2) for y, z in ((y0 + 0.12, 2.3), (y0 + 0.12, 2.86), (-1.4, 1.1),
                                                                  (-1.2, 1.62))] + [(3.05, -0.85, 1.25)], "wood_dk")
    hull2(a, "Frame", [(x, y, z) for x in (2.9, 3.2) for y, z in ((y1 - 0.12, 2.3), (y1 - 0.12, 2.86), (0.95, 0.0),
                                                                  (0.7, 0.5))] + [(3.05, 0.45, 0.12)], "wood_dk")
    # planks: full length to a broken end, then a splintered wedge
    rows = round(D / 0.8)
    w, g = D / rows, 0.02
    for r in range(rows):
        ya, yb = y0 + r * w + g, y0 + (r + 1) * w - g
        prof = plank_prof(ya, yb)
        e = PLANK_ENDS[r]
        # slanted break with a long sliver along one edge, a shorter one beside it, some tips drooping
        t1 = 0.35 + 0.45 * h01(r, 3)
        t2 = 0.15 + 0.25 * h01(r, 4)
        eb = e - 0.1 - 0.3 * h01(r, 5)
        dz = -0.07 if h01(r, 6) < 0.4 else 0.0
        s, o = ((ya + 0.03, 1) if h01(r, 7) < 0.5 else (yb - 0.03, -1))
        j = STAGE_JOINTS[r % len(STAGE_JOINTS)]
        if j < min(eb - 0.6, 1.5):          # a butt joint only where the outer piece still crosses a joist
            ext(a, "CleanFloor", prof, -4, j - g, "cin_stage")
            ext(a, "CleanFloor", prof, j + g, eb, "cin_stage")
        else:
            ext(a, "CleanFloor", prof, -4, eb, "cin_stage")
        pts = [(eb - 0.02, y, z) for y in (ya, yb) for z in (2.86, 2.98)]
        pts += [(e, s - o * 0.03, z) for z in (2.86, 2.98)]
        pts += [(e + t1, s, 2.89 + dz), (e + t1, s + o * 0.04, 2.96 + dz), (e + t2, s + o * 0.2, 2.9 + dz * 0.5),
                (e + t2 * 0.8, s + o * 0.24, 2.97 + dz * 0.5)]
        hull2(a, "CleanFloor", pts, "cin_stage")
    # two planks fallen into the gap: top end in the intact joist, bottom end on the floor
    for yc, xbot in ((y0 + 2.6, 3.9), (1.4, 3.6)):
        xt, zt = 1.75, 2.62
        dx, dz = xbot - xt, -zt
        L = math.hypot(dx, dz)
        ang = math.atan2(-dz, dx)
        ob = a.rbox("Fallen", ((xt + xbot) / 2 - L / 2, yc - 0.37, zt / 2 - 0.06),
                    ((xt + xbot) / 2 + L / 2, yc + 0.37, zt / 2 + 0.06), "cin_stage", bev=0.02, rot=(0, ang, 0))
        mw = ob.matrix_basis
        ob.location.z -= min((mw @ v.co).z for v in ob.data.vertices)
    # torn black skirts (front and back) and the lip broken off past the body
    for ya_, yb_, shard in ((y0, y0 + 0.1, [(0.3, 0.0), (1.5, 0.0), (1.3, 0.9), (0.95, 1.6), (0.75, 2.3),
                                              (0.3, 2.86)]),
                            (y1 - 0.1, y1, [(0.3, 0.0), (0.9, 0.0), (1.2, 0.7), (0.8, 1.9), (0.3, 2.86)])):
        hull2(a, "Skirt", [(x, y, z) for x, z in shard for y in (ya_, yb_)], "cin_riser")
    ext(a, "Lip", [(y0 - 0.2 + py, pz) for py, pz in LIP_PROF], -4, 0.2, "cin_gold")
    hull2(a, "Lip", [(0.15, y0 - 0.39, 0.0), (0.15, y0, 0.0), (0.15, y0 - 0.39, 2.3), (0.15, y0, 2.5),
                    (1.05, y0 - 0.36, 0.0), (1.05, y0, 0.0), (0.8, y0 - 0.3, 1.2), (0.7, y0, 1.6)], "cin_gold")
    if side < 0:
        mir = Matrix.Scale(-1, 4, (1, 0, 0))
        for ob in a.parts:
            ob.data.transform(ob.matrix_basis)
            ob.matrix_basis = Matrix.Identity(4)
            ob.data.transform(mir)
            ob.data.flip_normals()


# ------------------------------------------------------------------ doors and port
def door_casings(a, jx, ow, oh, zt, sw, lap=0.35, deco=False):
    """Frame faces on both wall faces: jamb casings full height, head casing between them (butt joints, no
    overlapping faces); deco adds an outer step and a thin gold bead (auditorium doors)."""
    for s in (-1, 1):
        ya, yb = sorted((s * 0.49, s * 0.56))
        for sx in (-1, 1):
            xa, xb = sorted((sx * jx, sx * (ow + lap)))
            a.rbox("Casing", (xa, ya, 0), (xb, yb, oh + lap), sw, bev=0.025)
            if deco:
                xa, xb = sorted((sx * (ow + 0.12), sx * (ow + lap)))
                yc, yd = sorted((s * 0.55, s * 0.6))
                a.rbox("Casing", (xa, yc, 0), (xb, yd, oh + lap), sw, bev=0.02)
                xa, xb = sorted((sx * (jx + 0.08), sx * (jx + 0.12)))
                ye, yf = sorted((s * 0.555, s * 0.575))
                a.rbox("Bead", (xa, ye, 0), (xb, yf, zt + 0.12), "cin_gold", bev=0.008)
        a.rbox("Casing", (-jx, ya, zt), (jx, yb, oh + lap), sw, bev=0.025)
        if deco:
            yc, yd = sorted((s * 0.55, s * 0.6))
            a.rbox("Casing", (-ow - 0.12, yc, oh + 0.12), (ow + 0.12, yd, oh + lap), sw, bev=0.02)
            ye, yf = sorted((s * 0.555, s * 0.575))
            a.rbox("Bead", (-jx - 0.08, ye, zt + 0.08), (jx + 0.08, yf, zt + 0.12), "cin_gold", bev=0.008)


def door_frame(a, ow, oh, fw, sw, stop_y, deco=False):
    jx, zt = ow - fw, oh - fw
    a.rbox("Frame", (-ow, -0.52, 0), (-jx, 0.52, oh), sw, bev=0.02)
    a.rbox("Frame", (jx, -0.52, 0), (ow, 0.52, oh), sw, bev=0.02)
    a.rbox("Frame", (-jx - 0.02, -0.52, zt), (jx + 0.02, 0.52, oh), sw, bev=0.02)
    door_casings(a, jx, ow, oh, zt, sw, deco=deco)
    s0, s1 = stop_y
    box(a, "Stop", (-jx - 0.01, s0, 0), (-jx + 0.07, s1, zt + 0.01), sw)
    box(a, "Stop", (jx - 0.07, s0, 0), (jx + 0.01, s1, zt + 0.01), sw)
    box(a, "Stop", (-jx, s0, zt - 0.07), (jx, s1, zt + 0.01), sw)
    return jx, zt


def slab_hole(a, role, outer, hole, y0, y1, sw, bev=0.025, keep=False, bev_y=None):
    """Slab (x0, x1, z0, z1) with a rectangular through-hole, every hard edge chamfered, one mesh (no seams across
    the faces). Same as kit_office.ring_slab (not imported: importing a generator runs its build)."""
    bm = bmesh.new()
    x0, x1, z0, z1 = outer
    hx0, hx1, hz0, hz1 = hole
    O = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    I = [(hx0, hz0), (hx1, hz0), (hx1, hz1), (hx0, hz1)]
    Fo = [bm.verts.new((x, y0, z)) for x, z in O]
    Bo = [bm.verts.new((x, y1, z)) for x, z in O]
    Fi = [bm.verts.new((x, y0, z)) for x, z in I]
    Bi = [bm.verts.new((x, y1, z)) for x, z in I]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((Fo[i], Fo[j], Fi[j], Fi[i]))
        bm.faces.new((Bo[i], Bi[i], Bi[j], Bo[j]))
        bm.faces.new((Fo[i], Bo[i], Bo[j], Fo[j]))
        bm.faces.new((Fi[i], Fi[j], Bi[j], Bi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5 and
             (bev_y is None or all(abs(v.co.y - bev_y) < 1e-6 for v in e.verts))]
    bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                    affect="EDGES", clamp_overlap=True)
    return a._finish(role, bm, sw, keep=keep)


def hinges(a, x, y, zs, sw):
    for z in zs:
        a.tube("Hinge", (x, y, z), (x, y, z + 0.5), 0.055, 0.055, sw, seg=8)


def aud_leaf(a, S, xa, xb, hinge_left, z0, z1, astragal=False):
    """Walnut stile-and-rail leaf (0.18 thick, faces y -0.46 / -0.28), padded burgundy panels on both faces in
    brass beads, vision lite, brass kick plates both faces, push bar on +Y, vertical pull on -Y."""
    ya, yb = -0.46, -0.28
    lf, pad, br, gl = f"Leaf{S}", f"Leaf{S}Pad", f"Leaf{S}Brass", f"CleanGlass{S}"
    xm = (xa + xb) / 2
    hole = (xm - 0.4, xm + 0.4, 4.45, 5.85)
    slab_hole(a, lf, (xa, xb, z0, z1), hole, ya, yb, "walnut", bev=0.03, keep=True)
    if astragal:
        a.rbox(lf, (xa - 0.11, ya - 0.05, z0), (xa + 0.11, ya + 0.005, z1), "walnut", bev=0.02, keep=True)
    hx0, hx1, hz0, hz1 = hole
    a.rbox(gl, (hx0 - 0.02, -0.39, hz0 - 0.02), (hx1 + 0.02, -0.35, hz1 + 0.02), "glass", bev=0.005)
    px0, px1 = xa + 0.42, xb - 0.42
    for s, yface in ((-1, ya), (1, yb)):
        # glazing bead ring, holding the glass edge
        y2, y3 = sorted((yface - s * 0.01, yface + s * 0.035))
        slab_hole(a, br, (hx0 - 0.08, hx1 + 0.08, hz0 - 0.08, hz1 + 0.08), (hx0 + 0.01, hx1 - 0.01, hz0 + 0.01,
                  hz1 - 0.01), y2, y3, "cin_gold", bev=0.012, keep=True, bev_y=yface + s * 0.035)
        # padded panels in a brass bead ring
        for pz0, pz1 in ((1.15, 3.25), (6.2, 8.25)):
            y4, y5 = sorted((yface - s * 0.02, yface + s * 0.1))
            a.rbox(pad, (px0, y4, pz0), (px1, y5, pz1), "cin_door_pad", bev=0.05, seg=1, cuts=1,
                   bulge=(0, 0.7, 0), keep=True)
            y6, y7 = sorted((yface - s * 0.01, yface + s * 0.05))
            slab_hole(a, br, (px0 - 0.07, px1 + 0.07, pz0 - 0.07, pz1 + 0.07), (px0 + 0.005, px1 - 0.005,
                      pz0 + 0.005, pz1 - 0.005), y6, y7, "cin_gold", bev=0.012, keep=True,
                      bev_y=yface + s * 0.05)
        # kick plate
        y8, y9 = sorted((yface - s * 0.005, yface + s * 0.02))
        a.rbox(br, (xa + 0.06, y8, z0 + 0.04), (xb - 0.06, y9, 0.95), "cin_gold", bev=0.008, keep=True)
    # push bar (+Y, auditorium side) on two standoffs
    zb, yb2 = 3.7, yb + 0.26
    a.tube(br, (xa + 0.45, yb2, zb), (xb - 0.45, yb2, zb), 0.055, 0.055, "cin_gold", seg=10, cap_round=0.8, keep=True)
    for x in (xa + 0.6, xb - 0.6):
        a.tube(br, (x, yb - 0.02, zb), (x, yb2, zb), 0.04, 0.04, "cin_gold", seg=10, keep=True)
    # vertical pull (-Y) near the latch edge
    xl = xb - 0.32 if hinge_left else xa + 0.32
    yp = ya - 0.22
    a.tube(br, (xl, yp, 3.0), (xl, yp, 4.7), 0.05, 0.05, "cin_gold", seg=10, cap_round=0.8, keep=True)
    for z in (3.2, 4.5):
        a.tube(br, (xl, ya + 0.02, z), (xl, yp, z), 0.035, 0.035, "cin_gold", seg=10, keep=True)


def exit_leaf(a, S, xa, xb, hinge_left, z0, z1, zt, astragal=False, guard=False):
    """Flush painted steel leaf (0.22 thick, faces y -0.46 / -0.24): panic bar and parallel-arm closer on the push
    side (+Y), astragal or latch guard on the outside (-Y)."""
    ya, yb = -0.46, -0.24
    lf, bar, dk = f"Leaf{S}", f"Leaf{S}Bar", f"Leaf{S}Dark"
    a.rbox(lf, (xa, ya, z0), (xb, yb, z1), "cin_exit_paint", bev=0.03, keep=True)
    d = 1 if hinge_left else -1
    xh = xa if hinge_left else xb
    W = xb - xa

    def X(u, v):
        return tuple(sorted((xh + d * u, xh + d * v)))

    zb = 3.5
    xs = X(0.15, 0.45)
    a.rbox(bar, (xs[0], yb - 0.01, zb - 0.3), (xs[1], yb + 0.24, zb + 0.3), "steel", bev=0.04, seg=2, keep=True)
    xs = X(W - 1.15, W - 0.1)
    a.rbox(bar, (xs[0], yb - 0.01, zb - 0.36), (xs[1], yb + 0.26, zb + 0.38), "steel", bev=0.05, seg=2, keep=True)
    xs = X(0.4, W - 1.1)
    a.rbox(bar, (xs[0], yb + 0.12, zb - 0.14), (xs[1], yb + 0.3, zb + 0.14), "steel", bev=0.06, seg=2, keep=True)
    xs = X(0.42, W - 1.12)
    a.rbox(dk, (xs[0], yb - 0.005, zb - 0.12), (xs[1], yb + 0.14, zb - 0.04), "steel_dk", bev=0.01, keep=True)
    # closer (parallel arm): body on the leaf top rail, pin, arm to a shoe under the head soffit
    xs = X(0.3, 1.75)
    a.rbox(dk, (xs[0], yb - 0.01, z1 - 0.62), (xs[1], yb + 0.2, z1 - 0.17), "steel_dk", bev=0.05, seg=2, keep=True)
    xp = xh + d * 1.6
    a.tube(dk, (xp, yb + 0.1, z1 - 0.2), (xp, yb + 0.1, z1 - 0.02), 0.05, 0.05, "steel_dk", seg=8, keep=True)
    xs = X(1.55, 2.95)
    a.rbox(dk, (xs[0], yb + 0.06, z1 - 0.1), (xs[1], yb + 0.14, z1 - 0.02), "steel_dk", bev=0.02, keep=True)
    xs = X(2.85, 3.1)
    a.rbox(dk, (xs[0], yb + 0.0, z1 - 0.12), (xs[1], yb + 0.18, zt + 0.03), "steel_dk", bev=0.03, keep=True)
    if astragal:            # covers the meeting gap on the outside (this leaf's -hinge edge)
        xl = xb if hinge_left else xa
        a.rbox(lf, (xl - 0.12, ya - 0.05, z0), (xl + 0.12, ya + 0.005, z1), "cin_exit_paint", bev=0.02, keep=True)
    if guard:               # latch guard plate over the latch-side gap, outside
        xs = X(W - 0.32, W + 0.12)
        a.rbox(bar, (xs[0], ya - 0.04, zb - 1.3), (xs[1], ya + 0.005, zb + 1.0), "steel", bev=0.015, keep=True)


def leaf_notes(name, leaves, cy):
    """Leaves as Roblox model-local hinge axes (X = -Blender x, Z = Blender y - pivot y)."""
    return "; ".join(f"{s or 'Leaf'}: parts {name}_Leaf{s}*"
                     f"{' + ' + name + '_CleanGlass' + s if g else ''}, hinge axis at "
                     f"local X {-hx:+.2f}, Z {hy - cy:+.2f}, swings to Blender -Y (local -Z)"
                     for s, hx, hy, g in leaves)


# ------------------------------------------------------------------ build v2
for tag, h, label in (("18", H18, "lobby / back-of-house"), ("42", H42, "auditorium")):
    for L in (4, 8, 16):
        with lib.asset(f"CinemaBrickWall{tag}x{L}", CAT, "Box",
                       notes=f"Exterior brick wall {L} long x {h:g} tall x 1.0 ({label}). Same brick, bond and "
                             f"course grid as CinemaBrickWallLobby/Aud: 0.4 stone plinth, {n_courses(h)} courses, "
                             f"then a 0.6 stone coping band to {h:g} (0.06 proud, drip chamfer). Pivot = wall line at "
                             "the base; exterior brick -Y, dark plaster +Y. Chain at (L1 + L2) / 2. Pressure wash: "
                             "_CleanBrick, _CleanMortar, _CleanPlinth.") as a:
            brick_wall_v2(a, L, h)
    with lib.asset(f"CinemaBrickCorner{tag}", CAT, "Box",
                   notes=f"Outside corner pier {h:g} tall, same footprint and placement as CinemaBrickCornerLobby: "
                         "corner point = pivot + Blender (+0.4, -0.4) (Roblox local X -0.4, Z -0.4); right-hand "
                         "corner of a wall facing -Y, rotate -90 deg about Z for the left-hand one. Quoins "
                         f"(_CleanQuoin) on {n_courses(h)} courses, coping wrapped round the top.") as a:
        brick_corner_v2(a, h)

with lib.asset("CinemaBrickWall42Door12", CAT, PCD,
               notes="Auditorium brick wall 12 long x 42 tall with a centred 9 x 9 door opening (x -4.5..4.5 from the "
                     "wall base; bricks cut clean at the opening, the door casing laps 0.35 over the cut). Fill with "
                     "CinemaExitDoors9 (outswing emergency exit) at the same pivot (see its notes). PCD.") as a:
    brick_wall_v2(a, 12, H42, [(-4.5, 4.5, -0.01, 9.0)])
with lib.asset("CinemaBrickWall18Door8", CAT, PCD,
               notes="Lobby / back-of-house brick wall 8 long x 18 tall with a centred 4.5 x 9 door opening. Fill "
                     "with CinemaExitDoor at the same pivot (see its notes). PCD collision.") as a:
    brick_wall_v2(a, 8, H18, [(-2.25, 2.25, -0.01, 9.0)])

with lib.asset("CinemaBrickWallBroken42", CAT, PCD,
               notes="Screen wall section 24 long x 42 tall x 1.0 with the hole the work van backed through, centred: "
                     "stepped along the courses, 20 between joints at the floor (plinth broken through; broken "
                     "full-depth bricks stick 0.6-1.8 in, so ~16-17 clear), narrowing from course 9 to a top at 13.4. "
                     "Interior plaster broken back 0-0.9, rusty rebar (_cin_rebar) bent inward (+Y) out of the block "
                     "core at the edges and head. Coping on top like CinemaBrickWall42x*. Build the rest of the "
                     "screen wall with CinemaBrickWall42x16 / x8. Pressure wash _CleanBrick / _CleanMortar / "
                     "_CleanPlinth; scatter CinemaLooseBrick. PCD collision keeps the hole open.") as a:
    broken_wall_v2(a, 24, H42, HOLE42)

for L in (8, 16):
    with lib.asset(f"CinemaDivWall42x{L}", CAT, "Box",
                   notes=f"Auditorium dividing wall {L} long x 42 tall x 1.0, plaster both faces as separate meshes "
                         f"CinemaDivWall42x{L}_PaintFront (-Y) / _PaintBack (+Y) so each room can be recoloured; "
                         "dark rubber base 0.5 both faces (non-colliding). Pivot = wall line at the base.") as a:
        div_wall_v2(a, L, [])
with lib.asset("CinemaDivWall42Door12", CAT, PCD,
               notes="Dividing wall 12 long x 42 tall (plaster both faces) with a centred bare 9 x 9 opening (x "
                     "-4.5..4.5) for CinemaAudDoors9 (frame + casings come with the doors; place them at this "
                     "pivot, see their notes). Base stops 0.35 short of the opening under the casing. PCD.") as a:
    div_wall_v2(a, 12, [(-4.5, 4.5, -0.01, 9.0)])
with lib.asset("CinemaDivWall42Port8", CAT, PCD,
               notes="Booth / auditorium dividing wall 8 long x 42 tall with a centred 2.5 x 1.5 port opening, sill "
                     "4.0 above the wall base (x -1.25..1.25, z 4.0..5.5) for CinemaProjectionPort (projection or "
                     "observation port; two of these side by side give the two ports 8 apart). Booth = +Y.") as a:
    div_wall_v2(a, 8, [(-1.25, 1.25, 4.0, 5.5)])

RISER11_NOTE = ("Stadium seating, 11-deep treads rising 1.6 per row (four 0.4 aisle steps). Tread tops above the wall "
                "base (the 0.2 carpet floor in front of row A is CinemaFloorCarpet8/4): "
                + ", ".join(f"{r} {row11_top(k):.1f}" for k, r in enumerate(ROWS11))
                + ", top walkway 9.8 (CinemaRiser11Walk). Row k sits 11 * k behind row A (pivot y); every piece runs "
                  "from z 0 up to its tread. Aisle flights CinemaAisleFlight11X sit beside row X on the same y.")
for k, r in enumerate(ROWS11):
    top = row11_top(k)
    for W in (8, 16):
        with lib.asset(f"CinemaRiser11{r}{W}", CAT, "Box",
                       notes=f"Riser row {r}, {W} long x 11 deep, tread top {top:.1f}: black riser body (front face "
                             f"1.5 tall), burgundy carpet tread CinemaRiser11{r}{W}_CleanFloor, gold nosing on "
                             "the front (-Y) edge. Chain along X at (W1 + W2) / 2. " + RISER11_NOTE) as a:
            step_block(a, -W / 2, W / 2, -TREAD11 / 2, TREAD11 / 2, top)
for W in (8, 16):
    with lib.asset(f"CinemaRiser11Walk{W}", CAT, "Box",
                   notes=f"Top walkway behind row F, {W} long x 11 deep, carpet top 9.8 (level with row F), no nosing "
                         f"(it butts row F's back). _CleanFloor (vacuum). " + RISER11_NOTE) as a:
        step_block(a, -W / 2, W / 2, -TREAD11 / 2, TREAD11 / 2, row11_top(5), nose=False)
for k, r in enumerate(ROWS11):
    base = FIN + RISE11 * k
    with lib.asset(f"CinemaAisleFlight11{r}", CAT, "Box",
                   notes=f"Aisle flight for row {r}: 3 wide x 11 deep, four steps 2.75 deep x 0.4 rise from "
                         f"{base:.1f} ({'carpet floor' if k == 0 else 'row ' + ROWS11[k - 1]}) to {row11_top(k):.1f} "
                         f"(row {r}): step tops "
                         + ", ".join(f"{base + STEP11 * (i + 1):.1f}" for i in range(4))
                         + ". Gold nosings, a small brass step light with an amber lens on each riser. Place on the "
                           f"same y as CinemaRiser11{r}* beside it, flights chain every 11 in y and the "
                           "last step of each lands level with its row. Treads _CleanFloor (vacuum). For a wider aisle "
                           "place 2-3 flights side by side (x every 3).") as a:
        aisle_flight(a, k)
with lib.asset("CinemaAisleRail11", CAT, "Box",
               notes="Brass handrail for one aisle flight: rail 11 long rising 1.6 (parallel to the nosing line, "
                     f"centre {RAIL_H:g} above it), two posts cored 0.4 into the treads (y -4.125 and +1.375, every "
                     "5.5 when chained) with floor flanges and collars. Place at the flight's pivot x +- offset (e.g. "
                     "+-1.1 for a side rail), same y, z = the flight's base level (0.2 for A, then +1.6 per row); 6 "
                     "chain end to end (+11 y, +1.6 z) without a seam.") as a:
    aisle_rail(a)

with lib.asset("CinemaStage10x8", CAT, "Box",
               notes="Stage section 8 wide x 10.5 deep x 3 tall (the v2 stage): CinemaStage8 build at 10.5 deep, "
                     "13 plank rows with staggered butt joints, black body. _CleanFloor (vacuum). Front edge: "
                     "CinemaStageLip8 unchanged (pivot 0.2 in front of the stage face), so there is no separate "
                     "10.5 lip.") as a:
    stage_deck(a, 10.5)
for nm, side in (("CinemaStageBroken", 1), ("CinemaStageBrokenMirror", -1)):
    with lib.asset(nm, CAT, PCD) as a:
        stage_broken(a, side)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
        a.rec["notes"] = (
            f"Stage section 8 x 10.5 x 3 next to the van hole, broken at its {'+X' if side > 0 else '-X'} end (seen "
            f"from the audience: {'right' if side > 0 else 'left'}); the other end butts the next CinemaStage10x8. "
            "Body cut back, exposed joists and posts (one joist snapped, half on the floor), planks broken off with "
            "splintered tips, two fallen planks, torn skirts; includes its own gold lip (torn too). Planks "
            f"_CleanFloor (vacuum). Pivot = bbox bottom centre: the stage-section centre (the 8 x 10.5 grid cell) = "
            f"pivot + Blender ({-cx:+.2f}, {-cy:+.2f}) = Roblox local ({cx:+.2f}, 0, {-cy:+.2f}). Pair: "
            "CinemaStageBroken on one side of the hole, CinemaStageBrokenMirror on the other. PCD collision.")

with lib.asset("CinemaAudDoors9", CAT, PCD) as a:
    ow, oh = 4.5, 9.0
    jx, zt = door_frame(a, ow, oh, 0.25, "walnut", (-0.285, -0.14), deco=True)
    ext(a, "Threshold", [(-0.52, 0.0), (0.52, 0.0), (0.52, 0.17), (0.44, 0.23), (-0.44, 0.23), (-0.52, 0.17)],
        -jx, jx, "cin_gold")
    z0, z1 = 0.27, zt - 0.02
    aud_leaf(a, "L", -jx + 0.02, -0.01, True, z0, z1)
    aud_leaf(a, "R", 0.01, jx - 0.02, False, z0, z1, astragal=True)
    for x in (-jx + 0.01, jx - 0.01):
        hinges(a, x, -0.49, (0.9, 4.3, 7.8), "cin_gold")
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    cy = (lo.y + hi.y) / 2
    a.rec["notes"] = (
        "Auditorium double doors for a 9 x 9 opening (CinemaDivWall42Door12): walnut frame through the 1.0 wall "
        "(clear 8.5 x 8.75), two-step walnut casings with a gold bead lapping 0.35 onto both faces, brass threshold. "
        "Two walnut leaves 4.22 x 8.46 with padded burgundy panels (both faces), brass beads and kick plates, a "
        "0.8 x 1.4 vision lite each (CinemaAudDoors9_CleanGlassL / R, Window), push bars on +Y (auditorium side, put "
        "+Y toward the seats) and vertical pulls on -Y; they swing out to -Y. Moving parts are kept separate: "
        + leaf_notes("CinemaAudDoors9", (("L", -jx, -0.49, True), ("R", jx, -0.49, True)), cy)
        + f". Pivot = bbox bottom centre: the opening centre on the wall line = pivot + Blender (0, {-cy:+.3f}, 0) "
          f"(the pulls stick out on -Y), so place the doors at the wall pivot + Roblox local (0, 0, {cy:+.3f}). PCD.")

for nm, ow, pair in (("CinemaExitDoor", 2.25, False), ("CinemaExitDoors9", 4.5, True)):
    with lib.asset(nm, CAT, PCD) as a:
        oh = 9.0
        jx, zt = door_frame(a, ow, oh, 0.2, "cin_exit_paint", (-0.245, -0.1))
        ext(a, "Threshold", [(0.5, 0.0), (-0.75, 0.0), (-0.75, 0.04), (-0.46, 0.28), (0.42, 0.28), (0.5, 0.22)],
            -jx, jx, "steel")
        z0, z1 = 0.31, zt - 0.03
        if pair:
            exit_leaf(a, "L", -jx + 0.02, -0.01, True, z0, z1, zt)
            exit_leaf(a, "R", 0.01, jx - 0.02, False, z0, z1, zt, astragal=True)
            lv = (("L", -jx, -0.48, False), ("R", jx, -0.48, False))
        else:
            exit_leaf(a, "", -jx + 0.02, jx - 0.02, True, z0, z1, zt, guard=True)
            lv = (("", -jx, -0.48, False),)
        for _, hx, _, _ in lv:
            hinges(a, hx + (0.01 if hx < 0 else -0.01), -0.48, (0.9, 4.4, 7.9), "steel")
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        cy = (lo.y + hi.y) / 2
        what = ("Double emergency exit, 9 x 9 opening (CinemaBrickWall42Door12): two leaves 4.22 x 8.46"
                if pair else "Single emergency exit, 4.5 x 9 opening (CinemaBrickWall18Door8): leaf 4.06 x 8.46")
        a.rec["notes"] = (
            f"{what}, painted steel (cin_exit_paint), hollow-metal frame with 0.35 frame faces on both wall faces, "
            "steel threshold sloping to the outside. Inside (+Y): panic bar (touch bar + mechanism case), "
            "parallel-arm closer on the top rail with its shoe under the head; outside (-Y): flush, hinges"
            + (", astragal on the right leaf" if pair else ", latch guard plate") + ". Swings OUT to -Y (put -Y to "
            "the outside). Moving parts kept separate: " + leaf_notes(nm, lv, cy)
            + f". Pivot = bbox bottom centre; opening centre on the wall line = pivot + Blender (0, {-cy:+.3f}, 0), "
              f"so place at the wall pivot + Roblox local (0, 0, {cy:+.3f}). PCD.")

with lib.asset("CinemaProjectionPort", CAT, "Box", pivot="wall") as a:
    w2, ht = 1.25, 1.5
    # sleeve through the wall, face frames both sides
    a.rbox("Frame", (-w2, -0.52, 0), (w2, 0.52, 0.1), "blk_metal", bev=0.015)
    a.rbox("Frame", (-w2, -0.52, ht - 0.1), (w2, 0.52, ht), "blk_metal", bev=0.015)
    for sx in (-1, 1):
        xa, xb = sorted((sx * w2, sx * (w2 - 0.1)))
        a.rbox("Frame", (xa, -0.52, 0.08), (xb, 0.52, ht - 0.08), "blk_metal", bev=0.015)
    for s in (-1, 1):
        ya, yb = sorted((s * 0.49, s * 0.55))
        for sx in (-1, 1):
            xa, xb = sorted((sx * (w2 - 0.1), sx * (w2 + 0.25)))
            a.rbox("Frame", (xa, ya, -0.25), (xb, yb, ht + 0.25), "blk_metal", bev=0.02)
        a.rbox("Frame", (-w2 + 0.1, ya, ht - 0.1), (w2 - 0.1, yb, ht + 0.25), "blk_metal", bev=0.02)
        a.rbox("Frame", (-w2 + 0.1, ya, -0.25), (w2 - 0.1, yb, 0.1), "blk_metal", bev=0.02)
    # glass toward the booth side between glazing stops
    a.rbox("CleanGlass", (-w2 + 0.08, 0.17, 0.08), (w2 - 0.08, 0.21, ht - 0.08), "glass", bev=0.005)
    for y0, y1 in ((0.1, 0.175), (0.205, 0.28)):
        a.rbox("Stop", (-w2 + 0.09, y0, 0.09), (w2 - 0.09, y1, 0.17), "blk_metal", bev=0.01)
        a.rbox("Stop", (-w2 + 0.09, y0, ht - 0.17), (w2 - 0.09, y1, ht - 0.09), "blk_metal", bev=0.01)
        for sx in (-1, 1):
            xa, xb = sorted((sx * (w2 - 0.09), sx * (w2 - 0.17)))
            a.rbox("Stop", (xa, y0, 0.16), (xb, y1, ht - 0.16), "blk_metal", bev=0.01)
    # booth side: fire shutter stowed above the port in two guide channels, housing on top, fusible link
    for sx in (-1, 1):
        xa, xb = sorted((sx * (w2 + 0.02), sx * (w2 + 0.22)))
        a.rbox("Guide", (xa, 0.54, -0.2), (xb, 0.7, 3.3), "steel_dk", bev=0.02)
    a.rbox("Shutter", (-w2 - 0.12, 0.58, ht + 0.3), (w2 + 0.12, 0.64, 3.25), "steel_dk", bev=0.015)
    a.rbox("Housing", (-w2 - 0.3, 0.5, 3.2), (w2 + 0.3, 0.76, 3.5), "blk_metal", bev=0.03)
    a.tube("Link", (0.0, 0.66, ht + 0.3), (0.0, 0.66, 3.22), 0.025, 0.025, "brass", seg=6)
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    zc = (lo.z + hi.z) / 2
    a.rec["notes"] = (
        "Projection / observation port for a 2.5 x 1.5 opening in a 1.0 wall (CinemaDivWall42Port8, sill 4.0): black "
        "steel sleeve with face frames lapping 0.25 on both faces, one pane CinemaProjectionPort_CleanGlass (Window, "
        "both sides) between glazing stops toward the booth, and on the booth side (+Y = back) a steel fire shutter "
        "stowed above the port in guide channels with a housing and fusible link. Wall pivot (centre of the back "
        f"face, booth side): the opening's bottom centre on the wall line = pivot + Blender (0, {-hi.y:+.2f}, "
        f"{-zc:+.2f}). So in CinemaDivWall42Port8 place the pivot at wall-local Blender (0, {hi.y:+.2f}, "
        f"{4.0 + zc:+.2f}).")

lib.finish()
