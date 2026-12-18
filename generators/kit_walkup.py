"""Prewar walk-up shell kit (category KitWalkup): the inside of a cheap 5-storey NYC brick walk-up (map Apt 3F).
Plaster walls with tall painted baseboards and picture rails, two-tone corridor walls, thick painted door casings,
deep window reveals with a wooden stool, subway tile wainscot, worn oak / checker vinyl / hex mosaic floors, plaster
ceilings. Only the interior is ever seen.

Brief
- Seen from inside rooms and the corridor at standing height (avatar ~5), 3-20 studs away. Read: cream plaster,
  a tall (8") painted baseboard with a moulded cap and shoe, a picture rail 1.6 below the ceiling, fat rounded
  casings with plinth blocks (many coats of paint), oxblood wainscot paint + chair rail in the corridor.
- Scale: 1 ft = 1.5 studs (Apt 3F). Floor top (= wall base) z 0, ceiling 13.5, doorways 10 tall, window sill 3.75,
  head 10.5. Interior walls 1.0 thick, exterior / party walls 1.5 thick, centred on the wall line y = 0, front = -Y,
  pivot = wall line at the base, lengths wall line to wall line, chain at (L1 + L2) / 2.
- Plain runs (WalkupWall*) are uniform along X (no vertical features), so they may be stretched x0.5-x2 along X.
  Door heads, cased opening, window walls, corner posts, wainscot (fixed lengths 3 / 6 / 12, vertical tile joints)
  and the patterned floors (vinyl, hex) are NOT for stretching; the oak floor stretches along X (strips run along X).
- Trim heights shared by every wall piece: baseboard 0 .. 1.0 (shoe 0.16 proud, board 0.09, cap 0.13), chair rail
  (corridor face) 4.25 .. 4.5, picture rail 11.64 .. 11.9 (0.115 proud). Casings 0.7 wide, 0.145 proud, plinth
  blocks 0 .. 1.2 (0.2 proud) so baseboards die into them.
- Budgets: walls <= 600, door heads <= 1,200, wainscot 12 ~3,600 (tile reliefs), floors <= 1,300.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Asset, Library  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "wk_plaster": ("ECE4CF", 0.85, 0.0, "SmoothPlastic", 0),     # cream painted plaster (recolour per room)
    "wk_trim": ("EDE5CC", 0.4, 0.0, "SmoothPlastic", 0),         # yellowed off-white gloss trim, many coats
    "wk_hall_low": ("5C2A24", 0.5, 0.0, "SmoothPlastic", 0),     # oxblood corridor wainscot paint
    "wk_hall_up": ("D6C6A2", 0.75, 0.0, "SmoothPlastic", 0),     # beige corridor upper paint
    "wk_hall_trim": ("3B271C", 0.4, 0.0, "SmoothPlastic", 0),    # dark brown corridor baseboard / chair rail
    "wk_ceiling": ("F1ECDF", 0.85, 0.0, "SmoothPlastic", 0),     # painted plaster ceiling
    "wk_sill_stone": ("B9B2A3", 0.9, 0.0, "SmoothPlastic", 0),   # outside window sill (never seen)
    "wk_oak": ("8C6238", 0.55, 0.0, "SmoothPlastic", 0),         # worn dark-honey oak strip
    "wk_oak_gap": ("47301D", 0.8, 0.0, "SmoothPlastic", 0),      # strip grooves
    "wk_vinyl_cream": ("D9CFB4", 0.5, 0.0, "SmoothPlastic", 0),  # faded cream vinyl tile
    "wk_vinyl_dark": ("34312E", 0.5, 0.0, "SmoothPlastic", 0),   # faded black vinyl tile
    "wk_vinyl_base": ("6E6A63", 0.8, 0.0, "SmoothPlastic", 0),   # seams / underlay
    "wk_hex_white": ("ECEBE5", 0.3, 0.0, "SmoothPlastic", 0),    # white hex mosaic
    "wk_hex_black": ("2B2B2A", 0.3, 0.0, "SmoothPlastic", 0),    # black hex border
    "wk_hex_grey": ("8C8E8E", 0.35, 0.0, "SmoothPlastic", 0),    # grey hex field (corridor)
    "wk_grout": ("A9A69D", 0.9, 0.0, "SmoothPlastic", 0),        # grout
    "wk_subway": ("F2F1EA", 0.2, 0.0, "SmoothPlastic", 0),       # glossy white subway tile
})

CAT = "KitWalkup"
PCD = "PreciseConvexDecomposition"
H = 13.5                    # floor top to ceiling
SKIN = 0.04
BB_TOP = 1.0
CR_TOP = 4.5                # chair rail top (corridor)
PAINT_SPLIT = 4.32          # wainscot / upper paint split, hidden under the chair rail
PR_TOP = 11.9               # picture rail top (1.6 below the ceiling)
DOOR_H = 10.0
CW = 0.7                    # casing width
PLINTH = 1.2
SILL, HEAD = 3.75, 10.5
STOOL_T = 0.12


# ------------------------------------------------------------------ fuse kept parts that share a role
def fuse_kept(asset):
    groups = {}
    for ob in asset.parts:
        if ob["keep"]:
            groups.setdefault(ob.name.split(".")[0], []).append(ob)
    for name, obs in groups.items():
        sws = {o["swatch"] for o in obs}
        if len(sws) > 1:
            raise ValueError(f"kept role {name} mixes swatches {sws}")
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
def ext(a, role, prof, t0, t1, swatch, axis="x", keep=False, collide=True):
    """Extrude a closed 2D profile from t0 to t1 along axis ((y, z) for x, (x, z) for y, (x, y) for z)."""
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


def box(a, role, lo, hi, swatch, keep=False, collide=True):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    return ext(a, role, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, swatch, keep=keep, collide=collide)


def rects_minus(x0, x1, z0, z1, holes):
    """Rectangle [x0,x1] x [z0,z1] minus holes (hx0, hx1, hz0, hz1) -> rectangles."""
    xs = sorted({x0, x1} | {min(max(h[i], x0), x1) for h in holes for i in (0, 1)})
    out = []
    for a_, b_ in zip(xs, xs[1:]):
        if b_ - a_ < 1e-6:
            continue
        m = (a_ + b_) / 2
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
        out += [(a_, b_, r0, r1) for r0, r1 in iv if r1 - r0 > 1e-4]
    return out


def on_face(prof, half, side):
    """Trim profile given as (d = distance out of the face, z) -> (y, z) on the face at |y| = half, side -1 / +1."""
    return [(side * (half + d), z) for d, z in prof]


# ------------------------------------------------------------------ trim profiles (d out of the face, z)
BASEBOARD = [(-0.03, 0.0), (0.16, 0.0), (0.155, 0.03), (0.14, 0.06), (0.115, 0.083), (0.09, 0.095),
             (0.09, 0.84), (0.11, 0.86), (0.128, 0.885), (0.13, 0.915), (0.118, 0.945), (0.09, 0.97),
             (0.05, 0.988), (0.02, BB_TOP), (-0.03, BB_TOP)]


def rail(top, depth, height):
    """Rounded nosed rail (picture rail / chair rail) with its top at z = top."""
    b = top - height
    return [(-0.03, b), (0.02, b), (depth * 0.55, b + height * 0.1), (depth * 0.85, b + height * 0.3),
            (depth, b + height * 0.52), (depth * 0.94, b + height * 0.72), (depth * 0.72, b + height * 0.88),
            (depth * 0.4, top), (-0.03, top)]


PICTURE = rail(PR_TOP, 0.115, 0.26)
CHAIR = rail(CR_TOP, 0.12, 0.25)


def casing_prof(w, d):
    """Flat casing cross-section (u across the width 0..w, d proud) with paint-rounded edges."""
    return [(0, -0.03), (0, d - 0.055), (0.015, d - 0.02), (0.05, d), (w - 0.05, d), (w - 0.015, d - 0.02),
            (w, d - 0.055), (w, -0.03)]


def head_cap(z0, d):
    """Small cap moulding on top of a head casing (d out of the face, z)."""
    return [(-0.03, z0), (d, z0), (d + 0.015, z0 + 0.03), (d + 0.005, z0 + 0.07), (d - 0.025, z0 + 0.1),
            (d - 0.03, z0 + 0.13), (d - 0.06, z0 + 0.15), (-0.03, z0 + 0.15)]


def trim_run(a, prof, half, side, x0, x1, sw, role="Trim"):
    ext(a, role, on_face(prof, half, side), x0, x1, sw, collide=False)


# ------------------------------------------------------------------ walls
def wall(a, L, t, front="plaster", back="plaster", holes=(), x0=None, x1=None, z0=0.0, z1=H, trims=True):
    """Wall slab L long (or x0..x1), t thick, from z0 to z1, faces: front (-Y) 'plaster' | 'hall', back (+Y)
    'plaster' | 'brick'. Kept skins: PlasterFront / PaintLower + PaintUpper on -Y, PlasterBack on +Y."""
    x0 = -L / 2 if x0 is None else x0
    x1 = L / 2 if x1 is None else x1
    h = t / 2
    for xa, xb, za, zb in rects_minus(x0, x1, z0, z1, holes):
        box(a, "Core", (xa, -h + 0.03, za), (xb, h - 0.03, zb), "wk_plaster")
    # front skin
    if front == "hall":
        bands = [("PaintLower", z0, min(z1, PAINT_SPLIT), "wk_hall_low"),
                 ("PaintUpper", max(z0, PAINT_SPLIT), z1, "wk_hall_up")]
    else:
        bands = [("PlasterFront", z0, z1, "wk_plaster")]
    for role, za0, zb0, sw in bands:
        if zb0 - za0 < 1e-4:
            continue
        for xa, xb, za, zb in rects_minus(x0, x1, za0, zb0, holes):
            box(a, role, (xa, -h, za), (xb, -h + SKIN, zb), sw, keep=True)
    # back skin
    for xa, xb, za, zb in rects_minus(x0, x1, z0, z1, holes):
        if back == "brick":
            box(a, "Brick", (xa, h - SKIN, za), (xb, h, zb), "brick")
        else:
            box(a, "PlasterBack", (xa, h - SKIN, za), (xb, h, zb), "wk_plaster", keep=True)
    if not trims:
        return
    if z0 < 0.01:
        trim_run(a, BASEBOARD, h, -1, x0, x1, "wk_hall_trim" if front == "hall" else "wk_trim")
        if back != "brick":
            trim_run(a, BASEBOARD, h, 1, x0, x1, "wk_trim")
    if front == "hall" and z0 < CR_TOP - 0.25:
        trim_run(a, CHAIR, h, -1, x0, x1, "wk_hall_trim")
    if z1 > PR_TOP - 0.01:
        trim_run(a, PICTURE, h, -1, x0, x1, "wk_trim")
        if back != "brick":
            trim_run(a, PICTURE, h, 1, x0, x1, "wk_trim")


def door_head(a, w, t, front="plaster"):
    """Wall above a w-wide doorway (z 10 .. 13.5, x +-w/2) with casings + plinths on both faces and jamb linings.
    Pivot = bottom centre of the opening on the wall line."""
    h = t / 2
    wall(a, w, t, front=front, z0=DOOR_H, z1=H)
    # jamb linings: cover the cut ends of the neighbouring walls and the underside of the head
    for s in (-1, 1):
        xa, xb = sorted((s * (w / 2 - 0.02), s * (w / 2 + 0.03)))
        box(a, "Jamb", (xa, -h + 0.01, 0.0), (xb, h - 0.01, DOOR_H + 0.03), "wk_trim", collide=False)
    box(a, "Jamb", (-w / 2 + 0.01, -h + 0.01, DOOR_H - 0.02), (w / 2 - 0.01, h - 0.01, DOOR_H + 0.03), "wk_trim",
        collide=False)
    for side in (-1, 1):
        casing_set(a, w, h, side, 0.0, DOOR_H, plinth=True)


def casing_set(a, w, h, side, zb, zt, plinth):
    """Two legs from zb (or the plinth top) to zt, head casing + cap above zt, on the face at |y| = h."""
    xin = w / 2 - 0.03                       # casing laps 0.03 past the jamb face
    leg_b = PLINTH if plinth else zb - 0.01
    prof = casing_prof(CW, 0.145)
    for s in (-1, 1):
        pts = [(s * (xin + u), side * (h + d)) for u, d in prof]
        ext(a, "Casing", pts, leg_b, zt + 0.02, "wk_trim", axis="z", collide=False)
        if plinth:
            xa, xb = sorted((s * (xin - 0.02), s * (xin + CW + 0.02)))
            ya, yb = sorted((side * (h - 0.03), side * (h + 0.2)))
            a.rbox("Plinth", (xa, ya, 0.0), (xb, yb, PLINTH), "wk_trim", bev=0.03, seg=1)
            a.parts[-1]["collide"] = False
    hx = xin + CW + 0.04
    hz0 = zt - 0.03
    hp = [(side * (h + d), hz0 + u) for u, d in casing_prof(CW, 0.16)]
    ext(a, "Casing", hp, -hx, hx, "wk_trim", collide=False)
    ext(a, "Casing", on_face(head_cap(hz0 + CW - 0.01, 0.2), h, side), -hx - 0.03, hx + 0.03, "wk_trim",
        collide=False)


def window_wall(a, ow, t=1.5):
    """Exterior wall piece ow + 1.5 wide with an ow x 6.75 opening (sill 3.75, head 10.5). Room face = -Y (front):
    plaster, baseboard, picture rail, casings, deep stool with an apron. Back (+Y, outside) plain brick."""
    W = ow + 1.5
    h = t / 2
    hole = [(-ow / 2, ow / 2, SILL - STOOL_T, HEAD)]
    wall(a, W, t, front="plaster", back="brick", holes=hole)
    # stool: board across the whole reveal, then a bullnosed nose with ears in the room
    zs = SILL - STOOL_T
    box(a, "Stool", (-ow / 2, -h + 0.02, zs), (ow / 2, h, SILL), "wk_trim", collide=True)
    ear = ow / 2 + CW - 0.03 + 0.08
    nose = [(-h + 0.02, zs), (-h - 0.36, zs), (-h - 0.39, zs + 0.02), (-h - 0.4, zs + 0.06),
            (-h - 0.39, SILL - 0.02), (-h - 0.37, SILL), (-h + 0.02, SILL)]
    ext(a, "Stool", nose, -ear, ear, "wk_trim", collide=False)
    # apron under the stool
    ap = casing_prof(0.6, 0.1)
    ext(a, "Apron", [(-(h + d), zs - 0.6 + u) for u, d in ap], -(ow / 2 + CW - 0.03), ow / 2 + CW - 0.03,
        "wk_trim", collide=False)
    casing_set(a, ow, h, -1, SILL, HEAD, plinth=False)
    # outside stone sill (never seen; keeps the bbox centred on the wall line)
    so = [(h - 0.02, SILL - 0.3), (h + 0.4, SILL - 0.3), (h + 0.4, SILL - 0.2), (h - 0.02, SILL - 0.12)]
    ext(a, "SillOut", so, -ow / 2 - 0.3, ow / 2 + 0.3, "wk_sill_stone", collide=False)


def ring(a, role, prof, hx, hy, sw):
    """Trim profile (d, z) run all round a hx x hy rectangle (half sizes) with mitred corners."""
    bm = bmesh.new()
    rings = []
    for d, z in prof:
        rings.append([bm.verts.new((sx * (hx + d), sy * (hy + d), z))
                      for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    n = len(prof)
    for i in range(n):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(4):
            m = (k + 1) % 4
            bm.faces.new((A[k], A[m], B[m], B[k]))
    ob = a._finish(role, bm, sw, collide=False)
    return ob


def corner_post(a, t):
    """Outside corner: t x t column on the corner point with baseboard and picture rail all round (trims sit
    0.003 inside the wall trims so overlaps never z-fight)."""
    h = t / 2 - 0.003
    box(a, "Plaster", (-h, -h, 0.0), (h, h, H), "wk_plaster", keep=True)
    ring(a, "Trim", BASEBOARD, h, h, "wk_trim")
    ring(a, "Trim", PICTURE, h, h, "wk_trim")


# ------------------------------------------------------------------ wainscot
SW_L, SW_H, SW_G = 0.75, 0.375, 0.03       # 3" x 6" subway tile at 1.5 studs / ft, grout joint
SW_COVE, SW_CAP, SW_TOP = 0.5, 6.5, 6.75
SW_BACK, SW_FACE = -0.125, -0.17


def wall_tile(bm, x0, x1, z0, z1, yb, yf, ins):
    b = [bm.verts.new(p) for p in ((x0, yb, z0), (x1, yb, z0), (x1, yb, z1), (x0, yb, z1))]
    f = [bm.verts.new(p) for p in ((x0 + ins, yf, z0 + ins), (x1 - ins, yf, z0 + ins), (x1 - ins, yf, z1 - ins),
                                   (x0 + ins, yf, z1 - ins))]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((b[i], b[j], f[j], f[i]))
    bm.faces.new(f)


def subway(a, L):
    g = SW_G
    box(a, "Bed", (-L / 2, -0.14, SW_COVE - 0.05), (L / 2, 0.0, SW_CAP + 0.05), "wk_grout")
    bm = bmesh.new()
    rows = round((SW_CAP - SW_COVE) / SW_H)
    for r in range(rows):
        z0 = SW_COVE + r * SW_H
        off = SW_L / 2 if r % 2 else 0.0
        xs = [-L / 2] + [-L / 2 + off + k * SW_L for k in range(1, int(L / SW_L) + 1)] + [L / 2]
        xs = sorted({round(x, 6) for x in xs if -L / 2 - 1e-6 <= x <= L / 2 + 1e-6})
        for xa, xb in zip(xs, xs[1:]):
            wall_tile(bm, xa + g / 2, xb - g / 2, z0 + g / 2, z0 + SW_H - g / 2, SW_BACK, SW_FACE, 0.014)
    a._finish("Tile", bm, "wk_subway")
    cove = [(-0.10, 0.0), (-0.26, 0.0), (-0.26, 0.03), (-0.245, 0.09), (-0.218, 0.14), (-0.19, 0.2),
            (-0.175, 0.27), (SW_FACE, 0.33), (SW_FACE, SW_COVE - g / 2), (-0.10, SW_COVE - g / 2)]
    cap = [(SW_BACK, SW_CAP + g / 2), (SW_FACE, SW_CAP + g / 2), (SW_FACE, 6.6), (-0.163, 6.66), (-0.14, 6.71),
           (-0.105, 6.74), (-0.06, SW_TOP), (0.0, SW_TOP), (0.0, SW_CAP)]
    xs = [-L / 2 + k * SW_L for k in range(int(round(L / SW_L)) + 1)]
    for xa, xb in zip(xs, xs[1:]):
        ext(a, "Trim", cove, xa + g / 2, xb - g / 2, "wk_subway")
        ext(a, "Trim", cap, xa + g / 2, xb - g / 2, "wk_subway")


# ------------------------------------------------------------------ floors (z 0 .. 0.2, top = floor top)
FT = 0.2


def frustum(bm, x0, y0, x1, y1, z0, z1, ins):
    lo = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0))]
    hi = [bm.verts.new(p) for p in ((x0 + ins, y0 + ins, z1), (x1 - ins, y0 + ins, z1), (x1 - ins, y1 - ins, z1),
                                    (x0 + ins, y1 - ins, z1))]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(hi)


JOINTS = (-1.6, 2.4, -3.2, 0.8, 3.2, -0.8, 1.6, -2.4, 2.8, 0.0, -2.0, 1.2, -0.4, 3.6, -2.8, 0.4)


def oak_floor(a, n):
    """Strip oak along X: 0.375 (2.25") strips, staggered butt joints, chamfered top edges, dark grooves."""
    box(a, "Base", (-n / 2, -n / 2, 0), (n / 2, n / 2, 0.14), "wk_oak_gap")
    w = 0.375
    rows = round(n / w)
    g = 0.012
    for r in range(rows):
        ya, yb = -n / 2 + r * w + g, -n / 2 + (r + 1) * w - g
        prof = [(ya, 0.1), (yb, 0.1), (yb, FT - 0.015), (yb - 0.015, FT), (ya + 0.015, FT), (ya, FT - 0.015)]
        j = JOINTS[r % len(JOINTS)] * n / 8
        ext(a, "CleanFloor", prof, -n / 2, j - g, "wk_oak")
        ext(a, "CleanFloor", prof, j + g, n / 2, "wk_oak")


def vinyl_floor(a, n, s=1.5):
    """Old 1.5 checker vinyl (cream / faded black), hairline seams. Checker parity follows the tile grid, so
    chained tiles keep the checker."""
    box(a, "Base", (-n / 2, -n / 2, 0), (n / 2, n / 2, 0.17), "wk_vinyl_base")
    k = round(n / s)
    bms = {0: bmesh.new(), 1: bmesh.new()}
    g = 0.012
    for i in range(k):
        for j in range(k):
            x0, y0 = -n / 2 + i * s, -n / 2 + j * s
            frustum(bms[(i + j) % 2], x0 + g / 2, y0 + g / 2, x0 + s - g / 2, y0 + s - g / 2, 0.15, FT, 0.008)
    a._finish("CleanFloor", bms[0], "wk_vinyl_cream")
    a._finish("CleanFloorDark", bms[1], "wk_vinyl_dark")


# hex mosaic: pointy-top hexes 3/7 wide (across flats, along X) x 0.5 tall, row pitch 0.375 -> 7 x 8 per 3 x 3
HEX_S, HEX_R, HEX_P = 3 / 7, 0.25, 0.375


def clip_rect(poly, x0, y0, x1, y1):
    def clip(pts, inside, inter):
        out = []
        for i, p in enumerate(pts):
            q = pts[i - 1]
            if inside(p):
                if not inside(q):
                    out.append(inter(q, p))
                out.append(p)
            elif inside(q):
                out.append(inter(q, p))
        return out

    def ix(xc):
        return lambda q, p: (xc, q[1] + (p[1] - q[1]) * (xc - q[0]) / (p[0] - q[0]))

    def iy(yc):
        return lambda q, p: (q[0] + (p[0] - q[0]) * (yc - q[1]) / (p[1] - q[1]), yc)
    for ins, inter in ((lambda p: p[0] >= x0, ix(x0)), (lambda p: p[0] <= x1, ix(x1)),
                       (lambda p: p[1] >= y0, iy(y0)), (lambda p: p[1] <= y1, iy(y1))):
        poly = clip(poly, ins, inter)
        if not poly:
            return []
    return poly


def area(poly):
    return 0.5 * sum(poly[i - 1][0] * p[1] - p[0] * poly[i - 1][1] for i, p in enumerate(poly))


def hex_floor(a, n, field, accent=None, pick=None):
    """Hex mosaic: grout slab + flat hex tops 0.01 above it (one face each, the grout shows in the joints).
    pick(row, col) -> True puts that hex in the accent mesh. Each Clean mesh also gets a hidden 0.005 sliver
    under the slab so its bbox (and Box collision) covers the whole tile."""
    box(a, "Base", (-n / 2, -n / 2, 0.005), (n / 2, n / 2, FT - 0.01), "wk_grout")
    k = 1 - 0.0175 / (HEX_S / 2)
    shape = [(0, HEX_R), (-HEX_S / 2, HEX_R / 2), (-HEX_S / 2, -HEX_R / 2), (0, -HEX_R), (HEX_S / 2, -HEX_R / 2),
             (HEX_S / 2, HEX_R / 2)]                      # counter-clockwise seen from above
    bms = {False: bmesh.new(), True: bmesh.new()}
    rows = round(n / HEX_P)
    cols = round(n / HEX_S)
    for r in range(-1, rows + 2):
        yc = -n / 2 + r * HEX_P
        for c in range(-1, cols + 2):
            xc = -n / 2 + (c + (0.5 if r % 2 else 0.0)) * HEX_S
            poly = clip_rect([(xc + k * u, yc + k * v) for u, v in shape], -n / 2, -n / 2, n / 2, n / 2)
            if len(poly) < 3 or abs(area(poly)) < 0.002:
                continue
            acc = bool(accent and pick(r % rows, c))
            bm = bms[acc]
            bm.faces.new([bm.verts.new((x, y, FT)) for x, y in poly])
    for acc, role, sw in ((False, "CleanFloor", field), (True, "CleanFloorAccent", accent)):
        if not sw:
            continue
        bm = bms[acc]
        frustum(bm, -n / 2, -n / 2, n / 2, n / 2, 0.0, 0.005, 0.0)
        a._finish(role, bm, sw, recalc=False)


def flower(cells):
    def pick(r, c):
        return (r, c) in cells
    return pick


def rosettes(n):
    """White 7-hex flowers on a 3 x 3 lattice: centre (row 3, col 3) + its six neighbours, repeated per 3."""
    out = set()
    rows3, cols3 = round(3 / HEX_P), round(3 / HEX_S)
    for br in range(0, round(n / HEX_P), rows3):
        for bc in range(-1, round(n / HEX_S) + 2, cols3):
            r, c = br + 3, bc + 3
            sh = 1 if r % 2 else 0      # odd rows sit half a hex to +X
            out |= {(r, c), (r, c - 1), (r, c + 1), (r - 1, c - 1 + sh), (r - 1, c + sh), (r + 1, c - 1 + sh),
                    (r + 1, c + sh)}
    return out


# ------------------------------------------------------------------ build
lib = Library("kit_walkup")
SCALE = "1.5 studs/ft (Apt 3F)."
WALL_NOTE = ("Pivot = wall line at the base (bbox centred on the wall line), front = -Y, 13.5 tall (floor top to "
             "ceiling). Lengths wall line to wall line: chain at (L1 + L2) / 2. Uniform along X: may be stretched "
             "x0.5-x2 along its length. Baseboard 0-1.0, picture rail top 11.9; trims are non-colliding. " + SCALE)


def lname(L):
    return f"{L:g}".replace(".", "p")


for L in (3, 6, 12):
    with lib.asset(f"WalkupWallPlaster{L}", CAT, "Box",
                   notes=f"Prewar plaster interior wall {L} long, 1.0 thick: cream plaster both faces as kept meshes "
                         "_PlasterFront (-Y) / _PlasterBack (+Y) for per-room recolour, 8\" painted baseboard with "
                         "cap and shoe and a picture rail on both faces. " + WALL_NOTE) as a:
        wall(a, L, 1.0)
for L in (3, 6, 12):
    with lib.asset(f"WalkupWallThick{L}", CAT, "Box",
                   notes=f"Exterior / party wall {L} long, 1.5 thick, plaster both faces (_PlasterFront / "
                         "_PlasterBack), baseboard + picture rail both faces. " + WALL_NOTE) as a:
        wall(a, L, 1.5)
for L in (3, 6, 12):
    with lib.asset(f"WalkupWallHall{L}", CAT, "Box",
                   notes=f"Corridor wall {L} long, 1.0 thick. Front (-Y, corridor): two-tone paint, oxblood "
                         "_PaintLower to 4.3 under a dark chair rail (4.25-4.5), beige _PaintUpper above, dark "
                         "baseboard, cream picture rail. Back (+Y): plaster _PlasterBack + cream trims. " + WALL_NOTE) as a:
        wall(a, L, 1.0, front="hall")
    with lib.asset(f"WalkupWallHallThick{L}", CAT, "Box",
                   notes=f"Party wall corridor / apartment {L} long, 1.5 thick: corridor two-tone paint on -Y (as "
                         "WalkupWallHall), plaster + cream trims on +Y (apartment side). " + WALL_NOTE) as a:
        wall(a, L, 1.5, front="hall")

HEAD_NOTE = ("Fills the wall above a {w}-wide x 10 doorway (z 10-13.5, x +-{hw}) and trims the whole opening: "
             "jamb linings (cover the cut ends of the neighbouring walls), 0.7 casings with paint-rounded edges, "
             "head casing + cap and 1.2 plinth blocks on both faces, legs to the floor. Pivot = bottom centre of the "
             "opening on the wall line; the neighbouring wall pieces end at x +-{hw} (chain: next wall pivot = "
             "+-({hw} + L/2)). Casings, plinths and linings are non-colliding, so the doorway stays open with Box "
             "collision. Not for stretching. " + SCALE)
for w in (3.5, 4.0, 4.5):
    with lib.asset(f"WalkupDoorHead{lname(w)}", CAT, "Box",
                   notes=f"Door head for a {w:g} door, 1.0 interior wall (plaster both faces). "
                         + HEAD_NOTE.format(w=f"{w:g}", hw=f"{w / 2:g}")) as a:
        door_head(a, w, 1.0)
with lib.asset("WalkupDoorHead4p5Thick", CAT, "Box",
               notes="Apartment entry door head in the 1.5 party wall: corridor face (-Y) beige _PaintUpper above "
                     "the casing (matches WalkupWallHallThick), apartment face (+Y) plaster. "
                     + HEAD_NOTE.format(w="4.5", hw="2.25")) as a:
    door_head(a, 4.5, 1.5, front="hall")
with lib.asset("WalkupCasedOpening6", CAT, "Box",
               notes="Wide cased opening (no door) 6 x 10 in a 1.0 plaster wall. "
                     + HEAD_NOTE.format(w="6", hw="3")) as a:
    door_head(a, 6.0, 1.0)

for ow in (5.25, 6.0):
    with lib.asset(f"WalkupWallWindow{lname(ow)}", CAT, PCD,
                   notes=f"Exterior wall {ow + 1.5:g} long (opening + 0.75 wall each side), 1.5 thick, with an "
                         f"empty window opening {ow:g} wide x 6.75 tall (sill 3.75, head 10.5), 1.5 deep reveal "
                         "(plaster-coloured cut faces). Room face = -Y (front): plaster _PlasterFront, baseboard, "
                         "picture rail, casings (legs on the stool), head casing + cap, deep painted wood stool "
                         "(top = sill 3.75, nose 0.4 proud with ears) and apron. Outside face +Y plain brick with a "
                         "stone sill. Pivot = wall line at the base, centred on the opening. The window unit fills "
                         "the opening (x +-" f"{ow / 2:g}, z 3.75-10.5, y +-0.75). PCD collision keeps the opening "
                         "open. Not for stretching. " + SCALE) as a:
        window_wall(a, ow)

for t in (1.0, 1.5):
    with lib.asset(f"WalkupCornerPost{lname(t)}", CAT, "Box",
                   notes=f"Outside corner for {t:g}-thick plaster walls: {t:g} x {t:g} column centred on the corner "
                         "point (where the wall lines cross) with the baseboard and picture rail mitred all round. "
                         "Fills the notch two walls leave at an outside corner; works at any 90 deg turn. Plaster "
                         "is kept (_Plaster). " + SCALE) as a:
        corner_post(a, t)

for L in (3, 6, 12):
    with lib.asset(f"WalkupWainscotSubway{L}", CAT, "Box", pivot="wall",
                   notes=f"Bathroom subway tile wainscot {L} long, fixed length (vertical joints: chain, don't "
                         "stretch). White 3\" x 6\" tiles (0.75 x 0.375, running bond, 0.03 grey grout), sanitary "
                         "cove base course (toe 0.26 on the floor) and bullnose cap, 6.75 tall (4.5 ft), tile face "
                         "0.17 off the wall (buries the wall baseboard). Wall pivot = centre of the back face: put "
                         "the back face on the plaster face, bottom on the floor top (pivot 3.375 up). Joints on a "
                         "0.75 grid from each piece end (half tiles at the ends), so runs chain at (L1 + L2) / 2. "
                         "Free ends show the grout bed: end runs at a corner or casing. " + SCALE) as a:
        subway(a, L)

FLOOR_NOTE = ("z 0 .. 0.2 (bbox bottom = pivot): put the pivot 0.2 below the floor top, so the tile top is the floor "
              "top at the wall base. Chain tiles every {n}. ")
for n in (6, 3):
    with lib.asset(f"WalkupFloorOak{n}", CAT, "Box",
                   notes=f"Worn dark-honey oak strip floor {n} x {n}: 0.375 (2.25\") strips along X, staggered "
                         "butt joints, flush at the tile edges. Walkable top _CleanFloor. "
                         + FLOOR_NOTE.format(n=n) + "May be stretched along X. " + SCALE) as a:
        oak_floor(a, n)
    with lib.asset(f"WalkupFloorVinyl{n}", CAT, "Box",
                   notes=f"Old checker vinyl floor {n} x {n}, 1.5 squares, faded cream _CleanFloor + faded black "
                         "_CleanFloorDark (both vacuum). Checker continues across chained tiles. Don't stretch. "
                         + FLOOR_NOTE.format(n=n) + SCALE) as a:
        vinyl_floor(a, n)
    with lib.asset(f"WalkupFloorHex{n}", CAT, "Box",
                   notes=f"White hex mosaic floor {n} x {n} (bath): ~0.43 hexes (simplified, larger than real 1\" "
                         "mosaic so it reads at room distance), flat tops over a grout slab. _CleanFloor. Pattern "
                         "continues across chained tiles. Don't stretch. " + FLOOR_NOTE.format(n=n) + SCALE) as a:
        hex_floor(a, n, "wk_hex_white")
    with lib.asset(f"WalkupFloorHexBorder{n}", CAT, "Box",
                   notes=f"White hex mosaic {n} x {n} with a black border band (hex rows 1-2 from the -Y edge, "
                         "0.75 wide): lay along the walls, -Y edge to the wall. _CleanFloor (white) + "
                         "_CleanFloorAccent (black). " + FLOOR_NOTE.format(n=n) + SCALE) as a:
        hex_floor(a, n, "wk_hex_white", "wk_hex_black", lambda r, c: r in (1, 2))
    with lib.asset(f"WalkupFloorHexGrey{n}", CAT, "Box",
                   notes=f"Corridor / stair hall hex mosaic {n} x {n}: grey field _CleanFloor with white 7-hex "
                         "flower rosettes _CleanFloorAccent, one per 3 x 3. Don't stretch. "
                         + FLOOR_NOTE.format(n=n) + SCALE) as a:
        hex_floor(a, n, "wk_hex_grey", "wk_hex_white", flower(rosettes(n)))
    with lib.asset(f"WalkupCeilingPlaster{n}", CAT, "Box",
                   notes=f"Flat painted plaster ceiling {n} x {n}, 0.2 thick, no bevel (tiles read as one ceiling). "
                         "Pivot = bottom face centre (kit_walls CeilingTile convention): put it at the ceiling "
                         "height, 13.5 above the floor top, i.e. on the wall tops. May be stretched. " + SCALE) as a:
        box(a, "Ceiling", (-n / 2, -n / 2, 0), (n / 2, n / 2, 0.2), "wk_ceiling")

lib.finish()
