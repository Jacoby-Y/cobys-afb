"""Lighthouse scenery and dressing (Ocean pack): everything seen from the tower, plus wall decor inside it.

Positions are written in STUDIO coordinates (X = plan east, Y = up, Z = towards the sea), converted by B().
Scenery floats on the sea: pivot bottom centre, with WL (the height of the waterline above the pivot) in notes.
Wall decor is bent to the tower's inside radius (RI 16.5): pivot "wall", placed on the wall facing the axis.
LighthouseSurf is shaped from the built rock (out/kit_lighthouse) and placed by its OFFSET line.
Run: blender --background --factory-startup --python generators/gen_lighthouse_scenery.py
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
from lib_common import Library, R, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402

for _n, _v in {
    "rock_wet": ("3B3E3F", 0.7, 0.0, "Slate", 0), "foam": ("EAF5F4", 0.6, 0.0, "SmoothPlastic", 0.08), "shallow": ("5BA3A6", 0.3, 0.0, "SmoothPlastic", 0.55),
    "grass": ("6E8C47", 0.95, 0.0, "SmoothPlastic", 0), "grass_dk": ("55713B", 0.95, 0.0, "SmoothPlastic", 0),
    "cliff": ("B4A890", 0.9, 0.0, "SmoothPlastic", 0), "sand": ("D6C49A", 0.9, 0.0, "SmoothPlastic", 0),
    "roof": ("9A4F40", 0.8, 0.0, "SmoothPlastic", 0), "slate": ("55606A", 0.7, 0.0, "SmoothPlastic", 0),
    "wall_w": ("EFEADD", 0.8, 0.0, "SmoothPlastic", 0), "thrift": ("DB7FA2", 0.8, 0.0, "SmoothPlastic", 0),
    "paper": ("E9DCB9", 0.9, 0.0, "SmoothPlastic", 0), "ink_sea": ("5D8CA3", 0.8, 0.0, "SmoothPlastic", 0),
    "rug_red": ("A5473C", 0.95, 0.0, "Fabric", 0), "rug_blue": ("35506E", 0.95, 0.0, "Fabric", 0),
    "rug_cream": ("D9CBA8", 0.95, 0.0, "Fabric", 0), "galv": ("9BA2A5", 0.45, 0.6, "SmoothPlastic", 0),
    "gull_w": ("F4F4F0", 0.7, 0.0, "SmoothPlastic", 0), "gull_grey": ("8E99A3", 0.7, 0.0, "SmoothPlastic", 0),
    "beak": ("E8B32C", 0.5, 0.0, "SmoothPlastic", 0), "buoy_red": ("C0392B", 0.45, 0.0, "SmoothPlastic", 0),
    "buoy_green": ("2E7D4F", 0.45, 0.0, "SmoothPlastic", 0), "net": ("7C8A6A", 0.95, 0.0, "SmoothPlastic", 0),
    "flame": ("FFD58A", 0.3, 0.0, "Neon", 0), "sail": ("F1EBDA", 0.9, 0.0, "SmoothPlastic", 0),
}.items():
    PALETTE["lighthouse_" + _n] = _v

lib = Library("gen_lighthouse_scenery")
OUT, IN = "LighthouseScenery", "Lighthouse"
RI = 16.48
SOLID = {"LighthouseBin", "LighthouseTelescope", "LighthouseSacks"}
offsets = {}
rng = random.Random(11)


def B(x, y, z):
    return Vector((-x, z, y))


def sw(n):
    return "lighthouse_" + n if ("lighthouse_" + n) in PALETTE else n


def A(name, cat=OUT, collision="Box", notes="", pivot="bottom"):
    return lib.asset("Lighthouse" + name, cat, collision, notes=notes, pivot=pivot)


def add(a, role, bm, swatch, smooth=False, collide=False):
    # coast meshes: a few overhanging triangles would otherwise be holes in the hills
    double = a.name in ("LighthouseHeadland", "LighthouseFarIsland")
    return a._finish(role, bm, sw(swatch), smooth=smooth, collide=collide or a.name in SOLID, double_sided=double)


# ------------------------------------------------------------------ shapes (Studio coordinates)
def box(a, role, swatch, lo, hi, yaw=0, bev=0.0):
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    d = [abs(hi[i] - lo[i]) for i in range(3)]
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((d[0], d[2], d[1], 1)))
    if bev:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bev, min(d) * .4), segments=1, affect="EDGES", profile=.5)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(B(*c)) @ Matrix.Rotation(-R(yaw), 4, "Z"), verts=bm.verts[:])
    return add(a, role, bm, swatch)


def rod(a, role, swatch, p0, p1, r0, r1=None, seg=8, smooth=True):
    p0, p1 = B(*p0), B(*p1)
    r1 = r0 if r1 is None else r1
    d = p1 - p0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r0, radius2=r1, depth=d.length)
    M = Matrix.Translation((p0 + p1) / 2) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return a._finish(role, bm, sw(swatch), smooth=smooth, collide=a.name in SOLID)


def lathe(a, role, swatch, prof, at=(0, 0, 0), seg=16, smooth=True, scale=(1, 1, 1)):
    """(radius, height) profile about the vertical axis through at."""
    bm = bmesh.new()
    rings = [[bm.verts.new(B(at[0] + r * math.cos(math.tau * i / seg) * scale[0], at[1] + y * scale[1],
                              at[2] + r * math.sin(math.tau * i / seg) * scale[2])) for i in range(seg)]
             if r > 1e-6 else [bm.verts.new(B(at[0], at[1] + y * scale[1], at[2]))] for r, y in prof]
    for p, q in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            f = [p[i % len(p)], p[j % len(p)], q[j % len(q)], q[i % len(q)]]
            f = list(dict.fromkeys(f))
            if len(f) > 2:
                bm.faces.new(f)
    return add(a, role, bm, swatch, smooth=smooth)


def blob(a, role, swatch, c, r, sub=2, jag=.18, seed=0, flat_base=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    for v in bm.verts:
        k = 1 + jag * 2 * noise.noise(v.co * 1.7 + Vector((seed, seed * 2, 3)))
        p = v.co * k
        y = c[1] + p.z * r[1]
        if flat_base is not None:
            y = max(y, flat_base)
        v.co = B(c[0] + p.x * r[0], y, c[2] + p.y * r[2])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return add(a, role, bm, swatch, smooth=False)


def plate(a, role, swatch, pts, y0, y1):
    """Outline [(x, z)] extruded from height y0 to y1."""
    bm = bmesh.new()
    lo = [bm.verts.new(B(x, y0, z)) for x, z in pts]
    hi = [bm.verts.new(B(x, y1, z)) for x, z in pts]
    n = len(pts)
    bm.faces.new(lo)
    bm.faces.new(hi[::-1])
    for i in range(n):
        bm.faces.new((lo[i], hi[i], hi[(i + 1) % n], lo[(i + 1) % n]))
    return add(a, role, bm, swatch)


def wall_poly(a, role, swatch, pts, d0, d1):
    """Outline [(u, height)] on a wall (viewed from the room), from depth d0 to d1 off the wall."""
    bm = bmesh.new()
    lo = [bm.verts.new(B(u, y, -d0)) for u, y in pts]
    hi = [bm.verts.new(B(u, y, -d1)) for u, y in pts]
    n = len(pts)
    bm.faces.new(lo)
    bm.faces.new(hi[::-1])
    for i in range(n):
        bm.faces.new((lo[i], hi[i], hi[(i + 1) % n], lo[(i + 1) % n]))
    return add(a, role, bm, swatch)


def ring_foam(a, role, swatch, rin, rout, y, th, n=72, broken=0.0, cx=0, cz=0, seed=0):
    """Ring of foam between rin(ang) and rout(ang); broken > 0 leaves gaps."""
    bm = bmesh.new()
    for i in range(n):
        t0, t1 = math.tau * i / n, math.tau * (i + 1) / n
        if broken and noise.noise(Vector((i * .37, seed, .5))) < broken - .5:
            continue
        q = []
        for t, f in ((t0, rin), (t0, rout), (t1, rout), (t1, rin)):
            r = f(t)
            q.append((cx + r * math.cos(t), cz + r * math.sin(t)))
        lo = [bm.verts.new(B(x, y, z)) for x, z in q]
        hi = [bm.verts.new(B(x, y + th, z)) for x, z in q]
        bm.faces.new(hi)
        for k in (1, 3):   # the two visible rims
            bm.faces.new((lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return add(a, role, bm, swatch)


def loft(a, role, swatch, sections, smooth=False):
    """sections: list of rings of Studio points, all the same length; ends are capped."""
    bm = bmesh.new()
    V = [[bm.verts.new(B(*p)) for p in s] for s in sections]
    n = len(V[0])
    for p, q in zip(V, V[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((p[i], p[j], q[j], q[i]))
    bm.faces.new(V[0][::-1])
    bm.faces.new(V[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return add(a, role, bm, swatch, smooth=smooth)


def bend(a):
    """Wrap a flat wall piece (depth towards -Y blender) onto the inside of the tower."""
    for ob in a.parts:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        xs = [v.co.x for v in bm.verts]
        x = math.floor(min(xs) / .7) * .7 + .7
        while x < max(xs) - .05:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0),
                                   plane_no=(1, 0, 0), dist=1e-4)
            x += .7
        for v in bm.verts:
            w = ob.location + v.co if False else v.co
            t, r = w.x / RI, RI + w.y
            v.co = Vector((r * math.sin(t), r * math.cos(t) - RI, w.z))
        bm.to_mesh(ob.data)
        bm.free()


def keep_offset(name, x, y, z):
    offsets["Lighthouse" + name] = (x, y, z)


# ================================================================== sea
def surf():
    """Foam and shallows hugging the real rock: cast rays at the waterline all round the built rock mesh."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, "..", "out", "kit_lighthouse", "kit_lighthouse.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    rock = [o for o in new if o.type == "MESH" and o.name.startswith("LighthouseRock_")]
    pad = [o for o in rock if o.name.endswith("_Pad")][0]
    lo, hi = bbox([pad])
    shift = (lo + hi) / 2 - Vector((0, (-51.8 - 18.5) / 2, (-3 - 1.08) / 2))
    bm = bmesh.new()
    for o in rock:
        if o is pad or o.name.endswith("_Setts"):
            continue
        me = o.data.copy()
        me.transform(Matrix.Translation(-shift) @ o.matrix_world)
        bm.from_mesh(me)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    for o in new:
        bpy.data.objects.remove(o)
    n = 120
    rad = []
    for i in range(n):
        t = math.tau * i / n
        d = B(math.cos(t), 0, math.sin(t))
        hit = tree.ray_cast(d * 90 + Vector((0, 0, -5.9)), -d)[0]
        rad.append(Vector((hit.x, hit.y)).length if hit else 35.0)
    sm = [max(rad[i], (rad[i - 1] + rad[(i + 1) % n]) / 2) for i in range(n)]

    def r_at(t):
        f = (t % math.tau) / math.tau * n
        i = int(f) % n
        return sm[i] + (sm[(i + 1) % n] - sm[i]) * (f - int(f))

    def wob(k, amp, freq=3.0):
        return lambda t: r_at(t) + k + amp * noise.noise(Vector((math.cos(t) * freq * 4, math.sin(t) * freq * 4, k)))

    with A("Surf", notes="foam and shallows round the rock, waterline at y 0.2") as a:
        ring_foam(a, "Shallow", "shallow", wob(-2, .5), wob(11, 5, 1.2), -6.06, .1, n=n)
        ring_foam(a, "Foam", "foam", wob(-1.2, .3), wob(1.6, 1.8, 4), -6.0, .22, n=n)
        ring_foam(a, "Lace", "foam", wob(3.2, 1.6, 3), wob(4.1, 2.2, 5), -5.99, .1, n=n * 2, broken=.55, seed=2)
        ring_foam(a, "Far", "foam", wob(7.0, 3.0, 2), wob(7.6, 3.2, 3), -5.99, .08, n=n * 2, broken=.68, seed=9)
    lo, hi = bbox(a.rec["objects"])
    keep_offset("Surf", -(lo.x + hi.x) / 2, lo.z, (lo.y + hi.y) / 2)


