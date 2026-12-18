"""F2 tables: dining, coffee, side, console, desks, reading, patio and workbench (ASSET_LIB.md 4.1).

Sizes match the Suburban House (reference/suburban-house/HouseFurniture.py): dining top 3.3, desks 3.2-3.4, workbench
3.25, coffee 1.5-1.6, side 2.1-2.2, console 3.0. Chair seats in the library sit at ~2.1, so these tops
leave ~1.2 studs of knee room. Front faces -Y (the side you sit at / the drawer side). Category "Tables".

Brief (seen from standing height, 5-stud avatar)
- DiningTableA 8.0 x 4.2 x 3.3 walnut: 4 square legs tapered to the floor with brass ferrules, aprons with a bead.
- CoffeeTableA 4.8 x 2.4 x 1.6 oak top, dark splayed legs, lower shelf. CoffeeTableB 4.2 x 2.4 x 1.5: black
  steel frame, walnut shelf, glass top = CoffeeTableB_CleanGlass (wipeable).
- SideTableA round pedestal (walnut, brass collar, 3 feet) / B square drawer table / C tripod (birch top, teak
  legs, brass hub) / D industrial steel frame with oak top and shelf.
- SofaTableA 5.2 x 1.3 x 3.0 walnut console: tapered legs, drawer with brass bar pull, lower shelf.
- DeskA writing desk (oak, centre drawer), DeskB pedestal desk (oak, 3 birch drawers, steel legs),
  DeskC kids desk with hutch (white + sage).
- ReadingTableA oak, turned legs, end drawer. PatioTableA round, black metal ring + teak slats.
- WorkbenchA steel legs + birch top, lower shelf, drawer unit, vise.
Budget <= 2,500 tris each. Collision Box. The old house cleans no table surface; the only Clean part is the
glass on CoffeeTableB.
"""

import math
import os
import sys

from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
from lib_common import Library, R, smooth_profile  # noqa: E402
from gen_chairs import bar, slab, turned  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "laminate": ("E9E6DF", 0.45, 0.0, "SmoothPlastic", 0),
    "walnut_dk": ("5A3B28", 0.45, 0.0, "SmoothPlastic", 0),
    "office_accent": ("2F7F86", 0.45, 0.0, "SmoothPlastic", 0),
})

TAU = math.tau
CAT = "Tables"


# ------------------------------------------------------------------ helpers
def top_slab(a, role, w, d, t, z, sw, r=0.15, rb=0.035, rt=0.055, segs=3, cx=0.0, cy=0.0):
    """Table top: rounded-rect outline, small underside chamfer, rolled top edge; underside at z."""
    return slab(a, role, w, d, t, sw, r=r, rb=rb, rt=rt, segs=segs, inner=(), tseg=2, loc=(cx, cy, z))


def disc(a, role, rad, z0, z1, sw, ch=0.04, seg=40):
    """Round top / base: chamfered underside, rolled top edge."""
    prof = [(0, z0), (rad - ch, z0), (rad, z0 + ch), (rad, z1 - ch * 1.3), (rad - ch * 0.5, z1 - ch * 0.4),
            (rad - ch * 1.5, z1), (0, z1)]
    return a.lathe(role, prof, sw, seg=seg)


def leg(a, role, cx, cy, z0, z1, wb, wt, sw, bev=0.02, seg=2):
    """Square leg tapering from wb (foot) to wt (top)."""
    return a.rbox(role, (cx - wb / 2, cy - wb / 2, z0), (cx + wb / 2, cy + wb / 2, z1), sw, bev=bev, seg=seg,
                  taper=(wt / wb, wt / wb))


def splay_leg(a, role, foot, top, wb, wt, sw, corner=0.025):
    return bar(a, role, [foot, top], [(wb, wb), (wt, wt)], sw, hint=(0, 1, 0), corner=corner, cap=0.02)


def blk(a, role, x0, x1, y0, y1, z0, z1, sw, bev=0.02):
    return a.rbox(role, (min(x0, x1), min(y0, y1), z0), (max(x0, x1), max(y0, y1), z1), sw, bev=bev, seg=1)


def pull(a, role, x, yf, z, w, sw="brass"):
    """Bar pull on a drawer front whose face is at yf (front = -Y): two posts and a bar, all joined."""
    for s in (-1, 1):
        a.tube(f"{role}P{s}", (x + s * (w / 2 - 0.05), yf + 0.02, z), (x + s * (w / 2 - 0.05), yf - 0.11, z), 0.03,
               0.03, sw, seg=8)
    a.tube(role, (x - w / 2 + 0.02, yf - 0.11, z), (x + w / 2 - 0.02, yf - 0.11, z), 0.032, 0.032, sw, seg=8,
           cap_round=0.5)


def knob(a, role, x, yf, z, sw="brass", s=1.0):
    prof = [(0, 0.0), (0.07 * s, 0.0), (0.07 * s, 0.04), (0.035 * s, 0.05), (0.035 * s, 0.1 * s), (0.08 * s, 0.14 * s),
            (0.085 * s, 0.19 * s), (0.05 * s, 0.225 * s), (0, 0.235 * s)]
    a.lathe(role, prof, sw, seg=12, loc=(x, yf + 0.03, z), rot=(R(90), 0, 0))


def drawer_front(a, role, x0, x1, yf, z0, z1, sw, bev=0.02):
    """Slightly proud drawer front on an apron whose face is at yf."""
    return blk(a, role, x0, x1, yf - 0.05, yf + 0.04, z0, z1, sw, bev)


def lerp3(p, q, t):
    return tuple(p[i] + (q[i] - p[i]) * t for i in range(3))


