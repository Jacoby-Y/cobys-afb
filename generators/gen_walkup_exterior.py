"""Apt 3F walk-up exterior (category KitWalkupExterior): the street facades of the 5-storey red-brick walk-up on the
south-west corner of Main St & Oak Ave (map Apt 3F), plus its fire escape. One building, so the pieces are made
to its plan; style and detail level match the downtown BrickRed facades (kit_town_facades), whose geometry helpers
(K, storefront_bay, recessed_door, awning) are reused here.

Brief
- What / where: view-only outside of the walk-up. Seen from the HQ across Main St (40-120 studs), from both
  sidewalks (5-30 studs, ground storey only) and from inside the two real 3rd-floor windows (the fire escape and
  the window reveals at 1-6 studs). "Bare minimum like the other buildings" (user): a Part body with Blender facades
  on the two street sides, a cornice and a flat roof.
- Scale: 1 stud = 1 Blender unit, 1 ft = 1.5 studs, player ~5. Floor to floor 16 (ground storey 16.5: sidewalk to
  the 2nd floor). Windows 2-over-2 like the real apartment windows (WindowDH2over2A/B, cream frames): sill 3.75 and
  head 10.5 above each floor, widths 5.25 (6 for Main St column C, the living room window).
- Main St facade (front faces Main St): Blender x = -u, u = 0 at the Oak Ave corner (world x 103.05), window
  columns at u 8.075 / 18.75 / 29.45 (world x 111.125 / 121.8 / 132.5), east end u 40.86. The 3F strip leaves
  columns A and C open: the real windows sit 0.02 behind its back plane.
- Oak Ave facade: Blender x = +u, u = 0 at the Main St corner (world z 263.22), 10 bays every 10.969, back end
  u 109.69. Ground: corner storefront (2 bays), then brick with windows and the stoop entrance at bay 8.
- Layer: back face on y = 0 (the wall plane of the body), detail toward -Y (upper walls 0.6 proud, ground piers
  1.5, cornice ~1.3, awnings 4.2, stoop 6). The two facades meet in a mitred corner: constant-depth walls of the
  Main St pieces cover the corner square, profiled courses (bands, belt, cornice) are mitred at 45 degrees on both.
- Silhouette: flat red brick broken by a regular grid of recessed cream windows with stone sills and keystone
  lintels, a soldier band under every floor, a corbelled cornice; a bodega storefront with a green awning at the
  corner; a black fire escape zig-zagging up the Main St side.
- Parts per asset (one mesh per role): _Wall, _Trim, _Frame, _Glass, _Door, _Sign, _Awning, _Metal, _Iron, _Lamp.
  Joints: everything is backed on y = 0 or embedded >= 0.03 into a backed part; the fire escape decks run 0.1 into
  the wall, braces end in wall plates.
- Budget: upper strips <= 3,000 (Oak 10 windows <= 5,500), grounds <= 6,000, cornices <= 2,500,
  fire escape <= 6,000. No per-brick geometry.
"""

import math
import os
import sys
import types

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
from lib_common import Library, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402


def _load_town_kit():
    """kit_town_facades without running its build (its last line is main())."""
    path = os.path.join(HERE, "kit_town_facades.py")
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    cut = src.rstrip().rfind("\nmain()")
    mod = types.ModuleType("kit_town_facades_helpers")
    mod.__file__ = path
    exec(compile(src[:cut], path, "exec"), mod.__dict__)
    return mod


tf = _load_town_kit()
K = tf.K

CAT = "KitWalkupExterior"
ST = 16.0                       # floor to floor
GROUND = 16.5                   # sidewalk (0) to the 2nd floor
SILL, HEAD = 3.75, 10.5         # window sill / head above each floor (same as the real 3F windows)
WF = -0.6                       # upper wall face
PF, SF = -1.5, -1.3             # ground pier face, storefront frame face

