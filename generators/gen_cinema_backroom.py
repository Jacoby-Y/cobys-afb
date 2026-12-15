"""Big Boy Movies back of house (bug #55): plain commercial service gear for the stock room, janitor's closet,
electrical room, restrooms and corridors. Not deco: painted steel, stainless, grey plastic, printed cardboard.

Front = -Y, 1 unit = 1 stud (1 ft = 1.5 studs), pivot bottom centre (wall items: back centre). Studio category:
CinemaProps.

- FireExtinguisherA 0.74 x 0.86 x 2.55 (wall): 10 lb ABC extinguisher in a steel wall bracket (back plate + hook
  under the valve collar + front strap). Red cylinder, cream front label, chrome valve, black carry/squeeze levers,
  gauge, yellow safety pin, black hose clipped to the strap. Mount the pivot ~3.5 above the floor.
- ToiletPaperCaseA 2.6 x 2.0 x 1.6: taped cardboard case of toilet paper, blue print band + roll icons, hand holes.
- PaperTowelCaseA 2.8 x 1.9 x 1.7: taped cardboard case of paper towels, green print band + roll icons.
- ToiletPaperCaseOpenA 2.6 x 2.0 x 1.6 (flaps out to 3.3 x 2.7): opened case, flaps folded out, top layer of rolls.
- CleaningBottlesA 1.75 x 0.8 x 1.45: two trigger spray bottles (blue, green) + a 1 gal jug with a handle.
  Shelf / cart decor, non-colliding.
- SyrupBottlesA 1.5 x 0.45 x 1.85: three 750 ml flavour syrup bottles with pumps (cherry, cola, lemon). Shelf decor,
  non-colliding.
- CO2TankRackA 2.85 x 1.45 x 6.65: two 50 lb beverage CO2 cylinders in a wall rack (uprights + two cradle bars,
  one chain per tank), regulator with two gauges on the left tank, red hose up to the wall.
- IceMachineA 3.8 x 4.35 x 8.25: modular ice maker head on a stainless storage bin, louvred head front, angled bin
  door (IceMachineA_BinDoor, hinge on its top edge, lifts up), adjustable legs. Collision Box.
- JanitorCartA 5.9 x 2.8 x 4.85: grey plastic janitor cart: yellow vinyl trash bag on a frame at the -X end, two
  shelves + top tray with bottles, push handle at +X, big rear wheels + front casters.
- FloorDrainA 1.0 x 1.0 x 0.04: round stainless floor drain grate (flanged rim, slotted grate over a dark sump).
  Sits on the floor surface, non-colliding.
- ConduitRunA 0.8 x 0.4 x 8.0 (wall): two grey EMT conduits running up from a 4" junction box, one-hole straps
  every ~2.3. Pivot = back centre; rotate the model 90 deg about the wall normal for a horizontal run.
- ConduitRunLongA 0.8 x 0.4 x 12.0 (wall): same, 12 long, a junction box at both ends.
"""

import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R, smooth_profile  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402
from gen_bath import C, RR, loft, no_collide, join_parts  # noqa: E402

CAT = "CinemaProps"

PALETTE.update({
    "cardboard_dk": ("957048", 0.9, 0.0, "SmoothPlastic", 0),      # same as gen_clutter
    "cbk_ext_red": ("B3202A", 0.4, 0.0, "SmoothPlastic", 0),       # extinguisher red
    "cbk_label": ("EDE6D3", 0.6, 0.0, "SmoothPlastic", 0),          # printed labels
    "cbk_pin_yel": ("E8B925", 0.45, 0.0, "SmoothPlastic", 0),       # safety pin / caution yellow
    "cbk_tape": ("C9A46E", 0.35, 0.0, "SmoothPlastic", 0),          # packing tape on cardboard
    "cbk_print_blue": ("2D5C9E", 0.75, 0.0, "SmoothPlastic", 0),    # carton print
    "cbk_print_grn": ("3F7F4C", 0.75, 0.0, "SmoothPlastic", 0),     # carton print
    "cbk_roll": ("F3F1EA", 0.9, 0.0, "SmoothPlastic", 0),           # toilet paper / towel rolls
    "cbk_core": ("A98760", 0.9, 0.0, "SmoothPlastic", 0),           # roll cores
    "cbk_spray_blue": ("3C8FD0", 0.3, 0.0, "SmoothPlastic", 0),     # glass cleaner
    "cbk_spray_grn": ("5FAE4E", 0.3, 0.0, "SmoothPlastic", 0),      # all-purpose cleaner
    "cbk_jug": ("E8E4D8", 0.4, 0.0, "SmoothPlastic", 0),            # HDPE jug
    "cbk_syrup_cherry": ("8E1B2A", 0.25, 0.0, "SmoothPlastic", 0),
    "cbk_syrup_cola": ("3A1E14", 0.25, 0.0, "SmoothPlastic", 0),
    "cbk_syrup_lemon": ("D9B22E", 0.25, 0.0, "SmoothPlastic", 0),
    "cbk_tank": ("5E6B66", 0.45, 0.2, "SmoothPlastic", 0),          # painted CO2 cylinder
    "cbk_hose_red": ("A3282B", 0.6, 0.0, "SmoothPlastic", 0),
    "cbk_gauge": ("F2F0EA", 0.4, 0.0, "SmoothPlastic", 0),
    "cbk_cart_grey": ("5B6066", 0.55, 0.0, "SmoothPlastic", 0),     # janitor cart plastic
    "cbk_bag_yel": ("E2B421", 0.7, 0.0, "SmoothPlastic", 0),        # vinyl cart bag
    "cbk_conduit": ("A9AEB2", 0.35, 0.6, "SmoothPlastic", 0),       # galvanised EMT
})
REFLECTANCE.update({"cbk_conduit": 0.06})


# ------------------------------------------------------------------ helpers
def arc_panel(a, role, cx, cy, r0, r1, a0, a1, z0, z1, swatch, n=8):
    """Curved panel (label, band) around a vertical axis at (cx, cy): radii r0..r1, angles a0..a1 (deg), z0..z1."""
    bm = bmesh.new()
    rows = []
    for r in (r0, r1):
        for z in (z0, z1):
            rows.append([bm.verts.new((cx + r * math.cos(R(a0 + (a1 - a0) * i / n)),
                                       cy + r * math.sin(R(a0 + (a1 - a0) * i / n)), z)) for i in range(n + 1)])
    ib, it, ob, ot = rows
    for i in range(n):
        bm.faces.new((ob[i], ob[i + 1], ot[i + 1], ot[i]))
        bm.faces.new((ib[i + 1], ib[i], it[i], it[i + 1]))
        bm.faces.new((it[i], ot[i], ot[i + 1], it[i + 1]))
        bm.faces.new((ib[i + 1], ob[i + 1], ob[i], ib[i]))
    for e in (0, n):
        bm.faces.new((ib[e], ob[e], ot[e], it[e]))
    return a._finish(role, bm, swatch)


