"""Cleaning Contracts - suburban house SHELL (walls, floors, roof, windows, doors, stairs, porch,
balcony, garage). Follows reference/suburban-house/HOUSE_SPEC.md exactly (world coordinates, never recentred).

Run: D:/blender.exe --background --factory-startup --python HouseShell.py
Writes HouseShell.blend, HouseShell.glb, HouseShell_parts.json, HouseShellPalette.png next to this
script. Review renders: HouseShell_render.py -> renders/shell_*.png

1 unit = 1 stud, Z up, front (street) = -Y. Every collision-critical piece (wall segment, floor,
ceiling, slab, stair step) is its own axis-aligned box object. Colours: one palette texture, every
face UV'd to a palette cell centre (pattern from Assets/Van/Van.py).
"""

import json
import math
import os

import bmesh
import bpy
from mathutils import Vector

OUT = os.path.dirname(os.path.abspath(__file__))

# role: (sRGB hex, Roblox material hint)
PAL = {
    "siding": ("B8C4B0", "WoodPlanks"),
    "siding_sh": ("7F8C79", "WoodPlanks"),     # lap-board butt edge (shadow line)
    "wall_ext": ("9AA694", "SmoothPlastic"),   # exterior wall core (hidden behind siding)
    "wall": ("F1ECE2", "SmoothPlastic"),       # interior walls, warm white
    "drywall": ("E6E2DA", "SmoothPlastic"),    # garage walls
    "ceiling": ("FAFAF7", "SmoothPlastic"),
    "trim": ("F7F7F4", "SmoothPlastic"),       # exterior + interior trim, baseboards, frames
    "brick": ("8E4B3A", "Brick"),
    "concrete": ("A6A5A0", "Concrete"),
    "porch": ("B9B6AE", "Concrete"),
    "garage_floor": ("9C9B96", "Concrete"),
    "wood": ("A8743F", "WoodPlanks"),
    "tile": ("D8D9D4", "Marble"),
    "tile_bath": ("E3E7EA", "Marble"),
    "slate": ("59606B", "Slate"),
    "carpet": ("CBBFAD", "Fabric"),
    "stair_tread": ("8A6A4E", "WoodPlanks"),
    "roof": ("4B4E54", "Slate"),
    "ridge": ("393C41", "Slate"),
    "soffit": ("EEEEEA", "SmoothPlastic"),
    "glass": ("A9D3E8", "Glass"),
    "frosted": ("E2ECF1", "Glass"),
    "shutter": ("1E2023", "SmoothPlastic"),
    "door_navy": ("1D2C4C", "SmoothPlastic"),
    "door_int": ("F3F2EE", "SmoothPlastic"),
    "brass": ("C9A45C", "Metal"),
    "metal": ("6C7075", "Metal"),
    "lamp": ("232528", "Metal"),
    "light": ("FFF1C9", "Neon"),
    "gutter": ("F2F2EF", "SmoothPlastic"),
    "gutter_in": ("9A9C9E", "SmoothPlastic"),
    "deck": ("8A6B52", "WoodPlanks"),
    "garage_door": ("EFEFEA", "SmoothPlastic"),
    "garage_seam": ("BDBDB7", "SmoothPlastic"),
    "rail": ("6B4A33", "Wood"),
}
NAMES = list(PAL)
GRID, CELL = 8, 8
assert len(NAMES) <= GRID * GRID

FG, FU = 1.2, 16.4          # floor finish tops
CG, CU = 15.2, 29.4         # ceilings
WALL_TOP = 30.0             # exterior wall top / soffit


def hexrgb(h):
    return [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]


