"""Back-alley shell and wall fixtures for the Alleyway crime scene map (Cleaning Contracts), category Alley.

Brief
- A working downtown back alley: stained red-brown brick and faded painted block, galvanised and painted steel. Worn,
  municipal, nothing new or decorative. Seen from 2-30 studs at standing height, the upper storeys from the ground.
- Scale: 1 ft = 1.5 studs, avatar ~5. Every wall length is a multiple of 1.5, walls 1.5 thick, alley face = -Y,
  pivot on the wall line at the base; chain pieces at (L1 + L2) / 2.
- Silhouettes: tall flat brick slabs with a stone cap; a low two-tone block wall; barred window = a dark grid under
  a steel lintel; meter bank = a row of glass domes beside a switch box; gas meter = a box hanging in a pipe loop;
  siamese = red post with two capped snouts; stoop = three chunky concrete steps.
- Brick 1.5 x 0.75 (same grid as kit_shop's block), running bond, so the bond carries across chained pieces and from
  the 42 walls into the 18 uppers. Dark base (2 courses + soldier course) and a soldier course at the top.
- Brick budget trick: a 24 x 42 wall is ~900 bricks a face. Even courses are one strip with thin head-joint lines in
  front (hidden behind the odd courses, which stand 0.044 prouder and are single bricks). Bed joints on the alley
  face are sloped mortar, so the relief catches light. Bricks cut by a piece end never change colour (no seam).
- Block wall: every block on the alley face is a relief (face + bottom chamfer); the back uses the brick trick.
- Joins: everything overlaps or lies on what carries it; bolts sink 0.01. Budgets: walls ~2,500, fixtures <= 2,500.
"""

import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
sys.path.insert(0, HERE)
from lib_common import Library, R  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402
from gen_bath import join_parts  # noqa: E402
from gen_chairs import pipe  # noqa: E402
from gen_play_patio import rot_to  # noqa: E402

PALETTE.update({
    "alw_brick": ("74453A", 0.85, 0.0, "SmoothPlastic", 0),       # stained red-brown common brick
    "alw_brick_dk": ("613A32", 0.85, 0.0, "SmoothPlastic", 0),    # sooty / burnt bricks, water streaks
    "alw_brick_base": ("4A3430", 0.85, 0.0, "SmoothPlastic", 0),  # base and soldier courses
    "alw_brick_patch": ("835749", 0.85, 0.0, "SmoothPlastic", 0), # newer patched bricks
    "alw_mortar": ("7B7268", 0.9, 0.0, "SmoothPlastic", 0),       # dirty mortar
    "alw_stone": ("A09A8D", 0.85, 0.0, "SmoothPlastic", 0),       # weathered coping / sills
    "alw_stone_jt": ("6F6A60", 0.9, 0.0, "SmoothPlastic", 0),
    "alw_block": ("B3AF9E", 0.8, 0.0, "SmoothPlastic", 0),        # faded painted block
    "alw_block_jt": ("918D7E", 0.85, 0.0, "SmoothPlastic", 0),
    "alw_dado": ("5B6A66", 0.75, 0.0, "SmoothPlastic", 0),        # grey-green lower band
    "alw_dado_jt": ("47534F", 0.85, 0.0, "SmoothPlastic", 0),
    "alw_block_patch": ("9EA09B", 0.8, 0.0, "SmoothPlastic", 0),  # painted-over graffiti
    "alw_steel_paint": ("586660", 0.5, 0.2, "SmoothPlastic", 0),  # painted steel door
    "alw_steel_frame": ("434D4A", 0.5, 0.2, "SmoothPlastic", 0),  # door frame, lintels
    "alw_rust": ("6E4630", 0.85, 0.1, "SmoothPlastic", 0),
    "alw_galv": ("9CA1A2", 0.45, 0.7, "SmoothPlastic", 0),        # galvanised steel
    "alw_meter": ("8B9290", 0.5, 0.3, "SmoothPlastic", 0),        # utility grey enamel
    "alw_gas": ("B98F30", 0.55, 0.1, "SmoothPlastic", 0),         # weathered yellow gas pipe
    "alw_red": ("A3271F", 0.45, 0.1, "SmoothPlastic", 0),         # fire red
    "alw_pane": ("1B2328", 0.12, 0.0, "Glass", 0),                # dark, dirty window glass
    "alw_dome": ("D5E0E2", 0.05, 0.0, "Glass", 0.55),             # meter cover glass
    "alw_dial": ("E4E2D8", 0.6, 0.0, "SmoothPlastic", 0),
    "alw_step": ("98948B", 0.9, 0.0, "SmoothPlastic", 0),         # worn concrete steps
    "alw_slab": ("99958C", 0.9, 0.0, "Concrete", 0),              # alley slab
    "alw_slab_st1": ("918D84", 0.9, 0.0, "Concrete", 0),          # stains
    "alw_slab_st2": ("85817A", 0.9, 0.0, "Concrete", 0),
    "alw_gutter": ("6F6C65", 0.9, 0.0, "Concrete", 0),
    "alw_slab_jt": ("4A4844", 0.95, 0.0, "Concrete", 0),          # joint filler, slab body
})
REFLECTANCE.update({"alw_galv": 0.08, "alw_pane": 0.05})

CAT = "Alley"
PCD = "PreciseConvexDecomposition"
BX, BZ, J = 1.5, 0.75, 0.075
D_ODD, D_LINE, D_EVEN = 0.75, 0.728, 0.706      # brick layers, front to back
D_CORE_F, D_CORE_B = 0.67, 0.68                 # core plane on the alley face / on the back
END_IN = 0.025                                  # core sits this far inside the end bricks
DOOR = (-2.25, 2.25, 0.0, 9.0)
LINTEL = (-3.0, 3.0, 9.0, 9.75)


# ------------------------------------------------------------------ geometry helpers
# Copied from kit_shop.py: that script has no __main__ guard, so importing it rebuilds out/kit_shop.
def ext(a, role, prof, t0, t1, swatch, axis="x", keep=False, collide=True):
    """Extrude a closed 2D profile from t0 to t1 along axis ((y, z) for x, (x, z) for y, (x, y) for z)."""
    def P(t, u, v):
        return {"x": (t, u, v), "y": (u, t, v), "z": (u, v, t)}[axis]
    bm = bmesh.new()
    A = [bm.verts.new(P(t0, u, v)) for u, v in prof]
    B = [bm.verts.new(P(t1, u, v)) for u, v in prof]
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bm.faces.new(A)
    bm.faces.new(list(reversed(B)))
    return a._finish(role, bm, swatch, keep=keep, collide=collide)


def box(a, role, lo, hi, swatch, keep=False, collide=True):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    return ext(a, role, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, swatch, keep=keep, collide=collide)


def oface(bm, vs, out):
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.dot(Vector(out)) < 0:
        f.normal_flip()
    return f


