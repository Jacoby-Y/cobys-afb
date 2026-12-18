"""A1 kitchen appliances: fridge, range, range hood, dishwasher, drop-in kitchen sink (ASSET_LIB.md 4.2).

Brief (style A, clean realistic; look reference: style_test row A fridge)
- Seen from walking distance in a kitchen, close-up when the player wipes them. Stainless steel bodies,
  chrome bar handles on posts, dark enamel / glass accents.
- Sizes match the Suburban House kitchen (reference/suburban-house/HouseFurniture.py build_kitchen) (countertop 3.6, counter underside 3.2).
  * FridgeA      3.0 W x ~3.0 D (with handles) x 7.1 H. French doors over a freezer drawer.
                 Silhouette: tall steel slab split into two doors and a drawer, two long vertical bars.
  * RangeA       3.0 W x ~2.9 D x 4.35 H, cooktop at 3.6 (flush with the countertops), backguard above.
                 Silhouette: low box with a backguard, cast-iron grates on top, glass oven window.
  * RangeHoodA   3.0 W x 1.7 D x 2.7 H, wall-mounted chimney hood (pivot: back centre, see notes).
                 Silhouette: wide flat rim, sloped canopy narrowing into a chimney box against the wall.
  * DishwasherA  2.4 W x ~2.75 D x 3.2 H, slides under a counter whose underside is at 3.2.
                 Silhouette: plain steel door with a bar handle and a dark control strip.
  * KitchenSinkA 2.6 x 1.8 rim, double basin (60/40), drops into a sink-base countertop opening of about
                 2.34 x 1.3. Rim underside is 0.75 above the pivot (basin bottom): pivot = 3.6 - 0.75 above floor.
- Cleaning surfaces (separate <Asset>_Clean<Part> meshes): the old house cleans no appliance surface yet, so these
  are the obvious wipe targets: fridge doors + drawer, oven window, cooktop, dishwasher door, hood grease filter,
  sink basin. Everything else is merged per swatch.
- Joins: handles go through posts into the doors, doors embed into the dark seam panel, grates stand on the
  cooktop, chimney goes into the canopy, faucet base sinks into the sink deck.
- Budget: <= 4000 tris each.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402

# Apt 3F (cheap prewar NYC walk-up) local swatches: aged white enamel + fridge-door decor
PALETTE.update({
    "ka3f_enamel": ("ECE7DA", 0.3, 0.0, "SmoothPlastic", 0),     # old white enamel, slightly yellowed
    "ka3f_mag_red": ("C23B32", 0.45, 0.0, "SmoothPlastic", 0),   # magnets, hot tap index
    "ka3f_mag_yel": ("E6B43A", 0.45, 0.0, "SmoothPlastic", 0),
    "ka3f_mag_blu": ("2E62B0", 0.45, 0.0, "SmoothPlastic", 0),   # magnets, cold tap index
    "ka3f_mag_grn": ("3F8A4C", 0.45, 0.0, "SmoothPlastic", 0),
    "ka3f_ink": ("3A4660", 0.8, 0.0, "SmoothPlastic", 0),        # handwriting lines on the fridge note
})
REFLECTANCE["ka3f_enamel"] = 0.03

FRONT_ROT = (R(90), 0, 0)  # lathe local +Z -> -Y (points out of the front)
COUNTER_TOP = 3.6     # countertop surface above the floor (Suburban House build_kitchen zc)
COUNTER_UNDER = 3.2   # cabinet top / counter underside (zt)


# ------------------------------------------------------------------ helpers
def rrect(w, d, r, segs, cx=0.0, cy=0.0):
    """Rounded rectangle outline (CCW), 4 * (segs + 1) points, centred on (cx, cy)."""
    r = max(0.004, min(r, 0.49 * w, 0.49 * d))
    pts = []
    for qx, qy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180),
                       (w / 2 - r, -d / 2 + r, 270)):
        for k in range(segs + 1):
            ang = R(a0 + 90 * k / segs)
            pts.append((cx + qx + r * math.cos(ang), cy + qy + r * math.sin(ang)))
    return pts


def hull(a, role, pts, swatch, bev=0.03, seg=2):
    """Convex hull of pts with chamfered edges (sloped canopies)."""
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.dissolve_limit(bm, angle_limit=R(1), verts=bm.verts[:], edges=bm.edges[:])
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.3]
    bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=seg, profile=0.5, affect="EDGES",
                    clamp_overlap=True)
    return a._finish(role, bm, swatch)


def knob(a, role, x, y, z, r=0.11, depth=0.13, swatch="black"):
    """Front control knob: a skirted, grippy cylinder pointing out of the front (-Y)."""
    prof = [(0, 0), (r * 1.25, 0), (r * 1.25, 0.03), (r, 0.045), (r * 0.95, depth - 0.02), (r * 0.8, depth),
            (0, depth)]
    a.lathe(role, prof, swatch, seg=12, loc=(x, y, z), rot=FRONT_ROT)
    # indicator line on the knob face
    a.rbox(role + "Mark", (x - 0.012, y - depth - 0.012, z + 0.02), (x + 0.012, y - depth + 0.01, z + r * 0.8),
           "chrome")


def bar_handle(a, role, x0, x1, z, y_face, out=0.26, r=0.05, posts=None, vertical=False, swatch="chrome"):
    """Round bar handle on two posts: the posts go into the face at y_face, the bar sits 'out' in front."""
    yb = y_face - out
    if vertical:
        a.tube(role, (x0, yb, z[0]), (x0, yb, z[1]), r, r, swatch, seg=14, cap_round=1.0)
        for i, pz in enumerate(posts):
            a.tube(f"{role}Post{i}", (x0, y_face + 0.03, pz), (x0, yb - 0.01, pz), r * 0.75, r * 0.75, swatch, seg=10)
    else:
        a.tube(role, (x0, yb, z), (x1, yb, z), r, r, swatch, seg=14, cap_round=1.0)
        for i, px in enumerate(posts):
            a.tube(f"{role}Post{i}", (px, y_face + 0.03, z), (px, yb - 0.01, z), r * 0.75, r * 0.75, swatch, seg=10)


# ------------------------------------------------------------------ fridge
def fridge(lib, name, w=3.0, d=2.5, h=7.1, split=2.8):
    hx = w / 2
    yf = -d / 2  # cabinet front face
    with lib.asset(name, category="Kitchen", collision="Box",
                   notes="French-door fridge. CleanDoorL/R + CleanDrawer are the wipe surfaces (could animate later).") as a:
        a.rbox("Body", (-hx, yf, 0.3), (hx, d / 2, h - 0.05), "steel", bev=0.06, seg=2)
        a.rbox("Kick", (-hx + 0.1, yf + 0.12, 0.0), (hx - 0.1, d / 2 - 0.1, 0.36), "black", bev=0.03)
        for i in range(7):  # toe-kick grille slots
            x = -1.05 + i * 0.35
            a.rbox(f"Grille{i}", (x - 0.1, yf + 0.08, 0.1), (x + 0.1, yf + 0.14, 0.24), "panel_dk", bev=0.012)
        # dark panel behind the door seams so the gaps read as shadow
        a.rbox("Seam", (-hx + 0.08, yf - 0.03, 0.4), (hx - 0.08, yf + 0.03, h - 0.12), "panel_dk")
        yd = yf - 0.22  # door front face
        a.rbox("CleanDoorL", (-hx + 0.02, yd, split + 0.05), (-0.035, yf - 0.01, h - 0.08), "steel", bev=0.06, seg=3)
        a.rbox("CleanDoorR", (0.035, yd, split + 0.05), (hx - 0.02, yf - 0.01, h - 0.08), "steel", bev=0.06, seg=3)
        a.rbox("CleanDrawer", (-hx + 0.02, yd, 0.42), (hx - 0.02, yf - 0.01, split - 0.03), "steel", bev=0.06, seg=3)
        # long vertical bar handles on the inner edges, horizontal bar on the drawer
        for s in (-1, 1):
            bar_handle(a, f"Handle{'L' if s < 0 else 'R'}", 0.24 * s, 0, (split + 0.75, h - 0.6), yd, out=0.27,
                       r=0.055, posts=(split + 0.9, h - 0.75), vertical=True)
        bar_handle(a, "HandleDrawer", -1.1, 1.1, split - 0.3, yd, out=0.27, r=0.055, posts=(-0.95, 0.95))
        # water + ice dispenser on the left door: dark recess, lever, display
        a.rbox("Dispenser", (-1.28, yd - 0.03, 4.0), (-0.52, yd + 0.05, 5.35), "panel_dk", bev=0.05, seg=2)
        a.rbox("DispLever", (-1.0, yd - 0.12, 4.45), (-0.8, yd - 0.01, 4.95), "chrome", bev=0.03, seg=2)
        a.rbox("DispTray", (-1.2, yd - 0.1, 4.05), (-0.6, yd - 0.01, 4.14), "plastic_g", bev=0.02)
        a.rbox("Display", (-1.16, yd - 0.05, 5.55), (-0.64, yd + 0.02, 5.82), "display", bev=0.02)
        # hinge caps on top of the doors (go into the door tops)
        for x in (-hx + 0.16, hx - 0.16):
            a.rbox(f"Hinge{'L' if x < 0 else 'R'}", (x - 0.13, yd + 0.03, h - 0.12), (x + 0.13, yf + 0.06, h + 0.06),
                   "black", bev=0.03, seg=2)
        # back: condenser panel with vent slots (seen when the fridge is pulled out)
        a.rbox("BackPanel", (-1.25, d / 2 - 0.04, 0.5), (1.25, d / 2 + 0.07, 2.2), "panel_dk", bev=0.03)
        for i in range(5):
            z = 0.75 + i * 0.3
            a.rbox(f"Vent{i}", (-1.0, d / 2 + 0.03, z), (1.0, d / 2 + 0.11, z + 0.12), "black", bev=0.02)


# ------------------------------------------------------------------ range
def stove_range(lib, name, w=3.0, d=2.45, top=COUNTER_TOP, back_h=COUNTER_TOP + 0.75):
    hx = w / 2
    yf = -d / 2 + 0.12  # body front face (doors sit proud of it)
    yb = d / 2 + 0.12
    with lib.asset(name, category="Kitchen", collision="Box",
                   notes="Gas range. CleanCooktop (enamel top) and CleanOvenGlass (oven window) are wipe surfaces.") as a:
        a.rbox("Body", (-hx, yf, 0.3), (hx, yb, top - 0.08), "steel", bev=0.05, seg=2)
        a.rbox("Kick", (-hx + 0.08, yf + 0.14, 0.0), (hx - 0.08, yb - 0.1, 0.36), "black", bev=0.03)
        # storage drawer
        a.rbox("Drawer", (-hx + 0.05, yf - 0.13, 0.4), (hx - 0.05, yf + 0.02, 1.05), "steel", bev=0.045, seg=2)
        bar_handle(a, "DrawerPull", -0.6, 0.6, 0.88, yf - 0.13, out=0.13, r=0.035, posts=(-0.5, 0.5))
        # oven door with a framed glass window
        yd = yf - 0.17
        a.rbox("OvenDoor", (-hx + 0.05, yd, 1.12), (hx - 0.05, yf + 0.02, top - 0.6), "steel", bev=0.055, seg=2)
        a.rbox("WindowFrame", (-1.18, yd - 0.02, 1.32), (1.18, yd + 0.04, top - 0.98), "panel_dk", bev=0.04, seg=2)
        a.rbox("CleanOvenGlass", (-1.0, yd - 0.04, 1.44), (1.0, yd + 0.02, top - 1.1), "screen", bev=0.03, seg=2)
        bar_handle(a, "OvenHandle", -1.2, 1.2, top - 0.8, yd, out=0.26, r=0.055, posts=(-1.05, 1.05))
        # control panel with knobs and a small display
        a.rbox("Controls", (-hx + 0.03, yf - 0.1, top - 0.54), (hx - 0.03, yf + 0.05, top - 0.06), "panel_dk", bev=0.04,
               seg=2)
        for i, x in enumerate((-1.18, -0.82, 0.82, 1.18)):
            knob(a, f"Knob{i}", x, yf - 0.09, top - 0.3)
        a.rbox("Display", (-0.36, yf - 0.13, top - 0.39), (0.36, yf - 0.08, top - 0.21), "display", bev=0.02)
        for i, x in enumerate((-0.52, 0.52)):  # oven buttons either side of the display
            a.rbox(f"Button{i}", (x - 0.07, yf - 0.14, top - 0.36), (x + 0.07, yf - 0.08, top - 0.24), "chrome", bev=0.02)
        # enamel cooktop (wipe surface) and the backguard
        a.rbox("CleanCooktop", (-hx, yf - 0.1, top - 0.12), (hx, yb - 0.3, top), "black", bev=0.035, seg=2)
        a.rbox("Backguard", (-hx, yb - 0.36, top - 0.12), (hx, yb, back_h), "steel", bev=0.05, seg=2)
        a.rbox("BackTrim", (-hx + 0.15, yb - 0.4, back_h - 0.26), (hx - 0.15, yb - 0.32, back_h - 0.12), "panel_dk",
               bev=0.02)
        # four gas burners: steel spreader ring + black cap
        y0, y1 = yf - 0.1, yb - 0.3
        yc = (y0 + y1) / 2
        burners = ((-0.72, yc - 0.5, 0.33), (0.72, yc - 0.5, 0.27), (-0.72, yc + 0.5, 0.27), (0.72, yc + 0.5, 0.33))
        for i, (x, y, r) in enumerate(burners):
            a.lathe(f"Burner{i}", [(0, top - 0.02), (r, top - 0.02), (r, top + 0.03), (r * 0.85, top + 0.07),
                                   (0, top + 0.07)], "steel_dk", seg=14, loc=(x, y, 0))
            a.lathe(f"BurnerCap{i}", [(0, top + 0.05), (r * 0.7, top + 0.05), (r * 0.68, top + 0.1),
                                      (r * 0.45, top + 0.125), (0, top + 0.13)], "blk_metal", seg=14, loc=(x, y, 0))
        # two cast-iron grates standing on the cooktop: frame + fingers reaching toward each burner
        gz0, gz1 = top - 0.01, top + 0.2
        gzf = top + 0.1  # low outer frame; the fingers rise above it to carry the pans
        t = 0.07
        for gi, gx in enumerate((-hx / 2, hx / 2)):
            x0, x1 = gx - hx / 2 + 0.06, gx + hx / 2 - 0.06
            ya, yb2 = y0 + 0.06, y1 - 0.02
            a.rbox(f"Grate{gi}F", (x0, ya, gz0), (x1, ya + t, gzf), "blk_metal", bev=0.02)
            a.rbox(f"Grate{gi}B", (x0, yb2 - t, gz0), (x1, yb2, gzf), "blk_metal", bev=0.02)
            a.rbox(f"Grate{gi}L", (x0, ya, gz0), (x0 + t, yb2, gzf), "blk_metal", bev=0.02)
            a.rbox(f"Grate{gi}R", (x1 - t, ya, gz0), (x1, yb2, gzf), "blk_metal", bev=0.02)
            a.rbox(f"Grate{gi}M", (x0, yc - t / 2, gz0), (x1, yc + t / 2, gzf), "blk_metal", bev=0.02)
            for (bx, by, r) in burners:
                if abs(bx - gx) > 0.2:
                    continue
                ri = r + 0.04  # fingers stop just outside the burner cap
                a.rbox(f"Grate{gi}Fx{by:.1f}a", (x0, by - t / 2, gz0 + 0.05), (bx - ri, by + t / 2, gz1),
                       "blk_metal", bev=0.02)
                a.rbox(f"Grate{gi}Fx{by:.1f}b", (bx + ri, by - t / 2, gz0 + 0.05), (x1, by + t / 2, gz1),
                       "blk_metal", bev=0.02)
                yo0, yo1 = (ya, yc) if by < yc else (yc, yb2)
                a.rbox(f"Grate{gi}Fy{by:.1f}a", (bx - t / 2, yo0, gz0 + 0.05), (bx + t / 2, by - ri, gz1),
                       "blk_metal", bev=0.02)
                a.rbox(f"Grate{gi}Fy{by:.1f}b", (bx - t / 2, by + ri, gz0 + 0.05), (bx + t / 2, yo1, gz1),
                       "blk_metal", bev=0.02)


# ------------------------------------------------------------------ range hood
def range_hood(lib, name, w=3.0, d=1.7, rim=0.28, canopy_top=0.95, chim_w=1.0, chim_d=0.75, h=2.7):
    hx, hy = w / 2, d / 2
    with lib.asset(name, category="Kitchen", collision="Box", pivot="wall",
                   notes=("Wall-mounted chimney hood, pivot at the back centre: put the pivot on the wall. "
                          "Chimney top can be extended to the ceiling. CleanFilter = underside grease filter.")) as a:
        a.rbox("Rim", (-hx, -hy, 0.0), (hx, hy, rim), "steel", bev=0.045, seg=2)
        cy0 = hy - chim_d - 0.06  # canopy top front edge (a little in front of the chimney)
        pts = []
        for x in (-hx + 0.02, hx - 0.02):
            for y in (-hy + 0.02, hy):
                pts.append((x, y, rim - 0.03))
        for x in (-chim_w / 2 - 0.04, chim_w / 2 + 0.04):
            for y in (cy0, hy):
                pts.append((x, y, canopy_top))
        hull(a, "Canopy", pts, "steel", bev=0.035, seg=2)
        a.rbox("Collar", (-chim_w / 2 - 0.05, cy0 - 0.02, canopy_top - 0.06), (chim_w / 2 + 0.05, hy, canopy_top + 0.06),
               "steel_dk", bev=0.02)
        a.rbox("Chimney", (-chim_w / 2, hy - chim_d, canopy_top - 0.05), (chim_w / 2, hy, h), "steel", bev=0.035, seg=2)
        # control strip with push buttons on the rim front
        a.rbox("Controls", (-0.55, -hy - 0.02, 0.07), (0.55, -hy + 0.03, 0.21), "panel_dk", bev=0.02)
        for i in range(4):
            x = -0.39 + i * 0.26
            a.rbox(f"Button{i}", (x - 0.06, -hy - 0.05, 0.1), (x + 0.06, -hy + 0.0, 0.18), "chrome", bev=0.02)
        # underside: grease filter (wipe surface) and two light lenses
        a.rbox("CleanFilter", (-hx + 0.25, -hy + 0.3, -0.03), (hx - 0.25, hy - 0.2, 0.04), "steel_dk", bev=0.03,
               seg=2)
        for i in range(5):  # filter louvres
            x = -1.0 + i * 0.5
            a.rbox(f"Louvre{i}", (x - 0.03, -hy + 0.36, -0.05), (x + 0.03, hy - 0.26, -0.01), "steel", bev=0.012)
        for x in (-hx + 0.13, hx - 0.13):
            a.lathe(f"Lamp{'L' if x < 0 else 'R'}", [(0, -0.02), (0.09, -0.02), (0.1, 0.0), (0.1, 0.03), (0, 0.03)],
                    "bulb", seg=14, loc=(x, -hy + 0.17, 0))


# ------------------------------------------------------------------ dishwasher
def dishwasher(lib, name, w=2.4, d=2.3, h=COUNTER_UNDER):
    hx = w / 2
    yf = -d / 2
    with lib.asset(name, category="Kitchen", collision="Box",
                   notes=f"Under-counter dishwasher, {h} tall: slides under a counter with its underside at {h}. "
                         "CleanDoor is the wipe surface.") as a:
        a.rbox("Tub", (-hx + 0.02, yf, 0.3), (hx - 0.02, d / 2, h), "steel_dk", bev=0.04, seg=2)
        a.rbox("Kick", (-hx + 0.08, yf + 0.15, 0.0), (hx - 0.08, d / 2 - 0.1, 0.36), "black", bev=0.03)
        a.rbox("Seam", (-hx + 0.06, yf - 0.03, 0.4), (hx - 0.06, yf + 0.03, h - 0.04), "panel_dk")
        yd = yf - 0.17
        # full-height steel door; slim dark control band across its top (pocket handle look)
        a.rbox("CleanDoor", (-hx, yd, 0.42), (hx, yf - 0.01, h - 0.2), "steel", bev=0.055, seg=3)
        a.rbox("Controls", (-hx + 0.01, yd + 0.03, h - 0.24), (hx - 0.01, yf + 0.02, h), "panel_dk",
               bev=0.03, seg=2)
        a.rbox("Display", (0.45, yd, h - 0.17), (0.85, yd + 0.05, h - 0.08), "display", bev=0.015)
        for i in range(4):
            x = -0.9 + i * 0.26
            a.rbox(f"Button{i}", (x - 0.06, yd - 0.01, h - 0.16), (x + 0.06, yd + 0.05, h - 0.09), "chrome",
                   bev=0.015)
        bar_handle(a, "Handle", -0.85, 0.85, h - 0.5, yd, out=0.24, r=0.05, posts=(-0.7, 0.7))
        # brand badge low on the door
        a.rbox("Badge", (-0.22, yd - 0.015, 0.62), (0.22, yd + 0.02, 0.7), "chrome", bev=0.015)


# ------------------------------------------------------------------ sink
def sink_shell(a, role, w, d, depth, flange, open_w, open_d, open_cy, wall=0.05, split=0.58, swatch="steel"):
    """Drop-in sink: flange on the counter (rim underside at z = depth), one opening, basin down to z = 0.
    Closed shell; a divider is added separately for the double basin."""
    bm = bmesh.new()
    S = 4
    loops = []

    def loop(ww, dd, r, z, cy=0.0):
        loops.append([bm.verts.new((x, y, z)) for x, y in rrect(ww, dd, r, S, 0.0, cy)])

    bw, bd = open_w - 0.08, open_d - 0.08  # basin floor (walls taper in a little)
    # outside: under the basin, up the outer wall, under the flange, round the flange edge
    loop(bw - 0.1, bd - 0.1, 0.12, 0.0, open_cy)
    loop(bw + 2 * wall, bd + 2 * wall, 0.17, 0.02, open_cy)
    loop(open_w + 2 * wall, open_d + 2 * wall, 0.2, depth, open_cy)
    loop(w - 0.04, d - 0.04, 0.22, depth)
    loop(w, d, 0.24, depth + 0.02)
    loop(w - 0.03, d - 0.03, 0.23, depth + flange)
    loop(w - 0.12, d - 0.12, 0.2, depth + flange + 0.015)
    # inside: rolled lip into the opening, down the wall, onto the floor
    loop(open_w + 0.06, open_d + 0.06, 0.2, depth + flange + 0.01, open_cy)
    loop(open_w, open_d, 0.18, depth + flange - 0.03, open_cy)
    loop(bw, bd, 0.15, wall + 0.04, open_cy)
    loop(bw - 0.1, bd - 0.1, 0.12, wall, open_cy)
    for l1, l2 in zip(loops, loops[1:]):
        n = len(l1)
        for k in range(n):
            bm.faces.new((l1[k], l1[(k + 1) % n], l2[(k + 1) % n], l2[k]))
    bm.faces.new(loops[0][::-1])
    bm.faces.new(loops[-1])
    return a._finish(role, bm, swatch)


def kitchen_sink(lib, name, w=2.6, d=1.8, depth=0.75):
    flange = 0.06
    ow, od, ocy = 2.24, 1.2, -0.13  # opening: centred left-right, pushed to the front for the faucet deck
    deck = depth + flange
    with lib.asset(name, category="Kitchen", collision="Box",
                   notes=(f"Drop-in double sink, rim {w} x {d}. Rim underside {depth} above the pivot (basin bottom): "
                          f"pivot = {COUNTER_TOP} - {depth} = {COUNTER_TOP - depth:.2f} above the floor (countertop "
                          f"surface {COUNTER_TOP}). Countertop cut-out about "
                          f"{ow + 0.1:.2f} x {od + 0.1:.2f}, centred {ocy:+.2f} in depth. CleanBasin = whole steel sink.")) as a:
        sink_shell(a, "CleanBasin", w, d, depth, flange, ow, od, ocy)
        # divider: 60/40 split, top a little below the rim
        dx = -ow / 2 + ow * 0.58
        a.rbox("Divider", (dx - 0.035, ocy - od / 2 - 0.01, 0.03), (dx + 0.035, ocy + od / 2 + 0.01, deck - 0.12),
               "steel", bev=0.03, seg=2)
        # drains: chrome ring + dark strainer in each basin
        for i, cx in enumerate(((-ow / 2 + dx) / 2 - 0.05, (dx + ow / 2) / 2 + 0.03)):
            a.lathe(f"Drain{i}", [(0, 0.03), (0.15, 0.03), (0.15, 0.065), (0.12, 0.07), (0, 0.06)], "chrome", seg=20,
                    loc=(cx, ocy + 0.1, 0))
            a.lathe(f"Strainer{i}", [(0, 0.06), (0.11, 0.06), (0.11, 0.072), (0, 0.072)], "steel_dk", seg=16,
                    loc=(cx, ocy + 0.1, 0))
        # gooseneck faucet on the back deck behind the big basin (spout lands over its middle),
        # lever on the right, soap pump on the far right behind the small basin
        fy = ocy + od / 2 + (d / 2 - (ocy + od / 2)) / 2 + 0.02
        fx = (-ow / 2 + dx) / 2  # big basin centre
        a.lathe("FaucetBase", [(0, deck - 0.01), (0.13, deck - 0.01), (0.13, deck + 0.03), (0.09, deck + 0.08),
                               (0.07, deck + 0.12), (0, deck + 0.12)], "chrome", seg=20, loc=(fx, fy, 0))
        top = deck + 1.05
        a.tube("FaucetRiser", (fx, fy, deck + 0.1), (fx, fy, top - 0.25), 0.065, 0.055, "chrome", seg=16)
        a.sweep("FaucetNeck", [(fx, fy, top - 0.3), (fx, fy, top - 0.05), (fx, fy - 0.25, top + 0.05),
                               (fx, fy - 0.5, top - 0.1), (fx, fy - 0.56, top - 0.38)], 0.05, "chrome", res=8)
        a.tube("FaucetSpout", (fx, fy - 0.56, top - 0.36), (fx, fy - 0.56, top - 0.5), 0.062, 0.062, "chrome",
               seg=16, cap_round=0.3)
        a.tube("FaucetLever", (fx + 0.05, fy, deck + 0.55), (fx + 0.3, fy + 0.04, deck + 0.68), 0.035, 0.025,
               "chrome", seg=10, cap_round=1.0)
        px = 0.75
        a.lathe("SoapPump", [(0, deck - 0.01), (0.09, deck - 0.01), (0.09, deck + 0.04), (0.04, deck + 0.07),
                             (0.035, deck + 0.22), (0, deck + 0.22)], "chrome", seg=14, loc=(px, fy, 0))
        a.tube("SoapNozzle", (px, fy, deck + 0.2), (px, fy - 0.15, deck + 0.18), 0.025, 0.02, "chrome", seg=8)


# ------------------------------------------------------------------ Apt 3F (1.5 studs/ft) apartment pieces
APT_COUNTER_TOP = 4.5  # Apt 3F laminate counter top (36" at 1.5 studs/ft)


def join_parts(a, obs):
    """Join kept parts of one swatch into the first (one mesh for a moving piece made of several shapes)."""
    obs = [o for o in obs if o is not None]
    if len(obs) < 2:
        return obs[0]
    gone = {id(o) for o in obs[1:]}
    a.parts = [p for p in a.parts if id(p) not in gone]
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs):
        bpy.ops.object.join()
    return obs[0]


def d_handle(a, role, x, y_face, z0, z1, out=0.2, r=0.055, vertical=True, keep=True):
    """Old-style rounded pull: one rod that leaves the face, runs parallel to it and curves back in."""
    c = 0.16  # how far the curved ends travel along the bar
    if vertical:
        pts = [(x, y_face + 0.03, z0), (x, y_face - out * 0.8, z0 + c * 0.6), (x, y_face - out, z0 + c * 1.6),
               (x, y_face - out, z1 - c * 1.6), (x, y_face - out * 0.8, z1 - c * 0.6), (x, y_face + 0.03, z1)]
    else:
        pts = [(z0, y_face + 0.03, x), (z0 + c * 0.6, y_face - out * 0.8, x), (z0 + c * 1.6, y_face - out, x),
               (z1 - c * 1.6, y_face - out, x), (z1 - c * 0.6, y_face - out * 0.8, x), (z1, y_face + 0.03, x)]
    return a.sweep(role, pts, r, "chrome", res=4, keep=keep)


def disc_magnet(a, role, x, y_face, z, r, swatch):
    prof = [(0, 0), (r, 0), (r, 0.03), (r * 0.85, 0.055), (0, 0.06)]
    return a.lathe(role, prof, swatch, seg=12, loc=(x, y_face + 0.006, z), rot=FRONT_ROT, keep=True)


def apt_knob(a, role, x, y, z, r=0.1, depth=0.13):
    """Bakelite range knob: black skirted grip with a chrome index line."""
    prof = [(0, 0), (r * 1.3, 0), (r * 1.3, 0.025), (r, 0.045), (r * 0.92, depth - 0.02), (r * 0.75, depth),
            (0, depth)]
    a.lathe(role, prof, "black", seg=14, loc=(x, y, z), rot=FRONT_ROT)
    a.rbox(role + "Mark", (x - 0.012, y - depth - 0.012, z + 0.015), (x + 0.012, y - depth + 0.01, z + r * 0.8),
           "chrome")


def fridge_top_freezer(lib, name, w=3.0, h=8.25):
    """24" apartment fridge, top freezer, white enamel, 1.5 studs/ft."""
    hx = w / 2
    yb = 1.68             # back of the cabinet
    yf = -1.39            # cabinet front face (doors sit proud of it)
    yd = yf - 0.25        # door front face
    zs0, zs1 = 5.53, 5.61  # gap between fresh-food door (below) and freezer door (above)
    zb, zt = 0.47, h - 0.07  # door bottom / top
    E = "ka3f_enamel"
    with lib.asset(name, category="Kitchen", collision="Box",
                   notes=("1.5 studs/ft (Apt 3F). 24-inch top-freezer apartment fridge, white enamel. Doors hinge on "
                          f"the RIGHT edge (x = +{hx - 0.02:.2f}, y = {yd:.2f} before centring, see the chrome hinges), "
                          "handles on the left. Freezer door = _CleanFreezerDoor + _FreezerHandle + _Badge. Fresh-food door = "
                          "_CleanFreshDoor + _FreshHandle + _FreshNote + _FreshNoteInk + _FreshMagnetRed/Yel/Blu/Grn "
                          "(magnets and the note ride on the door). Clean* doors are the wipe surfaces.")) as a:
        a.rbox("Body", (-hx, yf, 0.4), (hx, yb, h), E, bev=0.2, seg=3)
        # toe kick: dark recess with an enamel louvre grille across the front
        a.rbox("Kick", (-hx + 0.1, yf + 0.06, 0.0), (hx - 0.1, yb - 0.12, 0.45), "black", bev=0.03)
        # enamel grille plate with a row of fine dark slots (slots sit a hair proud so they never z-fight)
        a.rbox("Grille", (-1.36, yf - 0.05, 0.05), (1.36, yf + 0.1, 0.44), E, bev=0.03, seg=2)
        for i in range(22):
            x = -1.155 + i * 0.11
            a.rbox(f"Slot{i}", (x - 0.025, yf - 0.056, 0.12), (x + 0.025, yf - 0.04, 0.37), "panel_dk")
        for i, x in enumerate((-hx + 0.2, hx - 0.2)):  # levelling feet under the front corners
            a.lathe(f"Foot{i}", [(0, 0), (0.07, 0), (0.07, 0.03), (0.04, 0.05), (0.04, 0.5), (0, 0.5)], "black",
                    seg=8, loc=(x, yf + 0.18, 0))
        # dark plate behind the doors so the seams read as shadow
        a.rbox("Seam", (-hx + 0.1, yf - 0.03, zb + 0.03), (hx - 0.1, yf + 0.03, zt - 0.03), "panel_dk")
        # doors: rounded old-style slabs
        a.rbox("CleanFreshDoor", (-hx + 0.02, yd, zb), (hx - 0.02, yf - 0.01, zs0), E, bev=0.11, seg=3)
        a.rbox("CleanFreezerDoor", (-hx + 0.02, yd, zs1), (hx - 0.02, yf - 0.01, zt), E, bev=0.11, seg=3)
        hxh = -hx + 0.3
        d_handle(a, "FreezerHandle", hxh, yd, zs1 + 0.22, zs1 + 1.25, out=0.17)
        d_handle(a, "FreshHandle", hxh, yd, zs0 - 1.55, zs0 - 0.22, out=0.17)
        # chrome name badge on the freezer door
        a.rbox("Badge", (0.55, yd - 0.015, zt - 0.42), (1.15, yd + 0.02, zt - 0.3), "chrome", bev=0.015, keep=True)
        # hinges on the right edge: top cap, middle between doors, bottom
        hxg = hx - 0.22
        a.rbox("HingeTop", (hxg - 0.14, yd + 0.04, zt - 0.06), (hxg + 0.14, yf + 0.08, h + 0.05), "chrome",
               bev=0.03, seg=2)
        a.rbox("HingeMid", (hxg - 0.12, yd + 0.04, zs0 - 0.02), (hxg + 0.12, yf + 0.05, zs1 + 0.02), "chrome",
               bev=0.02)
        a.rbox("HingeBot", (hxg - 0.14, yd + 0.04, zb - 0.07), (hxg + 0.14, yf + 0.05, zb + 0.03), "chrome",
               bev=0.02)
        # decor on the fresh-food door: a handwritten note under a red magnet, three loose magnets
        nx, nz, nw, nh = 0.35, 3.75, 0.62, 0.8
        tilt = (0, R(-4), 0)
        a.rbox("FreshNote", (nx - nw / 2, yd - 0.012, nz - nh / 2), (nx + nw / 2, yd + 0.006, nz + nh / 2),
               "paper_w", bev=0.004, rot=tilt, keep=True)
        ink = []
        for i in range(5):
            lw = nw * (0.72 if i % 2 else 0.6) - (0.15 if i == 4 else 0)
            z = nz + 0.18 - i * 0.12
            x0 = nx - nw / 2 + 0.08
            # follow the note's tilt (rotation about Y: x' = x cos + z sin about the note centre)
            cx, cz = x0 + lw / 2 - nx, z - nz
            ang = R(-4)
            rx = nx + cx * math.cos(ang) + cz * math.sin(ang)
            rz = nz - cx * math.sin(ang) + cz * math.cos(ang)
            ink.append(a.rbox(f"FreshNoteInk{i}", (rx - lw / 2, yd - 0.02, rz - 0.012),
                              (rx + lw / 2, yd - 0.008, rz + 0.012), "ka3f_ink", rot=tilt, keep=True))
        join_parts(a, ink).name = f"{name}_FreshNoteInk"
        disc_magnet(a, "FreshMagnetRed", nx - 0.04, yd - 0.012, nz + nh / 2 - 0.06, 0.09, "ka3f_mag_red")
        disc_magnet(a, "FreshMagnetBlu", -0.7, yd, 4.75, 0.08, "ka3f_mag_blu")
        disc_magnet(a, "FreshMagnetGrn", 0.95, yd, 2.55, 0.075, "ka3f_mag_grn")
        a.rbox("FreshMagnetYel", (-0.62, yd - 0.05, 2.2), (-0.36, yd + 0.006, 2.4), "ka3f_mag_yel", bev=0.03,
               seg=2, rot=(0, R(8), 0), keep=True)
        # back: condenser coil (black wire grid) over the cabinet back, compressor hump low down
        a.rbox("BackPanel", (-1.3, yb - 0.04, 0.5), (1.3, yb + 0.05, 1.2), "panel_dk", bev=0.03)
        for i in range(6):
            x = -1.0 + i * 0.4
            a.tube(f"Coil{i}", (x, yb + 0.1, 1.4), (x, yb + 0.1, 6.8), 0.035, 0.035, "black", seg=6)
        for i, z in enumerate((1.5, 4.1, 6.7)):
            a.tube(f"CoilBar{i}", (-1.15, yb + 0.1, z), (1.15, yb + 0.1, z), 0.03, 0.03, "black", seg=6)
            for s in (-1, 1):
                a.rbox(f"CoilBracket{i}{s}", (1.15 * s - 0.06, yb - 0.02, z - 0.06), (1.15 * s + 0.06, yb + 0.13,
                                                                                         z + 0.06), "black")