def cell_uv(i):
    return ((i % GRID + 0.5) / GRID, 1 - (i // GRID + 0.5) / GRID)


# ---------------------------------------------------------------- builder
class B:
    def __init__(s):
        s.bm = bmesh.new()
        s.col = s.bm.faces.layers.int.new("pal")


OBJS = {}


def ob(name):
    assert name not in OBJS, "duplicate name " + name
    b = B()
    OBJS[name] = b
    return b


FACES = [((0, 3, 2, 1), "-z"), ((4, 5, 6, 7), "+z"), ((0, 1, 5, 4), "-y"),
         ((2, 3, 7, 6), "+y"), ((1, 2, 6, 5), "+x"), ((3, 0, 4, 7), "-x")]
KEYMAP = {"x": {"t+": "+x", "t-": "-x", "n+": "+y", "n-": "-y"},
          "y": {"t+": "+y", "t-": "-y", "n+": "+x", "n-": "-x"}}


def box(b, lo, hi, col):
    x0, y0, z0 = (min(lo[i], hi[i]) for i in range(3))
    x1, y1, z1 = (max(lo[i], hi[i]) for i in range(3))
    if x1 - x0 < 1e-4 or y1 - y0 < 1e-4 or z1 - z0 < 1e-4:
        return
    cols = col if isinstance(col, dict) else {"all": col}
    bm = b.bm
    vs = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                     (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    for idx, k in FACES:
        f = bm.faces.new([vs[i] for i in idx])
        f[b.col] = NAMES.index(cols.get(k, cols.get("all")))


def lbox(b, axis, t0, t1, n0, n1, z0, z1, col):
    """Box in wall-local coords: t along the wall, n across it (world Y for axis x, world X for axis y)."""
    if isinstance(col, dict):
        col = {KEYMAP[axis].get(k, k): v for k, v in col.items()}
    if axis == "x":
        box(b, (t0, n0, z0), (t1, n1, z1), col)
    else:
        box(b, (n0, t0, z0), (n1, t1, z1), col)


def solid(name, lo, hi, col):
    b = ob(name)
    box(b, lo, hi, col)
    return b


def prism(b, pts, mapf, w0, w1, paint):
    """2D polygon pts [(p, q)] extruded along w (mapf(p, q, w) -> world xyz). paint(normal) -> role."""
    bm = b.bm
    a = [bm.verts.new(mapf(p, q, w0)) for p, q in pts]
    c = [bm.verts.new(mapf(p, q, w1)) for p, q in pts]
    n = len(pts)
    nf = []
    for i in range(n):
        j = (i + 1) % n
        nf.append(bm.faces.new((a[i], a[j], c[j], c[i])))
    nf.append(bm.faces.new(a[::-1]))
    nf.append(bm.faces.new(c))
    bmesh.ops.recalc_face_normals(bm, faces=nf)
    for f in nf:
        f.normal_update()
        f[b.col] = NAMES.index(paint(f.normal))
    return nf


def rod(b, p0, p1, r, col):
    """Square-section bar between two points."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    sd = d.cross(up).normalized()
    u2 = sd.cross(d).normalized()
    bm = b.bm
    cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    a = [bm.verts.new(p0 + sd * (r * i) + u2 * (r * j)) for i, j in cs]
    c = [bm.verts.new(p1 + sd * (r * i) + u2 * (r * j)) for i, j in cs]
    nf = [bm.faces.new((a[i], a[(i + 1) % 4], c[(i + 1) % 4], c[i])) for i in range(4)]
    nf += [bm.faces.new(a[::-1]), bm.faces.new(c)]
    bmesh.ops.recalc_face_normals(bm, faces=nf)
    for f in nf:
        f[b.col] = NAMES.index(col)


def W(axis, t, n, z):
    return (t, n, z) if axis == "x" else (n, t, z)


def roof_paint(top="roof"):
    def f(nrm):
        if nrm.z > 0.3:
            return top
        if nrm.z < -0.3:
            return "soffit"
        return "trim"
    return f


# ---------------------------------------------------------------- data: openings
# interior doors: name, axis, c, th, a, b, floor, height, kind, leaf(side, hinge, mode), cwa, cwb
DOORS = [
    # ground
    ("Office", "y", -8, 0.6, -2, 4, FG, 9, "door", (-1, "b", "flat"), 0.5, 0.5),
    ("Laundry", "x", 24, 0.6, -32, -26, FG, 9, "door", (-1, "a", "90"), 0.15, 0.5),
    ("HalfBath", "x", 24, 0.6, -21.4, -15.4, FG, 9, "door", (-1, "a", "90"), 0.15, 0.5),
    ("Pantry", "x", 24, 0.6, -10.6, -4.6, FG, 9, "door", (-1, "b", "90"), 0.5, 0.15),
    ("FoyerHall", "x", 12, 0.6, -2, 10, FG, 10, "cased", None, 0.5, 0.5),
    ("FoyerLiving", "y", 12, 0.6, -2, 4, FG, 10, "cased", None, 0.5, 0.5),
    ("HallStair", "y", 12, 0.6, 12.6, 23.55, FG, 10, "cased", None, 0.0, 0.0),
    ("HallGreat", "x", 24, 0.6, 1.5, 10, FG, 10, "cased", None, 0.5, 0.5),
    ("StairGreat", "x", 24, 0.6, 21, 31, FG, 10, "cased", None, 0.5, 0.5),
    ("GarageMudroom", "y", -36, 1.0, 14, 20, FG, 9, "door", (-1, "b", "90"), 0.5, 0.15),
    # upper
    ("Bedroom2", "x", 12, 0.6, -14, -8, FU, 9, "door", (1, "a", "flat"), 0.5, 0.5),
    ("Bathroom2", "x", 12, 0.6, 2.5, 8.5, FU, 9, "door", (1, "a", "flat"), 0.5, 0.5),
    ("Bedroom3", "x", 12, 0.6, 35, 41, FU, 9, "door", (-1, "a", "flat"), 0.5, 0.5),
    ("MasterBedroom", "x", 24, 0.6, 18, 24, FU, 9, "door", (-1, "b", "flat"), 0.5, 0.5),
    ("WalkInCloset", "y", -2, 0.6, 32, 38, FU, 9, "door", (1, "b", "flat"), 0.5, 0.5),
    ("MasterBath", "y", -14, 0.6, 32, 38, FU, 9, "door", (-1, "a", "90"), 0.15, 0.5),
]

GZ, UZ = (4, 11), (19, 26)
# windows: room, axis, c, outward sign, a, b, (zb, zt), kind, frosted, shutters
WINDOWS = [
    ("Office", "x", -10, -1, -31, -25, GZ, "dh", False, True),
    ("Office", "x", -10, -1, -18, -12, GZ, "dh", False, True),
    ("Living", "x", -10, -1, 20, 37, GZ, "pic", False, False),
    ("Living", "y", 44, 1, -3, 4, GZ, "dh", False, False),
    ("StairHall", "y", 44, 1, 16, 22, GZ, "dh", False, False),
    ("Kitchen", "x", 46, 1, -22, -14, GZ, "dh", False, False),
    ("Kitchen", "y", -36, -1, 35, 42, GZ, "dh", False, False),
    ("Family", "x", 46, 1, 24, 31, GZ, "dh", False, False),
    ("Family", "x", 46, 1, 35, 42, GZ, "dh", False, False),
    ("Family", "y", 44, 1, 31, 38, GZ, "dh", False, False),
    ("Bedroom2", "x", -10, -1, -31, -25, UZ, "dh", False, True),
    ("Bedroom2", "x", -10, -1, -18, -12, UZ, "dh", False, True),
    ("Bedroom2", "y", -36, -1, -3, 4, UZ, "dh", False, False),
    ("Bathroom2", "x", -10, -1, -1, 5, UZ, "dh", True, True),
    ("Bedroom3", "x", -10, -1, 17, 23, UZ, "dh", False, True),
    ("Bedroom3", "x", -10, -1, 33, 39, UZ, "dh", False, True),
    ("Bedroom3", "y", 44, 1, -3, 4, UZ, "dh", False, False),
    ("UpperHall", "y", -36, -1, 15, 21, UZ, "dh", False, False),
    ("UpperHall", "y", 44, 1, 15, 21, UZ, "dh", False, False),
    ("MasterBath", "x", 46, 1, -28, -22, UZ, "dh", True, False),
    ("MasterBath", "y", -36, -1, 32, 38, UZ, "dh", True, False),
    ("WalkInCloset", "x", 46, 1, -11, -5, UZ, "dh", False, False),
    ("MasterBedroom", "x", 46, 1, 4, 10, UZ, "dh", False, False),
    ("MasterBedroom", "x", 46, 1, 30, 36, UZ, "dh", False, False),
    ("MasterBedroom", "y", 44, 1, 32, 38, UZ, "dh", False, False),
    ("Garage", "y", -70, -1, 2, 7, (5, 9), "single", False, False),
    ("Garage", "y", -70, -1, 18, 23, (5, 9), "single", False, False),
]

# exterior special openings (gaps in the wall): entry, patio slider, balcony slider, garage door
ENTRY = (-4.6, 8.6, 1.0, 11.4)
PATIO = (2, 14, 1.0, 10.5)
BALC = (14, 26, 16.2, 25.7)
GDOOR = (-66, -40, 0.0, 11.6)

ROOMS_G = {  # name: (x0, x1, y0, y1, floor role)
    "Office": (-36, -8, -10, 12, "wood"), "Foyer": (-8, 12, -10, 12, "slate"),
    "Living": (12, 44, -10, 12, "wood"), "Laundry": (-36, -22, 12, 24, "tile"),
    "HalfBath": (-22, -12, 12, 24, "tile"), "Pantry": (-12, -4, 12, 24, "wood"),
    "Hall": (-4, 12, 12, 24, "wood"), "StairHall": (12, 44, 12, 24, "wood"),
    "Kitchen": (-36, -2, 24, 46, "tile"), "Dining": (-2, 18, 24, 46, "wood"),
    "Family": (18, 44, 24, 46, "wood"),
}
ROOMS_U = {
    "Bedroom2": (-36, -4, -10, 12, "carpet"), "Bathroom2": (-4, 12, -10, 12, "tile_bath"),
    "Bedroom3": (12, 44, -10, 12, "carpet"), "UpperHall": (-36, 44, 12, 24, "wood"),
    "MasterBath": (-36, -14, 24, 46, "tile_bath"), "WalkInCloset": (-14, -2, 24, 46, "carpet"),
    "MasterBedroom": (-2, 44, 24, 46, "carpet"),
}
STAIR_OPEN = (12, 33, 12.3, 17.3)


# ---------------------------------------------------------------- walls
WALL_LOG = []   # (tag, axis, c, h, t0, t1, ops) for checks


def wall(tag, axis, c, th, t0, t1, z0, z1, ops, col_neg, col_pos, bb_sides=(), floor=None, bb_t=None):
    """Axis-aligned wall boxes with openings as gaps. ops: (a, b, zb, zt, trim_a, trim_b, doorlike)."""
    h = th / 2
    cols = {"n-": col_neg, "n+": col_pos, "all": col_pos if col_pos in ("wall", "drywall") else col_neg}
    ops = sorted(ops)
    k = 0

    def piece(ta, tb, za, zb, kind):
        nonlocal k
        k += 1
        lbox(ob(f"Wall_{tag}_{k:02d}{kind}"), axis, ta, tb, c - h, c + h, za, zb, cols)

    cur = t0
    for (a, bb, zb, zt, *_r) in ops:
        if a > cur + 1e-6:
            piece(cur, a, z0, z1, "")
        if zb > z0 + 1e-6:
            piece(a, bb, z0, zb, "_Sill")
        if zt < z1 - 1e-6:
            piece(a, bb, zt, z1, "_Head")
        cur = bb
    if t1 > cur + 1e-6:
        piece(cur, t1, z0, z1, "")
    WALL_LOG.append((tag, axis, c, h, t0, t1, ops))
    # baseboards
    ra, rb = bb_t if bb_t else (t0, t1)
    for s in bb_sides:
        runs = [[ra, rb]]
        for (a, bb, zb, zt, ta, tb, doorlike) in ops:
            if not doorlike:
                continue
            cut0, cut1 = a - ta, bb + tb
            nr = []
            for r0, r1 in runs:
                if cut1 <= r0 or cut0 >= r1:
                    nr.append([r0, r1])
                    continue
                if cut0 > r0:
                    nr.append([r0, cut0])
                if cut1 < r1:
                    nr.append([cut1, r1])
            runs = nr
        runs = [r for r in runs if r[1] - r[0] > 0.05]
        if not runs:
            continue
        b = ob(f"Baseboard_{tag}_{'P' if s > 0 else 'N'}")
        face = c + s * h
        for r0, r1 in runs:
            lbox(b, axis, r0, r1, face, face + s * 0.1, floor, floor + 0.55, "trim")


def door_ops(axis, c, zf, z0):
    out = []
    for (name, ax, cc, th, a, b, f, ht, kind, leaf, cwa, cwb) in DOORS:
        if ax == axis and cc == c and f == zf:
            out.append((a - 0.15, b + 0.15, z0, f + ht + 0.15, cwa * 0.5, cwb * 0.5, True))
    return out


def win_ops(axis, c, ground):
    out = []
    for (room, ax, cc, o, a, b, (zb, zt), kind, fr, sh) in WINDOWS:
        if ax == axis and cc == c and (zb < 15) == ground and room != "Garage":
            out.append((a, b, zb, zt, 0, 0, False))
    return out


def build_walls():
    # ---- exterior, main house (1.0 thick). outer side colour wall_ext, inner wall
    E = 1.0
    # ground storey 1.0 -> 16.2
    wall("G_Front", "x", -10, E, -36.5, 44.5, 1.0, 16.2,
         win_ops("x", -10, True) + [ENTRY + (0.25, 0.25, True)], "wall_ext", "wall", (1,), FG, (-35.5, 43.5))
    wall("G_Back", "x", 46, E, -36.5, 44.5, 1.0, 16.2,
         win_ops("x", 46, True) + [PATIO + (0.25, 0.25, True)], "wall", "wall_ext", (-1,), FG, (-35.5, 43.5))
    wall("G_LeftGarage", "y", -36, E, -9.5, 30.5, 1.0, 16.2, door_ops("y", -36, FG, 1.0),
         "drywall", "wall", (1,), FG)
    wall("G_LeftRear", "y", -36, E, 30.5, 45.5, 1.0, 16.2, win_ops("y", -36, True), "wall_ext", "wall", (1,), FG)
    wall("G_Right", "y", 44, E, -9.5, 45.5, 1.0, 16.2, win_ops("y", 44, True), "wall", "wall_ext", (-1,), FG)
    # upper storey 16.2 -> 30.0
    wall("U_Front", "x", -10, E, -36.5, 44.5, 16.2, WALL_TOP, win_ops("x", -10, False),
         "wall_ext", "wall", (1,), FU, (-35.5, 43.5))
    wall("U_Back", "x", 46, E, -36.5, 44.5, 16.2, WALL_TOP,
         win_ops("x", 46, False) + [BALC + (0.25, 0.25, True)], "wall", "wall_ext", (-1,), FU, (-35.5, 43.5))
    wall("U_Left", "y", -36, E, -9.5, 45.5, 16.2, WALL_TOP, win_ops("y", -36, False), "wall_ext", "wall", (1,), FU)
    wall("U_Right", "y", 44, E, -9.5, 45.5, 16.2, WALL_TOP, win_ops("y", 44, False), "wall", "wall_ext", (-1,), FU)
    # ---- garage (single storey, 0 -> 14.0)
    gw = [(a, b, zb, zt, 0, 0, False) for (r, ax, c, o, a, b, (zb, zt), k, f, s) in WINDOWS if r == "Garage"]
    wall("Garage_Front", "x", -10, E, -70.5, -36.5, 0.0, 14.0, [GDOOR + (0, 0, True)], "wall_ext", "drywall")
    wall("Garage_Back", "x", 30, E, -70.5, -36.5, 0.0, 14.0, [], "drywall", "wall_ext")
    wall("Garage_Left", "y", -70, E, -9.5, 29.5, 0.0, 14.0, gw, "wall_ext", "drywall")
    # ---- interior walls (0.6 thick), both sides baseboard
    I = 0.6
    g = dict(floor=FG, bb_sides=(-1, 1))
    gz = (1.0, CG)
    for tag, axis, c, t0, t1 in [("G_Y12", "x", 12, -35.5, 43.5), ("G_X12", "y", 12, -9.5, 23.7),
                                 ("G_Xm8", "y", -8, -9.5, 11.7), ("G_Xm22", "y", -22, 12.3, 23.7),
                                 ("G_Xm12", "y", -12, 12.3, 23.7), ("G_Xm4", "y", -4, 12.3, 23.7),
                                 ("G_Y24", "x", 24, -35.5, 43.5)]:
        wall(tag, axis, c, I, t0, t1, gz[0], gz[1], door_ops(axis, c, FG, gz[0]), "wall", "wall", **g)
    u = dict(floor=FU, bb_sides=(-1, 1))
    for tag, axis, c, t0, t1 in [("U_Y12", "x", 12, -35.5, 43.5), ("U_Xm4", "y", -4, -9.5, 11.7),
                                 ("U_X12", "y", 12, -9.5, 11.7), ("U_Y24", "x", 24, -35.5, 43.5),
                                 ("U_Xm14", "y", -14, 24.3, 45.5), ("U_Xm2", "y", -2, 24.3, 45.5)]:
        wall(tag, axis, c, I, t0, t1, 16.2, CU, door_ops(axis, c, FU, 16.2), "wall", "wall", **u)


# ---------------------------------------------------------------- doors
def build_doors():
    for (name, axis, c, th, a, b, zf, ht, kind, leaf, cwa, cwb) in DOORS:
        h = th / 2
        ga, gb, top = a - 0.15, b + 0.15, zf + ht
        fb = ob(f"Door_{name}_Frame")
        lbox(fb, axis, ga, a, c - h, c + h, zf, top + 0.15, "trim")
        lbox(fb, axis, b, gb, c - h, c + h, zf, top + 0.15, "trim")
        lbox(fb, axis, a, b, c - h, c + h, top, top + 0.15, "trim")
        for s in (-1, 1):
            zc = zf if not (name == "GarageMudroom" and s < 0) else 0.9
            n0, n1 = c + s * h, c + s * (h + 0.15)
            lbox(fb, axis, ga - cwa, a, n0, n1, zc, top, "trim")
            lbox(fb, axis, b, gb + cwb, n0, n1, zc, top, "trim")
            lbox(fb, axis, ga - cwa, gb + cwb, n0, n1, top, top + 0.6, "trim")
        if name == "GarageMudroom":      # threshold + concrete step on the garage side
            lbox(fb, axis, ga, gb, c - h, c + h, 1.0, 1.25, "trim")
            st = ob("Garage_MudroomStep")
            lbox(st, axis, ga - 0.6, gb + 0.6, c - h - 1.6, c - h, 0.6, 0.9, "concrete")
        if kind != "door":
            continue
        s, hinge, mode = leaf
        L = (b - a) - 0.2
        face = c + s * h
        lf = ob(f"Door_{name}_Leaf")
        lc = "door_int"
        z0, z1 = zf + 0.05, top - 0.1
        if mode == "flat":
            n0, n1 = face + s * 0.28, face + s * 0.43
            t0, t1 = (a - 0.1 - L, a - 0.1) if hinge == "a" else (b + 0.1, b + 0.1 + L)
            lbox(lf, axis, t0, t1, n0, n1, z0, z1, lc)
            # raised panels on the room side + knob
            nn = n1 + s * 0.04
            for zz0, zz1 in ((z0 + 0.8, z0 + 3.8), (z0 + 4.6, z1 - 0.8)):
                lbox(lf, axis, t0 + 0.7, t1 - 0.7, n1, nn, zz0, zz1, lc)
            kt = t0 + 0.45 if hinge == "a" else t1 - 0.75
            lbox(lf, axis, kt, kt + 0.3, n1, n1 + s * 0.3, zf + 3.6, zf + 3.9, "brass")
            lbox(lf, axis, kt, kt + 0.3, n0, n0 - s * 0.3, zf + 3.6, zf + 3.9, "brass")
        else:
            t0, t1 = (a, a + 0.15) if hinge == "a" else (b - 0.15, b)
            n0, n1 = face + s * 0.02, face + s * (0.02 + L)
            lbox(lf, axis, t0, t1, n0, n1, z0, z1, lc)
            kn0, kn1 = (n1 - s * 0.75, n1 - s * 0.45)
            lbox(lf, axis, t0 - 0.3, t0, kn0, kn1, zf + 3.6, zf + 3.9, "brass")
            lbox(lf, axis, t1, t1 + 0.3, kn0, kn1, zf + 3.6, zf + 3.9, "brass")


GLASS_N = {}


def glass(room, axis, t0, t1, n0, n1, z0, z1, frosted=False, name=None):
    if name is None:
        GLASS_N[room] = GLASS_N.get(room, 0) + 1
        name = f"Glass_{room}_{GLASS_N[room]}"
    lbox(ob(name), axis, t0, t1, n0, n1, z0, z1, "frosted" if frosted else "glass")


WIN_N = {}


def build_windows():
    for (room, axis, c, o, a, b, (zb, zt), kind, frosted, shut) in WINDOWS:
        WIN_N[room] = WIN_N.get(room, 0) + 1
        fb = ob(f"Window_{room}_{WIN_N[room]}")
        nO, nI = c + o * 0.5, c - o * 0.5
        d0, d1 = nI - o * 0.08, nO + o * 0.22
        T = "trim"
        lbox(fb, axis, a, a + 0.35, d0, d1, zb, zt, T)
        lbox(fb, axis, b - 0.35, b, d0, d1, zb, zt, T)
        lbox(fb, axis, a + 0.35, b - 0.35, d0, d1, zt - 0.35, zt, T)
        lbox(fb, axis, a + 0.35, b - 0.35, d0, d1, zb, zb + 0.35, T)
        # exterior casing, drip cap, sill
        e1 = nO + o * 0.3
        lbox(fb, axis, a - 0.6, a, nO, e1, zb, zt, T)
        lbox(fb, axis, b, b + 0.6, nO, e1, zb, zt, T)
        lbox(fb, axis, a - 0.6, b + 0.6, nO, e1, zt, zt + 0.6, T)
        lbox(fb, axis, a - 0.75, b + 0.75, nO, nO + o * 0.42, zt + 0.6, zt + 0.75, T)
        lbox(fb, axis, a - 0.8, b + 0.8, nO, nO + o * 0.6, zb - 0.4, zb, T)
        # interior casing, stool, apron
        i1 = nI - o * 0.12
        lbox(fb, axis, a - 0.5, a, nI, i1, zb, zt, T)
        lbox(fb, axis, b, b + 0.5, nI, i1, zb, zt, T)
        lbox(fb, axis, a - 0.5, b + 0.5, nI, i1, zt, zt + 0.5, T)
        lbox(fb, axis, a - 0.6, b + 0.6, nI, nI - o * 0.45, zb - 0.25, zb, T)
        lbox(fb, axis, a - 0.4, b + 0.4, nI, nI - o * 0.1, zb - 0.85, zb - 0.25, T)
        g0, g1 = c - 0.1, c + 0.1
        if kind == "dh":
            zm = (zb + zt) / 2
            lbox(fb, axis, a + 0.35, b - 0.35, c - 0.2, c + 0.2, zm - 0.15, zm + 0.15, T)
            if not frosted:
                for k in (1, 2):
                    tm = a + (b - a) * k / 3
                    lbox(fb, axis, tm - 0.06, tm + 0.06, c - 0.14, c + 0.14, zb + 0.35, zm - 0.15, T)
                    lbox(fb, axis, tm - 0.06, tm + 0.06, c - 0.14, c + 0.14, zm + 0.15, zt - 0.35, T)
                for zz in ((zb + 0.35 + zm - 0.15) / 2, (zm + 0.15 + zt - 0.35) / 2):
                    lbox(fb, axis, a + 0.35, b - 0.35, c - 0.13, c + 0.13, zz - 0.06, zz + 0.06, T)
            glass(room, axis, a + 0.25, b - 0.25, g0, g1, zb + 0.25, zm - 0.05, frosted)
            glass(room, axis, a + 0.25, b - 0.25, g0, g1, zm + 0.05, zt - 0.25, frosted)
        elif kind == "pic":
            m = (a + b) / 2
            lbox(fb, axis, m - 0.2, m + 0.2, d0, d1, zb + 0.35, zt - 0.35, T)
            glass(room, axis, a + 0.25, m - 0.1, g0, g1, zb + 0.25, zt - 0.25, frosted)
            glass(room, axis, m + 0.1, b - 0.25, g0, g1, zb + 0.25, zt - 0.25, frosted)
        else:
            m, zm = (a + b) / 2, (zb + zt) / 2
            lbox(fb, axis, m - 0.06, m + 0.06, c - 0.14, c + 0.14, zb + 0.35, zt - 0.35, T)
            lbox(fb, axis, a + 0.35, m - 0.06, c - 0.13, c + 0.13, zm - 0.06, zm + 0.06, T)
            lbox(fb, axis, m + 0.06, b - 0.35, c - 0.13, c + 0.13, zm - 0.06, zm + 0.06, T)
            glass(room, axis, a + 0.25, b - 0.25, g0, g1, zb + 0.25, zt - 0.25, frosted)
        if shut:
            sb = ob(f"Shutters_{room}_{WIN_N[room]}")
            Wd = 2.6
            zm = (zb + zt) / 2
            for s0 in (a - 0.7 - Wd, b + 0.7):
                s1 = s0 + Wd
                n0, n1, n2 = nO + o * 0.1, nO + o * 0.32, nO + o * 0.38
                lbox(sb, axis, s0, s1, n0, n1, zb, zt, "shutter")
                lbox(sb, axis, s0, s0 + 0.3, n1, n2, zb, zt, "shutter")
                lbox(sb, axis, s1 - 0.3, s1, n1, n2, zb, zt, "shutter")
                for z0, z1 in ((zb, zb + 0.35), (zm - 0.17, zm + 0.17), (zt - 0.35, zt)):
                    lbox(sb, axis, s0 + 0.3, s1 - 0.3, n1, n2, z0, z1, "shutter")
                # louvres in the upper and lower panels
                for zl0, zl1 in ((zb + 0.35, zm - 0.17), (zm + 0.17, zt - 0.35)):
                    nl = int((zl1 - zl0) / 0.45)
                    for k in range(1, nl):
                        zz = zl0 + (zl1 - zl0) * k / nl
                        lbox(sb, axis, s0 + 0.3, s1 - 0.3, n1, n1 + o * 0.03, zz - 0.07, zz + 0.07, "shutter")


def build_entry():
    a0, b0, z0, ztop = ENTRY
    c, o, axis = -10, -1, "x"
    nO, nI = c - 0.5, c + 0.5
    fb = ob("Door_Front_Frame")
    T = "trim"
    for t0, t1 in ((a0, a0 + 0.3), (-2.2, -1.6), (5.6, 6.2), (b0 - 0.3, b0)):
        lbox(fb, axis, t0, t1, c - 0.5, c + 0.5, z0, ztop - 0.3, T)
    lbox(fb, axis, a0, b0, c - 0.5, c + 0.5, ztop - 0.3, ztop, T)
    for t0, t1 in ((a0 + 0.3, -2.2), (6.2, b0 - 0.3)):          # sidelight bottom panels
        lbox(fb, axis, t0, t1, c - 0.5, c + 0.5, z0, 2.6, T)
        lbox(fb, axis, t0 + 0.25, t1 - 0.25, c - 0.55, c + 0.55, 1.4, 2.3, T)
        for zz in (5.4, 8.2):
            lbox(fb, axis, t0, t1, c - 0.13, c + 0.13, zz - 0.06, zz + 0.06, T)
    lbox(fb, axis, -1.6, 5.6, c - 0.8, c, 1.0, 1.25, T)           # threshold
    # exterior casing with a crown, interior casing
    lbox(fb, axis, a0 - 0.6, a0, nO, nO - 0.3, z0, ztop, T)
    lbox(fb, axis, b0, b0 + 0.6, nO, nO - 0.3, z0, ztop, T)
    lbox(fb, axis, a0 - 0.6, b0 + 0.6, nO, nO - 0.3, ztop, ztop + 0.7, T)
    lbox(fb, axis, a0 - 0.9, b0 + 0.9, nO, nO - 0.5, ztop + 0.7, ztop + 1.0, T)
    lbox(fb, axis, a0 - 0.5, a0, nI, nI + 0.12, FG, ztop, T)
    lbox(fb, axis, b0, b0 + 0.5, nI, nI + 0.12, FG, ztop, T)
    lbox(fb, axis, a0 - 0.5, b0 + 0.5, nI, nI + 0.12, ztop, ztop + 0.5, T)
    glass("Foyer", axis, a0 + 0.2, -2.1, c - 0.1, c + 0.1, 2.5, ztop - 0.2)
    glass("Foyer", axis, 6.1, b0 - 0.2, c - 0.1, c + 0.1, 2.5, ztop - 0.2)
    # navy front door, swung 90 deg into the foyer, hinge on the right jamb
    lf = ob("Door_Front_Leaf")
    t0, t1 = 5.4, 5.6
    n0, n1 = nI + 0.02, nI + 0.02 + 7.0
    lbox(lf, axis, t0, t1, n0, n1, 1.3, ztop - 0.35, "door_navy")
    for s, tt in ((-1, t0), (1, t1)):
        for (q0, q1, zz0, zz1) in ((n0 + 0.7, n0 + 3.2, 2.2, 5.6), (n0 + 3.8, n1 - 0.7, 2.2, 5.6),
                                   (n0 + 0.7, n0 + 3.2, 6.4, ztop - 1.2), (n0 + 3.8, n1 - 0.7, 6.4, ztop - 1.2)):
            lbox(lf, axis, tt, tt + s * 0.05, q0, q1, zz0, zz1, "door_navy")
        lbox(lf, axis, tt, tt + s * 0.35, n1 - 0.75, n1 - 0.45, 4.6, 5.0, "brass")
        lbox(lf, axis, tt, tt + s * 0.08, n1 - 0.8, n1 - 0.4, 4.3, 5.6, "brass")


def slider(tag, glass_prefix, axis, c, o, gap, zsill, gap_open=None):
    """gap_open: studs the sliding panel is left open (None = slid fully open, stacked behind panel 1)."""
    a, b, z0, ztop = gap
    T = "trim"
    fb = ob(f"Door_{tag}_Frame")
    nO, nI = c + o * 0.5, c - o * 0.5
    zc0 = zsill + 0.35
    zh = ztop - 0.3
    lbox(fb, axis, a, b, c - 0.5 if o > 0 else c - 0.8, c + 0.8 if o > 0 else c + 0.5, z0, zc0, T)  # sill/track
    lbox(fb, axis, a, a + 0.35, nI, nO, zc0, ztop, T)
    lbox(fb, axis, b - 0.35, b, nI, nO, zc0, ztop, T)
    lbox(fb, axis, a + 0.35, b - 0.35, nI, nO, zh, ztop, T)
    lbox(fb, axis, a - 0.6, a, nO, nO + o * 0.3, zc0 - 0.35 if zsill > 2 else 1.0, ztop, T)
    lbox(fb, axis, b, b + 0.6, nO, nO + o * 0.3, zc0 - 0.35 if zsill > 2 else 1.0, ztop, T)
    lbox(fb, axis, a - 0.6, b + 0.6, nO, nO + o * 0.3, ztop, ztop + 0.6, T)
    lbox(fb, axis, a - 0.75, b + 0.75, nO, nO + o * 0.42, ztop + 0.6, ztop + 0.75, T)
    lbox(fb, axis, a - 0.5, a, nI, nI - o * 0.12, zc0 - 0.15, ztop, T)
    lbox(fb, axis, b, b + 0.5, nI, nI - o * 0.12, zc0 - 0.15, ztop, T)
    lbox(fb, axis, a - 0.5, b + 0.5, nI, nI - o * 0.12, ztop, ztop + 0.5, T)
    m = (a + b) / 2
    # panel 1 fixed on the outer track; panel 2 on the inner track is slid OPEN, stacked behind panel 1,
    # so players can walk through the right half (patio / balcony access)
    for k, (t0, t1, n0, n1) in enumerate(((a + 0.35, m + 0.4, c + o * 0.03, c + o * 0.27),
                                          (a + 0.35 + (0 if gap_open is None else (b - 0.35) - gap_open - (m + 0.4)), (m + 0.4) + (0 if gap_open is None else (b - 0.35) - gap_open - (m + 0.4)), c - o * 0.27, c - o * 0.03)), 1):
        pb = ob(f"Door_{tag}_Panel{k}")
        lbox(pb, axis, t0, t0 + 0.4, n0, n1, zc0, zh, T)
        lbox(pb, axis, t1 - 0.4, t1, n0, n1, zc0, zh, T)
        lbox(pb, axis, t0 + 0.4, t1 - 0.4, n0, n1, zc0, zc0 + 0.5, T)
        lbox(pb, axis, t0 + 0.4, t1 - 0.4, n0, n1, zh - 0.45, zh, T)
        g0, g1 = (c + o * 0.05, c + o * 0.25) if k == 1 else (c - o * 0.25, c - o * 0.05)
        glass(None, axis, t0 + 0.25, t1 - 0.25, g0, g1, zc0 + 0.35, zh - 0.3, name=f"{glass_prefix}_{k}")
        if k == 2:   # pull handle on both faces
            hn = n0 - o * 0.0
            lbox(pb, axis, t1 - 0.32, t1 - 0.18, c - o * 0.27, c - o * 0.42, zc0 + 3.2, zc0 + 4.6, "metal")
            lbox(pb, axis, t1 - 0.32, t1 - 0.18, c - o * 0.03, c + o * 0.08, zc0 + 3.2, zc0 + 4.6, "metal")


# ---------------------------------------------------------------- floors, slabs, ceilings
def floor_name(room, role):
    """Only carpeted floors are vacuum areas (dust lives on carpets + rugs); hard floors are plain Floor_*."""
    return f"CA_Vacuum_{room}" if role == "carpet" else f"Floor_{room}"


def build_floors():
    solid("Foundation", (-36.5, -10.5, 0.0), (44.5, 46.5, 1.0), "concrete")
    for name, (x0, x1, y0, y1, role) in ROOMS_G.items():
        solid(floor_name(name, role), (x0, y0, 1.0), (x1, y1, FG), role)
    sx0, sx1, sy0, sy1 = STAIR_OPEN
    for name, (x0, x1, y0, y1, role) in ROOMS_U.items():
        b = ob(floor_name(name, role))
        if name == "UpperHall":     # 4 boxes around the stair opening
            box(b, (x0, y0, 16.2), (x1, sy0, FU), role)
            box(b, (x0, sy1, 16.2), (x1, y1, FU), role)
            box(b, (x0, sy0, 16.2), (sx0, sy1, FU), role)
            box(b, (sx1, sy0, 16.2), (x1, sy1, FU), role)
        else:
            box(b, (x0, y0, 16.2), (x1, y1, FU), role)
    regions = [((-35.5, -9.5), (43.5, sy0)), ((-35.5, sy1), (43.5, 45.5)),
               ((-35.5, sy0), (sx0, sy1)), ((sx1, sy0), (43.5, sy1))]
    for i, ((x0, y0), (x1, y1)) in enumerate(regions, 1):
        solid(f"Ceiling_Ground_{i}", (x0, y0, CG), (x1, y1, 15.4), {"-z": "ceiling", "all": "trim"})
        solid(f"UpperSlab_{i}", (x0, y0, 15.4), (x1, y1, 16.2), "trim")
    solid("Ceiling_Upper", (-35.5, -9.5, CU), (43.5, 45.5, WALL_TOP), "ceiling")
    # open-plan beams between kitchen / dining / family
    solid("Beam_KitchenDining", (-2.4, 24.3, 14.0), (-1.6, 45.5, CG), "trim")
    solid("Beam_DiningFamily", (17.6, 24.3, 14.0), (18.4, 45.5, CG), "trim")
    # garage
    solid("CA_PressureWash_GarageFloor", (-70, -10, 0.0), (-36.5, 30, 0.6), "garage_floor")
    solid("Garage_Threshold", (GDOOR[0], -10.5, 0.0), (GDOOR[1], -10.0, 0.6), "garage_floor")
    solid("Garage_Ceiling", (-69.5, -9.5, 13.6), (-36.5, 29.5, 14.0), {"-z": "drywall", "all": "drywall"})


# ---------------------------------------------------------------- stairs + railings
RUN = 21 / 16
RISE = 0.95


SY0, SY1 = 12.3, 17.0        # stair runs along the wall at Y 12 (open gallery above it)


def build_stairs():
    for i in range(1, 17):
        x0, x1 = 12 + (i - 1) * RUN, 12 + i * RUN
        solid(f"Stair_Step_{i:02d}", (x0, SY0, FG), (x1, SY1, FG + RISE * i),
              {"+z": "stair_tread", "all": "trim"})
    sl = (16.8 - 2.55) / (31.6875 - 12)
    xc = 12 + (CG - 2.55) / sl
    sk = ob("Stair_Skirt")
    prism(sk, [(12, FG), (33, FG), (33, CG), (xc, CG), (12, 2.55)], lambda p, q, w: (p, w, q), SY1, SY1 + 0.15,
          lambda n: "trim")

    def zn(x):          # nosing line
        return 2.15 + (x - 12) * RISE / RUN

    o = SY1 - 20.0      # handrail parts were drawn for an open side at Y 20
    hr = ob("Stair_Handrail")
    box(hr, (12.05, 19.5 + o, FG), (12.65, 19.98 + o, 6.0), "rail")             # bottom newel
    box(hr, (11.95, 19.4 + o, 6.0), (12.75, 20.08 + o, 6.3), "rail")
    box(hr, (32.1, 19.5 + o, FU), (32.7, 19.98 + o, 20.2), "rail")              # top newel
    box(hr, (32.0, 19.4 + o, 20.2), (32.8, 20.08 + o, 20.5), "rail")
    rod(hr, (12.35, 19.74 + o, zn(12.35) + 3.0), (32.4, 19.74 + o, zn(32.1) + 3.0), 0.17, "rail")
    for i in range(1, 16):
        xm = 12 + (i - 0.5) * RUN
        for dx in (-0.33, 0.33):
            x = xm + dx
            if x < 12.75:
                continue
            box(hr, (x - 0.08, 19.66 + o, FG + RISE * i), (x + 0.08, 19.82 + o, zn(x) + 2.85), "trim")
    w = SY0 - 14.3      # wall rail parts were drawn for the wall face at Y 14.3
    wr = ob("Stair_WallRail")
    rod(wr, (12.6, 14.62 + w, zn(12.6) + 3.0), (31.5, 14.62 + w, zn(31.5) + 3.0), 0.14, "rail")
    for x in (14, 20, 26, 31):
        box(wr, (x - 0.08, 14.3 + w, zn(x) + 2.75), (x + 0.08, 14.6 + w, zn(x) + 2.9), "metal")

    # upstairs gallery railing: along the open (hall) side and the west end only; the north side of the
    # opening is the bedroom wall, so there is no narrow strip of floor there
    rb = ob("Stair_OpeningRailing")
    zt0, zt1, zb0, zb1 = 19.6, 19.9, 16.55, 16.75
    ry = STAIR_OPEN[3]
    posts = [(11.6, ry - 0.05), (11.6, SY0), (33.0, ry - 0.05), (22.3, ry - 0.05)]
    for (px, py) in posts:
        box(rb, (px, py, FU), (px + 0.4, py + 0.4, 20.15), "trim")
    rails = [((12.0, ry), (33.0, ry + 0.3), "x"),
             ((11.65, SY0 + 0.4), (11.95, ry), "y")]
    for (lo, hi, ax) in rails:
        box(rb, (lo[0], lo[1], zt0), (hi[0], hi[1], zt1), "rail")
        box(rb, (lo[0], lo[1] + 0.03 if ax == "x" else lo[1], zb0),
            (hi[0], hi[1] - 0.03 if ax == "x" else hi[1], zb1), "trim")
        L = (hi[0] - lo[0]) if ax == "x" else (hi[1] - lo[1])
        n = max(2, int(L / 0.9))
        for k in range(1, n):
            if ax == "x":
                x = lo[0] + L * k / n
                if abs(x - 22.5) < 0.4:
                    continue
                cy = (lo[1] + hi[1]) / 2
                box(rb, (x - 0.075, cy - 0.075, zb1), (x + 0.075, cy + 0.075, zt0), "trim")
            else:
                y = lo[1] + L * k / n
                cx = (lo[0] + hi[0]) / 2
                box(rb, (cx - 0.075, y - 0.075, zb1), (cx + 0.075, y + 0.075, zt0), "trim")


def railing(b, segs, z0, top=3.5):
    """segs: list of (lo(x,y), hi(x,y), axis) rail footprints; posts handled by caller."""
    zt1 = z0 + top
    zt0 = zt1 - 0.3
    for (lo, hi, ax) in segs:
        box(b, (lo[0], lo[1], zt0), (hi[0], hi[1], zt1), "trim")
        if ax == "x":
            box(b, (lo[0], lo[1] + 0.05, z0 + 0.15), (hi[0], hi[1] - 0.05, z0 + 0.35), "trim")
        else:
            box(b, (lo[0] + 0.05, lo[1], z0 + 0.15), (hi[0] - 0.05, hi[1], z0 + 0.35), "trim")
        L = (hi[0] - lo[0]) if ax == "x" else (hi[1] - lo[1])
        n = max(2, int(L / 0.9))
        for k in range(1, n):
            if ax == "x":
                x, cy = lo[0] + L * k / n, (lo[1] + hi[1]) / 2
                box(b, (x - 0.075, cy - 0.075, z0 + 0.35), (x + 0.075, cy + 0.075, zt0), "trim")
            else:
                y, cx = lo[1] + L * k / n, (lo[0] + hi[0]) / 2
                box(b, (cx - 0.075, y - 0.075, z0 + 0.35), (cx + 0.075, y + 0.075, zt0), "trim")


# ---------------------------------------------------------------- porch, balcony
PORCH_SLOPE = (15.0 - 12.6) / 10.5


def build_porch():
    solid("CA_PressureWash_Porch", (-10, -17.2, 0.0), (18, -10.5, 1.0), "porch")
    solid("Porch_Step_2", (-10, -18.6, 0.0), (18, -17.2, 0.767), "porch")
    solid("Porch_Step_1", (-10, -20.0, 0.0), (18, -18.6, 0.533), "porch")
    for tag, x in (("L", -8.7), ("R", 16.7)):
        b = ob(f"Porch_Post_{tag}")
        box(b, (x - 0.5, -16.8, 1.0), (x + 0.5, -15.8, 11.4), "trim")
        box(b, (x - 0.7, -17.0, 1.0), (x + 0.7, -15.6, 1.7), "trim")
        box(b, (x - 0.65, -16.95, 11.4), (x + 0.65, -15.65, 11.8), "trim")
    solid("Porch_Beam", (-10.0, -16.9, 11.8), (18.0, -15.7, 13.45), "trim")
    pr = ob("Porch_Roof")
    prism(pr, [(-10.5, 15.0), (-21.0, 12.6), (-21.0, 12.1), (-10.5, 14.5)],
          lambda p, q, w: (w, p, q), -11.0, 19.0, roof_paint())
    g = ob("Porch_Gutter")
    box(g, (-11.0, -21.6, 12.15), (19.0, -21.0, 12.65), {"+z": "gutter_in", "all": "gutter"})
    box(g, (18.4, -21.5, 1.0), (18.9, -21.0, 12.15), "gutter")         # downspout to the bed
    box(g, (18.4, -22.4, 1.0), (18.9, -21.5, 1.3), "gutter")


def build_balcony():
    solid("Balcony_Deck", (6, 46.5, 15.6), (36, 54, FU), {"+z": "deck", "all": "trim"})
    solid("Balcony_Beam", (6, 53.2, 14.8), (36, 54, 15.6), "trim")
    for tag, x in (("L", 6.0), ("M", 20.6), ("R", 35.2)):
        b = ob(f"Balcony_Post_{tag}")
        box(b, (x, 53.2, 0.0), (x + 0.8, 54.0, 14.8), "trim")
        box(b, (x - 0.15, 53.05, 0.0), (x + 0.95, 54.15, 0.6), "trim")
    rb = ob("Balcony_Railing")
    for (px, py) in ((6.0, 53.5), (35.5, 53.5), (20.75, 53.5), (6.0, 46.5), (35.5, 46.5)):
        box(rb, (px, py, FU), (px + 0.5, py + 0.5, FU + 3.7), "trim")
    railing(rb, [((6.5, 53.55), (35.5, 53.95), "x"), ((6.05, 47.0), (6.45, 53.5), "y"),
                 ((35.55, 47.0), (35.95, 53.5), "y")], FU)


# ---------------------------------------------------------------- exterior skin
E_EXP, T_THIN, T_BUTT = 1.0, 0.03, 0.17


def lap_piece(b, axis, plane, o, t0, t1, z0, z1):
    def tz(z, below=False):
        f = z - math.floor((z - (1e-9 if below else 0)) / E_EXP) * E_EXP
        if below and f < 1e-9:
            f = E_EXP
        return T_BUTT - (T_BUTT - T_THIN) * f / E_EXP
    pts = [(0.0, z0), (tz(z0), z0)]
    k = math.floor(z0 / E_EXP + 1e-9) + 1
    while k * E_EXP < z1 - 1e-6:
        zb = k * E_EXP
        if zb > z0 + 1e-6:
            pts += [(T_THIN, zb), (T_BUTT, zb)]
        k += 1
    pts += [(tz(z1, True), z1), (0.0, z1)]
    prism(b, pts, lambda p, q, w: W(axis, w, plane + o * p, q), t0, t1,
          lambda n: "siding_sh" if n.z < -0.5 else "siding")


def siding_face(name, axis, plane, o, t0, t1, z0, z1, holes):
    b = OBJS.get(name) or ob(name)
    cuts = sorted({t0, t1} | {min(max(h[0], t0), t1) for h in holes} | {min(max(h[1], t0), t1) for h in holes})
    cols = []
    for u0, u1 in zip(cuts, cuts[1:]):
        if u1 - u0 < 1e-6:
            continue
        um = (u0 + u1) / 2
        iv = [[z0, z1]]
        for (a, bb, zb, zt) in holes:
            if a < um < bb:
                nv = []
                for r0, r1 in iv:
                    if zt <= r0 or zb >= r1:
                        nv.append([r0, r1])
                        continue
                    if zb > r0:
                        nv.append([r0, zb])
                    if zt < r1:
                        nv.append([zt, r1])
                iv = nv
        iv = [tuple(r) for r in iv if r[1] - r[0] > 0.05]
        if cols and cols[-1][2] == iv and abs(cols[-1][1] - u0) < 1e-6:
            cols[-1][1] = u1
        else:
            cols.append([u0, u1, iv])
    for u0, u1, iv in cols:
        for za, zb in iv:
            lap_piece(b, axis, plane, o, u0, u1, za, zb)


def face_holes(axis, c, ground):
    hs = []
    for (room, ax, cc, o, a, b, (zb, zt), kind, fr, sh) in WINDOWS:
        if ax == axis and cc == c and ((zb < 15) == ground):
            hs.append((a - 0.3, b + 0.3, zb - 0.3, zt + 0.3))
    return hs


def build_skin():
    G, U = (1.4, 15.4), (16.6, 28.8)
    fr = face_holes("x", -10, True) + [(ENTRY[0] - 0.3, ENTRY[1] + 0.3, 0, ENTRY[3] + 0.3)]
    siding_face("Siding_Front_Ground", "x", -10.5, -1, -36.5, 44.5, *G, fr)
    siding_face("Siding_Front_Upper", "x", -10.5, -1, -36.5, 44.5, *U, face_holes("x", -10, False))
    bk = face_holes("x", 46, True) + [(PATIO[0] - 0.3, PATIO[1] + 0.3, 0, PATIO[3] + 0.3)]
    siding_face("Siding_Back_Ground", "x", 46.5, 1, -36.5, 44.5, *G, bk)
    siding_face("Siding_Back_Upper", "x", 46.5, 1, -36.5, 44.5, *U,
                face_holes("x", 46, False) + [(BALC[0] - 0.3, BALC[1] + 0.3, 0, BALC[3] + 0.3)])
    siding_face("Siding_Left_Ground", "y", -36.5, -1, 30.5, 46.5, *G, face_holes("y", -36, True))
    siding_face("Siding_Left_Ground", "y", -36.5, -1, -10.5, 30.5, 14.0, 15.4, [])
    siding_face("Siding_Left_Upper", "y", -36.5, -1, -10.5, 46.5, *U, face_holes("y", -36, False))
    siding_face("Siding_Right_Ground", "y", 44.5, 1, -10.5, 46.5, *G, face_holes("y", 44, True))
    siding_face("Siding_Right_Upper", "y", 44.5, 1, -10.5, 46.5, *U, face_holes("y", 44, False))
    gz = (1.4, 13.3)
    siding_face("Siding_Garage_Front", "x", -10.5, -1, -70.5, -36.5, *gz,
                [(GDOOR[0] - 0.3, GDOOR[1] + 0.3, 0, GDOOR[3] + 0.3)])
    siding_face("Siding_Garage_Back", "x", 30.5, 1, -70.5, -36.5, *gz, [])
    gh = [(a - 0.3, b + 0.3, zb - 0.3, zt + 0.3) for (r, ax, c, o, a, b, (zb, zt), k, f, s) in WINDOWS if r == "Garage"]
    siding_face("Siding_Garage_Left", "y", -70.5, -1, -10.5, 30.5, 1.4, 13.6, gh)

    def band(name, segs, z0, z1, out, col="trim"):
        b = ob(name)
        for (axis, plane, o, t0, t1) in segs:
            lbox(b, axis, t0, t1, plane, plane + o * out, z0, z1, col)
    F, Bk, L, R = ("x", -10.5, -1), ("x", 46.5, 1), ("y", -36.5, -1), ("y", 44.5, 1)
    GB, GL = ("x", 30.5, 1), ("y", -70.5, -1)
    wt = [F + (-70.8, GDOOR[0] - 0.6), F + (GDOOR[1] + 0.6, ENTRY[0] - 0.6), F + (ENTRY[1] + 0.6, 44.8),
          R + (-10.5, 46.5), Bk + (-36.8, PATIO[0] - 0.6), Bk + (PATIO[1] + 0.6, 44.8), L + (30.5, 46.5),
          GB + (-70.8, -36.8), GL + (-10.5, 30.5)]
    band("Trim_WaterTable", wt, 0.85, 1.4, 0.3)
    br = [F + (-70.72, GDOOR[0] - 0.3), F + (GDOOR[1] + 0.3, 44.72), R + (-10.5, 46.5), Bk + (-36.72, 44.72),
          L + (30.5, 46.5), GB + (-70.72, -36.72), GL + (-10.5, 30.5)]
    band("Foundation_Brick", br, 0.0, 0.9, 0.22, "brick")
    band("Trim_BellyBand", [F + (-36.8, 44.8), Bk + (-36.8, BALC[0] - 0.6), Bk + (BALC[1] + 0.6, 44.8),
                            L + (-10.5, 46.5), R + (-10.5, 46.5)], 15.4, 16.6, 0.3)
    band("Trim_Frieze", [F + (-36.8, 44.8), Bk + (-36.8, 44.8), L + (-10.5, 46.5), R + (-10.5, 46.5)],
         28.8, WALL_TOP, 0.3)
    band("Trim_GarageBand", [F + (-70.8, -36.85), GB + (-70.8, -36.8)], 13.3, 14.3, 0.3)

    cb = ob("Trim_CornerBoards")

    def corner(px, py, sx, sy, z0, z1, z0b=None):
        box(cb, (px - sx * 1.0, py, z0), (px + sx * 0.35, py + sy * 0.35, z1), "trim")
        box(cb, (px, py - sy * 1.0, z0b if z0b is not None else z0), (px + sx * 0.35, py, z1), "trim")
    corner(44.5, -10.5, 1, -1, 0.9, WALL_TOP)
    corner(44.5, 46.5, 1, 1, 0.9, WALL_TOP)
    corner(-36.5, 46.5, -1, 1, 0.9, WALL_TOP)
    corner(-36.5, -10.5, -1, -1, 0.9, WALL_TOP, z0b=15.0)
    corner(-70.5, -10.5, -1, -1, 0.9, 14.25)
    corner(-70.5, 30.5, -1, 1, 0.9, 14.25)
    box(cb, (-37.1, 30.5, 0.9), (-36.5, 31.1, 14.25), "trim")


# ---------------------------------------------------------------- roofs, gutters
def build_roofs():
    x0, x1, y0, y1 = -38.5, 46.5, -12.5, 48.5
    zb, zf = WALL_TOP, WALL_TOP + 0.5
    zr = zf + (y1 - y0) / 2 * 5 / 12
    ym = (y0 + y1) / 2
    xa, xb = x0 + (y1 - y0) / 2, x1 - (y1 - y0) / 2
    b = ob("Roof_Main")
    bm = b.bm
    P = [bm.verts.new(p) for p in ((x0, y0, zb), (x1, y0, zb), (x1, y1, zb), (x0, y1, zb),
                                     (x0, y0, zf), (x1, y0, zf), (x1, y1, zf), (x0, y1, zf),
                                     (xa, ym, zr), (xb, ym, zr))]
    fl = [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
          (4, 5, 9, 8), (5, 6, 9), (6, 7, 8, 9), (7, 4, 8)]
    nf = [bm.faces.new([P[i] for i in f]) for f in fl]
    bmesh.ops.recalc_face_normals(bm, faces=nf)
    pf = roof_paint()
    for f in nf:
        f.normal_update()
        f[b.col] = NAMES.index(pf(f.normal))
    rc = ob("Roof_Main_Ridges")
    rod(rc, (xa - 0.2, ym, zr), (xb + 0.2, ym, zr), 0.3, "ridge")
    for (cx, cy), (rx, ry) in (((x0, y0), (xa, ym)), ((x1, y0), (xb, ym)), ((x1, y1), (xb, ym)), ((x0, y1), (xa, ym))):
        rod(rc, (cx, cy, zf), (rx, ry, zr), 0.25, "ridge")
    # shingle courses: shallow steps across each slope (keeps the tris low, reads as asphalt courses)
    sc = ob("Roof_Main_Courses")
    k = 0
    for i in range(1, 14):
        f = i / 14
        z = zf + (zr - zf) * f
        dy = (ym - y0) * f
        ex0, ex1 = x0 + dy, x1 - dy
        fy0, fy1 = y0 + dy, y1 - dy
        e = 0.06
        # four slope strips: front, back, left, right (thin bars lying on the surface)
        rod(sc, (ex0, fy0, z), (ex1, fy0, z), e, "ridge")
        rod(sc, (ex0, fy1, z), (ex1, fy1, z), e, "ridge")
        rod(sc, (ex0, fy0, z), (ex0, fy1, z), e, "ridge")
        rod(sc, (ex1, fy0, z), (ex1, fy1, z), e, "ridge")
        k += 4

    # garage gable roof, ridge along Y at X -53
    gr = ob("Roof_Garage")
    m = lambda p, q, w: (p, w, q)
    prism(gr, [(-72.5, 13.1), (-53, 22.85), (-53, 22.25), (-72.5, 12.5)], m, -12.5, 32.5, roof_paint())
    prism(gr, [(-53, 22.85), (-36.5, 14.6), (-36.5, 14.0), (-53, 22.25)], m, -12.5, 32.5, roof_paint())
    grc = ob("Roof_Garage_Ridge")
    rod(grc, (-53, -12.6, 22.85), (-53, 32.6, 22.85), 0.3, "ridge")
    for tag, (y0g, y1g) in (("Front", (-10.5, -9.5)), ("Back", (29.5, 30.5))):
        gb = ob(f"Garage_Gable{tag}")
        prism(gb, [(-70.1, 14.0), (-36.5, 14.0), (-36.5, 14.3), (-53, 22.55)], m, y0g, y1g,
              lambda n: "siding" if abs(n.y) > 0.5 else "trim")
        # gable vent
        o = -1 if tag == "Front" else 1
        yv = y0g if o < 0 else y1g
        box(gb, (-55.0, yv, 17.0), (-51.0, yv + o * 0.2, 19.5), "trim")
        for zz in (17.5, 18.1, 18.7):
            box(gb, (-54.6, yv + o * 0.2, zz), (-51.4, yv + o * 0.3, zz + 0.25), "gutter_in")

    # gutters
    gm = ob("Gutters_Main")
    gc = {"+z": "gutter_in", "all": "gutter"}
    gz0, gz1 = 29.6, 30.4
    box(gm, (-39.1, -13.1, gz0), (47.1, -12.5, gz1), gc)
    box(gm, (-39.1, 48.5, gz0), (47.1, 49.1, gz1), gc)
    box(gm, (-39.1, -12.5, gz0), (-38.5, 48.5, gz1), gc)
    box(gm, (46.5, -12.5, gz0), (47.1, 48.5, gz1), gc)
    box(ob("Gutter_Garage"), (-73.1, -12.5, 12.5), (-72.5, 32.5, 13.0), gc)

    def downspout(name, vx, vy, z0, z1, conn, kick):
        b = ob(name)
        box(b, (vx[0], vy[0], z0), (vx[1], vy[1], z1), "gutter")
        if conn:
            box(b, conn[0], conn[1], "gutter")
        if kick:
            box(b, kick[0], kick[1], "gutter")
    downspout("Downspout_MainFR", (44.85, 45.35), (-8.9, -8.4), 0.6, 29.65,
              ((45.35, -8.9, 29.25), (46.8, -8.4, 29.65)), ((45.35, -8.9, 0.6), (46.3, -8.4, 1.0)))
    downspout("Downspout_MainBR", (44.85, 45.35), (44.4, 44.9), 0.6, 29.65,
              ((45.35, 44.4, 29.25), (46.8, 44.9, 29.65)), ((45.35, 44.4, 0.6), (46.3, 44.9, 1.0)))
    downspout("Downspout_MainBL", (-37.35, -36.85), (44.4, 44.9), 0.6, 29.65,
              ((-38.8, 44.4, 29.25), (-37.35, 44.9, 29.65)), ((-38.3, 44.4, 0.6), (-37.35, 44.9, 1.0)))
    downspout("Downspout_MainFL", (-37.35, -36.85), (-8.9, -8.4), 14.8, 29.65,
              ((-38.8, -8.9, 29.25), (-37.35, -8.4, 29.65)), None)
    downspout("Downspout_GarageF", (-71.35, -70.85), (-8.9, -8.4), 0.2, 12.7,
              ((-72.8, -8.9, 12.3), (-71.35, -8.4, 12.7)), ((-72.3, -8.9, 0.2), (-71.35, -8.4, 0.6)))
    downspout("Downspout_GarageB", (-71.35, -70.85), (28.9, 29.4), 0.2, 12.7,
              ((-72.8, 28.9, 12.3), (-71.35, 29.4, 12.7)), ((-72.3, 28.9, 0.2), (-71.35, 29.4, 0.6)))


# ---------------------------------------------------------------- garage door + lights
def build_garage_bits():
    a, b, z0, zt = GDOOR
    tr = ob("Garage_DoorTrim")
    lbox(tr, "x", a - 0.6, a, -10.5, -10.8, 0.0, zt, "trim")
    lbox(tr, "x", b, b + 0.6, -10.5, -10.8, 0.0, zt, "trim")
    lbox(tr, "x", a - 0.6, b + 0.6, -10.5, -10.8, zt, zt + 0.6, "trim")
    lbox(tr, "x", a, a + 0.15, -10.5, -9.5, 0.6, zt, "trim")
    lbox(tr, "x", b - 0.15, b, -10.5, -9.5, 0.6, zt, "trim")
    lbox(tr, "x", a, b, -10.5, -9.5, zt - 0.15, zt, "trim")
    # sectional door rolled up under the ceiling: 4 sections lying flat on the horizontal tracks
    d = ob("Garage_Door")
    y = -9.2
    for k in range(4):
        box(d, (a + 0.2, y, 12.05), (b - 0.2, y + 2.7, 12.35), {"-z": "garage_door", "+z": "garage_seam", "all": "garage_door"})
        for xx in (a + 0.2 + (b - a - 0.4) * j / 4 for j in range(1, 4)):
            box(d, (xx - 0.04, y + 0.3, 12.0), (xx + 0.04, y + 2.4, 12.05), "garage_seam")
        y += 2.75
    box(d, (a + 0.2, y - 0.05, 11.6), (b - 0.2, y + 0.25, 12.35), "garage_door")    # bottom rail + handle lip
    t = ob("Garage_DoorTracks")
    for x0 in (a - 0.35, b + 0.05):
        box(t, (x0, -9.45, 0.6), (x0 + 0.3, -9.15, 12.5), "metal")
        box(t, (x0, -9.45, 12.35), (x0 + 0.3, 2.4, 12.65), "metal")
        box(t, (x0, 2.1, 12.65), (x0 + 0.3, 2.4, 13.6), "metal")
    op = ob("Garage_Opener")
    box(op, (-54.0, 8.0, 12.2), (-52.0, 10.5, 13.0), "lamp")
    box(op, (-53.15, -9.3, 12.85), (-52.85, 8.0, 13.05), "metal")
    box(op, (-53.6, 9.0, 13.0), (-53.4, 9.2, 13.6), "metal")
    box(op, (-52.6, 9.0, 13.0), (-52.4, 9.2, 13.6), "metal")
    gl = ob("Light_GarageCeiling")
    box(gl, (-55.5, 14.0, 13.35), (-50.5, 16.0, 13.6), "metal")
    box(gl, (-55.3, 14.2, 13.2), (-50.7, 15.8, 13.35), "light")


def lantern(name, axis, plane, o, tc, zc):
    b = ob(name)
    lbox(b, axis, tc - 0.3, tc + 0.3, plane - o * 0.0, plane + o * 0.25, zc - 1.2, zc + 1.2, "lamp")
    lbox(b, axis, tc - 0.08, tc + 0.08, plane + o * 0.25, plane + o * 0.45, zc + 0.3, zc + 0.5, "lamp")
    n0, n1 = plane + o * 0.45, plane + o * 1.25
    lbox(b, axis, tc - 0.5, tc + 0.5, n0, n1, zc - 1.0, zc - 0.75, "lamp")
    lbox(b, axis, tc - 0.4, tc + 0.4, n0 + o * 0.1, n1 - o * 0.1, zc - 0.75, zc + 0.75, "light")
    for dt in (-0.42, 0.34):
        for dn in (0.0, 0.72):
            lbox(b, axis, tc + dt, tc + dt + 0.08, n0 + o * dn, n0 + o * (dn + 0.08), zc - 0.75, zc + 0.75, "lamp")
    lbox(b, axis, tc - 0.55, tc + 0.55, n0 - o * 0.05, n1 + o * 0.05, zc + 0.75, zc + 0.95, "lamp")
    lbox(b, axis, tc - 0.2, tc + 0.2, n0 + o * 0.2, n1 - o * 0.2, zc + 0.95, zc + 1.2, "lamp")


CEILING_LIGHTS = {   # name: (x, y, ceiling z)  (kitchen + dining have pendants in the furniture model)
    "Office": (-22, 1, CG), "Foyer": (2, 1, CG), "Living": (28, 1, CG), "Laundry": (-29, 18, CG),
    "HalfBath": (-17, 18, CG), "Pantry": (-8, 18, CG), "Hall": (4, 18, CG), "StairHall": (38, 20.5, CG),
    "Family": (31, 35, CG), "Garage": (-62, 20, 13.6),
    "Bedroom2": (-20, 1, CU), "Bathroom2": (4, 1, CU), "Bedroom3": (28, 1, CU), "UpperHall_W": (-14, 18, CU),
    "UpperHall_E": (38, 18, CU), "Stairwell": (22.5, 14.8, CU), "MasterBath": (-25, 35, CU),
    "WalkInCloset": (-8, 35, CU), "MasterBedroom": (21, 35, CU),
}


def ceiling_light(name, x, y, zc, r=1.25):
    def ring(rad):
        return [(rad * math.cos(math.radians(22.5 + 45 * k)), rad * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    m = lambda p, q, w: (x + p, y + q, w)
    b = ob(f"Light_Ceiling_{name}")
    prism(b, ring(r), m, zc - 0.15, zc, lambda n: "trim")                 # white canopy
    prism(b, ring(r * 0.95), m, zc - 0.22, zc - 0.15, lambda n: "brass")  # thin brass band
    g = ob(f"Light_Ceiling_{name}_Glow")                                   # diffuser (Neon in Studio)
    prism(g, ring(r * 0.85), m, zc - 0.55, zc - 0.22, lambda n: "light")
    prism(g, ring(r * 0.55), m, zc - 0.68, zc - 0.55, lambda n: "light")


def build_lights():
    for n, (x, y, zc) in CEILING_LIGHTS.items():
        ceiling_light(n, x, y, zc, 1.6 if n in ("Living", "Family", "MasterBedroom", "Garage") else 1.25)
    lantern("Light_Porch_L", "x", -10.5, -1, -6.4, 7.6)
    lantern("Light_Porch_R", "x", -10.5, -1, 10.2, 7.6)
    lantern("Light_Garage_L", "x", -10.5, -1, -68.3, 8.6)
    lantern("Light_Garage_R", "x", -10.5, -1, -38.2, 8.6)
    pc = ob("Light_PorchCeiling")
    y = -14.0
    zu = 15.0 - (-10.5 - y) * PORCH_SLOPE - 0.5
    box(pc, (1.9, y - 0.1, 12.6), (2.1, y + 0.1, zu + 0.1), "lamp")
    box(pc, (1.4, y - 0.6, 11.4), (2.6, y + 0.6, 11.65), "lamp")
    box(pc, (1.5, y - 0.5, 11.65), (2.5, y + 0.5, 12.45), "light")
    box(pc, (1.35, y - 0.65, 12.45), (2.65, y + 0.65, 12.65), "lamp")


# ---------------------------------------------------------------- materials / objects
def R(d):
    return math.radians(d)


def make_palette():
    res = GRID * CELL
    img = bpy.data.images.new("HouseShellPalette", res, res, alpha=False)
    px = [0.0] * (res * res * 4)
    for i, n in enumerate(NAMES):
        c = hexrgb(PAL[n][0])
        cx, cy = i % GRID, i // GRID
        for y in range(res - (cy + 1) * CELL, res - cy * CELL):
            for x in range(cx * CELL, cx * CELL + CELL):
                o = (y * res + x) * 4
                px[o:o + 4] = [c[0], c[1], c[2], 1.0]
    img.pixels = px
    img.filepath_raw = os.path.join(OUT, "HouseShellPalette.png")
    img.file_format = "PNG"
    img.save()
    img.pack()
    m = bpy.data.materials.new("HouseShellPalette")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.8
    return m


def finish(name, b, mat):
    bm = b.bm
    if not bm.faces:
        bm.free()
        return None
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        u = cell_uv(f[b.col])
        for l in f.loops:
            l[uv].uv = u
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = False
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- checks / export
def bounds(o):
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    mn = Vector([min(v[k] for v in vs) for k in range(3)])
    mx = Vector([max(v[k] for v in vs) for k in range(3)])
    return mn, mx


def run_checks(info):
    errs = []
    for rooms, z0, z1 in ((ROOMS_G, 1.0, FG), (ROOMS_U, 16.2, FU)):
        for name, (x0, x1, y0, y1, role) in rooms.items():
            e = info.get(floor_name(name, role))
            if not e:
                errs.append("missing floor " + name)
                continue
            mn, mx = e["min"], e["max"]
            if abs(mn[2] - z0) > 1e-3 or abs(mx[2] - z1) > 1e-3:
                errs.append(f"floor {name} Z {mn[2]}..{mx[2]}")
            if max(abs(mn[0] - x0), abs(mx[0] - x1), abs(mn[1] - y0), abs(mx[1] - y1)) > 1e-3:
                errs.append(f"floor {name} XY {mn[:2]} {mx[:2]}")
    rooms_w = {w[0] for w in WINDOWS}
    for r in rooms_w:
        if not any(n.startswith(f"Glass_{r}_") for n in info):
            errs.append("no glass for " + r)
    for n in ("Glass_PatioDoor_1", "Glass_PatioDoor_2", "Glass_BalconyDoor_1", "Glass_BalconyDoor_2",
              "CA_PressureWash_Porch", "CA_PressureWash_GarageFloor"):
        if n not in info:
            errs.append("missing " + n)
    for n, e in info.items():
        if e["tris"] >= 10000:
            errs.append(f"{n} has {e['tris']} tris")
        if e["min"][2] < -1e-4:
            errs.append(f"{n} below ground {e['min'][2]}")
        if n.startswith("Glass_"):
            th = min(e["max"][k] - e["min"][k] for k in range(3))
            if abs(th - 0.2) > 1e-3:
                errs.append(f"{n} thickness {th}")
    # doorways must be at least the spec size (6 x 9, front 7 x 10)
    for (name, axis, c, th, a, b, f, ht, kind, leaf, cwa, cwb) in DOORS:
        if b - a < 5.9 or ht < 9:
            errs.append(f"door {name} opening {b - a:.2f} x {ht}")
    return errs


# ---------------------------------------------------------------- textured walls (per-room finishes)
# Wall meshes use their own material: a 4x4 atlas of tiling finishes (256 px = 8 studs per tile).
# Faces are cut on a world 8-stud grid so each piece maps onto one whole tile (true-scale tiling).
WT, WTILE, WGRID = 8.0, 256, 4
WALL_TILES = ["plaster_white", "plaster_greige", "plaster_sage", "plaster_blue",
              "plaster_yellow", "plaster_blush", "wallpaper_stripe", "wallpaper_dots",
              "subway_tile", "drywall", "ext_core", "trim_white",
              "plaster_green", "plaster_lav", "spare1", "spare2"]
ROOM_FINISH = {
    # ground
    "Office": "plaster_green", "Foyer": "plaster_greige", "Living": "plaster_white", "Laundry": "subway_tile",
    "HalfBath": "wallpaper_dots", "Pantry": "plaster_white", "Hall": "plaster_greige", "StairHall": "plaster_greige",
    "Kitchen": "plaster_yellow", "Dining": "plaster_blush", "Family": "plaster_white",
    # upper
    "Bedroom2": "plaster_blue", "Bathroom2": "subway_tile", "Bedroom3": "wallpaper_stripe",
    "UpperHall": "plaster_greige", "MasterBath": "subway_tile", "WalkInCloset": "plaster_white",
    "MasterBedroom": "plaster_sage",
}


def make_wall_atlas():
    import numpy as np
    rng = np.random.default_rng(5)
    S = WTILE

    def blur(a, r):
        for ax in (0, 1):
            acc = np.zeros_like(a)
            for d in range(-r, r + 1):
                acc += np.roll(a, d, axis=ax)
            a = acc / (2 * r + 1)
        return a

    def plaster(hexc, amt=0.045):
        base = np.array(hexrgb(hexc))
        n = blur(rng.standard_normal((S, S)), 6) * 2.2 + blur(rng.standard_normal((S, S)), 1) * 0.6
        n = n / (np.abs(n).max() + 1e-6)
        return np.clip(base[None, None, :] * (1 + amt * n[..., None]), 0, 1)

    def stripes():
        t = plaster("EFE8D8", 0.03)
        x = np.arange(S) % 32
        band = (x >= 6) & (x < 16)
        sage = np.array(hexrgb("AEBBA2"))
        t[:, band] = t[:, band] * 0.15 + sage * 0.85
        thin = (x == 22) | (x == 23)
        t[:, thin] = t[:, thin] * 0.4 + np.array(hexrgb("C9B58A")) * 0.6
        return t

    def dots():
        t = plaster("F2ECDD", 0.03)
        yy, xx = np.mgrid[0:S, 0:S]
        for oy, ox in ((16, 16), (0, 0)):
            dy = ((yy - oy) % 32) - 16
            dx = ((xx - ox) % 32) - 16
            m = dy * dy + dx * dx <= 16
            t[m] = np.array(hexrgb("3E5A73"))
        return t

    def subway():
        t = np.zeros((S, S, 3))
        yy, xx = np.mgrid[0:S, 0:S]
        row = yy // 16
        xo = (xx + (row % 2) * 16) % 32
        tile_id = row * 100 + (xx + (row % 2) * 16) // 32
        shade = 0.97 + 0.03 * np.sin(tile_id * 12.9898) ** 2
        t[:] = np.array(hexrgb("F4F4F1"))[None, None, :] * shade[..., None]
        grout = ((yy % 16) < 2) | (xo < 2)
        t[grout] = np.array(hexrgb("B9BBB8"))
        return t

    def drywall():
        t = plaster("E6E2DA", 0.03)
        x = np.arange(S)
        seam = (x % 128 < 3)
        t[:, seam] *= 0.96
        return t

    tiles = {
        "plaster_white": plaster("F1ECE2"), "plaster_greige": plaster("D8CEBF"), "plaster_sage": plaster("BCC6B0"),
        "plaster_blue": plaster("C3CFD8"), "plaster_yellow": plaster("EEE1B6"), "plaster_blush": plaster("E6CDC2"),
        "wallpaper_stripe": stripes(), "wallpaper_dots": dots(), "subway_tile": subway(), "drywall": drywall(),
        "ext_core": plaster("9AA694", 0.02), "trim_white": plaster("F7F7F4", 0.01),
        "plaster_green": plaster("A7B59B"), "plaster_lav": plaster("D3CCDD"),
        "spare1": plaster("F1ECE2"), "spare2": plaster("F1ECE2"),
    }
    R = WTILE * WGRID
    img_a = np.ones((R, R, 4))
    for i, n in enumerate(WALL_TILES):
        cx, cy = i % WGRID, i // WGRID
        y0 = R - (cy + 1) * S       # Blender images start at the bottom row
        img_a[y0:y0 + S, cx * S:(cx + 1) * S, :3] = tiles[n][::-1]
    img = bpy.data.images.new("HouseWallAtlas", R, R, alpha=False)
    img.pixels = img_a.ravel().tolist()
    img.filepath_raw = os.path.join(OUT, "HouseWallAtlas.png")
    img.file_format = "PNG"
    img.save()
    img.pack()
    m = bpy.data.materials.new("HouseWallAtlas")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    return m


def is_textured_wall(name):
    return name.startswith("Wall_") or name == "Stair_Skirt"


def room_at(x, y, z):
    if -70 <= x <= -36.5 and -10 <= y <= 30 and z < 14:
        return "Garage"
    rooms = ROOMS_G if z < 15.4 else ROOMS_U
    for n, (x0, x1, y0, y1, _r) in rooms.items():
        if x0 <= x <= x1 and y0 <= y <= y1:
            return n
    return None


def finish_wall(name, b, mat):
    bm = b.bm
    if not bm.faces:
        bm.free()
        return None
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # cut on the 8-stud world grid
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    # plus every room boundary, so a long face shared by two rooms gets each room's finish
    bx = {r[0] for r in list(ROOMS_G.values()) + list(ROOMS_U.values())} | {r[1] for r in list(ROOMS_G.values()) + list(ROOMS_U.values())}
    by = {r[2] for r in list(ROOMS_G.values()) + list(ROOMS_U.values())} | {r[3] for r in list(ROOMS_G.values()) + list(ROOMS_U.values())}
    for axis, lo, hi in ((0, min(xs), max(xs)), (1, min(ys), max(ys)), (2, min(zs), max(zs))):
        planes = set()
        k = math.floor(lo / WT) + 1
        while k * WT < hi - 1e-4:
            planes.add(k * WT)
            k += 1
        planes |= {v for v in (bx if axis == 0 else by if axis == 1 else set()) if lo + 1e-4 < v < hi - 1e-4}
        for pv in sorted(planes):
            co = [0, 0, 0]; co[axis] = pv
            no = [0, 0, 0]; no[axis] = 1
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
    # remember each face's tile before cutting (cut pieces inherit the face layer)
    for f in bm.faces:
        f.normal_update()
        role = NAMES[f[b.col]]
        c, n = f.calc_center_median(), f.normal
        if abs(n.z) > 0.5:
            tile = "trim_white"
        elif role == "wall_ext":
            tile = "ext_core"
        elif role == "drywall":
            tile = "drywall"
        else:
            p = c + n * 0.6
            r = room_at(p.x, p.y, p.z)
            tile = ROOM_FINISH.get(r, "drywall" if r == "Garage" else "plaster_white")
        f[b.col] = WALL_TILES.index(tile)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    uv = bm.loops.layers.uv.new("UVMap")
    inset = 2.0 / WTILE
    for f in bm.faces:
        f.normal_update()
        n = f.normal
        c = f.calc_center_median()
        if abs(n.x) > 0.5:
            ua, va = 1, 2
        elif abs(n.y) > 0.5:
            ua, va = 0, 2
        else:
            ua, va = 0, 1
        cu, cv = math.floor(c[ua] / WT), math.floor(c[va] / WT)
        i = f[b.col]
        tx, ty = i % WGRID, i // WGRID
        for l in f.loops:
            fu = (l.vert.co[ua] / WT) - cu
            fv = (l.vert.co[va] / WT) - cv
            fu = min(max(fu, 0.0), 1.0) * (1 - 2 * inset) + inset
            fv = min(max(fv, 0.0), 1.0) * (1 - 2 * inset) + inset
            l[uv].uv = ((tx + fu) / WGRID, 1 - (ty + 1 - fv) / WGRID)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = False
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = make_palette()
    wall_mat = make_wall_atlas()
    build_walls()
    build_doors()
    build_windows()
    build_entry()
    slider("Patio", "Glass_PatioDoor", "x", 46, 1, PATIO, FG, gap_open=3.4)   # ajar to the garden
    slider("Balcony", "Glass_BalconyDoor", "x", 46, 1, BALC, FU)
    build_floors()
    build_stairs()
    build_porch()
    build_balcony()
    build_skin()
    build_roofs()
    build_garage_bits()
    build_lights()

    objs = []
    for name, b in OBJS.items():
        o = finish_wall(name, b, wall_mat) if is_textured_wall(name) else finish(name, b, mat)
        if o is None:
            print("EMPTY (skipped):", name)
            continue
        objs.append(o)
    bpy.context.view_layer.update()

    data = {"_palette": {k: {"hex": "#" + v[0], "material": v[1]} for k, v in PAL.items()}}
    info = {}
    total = 0
    for o in objs:
        mn, mx = bounds(o)
        me = o.data
        tris = len(me.polygons)
        total += tris
        uvl = me.uv_layers.active
        area = {}
        if is_textured_wall(o.name):
            area = {"wall": 1.0}     # wall atlas (HouseWallAtlas.png), not the palette
        else:
            for p in me.polygons:
                u, v = uvl.data[p.loop_start].uv
                role = NAMES[int(u * GRID) + int((1 - v) * GRID) * GRID]
                area[role] = area.get(role, 0) + p.area
        dom = max(area, key=area.get)
        info[o.name] = {"tris": tris, "min": [round(c, 4) for c in mn], "max": [round(c, 4) for c in mx],
                        "material": "Plaster" if is_textured_wall(o.name) else PAL[dom][1], "main_role": dom,
                        "roles": sorted(area), "texture": "HouseWallAtlas" if is_textured_wall(o.name) else "HouseShellPalette"}
    print(f"OBJECTS {len(objs)}  TOTAL tris {total}")
    errs = run_checks(info)
    for e in errs:
        print("CHECK FAIL:", e)
    print("CHECKS", "OK" if not errs else f"{len(errs)} FAILED")
    data.update(info)
    data["_points"] = {
        "total_tris": total, "objects": len(objs),
        "_note": "Blender coords: 1 unit = 1 stud, front/street -Y, Z up, Z 0 = baseplate top. Modelled in place. "
                 "CA_* = cleaning areas, Glass_* = window panes (tag Window), Wall_* / CA_Vacuum_* / Ceiling_* / "
                 "UpperSlab_* / Stair_Step_* are axis-aligned boxes (collision).",
    }
    with open(os.path.join(OUT, "HouseShell_parts.json"), "w") as f:
        json.dump(data, f, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "HouseShell.blend"))
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "HouseShell.glb"), export_format="GLB",
                              use_selection=True, export_apply=True, export_yup=True,
                              export_image_format="AUTO")


main()
