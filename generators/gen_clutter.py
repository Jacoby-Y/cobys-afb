"""D4 clutter: small reusable props (kitchen counter, garage / utility, decor). ASSET_LIB.md 4.3.

Replaces the old house's Kitchen_CounterDecor (kettle, cutting board, knife block, 2 canisters, coffee maker) and
Garage_StorageTubs / Garage_Misc (bucket, broom, ladder), the garage workbench tool chest + box, the pantry potato
basket + box, plus the small decor a suburban map reuses (vases, candles, book stacks, towels, baskets).

Style A, clean realistic, everything SmoothPlastic. 1 unit = 1 stud, standing on z = 0, front = -Y.
Budgets: small decor <= 600 tris; a few multi-piece props (canister set, fruit bowl, dish rack, ladders, hose reel)
go up to 1,200.
Clean parts: only the glass coffee carafe (CleanCarafe). Moving parts (kept separate): tub lids, toolbox lids.
- WetFloorSignA 1.0 W x ~0.9 D x 2.0 H (Big Boy Movies / janitor): yellow folding A-frame "caution wet floor" sign,
  two tapered moulded panels with a hand-hold slot, hinge cap on top, rubber foot strips. WetFloorSignA_ArtFace =
  flat face on the front (-Y) panel, kept separate as the target for the caution text / icon (SurfaceGui later).
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_cabinets import rrect, slab  # noqa: E402
from gen_chairs import bar  # noqa: E402

# swatches from the old house that the main palette does not have (yet); main session moves these to palette.py
for _k, _v in {
    "c_red": ("B04A3E", 0.5, 0.0, "SmoothPlastic", 0),
    "c_blue": ("3E5F8A", 0.5, 0.0, "SmoothPlastic", 0),
    "c_green": ("5B7A4D", 0.5, 0.0, "SmoothPlastic", 0),
    "c_yellow": ("D9AE48", 0.5, 0.0, "SmoothPlastic", 0),
    "c_cream": ("E6DCC2", 0.45, 0.0, "SmoothPlastic", 0),
    "tub_blue": ("3E6FA6", 0.5, 0.0, "SmoothPlastic", 0),
    "orange": ("E08A2E", 0.5, 0.0, "SmoothPlastic", 0),
    "wicker": ("B28F5E", 0.9, 0.0, "SmoothPlastic", 0),
    "cardboard_dk": ("957048", 0.9, 0.0, "SmoothPlastic", 0),
    "hose_green": ("4F8A4A", 0.6, 0.0, "SmoothPlastic", 0),
    "bind_navy": ("27385C", 0.5, 0.0, "SmoothPlastic", 0),
    "bind_grey": ("7D838A", 0.5, 0.0, "SmoothPlastic", 0),
    "bind_red": ("A8352F", 0.5, 0.0, "SmoothPlastic", 0),
    "pen_blue": ("2F5FB0", 0.4, 0.0, "SmoothPlastic", 0),
    "pen_red": ("C23A32", 0.4, 0.0, "SmoothPlastic", 0),
    "pencil_y": ("E3B930", 0.5, 0.0, "SmoothPlastic", 0),
    "pencil_wood": ("D9B98A", 0.8, 0.0, "SmoothPlastic", 0),
    "wfs_yellow": ("FFD21F", 0.45, 0.0, "SmoothPlastic", 0),   # WetFloorSignA safety yellow
}.items():
    PALETTE.setdefault(_k, _v)

CAT = "Clutter"


# ------------------------------------------------------------------ helpers
def cyl(r, h, b=0.05, seg=2):
    """Profile of a bevelled upright cylinder, bottom at 0."""
    pts = [(0, 0), (r - b, 0)]
    for k in range(1, seg + 1):
        t = R(90 * k / seg)
        pts.append((r - b + b * math.sin(t), b - b * math.cos(t)))
    for k in range(1, seg + 1):
        t = R(90 * k / seg)
        pts.append((r - b + b * math.cos(t), h - b + b * math.sin(t)))
    pts += [(r - b, h), (0, h)]
    # drop duplicate of the last corner point
    out = []
    for p in pts:
        if not out or abs(out[-1][0] - p[0]) + abs(out[-1][1] - p[1]) > 1e-6:
            out.append(p)
    return out


def ball(a, role, r, sw, loc, sy=1.0, seg=10, rings=6, dimple=0.0):
    prof = [(0, -r * sy)]
    for k in range(1, rings):
        t = -math.pi / 2 + math.pi * k / rings
        prof.append((r * math.cos(t), r * sy * math.sin(t)))
    prof.append((0, r * sy * (1 - dimple)))
    return a.lathe(role, prof, sw, seg=seg, loc=loc)


def hull(a, role, pts, sw, bev=0.04, seg=2, keep=False):
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.dissolve_limit(bm, angle_limit=R(1), verts=bm.verts[:], edges=bm.edges[:])
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.3]
    bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=seg, profile=0.5, affect="EDGES",
                    clamp_overlap=True)
    return a._finish(role, bm, sw, keep=keep)


def arc_pts(r, z, n=5, span=170):
    """Handle arc in the x-z plane over a rim at height z, ends slightly below the rim."""
    out = []
    for k in range(n):
        t = R(180 - (180 - span) / 2 - span * k / (n - 1))
        out.append((r * math.cos(t), 0.0, z + r * 0.9 * math.sin(t) - (0.0 if k not in (0, n - 1) else 0.02)))
    return out


# ------------------------------------------------------------------ kitchen
def canister_set(lib, name="CanisterSetA"):
    """Three graded canisters (flour / sugar / coffee) with wooden lids."""
    with lib.asset(name, CAT, "Box", notes="Counter set, 3 canisters in a row. Sits on a counter (pivot = counter surface).") as a:
        for i, (x, r, h) in enumerate(((-0.72, 0.34, 1.05), (0.0, 0.3, 0.85), (0.62, 0.26, 0.65))):
            a.lathe(f"Body{i}", cyl(r, h, 0.07, 1), "c_cream", seg=16, loc=(x, 0, 0))
            a.lathe(f"Band{i}", [(r * 0.0, h * 0.34), (r + 0.012, h * 0.34), (r + 0.012, h * 0.58), (0, h * 0.58)],
                    "c_blue", seg=16, loc=(x, 0, 0))
            a.lathe(f"Lid{i}", [(0, h - 0.04), (r * 0.94, h - 0.04), (r * 0.98, h + 0.02), (r * 0.9, h + 0.1),
                                (r * 0.6, h + 0.12), (0, h + 0.12)], "walnut", seg=16, loc=(x, 0, 0))
            a.lathe(f"Knob{i}", [(0, h + 0.1), (0.09, h + 0.1), (0.1, h + 0.16), (0.07, h + 0.22), (0, h + 0.23)],
                    "wood_dk", seg=8, loc=(x, 0, 0))


def cutting_board(lib, name="CuttingBoardA"):
    with lib.asset(name, CAT, "Box", notes="Flat on a counter; or lean it against a backsplash by rotating.") as a:
        a.rbox("Board", (-1.0, -0.55, 0), (1.0, 0.55, 0.14), "birch", bev=0.05, seg=2)
        a.rbox("Handle", (0.62, -0.55 + 0.0, 0.0), (0.98, 0.55, 0.14), "birch", bev=0.0)
        for i, y in enumerate((-0.32, 0.0, 0.32)):  # darker end-grain strips
            a.rbox(f"Strip{i}", (-0.95, y - 0.05, 0.12), (0.5, y + 0.05, 0.15), "walnut", bev=0.01)
        a.rbox("Groove", (-0.85, 0.37, 0.12), (0.5, 0.43, 0.145), "board_dk", bev=0.0)
        a.lathe("HangHole", [(0, 0.12), (0.1, 0.12), (0.1, 0.152), (0, 0.152)], "board_dk", seg=10, loc=(0.82, 0, 0))


def knife_block(lib, name="KnifeBlockA"):
    with lib.asset(name, CAT, "Box", notes="Counter knife block, slanted top.") as a:
        hull(a, "Block", [(x, y, z) for x in (-0.4, 0.4) for y, z in ((-0.26, 0), (0.26, 0), (0.26, 1.05), (-0.26, 0.75))],
             "walnut", bev=0.05)
        a.rbox("Foot", (-0.38, -0.24, -0.0), (0.38, 0.24, 0.06), "wood_dk", bev=0.02)
        for i, x in enumerate((-0.24, -0.08, 0.08, 0.24)):
            zt = 0.75 + (0.26 + (-0.05)) / 0.52 * 0.3  # near the slanted top
            a.rbox(f"Slot{i}", (x - 0.05, -0.1, 0.89), (x + 0.05, 0.1, 0.93), "wood_dk", bev=0.0)
            a.rbox(f"Handle{i}", (x - 0.045, -0.06, 0.9), (x + 0.045, 0.06, 1.28 + 0.03 * i), "black", bev=0.03)
            a.rbox(f"Bolster{i}", (x - 0.04, -0.05, 0.9), (x + 0.04, 0.05, 0.99), "steel", bev=0.01)


def coffee_maker(lib, name="CoffeeMakerA"):
    with lib.asset(name, CAT, "Box", notes="Drip coffee maker, carafe on the base. Counter appliance.") as a:
        a.rbox("Base", (-0.6, -0.55, 0), (0.6, 0.55, 0.12), "black", bev=0.05, seg=2)
        a.rbox("Column", (-0.6, 0.25, 0.05), (0.6, 0.6, 1.5), "black", bev=0.07, seg=2)
        a.rbox("Head", (-0.6, -0.4, 1.12), (0.6, 0.6, 1.5), "black", bev=0.07, seg=2)
        a.rbox("Basket", (-0.3, -0.35, 1.0), (0.3, 0.15, 1.14), "plastic_g", bev=0.03)
        a.rbox("Window", (-0.2, 0.18, 0.4), (0.2, 0.25, 1.05), "glass", bev=0.0)
        a.rbox("Panel", (-0.4, -0.425, 1.2), (0.0, -0.39, 1.4), "display", bev=0.0)
        a.rbox("Plate", (-0.38, -0.4, 0.1), (0.38, 0.1, 0.16), "steel_dk", bev=0.02)
        a.lathe("CleanCarafe", [(0, 0.15), (0.3, 0.15), (0.34, 0.3), (0.34, 0.6), (0.28, 0.75), (0.26, 0.8),
                                (0, 0.8)], "glass", seg=16, loc=(0, -0.15, 0))
        a.lathe("Lid", [(0, 0.8), (0.27, 0.8), (0.27, 0.86), (0.1, 0.9), (0, 0.9)], "black", seg=12, loc=(0, -0.15, 0))
        a.sweep("CarafeHandle", [(0.3, -0.15, 0.7), (0.5, -0.15, 0.68), (0.5, -0.15, 0.32), (0.33, -0.15, 0.3)], 0.04,
                "black", res=3)


def toaster(lib, name="ToasterA"):
    with lib.asset(name, CAT, "Box", notes="Two-slot toaster, lever on the +X side.") as a:
        a.rbox("Body", (-0.62, -0.38, 0.06), (0.62, 0.38, 0.72), "steel", bev=0.14, seg=3)
        a.rbox("Foot", (-0.55, -0.32, 0), (0.55, 0.32, 0.12), "black", bev=0.03)
        for i, y in enumerate((-0.15, 0.15)):
            a.rbox(f"Slot{i}", (-0.4, y - 0.045, 0.7), (0.4, y + 0.045, 0.74), "black", bev=0.0)
        a.rbox("Dial", (-0.1, -0.4, 0.2), (0.1, -0.36, 0.28), "black", bev=0.0)
        a.lathe("Knob", [(0, 0), (0.07, 0), (0.07, 0.09), (0, 0.09)], "black", seg=8, loc=(-0.4, -0.36, 0.45),
                rot=(R(90), 0, 0))
        a.rbox("LeverSlot", (0.5, -0.12, 0.2), (0.66, 0.12, 0.6), "black", bev=0.0)
        a.rbox("Lever", (0.58, -0.07, 0.4), (0.72, 0.07, 0.5), "black", bev=0.02)


def dish_rack(lib, name="DishRackA"):
    with lib.asset(name, CAT, "Box", notes="Dish rack with a few plates. Counter prop.") as a:
        a.rbox("Tray", (-1.0, -0.7, 0), (1.0, 0.7, 0.08), "plastic_g", bev=0.03)
        a.rbox("Rim", (-1.0, -0.7, 0.06), (1.0, -0.62, 0.2), "plastic_g", bev=0.02)
        a.rbox("RimB", (-1.0, 0.62, 0.06), (1.0, 0.7, 0.2), "plastic_g", bev=0.02)
        a.rbox("RimL", (-1.0, -0.7, 0.06), (-0.92, 0.7, 0.2), "plastic_g", bev=0.02)
        a.rbox("RimR", (0.92, -0.7, 0.06), (1.0, 0.7, 0.2), "plastic_g", bev=0.02)
        for i in range(6):
            x = -0.75 + i * 0.3
            for s in (-1, 1):
                a.tube(f"W{i}_{s}", (x, s * 0.5, 0.1), (x, s * 0.5, 0.75), 0.025, 0.025, "steel", seg=4)
            a.tube(f"WB{i}", (x, -0.5, 0.1), (x, 0.5, 0.1), 0.025, 0.025, "steel", seg=4)
        for s in (-1, 1):
            a.tube(f"Rail{s}", (-0.8, s * 0.5, 0.75), (0.8, s * 0.5, 0.75), 0.03, 0.03, "steel", seg=4)
        for i, (x, lean) in enumerate(((-0.45, 6), (0.15, -4), (0.45, 5))):
            a.lathe(f"Plate{i}", [(0, -0.015), (0.5, -0.015), (0.5, 0.015), (0, 0.015)], "porcelain", seg=18,
                    loc=(x, 0, 0.62), rot=(R(lean), R(90), 0))
        a.rbox("Cups", (0.75, -0.2, 0.1), (0.95, 0.2, 0.45), "steel", bev=0.03)


def kettle(lib, name="KettleA"):
    with lib.asset(name, CAT, "Hull", notes="Stovetop kettle, spout toward -X, handle toward +X.") as a:
        prof = smooth_profile([(0, 0), (0.46, 0), (0.5, 0.08), (0.46, 0.6), (0.32, 0.88), (0.18, 0.96), (0, 0.97)], 2)
        a.lathe("Body", prof, "c_red", seg=16)
        a.lathe("Lid", [(0, 0.95), (0.16, 0.95), (0.14, 1.0), (0, 1.02)], "steel", seg=12)
        a.lathe("Knob", [(0, 1.0), (0.06, 1.0), (0.06, 1.1), (0.03, 1.14), (0, 1.14)], "black", seg=8)
        a.tube("Spout", (-0.4, 0, 0.42), (-0.76, 0, 0.82), 0.12, 0.06, "c_red", seg=10)
        a.sweep("Handle", [(0.3, 0, 0.92), (0.58, 0, 0.88), (0.64, 0, 0.55), (0.46, 0, 0.3)], 0.055, "black", res=3)


def fruit_bowl(lib, name="FruitBowlA"):
    with lib.asset(name, CAT, "Hull", notes="Ceramic bowl with apples, oranges and a lemon.") as a:
        outer = smooth_profile([(0, 0), (0.42, 0), (0.46, 0.07), (0.8, 0.32), (1.05, 0.68), (1.05, 0.72), (1.0, 0.72),
                                (0.98, 0.64), (0.7, 0.34), (0.35, 0.15), (0, 0.13)], 1)
        a.lathe("Bowl", outer, "ceramic_sage", seg=18)
        for i, (x, y, z, sw) in enumerate(((-0.3, -0.1, 0.58, "c_red"), (0.28, -0.22, 0.55, "c_red"),
                                           (0.0, 0.3, 0.58, "orange"), (0.45, 0.22, 0.5, "leaf_hl"),
                                           (-0.5, 0.3, 0.48, "orange"))):
            ball(a, f"Fruit{i}", 0.3 if sw != "orange" else 0.27, sw, (x, y, z), sy=0.9, seg=12, rings=6, dimple=0.12)
            a.tube(f"Stem{i}", (x, y, z + 0.15), (x + 0.01, y, z + 0.36), 0.018, 0.018, "wood_dk", seg=4)
        ball(a, "Lemon", 0.2, "c_yellow", (-0.05, -0.38, 0.4), sy=0.8, seg=10, rings=5)


# ------------------------------------------------------------------ garage / utility
def storage_tub(lib, name, body_sw, lid_sw, w=3.2, d=2.1, h=1.7):
    with lib.asset(name, CAT, "Box", notes=(f"Stackable storage tub with a clip-on lid ({w} x {d} x {h + 0.22}). Lid is a separate part. "
                                           "Stack by placing a second tub on the lid recess (z + tub height).")) as a:
        hx, hy = w / 2, d / 2
        a.rbox("Foot", (-hx + 0.22, -hy + 0.22, 0), (hx - 0.22, hy - 0.22, 0.14), body_sw, bev=0.03)
        a.rbox("Tub", (-hx + 0.05, -hy + 0.05, 0.1), (hx - 0.05, hy - 0.05, h), body_sw, bev=0.1, seg=2, taper=(1.03, 1.04))
        n = 6
        yo = hy - 0.05
        for s in (-1, 1):  # vertical ribs on the long sides (embedded in the tapered wall)
            for i in range(n):
                x = -hx + 0.55 + i * (w - 1.1) / (n - 1)
                lo, hi = sorted((s * yo * 0.9, s * (yo * 1.02 + 0.035)))
                a.rbox(f"Rib{s}_{i}", (x - 0.06, lo, 0.3), (x + 0.06, hi, h - 0.35), body_sw, bev=0.0)
        for s in (-1, 1):  # latch brackets
            for x in (-0.55, 0.55):
                lo, hi = sorted((s * yo * 1.0, s * (yo * 1.04 + 0.07)))
                a.rbox(f"Latch{s}_{x}", (x - 0.2, lo, h - 0.5), (x + 0.2, hi, h + 0.02),
                       "plastic_g" if lid_sw != "plastic_g" else "steel_dk", bev=0.02)
        a.rbox("Lid", (-hx - 0.05, -hy - 0.05, h - 0.02), (hx + 0.05, hy + 0.05, h + 0.2), lid_sw, bev=0.07, seg=2, keep=True)
        for i, (x0, x1, y0, y1) in enumerate(((-hx + 0.3, hx - 0.3, -hy + 0.3, -hy + 0.38), (-hx + 0.3, hx - 0.3, hy - 0.38, hy - 0.3),
                                              (-hx + 0.3, -hx + 0.38, -hy + 0.3, hy - 0.3), (hx - 0.38, hx - 0.3, -hy + 0.3, hy - 0.3))):
            a.rbox(f"LidRim{i}", (x0, y0, h + 0.15), (x1, y1, h + 0.27), lid_sw, bev=0.02)
        a.rbox("LidInset", (-hx + 0.4, -hy + 0.4, h + 0.17), (hx - 0.4, hy - 0.4, h + 0.21), lid_sw, bev=0.0)


def _flap(a, role, hinge, direction, length, width_axis, w, thick, ang, sw):
    """A flap hinged at `hinge` (x, y, z), rotated up/out by ang degrees from horizontal toward `direction` (-1/+1 on Y)."""
    cy = hinge[1] + direction * (length / 2) * math.cos(R(ang))
    cz = hinge[2] + (length / 2) * math.sin(R(ang))
    return a.rbox(role, (hinge[0] - w / 2, cy - length / 2, cz - thick / 2), (hinge[0] + w / 2, cy + length / 2, cz + thick / 2),
                  sw, bev=0.01, rot=(R(ang * direction), 0, 0))


def box_closed(lib, name="CardboardBoxA", w=2.0, d=1.5, h=1.5):
    with lib.asset(name, CAT, "Box", notes="Taped cardboard box. Stack, or put on shelves / garage floor.") as a:
        hx, hy = w / 2, d / 2
        a.rbox("Box", (-hx, -hy, 0), (hx, hy, h), "cardboard", bev=0.05, seg=2)
        a.rbox("Seam", (-hx + 0.04, -0.012, h - 0.01), (hx - 0.04, 0.012, h + 0.01), "cardboard_dk", bev=0.0)
        a.rbox("Tape", (-0.18, -hy + 0.02, h - 0.01), (0.18, hy - 0.02, h + 0.018), "paint_cr", bev=0.0)
        a.rbox("TapeF", (-0.18, -hy - 0.018, h - 0.45), (0.18, -hy + 0.02, h), "paint_cr", bev=0.0)
        a.rbox("TapeB", (-0.18, hy - 0.02, h - 0.45), (0.18, hy + 0.018, h), "paint_cr", bev=0.0)
        a.rbox("FlapLine", (-hx + 0.03, -hy - 0.01, h - 0.4), (hx - 0.03, -hy + 0.01, h - 0.38), "cardboard_dk", bev=0.0)
        for s in (-1, 1):  # hand holds
            a.rbox(f"Hold{s}", (s * (hx - 0.01) - 0.02, -0.28, h * 0.62), (s * (hx - 0.01) + 0.02, 0.28, h * 0.62 + 0.18), "black", bev=0.05, seg=1)
        a.rbox("Label", (0.35, -hy - 0.015, 0.25), (0.85, -hy + 0.01, 0.65), "paint_w", bev=0.0)
        a.rbox("LabelLine", (0.42, -hy - 0.02, 0.5), (0.78, -hy + 0.012, 0.54), "black", bev=0.0)


def box_open(lib, name="CardboardBoxB", w=2.0, d=1.5, h=1.5):
    with lib.asset(name, CAT, "Default", notes="Open cardboard box with flaps folded out (empty, add contents separately). Collision Default: hollow.") as a:
        hx, hy, t = w / 2, d / 2, 0.06
        a.rbox("Floor", (-hx, -hy, 0), (hx, hy, t), "cardboard", bev=0.01)
        a.rbox("WallF", (-hx, -hy, 0), (hx, -hy + t, h), "cardboard", bev=0.015)
        a.rbox("WallB", (-hx, hy - t, 0), (hx, hy, h), "cardboard", bev=0.015)
        a.rbox("WallL", (-hx, -hy, 0), (-hx + t, hy, h), "cardboard", bev=0.015)
        a.rbox("WallR", (hx - t, -hy, 0), (hx, hy, h), "cardboard", bev=0.015)
        a.rbox("Inner", (-hx + t, -hy + t, 0.02), (hx - t, hy - t, 0.07), "cardboard_dk", bev=0.0)
        _flap(a, "FlapF", (0, -hy + 0.03, h - 0.03), -1, d * 0.5, 0, w - 0.02, 0.05, 65, "cardboard")
        _flap(a, "FlapB", (0, hy - 0.03, h - 0.03), 1, d * 0.5, 0, w - 0.02, 0.05, 58, "cardboard")
        a.rbox("Tape", (-0.15, hy - 0.02, h - 0.5), (0.15, hy + 0.012, h), "paint_cr", bev=0.0)


def toolbox(lib, name, body_sw="c_red", w=2.2, d=0.95, h=1.0, accent="black"):
    with lib.asset(name, CAT, "Box", notes="Closed toolbox: separate Lid, chrome latches + carry handle. Workbench or floor.") as a:
        hx, hy = w / 2, d / 2
        hb = h * 0.62
        a.rbox("Base", (-hx, -hy, 0), (hx, hy, hb), body_sw, bev=0.07, seg=2)
        a.rbox("Foot0", (-hx + 0.1, -hy + 0.05, 0), (-hx + 0.4, hy - 0.05, 0.05), "rubber", bev=0.01)
        a.rbox("Foot1", (hx - 0.4, -hy + 0.05, 0), (hx - 0.1, hy - 0.05, 0.05), "rubber", bev=0.01)
        a.rbox("Lid", (-hx + 0.02, -hy + 0.02, hb - 0.01), (hx - 0.02, hy - 0.02, h), body_sw, bev=0.09, seg=2, keep=True, taper=(0.9, 0.82))
        a.rbox("Gap", (-hx + 0.03, -hy - 0.005, hb - 0.03), (hx - 0.03, hy + 0.005, hb + 0.02), accent, bev=0.0)
        for i, x in enumerate((-0.6, 0.6)):
            a.rbox(f"Latch{i}", (x - 0.18, -hy - 0.07, hb - 0.2), (x + 0.18, -hy + 0.03, hb + 0.2), "chrome", bev=0.03)
        for i, x in enumerate((-0.45, 0.45)):
            a.tube(f"HP{i}", (x, 0, h - 0.06), (x, 0, h + 0.12), 0.06, 0.06, accent, seg=6)
        a.tube("Handle", (-0.45, 0, h + 0.1), (0.45, 0, h + 0.1), 0.08, 0.08, accent, seg=8, cap_round=1.0)
        a.rbox("Badge", (-0.35, -hy - 0.012, hb * 0.3), (0.35, -hy + 0.02, hb * 0.65), "chrome", bev=0.01)


def paint_can(lib, name, paint_sw):
    with lib.asset(name, CAT, "Hull", notes="Lidded paint can with a drip of paint down the side + wire handle.") as a:
        r, h = 0.47, 0.75
        a.lathe("Can", [(0, 0), (r - 0.03, 0), (r, 0.03), (r, h - 0.1), (r + 0.02, h - 0.08), (r, h - 0.05), (r - 0.04, h - 0.03),
                        (0, h - 0.03)], "steel_dk", seg=12)
        a.lathe("Lid", [(0, h - 0.05), (r + 0.03, h - 0.05), (r + 0.03, h + 0.02), (r - 0.07, h + 0.03), (0.18, h + 0.03),
                        (0.15, h + 0.06), (0, h + 0.06)], "steel", seg=14)
        a.lathe("Paint", [(r - 0.1, h + 0.025), (r - 0.1, h + 0.045), (0.2, h + 0.045), (0.2, h + 0.025)], paint_sw, seg=12)
        a.rbox("DripStrip", (-0.09, -r - 0.012, h * 0.48), (0.09, -r + 0.02, h - 0.06), paint_sw, bev=0.04, seg=1)
        a.rbox("Label", (-0.3, -r - 0.012, 0.18), (0.3, -r + 0.02, 0.38), "paint_w", bev=0.0)
        a.sweep("Wire", [(-r - 0.01, 0, h - 0.18), (-r * 0.9, 0, h + 0.3), (0, 0, h + 0.5), (r * 0.9, 0, h + 0.3),
                         (r + 0.01, 0, h - 0.18)], 0.018, "steel", res=3)


def bucket(lib, name="BucketA", sw="c_yellow"):
    with lib.asset(name, CAT, "Hull", notes="Plastic bucket (open top, empty) with a wire handle.") as a:
        a.lathe("Bucket", [(0, 0), (0.5, 0), (0.55, 0.06), (0.75, 1.28), (0.8, 1.3), (0.8, 1.38), (0.74, 1.38), (0.7, 1.3),
                           (0.5, 0.18), (0, 0.16)], sw, seg=16)
        a.sweep("Handle", [(-0.78, 0, 1.28), (-0.7, 0, 1.75), (0, 0, 2.0), (0.7, 0, 1.75), (0.78, 0, 1.28)], 0.03, "steel", res=3)
        a.tube("Grip", (-0.2, 0, 2.0), (0.2, 0, 2.0), 0.07, 0.07, "black", seg=8, cap_round=0.6)
        for s in (-1, 1):
            a.rbox(f"Ear{s}", (s * 0.8 - 0.05, -0.08, 1.2), (s * 0.8 + 0.05, 0.08, 1.38), "steel_dk", bev=0.02)


def step_ladder(lib, name="StepLadderA", steps=4):
    with lib.asset(name, CAT, "Box", notes="Folding step ladder, open. Steps face -Y.") as a:
        H = 1.5 * (steps + 1) + 0.0
        xs = 0.85
        yf0, yf1 = -1.2, -0.2   # front rail base / top
        yb0, yb1 = 1.3, 0.25    # back rail base / top
        for s in (-1, 1):
            a.tube(f"RailF{s}", (s * xs, yf0, 0), (s * (xs - 0.12), yf1, H), 0.075, 0.07, "steel", seg=6)
            a.tube(f"RailB{s}", (s * (xs - 0.05), yb0, 0), (s * (xs - 0.12), yb1, H), 0.055, 0.05, "steel", seg=6)
            a.rbox(f"FootF{s}", (s * xs - 0.1, yf0 - 0.14, 0), (s * xs + 0.1, yf0 + 0.12, 0.06), "rubber", bev=0.02)
            a.rbox(f"FootB{s}", (s * (xs - 0.05) - 0.09, yb0 - 0.1, 0), (s * (xs - 0.05) + 0.09, yb0 + 0.12, 0.06), "rubber", bev=0.02)
        for i in range(steps):
            t = (0.9 + i * 1.3) / H
            x = xs - 0.12 * t
            y = yf0 + (yf1 - yf0) * t
            a.rbox(f"Step{i}", (-x, y - 0.35, 0.9 + i * 1.3 - 0.06), (x, y + 0.35, 0.9 + i * 1.3 + 0.06), "c_yellow", bev=0.025, seg=1)
            a.rbox(f"StepGrip{i}", (-x + 0.05, y - 0.3, 0.9 + i * 1.3 + 0.055), (x - 0.05, y + 0.3, 0.9 + i * 1.3 + 0.07), "rubber", bev=0.0)
        a.rbox("Top", (-0.78, -0.5, H - 0.06), (0.78, 0.45, H + 0.08), "c_yellow", bev=0.04, seg=2)
        zf = 1.8  # spreader arms: front rail -> back rail at height zf
        tf = zf / H
        for s in (-1, 1):
            a.tube(f"Arm{s}", (s * (xs - 0.12 * tf), yf0 + (yf1 - yf0) * tf, zf),
                   (s * (xs - 0.05 - 0.07 * tf), yb0 + (yb1 - yb0) * tf, zf), 0.03, 0.03, "steel_dk", seg=5)


def ladder(lib, name="LadderA", h=9.0, w=1.15, rungs=9):
    with lib.asset(name, CAT, "Box", notes=f"Straight ladder {h} tall, standing upright (pivot bottom). Rotate ~12 deg in Studio to lean on a wall.") as a:
        for s in (-1, 1):
            a.rbox(f"Rail{s}", (s * w / 2 - 0.08, -0.14, 0.05), (s * w / 2 + 0.08, 0.14, h), "steel", bev=0.03, seg=1)
            a.rbox(f"Foot{s}", (s * w / 2 - 0.1, -0.2, 0), (s * w / 2 + 0.1, 0.22, 0.14), "rubber", bev=0.03)
            a.rbox(f"Cap{s}", (s * w / 2 - 0.1, -0.16, h - 0.06), (s * w / 2 + 0.1, 0.16, h + 0.02), "rubber", bev=0.02)
        for i in range(rungs):
            z = 0.55 + i * (h - 1.0) / (rungs - 1)
            a.tube(f"Rung{i}", (-w / 2, 0, z), (w / 2, 0, z), 0.07, 0.07, "steel_dk", seg=6)


def hose_reel(lib, name="HoseReelA"):
    with lib.asset(name, CAT, "Box", notes="Freestanding garden hose reel: A-frame + drum with hose coil, nozzle on the ground at the front. Axle along X.") as a:
        yz = 0.0
        a.rbox("Base", (-0.95, -0.7, 0), (0.95, 0.7, 0.1), "steel_dk", bev=0.03)
        for s in (-1, 1):
            a.tube(f"LegF{s}", (s * 0.78, -0.55, 0.05), (s * 0.78, 0.0, 1.5), 0.07, 0.07, "steel_dk", seg=6)
            a.tube(f"LegB{s}", (s * 0.78, 0.55, 0.05), (s * 0.78, 0.0, 1.5), 0.07, 0.07, "steel_dk", seg=6)
            a.lathe(f"Flange{s}", [(0, -0.04), (0.95, -0.04), (0.97, 0.0), (0.95, 0.04), (0, 0.04)], "c_yellow", seg=16,
                    loc=(s * 0.6, 0, 1.5), rot=(0, R(90), 0))
        coil = [(0, -0.6)]
        n = 4
        for k in range(n):  # hose rings: bumps along the axis
            z0 = -0.6 + 1.2 * k / n
            coil += [(0.85, z0 + 0.02), (0.9, z0 + 0.1), (0.85, z0 + 1.2 / n - 0.02)]
        coil += [(0, 0.6)]
        a.lathe("Coil", coil, "hose_green", seg=14, loc=(0, 0, 1.5), rot=(0, R(90), 0))
        a.lathe("Hub", [(0, -0.82), (0.16, -0.82), (0.16, 0.82), (0, 0.82)], "steel", seg=10, loc=(0, 0, 1.5), rot=(0, R(90), 0))
        a.tube("CrankArm", (0.84, 0, 1.5), (0.84, 0, 2.55), 0.05, 0.05, "steel", seg=6)
        a.tube("CrankGrip", (0.84, 0, 2.5), (1.2, 0, 2.5), 0.07, 0.07, "black", seg=8, cap_round=0.6)
        a.sweep("HoseOut", [(-0.3, -0.76, 1.3), (-0.3, -1.05, 0.7), (-0.2, -1.3, 0.12), (0.5, -1.9, 0.09), (1.4, -1.7, 0.09)], 0.07,
                "hose_green", res=3)
        a.tube("Nozzle", (1.4, -1.7, 0.09), (1.95, -1.58, 0.09), 0.1, 0.07, "brass", seg=8, cap_round=0.5)


def broom(lib, name="BroomA"):
    with lib.asset(name, CAT, "Box", notes="Corn broom, leaning ~7 deg toward +Y (back) so it rests on a wall. Bristles at the bottom.") as a:
        t = math.tan(R(7))
        L = 6.6
        a.tube("Pole", (0, 0.5 * t * 1.0, 0.9), (0, t * L, L), 0.075, 0.075, "teak", seg=8)
        # head: tilted block of bristles + binding
        q = (R(-7), 0, 0)
        hull(a, "Bristles", [(-0.55, -0.16, 0), (0.55, -0.16, 0), (-0.55, 0.16, 0), (0.55, 0.16, 0),
                             (-0.2, -0.14, 1.5), (0.2, -0.14, 1.5), (-0.2, 0.14, 1.5), (0.2, 0.14, 1.5)], "wicker", bev=0.04)
        for i, z in enumerate((0.55, 0.95, 1.3)):
            w = 0.55 - (0.55 - 0.22) * z / 1.5 + 0.015
            a.rbox(f"Bind{i}", (-w, -0.18 + 0.03 * i, z), (w, 0.18 - 0.03 * i, z + 0.08), "wood_dk" if i else "black", bev=0.02)


# ------------------------------------------------------------------ decor
def vase_a(lib, name="VaseA"):
    with lib.asset(name, CAT, "Hull", notes="Tall bottle vase, sage glaze. Shelves, tables, consoles.") as a:
        prof = smooth_profile([(0, 0), (0.28, 0), (0.46, 0.5), (0.5, 0.95), (0.34, 1.5), (0.17, 1.9), (0.17, 2.2),
                               (0.24, 2.32), (0.22, 2.34), (0.15, 2.28), (0.0, 2.24)], 2)
        a.lathe("Vase", prof, "ceramic_sage", seg=18)


def vase_b(lib, name="VaseB"):
    with lib.asset(name, CAT, "Hull", notes="Squat terracotta jug with a few flowers. Shelves, tables, consoles.") as a:
        prof = smooth_profile([(0, 0), (0.3, 0), (0.55, 0.2), (0.62, 0.55), (0.45, 0.95), (0.25, 1.1), (0.28, 1.2),
                               (0.22, 1.19), (0.0, 1.1)], 2)
        a.lathe("Vase", prof, "ceramic_terra", seg=18)
        for i, (dx, dy, tx, ty, h, sw) in enumerate(((0.0, 0.0, -0.3, 0.1, 1.55, "c_yellow"), (0.05, 0.0, 0.25, -0.1, 1.35, "fab_terra"),
                                                       (-0.05, 0.05, 0.0, 0.35, 1.25, "c_cream"))):
            a.tube(f"Stem{i}", (dx, dy, 1.0), (tx, ty, 1.0 + h), 0.025, 0.02, "leaf", seg=5)
            a.lathe(f"Bloom{i}", [(0, -0.07), (0.17, -0.02), (0.2, 0.04), (0.12, 0.1), (0, 0.11)], sw, seg=8, loc=(tx, ty, 1.0 + h + 0.03))
            a.lathe(f"Eye{i}", [(0, 0.04), (0.07, 0.04), (0.07, 0.13), (0, 0.14)], "wood_dk", seg=6, loc=(tx, ty, 1.0 + h + 0.03))
            a.tube(f"Leaf{i}", (tx * 0.4 + dx, ty * 0.4 + dy, 1.0 + h * 0.4), (tx * 0.4 + 0.3 * (1 if i % 2 else -1) + dx, ty * 0.4 + dy, 1.0 + h * 0.4 + 0.3), 0.07, 0.01, "leaf_lt", seg=5)


def candle_jar(lib, name="CandleA"):
    with lib.asset(name, CAT, "Hull", notes="Jar candle: cream wax in a glass jar, small neon flame (no light object).") as a:
        a.lathe("Jar", cyl(0.42, 0.75, 0.06, 2), "glass", seg=16)
        a.lathe("Wax", [(0, 0.04), (0.37, 0.04), (0.37, 0.52), (0, 0.5)], "c_cream", seg=16)
        a.tube("Wick", (0, 0, 0.5), (0, 0, 0.62), 0.012, 0.012, "black", seg=4)
        a.lathe("Flame", [(0, 0.6), (0.035, 0.67), (0.04, 0.72), (0.015, 0.8), (0, 0.84)], "bulb", seg=6)
        a.lathe("LidRing", [(0.38, 0.73), (0.44, 0.73), (0.44, 0.78), (0.38, 0.78)], "brass", seg=16)


def candle_taper(lib, name="CandleB"):
    with lib.asset(name, CAT, "Hull", notes="Taper candle in a brass holder.") as a:
        a.lathe("Holder", smooth_profile([(0, 0), (0.34, 0), (0.36, 0.06), (0.14, 0.15), (0.07, 0.35), (0.14, 0.55),
                                           (0.2, 0.62), (0.0, 0.6)], 2), "brass", seg=14)
        a.lathe("Candle", [(0, 0.5), (0.085, 0.5), (0.075, 1.8), (0, 1.82)], "c_cream", seg=10)
        a.lathe("Flame", [(0, 1.8), (0.035, 1.88), (0.04, 1.95), (0.015, 2.05), (0, 2.1)], "bulb", seg=6)


def book_stack(lib, name, books, stack_yaw=0.0):
    """books: list of (cover swatch, w, d, t, yaw deg, x offset)."""
    with lib.asset(name, CAT, "Box", notes="Loose stack of hardcover books for tables and consoles.") as a:
        z = 0.0
        for i, (sw, w, d, t, yaw, ox) in enumerate(books):
            ab = R(yaw)
            c, s = math.cos(ab), math.sin(ab)
            # build in book space (spine on -X side), then rotate about its own centre via rbox rot per piece:
            # simplest: a book is 4 rboxes (covers + spine + pages), each rotated about the book centre
            def piece(role, lo, hi, swatch, bev=0.0):
                cx, cy, cz = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2
                hx, hy, hz = (hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, (hi[2] - lo[2]) / 2
                wx, wy = ox + c * cx - s * cy, s * cx + c * cy
                return a.rbox(role, (wx - hx, wy - hy, cz - hz), (wx + hx, wy + hy, cz + hz), swatch, bev=bev, rot=(0, 0, ab))
            hw, hd = w / 2, d / 2
            cov = 0.035
            piece(f"CovB{i}", (-hw, -hd, z), (hw, hd, z + cov), sw, 0.01)
            piece(f"CovT{i}", (-hw, -hd, z + t - cov), (hw, hd, z + t), sw, 0.01)
            piece(f"Spine{i}", (-hw, -hd, z), (-hw + 0.07, hd, z + t), sw, 0.02)
            piece(f"Pages{i}", (-hw + 0.06, -hd + 0.05, z + cov), (hw - 0.04, hd - 0.05, z + t - cov), "paint_cr", 0.0)
            if t > 0.3:
                piece(f"Band{i}", (-hw - 0.004, -hd * 0.5, z + t * 0.45), (-hw + 0.08, hd * 0.5, z + t * 0.6), "brass", 0.0)
            z += t


def book_stack_a(lib, name="BookStackA"):
    book_stack(lib, name, [("c_blue", 1.3, 0.95, 0.24, 0, 0), ("c_red", 1.15, 0.85, 0.2, 14, 0.02),
                           ("c_green", 1.3, 0.95, 0.3, -8, -0.03), ("fab_terra", 0.95, 0.7, 0.16, 20, 0.04)])


def book_stack_b(lib, name="BookStackB"):
    book_stack(lib, name, [("walnut", 1.45, 1.05, 0.34, 0, 0), ("fab_terra", 1.25, 0.9, 0.22, -12, 0.0), ("c_yellow", 1.0, 0.75, 0.18, 10, 0.03)])


def towel_stack(lib, name="TowelStackA"):
    with lib.asset(name, CAT, "Box", notes="Three folded towels. Bathroom shelf, counter, bed end.") as a:
        z = 0.0
        for i, (sw, stripe, w, d, t) in enumerate((("fab_linen", "fab_blue_c", 1.6, 1.1, 0.3), ("fab_blue_c", "fab_linen", 1.5, 1.05, 0.28),
                                                   ("rug_cream", "fab_terra", 1.55, 1.1, 0.26))):
            yaw = (0, 5, -4)[i]
            a.rbox(f"Towel{i}", (-w / 2, -d / 2, z), (w / 2, d / 2, z + t), sw, bev=0.07, seg=2, rot=(0, 0, R(yaw)))
            a.rbox(f"Trim{i}", (-w / 2 + 0.15, -d / 2 - 0.012, z + t * 0.3), (w / 2 - 0.15, -d / 2 + 0.02, z + t * 0.6), stripe, bev=0.0, rot=(0, 0, R(yaw)))
            z += t - 0.02


def basket_round(lib, name="BasketA"):
    with lib.asset(name, CAT, "Hull", notes="Round wicker laundry basket with two cut-out handles. Utility, bedroom, bath.") as a:
        pts = [(0, 0), (0.85, 0)]
        n = 5
        for k in range(n):
            f0, f1 = k / n, (k + 0.5) / n
            r0 = 0.9 + 0.3 * f0
            pts += [(r0 + 0.02, 0.05 + 2.0 * f0 + 0.1), (r0 + 0.0, 0.05 + 2.0 * f1 + 0.1)]
        pts += [(1.2, 2.15), (1.28, 2.2), (1.28, 2.28), (1.14, 2.28), (1.08, 2.0), (0.9, 0.18), (0, 0.18)]
        a.lathe("Wall", pts, "wicker", seg=16)
        for s in (-1, 1):
            a.sweep(f"Handle{s}", [(s * 1.0, -0.2, 1.45), (s * 1.38, -0.2, 1.75), (s * 1.38, 0.2, 1.75), (s * 1.0, 0.2, 1.45)], 0.05, "wood_dk", res=3)
        # a heap of laundry in the basket
        a.lathe("CleanLaundry", smooth_profile([(0, 1.1), (1.0, 1.1), (1.06, 1.7), (0.85, 2.15), (0.4, 2.4), (0, 2.42)], 1),
                "fab_blue_c", seg=12)


def basket_square(lib, name="BasketB"):
    with lib.asset(name, CAT, "Box", notes="Low square woven basket (pantry potatoes, magazine / blanket basket).") as a:
        w, d, h = 1.5, 1.1, 0.95
        a.rbox("Body", (-w / 2, -d / 2, 0), (w / 2, d / 2, h), "wicker", bev=0.06, seg=1)
        for i in range(6):
            z = 0.15 + i * 0.13
            for s in (-1, 1):
                a.rbox(f"BandF{i}_{s}", (-w / 2 + 0.04, s * (d / 2 + 0.012) - 0.015, z), (w / 2 - 0.04, s * (d / 2 + 0.012) + 0.015, z + 0.07), "board_dk", bev=0.0)
                a.rbox(f"BandS{i}_{s}", (s * (w / 2 + 0.012) - 0.015, -d / 2 + 0.04, z), (s * (w / 2 + 0.012) + 0.015, d / 2 - 0.04, z + 0.07), "board_dk", bev=0.0)
        a.rbox("RimBand", (-w / 2 - 0.03, -d / 2 - 0.03, h - 0.12), (w / 2 + 0.03, d / 2 + 0.03, h + 0.02), "board", bev=0.025)
        a.rbox("Hollow", (-w / 2 + 0.1, -d / 2 + 0.1, h - 0.03), (w / 2 - 0.1, d / 2 - 0.1, h + 0.015), "wood_dk", bev=0.0)
        for s in (-1, 1):
            a.rbox(f"Grip{s}", (s * (w / 2) - 0.03 + s * 0.02, -0.28, h - 0.38), (s * (w / 2) + 0.03 + s * 0.02, 0.28, h - 0.22), "wood_dk", bev=0.02)


def mug(lib, name="MugA", sw="ceramic_terra"):
    with lib.asset(name, CAT, "Hull", notes="Coffee mug, handle toward +X.") as a:
        a.lathe("Mug", [(0, 0), (0.24, 0), (0.28, 0.04), (0.3, 0.1), (0.3, 0.56), (0.26, 0.56), (0.26, 0.12), (0, 0.12)], sw, seg=14)
        a.lathe("Coffee", [(0, 0.46), (0.26, 0.46), (0.26, 0.48), (0, 0.48)], "wood_dk", seg=12)
        a.sweep("Handle", [(0.28, 0, 0.48), (0.5, 0, 0.44), (0.5, 0, 0.18), (0.28, 0, 0.14)], 0.045, sw, res=3)


# ------------------------------------------------------------------ office clutter
def paper_stack(lib, name, sheets, notes):
    """sheets: list of (x offset, y offset, yaw deg); 0.03 thick each, 0.75 x 1.0, white/cream alternating."""
    with lib.asset(name, CAT, "Box", notes=notes) as a:
        z = 0.0
        for i, (ox, oy, yaw) in enumerate(sheets):
            a.rbox(f"Sheet{i}", (ox - 0.375, oy - 0.5, z), (ox + 0.375, oy + 0.5, z + 0.035),
                   "paint_w" if i % 2 == 0 else "paint_cr", bev=0.006, rot=(0, 0, R(yaw)))
            z += 0.03


def paper_stack_a(lib, name="PaperStackA"):
    paper_stack(lib, name, [(0, 0, 0), (0.01, -0.01, 0), (-0.01, 0.01, 0), (0.015, 0.0, 0), (0, -0.015, 0),
                            (-0.012, 0.008, 0), (0.008, 0.012, 0), (0, 0, 0), (0.01, -0.008, 0)],
                "Neat stack of printer paper (0.75 x 1.0 x ~0.3), sheets slightly offset. Desks, shelves.")


def paper_stack_b(lib, name="PaperStackB"):
    paper_stack(lib, name, [(0, 0, 0), (0.03, 0.02, 2), (-0.04, -0.02, -3), (0.0, 0.05, 4), (0.05, -0.03, -2),
                            (-0.03, 0.03, 7), (0.02, 0.0, -6), (-0.02, -0.03, 9), (0.04, 0.03, -8), (0.0, 0.0, 5)],
                "Messy stack of paper, several sheets askew (0.8 x 1.0 x ~0.3). Desks, shelves, floor.")


def binder_row(lib, name="BinderRowA"):
    with lib.asset(name, CAT, "Box", notes="Four upright ring binders, spines face -Y with paper labels. Shelf or desk. 1.2 x 0.85 x 1.0.") as a:
        w, d = 0.3, 0.85
        for i, (sw, h) in enumerate((("bind_navy", 1.0), ("bind_grey", 0.97), ("bind_red", 1.0), ("black", 0.95))):
            x0 = -0.6 + i * w
            a.rbox(f"Cover{i}", (x0 - 0.002, -d / 2, 0), (x0 + w + 0.002, d / 2 - 0.07, h), sw, bev=0.03, seg=1)
            a.rbox(f"Pages{i}", (x0 + 0.05, d / 2 - 0.12, 0.05), (x0 + w - 0.05, d / 2 - 0.01, h - 0.05), "paint_cr", bev=0.01)
            a.rbox(f"Label{i}", (x0 + 0.05, -d / 2 - 0.014, h * 0.42), (x0 + w - 0.05, -d / 2 + 0.01, h * 0.88), "paint_w", bev=0.0)
            a.rbox(f"Line{i}", (x0 + 0.09, -d / 2 - 0.02, h * 0.62), (x0 + w - 0.09, -d / 2 + 0.01, h * 0.68), sw if sw != "black" else "bind_grey", bev=0.0)
            a.rbox(f"Hole{i}", (x0 + 0.11, -d / 2 - 0.016, h * 0.14), (x0 + w - 0.11, -d / 2 + 0.01, h * 0.24), "steel_dk", bev=0.0)


def pen_cup(lib, name="PenCupA"):
    with lib.asset(name, CAT, "Hull", notes="Black wire-mesh pen cup holding pens and pencils. Desk prop.") as a:
        r, h = 0.3, 0.55
        a.lathe("Cup", [(0, 0), (r - 0.03, 0), (r, 0.03), (r + 0.015, h - 0.02), (r + 0.015, h), (r - 0.04, h), (r - 0.04, 0.07), (0, 0.07)],
                "blk_metal", seg=12)
        for i, z in enumerate((0.14, 0.3, h - 0.06)):
            a.lathe(f"Band{i}", [(r - 0.02, z), (r + 0.03, z), (r + 0.03, z + 0.04), (r - 0.02, z + 0.04)], "steel_dk", seg=12)
        pens = ((0.08, 0.0, -0.22, 0.1, 1.05, "pen_blue", 0), (-0.1, 0.06, 0.2, 0.16, 0.95, "pen_red", 0),
                (0.0, -0.1, 0.05, -0.28, 0.9, "pencil_y", 1), (-0.05, -0.04, -0.28, -0.12, 0.85, "pencil_y", 1),
                (0.12, 0.1, 0.25, 0.22, 0.8, "black", 0))
        for i, (bx, by, tx, ty, L, sw, pencil) in enumerate(pens):
            p0 = Vector((bx, by, 0.06))
            d = Vector((tx, ty, 1.0)).normalized()
            p1 = p0 + d * L
            a.tube(f"Pen{i}", p0, p1, 0.04, 0.04, sw, seg=5)
            tip = p1 + d * 0.14
            if pencil:
                a.tube(f"Tip{i}", p1 - d * 0.01, tip, 0.04, 0.012, "pencil_wood", seg=5)
            else:
                a.tube(f"Tip{i}", p1 - d * 0.01, tip, 0.04, 0.012, "steel", seg=5)
                a.tube(f"Clip{i}", p1 - d * 0.35, p1 - d * 0.02, 0.045, 0.045, "steel", seg=3)


def crumpled_paper(lib, name="CrumpledPaperA"):
    with lib.asset(name, CAT, "Hull", notes="Crumpled paper ball, trash pickup item (~0.3).") as a:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.15)
        for v in bm.verts:
            x, y, z = v.co
            n = (math.sin(x * 91 + y * 37) + math.sin(y * 53 - z * 29) + math.sin(z * 67 + x * 23)) / 3.0
            v.co *= 1.0 + 0.2 * n
        zmin = min(v.co.z for v in bm.verts)
        for v in bm.verts:
            v.co.z -= zmin
        a._finish("Ball", bm, "paint_w", smooth=False)


def coffee_cup(lib, name="CoffeeCupA"):
    with lib.asset(name, CAT, "Hull", notes="Disposable takeaway coffee cup with lid and card sleeve, trash pickup item (~0.3 x 0.5).") as a:
        a.lathe("Cup", [(0, 0), (0.1, 0), (0.115, 0.02), (0.145, 0.44), (0.158, 0.46), (0.14, 0.47), (0, 0.46)], "paint_w", seg=14)
        a.lathe("Sleeve", [(0.118, 0.13), (0.133, 0.13), (0.15, 0.33), (0.136, 0.33)], "cardboard", seg=14)
        a.lathe("Lid", [(0, 0.45), (0.165, 0.45), (0.17, 0.47), (0.15, 0.49), (0.1, 0.5), (0.08, 0.53), (0, 0.53)], "black", seg=14)
        a.rbox("Sip", (-0.04, 0.07, 0.505), (0.04, 0.11, 0.545), "bind_grey", bev=0.01)


def desk_tray(lib, name="DeskTrayA"):
    with lib.asset(name, CAT, "Box", notes="Two-tier letter tray with a few sheets. Desk prop, 1.3 x 1.0 x 0.8.") as a:
        w, d, t = 1.3, 1.0, 0.05
        a.rbox("SideL", (-w / 2, -d / 2, 0), (-w / 2 + t, d / 2, 0.8), "plastic_g", bev=0.02)
        a.rbox("SideR", (w / 2 - t, -d / 2, 0), (w / 2, d / 2, 0.8), "plastic_g", bev=0.02)
        for i, z in enumerate((0.0, 0.42)):
            a.rbox(f"Base{i}", (-w / 2, -d / 2, z), (w / 2, d / 2, z + t), "plastic_g", bev=0.02)
            a.rbox(f"Back{i}", (-w / 2, d / 2 - t, z), (w / 2, d / 2, z + 0.34), "plastic_g", bev=0.02)
            a.rbox(f"Lip{i}", (-w / 2, -d / 2, z), (w / 2, -d / 2 + t, z + 0.12), "plastic_g", bev=0.02)
        for i, (ox, oy, yaw) in enumerate(((0.0, 0.0, 0), (0.02, -0.02, 2), (-0.02, 0.0, -2))):
            a.rbox(f"Low{i}", (ox - 0.4, oy - 0.38, 0.05 + i * 0.03), (ox + 0.4, oy + 0.38, 0.085 + i * 0.03),
                   "paint_w" if i != 1 else "paint_cr", bev=0.006, rot=(0, 0, R(yaw)))
        for i, (ox, oy, yaw) in enumerate(((0.05, 0.0, 4), (-0.02, 0.03, -3))):
            a.rbox(f"Up{i}", (ox - 0.4, oy - 0.38, 0.47 + i * 0.03), (ox + 0.4, oy + 0.38, 0.505 + i * 0.03),
                   "paint_w" if i == 0 else "paint_cr", bev=0.006, rot=(0, 0, R(yaw)))


# ------------------------------------------------------------------ janitor
def wet_floor_sign(lib, name="WetFloorSignA", W=1.0, H=2.0, tilt=12.0, T=0.05):
    """Folding A-frame: each panel is a tapered moulded board (outline in local x / y, thickness along local z)
    stood up at +-tilt degrees from vertical; a hinge cap joins the tops."""
    L = (H - 0.08) / math.cos(R(tilt))      # panel length along its slope
    run = L * math.sin(R(tilt))
    tw, rc = 0.42, 0.13                     # top half width, top corner radius

    def half_w(y):
        return W / 2 - (W / 2 - tw) * min(1.0, y / (L - rc))

    outline = [(-W / 2 + 0.03, 0.0), (W / 2 - 0.03, 0.0), (W / 2, 0.03)]
    for i in range(4):                      # right top corner
        ang = R(90 * i / 3)
        outline.append((tw - rc + rc * math.cos(ang), L - rc + rc * math.sin(ang)))
    for i in range(4):                      # left top corner
        ang = R(90 + 90 * i / 3)
        outline.append((-tw + rc + rc * math.cos(ang), L - rc + rc * math.sin(ang)))
    outline.append((-W / 2, 0.03))
    hole = rrect(0.0, L - 0.24, 0.4, 0.12, 0.06, k=2)

    def place(ob, front):
        th = R(90 - tilt) if front else R(90 + tilt)
        yb = -(run + 0.035) if front else run + 0.035
        ob.rotation_euler = (th, 0, 0)
        ob.location = (0, yb, 0.02)
        return ob

    with lib.asset(name, CAT, "Box",
                   notes="Folding A-frame caution sign. WetFloorSignA_ArtFace = flat face on the front (-Y) panel for "
                         "the 'CAUTION WET FLOOR' text / icon (SurfaceGui on the face pointing -Y and slightly up).") as a:
        for front in (True, False):
            tag = "F" if front else "B"
            place(slab(a, f"Panel{tag}", "wfs_yellow", outline, -T / 2, T / 2, holes=[hole], bev=0.012), front)
            yb = -(run + 0.035) if front else run + 0.035
            a.rbox(f"Foot{tag}", (-W / 2 + 0.04, yb - 0.05, 0.0), (W / 2 - 0.04, yb + 0.05, 0.07), "rubber", bev=0.02)
        # flat art face on the front panel's outer side, inset from the tapered edges
        fy0, fy1, m = 0.22, L - 0.42, 0.07
        face = [(-half_w(fy0) + m, fy0), (half_w(fy0) - m, fy0), (half_w(fy1) - m, fy1), (-half_w(fy1) + m, fy1)]
        place(slab(a, "ArtFace", "wfs_yellow", face, T / 2 - 0.01, T / 2 + 0.012, bev=0.004), True)
        a.parts[-1]["keep"] = True
        # hinge cap joining the two tops (moulded carry handle)
        zt = L * math.cos(R(tilt)) + 0.02
        a.tube("Hinge", (-tw + 0.06, 0, zt), (tw - 0.06, 0, zt), 0.07, 0.07, "wfs_yellow", seg=8, cap_round=0.5)
        for s in (-1, 1):
            a.tube(f"Pin{s}", (s * (tw - 0.1), 0, zt), (s * (tw + 0.01), 0, zt), 0.04, 0.04, "black", seg=6)


# ------------------------------------------------------------------ Apt 3F (1.5 studs/ft)
PALETTE.update({
    "c3f_enamel_cr": ("E8DDBF", 0.3, 0.0, "SmoothPlastic", 0),    # cream enamelware, slightly yellowed
    "c3f_enamel_trim": ("2F3B33", 0.35, 0.0, "SmoothPlastic", 0),  # dark green enamel rim trim
    "c3f_bakelite": ("1C1B1A", 0.45, 0.0, "SmoothPlastic", 0),     # black bakelite handle / knob
    "c3f_basket": ("D6DAD6", 0.55, 0.0, "SmoothPlastic", 0),       # white plastic laundry basket, gone grey
    "c3f_denim": ("4D6584", 0.9, 0.0, "SmoothPlastic", 0),         # faded jeans
    "c3f_tee": ("A9ABA8", 0.9, 0.0, "SmoothPlastic", 0),           # heather grey tee
    "c3f_towel": ("A65A55", 0.92, 0.0, "SmoothPlastic", 0),        # faded maroon towel
    "c3f_shirt": ("D8CFA9", 0.9, 0.0, "SmoothPlastic", 0),         # yellowed white button shirt
})


def loft(a, role, rings, sw, cap0=True, cap1=True, smooth=True, sharp=None):
    """Bridge equal-length closed rings of 3D points (bottom to top), capped."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for l1, l2 in zip(vs, vs[1:]):
        for k in range(n):
            bm.faces.new((l1[k], l1[(k + 1) % n], l2[(k + 1) % n], l2[k]))
    if cap0:
        bm.faces.new(vs[0][::-1])
    if cap1:
        bm.faces.new(vs[-1])
    kw = {"sharp": sharp} if sharp is not None else {}
    return a._finish(role, bm, sw, smooth=smooth, **kw)


