"""Y3 landscape: mulch beds, bed edging, raised garden beds, stepping stones, gravel strips, turf slabs, path/patio slabs.

Sizes copy the old Suburban House (HouseYard.py): mulch beds ~28 x 9.5 x 0.35 with 0.5 x 0.5 stone edging, raised
beds 10 x 4.8 x 1.5 with 0.35 planks and soil to 1.25, stepping stones 7-gon r1.15 x 0.2, gravel strips 0.18 tall,
lawn 0.2, walkway/patio slabs 0.3, gate threshold 5 x 0.5 x 0.25. Front = -Y, 1 unit = 1 stud, everything on z = 0.

Brief: seen from above while scrubbing / raking leaves. Style A: slightly mounded organic fills, small bevels on every
hard edge, borders stacked a little above the fill so nothing z-fights. Slabs are 0.1-0.4 tall.
Ground fills use the textured slab swatches (mulch, soil, gravel, turf, concrete); edging, boards and stones are
SmoothPlastic.
"""

import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "stone_grey": ("A8A59E", 0.6, 0.0, "SmoothPlastic", 0),
    "edging_stone": ("A39A8E", 0.6, 0.0, "SmoothPlastic", 0),
    "board": ("8C6A47", 0.6, 0.0, "SmoothPlastic", 0),
    "board_dk": ("6E5236", 0.6, 0.0, "SmoothPlastic", 0),
})

from lib_common import Library  # noqa: E402


# ------------------------------------------------------------------ helpers
def mound_slab(a, role, cx, cy, hx, hy, h, mound, swatch, z0=0.0, edge=0.08, nx=10, ny=6, noise=0.02, seed=1):
    """Closed slab, bottom at z0, rim at z0 + h, top domed up by `mound` in the middle (+ a little noise)."""
    rng = random.Random(seed)
    def axis(half, n):
        inner = [-half + edge + (2 * (half - edge)) * i / n for i in range(n + 1)]
        return [-half] + inner + [half]
    xs, ys = axis(hx, nx), axis(hy, ny)
    bm = bmesh.new()
    grid = []
    for i, x in enumerate(xs):
        row = []
        for j, y in enumerate(ys):
            outer = i in (0, len(xs) - 1) or j in (0, len(ys) - 1)
            if outer:
                z = z0 + h - edge
            else:
                u = (x) / (hx - edge)
                v = (y) / (hy - edge)
                dome = max(0.0, 1 - u * u) ** 0.8 * max(0.0, 1 - v * v) ** 0.8
                edge_ring = i in (1, len(xs) - 2) or j in (1, len(ys) - 2)
                z = z0 + h + mound * dome + (0 if edge_ring else rng.uniform(-noise, noise))
            row.append(bm.verts.new((cx + x, cy + y, z)))
        grid.append(row)
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    # skirt + bottom: walk the outer ring
    ring = ([(i, 0) for i in range(len(xs))] + [(len(xs) - 1, j) for j in range(1, len(ys))]
            + [(i, len(ys) - 1) for i in range(len(xs) - 2, -1, -1)] + [(0, j) for j in range(len(ys) - 2, 0, -1)])
    top = [grid[i][j] for i, j in ring]
    bot = [bm.verts.new((v.co.x, v.co.y, z0)) for v in top]
    n = len(top)
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((top[k], top[k2], bot[k2], bot[k]))
    bm.faces.new(bot)
    return a._finish(role, bm, swatch)


def stone(a, role, cx, cy, r, h, seed, swatch="stone_grey", n=9, ex=1.0, z0=0.0, spin=None):
    """Irregular flat stone: wobbly polygon, chamfered top edge, slightly domed top."""
    rng = random.Random(seed)
    sp = rng.uniform(0, 6.28) if spin is None else spin
    rad = [r * rng.uniform(0.82, 1.0) for _ in range(n)]
    bm = bmesh.new()
    def ring(k, z):
        out = []
        for i in range(n):
            t = sp + math.tau * i / n
            out.append(bm.verts.new((cx + math.cos(t) * rad[i] * k * ex, cy + math.sin(t) * rad[i] * k, z)))
        return out
    r0, r1, r2 = ring(0.98, z0), ring(1.0, z0 + h - 0.07), ring(0.88, z0 + h - 0.015)
    for A, B in ((r0, r1), (r1, r2)):
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((A[i], A[i2], B[i2], B[i]))
    c = bm.verts.new((cx, cy, z0 + h + 0.015))
    for i in range(n):
        bm.faces.new((r2[i], r2[(i + 1) % n], c))
    bm.faces.new(list(reversed(r0)))
    return a._finish(role, bm, swatch)


