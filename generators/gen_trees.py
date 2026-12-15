"""Y1 trees (ASSET_LIB.md 4.4). Style: [[REF - Bushy Leaf Tree]] - slim curved trunk that forks into limbs,
bushy crown of individual leaves in clumps, 2-3 greens.

Brief
- Yard trees, seen from the street, the yard and from under the crown (players rake their leaves).
- Sizes match the Suburban House trees: TreeShadeA ~24 tall / ~20 crown, TreeBackyardA ~18 / ~13,
  TreeOrnamentalA ~12 / ~9.
- Silhouette: a Y - one trunk with a slight S-curve and a flared base, forking into 2-3 limbs, under a lumpy,
  broken dome of leaf clumps with sky showing through.
- Parts: Bark (trunk, limbs, branches, twigs: one smooth tapered mesh, each branch starting inside its parent),
  leaves (double-sided leaf cards around the twig tips, merged per green: leaf_lt / leaf / leaf_dk; no collision).
- Budget: <= 5000 tris (leaves 4 tris each).
"""

import math
import os
import random
import sys

import bmesh
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library  # noqa: E402

UP = Vector((0, 0, 1))


def rand_unit(rng):
    while True:
        v = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        if 0.05 < v.length <= 1:
            return v.normalized()


def perp(v):
    a = Vector((1, 0, 0)) if abs(v.x) < 0.9 else Vector((0, 1, 0))
    return v.cross(a).normalized()


