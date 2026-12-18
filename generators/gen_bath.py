"""A3 bath fixtures: toilet, pedestal sink, bathtub, tub/shower fittings, shower stall, towel ring (ASSET_LIB.md 4.2).

Sizes copy the old Suburban House (reference/suburban-house/HouseFurniture.py toilet(), pedestal_sink(), bathtub(),
build_bath2() shower, build_masterbath() stall, towel_ring()). Front = -Y, 1 unit = 1 stud.

Brief
- Seen from standing height (avatar ~5) while scrubbing: players look down into the bowl, basin and tub.
- Style A, clean realistic (NightstandA): white porcelain from lofted/lathed profiles with rolled rims, chrome
  fittings, small bevels, smooth shading with crisp >35 deg edges.
- ToiletA ~1.8 W x 2.4 D x 3.2 H: seat top ~1.6. Silhouette: oval bowl on a waisted foot, upright tank
  behind it, lid raised against the tank. Parts: Bowl (foot + outer bowl + rolled rim), CleanBowl (inside,
  separate), Water, Deck (rear casting under the tank), Tank + TankLid, Seat + Lid (moving: kept), Hinges,
  flush Lever on a rosette (side of the tank, clear of the raised lid).
- PedestalSinkA ~2.1 W x 1.6 D x 3.6 H: rim 3.17. Silhouette: oval basin with a flat back on a slim flared
  column. Parts: Pedestal, Basin (rim + underside, flat back against the wall), CleanBasin, Drain, Faucet
  (base, body, swept spout, lever) on the back deck.
- BathtubA 5.2 W x 2.65 D x 2.0 H alcove tub: apron front, rolled rim, wide deck at the -X (drain) end with a
  deck-mounted filler (spout + two handles), drain and overflow plate. Parts: Shell, CleanTub (inside).
- ShowerCurtainTypeA: the tub/shower fittings for BathtubA's alcove (walls at x = +-2.6, back y = +1.325):
  straight curtain rod 5.2 long with wall flanges (r 0.055, so ShowerCurtainA's own 0.05 rod hides inside it),
  shower arm + head and valve trim + lever on the -X end wall. Non-colliding.
- ShowerStallA 4.85 x 4.85 x 7.55 corner stall: porcelain tray (CleanTray floor, drain), chrome posts/rails,
  glass front fixed panel + hinged door + right side panel (all CleanGlass*), door pull, head + valve on the
  back wall. Walls are the back (+Y) and left (-X).
- TowelRingA 0.84 W x 0.3 D x 1.0 H: wall rosette, post and sleeve, round ring. <= 600 tris.
- Budget: <= 4,000 tris each (towel ring <= 600).

Office restroom additions (ASSET_LIB.md 11)
- UrinalA (wall pivot): wall-hung porcelain urinal 1.4 W x 2.4 H, lofted out from the wall along a slanted rim
  plane (top near the wall, lip forward and low), CleanBowl inside. Chrome flush valve on a spud above, supply
  pipe into the wall on a rosette. Mount: porcelain bottom 1.55 above the floor -> lip ~2.0.
- StallPartitionA: 0.15 x 5 laminate side panel, 1.0 off the floor on two chrome posts with floor shoes and
  clamp brackets, aluminium top cap (top 6.4), wall angle brackets at the back (+Y) end.
- StallFrontA: hinge pilaster + strike pilaster (6.4) on floor shoes, headrail on the front face, wrap hinges,
  StallFrontA_Door (2.4 W, moving) with DoorLatch + DoorHook kept separate so they move with it.
- SinkCounterDoubleA: 8 x 1.5 solid-surface deck (top 3.0 above the floor) with 2 undermount ovals, apron front
  and returns, 3 steel wall brackets, 2 chrome faucets.
- PaperTowelDispenserA, HandDryerA, SoapDispenserA: wall pivot, small steel / white boxes with real detail.

Theater restroom additions (Big Boy Movies, ASSET_LIB.md 13): plain commercial, seen at standing height
- StallFrontWideA: accessible stall front 4.5 W x 6.4 H, same build as StallFrontA (shared stall_front_build), door
  3.2 W (moving, StallFrontWideA_Door) with U pulls on both faces joined into DoorLatch (moving), wide strike pilaster.
- SinkCounterTripleA: 15 x 2.7 wall-hung solid-surface counter, top 3.2, backsplash, apron + returns, 3 undermount
  ovals (CleanBasinL/C/R), 3 deck sensor faucets (gooseneck, sensor eye), 4 steel brackets.
- UrinalScreenA (wall pivot): 0.15 laminate panel 3.0 out from the wall x 4.5 tall (1.0-5.5 above the floor), round
  front corners, chrome wall angle brackets both faces, floor post + shoe + clamp near the front.
- GrabBarA / GrabBarLongA (wall pivot): stainless 1.5 in bar bent back to concealed flanges, 3.0 / 4.5 long,
  0.38 tall, 0.39 out. Silhouette: a long rounded U lying on its side.
- ToiletPaperHolderA (wall pivot): round stainless jumbo-roll housing r 0.64 x 0.56 deep, opening cut across the
  bottom showing the roll, paper tail, tear bar, key lock, level window.
- BabyChangingStationA (wall pivot): Koala-style horizontal unit, real size 4.4 W x 2.8 H x 0.51 deep closed: grey
  HDPE shell on the wall, cream bed folded up in front (CleanTable, moving: folds down on the bottom pins) with a
  grip recess and a label recess.
- DrinkingFountainA / DrinkingFountainPairA (wall pivot): stainless wall-hung bowl 1.9 W x 1.76 out x 0.95 H on a
  wall plate, CleanBasin, angled bubbler, front push bar, chrome P-trap into the wall; the pair is a hi-lo unit
  (high bowl 0.7 above the low one).
- RestroomSignMen / RestroomSignWomen / RestroomSignStaff (wall pivot): 0.8 x 0.8 navy plate, raised white
  pictograms from flat shapes (Staff = man | woman over the wheelchair symbol), braille dots. <= 600 tris.
- Budget: small decor <= 600 (bars, holder, signs), furniture <= 2,500, counter <= 4,000.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402

# office restroom swatches (A3 office additions)
PALETTE.update({
    "laminate_cg": ("B2B9C1", 0.45, 0.0, "SmoothPlastic", 0),   # cool grey stall laminate
    "paper_w": ("F3F0E8", 0.85, 0.0, "SmoothPlastic", 0),       # paper towel
    # theater restroom swatches (Big Boy Movies)
    "bath_koala_grey": ("A8A69F", 0.6, 0.0, "SmoothPlastic", 0),    # baby changing station shell (HDPE)
    "bath_koala_cream": ("E3DFD4", 0.6, 0.0, "SmoothPlastic", 0),   # baby changing station bed
    "bath_sign_navy": ("2B3D57", 0.5, 0.0, "SmoothPlastic", 0),     # restroom sign plates
})


# ------------------------------------------------------------------ loft helpers
def C(r, z, cx=0.0, cy=0.0, syf=1.0, syb=1.0):
    """Round section (radius r at height z); syf / syb stretch the front (-y) / back (+y) half."""
    return (r, r, r, z, cx, cy, syf, syb)


def RR(hx, hy, r, z, cx=0.0, cy=0.0):
    """Rounded-rectangle section."""
    return (hx, hy, r, z, cx, cy, 1.0, 1.0)


def smooth(secs, per=2):
    """Catmull-Rom through sections (all 8 numbers): soft porcelain curves, end sections kept exactly."""
    out = []
    P = [secs[0]] + list(secs) + [secs[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(per):
            t = k / per
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(8)))
    out.append(tuple(secs[-1]))
    return out


def loop_pts(s, k):
    """Rounded-rectangle loop, CCW from above, 4k points (half-step offset: a circle has no duplicate verts)."""
    hx, hy, r, z, cx, cy, syf, syb = s
    r = max(0.0, min(r, hx, hy))
    pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ccx, ccy = sx * (hx - r), sy * (hy - r)
        for m in range(k):
            a = R(a0) + (math.pi / 2) * (m + 0.5) / k
            x, y = ccx + r * math.cos(a), ccy + r * math.sin(a)
            y *= syf if y < 0 else syb
            pts.append((cx + x, cy + y, z))
    return pts


def loft(a, role, secs, swatch, k=6, cap0=False, cap1=False, closed=False, M=None, keep=False, sharp=35, wn=False):
    """Loft rounded-rect / round sections in order. Walk the profile so the visible side is on the right
    (up the outside, over the rim, down the inside): faces then face the viewer without recalculation.
    cap0 closes the first section facing -z, cap1 the last facing +z. M (rotation + translation) places it.
    wn: area-weighted normals, so big flat faces (tub apron, tank sides) shade flat right up to their
    rounded corners instead of picking up gradients from them."""
    bm = bmesh.new()
    loops = []
    for s in secs:
        row = []
        for p in loop_pts(s, k):
            v = Vector(p)
            if M is not None:
                v = M @ v
            row.append(bm.verts.new(v))
        loops.append(row)
    n = len(loops[0])
    L = len(loops)
    for j in range(L if closed else L - 1):
        A, B = loops[j], loops[(j + 1) % L]
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((A[i], A[i2], B[i2], B[i]))
    if cap0:
        bm.faces.new(list(reversed(loops[0])))
    if cap1:
        bm.faces.new(loops[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    ob = a._finish(role, bm, swatch, keep=keep, recalc=False, sharp=sharp)
    if wn:
        m = ob.modifiers.new("WN", "WEIGHTED_NORMAL")
        m.mode, m.weight, m.keep_sharp = "FACE_AREA", 50, True
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_apply(modifier="WN")
    return ob


def aim(p, d, spin=0.0):
    """Matrix putting local +Z along direction d at point p."""
    q = Vector((0, 0, 1)).rotation_difference(Vector(d).normalized())
    return Matrix.Translation(Vector(p)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, "Z")


def disc(a, role, p, d, prof, swatch, k=4, keep=False):
    """Round fitting (rosette, flange, trim plate, drain) from a (r, h) profile, standing out along d."""
    return loft(a, role, [C(r, h) for r, h in prof], swatch, k=k, cap0=True, cap1=True, M=aim(p, d), keep=keep)


def no_collide(a, *roles):
    """Mark parts non-colliding (all parts when no roles given). Merged meshes keep the first part's flag,
    so use it for every part of a swatch."""
    for ob in a.parts:
        if not roles or any(ob.name.endswith("_" + r) for r in roles):
            ob["collide"] = False


def join_parts(a, obs):
    """Join kept parts into the first one (one mesh for a moving piece made of several shapes)."""
    gone = {id(o) for o in obs[1:]}
    a.parts = [p for p in a.parts if id(p) not in gone]
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs):
        bpy.ops.object.join()


# ------------------------------------------------------------------ ToiletA
def toilet(lib, name="ToiletA"):
    with lib.asset(name, category="Bath", collision="Hull",
                   notes="Close-coupled toilet. CleanBowl = inside of the bowl (scrub). Seat and Lid are kept "
                         "separate so they can hinge later (hinge line y = 0.575, z = 1.50 before centring).") as a:
        yb = -0.25                      # bowl centre (front = -Y)
        SF, SB = 1.28, 1.12             # bowl stretch front / back: an elongated, slightly egg-shaped bowl
        bowl = [(0.40, 0.0), (0.43, 0.03), (0.41, 0.10), (0.35, 0.32), (0.34, 0.58), (0.40, 0.84), (0.52, 1.08),
                (0.62, 1.28), (0.67, 1.40), (0.665, 1.455), (0.62, 1.48), (0.55, 1.48), (0.50, 1.45)]
        loft(a, "Bowl", smooth([C(r, z, 0, yb, SF, SB) for r, z in bowl], 2), "porcelain", k=7, cap0=True)
        inside = [(0.50, 1.45), (0.47, 1.36), (0.41, 1.20), (0.32, 1.04), (0.22, 0.94), (0.12, 0.88)]
        loft(a, "CleanBowl", smooth([C(r, z, 0, yb, SF, SB) for r, z in inside], 2), "porcelain", k=7, cap1=True)
        # water surface: a flat disc meeting the bowl wall (radius of the inside at z 0.98)
        loft(a, "Water", [C(0.262, 0.98, 0, yb, SF, SB)], "glass", k=7, cap1=True)
        # rear casting behind the bowl, flush with the rim, and the neck the tank sits on
        loft(a, "Deck", smooth([RR(0.34, 0.31, 0.2, 0.0, 0, 0.45), RR(0.36, 0.33, 0.22, 0.04, 0, 0.45),
                                RR(0.33, 0.30, 0.2, 0.14, 0, 0.45), RR(0.32, 0.30, 0.2, 0.6, 0, 0.47),
                                RR(0.40, 0.28, 0.2, 1.05, 0, 0.58), RR(0.48, 0.27, 0.22, 1.38, 0, 0.62),
                                RR(0.46, 0.25, 0.2, 1.45, 0, 0.62)], 2), "porcelain", k=4, cap0=True, cap1=True,
             wn=True)
        loft(a, "Neck", [RR(0.40, 0.22, 0.12, 1.40, 0, 0.86), RR(0.44, 0.24, 0.14, 1.72, 0, 0.86)], "porcelain",
             k=3, cap0=True, cap1=True)
        # tank (slight taper in at the bottom) and overhanging lid
        ty, thy = 0.885, 0.265          # tank centre y / half depth -> front face y = 0.62
        loft(a, "Tank", [RR(0.80, 0.24, 0.08, 1.66, 0, ty), RR(0.85, thy, 0.10, 1.76, 0, ty),
                         RR(0.85, thy, 0.10, 3.02, 0, ty)], "porcelain", k=4, cap0=True, cap1=True, wn=True)
        loft(a, "TankLid", [RR(0.88, 0.295, 0.1, 3.0, 0, ty), RR(0.90, 0.31, 0.12, 3.06, 0, ty),
                            RR(0.90, 0.31, 0.12, 3.12, 0, ty), RR(0.87, 0.28, 0.1, 3.17, 0, ty)], "porcelain",
             k=4, cap0=True, cap1=True)
        # seat: closed ring section sitting on the rim
        seat = [(0.66, 1.475), (0.685, 1.51), (0.675, 1.565), (0.62, 1.595), (0.50, 1.595), (0.445, 1.57),
                (0.43, 1.52), (0.46, 1.475)]
        loft(a, "Seat", [C(r, z, 0, yb, SF, SB) for r, z in seat], "appliance", k=7, closed=True, keep=True)
        # hinges into the deck, against the seat back
        for sx in (-1, 1):
            a.tube(f"Hinge{'L' if sx < 0 else 'R'}", (sx * 0.38, 0.575, 1.50), (sx * 0.2, 0.575, 1.50), 0.055,
                   0.055, "chrome", seg=10, cap_round=0.6)
        # lid raised, hinge end down at the hinges, leaning back to touch the tank front
        lid = [C(0.62, 0.0), C(0.675, 0.012), C(0.685, 0.035), C(0.65, 0.065), C(0.55, 0.075)]
        lid = [(s[0], s[1], s[2], s[3], s[4], s[5], SF, SB) for s in lid]
        hinge_local = Vector((0, 0.685 * SB, 0.035))
        best = None
        for deg in range(-92, -104, -1):    # lean back until the lid face meets the tank front (y = 0.62)
            Rm = Matrix.Rotation(R(deg), 4, "X")
            hp = Rm @ hinge_local
            T = Matrix.Translation(Vector((0, 0.575, 1.52)) - hp)
            top = T @ Rm @ Vector((0, -0.685 * SF, 0.075))
            if top.y >= 0.6:
                best = T @ Rm
                break
            best = T @ Rm
        loft(a, "Lid", lid, "appliance", k=7, cap0=True, cap1=True, M=best, keep=True)
        # flush lever on the left side of the tank near its front (the raised lid covers the tank front)
        disc(a, "LeverRose", (-0.85, 0.76, 2.8), (-1, 0, 0), [(0.085, 0), (0.085, 0.035), (0.06, 0.06)], "chrome")
        a.tube("Lever", (-0.89, 0.76, 2.8), (-0.93, 0.48, 2.76), 0.032, 0.026, "chrome", seg=12, cap_round=0.8)


# ------------------------------------------------------------------ PedestalSinkA
def pedestal_sink(lib, name="PedestalSinkA"):
    with lib.asset(name, category="Bath", collision="Box",
                   notes="Pedestal sink, flat back against the wall (+Y). CleanBasin = inside of the basin.") as a:
        ped = [(0.46, 0.0), (0.47, 0.03), (0.44, 0.10), (0.34, 0.34), (0.27, 0.9), (0.25, 1.6), (0.28, 2.1),
               (0.33, 2.45), (0.36, 2.56)]
        loft(a, "Pedestal", smooth([C(r, z, 0, 0.0, 0.85, 0.85) for r, z in ped], 2), "porcelain", k=6,
             cap0=True, cap1=True)
        # basin: soft D-shaped rim (straight back against the wall), the bowl inside sits forward
        cy, cs = -0.08, 0.68            # cavity centre y / stretch
        basin = [RR(0.30, 0.26, 0.26, 2.48), RR(0.55, 0.45, 0.42, 2.60), RR(0.86, 0.66, 0.5, 2.79),
                 RR(1.0, 0.76, 0.52, 2.97), RR(1.05, 0.79, 0.54, 3.07), RR(1.045, 0.785, 0.53, 3.135),
                 RR(1.0, 0.75, 0.5, 3.17), C(0.88, 3.17, 0, -0.06, 0.70, 0.70), C(0.80, 3.14, 0, cy, cs, cs)]
        loft(a, "Basin", smooth(basin, 2), "porcelain", k=8, cap0=True, wn=True)
        inside = [C(0.80, 3.14, 0, cy, cs, cs), C(0.75, 3.03, 0, cy, cs, cs), C(0.62, 2.89, 0, cy, cs, cs),
                  C(0.40, 2.81, 0, cy, cs, cs), C(0.14, 2.78, 0, cy, cs, cs)]
        loft(a, "CleanBasin", smooth(inside, 2), "porcelain", k=8, cap1=True)
        disc(a, "Drain", (0, cy, 2.775), (0, 0, 1), [(0.11, 0), (0.11, 0.015), (0.09, 0.025)], "chrome", k=4)
        # faucet on the back deck: base, body, swept spout, lever
        fy = 0.62
        loft(a, "FaucetBody", [C(0.11, 3.15), C(0.11, 3.20), C(0.08, 3.24), C(0.065, 3.30), C(0.06, 3.52),
                               C(0.065, 3.56), C(0.05, 3.60)], "chrome", k=3, cap0=True, cap1=True,
             M=Matrix.Translation((0, fy, 0)))
        a.sweep("Spout", [(0, fy, 3.48), (0, fy - 0.08, 3.56), (0, fy - 0.30, 3.53), (0, fy - 0.42, 3.40)], 0.04,
                "chrome", res=6)
        a.tube("FaucetLever", (0, fy, 3.58), (0.25, fy + 0.03, 3.66), 0.028, 0.022, "chrome", seg=12, cap_round=0.8)


# ------------------------------------------------------------------ BathtubA
def bathtub(lib, name="BathtubA", W=5.2, D=2.65, H=2.0):
    hx, hy = W / 2, D / 2
    with lib.asset(name, category="Bath", collision="Default",
                   notes=f"Alcove tub {W} x {D} x {H}: apron front (-Y), back and both ends go against walls. "
                         "Deck-mounted filler at the -X end. CleanTub = the whole inside (scrub).") as a:
        # cavity: wider deck at the -X (faucet / drain) end, floor shifted toward the drain (sloped back at +X)
        chx = (hx - 0.26 - (-hx + 0.5)) / 2                          # x from -hx+0.5 to hx-0.26
        cx = (-hx + 0.5 + hx - 0.26) / 2
        chy = (hy - 0.22 - (-hy + 0.30)) / 2                         # y from -hy+0.30 (front rim) to hy-0.22
        cyy = (-hy + 0.30 + hy - 0.22) / 2
        shell = [RR(hx - 0.05, hy - 0.05, 0.04, 0.0), RR(hx - 0.05, hy - 0.05, 0.04, 0.10),  # toe kick
                 RR(hx - 0.0, hy - 0.0, 0.06, 0.16), RR(hx, hy, 0.06, H - 0.10),
                 RR(hx - 0.01, hy - 0.01, 0.07, H - 0.03), RR(hx - 0.04, hy - 0.04, 0.09, H),
                 RR(chx + 0.06, chy + 0.06, 0.52, H, cx, cyy), RR(chx + 0.01, chy + 0.01, 0.5, H - 0.03, cx, cyy),
                 RR(chx - 0.01, chy - 0.01, 0.49, H - 0.10, cx, cyy)]
        loft(a, "Shell", shell, "porcelain", k=6, cap0=True, wn=True)
        z0 = 0.42                                                    # tub floor
        fhx, fcx = chx - 0.55, cx - 0.25
        inside = [RR(chx - 0.01, chy - 0.01, 0.49, H - 0.10, cx, cyy), RR(chx - 0.05, chy - 0.05, 0.47, H - 0.45, cx - 0.01, cyy),
                  RR(chx - 0.16, chy - 0.14, 0.44, 1.05, cx - 0.06, cyy), RR(chx - 0.36, chy - 0.25, 0.40, 0.62, fcx + 0.08, cyy),
                  RR(fhx + 0.04, chy - 0.30, 0.38, z0 + 0.04, fcx, cyy), RR(fhx, chy - 0.32, 0.36, z0, fcx, cyy)]
        loft(a, "CleanTub", smooth(inside, 2), "porcelain", k=6, cap1=True, wn=True)
        # drain on the floor near the -X end, overflow plate on the -X end wall
        dx = fcx - fhx + 0.36
        disc(a, "Drain", (dx, cyy, z0), (0, 0, 1), [(0.13, -0.01), (0.13, 0.012), (0.105, 0.022)], "chrome")
        # end wall x at z 1.35 (between the 1.05 and H-0.45 sections, both pulled in from the top)
        wx = (cx - 0.06 - (chx - 0.16) + cx - 0.01 - (chx - 0.05)) / 2 - 0.02
        disc(a, "Overflow", (wx - 0.06, cyy, 1.35), (1, 0, 0), [(0.15, 0), (0.15, 0.08), (0.12, 0.1)], "chrome")
        # deck-mounted filler on the wide -X deck: base, column, arched spout over the tub, two handles
        px = -hx + 0.25
        loft(a, "FillerBody", [C(0.12, H - 0.01), C(0.12, H + 0.04), C(0.085, H + 0.09), C(0.07, H + 0.36),
                               C(0.075, H + 0.42), C(0.06, H + 0.47)], "chrome", k=3, cap0=True, cap1=True,
             M=Matrix.Translation((px, cyy, 0)))
        a.sweep("Spout", [(px, cyy, H + 0.36), (px + 0.10, cyy, H + 0.50), (px + 0.38, cyy, H + 0.44),
                          (px + 0.50, cyy, H + 0.30)], 0.05, "chrome", res=6)
        for side, sy in (("L", 1), ("R", -1)):
            hyy = cyy + sy * 0.42
            disc(a, f"HandleRose{side}", (px, hyy, H - 0.01), (0, 0, 1), [(0.09, 0), (0.09, 0.04), (0.06, 0.07)],
                 "chrome")
            a.tube(f"HandleStem{side}", (px, hyy, H + 0.03), (px, hyy, H + 0.18), 0.04, 0.035, "chrome", seg=12)
            a.tube(f"Handle{side}", (px - 0.01, hyy, H + 0.17), (px + 0.2, hyy, H + 0.2), 0.03, 0.024, "chrome",
                   seg=12, cap_round=0.8)


# ------------------------------------------------------------------ ShowerCurtainTypeA
ROD_Z = 7.2          # rod centre above the bathroom floor
ROD_Y = -1.12        # rod line, in BathtubA space (tub front rim at -1.325, inside lip at -1.025)


def shower_tub(lib, name="ShowerCurtainTypeA", W=5.2, D=2.65):
    hx = W / 2
    with lib.asset(name, category="Bath", collision="Box") as a:
        # curtain rod between the end walls; r 0.055 so ShowerCurtainA's 0.05 rod hides inside it
        a.tube("Rod", (-hx + 0.03, ROD_Y, ROD_Z), (hx - 0.03, ROD_Y, ROD_Z), 0.055, 0.055, "chrome", seg=10)
        for sx in (-1, 1):
            disc(a, f"RodFlange{'L' if sx < 0 else 'R'}", (sx * hx, ROD_Y, ROD_Z), (-sx, 0, 0),
                 [(0.13, 0), (0.13, 0.025), (0.10, 0.05), (0.075, 0.09), (0.07, 0.11)], "chrome")
        # shower arm + head on the -X end wall, over the filler
        hz, hyy = 6.45, 0.04
        disc(a, "ArmFlange", (-hx, hyy, hz), (1, 0, 0), [(0.12, 0), (0.12, 0.03), (0.08, 0.06), (0.055, 0.08)],
             "chrome")
        arm_end = Vector((-hx + 0.42, hyy, hz - 0.16))
        a.tube("Arm", (-hx + 0.02, hyy, hz), arm_end, 0.042, 0.042, "chrome", seg=12)
        d = Vector((0.55, 0, -0.83)).normalized()
        loft(a, "Head", [C(0.05, -0.05), C(0.065, 0.04), C(0.16, 0.12), C(0.235, 0.18), C(0.255, 0.22),
                         C(0.25, 0.25), C(0.225, 0.265)], "chrome", k=4, cap0=True, cap1=True, M=aim(arm_end, d))
        # valve trim + lever on the same wall
        vz = 3.45
        disc(a, "Valve", (-hx, hyy, vz), (1, 0, 0),
             [(0.33, 0), (0.33, 0.025), (0.30, 0.06), (0.16, 0.09), (0.11, 0.11), (0.09, 0.2), (0.07, 0.22)],
             "chrome", k=5)
        a.tube("ValveLever", (-hx + 0.19, hyy, vz), (-hx + 0.25, hyy - 0.36, vz - 0.12), 0.035, 0.028, "chrome",
               seg=12, cap_round=0.8)
        no_collide(a)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        cy = (lo.y + hi.y) / 2
        a.rec["notes"] = (
            f"Tub/shower fittings for BathtubA ({W} x {D}) in an alcove; walls at x = +-{hx}, the head and valve on "
            f"the -X end wall (the filler end). Non-colliding. Place: same X as the BathtubA pivot, pivot "
            f"{lo.z:.2f} above the floor and {cy:.3f} along Y from the tub pivot (both facing -Y). Rod centre {ROD_Z} above the floor at tub y {ROD_Y}: hang "
            f"ShowerCurtainA (1.5 wide, its rod 5.3 above its pivot) with its pivot at floor + {ROD_Z - 5.3:.2f}, "
            f"tub y {ROD_Y}; use 2-3 copies side by side or one gathered at an end.")


# ------------------------------------------------------------------ ShowerStallA
def shower_stall(lib, name="ShowerStallA", S=4.85, H=7.55):
    h = S / 2
    tz = 0.35                               # tray top
    rail = 7.4                              # top rail bottom
    fw, ft = 0.12, 0.13                     # frame width / depth
    with lib.asset(name, category="Bath", collision="Box",
                   notes="Corner shower stall: walls at the back (+Y) and left (-X). CleanTray = tray floor, "
                         "CleanGlassFront / CleanGlassSide fixed glass, CleanGlassDoor = hinged door (moving, "
                         "hinges on the front-right post) with its DoorPull. Chrome frame is non-colliding; "
                         "glass and tray collide.") as a:
        # tray: low rounded walls, rolled rim, floor falls to a centre drain
        outer = [RR(h - 0.03, h - 0.03, 0.04, 0.0), RR(h, h, 0.05, 0.04), RR(h, h, 0.05, tz - 0.04),
                 RR(h - 0.02, h - 0.02, 0.06, tz), RR(h - 0.20, h - 0.20, 0.12, tz),
                 RR(h - 0.24, h - 0.24, 0.14, tz - 0.04), RR(h - 0.26, h - 0.26, 0.15, tz - 0.10)]
        loft(a, "Tray", outer, "porcelain", k=4, cap0=True, wn=True)
        loft(a, "CleanTray", [RR(h - 0.26, h - 0.26, 0.15, tz - 0.10), RR(h - 0.30, h - 0.30, 0.17, tz - 0.14),
                              RR(h - 0.36, h - 0.36, 0.2, tz - 0.15), RR(0.6, 0.6, 0.3, tz - 0.17),
                              RR(0.16, 0.16, 0.16, tz - 0.18)], "porcelain", k=4, cap1=True, wn=True)
        disc(a, "Drain", (0, 0, tz - 0.185), (0, 0, 1), [(0.17, 0), (0.17, 0.02), (0.14, 0.03)], "chrome")
        # frame: three posts, two top rails, two sill tracks (all chrome, on the tray rim)
        fy0, fy1 = -h, -h + ft              # front plane
        rx0, rx1 = h - ft, h                # right plane
        bev = 0.03
        a.rbox("PostFL", (-h, fy0, tz - 0.02), (-h + fw, fy1, rail), "chrome", bev=bev, seg=1)
        a.rbox("PostFR", (rx0, fy0, tz - 0.02), (rx1, fy1, rail), "chrome", bev=bev, seg=1)
        a.rbox("PostBR", (rx0, h - fw, tz - 0.02), (rx1, h, rail), "chrome", bev=bev, seg=1)
        a.rbox("RailF", (-h, fy0, rail - 0.01), (h, fy1, H), "chrome", bev=bev, seg=1)
        a.rbox("RailR", (rx0, fy0, rail - 0.01), (rx1, h, H), "chrome", bev=bev, seg=1)
        a.rbox("SillF", (-h + fw - 0.01, fy0 + 0.01, tz - 0.02), (rx0 + 0.01, fy1 - 0.01, tz + 0.07), "chrome",
               bev=0.02, seg=1)
        a.rbox("SillR", (rx0 + 0.01, fy1 - 0.01, tz - 0.02), (rx1 - 0.01, h - fw + 0.01, tz + 0.07), "chrome",
               bev=0.02, seg=1)
        # glass: fixed front panel, door, side panel; door meets the fixed panel at a chrome stile
        gy0, gy1 = -h + 0.035, -h + 0.095   # glass plane inside the front frame
        sx0, sx1 = -0.05, 0.05              # stile
        a.rbox("Stile", (sx0, fy0 + 0.015, tz + 0.05), (sx1, fy1 - 0.015, rail + 0.01), "chrome", bev=0.02, seg=1)
        a.rbox("CleanGlassFront", (-h + fw - 0.03, gy0, tz + 0.05), (sx0 + 0.03, gy1, rail + 0.01), "glass",
               bev=0.02, seg=1)
        a.rbox("CleanGlassDoor", (sx1 - 0.03, gy0, tz + 0.05), (rx0 + 0.03, gy1, rail + 0.01), "glass", bev=0.02,
               seg=1)
        a.rbox("CleanGlassSide", (rx0 + 0.035, fy1 - 0.03, tz + 0.05), (rx0 + 0.095, h - fw + 0.03, rail + 0.01),
               "glass", bev=0.02, seg=1)
        # door hinges clamp the door edge to the front-right post
        for z in (1.5, 6.1):
            a.rbox(f"Hinge{int(z * 10)}", (rx0 - 0.22, fy0 - 0.03, z), (rx0 + 0.02, fy1 + 0.03, z + 0.32), "chrome",
                   bev=0.03, seg=1)
        # door pull: vertical bar on standoffs through the glass, near the stile
        px = sx1 + 0.28
        pull = [a.tube("DoorPull", (px, gy0 - 0.17, 3.2), (px, gy0 - 0.17, 4.8), 0.04, 0.04, "chrome", seg=12,
               cap_round=0.8, keep=True)]
        for z in (3.35, 4.65):
            pull.append(a.tube(f"DoorPullPost{int(z * 100)}", (px, gy1 + 0.04, z), (px, gy0 - 0.19, z), 0.03, 0.03, "chrome",
                   seg=12, keep=True))
        join_parts(a, pull)   # bar + standoffs = one DoorPull mesh that moves with the door
        # head + valve on the back wall
        hz = 6.7
        disc(a, "ArmFlange", (0, h, hz), (0, -1, 0), [(0.12, 0), (0.12, 0.03), (0.08, 0.06), (0.055, 0.08)],
             "chrome")
        arm_end = Vector((0, h - 0.5, hz - 0.18))
        a.tube("Arm", (0, h - 0.02, hz), arm_end, 0.042, 0.042, "chrome", seg=12)
        loft(a, "Head", [C(0.05, -0.05), C(0.065, 0.04), C(0.18, 0.13), C(0.28, 0.2), C(0.30, 0.24), C(0.295, 0.27),
                         C(0.27, 0.285)], "chrome", k=5, cap0=True, cap1=True,
             M=aim(arm_end, Vector((0, -0.45, -0.89))))
        disc(a, "Valve", (0, h, 3.9), (0, -1, 0),
             [(0.33, 0), (0.33, 0.025), (0.30, 0.06), (0.16, 0.09), (0.11, 0.11), (0.09, 0.2), (0.07, 0.22)],
             "chrome", k=5)
        a.tube("ValveLever", (0, h - 0.19, 3.9), (0.34, h - 0.26, 3.78), 0.035, 0.028, "chrome", seg=12, cap_round=0.8)
        no_collide(a, "PostFL", "PostFR", "PostBR", "RailF", "RailR", "SillF", "SillR", "Stile", "Hinge15", "Hinge61",
                   "ArmFlange", "Arm", "Head", "Valve", "ValveLever", "Drain")


# ------------------------------------------------------------------ TowelRingA
def towel_ring(lib, name="TowelRingA"):
    with lib.asset(name, category="Bath", collision="Box", pivot="wall",
                   notes="") as a:
        Rr, rt = 0.38, 0.038            # ring radius / tube radius
        ry = -0.2                       # ring plane, out from the wall (wall at y = 0)
        top = 0.0                       # rosette centre height (mount point)
        disc(a, "Rose", (0, 0, top), (0, -1, 0), [(0.15, 0), (0.15, 0.03), (0.12, 0.07), (0.07, 0.1)], "chrome",
             k=5)
        a.tube("Post", (0, -0.08, top), (0, ry, top - 0.03), 0.045, 0.04, "chrome", seg=12)
        a.tube("Sleeve", (-0.07, ry, top - 0.07), (0.07, ry, top - 0.07), 0.05, 0.05, "chrome", seg=12)
        # ring: torus in the wall-parallel (XZ) plane, top passing through the sleeve
        prof = [C(Rr + rt * math.cos(R(-90 + 72 * i)), rt * math.sin(R(-90 + 72 * i))) for i in range(5)]
        M = Matrix.Translation((0, ry, top - 0.07 - Rr)) @ Matrix.Rotation(R(90), 4, "X")
        loft(a, "Ring", prof, "chrome", k=8, closed=True, M=M, sharp=None)
        no_collide(a)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (f"Wall towel ring, wall pivot (back centre): put the pivot on the wall. The rosette centre "
                          f"(mount point) is {top - (lo.z + hi.z) / 2:.2f} above the pivot. Old house mount height: "
                          f"rosette ~5.9 above the floor. Non-colliding.")


# ------------------------------------------------------------------ office restroom helpers
def loft_rows(a, role, rows, swatch, k=6, cap0=False, cap1=False, keep=False, sharp=35, wn=False):
    """Like loft(), but every section has its own placement matrix: rows = [(section, M), ...]."""
    bm = bmesh.new()
    loops = [[bm.verts.new(M @ Vector(p)) for p in loop_pts(s, k)] for s, M in rows]
    n = len(loops[0])
    for j in range(len(loops) - 1):
        A, B = loops[j], loops[j + 1]
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((A[i], A[i2], B[i2], B[i]))
    if cap0:
        bm.faces.new(list(reversed(loops[0])))
    if cap1:
        bm.faces.new(loops[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    ob = a._finish(role, bm, swatch, keep=keep, recalc=False, sharp=sharp)
    if wn:
        m = ob.modifiers.new("WN", "WEIGHTED_NORMAL")
        m.mode, m.weight, m.keep_sharp = "FACE_AREA", 50, True
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_apply(modifier="WN")
    return ob


def smooth_n(rows, per=2):
    """Catmull-Rom through tuples of any length (end rows kept exactly)."""
    n = len(rows[0])
    out = []
    P = [rows[0]] + list(rows) + [rows[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for kk in range(per):
            t = kk / per
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(n)))
    out.append(tuple(rows[-1]))
    return out


def wall_frames(fr):
    """(hx, hy, r, d, zc, tilt) -> loft_rows rows: a rounded-rect section standing in the wall plane, pushed d
    out from the wall (-Y), centred at height zc, its top leaning back toward the wall by tilt degrees."""
    base = Matrix.Rotation(R(90), 4, "X")          # local z -> -Y (out of the wall), local y -> +Z
    return [(RR(hx, hy, r, 0.0), Matrix.Translation((0, -d, zc)) @ Matrix.Rotation(R(-tl), 4, "X") @ base)
            for hx, hy, r, d, zc, tl in fr]


# ------------------------------------------------------------------ UrinalA
URINAL_BOTTOM = 1.55     # porcelain bottom above the floor (lip ~2.0)


def urinal(lib, name="UrinalA"):
    with lib.asset(name, category="Bath", collision="Box", pivot="wall") as a:
        # outer shell: from the wall plate out to the slanted rim (hx, hy, r, out, centre z, tilt)
        outer = [(0.60, 1.20, 0.45, 0.00, 1.20, 0), (0.66, 1.19, 0.50, 0.12, 1.20, 5),
                 (0.70, 1.12, 0.55, 0.35, 1.20, 14), (0.70, 1.03, 0.56, 0.57, 1.22, 23),
                 (0.70, 0.97, 0.56, 0.72, 1.25, 29), (0.68, 0.95, 0.55, 0.775, 1.25, 30),
                 (0.61, 0.885, 0.50, 0.765, 1.25, 30)]
        loft_rows(a, "Bowl", wall_frames(smooth_n(outer, 2)), "porcelain", k=7, cap0=True, wn=True)
        inner = [(0.61, 0.885, 0.50, 0.765, 1.25, 30), (0.57, 0.84, 0.48, 0.67, 1.25, 30),
                 (0.49, 0.75, 0.43, 0.46, 1.22, 24), (0.38, 0.62, 0.34, 0.26, 1.18, 15),
                 (0.22, 0.44, 0.20, 0.15, 1.10, 8)]
        loft_rows(a, "CleanBowl", wall_frames(smooth_n(inner, 2)), "porcelain", k=7, cap1=True)
        # strainer at the low point of the bowl
        disc(a, "Strainer", (0, -0.58, 0.62), (0, -0.55, 1), [(0.1, -0.06), (0.1, 0.012), (0.08, 0.022)], "chrome",
             k=4)
        # flush valve: spud collar on the hood, spud, valve body, handle, supply into the wall
        vy = -0.24
        disc(a, "SpudCollar", (0, vy, 2.06), (0, 0, 1), [(0.11, 0), (0.11, 0.07), (0.075, 0.11)], "chrome", k=4)
        a.tube("Spud", (0, vy, 2.1), (0, vy, 2.74), 0.05, 0.05, "chrome", seg=12)
        disc(a, "Valve", (0, vy, 2.7), (0, 0, 1),
             [(0.07, 0), (0.1, 0.05), (0.11, 0.1), (0.11, 0.42), (0.125, 0.46), (0.125, 0.58), (0.095, 0.64),
              (0.05, 0.665)], "chrome", k=4)
        disc(a, "HandleHub", (0, vy - 0.1, 2.92), (0, -1, 0), [(0.05, 0), (0.05, 0.06), (0.035, 0.08)], "chrome")
        a.tube("Handle", (0, vy - 0.16, 2.92), (0, vy - 0.44, 2.86), 0.028, 0.022, "chrome", seg=12, cap_round=0.8)
        a.tube("Supply", (0, vy + 0.05, 3.18), (0, -0.01, 3.18), 0.045, 0.045, "chrome", seg=12)
        disc(a, "SupplyRose", (0, 0, 3.18), (0, -1, 0), [(0.12, 0), (0.12, 0.025), (0.08, 0.05), (0.055, 0.07)],
             "chrome", k=4)
        disc(a, "StopCap", (0, vy + 0.1, 3.18), (0, 0, 1), [(0.06, -0.08), (0.06, 0.06), (0.04, 0.09)], "chrome")
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (f"Wall-hung urinal, wall pivot (back centre, wall = +Y). Mount the porcelain bottom (= bbox "
                          f"bottom) {URINAL_BOTTOM} above the floor: pivot at floor + {URINAL_BOTTOM + (hi.z - lo.z) / 2:.2f}, "
                          f"rim lip then sits ~2.0 above the floor. CleanBowl = inside of the bowl (scrub). Chrome "
                          f"flush valve + supply on top.")


# ------------------------------------------------------------------ StallPartitionA
def stall_partition(lib, name="StallPartitionA", D=5.0, H=6.4, T=0.15):
    hy, ht = D / 2, T / 2
    pz0, pz1 = 1.0, H - 0.08               # laminate panel, under the top cap
    with lib.asset(name, category="Bath", collision="Box",
                   notes=f"Toilet stall side panel {T} thick x {D} deep, panel {pz0} off the floor on two chrome posts, "
                         f"top {H}. Back end (+Y) has the wall angle brackets; front end (-Y) meets StallFrontA's "
                         f"pilaster. Pivot = bottom centre of the posts (= panel centre).") as a:
        a.rbox("Panel", (-ht, -hy, pz0), (ht, hy, pz1), "laminate_cg", bev=0.035, seg=2)
        # aluminium top cap (U channel) over the panel edge
        a.rbox("TopCap", (-ht - 0.025, -hy - 0.01, pz1 - 0.06), (ht + 0.025, hy + 0.01, H), "steel", bev=0.025, seg=2)
        for i, y in enumerate((-hy + 0.55, hy - 0.55)):
            a.lathe(f"Shoe{i}", [(0, 0), (0.15, 0), (0.15, 0.03), (0.12, 0.06), (0.08, 0.08), (0, 0.08)], "chrome",
                    seg=16, loc=(0, y, 0))
            a.tube(f"Post{i}", (0, y, 0.06), (0, y, pz0 + 0.05), 0.055, 0.055, "chrome", seg=12)
            # clamp bracket hugging the panel bottom
            a.rbox(f"Clamp{i}", (-ht - 0.045, y - 0.14, pz0 - 0.08), (ht + 0.045, y + 0.14, pz0 + 0.22), "chrome",
                   bev=0.03, seg=2)
        # wall angle brackets at the back end, both faces
        for sx in (-1, 1):
            for z in (2.0, 5.2):
                a.rbox(f"WallBr{'L' if sx < 0 else 'R'}{int(z)}",
                       (min(sx * ht, sx * (ht + 0.06)) - 0.002 * sx, hy - 0.42, z),
                       (max(sx * ht, sx * (ht + 0.06)) - 0.002 * sx, hy, z + 0.45), "chrome", bev=0.02, seg=1)
                a.rbox(f"WallFl{'L' if sx < 0 else 'R'}{int(z)}",
                       (min(sx * ht, sx * (ht + 0.24)) - 0.002 * sx, hy - 0.05, z),
                       (max(sx * ht, sx * (ht + 0.24)) - 0.002 * sx, hy, z + 0.45), "chrome", bev=0.015, seg=1)


# ------------------------------------------------------------------ StallFrontA
def stall_front(lib, name="StallFrontA", H=6.4, DW=2.4):
    stall_front_build(lib, name, H, DW)


def stall_front_wide(lib, name="StallFrontWideA", H=6.4, DW=3.2):
    """Accessible stall front: 4.5 overall (wide strike pilaster), U pulls on both faces of the door."""
    stall_front_build(lib, name, H, DW, pwR=4.5 - DW - 0.06 - 0.45, pulls=True)


def stall_front_build(lib, name, H, DW, pwL=0.45, pwR=0.45, pulls=False):
    pt = 0.18                              # pilaster depth (widths pwL hinge side, pwR strike side)
    gap = 0.03
    dx0, dx1 = -DW / 2, DW / 2
    xL0, xL1 = dx0 - gap - pwL, dx0 - gap  # hinge pilaster
    xR0, xR1 = dx1 + gap, dx1 + gap + pwR  # strike pilaster
    dz0, dz1, dt = 1.0, 6.0, 0.1           # door bottom / top / thickness
    with lib.asset(name, category="Bath", collision="Box") as a:
        for nm, x0, x1 in (("PilasterL", xL0, xL1), ("PilasterR", xR0, xR1)):
            a.rbox(nm, (x0, -pt / 2, 0.02), (x1, pt / 2, H), "laminate_cg", bev=0.035, seg=2)
            a.rbox(nm + "Shoe", (x0 - 0.025, -pt / 2 - 0.025, 0), (x1 + 0.025, pt / 2 + 0.025, 0.4), "chrome",
                   bev=0.03, seg=2)
        # anti-grip headrail across the front face, near the top
        a.rbox("Headrail", (xL0, -pt / 2 - 0.12, H - 0.36), (xR1, -pt / 2 + 0.01, H - 0.1), "steel", bev=0.04,
               seg=2)
        a.rbox("HeadrailLip", (xL0 + 0.01, -pt / 2 - 0.135, H - 0.33), (xR1 - 0.01, -pt / 2 - 0.1, H - 0.31),
               "steel", bev=0.01, seg=1)
        # door (moving part)
        a.rbox("Door", (dx0, -dt / 2, dz0), (dx1, dt / 2, dz1), "laminate_cg", bev=0.03, seg=2, keep=True)
        # wrap-around gravity hinges: clamp the pilaster edge, barrel on the hinge line catches the door edge
        hx = dx0 - gap / 2
        for z in (1.5, 5.1):
            a.rbox(f"HingeLeaf{int(z * 10)}", (xL1 - 0.22, -pt / 2 - 0.02, z), (xL1 + 0.005, pt / 2 + 0.02, z + 0.42),
                   "chrome", bev=0.02, seg=1)
            a.tube(f"HingeBarrel{int(z * 10)}", (hx, 0, z - 0.02), (hx, 0, z + 0.44), 0.06, 0.06, "chrome", seg=12,
                   cap_round=0.4)
        # latch (inside face, +Y) on the free edge, emergency turn on the outside, keeper on the strike pilaster
        lz = 3.6
        latch = [a.rbox("DoorLatch", (dx1 - 0.36, dt / 2 - 0.01, lz - 0.16), (dx1 - 0.08, dt / 2 + 0.03, lz + 0.16),
                        "chrome", bev=0.015, seg=1, keep=True)]
        latch.append(a.tube("LatchBolt", (dx1 - 0.3, dt / 2 + 0.06, lz), (dx1 + 0.12, dt / 2 + 0.06, lz), 0.035,
                            0.035, "chrome", seg=10, cap_round=0.5, keep=True))
        latch.append(a.tube("LatchKnob", (dx1 - 0.2, dt / 2 + 0.06, lz), (dx1 - 0.2, dt / 2 + 0.2, lz + 0.04), 0.025,
                            0.03, "chrome", seg=10, cap_round=0.8, keep=True))
        latch.append(disc(a, "LatchTurn", (dx1 - 0.2, -dt / 2 + 0.005, lz), (0, -1, 0),
                          [(0.1, 0), (0.1, 0.02), (0.08, 0.035), (0.03, 0.04), (0.03, 0.09), (0.0, 0.1)], "chrome",
                          keep=True))
        if pulls:   # accessible door: U pulls on both faces below the latch (move with the door)
            px = dx1 - 0.3
            for s, sy in (("Out", -1), ("In", 1)):
                f0, f1 = sy * (dt / 2 - 0.01), sy * (dt / 2 + 0.2)
                latch.append(bent_pipe(a, f"Pull{s}", [(px, f0, 2.5), (px, f1, 2.5), (px, f1, 3.25), (px, f0, 3.25)],
                                       0.035, 0.08, "chrome", seg=8, nb=3, keep=True))
        join_parts(a, latch)
        a.rbox("Keeper", (xR0 - 0.005, pt / 2 - 0.01, lz - 0.1), (xR0 + 0.16, pt / 2 + 0.11, lz + 0.1), "chrome",
               bev=0.02, seg=1)
        # coat hook on the inside face, top centre
        hk = [disc(a, "DoorHook", (0, dt / 2 - 0.005, 5.35), (0, 1, 0), [(0.09, 0), (0.09, 0.02), (0.06, 0.04)],
                   "chrome", keep=True)]
        hk.append(a.sweep("HookArm", [(0, dt / 2 + 0.02, 5.36), (0, dt / 2 + 0.2, 5.3), (0, dt / 2 + 0.3, 5.38),
                                      (0, dt / 2 + 0.3, 5.48)], 0.025, "chrome", res=3, keep=True))
        join_parts(a, hk)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (f"Toilet stall front: hinge pilaster (-X) + strike pilaster (+X) {H} tall, headrail on the "
                          f"front (-Y) face. StallFrontA_Door ({DW} W, {dz0}-{dz1} high) is a moving part: hinge axis "
                          f"x = {hx - (lo.x + hi.x) / 2:.3f}, y = {-(lo.y + hi.y) / 2:.3f} from the pivot, swings in (+Y). "
                          f"DoorLatch and DoorHook move with the door. Side partitions butt the pilasters' back (+Y) "
                          f"face; place fronts {xR1 - xL0:.2f} apart for a row.")
        if pulls:
            a.rec["notes"] = a.rec["notes"].replace("StallFrontA_Door", f"{name}_Door") + (
                " Accessible stall front (wide door, wide strike pilaster): U pulls on both faces move with the door "
                "(part of DoorLatch); it can swing either way (real accessible doors swing out, -Y).")


# ------------------------------------------------------------------ SinkCounterDoubleA
def sink_counter(lib, name="SinkCounterDoubleA", W=8.0, D=1.5, TOP=3.0):
    hx, hy = W / 2, D / 2
    dz = TOP - 0.15                        # deck underside
    by, sy = -0.1, 0.62                    # basin centre y / oval stretch
    rh = 0.72                              # hole radius in x
    with lib.asset(name, category="Bath", collision="Box") as a:
        deck = a.rbox("Deck", (-hx, -hy, dz), (hx, hy, TOP), "quartz", bev=0.04, seg=2)
        bpy.context.view_layer.update()
        for bx in (-2.0, 2.0):
            cut = loft(a, "Cut", [C(rh, dz - 0.2, bx, by, sy, sy), C(rh, TOP - 0.03, bx, by, sy, sy),
                                  C(rh + 0.035, TOP, bx, by, sy, sy), C(rh + 0.1, TOP + 0.2, bx, by, sy, sy)],
                       "quartz", k=6, cap0=True, cap1=True)
            a.parts.remove(cut)
            m = deck.modifiers.new("B", "BOOLEAN")
            m.operation, m.object = "DIFFERENCE", cut
            with bpy.context.temp_override(object=deck, active_object=deck):
                bpy.ops.object.modifier_apply(modifier="B")
            bpy.data.objects.remove(cut)
        deck.data.set_sharp_from_angle(angle=R(35))
        # apron front and short returns (solid surface, hairline seam under the deck edge)
        a.rbox("Apron", (-hx, -hy + 0.003, TOP - 0.6), (hx, -hy + 0.13, dz + 0.02), "quartz", bev=0.035, seg=2)
        for sx in (-1, 1):
            a.rbox(f"Return{'L' if sx < 0 else 'R'}", (min(sx * hx, sx * (hx - 0.13)), -hy + 0.1, TOP - 0.6),
                   (max(sx * hx, sx * (hx - 0.13)), hy, dz + 0.02), "quartz", bev=0.035, seg=2)
        # basins (undermount): outside shell up to the deck underside, CleanBasin inside
        for side, bx in (("L", -2.0), ("R", 2.0)):
            out = [(0.12, 2.33), (0.35, 2.36), (0.58, 2.45), (0.74, 2.62), (0.80, 2.76), (0.84, dz + 0.002),
                   (rh - 0.02, dz + 0.002)]
            loft(a, f"Basin{side}", [C(r, z, bx, by, sy, sy) for r, z in out], "porcelain", k=6, cap0=True)
            ins = [(rh - 0.02, dz + 0.002), (0.68, dz - 0.1), (0.6, dz - 0.27), (0.45, dz - 0.38), (0.25, dz - 0.43),
                   (0.1, dz - 0.44)]
            loft(a, f"CleanBasin{side}", smooth([C(r, z, bx, by, sy, sy) for r, z in ins], 2), "porcelain", k=6,
                 cap1=True)
            disc(a, f"Drain{side}", (bx, by, dz - 0.445), (0, 0, 1), [(0.09, 0), (0.09, 0.012), (0.07, 0.02)],
                 "chrome", k=4)
            # faucet on the back deck
            fy = 0.5
            loft(a, f"FaucetBody{side}", [C(0.11, TOP - 0.01), C(0.11, TOP + 0.05), C(0.08, TOP + 0.09),
                                         C(0.065, TOP + 0.15), C(0.06, TOP + 0.37), C(0.065, TOP + 0.41),
                                         C(0.05, TOP + 0.45)], "chrome", k=3, cap0=True, cap1=True,
                 M=Matrix.Translation((bx, fy, 0)))
            a.sweep(f"Spout{side}", [(bx, fy, TOP + 0.33), (bx, fy - 0.08, TOP + 0.41), (bx, fy - 0.30, TOP + 0.38),
                                     (bx, fy - 0.42, TOP + 0.25)], 0.04, "chrome", res=3)
            a.tube(f"FaucetLever{side}", (bx, fy, TOP + 0.43), (bx + 0.25, fy + 0.03, TOP + 0.51), 0.028, 0.022,
                   "chrome", seg=12, cap_round=0.8)
        # steel wall brackets under the deck
        for i, x in enumerate((-3.55, 0.0, 3.55)):
            a.rbox(f"BrLeg{i}", (x - 0.06, hy - 0.12, 1.75), (x + 0.06, hy, dz + 0.01), "steel_dk", bev=0.02, seg=1)
            a.rbox(f"BrArm{i}", (x - 0.06, -hy + 0.12, dz - 0.1), (x + 0.06, hy - 0.01, dz + 0.01), "steel_dk",
                   bev=0.02, seg=1)
            a.tube(f"BrBrace{i}", (x, hy - 0.08, 1.9), (x, -hy + 0.3, dz - 0.06), 0.04, 0.04, "steel_dk", seg=8)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (f"Wall-hung double vanity, back (+Y) on the wall, no cabinet. Counter top {TOP} above the "
                          f"floor: put the pivot (bbox bottom centre = bracket feet) {lo.z:.2f} above the floor. "
                          f"CleanBasinL / CleanBasinR = basin insides (scrub). Mirror: use gen_frames.")


# ------------------------------------------------------------------ wall dispensers
def paper_towel(lib, name="PaperTowelDispenserA"):
    with lib.asset(name, category="Bath", collision="Box", pivot="wall") as a:
        a.rbox("Body", (-0.55, -0.32, 0.0), (0.55, 0.0, 1.4), "steel", bev=0.07, seg=2)
        a.rbox("Cover", (-0.5, -0.36, 0.22), (0.5, -0.28, 1.34), "appliance", bev=0.04, seg=2)
        a.rbox("Window", (-0.13, -0.375, 0.8), (0.13, -0.34, 1.2), "panel_dk", bev=0.02, seg=2)
        disc(a, "Lock", (0.36, -0.355, 1.22), (0, -1, 0), [(0.045, 0), (0.045, 0.02), (0.03, 0.03)], "chrome")
        # dispensing throat, tear bar, towel tail
        a.rbox("Throat", (-0.38, -0.27, -0.03), (0.38, -0.12, 0.08), "panel_dk", bev=0.02, seg=1)
        a.tube("TearBar", (-0.4, -0.29, 0.0), (0.4, -0.29, 0.0), 0.022, 0.022, "chrome", seg=8, cap_round=0.5)
        a.rbox("Towel", (-0.31, -0.205, -0.36), (0.31, -0.19, 0.04), "paper_w", bev=0.006, seg=1, rot=(R(10), 0, 0))
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (f"Paper towel dispenser, wall pivot (back centre). Box bottom is {0 - lo.z:.2f} above the "
                          f"bbox bottom (towel tail hangs below). Mount the box bottom ~3.4 above the floor.")


def hand_dryer(lib, name="HandDryerA"):
    with lib.asset(name, category="Bath", collision="Box", pivot="wall") as a:
        sec = [(0.30, 0.18, 0.16, 0.0), (0.40, 0.25, 0.22, 0.04), (0.44, 0.29, 0.25, 0.18), (0.45, 0.30, 0.26, 0.6),
               (0.44, 0.29, 0.25, 0.85), (0.39, 0.25, 0.22, 0.96), (0.25, 0.16, 0.14, 1.0)]
        loft(a, "Body", smooth([RR(x, y, r, z, 0, -y) for x, y, r, z in sec], 2), "steel", k=6, cap0=True,
             cap1=True, wn=True)
        # nozzle under the front, pointing down and slightly out
        nd = Vector((0, -0.3, -1)).normalized()
        disc(a, "Nozzle", (0, -0.36, 0.1), nd,
             [(0.12, 0), (0.115, 0.1), (0.1, 0.16), (0.105, 0.19), (0.09, 0.21)], "chrome", k=4)
        disc(a, "Outlet", Vector((0, -0.36, 0.1)) + nd * 0.2, nd, [(0.07, 0), (0.07, 0.012)], "panel_dk", k=4)
        disc(a, "Sensor", (0, -0.585, 0.32), (0, -1, 0), [(0.06, 0), (0.06, 0.02), (0.045, 0.03)], "panel_dk", k=3)
        a.rbox("WallPlate", (-0.47, -0.05, 0.02), (0.47, 0.0, 0.98), "panel_dk", bev=0.02, seg=1)
        a.rec["notes"] = "Hand dryer, wall pivot (back centre). Mount the nozzle ~3.4 above the floor."


def soap_dispenser(lib, name="SoapDispenserA"):
    with lib.asset(name, category="Bath", collision="Box", pivot="wall") as a:
        a.rbox("Body", (-0.22, -0.28, 0.06), (0.22, 0.0, 0.72), "appliance", bev=0.06, seg=3)
        a.rbox("Window", (-0.12, -0.295, 0.38), (0.12, -0.26, 0.62), "panel_dk", bev=0.02, seg=2)
        a.rbox("Push", (-0.16, -0.32, 0.1), (0.16, -0.22, 0.32), "steel", bev=0.04, seg=2)
        a.tube("Nozzle", (0, -0.17, 0.1), (0, -0.17, -0.0), 0.03, 0.022, "steel", seg=10, cap_round=0.4)
        a.rec["notes"] = "Soap dispenser, wall pivot (back centre). Mount beside each faucet, box bottom ~3.8 above the floor."


# ------------------------------------------------------------------ theater restroom helpers (Big Boy Movies)
def solid_rows(a, role, rows, swatch, k=6, keep=False, sharp=35):
    """Closed solid lofted through (section, M) rows, both ends capped, normals recalculated."""
    bm = bmesh.new()
    loops = [[bm.verts.new(M @ Vector(p)) for p in loop_pts(s, k)] for s, M in rows]
    n = len(loops[0])
    for j in range(len(loops) - 1):
        A, B = loops[j], loops[j + 1]
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((A[i], A[i2], B[i2], B[i]))
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    return a._finish(role, bm, swatch, keep=keep, recalc=True, sharp=sharp)


def slab_x(a, role, outline, x0, x1, ch, swatch, keep=False):
    """Plate in the YZ plane from x0 to x1, faces chamfered by ch: outline(e) -> [(y, z), ...] inset by e
    (same point count for every e)."""
    bm = bmesh.new()
    loops = [[bm.verts.new((x, y, z)) for y, z in outline(e)]
             for x, e in ((x0, ch), (x0 + ch, 0.0), (x1 - ch, 0.0), (x1, ch))]
    n = len(loops[0])
    for j in range(3):
        A, B = loops[j], loops[j + 1]
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((A[i], A[i2], B[i2], B[i]))
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    return a._finish(role, bm, swatch, keep=keep, recalc=True, sharp=30)


def flat2d(a, role, pts, y0, y1, swatch, keep=False, back=True):
    """Prism from a 2-D outline [(x, z), ...] in the wall plane, from y0 out to y1 (front = more negative y).
    back=False leaves the back face off (glyphs sunk into a plate: nobody sees it)."""
    if sum(x0 * z1 - x1 * z0 for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1])) < 0:
        pts = pts[::-1]                    # counter-clockwise seen from the front: front face points -Y
    bm = bmesh.new()
    b = [bm.verts.new((x, y0, z)) for x, z in pts]
    f = [bm.verts.new((x, y1, z)) for x, z in pts]
    n = len(pts)
    for i in range(n):
        i2 = (i + 1) % n
        bm.faces.new((b[i], b[i2], f[i2], f[i]))
    if back:
        bm.faces.new(list(reversed(b)))
    bm.faces.new(f)
    return a._finish(role, bm, swatch, keep=keep, recalc=False, sharp=30)


def circle2d(cx, cz, r, n=20):
    return [(cx + r * math.cos(math.tau * i / n), cz + r * math.sin(math.tau * i / n)) for i in range(n)]


def capsule2d(p0, p1, w, n=6):
    """Stadium outline around the segment p0-p1, width w."""
    (x0, z0), (x1, z1) = p0, p1
    ang = math.atan2(z1 - z0, x1 - x0)
    h = w / 2
    pts = [(x1 + h * math.cos(ang - math.pi / 2 + math.pi * i / n), z1 + h * math.sin(ang - math.pi / 2 + math.pi * i / n))
           for i in range(n + 1)]
    pts += [(x0 + h * math.cos(ang + math.pi / 2 + math.pi * i / n), z0 + h * math.sin(ang + math.pi / 2 + math.pi * i / n))
            for i in range(n + 1)]
    return pts


def arc2d(cx, cz, r0, r1, a0, a1, n=16):
    """Annulus sector outline (radii r0 < r1, angles a0 -> a1 in degrees)."""
    outer = [(cx + r1 * math.cos(R(a0 + (a1 - a0) * i / n)), cz + r1 * math.sin(R(a0 + (a1 - a0) * i / n)))
             for i in range(n + 1)]
    inner = [(cx + r0 * math.cos(R(a1 - (a1 - a0) * i / n)), cz + r0 * math.sin(R(a1 - (a1 - a0) * i / n)))
             for i in range(n + 1)]
    return outer + inner


def bent_pipe(a, role, pts, r, bend, swatch, seg=12, nb=6, keep=False):
    """Round bar along a polyline with every corner bent at radius ~bend (grab bars, U pulls, traps)."""
    pts = [Vector(p) for p in pts]
    path = [pts[0]]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        d0, d1 = (p1 - p0).normalized(), (p2 - p1).normalized()
        th = math.acos(max(-1.0, min(1.0, d0.dot(d1))))
        if th < 1e-4:
            path.append(p1)
            continue
        t = min(bend * math.tan(th / 2), (p1 - p0).length * 0.49, (p2 - p1).length * 0.49)
        A, B = p1 - d0 * t, p1 + d1 * t
        for j in range(nb + 1):
            u = j / nb
            path.append((1 - u) ** 2 * A + 2 * (1 - u) * u * p1 + u * u * B)
    path.append(pts[-1])
    tans = [(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized() for i in range(len(path))]
    up = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tans[0].cross(up).normalized()
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(path):
        nrm = (nrm - tans[i] * nrm.dot(tans[i])).normalized()
        bi = tans[i].cross(nrm)
        rings.append([bm.verts.new(p + r * (math.cos(math.tau * k / seg) * nrm + math.sin(math.tau * k / seg) * bi))
                      for k in range(seg)])
    for j in range(len(rings) - 1):
        A, B = rings[j], rings[j + 1]
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((A[k], A[k2], B[k2], B[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return a._finish(role, bm, swatch, keep=keep, recalc=True, sharp=40)


def bool_cut(a, ob, cutter, sharp=35):
    """Subtract cutter (a part made for it) from ob, then drop the cutter."""
    a.parts.remove(cutter)
    bpy.context.view_layer.update()
    m = ob.modifiers.new("B", "BOOLEAN")
    m.operation, m.object = "DIFFERENCE", cutter
    with bpy.context.temp_override(object=ob, active_object=ob):
        bpy.ops.object.modifier_apply(modifier="B")
    bpy.data.objects.remove(cutter)
    ob.data.set_sharp_from_angle(angle=R(sharp))


# ------------------------------------------------------------------ SinkCounterTripleA
def sink_counter_triple(lib, name="SinkCounterTripleA", W=15.0, D=2.7, TOP=3.2, xs=(-5.0, 0.0, 5.0)):
    hx, hy = W / 2, D / 2
    dz = TOP - 0.15                        # deck underside
    by, sy = -0.15, 0.7                    # basin centre y / oval stretch
    rh = 0.8                               # hole radius in x
    with lib.asset(name, category="Bath", collision="Box") as a:
        deck = a.rbox("Deck", (-hx, -hy, dz), (hx, hy, TOP), "quartz", bev=0.04, seg=2)
        for bx in xs:
            cut = loft(a, "Cut", [C(rh, dz - 0.2, bx, by, sy, sy), C(rh, TOP - 0.03, bx, by, sy, sy),
                                  C(rh + 0.035, TOP, bx, by, sy, sy), C(rh + 0.1, TOP + 0.2, bx, by, sy, sy)],
                       "quartz", k=5, cap0=True, cap1=True)
            bool_cut(a, deck, cut)
        # backsplash, apron front and short returns (solid surface)
        a.rbox("Splash", (-hx, hy - 0.09, TOP - 0.02), (hx, hy, TOP + 0.45), "quartz", bev=0.03, seg=2)
        a.rbox("Apron", (-hx, -hy + 0.003, TOP - 0.6), (hx, -hy + 0.13, dz + 0.02), "quartz", bev=0.035, seg=2)
        for sx in (-1, 1):
            a.rbox(f"Return{'L' if sx < 0 else 'R'}", (min(sx * hx, sx * (hx - 0.13)), -hy + 0.1, TOP - 0.6),
                   (max(sx * hx, sx * (hx - 0.13)), hy, dz + 0.02), "quartz", bev=0.035, seg=2)
        fy = hy - 0.42                     # faucet line, in front of the splash
        for i, bx in enumerate(xs):
            side = "LCR"[i] if len(xs) == 3 else str(i)
            out = [(0.13, dz - 0.52), (0.39, dz - 0.49), (0.64, dz - 0.40), (0.83, dz - 0.23), (0.89, dz - 0.09),
                   (0.93, dz + 0.002), (rh - 0.02, dz + 0.002)]
            loft(a, f"Basin{side}", [C(r, z, bx, by, sy, sy) for r, z in out], "porcelain", k=4, cap0=True)
            ins = [(rh - 0.02, dz + 0.002), (0.76, dz - 0.1), (0.67, dz - 0.27), (0.5, dz - 0.38), (0.28, dz - 0.43),
                   (0.11, dz - 0.44)]
            loft(a, f"CleanBasin{side}", [C(r, z, bx, by, sy, sy) for r, z in ins], "porcelain", k=5,
                 cap1=True)
            disc(a, f"Drain{side}", (bx, by, dz - 0.445), (0, 0, 1), [(0.09, 0), (0.09, 0.012), (0.07, 0.02)],
                 "chrome", k=4)
            # sensor faucet: flared base, column, gooseneck spout reaching over the bowl, sensor eye
            loft(a, f"FaucetBody{side}", [C(0.12, TOP - 0.01), C(0.12, TOP + 0.04), C(0.085, TOP + 0.08),
                                         C(0.068, TOP + 0.5), C(0.06, TOP + 0.56)],
                 "chrome", k=3, cap0=True, cap1=True, M=Matrix.Translation((bx, fy, 0)))
            bent_pipe(a, f"Spout{side}", [(bx, fy, TOP + 0.45), (bx, fy, TOP + 0.66), (bx, fy - 0.85, TOP + 0.66),
                                          (bx, fy - 0.85, TOP + 0.5)], 0.052, 0.14, "chrome", seg=8, nb=3)
            disc(a, f"Outlet{side}", (bx, fy - 0.85, TOP + 0.51), (0, 0, -1), [(0.045, 0), (0.045, 0.02)], "panel_dk",
                 k=2)
            disc(a, f"Sensor{side}", (bx, fy - 0.06, TOP + 0.3), (0, -1, 0), [(0.035, 0), (0.035, 0.03),
                                                                               (0.025, 0.04)], "panel_dk", k=2)
        # steel wall brackets under the deck, between and outside the bowls
        bxs = (-hx + 0.4, (xs[0] + xs[1]) / 2, (xs[1] + xs[2]) / 2, hx - 0.4)
        for i, x in enumerate(bxs):
            a.rbox(f"BrLeg{i}", (x - 0.06, hy - 0.12, 1.75), (x + 0.06, hy, dz + 0.01), "steel_dk", bev=0.02, seg=1)
            a.rbox(f"BrArm{i}", (x - 0.06, -hy + 0.12, dz - 0.1), (x + 0.06, hy - 0.01, dz + 0.01), "steel_dk",
                   bev=0.02, seg=1)
            a.tube(f"BrBrace{i}", (x, hy - 0.08, 1.9), (x, -hy + 0.45, dz - 0.06), 0.04, 0.04, "steel_dk", seg=6)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (f"Wall-hung {len(xs)}-basin commercial counter {W} x {D}, back (+Y) on the wall, backsplash, "
                          f"no cabinet. Counter top {TOP} above the floor: put the pivot (bbox bottom centre = bracket "
                          f"feet) {lo.z:.2f} above the floor. Sensor faucets. CleanBasinL / C / R = basin insides "
                          f"(scrub). Mirror: use gen_frames.")


# ------------------------------------------------------------------ UrinalScreenA
def urinal_screen(lib, name="UrinalScreenA", D=3.0, z0=1.0, z1=5.5, T=0.15):
    ht = T / 2
    r = 0.45                               # front corner radius

    def outline(e, n=5):
        pts = [(0.0, z0 + e)]
        for i in range(n + 1):
            ang = R(270 - 90 * i / n)
            pts.append((-D + r + (r - e) * math.cos(ang), z0 + r + (r - e) * math.sin(ang)))
        for i in range(n + 1):
            ang = R(180 - 90 * i / n)
            pts.append((-D + r + (r - e) * math.cos(ang), z1 - r + (r - e) * math.sin(ang)))
        pts.append((0.0, z1 - e))
        return pts

    with lib.asset(name, category="Bath", collision="Box", pivot="wall") as a:
        slab_x(a, "Panel", outline, -ht, ht, 0.035, "laminate_cg")
        # wall angle brackets, both faces (like StallPartitionA)
        for sx in (-1, 1):
            for z in (z0 + 0.5, z1 - 0.95):
                a.rbox(f"WallBr{'L' if sx < 0 else 'R'}{int(z * 10)}",
                       (min(sx * ht, sx * (ht + 0.06)) - 0.002 * sx, -0.42, z),
                       (max(sx * ht, sx * (ht + 0.06)) - 0.002 * sx, 0.0, z + 0.45), "chrome", bev=0.02, seg=1)
                a.rbox(f"WallFl{'L' if sx < 0 else 'R'}{int(z * 10)}",
                       (min(sx * ht, sx * (ht + 0.24)) - 0.002 * sx, -0.05, z),
                       (max(sx * ht, sx * (ht + 0.24)) - 0.002 * sx, 0.0, z + 0.45), "chrome", bev=0.015, seg=1)
        # floor post near the front: shoe, post, clamp hugging the panel bottom
        py = -D + 0.5
        a.lathe("Shoe", [(0, 0), (0.15, 0), (0.15, 0.03), (0.12, 0.06), (0.08, 0.08), (0, 0.08)], "chrome", seg=16,
                loc=(0, py, 0))
        a.tube("Post", (0, py, 0.06), (0, py, z0 + 0.05), 0.055, 0.055, "chrome", seg=12)
        a.rbox("Clamp", (-ht - 0.045, py - 0.14, z0 - 0.08), (ht + 0.045, py + 0.14, z0 + 0.22), "chrome", bev=0.03,
               seg=2)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (f"Privacy screen between urinals, wall pivot (back centre, wall = +Y): {D} out from the wall, "
                          f"laminate panel {z0}-{z1} above the floor on 2 wall brackets + a floor post. The post foot "
                          f"is the bbox bottom: put the pivot {(hi.z - lo.z) / 2:.2f} above the floor. Place it "
                          f"midway between two UrinalA (urinal centres ~2.5 apart).")


# ------------------------------------------------------------------ GrabBarA / GrabBarLongA
def grab_bar(lib, name="GrabBarA", L=3.0):
    fr = 0.19                              # flange radius
    by = -0.30                             # bar centre out from the wall
    with lib.asset(name, category="Bath", collision="Box", pivot="wall") as a:
        xe = L / 2 - fr
        for sx in (-1, 1):
            disc(a, f"Flange{'L' if sx < 0 else 'R'}", (sx * xe, 0, 0), (0, -1, 0),
                 [(fr, 0), (fr, 0.02), (fr - 0.03, 0.045), (0.12, 0.07), (0.1, 0.095)], "steel", k=4)
        bent_pipe(a, "Bar", [(-xe, -0.03, 0), (-xe, by, 0), (xe, by, 0), (xe, -0.03, 0)], 0.09, 0.2, "steel",
                  seg=10, nb=4)
        a.rec["notes"] = (f"Stainless grab bar {L} long (1.5 in bar on concealed flanges), wall pivot (back centre). "
                          f"Mount the bar ~2.6-2.8 above the floor, horizontal, beside / behind ToiletA.")


# ------------------------------------------------------------------ ToiletPaperHolderA
def tp_holder(lib, name="ToiletPaperHolderA"):
    Rr, Dd = 0.64, 0.56                    # housing radius / depth
    out = Matrix.Rotation(R(90), 4, "X")   # local +Z -> -Y (out of the wall)
    with lib.asset(name, category="Bath", collision="Box", pivot="wall") as a:
        prof = [(Rr - 0.02, 0.0), (Rr, 0.02), (Rr, 0.1), (Rr - 0.018, 0.112), (Rr, 0.124), (Rr, Dd - 0.08),
                (Rr - 0.02, Dd - 0.03), (Rr - 0.07, Dd), (Rr - 0.12, Dd + 0.005)]
        body = solid_rows(a, "Housing", [(C(r, d), out) for r, d in prof], "steel", k=6)
        # dispensing opening across the bottom front (the roll shows through it)
        cutter = a.rbox("Cut", (-0.4, -Dd - 0.2, -Rr - 0.2), (0.4, -0.13, -0.28), "steel", bev=0.06, seg=2)
        bool_cut(a, body, cutter)
        # jumbo roll inside (axis out of the wall) with its core, and the tail hanging out of the opening
        a.lathe("Roll", [(0.16, 0), (0.55, 0), (0.57, 0.02), (0.57, 0.34), (0.55, 0.36), (0.16, 0.36)], "paper_w",
                seg=20, closed=True, loc=(0, -0.08, 0), rot=(R(90), 0, 0))
        a.lathe("Core", [(0.13, -0.01), (0.165, -0.01), (0.165, 0.37), (0.13, 0.37)], "cardboard", seg=12,
                closed=True, loc=(0, -0.08, 0), rot=(R(90), 0, 0))
        a.rbox("Tail", (-0.008, -0.43, -0.95), (0.008, -0.09, -0.55), "paper_w", bev=0.004, seg=1)
        # serrated tear bar across the opening's front, key lock and level window on the cover
        a.rbox("TearBar", (-0.42, -Dd + 0.02, -0.53), (0.42, -Dd + 0.08, -0.47), "steel_dk", bev=0.015, seg=1)
        disc(a, "Lock", (0, -Dd + 0.01, 0.4), (0, -1, 0), [(0.06, 0), (0.06, 0.02), (0.04, 0.035)], "chrome", k=3)
        a.rbox("Window", (-0.04, -Dd - 0.01, -0.12), (0.04, -Dd + 0.03, 0.2), "panel_dk", bev=0.015, seg=1)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (f"Jumbo-roll toilet paper dispenser (stainless), wall pivot (back centre). The housing centre "
                          f"is {-(lo.z + hi.z) / 2:.2f} above the pivot (tail hangs below). Mount the housing centre "
                          f"~3.2 above the floor, beside ToiletA.")


# ------------------------------------------------------------------ BabyChangingStationA
def baby_station(lib, name="BabyChangingStationA", W=4.4, H=2.8):
    hx, hh = W / 2, H / 2
    zc = hh                                # centre height (bottom at 0 before the wall pivot)
    with lib.asset(name, category="Bath", collision="Box", pivot="wall") as a:
        # back shell on the wall
        solid_rows(a, "Shell", wall_frames([(hx - 0.03, hh - 0.03, 0.3, 0.0, zc, 0), (hx, hh, 0.32, 0.03, zc, 0),
                                            (hx, hh, 0.32, 0.19, zc, 0), (hx - 0.04, hh - 0.04, 0.28, 0.23, zc, 0)]),
                   "bath_koala_grey", k=5)
        # folded bed (moving: hinges down on the bottom pins); front face has a grip recess and a label panel
        leaf = solid_rows(a, "CleanTable",
                          wall_frames([(hx - 0.07, hh - 0.07, 0.26, 0.2, zc, 0), (hx - 0.04, hh - 0.04, 0.28, 0.24, zc, 0),
                                       (hx - 0.04, hh - 0.04, 0.28, 0.44, zc, 0),
                                       (hx - 0.08, hh - 0.08, 0.24, 0.49, zc, 0),
                                       (hx - 0.16, hh - 0.16, 0.18, 0.51, zc, 0)]), "bath_koala_cream", k=5)
        grip = flat2d(a, "Cut", capsule2d((-0.45, H - 0.38), (0.45, H - 0.38), 0.2, n=6), -0.42, -0.7,
                      "bath_koala_cream")
        bool_cut(a, leaf, grip)
        label = solid_rows(a, "Cut", wall_frames([(1.2, 0.55, 0.12, 0.49, zc - 0.3, 0),
                                                  (1.2, 0.55, 0.12, 0.6, zc - 0.3, 0)]), "bath_koala_cream", k=3)
        bool_cut(a, leaf, label)
        # raised pictogram in the label recess (adult beside a baby on the table): part of the bed, moves with it
        lz = zc - 0.3
        icon = man2d(-0.55, lz - 0.42, 1.7) + [capsule2d((-0.3, lz - 0.02), (0.75, lz - 0.02), 0.07),
                                               circle2d(0.62, lz + 0.12, 0.08, 14),
                                               capsule2d((0.02, lz + 0.09), (0.48, lz + 0.09), 0.12)]
        join_parts(a, [leaf] + [flat2d(a, f"Icon{i}", pts, -0.47, -0.5 - 0.002 * (i % 3), "bath_koala_cream",
                                       keep=True, back=False) for i, pts in enumerate(icon)])
        # hinge pins through the shell sides into the bed, with caps on the shell sides
        for sx in (-1, 1):
            s = "L" if sx < 0 else "R"
            a.tube(f"Pin{s}", (sx * (hx - 0.6), -0.3, 0.2), (sx * (hx + 0.01), -0.3, 0.2), 0.05, 0.05, "steel", seg=10)
            disc(a, f"PinCap{s}", (sx * (hx - 0.005), -0.3, 0.2), (sx, 0, 0), [(0.08, 0), (0.08, 0.02), (0.06, 0.035)],
                 "steel", k=3)
        no_collide(a, "PinL", "PinR", "PinCapL", "PinCapR")
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (f"Fold-down baby changing station (Koala-style, horizontal), modelled closed; wall pivot "
                          f"(back centre). BabyChangingStationA_CleanTable is the bed: a moving part that folds down "
                          f"90 deg on the hinge axis x along the bottom, y = {-0.3 - hi.y:.2f}, z = "
                          f"{0.2 - (lo.z + hi.z) / 2:.2f} from the pivot (bed face up once open, wipe it). Mount the "
                          f"bottom ~2.0 above the floor: pivot at floor + {2.0 + (hi.z - lo.z) / 2:.2f}.")


# ------------------------------------------------------------------ DrinkingFountainA / DrinkingFountainPairA
def fountain_unit(a, sfx, x, zr):
    """One wall-hung stainless bowl (back flat on the wall y = 0), rim top at zr. Returns nothing."""
    outer = [(0.80, 0.70, 0.35, zr - 0.95), (0.90, 0.82, 0.42, zr - 0.91), (0.95, 0.88, 0.46, zr - 0.82),
             (0.95, 0.88, 0.46, zr - 0.06), (0.94, 0.87, 0.45, zr - 0.015), (0.91, 0.84, 0.43, zr),
             (0.86, 0.79, 0.40, zr - 0.02)]
    loft(a, f"Shroud{sfx}", [RR(hx, hy, r, z, x, -hy) for hx, hy, r, z in outer], "steel", k=6, cap0=True, wn=True)
    inner = [(0.86, 0.79, 0.40, zr - 0.02, -0.79), (0.80, 0.72, 0.37, zr - 0.10, -0.76),
             (0.64, 0.55, 0.3, zr - 0.25, -0.66), (0.40, 0.34, 0.2, zr - 0.34, -0.56),
             (0.25, 0.22, 0.14, zr - 0.36, -0.54)]
    loft(a, f"CleanBasin{sfx}", [RR(hx, hy, r, z, x, cy) for hx, hy, r, z, cy in inner], "steel", k=6, cap1=True,
         wn=True)
    disc(a, f"Drain{sfx}", (x, -0.54, zr - 0.365), (0, 0, 1), [(0.1, 0), (0.1, 0.012), (0.08, 0.02)], "chrome", k=4)
    # bubbler on a boss at the back of the bowl, angled toward the front
    disc(a, f"Bubbler{sfx}", (x, -0.36, zr - 0.38), (0, -0.25, 1),
         [(0.1, 0), (0.1, 0.18), (0.08, 0.26), (0.065, 0.3), (0.075, 0.33), (0.07, 0.37), (0.045, 0.4),
          (0.02, 0.41)], "chrome", k=4)
    # front push bar
    a.rbox(f"Push{sfx}", (x - 0.34, -1.79, zr - 0.44), (x + 0.34, -1.74, zr - 0.28), "chrome", bev=0.02, seg=2)
    # P-trap out of the shroud bottom back into the wall
    bent_pipe(a, f"Trap{sfx}", [(x, -0.54, zr - 0.85), (x, -0.54, zr - 1.1), (x, -0.02, zr - 1.1)], 0.06, 0.12,
              "chrome", seg=10, nb=4)


def drinking_fountain(lib, name="DrinkingFountainA", pair=False):
    with lib.asset(name, category="Bath", collision="Box", pivot="wall") as a:
        if pair:
            fountain_unit(a, "Lo", -1.0, 0.0)
            fountain_unit(a, "Hi", 1.0, 0.7)
            a.rbox("WallPlate", (-1.8, -0.05, -1.25), (1.8, 0.0, 0.55), "steel_dk", bev=0.02, seg=1)
        else:
            fountain_unit(a, "", 0.0, 0.0)
            a.rbox("WallPlate", (-0.8, -0.05, -1.25), (0.8, 0.0, -0.1), "steel_dk", bev=0.02, seg=1)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        zp = (lo.z + hi.z) / 2             # pivot height in build coords (lower rim = 0)
        a.rec["notes"] = (f"Wall-hung stainless drinking fountain{' pair (hi-lo, accessible low bowl on the -X side)' if pair else ''}, "
                          f"wall pivot (back centre). CleanBasin{'Lo / CleanBasinHi' if pair else ''} = bowl inside "
                          f"(scrub). Mount the {'low ' if pair else ''}rim 3.3 above the floor: pivot at floor + "
                          f"{3.3 + zp:.2f}.")


# ------------------------------------------------------------------ restroom door signs
def man2d(cx, z0, s):
    P = lambda pts: [(cx + x * s, z0 + z * s) for x, z in pts]   # noqa: E731
    body = P([(-0.075, 0), (-0.014, 0), (-0.014, 0.19), (0.014, 0.19), (0.014, 0), (0.075, 0), (0.08, 0.35),
              (0.07, 0.375), (0.05, 0.385), (-0.05, 0.385), (-0.07, 0.375), (-0.08, 0.35)])
    arms = [P(capsule2d((sx * 0.112, 0.36), (sx * 0.118, 0.17), 0.042, n=4)) for sx in (-1, 1)]
    return [body, P(circle2d(0, 0.45, 0.055, 14))] + arms


def woman2d(cx, z0, s):
    P = lambda pts: [(cx + x * s, z0 + z * s) for x, z in pts]   # noqa: E731
    dress = P([(-0.13, 0.13), (0.13, 0.13), (0.075, 0.355), (0.06, 0.378), (0.04, 0.385), (-0.04, 0.385),
               (-0.06, 0.378), (-0.075, 0.355)])
    legs = [P([(sx * 0.026, 0), (sx * 0.062, 0), (sx * 0.062, 0.14), (sx * 0.026, 0.14)]) for sx in (-1, 1)]
    legs[0].reverse()
    arms = [P(capsule2d((sx * 0.1, 0.355), (sx * 0.152, 0.2), 0.04, n=4)) for sx in (-1, 1)]
    return [dress, P(circle2d(0, 0.45, 0.055, 14))] + legs + arms


def wheelchair2d(cx, z0, s):
    P = lambda pts: [(cx + x * s, z0 + z * s) for x, z in pts]   # noqa: E731
    return [P(arc2d(-0.03, 0.12, 0.088, 0.12, 60, 330, n=10)), P(circle2d(-0.02, 0.38, 0.045, 12)),
            P(capsule2d((-0.03, 0.31), (-0.045, 0.17), 0.05, n=4)), P(capsule2d((-0.035, 0.26), (0.06, 0.24), 0.038, n=4)),
            P(capsule2d((-0.045, 0.17), (0.09, 0.17), 0.05, n=4)), P(capsule2d((0.09, 0.17), (0.13, 0.04), 0.045, n=4)),
            P(capsule2d((0.13, 0.04), (0.19, 0.04), 0.04, n=4))]


def restroom_sign(lib, name, kind):
    S, T = 0.8, 0.06                       # plate size / thickness
    with lib.asset(name, category="Bath", collision="Box", pivot="wall") as a:
        a.rbox("Plate", (-S / 2, -T, 0.0), (S / 2, 0.0, S), "bath_sign_navy", bev=0.025, seg=1)
        if kind == "men":
            shapes, braille = man2d(0, 0.27, 0.92), 4
        elif kind == "women":
            shapes, braille = woman2d(0, 0.27, 0.92), 5
        else:   # all-gender / accessible staff restroom: man | woman over the wheelchair symbol
            shapes = man2d(-0.14, 0.44, 0.62) + woman2d(0.14, 0.44, 0.62) + wheelchair2d(0.02, 0.1, 0.62)
            shapes.append([(-0.008, 0.44), (0.008, 0.44), (0.008, 0.74), (-0.008, 0.74)])
            braille = 0
        for i, pts in enumerate(shapes):
            flat2d(a, f"Glyph{i}", pts, -T + 0.004, -T - 0.012 - 0.0012 * (i % 4), "appliance", back=False)
        for i in range(braille):        # raised braille dots under the pictogram
            col, row = divmod(i, 2)
            disc(a, f"Dot{i}", (-0.06 + col * 0.045, -T + 0.003, 0.09 + row * 0.04), (0, -1, 0),
                 [(0.012, 0), (0.012, 0.006), (0.007, 0.012)], "appliance", k=2)
        no_collide(a)
        a.rec["notes"] = ("Restroom door sign plate, wall pivot (back centre). Put it on the latch side of the door "
                          "(or on the door), centre ~6.0 above the floor. Non-colliding.")


# ------------------------------------------------------------------ Apt 3F (prewar NYC walk-up bathroom, ASSET_LIB.md 15)
# Built at 1.5 studs/ft (the Apt 3F map scale), real sizes. Old but clean: white enamel, chrome, painted steel.
#
# Brief
# - BathtubApronShower 7.5 L x 2.25 H x 3.75 D (5 ft x 18 in x 30 in) built-in enamel alcove tub, apron front (-Y),
#   back and both ends against walls (x = +-3.75, y = +1.875). Silhouette: long low white box with a rolled rim, a
#   chrome pipe climbing the -X end wall to a showerhead at ~9.5, and a straight rod across the front at 10.
#   Parts: Shell (apron, rim), CleanTub (dish: steep drain end, sloped back at +X), Drain, Overflow, wall spout with
#   diverter knob, two cross handles (porcelain index buttons) on escutcheons, exposed riser with wall clamps,
#   gooseneck arm + head, curtain rod + 2 flanges. Budget <= 4,000 tris.
# - MedicineCabinetA 2.4 W x 3.3 H x 0.3 out from the wall (wall pivot): white painted steel tray body with two
#   shelves, a steel door (moving) with a mirror inset (CleanMirror, moves with the door), piano hinge on the left,
#   small chrome knob on the right. <= 1,500 tris.
# - TowelBarA 2.7 L (wall pivot): chrome bar on two posts 0.38 off the wall with round rosettes, a pale blue bath
#   towel folded in thirds hung over it (shaped cloth: wraps the bar, two leaves of different length, thickness,
#   rounded side edges, slight ripple, darker dobby band near each hem). <= 1,500 tris.
PALETTE.update({
    "b3f_towel": ("B9CCD8", 0.95, 0.0, "SmoothPlastic", 0),       # faded pale blue bath towel
    "b3f_towel_band": ("8FA7B8", 0.95, 0.0, "SmoothPlastic", 0),  # dobby band near the hems
    "b3f_cab_paint": ("ECE8DE", 0.4, 0.0, "SmoothPlastic", 0),    # many-coats white enamel paint on old steel
})


def chrome_no_collide(a):
    for ob in a.parts:
        if ob["swatch"] == "chrome":
            ob["collide"] = False


def cross_handle(a, sfx, p, d):
    """Old four-arm chrome cross handle on an escutcheon: wall point p, pointing out along d (unit, horizontal)."""
    d = Vector(d).normalized()
    p = Vector(p)
    disc(a, f"Escutcheon{sfx}", p, d, [(0.19, 0), (0.19, 0.025), (0.15, 0.06), (0.09, 0.1), (0.075, 0.13)],
         "chrome", k=4)
    hub = p + d * 0.3
    a.tube(f"Stem{sfx}", p + d * 0.1, hub, 0.045, 0.05, "chrome", seg=10)
    disc(a, f"Hub{sfx}", hub - d * 0.04, d, [(0.075, 0), (0.08, 0.04), (0.07, 0.08), (0.045, 0.1)], "chrome", k=3)
    up = Vector((0, 0, 1))
    side = d.cross(up).normalized()
    for i, v in enumerate((up, -up, side, -side)):
        a.tube(f"Arm{sfx}{i}", hub + d * 0.04 + v * 0.03, hub + d * 0.06 + v * 0.19, 0.034, 0.028, "chrome", seg=6,
               cap_round=0.7)
    disc(a, f"Button{sfx}", hub + d * 0.05, d, [(0.045, 0), (0.045, 0.015), (0.03, 0.03)], "porcelain", k=2)


def tub_apron_shower(lib, name="BathtubApronShower", W=7.5, D=3.75, H=2.25):
    hx, hy = W / 2, D / 2
    with lib.asset(name, category="Bath", collision="Default") as a:
        # cavity: narrow rim all round, drain at the -X (wall-faucet) end, long sloped back toward +X
        x0, x1 = -hx + 0.35, hx - 0.30
        y0, y1 = -hy + 0.34, hy - 0.28
        chx, cx = (x1 - x0) / 2, (x0 + x1) / 2
        chy, cyy = (y1 - y0) / 2, (y0 + y1) / 2
        shell = [RR(hx - 0.06, hy - 0.06, 0.04, 0.0), RR(hx - 0.06, hy - 0.06, 0.04, 0.12),   # toe kick
                 RR(hx, hy, 0.07, 0.18), RR(hx, hy, 0.07, H - 0.12),
                 RR(hx - 0.005, hy - 0.005, 0.08, H - 0.04), RR(hx - 0.04, hy - 0.04, 0.10, H),
                 RR(chx + 0.07, chy + 0.07, 0.62, H, cx, cyy), RR(chx + 0.01, chy + 0.01, 0.6, H - 0.035, cx, cyy),
                 RR(chx - 0.01, chy - 0.01, 0.59, H - 0.11, cx, cyy)]
        loft(a, "Shell", shell, "porcelain", k=6, cap0=True, wn=True)
        z0 = 0.5                                                     # tub floor
        fhx, fcx = chx - 0.75, cx - 0.32
        inside = [RR(chx - 0.01, chy - 0.01, 0.59, H - 0.11, cx, cyy),
                  RR(chx - 0.06, chy - 0.06, 0.57, H - 0.5, cx - 0.01, cyy),
                  RR(chx - 0.20, chy - 0.17, 0.53, 1.25, cx - 0.07, cyy),
                  RR(chx - 0.45, chy - 0.30, 0.48, 0.80, fcx + 0.10, cyy),
                  RR(fhx + 0.05, chy - 0.36, 0.45, z0 + 0.05, fcx, cyy), RR(fhx, chy - 0.38, 0.42, z0, fcx, cyy)]
        loft(a, "CleanTub", smooth(inside, 2), "porcelain", k=6, cap1=True, wn=True)
        dx = fcx - fhx + 0.42
        disc(a, "Drain", (dx, cyy, z0), (0, 0, 1), [(0.14, -0.01), (0.14, 0.012), (0.11, 0.024)], "chrome")
        wx = (cx - 0.07 - (chx - 0.20) + cx - 0.01 - (chx - 0.06)) / 2 - 0.02   # end wall x near z 1.55
        disc(a, "Overflow", (wx - 0.06, cyy, 1.55), (1, 0, 0), [(0.16, 0), (0.16, 0.08), (0.13, 0.1)], "chrome")
        # wall fittings on the -X end wall (x = -hx): spout, two cross handles, diverter riser in the middle
        ew = -hx
        sz = H + 0.5
        disc(a, "SpoutRose", (ew, cyy, sz), (1, 0, 0), [(0.15, 0), (0.15, 0.025), (0.11, 0.06), (0.08, 0.09)],
             "chrome", k=4)
        bent_pipe(a, "Spout", [(ew + 0.05, cyy, sz), (ew + 0.5, cyy, sz), (ew + 0.62, cyy, sz - 0.2)], 0.068, 0.12,
                  "chrome", seg=10, nb=4)
        a.tube("Diverter", (ew + 0.36, cyy, sz + 0.04), (ew + 0.36, cyy, sz + 0.2), 0.022, 0.022, "chrome", seg=8)
        disc(a, "DiverterKnob", (ew + 0.36, cyy, sz + 0.18), (0, 0, 1), [(0.04, 0), (0.045, 0.04), (0.03, 0.06)],
             "chrome", k=2)
        hz = H + 1.15
        for s, sy in (("H", -1), ("C", 1)):
            cross_handle(a, s, (ew, cyy + sy * 0.6, hz), (1, 0, 0))
        # exposed shower riser: out of a centre escutcheon, up the end wall, gooseneck arm, head at ~9.5
        rx, rr = ew + 0.24, 0.055
        disc(a, "RiserRose", (ew, cyy, hz), (1, 0, 0), [(0.16, 0), (0.16, 0.025), (0.12, 0.06), (0.08, 0.09)],
             "chrome", k=4)
        top = 9.85
        arm_end = Vector((ew + 0.72, cyy, top - 0.22))
        bent_pipe(a, "Riser", [(ew + 0.05, cyy, hz), (rx, cyy, hz), (rx, cyy, top), (ew + 0.62, cyy, top),
                               tuple(arm_end)], rr, 0.14, "chrome", seg=8, nb=4)
        for i, z in enumerate((6.1, 8.6)):          # wall clamps
            disc(a, f"ClampRose{i}", (ew, cyy, z), (1, 0, 0), [(0.1, 0), (0.1, 0.02), (0.06, 0.05)], "chrome", k=3)
            a.tube(f"ClampArm{i}", (ew + 0.03, cyy, z), (rx - 0.02, cyy, z), 0.03, 0.03, "chrome", seg=6)
            a.tube(f"ClampRing{i}", (rx, cyy, z - 0.06), (rx, cyy, z + 0.06), rr + 0.022, rr + 0.022, "chrome",
                   seg=8)
        hd = Vector((0.45, 0, -0.89)).normalized()
        loft(a, "Head", [C(0.06, -0.06), C(0.07, 0.04), C(0.13, 0.11), C(0.19, 0.17), C(0.205, 0.21),
                         C(0.2, 0.24), C(0.18, 0.255)], "chrome", k=4, cap0=True, cap1=True, M=aim(arm_end, hd))
        # straight curtain rod across the front at 10, between the end walls, flanges on both walls
        ry, rz = -hy + 0.24, 10.0
        a.tube("Rod", (-hx + 0.03, ry, rz), (hx - 0.03, ry, rz), 0.065, 0.065, "chrome", seg=10)
        for sx in (-1, 1):
            disc(a, f"RodFlange{'L' if sx < 0 else 'R'}", (sx * hx, ry, rz), (-sx, 0, 0),
                 [(0.15, 0), (0.15, 0.025), (0.12, 0.05), (0.09, 0.1), (0.085, 0.13)], "chrome", k=4)
        chrome_no_collide(a)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (
            f"1.5 studs/ft (Apt 3F). Built-in 5 ft enamel alcove tub {W} x {H} x {D} with an apron front (-Y); back "
            f"(+Y) and both ends go against walls (end walls at x = +-{hx} from the pivot, back wall at y = +{hy}). "
            f"Wall-mounted spout, two cross handles and an exposed chrome shower riser on the -X end wall, head ~9.5 "
            f"above the floor; straight curtain rod (r 0.065, centre {rz} above the floor, {ry + hy:.2f} in from the "
            f"apron face) with end flanges on both walls. CleanTub = the whole inside (scrub). Chrome fittings are "
            f"non-colliding. Overall height {hi.z - lo.z:.2f} (rod flanges).")


def medicine_cabinet(lib, name="MedicineCabinetA", W=2.4, H=3.3):
    hx = W / 2
    bd = 0.165                                 # body (tray) depth out from the wall
    with lib.asset(name, category="Bath", collision="Box", pivot="wall") as a:
        body = a.rbox("Body", (-hx, -bd, 0.0), (hx, 0.0, H), "b3f_cab_paint", bev=0.035, seg=2)
        cut = a.rbox("Cut", (-hx + 0.07, -bd - 0.1, 0.07), (hx - 0.07, -0.03, H - 0.07), "b3f_cab_paint", bev=0.02,
                     seg=1)
        bool_cut(a, body, cut)
        for i, z in enumerate((1.15, 2.2)):     # two steel shelves inside
            a.rbox(f"Shelf{i}", (-hx + 0.065, -bd + 0.02, z), (hx - 0.065, -0.025, z + 0.035), "b3f_cab_paint",
                   bev=0.01, seg=1)
        # door (moving): painted steel frame, mirror inset proud of it, knob on the right edge
        dy0, dy1 = -0.245, -bd + 0.004
        a.rbox("Door", (-hx + 0.045, dy0, 0.045), (hx - 0.045, dy1, H - 0.045), "b3f_cab_paint", bev=0.03, seg=2,
               keep=True)
        a.rbox("CleanMirror", (-hx + 0.15, dy0 - 0.008, 0.15), (hx - 0.15, dy0 + 0.02, H - 0.15), "mirror",
               bev=0.012, seg=1)
        disc(a, "DoorPull", (hx - 0.1, dy0 + 0.005, H * 0.5), (0, -1, 0),
             [(0.03, 0), (0.03, 0.02), (0.05, 0.04), (0.05, 0.05), (0.03, 0.055)], "chrome", k=3, keep=True)
        # piano hinge along the left edge (stays with the body)
        a.tube("Hinge", (-hx + 0.05, dy1 - 0.01, 0.07), (-hx + 0.05, dy1 - 0.01, H - 0.07), 0.026, 0.026,
               "chrome", seg=8)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (
            f"1.5 studs/ft (Apt 3F). Old medicine cabinet, white painted steel, wall pivot (back centre, wall = +Y); "
            f"{W} W x {H} H, {hi.y - lo.y:.2f} out from the wall (surface-mounted look, nothing behind the wall). "
            f"MedicineCabinetA_Door is a moving part (hinge axis vertical at x = {-hx + 0.05:.3f}, y = "
            f"{dy1 - 0.01 - (lo.y + hi.y) / 2:.3f} from the pivot, swings out to -Y); CleanMirror (mirror glass, "
            f"wipe) and DoorPull move with it. Two shelves inside. Mount the bottom ~6.6 above the floor over the "
            f"sink: pivot at floor + {6.6 + H / 2:.2f}.")


def cloth_strip(a, role, cl, t, xs, swatch, ripple=0.0, end_in=0.03, zt=None):
    """Cloth slab: centreline cl = [(y, z), ...] in the YZ plane, thickness t, extruded through stations xs.
    The two end stations are pulled in by end_in and thinned (rounded side edges); ripple pushes the slab
    out along its normal in a soft wave across x (scaled by how far down the leaf the point hangs)."""
    n = len(cl)
    nrm = []
    for i in range(n):
        p0, p1 = Vector(cl[max(i - 1, 0)]), Vector(cl[min(i + 1, n - 1)])
        tg = (p1 - p0).normalized()
        nrm.append(Vector((-tg.y, tg.x)))
    bm = bmesh.new()
    rings = []
    zt = max(z for _y, z in cl) if zt is None else zt
    for j, x in enumerate(xs):
        end = j in (0, len(xs) - 1)
        th = t * (0.55 if end else 1.0)
        xx = x + (end_in if j == 0 else -end_in if end else 0.0)
        u = (x - xs[0]) / (xs[-1] - xs[0])
        ring = []
        side = []
        for i, (y, z) in enumerate(cl):
            hang = min(1.0, max(0.0, (zt - z) / 1.2))
            w = ripple * hang * math.sin(u * math.tau * 1.5 + 0.7)
            p = Vector((y, z)) + nrm[i] * w
            side.append(p)
        outer = [bm.verts.new((xx, p.x + nrm[i].x * th / 2, p.y + nrm[i].y * th / 2)) for i, p in enumerate(side)]
        inner = [bm.verts.new((xx, p.x - nrm[i].x * th / 2, p.y - nrm[i].y * th / 2)) for i, p in enumerate(side)]
        rings.append(outer + inner[::-1])
    m = len(rings[0])
    for j in range(len(rings) - 1):
        A, B = rings[j], rings[j + 1]
        for i in range(m):
            i2 = (i + 1) % m
            bm.faces.new((A[i], A[i2], B[i2], B[i]))
    for ring in (rings[0], rings[-1]):           # end caps as quad strips between the two faces
        for i in range(n - 1):
            bm.faces.new((ring[i], ring[i + 1], ring[m - 2 - i], ring[m - 1 - i]))
    return a._finish(role, bm, swatch, recalc=True, sharp=70)


def towel_bar(lib, name="TowelBarA", L=2.7, OUT=0.38):
    fr = 0.15                                  # rosette radius
    px = L / 2 - fr                            # post x
    by, br = -(OUT - 0.07), 0.035              # bar centre y / bar radius
    with lib.asset(name, category="Bath", collision="Box", pivot="wall") as a:
        for sx in (-1, 1):
            s = "L" if sx < 0 else "R"
            disc(a, f"Rose{s}", (sx * px, 0, 0), (0, -1, 0), [(fr, 0), (fr, 0.025), (0.12, 0.055), (0.07, 0.085)],
                 "chrome", k=4)
            a.tube(f"Post{s}", (sx * px, -0.06, 0), (sx * px, by + 0.02, 0), 0.045, 0.038, "chrome", seg=10)
            a.tube(f"Knob{s}", (sx * px, by + 0.025, 0), (sx * px, -OUT + 0.045, 0), 0.062, 0.062, "chrome", seg=10,
                   cap_round=0.7)
        a.tube("Bar", (-px, by, 0), (px, by, 0), br, br, "chrome", seg=10)
        # towel folded in thirds lengthwise, hung over the bar: front leaf longer than the back one
        t = 0.1
        rc = br + t / 2 - 0.006                # centreline radius round the bar (inner face bites the bar)
        fb, bb = -1.55, -1.3                   # leaf bottoms
        front = [(by - rc - 0.035 * ((-z) / -fb) ** 2, z) for z in (fb, -1.2, -0.85, -0.5, -0.22, -0.06)]
        arc = [(by + rc * math.cos(R(a_)), rc * math.sin(R(a_))) for a_ in (180, 150, 120, 90, 60, 30, 0)]
        back = [(by + rc + 0.02 * ((-z) / -bb) ** 2, z) for z in (-0.06, -0.3, -0.7, -1.0, bb)]
        cl = front + arc + back
        xs = [-0.78 + 1.56 * i / 7 for i in range(8)]
        cloth_strip(a, "Towel", cl, t, xs, "b3f_towel", ripple=0.022, zt=0.085)
        # dobby band near each hem (a touch thicker so it shows on both faces; same direction as the leaf it sits on)
        cloth_strip(a, "BandF", [(by - rc - 0.035 * (1.42 / 1.55) ** 2, -1.42), (by - rc - 0.035 * (1.31 / 1.55) ** 2, -1.31),
                                 (by - rc - 0.035 * (1.2 / 1.55) ** 2, -1.2)], t + 0.014, xs, "b3f_towel_band",
                    ripple=0.022, zt=0.085)
        cloth_strip(a, "BandB", [(by + rc + 0.02 * (1.02 / 1.3) ** 2, -1.02), (by + rc + 0.02 * (1.1 / 1.3) ** 2, -1.1),
                                 (by + rc + 0.02 * (1.18 / 1.3) ** 2, -1.18)], t + 0.014, xs, "b3f_towel_band",
                    ripple=0.022, zt=0.085)
        chrome_no_collide(a)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (
            f"1.5 studs/ft (Apt 3F). Chrome towel bar {L} long on two posts {OUT} off the wall, with a folded pale blue "
            f"bath towel hung over it; wall pivot (back centre, wall = +Y). The bar is {0 - (lo.z + hi.z) / 2:.2f} above "
            f"the pivot: mount the bar ~5.4 above the floor -> pivot at floor + {5.4 - (0 - (lo.z + hi.z) / 2):.2f}. "
            f"Chrome is non-colliding.")


if __name__ == "__main__":
    lib = Library("gen_bath")
    toilet(lib)
    pedestal_sink(lib)
    bathtub(lib)
    shower_tub(lib)
    shower_stall(lib)
    towel_ring(lib)
    urinal(lib)
    stall_partition(lib)
    stall_front(lib)
    sink_counter(lib)
    paper_towel(lib)
    hand_dryer(lib)
    soap_dispenser(lib)
    stall_front_wide(lib)
    sink_counter_triple(lib)
    urinal_screen(lib)
    grab_bar(lib)
    grab_bar(lib, "GrabBarLongA", L=4.5)
    tp_holder(lib)
    baby_station(lib)
    drinking_fountain(lib)
    drinking_fountain(lib, "DrinkingFountainPairA", pair=True)
    restroom_sign(lib, "RestroomSignMen", "men")
    restroom_sign(lib, "RestroomSignWomen", "women")
    restroom_sign(lib, "RestroomSignStaff", "staff")
    tub_apron_shower(lib)
    medicine_cabinet(lib)
    towel_bar(lib)
    lib.finish()
