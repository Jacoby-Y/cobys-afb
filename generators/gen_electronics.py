"""A4 electronics: flat TVs (stand + wall), computer monitor, keyboard, mouse, laptop, bookshelf speaker, soundbar.

Old house (reference/suburban-house/HouseFurniture.py): tv() 16:9 widths 5.0 (Master), 5.6 (Living), 6.0 (Family) on a small foot,
total height 0.4 + w*9/16; monitor() 3.0 wide bezel on a stand + keyboard 2.2 x 0.65 + mouse on the office desk.
Front faces -Y. Screens are the dark `screen` swatch as separate <Asset>_CleanScreen parts.

Big Boy Movies (back office):
- CCTVMonitorBank 4.5 x ~1.6 x 2.7, sits on a desk: steel riser shelf with the DVR recorder + PoE switch in its open
  cubby and a PTZ joystick on top, 3 x 2 grid of 1.44 wide monitors on two posts and two crossbars, cable bundle down
  the back into a grommet. Screens CCTVMonitorBank_CleanScreen1..6. No moving parts.
"""

import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "cctv_led": ("4BE37A", 0.3, 0.0, "Neon", 0),   # green status LED (CCTV recorder)
    "cctv_grey": ("8C9196", 0.5, 0.3, "SmoothPlastic", 0),  # powder-coated riser shelf
})

FRONT_ROT = (R(90), 0, 0)  # lathe +Z -> -Y


def tilted(a, role, base, local_lo, local_hi, angle_x, swatch, bev=0.0, seg=1):
    """rbox of local size (hi-lo) whose local origin sits at `base`, rotated about X by angle_x (deg)."""
    M = Matrix.Rotation(R(angle_x), 3, "X")
    c = Vector(base) + M @ ((Vector(local_lo) + Vector(local_hi)) / 2)
    h = (Vector(local_hi) - Vector(local_lo)) / 2
    return a.rbox(role, c - h, c + h, swatch, bev=bev, seg=seg, rot=(R(angle_x), 0, 0))


def panel(a, w, h, z0, yf, thick, side=0.07, chin=0.14, wall=False):
    """Flat panel body: bezel slab, dark glass, rear housing, status LED. yf = front face (-Y), thick = depth."""
    yb = yf + thick
    a.rbox("Bezel", (-w / 2, yf, z0), (w / 2, yb, z0 + h), "black", bev=0.035, seg=2)
    a.rbox("CleanScreen", (-w / 2 + side, yf - 0.02, z0 + chin), (w / 2 - side, yf + 0.06, z0 + h - side),
           "screen", bev=0.012)
    # rear housing: smaller, thicker, with a darker vent strip along the bottom
    rw, rh = w * 0.62, h * 0.62
    a.rbox("Rear", (-rw / 2, yb - 0.04, z0 + (h - rh) / 2 + 0.03), (rw / 2, yb + 0.2, z0 + (h + rh) / 2 + 0.03),
           "panel_dk", bev=0.07, seg=2)
    for i in range(4):
        a.rbox(f"Vent{i}", (-rw / 2 + 0.3, yb + 0.17, z0 + (h - rh) / 2 + 0.2 + i * 0.09),
               (rw / 2 - 0.3, yb + 0.215, z0 + (h - rh) / 2 + 0.25 + i * 0.09), "black", bev=0.008)
    # status LED + brand strip under the screen
    a.rbox("Led", (0.0 - 0.025, yf - 0.025, z0 + 0.05), (0.025, yf + 0.02, z0 + 0.085), "display", bev=0.008)
    return yb


def tv_stand(lib, name, w):
    h = w * 9 / 16
    z0 = 0.4
    with lib.asset(name, category="Electronics", collision="Box",
                   notes=f"{w} wide 16:9 flat TV with a pedestal foot. Put the foot on a TV console top; "
                         f"CleanScreen is the wipe surface.") as a:
        yf = -0.07
        yb = panel(a, w, h, z0, yf, 0.15)
        # pedestal: foot slab, tapering neck that runs up into the rear housing
        a.rbox("Foot", (-0.85, -0.38, 0.0), (0.85, 0.62, 0.075), "blk_metal", bev=0.035, seg=2)
        a.rbox("FootTop", (-0.55, -0.1, 0.07), (0.55, 0.42, 0.1), "black", bev=0.015)
        a.rbox("Neck", (-0.2, yb - 0.02, 0.06), (0.2, yb + 0.19, z0 + h * 0.5), "blk_metal", bev=0.05, seg=2)
        a.rbox("NeckCap", (-0.26, yb - 0.04, z0 + 0.12), (0.26, yb + 0.22, z0 + 0.5), "panel_dk", bev=0.06, seg=2)


