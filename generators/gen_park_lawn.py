"""Park touch-ups for Linden Park (map audit 2026-12-24): one seamless lawn sheet, a clean granite rim for the
fountain plaza, and a stone-edged planting bed.

- ParkLawnSheet: the whole 270 x 210 lawn as ONE thin sheet with the pond hole cut out. Roblox maps the Grass texture
  per part, so a lawn of tiles always shows its joints; the tiles stay underneath, invisible, for collision and leaves.
- ParkPlazaRim26: replaces the rim of ParkPlazaRound26 (its bent stones lose faces in Studio, leaving pale slivers).
- ParkPlantBed15x7: rounded bed, granite edging stones around domed mulch. Replaces the bare square MulchBedM.
Orientation and heights as in kit_park.py (Blender +X = world -X, +Y = world +Z).
"""

import math
import os
import random
import sys

import bmesh

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_park as kp  # noqa: E402
from lib_common import Library  # noqa: E402

CAT = "Landscape"


def pond_hole():
    """The lawn edge of ParkPondNatural (rings[0] in kit_park.pond), in the pond tile's own coordinates."""
    shore, _per = kp.pond_outline(2.0)
    n = len(shore)
    nrm = kp.outward_normals(shore, 2)
    rng = random.Random(1234)
    ph = [rng.uniform(0, 6.28) for _ in range(3)]
    out = []
    for i, (p, q) in enumerate(zip(shore, nrm)):
        ko = 1.1 + 0.25 * math.sin(math.tau * i / n * 5 + ph[2]) + 0.12 * math.sin(math.tau * i / n * 11 + ph[0])
        out.append((p[0] + q[0] * 1.5 * ko, p[1] + q[1] * 1.5 * ko))
    return out


def lawn_sheet(lib):
    hx, hy = 135.0, 105.0
    # pond tile centre = plan (45, 122.5) ft, lawn centre = plan (90, 70) ft
    dx, dy = kp.PLAN_X * (45 - 90) * kp.FT, (122.5 - 70) * kp.FT
    hole = [(x + dx, y + dy) for x, y in pond_hole()]
    with lib.asset("ParkLawnSheet", CAT, "Box",
                   notes="The whole park lawn, 270 x 210 x 0.05, one mesh with the pond hole (no texture seams). Pivot "
                         "at plan (90, 70) ft, y = 0.052: top 0.102, a hair over the (invisible) turf tiles. Visual "
                         "only: no collision, no queries. RenderFidelity Precise.") as a:
        bm = bmesh.new()
        es = []
        for loop in ([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], hole):
            vs = [bm.verts.new((x, y, 0)) for x, y in loop]
            es += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
        bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=es)
        ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
        bmesh.ops.translate(bm, vec=(0, 0, 0.05), verts=[g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)])
        a._finish("Sheet", bm, "turf", collide=False)


def stone_run(a, role, pts, nrms, w, h, swatch, bev):
    prof = kp.slab_profile(w, h, bev, seg=2)
    kp.profile_sweep(a, role, prof, list(zip(pts, nrms)), swatch)


def plaza_rim(lib):
    r, w, n, seg = 18.95, 1.1, 24, 4
    with lib.asset("ParkPlazaRim26", CAT, "Hull",
                   notes="Granite rim for ParkPlazaRound26: 24 bent stones, r 18.4..19.5, top 0.3 (chamfered). Same "
                         "pivot as the plaza (centre, y = 0); remove the plaza's own _pkg_granite part.") as a:
        gap = 0.03 / r
        for i in range(n):
            t0, t1 = math.tau * i / n + gap, math.tau * (i + 1) / n - gap
            ts = [t0 + (t1 - t0) * k / seg for k in range(seg + 1)]
            nr = [(math.cos(t), math.sin(t)) for t in ts]
            stone_run(a, f"Stone{i}", [(x * r, y * r) for x, y in nr], nr, w, 0.3, "pkg_granite", 0.05)


