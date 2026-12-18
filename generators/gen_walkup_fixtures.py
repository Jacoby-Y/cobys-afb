"""Apt 3F walk-up fixtures (ASSET_LIB.md section 15): radiators, window AC, chute hopper, hall and flat lights,
smoke detector, floor sign, coat hooks, intercom, shoe rack.

Scale: 1 ft = 1.5 studs (Apt 3F, same as the cinema and Big Boy HQ). Front = -Y, 1 unit = 1 stud. Pivot bottom
centre, wall items pivot "wall" (centre of the back face; back face on y = 0, the item stands out toward -Y).
Apt 3F: floor z = 0, ceiling 13.5, window sill 3.75. Everything old and renter-grade: silver-painted cast iron,
beige plastic, faded paint, no stainless designer pieces.

Brief
- RadiatorCastIronA/B/C (4.2 / 4.5 / 4.8 long x 3.0 x 1.05): column cast-iron radiator in aluminium paint. Sections
  are the read: each section = three round columns between a rounded top and bottom hub block, a dark gap between
  sections, hidden header rods through the hubs tie them together. Short feet under the end sections, a steam vent
  on the left end, an angle valve with a wheel and a pipe into the floor (escutcheon) on the right end. <= 2,500.
- WindowACUnitA (2.4 x 1.4 x 1.73 unit): beige plastic front with angled louvres and a control panel (2 knobs),
  painted metal cabinet with side vents behind. Separate accordion side panels (WindowACUnitA_SidePanelL / R,
  1.4 wide each) on the sash line. <= 4,000.
- TrashChuteHopperA (wall): stainless panel 1.95 x 5.25 from the floor, steel surround frame, tilt-out hopper door
  (separate, hinged at its bottom) with a pull handle, door bottom 3.0 up; red label plate below it.
- CeilingLightCaged (hallway jelly-jar: round base, glowing glass globe, wire cage), CeilingLightFlushA (frosted
  dome flush mount with a brass finial). Ceiling convention copied from gen_lighting: bottom-centre pivot, the top
  is the ceiling contact, place at pivot y = ceiling - height (notes give the height). Light 0.3.
- SmokeDetectorA: round white ceiling detector, 0.7 dia, vent ring, test button, LED.
- FloorSign3 (wall): cream enamel plate with a navy border and a raised navy 3, 4 screws.
- CoatHooksJacket (wall): oak rail, 3 cast-iron hooks, an olive work jacket hung by its collar (lofted cloth with
  drape folds, sleeves, placket, pocket flaps) and a canvas tote hung by its handles. <= 2,500.
- IntercomHandsetA (wall): beige box with a speaker grille, 3 buttons, a handset in a side cradle, coiled cord.
- ShoeRack2Tier (3.3 x 1.5 deep, ~2.4 tall with the boots): black tube frame, two slatted shelves. Shoes are lofted
  along the foot from profile tables (plan outline with a medial/lateral split, sole with toe spring, upper top line),
  left and right mirrored, each pair a little askew. Navy canvas sneakers (cream vulcanised midsole, toe cap, dark
  outsole line, tongue, criss-cross laces, real collar opening with insole), maroon ballet flats (bound top line,
  thin sole), brown work boots (lug sole with heel block, welt, cap toe, laces up the shaft, pull loop), grey pool
  slides with a black strap. ~1,000-1,300 tris a shoe.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "wf_radiator_silver": ("B9BCBC", 0.45, 0.55, "SmoothPlastic", 0),   # aluminium radiator paint
    "wf_gap_dk": ("2B2C2E", 0.7, 0.0, "SmoothPlastic", 0),             # shadowy hidden headers / recesses
    "wf_ac_beige": ("DCD3BE", 0.5, 0.0, "SmoothPlastic", 0),           # yellowed AC front plastic
    "wf_ac_cabinet": ("A8A396", 0.5, 0.3, "SmoothPlastic", 0),         # painted AC metal cabinet
    "wf_ac_knob": ("8C8576", 0.5, 0.0, "SmoothPlastic", 0),
    "wf_label_red": ("A3352C", 0.45, 0.0, "SmoothPlastic", 0),          # chute enamel label plate
    "wf_cage_grey": ("55585C", 0.5, 0.6, "SmoothPlastic", 0),           # caged light base + wire cage
    "wf_enamel_cream": ("EDE6D2", 0.3, 0.0, "SmoothPlastic", 0),        # floor sign plate
    "wf_enamel_navy": ("1F2E4A", 0.3, 0.0, "SmoothPlastic", 0),         # floor sign numeral + border
    "wf_iron": ("2A2A2C", 0.55, 0.6, "SmoothPlastic", 0),               # cast-iron hooks
    "wf_jacket": ("56603F", 0.92, 0.0, "SmoothPlastic", 0),             # olive work jacket
    "wf_jacket_dk": ("3D452D", 0.92, 0.0, "SmoothPlastic", 0),          # placket, pocket flaps, cuffs
    "wf_canvas": ("D6C9AB", 0.92, 0.0, "SmoothPlastic", 0),             # tote bag
    "wf_canvas_dk": ("2F3A4F", 0.9, 0.0, "SmoothPlastic", 0),           # tote handles (navy webbing)
    "wf_intercom": ("D9CDB0", 0.45, 0.0, "SmoothPlastic", 0),           # yellowed beige intercom plastic
    "wf_sneaker": ("3F4C69", 0.8, 0.0, "SmoothPlastic", 0),             # faded navy canvas sneaker upper
    "wf_boot": ("6B4A30", 0.6, 0.0, "SmoothPlastic", 0),                # brown leather boots
    "wf_flat_red": ("8E3434", 0.6, 0.0, "SmoothPlastic", 0),            # faded maroon flats
    "wf_sole_cream": ("E3DCC8", 0.7, 0.0, "SmoothPlastic", 0),          # aged vulcanised sneaker rubber, laces
    "wf_outsole": ("2B2E36", 0.8, 0.0, "SmoothPlastic", 0),             # sneaker outsole line, heel stripe
    "wf_insole_grey": ("6A6763", 0.9, 0.0, "SmoothPlastic", 0),         # worn sneaker insole
    "wf_boot_welt": ("3A281B", 0.6, 0.0, "SmoothPlastic", 0),           # boot welt
    "wf_boot_dk": ("54392A", 0.55, 0.0, "SmoothPlastic", 0),            # boot cap toe + pull loop
    "wf_led_red": ("E0402F", 0.3, 0.0, "Neon", 0),
})


# ------------------------------------------------------------------ local geometry helpers (copied from gen_bath,
# kept local so this family builds while other generators are being edited)
def RR(hx, hy, r, z, cx=0.0, cy=0.0):
    return (hx, hy, r, z, cx, cy)


def loop_pts(s, k):
    hx, hy, r, z, cx, cy = s
    r = max(0.0, min(r, hx, hy))
    pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ccx, ccy = sx * (hx - r), sy * (hy - r)
        for m in range(k):
            a = R(a0) + (math.pi / 2) * (m + 0.5) / k
            pts.append((cx + ccx + r * math.cos(a), cy + ccy + r * math.sin(a), z))
    return pts


def aim(p, d, spin=0.0):
    q = Vector((0, 0, 1)).rotation_difference(Vector(d).normalized())
    return Matrix.Translation(Vector(p)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, "Z")


def loops_solid(a, role, loops, swatch, keep=False, sharp=35):
    """Closed solid through point loops (same count each), both ends capped, normals recalculated."""
    bm = bmesh.new()
    vs = [[bm.verts.new(Vector(p)) for p in lp] for lp in loops]
    n = len(vs[0])
    for j in range(len(vs) - 1):
        A, B = vs[j], vs[j + 1]
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((A[i], A[i2], B[i2], B[i]))
    bm.faces.new(list(reversed(vs[0])))
    bm.faces.new(vs[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    return a._finish(role, bm, swatch, keep=keep, recalc=True, sharp=sharp)


def rr_solid(a, role, secs, swatch, k=3, M=None, keep=False, sharp=35):
    """Rounded-rect sections lofted into a capped solid, placed by M."""
    M = M or Matrix.Identity(4)
    return loops_solid(a, role, [[M @ Vector(p) for p in loop_pts(s, k)] for s in secs], swatch, keep, sharp)


def plate(a, role, x0, x1, z0, z1, y_back, t, r, swatch, ch=0.012, k=3, keep=False):
    """Wall plate with rounded corners: back on y_back, t thick toward -Y, front edges chamfered."""
    hx, hz = (x1 - x0) / 2, (z1 - z0) / 2
    M = aim(((x0 + x1) / 2, y_back, (z0 + z1) / 2), (0, -1, 0))   # local x -> x, y -> z, z -> -y
    secs = [RR(hx, hz, r, 0.0), RR(hx, hz, r, t - ch), RR(hx - ch, hz - ch, max(r - ch, 0.0), t)]
    return rr_solid(a, role, secs, swatch, k=k, M=M, keep=keep)


def path_tube(a, role, path, radii, swatch, seg=8, keep=False, sharp=60, flat=1.0):
    """Tube along a polyline with a radius per point (flat < 1 squashes the section along the side vector)."""
    path = [Vector(p) for p in path]
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * len(path)
    tans = [(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized() for i in range(len(path))]
    up = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((0, 1, 0))
    nrm = tans[0].cross(up).normalized()
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(path):
        nrm = (nrm - tans[i] * nrm.dot(tans[i])).normalized()
        bi = tans[i].cross(nrm)
        r = radii[i]
        rings.append([bm.verts.new(p + r * (math.cos(math.tau * k / seg) * nrm * flat +
                                             math.sin(math.tau * k / seg) * bi)) for k in range(seg)])
    for j in range(len(rings) - 1):
        A, B = rings[j], rings[j + 1]
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((A[k], A[k2], B[k2], B[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return a._finish(role, bm, swatch, keep=keep, recalc=True, sharp=sharp)


def bend_path(pts, bend, nb=4):
    """Polyline with corners rounded at radius ~bend (quadratic arcs)."""
    pts = [Vector(p) for p in pts]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        d0, d1 = (p1 - p0).normalized(), (p2 - p1).normalized()
        th = math.acos(max(-1.0, min(1.0, d0.dot(d1))))
        if th < 1e-4:
            out.append(p1)
            continue
        t = min(bend * math.tan(th / 2), (p1 - p0).length * 0.49, (p2 - p1).length * 0.49)
        A, B = p1 - d0 * t, p1 + d1 * t
        for j in range(nb + 1):
            u = j / nb
            out.append((1 - u) ** 2 * A + 2 * (1 - u) * u * p1 + u * u * B)
    out.append(pts[-1])
    return out


def flat2d(a, role, pts, y0, y1, swatch, keep=False):
    """Prism from an outline [(x, z)] in the wall plane, from y0 out to y1 (front = more negative y)."""
    if sum(x0 * z1 - x1 * z0 for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1])) < 0:
        pts = pts[::-1]
    bm = bmesh.new()
    b = [bm.verts.new((x, y0, z)) for x, z in pts]
    f = [bm.verts.new((x, y1, z)) for x, z in pts]
    n = len(pts)
    for i in range(n):
        i2 = (i + 1) % n
        bm.faces.new((b[i], b[i2], f[i2], f[i]))
    bm.faces.new(list(reversed(b)))
    bm.faces.new(f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return a._finish(role, bm, swatch, keep=keep, recalc=False, sharp=30)


def arc2d(cx, cz, r0, r1, a0, a1, n=16):
    outer = [(cx + r1 * math.cos(R(a0 + (a1 - a0) * i / n)), cz + r1 * math.sin(R(a0 + (a1 - a0) * i / n)))
             for i in range(n + 1)]
    inner = [(cx + r0 * math.cos(R(a1 - (a1 - a0) * i / n)), cz + r0 * math.sin(R(a1 - (a1 - a0) * i / n)))
             for i in range(n + 1)]
    return outer + inner


def prism_xy(a, role, pts, z0, z1, swatch, keep=False):
    """Prism from an outline [(x, y)] in plan, from z0 up to z1."""
    bm = bmesh.new()
    b = [bm.verts.new((x, y, z0)) for x, y in pts]
    t = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        i2 = (i + 1) % n
        bm.faces.new((b[i], b[i2], t[i2], t[i]))
    bm.faces.new(list(reversed(b)))
    bm.faces.new(t)
    return a._finish(role, bm, swatch, keep=keep, recalc=True, sharp=30)


def no_collide(a, *roles):
    for ob in a.parts:
        if not roles or any(ob.name.endswith("_" + r) for r in roles):
            ob["collide"] = False


def join_parts(a, obs):
    gone = {id(o) for o in obs[1:]}
    a.parts = [p for p in a.parts if id(p) not in gone]
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs):
        bpy.ops.object.join()


def size_of(a):
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    return lo, hi


SCALE = "1.5 studs/ft (Apt 3F)."


# ------------------------------------------------------------------ RadiatorCastIron
def slab_x(a, role, outline, x0, x1, ch, swatch):
    """Plate in the YZ plane from x0 to x1, ends chamfered by ch: outline(e) -> [(y, z)] inset by e."""
    bm = bmesh.new()
    loops = [[bm.verts.new((x, y, z)) for y, z in outline(e)]
             for x, e in ((x0, ch), (x0 + ch, 0.0), (x1 - ch, 0.0), (x1, ch))]
    n = len(loops[0])
    for j in range(3):
        A, B = loops[j], loops[j + 1]
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((A[i], A[i2], B[i2], B[i]))
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    return a._finish(role, bm, swatch, recalc=True, sharp=40)


def radiator(lib, name, L):
    with lib.asset(name, category="Fixtures", collision="Box") as a:
        H, D = 3.0, 1.05
        valve_w = 0.4                       # valve + pipe beyond the last section (+X end)
        vent_w = 0.1                        # steam vent beyond the first section (-X end)
        x0, x1 = -L / 2 + vent_w, L / 2 - valve_w
        n = max(4, round((x1 - x0) / 0.38))
        pitch = (x1 - x0) / n
        sw = pitch - 0.07                   # section width, 0.07 dark gap between sections
        silver = "wf_radiator_silver"
        zb0, zb1 = 0.3, 0.66                # bottom hub block
        zt0, zt1 = H - 0.4, H               # top hub block
        hy, rt = D / 2, 0.2

        def top_outline(e):
            y0, y1, z0, z1 = -hy + e, hy - e, zt0, zt1 - e
            pts = [(y0, z0), (y1, z0)]
            pts += [(y1 - rt + rt * math.cos(R(t)), z1 - rt + rt * math.sin(R(t))) for t in (0, 45, 90)]
            pts += [(y0 + rt + rt * math.cos(R(t)), z1 - rt + rt * math.sin(R(t))) for t in (90, 135, 180)]
            return pts

        for i in range(n):
            cx = x0 + pitch * (i + 0.5)
            hx = sw / 2
            slab_x(a, f"Top{i}", top_outline, cx - hx, cx + hx, 0.06, silver)
            a.rbox(f"Bot{i}", (cx - hx, -hy + 0.04, zb0), (cx + hx, hy - 0.04, zb1), silver, bev=0.06, seg=1)
            for j, y in enumerate((-0.35, 0.0, 0.35)):
                path_tube(a, f"Col{i}_{j}", [(cx, y, zb1 - 0.06), (cx, y, zt0 + 0.06)], hx * 0.9, silver, seg=5,
                          sharp=80)
        # header rods through every hub (seen through the gaps as the joint between sections)
        for k, z in enumerate(((zb0 + zb1) / 2, (zt0 + zt1) / 2 - 0.04)):
            path_tube(a, f"Header{k}", [(x0 + 0.05, 0, z), (x1 - 0.05, 0, z)], 0.14, "wf_gap_dk", seg=6)
        # feet under the end sections
        for i in (0, n - 1):
            cx = x0 + pitch * (i + 0.5)
            for y in (-0.35, 0.35):
                a.rbox(f"Foot{i}{y:+.1f}", (cx - sw / 2 + 0.03, y - 0.1, 0.0), (cx + sw / 2 - 0.03, y + 0.1, zb0 + 0.05),
                       silver, bev=0.03, taper=(1.12, 1.2))
        # steam vent (left end, upper): short nipple + bullet vent
        vz = H - 0.75
        path_tube(a, "VentNipple", [(x0 + 0.05, 0, vz), (x0 - 0.05, 0, vz)], 0.045, "steel_dk", seg=6)
        a.lathe("Vent", [(0, -0.12), (0.06, -0.11), (0.075, -0.05), (0.075, 0.12), (0.05, 0.2), (0, 0.22)],
                "chrome", seg=8, loc=(x0 - vent_w + 0.075, 0, vz - 0.05))
        # supply valve + pipe into the floor (right end, low)
        vx = x1 + 0.23
        zp = (zb0 + zb1) / 2
        path_tube(a, "Spud", [(x1 - 0.1, 0, zp), (vx - 0.06, 0, zp)], 0.075, "brass", seg=8)
        a.lathe("ValveBody", [(0, zp - 0.12), (0.1, zp - 0.12), (0.13, zp - 0.04), (0.13, zp + 0.08), (0.08, zp + 0.14),
                              (0.06, zp + 0.3), (0, zp + 0.3)], "brass", seg=10, loc=(vx, 0, 0))
        path_tube(a, "Stem", [(vx, 0, zp + 0.28), (vx, 0, zp + 0.42)], 0.022, "steel_dk", seg=5)
        # wheel handle: ring + 3 spokes
        wr, wz = 0.15, zp + 0.42
        a.lathe("Wheel", [(wr - 0.025, wz - 0.022), (wr + 0.025, wz - 0.022), (wr + 0.025, wz + 0.022),
                          (wr - 0.025, wz + 0.022)], "black", seg=12, loc=(vx, 0, 0), closed=True)
        for s in range(3):
            ang = s * math.tau / 3 + 0.4
            path_tube(a, f"Spoke{s}", [(vx, 0, wz), (vx + (wr - 0.01) * math.cos(ang), (wr - 0.01) * math.sin(ang), wz)],
                      0.02, "black", seg=4)
        path_tube(a, "Pipe", [(vx, 0, zp - 0.1), (vx, 0, 0.01)], 0.085, silver, seg=8, sharp=80)
        a.lathe("Escutcheon", [(0, 0), (0.17, 0), (0.17, 0.02), (0.1, 0.05), (0, 0.05)], "steel_dk", seg=10,
                loc=(vx, 0, 0))
        no_collide(a, "Vent", "VentNipple", "Wheel", "Stem")
        lo, hi = size_of(a)
        a.rec["notes"] = (f"Column cast-iron radiator, {n} sections, aluminium paint, {hi.x - lo.x:.2f} long x "
                          f"{hi.z - lo.z:.2f} x {hi.y - lo.y:.2f} deep. Stand it on the floor against the wall, back "
                          f"(+Y) ~0.2 off the wall. Valve and floor pipe at the +X end, steam vent at -X. {SCALE}")


# ------------------------------------------------------------------ WindowACUnitA
def accordion(a, role, xa, xb, ys, z0, z1, swatch, folds=10, amp=0.06, t=0.02):
    """Pleated panel from x = xa to xb on the sash line y = ys (folds run vertically)."""
    n = folds * 2
    pts_f, pts_b = [], []
    for i in range(n + 1):
        x = xa + (xb - xa) * i / n
        y = ys + (amp if i % 2 else -amp) * 0.5
        pts_f.append((x, y - t / 2))
        pts_b.append((x, y + t / 2))
    outline = pts_f + pts_b[::-1]
    return prism_xy(a, role, outline, z0, z1, swatch, keep=True)


def window_ac(lib, name="WindowACUnitA"):
    with lib.asset(name, category="Fixtures", collision="Box") as a:
        W, H, D = 2.4, 1.4, 1.73
        yf, yb = -D / 2, D / 2
        ys = yf + D / 3                       # sash / sill line: front third inside the room
        hw = W / 2
        # metal cabinet (sleeve) behind the front
        a.rbox("Cabinet", (-hw + 0.02, yf + 0.18, 0.0), (hw - 0.02, yb, H - 0.02), "wf_ac_cabinet", bev=0.04, seg=2)
        # outside half: side louvre vents on the cabinet, back coil grille
        for s in (-1, 1):
            for k in range(5):
                z = 0.42 + k * 0.17
                xa, xb = sorted((s * (hw - 0.02 - 0.03), s * (hw - 0.02 + 0.025)))
                a.rbox(f"SideVent{s}{k}", (xa, ys + 0.3, z), (xb, yb - 0.15, z + 0.07), "wf_gap_dk", bev=0.012)
        a.rbox("BackGrille", (-hw + 0.15, yb - 0.02, 0.15), (hw - 0.15, yb + 0.015, H - 0.2), "wf_gap_dk", bev=0.01)
        for k in range(11):
            z = 0.2 + k * 0.095
            a.rbox(f"Fin{k}", (-hw + 0.15, yb - 0.01, z), (hw - 0.15, yb + 0.03, z + 0.03), "wf_ac_cabinet", bev=0.008)
        # beige front fascia: bezel frame round a grille opening (left) and a control panel (right)
        fy0, fy1 = yf, yf + 0.24
        gx0, gx1, gz0, gz1 = -hw + 0.12, 0.36, 0.14, H - 0.14
        bez = "wf_ac_beige"
        a.rbox("BezelL", (-hw, fy0, 0.0), (gx0, fy1, H), bez, bev=0.05, seg=2)
        a.rbox("BezelR", (gx1, fy0, 0.0), (hw, fy1, H), bez, bev=0.05, seg=2)
        a.rbox("BezelT", (gx0 - 0.03, fy0, gz1), (gx1 + 0.03, fy1, H), bez, bev=0.04, seg=2)
        a.rbox("BezelB", (gx0 - 0.03, fy0, 0.0), (gx1 + 0.03, fy1, gz0), bez, bev=0.04, seg=2)
        a.rbox("GrilleBack", (gx0 - 0.01, fy0 + 0.12, gz0 - 0.01), (gx1 + 0.01, fy1 + 0.02, gz1 + 0.01), "wf_gap_dk")
        # angled horizontal louvres + one vertical divider
        nl = 9
        step = (gz1 - gz0) / nl
        for k in range(nl):
            z = gz0 + step * (k + 0.5)
            a.rbox(f"Louvre{k}", (gx0 - 0.01, fy0 + 0.06, z - 0.018), (gx1 + 0.01, fy0 + 0.18, z + 0.018), bez,
                   bev=0.012, rot=(R(-28), 0, 0))
        a.rbox("Divider", ((gx0 + gx1) / 2 - 0.025, fy0 + 0.05, gz0), ((gx0 + gx1) / 2 + 0.025, fy0 + 0.17, gz1), bez,
               bev=0.012)
        # control panel: recessed darker plate, two knobs with pointer ridges, nameplate strip
        cx = (gx1 + hw) / 2
        a.rbox("CtrlPanel", (gx1 + 0.08, fy0 - 0.015, 0.5), (hw - 0.08, fy0 + 0.02, H - 0.14), "wf_ac_knob", bev=0.02)
        for k, z in enumerate((1.02, 0.72)):
            a.lathe(f"Knob{k}", [(0, 0), (0.11, 0), (0.115, 0.03), (0.1, 0.09), (0, 0.1)], bez, seg=14,
                    loc=(cx, fy0 - 0.005, z), rot=(R(90), 0, 0))
            a.rbox(f"KnobRidge{k}", (cx - 0.018, fy0 - 0.11, z - 0.08), (cx + 0.018, fy0 - 0.06, z + 0.08), bez,
                   bev=0.012, rot=(0, R(30 - 50 * k), 0))
        a.rbox("Nameplate", (gx1 + 0.12, fy0 - 0.01, 0.2), (hw - 0.12, fy0 + 0.02, 0.32), "steel", bev=0.01)
        # bottom-front drip lip / feet strip
        a.rbox("Lip", (-hw + 0.04, fy0 + 0.1, -0.0), (hw - 0.04, ys + 0.1, 0.06), "wf_ac_cabinet", bev=0.02)
        # accordion side panels (separate, hideable) with top and bottom rails, on the sash line
        for s, tag in ((-1, "L"), (1, "R")):
            xa, xb = sorted((s * (hw - 0.04), s * (hw + 1.4)))
            pan = accordion(a, f"SidePanel{tag}", xa, xb, ys, 0.05, H - 0.07, bez)
            rt = a.rbox(f"SidePanel{tag}RailT", (xa, ys - 0.06, H - 0.12), (xb, ys + 0.06, H - 0.02), bez, bev=0.02,
                        keep=True)
            rb = a.rbox(f"SidePanel{tag}RailB", (xa, ys - 0.06, 0.0), (xb, ys + 0.06, 0.1), bez, bev=0.02, keep=True)
            post = a.rbox(f"SidePanel{tag}Post", (xb - 0.06 if s > 0 else xa, ys - 0.07, 0.0),
                          (xb if s > 0 else xa + 0.06, ys + 0.07, H - 0.02), bez, bev=0.02, keep=True)
            join_parts(a, [pan, rt, rb, post])
        no_collide(a, "SidePanelL", "SidePanelR")
        lo, hi = size_of(a)
        off = ys - (lo.y + hi.y) / 2
        a.rec["notes"] = (f"Window air conditioner, unit {W:.2f} W x {H:.2f} H x {D:.2f} D (with both accordion panels "
                          f"{hi.x - lo.x:.2f} wide). Bottom-centre pivot = unit bottom on the sill; the sash/sill line "
                          f"(where the panels sit) is {off:+.2f} in Y from the pivot ({abs(off):.2f} toward the front), "
                          f"so the front third is inside the room: put the pivot {abs(off):.2f} outside the sash line. "
                          f"Accordion panels are separate non-colliding parts {name}_SidePanelL / _SidePanelR "
                          f"(1.4 wide each), hide or scale them in X to fit the window. {SCALE}")


# ------------------------------------------------------------------ TrashChuteHopperA
def chute_hopper(lib, name="TrashChuteHopperA"):
    with lib.asset(name, category="Fixtures", collision="Box", pivot="wall") as a:
        W, PH = 1.95, 5.25
        # stainless wall panel from the floor
        plate(a, "Panel", -W / 2, W / 2, 0.0, PH, 0.0, 0.05, 0.04, "steel", ch=0.012)
        # surround frame round the door opening (steel_dk), 4 mitred bars
        dx, dz0, dz1 = 0.74, 3.0, 5.0             # door half width, bottom, top
        fw, fy = 0.12, -0.05
        a.rbox("FrameT", (-dx - fw, fy - 0.1, dz1), (dx + fw, fy + 0.02, dz1 + fw), "steel_dk", bev=0.03, seg=2)
        a.rbox("FrameB", (-dx - fw, fy - 0.1, dz0 - fw), (dx + fw, fy + 0.02, dz0), "steel_dk", bev=0.03, seg=2)
        for s in (-1, 1):
            xa, xb = sorted((s * dx, s * (dx + fw)))
            a.rbox(f"FrameS{s}", (xa, fy - 0.1, dz0 - fw), (xb, fy + 0.02, dz1 + fw), "steel_dk", bev=0.03, seg=2)
        a.rbox("Throat", (-dx, fy - 0.02, dz0), (dx, fy + 0.02, dz1), "wf_gap_dk")
        # tilt-out door: slightly domed plate, stiffening rib, pull handle; hinged at the bottom
        door = rr_solid(a, "Door", [RR(dx - 0.03, (dz1 - dz0) / 2 - 0.03, 0.05, 0.0),
                                    RR(dx - 0.03, (dz1 - dz0) / 2 - 0.03, 0.05, 0.05),
                                    RR(dx - 0.08, (dz1 - dz0) / 2 - 0.08, 0.05, 0.08)], "steel", k=2,
                        M=aim((0, fy - 0.02, (dz0 + dz1) / 2), (0, -1, 0)), keep=True)
        rib = a.rbox("DoorRib", (-dx + 0.18, fy - 0.12, dz0 + 0.5), (dx - 0.18, fy - 0.09, dz0 + 0.58), "steel",
                     bev=0.012, keep=True)
        hz = dz1 - 0.28
        hpath = bend_path([(-0.42, fy - 0.08, hz), (-0.42, fy - 0.23, hz), (0.42, fy - 0.23, hz), (0.42, fy - 0.08, hz)],
                          0.06, nb=3)
        handle = path_tube(a, "DoorHandle", hpath, 0.035, "steel", seg=8, keep=True)
        lugs = [a.rbox(f"DoorLug{s}", (s * 0.42 - 0.06, fy - 0.13, hz - 0.06), (s * 0.42 + 0.06, fy - 0.09, hz + 0.06),
                       "steel", bev=0.015, keep=True) for s in (-1, 1)]
        join_parts(a, [door, rib, handle] + lugs)
        a.tube("Hinge", (-dx + 0.05, fy - 0.07, dz0 + 0.03), (dx - 0.05, fy - 0.07, dz0 + 0.03), 0.035, 0.035,
               "steel_dk", seg=8)
        # label plate (enamel, plate only) on the panel below the door, 4 rivets
        lz0, lz1 = 2.15, 2.7
        plate(a, "Label", -0.6, 0.6, lz0, lz1, -0.045, 0.03, 0.04, "wf_label_red", ch=0.008)
        for sx in (-1, 1):
            for z in (lz0 + 0.08, lz1 - 0.08):
                a.lathe(f"Rivet{sx}{z:.1f}", [(0, 0), (0.025, 0), (0.02, 0.015), (0, 0.02)], "steel", seg=8,
                        loc=(sx * 0.52, -0.07, z), rot=(R(90), 0, 0))
        # panel screws
        for sx in (-1, 1):
            for z in (0.25, PH - 0.25):
                a.lathe(f"Screw{sx}{z:.1f}", [(0, 0), (0.035, 0), (0.03, 0.015), (0, 0.022)], "steel_dk", seg=8,
                        loc=(sx * (W / 2 - 0.15), -0.045, z), rot=(R(90), 0, 0))
        no_collide(a, "Door", "Hinge")
        lo, hi = size_of(a)
        a.rec["notes"] = (f"Trash chute hopper: stainless panel {W:.2f} x {PH:.2f} from the floor, {hi.y - lo.y:.2f} "
                          f"proud. Wall pivot (back centre, {PH / 2:.2f} above the floor): put it on the wall face "
                          f"with the panel bottom on the floor. Door = {name}_Door (moving, non-colliding, tilt-out): "
                          f"hinge line along X at z = {dz0 + 0.03:.2f} above the floor, {abs(fy - 0.07):.2f} in front "
                          f"of the wall; rotate about it so the top tips out toward -Y (~35 deg). Opening "
                          f"{2 * dx:.2f} x {dz1 - dz0:.2f}, bottom {dz0:.1f} up. Red label plate below the door "
                          f"(plate only, add text with a SurfaceGui if wanted). {SCALE}")


# ------------------------------------------------------------------ lights
def ceiling_note(a, what):
    lo, hi = size_of(a)
    h = hi.z - lo.z
    a.rec["notes"] = (f"{what} Ceiling fixture, bottom-centre pivot (same as gen_lighting): its top ({h:.2f} above the "
                      f"pivot) is the ceiling contact, so place it with pivot y = ceiling - {h:.2f} (Apt 3F ceiling "
                      f"13.5 -> pivot {13.5 - h:.2f}). Non-colliding. {SCALE}")


def caged_light(lib, name="CeilingLightCaged"):
    with lib.asset(name, category="Lighting", collision="Box") as a:
        H = 1.0
        cg = "wf_cage_grey"
        # round base: flat top on the ceiling, stepped body, threaded collar
        a.lathe("Base", [(0, H - 0.2), (0.3, H - 0.2), (0.34, H - 0.18), (0.36, H - 0.14), (0.37, H - 0.02),
                         (0.38, H), (0, H)], "paint_cr", seg=20)
        a.lathe("Collar", [(0, H - 0.3), (0.29, H - 0.3), (0.31, H - 0.27), (0.31, H - 0.2), (0, H - 0.19)], "paint_cr", seg=20)
        # glass jar globe (glows)
        gt, gb, gr = H - 0.28, 0.07, 0.27
        prof = [(0, gt), (0.25, gt)] + smooth_profile([(0.25, gt), (0.29, gt - 0.12), (gr + 0.02, (gt + gb) / 2),
                                                        (0.25, gb + 0.12), (0.14, gb + 0.01), (0.0, gb)], 3)[1:]
        a.lathe("Globe", prof, "bulb", seg=20)
        # wire cage: 4 meridians from the collar to a bottom ring + one belly ring
        rb = 0.08
        for k in range(4):
            ang = k * math.tau / 4 + R(45)
            c, s = math.cos(ang), math.sin(ang)
            pts = smooth_profile([(0.3, gt + 0.02), (0.33, gt - 0.12), (gr + 0.07, (gt + gb) / 2), (0.28, gb + 0.12),
                                  (rb + 0.06, gb), (rb, gb - 0.04)], 3)
            path_tube(a, f"Wire{k}", [(r * c, r * s, z) for r, z in pts], 0.016, cg, seg=5, sharp=80)
        zr = (gt + gb) / 2
        a.lathe("BellyRing", [(gr + 0.055, zr - 0.02), (gr + 0.09, zr - 0.02), (gr + 0.09, zr + 0.02),
                              (gr + 0.055, zr + 0.02)], cg, seg=24, closed=True)
        a.lathe("BottomCap", [(0, 0.0), (rb + 0.02, 0.0), (rb + 0.03, gb - 0.02), (rb + 0.01, gb + 0.02), (0, gb + 0.03)],
                cg, seg=12)
        no_collide(a)
        a.light("Globe", brightness=0.3, range_=16, color="FFE2B8")
        ceiling_note(a, "Hallway caged jelly-jar flush light, 0.76 dia base, cream base, glowing glass jar in a dark grey wire cage.")


def flush_dome(lib, name="CeilingLightFlushA"):
    with lib.asset(name, category="Lighting", collision="Box") as a:
        r = 1.0
        H = 0.72
        # thin white metal pan with a rolled edge (ceiling contact)
        a.lathe("Pan", [(0, H - 0.1), (r * 0.8, H - 0.1), (r * 0.9, H - 0.08), (r * 0.93, H - 0.03), (r * 0.93, H),
                        (0, H)], "paint_w", seg=32)
        # frosted dome with a small lip, rests in the pan
        top = H - 0.07
        dome = smooth_profile([(r * 0.95, top), (r * 0.97, top - 0.05), (r * 0.9, top - 0.18), (r * 0.65, top - 0.38),
                               (r * 0.3, top - 0.5), (0.0, top - 0.53)], 3)
        a.lathe("Dome", [(0, top)] + dome, "bulb", seg=28)
        # brass finial nut through the dome centre
        fz = top - 0.53
        a.lathe("Finial", [(0, fz + 0.05), (0.08, fz + 0.05), (0.09, fz + 0.01), (0.07, fz - 0.04), (0.04, fz - 0.09),
                           (0.025, fz - 0.11), (0, fz - 0.12)], "brass", seg=14)
        no_collide(a)
        a.light("Dome", brightness=0.3, range_=18, color="FFE6C4")
        ceiling_note(a, f"Apartment frosted-glass dome flush mount, {2 * r * 0.97:.2f} dia, brass finial.")


def smoke_detector(lib, name="SmokeDetectorA"):
    with lib.asset(name, category="Fixtures", collision="Box") as a:
        H = 0.22
        a.lathe("Base", [(0, H - 0.06), (0.33, H - 0.06), (0.35, H - 0.03), (0.35, H), (0, H)], "paint_cr", seg=16)
        body = [(0, 0.0), (0.18, 0.0)] + smooth_profile([(0.18, 0.0), (0.27, 0.015), (0.31, 0.04), (0.33, 0.075)],
                                                         2)[1:] + [(0.315, 0.08), (0, 0.08)]
        a.lathe("Body", body, "paint_w", seg=16)
        a.lathe("Cap", [(0, 0.14), (0.315, 0.14), (0.33, 0.145), (0.34, 0.16), (0.34, H - 0.05), (0, H - 0.05)],
                "paint_w", seg=16)
        # vent band: dark recessed ring behind thin white ribs
        a.lathe("VentBand", [(0, 0.075), (0.315, 0.075), (0.315, 0.145), (0, 0.145)], "wf_gap_dk", seg=24)
        for k in range(12):
            ang = k * math.tau / 12
            a.rbox(f"Rib{k}", (-0.012, -0.01, 0.07), (0.012, 0.01, 0.15), "paint_w",
                   rot=(0, 0, ang + math.pi / 2)).location = (0.327 * math.cos(ang), 0.327 * math.sin(ang), 0.11)
        a.lathe("Button", [(0, -0.012), (0.08, -0.012), (0.085, 0.01), (0, 0.01)], "paint_cr", seg=12)
        a.lathe("Led", [(0, -0.01), (0.018, -0.01), (0.018, 0.02), (0, 0.02)], "wf_led_red", seg=8, loc=(0.13, 0, 0.0))
        no_collide(a)
        lo, hi = size_of(a)
        h = hi.z - lo.z
        a.rec["notes"] = (f"Round smoke / CO detector, 0.70 dia. Ceiling item, bottom-centre pivot: top ({h:.2f}) is "
                          f"the ceiling contact, pivot y = ceiling - {h:.2f} (Apt 3F: {13.5 - h:.2f}). Non-colliding. "
                          f"{SCALE}")


# ------------------------------------------------------------------ FloorSign3
def floor_sign(lib, name="FloorSign3"):
    with lib.asset(name, category="Decor", collision="Box", pivot="wall") as a:
        W, Hs, z0 = 0.95, 1.25, 6.0
        plate(a, "Plate", -W / 2, W / 2, z0, z0 + Hs, 0.0, 0.05, 0.06, "wf_enamel_cream", ch=0.015, k=3)
        # navy border line inset from the edge: 4 thin raised bars
        b, bw = 0.07, 0.04
        yb0, yb1 = -0.06, -0.045
        for i, (xa, xb, za, zb) in enumerate(((-W / 2 + b, W / 2 - b, z0 + b, z0 + b + bw),
                                              (-W / 2 + b, W / 2 - b, z0 + Hs - b - bw, z0 + Hs - b),
                                              (-W / 2 + b, -W / 2 + b + bw, z0 + b, z0 + Hs - b),
                                              (W / 2 - b - bw, W / 2 - b, z0 + b, z0 + Hs - b))):
            a.rbox(f"Border{i}", (xa, yb0, za), (xb, yb1 + 0.01, zb), "wf_enamel_navy")
        # raised numeral 3: two stacked bowls opening to the left
        w, Rm = 0.15, 0.2
        zc = z0 + Hs / 2
        cx = 0.0
        r0, r1 = Rm - w / 2, Rm + w / 2
        y0, y1 = -0.045, -0.1
        flat2d(a, "NumTop", arc2d(cx, zc + Rm, r0, r1, -90, 155, n=14), y0, y1, "wf_enamel_navy")
        flat2d(a, "NumBot", arc2d(cx, zc - Rm, r0, r1, -155, 90, n=14), y0, y1, "wf_enamel_navy")
        # 4 screws in the corners
        for sx in (-1, 1):
            for z in (z0 + 0.045, z0 + Hs - 0.045):
                a.lathe(f"Screw{sx}{z:.1f}", [(0, 0), (0.022, 0), (0.018, 0.012), (0, 0.016)], "steel", seg=8,
                        loc=(sx * (W / 2 - 0.045), -0.048, z), rot=(R(90), 0, 0))
        no_collide(a)
        a.rec["notes"] = (f"Enamel floor-number sign '3' for the stair hall wall, {W:.2f} x {Hs:.2f}. Wall pivot "
                          f"(back centre): put it on the wall face at eye height (pivot ~{z0 + Hs / 2:.1f} above the "
                          f"floor). Non-colliding. {SCALE}")


# ------------------------------------------------------------------ CoatHooksJacket
def cloth_loft(a, role, levels, swatch, n=20, folds=5, keep=False, sharp=80):
    """Hanging cloth: one closed loop per level (z, hx, hy_front, hy_back, cx, cy, amp, phase).
    Folds are vertical ridges on the front and sides (sin of the angle), the back stays flat against the wall."""
    loops = []
    for z, hx, hyf, hyb, cx, cy, amp, ph in levels:
        lp = []
        for i in range(n):
            t = math.tau * (i + 0.5) / n
            c, s = math.cos(t), math.sin(t)
            # superellipse (boxy shoulders), front (-y) and back (+y) half depths
            px = hx * math.copysign(abs(c) ** 0.7, c)
            py = (hyb if s > 0 else hyf) * math.copysign(abs(s) ** 0.85, s)
            fold = amp * math.sin(folds * t + ph) * (1.0 if s < 0.3 else 0.25)
            nx, ny = c, s
            lp.append((cx + px + nx * fold, cy + py + ny * fold * 1.4, z))
        loops.append(lp)
    return loops_solid(a, role, loops, swatch, keep=keep, sharp=sharp)


def coat_hooks(lib, name="CoatHooksJacket"):
    with lib.asset(name, category="Decor", collision="Box", pivot="wall") as a:
        L, rz0, rz1 = 3.0, 8.0, 8.38
        # oak rail with chamfered edges, 2 screw plugs
        a.rbox("Rail", (-L / 2, -0.09, rz0), (L / 2, 0.0, rz1), "oak", bev=0.025, seg=2)
        for x in (-1.35, 1.35):
            a.lathe(f"Plug{x:+.1f}", [(0, 0), (0.035, 0), (0.03, 0.01), (0, 0.012)], "walnut", seg=8,
                    loc=(x, -0.09, (rz0 + rz1) / 2), rot=(R(90), 0, 0))
        hooks = (-0.95, 0.0, 0.95)
        hz = (rz0 + rz1) / 2
        tip = {}
        for i, x in enumerate(hooks):
            a.rbox(f"HookPlate{i}", (x - 0.06, -0.12, hz - 0.13), (x + 0.06, -0.075, hz + 0.13), "wf_iron", bev=0.015)
            pth = bend_path([(x, -0.1, hz + 0.02), (x, -0.32, hz - 0.08), (x, -0.36, hz + 0.1)], 0.06, nb=3)
            path_tube(a, f"Hook{i}", pth, [0.032] * (len(pth) - 1) + [0.036], "wf_iron", seg=6)
            tip[i] = (x, -0.3, hz - 0.06)          # where a loop hangs (inside the hook's bend)
        # --- jacket on the left hook (hung by its collar loop)
        jx, jy, jz = tip[0][0], -0.3, tip[0][2] + 0.03
        lv = [
            (jz + 0.02, 0.09, 0.05, 0.05, jx, jy, 0.0, 0.0),
            (jz - 0.1, 0.22, 0.1, 0.09, jx, jy - 0.01, 0.0, 0.0),
            (jz - 0.26, 0.42, 0.15, 0.12, jx, jy - 0.02, 0.012, 0.4),
            (jz - 0.48, 0.6, 0.18, 0.13, jx, jy - 0.04, 0.02, 0.8),
            (jz - 0.85, 0.67, 0.2, 0.13, jx, jy - 0.05, 0.03, 1.0),
            (jz - 1.4, 0.69, 0.21, 0.13, jx, jy - 0.05, 0.035, 1.4),
            (jz - 2.0, 0.72, 0.21, 0.13, jx, jy - 0.04, 0.045, 1.9),
            (jz - 2.55, 0.74, 0.2, 0.12, jx, jy - 0.03, 0.05, 2.3),
            (jz - 2.95, 0.74, 0.18, 0.11, jx, jy - 0.02, 0.05, 2.5),
            (jz - 3.08, 0.72, 0.15, 0.09, jx, jy - 0.02, 0.04, 2.5),
            (jz - 3.12, 0.68, 0.11, 0.06, jx, jy - 0.02, 0.025, 2.5),
        ]
        cloth_loft(a, "JacketBody", lv, "wf_jacket", n=24, folds=5)
        # collar: rolled band round the neck, hung over the hook
        a.lathe("Collar", [(0.13, -0.07), (0.2, -0.05), (0.21, 0.04), (0.15, 0.08), (0.1, 0.02)],
                "wf_jacket_dk", seg=14, closed=True, loc=(jx, jy - 0.02, jz - 0.1))
        # sleeves: hang from the shoulders along the sides, slightly forward, tapering to dark cuffs
        for s in (-1, 1):
            sp = [(jx + s * 0.48, jy - 0.02, jz - 0.36), (jx + s * 0.64, jy - 0.07, jz - 0.62),
                  (jx + s * 0.72, jy - 0.12, jz - 1.2), (jx + s * 0.72, jy - 0.15, jz - 1.85),
                  (jx + s * 0.69, jy - 0.16, jz - 2.35)]
            sp = bend_path(sp, 0.3, nb=2)
            m = len(sp) - 1
            rr = [(0.12 + 0.06 * min(1.0, i / (m * 0.3))) * (1 - 0.3 * i / m) for i in range(len(sp))]
            path_tube(a, f"Sleeve{s}", sp, rr, "wf_jacket", seg=10, flat=0.8)
            cp = sp[-1]
            d = (sp[-1] - sp[-2]).normalized()
            path_tube(a, f"Cuff{s}", [cp - d * 0.08, cp + d * 0.06], [0.14, 0.13], "wf_jacket_dk", seg=10, flat=0.8)
        # front placket (zip strip) and two pocket flaps on the front face
        fy = jy - 0.2
        path_tube(a, "Placket", [(jx, fy + 0.07, jz - 0.15), (jx, fy - 0.02, jz - 0.6), (jx, fy - 0.03, jz - 1.6),
                                 (jx, fy - 0.03, jz - 2.6), (jx, fy, jz - 3.08)], 0.035, "wf_jacket_dk", seg=6, flat=1.6)
        for s in (-1, 1):
            a.rbox(f"Pocket{s}", (jx + s * 0.38 - 0.18, fy - 0.07, jz - 2.05), (jx + s * 0.38 + 0.18, fy + 0.02,
                                                                                 jz - 1.9),
                   "wf_jacket_dk", bev=0.02, rot=(0, R(-6 * s), 0))
        # --- canvas tote on the right hook (both handles over it)
        tx, ty, tz = tip[2][0], -0.3, tip[2][2]
        bt = tz - 0.75
        bag = [
            (bt + 0.01, 0.5, 0.05, 0.05, tx, ty + 0.03, 0.0, 0.0),
            (bt - 0.12, 0.52, 0.08, 0.07, tx, ty + 0.03, 0.01, 0.3),
            (bt - 0.5, 0.54, 0.13, 0.1, tx, ty + 0.03, 0.02, 0.8),
            (bt - 0.95, 0.56, 0.17, 0.11, tx, ty + 0.03, 0.02, 1.2),
            (bt - 1.22, 0.55, 0.17, 0.11, tx, ty + 0.03, 0.015, 1.2),
            (bt - 1.3, 0.5, 0.12, 0.08, tx, ty + 0.03, 0.0, 1.2),
        ]
        cloth_loft(a, "Tote", bag, "wf_canvas", n=20, folds=3, sharp=70)
        a.rbox("ToteMouth", (tx - 0.44, ty, bt - 0.02), (tx + 0.44, ty + 0.06, bt + 0.015), "wf_gap_dk")
        for k, dy in enumerate((-0.035, 0.035)):
            hp = [(tx - 0.3, ty + 0.03 + dy, bt - 0.15), (tx - 0.3, ty + 0.03 + dy, bt + 0.02),
                  (tx - 0.14, ty + 0.01 + dy, tz - 0.25), (tx, -0.33 + dy * 0.5, tz + 0.015),
                  (tx + 0.14, ty + 0.01 + dy, tz - 0.25), (tx + 0.3, ty + 0.03 + dy, bt + 0.02),
                  (tx + 0.3, ty + 0.03 + dy, bt - 0.15)]
            path_tube(a, f"Handle{k}", bend_path(hp, 0.08, nb=2), 0.03, "wf_canvas_dk", seg=6, flat=1.8)
        no_collide(a, "JacketBody", "Collar", "Sleeve-1", "Sleeve1", "Cuff-1", "Cuff1", "Placket", "Pocket-1", "Pocket1",
                   "Tote", "ToteMouth", "Handle0", "Handle1")
        lo, hi = size_of(a)
        a.rec["notes"] = (f"Entry coat hooks: oak rail {L:.1f} long with 3 cast-iron hooks (rail {rz0:.1f}-{rz1:.2f} "
                          f"above the floor), an olive work jacket on the left hook and a canvas tote on the right. "
                          f"Wall pivot (back centre) is {(lo.z + hi.z) / 2:.2f} above the floor when the rail is at "
                          f"{rz0:.1f}. Cloth is non-colliding. {SCALE}")


# ------------------------------------------------------------------ IntercomHandsetA
def intercom(lib, name="IntercomHandsetA"):
    with lib.asset(name, category="Fixtures", collision="Box", pivot="wall") as a:
        bw, bh, z0, d = 0.66, 1.3, 6.8, 0.2
        bx = -0.14                                   # box centre x (handset hangs on its right)
        M = aim((bx, 0.0, z0 + bh / 2), (0, -1, 0))
        rr_solid(a, "Box", [RR(bw / 2 - 0.01, bh / 2 - 0.01, 0.06, 0.0), RR(bw / 2, bh / 2, 0.07, 0.02),
                            RR(bw / 2, bh / 2, 0.07, d - 0.04), RR(bw / 2 - 0.04, bh / 2 - 0.04, 0.05, d)],
                 "wf_intercom", k=3, M=M)
        fy = -d
        # speaker grille: dark recess with beige horizontal bars
        gz0, gz1 = z0 + bh - 0.55, z0 + bh - 0.12
        a.rbox("GrilleBack", (bx - 0.22, fy - 0.005, gz0), (bx + 0.22, fy + 0.02, gz1), "wf_gap_dk")
        for k in range(6):
            z = gz0 + 0.04 + k * 0.072
            a.rbox(f"Bar{k}", (bx - 0.24, fy - 0.03, z), (bx + 0.24, fy + 0.01, z + 0.03), "wf_intercom", bev=0.01)
        # three push buttons (TALK / DOOR / LISTEN) in a dark strip
        a.rbox("BtnStrip", (bx - 0.23, fy - 0.012, z0 + 0.42), (bx + 0.23, fy + 0.01, z0 + 0.62), "wf_ac_knob",
               bev=0.01)
        for k, x in enumerate((-0.14, 0.0, 0.14)):
            a.rbox(f"Btn{k}", (bx + x - 0.05, fy - 0.05, z0 + 0.46), (bx + x + 0.05, fy - 0.005, z0 + 0.58),
                   "paint_w" if k != 1 else "wf_label_red", bev=0.012)
        a.rbox("NameCard", (bx - 0.2, fy - 0.01, z0 + 0.15), (bx + 0.2, fy + 0.01, z0 + 0.3), "paint_w", bev=0.008)
        # side cradle on the right of the box: bracket + two prongs
        cx = bx + bw / 2
        a.rbox("Cradle", (cx - 0.03, -0.17, z0 + 0.95), (cx + 0.07, -0.03, z0 + 1.05), "wf_intercom", bev=0.02)
        # handset: lofted along Z, ear cup at the top, mouthpiece at the bottom, flat back against the wall
        hx, hy = cx + 0.15, -0.12
        hs = [(0.0, 0.06, 0.05), (0.03, 0.1, 0.08), (0.12, 0.11, 0.09), (0.2, 0.07, 0.06), (0.5, 0.055, 0.05),
              (0.78, 0.07, 0.06), (0.86, 0.11, 0.09), (0.96, 0.11, 0.09), (1.0, 0.07, 0.06)]
        hb = z0 + 0.1
        loops = []
        for z, rx, ry in hs:
            loops.append([(hx + rx * math.cos(math.tau * i / 12), hy + ry * math.sin(math.tau * i / 12), hb + z)
                          for i in range(12)])
        loops_solid(a, "Handset", loops, "wf_intercom", sharp=60)
        a.rbox("CradleHook", (cx + 0.02, -0.15, z0 + 0.99), (hx + 0.04, -0.06, z0 + 1.03), "wf_intercom", bev=0.012)
        # coiled cord from the handset bottom to the box bottom (helix, loose)
        p0 = Vector((hx, hy, hb + 0.02))
        p1 = Vector((bx + 0.12, -0.1, z0 + 0.03))
        pts = []
        turns, nps = 9, 8
        for i in range(turns * nps + 1):
            u = i / (turns * nps)
            c = p0.lerp(p1, u) + Vector((0, 0, -0.45 * math.sin(math.pi * u)))
            ang = math.tau * turns * u
            pts.append(c + Vector((0.035 * math.cos(ang), 0.035 * math.sin(ang), 0)))
        pts = [p0 + Vector((0, 0, 0.05))] + pts + [p1 + Vector((0, 0, 0.06))]
        path_tube(a, "Cord", pts, 0.014, "wf_ac_knob", seg=4, sharp=89)
        no_collide(a, "Handset", "Cord", "CradleHook", "Cradle")
        lo, hi = size_of(a)
        a.rec["notes"] = (f"Old apartment intercom: beige box {bw:.2f} x {bh:.2f}, speaker grille, 3 buttons, handset on "
                          f"a side cradle with a coiled cord. Wall pivot (back centre) ~{(lo.z + hi.z) / 2:.2f} above "
                          f"the floor (box top {z0 + bh:.1f}). Usually beside the entry door. {SCALE}")


# ------------------------------------------------------------------ ShoeRack2Tier
# Shoes are lofted along the foot: t = 0 at the heel, 1 at the toe. Each shoe kind is a table of profiles
# (plan half-widths on the lateral / medial side, sole bottom with toe spring and heel, sole top, upper top) read
# with a monotone cubic, so the shapes stay smooth without overshoot. The upper's cross-section is a superellipse
# (boxy low, rounder on top); across the collar its top dips into a cup (wall, insole floor), so the opening is
# real geometry, not a dark patch. Built for the wearer's left foot, mirrored for the right.
def pchip(keys, t):
    xs, ys = [k[0] for k in keys], [k[1] for k in keys]
    n = len(xs)
    if t <= xs[0]:
        return ys[0]
    if t >= xs[-1]:
        return ys[-1]
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else 2.0 / (1.0 / d[i - 1] + 1.0 / d[i]) for i in range(1, n - 1)] + [d[-1]]
    i = max(j for j in range(n - 1) if xs[j] <= t)
    h = xs[i + 1] - xs[i]
    s = (t - xs[i]) / h
    return ((2 * s ** 3 - 3 * s ** 2 + 1) * ys[i] + (s ** 3 - 2 * s ** 2 + s) * h * m[i] +
            (-2 * s ** 3 + 3 * s ** 2) * ys[i + 1] + (s ** 3 - s ** 2) * h * m[i + 1])


def smoothstep(e0, e1, x):
    u = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return u * u * (3 - 2 * u)


SHOES = {
    # canvas low-top (navy canvas, cream rubber midsole + toe cap, thin dark outsole line)
    "sneaker": dict(
        L=1.48, W=0.5, flare=0.028, rh=0.13, rt=0.2, open=(0.03, 0.35), phi=54, wall=0.03,
        warp=[(0.0, 0.0), (0.24, -0.03), (0.4, -0.01), (0.52, 0.01)],
        lat=[(0, 0.31), (0.18, 0.34), (0.4, 0.4), (0.6, 0.48), (0.74, 0.5), (0.88, 0.46), (1, 0.4)],
        med=[(0, 0.31), (0.18, 0.31), (0.4, 0.3), (0.6, 0.44), (0.74, 0.5), (0.88, 0.5), (1, 0.46)],
        bot=[(0, 0.016), (0.06, 0.0), (0.64, 0.0), (0.82, 0.018), (1, 0.07)],
        sole=[(0, 0.135), (0.4, 0.118), (0.72, 0.1), (1, 0.098)],
        top=[(0, 0.54), (0.06, 0.555), (0.18, 0.5), (0.3, 0.5), (0.4, 0.46), (0.52, 0.405), (0.65, 0.345),
             (0.78, 0.3), (0.86, 0.28), (0.93, 0.255), (0.98, 0.22), (1, 0.19)],
        nt=[(0, 2.4), (0.3, 2.7), (0.5, 2.8), (0.7, 2.5), (1, 2.3)],
        tv=(0, 0.012, 0.03, 0.08, 0.18, 0.28, 0.35, 0.39, 0.47, 0.58, 0.7, 0.82, 0.91, 0.96, 1.0),
        ts=(0, 0.02, 0.07, 0.2, 0.45, 0.66, 0.8, 0.9, 0.96, 1.0)),
    # brown leather lace-up work boot: lug sole with a heel block, welt, cap toe, pull loop
    "boot": dict(
        L=1.52, W=0.52, flare=0.035, rh=0.13, rt=0.19, open=(0.03, 0.32), phi=42, wall=0.035,
        warp=[(0.0, -0.01), (0.28, -0.045), (0.5, 0.0), (0.68, 0.035), (0.9, 0.02), (1.05, -0.01)],
        lat=[(0, 0.32), (0.18, 0.35), (0.4, 0.41), (0.6, 0.48), (0.74, 0.5), (0.88, 0.47), (1, 0.42)],
        med=[(0, 0.32), (0.18, 0.32), (0.4, 0.31), (0.6, 0.45), (0.74, 0.5), (0.88, 0.5), (1, 0.47)],
        bot=[(0, 0.004), (0.04, 0.0), (0.25, 0.0), (0.285, 0.06), (0.5, 0.068), (0.565, 0.0), (0.76, 0.0),
             (0.88, 0.016), (1, 0.06)],
        sole=[(0, 0.2), (0.25, 0.2), (0.4, 0.18), (0.55, 0.12), (0.62, 0.1), (1, 0.1)],
        top=[(0, 1.02), (0.12, 1.0), (0.3, 1.0), (0.36, 0.86), (0.42, 0.66), (0.5, 0.52), (0.6, 0.44),
             (0.72, 0.39), (0.86, 0.345), (0.95, 0.3), (1, 0.24)],
        nt=[(0, 5.0), (0.3, 4.6), (0.45, 3.2), (0.7, 2.5), (1, 2.3)],
        tv=(0, 0.012, 0.03, 0.08, 0.17, 0.26, 0.32, 0.36, 0.42, 0.5, 0.6, 0.72, 0.84, 0.92, 0.97, 1.0),
        ts=(0, 0.02, 0.07, 0.25, 0.285, 0.52, 0.565, 0.74, 0.88, 0.96, 1.0)),
    # ballet flat: shallow vamp, wide opening, thin sole with a low heel
    "flat": dict(
        L=1.32, W=0.43, flare=0.012, rh=0.13, rt=0.2, open=(0.03, 0.62), phi=72, wall=0.022,
        lat=[(0, 0.3), (0.18, 0.33), (0.4, 0.39), (0.6, 0.47), (0.74, 0.5), (0.88, 0.45), (1, 0.37)],
        med=[(0, 0.3), (0.18, 0.3), (0.4, 0.3), (0.6, 0.44), (0.74, 0.5), (0.88, 0.49), (1, 0.43)],
        bot=[(0, 0.0), (0.8, 0.0), (1, 0.035)],
        sole=[(0, 0.065), (0.2, 0.065), (0.3, 0.04), (1, 0.034)],
        top=[(0, 0.2), (0.1, 0.215), (0.45, 0.2), (0.62, 0.2), (0.7, 0.2), (0.84, 0.165), (0.95, 0.12),
             (1, 0.095)],
        nt=[(0, 2.6), (1, 2.3)],
        tv=(0, 0.012, 0.03, 0.1, 0.25, 0.42, 0.55, 0.62, 0.67, 0.76, 0.86, 0.94, 0.98, 1.0),
        ts=(0, 0.02, 0.07, 0.2, 0.3, 0.6, 0.8, 0.9, 0.96, 1.0)),
    # rubber pool slide: contoured footbed, one wide strap over the forefoot (no upper)
    "slide": dict(
        L=1.42, W=0.5, flare=0.0, rh=0.14, rt=0.2, open=(0.0, 0.0), phi=60, wall=0.03,
        lat=[(0, 0.33), (0.18, 0.36), (0.4, 0.41), (0.6, 0.49), (0.74, 0.5), (0.88, 0.47), (1, 0.42)],
        med=[(0, 0.33), (0.18, 0.33), (0.4, 0.32), (0.6, 0.45), (0.74, 0.5), (0.88, 0.5), (1, 0.46)],
        bot=[(0, 0.0), (0.86, 0.0), (1, 0.03)],
        sole=[(0, 0.085), (0.2, 0.08), (0.5, 0.06), (1, 0.05)],
        top=[(0, 0.1), (1, 0.1)], nt=[(0, 2.5), (1, 2.5)], tv=(0, 1),
        ts=(0, 0.02, 0.07, 0.2, 0.4, 0.6, 0.8, 0.9, 0.96, 1.0)),
}


class ShoeShape:
    """Profiles of one shoe kind, in foot space: x across (+ = lateral), f along (0 heel .. L toe), z up."""

    def __init__(self, kind):
        self.k = SHOES[kind]
        self.L, self.W = self.k["L"], self.k["W"]

    def end(self, t, ext=0.0):
        """Plan rounding of heel and toe (ellipse), ext = how far (in t) the outline is grown past the ends."""
        k = self.k
        rh, rt = k["rh"] + ext, k["rt"] + ext
        e = 1.0
        if t < rh - ext:
            u = (rh - ext - t) / rh
            e = math.sqrt(max(0.0, 1 - u * u))
        if t > 1 - rt + ext:
            u = (t - (1 - rt + ext)) / rt          # superellipse: a rounded, slightly square toe
            e = max(0.0, 1 - u ** 2.6) ** (1 / 2.6)
        return max(e, 0.06)

    def plan(self, t, grow=0.0, ext=0.0):
        """(centre x, half width) of the outline at t, grown by `grow` studs."""
        tc = max(0.0, min(1.0, t))
        hl = pchip(self.k["lat"], tc) * self.W + grow
        hm = pchip(self.k["med"], tc) * self.W + grow
        e = self.end(t, ext)
        return (hl - hm) / 2, (hl + hm) / 2 * e

    def bot(self, t):
        return pchip(self.k["bot"], t)

    def sole_top(self, t):
        return self.bot(t) + pchip(self.k["sole"], t)

    def top(self, t):
        return pchip(self.k["top"], t)

    def depth(self, t):
        o0, o1 = self.k["open"]
        return smoothstep(o0 - 0.018, o0, t) * (1 - smoothstep(o1, o1 + 0.04, t))

    def warp(self, t, z):
        """Back-of-heel shaping: the heel counter bulges back low, the ankle pulls in above it (boots)."""
        wk = self.k.get("warp")
        if not wk:
            return 0.0
        return pchip(wk, z) * (1 - smoothstep(0.0, 0.3, t))

    def section(self, t, grow=0.0, ztop=None, P=8, Q=7, cup=True, zclamp=None):
        """Upper cross-section loop at t: P points from the left rim down round the bottom to the right rim,
        then Q across the top: the outer arc, or (in the opening) the cup down to the insole and back up."""
        k = self.k
        cx, hw = self.plan(t, grow)
        zb = self.sole_top(t) - 0.02
        zt = (ztop if ztop is not None else self.top(t)) + grow
        zc = zb + (zt - zb) * 0.32
        nt, nb = pchip(k["nt"], t), 5.0
        phi = R(k["phi"])

        def sp(th):
            c, s = math.cos(th), math.sin(th)
            n, hz = (nt, zt - zc) if s > 0 else (nb, zc - zb)
            return (cx + hw * math.copysign(abs(c) ** (2 / n), c), zc + hz * math.copysign(abs(s) ** (2 / n), s))

        a0, a1 = math.pi / 2 + phi, 2 * math.pi + math.pi / 2 - phi
        outer = [sp(a0 + (a1 - a0) * i / (P - 1)) for i in range(P)]
        arc = [sp(a1 + 2 * phi * (i + 1) / (Q + 1)) for i in range(Q)]
        d = self.depth(t) if cup else 0.0
        if d > 0:
            (xl, zl), (xr, zr) = outer[0], outer[-1]
            w = k["wall"]
            zf = self.sole_top(t) + 0.02
            xi_r, xi_l = xr - w, xl + w
            cupp = [(xi_r, zr), (xi_r - 0.006, zf + 0.02)]
            fl = [(xi_r - 0.03 + (xi_l + 0.03 - (xi_r - 0.03)) * j / 2, zf) for j in range(3)]
            cupp += fl + [(xi_l + 0.006, zf + 0.02), (xi_l, zl)]
            arc = [(ax + (bx - ax) * d, az + (bz - az) * d) for (ax, az), (bx, bz) in zip(arc, cupp)]
        f = t * self.L
        pts = outer + arc
        if t > 0.965:                        # pull the toe end in vertically too, so the nose rounds off
            zm, q = (zb + zt) / 2 - 0.02, 1 - 0.7 * smoothstep(0.965, 1.0, t)
            pts = [(x, zm + (z - zm) * q) for x, z in pts]
        if zclamp is not None:
            pts = [(x, min(z, zclamp)) for x, z in pts]
        return [(x, f + self.warp(t, z), z) for x, z in pts]

    def top_at(self, t, x):
        """Height of the upper's top surface at t, x (closed part)."""
        cx, hw = self.plan(t)
        zb = self.sole_top(t) - 0.02
        zt = self.top(t)
        zc = zb + (zt - zb) * 0.32
        n = pchip(self.k["nt"], t)
        u = min(1.0, abs(x - cx) / hw)
        return zc + (zt - zc) * (1 - u ** n) ** (1 / n)

    def sole_loop(self, t, z0, z1, grow, r=0.022, k=1, ext=0.0):
        cx, hw = self.plan(t, grow, ext)
        r = min(r, hw * 0.9, (z1 - z0) * 0.45)
        pts = []
        for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            ccx, ccz = cx + sx * (hw - r), (z0 + z1) / 2 + sz * ((z1 - z0) / 2 - r)
            for m in range(k + 1):
                a = R(a0) + (math.pi / 2) * m / k
                pts.append((ccx + r * math.cos(a), t * self.L, ccz + r * math.sin(a)))
        return pts


