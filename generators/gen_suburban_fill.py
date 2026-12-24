"""Suburban House fill: contents for shelves, rails and hooks that stood empty or repeated (map audit 2026-12-24).

Style A, 1 unit = 1 stud, front = -Y. Made to fit existing library pieces:
- HangingClothesA / B: garments on wire hangers for one ClosetRailA rod (rod along X; the hook crest sits on it).
- FoldedClothesA / B: two stacks of folded knitwear (shelf, 1.6 deep).
- ClosetShoesA / B: two pairs of shoes for one bay of ShoeRackA (reuses the shoes of gen_walkup_fixtures).
- PegboardToolsA: hammer, handsaw, wrench, cord, pliers and tape on the six hooks of PegboardA (same coordinates).
- PantryCansA, PantryBoxesA, PantryJarsA, PantryBottlesA: one PantryShelfA half-shelf each (<= 2.3 wide, 1.2 high).
- RunnerPlain12x3p5 / RunnerPlain20x3p2: the two house runners without the saw-tooth fringe.
"""

import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R  # noqa: E402
from palette import PALETTE  # noqa: E402
import gen_clutter  # noqa: E402,F401  (registers c_red, c_blue, c_green, c_yellow, c_cream, orange)
from gen_soft import rug, towel  # noqa: E402
from gen_walkup_fixtures import shoe_pair  # noqa: E402



# ------------------------------------------------------------------ clothes
def loft(a, role, rings, sw, sharp=50):
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for r0, r1 in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(vs[0])
    bm.faces.new(vs[-1][::-1])
    return a._finish(role, bm, sw, sharp=sharp)


def cloth_ring(x, cy, z, w, t, n=14, fold=0.0, ph=0.0, hem=0.0):
    """Flattened oval in the hanger plane (width along Y, thickness along X) with soft vertical folds."""
    out = []
    for i in range(n):
        th = math.tau * i / n
        c, s = math.cos(th), math.sin(th)
        yy = w * math.copysign(abs(c) ** 0.8, c)
        xx = t * math.copysign(abs(s) ** 0.8, s) * (1 + fold * math.cos(5 * c * 1.6 + ph))
        out.append((x + xx, cy + yy, z + hem * math.cos(3 * c + ph)))
    return out


def hanger(a, i, x):
    # hook over the rod (rod radius 0.06 at z = 0), neck, then the shoulder wire inside the garment
    pts = [(x, 0.085 * math.cos(t), 0.085 * math.sin(t)) for t in (R(-35), R(20), R(75), R(130), R(185))]
    pts = [(x, 0.0, -0.36), (x, 0.0, -0.2), (x, 0.045, -0.11)] + pts
    a.sweep(f"Hook{i}", pts, 0.014, "chrome", res=2)


#            half widths (y) per level z, and half thickness
CUTS = {
    "shirt": dict(lv=[(-0.27, 0.13, 0.07), (-0.33, 0.24, 0.10), (-0.5, 0.6, 0.12), (-0.8, 0.55, 0.13), (-1.35, 0.52, 0.12),
                      (-1.95, 0.55, 0.13)], sleeve=1.25),
    "tee": dict(lv=[(-0.27, 0.15, 0.06), (-0.33, 0.25, 0.09), (-0.48, 0.6, 0.11), (-0.8, 0.53, 0.12), (-1.3, 0.52, 0.11),
                    (-1.7, 0.53, 0.12)], sleeve=0.5),
    "coat": dict(lv=[(-0.25, 0.16, 0.12), (-0.33, 0.28, 0.16), (-0.52, 0.66, 0.18), (-0.9, 0.6, 0.18), (-1.6, 0.58, 0.17),
                     (-2.45, 0.64, 0.19)], sleeve=1.5),
    "dress": dict(lv=[(-0.3, 0.2, 0.06), (-0.36, 0.32, 0.09), (-0.5, 0.5, 0.11), (-0.85, 0.44, 0.12), (-1.3, 0.35, 0.10),
                      (-1.9, 0.52, 0.14), (-2.65, 0.7, 0.17)], sleeve=0),
}