def ring(a, role, Rr, r, swatch, loc=(0, 0, 0), rot=(0, 0, 0), seg=12, k=6):
    """Torus: ring radius Rr, tube radius r, axis = local Z."""
    prof = [(Rr + r * math.cos(math.tau * i / k), r * math.sin(math.tau * i / k)) for i in range(k)]
    return a.lathe(role, prof, swatch, seg=seg, loc=loc, rot=rot, closed=True)


def disc_y(a, role, x, y, z, rad, depth, swatch, seg=12, front=True):
    """Thin disc on a -Y facing surface: back at y, front at y - depth."""
    return a.lathe(role, [(0, 0), (rad, 0), (rad, depth * 0.7), (rad * 0.85, depth), (0, depth)], swatch, seg=seg,
                   loc=(x, y, z), rot=(R(90), 0, 0))


# ------------------------------------------------------------------ fire extinguisher
def extinguisher(lib, name="FireExtinguisherA"):
    note = ("10 lb ABC fire extinguisher in a steel wall bracket, 0.74 x 0.86 x 2.55. Pivot = back centre (wall). "
            "Mount with the bottom ~2.6 above the floor (pivot ~3.9). Front label is cream (no text).")
    with lib.asset(name, category=CAT, collision="Box", pivot="wall", notes=note) as a:
        cy = -0.48      # cylinder axis
        rad = 0.33
        prof = smooth_profile([(0.0, 0.0), (0.27, 0.0), (0.325, 0.05), (rad, 0.16), (rad, 1.78), (0.31, 1.94),
                               (0.22, 2.04), (0.12, 2.08), (0.0, 2.09)], 2)
        a.lathe("Body", prof, "cbk_ext_red", seg=20, loc=(0, cy, 0))
        a.lathe("Foot", [(0, -0.0), (0.3, 0.0), (0.335, 0.03), (0.335, 0.09), (0.0, 0.09)], "black", seg=20,
                loc=(0, cy, 0.0))
        arc_panel(a, "Label", 0, cy, rad - 0.01, rad + 0.012, 215, 325, 0.55, 1.45, "cbk_label")
        arc_panel(a, "LabelBand", 0, cy, rad - 0.008, rad + 0.016, 215, 325, 1.32, 1.4, "cbk_ext_red", n=8)
        # neck + valve
        a.tube("Neck", (0, cy, 2.05), (0, cy, 2.2), 0.1, 0.09, "chrome", seg=10)
        a.lathe("Collar", [(0, 2.12), (0.14, 2.12), (0.15, 2.16), (0.14, 2.2), (0, 2.2)], "chrome", seg=10,
                loc=(0, cy, 0))
        a.rbox("Valve", (-0.11, cy - 0.12, 2.18), (0.11, cy + 0.12, 2.38), "chrome", bev=0.03)
        a.rbox("Outlet", (-0.06, cy - 0.06, 2.22), (0.26, cy + 0.06, 2.32), "chrome", bev=0.02)
        # carry handle (fixed) + squeeze lever above it, both sloping back toward the wall
        a.rbox("Carry", (-0.07, cy - 0.06, 2.3), (0.07, cy + 0.36, 2.37), "black", bev=0.02,
               rot=(R(-6), 0, 0))
        a.rbox("Lever", (-0.07, cy - 0.1, 2.42), (0.07, cy + 0.3, 2.48), "black", bev=0.02, rot=(R(10), 0, 0))
        a.rbox("LeverPivot", (-0.09, cy - 0.1, 2.33), (0.09, cy - 0.02, 2.46), "chrome", bev=0.02)
        # safety pin + ring + tamper seal
        a.tube("Pin", (-0.205, cy + 0.02, 2.4), (0.16, cy + 0.02, 2.4), 0.012, 0.012, "chrome", seg=6)
        ring(a, "PinRing", 0.06, 0.014, "cbk_pin_yel", loc=(-0.2, cy + 0.02, 2.345), rot=(0, R(90), 0), seg=10, k=4)
        # gauge on the front of the valve
        disc_y(a, "GaugeRim", -0.0, cy - 0.11, 2.3, 0.075, 0.05, "chrome", seg=12)
        disc_y(a, "GaugeFace", -0.0, cy - 0.155, 2.3, 0.058, 0.012, "cbk_gauge", seg=12)
        a.rbox("GaugeNeedle", (-0.005, cy - 0.172, 2.3), (0.045, cy - 0.165, 2.31), "cbk_ext_red")
        # hose: from the outlet down the right side, nozzle clipped in the strap
        a.sweep("Hose", [(0.24, cy, 2.27), (0.36, cy - 0.04, 2.1), (0.38, cy - 0.12, 1.6), (0.37, cy - 0.17, 1.15)],
                0.035, "black", res=6)
        a.tube("Nozzle", (0.37, cy - 0.17, 1.17), (0.37, cy - 0.17, 0.9), 0.05, 0.035, "black", seg=8)
        # bracket: back plate, hook under the collar, front strap with buckle
        a.rbox("BackPlate", (-0.2, -0.06, 0.55), (0.2, 0.0, 2.3), "blk_metal", bev=0.02)
        a.rbox("Hook", (-0.13, -0.42, 2.06), (0.13, -0.04, 2.11), "blk_metal", bev=0.015)
        a.rbox("HookLip", (-0.13, -0.42, 2.06), (0.13, -0.37, 2.14), "blk_metal", bev=0.012)
        arc_panel(a, "Strap", 0, cy, rad + 0.005, rad + 0.035, 180, 360, 1.0, 1.12, "blk_metal", n=12)
        for s in (-1, 1):
            lo, hi = sorted((s * (rad + 0.005), s * (rad + 0.035)))
            a.rbox(f"StrapArm{s}", (lo, cy - 0.01, 1.0), (hi, -0.05, 1.12), "blk_metal", bev=0.008)
            lo, hi = sorted((s * (rad + 0.005), s * 0.17))
            a.rbox(f"StrapTab{s}", (lo, -0.08, 1.0), (hi, -0.04, 1.12), "blk_metal", bev=0.008)
        a.rbox("Buckle", (-0.07, cy - rad - 0.06, 0.98), (0.07, cy - rad - 0.02, 1.14), "chrome", bev=0.012)


