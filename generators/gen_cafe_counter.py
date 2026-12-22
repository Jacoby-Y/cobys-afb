"""Coffee shop counter, bar and cafe pieces (Big Boy Coffee).

Brief
- Seen close up, from a ~5 stud avatar standing at the counter or walking past the tables.
  Neighbourhood cafe: walnut tops, dark green beadboard fronts, stainless and red machines, chalk menus.
- Front counter 4.2 tall x 3.4 deep, back bar 3.6 tall, bench seat 1.7. 1 ft = 1.5 studs.
- Front -Y. Counter-top items stand on z = 0 (the dresser lifts them onto the counter).
  Wall pieces (chalkboards, restroom sign) use the "wall" pivot.
- Budgets: counters <= 2,500, machines <= 4,000, small items <= 800, bench <= 6,000.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R  # noqa: E402
from cafe_geo import boxes, h01, origins, prism, text  # noqa: E402

lib = Library("gen_cafe_counter")
CAT = "CafeCounter"


def beadboard(a, x0, x1, y, z0, z1, swatch="caf_green"):
    """Vertical boards on a counter front at depth y (facing -Y)."""
    n = max(1, int(round((x1 - x0) / 0.55)))
    w = (x1 - x0) / n
    boxes(a, "Beads", swatch, [((x0 + i * w + 0.025, y - 0.07, z0), (x0 + (i + 1) * w - 0.025, y + 0.02, z1)) for i in range(n)])


def cup(a, role, x, y, z, swatch="caf_cream", r=0.2, h=0.34, handle=True):
    a.lathe(role, [(0, 0), (r * 0.72, 0), (r, h), (r * 0.9, h), (r * 0.68, 0.06), (0, 0.06)], swatch, seg=12, loc=(x, y, z))
    if handle:
        a.sweep(role + "H", [(x + r * 0.9, y, z + h * 0.8), (x + r * 1.6, y, z + h * 0.55), (x + r * 0.8, y, z + h * 0.25)],
                0.035, swatch, res=3)


def faucet(a, role, x, y, z, reach, h, swatch="chrome"):
    a.sweep(role, [(x, y, z), (x, y, z + h * 0.8), (x, y - reach * 0.35, z + h), (x, y - reach, z + h * 0.72)], 0.08, swatch, res=5)


# ------------------------------------------------------------------ front counter (two lengths around the case)
for name, w in (("CafeCounterShort", 5.7), ("CafeCounterLong", 10.35)):
    with lib.asset(name, category=CAT) as a:
        h = w / 2
        a.rbox("Carcass", (-h + 0.05, -1.45, 0.35), (h - 0.05, 1.3, 3.95), "walnut", bev=0.03)
        a.rbox("Kick", (-h + 0.2, -1.25, 0), (h - 0.2, 1.15, 0.36), "black", bev=0.02)
        beadboard(a, -h + 0.25, h - 0.25, -1.47, 0.55, 3.55)
        a.rbox("RailB", (-h + 0.05, -1.62, 0.35), (h - 0.05, -1.4, 0.6), "wood_dk", bev=0.04)
        a.rbox("RailT", (-h + 0.05, -1.62, 3.5), (h - 0.05, -1.4, 3.78), "wood_dk", bev=0.04)
        a.rbox("Top", (-h, -1.75, 3.95), (h, 1.7, 4.2), "teak", bev=0.07)
        for x in (-h + 0.8, h - 0.8):  # bag hooks under the lip
            a.tube(f"Hook{x:.1f}", (x, -1.45, 3.3), (x, -1.7, 3.3), 0.05, 0.05, "brass", seg=8)
        # barista side: two open shelves
        boxes(a, "Shelves", "birch", [((-h + 0.3, 1.0, z), (h - 0.3, 1.55, z + 0.1)) for z in (1.3, 2.6)])

# ------------------------------------------------------------------ pastry case
with lib.asset("CafePastryCase", category=CAT, notes="glass is CleanGlass") as a:
    a.rbox("Base", (-3.6, -1.5, 0.3), (3.6, 1.45, 2.5), "walnut", bev=0.05)
    a.rbox("Kick", (-3.45, -1.35, 0), (3.45, 1.3, 0.32), "black", bev=0.02)
    beadboard(a, -3.35, 3.35, -1.52, 0.55, 2.3)
    a.rbox("Deck", (-3.6, -1.6, 2.5), (3.6, 1.55, 2.72), "steel", bev=0.04)
    a.rbox("Shelf", (-3.45, -0.75, 3.75), (3.45, 1.35, 3.85), "steel", bev=0.02)
    a.rbox("Top", (-3.6, -0.75, 5.0), (3.6, 1.55, 5.18), "walnut", bev=0.05)
    for x in (-3.5, 3.5):
        a.rbox(f"PostB{x}", (x - 0.1, 1.3, 2.72), (x + 0.1, 1.5, 5.0), "chrome", bev=0.03)
        a.tube(f"PostF{x}", (x, -1.5, 2.72), (x, -0.68, 5.0), 0.07, 0.07, "chrome", seg=8)
        prism(a, f"CleanSide{'L' if x < 0 else 'R'}", [(x - 0.02, 2.72), (x + 0.02, 2.72), (x + 0.02, 5.0), (x - 0.02, 5.0)],
              -0.7, 1.35, "glass", collide=False)
    a.rbox("CleanFront", (-3.45, -1.13, 2.72), (3.45, -1.09, 5.08), "glass", rot=(R(-19.8), 0, 0))
    # stock: croissants, muffins, cookies, a cinnamon bun row, a cake
    for i in range(5):
        x = -3.0 + i * 0.72
        a.sweep(f"Croissant{i}", [(x - 0.26, -0.75, 2.84), (x, -0.95, 2.9), (x + 0.26, -0.75, 2.84)], 0.13, "caf_pastry", res=4)
        a.sweep(f"Croissant2{i}", [(x - 0.26, 0.1, 2.84), (x, -0.1, 2.9), (x + 0.26, 0.1, 2.84)], 0.13, "caf_pastry", res=4)
    for i in range(4):
        x = 0.85 + i * 0.75
        for y in (-0.8, 0.0):
            a.lathe(f"Wrap{i}{y}", [(0, 0), (0.2, 0), (0.27, 0.3), (0, 0.3)], "caf_cream", seg=10, loc=(x, y, 2.72))
            a.lathe(f"Muffin{i}{y}", [(0, 0.26), (0.33, 0.3), (0.3, 0.48), (0.16, 0.6), (0, 0.63)],
                    "caf_pastry_dk" if (i + int(y * 5)) % 2 else "caf_pastry", seg=10, loc=(x, y, 2.72))
    for i in range(6):
        x = -3.0 + i * 0.62
        for k in range(3):
            a.lathe(f"Cookie{i}_{k}", [(0, 0), (0.26, 0.01), (0.24, 0.08), (0, 0.1)], "caf_pastry", seg=10,
                    loc=(x + 0.03 * k, 0.3, 3.85 + 0.1 * k))
    a.lathe("CakeBody", [(0, 0), (0.75, 0), (0.75, 0.55), (0, 0.55)], "caf_pastry_dk", seg=20, loc=(1.9, 0.35, 3.85))
    a.lathe("CakeIce", [(0, 0.55), (0.78, 0.55), (0.76, 0.66), (0, 0.68)], "caf_icing", seg=20, loc=(1.9, 0.35, 3.85))

# ------------------------------------------------------------------ back bar
for name, w, fridge in (("CafeBackBar11", 11.1, False), ("CafeBackBar96", 9.6, True)):
    with lib.asset(name, category=CAT) as a:
        h = w / 2
        a.rbox("Carcass", (-h + 0.02, -1.25, 0.35), (h - 0.02, 1.4, 3.35), "walnut", bev=0.02)
        a.rbox("Kick", (-h + 0.1, -1.05, 0), (h - 0.1, 1.3, 0.36), "black", bev=0.02)
        a.rbox("Top", (-h, -1.45, 3.35), (h, 1.45, 3.6), "steel", bev=0.04)
        n = int(round(w / 1.85))
        dw = w / n
        for i in range(n):
            x0 = -h + i * dw
            if fridge and i in (1, 2):
                a.rbox(f"Fridge{i}", (x0 + 0.06, -1.38, 0.45), (x0 + dw - 0.06, -1.2, 3.25), "steel", bev=0.04)
                a.rbox(f"FGrip{i}", (x0 + 0.3, -1.52, 2.75), (x0 + dw - 0.3, -1.42, 2.88), "chrome", bev=0.03)
                for x in (x0 + 0.36, x0 + dw - 0.42):
                    a.rbox(f"FPost{i}{x:.2f}", (x, -1.45, 2.77), (x + 0.06, -1.36, 2.86), "chrome")
                continue
            a.rbox(f"Door{i}", (x0 + 0.06, -1.36, 0.45), (x0 + dw - 0.06, -1.22, 2.35), "caf_green", bev=0.04)
            a.rbox(f"Field{i}", (x0 + 0.28, -1.42, 0.68), (x0 + dw - 0.28, -1.33, 2.12), "caf_green", bev=0.05)
            a.rbox(f"Drawer{i}", (x0 + 0.06, -1.36, 2.45), (x0 + dw - 0.06, -1.22, 3.25), "caf_green", bev=0.04)
            for nm, z in (("Pull", 2.85), ("Knob", 2.0)):
                a.tube(f"{nm}{i}", (x0 + dw / 2 - 0.25, -1.45, z), (x0 + dw / 2 + 0.25, -1.45, z), 0.05, 0.05, "brass", seg=8)
                for s in (-0.18, 0.18):
                    a.tube(f"{nm}Leg{i}{s}", (x0 + dw / 2 + s, -1.45, z), (x0 + dw / 2 + s, -1.3, z), 0.035, 0.035, "brass", seg=6)
        a.rbox("Splash", (-h, 1.25, 3.6), (h, 1.45, 4.15), "tile", bev=0.02)
        for i in range(int(w / 0.9)):  # spare mugs along the splashback
            if h01(i, int(w)) < 0.3:
                cup(a, f"Mug{i}", -h + 0.5 + i * 0.9, 0.95, 3.6, "caf_cream" if i % 3 else "caf_green")

# ------------------------------------------------------------------ machines (stand on the counter)
with lib.asset("EspressoMachineA", category=CAT) as a:
    a.rbox("Body", (-2.3, -0.55, 0.55), (2.3, 1.0, 1.95), "caf_red", bev=0.18, seg=2)
    a.rbox("Cheek1", (-2.45, -0.65, 0.3), (-2.15, 1.05, 2.05), "steel", bev=0.1, seg=2)
    a.rbox("Cheek2", (2.15, -0.65, 0.3), (2.45, 1.05, 2.05), "steel", bev=0.1, seg=2)
    a.rbox("Base", (-2.3, -0.5, 0.15), (2.3, 1.0, 0.6), "steel", bev=0.05)
    a.rbox("Tray", (-2.1, -1.15, 0.2), (2.1, -0.5, 0.42), "steel", bev=0.04)
    boxes(a, "Grille", "blk_metal", [((-2.0 + i * 0.25, -1.1, 0.42), (-1.88 + i * 0.25, -0.55, 0.46)) for i in range(16)])
    for x in (-2.0, 2.0):
        a.tube(f"Foot{x}", (x, 0.6, 0), (x, 0.6, 0.2), 0.14, 0.14, "black", seg=8)
        a.tube(f"FootF{x}", (x, -0.3, 0), (x, -0.3, 0.2), 0.14, 0.14, "black", seg=8)
    for i, x in enumerate((-1.1, 1.1)):
        a.tube(f"Group{i}", (x, -0.75, 1.25), (x, -0.75, 1.6), 0.28, 0.28, "chrome", seg=16, cap_round=0.15)
        a.rbox(f"Neck{i}", (x - 0.16, -0.75, 1.35), (x + 0.16, -0.5, 1.55), "chrome", bev=0.04)
        a.tube(f"Porta{i}", (x, -0.75, 1.05), (x, -0.75, 1.27), 0.22, 0.24, "chrome", seg=14)
        a.tube(f"Handle{i}", (x, -0.9, 1.14), (x, -1.45, 1.0), 0.07, 0.09, "black", seg=8, cap_round=0.6)
        cup(a, f"Shot{i}", x, -0.8, 0.46, r=0.17, h=0.26, handle=False)
    for i, x in enumerate((-1.9, 1.9)):
        a.sweep(f"Wand{i}", [(x, -0.55, 1.6), (x, -0.95, 1.45), (x * 1.04, -1.05, 0.85)], 0.05, "chrome", res=4)
    for x in (-0.35, 0.35):
        a.tube(f"Gauge{x}", (x, -0.58, 1.5), (x, -0.64, 1.5), 0.2, 0.2, "chrome", seg=16)
        a.tube(f"Dial{x}", (x, -0.64, 1.5), (x, -0.66, 1.5), 0.16, 0.16, "porcelain", seg=16)
    text(a, "Brand", "BBC", 0.4, (0, -0.567, 1.05), "caf_cream", depth=0.05)
    boxes(a, "WarmRail", "chrome", [((-2.1, -0.5, 2.25), (2.1, -0.42, 2.33)), ((-2.1, 0.88, 2.25), (2.1, 0.96, 2.33)),
                                    ((-2.18, -0.5, 1.9), (-2.1, 0.96, 2.33)), ((2.1, -0.5, 1.9), (2.18, 0.96, 2.33))])
    for i in range(7):
        for k, y in enumerate((-0.1, 0.55)):
            a.lathe(f"Top{i}{k}", [(0, 0.34), (0.15, 0.34), (0.22, 0), (0.19, 0), (0.12, 0.29), (0, 0.29)], "porcelain", seg=10,
                    loc=(-1.7 + i * 0.56, y, 1.95))

with lib.asset("CoffeeGrinderA", category=CAT) as a:
    a.rbox("Body", (-0.45, -0.5, 0), (0.45, 0.55, 1.35), "blk_metal", bev=0.12, seg=2)
    a.rbox("Cradle", (-0.28, -0.75, 0.62), (0.28, -0.45, 0.72), "steel", bev=0.03)
    a.tube("Spout", (0, -0.55, 1.15), (0, -0.7, 0.98), 0.12, 0.09, "steel", seg=10)
    a.rbox("Tray", (-0.4, -0.85, 0), (0.4, -0.45, 0.1), "steel", bev=0.02)
    a.lathe("Collar", [(0, 0), (0.34, 0), (0.34, 0.16), (0, 0.16)], "chrome", seg=16, loc=(0, 0.05, 1.35))
    a.lathe("Beans", [(0, 0), (0.14, 0), (0.4, 0.4), (0.4, 0.55), (0, 0.62)], "caf_bean", seg=16, loc=(0, 0.05, 1.5))
    a.lathe("CleanHopper", [(0.17, 0), (0.45, 0.4), (0.45, 0.95), (0.4, 0.95), (0.4, 0.42), (0.14, 0.04)], "glass",
            seg=16, loc=(0, 0.05, 1.49), closed=True)
    a.lathe("Lid", [(0, 0), (0.47, 0), (0.45, 0.1), (0.1, 0.14), (0.08, 0.22), (0, 0.23)], "black", seg=16, loc=(0, 0.05, 2.43))

with lib.asset("BatchBrewerA", category=CAT) as a:
    a.rbox("Base", (-0.65, -0.65, 0), (0.65, 0.65, 0.18), "steel", bev=0.04)
    a.rbox("Back", (-0.65, 0.2, 0.18), (0.65, 0.65, 2.2), "steel", bev=0.06)
    a.rbox("Head", (-0.65, -0.65, 1.55), (0.65, 0.22, 2.2), "steel", bev=0.08, seg=2)
    a.lathe("Funnel", [(0, 0), (0.22, 0), (0.46, 0.4), (0, 0.4)], "black", seg=14, loc=(0, -0.2, 1.17))
    a.lathe("Coffee", [(0, 0), (0.34, 0), (0.4, 0.42), (0, 0.42)], "caf_bean", seg=16, loc=(0, -0.2, 0.2))
    a.lathe("CleanCarafe", [(0.36, 0), (0.45, 0.1), (0.46, 0.6), (0.3, 0.85), (0.33, 0.9), (0.27, 0.9), (0.25, 0.83),
                            (0.41, 0.58), (0.4, 0.12), (0.34, 0.03)], "glass", seg=16, loc=(0, -0.2, 0.18), closed=True)
    a.sweep("Grip", [(0.32, -0.3, 1.0), (0.72, -0.45, 0.85), (0.42, -0.35, 0.35)], 0.07, "black", res=4)
    a.rbox("Band", (-0.66, -0.66, 1.75), (0.66, -0.6, 1.95), "black", bev=0.01)
    a.tube("Button", (0.35, -0.66, 1.85), (0.35, -0.72, 1.85), 0.08, 0.08, "caf_red", seg=10)

with lib.asset("CoffeeUrnA", category=CAT) as a:
    a.lathe("Tank", [(0, 0.3), (0.55, 0.3), (0.55, 1.65), (0.45, 1.85), (0, 1.9)], "steel", seg=20)
    a.lathe("Ring", [(0.55, 0.45), (0.58, 0.45), (0.58, 0.6), (0.55, 0.6)], "chrome", seg=20, closed=True)
    a.lathe("Knob", [(0, 1.88), (0.14, 1.9), (0.1, 2.05), (0, 2.08)], "black", seg=10)
    for x in (-0.3, 0.3):
        for y in (-0.3, 0.3):
            a.tube(f"Leg{x}{y}", (x * 1.15, y * 1.15, 0), (x, y, 0.35), 0.08, 0.08, "black", seg=8)
    a.tube("Tap", (0, -0.5, 0.6), (0, -0.82, 0.6), 0.07, 0.07, "chrome", seg=8)
    a.tube("Spout", (0, -0.78, 0.62), (0, -0.78, 0.42), 0.055, 0.05, "chrome", seg=8)
    a.tube("Lever", (0, -0.7, 0.62), (0, -0.7, 0.95), 0.045, 0.07, "black", seg=8, cap_round=0.5)
    text(a, "Label", "DECAF", 0.24, (0, -0.57, 1.15), "black", depth=0.06)

with lib.asset("BarBlenderA", category=CAT) as a:
    a.rbox("Base", (-0.34, -0.34, 0), (0.34, 0.34, 0.6), "black", bev=0.1, seg=2, taper=(0.82, 0.82))
    a.tube("Dial", (0, -0.3, 0.28), (0, -0.38, 0.28), 0.09, 0.09, "chrome", seg=10)
    a.lathe("CleanJar", [(0.2, 0), (0.34, 0.95), (0.3, 0.95), (0.17, 0.06)], "glass", seg=4 * 3, loc=(0, 0, 0.6), closed=True)
    a.lathe("Lid", [(0, 0), (0.35, 0), (0.33, 0.13), (0.12, 0.15), (0.1, 0.25), (0, 0.25)], "black", seg=12, loc=(0, 0, 1.55))
    a.sweep("Handle", [(0.3, 0, 1.45), (0.55, 0, 1.3), (0.5, 0, 0.85), (0.25, 0, 0.72)], 0.06, "black", res=4)

with lib.asset("BarSinkA", category=CAT) as a:
    boxes(a, "Rim", "steel", [((-1.2, -0.9, 0), (1.2, -0.7, 0.08)), ((-1.2, 0.55, 0), (1.2, 0.9, 0.08)),
                              ((-1.2, -0.7, 0), (-1.0, 0.55, 0.08)), ((1.0, -0.7, 0), (1.2, 0.55, 0.08))])
    a.rbox("Basin", (-1.0, -0.7, 0), (1.0, 0.55, 0.025), "steel_dk")
    faucet(a, "Faucet", 0, 0.72, 0.05, 1.0, 1.3)
    a.tube("Tap", (0.45, 0.72, 0.08), (0.45, 0.72, 0.4), 0.06, 0.08, "chrome", seg=8, cap_round=0.4)

with lib.asset("TabletPosA", category=CAT) as a:
    a.rbox("Foot", (-0.45, -0.3, 0), (0.45, 0.4, 0.08), "steel", bev=0.03)
    a.tube("Stem", (0, 0.1, 0.05), (0, 0.0, 0.7), 0.09, 0.09, "steel", seg=10)
    a.rbox("Frame", (-0.8, -0.12, 0.55), (0.8, 0.02, 1.65), "black", bev=0.05, rot=(R(-18), 0, 0))
    a.rbox("Screen", (-0.7, -0.145, 0.65), (0.7, -0.1, 1.55), "display", rot=(R(-18), 0, 0))
    a.rbox("Reader", (0.95, -0.55, 0), (1.35, 0.0, 0.16), "black", bev=0.04)
    a.rbox("ReaderScr", (1.02, -0.35, 0.16), (1.28, -0.08, 0.175), "display")

with lib.asset("TipJarA", category=CAT) as a:
    a.lathe("CleanJar", [(0, 0), (0.3, 0), (0.34, 0.1), (0.34, 0.62), (0.26, 0.74), (0.28, 0.82), (0.23, 0.82),
                         (0.22, 0.72), (0.3, 0.6), (0.29, 0.06), (0, 0.06)], "glass", seg=16)
    for i in range(6):
        a.lathe(f"Coin{i}", [(0, 0), (0.09, 0), (0.09, 0.03), (0, 0.03)], "brass" if i % 2 else "steel", seg=10,
                loc=(0.14 * math.cos(i * 2.4), 0.14 * math.sin(i * 2.4), 0.06 + 0.02 * i))
    a.rbox("Bill", (-0.2, -0.04, 0.12), (0.02, 0.0, 0.55), "c_green", rot=(0, R(14), 0))
    a.rbox("Tag", (-0.3, -0.38, 0.25), (0.3, -0.34, 0.55), "caf_cream", bev=0.01)
    text(a, "Tips", "TIPS", 0.2, (0, -0.39, 0.4), "black", depth=0.02)

with lib.asset("PickupTrayA", category=CAT) as a:
    a.rbox("Board", (-1.3, -0.75, 0), (1.3, 0.75, 0.1), "teak", bev=0.03)
    for nm, lo, hi in (("F", (-1.3, -0.75, 0.1), (1.3, -0.65, 0.22)), ("B", (-1.3, 0.65, 0.1), (1.3, 0.75, 0.22))):
        a.rbox(nm, lo, hi, "teak", bev=0.02)
    for i, x in enumerate((-0.6, 0.45)):
        a.lathe(f"Cup{i}", [(0, 0), (0.22, 0), (0.3, 0.75), (0, 0.75)], "caf_cream", seg=12, loc=(x, -0.05 + 0.2 * i, 0.1))
        a.lathe(f"Sleeve{i}", [(0.245, 0.22), (0.262, 0.22), (0.295, 0.55), (0.278, 0.55)], "cardboard", seg=12,
                loc=(x, -0.05 + 0.2 * i, 0.1), closed=True)
        a.lathe(f"Lid{i}", [(0, 0), (0.33, 0), (0.31, 0.08), (0.2, 0.1), (0, 0.1)], "black", seg=12, loc=(x, -0.05 + 0.2 * i, 0.83))

with lib.asset("CakeStandA", category=CAT) as a:
    a.lathe("Stand", [(0, 0), (0.45, 0), (0.42, 0.08), (0.12, 0.14), (0.1, 0.45), (0.62, 0.55), (0.62, 0.62), (0, 0.62)],
            "porcelain", seg=18)
    a.lathe("Cake", [(0, 0), (0.45, 0), (0.45, 0.35), (0, 0.35)], "caf_pastry", seg=18, loc=(0, 0, 0.62))
    a.lathe("Ice", [(0, 0.35), (0.47, 0.33), (0.45, 0.45), (0, 0.47)], "caf_icing", seg=18, loc=(0, 0, 0.62))
    a.lathe("CleanDome", [(0.56, 0), (0.57, 0.45), (0.4, 0.72), (0.06, 0.82), (0.06, 0.78), (0.38, 0.69), (0.53, 0.44),
                          (0.53, 0)], "glass", seg=18, loc=(0, 0, 0.62), closed=True)
    a.lathe("Knob", [(0, 0), (0.08, 0), (0.1, 0.08), (0, 0.12)], "brass", seg=10, loc=(0, 0, 1.43))

with lib.asset("SugarJarA", category=CAT) as a:
    a.lathe("CleanJar", [(0, 0), (0.2, 0), (0.22, 0.5), (0.18, 0.5), (0.18, 0.05), (0, 0.05)], "glass", seg=12)
    a.lathe("Sugar", [(0, 0.05), (0.17, 0.05), (0.17, 0.34), (0, 0.38)], "caf_cream", seg=12)
    a.lathe("Lid", [(0, 0.5), (0.23, 0.5), (0.2, 0.6), (0.06, 0.64), (0.05, 0.72), (0, 0.72)], "steel", seg=12)

with lib.asset("CupStackA", category=CAT) as a:
    for i, (x, y, n) in enumerate(((-0.45, 0, 5), (0.1, 0.1, 3), (0.62, -0.05, 4))):
        for k in range(n):
            a.lathe(f"C{i}_{k}", [(0, 0.3), (0.16, 0.3), (0.23, 0), (0.25, 0), (0.18, 0.34), (0, 0.34)],
                    "porcelain", seg=10, loc=(x, y, k * 0.16))

# ------------------------------------------------------------------ wall pieces
def chalkboard(name, w, title, lines):
    with lib.asset(name, category=CAT, pivot="wall", collision="Box") as a:
        h = w / 2
        a.rbox("Board", (-h + 0.2, -0.12, 0.2), (h - 0.2, 0, 4.0), "caf_chalk")
        for nm, lo, hi in (("B", (-h, -0.24, 0), (h, 0, 0.22)), ("T", (-h, -0.24, 3.98), (h, 0, 4.2)),
                           ("L", (-h, -0.24, 0.22), (-h + 0.22, 0, 3.98)), ("R", (h - 0.22, -0.24, 0.22), (h, 0, 3.98))):
            a.rbox(nm, lo, hi, "walnut", bev=0.05)
        text(a, "Title", title, 0.62, (0, -0.128, 3.45), "caf_chalk_w", depth=0.03)
        a.rbox("Rule", (-h * 0.55, -0.128, 2.98), (h * 0.55, -0.12, 3.02), "caf_chalk_w")
        for i, (left, right) in enumerate(lines):
            z = 2.55 - i * 0.55
            text(a, f"L{i}", left, 0.36, (-h + 0.7, -0.128, z), "caf_chalk_w", depth=0.02, align="LEFT")
            text(a, f"R{i}", right, 0.36, (h - 0.7, -0.128, z), "c_yellow", depth=0.02, align="RIGHT")


chalkboard("MenuBoardDrinks", 10.2, "COFFEE", [("ESPRESSO", "3"), ("AMERICANO", "3.5"), ("FLAT WHITE", "4.5"), ("BIG BOY LATTE", "5")])
chalkboard("MenuBoardFood", 9.0, "FROM THE CASE", [("CROISSANT", "3.5"), ("MUFFIN", "3"), ("COOKIE", "2.5"), ("CINNAMON BUN", "4")])

with lib.asset("CafeRestroomSign", category=CAT, pivot="wall") as a:
    a.rbox("Plate", (-0.75, -0.1, 0), (0.75, 0, 1.1), "walnut", bev=0.05)
    text(a, "Word", "RESTROOM", 0.24, (0, -0.11, 0.3), "caf_cream", depth=0.04)
    for x in (-0.28, 0.28):
        a.tube(f"Head{x}", (x, -0.1, 0.85), (x, -0.15, 0.85), 0.11, 0.11, "caf_cream", seg=12)
    prism(a, "Skirt", [(-0.45, 0.48), (-0.11, 0.48), (-0.22, 0.72), (-0.34, 0.72)], -0.14, -0.09, "caf_cream")
    a.rbox("Torso", (0.17, -0.14, 0.48), (0.39, -0.09, 0.72), "caf_cream")

# ------------------------------------------------------------------ floor pieces
with lib.asset("CafeMilkStation", category=CAT) as a:
    a.rbox("Cabinet", (-2.75, -1.2, 0.3), (2.75, 1.25, 3.35), "walnut", bev=0.04)
    a.rbox("Kick", (-2.6, -1.0, 0), (2.6, 1.15, 0.32), "black", bev=0.02)
    a.rbox("Top", (-2.85, -1.32, 3.35), (2.85, 1.32, 3.58), "quartz", bev=0.04)
    for i in range(3):
        x0 = -2.65 + i * 1.78
        a.rbox(f"Door{i}", (x0, -1.3, 0.45), (x0 + 1.7, -1.18, 3.2), "caf_green", bev=0.05)
        a.tube(f"Knob{i}", (x0 + 1.45, -1.3, 2.4), (x0 + 1.45, -1.45, 2.4), 0.08, 0.1, "brass", seg=10, cap_round=0.4)
    a.rbox("Splash", (-2.85, 1.16, 3.58), (2.85, 1.32, 4.3), "walnut", bev=0.02)
    for i, (x, word) in enumerate(((-2.0, "MILK"), (-1.1, "OAT"))):
        a.lathe(f"Carafe{i}", [(0, 0), (0.33, 0), (0.36, 0.9), (0.26, 1.15), (0, 1.18)], "steel", seg=14, loc=(x, 0.3, 3.58))
        a.lathe(f"Cap{i}", [(0, 0), (0.2, 0), (0.17, 0.18), (0, 0.2)], "black", seg=10, loc=(x, 0.3, 4.74))
        a.sweep(f"CHandle{i}", [(x, 0.6, 4.6), (x, 0.82, 4.4), (x, 0.66, 3.9)], 0.05, "black", res=3)
        text(a, f"Word{i}", word, 0.17, (x, -0.07, 4.05), "black", depth=0.04)
    a.lathe("LidCup", [(0, 0), (0.3, 0), (0.3, 0.7), (0.27, 0.7), (0.27, 0.05), (0, 0.05)], "steel", seg=12, loc=(0.0, 0.3, 3.58))
    for k in range(9):
        a.lathe(f"Stirrer{k}", [(0, 0), (0.03, 0), (0.03, 1.0), (0, 1.0)], "birch", seg=5,
                loc=(0.14 * math.cos(k * 2.4), 0.3 + 0.14 * math.sin(k * 2.4), 3.62))
    for k in range(6):
        a.lathe(f"LidS{k}", [(0, 0), (0.27, 0), (0.25, 0.07), (0, 0.08)], "black", seg=10, loc=(0.85, 0.2, 3.58 + 0.072 * k))
    a.rbox("Napkins", (1.45, -0.1, 3.58), (2.35, 0.75, 4.15), "blk_metal", bev=0.03)
    a.rbox("Napkin", (1.53, -0.14, 3.75), (2.27, -0.08, 4.05), "bed_w", bev=0.01)

with lib.asset("CafeTrashCabinet", category=CAT) as a:
    a.rbox("Cabinet", (-2.1, -1.25, 0), (2.1, 1.25, 3.7), "walnut", bev=0.05)
    a.rbox("Top", (-2.2, -1.35, 3.7), (2.2, 1.35, 3.95), "teak", bev=0.05)
    for i, (x, word) in enumerate(((-1.03, "TRASH"), (1.03, "RECYCLE"))):
        a.rbox(f"Door{i}", (x - 0.92, -1.33, 0.25), (x + 0.92, -1.22, 2.45), "caf_green", bev=0.05)
        a.rbox(f"Slot{i}", (x - 0.7, -1.29, 2.75), (x + 0.7, -1.23, 3.4), "black", bev=0.02)
        a.rbox(f"Flap{i}", (x - 0.62, -1.34, 3.05), (x + 0.62, -1.3, 3.36), "steel", bev=0.01)
        text(a, f"Word{i}", word, 0.3, (x, -1.35, 2.1), "caf_cream", depth=0.04)

with lib.asset("BanquetteBenchA", category=CAT) as a:
    W = 7.65
    a.rbox("Plinth", (-W, -1.0, 0), (W, 1.2, 1.1), "walnut", bev=0.05)
    a.rbox("BackBoard", (-W, 0.85, 1.1), (W, 1.3, 4.3), "walnut", bev=0.04)
    a.rbox("Cap", (-W - 0.08, 0.6, 4.3), (W + 0.08, 1.35, 4.55), "wood_dk", bev=0.07)
    for i in range(3):
        x0 = -W + i * (2 * W / 3)
        a.rbox(f"CleanSeat{i}", (x0 + 0.04, -1.25, 1.1), (x0 + 2 * W / 3 - 0.04, 0.85, 1.75), "leather",
               bev=0.2, seg=2, cuts=3, bulge=(0, 0, 0.12))
    for i in range(10):
        x0 = -W + i * (2 * W / 10)
        a.rbox(f"Tuft{i}", (x0 + 0.03, 0.45, 1.75), (x0 + 2 * W / 10 - 0.03, 0.95, 4.2), "leather",
               bev=0.18, seg=2, cuts=2, bulge=(0, 0.3, 0))
    for i in range(9):
        x = -W + (i + 1) * (2 * W / 10)
        for z in (2.5, 3.4):
            a.tube(f"Button{i}{z}", (x, 0.56, z), (x, 0.42, z), 0.08, 0.06, "brass", seg=8)

with lib.asset("RetailShelfA", category=CAT) as a:
    for x in (-3.15, 3.0):
        a.rbox(f"Side{x}", (x, -0.8, 0), (x + 0.15, 0.85, 6.4), "walnut", bev=0.03)
    a.rbox("BackPanel", (-3.0, 0.72, 0.2), (3.0, 0.85, 6.4), "wood_dk")
    for k, z in enumerate((0.3, 1.9, 3.4, 4.9)):
        a.rbox(f"Shelf{k}", (-3.0, -0.8, z), (3.0, 0.75, z + 0.14), "teak", bev=0.03)
    for k, z in enumerate((2.04, 3.54)):  # bean bags
        for i in range(5):
            x = -2.35 + i * 1.15
            sw = ("caf_burlap", "caf_green", "caf_red")[(i + k) % 3]
            a.rbox(f"Bag{k}{i}", (x - 0.4, -0.45, z), (x + 0.4, 0.2, z + 1.0), sw, bev=0.12, seg=2, taper=(0.9, 0.55))
            a.rbox(f"Label{k}{i}", (x - 0.25, -0.5, z + 0.25), (x + 0.25, -0.4, z + 0.62), "caf_cream", bev=0.01)
    for i in range(6):
        cup(a, f"Mug{i}", -2.45 + i * 0.95, -0.25, 5.04, "caf_cream" if i % 2 else "caf_green", r=0.27, h=0.52)
    for i in range(3):
        a.rbox(f"Box{i}", (-2.7 + i * 2.0, -0.55, 0.44), (-1.3 + i * 2.0, 0.5, 1.4), "kraft", bev=0.04)
    a.rbox("Header", (-2.2, -0.86, 5.9), (2.2, -0.76, 6.35), "caf_green", bev=0.02)
    for x in (-2.1, 2.1):
        a.rbox(f"HeaderArm{x}", (x - 0.05, -0.8, 6.05), (x + 0.05, 0.75, 6.15), "walnut")
    text(a, "HeaderText", "TAKE SOME HOME", 0.28, (0, -0.87, 6.12), "caf_cream", depth=0.03)

with lib.asset("AFrameSignA", category=CAT) as a:
    for s, tag in ((-1, "F"), (1, "B")):
        a.rbox(f"Panel{tag}", (-0.85, s * 0.36 - 0.06, 0.02), (0.85, s * 0.36 + 0.06, 3.15), "walnut", bev=0.04,
               rot=(R(s * 12), 0, 0))
    a.rbox("Slate", (-0.68, -0.445, 0.5), (0.68, -0.395, 2.85), "caf_chalk", rot=(R(-12), 0, 0))
    a.tube("Hinge", (-0.8, 0, 3.15), (0.8, 0, 3.15), 0.07, 0.07, "blk_metal", seg=8)
    for i, (word, size) in enumerate((("TODAY", 0.34), ("BIG BOY", 0.3), ("BLEND", 0.34), ("HOT + FRESH", 0.17))):
        z = 2.45 - i * 0.48
        y = -0.4445 + (z - 1.68) / math.cos(R(12)) * math.sin(R(12))  # the slate's front face at this height
        text(a, f"W{i}", word, size, (0, y - 0.012 * math.cos(R(12)), z + 0.012 * math.sin(R(12))), "caf_chalk_w",
             depth=0.04, tilt=R(-12))
    a.tube("Chain", (-0.75, -0.52, 0.9), (-0.75, 0.52, 0.9), 0.03, 0.03, "blk_metal", seg=6)

with lib.asset("CafeDoormatA", category=CAT) as a:
    a.rbox("Mat", (-2.4, -1.2, 0), (2.4, 1.2, 0.08), "rubber", bev=0.03)
    a.rbox("CleanCoir", (-2.15, -0.95, 0.06), (2.15, 0.95, 0.12), "kraft", bev=0.02)

with lib.asset("CafeSwingDoor", category=CAT, notes="kitchen door with a porthole") as a:
    a.rbox("Leaf", (-2.15, -0.14, 0.1), (2.15, 0.14, 9.85), "caf_green", bev=0.06)
    for y in (-1, 1):
        a.rbox(f"Kick{y}", (-1.9, 0.15 * y - 0.03, 0.3), (1.9, 0.15 * y + 0.03, 2.2), "steel", bev=0.02)
        a.rbox(f"Push{y}", (1.0, 0.15 * y - 0.03, 4.0), (1.75, 0.15 * y + 0.03, 6.0), "steel", bev=0.02)
        a.tube(f"Ring{y}", (0, 0.13 * y, 7.3), (0, 0.21 * y, 7.3), 0.85, 0.85, "steel", seg=24)
        a.tube(f"Port{y}", (0, 0.19 * y, 7.3), (0, 0.23 * y, 7.3), 0.62, 0.62, "screen", seg=24)
    text(a, "Staff", "STAFF ONLY", 0.34, (0, -0.16, 8.8), "caf_cream", depth=0.04)

with lib.asset("SplinterPileA", category="Debris", collision="Box") as a:
    for i in range(14):
        ang, ln = h01(i, 1) * math.tau, 0.7 + 1.5 * h01(i, 2)
        x, y = (h01(i, 3) - 0.5) * 2.4, (h01(i, 4) - 0.5) * 2.0
        dx, dy = math.cos(ang) * ln / 2, math.sin(ang) * ln / 2
        sw = ("caf_green", "walnut", "teak", "birch")[i % 4]
        a.tube(f"S{i}", (x - dx, y - dy, 0.09), (x + dx, y + dy, 0.09 + 0.2 * h01(i, 5)), 0.09, 0.015, sw, seg=4)

origins(lib, os.path.join(lib.out, "origins.luau"))
lib.finish()
