"""Y6 play and patio: swing set, patio umbrella, gas cart grill, kettle grill (ASSET_LIB.md 4.4).

Sizes copy the old Suburban House yard (reference/suburban-house/HouseYard.py build_swing(), build_patio()).
Front = -Y, 1 unit = 1 stud, pivot bottom centre. Category "Yard".

Brief (style A, clean realistic)
- Seen from walking distance in the backyard; the player walks up to the grill to scrub it.
- SwingSetA ~15.1 W x 6.9 D x 9.4 H (old SwingSet_Frame + SwingSet_Swings): blue powder-coated steel A-frame,
  legs splayed in Y (and a little in X), top beam 9 high, black A-brackets wrapping the beam, cross braces at
  4.5, plastic foot caps, beam end caps. Two belt swings at x = +-3: swivel hangers clamp the beam, real
  interlocking chain links down to plastic-coated grip sleeves, steel clips into a sagging rubber belt seat.
  Silhouette: a wide "A - A" frame with a long top bar and two hanging U-seats.
  Each swing is kept as two meshes so it can swing later: Swing<n>Chain (steel: hanger, links, clips,
  non-colliding) and Swing<n>Seat (rubber: belt seat + grip sleeves). Swing axis = the beam (x, y 0, z 9).
- PatioUmbrellaA ~8.9 W x 8.9 D x 9.55 H (old Patio_Umbrella): teal 8-panel canopy (apex 9.0, rim 7.6, radius
  4.4) with panels sagging between the ribs and a scalloped valance hem, vent cap + finial, 8 ribs and 8
  stretchers to a runner on the pole, crank box, weighted round base. The pole stands through PatioTableA's
  centre (the old umbrella started on the table top; this one stands on the ground under the table).
  Silhouette: a wide shallow octagonal cone on a thin pole.
- GrillGasA ~6.5 W x 2.6 D x 4.4 H (old Patio_Grill): black cart cabinet with steel doors on four legs (two
  wheels on the left, rubber feet on the right), black cast firebox, slanted steel control panel with 4 knobs
  and an igniter, stainless barrel lid with black end caps, bar handle and a thermometer, steel side shelves
  on brackets, tool bar. Kept parts: Lid + LidTrim (moving: lid hinges at the back, y +0.98, z 3.53),
  CleanGrate (cooking grate inside the firebox: the cleaning surface).
- GrillKettleA ~2.6 W x 2.5 D x 3.75 H (not in the old house; the usual second backyard grill): black enamel
  kettle bowl on three steel legs, two wheels on an axle at the back, ash pan, wire triangle rack, side handle,
  domed lid with wood handle and vent. Kept: Lid (black), LidTrim (steel brackets + vent), LidHandle (wood),
  CleanGrate (round cooking grate inside the bowl).
- Joins: every leg goes into a bracket/cap, chains hang on eyes and run into the grip sleeves, grips go into the
  seat clips, ribs run into the hub and the valance, lids sit on the firebox / bowl rim.
- Budgets: swing set <= 5,000 tris, the others <= 3,000. Collision: Default (swing set), Hull (umbrella, grills).
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
sys.path.insert(0, HERE)
from lib_common import Library, R, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_chairs import bar  # noqa: E402
from gen_bath import join_parts  # noqa: E402

PALETTE.update({
    "swing_blue": ("3F7DB8", 0.45, 0.3, "SmoothPlastic", 0),   # old swing set colour
    "canopy_teal": ("2E9C94", 0.9, 0.0, "SmoothPlastic", 0),   # old umbrella colour
})

CAT = "Yard"
UP = Vector((0, 0, 1))
TAU = math.tau


# ------------------------------------------------------------------ helpers
def rot_to(d):
    """Euler turning local +Z toward direction d."""
    return UP.rotation_difference(Vector(d).normalized()).to_euler()


def hull(a, role, pts, swatch, bev=0.03, seg=2, keep=False):
    """Convex hull of pts with chamfered edges."""
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.dissolve_limit(bm, angle_limit=R(1), verts=bm.verts[:], edges=bm.edges[:])
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.3]
    bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=seg, profile=0.5, affect="EDGES",
                    clamp_overlap=True)
    return a._finish(role, bm, swatch, keep=keep)


def strut(a, role, pts, w, h, swatch, hint=(0, 0, 1), keep=False):
    """Cheap square-section rod along a polyline (umbrella ribs, wire racks): 4 sides, capped."""
    P = [Vector(p) for p in pts]
    hint = Vector(hint)
    bm = bmesh.new()
    loops = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = t.cross(hint)
        if u.length < 1e-6:
            u = t.cross(Vector((1, 0, 0)))
        u.normalize()
        v = u.cross(t)
        loops.append([bm.verts.new(p + u * x + v * y) for x, y in
                      ((w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2), (w / 2, -h / 2))])
    for l1, l2 in zip(loops, loops[1:]):
        for k in range(4):
            bm.faces.new((l1[k], l1[(k + 1) % 4], l2[(k + 1) % 4], l2[k]))
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1][::-1])
    return a._finish(role, bm, swatch, keep=keep)


def ring_loop(bm, pts, plane_n, r, sides=3):
    """Closed wire loop through centreline pts (a chain link or an eye), polygonal section."""
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        t = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        m = t.cross(plane_n).normalized()
        rings.append([bm.verts.new(p + r * (math.cos(TAU * k / sides) * m + math.sin(TAU * k / sides) * plane_n))
                      for k in range(sides)])
    for i in range(n):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(sides):
            bm.faces.new((A[k], A[(k + 1) % sides], B[(k + 1) % sides], B[k]))


def torus(a, role, center, axis, R0, r, swatch, seg=12, sides=6, keep=False):
    """Ring (eye, band) around axis."""
    axis = Vector(axis).normalized()
    u = axis.cross(Vector((1, 0, 0)) if abs(axis.x) < 0.9 else Vector((0, 1, 0))).normalized()
    v = axis.cross(u)
    c = Vector(center)
    bm = bmesh.new()
    pts = [c + R0 * (math.cos(TAU * k / seg) * u + math.sin(TAU * k / seg) * v) for k in range(seg)]
    ring_loop(bm, pts, axis, r, sides)
    return a._finish(role, bm, swatch, keep=keep)


def periodic_loft(a, role, sections, swatch, keep=False, sharp=35):
    """Closed section loops (lists of 3D points, same count) lofted around a closed ring (canopy shells)."""
    bm = bmesh.new()
    rows = [[bm.verts.new(p) for p in sec] for sec in sections]
    N, M = len(rows), len(rows[0])
    for i in range(N):
        A, B = rows[i], rows[(i + 1) % N]
        for j in range(M):
            j2 = (j + 1) % M
            bm.faces.new((A[j], A[j2], B[j2], B[j]))
    return a._finish(role, bm, swatch, keep=keep, sharp=sharp)


def hollow_box(a, role, lo, hi, wall, swatch, bev=0.025):
    """Open-top box (firebox): floor + four walls, overlapping at the corners."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    a.rbox(role + "Floor", (x0, y0, z0), (x1, y1, z0 + wall), swatch, bev=bev)
    a.rbox(role + "F", (x0, y0, z0), (x1, y0 + wall, z1), swatch, bev=bev)
    a.rbox(role + "B", (x0, y1 - wall, z0), (x1, y1, z1), swatch, bev=bev)
    a.rbox(role + "L", (x0, y0, z0), (x0 + wall, y1, z1), swatch, bev=bev)
    a.rbox(role + "R", (x1 - wall, y0, z0), (x1, y1, z1), swatch, bev=bev)


