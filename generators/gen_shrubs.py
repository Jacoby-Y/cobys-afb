"""Y2 shrubs, bushes, flowers and garden plants (ASSET_LIB.md 4.4). Matches gen_trees: foliage is individual
leaf cards (pointed ovals, 4 tris, DoubleSided, no collision) in 2-3 greens with crown-outward normals, so trees
and shrubs read as one set.

Brief
- Yard plants seen from the street, the lawn and up close in the beds (players weed and tidy around them).
  Old house (reference/suburban-house/HouseYard.py): Bed_Front*_Shrubs (r 1.25-1.6 lumps, ~3 W x 2.6 H),
  Backyard_Bushes (r 1.2-1.6), Bed_Front*_Flowers (0.75 leaf mound + 4 coloured heads, ~1.5 W x 1.1 H,
  red / yellow / purple / white / orange), Garden_Plants (staked tomatoes, cabbages, lettuce/herbs).
- Silhouette: a shrub is a lumpy, broken dome of leaves on a dark inner mass, wider than tall, with leaves
  breaking the outline; a clipped boxwood is a tight ball; a hedge is a long soft-cornered block.
- Construction: a faceted solid Core (union of a few ellipsoid lobes, leaf_sh shadow green, the only colliding
  part, Hull) with leaf cards sampled over its surface, half sunk into it, sticking out at an angle. Flowers,
  grass blades and garden leaves are shaped cards (tapered, bent, cupped); stems, flower centres, plumes and
  fruit are small revolved solids. Every card starts inside the part it grows from.
- Pivot bottom centre, front -Y (plants are round; front is arbitrary). Category Plants.
- Budget: <= 2,500 tris per plant, hedges <= 3,000.
"""

import math
import os
import random
import sys

import bmesh
from mathutils import Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
sys.path.insert(0, HERE)
from lib_common import Library, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_trees import add_tube, perp, rand_unit  # noqa: E402

PALETTE.update({
    # shrub inner mass: darker than leaf_dk so the gaps between leaves read as depth
    "leaf_sh": ("21482A", 0.95, 0.0, "SmoothPlastic", 0),
    # flowers (old house fl_* colours)
    "fl_red": ("D93F4A", 0.8, 0.0, "SmoothPlastic", 0),
    "fl_yel": ("F3C93A", 0.8, 0.0, "SmoothPlastic", 0),
    "fl_pur": ("8C5FCB", 0.8, 0.0, "SmoothPlastic", 0),
    "fl_wht": ("F5F1E8", 0.8, 0.0, "SmoothPlastic", 0),
    "fl_org": ("EE8A36", 0.8, 0.0, "SmoothPlastic", 0),
    "fl_eye": ("5B3A1F", 0.85, 0.0, "SmoothPlastic", 0),
    "fl_pur_dk": ("6A45A6", 0.85, 0.0, "SmoothPlastic", 0),
    "hyd_blue": ("86A6DE", 0.8, 0.0, "SmoothPlastic", 0),
    "hyd_blue_dk": ("5F79BC", 0.85, 0.0, "SmoothPlastic", 0),
    "hyd_pink": ("EBA3C4", 0.8, 0.0, "SmoothPlastic", 0),
    "hyd_pink_dk": ("C9789F", 0.85, 0.0, "SmoothPlastic", 0),
    "grass_plume": ("D9C89C", 0.9, 0.0, "SmoothPlastic", 0),
    # garden
    "tomato": ("D7402F", 0.45, 0.0, "SmoothPlastic", 0),
    "cabbage": ("A6CF6C", 0.8, 0.0, "SmoothPlastic", 0),
    "cabbage_dk": ("6F9A5E", 0.85, 0.0, "SmoothPlastic", 0),
    "twine": ("CDB68A", 0.9, 0.0, "SmoothPlastic", 0),
})

UP = Vector((0, 0, 1))
LEAF = ((0.0, 0.0, 0.0), (0.25, 0.45, 0.06), (0.6, 0.5, 0.08), (1.0, 0.0, 0.0), (0.6, -0.5, 0.08),
        (0.25, -0.45, 0.06))
LEAF_BROAD = ((0.0, 0.0, 0.0), (0.2, 0.55, 0.07), (0.6, 0.6, 0.1), (1.0, 0.0, 0.02), (0.6, -0.6, 0.1),
              (0.2, -0.55, 0.07))
LEAF_NARROW = ((0.0, 0.0, 0.0), (0.2, 0.2, 0.04), (0.6, 0.22, 0.06), (1.0, 0.0, 0.0), (0.6, -0.22, 0.06),
               (0.2, -0.2, 0.04))
LEAF_SMALL = ((0.0, 0.0, 0.0), (0.45, 0.5, 0.07), (1.0, 0.0, 0.0), (0.45, -0.5, 0.07))  # 2 tris: clipped shrubs


