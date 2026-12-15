"""Big Boy Cleaners HQ cleaning equipment: industrial cleaning gear for the HQ equipment room, chemical storage,
laundry and janitor rooms. Cleaning gear only (no repair tools, no mops: the game has no mops).

Front = -Y, 1 unit = 1 stud (1 ft = 1.5 studs), pivot bottom centre (wall items: back centre, back face on y = 0).
Studio category: HQEquipment. Style A clean realistic. Brand colours from the work van: blue 2F7DE1, navy 14233F,
yellow FFC83D, white F6F5EF.

Brief (silhouettes in one line each)
- HqFloorScrubber ~3.0 x 6.2 x 5.1: walk-behind auto scrubber. Round brush deck with a yellow bumper at the front,
  blue solution tank body, navy recovery tank + grey lid on top, big rear wheels, curved rear squeegee with its
  vacuum hose, handle bar with grips, bail lever and a control console. Operator side = +Y (back).
- HqCarpetExtractor ~2.5 x 4.5 x 5.3: upright carpet extractor. Floor head at the front, blue tank body, navy
  recovery tank with a clear dome lid, big rear wheels, tall loop handle (wand handle) with trigger, orange cord
  wrapped on two hooks, clear solution hose.
- HqPressureWasherCart ~2.5 x 3.4 x 4.4: gas pressure washer on a black tube cart: 2 big wheels at the back,
  front feet, engine (red tank + recoil shroud, black air cleaner, muffler shield), aluminium pump, black high-
  pressure hose coiled on a hook on the handle, spray wand + gun clipped to the left upright.
- HqCommercialVacuum ~1.8 x 1.5 x 5.7: commercial upright vacuum: grey power head with bumper and rear wheels,
  chrome handle tube, navy cloth bag with collars, fill tube, orange cord wrapped on two hooks at the back.
- HqHeavyShelving 10.5 x 3.0 x 10.5: pallet-style steel shelving: blue uprights with slot holes, braced side frames,
  orange step beams, 4 galvanised wire decks.
- HqLadderRack ~13 x 1.2 x 6.3 (wall): two strut-channel standards with J-arms holding a 16 ft aluminium extension
  ladder (retracted, two sections) and a 6 ft orange fibreglass step ladder (folded), both hung on their sides.
- HqSpillPalletDrums 6.0 x 6.0 x 5.7: yellow 4-drum spill containment pallet with a grate deck and fork pockets,
  2 blue + 2 white 55 gal poly drums with bungs.
- HqEyewashStation ~2.0 x 1.7 x 4.6 (wall): wall-mounted stainless eyewash bowl with two yellow-capped spray heads,
  green push flag, supply + drain piping, green "EYE WASH" sign with an eye icon above.
- HqSpillKit ~3.5 x 4.0 x 4.8: yellow wheeled spill kit bin, hinged lid (HqSpillKit_Lid), white "SPILL KIT" label.
- HqChemDispenser ~3.4 x 1.0 x 3.9 (wall): wall-mounted 4-product dilution dispenser (4 coloured buttons), water
  inlet with backflow valve, fill hose, 4 chemical jugs on a wall shelf below with pick-up tubes up to the unit.
- HqLaundryCart ~4.7 x 2.9 x 4.1: canvas laundry cart: chrome rim frame, corner posts, base, 4 swivel casters,
  canvas basket rolled over the rim.
- HqBroomRack ~10.8 x 1.4 x 9.1 (wall): aluminium tool rail with spring grips: 2 push brooms (heads up),
  2 floor squeegees (heads down), 2 lobby dustpans on hooks at the ends.
- HqAirCompressor ~2.7 x 3.8 x 7.6: 60 gal vertical tank compressor (blue tank, yellow belt guard, twin cast pump,
  motor), pressure switch + gauges, hose reel with a yellow hose on a bracket on the front of the tank.
- HqLeafBagStack ~6.6 x 3.5 x 4.4: a stack of folded kraft lawn/leaf bags and 2 filled upright bags with leaves.

Budgets: hero props / machines <= 4,000 tris, furniture <= 2,500, small <= 600.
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
from gen_bath import C, RR, loft, smooth, join_parts  # noqa: E402
from gen_cinema_backroom import arc_panel, ring, disc_y  # noqa: E402
import gen_cinema_signs as signs  # noqa: E402

CAT = "HQEquipment"

PALETTE.update({
    "ceq_blue": ("2F7DE1", 0.4, 0.0, "SmoothPlastic", 0),        # brand blue
    "ceq_navy": ("14233F", 0.45, 0.0, "SmoothPlastic", 0),       # brand navy
    "ceq_yellow": ("FFC83D", 0.4, 0.0, "SmoothPlastic", 0),      # brand yellow
    "ceq_white": ("F6F5EF", 0.45, 0.0, "SmoothPlastic", 0),      # brand white
    "ceq_mach": ("4A4F55", 0.5, 0.0, "SmoothPlastic", 0),        # machine plastic, dark grey
    "ceq_red": ("C62F2A", 0.4, 0.0, "SmoothPlastic", 0),         # engine tank / shroud
    "ceq_engine": ("3A3D41", 0.5, 0.3, "SmoothPlastic", 0),      # engine block
    "ceq_safety": ("F2C21B", 0.5, 0.0, "SmoothPlastic", 0),      # spill products safety yellow
    "ceq_safety_dk": ("C99A12", 0.55, 0.0, "SmoothPlastic", 0),  # grate / dark yellow
    "ceq_drum_blue": ("1E5AA8", 0.45, 0.0, "SmoothPlastic", 0),
    "ceq_drum_white": ("E9E8E1", 0.45, 0.0, "SmoothPlastic", 0),
    "ceq_canvas": ("D6CDB8", 0.92, 0.0, "SmoothPlastic", 0),
    "ceq_kraft": ("B8915F", 0.9, 0.0, "SmoothPlastic", 0),
    "ceq_kraft_dk": ("9C774A", 0.9, 0.0, "SmoothPlastic", 0),
    "ceq_print_grn": ("3D6B3A", 0.8, 0.0, "SmoothPlastic", 0),
    "ceq_leaf_brn": ("7E5128", 0.95, 0.0, "SmoothPlastic", 0),
    "ceq_leaf_org": ("C27A2E", 0.95, 0.0, "SmoothPlastic", 0),
    "ceq_sign_grn": ("1C8A4B", 0.45, 0.0, "SmoothPlastic", 0),   # ANSI safety green
    "ceq_galv": ("B4B9BC", 0.45, 0.7, "SmoothPlastic", 0),
    "ceq_alu": ("C9CDD0", 0.35, 0.8, "SmoothPlastic", 0),
    "ceq_fg_orange": ("E2761F", 0.45, 0.0, "SmoothPlastic", 0),  # fibreglass ladder rails
    "ceq_rack_orange": ("E0601C", 0.45, 0.0, "SmoothPlastic", 0),
    "ceq_rack_blue": ("22509B", 0.45, 0.0, "SmoothPlastic", 0),
    "ceq_hose_yel": ("D9A21E", 0.55, 0.0, "SmoothPlastic", 0),
    "ceq_cord": ("D9762B", 0.55, 0.0, "SmoothPlastic", 0),       # orange extension cord
    "ceq_chem_blue": ("2A73C9", 0.35, 0.0, "SmoothPlastic", 0),
    "ceq_chem_grn": ("3E9A47", 0.35, 0.0, "SmoothPlastic", 0),
    "ceq_chem_red": ("C23A30", 0.35, 0.0, "SmoothPlastic", 0),
    "ceq_chem_purple": ("7A4AA8", 0.35, 0.0, "SmoothPlastic", 0),
    "ceq_tube": ("D8E2E6", 0.3, 0.0, "SmoothPlastic", 0),        # clear-ish vinyl tubing
    "ceq_vac_bag": ("3E5577", 0.9, 0.0, "SmoothPlastic", 0),     # cloth vacuum bag
    "ceq_bristle": ("2B2724", 0.9, 0.0, "SmoothPlastic", 0),
    "ceq_cast": ("26282B", 0.6, 0.4, "SmoothPlastic", 0),        # cast iron pump
})
REFLECTANCE.update({"ceq_galv": 0.06, "ceq_alu": 0.08, "ceq_engine": 0.03, "ceq_cast": 0.03})

# letters the cinema glyph set lacks (runtime only, existing glyphs untouched)
for _ch, _g in {
    "A": (1.0, [[(0, 0), (0.5, 1), (1, 0)], [(0.22, 0.36), (0.78, 0.36)]]),
    "H": (1.0, [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, 0.52), (1, 0.52)]]),
    "W": (1.4, [[(0, 1), (0.25, 0), (0.5, 0.62), (0.75, 0), (1, 1)]]),
    "P": (0.95, [[(0, 0), (0, 1), (0.74, 1), (1, 0.82), (1, 0.62), (0.76, 0.44), (0, 0.44)]]),
    "L": (0.8, [[(0, 1), (0, 0), (1, 0)]]),
}.items():
    signs.GLYPHS.setdefault(_ch, _g)

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


# ------------------------------------------------------------------ helpers
def cr(pts, per=4):
    """Catmull-Rom through 3D points (ends kept)."""
    P = [Vector(p) for p in pts]
    P = [P[0]] + P + [P[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for s in range(per):
            t = s / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return out


def tube_path(a, role, pts, r, swatch, k=8, closed=False, keep=False):
    """Round tube (hose, cord, bent rail) along a polyline, parallel-transported rings, capped ends."""
    P = [Vector(p) for p in pts]
    n = len(P)
    T = []
    for i in range(n):
        if closed:
            t = P[(i + 1) % n] - P[i - 1]
        else:
            t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        T.append(t.normalized())
    up = Z if abs(T[0].z) < 0.9 else X
    N = T[0].cross(up).normalized()
    bm = bmesh.new()
    rings = []
    for i in range(n):
        if i:
            N = (N - T[i] * N.dot(T[i])).normalized()
        B = T[i].cross(N)
        rings.append([bm.verts.new(P[i] + (N * math.cos(math.tau * j / k) + B * math.sin(math.tau * j / k)) * r)
                      for j in range(k)])
    for i in range(n if closed else n - 1):
        A, Bv = rings[i], rings[(i + 1) % n]
        for j in range(k):
            j2 = (j + 1) % k
            bm.faces.new((A[j], A[j2], Bv[j2], Bv[j]))
    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return a._finish(role, bm, swatch, keep=keep, sharp=70)


def wheel(a, tag, c, r, w, axis="x", tire="rubber", hub="steel_dk", seg=18):
    """Tyre (rounded ring) + hub, axle along X or Y."""
    rot = (0, R(90), 0) if axis == "x" else (R(90), 0, 0)
    a.lathe(f"Tire{tag}", [(r * 0.62, -w / 2), (r * 0.9, -w / 2), (r, -w * 0.28), (r, w * 0.28), (r * 0.9, w / 2),
                           (r * 0.62, w / 2)], tire, seg=seg, loc=c, rot=rot, closed=True)
    a.lathe(f"Hub{tag}", [(0, -w * 0.44), (r * 0.5, -w * 0.44), (r * 0.64, -w * 0.36), (r * 0.64, w * 0.36),
                          (r * 0.5, w * 0.44), (0, w * 0.44)], hub, seg=max(10, seg - 6), loc=c, rot=rot)


def caster(a, tag, x, y, ztop, r=0.22, w=0.14, plate="steel"):
    """Swivel caster: top plate (top at ztop), swivel, fork, wheel (axle along X) on the floor."""
    a.rbox(f"CPlate{tag}", (x - 0.17, y - 0.17, ztop - 0.04), (x + 0.17, y + 0.17, ztop), plate, bev=0.012)
    a.tube(f"CSwivel{tag}", (x, y, ztop - 0.13), (x, y, ztop - 0.03), 0.1, 0.1, "steel", seg=8)
    yc = y + 0.05
    for s in (-1, 1):
        a.rbox(f"CFork{tag}{s}", (x + s * (w / 2 + 0.01) - 0.015, yc - 0.09, r - 0.06),
               (x + s * (w / 2 + 0.01) + 0.015, yc + 0.07, ztop - 0.11), "steel")
    a.rbox(f"CCrown{tag}", (x - w / 2 - 0.03, yc - 0.12, ztop - 0.15), (x + w / 2 + 0.03, y + 0.11, ztop - 0.1),
           "steel")
    rot = (0, R(90), 0)
    a.lathe(f"CTire{tag}", [(r * 0.5, -w / 2), (r, -w * 0.3), (r, w * 0.3), (r * 0.5, w / 2)], "rubber", seg=12,
            loc=(x, yc, r), rot=rot, closed=True)
    a.lathe(f"CHub{tag}", [(0, -w * 0.45), (r * 0.52, -w * 0.45), (r * 0.52, w * 0.45), (0, w * 0.45)], "steel",
            seg=8, loc=(x, yc, r), rot=rot)
    a.tube(f"CAxle{tag}", (x - w / 2 - 0.04, yc, r), (x + w / 2 + 0.04, yc, r), 0.03, 0.03, "steel", seg=6)


def helix(c, Rr, turns, pitch, axis="y", per=14, a0=0.0):
    """Helix points around centre c (axis x or y), advancing pitch per turn."""
    pts = []
    n = int(turns * per)
    for i in range(n + 1):
        t = a0 + math.tau * i / per
        adv = pitch * i / per
        u, v = Rr * math.cos(t), Rr * math.sin(t)
        if axis == "y":
            pts.append((c[0] + u, c[1] + adv, c[2] + v))
        else:
            pts.append((c[0] + adv, c[1] + u, c[2] + v))
    return pts


def label_text(a, role, txt, x, yf, z, H, swatch, fit=None):
    """Raised letters on a -Y facing surface at y = yf, centred on x, baseline z."""
    M = signs.frame(X, -Y, (x, yf, z))
    return signs.deco_text(a, role, txt, H, swatch, M, d=0.02, c=0.008, fit=fit)


def hull2d(pts):
    pts = sorted(set((round(p[0], 5), round(p[1], 5)) for p in pts))

    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def circle_pts(cx, cz, r, n=16):
    return [(cx + r * math.cos(math.tau * i / n), cz + r * math.sin(math.tau * i / n)) for i in range(n)]


# ------------------------------------------------------------------ 1 floor scrubber
def floor_scrubber(lib, name="HqFloorScrubber"):
    note = ("Walk-behind auto floor scrubber (~2 x 4 x 3.5 ft): brush deck at the front (-Y), operator handle at the "
            "back (+Y). Blue solution tank, navy recovery tank, curved rear squeegee with hose, big rear wheels. "
            "Collision Box.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        yd = -1.75   # deck centre
        a.lathe("Brush", [(0, 0.0), (1.05, 0.0), (1.12, 0.04), (1.12, 0.17), (0, 0.17)], "ceq_bristle", seg=24,
                loc=(0, yd, 0))
        a.lathe("Deck", smooth_profile([(0, 0.15), (1.24, 0.15), (1.3, 0.22), (1.3, 0.48), (1.2, 0.6),
                                        (0.6, 0.66), (0, 0.67)], 2), "ceq_mach", seg=24, loc=(0, yd, 0))
        a.lathe("Bumper", [(1.27, 0.2), (1.37, 0.22), (1.39, 0.3), (1.37, 0.4), (1.27, 0.42)], "ceq_yellow", seg=24,
                loc=(0, yd, 0), closed=True)
        a.rbox("DeckLift", (-0.5, -2.05, 0.55), (0.5, -1.45, 1.25), "ceq_mach", bev=0.06)
        # chassis + tanks
        a.rbox("Chassis", (-1.0, -1.6, 0.3), (1.0, 1.5, 1.22), "ceq_mach", bev=0.08)
        a.rbox("Tank", (-1.3, -2.1, 1.12), (1.3, 1.45, 3.55), "ceq_blue", bev=0.14, seg=2, taper=(0.97, 0.98))
        a.rbox("Recovery", (-1.27, -2.03, 3.5), (1.27, 1.3, 4.08), "ceq_navy", bev=0.13, seg=2, taper=(0.97, 0.97))
        a.rbox("Lid", (-0.9, -1.75, 4.03), (0.9, 0.25, 4.22), "ceq_mach", bev=0.07, seg=2)
        for s in (-1, 1):
            a.rbox(f"Latch{s}", (s * 0.75 - 0.1, -1.83, 3.9), (s * 0.75 + 0.1, -1.7, 4.16), "black", bev=0.02)
            # brand stripe + fill cap on the sides
            xlo, xhi = sorted((s * 1.27, s * 1.31))
            a.rbox(f"Stripe{s}", (xlo, -1.95, 2.25), (xhi, 1.3, 2.45), "ceq_yellow", bev=0.01)
        a.lathe("FillCap", [(0, 0), (0.22, 0), (0.22, 0.08), (0.18, 0.12), (0, 0.12)], "ceq_yellow", seg=14,
                loc=(1.27, -0.9, 3.0), rot=(0, R(90), 0))
        # front: white logo panel with a blue band, deck bumper roller
        a.rbox("Logo", (-0.75, -2.08, 2.45), (0.75, -2.03, 3.2), "ceq_white", bev=0.03)
        a.rbox("LogoBand", (-0.75, -2.1, 2.62), (0.75, -2.07, 2.78), "ceq_navy")
        a.tube("Roller", (-0.35, -3.08, 0.32), (0.35, -3.08, 0.32), 0.1, 0.1, "black", seg=10)
        a.rbox("RollerArm", (-0.4, -3.1, 0.28), (0.4, -2.95, 0.4), "ceq_mach", bev=0.03)
        # rear wheels
        for s in (-1, 1):
            wheel(a, f"R{s}", (s * 1.2, 0.7, 0.55), 0.55, 0.3, axis="x", hub="ceq_mach", seg=20)
        a.tube("Axle", (-1.3, 0.7, 0.55), (1.3, 0.7, 0.55), 0.06, 0.06, "steel", seg=8)
        # squeegee: arc bowed toward the back, two blades, end rollers, mount arm, hose
        cy, rr = 0.4, 2.15
        a.rbox("SqArm", (-0.18, 1.35, 0.28), (0.18, 2.5, 0.44), "steel_dk", bev=0.03)
        arc_panel(a, "SqFrame", 0, cy, rr - 0.12, rr + 0.12, 58, 122, 0.1, 0.42, "ceq_mach", n=10)
        arc_panel(a, "SqBladeF", 0, cy, rr - 0.15, rr - 0.11, 58, 122, 0.0, 0.2, "rubber", n=10)
        arc_panel(a, "SqBladeB", 0, cy, rr + 0.11, rr + 0.15, 58, 122, 0.0, 0.2, "rubber", n=10)
        for s, ang in ((1, 58), (-1, 122)):
            x, y = rr * math.cos(R(ang)), cy + rr * math.sin(R(ang))
            x += s * 0.1
            a.lathe(f"SqRoll{s}", [(0, 0.08), (0.12, 0.08), (0.14, 0.15), (0.14, 0.3), (0.12, 0.36), (0, 0.36)],
                    "black", seg=10, loc=(x, y, 0))
        a.lathe("SqPort", [(0, 0.38), (0.15, 0.38), (0.15, 0.55), (0, 0.55)], "ceq_mach", seg=10,
                loc=(0, cy + rr, 0))
        tube_path(a, "SqHose", cr([(0, cy + rr, 0.5), (0.05, 2.75, 0.95), (0.3, 2.45, 1.9), (0.55, 1.75, 2.7),
                                   (0.55, 1.38, 3.0)], 3), 0.1, "black", k=8)
        # handle: posts, bar, grips, bail lever, console
        for s in (-1, 1):
            a.tube(f"Post{s}", (s * 0.95, 1.15, 3.3), (s * 0.95, 2.55, 4.98), 0.07, 0.07, "steel_dk", seg=10)
            a.tube(f"Grip{s}", (s * 0.55, 2.6, 5.02), (s * 1.17, 2.6, 5.02), 0.1, 0.1, "black", seg=12)
        a.tube("Bar", (-1.12, 2.6, 5.02), (1.12, 2.6, 5.02), 0.07, 0.07, "steel_dk", seg=10)
        tube_path(a, "Bail", [(-0.5, 2.6, 5.0), (-0.5, 2.45, 4.78), (0.5, 2.45, 4.78), (0.5, 2.6, 5.0)], 0.04,
                  "ceq_yellow", k=8)
        con = a.rbox("Console", (-0.78, -0.28, -0.2), (0.78, 0.28, 0.2), "ceq_mach", bev=0.06, seg=2,
                     rot=(R(-35), 0, 0))
        con.location = (0, 1.2, 4.15)
        scr = a.rbox("Screen", (-0.32, -0.14, -0.02), (0.32, 0.14, 0.02), "screen", bev=0.01, rot=(R(-35), 0, 0))
        scr.location = (Vector((0, 1.2, 4.15)) + Vector((0, 0.2 * math.sin(R(35)), 0.2 * math.cos(R(35))))
                        + Vector((-0.25, 0, 0)))
        for k, (bx, sw) in enumerate(((0.3, "ceq_chem_grn"), (0.5, "ceq_chem_red"))):
            b = a.lathe(f"Btn{k}", [(0, 0), (0.07, 0), (0.07, 0.05), (0, 0.06)], sw, seg=10, rot=(R(-35), 0, 0))
            b.location = Vector((bx, 1.2, 4.15)) + Vector((0, 0.2 * math.sin(R(35)), 0.2 * math.cos(R(35))))
        # drain hose clipped on the back of the tank
        tube_path(a, "Drain", cr([(-0.7, 1.3, 1.5), (-0.75, 1.5, 1.6), (-0.75, 1.52, 2.8), (-0.65, 1.45, 3.1)], 3),
                  0.08, "black", k=8)
        a.rbox("DrainClip", (-0.88, 1.43, 2.6), (-0.62, 1.62, 2.72), "ceq_yellow", bev=0.02)


# ------------------------------------------------------------------ 2 carpet extractor
def carpet_extractor(lib, name="HqCarpetExtractor"):
    note = ("Upright commercial carpet extractor (~1.5 x 3 x 3.5 ft): floor head at the front (-Y), loop handle at "
            "the back. Navy recovery tank with a clear dome lid, big rear wheels, orange cord on the handle hooks.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        # floor head
        a.rbox("Head", (-1.05, -2.2, 0.08), (1.05, -1.3, 0.55), "ceq_mach", bev=0.08, seg=2)
        a.rbox("Shoe", (-1.0, -2.26, 0.0), (1.0, -2.08, 0.2), "rubber", bev=0.03)
        a.rbox("HeadTop", (-0.95, -2.05, 0.5), (0.95, -1.4, 0.62), "ceq_yellow", bev=0.04)
        for s in (-1, 1):
            a.rbox(f"Glide{s}", (s * 0.8 - 0.12, -1.55, 0.0), (s * 0.8 + 0.12, -1.35, 0.1), "rubber", bev=0.02)
        # body + recovery tank + dome lid
        a.rbox("Body", (-1.0, -1.6, 0.25), (1.0, 1.15, 2.4), "ceq_blue", bev=0.14, seg=2, taper=(0.97, 0.96))
        a.rbox("Recovery", (-0.95, -1.5, 2.35), (0.95, 1.05, 3.25), "ceq_navy", bev=0.13, seg=2, taper=(0.96, 0.96))
        loft(a, "Dome", smooth([RR(0.62, 0.85, 0.3, 3.2, cy=-0.25), RR(0.6, 0.82, 0.32, 3.36, cy=-0.25),
                                RR(0.46, 0.66, 0.3, 3.5, cy=-0.25), RR(0.2, 0.3, 0.18, 3.56, cy=-0.25)], 2),
             "glass", k=4, cap1=True)
        a.rbox("DomeRim", (-0.66, -1.14, 3.2), (0.66, 0.64, 3.28), "ceq_mach", bev=0.03)
        a.rbox("Logo", (-0.6, -1.6, 1.2), (0.6, -1.52, 1.9), "ceq_white", bev=0.03)
        a.rbox("LogoBand", (-0.6, -1.615, 1.38), (0.6, -1.58, 1.52), "ceq_navy")
        # wheels
        for s in (-1, 1):
            wheel(a, f"R{s}", (s * 1.1, 0.75, 0.5), 0.5, 0.22, axis="x", hub="ceq_mach", seg=18)
        a.tube("Axle", (-1.15, 0.75, 0.5), (1.15, 0.75, 0.5), 0.05, 0.05, "steel", seg=8)
        # handle: two posts, loop grip, brace, trigger
        for s in (-1, 1):
            a.tube(f"Post{s}", (s * 0.55, 0.95, 1.9), (s * 0.55, 1.9, 4.95), 0.065, 0.065, "chrome", seg=10)
            a.rbox(f"PostMount{s}", (s * 0.55 - 0.12, 0.9, 1.75), (s * 0.55 + 0.12, 1.22, 2.3), "ceq_mach", bev=0.04)
        tube_path(a, "Loop", cr([(-0.55, 1.88, 4.85), (-0.55, 1.95, 5.08), (-0.35, 1.98, 5.2), (0.35, 1.98, 5.2),
                                 (0.55, 1.95, 5.08), (0.55, 1.88, 4.85)], 3), 0.085, "black", k=10)
        a.tube("Brace", (-0.55, 1.47, 3.6), (0.55, 1.47, 3.6), 0.05, 0.05, "chrome", seg=8)
        a.rbox("Trigger", (-0.2, 1.91, 5.0), (0.2, 2.03, 5.16), "ceq_yellow", bev=0.02)
        # cord: hooks on the right post, loops between them
        x0 = 0.55
        def post_y(z):
            return 0.95 + (z - 1.9) / (4.95 - 1.9) * 0.95
        for k, z in enumerate((2.6, 4.3)):
            yb = post_y(z)
            a.rbox(f"Hook{k}", (x0 + 0.04, yb - 0.04, z - 0.04), (x0 + 0.3, yb + 0.04, z + 0.04), "ceq_mach",
                   bev=0.015)
            a.rbox(f"HookTip{k}", (x0 + 0.24, yb - 0.04, z - 0.04 if k else z - 0.16),
                   (x0 + 0.3, yb + 0.04, z + 0.16 if k else z + 0.04), "ceq_mach", bev=0.015)
        for i in range(4):
            xo = x0 + 0.1 + 0.035 * i
            pts = []
            for t in range(9):        # around the top hook
                ang = math.pi * t / 8
                pts.append((xo, post_y(4.3) + 0.0 + 0.09 * math.cos(ang) * (1 if i % 2 else 0.9),
                            4.3 + 0.05 + 0.06 * math.sin(ang)))
            for t in range(9):        # around the bottom hook
                ang = math.pi + math.pi * t / 8
                pts.append((xo, post_y(2.6) - 0.09 * math.cos(ang - math.pi) * 0.95, 2.6 - 0.05 + 0.06 * math.sin(ang)))
            tube_path(a, f"Cord{i}", pts, 0.03, "ceq_cord", k=6, closed=True)
        tube_path(a, "CordTail", cr([(0.7, post_y(2.6) - 0.05, 2.55), (0.75, 1.2, 2.2), (0.7, 1.15, 1.9),
                                     (0.6, 1.14, 1.8)], 3), 0.03, "ceq_cord", k=6)
        # clear solution hose from the body to the head
        tube_path(a, "SolHose", cr([(-0.85, -1.2, 1.9), (-1.02, -1.45, 1.4), (-1.0, -1.6, 0.9), (-0.85, -1.7, 0.6)],
                                   3), 0.06, "ceq_tube", k=8)


# ------------------------------------------------------------------ 3 pressure washer cart
def pressure_washer(lib, name="HqPressureWasherCart"):
    note = ("Gas pressure washer on a 2-wheel tube cart: wheels at the back (+Y, handle side), feet at the front. "
            "High-pressure hose coiled on a hook on the handle, spray wand + gun clipped to the left upright.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        rail = [(0, -1.55, 0.07), (0, -1.5, 0.4), (0, -1.3, 0.55), (0, 0.55, 0.55), (0, 0.95, 0.8), (0, 1.15, 2.0),
                (0, 1.3, 3.6), (0, 1.38, 4.25)]
        for s in (-1, 1):
            tube_path(a, f"Rail{s}", cr([(s * 0.85, y, z) for _x, y, z in rail], 2), 0.065, "blk_metal", k=8)
            a.rbox(f"Foot{s}", (s * 0.85 - 0.1, -1.66, 0.0), (s * 0.85 + 0.1, -1.44, 0.12), "rubber", bev=0.03)
            a.rbox(f"AxleMount{s}", (s * 0.85 - 0.06, 0.7, 0.5), (s * 0.85 + 0.06, 1.0, 0.82), "blk_metal", bev=0.02)
            wheel(a, f"W{s}", (s * 1.1, 0.85, 0.62), 0.62, 0.28, axis="x", hub="ceq_yellow", seg=18)
        tube_path(a, "Bar", cr([(-0.85, 1.38, 4.22), (-0.75, 1.4, 4.38), (0.75, 1.4, 4.38), (0.85, 1.38, 4.22)], 2),
                  0.065, "blk_metal", k=8)
        a.tube("BarGrip", (-0.55, 1.4, 4.38), (0.55, 1.4, 4.38), 0.09, 0.09, "black", seg=12)
        for y in (-1.1, 0.45):
            a.tube(f"Cross{y}", (-0.85, y, 0.55), (0.85, y, 0.55), 0.05, 0.05, "blk_metal", seg=8)
        a.tube("Cross3", (-0.85, 1.28, 3.3), (0.85, 1.28, 3.3), 0.05, 0.05, "blk_metal", seg=8)
        a.tube("Axle", (-1.2, 0.85, 0.62), (1.2, 0.85, 0.62), 0.05, 0.05, "steel", seg=8)
        a.rbox("Deck", (-0.8, -1.2, 0.55), (0.8, 0.5, 0.62), "blk_metal", bev=0.02)
        # engine
        a.rbox("Block", (-0.42, -0.95, 0.62), (0.38, 0.15, 1.4), "ceq_engine", bev=0.08, seg=2)
        for k in range(4):
            a.rbox(f"Fin{k}", (0.38, -0.85 + k * 0.18, 0.8), (0.48, -0.8 + k * 0.18, 1.3), "ceq_engine", bev=0.01)
        a.rbox("FuelTank", (-0.48, -1.0, 1.38), (0.45, 0.2, 1.85), "ceq_red", bev=0.13, seg=2, taper=(0.95, 0.95))
        a.lathe("FuelCap", [(0, 0), (0.12, 0), (0.12, 0.08), (0.09, 0.11), (0, 0.11)], "black", seg=12,
                loc=(-0.15, -0.6, 1.84))
        a.rbox("Shroud", (-0.45, 0.1, 0.72), (0.4, 0.42, 1.42), "ceq_red", bev=0.11, seg=2)
        a.rbox("Recoil", (-0.12, 0.42, 1.05), (0.12, 0.52, 1.15), "black", bev=0.03)
        a.tube("Rope", (0.0, 0.4, 1.1), (0.0, 0.46, 1.1), 0.02, 0.02, "paint_w", seg=6)
        a.rbox("AirCleaner", (-0.76, -0.75, 1.0), (-0.4, -0.15, 1.38), "black", bev=0.09, seg=2)
        a.rbox("Muffler", (0.36, -0.95, 0.78), (0.72, -0.05, 1.3), "blk_metal", bev=0.08, seg=2)
        for k in range(4):
            a.rbox(f"Slot{k}", (0.71, -0.82 + k * 0.2, 0.9), (0.735, -0.72 + k * 0.2, 1.18), "black")
        a.tube("Exhaust", (0.55, -0.95, 0.9), (0.55, -1.08, 0.9), 0.05, 0.05, "steel_dk", seg=8)
        # pump
        a.rbox("Pump", (-0.95, -0.75, 0.64), (-0.4, -0.15, 1.0), "ceq_alu", bev=0.06, seg=2)
        a.tube("Outlet", (-0.72, -0.74, 0.82), (-0.72, -0.98, 0.82), 0.06, 0.06, "brass", seg=10)
        a.tube("Inlet", (-0.94, -0.45, 0.8), (-1.1, -0.45, 0.8), 0.075, 0.075, "brass", seg=10)
        a.lathe("Unloader", [(0, 0), (0.08, 0), (0.08, 0.12), (0, 0.14)], "black", seg=10, loc=(-0.85, -0.3, 0.98))
        # hose coil on a hook on the handle frame
        tube_path(a, "Hook", [(0, 1.28, 3.3), (0, 1.45, 3.28), (0, 1.62, 3.33), (0, 1.64, 3.45)], 0.035, "steel")
        for i, (Rr, dz) in enumerate(((0.6, 0.0), (0.58, 0.02), (0.62, -0.02), (0.59, 0.01))):
            ring(a, f"Coil{i}", Rr, 0.05, "black", loc=(0.02 * i, 1.48 + 0.05 * i, 3.33 - Rr + dz - 0.03),
                 rot=(R(90), 0, 0), seg=16, k=5)
        # wand + gun clipped to the left upright
        a.tube("Wand", (-1.0, 1.2, 1.5), (-1.0, 1.33, 3.6), 0.04, 0.04, "steel", seg=8)
        a.lathe("Nozzle", [(0, -0.12), (0.06, -0.12), (0.06, 0.02), (0.05, 0.04), (0, 0.04)], "ceq_yellow", seg=8,
                loc=(-1.0, 1.2, 1.5), rot=(R(-3.5), 0, 0))
        a.rbox("Gun", (-1.06, 1.26, 3.55), (-0.94, 1.44, 3.95), "black", bev=0.04)
        g = a.rbox("GunGrip", (-0.05, -0.08, -0.22), (0.05, 0.08, 0.0), "black", bev=0.03, rot=(R(-25), 0, 0))
        g.location = (-1.0, 1.48, 3.9)
        a.rbox("Trigger", (-1.03, 1.42, 3.62), (-0.97, 1.5, 3.82), "ceq_red", bev=0.015)
        for z in (2.0, 3.25):
            yr = 1.15 + (z - 2.0) / 1.6 * 0.15
            a.rbox(f"Clip{z}", (-1.06, yr - 0.05, z), (-0.8, yr + 0.06, z + 0.1), "black", bev=0.02)


# ------------------------------------------------------------------ 4 commercial vacuum
def commercial_vacuum(lib, name="HqCommercialVacuum"):
    note = ("Commercial upright vacuum (~1.2 x 1 x 3.8 ft): grey power head at the front, navy cloth bag on a "
            "chrome handle, fill tube, orange cord wrapped on two hooks at the back (+Y).")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Head", (-0.88, -0.78, 0.08), (0.88, 0.42, 0.55), "ceq_mach", bev=0.13, seg=2, taper=(0.96, 0.9))
        a.rbox("Bumper", (-0.91, -0.81, 0.1), (0.91, 0.38, 0.24), "rubber", bev=0.05)
        a.rbox("HeadStripe", (-0.6, -0.76, 0.33), (0.6, -0.69, 0.43), "ceq_blue", bev=0.02, rot=(R(-6), 0, 0))
        for s in (-1, 1):
            a.rbox(f"Glide{s}", (s * 0.6 - 0.12, -0.7, 0.0), (s * 0.6 + 0.12, -0.5, 0.1), "rubber", bev=0.02)
            wheel(a, f"R{s}", (s * 0.72, 0.42, 0.24), 0.24, 0.14, axis="x", hub="ceq_mach", seg=14)
        a.tube("Axle", (-0.8, 0.42, 0.24), (0.8, 0.42, 0.24), 0.035, 0.035, "steel", seg=6)
        a.rbox("Yoke", (-0.35, 0.0, 0.4), (0.35, 0.5, 0.9), "ceq_mach", bev=0.08, seg=2)
        a.rbox("Pedal", (0.35, 0.2, 0.4), (0.6, 0.5, 0.48), "black", bev=0.02)

        def hy(z):
            return 0.32 + 0.2 * (z - 0.8) / 4.65
        a.tube("Handle", (0, hy(0.8), 0.8), (0, hy(5.45), 5.45), 0.07, 0.07, "chrome", seg=10)
        a.tube("Grip", (0, hy(5.3), 5.3), (0, hy(5.72), 5.72), 0.1, 0.09, "black", seg=12, cap_round=0.5)
        a.rbox("Switch", (-0.06, hy(5.35) - 0.16, 5.25), (0.06, hy(5.35) - 0.05, 5.42), "ceq_chem_red", bev=0.02)
        # cloth bag in front of the handle
        secs = []
        for z, hx_, hy_ in ((1.25, 0.3, 0.24), (1.45, 0.42, 0.33), (2.2, 0.48, 0.37), (3.1, 0.47, 0.36),
                            (4.0, 0.45, 0.34), (4.65, 0.4, 0.3), (4.9, 0.24, 0.18)):
            secs.append(RR(hx_, hy_, min(hx_, hy_) * 0.9, z, 0.0, hy(z) - 0.45))
        loft(a, "Bag", smooth(secs, 2), "ceq_vac_bag", k=5, cap0=True, cap1=True)
        a.lathe("BagCollar", [(0, 1.12), (0.24, 1.12), (0.27, 1.18), (0.27, 1.3), (0, 1.3)], "ceq_mach", seg=14,
                loc=(0, hy(1.2) - 0.45, 0))
        a.rbox("Spout", (-0.15, hy(1.0) - 0.45, 0.85), (0.15, hy(1.0) + 0.0, 1.2), "ceq_mach", bev=0.05)
        a.lathe("BagTop", [(0, 4.82), (0.2, 4.82), (0.22, 4.9), (0.18, 4.98), (0, 5.0)], "ceq_mach", seg=12,
                loc=(0, hy(4.9) - 0.45, 0))
        a.rbox("BagHook", (-0.05, hy(4.95) - 0.3, 4.9), (0.05, hy(4.95) + 0.02, 4.98), "ceq_mach", bev=0.015)
        # fill tube from the yoke up the right side into the bag top
        tube_path(a, "FillTube", cr([(0.25, 0.35, 0.85), (0.32, hy(1.6) - 0.15, 1.6), (0.36, hy(3.0) - 0.22, 3.0),
                                     (0.33, hy(4.5) - 0.3, 4.5), (0.18, hy(4.85) - 0.45, 4.85)], 4), 0.07,
                  "ceq_mach", k=10)
        # cord hooks on the back of the handle + cord loops
        for k, z in enumerate((2.1, 4.6)):
            yb = hy(z)
            a.rbox(f"CHook{k}", (-0.17, yb + 0.03, z - 0.05), (0.17, yb + 0.24, z + 0.05), "ceq_mach", bev=0.02)
            tip0, tip1 = (z, z + 0.14) if k else (z - 0.14, z)
            a.rbox(f"CHookTip{k}", (-0.17, yb + 0.18, tip0), (0.17, yb + 0.24, tip1), "ceq_mach", bev=0.02)
        for i in range(4):
            xo = -0.12 + 0.08 * i
            pts = []
            for t in range(9):
                ang = math.pi * t / 8
                pts.append((xo, hy(4.6) + 0.14 + 0.08 * math.cos(ang), 4.6 + 0.06 + 0.05 * math.sin(ang)))
            for t in range(9):
                ang = math.pi * t / 8
                pts.append((xo, hy(2.1) + 0.14 - 0.08 * math.cos(ang), 2.1 - 0.06 - 0.05 * math.sin(ang)))
            tube_path(a, f"Cord{i}", pts, 0.03, "ceq_cord", k=6, closed=True)
        tube_path(a, "CordIn", cr([(0.0, hy(2.0) + 0.14, 2.04), (0.06, hy(1.6) + 0.12, 1.6),
                                   (0.1, 0.45, 1.0), (0.12, 0.42, 0.85)], 3), 0.03, "ceq_cord", k=6)


# ------------------------------------------------------------------ 5 heavy shelving
def heavy_shelving(lib, name="HqHeavyShelving"):
    note = ("Heavy-duty pallet-style steel shelving 7 x 2 x 7 ft (10.5 x 3.0 x 10.5): blue uprights, orange step "
            "beams, 4 galvanised wire decks (tops at z 0.55, 3.8, 7.05, 10.3). Front = -Y.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        W, D, H = 10.5, 3.0, 10.5
        hx, hy = W / 2 - 0.12, D / 2 - 0.12
        levels = (0.55, 3.8, 7.05, 10.3)
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * hx, sy * hy
                a.rbox(f"Up{sx}{sy}", (x - 0.12, y - 0.12, 0.04), (x + 0.12, y + 0.12, H), "ceq_rack_blue", bev=0.025)
                a.rbox(f"FootP{sx}{sy}", (x - 0.2, y - 0.2, 0.0), (x + 0.2, y + 0.2, 0.05), "ceq_rack_blue")
                if sy == -1:   # slot holes up the front face of the front uprights
                    for k in range(19):
                        z = 0.9 + k * 0.5
                        a.rbox(f"Hole{sx}{k}", (x - 0.035, y - 0.125, z), (x + 0.035, y - 0.11, z + 0.2), "black")
            # side frame bracing (blue): horizontals + zig-zag diagonals
            x = sx * hx
            for z in (0.35, 10.1):
                a.tube(f"SideH{sx}{z}", (x, -hy, z), (x, hy, z), 0.05, 0.05, "ceq_rack_blue", seg=6)
            zs = [0.35, 2.8, 5.25, 7.7, 10.1]
            for k in range(4):
                y0, y1 = (-hy, hy) if k % 2 == 0 else (hy, -hy)
                a.tube(f"Diag{sx}{k}", (x, y0, zs[k]), (x, y1, zs[k + 1]), 0.045, 0.045, "ceq_rack_blue", seg=6)
        for i, z in enumerate(levels):
            for sy in (-1, 1):
                y = sy * hy
                ylo, yhi = sorted((y - sy * 0.08, y + sy * 0.12))
                a.rbox(f"Beam{i}{sy}", (-hx, ylo, z - 0.42), (hx, yhi, z), "ceq_rack_orange", bev=0.025)
                for sx in (-1, 1):
                    a.rbox(f"Conn{i}{sy}{sx}", (sx * hx - sx * 0.12 - 0.12, ylo - 0.01, z - 0.55),
                           (sx * hx - sx * 0.12 + 0.12, yhi + 0.01, z + 0.0), "ceq_rack_orange")
            # wire deck: plate + raised wires + support channels
            a.rbox(f"Deck{i}", (-hx + 0.1, -hy + 0.02, z - 0.06), (hx - 0.1, hy - 0.02, z), "ceq_galv", bev=0.015)
            for k in range(7):
                x = -hx + 0.75 + k * (2 * hx - 1.5) / 6
                a.rbox(f"Wire{i}{k}", (x - 0.02, -hy + 0.04, z), (x + 0.02, hy - 0.04, z + 0.03), "ceq_galv")
            for k in range(3):
                x = -hx * 0.6 + k * hx * 0.6
                a.rbox(f"Chan{i}{k}", (x - 0.08, -hy, z - 0.3), (x + 0.08, hy, z - 0.05), "ceq_galv")


# ------------------------------------------------------------------ 6 ladder rack
def ladder_rail(a, role, x0, x1, y0, y1, z, sw, hz=0.07):
    """Ladder rail lying on its side: runs along X, web out from the wall (y0..y1), flanges top/bottom."""
    a.rbox(role, (x0, y0, z - hz), (x1, y1, z + hz), sw, bev=0.025)


def ladder_rack(lib, name="HqLadderRack"):
    note = ("Wall ladder rack (pivot = back centre, wall-mounted): two strut-channel standards with J-arms. Upper "
            "arms hold a 16 ft aluminium extension ladder (retracted, two sections, 12.75 long), lower arms a 6 ft "
            "orange fibreglass step ladder (folded), both hung on their sides. Mount with the bottom ~1.5 above the "
            "floor.")
    with lib.asset(name, category=CAT, collision="Box", pivot="wall", notes=note) as a:
        L = 12.75
        xs = (-4.0, 4.0)
        for i, x in enumerate(xs):
            a.rbox(f"Std{i}", (x - 0.14, -0.14, 0.0), (x + 0.14, 0.0, 6.3), "steel", bev=0.02)
            a.rbox(f"StdSlot{i}", (x - 0.05, -0.15, 0.2), (x + 0.05, -0.13, 6.1), "steel_dk")
            for k, z in enumerate((0.3, 3.0, 6.1)):
                disc_y(a, f"Bolt{i}{k}", x, -0.14, z, 0.05, 0.03, "chrome", seg=6)
            for z, ln, tag in ((3.35, 1.28, "U"), (0.3, 1.05, "L")):
                a.rbox(f"Arm{tag}{i}", (x - 0.1, -ln, z - 0.18), (x + 0.1, -0.1, z), "blk_metal", bev=0.025)
                a.rbox(f"Lip{tag}{i}", (x - 0.1, -ln, z - 0.18), (x + 0.1, -ln + 0.12, z + 0.32), "blk_metal",
                       bev=0.025)
                a.rbox(f"Pad{tag}{i}", (x - 0.11, -ln + 0.12, z - 0.02), (x + 0.11, -0.12, z + 0.02), "rubber")
        # extension ladder: base section (wall side) and fly section in front, rails along X
        zb = 3.35 + 0.02 + 0.07       # bottom rail sits on the upper arms
        x0, x1 = -L / 2, L / 2
        secs = (("Base", -0.14, -0.58, zb, zb + 2.15), ("Fly", -0.6, -1.02, zb + 0.12, zb + 2.03))
        for tag, ya, yb, za, zt in secs:
            ladder_rail(a, f"{tag}RailB", x0 + (0.0 if tag == "Base" else 0.5), x1 - (0.0 if tag == "Base" else 0.3),
                        yb, ya, za, "ceq_alu")
            ladder_rail(a, f"{tag}RailT", x0 + (0.0 if tag == "Base" else 0.5), x1 - (0.0 if tag == "Base" else 0.3),
                        yb, ya, zt, "ceq_alu")
            n = 9
            for k in range(n):
                x = x0 + 0.75 + k * (L - 1.5) / (n - 1) + (0.4 if tag == "Fly" else 0.0)
                if x > x1 - 0.4:
                    continue
                a.tube(f"{tag}Rung{k}", (x, (ya + yb) / 2, za + 0.05), (x, (ya + yb) / 2, zt - 0.05), 0.085, 0.085,
                       "ceq_alu", seg=6)
        # base shoes (rubber feet) at the -X end, rung locks + guide brackets
        for k, z in enumerate((zb, zb + 2.15)):
            a.rbox(f"Shoe{k}", (x0 - 0.3, -0.62, z - 0.16), (x0 + 0.15, -0.1, z + 0.16), "rubber", bev=0.04)
            a.rbox(f"Guide{k}", (x1 - 0.5, -1.06, z - 0.1 + (0.12 if k == 0 else -0.12)),
                   (x1 - 0.2, -0.1, z + 0.1 + (0.12 if k == 0 else -0.12)), "ceq_alu", bev=0.02)
            a.rbox(f"Lock{k}", (x0 + 1.2, -1.08, z - 0.12 + (0.12 if k == 0 else -0.12)),
                   (x0 + 1.55, -0.56, z + 0.12 + (0.12 if k == 0 else -0.12)), "ceq_fg_orange", bev=0.03)
        # step ladder (6 ft, folded), hung on its side on the lower arms: top cap at +X, feet at -X
        L2 = 9.0
        sx0, sx1 = -L2 / 2, L2 / 2
        zl = 0.3 + 0.02 + 0.06
        def half_w(x):          # rail spacing narrows toward the top cap
            return 1.3 - 0.33 * (x - sx0) / L2
        zc = zl + half_w(sx0)
        # front section: two rails (tapering) + flat steps
        for s in (-1, 1):
            p0 = Vector((sx0, -0.5, zc + s * half_w(sx0)))
            p1 = Vector((sx1 - 0.3, -0.5, zc + s * half_w(sx1 - 0.3)))
            ang = math.atan2(p1.z - p0.z, p1.x - p0.x)
            rl = a.rbox(f"SRail{s}", (-(p1 - p0).length / 2, -0.24, -0.06), ((p1 - p0).length / 2, 0.24, 0.06),
                        "ceq_fg_orange", bev=0.025, rot=(0, -ang, 0))
            rl.location = (p0 + p1) / 2
            # rear section rails, nested behind (toward the wall)
            q0 = Vector((sx0 + 0.15, -0.88, zc + s * (half_w(sx0) - 0.05)))
            q1 = Vector((sx1 - 0.5, -0.88, zc + s * (half_w(sx1 - 0.5) - 0.02)))
            ang2 = math.atan2(q1.z - q0.z, q1.x - q0.x)
            rr_ = a.rbox(f"RRail{s}", (-(q1 - q0).length / 2, -0.13, -0.055), ((q1 - q0).length / 2, 0.13, 0.055),
                         "ceq_fg_orange", bev=0.02, rot=(0, -ang2, 0))
            rr_.location = (q0 + q1) / 2
            a.rbox(f"SFoot{s}", (sx0 - 0.12, -0.78, zc + s * half_w(sx0) - 0.1),
                   (sx0 + 0.25, -0.24, zc + s * half_w(sx0) + 0.1), "rubber", bev=0.03)
            # spreader brace (folded flat along the rail)
            a.rbox(f"Spread{s}", (sx1 - 3.6, -0.78, zc + s * (half_w(sx1 - 3.0) - 0.2) - 0.03),
                   (sx1 - 2.2, -0.62, zc + s * (half_w(sx1 - 3.0) - 0.2) + 0.03), "steel", bev=0.01)
        for k in range(5):
            x = sx0 + 1.4 + k * 1.5
            hw = half_w(x) - 0.04
            a.rbox(f"Step{k}", (x - 0.22, -0.72, zc - hw), (x + 0.22, -0.27, zc + hw), "ceq_alu", bev=0.02)
        for k in range(3):
            x = sx0 + 1.6 + k * 2.6
            hw = half_w(x) - 0.06
            a.rbox(f"RBrace{k}", (x - 0.06, -0.94, zc - hw), (x + 0.06, -0.82, zc + hw), "ceq_alu", bev=0.015)
        # top cap (black, with tool slot)
        hw = half_w(sx1 - 0.3) + 0.1
        a.rbox("TopCap", (sx1 - 0.6, -1.0, zc - hw), (sx1, -0.12, zc + hw), "black", bev=0.06, seg=2)
        a.rbox("TopSlot", (sx1 - 0.01, -0.75, zc - 0.25), (sx1 + 0.005, -0.35, zc + 0.25), "panel_dk")


# ------------------------------------------------------------------ 7 spill pallet + drums
def drum(a, tag, x, y, z0, sw):
    """55 gal poly drum (2.94 dia x 4.3): two rolling ribs, top chime, two bungs."""
    r = 1.45
    prof = smooth_profile([(0.0, 0.0), (r - 0.12, 0.0), (r - 0.04, 0.06), (r, 0.2), (r, 1.2), (r + 0.04, 1.3),
                           (r, 1.42), (r, 2.85), (r + 0.04, 2.95), (r, 3.07), (r, 4.1), (r - 0.04, 4.24),
                           (r - 0.12, 4.3), (r - 0.2, 4.24), (0.0, 4.24)], 1)
    a.lathe(f"Drum{tag}", prof, sw, seg=22, loc=(x, y, z0))
    for k, (bx, by, br) in enumerate(((0.75, -0.55, 0.15), (-0.8, 0.5, 0.11))):
        a.lathe(f"Bung{tag}{k}", [(0, 4.2), (br, 4.2), (br, 4.3), (br - 0.03, 4.33), (0, 4.33)], "black", seg=10,
                loc=(x + bx, y + by, z0))
    arc_panel(a, f"Label{tag}", x, y, r - 0.01, r + 0.012, 235, 305, 1.7, 2.6, "ceq_white" if sw != "ceq_drum_white"
              else "ceq_drum_blue", n=6)


def spill_pallet(lib, name="HqSpillPalletDrums"):
    note = ("Yellow 4-drum spill containment pallet (4 x 4 ft = 6 x 6, deck at 1.42) with a grate deck and fork "
            "pockets, 2 blue + 2 white 55 gal poly drums. Collision Box.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        h = 1.35
        loft(a, "Sump", [RR(2.88, 2.88, 0.22, 0.0), RR(2.92, 2.92, 0.24, 0.06), RR(3.0, 3.0, 0.25, h - 0.08),
                         RR(3.0, 3.0, 0.25, h), RR(2.84, 2.84, 0.15, h), RR(2.8, 2.8, 0.14, 0.35)],
             "ceq_safety", k=4, cap1=True)
        # fork pockets: dark recesses on the -Y and +Y faces, ribs on the X faces
        for s in (-1, 1):
            for px in (-1.4, 1.4):
                ylo, yhi = sorted((s * 2.86, s * 2.985))
                a.rbox(f"Pocket{s}{px}", (px - 0.6, ylo, 0.12), (px + 0.6, yhi, 0.62), "panel_dk", bev=0.02)
            for k in range(3):
                xlo, xhi = sorted((s * 2.9, s * 3.04))
                a.rbox(f"Rib{s}{k}", (xlo, -1.8 + k * 1.8 - 0.1, 0.15), (xhi, -1.8 + k * 1.8 + 0.1, h - 0.15),
                       "ceq_safety", bev=0.02)
        # grate deck
        z = h - 0.1
        for s in (-1, 1):
            a.rbox(f"GFrameX{s}", (-2.86, s * 2.79 - 0.07, z), (2.86, s * 2.79 + 0.07, z + 0.1), "ceq_safety_dk")
            a.rbox(f"GFrameY{s}", (s * 2.79 - 0.07, -2.86, z), (s * 2.79 + 0.07, 2.86, z + 0.1), "ceq_safety_dk")
        for k in range(11):
            c = -2.5 + k * 0.5
            a.rbox(f"GBarX{k}", (-2.8, c - 0.04, z), (2.8, c + 0.04, z + 0.09), "ceq_safety_dk")
            a.rbox(f"GBarY{k}", (c - 0.04, -2.8, z), (c + 0.04, 2.8, z + 0.08), "ceq_safety_dk")
        z0 = z + 0.09
        for i, (dx, dy, sw) in enumerate(((-1.48, -1.48, "ceq_drum_blue"), (1.48, -1.48, "ceq_drum_white"),
                                         (-1.48, 1.48, "ceq_drum_white"), (1.48, 1.48, "ceq_drum_blue"))):
            drum(a, str(i), dx, dy, z0, sw)


# ------------------------------------------------------------------ 8 eyewash station
def eyewash(lib, name="HqEyewashStation"):
    note = ("Wall-mounted eyewash (pivot = back centre): stainless bowl with two yellow-capped spray heads, green "
            "push flag on the right, supply + drain pipes into the wall, green EYE WASH sign above. Mount with the "
            "bottom ~3.0 above the floor (bowl rim ~5.0 = 40 in).")
    with lib.asset(name, category=CAT, collision="Box", pivot="wall", notes=note) as a:
        zb, yc = 1.0, -0.92
        a.lathe("Bowl", smooth_profile([(0.0, 0.0), (0.14, 0.0), (0.24, 0.08), (0.5, 0.3), (0.68, 0.48), (0.73, 0.53),
                                        (0.7, 0.57), (0.64, 0.52), (0.46, 0.34), (0.2, 0.14), (0.0, 0.13)], 2),
                "steel", seg=24, loc=(0, yc, zb))
        for s in (-1, 1):
            x = s * 0.2
            a.lathe(f"Head{s}", [(0, 0.1), (0.06, 0.1), (0.06, 0.4), (0.09, 0.42), (0.09, 0.47), (0, 0.47)], "chrome",
                    seg=10, loc=(x, yc, zb))
            a.lathe(f"Cap{s}", [(0, 0.44), (0.13, 0.44), (0.14, 0.5), (0.11, 0.56), (0, 0.57)], "ceq_yellow",
                    seg=12, loc=(x, yc, zb))
        a.tube("Feed", (-0.2, yc, zb + 0.13), (0.2, yc, zb + 0.13), 0.04, 0.04, "chrome", seg=8)
        # bracket
        a.rbox("WallPlate", (-0.4, -0.06, zb - 0.3), (0.4, 0.0, zb + 0.4), "steel", bev=0.02)
        a.rbox("Arm", (-0.08, -0.78, zb - 0.02), (0.08, -0.05, zb + 0.08), "steel", bev=0.02)
        # drain: tail down, elbow back into the wall
        tube_path(a, "Drain", cr([(0, yc, zb + 0.05), (0, yc, zb - 0.5), (0, yc + 0.12, zb - 0.75),
                                  (0, -0.45, zb - 0.84), (0, 0.0, zb - 0.84)], 3), 0.09, "chrome", k=10)
        a.lathe("DrainFlange", [(0, 0), (0.18, 0), (0.18, 0.04), (0, 0.05)], "chrome", seg=12,
                loc=(0, 0.0, zb - 0.84), rot=(R(90), 0, 0))
        # supply: from the wall on the right, valve with the push flag, into the bowl
        tube_path(a, "Supply", cr([(0.48, 0.0, zb + 0.12), (0.48, -0.4, zb + 0.12), (0.4, -0.7, zb + 0.12),
                                   (0.2, -0.85, zb + 0.14)], 3), 0.06, "chrome", k=10)
        a.lathe("SupFlange", [(0, 0), (0.14, 0), (0.14, 0.04), (0, 0.05)], "chrome", seg=12,
                loc=(0.48, 0.0, zb + 0.12), rot=(R(90), 0, 0))
        a.rbox("Valve", (0.38, -0.5, zb + 0.02), (0.58, -0.3, zb + 0.22), "brass", bev=0.03)
        a.tube("Stem", (0.58, -0.4, zb + 0.12), (0.7, -0.4, zb + 0.12), 0.03, 0.03, "chrome", seg=6)
        a.tube("FlagRod", (0.7, -0.4, zb + 0.12), (0.72, -1.53, zb + 0.3), 0.025, 0.025, "chrome", seg=6)
        a.rbox("Flag", (0.6, -1.58, zb + 0.05), (0.9, -1.48, zb + 0.6), "ceq_sign_grn", bev=0.03)
        # sign
        s0, s1 = zb + 1.05, zb + 2.6
        a.rbox("Sign", (-1.0, -0.06, s0), (1.0, 0.0, s1), "ceq_sign_grn", bev=0.02)
        for (x0, z0, x1, z1) in ((-0.92, s0 + 0.07, 0.92, s0 + 0.1), (-0.92, s1 - 0.1, 0.92, s1 - 0.07),
                                 (-0.92, s0 + 0.07, -0.89, s1 - 0.07), (0.89, s0 + 0.07, 0.92, s1 - 0.07)):
            a.rbox(f"Border{x0}{z0}", (x0, -0.075, z0), (x1, -0.055, z1), "ceq_white")
        label_text(a, "SignTxt", "EYE WASH", 0.0, -0.06, s0 + 0.2, 0.32, "ceq_white", fit=1.6)
        # eye icon: lens + iris + pupil
        ez = s0 + 1.0
        lens = []
        for i in range(17):
            t = math.pi * i / 16
            lens.append((-0.5 + 1.0 * i / 16, ez + 0.26 * math.sin(t)))
        for i in range(1, 16):
            lens.append((0.5 - 1.0 * i / 16, ez - 0.26 * math.sin(math.pi * i / 16)))
        M = signs.frame(X, -Y, (0, -0.06, 0))
        signs.prism(a, "Lens", lens, 0.02, 0.006, "ceq_white", M)
        signs.prism(a, "Iris", circle_pts(0.0, ez, 0.19, 16), 0.035, 0.006, "ceq_sign_grn", M)
        signs.prism(a, "Pupil", circle_pts(0.0, ez, 0.08, 12), 0.05, 0.006, "ceq_white", M)


# ------------------------------------------------------------------ 9 spill kit
def spill_kit(lib, name="HqSpillKit"):
    note = ("Yellow wheeled spill kit bin (95 gal): front (-Y) has a white SPILL KIT label, wheels + handle at the "
            "back. Lid is HqSpillKit_Lid, hinge along its back edge (y ~1.72, z ~4.45), opens up and back.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        z0, z1 = 0.35, 4.4
        secs = [RR(1.42, 1.48, 0.22, z0, 0, -0.12), RR(1.46, 1.52, 0.26, z0 + 0.08, 0, -0.1),
                RR(1.62, 1.7, 0.3, z1, 0, 0.08)]
        loft(a, "Body", secs, "ceq_safety", k=5, cap0=True, cap1=True, wn=True)
        a.rbox("Rim", (-1.7, -1.67, z1 - 0.22), (1.7, 1.83, z1), "ceq_safety", bev=0.06, seg=2)
        a.rbox("Foot", (-1.1, -1.62, 0.0), (1.1, -1.15, 0.42), "ceq_safety_dk", bev=0.05)
        for s in (-1, 1):
            wheel(a, f"W{s}", (s * 1.5, 1.2, 0.48), 0.48, 0.3, axis="x", hub="ceq_mach", seg=18)
            xlo, xhi = sorted((s * 1.0, s * 1.38))
            a.rbox(f"WheelHousing{s}", (xlo, 0.85, 0.3), (xhi, 1.62, 1.1), "ceq_safety_dk", bev=0.05)
            a.rbox(f"HandleArm{s}", (s * 1.2 - 0.08, 1.7, z1 - 0.5), (s * 1.2 + 0.08, 2.02, z1 - 0.3), "ceq_safety_dk",
                   bev=0.03)
        a.tube("Axle", (-1.66, 1.2, 0.48), (1.66, 1.2, 0.48), 0.05, 0.05, "steel", seg=8)
        a.tube("Handle", (-1.3, 1.98, z1 - 0.4), (1.3, 1.98, z1 - 0.4), 0.08, 0.08, "ceq_safety_dk", seg=10)
        # label: white panel with black border bands and SPILL KIT
        yf = -1.6
        a.rbox("Label", (-1.25, yf - 0.03, 2.0), (1.25, yf + 0.02, 3.6), "ceq_white", bev=0.02)
        for zz in (2.08, 3.42):
            a.rbox(f"LBand{zz}", (-1.15, yf - 0.045, zz), (1.15, yf - 0.025, zz + 0.1), "black")
        label_text(a, "LTxt", "SPILL KIT", 0.0, yf - 0.03, 2.55, 0.52, "black", fit=2.1)
        # lid (moving)
        lid = a.rbox("Lid", (-1.76, -1.78, z1), (1.76, 1.82, z1 + 0.22), "ceq_safety", bev=0.08, seg=2, keep=True)
        lip = a.rbox("LidLip", (-0.6, -1.88, z1 - 0.05), (0.6, -1.7, z1 + 0.18), "ceq_safety", bev=0.04, keep=True)
        join_parts(a, [lid, lip])
        for s in (-1, 1):
            a.tube(f"Hinge{s}", (s * 1.1 - 0.3, 1.86, z1 + 0.02), (s * 1.1 + 0.3, 1.86, z1 + 0.02), 0.06, 0.06,
                   "ceq_safety_dk", seg=8)


# ------------------------------------------------------------------ 10 chemical dispenser
def chem_jug(a, tag, x, y, z, sw):
    """1 gallon chemical jug (0.74 x 0.74 x 1.38) with a black cap and white label."""
    secs = [RR(0.34, 0.34, 0.1, 0.0), RR(0.37, 0.37, 0.12, 0.04), RR(0.37, 0.37, 0.12, 0.95), RR(0.3, 0.3, 0.12, 1.12),
            C(0.11, 1.22), C(0.1, 1.26)]
    loft(a, f"Jug{tag}", secs, sw, k=4, cap0=True, cap1=True, M=Matrix.Translation((x, y, z)))
    a.lathe(f"JugCap{tag}", [(0, 1.24), (0.13, 1.24), (0.13, 1.36), (0.11, 1.38), (0, 1.38)], "black", seg=10,
            loc=(x, y, z))
    a.rbox(f"JugLabel{tag}", (x - 0.28, y - 0.385, z + 0.28), (x + 0.28, y - 0.36, z + 0.8), "ceq_white", bev=0.01)
    a.rbox(f"JugBand{tag}", (x - 0.28, y - 0.392, z + 0.62), (x + 0.28, y - 0.38, z + 0.7), sw)


def chem_dispenser(lib, name="HqChemDispenser"):
    note = ("Wall-mounted 4-product chemical dilution dispenser (pivot = back centre): unit with 4 coloured "
            "buttons, water inlet + backflow valve on top, fill hose on the right, 4 one-gallon jugs (blue, green, "
            "red, purple) on a wall shelf below with pick-up tubes. Mount with the bottom (shelf) ~2.5 above the "
            "floor.")
    with lib.asset(name, category=CAT, collision="Box", pivot="wall", notes=note) as a:
        # shelf for the jugs
        a.rbox("Shelf", (-1.7, -1.0, 0.0), (1.7, 0.0, 0.1), "ceq_galv", bev=0.02)
        a.rbox("ShelfLip", (-1.7, -1.02, 0.0), (1.7, -0.94, 0.28), "ceq_galv", bev=0.02)
        a.rbox("ShelfBack", (-1.7, -0.06, 0.0), (1.7, 0.0, 0.5), "ceq_galv", bev=0.015)
        for s in (-1, 1):
            br = a.rbox(f"Brace{s}", (-0.04, -0.55, -0.04), (0.04, 0.55, 0.04), "ceq_galv", rot=(R(-40), 0, 0))
            br.location = (s * 1.5, -0.45, -0.35)
            a.rbox(f"BraceFoot{s}", (s * 1.5 - 0.08, -0.06, -0.8), (s * 1.5 + 0.08, 0.0, -0.1), "ceq_galv",
                   bev=0.012)
        chems = ("ceq_chem_blue", "ceq_chem_grn", "ceq_chem_red", "ceq_chem_purple")
        xs = (-1.2, -0.4, 0.4, 1.2)
        for i, (x, sw) in enumerate(zip(xs, chems)):
            chem_jug(a, str(i), x, -0.48, 0.1, sw)
        # dispenser unit
        u0, u1 = 2.35, 3.35
        a.rbox("BackPlate", (-1.65, -0.06, u0 - 0.05), (1.65, 0.0, u1 + 0.05), "ceq_mach", bev=0.02)
        a.rbox("Unit", (-1.55, -0.6, u0), (1.55, -0.05, u1), "paint_w", bev=0.09, seg=2)
        a.rbox("Hood", (-1.55, -0.66, u1 - 0.3), (1.55, -0.05, u1 + 0.02), "ceq_navy", bev=0.08, seg=2)
        for i, (x, sw) in enumerate(zip(xs, chems)):
            a.rbox(f"BtnPlate{i}", (x - 0.28, -0.62, u0 + 0.2), (x + 0.28, -0.58, u0 + 0.62), sw, bev=0.015)
            disc_y(a, f"Btn{i}", x, -0.62, u0 + 0.41, 0.12, 0.07, "ceq_white", seg=12)
            # metering tip + pick-up tube down to the jug cap
            a.lathe(f"Tip{i}", [(0, -0.12), (0.06, -0.12), (0.06, 0.02), (0, 0.02)], "black", seg=8,
                    loc=(x, -0.42, u0))
            tube_path(a, f"PickUp{i}", cr([(x, -0.42, u0 - 0.1), (x + 0.06, -0.52, u0 - 0.5), (x + 0.05, -0.5, 1.75),
                                           (x, -0.48, 1.45)], 3), 0.025, "ceq_tube", k=6)
        # water inlet: braided line from the wall valve down into the top, backflow preventer
        a.rbox("WallValve", (-0.15, -0.2, u1 + 0.45), (0.15, 0.0, u1 + 0.7), "brass", bev=0.03)
        a.lathe("ValveKnob", [(0, 0), (0.1, 0), (0.1, 0.06), (0, 0.07)], "ceq_chem_red", seg=10,
                loc=(0, -0.2, u1 + 0.57), rot=(R(90), 0, 0))
        tube_path(a, "Inlet", cr([(0.15, -0.1, u1 + 0.57), (0.45, -0.25, u1 + 0.5), (0.6, -0.32, u1 + 0.1),
                                  (0.6, -0.33, u1 - 0.1)], 3), 0.05, "steel", k=8)
        a.rbox("Backflow", (0.5, -0.45, u1 + 0.02), (0.72, -0.2, u1 + 0.3), "brass", bev=0.03)
        # fill hose from the right end, hanging in a loop with a shut-off nozzle
        tube_path(a, "FillHose", cr([(1.55, -0.35, u0 + 0.2), (1.75, -0.35, u0 + 0.05), (1.8, -0.4, 1.4),
                                     (1.78, -0.5, 0.9)], 4), 0.045, "ceq_tube", k=8)
        a.lathe("FillNozzle", [(0, -0.25), (0.06, -0.25), (0.07, 0.0), (0, 0.0)], "black", seg=8,
                loc=(1.78, -0.5, 0.9))
        a.rbox("HoseClip", (1.5, -0.45, u0 + 0.12), (1.62, -0.25, u0 + 0.3), "black", bev=0.02)


# ------------------------------------------------------------------ 11 laundry cart
def laundry_cart(lib, name="HqLaundryCart"):
    note = ("Canvas laundry cart on 4 swivel casters (~4.7 x 2.9 x 4.1): chrome rim frame, corner posts, galvanised "
            "base, canvas basket rolled over the rim (HqLaundryCart_CleanCanvas = inside of the basket).")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        hx, hy, zt = 2.25, 1.35, 4.0
        for sx in (-1, 1):
            for sy in (-1, 1):
                caster(a, f"{sx}{sy}", sx * (hx - 0.25), sy * (hy - 0.2), 0.68, r=0.22, w=0.14)
                a.tube(f"Post{sx}{sy}", (sx * hx, sy * hy, 0.65), (sx * hx, sy * hy, zt), 0.06, 0.06, "chrome", seg=10)
        a.rbox("Base", (-hx - 0.05, -hy - 0.05, 0.66), (hx + 0.05, hy + 0.05, 0.76), "ceq_galv", bev=0.025)
        # rim: rounded rectangle tube
        pts = []
        rc = 0.15
        for cx, cy, a0 in ((hx - rc, hy - rc, 0), (-hx + rc, hy - rc, 90), (-hx + rc, -hy + rc, 180),
                           (hx - rc, -hy + rc, 270)):
            for m in range(4):
                ang = R(a0 + 90 * m / 3)
                pts.append((cx + rc * math.cos(ang), cy + rc * math.sin(ang), zt))
        tube_path(a, "Rim", pts, 0.07, "chrome", k=8, closed=True)
        a.tube("MidRailF", (-hx, -hy, 2.2), (hx, -hy, 2.2), 0.045, 0.045, "chrome", seg=8)
        a.tube("MidRailB", (-hx, hy, 2.2), (hx, hy, 2.2), 0.045, 0.045, "chrome", seg=8)
        # canvas: up the outside with a slight belly, over the rim, down the inside to the floor
        bx, by = hx - 0.12, hy - 0.12
        out = [RR(bx - 0.08, by - 0.08, 0.3, 0.76), RR(bx, by, 0.32, 0.95), RR(bx + 0.06, by + 0.05, 0.34, 2.0),
               RR(bx + 0.04, by + 0.03, 0.34, 3.2), RR(bx + 0.1, by + 0.1, 0.3, 3.92), RR(bx + 0.21, by + 0.21, 0.28, zt),
               RR(bx + 0.2, by + 0.2, 0.26, zt + 0.1)]
        inn = [RR(bx + 0.06, by + 0.06, 0.26, zt + 0.08), RR(bx - 0.02, by - 0.02, 0.28, 3.85),
               RR(bx - 0.04, by - 0.04, 0.3, 2.0), RR(bx - 0.14, by - 0.14, 0.26, 0.92)]
        loft(a, "Canvas", out[:1] + smooth(out[1:], 2) + inn[:1], "ceq_canvas", k=4)
        loft(a, "CleanCanvas", inn, "ceq_canvas", k=4, cap1=True)


# ------------------------------------------------------------------ 12 broom rack
def push_broom(a, tag, x, y):
    """24 in push broom hung head-up: handle tip at z 0.9, block + bristles on top."""
    a.tube(f"BHandle{tag}", (x, y, 0.9), (x, y, 8.25), 0.075, 0.075, "oak", seg=8, cap_round=0.5)
    a.rbox(f"BBlock{tag}", (x - 1.45, y - 0.22, 8.2), (x + 1.45, y + 0.22, 8.55), "wood_dk", bev=0.05)
    a.rbox(f"BBristle{tag}", (x - 1.42, y - 0.2, 8.53), (x + 1.42, y + 0.2, 9.05), "ceq_bristle", bev=0.04,
           taper=(1.0, 1.12))
    a.tube(f"BBrace{tag}", (x, y, 7.4), (x + 0.6, y, 8.24), 0.03, 0.03, "steel", seg=6)
    a.rbox(f"BBraceFt{tag}", (x + 0.52, y - 0.05, 8.18), (x + 0.75, y + 0.05, 8.24), "steel")
    a.lathe(f"BFerrule{tag}", [(0, 8.0), (0.1, 8.0), (0.1, 8.22), (0, 8.22)], "steel", seg=10, loc=(x, y, 0))


def floor_squeegee(a, tag, x, y):
    """24 in floor squeegee hung head-down: rubber blade at the floor end, handle up to z 7.6."""
    a.tube(f"SHandle{tag}", (x, y, 0.42), (x, y, 7.6), 0.07, 0.07, "ceq_alu", seg=8, cap_round=0.5)
    a.lathe(f"SCap{tag}", [(0, 7.5), (0.085, 7.5), (0.085, 7.72), (0, 7.75)], "ceq_blue", seg=10, loc=(x, y, 0))
    a.rbox(f"SFrame{tag}", (x - 1.45, y - 0.1, 0.2), (x + 1.45, y + 0.1, 0.45), "ceq_mach", bev=0.04)
    a.rbox(f"SBlade{tag}", (x - 1.48, y - 0.05, 0.0), (x + 1.48, y + 0.05, 0.24), "rubber", bev=0.02)
    a.rbox(f"SSocket{tag}", (x - 0.12, y - 0.12, 0.42), (x + 0.12, y + 0.12, 0.7), "ceq_mach", bev=0.03)


def dustpan(a, tag, x, y):
    """Upright lobby dustpan hung by its handle hook loop: pan at the bottom (opening toward -Y)."""
    a.tube(f"DHandle{tag}", (x, y, 0.9), (x, y, 4.75), 0.06, 0.06, "black", seg=8)
    tube_path(a, f"DLoop{tag}", [(x, y, 4.7), (x, y - 0.02, 4.9), (x, y - 0.02, 5.08), (x, y, 5.12),
                                 (x, y + 0.02, 5.08), (x, y + 0.02, 4.9), (x, y, 4.7)], 0.03, "black", k=6)
    a.rbox(f"DBack{tag}", (x - 0.62, y - 0.06, 0.1), (x + 0.62, y + 0.04, 1.05), "ceq_mach", bev=0.04)
    a.rbox(f"DFloor{tag}", (x - 0.62, y - 0.85, 0.08), (x + 0.62, y + 0.04, 0.16), "ceq_mach", bev=0.03)
    for s in (-1, 1):
        a.rbox(f"DSide{tag}{s}", (x + s * 0.6 - 0.035, y - 0.75, 0.1), (x + s * 0.6 + 0.035, y + 0.0, 0.7),
               "ceq_mach", bev=0.02, taper=(1.0, 0.5))
    a.rbox(f"DLip{tag}", (x - 0.62, y - 0.92, 0.08), (x + 0.62, y - 0.8, 0.12), "rubber", bev=0.015)
    a.rbox(f"DCollar{tag}", (x - 0.1, y - 0.1, 0.85), (x + 0.1, y + 0.08, 1.2), "black", bev=0.03)


def broom_rack(lib, name="HqBroomRack"):
    note = ("Wall tool rack (pivot = back centre): aluminium rail with spring grips at z 5.0 holding 2 push brooms "
            "(heads up) and 2 floor squeegees (heads down), 2 lobby dustpans on hooks at the ends. No mops. "
            "Mount with the bottom ~0.3 above the floor.")
    with lib.asset(name, category=CAT, collision="Box", pivot="wall", notes=note) as a:
        zr = 5.0
        a.rbox("Rail", (-5.3, -0.25, zr - 0.2), (5.3, 0.0, zr + 0.2), "ceq_alu", bev=0.04)
        for s in (-1, 1):
            xlo, xhi = sorted((s * 5.3, s * 5.38))
            a.rbox(f"EndCap{s}", (xlo, -0.27, zr - 0.21), (xhi, 0.0, zr + 0.21), "black", bev=0.02)
        for k in range(5):
            disc_y(a, f"Screw{k}", -4.0 + k * 2.0, -0.25, zr, 0.05, 0.025, "chrome", seg=6)
        y = -0.55
        tools = ((-2.4, "B"), (-0.8, "S"), (0.8, "B"), (2.4, "S"))
        for i, (x, kind) in enumerate(tools):
            a.rbox(f"Grip{i}", (x - 0.18, -0.5, zr - 0.13), (x + 0.18, -0.2, zr + 0.13), "black", bev=0.03)
            if kind == "B":
                push_broom(a, str(i), x, y)
            else:
                floor_squeegee(a, str(i), x, y)
        for i, x in enumerate((-4.6, 4.6)):
            tube_path(a, f"Hook{i}", [(x, -0.2, zr + 0.0), (x, -0.4, zr + 0.0), (x, -0.55, zr + 0.06),
                                      (x, -0.6, zr + 0.2)], 0.035, "chrome", k=6)
            a.rbox(f"HookBase{i}", (x - 0.1, -0.27, zr - 0.1), (x + 0.1, -0.18, zr + 0.1), "chrome", bev=0.02)
            dustpan(a, str(i), x, -0.55)


# ------------------------------------------------------------------ 13 air compressor
def air_compressor(lib, name="HqAirCompressor"):
    note = ("60 gal vertical tank air compressor (~2.7 x 3.8 x 7.6): blue tank on 3 feet, twin cast pump + motor "
            "on the top saddle, yellow belt guard facing front (-Y), pressure switch + gauges, hose reel with a "
            "yellow air hose on a bracket on the front of the tank.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        rt = 1.2
        a.lathe("Tank", [(0, 0.35), (0.45, 0.37), (0.8, 0.44), (1.05, 0.58), (1.17, 0.78), (rt, 1.0), (rt, 5.5),
                         (1.17, 5.72), (1.05, 5.92), (0.8, 6.06), (0.45, 6.12), (0, 6.14)], "ceq_blue", seg=20)
        arc_panel(a, "Stripe", 0, 0, rt - 0.01, rt + 0.015, 0, 360, 4.9, 5.08, "ceq_yellow", n=20)
        arc_panel(a, "Label", 0, 0, rt - 0.01, rt + 0.012, 245, 295, 3.9, 4.6, "ceq_white", n=6)
        for k in range(3):
            t = R(90 + 120 * k)
            c, s = math.cos(t), math.sin(t)
            a.tube(f"Leg{k}", (0.8 * c, 0.8 * s, 0.6), (1.08 * c, 1.08 * s, 0.06), 0.08, 0.08, "blk_metal", seg=8)
            a.lathe(f"Pad{k}", [(0, 0), (0.18, 0), (0.18, 0.07), (0, 0.08)], "rubber", seg=10,
                    loc=(1.08 * c, 1.08 * s, 0))
        a.tube("DrainV", (0, 0, 0.4), (0, 0, 0.22), 0.05, 0.05, "brass", seg=8)
        a.rbox("Saddle", (-1.15, -0.5, 6.08), (1.15, 0.75, 6.2), "blk_metal", bev=0.02)
        # pump: crankcase + two finned cylinders in a V + heads
        a.rbox("Crank", (-1.05, -0.4, 6.18), (-0.25, 0.5, 6.75), "ceq_cast", bev=0.07, seg=2)
        fin = [(0, 0)]
        for k in range(4):
            z = 0.1 + k * 0.14
            fin += [(0.2, z), (0.3, z + 0.025), (0.2, z + 0.05)]
        fin += [(0.2, 0.7), (0, 0.7)]
        for s in (-1, 1):
            base = Vector((-0.65 + s * 0.18, 0.05, 6.65))
            rot = (0, R(28 * s), 0)
            a.lathe(f"Cyl{s}", fin, "ceq_cast", seg=10, loc=base, rot=rot)
            d = Matrix.Rotation(R(28 * s), 3, "Y") @ Vector((0, 0, 0.68))
            hd = a.rbox(f"CylHead{s}", (-0.27, -0.3, 0.0), (0.27, 0.3, 0.16), "ceq_alu", bev=0.04, rot=rot)
            hd.location = base + d
        tube_path(a, "Intercool", cr([(-1.05, -0.1, 7.32), (-0.9, -0.42, 7.5), (-0.4, -0.42, 7.5),
                                      (-0.25, -0.1, 7.32)], 3), 0.04, "brass", k=6)
        tube_path(a, "Discharge", cr([(-0.95, 0.35, 7.15), (-1.25, 0.55, 6.6), (-1.18, 0.6, 6.1),
                                      (-0.85, 0.6, 5.9)], 3), 0.045, "brass", k=6)
        # motor (axis along Y) with feet and junction box
        a.lathe("Motor", smooth_profile([(0, 0.0), (0.3, 0.0), (0.4, 0.08), (0.42, 0.2), (0.42, 0.95), (0.38, 1.08),
                                         (0.25, 1.15), (0, 1.15)], 1), "steel_dk", seg=14, loc=(0.55, -0.42, 6.68),
                rot=(R(-90), 0, 0))
        a.rbox("MotorFoot", (0.2, -0.2, 6.18), (0.9, 0.6, 6.34), "steel_dk", bev=0.02)
        a.rbox("JBox", (0.38, 0.0, 7.05), (0.72, 0.4, 7.25), "steel_dk", bev=0.03)
        # belt guard (front)
        poly = hull2d(circle_pts(-0.65, 6.95, 0.7, 20) + circle_pts(0.55, 6.68, 0.38, 14))
        M = signs.frame(X, -Y, (0, -0.4, 0))
        signs.prism(a, "Guard", poly, 0.28, 0.06, "ceq_yellow", M, both=True)
        for k in range(5):
            x = -1.0 + k * 0.18
            a.rbox(f"GuardSlot{k}", (x - 0.04, -0.7, 6.75), (x + 0.04, -0.67, 7.3), "panel_dk")
        # pressure switch, gauges, safety valve, regulator on a front manifold
        a.tube("Manifold", (0.0, -1.15, 5.6), (0.0, -1.45, 5.6), 0.07, 0.07, "brass", seg=8)
        a.rbox("Switch", (-0.22, -1.7, 5.5), (0.22, -1.42, 5.95), "plastic_g", bev=0.04)
        a.rbox("SwitchLever", (-0.06, -1.78, 5.8), (0.06, -1.68, 5.98), "ceq_chem_red", bev=0.02)
        for k, gx in enumerate((-0.38, 0.38)):
            a.tube(f"GNip{k}", (0.0, -1.5, 5.4), (gx, -1.5, 5.4), 0.03, 0.03, "brass", seg=6)
            disc_y(a, f"GRim{k}", gx, -1.45, 5.4, 0.12, 0.1, "chrome", seg=12)
            disc_y(a, f"GFace{k}", gx, -1.55, 5.4, 0.1, 0.015, "ceq_white", seg=12)
        a.tube("Tee", (0.0, -1.5, 5.62), (0.0, -1.5, 5.3), 0.05, 0.05, "brass", seg=8)
        a.lathe("SafetyV", [(0, 0), (0.05, 0), (0.05, 0.2), (0.07, 0.22), (0.02, 0.3), (0, 0.3)], "brass", seg=8,
                loc=(0.5, -0.7, 5.95))
        # hose reel on a bracket on the front of the tank, axis along X
        rc = Vector((0.0, -1.78, 2.65))
        for s in (-1, 1):
            a.rbox(f"ReelArm{s}", (s * 0.42 - 0.04, -1.85, 2.55), (s * 0.42 + 0.04, -1.08, 2.75), "blk_metal",
                   bev=0.015)
            a.lathe(f"Flange{s}", [(0, -0.02), (0.68, -0.02), (0.68, 0.02), (0, 0.02)], "ceq_navy",
                    seg=14, loc=(rc.x + s * 0.37, rc.y, rc.z), rot=(0, R(90), 0))
        prof = [(0.2, -0.365)]
        for k in range(5):
            z = -0.36 + k * 0.146
            prof += [(0.5, z), (0.56, z + 0.073)]
        prof += [(0.5, 0.365), (0.2, 0.365)]
        a.lathe("HoseWrap", prof, "ceq_hose_yel", seg=14, loc=rc, rot=(0, R(90), 0), closed=True)
        a.tube("ReelHub", (rc.x - 0.46, rc.y, rc.z), (rc.x + 0.46, rc.y, rc.z), 0.08, 0.08, "steel", seg=8)
        tube_path(a, "HoseLead", cr([(0.15, rc.y - 0.15, rc.z + 0.45), (0.15, rc.y - 0.45, rc.z + 0.4),
                                     (0.18, rc.y - 0.55, rc.z - 0.2), (0.15, rc.y - 0.5, rc.z - 0.75)], 3), 0.045,
                  "ceq_hose_yel", k=8)
        a.lathe("Coupler", [(0, -0.2), (0.06, -0.2), (0.07, -0.05), (0.06, 0.02), (0, 0.02)], "brass", seg=8,
                loc=(0.15, rc.y - 0.5, rc.z - 0.75))
        tube_path(a, "Feed", cr([(0.0, -1.5, 5.3), (0.25, -1.52, 4.5), (0.5, -1.6, 3.4), (0.5, -1.78, 2.9),
                                 (0.46, -1.78, 2.65)], 3), 0.04, "black", k=6)


# ------------------------------------------------------------------ 14 leaf bag stack
def leaf_bags(lib, name="HqLeafBagStack"):
    note = ("A stack of 6 folded kraft lawn/leaf bags (flat, banded) and 2 filled upright 30 gal paper leaf bags "
            "with leaves showing, ~6.6 x 3.5 x 4.4. Front = -Y. Collision Box.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        # flat stack, long side along X
        cx = -1.2
        for k in range(6):
            z = k * 0.07
            off = (0.04 * ((k * 37) % 5 - 2), 0.03 * ((k * 23) % 5 - 2))
            b = a.rbox(f"Flat{k}", (-2.2, -1.1, 0.0), (2.2, 1.1, 0.075), "ceq_kraft", bev=0.025)
            b.location = (cx + off[0], off[1], z + 0.0375)
            b.rotation_euler = (0, 0, R(1.5 * ((k * 7) % 5 - 2)))
        ztop = 6 * 0.07 + 0.005
        a.rbox("FlatPrint", (cx - 1.5, -0.7, ztop - 0.012), (cx + 0.6, 0.7, ztop + 0.004), "ceq_print_grn")
        leaf = [(0.0, -0.35), (0.12, -0.18), (0.22, 0.05), (0.15, 0.25), (0.0, 0.38), (-0.15, 0.25), (-0.22, 0.05),
                (-0.12, -0.18)]
        Mf = Matrix.Translation((cx + 1.2, 0.0, ztop - 0.01)) @ Matrix.Rotation(R(-90), 4, "X")
        signs.prism(a, "FlatLeaf", leaf, 0.02, 0.005, "ceq_leaf_org", Mf)
        for s in (-1, 1):
            a.rbox(f"Band{s}", (cx + s * 1.3 - 0.12, -1.14, -0.0), (cx + s * 1.3 + 0.12, 1.14, ztop + 0.03),
                   "ceq_kraft_dk", bev=0.02)
        # filled upright bags (base 2.0 x 1.5, 4.4 tall), top cuff rolled out, leaves heaped inside
        for i, (bx, by, yaw) in enumerate(((2.15, -0.75, 6.0), (2.3, 0.95, -9.0))):
            M = Matrix.Translation((bx, by, 0)) @ Matrix.Rotation(R(yaw), 4, "Z")
            secs = [RR(0.92, 0.66, 0.12, 0.0), RR(0.97, 0.71, 0.2, 0.08), RR(1.02, 0.78, 0.32, 1.4),
                    RR(1.0, 0.76, 0.3, 2.6), RR(0.97, 0.73, 0.26, 3.6), RR(0.99, 0.75, 0.25, 3.95)]
            loft(a, f"Bag{i}", secs[:1] + smooth(secs[1:], 2) + [RR(1.04, 0.8, 0.25, 4.1), RR(1.05, 0.81, 0.24, 4.22),
                                                  RR(0.95, 0.71, 0.22, 4.24), RR(0.9, 0.66, 0.22, 4.0)],
                 "ceq_kraft", k=4, cap0=True, M=M)
            loft(a, f"Leaves{i}", [RR(0.91, 0.67, 0.22, 4.02), RR(0.8, 0.58, 0.25, 4.28), RR(0.5, 0.36, 0.25, 4.42),
                                   RR(0.15, 0.12, 0.1, 4.48)], "ceq_leaf_brn", k=4, cap0=True, cap1=True, M=M)
            # print panel + leaf icon on the front, fold crease on the gusset sides
            p = a.rbox(f"Print{i}", (-0.65, -0.795, 1.3), (0.65, -0.77, 2.6), "ceq_print_grn", bev=0.01)
            p.data.transform(M @ Matrix.Translation(p.location))
            p.location = (0, 0, 0)
            Mi = M @ Matrix.Translation((0.0, -0.795, 1.95)) @ signs.frame(X, -Y, (0, 0, 0))
            signs.prism(a, f"Icon{i}", leaf, 0.02, 0.005, "ceq_kraft", Mi)
            for s in (-1, 1):
                cz = a.rbox(f"Crease{i}{s}", (s * 1.0 - 0.03, -0.4, 0.6), (s * 1.0 + 0.03, 0.4, 3.4),
                            "ceq_kraft_dk")
                cz.data.transform(M @ Matrix.Translation(cz.location))
                cz.location = (0, 0, 0)
            # a few loose leaves poking out of the heap
            for k in range(5):
                t = R(k * 72 + 20 * i)
                lf = a.rbox(f"Leaf{i}{k}", (-0.17, -0.12, -0.012), (0.17, 0.12, 0.012),
                            "ceq_leaf_org" if k % 2 else "ceq_leaf_brn", bev=0.008)
                lf.data.transform(M @ Matrix.Translation((0.55 * math.cos(t), 0.4 * math.sin(t), 4.3))
                                  @ Matrix.Rotation(t, 4, "Z") @ Matrix.Rotation(R(35 + 10 * k), 4, "X"))
                lf.location = (0, 0, 0)


if __name__ == "__main__":
    lib = Library("gen_cleaning_equipment")
    floor_scrubber(lib)
    carpet_extractor(lib)
    pressure_washer(lib)
    commercial_vacuum(lib)
    heavy_shelving(lib)
    ladder_rack(lib)
    spill_pallet(lib)
    eyewash(lib)
    spill_kit(lib)
    chem_dispenser(lib)
    laundry_cart(lib)
    broom_rack(lib)
    air_compressor(lib)
    leaf_bags(lib)
    lib.finish()