def tv_wall(lib, name, w):
    h = w * 9 / 16
    with lib.asset(name, category="Electronics", collision="Box", pivot="wall",
                   notes="") as a:
        # wall at y = 0: plate on the wall, short arm, then the slim TV
        zc = h / 2
        a.rbox("Plate", (-0.7, -0.08, zc - 0.7), (0.7, 0.0, zc + 0.7), "blk_metal", bev=0.03, seg=2)
        a.rbox("Arm", (-0.14, -0.26, zc - 0.5), (0.14, -0.05, zc + 0.5), "blk_metal", bev=0.04, seg=2)
        a.rbox("Mount", (-0.7, -0.32, zc - 0.55), (0.7, -0.2, zc + 0.55), "blk_metal", bev=0.03, seg=2)
        yf = -0.47
        # panel depth 0.12 (body) behind the glass; rear housing reaches back to meet the mount
        yb = panel(a, w, h, 0.0, yf, 0.13)
        a.rbox("RearFill", (-0.45, yb - 0.02, zc - 0.45), (0.45, -0.24, zc + 0.45), "panel_dk", bev=0.04, seg=2)
        a.rec["notes"] = (f"{w} wide wall TV, wall pivot (back centre of the mount plate, at TV centre height). "
                          f"Pivot is {zc:.2f} above the TV bottom edge; typical centre {zc + 3.8:.1f}-{zc + 4.6:.1f} above the floor.")


def monitor(lib, name="MonitorA", w=3.0):
    h = 1.75
    z0 = 0.62
    with lib.asset(name, category="Electronics", collision="Box",
                   notes="Desktop monitor on a stand, 3.0 wide (old Office_Monitor), sits on the desk surface. "
                         "CleanScreen is the wipe surface.") as a:
        yf = -0.05
        # monitor panel uses same helper, slimmer rear
        a.rbox("Bezel", (-w / 2, yf, z0), (w / 2, yf + 0.13, z0 + h), "black", bev=0.03, seg=2)
        a.rbox("CleanScreen", (-w / 2 + 0.05, yf - 0.02, z0 + 0.12), (w / 2 - 0.05, yf + 0.05, z0 + h - 0.05),
               "screen", bev=0.01)
        a.rbox("Rear", (-w * 0.33, yf + 0.1, z0 + 0.25), (w * 0.33, yf + 0.3, z0 + h - 0.2), "panel_dk",
               bev=0.06, seg=2)
        a.rbox("Led", (0.0 - 0.02, yf - 0.025, z0 + 0.04), (0.02, yf + 0.02, z0 + 0.07), "display", bev=0.006)
        a.lathe("Base", [(0, 0), (0.62, 0), (0.62, 0.04), (0.55, 0.07), (0.3, 0.075), (0, 0.075)], "blk_metal",
                seg=28, loc=(0, 0.25, 0))
        a.rbox("Neck", (-0.13, 0.17, 0.05), (0.13, 0.33, z0 + 1.0), "blk_metal", bev=0.04, seg=2)
        a.rbox("Hinge", (-0.2, yf + 0.12, z0 + 0.55), (0.2, yf + 0.38, z0 + 1.1), "panel_dk", bev=0.05, seg=2)