# ------------------------------------------------------------------ buffers
class Cards:
    """Double-sided, non-colliding cards per swatch, each vertex with a custom normal. Each face is wound to
    agree with its custom normal: a DoubleSided back face flips the normal and would render dark."""

    def __init__(self):
        self.bm, self.nrm = {}, {}

    def poly(self, sw, pts, faces, normal):
        bm = self.bm.setdefault(sw, bmesh.new())
        nl = self.nrm.setdefault(sw, [])
        vs = [bm.verts.new(p) for p in pts]
        ns = normal if isinstance(normal, list) else [normal] * len(vs)
        for f in faces:
            face = bm.faces.new([vs[i] for i in f])
            face.normal_update()
            want = sum((ns[i] for i in f), Vector())
            if face.normal.dot(want) < 0:
                face.normal_flip()
        nl.extend(ns)

    def finish(self, a, prefix="Leaves"):
        for sw, bm in self.bm.items():
            if len(bm.verts):
                a._finish(f"{prefix}{sw}", bm, sw, recalc=False, smooth=True, sharp=None, collide=False,
                          normals=self.nrm[sw], double_sided=True)


class Solids:
    """Closed solids per swatch (stems, flower centres, fruit), normal smoothing."""

    def __init__(self):
        self.bm = {}

    def get(self, sw):
        return self.bm.setdefault(sw, bmesh.new())

    def finish(self, a, prefix="", collide=False, sharp=35):
        for sw, bm in self.bm.items():
            if len(bm.verts):
                a._finish(f"{prefix}{sw}", bm, sw, collide=collide, sharp=sharp)


def add_rev(bm, base, d, prof, seg, phase=0.0):
    """Revolve (r, z) profile around direction d from base; r = 0 ends become fan caps."""
    q = UP.rotation_difference(d.normalized())
    rings = []
    for r, z in prof:
        if r < 1e-6:
            rings.append([bm.verts.new(base + q @ Vector((0, 0, z)))])
        else:
            rings.append([bm.verts.new(base + q @ Vector((r * math.cos(phase + math.tau * k / seg),
                                                            r * math.sin(phase + math.tau * k / seg), z)))
                          for k in range(seg)])
    for r0, r1 in zip(rings, rings[1:]):
        if len(r0) == 1 and len(r1) == 1:
            continue
        if len(r0) == 1:
            for k in range(seg):
                bm.faces.new((r0[0], r1[k], r1[(k + 1) % seg]))
        elif len(r1) == 1:
            for k in range(seg):
                bm.faces.new((r0[k], r0[(k + 1) % seg], r1[0]))
        else:
            for k in range(seg):
                k2 = (k + 1) % seg
                bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))


# ------------------------------------------------------------------ cores and leaf scatter
def lobe_core(lobes, center, subdiv=2, squash_ground=True):
    """Faceted inner mass: icosphere vertices pushed out to the envelope of the union of ellipsoid lobes
    (as seen from center). lobes = [((cx, cy, cz), (rx, ry, rz))]. The bottom is flattened at z = 0."""
    center = Vector(center)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        d = v.co.normalized()
        best = 0.0
        for c, rad in lobes:
            o = Vector(((center[i] - c[i]) / rad[i] for i in range(3)))
            dd = Vector((d[i] / rad[i] for i in range(3)))
            A, B, C = dd.dot(dd), 2 * o.dot(dd), o.dot(o) - 1
            disc = B * B - 4 * A * C
            if disc >= 0:
                best = max(best, (-B + math.sqrt(disc)) / (2 * A))
        v.co = center + d * best
        if squash_ground and v.co.z < 0:
            v.co.z = 0.0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def sample_surface(bm, n, rng, center=None, min_nz=-0.35, zmin=0.1):
    """n area-weighted random points on bm: (point, normal). With center, the normal blends toward the radial
    direction so leaves follow the lobes, not the facets."""
    bm.normal_update()
    tris = []
    for f in bm.faces:
        if f.normal.z < min_nz:
            continue
        vs = [v.co.copy() for v in f.verts]
        for i in range(1, len(vs) - 1):
            a = ((vs[i] - vs[0]).cross(vs[i + 1] - vs[0])).length / 2
            if a > 1e-6:
                tris.append((vs[0], vs[i], vs[i + 1], f.normal.copy(), a))
    total = sum(t[4] for t in tris)
    out = []
    tries = 0
    while len(out) < n and tries < n * 20:
        tries += 1
        x = rng.uniform(0, total)
        for t in tris:
            x -= t[4]
            if x <= 0:
                break
        u, v = rng.random(), rng.random()
        if u + v > 1:
            u, v = 1 - u, 1 - v
        p = t[0] + (t[1] - t[0]) * u + (t[2] - t[0]) * v
        if p.z < zmin:
            continue
        N = t[3]
        if center is not None:
            N = (N * 0.45 + (p - Vector(center)).normalized() * 0.55).normalized()
        out.append((p, N))
    return out


