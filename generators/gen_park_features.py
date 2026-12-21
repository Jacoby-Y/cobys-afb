"""Linden Park features: fountain, shore boulders, pond plants, duck house, tyre rut, dumpsters, leaf bag pile.

Brief
- An old, well-kept municipal city park (Central Park feel): grey granite, weathered stone, green painted steel,
  natural pond plants. Seen from the paths at walking distance; players clean around all of it.
- Units: 1 unit = 1 stud, the map is 1 ft = 1.5 studs. Pivot bottom centre, front -Y.
- FountainBasin14 21 x 21 x 10.5: round granite basin (rim 2.25 high, 1.2 wide, moulded coping), two-tier centre
  pedestal with a finial spout. Water surfaces are separate kept parts (_Water, _WaterBowl1, _WaterBowl2),
  blue-green, transparent swatch, non-colliding. Stands on the plaza (pivot = plaza top). <= 4,000 tris.
- BoulderA/B/C: rounded granite shore boulders with lichen on the upper faces and darker undersides; displaced
  quad-sphere, flat cut base (sunk ~20% in place). Hull. <= 600 each.
- CattailClump ~6 x 4.5, stalks 4.5-6: narrow flat leaves and stalks with brown seed heads growing from the pond
  bottom (lower 1.3 under water). Non-colliding cards / solids. <= 2,500.
- LilyPadCluster ~3.3 across: 5 notched pads and one white/pink flower, 0.03 thick, floats on the water surface
  (pivot = water surface). Non-colliding. <= 600.
- DuckHouseA: gabled cedar duck house (4.5 x 3.75) with a round door on a post platform (floor 4.5 above the
  pivot = pond bottom), cleated ramp down into the water on a stake. <= 2,500.
- TyreRutDecal 1.2 x 19.5 (along Y), <= 0.05 thick: wet mud strip with a chevron tread and churned grass clods at
  the edges. Non-colliding. <= 600.
- Dumpster2yd 9 x 5.25 x 6 (green) / DumpsterRecycleBlue 6 x 5.25 x 6 (blue, recycling mark): front-load
  dumpsters with a sloped front, side fork pockets, two black plastic lids (kept, moving: _LidL, _LidR) on a back
  hinge bar, a little rust wear. The disposal bins players empty bags into. <= 4,000.
- LeafBagPile ~6 x 7.5 x 3: four upright brown paper yard-waste bags with folded tops and one lying down, a few
  loose leaves. Box. <= 2,500.
"""

import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
sys.path.insert(0, HERE)
from lib_common import Library, R, bbox, smooth_profile  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402
from gen_bath import RR, loft, smooth, join_parts, no_collide  # noqa: E402
from gen_shrubs import Cards, Solids, blade, UP  # noqa: E402
from gen_trees import add_tube, rand_unit  # noqa: E402

PALETTE.update({
    "pkx_granite": ("8F8C86", 0.6, 0.0, "SmoothPlastic", 0),        # fountain wall / pedestal
    "pkx_granite_dk": ("5E5C58", 0.6, 0.0, "SmoothPlastic", 0),     # wet basin floor
    "pkx_water": ("3F7F7C", 0.08, 0.0, "SmoothPlastic", 0.35),      # fountain water surfaces
    "pkx_duck_grey": ("B9B6AC", 0.7, 0.0, "SmoothPlastic", 0),
    "pkx_duck_chest": ("6B3F2C", 0.7, 0.0, "SmoothPlastic", 0),
    "pkx_duck_green": ("1F6B45", 0.4, 0.0, "SmoothPlastic", 0),
    "pkx_duck_wing": ("7D756A", 0.7, 0.0, "SmoothPlastic", 0),
    "pkx_duck_white": ("EDEBE4", 0.7, 0.0, "SmoothPlastic", 0),
    "pkx_duck_bill": ("E6B12E", 0.6, 0.0, "SmoothPlastic", 0),
    "pkx_duck_bill_dk": ("B9772F", 0.6, 0.0, "SmoothPlastic", 0),
    "pkx_duck_hen": ("9A7A55", 0.8, 0.0, "SmoothPlastic", 0),
    "pkx_duck_hen_dk": ("6A5138", 0.8, 0.0, "SmoothPlastic", 0),
    "pkx_boulder": ("8A8882", 0.7, 0.0, "SmoothPlastic", 0),
    "pkx_boulder_dk": ("5F5D58", 0.75, 0.0, "SmoothPlastic", 0),
    "pkx_lichen": ("98997F", 0.85, 0.0, "SmoothPlastic", 0),
    "pkx_reed": ("6F8445", 0.9, 0.0, "SmoothPlastic", 0),
    "pkx_reed_dry": ("A28F5E", 0.9, 0.0, "SmoothPlastic", 0),
    "pkx_cattail": ("5A3A22", 0.95, 0.0, "SmoothPlastic", 0),
    "pkx_lily": ("4C7A33", 0.6, 0.0, "SmoothPlastic", 0),
    "pkx_lily_dk": ("3B6529", 0.6, 0.0, "SmoothPlastic", 0),
    "pkx_lily_pink": ("E7A8BE", 0.7, 0.0, "SmoothPlastic", 0),
    "pkx_mud": ("3A2A1E", 0.35, 0.0, "SmoothPlastic", 0),           # wet rut mud (a little sheen)
    "pkx_mud_lt": ("5B4431", 0.8, 0.0, "SmoothPlastic", 0),
    "pkx_grass_trod": ("62743A", 0.9, 0.0, "SmoothPlastic", 0),
    "pkx_dump_green": ("2F5A3B", 0.5, 0.2, "SmoothPlastic", 0),
    "pkx_dump_blue": ("2A5891", 0.5, 0.2, "SmoothPlastic", 0),
    "pkx_rust": ("5C3A27", 0.9, 0.1, "SmoothPlastic", 0),
    "pkx_print": ("55703F", 0.85, 0.0, "SmoothPlastic", 0),         # leaf bag print
    "pkx_leaf_brn": ("7A4A26", 0.9, 0.0, "SmoothPlastic", 0),
    "pkx_leaf_org": ("B8652A", 0.9, 0.0, "SmoothPlastic", 0),
})
REFLECTANCE.update({"pkx_water": 0.15, "pkx_dump_green": 0.03, "pkx_dump_blue": 0.03})


