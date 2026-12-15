"""Office appliances (ASSET_LIB.md section 11): copier, shredder, microwave, water cooler, bean-to-cup coffee machine,
server rack. Category "OfficeAppliances".

Brief (style A, clean realistic; quality bar: gen_kitchen_appliances.py)
- Seen at walking distance in the Office Tower (floor 60): copy room, break room, server closet. Player ~5 studs.
- Sizes in studs (W x H x D), front = -Y, pivot bottom centre:
  * CopierA              7 x 4 x 4.5  floor MFP: caster plinth, base cabinet with 3 paper drawers (seams, grip bars),
                         printer body, in-body output gap with paper, scanner, ADF lid on top (top 4.0), touch panel on
                         an arm at the front right, side output tray on the left. Light grey + dark grey + blue accent.
                         Silhouette: wide low box with a slot cut through its upper third, a tilted panel jutting out
                         at the right and a tray sticking out at the left.
  * ShredderA            1.6 x 2.4 x 1.2  bin body with a pull-out front bin + level window, dark head with a feed slot.
  * MicrowaveA           1.8 x 1.05 x 1.3  steel box, black door with a dark glass window (CleanWindow), keypad.
  * WaterCoolerA         1.1 x ~5.0 x 1.1  white cabinet 3.2 tall, tap niche with red/blue taps, drip tray, 5-gallon
                         translucent blue bottle upside down on top.
  * CoffeeMachineOfficeA 1.4 x 1.9 x 1.6  black bean-to-cup machine: steel fascia with display, cup recess with a
                         twin spout, drip tray + cup grille, smoked hopper lid (separate, keep) on top.
  * ServerRackA          2.8 x 7 x 3.5  42U black rack: plinth, four casters, side panels, top cap,
                         perforated front door (real holes, see servers + status LEDs through it), rear door.
  Big Boy Movies (back of house):
  * SafeA                2.3 x 3.0 x 2.3  dark green-grey cash safe on a plinth: proud door (separate, hinges on the
                         +X edge, barrel hinges on the body), 3-spoke chrome wheel handle, combination dial, brass
                         nameplate. Door parts: _Door, _DoorChrome, _DoorDial, _DoorPlate.
  * ElectricalPanelA     2.4 x 4.5 (enclosure) x 0.5, wall pivot, 7.2 tall overall: grey panel board with a dead-front
                         trim, door (separate, piano hinge on -X, latch, yellow warning label, directory card), three
                         conduits up into a wireway on a strut with clamps.
- Joins: drawers and doors sit on dark seam panels, handles go into the fronts, trays go into the bodies,
  bottle neck sits in the cooler collar, casters go into the plinths.
- Budget: appliances <= 4000 tris each. No Roblox lights (LEDs are tiny Neon parts only).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "office_lt": ("D3D5D7", 0.45, 0.0, "SmoothPlastic", 0),     # copier / shredder light grey
    "office_dk": ("4A4E55", 0.5, 0.0, "SmoothPlastic", 0),      # copier dark grey trays, ADF
    "office_blue": ("2F6DB5", 0.4, 0.0, "SmoothPlastic", 0),    # accent
    "paper": ("F6F5F0", 0.7, 0.0, "SmoothPlastic", 0),
    "bottle_blue": ("8CC4EC", 0.1, 0.0, "Glass", 0.45),         # water cooler bottle
    "water": ("4F9AD6", 0.1, 0.0, "Glass", 0.35),
    "smoked": ("3A3F45", 0.1, 0.0, "Glass", 0.25),              # hopper lid, level window
    "tap_red": ("C8382E", 0.4, 0.0, "SmoothPlastic", 0),
    "tap_blue": ("2F6FC4", 0.4, 0.0, "SmoothPlastic", 0),
    "led_green": ("4BE37A", 0.3, 0.0, "Neon", 0),
    "led_blue": ("4FA8FF", 0.3, 0.0, "Neon", 0),
    "led_amber": ("F2A93B", 0.3, 0.0, "Neon", 0),
    "safe_body": ("46524E", 0.4, 0.35, "SmoothPlastic", 0),    # dark green-grey safe steel
    "panel_grey": ("A3A8AB", 0.5, 0.3, "SmoothPlastic", 0),    # grey powder-coated electrical enclosure
    "warn_yel": ("F2C230", 0.5, 0.0, "SmoothPlastic", 0),      # warning label
})

CAT = "OfficeAppliances"


# ------------------------------------------------------------------ helpers
def rbox_c(a, role, c, size, swatch, rot=(0, 0, 0), bev=0.02, seg=1, keep=False):
    c, s = Vector(c), Vector(size) / 2
    return a.rbox(role, c - s, c + s, swatch, bev=bev, seg=seg, rot=rot, keep=keep)


def on_panel(c0, rot, off):
    """World centre of a point offset `off` (panel-local) from a panel centred at c0 with rotation rot."""
    return Vector(c0) + Euler(rot).to_matrix() @ Vector(off)


def caster(a, role, x, y, top, r=0.1, seg=12, cap=0.25):
    """Swivel caster: top plate into the body above, fork, rubber wheel standing on z = 0."""
    a.rbox(role + "Plate", (x - 0.12, y - 0.12, top - 0.04), (x + 0.12, y + 0.12, top + 0.03), "blk_metal", bev=0.015)
    a.rbox(role + "Fork", (x - 0.075, y - 0.06, r), (x + 0.075, y + 0.1, top - 0.02), "blk_metal", bev=0.02)
    a.tube(role + "Wheel", (x - 0.055, y, r), (x + 0.055, y, r), r, r, "rubber", seg=seg, cap_round=cap)


def join_parts(a, obs):
    """Join kept parts of one swatch into the first one (one mesh for a moving piece made of several shapes)."""
    gone = {id(o) for o in obs[1:]}
    a.parts = [p for p in a.parts if id(p) not in gone]
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs):
        bpy.ops.object.join()


def foot(a, role, x, y, top, r=0.08):
    a.lathe(role, [(0, 0), (r, 0), (r, 0.02), (r * 0.8, 0.05), (r * 0.7, top), (0, top)], "rubber", seg=10,
            loc=(x, y, 0))


def perf_sheet(a, role, x0, x1, z0, z1, y, nx, nz, hole_w, hole_h, depth, swatch, ext=0.0):
    """Flat sheet in the XZ plane at y facing -Y, with nx x nz rectangular through-holes (walls `depth` deep).
    ext widens the solid border left and right (so the sheet edge passes through the door stiles)."""
    cw, ch = (x1 - x0) / nx, (z1 - z0) / nz
    xs = [x0]
    for i in range(nx):
        cx = x0 + (i + 0.5) * cw
        xs += [cx - hole_w / 2, cx + hole_w / 2]
    xs.append(x1)
    xs[0], xs[-1] = x0 - ext, x1 + ext
    zs = [z0]
    for k in range(nz):
        cz = z0 + (k + 0.5) * ch
        zs += [cz - hole_h / 2, cz + hole_h / 2]
    zs.append(z1)
    bm = bmesh.new()
    V = {(i, k): bm.verts.new((x, y, z)) for i, x in enumerate(xs) for k, z in enumerate(zs)}
    for i in range(len(xs) - 1):
        for k in range(len(zs) - 1):
            quad = [V[i, k], V[i + 1, k], V[i + 1, k + 1], V[i, k + 1]]
            if i % 2 == 1 and k % 2 == 1:  # hole: walls only, normals into the hole
                back = [bm.verts.new(v.co + Vector((0, depth, 0))) for v in quad]
                for j in range(4):
                    bm.faces.new((quad[j], quad[(j + 1) % 4], back[(j + 1) % 4], back[j]))
            else:
                bm.faces.new(quad)
    return a._finish(role, bm, swatch, recalc=False)


# ------------------------------------------------------------------ copier
def copier(lib, name="CopierA"):
    hx, y0, y1 = 2.6, -1.95, 2.0
    with lib.asset(name, CAT, "Box",
                   notes="Floor multifunction copier, 7 x 4 x 4.5. ADFLid is the scanner lid (separate, could hinge "
                         "at its back edge). Touch panel on the arm at the front right.") as a:
        for i, (x, y) in enumerate(((-2.3, -1.7), (2.3, -1.7), (-2.3, 1.75), (2.3, 1.75))):
            caster(a, f"Caster{i}", x, y, 0.27)
        a.rbox("Plinth", (-hx + 0.06, y0 + 0.05, 0.24), (hx - 0.06, y1 - 0.05, 0.36), "office_dk", bev=0.03)
        a.rbox("Cabinet", (-hx, y0, 0.33), (hx, y1, 1.96), "office_lt", bev=0.06, seg=2)
        # three paper drawers on a dark seam panel
        a.rbox("DrawerSeam", (-hx + 0.08, y0 - 0.05, 0.38), (hx - 0.08, y0 + 0.05, 1.93), "panel_dk")
        for i, (z0, z1) in enumerate(((0.42, 0.92), (0.96, 1.42), (1.46, 1.92))):
            a.rbox(f"Drawer{i}", (-hx + 0.04, y0 - 0.12, z0), (hx - 0.04, y0 - 0.02, z1), "office_lt", bev=0.04)
            a.rbox(f"DrawerGrip{i}", (-0.85, y0 - 0.2, z1 - 0.19), (0.85, y0 - 0.09, z1 - 0.08), "office_dk",
                   bev=0.03, seg=1)
            a.rbox(f"DrawerLevel{i}", (-2.3, y0 - 0.15, z0 + 0.16), (-2.0, y0 - 0.09, z0 + 0.3), "panel_dk",
                   bev=0.015)
            a.rbox(f"DrawerTag{i}", (1.8, y0 - 0.15, z0 + 0.18), (2.25, y0 - 0.09, z0 + 0.3), "paper", bev=0.015)
        # printer engine body with two front covers split by a seam, blue accent band
        a.rbox("Engine", (-hx, y0, 1.93), (hx, y1, 2.9), "office_lt", bev=0.06, seg=2)
        a.rbox("CoverSeam", (-hx + 0.08, y0 - 0.05, 2.0), (hx - 0.08, y0 + 0.05, 2.84), "panel_dk")
        a.rbox("CoverL", (-hx + 0.04, y0 - 0.12, 2.02), (1.14, y0 - 0.02, 2.82), "office_lt", bev=0.04)
        a.rbox("CoverR", (1.2, y0 - 0.12, 2.02), (hx - 0.04, y0 - 0.02, 2.82), "office_lt", bev=0.04)
        a.rbox("Accent", (-hx + 0.1, y0 - 0.15, 2.62), (1.0, y0 - 0.1, 2.68), "office_blue", bev=0.015)
        a.rbox("CoverPull", (-0.6, y0 - 0.18, 2.1), (0.6, y0 - 0.1, 2.2), "office_dk", bev=0.03)
        # output gap between body and scanner: right column + back wall hold the scanner up
        a.rbox("Column", (1.15, y0, 2.86), (hx, y1, 3.32), "office_lt", bev=0.05, seg=2)
        a.rbox("BackWall", (-hx, 0.9, 2.86), (1.2, y1, 3.32), "office_lt", bev=0.05, seg=2)
        a.rbox("GapLining", (-hx + 0.05, y0 + 0.2, 2.86), (1.2, 0.95, 2.92), "panel_dk", bev=0.02)
        a.rbox("ExitSlot", (-2.2, 0.85, 2.98), (0.8, 0.94, 3.12), "panel_dk", bev=0.02)
        a.rbox("OutTray", (-2.35, -1.55, 2.9), (0.95, 0.95, 2.97), "office_dk", bev=0.025)
        a.rbox("OutPaper", (-1.7, -1.15, 2.96), (0.4, 0.75, 3.03), "paper", bev=0.01)
        # scanner and the ADF lid on top (top at 4.0)
        a.rbox("Scanner", (-hx, y0, 3.3), (hx, y1, 3.66), "office_lt", bev=0.05, seg=2)
        a.rbox("ScanLine", (-hx + 0.1, y0 - 0.02, 3.4), (hx - 0.1, y0 + 0.03, 3.44), "panel_dk")
        a.rbox("ADFLid", (-hx + 0.1, y0 + 0.08, 3.64), (hx - 0.1, y1 - 0.06, 3.77), "office_lt", bev=0.04, seg=2,
               keep=True)
        a.rbox("ADF", (0.9, y0 + 0.2, 3.74), (hx - 0.15, y1 - 0.2, 4.0), "office_dk", bev=0.08, seg=2)
        a.rbox("ADFStripe", (0.95, y0 + 0.15, 3.82), (hx - 0.2, y0 + 0.22, 3.86), "office_blue", bev=0.01)
        a.rbox("FeedTray", (-2.15, -1.35, 3.82), (1.0, 1.35, 3.87), "office_dk", bev=0.02, rot=(0, R(3), 0))
        for i, y in enumerate((-1.1, 1.1)):
            a.rbox(f"FeedGuide{i}", (-1.2, y - 0.04, 3.84), (0.95, y + 0.04, 3.94), "office_dk", bev=0.02,
                   rot=(0, R(3), 0))
        a.rbox("FeedPaper", (-1.9, -1.0, 3.86), (0.9, 1.0, 3.9), "paper", bev=0.01, rot=(0, R(3), 0))
        # touch panel on an arm at the front right
        a.rbox("PanelArm", (2.3, y0 - 0.38, 3.18), (2.85, y0 + 0.1, 3.32), "office_dk", bev=0.04, seg=1)
        prot = (R(-55), 0, 0)
        pc = (3.0, -2.1, 3.36)
        rbox_c(a, "Panel", pc, (1.1, 0.12, 0.8), "office_dk", rot=prot, bev=0.04, seg=2)
        rbox_c(a, "PanelScreen", on_panel(pc, prot, (-0.1, -0.05, 0.04)), (0.78, 0.04, 0.56), "screen", rot=prot,
               bev=0.015)
        rbox_c(a, "PanelUI", on_panel(pc, prot, (-0.1, -0.07, 0.24)), (0.7, 0.02, 0.08), "display", rot=prot,
               bev=0.008)
        rbox_c(a, "StartKey", on_panel(pc, prot, (0.4, -0.06, -0.15)), (0.15, 0.06, 0.15), "office_blue", rot=prot,
               bev=0.025)
        for i, z in enumerate((0.05, 0.22)):
            rbox_c(a, f"Key{i}", on_panel(pc, prot, (0.4, -0.06, z)), (0.15, 0.05, 0.1), "plastic_g", rot=prot,
                   bev=0.02)
        # left side output tray (sloping up outward) with a stop lip, right side bypass tray and vents
        trot = (0, R(10), 0)
        a.rbox("SideTray", (-3.42, -1.25, 2.28), (-2.5, 1.25, 2.36), "office_dk", bev=0.025, rot=trot)
        a.rbox("SideTrayLip", (-3.47, -1.25, 2.39), (-3.39, 1.25, 2.58), "office_dk", bev=0.025)
        a.rbox("SidePaper", (-3.3, -1.0, 2.35), (-2.62, 1.0, 2.4), "paper", bev=0.01, rot=trot)
        a.rbox("Bypass", (hx - 0.05, -1.2, 2.2), (hx + 0.07, 1.2, 2.66), "office_dk", bev=0.03)
        for i in range(5):
            z = 1.1 + i * 0.14
            a.rbox(f"VentR{i}", (hx - 0.04, 0.0, z), (hx + 0.03, 1.6, z + 0.07), "panel_dk", bev=0.012)
            a.rbox(f"VentB{i}", (-2.0, y1 - 0.04, 2.1 + i * 0.14), (-0.4, y1 + 0.03, 2.17 + i * 0.14), "panel_dk",
                   bev=0.012)
        a.rbox("PowerBox", (1.2, y1 - 0.04, 0.7), (1.8, y1 + 0.08, 1.1), "office_dk", bev=0.03)


# ------------------------------------------------------------------ shredder
def shredder(lib, name="ShredderA"):
    hx, hy = 0.8, 0.53
    with lib.asset(name, CAT, "Box", notes="Office shredder bin, 1.6 x 2.4 x 1.2. Feed slot on top of the head.") as a:
        for i, (x, y) in enumerate(((-0.6, -0.36), (0.6, -0.36), (-0.6, 0.36), (0.6, 0.36))):
            caster(a, f"Caster{i}", x, y, 0.2, r=0.07)
        a.rbox("Body", (-hx, -hy, 0.17), (hx, hy, 1.86), "office_lt", bev=0.06, seg=2)
        # pull-out bin front on a seam panel, grip recess, level window
        a.rbox("BinSeam", (-hx + 0.06, -hy - 0.04, 0.24), (hx - 0.06, -hy + 0.05, 1.76), "panel_dk")
        a.rbox("BinFront", (-hx + 0.03, -hy - 0.1, 0.27), (hx - 0.03, -hy - 0.02, 1.73), "office_lt", bev=0.04, seg=2)
        a.rbox("Grip", (-0.4, -hy - 0.15, 1.5), (0.4, -hy - 0.07, 1.6), "panel_dk", bev=0.03)
        a.rbox("Window", (0.5, -hy - 0.13, 0.45), (0.6, -hy - 0.07, 1.3), "smoked", bev=0.02)
        # dark head unit with a feed slot (two halves over a dark slot floor)
        a.rbox("Head", (-hx - 0.02, -hy - 0.04, 1.82), (hx + 0.02, hy + 0.02, 2.24), "black", bev=0.06, seg=2)
        a.rbox("HeadF", (-hx - 0.02, -hy - 0.04, 2.15), (hx + 0.02, -0.035, 2.4), "black", bev=0.06, seg=2)
        a.rbox("HeadB", (-hx - 0.02, 0.035, 2.15), (hx + 0.02, hy + 0.02, 2.4), "black", bev=0.06, seg=2)
        a.rbox("SlotFloor", (-0.6, -0.08, 2.2), (0.6, 0.08, 2.3), "panel_dk", bev=0.01)
        a.rbox("SlotLip", (-0.66, -0.1, 2.38), (0.66, 0.1, 2.41), "panel_dk", bev=0.012)
        # controls: buttons and two LEDs on the head front
        for i, (x, sw) in enumerate(((0.25, "plastic_g"), (0.45, "plastic_g"))):
            a.rbox(f"Button{i}", (x - 0.07, -hy - 0.08, 1.97), (x + 0.07, -hy - 0.01, 2.09), sw, bev=0.02)
        a.rbox("LedOn", (0.58, -hy - 0.07, 2.0), (0.64, -hy - 0.02, 2.06), "led_green", bev=0.01)
        a.rbox("Badge", (-0.6, -hy - 0.07, 1.98), (-0.2, -hy - 0.02, 2.06), "steel", bev=0.01)


# ------------------------------------------------------------------ microwave
def microwave(lib, name="MicrowaveA"):
    hx, y0, y1 = 0.9, -0.45, 0.72
    with lib.asset(name, CAT, "Box",
                   notes="Counter microwave, 1.8 x 1.05 x 1.3. CleanWindow = dark glass door window (wipe surface).") as a:
        for i, (x, y) in enumerate(((-0.72, -0.32), (0.72, -0.32), (-0.72, 0.57), (0.72, 0.57))):
            foot(a, f"Foot{i}", x, y, 0.06, r=0.06)
        a.rbox("Body", (-hx, y0, 0.04), (hx, y1, 1.05), "steel", bev=0.05, seg=2)
        a.rbox("FrontFrame", (-hx + 0.01, y0 - 0.04, 0.05), (hx - 0.01, y0 + 0.05, 1.04), "black", bev=0.04, seg=2)
        a.rbox("Door", (-hx + 0.04, y0 - 0.09, 0.1), (0.42, y0 - 0.02, 0.99), "black", bev=0.04, seg=2)
        a.rbox("CleanWindow", (-0.74, y0 - 0.11, 0.24), (0.14, y0 - 0.06, 0.85), "screen", bev=0.03, seg=2)
        a.rbox("Handle", (0.25, y0 - 0.17, 0.3), (0.34, y0 - 0.06, 0.8), "steel_dk", bev=0.035, seg=2)
        # keypad: display, 4 x 3 keys, start key, door release
        a.rbox("Keypad", (0.47, y0 - 0.07, 0.1), (hx - 0.05, y0 - 0.02, 0.99), "panel_dk", bev=0.02)
        a.rbox("Display", (0.53, y0 - 0.09, 0.83), (hx - 0.11, y0 - 0.05, 0.93), "display", bev=0.01)
        for r in range(4):
            for c in range(3):
                x = 0.56 + c * 0.1
                z = 0.7 - r * 0.09
                a.rbox(f"Key{r}{c}", (x - 0.035, y0 - 0.1, z - 0.03), (x + 0.035, y0 - 0.05, z + 0.03),
                       "plastic_g", bev=0.012)
        a.rbox("StartKey", (0.53, y0 - 0.1, 0.25), (hx - 0.11, y0 - 0.05, 0.33), "led_green", bev=0.012)
        a.rbox("Release", (0.53, y0 - 0.11, 0.13), (hx - 0.11, y0 - 0.05, 0.21), "plastic_g", bev=0.02)
        for i in range(5):  # side vents
            z = 0.55 + i * 0.08
            a.rbox(f"Vent{i}", (hx - 0.03, 0.05, z), (hx + 0.01, 0.55, z + 0.035), "panel_dk", bev=0.008)


# ------------------------------------------------------------------ water cooler
def water_cooler(lib, name="WaterCoolerA"):
    hx = 0.55
    top = 3.2
    with lib.asset(name, CAT, "Box",
                   notes="Bottled water cooler: cabinet 3.2 tall + 5-gallon bottle (top ~5.0). Red/blue taps, drip "
                         "tray. Bottle is a separate translucent part.") as a:
        for i, (x, y) in enumerate(((-0.42, -0.42), (0.42, -0.42), (-0.42, 0.42), (0.42, 0.42))):
            foot(a, f"Foot{i}", x, y, 0.1, r=0.06)
        a.rbox("Body", (-hx, -hx, 0.08), (hx, hx, top), "appliance", bev=0.06, seg=2)
        a.rbox("Cap", (-hx - 0.02, -hx - 0.02, top - 0.04), (hx + 0.02, hx + 0.02, top + 0.08), "appliance",
               bev=0.04, seg=2)
        a.lathe("Collar", [(0, top), (0.24, top), (0.24, top + 0.1), (0.21, top + 0.16), (0, top + 0.16)],
                "plastic_g", seg=20)
        # tap niche (dark), hood above the taps, taps, drip tray with grille
        a.rbox("Niche", (-0.4, -hx - 0.03, 1.95), (0.4, -hx + 0.04, 2.85), "panel_dk", bev=0.03)
        a.rbox("Hood", (-0.42, -hx - 0.14, 2.72), (0.42, -hx + 0.02, 2.88), "appliance", bev=0.05, seg=2)
        for i, (x, sw) in enumerate(((-0.17, "tap_blue"), (0.17, "tap_red"))):
            a.tube(f"TapBody{i}", (x, -hx, 2.6), (x, -hx - 0.12, 2.6), 0.045, 0.045, "plastic_g", seg=10)
            a.tube(f"TapNozzle{i}", (x, -hx - 0.1, 2.6), (x, -hx - 0.1, 2.5), 0.03, 0.025, "plastic_g", seg=8)
            a.rbox(f"TapPaddle{i}", (x - 0.06, -hx - 0.19, 2.52), (x + 0.06, -hx - 0.12, 2.7), sw, bev=0.025)
        a.rbox("DripTray", (-0.38, -hx - 0.24, 1.95), (0.38, -hx + 0.02, 2.06), "panel_dk", bev=0.03)
        for i in range(5):
            x = -0.28 + i * 0.14
            a.rbox(f"Grille{i}", (x - 0.025, -hx - 0.21, 2.05), (x + 0.025, -hx - 0.02, 2.08), "chrome", bev=0.008)
        # lower storage door + handle, side vents, back coil box
        a.rbox("DoorSeam", (-hx + 0.06, -hx - 0.02, 0.22), (hx - 0.06, -hx + 0.03, 1.7), "panel_dk")
        a.rbox("Door", (-hx + 0.04, -hx - 0.06, 0.24), (hx - 0.04, -hx - 0.01, 1.68), "appliance", bev=0.035, seg=2)
        a.rbox("DoorPull", (0.3, -hx - 0.11, 1.0), (0.38, -hx - 0.04, 1.45), "plastic_g", bev=0.025)
        for s in (-1, 1):
            for i in range(4):
                z = 2.3 + i * 0.12
                a.rbox(f"Vent{s}{i}", (s * hx - 0.02, -0.25, z), (s * hx + 0.02, 0.25, z + 0.05), "plastic_g",
                       bev=0.01)
        a.rbox("Coil", (-0.35, hx - 0.03, 0.5), (0.35, hx + 0.05, 1.9), "blk_metal", bev=0.03)
        # 5-gallon bottle, neck down in the collar, two ribs; water inside
        b0 = top + 0.08
        prof = smooth_profile([(0, b0), (0.1, b0), (0.11, b0 + 0.18), (0.16, b0 + 0.28), (0.4, b0 + 0.45),
                               (0.47, b0 + 0.62), (0.47, b0 + 0.8), (0.45, b0 + 0.86), (0.47, b0 + 0.92),
                               (0.47, b0 + 1.22), (0.45, b0 + 1.28), (0.47, b0 + 1.34), (0.47, b0 + 1.62),
                               (0.42, b0 + 1.74), (0.2, b0 + 1.79), (0, b0 + 1.8)], per_seg=2)
        a.lathe("Bottle", prof, "bottle_blue", seg=20, keep=True)
        wprof = smooth_profile([(0, b0 + 0.02), (0.08, b0 + 0.02), (0.09, b0 + 0.18), (0.14, b0 + 0.29),
                                (0.37, b0 + 0.47), (0.42, b0 + 0.64), (0.42, b0 + 0.8)], per_seg=2)
        wprof = wprof[:-1] + [(0.42, b0 + 0.8), (0.42, b0 + 1.1), (0, b0 + 1.1)]  # flat water surface
        a.lathe("Water", wprof, "water", seg=16)


# ------------------------------------------------------------------ coffee machine
def coffee_machine(lib, name="CoffeeMachineOfficeA"):
    hx, y0, y1 = 0.7, -0.72, 0.8
    with lib.asset(name, CAT, "Box",
                   notes="Bean-to-cup coffee machine for the break-room counter, 1.4 x 1.9 x 1.6. HopperLid is "
                         "separate (could hinge at its back edge). CleanDripTray = cup grille.") as a:
        for i, (x, y) in enumerate(((-0.55, -0.6), (0.55, -0.6), (-0.55, 0.65), (0.55, 0.65))):
            foot(a, f"Foot{i}", x, y, 0.06, r=0.05)
        a.rbox("Body", (-hx, y0 + 0.3, 0.04), (hx, y1, 1.78), "black", bev=0.07, seg=2)
        # side cheeks and head frame the cup recess
        for s in (-1, 1):
            a.rbox(f"Cheek{s}", (min(s * hx, s * (hx - 0.24)), y0, 0.04), (max(s * hx, s * (hx - 0.24)), y0 + 0.33,
                                                                           1.77), "steel_dk", bev=0.06, seg=2)
        a.rbox("Head", (-hx + 0.22, y0 + 0.01, 1.0), (hx - 0.22, y0 + 0.36, 1.78), "black", bev=0.05, seg=2)
        a.rbox("Fascia", (-hx + 0.06, y0 - 0.04, 1.06), (hx - 0.06, y0 + 0.05, 1.72), "steel", bev=0.04, seg=2)
        a.rbox("Screen", (-0.4, y0 - 0.07, 1.3), (0.4, y0 - 0.02, 1.62), "screen", bev=0.02)
        a.rbox("ScreenUI", (-0.34, y0 - 0.085, 1.48), (0.34, y0 - 0.06, 1.56), "display", bev=0.008)
        for i in range(4):
            x = -0.36 + i * 0.24
            a.rbox(f"Button{i}", (x - 0.07, y0 - 0.08, 1.14), (x + 0.07, y0 - 0.02, 1.22), "black", bev=0.02)
        a.rbox("CupLight", (-0.35, y0 + 0.05, 0.97), (0.35, y0 + 0.2, 1.02), "bulb", bev=0.01)
        a.rbox("RecessBack", (-hx + 0.2, y0 + 0.26, 0.15), (hx - 0.2, y0 + 0.34, 1.02), "panel_dk", bev=0.02)
        # twin spout under the head
        a.rbox("SpoutBlock", (-0.18, y0 + 0.08, 0.84), (0.18, y0 + 0.3, 1.02), "steel", bev=0.03, seg=1)
        for i, x in enumerate((-0.07, 0.07)):
            a.tube(f"Spout{i}", (x, y0 + 0.17, 0.86), (x, y0 + 0.17, 0.76), 0.035, 0.03, "chrome", seg=10)
        # drip tray + cup grille on the base (slides out at the front)
        a.rbox("DripTray", (-hx + 0.04, y0 - 0.06, 0.05), (hx - 0.04, y0 + 0.36, 0.22), "black", bev=0.04, seg=2)
        a.rbox("CleanDripTray", (-0.44, y0 + 0.0, 0.2), (0.44, y0 + 0.3, 0.25), "steel", bev=0.02, seg=1)
        for i in range(6):
            x = -0.36 + i * 0.144
            a.rbox(f"Slot{i}", (x - 0.025, y0 + 0.04, 0.23), (x + 0.025, y0 + 0.26, 0.26), "panel_dk", bev=0.008)
        # top: bean hopper under a smoked lid, water tank lid at the back
        a.rbox("HopperRim", (-0.55, -0.35, 1.74), (0.1, 0.45, 1.8), "panel_dk", bev=0.02)
        a.rbox("HopperLid", (-0.52, -0.32, 1.78), (0.07, 0.42, 1.9), "smoked", bev=0.04, seg=2, keep=True)
        a.rbox("TankLid", (0.2, 0.0, 1.76), (0.6, 0.7, 1.82), "steel", bev=0.025)


# ------------------------------------------------------------------ server rack
def server_rack(lib, name="ServerRackA"):
    hx, y0, y1, H = 1.4, -1.68, 1.7, 7.0
    with lib.asset(name, CAT, "Box",
                   notes="42U server rack, 2.8 x 7 x 3.5. Perforated front door with real holes: servers and tiny "
                         "Neon status LEDs show through. No Roblox light.") as a:
        for i, (x, y) in enumerate(((-1.15, -1.4), (1.15, -1.4), (-1.15, 1.4), (1.15, 1.4))):
            caster(a, f"Caster{i}", x, y, 0.3, r=0.11, seg=10, cap=0.0)
        a.rbox("Plinth", (-hx + 0.04, y0 + 0.04, 0.28), (hx - 0.04, y1 - 0.04, 0.52), "blk_metal", bev=0.03)
        for s in (-1, 1):  # side panels with a recessed field
            a.rbox(f"Side{s}", (min(s * hx, s * (hx - 0.08)), y0 + 0.08, 0.48), (max(s * hx, s * (hx - 0.08)),
                                                                                 y1 - 0.06, H - 0.18),
                   "blk_metal", bev=0.04, seg=1)
            a.rbox(f"SideField{s}", (s * hx - 0.02, y0 + 0.4, 0.9), (s * hx + 0.02, y1 - 0.35, H - 0.6), "black",
                   bev=0.02)
        a.rbox("Top", (-hx, y0 + 0.05, H - 0.2), (hx, y1 - 0.02, H), "blk_metal", bev=0.05, seg=2)
        for i in range(4):  # top vent slots
            x = -0.75 + i * 0.5
            a.rbox(f"TopVent{i}", (x - 0.12, -0.9, H - 0.03), (x + 0.12, 0.9, H + 0.015), "black")
        a.rbox("CableBrush", (-0.5, 1.0, H - 0.03), (0.5, 1.4, H + 0.02), "rubber", bev=0.01)
        # interior: dark back, two mounting rails, servers
        a.rbox("Interior", (-hx + 0.06, y1 - 0.4, 0.5), (hx - 0.06, y1 - 0.34, H - 0.2), "black")
        for s in (-1, 1):
            a.rbox(f"Rail{s}", (s * 1.12 - 0.07, y0 + 0.24, 0.5), (s * 1.12 + 0.07, y0 + 0.36, H - 0.2), "steel_dk")
        u = 0.148  # 1U
        units = [(6.3, 1, "led_green"), (6.08, 1, "led_green"), (5.7, 2, "led_blue"), (5.2, 2, "led_green"),
                 (4.5, 4, "led_amber"), (3.6, 2, "led_green"), (3.2, 1, "led_blue"), (2.5, 4, None),
                 (1.6, 2, "led_green"), (1.15, 2, "led_green")]
        for i, (z, n, led) in enumerate(units):
            zt = z + n * u - 0.015
            a.rbox(f"Server{i}", (-1.08, y0 + 0.32, z), (1.08, y1 - 0.36, zt), "panel_dk", bev=0.02)
            for j in range(3 if n >= 2 else 0):  # drive bay lines
                x = -0.55 + j * 0.4
                a.rbox(f"Bay{i}{j}", (x - 0.17, y0 + 0.3, z + 0.05), (x + 0.17, y0 + 0.33, zt - 0.05), "plastic_g")
            if led:
                for j in range(2):
                    x = 0.75 + j * 0.12
                    a.rbox(f"Led{i}{j}", (x - 0.03, y0 + 0.29, z + 0.05), (x + 0.03, y0 + 0.33, z + 0.1),
                           led if j == 0 else "led_green")
        # front door: frame + perforated sheet with real holes, swing handle, hinges
        dy = y0
        a.rbox("DoorTop", (-hx + 0.04, dy, H - 0.6), (hx - 0.04, dy + 0.1, H - 0.2), "blk_metal", bev=0.04, seg=1)
        a.rbox("DoorBottom", (-hx + 0.04, dy, 0.5), (hx - 0.04, dy + 0.1, 0.95), "blk_metal", bev=0.04, seg=1)
        for s in (-1, 1):
            a.rbox(f"DoorStile{s}", (min(s * (hx - 0.04), s * (hx - 0.24)), dy, 0.5),
                   (max(s * (hx - 0.04), s * (hx - 0.24)), dy + 0.1, H - 0.2), "blk_metal", bev=0.04, seg=1)
        perf_sheet(a, "DoorMesh", -hx + 0.22, hx - 0.22, 0.93, H - 0.58, dy + 0.05, 4, 24, 0.38, 0.13, 0.05,
                   "blk_metal", ext=0.2)
        a.rbox("HandleBase", (hx - 0.2, dy - 0.04, 3.2), (hx - 0.08, dy + 0.02, 4.0), "black", bev=0.025, seg=1)
        a.rbox("Handle", (hx - 0.18, dy - 0.1, 3.3), (hx - 0.1, dy - 0.02, 3.85), "steel", bev=0.025, seg=1)
        a.rbox("Badge", (-0.4, dy - 0.02, H - 0.48), (0.4, dy + 0.02, H - 0.34), "steel_dk", bev=0.01)
        for i, z in enumerate((1.2, H - 1.0)):
            a.tube(f"Hinge{i}", (-hx + 0.04, dy + 0.02, z), (-hx + 0.04, dy + 0.02, z + 0.3), 0.04, 0.04, "steel_dk",
                   seg=8)
        # rear door (plain, vented band)
        a.rbox("RearDoor", (-hx + 0.04, y1 - 0.1, 0.5), (hx - 0.04, y1, H - 0.2), "blk_metal", bev=0.04, seg=1)
        for i in range(6):
            z = 4.5 + i * 0.22
            a.rbox(f"RearVent{i}", (-0.9, y1 - 0.02, z), (0.9, y1 + 0.02, z + 0.08), "black")


# ------------------------------------------------------------------ safe (Big Boy Movies office)
TO_NY = (R(90), 0, 0)   # lathe +Z -> -Y


def safe(lib, name="SafeA"):
    hx, y0, y1, H = 1.15, -1.0, 1.15, 3.0          # body half width, front face, back, top
    dz0, dz1, dx = 0.38, 2.78, 0.98                # door bottom, top, half width
    yd = y0 - 0.15                                 # door front face
    with lib.asset(name, CAT, "Box",
                   notes="Heavy steel cash safe 2.3 x 2.3 x 3.0 on a dark plinth. Door 1.96 x 2.4 is separate and "
                         "swings on the +X (right) edge: hinge line x = +1.03, y = -1.07 (Blender, before centring; "
                         "the knuckles on the body mark it). Door parts that move together: SafeA_Door, "
                         "SafeA_DoorChrome (wheel handle + dial ring + knob), SafeA_DoorDial, SafeA_DoorPlate.") as a:
        # plinth and body
        a.rbox("Plinth", (-hx + 0.08, y0 + 0.08, 0.0), (hx - 0.08, y1 - 0.08, 0.2), "black", bev=0.03)
        a.rbox("Body", (-hx, y0, 0.18), (hx, y1, H), "safe_body", bev=0.09, seg=2)
        # door frame: dark gap plate under the proud door, recessed field round it
        a.rbox("DoorGap", (-dx - 0.05, y0 - 0.04, dz0 - 0.05), (dx + 0.05, y0 + 0.02, dz1 + 0.05), "black", bev=0.02)
        a.rbox("Door", (-dx, yd, dz0), (dx, y0 - 0.02, dz1), "safe_body", bev=0.06, seg=2, keep=True)
        # steel frame strips round the door opening, slightly proud of the body face
        fw = 0.09
        for k, (lo, hi) in enumerate((((-dx - 0.05 - fw, dz0 - 0.05 - fw), (-dx - 0.05, dz1 + 0.05 + fw)),
                                      ((dx + 0.05, dz0 - 0.05 - fw), (dx + 0.05 + fw, dz1 + 0.05 + fw)),
                                      ((-dx - 0.05, dz0 - 0.05 - fw), (dx + 0.05, dz0 - 0.05)),
                                      ((-dx - 0.05, dz1 + 0.05), (dx + 0.05, dz1 + 0.05 + fw)))):
            a.rbox(f"Frame{k}", (lo[0], y0 - 0.03, lo[1]), (hi[0], y0 + 0.02, hi[1]), "steel_dk", bev=0.012)
        # barrel hinges on the +X edge: knuckles grip the door edge and the body face
        for i, z in enumerate((dz0 + 0.3, dz1 - 0.75)):
            a.lathe(f"Hinge{i}", [(0, 0), (0.085, 0), (0.085, 0.45), (0.06, 0.48), (0, 0.49)], "steel_dk", seg=12,
                    loc=(dx + 0.05, y0 - 0.07, z))
            a.rbox(f"HingeLeaf{i}", (dx + 0.02, y0 - 0.02, z + 0.04), (dx + 0.12, y0 + 0.01, z + 0.41), "steel_dk",
                   bev=0.01)
        # wheel handle: hub + three spokes with ball knobs (all chrome, one kept mesh)
        chrome = []
        hz = 1.3
        chrome.append(a.lathe("DoorChrome", [(0, 0), (0.15, 0), (0.15, 0.05), (0.12, 0.13), (0.08, 0.17), (0, 0.18)],
                              "chrome", seg=16, loc=(0, yd + 0.01, hz), rot=TO_NY, keep=True))
        for k in range(3):
            ang = R(90 + 120 * k)
            tip = (0.5 * math.cos(ang), yd - 0.14, hz + 0.5 * math.sin(ang))
            chrome.append(a.tube("DoorChromeSpoke", (0, yd - 0.12, hz), tip, 0.05, 0.04, "chrome", seg=8, keep=True))
            chrome.append(a.lathe("DoorChromeKnob", smooth_profile([(0, -0.07), (0.05, -0.06), (0.07, 0.0),
                                                                   (0.05, 0.06), (0, 0.07)], per_seg=2),
                                  "chrome", seg=10, loc=tip, keep=True))
        # combination dial: chrome ring + knob, black numbered face (kept), brass index mark
        dzc = 2.15
        chrome.append(a.lathe("DoorChromeRing", [(0, 0), (0.27, 0), (0.27, 0.035), (0.24, 0.06), (0, 0.06)], "chrome",
                              seg=24, loc=(0, yd + 0.01, dzc), rot=TO_NY, keep=True))
        chrome.append(a.lathe("DoorChromeDialKnob", [(0, 0), (0.09, 0), (0.09, 0.16), (0.07, 0.2), (0, 0.2)],
                              "chrome", seg=12, loc=(0, yd - 0.1, dzc), rot=TO_NY, keep=True))
        a.lathe("DoorDial", [(0, 0), (0.21, 0), (0.21, 0.09), (0.18, 0.12), (0, 0.12)], "black", seg=24,
                loc=(0, yd - 0.01, dzc), rot=TO_NY, keep=True)
        join_parts(a, chrome)
        a.rbox("DoorPlate", (-0.42, yd - 0.025, 2.5), (0.42, yd + 0.01, 2.66), "brass", bev=0.012, keep=True)
        a.rbox("Index", (-0.025, yd - 0.035, dzc + 0.27), (0.025, yd + 0.01, dzc + 0.34), "brass", bev=0.006)
        # bolt-down anchors at the plinth corners
        for i, (x, y) in enumerate(((-0.85, -0.7), (0.85, -0.7), (-0.85, 0.85), (0.85, 0.85))):
            a.lathe(f"Anchor{i}", [(0, 0.15), (0.07, 0.15), (0.07, 0.21), (0.05, 0.23), (0, 0.23)], "steel_dk",
                    seg=8, loc=(x, y, 0))


# ------------------------------------------------------------------ electrical panel (Big Boy Movies back of house)
def electrical_panel(lib, name="ElectricalPanelA"):
    hx, D, H = 1.2, 0.5, 4.5
    dx, dz0, dz1 = 1.02, 0.22, 4.28
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Commercial electrical panel board 2.4 wide x 0.5 deep x 4.5 tall (wall pivot: centre of the "
                         "back face of the whole piece, 3.6 above the enclosure bottom). Three conduits rise 2.1 from "
                         "the top into a 3-wide wireway (top at 7.2 above the enclosure bottom), clamped to a strut "
                         "channel. Mount the enclosure bottom ~1.4 above the floor (wireway top ~8.6). Door "
                         "(ElectricalPanelA_Door + _DoorLatch + _DoorLabel + _DoorLabelText + _DoorCard) is separate and hinges on "
                         "the -X edge: hinge line x = -1.04, y = -0.53 (back face at y = 0).") as a:
        # enclosure tub and front trim (dead front frame)
        a.rbox("Tub", (-hx + 0.03, -D + 0.08, 0.03), (hx - 0.03, 0.0, H - 0.03), "panel_grey", bev=0.03)
        a.rbox("Trim", (-hx, -D, 0.0), (hx, -D + 0.1, H), "panel_grey", bev=0.04, seg=2)
        a.rbox("DoorGap", (-dx - 0.04, -D - 0.015, dz0 - 0.04), (dx + 0.04, -D + 0.02, dz1 + 0.04), "black", bev=0.01)
        a.rbox("Door", (-dx, -D - 0.05, dz0), (dx, -D - 0.005, dz1), "panel_grey", bev=0.025, seg=1, keep=True)
        # continuous piano hinge on the -X edge (static)
        a.tube("Hinge", (-dx - 0.02, -D - 0.03, dz0 + 0.05), (-dx - 0.02, -D - 0.03, dz1 - 0.05), 0.03, 0.03,
               "steel", seg=8)
        # flush latch handle on the +X side (moves with the door)
        latch = [a.rbox("DoorLatch", (dx - 0.3, -D - 0.075, 2.0), (dx - 0.12, -D - 0.04, 2.55), "chrome", bev=0.015,
                        keep=True),
                 a.rbox("DoorLatchLever", (dx - 0.26, -D - 0.13, 2.12), (dx - 0.16, -D - 0.06, 2.42), "chrome",
                        bev=0.025, keep=True),
                 a.lathe("DoorLatchLock", [(0, 0), (0.045, 0), (0.045, 0.03), (0, 0.035)], "chrome", seg=10,
                         loc=(dx - 0.21, -D - 0.07, 2.5), rot=TO_NY, keep=True)]
        join_parts(a, latch)
        # warning label (yellow plate, black header band with white text bars) and a directory card holder
        a.rbox("DoorLabel", (-0.55, -D - 0.065, 3.35), (0.55, -D - 0.04, 3.95), "warn_yel", bev=0.01, keep=True)
        text = [a.rbox("DoorLabelText", (-0.52, -D - 0.075, 3.75), (0.52, -D - 0.055, 3.92), "black", bev=0.0,
                       keep=True)]
        for i, (x0, x1) in enumerate(((-0.42, 0.42), (-0.45, 0.3), (-0.45, 0.38))):
            z = 3.6 - i * 0.1
            text.append(a.rbox(f"DoorLabelLine{i}", (x0, -D - 0.075, z), (x1, -D - 0.055, z + 0.045), "black",
                               bev=0.0, keep=True))
        join_parts(a, text)
        a.rbox("DoorCard", (-0.6, -D - 0.06, 1.0), (0.2, -D - 0.035, 2.2), "paper", bev=0.01, keep=True)
        # knockouts on the sides, bottom
        for s in (-1, 1):
            for i, z in enumerate((0.8, 3.7)):
                a.lathe(f"Knockout{s}{i}", [(0, 0), (0.12, 0), (0.12, 0.012), (0, 0.015)], "steel_dk", seg=12,
                        loc=(s * (hx - 0.04), -0.25, z), rot=(0, s * R(90), 0))
        # conduits up into the wireway: connectors at the box top, mid coupling, strut with clamps
        WZ0, WZ1 = 6.6, 7.2
        for i, x in enumerate((-0.6, 0.0, 0.6)):
            a.lathe(f"Connector{i}", [(0, 0), (0.16, 0), (0.16, 0.06), (0.13, 0.08), (0.13, 0.2), (0, 0.2)], "steel",
                    seg=12, loc=(x, -0.22, H - 0.06))
            a.tube(f"Conduit{i}", (x, -0.22, H + 0.1), (x, -0.22, WZ0 + 0.05), 0.1, 0.1, "steel", seg=12)
            a.tube(f"Coupling{i}", (x, -0.22, 5.0), (x, -0.22, 5.18), 0.125, 0.125, "steel", seg=12)
            a.rbox(f"Clamp{i}", (x - 0.13, -0.35, 5.72), (x + 0.13, -0.1, 5.84), "steel_dk", bev=0.02)
        a.rbox("Strut", (-1.0, -0.12, 5.6), (1.0, 0.0, 5.96), "steel_dk", bev=0.02)
        a.rbox("Wireway", (-1.6, -0.45, WZ0), (1.6, 0.0, WZ1), "panel_grey", bev=0.03)
        a.rbox("WirewayCover", (-1.55, -0.48, WZ0 + 0.04), (1.55, -0.44, WZ1 - 0.04), "panel_grey", bev=0.015)
        for i, x in enumerate((-1.2, 0.0, 1.2)):
            a.lathe(f"Screw{i}", [(0, 0), (0.04, 0), (0.035, 0.02), (0, 0.025)], "steel", seg=8,
                    loc=(x, -0.475, (WZ0 + WZ1) / 2), rot=TO_NY)


if __name__ == "__main__":
    lib = Library("gen_office_appliances")
    copier(lib)
    shredder(lib)
    microwave(lib)
    water_cooler(lib)
    coffee_machine(lib)
    server_rack(lib)
    safe(lib)
    electrical_panel(lib)
    lib.finish()
