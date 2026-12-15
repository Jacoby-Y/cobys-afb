"""D3 bins: kitchen pedal bin, bathroom pedal bin, office wastebasket, outdoor wheelie trash + recycle bins.

Sizes copy the old Suburban House (HouseFurniture.pedal_bin 1.7 x 1.3 x 2.5, HouseYard.build_bin ~2.3 x 2.8 x 3.8).
Front = -Y, 1 unit = 1 stud. Lids are separate parts named <Asset>_Lid (all non-colliding, they animate): rotate
the Lid about its back hinge line (axis = X) so the front (-Y) edge lifts; the hinge position relative to the
asset pivot (bottom centre of the whole bbox, wheels / handle included) is written into each asset's notes.

- BinKitchenA 1.7 x 1.3 x 2.5: brushed-steel step bin, black base + pedal, domed lid.
- BinBathA 1.1 round x 1.8: white plastic round step bin, black base + pedal, domed lid.
- BinOfficeA 1.5 x 1.2 x 1.6: open tapered wastebasket (dark grey plastic), rolled rim, no lid.
- BinWheelieA / BinRecycleA 2.4 x 3.4 x 3.8: 240 L wheelie bins (grey / blue), hollow body, rear axle + two tyres,
  rear handle bar, hinged lid with a front grip. The recycle bin has a raised recycling triangle.
"""

import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_bath import RR, loft, join_parts, no_collide  # noqa: E402

PALETTE.update({
    "bin_trash": ("3B4046", 0.5, 0.0, "SmoothPlastic", 0),
    "bin_trash_lid": ("2C3035", 0.5, 0.0, "SmoothPlastic", 0),
    "bin_rec": ("2F70C6", 0.5, 0.0, "SmoothPlastic", 0),
    "bin_rec_lid": ("F2C230", 0.5, 0.0, "SmoothPlastic", 0),
})


# ------------------------------------------------------------------ hollow bucket
def bucket(a, role, swatch, hx0, hy0, hx1, hy1, r0, r1, H, wall, floor, ease=0.1, bead=0.0, M=None, k=5,
           keep=False, wn=False):
    """Open bucket (hollow shell): half sizes hx0 x hy0 at the bottom, hx1 x hy1 at height H, rounded corners
    r0 -> r1, bottom edge eased, rolled rim (bead = outward rim thickening), floor thickness `floor`.
    M (matrix) places / flips it: z = 0 is the outside bottom."""
    e = ease
    prof = [(0, e), (0.29 * e, 0.29 * e), (e, 0.0)]
    if bead:
        prof += [(H - 0.16, 0.0), (H - 0.12, -bead), (H - 0.03, -bead), (H, -bead + 0.05)]
    else:
        prof += [(H - 0.05, 0.0), (H, 0.04)]
    prof += [(H, wall - 0.04), (H - 0.04, wall), (floor + 0.06, wall), (floor, wall + 0.05)]
    secs = []
    for z, d in prof:
        t = z / H
        hx = hx0 + (hx1 - hx0) * t
        hy = hy0 + (hy1 - hy0) * t
        r = r0 + (r1 - r0) * t
        secs.append(RR(hx - d, hy - d, max(r - d, 0.04), z))
    return loft(a, role, secs, swatch, k=k, cap0=True, cap1=True, M=M, keep=keep, wn=wn)


