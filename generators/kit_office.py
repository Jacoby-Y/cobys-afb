"""Office kit: shell pieces for the Office Tower interior (floor 60). Library "kit_office", category "OfficeKit".

ASSET_LIB.md section 11 (Shell), numbers in kit/KIT_SPEC.md ("Office kit"). Same approach as the house
shell kit (kit_walls.py / kit_openings.py): pieces built on a wall line, chained on a grid, openings filled by units.

Brief
- Seen from inside the floor at standing height (avatar ~5) and, for the curtain wall, from the van platform outside.
  Read: a high-rise glass box. Tall light blue-grey glass between slim silver aluminium mullions every 4 studs, a low
  sill transom, a head transom and a dark spandrel band at the ceiling line. Inside: warm off-white drywall with a dark
  rubber cove base, painted hollow-metal door frames, wood-veneer doors with a narrow vision slit, a glass conference
  wall with a frosted manifestation band, a white T-bar ceiling, brushed steel elevator doors in a stone surround.
- Numbers: 1 unit = 1 stud. Office grid 4 studs. Ceiling 14 above the base (z = 0 = walkable floor top).
  Curtain wall line y = 0, depth 0.6 (y -0.3 .. 0.3), exterior = -Y. Partition walls 1.0 thick centred on the wall
  line. Doorway 4 x 9 (leaf 3.8 x 8.9 in a 0.1 hollow-metal frame). Van gate opening 10.5 wide x 10.6 tall.
- Silhouettes: bay = tall thin glass rectangle with a vertical bar on its left and two horizontal bands (sill, head).
  Elevator = 9 x 12 stone frame around a 6 x 9 steel double door with a lit strip above.
- Parts: glass to wipe = `<Asset>_CleanGlass` (kept, colliding for the curtain wall / partitions); door leaves are
  their own assets (OfficeDoorA, GlassDoorA, StairDoorA); elevator leaves kept as `_DoorLeft` / `_DoorRight`.
- Big Boy Movies: CurtainWallBayTallA (4 x 18 x 0.6, the 14 bay made 18 tall for the theater lobby storefront, with
  an extra door-head transom at 9.9 .. 10.5 splitting the glass into two _CleanGlass panes) and
  CurtainWallBayCornerTallA (0.7 x 0.7 x 18 corner post).
- Budget: walls / bays 300-1,200 tris, doors and elevator <= 2,500, signs and panels <= 600.
"""

import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Asset, Library, R, bbox  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402

PALETTE.update({
    "cw_glass": ("B4C8D2", 0.05, 0.0, "Glass", 0.4),        # curtain wall / partition glass, light blue-grey
    "alu": ("B9BEC3", 0.3, 0.8, "SmoothPlastic", 0),         # silver anodised aluminium
    "gasket": ("1F2124", 0.7, 0.0, "SmoothPlastic", 0),      # EPDM glazing gaskets
    "spandrel": ("3C4752", 0.2, 0.2, "SmoothPlastic", 0),    # opaque spandrel glass
    "office_wall": ("EDE7DB", 0.8, 0.0, "SmoothPlastic", 0),  # warm off-white paint
    "cove_base": ("34322F", 0.6, 0.0, "SmoothPlastic", 0),   # rubber cove base
    "hm_frame": ("50555C", 0.45, 0.2, "SmoothPlastic", 0),   # painted hollow-metal frame
    "veneer": ("B0804F", 0.5, 0.0, "SmoothPlastic", 0),      # wood veneer door
    "frost_band": ("E9EFF2", 0.35, 0.0, "Glass", 0.15),      # frosted film band on glass
    "ceiling_tile": ("ECEBE6", 0.9, 0.0, "SmoothPlastic", 0),
    "tbar": ("F6F6F3", 0.4, 0.1, "SmoothPlastic", 0),
    "steel_br": ("A9AEB3", 0.35, 0.85, "SmoothPlastic", 0),  # brushed stainless
    "stone_lobby": ("B5ADA2", 0.45, 0.0, "SmoothPlastic", 0),
    "fire_door": ("6E747C", 0.45, 0.1, "SmoothPlastic", 0),
    "exit_glow": ("2FD36E", 0.3, 0.0, "Neon", 0),
    "btn_glow": ("F2F4F0", 0.3, 0.0, "Neon", 0),
    "lcd_glow": ("FF9A3C", 0.3, 0.0, "Neon", 0),
})
REFLECTANCE.update({"alu": 0.1, "steel_br": 0.12, "tbar": 0.02, "hm_frame": 0.03})

CAT = "OfficeKit"
H = 14.0                     # floor to ceiling
CW_D = 0.3                   # curtain wall half depth
SILL, GL0, GL1, HEAD1, TOP0 = 0.6, 0.6, 12.1, 12.9, 13.8   # sill top, vision glass, head transom top, top rail
WT = 0.5                     # partition half thickness
PCD = "PreciseConvexDecomposition"


# ------------------------------------------------------------------ kept roles built from several pieces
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


# ------------------------------------------------------------------ helpers
def nc(ob):
    ob["collide"] = False
    return ob