def keyboard(lib, name="KeyboardA"):
    w, d = 2.1, 0.7
    with lib.asset(name, category="Electronics", collision="Box",
                   notes="Desk keyboard 2.1 x 0.7, rear edge raised slightly. Place on the desk, in front of the monitor.") as a:
        tilt = 4.0
        base = Vector((0, 0, 0))
        tilted(a, "Body", (0, -d / 2, 0.0), (-w / 2, 0, 0.0), (w / 2, d, 0.11), tilt, "plastic_g", bev=0.03, seg=2)
        # keys: 4 rows of 10 plus a space bar, sitting in the sloped deck
        M = Matrix.Rotation(R(tilt), 3, "X")
        rows = [(10, 0.0), (10, 0.12), (9, 0.26), (8, 0.38)]
        for r, (n, off) in enumerate(rows):
            y = d - 0.12 - r * 0.13
            pitch = 0.185
            x0 = -(n - 1) * pitch / 2 + (0.05 if r == 2 else 0)
            for i in range(n):
                x = x0 + i * pitch
                tilted(a, f"Key{r}_{i}", (0, -d / 2, 0.0), (x - 0.08, y - 0.05, 0.1), (x + 0.08, y + 0.05, 0.15), tilt, "black")
        tilted(a, "KeySpace", (0, -d / 2, 0.0), (-0.55, 0.03, 0.1), (0.55, 0.12, 0.15), tilt, "black")


def mouse(lib, name="MouseA"):
    with lib.asset(name, category="Electronics", collision="Hull",
                   notes="Corded optical mouse 0.3 x 0.5, sits on the desk right of the keyboard.") as a:
        a.rbox("Shell", (-0.15, -0.25, 0.0), (0.15, 0.25, 0.14), "plastic_g", bev=0.06, seg=3)
        a.rbox("Split", (-0.006, -0.25, 0.12), (0.006, 0.0, 0.15), "black")
        a.rbox("Wheel", (-0.025, -0.14, 0.12), (0.025, -0.04, 0.16), "black", bev=0.015)
        a.tube("Cord", (0, 0.24, 0.07), (0, 0.5, 0.03), 0.014, 0.014, "black", seg=6)


def laptop(lib, name="LaptopA"):
    w, d, t = 2.3, 1.55, 0.1
    ang = -22.0  # lid leans back
    with lib.asset(name, category="Electronics", collision="Box",
                   notes="Open laptop 2.3 x ~1.7 x ~1.5 on a desk or table. CleanScreen is the wipe surface.") as a:
        a.rbox("Base", (-w / 2, -d / 2, 0.0), (w / 2, d / 2, t), "steel_dk", bev=0.03, seg=2)
        a.rbox("Deck", (-w / 2 + 0.1, -d / 2 + 0.22, t - 0.01), (w / 2 - 0.1, d / 2 - 0.1, t + 0.012), "panel_dk")
        for r in range(4):
            y = d / 2 - 0.3 - r * 0.17
            a.rbox(f"KeyRow{r}", (-w / 2 + 0.2, y - 0.07, t), (w / 2 - 0.2, y + 0.07, t + 0.03), "black", bev=0.012)
        a.rbox("Pad", (-0.4, -d / 2 + 0.06, t - 0.005), (0.4, -d / 2 + 0.38, t + 0.012), "plastic_g", bev=0.01)
        a.tube("Hinge", (-w / 2 + 0.1, d / 2 - 0.03, t + 0.03), (w / 2 - 0.1, d / 2 - 0.03, t + 0.03), 0.06, 0.06,
               "steel_dk", seg=10)
        hp = (0, d / 2 - 0.04, t + 0.02)
        lh = 1.4
        tilted(a, "Lid", hp, (-w / 2, -0.04, 0.0), (w / 2, 0.04, lh), ang, "steel_dk", bev=0.025, seg=2)
        tilted(a, "LidFace", hp, (-w / 2 + 0.06, -0.075, 0.07), (w / 2 - 0.06, -0.03, lh - 0.06), ang, "black",
               bev=0.01)
        tilted(a, "CleanScreen", hp, (-w / 2 + 0.11, -0.09, 0.12), (w / 2 - 0.11, -0.04, lh - 0.1), ang, "screen")


