"""Y7 street: road section, curb + gutter, sidewalk, driveway slab / ramp / apron, mailbox, fire hydrant.

Sizes copy the old Suburban House (reference/suburban-house/HouseYard.py): street 22 wide (y -92..-70), top z 0.15; curb 2 wide,
top 0.45; sidewalk 6 wide, top 0.3, joints every 6; driveway 30 wide, top 0.3, joints every 10 + a centre joint;
driveway ramp 2 long 0.3 -> 0.6; apron = the dipped curb cut (30 wide, street 0.17 -> sidewalk 0.3).
Front = -Y = the street side for every piece. 1 unit = 1 stud. Pivot bottom centre.

Tiling pieces (line them up along X, or along Y for the driveway) - seams are hidden inside a joint groove:
- RoadA        40 long (X), 22 wide. Dashed centre line (5 on / 5 off) and edge lines tile at 40.
- CurbA        20 long (X). Curb + gutter pan, 2 panels with a joint. Street side (-Y) is the gutter.
- SidewalkA    12 long (X), 6 wide, 2 panels (joint every 6).
- DrivewaySlabA 10 long (Y), 30 wide, 2 panels across (centre joint), tiles along Y (old driveway = 5 tiles).
Not tiling: DrivewayApronA (30 wide cut: 26 slope + 2 flared wing each side), DrivewayRampA (30 x 2),
MailboxA, HydrantA.
Cleaning (pressure wash): <Asset>_CleanSurface on SidewalkA, DrivewaySlabA, DrivewayRampA, DrivewayApronA = one
mesh of per-panel top slivers (0.02 above the slab, joints stay un-washed), like the old CA_PressureWash_* parts.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_bath import join_parts, no_collide  # noqa: E402

PALETTE.update({
    "line_w": ("ECECE4", 0.6, 0.0, "SmoothPlastic", 0),
    "line_y": ("F0C02E", 0.6, 0.0, "SmoothPlastic", 0),
    "hydrant": ("D6352D", 0.45, 0.1, "SmoothPlastic", 0),
    "hydrant_cap": ("E9E3D6", 0.45, 0.1, "SmoothPlastic", 0),
    "mail_flag": ("D23A2E", 0.5, 0.0, "SmoothPlastic", 0),
})

STREET_TOP, CURB_TOP, WALK_TOP = 0.15, 0.45, 0.3
GUT, CB_BACK = -1.2, 0.6          # curb section: gutter lip y, back y


# ------------------------------------------------------------------ helpers
def prism(a, role, pts, axis, c0, c1, swatch, bev=0.03, keep=False, post=None):
    """Extrude a 2D outline along an axis. axis "x": pts are (y, z); axis "y": pts are (x, z)."""
    bm = bmesh.new()
    vs = [bm.verts.new((c0, p, z) if axis == "x" else (p, c0, z)) for p, z in pts]
    f = bm.faces.new(vs)
    res = bmesh.ops.extrude_face_region(bm, geom=[f])
    d = (c1 - c0, 0, 0) if axis == "x" else (0, c1 - c0, 0)
    bmesh.ops.translate(bm, vec=d, verts=[g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev > 0:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES",
                        clamp_overlap=True)
    if post:
        post(bm)
    return a._finish(role, bm, swatch, keep=keep)


def hull(a, role, pts, swatch, keep=False):
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return a._finish(role, bm, swatch, keep=keep)


def split(lo, hi, n, gap):
    """n equal panels between lo and hi with `gap` between them -> [(a, b)]. Outer ends are NOT inset."""
    w = (hi - lo - gap * (n - 1)) / n
    return [(lo + i * (w + gap), lo + i * (w + gap) + w) for i in range(n)]


def slab(a, W, L, h, nx, ny, joint=0.3, ins_x=False, ins_y=False, clean=True, bev=0.04):
    """Concrete slab of nx x ny panels (W along X, L along Y, top z = h). Joint grooves show a darker base.
    ins_x / ins_y inset the outer panel ends by half a joint so copies tile with a full joint at the seam."""
    ix, iy = joint / 2 if ins_x else 0.0, joint / 2 if ins_y else 0.0
    xs = split(-W / 2 + ix, W / 2 - ix, nx, joint)
    ys = split(-L / 2 + iy, L / 2 - iy, ny, joint)
    a.rbox("Base", (-W / 2 + 0.02, -L / 2 + 0.02, 0.0), (W / 2 - 0.02, L / 2 - 0.02, h - 0.1), "concrete_dk", bev=0.02)
    cl = []
    for i, (x0, x1) in enumerate(xs):
        for j, (y0, y1) in enumerate(ys):
            a.rbox(f"Panel{i}{j}", (x0, y0, 0.0), (x1, y1, h), "concrete", bev=bev, seg=1)
            if clean:
                cl.append(a.rbox(f"CleanSurface{i}{j}", (x0 + 0.06, y0 + 0.06, h - 0.02), (x1 - 0.06, y1 - 0.06, h + 0.02),
                                 "concrete", bev=0.01, keep=True))
    if clean:
        join_parts(a, cl)
        cl[0].name = cl[0].data.name = f"{a.name}_CleanSurface"


# ------------------------------------------------------------------ RoadA
def road(lib, name="RoadA", L=40.0, W=22.0):
    with lib.asset(name, category="Street", collision="Box",
                   notes=f"Tiles along X every {L:g} (centre dashes are 5 on / 5 off centred in each tile, edge lines "
                         f"run to the ends). Top z {STREET_TOP}, lines 0.03 raised. Front (-Y) = the house-side lane; "
                         f"curb it with CurbA at y = -{W / 2:g}.") as a:
        a.rbox("Slab", (-L / 2, -W / 2, 0.0), (L / 2, W / 2, STREET_TOP), "asphalt", bev=0.02)
        z0, z1 = STREET_TOP - 0.03, STREET_TOP + 0.03
        for s in (-1, 1):   # white edge lines 1.1 in from each edge
            a.rbox(f"EdgeLine{s}", (-L / 2, s * (W / 2 - 1.35), z0), (L / 2, s * (W / 2 - 0.85), z1), "line_w", bev=0.01)
        for i in range(int(L // 10)):   # yellow dashes, period 10, dash 5 centred
            xc = -L / 2 + 5 + 10 * i
            a.rbox(f"Dash{i}", (xc - 2.5, -0.25, z0), (xc + 2.5, 0.25, z1), "line_y", bev=0.01)


# ------------------------------------------------------------------ CurbA
def curb(lib, name="CurbA", L=20.0):
    with lib.asset(name, category="Street", collision="Box",
                   notes=f"Curb + gutter run, tiles along X every {L:g} (2 panels, joint grooves). Street/gutter side = "
                         f"-Y (gutter lip z {STREET_TOP}, meets the road top), curb top z {CURB_TOP}, back (+Y) meets "
                         f"the sidewalk (top {WALK_TOP}). Old house curb was 2 wide, top 0.45.") as a:
    # outline (y, z): gutter lip -> pan -> curb face with rounded top -> back
        prof = [(GUT, 0.0), (CB_BACK, 0.0), (CB_BACK, CURB_TOP - 0.05), (CB_BACK - 0.05, CURB_TOP),
                (-0.3, CURB_TOP), (-0.4, CURB_TOP - 0.06), (-0.46, 0.2), (-0.7, STREET_TOP + 0.02),
                (GUT, STREET_TOP)]
        j = 0.15
        a.rbox("Base", (-L / 2, GUT + 0.02, 0.0), (L / 2, CB_BACK - 0.02, 0.1), "concrete_dk", bev=0.02)
        for i, (x0, x1) in enumerate(split(-L / 2 + j / 2, L / 2 - j / 2, 2, j)):
            prism(a, f"Panel{i}", prof, "x", x0, x1, "concrete", bev=0.03)


# ------------------------------------------------------------------ SidewalkA
def sidewalk(lib, name="SidewalkA", L=12.0, W=6.0):
    with lib.asset(name, category="Street", collision="Box",
                   notes=f"Sidewalk section, tiles along X every {L:g} (joint every {L / 2:g}, seam joint included). "
                         f"{W:g} wide, top z {WALK_TOP}. CleanSurface = pressure-wash tops (0.02 proud).") as a:
        slab(a, L, W, WALK_TOP, 2, 1, ins_x=True)


# ------------------------------------------------------------------ driveway
def driveway_slab(lib, name="DrivewaySlabA", W=30.0, L=10.0):
    with lib.asset(name, category="Street", collision="Box",
                   notes=f"Driveway slab {W:g} wide x {L:g} long, 2 panels across (centre joint), top z {WALK_TOP}. "
                         f"Tiles along Y every {L:g} (old driveway = 5 tiles, Y -62..-12). CleanSurface = pressure-wash "
                         f"tops. Garage is +Y.") as a:
        slab(a, W, L, WALK_TOP, 2, 1, ins_y=True)


def driveway_ramp(lib, name="DrivewayRampA", W=30.0, L=2.0):
    with lib.asset(name, category="Street", collision="Box",
                   notes=f"Wedge from the driveway (top z {WALK_TOP}) up to the garage floor (z 0.6) over {L:g} studs. "
                         f"Rises toward +Y. Place it directly after the last DrivewaySlabA tile.") as a:
        prof = [(-L / 2, 0.0), (L / 2, 0.0), (L / 2, 0.6), (-L / 2, WALK_TOP)]
        prism(a, "Body", prof, "x", -W / 2, W / 2, "concrete", bev=0.03)
        k, d = (0.6 - WALK_TOP) / L, 0.02
        zz = lambda y: WALK_TOP + (y + L / 2) * k   # noqa: E731
        y0, y1 = -L / 2 + 0.05, L / 2 - 0.05
        top = [(y0, zz(y0) - d), (y1, zz(y1) - d), (y1, zz(y1) + d), (y0, zz(y0) + d)]
        prism(a, "CleanSurface", top, "x", -W / 2 + 0.06, W / 2 - 0.06, "concrete", bev=0.01, keep=True)


def driveway_apron(lib, name="DrivewayApronA", W=30.0, wing=2.0):
    cw = W - 2 * wing
    with lib.asset(name, category="Street", collision="Box",
                   notes=f"Dipped curb cut: {cw:g} wide ramp (street side z 0.17 -> sidewalk side z {WALK_TOP}) with a "
                         f"{wing:g} flared wing each side (curb top {CURB_TOP} -> blends in). {W:g} wide total, "
                         f"{CB_BACK - GUT:g} deep: replaces the CurbA run over the driveway. Street = -Y. "
                         f"CleanSurface = pressure-wash top of the ramp.") as a:
        zf, zb = STREET_TOP + 0.02, WALK_TOP
        prof = [(GUT, 0.0), (CB_BACK, 0.0), (CB_BACK, zb), (GUT, zf)]
        prism(a, "Ramp", prof, "x", -cw / 2, cw / 2, "concrete", bev=0.03)
        for s in (-1, 1):
            xo, xi = s * W / 2, s * cw / 2
            hull(a, f"Wing{s}", [(xo, GUT, 0), (xi, GUT, 0), (xo, CB_BACK, 0), (xi, CB_BACK, 0),
                                 (xo, GUT, CURB_TOP), (xo, CB_BACK, CURB_TOP), (xi, CB_BACK, zb), (xi, GUT, zf)],
                 "concrete")
        k = (zb - zf) / (CB_BACK - GUT)
        zz = lambda y: zf + (y - GUT) * k   # noqa: E731
        y0, y1, d = GUT + 0.06, CB_BACK - 0.06, 0.02
        top = [(y0, zz(y0) - d), (y1, zz(y1) - d), (y1, zz(y1) + d), (y0, zz(y0) + d)]
        prism(a, "CleanSurface", top, "x", -cw / 2 + 0.06, cw / 2 - 0.06, "concrete", bev=0.01, keep=True)


# ------------------------------------------------------------------ MailboxA
def mailbox(lib, name="MailboxA"):
    with lib.asset(name, category="Street", collision="Box", notes="") as a:
        w, zb, rect, ln = 0.6, 3.7, 0.55, 1.05     # half width, box bottom, straight side height, half length
        arch = [(-w, 0), (w, 0), (w, rect)] + [(w * math.cos(math.pi * k / 8), rect + w * math.sin(math.pi * k / 8))
                                              for k in range(1, 8)] + [(-w, rect)]
        arch = [(x, z + zb) for x, z in arch]

        def pocket(bm):   # hollow the open front (-Y) face: inset the rim, push the opening in
            f = max((f for f in bm.faces if f.normal.y < -0.9), key=lambda f: f.calc_area())
            r = bmesh.ops.inset_region(bm, faces=[f], thickness=0.07, depth=0)
            f2 = r["faces"][0] if r.get("faces") else f
            ext = bmesh.ops.extrude_face_region(bm, geom=[f])
            bmesh.ops.translate(bm, vec=(0, 1.9, 0), verts=[g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

        prism(a, "Body", arch, "y", -ln, ln, "blk_metal", bev=0.05, post=pocket)
        a.tube("RollSeam", (-w - 0.01, -ln + 0.02, zb + 0.2), (-w - 0.01, ln - 0.02, zb + 0.2), 0.03, 0.03, "blk_metal", seg=6)
        # door: same outline, hinged on its bottom edge (zb) at the front
        dr = prism(a, "Door", arch, "y", -ln - 0.1, -ln + 0.03, "blk_metal", bev=0.04, keep=True)
        knob = a.tube("DoorKnob", (0, -ln - 0.1, zb + rect + 0.5), (0, -ln - 0.24, zb + rect + 0.5), 0.1, 0.07, "blk_metal",
                      seg=10, cap_round=0.4, keep=True)
        lip = a.rbox("DoorLip", (-0.38, -ln - 0.14, zb + 0.28), (0.38, -ln - 0.09, zb + 0.34), "blk_metal", bev=0.01,
                     keep=True)
        join_parts(a, [dr, knob, lip])
        # post, shelf, braces
        a.rbox("Post", (-0.27, -0.27, 0.0), (0.27, 0.27, zb - 0.05), "teak", bev=0.06, seg=2)
        a.rbox("PostCap", (-0.34, -0.34, zb - 0.32), (0.34, 0.34, zb - 0.2), "teak", bev=0.04, seg=2)
        a.rbox("Shelf", (-0.5, -ln + 0.25, zb - 0.22), (0.5, ln - 0.15, zb + 0.02), "teak", bev=0.05, seg=2)
        a.rbox("Foot", (-0.38, -0.38, 0.0), (0.38, 0.38, 0.25), "teak", bev=0.05, seg=2)
        # flag: pivot pin on the +X side, arm hinged at (w, 0.5, zb + 0.4)
        py, pz = 0.5, zb + 0.4
        a.tube("FlagPin", (w - 0.05, py, pz), (w + 0.2, py, pz), 0.11, 0.11, "steel_dk", seg=10)
        arm = a.rbox("FlagArm", (w + 0.08, py - 0.08, pz - 0.12), (w + 0.2, py + 0.08, pz + 1.15), "mail_flag", bev=0.03,
                     keep=True)
        pl = a.rbox("FlagPlate", (w + 0.08, py + 0.08, pz + 0.65), (w + 0.2, py + 0.62, pz + 1.15), "mail_flag", bev=0.03,
                    keep=True)
        join_parts(a, [arm, pl])
        arm.name = arm.data.name = f"{a.name}_Flag"
        no_collide(a, "Door", "Flag", "FlagPin", "DoorKnob", "RollSeam")
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
        a.rec["notes"] = (f"Rural mailbox on a post. Pivot = bbox centre, so the post sits {-cx:+.2f} in X from the pivot "
                          f"(flag side). Front (-Y) = street. MailboxA_Door (moving, non-colliding): hinge line along X at "
                          f"y = {-ln - 0.1 - cy:+.2f}, z = {zb - lo.z:.2f} above the pivot (bottom edge); rotate about X so "
                          f"the top swings toward -Y, up to ~100 deg. MailboxA_Flag (moving): pivot along X at "
                          f"x = {w + 0.14 - cx:+.2f}, y = {py - cy:+.2f}, z = {pz - lo.z:.2f}; rotating ~ -90 deg about X "
                          f"drops it flat toward +Y. Old house mailbox at (10, -64), door toward the street. "
                          f"Box top {hi.z - lo.z:.2f}.")


# ------------------------------------------------------------------ HydrantA
def hydrant(lib, name="HydrantA"):
    with lib.asset(name, category="Street", collision="Hull", notes="") as a:
        prof = [(0, 0), (0.7, 0), (0.7, 0.1), (0.62, 0.18), (0.5, 0.26), (0.46, 0.42), (0.43, 0.7), (0.43, 2.0),
                (0.47, 2.08), (0.55, 2.14), (0.55, 2.3), (0.47, 2.36), (0.47, 2.5), (0.44, 2.66), (0.36, 2.85),
                (0.22, 2.97), (0, 3.02)]
        a.lathe("Barrel", prof, "hydrant", seg=20)
        a.lathe("Collar", [(0, 2.96), (0.24, 2.96), (0.24, 3.06), (0, 3.06)], "steel_dk", seg=16)
        a.tube("Nut", (0, 0, 3.04), (0, 0, 3.3), 0.17, 0.15, "steel_dk", seg=5)
        zn = 1.55
        for sx in (-1, 1):   # two hose nozzles (+-X)
            p0, p1, p2 = (sx * 0.3, 0, zn), (sx * 0.74, 0, zn), (sx * 0.9, 0, zn)
            a.tube(f"Nozzle{sx}", p0, p1, 0.26, 0.26, "hydrant", seg=16)
            a.tube(f"NozzleRing{sx}", (sx * 0.68, 0, zn), (sx * 0.78, 0, zn), 0.31, 0.31, "hydrant", seg=16)
            a.tube(f"Cap{sx}", p1, p2, 0.29, 0.29, "hydrant_cap", seg=16, cap_round=0.25)
            a.tube(f"CapNut{sx}", p2, (sx * 1.0, 0, zn), 0.1, 0.08, "steel_dk", seg=6)
        a.tube("Pumper", (0, -0.3, zn - 0.05), (0, -0.8, zn - 0.05), 0.34, 0.34, "hydrant", seg=18)
        a.tube("PumperRing", (0, -0.74, zn - 0.05), (0, -0.86, zn - 0.05), 0.4, 0.4, "hydrant", seg=18)
        a.tube("PumperCap", (0, -0.86, zn - 0.05), (0, -1.06, zn - 0.05), 0.37, 0.37, "hydrant_cap", seg=18, cap_round=0.25)
        a.tube("PumperNut", (0, -1.06, zn - 0.05), (0, -1.18, zn - 0.05), 0.11, 0.09, "steel_dk", seg=6)
        for k in range(4):   # base flange bolts
            ang = R(45 + 90 * k)
            c = (0.58 * math.cos(ang), 0.58 * math.sin(ang))
            a.tube(f"Bolt{k}", (c[0], c[1], 0.09), (c[0], c[1], 0.2), 0.07, 0.07, "steel_dk", seg=6)
        # chain from the +X cap eye to a ring on the barrel
        a.sweep("Chain", [(0.44, 0.1, 2.0), (0.62, 0.3, 1.72), (0.82, 0.12, 1.84), (0.96, 0.0, 1.78)], 0.025, "steel_dk")
        no_collide(a, "Chain")
        a.rec["notes"] = ("Dry-barrel fire hydrant, red. Hose nozzles +-X, pumper nozzle faces -Y (street). Chain is "
                          "non-colliding. Old house hydrant at (26, -66.6) on the sidewalk, ~3.15 tall (this one 3.3). "
                          "Place on the sidewalk 1.5 back from the curb face.")


if __name__ == "__main__":
    lib = Library("gen_street")
    road(lib)
    curb(lib)
    sidewalk(lib)
    driveway_slab(lib)
    driveway_ramp(lib)
    driveway_apron(lib)
    mailbox(lib)
    hydrant(lib)
    lib.finish()