def box(a, role, lo, hi, sw, collide=True, keep=False):
    """Unbevelled box (wall layers that tile end to end)."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    return prism_x(a, role, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, sw, collide, keep)


def prism_x(a, role, prof, x0, x1, sw, collide=True, keep=False):
    """(y, z) profile extruded along X, ends unbevelled so pieces tile."""
    bm = bmesh.new()
    A = [bm.verts.new((x0, y, z)) for y, z in prof]
    B = [bm.verts.new((x1, y, z)) for y, z in prof]
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bm.faces.new(A)
    bm.faces.new(list(reversed(B)))
    ob = a._finish(role, bm, sw, keep=keep)
    ob["collide"] = bool(collide)
    return ob


def prism_y(a, role, pts, y0, y1, sw, bev=0.02, keep=False):
    """Polygon in the XZ plane extruded from y0 to y1, chamfered."""
    bm = bmesh.new()
    f = [bm.verts.new((x, y0, z)) for x, z in pts]
    b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(f)
    bm.faces.new(b[::-1])
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((f[i], f[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    return a._finish(role, bm, sw, keep=keep)


def ring_slab(a, role, outer, hole, y0, y1, sw, bev=0.025, keep=False):
    """Slab (x0, x1, z0, z1) with a rectangular through-hole, every hard edge chamfered (no seams on the faces)."""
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
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
    bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                    affect="EDGES", clamp_overlap=True)
    return a._finish(role, bm, sw, keep=keep)


TO_NY = (R(90), 0, 0)     # lathe +Z -> -Y
TO_PY = (R(-90), 0, 0)    # lathe +Z -> +Y


def pivot_offset(a, y_ref=0.0):
    """y of a reference plane (built-space) relative to the library pivot (bbox centre)."""
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    return y_ref - (lo.y + hi.y) / 2


# ------------------------------------------------------------------ curtain wall
def cw_glass_gaskets(a, x0, x1, z0, z1, left=True):
    """Black gaskets where the glass meets the frame, both faces."""
    for s in (-1, 1):
        ya, yb = sorted((s * 0.045, s * 0.08))
        nc(a.rbox("Gasket", (x0, ya, z0), (x1, yb, z0 + 0.06), "gasket", bev=0.0))
        nc(a.rbox("Gasket", (x0, ya, z1 - 0.06), (x1, yb, z1), "gasket", bev=0.0))
        if left:
            nc(a.rbox("Gasket", (x0, ya, z0), (x0 + 0.06, yb, z1), "gasket", bev=0.0))


def cw_mullion(a, x0, z0=0.0, z1=H):
    """Mullion 0.3 wide from x0: interior body + exterior snap cap (proud, rounded)."""
    a.rbox("Mullion", (x0, -0.24, z0), (x0 + 0.3, CW_D, z1), "alu", bev=0.035, seg=1)
    a.rbox("MullionCap", (x0 + 0.025, -CW_D, z0), (x0 + 0.275, -0.22, z1), "alu", bev=0.03, seg=2)


def cw_transom(a, x0, x1, z0, z1):
    a.rbox("Transom", (x0, -0.24, z0), (x1, CW_D, z1), "alu", bev=0.03, seg=1)
    a.rbox("TransomCap", (x0, -CW_D, z0 + 0.06), (x1, -0.22, z1 - 0.06), "alu", bev=0.025, seg=2)


def cw_head(a, x0, x1):
    """Head transom, spandrel band and top rail between x0 and x1."""
    cw_transom(a, x0, x1, GL1, HEAD1)
    a.rbox("Spandrel", (x0, -0.12, HEAD1 - 0.02), (x1, 0.12, TOP0 + 0.02), "spandrel", bev=0.02)
    a.rbox("TopRail", (x0, -0.26, TOP0), (x1, CW_D, H), "alu", bev=0.03)


def curtain_bay(lib):
    with lib.asset("CurtainWallBayA", CAT, "Box") as a:
        x0, x1 = -2.0, 2.0
        cw_mullion(a, x0)
        xi = x0 + 0.28                     # transoms run from the mullion to the bay edge (next bay's mullion)
        cw_transom(a, xi, x1, 0.0, SILL)
        cw_head(a, xi, x1)
        a.rbox("CleanGlass", (x0 + 0.22, -0.045, GL0 - 0.05), (x1, 0.045, GL1 + 0.05), "cw_glass", bev=0.01)
        cw_glass_gaskets(a, xi, x1, GL0, GL1)
        a.rec["notes"] = (
            "Curtain wall bay, 4 wide (pivot = bay centre on the wall line, base = floor), 14 tall, 0.6 deep "
            "(y -0.3 .. 0.3), exterior = -Y. Mullion only on the -X edge: chain bays every 4 studs along +X; the next "
            "bay's mullion closes the +X edge, and a run ends in CurtainWallBayCornerA or CurtainWallGateA. Sill transom "
            "0 .. 0.6, vision glass 0.6 .. 12.1 (CurtainWallBayA_CleanGlass, colliding, wiped from both sides), head "
            "transom 12.1 .. 12.9, dark spandrel 12.9 .. 13.8, top rail to 14 (ceiling tiles sit on top). Gaskets "
            "non-colliding.")


def curtain_corner(lib):
    with lib.asset("CurtainWallBayCornerA", CAT, "Box") as a:
        s = 0.35
        a.rbox("Post", (-s + 0.05, -s + 0.05, 0), (s - 0.05, s - 0.05, H), "alu", bev=0.04)
        # exterior L-shaped cover: -Y face and +X face (right-hand outside corner of a -Y facing run)
        c = s - 0.006
        a.rbox("CapFront", (-c, -c, 0), (c, -c + 0.08, H), "alu", bev=0.03, seg=2)
        a.rbox("CapSide", (c - 0.08, -c, 0), (c, c, H), "alu", bev=0.03, seg=2)
        a.rbox("CapBack", (-c, c - 0.08, 0), (c - 0.06, c, H), "alu", bev=0.03, seg=2)
        for z in (SILL, GL1, HEAD1, TOP0):     # shadow reveals lining up with the transoms
            nc(a.rbox("Reveal", (-s, -s, z - 0.02), (s, s, z + 0.02), "gasket", bev=0))
        a.rec["notes"] = (
            "Curtain wall corner post 0.7 x 0.7 x 14, pivot = the corner point (where the two curtain wall lines "
            "cross). Covers the glass and mullion ends of both runs (they run to the corner point). As built: "
            "outside corner with the exterior on -Y and +X; rotate for the other corners. Dark reveal lines on the "
            "outer faces line up with the sill, head and top transoms.")


# Big Boy Movies storefront: the same bay 18 tall (lobby ceiling), split by a door-head transom like a real storefront
H_T = 18.0
T_MID0, T_MID1 = 9.9, 10.5                              # intermediate transom (lines up with 9-tall door frames)
T_GL1, T_HEAD1, T_TOP0 = H_T - 1.9, H_T - 1.1, H_T - 0.2  # 16.1 / 16.9 / 17.8: same head build as the 14 bay


def cw_head_at(a, x0, x1, gl1, head1, top0, h):
    """cw_head at any height: head transom gl1..head1, spandrel, top rail top0..h."""
    cw_transom(a, x0, x1, gl1, head1)
    a.rbox("Spandrel", (x0, -0.12, head1 - 0.02), (x1, 0.12, top0 + 0.02), "spandrel", bev=0.02)
    a.rbox("TopRail", (x0, -0.26, top0), (x1, CW_D, h), "alu", bev=0.03)


def curtain_bay_tall(lib):
    with lib.asset("CurtainWallBayTallA", CAT, "Box") as a:
        x0, x1 = -2.0, 2.0
        cw_mullion(a, x0, 0.0, H_T)
        xi = x0 + 0.28
        cw_transom(a, xi, x1, 0.0, SILL)
        cw_transom(a, xi, x1, T_MID0, T_MID1)
        cw_head_at(a, xi, x1, T_GL1, T_HEAD1, T_TOP0, H_T)
        for z0, z1 in ((GL0, T_MID0), (T_MID1, T_GL1)):
            a.rbox("CleanGlass", (x0 + 0.22, -0.045, z0 - 0.05), (x1, 0.045, z1 + 0.05), "cw_glass", bev=0.01)
            cw_glass_gaskets(a, xi, x1, z0, z1)
        a.rec["notes"] = (
            "Storefront curtain wall bay for the theater lobby: CurtainWallBayA made 18 tall. 4 wide (pivot = bay "
            "centre on the wall line, base = floor), 0.6 deep (y -0.3 .. 0.3), exterior = -Y. Mullion on the -X edge "
            "only: chain every 4 along +X, end a run with CurtainWallBayCornerTallA. Sill transom 0 .. 0.6, lower "
            "glass 0.6 .. 9.9, door-head transom 9.9 .. 10.5, upper glass 10.5 .. 16.1 (both panes are "
            "CurtainWallBayTallA_CleanGlass, colliding, wiped from both sides), head transom 16.1 .. 16.9, dark "
            "spandrel to 17.8, top rail to 18 (lobby ceiling). Gaskets non-colliding.")


def curtain_corner_tall(lib):
    with lib.asset("CurtainWallBayCornerTallA", CAT, "Box") as a:
        s = 0.35
        a.rbox("Post", (-s + 0.05, -s + 0.05, 0), (s - 0.05, s - 0.05, H_T), "alu", bev=0.04)
        c = s - 0.006
        a.rbox("CapFront", (-c, -c, 0), (c, -c + 0.08, H_T), "alu", bev=0.03, seg=2)
        a.rbox("CapSide", (c - 0.08, -c, 0), (c, c, H_T), "alu", bev=0.03, seg=2)
        a.rbox("CapBack", (-c, c - 0.08, 0), (c - 0.06, c, H_T), "alu", bev=0.03, seg=2)
        for z in (SILL, T_MID0, T_MID1, T_GL1, T_HEAD1, T_TOP0):
            nc(a.rbox("Reveal", (-s, -s, z - 0.02), (s, s, z + 0.02), "gasket", bev=0))
        a.rec["notes"] = (
            "Corner post for CurtainWallBayTallA runs, 0.7 x 0.7 x 18, pivot = the corner point (where the two "
            "curtain wall lines cross). As built: outside corner with the exterior on -Y and +X; rotate for the other "
            "corners. Dark reveal lines line up with the sill, door-head, head and top transoms of the 18 bay.")


def curtain_gate(lib):
    with lib.asset("CurtainWallGateA", CAT, PCD) as a:
        W2, op2 = 6.0, 5.25          # piece half width (3 bays), opening half width (10.5)
        BEAM0, BEAM1 = 10.6, 11.3
        cw_mullion(a, -W2)                                          # bay-line mullion (like every bay)
        a.rbox("Closer", (-W2 + 0.28, -0.2, 0), (-op2 - 0.38, 0.24, H), "alu", bev=0.02)
        a.rbox("Closer", (op2 + 0.38, -0.2, 0), (W2, 0.24, H), "alu", bev=0.02)
        for s in (-1, 1):
            xa, xb = sorted((s * op2, s * (op2 + 0.4)))
            a.rbox("Post", (xa, -CW_D, 0), (xb, CW_D, H), "alu", bev=0.05, seg=2)
            # base shoe and anchor bolts at the foot of each post
            a.rbox("Shoe", (xa - 0.06, -CW_D - 0.0, 0), (xb + 0.06, CW_D, 0.3), "steel_dk", bev=0.03)
        a.rbox("Beam", (-op2 - 0.02, -CW_D, BEAM0), (op2 + 0.02, CW_D, BEAM1), "alu", bev=0.05, seg=2)
        nc(a.rbox("BeamSoffit", (-op2 + 0.1, -0.2, BEAM0 - 0.03), (op2 - 0.1, 0.2, BEAM0 + 0.02), "gasket", bev=0.01))
        a.rbox("EdgePlate", (-op2, -CW_D, 0), (op2, CW_D, 0.05), "steel_dk", bev=0.015)
        # short mullions on the bay lines above the beam, short glass, head, spandrel, top rail
        for xm in (-2.0, 2.0):
            cw_mullion(a, xm, BEAM1 - 0.02, H)
        segs = ((-op2, -2.0), (-2.0 + 0.28, 2.0), (2.0 + 0.28, op2))
        for xa, xb in segs:
            cw_head(a, xa, xb)
            a.rbox("CleanGlass", (xa - 0.05 if xa < -5 else xa - 0.06, -0.045, BEAM1 - 0.05),
                   (xb + 0.05, 0.045, GL1 + 0.05), "cw_glass", bev=0.01)
            cw_glass_gaskets(a, xa, xb, BEAM1, GL1, left=False)
        a.rec["notes"] = (
            "Curtain wall gate frame around the van opening: replaces 3 bays (12 wide, pivot = centre on the wall line, "
            "exterior -Y). Opening 10.5 wide x 10.6 tall (posts 0.4 wide at x +-5.25 .. 5.65, head beam 10.6 .. 11.3), "
            "no glass or sill in the opening (steel edge plate 0.05 on the floor). Above the beam: short glass "
            "11.3 .. 12.1 in three panes (CurtainWallGateA_CleanGlass), head transom, spandrel and top rail like the "
            "bays. Has the bay-line mullion on its -X edge, so it chains in a bay run at the 4-stud pitch "
            "(next bay pivot = gate pivot + 8). PreciseConvexDecomposition so the opening stays open.")


def loose_panel(lib):
    with lib.asset("CurtainWallPanelLooseA", CAT, "Box") as a:
        w2, ht, d = 2.0, 11.5, 0.07
        a.rbox("Frame", (-w2, -d, 0), (-w2 + 0.16, d, ht), "alu", bev=0.025)
        a.rbox("Frame", (w2 - 0.16, -d, 0), (w2, d, ht), "alu", bev=0.025)
        a.rbox("Frame", (-w2 + 0.14, -d, 0), (w2 - 0.14, d, 0.16), "alu", bev=0.025)
        a.rbox("Frame", (-w2 + 0.14, -d, ht - 0.16), (w2 - 0.14, d, ht), "alu", bev=0.025)
        a.rbox("CleanGlass", (-w2 + 0.12, -0.035, 0.12), (w2 - 0.12, 0.035, ht - 0.12), "cw_glass", bev=0.01)
        for s in (-1, 1):
            ya, yb = sorted((s * 0.03, s * 0.075))
            nc(a.rbox("Gasket", (-w2 + 0.14, ya, 0.14), (w2 - 0.14, yb, 0.2), "gasket", bev=0))
            nc(a.rbox("Gasket", (-w2 + 0.14, ya, ht - 0.2), (w2 - 0.14, yb, ht - 0.14), "gasket", bev=0))
        # glazier's suction lifter left on the outer (-Y) face: two cups and a grip bar
        for xc in (-0.75, 0.75):
            nc(a.lathe("Cup", [(0, 0), (0.24, 0), (0.22, 0.04), (0.12, 0.09), (0.07, 0.16), (0, 0.16)], "black",
                       seg=16, loc=(xc, -0.035, 6.0), rot=TO_NY))
        nc(a.tube("Grip", (-0.75, -0.24, 6.0), (0.75, -0.24, 6.0), 0.05, 0.05, "orange", seg=10, cap_round=0.6))
        for xc in (-0.75, 0.75):
            nc(a.tube("GripPost", (xc, -0.17, 6.0), (xc, -0.25, 6.0), 0.045, 0.045, "orange", seg=8))
        a.rec["notes"] = (
            "Removed curtain wall glass panel 4 x 11.5 in its aluminium frame, with a glazier's suction lifter on the "
            "-Y face. Pivot bottom centre. Lean it against the bay glass with the +Y face toward the glass: tilt it "
            "about its bottom edge by ~6 deg (top toward the glass). CurtainWallPanelLooseA_CleanGlass = the pane.")


# ------------------------------------------------------------------ partitions
def cove_base(a, x0, x1, side):
    """Dark rubber cove base 0.5 tall on the face y = side * WT, with a toe at the floor."""
    f = WT
    prof = [(f - 0.02, 0.0), (f + 0.08, 0.0), (f + 0.08, 0.025), (f + 0.045, 0.07), (f + 0.045, 0.46),
            (f + 0.03, 0.5), (f - 0.02, 0.5)]
    if side < 0:
        prof = [(-y, z) for y, z in reversed(prof)]
    nc(prism_x(a, "CoveBase", prof, x0, x1, "cove_base"))


def wall_rect(a, x0, x1, z0, z1):
    box(a, "Core", (x0, -WT + 0.03, z0), (x1, WT - 0.03, z1), "office_wall")
    box(a, "PaintFront", (x0, -WT, z0), (x1, -WT + 0.04, z1), "office_wall", keep=True)
    box(a, "PaintBack", (x0, WT - 0.04, z0), (x1, WT, z1), "office_wall", keep=True)


def partition_wall(lib):
    with lib.asset("PartitionWallA", CAT, "Box") as a:
        wall_rect(a, -2, 2, 0, H)
        for s in (-1, 1):
            cove_base(a, -2, 2, s)
        a.rec["notes"] = (
            "Interior drywall partition 4 long (centre-line to centre-line on the 4-stud grid), 1.0 thick, 14 tall "
            "(floor to the ceiling tile bottom). Pivot = wall line at the base. Paint on both faces as separate meshes "
            "PartitionWallA_PaintFront (-Y) / _PaintBack (+Y) so each room side can be recoloured; dark rubber cove "
            "base 0.5 tall both sides (non-colliding). Ends unbevelled so pieces chain: next pivot = previous + 4.")


def partition_doorway(lib):
    ow, oh, fw = 2.0, 9.0, 0.1             # opening half width, height, frame soffit
    with lib.asset("PartitionDoorwayA", CAT, PCD) as a:
        wall_rect(a, -3, -ow, 0, H)
        wall_rect(a, ow, 3, 0, H)
        wall_rect(a, -ow, ow, oh, H)
        for s in (-1, 1):
            cove_base(a, -3, -ow - 0.3, s)
            cove_base(a, ow + 0.3, 3, s)
        # hollow-metal frame: soffits, face casings both sides, stop, hinges, strike
        a.rbox("Soffit", (-ow, -WT - 0.02, 0), (-ow + fw, WT + 0.02, oh - fw + 0.02), "hm_frame", bev=0.015)
        a.rbox("Soffit", (ow - fw, -WT - 0.02, 0), (ow, WT + 0.02, oh - fw + 0.02), "hm_frame", bev=0.015)
        a.rbox("Soffit", (-ow, -WT - 0.02, oh - fw), (ow, WT + 0.02, oh), "hm_frame", bev=0.015)
        for s in (-1, 1):
            ya, yb = sorted((s * (WT - 0.02), s * (WT + 0.07)))
            a.rbox("Casing", (-ow - 0.3, ya, 0), (-ow + 0.02, yb, oh + 0.3), "hm_frame", bev=0.025)
            a.rbox("Casing", (ow - 0.02, ya, 0), (ow + 0.3, yb, oh + 0.3), "hm_frame", bev=0.025)
            a.rbox("Casing", (-ow - 0.28, ya, oh - 0.02), (ow + 0.28, yb, oh + 0.3), "hm_frame", bev=0.025)
        sy = (-0.2, -0.07)                  # stop: the leaf (y -0.45 .. -0.2) closes against it
        a.rbox("Stop", (-ow + fw - 0.02, sy[0], 0), (-ow + fw + 0.07, sy[1], oh - fw), "hm_frame", bev=0.015)
        a.rbox("Stop", (ow - fw - 0.07, sy[0], 0), (ow - fw + 0.02, sy[1], oh - fw), "hm_frame", bev=0.015)
        a.rbox("Stop", (-ow + fw, sy[0], oh - fw - 0.07), (ow - fw, sy[1], oh - fw + 0.02), "hm_frame", bev=0.015)
        for z in (0.8, 4.4, 8.0):
            nc(a.tube("Hinge", (-ow + fw, -0.47, z), (-ow + fw, -0.47, z + 0.45), 0.05, 0.05, "steel", seg=10))
            nc(a.rbox("HingeLeaf", (-ow + fw - 0.01, -0.45, z + 0.02), (-ow + fw + 0.004, -0.2, z + 0.43), "steel",
                      bev=0))
        nc(a.rbox("Strike", (ow - fw - 0.012, -0.44, 3.2), (ow - fw + 0.002, -0.21, 3.7), "steel", bev=0.005))
        a.rec["notes"] = (
            "Partition wall 6 long, 1.0 thick, 14 tall with a centred 4 x 9 door opening and a painted hollow-metal "
            "frame (0.1 soffits: clear opening 3.8 x 8.9; casings 0.3 wide on both faces; door stop at y -0.2; three "
            "hinges on the -X jamb). Pivot = wall line at the base, centre of the opening. Fill with OfficeDoorA or "
            "StairDoorA: put the leaf pivot at doorway-local Blender (0, -0.325, 0) = Roblox model-local "
            "(0, 0, -0.325) (toward the -Y / LookVector side); hinge line x = -1.9, y = -0.45 (leaf swings to -Y). "
            "Paint _PaintFront / _PaintBack as separate meshes; cove base stops at the casings. Chain with "
            "PartitionWallA: neighbour pivot = this pivot +- 5.")


def office_door(lib):
    with lib.asset("OfficeDoorA", CAT, "Box") as a:
        w2, ht, t = 1.9, 8.9, 0.125
        hole = (0.95, 1.3, 4.8, 7.4)
        ring_slab(a, "Slab", (-w2, w2, 0, ht), hole, -t, t, "veneer", bev=0.025)
        # vision kit: steel frame both faces, glass in the middle
        hx0, hx1, hz0, hz1 = hole
        for s in (-1, 1):
            ya, yb = sorted((s * (t - 0.01), s * (t + 0.035)))
            a.rbox("Vision", (hx0 - 0.08, ya, hz0 - 0.08), (hx0 + 0.02, yb, hz1 + 0.08), "steel", bev=0.015)
            a.rbox("Vision", (hx1 - 0.02, ya, hz0 - 0.08), (hx1 + 0.08, yb, hz1 + 0.08), "steel", bev=0.015)
            a.rbox("Vision", (hx0 + 0.01, ya, hz0 - 0.08), (hx1 - 0.01, yb, hz0 + 0.02), "steel", bev=0.015)
            a.rbox("Vision", (hx0 + 0.01, ya, hz1 - 0.02), (hx1 - 0.01, yb, hz1 + 0.08), "steel", bev=0.015)
        a.rbox("CleanGlass", (hx0 - 0.02, -0.02, hz0 - 0.02), (hx1 + 0.02, 0.02, hz1 + 0.02), "glass", bev=0.005)
        # lever set on the latch side (+X), both faces; the lever points toward the hinge (-X)
        lx, lz = 1.52, 3.4
        for s, rot in ((-1, TO_NY), (1, TO_PY)):
            yf = s * t
            a.lathe("Rose", [(0, 0), (0.13, 0), (0.13, 0.025), (0.1, 0.05), (0, 0.05)], "steel", seg=14,
                    loc=(lx, yf - s * 0.005, lz), rot=rot)
            a.tube("Neck", (lx, yf + s * 0.03, lz), (lx, yf + s * 0.23, lz), 0.045, 0.04, "steel", seg=10)
            a.tube("Lever", (lx + 0.04, yf + s * 0.23, lz), (lx - 0.5, yf + s * 0.26, lz - 0.02), 0.045, 0.04,
                   "steel", seg=10, cap_round=0.8)
        a.lathe("Cylinder", [(0, 0), (0.08, 0), (0.08, 0.04), (0.06, 0.06), (0, 0.06)], "steel", seg=12,
                loc=(lx, -t + 0.005, lz - 0.55), rot=TO_NY)
        a.rbox("EdgeLatch", (w2 - 0.01, -0.06, lz - 0.2), (w2 + 0.0, 0.06, lz + 0.2), "steel", bev=0)
        dy = pivot_offset(a)
        for ob in a.parts:
            if ob.name.split(".")[0] != "OfficeDoorA_Slab":
                ob["collide"] = False
        a.rec["notes"] = (
            "Office door leaf 3.8 x 8.9 x 0.25, wood veneer, lever handles both faces on the +X (latch) side, narrow "
            f"vision slit (OfficeDoorA_CleanGlass) with a steel frame. Hinge on the left (-X edge, seen from -Y). Pivot "
            f"bottom centre; slab centre = pivot + Blender (0, {dy:+.3f}, 0). Closed in PartitionDoorwayA: pivot at "
            "doorway-local (0, -0.325, 0). DoorService: tag `Door`, hinge line = leaf -X edge, -Y face. Only the slab "
            "collides.")


def glass_partition(lib):
    with lib.asset("GlassPartitionA", CAT, "Box") as a:
        a.rbox("Channel", (-2, -0.15, 0), (2, 0.15, 0.3), "alu", bev=0.03)
        a.rbox("Channel", (-2, -0.15, H - 0.3), (2, 0.15, H), "alu", bev=0.03)
        for s in (-1, 1):
            ya, yb = sorted((s * 0.04, s * 0.07))
            nc(a.rbox("Gasket", (-2, ya, 0.28), (2, yb, 0.34), "gasket", bev=0))
            nc(a.rbox("Gasket", (-2, ya, H - 0.34), (2, yb, H - 0.28), "gasket", bev=0))
        a.rbox("CleanGlass", (-2, -0.045, 0.15), (2, 0.045, H - 0.15), "cw_glass", bev=0.008)
        # frosted film band at eye height (two bands: a wide one and a thin pinstripe)
        nc(a.rbox("FrostBand", (-2, -0.051, 3.5), (2, -0.043, 4.6), "frost_band", bev=0))
        nc(a.rbox("FrostBand", (-2, -0.051, 4.75), (2, -0.043, 4.85), "frost_band", bev=0))
        a.rec["notes"] = (
            "Conference room glass wall 4 long x 14 tall: aluminium floor and ceiling channels (0.3 tall), butt-glazed "
            "glass (GlassPartitionA_CleanGlass, colliding, wiped both sides) running the full 4 so panels chain on the "
            "grid (next pivot = previous + 4), frosted film band at eye height 3.5 .. 4.6 plus a pinstripe on the -Y "
            "face (GlassPartitionA_frost_band, non-colliding). Pivot = wall line at the base. For the door: leave a "
            "4-wide gap and put GlassDoorA in it.")


def glass_door(lib):
    with lib.asset("GlassDoorA", CAT, "Box") as a:
        w2, ht = 1.9, 9.0
        a.rbox("CleanGlass", (-w2, -0.05, 0.03), (w2, 0.05, ht - 0.02), "cw_glass", bev=0.01)
        # patch fittings: top and bottom on the pivot (-X) side, lock patch bottom on the latch side
        a.rbox("Patch", (-w2 - 0.0, -0.1, 0.0), (-w2 + 0.7, 0.1, 0.42), "steel", bev=0.03, seg=2)
        a.rbox("Patch", (-w2 - 0.0, -0.1, ht - 0.42), (-w2 + 0.7, 0.1, ht), "steel", bev=0.03, seg=2)
        a.rbox("Patch", (w2 - 0.6, -0.1, 0.0), (w2, 0.1, 0.42), "steel", bev=0.03, seg=2)
        a.lathe("Lock", [(0, 0), (0.07, 0), (0.07, 0.03), (0, 0.03)], "black", seg=10,
                loc=(w2 - 0.3, -0.1, 0.21), rot=TO_NY)
        # back-to-back ladder pull: long vertical bars both faces on standoffs through the glass
        bx, z0, z1 = w2 - 0.45, 2.0, 7.0
        for s in (-1, 1):
            yb = s * 0.33
            a.tube("Bar", (bx, yb, z0 - 0.4), (bx, yb, z1 + 0.4), 0.06, 0.06, "steel", seg=12, cap_round=0.5)
        for zz in (z0, z1):
            a.tube("Standoff", (bx, -0.33, zz), (bx, 0.33, zz), 0.045, 0.045, "steel", seg=10)
            for s in (-1, 1):
                a.lathe("Washer", [(0, 0), (0.09, 0), (0.09, 0.02), (0, 0.02)], "steel", seg=12,
                        loc=(bx, s * 0.048, zz), rot=TO_NY if s < 0 else TO_PY)
        for ob in a.parts:
            if not ob.name.startswith("GlassDoorA_CleanGlass"):
                ob["collide"] = False
        a.rec["notes"] = (
            "Frameless glass door 3.8 x 9 (pivot bottom centre, glass centred on y = 0): patch fittings top and bottom "
            "on the -X (pivot / hinge) side, lock patch bottom right, long vertical bar pulls on both faces at x +1.45. "
            "GlassDoorA_CleanGlass = the pane. Put it in a 4-wide gap of a GlassPartitionA run (0.1 clearance each "
            "side); pivot axis = x -1.55 (centre of the patch fittings).")


def ceiling_tile(lib):
    with lib.asset("CeilingGridTileA", CAT, "Box") as a:
        n, fl, wb = 2.0, 0.06, 0.012        # half size, half T flange width, half web thickness
        # tile panel (lay-in) resting on the flanges
        a.rbox("Panel", (-n + 0.015, -n + 0.015, 0.025), (n - 0.015, n - 0.015, 0.14), "ceiling_tile", bev=0.012)
        # half T-bars on all four edges: flange, web, bulb (the neighbour tile adds the other half)
        for s in (-1, 1):
            a.rbox("Flange", (-n, s * n - (fl if s > 0 else 0), 0), (n, s * n + (0 if s > 0 else fl), 0.03), "tbar",
                   bev=0)
            a.rbox("Flange", (s * n - (fl if s > 0 else 0), -n + fl, 0), (s * n + (0 if s > 0 else fl), n - fl, 0.03),
                   "tbar", bev=0)
            a.rbox("Web", (-n, s * n - (wb if s > 0 else 0), 0.02), (n, s * n + (0 if s > 0 else wb), 0.26), "tbar",
                   bev=0)
            a.rbox("Web", (s * n - (wb if s > 0 else 0), -n, 0.02), (s * n + (0 if s > 0 else wb), n, 0.26), "tbar",
                   bev=0)
            a.rbox("Bulb", (-n, s * n - (0.03 if s > 0 else 0), 0.24), (n, s * n + (0 if s > 0 else 0.03), 0.3), "tbar",
                   bev=0)
            a.rbox("Bulb", (s * n - (0.03 if s > 0 else 0), -n, 0.24), (s * n + (0 if s > 0 else 0.03), n, 0.3),
                   "tbar", bev=0)
        a.rec["notes"] = (
            "Suspended ceiling tile 4 x 4 x 0.3 with half a T-bar on each edge (neighbours complete the grid). Pivot "
            "bottom centre: place the pivot at the ceiling height (14 above the floor), tiles every 4 studs. The "
            "visible underside is the white T-bar flange (0.12 wide when two tiles meet) around the acoustic panel "
            "recessed 0.025. Walls and the curtain wall top out at 14, so the tile rests on them.")


# ------------------------------------------------------------------ core: elevators, stairs, signs
SEG7 = {"6": "acdefg", "0": "abcdef"}


def seven_seg(a, ch, x, z, w, h, y0, y1, sw):
    t = 0.035
    segs = {"a": ((x, z + h - t), (x + w, z + h)), "g": ((x, z + h / 2 - t / 2), (x + w, z + h / 2 + t / 2)),
            "d": ((x, z), (x + w, z + t)), "f": ((x, z + h / 2), (x + t, z + h)),
            "b": ((x + w - t, z + h / 2), (x + w, z + h)), "e": ((x, z), (x + t, z + h / 2)),
            "c": ((x + w - t, z), (x + w, z + h / 2))}
    for k in SEG7[ch]:
        (xa, za), (xb, zb) = segs[k]
        nc(a.rbox("Digit", (xa, y0, za), (xb, y1, zb), sw, bev=0))


def elevator_doors(lib):
    with lib.asset("ElevatorDoorsA", CAT, "Box") as a:
        W2, HT, ow, oh = 4.5, 12.0, 3.0, 9.0
        a.rbox("Backer", (-W2, 0.08, 0), (W2, 0.2, HT), "panel_dk", bev=0.02)
        # stone surround: two pilasters of three panels, a header of two panels, 0.04 reveals
        g = 0.02
        for s in (-1, 1):
            xa, xb = sorted((s * (ow + 0.3), s * W2))
            for za, zb in ((0, 4), (4, 8), (8, HT)):
                a.rbox("Stone", (xa + g, -0.2, za + (g if za else 0)), (xb - g, 0.1, zb - g), "stone_lobby",
                       bev=0.03)
        for xa, xb in ((-ow - 0.3, 0), (0, ow + 0.3)):
            a.rbox("Stone", (xa + g, -0.2, oh + 0.3 + g), (xb - g, 0.1, HT - g), "stone_lobby", bev=0.03)
        # brushed steel jamb and head lining, proud of the stone
        for s in (-1, 1):
            xa, xb = sorted((s * ow, s * (ow + 0.3)))
            a.rbox("Jamb", (xa, -0.23, 0), (xb, 0.1, oh + 0.3), "steel_br", bev=0.025)
        a.rbox("Head", (-ow - 0.28, -0.23, oh), (ow + 0.28, 0.1, oh + 0.3), "steel_br", bev=0.025)
        # door leaves (kept: may animate later), set back behind the jamb, centre seam
        a.rbox("DoorLeft", (-ow, -0.03, 0.06), (-0.012, 0.08, oh), "steel_br", bev=0.02, keep=True)
        a.rbox("DoorRight", (0.012, -0.03, 0.06), (ow, 0.08, oh), "steel_br", bev=0.02, keep=True)
        nc(a.rbox("Seam", (-0.02, 0.0, 0.06), (0.02, 0.1, oh), "black", bev=0))
        # threshold: aluminium sill with two guide grooves
        a.rbox("Sill", (-ow - 0.3, -0.42, 0), (ow + 0.3, 0.1, 0.05), "alu", bev=0.015)
        for yg in (-0.12, -0.02):
            nc(a.rbox("Groove", (-ow, yg - 0.015, 0.03), (ow, yg + 0.015, 0.055), "black", bev=0))
        # floor indicator strip in the header: dark glass panel, lit arrows and "60"
        a.rbox("Indicator", (-1.0, -0.26, 10.05), (1.0, -0.18, 10.75), "panel_dk", bev=0.025)
        nc(a.rbox("IndicatorFrame", (-1.06, -0.24, 9.99), (1.06, -0.19, 10.81), "steel_br", bev=0.02))
        y0, y1 = -0.275, -0.255
        nc(prism_y(a, "Arrow", [(-0.75, 10.42), (-0.55, 10.42), (-0.65, 10.62)], y0, y1, "lcd_glow", bev=0))
        nc(prism_y(a, "Arrow", [(-0.75, 10.38), (-0.65, 10.18), (-0.55, 10.38)], y0, y1, "lcd_glow", bev=0))
        seven_seg(a, "6", -0.2, 10.17, 0.22, 0.46, y0, y1, "lcd_glow")
        seven_seg(a, "0", 0.12, 10.17, 0.22, 0.46, y0, y1, "lcd_glow")
        dy = pivot_offset(a, 0.2)
        a.rec["notes"] = (
            "Closed elevator: brushed steel double doors 6 x 9 (ElevatorDoorsA_DoorLeft / _DoorRight, kept for a later "
            "open animation) in a stone surround 9 wide x 12 tall with steel jambs, an aluminium sill and a floor "
            "indicator strip (lit arrows and '60', Neon) above. Front -Y. Pivot bottom centre; the back face is "
            f"Blender y {dy:+.3f} from the pivot, so place the pivot {dy:.3f} in front of the core wall face. "
            "Pair with ElevatorCallPanelA beside it (centre ~3.6 above the floor, 0.6 out from the surround edge).")


def call_panel(lib):
    with lib.asset("ElevatorCallPanelA", CAT, "Box", pivot="wall") as a:
        a.rbox("Plate", (-0.3, -0.06, 0), (0.3, 0.0, 1.1), "steel_br", bev=0.025, seg=2)
        for zb, up in ((0.72, True), (0.38, False)):
            a.lathe("Bezel", [(0, 0), (0.15, 0), (0.15, 0.03), (0.12, 0.05), (0, 0.05)], "steel", seg=12,
                    loc=(0, -0.055, zb), rot=TO_NY)
            a.lathe("Button", [(0, 0), (0.1, 0), (0.1, 0.045), (0.085, 0.065), (0, 0.07)], "btn_glow", seg=12,
                    loc=(0, -0.06, zb), rot=TO_NY)
            pts = [(-0.05, zb - 0.03), (0.05, zb - 0.03), (0, zb + 0.05)] if up else \
                  [(-0.05, zb + 0.03), (0, zb - 0.05), (0.05, zb + 0.03)]
            nc(prism_y(a, "Arrow", pts, -0.14, -0.12, "black", bev=0))
        for xs in (-0.22, 0.22):
            for zs in (0.08, 1.02):
                nc(a.lathe("Screw", [(0, 0), (0.03, 0), (0.025, 0.015), (0, 0.02)], "steel", seg=8,
                           loc=(xs, -0.058, zs), rot=TO_NY))
        for ob in a.parts:
            ob["collide"] = False
        a.rec["notes"] = (
            "Elevator call panel 0.6 x 1.1 (wall pivot: centre of the back face). Brushed steel plate with up and down "
            "buttons (lit white, Neon) with black arrows. Mount with the plate centre ~3.6 above the floor beside "
            "ElevatorDoorsA. Non-colliding.")


def stair_door(lib):
    with lib.asset("StairDoorA", CAT, "Box") as a:
        w2, ht, t = 1.9, 8.9, 0.125
        hole = (0.45, 1.25, 5.4, 6.4)
        ring_slab(a, "Slab", (-w2, w2, 0, ht), hole, -t, t, "fire_door", bev=0.025)
        hx0, hx1, hz0, hz1 = hole
        for s in (-1, 1):
            ya, yb = sorted((s * (t - 0.01), s * (t + 0.03)))
            a.rbox("Bead", (hx0 - 0.07, ya, hz0 - 0.07), (hx0 + 0.02, yb, hz1 + 0.07), "fire_door", bev=0.012)
            a.rbox("Bead", (hx1 - 0.02, ya, hz0 - 0.07), (hx1 + 0.07, yb, hz1 + 0.07), "fire_door", bev=0.012)
            a.rbox("Bead", (hx0 + 0.01, ya, hz0 - 0.07), (hx1 - 0.01, yb, hz0 + 0.02), "fire_door", bev=0.012)
            a.rbox("Bead", (hx0 + 0.01, ya, hz1 - 0.02), (hx1 - 0.01, yb, hz1 + 0.07), "fire_door", bev=0.012)
        a.rbox("Glass", (hx0 - 0.02, -0.02, hz0 - 0.02), (hx1 + 0.02, 0.02, hz1 + 0.02), "glass", bev=0.005)
        # wire mesh inside the glass (square grid)
        k = 0.16
        nx, nz = int((hx1 - hx0) / k), int((hz1 - hz0) / k)
        for i in range(1, nx + 1):
            x = hx0 + (hx1 - hx0) * i / (nx + 1)
            nc(a.rbox("Wire", (x - 0.006, -0.004, hz0), (x + 0.006, 0.004, hz1), "steel_dk", bev=0))
        for j in range(1, nz + 1):
            z = hz0 + (hz1 - hz0) * j / (nz + 1)
            nc(a.rbox("Wire", (hx0, -0.004, z - 0.006), (hx1, 0.004, z + 0.006), "steel_dk", bev=0))
        # push bar (panic hardware) on the -Y face: hinge-side end bracket, touch bar, latch-side mechanism case
        y0 = -t
        a.rbox("BarBracket", (-w2 + 0.2, y0 - 0.22, 3.15), (-w2 + 0.45, y0 + 0.01, 3.75), "steel", bev=0.04, seg=2)
        a.rbox("BarCase", (0.95, y0 - 0.25, 3.05), (w2 - 0.12, y0 + 0.01, 3.8), "steel", bev=0.05, seg=2)
        a.rbox("TouchBar", (-w2 + 0.4, y0 - 0.3, 3.3), (1.0, y0 - 0.12, 3.6), "steel", bev=0.06, seg=2)
        nc(a.rbox("BarRail", (-w2 + 0.42, y0 - 0.14, 3.32), (0.98, y0 - 0.02, 3.4), "steel_dk", bev=0.01))
        # pull side (+Y): lever trim on the latch side, closer on the top rail, kick plate
        lx, lz = 1.52, 3.45
        a.rbox("TrimPlate", (lx - 0.12, t - 0.01, lz - 0.55), (lx + 0.12, t + 0.04, lz + 0.35), "steel", bev=0.025)
        a.tube("Neck", (lx, t + 0.03, lz), (lx, t + 0.22, lz), 0.045, 0.04, "steel", seg=10)
        a.tube("Lever", (lx + 0.04, t + 0.22, lz), (lx - 0.5, t + 0.25, lz - 0.02), 0.045, 0.04, "steel", seg=10,
               cap_round=0.8)
        a.rbox("Closer", (-w2 + 0.35, t - 0.01, 7.9), (-w2 + 1.75, t + 0.2, 8.35), "steel_dk", bev=0.05, seg=2)
        a.tube("CloserPin", (-w2 + 1.6, t + 0.11, 8.3), (-w2 + 1.6, t + 0.11, 8.62), 0.05, 0.05, "steel_dk", seg=8)
        a.rbox("CloserArm", (-w2 + 1.56, t + 0.07, 8.5), (-w2 + 2.95, t + 0.15, 8.6), "steel_dk", bev=0.02)
        a.rbox("CloserShoe", (-w2 + 2.85, t - 0.01, 8.4), (-w2 + 3.1, t + 0.16, 8.7), "steel_dk", bev=0.03)
        a.rbox("Kick", (-w2 + 0.1, -t - 0.02, 0.1), (w2 - 0.1, -t + 0.005, 0.9), "steel", bev=0.01)
        # fire rating label on the hinge edge
        nc(a.rbox("Label", (-w2 - 0.004, -0.05, 6.0), (-w2 + 0.005, 0.05, 6.25), "brass", bev=0))
        dy = pivot_offset(a)
        for ob in a.parts:
            if ob.name.split(".")[0] != "StairDoorA_Slab":
                ob["collide"] = False
        a.rec["notes"] = (
            "Steel fire door leaf for the 4 x 9 stair doorway (3.8 x 8.9 x 0.25, fits the PartitionDoorwayA frame "
            "like OfficeDoorA: hinge on the -X edge). Push bar on the -Y face (office side, egress toward the stair), "
            "lever trim + door closer on the +Y face, kick plate, small wired-glass window 0.8 x 1.0 near the latch "
            f"side. Pivot bottom centre; slab centre = pivot + Blender (0, {dy:+.3f}, 0), so in PartitionDoorwayA "
            f"place the pivot at doorway-local (0, {-0.325 - dy:+.3f}, 0). Only the slab collides.")


def exit_sign(lib):
    with lib.asset("ExitSignA", CAT, "Box", pivot="wall") as a:
        a.rbox("Housing", (-0.85, -0.24, 0), (0.85, 0.0, 0.66), "appliance", bev=0.04, seg=2)
        a.rbox("Face", (-0.76, -0.255, 0.07), (0.76, -0.22, 0.59), "exit_glow", bev=0.015)
        # letters EXIT, white, raised off the lit face
        y0, y1 = -0.268, -0.25
        st, lz0, lz1 = 0.065, 0.16, 0.5
        def bar(x0, z0, x1, z1):
            nc(a.rbox("Letters", (x0, y0, z0), (x1, y1, z1), "appliance", bev=0))
        x = -0.6
        bar(x, lz0, x + st, lz1)                                        # E
        for zz in (lz0, (lz0 + lz1) / 2 - st / 2, lz1 - st):
            bar(x, zz, x + 0.24, zz + st)
        x = -0.27                                                       # X
        ang = math.atan2(0.26, lz1 - lz0)
        L = math.hypot(0.26, lz1 - lz0)
        for s in (-1, 1):
            nc(a.rbox("Letters", (x + 0.13 - st / 2, y0, (lz0 + lz1) / 2 - L / 2),
                      (x + 0.13 + st / 2, y1, (lz0 + lz1) / 2 + L / 2), "appliance", bev=0, rot=(0, s * ang, 0)))
        x = 0.1                                                         # I
        bar(x, lz0, x + st, lz1)
        x = 0.3                                                         # T
        bar(x, lz1 - st, x + 0.3, lz1)
        bar(x + 0.15 - st / 2, lz0, x + 0.15 + st / 2, lz1 - st)
        # chevron arrows either side
        for s in (-1, 1):
            cx = s * 0.68
            pts = [(cx - s * 0.03, 0.36), (cx + s * 0.04, 0.33), (cx - s * 0.03, 0.30)]
            nc(prism_y(a, "Letters", pts, y0, y1, "appliance", bev=0))
        a.light("Face", kind="PointLight", brightness=0.15, range_=6, color="7CF0A8")
        for ob in a.parts:
            ob["collide"] = False
        a.rec["notes"] = (
            "Illuminated EXIT sign 1.7 x 0.66 x 0.24 (wall pivot: centre of the back face): white housing, green lit "
            "face (Neon, ExitSignA_exit_glow) with raised white EXIT letters and chevrons, soft green PointLight 0.15. "
            "Mount above the stair door (bottom ~9.6 above the floor). Non-colliding.")


if __name__ == "__main__":
    lib = Library("kit_office")
    curtain_bay(lib)
    curtain_corner(lib)
    curtain_gate(lib)
    loose_panel(lib)
    partition_wall(lib)
    partition_doorway(lib)
    office_door(lib)
    glass_partition(lib)
    glass_door(lib)
    ceiling_tile(lib)
    elevator_doors(lib)
    call_panel(lib)
    stair_door(lib)
    exit_sign(lib)
    curtain_bay_tall(lib)
    curtain_corner_tall(lib)
    lib.finish()