def stack(name, r, h, seed, grass=False):
    """Sea stack. Waterline 3 above the pivot."""
    rr = random.Random(seed)
    with A(name, notes="WL=3") as a:
        blob(a, "Base", "lighthouse_rock_wet", (0, 1.5, 0), (r * 1.15, 3.4, r), jag=.22, seed=seed, flat_base=0)
        y = 2.0
        rad = r * .85
        while y < h:
            step = min(h - y, rr.uniform(.3, .45) * h) + 1.5
            c = (rr.uniform(-.18, .18) * r, y + step / 2, rr.uniform(-.18, .18) * r)
            blob(a, "Rock", "sea_rock", c, (rad, step * .75, rad * .85), jag=.2, seed=seed + y)
            y += step * .75
            rad *= .76
        if grass:
            blob(a, "Cap", "grass_dk", (0, y - .2, 0), (rad * 1.15, 1.4, rad * 1.05), jag=.15, seed=seed + 5)
        for k in range(5):
            t = k * 1.3 + seed
            blob(a, "Chip", "lighthouse_rock_wet", (math.cos(t) * r * 1.5, 2.8, math.sin(t) * r * 1.4),
                 (r * .22, 1.2, r * .2), sub=1, seed=k, flat_base=1.5)
        ring_foam(a, "Foam", "foam", lambda t: r * .95, lambda t: r * 1.45 + 1.2 * noise.noise(Vector((t * 3, seed, 0))),
                  3.0, .2, n=28)
        ring_foam(a, "Lace", "foam", lambda t: r * 1.75, lambda t: r * 1.92, 3.0, .08, n=48, broken=.6, seed=seed)


def whitecaps():
    with A("Whitecaps", notes="WL=0, 260 x 260 patch of breaking crests") as a:
        bm = bmesh.new()
        for i in range(46):
            x, z = rng.uniform(-130, 130), rng.uniform(-130, 130)
            L, w = rng.uniform(2.5, 8), rng.uniform(.35, .9)
            yaw = R(25 + rng.uniform(-12, 12))
            pts = [(-L / 2, 0), (-L / 4, w * .7), (L / 6, w), (L / 2, 0), (L / 6, w * .25), (-L / 4, -w * .1)]
            q = [(x + u * math.cos(yaw) - v * math.sin(yaw), z + u * math.sin(yaw) + v * math.cos(yaw)) for u, v in pts]
            vs = [bm.verts.new(B(px, .06, pz)) for px, pz in q]
            f = bm.faces.new(vs)
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
        add(a, "Crests", bm, "foam")
        # two corner flecks fix the patch's bounds, so its centre is its pivot
        for x in (-134, 134):
            box(a, "Mark", "foam", (x - .3, 0, x - .1), (x + .3, .06, x + .1))


# ================================================================== harbour things
def jetty():
    """Timber jetty running along +X from x=0 (rock end) to 28. Deck top 9 above the pivot, waterline 6.4."""
    with A("Jetty", notes="WL=6.4, deck top 9, runs +X 28") as a:
        x = 0.0
        i = 0
        while x < 27.9:
            w = 1.15
            box(a, "Plank%d" % (i % 3), ("board", "teak", "board")[i % 3], (x, 8.6, -3.4 + .06 * (i % 2)),
                (x + w - .08, 9.0, 3.4 - .05 * (i % 3)), bev=.05)
            x += w
            i += 1
        for z in (-2.7, 2.7):
            box(a, "Beam", "wood_dk", (0, 7.9, z - .35), (28, 8.65, z + .35))
        for x in (2, 9.5, 17, 24.5, 27.4):
            for z in (-3.1, 3.1):
                rod(a, "Pile", "wood_dk", (x, 0, z), (x, 10.1 if x > 5 else 9.3, z), .5, .45)
                rod(a, "Cap", "sea_iron", (x, 10.05 if x > 5 else 9.25, z), (x, 10.35 if x > 5 else 9.55, z), .52, .4)
                lathe(a, "Splash", "foam", [(.5, 6.4), (1.25, 6.45), (.5, 6.62)], (x, 0, z), seg=12)
            rod(a, "Brace", "wood_dk", (x, 6.8, -3.1), (x, 8.2, 3.1), .2)
        for x in (12, 22):     # mooring bollards
            lathe(a, "Bollard", "sea_iron", [(0, 9), (.55, 9), (.38, 9.3), (.34, 10), (.55, 10.25), (.5, 10.5), (0, 10.55)],
                  (x, 0, -2.4))
        for z in (-.8, .8):    # ladder at the end
            rod(a, "Ladder", "sea_iron", (28.35, 4.4, z), (28.35, 10.6, z), .14)
            rod(a, "LadderTop", "sea_iron", (28.35, 10.55, z), (27.6, 9.0, z), .14)
        for y in (5.2, 6.2, 7.2, 8.2, 9.0):
            rod(a, "Rung", "sea_iron", (28.35, y, -.8), (28.35, y, .8), .1)
        # lamp post
        rod(a, "Post", "sea_iron", (26.2, 9, 2.6), (26.2, 14.6, 2.6), .22, .16)
        rod(a, "Arm", "sea_iron", (26.2, 14.5, 2.6), (26.2, 14.5, 1.6), .12)
        lathe(a, "Lamp", "lighthouse_flame", [(0, 13.3), (.32, 13.4), (.42, 14.0), (0, 14.05)], (26.2, 0, 1.6), seg=10)
        lathe(a, "Hood", "sea_red", [(0, 14.55), (.2, 14.45), (.65, 14.02), (.4, 14.0), (0, 14.1)], (26.2, 0, 1.6), seg=12)
        lathe(a, "Coil", "rug_cream", [(.45, 9.0), (.95, 9.05), (1.05, 9.25), (.9, 9.45), (.45, 9.4)], (5, 0, 2.0))
        lathe(a, "Coil2", "rug_cream", [(.35, 9.35), (.75, 9.45), (.7, 9.7), (.35, 9.65)], (5, 0, 2.0))


