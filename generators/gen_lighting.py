"""A5 lighting: lamps and light fixtures (ASSET_LIB.md 4.2).

Every light fixture of the old Suburban House (reference/suburban-house/HouseShell.py ceiling_light(), lantern(),
build_lights(), build_garage_bits(); HouseFurniture.py table_lamp(), floor_lamp(), Kitchen_Pendants,
Dining_Pendant, office desk lamp; HouseYard.py StreetLamp), plus a bath vanity light bar the house lacks.
Front = -Y, 1 unit = 1 stud. Old-house ceilings: ground floor 14.0 above the floor (15.2 - 1.2), upper floor
13.0 (29.4 - 16.4), garage 13.0 (13.6 - 0.6).

Ceiling fixtures keep the default bottom-centre pivot (top-centre pivots are not supported): the fixture's top
is its ceiling contact, so place it with pivot y = ceiling - height (the height is in each asset's notes).
Every fixture has a glowing part in the `bulb` swatch (Neon) that holds its light.

Brief - TableLampA
- Bedside / side-table lamp, seen at waist height next to a bed or sofa.
- Size: ~1.0 dia x 1.45 H studs (the old nightstand lamp was ~1.36 tall at scale 0.85).
- Silhouette: rounded ceramic gourd base under a wide tapered drum shade with a small finial on top.
- Parts: Base (ceramic, lathe), Neck (brass collar sunk into the base), Stem (brass rod up to the finial),
  Bulb (glows, holds the PointLight), Shade (fabric drum with real wall thickness, open top and bottom),
  Spider x3 (brass spokes from the stem into the shade wall), Finial (brass, sits on the stem top).
- Budget: <= 1500 tris.
TableLampB / TableLampC: the same lamp with a white porcelain base (consoles, nightstands) and an all-brass base
(side tables), as the old house uses both.

Brief - the rest (seen from standing height, ~5-stud avatar; ceiling pieces seen from below)
- CeilingLightA / B: flush dome, 2.5 / 3.2 dia x ~0.75. White canopy with a rolled edge, thin brass band, glowing
  frosted dome diffuser, small brass finial at the bottom. Silhouette: a shallow glowing bowl hugging the ceiling.
- PendantA (kitchen island): black metal dome shade 1.5 dia, white inside, glowing globe bulb, black socket,
  cord up to a round canopy. Drop matches the old house (shade bottom 7.6 above the floor under a 14 ceiling).
- ChandelierLinearA (dining): brass bar 6.8 long on two rods from two round canopies, three brass bell shades
  (white inside) with globe bulbs. Shade bottoms 8.1 above the floor under a 14 ceiling.
- FloorLampA: weighted black base, black pole with a brass coupling, fabric drum shade 1.4 dia, 5.6 tall.
- WallLanternA (porch / garage, wall pivot): black coach lantern: back plate, support bracket and scroll arm,
  pan, four corner posts, glass box, pyramid roof, cap and finial, candle sleeve and flame bulb.
- PorchPendantA: the same lantern hung on a rod from a round canopy (sloped porch ceiling).
- GarageLightA: LED wraparound shop light 4.6 x 1.5: white housing, glowing lens, grey end caps.
- StreetLampA: concrete footing, base flange with bolts, tapered galvanised pole with a hand-hole cover, curved
  arm, cobra-head housing with a glowing lens underneath and a photocell on top. 16.6 tall like the old one.
- VanityLightA (wall pivot): 3-light bath bar in brushed nickel: back plate, swept arms, cups, frosted globes.
- DeskLampA: articulated black desk lamp: base, knuckles, two arms, cone head with bulb (old office desk lamp).
- Budgets: small decor <= 600 where it is small, others <= 2,500 (street lamp <= 4,000).
"""

import math
import os
import sys

import bpy
from mathutils import Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox, smooth_profile  # noqa: E402
from gen_bath import RR, aim, loft, no_collide  # noqa: E402


