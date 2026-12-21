"""Playground v2 (2026-12-21, user: the old play area's decor and positions made no sense).

A tower built to run along the long side of a narrow lot (slide out one end, stairs the other), a three-seat swing
bay, a dome climber, a sandbox under a shade sail and a calm two-colour rubber surface. Reuses the slide, the
guard panels and the palette of gen_park_play; park benches and spring riders are placed from the library.

Blender axes: the installer puts +X to world west and +Y to world south (same as gen_park_play).
1 unit = 1 stud, pivot = bottom centre.
"""

import math
import os
import random
import sys

import bmesh
from mathutils import Matrix, Vector
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
sys.path.insert(0, HERE)
from lib_common import Library, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_bath import join_parts  # noqa: E402
from gen_park_play import guard, ps_post, slide_parts, hull, strut, torus, rot_to, bar, pipe  # noqa: E402

PALETTE.update({
    "plg_base": ("A99A7E", 0.95, 0.0, "Rubber", 0),      # warm stone-tan poured rubber
    "plg_zone": ("94634F", 0.95, 0.0, "Rubber", 0),      # muted brick: fall zones under equipment
    "plg_sand": ("D8C69A", 0.95, 0.0, "Sand", 0),
    "plg_timber": ("8B6A48", 0.7, 0.0, "WoodPlanks", 0),
    "plg_sail": ("C9B98F", 0.8, 0.0, "Fabric", 0),
    "plg_pail": ("4D5F6B", 0.6, 0.0, "SmoothPlastic", 0),
})
CAT = "Yard"


def rounded(x0, x1, y0, y1, r, n=6):
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(n + 1):
            t = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


def slab(a, role, pts, z0, z1, sw, collide=False):
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]
    hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(hi)
    bm.faces.new(lo[::-1])
    return a._finish(role, bm, sw, collide=collide)


def surface(lib):
    W, D, cw = 96.0, 33.0, 0.6
    with lib.asset("PlayGroundSurface", CAT, "Box",
                   notes="96 x 33 poured rubber (top 0.3) in a 0.6 concrete curb (top 0.38), brick-coloured fall zones "
                         "under the swings, climber and tower (0.012 proud).") as a:
        a.rbox("Rubber", (-W / 2 + cw - 0.05, -D / 2 + cw - 0.05, 0), (W / 2 - cw + 0.05, D / 2 - cw + 0.05, 0.3),
               "plg_base", bev=0.03)
        x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
        for nm, lo, hi in (("CurbN", (x0, y1 - cw, 0), (x1, y1, 0.38)), ("CurbS", (x0, y0, 0), (x1, y0 + cw, 0.38)),
                           ("CurbW", (x0, y0 + cw - 0.04, 0), (x0 + cw, y1 - cw + 0.04, 0.38)),
                           ("CurbE", (x1 - cw, y0 + cw - 0.04, 0), (x1, y1 - cw + 0.04, 0.38))):
            a.rbox(nm, lo, hi, "concrete", bev=0.08, seg=2)
        # world east e, south s -> Blender (-e, s)
        for i, (e0, e1, s0, s1) in enumerate(((-46.0, -20.0, -13.5, 12.0), (-18.0, -4.0, -11.5, 3.0),
                                              (0.0, 41.0, -13.5, 0.5))):
            slab(a, f"Zone{i}", rounded(-e1, -e0, s0, s1, 3.0), 0.29, 0.312, "plg_zone")


