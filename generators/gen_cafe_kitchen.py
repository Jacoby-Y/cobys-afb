"""Coffee shop back of house (Big Boy Coffee): commercial prep, dish, storage and staff pieces.

Brief
- Small cafe kitchen: stainless, wire shelving, burlap bean sacks. Seen close up by a ~5 stud avatar.
- Work surfaces 4.2 tall, reach-ins 9, lockers 8, wire shelving 8. 1 ft = 1.5 studs. Front -Y.
  Wall-hung hand sink uses the "wall" pivot.
- Budgets: fixtures <= 3,000, stocked shelving <= 6,000, sacks <= 1,500.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R  # noqa: E402
from cafe_geo import boxes, h01, origins, text  # noqa: E402

lib = Library("gen_cafe_kitchen")
CAT = "CafeKitchen"


def legs(a, xs, ys, h, r=0.1):
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            a.tube(f"Leg{i}{j}", (x, y, 0), (x, y, h), r, r, "steel", seg=8)
            a.tube(f"Foot{i}{j}", (x, y, 0), (x, y, 0.18), r * 1.4, r * 1.2, "steel_dk", seg=8)


def faucet(a, role, x, y, z, reach, h):
    a.sweep(role, [(x, y, z), (x, y, z + h * 0.8), (x, y - reach * 0.35, z + h), (x, y - reach, z + h * 0.72)], 0.09, "chrome", res=5)


def basin(a, tag, x0, x1, y0, y1, z, depth=1.1, wall=0.08):
    """Open sink bowl whose rim is at z."""
    boxes(a, f"Bowl{tag}", "steel", [((x0, y0, z - depth), (x1, y1, z - depth + wall)), ((x0, y0, z - depth), (x0 + wall, y1, z)),
                                     ((x1 - wall, y0, z - depth), (x1, y1, z)), ((x0, y0, z - depth), (x1, y0 + wall, z)),
                                     ((x0, y1 - wall, z - depth), (x1, y1, z))])
    a.lathe(f"Drain{tag}", [(0, 0), (0.16, 0), (0.16, 0.03), (0, 0.03)], "steel_dk", seg=10,
            loc=((x0 + x1) / 2, (y0 + y1) / 2, z - depth + wall))


with lib.asset("ThreeCompSink", category=CAT) as a:
    legs(a, (-3.55, 3.55), (-1.15, 1.15), 3.2)
    for i in range(3):
        x0 = -3.6 + i * 2.4
        basin(a, i, x0 + 0.08, x0 + 2.32, -1.3, 0.95, 4.2)
    boxes(a, "Deck", "steel", [((-3.75, -1.45, 4.1), (3.75, -1.3, 4.3)), ((-3.75, 0.95, 4.1), (3.75, 1.45, 4.3)),
                               ((-3.75, -1.3, 4.1), (-3.52, 0.95, 4.3)), ((3.52, -1.3, 4.1), (3.75, 0.95, 4.3)),
                               ((-1.28, -1.3, 4.1), (-1.12, 0.95, 4.3)), ((1.12, -1.3, 4.1), (1.28, 0.95, 4.3))])
    a.rbox("Splash", (-3.75, 1.3, 4.3), (3.75, 1.45, 5.3), "steel", bev=0.03)
    a.rbox("Brace", (-3.55, -1.15, 1.2), (3.55, -1.05, 1.32), "steel_dk")
    for i, x in enumerate((-1.2, 1.2)):
        faucet(a, f"Faucet{i}", x, 1.12, 4.3, 1.3, 1.6)
        for s in (-0.35, 0.35):
            a.tube(f"Tap{i}{s}", (x + s, 1.12, 4.3), (x + s, 1.12, 4.6), 0.07, 0.1, "chrome", seg=8, cap_round=0.4)
    for i in range(3):
        a.lathe(f"Pan{i}", [(0, 0), (0.55, 0), (0.62, 0.35), (0.57, 0.35), (0.5, 0.06), (0, 0.06)], "steel_dk", seg=14,
                loc=(-2.4, -0.2 + 0.1 * i, 3.18 + 0.12 * i))

with lib.asset("CafeDishwasher", category=CAT) as a:
    a.rbox("Body", (-1.5, -1.45, 0.4), (1.5, 1.45, 4.0), "steel", bev=0.08)
    a.rbox("Top", (-1.55, -1.52, 4.0), (1.55, 1.5, 4.2), "steel", bev=0.05)
    a.rbox("Door", (-1.3, -1.56, 0.7), (1.3, -1.42, 3.1), "steel", bev=0.05)
    a.tube("Handle", (-1.0, -1.72, 2.85), (1.0, -1.72, 2.85), 0.08, 0.08, "chrome", seg=10)
    for x in (-0.95, 0.95):
        a.tube(f"HLeg{x}", (x, -1.72, 2.85), (x, -1.5, 2.85), 0.05, 0.05, "chrome", seg=6)
    a.rbox("Panel", (-1.3, -1.5, 3.3), (1.3, -1.43, 3.85), "panel_dk", bev=0.02)
    a.rbox("Light", (0.6, -1.53, 3.5), (1.0, -1.49, 3.68), "display")
    for x in (-1.25, 1.25):
        for y in (-1.2, 1.2):
            a.tube(f"Foot{x}{y}", (x, y, 0), (x, y, 0.42), 0.13, 0.13, "steel_dk", seg=8)


def reach_in(name, word, dark):
    with lib.asset(name, category=CAT) as a:
        a.rbox("Body", (-1.8, -1.6, 0.55), (1.8, 1.8, 8.9), "steel", bev=0.08)
        a.rbox("Door", (-1.66, -1.76, 0.75), (1.66, -1.58, 7.6), "steel", bev=0.07)
        a.rbox("Gasket", (-1.72, -1.64, 0.7), (1.72, -1.58, 7.65), "black")
        a.tube("Handle", (1.3, -1.98, 3.2), (1.3, -1.98, 6.0), 0.09, 0.09, "chrome", seg=10)
        for z in (3.35, 5.85):
            a.tube(f"HLeg{z}", (1.3, -1.98, z), (1.3, -1.72, z), 0.06, 0.06, "chrome", seg=6)
        a.rbox("Head", (-1.72, -1.68, 7.8), (1.72, -1.58, 8.75), dark, bev=0.03)
        text(a, "Word", word, 0.34, (-0.55, -1.7, 8.28), "porcelain", depth=0.04)
        a.rbox("Temp", (0.55, -1.71, 8.1), (1.35, -1.67, 8.45), "display")
        boxes(a, "Vent", "blk_metal", [((-1.4 + i * 0.35, -1.66, 0.62), (-1.2 + i * 0.35, -1.58, 0.72)) for i in range(8)])
        for x in (-1.55, 1.55):
            for y in (-1.3, 1.5):
                a.tube(f"Foot{x}{y}", (x, y, 0), (x, y, 0.58), 0.14, 0.14, "steel_dk", seg=8)


reach_in("ReachInFridgeA", "COOLER", "panel_dk")
reach_in("ReachInFreezerA", "FREEZER", "cab_navy")

with lib.asset("CafeHandSink", category=CAT, pivot="wall") as a:
    basin(a, "H", -1.0, 1.0, -1.45, -0.25, 1.5, depth=0.75)
    a.rbox("Deck", (-1.0, -0.3, 1.38), (1.0, 0.0, 1.5), "steel", bev=0.02)
    a.rbox("Splash", (-1.05, -0.1, 1.45), (1.05, 0.0, 2.6), "steel", bev=0.02)
    faucet(a, "Faucet", 0, -0.22, 1.5, 0.65, 0.85)
    a.tube("Trap", (0, -0.85, 0.8), (0, -0.85, 0.2), 0.12, 0.12, "steel_dk", seg=8)
    a.tube("Waste", (0, -0.85, 0.2), (0, -0.03, 0.2), 0.12, 0.12, "steel_dk", seg=8)
    for x in (-0.9, 0.9):
        a.tube(f"Bracket{x}", (x, -1.0, 0.85), (x, -0.05, 0.1), 0.07, 0.07, "steel", seg=6)

with lib.asset("SteelPrepTableA", category=CAT) as a:
    # long side runs along X
    a.rbox("Top", (-3.75, -1.85, 4.0), (3.75, 1.85, 4.2), "steel", bev=0.04)
    a.rbox("Under", (-3.55, -1.6, 1.2), (3.55, 1.6, 1.34), "steel", bev=0.02)
    legs(a, (-3.45, 0, 3.45), (-1.55, 1.55), 4.02)
    a.rbox("Board", (-2.8, -1.2, 4.2), (-0.8, 0.3, 4.36), "birch", bev=0.04)
    a.rbox("Blade", (-2.3, -0.75, 4.36), (-1.4, -0.55, 4.39), "chrome")
    a.rbox("Grip", (-1.4, -0.73, 4.36), (-0.9, -0.57, 4.46), "black", bev=0.03)
    a.lathe("Bowl", [(0, 0), (0.35, 0), (0.75, 0.55), (0.68, 0.55), (0.32, 0.07), (0, 0.07)], "steel", seg=18, loc=(1.0, 0.3, 4.2))
    for i in range(3):
        a.rbox(f"Sheet{i}", (1.4, -1.3, 4.2 + 0.1 * i), (3.3, -0.1, 4.31 + 0.1 * i), "steel_dk", bev=0.02)
    for i, x in enumerate((-2.5, -0.9, 0.8, 2.4)):
        sw = ("c_cream", "tub_blue", "c_cream", "kraft")[i]
        a.rbox(f"Tub{i}", (x - 0.65, -0.9, 1.34), (x + 0.65, 0.9, 2.5), sw, bev=0.15, seg=2)
        a.rbox(f"TubLid{i}", (x - 0.7, -0.95, 2.5), (x + 0.7, 0.95, 2.66), "plastic_g", bev=0.05)


def wire_frame(a, w, d, h, levels):
    h2, d2 = w / 2, d / 2
    for i, x in enumerate((-h2 + 0.08, h2 - 0.08)):
        for j, y in enumerate((-d2 + 0.08, d2 - 0.08)):
            a.tube(f"Post{i}{j}", (x, y, 0), (x, y, h), 0.08, 0.08, "chrome", seg=8)
    for k, z in enumerate(levels):
        boxes(a, f"Rim{k}", "steel", [((-h2, -d2, z - 0.1), (h2, -d2 + 0.08, z + 0.06)), ((-h2, d2 - 0.08, z - 0.1), (h2, d2, z + 0.06)),
                                      ((-h2, -d2, z - 0.1), (-h2 + 0.08, d2, z + 0.06)), ((h2 - 0.08, -d2, z - 0.1), (h2, d2, z + 0.06))])
        n = int(w / 0.28)
        boxes(a, f"Wires{k}", "steel", [((-h2 + 0.1 + i * (w - 0.2) / n, -d2, z), (-h2 + 0.14 + i * (w - 0.2) / n, d2, z + 0.04))
                                       for i in range(n)])


LEVELS = (0.5, 2.4, 4.3, 6.2)

with lib.asset("WireShelfCups", category=CAT) as a:
    wire_frame(a, 9.0, 2.2, 7.9, LEVELS)
    for i in range(12):  # sleeves of paper cups
        x = -4.0 + i * 0.72
        a.lathe(f"Sleeve{i}", [(0, 0), (0.22, 0), (0.3, 0.55), (0.3, 1.25 + 0.2 * h01(i, 1)), (0, 1.3 + 0.2 * h01(i, 1))],
                "caf_cream", seg=10, loc=(x, -0.15, 4.31))
    for i in range(6):
        x = -3.6 + i * 1.42
        for k in range(1 + int(h01(i, 3) * 2)):
            a.rbox(f"Case{i}{k}", (x - 0.62, -0.95, 2.41 + 0.78 * k), (x + 0.62, 0.9, 3.18 + 0.78 * k), "cardboard", bev=0.04)
            a.rbox(f"Tape{i}{k}", (x - 0.12, -0.97, 2.41 + 0.78 * k), (x + 0.12, -0.94, 3.18 + 0.78 * k), "kraft")
    for i in range(5):
        x = -3.5 + i * 1.75
        a.rbox(f"Bulk{i}", (x - 0.75, -0.95, 0.51), (x + 0.75, 0.9, 1.7 + 0.3 * h01(i, 4)), "cardboard_dk", bev=0.05)
    for i in range(10):
        a.lathe(f"Filters{i}", [(0, 0), (0.35, 0), (0.45, 0.3), (0, 0.32)], "paper_w", seg=10, loc=(-3.9 + i * 0.86, 0.0, 6.21))

with lib.asset("WireShelfSyrups", category=CAT) as a:
    wire_frame(a, 6.8, 2.2, 7.9, LEVELS)
    for k, z in enumerate((4.31, 6.21)):
        for i in range(9):
            x = -3.0 + i * 0.75
            sw = ("caf_pastry_dk", "caf_pastry", "caf_red", "c_cream")[(i // 2 + k) % 4]
            a.lathe(f"Syrup{k}{i}", [(0, 0), (0.26, 0), (0.28, 0.85), (0.1, 1.12), (0.09, 1.3), (0, 1.3)], sw, seg=10,
                    loc=(x, -0.2, z))
            a.lathe(f"Pump{k}{i}", [(0, 0), (0.12, 0), (0.1, 0.16), (0, 0.17)], "black", seg=8, loc=(x, -0.2, z + 1.3))
    for i in range(8):  # milk cartons
        x = -2.9 + i * 0.82
        a.rbox(f"Milk{i}", (x - 0.3, -0.55, 2.41), (x + 0.3, 0.05, 3.45), "bed_w", bev=0.04)
        a.rbox(f"Gable{i}", (x - 0.3, -0.55, 3.45), (x + 0.3, 0.05, 3.75), "bed_w", bev=0.04, taper=(1.0, 0.15))
        a.rbox(f"Band{i}", (x - 0.31, -0.56, 2.7), (x + 0.31, -0.5, 3.1), "c_blue" if i < 5 else "c_green")
    for i in range(3):
        a.rbox(f"Crate{i}", (-3.1 + i * 2.15, -0.95, 0.51), (-1.25 + i * 2.15, 0.9, 1.75), "tub_blue", bev=0.08)

with lib.asset("CoffeeBeanSackA", category=CAT, collision="Hull") as a:
    a.rbox("Sack", (-1.1, -0.8, 0), (1.1, 0.8, 1.9), "caf_burlap", bev=0.45, seg=3, cuts=4, bulge=(0.12, 0.2, 0.0),
           taper=(0.82, 0.62))
    a.rbox("Neck", (-0.6, -0.22, 1.8), (0.6, 0.22, 2.12), "caf_burlap", bev=0.12, seg=2, taper=(1.15, 0.7))
    a.sweep("Tie", [(-0.62, -0.25, 1.9), (0, -0.3, 1.88), (0.62, -0.25, 1.9)], 0.05, "twine", res=4)
    a.rbox("Print", (-0.6, -0.92, 0.6), (0.6, -0.78, 1.35), "caf_green", bev=0.02)
    text(a, "Word", "BEANS", 0.26, (0, -0.928, 0.98), "caf_cream", depth=0.03)

with lib.asset("CafeLockers", category=CAT) as a:
    a.rbox("Body", (-3.3, -0.9, 0.35), (3.3, 1.0, 7.9), "cab_navy", bev=0.05)
    a.rbox("Kick", (-3.2, -0.75, 0), (3.2, 0.9, 0.36), "black", bev=0.02)
    for i in range(4):
        x0 = -3.3 + i * 1.65
        a.rbox(f"Door{i}", (x0 + 0.06, -1.0, 0.45), (x0 + 1.59, -0.86, 7.8), "cab_navy", bev=0.04)
        boxes(a, f"Vent{i}", "black", [((x0 + 0.4, -1.02, 6.6 + 0.22 * k), (x0 + 1.25, -0.99, 6.7 + 0.22 * k)) for k in range(4)])
        a.rbox(f"Latch{i}", (x0 + 1.25, -1.1, 3.9), (x0 + 1.42, -0.98, 4.5), "chrome", bev=0.03)
        a.rbox(f"Name{i}", (x0 + 0.45, -1.02, 5.7), (x0 + 1.2, -0.99, 6.15), "paper_w")

with lib.asset("CafeDryingRack", category=CAT) as a:
    wire_frame(a, 2.9, 2.1, 6.4, (0.5, 2.4, 4.3, 6.2))
    for k, z in enumerate((2.44, 4.34)):
        boxes(a, f"Slot{k}", "steel", [((-1.45, y - 0.04, z - 0.03), (1.45, y + 0.04, z + 0.1)) for y in (-0.35, 0.35)])
        for i in range(6):
            a.lathe(f"Plate{k}{i}", [(0, 0), (0.7, 0), (0.78, 0.1), (0, 0.1)], "porcelain", seg=14,
                    loc=(-1.0 + i * 0.4, 0, z + 0.75), rot=(0, R(78), 0))
    for i in range(3):
        a.lathe(f"Jug{i}", [(0, 0), (0.32, 0), (0.36, 0.75), (0.3, 0.8), (0, 0.8)], "steel", seg=12, loc=(-0.85 + i * 0.85, 0, 0.54))
    for i in range(4):
        a.lathe(f"Cup{i}", [(0, 0.45), (0.2, 0.45), (0.27, 0), (0, 0)], "caf_cream", seg=10, loc=(-0.95 + i * 0.63, 0, 6.22))

origins(lib, os.path.join(lib.out, "origins.luau"))
lib.finish()
