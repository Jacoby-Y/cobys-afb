"""Cleaning Contracts - suburban house: YARD + STREET (everything outside the house footprint).

Run: blender --background --factory-startup --python HouseYard.py
Follows reference/suburban-house/HOUSE_SPEC.md ("Yard / site"). 1 Blender unit = 1 stud, Z up, front/street = -Y,
origin = lot origin on the ground. Everything is modelled in place at world coordinates (never recentred).
Writes HouseYard.blend, HouseYard.glb, HouseYard_parts.json, HouseYardPalette.png next to this script.
Review renders: HouseYard_render.py -> renders/yard_*.png.

Cleaning surfaces (CA_*) are flat axis-aligned boxes (bottom Z 0, exact top Z from the spec). Some have
their top face cut into a flat grid only to colour joints / stripes / pavers; the shape stays one box.
Colours: one palette texture, every face UV'd to a palette cell centre (same pattern as Assets/Van/Van.py).
"""

import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = os.path.dirname(os.path.abspath(__file__))
R = math.radians
TAU = math.tau

# role: (sRGB hex, Roblox material hint)
PAL = {
    "grass": ("7CBF50", "Grass"),
    "grass2": ("72B548", "Grass"),
    "soil": ("6B5138", "Ground"),
    "concrete": ("DAD5CC", "Concrete"),
    "joint": ("B9B2A6", "Concrete"),
    "concrete_side": ("C6BFB3", "Concrete"),
    "curb": ("CEC8BD", "Concrete"),
    "asphalt": ("3D4045", "Asphalt"),
    "asphalt_side": ("303236", "Asphalt"),
    "line_y": ("F0C02E", "SmoothPlastic"),
    "line_w": ("ECECE4", "SmoothPlastic"),
    "mulch": ("5B3A24", "Ground"),
    "mulch2": ("4B301E", "Ground"),
    "edging": ("A39A8E", "Slate"),
    "gravel": ("ABA498", "Pebble"),
    "gravel2": ("A0998C", "Pebble"),
    "stone": ("B3AC9F", "Slate"),
    "paver1": ("CDBBA2", "Pavement"),
    "paver2": ("BCA88D", "Pavement"),
    "paver_edge": ("A08F79", "Pavement"),
    "fence": ("A8774C", "WoodPlanks"),
    "fence2": ("9A6C44", "WoodPlanks"),
    "post": ("8A6140", "Wood"),
    "bark": ("6E4C34", "Wood"),
    "bark2": ("5E402C", "Wood"),
    "leaf1": ("4F9B3D", "LeafyGrass"),
    "leaf2": ("62B046", "LeafyGrass"),
    "leaf3": ("3F8634", "LeafyGrass"),
    "leaf4": ("78BE4E", "LeafyGrass"),
    "blossom1": ("F3A9C4", "LeafyGrass"),
    "blossom2": ("E68AAE", "LeafyGrass"),
    "shrub1": ("3E7E36", "LeafyGrass"),
    "shrub2": ("4F9342", "LeafyGrass"),
    "fl_red": ("E2474F", "SmoothPlastic"),
    "fl_yel": ("F6D03C", "SmoothPlastic"),
    "fl_pur": ("9C6BD8", "SmoothPlastic"),
    "fl_wht": ("F7F3EA", "SmoothPlastic"),
    "fl_org": ("F28D3A", "SmoothPlastic"),
    "bin_trash": ("3B4046", "Plastic"),
    "bin_trash_lid": ("2C3035", "Plastic"),
    "bin_rec": ("2F70C6", "Plastic"),
    "bin_rec_lid": ("F2C230", "Plastic"),
    "rubber": ("222326", "Rubber"),
    "metal": ("8E949B", "Metal"),
    "dark": ("26282B", "Metal"),
    "lamp": ("FFF1C8", "Neon"),
    "hydrant": ("D6352D", "Metal"),
    "hydrant_cap": ("E9E3D6", "Metal"),
    "mailbox": ("2B2E33", "Metal"),
    "flag": ("D23A2E", "Metal"),
    "umbrella": ("2E9C94", "Fabric"),
    "umbrella2": ("F3EEE1", "Fabric"),
    "furn": ("F1EFE9", "Metal"),
    "furn_dk": ("4B5864", "Metal"),
    "steel": ("B5BCC4", "Metal"),
    "pot": ("C46C43", "Plastic"),
    "pot2": ("A85A37", "Plastic"),
    "shed": ("94A8B8", "WoodPlanks"),
    "shed_roof": ("4B4E54", "Slate"),
    "trim": ("F3F1EA", "SmoothPlastic"),
    "glass": ("9CC8DE", "Glass"),
    "plank": ("C99E66", "Wood"),
    "swing": ("3F7DB8", "Metal"),
    "tomato": ("D7402F", "SmoothPlastic"),
    "cabbage": ("A6CF6C", "LeafyGrass"),
}
NAMES = list(PAL)
GRID, CELL = 9, 8          # 9 x 9 cells of 8 px = 72 x 72 texture
assert len(NAMES) <= GRID * GRID

# ---------------------------------------------------------------- spec boxes (X0, X1, Y0, Y1, top Z)
FOOTPRINTS = {
    "MainHouse": (-36, 44, -10, 46),
    "Garage": (-70, -36, -10, 30),
    "Porch": (-10, 18, -20, -10),
}
BALCONY = (6, 36, 46, 54)          # keep anything taller than 10 out of here
CA = {
    "CA_PressureWash_Sidewalk": (-110, 90, -68, -62, 0.3),
    "CA_PressureWash_Driveway": (-68, -38, -62, -12, 0.3),     # + Driveway_Ramp Y -12 -> -10 (0.3 -> 0.6)
    "CA_PressureWash_Walkway": (0, 6, -62, -20, 0.3),
    "CA_PressureWash_WalkwayBranch": (-38, 0, -32, -28, 0.3),  # branch to the driveway at Y -30
    "CA_PressureWash_Patio": (-20, 30, 46, 64, 0.3),
    "CA_Leaves_FrontLawnL": (-38, 0, -62, -32, 0.2),           # south of the branch
    "CA_Leaves_FrontLawnL2": (-38, 0, -28, -20, 0.2),          # north of the branch
    "CA_Leaves_FrontLawnR": (6, 60, -62, -20, 0.2),
    "CA_Leaves_SideYard": (44, 60, -10, 45.5, 0.2),            # fence + gate line Y 45.5 -> 46
    "CA_Leaves_Backyard1": (-70, -20, 46, 64, 0.2),
    "CA_Leaves_Backyard2": (-61, -20, 64, 80, 0.2),
    "CA_Leaves_Backyard3": (-70, -61, 72, 80, 0.2),            # behind the shed
    "CA_Leaves_Backyard4": (-20, 30, 64, 72, 0.2),             # between patio and vegetable beds
    "CA_Leaves_Backyard5": (30, 60, 46, 80, 0.2),
    "CA_Leaves_BehindGarage": (-70, -36, 30, 46, 0.2),
}
SHED = (-71, -61, 64, 72)          # centre (-66, 68), 10 x 8
GARDEN = (-20, 30, 72, 80)         # vegetable-bed strip along the back fence
STREET_TOP, CURB_TOP, GRAVEL_TOP, MULCH_TOP, GARDEN_TOP = 0.15, 0.45, 0.18, 0.35, 0.25


def hexrgb(h):
    return [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]