def garment(a, i, x, kind, sw, trim=None):
    hanger(a, i, x)
    if kind == "trousers":
        # folded in half over the hanger bar: a front and a back drop joined by a rounded fold
        prof = []
        for t in range(7):
            ang = math.pi * t / 6
            prof.append((0.1 * math.cos(ang), -0.36 + 0.09 * math.sin(ang)))
        outer = [(0.12, -1.75)] + prof + [(-0.12, -1.62)]
        inner = [(-0.015, -1.62), (-0.015, -0.6), (0.015, -0.6), (0.015, -1.75)]
        sec = outer + inner
        loft(a, f"Trousers{i}", [[(x + px, y, pz) for px, pz in sec] for y in (-0.42, -0.2, 0.2, 0.42)], sw)
        a.tube(f"Bar{i}", (x, -0.55, -0.36), (x, 0.55, -0.36), 0.02, 0.02, "chrome", seg=6)
        a.tube(f"ArmL{i}", (x, 0, -0.2), (x, -0.55, -0.36), 0.016, 0.016, "chrome", seg=6)
        a.tube(f"ArmR{i}", (x, 0, -0.2), (x, 0.55, -0.36), 0.016, 0.016, "chrome", seg=6)
        return
    c = CUTS[kind]
    n = len(c["lv"])
    rings = [cloth_ring(x, 0, z, w, t, fold=0.28 * k / (n - 1), ph=i * 1.7, hem=0.02 if k == n - 1 else 0)
             for k, (z, w, t) in enumerate(c["lv"])]
    loft(a, f"Body{i}", rings, sw)
    if c["sleeve"]:
        L = c["sleeve"]
        t = c["lv"][2][2]
        for s in (-1, 1):
            z0 = c["lv"][2][0]
            lv = [(0.0, 0.5, 0.07, t * 0.6), (0.09, 0.57, 0.12, t * 0.85), (0.3, 0.63, 0.14, t * 0.9), (0.6, 0.67, 0.125, t * 0.85),
                  (1.0, 0.69, 0.115, t * 0.75)]
            loft(a, f"Sleeve{i}{s}", [cloth_ring(x, s * cy, z0 + 0.03 - L * f, w, tt, n=8, fold=0.12, ph=i)
                                      for f, cy, w, tt in lv], sw)
            if trim:
                loft(a, f"Cuff{i}{s}", [cloth_ring(x, s * 0.69, z0 + 0.03 - L * f, 0.128, t * 0.82, n=8)
                                        for f in (0.93, 1.02)], trim)
    # collar: a folded band standing round the neck
    if trim:
        z, w, t = c["lv"][0]
        loft(a, f"Collar{i}", [cloth_ring(x, 0, z - 0.05, w + 0.09, t + 0.04, n=10),
                               cloth_ring(x, 0, z + 0.07, w + 0.015, t + 0.015, n=10)], trim)


def clothes(lib, name, items):
    with lib.asset(name, "Decor", "Box",
                   notes="Garments for one ClosetRailA rod; garment planes face along the rod (X). Rod centre is 0.1 below "
                         "the top of the model.") as a:
        for i, it in enumerate(items):
            garment(a, i, *it)


def folded(lib, name, stacks):
    with lib.asset(name, "Decor", "Box", notes="Two stacks of folded knitwear for a closet shelf.") as a:
        k = 0
        for x, cols in stacks:
            z = 0.0
            for j, sw in enumerate(cols):
                h = 0.19 + 0.02 * ((j + k) % 2)
                L = 1.16 - 0.03 * j
                # towel() rolls toward -Y: the fold faces the room
                o = towel(a, f"Fold{k}", L, 1.12 - 0.02 * j, h, z, sw, rot=R((-2.5, 1.5, 3.0, -1.0)[k % 4]))
                o.location.x = x
                z += h - 0.004
                k += 1