def table_lamp(lib, name, base="ceramic_sage", shade="shade", metal="brass", s=1.0):
    with lib.asset(name, category="Lighting", collision="Hull") as a:
        # foot ring, then a smooth gourd body (no kinks), then the top lip
        body = smooth_profile([(0.25, 0.06), (0.3, 0.18), (0.33, 0.34), (0.29, 0.5), (0.19, 0.62), (0.11, 0.69)], 3)
        prof = [(0, 0), (0.2, 0), (0.24, 0.02), (0.245, 0.05)] + body + [(0.1, 0.74), (0, 0.74)]
        a.lathe("Base", [(r * s, z * s) for r, z in prof], base, seg=24)
        a.lathe("Neck", [(0, 0.7 * s), (0.09 * s, 0.7 * s), (0.1 * s, 0.74 * s), (0.07 * s, 0.82 * s),
                         (0.05 * s, 0.86 * s), (0, 0.86 * s)], metal, seg=16)
        a.tube("Stem", (0, 0, 0.84 * s), (0, 0, 1.42 * s), 0.02 * s, 0.02 * s, metal, seg=8)
        a.lathe("Bulb", [(0, 0.86 * s), (0.04 * s, 0.86 * s), (0.09 * s, 0.94 * s), (0.1 * s, 1.0 * s),
                         (0.07 * s, 1.07 * s), (0, 1.09 * s)], "bulb", seg=14)
        # drum shade: closed ring section (outer wall, rolled rims, inner wall)
        zb, zt = 0.86 * s, 1.4 * s
        rb, rt, t = 0.5 * s, 0.42 * s, 0.025 * s
        a.lathe("Shade", [(rb, zb), (rt, zt), (rt - t, zt), (rb - t, zb)], shade, seg=36, closed=True)
        for i in range(3):
            ang = i * math.tau / 3 + 0.3
            r_in = rt - t * 0.5
            a.tube(f"Spider{i}", (0, 0, 1.37 * s), (r_in * math.cos(ang), r_in * math.sin(ang), 1.37 * s), 0.012 * s,
                   0.012 * s, metal, seg=6)
        a.lathe("Finial", [(0, 1.4 * s), (0.035 * s, 1.4 * s), (0.05 * s, 1.44 * s), (0.04 * s, 1.49 * s),
                           (0, 1.51 * s)], metal, seg=12)
        a.light("Bulb", brightness=0.24, range_=10, color="FFDDB0")


# ------------------------------------------------------------------ helpers
def shell(a, role, pts, t, swatch, seg=28, loc=(0, 0, 0)):
    """Open shade wall with real thickness: outer (r, z) points bottom -> top, inner wall t further in."""
    prof = list(pts) + [(max(0.005, r - t), z) for r, z in reversed(pts)]
    return a.lathe(role, prof, swatch, seg=seg, loc=loc, closed=True)


def globe(a, role, cx, cy, z0, r, swatch="bulb", seg=12, neck=0.35):
    """Round bulb / globe sitting on z0 (a short neck into its holder)."""
    rn = r * neck
    prof = [(0, z0), (rn, z0)] + smooth_profile([(rn, z0), (r * 0.8, z0 + r * 0.35), (r, z0 + r),
                                                 (r * 0.75, z0 + r * 1.65), (0, z0 + r * 2)], 2)[1:]
    return a.lathe(role, prof, swatch, seg=seg, loc=(cx, cy, 0))


def canopy(a, role, cx, cy, top, r, h, swatch):
    """Round ceiling canopy, flat top at `top` (the ceiling contact), rolled lower edge."""
    return a.lathe(role, [(0, top - h), (r * 0.82, top - h), (r * 0.96, top - h * 0.8), (r, top - h * 0.4),
                          (r, top), (0, top)], swatch, seg=32, loc=(cx, cy, 0))


def ceiling_note(a, what, old):
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    h = hi.z - lo.z
    a.rec["notes"] = (f"{what} Ceiling fixture, bottom-centre pivot: its top ({h:.2f} above the pivot) is the ceiling "
                      f"contact, so place it with pivot y = ceiling - {h:.2f}. Old-house ceilings: 14.0 above the "
                      f"ground-floor floor, 13.0 upstairs and in the garage. Non-colliding. Replaces {old}.")


def wall_note(a, what, mount, old):
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    a.rec["notes"] = (f"{what} Wall pivot (centre of the back face, back = +Y): put the pivot on the wall face. "
                      f"The fixture is {hi.z - lo.z:.2f} tall, so its bottom is {(hi.z - lo.z) / 2:.2f} below the pivot. "
                      f"{mount} Replaces {old}.")