def ell(a, role, loc, sc, swatch, rotz=0.0, tilt=0.0, u=6, v=4, collide=False):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    M = Matrix.Translation(loc) @ Matrix.Rotation(rotz, 4, "Z") @ Matrix.Rotation(tilt, 4, "Y") @ \
        Matrix.Diagonal((sc[0], sc[1], sc[2], 1))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return a._finish(role, bm, swatch, collide=collide)


def seedling(a, x, y, z, s, rng, n):
    a.tube(f"Seedling{n}Stem", (x, y, z - 0.05), (x, y, z + 0.28 * s), 0.035 * s, 0.025 * s, "leaf_dk", seg=6)
    a.rec["no_collide"].append(a.parts[-1])
    for k in range(4):
        ang = k * math.pi / 2 + rng.uniform(0, 1)
        ob = ell(a, f"Seedling{n}Leaf{k}", (x + math.cos(ang) * 0.17 * s, y + math.sin(ang) * 0.17 * s, z + 0.3 * s),
                 (0.2 * s, 0.09 * s, 0.035 * s), "leaf_lt" if k % 2 else "leaf", rotz=ang, tilt=-0.35)


def edge_ring(a, role, x0, y0, x1, y1, w, z0, z1, swatch, bev=0.08):
    """Rectangular frame of four bevelled bars; corners overlap so the frame is one piece."""
    a.rbox(role + "N", (x0, y1 - w, z0), (x1, y1, z1), swatch, bev=bev, seg=2)
    a.rbox(role + "S", (x0, y0, z0), (x1, y0 + w, z1), swatch, bev=bev, seg=2)
    a.rbox(role + "W", (x0, y0 + w - 0.04, z0), (x0 + w, y1 - w + 0.04, z1), swatch, bev=bev, seg=2)
    a.rbox(role + "E", (x1 - w, y0 + w - 0.04, z0), (x1, y1 - w + 0.04, z1), swatch, bev=bev, seg=2)


def new_asset(lib, name, **kw):
    a = lib.asset(name, "Landscape", **kw)
    a.rec["no_collide"] = []
    return a


def finish_nc(a):
    for ob in a.rec["no_collide"]:
        ob["collide"] = False
    for ob in a.parts:
        if "Seedling" in ob.name:
            ob["collide"] = False


# ------------------------------------------------------------------ mulch beds
def mulch_bed(lib, name, w, d):
    with new_asset(lib, name) as a:
        mound_slab(a, "Mulch", 0, 0, w / 2, d / 2, 0.22, 0.12, "mulch", edge=0.1, nx=max(6, int(w * 0.9)),
                   ny=max(4, int(d * 0.9)), noise=0.025, seed=int(w * 7 + d))
        a.rec["notes"] = (f"Mulch bed {w} x {d}, rim 0.22, mounded to ~0.34 (old house mulch top 0.35). Bare mulch "
                          f"(no edging): pair with EdgingRun / EdgingScallop pieces around it, or plant shrubs in it.")
        finish_nc(a)


# ------------------------------------------------------------------ edging
def curb_unit(lib, name="EdgingCurbA", L=2.0):
    with new_asset(lib, name) as a:
        a.rbox("Block", (-L / 2, -0.25, 0), (L / 2, 0.25, 0.55), "edging_stone", bev=0.13, seg=3)
        a.rec["notes"] = "Single curb-style edging block 2 x 0.5 x 0.55 (old edging 0.5 x 0.5). Chain along a bed edge."


def edging_run(lib, name, length):
    with new_asset(lib, name) as a:
        n = max(1, round(length / 2.0))
        bl = length / n
        for i in range(n):
            x0 = -length / 2 + i * bl - (0.03 if i else 0)
            x1 = -length / 2 + (i + 1) * bl + (0.03 if i < n - 1 else 0)
            a.rbox(f"Block{i}", (x0, -0.25, 0), (x1, 0.25, 0.55), "edging_stone", bev=0.12, seg=2)
        a.rec["notes"] = (f"Straight edging run {length} long x 0.5 x 0.55, built of {n} curb blocks with small joints. "
                          f"Rotate 90 deg for the short ends; lay with the bed side against its inner face.")


def edging_scallop(lib, name="EdgingScallopA", n=4, pitch=1.0):
    with new_asset(lib, name) as a:
        L = n * pitch
        a.rbox("Base", (-L / 2, -0.17, 0), (L / 2, 0.17, 0.22), "edging_stone", bev=0.06, seg=2)
        for i in range(n):
            x = -L / 2 + pitch * (i + 0.5)
            a.rbox(f"Scallop{i}", (x - pitch * 0.46, -0.3, 0), (x + pitch * 0.46, 0.3, 0.55), "edging_stone",
                   bev=0.26, seg=3)
        a.rec["notes"] = f"Scalloped edging, {n} rounded humps, {L} long x 0.6 x 0.55. Chain along a bed edge."