def steps():
    """Stone steps with an iron handrail, dropping 3 along +X over 9."""
    with A("Steps", notes="drops 3 along +X over 9; top step top at y 4") as a:
        for i in range(6):
            top = 4.0 - i * .55
            box(a, "Step%d" % (i % 2), ("sea_stone", "granite_lt")[i % 2], (i * 1.5, 0, -2.6), (i * 1.5 + 1.55, top, 2.6),
                bev=.12)
        for z in (-2.3, 2.3):
            for x, top in ((.4, 4.0), (4.6, 2.9), (8.6, 1.25)):
                rod(a, "Post", "sea_iron", (x, top - .2, z), (x, top + 3.0, z), .16)
                lathe(a, "Ball", "brass", [(0, top + 2.95), (.24, top + 3.15), (0, top + 3.38)], (x, 0, z), seg=10)
            rod(a, "Rail", "sea_iron", (.4, 6.9, z), (4.6, 5.8, z), .13)
            rod(a, "Rail2", "sea_iron", (4.6, 5.8, z), (8.6, 4.15, z), .13)


def hull_sections(L, beam, depth, sheer, n=13, stern=.62):
    """Rings for a boat hull along +X (bow), keel at y=0: open-topped U sections."""
    out = []
    for i in range(n):
        t = i / (n - 1)
        x = -L / 2 + L * t
        w = beam / 2 * (stern + (1 - stern) * min(1, t / .35)) if t < .55 else beam / 2 * max(.02, 1 - ((t - .55) / .45) ** 1.8)
        top = depth + sheer * (2 * t - 1) ** 2 + sheer * max(0, t - .7)
        keel = depth * .55 * max(0, (t - .75) / .25) ** 2
        out.append([(x, top, -w), (x, keel + depth * .45, -w * .93), (x, keel + depth * .08, -w * .6), (x, keel, 0),
                    (x, keel + depth * .08, w * .6), (x, keel + depth * .45, w * .93), (x, top, w)])
    return out


