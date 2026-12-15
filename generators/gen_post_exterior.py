"""Post office exterior and street: collection boxes, mailboxes, flagpole, signs, clock, street furniture, entry.

Brief
- Generic small-town post office, seen from the street and the car park (3-30 studs away). Style A clean
  realistic, plain blue / red / white only: no real postal service names, logos or eagles. Signs read
  "POST OFFICE", zip "12345", "PACKAGES", "HOURS", cornerstone "1936" (all made up / generic).
- Scale: 1 stud = 0.28 m, avatar ~5. Collection box ~2.5 x 3.1 x 5.2, flagpole 34, entrance rise 1.8 (3 x 0.6).
- Silhouettes: collection box = arched blue box on four short legs with a tilted pull-down chute; CBU = beige
  cabinet with a grid of doors on a narrow pedestal; flagpole = tall tapered pole with a waving striped flag
  over an octagonal planter; bench = slatted wood on black cast frames.
- Moving parts are kept separate (keep=True) with hinge notes: chute / hopper doors, access doors, CBU and
  apartment doors, mailbox doors and flags, wall-mailbox lid, the flag on the pole.
- Pivots: bottom centre, front -Y. Wall-mounted pieces (signs, plates, clock, light, wall mailbox, apartment
  bank, cornerstone, plaque, decal) use pivot="wall": back face on y = 0, standing out toward -Y; the Studio
  pivot is the centre of the back face.
- Budgets: small decor <= 600, furniture <= 2,500, hero props <= 4,000.

Assets
  PostCollectionBox, PostCollectionBoxDriveUp, PostClusterBoxUnit, PostMailboxPostFlagUp / FlagDown,
  PostBrickColumnMailbox, PostWallMailbox, PostApartmentMailboxBank, PostPackageDropBox, PostFlagpole,
  PostBuildingSign, PostBuildingLetters, PostZipPlate, PostHoursSign, PostHoursDecal, PostWallClock,
  PostBikeRack, PostBench, PostTrashCan, PostEntranceRamp, PostEntranceSteps, PostBollard, PostEntranceLight,
  PostCornerstone, PostDedicationPlaque
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R, bbox, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_bath import join_parts, no_collide  # noqa: E402
from gen_street import prism as xprism, hull  # noqa: E402
import gen_cinema_signs as signs  # noqa: E402
from gen_cinema_signs import deco_text, face_frame  # noqa: E402

PALETTE.update({
    "pe_cbu": ("C9C2B2", 0.45, 0.0, "SmoothPlastic", 0),      # cluster box unit, powder-coated beige
    "pe_cbu_dk": ("8F8878", 0.5, 0.0, "SmoothPlastic", 0),    # CBU pedestal / base / roof shadow
    "pe_bronze": ("5A4630", 0.4, 0.7, "SmoothPlastic", 0),    # dedication plaque field
})

CAT = "PostExterior"

# extra glyphs for the deco letter builder (same unit-box stroke format as gen_cinema_signs.GLYPHS)
signs.GLYPHS.update({
    "A": (1.05, [[(0, 0), (0.5, 1), (1, 0)], [(0.2, 0.36), (0.8, 0.36)]]),
    "F": (0.82, [[(1, 1), (0, 1), (0, 0)], [(0, 0.52), (0.75, 0.52)]]),
    "H": (1.0, [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, 0.52), (1, 0.52)]]),
    "L": (0.8, [[(0, 1), (0, 0), (1, 0)]]),
    "P": (0.95, [[(0, 0), (0, 1), (0.74, 1), (1, 0.82), (1, 0.62), (0.74, 0.44), (0, 0.44)]]),
    "U": (1.0, [[(0, 1), (0, 0.22), (0.25, 0), (0.75, 0), (1, 0.22), (1, 1)]]),
    "2": (0.85, [[(0, 0.8), (0.22, 1), (0.78, 1), (1, 0.8), (1, 0.62), (0, 0), (1, 0)]]),
    "3": (0.85, [[(0, 1), (1, 1), (0.42, 0.56), (0.78, 0.56), (1, 0.38), (1, 0.2), (0.78, 0), (0, 0)]]),
    "4": (0.9, [[(0.78, 0), (0.78, 1), (0, 0.32), (1, 0.32)]]),
    "5": (0.85, [[(1, 1), (0.04, 1), (0, 0.56), (0.76, 0.58), (1, 0.4), (1, 0.18), (0.78, 0), (0, 0)]]),
    "6": (0.85, [[(0.95, 1), (0.3, 1), (0, 0.7), (0, 0.2), (0.22, 0), (0.78, 0), (1, 0.2), (1, 0.4),
                  (0.78, 0.58), (0, 0.58)]]),
    "9": (0.85, [[(1, 0.44), (0.22, 0.44), (0, 0.62), (0, 0.8), (0.22, 1), (0.78, 1), (1, 0.8), (1, 0.3),
                  (0.7, 0), (0.05, 0)]]),
})


# ------------------------------------------------------------------ helpers
def arch(w, rect, zb, n=12):
    """(x, z) outline of a box with straight sides `rect` tall and a half-round top of radius w."""
    pts = [(-w, 0), (w, 0), (w, rect)]
    pts += [(w * math.cos(math.pi * k / n), rect + w * math.sin(math.pi * k / n)) for k in range(1, n)]
    pts += [(-w, rect)]
    return [(x, z + zb) for x, z in pts]


def tilt(c, ang, local):
    """Point `local` in a frame centred at c and rotated by ang (radians) about X."""
    return Vector(c) + Euler((ang, 0, 0)).to_matrix() @ Vector(local)


def plate_lines(a, role, x0, x1, z0, z1, y, rows, swatch, t=0.03, short=None):
    """Rows of thin raised bars standing in for small printed text (front face at y, toward -Y)."""
    h = (z1 - z0) / rows
    for i in range(rows):
        zc = z1 - h * (i + 0.5)
        L = (x1 - x0) * (short[i % len(short)] if short else 1.0)
        a.rbox(f"{role}{i}", (x0, y - t, zc - h * 0.18), (x0 + L, y + 0.01, zc + h * 0.18), swatch, bev=0.005)


def chute(a, cx, cz, w, h, yfront, ang, swatch, frame_sw, role="ChuteDoor"):
    """Pull-down chute: a hood frame on the front face and a tilted door (kept) with a handle bar.
    Returns (hinge point, door object)."""
    a.rbox(role + "Hood", (cx - w / 2 - 0.1, yfront - 0.12, cz - h / 2 - 0.1), (cx + w / 2 + 0.1, yfront + 0.06,
           cz + h / 2 + 0.1), frame_sw, bev=0.03)
    c = (cx, yfront - 0.17, cz)
    dr = a.rbox(role, (c[0] - w / 2, c[1] - 0.03, c[2] - h / 2), (c[0] + w / 2, c[1] + 0.03, c[2] + h / 2), swatch,
                bev=0.02, rot=(ang, 0, 0), keep=True)
    # handle: a bar along X near the top edge on two standoffs, same swatch (joined into the door)
    hp = [dr]
    p0 = tilt(c, ang, (0, -0.03, h / 2 - 0.12))
    p1 = tilt(c, ang, (0, -0.17, h / 2 - 0.12))
    for s in (-1, 1):
        hp.append(a.tube(role + f"Stand{s}", (p0.x + s * w * 0.32, p0.y, p0.z), (p1.x + s * w * 0.32, p1.y, p1.z),
                         0.035, 0.035, swatch, seg=6, keep=True))
    hp.append(a.tube(role + "Bar", (p1.x - w * 0.36, p1.y, p1.z), (p1.x + w * 0.36, p1.y, p1.z), 0.05, 0.05, swatch,
                     seg=8, cap_round=0.5, keep=True))
    join_parts(a, hp)
    hinge = tilt(c, ang, (0, 0, -h / 2))
    return hinge, dr


def pickup_plate(a, cx, cz, w, h, yfront, role="PickupPlate"):
    """Framed white pickup-times plate with printed rows."""
    a.rbox(role + "Frame", (cx - w / 2, yfront - 0.05, cz - h / 2), (cx + w / 2, yfront + 0.02, cz + h / 2), "steel",
           bev=0.015)
    a.rbox(role, (cx - w / 2 + 0.05, yfront - 0.07, cz - h / 2 + 0.05), (cx + w / 2 - 0.05, yfront - 0.03,
           cz + h / 2 - 0.05), "post_white", bev=0.01)
    a.rbox(role + "Head", (cx - w / 2 + 0.05, yfront - 0.08, cz + h / 2 - 0.17), (cx + w / 2 - 0.05, yfront - 0.05,
           cz + h / 2 - 0.05), "post_red", bev=0.005)
    plate_lines(a, role + "Line", cx - w / 2 + 0.12, cx + w / 2 - 0.12, cz - h / 2 + 0.08, cz + h / 2 - 0.2,
                yfront - 0.07, 3, "black", t=0.015, short=(0.9, 0.6, 0.75))


def rel_notes(a, text_fn):
    """Fill notes after building: text_fn(lo, hi, c) with c = bottom centre (pivot) of the asset."""
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    a.rec["notes"] = text_fn(lo, hi, c)


def fmt(v):
    return f"({v[0]:+.2f}, {v[1]:+.2f}, {v[2]:+.2f})"


# ------------------------------------------------------------------ PostCollectionBox
def collection_box(lib, name="PostCollectionBox"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        w, zb, rect, D = 1.25, 0.9, 3.0, 1.55
        yf = -D
        a.rbox("Pan", (-1.17, -D + 0.1, zb - 0.16), (1.17, D - 0.1, zb + 0.05), "post_blue_dk", bev=0.03)
        xprism(a, "Body", arch(w, rect, zb), "y", -D, D, "post_blue", bev=0.05)
        # legs with foot plates
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * 0.95, sy * (D - 0.35)
                a.rbox(f"Leg{sx}{sy}", (x - 0.12, y - 0.12, 0.05), (x + 0.12, y + 0.12, zb - 0.05), "post_blue_dk",
                       bev=0.03)
                a.rbox(f"Foot{sx}{sy}", (x - 0.24, y - 0.24, 0.0), (x + 0.24, y + 0.24, 0.07), "post_blue_dk",
                       bev=0.02)
                a.tube(f"Bolt{sx}{sy}", (x + 0.16 * sx, y + 0.16 * sy, 0.05), (x + 0.16 * sx, y + 0.16 * sy, 0.12),
                       0.04, 0.04, "steel_dk", seg=6)
        # access door (lower front, hinged on the -X edge) + lock
        ad = a.rbox("AccessDoor", (-0.95, yf - 0.06, zb + 0.18), (0.95, yf + 0.02, zb + 1.7), "post_blue", bev=0.03,
                    keep=True)
        lk = a.tube("AccessLock", (0.7, yf - 0.04, zb + 1.45), (0.7, yf - 0.13, zb + 1.45), 0.08, 0.07, "steel", seg=10,
                    keep=True)
        pickup_plate(a, 0.0, zb + 2.08, 1.15, 0.6, yf)
        hinge, _dr = chute(a, 0.0, zb + 2.95, 1.6, 0.72, yf, R(-12), "post_blue", "post_blue_dk")
        # side panels (white, red and blue bands; no lettering)
        for sx in (-1, 1):
            x0, x1 = (w - 0.01, w + 0.04) if sx > 0 else (-w - 0.04, -w + 0.01)
            a.rbox(f"SidePanel{sx}", (x0, -0.95, zb + 1.3), (x1, 0.95, zb + 2.6), "post_white", bev=0.015)
            xa, xb = (w + 0.03, w + 0.06) if sx > 0 else (-w - 0.06, -w - 0.03)
            a.rbox(f"SideRed{sx}", (xa, -0.85, zb + 1.95), (xb, 0.85, zb + 2.1), "post_red", bev=0.008)
            a.rbox(f"SideBlue{sx}", (xa, -0.85, zb + 1.72), (xb, 0.85, zb + 1.85), "post_blue_dk", bev=0.008)
        no_collide(a, "AccessLock", "ChuteDoor")
        rel_notes(a, lambda lo, hi, c: (
            f"Curbside blue collection box {hi.x - lo.x:.1f} x {hi.y - lo.y:.1f} x {hi.z - lo.z:.1f}, arched top, four "
            f"legs. Front (-Y) = sidewalk side. {name}_ChuteDoor (moving, non-colliding): hinge along X at "
            f"{fmt(hinge - c)} from the pivot (its bottom edge); rotate about X so the top swings toward -Y, ~45 deg "
            f"(pull-down). {name}_AccessDoor + {name}_AccessLock (move together): hinge along Z on the -X edge at "
            f"x {-0.95 - c.x:+.2f}, y {yf - c.y:+.2f}; swings toward -Y. PickupPlate = white plate for a SurfaceGui."))


# ------------------------------------------------------------------ PostCollectionBoxDriveUp
def collection_box_driveup(lib, name="PostCollectionBoxDriveUp"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        w, zb, rect, D = 0.95, 3.0, 1.15, 0.9
        a.rbox("BasePlate", (-0.65, -0.65, 0.0), (0.65, 0.65, 0.08), "post_blue_dk", bev=0.02)
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.tube(f"Bolt{sx}{sy}", (sx * 0.48, sy * 0.48, 0.05), (sx * 0.48, sy * 0.48, 0.16), 0.05, 0.05,
                       "steel_dk", seg=6)
        a.rbox("Post", (-0.21, -0.21, 0.06), (0.21, 0.21, zb - 0.1), "post_blue_dk", bev=0.04)
        for k, (sx, sy) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):   # gussets at the foot
            if sx:
                pts = [(sx * 0.18, y, z) for y in (-0.03, 0.03) for z in (0.07, 0.6)] + \
                      [(sx * 0.55, y, 0.07) for y in (-0.03, 0.03)]
            else:
                pts = [(x, sy * 0.18, z) for x in (-0.03, 0.03) for z in (0.07, 0.6)] + \
                      [(x, sy * 0.55, 0.07) for x in (-0.03, 0.03)]
            hull(a, f"Gusset{k}", pts, "post_blue_dk")
        a.rbox("Collar", (-0.34, -0.34, zb - 0.32), (0.34, 0.34, zb + 0.05), "post_blue_dk", bev=0.04)
        a.rbox("Pan", (-0.9, -D + 0.05, zb - 0.08), (0.9, D - 0.05, zb + 0.05), "post_blue_dk", bev=0.03)
        xprism(a, "Body", arch(w, rect, zb), "y", -D, D, "post_blue", bev=0.05)
        # extended chute toward the driver (-Y), rising slightly
        sn = [(-D + 0.1, zb + 0.35), (-D - 1.0, zb + 0.5), (-D - 1.0, zb + 1.32), (-D + 0.1, zb + 1.32)]
        xprism(a, "Snout", sn, "x", -0.7, 0.7, "post_blue", bev=0.04)
        a.rbox("SnoutLip", (-0.74, -D - 1.08, zb + 0.44), (0.74, -D - 0.98, zb + 1.38), "post_blue_dk", bev=0.03)
        c = (0.0, -D - 1.1, zb + 0.91)
        dr = a.rbox("ChuteDoor", (-0.58, c[1] - 0.03, c[2] - 0.36), (0.58, c[1] + 0.03, c[2] + 0.36), "post_blue",
                    bev=0.02, keep=True)
        hp = [dr]
        for s in (-1, 1):
            hp.append(a.tube(f"HandleStand{s}", (s * 0.3, c[1] - 0.02, c[2] + 0.2), (s * 0.3, c[1] - 0.16, c[2] + 0.2),
                             0.035, 0.035, "post_blue", seg=6, keep=True))
        hp.append(a.tube("HandleBar", (-0.36, c[1] - 0.16, c[2] + 0.2), (0.36, c[1] - 0.16, c[2] + 0.2), 0.05, 0.05,
                         "post_blue", seg=8, cap_round=0.5, keep=True))
        join_parts(a, hp)
        # side bands
        for sx in (-1, 1):
            xa, xb = (w - 0.01, w + 0.03) if sx > 0 else (-w - 0.03, -w + 0.01)
            a.rbox(f"SideRed{sx}", (xa, -0.6, zb + 0.75), (xb, 0.6, zb + 0.88), "post_red", bev=0.008)
            a.rbox(f"SideWhite{sx}", (xa, -0.6, zb + 0.5), (xb, 0.6, zb + 0.7), "post_white", bev=0.008)
        no_collide(a, "ChuteDoor")
        hinge = Vector((0, c[1], c[2] - 0.36))
        rel_notes(a, lambda lo, hi, cc: (
            f"Drive-up collection box on a square post, chute mouth ~{c[2]:.1f} up (car window height), facing -Y "
            f"(the driver). {name}_ChuteDoor (moving, non-colliding): hinge along X at {fmt(hinge - cc)} from the "
            f"pivot; rotate about X, top toward -Y, ~45 deg. Place with -Y toward the drive lane, ~1.5 from the curb."))


# ------------------------------------------------------------------ PostClusterBoxUnit
def cluster_box(lib, name="PostClusterBoxUnit"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        W, D, z0, z1 = 3.7, 2.1, 2.25, 6.0
        hx, hy = W / 2, D / 2
        # pedestal + base flange
        a.rbox("Flange", (-1.45, -0.95, 0.0), (1.45, 0.95, 0.14), "pe_cbu_dk", bev=0.03)
        a.rbox("Pedestal", (-1.2, -0.7, 0.1), (1.2, 0.7, z0 + 0.05), "pe_cbu_dk", bev=0.04, seg=2)
        a.rbox("PedestalPanel", (-1.0, -0.74, 0.4), (1.0, -0.66, z0 - 0.3), "pe_cbu_dk", bev=0.02)
        # cabinet
        a.rbox("Cabinet", (-hx, -hy, z0), (hx, hy, z1), "pe_cbu", bev=0.05, seg=2)
        a.rbox("Plinth", (-hx - 0.05, -hy - 0.05, z0 - 0.02), (hx + 0.05, hy + 0.05, z0 + 0.12), "pe_cbu_dk", bev=0.03)
        # hipped roof cap
        e = 0.18
        hull(a, "Roof", [(x, y, z1 - 0.02) for x in (-hx - e, hx + e) for y in (-hy - e, hy + e)] +
             [(x, y, z1 + 0.12) for x in (-hx - e, hx + e) for y in (-hy - e, hy + e)] +
             [(x, y, z1 + 0.5) for x in (-hx + 0.6, hx - 0.6) for y in (-0.15, 0.15)], "pe_cbu_dk")
        # front: recessed door field
        yf = -hy
        a.rbox("Field", (-hx + 0.12, yf - 0.03, z0 + 0.2), (hx - 0.12, yf + 0.02, z1 - 0.15), "pe_cbu_dk", bev=0.01)
        cols, rows = 3, 4
        gx, gz = 0.05, 0.05
        fx0, fx1 = -hx + 0.16, hx - 0.16
        cw = (fx1 - fx0 - gx * (cols - 1)) / cols
        zt = z1 - 0.19
        zc0 = z0 + 1.55
        rh = (zt - zc0 - gz * (rows - 1)) / rows
        n = 0
        door_notes = []
        for r in range(rows):
            for cix in range(cols):
                n += 1
                x0 = fx0 + cix * (cw + gx)
                za = zt - (r + 1) * rh - r * gz
                d = a.rbox(f"Door{n:02d}", (x0, yf - 0.08, za), (x0 + cw, yf - 0.02, za + rh), "pe_cbu", bev=0.02,
                           keep=True)
                a.tube(f"Lock{n:02d}", (x0 + cw - 0.16, yf - 0.06, za + rh / 2), (x0 + cw - 0.16, yf - 0.13, za + rh / 2),
                       0.06, 0.055, "steel", seg=8, keep=True)
                # number tab (raised strip at the top-left of the door, same swatch: joined)
                tab = a.rbox(f"Door{n:02d}Tab", (x0 + 0.1, yf - 0.1, za + rh - 0.16), (x0 + 0.42, yf - 0.07,
                             za + rh - 0.07), "pe_cbu", bev=0.008, keep=True)
                join_parts(a, [d, tab])
        # parcel lockers + outgoing slot
        pw = 1.35
        for k, x0 in enumerate((fx0, fx1 - pw)):
            za, zb_ = z0 + 0.25, zc0 - 0.06
            a.rbox(f"ParcelDoor{k + 1}", (x0, yf - 0.08, za), (x0 + pw, yf - 0.02, zb_), "pe_cbu", bev=0.02, keep=True)
            lx = x0 + pw - 0.18 if k == 0 else x0 + 0.18
            a.tube(f"ParcelLock{k + 1}", (lx, yf - 0.06, (za + zb_) / 2), (lx, yf - 0.13, (za + zb_) / 2), 0.07, 0.065,
                   "steel", seg=8, keep=True)
        sx0, sx1 = fx0 + pw + 0.06, fx1 - pw - 0.06
        a.rbox("OutgoingPanel", (sx0, yf - 0.07, z0 + 0.25), (sx1, yf - 0.02, zc0 - 0.06), "pe_cbu", bev=0.02)
        a.rbox("OutgoingSlotRim", (sx0 + 0.08, yf - 0.11, zc0 - 0.5), (sx1 - 0.08, yf - 0.05, zc0 - 0.3), "steel",
               bev=0.015)
        a.rbox("OutgoingSlot", (sx0 + 0.13, yf - 0.115, zc0 - 0.46), (sx1 - 0.13, yf - 0.1, zc0 - 0.34), "black",
               bev=0.004)
        a.rbox("OutgoingLabel", (sx0 + 0.1, yf - 0.09, zc0 - 0.85), (sx1 - 0.1, yf - 0.06, zc0 - 0.6), "post_blue",
               bev=0.008)
        # rear: master loading door outline (plain panel) + lock
        a.rbox("RearPanel", (-hx + 0.15, hy - 0.02, z0 + 0.2), (hx - 0.15, hy + 0.04, z1 - 0.15), "pe_cbu", bev=0.02)
        a.tube("RearLock", (0, hy + 0.03, z0 + 2.2), (0, hy + 0.12, z0 + 2.2), 0.09, 0.08, "steel", seg=10)
        no_collide(a, *[f"Lock{i:02d}" for i in range(1, 13)], "ParcelLock1", "ParcelLock2")
        rel_notes(a, lambda lo, hi, c: (
            f"Pedestal cluster box unit (neighbourhood mailbox) {hi.x - lo.x:.1f} x {hi.y - lo.y:.1f} x "
            f"{hi.z - lo.z:.1f}: 12 customer doors (Door01-12, 3 across x 4 rows, top-left first), 2 parcel lockers "
            f"(ParcelDoor1 left, ParcelDoor2 right) and an outgoing mail slot. Every door is kept, with its lock "
            f"(LockNN / ParcelLockN, non-colliding) moving with it. Customer doors and ParcelDoor1 hinge on their -X "
            f"edge, ParcelDoor2 on its +X edge; all swing toward -Y about Z. Door fronts at y {yf - 0.08 - c.y:+.2f} "
            f"from the pivot. Rear = master loading door (fixed)."))


# ------------------------------------------------------------------ PostMailboxPost (flag up / down)
def mailbox_post(lib, name, flag_up):
    with lib.asset(name, category=CAT, collision="Box") as a:
        w, zb, rect, ln = 0.55, 3.75, 0.5, 1.0     # half width, box bottom, straight side, half length
        yb = -0.3                                  # box centre y (post behind it at +Y)
        py = 1.25                                  # post centre y
        # post: painted 4x4 with a cantilever arm and a diagonal brace
        a.rbox("Post", (-0.25, py - 0.25, 0.0), (0.25, py + 0.25, zb + 0.55), "post_white", bev=0.05, seg=2)
        hull(a, "PostCap", [(x, y, zb + 0.5) for x in (-0.31, 0.31) for y in (py - 0.31, py + 0.31)] +
             [(x, y, zb + 0.62) for x in (-0.31, 0.31) for y in (py - 0.31, py + 0.31)] +
             [(0, py, zb + 0.82)], "post_white")
        a.rbox("Arm", (-0.2, yb - ln + 0.1, zb - 0.42), (0.2, py + 0.22, zb - 0.06), "post_white", bev=0.04, seg=2)
        p0, p1 = Vector((0, py - 0.15, zb - 1.6)), Vector((0, yb + 0.15, zb - 0.3))
        dv = p1 - p0
        c, Lb = (p0 + p1) / 2, dv.length
        a.rbox("Brace", (-0.14, c.y - 0.12, c.z - Lb / 2), (0.14, c.y + 0.12, c.z + Lb / 2), "post_white", bev=0.03,
               rot=(math.atan2(-dv.y, dv.z), 0, 0))
        a.rbox("MountBoard", (-0.42, yb - ln + 0.15, zb - 0.1), (0.42, yb + ln - 0.1, zb + 0.02), "post_white",
               bev=0.03)
        # galvanised box with a pocketed front
        arc = arch(w, rect, zb)

        def pocket(bm):
            f = max((f for f in bm.faces if f.normal.y < -0.9), key=lambda f: f.calc_area())
            bmesh.ops.inset_region(bm, faces=[f], thickness=0.06, depth=0)
            ext = bmesh.ops.extrude_face_region(bm, geom=[f])
            bmesh.ops.translate(bm, vec=(0, 1.8, 0), verts=[g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

        xprism(a, "Body", arc, "y", yb - ln, yb + ln, "steel", bev=0.04, post=pocket)
        for k, y in enumerate((yb - 0.55, yb, yb + 0.55)):   # rolled ribs
            xprism(a, f"Rib{k}", arch(w + 0.025, rect + 0.025, zb - 0.025), "y", y - 0.04, y + 0.04, "steel", bev=0.015)
        a.rbox("BackCap", (-w + 0.02, yb + ln - 0.04, zb + 0.02), (w - 0.02, yb + ln + 0.03, zb + rect), "steel",
               bev=0.02)
        dr = xprism(a, "Door", arch(w + 0.02, rect + 0.02, zb - 0.02), "y", yb - ln - 0.08, yb - ln + 0.02, "steel", bev=0.03,
                    keep=True)
        tab = a.rbox("DoorTab", (-0.18, yb - ln - 0.2, zb + rect + 0.25), (0.18, yb - ln - 0.06, zb + rect + 0.33),
                     "steel", bev=0.02, keep=True)
        join_parts(a, [dr, tab])
        # red flag on the +X side: pin near the back, arm points up (raised) or forward toward -Y (down)
        pin = Vector((w + 0.02, yb + 0.55, zb + 0.4))
        a.tube("FlagPin", (w - 0.06, pin.y, pin.z), (w + 0.2, pin.y, pin.z), 0.09, 0.09, "steel_dk", seg=10)
        x0, x1 = w + 0.08, w + 0.18
        if flag_up:
            arm = a.rbox("Flag", (x0, pin.y - 0.07, pin.z - 0.12), (x1, pin.y + 0.07, pin.z + 1.15), "mail_flag",
                         bev=0.03, keep=True)
            pl = a.rbox("FlagPlate", (x0, pin.y - 0.6, pin.z + 0.68), (x1, pin.y + 0.07, pin.z + 1.15), "mail_flag",
                        bev=0.03, keep=True)
        else:
            arm = a.rbox("Flag", (x0, pin.y - 1.15, pin.z - 0.07), (x1, pin.y + 0.12, pin.z + 0.07), "mail_flag",
                         bev=0.03, keep=True)
            pl = a.rbox("FlagPlate", (x0, pin.y - 1.15, pin.z - 0.6), (x1, pin.y - 0.68, pin.z + 0.07), "mail_flag",
                        bev=0.03, keep=True)
        join_parts(a, [arm, pl])
        # house number on the post (brass digits on a small plate)
        a.rbox("NumberPlate", (-0.22, py - 0.29, zb - 1.32), (0.22, py - 0.22, zb - 0.68), "post_blue", bev=0.02)
        deco_text(a, "Number", "123", 0.42, "brass", face_frame("-Y", (0.0, py - 0.285, zb - 1.21)), W=0.11, s=0.045,
                  gap=0.025, d=0.03, c=0.008)
        no_collide(a, "Door", "Flag", "FlagPin")
        state = "raised (mail to pick up)" if flag_up else "down"
        rel_notes(a, lambda lo, hi, c: (
            f"Residential curbside mailbox on a painted wood post with cantilever arm and brace; galvanised steel box, "
            f"red flag {state}. Swap with the {'Down' if flag_up else 'Up'} variant, or rotate {name}_Flag about X at "
            f"the pin {fmt(pin - c)} from the pivot (up = vertical, down = pointing -Y along the box: "
            f"{'+90' if flag_up else '-90'} deg). {name}_Door (moving, non-colliding): hinge along X at "
            f"y {yb - ln - 0.08 - c.y:+.2f}, z {zb - 0.02 - c.z:.2f}; top swings toward -Y ~100 deg. Front (-Y) = "
            f"street. Differs from MailboxA (black box, teak post)."))


# ------------------------------------------------------------------ PostBrickColumnMailbox
def relief_brick(bm, M, ua, ub, za, zb, d, ch, out):
    """Brick face from the mortar plane (o = 0) out to o = d, front edges chamfered by ch. M(u, o, z) -> world."""
    back = [(ua, za), (ub, za), (ub, zb), (ua, zb)]
    front = [(ua + ch, za + ch), (ub - ch, za + ch), (ub - ch, zb - ch), (ua + ch, zb - ch)]
    vb = [bm.verts.new(M(u, 0.0, z)) for u, z in back]
    vm = [bm.verts.new(M(u, d - ch, z)) for u, z in back]
    vf = [bm.verts.new(M(u, d, z)) for u, z in front]
    fs = []
    for i in range(4):
        j = (i + 1) % 4
        fs.append(bm.faces.new((vb[i], vb[j], vm[j], vm[i])))
        fs.append(bm.faces.new((vm[i], vm[j], vf[j], vf[i])))
    ff = bm.faces.new(vf)
    fs.append(ff)
    ff.normal_update()
    if ff.normal.dot(out) < 0:
        bmesh.ops.reverse_faces(bm, faces=fs)


def brick_cells(s0, s1, off, L, j, open_ends):
    """Running-bond bricks along s0..s1, the first joint `off` before s0. open_ends: the span ends are corners
    where the end brick runs right to the end (no joint). Slivers merge into their neighbour."""
    cells = []
    x = s0 - off
    while x < s1 - 1e-6:
        cells.append([max(x + j / 2, s0), min(x + L - j / 2, s1)])
        x += L
    if open_ends:
        cells[0][0], cells[-1][1] = s0, s1
    if len(cells) > 1 and cells[0][1] - cells[0][0] < 0.2:
        first = cells.pop(0)
        if open_ends:
            cells[0][0] = first[0]
    if len(cells) > 1 and cells[-1][1] - cells[-1][0] < 0.2:
        last = cells.pop()
        if open_ends:
            cells[-1][1] = last[1]
    return [tuple(c) for c in cells if c[1] - c[0] > 0.1]


def brick_column(lib, name="PostBrickColumnMailbox"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        Wc, zf, zt = 2.6, 0.2, 4.6
        h = Wc / 2
        d, ch, j = 0.06, 0.025, 0.07
        L = 0.94
        courses = 12
        m = (zt - zf) / courses
        a.rbox("Footing", (-h - 0.15, -h - 0.15, 0.0), (h + 0.15, h + 0.15, zf + 0.02), "concrete", bev=0.04)
        a.rbox("Core", (-h, -h, zf), (h, h, zt + 0.02), "mortar", bev=0.02)
        # openings on the front face (u = x), on course lines: newspaper slot = course 4, arched door from course 7
        zc = lambda k: zf + k * m   # noqa: E731
        slot = (-0.62, 0.62, zc(4), zc(5))
        dz0, dhw = zc(7), 0.62
        dspring = dz0 + 0.62
        door = (-dhw, dhw, dz0, dspring + dhw)

        def door_hw(za, zb_):   # half width of the arched door opening over a course
            if za < dspring:
                return dhw
            return math.sqrt(max(0.0, dhw * dhw - (za - dspring) ** 2))

        holes = [(lambda za, zb_: 0.62, slot[2], slot[3]), (door_hw, door[2], door[3])]
        faces = [  # (M(u, o, z), out, X face?, front face?)
            (lambda u, o, z: Vector((u, -h - o, z)), Vector((0, -1, 0)), True, True),
            (lambda u, o, z: Vector((-u, h + o, z)), Vector((0, 1, 0)), True, False),
            (lambda u, o, z: Vector((h + o, u, z)), Vector((1, 0, 0)), False, False),
            (lambda u, o, z: Vector((-h - o, -u, z)), Vector((-1, 0, 0)), False, False),
        ]
        bm = bmesh.new()
        for k in range(courses):
            za, zb_ = zf + k * m + j / 2, zf + (k + 1) * m - j / 2
            for M, out, xface, front in faces:
                ext = (k % 2 == 0) == xface
                s0, s1 = (-h - d, h + d) if ext else (-h + j, h - j)
                off = (L / 2) if k % 2 else 0.0
                for ua, ub in brick_cells(s0, s1, off + (0.13 if not xface else 0.0), L, j, ext):
                    pieces = [(ua, ub)]
                    if front:
                        for hw_fn, hz0, hz1 in holes:
                            if zb_ > hz0 + 0.01 and za < hz1 - 0.01:
                                hw = hw_fn(za, zb_) + j
                                if hw <= j + 0.02:
                                    continue
                                nxt = []
                                for pa, pb in pieces:
                                    if pb <= -hw or pa >= hw:
                                        nxt.append((pa, pb))
                                        continue
                                    if -hw - pa > 0.14:
                                        nxt.append((pa, -hw))
                                    if pb - hw > 0.14:
                                        nxt.append((hw, pb))
                                pieces = nxt
                    for pa, pb in pieces:
                        relief_brick(bm, M, pa, pb, za, zb_, d, ch, out)
        a._finish("Bricks", bm, "brick", recalc=False)
        # limestone cap: slab + low pyramid
        a.rbox("CapSlab", (-h - 0.18, -h - 0.18, zt), (h + 0.18, h + 0.18, zt + 0.32), "limestone", bev=0.05, seg=2)
        hull(a, "CapTop", [(x, y, zt + 0.3) for x in (-h - 0.05, h + 0.05) for y in (-h - 0.05, h + 0.05)] +
             [(x, y, zt + 0.62) for x in (-0.3, 0.3) for y in (-0.3, 0.3)], "limestone")
        a.rbox("Band", (-h - 0.08, -h - 0.08, zf + 3 * m - 0.03), (h + 0.08, h + 0.08, zf + 3 * m + 0.03),
               "limestone", bev=0.02)
        # mailbox insert: black frame, arched door (kept), lintel sill
        yf = -h - d
        hx0, hx1, hz0, hz1 = door
        a.rbox("DoorSill", (hx0 - 0.15, yf - 0.12, hz0 - 0.22), (hx1 + 0.15, yf + 0.1, hz0 + 0.03), "limestone",
               bev=0.03)
        ww, rr = (hx1 - hx0) / 2, (hx1 - hx0) / 2
        frame_pts = arch(ww + 0.1, (hz1 - hz0) - ww - 0.05, hz0 + 0.03)
        xprism(a, "DoorFrame", frame_pts, "y", yf - 0.05, yf + 0.1, "blk_metal", bev=0.02)
        dr = xprism(a, "Door", arch(ww - 0.04, (hz1 - hz0) - ww - 0.1, hz0 + 0.06), "y", yf - 0.1, yf - 0.04,
                    "blk_metal", bev=0.02, keep=True)
        knob = a.tube("DoorKnob", (0, yf - 0.1, hz0 + 0.55), (0, yf - 0.24, hz0 + 0.55), 0.07, 0.06, "blk_metal",
                      seg=8, cap_round=0.5, keep=True)
        join_parts(a, [dr, knob])
        a.rbox("DoorHinge", (-0.25, yf - 0.12, hz0 + 0.03), (0.25, yf - 0.06, hz0 + 0.1), "blk_metal", bev=0.01)
        # newspaper slot: framed tube mouth
        sx0, sx1, sz0, sz1 = slot
        a.rbox("SlotFrame", (sx0 - 0.04, yf - 0.1, sz0 - 0.04), (sx1 + 0.04, yf + 0.1, sz1 + 0.04), "blk_metal",
               bev=0.03)
        a.rbox("SlotDark", (sx0 + 0.06, yf - 0.105, sz0 + 0.06), (sx1 - 0.06, yf - 0.09, sz1 - 0.06), "black",
               bev=0.005)
        # house number on a stone plaque
        a.rbox("NumberPlaque", (-0.5, yf - 0.06, 0.55), (0.5, yf + 0.02, 1.15), "limestone", bev=0.03)
        deco_text(a, "Number", "123", 0.36, "brass", face_frame("-Y", (0.0, yf - 0.055, 0.67)), W=0.2, s=0.06,
                  gap=0.06, d=0.04, c=0.01)
        no_collide(a, "Door")
        rel_notes(a, lambda lo, hi, c: (
            f"Brick column mailbox {hi.x - lo.x:.1f} x {hi.y - lo.y:.1f} x {hi.z - lo.z:.1f}: running-bond brick "
            f"relief, limestone band and cap, black arched mailbox door and a newspaper slot. {name}_Door (moving, "
            f"non-colliding): hinge along X at its bottom edge, y {yf - 0.1 - c.y:+.2f}, z {hz0 + 0.06 - c.z:.2f}; "
            f"top swings toward -Y ~95 deg. Front (-Y) = street."))


# ------------------------------------------------------------------ PostWallMailbox
def wall_mailbox(lib, name="PostWallMailbox"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        hx, Dp = 0.66, 0.5
        a.rbox("BackPlate", (-hx - 0.06, -0.05, -0.06), (hx + 0.06, 0.0, 1.26), "blk_metal", bev=0.02)
        prof = [(-0.03, 0.0), (-Dp, 0.0), (-Dp, 1.0), (-0.03, 1.16)]
        xprism(a, "Body", prof, "x", -hx, hx, "blk_metal", bev=0.03)
        # lid on the sloped top, hinged at the back
        zU = lambda y: 1.0 + (y + Dp) * 0.16 / (Dp - 0.03)   # noqa: E731  sloped top of the body
        t = 0.05
        yl = -Dp - 0.01
        lid = [(-0.02, zU(-0.02)), (yl, zU(yl)), (yl, zU(yl) - 0.1), (yl - 0.05, zU(yl) - 0.1),
               (yl - 0.05, zU(yl - 0.05) + t), (-0.02, zU(-0.02) + t)]
        ld = xprism(a, "Lid", lid, "x", -hx - 0.04, hx + 0.04, "blk_metal", bev=0.015, keep=True)
        tab = a.rbox("LidTab", (-0.16, -Dp - 0.13, 0.86), (0.16, -Dp - 0.05, 0.93), "blk_metal", bev=0.015, keep=True)
        join_parts(a, [ld, tab])
        hinge = a.tube("Hinge", (-hx + 0.1, -0.04, 1.17), (hx - 0.1, -0.04, 1.17), 0.04, 0.04, "blk_metal", seg=8)
        # embossed front panel with raised brass MAIL
        yf = -Dp
        a.rbox("Panel", (-hx + 0.1, yf - 0.03, 0.12), (hx - 0.1, yf + 0.01, 0.82), "blk_metal", bev=0.02)
        deco_text(a, "Letters", "MAIL", 0.24, "brass", face_frame("-Y", (0.0, yf - 0.025, 0.36)), d=0.025, c=0.006)
        # newspaper hooks under the box
        for sx in (-1, 1):
            x = sx * 0.4
            a.sweep(f"Hook{sx}", [(x, -0.3, 0.03), (x, -0.42, -0.2), (x, -0.62, -0.26), (x, -0.74, -0.12)], 0.03,
                    "blk_metal", res=6)
        no_collide(a)
        a.rec["notes"] = (
            "Wall-mounted house mailbox, black, lift-up lid with brass 'MAIL' on the front and two newspaper hooks "
            f"underneath. Wall pivot (Studio: centre of the back face). {name}_Lid (moving): hinge along X at the "
            "back top edge (Blender y -0.04, z 1.17 from the box bottom, i.e. ~0.5 above the pivot centre, 0.04 "
            "out from the wall); rotate about X, front lifts up ~70 deg. Mount with the box bottom ~4 above the "
            "porch floor. Non-colliding.")


# ------------------------------------------------------------------ PostApartmentMailboxBank
def apartment_bank(lib, name="PostApartmentMailboxBank"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        cols, rows = 4, 5
        dw, dh, g = 0.78, 0.56, 0.05
        W = cols * dw + (cols - 1) * g + 0.5
        top_band = 0.62
        H = rows * dh + (rows - 1) * g + 0.25 + top_band + 0.12
        hx = W / 2
        depth = 0.55            # body depth into the wall (+Y)
        yw = 0.0                # wall face plane in the build (flange sits on it)
        # body recessed into the wall, flange on the wall face
        a.rbox("Body", (-hx + 0.12, yw - 0.02, 0.12), (hx - 0.12, yw + depth, H - 0.12), "steel_dk", bev=0.02)
        a.rbox("Flange", (-hx, yw - 0.1, 0.0), (hx, yw + 0.01, H), "steel", bev=0.03, seg=2)
        a.rbox("Field", (-hx + 0.15, yw - 0.13, 0.15), (hx - 0.15, yw - 0.08, H - 0.15), "steel_dk", bev=0.01)
        x0 = -hx + 0.25
        z_top = H - 0.15 - top_band
        n = 0
        for r in range(rows):
            for c in range(cols):
                n += 1
                xa = x0 + c * (dw + g)
                za = z_top - (r + 1) * dh - r * g
                d = a.rbox(f"Door{n:02d}", (xa, yw - 0.18, za), (xa + dw, yw - 0.12, za + dh), "brass", bev=0.02,
                           keep=True)
                lk = a.tube(f"Door{n:02d}Lock", (xa + dw - 0.13, yw - 0.16, za + dh / 2),
                            (xa + dw - 0.13, yw - 0.23, za + dh / 2), 0.05, 0.045, "brass", seg=8, keep=True)
                rib = a.rbox(f"Door{n:02d}Card", (xa + 0.1, yw - 0.205, za + dh - 0.2), (xa + 0.46, yw - 0.17,
                             za + dh - 0.08), "brass", bev=0.008, keep=True)
                join_parts(a, [d, lk, rib])
        # top band: outgoing letter slot + directory strip
        zb = z_top + 0.08
        a.rbox("TopPanel", (-hx + 0.25, yw - 0.16, zb), (hx - 0.25, yw - 0.1, H - 0.2), "brass", bev=0.02)
        a.rbox("SlotLip", (-0.7, yw - 0.22, zb + 0.24), (0.7, yw - 0.14, zb + 0.4), "brass", bev=0.02)
        a.rbox("Slot", (-0.62, yw - 0.225, zb + 0.28), (0.62, yw - 0.2, zb + 0.34), "black", bev=0.004)
        no_collide(a, *[f"Door{i:02d}" for i in range(1, cols * rows + 1)])
        a.rec["notes"] = (
            f"Recessed apartment-lobby mailbox bank {W:.2f} wide x {H:.2f} tall: {cols * rows} brass doors "
            f"(Door01-{cols * rows:02d}, {cols} across x {rows} rows, top-left first; lock and card holder move with "
            f"each door, hinge on the -X edge, swing toward -Y about Z, non-colliding), outgoing letter slot in the "
            f"top band. The steel flange lies on the wall face; the body runs {depth} INTO the wall behind it. The "
            f"Studio wall pivot is the back of the body, so put the pivot {depth:.2f} behind the wall face (inside a "
            f"0.6 interior wall that leaves 0.05). Bottom edge {H / 2:.2f} below the pivot centre; mount ~1.6 up.")


# ------------------------------------------------------------------ PostPackageDropBox
def package_drop(lib, name="PostPackageDropBox"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        hx, hy = 1.6, 1.5
        a.rbox("Plinth", (-hx + 0.12, -hy + 0.12, 0.0), (hx - 0.12, hy - 0.12, 0.45), "post_blue_dk", bev=0.04)
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.tube(f"Anchor{sx}{sy}", (sx * (hx - 0.3), sy * (hy - 0.3), 0.4), (sx * (hx - 0.3), sy * (hy - 0.3),
                       0.52), 0.06, 0.06, "steel_dk", seg=6)
        a.rbox("Body", (-hx, -hy, 0.42), (hx, hy, 5.1), "post_blue", bev=0.1, seg=2)
        hull(a, "Cap", [(x, y, 5.05) for x in (-hx - 0.14, hx + 0.14) for y in (-hy - 0.2, hy + 0.14)] +
             [(x, y, 5.2) for x in (-hx - 0.14, hx + 0.14) for y in (-hy - 0.2, hy + 0.14)] +
             [(x, y, 5.5) for x in (-hx - 0.05, hx + 0.05) for y in (-hy + 0.1, hy + 0.05)], "post_blue_dk")
        yf = -hy
        hinge, _dr = chute(a, 0.0, 3.95, 2.1, 1.05, yf, R(-10), "post_blue", "post_blue_dk", role="HopperDoor")
        # PACKAGES lettering above the hopper
        a.rbox("NameBand", (-1.3, yf - 0.05, 4.6), (1.3, yf + 0.02, 4.98), "post_white", bev=0.02)
        deco_text(a, "Letters", "PACKAGES", 0.26, "post_blue_dk", face_frame("-Y", (0.0, yf - 0.045, 4.66)), d=0.03,
                  c=0.008, fit=2.3)
        pickup_plate(a, 0.0, 2.85, 1.2, 0.55, yf)
        ad = a.rbox("AccessDoor", (-1.15, yf - 0.06, 0.7), (1.15, yf + 0.02, 2.4), "post_blue", bev=0.03, keep=True)
        a.tube("AccessLock", (0.9, yf - 0.04, 2.15), (0.9, yf - 0.13, 2.15), 0.08, 0.07, "steel", seg=10, keep=True)
        for sx in (-1, 1):
            xa, xb = (hx - 0.01, hx + 0.03) if sx > 0 else (-hx - 0.03, -hx + 0.01)
            a.rbox(f"SideRed{sx}", (xa, -1.1, 3.5), (xb, 1.1, 3.66), "post_red", bev=0.008)
            a.rbox(f"SideWhite{sx}", (xa, -1.1, 3.2), (xb, 1.1, 3.42), "post_white", bev=0.008)
        no_collide(a, "HopperDoor", "AccessLock")
        rel_notes(a, lambda lo, hi, c: (
            f"Curbside package drop box {hi.x - lo.x:.1f} x {hi.y - lo.y:.1f} x {hi.z - lo.z:.1f}: big pull-down "
            f"hopper under a 'PACKAGES' band, pickup plate, rain cap. {name}_HopperDoor (moving, non-colliding): "
            f"hinge along X at {fmt(hinge - c)} from the pivot; rotate about X, top toward -Y, ~50 deg. "
            f"{name}_AccessDoor + AccessLock: hinge along Z on the -X edge, swings toward -Y."))


# ------------------------------------------------------------------ PostFlagpole
def wave_slab(a, role, px, FL, x0, x1, z0, z1, t, swatch, n=16, amp=0.3):
    """Strip of flag cloth between x0..x1, z0..z1, following the flag's wave y(x) (same wave for every strip)."""
    def wy(x):
        u = (x - px) / FL
        return amp * u * math.sin(math.tau * 1.25 * u) + 0.12 * u * u

    def wz(x):   # slight droop toward the fly end
        u = (x - px) / FL
        return -0.25 * u * u

    bm = bmesh.new()
    k = max(2, int(round(n * (x1 - x0) / FL)) + 1)
    rings = []
    for i in range(k):
        x = x0 + (x1 - x0) * i / (k - 1)
        y, dz = wy(x), wz(x)
        rings.append([bm.verts.new((x, y - t / 2, z0 + dz)), bm.verts.new((x, y - t / 2, z1 + dz)),
                      bm.verts.new((x, y + t / 2, z1 + dz)), bm.verts.new((x, y + t / 2, z0 + dz))])
    for i in range(k - 1):
        A, B = rings[i], rings[i + 1]
        for q in range(4):
            q2 = (q + 1) % 4
            bm.faces.new((A[q], B[q], B[q2], A[q2]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    return a._finish(role, bm, swatch, keep=True, sharp=60)


def flagpole(lib, name="PostFlagpole"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        Hp = 34.0
        r0, r1 = 0.3, 0.14
        rp = lambda z: r0 + (r1 - r0) * z / Hp   # noqa: E731
        # octagonal cast-stone planter
        Rpl, Hpl = 3.1, 1.3
        a.lathe("Planter", [(0, 0), (Rpl, 0), (Rpl, Hpl - 0.15), (Rpl - 0.06, Hpl), (Rpl - 0.45, Hpl),
                            (Rpl - 0.45, Hpl - 0.25), (0, Hpl - 0.25)], "limestone", seg=8)
        a.lathe("PlanterBase", [(0, 0), (Rpl + 0.12, 0), (Rpl + 0.12, 0.22), (Rpl - 0.1, 0.3), (0, 0.3)],
                "limestone", seg=8)
        a.lathe("Mulch", [(0, 0), (Rpl - 0.42, 0), (Rpl - 0.42, Hpl - 0.18), (0.6, Hpl - 0.12), (0, Hpl - 0.12)],
                "mulch", seg=8)
        # low boxwood clusters round the pole: three overlapping mounds each, two greens
        prof = [(0, 0), (0.62, 0.0), (0.7, 0.28), (0.6, 0.55), (0.38, 0.74), (0, 0.82)]
        shrubs = []
        for k in range(6):
            ang = R(30 + 60 * k)
            for q, (da, dr, sc_, sw) in enumerate(((0, 0, 1.0, "leaf"), (R(14), 0.3, 0.72, "leaf_lt"),
                                                  (R(-16), -0.25, 0.65, "leaf_dk"))):
                rr = 1.75 + dr
                c = (rr * math.cos(ang + da), rr * math.sin(ang + da), Hpl - 0.25)
                p = [(r * sc_, z * (0.75 + 0.25 * sc_)) for r, z in prof]
                a.lathe(f"Shrub{k}{q}", p, sw, seg=6, loc=c, rot=(0, 0, ang * 1.7 + q))
                shrubs.append(f"Shrub{k}{q}")
        # pole, base collar, truck and finial
        zbase = Hpl - 0.4
        a.tube("Pole", (0, 0, zbase), (0, 0, Hp), r0, r1, "steel", seg=16)
        a.lathe("Collar", [(0, zbase + 0.1), (0.52, zbase + 0.1), (0.52, zbase + 0.45), (0.36, zbase + 0.62),
                           (0, zbase + 0.62)], "steel_dk", seg=16)
        a.lathe("Truck", [(0, Hp - 0.1), (0.24, Hp - 0.1), (0.3, Hp + 0.02), (0.3, Hp + 0.2), (0.2, Hp + 0.28),
                          (0, Hp + 0.28)], "steel_dk", seg=12)
        a.tube("FinialNeck", (0, 0, Hp + 0.25), (0, 0, Hp + 0.5), 0.06, 0.06, "brass", seg=8)
        a.lathe("Finial", smooth_profile([(0, Hp + 0.42), (0.22, Hp + 0.5), (0.34, Hp + 0.75), (0.22, Hp + 1.0),
                                          (0, Hp + 1.08)], 3), "brass", seg=12)
        # halyard from the truck pulley down to a cleat
        zc = 5.2
        a.rbox("Cleat", (r0 - 0.04, -0.06, zc - 0.32), (rp(zc) + 0.16, 0.06, zc + 0.32), "steel_dk", bev=0.03)
        rx = lambda z: rp(z) + 0.1   # noqa: E731
        for s in (-1, 1):
            a.tube(f"Halyard{s}", (rx(zc) + 0.0, s * 0.04, zc), (0.26, s * 0.04, Hp + 0.08), 0.025, 0.025,
                   "post_white", seg=5)
        # flag: 7 stripes (red / white), plain blue canton, waving toward +X
        FL, FH = 8.6, 4.6
        ztop = Hp - 0.6
        px = rx(ztop) - 0.02
        zb_ = ztop - FH
        sh = FH / 7
        xc = px + FL * 0.4                       # canton fly edge; canton covers the top 4 stripes
        whites, reds = [], []
        for i in range(7):
            z0, z1 = zb_ + i * sh, zb_ + (i + 1) * sh
            x0 = xc if i >= 3 else px
            sw, lst = ("post_red", reds) if i % 2 == 0 else ("post_white", whites)
            lst.append(wave_slab(a, f"FlagS{i}", px, FL, x0, px + FL, z0, z1, 0.05, sw))
        join_parts(a, whites)
        whites[0].name = whites[0].data.name = f"{name}_Flag"
        join_parts(a, reds)
        reds[0].name = reds[0].data.name = f"{name}_FlagStripes"
        wave_slab(a, "FlagCanton", px, FL, px, xc, zb_ + 3 * sh, ztop, 0.05, "post_blue")
        for k, z in enumerate((ztop - 0.15, zb_ + 0.15)):   # snap hooks on the halyard
            a.tube(f"Clip{k}", (px - 0.12, 0, z), (px + 0.12, 0, z), 0.05, 0.05, "steel_dk", seg=6)
        no_collide(a, "Flag", "FlagStripes", "FlagCanton", "Halyard-1", "Halyard1", "Clip0", "Clip1",
                   *shrubs)
        a.rec["notes"] = (
            f"Flagpole {Hp:.0f} tall (finial to {Hp + 1.08:.1f}) in an octagonal cast-stone planter {2 * Rpl:.1f} "
            f"across ({Hpl} tall, mulch and six boxwood mounds). Generic flag {FL} x {FH}: seven red / white stripes "
            f"and a plain blue canton (no stars or emblem), waving toward +X. The flag is three kept, non-colliding "
            f"meshes that move together: {name}_Flag (white cloth), {name}_FlagStripes, {name}_FlagCanton; hoist "
            f"edge on the halyard at x {px:.2f} from the pole centre. Lower it by moving all three down in Z "
            f"(half-staff: -{(Hp - 0.6) / 2 - FH / 2:.1f}).")


# ------------------------------------------------------------------ signs
def building_sign(lib, name="PostBuildingSign"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        W, H, T = 15.5, 2.8, 0.35
        hx = W / 2
        a.rbox("Panel", (-hx, -T, 0.0), (hx, 0.0, H), "limestone", bev=0.05, seg=2)
        # moulded border (raised fillet) inset from the edge
        i, t = 0.22, 0.12
        for nm, lo, hi in (("BorderB", (-hx + i, -T - 0.06, i), (hx - i, -T + 0.02, i + t)),
                           ("BorderT", (-hx + i, -T - 0.06, H - i - t), (hx - i, -T + 0.02, H - i)),
                           ("BorderL", (-hx + i, -T - 0.06, i), (-hx + i + t, -T + 0.02, H - i)),
                           ("BorderR", (hx - i - t, -T - 0.06, i), (hx - i, -T + 0.02, H - i))):
            a.rbox(nm, lo, hi, "limestone", bev=0.025)
        tw = deco_text(a, "Letters", "POST OFFICE", 1.55, "brass", face_frame("-Y", (0.0, -T + 0.01, 0.62)),
                       W=1.02, s=0.27, gap=0.3, d=0.14, c=0.035)
        no_collide(a, "Letters")
        a.rec["notes"] = (
            f"Building sign {W} x {H}: limestone panel with a moulded border and raised brass block letters "
            f"'POST OFFICE' (1.55 tall, {tw:.1f} wide). Wall pivot: Studio pivot = centre of the back face, the panel "
            f"bottom is {H / 2:.2f} below it. Hang it over the entrance on the frieze; pair with PostZipPlate.")


def building_letters(lib, name="PostBuildingLetters"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        tw = deco_text(a, "Letters", "POST OFFICE", 1.8, "brass", face_frame("-Y", (0.0, 0.0, 0.0)),
                       W=1.18, s=0.3, gap=0.36, d=0.16, c=0.04)
        no_collide(a)
        a.rec["notes"] = (
            f"Loose raised brass block letters 'POST OFFICE' (1.8 tall, {tw:.1f} wide, 0.16 deep) for mounting "
            "straight onto a brick or stone frieze. Back faces open (they sit on the wall). Wall pivot: Studio "
            "pivot = centre of the letters' back plane (baseline 0.9 below it). Non-colliding.")


def zip_plate(lib, name="PostZipPlate"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        W, H = 3.2, 1.05
        a.rbox("Plate", (-W / 2, -0.1, 0.0), (W / 2, 0.0, H), "post_blue", bev=0.04, seg=2)
        i = 0.09
        for nm, lo, hi in (("RimB", (-W / 2 + i, -0.13, i), (W / 2 - i, -0.08, i + 0.05)),
                           ("RimT", (-W / 2 + i, -0.13, H - i - 0.05), (W / 2 - i, -0.08, H - i)),
                           ("RimL", (-W / 2 + i, -0.13, i), (-W / 2 + i + 0.05, -0.08, H - i)),
                           ("RimR", (W / 2 - i - 0.05, -0.13, i), (W / 2 - i, -0.08, H - i))):
            a.rbox(nm, lo, hi, "post_white", bev=0.012)
        deco_text(a, "Digits", "12345", 0.58, "post_white", face_frame("-Y", (0.0, -0.09, 0.24)), W=0.36, s=0.1,
                  gap=0.12, d=0.05, c=0.012)
        for sx in (-1, 1):
            a.tube(f"Screw{sx}", (sx * (W / 2 - 0.2), -0.09, H / 2), (sx * (W / 2 - 0.2), -0.14, H / 2), 0.05, 0.04,
                   "steel", seg=6)
        no_collide(a)
        a.rec["notes"] = (
            f"Zip code plate {W} x {H}: blue enamel plate, white rim and raised digits '12345' (made-up zip). Wall "
            f"pivot (bottom edge {H / 2:.2f} below it). Goes under or beside PostBuildingSign. Non-colliding.")


def hours_sign(lib, name="PostHoursSign"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        W, H = 2.6, 3.4
        for sx in (-1, 1):
            for z in (0.3, H - 0.3):
                a.tube(f"Standoff{sx}{z:.0f}", (sx * (W / 2 - 0.22), 0.0, z), (sx * (W / 2 - 0.22), -0.22, z), 0.07, 0.07,
                       "steel", seg=8)
        y0 = -0.2
        a.rbox("Panel", (-W / 2, y0 - 0.08, 0.0), (W / 2, y0 + 0.0, H), "post_blue", bev=0.03, seg=2)
        a.rbox("Header", (-W / 2 + 0.12, y0 - 0.1, H - 0.72), (W / 2 - 0.12, y0 - 0.07, H - 0.12), "post_white",
               bev=0.01)
        deco_text(a, "Title", "HOURS", 0.36, "post_blue_dk", face_frame("-Y", (0.0, y0 - 0.095, H - 0.6)), d=0.03,
                  c=0.008)
        a.rbox("Rule", (-W / 2 + 0.15, y0 - 0.1, H - 0.86), (W / 2 - 0.15, y0 - 0.07, H - 0.82), "post_red", bev=0.005)
        plate_lines(a, "Day", -W / 2 + 0.2, -0.15, 0.55, H - 1.0, y0 - 0.075, 7, "post_white", t=0.02,
                    short=(0.75, 0.9, 0.8, 0.85, 0.7, 0.9, 0.75))
        plate_lines(a, "Time", 0.0, W / 2 - 0.2, 0.55, H - 1.0, y0 - 0.075, 7, "post_white", t=0.02,
                    short=(1.0, 1.0, 1.0, 1.0, 1.0, 0.7, 0.5))
        a.rbox("Footer", (-W / 2 + 0.2, y0 - 0.095, 0.2), (W / 2 - 0.2, y0 - 0.075, 0.32), "post_red", bev=0.005)
        no_collide(a)
        a.rec["notes"] = (
            f"Hours of operation sign {W} x {H} on four steel standoffs (0.2 off the wall): blue panel, white 'HOURS' "
            "header, seven day / time rows (white bars standing in for small print; add a SurfaceGui for real text). "
            f"Wall pivot (bottom edge {H / 2:.2f} below it). Mount beside the entrance ~3 up. Non-colliding.")


def hours_decal(lib, name="PostHoursDecal"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        W, H = 1.9, 2.3
        t = 0.02
        deco_text(a, "Vinyl", "HOURS", 0.28, "post_white", face_frame("-Y", (0.0, 0.0, H - 0.34)), d=t, c=0.006)
        a.rbox("VinylRule", (-W / 2, -t, H - 0.48), (W / 2, 0.0, H - 0.44), "post_white", bev=0.004)
        rows = 7
        for i in range(rows):
            zc = H - 0.7 - i * 0.24
            a.rbox(f"VinylDay{i}", (-W / 2, -t, zc - 0.045), (-W / 2 + 0.55 + 0.08 * (i % 2), 0.0, zc + 0.045),
                   "post_white")
            L = 0.95 if i < 5 else (0.6 if i == 5 else 0.42)
            a.rbox(f"VinylTime{i}", (W / 2 - L, -t, zc - 0.045), (W / 2, 0.0, zc + 0.045), "post_white")
        a.rbox("VinylFoot", (-W / 2 + 0.3, -t, 0.0), (W / 2 - 0.3, 0.0, 0.06), "post_white", bev=0.004)
        no_collide(a)
        a.rec["notes"] = (
            f"Hours decal for a glass door, {W} x {H}, white vinyl 0.02 thick: 'HOURS', a rule, seven day / time "
            "rows. Wall pivot: place the back plane on the glass face (outside), bottom ~3.5 above the floor. "
            "Non-colliding, no backing (the glass shows through).")


# ------------------------------------------------------------------ PostWallClock
def wall_clock(lib, name="PostWallClock"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        r, th = 1.1, 0.28
        yc, zc = -1.85, 0.0
        za = 1.3
        a.rbox("WallPlate", (-0.3, -0.12, -0.55), (0.3, 0.0, za + 0.55), "blk_metal", bev=0.03)
        for z in (-0.4, za + 0.4):
            a.tube(f"Bolt{z:.0f}", (0, -0.1, z), (0, -0.17, z), 0.06, 0.05, "steel_dk", seg=6)
        a.rbox("Arm", (-0.1, -3.05, za), (0.1, -0.1, za + 0.18), "blk_metal", bev=0.03)
        a.tube("Brace", (0, -0.1, -0.25), (0, -0.62, za + 0.05), 0.07, 0.07, "blk_metal", seg=8)
        a.lathe("ArmEnd", smooth_profile([(0, 0), (0.12, 0.02), (0.15, 0.14), (0.08, 0.26), (0, 0.3)], 2), "blk_metal",
                seg=10, loc=(0, -3.02, za + 0.17))
        for k, y in enumerate((yc + 0.5, yc - 0.5)):
            zr = math.sqrt(r * r - 0.25) - 0.06
            a.tube(f"Hanger{k}", (0, y, zr), (0, y, za + 0.03), 0.045, 0.045, "blk_metal", seg=8)
        rot_x = (0, math.pi / 2, 0)
        a.lathe("Case", [(0, -th), (r - 0.06, -th), (r, -th + 0.06), (r, th - 0.06), (r - 0.06, th), (0, th)],
                "blk_metal", seg=32, loc=(0, yc, zc), rot=rot_x)
        for s in (-1, 1):
            xf = s * (th + 0.01)
            a.lathe(f"Face{s}", [(0, -0.02), (r - 0.13, -0.02), (r - 0.13, 0.02), (0, 0.02)], "post_white", seg=32,
                    loc=(xf, yc, zc), rot=rot_x)
            a.lathe(f"Bezel{s}", [(r - 0.16, -0.03), (r - 0.04, -0.03), (r - 0.04, 0.04), (r - 0.1, 0.07),
                                  (r - 0.16, 0.04)], "brass", seg=32, loc=(xf, yc, zc), rot=rot_x, closed=True)
            xm = s * (th + 0.035)
            for i in range(12):
                t = math.tau * i / 12
                big = i % 3 == 0
                Lm, Wm = (0.2, 0.07) if big else (0.11, 0.04)
                rr = r - 0.2 - Lm / 2
                cy, cz = yc + s * rr * math.sin(t), zc + rr * math.cos(t)
                a.rbox(f"Mark{s}{i}", (xm - 0.012, cy - Wm / 2, cz - Lm / 2), (xm + 0.012, cy + Wm / 2, cz + Lm / 2),
                       "black", rot=(-s * t, 0, 0))

            def hand(role, deg, length, wd, tail, dx):
                t = math.radians(deg)
                mid = (length - tail) / 2
                cy, cz = yc + s * mid * math.sin(t), zc + mid * math.cos(t)
                x = s * (th + dx)
                a.rbox(role, (x - 0.012, cy - wd / 2, cz - (length + tail) / 2), (x + 0.012, cy + wd / 2,
                       cz + (length + tail) / 2), "black", rot=(-s * t, 0, 0))

            hand(f"HandHour{s}", -60, 0.5, 0.09, 0.1, 0.05)
            hand(f"HandMinute{s}", 60, 0.75, 0.06, 0.12, 0.075)
            a.tube(f"Hub{s}", (s * (th + 0.02), yc, zc), (s * (th + 0.1), yc, zc), 0.06, 0.05, "black", seg=8)
        no_collide(a)
        a.rec["notes"] = (
            f"Exterior double-faced clock, {2 * r:.1f} across, hung from a black bracket arm {3.05:.1f} out from the "
            f"wall: faces point +X and -X (along the facade), so it reads from both directions down the street. "
            f"Hands at 10:10. Wall pivot (Studio: centre of the back face). Mount the arm ~13 up. Non-colliding.")


# ------------------------------------------------------------------ street furniture
def bike_rack(lib, name="PostBikeRack"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        Rh, zc, rt = 1.2, 1.95, 0.1
        for k, x in enumerate((-2.7, 0.0, 2.7)):
            pts = [(x, Rh * math.cos(math.pi * i / 8), zc + Rh * math.sin(math.pi * i / 8)) for i in range(9)]
            a.sweep(f"Arc{k}", pts, rt, "steel", res=2)
            for s in (-1, 1):
                a.tube(f"Leg{k}{s}", (x, s * Rh, 0.06), (x, s * Rh, zc + 0.03), rt, rt, "steel", seg=8)
                a.rbox(f"Flange{k}{s}", (x - 0.28, s * Rh - 0.28, 0.0), (x + 0.28, s * Rh + 0.28, 0.07), "steel_dk",
                       bev=0.02)
                a.lathe(f"Collar{k}{s}", [(0, 0.05), (rt + 0.06, 0.05), (rt + 0.03, 0.22), (0, 0.22)], "steel_dk",
                        seg=10, loc=(x, s * Rh, 0))
        for s in (-1, 1):
            a.tube(f"Rail{s}", (-3.0, s * Rh, 0.5), (3.0, s * Rh, 0.5), 0.07, 0.07, "steel", seg=8, cap_round=0.5)
        a.rec["notes"] = (
            "Bike rack: three inverted-U steel hoops (2.4 wide, 3.1 tall, 2.7 apart) on bolted flanges, tied by a low "
            "rail each side. Bikes park along Y, either side of a hoop. Pivot bottom centre.")


def bench(lib, name="PostBench"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        W = 6.0
        hx = W / 2
        zs = 1.62                                   # seat top
        ang = -R(9)
        y_b0, z_b0, z_b1 = 0.55, 0.0, 3.2
        yb = lambda z: y_b0 + (z - z_b0) * math.tan(-ang)   # noqa: E731  back support centreline
        for k, x in enumerate((-hx + 0.35, 0.0, hx - 0.35)):
            end = k != 1
            a.rbox(f"FrontLeg{k}", (x - 0.1, -0.8, 0.0), (x + 0.1, -0.6, (2.5 if end else zs - 0.1)), "blk_metal",
                   bev=0.03)
            c = (x, (yb(z_b0) + yb(z_b1)) / 2, (z_b0 + z_b1) / 2)
            Lb = (z_b1 - z_b0) / math.cos(ang)
            a.rbox(f"BackLeg{k}", (x - 0.1, c[1] - 0.1, c[2] - Lb / 2), (x + 0.1, c[1] + 0.1, c[2] + Lb / 2),
                   "blk_metal", bev=0.03, rot=(ang, 0, 0))
            a.rbox(f"SeatRail{k}", (x - 0.09, -0.85, zs - 0.3), (x + 0.09, yb(zs) + 0.05, zs - 0.1), "blk_metal",
                   bev=0.03)
            a.rbox(f"Stretcher{k}", (x - 0.07, -0.7, 0.35), (x + 0.07, yb(0.4), 0.5), "blk_metal", bev=0.02)
            for y in (-0.7, yb(0.0)):
                a.rbox(f"Foot{k}{y:.1f}", (x - 0.16, y - 0.18, 0.0), (x + 0.16, y + 0.18, 0.08), "blk_metal", bev=0.02)
            if end:
                a.rbox(f"Arm{k}", (x - 0.14, -0.95, 2.45), (x + 0.14, yb(2.5) + 0.02, 2.6), "blk_metal", bev=0.04,
                       seg=2)
        for k in range(4):   # seat slats
            y0 = -0.92 + k * 0.4
            a.rbox(f"Slat{k}", (-hx, y0, zs - 0.12), (hx, y0 + 0.34, zs), "teak", bev=0.04, seg=2)
        for k, z in enumerate((2.05, 2.5, 2.95)):   # back slats on the front of the back supports
            c = (0.0, yb(z) - 0.15, z)
            a.rbox(f"BackSlat{k}", (-hx, c[1] - 0.06, z - 0.17), (hx, c[1] + 0.06, z + 0.17), "teak", bev=0.04, seg=2,
                   rot=(ang, 0, 0))
        a.rec["notes"] = (
            f"Exterior park bench {W} wide: four teak seat slats (seat top {zs}) and three back slats on black cast "
            "metal frames (two ends with arms, one centre support). Front = -Y. Pivot bottom centre.")


def trash_can(lib, name="PostTrashCan"):
    with lib.asset(name, category=CAT, collision="Hull") as a:
        Rb, Ht = 1.15, 3.0
        a.lathe("Base", [(0, 0), (Rb + 0.05, 0), (Rb + 0.05, 0.12), (Rb - 0.05, 0.28), (0, 0.28)], "blk_metal", seg=24)
        a.lathe("Liner", [(0, 0.25), (Rb - 0.2, 0.25), (Rb - 0.17, Ht - 0.05), (Rb - 0.25, Ht - 0.05),
                          (Rb - 0.28, 0.4), (0, 0.4)], "steel_dk", seg=20)
        for z0, z1 in ((0.2, 0.4), (1.5, 1.68), (Ht - 0.15, Ht + 0.03)):
            a.lathe(f"Band{z0:.1f}", [(Rb - 0.1, z0), (Rb + 0.04, z0), (Rb + 0.04, z1), (Rb - 0.1, z1)], "blk_metal",
                    seg=24, closed=True)
        for i in range(18):
            t = math.tau * i / 18
            p = (Rb * math.cos(t), Rb * math.sin(t))
            a.rbox(f"Bar{i}", (p[0] - 0.045, p[1] - 0.045, 0.3), (p[0] + 0.045, p[1] + 0.045, Ht - 0.05), "blk_metal",
                   bev=0.015, rot=(0, 0, t))
        # canopy lid on four posts, deposit opening all round
        zl = Ht + 0.6
        for i in range(4):
            t = math.tau * (i + 0.5) / 4
            p = (Rb * 0.97 * math.cos(t), Rb * 0.97 * math.sin(t))
            a.tube(f"Post{i}", (p[0], p[1], Ht - 0.1), (p[0], p[1], zl + 0.08), 0.06, 0.06, "blk_metal", seg=8)
        a.lathe("Lid", smooth_profile([(0, zl + 0.65), (0.5, zl + 0.58), (1.0, zl + 0.3), (Rb + 0.18, zl + 0.08),
                                       (Rb + 0.2, zl), (Rb + 0.1, zl - 0.04), (0, zl - 0.04)], 2), "blk_metal", seg=24)
        a.lathe("Knob", [(0, zl + 0.6), (0.14, zl + 0.6), (0.14, zl + 0.72), (0.08, zl + 0.8), (0, zl + 0.8)],
                "blk_metal", seg=10)
        a.rec["notes"] = (
            f"Exterior trash receptacle {2 * Rb + 0.4:.1f} across, {zl + 0.8:.1f} tall: black slatted steel body, "
            "galvanised liner (_steel_dk) and a domed canopy lid on four posts with the deposit opening all round. "
            "Hull collision.")


def bollard(lib, name="PostBollard"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        r, H = 0.36, 3.2
        a.lathe("Collar", [(0, 0), (0.62, 0), (0.62, 0.06), (0.5, 0.16), (0, 0.16)], "concrete", seg=16)
        a.lathe("Body", [(0, 0.1), (r, 0.1), (r, H - 0.25), (0, H - 0.25)], "blk_metal", seg=16)
        a.lathe("Cap", smooth_profile([(0, H - 0.35), (r + 0.04, H - 0.35), (r + 0.04, H - 0.22), (r * 0.8, H - 0.08),
                                       (0, H)], 2), "steel", seg=16)
        for z in (H - 0.9, H - 0.65):
            a.lathe(f"Band{z:.1f}", [(r - 0.02, z), (r + 0.015, z), (r + 0.015, z + 0.15), (r - 0.02, z + 0.15)],
                    "post_white", seg=16, closed=True)
        a.rec["notes"] = (f"Entry bollard {2 * 0.62:.2f} base, {H} tall (0.9 m): black steel pipe, steel dome cap, two "
                          "white reflective bands, concrete collar. Space ~5 apart across the entry walk.")


# ------------------------------------------------------------------ entry: ramp and steps
def ramp(lib, name="PostEntranceRamp"):
    with lib.asset(name, category=CAT, collision="PreciseConvexDecomposition") as a:
        H, L, LL, W = 1.8, 21.6, 5.0, 5.0
        D = L + LL
        y0, y1 = -D / 2, D / 2
        hx = W / 2
        surf = lambda y: min(H, max(0.03, H * (y - y0) / L))   # noqa: E731
        xprism(a, "Slab", [(y0, 0.0), (y1, 0.0), (y1, H), (y0 + L, H), (y0, 0.03)], "x", -hx, hx, "concrete", bev=0.03)
        cw, chh = 0.35, 0.3
        for s in (-1, 1):
            xa, xb = (hx - cw, hx) if s > 0 else (-hx, -hx + cw)
            xprism(a, f"Curb{s}", [(y0, 0.0), (y0 + L, H - 0.03), (y1, H - 0.03), (y1, H + chh), (y0 + L, H + chh),
                                   (y0, chh)], "x", xa, xb, "concrete", bev=0.03)
        # handrails: posts on the curbs, top rail 3.0 and mid rail 1.5 above the walking surface
        posts = [y0 + 0.3, y0 + 5.6, y0 + 10.9, y0 + 16.2, y0 + L, y1 - 0.3]
        rr = lambda y: surf(y) + 3.0   # noqa: E731
        for s in (-1, 1):
            x = s * (hx - cw / 2)
            for k, y in enumerate(posts):
                a.tube(f"Post{s}{k}", (x, y, surf(y) + chh - 0.15), (x, y, rr(y) + 0.02), 0.08, 0.08, "steel", seg=10)
                a.lathe(f"Base{s}{k}", [(0, 0), (0.18, 0), (0.18, 0.05), (0.1, 0.12), (0, 0.12)], "steel", seg=10,
                        loc=(x, y, surf(y) + chh - 0.04))
            for nm, dz, rad in (("Top", 3.0, 0.09), ("Mid", 1.5, 0.065)):
                a.tube(f"{nm}Slope{s}", (x, y0 + 0.3, surf(y0 + 0.3) + dz), (x, y0 + L, H + dz), rad, rad, "steel",
                       seg=10, cap_round=0.9)
                a.tube(f"{nm}Flat{s}", (x, y0 + L, H + dz), (x, y1 - 0.3, H + dz), rad, rad, "steel", seg=10,
                       cap_round=0.9)
        a.rec["notes"] = (
            f"Accessible entrance ramp: {W} wide (clear {W - 2 * cw:.1f}), rises {H} over {L} (1:12) toward +Y, then "
            f"a {LL} x {W} level landing at z {H} against the building (+Y end). Edge curbs and steel handrails both "
            "sides (top rail 3.0 / mid rail 1.5 above the surface). Pairs with PostEntranceSteps (same 1.8 rise). "
            "PreciseConvexDecomposition collision so avatars can walk up it.")


def steps(lib, name="PostEntranceSteps"):
    with lib.asset(name, category=CAT, collision="PreciseConvexDecomposition") as a:
        rise, tread, n = 0.6, 1.2, 3
        Ws, cheek = 10.0, 1.0
        land = 4.8
        D = (n - 1) * tread + land
        y0, y1 = -D / 2, D / 2
        sx = Ws / 2
        for k in range(n):
            a.rbox(f"Step{k}", (-sx - 0.05, y0 + k * tread, 0.0), (sx + 0.05, y1, rise * (k + 1)), "granite_lt",
                   bev=0.06, seg=2)
        Hc = n * rise + 0.9
        for s in (-1, 1):
            xa, xb = (sx - 0.05, sx + cheek) if s > 0 else (-sx - cheek, -sx + 0.05)
            xprism(a, f"Cheek{s}", [(y0, 0.0), (y1, 0.0), (y1, Hc), (y0 + (n - 1) * tread + 0.4, Hc), (y0, rise + 0.6)],
                   "x", xa, xb, "limestone", bev=0.05)
            xc = (xa + xb) / 2
            xprism(a, f"Coping{s}", [(y0 - 0.08, rise + 0.52), (y0 + (n - 1) * tread + 0.4, Hc - 0.08),
                                     (y1, Hc - 0.08), (y1, Hc + 0.14), (y0 + (n - 1) * tread + 0.4, Hc + 0.14),
                                     (y0 - 0.08, rise + 0.74)], "x", xc - cheek / 2 - 0.08, xc + cheek / 2 + 0.08,
                   "limestone", bev=0.04)
        # centre handrail: follows the nosing line + 3.0, then level over the landing
        top = lambda y: rise + min(max(y - y0, 0), (n - 1) * tread) * rise / tread   # noqa: E731
        rz = lambda y: top(y) + 3.0   # noqa: E731
        posts = [y0 + 0.6, y0 + 1.8, y0 + (n - 1) * tread + 0.6, y0 + (n - 1) * tread + 2.4]
        floor = lambda y: rise * (min(int((y - y0) / tread), n - 1) + 1)   # noqa: E731
        for k, y in enumerate(posts):
            a.tube(f"Post{k}", (0, y, floor(y) - 0.05), (0, y, rz(y) + 0.02), 0.08, 0.08, "steel", seg=10)
            a.lathe(f"Base{k}", [(0, 0), (0.18, 0), (0.18, 0.05), (0.1, 0.12), (0, 0.12)], "steel", seg=10,
                    loc=(0, y, floor(y) - 0.01))
        yt = y0 + (n - 1) * tread
        a.tube("RailSlope", (0, posts[0], rz(posts[0])), (0, yt, rz(yt)), 0.09, 0.09, "steel", seg=10, cap_round=0.9)
        a.tube("RailFlat", (0, yt, rz(yt)), (0, posts[-1], rz(yt)), 0.09, 0.09, "steel", seg=10, cap_round=0.9)
        a.tube("RailDrop", (0, posts[0], rz(posts[0])), (0, posts[0] - 0.4, rz(posts[0]) - 0.35), 0.09, 0.09, "steel",
               seg=10, cap_round=0.9)
        a.rec["notes"] = (
            f"Granite entrance steps {Ws + 2 * cheek:.0f} wide: {n} risers of {rise} (tread {tread}) up to a {land} deep "
            f"landing at z {n * rise} (+Y = the door side), limestone cheek walls with coping, steel centre handrail "
            "3.0 above the nosings. Same rise as PostEntranceRamp. PreciseConvexDecomposition collision.")


def entrance_light(lib, name="PostEntranceLight"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        rot = (math.pi / 2, 0, 0)
        a.lathe("Backplate", [(0, 0), (0.32, 0), (0.32, 0.06), (0.22, 0.14), (0, 0.14)], "blk_metal", seg=16,
                loc=(0, 0.0, 1.15), rot=rot)
        a.sweep("Gooseneck", [(0, -0.1, 1.15), (0, -0.6, 1.4), (0, -1.15, 1.38), (0, -1.5, 1.2), (0, -1.62, 0.96)], 0.06,
                "blk_metal", res=8)
        sc = (0, -1.62, 0.0)
        outer = smooth_profile([(0.16, 1.0), (0.3, 0.97), (0.52, 0.84), (0.68, 0.62), (0.76, 0.44)], 2)
        shade = outer + [(0.8, 0.42), (0.8, 0.38), (0.72, 0.4)] + \
            [(r - 0.05, z - 0.03) for r, z in reversed(outer[1:])] + [(0.12, 0.97)]
        a.lathe("Shade", shade, "blk_metal", seg=16, loc=sc, closed=True)
        inner = [(r - 0.04, z - 0.025) for r, z in outer[1:]]   # liner: half inside the shade wall
        liner = inner + [(r - 0.07, z - 0.04) for r, z in reversed(inner)]
        a.lathe("ShadeInner", liner, "post_white", seg=16, loc=sc, closed=True)
        a.lathe("Socket", [(0, 1.02), (0.14, 1.02), (0.11, 0.74), (0, 0.74)], "blk_metal", seg=10, loc=sc)
        a.lathe("Bulb", smooth_profile([(0, 0.76), (0.08, 0.74), (0.17, 0.65), (0.16, 0.54), (0.08, 0.49),
                                        (0, 0.48)], 2), "bulb", seg=10, loc=sc)
        a.light("Bulb", kind="SpotLight", brightness=0.5, range_=18, color="FFE2B8", shadows=True)
        no_collide(a)
        a.rec["notes"] = (
            "Gooseneck barn light over the entrance: black shade (white inside), Neon bulb with a soft SpotLight "
            "(0.5, range 18, warm, shadows) on the _bulb part; point the SpotLight Face Bottom in Studio if needed. "
            "Wall pivot (Studio: centre of the back face). Mount ~1.5 above the door head. Non-colliding.")


def cornerstone(lib, name="PostCornerstone"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        W, H, T = 4.0, 2.4, 0.45
        a.rbox("Block", (-W / 2, -T, 0.0), (W / 2, 0.0, H), "granite_lt", bev=0.06, seg=2)
        a.rbox("Panel", (-W / 2 + 0.25, -T - 0.05, 0.25), (W / 2 - 0.25, -T + 0.02, H - 0.25), "granite_lt", bev=0.04)
        deco_text(a, "Year", "1936", 0.72, "granite_dk", face_frame("-Y", (0.0, -T - 0.045, H - 1.15)), W=0.46,
                  s=0.11, gap=0.14, d=0.02, c=0.005)
        for k, (z, Lr) in enumerate(((0.78, 2.6), (0.5, 1.8))):
            a.rbox(f"Text{k}", (-Lr / 2, -T - 0.065, z), (Lr / 2, -T - 0.045, z + 0.1), "granite_dk", bev=0.004)
        a.rbox("Rule", (-1.0, -T - 0.065, H - 0.38), (1.0, -T - 0.045, H - 0.34), "granite_dk", bev=0.004)
        a.rec["notes"] = (
            f"Granite cornerstone {W} x {H}, {T} proud of the wall: raised panel with the year '1936' and two lines "
            "of inscription (dark granite inlay reads as cut lettering). Wall pivot; set its bottom on the base "
            "course at a front corner.")


def dedication_plaque(lib, name="PostDedicationPlaque"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        W, H = 2.6, 1.9
        a.rbox("Field", (-W / 2, -0.1, 0.0), (W / 2, 0.0, H), "pe_bronze", bev=0.04, seg=2)
        i, t = 0.06, 0.1
        for nm, lo, hi in (("RimB", (-W / 2 + i, -0.15, i), (W / 2 - i, -0.08, i + t)),
                           ("RimT", (-W / 2 + i, -0.15, H - i - t), (W / 2 - i, -0.08, H - i)),
                           ("RimL", (-W / 2 + i, -0.15, i), (-W / 2 + i + t, -0.08, H - i)),
                           ("RimR", (W / 2 - i - t, -0.15, i), (W / 2 - i, -0.08, H - i))):
            a.rbox(nm, lo, hi, "brass", bev=0.02)
        a.rbox("TitleBar", (-0.8, -0.13, H - 0.48), (0.8, -0.09, H - 0.3), "brass", bev=0.01)
        plate_lines(a, "Line", -W / 2 + 0.3, W / 2 - 0.3, 0.42, H - 0.6, -0.1, 6, "brass", t=0.03,
                    short=(1.0, 0.92, 0.96, 0.7, 0.85, 0.55))
        for sx in (-1, 1):
            for z in (0.2, H - 0.2):
                a.lathe(f"Rosette{sx}{z:.0f}", [(0, 0), (0.07, 0), (0.06, 0.04), (0, 0.06)], "brass", seg=8,
                        loc=(sx * (W / 2 - 0.2), -0.1, z), rot=(math.pi / 2, 0, 0))
        no_collide(a)
        a.rec["notes"] = (
            f"Bronze dedication plaque {W} x {H}: dark bronze field, brass rim, title bar and six raised lines "
            "(stand-ins for small text), four rosette screws. Wall pivot; mount beside the entrance ~4 up. "
            "Non-colliding.")


if __name__ == "__main__":
    lib = Library("gen_post_exterior")
    collection_box(lib)
    collection_box_driveup(lib)
    cluster_box(lib)
    mailbox_post(lib, "PostMailboxPostFlagUp", True)
    mailbox_post(lib, "PostMailboxPostFlagDown", False)
    brick_column(lib)
    wall_mailbox(lib)
    apartment_bank(lib)
    package_drop(lib)
    flagpole(lib)
    building_sign(lib)
    building_letters(lib)
    zip_plate(lib)
    hours_sign(lib)
    hours_decal(lib)
    wall_clock(lib)
    bike_rack(lib)
    bench(lib)
    trash_can(lib)
    bollard(lib)
    ramp(lib)
    steps(lib)
    entrance_light(lib)
    cornerstone(lib)
    dedication_plaque(lib)
    lib.finish()