def rr_ring(w, d, r, z, segs=2):
    return [(x, y, z) for x, y in _rr(w, d, r, segs)]


def _rr(w, d, r, segs):
    r = max(0.004, min(r, 0.49 * w, 0.49 * d))
    pts = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180),
                       (w / 2 - r, -d / 2 + r, 270)):
        for k in range(segs + 1):
            ang = R(a0 + 90 * k / segs)
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def stovetop_kettle(lib, name="KettleStovetopA"):
    """Old cream enamel stovetop kettle with dark green rim trim, a low swan spout and a fixed black bakelite
    handle over the lid. ~0.95 dia body, 0.9 tall to the top of the handle. Spout -X, handle along X."""
    with lib.asset(name, CAT, "Hull",
                   notes="Apt 3F, 1.5 studs/ft: cream enamel stovetop kettle (dark green trim), black bakelite handle "
                         "and lid knob, spout toward -X. ~1.3 long x 0.95 x 0.9 tall. Sits on a range grate (pivot = "
                         "bottom centre).") as a:
        body = [(0, 0.0), (0.4, 0.0), (0.455, 0.025), (0.47, 0.1), (0.455, 0.22), (0.4, 0.35), (0.3, 0.45),
                (0.19, 0.5), (0.0, 0.5)]
        a.lathe("Body", body, "c3f_enamel_cr", seg=12)
        a.lathe("BaseRim", [(0.4, -0.0), (0.462, 0.0), (0.472, 0.07)], "c3f_enamel_trim", seg=12, closed=True)
        # lid: domed enamel, trim ring, bakelite knob
        a.lathe("Lid", [(0, 0.5), (0.215, 0.49), (0.22, 0.515), (0.15, 0.555), (0.0, 0.57)], "c3f_enamel_cr", seg=10)
        a.lathe("LidRim", [(0.205, 0.482), (0.236, 0.49), (0.226, 0.522)], "c3f_enamel_trim", seg=10, closed=True)
        a.lathe("Knob", [(0, 0.55), (0.055, 0.55), (0.07, 0.6), (0.06, 0.65), (0.0, 0.66)], "c3f_bakelite", seg=6)
        # spout: tapered tube from low on the body angled up, a steeper tip, dark trim ring at the mouth
        a.tube("Spout", (-0.3, 0, 0.16), (-0.58, 0, 0.42), 0.085, 0.055, "c3f_enamel_cr", seg=8)
        a.tube("SpoutTip", (-0.57, 0, 0.41), (-0.66, 0, 0.53), 0.056, 0.045, "c3f_enamel_cr", seg=6)
        a.lathe("SpoutLip", [(0.034, 0.0), (0.054, 0.0), (0.044, 0.03)], "c3f_enamel_trim", seg=6,
                closed=True, loc=(-0.655, 0, 0.522), rot=(0, R(-36.9), 0))
        # fixed handle: two steel posts rising from the shoulder, bakelite grip arching over the lid
        for s in (-1, 1):
            a.tube(f"Post{s}", (s * 0.29, 0, 0.43), (s * 0.245, 0, 0.82), 0.034, 0.026, "steel_dk", seg=6)
        bar(a, "Grip", [(-0.27, 0, 0.8), (-0.12, 0, 0.88), (0.12, 0, 0.88), (0.27, 0, 0.8)],
            [(0.085, 0.08), (0.095, 0.085), (0.095, 0.085), (0.085, 0.08)], "c3f_bakelite", hint=(0, 0, 1),
            corner=0.035, cseg=1, cap=0.0)