class ShoePlacer:
    """Foot space -> asset space: mirror (left foot s=1, right s=-1), toes toward -Y, yaw, then move."""

    def __init__(self, sh, pos, yaw, side):
        self.sh, self.s = sh, side
        self.M = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(R(yaw), 4, "Z")

    def __call__(self, p):
        x, f, z = p
        return tuple(self.M @ Vector((self.s * x, self.sh.L / 2 - f, z)))

    def loops(self, a, role, loops, swatch, sharp=50):
        return loops_solid(a, role, [[self(p) for p in lp] for lp in loops], swatch, sharp=sharp)

    def tube(self, a, role, pts, r, swatch, seg=5):
        return path_tube(a, role, [self(p) for p in pts], r, swatch, seg=seg, sharp=70)


def ts_between(t0, t1, n):
    return [t0 + (t1 - t0) * i / (n - 1) for i in range(n)]


def shoe(a, role, kind, pos, yaw, side, sw):
    """One shoe standing on its sole at pos (asset space, sole bottom), toes toward -Y turned by yaw.
    sw: swatches for 'upper', 'sole', 'outsole', 'insole', 'lace', 'trim'."""
    sh = ShoeShape(kind)
    k = sh.k
    P = ShoePlacer(sh, pos, yaw, side)
    L = sh.L
    o0, o1 = k["open"]
    if kind == "slide":
        ts = [t for t in k["ts"]]
        P.loops(a, role + "Sole", [sh.sole_loop(t, sh.bot(t), sh.sole_top(t), 0.0, r=0.018) for t in ts], sw["sole"])
        # strap: an arched band across the forefoot, its ends sunk into the sole edges
        band = []
        for t in (0.44, 0.48, 0.55, 0.62, 0.66):
            cx, hw = sh.plan(t)
            z0 = sh.sole_top(t) - 0.03
            hz = 0.17
            e = 1.0 if 0.47 < t < 0.63 else 0.55
            lp = []
            for i in range(9):                       # outer arch, right to left
                th = math.pi * i / 8
                lp.append((cx + (hw + 0.012) * math.cos(th), L * t, z0 + hz * e * math.sin(th) ** 0.8))
            for i in range(9):                       # inner arch, left to right
                th = math.pi * (8 - i) / 8
                lp.append((cx + (hw - 0.02) * math.cos(th), L * t, z0 + (hz * e - 0.035) * math.sin(th) ** 0.8))
            band.append(lp)
        P.loops(a, role + "Strap", band, sw["upper"], sharp=60)
        return sh
    # --- upper (with the real collar opening)
    P.loops(a, role + "Upper", [sh.section(t) for t in k["tv"]], sw["upper"], sharp=85)
    # --- insole: a thin plate on the cup floor, visible through the opening
    ins = []
    for t in ts_between(o0 - 0.02, o1 + 0.04, 6):
        cx, hw = sh.plan(t)
        zf = sh.sole_top(t) + 0.02
        u = (t - (o0 - 0.02)) / (o1 + 0.06 - o0)
        e = max(0.15, math.sqrt(max(0.0, 1 - (2 * u - 1) ** 8)))
        lp = sh.sole_loop(t, zf - 0.006, zf + 0.011, -k["wall"] - 0.005, r=0.006, k=1)
        ins.append([(cx + (x - cx) * e, f, z) for x, f, z in lp])
    P.loops(a, role + "Insole", ins, sw["insole"], sharp=60)
    fl = k["flare"]
    ext = fl / L
    tsole = [-ext + (1 + 2 * ext) * u for u in k["ts"]]

    def zb(t):
        return sh.bot(max(0.0, min(1.0, t)))

    def zs(t):
        return sh.sole_top(max(0.0, min(1.0, t)))

    if kind == "sneaker":
        # thin dark outsole line, cream vulcanised midsole wall, rubber toe cap, tongue, laces, heel stripe
        P.loops(a, role + "Outsole", [sh.sole_loop(t, zb(t), zb(t) + 0.03, fl - 0.006, ext=ext) for t in tsole],
                sw["outsole"])
        P.loops(a, role + "Midsole", [sh.sole_loop(t, zb(t) + 0.018, zs(t), fl, ext=ext) for t in tsole],
                sw["sole"])
        # rubber toe cap: the upper grown a little, cut off by a line that rises toward the toe
        cap = []
        for t in [0.79] + [t for t in k["tv"] if t > 0.79]:      # the upper's stations, so it can't poke out
            zs0 = sh.sole_top(t)
            zcl = zs0 + (sh.top(t) - zs0) * (0.3 + 0.85 * smoothstep(0.79, 1.0, t))
            cap.append(sh.section(t, grow=0.02, cup=False, zclamp=zcl))
        P.loops(a, role + "ToeCap", cap, sw["sole"], sharp=60)
    elif kind == "boot":
        P.loops(a, role + "Sole", [sh.sole_loop(t, zb(t), zs(t) - 0.035, fl - 0.008, r=0.02, ext=ext)
                                   for t in tsole], sw["outsole"])
        P.loops(a, role + "Welt", [sh.sole_loop(t, zs(t) - 0.045, zs(t), fl, r=0.012, ext=ext) for t in tsole],
                sw["sole"])
        cap = [sh.section(t, grow=0.013, cup=False) for t in [0.77] + [t for t in k["tv"] if t > 0.77]]
        P.loops(a, role + "CapToe", cap, sw["trim"], sharp=55)
        # pull loop at the back of the shaft
        zt0 = sh.top(0.0)
        wb = sh.warp(0.0, zt0 - 0.1)
        P.tube(a, role + "PullLoop", bend_path([(0.0, wb + 0.03, zt0 - 0.16), (0.0, wb - 0.035, zt0 - 0.07),
                                                (0.0, wb - 0.04, zt0 + 0.035), (0.0, wb + 0.01, zt0 + 0.045),
                                                (0.0, wb + 0.04, zt0 - 0.03)], 0.025, nb=2), 0.018, sw["trim"],
               seg=5)
    else:
        P.loops(a, role + "Sole", [sh.sole_loop(t, zb(t), zs(t), fl, r=0.012, ext=ext) for t in tsole],
                sw["sole"])
        # bound top line round the opening (the read of a ballet flat)
        tr = ts_between(o0 + 0.015, o1, 7)
        Pn = 8
        wl = k["wall"]

        def rim(t, idx, sx):
            x, f, z = sh.section(t)[idx]
            return (x - sx * wl / 2, f, z + 0.004)
        tb0 = 0.012
        back = (sh.plan(tb0)[0], tb0 * L, sh.top(tb0) - 0.006)
        tf = o1 + 0.03
        front = (sh.plan(tf)[0], tf * L, sh.top_at(tf, sh.plan(tf)[0]) + 0.002)
        path = ([back] + [rim(t, Pn - 1, 1) for t in tr] + [front] + [rim(t, 0, -1) for t in reversed(tr)] +
                [back])
        P.tube(a, role + "Binding", path, 0.017, sw["trim"], seg=4)
    if kind in ("sneaker", "boot"):
        # tongue: lies on the throat in front, rises out of the opening behind
        rise = 0.55 if kind == "sneaker" else 0.45
        tf0 = o1 + 0.02

        def tongue_c(t):
            cx = sh.plan(t)[0]
            if t >= tf0:
                return cx, sh.top_at(t, cx) - 0.006
            return cx, sh.top_at(tf0, cx) - 0.006 + (tf0 - t) * rise
        tl = []
        for t in ts_between(o1 + 0.27, o1 - 0.05, 8):
            cx, zc = tongue_c(t)
            tw = sh.plan(t)[1] * (0.56 if t < o1 + 0.2 else 0.42)
            tl.append([(cx + x, L * t, zc + z) for x, z in
                       [(tw, 0.0), (tw * 0.75, 0.024), (0, 0.03), (-tw * 0.75, 0.024), (-tw, 0.0),
                        (-tw * 0.75, -0.012), (0, -0.016), (tw * 0.75, -0.012)]])
        P.loops(a, role + "Tongue", tl, sw["upper"], sharp=70)

        def lace_z(t, x):
            cx, zc = tongue_c(t)
            hw = sh.plan(t)[1] * 0.56
            u = min(1.0, abs(x - cx) / hw)
            return zc + 0.03 * (1 - u * u) + 0.012
        # laces: criss-cross between eyelet rows over the tongue
        n_rows, t_end = (5, o1 + 0.22) if kind == "sneaker" else (5, o1 + 0.19)
        ey = []
        for t in ts_between(o1 + 0.012, t_end, n_rows):
            cx, hw = sh.plan(t)
            ey.append((t, cx, hw * 0.5))
        for i in range(len(ey) - 1):
            (t0, c0, a0_), (t1, c1, a1_) = ey[i], ey[i + 1]
            tm, cm = (t0 + t1) / 2, (c0 + c1) / 2
            for sgn in (-1, 1):
                x0, x1 = c0 + sgn * a0_, c1 - sgn * a1_
                p0 = (x0, L * t0, max(lace_z(t0, x0), sh.top_at(t0, x0) + 0.01))
                p1 = (x1, L * t1, max(lace_z(t1, x1), sh.top_at(t1, x1) + 0.01))
                pm = (cm, L * tm, lace_z(tm, cm) + 0.004 * sgn)
                P.tube(a, role + "Lace", [p0, pm, p1], 0.012, sw["lace"], seg=3)
    return sh