def cell_uv(i):
    return ((i % GRID + 0.5) / GRID, 1 - (i // GRID + 0.5) / GRID)


def basis(o, u, v, w):
    return Matrix(((u[0], v[0], w[0], o[0]), (u[1], v[1], w[1], o[1]), (u[2], v[2], w[2], o[2]), (0, 0, 0, 1)))


XZ = basis((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))   # outline in (x, z), extruded along +Y
YZ = basis((0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))   # outline in (y, z), extruded along +X


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def signed_area(o):
    return sum(o[i][0] * o[(i + 1) % len(o)][1] - o[(i + 1) % len(o)][0] * o[i][1] for i in range(len(o))) / 2


def ngon(cx, cy, r, n, ph=0.0):
    return [(cx + r * math.cos(ph + TAU * k / n), cy + r * math.sin(ph + TAU * k / n)) for k in range(n)]


# ---------------------------------------------------------------- builder
class B:
    def __init__(s):
        s.bm = bmesh.new()
        s.col = s.bm.faces.layers.int.new("pal")
        s.flat = False

    def snap(s):
        return set(s.bm.faces)

    def new(s, before):
        return [f for f in s.bm.faces if f not in before]

    def paint(s, faces, c):
        k = NAMES.index(c)
        for f in faces:
            f[s.col] = k

    def prism(s, outline, M, d0, d1, col, top=None):
        bm = s.bm
        before = s.snap()
        if signed_area(outline) < 0:
            outline = outline[::-1]
        a = [bm.verts.new(M @ Vector((u, v, d0))) for u, v in outline]
        b = [bm.verts.new(M @ Vector((u, v, d1))) for u, v in outline]
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(a[::-1])
        ft = bm.faces.new(b)
        nf = s.new(before)
        s.paint(nf, col)
        if top:
            s.paint([ft], top)
        return nf

    def box(s, lo, hi, col, top=None):
        return s.prism(rect(lo[0], lo[1], hi[0], hi[1]), Matrix(), lo[2], hi[2], col, top)

    def hexa(s, pts, col, top=None):
        """8 corners: bottom 4 CCW (from above) then the top 4 above them."""
        bm = s.bm
        v = [bm.verts.new(Vector(p)) for p in pts]
        fs = [bm.faces.new((v[0], v[3], v[2], v[1])), bm.faces.new((v[4], v[5], v[6], v[7]))]
        for i in range(4):
            j = (i + 1) % 4
            fs.append(bm.faces.new((v[i], v[j], v[j + 4], v[i + 4])))
        s.paint(fs, col)
        if top:
            s.paint([fs[1]], top)
        return fs

    def gbox(s, x0, x1, y0, y1, z0, z1, xc, yc, topfn, side):
        """Box whose (flat) top is a grid of quads coloured by topfn(cx, cy). Closed solid."""
        bm = s.bm
        xs = sorted(set([x0, x1] + [x for x in xc if x0 + 1e-6 < x < x1 - 1e-6]))
        ys = sorted(set([y0, y1] + [y for y in yc if y0 + 1e-6 < y < y1 - 1e-6]))
        V = [[bm.verts.new((x, y, z1)) for y in ys] for x in xs]
        nx, ny = len(xs) - 1, len(ys) - 1
        for i in range(nx):
            for j in range(ny):
                f = bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
                f[s.col] = NAMES.index(topfn((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2))
        b00, b10 = bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0))
        b11, b01 = bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0))
        fs = [bm.faces.new((b00, b01, b11, b10)),
              bm.faces.new([b00, b10] + [V[i][0] for i in range(nx, -1, -1)]),
              bm.faces.new([b10, b11] + [V[nx][j] for j in range(ny, -1, -1)]),
              bm.faces.new([b11, b01] + [V[i][ny] for i in range(nx + 1)]),
              bm.faces.new([b01, b00] + [V[0][j] for j in range(ny + 1)])]
        s.paint(fs, side)

    def lathe(s, prof, segs, col, M=Matrix(), phase=0.0):
        """prof [(r, z)] revolved about local Z; r = 0 -> pole."""
        bm = s.bm
        before = s.snap()
        rings = []
        for r, z in prof:
            if r < 1e-7:
                rings.append([bm.verts.new(M @ Vector((0, 0, z)))])
            else:
                rings.append([bm.verts.new(M @ Vector((r * math.cos(phase + TAU * j / segs),
                                                        r * math.sin(phase + TAU * j / segs), z)))
                              for j in range(segs)])
        for A, Bv in zip(rings, rings[1:]):
            for j in range(segs):
                j2 = (j + 1) % segs
                if len(A) == 1 and len(Bv) == 1:
                    continue
                if len(A) == 1:
                    bm.faces.new((A[0], Bv[j2], Bv[j]))
                elif len(Bv) == 1:
                    bm.faces.new((A[j], A[j2], Bv[0]))
                else:
                    bm.faces.new((A[j], A[j2], Bv[j2], Bv[j]))
        if len(rings[0]) > 1:
            bm.faces.new(rings[0][::-1])
        if len(rings[-1]) > 1:
            bm.faces.new(rings[-1])
        nf = s.new(before)
        s.paint(nf, col)
        return nf

    def cyl(s, c, r, z0, z1, col, segs=8, r1=None, phase=0.0):
        return s.lathe([(r, z0), (r if r1 is None else r1, z1)], segs, col, Matrix.Translation(Vector(c)), phase)

    def rod(s, a, b, r, col, segs=6):
        a, b = Vector(a), Vector(b)
        d = b - a
        L = d.length
        q = d.normalized().to_track_quat("Z", "X")
        M = Matrix.Translation(a) @ q.to_matrix().to_4x4()
        return s.lathe([(r, 0), (r, L)], segs, col, M)

    def blob(s, c, r, col, sc=(1, 1, 1), sub=1, jit=0.12, rng=None, rz=0.0):
        """Faceted stylised canopy / shrub lump (jittered icosphere)."""
        bm = s.bm
        before = s.snap()
        res = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0, matrix=Matrix(), calc_uvs=False)
        rot = Matrix.Rotation(rz, 3, "Z")
        for v in res["verts"]:
            p = v.co.copy()
            if rng is not None:
                p *= 1 + rng.uniform(-jit, jit)
            p = rot @ Vector((p.x * sc[0], p.y * sc[1], p.z * sc[2]))
            v.co = p * r + Vector(c)
        nf = s.new(before)
        s.paint(nf, col)
        return nf


# ---------------------------------------------------------------- materials / objects
def make_palette():
    res = GRID * CELL
    img = bpy.data.images.new("HouseYardPalette", res, res, alpha=False)
    px = [0.0] * (res * res * 4)
    for i, n in enumerate(NAMES):
        c = hexrgb(PAL[n][0])
        cx, cy = i % GRID, i // GRID
        for y in range(res - (cy + 1) * CELL, res - cy * CELL):
            for x in range(cx * CELL, cx * CELL + CELL):
                o = (y * res + x) * 4
                px[o:o + 4] = [c[0], c[1], c[2], 1.0]
    img.pixels = px
    img.filepath_raw = os.path.join(OUT, "HouseYardPalette.png")
    img.file_format = "PNG"
    img.save()
    img.pack()
    m = bpy.data.materials.new("HouseYardPalette")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.8
    return m


PALMAT = None
OBJS = []
META = {}


def finish(name, b, origin=None, flat=False, meta=None):
    assert name not in META and bpy.data.objects.get(name) is None, "duplicate name " + name
    bm = b.bm
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    if origin is not None:
        bmesh.ops.translate(bm, verts=bm.verts, vec=-Vector(origin))
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        u = cell_uv(f[b.col])
        for l in f.loops:
            l[uv].uv = u
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(PALMAT)
    for p in me.polygons:
        p.use_smooth = not flat
    if not flat:
        me.set_sharp_from_angle(angle=R(32))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if origin is not None:
        ob.location = Vector(origin)
    OBJS.append(ob)
    META[name] = meta or {}
    return ob


def single(name, fn, **kw):
    b = B()
    fn(b)
    return finish(name, b, **kw)