def knob(a, role, p, n, r=0.12, depth=0.14, swatch="black"):
    """Control knob standing out along n from point p (skirted, grippy)."""
    prof = [(0, -0.02), (r * 1.2, -0.02), (r * 1.2, 0.03), (r * 0.95, depth - 0.02), (r * 0.8, depth), (0, depth)]
    a.lathe(role, prof, swatch, seg=8, loc=p, rot=rot_to(n))


# ------------------------------------------------------------------ swing set
def swing_set(lib, name="SwingSetA"):
    TOP, BR = 9.0, 0.24          # beam height and radius
    XA, XF, YF = 7.05, 7.5, 3.2  # leg apex x, foot x, foot y
    with lib.asset(name, CAT, collision="Default",
                   notes=("Two-swing A-frame swing set (old SwingSet_Frame + SwingSet_Swings). Swing1/Swing2 Chain + "
                          "Seat are kept separate so the swings can rock about the beam axis (y 0, z 9 before "
                          "centring). Chains are non-colliding.")) as a:
        # top beam with end caps
        a.tube("Beam", (-XA - 0.42, 0, TOP), (XA + 0.42, 0, TOP), BR, BR, "swing_blue", seg=14)
        for s in (-1, 1):
            a.lathe(f"BeamCap{s}", [(0, 0), (BR + 0.03, 0), (BR + 0.03, 0.08), (BR - 0.02, 0.14), (0, 0.14)], "black",
                    seg=12, loc=(s * (XA + 0.36), 0, TOP), rot=rot_to((s, 0, 0)))
        for s in (-1, 1):
            xa, xf = s * XA, s * XF
            apex = Vector((xa, 0, TOP))
            for sy in (-1, 1):
                foot = Vector((xf, sy * YF, 0))
                top = foot.lerp(apex, 8.55 / TOP)
                a.tube(f"Leg{s}{sy}", foot + Vector((0, 0, 0.04)), top, 0.2, 0.19, "swing_blue", seg=10)
                a.lathe(f"Foot{s}{sy}", [(0, 0), (0.28, 0), (0.25, 0.2), (0.21, 0.24), (0, 0.24)],
                        "black", seg=10, loc=(foot.x + s * 0.01, foot.y - sy * 0.04, 0))
            # A-bracket: wraps the beam, both legs go up into it
            pts = []
            for dx in (-0.3, 0.3):
                for y, z in ((-0.8, 7.8), (0.8, 7.8), (-0.4, 9.15), (0.4, 9.15), (-0.2, 9.36), (0.2, 9.36)):
                    pts.append((xa + s * 0.02 + dx, y, z))
            hull(a, f"Bracket{s}", pts, "black", bev=0.05, seg=1)
            for y, z in ((-0.42, 8.15), (0.42, 8.15), (0, 9.0)):  # bolt heads on the outer face
                a.lathe(f"Bolt{s}{y}{z}", [(0, -0.03), (0.08, -0.03), (0.08, 0.03), (0.05, 0.06), (0, 0.06)], "chrome",
                        seg=6, loc=(xa + s * 0.02 + s * 0.3, y, z), rot=rot_to((s, 0, 0)))
            # cross brace between the two legs at mid height
            zb = 4.5
            pb = Vector((xf, YF, 0)).lerp(apex, zb / TOP)
            a.tube(f"Brace{s}", (pb.x, -pb.y + 0.12, zb), (pb.x, pb.y - 0.12, zb), 0.12, 0.12, "swing_blue", seg=8)
            for sy in (-1, 1):  # brace clamps around the legs
                a.rbox(f"BraceClamp{s}{sy}", (pb.x - 0.24, sy * pb.y - 0.2, zb - 0.16),
                       (pb.x + 0.24, sy * pb.y + 0.2, zb + 0.16), "black", bev=0.05, seg=1)

        # swings
        for i, xs in enumerate((-3.0, 3.0)):
            n = i + 1
            chain_parts, seat_parts = [], []
            bm = bmesh.new()
            z_top, z_grip = 8.43, 5.45
            pitch, L, W, rr = 0.25, 0.3, 0.13, 0.026
            for d in (-0.8, 0.8):
                x = xs + d
                # interlocking links, alternating planes, each resting on the one above
                k = 0
                while True:
                    zc = z_top - L / 2 - k * pitch
                    if zc + L / 2 < z_grip - 0.02:
                        break
                    pn = Vector((0, 1, 0)) if k % 2 == 0 else Vector((1, 0, 0))
                    ax = Vector((1, 0, 0)) if k % 2 == 0 else Vector((0, 1, 0))
                    c = Vector((x, 0, zc))
                    cl = [c + ax * u + UP * v for u, v in ((0, L / 2), (W / 2, L / 2 - W * 0.42),
                                                            (W / 2, -L / 2 + W * 0.42), (0, -L / 2),
                                                            (-W / 2, -L / 2 + W * 0.42), (-W / 2, L / 2 - W * 0.42))]
                    ring_loop(bm, cl, pn, rr, 3)
                    k += 1
            chain_parts.append(a._finish(f"Swing{n}Chain", bm, "steel", keep=True, collide=False))
            for d in (-0.8, 0.8):
                x = xs + d
                # swivel hanger: band round the beam, shank, eye the top link hangs in
                chain_parts.append(a.lathe(f"Swing{n}Band{d}", [(BR - 0.01, -0.11), (BR + 0.07, -0.11),
                                                                 (BR + 0.08, -0.08), (BR + 0.08, 0.08),
                                                                 (BR + 0.07, 0.11), (BR - 0.01, 0.11)], "steel",
                                           seg=10, closed=True, loc=(x, 0, TOP), rot=rot_to((1, 0, 0)), keep=True))
                chain_parts.append(a.tube(f"Swing{n}Shank{d}", (x, 0, TOP - BR - 0.02), (x, 0, 8.5), 0.06, 0.05,
                                          "steel", seg=8, keep=True))
                chain_parts.append(torus(a, f"Swing{n}Eye{d}", (x, 0, 8.45), (0, 1, 0), 0.075, 0.028, "steel",
                                         seg=8, sides=4, keep=True))
            # belt seat: sagging rubber strap, clips at the ends, coated grip sleeves
            sag = lambda u: 2.1 + 0.42 * (abs(u) / 0.95) ** 2  # noqa: E731
            path = [(xs + u, 0, sag(u)) for u in [-0.98 + 1.96 * j / 8 for j in range(9)]]
            seat_parts.append(bar(a, f"Swing{n}Seat", path, (0.72, 0.09), "rubber", hint=(0, 0, 1), corner=0.035,
                                  cseg=2, cap=0.02, keep=True))
            for d in (-0.8, 0.8):
                x = xs + d
                zc = sag(abs(d))
                seat_parts.append(a.tube(f"Swing{n}Grip{d}", (x, 0, zc + 0.04), (x, 0, z_grip + 0.04), 0.075, 0.07,
                                         "rubber", seg=7, keep=True))
                chain_parts.append(a.rbox(f"Swing{n}Clip{d}", (x - 0.1, -0.4, zc - 0.07), (x + 0.1, 0.4, zc + 0.15),
                                          "steel", bev=0.03, seg=1, keep=True))
            join_parts(a, chain_parts)
            join_parts(a, seat_parts)


