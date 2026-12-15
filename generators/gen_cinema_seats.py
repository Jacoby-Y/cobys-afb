"""Big Boy Movies auditorium seating: recliner seat, armrest dividers, row-end armrests, row letter plate.

Sizes match the theater measured in Studio (scratchpad theater_dims.md, Auditorium): seat 2.10 x 5.03 x 3.01,
armrest divider 0.66 x 2.68 x 2.63 (22 per row incl. ends), row letter plate 0.6 x 0.6. Rows of 20 seats, A-H.
The auditorium gets a stepped floor with flat treads ~3.8 deep, so every piece just has a flat base at z = 0.

Brief - CinemaSeat (x160, lean: target ~1,500 tris, cap 2,500)
- Seen from the aisle and from the row behind; players steam the red cushion, back and head roll.
- Modern stadium recliner: dark leather plinth base with a recessed black toe kick and a footrest panel in front,
  a leather back shell (back slab + two side wings) leaning back 10 degrees, a red fabric seat cushion, red back
  cushion with a lumbar bolster, red head roll. Brass seat-number plate on the footrest panel.
- Silhouette: tall leaning back with a head roll over a deep boxy base; width 2.10 fits between armrests.
- Joins: toe kick under the base, footrest overlaps the base front, cushion sinks into the base top and slides
  under the back cushion, back cushion / lumbar / head roll sink into the shell, wings overlap the slab.
- The seat cushion is its own kept part (CleanCushion) that could flip up; hinge line in the notes.

Brief - CinemaArmrest (x176, cap 600 tris): leather side panel on a black foot, padded arm pad at the front,
  black cup-holder housing at the back with a brass ring round a black cup well.
Brief - CinemaArmrestEnd / CinemaArmrestEndR: row-end armrest; the aisle face is a finished end panel with a brass
  front edge strip and a low amber aisle light (soft PointLight 0.2). End = aisle on -X (the left as you stand in
  front of the row looking at it), EndR = aisle on +X.
Brief - CinemaRowPlate: 0.6 x 0.6 brass plate (wall pivot), raised rim round a dark field = TextFace for the
  row letter A-H in gold, two brass screw heads.
Brief - CinemaWheelchairBay 4.5 x 6.9 x 0.03 (added 2026-12-14, Big Boy Movies v2): painted floor marking for a
  wheelchair space: blue outline strips round the bay and a blue square with the white access symbol (head disc,
  torso, seat/arm bar, leg, open wheel ring) built from thin flat shapes, no texture. ~150 tris. Non-colliding.
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from lib_common import Library, R, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_bath import join_parts, no_collide  # noqa: E402
from gen_upholstery import soft_box, put  # noqa: E402

PALETTE.update({
    "cin_shell": ("2A2224", 0.5, 0.0, "SmoothPlastic", 0),      # dark leather shell
    "cin_pad": ("3B2C2C", 0.5, 0.0, "SmoothPlastic", 0),        # padded leather arm pad
    "cin_red": ("8E1D26", 0.9, 0.0, "SmoothPlastic", 0),        # red seat fabric
    "cin_plate_dk": ("1C1A18", 0.4, 0.0, "SmoothPlastic", 0),   # dark field behind brass letters
    "cin_amber": ("FFB24F", 0.3, 0.0, "Neon", 0),               # aisle light lens
    "cinx_bay_blue": ("1F5FAE", 0.6, 0.0, "SmoothPlastic", 0),  # accessible-bay floor paint
})

TILT = 10            # back lean, degrees
HY, HZ = 0.42, 1.1   # back hinge point (front-bottom of the shell slab)


def bk(t, h):
    """Back-local (t = thickness, + to the back; h = up the back) -> (y, z)."""
    c, s = math.cos(R(TILT)), math.sin(R(TILT))
    return HY + t * c + h * s, HZ + h * c - t * s


def open_bottom(built, hz):
    """Drop the flat underside of a soft box (it sits against the base / shell, never seen): saves tris on a
    seat placed 160 times."""
    bm, nbody = built
    dead = [f for f in bm.faces if all(v.co.z < -hz + 1e-4 for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context="FACES_ONLY")
    return bm, nbody


def back_box(a, role, x0, x1, t0, t1, h0, h1, swatch, bev, seg=2, keep=False):
    yc, zc = bk((t0 + t1) / 2, (h0 + h1) / 2)
    st, sh = (t1 - t0) / 2, (h1 - h0) / 2
    return a.rbox(role, (x0, yc - st, zc - sh), (x1, yc + st, zc + sh), swatch, bev=bev, seg=seg,
                  rot=(R(-TILT), 0, 0), keep=keep)


def back_soft(a, role, w, h, t, tc, hc, swatch, r, n, crown, keep=False, **kw):
    """Soft cushion on the back: soft box (w, h, t) with its crown facing the front."""
    yc, zc = bk(tc, hc)
    return put(a, role, open_bottom(soft_box((w, h, t), r, n=n, crown=crown, bottom_crown=0.0, **kw), t / 2),
               swatch, (0, yc, zc),
               rot=(R(90 - TILT), 0, 0), keep=keep)


# ------------------------------------------------------------------ CinemaSeat
def seat(lib, name="CinemaSeat"):
    with lib.asset(name, category="CinemaAuditorium", collision="Hull") as a:
        # base: recessed black toe kick, leather plinth, footrest panel in front
        a.rbox("Toe", (-0.94, -1.12, 0.0), (0.94, 0.9, 0.22), "black", bev=0.04)
        a.rbox("Base", (-1.0, -1.24, 0.18), (1.0, 1.0, 1.2), "cin_shell", bev=0.08, seg=2)
        a.rbox("Footrest", (-0.97, -1.38, 0.3), (0.97, -1.18, 1.14), "cin_shell", bev=0.07, seg=2)
        a.rbox("FootSeam", (-0.9, -1.25, 0.24), (0.9, -1.1, 0.3), "black", bev=0.02)
        # seat-number plate (brass) on the footrest
        a.rbox("TextFace", (-0.26, -1.43, 0.84), (0.26, -1.36, 1.04), "brass", bev=0.025, keep=True)
        a.rbox("Plinth", (-1.0, -1.24, 1.12), (1.0, 1.0, 1.2), "cin_pad", bev=0.04)
        # seat cushion: flip-up part, sinks 0.04 into the base, runs back under the back cushion
        put(a, "CleanCushion", open_bottom(soft_box((1.94, 1.75, 0.5), 0.16, n=(2, 2, 1), crown=0.07, sag=0.35,
                                                     bottom_crown=0.0, bulge=0.02), 0.25),
            "cin_red", (0, -0.55, 1.41), keep=True)
        # back shell: slab + two wings
        back_box(a, "Shell", -1.05, 1.05, 0.0, 0.42, 0.0, 3.95, "cin_shell", 0.1)
        y, z = bk(0.21, 3.82)
        a.tube("ShellTop", (-1.04, y, z), (1.04, y, z), 0.24, 0.24, "cin_shell", seg=12)
        # stitched rear panel (what the row behind sees), slightly proud of the slab
        back_box(a, "RearPanel", -0.86, 0.86, 0.36, 0.46, 0.55, 3.45, "cin_pad", 0.05, seg=1)
        for sx in (-1, 1):
            xa, xb = sorted((sx * 0.88, sx * 1.05))
            back_box(a, f"Wing{sx}", xa, xb, -0.55, 0.2, 0.15, 3.62, "cin_shell", 0.07, seg=2)
        # back cushion + lumbar bolster (one steam surface), head roll (its own steam surface)
        b = back_soft(a, "CleanBack", 1.8, 2.45, 0.44, -0.18, 1.85, "cin_red", 0.16, (2, 3, 1), 0.08, bulge=0.015)
        y, z = bk(-0.4, 1.15)
        lum = a.tube("CleanBackLumbar", (-0.84, y, z), (0.84, y, z), 0.17, 0.17, "cin_red", seg=10, cap_round=0.5,
                     keep=True)
        join_parts(a, [b, lum])
        y, z = bk(-0.16, 3.5)
        a.tube("CleanHead", (-0.84, y, z), (0.84, y, z), 0.3, 0.3, "cin_red", seg=12, cap_round=0.45)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        hy = -0.55 + 1.75 / 2 - 0.05 - (lo.y + hi.y) / 2   # relative to the pivot (bbox centre in y)
        a.rec["notes"] = (
            "Stadium recliner seat, 2.10 wide: fits between CinemaArmrest dividers at a 2.76 pitch (2.10 + 0.66). "
            "Steam surfaces: CinemaSeat_CleanCushion (seat), CinemaSeat_CleanBack (back cushion + lumbar bolster), "
            "CinemaSeat_CleanHead (head roll). The seat cushion is a separate part that can flip up: hinge line "
            f"along X at y = {hy:+.2f} (back edge of the cushion, + = toward the back) and z = 1.20 above the pivot; "
            "rotate about X so the front lifts, up to ~75 deg. It stays down by default. "
            "CinemaSeat_TextFace = brass seat-number plate on the footrest, 0.52 x 0.2: put a SurfaceGui on its "
            "front face (the model's front / LookVector side) with the number in dark text. Collision Hull.")


# ------------------------------------------------------------------ armrests
def arm_core(a, cup=True):
    a.rbox("Foot", (-0.27, -1.05, 0.0), (0.27, 1.05, 0.16), "black")   # hidden toe kick, no bevel needed
    a.rbox("Panel", (-0.29, -1.2, 0.12), (0.29, 1.24, 2.24), "cin_shell", bev=0.06)
    a.rbox("Pad", (-0.33, -1.31, 2.18), (0.33, 0.64, 2.6), "cin_pad", bev=0.13, seg=2)
    a.rbox("CupBox", (-0.31, 0.56, 2.08), (0.31, 1.31, 2.56), "black", bev=0.09, seg=2)
    for sx in (-1, 1):   # inset side panels (stitched leather) on both faces
        xa, xb = sorted((sx * 0.27, sx * 0.315))
        a.rbox(f"Side{sx}", (xa, -0.95, 0.45), (xb, 0.95, 1.95), "cin_pad", bev=0.03)
    # cup well (open, black) with a brass ring round the rim
    cy, top = 0.95, 2.67
    a.lathe("Cup", [(0.0, 2.26), (0.235, 2.26), (0.235, top - 0.02), (0.27, top - 0.02), (0.27, 2.3),
                    (0.0, 2.3)], "black", seg=12, loc=(0, cy, 0))
    ring = [(0.25 + 0.035 * math.cos(t), top + 0.025 * math.sin(t)) for t in
            (math.tau * (k + 0.5) / 4 for k in range(4))]
    a.lathe("Ring", ring, "brass", seg=16, loc=(0, cy, 0), closed=True)


def armrest(lib, name="CinemaArmrest"):
    with lib.asset(name, category="CinemaAuditorium", collision="Box",
                   notes="Armrest divider between two CinemaSeats (22 per row incl. ends: use CinemaArmrestEnd / "
                         "CinemaArmrestEndR at the row ends). Padded arm pad at the front, cup holder with a brass "
                         "ring at the back. Seats sit 1.38 either side of its centre (2.76 pitch).") as a:
        arm_core(a)


def armrest_end(lib, name, side):
    """side = -1: aisle face on -X; +1: aisle face on +X."""
    with lib.asset(name, category="CinemaAuditorium", collision="Box") as a:
        arm_core(a)
        s = side
        xa, xb = sorted((s * 0.27, s * 0.34))
        a.rbox("EndPanel", (xa, -1.22, 0.1), (xb, 1.28, 2.28), "cin_shell", bev=0.035, seg=2)
        # brass edge strip down the front edge of the end panel
        xa, xb = sorted((s * 0.3, s * 0.355))
        a.rbox("Trim", (xa, -1.25, 0.14), (xb, -1.15, 2.2), "brass", bev=0.02)
        # aisle light: black housing with an amber lens, low down near the floor
        xa, xb = sorted((s * 0.32, s * 0.38))
        a.rbox("LightBox", (xa, -0.75, 0.2), (xb, 0.35, 0.5), "black", bev=0.025)
        xa, xb = sorted((s * 0.37, s * 0.395))
        a.rbox("Lens", (xa, -0.66, 0.28), (xb, 0.26, 0.42), "cin_amber", bev=0.01)
        no_collide(a, "Lens", "LightBox", "Trim")
        a.light("Lens", brightness=0.2, range_=6, color="FFB060")
        face = "-X (the left as you stand in front of the row)" if s < 0 else "+X (the right as you stand in front"
        if s > 0:
            face += " of the row)"
        a.rec["notes"] = (
            f"Row-end armrest: the aisle face is on {face}, finished end panel with a brass front edge and a low "
            "amber aisle light (soft PointLight 0.2, range 6 on the Lens). Mount a CinemaRowPlate on the aisle "
            "face, centred 0.55 toward the front from the middle and 1.55 above the pivot. Seat on the other side "
            "at 1.38 from its centre. Use CinemaArmrestEnd at one end of a row and CinemaArmrestEndR at the other.")


# ------------------------------------------------------------------ CinemaRowPlate
def row_plate(lib, name="CinemaRowPlate"):
    with lib.asset(name, category="CinemaAuditorium", collision="Box", pivot="wall",
                   notes="Brass row-letter plate 0.6 x 0.6, wall pivot (back centre). Mount on the aisle face of "
                         "CinemaArmrestEnd / EndR. CinemaRowPlate_TextFace = the dark field (0.42 x 0.42): put a "
                         "SurfaceGui on its front face with the row letter (A-H) in gold. Non-colliding.") as a:
        a.rbox("Plate", (-0.3, -0.05, 0.0), (0.3, 0.0, 0.6), "brass", bev=0.02)
        for i, (lo, hi) in enumerate((((-0.3, -0.09, 0.0), (0.3, -0.04, 0.07)),
                                      ((-0.3, -0.09, 0.53), (0.3, -0.04, 0.6)),
                                      ((-0.3, -0.09, 0.06), (-0.23, -0.04, 0.54)),
                                      ((0.23, -0.09, 0.06), (0.3, -0.04, 0.54)))):
            a.rbox(f"Rim{i}", lo, hi, "brass", bev=0.02)
        a.rbox("TextFace", (-0.235, -0.07, 0.065), (0.235, -0.045, 0.535), "cin_plate_dk", bev=0.008, keep=True)
        for z in (0.035, 0.565):
            a.lathe(f"Screw{z}", [(0.0, -0.09), (0.025, -0.09), (0.022, -0.1), (0.0, -0.105)], "brass", seg=8,
                    loc=(0, 0, z), rot=(R(-90), 0, 0))
        no_collide(a)


# ------------------------------------------------------------------ CinemaWheelchairBay
def flat(a, role, pts, z0, z1, swatch):
    """Flat floor-paint shape: (x, y) polygon extruded from z0 to z1 (no bevel: it is 0.01-0.02 thick)."""
    bm = bmesh.new()
    A = [bm.verts.new((x, y, z0)) for x, y in pts]
    B = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(A)
    bm.faces.new(list(reversed(B)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], ngon_method="EAR_CLIP")
    return a._finish(role, bm, swatch, smooth=False)


def strip(p0, p1, w):
    """Rectangle of width w along p0 -> p1."""
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / L * w / 2, (x1 - x0) / L * w / 2
    return [(x0 + nx, y0 + ny), (x0 - nx, y0 - ny), (x1 - nx, y1 - ny), (x1 + nx, y1 + ny)]


def wheelchair_bay(lib, name="CinemaWheelchairBay", W=4.5, D=6.9):
    with lib.asset(name, category="CinemaAuditorium", collision="Box") as a:
        hw, hd, s = W / 2, D / 2, 0.22
        blue, white = "cinx_bay_blue", "paint_w"
        # outline: four strips, corners overlapped
        for k, (lo, hi) in enumerate((((-hw, -hd), (hw, -hd + s)), ((-hw, hd - s), (hw, hd)),
                                      ((-hw, -hd), (-hw + s, hd)), ((hw - s, -hd), (hw, hd)))):
            flat(a, f"Edge{k}", [(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])], 0.0, 0.02, blue)
        # blue square with the white symbol (symbol 'up' = +Y: reads upright from the front)
        q = 1.3
        flat(a, "Square", [(-q, -q), (q, -q), (q, q), (-q, q)], 0.0, 0.02, blue)
        S = 1.0
        head = [(-0.12 * S + 0.17 * math.cos(math.tau * k / 10), 0.82 * S + 0.17 * math.sin(math.tau * k / 10))
                for k in range(10)]
        flat(a, "Head", head, 0.015, 0.03, white)
        flat(a, "Torso", strip((-0.2, 0.58), (-0.28, -0.12), 0.2), 0.015, 0.03, white)
        flat(a, "Arm", strip((-0.24, 0.3), (0.22, 0.3), 0.14), 0.015, 0.03, white)
        flat(a, "Seat", strip((-0.36, -0.12), (0.38, -0.12), 0.18), 0.015, 0.03, white)
        flat(a, "Leg", strip((0.32, -0.15), (0.6, -0.78), 0.17), 0.015, 0.03, white)
        flat(a, "Foot", strip((0.52, -0.78), (0.8, -0.78), 0.14), 0.015, 0.03, white)
        # wheel: open ring from 120 deg round the bottom to 30 deg (gap where the seat meets it)
        cx, cy, ro, ri = -0.22, -0.4, 0.66, 0.5
        angs = [R(120 + 270 * k / 12) for k in range(13)]
        ring = [(cx + ro * math.cos(t), cy + ro * math.sin(t)) for t in angs] + \
               [(cx + ri * math.cos(t), cy + ri * math.sin(t)) for t in reversed(angs)]
        flat(a, "Wheel", ring, 0.015, 0.03, white)
        no_collide(a)
        a.rec["notes"] = (
            f"Wheelchair space floor marking, {W} x {D} x 0.03: blue painted outline (0.22 wide) and a 2.6 blue square "
            "with the white access symbol. Lay it flat on the floor/tread (pivot = bottom centre); the symbol reads "
            "upright from the front (-Y side), so face the front toward the aisle. Non-colliding, no texture.")


if __name__ == "__main__":
    lib = Library("gen_cinema_seats")
    seat(lib)
    armrest(lib)
    armrest_end(lib, "CinemaArmrestEnd", -1)
    armrest_end(lib, "CinemaArmrestEndR", 1)
    row_plate(lib)
    wheelchair_bay(lib)
    lib.finish()