def _garment_slab(a, role, w, d, t, sw, loc, yaw=0.0, wav=0.0, surf=None):
    """A folded garment: rounded-rect slab with soft rolled sides and a wavy (crumpled) top, draped over the
    surface surf(x, y) -> z (sunk 0.04 into it) when given, else flat at loc z."""
    c, s = math.cos(R(yaw)), math.sin(R(yaw))
    out = []
    for ins, z in ((0.0, -0.07), (0.0, t * 0.35), (0.03, t * 0.85), (0.08, t)):
        ring = []
        for k, (x, y) in enumerate(_rr(w - 2 * ins, d - 2 * ins, min(0.08, d * 0.3), 1)):
            wx, wy = loc[0] + c * x - s * y, loc[1] + s * x + c * y
            zz = z + wav * math.sin(3.1 * x + 2.3 * y + k) * max(z, 0) / t
            zz += surf(wx, wy) if surf else loc[2]
            ring.append((wx, wy, zz))
        out.append(ring)
    return loft(a, role, out, sw, sharp=80)


def laundry_basket(lib, name="LaundryBasketA"):
    """Cheap white plastic laundry basket (tapered, slotted walls = vertical ribs between a solid base band and a
    rolled rim, hand-hold slots under the rim on the short ends) heaped with laundry: a crumpled pile of jeans,
    a folded tee and a folded towel on top, and a shirt sleeve hanging over the front rim."""
    L, D, H = 2.4, 1.6, 1.4
    bl, bd = 2.1, 1.32           # outer footprint at the bottom
    rim_lo = 1.22
    with lib.asset(name, CAT, "Hull",
                   notes="Apt 3F, 1.5 studs/ft: white plastic laundry basket 2.4 x 1.6 x 1.4 (rim), slotted walls and "
                         "hand-hold slots on the short ends, heaped with clothes rising ~0.5 above the rim (overall "
                         "~1.9 tall). Bedroom / bathroom floor. Pivot bottom centre.") as a:
        def wall_wh(z):
            f = z / H
            return bl + (L - bl) * f, bd + (D - bd) * f

        # base: solid tapered tray band 0..0.32 with a rolled bottom edge, floor inside
        rings = []
        for z, ins in ((0.0, 0.04), (0.035, 0.0), (0.32, 0.0), (0.32, 0.05), (0.08, 0.05)):
            w, d = wall_wh(z)
            rings.append(rr_ring(w - 2 * ins, d - 2 * ins, 0.22, z))
        loft(a, "Base", rings, "c3f_basket")
        # mid band and rim: rings of wall section (outer / inner) so they read as moulded bands
        def band(role, z0, z1, out=0.0, t=0.05):
            w0, d0 = wall_wh(z0)
            w1, d1 = wall_wh(z1)
            rs = [rr_ring(w0 + out, d0 + out, 0.24, z0), rr_ring(w1 + out, d1 + out, 0.24, z1),
                  rr_ring(w1 - 2 * t, d1 - 2 * t, 0.22, z1), rr_ring(w0 - 2 * t, d0 - 2 * t, 0.22, z0)]
            return loft(a, role, rs + [rs[0]], "c3f_basket", cap0=False, cap1=False)
        band("Mid", 0.74, 0.84)
        # rim: rolled lip, a little proud of the wall
        w0, d0 = wall_wh(rim_lo)
        rs = [rr_ring(w0 + 0.02, d0 + 0.02, 0.25, rim_lo), rr_ring(L + 0.06, D + 0.06, 0.27, H - 0.06),
              rr_ring(L + 0.04, D + 0.04, 0.27, H), rr_ring(L - 0.1, D - 0.1, 0.24, H),
              rr_ring(w0 - 0.1, d0 - 0.1, 0.22, rim_lo)]
        loft(a, "Rim", rs + [rs[0]], "c3f_basket", cap0=False, cap1=False)
        # ribs: slim posts on the tapered wall between base, mid band and rim (the gaps are the slots)
        def rib(role, x, y, nx, ny, z0, z1):
            pts = []
            for z in (z0, z1):
                w, d = wall_wh(z)
                px = x * w / L if nx == 0 else nx * w / 2
                py = y * d / D if ny == 0 else ny * d / 2
                tx, ty = (0.045, 0.0) if nx == 0 else (0.0, 0.045)
                ix, iy = -nx * 0.05, -ny * 0.05
                pts.append([(px - tx, py - ty, z), (px + tx, py + ty, z), (px + tx + ix, py + ty + iy, z),
                            (px - tx + ix, py - ty + iy, z)])
            return loft(a, role, pts, "c3f_basket", smooth=False)
        for z0, z1, tag in ((0.3, 0.76, "Lo"), (0.82, rim_lo + 0.02, "Hi")):
            for i in range(9):
                x = -0.9 + i * 0.225
                for s in (-1, 1):
                    rib(f"Rib{tag}L{i}{s}", x, 0, 0, s, z0, z1)
            for i in range(5):
                y = -0.5 + i * 0.25
                for s in (-1, 1):
                    if tag == "Hi" and abs(y) < 0.3:
                        continue                         # hand-hold slot under the rim on the short ends
                    rib(f"Rib{tag}S{i}{s}", 0, y, s, 0, z0, z1)
        # laundry heap: crumpled mound filling the basket, peaking above the rim (one height field, so the
        # garments on top can follow it)
        hw, hd = wall_wh(1.1)
        hw, hd = hw / 2 - 0.05, hd / 2 - 0.05

        def heap_z(x, y):
            X = x + 0.1
            f = min(1.0, math.hypot(X / hw, y / hd))
            th = math.atan2(y, X)
            bump = (0.06 * math.sin(3 * th + 8.5 * (1 - f)) + 0.04 * f * math.sin(5 * th - 5 * (1 - f))) * min(1, 3 * f)
            return 1.05 + 0.6 * (1 - f * f) ** 0.8 + bump * (0.4 + f)

        heap = []
        nr = 5
        for j in range(nr):
            f = 1 - j / nr
            heap.append([(x, y, heap_z(x, y)) for x, y in _rr(2 * hw * f, 2 * hd * f, 0.3 * f, 3)])
        heap.append([(x * 0.02 - 0.1, y * 0.02, heap_z(-0.1, 0) + 0.01) for x, y in _rr(2 * hw, 2 * hd, 0.3, 3)])
        bw, bdd = wall_wh(0.4)
        heap.insert(0, [(x, y, 0.4) for x, y in _rr(bw - 0.12, bdd - 0.12, 0.25, 3)])
        loft(a, "Heap", heap, "c3f_denim", sharp=55)
        # folded tee and towel on top, a shirt slumped over the front rim with a hanging sleeve
        _garment_slab(a, "Tee", 0.95, 0.7, 0.08, "c3f_tee", (0.45, 0.1, 0), yaw=-14, wav=0.02, surf=heap_z)
        _garment_slab(a, "Towel", 1.05, 0.55, 0.11, "c3f_towel", (-0.25, 0.2, 0), yaw=22, wav=0.02, surf=heap_z)
        sl = [(-0.55, -0.35, 1.5), (-0.62, -0.72, 1.44), (-0.66, -0.86, 1.3), (-0.7, -0.9, 1.02), (-0.74, -0.86, 0.82)]
        sl[0] = (sl[0][0], sl[0][1], heap_z(sl[0][0], sl[0][1]))
        bar(a, "Sleeve", sl, [(0.26, 0.08), (0.24, 0.08), (0.21, 0.075), (0.18, 0.07), (0.17, 0.07)], "c3f_shirt",
            hint=(0, -1, 1), corner=0.034, cseg=2, cap=0.0)
        bar(a, "Cuff", [sl[-1], (sl[-1][0] - 0.01, sl[-1][1] + 0.01, sl[-1][2] - 0.12)], (0.19, 0.085), "c3f_shirt",
            hint=(0, -1, 1), corner=0.035, cseg=2, cap=0.015)
        _garment_slab(a, "Shirt", 0.75, 0.55, 0.08, "c3f_shirt", (-0.5, -0.3, 0), yaw=-8, wav=0.03, surf=heap_z)