# ---------------------------------------------------------------- cleaning surfaces + ground
def build_ground():
    # street: asphalt with yellow centre dashes and white edge lines painted into the flat top
    xc, yc = [], [-90.9, -90.4, -81.25, -80.75, -71.6, -71.1]
    x = -110 + 2
    dashes = []
    while x + 6 <= 90:
        dashes.append((x, x + 6))
        xc += [x, x + 6]
        x += 12

    def street_top(cx, cy):
        if -90.9 < cy < -90.4 or -71.6 < cy < -71.1:
            return "line_w"
        if -81.25 < cy < -80.75 and any(a < cx < b for a, b in dashes):
            return "line_y"
        return "asphalt"
    b = B()
    b.gbox(-110, 90, -92, -70, 0, STREET_TOP, xc, yc, street_top, "asphalt_side")
    finish("Street", b, meta={"note": "asphalt top Z 0.15, centre dashes + edge lines are faces of the flat top"})

    # curb with the driveway apron cut (X -68 -> -38), 1-stud taper at each side of the cut
    b = B()
    b.box((-110, -70, 0), (-69, -68, CURB_TOP), "curb")
    b.box((-37, -70, 0), (90, -68, CURB_TOP), "curb")
    for xa, xb, za, zb in ((-69, -68, CURB_TOP, 0.3), (-38, -37, 0.3, CURB_TOP)):
        b.hexa([(xa, -70, 0), (xb, -70, 0), (xb, -68, 0), (xa, -68, 0),
                (xa, -70, za), (xb, -70, zb), (xb, -68, zb), (xa, -68, za)], "curb")
    finish("Curb", b)
    single("Driveway_Apron", lambda b: b.hexa(
        [(-68, -70, 0), (-38, -70, 0), (-38, -68, 0), (-68, -68, 0),
         (-68, -70, STREET_TOP + 0.02), (-38, -70, STREET_TOP + 0.02), (-38, -68, 0.3), (-68, -68, 0.3)],
        "concrete_side", "concrete"), meta={"note": "sloped apron in the curb cut, street 0.17 -> sidewalk 0.3"})

    def joints(step, x0, x1, w=0.3):
        cuts, js = [], []
        x = x0 + step
        while x < x1 - 1:
            cuts += [x - w / 2, x + w / 2]
            js.append(x)
            x += step
        return cuts, js

    # sidewalk with joints every 6
    xc, js = joints(6, -110, 90)
    b = B()
    b.gbox(-110, 90, -68, -62, 0, 0.3, xc, [], lambda cx, cy: "joint" if any(abs(cx - j) < 0.2 for j in js) else "concrete",
           "concrete_side")
    finish("CA_PressureWash_Sidewalk", b)

    # driveway: two panels across, joints every 10 along
    yc, jy = joints(10, -62, -12)
    xc2 = [-53.15, -52.85]
    b = B()
    b.gbox(-68, -38, -62, -12, 0, 0.3, xc2, yc,
           lambda cx, cy: "joint" if (abs(cx + 53) < 0.2 or any(abs(cy - j) < 0.2 for j in jy)) else "concrete",
           "concrete_side")
    finish("CA_PressureWash_Driveway", b)
    single("Driveway_Ramp", lambda b: b.hexa(
        [(-68, -12, 0), (-38, -12, 0), (-38, -10, 0), (-68, -10, 0),
         (-68, -12, 0.3), (-38, -12, 0.3), (-38, -10, 0.6), (-68, -10, 0.6)], "concrete_side", "concrete"),
        meta={"note": "ramp driveway 0.3 -> garage floor 0.6 over the last 2 studs"})

    yc, jy = joints(6, -62, -20)
    b = B()
    b.gbox(0, 6, -62, -20, 0, 0.3, [], yc, lambda cx, cy: "joint" if any(abs(cy - j) < 0.2 for j in jy) else "concrete",
           "concrete_side")
    finish("CA_PressureWash_Walkway", b)
    xc, jx = joints(6, -38, 0)
    b = B()
    b.gbox(-38, 0, -32, -28, 0, 0.3, xc, [], lambda cx, cy: "joint" if any(abs(cx - j) < 0.2 for j in jx) else "concrete",
           "concrete_side")
    finish("CA_PressureWash_WalkwayBranch", b)

    # patio: one flat box, top cut into 2.5 x 2 pavers (staggered two-tone, darker soldier border)
    xs = [-20 + 2.5 * i for i in range(1, 20)]
    ys = [46 + 2 * j for j in range(1, 9)] + [46.8, 63.2]
    xs += [-19.2, 29.2]

    def paver(cx, cy):
        if cx < -19.2 or cx > 29.2 or cy > 63.2:
            return "paver_edge"
        i, j = int((cx + 20) // 2.5), int((cy - 46) // 2)
        return "paver1" if (i + j) % 2 == 0 else "paver2"
    b = B()
    b.gbox(-20, 30, 46, 64, 0, 0.3, xs, ys, paver, "paver_edge")
    finish("CA_PressureWash_Patio", b)

    # lawns: flat boxes, top cut into mowing stripes
    for name, (x0, x1, y0, y1, zt) in CA.items():
        if not name.startswith("CA_Leaves"):
            continue
        along_y = (x1 - x0) >= (y1 - y0)
        cuts = [x0 + 4 * k for k in range(1, int((x1 - x0) / 4) + 1)] if along_y else \
               [y0 + 4 * k for k in range(1, int((y1 - y0) / 4) + 1)]
        if along_y:
            fn = (lambda x0_: (lambda cx, cy: "grass" if int((cx - x0_) // 4) % 2 == 0 else "grass2"))(x0)
            xc, yc = cuts, []
        else:
            fn = (lambda y0_: (lambda cx, cy: "grass" if int((cy - y0_) // 4) % 2 == 0 else "grass2"))(y0)
            xc, yc = [], cuts
        b = B()
        b.gbox(x0, x1, y0, y1, 0, zt, xc, yc, fn, "soil")
        finish(name, b)

    # gravel strip (left edge) + the 2-stud strip between it and the driveway
    rng = random.Random(7)
    spots = {}

    def grav(cx, cy):
        k = (round(cx, 2), round(cy, 2))
        if k not in spots:
            spots[k] = "gravel2" if rng.random() < 0.35 else "gravel"
        return spots[k]
    b = B()
    b.gbox(-80, -70, -62, 80, 0, GRAVEL_TOP, [-80 + 1.25 * k for k in range(1, 8)], [-62 + 1.25 * k for k in range(1, 113)], grav, "gravel2")
    finish("Gravel_LeftStrip", b)
    b = B()
    b.gbox(-70, -68, -62, -10, 0, GRAVEL_TOP, [-69], [-62 + 1.25 * k for k in range(1, 41)], grav, "gravel2")
    finish("Gravel_DrivewayEdge", b)

    # gate threshold stone in the fence line (Y 45.5 -> 46) under the side gate
    single("Fence_GateStone", lambda b: b.box((50, 45.5, 0), (55, 46, 0.25), "stone"))


# ---------------------------------------------------------------- plants
def tree(prefix, x, y, z0, trunk, canopy, rng, branches=True):
    """trunk: (r_base, r_top, height). canopy: [(dx, dy, dz, r, (sx, sy, sz), colour)]."""
    rb, rt, h = trunk
    b = B()
    b.lathe([(rb * 1.35, z0 - 0.1), (rb, z0 + 0.8), (rt * 1.15, z0 + h * 0.6), (rt, z0 + h)], 8, "bark",
            Matrix.Translation((x, y, 0)), phase=0.2)
    if branches:
        for dx, dy, dz, r, sc, col in canopy[1:4]:
            a = Vector((x, y, z0 + h * 0.7))
            e = Vector((x + dx * 0.7, y + dy * 0.7, z0 + dz * 0.85))
            b.rod(a, e, rt * 0.55, "bark2", 6)
    finish(prefix + "_Trunk", b)
    b = B()
    for dx, dy, dz, r, sc, col in canopy:
        b.blob((x + dx, y + dy, z0 + dz), r, col, sc, sub=2, jit=0.1, rng=rng, rz=rng.uniform(0, 3))
    finish(prefix + "_Canopy", b, flat=True)


def build_trees():
    rng = random.Random(11)
    L1, L2, L3, L4 = "leaf1", "leaf2", "leaf3", "leaf4"
    tree("Tree_Shade", 34, -40, 0.2, (1.5, 0.95, 12), [
        (0, 0, 17, 6.8, (1.1, 1.05, 0.78), L1),
        (-5.2, 1.5, 14.2, 4.4, (1, 1, 0.85), L2),
        (5.0, -1.5, 14.6, 4.6, (1, 1, 0.85), L3),
        (0.8, 5.0, 15.0, 4.2, (1, 1, 0.85), L2),
        (-1.5, -5.0, 15.4, 4.0, (1, 1, 0.85), L1),
        (0.5, 0.8, 21.0, 3.8, (1, 1, 0.8), L4),
    ], rng)
    tree("Tree_Ornamental", -20, -46, 0.2, (0.6, 0.38, 5.5), [
        (0, 0, 8.2, 3.4, (1.1, 1.1, 0.75), "blossom1"),
        (-2.4, 0.8, 7.2, 2.3, (1, 1, 0.85), "blossom2"),
        (2.2, -0.9, 7.5, 2.4, (1, 1, 0.85), "blossom1"),
        (0.3, 2.4, 7.8, 2.1, (1, 1, 0.85), "blossom2"),
        (0, -0.2, 10.2, 2.0, (1, 1, 0.8), "blossom1"),
    ], rng)
    tree("Tree_BackLeft", -42, 70, 0.2, (1.0, 0.65, 8), [
        (0, 0, 12.2, 5.0, (1.05, 1.05, 0.85), L3),
        (-3.6, 1.0, 10.6, 3.2, (1, 1, 0.9), L1),
        (3.4, -0.8, 10.8, 3.3, (1, 1, 0.9), L2),
        (0.5, 3.2, 11.2, 3.0, (1, 1, 0.9), L1),
        (0.2, 0, 15.6, 2.8, (1, 1, 0.85), L4),
    ], rng)
    tree("Tree_BackRight", 49, 55, 0.2, (0.95, 0.6, 7.5), [
        (0, 0, 11.6, 4.8, (1.05, 1.05, 0.85), L1),
        (-3.3, 0.6, 10.2, 3.0, (1, 1, 0.9), L2),
        (3.2, -0.6, 10.4, 3.1, (1, 1, 0.9), L3),
        (0.4, 3.0, 10.8, 2.9, (1, 1, 0.9), L2),
        (0, -0.3, 14.8, 2.6, (1, 1, 0.85), L4),
    ], rng)


def bush(b, x, y, z0, r, rng, col=None):
    col = col or rng.choice(["shrub1", "shrub2"])
    b.blob((x, y, z0 + r * 0.86), r, col, (1.0, 0.9, 0.78), sub=1, jit=0.14, rng=rng, rz=rng.uniform(0, 3))
    b.blob((x + r * 0.35, y - r * 0.2, z0 + r * 1.3), r * 0.6, col, (1, 1, 0.85), sub=1, jit=0.14, rng=rng)


def flowers(b, x, y, z0, rng, col):
    b.blob((x, y, z0 + 0.35), 0.75, "shrub2", (1, 1, 0.6), sub=1, jit=0.15, rng=rng)
    for k in range(4):
        a = TAU * k / 4 + rng.uniform(-0.4, 0.4)
        b.blob((x + 0.5 * math.cos(a), y + 0.5 * math.sin(a), z0 + 0.8 + rng.uniform(0, 0.25)), 0.3, col,
               (1, 1, 0.8), sub=0)


def build_beds():
    rng = random.Random(23)
    # mulch beds with stone edging on the lawn side (+ the outer end); none against the house or porch
    for tag, x0, x1, path in (("L", -38, -10, None), ("R", 18, 60, (51, 54))):
        b = B()
        rngm = random.Random(5 if tag == "L" else 6)
        mx0, mx1 = (x0 + 0.5, x1) if tag == "L" else (x0, x1 - 0.5)
        b.gbox(mx0, mx1, -19.5, -10, 0, MULCH_TOP, [x0 + 2 * k for k in range(1, int((x1 - x0) / 2))], [-15, -12.5],
               lambda cx, cy: "mulch2" if rngm.random() < 0.3 else "mulch", "mulch2")
        finish("Bed_Front" + tag + "_Mulch", b)
        b = B()
        segs = [(x0, x1)] if path is None else [(x0, path[0]), (path[1], x1)]
        for a, c in segs:
            b.box((a, -20, 0), (c, -19.5, 0.5), "edging")
        if tag == "L":
            b.box((-38, -19.5, 0), (-37.5, -10, 0.5), "edging")
        else:
            b.box((59.5, -19.5, 0), (60, -10, 0.5), "edging")
        finish("Bed_Front" + tag + "_Edging", b)
        b = B()
        xs = list(range(int(x0) + 3, int(x1) - 1, 4))
        for x in xs:
            if path and path[0] - 1.5 < x < path[1] + 1.5:
                continue
            bush(b, x + rng.uniform(-0.3, 0.3), -12.6, MULCH_TOP - 0.05, rng.uniform(1.25, 1.6), rng)
        finish("Bed_Front" + tag + "_Shrubs", b, flat=True)
        b = B()
        cols = ["fl_red", "fl_yel", "fl_pur", "fl_wht", "fl_org"]
        for i, x in enumerate(range(int(x0) + 2, int(x1) - 1, 3)):
            if path and path[0] - 1 < x < path[1] + 1:
                continue
            flowers(b, x + 0.5, -16.8 + rng.uniform(-0.4, 0.4), MULCH_TOP - 0.05, rng, cols[i % len(cols)])
        finish("Bed_Front" + tag + "_Flowers", b, flat=True)

    # backyard bushes
    b = B()
    for x, y, r in ((-33, 48.6, 1.5), (-28.5, 48.4, 1.3), (-24, 48.7, 1.4), (39, 48.5, 1.4), (42, 48.4, 1.2),
                    (57.6, 77.6, 1.6), (-57.4, 77.6, 1.5), (-66.5, 33, 1.5), (-40, 33, 1.4), (57.5, 62, 1.5)):
        bush(b, x, y, 0.15, r, rng)
    finish("Backyard_Bushes", b, flat=True)


def build_stepping_stones():
    rng = random.Random(31)
    b = B()
    for k, y in enumerate([-17.8, -14.0] + [-10.5 + 3.2 * i for i in range(18)]):
        if y > 44.4:
            break
        x = 52.5 + (0.45 if k % 2 else -0.45) + rng.uniform(-0.2, 0.2)
        z0 = MULCH_TOP - 0.1 if y < -10 else 0.12
        b.prism(ngon(x, y, 1.15, 7, rng.uniform(0, 1)), Matrix(), z0, z0 + 0.2, "stone")
    finish("SideYard_SteppingStones", b, flat=True)


# ---------------------------------------------------------------- street furniture
def build_street_props():
    # street lamp on the sidewalk
    b = B()
    x, y = -24, -66.8
    b.box((x - 0.7, y - 0.7, 0.3), (x + 0.7, y + 0.7, 1.0), "dark")
    b.cyl((x, y, 0), 0.42, 1.0, 15.5, "dark", 8, r1=0.28)
    b.rod((x, y, 15.0), (x, y - 3.6, 16.2), 0.16, "dark", 6)
    b.box((x - 0.8, y - 4.8, 15.7), (x + 0.8, y - 3.0, 16.6), "dark")
    b.box((x - 0.65, y - 4.65, 15.5), (x + 0.65, y - 3.15, 15.7), "lamp")
    finish("StreetLamp", b)
    # fire hydrant
    b = B()
    x, y = 26, -66.6
    b.lathe([(0.55, 0.3), (0.55, 0.55), (0.4, 0.6), (0.4, 2.3), (0.5, 2.35), (0.5, 2.5), (0.3, 2.85), (0.0, 2.95)],
            10, "hydrant", Matrix.Translation((x, y, 0)))
    b.cyl((x, y, 0), 0.12, 2.95, 3.15, "hydrant", 6)
    for d in ((1, 0), (-1, 0), (0, -1)):
        r = 0.22 if d[1] == 0 else 0.3
        b.rod((x + 0.3 * d[0], y + 0.3 * d[1], 1.7), (x + 0.75 * d[0], y + 0.75 * d[1], 1.7), r, "hydrant", 8)
        b.rod((x + 0.75 * d[0], y + 0.75 * d[1], 1.7), (x + 0.85 * d[0], y + 0.85 * d[1], 1.7), r * 0.8,
              "hydrant_cap", 8)
    finish("FireHydrant", b)
    # mailbox at (+10, -64), door facing the street
    x, y = 10, -64
    # arched box: outline in (x, z), extruded along +Y
    out = [(x - 0.6, 3.6), (x + 0.6, 3.6)] + [(x + 0.6 * math.cos(math.pi * k / 6), 4.2 + 0.6 * math.sin(math.pi * k / 6))
                                                 for k in range(7)]
    b = B()
    b.box((x - 0.25, y - 0.25, 0.3), (x + 0.25, y + 0.25, 3.6), "post")
    b.box((x - 0.5, y - 0.9, 3.4), (x + 0.5, y + 0.9, 3.6), "post")
    b.prism(out, XZ, y - 1.1, y + 1.0, "mailbox")
    b.box((x + 0.6, y + 0.3, 4.0), (x + 0.7, y + 0.45, 5.4), "flag")
    b.box((x + 0.6, y + 0.45, 4.9), (x + 0.7, y + 1.0, 5.4), "flag")
    b.box((x - 0.12, y - 1.18, 4.1), (x + 0.12, y - 1.1, 4.5), "metal")
    finish("Mailbox", b)


# ---------------------------------------------------------------- outdoor wheelie bins
def build_bin(tag, cx, cy, body, lid):
    """Front faces -X (open strip), hinge + wheels + handle on the +X (garage wall) side."""
    b = B()
    w0, w1, d0, d1, h = 1.0, 1.15, 1.25, 1.4, 3.6      # half sizes X/Y at bottom and top, height
    b.hexa([(cx - w0, cy - d0, 0.2), (cx + w0, cy - d0, 0.2), (cx + w0, cy + d0, 0.2), (cx - w0, cy + d0, 0.2),
            (cx - w1, cy - d1, h), (cx + w1, cy - d1, h), (cx + w1, cy + d1, h), (cx - w1, cy + d1, h)], body)
    b.box((cx - w1 - 0.08, cy - d1 - 0.08, h - 0.35), (cx + w1 + 0.08, cy + d1 + 0.08, h), body)   # top rim
    b.box((cx - 0.9, cy - 0.9, 0), (cx - 0.5, cy + 0.9, 0.25), body)                                # front foot
    b.box((cx + w0 - 0.1, cy - d0, 0.2), (cx + w0 + 0.35, cy + d0, 1.0), body)                       # axle housing
    b.rod((cx + 1.15, cy - 1.45, 0.42), (cx + 1.15, cy + 1.45, 0.42), 0.08, "metal", 6)
    for s in (-1, 1):
        b.lathe([(0.42, -0.15), (0.42, 0.15)], 10, "rubber",
                Matrix.Translation((cx + 1.15, cy + s * 1.32, 0.42)) @ Matrix.Rotation(R(90), 4, "X"))
    b.rod((cx + w1 + 0.25, cy - 1.0, h - 0.15), (cx + w1 + 0.25, cy + 1.0, h - 0.15), 0.1, body, 6)  # handle
    for s in (-1, 1):
        b.box((cx + w1, cy + s * 1.0 - 0.1, h - 0.3), (cx + w1 + 0.3, cy + s * 1.0 + 0.1, h - 0.05), body)
    finish("Bin_Outdoor" + tag, b, origin=(cx, cy, 0),
           meta={"pivot": "bottom centre", "front": "-X (lid opens from the -X side)"})
    hinge = (cx + w1 + 0.05, cy, h + 0.05)
    b = B()
    b.box((cx - w1 - 0.15, cy - d1 - 0.15, h), (cx + w1 + 0.1, cy + d1 + 0.15, h + 0.22), lid)
    b.box((cx - w1 - 0.15, cy - d1 - 0.15, h - 0.25), (cx - w1 + 0.05, cy + d1 + 0.15, h), lid)        # front lip
    b.box((cx - w1 - 0.3, cy - 0.4, h - 0.1), (cx - w1 - 0.15, cy + 0.4, h + 0.15), lid)              # lid grip
    finish("Bin_Outdoor" + tag + "_Lid", b, origin=hinge,
           meta={"pivot": "hinge axis (back top edge, +X side)", "hinge_axis": [0, 1, 0],
                 "open": "rotate about the Y axis through the origin so the -X front edge lifts (about +110 deg)"})


# ---------------------------------------------------------------- fence
def fence_run(b, axis, c0, c1, a0, a1, gaps=(), outer=+1):
    """Privacy fence along `axis` ('x' or 'y') from a0 to a1, occupying c0 -> c1 across it.
    Boards on the outer side (outer=+1 -> c1 side), rails on the inner side, posts every <= 8."""
    H, BW, GAPW = 6.0, 0.95, 0.07

    def B3(a_lo, a_hi, k_lo, k_hi, z0, z1, col):
        if axis == "x":
            b.box((a_lo, k_lo, z0), (a_hi, k_hi, z1), col)
        else:
            b.box((k_lo, a_lo, z0), (k_hi, a_hi, z1), col)
    spans = []
    s = a0
    for g0, g1 in sorted(gaps) + [(a1, a1)]:
        if g0 > s:
            spans.append((s, g0))
        s = g1
    t = c1 - c0
    bo = (c1 - 0.15, c1) if outer > 0 else (c0, c0 + 0.15)
    ri = (c0 + 0.05, c1 - 0.17) if outer > 0 else (c0 + 0.17, c1 - 0.05)
    for s0, s1 in spans:
        n = max(1, math.ceil((s1 - s0) / 8))
        step = (s1 - s0) / n
        posts = [s0 + step * k for k in range(n + 1)]
        for p in posts:
            lo, hi = max(s0, p - 0.25), min(s1, p + 0.25)
            if hi - lo < 0.5:
                lo, hi = (s0, s0 + 0.5) if p == s0 else (s1 - 0.5, s1)
            B3(lo, hi, c0, c1, 0, H + 0.3, "post")
            B3(lo, hi, c0 - 0.05, c1 + 0.05, H + 0.3, H + 0.45, "post")
        for z in (1.2, 4.9):
            B3(s0, s1, ri[0], ri[1], z, z + 0.45, "fence2")
        x = s0
        k = 0
        while x < s1 - 0.05:
            xe = min(s1, x + BW)
            B3(x, xe, bo[0], bo[1], 0.35, H - (0.12 if k % 2 else 0.0), "fence" if k % 3 else "fence2")
            x = xe + GAPW
            k += 1
        B3(s0, s1, bo[0] - 0.02, bo[1] + 0.02, H, H + 0.2, "post")   # top cap board


def build_fence():
    b = B()
    fence_run(b, "x", 80, 80.5, -80.5, 60.5, outer=+1)
    finish("Fence_Back", b)
    b = B()
    fence_run(b, "y", -80.5, -80, 30, 80, outer=-1)
    finish("Fence_Left", b)
    b = B()
    fence_run(b, "y", 60, 60.5, 45.5, 80, outer=+1)
    finish("Fence_Right", b)
    b = B()
    fence_run(b, "x", 30, 30.5, -80, -70, outer=-1)
    finish("Fence_ReturnLeft", b, meta={"note": "left side strip, from the fence to the garage back corner"})
    b = B()
    fence_run(b, "x", 45.5, 46, 44, 60, gaps=[(50, 55)], outer=-1)
    finish("Fence_ReturnRight", b, meta={"note": "right side yard, house corner to the side fence, gate gap X 50 -> 55"})
    # gate (closed), origin on the hinge at X 50
    b = B()
    x0, x1 = 50.1, 54.9
    x = x0
    k = 0
    while x < x1 - 0.05:
        xe = min(x1, x + 0.95)
        b.box((x, 45.5, 0.4), (xe, 45.65, 5.9), "fence" if k % 3 else "fence2")
        x = xe + 0.07
        k += 1
    for z in (1.2, 4.9):
        b.box((x0, 45.65, z), (x1, 45.9, z + 0.45), "fence2")
    # diagonal brace (inside face) as a sheared box
    b.hexa([(x0 + 0.3, 45.65, 1.6), (x0 + 0.9, 45.65, 1.6), (x0 + 0.9, 45.9, 1.6), (x0 + 0.3, 45.65 + 0.25, 1.6),
            (x1 - 0.9, 45.65, 4.9), (x1 - 0.3, 45.65, 4.9), (x1 - 0.3, 45.9, 4.9), (x1 - 0.9, 45.9, 4.9)], "fence2")
    b.box((x1 - 0.7, 45.3, 3.2), (x1 - 0.5, 45.5, 3.8), "dark")     # latch / handle on the side-yard face
    for z in (1.4, 5.1):
        b.box((x0 - 0.1, 45.4, z - 0.12), (x0 + 0.9, 45.5, z + 0.12), "dark")   # strap hinges
    finish("Fence_Gate", b, origin=(50, 45.75, 0),
           meta={"pivot": "hinge axis at X 50 (vertical)", "hinge_axis": [0, 0, 1], "open": "swing into the backyard (+Y)"})


# ---------------------------------------------------------------- patio
def chair(b, x, y, face):
    """Patio chair at (x, y) facing direction angle `face` (radians, the way a seated person looks)."""
    c, s = math.cos(face), math.sin(face)

    def P(u, v, z):  # u = forward, v = left
        return (x + u * c - v * s, y + u * s + v * c, z)

    def obox(u0, u1, v0, v1, z0, z1, col):
        b.hexa([P(u0, v0, z0), P(u1, v0, z0), P(u1, v1, z0), P(u0, v1, z0),
                P(u0, v0, z1), P(u1, v0, z1), P(u1, v1, z1), P(u0, v1, z1)], col)
    for u in (-0.85, 0.85):
        for v in (-0.85, 0.85):
            obox(u - 0.1, u + 0.1, v - 0.1, v + 0.1, 0.3, 2.0, "furn_dk")
    obox(-1.0, 1.0, -1.0, 1.0, 2.0, 2.3, "furn_dk")
    obox(-1.05, -0.85, -0.95, 0.95, 2.3, 4.6, "furn_dk")
    obox(-0.9, 0.9, -0.9, 0.9, 2.3, 2.5, "umbrella2")       # cushion
    for v in (-0.95, 0.95):
        obox(-0.95, 0.85, v - 0.08, v + 0.08, 3.1, 3.25, "furn_dk")   # arm rests
        obox(0.7, 0.85, v - 0.08, v + 0.08, 2.3, 3.1, "furn_dk")


def build_patio():
    tx, ty = -8, 56
    b = B()
    b.lathe([(0, 2.9), (2.4, 2.9), (2.4, 3.15), (0, 3.15)], 12, "furn", Matrix.Translation((tx, ty, 0)))
    b.cyl((tx, ty, 0), 0.22, 0.3, 2.9, "furn_dk", 8)
    b.lathe([(1.1, 0.3), (1.1, 0.45), (0.3, 0.6), (0, 0.6)], 10, "furn_dk", Matrix.Translation((tx, ty, 0)))
    finish("Patio_Table", b)
    for i, a in enumerate((0, 90, 180, 270)):
        b = B()
        ang = R(a)
        chair(b, tx + 3.4 * math.cos(ang), ty + 3.4 * math.sin(ang), ang + math.pi)
        finish("Patio_Chair%d" % (i + 1), b)
    b = B()
    b.cyl((tx, ty, 0), 0.12, 3.15, 9.0, "furn", 6)
    b.lathe([(0.15, 7.4), (4.4, 7.6), (4.4, 7.75), (0.2, 9.0), (0, 9.05)], 8, "umbrella",
            Matrix.Translation((tx, ty, 0)), phase=R(22.5))
    b.lathe([(0.2, 9.0), (0.2, 9.3), (0, 9.5)], 6, "furn", Matrix.Translation((tx, ty, 0)))
    for k in range(8):
        a = R(22.5) + TAU * k / 8
        b.rod((tx + 0.1 * math.cos(a), ty + 0.1 * math.sin(a), 7.0),
              (tx + 3.9 * math.cos(a), ty + 3.9 * math.sin(a), 7.62), 0.05, "furn", 4)
    finish("Patio_Umbrella", b, meta={"note": "9.5 tall, outside the balcony zone"})

    # gas grill
    gx, gy = 24, 60
    b = B()
    b.box((gx - 2.0, gy - 1.0, 0.6), (gx + 2.0, gy + 1.0, 2.9), "dark")           # cart cabinet
    b.box((gx - 1.9, gy - 1.05, 0.9), (gx + 1.9, gy - 1.0, 2.6), "steel")         # cabinet door
    for sx in (-1.8, 1.8):
        for sy in (-0.8, 0.8):
            b.cyl((gx + sx, gy + sy, 0), 0.18, 0.3, 0.6, "rubber", 6)
    b.box((gx - 2.0, gy - 1.0, 2.9), (gx + 2.0, gy + 1.0, 3.6), "steel")           # firebox
    hood = [(gy - 1.0 + 2.0 * (1 - math.cos(math.pi * k / 6)) / 2, 3.6 + 0.9 * math.sin(math.pi * k / 6)) for k in range(7)]
    b.prism(hood, YZ, gx - 1.95, gx + 1.95, "dark")
    b.rod((gx - 1.4, gy - 1.35, 4.1), (gx + 1.4, gy - 1.35, 4.1), 0.07, "steel", 6)
    for sx in (-1.2, 1.2):
        b.box((gx + sx - 0.06, gy - 1.35, 4.05), (gx + sx + 0.06, gy - 1.0, 4.15), "steel")
    for k in range(4):
        b.cyl((gx - 1.2 + 0.8 * k, gy - 1.05, 0), 0.14, 3.2, 3.3, "dark", 6)  # knobs (vertical stubs on the panel)
    for s in (-1, 1):
        b.box((gx + s * 2.0, gy - 0.9, 3.2), (gx + s * 3.3, gy + 0.9, 3.4), "steel")   # side shelves
        b.box((gx + s * 2.0, gy - 0.1, 2.6), (gx + s * 2.9, gy + 0.1, 3.2), "dark")
    finish("Patio_Grill", b)

    rng = random.Random(41)
    b = B()
    for px, py in ((-18.3, 47.8), (28.3, 47.8), (-18.3, 62.2), (28.3, 62.2), (0.5, 47.6)):
        b.lathe([(0.75, 0.3), (1.05, 2.0), (1.15, 2.0), (1.15, 2.25), (0.95, 2.25)], 10, "pot",
                Matrix.Translation((px, py, 0)))
        b.cyl((px, py, 0), 0.97, 2.0, 2.1, "soil", 10)
        b.blob((px, py, 3.0), 1.2, rng.choice(["shrub2", "leaf2"]), (1, 1, 1.15), sub=1, jit=0.15, rng=rng)
        b.blob((px + 0.5, py - 0.3, 3.7), 0.7, "leaf4", (1, 1, 1), sub=1, jit=0.15, rng=rng)
    finish("Patio_Pots", b, flat=True)


# ---------------------------------------------------------------- backyard
def build_shed():
    x0, x1, y0, y1 = SHED
    cx = (x0 + x1) / 2
    WZ0, WZ1, RZ = 0.6, 7.5, 10.5
    T = 0.4
    b = B()
    b.box((x0, y0, 0), (x1, y1, WZ0), "concrete_side", "concrete")
    finish("Shed_Base", b)
    b = B()
    # front wall (Y = y0) with the door gap X -67.5 -> -64.5, height 0.6 -> 7.1
    dx0, dx1, dz = -67.5, -64.5, 7.1
    b.box((x0, y0, WZ0), (dx0, y0 + T, WZ1), "shed")
    b.box((dx1, y0, WZ0), (x1, y0 + T, WZ1), "shed")
    b.box((dx0, y0, dz), (dx1, y0 + T, WZ1), "shed")
    b.box((x0, y1 - T, WZ0), (x1, y1, WZ1), "shed")
    b.box((x0, y0 + T, WZ0), (x0 + T, y1 - T, WZ1), "shed")
    # right wall (X = x1) with a window Y 66.5 -> 69.5, Z 3.5 -> 6
    wy0, wy1, wz0, wz1 = 66.5, 69.5, 3.5, 6.0
    b.box((x1 - T, y0 + T, WZ0), (x1, wy0, WZ1), "shed")
    b.box((x1 - T, wy1, WZ0), (x1, y1 - T, WZ1), "shed")
    b.box((x1 - T, wy0, WZ0), (x1, wy1, wz0), "shed")
    b.box((x1 - T, wy0, wz1), (x1, wy1, WZ1), "shed")
    for ya, yb in ((y0, y0 + T), (y1 - T, y1)):
        b.prism([(x0, WZ1), (x1, WZ1), (cx, RZ)], XZ, ya, yb, "shed")
    finish("Shed_Walls", b)
    # roof: two slabs (pitch 3 / 5), overhang 0.6
    b = B()
    k = (RZ - WZ1) / ((x1 - x0) / 2)
    ov = 0.6
    for s in (-1, 1):
        xe = cx + s * ((x1 - x0) / 2 + ov)
        ze = WZ1 - k * ov
        b.prism([(cx, RZ + 0.05), (xe, ze + 0.05), (xe, ze + 0.35), (cx, RZ + 0.35)], XZ, y0 - ov, y1 + ov, "shed_roof")
    b.box((cx - 0.3, y0 - ov - 0.05, RZ + 0.2), (cx + 0.3, y1 + ov + 0.05, RZ + 0.6), "shed_roof")
    finish("Shed_Roof", b)
    # trim: corner boards, door frame, window frame + sill, fascia under the gable
    b = B()
    for xa, xb in ((x0 - 0.1, x0 + 0.4), (x1 - 0.4, x1 + 0.1)):
        for ya, yb in ((y0 - 0.1, y0 + 0.4), (y1 - 0.4, y1 + 0.1)):
            b.box((xa, ya, WZ0), (xb, yb, WZ1), "trim")
    b.box((dx0 - 0.35, y0 - 0.1, WZ0), (dx0, y0 + 0.05, dz + 0.35), "trim")
    b.box((dx1, y0 - 0.1, WZ0), (dx1 + 0.35, y0 + 0.05, dz + 0.35), "trim")
    b.box((dx0 - 0.35, y0 - 0.1, dz), (dx1 + 0.35, y0 + 0.05, dz + 0.35), "trim")
    b.box((x1 - 0.05, wy0 - 0.3, wz0 - 0.3), (x1 + 0.1, wy1 + 0.3, wz0), "trim")
    b.box((x1 - 0.05, wy0 - 0.3, wz1), (x1 + 0.1, wy1 + 0.3, wz1 + 0.3), "trim")
    b.box((x1 - 0.05, wy0 - 0.3, wz0), (x1 + 0.1, wy0, wz1), "trim")
    b.box((x1 - 0.05, wy1, wz0), (x1 + 0.1, wy1 + 0.3, wz1), "trim")
    b.box((x1 - 0.05, wy0 - 0.15, (wz0 + wz1) / 2 - 0.06), (x1 + 0.05, wy1 + 0.15, (wz0 + wz1) / 2 + 0.06), "trim")
    b.box((x1 - 0.05, (wy0 + wy1) / 2 - 0.06, wz0), (x1 + 0.05, (wy0 + wy1) / 2 + 0.06, wz1), "trim")
    b.box((x1, wy0 - 0.45, wz0 - 0.45), (x1 + 0.35, wy1 + 0.45, wz0 - 0.25), "trim")
    for ya, yb in ((y0 - 0.12, y0), (y1, y1 + 0.12)):
        for s in (-1, 1):
            xe = cx + s * (x1 - x0) / 2
            b.prism([(cx, RZ - 0.05), (xe, WZ1 - 0.05), (xe, WZ1 - 0.45), (cx, RZ - 0.45)], XZ, ya, yb, "trim")
    finish("Shed_Trim", b)
    b = B()
    b.box((dx0 + 0.05, y0 + 0.1, WZ0 + 0.05), (dx1 - 0.05, y0 + 0.3, dz - 0.05), "shed")
    for z in (1.2, 6.5):
        b.box((dx0 + 0.15, y0 + 0.0, z - 0.2), (dx1 - 0.15, y0 + 0.1, z + 0.2), "trim")
    b.hexa([(dx0 + 0.15, y0, 1.4), (dx0 + 0.55, y0, 1.4), (dx0 + 0.55, y0 + 0.1, 1.4), (dx0 + 0.15, y0 + 0.1, 1.4),
            (dx1 - 0.55, y0, 6.1), (dx1 - 0.15, y0, 6.1), (dx1 - 0.15, y0 + 0.1, 6.1), (dx1 - 0.55, y0 + 0.1, 6.1)],
           "trim")
    b.box((dx1 - 0.6, y0 - 0.15, 3.6), (dx1 - 0.35, y0 + 0.0, 4.2), "dark")
    finish("Shed_Door", b, meta={"note": "closed, faces the house (-Y)"})
    b = B()
    b.box((x1 - 0.28, wy0, wz0), (x1 - 0.12, wy1, wz1), "glass")
    finish("Shed_Glass", b)


def build_garden():
    rng = random.Random(53)
    x0, x1, y0, y1 = GARDEN
    b = B()
    b.gbox(x0, x1, y0, y1, 0, GARDEN_TOP, [x0 + 2.5 * k for k in range(1, 20)], [76],
           lambda cx, cy: "mulch2" if rng.random() < 0.3 else "mulch", "mulch2")
    finish("Garden_BedStrip", b, meta={"note": "mulch strip behind the patio lawn, holds the raised vegetable beds"})
    beds = [(-18, -8), (-5, 5), (8, 18), (21, 28)]
    b = B()
    for a, c in beds:
        ya, yb = 73.6, 78.4
        b.box((a, ya, GARDEN_TOP), (c, ya + 0.35, 1.5), "plank")
        b.box((a, yb - 0.35, GARDEN_TOP), (c, yb, 1.5), "plank")
        b.box((a, ya + 0.35, GARDEN_TOP), (a + 0.35, yb - 0.35, 1.5), "plank")
        b.box((c - 0.35, ya + 0.35, GARDEN_TOP), (c, yb - 0.35, 1.5), "plank")
        b.box((a + 0.35, ya + 0.35, GARDEN_TOP), (c - 0.35, yb - 0.35, 1.25), "soil")
    finish("Garden_RaisedBeds", b)
    b = B()
    for bi, (a, c) in enumerate(beds):
        n = int((c - a - 1) / 1.8)
        for row in (75.0, 77.0):
            for k in range(n):
                px = a + 1.2 + k * (c - a - 2.4) / max(1, n - 1)
                if bi == 1:     # tomatoes on stakes
                    b.box((px - 0.06, row - 0.06, 1.25), (px + 0.06, row + 0.06, 3.6), "post")
                    b.blob((px, row, 2.5), 0.6, "leaf1", (1, 1, 1.5), sub=1, jit=0.2, rng=rng)
                    for t in range(3):
                        b.blob((px + rng.uniform(-0.45, 0.45), row - 0.45, 1.9 + 0.6 * t), 0.18, "tomato", sub=0)
                elif bi == 2:   # cabbages
                    b.blob((px, row, 1.6), 0.55, "cabbage", (1, 1, 0.7), sub=1, jit=0.15, rng=rng)
                else:           # lettuce / herbs
                    b.blob((px, row, 1.5), 0.5, rng.choice(["leaf2", "leaf4"]), (1, 1, 0.65), sub=1, jit=0.2, rng=rng)
    finish("Garden_Plants", b, flat=True)


def build_swing():
    xa, xb, yc = 42.5, 56.5, 72.0
    TOP = 9.0
    b = B()
    for x in (xa, xb):
        for s in (-1, 1):
            b.rod((x, yc + s * 3.2, 0.1), (x, yc, TOP), 0.22, "swing", 8)
        b.rod((x, yc - 1.6, 4.5), (x, yc + 1.6, 4.5), 0.12, "swing", 6)
    b.rod((xa - 0.4, yc, TOP), (xb + 0.4, yc, TOP), 0.26, "swing", 8)
    finish("SwingSet_Frame", b, meta={"note": "back-right corner of the backyard lawn"})
    b = B()
    for sx in (46.5, 52.5):
        for d in (-0.75, 0.75):
            b.rod((sx + d, yc, TOP - 0.2), (sx + d, yc, 2.3), 0.05, "metal", 4)
        b.box((sx - 0.95, yc - 0.45, 2.0), (sx + 0.95, yc + 0.45, 2.3), "rubber")
    finish("SwingSet_Swings", b)


# ---------------------------------------------------------------- checks / export
def bounds(ob):
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    mn = Vector([min(v[k] for v in vs) for k in range(3)])
    mx = Vector([max(v[k] for v in vs) for k in range(3)])
    return mn, mx


def overlap2d(a, b, eps=1e-3):
    return a[0] < b[1] - eps and b[0] < a[1] - eps and a[2] < b[3] - eps and b[2] < a[3] - eps


def run_checks(info):
    errs = []
    for name, (x0, x1, y0, y1, zt) in CA.items():
        e = info.get(name)
        if not e:
            errs.append("missing " + name)
            continue
        mn, mx = e["min"], e["max"]
        if abs(mx[2] - zt) > 1e-4 or abs(mn[2]) > 1e-4:
            errs.append(f"{name}: Z {mn[2]}..{mx[2]} != 0..{zt}")
        if max(abs(mn[0] - x0), abs(mx[0] - x1), abs(mn[1] - y0), abs(mx[1] - y1)) > 1e-3:
            errs.append(f"{name}: XY {mn[:2]} {mx[:2]} != {x0, x1, y0, y1}")
    cas = list(CA)
    for i, a in enumerate(cas):
        A = CA[a][:4]
        for b_ in cas[i + 1:]:
            if overlap2d(A, CA[b_][:4]):
                errs.append(f"CA overlap {a} / {b_}")
    nonlawn = [SHED, GARDEN, (-38, -10, -20, -10), (18, 60, -20, -10)]
    for a in cas:
        for fp in list(FOOTPRINTS.values()) + nonlawn:
            if overlap2d(CA[a][:4], fp):
                errs.append(f"CA {a} overlaps {fp}")
    for name, e in info.items():
        r = (e["min"][0], e["max"][0], e["min"][1], e["max"][1])
        ob = bpy.data.objects[name]
        pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
        pts += [ob.matrix_world @ p.center for p in ob.data.polygons]
        eps = 1e-3

        def inside(p, fp):
            return fp[0] + eps < p.x < fp[1] - eps and fp[2] + eps < p.y < fp[3] - eps
        for fpn, fp in FOOTPRINTS.items():
            if overlap2d(r, fp) and any(inside(p, fp) for p in pts):
                errs.append(f"{name} intersects footprint {fpn}")
        if any(inside(p, BALCONY) and p.z > 10.0 for p in pts):
            errs.append(f"{name} taller than 10 under the balcony")
        if e["tris"] >= 10000:
            errs.append(f"{name} has {e['tris']} tris")
        if e["min"][2] < -1e-4:
            errs.append(f"{name} below ground {e['min'][2]}")
    return errs


def main():
    global PALMAT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PALMAT = make_palette()
    build_ground()
    build_trees()
    build_beds()
    build_stepping_stones()
    build_street_props()
    build_bin("Trash", -75, 10, "bin_trash", "bin_trash_lid")
    build_bin("Recycle", -75, 16, "bin_rec", "bin_rec_lid")
    build_fence()
    build_patio()
    build_shed()
    build_garden()
    build_swing()

    bpy.context.view_layer.update()
    data = {"_palette": {k: {"hex": "#" + v[0], "material": v[1]} for k, v in PAL.items()}}
    info = {}
    total = 0
    for ob in OBJS:
        mn, mx = bounds(ob)
        me = ob.data
        tris = len(me.polygons)      # triangulated in finish()
        total += tris
        uvl = me.uv_layers.active
        area = {}
        for p in me.polygons:
            u, v = uvl.data[p.loop_start].uv
            role = NAMES[int(u * GRID) + int((1 - v) * GRID) * GRID]
            area[role] = area.get(role, 0) + p.area
        dom = max(area, key=area.get)
        ent = {"tris": tris, "min": [round(c, 4) for c in mn], "max": [round(c, 4) for c in mx],
               "origin": [round(c, 4) for c in ob.location], "material": PAL[dom][1], "main_role": dom,
               "roles": sorted(area)}
        ent.update(META.get(ob.name, {}))
        info[ob.name] = ent
        print(f"{ob.name:32s} tris {tris:6d} min {tuple(round(c, 2) for c in mn)} max {tuple(round(c, 2) for c in mx)}")
    print(f"OBJECTS {len(OBJS)}  TOTAL tris {total}")
    errs = run_checks(info)
    for e in errs:
        print("CHECK FAIL:", e)
    print("CHECKS", "OK" if not errs else f"{len(errs)} FAILED")
    data.update(info)
    data["_points"] = {
        "total_tris": total, "objects": len(OBJS),
        "footprints_not_built": FOOTPRINTS,
        "_note": "Blender coords: 1 unit = 1 stud, front/street -Y, Z up, Z 0 = baseplate top. Modelled in place "
                 "(world coordinates). CA_* = cleaning areas (flat boxes, bottom Z 0, top Z per HOUSE_SPEC).",
    }
    with open(os.path.join(OUT, "HouseYard_parts.json"), "w") as f:
        json.dump(data, f, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "HouseYard.blend"))
    bpy.ops.object.select_all(action="DESELECT")
    for ob in OBJS:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "HouseYard.glb"), export_format="GLB",
                              use_selection=True, export_apply=True, export_yup=True,
                              export_image_format="AUTO")


main()