# ------------------------------------------------------------------ helpers
def prism(a, role, loops, t0, t1, axis, swatch, bev=0.03, keep=False, M=None):
    """Polygon loops ([outer, hole, ...] of 2D points) extruded from t0 to t1 along axis, sharp edges chamfered.
    axis "x": points are (y, z); "y": (x, z); "z": (x, y)."""
    def P(u, v, t):
        return Vector((t, u, v)) if axis == "x" else Vector((u, t, v)) if axis == "y" else Vector((u, v, t))
    bm = bmesh.new()
    edges = []
    for lp in loops:
        vs = [bm.verts.new(P(u, v, t0)) for u, v in lp]
        edges += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    bmesh.ops.translate(bm, vec=P(0, 0, t1) - P(0, 0, t0),
                        verts=[g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev > 0:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    if M is not None:
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return a._finish(role, bm, swatch, keep=keep)


def place(ob, M):
    """Move a finished part by M (applied after its own location / rotation)."""
    ob.matrix_world = M @ ob.matrix_basis
    return ob


def beam(a, role, p0, p1, w, h, swatch, bev=0.03, keep=False, up=(0, 0, 1)):
    """Bevelled board from p0 to p1 (w across, h along `up`-ish)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length
    ob = a.rbox(role, (-L / 2, -w / 2, -h / 2), (L / 2, w / 2, h / 2), swatch, bev=bev, keep=keep)
    q = d.normalized().to_track_quat("X", "Z")
    ob.location = (p0 + p1) / 2
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = q
    return ob


def ring_y(a, role, c, r0, r1, depth, swatch, seg=20):
    """Flat ring facing -Y (door trim), from y = c.y back to c.y + depth."""
    prof = [(r0, 0.0), (r1 - 0.02, 0.0), (r1, 0.02), (r1, depth), (r0, depth)]
    return a.lathe(role, prof, swatch, seg=seg, closed=True, loc=c, rot=(R(90), 0, 0))


def blob(cx, cy, rx, ry, seed, n=11):
    """Irregular patch outline (worn paint, rust) round (cx, cy)."""
    rng = random.Random(seed)
    out = []
    for k in range(n):
        t = math.tau * k / n
        f = rng.uniform(0.7, 1.15)
        out.append((cx + rx * f * math.cos(t), cy + ry * f * math.sin(t) * (1.25 if math.sin(t) > 0 else 1.0)))
    return out


# ------------------------------------------------------------------ FountainBasin14
def fountain(lib, name="FountainBasin14"):
    with lib.asset(name, category="Landscape", collision="Hull", notes="") as a:
        # basin: base course, wall, inner wall, floor (one solid of revolution)
        basin = [(0, 0), (10.44, 0), (10.5, 0.06), (10.5, 0.3), (10.44, 0.36), (10.3, 0.38), (10.3, 1.95),
                 (9.35, 1.95), (9.35, 0.5), (9.22, 0.37), (0, 0.35)]
        a.lathe("Basin", basin, "pkx_granite", seg=36)
        # moulded coping: bead under a rounded nosing, flat top, small inner chamfer
        cop = [(9.3, 1.85), (10.36, 1.85), (10.44, 1.9), (10.5, 2.0), (10.5, 2.12), (10.44, 2.22), (10.34, 2.25),
               (9.42, 2.25), (9.32, 2.19), (9.28, 2.1)]
        a.lathe("Coping", cop, "granite_lt", seg=36, closed=True)
        # pedestal: plinth, baluster shaft, wide lower bowl, stem, upper bowl, finial spout (top 10.5)
        ped = [(0, 0.34), (1.6, 0.34), (1.62, 0.66), (1.5, 0.8), (0.95, 1.05), (0.72, 1.35),
               (0.64, 2.2), (0.72, 2.9), (0.95, 3.3), (1.8, 3.8), (3.42, 4.6), (3.62, 4.82),
               (3.62, 4.98), (3.5, 5.04), (3.3, 4.92), (2.3, 4.68), (0.9, 4.62), (0.55, 4.7), (0.48, 5.6),
               (0.5, 6.3), (0.68, 6.65), (1.35, 7.0), (1.85, 7.35), (1.88, 7.55), (1.76, 7.6), (1.5, 7.45),
               (0.6, 7.42), (0.3, 7.6), (0.24, 8.2), (0.4, 8.55), (0.3, 9.3), (0.17, 9.55),
               (0.14, 10.1), (0.12, 10.5), (0, 10.5)]
        a.lathe("Pedestal", ped, "pkx_granite", seg=28)
        # water surfaces: separate, non-colliding, each a hair into the wall it meets
        [a.lathe("Water", [(0, 1.7), (9.4, 1.7), (9.4, 1.76), (0, 1.76)], "pkx_water", seg=36, keep=True),
             a.lathe("WaterBowl1", [(0, 4.84), (3.36, 4.84), (3.36, 4.9), (0, 4.9)], "pkx_water", seg=28,
                     keep=True),
             a.lathe("WaterBowl2", [(0, 7.46), (1.66, 7.46), (1.66, 7.52), (0, 7.52)], "pkx_water", seg=28,
                     keep=True)]
        no_collide(a, "Water", "WaterBowl1", "WaterBowl2")
        a.rec["notes"] = ("Round granite fountain, 21 across, rim 2.25 high x 1.2 wide with a moulded coping; two-tier "
                          "pedestal, top 10.5 (finial spout). Pivot = bottom centre, set it on the plaza top. Water "
                          "parts are separate and non-colliding: FountainBasin14_Water (pool, top 1.76), "
                          "_WaterBowl1 (lower bowl, top 4.9), _WaterBowl2 (upper bowl, top 7.52); swatch pkx_water "
                          "is 0.35 transparent with 0.15 reflectance. Hull collision on the stone.")


# ------------------------------------------------------------------ boulders
def boulder(lib, name, W, H, D, seed):
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    lobes = [(rand_unit(rng), rng.uniform(0.08, 0.17), rng.uniform(2.0, 4.0)) for _ in range(6)]
    ph = [rng.uniform(0, 6.28) for _ in range(6)]
    shear = (rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12))
    spin = (Matrix.Rotation(rng.uniform(0, 1.5), 3, "Z") @ Matrix.Rotation(rng.uniform(-0.3, 0.3), 3, "X")
            @ Matrix.Rotation(rng.uniform(-0.3, 0.3), 3, "Y"))
    for v in bm.verts:
        v.co = spin @ v.co
        d = v.co.normalized()
        # rounded block: halfway between the cube and the sphere, so the sides stand up and the top is broad
        base = v.co * 0.2 + d * 0.84
        r = 1.0 + sum(amp * max(0.0, d.dot(c)) ** k for c, amp, k in lobes)
        r += 0.03 * math.sin(5 * d.x + ph[0]) * math.sin(4 * d.y + ph[1]) + 0.02 * math.sin(7 * d.z + ph[2])
        p = base * r
        if p.z > 0.55:   # broad, slightly flattened crown
            p.z = 0.55 + (p.z - 0.55) * 0.55
        p.z += shear[0] * p.x + shear[1] * p.y
        v.co = Vector((p.x * W / 2, p.y * D / 2, p.z * H * 0.8))
    # split faces: flat planes knocked off the lumps, so it reads as broken granite, not a pillow
    for _ in range(11):
        d = rand_unit(rng)
        d.z = abs(d.z) * 0.9 - 0.1
        d.normalize()
        reach = max(v.co.dot(d) for v in bm.verts) * rng.uniform(0.76, 0.9)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=d * reach, plane_no=d,
                               clear_outer=True)
        bmesh.ops.holes_fill(bm, edges=bm.edges[:], sides=200)
    zmax = max(v.co.z for v in bm.verts)
    zcut = zmax - H
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, zcut),
                           plane_no=(0, 0, 1), clear_inner=True)
    bmesh.ops.holes_fill(bm, edges=bm.edges[:], sides=200)
    for v in bm.verts:
        v.co.z -= zcut
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    sx, sy = W / (max(xs) - min(xs)), D / (max(ys) - min(ys))
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    for v in bm.verts:
        v.co.x = (v.co.x - cx) * sx
        v.co.y = (v.co.y - cy) * sy
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    nrm = [v.normal.copy() for v in bm.verts]
    for i, v in enumerate(bm.verts):
        if v.co.z < 0.01:   # flat base: let the bottom ring keep a side-facing normal
            nrm[i] = Vector((v.normal.x, v.normal.y, 0)).normalized() if v.normal.xy.length > 0.1 else v.normal
    idx = bm.verts.layers.int.new("oi")
    for i, v in enumerate(bm.verts):
        v[idx] = i

    def group(f):
        c = f.calc_center_median()
        n = f.normal
        if n.z < -0.15 or c.z < 0.12 * H:
            return "pkx_boulder_dk"
        lich = math.sin(5.3 * c.x / W + ph[3]) + math.sin(4.9 * c.y / D + ph[4]) + math.sin(6.1 * c.z / H + ph[5])
        if n.z > 0.55 and lich > 0.9:
            return "pkx_lichen"
        return "pkx_boulder"
    bm.faces.index_update()
    groups = {f.index: group(f) for f in bm.faces}
    with lib.asset(name, category="Landscape", collision="Hull",
                   notes=f"Rounded granite shore boulder ~{W:g} x {D:g} x {H:g} (W x D x H), lichen on the upper "
                         f"faces, darker underside. Flat cut base, pivot bottom centre: sink ~20% ({0.2 * H:.2f}) "
                         f"into the ground or shore. Rotate freely. Hull collision.") as a:
        for sw in ("pkx_boulder", "pkx_lichen", "pkx_boulder_dk"):
            b2 = bm.copy()
            b2.faces.index_update()
            gone = [f for f in b2.faces if groups[f.index] != sw]
            bmesh.ops.delete(b2, geom=gone, context="FACES")
            if not b2.faces:
                b2.free()
                continue
            lay = b2.verts.layers.int.get("oi")
            nl = [nrm[v[lay]] for v in b2.verts]
            a._finish(f"Rock{sw}", b2, sw, recalc=False, smooth=False)
    bm.free()


# ------------------------------------------------------------------ CattailClump
def cattails(lib, name="CattailClump", seed=21):
    rng = random.Random(seed)
    cards, sol = Cards(), Solids()
    clumps = [((-1.5, -0.6), 1.0), ((0.9, -0.9), 0.9), ((0.2, 0.9), 1.0), ((-0.6, 0.1), 0.8), ((1.9, 0.6), 0.7)]
    nb = 0
    for (cx, cy), s in clumps:
        n = int(21 * s)
        for i in range(n):
            ang = i * 2.39996 + rng.uniform(-0.3, 0.3)
            rr = 0.45 * s * math.sqrt((i + 0.5) / n)
            tilt = 0.04 + 0.22 * (rr / (0.45 * s)) + rng.uniform(0, 0.08)
            d = Vector((math.cos(ang) * math.sin(tilt), math.sin(ang) * math.sin(tilt), math.cos(tilt)))
            base = Vector((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr, 0.1))
            L = rng.uniform(3.4, 5.4) * (1.05 - 0.25 * tilt)
            sw = rng.choice(("pkx_reed", "pkx_reed", "leaf", "leaf_lt"))
            if rng.random() < 0.12:
                sw = "pkx_reed_dry"
            blade(cards, sw, base, d, L, 0.14, 0.12 + tilt * 0.6, 4, rng, twist=rng.uniform(-0.5, 0.5))
            nb += 1
    # stalks with seed heads (the clump's tallest feature), a thin spike above each head
    heads = 0
    for (cx, cy), s in clumps:
        for k in range(3 if s >= 0.9 else 2):
            ang = rng.uniform(0, math.tau)
            foot = Vector((cx + 0.2 * math.cos(ang), cy + 0.2 * math.sin(ang), 0.1))
            Hs = rng.uniform(4.6, 6.0)
            lean = Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0))
            pts = [foot + lean * (t * t) + Vector((0, 0, Hs * t)) for t in (0.0, 0.45, 0.8, 1.0)]
            add_tube(sol.get("pkx_reed"), pts, [0.04, 0.035, 0.03, 0.012], 5, base_cap_drop=0.0)
            top = pts[-1]
            dirn = (pts[-1] - pts[-2]).normalized()
            hl = rng.uniform(0.7, 0.95)
            h0 = top - dirn * (hl + 0.45)
            hp = [h0 + dirn * (hl * t) for t in (0.0, 0.08, 0.25, 0.6, 0.9, 1.0)]
            add_tube(sol.get("pkx_cattail"), hp, [0.035, 0.09, 0.11, 0.11, 0.09, 0.04], 7, base_cap_drop=0.2)
            heads += 1
    with lib.asset(name, category="Plants", collision="Box",
                   notes="Cattail / reed clump ~6 x 4.5, stalks 4.6-6 tall with brown seed heads, narrow flat leaves. "
                         "Grows from the pond bottom: pivot bottom centre on the bottom, about 1.3 under the water "
                         "surface. Every part non-colliding (CanCollide false, leaves DoubleSided).") as a:
        for k, ((cx, cy), s) in enumerate(clumps):   # root crowns in the mud: leaves and stalks grow out of them
            a.lathe(f"Crown{k}", [(0, 0), (0.62 * s, 0), (0.5 * s, 0.16), (0.25 * s, 0.3), (0, 0.33)], "pkx_mud_lt",
                    seg=8, loc=(cx, cy, 0))
        sol.finish(a, prefix="Stalk", collide=False, sharp=None)
        cards.finish(a, prefix="Leaves")
    print(f"CattailClump: {nb} blades, {heads} heads")


# ------------------------------------------------------------------ LilyPadCluster
def lily_pads(lib, name="LilyPadCluster", seed=5):
    rng = random.Random(seed)
    pads = [((0.0, 0.0), 0.75), ((1.18, 0.6), 0.56), ((-1.05, 0.82), 0.5), ((0.82, -1.05), 0.46),
            ((-0.95, -0.92), 0.38)]
    with lib.asset(name, category="Plants", collision="Box",
                   notes="5 notched lily pads + one water lily, ~3.3 across, 0.03 thick pads. Floats: pivot bottom "
                         "centre on the water surface. All parts non-colliding.") as a:
        for i, ((cx, cy), r) in enumerate(pads):
            rot = rng.uniform(0, math.tau)
            notch = R(14)
            n = 14
            pts = [(cx, cy)]
            for k in range(n + 1):
                t = notch + (math.tau - 2 * notch) * k / n
                rr = r * (1 + 0.04 * math.sin(3 * t + i))
                pts.append((cx + rr * math.cos(t + rot), cy + rr * math.sin(t + rot)))
            prism(a, f"Pad{i}", [pts], 0.0, 0.03, "z", "pkx_lily" if i % 2 == 0 else "pkx_lily_dk", bev=0)
        # flower beside the big pad: two rings of cupped pointed petals round a yellow centre
        fc = Vector((0.5, 0.45, 0.0))
        sol = Solids()
        for ring, (npet, L, W, lift, sw) in enumerate(((8, 0.34, 0.13, 0.55, "fl_wht"), (6, 0.26, 0.11, 1.0,
                                                                                         "pkx_lily_pink"))):
            for k in range(npet):
                t = math.tau * k / npet + ring * 0.4
                out = Vector((math.cos(t), math.sin(t), 0))
                side = Vector((-math.sin(t), math.cos(t), 0))
                d = (out * math.cos(lift) + UP * math.sin(lift)).normalized()
                b = fc + Vector((0, 0, 0.04 + 0.03 * ring)) + out * 0.04
                m = b + d * L * 0.5 + UP * 0.03
                tip = b + d * L + UP * 0.02
                # cupped petal with a little thickness (closed, so it shades the same from every side)
                top = [b, m + side * W / 2, tip, m - side * W / 2, m + UP * -0.015]
                bm = sol.get(sw)
                vt = [bm.verts.new(p) for p in top]
                vb = [bm.verts.new(p - d.cross(side).normalized() * 0.018 * (1 if d.cross(side).z < 0 else -1))
                      for p in top]
                for f in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)):
                    bm.faces.new([vt[j] for j in f])
                    bm.faces.new([vb[j] for j in reversed(f)])
                for j in range(4):
                    j2 = (j + 1) % 4
                    bm.faces.new((vt[j2], vt[j], vb[j], vb[j2]))
        for sw, bm in sol.bm.items():
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        sol.finish(a, prefix="Flower", collide=False)
        a.lathe("FlowerCentre", [(0, 0.0), (0.09, 0.0), (0.1, 0.1), (0.07, 0.14), (0, 0.15)], "fl_yel", seg=8,
                loc=fc)
        no_collide(a)


# ------------------------------------------------------------------ ducks
def loft_rings(bm, secs, seg=10):
    """secs = [(y, zc, rx, rz)] from tail to front; closed at both ends."""
    rings = [[bm.verts.new((rx * math.cos(math.tau * i / seg), y, zc + rz * math.sin(math.tau * i / seg)))
              for i in range(seg)] for y, zc, rx, rz in secs]
    for p, q in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((p[i], p[j], q[j], q[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1][::-1])


def duck(lib, name, body, chest, head, wing, bill, ring=None):
    """Floating duck about 2.2 long, facing -Y (the library front)."""
    sol = Solids()
    loft_rings(sol.get(body), [(1.15, 0.78, 0.04, 0.03), (0.85, 0.55, 0.28, 0.2), (0.4, 0.42, 0.52, 0.4),
                               (-0.1, 0.42, 0.56, 0.42), (-0.45, 0.45, 0.46, 0.38), (-0.75, 0.5, 0.2, 0.2)])
    loft_rings(sol.get(chest), [(-0.3, 0.44, 0.45, 0.34), (-0.62, 0.48, 0.38, 0.32), (-0.82, 0.55, 0.16, 0.16)])
    add_tube(sol.get(head), [Vector((0, -0.55, 0.6)), Vector((0, -0.7, 0.95)), Vector((0, -0.74, 1.2))],
             [0.22, 0.16, 0.17], 8, base_cap_drop=0.05)
    loft_rings(sol.get(head), [(-0.48, 1.28, 0.08, 0.08), (-0.6, 1.3, 0.23, 0.22), (-0.82, 1.3, 0.25, 0.23),
                               (-1.0, 1.25, 0.15, 0.15)], 9)
    loft_rings(sol.get(bill), [(-0.92, 1.21, 0.13, 0.09), (-1.14, 1.16, 0.12, 0.055), (-1.34, 1.15, 0.09, 0.03)], 8)
    if ring:
        add_tube(sol.get(ring), [Vector((0, -0.66, 0.86)), Vector((0, -0.69, 0.94))], [0.18, 0.18], 8,
                 base_cap_drop=0.0)
    for sx in (-1, 1):
        secs = [(0.95, 0.66, 0.03, 0.03), (0.5, 0.56, 0.09, 0.2), (0.0, 0.55, 0.11, 0.25), (-0.38, 0.55, 0.07, 0.16)]
        wbm = bmesh.new()
        loft_rings(wbm, secs, 8)
        for v in wbm.verts:
            v.co.x += sx * (0.49 - 0.22 * max(0.0, v.co.y - 0.3))
        me = bpy.data.meshes.new("w")
        wbm.to_mesh(me)
        wbm.free()
        sol.get(wing).from_mesh(me)
        bpy.data.meshes.remove(me)
        loft_rings_eye = sol.get("black")
        add_tube(loft_rings_eye, [Vector((sx * 0.19, -0.86, 1.36)), Vector((sx * 0.25, -0.87, 1.36))],
                 [0.045, 0.035], 6, base_cap_drop=0.0)
    for bm in sol.bm.values():
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    with lib.asset(name, category="Yard", collision="Box",
                   notes="Floating duck ~2.6 long, facing the front. Pivot bottom centre: put it 0.15 below the "
                         "water surface. Non-colliding.") as a:
        sol.finish(a, prefix="Duck", collide=False, sharp=50)


# ------------------------------------------------------------------ DuckHouseA
def duck_house(lib, name="DuckHouseA"):
    with lib.asset(name, category="Yard", collision="Box", notes="") as a:
        fz = 4.5                        # house floor
        hx, y0, y1 = 2.25, -1.4, 2.35   # 4.5 wide x 3.75 deep
        ez, rz = fz + 2.1, fz + 3.3     # eaves, ridge
        # post (4x4) and knee braces under the platform
        a.rbox("Post", (-0.26, -0.26 + 0.5, 0.0), (0.26, 0.26 + 0.5, fz - 0.25), "wood_dk", bev=0.05)
        for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            beam(a, f"Brace{sx}{sy}", (sx * 0.2, 0.5 + sy * 0.2, fz - 1.6),
                 (sx * 1.5, 0.5 + sy * 1.5, fz - 0.32), 0.18, 0.22, "wood_dk", bev=0.03)
        # platform: joists + deck boards, porch landing in front of the door
        for x in (-1.6, 0.0, 1.6):
            a.rbox(f"Joist{int(x * 10)}", (x - 0.12, -2.35, fz - 0.42), (x + 0.12, 2.75, fz - 0.15), "wood_dk",
                   bev=0.03)
        nb = 7
        for i in range(nb):
            yy = -2.45 + i * 5.2 / nb
            a.rbox(f"Deck{i}", (-2.75, yy + 0.02, fz - 0.17), (2.75, yy + 5.2 / nb - 0.02, fz + 0.01), "board",
                   bev=0.03)
        # house: front wall with a round door, dark interior plug, body behind
        gable = [(-hx, fz), (hx, fz), (hx, ez), (0, rz), (-hx, ez)]
        door_c, door_r = (0.0, fz + 1.05), 0.62
        hole = [(door_c[0] + door_r * math.cos(math.tau * k / 20), door_c[1] + door_r * math.sin(math.tau * k / 20))
                for k in range(20)][::-1]
        prism(a, "FrontWall", [gable, hole], y0, y0 + 0.16, "y", "board", bev=0.03)
        inner = [(-hx + 0.2, fz + 0.02), (hx - 0.2, fz + 0.02), (hx - 0.2, ez - 0.05), (0, rz - 0.3),
                 (-hx + 0.2, ez - 0.05)]
        prism(a, "Inside", [inner], y0 + 0.14, y0 + 0.5, "y", "black", bev=0)
        prism(a, "Body", [gable], y0 + 0.48, y1, "y", "board", bev=0.04)
        ring_y(a, "DoorTrim", Vector((door_c[0], y0 + 0.02, door_c[1])), door_r - 0.02, door_r + 0.14, 0.07,
               "board_dk")
        # perch dowel under the door
        a.tube("Perch", (0.0, y0 + 0.05, fz + 0.28), (0.0, y0 - 0.55, fz + 0.28), 0.05, 0.05, "board_dk", seg=8)
        # lap siding on the sides, corner boards
        for s in (-1, 1):
            for j in range(5):
                z = fz + 0.08 + j * 0.41
                a.rbox(f"Lap{s}{j}", (s * hx - 0.04, y0 + 0.2, z), (s * hx + 0.04, y1 - 0.15, z + 0.37), "board",
                       bev=0.02, rot=(0, R(-4 * s), 0))
            for yy in (y0, y1 - 0.18):
                a.rbox(f"Corner{s}{int(yy * 10)}", (s * hx - 0.1 - (0 if s > 0 else 0.0), yy - 0.02, fz),
                       (s * hx + 0.1, yy + 0.2, ez), "board_dk", bev=0.03)
        # gable trim boards on the front
        th = math.atan2(rz - ez, hx)
        for s in (-1, 1):
            beam(a, f"Barge{s}", (s * (hx + 0.32), y0 - 0.06, ez - 0.16), (0, y0 - 0.06, rz + 0.06), 0.12, 0.2,
                 "board_dk", bev=0.03)
        # roof: two shingled panels with an overhang, ridge cap
        t = 0.14
        Ls = math.hypot(hx, rz - ez) + 0.42
        u = Vector((math.cos(th), 0, -math.sin(th)))
        nrm = Vector((math.sin(th), 0, math.cos(th)))
        for s in (-1, 1):
            us = Vector((s * u.x, 0, u.z))
            ns = Vector((s * nrm.x, 0, nrm.z))
            ridge = Vector((0, (y0 + y1) / 2, rz))
            c = ridge + us * (Ls / 2) + ns * (t / 2)
            ob = a.rbox(f"Roof{s}", (-Ls / 2, -(y1 - y0) / 2 - 0.4, -t / 2), (Ls / 2, (y1 - y0) / 2 + 0.4, t / 2),
                        "shingle_br", bev=0.03)
            ob.location = c
            ob.rotation_euler = (0, s * th, 0)
            for k in range(2):   # shingle course steps
                cc = ridge + us * (0.75 + k * 0.95) + ns * (t + 0.03)
                sh = a.rbox(f"Course{s}{k}", (-0.36, -(y1 - y0) / 2 - 0.4, -0.04),
                            (0.36, (y1 - y0) / 2 + 0.4, 0.04), "shingle_br", bev=0.02)
                sh.location = cc
                sh.rotation_euler = (0, s * th + s * R(3), 0)
        a.tube("Ridge", (0, y0 - 0.45, rz + 0.12), (0, y1 + 0.45, rz + 0.12), 0.13, 0.13, "board_dk", seg=8)
        # ramp: plank from the porch edge down into the water, cleats, a stake to the pond bottom
        r0 = Vector((0, -2.4, fz - 0.05))
        r1 = Vector((0, -6.3, 0.95))
        beam(a, "Ramp", r0, r1, 1.1, 0.12, "board", bev=0.03, keep=False)
        dirn = (r1 - r0).normalized()
        nr = Vector((0, -dirn.z, dirn.y))
        if nr.z < 0:
            nr = -nr
        for k in range(5):
            p = r0 + dirn * (0.55 + k * 1.0) + nr * 0.09
            beam(a, f"Cleat{k}", p - Vector((0.5, 0, 0)), p + Vector((0.5, 0, 0)), 0.1, 0.08, "board_dk", bev=0.02)
        stake_top = r1 - dirn * 0.25
        a.rbox("Stake", (-0.13, stake_top.y - 0.13, 0.0), (0.13, stake_top.y + 0.13, stake_top.z), "wood_dk",
               bev=0.03)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (f"Cedar duck house on a post: house {2 * hx:g} wide x {y1 - y0:g} deep, floor {fz:g} above "
                          f"the pivot, round door on the front (-Y). Pivot = bottom of the post/stake on the pond "
                          f"bottom (~1.3 under the water surface). The ramp runs down the front into the water and "
                          f"rests on a stake. Box collision. Size {hi.x - lo.x:.2f} x {hi.y - lo.y:.2f} x "
                          f"{hi.z - lo.z:.2f}.")


# ------------------------------------------------------------------ TyreRutDecal
def tyre_rut(lib, name="TyreRutDecal", seed=3):
    rng = random.Random(seed)
    L, ny, xs = 19.5, 48, (-0.6, -0.3, 0.0, 0.3, 0.6)
    bm = bmesh.new()
    rows = []
    ph = [rng.uniform(0, 6.28) for _ in range(4)]
    for j in range(ny + 1):
        y = -L / 2 + L * j / ny
        end = j in (0, ny)
        wob = 1 + 0.1 * math.sin(y * 0.9 + ph[0]) + 0.06 * math.sin(y * 2.3 + ph[1])
        off = 0.05 * math.sin(y * 0.4 + ph[2])
        taper = min(1.0, (min(j, ny - j) + 0.6) / 2.0)
        row = []
        for i, x in enumerate(xs):
            edge = i in (0, 4)
            xx = off + x * wob * (0.6 + 0.4 * taper) + (rng.uniform(-0.05, 0.05) if edge else 0)
            yy = y + (0.14 * abs(x) / 0.3 if not edge and not end else 0) + (rng.uniform(-0.12, 0.12) if edge else 0)
            if edge or end:
                z = 0.0
            else:
                z = (0.046 if j % 2 == 0 else 0.026) * (1.0 if i != 2 else 0.85)
            row.append(bm.verts.new((xx, yy, z)))
        rows.append(row)
    for j in range(ny):
        for i in range(4):
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    loop = [rows[j][4] for j in range(ny + 1)] + rows[ny][3:0:-1] + [rows[j][0] for j in range(ny, -1, -1)] + \
        rows[0][1:4]
    bm.faces.new(loop)
    with lib.asset(name, category="Landscape", collision="Box",
                   notes="Muddy tyre rut 1.2 x 19.5 (length along the asset's Y, front/back = the rut ends), at most "
                         "0.05 thick: wet mud strip with a chevron tread and churned grass / mud clods at the edges. "
                         "Pivot bottom centre: lay it on the turf top. Non-colliding.") as a:
        a._finish("Mud", bm, "pkx_mud", sharp=50)
        # churned edge clods: low irregular pyramids (grass tufts and mud lumps)
        for k in range(18):
            s = -1 if k % 2 else 1
            y = -L / 2 + 0.8 + (L - 1.6) * (k + rng.uniform(0, 0.6)) / 18
            x = s * (0.62 + rng.uniform(-0.06, 0.04))
            r = rng.uniform(0.12, 0.22)
            h = rng.uniform(0.025, 0.045)
            b = bmesh.new()
            ang0 = rng.uniform(0, 6.28)
            base = [b.verts.new((x + r * math.cos(ang0 + t), y + r * 1.4 * math.sin(ang0 + t), 0.0))
                    for t in (0, 2.1, 4.2)]
            apex = b.verts.new((x, y, h))
            for i in range(3):
                b.faces.new((base[i], base[(i + 1) % 3], apex))
            b.faces.new(base[::-1])
            a._finish(f"Clod{k}", b, "pkx_grass_trod" if k % 3 else "pkx_mud_lt", sharp=60)
        no_collide(a)


# ------------------------------------------------------------------ dumpsters
def dumpster(lib, name, W, body, lid_sw, recycle=False):
    with lib.asset(name, category="Bins", collision="Box", notes="") as a:
        bx = W / 2 - 0.35                     # body half width (fork pockets out to W / 2)
        t = 0.08
        zb, zt = 0.32, 5.55                   # body floor / rim top
        yb, yf, yfb = 2.3, -2.4, -1.1       # back wall, front top edge, front bottom edge

        def yfront(z):
            return yfb + (yf - yfb) * (z - zb) / (zt - zb)
        # side plates (trapezoids), back, sloped front, floor
        side = [(yfb, zb), (yb, zb), (yb, zt), (yf, zt)]
        for s in (-1, 1):
            prism(a, f"Side{s}", [side], s * bx - (t if s > 0 else 0), s * bx + (0 if s > 0 else t), "x", body,
                  bev=0.04)
        a.rbox("Back", (-bx, yb - t, zb), (bx, yb, zt), body, bev=0.04)
        prism(a, "Front", [[(yfb, zb), (yfb + t, zb), (yf + t, zt), (yf, zt)]], -bx, bx, "x", body, bev=0.04)
        a.rbox("Floor", (-bx + 0.02, yfb + 0.05, zb - 0.08), (bx - 0.02, yb - 0.02, zb + 0.06), body, bev=0.03)
        # skids (channels) under the floor
        for s in (-1, 1):
            a.rbox(f"Skid{s}", (s * (bx - 0.6) - 0.22, yfb + 0.1, 0.0), (s * (bx - 0.6) + 0.22, yb - 0.05, zb - 0.04),
                   body, bev=0.04)
        # top rim channel all round, welded on the outside
        rw, rz0 = 0.16, zt - 0.26
        a.rbox("RimB", (-bx - 0.06, yb - 0.04, rz0), (bx + 0.06, yb + rw, zt + 0.04), body, bev=0.04)
        prism(a, "RimF", [[(yfront(rz0) - rw, rz0), (yfront(rz0) + 0.04, rz0), (yf + 0.04, zt + 0.04),
                           (yf - rw, zt + 0.04)]], -bx - 0.06, bx + 0.06, "x", body, bev=0.04)
        for s in (-1, 1):
            x0, x1 = s * (bx - 0.04), s * (bx + rw)
            a.rbox(f"RimS{s}", (min(x0, x1), yf - rw + 0.02, rz0), (max(x0, x1), yb + rw, zt + 0.04), body, bev=0.04)
        # stiffener ribs: sides and back at mid height, a band across the sloped front
        zr = 2.4
        for s in (-1, 1):
            a.rbox(f"RibS{s}", (s * bx - 0.07 if s > 0 else -bx - 0.07, yfront(zr) + 0.15, zr),
                   (s * bx + 0.07 if s > 0 else -bx + 0.07, yb - 0.1, zr + 0.22), body, bev=0.03)
        a.rbox("RibB", (-bx + 0.15, yb - 0.02, zr), (bx - 0.15, yb + 0.08, zr + 0.22), body, bev=0.03)
        L = math.hypot(yf - yfb, zt - zb)
        beta = math.atan2(yfb - yf, zt - zb)            # front plate lean from vertical
        dn = Vector((0, -math.cos(beta), -math.sin(beta)))  # outward normal of the front plate (-Y, a little down)
        up = Vector((0, -(yfb - yf), zt - zb)).normalized()   # up the plate
        for k, zz in enumerate((1.6, 3.6)):
            c = Vector((0, yfront(zz), zz)) + dn * 0.04
            ob = a.rbox(f"RibF{k}", (-bx + 0.15, -0.05, -0.11), (bx - 0.15, 0.05, 0.11), body, bev=0.03)
            ob.location = c
            ob.rotation_euler = (beta, 0, 0)
        # corner posts (back) and front corner angles
        for s in (-1, 1):
            a.rbox(f"PostB{s}", (s * bx - 0.12, yb - 0.12, zb - 0.05), (s * bx + 0.12, yb + 0.12, zt), body, bev=0.04)
            beam(a, f"PostF{s}", (s * bx, yfb - 0.02, zb - 0.02), (s * bx, yf - 0.02, zt), 0.22, 0.2, body, bev=0.04)
        # fork pockets on both sides: sleeves along Y with dark open ends and welded brackets
        pz0, pz1 = 3.2, 3.85
        py0, py1 = yfront(pz1) + 0.15, yb - 0.1
        for s in (-1, 1):
            xa, xb = s * (bx - 0.02), s * (W / 2)
            lo_x, hi_x = min(xa, xb), max(xa, xb)
            a.rbox(f"Pocket{s}", (lo_x, py0, pz0), (hi_x, py1, pz1), body, bev=0.05)
            for yy, d in ((py0, -1), (py1, 1)):
                a.rbox(f"PocketHole{s}{d}", (lo_x + 0.07, yy - 0.015, pz0 + 0.09), (hi_x - 0.07, yy + 0.015, pz1 - 0.09),
                       "black", bev=0.01)
            for yy in (py0 + 0.6, py1 - 0.6):
                a.rbox(f"Gusset{s}{int(yy * 10)}", (lo_x + 0.04, yy - 0.06, pz0 - 0.45), (hi_x - 0.06, yy + 0.06, pz0),
                       body, bev=0.02)
        # hinge bar at the back with welded brackets
        hy, hz = yb + 0.16, zt + 0.17
        a.tube("HingeBar", (-bx - 0.02, hy, hz), (bx + 0.02, hy, hz), 0.06, 0.06, "steel_dk", seg=10)
        for x in (-bx + 0.3, -0.12, 0.12, bx - 0.3):
            a.rbox(f"HingeBrk{int(x * 10)}", (x - 0.06, yb, zt - 0.1), (x + 0.06, hy + 0.1, hz + 0.08), body, bev=0.02)
        # plastic lids: slab resting on the rim, front skirt, three ribs, hinge knuckles round the bar
        lw = bx + 0.1
        for side_, sx in (("L", -1), ("R", 1)):
            x0, x1 = sorted((sx * 0.06, sx * lw))
            parts = [a.rbox(f"Lid{side_}", (x0, yf - 0.14, zt + 0.02), (x1, hy - 0.05, zt + 0.24), lid_sw, bev=0.06,
                            seg=2, keep=True)]
            parts.append(a.rbox(f"LidSkirt{side_}", (x0 + 0.02, yf - 0.2, zt - 0.2), (x1 - 0.02, yf - 0.08, zt + 0.2),
                                lid_sw, bev=0.04, keep=True))
            for k in range(3):
                rx = x0 + (x1 - x0) * (k + 0.5) / 3
                parts.append(a.rbox(f"LidRib{side_}{k}", (rx - 0.09, yf + 0.15, zt + 0.15),
                                    (rx + 0.09, hy - 0.35, zt + 0.42), lid_sw, bev=0.05, keep=True))
            parts.append(a.rbox(f"LidGrip{side_}", (x0 + (x1 - x0) * 0.3, yf - 0.24, zt + 0.0),
                                (x1 - (x1 - x0) * 0.3, yf - 0.12, zt + 0.12), lid_sw, bev=0.04, keep=True))
            for k, xx in enumerate((x0 + 0.5, x1 - 0.5)):
                parts.append(a.tube(f"Knuckle{side_}{k}", (xx - 0.3, hy, hz), (xx + 0.3, hy, hz), 0.13, 0.13,
                                    lid_sw, seg=10, keep=True))
                parts.append(a.rbox(f"KnArm{side_}{k}", (xx - 0.25, hy - 0.4, zt + 0.08), (xx + 0.25, hy, hz + 0.05),
                                    lid_sw, bev=0.03, keep=True))
            join_parts(a, parts)
        # wear: irregular worn-paint / rust patches at the bottom edges, a scuff on the rim
        X = Vector((1, 0, 0))
        MF = Matrix(((1, -dn.x, up.x, 0), (0, -dn.y, up.y, 0), (0, -dn.z, up.z, 0), (0, 0, 0, 1)))
        for k, (xx, v, rx, rz) in enumerate(((-bx * 0.62, 0.38, 0.55, 0.26), (bx * 0.5, 0.48, 0.3, 0.36),
                                             (bx * 0.15, 4.75, 0.22, 0.14))):
            Mk = Matrix.Translation(Vector((0, yfb, zb)) + up * v) @ MF
            prism(a, f"RustF{k}", [blob(xx, 0.0, rx, rz, 40 + k)], -0.012, 0.03, "y", "pkx_rust", bev=0, M=Mk)
        for k, (s_, yy, zz, ry, rz) in enumerate(((-1, 1.0, zb + 0.3, 0.5, 0.3), (1, 1.7, zb + 0.35, 0.35, 0.4))):
            prism(a, f"RustS{k}", [blob(yy, zz, ry, rz, 50 + k)], s_ * (bx - 0.03), s_ * (bx + 0.012), "x",
                  "pkx_rust", bev=0)
        prism(a, "RustB", [blob(-bx * 0.4, zb + 0.25, 0.6, 0.25, 60)], yb - 0.03, yb + 0.012, "y", "pkx_rust", bev=0)
        a.lathe("Drain", [(0, 0), (0.14, 0), (0.14, 0.08), (0.1, 0.12), (0, 0.12)], "steel_dk", seg=10,
                loc=(bx, 0.9, zb + 0.25), rot=(0, R(90), 0))
        if recycle:   # simple original recycling mark: three arrows chasing round a triangle, white
            cz = 2.6
            C = Vector((0, yfront(cz), cz)) + dn * 0.0
            M = Matrix(((X.x, -dn.x, up.x, C.x), (X.y, -dn.y, up.y, C.y), (X.z, -dn.z, up.z, C.z), (0, 0, 0, 1)))
            arrow = [(-0.36, -0.07), (0.16, -0.07), (0.16, -0.18), (0.44, 0.0), (0.16, 0.18), (0.16, 0.07),
                     (-0.36, 0.07)]
            for k in range(3):
                th = R(90 + 120 * k)
                nrm2 = (math.cos(th), math.sin(th))
                mid = (0.34 * nrm2[0], 0.34 * nrm2[1])
                dx, dz = nrm2[1], -nrm2[0]   # clockwise tangent
                pts = [(mid[0] + u * dx - v * dz, mid[1] + u * dz + v * dx) for u, v in arrow]
                prism(a, f"Mark{k}", [pts], -0.03, 0.01, "y", "paint_w", bev=0.01, M=M)
        no_collide(a, "LidL", "LidR", "HingeBar")
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        cy = (lo.y + hi.y) / 2
        a.rec["notes"] = (f"{'Blue recycling' if recycle else 'Green 2-yard'} front-load dumpster, {hi.x - lo.x:.2f} x "
                          f"{hi.y - lo.y:.2f} x {hi.z - lo.z:.2f}, sloped front (-Y), fork pockets on the sides. "
                          f"Disposal bin: players empty trash and leaf bags into it. Lids = {name}_LidL / {name}_LidR "
                          f"(black plastic, non-colliding, move): hinge line along X at y = {hy - cy:+.2f} (back, "
                          f"+Y), z = {hz:.2f} above the pivot; open by rotating each lid about that line so its front "
                          f"edge lifts, up to ~200 deg (flipped over the back). Body collision Box.")


# ------------------------------------------------------------------ LeafBagPile
def leaf_bag(a, i, M, H=2.7):
    secs = [RR(0.88, 0.64, 0.12, 0.0), RR(0.94, 0.7, 0.2, 0.08), RR(1.0, 0.77, 0.3, 0.9), RR(0.99, 0.75, 0.28, 1.8),
            RR(0.96, 0.7, 0.24, H - 0.25), RR(0.93, 0.6, 0.2, H - 0.06), RR(0.86, 0.48, 0.14, H)]
    loft(a, f"Bag{i}", secs, "kraft", k=3, cap0=True, cap1=True, M=M)
    # folded-down top: a rolled fold across the bag, the flap lying over the top and turned down the front
    place(a.tube(f"Roll{i}", (-0.9, 0.12, H + 0.02), (0.9, 0.12, H + 0.02), 0.13, 0.13, "kraft", seg=8, cap_round=0.5),
          M)
    place(a.rbox(f"Flap{i}", (-0.9, -0.33, -0.03), (0.9, 0.33, 0.03), "kraft", bev=0.02, rot=(R(6), 0, 0)),
          M @ Matrix.Translation((0, -0.22, H + 0.02)))
    place(a.rbox(f"FlapLip{i}", (-0.9, -0.6, H - 0.32), (0.9, -0.53, H + 0.02), "kraft", bev=0.02), M)
    place(a.rbox(f"Print{i}", (-0.62, -0.795, 0.75), (0.62, -0.73, 1.75), "pkx_print", bev=0.01), M)
    for s in (-1, 1):
        place(a.rbox(f"Crease{i}{s}", (s * 1.0 - 0.03, -0.35, 0.4), (s * 1.0 + 0.02, 0.35, H - 0.4),
                     "cardboard_dk", bev=0), M)


def leaf_bags(lib, name="LeafBagPile", seed=8):
    rng = random.Random(seed)
    with lib.asset(name, category="Clutter", collision="Box", notes="") as a:
        ups = [((-1.45, -2.6), 8, 2.75), ((0.8, -2.85), -14, 2.55), ((-1.25, -0.45), -6, 2.85),
               ((1.2, -0.6), 21, 2.65)]
        for i, ((x, y), yaw, H) in enumerate(ups):
            leaf_bag(a, i, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(R(yaw), 4, "Z"), H)
        # one bag lying down on its broad face, folded top pointing +X
        M = (Matrix.Translation((0.1, 2.3, 0.759)) @ Matrix.Rotation(R(-82), 4, "Z") @ Matrix.Rotation(R(-90), 4, "X")
             @ Matrix.Translation((0, 0, -1.4)))
        leaf_bag(a, 4, M, 2.75)
        # loose leaves on the ground round the pile
        for k in range(10):
            t = rng.uniform(0, math.tau)
            rr = rng.uniform(2.0, 3.0)
            x, y = 1.15 * rr * math.cos(t) * 0.95, rr * math.sin(t) * 1.15
            x = max(-2.8, min(2.8, x))
            y = max(-3.5, min(3.5, y))
            c, sn = math.cos(t * 2), math.sin(t * 2)
            leaf = [(0.19, 0.0), (0.06, 0.09), (-0.08, 0.1), (-0.17, 0.03), (-0.17, -0.03), (-0.08, -0.1),
                    (0.06, -0.09)]
            prism(a, f"Leaf{k}", [[(x + u * c - v * sn, y + u * sn + v * c) for u, v in leaf]], 0.0, 0.02, "z",
                  "pkx_leaf_org" if k % 2 else "pkx_leaf_brn", bev=0)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        a.rec["notes"] = (f"Pile of 5 full brown paper yard-waste bags (4 standing, 1 lying down, folded tops) with a "
                          f"few loose leaves, {hi.x - lo.x:.2f} x {hi.y - lo.y:.2f} x {hi.z - lo.z:.2f}. Pivot bottom "
                          f"centre on the ground. Box collision.")


if __name__ == "__main__":
    lib = Library("gen_park_features")
    fountain(lib)
    boulder(lib, "BoulderA", 4.2, 3.0, 4.2, 11)
    boulder(lib, "BoulderB", 3.3, 2.25, 3.3, 12)
    boulder(lib, "BoulderC", 2.4, 1.65, 2.4, 13)
    cattails(lib)
    lily_pads(lib)
    duck_house(lib)
    duck(lib, "DuckA", "pkx_duck_grey", "pkx_duck_chest", "pkx_duck_green", "pkx_duck_wing", "pkx_duck_bill",
         ring="pkx_duck_white")
    duck(lib, "DuckB", "pkx_duck_hen", "pkx_duck_hen_dk", "pkx_duck_hen", "pkx_duck_hen_dk", "pkx_duck_bill_dk")
    tyre_rut(lib)
    dumpster(lib, "Dumpster2yd", 9.0, "pkx_dump_green", "black")
    dumpster(lib, "DumpsterRecycleBlue", 6.0, "pkx_dump_blue", "black", recycle=True)
    leaf_bags(lib)
    lib.finish()