def rounded_rect(hx, hy, rad, step=0.35):
    """CCW outline points and outward normals of a rounded rectangle."""
    pts, nrm = [], []
    for cx, cy, a0 in ((hx - rad, -hy + rad, -90), (hx - rad, hy - rad, 0), (-hx + rad, hy - rad, 90),
                       (-hx + rad, -hy + rad, 180)):
        for k in range(9):
            t = math.radians(a0 + 90 * k / 8)
            pts.append((cx + rad * math.cos(t), cy + rad * math.sin(t)))
            nrm.append((math.cos(t), math.sin(t)))
    out_p, out_n = [], []
    for i in range(len(pts)):       # subdivide the long straights
        p, q = pts[i], pts[(i + 1) % len(pts)]
        m = max(1, round(math.dist(p, q) / step)) if math.dist(p, q) > 1 else 1
        for k in range(m):
            f = k / m
            out_p.append((p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f))
            out_n.append(nrm[i])
    return out_p, out_n


def plant_bed(lib, name="ParkPlantBed15x7", W=15.0, D=7.5):
    ew = 0.6
    with lib.asset(name, CAT, "Hull",
                   notes=f"Planting bed {W:g} x {D:g}, rounded corners: granite edging stones 0.34 high round mulch that "
                         f"mounds from 0.2 at the stones to ~0.5 in the middle. Pivot bottom centre at lawn level; stand "
                         f"plants on the mulch, not on the lawn.") as a:
        pts, nrm = rounded_rect(W / 2 - ew / 2, D / 2 - ew / 2, 1.9)
        n = len(pts)
        cum = [0.0]
        for i in range(n):
            cum.append(cum[-1] + math.dist(pts[i], pts[(i + 1) % n]))
        per = cum[-1]

        def at(s):
            s %= per
            i = next(k for k in range(n) if cum[k + 1] > s)
            f = (s - cum[i]) / (cum[i + 1] - cum[i])
            p, q, m0, m1 = pts[i], pts[(i + 1) % n], nrm[i], nrm[(i + 1) % n]
            nx, ny = m0[0] + (m1[0] - m0[0]) * f, m0[1] + (m1[1] - m0[1]) * f
            L = math.hypot(nx, ny)
            return (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f), (nx / L, ny / L)

        count = round(per / 1.7)
        rng = random.Random(7)
        for k in range(count):
            s0, s1 = per * k / count + 0.03, per * (k + 1) / count - 0.03
            fr = [at(s0 + (s1 - s0) * j / 4) for j in range(5)]
            stone_run(a, f"Stone{k}", [f[0] for f in fr], [f[1] for f in fr], ew + rng.uniform(-0.03, 0.03),
                      0.34 + rng.uniform(-0.025, 0.025), "pkg_granite", 0.09)
        # mulch: rings of the same outline shrunk to the middle
        bm = bmesh.new()
        rim, _ = rounded_rect(W / 2 - 0.3, D / 2 - 0.3, 1.7, step=0.8)
        m = len(rim)
        rings = []
        for f in (1.0, 0.9, 0.76, 0.6, 0.42, 0.22):
            z = 0.2 + 0.3 * (1 - f * f)
            # low lumps from a smooth field (random heights per point turned into rays toward the middle)
            rings.append([bm.verts.new((x * f, y * f, z + (0 if f == 1.0 else 0.03 * math.sin(x * f * 1.9 + 0.6)
                                                           * math.sin(y * f * 2.3 + 1.1)))) for x, y in rim])
        mid = bm.verts.new((0, 0, 0.515))
        base = [bm.verts.new((x, y, 0)) for x, y in rim]
        for r0, r1 in zip([base] + rings, rings):
            for i in range(m):
                j = (i + 1) % m
                bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
        for i in range(m):
            bm.faces.new((rings[-1][i], rings[-1][(i + 1) % m], mid))
        bm.faces.new(base[::-1])
        a._finish("Mulch", bm, "mulch")


if __name__ == "__main__":
    lib = Library("gen_park_lawn")
    lawn_sheet(lib)
    plaza_rim(lib)
    plant_bed(lib)
    lib.finish()