def speaker(lib, name="SpeakerA"):
    w, d, h = 0.95, 0.8, 1.7
    with lib.asset(name, category="Electronics", collision="Box",
                   notes="Bookshelf speaker 0.95 x 0.8 x 1.7, put one on each side of a TV console / shelf.") as a:
        a.rbox("Cabinet", (-w / 2, -d / 2, 0.0), (w / 2, d / 2, h), "wood_dk", bev=0.06, seg=2)
        a.rbox("Baffle", (-w / 2 + 0.07, -d / 2 - 0.04, 0.07), (w / 2 - 0.07, -d / 2 + 0.05, h - 0.07), "black",
               bev=0.04, seg=2)
        ring = [(0, 0), (0.33, 0), (0.33, 0.03), (0.28, 0.06), (0.22, 0.04), (0.18, 0.1), (0, 0.12)]
        a.lathe("Woofer", ring, "panel_dk", seg=24, loc=(0, -d / 2 - 0.035, 0.55), rot=FRONT_ROT)
        a.lathe("Cone", [(0, 0.1), (0.2, 0.0), (0.22, 0.0), (0, 0.12)], "plastic_g", seg=20,
                loc=(0, -d / 2 - 0.04, 0.55), rot=FRONT_ROT)
        a.lathe("Tweeter", [(0, 0), (0.15, 0), (0.15, 0.03), (0.1, 0.07), (0, 0.08)], "chrome", seg=18,
                loc=(0, -d / 2 - 0.035, 1.3), rot=FRONT_ROT)
        a.rbox("Led", (-0.02, -d / 2 - 0.05, 0.14), (0.02, -d / 2 + 0.02, 0.18), "display", bev=0.006)


def soundbar(lib, name="SoundbarA"):
    w, d, h = 4.2, 0.4, 0.38
    with lib.asset(name, category="Electronics", collision="Box",
                   notes="Soundbar 4.2 x 0.4 x 0.38, sits under or in front of a wall/stand TV on the console top.") as a:
        a.rbox("Body", (-w / 2, -d / 2, 0.0), (w / 2, d / 2, h), "black", bev=0.08, seg=3)
        a.rbox("Grille", (-w / 2 + 0.2, -d / 2 - 0.02, 0.07), (w / 2 - 0.2, -d / 2 + 0.04, h - 0.06), "panel_dk",
               bev=0.03, seg=2)
        for i in range(7):
            x = -1.5 + i * 0.5
            a.lathe(f"Dot{i}", [(0, 0), (0.05, 0), (0.05, 0.02), (0, 0.025)], "black", seg=5, loc=(x, -d / 2 - 0.015, 0.19),
                    rot=FRONT_ROT)
        for s in (-1, 1):
            for fx in (-1, 1):
                a.rbox(f"Foot{s}{fx}", (s * (w / 2 - 0.35) - 0.12, fx * 0.1 - 0.06, -0.0), (s * (w / 2 - 0.35) + 0.12, fx * 0.1 + 0.06, 0.04), "blk_metal")
        a.rbox("Led", (w / 2 - 0.4, -d / 2 - 0.02, 0.16), (w / 2 - 0.34, -d / 2 + 0.03, 0.2), "display", bev=0.006)


def desk_phone(lib, name="DeskPhoneA"):
    tilt = 8.0
    base = (0, -0.3, 0.0)
    with lib.asset(name, category="Electronics", collision="Box",
                   notes="Office VoIP desk phone 0.75 x 0.65 x 0.3, handset in the cradle on the left. Place on the desk.") as a:
        tilted(a, "Body", base, (-0.375, 0.0, 0.0), (0.375, 0.6, 0.1), tilt, "plastic_g", bev=0.03, seg=2)
        for fx in (-0.3, 0.3):
            a.rbox(f"Foot{fx}", (fx - 0.06, -0.28, 0.0), (fx + 0.06, -0.2, 0.03), "black")
        # screen frame + dark screen
        tilted(a, "ScreenFrame", base, (-0.12, 0.36, 0.09), (0.34, 0.57, 0.125), tilt, "black", bev=0.01)
        tilted(a, "Screen", base, (-0.1, 0.38, 0.12), (0.32, 0.55, 0.135), tilt, "screen", bev=0.004)
        # keypad 3x4 + side function keys
        for r in range(4):
            for c in range(3):
                x, y = 0.02 + c * 0.095, 0.05 + r * 0.075
                tilted(a, f"Key{r}_{c}", base, (x - 0.035, y - 0.027, 0.09), (x + 0.035, y + 0.027, 0.125), tilt, "black")
        for r in range(4):
            tilted(a, f"Fn{r}", base, (0.3 - 0.03, 0.05 + r * 0.075 - 0.025, 0.09), (0.3 + 0.03, 0.05 + r * 0.075 + 0.025, 0.12), tilt, "panel_dk")
        tilted(a, "Led", base, (0.3 - 0.015, 0.575, 0.09), (0.3 + 0.015, 0.595, 0.115), tilt, "display", bev=0.004)
        # cradle + handset (grip with earpiece and mouthpiece ends)
        tilted(a, "Cradle", base, (-0.36, 0.0, 0.09), (-0.14, 0.6, 0.12), tilt, "panel_dk", bev=0.012)
        tilted(a, "HandsetGrip", base, (-0.33, 0.08, 0.11), (-0.17, 0.52, 0.17), tilt, "black", bev=0.03, seg=2)
        tilted(a, "Earpiece", base, (-0.36, 0.4, 0.11), (-0.14, 0.58, 0.2), tilt, "black", bev=0.035, seg=2)
        tilted(a, "Mouthpiece", base, (-0.36, 0.0, 0.11), (-0.14, 0.17, 0.2), tilt, "black", bev=0.035, seg=2)
        # coiled cord hint: zigzag from the mouthpiece to the base front-left
        pts = [(-0.27, -0.08, 0.1), (-0.3, -0.13, 0.07), (-0.24, -0.18, 0.06), (-0.3, -0.23, 0.05), (-0.24, -0.28, 0.04)]
        for i in range(len(pts) - 1):
            a.tube(f"Cord{i}", pts[i], pts[i + 1], 0.016, 0.016, "black", seg=5)