# ------------------------------------------------------------------ patio umbrella
def patio_umbrella(lib, name="PatioUmbrellaA"):
    RIM, RAD, APEX = 7.6, 4.4, 9.0
    NP, SUB = 8, 5               # panels, samples per panel
    PH = R(22.5)                 # rib phase: a panel faces straight front
    SAG = 0.2

    def ztop(r, f):
        """Canopy top surface: shallow cone with a slight crown, panels sag between ribs (f = panel fraction)."""
        q = r / RAD
        return RIM + (APEX - RIM) * (1 - q ** 1.2) - SAG * q ** 1.3 * math.sin(math.pi * f)

    with lib.asset(name, CAT, collision="Hull",
                   notes=("Market umbrella with a weighted base; stands on the ground through PatioTableA's centre "
                          "(the table slats hide the pole crossing). 9.55 tall: keep it out of the balcony zone.")) as a:
        # canopy: one closed shell (top surface, rolled rim, scalloped valance, underside)
        rs = [0.27, 1.1, 2.0, 2.9, 3.7, RAD]
        secs = []
        for k in range(NP * SUB):
            f = (k % SUB) / SUB
            th = PH + TAU * k / (NP * SUB)
            zr = ztop(RAD, f)
            drop = 0.2 + 0.2 * math.sin(math.pi * f) ** 0.8   # scallop: short at the ribs, long mid-panel
            rz = [(r, ztop(r, f)) for r in rs]
            rz += [(RAD + 0.04, zr - 0.03), (RAD + 0.04, zr - drop), (RAD - 0.01, zr - drop), (RAD - 0.01, zr - 0.08)]
            rz += [(r, ztop(r, f) - 0.06) for r in reversed(rs[:-1])]
            secs.append([Vector((r * math.cos(th), r * math.sin(th), z)) for r, z in rz])
        periodic_loft(a, "Canopy", secs, "canopy_teal", sharp=10)  # crisp crease along each rib
        # vent cap over the apex and the finial
        a.lathe("Vent", [(0.13, 9.22), (0.5, 9.17), (0.82, 9.03), (0.84, 8.98), (0.78, 8.99), (0.48, 9.11),
                         (0.13, 9.15)], "canopy_teal", seg=16, closed=True)
        a.lathe("Finial", [(0, 9.1), (0.15, 9.1), (0.15, 9.26), (0.11, 9.3), (0.14, 9.4), (0.12, 9.5), (0.05, 9.55),
                           (0, 9.56)], "paint_w", seg=12)
        # pole: lower + crank box + upper, top hub and sliding runner
        a.tube("PoleLow", (0, 0, 0.8), (0, 0, 5.1), 0.12, 0.12, "paint_w", seg=12)
        a.lathe("CrankBox", [(0, 5.0), (0.17, 5.0), (0.2, 5.06), (0.2, 5.6), (0.16, 5.66), (0, 5.66)], "plastic_g",
                seg=12)
        a.tube("Crank", (0, -0.15, 5.35), (0, -0.42, 5.35), 0.05, 0.05, "plastic_g", seg=8)
        a.rbox("CrankArm", (-0.04, -0.46, 5.0), (0.04, -0.38, 5.4), "plastic_g", bev=0.02)
        a.tube("CrankGrip", (0, -0.42, 5.05), (0, -0.62, 5.05), 0.06, 0.06, "black", seg=8, cap_round=0.6)
        a.tube("PoleUp", (0, 0, 5.6), (0, 0, 9.2), 0.105, 0.1, "paint_w", seg=12)
        a.lathe("Hub", [(0, 8.5), (0.2, 8.5), (0.28, 8.58), (0.28, 8.9), (0.22, 8.96), (0, 8.96)], "plastic_g", seg=12)
        a.lathe("Runner", [(0, 6.8), (0.17, 6.8), (0.23, 6.86), (0.23, 7.12), (0.17, 7.18), (0, 7.18)], "plastic_g",
                seg=12)
        a.tube("TiltCollar", (0, 0, 6.2), (0, 0, 6.34), 0.15, 0.15, "plastic_g", seg=12)
        # ribs under the canopy (hub -> valance) and stretchers (runner -> mid rib)
        for k in range(NP):
            th = PH + TAU * k / NP
            c, s = math.cos(th), math.sin(th)
            pts = [(r * c, r * s, ztop(r, 0) - 0.06 - 0.035) for r in (0.2, 1.6, 3.0, RAD)]
            pts[0] = (0.2 * c, 0.2 * s, 8.75)
            strut(a, f"Rib{k}", pts, 0.07, 0.06, "paint_w")
            rm = 2.1
            pm = Vector((rm * c, rm * s, ztop(rm, 0) - 0.12))
            strut(a, f"Stretcher{k}", [(0.18 * c, 0.18 * s, 7.0), pm], 0.05, 0.05, "paint_w")
        # weighted base with a socket sleeve and a thumb screw
        a.lathe("Base", [(0, 0), (1.0, 0), (1.04, 0.06), (0.98, 0.2), (0.72, 0.3), (0.34, 0.4), (0.24, 0.55),
                         (0.2, 0.95), (0, 0.95)], "blk_metal", seg=18)
        a.tube("Screw", (0, -0.18, 0.75), (0, -0.4, 0.75), 0.035, 0.035, "steel", seg=6)
        a.lathe("ScrewKnob", [(0, 0), (0.1, 0), (0.1, 0.06), (0, 0.08)], "black", seg=8, loc=(0, -0.38, 0.75),
                rot=rot_to((0, -1, 0)))