def shoe_pair(a, role, kind, x, y, z, gap, sw, yaw=(0.0, 0.0), dy=(0.0, 0.0)):
    """A pair, left shoe on +X (as seen from the front the pair reads right/left like a person standing)."""
    W = SHOES[kind]["W"]
    for side, sx, yw, d in ((1, 1, yaw[0], dy[0]), (-1, -1, yaw[1], dy[1])):
        shoe(a, f"{role}{'L' if side > 0 else 'R'}", kind, (x + sx * (W / 2 + gap / 2), y + d, z), yw, side, sw)


def shoe_rack(lib, name="ShoeRack2Tier"):
    with lib.asset(name, category="Storage", collision="Box") as a:
        L, D = 3.3, 1.5
        hx, hy = L / 2 - 0.05, D / 2 - 0.05
        r = 0.04
        tiers = (0.32, 1.32)
        ptop = 1.5
        bm = "blk_metal"
        for sx in (-1, 1):
            for sy in (-1, 1):
                path_tube(a, f"Post{sx}{sy}", [(sx * hx, sy * hy, 0.03), (sx * hx, sy * hy, ptop)], r, bm, seg=8,
                          sharp=80)
                a.lathe(f"Foot{sx}{sy}", [(0, 0), (0.06, 0), (0.06, 0.04), (0.04, 0.07), (0, 0.07)], "rubber", seg=8,
                        loc=(sx * hx, sy * hy, 0))
                a.lathe(f"Cap{sx}{sy}", [(0, ptop - 0.02), (0.05, ptop - 0.02), (0.05, ptop + 0.03), (0, ptop + 0.055)],
                        "rubber", seg=8, loc=(sx * hx, sy * hy, 0))
        slat_y = [-hy, -hy * 0.5, 0.0, hy * 0.5, hy]
        for t, z in enumerate(tiers):
            for sx in (-1, 1):
                path_tube(a, f"End{t}{sx}", [(sx * hx, -hy, z), (sx * hx, hy, z)], r * 0.9, bm, seg=6, sharp=80)
            for k, y in enumerate(slat_y):
                path_tube(a, f"Slat{t}{k}", [(-hx, y, z + 0.02), (hx, y, z + 0.02)], 0.035, bm, seg=6, sharp=80)
        st = 0.02 + 0.035 - 0.012              # slat top above the tier line (shoes sit a hair into it)
        # bottom shelf: navy canvas sneakers and maroon flats; top shelf: brown work boots. Pairs sit a little
        # unevenly (toed in/out, one shoe pushed back), the way they get kicked off at the door.
        zb = tiers[0] + st
        sneaker = dict(upper="wf_sneaker", sole="wf_sole_cream", outsole="wf_outsole", insole="wf_insole_grey",
                       lace="wf_sole_cream", trim="wf_outsole")
        flat = dict(upper="wf_flat_red", sole="black", insole="fab_oat", trim="black")
        boot = dict(upper="wf_boot", sole="wf_boot_welt", outsole="rubber", insole="canvas", lace="kraft",
                    trim="wf_boot_dk")
        shoe_pair(a, "Sneaker", "sneaker", -0.88, -0.07, zb, 0.09, sneaker, yaw=(3.0, 4.5), dy=(0.0, 0.05))
        shoe_pair(a, "Flat", "flat", 0.62, 0.0, zb, 0.05, flat, yaw=(2.0, -1.5), dy=(-0.03, 0.02))
        zt = tiers[1] + st
        shoe_pair(a, "Boot", "boot", -0.5, -0.09, zt, 0.08, boot, yaw=(-2.0, -4.0), dy=(0.02, -0.02))
        slide = dict(upper="black", sole="fab_grey")
        shoe_pair(a, "Slide", "slide", 0.85, -0.02, zt, 0.1, slide, yaw=(6.0, -3.0), dy=(0.06, -0.04))
        lo, hi = size_of(a)
        a.rec["notes"] = (f"2-tier shoe rack {hi.x - lo.x:.2f} x {hi.z - lo.z:.2f} x {hi.y - lo.y:.2f}: black tube "
                          f"frame, slatted shelves at {tiers[0]:.2f} and {tiers[1]:.2f}, with canvas sneakers and "
                          f"ballet flats below, work boots and pool slides on top (part of the model, paired and "
                          f"a little askew). Toes face the front (-Y). {SCALE}")


if __name__ == "__main__":
    lib = Library("gen_walkup_fixtures")
    radiator(lib, "RadiatorCastIronA", 4.2)
    radiator(lib, "RadiatorCastIronB", 4.5)
    radiator(lib, "RadiatorCastIronC", 4.8)
    window_ac(lib)
    chute_hopper(lib)
    caged_light(lib)
    flush_dome(lib)
    smoke_detector(lib)
    floor_sign(lib)
    coat_hooks(lib)
    intercom(lib)
    shoe_rack(lib)
    lib.finish()