def range_apartment(lib, name, w=2.5, top=APT_COUNTER_TOP):
    """20" apartment gas range, white enamel, front knobs, low backsplash, 1.5 studs/ft."""
    hx = w / 2
    yf = -1.45   # body front face
    yb = 1.45    # body back
    yd = yf - 0.14  # oven door front face
    E = "ka3f_enamel"
    bs_top = top + 0.8
    with lib.asset(name, category="Kitchen", collision="Box",
                   notes=("1.5 studs/ft (Apt 3F). 20-inch apartment gas range, 2.5 wide, cooktop at 4.5 (counter "
                          "height), low backsplash to 5.3. Oven door drops down on a hinge along its bottom edge "
                          f"(z = 1.05, y = {yd:.2f} before centring): _OvenDoor + _OvenDoorFrame + _OvenDoorHandle + "
                          "_CleanOvenGlass move together. Broiler drawer slides out: _BroilerDrawer + "
                          "_BroilerDrawerPull. _CleanCooktop is the wipe surface.")) as a:
        a.rbox("Body", (-hx, yf, 0.3), (hx, yb, top - 0.1), E, bev=0.07, seg=2)
        a.rbox("Kick", (-hx + 0.1, yf + 0.12, 0.0), (hx - 0.1, yb - 0.1, 0.34), "black", bev=0.03)
        for i, x in enumerate((-hx + 0.2, hx - 0.2)):
            a.lathe(f"Foot{i}", [(0, 0), (0.07, 0), (0.07, 0.03), (0.045, 0.05), (0.045, 0.36), (0, 0.36)],
                    "black", seg=8, loc=(x, yf + 0.2, 0))
        # cooktop slab with a rolled front lip
        a.rbox("CleanCooktop", (-hx - 0.01, yf - 0.05, top - 0.13), (hx + 0.01, yb, top), E, bev=0.045, seg=2)
        # low backsplash with chrome cap and the oven vent slot
        a.rbox("Backsplash", (-hx - 0.01, yb - 0.22, top - 0.05), (hx + 0.01, yb, bs_top), E, bev=0.05, seg=2)
        a.rbox("BackCap", (-hx - 0.02, yb - 0.25, bs_top - 0.05), (hx + 0.02, yb + 0.02, bs_top + 0.03), "chrome",
               bev=0.025)
        a.rbox("Vent", (-0.8, yb - 0.25, top + 0.08), (0.8, yb - 0.18, top + 0.2), "panel_dk", bev=0.02)
        # control band under the cooktop: chrome trim line, 4 burner knobs + oven knob in the middle
        zc = top - 0.42
        a.rbox("ControlBand", (-hx + 0.02, yf - 0.06, top - 0.72), (hx - 0.02, yf + 0.03, top - 0.14), E,
               bev=0.04, seg=2)
        a.rbox("ControlTrim", (-hx + 0.03, yf - 0.08, top - 0.76), (hx - 0.03, yf + 0.0, top - 0.7), "chrome",
               bev=0.015)
        for i, x in enumerate((-0.95, -0.57, 0.57, 0.95)):
            apt_knob(a, f"Knob{i}", x, yf - 0.055, zc)
        apt_knob(a, "KnobOven", 0.0, yf - 0.055, zc, r=0.125, depth=0.15)
        a.lathe("OvenDial", [(0, 0), (0.2, 0), (0.2, 0.02), (0, 0.02)], "chrome", seg=16,
                loc=(0.0, yf - 0.06, zc), rot=FRONT_ROT)
        # oven door (moving): enamel slab, dark window frame, glass, horizontal chrome bar
        dz0, dz1 = 1.05, top - 0.82
        a.rbox("Seam", (-hx + 0.06, yf - 0.03, 0.4), (hx - 0.06, yf + 0.02, dz1 + 0.04), "panel_dk")
        a.rbox("OvenDoor", (-hx + 0.05, yd, dz0), (hx - 0.05, yf - 0.01, dz1), E, bev=0.06, seg=2, keep=True)
        a.rbox("OvenDoorFrame", (-0.78, yd - 0.02, 1.62), (0.78, yd + 0.04, 2.95), "panel_dk", bev=0.04, seg=2,
               keep=True)
        a.rbox("CleanOvenGlass", (-0.64, yd - 0.04, 1.74), (0.64, yd + 0.02, 2.83), "screen", bev=0.03, seg=2)
        hz = dz1 - 0.28
        bar = [a.tube("OvenDoorHandle", (-0.95, yd - 0.19, hz), (0.95, yd - 0.19, hz), 0.05, 0.05, "chrome",
                      seg=12, cap_round=1.0, keep=True)]
        for px in (-0.82, 0.82):
            bar.append(a.tube("OvenDoorHandlePost", (px, yd + 0.03, hz), (px, yd - 0.2, hz), 0.04, 0.035, "chrome",
                              seg=8, keep=True))
        join_parts(a, bar)
        # broiler drawer (moving) with a short chrome pull
        a.rbox("BroilerDrawer", (-hx + 0.05, yd, 0.42), (hx - 0.05, yf - 0.01, dz0 - 0.08), E, bev=0.05, seg=2,
               keep=True)
        pz = 0.78
        pull = [a.tube("BroilerDrawerPull", (-0.45, yd - 0.12, pz), (0.45, yd - 0.12, pz), 0.04, 0.04, "chrome",
                       seg=10, cap_round=1.0, keep=True)]
        for px in (-0.36, 0.36):
            pull.append(a.tube("BroilerDrawerPullPost", (px, yd + 0.03, pz), (px, yd - 0.13, pz), 0.03, 0.028,
                               "chrome", seg=8, keep=True))
        join_parts(a, pull)
        # four burners in black drip rings, each under its own square cast-iron grate
        y0, y1 = yf - 0.05, yb - 0.22
        yc = (y0 + y1) / 2
        g = 0.57  # grate half size
        burners = ((-0.6, yc - 0.6, 0.19), (0.6, yc - 0.6, 0.16), (-0.6, yc + 0.6, 0.16), (0.6, yc + 0.6, 0.19))
        for i, (x, y, r) in enumerate(burners):
            a.lathe(f"DripRing{i}", [(0, top - 0.01), (r + 0.16, top - 0.01), (r + 0.17, top + 0.008),
                                     (r + 0.1, top + 0.012), (0, top + 0.012)], "black", seg=16, loc=(x, y, 0))
            a.lathe(f"Burner{i}", [(0, top), (r, top), (r, top + 0.05), (r * 0.85, top + 0.08), (0, top + 0.08)],
                    "steel_dk", seg=12, loc=(x, y, 0))
            a.lathe(f"BurnerCap{i}", [(0, top + 0.06), (r * 0.7, top + 0.06), (r * 0.66, top + 0.11),
                                      (r * 0.4, top + 0.13), (0, top + 0.135)], "blk_metal", seg=10, loc=(x, y, 0))
        # two cast-iron grates (left and right pair): low frame + crossbar, fingers rise toward each burner
        t = 0.065
        gz0, gzf, gz1 = top - 0.01, top + 0.1, top + 0.21
        ya = yc - 0.6 - g + 0.02
        yb2 = yc + 0.6 + g - 0.02
        for gi, gx in enumerate((-0.6, 0.6)):
            x0, x1 = gx - g + 0.02, gx + g - 0.02
            a.rbox(f"Grate{gi}F", (x0, ya, gz0), (x1, ya + t, gzf), "blk_metal", bev=0.018)
            a.rbox(f"Grate{gi}B", (x0, yb2 - t, gz0), (x1, yb2, gzf), "blk_metal", bev=0.018)
            a.rbox(f"Grate{gi}L", (x0, ya, gz0), (x0 + t, yb2, gzf), "blk_metal", bev=0.018)
            a.rbox(f"Grate{gi}R", (x1 - t, ya, gz0), (x1, yb2, gzf), "blk_metal", bev=0.018)
            a.rbox(f"Grate{gi}M", (x0, yc - t / 2, gz0), (x1, yc + t / 2, gzf), "blk_metal", bev=0.018)
            for (bx, by, r) in burners:
                if abs(bx - gx) > 0.1:
                    continue
                ri = r + 0.05
                yo0, yo1 = (ya, yc) if by < yc else (yc, yb2)
                for k, (lo, hi) in enumerate((((x0, by - t / 2), (bx - ri, by + t / 2)),
                                              ((bx + ri, by - t / 2), (x1, by + t / 2)),
                                              ((bx - t / 2, yo0), (bx + t / 2, by - ri)),
                                              ((bx - t / 2, by + ri), (bx + t / 2, yo1)))):
                    a.rbox(f"Grate{gi}Finger{by:.1f}{k}", (lo[0], lo[1], gz0 + 0.05), (hi[0], hi[1], gz1),
                           "blk_metal")