# ------------------------------------------------------------------ CeilingLight
def ceiling_light(lib, name, r=1.25, old=""):
    with lib.asset(name, category="Lighting", collision="Box") as a:
        H = 0.62 + r * 0.1
        canopy(a, "Canopy", 0, 0, H, r * 0.94, 0.17, "paint_w")
        a.lathe("Band", [(0, H - 0.23), (r * 0.9, H - 0.23), (r * 0.93, H - 0.2), (r * 0.93, H - 0.16),
                         (r * 0.9, H - 0.13), (0, H - 0.13)], "brass", seg=32)
        top = H - 0.21
        dome = smooth_profile([(r * 0.87, top), (r * 0.85, top - 0.12), (r * 0.72, top - 0.3),
                               (r * 0.45, top - 0.43), (0.0, top - 0.48)], 3)
        a.lathe("Diffuser", [(0, top)] + dome, "bulb", seg=28)
        fz = top - 0.5
        a.lathe("Finial", [(0, fz + 0.06), (0.09, fz + 0.06), (0.1, fz + 0.03), (0.06, 0.0), (0, 0.0)], "brass", seg=14)
        # shift so the finial tip is z = 0 (it already is: fz + ... -> keep the bottom at 0)
        no_collide(a)
        a.light("Diffuser", brightness=round(0.3 + (r - 1.25) * 0.18, 2), range_=round(18 + (r - 1.25) * 12), color="FFE6C4")
        ceiling_note(a, f"Flush dome ceiling light, {2 * r * 0.94:.2f} dia.", old)


# ------------------------------------------------------------------ PendantA (kitchen island)
def pendant(lib, name="PendantA", H=6.4):
    with lib.asset(name, category="Lighting", collision="Box") as a:
        pts = [(0.75, 0.0), (0.745, 0.05)] + smooth_profile(
            [(0.74, 0.08), (0.66, 0.34), (0.5, 0.6), (0.3, 0.8), (0.17, 0.92), (0.13, 1.02)], 2)[1:]
        shell(a, "Shade", pts, 0.025, "blk_metal", seg=24)
        liner = [(0.72, 0.06), (0.64, 0.34), (0.48, 0.6), (0.28, 0.8), (0.15, 0.92)]
        shell(a, "Liner", liner, 0.012, "paint_w", seg=24)
        a.lathe("Socket", [(0, 0.78), (0.1, 0.78), (0.12, 0.82), (0.12, 1.1), (0.1, 1.16), (0, 1.16)], "blk_metal",
                seg=16)
        globe(a, "Bulb", 0, 0, 0.47, 0.17, neck=0.5)
        a.tube("Cord", (0, 0, 1.12), (0, 0, H - 0.08), 0.025, 0.025, "blk_metal", seg=8)
        a.lathe("Grip", [(0, H - 0.3), (0.05, H - 0.3), (0.06, H - 0.25), (0.06, H - 0.12), (0, H - 0.1)],
                "blk_metal", seg=10)
        canopy(a, "Canopy", 0, 0, H, 0.36, 0.12, "blk_metal")
        no_collide(a)
        a.light("Bulb", brightness=0.27, range_=14, color="FFDDB0")
        ceiling_note(a, f"Kitchen island pendant (black dome shade 1.5 dia, drop {H:.1f}). Old island: two of "
                        f"them 4.0 apart.", "Kitchen_Pendants (one per shade)")


# ------------------------------------------------------------------ ChandelierLinearA (dining)
def chandelier(lib, name="ChandelierLinearA", H=5.9):
    with lib.asset(name, category="Lighting", collision="Box") as a:
        bell = [(0.6, 0.0), (0.6, 0.05)] + smooth_profile(
            [(0.59, 0.08), (0.5, 0.3), (0.34, 0.6), (0.2, 0.78), (0.12, 0.86)], 1)[1:]
        for i, x in enumerate((-2.4, 0.0, 2.4)):
            shell(a, f"Bell{i}", bell, 0.022, "brass", seg=18, loc=(x, 0, 0))
            shell(a, f"Liner{i}", [(0.572, 0.05), (0.48, 0.3), (0.32, 0.6), (0.18, 0.78)], 0.01, "paint_w", seg=18,
                  loc=(x, 0, 0))
            a.lathe(f"Socket{i}", [(0, 0.6), (0.08, 0.6), (0.1, 0.64), (0.1, 0.92), (0, 0.92)], "blk_metal", seg=12,
                    loc=(x, 0, 0))
            globe(a, f"Bulb{i}", x, 0, 0.3, 0.16, neck=0.5)
            a.tube(f"Stem{i}", (x, 0, 0.86), (x, 0, 1.02), 0.04, 0.04, "brass", seg=10)
        a.rbox("Bar", (-3.4, -0.17, 1.0), (3.4, 0.17, 1.18), "brass", bev=0.05, seg=2)
        for i, x in enumerate((-2.2, 2.2)):
            a.lathe(f"Cap{i}", [(0, 1.16), (0.08, 1.16), (0.08, 1.24), (0.05, 1.28), (0, 1.28)], "brass", seg=10,
                    loc=(x, 0, 0))
            a.tube(f"Rod{i}", (x, 0, 1.24), (x, 0, H - 0.08), 0.022, 0.022, "blk_metal", seg=8)
            canopy(a, f"Canopy{i}", x, 0, H, 0.3, 0.12, "brass")
        no_collide(a)
        a.light("Bulb0", brightness=0.33, range_=18, color="FFDDB0")
        ceiling_note(a, "Dining linear chandelier, 6.8 long, three bell shades (shade bottoms 8.1 above the floor "
                        "under a 14 ceiling). The light sits on the merged bulbs (centre bulb).", "Dining_Pendant")


