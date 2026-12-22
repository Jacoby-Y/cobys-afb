"""Geometry helpers shared by the coffee shop families (kit_cafe, gen_cafe_counter, gen_cafe_kitchen)."""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

FONT = "C:/Windows/Fonts/georgiab.ttf"


def h01(i, j=0, k=0):
    """Deterministic 0..1 hash (same variation every build)."""
    return ((i * 73856093) ^ (j * 19349663) ^ (k * 83492791)) % 1000 / 1000.0


def add_box(bm, lo, hi, rot=0.0, about=None):
    """Plain 12-tri box added to a shared bmesh; rot turns it about the Z axis through `about`."""
    c = (Vector(lo) + Vector(hi)) / 2
    d = Vector(hi) - Vector(lo)
    m = Matrix.Translation(c) @ Matrix.Diagonal((d.x, d.y, d.z, 1))
    if rot:
        p = Vector(about) if about else c
        m = Matrix.Translation(p) @ Matrix.Rotation(rot, 4, "Z") @ Matrix.Translation(-p) @ m
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def mesh(a, role, swatch, build, keep=False, collide=True):
    """build(bm) fills a bmesh that becomes one part."""
    bm = bmesh.new()
    build(bm)
    return a._finish(role, bm, swatch, keep=keep, collide=collide)


def boxes(a, role, swatch, items, keep=False, collide=True):
    """items: [(lo, hi), ...]"""
    def build(bm):
        for lo, hi in items:
            add_box(bm, lo, hi)
    return mesh(a, role, swatch, build, keep=keep, collide=collide)


def prism(a, role, pts, y0, y1, swatch, keep=False, collide=True):
    """Polygon in (x, z) extruded along Y from y0 to y1."""
    def build(bm):
        A = [bm.verts.new((x, y0, z)) for x, z in pts]
        B = [bm.verts.new((x, y1, z)) for x, z in pts]
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((A[i], A[j], B[j], B[i]))
        bm.faces.new(A)
        bm.faces.new(list(reversed(B)))
    return mesh(a, role, swatch, build, keep=keep, collide=collide)


def text(a, role, s, size, centre, swatch, depth=0.08, font=FONT, align="CENTER", tilt=0.0):
    """Raised lettering facing -Y, centred on `centre`."""
    cu = bpy.data.curves.new(role, "FONT")
    cu.body = s
    cu.size = size
    cu.extrude = depth / 2
    cu.resolution_u = 1
    cu.align_x = align
    cu.align_y = "CENTER"
    if font and os.path.exists(font):
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    tmp = bpy.data.objects.new(role + "_tmp", cu)
    a.lib.scene.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(centre) @ Matrix.Rotation(math.pi / 2 + tilt, 4, "X"),
                        verts=bm.verts[:])
    return a._finish(role, bm, swatch, collide=False, recalc=False)


def origins(lib, path):
    """Where each asset's modelling origin sits from its bottom centre (before layout moves it), written as a
    Luau table so a dresser can place assets by their origin."""
    from lib_common import bbox
    lines = []
    for rec in lib.assets:
        lo, hi = bbox(rec["objects"])
        lines.append(f"\t{rec['name']} = Vector3.new({(lo.x + hi.x) / 2:.3f}, {lo.z:.3f}, {(lo.y + hi.y) / 2:.3f}),")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("return {\n" + "\n".join(lines) + "\n}\n")