def leaf_card(cards, sw, p, N, L, W, rng, shape=LEAF, stick=(0.3, 0.7), embed=0.3, out_dir=None, t=None,
              face_up=None):
    """One leaf growing out of surface point p (normal N): sunk embed*L into the core, tilted out by stick.
    t = the surface direction it leans along (random if None).
    face_up: leaves turn their faces to the sky (blade normal ~ N + UP * face_up) and point outward and a
    little down, overlapping like real foliage; stick then lifts the tip off that plane."""
    if face_up is not None:
        F = (N + UP * face_up).normalized()
        a0 = N - F * N.dot(F)
        a0 = a0.normalized() if a0.length > 0.05 else perp(F)
        axis = Quaternion(F, rng.uniform(-1.2, 1.2)) @ a0
        axis = (axis + F * rng.uniform(*stick)).normalized()
        n = (F - axis * F.dot(axis)).normalized()
        n = Quaternion(axis, rng.uniform(-0.35, 0.35)) @ n
    else:
        if t is None:
            t = Quaternion(N, rng.uniform(0, math.tau)) @ perp(N)
        k = rng.uniform(*stick)
        axis = (t * (1 - k) + N * k + UP * 0.12).normalized()
        n = N - axis * N.dot(axis)
        n = n.normalized() if n.length > 1e-3 else perp(axis)
        n = Quaternion(axis, rng.uniform(-0.5, 0.5)) @ n
    side = axis.cross(n).normalized()
    base = p - axis * L * embed
    pts = [base + axis * (L * fx) + side * (W * fy) + n * (L * fz) for fx, fy, fz in shape]
    o = (out_dir or N)
    on = (o + UP * 0.35).normalized()
    nf = n if n.dot(on) >= 0 else -n
    cards.poly(sw, pts, [(0, i, i + 1) for i in range(1, len(shape) - 1)], (on * 0.6 + nf * 0.4).normalized())


def green(p, N, h, rng, lt=0.62, dk=0.18, sws=("leaf_lt", "leaf", "leaf_dk")):
    """Top / sunlit leaves light, sides mid, low and inner leaves dark."""
    s = (p.z / h) * 0.55 + N.z * 0.35 + rng.uniform(-0.2, 0.2)
    return sws[0] if s > lt else (sws[1] if s > dk else sws[2])


def foliage(a, core, center, H, n, L, rng, shape=LEAF, wf=0.6, stick=(0.3, 0.7), lt=0.62, dk=0.18, zmin=0.08,
            sws=("leaf_lt", "leaf", "leaf_dk"), radial=True, min_nz=-0.7, face_up=None):
    """n leaves scattered over the core surface (area-weighted), toned by height and facing."""
    cards = Cards()
    pts = sample_surface(core, n, rng, center=center if radial else None, zmin=zmin, min_nz=min_nz)
    for p, N in pts:
        Ls = L * rng.uniform(0.85, 1.15)
        leaf_card(cards, green(p, N, H, rng, lt, dk, sws), p, N, Ls, Ls * wf, rng, shape, stick,
                  face_up=face_up)
    return cards, pts


# ------------------------------------------------------------------ shrubs
def shrub(lib, name, lobes, center, n, L, seed, shape=LEAF, wf=0.6, stick=(0.3, 0.7), lt=0.62, dk=0.18,
          stems=0, face_up=None, notes=""):
    rng = random.Random(seed)
    core = lobe_core(lobes, center)
    H = max(c[2] + r[2] for c, r in lobes)
    cards, _ = foliage(None, core, center, H, n, L, rng, shape, wf, stick, lt, dk, face_up=face_up)
    with lib.asset(name, category="Plants", collision="Hull",
                   notes=notes or "Core collides (Hull); leaves are non-colliding DoubleSided cards") as a:
        if stems:
            # a few woody stems showing under the skirt, rising into the core
            sol = Solids()
            for i in range(stems):
                ang = i * math.tau / stems + rng.uniform(-0.3, 0.3)
                foot = Vector((math.cos(ang) * 0.25, math.sin(ang) * 0.25, 0.0))
                top = Vector((math.cos(ang) * 0.7, math.sin(ang) * 0.7, center[2] * 0.9))
                add_tube(sol.get("bark"), [foot, (foot + top) / 2 + Vector((0, 0, 0.05)), top], [0.09, 0.07, 0.05],
                         5, base_cap_drop=0.0)
            sol.finish(a, prefix="Stems", collide=False)
        a._finish("Core", core, "leaf_sh", sharp=None)
        cards.finish(a)


def hedge(lib, name, length, depth=2.0, height=3.0, n=1400, L=0.42, seed=7):
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    for v in bm.verts:
        v.co = Vector((v.co.x * length / 2, v.co.y * depth / 2, (v.co.z + 1) * height / 2))
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5],
                    offset=0.42, offset_type="OFFSET", segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    for v in bm.verts:  # trimmed slightly narrower at the top, with a soft crown
        t = v.co.z / height
        v.co.y *= 1 - 0.1 * t
        v.co.z += 0.12 * (1 - (v.co.y / (depth / 2)) ** 2) * t ** 4
        if v.co.z < 0.0:
            v.co.z = 0.0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    cards, _ = foliage(None, bm, None, height, n, L, rng, LEAF_SMALL, 0.7, stick=(0.08, 0.35), lt=0.74, dk=0.2,
                       radial=False, min_nz=-0.3)
    with lib.asset(name, category="Plants", collision="Box",
                   notes=f"Clipped hedge segment, length {length} along X; ends are rounded so segments can "
                         "overlap ~0.4 to run a longer hedge. Core collides; leaves non-colliding") as a:
        a._finish("Core", bm, "leaf_sh", sharp=None)
        cards.finish(a)