# ------------------------------------------------------------------ cardboard cases
def roll_icon(a, tag, x, z, yf, s=1.0):
    """Printed roll icon on a -Y face at yf: white disc with a dark core."""
    disc_y(a, f"Icon{tag}", x, yf, z, 0.2 * s, 0.012, "cbk_roll", seg=12)
    disc_y(a, f"IconCore{tag}", x, yf - 0.011, z, 0.07 * s, 0.008, "cbk_print_blue", seg=8)


def case_body(a, W, D, H, band, tape=True):
    hx, hy = W / 2, D / 2
    a.rbox("Box", (-hx, -hy, 0), (hx, hy, H), "cardboard", bev=0.035)
    # flap seam along X on top, flap fold lines on the long sides
    a.rbox("Seam", (-hx + 0.05, -0.012, H - 0.01), (hx - 0.05, 0.012, H + 0.006), "cardboard_dk")
    if tape:
        a.rbox("Tape", (-hx - 0.012, -0.17, H - 0.006), (hx + 0.012, 0.17, H + 0.012), "cbk_tape")
        for s in (-1, 1):
            lo, hi = sorted((s * hx - s * 0.0, s * (hx + 0.012)))
            a.rbox(f"TapeEnd{s}", (lo, -0.17, H - 0.45), (hi, 0.17, H), "cbk_tape")
    # print band around the lower half (four faces), roll icons on the front and back
    m = 0.08
    for s in (-1, 1):
        ylo, yhi = sorted((s * hy, s * (hy + 0.01)))
        a.rbox(f"BandY{s}", (-hx + m, ylo, 0.18), (hx - m, yhi, 0.52), band)
        xlo, xhi = sorted((s * hx, s * (hx + 0.01)))
        a.rbox(f"BandX{s}", (xlo, -hy + m, 0.18), (xhi, hy - m, 0.52), band)
        # hand hole on each end: dark recessed slot
        a.rbox(f"Hand{s}", (xlo - 0.002, -0.32, H - 0.78), (xhi + 0.002, 0.32, H - 0.6), "cardboard_dk", bev=0.05)
    for i in range(3):
        x = -0.55 + i * 0.55
        roll_icon(a, f"F{i}", x, 0.98, -hy + 0.002)


def tp_case(lib, name="ToiletPaperCaseA"):
    note = "Taped cardboard case of toilet paper, 2.6 x 2.0 x 1.6. Blue print band, roll icons, hand holes on the ends."
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        case_body(a, 2.6, 2.0, 1.6, "cbk_print_blue")


def towel_case(lib, name="PaperTowelCaseA"):
    note = "Taped cardboard case of paper towel rolls, 2.8 x 1.9 x 1.7. Green print band, roll icons, hand holes."
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        case_body(a, 2.8, 1.9, 1.7, "cbk_print_grn")