def monitor_dual(lib, name="MonitorDualArmA"):
    pw, ph, z0 = 1.6, 1.0, 0.75
    with lib.asset(name, category="Electronics", collision="Box",
                   notes="Dual monitor arm with a base plate on the desk, two 1.6 wide screens angled slightly inward. "
                         "CleanScreenL/R are the wipe surfaces.") as a:
        a.lathe("Base", [(0, 0), (0.45, 0), (0.45, 0.04), (0.3, 0.07), (0.1, 0.09), (0, 0.09)], "blk_metal", seg=24, loc=(0, 0.4, 0))
        a.tube("Pole", (0, 0.4, 0.05), (0, 0.4, 1.9), 0.07, 0.07, "blk_metal", seg=12)
        a.tube("Collar", (0, 0.4, 1.15), (0, 0.4, 1.3), 0.11, 0.11, "panel_dk", seg=12)
        for s, n in ((-1, "L"), (1, "R")):
            ang = -s * R(10)
            cx = s * 0.85
            a.rbox(f"Bezel{n}", (cx - pw / 2, 0.0, z0), (cx + pw / 2, 0.12, z0 + ph), "black", bev=0.03, seg=2, rot=(0, 0, ang))
            a.rbox(f"CleanScreen{n}", (cx - pw / 2 + 0.05, -0.02, z0 + 0.1), (cx + pw / 2 - 0.05, 0.05, z0 + ph - 0.05),
                   "screen", bev=0.01, rot=(0, 0, ang))
            a.rbox(f"Mount{n}", (cx - 0.15, 0.1, z0 + ph / 2 - 0.15), (cx + 0.15, 0.3, z0 + ph / 2 + 0.15), "blk_metal",
                   bev=0.04, seg=2, rot=(0, 0, ang))
            a.tube(f"Arm{n}", (0, 0.4, 1.22), (cx, 0.22, z0 + ph / 2 + 0.02), 0.06, 0.06, "blk_metal", seg=10)
            a.lathe(f"Joint{n}", [(0, 0), (0.1, 0), (0.1, 0.12), (0, 0.12)], "panel_dk", seg=12, loc=(cx, 0.22, z0 + ph / 2 - 0.06))


def cctv_monitor(a, n, cx, z0, w=1.44, h=1.04):
    """One small security monitor of the CCTV bank: bezel, screen (CleanScreen<n>), rear housing, VESA plate
    reaching back to the crossbar at y 0.25."""
    yf = -0.05
    a.rbox(f"Bezel{n}", (cx - w / 2, yf, z0), (cx + w / 2, yf + 0.13, z0 + h), "black", bev=0.03, seg=1)
    a.rbox(f"CleanScreen{n}", (cx - w / 2 + 0.06, yf - 0.02, z0 + 0.1), (cx + w / 2 - 0.06, yf + 0.05, z0 + h - 0.06),
           "screen", bev=0.01)
    a.rbox(f"Rear{n}", (cx - w * 0.36, yf + 0.11, z0 + h * 0.18), (cx + w * 0.36, yf + 0.25, z0 + h * 0.84),
           "panel_dk", bev=0.05, seg=1)
    a.rbox(f"Vesa{n}", (cx - 0.22, 0.18, z0 + h / 2 - 0.22), (cx + 0.22, 0.27, z0 + h / 2 + 0.22), "blk_metal",
           bev=0.02)
    a.rbox(f"Led{n}", (cx + w / 2 - 0.16, yf - 0.025, z0 + 0.035), (cx + w / 2 - 0.12, yf + 0.02, z0 + 0.065),
           "display", bev=0.006)