def hydrangea(lib, name, petal, petal_dk, seed=5):
    """Mophead hydrangea: leafy dome with 9 round flower heads sitting in the top. A head is a small dark ball
    (shadow) covered in 4-petal florets."""
    rng = random.Random(seed)
    center = (0, 0, 1.15)
    lobes = [((0, 0, 1.15), (1.45, 1.3, 1.15)), ((0.6, -0.35, 1.65), (0.95, 0.9, 0.85)),
             ((-0.65, 0.35, 1.55), (0.95, 0.9, 0.85))]
    core = lobe_core(lobes, center)
    H = 2.55
    cards, pts = foliage(None, core, center, H, 420, 0.72, rng, LEAF_SMALL, 0.75, (0.0, 0.3), lt=0.72, dk=0.2, face_up=0.8)
    pts = sample_surface(core, 300, random.Random(seed + 1), center=center)
    sol = Solids()
    heads = []
    for p, N in pts:  # random order: heads spread over the top and upper sides
        if N.z < -0.1 or p.z < 1.0:
            continue
        if all((p - h).length > 0.85 for h, _ in heads):
            heads.append((p, N))
        if len(heads) == 11:
            break
    for p, N in heads:
        rh = rng.uniform(0.36, 0.42)
        hc = p + N * rh * 0.2
        ball = bmesh.new()
        bmesh.ops.create_icosphere(ball, subdivisions=2, radius=rh * 0.72)
        bm = sol.get(petal_dk)
        mp = {v: bm.verts.new(v.co * Vector((1, 1, 0.9)) + hc) for v in ball.verts}
        for f in ball.faces:
            bm.faces.new([mp[v] for v in f.verts])
        ball.free()
        for k in range(14):
            # florets spread evenly (golden spiral) over the upper 3/4 of the ball, sunk into it
            zf = 1 - 1.75 * (k + 0.5) / 14
            rr = math.sqrt(max(0.0, 1 - zf * zf))
            ph = k * 2.39996 + rng.uniform(-0.2, 0.2)
            d = Vector((rr * math.cos(ph), rr * math.sin(ph), zf))
            fc = hc + Vector((d.x, d.y, d.z * 0.9)) * rh * 0.7
            floret(cards, petal, fc, d, rh * 0.46, rng)
    with lib.asset(name, category="Plants", collision="Hull",
                   notes="Mophead flowering bush. Core collides (Hull); leaves and florets non-colliding") as a:
        a._finish("Core", core, "leaf_sh", sharp=None)
        sol.finish(a, prefix="Head", collide=False)
        cards.finish(a)


def floret(cards, sw, c, n, s, rng):
    """4-petal floret card facing n: one triangle per petal around a raised centre (4 tris)."""
    u = Quaternion(n, rng.uniform(0, math.tau)) @ perp(n)
    w = n.cross(u)
    pts = [c + n * s * 0.25]
    faces = []
    for k in range(4):
        a = k * math.pi / 2
        for da in (-0.5, 0.5):
            pts.append(c + (u * math.cos(a + da) + w * math.sin(a + da)) * s)
        faces.append((0, 1 + 2 * k, 2 + 2 * k))
    cards.poly(sw, pts, faces, (n + UP * 0.3).normalized())


# ------------------------------------------------------------------ blades (grass, basal leaves)
def blade(cards, sw, base, d, L, W, droop, segs, rng, twist=0.0):
    """Tapered arching strip from base along d, bending down toward the tip; ends in a point."""
    side = d.cross(UP)
    side = side.normalized() if side.length > 1e-3 else perp(d)
    side = Quaternion(d, twist) @ side
    pts, p, dr = [], base.copy(), d.normalized()
    step = L / segs
    for i in range(segs + 1):
        t = i / segs
        if i < segs:
            w = W * (0.55 + 0.45 * math.sin(math.pi * min(1.0, 0.25 + t))) * (1 - t * 0.55)
            pts += [p + side * w / 2, p - side * w / 2]
        else:
            pts.append(p)
        dr = (dr - UP * (droop / segs)).normalized()
        p = p + dr * step
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(segs - 1)]
    faces.append((2 * (segs - 1), 2 * (segs - 1) + 1, 2 * segs))
    out = Vector((d.x, d.y, 0))
    out = out.normalized() if out.length > 1e-3 else Vector((1, 0, 0))
    cards.poly(sw, pts, faces, (out * 0.5 + UP * 0.8).normalized())