# ------------------------------------------------------------------ raised bed
def raised_bed(lib, name, w, d, plants):
    with new_asset(lib, name) as a:
        H, t, Hp = 1.45, 0.35, 1.62
        courses = [(0.0, 0.74), (0.72, H)]
        for ci, (z0, z1) in enumerate(courses):
            sw = "board" if ci == 0 else "board_dk"
            a.rbox(f"BoardF{ci}", (-w / 2, -d / 2, z0), (w / 2, -d / 2 + t, z1), sw, bev=0.04, seg=1)
            a.rbox(f"BoardB{ci}", (-w / 2, d / 2 - t, z0), (w / 2, d / 2, z1), sw, bev=0.04, seg=1)
            a.rbox(f"BoardL{ci}", (-w / 2, -d / 2 + t - 0.03, z0), (-w / 2 + t, d / 2 - t + 0.03, z1), sw, bev=0.04, seg=1)
            a.rbox(f"BoardR{ci}", (w / 2 - t, -d / 2 + t - 0.03, z0), (w / 2, d / 2 - t + 0.03, z1), sw, bev=0.04, seg=1)
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = sx * (w / 2 - 0.26), sy * (d / 2 - 0.26)
                a.rbox("Post", (cx - 0.26, cy - 0.26, 0), (cx + 0.26, cy + 0.26, Hp), "board_dk", bev=0.05, seg=1)
        # soil: bottom well inside the boards, top at 1.25
        mound_slab(a, "Soil", 0, 0, w / 2 - t + 0.04, d / 2 - t + 0.04, 0.98, 0.08, "soil", z0=0.3, edge=0.06,
                   nx=max(5, int(w)), ny=max(4, int(d)), noise=0.02, seed=int(w * 3 + d))
        if plants:
            rng = random.Random(5)
            k = 0
            xs = [-w / 2 + 1.3 + i * (w - 2.6) / 3 for i in range(4)]
            for row in (-d * 0.17, d * 0.17):
                for x in xs:
                    seedling(a, x + rng.uniform(-0.15, 0.15), row, 1.28 + 0.04, 1.0 + rng.uniform(-0.15, 0.2), rng, k)
                    k += 1
        a.rec["notes"] = (f"Raised garden bed {w} x {d} x 1.62 (posts), boards 0.35 thick, soil top ~1.3 "
                          f"(old: 1.5 boards, soil 1.25). {'With 8 small seedlings (non-colliding). ' if plants else 'Soil only. '}"
                          f"Sits on z = 0.")
        finish_nc(a)


# ------------------------------------------------------------------ stepping stones
def step_stone(lib, name, r, ex, seed):
    with new_asset(lib, name) as a:
        stone(a, "Stone", 0, 0, r, 0.2, seed, ex=ex)
        a.rec["notes"] = f"Single stepping stone ~{2*r*ex:.1f} x {2*r:.1f} x 0.2, irregular outline. Rotate freely; sink 0.05 into soil."


def step_path(lib, name="SteppingPathA", n=6, pitch=3.2):
    with new_asset(lib, name) as a:
        rng = random.Random(31)
        for i in range(n):
            y = (i - (n - 1) / 2) * pitch
            x = (0.45 if i % 2 else -0.45) + rng.uniform(-0.2, 0.2)
            stone(a, f"Stone{i}", x, y, 1.15 + rng.uniform(-0.1, 0.1), 0.2, 40 + i, n=8)
        a.rec["notes"] = (f"{n} staggered stepping stones along Y, pitch {pitch}, matching the old side-yard path. "
                          f"The stones are separate on purpose (gaps between them).")


# ------------------------------------------------------------------ gravel
def gravel_strip(lib, name, w, d):
    with new_asset(lib, name) as a:
        bw = 0.3
        edge_ring(a, "Border", -w / 2, -d / 2, w / 2, d / 2, bw, 0, 0.34, "edging_stone", bev=0.07)
        mound_slab(a, "Gravel", 0, 0, w / 2 - bw + 0.06, d / 2 - bw + 0.06, 0.15, 0.04, "gravel", edge=0.04,
                   nx=max(6, int(w)), ny=max(3, int(d)), noise=0.03, seed=int(w + d * 3))
        a.rec["notes"] = (f"Gravel strip {w} x {d}, fill top ~0.2 (old 0.18) inside a 0.3 wide border at 0.34. "
                          f"Border runs up the fill so the two never share a surface.")