MAIN_LEN = 40.86
MAIN_WIN = [(8.075, 5.25), (18.75, 5.25), (29.45, 6.0)]
OAK_LEN = 109.69
OAK_STEP = OAK_LEN / 10
OAK_BAYS = [OAK_STEP / 2 + OAK_STEP * i for i in range(10)]
OAK_DOOR_BAY = 8

PALETTE.update({
    "we_sash": ("ECE4CF", 0.5, 0.0, "SmoothPlastic", 0),          # cream sash paint, as the real 3F windows
    "we_iron": ("26282B", 0.55, 0.3, "SmoothPlastic", 0),         # black painted fire escape and railings
    "we_lamp": ("FFE6B5", 0.3, 0.0, "SmoothPlastic", 0),          # warm lamp glass (Roblox light inside)
})

ROLES_UP = dict(Wall="tf_brick_red", Trim="limestone", Frame="we_sash", Glass="tf_glass_up")
ROLES_GR = dict(Wall="tf_brick_red", Trim="limestone", Frame="tf_storefront_dk", Glass="tf_glass_shop",
                Door="tf_door_wood", Sign="tf_sign", Awning="tf_awning", Metal="tf_metal", Sash="we_sash",
                WinGlass="tf_glass_up", Iron="we_iron", Lamp="we_lamp")
ROLES_CO = dict(Wall="tf_brick_red", Trim="limestone")
ROLES_FE = dict(Iron="we_iron")