def grass(lib, name, seed=9):
    """Fountain grass: a dense tuft of arching blades (upright in the middle, falling outward at the edge) with
    nodding buff plumes on slim arching stems."""
    rng = random.Random(seed)
    core = lobe_core([((0, 0, 0.05), (0.42, 0.42, 0.3))], (0, 0, 0.05), subdiv=1)
    cards, sol = Cards(), Solids()
    nb = 100
    for i in range(nb):
        ang = i * 2.39996 + rng.uniform(-0.2, 0.2)
        rr = 0.3 * math.sqrt((i + 0.5) / nb)
        tilt = 0.08 + 0.8 * (rr / 0.3) ** 1.2 + rng.uniform(0, 0.12)
        d = Vector((math.cos(ang) * math.sin(tilt), math.sin(ang) * math.sin(tilt), math.cos(tilt)))
        base = Vector((math.cos(ang) * rr, math.sin(ang) * rr, 0.1))
        Lb = rng.uniform(1.9, 2.5) * (1.15 - 0.3 * tilt)
        sw = "leaf" if rr < 0.12 and rng.random() < 0.5 else rng.choice(("leaf_lt", "leaf_lt", "leaf_hl"))
        blade(cards, sw, base, d, Lb, 0.11, 0.3 + tilt * 1.0, 4, rng, twist=rng.uniform(-0.4, 0.4))
    for i in range(9):
        ang = i * math.tau / 9 + rng.uniform(-0.25, 0.25)
        tilt = rng.uniform(0.15, 0.45)
        out = Vector((math.cos(ang), math.sin(ang), 0))
        foot = out * 0.08 + Vector((0, 0, 0.1))
        Ls = rng.uniform(2.0, 2.5)
        # arching stem: rises, then bends outward under the plume's weight
        pts = []
        d = (UP * math.cos(tilt) + out * math.sin(tilt))
        p = foot.copy()
        for k in range(6):
            pts.append(p.copy())
            d = (d + out * 0.09 - UP * 0.02 * k).normalized()
            p = p + d * Ls / 5
        add_tube(sol.get("leaf_dk"), pts, [0.024 - 0.002 * k for k in range(6)], 4, base_cap_drop=0.0)
        # nodding plume continuing the arc: a fat tapered tube along the next few steps
        ppts = [pts[-2] + (pts[-1] - pts[-2]) * 0.6]
        q = pts[-1].copy()
        for k in range(4):
            d = (d + out * 0.1 - UP * 0.06).normalized()
            ppts.append(q.copy())
            q = q + d * 0.2
        ppts.append(q)
        # bottlebrush: a star cross-section gives crisp bristle ridges instead of a smooth sausage
        add_tube(sol.get("grass_plume"), ppts, [0.02, 0.045, 0.05, 0.045, 0.032, 0.01], 8, base_cap_drop=0.3,
                 shape=lambda i, a: 1.0 if round(a / (math.tau / 8)) % 2 == 0 else 0.55)
    with lib.asset(name, category="Plants", collision="Hull",
                   notes="Fountain grass clump with plumes. Crown collides (Hull); blades and plumes non-colliding") as a:
        a._finish("Core", core, "leaf_sh", sharp=None)
        sol.finish(a, collide=False)
        cards.finish(a, prefix="Blades")