def hull(a, role, pts, swatch, keep=False):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    res = bmesh.ops.convex_hull(bm, input=vs, use_existing_faces=False)
    junk = list({v for v in res["geom_interior"] + res["geom_unused"] if isinstance(v, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(bm, geom=junk, context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=0.01, verts=bm.verts[:], edges=bm.edges[:])
    return a._finish(role, bm, swatch, keep=keep, sharp=12)


def rects_minus(x0, x1, z0, z1, holes):
    """Rectangle [x0,x1] x [z0,z1] minus holes (hx0, hx1, hz0, hz1) -> rectangles."""
    xs = sorted({x0, x1} | {min(max(h[i], x0), x1) for h in holes for i in (0, 1)})
    cols = []
    for a_, b_ in zip(xs, xs[1:]):
        if b_ - a_ < 1e-6:
            continue
        m = (a_ + b_) / 2
        iv = [[z0, z1]]
        for hx0, hx1, hz0, hz1 in holes:
            if hx0 < m < hx1:
                nv = []
                for r0, r1 in iv:
                    if hz1 <= r0 or hz0 >= r1:
                        nv.append([r0, r1])
                        continue
                    if hz0 > r0:
                        nv.append([r0, hz0])
                    if hz1 < r1:
                        nv.append([hz1, r1])
                iv = nv
        iv = [tuple(r) for r in iv if r[1] - r[0] > 1e-4]
        if cols and cols[-1][2] == iv and abs(cols[-1][1] - a_) < 1e-6:
            cols[-1][1] = b_
        else:
            cols.append([a_, b_, iv])
    return [(a_, b_, za, zb) for a_, b_, iv in cols for za, zb in iv]


# ------------------------------------------------------------------ walls
class Faces:
    """Collects quads per (role, swatch)."""

    def __init__(self):
        self.bms = {}

    def quad(self, sw, pts, out):
        bm = self.bms.setdefault(sw, bmesh.new())
        oface(bm, [bm.verts.new(p) for p in pts], out)

    def rect(self, sw, s, d, xa, xb, za, zb):
        y = s * d
        self.quad(sw, [(xa, y, za), (xb, y, za), (xb, y, zb), (xa, y, zb)], (0, s, 0))

    def write(self, a, clean, collide):
        for sw, bm in self.bms.items():
            role = {clean: "CleanWall"}.get(sw, "Face_" + sw)
            a._finish(role.replace("_", ""), bm, sw, recalc=False, smooth=False, collide=collide)


def rows_brick(h, base):
    """(za, zb, kind, row number) from the ground up; kind 'even' / 'odd' (running bond) or 'soldier'."""
    out, z, c = [], 0.0, 0
    while z < h - 1e-6:
        if (base and abs(z - 1.5) < 1e-6) or abs(z - (h - 1.5)) < 1e-6:
            out.append((z, z + 1.5, "soldier", c))
            z, c = z + 1.5, c + 2
        else:
            out.append((z, z + BZ, "odd" if c % 2 else "even", c))
            z, c = z + BZ, c + 1
    return out


def bond_cells(kind, x0, x1):
    """Brick cells (xa, xb, left is a joint, right is a joint) of one course."""
    w = 0.75 if kind == "soldier" else BX
    js = [x0 + (BX / 2 if kind == "odd" else 0) + w * k for k in range(int((x1 - x0) / w) + 2)]
    js = [round(j, 5) for j in js if j <= x1 + 1e-6]
    cuts = sorted({round(x0, 5), round(x1, 5), *js})
    return [(p, q, p in js, q in js) for p, q in zip(cuts, cuts[1:]) if q - p > 1e-5]


def layered_face(F, s, x0, x1, h, rows, holes, colour, mortar, d_core, slopes):
    """One wall face: even courses as strips, head-joint lines, odd courses as single bricks."""
    for za, zb, kind, c in rows:
        z0, z1 = za + J / 2, zb - J / 2
        if kind == "even":
            # strip, split only where the colour changes
            runs = []
            for xa, xb, _l, _r in bond_cells(kind, x0, x1):
                sw = colour(s, c, kind, xa, xb, za)
                if runs and runs[-1][2] == sw:
                    runs[-1][1] = xb
                else:
                    runs.append([xa, xb, sw])
            for xa, xb, sw in runs:
                for r in rects_minus(xa, xb, z0, z1, holes):
                    F.rect(sw, s, D_EVEN, *r)
        else:
            for xa, xb, lj, rj in bond_cells(kind, x0, x1):
                sw = colour(s, c, kind, xa, xb, za)
                for r in rects_minus(xa + (J / 2 if lj else 0), xb - (J / 2 if rj else 0), z0, z1, holes):
                    if r[1] - r[0] > 0.05:
                        F.rect(sw, s, D_ODD, *r)
        if slopes and za > 0:
            # sloped bed joint: from this course's bottom edge back down to the core
            y = s * (D_EVEN if kind == "even" else D_ODD)
            for xa, xb, *_ in rects_minus(x0, x1, za - J / 2, za + J / 2, holes):
                F.quad(mortar, [(xa, s * d_core, za - J / 2), (xb, s * d_core, za - J / 2), (xb, y, za + J / 2),
                                (xa, y, za + J / 2)], (0, s, -1))
    # head joints of the even courses: full-height lines per run of running-bond courses
    zones, cur = [], None
    for za, zb, kind, _c in rows:
        if kind == "soldier":
            cur = None
        elif cur is None:
            cur = [za, zb]
            zones.append(cur)
        else:
            cur[1] = zb
    n = round((x1 - x0) / BX)
    for k in range(n + 1):
        x = x0 + BX * k
        xa, xb = max(x0, x - J / 2), min(x1, x + J / 2)
        for za, zb in zones:
            for r in rects_minus(xa, xb, za, zb, holes):
                if r[1] - r[0] > 0.02:
                    F.rect(mortar, s, D_LINE, *r)


def ends(F, x0, x1, rows, holes, colour):
    """Brick courses on the closed ends and on the door jambs."""
    for za, zb, kind, c in rows:
        z0, z1 = za + J / 2, zb - J / 2
        faces = [(x0, -1), (x1, 1)] + [(hx, sgn) for ha, hb, h0, h1 in holes[:1] for hx, sgn in ((ha, 1), (hb, -1))
                                       if zb <= h1 + 1e-6]
        for x, sgn in faces:
            F.quad(colour(-1, c, kind, x0, x1, za), [(x, -D_EVEN, z0), (x, D_EVEN, z0), (x, D_EVEN, z1),
                                                      (x, -D_EVEN, z1)], (sgn, 0, 0))


def core(a, x0, x1, za, zb, sw, holes, yf=-D_CORE_F):
    """Wall core, END_IN inside the closed ends and door jambs; the piece over a door laps the sides (no slit).
    Door walls keep the core as its own mesh: it is what collides, the brick sheets don't."""
    obs = []
    for xa, xb, z0, z1 in rects_minus(x0, x1, za, zb, holes):
        d = -0.04 if holes and abs(xa - DOOR[0]) < 1e-6 else END_IN
        obs.append(box(a, "Core" + sw.replace("_", ""), (xa + d, yf, z0), (xb - d, D_CORE_B, z1), sw,
                       keep=bool(holes)))
    if len(obs) > 1:
        join_parts(a, obs)


def lintel(a):
    """Rusty painted steel channel over the door, the full wall thickness."""
    xa, xb, za, zb = LINTEL
    prof = [(-0.75, za), (0.75, za), (0.75, za + 0.13), (0.68, za + 0.16), (0.68, zb - 0.16), (0.75, zb - 0.13),
            (0.75, zb), (-0.75, zb), (-0.75, zb - 0.13), (-0.68, zb - 0.16), (-0.68, za + 0.16), (-0.75, za + 0.13)]
    ext(a, "Lintel", prof, xa, xb, "alw_steel_frame")
    # rust bleeding along the web's foot
    for s in (-1, 1):
        for x, w in ((-2.1, 1.1), (0.7, 1.9)):
            hull(a, "LintelRust", [(x + dx * w / 2 * k, s * y, z) for dx in (-1, 1)
                                   for k, z in ((1, za + 0.17), (0.75, za + 0.3)) for y in (0.6, 0.692)], "alw_rust")


def brick_colours(L, base, h):
    """Deterministic brick colours: dark burnt bricks, soot streaks under the top, one patched repair."""
    rng = random.Random(f"alley{L}{h}")
    burnt = {(s, c, k) for s in (-1, 1) for c in range(60) for k in range(40)
             if rng.random() < ((0.2 if c % 2 else 0.03) if s < 0 and c < 16 else (0.15 if c % 2 else 0.0))}
    streak = {}
    if L >= 6:
        for _ in range(max(1, int(L / 8))):
            streak[rng.randrange(1, int(L / BX) - 1)] = rng.randrange(5, 11)
    # repair patch: ragged block of newer bricks on the alley face
    patch = None
    if L >= 6:
        pw = 2 if L < 12 else 3
        pk = rng.randrange(1, max(2, int(L / BX) - pw))
        pc = rng.randrange(9, 14)
        patch = (pk, pk + pw, pc, pc + (4 if L < 12 else 5))
    n = round(h / BZ)

    def colour(s, c, kind, xa, xb, z):
        if kind == "soldier" or (base and z < 1.5):
            return "alw_brick_base"
        k = int((xa + L / 2) / BX + 1e-4)
        if xa < -L / 2 + 1e-4 or xb > L / 2 - 1e-4:
            return "alw_brick"
        if s < 0 and patch and patch[0] <= k < patch[1] and patch[2] <= c < patch[3]:
            return "alw_brick_patch"
        if s < 0 and kind == "odd" and k in streak and n - 2 - c <= streak[k]:
            return "alw_brick_dk"
        return "alw_brick_dk" if (s, c, k) in burnt else "alw_brick"
    return colour


def brick_wall(lib, name, L, h, base=True, door=False):
    with lib.asset(name, category=CAT, collision=PCD if door else "Box") as a:
        x0, x1 = -L / 2, L / 2
        holes = [DOOR, LINTEL] if door else []
        rows = rows_brick(h, base)
        col = brick_colours(L, base, h)
        F = Faces()
        # the back is plain running bond to the ground (no soldier courses): it faces the building or the block
        back = [(BZ * c, BZ * (c + 1), "odd" if c % 2 else "even", c) for c in range(round(h / BZ))]
        for s, d, sl, rw in ((-1, D_CORE_F, True, rows), (1, D_CORE_B, False, back)):
            layered_face(F, s, x0, x1, h, rw, holes, col, "alw_mortar", d, sl)
        ends(F, x0, x1, rows, holes, col)
        F.write(a, "alw_brick", collide=not door)
        core(a, x0, x1, 0, h, "alw_mortar", holes[:1])
        if door:
            lintel(a)
        a.rec["notes"] = (
            f"Stained brick alley wall {L} long, 1.5 thick, {h} tall, alley face = -Y, both faces and ends finished; "
            "pivot on the wall line at the base. Chain on the 1.5 grid (the bond carries across). "
            + ("Dark base and soldier courses on the alley face, plain bond on the back. " if base else "Stack on a 42 wall for a 4-storey back. ")
            + ("Opening 4.5 x 9 centred (AlleySteelDoor, pivot at the wall pivot), steel lintel; only the core and "
               "lintel collide. " if door else "") + "CleanWall = main brick mesh (pressure washing).")


def block_wall(lib, name, L, door=False, h=18.0):
    with lib.asset(name, category=CAT, collision=PCD if door else "Box") as a:
        x0, x1 = -L / 2, L / 2
        holes = [DOOR, LINTEL] if door else []
        rows = [(BZ * c, BZ * (c + 1), "odd" if c % 2 else "even", c) for c in range(round(h / BZ))]
        rng = random.Random(f"block{L}{door}")
        dado = 4.5
        # painted-over graffiti: rectangles of slightly wrong grey; and a few bare patches in the band
        rects = []
        if L >= 6 and not door:
            rects = [(-L * 0.28, -L * 0.28 + min(4.5, L * 0.4), 4.5, 7.5)]
        if L >= 24:
            rects += [(4.5, 9.0, 6.0, 8.25)]
        bare = {(c, k) for c in range(6) for k in range(20) if rng.random() < 0.03}

        def colour(s, c, kind, xa, xb, z):
            edge = xa < x0 + 1e-4 or xb > x1 - 1e-4
            if z < dado:
                return "alw_block_patch" if s < 0 and not edge and (c, int((xa - x0) / BX)) in bare else "alw_dado"
            m = (xa + xb) / 2
            if s < 0 and not edge and any(p <= m <= q and u <= z < v for p, q, u, v in rects):
                return "alw_block_patch"
            return "alw_block"
        F = Faces()
        # alley face: every block is a relief
        yb, ins = -0.71, 0.035
        for za, zb, kind, c in rows:
            for xa, xb, lj, rj in bond_cells(kind, x0, x1):
                sw = colour(-1, c, kind, xa, xb, za)
                for p, q, u, v in rects_minus(xa + (J / 2 if lj else 0), xb - (J / 2 if rj else 0), za + J / 2,
                                              zb - J / 2, holes):
                    if q - p < 0.05:
                        continue
                    il, ir = ins if lj else 0, ins if rj else 0
                    f = [(p + il, -0.75, u + ins), (q - ir, -0.75, u + ins), (q - ir, -0.75, v), (p + il, -0.75, v)]
                    F.quad(sw, f, (0, -1, 0))
                    F.quad(sw, [(p, yb, u), (q, yb, u), f[1], f[0]], (0, -1, -1))
        layered_face(F, 1, x0, x1, h, rows, holes, colour, "alw_block_jt", D_CORE_B, False)

        def endcol(s, c, kind, xa, xb, z):
            return "alw_dado" if z < dado else "alw_block"
        ends(F, x0, x1, rows, holes, endcol)
        F.write(a, "alw_block", collide=not door)
        for z0, z1, sw in ((0, dado, "alw_dado_jt"), (dado, h, "alw_block_jt")):
            core(a, x0, x1, z0, z1, sw, holes[:1], yf=yb)
        if door:
            lintel(a)
        a.rec["notes"] = (
            f"Painted concrete block wall {L} long, 1.5 thick, {h:g} tall: grey-green band to 4.5, faded paint above, "
            "alley face = -Y, both faces and ends finished. Same grid and pivot as the AlleyBrickWall pieces. "
            + ("Opening 4.5 x 9 centred with a steel lintel; only the core and lintel collide. " if door else "")
            + "CleanWall = main painted-block mesh.")


def coping(lib, name, L):
    """Stone coping in 3-stud lengths: weathered (two-way) top, chamfered arrises, drip groove, open joints."""
    with lib.asset(name, category=CAT, collision="Box") as a:
        def prof(i):
            o = 0.95 - i
            return [(-o, i), (-0.86, i), (-0.84, 0.05 + i), (-0.8, 0.05 + i), (-0.78, i), (0.78, i), (0.8, 0.05 + i),
                    (0.84, 0.05 + i), (0.86, i), (o, i), (o, 0.42 - i), (o - 0.05, 0.47 - i), (0.0, 0.6 - i),
                    (-o + 0.05, 0.47 - i), (-o, 0.42 - i)]
        bm = bmesh.new()
        n = round(L / 3)
        c = 0.03
        for k in range(n):
            xa, xb = -L / 2 + 3 * k + 0.025, -L / 2 + 3 * (k + 1) - 0.025
            loops = [[bm.verts.new((x, y, z)) for y, z in prof(i)]
                     for x, i in ((xa, c), (xa + c, 0), (xb - c, 0), (xb, c))]
            for A, B in zip(loops, loops[1:]):
                for i in range(len(A)):
                    j = (i + 1) % len(A)
                    bm.faces.new((A[i], A[j], B[j], B[i]))
            bm.faces.new(loops[0])
            bm.faces.new(loops[-1][::-1])
        a._finish("Stones", bm, "alw_stone")
        ext(a, "Joint", [(-0.87, 0.02), (0.87, 0.02), (0.87, 0.42), (0, 0.55), (-0.87, 0.42)], -L / 2, L / 2,
            "alw_stone_jt")
        a.rec["notes"] = (f"Weathered stone coping {L} x 1.9 x 0.6 in 3-stud lengths; sits on any 1.5 thick alley wall "
                          "(42, 60 or 18) on the same wall line. Joints line up when chained.")


# ------------------------------------------------------------------ door, window
def screw(a, role, p, n, sw="alw_galv", r=0.035):
    a.lathe(role, [(0, -0.01), (r, -0.01), (r * 0.7, 0.02), (0, 0.022)], sw, seg=6, loc=p, rot=rot_to(n))


def steel_door(lib, name="AlleySteelDoor"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        P, FR = "alw_steel_paint", "alw_steel_frame"
        yf, yb = -0.06, 0.2                                # frame front / back; lever reaches -0.2
        for s in (-1, 1):
            a.rbox("Jamb", (min(s * 2.25, s * 1.97), yf, 0), (max(s * 2.25, s * 1.97), yb, 9.0), FR, bev=0.03)
        a.rbox("Head", (-2.25, yf, 8.72), (2.25, yb, 9.0), FR, bev=0.03)
        a.rbox("Stop", (-2.0, 0.12, 0.05), (2.0, yb - 0.01, 8.8), "alw_slab_jt")          # dark gap behind the leaf
        ext(a, "Threshold", [(yf - 0.03, 0), (yb, 0), (yb, 0.1), (0.04, 0.13), (yf - 0.03, 0.04)], -1.99, 1.99,
            "alw_galv")
        a.rbox("Leaf", (-1.92, 0.0, 0.17), (1.92, 0.17, 8.67), P, bev=0.025)
        # raised perimeter seam of the two skins (stiffening ribs), bent drip over the head
        a.rbox("RailT", (-1.72, -0.02, 6.55), (1.72, 0.02, 6.72), P, bev=0.015)
        a.rbox("RailM", (-1.72, -0.02, 2.05), (1.72, 0.02, 2.22), P, bev=0.015)
        for s in (-1, 1):
            a.rbox("Stile", (min(s * 1.72, s * 1.58), -0.02, 2.1), (max(s * 1.72, s * 1.58), 0.02, 6.7), P, bev=0.015)
        ext(a, "Drip", [(0.02, 8.6), (-0.05, 8.5), (-0.13, 8.47), (-0.13, 8.5), (-0.05, 8.55), (0.02, 8.7)], -1.95,
            1.95, "alw_galv")
        # kick plate, scuffed, with screws
        a.rbox("Kick", (-1.8, -0.025, 0.3), (1.8, 0.02, 1.75), "alw_galv", bev=0.012)
        for x in (-1.68, -0.56, 0.56, 1.68):
            for z in (0.42, 1.63):
                screw(a, "KickScrew", (x, -0.025, z), (0, -1, 0), sw="steel_dk")
        # latch guard, lever set, deadbolt (lock side = +X)
        a.rbox("Guard", (1.5, -0.035, 3.35), (1.99, 0.02, 5.35), "alw_galv", bev=0.012)
        for z in (3.5, 5.2):
            screw(a, "GuardBolt", (1.62, -0.035, z), (0, -1, 0), sw="steel_dk", r=0.045)
        a.rbox("LeverPlate", (1.12, -0.05, 3.75), (1.42, 0.02, 4.75), "steel_dk", bev=0.02)
        a.tube("LeverNeck", (1.27, 0.0, 4.05), (1.27, -0.15, 4.05), 0.07, 0.06, "steel_dk", seg=10)
        a.rbox("Lever", (0.62, -0.2, 3.98), (1.34, -0.12, 4.12), "steel_dk", bev=0.03, seg=2)
        a.tube("Bolt", (1.27, 0.0, 4.52), (1.27, -0.09, 4.52), 0.1, 0.09, "brass", seg=12)
        a.rbox("Key", (1.258, -0.096, 4.47), (1.282, -0.07, 4.57), "black")
        a.tube("Peep", (0, 0.0, 5.95), (0, -0.035, 5.95), 0.06, 0.05, "brass", seg=10)
        a.tube("PeepGlass", (0, -0.02, 5.95), (0, -0.04, 5.95), 0.03, 0.03, "black", seg=8)
        for z in (1.1, 4.4, 7.7):
            a.tube("Hinge", (-1.945, -0.075, z - 0.27), (-1.945, -0.075, z + 0.27), 0.05, 0.05, "steel_dk", seg=8)
            a.rbox("HingeLeaf", (-2.08, -0.07, z - 0.25), (-1.8, 0.02, z + 0.25), "steel_dk", bev=0.01)
        # rust creeping up the frame feet
        for s in (-1, 1):
            for tri in (((2.24, 0.0), (2.0, 0.0), (2.235, 0.62), (2.19, 0.55)), ((2.16, 0.0), (1.985, 0.0), (1.99, 0.34)),
                        ((2.2, 0.0), (2.06, 0.0), (2.11, 0.42))):
                hull(a, "Rust", [(s * x, y, z) for x, z in tri for y in (yf - 0.007, yf + 0.1)], "alw_rust")
        a.rec["notes"] = (
            "Painted steel back door in its frame, 4.5 x 9, closed (fixed: do not hinge). Fills the opening of "
            "AlleyBrickWallDoor7p5 / AlleyBlockWallDoor7p5. Kick plate, latch guard, lever, deadbolt, peephole. "
            "Dressed on the alley side (-Y), plain steel at the back.")


def barred_window(lib, name="BarredWindowA"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        FR = "alw_steel_frame"
        ext(a, "Sill", [(0, 0), (-0.52, 0), (-0.6, 0.05), (-0.6, 0.26), (-0.57, 0.3), (-0.2, 0.38), (0, 0.38)], -3, 3,
            "alw_stone")
        ext(a, "Lintel", [(0, 4.1), (-0.3, 4.1), (-0.34, 4.14), (-0.34, 4.46), (-0.3, 4.5), (0, 4.5)], -3, 3,
            "alw_stone")
        for s in (-1, 1):
            a.rbox("Jamb", (min(s * 2.85, s * 2.55), -0.28, 0.3), (max(s * 2.85, s * 2.55), 0, 4.15), FR, bev=0.03)
        a.rbox("Head", (-2.6, -0.28, 3.88), (2.6, 0, 4.15), FR, bev=0.03)
        a.rbox("Foot", (-2.6, -0.28, 0.3), (2.6, 0, 0.52), FR, bev=0.03)
        # two sashes side by side in depth: upper outside, lower behind it, dark glass
        for nm, z0, z1, y in (("Up", 2.15, 3.9, -0.2), ("Lo", 0.5, 2.3, -0.12)):
            for s in (-1, 1):
                a.rbox(nm + "Stile", (min(s * 2.57, s * 2.38), y, z0), (max(s * 2.57, s * 2.38), y + 0.12, z1),
                       "alw_steel_paint", bev=0.02)
            for za, zb in ((z0, z0 + 0.17), (z1 - 0.17, z1)):
                a.rbox(nm + "Rail", (-2.45, y, za), (2.45, y + 0.12, zb), "alw_steel_paint", bev=0.02)
            for x in (-0.82, 0.82):
                a.rbox(nm + "Muntin", (x - 0.045, y + 0.01, z0 + 0.1), (x + 0.045, y + 0.1, z1 - 0.1),
                       "alw_steel_paint", bev=0.015)
            box(a, nm + "Glass", (-2.42, y + 0.05, z0 + 0.1), (2.42, y + 0.09, z1 - 0.1), "alw_pane")
        # security grille: flat rails on stand-offs, square-set round bars through them
        yb = -0.47
        for z in (0.78, 2.22, 3.66):
            a.rbox("GrilleRail", (-2.78, yb - 0.035, z - 0.085), (2.78, yb + 0.035, z + 0.085), "blk_metal", bev=0.015)
            for s in (-1, 1):
                a.tube("Standoff", (s * 2.7, yb, z), (s * 2.7, -0.24, z), 0.055, 0.055, "blk_metal", seg=8)
                screw(a, "GrilleBolt", (s * 2.7, yb - 0.035, z), (0, -1, 0), sw="steel_dk", r=0.06)
        for k in range(9):
            x = -2.4 + 0.6 * k
            a.tube("Bar", (x, yb, 0.5), (x, yb, 3.95), 0.055, 0.055, "blk_metal", seg=8, cap_round=0.6)
        for x, w in ((-2.7, 0.16), (2.7, 0.2)):   # rust weeping from the lower stand-offs onto the frame
            hull(a, "Rust", [(x - w / 2, y, 0.8) for y in (-0.288, -0.2)] + [(x + w / 2, y, 0.8) for y in (-0.288, -0.2)]
                 + [(x + 0.02, y, 0.36) for y in (-0.288, -0.2)], "alw_rust")
        a.rec["notes"] = (
            "Barred back window 6 x 4.5, stands 0.6 off the wall (no opening needed): stone sill and lintel, steel "
            "double-hung sash with dark glass, black bar grille on stand-offs. Pivot = centre of the back face.")


# ------------------------------------------------------------------ ground
def blob(rng, cx, cy, rx, ry, n=26):
    """Smooth irregular puddle outline (three harmonics)."""
    h = [(k, rng.uniform(0.05, 0.17) / (k - 1), rng.random() * math.tau) for k in (2, 3, 5)]
    out = []
    for i in range(n):
        t = math.tau * i / n
        f = 0.85 + sum(m * math.sin(k * t + p) for k, m, p in h)
        out.append((cx + rx * f * math.cos(t), cy + ry * f * math.sin(t)))
    return out


def crack(rng, p, q, w=0.1, n=9):
    P, Q = Vector(p), Vector(q)
    d = (Q - P).normalized()
    m = Vector((-d.y, d.x))
    pts = [P.lerp(Q, i / n) + m * (0 if i in (0, n) else rng.uniform(-0.22, 0.22)) for i in range(n + 1)]
    side = [m * w * (0.15 if i in (0, n) else 0.5) for i in range(n + 1)]
    # counter-clockwise, or the triangulator does not see it as a face
    return [tuple(v - s) for v, s in zip(pts, side)] + [tuple(v + s) for v, s in reversed(list(zip(pts, side)))]


def ground(lib, name="AlleyGround15"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        rng = random.Random(41)
        g = 0.04                                         # half a joint
        ys = [-15 - g, -8, -0.9, 0.9, 8, 15 + g]
        xs = [-7.5, 0, 7.5]
        # stains, by panel (column, row): polygon, swatch; they stay inside one panel so tiles join cleanly
        marks = {
            (0, 0): [(blob(rng, -4.0, -11.4, 2.6, 1.3), "alw_slab_st1")],
            (1, 0): [(crack(rng, (1.2, -14.6), (5.6, -8.5)), "alw_slab_st2")],
            (0, 1): [(crack(rng, (-7.1, -6.6), (-3.2, -1.3)), "alw_slab_st2")],
            (1, 1): [(blob(rng, 4.0, -3.4, 2.7, 1.5), "alw_slab_st1"), (blob(rng, 4.4, -3.1, 1.3, 0.7), "alw_slab_st2")],
            (0, 3): [(blob(rng, -4.4, 3.0, 1.5, 1.7), "alw_slab_st1")],
            (1, 4): [(crack(rng, (7.0, 9.0), (2.4, 14.4)), "alw_slab_st2")],
        }
        bms = {}
        for i in range(2):
            for j in range(5):
                xa, xb, ya, yb = xs[i] + g, xs[i + 1] - g, ys[j] + g, ys[j + 1] - g
                base = "alw_gutter" if j == 2 else "alw_slab"
                rect = [(xa, ya), (xb, ya), (xb, yb), (xa, yb)]
                polys = [(rect, base)] + marks.get((i, j), [])
                verts, faces = [], []
                for poly, _sw in polys:
                    faces.append(list(range(len(verts), len(verts) + len(poly))))
                    verts += [Vector(p) for p in poly]
                V, _e, Fs, _ov, _oe, of = delaunay_2d_cdt(verts, [], faces, 0, 1e-5)
                for f, src in zip(Fs, of):
                    bm = bms.setdefault(polys[max(src)][1], bmesh.new())
                    oface(bm, [bm.verts.new((V[k].x, V[k].y, 1.0)) for k in f], (0, 0, 1))
                bm = bms.setdefault(base, bmesh.new())
                for k in range(4):
                    p, q = rect[k], rect[(k + 1) % 4]
                    oface(bm, [bm.verts.new(v) for v in ((*p, 0.95), (*q, 0.95), (*q, 1.0), (*p, 1.0))],
                          (q[1] - p[1], p[0] - q[0], 0))
        for sw, bm in bms.items():
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
            a._finish("CleanSlab" if sw == "alw_slab" else "Mark" + sw.replace("_", ""), bm, sw, recalc=False,
                      smooth=False)
        box(a, "Body", (-7.5, -15, 0), (7.5, 15, 0.955), "alw_slab_jt")
        a.rec["notes"] = (
            "Alley ground tile 15 (along the alley, X) x 30 x 1, top at 1.0 and flat: stained concrete panels, flush "
            "darker centre gutter 1.8 wide, joints 0.08 wide x 0.045 deep. Tiles join end to end along X (half a "
            "joint on each end); turn every other tile 180 so the stains don't repeat. CleanSlab = main surface.")


# ------------------------------------------------------------------ wall fixtures
def meter_bank(lib, name="ElectricMeterBankA"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        M, G = "alw_meter", "alw_galv"
        for z in (1.35, 3.3):                               # strut rails on the wall
            ext(a, "Strut", [(0, z), (-0.13, z), (-0.13, z + 0.07), (-0.05, z + 0.07), (-0.05, z + 0.13),
                             (-0.13, z + 0.13), (-0.13, z + 0.2), (0, z + 0.2)], -3.0, 3.0, G)
        # main disconnect: box, door, side lever, warning label
        a.rbox("Main", (-2.85, -0.6, 0.95), (-1.65, -0.1, 3.75), M, bev=0.04)
        a.rbox("MainDoor", (-2.77, -0.65, 1.05), (-1.73, -0.57, 3.65), M, bev=0.025)
        a.rbox("MainLabel", (-2.55, -0.66, 2.85), (-1.95, -0.64, 3.3), "line_y")
        a.rbox("MainLabel2", (-2.48, -0.666, 3.12), (-2.02, -0.65, 3.22), "black")
        a.rbox("Latch", (-1.9, -0.7, 2.0), (-1.78, -0.62, 2.35), "steel_dk", bev=0.02)
        a.tube("LeverHub", (-1.67, -0.35, 2.9), (-1.54, -0.35, 2.9), 0.12, 0.12, "steel_dk", seg=10)
        a.rbox("LeverArm", (-1.6, -0.42, 2.88), (-1.54, -0.28, 3.5), "alw_red", bev=0.02)
        # wire trough under the sockets, tapped from the main
        a.rbox("Trough", (-1.45, -0.46, 0.95), (2.9, -0.1, 1.45), M, bev=0.03)
        a.rbox("TroughCover", (-1.38, -0.49, 1.0), (2.83, -0.44, 1.4), M, bev=0.02)
        for x in (-1.2, 0.72, 2.65):
            screw(a, "TroughScrew", (x, -0.49, 1.2), (0, -1, 0))
        a.tube("Nipple", (-1.7, -0.3, 1.2), (-1.4, -0.3, 1.2), 0.11, 0.11, G, seg=10)
        # four sockets with glass-domed meters
        for k in range(4):
            x = -0.88 + 1.09 * k
            a.rbox("Socket", (x - 0.48, -0.5, 1.75), (x + 0.48, -0.1, 3.6), M, bev=0.04)
            a.tube("Drop", (x, -0.3, 1.42), (x, -0.3, 1.78), 0.09, 0.09, G, seg=8)
            c = (x, -0.5, 2.9)
            a.lathe("Ring", [(0, -0.02), (0.41, -0.02), (0.43, 0.02), (0.43, 0.1), (0.38, 0.14), (0, 0.14)], G, seg=20,
                    loc=c, rot=rot_to((0, -1, 0)))
            a.lathe("Works", [(0, 0.1), (0.31, 0.1), (0.31, 0.4), (0, 0.4)], "alw_dial", seg=16, loc=c,
                    rot=rot_to((0, -1, 0)))
            a.rbox("Register", (x - 0.2, -0.915, 2.98), (x + 0.2, -0.88, 3.1), "black")
            a.rbox("Disc", (x - 0.22, -0.912, 2.73), (x + 0.22, -0.88, 2.77), "steel_dk")
            a.lathe("Dome", [(0, 0.13), (0.36, 0.13), (0.36, 0.55), (0.33, 0.64), (0.25, 0.69), (0, 0.7)], "alw_dome",
                    seg=20, loc=c, rot=rot_to((0, -1, 0)))
            a.rbox("Tag", (x - 0.2, -0.512, 1.95), (x + 0.2, -0.49, 2.15), "alw_dial")
            a.rbox("Hasp", (x - 0.05, -0.55, 2.28), (x + 0.05, -0.48, 2.42), "alw_red" if k == 2 else "steel_dk", bev=0.015)
        # conduits: service entrance above the main, feeders up from the sockets, drop to the ground
        a.tube("Service", (-2.25, -0.32, 3.7), (-2.25, -0.32, 4.5), 0.17, 0.17, G, seg=12)
        a.lathe("ServiceHub", [(0, 0), (0.27, 0), (0.27, 0.1), (0.21, 0.2), (0, 0.2)], G, seg=12,
                loc=(-2.25, -0.32, 3.73))
        for k in range(4):
            x = -0.88 + 1.09 * k
            pipe(a, "Feeder", [(x, -0.28, 3.55), (x, -0.28, 4.0), (x, -0.12, 4.18), (x, -0.12, 4.5)], 0.085, G,
                 fillet=0.1, seg=8, arc=2)
        a.tube("Ground", (2.3, -0.3, 1.0), (2.3, -0.3, 0.0), 0.12, 0.12, G, seg=10)
        a.tube("GroundWire", (-2.45, -0.2, 1.0), (-2.45, -0.2, 0.0), 0.04, 0.04, "brass", seg=6)
        for x, r, y in ((2.3, 0.16, -0.3), (-2.45, 0.08, -0.2)):
            a.rbox("Strap", (x - r - 0.08, y - r, 0.42), (x + r + 0.08, 0, 0.54), G, bev=0.015)
        a.rec["notes"] = (
            "Electric meter bank 6 x 4.5: main disconnect with a red side lever, four glass-domed meters on sockets, "
            "wire trough, conduits running out of the top (4.5) and bottom (0). Pivot = centre of the back face.")


def gas_meter(lib, name="GasMeterA"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        P, M = "alw_gas", "alw_meter"
        y0 = 0.1
        # supply riser out of the ground, over the top, down into the meter
        pipe(a, "Riser", [(-0.92, y0, 0.0), (-0.92, y0, 3.6), (-0.12, y0, 3.6), (-0.12, y0, 2.6)], 0.11, P,
             fillet=0.22, seg=12, arc=4)
        a.lathe("Collar", [(0, 0), (0.2, 0), (0.2, 0.06), (0.14, 0.12), (0, 0.12)], "steel_dk", seg=12,
                loc=(-0.92, y0, 0))
        # shut-off valve with a square key
        a.lathe("Valve", [(0, 0.95), (0.16, 0.95), (0.16, 1.05), (0.19, 1.1), (0.19, 1.4), (0.16, 1.45), (0.16, 1.55),
                          (0, 1.55)], "brass", seg=8, loc=(-0.92, y0, 0))
        a.tube("ValveStem", (-0.92, y0, 1.25), (-0.92, y0 - 0.3, 1.25), 0.09, 0.08, "brass", seg=8)
        a.rbox("ValveKey", (-1.0, y0 - 0.36, 1.08), (-0.84, y0 - 0.28, 1.42), "steel_dk", bev=0.02)
        # regulator saucer on the riser, vent stub down
        for s in (-1, 1):
            a.lathe("Reg",
                    [(0, -0.01), (0.2, -0.01), (0.2, 0.06), (0.13, 0.12), (0.1, 0.24), (0, 0.24)], M, seg=16,
                    loc=(-0.92, y0 + s * 0.09, 2.5), rot=rot_to((0, s, 0)))
        a.lathe("RegBody", [(0, -0.1), (0.2, -0.1), (0.205, -0.04), (0.205, 0.04), (0.2, 0.1), (0, 0.1)], M,
                seg=16, loc=(-0.92, y0, 2.5), rot=rot_to((0, -1, 0)))
        for z in (3.25, 1.85):
            a.lathe("Union", [(0, 0), (0.16, 0), (0.17, 0.03), (0.17, 0.15), (0.16, 0.18), (0, 0.18)], P, seg=8,
                    loc=(-0.92, y0, z))
        # meter: two-lobed cast body with a flange belt, index box, swivel nuts
        a.rbox("BodyL", (-0.45, -0.38, 0.95), (1.12, 0.5, 2.0), M, bev=0.16, seg=3)
        a.rbox("Belt", (-0.48, -0.42, 1.72), (1.125, 0.54, 1.84), M, bev=0.03)
        a.rbox("BodyU", (-0.42, -0.35, 1.78), (1.09, 0.47, 2.5), M, bev=0.16, seg=3)
        for x in (-0.3, 0.1, 0.55, 0.95):
            screw(a, "BeltBolt", (x, -0.42, 1.78), (0, -1, 0), sw="steel_dk", r=0.045)
        a.rbox("Index", (0.02, -0.5, 1.95), (0.66, -0.3, 2.35), "alw_dial", bev=0.03)
        a.rbox("IndexFace", (0.1, -0.508, 2.06), (0.58, -0.49, 2.25), "black")
        for k in range(4):
            a.rbox("Digit", (0.135 + 0.112 * k, -0.514, 2.1), (0.2 + 0.112 * k, -0.5, 2.21), "alw_dial")
        a.rbox("Plate", (0.05, -0.392, 1.2), (0.62, -0.37, 1.45), "alw_galv", bev=0.008)
        for x in (-0.12, 0.8):
            a.lathe("Swivel", [(0, 2.4), (0.19, 2.4), (0.2, 2.44), (0.2, 2.64), (0.17, 2.72), (0, 2.72)], "steel_dk",
                    seg=8, loc=(x, y0, 0))
        # outlet: up, then back into the wall
        pipe(a, "Outlet", [(0.8, y0, 2.6), (0.8, y0, 3.2), (0.8, 0.98, 3.2)], 0.11, P, fillet=0.22, seg=12, arc=4)
        a.lathe("Escutcheon", [(0, 0), (0.22, 0), (0.2, 0.05), (0, 0.07)], "steel_dk", seg=14, loc=(0.8, 0.98, 3.2),
                rot=rot_to((0, -1, 0)))
        # wall bracket under the meter and pipe clip
        a.rbox("Shelf", (-0.3, -0.2, 0.87), (0.95, 0.98, 0.97), "alw_galv", bev=0.02)
        for x in (-0.2, 0.85):
            hull(a, "Gusset", [(x + dx, y, z) for dx in (-0.03, 0.03) for y, z in ((0.98, 0.25), (0.98, 0.9),
                                                                                 (-0.1, 0.9), (0.9, 0.25))], "alw_galv")
        a.rbox("Clip", (-1.12, y0 - 0.13, 2.93), (-0.72, 0.98, 3.05), "alw_galv", bev=0.015)
        # tamper tag wired to the pipe, top plug on the tee
        a.rbox("Tee", (-0.7, y0 - 0.15, 3.45), (-0.36, y0 + 0.15, 3.75), P, bev=0.04)
        a.rbox("Seal", (-0.98, y0 - 0.375, 1.0), (-0.86, y0 - 0.345, 1.12), "alw_red", bev=0.008)
        a.rec["notes"] = (
            "Gas meter in its pipe loop, stands on the ground against a wall (back = +Y): yellow riser with a shut-off "
            "valve and regulator, meter body on a wall bracket, outlet into the wall at 3.2.")


def dryer_vent(lib, name="DryerVentHoodA"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        G = "alw_galv"
        a.rbox("Flange", (-0.9, -0.06, 0.0), (0.9, 0.0, 1.5), G, bev=0.02)
        box(a, "Throat", (-0.6, -0.09, 0.2), (0.6, -0.04, 1.1), "black")
        # hood shell: sloped top with a hemmed lip, two cheeks
        ext(a, "Top", [(-0.03, 1.4), (-0.2, 1.4), (-0.6, 1.08), (-0.6, 0.9), (-0.55, 0.9), (-0.55, 1.05),
                       (-0.18, 1.34), (-0.03, 1.34)], -0.72, 0.72, G)
        for s in (-1, 1):
            hull(a, "Cheek", [(s * x, y, z) for x in (0.67, 0.725) for y, z in
                              ((-0.03, 1.38), (-0.19, 1.38), (-0.585, 1.07), (-0.585, 0.86), (-0.3, 0.12),
                               (-0.03, 0.12))], G)
        # three gravity louvres on pins, the middle one hanging a little open
        for z, ang in ((0.82, 24), (0.57, 38), (0.32, 24)):
            t = (z - 0.12) / 0.74
            y = -0.3 - 0.285 * t + 0.1
            a.rbox("Louvre", (-0.69, y - 0.02, z - 0.16), (0.69, y + 0.02, z + 0.14), "alw_meter", bev=0.012,
                   rot=(R(-ang), 0, 0))
            for s in (-1, 1):
                a.tube("Pin", (s * 0.66, y, z + 0.08), (s * 0.755, y, z + 0.08), 0.035, 0.035, "steel_dk", seg=8)
        # lint caught along the sill and on a louvre
        a.rbox("Sill", (-0.72, -0.31, 0.08), (0.72, -0.03, 0.14), G, bev=0.015)
        for x, w, h_ in ((-0.38, 0.3, 0.09), (0.1, 0.24, 0.06), (0.45, 0.17, 0.08)):
            hull(a, "Lint", [(x + w * math.cos(t) * k, -0.2 + 0.09 * math.sin(t) * k, z)
                             for k, z in ((1, 0.13), (0.55, 0.14 + h_)) for t in (0.3, 1.5, 2.6, 3.7, 5.2)], "alw_dial")
        for x in (-0.8, 0.8):
            for z in (0.12, 0.75, 1.38):
                screw(a, "Screw", (x, -0.06, z), (0, -1, 0), sw="steel_dk", r=0.045)
        a.rec["notes"] = ("Laundry dryer vent hood 1.8 x 1.5: galvanised flange and hood, three gravity louvres, lint. "
                          "Pivot = centre of the back face.")


def siamese(lib, name="StandpipeSiameseA"):
    with lib.asset(name, category=CAT, collision="Hull") as a:
        RD, yp = "alw_red", 0.2
        a.lathe("Flange", [(0, 0), (0.55, 0), (0.55, 0.1), (0.52, 0.13), (0.33, 0.15), (0.29, 0.28), (0, 0.28)], RD, seg=24,
                loc=(0, yp, 0))
        for k in range(6):
            t = math.tau * (k + 0.5) / 6
            a.lathe("FootBolt", [(0, 0), (0.055, 0), (0.055, 0.06), (0, 0.075)], "steel_dk", seg=6,
                    loc=(0.45 * math.cos(t), yp + 0.45 * math.sin(t), 0.12))
        a.tube("Post", (0, yp, 0.2), (0, yp, 2.65), 0.25, 0.25, RD, seg=20)
        a.lathe("Head", [(0, 2.42), (0.3, 2.42), (0.33, 2.46), (0.33, 2.56), (0.3, 2.6), (0.31, 2.7), (0.36, 2.85),
                         (0.36, 3.2), (0.31, 3.36), (0.24, 3.44), (0.24, 3.52), (0.17, 3.56), (0.17, 3.7), (0.14, 3.75),
                         (0, 3.75)], RD, seg=20, loc=(0, yp, 0))
        for s in (-1, 1):
            d = Vector((s * 0.55, -0.835, 0.0)).normalized()
            o = Vector((0, yp, 3.0))
            rot = rot_to(d)
            a.lathe("Arm", [(0, 0.05), (0.24, 0.05), (0.23, 0.53), (0.27, 0.58), (0.27, 0.68), (0, 0.68)], RD, seg=18, loc=o,
                    rot=rot)
            a.lathe("SwivelRing", [(0, 0.65), (0.3, 0.65), (0.315, 0.68), (0.315, 0.82), (0.3, 0.85), (0, 0.85)], "brass",
                    seg=18, loc=o, rot=rot)
            a.lathe("CapPlug", [(0, 0.83), (0.27, 0.83), (0.28, 0.87), (0.27, 0.95), (0.22, 0.99), (0.09, 1.0),
                                (0.08, 1.06), (0, 1.065)], RD, seg=18, loc=o, rot=rot)
            side = Vector((-d.y, d.x, 0))
            for k in range(3):                              # rocker lugs round the swivel
                t = math.tau * k / 3 + 0.5
                n = side * math.cos(t) + Vector((0, 0, 1)) * math.sin(t)
                p = o + d * 0.75
                a.tube("Lug", p + n * 0.28, p + n * 0.36, 0.05, 0.04, "brass", seg=6)
            # cap chain, sagging back to the post collar
            e = o + d * 0.92 + Vector((0, 0, -0.26))
            f = Vector((s * 0.2, yp - 0.24, 2.5))
            pipe(a, "Chain", [e, e.lerp(f, 0.35) + Vector((0, 0, -0.24)), e.lerp(f, 0.7) + Vector((0, 0, -0.22)), f],
                 0.022, "steel_dk", fillet=0.12, seg=5, arc=2)
        # brass name plate on the post
        a.rbox("Plate", (-0.17, yp - 0.275, 1.75), (0.17, yp - 0.2, 2.15), "brass", bev=0.015)
        for z in (1.84, 1.93, 2.02):
            a.rbox("PlateText", (-0.12, yp - 0.281, z), (0.12, yp - 0.27, z + 0.035), "black")
        a.rec["notes"] = ("Free-standing fire department siamese connection, 3.75 tall, red with brass swivels, two "
                          "capped inlets angled out to the front (-Y). Hull collision.")


def stoop(lib, name="ConcreteStoop3A"):
    with lib.asset(name, category=CAT, collision=PCD) as a:
        hx, C = 3.75, "alw_step"

        def step(lo, hi, chip):
            """Worn concrete block: rounded arrises, one broken front corner (plane cut)."""
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            lo, hi = Vector(lo), Vector(hi)
            for v in bm.verts:
                v.co = Vector((v.co.x * (hi.x - lo.x), v.co.y * (hi.y - lo.y), v.co.z * (hi.z - lo.z))) + (lo + hi) / 2
            for (sx, a1, b1, c1) in chip:
                p = Vector((sx * hx, lo.y, hi.z))
                pts = p - Vector((sx * a1, 0, 0)), p + Vector((0, b1, 0)), p - Vector((0, 0, c1))
                n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
                if n.dot(p - pts[0]) < 0:
                    n = -n
                r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=pts[0],
                                           plane_no=n, clear_outer=True)
                es = [g for g in r["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
                bmesh.ops.contextual_create(bm, geom=es)
            sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.3]
            bmesh.ops.bevel(bm, geom=sharp, offset=0.035, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES",
                            clamp_overlap=True)
            return a._finish("CleanSteps", bm, C, keep=True, sharp=12)
        steps = []
        for k in range(3):
            y0 = -2.625 + 1.75 * k
            steps.append(step((-hx, y0 + 0.012, max(0.0, 0.9 * k - 0.1)), (hx, 2.625, 0.9 * (k + 1) - 0.012),
                 [[(1, 0.62, 0.2, 0.2), (1, 0.26, 0.34, 0.42)], [(-1, 0.3, 0.55, 0.16), (-1, 0.5, 0.18, 0.3)],
                  [(1, 0.3, 0.16, 0.24), (1, 0.14, 0.4, 0.14)]][k]))
            # worn steel nosing let into the edge, short of the broken corners
            z = 0.9 * (k + 1)
            xa, xb = (-3.35, 3.0) if k != 1 else (-3.0, 3.35)
            ext(a, "Nosing", [(y0, z - 0.2), (y0 + 0.05, z - 0.2), (y0 + 0.3, z - 0.05), (y0 + 0.3, z - 0.012),
                              (y0 + 0.28, z), (y0 + 0.05, z), (y0, z - 0.04)], xa, xb, "steel_dk")
        join_parts(a, steps)
        a.rec["notes"] = ("Three worn concrete steps, 0.9 rise, 1.75 tread, 7.5 wide; top step (2.7) against the wall at "
                          "+Y, steel nosings, broken corners. CleanSteps = concrete (pressure washing).")


if __name__ == "__main__":
    lib = Library("gen_alley_wall")
    for L, tag in ((1.5, "1p5"), (3, "3"), (6, "6"), (12, "12"), (24, "24")):
        brick_wall(lib, f"AlleyBrickWall{tag}", L, 42)
    brick_wall(lib, "AlleyBrickWallDoor7p5", 7.5, 42, door=True)
    for L in (6, 12, 24):
        brick_wall(lib, f"AlleyBrickUpper{L}", L, 18, base=False)
    for L in (6, 12, 24):
        coping(lib, f"AlleyCoping{L}", L)
    for L, tag in ((1.5, "1p5"), (3, "3"), (6, "6"), (12, "12"), (24, "24")):
        block_wall(lib, f"AlleyBlockWall{tag}", L)
    block_wall(lib, "AlleyBlockWallDoor7p5", 7.5, door=True)
    steel_door(lib)
    barred_window(lib)
    ground(lib)
    meter_bank(lib)
    gas_meter(lib)
    dryer_vent(lib)
    siamese(lib)
    stoop(lib)
    lib.finish()