def tp_case_open(lib, name="ToiletPaperCaseOpenA"):
    note = ("Opened toilet paper case, 2.6 x 2.0 x 1.6 box with its four top flaps folded out and down (3.3 x 2.7 "
            "overall), top layer of 4 x 3 rolls showing. Stock room / janitor shelf.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        W, D, H, t = 2.6, 2.0, 1.6, 0.04
        hx, hy = W / 2, D / 2
        # open-top box: 4 walls + floor (inside visible)
        a.rbox("Floor", (-hx + t, -hy + t, 0.0), (hx - t, hy - t, t), "cardboard_dk")
        for s in (-1, 1):
            ylo, yhi = sorted((s * hy, s * (hy - t)))
            a.rbox(f"WallY{s}", (-hx, ylo, 0), (hx, yhi, H), "cardboard", bev=0.012)
            xlo, xhi = sorted((s * hx, s * (hx - t)))
            a.rbox(f"WallX{s}", (xlo, -hy + t * 0.5, 0), (xhi, hy - t * 0.5, H), "cardboard", bev=0.012)
            # flaps: long ones on the Y sides, short ones on the X sides, hinged at the rim, folded out ~120 deg
            fl = a.rbox(f"FlapY{s}", (-hx + 0.02, -0.5, -t / 2), (hx - 0.02, 0.5, t / 2), "cardboard", bev=0.01)
            ang = R(72)
            fl.rotation_euler = (-s * ang, 0, 0)
            fl.location = (0, s * (hy + 0.5 * math.cos(ang) - 0.01), H - 0.5 * math.sin(ang) + 0.0)
            fx = a.rbox(f"FlapX{s}", (-0.35, -hy + 0.04, -t / 2), (0.35, hy - 0.04, t / 2), "cardboard", bev=0.01)
            angx = R(72)
            fx.rotation_euler = (0, s * angx, 0)
            fx.location = (s * (hx + 0.35 * math.cos(angx) - 0.01), 0, H - 0.35 * math.sin(angx))
        # print band + icon on the front
        a.rbox("Band", (-hx + 0.08, -hy - 0.01, 0.18), (hx - 0.08, -hy, 0.52), "cbk_print_blue")
        for i in range(3):
            roll_icon(a, f"F{i}", -0.55 + i * 0.55, 0.98, -hy + 0.002)
        # top layer of rolls (the lower layers are hidden): 4 x 3, slightly uneven
        rr = (W - 2 * t) / 8 - 0.005
        for i in range(4):
            for j in range(3):
                x = -hx + t + rr + 0.005 + i * 2 * (rr + 0.005) + 0.008 * ((i + j) % 2 - 0.5)
                y = -hy + t + (D - 2 * t) / 6 + j * (D - 2 * t) / 3
                z0 = H - 0.605
                a.lathe(f"Roll{i}{j}", [(0.11, z0), (rr, z0), (rr, z0 + 0.5), (rr - 0.02, z0 + 0.52), (0.11, z0 + 0.52)],
                        "cbk_roll", seg=12, loc=(x, y, 0))
                a.lathe(f"Core{i}{j}", [(0.11, z0 + 0.52), (0.11, z0 + 0.3), (0.0, z0 + 0.3)], "cbk_core", seg=8,
                        loc=(x, y, 0))
        # rolls fill the box down to the floor in one block (lower layers, never seen)
        a.rbox("Fill", (-hx + t, -hy + t, t), (hx - t, hy - t, H - 0.6), "cbk_roll")


# ------------------------------------------------------------------ bottles
def spray_bottle(a, tag, x, y, body_sw, yaw=0.0, z=0.0):
    """32 oz trigger spray bottle, ~1.3 tall, nozzle toward -Y (then yawed)."""
    Rm = Matrix.Translation((x, y, z)) @ Matrix.Rotation(R(yaw), 4, "Z")
    secs = [RR(0.2, 0.13, 0.08, 0.0), RR(0.22, 0.14, 0.09, 0.03), RR(0.22, 0.14, 0.09, 0.62), RR(0.19, 0.12, 0.08, 0.74),
            C(0.08, 0.86), C(0.075, 0.9)]
    loft(a, f"Body{tag}", secs, body_sw, k=4, cap0=True, cap1=True, M=Rm)
    arc = a.rbox(f"Label{tag}", (-0.13, -0.152, 0.16), (0.13, -0.133, 0.56), "cbk_label")
    arc.location = Rm @ Vector(arc.location)
    arc.rotation_euler = (0, 0, R(yaw))
    parts = []
    parts.append(a.lathe(f"Cap{tag}", [(0, 0.87), (0.1, 0.87), (0.1, 0.99), (0.0, 0.99)], "paint_w", seg=10))
    parts.append(a.rbox(f"Head{tag}", (-0.07, -0.16, 0.97), (0.07, 0.08, 1.14), "paint_w", bev=0.03,
                        taper=(1.0, 1.15)))
    parts.append(a.rbox(f"Shroud{tag}", (-0.06, -0.3, 1.02), (0.06, -0.12, 1.13), "paint_w", bev=0.025))
    parts.append(a.rbox(f"Nozzle{tag}", (-0.035, -0.34, 1.04), (0.035, -0.28, 1.1), "black", bev=0.01))
    parts.append(a.rbox(f"Trigger{tag}", (-0.045, -0.24, 0.8), (0.045, -0.17, 1.04), "black", bev=0.02,
                        rot=(R(-12), 0, 0)))
    for p in parts:
        p.location = Rm @ Vector(p.location)
        p.rotation_euler.z += R(yaw)


def jug(a, tag, x, y, body_sw, cap_sw, label_sw, z=0.0):
    """1 gallon HDPE jug: square body, shoulder, neck + cap, carry handle at the back-right corner."""
    M = Matrix.Translation((x, y, z))
    secs = [RR(0.34, 0.34, 0.1, 0.0), RR(0.37, 0.37, 0.12, 0.04), RR(0.37, 0.37, 0.12, 0.95), RR(0.3, 0.3, 0.12, 1.12),
            C(0.11, 1.22), C(0.1, 1.26)]
    loft(a, f"Jug{tag}", secs, body_sw, k=4, cap0=True, cap1=True, M=M)
    a.lathe(f"JugCap{tag}", [(0, 1.24), (0.13, 1.24), (0.13, 1.36), (0.11, 1.38), (0, 1.38)], cap_sw, seg=12,
            loc=(x, y, z))
    a.sweep(f"Handle{tag}", [(x + 0.12, y + 0.22, z + 1.13), (x + 0.24, y + 0.26, z + 1.22),
                             (x + 0.34, y + 0.32, z + 1.1), (x + 0.36, y + 0.34, z + 0.85)], 0.055, body_sw, res=6)
    a.rbox(f"JugLabel{tag}", (x - 0.28, y - 0.385, z + 0.28), (x + 0.28, y - 0.36, z + 0.8), label_sw, bev=0.01)
    a.rbox(f"JugStripe{tag}", (x - 0.28, y - 0.392, z + 0.62), (x + 0.28, y - 0.38, z + 0.7), "cbk_print_blue")


def cleaning_bottles(lib, name="CleaningBottlesA"):
    note = ("Two trigger spray bottles (blue glass cleaner, green all-purpose) and a 1 gal jug of floor cleaner, "
            "1.75 x 0.8 x 1.45. Shelf / cart decor, non-colliding.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        spray_bottle(a, "B", -0.62, 0.0, "cbk_spray_blue", yaw=8)
        spray_bottle(a, "G", -0.12, 0.05, "cbk_spray_grn", yaw=-14)
        jug(a, "J", 0.52, 0.02, "cbk_jug", "cbk_spray_blue", "cbk_label")
        no_collide(a)


def syrup_bottles(lib, name="SyrupBottlesA"):
    note = ("Three 750 ml flavour syrup bottles with pump tops (cherry, cola, lemon), 1.5 x 0.45 x 1.85. "
            "Concession stock shelf decor, non-colliding.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        prof = smooth_profile([(0.0, 0.0), (0.18, 0.0), (0.2, 0.03), (0.2, 0.9), (0.17, 1.02), (0.08, 1.12),
                               (0.065, 1.2), (0.0, 1.2)], 2)
        for i, sw in enumerate(("cbk_syrup_cherry", "cbk_syrup_cola", "cbk_syrup_lemon")):
            x = -0.5 + i * 0.5
            y = 0.03 * (i % 2)
            a.lathe(f"Bottle{i}", prof, sw, seg=14, loc=(x, y, 0))
            arc_panel(a, f"Label{i}", x, y, 0.195, 0.212, 200, 340, 0.25, 0.75, "cbk_label", n=6)
            arc_panel(a, f"LabelBar{i}", x, y, 0.205, 0.218, 200, 340, 0.62, 0.68, sw, n=6)
            # pump: collar, body, stem, head with spout toward -Y
            a.lathe(f"Collar{i}", [(0, 1.15), (0.1, 1.15), (0.1, 1.3), (0.0, 1.3)], "black", seg=10, loc=(x, y, 0))
            a.tube(f"Stem{i}", (x, y, 1.28), (x, y, 1.47), 0.035, 0.035, "black", seg=6)
            a.lathe(f"PumpHead{i}", [(0, 1.45), (0.1, 1.45), (0.1, 1.56), (0.07, 1.6), (0.0, 1.6)], "black", seg=10,
                    loc=(x, y, 0))
            a.tube(f"Spout{i}", (x, y - 0.05, 1.53), (x, y - 0.3, 1.47), 0.03, 0.022, "black", seg=6)
        no_collide(a)


# ------------------------------------------------------------------ CO2 tanks
def chain(a, tag, pts, link=0.2):
    """Chain links along a polyline (3D points): links alternate between lying flat and standing on edge."""
    pts = [Vector(p) for p in pts]
    segs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum((q - p).length for p, q in segs)
    n = max(2, round(total / (link * 0.72)))
    for i in range(n + 1):
        d = total * i / n
        for p, q in segs:
            L = (q - p).length
            if d <= L + 1e-6:
                pos = p + (q - p) * (d / L)
                tan = (q - p).normalized()
                break
            d -= L
        side = tan.cross(Vector((0, 0, 1))).normalized()
        nrm = Vector((0, 0, 1)) if i % 2 == 0 else side
        x = tan.cross(nrm)
        M = Matrix((x, tan, nrm)).transposed()     # columns: local X, Y (= tangent), Z (= ring axis)
        ob = ring(a, f"Link{tag}{i}", link * 0.3, 0.02, "steel", loc=pos, rot=M.to_euler(), seg=6, k=4)
        ob.data.transform(Matrix.Diagonal((1.0, 1.6, 1.0, 1.0)))


def co2_rack(lib, name="CO2TankRackA"):
    note = ("Two 50 lb beverage CO2 cylinders (1.06 dia, 6.3 tall) in a steel wall rack: two uprights on a back "
            "rail, cradle bars at 1.4 and 4.3, one chain round each tank. Regulator with two gauges on the left "
            "tank, red gas hose up to the wall. Back (+Y) goes against the wall, 2.85 x 1.45 x 6.65.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        rad = 0.53
        cy = -0.12 - rad - 0.04
        xs = (-0.67, 0.67)
        prof = smooth_profile([(0.0, 0.0), (0.44, 0.0), (0.51, 0.06), (rad, 0.25), (rad, 5.15), (0.5, 5.55),
                               (0.38, 5.85), (0.2, 6.0), (0.12, 6.03), (0.0, 6.03)], 2)
        for i, x in enumerate(xs):
            a.lathe(f"Tank{i}", prof, "cbk_tank", seg=16, loc=(x, cy, 0))
            a.lathe(f"Ring{i}", [(0.0, 0.0), (0.46, 0.0), (0.49, 0.04), (0.49, 0.1), (0.0, 0.1)], "blk_metal", seg=20,
                    loc=(x, cy, 0))
            # shoulder band + white test-date ring
            arc_panel(a, f"Band{i}", x, cy, 0.5, 0.538, 0, 360, 5.05, 5.17, "cbk_gauge", n=20)
            # valve: neck, body, hand wheel, outlet nut toward -Y
            a.tube(f"VNeck{i}", (x, cy, 5.98), (x, cy, 6.15), 0.1, 0.1, "brass", seg=10)
            a.rbox(f"VBody{i}", (x - 0.1, cy - 0.12, 6.1), (x + 0.1, cy + 0.12, 6.32), "brass", bev=0.03)
            a.tube(f"VStem{i}", (x, cy, 6.3), (x, cy, 6.42), 0.035, 0.035, "brass", seg=6)
            ring(a, f"Wheel{i}", 0.12, 0.022, "black", loc=(x, cy, 6.44), seg=12, k=4)
            for k in range(3):
                t = R(k * 120)
                sp = a.rbox(f"Spoke{i}{k}", (-0.12, -0.012, -0.012), (0.0, 0.012, 0.012), "black")
                sp.location = (x - 0.06 * math.cos(t), cy - 0.06 * math.sin(t), 6.44)
                sp.rotation_euler = (0, 0, t)
            a.lathe(f"WheelHub{i}", [(0, 6.41), (0.04, 6.41), (0.04, 6.47), (0, 6.47)], "black", seg=8, loc=(x, cy, 0))
            a.tube(f"VOut{i}", (x, cy - 0.1, 6.2), (x, cy - 0.24, 6.2), 0.05, 0.05, "brass", seg=8)
            # chain round the front of the tank, between the uprights
            cr = rad + 0.03
            arc = [(x + cr * math.cos(R(180 + 15 * k)), cy + cr * math.sin(R(180 + 15 * k)), 4.31) for k in range(13)]
            chain(a, f"C{i}", [(x - cr, -0.2, 4.31)] + arc + [(x + cr, -0.2, 4.31)])
            for s in (-1, 1):     # anchor eyes on the cradle bar
                ring(a, f"Eye{i}{s}", 0.06, 0.018, "steel", loc=(x + s * cr, -0.19, 4.31), rot=(R(90), 0, 0),
                     seg=8, k=4)
        # rack: back rail plate, uprights, cradle bars (front lip curved round the tanks)
        a.rbox("Rail", (-1.42, -0.06, 1.2), (1.42, 0.0, 4.6), "blk_metal", bev=0.02)
        for j, x in enumerate((-1.36, 0.0, 1.36)):
            a.rbox(f"Upright{j}", (x - 0.07, -0.16, 0.0), (x + 0.07, -0.0, 4.62), "blk_metal", bev=0.02)
            a.rbox(f"Foot{j}", (x - 0.14, -0.3, 0.0), (x + 0.14, -0.0, 0.05), "blk_metal", bev=0.012)
        for z in (1.4, 4.2):
            a.rbox(f"Cradle{int(z * 10)}", (-1.42, -0.18, z), (1.42, -0.1, z + 0.22), "blk_metal", bev=0.02)
        # regulator on the left tank: body, two gauges facing -Y, adjusting knob, red hose to the wall
        x0 = xs[0]
        ry = cy - 0.3
        a.rbox("RegBody", (x0 - 0.14, ry - 0.16, 6.08), (x0 + 0.14, ry + 0.08, 6.34), "chrome", bev=0.04)
        a.tube("RegKnob", (x0, ry - 0.16, 6.2), (x0, ry - 0.32, 6.2), 0.07, 0.07, "black", seg=10)
        for k, gx in enumerate((-0.28, 0.28)):
            a.tube(f"GStem{k}", (x0, ry - 0.04, 6.24), (x0 + gx, ry - 0.04, 6.3), 0.03, 0.03, "chrome", seg=6)
            disc_y(a, f"GRim{k}", x0 + gx, ry + 0.02, 6.34, 0.14, 0.09, "chrome", seg=14)
            disc_y(a, f"GFace{k}", x0 + gx, ry - 0.06, 6.34, 0.115, 0.015, "cbk_gauge", seg=14)
            a.rbox(f"GNeedle{k}", (x0 + gx - 0.005, ry - 0.082, 6.33), (x0 + gx + 0.07, ry - 0.074, 6.345), "black",
                   rot=(0, R(-30 - 40 * k), 0))
        a.sweep("Hose", [(x0 + 0.1, ry + 0.04, 6.3), (x0 + 0.45, ry + 0.2, 6.45), (x0 + 0.65, -0.3, 6.55),
                         (x0 + 0.8, -0.08, 6.55), (x0 + 0.9, 0.0, 6.55)], 0.04, "cbk_hose_red", res=6)
        a.rbox("HoseFitting", (x0 + 0.8, -0.1, 6.45), (x0 + 1.0, 0.0, 6.65), "blk_metal", bev=0.02)
        # second tank: capped outlet (spare)
        a.lathe("SpareCap", [(0, 0), (0.07, 0), (0.07, 0.1), (0.0, 0.12)], "black", seg=8,
                loc=(xs[1], cy - 0.24, 6.2), rot=(R(90), 0, 0))


# ------------------------------------------------------------------ ice machine
def ice_machine(lib, name="IceMachineA"):
    note = ("Modular ice maker head on a stainless storage bin, 3.8 x 4.35 x 8.25. Bin 5.45 tall on 0.5 legs; "
            "the angled bin door IceMachineA_BinDoor is separate (hinge on its top edge, lifts up and back). "
            "Head front is a dark louvred panel with a small status display. Back stays against a wall.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        W, D = 3.8, 4.1
        hx, hy = W / 2, D / 2
        # legs with adjustable feet
        for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            x, y = sx * (hx - 0.25), sy * (hy - 0.25)
            a.tube(f"Leg{i}", (x, y, 0.08), (x, y, 0.55), 0.1, 0.1, "steel", seg=10)
            a.lathe(f"LegFoot{i}", [(0, 0), (0.15, 0), (0.15, 0.06), (0.1, 0.1), (0.0, 0.1)], "black", seg=10,
                    loc=(x, y, 0))
        # bin: body with a sloped front top where the door sits
        zb, zt = 0.5, 5.45
        bin_pts = [(-hy, zb), (hy, zb), (hy, zt), (-hy + 1.25, zt), (-hy, zt - 0.95)]
        bm = bmesh.new()
        A = [bm.verts.new((-hx, y, z)) for y, z in bin_pts]
        B = [bm.verts.new((hx, y, z)) for y, z in bin_pts]
        bm.faces.new(A)
        bm.faces.new(list(reversed(B)))
        for i in range(len(A)):
            j = (i + 1) % len(A)
            bm.faces.new((A[i], A[j], B[j], B[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.3]
        bmesh.ops.bevel(bm, geom=sharp, offset=0.06, offset_type="OFFSET", segments=2, profile=0.5, affect="EDGES",
                        clamp_overlap=True)
        a._finish("Bin", bm, "steel")
        # kick plate + front panel seam lines
        a.rbox("Kick", (-hx + 0.05, -hy - 0.02, zb), (hx - 0.05, -hy + 0.04, zb + 0.35), "steel_dk", bev=0.02)
        for x in (-hx + 0.04, hx - 0.04):
            a.rbox(f"Corner{x:.0f}", (x - 0.03, -hy - 0.015, zb + 0.35), (x + 0.03, -hy + 0.03, zt - 1.0), "steel_dk")
        # bin door on the slope (moving), with a full-width pull handle
        ang = math.degrees(math.atan2(0.95, 1.25))
        door_len = math.hypot(0.95, 1.25)
        mid = Vector((0, -hy + 0.625, zt - 0.475))
        nrm = Vector((0, -math.sin(R(ang)), math.cos(R(ang))))
        door = a.rbox("BinDoor", (-hx + 0.25, -door_len / 2 + 0.08, -0.03), (hx - 0.25, door_len / 2 - 0.06, 0.03),
                      "steel_dk", bev=0.02, keep=True, rot=(R(ang), 0, 0))
        door.location = mid + nrm * 0.035
        hd = a.rbox("BinDoorPull", (-1.2, -0.06, -0.04), (1.2, 0.06, 0.06), "black", bev=0.025, rot=(R(ang), 0, 0),
                    keep=True)
        dirv = Vector((0, -math.cos(R(ang)), -math.sin(R(ang))))
        hd.location = mid + dirv * (door_len / 2 - 0.2) + nrm * 0.1
        join_parts(a, [door, hd])
        # head (ice maker) on top of the bin, slightly inset at the back, overhanging front lip
        h0, h1 = zt - 0.02, zt + 2.8
        a.rbox("Head", (-hx, -hy + 1.0, h0), (hx, hy, h1), "steel", bev=0.06, seg=2)
        a.rbox("HeadLip", (-hx + 0.05, -hy + 0.9, h0), (hx - 0.05, -hy + 1.05, h0 + 0.2), "steel_dk", bev=0.03)
        # louvred front panel
        a.rbox("Louvre", (-hx + 0.2, -hy + 0.96, h0 + 0.35), (hx - 0.2, -hy + 1.02, h1 - 0.35), "panel_dk", bev=0.03)
        for k in range(9):
            z = h0 + 0.5 + k * 0.22
            a.rbox(f"Slat{k}", (-hx + 0.3, -hy + 0.92, z), (hx - 0.3, -hy + 0.98, z + 0.08), "black", bev=0.012,
                   rot=(R(-20), 0, 0))
        # status display + two buttons on the head's right face plate
        a.rbox("Display", (hx - 0.9, -hy + 0.95, h1 - 0.32), (hx - 0.3, -hy + 1.01, h1 - 0.12), "screen", bev=0.01)
        for k in range(2):
            disc_y(a, f"Btn{k}", -hx + 0.45 + k * 0.25, -hy + 1.01, h1 - 0.22, 0.06, 0.03, "steel_dk", seg=8)
        # back: water + drain lines down to the floor, vent grille on the head back
        for k, (x, sw) in enumerate(((-1.0, "steel"), (-0.6, "black"))):
            a.tube(f"Line{k}", (x, hy + 0.06, h0 + 0.8), (x, hy + 0.06, 0.3), 0.06, 0.06, sw, seg=8)
            a.rbox(f"LineClip{k}", (x - 0.09, hy - 0.02, h0 + 0.6), (x + 0.09, hy + 0.12, h0 + 0.75), "steel_dk",
                   bev=0.02)
        a.rbox("BackVent", (0.0, hy - 0.02, h0 + 0.6), (1.4, hy + 0.03, h1 - 0.6), "panel_dk", bev=0.02)


# ------------------------------------------------------------------ janitor cart
def janitor_cart(lib, name="JanitorCartA"):
    note = ("Grey plastic janitor cart, 5.9 x 2.8 x 4.85: yellow vinyl trash bag on a frame at the -X end, caddy "
            "with two shelves and a lipped top tray (spray bottles, a jug), push handle at the +X end, two 1.0 rear "
            "wheels under the bag and two casters under the handle end. Bag = JanitorCartA_CleanBag.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        hy = 1.2
        # chassis deck: long base platform with a raised lip
        a.rbox("Deck", (-2.7, -hy, 0.55), (2.5, hy, 0.75), "cbk_cart_grey", bev=0.06, seg=2)
        a.rbox("DeckLip", (-0.5, -hy, 0.75), (2.5, hy, 0.88), "cbk_cart_grey", bev=0.04)
        # caddy: side panels + middle shelf + top tray over the right part
        for s, x in ((-1, -0.45), (1, 2.45)):
            a.rbox(f"Side{s}", (x - 0.1, -hy + 0.05, 0.75), (x + 0.1, hy - 0.05, 4.2), "cbk_cart_grey", bev=0.05)
        a.rbox("Shelf", (-0.4, -hy + 0.05, 2.25), (2.4, hy - 0.05, 2.4), "cbk_cart_grey", bev=0.04)
        a.rbox("ShelfLip", (-0.4, -hy + 0.02, 2.38), (2.4, -hy + 0.12, 2.55), "cbk_cart_grey", bev=0.03)
        a.rbox("Tray", (-0.55, -hy, 4.15), (2.55, hy, 4.3), "cbk_cart_grey", bev=0.05)
        for s in (-1, 1):
            ylo, yhi = sorted((s * hy, s * (hy - 0.1)))
            a.rbox(f"TrayLipY{s}", (-0.55, ylo, 4.28), (2.55, yhi, 4.5), "cbk_cart_grey", bev=0.03)
        a.rbox("TrayDivide", (0.95, -hy + 0.1, 4.28), (1.05, hy - 0.1, 4.42), "cbk_cart_grey", bev=0.02)
        # push handle at +X: two posts + bar
        for s in (-1, 1):
            a.tube(f"HPost{s}", (2.5, s * 0.9, 3.2), (2.85, s * 0.9, 4.6), 0.07, 0.07, "cbk_cart_grey", seg=8)
        a.tube("HBar", (2.88, -0.98, 4.62), (2.88, 0.98, 4.62), 0.085, 0.085, "black", seg=10)
        for s in (-1, 1):
            a.lathe(f"HCap{s}", [(0, 0), (0.1, 0), (0.1, 0.06), (0.0, 0.08)], "black", seg=8,
                    loc=(2.88, s * 0.98, 4.62), rot=(R(-90 * s), 0, 0))
        # bag frame at -X: vertical posts from the deck + top hoop
        x0, x1 = -2.7, -0.55
        for i, (x, y) in enumerate(((x0 + 0.08, -hy + 0.08), (x0 + 0.08, hy - 0.08))):
            a.tube(f"FPost{i}", (x, y, 0.7), (x, y, 4.0), 0.06, 0.06, "steel", seg=8)
        a.rbox("Hoop0", (x0, -hy, 3.95), (x1, -hy + 0.12, 4.08), "cbk_cart_grey", bev=0.03)
        a.rbox("Hoop1", (x0, hy - 0.12, 3.95), (x1, hy, 4.08), "cbk_cart_grey", bev=0.03)
        a.rbox("Hoop2", (x0, -hy, 3.95), (x0 + 0.12, hy, 4.08), "cbk_cart_grey", bev=0.03)
        # vinyl bag: lofted, hangs from the hoop, slight belly, folds near the top, rolled rim over the hoop
        cx = (x0 + x1) / 2 + 0.03
        hbx = (x1 - x0) / 2 - 0.1
        secs = [RR(hbx - 0.12, hy - 0.22, 0.25, 0.85, cx=cx), RR(hbx - 0.03, hy - 0.12, 0.3, 0.95, cx=cx),
                RR(hbx + 0.02, hy - 0.08, 0.3, 1.6, cx=cx), RR(hbx + 0.03, hy - 0.07, 0.28, 2.6, cx=cx),
                RR(hbx - 0.02, hy - 0.11, 0.26, 3.3, cx=cx), RR(hbx + 0.01, hy - 0.07, 0.24, 3.75, cx=cx),
                RR(hbx + 0.06, hy - 0.02, 0.2, 4.02, cx=cx), RR(hbx + 0.08, hy + 0.0, 0.18, 4.12, cx=cx),
                RR(hbx - 0.04, hy - 0.12, 0.18, 4.1, cx=cx), RR(hbx - 0.06, hy - 0.14, 0.2, 3.6, cx=cx)]
        loft(a, "CleanBag", secs, "cbk_bag_yel", k=4, cap0=True, cap1=True)
        # bag hem stitching
        # wheels: two big rear wheels at the bag end (axle along Y), two casters at the handle end
        for s in (-1, 1):
            y = s * (hy + 0.03)
            a.lathe(f"Wheel{s}", [(0.0, -0.12), (0.42, -0.12), (0.5, -0.06), (0.5, 0.06), (0.42, 0.12), (0.0, 0.12)],
                    "rubber", seg=16, loc=(-2.05, y, 0.5), rot=(R(90), 0, 0))
            a.lathe(f"Hub{s}", [(0.0, -0.14), (0.2, -0.14), (0.2, 0.14), (0.0, 0.14)], "cbk_cart_grey", seg=10,
                    loc=(-2.05, y, 0.5), rot=(R(90), 0, 0))
            cxp = 2.1
            cy_ = s * (hy - 0.3)
            a.rbox(f"Fork{s}", (cxp - 0.16, cy_ - 0.12, 0.2), (cxp + 0.16, cy_ + 0.12, 0.56), "steel_dk", bev=0.03)
            a.lathe(f"Caster{s}", [(0.0, -0.07), (0.2, -0.07), (0.24, 0.0), (0.2, 0.07), (0.0, 0.07)], "rubber",
                    seg=12, loc=(cxp, cy_, 0.24), rot=(R(90), 0, 0))
        a.tube("Axle", (-2.05, -hy - 0.12, 0.5), (-2.05, hy + 0.12, 0.5), 0.05, 0.05, "steel", seg=6)
        # tray contents: two spray bottles + a jug, on the shelf a roll of bags
        spray_bottle(a, "T1", 0.05, -0.35, "cbk_spray_blue", yaw=12, z=4.3)
        spray_bottle(a, "T2", 0.5, 0.25, "cbk_spray_grn", yaw=-20, z=4.3)
        jug(a, "T", 1.7, 0.1, "cbk_jug", "cbk_spray_blue", "cbk_label", z=4.3)
        a.lathe("BagRoll", [(0.08, -0.55), (0.3, -0.55), (0.32, -0.5), (0.32, 0.5), (0.3, 0.55), (0.08, 0.55)],
                "black", seg=12, loc=(0.9, 0.0, 2.72), rot=(R(90), 0, 0))


# ------------------------------------------------------------------ floor drain
def floor_drain(lib, name="FloorDrainA"):
    note = ("Round stainless floor drain, 1.0 dia x 0.04: flanged rim, dark sump, 7 grate bars and a centre screw. "
            "Sits on top of the floor (reads flush), non-colliding.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.lathe("Rim", [(0.36, 0.0), (0.5, 0.0), (0.5, 0.012), (0.47, 0.03), (0.4, 0.04), (0.36, 0.04)], "steel",
                seg=24, closed=True)
        a.lathe("Sump", [(0.0, 0.0), (0.37, 0.0), (0.37, 0.012), (0.0, 0.012)], "black", seg=20)
        for k in range(7):
            y = -0.3 + k * 0.1
            hw = math.sqrt(max(0.0, 0.365 ** 2 - y ** 2))
            a.rbox(f"Bar{k}", (-hw, y - 0.025, 0.008), (hw, y + 0.025, 0.034), "steel", bev=0.008)
        a.lathe("Screw", [(0, 0.03), (0.04, 0.03), (0.04, 0.04), (0.0, 0.045)], "chrome", seg=8)
        no_collide(a)


# ------------------------------------------------------------------ conduit
def conduit(lib, name, L, box_top=False):
    note = (f"Two grey EMT conduits on the wall, 0.8 x 0.4 x {L:.0f}: a 4 in junction box at the bottom"
            + (" and the top" if box_top else "") + ", one-hole straps every ~2.3. Pivot = back centre (wall). "
            "Rotate 90 deg about the wall normal for a horizontal run.")
    with lib.asset(name, category=CAT, collision="Box", pivot="wall", notes=note) as a:
        def jbox(tag, z0):
            a.rbox(f"Box{tag}", (-0.38, -0.32, z0), (0.38, 0.0, z0 + 0.76), "cbk_conduit", bev=0.03)
            a.rbox(f"Cover{tag}", (-0.4, -0.36, z0 + 0.02), (0.4, -0.3, z0 + 0.74), "cbk_conduit", bev=0.02)
            for k, (sx, sz) in enumerate(((-1, -1), (1, 1))):
                disc_y(a, f"Screw{tag}{k}", sx * 0.3, -0.36, z0 + 0.38 + sz * 0.3, 0.035, 0.02, "chrome", seg=6)
            disc_y(a, f"KO{tag}", 0.0, -0.36, z0 + 0.38, 0.09, 0.012, "steel_dk", seg=10)
        jbox("B", 0.0)
        top = L
        if box_top:
            jbox("T", L - 0.76)
            top = L - 0.76
        for i, x in enumerate((-0.17, 0.17)):
            y = -0.13
            z0 = 0.74
            # connector + locknut at the box
            a.lathe(f"Conn{i}", [(0, z0), (0.11, z0), (0.11, z0 + 0.05), (0.095, z0 + 0.07), (0.095, z0 + 0.17),
                                 (0, z0 + 0.17)], "steel", seg=10, loc=(x, y, 0))
            z1 = top + 0.02 if box_top else top
            a.tube(f"Pipe{i}", (x, y, z0 + 0.15), (x, y, z1 if not box_top else top - 0.15), 0.075, 0.075,
                   "cbk_conduit", seg=10)
            if box_top:
                a.lathe(f"ConnT{i}", [(0, top - 0.17), (0.095, top - 0.17), (0.095, top - 0.07), (0.11, top - 0.05),
                                      (0.11, top + 0.0), (0, top + 0.0)], "steel", seg=10, loc=(x, y, 0))
            # couplings every 5 (EMT comes in 10 ft = 15 stud lengths; short runs get one)
            zc = z0 + 4.0
            while zc < top - 0.6:
                a.tube(f"Coup{i}{zc:.0f}", (x, y, zc), (x, y, zc + 0.22), 0.09, 0.09, "steel", seg=10)
                zc += 7.5
        # one-hole straps: saddle over both pipes + foot into the wall
        zs = 1.5
        k = 0
        while zs < top - 0.4:
            for i, x in enumerate((-0.17, 0.17)):
                arc_panel(a, f"Strap{k}{i}", x, -0.13, 0.073, 0.095, 180, 360, zs, zs + 0.12, "steel", n=6)
                a.rbox(f"StrapFoot{k}{i}", (x + 0.07, -0.03, zs), (x + 0.2 if i == 0 else x + 0.12, 0.0, zs + 0.12),
                       "steel", bev=0.008)
                a.rbox(f"StrapLeg{k}{i}", (x + 0.075, -0.13, zs), (x + 0.1, -0.01, zs + 0.12), "steel")
                a.rbox(f"StrapLegB{k}{i}", (x - 0.1, -0.13, zs), (x - 0.075, -0.01, zs + 0.12), "steel")
                a.rbox(f"StrapFootB{k}{i}", (x - 0.2 if i == 1 else x - 0.12, -0.03, zs), (x - 0.07, 0.0, zs + 0.12),
                       "steel", bev=0.008)
            k += 1
            zs += 2.3


if __name__ == "__main__":
    lib = Library("gen_cinema_backroom")
    extinguisher(lib)
    tp_case(lib)
    towel_case(lib)
    tp_case_open(lib)
    cleaning_bottles(lib)
    syrup_bottles(lib)
    co2_rack(lib)
    ice_machine(lib)
    janitor_cart(lib)
    floor_drain(lib)
    conduit(lib, "ConduitRunA", 8.0)
    conduit(lib, "ConduitRunLongA", 12.0, box_top=True)
    lib.finish()