# ------------------------------------------------------------------ gas grill
def gas_grill(lib, name="GrillGasA"):
    with lib.asset(name, CAT, collision="Hull",
                   notes=("Gas cart grill (old Patio_Grill). Lid + LidTrim are kept so the lid can hinge open about "
                          "the back edge (y +0.98, z 3.53 before centring). CleanGrate = the cooking grate.")) as a:
        # cart: cabinet, legs, doors
        a.rbox("Cabinet", (-1.72, -0.82, 0.55), (1.72, 0.88, 2.82), "black", bev=0.04, seg=1)
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * 1.76, (0.88 if sy > 0 else -0.84)
                zb = 0.31 if sx < 0 else 0.1
                a.rbox(f"Leg{sx}{sy}", (x - 0.09, y - 0.09, zb), (x + 0.09, y + 0.09, 2.86), "blk_metal", bev=0.025)
                if sx > 0:
                    a.lathe(f"Foot{sy}", [(0, 0), (0.14, 0), (0.14, 0.06), (0.1, 0.13), (0, 0.13)], "rubber", seg=10,
                            loc=(x, y, 0))
        a.rbox("Shelf", (-1.72, -0.86, 0.5), (1.72, 0.9, 0.6), "blk_metal", bev=0.02)
        yd = -0.9
        for sx in (-1, 1):
            x0, x1 = (-1.6, -0.03) if sx < 0 else (0.03, 1.6)
            a.rbox(f"Door{sx}", (x0, yd, 0.72), (x1, -0.8, 2.66), "steel", bev=0.035, seg=1)
            hx = sx * 0.22
            a.tube(f"DoorBar{sx}", (hx, yd - 0.2, 1.15), (hx, yd - 0.2, 2.25), 0.045, 0.045, "chrome", seg=8)
            for z in (1.3, 2.1):
                a.tube(f"DoorPost{sx}{z}", (hx, yd + 0.02, z), (hx, yd - 0.21, z), 0.035, 0.035, "chrome", seg=6)
        # wheels on the left legs (axle along Y), hub caps out
        a.tube("Axle", (-1.76, -1.16, 0.32), (-1.76, 1.2, 0.32), 0.05, 0.05, "steel", seg=8)
        for sy in (-1, 1):
            y = sy * 1.05 + 0.02
            a.lathe(f"Wheel{sy}", [(0, -0.1), (0.29, -0.11), (0.325, -0.06), (0.325, 0.06), (0.29, 0.11),
                                   (0, 0.1)], "rubber", seg=12, loc=(-1.76, y, 0.325), rot=rot_to((0, 1, 0)))
            a.lathe(f"Hub{sy}", [(0, 0), (0.16, 0), (0.15, 0.06), (0.08, 0.09), (0, 0.09)], "plastic_g", seg=10,
                    loc=(-1.76, y + sy * 0.06, 0.325), rot=rot_to((0, sy, 0)))
        # firebox (hollow so the open lid shows the grate)
        hollow_box(a, "Firebox", (-1.74, -0.98, 2.78), (1.74, 0.98, 3.55), 0.1, "blk_metal")
        # slanted control panel with knobs and igniter
        pan = []
        for x in (-1.74, 1.74):
            pan += [(x, -0.94, 2.78), (x, -1.26, 2.8), (x, -1.08, 3.5), (x, -0.94, 3.52)]
        hull(a, "Panel", pan, "steel", bev=0.03, seg=1)
        n = Vector((0, -0.7, 0.18)).normalized()
        for i, x in enumerate((-1.05, -0.35, 0.35, 1.05)):
            knob(a, f"Knob{i}", (x, -1.165, 3.15), n)
        a.lathe("Igniter", [(0, -0.02), (0.08, -0.02), (0.08, 0.05), (0.05, 0.08), (0, 0.08)], "chrome", seg=8,
                loc=(1.45, -1.12, 3.3), rot=rot_to(n))
        a.rbox("Badge", (-0.35, -1.27, 2.86), (0.35, -1.2, 2.95), "chrome", bev=0.015)
        # side shelves on brackets, tool bar on the left one
        for s in (-1, 1):
            x0, x1 = sorted((s * 1.7, s * 3.22))
            a.rbox(f"SideShelf{s}", (x0, -0.86, 3.14), (x1, 0.86, 3.26), "steel", bev=0.035, seg=1)
            xe = s * 3.2
            a.rbox(f"ShelfLip{s}", (min(xe, xe - s * 0.08), -0.86, 3.04), (max(xe, xe - s * 0.08), 0.86, 3.26),
                   "steel", bev=0.025)
            for y in (-0.55, 0.55):
                strut(a, f"ShelfArm{s}{y}", [(s * 1.7, y, 2.55), (s * 2.65, y, 3.16)], 0.08, 0.08, "blk_metal",
                      hint=(0, 1, 0))
        a.tube("ToolBar", (-3.1, -0.93, 2.98), (-1.85, -0.93, 2.98), 0.035, 0.035, "chrome", seg=6)
        for x in (-2.95, -2.0):
            a.tube(f"ToolPost{x}", (x, -0.93, 2.98), (x, -0.76, 3.19), 0.03, 0.03, "chrome", seg=6)
        for x in (-2.7, -2.45, -2.2):   # S-hooks on the tool bar
            strut(a, f"Hook{x}", [(x, -0.93, 3.0), (x, -0.98, 2.92), (x, -0.95, 2.8), (x, -0.89, 2.84)], 0.025,
                  0.025, "chrome", hint=(1, 0, 0))

        # cooking grate (cleaning surface): frame + bars, joined into one part
        g = []
        for nm, lo, hi in (("F", (-1.66, -0.9, 3.3), (1.66, -0.82, 3.4)), ("B", (-1.66, 0.82, 3.3), (1.66, 0.9, 3.4)),
                           ("L", (-1.66, -0.9, 3.3), (-1.58, 0.9, 3.4)), ("R", (1.58, -0.9, 3.3), (1.66, 0.9, 3.4)),
                           ("M", (-0.04, -0.9, 3.3), (0.04, 0.9, 3.4))):
            strut(a, f"CleanGrate{nm}", [((lo[0] + hi[0]) / 2, lo[1], 3.35), ((lo[0] + hi[0]) / 2, hi[1], 3.35)] if nm in "LRM" else [(lo[0], (lo[1] + hi[1]) / 2, 3.35), (hi[0], (lo[1] + hi[1]) / 2, 3.35)], 0.08, 0.1, "blk_metal", keep=True)
            g.append(a.parts[-1])
        for i in range(16):
            x = -1.5 + i * 0.2
            if abs(x) < 0.06:
                continue
            strut(a, "tmp", [(x, -0.86, 3.375), (x, 0.86, 3.375)], 0.08, 0.09, "blk_metal", keep=True)
            g.append(a.parts[-1])
        g[0].name = f"{name}_CleanGrate"
        join_parts(a, g)
        g[0].name = g[0].data.name = f"{name}_CleanGrate"

        # lid: stainless barrel with black end caps, bar handle, thermometer
        A_, B_, ZB = 0.98, 0.86, 3.53
        arc = [(A_ * math.cos(math.pi - math.pi * k / 10), ZB + B_ * math.sin(math.pi * k / 10)) for k in range(11)]
        lid, trim = [], []
        lid.append(hull(a, "Lid", [(x, y, z) for x in (-1.62, 1.62) for y, z in arc], "steel", bev=0.04, seg=1, keep=True))
        for s in (-1, 1):
            x0, x1 = sorted((s * 1.58, s * 1.76))
            trim.append(hull(a, f"LidCap{s}", [(x, y * 1.03, ZB + (z - ZB) * 1.035) for x in (x0, x1) for y, z in arc],
                             "black", bev=0.04, seg=1, keep=True))
        zh = 4.0
        th = math.asin((zh - ZB) / B_)
        yl = -A_ * math.cos(th)
        lid.append(a.tube("LidBar", (-1.25, yl - 0.5, zh), (1.25, yl - 0.5, zh), 0.06, 0.06, "steel", seg=12,
                          cap_round=0.8, keep=True))
        for x in (-1.05, 1.05):
            trim.append(strut(a, f"LidPost{x}", [(x, yl + 0.08, zh - 0.05), (x, yl - 0.25, zh - 0.02), (x, yl - 0.5, zh)],
                              0.09, 0.1, "black", keep=True))
        tg = math.asin((4.2 - ZB) / B_)
        pg = Vector((0, -A_ * math.cos(tg), 4.2))
        ng = Vector((0, -math.cos(tg) / A_, math.sin(tg) / B_)).normalized()
        lid.append(a.lathe("LidGauge", [(0, -0.03), (0.17, -0.03), (0.17, 0.03), (0.14, 0.05), (0, 0.05)], "steel",
                           seg=10, loc=pg, rot=rot_to(ng), keep=True))
        trim.append(a.lathe("LidDial", [(0, 0), (0.13, 0), (0, 0.055)], "black", seg=10, loc=pg, rot=rot_to(ng),
                            keep=True))
        join_parts(a, lid)
        join_parts(a, trim)
        trim[0].name = trim[0].data.name = f"{name}_LidTrim"