# ------------------------------------------------------------------ flowers
def flower_clump(lib, name, petal, eye, kind="daisy", seed=1):
    """Perennial clump: a mound of lance leaves arching out of a small crown, 8-9 stems with daisy heads
    (or salvia spikes of small florets), heads 0.9-1.4 high."""
    rng = random.Random(seed)
    core = lobe_core([((0, 0, 0.05), (0.32, 0.32, 0.22))], (0, 0, 0.05), subdiv=1)
    cards, sol = Cards(), Solids()
    nl = 36
    for i in range(nl):
        ang = i * 2.39996 + rng.uniform(-0.2, 0.2)
        rr = 0.2 * math.sqrt((i + 0.5) / nl)
        tilt = 0.3 + 0.75 * (rr / 0.2) + rng.uniform(-0.1, 0.1)
        d = Vector((math.cos(ang) * math.sin(tilt), math.sin(ang) * math.sin(tilt), math.cos(tilt)))
        base = Vector((math.cos(ang) * rr, math.sin(ang) * rr, 0.12))
        sw = "leaf_lt" if tilt < 0.75 and rng.random() < 0.6 else "leaf"
        blade(cards, sw, base, d, rng.uniform(0.55, 0.8), 0.2, 0.45 + tilt * 0.5, 3, rng,
              twist=rng.uniform(-0.3, 0.3))
    ns = 9 if kind == "spike" else 8
    for i in range(ns):
        ang = i * math.tau / ns + rng.uniform(-0.25, 0.25)
        rr = 0.12 if i else 0.0
        tilt = (0.08 if i == 0 else rng.uniform(0.18, 0.38))
        d = Vector((math.cos(ang) * math.sin(tilt), math.sin(ang) * math.sin(tilt), math.cos(tilt)))
        foot = Vector((math.cos(ang) * rr * 0.5, math.sin(ang) * rr * 0.5, 0.12))
        Ls = rng.uniform(0.75, 1.05) if kind == "daisy" else rng.uniform(0.45, 0.65)
        mid = foot + d * Ls * 0.5 + Vector((math.cos(ang), math.sin(ang), 0)) * 0.04
        top = foot + d * Ls
        f = (top - mid).normalized()
        if kind == "daisy":
            add_tube(sol.get("leaf_dk"), [foot, mid, top], [0.03, 0.026, 0.022], 4, base_cap_drop=0.0)
            if i:  # one small leaf part-way up each outer stem
                out = Vector((math.cos(ang + 0.6), math.sin(ang + 0.6), 0))
                blade(cards, "leaf", foot + (mid - foot) * 0.7, (out + UP * 0.7).normalized(), 0.32, 0.12, 0.5, 2,
                      rng)
            face =(f + UP * 0.6 + Vector((math.cos(ang), math.sin(ang), 0)) * 0.5).normalized()
            rc = rng.uniform(0.07, 0.085)
            add_rev(sol.get(eye), top - face * 0.04, face, [(0, 0), (rc, 0.03), (rc * 0.8, 0.08), (0, 0.11)], 6)
            u = perp(face)
            w = face.cross(u)

            def at(a, r, dz):
                return top + (u * math.cos(a) + w * math.sin(a)) * r + face * dz
            pts, faces = [], []
            npt = 12
            R0 = rc * 0.6
            R1 = rc + rng.uniform(0.17, 0.21)
            Rm = (R0 + R1) * 0.55
            for k in range(npt):
                a0 = k * math.tau / npt + rng.uniform(-0.05, 0.05)
                j = len(pts)
                # rounded petal: narrow base, widest past the middle, blunt two-point tip
                pts += [at(a0, R0, 0.03), at(a0 - 0.2, Rm, 0.03), at(a0 - 0.09, R1, -0.015),
                        at(a0 + 0.09, R1, -0.015), at(a0 + 0.2, Rm, 0.03)]
                faces += [(j, j + 1, j + 2), (j, j + 2, j + 3), (j, j + 3, j + 4)]
            cards.poly(petal, pts, faces, (face + UP * 0.3).normalized())
        else:
            # salvia spike: the green stem runs on through the spike; whorls of 4 small florets point up and out
            sl = 0.55
            tip = top + f * sl
            add_tube(sol.get("leaf_dk"), [foot, mid, top + f * 0.04], [0.03, 0.026, 0.022], 4, base_cap_drop=0.0)
            add_tube(sol.get("fl_pur_dk"), [top - f * 0.02, top + f * sl * 0.5, tip], [0.03, 0.026, 0.012], 5,
                     base_cap_drop=0.0)
            nw = 7
            for k in range(nw):
                t = (k + 0.3) / nw
                c = top + f * sl * t
                s = 0.19 * (1 - 0.5 * t)
                for j in range(4):
                    ph = j * math.pi / 2 + k * 0.6
                    u = Quaternion(f, ph) @ perp(f)
                    ax = (u * 0.7 + f * 0.7).normalized()
                    nn = (u - ax * u.dot(ax)).normalized()
                    sd = ax.cross(nn).normalized()
                    b0 = c - ax * s * 0.25
                    pts = [b0 + ax * (s * fx) + sd * (s * 0.45 * fy) + nn * (s * fz)
                           for fx, fy, fz in LEAF_SMALL]
                    cards.poly(petal, pts, [(0, 1, 2), (0, 2, 3)], (u + UP * 0.4).normalized())
    with lib.asset(name, category="Plants", collision="Hull",
                   notes="Perennial flower clump. Core collides (Hull); leaves, stems and flowers non-colliding") as a:
        a._finish("Core", core, "leaf_sh", sharp=None)
        sol.finish(a, collide=False)
        cards.finish(a)


# ------------------------------------------------------------------ garden plants
def shell_leaf(cards, sw, c, phi0, th0, th1, R0, R1, hw, nu=4, nv=3, ruffle=0.0, cup=0.0, z0=0.0, inner=False):
    """A leaf patch on a sphere around c: from polar angle th0 (low) up to th1 at azimuth phi0, radius
    R0 -> R1 (peeling away), half-width hw radians, blunt rounded tip; ruffle waves the edge. inner: the lit
    side is the inside of the cup (open rosettes seen from above), else the outside (leaves wrapping a head)."""
    pts, nrm = [], []
    for i in range(nu + 1):
        u = i / nu
        th = th0 + (th1 - th0) * u
        R = R0 + (R1 - R0) * u ** 1.6
        w = hw * (0.3 + 0.7 * math.sin(math.pi * (0.15 + 0.7 * u)))
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            ph = phi0 + v * w
            r = R * (1 - cup * (1 - v * v)) + ruffle * math.sin(v * math.pi * 2.5 + u * 4) * u
            d = Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
            p = c + d * r
            p.z = max(p.z, z0)
            pts.append(p)
            nrm.append((UP - Vector((d.x, d.y, 0)) * 0.35).normalized() if inner else (d + UP * 0.4).normalized())
    faces = []
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            faces.append((a, a + 1, a + nv + 2, a + nv + 1))
    cards.poly(sw, pts, faces, nrm)


