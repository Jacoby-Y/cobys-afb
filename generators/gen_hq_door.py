"""Animated sectional door for the Big Boy HQ bays (ShopBayWall21's 15 x 18 opening).

Six separate sections that roll up a curved track and back under the roof joists, plus the static curve,
horizontal track, rear cross angle and torsion shaft. The straight vertical tracks already ship with
ShopOverheadDoor15 (kit_shop); this adds everything above them.

Brief
- Seen close up from the HQ bay, filmed during the van departure. Same look as ShopOverheadDoor15: white ribbed
  sections, one row of six navy-framed lites (section 5), navy bottom retainer and handle, rubber seal.
- Opening space: origin = bottom centre of the opening on the wall line, +Y = into the shop, z up.
- Track path (roller axis): up at y = YW to z = ZC, quarter circle radius RAD toward +Y, then level at ZC + RAD.
  The game (DepartureClient) moves each section along the same path, so these numbers are written to the notes.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Asset, Library, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "shop_navy": ("14233F", 0.45, 0.15, "SmoothPlastic", 0),
    "shop_white": ("F6F5EF", 0.5, 0.0, "SmoothPlastic", 0),
})

OW, OH = 15.0, 18.0
NSEC, WIN = 6, 4
LX = OW / 2 + 0.25
LY0, LY1 = 0.80, 1.05
Z0, Z1 = 0.10, OH + 0.25
SH = (Z1 - Z0) / NSEC
TX0, TX1 = LX + 0.1, LX + 0.46
YW = 1.04                       # roller axis (y) on the vertical track
ZC, RAD = 24.8, 1.6             # curve start height and radius
Y_END = 12.6                    # end of the level track
WALL = 0.75                     # wall inside face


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


def rb(a, role, lo, hi, sw, bev=0.02):
    return a.rbox(role, lo, hi, sw, bev=bev, seg=1, keep=True)


def panel_with_lites(a, k, za, zb, lites):
    """Window section: one slab with six through-holes."""
    xs = sorted({-LX, LX} | {v for l in lites for v in l[:2]})
    hz0, hz1 = lites[0][2], lites[0][3]
    rb(a, f"Panel{k}", (-LX, LY0, za), (LX, LY1, hz0), "shop_white", 0.04)
    rb(a, f"Panel{k}", (-LX, LY0, hz1), (LX, LY1, zb), "shop_white", 0.04)
    for xa, xb in zip(xs, xs[1:]):
        if not any(abs(l[0] - xa) < 1e-6 for l in lites):
            rb(a, f"Panel{k}", (xa, LY0, hz0 - 0.02), (xb, LY1, hz1 + 0.02), "shop_white", 0.012)


def door(a):
    for k in range(NSEC):
        n = k + 1
        za, zb = Z0 + k * SH, Z0 + (k + 1) * SH
        lo, hi = za + 0.012, zb - 0.012          # a hairline shadow joint between sections
        if k == WIN:
            nl = 6
            pitch = 2 * (LX - 0.35) / nl
            lites = []
            for i in range(nl):
                xc = -LX + 0.35 + pitch * (i + 0.5)
                lites.append((xc - 0.95, xc + 0.95, za + 1.0, za + 2.05))
            panel_with_lites(a, n, lo, hi, lites)
            for x0, x1, z0, z1 in lites:
                for xa, xb, fa, fb in ((x0 - 0.14, x1 + 0.14, z1, z1 + 0.14), (x0 - 0.14, x1 + 0.14, z0 - 0.14, z0),
                                       (x0 - 0.14, x0, z0, z1), (x1, x1 + 0.14, z0, z1)):
                    rb(a, f"Trim{n}", (xa, LY0 - 0.06, fa), (xb, LY0 + 0.01, fb), "shop_navy", 0.012)
                rb(a, f"Glass{n}", (x0 - 0.03, 0.9, z0 - 0.03), (x1 + 0.03, 0.95, z1 + 0.03), "glass", 0.005)
        else:
            rb(a, f"Panel{n}", (-LX, LY0, lo), (LX, LY1, hi), "shop_white", 0.05)
            for f in (0.36, 0.64):                # embossed ribs
                zr = za + SH * f
                rb(a, f"Panel{n}", (-LX + 0.3, LY0 - 0.025, zr - 0.05), (LX - 0.3, LY0 + 0.01, zr + 0.05),
                   "shop_white", 0.015)
        if k >= 3:                                # strut on the inside
            zs = za + SH * 0.5
            rb(a, f"Panel{n}", (-LX + 0.2, LY1 - 0.01, zs - 0.12), (LX - 0.2, LY1 + 0.14, zs + 0.12), "shop_white")
        # hinge leaves and rollers on this section's two edges (they travel with it)
        for zj in (za + 0.28, zb - 0.28):
            for x in (-4.0, 0.0, 4.0):
                rb(a, f"Hardware{n}", (x - 0.2, LY1 - 0.01, zj - 0.25), (x + 0.2, LY1 + 0.05, zj + 0.25),
                   "steel", 0.01)
            for s in (-1, 1):
                xa, xb = sorted((s * (LX - 0.45), s * (LX - 0.05)))
                rb(a, f"Hardware{n}", (xa, LY1 - 0.01, zj - 0.28), (xb, YW + 0.06, zj + 0.28), "steel", 0.01)
                a.tube(f"Hardware{n}", (s * (LX - 0.25), YW, zj), (s * (TX0 + 0.18), YW, zj), 0.045, 0.045,
                       "steel", seg=8, keep=True)
                a.lathe(f"Hardware{n}", [(0, -0.05), (0.15, -0.05), (0.15, 0.05), (0, 0.05)], "steel", seg=12,
                        loc=(s * (TX0 + 0.13), YW, zj), rot=(0, math.pi / 2, 0), keep=True)
    # navy bottom retainer, rubber seal, lift handle (section 1)
    rb(a, "Trim1", (-LX, LY0 - 0.03, Z0), (LX, LY1 + 0.03, Z0 + 0.22), "shop_navy", 0.02)
    rb(a, "Seal1", (-LX + 0.02, 0.84, 0.0), (LX - 0.02, 1.01, Z0 + 0.04), "rubber", 0.03)
    yh = LY0 - 0.22
    a.tube("Trim1", (-0.5, yh, 1.6), (0.5, yh, 1.6), 0.055, 0.055, "shop_navy", seg=10, cap_round=0.8, keep=True)
    for x in (-0.4, 0.4):
        a.tube("Trim1", (x, LY0 + 0.01, 1.6), (x, yh, 1.6), 0.04, 0.04, "shop_navy", seg=8, keep=True)


def path_points():
    """(y, z, ny, nz) along the roller path above the straight track; n = normal toward the shop / down."""
    pts = [(YW, ZC - 0.02, 1.0, 0.0)]
    for i in range(0, 13):
        t = math.radians(90 * i / 12)
        pts.append((YW + RAD * (1 - math.cos(t)), ZC + RAD * math.sin(t), math.cos(t), -math.sin(t)))
    pts.append((Y_END, ZC + RAD, 0.0, -1.0))
    return pts


def sweep_rect(a, role, x0, x1, n0, n1, sw):
    """Rectangle (x0..x1) x (n0..n1 across the path) swept along the track path."""
    bm = bmesh.new()
    rings = []
    for y, z, ny, nz in path_points():
        rings.append([bm.verts.new((x, y + ny * n, z + nz * n)) for x, n in
                      ((x0, n0), (x1, n0), (x1, n1), (x0, n1))])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    a._finish(role, bm, sw)


def tracks(a):
    n_in, n_out = -0.20, 0.26          # same channel width as the vertical track (y 0.84..1.30)
    for s in (-1, 1):
        for x0, x1, n0, n1 in ((TX1 - 0.06, TX1, n_in, n_out), (TX0, TX1, n_in, n_in + 0.05),
                               (TX0, TX1, n_out - 0.05, n_out)):
            xa, xb = sorted((s * x0, s * x1))
            sweep_rect(a, "Track", xa, xb, n0, n1, "steel")
        # flag bracket: ties the start of the curve back to the wall angle
        xa, xb = sorted((s * (TX1 - 0.01), s * (TX1 + 0.09)))
        a.rbox("Bracket", (xa, WALL - 0.01, ZC - 0.5), (xb, YW + 0.3, ZC + 0.35), "steel_dk", bev=0.02)
    zh = ZC + RAD
    # rear cross angle, up against the joists (bottom of joists = 27.0)
    a.rbox("Cross", (-TX1 - 0.1, Y_END - 0.45, zh + 0.19), (TX1 + 0.1, Y_END - 0.1, 27.02), "steel_dk", bev=0.02)
    for s in (-1, 1):
        xa, xb = sorted((s * TX0, s * (TX1 + 0.1)))
        a.rbox("Stop", (xa, Y_END - 0.08, zh - 0.3), (xb, Y_END + 0.08, zh + 0.22), "steel_dk", bev=0.02)
    # torsion shaft, drums, springs and wall brackets above the door
    ys, zs = 0.97, 25.55
    a.tube("Shaft", (-TX0 + 0.02, ys, zs), (TX0 - 0.02, ys, zs), 0.07, 0.07, "steel_dk", seg=10)
    for x in (-7.35, 7.35):
        a.lathe("Drum", [(0, -0.14), (0.28, -0.14), (0.28, -0.08), (0.2, -0.06), (0.2, 0.06), (0.28, 0.08),
                         (0.28, 0.14), (0, 0.14)], "steel", seg=18, loc=(x, ys, zs), rot=(0, math.pi / 2, 0))
    for x in (-2.0, 2.0):
        for i in range(22):
            a.lathe("Spring", [(0.065, -0.045), (0.19, -0.02), (0.19, 0.02), (0.065, 0.045)], "steel_dk", seg=12,
                    loc=(x + (i - 10.5) * 0.085, ys, zs), rot=(0, math.pi / 2, 0), closed=True)
    for x in (-7.0, 0.0, 7.0):
        a.rbox("Bracket", (x - 0.12, WALL - 0.01, zs - 0.3), (x + 0.12, ys + 0.05, zs + 0.3), "steel_dk", bev=0.02)


lib = Library("gen_hq_door")
with lib.asset("ShopSectionDoor15", "KitShop", "Box") as a:
    door(a)
    tracks(a)
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    a.rec["notes"] = (
        "Animated sectional door for ShopOverheadDoor15's vertical tracks. Sections 1 (bottom) to 6: parts "
        "Panel<n>, Trim<n>, Glass<n>, Hardware<n>, Seal1. Track path in opening space: straight up at y "
        f"{YW} to z {ZC}, quarter circle r {RAD} into the shop, level at z {ZC + RAD}. Section edges z = "
        f"{Z0} + n * {SH:.4f}. Build origin inside the bbox: y offset {-(lo.y + hi.y) / 2:.3f}.")
lib.finish()