def swings(lib):
    TOP, BR, XA, YF, LR = 11.0, 0.25, 11.0, 4.2, 0.18
    PZ = TOP - 0.45
    with lib.asset("PlaySwing3", CAT, "Default",
                   notes="Three-bay swing: two belt seats and one toddler bucket seat, A-frame ends. Seats = kept parts "
                         "PlaySwing3_Seat1..3 (non-colliding; swing about X at z %.2f)." % PZ) as a:
        a.tube("Beam", (-XA - 0.45, 0, TOP), (XA + 0.45, 0, TOP), BR, BR, "pkp_green", seg=12)
        for s in (-1, 1):
            for sy in (-1, 1):
                foot = Vector((s * (XA + 0.3), sy * YF, 0.0))
                a.tube("Legs", foot, (s * XA, sy * 0.12, TOP - 0.1), LR, LR, "pkp_green", seg=10)
                a.rbox("Feet", (foot.x - 0.3, foot.y - 0.3, 0), (foot.x + 0.3, foot.y + 0.3, 0.08), "blk_metal", bev=0.02)
            a.rbox("Yoke", (s * XA - 0.34, -0.55, TOP - 0.55), (s * XA + 0.34, 0.55, TOP + 0.3), "blk_metal", bev=0.08)
            a.tube("Ties", (s * (XA + 0.19), -YF * 0.55, TOP * 0.44), (s * (XA + 0.19), YF * 0.55, TOP * 0.44), 0.1, 0.1,
                   "pkp_green", seg=8)
        for n, x in ((1, -7.0), (2, 0.0), (3, 7.0)):
            bucket = n == 3
            zs = 2.5
            role = f"Seat{n}"
            for d in (-0.95, 0.95):
                a.rbox("Hangers", (x + d - 0.14, -0.16, PZ - 0.1), (x + d + 0.14, 0.16, TOP - 0.15), "steel_dk", bev=0.04)
                # chain: two thin strands with regular link collars
                a.tube(role, (x + d, 0, PZ), (x + d, 0, zs + (1.1 if bucket else 0.15)), 0.06, 0.06, "rubber", seg=6,
                       keep=True)
                z = PZ - 0.3
                while z > zs + 1.3:
                    a.tube(role, (x + d, 0, z), (x + d, 0, z - 0.14), 0.1, 0.1, "rubber", seg=6, keep=True)
                    z -= 0.55
            if bucket:
                a.rbox(role, (x - 1.05, -0.6, zs), (x + 1.05, 0.6, zs + 0.22), "rubber", bev=0.07, keep=True)
                for y in (-0.62, 0.52):
                    a.rbox(role, (x - 1.05, y, zs + 0.75), (x + 1.05, y + 0.1, zs + 1.2), "rubber", bev=0.04, keep=True)
                    a.rbox(role, (x - 0.16, y, zs + 0.15), (x + 0.16, y + 0.1, zs + 0.85), "rubber", bev=0.04, keep=True)
                for sx in (-1.08, 0.94):
                    a.rbox(role, (x + sx, -0.62, zs + 0.1), (x + sx + 0.14, 0.62, zs + 1.2), "rubber", bev=0.05, keep=True)
            else:
                pts = [(x + u, 0, zs + 0.3 * (abs(u) / 1.1) ** 2) for u in [-1.1 + 2.2 * j / 6 for j in range(7)]]
                bar(a, role, pts, (0.85, 0.14), "rubber", hint=(0, 0, 1), corner=0.05, cseg=1, cap=0.03, keep=True)
            mine = [ob for ob in a.parts if ob.name.split(".")[0].endswith("_" + role)]
            first = mine[0]
            join_parts(a, mine)
            first.name = first.data.name = "PlaySwing3_" + role
            first["collide"] = False