def kitchen_sink_single(lib, name, w=3.3, d=1.95, depth=0.95, counter=APT_COUNTER_TOP):
    """Single-bowl white enamel drop-in sink with an old two-handle gooseneck faucet, 1.5 studs/ft."""
    flange = 0.09
    ow, od, ocy = 2.82, 1.3, -0.17
    deck = depth + flange
    E = "ka3f_enamel"
    with lib.asset(name, category="Kitchen", collision="Box",
                   notes=(f"1.5 studs/ft (Apt 3F). Drop-in single-bowl enamel sink, rim {w} x {d}. Pivot like "
                          f"KitchenSinkA: bottom centre = basin bottom; rim underside {depth} above it, so pivot = "
                          f"{counter} - {depth} = {counter - depth:.2f} above the floor in a {counter}-tall counter. "
                          f"Counter cut-out about {ow + 0.1:.2f} x {od + 0.1:.2f}, centred {ocy:+.2f} in depth. "
                          "Two-handle gooseneck faucet on the back deck. CleanBasin = whole enamel sink.")) as a:
        sink_shell(a, "CleanBasin", w, d, depth, flange, ow, od, ocy, wall=0.06, swatch=E)
        a.lathe("Drain", [(0, 0.05), (0.16, 0.05), (0.16, 0.085), (0.13, 0.09), (0, 0.08)], "chrome", seg=18,
                loc=(0.0, ocy + 0.05, 0))
        a.lathe("Strainer", [(0, 0.08), (0.11, 0.08), (0.11, 0.094), (0, 0.094)], "steel_dk", seg=14,
                loc=(0.0, ocy + 0.05, 0))
        fy = (ocy + od / 2 + d / 2) / 2 + 0.01
        # chrome deck plate spanning both valves
        a.rbox("FaucetPlate", (-0.58, fy - 0.12, deck - 0.02), (0.58, fy + 0.12, deck + 0.06), "chrome", bev=0.05,
               seg=2)
        # centre gooseneck
        a.lathe("FaucetBase", [(0, deck + 0.04), (0.11, deck + 0.04), (0.11, deck + 0.08), (0.075, deck + 0.13),
                               (0.06, deck + 0.18), (0, deck + 0.18)], "chrome", seg=14, loc=(0, fy, 0))
        top = deck + 0.95
        a.tube("FaucetRiser", (0, fy, deck + 0.15), (0, fy, top - 0.3), 0.05, 0.045, "chrome", seg=12)
        reach = 0.8
        a.sweep("FaucetNeck", [(0, fy, top - 0.35), (0, fy, top - 0.08), (0, fy - reach * 0.45, top + 0.06),
                               (0, fy - reach * 0.88, top - 0.08), (0, fy - reach, top - 0.36)], 0.045, "chrome",
                res=6)
        a.lathe("FaucetAerator", [(0, 0), (0.055, 0), (0.06, 0.12), (0, 0.12)], "chrome", seg=12,
                loc=(0, fy - reach, top - 0.46))
        # hot (left) and cold (right) cross handles on valve bodies
        for s, sw, tag in ((-1, "ka3f_mag_red", "Hot"), (1, "ka3f_mag_blu", "Cold")):
            vx = 0.42 * s
            a.lathe(f"Valve{tag}", [(0, deck + 0.04), (0.09, deck + 0.04), (0.08, deck + 0.1), (0.05, deck + 0.13),
                                    (0.045, deck + 0.24), (0, deck + 0.24)], "chrome", seg=12, loc=(vx, fy, 0))
            hz = deck + 0.26
            a.lathe(f"Hub{tag}", [(0, deck + 0.22), (0.06, deck + 0.22), (0.06, hz + 0.04), (0.045, hz + 0.065),
                                  (0, hz + 0.07)], "chrome", seg=12, loc=(vx, fy, 0))
            for k in range(2):
                ang = R(45 + 90 * k)
                dx, dy = 0.17 * math.cos(ang), 0.17 * math.sin(ang)
                a.tube(f"Cross{tag}{k}", (vx - dx, fy - dy, hz), (vx + dx, fy + dy, hz), 0.025, 0.025, "chrome",
                       seg=8, cap_round=1.4)
            a.lathe(f"Index{tag}", [(0, hz + 0.06), (0.035, hz + 0.06), (0.035, hz + 0.08), (0, hz + 0.085)], sw,
                    seg=10, loc=(vx, fy, 0))


if __name__ == "__main__":
    lib = Library("gen_kitchen_appliances")
    fridge(lib, "FridgeA")
    stove_range(lib, "RangeA")
    range_hood(lib, "RangeHoodA")
    dishwasher(lib, "DishwasherA")
    kitchen_sink(lib, "KitchenSinkA")
    fridge_top_freezer(lib, "FridgeTopFreezer24")
    range_apartment(lib, "RangeApartment20")
    kitchen_sink_single(lib, "KitchenSinkSingleA")
    lib.finish()