def rowboat():
    with A("Rowboat", notes="WL=1.1") as a:
        outer = hull_sections(13, 5.2, 2.2, .5)
        inner = [[(x * .96, max(y - (.0 if k in (0, 6) else -.35), y), z * .88) for k, (x, y, z) in enumerate(s)]
                 for s in outer]
        bm = bmesh.new()
        O = [[bm.verts.new(B(*p)) for p in s] for s in outer]
        I = [[bm.verts.new(B(*p)) for p in s] for s in inner]
        for i in range(len(O) - 1):
            for k in range(6):
                bm.faces.new((O[i][k], O[i][k + 1], O[i + 1][k + 1], O[i + 1][k]))
                bm.faces.new((I[i][k], I[i + 1][k], I[i + 1][k + 1], I[i][k + 1]))
            for k in (0, 6):
                bm.faces.new((O[i][k], O[i + 1][k], I[i + 1][k], I[i][k]))
        for i in (0, len(O) - 1):
            for k in range(6):
                bm.faces.new((O[i][k], I[i][k], I[i][k + 1], O[i][k + 1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        add(a, "Hull", bm, "sea_red")
        for z in (-1, 1):
            a.sweep("Gunwale%d" % (z + 1), [B(*s[0 if z < 0 else 6]) for s in outer], .17, "paint_w", res=4)
        for x, w in ((-3.6, 1.95), (-.3, 2.25), (3.0, 1.75)):
            box(a, "Thwart", "teak", (x - .45, 1.5, -w), (x + .45, 1.75, w), bev=.05)
        for z in (-.7, .7):
            rod(a, "Oar", "teak", (-5, 2.0, z), (4, 1.95, z * 1.6), .14)
            box(a, "Blade", "teak", (3.8, 1.86, z * 1.6 - .42), (5.9, 2.02, z * 1.6 + .42), bev=.05)
        ring_foam(a, "Ripple", "foam", lambda t: 1 / math.hypot(math.cos(t) / 6.6, math.sin(t) / 2.9),
                  lambda t: 1 / math.hypot(math.cos(t) / 7.5, math.sin(t) / 3.6), 1.05, .08, n=40, broken=.45)


def buoy(name, body, top):
    with A(name, notes="WL=2") as a:
        lathe(a, "Keel", "sea_iron", [(0, 0), (.6, .1), (.8, 1.2), (0, 1.3)])
        lathe(a, "Float", body, [(0, .9), (2.0, 1.1), (2.5, 1.9), (2.4, 2.8), (1.6, 3.2), (0, 3.25)])
        lathe(a, "Band", "paint_w", [(2.46, 2.25), (2.6, 2.3), (2.58, 2.7), (2.42, 2.75)])
        for k in range(4):
            t = math.pi / 4 + k * math.pi / 2
            rod(a, "Cage", body, (1.25 * math.cos(t), 3.0, 1.25 * math.sin(t)), (.42 * math.cos(t), 7.4, .42 * math.sin(t)), .17)
        lathe(a, "Mid", body, [(.78, 5.1), (1.0, 5.2), (.78, 5.3)])
        lathe(a, "Deck", "sea_iron", [(0, 7.3), (.75, 7.3), (.75, 7.6), (0, 7.62)])
        if top == "lamp":
            lathe(a, "Lamp", "lighthouse_flame", [(0, 7.6), (.4, 7.65), (.4, 8.4), (0, 8.5)], seg=10)
            lathe(a, "Roof", body, [(0, 9.0), (.6, 8.45), (0, 8.42)], seg=10)
        elif top == "cone":
            lathe(a, "Mark", body, [(0, 7.6), (1.0, 7.65), (0, 9.6)])
        else:
            lathe(a, "Mark", body, [(0, 7.6), (.8, 7.62), (.85, 9.3), (0, 9.35)])
        ring_foam(a, "Foam", "foam", lambda t: 2.3, lambda t: 3.1 + .4 * math.sin(t * 5), 2.0, .12, n=24)


def wake(a, stern_x, L, spread, y):
    for s in (-1, 1):
        plate(a, "Wake%d" % (s + 1), "foam", [(stern_x + 3, s * 2.0), (stern_x - L, s * (spread + 1.4)),
                                              (stern_x - L, s * spread), (stern_x - 2, s * 1.0)][::s], y, y + .1)
    bm_pts = [(stern_x + 1, -2.6), (stern_x - L * .45, -1.6), (stern_x - L * .7, 0), (stern_x - L * .45, 1.6), (stern_x + 1, 2.6)]
    plate(a, "Churn", "foam", bm_pts, y, y + .14)


def trawler():
    with A("Trawler", notes="WL=3.2, bow +X") as a:
        hull = hull_sections(46, 15, 6.5, 1.6)
        loft(a, "Hull", "sea_navy", hull)
        loft(a, "Boot", "sea_bottom", [[(x, min(y, 3.6), z * 1.015) for x, y, z in s] for s in hull])
        for z in (-1, 1):
            a.sweep("Rail%d" % (z + 1), [B(x, y + .15, w * 1.01) for x, y, w in (s[0 if z < 0 else 6] for s in hull)], .3,
                    "paint_w", res=3)
        box(a, "House", "paint_w", (-14, 6.0, -4.6), (-3, 12.5, 4.6), bev=.4)
        box(a, "Bridge", "paint_w", (-12, 12.4, -3.6), (-5, 17, 3.6), bev=.5)
        box(a, "Glass", "sea_tint", (-12.15, 14, -3.75), (-4.85, 15.9, 3.75))
        box(a, "Roof", "sea_red", (-12.6, 16.9, -4.1), (-4.4, 17.6, 4.1), bev=.15)
        for z in (-4.65, 4.65):
            for x in (-12, -8.5, -5):
                box(a, "Port", "sea_tint", (x - .7, 9, z - .08), (x + .7, 10.6, z + .08))
        lathe(a, "Funnel", "sea_red", [(0, 12.4), (1.4, 12.4), (1.3, 19.5), (0, 19.6)], (-13.0, 0, 0))
        lathe(a, "Band", "sea_iron", [(1.36, 18.0), (1.46, 18.1), (1.42, 19.0), (1.3, 19.1)], (-13.0, 0, 0))
        rod(a, "Mast", "sea_iron", (9, 6, 0), (9, 28, 0), .4, .2)
        rod(a, "Boom", "sea_iron", (9, 14, 0), (19, 20, 0), .28)
        rod(a, "Mast2", "sea_iron", (-8, 17, 0), (-8, 23, 0), .2)
        for p in ((21.5, 9, 0), (-3, 12.4, 0)):
            rod(a, "Stay", "sea_iron", (9, 27.6, 0), p, .09, seg=5)
        lathe(a, "Drum", "lighthouse_net", [(0, 6.2), (2.3, 6.5), (2.6, 8.0), (0, 8.8)], (2, 0, 0))
        for i in range(5):
            lathe(a, "Float", "lighthouse_beak", [(0, 7.9), (.6, 8.4), (0, 9.0)], (.6 + i * .7, 0, (-1) ** i * 1.3), seg=8)
        wake(a, -23, 46, 9, 3.25)
        ring_foam(a, "Foam", "foam", lambda t: 1 / math.hypot(math.cos(t) / 23, math.sin(t) / 7.4),
                  lambda t: 1 / math.hypot(math.cos(t) / 25.5, math.sin(t) / 9.3), 3.2, .2, n=48)


def sailboat():
    with A("Sailboat", notes="WL=1.8, bow +X") as a:
        hull = hull_sections(30, 8, 3.4, .9)
        loft(a, "Hull", "sea_hull_w", hull)
        loft(a, "Stripe", "sea_navy", [[(x, min(y, 2.2), z * 1.02) for x, y, z in s] for s in hull])
        box(a, "Cabin", "sea_hull_w", (-6, 3.2, -2.4), (4, 4.8, 2.4), bev=.6)
        box(a, "Ports", "sea_tint", (-5, 3.8, -2.45), (3, 4.3, 2.45))
        rod(a, "Mast", "galv", (1.5, 3, 0), (1.5, 38, 0), .3, .18)
        rod(a, "Boom", "galv", (1.5, 6.4, 0), (-10.5, 6.4, 0), .22)
        for role, pts in (("Main", [(1.2, 6.6), (-10, 6.6), (-6.8, 15), (-2.4, 27), (1.2, 37)]),
                          ("Jib", [(2.4, 33), (13.8, 4.4), (4.2, 5.8), (3.4, 17)])):
            wall_poly(a, role, "lighthouse_sail", pts, -.08, .08)
        rod(a, "Forestay", "sea_iron", (1.5, 37.6, 0), (14.4, 4.0, 0), .07, seg=5)
        rod(a, "Backstay", "sea_iron", (1.5, 37.6, 0), (-14.6, 3.9, 0), .07, seg=5)
        wake(a, -15, 24, 5, 1.85)


# ================================================================== birds
def gull(name, flying):
    with A(name, notes="flying, pivot under body" if flying else "standing") as a:
        y = 1.3
        body = [(-1.25, .05, .06), (-.7, .36, .34), (0, .5, .48), (.6, .42, .42), (.95, .25, .27), (1.1, .1, .1)]
        loft(a, "Body", "lighthouse_gull_w", [[(x, y + h * math.sin(math.tau * k / 8) + (.12 if x > .5 else 0),
                                                w * math.cos(math.tau * k / 8)) for k in range(8)] for x, w, h in body], True)
        blob(a, "Head", "lighthouse_gull_w", (1.12, y + .38, 0), (.3, .28, .26), jag=0)
        rod(a, "Neck", "lighthouse_gull_w", (.75, y + .1, 0), (1.1, y + .36, 0), .25, .2)
        rod(a, "Beak", "lighthouse_beak", (1.32, y + .36, 0), (1.85, y + .27, 0), .1, .02)
        for z in (-.22, .22):
            blob(a, "Eye", "sea_iron", (1.24, y + .43, z * .98), (.05, .05, .05), sub=1, jag=0)
        plate(a, "Tail", "lighthouse_gull_w", [(-1.0, -.14), (-1.85, -.4), (-1.85, .4), (-1.0, .14)], y - .02, y + .07)
        for s in (-1, 1):
            if flying:
                pts = [(.45, .3), (.35, 1.7), (-.35, 3.6), (-.75, 3.55), (-.45, 1.7), (-.6, .3)]
                lift = lambda z: y + .18 + .55 * math.sin(min(abs(z), 2.0) / 2.0 * math.pi / 2) - .12 * max(0, abs(z) - 2)
                for role, sl, m in (("Wing", pts, "lighthouse_gull_grey"),
                                    ("Tip", [(-.35, 3.6), (-.95, 4.3), (-.75, 3.55)], "sea_iron")):
                    bm = bmesh.new()
                    lo = [bm.verts.new(B(x, lift(z), z * s)) for x, z in sl]
                    hi = [bm.verts.new(B(x, lift(z) + .08, z * s)) for x, z in sl]
                    n = len(sl)
                    bm.faces.new(lo)
                    bm.faces.new(hi[::-1])
                    for i in range(n):
                        bm.faces.new((lo[i], hi[i], hi[(i + 1) % n], lo[(i + 1) % n]))
                    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
                    add(a, role, bm, m)
            else:
                blob(a, "Wing", "lighthouse_gull_grey", (-.25, y + .12, s * .42), (.95, .28, .12), jag=0)
                rod(a, "Tip", "sea_iron", (-.9, y + .14, s * .34), (-1.75, y + .1, s * .1), .12, .02)
                rod(a, "Leg", "lighthouse_beak", (.1, 0, s * .2), (0, y - .35, s * .2), .07)
                plate(a, "Foot", "lighthouse_beak", [(-.05, s * .2 - .05), (.45, s * .2 - .22), (.45, s * .2 + .22),
                                                     (-.05, s * .2 + .05)], 0, .07)


# ================================================================== on the rock
def thrift():
    with A("Thrift", notes="sea pink tuft") as a:
        blob(a, "Cushion", "grass_dk", (0, .25, 0), (1.2, .6, 1.1), jag=.25, flat_base=0)
        for i in range(26):
            t, r = rng.uniform(0, 6.3), rng.uniform(.2, 1.3)
            x, z, h = r * math.cos(t), r * math.sin(t), rng.uniform(.8, 1.7)
            rod(a, "Blade", "grass", (x * .6, .2, z * .6), (x * 1.2, h, z * 1.2), .07, .015, seg=4, smooth=False)
            if i % 3 == 0:
                rod(a, "Stem", "grass", (x * .4, .4, z * .4), (x * .8, h * 1.25, z * .8), .035, seg=4)
                blob(a, "Flower", "lighthouse_thrift", (x * .8, h * 1.25 + .08, z * .8), (.2, .15, .2), sub=1, jag=.1)


def lobster_pots():
    def pot(a, x, y, z, yaw):
        c, s = math.cos(R(yaw)), math.sin(R(yaw))
        P = lambda u, v, w: (x + u * c - w * s, y + v, z + u * s + w * c)
        for w in (-.8, .8):
            rod(a, "Base", "wood_dk", P(-1.5, .12, w), P(1.5, .12, w), .12, seg=5)
        for u in (-1.4, 0, 1.4):
            pts = [P(u, .12 + 1.25 * math.sin(math.pi * i / 6), -.8 * math.cos(math.pi * i / 6)) for i in range(7)]
            for p, q in zip(pts, pts[1:]):
                rod(a, "Hoop", "teak", p, q, .09, seg=5)
            rod(a, "Sill", "wood_dk", P(u, .12, -.8), P(u, .12, .8), .1, seg=5)
        for i in range(1, 6):
            v, w = .12 + 1.25 * math.sin(math.pi * i / 6), -.8 * math.cos(math.pi * i / 6)
            rod(a, "Twine", "lighthouse_net", P(-1.4, v, w), P(1.4, v, w), .045, seg=4)
    with A("LobsterPots", notes="stack of three with floats") as a:
        pot(a, 0, 0, -1.0, 0)
        pot(a, .3, 0, 1.0, 8)
        pot(a, .1, 1.32, 0, -14)
        lathe(a, "Float", "lighthouse_buoy_red", [(0, 0), (.6, .45), (.62, .9), (.15, 1.35), (0, 1.4)], (2.4, 0, .4), seg=10)
        lathe(a, "Float2", "lighthouse_beak", [(0, 0), (.45, .35), (.45, .65), (.1, 1.0), (0, 1.05)], (2.2, 0, -.9), seg=10)


def winch():
    with A("Winch", notes="hand winch and davit for the landing") as a:
        box(a, "Base", "sea_stone", (-2.2, 0, -1.8), (2.2, .6, 1.8), bev=.15)
        for z in (-1.0, 1.0):
            plate(a, "Cheek", "sea_iron", [(-1.4, z - .14), (.2, z - .14), (.2, z + .14), (-1.4, z + .14)], .5, 2.6)
        rod(a, "Drum", "rug_cream", (-.6, 2.0, -.95), (-.6, 2.0, .95), .6)
        rod(a, "Axle", "sea_iron", (-.6, 2.0, -1.7), (-.6, 2.0, 1.5), .16)
        rod(a, "Crank", "sea_iron", (-.6, 2.0, -1.65), (-1.6, 2.9, -1.65), .12)
        rod(a, "Handle", "teak", (-1.6, 2.9, -1.7), (-1.6, 2.9, -2.4), .15)
        rod(a, "Post", "sea_red", (1.2, .5, 0), (1.2, 6.8, 0), .34, .28)
        rod(a, "Jib", "sea_red", (1.2, 6.6, 0), (5.0, 8.0, 0), .25, .2)
        rod(a, "Tie", "sea_iron", (1.2, 4.0, 0), (3.6, 7.45, 0), .14)
        rod(a, "Fall", "sea_iron", (5.0, 8.0, 0), (5.0, 3.4, 0), .06, seg=5)
        rod(a, "Lead", "sea_iron", (-.6, 2.6, 0), (1.2, 6.75, 0), .06, seg=5)
        lathe(a, "Block", "sea_iron", [(0, 2.7), (.34, 3.0), (.34, 3.3), (0, 3.55)], (5.0, 0, 0), seg=10)


def foghorn():
    with A("Foghorn", notes="trumpet horn on a concrete plinth, points +X") as a:
        box(a, "Plinth", "sea_stone", (-2.4, 0, -1.9), (2.4, 1.4, 1.9), bev=.2)
        lathe(a, "Tank", "sea_red", [(0, 1.3), (1.0, 1.35), (1.05, 3.0), (.7, 3.45), (0, 3.55)], (-.9, 0, 0))
        rod(a, "Pipe", "sea_iron", (-.9, 3.4, 0), (-.9, 4.3, 0), .3)
        rod(a, "Elbow", "sea_iron", (-1.05, 4.25, 0), (.4, 4.3, 0), .32)
        prev = (.3, .34)
        for x, r in ((1.2, .45), (2.0, .65), (2.7, .95), (3.2, 1.5)):
            rod(a, "Horn", "brass", (prev[0], 4.3, 0), (x, 4.3, 0), prev[1], r, seg=16)
            prev = (x, r)
        rod(a, "Mouth", "sea_iron", (3.15, 4.3, 0), (3.21, 4.3, 0), 1.3, 1.3, seg=16)
        rod(a, "Stay", "sea_iron", (1.4, 1.3, 0), (1.6, 3.9, 0), .16)


def chain_posts():
    with A("ChainPosts", notes="three posts with a slack chain, 12 long on X") as a:
        for x in (-6, 0, 6):
            lathe(a, "Post", "sea_iron", [(0, 0), (.55, 0), (.3, .35), (.22, 2.8), (.42, 3.05), (0, 3.4)], (x, 0, 0), seg=10)
        for x0 in (-6, 0):
            pts = [(x0 + 6 * i / 8, 2.7 - .8 * math.sin(math.pi * i / 8), 0) for i in range(9)]
            for p, q in zip(pts, pts[1:]):
                rod(a, "Chain", "galv", p, q, .09, seg=5)


# ================================================================== distant land
def tree_clump(a, x, y, z, s, pine):
    if pine:
        rod(a, "Trunk", "wood_dk", (x, y - 1, z), (x, y + 2 * s, z), .5 * s, seg=5)
        rod(a, "Pine", "leaf_dk", (x, y + 1.2 * s, z), (x, y + 9 * s, z), 3.2 * s, .1, seg=7, smooth=False)
    else:
        blob(a, "Crown", "leaf" if rng.random() < .5 else "leaf_dk", (x, y + 2.6 * s, z), (3.6 * s, 3.4 * s, 3.4 * s), sub=1,
             jag=.2, seed=x)


def house(a, x, y, z, w, h, d, roof):
    box(a, "Walls", "lighthouse_wall_w", (x - w / 2, y - 3, z - d / 2), (x + w / 2, y + h, z + d / 2))
    sec = lambda u: [(u, y + h, z - d / 2 - .8), (u, y + h + d * .45, z), (u, y + h, z + d / 2 + .8)]
    loft(a, "Roof" + roof, roof, [sec(x - w / 2 - .5), sec(x + w / 2 + .5)])
    box(a, "Stack", "sea_stone", (x + w / 2 - 2, y + h, z - 1), (x + w / 2 - .5, y + h + d * .55, z + 1))
    for u in (-w / 4, w / 4):
        for v in (h * .3, h * .7):
            box(a, "Win", "slate", (x + u - .8, y + v - 1, z - d / 2 - .4), (x + u + .8, y + v + 1, z - d / 2 + .1))


def landmass(a, W, D, H, seed, cove=None, nx=96, nz=26):
    """Cliffed coast: front at z=0 facing -Z, land rising back to z=D. Waterline at y=4. Returns height(x, z)."""
    def coast(x):
        return 10 * noise.noise(Vector((x * .018, seed, 0))) + 5 * noise.noise(Vector((x * .06, seed, 1))) + 14

    def height(x, z):
        u = abs(x) / (W / 2)
        env = max(0.0, 1 - u ** 4)
        v = (z - coast(x)) / (D - 20)
        if v < 0:
            return 0.0
        back = max(0.0, 1 - max(0, v - .75) / .25)
        cliff = H * (.32 + .12 * noise.noise(Vector((x * .03, seed, 2))))
        if cove and abs(x - cove) < 90:
            k = (abs(x - cove) / 90) ** 2
            cliff *= .08 + .92 * k
        rise = min(1.0, v / .05) * cliff + max(0, v - .1) ** .8 * H * (.8 + .9 * noise.noise(Vector((x * .012, z * .02, seed))))
        return 4 + env ** .6 * back * rise

    V = {}
    for j in range(nz + 1):
        f = j / nz
        for i in range(nx + 1):
            x = -W / 2 + W * i / nx
            z = coast(x) - 3 + (D - coast(x)) * f ** 1.7
            jit = noise.noise(Vector((x * .11, z * .11, seed))) * 3
            y = height(x, z) + (jit if 0 < j < nz else 0)
            if j == 0 or j == nz or i == 0 or i == nx:
                y = 1.0
            V[j, i] = B(x + jit, y, z + jit)
    groups = {"cliff": [], "grass": [], "grass_dk": [], "sand": [], "rock": []}
    for j in range(nz):
        for i in range(nx):
            for tri in ((V[j, i], V[j, i + 1], V[j + 1, i + 1]), (V[j, i], V[j + 1, i + 1], V[j + 1, i])):
                n = (tri[1] - tri[0]).cross(tri[2] - tri[0]).normalized()
                c = (tri[0] + tri[1] + tri[2]) / 3
                if c.z < 6.5:
                    k = "sand" if cove and abs(-c.x - cove) < 70 else "rock"
                elif abs(n.z) < .72:
                    k = "cliff"
                else:
                    k = "grass_dk" if noise.noise(Vector((c.x * .02, c.y * .03, seed))) > .05 else "grass"
                groups[k].append(tri)
    for k, tris in groups.items():
        if not tris:
            continue
        bm = bmesh.new()
        for tri in tris:
            vs = [bm.verts.new(p) for p in tri]
            f = bm.faces.new(vs)
            f.normal_update()
            if f.normal.z < -1e-4:
                f.normal_flip()
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        add(a, k, bm, {"cliff": "lighthouse_cliff", "grass": "lighthouse_grass", "grass_dk": "lighthouse_grass_dk",
                       "sand": "lighthouse_sand", "rock": "sea_rock"}[k])
    bm = bmesh.new()   # surf line
    for i in range(nx):
        x0, x1 = -W / 2 + W * i / nx, -W / 2 + W * (i + 1) / nx
        q = [(x0, coast(x0) - 9), (x1, coast(x1) - 9), (x1, coast(x1) + 1), (x0, coast(x0) + 1)]
        f = bm.faces.new([bm.verts.new(B(px, 4.15, pz)) for px, pz in q])
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    add(a, "Surf", bm, "foam")
    return height


def headland():
    with A("Headland", notes="WL=4, coast faces -Z, 760 wide") as a:
        h = landmass(a, 760, 190, 62, 3.3, cove=-70)
        for i in range(34):
            x = -70 + rng.uniform(-75, 75)
            z = rng.uniform(30, 88)
            house(a, x, h(x, z) - .5, z, rng.uniform(8, 13), rng.uniform(5.5, 9), rng.uniform(7, 9),
                  rng.choice(("lighthouse_roof", "lighthouse_roof", "lighthouse_slate")))
        x, z = -40, 82
        y = h(x, z)
        house(a, x + 12, y, z, 22, 12, 11, "lighthouse_slate")
        box(a, "Tower", "sea_stone", (x - 5, y - 5, z - 5), (x + 5, y + 28, z + 5))
        rod(a, "Spire", "lighthouse_slate", (x, y + 27.5, z), (x, y + 54, z), 7, .2, seg=4, smooth=False)
        for i in range(10):    # harbour wall off the cove
            box(a, "Wall", "sea_stone", (-135 + i * 9, 0, -12 - i * 2.2), (-125 + i * 9, 8, -5 - i * 2.2), yaw=-13.5)
        lathe(a, "Beacon", "sea_red", [(0, 8), (2.2, 8), (1.6, 17), (0, 17.5)], (-136, 0, -9), seg=10)
        n = 0
        while n < 230:
            x, z = rng.uniform(-340, 340), rng.uniform(35, 160)
            if abs(x + 70) < 85 and z < 100:
                continue
            y = h(x, z)
            if y < 12 or noise.noise(Vector((x * .02, z * .03, 7))) < -.05:
                continue
            tree_clump(a, x, y - 2.8, z, rng.uniform(.8, 1.4), rng.random() < .35)
            n += 1


def island():
    with A("FarIsland", notes="WL=4, coast faces -Z, 330 wide") as a:
        h = landmass(a, 330, 150, 44, 9.1, nx=56, nz=18)
        house(a, 30, h(30, 55) - .5, 55, 14, 8, 9, "lighthouse_roof")
        n = 0
        while n < 70:
            x, z = rng.uniform(-140, 140), rng.uniform(35, 120)
            y = h(x, z)
            if y < 10:
                continue
            tree_clump(a, x, y - 2.8, z, rng.uniform(.8, 1.3), rng.random() < .6)
            n += 1


# ================================================================== inside
def circle(cx, cy, r, n=24):
    return [(cx + r * math.cos(math.tau * i / n), cy + r * math.sin(math.tau * i / n)) for i in range(n)]


def frame_rect(a, w, h, sw_frame, t=.3, d=.28):
    for u0, u1, y0, y1 in ((-w / 2, w / 2, h - t, h), (-w / 2, w / 2, 0, t), (-w / 2, -w / 2 + t, t * .9, h - t * .9),
                           (w / 2 - t, w / 2, t * .9, h - t * .9)):
        box(a, "Frame", sw_frame, (u0, y0, -d), (u1, y1, 0), bev=.06)


def wall_chart():
    with A("WallChart", IN, pivot="wall", notes="framed sea chart, bent to the tower wall") as a:
        frame_rect(a, 5.0, 3.6, "wood_dk")
        box(a, "Paper", "lighthouse_paper", (-2.3, .25, -.1), (2.3, 3.35, 0))
        wall_poly(a, "Land", "lighthouse_grass", [(-2.2, 3.25), (-.6, 3.25), (-1.0, 2.6), (-.5, 2.2), (-1.3, 1.6), (-1.1, .9),
                                                 (-2.2, .35)], .08, .13)
        wall_poly(a, "Isle", "lighthouse_grass", [(.5, 1.7), (1.0, 2.0), (1.35, 1.7), (1.1, 1.3), (.65, 1.35)], .08, .13)
        for y in (.9, 1.9, 2.8):
            box(a, "Grid", "lighthouse_ink_sea", (-.4, y, -.115), (2.25, y + .035, -.09))
        for u in (.0, 1.55):
            box(a, "Grid", "lighthouse_ink_sea", (u, .3, -.115), (u + .035, 3.3, -.09))
        wall_poly(a, "Rose", "sea_red", [(1.6, 1.1), (1.72, .8), (2.05, .7), (1.72, .6), (1.6, .3), (1.48, .6), (1.15, .7),
                                         (1.48, .8)], .09, .14)
        wall_poly(a, "Mark", "sea_red", circle(.87, 1.66, .09, 8), .1, .16)
        bend(a)


def painting():
    with A("Painting", IN, pivot="wall", notes="oil painting of a schooner") as a:
        frame_rect(a, 4.6, 3.3, "brass", t=.28)
        box(a, "Sky", "lighthouse_paper", (-2.1, .2, -.1), (2.1, 3.1, 0))
        wall_poly(a, "Sea", "lighthouse_ink_sea", [(-2.05, .26), (2.05, .26), (2.05, 1.1), (1.0, 1.22), (0, 1.08),
                                                   (-1.1, 1.2), (-2.05, 1.05)], .08, .13)
        wall_poly(a, "Hull", "wood_dk", [(-1.0, 1.25), (1.1, 1.25), (.8, .9), (-.7, .9)], .1, .16)
        for u, h in ((-.45, 2.6), (.45, 2.85)):
            box(a, "Mast", "wood_dk", (u - .03, 1.2, -.14), (u + .03, h, -.1))
            wall_poly(a, "Sail", "paint_w", [(u + .05, h - .05), (u + .7, 1.45), (u + .05, 1.42)], .1, .15)
            wall_poly(a, "Sail2", "paint_w", [(u - .05, h - .3), (u - .05, 1.45), (u - .5, 1.5)], .1, .15)
        wall_poly(a, "Head", "lighthouse_cliff", [(1.2, 1.15), (1.55, 1.7), (2.05, 1.8), (2.05, 1.1)], .08, .14)
        wall_poly(a, "Sun", "lighthouse_beak", circle(-1.4, 2.5, .24, 10), .08, .13)
        bend(a)


def wall_torus(a, role, swatch, cy, r, tube, d, a0=0, a1=360, n=10):
    for i in range(n):
        t0, t1 = R(a0 + (a1 - a0) * i / n), R(a0 + (a1 - a0) * (i + 1) / n)
        rod(a, role, swatch, (r * math.cos(t0), cy + r * math.sin(t0), -d), (r * math.cos(t1), cy + r * math.sin(t1), -d),
            tube, seg=8)


def life_ring():
    with A("LifeRing", IN, pivot="wall", notes="life ring on a hook") as a:
        for k in range(4):
            wall_torus(a, "Red" if k % 2 == 0 else "White", "sea_red" if k % 2 == 0 else "paint_w", 1.9, 1.45, .4, .45,
                       k * 90 + 45, k * 90 + 135, 6)
        wall_torus(a, "Line", "rug_cream", 1.9, 1.93, .06, .45, 0, 360, 20)
        for t in (45, 135, 225, 315):
            box(a, "Tie", "rug_cream", (1.9 * math.cos(R(t)) - .12, 1.9 + 1.9 * math.sin(R(t)) - .12, -.6),
                (1.9 * math.cos(R(t)) + .12, 1.9 + 1.9 * math.sin(R(t)) + .12, -.3))
        rod(a, "Peg", "sea_iron", (0, 3.35, 0), (0, 3.35, -.7), .14)
        box(a, "Board", "wood_dk", (-.45, 3.1, -.14), (.45, 3.8, 0), bev=.05)
        bend(a)


def ships_wheel():
    with A("ShipsWheel", IN, pivot="wall", notes="old ship's wheel") as a:
        cy = 2.3
        wall_torus(a, "Rim", "teak", cy, 1.55, .2, .4, 0, 360, 16)
        wall_torus(a, "Inner", "wood_dk", cy, .55, .14, .4, 0, 360, 10)
        for k in range(8):
            t = R(k * 45 + 22.5)
            rod(a, "Spoke", "teak", (0, cy, -.4), (1.55 * math.cos(t), cy + 1.55 * math.sin(t), -.4), .11)
            rod(a, "Grip", "wood_dk", (1.65 * math.cos(t), cy + 1.65 * math.sin(t), -.4),
                (2.25 * math.cos(t), cy + 2.25 * math.sin(t), -.4), .15, .1)
        rod(a, "Hub", "brass", (0, cy, 0), (0, cy, -.65), .36, .3, seg=12)
        bend(a)


def wall_lantern():
    with A("WallLantern", IN, pivot="wall", notes="hurricane lantern on an iron bracket, warm light") as a:
        box(a, "Plate", "sea_iron", (-.35, 1.0, -.12), (.35, 2.4, 0), bev=.05)
        rod(a, "Arm", "sea_iron", (0, 2.2, -.05), (0, 2.3, -1.0), .09)
        rod(a, "Brace", "sea_iron", (0, 1.2, -.05), (0, 2.2, -.75), .07)
        lathe(a, "Base", "sea_red", [(0, .5), (.42, .52), (.45, .75), (.25, .85), (0, .86)], (0, 0, -1.0), seg=12)
        lathe(a, "Flame", "lighthouse_flame", [(0, .85), (.2, 1.05), (.12, 1.4), (0, 1.55)], (0, 0, -1.0), seg=8)
        for k in range(4):
            t = k * math.pi / 2 + math.pi / 4
            rod(a, "Guard", "sea_iron", (.34 * math.cos(t), .82, -1.0 + .34 * math.sin(t)),
                (.26 * math.cos(t), 1.75, -1.0 + .26 * math.sin(t)), .035, seg=5)
        lathe(a, "Cap", "sea_red", [(0, 2.1), (.14, 2.05), (.42, 1.78), (.28, 1.72), (0, 1.74)], (0, 0, -1.0), seg=12)
        rod(a, "Hook", "sea_iron", (0, 2.05, -1.0), (0, 2.3, -1.0), .05, seg=5)
        a.light("Flame", "PointLight", brightness=.35, range_=16, color="FFC98A")


def wall_shelf():
    with A("WallShelf", IN, pivot="wall", notes="two shelves: books, bottles, ship in a bottle") as a:
        for y in (0, 2.0):
            box(a, "Board", "teak", (-2.6, y + .5, -1.15), (2.6, y + .72, 0), bev=.05)
            for u in (-2.1, 2.1):
                wall_poly(a, "Bracket", "sea_iron", [(u - .07, y + .52), (u + .07, y + .52), (u + .07, y - .05),
                                                     (u - .07, y - .05)], 0, .14)
                rod(a, "Strut", "sea_iron", (u, y + .05, -.05), (u, y + .5, -.9), .07)
        u = -2.35
        for i in range(9):
            w, h = rng.uniform(.22, .36), rng.uniform(.85, 1.2)
            box(a, "Book%d" % (i % 3), ("sea_navy", "sea_red", "lighthouse_grass_dk")[i % 3], (u, 2.7, -.95),
                (u + w, 2.72 + h, -.15), bev=.03)
            u += w + .03
        for u, r in ((1.1, .2), (1.65, .25), (2.2, .18)):
            lathe(a, "Bottle", "sea_tint", [(0, 2.72), (r, 2.72), (r, 3.45), (r * .35, 3.75), (r * .35, 4.05), (0, 4.06)],
                  (u, 0, -.55), seg=10)
            lathe(a, "Cork", "board", [(0, 4.04), (r * .3, 4.04), (r * .3, 4.25), (0, 4.27)], (u, 0, -.55), seg=8)
        # ship in a bottle
        for u0 in (-1.9, -.7):
            box(a, "Cradle", "wood_dk", (u0, .7, -.95), (u0 + .3, 1.0, -.25), bev=.04)
        hull = [(-2.1, .1), (-2.05, .45), (-1.8, .55), (-.4, .55), (-.15, .25), (.2, .18), (.2, 0)]
        for (x0, r0), (x1, r1) in zip(hull, hull[1:]):
            rod(a, "Glass", "glass", (x0, 1.45, -.6), (x1, 1.45, -.6), max(r0, .02), max(r1, .02), seg=12, smooth=False)
        box(a, "Toy", "wood_dk", (-1.7, 1.05, -.75), (-.6, 1.25, -.45), bev=.08)
        for u in (-1.45, -1.05, -.75):
            box(a, "Canvas", "paint_w", (u - .02, 1.25, -.82), (u + .22, 1.75, -.38))
        # a tin and a mug below
        lathe(a, "Tin", "sea_red", [(0, .72), (.4, .72), (.4, 1.5), (0, 1.52)], (.9, 0, -.55), seg=12)
        lathe(a, "Lid", "brass", [(0, 1.5), (.43, 1.5), (.43, 1.64), (0, 1.66)], (.9, 0, -.55), seg=12)
        lathe(a, "Mug", "paint_w", [(0, .72), (.28, .72), (.3, 1.3), (.24, 1.3), (.22, .85), (0, .85)], (1.9, 0, -.55), seg=12)
        bend(a)


def oars():
    with A("WallOars", IN, pivot="wall", notes="crossed oars") as a:
        for s, d in ((-1, .14), (1, .3)):
            rod(a, "Shaft", "teak", (-2.2 * s, .2, -d), (1.6 * s, 4.0, -d), .14)
            wall_poly(a, "Blade", "teak", [(1.35 * s, 3.9), (1.9 * s, 3.35), (3.0 * s, 4.6), (2.8 * s, 5.1), (2.3 * s, 5.1)]
                      [::s], d - .08, d + .08)
            wall_poly(a, "Tip", "sea_red", [(2.4 * s, 4.55), (2.75 * s, 4.2), (3.0 * s, 4.6), (2.8 * s, 5.1), (2.55 * s, 5.1)]
                      [::s], d + .06, d + .1)
            rod(a, "Handle", "wood_dk", (-2.2 * s, .2, -d), (-2.6 * s, -.2, -d), .17)
        box(a, "Boss", "sea_iron", (-.35, 2.05, -.42), (.35, 2.55, 0), bev=.08)
        bend(a)


def net_floats():
    with A("NetFloats", IN, pivot="wall", notes="draped fishing net with glass floats and a starfish") as a:
        def y_at(u, k):
            return 4.0 - k * .55 - (.7 + k * .12) * (1 - (u / 3.2) ** 2)
        for k in range(5):
            pts = [(-3.2 + .8 * i, y_at(-3.2 + .8 * i, k), -.1) for i in range(9)]
            for p, q in zip(pts, pts[1:]):
                rod(a, "Cord", "lighthouse_net", p, q, .05, seg=4)
        for i in range(17):
            u = -3.2 + .4 * i
            rod(a, "Cross", "lighthouse_net", (u, y_at(u, 0), -.1), (u + .25 * (-1) ** i, y_at(u, 4), -.1), .045, seg=4)
        for u, r in ((-2.4, .42), (-1.5, .3), (1.9, .38)):
            y = y_at(u, 4) - r * .3
            blob(a, "Float", "sea_tint", (u, y, -r * .85), (r, r, r), jag=0)
        star = []
        for i in range(10):
            t, r = math.pi / 2 + i * math.pi / 5, .75 if i % 2 == 0 else .3
            star.append((.3 + r * math.cos(t), 2.3 + r * math.sin(t)))
        wall_poly(a, "Star", "lighthouse_thrift", star, .1, .3)
        for u in (-3.2, 0, 3.2):
            rod(a, "Nail", "sea_iron", (u, 4.0 if u else 3.3, 0), (u, 4.0 if u else 3.3, -.25), .11)
        for u in (-3.2, 3.2):
            box(a, "Cleat", "wood_dk", (u - .15, 3.8, -.12), (u + .15, 4.2, 0), bev=.04)
        rod(a, "Drop", "lighthouse_net", (0, 3.3, -.12), (0, y_at(0, 0), -.12), .05, seg=4)
        bend(a)


def bunting():
    with A("SignalFlags", IN, pivot="wall", notes="string of signal flags") as a:
        def y_at(u):
            return 1.9 - .6 * (1 - (u / 4.5) ** 2)
        pts = [(-4.5 + i * .75, y_at(-4.5 + i * .75), -.12) for i in range(13)]
        for p, q in zip(pts, pts[1:]):
            rod(a, "Line", "rug_cream", p, q, .05, seg=4)
        cols = ("sea_red", "sea_navy", "lighthouse_beak", "paint_w", "sea_red", "sea_navy", "lighthouse_beak")
        for i, c in enumerate(cols):
            u = -3.9 + i * 1.3
            y = y_at(u)
            wall_poly(a, "Flag" + c, c, [(u - .45, y + .03), (u + .45, y + .03), (u + .45, y - 1.1), (u, y - .8),
                                         (u - .45, y - 1.1)], .08, .13)
            wall_poly(a, "Cross" + c, "paint_w" if c != "paint_w" else "sea_navy",
                      [(u - .2, y - .25), (u + .2, y - .25), (u + .2, y - .6), (u - .2, y - .6)], .1, .16)
        for u in (-4.5, 4.5):
            box(a, "Cleat", "brass", (u - .15, 1.75, -.22), (u + .15, 2.05, 0), bev=.04)
        bend(a)


def rug(name, r, cols):
    with A(name, IN, notes="braided rag rug") as a:
        radii = [r * f for f in (1, .84, .68, .5, .32, .15)]
        for i, rr in enumerate(radii):
            top = .09 + .008 * i
            lathe(a, "Band%d" % i, cols[i % len(cols)], [(0, 0), (rr, 0), (rr, top * .6), (rr - .12, top), (0, top)], seg=36,
                  smooth=False)


def bin_():
    with A("Bin", IN, notes="galvanised dustbin, lid leaning on its side") as a:
        lathe(a, "Body", "lighthouse_galv", [(0, 0), (1.0, 0), (1.28, 2.9), (1.4, 2.95), (1.4, 3.15), (1.2, 3.15), (1.15, 2.95),
                                             (.95, .35), (0, .3)], seg=20, smooth=False)
        for y, r in ((.55, 1.05), (1.7, 1.16), (2.45, 1.23)):
            lathe(a, "Rib", "galv", [(r - .03, y - .1), (r + .08, y), (r, y + .1)], seg=20, smooth=False)
        for z in (-1.36, 1.36):
            rod(a, "Ear", "sea_iron", (-.35, 2.5, z), (.35, 2.5, z), .08)
            for x in (-.35, .35):
                rod(a, "EarFix", "sea_iron", (x, 2.5, z), (x, 2.5, z * .88), .08)
        rod(a, "Lid", "lighthouse_galv", (1.37, 1.26, 0), (1.62, 1.3, 0), 1.3, 1.25, seg=20, smooth=False)
        rod(a, "LidTop", "galv", (1.6, 1.3, 0), (1.77, 1.33, 0), .5, .35, seg=16, smooth=False)


def telescope():
    with A("Telescope", IN, notes="brass telescope on a wooden tripod, looks -Z") as a:
        for k in range(3):
            t = math.pi / 2 + k * math.tau / 3
            rod(a, "Leg", "teak", (1.5 * math.cos(t), 0, 1.5 * math.sin(t)), (0, 4.2, 0), .13, .17)
            rod(a, "Tie", "brass", (.82 * math.cos(t), 1.9, .82 * math.sin(t)), (0, 1.9, 0), .06)
        lathe(a, "Head", "brass", [(0, 3.9), (.35, 3.95), (.3, 4.4), (.15, 4.6), (0, 4.6)], seg=12)
        rod(a, "Tube", "brass", (0, 4.55, 1.2), (0, 4.95, -1.3), .3, .36, seg=14)
        rod(a, "Objective", "sea_iron", (0, 4.93, -1.2), (0, 5.05, -1.95), .44, .46, seg=14)
        rod(a, "Lens", "sea_tint", (0, 5.045, -1.93), (0, 5.05, -1.97), .38, .38, seg=14)
        rod(a, "Eye", "sea_iron", (0, 4.57, 1.1), (0, 4.45, 1.85), .17, .17, seg=10)
        for z, y in ((.55, 4.66), (-.75, 4.86)):
            rod(a, "Band", "sea_iron", (0, y, z), (0, y + .02, z - .15), .36, .36, seg=14)


def sacks():
    with A("Sacks", IN, notes="two sacks and a basket of floats") as a:
        for x, z, s, sd in ((-1.1, 0, 1.0, 1), (.7, .4, .85, 4)):
            prof = [(0, 0), (.9, .05), (1.1, .5), (1.0, 1.4), (.7, 1.9), (.25, 2.15), (.42, 2.55), (0, 2.45)]
            lathe(a, "Sack", "board", [(r * s, y * s) for r, y in prof], (x, 0, z), seg=10, smooth=False)
            lathe(a, "Tie", "rug_cream", [(.27 * s, 2.08 * s), (.34 * s, 2.15 * s), (.27 * s, 2.22 * s)], (x, 0, z), seg=10)
        lathe(a, "Basket", "teak", [(0, 0), (.75, 0), (.95, 1.0), (1.0, 1.1), (.85, 1.1), (.78, .9), (0, .85)], (.2, 0, -1.5),
              seg=14, smooth=False)
        for x, z, c in ((.0, -1.6, "lighthouse_buoy_red"), (.6, -1.35, "paint_w"), (.05, -1.1, "sea_tint")):
            blob(a, "Ball", c, (x, 1.2, z), (.42, .42, .42), jag=0)


def geranium():
    with A("SillPot", IN, notes="geranium in a clay pot, for a window sill") as a:
        lathe(a, "Pot", "lighthouse_roof", [(0, 0), (.24, 0), (.34, .5), (.39, .52), (.39, .64), (.3, .64), (0, .55)], seg=12,
              smooth=False)
        for i in range(10):
            t = i * 2.4
            x, z = .24 * math.cos(t), .2 * math.sin(t)
            blob(a, "Leaf", "leaf" if i % 2 else "leaf_lt", (x, .75 + (i % 4) * .08, z), (.2, .1, .2), sub=1, jag=.15, seed=i)
            if i % 3 == 0:
                rod(a, "Stem", "leaf_dk", (x * .5, .6, z * .5), (x, 1.15, z), .03, seg=4)
                blob(a, "Bloom", "sea_red", (x, 1.18, z), (.14, .11, .14), sub=1, jag=.2, seed=i)


# ------------------------------------------------------------------ build
surf()
stack("StackA", 9, 26, 3, grass=True)
stack("StackB", 6, 14, 8)
stack("StackC", 4, 7, 15)
whitecaps()
jetty()
steps()
rowboat()
buoy("BuoyRed", "lighthouse_buoy_red", "can")
buoy("BuoyGreen", "lighthouse_buoy_green", "cone")
buoy("BuoyLamp", "lighthouse_buoy_red", "lamp")
trawler()
sailboat()
gull("Gull", False)
gull("GullFlying", True)
thrift()
lobster_pots()
winch()
foghorn()
chain_posts()
headland()
island()
wall_chart()
painting()
life_ring()
ships_wheel()
wall_lantern()
wall_shelf()
oars()
net_floats()
bunting()
rug("RugRound", 5.0, ("rug_red", "rug_cream", "rug_blue", "rug_red", "rug_cream", "rug_blue"))
rug("RugRoundBlue", 4.2, ("rug_blue", "rug_cream", "rug_red", "rug_blue", "rug_cream", "rug_red"))
bin_()
telescope()
sacks()
geranium()
for k, v in offsets.items():
    print("OFFSET", k, tuple(round(c, 3) for c in v))
lib.finish(gap=8, render=False)