# ------------------------------------------------------------------ dining
def dining_table(lib, name):
    W, D, H = 8.0, 4.2, 3.3
    lx, ly = W / 2 - 0.4, D / 2 - 0.4
    zt = H - 0.22
    with lib.asset(name, CAT, collision="Box") as a:
        top_slab(a, "Top", W, D, 0.22, zt, "walnut", r=0.22, rb=0.04, rt=0.07, segs=4)
        for sx in (-1, 1):
            for sy in (-1, 1):
                leg(a, f"Leg{sx}{sy}", sx * lx, sy * ly, 0.0, zt + 0.06, 0.27, 0.44, "walnut", bev=0.03)
                a.rbox(f"Ferrule{sx}{sy}", (sx * lx - 0.15, sy * ly - 0.15, 0), (sx * lx + 0.15, sy * ly + 0.15, 0.15),
                       "brass", bev=0.035, seg=2)
        for sy in (-1, 1):
            blk(a, f"ApronL{sy}", -lx, lx, sy * ly - 0.02, sy * ly + 0.14, 2.62, zt + 0.04, "walnut") if sy > 0 else \
                blk(a, f"ApronL{sy}", -lx, lx, sy * ly - 0.14, sy * ly + 0.02, 2.62, zt + 0.04, "walnut")
            # moulding bead along the lower edge, proud of the apron
            yo = sy * (ly + 0.14)
            blk(a, f"BeadL{sy}", -lx + 0.2, lx - 0.2, min(yo, yo + sy * 0.035), max(yo, yo + sy * 0.035), 2.62, 2.74,
                "walnut", bev=0.015)
        for sx in (-1, 1):
            blk(a, f"ApronS{sx}", min(sx * lx - sx * 0.02, sx * lx + sx * 0.14), max(sx * lx - sx * 0.02, sx * lx + sx * 0.14),
                -ly, ly, 2.62, zt + 0.04, "walnut")
            xo = sx * (lx + 0.14)
            blk(a, f"BeadS{sx}", min(xo, xo + sx * 0.035), max(xo, xo + sx * 0.035), -ly + 0.2, ly - 0.2, 2.62, 2.74,
                "walnut", bev=0.015)
        # centre support rail under the top (hidden ends in the aprons)
        blk(a, "Rail", -lx, lx, -0.09, 0.09, 2.85, zt + 0.04, "walnut")


# ------------------------------------------------------------------ coffee tables
def coffee_a(lib, name):
    W, D, H = 4.8, 2.4, 1.6
    lx, ly = W / 2 - 0.5, D / 2 - 0.4
    zt = H - 0.2
    with lib.asset(name, CAT, collision="Box") as a:
        top_slab(a, "Top", W, D, 0.2, zt, "oak", r=0.45, rb=0.035, rt=0.06, segs=5)
        sp = 0.1
        for sx in (-1, 1):
            for sy in (-1, 1):
                splay_leg(a, f"Leg{sx}{sy}", (sx * (lx + sp), sy * (ly + sp * 0.8), 0), (sx * lx, sy * ly, zt + 0.06),
                          0.17, 0.24, "wood_dk")
        # short aprons
        for sy in (-1, 1):
            blk(a, f"ApronL{sy}", -lx, lx, sy * ly - 0.05, sy * ly + 0.05, 1.12, zt + 0.03, "wood_dk")
        for sx in (-1, 1):
            blk(a, f"ApronS{sx}", sx * lx - 0.05, sx * lx + 0.05, -ly, ly, 1.12, zt + 0.03, "wood_dk")
        # lower shelf resting between the legs (legs lean out by sp * (1 - z/zt))
        k = sp * (1 - 0.42 / zt)
        slab(a, "Shelf", 2 * (lx + k), 2 * (ly + k * 0.8), 0.1, "oak", r=0.1, rb=0.02, rt=0.03, segs=2, inner=(),
             tseg=1, loc=(0, 0, 0.34))


def coffee_b(lib, name):
    W, D, H = 4.2, 2.4, 1.5
    lx, ly = W / 2 - 0.3, D / 2 - 0.3
    with lib.asset(name, CAT, collision="Box") as a:
        for sx in (-1, 1):
            for sy in (-1, 1):
                leg(a, f"Leg{sx}{sy}", sx * lx, sy * ly, 0.0, 1.38, 0.1, 0.13, "blk_metal", bev=0.02, seg=1)
                a.lathe(f"Foot{sx}{sy}", [(0, 0), (0.075, 0), (0.08, 0.03), (0.07, 0.08), (0, 0.08)], "brass", seg=10,
                        loc=(sx * lx, sy * ly, 0))
        # top frame carrying the glass
        for sy in (-1, 1):
            blk(a, f"FrameL{sy}", -lx - 0.06, lx + 0.06, sy * ly - 0.065, sy * ly + 0.065, 1.2, 1.36, "blk_metal", 0.02)
        for sx in (-1, 1):
            blk(a, f"FrameS{sx}", sx * lx - 0.065, sx * lx + 0.065, -ly, ly, 1.2, 1.36, "blk_metal", 0.02)
        # lower frame + walnut shelf
        for sy in (-1, 1):
            blk(a, f"LowL{sy}", -lx, lx, sy * ly - 0.055, sy * ly + 0.055, 0.34, 0.46, "blk_metal", 0.02)
        for sx in (-1, 1):
            blk(a, f"LowS{sx}", sx * lx - 0.055, sx * lx + 0.055, -ly, ly, 0.34, 0.46, "blk_metal", 0.02)
        slab(a, "Shelf", 2 * lx + 0.14, 2 * ly + 0.14, 0.12, "walnut", r=0.1, rb=0.02, rt=0.035, segs=2, inner=(),
             tseg=1, loc=(0, 0, 0.4))
        # glass top (wipeable)
        a.rbox("CleanGlass", (-W / 2, -D / 2, 1.34), (W / 2, D / 2, H), "glass", bev=0.035, seg=2)


# ------------------------------------------------------------------ side tables
def side_a(lib, name):
    """Round pedestal table, three scrolled feet."""
    H, Rt = 2.2, 0.85
    with lib.asset(name, CAT, collision="Box") as a:
        disc(a, "Top", Rt, 2.0, H, "walnut", ch=0.045)
        col = [(0.0, 0.3), (0.17, 0.3), (0.12, 0.45), (0.09, 0.65), (0.1, 0.95), (0.145, 1.2), (0.1, 1.45), (0.085, 1.7),
               (0.13, 1.95), (0.0, 2.03)]
        a.lathe("Column", smooth_profile(col[:-1], 3) + [(0.0, 2.03)], "walnut", seg=20)
        a.lathe("Collar", [(0, 1.74), (0.115, 1.74), (0.125, 1.77), (0.125, 1.83), (0.115, 1.86), (0, 1.86)], "brass",
                seg=20)
        for k in range(3):
            ang = R(-90 + 120 * k)
            c, s = math.cos(ang), math.sin(ang)
            P = [(0.04, 0.56), (0.3, 0.4), (0.57, 0.2), (0.76, 0.03)]
            bar(a, f"Foot{k}", [(r * c, r * s, z) for r, z in P], [(0.15, 0.2), (0.18, 0.15), (0.16, 0.12), (0.13, 0.1)],
                "walnut", hint=(0, 0, 1), corner=0.045, cap=0.02)