# ------------------------------------------------------------------ kettle grill
def kettle_grill(lib, name="GrillKettleA"):
    RIM = 2.62
    with lib.asset(name, CAT, collision="Hull",
                   notes=("Charcoal kettle grill. Lid / LidTrim / LidHandle are the lift-off lid (kept together "
                          "logically). CleanGrate = round cooking grate inside the bowl.")) as a:
        # bowl: hollow (outside up to a rolled rim, inside back down)
        a.lathe("Bowl", smooth_profile([(0, 1.66), (0.42, 1.7), (0.75, 1.86), (0.95, 2.12), (1.03, 2.42),
                                        (1.05, RIM - 0.02), (1.06, RIM + 0.02)], 2)
                + [(1.02, RIM + 0.04), (0.99, RIM)]
                + [(0.98, RIM - 0.04), (0.95, 2.3), (0.8, 2.02), (0.45, 1.83), (0, 1.78)],
                "black", seg=20)
        # cooking grate: rim ring + parallel bars (one part)
        g = [torus(a, "CleanGrate", (0, 0, 2.42), (0, 0, 1), 0.955, 0.03, "steel", seg=20, sides=4)]
        for i in range(9):
            y = -0.8 + i * 0.2
            hw = math.sqrt(max(0.955 ** 2 - y * y, 0.01))
            g.append(a.tube(f"CleanGrateBar{i}", (-hw - 0.01, y, 2.43), (hw + 0.01, y, 2.43), 0.022, 0.022, "steel",
                            seg=4, keep=True))
        join_parts(a, g)
        # side handle (+X) with a bracket into the bowl
        a.rbox("HandleMount", (0.95, -0.1, 2.33), (1.15, 0.1, 2.47), "steel", bev=0.02)
        a.rbox("SideHandle", (1.1, -0.42, 2.32), (1.24, 0.42, 2.48), "black", bev=0.05, seg=2)
        # vent on the bowl bottom
        a.lathe("BowlVent", [(0, 1.6), (0.34, 1.6), (0.36, 1.64), (0.3, 1.72), (0, 1.72)], "steel_dk", seg=12)
        # legs: front leg (-Y) to a foot cap, back legs to the axle
        legs = {"F": R(-90), "L": R(150), "Rt": R(30)}
        feet = {}
        for nm, ang in legs.items():
            c, s = math.cos(ang), math.sin(ang)
            top = Vector((0.62 * c, 0.62 * s, 1.92))
            zf = 0.06 if nm == "F" else 0.3
            foot = Vector((1.12 * c, 1.12 * s, zf))
            feet[nm] = foot
            a.tube(f"Leg{nm}", foot, top, 0.07, 0.065, "steel", seg=8)
            a.lathe(f"Socket{nm}", [(0, -0.12), (0.12, -0.12), (0.13, 0.08), (0.1, 0.14), (0, 0.14)], "black", seg=8,
                    loc=top, rot=rot_to(top - foot))
        a.lathe("FootCap", [(0, 0), (0.11, 0), (0.11, 0.08), (0.08, 0.14), (0, 0.14)], "black", seg=8,
                loc=(feet["F"].x, feet["F"].y, 0))
        yA = feet["L"].y
        a.tube("Axle", (feet["L"].x - 0.24, yA, 0.3), (feet["Rt"].x + 0.24, yA, 0.3), 0.04, 0.04, "steel", seg=8)
        for s in (-1, 1):
            x = s * (abs(feet["L"].x) + 0.17)
            a.lathe(f"Wheel{s}", [(0, -0.07), (0.28, -0.075), (0.305, -0.04), (0.305, 0.04),
                                  (0.28, 0.075), (0, 0.07)], "rubber", seg=12, loc=(x, yA, 0.302),
                    rot=rot_to((1, 0, 0)))
            a.lathe(f"WheelHub{s}", [(0, 0), (0.13, 0), (0.12, 0.05), (0, 0.07)], "plastic_g", seg=10,
                    loc=(x + s * 0.05, yA, 0.302), rot=rot_to((s, 0, 0)))
        # wire triangle rack between the legs, ash pan under the bowl
        zr = 0.95
        rp = []
        for nm in ("F", "L", "Rt"):
            ft = feet[nm]
            ang = legs[nm]
            top = Vector((0.62 * math.cos(ang), 0.62 * math.sin(ang), 1.92))
            t = (zr - ft.z) / (top.z - ft.z)
            rp.append(ft.lerp(top, t))
        for i in range(3):
            p, q = rp[i], rp[(i + 1) % 3]
            d = (q - p).normalized() * 0.04
            a.tube(f"Rack{i}", p - d, q + d, 0.03, 0.03, "steel", seg=6)
        cen = (rp[0] + rp[1] + rp[2]) / 3
        for i in range(3):
            a.tube(f"RackSpoke{i}", cen, rp[i], 0.022, 0.022, "steel", seg=4)
        a.lathe("AshPan", [(0, 1.32), (0.5, 1.34), (0.56, 1.5), (0.58, 1.54), (0.52, 1.54), (0.47, 1.42), (0, 1.4)],
                "steel", seg=14)
        a.tube("AshStem", (0, 0, 1.5), (0, 0, 1.68), 0.05, 0.05, "steel", seg=6)
        a.tube("PanStem", (cen.x, cen.y, zr), (0, 0, 1.34), 0.03, 0.03, "steel", seg=6)
        # lid: dome (hollow underside) + wood handle on steel brackets + top vent
        lid = [a.lathe("Lid", smooth_profile([(0, 3.5), (0.5, 3.44), (0.86, 3.2), (1.03, 2.86), (1.075, RIM + 0.06)], 2)
                       + [(1.075, RIM + 0.02), (1.03, RIM + 0.02)]
                       + [(1.02, RIM + 0.08), (0.84, 3.14), (0.48, 3.38), (0, 3.44)],
                       "black", seg=20, keep=True)]
        trim = [a.lathe("LidVent", [(0, 3.49), (0.24, 3.47), (0.25, 3.5), (0.2, 3.54), (0, 3.55)], "steel", seg=12,
                        loc=(0, 0.45, -0.05), keep=True)]
        for x in (-0.38, 0.38):
            trim.append(bar(a, f"LidBracket{x}", [(x, 0, 3.4), (x, 0, 3.58), (x * 0.86, 0, 3.66)], (0.08, 0.16),
                            "steel", hint=(0, 1, 0), corner=0.02, cseg=1, cap=0.01, keep=True))
        hd = a.tube("LidHandle", (-0.52, 0, 3.67), (0.52, 0, 3.67), 0.075, 0.075, "wood_dk", seg=8, cap_round=0.7,
                    keep=True)
        join_parts(a, lid)
        join_parts(a, trim)
        trim[0].name = trim[0].data.name = f"{name}_LidTrim"
        _ = hd


if __name__ == "__main__":
    lib = Library("gen_play_patio")
    swing_set(lib)
    patio_umbrella(lib)
    gas_grill(lib)
    kettle_grill(lib)
    lib.finish()
