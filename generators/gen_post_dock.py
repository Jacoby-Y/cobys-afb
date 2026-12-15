"""Post office: loading dock and garage (mail trucks, dock, carts, parcels). Studio category PostDock.

Generic and unbranded: no real postal service names, logos or liveries. Trucks are plain white with a blue / red
stripe. 1 unit = 1 stud (0.28 m), avatar 5 studs. Pivot bottom centre, front -Y (vehicle noses toward -Y).

Brief (real sizes, studs):
- PostDockSmall: standalone mail-truck dock: concrete platform 16 x 10 x 4 high (truck bed height), back wall 19 tall
  with a 10 x 10 roll-up door (PostDockSmall_Door, kept), two laminated rubber bumpers, steel edge angle, side stair
  with handrail, blue canopy on tie rods, wall lamp. Platform front (truck side) = -Y.
- PostDockPlate: portable aluminium dock plate 5.4 x 4.3, wedge ends, bent side curbs, tread bars, two lift handles.
- PostMailVan: boxy right-hand-drive delivery van (LLV-like) 16.4 long x 7 wide x 8.3 tall. Driver = right = -X.
- PostStepVan: newer tall step van 24 long x 8 wide x 10.5 tall, sliding cab doors both sides, rear roll-up door.
- PostTractorDayCab + PostTrailerBox: generic day-cab tractor (4x2, ~22 long) and 48 ft box trailer (52 long,
  floor ~4 = dock height). Couple with the offset given in the notes.
- PostStallLines / PostStallLine: 12-wide x 30-long stall paint (0.02 thick), PostStallSign1..6 numbered posts.
- PostChargerPost: EV charging pedestal with screen, holstered connector and hanging cable.
- PostCarrierCart: two-wheel push cart with wire basket and canvas liner.
- PostBulkContainer: rolling wire cage (bulk mail container) with drop-down front gate.
- PostParcelPile: unsorted parcels, mailers and envelopes heaped on the dock floor (pieces rest on each other).
- PostGaylord: gaylord box on a pallet, heaped with parcels.

Moving parts are kept meshes with their own role: wheels _Wheel* (tyre, rubber) + _Rim* (weld to the wheel),
doors _Door* (+ _Door*Glass / _Door*Rods / _Door*Handle to weld to them), cage _Gate.
Vehicle budget: up to ~6,000 tris.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "pd_window": ("26313B", 0.08, 0.3, "Glass", 0),      # tinted vehicle glass (reads dark, no interior needed)
    "pd_block": ("BDB6A8", 0.8, 0.0, "SmoothPlastic", 0),  # painted block dock wall
    "pd_rollup": ("A9B0B6", 0.4, 0.5, "SmoothPlastic", 0),  # galvanised roll-up door slats
    "pd_amber": ("E89A2C", 0.35, 0.0, "SmoothPlastic", 0),  # turn signals / marker lights
})

CAT = "PostDock"
PAINT = 0.02


# ------------------------------------------------------------------ helpers
def box(a, role, lo, hi, sw, bev=0.04, seg=1, M=None, keep=False):
    """Bevelled box lo..hi, optionally transformed by matrix M (rotations about any pivot)."""
    lo, hi = Vector(lo), Vector(hi)
    h, c = (hi - lo) / 2, (lo + hi) / 2
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * h.x, v.co.y * h.y, v.co.z * h.z))
    if bev > 0:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=min(bev, min(h) * 0.9), offset_type="OFFSET", segments=seg,
                        profile=0.5, affect="EDGES", clamp_overlap=True)
    for v in bm.verts:
        v.co += c
    if M is not None:
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return a._finish(role, bm, sw, keep=keep)


def side_prism(a, role, pts, x0, x1, sw, bev=0.06, seg=1, keep=False, axis="x"):
    """Extrude a profile. axis "x": pts (y, z) extruded x0..x1; axis "y": pts (x, z) extruded y0..y1."""
    bm = bmesh.new()
    vs = [bm.verts.new((x0, p, z) if axis == "x" else (p, x0, z)) for p, z in pts]
    f = bm.faces.new(vs)
    res = bmesh.ops.extrude_face_region(bm, geom=[f])
    d = (x1 - x0, 0, 0) if axis == "x" else (0, x1 - x0, 0)
    bmesh.ops.translate(bm, vec=d, verts=[g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev > 0:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=seg, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return a._finish(role, bm, sw, keep=keep)


def arch(yc, zc, ra, zb, n=9):
    """Wheel-arch points along a body bottom at zb, front (-Y) to back, arc of radius ra about (yc, zc)."""
    a0 = math.asin(max(-1.0, min(1.0, (zb - zc) / ra)))
    out = []
    for i in range(n + 1):
        t = (math.pi - a0) + (a0 - (math.pi - a0)) * i / n
        out.append((yc + ra * math.cos(t), zc + ra * math.sin(t)))
    return out


def slant(a, role, p0, p1, x0, x1, t0, t1, sw, inset=0.0, bev=0.03, keep=False):
    """Plate lying on the profile segment p0 -> p1 (y, z), spanning x0..x1, thickness t0..t1 along the segment's
    normal (positive = outward for a front/top face drawn bottom-to-top or front-to-back)."""
    dy, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dy, dz)
    ang = math.atan2(dz, dy)
    M = Matrix.Translation((0, p0[0], p0[1])) @ Matrix.Rotation(ang, 4, "X")
    return box(a, role, (x0, inset, t0), (x1, L - inset, t1), sw, bev=bev, M=M, keep=keep)


def join(a, obs, role):
    """Join several parts into one kept mesh <Asset>_<role> (a moving piece made of several shapes)."""
    gone = {id(o) for o in obs[1:]}
    a.parts = [p for p in a.parts if id(p) not in gone]
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs):
        bpy.ops.object.join()
    ob = obs[0]
    ob.name = ob.data.name = f"{a.name}_{role}"
    ob["keep"] = True
    return ob


_uid = [0]


def tmp(prefix):
    _uid[0] += 1
    return f"{prefix}Tmp{_uid[0]}"


def wheel(a, tag, c, Rr, w, side, dual=False, seg=20, rim_sw="steel"):
    """Tyre (_Wheel<tag>, rubber) + rim (_Rim<tag>), axle along X; side +1 = outboard face toward +X."""
    rot = (0, R(90) * side, 0)
    Ri = Rr * 0.6
    hw = w / 2
    ch = min(0.2, w * 0.2)
    prof = [(Ri, -hw), (Rr - ch, -hw), (Rr - 0.04, -hw + ch * 0.4), (Rr, -hw + ch)]
    if dual:
        prof += [(Rr, -0.22), (Rr - 0.14, -0.06), (Rr - 0.14, 0.06), (Rr, 0.22)]
    prof += [(Rr, hw - ch), (Rr - 0.04, hw - ch * 0.4), (Rr - ch, hw), (Ri, hw)]
    a.lathe("Wheel" + tag, prof, "rubber", seg=seg, loc=c, rot=rot, closed=True, keep=True)
    zo = hw - 0.1
    rp = [(0, zo + 0.02), (Ri * 0.22, zo + 0.02), (Ri * 0.3, zo - 0.1), (Ri * 0.78, zo - 0.12),
          (Ri * 0.86, zo - 0.03), (Ri + 0.04, zo - 0.03), (Ri + 0.04, -hw + 0.12), (0, -hw + 0.12)]
    a.lathe("Rim" + tag, rp, rim_sw, seg=16, loc=c, rot=rot, keep=True)


def wipers(a, p0, p1, xs, L):
    """Wiper arms parked along the bottom of a windshield (segment p0 -> p1), blade length L each."""
    dy, dz = p1[0] - p0[0], p1[1] - p0[1]
    n = math.hypot(dy, dz)
    ang = math.atan2(dz, dy)
    M = Matrix.Translation((0, p0[0], p0[1])) @ Matrix.Rotation(ang, 4, "X")
    for i, x in enumerate(xs):
        Mi = M @ Matrix.Translation((x, 0.35, 0.0)) @ Matrix.Rotation(R(12), 4, "Z")
        box(a, f"Wiper{i}", (0, -0.04, -0.02), (L, 0.04, 0.09), "black", bev=0.015, M=Mi)
        box(a, f"WiperPivot{i}", (-0.08, -0.08, -0.03), (0.08, 0.08, 0.12), "black", bev=0.02, M=Mi)
    _ = n


def mirror_arm(a, role, side, p_body, p_head, head_lo, head_hi):
    a.tube(role + "Arm", p_body, p_head, 0.07, 0.07, "black", seg=8)
    box(a, role + "Head", head_lo, head_hi, "black", bev=0.06)


# ------------------------------------------------------------------ dock
def dock_small(lib, name="PostDockSmall"):
    with lib.asset(name, category=CAT, collision="Box",
                   notes="Small standalone mail-truck dock. Concrete platform 16 (X) x 10 (Y) x 4 tall (truck bed "
                         "height; PostTrailerBox floor is 4.0), truck side = front (-Y) with two rubber bumpers. Back "
                         "wall 16 x 1 x 19 with a 10 x 10 opening; PostDockSmall_Door is the roll-up door (kept, slides "
                         "up 10 into the wall header to open). Side stair on +X with a handrail, so the pivot sits "
                         "2 studs right of the platform centre. Blue canopy over the platform; wall lamp has a "
                         "PointLight.") as a:
        # platform
        box(a, "Platform", (-8, -6, 0), (8, 4.2, 4), "concrete", bev=0.08)
        box(a, "EdgeAngle", (-8, -6.08, 3.72), (8, -5.9, 4.03), "steel_dk", bev=0.02)
        # bumpers: laminated rubber pads on a steel plate
        for s in (-1, 1):
            x = s * 4.5
            box(a, f"BumperPlate{s}", (x - 0.75, -6.16, 2.3), (x + 0.75, -5.96, 3.9), "steel_dk", bev=0.03)
            for k in range(5):
                z0 = 2.45 + k * 0.28
                box(a, f"Bumper{s}{k}", (x - 0.55, -6.75, z0), (x + 0.55, -6.1, z0 + 0.25), "rubber", bev=0.04)
            for dz in (2.55, 3.65):
                a.tube(f"Bolt{s}{dz}", (x - 0.62, -6.1, dz), (x - 0.62, -6.28, dz), 0.06, 0.06, "steel", seg=6)
        # back wall with opening x -5..5, z 4..14
        box(a, "WallL", (-8, 4, 0), (-5, 5, 19), "pd_block", bev=0.06)
        box(a, "WallR", (5, 4, 0), (8, 5, 19), "pd_block", bev=0.06)
        box(a, "WallHead", (-5.02, 4, 14), (5.02, 5, 19), "pd_block", bev=0.06)
        box(a, "WallLow", (-5.02, 4.1, 0), (5.02, 5, 4.05), "pd_block", bev=0.03)
        box(a, "Coping", (-8.2, 3.8, 19), (8.2, 5.2, 19.35), "limestone", bev=0.05)
        # door frame: steel guides, header trim, door
        for s in (-1, 1):
            box(a, f"Guide{s}", (s * 4.78 - 0.2, 4.08, 4.0), (s * 4.78 + 0.2, 4.75, 14.05), "steel_dk", bev=0.02)
            box(a, f"Jamb{s}", (s * 5.0 - 0.18, 3.88, 3.98), (s * 5.0 + 0.18, 4.1, 14.2), "steel", bev=0.03)
        box(a, "HeadTrim", (-5.18, 3.88, 14.0), (5.18, 4.1, 14.36), "steel", bev=0.03)
        door = corrugated(a, "Door", -4.85, 4.85, 4.55, 4.05, 14.02, 0.5, 0.06, 0.08, "pd_rollup", face=-1)
        bar = box(a, tmp("Door"), (-4.85, 4.32, 4.0), (4.85, 4.62, 4.3), "pd_rollup", bev=0.04)
        hnd = box(a, tmp("Door"), (-0.5, 4.3, 4.6), (0.5, 4.46, 4.75), "pd_rollup", bev=0.03)
        join(a, [door, bar, hnd], "Door")
        # canopy (blue fascia, white soffit) on two tie rods
        box(a, "CanopySoffit", (-8.6, -2.2, 16.0), (8.6, 4.05, 16.25), "paint_w", bev=0.03)
        box(a, "CanopyFascia", (-8.6, -2.4, 16.0), (8.6, 4.05, 16.8), "post_blue", bev=0.06)
        for s in (-1, 1):
            a.tube(f"TieRod{s}", (s * 6.5, -1.6, 16.6), (s * 6.5, 4.3, 18.5), 0.07, 0.07, "steel_dk", seg=8)
            box(a, f"TieClip{s}", (s * 6.5 - 0.2, 3.9, 18.2), (s * 6.5 + 0.2, 4.1, 18.8), "steel_dk", bev=0.02)
        # wall lamp left of the door
        box(a, "LampPlate", (-6.9, 3.85, 11.6), (-6.1, 4.05, 12.4), "blk_metal", bev=0.03)
        a.tube("LampArm", (-6.5, 3.95, 12.0), (-6.5, 2.6, 12.6), 0.06, 0.06, "blk_metal", seg=8)
        a.lathe("LampShade", [(0, 0.35), (0.12, 0.35), (0.55, -0.05), (0.5, -0.1), (0, -0.1)], "blk_metal", seg=16,
                loc=(-6.5, 2.6, 12.35))
        a.lathe("LampBulb", [(0, -0.1), (0.42, -0.1), (0.3, -0.22), (0, -0.25)], "bulb", seg=16,
                loc=(-6.5, 2.6, 12.35))
        a.light("LampBulb", kind="SpotLight", brightness=0.5, range_=16)
        # side stair (+X) and handrail
        for k in range(1, 5):
            box(a, f"Step{k}", (7.9, -5.2, 0), (8 + (5 - k) * 1.0, -2.0, k * 0.8), "concrete", bev=0.05)
        y = -5.0
        for xp, zb in ((11.6, 0.8), (8.4, 4.0)):
            a.tube(f"RailPost{xp}", (xp, y, zb - 0.05), (xp, y, zb + 3.2), 0.08, 0.08, "steel", seg=8)
        a.tube("RailTop", (11.95, y, 4.0), (8.1, y, 7.2), 0.08, 0.08, "steel", seg=8)
        a.tube("RailMid", (11.6, y, 2.4), (8.4, y, 5.6), 0.06, 0.06, "steel", seg=8)
        a.tube("RailRun", (8.4, y, 7.08), (8.4, 3.9, 7.08), 0.08, 0.08, "steel", seg=8)
        a.tube("RailPostBack", (8.4, 3.6, 3.95), (8.4, 3.6, 7.1), 0.08, 0.08, "steel", seg=8)


def corrugated(a, role, x0, x1, yb, z0, z1, pitch, depth, t, sw, face=-1, keep=True):
    """Roll-up door slats: horizontal ribs, back face at yb, ribs toward face (-1: -Y, +1: +Y)."""
    n = max(2, int(round((z1 - z0) / pitch)))
    p = (z1 - z0) / n
    yf, yr = yb + face * t, yb + face * (t + depth)
    front = []
    for i in range(n):
        za = z1 - i * p
        front += [(yf, za - p * 0.02), (yr, za - p * 0.18), (yr, za - p * 0.82), (yf, za - p * 0.98)]
    pts = [(yb, z0), (yb, z1)] + front + [(yf, z0)]
    if face > 0:
        pts = pts[::-1]
    return side_prism(a, role, pts, x0, x1, sw, bev=0.0, keep=keep)


def dock_plate(lib, name="PostDockPlate"):
    with lib.asset(name, category=CAT, collision="Box",
                   notes="Portable aluminium dock plate 5.4 (X) x 4.3 (Y): bridges the gap between dock edge and "
                         "truck bed. Wedge ends (front -Y and back), bent side curbs, tread bars, two lift handles. "
                         "Lift it by the handles and lay it across the dock edge.") as a:
        hw = 2.7
        side_prism(a, "Plate", [(-2.15, 0.3), (-1.75, 0.45), (1.75, 0.45), (2.15, 0.3)], -hw, hw, "steel", bev=0.02)
        for s in (-1, 1):
            side_prism(a, f"Curb{s}", [(-1.7, 0.0), (-1.7, 0.47), (1.7, 0.47), (1.7, 0.0)],
                       s * hw - (0.12 if s > 0 else 0), s * hw + (0 if s > 0 else 0.12), "steel", bev=0.02)
        for i in range(9):
            y = -1.5 + i * 0.375
            box(a, f"Tread{i}", (-hw + 0.2, y - 0.05, 0.43), (hw - 0.2, y + 0.05, 0.52), "steel_dk", bev=0.015)
        for s in (-1, 1):
            x = s * 1.5
            a.sweep(f"Handle{s}", [(x, -1.15, 0.44), (x, -1.05, 0.75), (x, -0.55, 0.85), (x, -0.05, 0.75),
                                   (x, 0.05, 0.44)], 0.05, "blk_metal", res=3)


# ------------------------------------------------------------------ vehicles
def stripe(a, tag, x, side, y0, y1, zr, zb):
    """Red pin stripe (zr = (z0, z1)) under a blue band (zb), on the body side at |x|, 0.02 proud."""
    xo, xi = x * side + side * 0.025, x * side - side * 0.02
    lo, hi = min(xo, xi), max(xo, xi)
    box(a, f"StripeR{tag}", (lo, y0, zr[0]), (hi, y1, zr[1]), "post_red", bev=0.005)
    box(a, f"StripeB{tag}", (lo, y0, zb[0]), (hi, y1, zb[1]), "post_blue", bev=0.005)


def side_glass(a, role, x, side, y0, y1, z0, z1, keep=False):
    xo = x * side
    lo, hi = sorted((xo - side * 0.03, xo + side * 0.03))
    return box(a, role, (lo, y0, z0), (hi, y1, z1), "pd_window", bev=0.03, keep=keep)


def mail_van(lib, name="PostMailVan"):
    hw, zb = 3.5, 1.3
    yf_ax, yr_ax, Rw, ra = -5.2, 4.9, 1.25, 1.6
    with lib.asset(name, category=CAT, collision="Box",
                   notes="Boxy right-hand-drive delivery van (LLV-like), plain white with a blue/red stripe, no "
                         "markings. Driver sits on the right (-X). Moving parts: _WheelFL/FR/RL/RR (tyres, F = front "
                         "-Y, L = +X) each with its _Rim (weld to the tyre); _DoorDriver (sliding, slides back +Y "
                         "~2.6) with _DoorDriverGlass and _DoorDriverHandle; _DoorRear (lifts up, hinge along its "
                         "top edge) with _DoorRearGlass and _DoorRearHandle. ~6,000 tris budget (vehicle).") as a:
        prof = [(8.2, zb), (8.2, 8.3), (-5.4, 8.3), (-6.4, 4.7), (-8.1, 4.1), (-8.1, zb)]
        prof += arch(yf_ax, Rw, ra, zb) + arch(yr_ax, Rw, ra, zb)
        side_prism(a, "Body", prof, -hw, hw, "post_white", bev=0.2, seg=2)
        box(a, "WellFill", (-2.45, -7.7, 1.15), (2.45, 7.8, 3.0), "black", bev=0.0)
        # glass
        slant(a, "Windshield", (-6.4, 4.7), (-5.4, 8.3), -3.05, 3.05, -0.03, 0.04, "pd_window", inset=0.25)
        wipers(a, (-6.4, 4.7), (-5.4, 8.3), (-1.6, 1.3), 2.0)
        side_glass(a, "WinL", hw, 1, -5.0, -2.9, 4.9, 7.7)
        # stripe: full length on +X, behind the sliding door on -X
        stripe(a, "L", hw, 1, -7.4, 7.9, (3.2, 3.45), (3.5, 4.0))
        stripe(a, "R", hw, -1, -2.55, 7.9, (3.2, 3.45), (3.5, 4.0))
        # front
        box(a, "BumperF", (-3.6, -8.6, 1.05), (3.6, -7.95, 1.95), "black", bev=0.12, seg=2)
        box(a, "Grille", (-1.8, -8.22, 2.25), (1.8, -8.0, 3.65), "black", bev=0.05)
        for k in range(3):
            z = 2.55 + k * 0.4
            box(a, f"GrilleBar{k}", (-1.65, -8.28, z), (1.65, -8.18, z + 0.12), "plastic_g", bev=0.02)
        for s in (-1, 1):
            box(a, f"Headlamp{s}", (s * 2.2 - 0.5 * (1 - s) - 0.0, -8.2, 2.55), (s * 2.2 + 0.5 * (1 + s), -8.0, 3.5),
                "chrome", bev=0.06)
            box(a, f"HeadGlass{s}", (s * 2.2 - 0.5 * (1 - s) + 0.08, -8.26, 2.63),
                (s * 2.2 + 0.5 * (1 + s) - 0.08, -8.16, 3.42), "glass", bev=0.03)
            box(a, f"Signal{s}", (s * 2.6 - 0.35, -8.18, 2.1), (s * 2.6 + 0.35, -8.0, 2.4), "pd_amber", bev=0.03)
            box(a, f"Marker{s}", (s * hw - 0.08, -7.4, 2.9), (s * hw + 0.08, -6.9, 3.1), "pd_amber", bev=0.02)
            mirror_arm(a, f"Mirror{s}", s, (s * 3.3, -5.75, 6.3), (s * 4.25, -6.0, 6.45),
                       (s * 4.25 - 0.22, -6.12, 5.75), (s * 4.25 + 0.22, -5.88, 7.05))
        box(a, "Plate", (-0.9, -8.68, 1.25), (0.9, -8.58, 1.75), "paper_w", bev=0.02)
        # driver's sliding door (right = -X)
        d0 = box(a, "DoorDriver", (-hw - 0.1, -5.25, 1.55), (-hw + 0.04, -2.75, 7.95), "post_white", bev=0.08,
                 keep=True)
        box(a, "DoorTrack", (-hw - 0.06, -5.3, 7.95), (-hw + 0.02, 1.0, 8.1), "steel_dk", bev=0.02)
        side_glass(a, "DoorDriverGlass", hw + 0.1, -1, -5.0, -3.0, 4.9, 7.65, keep=True)
        box(a, "DoorDriverHandle", (-hw - 0.2, -3.35, 4.1), (-hw - 0.06, -2.95, 4.3), "black", bev=0.03, keep=True)
        # rear: lift-up door, lamps, bumper
        box(a, "DoorRear", (-2.9, 8.16, 2.0), (2.9, 8.32, 7.85), "post_white", bev=0.08, keep=True)
        box(a, "DoorRearGlass", (-2.2, 8.3, 5.7), (2.2, 8.37, 7.45), "pd_window", bev=0.03, keep=True)
        box(a, "DoorRearHandle", (-0.45, 8.3, 3.2), (0.45, 8.42, 3.45), "black", bev=0.03, keep=True)
        for s in (-1, 1):
            box(a, f"Tail{s}", (s * 3.2 - 0.22, 8.15, 3.1), (s * 3.2 + 0.22, 8.3, 4.6), "post_red", bev=0.04)
            box(a, f"TailAmber{s}", (s * 3.2 - 0.22, 8.15, 4.65), (s * 3.2 + 0.22, 8.3, 5.0), "pd_amber", bev=0.03)
        box(a, "BumperR", (-3.6, 7.95, 1.05), (3.6, 8.7, 1.95), "black", bev=0.12, seg=2)
        box(a, "StepR", (-1.4, 8.6, 1.3), (1.4, 9.0, 1.55), "steel_dk", bev=0.03)
        # running gear
        for yax, t in ((yf_ax, "F"), (yr_ax, "R")):
            a.tube(f"Axle{t}", (-2.95, yax, Rw), (2.95, yax, Rw), 0.18, 0.18, "steel_dk", seg=8)
            wheel(a, t + "L", (3.05, yax, Rw), Rw, 0.85, 1)
            wheel(a, t + "R", (-3.05, yax, Rw), Rw, 0.85, -1)


def step_van(lib, name="PostStepVan"):
    hw, zb = 4.0, 1.6
    yf_ax, yr_ax, Rw, ra = -9.0, 7.0, 1.45, 1.8
    with lib.asset(name, category=CAT, collision="Box",
                   notes="Newer tall step van, plain white with a blue/red stripe, no markings. Right-hand drive "
                         "(-X). Moving parts: _WheelFL/FR/RL/RR + _Rim*; _DoorDriver (-X) and _DoorPassenger (+X) "
                         "slide back (+Y ~3) with their _*Glass; _DoorRear is a roll-up door (slides up ~7). Floor "
                         "~2.2; ~6,000 tris budget (vehicle).") as a:
        prof = [(12.0, zb), (12.0, 10.5), (-9.7, 10.5), (-10.15, 9.45), (-10.75, 5.3), (-12.0, 4.6), (-12.0, zb)]
        prof += arch(yf_ax, Rw, ra, zb) + arch(yr_ax, Rw, ra, zb)
        side_prism(a, "Body", prof, -hw, hw, "post_white", bev=0.22, seg=2)
        box(a, "WellFill", (-2.85, -11.6, 1.45), (2.85, 11.6, 3.4), "black", bev=0.0)
        slant(a, "Windshield", (-10.75, 5.3), (-10.15, 9.45), -3.55, 3.55, -0.03, 0.04, "pd_window", inset=0.25)
        wipers(a, (-10.75, 5.3), (-10.15, 9.45), (-1.9, 1.7), 2.4)
        box(a, "Pillar", (-0.12, -10.75, 5.5), (0.12, -10.3, 9.3), "black", bev=0.0,
            M=Matrix.Translation((0, -10.45, 7.4)) @ Matrix.Rotation(R(-8.2), 4, "X") @
            Matrix.Translation((0, 10.45, -7.4)))
        for s in (-1, 1):
            side_glass(a, f"WinFront{s}", hw, s, -9.75, -7.2, 6.3, 9.3)
        stripe(a, "L", hw, 1, -3.4, 11.8, (3.6, 3.85), (3.9, 4.5))
        stripe(a, "R", hw, -1, -3.4, 11.8, (3.6, 3.85), (3.9, 4.5))
        # cab doors (sliding), steps, grab handles
        for s, role in ((-1, "DoorDriver"), (1, "DoorPassenger")):
            xo = s * (hw + 0.1)
            box(a, role, (min(xo, s * (hw - 0.04)), -6.85, 2.2), (max(xo, s * (hw - 0.04)), -3.75, 9.85),
                "post_white", bev=0.08, keep=True)
            side_glass(a, role + "Glass", hw + 0.1, s, -6.55, -4.05, 6.3, 9.4, keep=True)
            lo, hi = sorted((s * (hw + 0.2), s * (hw + 0.06)))
            box(a, role + "Handle", (lo, -4.45, 5.2), (hi, -4.05, 5.4), "black", bev=0.03, keep=True)
            lo, hi = sorted((s * (hw - 0.05), s * (hw + 0.1)))
            box(a, f"Track{s}", (lo, -6.9, 9.85), (hi, -0.5, 10.0), "steel_dk", bev=0.02)
            lo, hi = sorted((s * (hw - 0.35), s * (hw + 0.12)))
            box(a, f"CabStep{s}", (lo, -6.75, 1.25), (hi, -3.85, 1.65), "blk_metal", bev=0.04)
            a.tube(f"Grab{s}", (s * (hw + 0.05), -3.45, 3.6), (s * (hw + 0.05), -3.45, 7.2), 0.08, 0.08, "chrome",
                   seg=8)
            mirror_arm(a, f"Mirror{s}", s, (s * 3.8, -9.6, 8.2), (s * 4.9, -9.75, 8.35),
                       (s * 4.9 - 0.25, -9.9, 6.3), (s * 4.9 + 0.25, -9.65, 8.7))
            a.tube(f"MirrorLow{s}", (s * 3.8, -9.6, 6.7), (s * 4.85, -9.78, 6.75), 0.06, 0.06, "black", seg=8)
            box(a, f"Marker{s}", (s * hw - 0.08, -11.3, 3.5), (s * hw + 0.08, -10.8, 3.7), "pd_amber", bev=0.02)
        for k in (-1, 0, 1):
            box(a, f"RoofLamp{k}", (k * 0.7 - 0.15, -9.55, 10.42), (k * 0.7 + 0.15, -9.25, 10.62), "pd_amber",
                bev=0.03)
        # front
        box(a, "BumperF", (-4.1, -12.55, 1.3), (4.1, -11.9, 2.35), "black", bev=0.12, seg=2)
        box(a, "Grille", (-2.5, -12.15, 2.6), (2.5, -11.95, 4.2), "black", bev=0.05)
        for k in range(3):
            z = 2.9 + k * 0.42
            box(a, f"GrilleBar{k}", (-2.35, -12.22, z), (2.35, -12.1, z + 0.12), "plastic_g", bev=0.02)
        for s in (-1, 1):
            xa, xb = sorted((s * 2.75, s * 3.75))
            box(a, f"Headlamp{s}", (xa, -12.15, 3.15), (xb, -11.95, 4.05), "chrome", bev=0.06)
            box(a, f"HeadGlass{s}", (xa + 0.08, -12.22, 3.23), (xb - 0.08, -12.1, 3.97), "glass", bev=0.03)
            box(a, f"Signal{s}", (xa, -12.14, 2.6), (xb, -11.95, 2.95), "pd_amber", bev=0.03)
        box(a, "Plate", (-0.9, -12.62, 1.5), (0.9, -12.52, 2.0), "paper_w", bev=0.02)
        # rear: frame, roll-up door, lamps, step bumper
        for s in (-1, 1):
            xa, xb = sorted((s * 3.3, s * 3.75))
            box(a, f"RearPost{s}", (xa, 11.9, 1.7), (xb, 12.15, 10.3), "steel", bev=0.04)
            box(a, f"Tail{s}", (xa + 0.06, 12.1, 3.0), (xb - 0.06, 12.22, 4.4), "post_red", bev=0.03)
            box(a, f"TailAmber{s}", (xa + 0.06, 12.1, 4.5), (xb - 0.06, 12.22, 4.9), "pd_amber", bev=0.03)
        box(a, "RearHeader", (-3.75, 11.9, 9.65), (3.75, 12.15, 10.3), "steel", bev=0.04)
        box(a, "RearSill", (-3.75, 11.9, 1.7), (3.75, 12.15, 2.25), "steel", bev=0.04)
        door = corrugated(a, tmp("DoorRear"), -3.32, 3.32, 11.98, 2.22, 9.68, 0.42, 0.05, 0.06, "pd_rollup", face=1)
        h1 = box(a, tmp("DoorRear"), (-0.5, 12.05, 2.5), (0.5, 12.25, 2.7), "pd_rollup", bev=0.03)
        join(a, [door, h1], "DoorRear")
        box(a, "BumperR", (-3.9, 11.9, 1.2), (3.9, 12.9, 1.75), "blk_metal", bev=0.06)
        for yax, t in ((yf_ax, "F"), (yr_ax, "R")):
            a.tube(f"Axle{t}", (-3.35, yax, Rw), (3.35, yax, Rw), 0.2, 0.2, "steel_dk", seg=8)
            wheel(a, t + "L", (3.45, yax, Rw), Rw, 1.0, 1)
            wheel(a, t + "R", (-3.45, yax, Rw), Rw, 1.0, -1)


KINGPIN_Y = -24.0      # trailer-local
FIFTH_Y = 6.0          # tractor-local


def trailer(lib, name="PostTrailerBox"):
    hw, L2, zb, zt = 4.5, 26.0, 4.5, 15.0     # box underside 4.5 (frame below it down to 4.0 = fifth wheel top)
    Rw = 1.8
    with lib.asset(name, category=CAT, collision="Box",
                   notes="Generic 48 ft box trailer for bulk mail: white, blue/red side stripe, no markings. Floor "
                         "~4.6 (PostDockSmall is 4.0: bridge the step with PostDockPlate). Rear swing doors "
                         "_DoorRearL (+X half, hinge on the +X edge) and _DoorRearR (-X half, hinge on -X), each with "
                         "_DoorRear*Rods (locking bars, weld to the door). Wheels _WheelL1/R1 (front axle) and "
                         "_WheelL2/R2 + _Rim* (dual tyres). Landing gear down. ~6,000 tris budget (vehicle).") as a:
        box(a, "Box", (-hw, -L2, zb), (hw, L2, zt), "post_white", bev=0.12, seg=2)
        for s in (-1, 1):
            xa, xb = sorted((s * (hw - 0.05), s * (hw + 0.1)))
            box(a, f"RailLow{s}", (xa, -L2 + 0.05, zb - 0.3), (xb, L2 - 0.4, zb + 0.45), "steel", bev=0.03)
            box(a, f"RailTop{s}", (xa, -L2 + 0.05, zt - 0.45), (xb, L2 - 0.4, zt + 0.05), "steel", bev=0.03)
            xa, xb = sorted((s * (hw - 0.4), s * (hw + 0.1)))
            box(a, f"FrontPost{s}", (xa, -L2 - 0.12, zb - 0.3), (xb, -L2 + 0.3, zt + 0.05), "steel", bev=0.03)
            # side posts (rivet lines) every ~4.3, under the stripe
            xa, xb = sorted((s * (hw - 0.02), s * (hw + 0.015)))
            for i in range(1, 12):
                y = -L2 + i * (2 * L2 - 0.4) / 12
                box(a, f"SidePost{s}{i}", (xa, y - 0.09, zb + 0.4), (xb, y + 0.09, zt - 0.4), "steel", bev=0.0)
            stripe(a, f"{s}", hw, s, -L2 + 0.6, L2 - 0.7, (6.5, 6.85), (6.95, 7.7))
            for y in (-L2 + 0.9, 0.0):
                xa, xb = sorted((s * (hw + 0.02), s * (hw + 0.16)))
                box(a, f"SideMarker{s}{y}", (xa, y - 0.2, zb + 0.08), (xb, y + 0.2, zb + 0.33), "pd_amber", bev=0.02)
        box(a, "FrontTop", (-hw + 0.3, -L2 - 0.12, zt - 0.45), (hw - 0.3, -L2 + 0.3, zt + 0.05), "steel", bev=0.03)
        for x in (-3.4, 3.4):
            box(a, f"FrontMarker{x}", (x - 0.2, -L2 - 0.2, zt - 0.35), (x + 0.2, -L2 - 0.08, zt - 0.1), "pd_amber",
                bev=0.02)
        box(a, "GladBox", (-1.0, -L2 - 0.3, zb + 0.6), (1.0, -L2 + 0.05, zb + 1.4), "blk_metal", bev=0.05)
        # under frame, kingpin, landing gear
        box(a, "Frame", (-hw + 0.1, -L2, zb - 0.5), (hw - 0.1, L2, zb + 0.05), "steel_dk", bev=0.03)
        a.tube("Kingpin", (0, KINGPIN_Y, zb - 0.45), (0, KINGPIN_Y, zb - 1.05), 0.2, 0.2, "steel", seg=12)
        for s in (-1, 1):
            x = s * 3.0
            box(a, f"Leg{s}", (x - 0.22, -15.2, 0.35), (x + 0.22, -14.8, zb - 0.45), "steel_dk", bev=0.03)
            box(a, f"Foot{s}", (x - 0.5, -15.5, 0.0), (x + 0.5, -14.5, 0.38), "steel_dk", bev=0.05)
            box(a, f"LegBrace{s}", (x - 0.06, -15.05, 2.6), (x + 0.06, -11.0, 2.8), "steel_dk", bev=0.0,
                M=Matrix.Translation((0, -15.0, 2.7)) @ Matrix.Rotation(R(18), 4, "X") @
                Matrix.Translation((0, 15.0, -2.7)))
        box(a, "LegCross", (-3.0, -15.1, 1.6), (3.0, -14.9, 1.8), "steel_dk", bev=0.0)
        box(a, "CrankBox", (3.15, -15.25, 2.4), (3.55, -14.75, 2.95), "blk_metal", bev=0.03)
        a.tube("Crank", (3.5, -15.0, 2.7), (4.2, -15.0, 2.7), 0.05, 0.05, "steel", seg=6)
        a.tube("CrankHandle", (4.2, -15.0, 2.7), (4.2, -15.0, 2.0), 0.05, 0.05, "steel", seg=6)
        # suspension + wheels
        for s in (-1, 1):
            xa, xb = sorted((s * 1.4, s * 2.2))
            box(a, f"Slider{s}", (xa, 15.0, 2.6), (xb, 24.8, zb - 0.45), "steel_dk", bev=0.03)
            for y in (18.5, 22.0):
                box(a, f"Hanger{s}{y}", (xa + 0.1, y - 0.3, 1.6), (xb - 0.1, y + 0.3, 2.65), "steel_dk", bev=0.03)
        for i, y in ((1, 18.5), (2, 22.0)):
            a.tube(f"Axle{i}", (-2.9, y, Rw), (2.9, y, Rw), 0.2, 0.2, "steel_dk", seg=8)
            wheel(a, f"L{i}", (3.35, y, Rw), Rw, 1.9, 1, dual=True, seg=18)
            wheel(a, f"R{i}", (-3.35, y, Rw), Rw, 1.9, -1, dual=True, seg=18)
        for s in (-1, 1):
            xa, xb = sorted((s * 2.45, s * 4.3))
            box(a, f"Flap{s}", (xa, 24.15, 0.6), (xb, 24.28, zb - 0.4), "black", bev=0.03)
        # rear frame, doors, bumper, lamps
        for s in (-1, 1):
            xa, xb = sorted((s * 4.1, s * 4.62))
            box(a, f"RearPost{s}", (xa, L2 - 0.3, zb - 0.4), (xb, L2 + 0.32, zt + 0.08), "steel", bev=0.04)
            box(a, f"Tail{s}", (s * 3.2 - 0.45, L2 + 0.28, zb - 0.25), (s * 3.2 + 0.45, L2 + 0.4, zb + 0.3),
                "post_red", bev=0.03)
            box(a, f"Strut{s}", (s * 2.6 - 0.12, L2 - 0.6, 1.9), (s * 2.6 + 0.12, L2 - 0.2, zb - 0.4), "steel_dk",
                bev=0.02)
        box(a, "RearHeader", (-4.62, L2 - 0.3, zt - 0.95), (4.62, L2 + 0.32, zt + 0.08), "steel", bev=0.04)
        box(a, "RearSill", (-4.62, L2 - 0.3, zb - 0.4), (4.62, L2 + 0.32, zb + 0.45), "steel", bev=0.04)
        for x in (-0.6, 0.0, 0.6):
            box(a, f"TopLamp{x}", (x - 0.18, L2 + 0.3, zt - 0.6), (x + 0.18, L2 + 0.4, zt - 0.35), "post_red",
                bev=0.02)
        box(a, "IccBar", (-3.9, L2 - 0.7, 1.6), (3.9, L2 - 0.1, 2.0), "steel_dk", bev=0.04)
        for s, role in ((1, "DoorRearL"), (-1, "DoorRearR")):
            xa, xb = sorted((s * 0.03, s * 4.1))
            box(a, role, (xa, L2 + 0.02, zb + 0.45), (xb, L2 + 0.18, zt - 0.95), "post_white", bev=0.05, keep=True)
            rods = []
            for xr in (1.0, 3.1):
                x = s * xr
                rods.append(a.tube(tmp(role), (x, L2 + 0.24, zb + 0.05), (x, L2 + 0.24, zt - 0.6), 0.07, 0.07,
                                   "steel", seg=8, keep=True))
                rods.append(a.tube(tmp(role), (x, L2 + 0.24, 8.1), (x - s * 0.9, L2 + 0.3, 7.8), 0.05, 0.05,
                                   "steel", seg=6, keep=True))
                for z in (5.5, 10.0, 13.0):
                    rods.append(box(a, tmp(role), (x - 0.14, L2 + 0.15, z), (x + 0.14, L2 + 0.32, z + 0.25),
                                    "steel", bev=0.02, keep=True))
            join(a, rods, role + "Rods")


def tractor(lib, name="PostTractorDayCab"):
    Rw = 1.8
    hw = 4.1
    with lib.asset(name, category=CAT, collision="Box",
                   notes="Generic day-cab tractor (4x2) for PostTrailerBox: white with a blue/red hood stripe, no "
                         "markings. Driver on the left (+X), as for highway trucks. Moving parts: _WheelFL/FR "
                         "(steer), _WheelRL/RR (duals) + _Rim*; _DoorDriver (+X) and _DoorPassenger (-X), hinged "
                         "on their front (-Y) edge, with _*Glass. Fifth wheel top 4.0 = trailer frame underside. ~6,000 "
                         "tris budget (vehicle).") as a:
        # chassis
        for s in (-1, 1):
            xa, xb = sorted((s * 1.3, s * 2.0))
            box(a, f"Rail{s}", (xa, -10.4, 2.3), (xb, 10.9, 3.2), "blk_metal", bev=0.03)
            box(a, f"Tail{s}", (xa + 0.05, 10.85, 2.55), (xb - 0.05, 10.97, 3.0), "post_red", bev=0.02)
        box(a, "Engine", (-1.9, -10.3, 2.4), (1.9, -4.5, 4.05), "black", bev=0.05)
        box(a, "FifthBase", (-1.6, 4.4, 3.1), (1.6, 7.6, 3.75), "blk_metal", bev=0.04)
        side_prism(a, "FifthWheel", [(4.3, 3.7), (4.3, 3.85), (4.9, 4.0), (7.7, 4.0), (8.0, 3.8), (8.0, 3.7)],
                   -1.95, 1.95, "blk_metal", bev=0.02)
        box(a, "DeckPlate", (-2.3, 0.8, 3.1), (2.3, 3.6, 3.3), "steel", bev=0.02)
        # hood, fenders, grille, bumper
        side_prism(a, "Hood", [(-10.8, 3.9), (-10.8, 7.0), (-10.45, 7.45), (-4.6, 8.05), (-4.5, 8.05), (-4.5, 3.9)],
                   -3.0, 3.0, "post_white", bev=0.18, seg=2)
        fprof = [(-10.35, 2.8), (-10.15, 4.7), (-4.85, 4.95), (-4.55, 2.9)] + arch(-7.2, Rw, 2.15, 2.9)[::-1]
        for s in (-1, 1):
            xa, xb = sorted((s * 2.9, s * 4.15))
            side_prism(a, f"Fender{s}", fprof, xa, xb, "post_white", bev=0.12, seg=2)
            xa, xb = sorted((s * 3.05, s * 3.95))
            box(a, f"Headlamp{s}", (xa, -10.5, 3.85), (xb, -10.1, 4.5), "chrome", bev=0.05)
            box(a, f"HeadGlass{s}", (xa + 0.08, -10.56, 3.93), (xb - 0.08, -10.4, 4.42), "glass", bev=0.03)
            box(a, f"Signal{s}", (xa, -10.42, 3.3), (xb, -10.15, 3.7), "pd_amber", bev=0.03)
            stripe(a, f"{s}", 3.0, s, -10.2, -5.0, (5.15, 5.4), (5.5, 6.1))
        box(a, "GrilleBack", (-2.25, -10.95, 4.05), (2.25, -10.7, 6.75), "black", bev=0.03)
        for k in range(6):
            z = 4.3 + k * 0.42
            box(a, f"GrilleSlat{k}", (-2.15, -11.02, z), (2.15, -10.9, z + 0.12), "chrome", bev=0.02)
        for s in (-1, 1):
            box(a, f"GrilleSide{s}", (s * 2.35 - 0.15, -11.05, 3.95), (s * 2.35 + 0.15, -10.7, 6.85), "chrome",
                bev=0.04)
        box(a, "GrilleTop", (-2.5, -11.05, 6.75), (2.5, -10.7, 7.0), "chrome", bev=0.04)
        box(a, "Bumper", (-4.2, -11.5, 1.55), (4.2, -10.4, 2.85), "steel", bev=0.15, seg=2)
        # cab
        cab = [(-4.6, 3.1), (-4.6, 8.3), (-4.1, 10.95), (-3.7, 11.4), (0.8, 11.4), (0.8, 3.1)]
        side_prism(a, "Cab", cab, -hw, hw, "post_white", bev=0.2, seg=2)
        slant(a, "Windshield", (-4.6, 8.3), (-4.1, 10.95), -3.75, 3.75, -0.03, 0.04, "pd_window", inset=0.2)
        wipers(a, (-4.6, 8.3), (-4.1, 10.95), (-2.0, 1.6), 1.9)
        box(a, "Visor", (-3.9, -4.15, 11.0), (3.9, -3.55, 11.15), "post_white", bev=0.04)
        box(a, "BackGlass", (-1.3, 0.78, 8.6), (1.3, 0.86, 10.2), "pd_window", bev=0.03)
        for s, role in ((1, "DoorDriver"), (-1, "DoorPassenger")):
            xa, xb = sorted((s * (hw - 0.04), s * (hw + 0.1)))
            box(a, role, (xa, -3.95, 4.6), (xb, -0.25, 10.55), "post_white", bev=0.08, keep=True)
            side_glass(a, role + "Glass", hw + 0.1, s, -3.7, -0.6, 7.9, 10.25, keep=True)
            xa, xb = sorted((s * (hw + 0.06), s * (hw + 0.2)))
            box(a, role + "Handle", (xa, -1.1, 7.2), (xb, -0.6, 7.4), "black", bev=0.03, keep=True)
            mirror_arm(a, f"Mirror{s}", s, (s * 3.9, -4.3, 9.2), (s * 5.0, -4.6, 9.3),
                       (s * 5.0 - 0.25, -4.75, 7.4), (s * 5.0 + 0.25, -4.5, 9.7))
            a.tube(f"MirrorLow{s}", (s * 3.9, -4.4, 7.8), (s * 4.95, -4.63, 7.75), 0.06, 0.06, "black", seg=8)
            a.tube(f"Grab{s}", (s * (hw + 0.05), -4.3, 5.0), (s * (hw + 0.05), -4.3, 8.0), 0.07, 0.07, "chrome",
                   seg=8)
        # fuel tank (+X) and battery box (-X) with steps on top
        a.tube("TankStrapL", (2.0, -3.0, 3.0), (2.7, -3.0, 3.0), 0.12, 0.12, "blk_metal", seg=6)
        a.tube("TankStrapL2", (2.0, -0.5, 3.0), (2.7, -0.5, 3.0), 0.12, 0.12, "blk_metal", seg=6)
        a.lathe("Tank", [(0, -2.1), (0.8, -2.1), (0.9, -2.0), (0.9, 2.0), (0.8, 2.1), (0, 2.1)], "chrome", seg=14,
                loc=(3.35, -1.75, 2.3), rot=(R(90), 0, 0))
        for yb in (-3.3, -0.2):
            a.lathe(f"TankBand{yb}", [(0.92, -0.08), (0.92, 0.08)], "blk_metal", seg=14, closed=False,
                    loc=(3.35, yb, 2.3), rot=(R(90), 0, 0))
        box(a, "BattBox", (-4.0, -3.85, 1.4), (-2.0, 0.35, 3.15), "blk_metal", bev=0.06)
        for s in (-1, 1):
            xa, xb = sorted((s * 2.6, s * 4.25))
            box(a, f"Step{s}", (xa, -3.7, 3.15), (xb, -0.7, 3.32), "steel", bev=0.03)
        # exhaust stack behind the cab (-X)
        box(a, "Muffler", (-3.9, 0.95, 3.2), (-3.1, 1.75, 6.2), "blk_metal", bev=0.08)
        box(a, "MufflerBrace", (-3.3, 1.05, 2.8), (-1.9, 1.65, 3.3), "blk_metal", bev=0.03)
        a.tube("Stack", (-3.5, 1.35, 6.1), (-3.5, 1.35, 13.6), 0.25, 0.25, "chrome", seg=10)
        for z in (7.8, 10.6):
            box(a, f"StackClamp{z}", (-3.8, 0.7, z), (-3.2, 1.65, z + 0.25), "blk_metal", bev=0.03)
        # quarter fenders + mud flaps over the drive axle
        for s in (-1, 1):
            xa, xb = sorted((s * 2.35, s * 4.35))
            box(a, f"Flap{s}", (xa, 8.25, 0.6), (xb, 8.38, 3.4), "black", bev=0.03)
            a.tube(f"FlapArm{s}", (s * 1.8, 8.3, 3.25), (s * 4.3, 8.3, 3.25), 0.1, 0.1, "blk_metal", seg=6)
            xa, xb = sorted((s * 2.3, s * 4.4))
            box(a, f"Quarter{s}", (xa, 4.5, 3.72), (xb, 7.5, 3.86), "black", bev=0.04)
            xa, xb = sorted((s * 1.9, s * 2.5))
            box(a, f"QuarterArm{s}", (xa, 5.8, 3.1), (xb, 6.2, 3.8), "blk_metal", bev=0.02)
        # running gear
        a.tube("AxleF", (-3.1, -7.2, Rw), (3.1, -7.2, Rw), 0.2, 0.2, "steel_dk", seg=8)
        box(a, "SpringF", (-1.95, -8.6, 1.9), (1.95, -5.8, 2.4), "steel_dk", bev=0.03)
        wheel(a, "FL", (3.55, -7.2, Rw), Rw, 1.0, 1, seg=18)
        wheel(a, "FR", (-3.55, -7.2, Rw), Rw, 1.0, -1, seg=18)
        a.tube("AxleR", (-2.9, 6.0, Rw), (2.9, 6.0, Rw), 0.22, 0.22, "steel_dk", seg=8)
        box(a, "Diff", (-0.7, 5.4, 1.1), (0.7, 6.6, 2.5), "steel_dk", bev=0.15)
        box(a, "SpringR", (-1.95, 4.6, 1.9), (1.95, 7.4, 2.4), "steel_dk", bev=0.03)
        wheel(a, "RL", (3.35, 6.0, Rw), Rw, 1.9, 1, dual=True, seg=18)
        wheel(a, "RR", (-3.35, 6.0, Rw), Rw, 1.9, -1, dual=True, seg=18)


def coupling_note(lib):
    """Append the tractor -> trailer coupling offset (pivots are bbox centres) to both notes."""
    recs = {r["name"]: r for r in lib.assets}
    t, tr = recs["PostTractorDayCab"], recs["PostTrailerBox"]
    tlo, thi = bbox(t["objects"])
    rlo, rhi = bbox(tr["objects"])
    dy = (FIFTH_Y - (tlo.y + thi.y) / 2) - (KINGPIN_Y - (rlo.y + rhi.y) / 2)
    txt = (f" Coupling: trailer pivot = tractor pivot moved {dy:.2f} studs along the tractor's back (+local Y, "
           f"i.e. LookVector * {-dy:.2f}), same height and turn: the kingpin then sits in the fifth wheel.")
    t["notes"] += txt
    tr["notes"] += txt


# ------------------------------------------------------------------ ground paint and signs
def stall_lines(lib):
    L, W, w = 30.0, 12.0, 0.5
    with lib.asset("PostStallLines", category=CAT, collision="Box",
                   notes=f"Mail-truck parking stall paint: two {w:g} x {L:g} white lines {W:g} apart (centres) and a "
                         f"stop bar across the head end (+Y). 0.02 thick: set the pivot on the asphalt top. Entrance = "
                         f"-Y. For a row add PostStallLine every {W:g}. Fits PostMailVan and PostStepVan.") as a:
        for s in (-1, 1):
            box(a, f"Line{s}", (s * W / 2 - w / 2, -L / 2, 0), (s * W / 2 + w / 2, L / 2, PAINT), "line_w", bev=0.0)
        box(a, "StopBar", (-W / 2 + w / 2, L / 2 - 1.5, 0), (W / 2 - w / 2, L / 2 - 1.0, PAINT), "line_w", bev=0.0)
    with lib.asset("PostStallLine", category=CAT, collision="Box",
                   notes=f"Extends a row of PostStallLines by one stall: a {w:g} x {L:g} white line with the stop bar "
                         f"of the new stall running toward -X. Place it {W:g} past the last line (+X); the pivot is the "
                         f"centre of line + stop bar, 5.75 left of the line.") as a:
        box(a, "Line", (-w / 2, -L / 2, 0), (w / 2, L / 2, PAINT), "line_w", bev=0.0)
        box(a, "StopBar", (-W + w / 2, L / 2 - 1.5, 0), (-w / 2, L / 2 - 1.0, PAINT), "line_w", bev=0.0)


SEGS = {  # seven-segment digits: a top, b top-right, c bottom-right, d bottom, e bottom-left, f top-left, g middle
    1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc",
}


def digit(a, n, cx, zc, H, Wd, t, y0, y1, sw):
    h2, w2 = H / 2, Wd / 2
    hs = {"a": (cx - w2, zc + h2 - t, cx + w2, zc + h2), "g": (cx - w2, zc - t / 2, cx + w2, zc + t / 2),
          "d": (cx - w2, zc - h2, cx + w2, zc - h2 + t),
          "f": (cx - w2, zc, cx - w2 + t, zc + h2), "b": (cx + w2 - t, zc, cx + w2, zc + h2),
          "e": (cx - w2, zc - h2, cx - w2 + t, zc), "c": (cx + w2 - t, zc - h2, cx + w2, zc)}
    if n == 1:
        box(a, "Num", (cx - t / 2, y0, zc - h2), (cx + t / 2, y1, zc + h2), sw, bev=0.02)
        box(a, "NumFlag", (cx - t / 2 - 0.22, y0, zc + h2 - t), (cx, y1, zc + h2), sw, bev=0.02)
        box(a, "NumFoot", (cx - 0.28, y0, zc - h2), (cx + 0.28, y1, zc - h2 + t * 0.8), sw, bev=0.02)
        return
    for k in SEGS[n]:
        x0, z0, x1, z1 = hs[k]
        box(a, "Seg" + k, (x0, y0, z0), (x1, y1, z1), sw, bev=0.02)


def stall_sign(lib, n):
    with lib.asset(f"PostStallSign{n}", category=CAT, collision="Box",
                   notes=f"Numbered stall sign ({n}) on a steel post, 7.9 tall, blue plate with a white number, faces "
                         f"-Y (into the stall). Stand it at the head end of a PostStallLines stall.") as a:
        a.tube("Post", (0, 0.05, 0.0), (0, 0.05, 7.4), 0.12, 0.12, "steel", seg=8)
        a.lathe("Flange", [(0, 0), (0.35, 0), (0.35, 0.08), (0.12, 0.14), (0, 0.14)], "steel", seg=12)
        a.lathe("Cap", [(0, 7.4), (0.15, 7.4), (0.15, 7.48), (0, 7.52)], "steel", seg=8, loc=(0, 0.05, 0))
        box(a, "Plate", (-0.85, -0.12, 5.5), (0.85, -0.04, 7.6), "post_blue", bev=0.04)
        for z in (5.8, 7.25):
            box(a, f"Band{z}", (-0.18, -0.07, z), (0.18, 0.2, z + 0.12), "steel", bev=0.02)
        y0, y1 = -0.15, -0.1
        for xa, za, xb, zbb in ((-0.75, 5.6, 0.75, 5.66), (-0.75, 7.44, 0.75, 7.5), (-0.75, 5.6, -0.69, 7.5),
                                (0.69, 5.6, 0.75, 7.5)):
            box(a, f"Border{xa}{za}{xb}", (xa, y0, za), (xb, y1, zbb), "post_white", bev=0.0)
        digit(a, n, 0.0, 6.55, 1.3, 0.75, 0.18, y0, y1, "post_white")


# ------------------------------------------------------------------ charger
def charger(lib, name="PostChargerPost"):
    with lib.asset(name, category=CAT, collision="Box",
                   notes="EV charging post for electric delivery vans: white pedestal with blue cap on a concrete "
                         "pad, screen and status strip on the front (-Y), connector parked in its holster with the "
                         "cable hanging in a loop on the +X side.") as a:
        box(a, "Pad", (-1.4, -1.1, 0), (1.4, 1.0, 0.3), "concrete", bev=0.05)
        box(a, "Body", (-0.65, -0.4, 0.28), (0.65, 0.4, 5.75), "post_white", bev=0.12, seg=2)
        box(a, "Cap", (-0.72, -0.47, 5.7), (0.72, 0.47, 6.0), "post_blue", bev=0.06, seg=2)
        box(a, "Kick", (-0.68, -0.43, 0.28), (0.68, 0.43, 0.7), "post_blue", bev=0.04)
        box(a, "Face", (-0.5, -0.45, 2.75), (0.5, -0.36, 5.45), "panel_dk", bev=0.04)
        box(a, "Screen", (-0.38, -0.48, 4.15), (0.38, -0.43, 5.15), "screen", bev=0.02)
        box(a, "Status", (-0.3, -0.48, 5.24), (0.3, -0.43, 5.32), "display", bev=0.01)
        box(a, "Holster", (0.02, -0.66, 3.0), (0.48, -0.4, 3.55), "black", bev=0.04)
        a.tube("Connector", (0.25, -0.55, 3.25), (0.25, -0.78, 4.05), 0.12, 0.12, "black", seg=10, cap_round=0.4)
        a.tube("Grip", (0.25, -0.75, 3.95), (0.25, -0.55, 4.35), 0.09, 0.09, "black", seg=8)
        a.sweep("Cable", [(0.25, -0.6, 4.3), (0.45, -0.75, 4.2), (0.95, -0.75, 3.0), (1.1, -0.55, 1.6),
                          (0.95, -0.2, 1.4), (0.95, 0.05, 2.5), (0.7, 0.05, 4.2), (0.55, 0.05, 4.5)], 0.06, "black",
                res=8)
        box(a, "CableGland", (0.6, -0.12, 4.35), (0.72, 0.22, 4.65), "black", bev=0.03)


# ------------------------------------------------------------------ carts
def carrier_cart(lib, name="PostCarrierCart"):
    with lib.asset(name, category=CAT, collision="Hull",
                   notes="Carrier's two-wheel push cart: steel frame, wire basket with a canvas liner, two rear "
                         "wheels (_WheelL / _WheelR, kept) and front feet; push from the handle at the back (+Y).") as a:
        Rw = 0.55
        for s, t in ((1, "L"), (-1, "R")):
            x = s * 1.0
            prof = [(0.3, -0.1), (Rw - 0.08, -0.1), (Rw, -0.04), (Rw, 0.04), (Rw - 0.08, 0.1), (0.3, 0.1)]
            a.lathe("Wheel" + t, prof, "rubber", seg=18, loc=(x, 0.55, Rw), rot=(0, R(90) * s, 0), closed=True,
                    keep=True)
            a.lathe("Hub" + t, [(0, 0.08), (0.32, 0.06), (0.32, -0.08), (0, -0.08)], "steel", seg=12,
                    loc=(x, 0.55, Rw), rot=(0, R(90) * s, 0))
        a.tube("Axle", (-1.1, 0.55, Rw), (1.1, 0.55, Rw), 0.05, 0.05, "steel_dk", seg=8)
        for s in (-1, 1):
            x = s * 0.8
            a.tube(f"Strut{s}", (x, 0.55, Rw), (x, 0.55, 0.95), 0.05, 0.05, "steel", seg=8)
            a.sweep(f"Handle{s}", [(x, 0.5, 0.9), (x, 0.62, 2.4), (x, 0.82, 3.6), (x * 0.92, 0.9, 3.9)], 0.05,
                    "steel", res=6)
            a.tube(f"Leg{s}", (x, -0.8, 0.95), (x * 0.95, -0.85, 0.08), 0.05, 0.05, "steel", seg=8)
            box(a, f"Foot{s}", (x * 0.95 - 0.1, -0.95, 0.0), (x * 0.95 + 0.1, -0.75, 0.12), "rubber", bev=0.03)
        a.tube("HandleBar", (-0.78, 0.9, 3.9), (0.78, 0.9, 3.9), 0.05, 0.05, "steel", seg=8)
        a.tube("Grip", (-0.55, 0.9, 3.9), (0.55, 0.9, 3.9), 0.08, 0.08, "rubber", seg=10)
        # wire basket x +-0.8, y -0.8..0.5, z 0.95..2.9
        x0, x1, y0, y1, z0, z1 = -0.8, 0.8, -0.8, 0.5, 0.95, 2.9
        wr = 0.025
        for z in (z0, 1.6, 2.25, z1):
            r = 0.04 if z in (z0, z1) else wr
            a.tube(f"RingF{z}", (x0, y0, z), (x1, y0, z), r, r, "steel", seg=6)
            a.tube(f"RingB{z}", (x0, y1, z), (x1, y1, z), r, r, "steel", seg=6)
            a.tube(f"RingL{z}", (x1, y0, z), (x1, y1, z), r, r, "steel", seg=6)
            a.tube(f"RingR{z}", (x0, y0, z), (x0, y1, z), r, r, "steel", seg=6)
        for i in range(6):
            x = x0 + (x1 - x0) * i / 5
            a.tube(f"WireF{i}", (x, y0, z0), (x, y0, z1), wr, wr, "steel", seg=4)
            a.tube(f"WireB{i}", (x, y1, z0), (x, y1, z1), wr, wr, "steel", seg=4)
            a.tube(f"WireBot{i}", (x, y0, z0), (x, y1, z0), wr, wr, "steel", seg=4)
        for i in range(1, 4):
            y = y0 + (y1 - y0) * i / 4
            a.tube(f"WireL{i}", (x1, y, z0), (x1, y, z1), wr, wr, "steel", seg=4)
            a.tube(f"WireR{i}", (x0, y, z0), (x0, y, z1), wr, wr, "steel", seg=4)
        box(a, "Liner", (-0.76, -0.76, 0.98), (0.76, 0.46, 2.94), "canvas", bev=0.1, seg=2)
        box(a, "LinerHole", (-0.64, -0.64, 2.7), (0.64, 0.34, 2.955), "canvas_dk", bev=0.02)
        for k, (lo, hi) in enumerate((((-0.86, -0.86), (0.86, -0.72)), ((-0.86, 0.42), (0.86, 0.56)),
                                      ((-0.86, -0.86), (-0.72, 0.56)), ((0.72, -0.86), (0.86, 0.56)))):
            box(a, f"Cuff{k}", (lo[0], lo[1], 2.84), (hi[0], hi[1], 3.02), "canvas_dk", bev=0.04)


def bulk_container(lib, name="PostBulkContainer"):
    hx, hy = 2.1, 1.75
    zb, zt = 0.8, 6.0
    with lib.asset(name, category=CAT, collision="Box",
                   notes="Rolling wire bulk mail container 4.2 x 3.5 x 6: steel base on four casters, mesh sides, "
                         "open upper front and a drop-down lower front gate (_Gate, kept, hinge along its bottom "
                         "edge at z 0.8, swings out toward -Y).") as a:
        box(a, "Base", (-hx, -hy, 0.55), (hx, hy, zb), "steel_dk", bev=0.04)
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * (hx - 0.35), sy * (hy - 0.35)
                box(a, f"CasterPlate{sx}{sy}", (x - 0.22, y - 0.22, 0.5), (x + 0.22, y + 0.22, 0.56), "steel_dk",
                    bev=0.01)
                box(a, f"Fork{sx}{sy}", (x - 0.13, y - 0.15, 0.22), (x + 0.13, y + 0.15, 0.52), "steel", bev=0.02)
                a.lathe(f"Caster{sx}{sy}", [(0, -0.07), (0.2, -0.07), (0.25, -0.03), (0.25, 0.03), (0.2, 0.07),
                                            (0, 0.07)], "rubber", seg=12, loc=(x, y, 0.25), rot=(0, R(90), 0))
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * (hx - 0.08), sy * (hy - 0.08)
                box(a, f"Post{sx}{sy}", (x - 0.08, y - 0.08, zb - 0.02), (x + 0.08, y + 0.08, zt), "steel", bev=0.02)
        for (xa, ya, xb, yb, nm) in ((-hx, hy - 0.16, hx, hy, "B"), (-hx, -hy, -hx + 0.16, hy, "R"),
                                     (hx - 0.16, -hy, hx, hy, "L"), (-hx, -hy, hx, -hy + 0.16, "F")):
            box(a, f"Top{nm}", (xa, ya, zt - 0.14), (xb, yb, zt), "steel", bev=0.02)
            if nm != "F":
                box(a, f"Mid{nm}", (xa, ya, 3.4), (xb, yb, 3.52), "steel", bev=0.02)
        w = 0.035
        # side meshes (+-X) and back (+Y)
        for s in (-1, 1):
            x = s * (hx - 0.08)
            for i in range(1, 7):
                y = -hy + 2 * hy * i / 7
                box(a, f"V{s}{i}", (x - w, y - w, zb), (x + w, y + w, zt - 0.1), "steel", bev=0.0)
            for k in range(1, 10):
                z = zb + (zt - zb) * k / 10
                box(a, f"H{s}{k}", (x - w, -hy + 0.1, z - w), (x + w, hy - 0.1, z + w), "steel", bev=0.0)
        y = hy - 0.08
        for i in range(1, 8):
            x = -hx + 2 * hx * i / 8
            box(a, f"VB{i}", (x - w, y - w, zb), (x + w, y + w, zt - 0.1), "steel", bev=0.0)
        for k in range(1, 10):
            z = zb + (zt - zb) * k / 10
            box(a, f"HB{k}", (-hx + 0.1, y - w, z - w), (hx - 0.1, y + w, z + w), "steel", bev=0.0)
        # front gate (lower half)
        yg = -hy - 0.02
        parts = [box(a, tmp("Gate"), (-hx + 0.17, yg - 0.07, zb + 0.02), (hx - 0.17, yg + 0.07, zb + 0.14), "steel",
                     bev=0.02, keep=True),
                 box(a, tmp("Gate"), (-hx + 0.17, yg - 0.07, 3.26), (hx - 0.17, yg + 0.07, 3.4), "steel", bev=0.02,
                     keep=True)]
        for sx in (-1, 1):
            parts.append(box(a, tmp("Gate"), (sx * (hx - 0.17) - 0.07, yg - 0.07, zb + 0.02),
                             (sx * (hx - 0.17) + 0.07, yg + 0.07, 3.4), "steel", bev=0.02, keep=True))
        for i in range(1, 8):
            x = -hx + 0.17 + (2 * hx - 0.34) * i / 8
            parts.append(box(a, tmp("Gate"), (x - w, yg - w, zb + 0.1), (x + w, yg + w, 3.3), "steel", bev=0.0,
                             keep=True))
        for k in range(1, 5):
            z = zb + 0.08 + (3.33 - zb - 0.08) * k / 5
            parts.append(box(a, tmp("Gate"), (-hx + 0.2, yg - w, z - w), (hx - 0.2, yg + w, z + w), "steel", bev=0.0,
                             keep=True))
        for sx in (-1, 1):
            parts.append(box(a, tmp("Gate"), (sx * 1.2 - 0.15, yg - 0.12, 3.15), (sx * 1.2 + 0.15, yg + 0.02, 3.45),
                             "steel", bev=0.02, keep=True))
        join(a, parts, "Gate")
        box(a, "Placard", (hx - 0.05, -0.6, 4.2), (hx + 0.0, 0.6, 5.0), "paper_w", bev=0.01)
        box(a, "PlacardFrame", (hx - 0.07, -0.68, 4.12), (hx - 0.03, 0.68, 5.08), "steel_dk", bev=0.01)


# ------------------------------------------------------------------ parcels
def parcel(a, tag, cx, cy, zsup, size, yaw=0.0, tilt=(0.0, 0.0), sw="cardboard", tape="kraft", label=True,
           bev=0.04, embed=0.02):
    """Box resting at support height zsup (its lowest corner sinks `embed` into the support), with packing tape
    across the top and a shipping label."""
    sx, sy, sz = size
    Rm = Matrix.Rotation(R(yaw), 4, "Z") @ Matrix.Rotation(R(tilt[0]), 4, "X") @ Matrix.Rotation(R(tilt[1]), 4, "Y")
    corners = [Rm @ Vector((x, y, z)) for x in (-sx / 2, sx / 2) for y in (-sy / 2, sy / 2) for z in (0, sz)]
    zmin = min(c.z for c in corners)
    if zsup <= 0:
        embed = 0.0
    M = Matrix.Translation((cx, cy, zsup - embed - zmin)) @ Rm
    box(a, f"Box{tag}", (-sx / 2, -sy / 2, 0), (sx / 2, sy / 2, sz), sw, bev=bev, M=M)
    if tape:
        box(a, f"Tape{tag}", (-sx / 2 - 0.01, -0.1, sz - 0.02), (sx / 2 + 0.01, 0.1, sz + 0.012), tape, bev=0.0, M=M)
    if label:
        lw, ld = min(0.5, sx * 0.3), min(0.35, sy * 0.25)
        box(a, f"Label{tag}", (sx * 0.05, 0.14, sz - 0.01), (sx * 0.05 + lw, 0.14 + ld, sz + 0.016), "paper_w",
            bev=0.0, M=M)
    top = max(c.z for c in corners) + zsup - embed - zmin
    return top


def flat(a, tag, cx, cy, zsup, size, yaw, tilt, sw, bulge=0.0):
    """Mailer / envelope: a thin pillow (bulge) or flat sheet, resting at zsup."""
    sx, sy, sz = size
    Rm = Matrix.Rotation(R(yaw), 4, "Z") @ Matrix.Rotation(R(tilt[0]), 4, "X") @ Matrix.Rotation(R(tilt[1]), 4, "Y")
    corners = [Rm @ Vector((x, y, z)) for x in (-sx / 2, sx / 2) for y in (-sy / 2, sy / 2) for z in (0, sz)]
    zmin = min(c.z for c in corners)
    M = Matrix.Translation((cx, cy, zsup - (0.015 if zsup > 0 else 0.0) - zmin)) @ Rm
    if bulge:
        ob = a.rbox(f"Flat{tag}", (-sx / 2, -sy / 2, 0), (sx / 2, sy / 2, sz), sw, bev=min(0.05, sz * 0.3), cuts=2,
                    bulge=(0, 0, bulge))
        ob.data.transform(Matrix.Translation(ob.location))
        ob.location = (0, 0, 0)
        ob.data.transform(M)
    else:
        ob = box(a, f"Flat{tag}", (-sx / 2, -sy / 2, 0), (sx / 2, sy / 2, sz), sw, bev=min(0.012, sz * 0.3), M=M)
    zl = min(v.co.z for v in ob.data.vertices)   # bulged mailers swell below their box: sit them on the support
    ob.data.transform(Matrix.Translation((0, 0, zsup - (0.015 if zsup > 0 else 0.0) - zl)))
    return ob


def parcel_pile(lib, name="PostParcelPile"):
    with lib.asset(name, category=CAT, collision="Box",
                   notes="Unsorted parcels heaped on the dock floor (~7 x 5.5 x 3): cardboard and white boxes with "
                         "tape and labels, padded mailers, envelopes and a slumped canvas sack. One prop; pieces "
                         "rest on each other.") as a:
        # bottom layer (on the floor)
        b = []
        b.append(parcel(a, "A", -2.2, 0.6, 0, (1.9, 1.5, 1.3), yaw=8))
        b.append(parcel(a, "B", -0.3, 0.9, 0, (1.6, 1.6, 1.6), yaw=-5))
        b.append(parcel(a, "C", 1.6, 0.4, 0, (2.0, 1.4, 1.1), yaw=14, sw="post_white"))
        b.append(parcel(a, "D", -1.2, -1.3, 0, (1.3, 1.0, 0.8), yaw=-22))
        b.append(parcel(a, "E", 0.7, -1.2, 0, (1.0, 0.9, 0.9), yaw=35))
        b.append(parcel(a, "F", 2.6, -1.4, 0, (0.9, 0.7, 0.6), yaw=-10, sw="post_white"))
        b.append(parcel(a, "G", -2.9, -1.2, 0, (0.8, 0.8, 0.55), yaw=40))
        # second layer
        parcel(a, "H", -1.7, 0.7, b[0], (1.2, 1.0, 0.9), yaw=-12, tilt=(0, 4))
        t = parcel(a, "I", -0.2, 0.9, b[1], (1.1, 0.9, 0.8), yaw=20)
        parcel(a, "J", 1.5, 0.5, b[2], (1.0, 0.8, 0.7), yaw=-30, tilt=(3, 0))
        parcel(a, "K", -0.1, 0.9, t, (0.7, 0.6, 0.5), yaw=-8, sw="post_white")
        # leaning boxes: one corner on the floor, one on a box
        parcel(a, "L", -0.55, -0.15, 0.35, (0.9, 0.7, 0.7), yaw=5, tilt=(-14, 0))
        parcel(a, "M", 1.0, -0.35, 0.3, (0.8, 0.6, 0.6), yaw=-15, tilt=(-12, 6), sw="post_white")
        # mailers and envelopes
        flat(a, "N", 0.6, -2.3, 0.0, (1.0, 0.7, 0.16), 20, (0, 0), "mailer_y", bulge=0.5)
        flat(a, "O", -2.1, 0.5, b[0] - 0.02, (0.9, 0.6, 0.14), -30, (0, -3), "mailer_y", bulge=0.5)
        flat(a, "P", 2.4, 0.6, b[2] - 0.02, (0.9, 0.65, 0.15), 50, (0, 0), "mailer_y", bulge=0.5)
        flat(a, "Q", -1.9, -2.3, 0.0, (1.0, 0.5, 0.03), -15, (0, 0), "paper_w")
        flat(a, "R", -0.6, -2.5, 0.0, (1.2, 0.85, 0.03), 30, (0, 0), "manila")
        flat(a, "S", 3.0, -0.1, 0.0, (0.9, 0.5, 0.03), 70, (0, 0), "kraft")
        flat(a, "T", 1.8, -2.4, 0.0, (1.0, 0.48, 0.03), -40, (0, 0), "paper_w")
        flat(a, "U", -0.25, 0.85, b[1] - 0.01 + 0.0, (0.9, 0.45, 0.03), 60, (0, 0), "paper_w")
        # slumped canvas sack leaning on box A
        sack = a.rbox("Sack", (-0.8, -0.65, 0), (0.8, 0.65, 1.6), "canvas", bev=0.25, seg=2, cuts=2,
                      bulge=(0.15, 0.15, 0.0))
        sack.data.transform(Matrix.Translation(sack.location))
        sack.location = (0, 0, 0)
        sack.data.transform(Matrix.Translation((-3.6, 1.0, 0.0)) @ Matrix.Rotation(R(-10), 4, "Y") @
                            Matrix.Rotation(R(15), 4, "Z"))
        zlow = min(v.co.z for v in sack.data.vertices)
        sack.data.transform(Matrix.Translation((0, 0, -zlow)))
        neck = a.tube("SackNeck", (-3.82, 1.05, 1.4), (-3.9, 1.05, 2.0), 0.28, 0.14, "canvas", seg=10)
        a.tube("SackTie", (-3.86, 1.05, 1.68), (-3.87, 1.05, 1.8), 0.21, 0.2, "canvas_dk", seg=10)
        _ = neck


def gaylord(lib, name="PostGaylord"):
    hx, hy, c = 2.1, 1.75, 0.5
    z0, z1, t = 0.55, 3.8, 0.09
    with lib.asset(name, category=CAT, collision="Box",
                   notes="Gaylord (bulk corrugated bin) on a wood pallet, heaped with parcels. 4.3 x 3.6 x ~4.7. "
                         "Fork entry from the front and back (-Y / +Y).") as a:
        # pallet
        for i, y in enumerate((-1.55, 0.0, 1.55)):
            box(a, f"PBot{i}", (-2.15, y - 0.25, 0.0), (2.15, y + 0.25, 0.1), "board", bev=0.02)
            for j, x in enumerate((-1.85, 0.0, 1.85)):
                box(a, f"PBlock{i}{j}", (x - 0.3, y - 0.25, 0.09), (x + 0.3, y + 0.25, 0.42), "board_dk", bev=0.03)
            box(a, f"PStr{i}", (-2.15, y - 0.25, 0.41), (2.15, y + 0.25, 0.5), "board", bev=0.02)
        for k in range(7):
            x = -2.15 + 0.3 + k * (3.7 / 6)
            box(a, f"PTop{k}", (x - 0.28, -1.8, 0.49), (x + 0.28, 1.8, 0.58), "board", bev=0.02)
        # octagonal open-top box
        def octa(dx, dy, cc):
            return [(-dx + cc, -dy), (dx - cc, -dy), (dx, -dy + cc), (dx, dy - cc), (dx - cc, dy), (-dx + cc, dy),
                    (-dx, dy - cc), (-dx, -dy + cc)]
        out_p, in_p = octa(hx, hy, c), octa(hx - t, hy - t, c * 0.95)
        bm = bmesh.new()
        ob_ = [bm.verts.new((x, y, z0)) for x, y in out_p]
        ot_ = [bm.verts.new((x, y, z1)) for x, y in out_p]
        it_ = [bm.verts.new((x, y, z1)) for x, y in in_p]
        ib_ = [bm.verts.new((x, y, z0 + t)) for x, y in in_p]
        n = len(out_p)
        bm.faces.new(list(reversed(ob_)))
        bm.faces.new(ib_)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((ob_[i], ob_[j], ot_[j], ot_[i]))
            bm.faces.new((ot_[i], ot_[j], it_[j], it_[i]))
            bm.faces.new((it_[i], it_[j], ib_[j], ib_[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        rim = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5 and
               any(v.co.z > z1 - 1e-4 for v in e.verts) and all(v.co.z > z1 - 1e-4 for v in e.verts)]
        bmesh.ops.bevel(bm, geom=rim, offset=0.03, offset_type="OFFSET", segments=1, affect="EDGES",
                        clamp_overlap=True)
        a._finish("Bin", bm, "cardboard")
        # straps + label
        for z in (1.4, 2.9):
            for (xa, ya, xb, yb) in ((-hx + c, -hy - 0.02, hx - c, -hy + 0.01), (-hx + c, hy - 0.01, hx - c, hy + 0.02),
                                     (-hx - 0.02, -hy + c, -hx + 0.01, hy - c), (hx - 0.01, -hy + c, hx + 0.02, hy - c)):
                box(a, f"Strap{z}{xa}{ya}", (xa, ya, z), (xb, yb, z + 0.15), "post_blue", bev=0.0)
        box(a, "Label", (-0.6, -hy - 0.03, 2.0), (0.6, -hy + 0.01, 2.7), "paper_w", bev=0.005)
        # heap of parcels inside
        box(a, "Fill", (-1.6, -1.3, z0 + 0.05), (1.6, 1.3, 3.35), "cardboard_dk", bev=0.05)
        zt = 3.35
        parcel(a, "A", -1.0, -0.7, zt, (1.2, 1.0, 0.8), yaw=10, tilt=(6, 0))
        parcel(a, "B", 0.6, -0.6, zt, (1.4, 0.9, 0.7), yaw=-25, sw="post_white")
        t2 = parcel(a, "C", 0.2, 0.6, zt, (1.3, 1.1, 1.0), yaw=5, tilt=(0, -5))
        parcel(a, "D", -1.2, 0.8, zt, (0.9, 0.8, 0.6), yaw=40)
        parcel(a, "E", 1.3, 0.7, zt, (0.7, 0.8, 0.55), yaw=-15, tilt=(-8, 0))
        parcel(a, "F", 0.15, 0.55, t2, (0.8, 0.6, 0.5), yaw=30, sw="post_white")
        flat(a, "G", -0.4, -0.2, zt, (0.9, 0.6, 0.14), 70, (0, 0), "mailer_y", bulge=0.5)
        flat(a, "H", 1.3, -0.8, zt, (0.8, 0.45, 0.03), -20, (0, 0), "manila")


# ------------------------------------------------------------------ build
if __name__ == "__main__":
    lib = Library("gen_post_dock")
    dock_small(lib)
    dock_plate(lib)
    mail_van(lib)
    step_van(lib)
    tractor(lib)
    trailer(lib)
    coupling_note(lib)
    stall_lines(lib)
    for n in range(1, 7):
        stall_sign(lib, n)
    charger(lib)
    carrier_cart(lib)
    bulk_container(lib)
    parcel_pile(lib)
    gaylord(lib)
    lib.finish()