# ------------------------------------------------------------------ pegboard tools
def outline(a, role, pts, y0, y1, sw, bev=0.015, loc=(0, 0, 0), rot=0.0):
    """Extrude an outline in the x-z plane from y0 (front) to y1."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y1, z)) for x, z in pts]
    f = bm.faces.new(vs)
    res = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, verts=[e for e in res["geom"] if isinstance(e, bmesh.types.BMVert)], vec=(0, y0 - y1, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev:
        front = [e for e in bm.edges if all(abs(v.co.y - y0) < 1e-5 for v in e.verts)]
        bmesh.ops.bevel(bm, geom=front, offset=bev, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES",
                        clamp_overlap=True)
    bm.transform(Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rot, 4, "Y"))
    return a._finish(role, bm, sw)


def pegboard_tools(lib):
    F = -0.1           # PegboardA board face
    with lib.asset("PegboardToolsA", "Decor", "Box", pivot="wall",
                   notes="Hangs on the 6 hooks of PegboardA, modelled in PegboardA's own coordinates.") as a:
        # hammer, hung by its head on hook (-2.6, 2.5)
        x, z = -2.6, 2.5
        a.sweep("HammerHandle", [(x - 0.12, F - 0.12, z + 0.1), (x - 0.12, F - 0.12, z - 0.7),
                                 (x - 0.12, F - 0.12, z - 1.5)], 0.055, "walnut", res=2)
        a.tube("HammerGrip", (x - 0.12, F - 0.12, z - 0.85), (x - 0.12, F - 0.12, z - 1.55), 0.075, 0.085, "c_blue", seg=10,
               cap_round=0.6)
        a.tube("HammerFace", (x - 0.1, F - 0.12, z + 0.13), (x - 0.42, F - 0.12, z + 0.13), 0.085, 0.085, "steel_dk", seg=10)
        a.tube("HammerPoll", (x - 0.38, F - 0.12, z + 0.13), (x - 0.5, F - 0.12, z + 0.13), 0.12, 0.12, "steel_dk", seg=10)
        outline(a, "HammerClaw", [(-0.2, 0.24), (-0.2, 0.03), (0.02, 0.055), (0.2, -0.02), (0.34, -0.16), (0.27, 0.05),
                                  (0.1, 0.2)], F - 0.19, F - 0.05, "steel_dk", loc=(x, 0, z))
        # handsaw, handle up on hook (-1.8, 3.2), blade down
        x, z = -1.8, 3.2
        outline(a, "SawBlade", [(-0.3, -0.35), (0.22, -0.35), (0.13, -2.25), (-0.08, -2.25)], F - 0.11, F - 0.075, "steel",
                bev=0, loc=(x, 0, z))
        teeth = []
        for k in range(16):
            t0 = k / 16
            zz = -0.4 - 1.82 * t0
            xx = -0.3 + 0.22 * (0.05 + 1.82 * t0) / 1.9
            teeth += [(xx + 0.02, zz), (xx - 0.035, zz - 0.09)]
        outline(a, "SawTeeth", teeth + [(-0.05, -2.24), (-0.2, -0.38)], F - 0.108, F - 0.077, "steel", bev=0, loc=(x, 0, z))
        # D handle: four thick bars round the finger hole, the top one resting on the hook
        for nm, p, q in (("T", (-0.26, 0.08), (0.2, 0.12)), ("L", (-0.28, 0.1), (-0.3, -0.38)), ("R", (0.2, 0.12), (0.2, -0.38)),
                         ("B", (-0.32, -0.4), (0.24, -0.4))):
            a.tube(f"SawHandle{nm}", (x + p[0], F - 0.1, z + p[1]), (x + q[0], F - 0.1, z + q[1]), 0.07, 0.07, "oak", seg=8,
                   cap_round=0.8)
        # adjustable wrench on hook (-0.5, 2.1): ring end up
        x, z = -0.5, 2.1
        for k in range(8):
            t0, t1 = math.tau * k / 8, math.tau * (k + 1) / 8
            a.tube(f"WrenchEye{k}", (x + 0.11 * math.cos(t0), F - 0.09, z - 0.03 + 0.11 * math.sin(t0)),
                   (x + 0.11 * math.cos(t1), F - 0.09, z - 0.03 + 0.11 * math.sin(t1)), 0.04, 0.04, "steel", seg=6, cap_round=0.5)
        outline(a, "WrenchBody", [(-0.07, -0.13), (0.07, -0.13), (0.1, -0.95), (0.24, -1.1), (0.25, -1.4), (0.1, -1.42),
                                  (0.06, -1.24), (-0.04, -1.24), (-0.12, -1.22), (-0.2, -1.1), (-0.1, -0.95)],
                F - 0.15, F - 0.03, "steel", loc=(x, 0, z))
        outline(a, "WrenchJaw", [(-0.05, -1.2), (-0.05, -1.42), (-0.2, -1.4), (-0.24, -1.08), (-0.12, -1.05)],
                F - 0.14, F - 0.04, "steel_dk", loc=(x, 0, z))
        # extension cord coil on hook (0.8, 3.3)
        x, z = 0.8, 3.3
        for k, (r, dy, dx) in enumerate(((0.5, 0.09, 0.0), (0.54, 0.18, 0.02), (0.48, 0.27, -0.02))):
            pts = [(x + dx + r * 0.85 * math.sin(math.tau * t / 12), F - dy, z + 0.09 - r + r * math.cos(math.tau * t / 12))
                   for t in range(12)]
            a.sweep(f"Cord{k}", pts + pts[:2], 0.05, "orange", res=2)
        a.rbox("CordTie", (x - 0.09, F - 0.34, z - 1.02), (x + 0.09, F - 0.02, z - 0.78), "black", bev=0.02)
        a.tube("CordTail", (x + 0.06, F - 0.18, z - 0.9), (x + 0.16, F - 0.18, z - 1.35), 0.045, 0.045, "orange", seg=8)
        a.rbox("CordPlug", (x + 0.08, F - 0.27, z - 1.58), (x + 0.28, F - 0.09, z - 1.32), "black", bev=0.03)
        # pliers on hook (2.0, 2.4): jaws up over the hook, grips down
        x, z = 2.0, 2.4
        for s in (-1, 1):
            a.sweep(f"PlierGrip{s}", [(x + s * 0.03, F - 0.1, z - 0.28), (x + s * 0.15, F - 0.1, z - 0.55),
                                      (x + s * 0.13, F - 0.1, z - 1.0)], 0.05, "c_red", res=3)
            outline(a, f"PlierJaw{s}", [(s * 0.005, -0.3), (s * 0.12, -0.28), (s * 0.13, -0.12), (s * 0.075, 0.12), (s * 0.055, 0.12),
                                        (s * 0.055, -0.08), (s * 0.005, -0.12)][::s], F - 0.15, F - 0.05, "steel_dk", loc=(x, 0, z))
        a.lathe("PlierPin", [(0, 0), (0.07, 0), (0.06, 0.04), (0, 0.04)], "steel", seg=10, loc=(x, F - 0.14, z - 0.24),
                rot=(R(90), 0, 0))
        # masking tape on hook (3.0, 3.4)
        a.lathe("Tape", [(0.19, 0), (0.3, 0), (0.3, 0.2), (0.19, 0.2)], "c_cream", seg=20, loc=(3.0, F - 0.02, 3.4 - 0.15),
                rot=(R(90), 0, 0), closed=True)
        a.lathe("TapeCore", [(0.165, -0.005), (0.2, -0.005), (0.2, 0.205), (0.165, 0.205)], "cardboard", seg=20,
                loc=(3.0, F - 0.02, 3.4 - 0.15), rot=(R(90), 0, 0), closed=True)


# ------------------------------------------------------------------ pantry
def can(a, k, x, y, z, sw, r=0.2, h=0.52):
    a.lathe(f"Can{k}", [(0, 0.0), (r - 0.02, 0), (r, 0.015), (r, 0.04), (r - 0.012, 0.05), (r - 0.012, h - 0.05), (r, h - 0.04),
                        (r, h - 0.015), (r - 0.02, h), (r - 0.035, h - 0.02), (0, h - 0.02)], "steel", seg=14, loc=(x, y, z))
    a.lathe(f"Label{k}", [(0, 0.065), (r - 0.002, 0.065), (r - 0.002, h - 0.065), (0, h - 0.065)], sw, seg=14, loc=(x, y, z))
    a.lathe(f"Stripe{k}", [(0, 0.2), (r + 0.006, 0.2), (r + 0.006, 0.3), (0, 0.3)], "c_cream", seg=14, loc=(x, y, z))


def cans(lib):
    with lib.asset("PantryCansA", "Decor", "Box", notes="Tinned food, two high. Pantry shelf half (PantryShelfA).") as a:
        k = 0
        for z, xs in ((0.0, (-0.9, -0.45, 0.0, 0.45, 0.9)), (0.518, (-0.88, -0.44, 0.47))):
            for x in xs:
                can(a, k, x, 0.12 + 0.04 * math.sin(k * 2.1), z, ("c_red", "c_green", "c_red", "c_yellow", "c_blue", "c_red",
                                                                 "c_green", "c_yellow")[k])
                k += 1


def boxes(lib):
    with lib.asset("PantryBoxesA", "Decor", "Box", notes="Cereal and pasta boxes plus a flour bag. Pantry shelf half.") as a:
        x = -1.08
        for k, (w, h, d, sw, ac, yaw) in enumerate(((0.62, 1.12, 0.26, "c_red", "c_yellow", 2), (0.6, 1.02, 0.24, "c_blue", "c_cream", -3),
                                                    (0.36, 1.08, 0.2, "c_green", "sf_pasta", 1))):
            c = Matrix.Translation((x + w / 2, 0.0, 0)) @ Matrix.Rotation(R(yaw), 4, "Z")
            parts = [a.rbox(f"Box{k}", (-w / 2, -d / 2, 0), (w / 2, d / 2, h), sw, bev=0.018),
                     a.rbox(f"Panel{k}", (-w / 2 + 0.07, -d / 2 - 0.008, h * 0.55), (w / 2 - 0.07, -d / 2 + 0.03, h - 0.1), ac),
                     a.rbox(f"Band{k}", (-w / 2 + 0.07, -d / 2 - 0.008, 0.12), (w / 2 - 0.2, -d / 2 + 0.03, 0.2), ac)]
            for o in parts:
                o.matrix_world = c @ Matrix.Translation(o.location) @ o.rotation_euler.to_matrix().to_4x4()
            x += w + 0.06
        # flour bag: soft sided, folded top
        def sq(z, w, d, r=0.35):
            out = []
            for i in range(12):
                t = math.tau * (i + 0.5) / 12
                c, s = math.cos(t), math.sin(t)
                out.append((0.94 + w * math.copysign(abs(c) ** r, c), 0.02 + d * math.copysign(abs(s) ** r, s), z))
            return out
        loft(a, "Flour", [sq(0, 0.27, 0.17), sq(0.05, 0.3, 0.2), sq(0.4, 0.31, 0.22), sq(0.68, 0.29, 0.18), sq(0.8, 0.29, 0.06),
                          sq(0.92, 0.28, 0.045)], "c_cream", sharp=40)
        a.rbox("FlourFold", (0.65, -0.07, 0.84), (1.23, 0.1, 0.95), "c_cream", bev=0.03)
        a.rbox("FlourLabel", (0.76, -0.225, 0.2), (1.12, -0.1, 0.56), "c_blue", bev=0.01)


def jar(a, k, x, y, fill, r=0.24, h=0.8):
    a.lathe(f"Fill{k}", [(0, 0.03), (r - 0.05, 0.03), (r - 0.018, 0.06), (r - 0.018, h * 0.72), (0, h * 0.75)], fill, seg=14, loc=(x, y, 0))
    a.lathe(f"Glass{k}", [(0, 0), (r - 0.03, 0), (r, 0.03), (r, h * 0.8), (r - 0.05, h * 0.9), (r - 0.05, h * 0.95), (0, h * 0.95)],
            "glass", seg=14, loc=(x, y, 0))
    a.lathe(f"Lid{k}", [(0, h * 0.9), (r - 0.03, h * 0.9), (r - 0.03, h + 0.0), (r - 0.05, h + 0.02), (0, h + 0.02)], "brass", seg=14,
            loc=(x, y, 0))


def jars(lib):
    with lib.asset("PantryJarsA", "Decor", "Box", notes="Glass jars of pasta, beans, rice and coffee. Pantry shelf half.") as a:
        for k, (x, y, f, r, h) in enumerate(((-0.82, 0.05, "sf_pasta", 0.26, 1.08), (-0.26, 0.1, "sf_bean", 0.24, 0.82),
                                             (0.28, 0.03, "c_cream", 0.24, 0.82), (0.82, 0.1, "wood_dk", 0.25, 0.95))):
            jar(a, k, x, y, f, r, h)


def bottles(lib):
    with lib.asset("PantryBottlesA", "Decor", "Box", notes="Oil, vinegar, ketchup, juice and syrup. Pantry shelf half.") as a:
        for k, (x, y, r, h, sw, cap) in enumerate(((-0.9, 0.08, 0.17, 1.15, "sf_oil", "c_green"), (-0.48, 0.14, 0.15, 1.05, "sf_bean", "black"),
                                                   (-0.08, 0.04, 0.17, 0.85, "c_red", "c_cream"), (0.4, 0.1, 0.22, 1.1, "orange", "c_green"),
                                                   (0.9, 0.06, 0.18, 0.9, "wood_dk", "c_yellow"))):
            b = h * 0.62
            a.lathe(f"Bottle{k}", [(0, 0), (r - 0.03, 0), (r, 0.03), (r, b), (r * 0.8, b + 0.08), (r * 0.42, b + 0.18), (r * 0.38, h - 0.12),
                                   (0, h - 0.12)], sw, seg=14, loc=(x, y, 0))
            a.lathe(f"BLabel{k}", [(0, b * 0.25), (r + 0.006, b * 0.25), (r + 0.006, b * 0.8), (0, b * 0.8)], "c_cream", seg=14, loc=(x, y, 0))
            a.lathe(f"Cap{k}", [(0, h - 0.15), (r * 0.5, h - 0.15), (r * 0.46, h), (0, h)], cap, seg=10, loc=(x, y, 0))


SNEAK = dict(upper="wf_sneaker", sole="wf_sole_cream", outsole="wf_outsole", insole="wf_insole_grey", lace="wf_sole_cream", trim="wf_outsole")
SNEAK2 = dict(upper="c_cream", sole="wf_sole_cream", outsole="wf_outsole", insole="wf_insole_grey", lace="c_red", trim="c_red")
FLAT = dict(upper="wf_flat_red", sole="black", insole="fab_oat", trim="black")
SLIDE = dict(upper="sf_charcoal", sole="fab_grey")

if __name__ == "__main__":
    lib = Library("gen_suburban_fill")
    clothes(lib, "HangingClothesA", [(-1.45, "coat", "sf_charcoal", "black"), (-0.98, "dress", "fab_terra"), (-0.52, "shirt", "bed_w", "bed_w"),
                                     (-0.1, "shirt", "fab_blue", "fab_blue"), (0.42, "dress", "sf_denim"), (1.1, "tee", "fab_mustard")])
    clothes(lib, "HangingClothesB", [(-1.4, "trousers", "sf_charcoal"), (-1.02, "trousers", "sf_denim"), (-0.66, "trousers", "fab_oat"),
                                     (-0.1, "shirt", "fab_green", "fab_green"), (0.35, "tee", "sf_blush"), (0.74, "tee", "bed_w"),
                                     (1.25, "shirt", "sf_denim", "bed_w")])
    folded(lib, "FoldedClothesA", ((-0.75, ("fab_oat", "fab_blue", "sf_charcoal", "fab_terra")), (0.72, ("fab_green", "bed_w", "fab_mustard"))))
    folded(lib, "FoldedClothesB", ((-0.7, ("sf_denim", "sf_denim", "sf_charcoal")), (0.74, ("sf_blush", "fab_oat", "fab_grey", "bed_w"))))
    with lib.asset("ClosetShoesA", "Decor", "Box", notes="Two pairs for one bay of ShoeRackA.") as s:
        shoe_pair(s, "Sneaker", "sneaker", -0.7, 0, 0, 0.09, SNEAK, yaw=(3.0, 4.5), dy=(0.0, 0.05))
        shoe_pair(s, "Flat", "flat", 0.72, 0, 0, 0.06, FLAT, yaw=(2.0, -1.5), dy=(-0.03, 0.02))
    with lib.asset("ClosetShoesB", "Decor", "Box", notes="Two pairs for one bay of ShoeRackA.") as s:
        shoe_pair(s, "Slide", "slide", -0.7, 0, 0, 0.1, SLIDE, yaw=(5.0, -3.0), dy=(0.04, -0.02))
        shoe_pair(s, "Runner", "sneaker", 0.7, 0, 0, 0.08, SNEAK2, yaw=(-2.0, 2.5), dy=(0.03, 0.0))
    pegboard_tools(lib)
    cans(lib)
    boxes(lib)
    jars(lib)
    bottles(lib)
    rug(lib, "runner", 12, 3.5, "rug_olive", "rug_bord", "striped", line="rug_bord_dk", stripes=4, name="RunnerPlain12x3p5")
    rug(lib, "runner", 20, 3.2, "rug_rust", "rug_bord_dk", "striped", line="rug_bord", stripes=5, name="RunnerPlain20x3p2")
    lib.finish()