def side_b(lib, name):
    """Square table with a drawer and a lower shelf."""
    W, H = 1.6, 2.2
    lx = W / 2 - 0.15
    zt = H - 0.14
    with lib.asset(name, CAT, collision="Box") as a:
        top_slab(a, "Top", W, W, 0.14, zt, "oak", r=0.1, rb=0.03, rt=0.045, segs=3)
        for sx in (-1, 1):
            for sy in (-1, 1):
                leg(a, f"Leg{sx}{sy}", sx * lx, sy * lx, 0.0, zt + 0.04, 0.12, 0.2, "oak", bev=0.025)
        for sy in (-1, 1):
            blk(a, f"ApronL{sy}", -lx, lx, sy * lx - 0.05, sy * lx + 0.05, 1.5, zt + 0.03, "oak")
        for sx in (-1, 1):
            blk(a, f"ApronS{sx}", sx * lx - 0.05, sx * lx + 0.05, -lx, lx, 1.5, zt + 0.03, "oak")
        yf = -lx - 0.05
        drawer_front(a, "Drawer", -0.55, 0.55, yf, 1.56, 2.0, "teak")
        knob(a, "Knob", 0.0, yf - 0.05, 1.78)
        slab(a, "Shelf", 2 * lx + 0.04, 2 * lx + 0.04, 0.08, "oak", r=0.06, rb=0.02, rt=0.03, segs=2, inner=(), tseg=1,
             loc=(0, 0, 0.45))
        for sx in (-1, 1):
            blk(a, f"ShelfRail{sx}", sx * lx - 0.04, sx * lx + 0.04, -lx, lx, 0.38, 0.5, "oak", 0.015)


def side_c(lib, name):
    """Tripod: round birch top on a brass hub with three teak legs."""
    H, Rt = 2.2, 0.75
    with lib.asset(name, CAT, collision="Box") as a:
        disc(a, "Top", Rt, 2.02, H, "birch", ch=0.04)
        a.lathe("Hub", [(0, 1.9), (0.3, 1.9), (0.33, 1.93), (0.33, 2.0), (0.3, 2.04), (0, 2.04)], "brass", seg=20)
        for k in range(3):
            ang = R(-90 + 120 * k)
            c, s = math.cos(ang), math.sin(ang)
            a.tube(f"Leg{k}", (0.68 * c, 0.68 * s, 0.014), (0.2 * c, 0.2 * s, 1.97), 0.055, 0.09, "teak", seg=10)
            a.lathe(f"Tip{k}", [(0, 0), (0.06, 0), (0.07, 0.02), (0.05, 0.05), (0, 0.05)], "brass", seg=8,
                    loc=(0.69 * c, 0.69 * s, 0))


def side_d(lib, name):
    """Industrial: black steel frame, oak top and shelf."""
    W, H = 1.5, 2.1
    lx = W / 2 - 0.1
    zt = H - 0.14
    with lib.asset(name, CAT, collision="Box") as a:
        for sx in (-1, 1):
            for sy in (-1, 1):
                leg(a, f"Leg{sx}{sy}", sx * lx, sy * lx, 0.0, zt + 0.04, 0.09, 0.09, "blk_metal", bev=0.015, seg=1)
                a.lathe(f"Foot{sx}{sy}", [(0, 0), (0.065, 0), (0.07, 0.03), (0.06, 0.07), (0, 0.07)], "rubber", seg=8,
                        loc=(sx * lx, sy * lx, 0))
        for z0 in (zt - 0.12, 0.5):
            for sy in (-1, 1):
                blk(a, f"RailL{z0:.1f}{sy}", -lx, lx, sy * lx - 0.04, sy * lx + 0.04, z0, z0 + 0.12, "blk_metal", 0.015)
            for sx in (-1, 1):
                blk(a, f"RailS{z0:.1f}{sx}", sx * lx - 0.04, sx * lx + 0.04, -lx, lx, z0, z0 + 0.12, "blk_metal", 0.015)
        # cross braces on the two sides
        for sx in (-1, 1):
            bar(a, f"Brace{sx}", [(sx * lx, -lx + 0.04, 0.58), (sx * lx, lx - 0.04, zt - 0.06)], (0.07, 0.07),
                "blk_metal", hint=(1, 0, 0), corner=0.015, cseg=1, cap=0.0)
        top_slab(a, "Top", W, W, 0.14, zt, "oak", r=0.08, rb=0.03, rt=0.045, segs=3)
        slab(a, "Shelf", 2 * lx - 0.02, 2 * lx - 0.02, 0.1, "oak", r=0.05, rb=0.02, rt=0.03, segs=2, inner=(), tseg=1,
             loc=(0, 0, 0.56))


# ------------------------------------------------------------------ sofa table
def sofa_table(lib, name):
    W, D, H = 5.2, 1.3, 3.0
    lx, ly = W / 2 - 0.22, D / 2 - 0.2
    zt = H - 0.2
    with lib.asset(name, CAT, collision="Box") as a:
        top_slab(a, "Top", W, D, 0.2, zt, "walnut", r=0.12, rb=0.035, rt=0.055, segs=3)
        for sx in (-1, 1):
            for sy in (-1, 1):
                leg(a, f"Leg{sx}{sy}", sx * lx, sy * ly, 0.0, zt + 0.05, 0.16, 0.27, "walnut", bev=0.025)
        for sy in (-1, 1):
            blk(a, f"ApronL{sy}", -lx, lx, sy * ly - 0.05, sy * ly + 0.05, 2.25, zt + 0.03, "walnut")
        for sx in (-1, 1):
            blk(a, f"ApronS{sx}", sx * lx - 0.05, sx * lx + 0.05, -ly, ly, 2.25, zt + 0.03, "walnut")
        yf = -ly - 0.05
        drawer_front(a, "Drawer", -1.5, 1.5, yf, 2.3, 2.76, "teak")
        pull(a, "Pull", 0.0, yf - 0.05, 2.53, 1.0)
        slab(a, "Shelf", 2 * lx + 0.04, 2 * ly + 0.1, 0.1, "walnut", r=0.08, rb=0.02, rt=0.03, segs=2, inner=(), tseg=1,
             loc=(0, 0, 0.55))
        for sx in (-1, 1):
            blk(a, f"ShelfRail{sx}", sx * lx - 0.05, sx * lx + 0.05, -ly, ly, 0.5, 0.64, "walnut", 0.015)