# ------------------------------------------------------------------ slabs
def turf_slab(lib, name, w, d):
    with new_asset(lib, name) as a:
        a.rbox("Turf", (-w / 2, -d / 2, 0), (w / 2, d / 2, 0.2), "turf", bev=0.06, seg=2)
        a.rec["notes"] = f"Lawn patch / turf slab {w} x {d} x 0.2 (old lawns 0.2). Tile edge to edge; overlap 0.05 to hide seams."


def path_slab(lib, name="PathSlabA", panels=3, pw=4.0, pd=4.0):
    with new_asset(lib, name) as a:
        L = panels * pw
        a.rbox("Base", (-L / 2, -pd / 2 + 0.03, 0), (L / 2, pd / 2 - 0.03, 0.2), "concrete_dk", bev=0.04, seg=1)
        for i in range(panels):
            x0 = -L / 2 + i * pw + 0.06
            a.rbox(f"Panel{i}", (x0, -pd / 2, 0.1), (x0 + pw - 0.12, pd / 2, 0.3), "concrete", bev=0.05, seg=2)
        a.rec["notes"] = (f"Concrete walkway {L} x {pd} x 0.3 in {panels} panels with expansion joints (dark base shows "
                          f"through the 0.12 joints). Old walkway top 0.3.")


def patio_slab(lib, name="PatioSlabA", cols=4, rows=4, pw=2.5, pd=2.0):
    with new_asset(lib, name) as a:
        w, d = cols * pw + 0.6, rows * pd + 0.6
        a.rbox("Base", (-w / 2, -d / 2, 0), (w / 2, d / 2, 0.22), "concrete_dk", bev=0.05, seg=1)
        # soldier border course, then staggered pavers inside
        a.rbox("Border", (-w / 2, -d / 2, 0.1), (w / 2, d / 2, 0.28), "concrete_dk", bev=0.05, seg=2)
        for j in range(rows):
            off = 0.0 if j % 2 == 0 else pw / 2
            y0 = -d / 2 + 0.3 + j * pd
            for i in range(cols + 1):
                x0 = -w / 2 + 0.3 + i * pw - off
                x1 = x0 + pw
                lo, hi = max(x0, -w / 2 + 0.3), min(x1, w / 2 - 0.3)
                if hi - lo < 0.3:
                    continue
                a.rbox(f"Paver{j}_{i}", (lo + 0.03, y0 + 0.03, 0.2), (hi - 0.03, y0 + pd - 0.03, 0.3), "concrete",
                       bev=0.04, seg=1)
        a.rec["notes"] = (f"Patio slab {w:.1f} x {d:.1f} x 0.3: dark soldier border with {cols} x {rows} staggered "
                          f"2.5 x 2 pavers (old patio 50 x 18, pavers 2.5 x 2 at 0.3). Tile several for a full patio.")


def threshold_stone(lib, name="ThresholdStoneA"):
    with new_asset(lib, name) as a:
        a.rbox("Stone", (-2.5, -0.25, 0), (2.5, 0.25, 0.25), "concrete", bev=0.05, seg=2)
        a.rec["notes"] = "Gate threshold stone 5 x 0.5 x 0.25 (old Fence_GateStone), sits under the side gate."


if __name__ == "__main__":
    lib = Library("gen_landscape")
    mulch_bed(lib, "MulchBedS", 6, 3)
    mulch_bed(lib, "MulchBedM", 10, 5)
    mulch_bed(lib, "MulchBedL", 16, 6)
    curb_unit(lib)
    edging_run(lib, "EdgingRunA", 8)
    edging_run(lib, "EdgingRunB", 16)
    edging_scallop(lib)
    raised_bed(lib, "RaisedBedA", 10, 4.8, True)
    raised_bed(lib, "RaisedBedB", 4.8, 4.8, False)
    step_stone(lib, "StepStoneA", 1.15, 1.0, 11)
    step_stone(lib, "StepStoneB", 0.9, 1.3, 12)
    step_stone(lib, "StepStoneC", 1.3, 0.85, 13)
    step_path(lib)
    gravel_strip(lib, "GravelStripA", 10, 3)
    gravel_strip(lib, "GravelStripB", 5, 5)
    turf_slab(lib, "TurfSlabA", 10, 10)
    turf_slab(lib, "TurfSlabB", 20, 10)
    path_slab(lib)
    patio_slab(lib)
    threshold_stone(lib)
    lib.finish()