def dome(lib):
    R_, H = 5.0, 5.2
    with lib.asset("PlayDomeClimber", CAT, "PreciseConvexDecomposition",
                   notes="Climbing dome 10 across, 5.3 tall: eight arched ribs, two rung rings and a top hub.") as a:
        def at(t, ang):   # t = 0 at the ground, 1 at the top
            ph = t * math.pi / 2
            return Vector((R_ * math.cos(ph) * math.cos(ang), R_ * math.cos(ph) * math.sin(ang), H * math.sin(ph)))
        for k in range(8):
            ang = math.tau * k / 8
            pts = [at(i / 10, ang) for i in range(11)]
            a.sweep("Ribs", pts, 0.16, "pkp_green", res=2)
            f = at(0, ang)
            a.rbox("Feet", (f.x - 0.3, f.y - 0.3, 0), (f.x + 0.3, f.y + 0.3, 0.1), "blk_metal", bev=0.02)
        for t, sw in ((0.3, "pkp_sand"), (0.62, "pkp_sand")):
            for k in range(8):
                a.tube("Rungs", at(t, math.tau * k / 8), at(t, math.tau * (k + 1) / 8), 0.13, 0.13, sw, seg=6)
        a.lathe("Hub", [(0, -0.2), (0.6, -0.15), (0.5, 0.15), (0, 0.25)], "pkp_olive", seg=12, loc=(0, 0, H))