# ------------------------------------------------------------------ desks
def desk_a(lib, name):
    """Simple writing desk, centre drawer, open knees."""
    W, D, H = 4.6, 2.2, 3.2
    lx, ly = W / 2 - 0.25, D / 2 - 0.22
    zt = H - 0.16
    with lib.asset(name, CAT, collision="Box") as a:
        top_slab(a, "Top", W, D, 0.16, zt, "oak", r=0.12, rb=0.03, rt=0.05, segs=3)
        for sx in (-1, 1):
            for sy in (-1, 1):
                leg(a, f"Leg{sx}{sy}", sx * lx, sy * ly, 0.0, zt + 0.04, 0.19, 0.3, "oak", bev=0.03)
        for sy in (-1, 1):
            blk(a, f"ApronL{sy}", -lx, lx, sy * ly - 0.05, sy * ly + 0.05, 2.5, zt + 0.03, "oak")
        for sx in (-1, 1):
            blk(a, f"ApronS{sx}", sx * lx - 0.05, sx * lx + 0.05, -ly, ly, 2.5, zt + 0.03, "oak")
        # half-height modesty rail at the back, side stretchers low
        blk(a, "Back", -lx, lx, ly - 0.05, ly + 0.05, 1.5, 2.55, "oak", 0.02)
        for sx in (-1, 1):
            blk(a, f"Stretch{sx}", sx * lx - 0.05, sx * lx + 0.05, -ly, ly, 0.75, 0.9, "oak", 0.02)
        yf = -ly - 0.05
        drawer_front(a, "Drawer", -1.1, 1.1, yf, 2.54, 3.0, "birch")
        pull(a, "Pull", 0.0, yf - 0.05, 2.78, 0.8)


def desk_b(lib, name):
    """Pedestal desk: 3-drawer pedestal on the right, steel legs on the left."""
    W, D, H = 6.0, 3.0, 3.4
    hy = D / 2
    zt = H - 0.18
    with lib.asset(name, CAT, collision="Box") as a:
        top_slab(a, "Top", W, D, 0.18, zt, "oak", r=0.14, rb=0.03, rt=0.05, segs=3)
        px0, px1 = W / 2 - 1.75, W / 2 - 0.15
        blk(a, "Plinth", px0 + 0.03, px1 - 0.03, -hy + 0.17, hy - 0.2, 0.0, 0.22, "wood_dk", 0.03)
        blk(a, "Carcass", px0, px1, -hy + 0.15, hy - 0.15, 0.2, zt + 0.04, "oak", 0.03)
        yf = -hy + 0.15
        zb = [0.32, 1.2, 2.1, 3.1]
        for i in range(3):
            drawer_front(a, f"Drawer{i}", px0 + 0.08, px1 - 0.08, yf, zb[i] + 0.04, zb[i + 1] - 0.04, "birch", 0.025)
            pull(a, f"Pull{i}", (px0 + px1) / 2, yf - 0.05, (zb[i] + zb[i + 1]) / 2 + 0.05, 0.7, "steel")
        # steel legs on the left: square tube, rails, foot pads
        lx = -W / 2 + 0.3
        for sy in (-1, 1):
            y = sy * (hy - 0.3)
            leg(a, f"Leg{sy}", lx, y, 0.06, zt + 0.04, 0.16, 0.16, "blk_metal", bev=0.02, seg=1)
            a.rbox(f"Pad{sy}", (lx - 0.14, y - 0.14, 0.0), (lx + 0.14, y + 0.14, 0.1), "rubber", bev=0.03, seg=1)
        blk(a, "LegRail", lx - 0.05, lx + 0.05, -hy + 0.3, hy - 0.3, 0.45, 0.6, "blk_metal", 0.02)
        blk(a, "LegRailTop", lx - 0.06, lx + 0.06, -hy + 0.3, hy - 0.3, zt - 0.15, zt + 0.03, "blk_metal", 0.02)
        # modesty panel at the back between the legs and the pedestal
        blk(a, "Modesty", lx, px0 + 0.05, hy - 0.3, hy - 0.18, 1.6, zt + 0.03, "oak", 0.02)


def desk_c(lib, name):
    """Kids desk: painted, side panels, drawer, hutch with two shelves."""
    W, D, H = 4.0, 2.1, 3.35
    hy = D / 2
    zt = 3.2
    with lib.asset(name, CAT, collision="Box") as a:
        top_slab(a, "Top", W, D, 0.15, zt, "paint_w", r=0.12, rb=0.03, rt=0.045, segs=3)
        for sx in (-1, 1):
            blk(a, f"Side{sx}", sx * (W / 2 - 0.08) - 0.08, sx * (W / 2 - 0.08) + 0.08, -hy + 0.1, hy - 0.1, 0.1, zt + 0.04,
                "paint_w", 0.03)
            blk(a, f"Foot{sx}", sx * (W / 2 - 0.08) - 0.14, sx * (W / 2 - 0.08) + 0.14, -hy + 0.04, hy - 0.04, 0.0, 0.18,
                "cab_sage", 0.04)
        blk(a, "Back", -W / 2 + 0.1, W / 2 - 0.1, hy - 0.18, hy - 0.08, 1.5, zt + 0.04, "paint_w", 0.02)
        blk(a, "Apron", -W / 2 + 0.1, W / 2 - 0.1, -hy + 0.12, -hy + 0.2, 2.62, zt + 0.04, "paint_w", 0.02)
        yf = -hy + 0.12
        drawer_front(a, "Drawer", -0.8, 0.8, yf - 0.0, 2.66, 3.12, "cab_sage", 0.03)
        knob(a, "Knob", 0.0, yf - 0.05, 2.89, s=0.9)
        # hutch on the back edge
        zh = zt + 0.15
        for sx in (-1, 1):
            blk(a, f"HutchSide{sx}", sx * (W / 2 - 0.1) - 0.08, sx * (W / 2 - 0.1) + 0.08, hy - 0.8, hy - 0.08, zh - 0.02, 5.2,
                "paint_w", 0.03)
        blk(a, "HutchTop", -W / 2 + 0.02, W / 2 - 0.02, hy - 0.84, hy - 0.04, 5.12, 5.3, "paint_w", 0.04)
        blk(a, "HutchShelf", -W / 2 + 0.1, W / 2 - 0.1, hy - 0.78, hy - 0.1, 4.2, 4.32, "paint_w", 0.025)
        blk(a, "HutchBack", -W / 2 + 0.12, W / 2 - 0.12, hy - 0.16, hy - 0.08, zh - 0.02, 5.2, "cab_sage", 0.02)