# ------------------------------------------------------------------ main
if __name__ == "__main__":
    lib = Library("gen_clutter")
    canister_set(lib)
    cutting_board(lib)
    knife_block(lib)
    coffee_maker(lib)
    toaster(lib)
    dish_rack(lib)
    kettle(lib)
    fruit_bowl(lib)
    storage_tub(lib, "StorageTubA", "tub_blue", "plastic_g")
    storage_tub(lib, "StorageTubB", "plastic_g", "c_yellow")
    box_closed(lib, "CardboardBoxA")
    box_open(lib, "CardboardBoxB")
    toolbox(lib, "ToolboxA", "c_red", accent="black")
    toolbox(lib, "ToolboxB", "c_yellow", w=2.6, d=1.0, h=1.1, accent="black")
    paint_can(lib, "PaintCanA", "cab_sage")
    paint_can(lib, "PaintCanB", "c_red")
    bucket(lib)
    step_ladder(lib)
    ladder(lib)
    hose_reel(lib)
    broom(lib)
    vase_a(lib)
    vase_b(lib)
    candle_jar(lib)
    candle_taper(lib)
    book_stack_a(lib)
    book_stack_b(lib)
    towel_stack(lib)
    basket_round(lib)
    basket_square(lib)
    mug(lib)
    paper_stack_a(lib)
    paper_stack_b(lib)
    binder_row(lib)
    pen_cup(lib)
    crumpled_paper(lib)
    coffee_cup(lib)
    desk_tray(lib)
    wet_floor_sign(lib)
    stovetop_kettle(lib)
    laundry_basket(lib)
    lib.finish()