# ------------------------------------------------------------------ FloorLampA
def floor_lamp(lib, name="FloorLampA"):
    with lib.asset(name, category="Lighting", collision="Hull") as a:
        a.lathe("Base", [(0, 0), (0.43, 0), (0.46, 0.03), (0.46, 0.08), (0.4, 0.13)] +
                smooth_profile([(0.4, 0.13), (0.22, 0.19), (0.09, 0.22)], 3)[1:] + [(0, 0.22)], "blk_metal", seg=28)
        a.lathe("Ring", [(0, 0.17), (0.3, 0.17), (0.31, 0.19), (0.29, 0.2), (0, 0.2)], "brass", seg=24)
        a.tube("Pole", (0, 0, 0.18), (0, 0, 4.75), 0.05, 0.045, "blk_metal", seg=10)
        a.lathe("Coupling", [(0, 2.45), (0.06, 2.45), (0.075, 2.5), (0.075, 2.6), (0.06, 2.65), (0, 2.65)], "brass",
                seg=12)
        a.lathe("Socket", [(0, 4.7), (0.08, 4.7), (0.1, 4.75), (0.1, 4.98), (0, 4.98)], "brass", seg=12)
        globe(a, "Bulb", 0, 0, 4.95, 0.14, neck=0.55)
        a.tube("Stem", (0, 0, 4.95), (0, 0, 5.62), 0.022, 0.022, "brass", seg=8)
        zb, zt, rb, rt, t = 4.55, 5.6, 0.7, 0.58, 0.025
        a.lathe("Shade", [(rb, zb), (rt, zt), (rt - t, zt), (rb - t, zb)], "shade", seg=40, closed=True)
        for i in range(3):
            ang = i * math.tau / 3 + 0.3
            r_in = rt - t * 0.5
            a.tube(f"Spider{i}", (0, 0, 5.55), (r_in * math.cos(ang), r_in * math.sin(ang), 5.55), 0.014, 0.014,
                   "brass", seg=6)
        a.lathe("Finial", [(0, 5.6), (0.04, 5.6), (0.055, 5.64), (0.045, 5.69), (0, 5.71)], "brass", seg=12)
        a.light("Bulb", brightness=0.27, range_=14, color="FFDDB0")
        a.rec["notes"] = ("Floor lamp, 1.4 dia shade, 5.7 tall, bottom-centre pivot on the floor. Replaces "
                          "Office_FloorLamp, Living_FloorLamp, Living_FloorLamp2, Family_FloorLamp.")