# ------------------------------------------------------------------ reading table
def reading_table(lib, name):
    W, D, H = 3.0, 1.8, 2.6
    lx, ly = W / 2 - 0.26, D / 2 - 0.26
    zt = H - 0.16
    zl = zt + 0.03
    with lib.asset(name, CAT, collision="Box") as a:
        top_slab(a, "Top", W, D, 0.16, zt, "oak", r=0.2, rb=0.03, rt=0.05, segs=4)
        prof = [(0.065, 0.0), (0.065, 0.1), (0.1, 0.22), (0.075, 0.3), (0.07, 0.4), (0.095, 0.62), (0.115, 0.8),
                (0.12, 0.84), (0.1, 0.87), (0.1, 0.9)]
        for sx in (-1, 1):
            for sy in (-1, 1):
                turned(a, f"Leg{sx}{sy}", (sx * lx, sy * ly, 0), (sx * lx, sy * ly, 1.97), prof, "oak", seg=12)
                # square block at the top where the aprons join
                a.rbox(f"Block{sx}{sy}", (sx * lx - 0.14, sy * ly - 0.14, 1.9), (sx * lx + 0.14, sy * ly + 0.14, zl),
                       "oak", bev=0.025, seg=1)
        for sy in (-1, 1):
            blk(a, f"ApronL{sy}", -lx, lx, sy * ly - 0.05, sy * ly + 0.05, 2.0, zl, "oak")
        for sx in (-1, 1):
            blk(a, f"ApronS{sx}", sx * lx - 0.05, sx * lx + 0.05, -ly, ly, 2.0, zl, "oak")
        yf = -ly - 0.05
        drawer_front(a, "Drawer", -0.95, 0.95, yf, 2.05, 2.42, "walnut")
        knob(a, "Knob", 0.0, yf - 0.05, 2.23, s=0.9)
        # H stretcher low down
        for sx in (-1, 1):
            blk(a, f"Stretch{sx}", sx * lx - 0.04, sx * lx + 0.04, -ly, ly, 0.5, 0.62, "oak", 0.015)
        blk(a, "StretchMid", -lx, lx, -0.04, 0.04, 0.5, 0.62, "oak", 0.015)


# ------------------------------------------------------------------ patio table
def patio_table(lib, name):
    Rr, H = 2.2, 3.0
    zr0, zr1 = 2.72, 2.98
    with lib.asset(name, CAT, collision="Box") as a:
        ro = Rr
        ri = Rr - 0.13
        a.lathe("Ring", [(ri, zr0), (ro - 0.03, zr0), (ro, zr0 + 0.04), (ro, zr1 - 0.04), (ro - 0.03, zr1), (ri, zr1)],
                "blk_metal", seg=48, closed=True)
        # slats: across the ring, chord length from the far edge, ends buried in the ring
        n, pitch, wd = 11, 0.38, 0.32
        for i in range(n):
            y = (i - (n - 1) / 2) * pitch
            ye = abs(y) + wd / 2
            half = math.sqrt(max(ri * ri - ye * ye, 0.01)) + 0.06
            a.rbox(f"Slat{i}", (-half, y - wd / 2, 2.8), (half, y + wd / 2, 2.94), "teak", bev=0.02, seg=1)
        # cross bars under the slats
        blk(a, "BarX", -ri - 0.04, ri + 0.04, -0.07, 0.07, 2.64, 2.83, "blk_metal", 0.02)
        blk(a, "BarY", -0.07, 0.07, -ri - 0.04, ri + 0.04, 2.64, 2.83, "blk_metal", 0.02)
        a.lathe("Hub", [(0, 2.6), (0.28, 2.6), (0.32, 2.65), (0.3, 2.82), (0, 2.82)], "blk_metal", seg=16)
        # legs: tubes splayed out, with a ring stretcher
        for k in range(4):
            ang = R(45 + 90 * k)
            c, s = math.cos(ang), math.sin(ang)
            a.tube(f"Leg{k}", (1.98 * c, 1.98 * s, 0.014), (1.7 * c, 1.7 * s, 2.86), 0.085, 0.1, "blk_metal", seg=10)
            a.lathe(f"Glide{k}", [(0, 0), (0.1, 0), (0.105, 0.03), (0.09, 0.09), (0, 0.09)], "rubber", seg=10,
                    loc=(1.985 * c, 1.985 * s, 0))
        rr = 1.89
        a.lathe("Stretcher", [(rr - 0.05, 0.9 - 0.05), (rr + 0.05, 0.9 - 0.05), (rr + 0.05, 0.9 + 0.05), (rr - 0.05, 0.9 + 0.05)],
                "blk_metal", seg=32, closed=True)


# ------------------------------------------------------------------ workbench
def workbench(lib, name):
    W, D, H = 8.0, 2.4, 3.25
    lx, ly = W / 2 - 0.35, D / 2 - 0.3
    zt = H - 0.3
    with lib.asset(name, CAT, collision="Box") as a:
        top_slab(a, "Top", W, D, 0.3, zt, "birch", r=0.08, rb=0.035, rt=0.06, segs=2)
        for sx in (-1, 1):
            for sy in (-1, 1):
                leg(a, f"Leg{sx}{sy}", sx * lx, sy * ly, 0.1, zt + 0.05, 0.3, 0.3, "steel_dk", bev=0.03, seg=1)
                a.rbox(f"Pad{sx}{sy}", (sx * lx - 0.22, sy * ly - 0.22, 0), (sx * lx + 0.22, sy * ly + 0.22, 0.14), "rubber",
                       bev=0.04, seg=1)
        # upper frame rails (steel plate on edge), lower rails carrying the shelf
        for sy in (-1, 1):
            blk(a, f"UpL{sy}", -lx, lx, sy * ly - 0.07, sy * ly + 0.07, 2.35, zt + 0.04, "steel_dk", 0.025)
            blk(a, f"LowL{sy}", -lx, lx, sy * ly - 0.07, sy * ly + 0.07, 0.55, 0.85, "steel_dk", 0.025)
        for sx in (-1, 1):
            blk(a, f"UpS{sx}", sx * lx - 0.07, sx * lx + 0.07, -ly, ly, 2.35, zt + 0.04, "steel_dk", 0.025)
            blk(a, f"LowS{sx}", sx * lx - 0.07, sx * lx + 0.07, -ly, ly, 0.55, 0.85, "steel_dk", 0.025)
            bar(a, f"Brace{sx}", [(sx * lx, -ly + 0.1, 0.8), (sx * lx, ly - 0.1, 2.4)], (0.1, 0.1), "steel_dk",
                hint=(1, 0, 0), corner=0.02, cseg=1, cap=0.0)
            bar(a, f"Brace2{sx}", [(sx * lx, ly - 0.1, 0.8), (sx * lx, -ly + 0.1, 2.4)], (0.1, 0.1), "steel_dk",
                hint=(1, 0, 0), corner=0.02, cseg=1, cap=0.0)
        slab(a, "Shelf", 2 * lx + 0.1, 2 * ly + 0.14, 0.14, "birch", r=0.05, rb=0.02, rt=0.03, segs=2, inner=(), tseg=1,
             loc=(0, 0, 0.7))
        # hanging drawer unit under the top at the left
        dx0, dx1 = -lx + 0.15, -lx + 2.2
        yf = -ly - 0.1
        blk(a, "Unit", dx0, dx1, yf, ly + 0.05, 1.45, zt + 0.04, "cab_navy", 0.03)
        for i, (z0, z1) in enumerate(((1.5, 1.95), (2.0, 2.5))):
            drawer_front(a, f"Drawer{i}", dx0 + 0.07, dx1 - 0.07, yf, z0, z1, "cab_navy", 0.025)
            pull(a, f"Pull{i}", (dx0 + dx1) / 2, yf - 0.05, (z0 + z1) / 2, 0.9, "steel")
        # bench vise on the right front corner
        vx = lx - 0.45
        blk(a, "ViseBody", vx - 0.4, vx + 0.4, -D / 2 - 0.14, -D / 2 + 0.55, 3.2, 3.52, "blk_metal", 0.04)
        blk(a, "ViseJaw", vx - 0.4, vx + 0.4, -D / 2 - 0.42, -D / 2 - 0.12, 3.24, 3.62, "blk_metal", 0.04)
        a.tube("ViseScrew", (vx, -D / 2 + 0.2, 3.36), (vx, -D / 2 - 0.8, 3.36), 0.045, 0.045, "steel", seg=8, cap_round=0.4)
        a.tube("ViseHandle", (vx - 0.4, -D / 2 - 0.8, 3.36), (vx + 0.4, -D / 2 - 0.8, 3.36), 0.035, 0.035, "steel", seg=8,
               cap_round=0.8)