class F:
    """Facade coordinates: u along the facade from the corner (u = 0), Blender x = s * u."""

    def __init__(self, k, s):
        self.k, self.s = k, s

    def x(self, u):
        return self.s * u

    def xs(self, u0, u1):
        return tuple(sorted((self.s * u0, self.s * u1)))

    def box(self, role, u0, u1, y0, y1, z0, z1, bev=0.04, **kw):
        x0, x1 = self.xs(u0, u1)
        self.k.box(role, (x0, y0, z0), (x1, y1, z1), bev=bev, **kw)

    def slab(self, role, u0, u1, z0, z1, yf, holes, **kw):
        x0, x1 = self.xs(u0, u1)
        hs = [(*self.xs(h[0], h[1]), h[2], h[3]) for h in holes]
        self.k.slab(role, x0, x1, z0, z1, yf, hs, **kw)

    def course(self, role, pts, u1):
        """A horizontal course (closed (y, z) profile) from the corner to u1, mitred at 45 degrees at the corner:
        a vertex at depth y starts at u = y, so it meets the other facade's course on the diagonal."""
        bm = bmesh.new()
        A = [bm.verts.new((self.s * y, y, z)) for y, z in pts]
        B = [bm.verts.new((self.s * u1, y, z)) for y, z in pts]
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], A[j], B[j], B[i]))
        bm.faces.new(A)
        bm.faces.new(B[::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        tf._drop_back(bm)
        self.k.put(role, bm)


def window22(f, u, w, sill, head, glass="Glass", frame="Frame"):
    """2-over-2 double-hung window (like WindowDH2over2A/B) at the back of the reveal: frame, two sashes with a
    centre muntin each, glass."""
    k = f.k
    x0, x1 = f.xs(u - w / 2, u + w / 2)
    k.ring(frame, x0, x1, sill, head, 0.3, 0.3, 0.25, 0.3, -0.22, 0.0)
    ix0, ix1, iz0, iz1 = x0 + 0.3, x1 - 0.3, sill + 0.25, head - 0.3
    mid = (iz0 + iz1) / 2
    k.ring(frame, ix0 - 0.03, ix1 + 0.03, iz0 - 0.02, mid + 0.1, 0.24, 0.24, 0.34, 0.16, -0.3, -0.14)
    k.ring(frame, ix0 - 0.03, ix1 + 0.03, mid - 0.08, iz1 + 0.02, 0.24, 0.24, 0.16, 0.24, -0.2, -0.04)
    cx = (ix0 + ix1) / 2
    k.box(frame, (cx - 0.06, -0.28, iz0 + 0.28), (cx + 0.06, -0.165, mid - 0.04), bev=0)
    k.box(frame, (cx - 0.06, -0.19, mid + 0.06), (cx + 0.06, -0.165, iz1 - 0.2), bev=0)
    k.box(glass, (ix0 - 0.08, -0.17, iz0 - 0.05), (ix1 + 0.08, -0.13, iz1 + 0.05), bev=0)


def sill_lintel(f, u, w, sill, head, wf=WF):
    f.box("Trim", u - w / 2 - 0.45, u + w / 2 + 0.45, wf - 0.32, -0.1, sill - 0.37, sill + 0.05, bev=0.05)
    f.box("Trim", u - w / 2 - 0.6, u + w / 2 + 0.6, wf - 0.12, wf + 0.25, head - 0.07, head + 1.15, bev=0.05)
    f.box("Trim", u - 0.42, u + 0.42, wf - 0.22, wf + 0.2, head - 0.17, head + 1.3, bev=0.05)


def soldier_band(f, length, z0=14.55, z1=15.45):
    f.course("Wall", [(WF + 0.1, z0), (WF - 0.06, z0), (WF - 0.09, z0 + 0.03), (WF - 0.09, z1 - 0.03),
                      (WF - 0.06, z1), (WF + 0.1, z1)], length)


# ------------------------------------------------------------------ upper storeys
def upper(k, s, length, wins, open_cols=(), start=0.0):
    """One 16-stud upper storey: brick wall with recessed 2-over-2 windows. Columns in open_cols are left as
    empty openings (the real apartment windows sit behind them)."""
    f = F(k, s)
    holes = [(u - w / 2, u + w / 2, SILL, HEAD) for u, w in wins]
    f.slab("Wall", start, length, 0, ST, WF, holes)
    for i, (u, w) in enumerate(wins):
        if i not in open_cols:
            window22(f, u, w, SILL, HEAD)
        sill_lintel(f, u, w, SILL, HEAD)
    soldier_band(f, length)


def cornice(k, s, length):
    """Parapet with corbel table and stone coping (the BrickRed cornice), mitred at the corner."""
    f = F(k, s)
    f.course("Wall", [(0, 0), (WF, 0), (WF, 1.05), (0, 1.05)], length)
    n = int((length - 1.0) // 2)
    for i in range(n):
        u = 1.5 + 2 * i
        f.box("Wall", u - 0.45, u + 0.45, WF - 0.22, WF + 0.1, 1.0, 1.55, bev=0.03)
    f.course("Wall", [(0, 1.5), (WF - 0.3, 1.5), (WF - 0.3, 1.82), (WF - 0.48, 1.82), (WF - 0.48, 2.15),
                      (WF - 0.4, 2.15), (WF - 0.4, 3.05), (0, 3.05)], length)
    f.course("Trim", [(0, 3.0), (WF - 0.62, 3.0), (WF - 0.62, 3.08), (WF - 0.68, 3.08), (WF - 0.68, 3.36),
                      (WF - 0.6, 3.45), (-0.2, 3.58), (0, 3.58)], length)


# ------------------------------------------------------------------ ground storeys
ZT, ZH = 9.2, 10.95          # storefront transom bar, storefront head


def pier(f, u0, u1, e0=0.06, e1=0.06):
    """Brick pier with stone plinth and cap (e0 / e1: how far plinth and cap run past each end)."""
    f.box("Trim", u0 - e0, u1 + e1, PF - 0.12, 0, 0, 1.0, bev=0.05)             # stone plinth
    f.box("Wall", u0, u1, PF, 0, 0.95, 13.0, bev=0.05)                            # brick pier
    f.box("Trim", u0 - e0, u1 + e1, PF - 0.12, 0, 12.9, 13.62, bev=0.05)         # pier cap


def storefront(f, u0, u1, door=None):
    """Brick bulkhead, storefront bays, optional recessed door at u = door, sign band backing and panel."""
    k = f.k
    f.box("Wall", u0 - 0.05, u1 + 0.05, -1.0, 0, ZH - 0.05, 13.6, bev=0.0)
    f.box("Sign", u0 + 0.4, u1 - 0.4, -1.12, -0.95, 11.4, 13.1, bev=0.04)
    f.box("Trim", u0 - 0.02, u1 + 0.02, -1.22, -0.95, ZH - 0.05, 11.32, bev=0.04)
    rw = 3.5 / 2 + 0.75
    segs = [(u0, u1)] if door is None else [(u0, door - rw), (door + rw, u1)]
    for ua, ub in segs:
        f.box("Wall", ua, ub, SF - 0.05, 0, 0, 1.85, bev=0.04)                    # bulkhead
        f.box("Trim", ua, ub, SF - 0.2, -0.4, 1.8, 2.08, bev=0.04)                # bulkhead cap
        xa, xb = f.xs(ua, ub)
        tf.storefront_bay(k, xa, xb, SF, 2.0, ZH, ZT)
    if door is not None:
        tf.recessed_door(k, f.x(door), SF, PF, "Wall", ZT)
    xa, xb = f.xs(u0, u1)
    tf.awning(k, xa, xb, ZH + 0.25, 4.2, 2.35, -1.2)


def belt_and_top(f, length, start):
    """Storefront cornice / belt course (mitred) and the brick between it and the 2nd floor."""
    f.course("Trim", [(0, 13.55), (-1.62, 13.55), (-1.62, 13.95), (-1.8, 14.05), (-1.8, 14.22), (-2.0, 14.28),
                      (-2.0, 14.8), (-1.94, 15.0), (0, 15.0)], length)
    f.box("Wall", start, length, WF, 0, 14.9, GROUND, bev=0.04, extra_flat=[(2, GROUND)])


def main_ground(k):
    f = F(k, -1)
    pier(f, -1.5, 2.5, e0=0.12)              # corner pier (covers the corner square, plinth 1.62 both ways)
    pier(f, MAIN_LEN - 1.5, MAIN_LEN)
    storefront(f, 2.5, MAIN_LEN - 1.5, door=21.0)
    belt_and_top(f, MAIN_LEN, -0.6)


RES_SILL, RES_HEAD = 5.25, 11.75             # ground-floor flat windows (raised floor behind the stoop)
RF = -0.9                                    # residential ground wall face


def oak_ground(a, k):
    f = F(k, +1)
    k.flat.append((0, 0.0))                   # the corner seam (u = 0) stays sharp: it butts the Main St piece
    pier(f, 0, 2.5, e0=0.0)                   # the Oak half of the corner pier
    pier(f, 19.5, 21.5)
    storefront(f, 2.5, 19.5)
    # residential stretch: brick base with windows and the entrance
    door_u = OAK_BAYS[OAK_DOOR_BAY]
    dw, dz0, dz1 = 4.2, 2.4, 10.6             # door opening (on top of the stoop landing), transom to 12.2
    holes = [(u - 2.625, u + 2.625, RES_SILL, RES_HEAD) for i, u in enumerate(OAK_BAYS) if i >= 2 and i != OAK_DOOR_BAY]
    holes.append((door_u - dw / 2, door_u + dw / 2, dz0, 12.2))
    f.slab("Wall", 21.5, OAK_LEN, 1.2, 13.6, RF, holes)
    f.box("Trim", 21.5, OAK_LEN, RF - 0.14, 0, 0, 1.25, bev=0.05)             # stone water table
    for i, u in enumerate(OAK_BAYS):
        if i < 2 or i == OAK_DOOR_BAY:
            continue
        window22(f, u, 5.25, RES_SILL, RES_HEAD, glass="WinGlass", frame="Sash")
        sill_lintel(f, u, 5.25, RES_SILL, RES_HEAD, wf=RF)
    # entrance: door leaf with glass, transom, limestone surround with a hood, stoop, railings, lamp
    x0, x1 = f.xs(door_u - dw / 2, door_u + dw / 2)
    k.ring("Door", x0, x1, dz0, dz1 + 0.3, 0.3, 0.3, 0.05, 0.3, -0.3, 0.0)          # door frame
    k.ring("Door", x0 + 0.3, x1 - 0.3, dz0 + 0.05, dz1, 0.5, 0.5, 1.6, 0.55, -0.22, -0.02)   # leaf
    k.box("WinGlass", (x0 + 0.75, -0.16, dz0 + 1.6), (x1 - 0.75, -0.1, dz1 - 0.5), bev=0)
    k.ring("Door", x0, x1, dz1 + 0.25, 12.2, 0.3, 0.3, 0.1, 0.3, -0.3, 0.0)        # transom frame
    k.box("WinGlass", (x0 + 0.25, -0.16, dz1 + 0.3), (x1 - 0.25, -0.1, 11.95), bev=0)
    pu = f.x(door_u + dw / 2 - 0.8)
    k.box("Metal", (pu - 0.07, -0.42, 5.6), (pu + 0.07, -0.2, 6.6), bev=0.02)   # pull
    for sgn in (-1, 1):                                                              # pilasters
        ua, ub = sorted((door_u + sgn * (dw / 2), door_u + sgn * (dw / 2 + 0.9)))
        f.box("Trim", ua, ub, RF - 0.25, 0, dz0, 12.3, bev=0.05)
    f.box("Trim", door_u - dw / 2 - 1.2, door_u + dw / 2 + 1.2, RF - 0.25, 0, 12.2, 12.9, bev=0.05)     # frieze
    f.box("Trim", door_u - dw / 2 - 1.5, door_u + dw / 2 + 1.5, RF - 0.75, 0, 12.85, 13.25, bev=0.06)  # hood
    # stoop: landing at 2.4, two steps down to the sidewalk, solid stone cheeks
    sw = dw / 2 + 1.0
    f.box("Trim", door_u - sw, door_u + sw, -3.4, 0.0, 0, dz0, bev=0.05)
    f.box("Trim", door_u - sw, door_u + sw, -4.7, -3.3, 0, 1.6, bev=0.05)
    f.box("Trim", door_u - sw, door_u + sw, -6.0, -4.6, 0, 0.8, bev=0.05)
    for sgn in (-1, 1):                       # iron railings: posts at the landing and the bottom, sloped rails
        ux = f.x(door_u + sgn * (sw - 0.2))
        k.tube("Iron", (ux, -1.3, dz0), (ux, -1.3, dz0 + 3.0), 0.07, seg=6)
        k.tube("Iron", (ux, -3.3, dz0), (ux, -3.3, dz0 + 3.0), 0.07, seg=6)
        k.tube("Iron", (ux, -5.8, 0.8), (ux, -5.8, 0.8 + 3.0), 0.07, seg=6)
        k.tube("Iron", (ux, -1.15, dz0 + 3.0), (ux, -3.3, dz0 + 3.0), 0.06, seg=6)
        k.tube("Iron", (ux, -3.3, dz0 + 3.0), (ux, -5.85, 0.8 + 3.0), 0.06, seg=6)
        k.tube("Iron", (ux, -1.15, dz0 + 0.5), (ux, -3.3, dz0 + 0.5), 0.04, seg=6)
        k.tube("Iron", (ux, -3.3, dz0 + 0.5), (ux, -5.8, 0.8 + 0.5), 0.04, seg=6)
        for t in (0.25, 0.5, 0.75):           # balusters along the sloped run
            yy = -3.3 + (-5.8 + 3.3) * t
            zb = dz0 + (0.8 - dz0) * t
            k.tube("Iron", (ux, yy, zb + 0.5), (ux, yy, zb + 3.0), 0.035, seg=6)
        for t in (0.33, 0.66):
            yy = -1.3 + (-3.3 + 1.3) * t
            k.tube("Iron", (ux, yy, dz0 + 0.5), (ux, yy, dz0 + 3.0), 0.035, seg=6)
    # wall lamp beside the door and a buzzer panel
    lx = f.x(door_u + dw / 2 + 1.6)
    k.box("Iron", (lx - 0.3, RF - 0.12, 9.3), (lx + 0.3, RF + 0.05, 10.3), bev=0.03)        # wall plate
    k.box("Iron", (lx - 0.06, RF - 0.85, 9.88), (lx + 0.06, RF - 0.1, 10.03), bev=0)       # arm
    k.lathe("Lamp", [(0, -0.7), (0.22, -0.65), (0.3, -0.2), (0.26, 0.0), (0, 0.02)], seg=10,
            M=_translate(lx, RF - 0.75, 9.75))                                              # lantern glass
    k.lathe("Iron", [(0, -0.02), (0.34, 0.0), (0.18, 0.2), (0, 0.24)], seg=10,
            M=_translate(lx, RF - 0.75, 9.75))                                              # cap, hangs off the arm
    bu = door_u - (dw / 2 + 1.4)
    k.box("Metal", (f.x(bu) - 0.3, RF - 0.1, 5.4), (f.x(bu) + 0.3, RF + 0.05, 6.6), bev=0.03)
    a.light("Lamp", brightness=0.4, range_=14)
    belt_and_top(f, OAK_LEN, 0.0)


def _translate(x, y, z):
    from mathutils import Matrix
    return Matrix.Translation((x, y, z))


# ------------------------------------------------------------------ fire escape (Main St, columns B-C)
FE_U0, FE_U1 = 13.2, 35.2          # platform ends (u, Main St)
FE_Y0, FE_Y1 = WF + 0.1, -4.6      # platform from 0.1 inside the wall face out to -4.6
STAIR_Y = (-4.35, -2.75)           # stair runs along the outer half
DECKS = [GROUND + ST * i for i in range(4)]       # 16.5 32.5 48.5 64.5 (absolute height above the sidewalk)
RUN = 13.4


def fire_escape(k):
    f = F(k, -1)
    ys0, ys1 = STAIR_Y
    flights = []                                   # (z0, u_bottom, u_top)
    for i, z in enumerate(DECKS[:-1]):
        ub, ut = (33.6, 33.6 - RUN) if i % 2 == 0 else (14.8, 14.8 + RUN)
        flights.append((z, ub, ut))
    for i, z in enumerate(DECKS):
        # hatch where the flight from below arrives
        hatch = None
        if i > 0:
            _z0, ub, ut = flights[i - 1]
            hatch = tuple(sorted((ut, ut + (ub - ut) / RUN * 5.0)))
        f.box("Iron", FE_U0, FE_U1, -2.75, FE_Y0, z - 0.14, z, bev=0)                   # inner deck strip
        if hatch is None:
            f.box("Iron", FE_U0, FE_U1, FE_Y1, -2.7, z - 0.14, z, bev=0)
        else:
            if hatch[0] > FE_U0:
                f.box("Iron", FE_U0, hatch[0], FE_Y1, -2.7, z - 0.14, z, bev=0)
            if hatch[1] < FE_U1:
                f.box("Iron", hatch[1], FE_U1, FE_Y1, -2.7, z - 0.14, z, bev=0)
        # deck slats (grating read) on top of the inner strip
        u = FE_U0 + 0.5
        while u < FE_U1 - 0.3:
            f.box("Iron", u - 0.06, u + 0.06, -2.75, FE_Y0, z, z + 0.06, bev=0)
            u += 0.9
        # rim angles
        f.box("Iron", FE_U0, FE_U1, FE_Y1 - 0.05, FE_Y1 + 0.12, z - 0.45, z + 0.08, bev=0)
        for ue in (FE_U0, FE_U1 - 0.15):
            f.box("Iron", ue, ue + 0.15, FE_Y1, FE_Y0, z - 0.45, z + 0.08, bev=0)
        # railing: top rail, bottom rail, bars (front and both ends)
        top = z + 3.2
        f.box("Iron", FE_U0, FE_U1, FE_Y1 - 0.05, FE_Y1 + 0.12, top - 0.12, top, bev=0)
        f.box("Iron", FE_U0, FE_U1, FE_Y1 - 0.05, FE_Y1 + 0.12, z + 0.45, z + 0.55, bev=0)
        for ue in (FE_U0, FE_U1 - 0.15):
            f.box("Iron", ue, ue + 0.15, FE_Y1, FE_Y0, top - 0.12, top, bev=0)
        n = int((FE_U1 - FE_U0) / 0.75)
        for j in range(n + 1):
            u = FE_U0 + 0.05 + (FE_U1 - FE_U0 - 0.1) * j / n
            f.box("Iron", u - 0.04, u + 0.04, FE_Y1 - 0.01, FE_Y1 + 0.07, z + 0.05, top - 0.1, bev=0)
        for ue in (FE_U0 + 0.075, FE_U1 - 0.075):
            yy = FE_Y1 + 0.7
            while yy < FE_Y0 - 0.3:
                f.box("Iron", ue - 0.04, ue + 0.04, yy - 0.04, yy + 0.04, z + 0.05, top - 0.1, bev=0)
                yy += 0.75
        # brackets: diagonal struts from a wall plate to the outer rim
        for ub in (FE_U0 + 0.6, (FE_U0 + FE_U1) / 2, FE_U1 - 0.6):
            f.box("Iron", ub - 0.25, ub + 0.25, WF - 0.08, WF + 0.05, z - 4.3, z - 3.3, bev=0.02)
            k.tube("Iron", (f.x(ub), WF - 0.04, z - 3.8), (f.x(ub), FE_Y1 + 0.1, z - 0.35), 0.08, seg=6)
            k.tube("Iron", (f.x(ub), FE_Y0, z - 0.3), (f.x(ub), FE_Y1 + 0.05, z - 0.3), 0.07, seg=6)
    # flights: two stringers, treads, an outer handrail
    for z0, ub, ut in flights:
        for yy in (ys0, ys1):
            pts = [(f.x(ub), z0 - 0.5), (f.x(ub), z0 + 0.1), (f.x(ut), z0 + ST + 0.1), (f.x(ut), z0 + ST - 0.5)]
            if f.x(ub) > f.x(ut):
                pts = pts[::-1]
            tf_prism_y(k, "Iron", pts, yy - 0.07, yy + 0.07)
        nst = 20
        for j in range(1, nst):
            uu = ub + (ut - ub) * j / nst
            zz = z0 + ST * j / nst
            f.box("Iron", uu - 0.38, uu + 0.38, ys0 + 0.06, ys1 - 0.06, zz - 0.08, zz, bev=0)
        k.tube("Iron", (f.x(ub), ys0, z0 + 3.0), (f.x(ut), ys0, z0 + ST + 3.0), 0.06, seg=6)
        k.tube("Iron", (f.x(ub), ys0, z0 + 0.1), (f.x(ub), ys0, z0 + 3.0), 0.05, seg=6)
    # drop ladder (stowed) from the 2nd-floor deck at the west end, its foot just above the storefront awning
    z = DECKS[0]
    lu0, lu1 = FE_U0 + 0.5, FE_U0 + 2.1
    ly = FE_Y1 - 0.25
    for uu in (lu0, lu1):
        f.box("Iron", uu - 0.06, uu + 0.06, ly - 0.06, ly + 0.06, 12.6, z + 3.3, bev=0)
    rz = 13.0
    while rz < z + 3.0:
        k.tube("Iron", (f.x(lu0), ly, rz), (f.x(lu1), ly, rz), 0.045, seg=6)
        rz += 1.0
    for zz in (z + 0.3, z + 3.0):
        f.box("Iron", lu0 - 0.1, lu1 + 0.1, ly - 0.08, FE_Y1 + 0.1, zz - 0.06, zz + 0.06, bev=0)
    k.nocollide.update(["Iron"])


def tf_prism_y(k, role, pts, y0, y1):
    """(x, z) outline extruded along y (no back drop: these never touch the wall plane)."""
    bm = bmesh.new()
    A = [bm.verts.new((x, y0, z)) for x, z in pts]
    B = [bm.verts.new((x, y1, z)) for x, z in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bm.faces.new(A)
    bm.faces.new(B[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    k.put(role, bm)


# ------------------------------------------------------------------ build
def build(lib, name, roles, fn, notes):
    with lib.asset(name, category=CAT, collision="Box") as a:
        k = K(a, 1.0, roles, seams=False)
        k.flat += [(2, 0.0)]
        fn(a, k)
        k.nocollide.update(roles.keys())          # view-only: no collision, no query (cleaning raycasts)
        k.done("")
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (notes + f" Blender bbox x {lo.x:.3f}..{hi.x:.3f}, y {lo.y:.3f}..{hi.y:.3f}, "
                                  f"z {lo.z:.3f}..{hi.z:.3f} (corner at x 0, wall plane y 0).")
        print("BBOX", name, f"{lo.x:.3f} {hi.x:.3f} {lo.y:.3f} {hi.y:.3f} {lo.z:.3f} {hi.z:.3f}")


def main():
    lib = Library("gen_walkup_exterior")
    mu = "Apt 3F walk-up, Main St face (front = Main St, u = 0 at the Oak Ave corner = Blender x 0, x = -u)."
    ou = "Apt 3F walk-up, Oak Ave face (front = Oak Ave, u = 0 at the Main St corner = Blender x 0, x = +u)."
    build(lib, "WalkupExtMainGround", ROLES_GR, lambda a, k: main_ground(k),
          mu + " Ground storey 16.5: bodega storefront, recessed shop door, awning, belt course.")
    build(lib, "WalkupExtMainUpper", ROLES_UP, lambda a, k: upper(k, -1, MAIN_LEN, MAIN_WIN, start=-0.6),
          mu + " One 16-stud storey, 3 windows (floors 2, 4, 5; floor 3 in stand-ins).")
    build(lib, "WalkupExtMainUpper3F", ROLES_UP,
          lambda a, k: upper(k, -1, MAIN_LEN, MAIN_WIN, open_cols=(0, 2), start=-0.6),
          mu + " Floor 3 of the real map: columns A and C are open, the apartment's own windows sit behind.")
    build(lib, "WalkupExtMainCornice", ROLES_CO, lambda a, k: cornice(k, -1, MAIN_LEN),
          mu + " Corbelled parapet and coping on the roof line.")
    build(lib, "WalkupExtOakGround", ROLES_GR, oak_ground,
          ou + " Ground storey 16.5: corner storefront, brick base with windows, stoop entrance with lamp.")
    build(lib, "WalkupExtOakUpper", ROLES_UP,
          lambda a, k: (k.flat.append((0, 0.0)), upper(k, +1, OAK_LEN, [(u, 5.25) for u in OAK_BAYS])),
          ou + " One 16-stud storey, 10 windows (floors 2-5).")
    build(lib, "WalkupExtOakCornice", ROLES_CO, lambda a, k: cornice(k, +1, OAK_LEN),
          ou + " Corbelled parapet and coping on the roof line.")
    build(lib, "WalkupFireEscape", ROLES_FE, lambda a, k: fire_escape(k),
          mu + " Fire escape over columns B-C, decks at 16.5 / 32.5 / 48.5 / 64.5 above the sidewalk (Blender z "
               "is height above the sidewalk), stowed drop ladder to 12.6 (clears the awning). y 0 = the body's wall plane.")
    lib.finish(gap=4.0)


main()