# ------------------------------------------------------------------ lanterns
def lantern(a, cx, cy, z0, w=1.0, gh=1.1, hook=False):
    """Black coach lantern standing on z0, centred on (cx, cy). Returns the top z (cap top)."""
    hw = w / 2
    a.rbox("Pan", (cx - hw * 0.82, cy - hw * 0.82, z0), (cx + hw * 0.82, cy + hw * 0.82, z0 + 0.14), "blk_metal",
           bev=0.03, seg=2, taper=(1 / 0.82, 1 / 0.82))
    a.lathe("PanKnob", [(0, z0 - 0.1), (0.05, z0 - 0.09), (0.08, z0 - 0.02), (0.07, z0 + 0.02), (0, z0 + 0.02)],
            "blk_metal", seg=12, loc=(cx, cy, 0))
    g0, g1 = z0 + 0.13, z0 + 0.13 + gh
    gi = hw - 0.07
    a.rbox("Glass", (cx - gi, cy - gi, g0), (cx + gi, cy + gi, g1), "glass", bev=0.015, seg=1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = cx + sx * gi, cy + sy * gi
            a.rbox(f"Post{sx}{sy}", (px - 0.045, py - 0.045, z0 + 0.1), (px + 0.045, py + 0.045, g1 + 0.04),
                   "blk_metal", bev=0.012)
    a.rbox("Band", (cx - hw + 0.02, cy - hw + 0.02, g1 - 0.03), (cx + hw - 0.02, cy + hw - 0.02, g1 + 0.08),
           "blk_metal", bev=0.025, seg=2)
    rh = 0.34 * w
    a.rbox("Roof", (cx - hw - 0.06, cy - hw - 0.06, g1 + 0.07), (cx + hw + 0.06, cy + hw + 0.06, g1 + 0.07 + rh),
           "blk_metal", bev=0.03, seg=2, taper=(0.3, 0.3))
    ct = g1 + 0.07 + rh
    a.rbox("Cap", (cx - 0.13 * w, cy - 0.13 * w, ct - 0.03), (cx + 0.13 * w, cy + 0.13 * w, ct + 0.08), "blk_metal",
           bev=0.025, seg=2)
    top = ct + 0.08
    if hook:
        a.sweep("Loop", [(cx, cy, top - 0.03), (cx - 0.08, cy, top + 0.06), (cx, cy, top + 0.16),
                         (cx + 0.08, cy, top + 0.06), (cx, cy, top - 0.03)], 0.025, "blk_metal", res=6)
        top += 0.16
    else:
        a.lathe("Finial", [(0, top - 0.02), (0.05, top - 0.02), (0.06, top + 0.04), (0.03, top + 0.1),
                           (0, top + 0.12)], "blk_metal", seg=12, loc=(cx, cy, 0))
        top += 0.12
    # candle sleeve + flame bulb
    a.tube("Sleeve", (cx, cy, z0 + 0.12), (cx, cy, z0 + 0.12 + gh * 0.42), 0.07, 0.07, "paint_w", seg=12)
    zf = z0 + 0.12 + gh * 0.42 - 0.02
    a.lathe("Bulb", [(0, zf), (0.05, zf)] + smooth_profile([(0.05, zf), (0.1, zf + 0.12), (0.09, zf + 0.25),
                                                            (0.0, zf + 0.42)], 3)[1:], "bulb", seg=14, loc=(cx, cy, 0))
    return top


def wall_lantern(lib, name="WallLanternA"):
    with lib.asset(name, category="Lighting", collision="Box", pivot="wall") as a:
        w = 1.0
        cy = -0.16 - 0.14 - w / 2               # plate front -0.16, 0.14 clear, then the lantern
        z0 = 0.35
        top = lantern(a, 0, cy, z0, w, 1.1)
        a.rbox("Plate", (-0.3, -0.16, 0.05), (0.3, 0.0, top - 0.25), "blk_metal", bev=0.04, seg=2)
        # support bracket under the pan, and a scroll arm from the plate to the roof cap
        a.rbox("Bracket", (-0.07, -0.18, z0 - 0.08), (0.07, cy + 0.1, z0 + 0.03), "blk_metal", bev=0.02)
        a.sweep("Brace", [(0, -0.1, 0.15), (0, -0.25, 0.2), (0, -0.4, z0 - 0.05)], 0.03, "blk_metal", res=6)
        cap_z = top - 0.2
        a.sweep("Arm", [(0, -0.12, cap_z - 0.5), (0, -0.3, cap_z - 0.2), (0, -0.48, cap_z + 0.06),
                        (0, cy + 0.12, cap_z + 0.02)], 0.035, "blk_metal", res=8)
        no_collide(a)
        a.light("Bulb", brightness=0.24, range_=12, color="FFD9A0")
        wall_note(a, "Porch / garage coach lantern.", "Old mount heights (pivot above the ground): porch 7.6, "
                  "garage 8.6.", "Light_Porch_L, Light_Porch_R, Light_Garage_L, Light_Garage_R")


def porch_pendant(lib, name="PorchPendantA", H=2.4):
    with lib.asset(name, category="Lighting", collision="Box") as a:
        w = 1.15
        top = lantern(a, 0, 0, 0.1, w, 1.0, hook=True)
        a.sweep("Hook", [(0.0, 0, top - 0.12), (-0.07, 0, top - 0.03), (0.0, 0, top + 0.06)], 0.022, "blk_metal",
                res=6)
        a.tube("Rod", (0, 0, top + 0.02), (0, 0, H - 0.08), 0.035, 0.035, "blk_metal", seg=10)
        canopy(a, "Canopy", 0, 0, H, 0.3, 0.12, "blk_metal")
        no_collide(a)
        a.light("Bulb", brightness=0.27, range_=14, color="FFD9A0")
        ceiling_note(a, "Hanging porch lantern (old porch ceiling is sloped; the canopy top is level).",
                     "Light_PorchCeiling")


# ------------------------------------------------------------------ GarageLightA
def garage_light(lib, name="GarageLightA"):
    with lib.asset(name, category="Lighting", collision="Box") as a:
        L, W = 4.6, 1.5
        a.rbox("Housing", (-L / 2, -0.45, 0.28), (L / 2, 0.45, 0.46), "paint_w", bev=0.06, seg=2)
        a.rbox("Lens", (-L / 2 + 0.1, -W / 2, 0.0), (L / 2 - 0.1, W / 2, 0.34), "bulb", bev=0.15,
               seg=3)
        for sx in (-1, 1):
            xa, xb = sorted((sx * (L / 2 - 0.22), sx * (L / 2 - 0.03)))
            a.rbox(f"End{sx}", (xa, -W / 2 - 0.03, -0.02), (xb, W / 2 + 0.03, 0.38), "plastic_g", bev=0.08, seg=2)
            a.rbox(f"Clip{sx}", (sx * 1.2 - 0.15, -0.3, 0.44), (sx * 1.2 + 0.15, 0.3, 0.5), "steel_dk", bev=0.015)
        no_collide(a)
        a.light("Lens", brightness=0.42, range_=22, color="F2F5FF")
        ceiling_note(a, "LED wraparound garage shop light, 4.6 x 1.5.", "Light_GarageCeiling")


# ------------------------------------------------------------------ StreetLampA
def street_lamp(lib, name="StreetLampA"):
    with lib.asset(name, category="Lighting", collision="Default") as a:
        a.rbox("Footing", (-0.8, -0.8, 0.0), (0.8, 0.8, 0.3), "concrete", bev=0.06, seg=2)
        a.lathe("Flange", [(0, 0.28), (0.6, 0.28), (0.62, 0.34), (0.6, 0.4), (0.42, 0.48), (0.34, 0.62),
                           (0, 0.62)], "steel_dk", seg=24)
        for i in range(4):
            ang = R(45 + 90 * i)
            x, y = 0.48 * math.cos(ang), 0.48 * math.sin(ang)
            a.lathe(f"Bolt{i}", [(0, 0.38), (0.06, 0.38), (0.06, 0.46), (0.04, 0.5), (0, 0.5)], "steel", seg=6,
                    loc=(x, y, 0))
        a.lathe("Pole", [(0, 0.55), (0.32, 0.55), (0.2, 15.5), (0.16, 15.6), (0, 15.62)], "steel_dk", seg=16)
        a.rbox("Hatch", (-0.14, -0.33, 1.3), (0.14, -0.22, 1.9), "steel_dk", bev=0.03, seg=2)
        # arm: up out of the pole and over to the head (front = -Y, over the street)
        a.sweep("Arm", [(0, 0, 14.7), (0, -0.25, 15.25), (0, -1.0, 15.75), (0, -2.2, 15.98), (0, -3.2, 16.02)],
                0.11, "steel_dk", res=8)
        a.tube("Collar", (0, -0.12, 14.85), (0, -0.12, 15.25), 0.24, 0.22, "steel_dk", seg=12)
        # cobra head: lofted along -Y (local y -> world z)
        M = aim((0, -3.05, 16.02), (0, -1, 0))
        secs = [RR(0.2, 0.17, 0.12, 0.0), RR(0.34, 0.24, 0.16, 0.2), RR(0.44, 0.27, 0.2, 0.6),
                RR(0.45, 0.25, 0.2, 1.2), RR(0.36, 0.19, 0.16, 1.75), RR(0.18, 0.1, 0.08, 2.0)]
        loft(a, "Head", secs, "steel_dk", k=4, cap0=True, cap1=True, M=M)
        a.rbox("Bulb", (-0.33, -4.75, 15.74), (0.33, -3.45, 15.9), "bulb", bev=0.07, seg=2)
        a.rbox("LensRim", (-0.38, -4.8, 15.8), (0.38, -3.4, 15.88), "steel_dk", bev=0.03, seg=1)
        a.lathe("Photocell", [(0, 16.15), (0.13, 16.15), (0.14, 16.28), (0.1, 16.38), (0, 16.4)], "plastic_g", seg=12,
                loc=(0, -3.65, 0))
        a.light("Bulb", brightness=0.6, range_=40, color="FFE2B8", shadows=True)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        off = (lo.y + hi.y) / 2
        a.rec["notes"] = (f"Cobra-head street lamp, {hi.z - lo.z:.1f} tall, head over the street on the -Y side "
                          f"(front). The pivot is the bounding-box bottom centre, so the pole stands {-off:.2f} behind "
                          f"the pivot (toward the back / +Y). Collision Default (pole and arm only matter). "
                          f"Replaces StreetLamp.")


# ------------------------------------------------------------------ VanityLightA
def vanity_light(lib, name="VanityLightA"):
    with lib.asset(name, category="Lighting", collision="Box", pivot="wall") as a:
        a.rbox("Plate", (-1.8, -0.14, 0.0), (1.8, 0.0, 0.32), "steel", bev=0.06, seg=3)
        for i, x in enumerate((-1.2, 0.0, 1.2)):
            a.lathe(f"Boss{i}", [(0, 0), (0.09, 0), (0.09, 0.05), (0.06, 0.08), (0, 0.08)], "steel", seg=12,
                    loc=(x, -0.12, 0.16), rot=(R(90), 0, 0))
            a.sweep(f"Arm{i}", [(x, -0.12, 0.16), (x, -0.32, 0.2), (x, -0.44, 0.32)], 0.035, "steel", res=6)
            cz = 0.3
            a.lathe(f"Cup{i}", [(0, cz), (0.06, cz), (0.14, cz + 0.06), (0.18, cz + 0.16), (0.16, cz + 0.18),
                                (0, cz + 0.18)], "steel", seg=16, loc=(x, -0.46, 0))
            globe(a, f"Bulb{i}", x, -0.46, cz + 0.13, 0.25, neck=0.5, seg=16)
        no_collide(a)
        a.light("Bulb1", brightness=0.3, range_=14, color="FFF0DC")
        wall_note(a, "3-light bath vanity bar (brushed nickel, frosted globes), 3.6 wide.",
                  "Mount over the mirror: old mirrors top out 7.5 above the floor, so pivot ~8.0 above the floor.",
                  "nothing (new: the old bathrooms had only ceiling lights)")


# ------------------------------------------------------------------ DeskLampA
def desk_lamp(lib, name="DeskLampA"):
    with lib.asset(name, category="Lighting", collision="Hull") as a:
        a.lathe("Base", [(0, 0), (0.3, 0), (0.32, 0.03), (0.3, 0.07)] +
                smooth_profile([(0.3, 0.07), (0.15, 0.11), (0.07, 0.12)], 2)[1:] + [(0, 0.12)], "blk_metal", seg=24)
        a.lathe("Post", [(0, 0.1), (0.05, 0.1), (0.05, 0.2), (0, 0.2)], "brass", seg=10)
        e0, e1, e2 = (0, 0.05, 0.2), (0, 0.22, 1.05), (0, -0.3, 1.32)
        for i, p in enumerate((e0, e1, e2)):
            a.tube(f"Knuckle{i}", (p[0] - 0.06, p[1], p[2]), (p[0] + 0.06, p[1], p[2]), 0.05, 0.05, "brass", seg=10)
        a.tube("ArmLow", e0, e1, 0.03, 0.03, "blk_metal", seg=8)
        a.tube("ArmUp", e1, e2, 0.03, 0.03, "blk_metal", seg=8)
        rot = Euler((R(-35), 0, 0))
        # cone head: apex at the joint, rim down and forward
        pts = [(0.3, -0.48), (0.29, -0.44)] + smooth_profile([(0.28, -0.42), (0.2, -0.24), (0.1, -0.08),
                                                              (0.07, 0.0)], 2)[1:]
        prof = list(pts) + [(max(0.005, r - 0.02), z) for r, z in reversed(pts)]
        a.lathe("Head", prof, "blk_metal", seg=18, loc=e2, rot=rot, closed=True)
        a.lathe("Cap", [(0, -0.02), (0.075, -0.02), (0.075, 0.06), (0.04, 0.1), (0, 0.1)], "blk_metal", seg=12,
                loc=e2, rot=rot)
        a.lathe("Bulb", [(0, 0.0), (0.05, 0.0)] + smooth_profile([(0.05, -0.02), (0.1, -0.16), (0.09, -0.26),
                                                                      (0.0, -0.32)], 2)[1:], "bulb", seg=12, loc=e2,
                rot=rot)
        a.light("Bulb", brightness=0.21, range_=8, color="FFE6C4")
        a.rec["notes"] = ("Articulated desk lamp, head aimed down at the desk in front (-Y). Bottom-centre pivot on the "
                          "desk top. Replaces the desk lamp inside the old office desk model.")


# ------------------------------------------------------------------ office ceiling lights
def troffer(lib, name, L, W):
    with lib.asset(name, category="Lighting", collision="Box") as a:
        H, rw = 0.35, 0.14
        # trim rails around the opening (white steel), then the recessed housing tray above them
        for sy in (-1, 1):
            ya, yb = sorted((sy * (W / 2 - rw), sy * W / 2))
            a.rbox(f"RailL{sy}", (-L / 2, ya, 0.0), (L / 2, yb, 0.15), "paint_w", bev=0.03, seg=2)
        for sx in (-1, 1):
            xa, xb = sorted((sx * (L / 2 - rw), sx * L / 2))
            a.rbox(f"RailW{sx}", (xa, -W / 2 + rw, 0.0), (xb, W / 2 - rw, 0.15), "paint_w", bev=0.03, seg=2)
        a.rbox("Housing", (-L / 2 + 0.03, -W / 2 + 0.03, 0.14), (L / 2 - 0.03, W / 2 - 0.03, H), "paint_w", bev=0.04,
               seg=2)
        a.rbox("Glow", (-L / 2 + rw - 0.02, -W / 2 + rw - 0.02, 0.1), (L / 2 - rw + 0.02, W / 2 - rw + 0.02, 0.16),
               "bulb", bev=0.02, seg=1)
        # 2 thin parabolic baffles under the lens: each a shallow V of two tilted slats
        bl = L - 2 * rw - 0.1
        for i, y0 in enumerate((-W * 0.22, W * 0.22)):
            for sg in (-1, 1):
                a.rbox(f"Baffle{i}{sg}", (-bl / 2, y0 + sg * 0.07 - 0.012, 0.0), (bl / 2, y0 + sg * 0.07 + 0.012, 0.13),
                       "paint_w", bev=0.006, seg=1, rot=(sg * R(32), 0, 0))
        no_collide(a)
        a.light("Glow", brightness=0.3, range_=24, color="F2F5FF")
        ceiling_note(a, f"Recessed office troffer {L:g} x {W:g}, white steel frame, glowing diffuser, 2 thin baffles. "
                        f"Light is a PointLight on the diffuser (range 24 for a 14 ceiling).", "nothing (new, office)")


def linear_pendant(lib, name="LinearPendantA", L=6.0, drop=1.5):
    with lib.asset(name, category="Lighting", collision="Box") as a:
        bh = 0.3
        H = bh + drop
        a.rbox("Body", (-L / 2, -0.2, 0.08), (L / 2, 0.2, bh), "paint_w", bev=0.07, seg=3)
        a.rbox("Glow", (-L / 2 + 0.12, -0.14, 0.0), (L / 2 - 0.12, 0.14, 0.14), "bulb", bev=0.05, seg=2)
        for sx in (-1, 1):
            xa, xb = sorted((sx * L / 2, sx * (L / 2 - 0.1)))
            a.rbox(f"Cap{sx}", (xa, -0.22, 0.04), (xb, 0.22, bh + 0.02), "steel", bev=0.04, seg=2)
        for i, x in enumerate((-L * 0.3, L * 0.3)):
            a.tube(f"Cable{i}", (x, 0, bh), (x, 0, H - 0.05), 0.016, 0.016, "steel_dk", seg=6)
            a.rbox(f"Clamp{i}", (x - 0.06, -0.06, bh - 0.02), (x + 0.06, 0.06, bh + 0.1), "steel", bev=0.02)
            canopy(a, f"Canopy{i}", x, 0, H, 0.2, 0.09, "steel")
        no_collide(a)
        a.light("Glow", brightness=0.3, range_=24, color="F2F5FF")
        ceiling_note(a, f"Slim suspended linear LED bar, {L:g} long, 2 cables, {drop:g} drop from the bar top "
                        f"to the ceiling. For the conference room.", "nothing (new, office)")


if __name__ == "__main__":
    lib = Library("gen_lighting")
    table_lamp(lib, "TableLampA")
    table_lamp(lib, "TableLampB", base="porcelain")
    table_lamp(lib, "TableLampC", base="brass")
    for a_ in lib.assets[1:]:
        a_["notes"] = ("Table lamp, same as TableLampA with a " + ("white porcelain" if a_["name"] == "TableLampB"
                       else "brass") + " base. Scale the model (0.85-1.0) for nightstands and consoles.")
    floor_lamp(lib)
    desk_lamp(lib)
    ceiling_light(lib, "CeilingLightA", 1.25, "Light_Ceiling_<room> + _Glow for Office, Foyer, Laundry, HalfBath, "
                  "Pantry, Hall, StairHall, Bedroom2, Bathroom2, Bedroom3, UpperHall_W, UpperHall_E, Stairwell, "
                  "MasterBath, WalkInCloset")
    ceiling_light(lib, "CeilingLightB", 1.6, "Light_Ceiling_<room> + _Glow for Living, Family, MasterBedroom, Garage")
    pendant(lib)
    chandelier(lib)
    porch_pendant(lib)
    garage_light(lib)
    wall_lantern(lib)
    vanity_light(lib)
    street_lamp(lib)
    troffer(lib, "TrofferA", 4.0, 2.0)
    troffer(lib, "TrofferSquareA", 2.0, 2.0)
    linear_pendant(lib)
    lib.finish()