def cabbage(lib, name, seed=3):
    """Garden cabbage: a firm pale head wrapped by 5 hugging leaves, sitting in a rosette of 7 broad outer
    leaves that spread out and curl up at the rim."""
    rng = random.Random(seed)
    c = Vector((0, 0, 0.3))
    sol, cards = Solids(), Cards()
    add_rev(sol.get("cabbage"), Vector((0, 0, 0.04)), UP,
            smooth_profile([(0, 0.0), (0.18, 0.04), (0.27, 0.2), (0.25, 0.4), (0.13, 0.52), (0, 0.55)], 2), 10)
    for i in range(5):
        ph = i * math.tau / 5 + rng.uniform(-0.1, 0.1)
        shell_leaf(cards, "leaf_hl", c, ph, math.radians(140), math.radians(rng.uniform(25, 45)),
                   0.29, 0.325, 0.75, nu=4, nv=3, ruffle=0.01, z0=0.04)
    for i in range(7):
        ph = i * math.tau / 7 + 0.4 + rng.uniform(-0.12, 0.12)
        shell_leaf(cards, "cabbage_dk", c, ph, math.radians(150), math.radians(rng.uniform(80, 95)),
                   0.26, 0.58, 0.8, nu=4, nv=4, ruffle=0.035, cup=0.1, z0=0.02, inner=True)
    with lib.asset(name, category="Plants", collision="Hull",
                   notes="Garden cabbage for the raised beds. Head collides (Hull); wrapper leaves non-colliding") as a:
        sol.finish(a, prefix="Head", collide=True, sharp=None)
        cards.finish(a)


def lettuce(lib, name, seed=4):
    rng = random.Random(seed)
    c = Vector((0, 0, 0.12))
    core = lobe_core([((0, 0, 0.1), (0.22, 0.22, 0.25))], (0, 0, 0.1))
    cards = Cards()
    for ring, (n, R1, th1, sw) in enumerate(((7, 0.46, 78, "leaf_hl"), (5, 0.32, 42, "cabbage"))):
        for i in range(n):
            ph = i * math.tau / n + ring * 0.5 + rng.uniform(-0.15, 0.15)
            shell_leaf(cards, sw, c, ph, math.radians(150), math.radians(th1 + rng.uniform(-6, 8)),
                       0.16, R1 * rng.uniform(0.9, 1.1), 0.7 if ring == 0 else 0.75, nu=4, nv=4, ruffle=0.04, inner=ring == 0)
    with lib.asset(name, category="Plants", collision="Hull",
                   notes="Leaf lettuce / herb rosette for the raised beds. Heart collides (Hull)") as a:
        a._finish("Core", core, "leaf_lt", sharp=None)
        cards.finish(a)


def tomato(lib, name, seed=6):
    """Staked tomato: square stake, twine ties, a zigzag main stem along it, side branches carrying compound
    leaves and short trusses of round tomatoes (most ripe, one green)."""
    rng = random.Random(seed)
    sol, cards = Solids(), Cards()
    stake_h = 2.6
    with lib.asset(name, category="Plants", collision="Hull",
                   notes="Staked tomato for the raised beds (stands on the soil). Stake collides (Hull); "
                         "plant non-colliding") as a:
        a.rbox("Stake", (-0.07, -0.07, 0), (0.07, 0.07, stake_h), "teak", bev=0.02, seg=1, taper=(0.85, 0.85))
        for z in (0.75, 1.45, 2.05):
            a.rbox(f"Tie{int(z * 100)}", (-0.095, -0.095, z), (0.2, 0.095, z + 0.05), "twine", bev=0.015, seg=1)
        # main stem winding up beside the stake (+X side, touching it)
        spts = [Vector((0.1 + 0.03 * math.sin(i * 1.7), 0.02 * math.cos(i * 1.3), i * 0.25)) for i in range(10)]
        add_tube(sol.get("leaf_dk"), spts, [0.045 - 0.0025 * i for i in range(10)], 5, base_cap_drop=0.0)
        ripe = 0
        for bi in range(9):
            j = 1 + bi
            q0 = spts[j - 1] + (spts[j] - spts[j - 1]) * 0.5 if bi % 2 else spts[j]
            ang = bi * 2.4 + rng.uniform(-0.3, 0.3)
            out = Vector((math.cos(ang), math.sin(ang), 0))
            bd = (out + UP * 0.3).normalized()
            Lb = rng.uniform(0.6, 0.8) * (1.05 - 0.04 * bi)
            bp = [q0, q0 + bd * Lb * 0.5, q0 + bd * Lb + Vector((0, 0, -0.1))]
            add_tube(sol.get("leaf_dk"), bp, [0.03, 0.022, 0.015], 4, base_cap_drop=0.0)
            # compound leaf: leaflet pairs along the branch + one at the tip
            for t in (0.3, 0.55, 0.8, 1.0):
                q = bp[1] + (bp[2] - bp[1]) * ((t - 0.5) / 0.5) if t > 0.5 else bp[0] + (bp[1] - bp[0]) * (t / 0.5)
                for s in ((-1, 1) if t < 1 else (0,)):
                    side = bd.cross(UP).normalized() * s
                    N = (UP + side * 0.4).normalized()
                    dirv = (side * 0.8 + bd * 0.6 - UP * 0.15).normalized() if s else (bd - UP * 0.2).normalized()
                    Ll = rng.uniform(0.26, 0.34) * (1.1 - 0.3 * t)
                    nn = (N - dirv * N.dot(dirv)).normalized()
                    sd = dirv.cross(nn).normalized()
                    base = q - dirv * Ll * 0.15
                    pts = [base + dirv * (Ll * fx) + sd * (Ll * 0.55 * fy) + nn * (Ll * fz) for fx, fy, fz in LEAF]
                    cards.poly(rng.choice(("leaf", "leaf", "leaf_lt")), pts, [(0, i, i + 1) for i in range(1, 5)],
                               (nn + out * 0.4).normalized())
            # trusses of fruit under the middle branches, hanging clear of each other
            if bi in (1, 3, 4, 6):
                tp = bp[1]
                for f in range(2 if bi in (1, 4) else 1):
                    fo = Quaternion(UP, (f - 0.5) * 1.4) @ out
                    hang = tp + fo * 0.2 + Vector((0, 0, -0.16))
                    add_tube(sol.get("leaf_dk"), [tp, tp + fo * 0.12 + Vector((0, 0, 0.0)), hang],
                             [0.016, 0.014, 0.012], 3, base_cap_drop=0.0)
                    r = rng.uniform(0.13, 0.155)
                    sw = "leaf_hl" if ripe == 3 else "tomato"
                    ripe += 1
                    add_rev(sol.get(sw), hang - Vector((0, 0, r * 1.7)), UP,
                            smooth_profile([(0, 0.0), (r * 0.75, r * 0.15), (r, r * 0.8), (r * 0.8, r * 1.5),
                                            (r * 0.3, r * 1.75), (0, r * 1.72)], 2), 9)
        sol.finish(a, collide=False)
        cards.finish(a)