def add_tube(bm, pts, radii, seg, base_cap_drop=0.3, shape=None):
    """Tapered tube along pts (parallel-transport frames), capped at both ends.
    shape(i, angle) -> radius multiplier per vertex (root lobes, bark ridges)."""
    n = len(pts)
    tans = []
    for i in range(n):
        t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        tans.append(t.normalized())
    normal = perp(tans[0])
    rings = []
    for i in range(n):
        if i:
            normal = tans[i - 1].rotation_difference(tans[i]) @ normal
            normal = (normal - tans[i] * normal.dot(tans[i])).normalized()
        bino = tans[i].cross(normal)
        rings.append([bm.verts.new(pts[i] + (normal * math.cos(a) + bino * math.sin(a)) * radii[i]
                                   * (shape(i, a) if shape else 1.0))
                      for a in (math.tau * k / seg for k in range(seg))])
    for i in range(n - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    c0 = bm.verts.new(pts[0] - tans[0] * radii[0] * base_cap_drop)
    c1 = bm.verts.new(pts[-1] + tans[-1] * radii[-1] * 0.9)
    for k in range(seg):
        k2 = (k + 1) % seg
        bm.faces.new((rings[0][k2], rings[0][k], c0))
        bm.faces.new((rings[-1][k], rings[-1][k2], c1))


def path(start, d, length, n, rng, wiggle, upbias):
    pts = [start.copy()]
    for _ in range(n):
        d = (d + rand_unit(rng) * wiggle + UP * upbias).normalized()
        pts.append(pts[-1] + d * (length / n))
    return pts


def tilt(d, ang, rng, az=None):
    """Direction d turned by ang radians toward a random (or given) side."""
    side = perp(d)
    side = Quaternion(d, rng.uniform(0, math.tau) if az is None else az) @ side
    return (d * math.cos(ang) + side * math.sin(ang)).normalized()


def aim_path(start, end, n, rng, bow):
    """Points from start to end with a gentle random bow (branches that reach a target)."""
    d = end - start
    side = perp(d.normalized())
    side = Quaternion(d.normalized(), rng.uniform(0, math.tau)) @ side
    up_bow = UP * d.length * 0.06
    return [start + d * (i / n) + (side * bow * d.length + up_bow) * math.sin(math.pi * i / n) for i in range(n + 1)]


def build_tree(lib, name, H, fork, trunk_r, seed, limbs=2, limb_tilt=40, branches=4, twigs=3, per_cluster=22,
               leaf_len=0.08):
    """Branch-first tree like the reference: a slim S-curved trunk forks into a long bare Y; each limb splits into
    branches that fan up and out, each branch splits into twigs, and every branch/twig tip carries a cluster of
    large leaves. The crown shape comes from the branching (wide, loose top narrowing into the V), not a sphere."""
    rng = random.Random(seed)
    tubes = []      # (pts, radii, seg, shape)
    clusters = []   # (point, direction)

    # trunk: gentle S-curve, mild flare, flat on z = 0
    tl = 1.0 * fork          # built in unit height, scaled to H at the end
    lean = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * 0.05
    ts = [0.0, 0.02, 0.05, 0.1, 0.18, 0.3, 0.45, 0.6, 0.75, 0.88, 1.0]
    tpts = [Vector((math.sin(t * math.pi * 1.3) * tl * 0.05 + lean.x * tl * t, lean.y * tl * t, tl * t)) for t in ts]
    tradii = [trunk_r * (1 - 0.28 * t) for t in ts]
    ridge_ph = rng.uniform(0, math.tau)
    lobe_a0 = rng.uniform(0, math.tau)

    def trunk_shape(i, a, pts=tpts):
        z = pts[i].z
        flare = 1 + 0.38 * math.exp(-z / (trunk_r * 1.2))
        lobes = 0.12 * math.cos(4 * (a - lobe_a0)) ** 2 * math.exp(-z / (trunk_r * 0.9))
        return flare + lobes + 0.03 * math.sin(9 * a + ridge_ph + z * 0.7)

    tubes.append((tpts, tradii, 14, trunk_shape))
    top, top_r = tpts[-1], tradii[-1]

    def grow(start, d, length, r0, r1, n, wiggle, upbias, seg):
        pts = path(start, d, length / H, n, rng, wiggle, upbias)
        radii = [r0 + (r1 - r0) * i / n for i in range(n + 1)]
        tubes.append((pts, radii, seg, None))
        return pts, radii

    def branch_out(lpts, lr, count, j0, az0, out_bias, blen0):
        """count branches spread all around the parent from index j0 up, each with twigs; tips carry leaves."""
        n = len(lpts) - 1
        for bi in range(count):
            j = j0 + round(bi * (n - j0) / max(1, count - 1))
            out = Vector((lpts[j].x - top.x, lpts[j].y - top.y, 0))
            out = out.normalized() if out.length > 1e-4 else Vector((math.cos(az0), math.sin(az0), 0))
            spread = tilt((lpts[j] - lpts[j - 1]).normalized(), math.radians(rng.uniform(30, 55)), rng,
                          az=az0 + bi * 2.4 + rng.uniform(-0.4, 0.4))
            side = Vector((-math.sin(phi), math.cos(phi), 0)) * (1 if bi % 2 else -1)
            bd = (spread + out * out_bias + side * 1.0 + UP * 0.2).normalized()
            blen = blen0 * rng.uniform(0.8, 1.1) * (0.8 + 0.4 * j / n)
            bpts, br = grow(lpts[j], bd, blen, lr[j] * 0.6, 0.07, 3, 0.12, 0.03, 5)
            clusters.append((bpts[-1].copy(), (bpts[-1] - bpts[-2]).normalized()))
            for ti in range(twigs):
                k = 1 + ti % 2
                td = tilt((bpts[k] - bpts[k - 1]).normalized(), math.radians(rng.uniform(35, 60)), rng)
                td = (td + UP * 0.15).normalized()
                twp, _ = grow(bpts[k], td, H * rng.uniform(0.07, 0.11), br[k] * 0.6, 0.04, 2, 0.1, 0.0, 3)
                clusters.append((twp[-1].copy(), (twp[-1] - twp[-2]).normalized()))

    # limbs: a Y in a random plane, each leaning out by limb_tilt degrees, rising from just inside the trunk top
    phi = rng.uniform(0, math.tau)
    fork_pt = tpts[-2] + (tpts[-1] - tpts[-2]) * 0.4
    for li in range(limbs):
        az = phi + li * math.tau / limbs + rng.uniform(-0.2, 0.2)
        ld = tilt(UP, math.radians(limb_tilt + rng.uniform(-4, 4)), rng, az=az)
        lpts, lr = grow(fork_pt, ld, H * 0.3, top_r * 0.74, top_r * 0.38, 6, 0.05, 0.03, 10)
        branch_out(lpts, lr, branches, 2, rng.uniform(0, math.tau), 0.3, H * 0.26)
    # a slim centre leader between the limbs fills the middle of the crown
    cpts, cr = grow(lpts[1], tilt(UP, math.radians(8), rng), H * 0.2, top_r * 0.4, top_r * 0.22, 5, 0.06, 0.05, 8)
    branch_out(cpts, cr, 3, 3, rng.uniform(0, math.tau), 0.0, H * 0.16)

    # scale the skeleton so the leaf tops land on H (radii stay as given)
    L = H * leaf_len
    for pts, *_ in tubes:
        for p in pts:
            p *= H
    for c, _d in clusters:
        c *= H
    top_z = fork * H
    s = (H - L * 0.9 - top_z) / (max(c.z for c, _ in clusters) - top_z)
    # the trunk keeps its height; only the crown stretches/shrinks to fit
    for pts, *_ in tubes[1:]:
        for p in pts:
            p.z = top_z + (p.z - top_z) * s
    for c, _d in clusters:
        c.z = top_z + (c.z - top_z) * s
    print(f"crown z-scale {s:.2f}")

    bark = bmesh.new()
    for pts, radii, seg, shape in tubes:
        add_tube(bark, pts, radii, seg, base_cap_drop=0.0 if shape else 0.3, shape=shape)

    with lib.asset(name, category="Nature", collision="Default",
                   notes="Leaves have no collision; bark uses precise (Default) collision") as a:
        a._finish("Bark", bark, "bark", sharp=None)
        add_leaves(a, clusters, per_cluster, L, rng)


def add_leaves(a, clusters, per, L, rng):
    """Large pointed-oval leaves (4 tris, single-sided on a DoubleSided MeshPart) fanned around each twig tip,
    mostly facing up/out and drooping a little. Two greens: deep green outside, darker inside and underneath.
    Normals lean toward the crown-outward direction so the crown shades as layered clumps, not glitter."""
    W = L * 0.6
    cc = sum((c for c, _ in clusters), Vector()) / len(clusters)
    zmin = min(c.z for c, _ in clusters)
    zmax = max(c.z for c, _ in clusters)
    bms = {sw: bmesh.new() for sw in ("leaf", "leaf_dk")}
    nrm = {sw: [] for sw in bms}
    shape = ((0.0, 0.0, 0.0), (0.25, 0.45, 0.06), (0.6, 0.5, 0.08), (1.0, 0.0, 0.0), (0.6, -0.5, 0.08),
             (0.25, -0.45, 0.06))
    for c, d in clusters:
        out_c = c - cc
        out_c = Vector((out_c.x, out_c.y, out_c.z * 0.6 + 0.4 * abs(out_c.length))).normalized()
        for _ in range(per):
            base = c + rand_unit(rng) * L * 0.5 * rng.random() ** 0.5
            axis = (rand_unit(rng) + d * 0.5 + out_c * 0.45 - UP * 0.15).normalized()
            n = UP - axis * UP.dot(axis)
            n = n.normalized() if n.length > 1e-3 else perp(axis)
            n = Quaternion(axis, rng.uniform(-0.7, 0.7)) @ n
            side = axis.cross(n).normalized()
            vpos = [base + axis * (L * fx) + side * (W * fy) + n * (L * fz) for fx, fy, fz in shape]
            mid = base + axis * L * 0.5
            o = mid - cc
            hz = (mid.z - zmin) / max(1e-3, zmax - zmin)
            score = hz * 0.8 + o.normalized().dot(out_c) * 0.2 + (o.length / 6) * 0.2 + rng.uniform(-0.25, 0.25)
            sw = "leaf" if score > 0.45 else "leaf_dk"
            bm = bms[sw]
            vs = [bm.verts.new(v) for v in vpos]
            for i in range(1, 5):
                f = bm.faces.new((vs[0], vs[i], vs[i + 1]))
                f.normal_update()
                if f.normal.dot(n) < 0:
                    f.normal_flip()
            on = (o + UP * o.length * 0.3).normalized()
            nf = n if n.dot(on) >= 0 else -n
            nrm[sw].extend([(on * 0.55 + nf * 0.45).normalized()] * len(vs))
    for sw, bm in bms.items():
        if len(bm.verts):
            a._finish(f"Leaves{sw}", bm, sw, recalc=False, smooth=True, sharp=None, collide=False,
                      normals=nrm[sw], double_sided=True)


if __name__ == "__main__":
    lib = Library("gen_trees")
    build_tree(lib, "TreeShadeA", H=24, fork=0.34, trunk_r=0.8, seed=11, limbs=3, limb_tilt=36, branches=5, twigs=2,
               per_cluster=13, leaf_len=0.085)
    build_tree(lib, "TreeBackyardA", H=18, fork=0.36, trunk_r=0.55, seed=4, branches=6, twigs=2, per_cluster=18,
               leaf_len=0.095)
    build_tree(lib, "TreeOrnamentalA", H=12, fork=0.36, trunk_r=0.36, seed=3, limbs=3, branches=4, twigs=2, per_cluster=15,
               leaf_len=0.1)
    lib.finish(gap=4)