def at(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def flipped(z):
    """Matrix turning a bucket upside down (z = 0 becomes the top surface at height z)."""
    return at(0, 0, z) @ Matrix.Rotation(math.pi, 4, "X")


def hinge_note(a, hy, hz, extra=""):
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    cy = (lo.y + hi.y) / 2
    a.rec["notes"] = (f"Lid = {a.name}_Lid (non-colliding, moves). Lid hinge line: runs along X at y = {hy - cy:+.2f} "
                      f"(back, +Y), z = {hz - lo.z:.2f} above the pivot (x = 0). To open, rotate the Lid about that "
                      f"line around the X axis so the front (-Y) edge lifts, up to ~110 deg. {extra}").strip()


# ------------------------------------------------------------------ BinKitchenA
def kitchen_bin(lib, name="BinKitchenA"):
    with lib.asset(name, category="Bins", collision="Box", notes="") as a:
        hx, hy = 0.85, 0.65
        # steel body (hollow), black base block with the foot pedal
        bucket(a, "Body", "steel", hx, hy, hx, hy, 0.3, 0.3, 2.13, 0.05, 0.06, ease=0.05, M=at(0, 0, 0.12), k=5)
        a.rbox("Base", (-hx + 0.02, -hy + 0.02, 0.0), (hx - 0.02, hy - 0.02, 0.2), "black", bev=0.08, seg=2)
        a.rbox("Pedal", (-0.38, -0.97, 0.0), (0.38, -0.5, 0.13), "black", bev=0.05, seg=2)
        a.rbox("PedalPad", (-0.3, -0.95, 0.12), (0.3, -0.62, 0.17), "black", bev=0.03, seg=1)
        for sx in (-1, 1):   # hinge brackets at the back of the rim
            a.rbox(f"Bracket{sx}", (sx * 0.5 - 0.1, 0.52, 2.0), (sx * 0.5 + 0.1, 0.78, 2.4), "black", bev=0.04)
        a.tube("HingePin", (-0.62, 0.7, 2.32), (0.62, 0.7, 2.32), 0.045, 0.045, "steel_dk", seg=10)
        # lid: shallow steel dome with a skirt over the rim
        lid = bucket(a, "Lid", "steel", 0.88, 0.68, 0.88, 0.68, 0.33, 0.33, 0.4, 0.05, 0.27, ease=0.18,
                     M=flipped(2.5), k=5, keep=True)
        knob = a.rbox("LidKnob", (-0.3, -0.5, 2.48), (0.3, -0.38, 2.56), "steel", bev=0.04, keep=True)
        lug = [a.rbox(f"LidLug{s}", (s * 0.8 - 0.1, 0.5, 2.28), (s * 0.8 + 0.1, 0.76, 2.46), "steel", bev=0.04,
                      keep=True) for s in (-1, 1)]
        join_parts(a, [lid, knob] + lug)
        a.tube("HingePinL", (-0.95, 0.7, 2.32), (0.95, 0.7, 2.32), 0.05, 0.05, "steel_dk", seg=10)
        no_collide(a, "Lid", "HingePin", "HingePinL", "Pedal", "PedalPad")
        hinge_note(a, 0.70, 2.32, "Foot pedal is a separate-colour part (Pedal, black) at the front base.")


# ------------------------------------------------------------------ BinBathA
def bath_bin(lib, name="BinBathA"):
    with lib.asset(name, category="Bins", collision="Hull", notes="") as a:
        r = 0.55
        bucket(a, "Body", "paint_w", r, r, r, r, r, r, 1.58, 0.04, 0.06, ease=0.06, M=at(0, 0, 0.12), k=6)
        a.lathe("Base", [(0, 0), (r - 0.04, 0), (r - 0.02, 0.1), (r - 0.04, 0.2), (0, 0.2)], "black", seg=24)
        a.rbox("Pedal", (-0.25, -0.88, 0.0), (0.25, -0.42, 0.12), "black", bev=0.04, seg=2)
        for sx in (-1, 1):
            a.rbox(f"Bracket{sx}", (sx * 0.28 - 0.08, 0.42, 1.55), (sx * 0.28 + 0.08, 0.65, 1.85), "black", bev=0.03)
        lid = bucket(a, "Lid", "paint_w", r + 0.03, r + 0.03, r + 0.03, r + 0.03, r + 0.03, r + 0.03, 0.34,
                     0.04, 0.22, ease=0.16, M=flipped(1.92), k=6, keep=True)
        lug = [a.rbox(f"LidLug{s}", (s * 0.4 - 0.08, 0.42, 1.72), (s * 0.4 + 0.08, 0.64, 1.9), "paint_w", bev=0.03,
                      keep=True) for s in (-1, 1)]
        join_parts(a, [lid] + lug)
        a.tube("HingePin", (-0.5, 0.56, 1.8), (0.5, 0.56, 1.8), 0.04, 0.04, "steel_dk", seg=10)
        no_collide(a, "Lid", "HingePin", "Pedal")
        hinge_note(a, 0.56, 1.8)


# ------------------------------------------------------------------ BinOfficeA
def office_bin(lib, name="BinOfficeA"):
    with lib.asset(name, category="Bins", collision="Box", notes="Open wastebasket, no lid.") as a:
        bucket(a, "Body", "plastic_g", 0.6, 0.46, 0.74, 0.58, 0.14, 0.2, 1.6, 0.05, 0.08, ease=0.07, bead=0.06,
               k=5)
        for z in (0.55, 1.05):   # moulded horizontal ribs: shallow raised bands (front and back)
            f = 0.6 + (0.74 - 0.6) * (z / 1.6)
            g = 0.46 + (0.58 - 0.46) * (z / 1.6)
            a.rbox(f"RibF{int(z * 100)}", (-f + 0.14, -g - 0.015, z), (f - 0.14, -g + 0.03, z + 0.07), "plastic_g",
                   bev=0.02)
        a.rbox("Label", (-0.3, -0.575, 0.9), (0.3, -0.49, 1.0), "plastic_g", bev=0.01)


# ------------------------------------------------------------------ wheelie bins
def wheelie(lib, name, body, lid_sw, recycle=False):
    with lib.asset(name, category="Bins", collision="Box", notes="") as a:
        w0, w1, d0, d1, r0, r1 = 0.95, 1.1, 1.15, 1.3, 0.22, 0.3
        z0, H = 0.25, 3.3
        top = z0 + H
        bucket(a, "Body", body, w0, d0, w1, d1, r0, r1, H, 0.07, 0.12, ease=0.1, bead=0.07, M=at(0, 0, z0), k=6,
               wn=True)

        def hyz(z):
            return d0 + (d1 - d0) * ((z - z0) / H)

        def hxz(z):
            return w0 + (w1 - w0) * ((z - z0) / H)

        # front feet, rear axle housing + axle, tyres
        for s in (-1, 1):
            a.rbox(f"Foot{s}", (s * 0.62 - 0.22, -d0 - 0.03, 0.0), (s * 0.62 + 0.22, -d0 + 0.5, 0.4), body, bev=0.07)
        a.rbox("AxleBox", (-hxz(0.5) - 0.02, 0.8, 0.28), (hxz(0.5) + 0.02, hyz(0.5) + 0.12, 0.78), body, bev=0.08)
        wy, wr = 1.12, 0.5
        a.tube("Axle", (-1.42, wy, wr), (1.42, wy, wr), 0.07, 0.07, "steel_dk", seg=10)
        for s in (-1, 1):
            x = s * (hxz(wr) + 0.2)
            tyre = [(0.22, -0.16), (0.42, -0.16), (0.49, -0.1), (0.5, 0.0), (0.49, 0.1), (0.42, 0.16), (0.22, 0.16)]
            a.lathe(f"Tyre{s}", tyre, "rubber", seg=20, closed=True, loc=(x, wy, wr), rot=(0, math.pi / 2, 0))
            hub = [(0, -0.2), (0.14, -0.2), (0.25, -0.15), (0.25, 0.13), (0, 0.13)]
            if s > 0:
                hub = [(r, -z) for r, z in hub][::-1]
            a.lathe(f"Hub{s}", hub, "plastic_g", seg=16, loc=(x, wy, wr), rot=(0, math.pi / 2, 0))
        # rear handle: two arms off the back wall + a grip bar
        hz = 3.02
        by = hyz(hz) + 0.42
        for s in (-1, 1):
            a.rbox(f"HandleArm{s}", (s * 0.95 - 0.1, hyz(hz) - 0.12, hz - 0.14), (s * 0.95 + 0.1, by + 0.06, hz + 0.1),
                   body, bev=0.05)
        a.tube("HandleBar", (-0.95, by, hz), (0.95, by, hz), 0.1, 0.1, body, seg=10, cap_round=0.6)
        # hinge: brackets on the body, pin, lugs on the lid
        hy_, hz_ = 1.5, 3.56
        for s in (-1, 1):
            a.rbox(f"Bracket{s}", (s * 0.55 - 0.12, hyz(top - 0.4) - 0.1, 3.18), (s * 0.55 + 0.12, hy_ + 0.08, 3.5), body,
                   bev=0.05)
        a.tube("HingePin", (-1.0, hy_, hz_), (1.0, hy_, hz_), 0.06, 0.06, "steel_dk", seg=10)
        # lid: hollow slab with skirt over the bead, front grip, rear lugs
        lw, lh = w1 + 0.07 + 0.06, d1 + 0.07 + 0.06
        lid = bucket(a, "Lid", lid_sw, lw, lh, lw, lh, 0.34, 0.34, 0.42, 0.05, 0.13, ease=0.14,
                     M=flipped(top + 0.13), k=6, keep=True, wn=True)
        grip = a.rbox("LidGrip", (-0.6, -lh - 0.2, top - 0.2), (0.6, -lh + 0.12, top + 0.06), lid_sw, bev=0.07, seg=2,
                      keep=True)
        lugs = [a.rbox(f"LidLug{s}", (s * 0.95 - 0.12, lh - 0.2, 3.44), (s * 0.95 + 0.12, hy_ + 0.1, 3.68), lid_sw,
                       bev=0.05, keep=True) for s in (-1, 1)]
        # moulded centre panel ridge on top of the lid
        pan = a.rbox("LidPanel", (-lw + 0.35, -lh + 0.4, top + 0.1), (lw - 0.35, lh - 0.4, top + 0.17), lid_sw, bev=0.03,
                     keep=True)
        join_parts(a, [lid, grip, pan] + lugs)
        if recycle:   # raised recycling triangle on the front face
            fy = -hyz(1.9)
            c = (0.0, 1.95)
            side = 1.05
            for (mx, mz, ang) in ((-side / 4, c[1] + 0.12, -60), (side / 4, c[1] + 0.12, 60), (0.0, c[1] - 0.3, 0)):
                a.rbox("Emblem", (mx - side / 2, fy - 0.04, mz - 0.055), (mx + side / 2, fy + 0.03, mz + 0.055),
                       "paint_w", bev=0.02, rot=(0, R(ang), 0))
        no_collide(a, "Lid")
        hinge_note(a, hy_, hz_, "Wheels and rear handle are on the +Y (back) side; push/pull the bin from there.")


if __name__ == "__main__":
    lib = Library("gen_bins")
    kitchen_bin(lib)
    bath_bin(lib)
    office_bin(lib)
    wheelie(lib, "BinWheelieA", "bin_trash", "bin_trash_lid")
    wheelie(lib, "BinRecycleA", "bin_rec", "bin_rec_lid", recycle=True)
    lib.finish()