# ------------------------------------------------------------------ build
if __name__ == "__main__":
    lib = Library("gen_shrubs")
    shrub(lib, "BoxwoodRound", [((0, 0, 1.0), (1.2, 1.2, 1.0)), ((0, 0, 1.35), (0.95, 0.95, 0.75))], (0, 0, 1.0),
          n=1050, L=0.32, seed=2, shape=LEAF_SMALL, wf=0.7, stick=(0.08, 0.3), lt=0.74, dk=0.3,
          notes="Clipped round boxwood (~2.4 dia). Core collides (Hull); leaves non-colliding")
    shrub(lib, "ShrubLeafyA", [((0, 0, 1.1), (1.5, 1.35, 1.05)), ((0.6, -0.3, 1.9), (0.85, 0.85, 0.75)),
                               ((-0.7, 0.45, 1.7), (0.9, 0.85, 0.75)), ((-0.35, -0.6, 1.2), (0.8, 0.7, 0.7))],
          (0, 0, 1.1), n=540, L=0.62, seed=11, stick=(0.0, 0.35), lt=0.7, face_up=0.8,
          notes="Front-bed shrub (~3 W x 2.6 H). Core collides (Hull); leaves non-colliding")
    shrub(lib, "ShrubLeafyB", [((0, 0, 1.25), (1.75, 1.55, 1.2)), ((0.7, 0.3, 2.0), (1.0, 1.0, 0.85)),
                               ((-0.8, -0.35, 1.85), (1.05, 0.95, 0.85)), ((0.2, -0.8, 1.4), (0.9, 0.8, 0.8))],
          (0, 0, 1.25), n=540, L=0.72, seed=23, stick=(0.0, 0.35), lt=0.7, face_up=0.8,
          notes="Larger backyard bush (~3.6 W x 3 H). Core collides (Hull); leaves non-colliding")
    shrub(lib, "ShrubLowA", [((0, 0, 0.35), (1.8, 1.35, 0.75)), ((1.05, 0.2, 0.3), (0.95, 0.85, 0.6)),
                             ((-1.1, -0.15, 0.3), (0.9, 0.85, 0.55)), ((0.2, 0.1, 0.65), (0.9, 0.8, 0.55))],
          (0, 0, 0.35), n=520, L=0.52, seed=5, shape=LEAF_NARROW, wf=1.0, stick=(0.0, 0.3), lt=0.6, dk=0.15, face_up=1.0,
          notes="Low spreading shrub (juniper-like, ~4 W x 1.2 H) for bed fronts. Core collides (Hull)")
    hedge(lib, "Hedge4", 4.0, n=1380, L=0.46, seed=7)
    hedge(lib, "Hedge6", 6.0, n=1390, L=0.54, seed=8)
    hydrangea(lib, "HydrangeaBlue", "hyd_blue", "hyd_blue_dk", seed=5)
    hydrangea(lib, "HydrangeaPink", "hyd_pink", "hyd_pink_dk", seed=15)
    grass(lib, "GrassOrnamental", seed=9)
    flower_clump(lib, "FlowerClumpRed", "fl_red", "fl_eye", seed=1)
    flower_clump(lib, "FlowerClumpYellow", "fl_yel", "fl_eye", seed=2)
    flower_clump(lib, "FlowerClumpPurple", "fl_pur", None, kind="spike", seed=3)
    flower_clump(lib, "FlowerClumpWhite", "fl_wht", "fl_yel", seed=4)
    flower_clump(lib, "FlowerClumpOrange", "fl_org", "fl_eye", seed=5)
    tomato(lib, "TomatoStaked", seed=6)
    cabbage(lib, "Cabbage", seed=3)
    lettuce(lib, "Lettuce", seed=4)
    lib.finish(gap=2.5)
