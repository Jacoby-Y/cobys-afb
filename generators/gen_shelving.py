"""F6 shelving and racks (ASSET_LIB.md 4.1). Category "Storage". Front faces -Y, 1 unit = 1 stud.

Sizes match the Suburban House (reference/suburban-house/HouseFurniture.py). None of these surfaces is cleaned in the old
house (only rugs, cushions, beds and glass are), so there are no Clean parts here; placers stack contents.
Wall items are built with their BACK at +Y (the wall). Library.finish() centres every asset's bbox on x/y, so
the Studio pivot is the bbox bottom centre: a placer puts the wall at pivot + back_offset (= depth / 2).

- BookshelfA 6.0 x 1.4 x 7.5 (walnut, 5 compartments). Shelf tops (z): 0.42, 1.80, 3.17, 4.55, 5.93; clear height
  per compartment ~1.25. BookFillA is one shelf's worth of books: place it with its pivot on a shelf top.
- BookFillA ~5.6 x 0.9 x 1.2: 11 cover swatches, coloured runs, 2 leaning groups, a flat stack at one end.
- PantryShelfA 6.0 x 1.5 x 8.0 (birch, 5 shelves with front lips, back rails).
- LaundryShelfA 6.1 x 1.25 x 1.4 (wall shelf: oak board, back guard, 2 black metal brackets).
- GarageShelvingA 6.0 x 2.0 x 7.5 (steel pan shelves with turned-down lips, dark posts, rubber feet, back brace).
- ClosetRailA 4.0 x 1.9 x 8.6 (white: sides, 3 shelves, 2 chrome rods with flanges).
- ShoeRackA 6.0 x 1.2 x 2.2 (oak, 2 slatted shelves, top board, centre divider).
- PegboardA 7.6 x 0.45 x 4.4 wall (board, frame, furring, dot grid suggesting holes, 6 hooks, small shelf).
- CoatRackA 1.8 x 1.6 x 6.7 standing (turned walnut pole, 3 splayed feet, 8 brass hooks).
- CoatHooksA 2.9 x 0.55 x 0.5 wall rail with 4 brass hooks.
Budgets: furniture <= 2,500 tris, BookFillA <= 1,200. Collision Box.
"""

import math
import os
import random
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, smooth_profile  # noqa: E402

CAT = "Storage"


def bx(a, role, x0, x1, y0, y1, z0, z1, sw, bev=0.03, seg=1, keep=False):
    return a.rbox(role, (x0, y0, z0), (x1, y1, z1), sw, bev=bev, seg=seg, keep=keep)


# ------------------------------------------------------------------ books
BOOK_SW = ["fab_blue", "cab_navy", "fab_terra", "fab_mustard", "fab_green", "cab_sage", "leather", "fab_grey",
           "fab_oat", "paint_cr", "fab_yellow"]