# ------------------------------------------------------------------ office
def boat_top(a, role, A, B, z0, t, sw, n=3.2, segs=72):
    """Boat / superellipse top: |x/A|^n + |y/B|^n = 1, rolled edge, flat underside at z0."""
    import bmesh
    prof = [(0.05, 0.0), (0.0, 0.05), (0.0, t - 0.1), (0.04, t - 0.025), (0.09, t)]
    bm = bmesh.new()
    loops = []
    for ins, dz in prof:
        aa, bb = A - ins, B - ins
        ring = []
        for k in range(segs):
            th = TAU * k / segs
            c, s = math.cos(th), math.sin(th)
            x = aa * math.copysign(abs(c) ** (2 / n), c)
            y = bb * math.copysign(abs(s) ** (2 / n), s)
            ring.append(bm.verts.new((x, y, z0 + dz)))
        loops.append(ring)
    for l1, l2 in zip(loops, loops[1:]):
        for k in range(segs):
            bm.faces.new((l1[k], l1[(k + 1) % segs], l2[(k + 1) % segs], l2[k]))
    bm.faces.new(loops[0][::-1])
    bm.faces.new(loops[-1])
    import bmesh as _b
    _b.ops.triangulate(bm, faces=bm.faces[:])
    return a._finish(role, bm, sw)


def executive_desk(lib, name):
    """Dark walnut executive desk: right drawer pedestal, left panel leg, modesty panel, slim top, cable grommet."""
    W, D, H = 12.0, 4.0, 3.2
    hx, hy = W / 2, D / 2
    zt = H - 0.22
    with lib.asset(name, CAT, collision="Box") as a:
        top_slab(a, "Top", W, D, 0.22, zt, "walnut_dk", r=0.14, rb=0.04, rt=0.07, segs=3)
        a.rbox("EdgeInlay", (-hx + 0.3, -hy + 0.02, zt - 0.1), (hx - 0.3, hy - 0.02, zt - 0.02), "wood_dk", bev=0.02)
        # pedestal (right): plinth, carcass, 3 drawers
        px0, px1 = hx - 3.4, hx - 0.35
        yf = -hy + 0.3
        blk(a, "Plinth", px0 + 0.06, px1 - 0.06, -hy + 0.4, hy - 0.4, 0.0, 0.26, "black", 0.03)
        blk(a, "Carcass", px0, px1, yf, hy - 0.3, 0.22, zt + 0.04, "walnut_dk", 0.04)
        zb = [0.36, 1.2, 2.05, zt - 0.06]
        for i in range(3):
            drawer_front(a, f"Drawer{i}", px0 + 0.1, px1 - 0.1, yf, zb[i] + 0.04, zb[i + 1] - 0.04, "walnut", 0.03)
            pull(a, f"Pull{i}", (px0 + px1) / 2, yf - 0.05, (zb[i] + zb[i + 1]) / 2 + 0.05, 1.2, "brass")
        # left panel leg + plinth
        lx0, lx1 = -hx + 0.35, -hx + 0.65
        blk(a, "PlinthL", lx0 - 0.03, lx1 + 0.03, -hy + 0.4, hy - 0.4, 0.0, 0.26, "black", 0.03)
        blk(a, "PanelL", lx0, lx1, yf, hy - 0.3, 0.22, zt + 0.04, "walnut_dk", 0.04)
        # modesty panel across the knee hole
        blk(a, "Modesty", lx1 - 0.05, px0 + 0.05, hy - 0.5, hy - 0.3, 0.9, zt + 0.04, "walnut_dk", 0.03)
        blk(a, "ModestyCap", lx1 - 0.05, px0 + 0.05, hy - 0.52, hy - 0.28, 0.82, 0.92, "wood_dk", 0.02)
        # leather blotter, cable grommet (ring + dark hole)
        a.rbox("Blotter", (-2.6, -1.45, zt + 0.2), (1.4, -0.15, zt + 0.25), "panel_dk", bev=0.02)
        gx, gy = -3.6, 1.2
        a.lathe("GrommetHole", [(0, zt + 0.205), (0.2, zt + 0.205), (0.2, zt + 0.215), (0, zt + 0.215)], "black", seg=24,
                loc=(gx, gy, 0))
        a.lathe("Grommet", [(0.19, zt + 0.19), (0.27, zt + 0.19), (0.27, zt + 0.235), (0.19, zt + 0.235)], "brass",
                seg=24, loc=(gx, gy, 0), closed=True)