def cctv_bank(lib, name="CCTVMonitorBank"):
    W2, D0, D1, RH = 2.25, -0.7, 0.7, 0.45      # riser half width, depth, height
    with lib.asset(name, category="Electronics", collision="Box",
                   notes="Security CCTV monitor bank 4.5 x 1.4 x 2.7 for a desk top: steel riser shelf (open cubby "
                         "with the DVR recorder and a camera joystick on top), 3 x 2 grid of 1.44 wide monitors on a "
                         "post-and-crossbar frame, cable bundle down the back into the riser. Screens are "
                         "CCTVMonitorBank_CleanScreen1..6 (wipe surfaces). Pivot bottom centre: put it on the desk top, "
                         "back edge to the wall.") as a:
        # riser shelf: bottom, top, sides, back (open front cubby)
        a.rbox("RiserBottom", (-W2, D0, 0.0), (W2, D1, 0.05), "cctv_grey", bev=0.02)
        a.rbox("RiserTop", (-W2, D0, RH - 0.06), (W2, D1, RH), "cctv_grey", bev=0.025)
        for s in (-1, 1):
            xa, xb = sorted((s * W2, s * (W2 - 0.06)))
            a.rbox(f"RiserSide{s}", (xa, D0, 0.03), (xb, D1, RH - 0.04), "cctv_grey", bev=0.015)
        a.rbox("RiserBack", (-W2 + 0.04, D1 - 0.05, 0.03), (W2 - 0.04, D1, RH - 0.04), "cctv_grey", bev=0.01)
        a.rbox("RiserLip", (-W2 + 0.02, D0 - 0.01, RH - 0.09), (W2 - 0.02, D0 + 0.04, RH - 0.03), "black",
               bev=0.01)
        for i, x in enumerate((-W2 + 0.25, W2 - 0.25)):
            for j, y in enumerate((D0 + 0.2, D1 - 0.2)):
                a.rbox(f"Foot{i}{j}", (x - 0.1, y - 0.1, -0.0), (x + 0.1, y + 0.1, 0.02), "rubber", bev=0.008)
        # DVR recorder in the cubby: body, front fascia, drive bay, status LEDs, vents
        dx0, dx1 = -1.95, -0.05
        a.rbox("Dvr", (dx0, D0 + 0.12, 0.04), (dx1, D1 - 0.08, 0.3), "panel_dk", bev=0.03, seg=1)
        a.rbox("DvrFascia", (dx0 + 0.02, D0 + 0.09, 0.06), (dx1 - 0.02, D0 + 0.14, 0.28), "black", bev=0.015)
        a.rbox("DvrBay", (dx0 + 0.15, D0 + 0.075, 0.12), (dx0 + 0.85, D0 + 0.11, 0.2), "panel_dk", bev=0.008)
        for i in range(4):
            x = dx1 - 0.25 - i * 0.12
            a.rbox(f"DvrLed{i}", (x - 0.025, D0 + 0.07, 0.2), (x + 0.025, D0 + 0.1, 0.23),
                   "display" if i != 1 else "cctv_led", bev=0.005)
        a.rbox("DvrPower", (dx1 - 0.28, D0 + 0.07, 0.1), (dx1 - 0.16, D0 + 0.1, 0.16), "plastic_g", bev=0.01)
        # second box: PoE switch beside it
        a.rbox("Switch", (0.15, D0 + 0.15, 0.04), (1.6, D1 - 0.1, 0.16), "steel_dk", bev=0.02)
        for i in range(8):
            x = 0.32 + i * 0.15
            a.rbox(f"Port{i}", (x - 0.05, D0 + 0.12, 0.07), (x + 0.05, D0 + 0.16, 0.12), "black", bev=0.005)
        # PTZ camera joystick controller on the riser top, front right
        jx, jy = 1.5, -0.38
        a.rbox("Ptz", (jx - 0.5, jy - 0.24, RH - 0.01), (jx + 0.5, jy + 0.24, RH + 0.12), "panel_dk", bev=0.04, seg=1)
        a.rbox("PtzLcd", (jx - 0.42, jy - 0.14, RH + 0.1), (jx - 0.08, jy + 0.12, RH + 0.135), "display", bev=0.008)
        for i in range(3):
            a.rbox(f"PtzKey{i}", (jx - 0.42 + i * 0.12, jy - 0.21, RH + 0.1), (jx - 0.33 + i * 0.12, jy - 0.16,
                                                                                RH + 0.14), "plastic_g", bev=0.008)
        a.lathe("PtzBoot", [(0, 0), (0.12, 0), (0.1, 0.05), (0.06, 0.08), (0, 0.09)], "rubber", seg=12,
                loc=(jx + 0.22, jy, RH + 0.11))
        a.tube("PtzStick", (jx + 0.22, jy, RH + 0.16), (jx + 0.22, jy - 0.02, RH + 0.42), 0.035, 0.03, "black", seg=8)
        a.lathe("PtzKnob", [(0, 0), (0.07, 0.0), (0.08, 0.05), (0.06, 0.12), (0, 0.13)], "black", seg=10,
                loc=(jx + 0.22, jy - 0.02, RH + 0.4))
        # frame: two square posts into the riser top, two crossbars at the monitor rows
        z_rows = (RH + 0.1, RH + 0.1 + 1.04 + 0.04)
        top = z_rows[1] + 1.04
        for s in (-1, 1):
            px = s * 1.45
            a.rbox(f"Post{s}", (px - 0.07, 0.3, RH - 0.03), (px + 0.07, 0.44, top - 0.1), "blk_metal", bev=0.02)
            a.rbox(f"PostShoe{s}", (px - 0.16, 0.22, RH - 0.01), (px + 0.16, 0.52, RH + 0.05), "blk_metal", bev=0.015)
            a.rbox(f"PostCap{s}", (px - 0.08, 0.29, top - 0.11), (px + 0.08, 0.45, top - 0.07), "black", bev=0.015)
        for k, z0 in enumerate(z_rows):
            zc = z0 + 0.52
            a.rbox(f"Crossbar{k}", (-2.15, 0.25, zc - 0.07), (2.15, 0.33, zc + 0.07), "blk_metal", bev=0.02)
        # 3 x 2 monitors
        n = 0
        for z0 in z_rows:
            for cx in (-1.48, 0.0, 1.48):
                n += 1
                cctv_monitor(a, n, cx, z0)
        # cable looms: one down the back of each post into the riser, the middle monitors' leads along the crossbars
        for s in (-1, 1):
            px = s * 1.45
            a.tube(f"Loom{s}", (px, 0.47, RH - 0.02), (px, 0.47, top - 0.4), 0.045, 0.045, "black", seg=8)
            for k, zt in enumerate((RH + 0.5, z_rows[0] + 0.95, z_rows[1] + 0.6)):
                a.tube(f"Tie{s}{k}", (px, 0.47, zt), (px, 0.47, zt + 0.04), 0.058, 0.058, "plastic_g", seg=8)
            for k, z0 in enumerate(z_rows):
                zc = z0 + 0.52
                a.tube(f"Lead{s}{k}", (s * 0.1, 0.345, zc), (px, 0.345, zc), 0.025, 0.025, "black", seg=6)
        a.sweep("CablePower", [(-1.0, D1 - 0.06, 0.15), (-1.0, D1 + 0.1, 0.12), (-0.9, D1 + 0.25, 0.022)], 0.025,
                "black", res=4)


if __name__ == "__main__":
    lib = Library("gen_electronics")
    tv_stand(lib, "TvA", 5.0)
    tv_stand(lib, "TvB", 5.6)
    tv_stand(lib, "TvC", 6.0)
    tv_wall(lib, "TvWallA", 5.0)
    tv_wall(lib, "TvWallB", 5.6)
    tv_wall(lib, "TvWallC", 6.0)
    monitor(lib)
    keyboard(lib)
    mouse(lib)
    laptop(lib)
    speaker(lib)
    soundbar(lib)
    desk_phone(lib)
    monitor_dual(lib)
    cctv_bank(lib)
    lib.finish()