def tower(lib):
    ZL, ZH = 3.75, 6.0
    with lib.asset("PlayTowerB", CAT, "PreciseConvexDecomposition",
                   notes="Play tower 32 x 9.6 along X: ground stairs (world west), low deck 3.75, roofed high deck 6, "
                         "climbing wall on the north face, slide out of the world-east end (bbox includes it).") as a:
        for tag, x0, x1, z in (("Low", 0.0, 8.0, ZL), ("High", -8.0, 0.0, ZH)):
            a.rbox(f"Deck{tag}", (x0, -4, z - 0.2), (x1, 4, z), "pkp_deck", bev=0.05)
            a.rbox(f"Rim{tag}", (x0 + 0.05, -3.95, z - 0.45), (x1 - 0.05, 3.95, z - 0.18), "pkp_green", bev=0.04)
        for k, (x0, x1, z) in enumerate(((0.0, 1.2, 5.25), (1.2, 2.4, 4.5))):
            a.rbox(f"Step{k}", (x0 - 0.02, -2.0, ZL - 0.05), (x1, 2.0, z), "pkp_deck", bev=0.05)
        for k in range(4):                       # ground stairs, risers 0.75
            x0 = 8.0 + k * 1.125
            z = ZL - 0.75 * (k + 1)
            if z > 0.1:
                a.rbox(f"Tread{k}", (x0 - 0.02, -2.0, z - 0.18), (x0 + 1.14, 2.0, z), "pkp_deck", bev=0.04)
        for y in (-2.05, 2.05):
            hull(a, f"Stringer{y}", [(x, y + d, z) for d in (-0.09, 0.09) for x, z in
                                     ((12.5, 0.0), (11.9, 0.0), (12.5, 0.95), (8.0, ZL + 0.05), (7.8, ZL - 0.45))],
                 "pkp_green", bev=0.03, seg=1)
            a.tube("HandPost", (12.0, y * 1.1, 0), (12.0, y * 1.1, 3.0), 0.13, 0.13, "pkp_green", seg=8)
            pipe(a, f"HandRail{y}", [(12.0, y * 1.1, 2.8), (8.0, y * 1.1, ZL + 2.9), (7.75, y * 1.1, ZL + 2.9)], 0.1,
                 "pkp_green", fillet=0.3, seg=8, arc=2)
        for i, (x, y) in enumerate(((-7.75, -3.75), (-7.75, 3.75), (-0.25, -3.75), (-0.25, 3.75))):
            ps_post(a, f"H{i}", x, y, 12.45, cap=False)
        for i, (x, y) in enumerate(((7.75, -3.75), (7.75, 3.75), (7.75, -2.25), (7.75, 2.25), (3.9, -3.75), (3.9, 3.75))):
            ps_post(a, f"L{i}", x, y, ZL + 4.2)
        for i, (x, y) in enumerate(((-7.75, -2.35), (-7.75, 2.35))):
            ps_post(a, f"G{i}", x, y, ZH + 4.2)
        guard(a, "LN1", (0.0, -3.75), (3.9, -3.75), ZL)
        guard(a, "LN2", (3.9, -3.75), (7.75, -3.75), ZL, panel_sw="pkp_olive")
        guard(a, "LS1", (0.0, 3.75), (3.9, 3.75), ZL, panel_sw="pkp_olive")
        guard(a, "LS2", (3.9, 3.75), (7.75, 3.75), ZL)
        guard(a, "LW1", (7.75, -3.75), (7.75, -2.25), ZL)
        guard(a, "LW2", (7.75, 2.25), (7.75, 3.75), ZL)
        guard(a, "HS", (-7.75, 3.75), (-0.25, 3.75), ZH, panel_sw="pkp_olive")
        guard(a, "HE1", (-7.75, -3.75), (-7.75, -2.35), ZH)
        guard(a, "HE2", (-7.75, 2.35), (-7.75, 3.75), ZH)
        torus(a, "Porthole", (-4.0, 3.82, ZH + 1.95), (0, 1, 0), 0.8, 0.09, "pkp_sand", seg=20, sides=5)
        a.tube("SlideBar", (-7.75, -2.35, ZH + 3.3), (-7.75, 2.35, ZH + 3.3), 0.11, 0.11, "pkp_green", seg=8)
        # roof
        x0, x1, ez = -8.6, 0.6, 12.4
        hull(a, "Roof", [(x, y, z) for x in (x0, x1) for y in (-4.6, 4.6) for z in (ez, ez + 0.2)] + [(-4.0, 0, 14.8)],
             "pkp_olive", bev=0.06, seg=1)
        a.rbox("RoofRing", (x0 + 0.3, -4.3, ez - 0.3), (x1 - 0.3, 4.3, ez + 0.05), "pkp_green", bev=0.05)
        a.lathe("Finial", [(0, -0.3), (0.3, -0.2), (0.2, 0.05), (0, 0.25)], "pkp_green", seg=10, loc=(-4.0, 0, 14.8))
        # climbing wall on the north (-y) face of the high deck
        hull(a, "ClimbWall", [(x, y, z) for x in (-6.5, -1.5) for y, z in
                              ((-4.95, 0.0), (-4.5, 0.0), (-4.3, ZH + 0.02), (-3.98, ZH + 0.02))],
             "pkp_stone", bev=0.05, seg=1)
        nrm = Vector((0, -1.0, 0.65 / ZH)).normalized()
        for i, (x, z) in enumerate(((-5.6, 0.7), (-3.0, 1.1), (-4.6, 1.9), (-2.2, 2.5), (-5.4, 3.1), (-3.6, 3.7),
                                    (-2.4, 4.5), (-4.8, 4.9))):
            y = -4.95 + 0.65 * z / ZH
            r = 0.2 + 0.04 * (i % 3)
            a.lathe(f"Hold{i}", [(0, -0.02), (r, -0.02), (r * 0.75, r * 0.6), (0, r * 0.85)],
                    "pkp_terra" if i % 2 else "pkp_slate", seg=7, loc=(x, y, z), rot=rot_to(nrm))
        for x in (-6.6, -1.4):
            a.tube("WallRail", (x, -4.97, 0.0), (x, -4.25, ZH + 0.1), 0.11, 0.11, "pkp_green", seg=8)
        # slide: built along +Y from its entry, turned to run toward -X (world east) off the high deck's end
        before = set(a.parts)
        slide_parts(a, "PlayTowerB")
        bpy.context.view_layer.update()
        move = Matrix.Translation((-8.0, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z")
        for ob in [p for p in a.parts if p not in before]:
            ob.matrix_world = move @ ob.matrix_world
        bpy.context.view_layer.update()


def sandbox(lib):
    S, H = 5.5, 0.95
    with lib.asset("PlaySandbox", CAT, "Default",
                   notes="Timber-edged sandbox 11 x 11, sand top ~0.6, corner seats, pail and spade.") as a:
        for i in range(4):
            m = Matrix.Rotation(math.radians(90 * i), 4, "Z")
            for k, z in enumerate((0.0, H / 2)):
                ob = a.rbox(f"Timber{i}{k}", (-S, S - 0.6, z), (S - 0.57, S, z + H / 2 + 0.005), "plg_timber", bev=0.06)
                bpy.context.view_layer.update()
                ob.matrix_world = m @ ob.matrix_world
            c = m @ Vector((S - 0.75, S - 0.75, 0))
            a.rbox(f"Seat{i}", (c.x - 0.95, c.y - 0.95, H - 0.02), (c.x + 0.95, c.y + 0.95, H + 0.18), "plg_timber",
                   bev=0.06)
        rng = random.Random(3)
        n = 10
        bm = bmesh.new()
        grid = [[bm.verts.new((-S + 0.55 + (2 * S - 1.1) * i / n, -S + 0.55 + (2 * S - 1.1) * j / n,
                               0.55 + (0 if i in (0, n) or j in (0, n) else rng.uniform(-0.04, 0.16))))
                 for j in range(n + 1)] for i in range(n + 1)]
        for i in range(n):
            for j in range(n):
                bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
        a._finish("Sand", bm, "plg_sand", recalc=False)
        a.lathe("Pail", [(0, 0), (0.34, 0), (0.48, 0.7), (0.54, 0.72), (0.54, 0.8), (0.42, 0.78), (0.3, 0.1), (0, 0.1)],
                "pkp_terra", seg=14, loc=(1.6, -1.4, 0.42))
        a.tube("Spade", (-1.9, 0.9, 0.75), (-0.9, 1.7, 0.72), 0.08, 0.08, "plg_pail", seg=8, cap_round=0.6)
        a.rbox("SpadeBlade", (-2.55, 0.35, 0.66), (-1.75, 0.95, 0.76), "plg_pail", bev=0.04, rot=(0, 0, math.radians(38)))


def shade(lib):
    S, H = 6.6, 10.0
    with lib.asset("PlayShadeSail", CAT, "Default",
                   notes="Square shade sail 13 x 13 on four posts, corners at alternating heights.") as a:
        corners = [(-S, -S, H), (S, -S, H - 1.6), (S, S, H), (-S, S, H - 1.6)]
        for x, y, z in corners:
            a.tube("Posts", (x, y, 0), (x, y, z + 0.35), 0.24, 0.2, "pkp_green", seg=10, cap_round=0.6)
            a.rbox("Feet", (x - 0.45, y - 0.45, 0), (x + 0.45, y + 0.45, 0.12), "blk_metal", bev=0.03)
        n = 12
        P = [Vector(c) for c in corners]
        P = [p + (Vector((0, 0, p.z)) - p) * 0.06 for p in P]
        bm = bmesh.new()

        def pt(u, v):
            p = P[0].lerp(P[1], u).lerp(P[3].lerp(P[2], u), v)
            pull = 0.09 * (math.sin(math.pi * u) * (1 - abs(2 * v - 1)) ** 0 * abs(2 * v - 1) ** 3
                           + math.sin(math.pi * v) * abs(2 * u - 1) ** 3)      # scalloped edges
            c = Vector((0, 0, p.z))
            p = p + (c - p) * pull
            p.z -= 0.7 * math.sin(math.pi * u) * math.sin(math.pi * v)
            return p
        g = [[bm.verts.new(pt(i / n, j / n)) for j in range(n + 1)] for i in range(n + 1)]
        for i in range(n):
            for j in range(n):
                bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
        ob = a._finish("Sail", bm, "plg_sail", recalc=False, collide=False)
        ob["double_sided"] = True
        for p, c in zip(P, corners):
            a.tube("Cables", p, (c[0], c[1], c[2] + 0.15), 0.05, 0.05, "steel", seg=6)


if __name__ == "__main__":
    lib = Library("gen_playground")
    surface(lib)
    swings(lib)
    dome(lib)
    tower(lib)
    sandbox(lib)
    shade(lib)
    lib.finish()