def cubicle_desk(lib, name):
    """Laminate worksurface on metal side frames with a built-in mobile pedestal (casters)."""
    W, D, H = 5.4, 1.8, 3.2
    hx, hy = W / 2, D / 2
    zt = H - 0.14
    with lib.asset(name, CAT, collision="Box") as a:
        top_slab(a, "Top", W, D, 0.14, zt, "laminate", r=0.1, rb=0.025, rt=0.04, segs=3)
        for sx in (-1, 1):
            x = sx * (hx - 0.25)
            blk(a, f"Upright{sx}", x - 0.07, x + 0.07, -0.55, 0.55, 0.12, zt + 0.03, "steel", 0.025)
            blk(a, f"Foot{sx}", x - 0.15, x + 0.15, -0.8, 0.8, 0.0, 0.14, "steel_dk", 0.035)
            blk(a, f"TopBracket{sx}", x - 0.2, x + 0.2, -0.65, 0.65, zt - 0.1, zt + 0.03, "steel_dk", 0.03)
        blk(a, "BackRail", -hx + 0.3, hx - 0.3, hy - 0.45, hy - 0.37, 1.9, zt + 0.03, "steel", 0.02)
        # mobile pedestal on casters, right side
        px0, px1 = hx - 1.95, hx - 0.45
        yb, yf = -0.72, 0.62
        blk(a, "Carcass", px0, px1, yb, yf, 0.3, zt + 0.03, "laminate", 0.04)
        for ix, x in enumerate((px0 + 0.2, px1 - 0.2)):
            for iy, y in enumerate((yb + 0.2, yf - 0.2)):
                blk(a, f"CasterBase{ix}{iy}", x - 0.1, x + 0.1, y - 0.1, y + 0.1, 0.2, 0.32, "black", 0.03)
                a.lathe(f"Caster{ix}{iy}", [(0, -0.05), (0.09, -0.05), (0.12, 0), (0.12, 0.08), (0, 0.08)], "rubber",
                        seg=8, loc=(x, y, 0.17))
        zb = [0.4, 1.25, 2.1, zt - 0.05]
        for i in range(3):
            drawer_front(a, f"Drawer{i}", px0 + 0.07, px1 - 0.07, yb + 0.02, zb[i] + 0.04, zb[i + 1] - 0.04, "plastic_g",
                         0.02)
            pull(a, f"Pull{i}", (px0 + px1) / 2, yb - 0.03, (zb[i] + zb[i + 1]) / 2 + 0.05, 0.7, "steel")
        # cable tray under the top, left of the pedestal
        blk(a, "CableTray", -hx + 0.5, px0 - 0.2, hy - 0.5, hy - 0.2, zt - 0.28, zt - 0.1, "black", 0.02)


def conference_table(lib, name):
    """Boat-shaped walnut top on 3 wide panel pedestals, flip-up power box in the centre."""
    L, Dd, H = 24.0, 5.0, 3.2
    A, B = L / 2, Dd / 2
    zt = H - 0.22
    with lib.asset(name, CAT, collision="Box") as a:
        boat_top(a, "Top", A, B, zt, 0.22, "walnut")
        boat_top(a, "Skirt", A - 0.5, B - 0.5, zt - 0.24, 0.27, "wood_dk", n=3.2)
        for x in (-8.0, 0.0, 8.0):
            blk(a, f"Foot{x:.0f}", x - 0.7, x + 0.7, -1.6, 1.6, 0.0, 0.14, "blk_metal", 0.04)
            blk(a, f"Panel{x:.0f}", x - 0.22, x + 0.22, -1.45, 1.45, 0.1, zt - 0.2, "walnut_dk", 0.05)
            blk(a, f"Cap{x:.0f}", x - 0.4, x + 0.4, -1.7, 1.7, zt - 0.3, zt - 0.2, "blk_metal", 0.03)
        blk(a, "PowerFrame", -0.75, 0.75, -0.5, 0.5, zt + 0.15, zt + 0.25, "blk_metal", 0.03)
        blk(a, "PowerLid", -0.62, 0.62, -0.38, 0.38, zt + 0.2, zt + 0.28, "steel_dk", 0.025)
        for i, x in enumerate((-0.35, 0.0, 0.35)):
            a.lathe(f"Port{i}", [(0, zt + 0.275), (0.1, zt + 0.275), (0.1, zt + 0.285), (0, zt + 0.285)], "black", seg=14,
                    loc=(x, 0, 0))


def reception_desk(lib, name):
    """Front panel with raised transaction ledge (4.0) on the visitor side (-Y), lower worksurface behind."""
    W, D = 16.0, 3.0
    hx, hy = W / 2, D / 2
    with lib.asset(name, CAT, collision="Box") as a:
        blk(a, "Plinth", -hx + 0.1, hx - 0.1, -hy + 0.05, hy - 0.15, 0.0, 0.25, "black", 0.04)
        # front body (visitor side)
        blk(a, "Front", -hx + 0.1, hx - 0.1, -hy + 0.1, -0.5, 0.2, 3.8, "laminate", 0.05)
        blk(a, "Accent", -hx + 0.5, hx - 0.5, -hy + 0.06, -hy + 0.2, 1.1, 1.6, "office_accent", 0.03)
        blk(a, "Reveal", -hx + 0.5, hx - 0.5, -hy + 0.06, -hy + 0.2, 2.7, 2.78, "steel", 0.015)
        top_slab(a, "Ledge", W, 1.5, 0.2, 3.8, "quartz", r=0.1, rb=0.03, rt=0.05, segs=3, cy=-hy + 0.65)
        # end panels + modesty at the back, lower worksurface
        for sx in (-1, 1):
            blk(a, f"End{sx}", sx * (hx - 0.3) - 0.15, sx * (hx - 0.3) + 0.15, -hy + 0.2, hy - 0.15, 0.2, 2.9, "laminate",
                0.04)
        blk(a, "Modesty", -hx + 0.3, hx - 0.3, hy - 0.35, hy - 0.2, 0.5, 2.9, "laminate", 0.03)
        top_slab(a, "Worksurface", W - 0.4, 2.0, 0.16, 2.84, "birch", r=0.1, rb=0.03, rt=0.04, segs=3, cy=hy - 0.95)
        blk(a, "BackKick", -hx + 0.3, hx - 0.3, hy - 0.4, hy - 0.15, 0.2, 0.5, "black", 0.02)