def book(a, role, sw, px, t, dp, h, ycen, tilt=0.0, bev=0.02):
    """Upright book, bottom right corner at x = px (pivot), width t, depth dp, height h; tilt leans it right."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((v.co.x + 0.5) * t - t, v.co.y * dp, (v.co.z + 0.5) * h))
    vert = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6]
    bmesh.ops.bevel(bm, geom=vert, offset=bev, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES")
    return a._finish(role, bm, sw, loc=(px, ycen, 0), rot=(0, tilt, 0))


def book_flat(a, role, sw, xc, ln, dp, th, ycen, z0, yaw=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * ln, v.co.y * dp, (v.co.z + 0.5) * th))
    flat = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-6]
    bmesh.ops.bevel(bm, geom=flat, offset=0.02, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES")
    return a._finish(role, bm, sw, loc=(xc, ycen, z0), rot=(0, 0, yaw))


def book_fill(lib, name, width=5.5, seed=4, hmax=1.15):
    rnd = random.Random(seed)
    back = 0.45  # books sit against the back: back face at y = +0.45
    with lib.asset(name, category=CAT, collision="Box",
                   notes="One shelf of books. Pivot on a shelf top; shift y by (shelf back - 0.45). Stack per shelf.") as a:
        x = -width / 2
        i = 0
        lean_at = {rnd.randint(5, 7), rnd.randint(14, 17)}
        flat_w = 1.0
        run_sw, run_left = None, 0
        while x < width / 2 - flat_w - 0.25:
            if run_left == 0:
                new = rnd.choice([s for s in BOOK_SW if s != run_sw])
                run_sw, run_left = new, rnd.choice([1, 2, 2, 3, 4])
            run_left -= 1
            t = rnd.uniform(0.15, 0.34)
            h = rnd.uniform(0.82, hmax)
            dp = 0.9 if i == 0 else rnd.uniform(0.7, 0.9)
            yc = back - dp / 2
            if i in lean_at:
                th = R(rnd.uniform(11, 16))
                n = 2
                for k in range(n):
                    if k:
                        run_sw = rnd.choice([s for s in BOOK_SW if s != run_sw])
                    t = rnd.uniform(0.16, 0.3)
                    h = rnd.uniform(0.9, hmax)
                    dp = rnd.uniform(0.72, 0.88)
                    px = x + t / math.cos(th)
                    book(a, f"Book{i}", run_sw, px, t, dp, h, back - dp / 2, tilt=th)
                    x = px - 0.01 * 0 + 0.0
                    # next pivot continues parallel; the last book leans on the next upright one
                    if k < n - 1:
                        x = x + 0.0
                    i += 1
                x = x + h * math.sin(th) - 0.08
                continue
            book(a, f"Book{i}", run_sw, x + t, t, dp, h, yc)
            x += t - 0.035
            i += 1
        # a flat stack of three at the end of the shelf
        x0 = width / 2 - flat_w / 2
        z = 0.0
        for k, sw in enumerate(rnd.sample(BOOK_SW, 3)):
            th = rnd.uniform(0.17, 0.26)
            ln = flat_w - rnd.uniform(0.0, 0.14)
            dp = rnd.uniform(0.68, 0.84)
            book_flat(a, f"Flat{k}", sw, x0 + rnd.uniform(-0.04, 0.04), ln, dp, th, back - dp / 2 - 0.0, z,
                      yaw=R(rnd.uniform(-4, 4)))
            z += th - 0.01


# ------------------------------------------------------------------ furniture
def bookshelf(lib, name, w=6.0, d=1.4, h=7.5, n=5, wood="walnut"):
    hx, hy = w / 2, d / 2
    t = 0.18
    top_t = 0.2
    base = 0.42
    pitch = (h - top_t - base) / n
    with lib.asset(name, category=CAT, collision="Box") as a:
        bx(a, "SideL", -hx + 0.05, -hx + 0.05 + t, -hy + 0.05, hy, 0, h - top_t + 0.02, wood, 0.035, 2)
        bx(a, "SideR", hx - 0.05 - t, hx - 0.05, -hy + 0.05, hy, 0, h - top_t + 0.02, wood, 0.035, 2)
        bx(a, "Top", -hx, hx, -hy, hy, h - top_t, h, wood, 0.04, 2)
        # crown strip under the overhang, toe-kick, bottom panel
        bx(a, "Crown", -hx + 0.1, hx - 0.1, -hy + 0.02, hy - 0.1, h - top_t - 0.14, h - top_t + 0.03, wood, 0.03)
        bx(a, "Kick", -hx + 0.2, hx - 0.2, -hy + 0.16, hy - 0.1, 0.0, 0.32, wood, 0.03)
        bx(a, "BaseBoard", -hx + 0.1, hx - 0.1, -hy + 0.06, hy - 0.06, 0.28, base, wood, 0.03)
        bx(a, "Back", -hx + 0.1, hx - 0.1, hy - 0.1, hy - 0.02, 0.05, h - top_t + 0.04, "wood_dk", 0.0)
        for i in range(1, n):
            zt = base + i * pitch
            bx(a, f"Shelf{i}", -hx + 0.1, hx - 0.1, -hy + 0.1, hy - 0.08, zt - 0.12, zt, wood, 0.025)
            bx(a, f"Nosing{i}", -hx + 0.1, hx - 0.1, -hy + 0.06, -hy + 0.2, zt - 0.14, zt + 0.005, wood, 0.03)
        # shelf pins in the sides (small brass studs) would cost ~400 tris: left out, noted in the report.


def pantry_shelf(lib, name, w=6.0, d=1.5, h=8.0, wood="birch"):
    hx, hy = w / 2, d / 2
    with lib.asset(name, category=CAT, collision="Box") as a:
        bx(a, "SideL", -hx, -hx + 0.15, -hy, hy, 0, h, wood, 0.025)
        bx(a, "SideR", hx - 0.15, hx, -hy, hy, 0, h, wood, 0.025)
        bx(a, "Plinth", -hx + 0.1, hx - 0.1, -hy + 0.12, hy - 0.05, 0.0, 0.34, wood, 0.025)
        zs = [0.3 + i * 1.5 for i in range(5)] + [h - 0.2]
        for i, z in enumerate(zs):
            bx(a, f"Shelf{i}", -hx + 0.1, hx - 0.1, -hy, hy, z, z + 0.12 if i < 5 else h, wood, 0.025)
            if i < 5:
                bx(a, f"Lip{i}", -hx + 0.14, hx - 0.14, -hy, -hy + 0.07, z + 0.1, z + 0.32, wood, 0.02)
        for zr in (2.35, 5.35, 6.85):   # back rails (open back)
            bx(a, f"Rail{zr}", -hx + 0.1, hx - 0.1, hy - 0.16, hy, zr, zr + 0.34, wood, 0.02)


def laundry_shelf(lib, name, w=6.1, d=1.25):
    hx, hy = w / 2, d / 2
    with lib.asset(name, category=CAT, collision="Box", notes="wall shelf", pivot="wall") as a:
        zb = 0.9
        bx(a, "Board", -hx, hx, -hy, hy, zb, zb + 0.2, "oak", 0.04, 2)
        bx(a, "Guard", -hx + 0.1, hx - 0.1, hy - 0.14, hy, zb + 0.18, zb + 0.55, "oak", 0.03)
        for sx in (-1, 1):
            x = sx * (hx - 0.55)
            bx(a, "Plate", x - 0.11, x + 0.11, hy - 0.07, hy, 0.0, 1.0, "blk_metal", 0.02)
            bx(a, "Arm", x - 0.09, x + 0.09, -hy + 0.2, hy - 0.04, zb - 0.1, zb + 0.02, "blk_metal", 0.02)
            a.tube(f"Brace{sx}", (x, -hy + 0.3, zb - 0.06), (x, hy - 0.06, 0.12), 0.05, 0.05, "blk_metal", seg=8)


def garage_shelving(lib, name, w=6.0, d=2.0, h=7.5):
    hx, hy = w / 2, d / 2
    with lib.asset(name, category=CAT, collision="Box") as a:
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * (hx - 0.07), sy * (hy - 0.07)
                bx(a, f"Post{sx}{sy}", x - 0.07, x + 0.07, y - 0.07, y + 0.07, 0.07, h, "steel_dk", 0.02)
                bx(a, f"Foot{sx}{sy}", x - 0.1, x + 0.1, y - 0.1, y + 0.1, 0.0, 0.12, "rubber", 0.03)
        for i, z in enumerate((0.5, 2.7, 4.9, 7.1)):
            bx(a, f"Pan{i}", -hx + 0.02, hx - 0.02, -hy + 0.02, hy - 0.02, z, z + 0.08, "steel", 0.02)
            bx(a, f"LipF{i}", -hx + 0.02, hx - 0.02, -hy + 0.02, -hy + 0.08, z - 0.24, z + 0.08, "steel", 0.02)
            bx(a, f"LipB{i}", -hx + 0.02, hx - 0.02, hy - 0.08, hy - 0.02, z - 0.24, z + 0.08, "steel", 0.02)
            for sx in (-1, 1):
                xa, xb = (hx - 0.08, hx - 0.02) if sx > 0 else (-hx + 0.02, -hx + 0.08)
                bx(a, f"LipS{i}{sx}", xa, xb, -hy + 0.02, hy - 0.02, z - 0.24, z + 0.08, "steel", 0.02)
        a.tube("BraceBack", (-hx + 0.07, hy + 0.02, 0.7), (hx - 0.07, hy + 0.02, 4.9), 0.035, 0.035, "steel_dk",
               seg=8)
        a.tube("BraceBack2", (hx - 0.07, hy + 0.02, 0.7), (-hx + 0.07, hy + 0.02, 4.9), 0.035, 0.035, "steel_dk",
               seg=8)


def closet_rail(lib, name, w=4.0, d=1.9, h=8.6):
    hx, hy = w / 2, d / 2
    t = 0.14
    with lib.asset(name, category=CAT, collision="Box") as a:
        bx(a, "SideL", -hx, -hx + t, -hy, hy, 0, h, "paint_w", 0.025)
        bx(a, "SideR", hx - t, hx, -hy, hy, 0, h, "paint_w", 0.025)
        bx(a, "Kick", -hx + 0.1, hx - 0.1, -hy + 0.1, hy - 0.05, 0.0, 0.3, "paint_w", 0.02)
        for i, z in enumerate((3.1, 6.6)):
            bx(a, f"Shelf{i}", -hx + 0.1, hx - 0.1, -hy + 0.02, hy - 0.04, z, z + 0.12, "paint_w", 0.02)
        bx(a, "TopBoard", -hx + 0.02, hx - 0.02, -hy - 0.02, hy, h - 0.16, h + 0.0, "paint_w", 0.03)
        bx(a, "Back", -hx + 0.1, hx - 0.1, hy - 0.06, hy - 0.01, 0.05, h - 0.1, "paint_cr", 0.0)
        for i, z in enumerate((2.85, 6.25)):
            a.tube(f"Rod{i}", (-hx + 0.06, 0, z), (hx - 0.06, 0, z), 0.06, 0.06, "chrome", seg=12)
            for sx in (-1, 1):
                a.tube(f"Flange{i}{sx}", (sx * (hx - t - 0.0), 0, z), (sx * (hx - t - 0.07), 0, z), 0.12, 0.12,
                       "chrome", seg=12)


def shoe_rack(lib, name, w=6.0, d=1.2, h=2.2):
    hx, hy = w / 2, d / 2
    with lib.asset(name, category=CAT, collision="Box") as a:
        bx(a, "SideL", -hx, -hx + 0.12, -hy, hy, 0, h, "oak", 0.025)
        bx(a, "SideR", hx - 0.12, hx, -hy, hy, 0, h, "oak", 0.025)
        bx(a, "Top", -hx - 0.02, hx + 0.02, -hy - 0.02, hy + 0.02, h - 0.12, h, "oak", 0.035, 2)
        bx(a, "Divider", -0.05, 0.05, -hy + 0.04, hy - 0.04, 0.12, h - 0.1, "oak", 0.02)
        bx(a, "RailB", -hx + 0.1, hx - 0.1, hy - 0.14, hy, 0.1, 0.5, "oak", 0.02)
        for si, zt in enumerate((0.34, 1.22)):
            for k in range(5):
                y0 = -hy + 0.02 + k * 0.231
                bx(a, f"Slat{si}{k}", -hx + 0.1, hx - 0.1, y0, y0 + 0.19, zt - 0.1, zt, "oak", 0.02)


def pegboard(lib, name, w=7.6, h=4.4):
    hx = w / 2
    with lib.asset(name, category=CAT, collision="Box", notes="wall item", pivot="wall") as a:
        yb = 0.3
        bx(a, "Board", -hx, hx, yb - 0.4, yb - 0.2, 0, h, "birch", 0.025)
        # frame border (front) and furring strips behind
        bx(a, "FrameT", -hx - 0.04, hx + 0.04, yb - 0.46, yb - 0.2, h - 0.2, h + 0.04, "wood_dk", 0.03)
        bx(a, "FrameB", -hx - 0.04, hx + 0.04, yb - 0.46, yb - 0.2, -0.04, 0.2, "wood_dk", 0.03)
        for sx in (-1, 1):
            xa, xb = (hx - 0.2, hx + 0.04) if sx > 0 else (-hx - 0.04, -hx + 0.2)
            bx(a, f"FrameS{sx}", xa, xb, yb - 0.46, yb - 0.2, 0, h, "wood_dk", 0.03)
            bx(a, f"Furr{sx}", sx * 3.4 - 0.25, sx * 3.4 + 0.25, yb - 0.22, yb, 0.0, h, "wood_dk", 0.02)
        bx(a, "FurrMid", -hx, hx, yb - 0.22, yb, h / 2 - 0.2, h / 2 + 0.2, "wood_dk", 0.02)
        # hole grid suggestion: small dark diamonds, a hair proud of the board face
        fy = yb - 0.4
        bm = bmesh.new()
        for gx in range(-8, 9):
            for gz in range(1, 10):
                cx, cz = gx * 0.42, gz * 0.42 - 0.0
                if abs(cx) > hx - 0.45 or cz > h - 0.42:
                    continue
                s = 0.045
                # shallow 4-sided cap: base buried in the board, apex a hair proud
                vs = [bm.verts.new(p) for p in ((cx - s, fy + 0.01, cz), (cx, fy + 0.01, cz - s),
                                                (cx + s, fy + 0.01, cz), (cx, fy + 0.01, cz + s))]
                ap = bm.verts.new((cx, fy - 0.012, cz))
                for q in range(4):
                    bm.faces.new((vs[q], vs[(q + 1) % 4], ap))
        a._finish("Holes", bm, "black", smooth=False, sharp=None)
        # hooks
        fy2 = yb - 0.4
        for k, (x, z, ln, up) in enumerate(((-2.6, 2.5, 0.55, 0.3), (-1.8, 3.2, 0.7, 0.28), (-0.5, 2.1, 0.5, 0.25),
                                            (0.8, 3.3, 0.6, 0.3), (2.0, 2.4, 0.75, 0.28), (3.0, 3.4, 0.5, 0.22))):
            a.tube(f"HookStem{k}", (x, fy2 + 0.04, z), (x, fy2 - ln, z), 0.05, 0.05, "chrome", seg=8, cap_round=1.0)
            a.tube(f"HookTip{k}", (x, fy2 - ln, z), (x, fy2 - ln, z + up), 0.035, 0.035, "chrome", seg=8,
                   cap_round=1.0)
        # small shelf strip with two arms
        zs = 0.9
        bx(a, "Strip", -3.4, -1.2, fy2 - 0.7, fy2 + 0.02, zs, zs + 0.07, "steel_dk", 0.02)
        bx(a, "StripLip", -3.4, -1.2, fy2 - 0.7, fy2 - 0.64, zs, zs + 0.3, "steel_dk", 0.02)
        for x in (-3.15, -1.45):
            a.tube(f"Arm{x}", (x, fy2 - 0.02, zs + 0.03), (x, fy2 - 0.6, zs + 0.03), 0.04, 0.04, "steel_dk", seg=8)


def coat_rack(lib, name):
    with lib.asset(name, category=CAT, collision="Box") as a:
        prof = smooth_profile([(0, 0.15), (0.2, 0.15), (0.23, 0.3), (0.13, 0.75), (0.12, 1.1), (0.1, 2.5),
                               (0.1, 5.6), (0.13, 5.9), (0.1, 6.1), (0.15, 6.35), (0.16, 6.5), (0.11, 6.65),
                               (0, 6.7)], per_seg=2)
        a.lathe("Pole", prof, "walnut", seg=14)
        for k in range(3):
            ang = R(90 + 120 * k)
            a.tube(f"Foot{k}", (0.1 * math.cos(ang), 0.1 * math.sin(ang), 0.7),
                   (0.82 * math.cos(ang), 0.82 * math.sin(ang), 0.07), 0.07, 0.065, "walnut", seg=8, cap_round=0.8)
        for tier, (z, off) in enumerate(((5.45, 0.0), (4.75, 45.0))):
            for k in range(4):
                ang = R(off + 90 * k + 20)
                c, s = math.cos(ang), math.sin(ang)
                a.tube(f"Hook{tier}{k}", (0.05 * c, 0.05 * s, z), (0.46 * c, 0.46 * s, z + 0.22), 0.045, 0.05,
                       "brass", seg=6, cap_round=1.0)


def coat_hooks(lib, name, w=2.9):
    hx = w / 2
    with lib.asset(name, category=CAT, collision="Box", notes="wall item", pivot="wall") as a:
        bx(a, "Rail", -hx, hx, -0.17, 0.0, 0.0, 0.4, "oak", 0.05, 2)
        for k, x in enumerate((-1.0, -0.33, 0.33, 1.0)):
            a.tube(f"Rosette{k}", (x, -0.15, 0.2), (x, -0.2, 0.2), 0.11, 0.1, "brass", seg=12)
            a.tube(f"Stem{k}", (x, -0.18, 0.2), (x, -0.5, 0.2), 0.045, 0.045, "brass", seg=8, cap_round=1.0)
            a.tube(f"Tip{k}", (x, -0.5, 0.2), (x, -0.5, 0.48), 0.045, 0.05, "brass", seg=8, cap_round=1.0)


if __name__ == "__main__":
    lib = Library("gen_shelving")
    bookshelf(lib, "BookshelfA")
    book_fill(lib, "BookFillA")
    pantry_shelf(lib, "PantryShelfA")
    laundry_shelf(lib, "LaundryShelfA")
    garage_shelving(lib, "GarageShelvingA")
    closet_rail(lib, "ClosetRailA")
    shoe_rack(lib, "ShoeRackA")
    pegboard(lib, "PegboardA")
    coat_rack(lib, "CoatRackA")
    coat_hooks(lib, "CoatHooksA")
    lib.finish()