def cafe_table(lib, name):
    """Round cafe table, 3.2 across, single pedestal on a round base."""
    with lib.asset(name, CAT, collision="Box") as a:
        disc(a, "Top", 1.6, 2.86, 3.0, "birch", ch=0.04)
        a.lathe("TopUnder", [(0, 2.8), (0.55, 2.8), (0.6, 2.86), (0, 2.86)], "blk_metal", seg=20)
        a.lathe("Column", [(0, 0.1), (0.14, 0.1), (0.12, 0.3), (0.095, 0.9), (0.095, 2.5), (0.13, 2.72), (0.2, 2.82),
                           (0, 2.82)], "blk_metal", seg=20)
        a.lathe("Base", [(0, 0.0), (0.82, 0.0), (0.9, 0.05), (0.88, 0.1), (0.5, 0.2), (0.22, 0.38), (0, 0.38)],
                "blk_metal", seg=32)
        a.lathe("Collar", [(0.0, 1.4), (0.14, 1.4), (0.14, 1.5), (0.0, 1.5)], "chrome", seg=20)


# ------------------------------------------------------------------ Apt 3F (1.5 studs/ft)
PALETTE.update({
    "t3f_marble": ("E8E4DA", 0.35, 0.0, "SmoothPlastic", 0),     # white-marble-look laminate, slightly yellowed
    "t3f_band": ("A9ACAB", 0.4, 0.75, "SmoothPlastic", 0),       # dull aluminium edge band
    "t3f_iron": ("262628", 0.6, 0.3, "SmoothPlastic", 0),        # black cast iron
})


def bistro_table(lib, name):
    """Thrift-store cafe/bistro table: 2'6" round marble-look laminate top in a ribbed aluminium edge band, on a
    black cast-iron pedestal (turned column, 4-prong cross base with glides). 3.75 dia x 3.6 tall (29")."""
    Rt, H = 1.875, 3.6
    t = 0.12
    zt = H - t
    with lib.asset(name, CAT, collision="Box",
                   notes="Apt 3F, 1.5 studs/ft: round bistro table, 2'6\" top (3.75 dia) x 29\" (3.6). White-marble-look "
                         "laminate top in a dull aluminium edge band, black cast-iron pedestal on a 4-prong base "
                         "(prongs on the diagonals) with rubber glides. Pivot bottom centre.") as a:
        # laminate top (inside the band) and the band: a channel wrapping the edge, lip just proud of the top
        ri = Rt - 0.045
        a.lathe("Top", [(0, zt + 0.005), (ri, zt + 0.005), (ri, H - 0.008), (0, H - 0.008)], "t3f_marble", seg=32)
        a.lathe("Band", [(ri - 0.02, H + 0.004), (Rt - 0.012, H + 0.004), (Rt, H - 0.012), (Rt, zt + 0.01),
                         (ri - 0.02, zt)], "t3f_band", seg=36, closed=True)
        # cast-iron spider under the top: hub plate + 4 flat arms screwed to the underside
        a.lathe("Spider", [(0, zt - 0.1), (0.3, zt - 0.1), (0.36, zt - 0.05), (0.36, zt + 0.01), (0, zt + 0.01)],
                "t3f_iron", seg=12)
        for k in range(4):
            ang = R(45 + 90 * k)
            c, s = math.cos(ang), math.sin(ang)
            bar(a, f"Arm{k}", [(0.25 * c, 0.25 * s, zt - 0.035), (1.15 * c, 1.15 * s, zt - 0.02)], [(0.14, 0.07), (0.1, 0.04)],
                "t3f_iron", hint=(0, 0, 1), corner=0.012, cseg=1, cap=0.0)
        # turned column: neck under the spider, slim shaft, ring mouldings, flared foot into the base hub
        col = [(0.0, 0.3), (0.27, 0.3), (0.27, 0.42), (0.2, 0.5), (0.15, 0.66), (0.12, 0.9), (0.105, 1.4),
               (0.155, 1.47), (0.105, 1.54), (0.095, 2.6), (0.105, 3.05), (0.145, 3.12), (0.11, 3.2), (0.14, zt - 0.08),
               (0.0, zt - 0.08)]
        a.lathe("Column", col, "t3f_iron", seg=12)
        # 4-prong cross base on the diagonals: tapered cast legs arcing down from the hub to the glides
        for k in range(4):
            ang = R(45 + 90 * k)
            c, s = math.cos(ang), math.sin(ang)
            P = [(0.12, 0.3), (0.6, 0.26), (1.05, 0.13), (1.3, 0.085)]
            bar(a, f"Prong{k}", [(r * c, r * s, z) for r, z in P],
                [(0.2, 0.17), (0.16, 0.13), (0.125, 0.095), (0.12, 0.09)], "t3f_iron", hint=(0, 0, 1),
                corner=0.03, cseg=1, cap=0.015)
            a.lathe(f"Glide{k}", [(0, 0), (0.085, 0), (0.095, 0.025), (0.06, 0.1), (0, 0.1)], "rubber", seg=6,
                    loc=(1.27 * c, 1.27 * s, 0))


def crisp(lib):
    """Large flat faces must shade flat: mark every edge touching an axis-aligned face (within 0.5 degrees) as
    sharp when the other face turns by more than 5 degrees, so rolled edges don't smear a gradient across tops."""
    for a in lib.assets:
        for ob in a["objects"]:
            me = ob.data
            em = {}
            for p in me.polygons:
                for ek in p.edge_keys:
                    em.setdefault(ek, []).append(p)
            flat = lambda p: max(abs(c) for c in p.normal) > 0.99996  # noqa: E731
            for e in me.edges:
                ps = em.get(tuple(sorted(e.vertices)), [])
                if len(ps) == 2 and (flat(ps[0]) or flat(ps[1])) and ps[0].normal.dot(ps[1].normal) < 0.996:
                    e.use_edge_sharp = True
            me.update()


if __name__ == "__main__":
    lib = Library("gen_tables")
    dining_table(lib, "DiningTableA")
    coffee_a(lib, "CoffeeTableA")
    coffee_b(lib, "CoffeeTableB")
    side_a(lib, "SideTableA")
    side_b(lib, "SideTableB")
    side_c(lib, "SideTableC")
    side_d(lib, "SideTableD")
    sofa_table(lib, "SofaTableA")
    desk_a(lib, "DeskA")
    desk_b(lib, "DeskB")
    desk_c(lib, "DeskC")
    reading_table(lib, "ReadingTableA")
    patio_table(lib, "PatioTableA")
    workbench(lib, "WorkbenchA")
    executive_desk(lib, "ExecutiveDeskA")
    cubicle_desk(lib, "CubicleDeskA")
    conference_table(lib, "ConferenceTableA")
    reception_desk(lib, "ReceptionDeskA")
    cafe_table(lib, "CafeTableA")
    bistro_table(lib, "BistroTableA")
    crisp(lib)
    lib.finish()
