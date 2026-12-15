"""Cleaning Contracts - suburban house: furniture and interior props (all rooms + garage).

Run: "D:/blender.exe" --background --factory-startup --python HouseFurniture.py
Follows reference/suburban-house/HOUSE_SPEC.md: 1 unit = 1 stud, Z up, front of house = -Y, world coordinates
(never recentred). Ground floor top Z 1.2, upper floor top Z 16.4, garage floor top Z 0.6.
Writes next to this script: HouseFurniture.blend, HouseFurniture.glb, HouseFurniture_parts.json,
HouseFurniturePalette.png. Review renders: HouseFurniture_render.py -> renders/furniture_*.png.

Colours: one palette texture, every face UV'd to a palette cell centre (PAL role -> hex, Roblox
material hint), same pattern as Assets/Van/Van.py.
Cleaning names: CA_Vacuum_<Room>Rug (0.15 thick boxes on the floor; seating, beds and tables may stand on them),
CA_Steam_* (each cushion / blanket / pillow / seat its own object, flat tops), Glass_*Mirror,
Bin_<Room> (pedal bin, origin bottom centre) + Bin_<Room>_Lid (origin on the rear hinge, hinge axis
in _parts.json).
Doorway / window positions are not in the spec: the script assumes doors at room-boundary midpoints
(DOORS below) and windows centred on each exterior wall stretch (WINDOWS below) and keeps them clear.
"""

import json
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

OUT = os.path.dirname(os.path.abspath(__file__))
R = math.radians
TAU = math.tau

# role: (sRGB hex, Roblox material hint)
PAL = {
    "oak": ("C49A6C", "Wood"),
    "walnut": ("7A5235", "Wood"),
    "birch": ("DDBF94", "Wood"),
    "wood_dk": ("4B3527", "Wood"),
    "paint_w": ("F1EEE7", "SmoothPlastic"),
    "paint_cr": ("E4D9C4", "SmoothPlastic"),
    "cab_sage": ("8DA28A", "SmoothPlastic"),
    "cab_navy": ("2F4058", "SmoothPlastic"),
    "quartz": ("ECE8E0", "Marble"),
    "steel": ("C3C8CD", "Metal"),
    "steel_dk": ("7E848B", "Metal"),
    "black": ("1E1F22", "SmoothPlastic"),
    "blk_metal": ("2C2D31", "Metal"),
    "chrome": ("DCE1E6", "Metal"),
    "brass": ("B8954E", "Metal"),
    "porcelain": ("F7F6F2", "SmoothPlastic"),
    "screen": ("101215", "Glass"),
    "glass_dk": ("3B4A55", "Glass"),
    "mirror": ("BFD3DC", "Glass"),
    "shower_gl": ("CFE3EA", "Glass"),
    "fab_blue": ("71879A", "Fabric"),
    "fab_blue_c": ("8EA3B4", "Fabric"),
    "fab_mustard": ("C79B3B", "Fabric"),
    "fab_oat": ("BFB29B", "Fabric"),
    "fab_oat_c": ("D8CDB9", "Fabric"),
    "fab_terra": ("BF6A4C", "Fabric"),
    "fab_linen": ("D9CFBE", "Fabric"),
    "fab_grey": ("7C8088", "Fabric"),
    "fab_green": ("6F8A6A", "Fabric"),
    "leather": ("5B3A29", "Leather"),
    "bed_w": ("F4F1EA", "Fabric"),
    "blanket_m": ("CDBEA5", "Fabric"),
    "blanket_2": ("3F7F86", "Fabric"),
    "blanket_3": ("D9826E", "Fabric"),
    "rug_rust": ("A65A45", "Fabric"),
    "rug_navy": ("3D5873", "Fabric"),
    "rug_olive": ("7D8C66", "Fabric"),
    "rug_coir": ("9C8763", "Fabric"),
    "rug_red": ("8E3E3A", "Fabric"),
    "rug_sand": ("CDBB9C", "Fabric"),
    "rug_lav": ("A995C0", "Fabric"),
    "rug_sky": ("A9C9DA", "Fabric"),
    "rug_grey": ("9AA3AD", "Fabric"),
    "rug_cream": ("E7E1D4", "Fabric"),
    "rug_sage": ("5E7055", "Fabric"),
    "rug_bord": ("EBE3D1", "Fabric"),
    "rug_bord_dk": ("4A3B32", "Fabric"),
    "leaf": ("4F7D3F", "SmoothPlastic"),
    "leaf_dk": ("36602F", "SmoothPlastic"),
    "pot": ("B4643F", "SmoothPlastic"),
    "soil": ("4A3A2C", "SmoothPlastic"),
    "shade": ("F2E8D2", "Fabric"),
    "c_red": ("B04A3E", "SmoothPlastic"),
    "c_blue": ("3E5F8A", "SmoothPlastic"),
    "c_green": ("5B7A4D", "SmoothPlastic"),
    "c_yellow": ("D9AE48", "SmoothPlastic"),
    "c_cream": ("E6DCC2", "SmoothPlastic"),
    "art_a": ("D98F5B", "SmoothPlastic"),
    "art_b": ("4F7C8F", "SmoothPlastic"),
    "appliance": ("F0F0ED", "SmoothPlastic"),
    "cardboard": ("B58B5A", "Cardboard"),
    "tub_blue": ("3E6FA6", "SmoothPlastic"),
    "plastic_g": ("9A9FA5", "SmoothPlastic"),
    "peg": ("B38D60", "Wood"),
}
NAMES = list(PAL)
GRID = math.ceil(math.sqrt(len(NAMES)))
CELL = 8

# ---------------------------------------------------------------- house layout (from the spec)
GZ, UZ, GARZ = 1.2, 16.4, 0.6          # floor tops
CEIL = {GZ: 15.2, UZ: 29.4, GARZ: 13.6}
SILL = {GZ: 4.0, UZ: 19.0}
HOUSE = (-36, 44, -10, 46)
STAIR = (12, 33, 12.3, 17.3)            # stair footprint / upper stair opening (X0, X1, Y0, Y1)

ROOMS = {   # name: (x0, x1, y0, y1, floor top)
    "Office": (-36, -8, -10, 12, GZ), "Foyer": (-8, 12, -10, 12, GZ), "Living": (12, 44, -10, 12, GZ),
    "Laundry": (-36, -22, 12, 24, GZ), "HalfBath": (-22, -12, 12, 24, GZ), "Pantry": (-12, -4, 12, 24, GZ),
    "Hall": (-4, 12, 12, 24, GZ), "StairHall": (12, 44, 12, 24, GZ), "Kitchen": (-36, -2, 24, 46, GZ),
    "Dining": (-2, 18, 24, 46, GZ), "Family": (18, 44, 24, 46, GZ), "Garage": (-70, -36, -10, 30, GARZ),
    "Bedroom2": (-36, -4, -10, 12, UZ), "Bath2": (-4, 12, -10, 12, UZ), "Bedroom3": (12, 44, -10, 12, UZ),
    "UpperHall": (-36, 44, 12, 24, UZ), "MasterBath": (-36, -14, 24, 46, UZ), "Closet": (-14, -2, 24, 46, UZ),
    "Master": (-2, 44, 24, 46, UZ),
}
OPEN_PLAN = ("Kitchen", "Dining", "Family")


def interior(name, margin=0.05):
    """Usable box: room box inset by half the wall (0.5 exterior / 0.3 interior) + margin."""
    x0, x1, y0, y1, z = ROOMS[name]
    if name == "Garage":
        return (x0 + 0.5 + margin, x1 - 0.5 - margin, y0 + 0.5 + margin, y1 - 0.5 - margin)
    ins = lambda v, ext: (0.5 if ext else 0.3) + margin
    return (x0 + ins(x0, x0 == HOUSE[0]), x1 - ins(x1, x1 == HOUSE[1]),
            y0 + ins(y0, y0 == HOUSE[2]), y1 - ins(y1, y1 == HOUSE[3]))


# assumed doorways: (rooms, wall axis 'x' = wall is a line x = c, centre on the wall, width)
DOORS = [
    (("Foyer",), "y", -10, 2, 7), (("Office", "Foyer"), "x", -8, 1, 6), (("Foyer", "Living"), "x", 12, 1, 6),
    (("Foyer", "Hall"), "y", 12, 4, 6), (("Hall", "Dining"), "y", 24, 5, 6), (("Hall", "StairHall"), "x", 12, 19, 6),
    (("StairHall", "Family"), "y", 24, 31, 6),
    (("Garage", "Laundry"), "x", -36, 17, 6), (("Laundry", "Kitchen"), "y", 24, -29, 6),
    (("HalfBath", "Laundry"), "x", -22, 18, 6), (("HalfBath", "Kitchen"), "y", 24, -17, 6),
    (("Pantry", "Kitchen"), "y", 24, -8, 6), (("Pantry", "Hall"), "x", -4, 18, 6),
    (("Dining",), "y", 46, 8, 12),           # sliding patio door X +2 -> +14
    (("Garage",), "y", -10, -53, 26),        # open sectional garage door
    (("Bedroom2", "UpperHall"), "y", 12, -20, 6), (("Bath2", "UpperHall"), "y", 12, 4, 6),
    (("Bedroom3", "UpperHall"), "y", 12, 38.5, 6), (("MasterBath", "UpperHall"), "y", 24, -25, 6),
    (("Closet", "UpperHall"), "y", 24, -8, 6), (("Master", "UpperHall"), "y", 24, 21, 6),
    (("Master", "Closet"), "x", -2, 35, 6), (("MasterBath", "Closet"), "x", -14, 35, 6),
    (("Bedroom2", "Bath2"), "x", -4, 1, 6), (("Bath2", "Bedroom3"), "x", 12, 1, 6),
    (("Master",), "y", 46, 20, 12),          # balcony sliding door X +14 -> +26
]
# assumed windows: (room, wall axis, wall coord, centre, half width)
WINDOWS = [
    ("Office", "y", -10, -22, 5), ("Office", "x", -36, 1, 5), ("Living", "y", -10, 28, 9),
    ("Living", "x", 44, 2, 5), ("StairHall", "x", 44, 19, 5), ("Kitchen", "y", 46, -19, 5),
    ("Kitchen", "x", -36, 38, 5), ("Family", "y", 46, 31, 5), ("Family", "x", 44, 35, 5),
    ("Bedroom2", "y", -10, -28, 5), ("Bedroom2", "y", -10, -12, 5), ("Bedroom2", "x", -36, 1, 5),
    ("Bath2", "y", -10, 4, 5), ("Bedroom3", "y", -10, 20, 5), ("Bedroom3", "y", -10, 36, 5),
    ("Bedroom3", "x", 44, 1, 5), ("UpperHall", "x", -36, 18, 5), ("UpperHall", "x", 44, 18, 5),
    ("MasterBath", "y", 46, -25, 5), ("MasterBath", "x", -36, 35, 5), ("Closet", "y", 46, -8, 5),
    ("Master", "y", 46, 6, 5), ("Master", "y", 46, 35, 5), ("Master", "x", 44, 35, 5),
]


# ---------------------------------------------------------------- math helpers
def hexrgb(h):
    return [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def cell_uv(i):
    return ((i % GRID + 0.5) / GRID, 1 - (i // GRID + 0.5) / GRID)


def T(x, y=None, z=None):
    if y is None:
        return Matrix.Translation(Vector(x))
    return Matrix.Translation((x, y, z))


def Rot(a, ax):
    return Matrix.Rotation(R(a), 4, ax)


def Sc(x, y, z):
    m = Matrix.Identity(4)
    m[0][0], m[1][1], m[2][2] = x, y, z
    return m


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def rrect(x0, y0, x1, y1, r, n=2):
    out = []
    cx0, cy0, cx1, cy1 = x0 + r, y0 + r, x1 - r, y1 - r
    for cx, cy, a0 in ((cx1, cy0, -90), (cx1, cy1, 0), (cx0, cy1, 90), (cx0, cy0, 180)):
        for k in range(n + 1):
            a = R(a0 + 90 * k / n)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def signed_area(o):
    return sum(o[i][0] * o[(i + 1) % len(o)][1] - o[(i + 1) % len(o)][0] * o[i][1] for i in range(len(o))) / 2


# ---------------------------------------------------------------- mesh builder
class B:
    def __init__(s):
        s.bm = bmesh.new()
        s.col = s.bm.faces.layers.int.new("pal")

    def snap(s):
        return set(s.bm.faces)

    def new(s, before):
        return [f for f in s.bm.faces if f not in before]

    def paint(s, faces, c):
        k = NAMES.index(c)
        for f in faces:
            f[s.col] = k

    def prism(s, outline, M, d0, d1, col, ch=0.0):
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
        bm.faces.new(b)
        nf = s.new(before)
        if ch > 0:
            bm.normal_update()
            edges = {e for f in nf for e in f.edges}
            sel = [e for e in edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > R(40)]
            bmesh.ops.bevel(bm, geom=sel, offset=ch, offset_type="OFFSET", segments=1, profile=0.5,
                            affect="EDGES", clamp_overlap=True)
            nf = s.new(before)
        s.paint(nf, col)
        return nf

    def box(s, lo, hi, col, ch=0.0):
        lo = [min(lo[k], hi[k]) for k in range(3)]
        hi2 = [max(lo[k], hi[k]) for k in range(3)]
        return s.prism(rect(lo[0], lo[1], hi2[0], hi2[1]), Matrix(), lo[2], hi2[2], col, ch)

    def lathe(s, prof, segs, col, M=Matrix(), phase=0.0):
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

    def sweep(s, path, sec, col, side=Vector((1, 0, 0)), closed=False):
        bm = s.bm
        before = s.snap()
        n = len(path)
        rings = []
        for k in range(n):
            if closed:
                t = (path[(k + 1) % n] - path[k - 1]).normalized()
            else:
                t = (path[min(k + 1, n - 1)] - path[max(k - 1, 0)]).normalized()
            sd = (side - t * side.dot(t)).normalized()
            up = t.cross(sd)
            rings.append([bm.verts.new(path[k] + sd * a + up * b) for a, b in sec])
        m = len(sec)
        pairs = list(zip(rings, rings[1:]))
        if closed:
            pairs.append((rings[-1], rings[0]))
        for A, Bv in pairs:
            for j in range(m):
                j2 = (j + 1) % m
                bm.faces.new((A[j], A[j2], Bv[j2], Bv[j]))
        if not closed:
            bm.faces.new(rings[0][::-1])
            bm.faces.new(rings[-1])
        nf = s.new(before)
        s.paint(nf, col)
        return nf

    def rod(s, a, b, r, col, segs=6):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        side = Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 1, 0))
        sec = [(r * math.cos(TAU * i / segs), r * math.sin(TAU * i / segs)) for i in range(segs)]
        return s.sweep([a, b], sec, col, side)

    def ico(s, c, r, col, scale=(1, 1, 1), sub=1):
        before = s.snap()
        m = T(Vector(c)) @ Sc(r * scale[0], r * scale[1], r * scale[2])
        bmesh.ops.create_icosphere(s.bm, subdivisions=sub, radius=1.0, matrix=m)
        nf = s.new(before)
        s.paint(nf, col)
        return nf

    def top_face(s, faces):
        ups = [f for f in faces if f.normal.z > 0.99]
        return max(ups, key=lambda f: (round(f.calc_center_median().z, 4), f.calc_area()))

    def basin(s, lo, hi, rim, depth, col_out, col_in, ch=0.0, taper=0.04):
        """Box with a recessed top (tub, sink, tray). Closed manifold."""
        nf = s.box(lo, hi, col_out, ch)
        s.bm.normal_update()
        top = s.top_face(nf)
        bmesh.ops.inset_individual(s.bm, faces=[top], thickness=rim, depth=0)
        r2 = bmesh.ops.inset_individual(s.bm, faces=[top], thickness=taper, depth=0)
        bmesh.ops.translate(s.bm, verts=list(top.verts), vec=(0, 0, -depth))
        s.paint(r2["faces"] + [top], col_in)
        return nf

    def rug(s, lo, hi, col, border, bw):
        nf = s.box(lo, hi, col, 0.0)
        s.bm.normal_update()
        top = s.top_face(nf)
        r1 = bmesh.ops.inset_individual(s.bm, faces=[top], thickness=bw, depth=0)
        s.paint([f for f in nf if f is not top], border)
        s.paint(r1["faces"], border)
        return nf


ANG = {"+Y": 0, "-X": 90, "-Y": 180, "+X": -90}


class Fr:
    """Local frame: origin (cx, cy, z0), local +y = the furniture's front (facing), +z up."""

    def __init__(s, b, cx, cy, z0, facing="+Y"):
        s.b = b
        s.M = T(cx, cy, z0) @ Rot(ANG[facing], "Z")
        s.facing = facing

    def p(s, x, y, z):
        return s.M @ Vector((x, y, z))

    def box(s, lo, hi, col, ch=0.0):
        a, c = s.p(*lo), s.p(*hi)
        return s.b.box((min(a.x, c.x), min(a.y, c.y), min(a.z, c.z)), (max(a.x, c.x), max(a.y, c.y), max(a.z, c.z)),
                       col, ch)

    def basin(s, lo, hi, rim, depth, co, ci, ch=0.0):
        a, c = s.p(*lo), s.p(*hi)
        return s.b.basin((min(a.x, c.x), min(a.y, c.y), min(a.z, c.z)), (max(a.x, c.x), max(a.y, c.y), max(a.z, c.z)),
                         rim, depth, co, ci, ch)

    def cyl(s, x, y, z0, z1, r, col, segs=12):
        return s.b.lathe([(0, z0), (r, z0), (r, z1), (0, z1)], segs, col, s.M @ T(x, y, 0))

    def lathe(s, prof, segs, col, x=0, y=0, z=0, extra=Matrix()):
        return s.b.lathe(prof, segs, col, s.M @ T(x, y, z) @ extra)

    def prism(s, outline, z0, z1, col, ch=0.0, x=0, y=0):
        return s.b.prism(outline, s.M @ T(x, y, 0), z0, z1, col, ch)

    def rod(s, a, b, r, col, segs=6):
        return s.b.rod(s.p(*a), s.p(*b), r, col, segs)

    def ico(s, c, r, col, scale=(1, 1, 1), sub=1):
        d = s.M.to_3x3() @ Vector(scale)
        return s.b.ico(s.p(*c), r, col, (abs(d.x), abs(d.y), abs(d.z)), sub)


# ---------------------------------------------------------------- objects / materials
PALMAT = None
OBJS = []


def make_palette():
    res = GRID * CELL
    img = bpy.data.images.new("HouseFurniturePalette", res, res, alpha=False)
    px = [0.0] * (res * res * 4)
    for i, n in enumerate(NAMES):
        c = hexrgb(PAL[n][0])
        cx, cy = i % GRID, i // GRID
        for y in range(res - (cy + 1) * CELL, res - cy * CELL):
            for x in range(cx * CELL, cx * CELL + CELL):
                o = (y * res + x) * 4
                px[o:o + 4] = [c[0], c[1], c[2], 1.0]
    img.pixels = px
    img.filepath_raw = os.path.join(OUT, "HouseFurniturePalette.png")
    img.file_format = "PNG"
    img.save()
    img.pack()
    m = bpy.data.materials.new("HouseFurniturePalette")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6
    return m


def add(name, room, b, origin=None, **meta):
    """Finish a builder into its own object (world coordinates; optional pivot)."""
    bm = b.bm
    assert name not in {o["ob"].name for o in OBJS}, name
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    if origin is not None:
        bmesh.ops.translate(bm, verts=bm.verts, vec=-Vector(origin))
    uv = bm.loops.layers.uv.new("UVMap")
    area = {}
    for f in bm.faces:
        k = f[b.col]
        area[k] = area.get(k, 0) + f.calc_area()
        u = cell_uv(k)
        for l in f.loops:
            l[uv].uv = u
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(PALMAT)
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=R(32))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if origin is not None:
        ob.location = Vector(origin)
    main_role = NAMES[max(area, key=area.get)]
    OBJS.append(dict(ob=ob, room=room, role=main_role, hint=PAL[main_role][1], **meta))
    return ob


def one(name, room, fn, **meta):
    """Build a single-object piece: fn(b) fills builder b."""
    b = B()
    fn(b)
    return add(name, room, b, **meta)


# ---------------------------------------------------------------- generic pieces
RUG_BLOCKERS = ("Bookshelf", "Dresser", "Cabinet", "Console", "Counter", "Island", "Fridge", "Range",
                "Dishwasher", "Washer", "Dryer", "Vanity", "Tub", "Toilet", "Shower", "Shelves", "Shelf",
                "Workbench", "TV", "Rail", "Sink", "Nightstand", "Desk", "Filing", "Sideboard", "Hood",
                "Linen", "ShoeRack", "Pegboard", "CoatRack")


def rug(room, key, x0, y0, x1, y1, col, border="rug_bord", bw=0.45):
    z = ROOMS[room][4]
    b = B()
    b.rug((x0, y0, z), (x1, y1, z + 0.15), col, border, bw)
    add(f"CA_Vacuum_{key}Rug", room, b, kind="rug")


def plant(room, name, cx, cy, size=1.0, tall=False):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z)
    s = size
    f.lathe([(0, 0), (0.42 * s, 0), (0.6 * s, 1.5 * s), (0.64 * s, 1.6 * s), (0, 1.6 * s)], 12, "pot")
    f.cyl(0, 0, 1.6 * s, 1.66 * s, 0.56 * s, "soil", 12)
    if tall:   # fiddle-leaf style: trunk + stacked leaf clusters
        f.rod((0, 0, 1.6 * s), (0, 0, 4.4 * s), 0.07 * s, "wood_dk", 5)
        for (x, y, zz, r) in ((0.15, 0.1, 3.3, 0.7), (-0.25, -0.1, 4.1, 0.75), (0.1, -0.2, 4.9, 0.65),
                              (-0.1, 0.25, 2.7, 0.5)):
            f.ico((x * s, y * s, zz * s), r * s, "leaf" if zz > 3 else "leaf_dk", (1, 1, 0.8))
    else:
        for (x, y, zz, r, c) in ((0, 0, 2.3, 0.75, "leaf"), (0.35, 0.2, 2.0, 0.5, "leaf_dk"),
                                 (-0.3, -0.25, 2.1, 0.5, "leaf_dk"), (-0.1, 0.3, 2.8, 0.45, "leaf")):
            f.ico((x * s, y * s, zz * s), r * s, c, (1, 1, 0.85))
    add(name, room, b)


def table_lamp(b, f, x, y, z, shade="shade", base="brass", s=1.0):
    f.lathe([(0, z), (0.28 * s, z), (0.3 * s, z + 0.08 * s), (0.12 * s, z + 0.2 * s), (0.16 * s, z + 0.6 * s),
             (0.06 * s, z + 0.9 * s), (0, z + 0.9 * s)], 10, base, x, y)
    f.rod((x, y, z + 0.85 * s), (x, y, z + 1.25 * s), 0.035 * s, "brass", 5)
    f.lathe([(0, z + 1.0 * s), (0.55 * s, z + 1.0 * s), (0.4 * s, z + 1.6 * s), (0, z + 1.6 * s)], 12, shade, x, y)


def floor_lamp(room, name, cx, cy):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z)
    f.lathe([(0, 0), (0.45, 0), (0.45, 0.1), (0.3, 0.16), (0, 0.16)], 12, "blk_metal")
    f.rod((0, 0, 0.15), (0, 0, 5.2), 0.06, "blk_metal", 6)
    f.lathe([(0, 4.6), (0.7, 4.6), (0.55, 5.6), (0, 5.6)], 14, "shade")
    add(name, room, b)


def art(room, name, cx, cy, zc, facing, w, h, cols=("art_a", "art_b"), frame="wood_dk"):
    """Framed print on a wall. (cx, cy) = point on the wall face, facing = into the room."""
    b = B()
    f = Fr(b, cx, cy, zc, facing)
    f.box((-w / 2, 0, -h / 2), (w / 2, 0.14, h / 2), frame, 0.03)
    f.box((-w / 2 + 0.25, 0.14, -h / 2 + 0.25), (w / 2 - 0.25, 0.17, h / 2 - 0.25), "paint_w")
    f.box((-w / 2 + 0.45, 0.17, -h / 2 + 0.45), (0.05, 0.19, h / 2 - 0.45), cols[0])
    f.box((0.05, 0.17, -h / 2 + 0.45), (w / 2 - 0.45, 0.19, 0.1), cols[1])
    add(name, room, b, kind="wall")


def books_row(f, rnd, x0, x1, y0, y1, z, hmax, lean=True):
    x = x0
    cols = ["c_red", "c_blue", "c_green", "c_yellow", "c_cream", "walnut", "fab_terra", "rug_navy"]
    while x < x1 - 0.2:
        t = rnd.uniform(0.14, 0.32)
        if x + t > x1:
            break
        if rnd.random() < 0.12 and x + 0.6 < x1:   # small gap / bookend space
            x += rnd.uniform(0.25, 0.6)
            continue
        h = rnd.uniform(0.65, 1.0) * hmax
        d = rnd.uniform(0.75, 1.0) * (y1 - y0)
        f.box((x, y0, z), (x + t, y0 + d, z + h), rnd.choice(cols), 0.015)
        x += t + 0.01


def bookshelf(room, name, cx, cy, facing, w=6.0, d=1.4, h=7.5, n=5, col="walnut", seed=1, fill=0.8):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    t = 0.18
    hy = d / 2
    f.box((-w / 2, -hy, 0), (-w / 2 + t, hy, h), col, 0.03)
    f.box((w / 2 - t, -hy, 0), (w / 2, hy, h), col, 0.03)
    f.box((-w / 2, -hy, h - t), (w / 2, hy, h), col, 0.03)
    f.box((-w / 2 + t, -hy, 0), (w / 2 - t, -hy + 0.08, h - t), "wood_dk")
    f.box((-w / 2 + t, -hy + 0.08, 0), (w / 2 - t, hy - 0.05, 0.35), col)
    gap = (h - t - 0.35) / n
    for i in range(1, n):
        zz = 0.35 + i * gap
        f.box((-w / 2 + t, -hy + 0.08, zz - 0.1), (w / 2 - t, hy - 0.02, zz), col)
    add(name, room, b)
    bk = B()
    fb = Fr(bk, cx, cy, z, facing)
    rnd = random.Random(seed)
    for i in range(n):
        zz = 0.35 + i * gap
        if rnd.random() > fill + 0.1:
            continue
        xa, xb = -w / 2 + t + 0.05, w / 2 - t - 0.05
        if rnd.random() < 0.4:   # decor box on part of the shelf
            xm = rnd.uniform(xa + 0.5, xb - 1.4)
            fb.box((xm, -hy + 0.3, zz), (xm + 0.9, hy - 0.25, zz + 0.7), rnd.choice(["c_cream", "rug_sage", "fab_terra"]),
                   0.04)
            books_row(fb, rnd, xa, xm - 0.15, -hy + 0.12, hy - 0.1, zz, gap - 0.25)
            books_row(fb, rnd, xm + 1.05, xb, -hy + 0.12, hy - 0.1, zz, gap - 0.25)
        else:
            books_row(fb, rnd, xa, xb, -hy + 0.12, hy - 0.1, zz, gap - 0.25)
    add(name + "Books", room, bk)


def drawers(f, x0, x1, z0, z1, rows, cols, y, front, knob="brass", gap=0.07):
    """Drawer fronts (protruding 0.06 from y) + knobs."""
    dw = (x1 - x0) / cols
    dh = (z1 - z0) / rows
    for r in range(rows):
        for c in range(cols):
            a, bx = x0 + c * dw + gap / 2, x0 + (c + 1) * dw - gap / 2
            za, zb = z0 + r * dh + gap / 2, z0 + (r + 1) * dh - gap / 2
            f.box((a, y, za), (bx, y + 0.06, zb), front, 0.025)
            if dw > 1.6:
                for kx in (a + dw * 0.25, bx - dw * 0.25):
                    f.box((kx - 0.07, y + 0.06, (za + zb) / 2 - 0.05), (kx + 0.07, y + 0.14, (za + zb) / 2 + 0.05), knob)
            else:
                m = (a + bx) / 2
                f.box((m - 0.25, y + 0.06, (za + zb) / 2 - 0.04), (m + 0.25, y + 0.13, (za + zb) / 2 + 0.04), knob)


def dresser(room, name, cx, cy, facing, w=5.0, d=1.6, h=3.6, col="oak", front="birch", rows=3, cols=2, decor=True):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    hy = d / 2
    for sx in (-1, 1):
        f.box((sx * (w / 2 - 0.25) - 0.12, -hy + 0.15, 0), (sx * (w / 2 - 0.25) + 0.12, -hy + 0.4, 0.4), "wood_dk")
        f.box((sx * (w / 2 - 0.25) - 0.12, hy - 0.4, 0), (sx * (w / 2 - 0.25) + 0.12, hy - 0.15, 0.4), "wood_dk")
    f.box((-w / 2, -hy, 0.4), (w / 2, hy - 0.06, h - 0.12), col, 0.03)
    f.box((-w / 2 - 0.05, -hy, h - 0.12), (w / 2 + 0.05, hy, h), col, 0.04)
    drawers(f, -w / 2 + 0.12, w / 2 - 0.12, 0.5, h - 0.2, rows, cols, hy - 0.06, front)
    if decor:
        table_lamp(b, f, -w / 2 + 0.7, 0, h, "shade", "porcelain", 0.9)
        f.box((w / 2 - 1.6, -0.3, h), (w / 2 - 0.5, 0.35, h + 0.1), "c_cream")
        f.box((w / 2 - 1.5, -0.25, h + 0.1), (w / 2 - 0.6, 0.3, h + 0.22), "c_blue")
    add(name, room, b)


def nightstand(room, name, cx, cy, facing, w=1.7, d=1.6, h=2.3, col="oak", front="birch", lamp=True):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    hy = d / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            f.box((sx * (w / 2 - 0.12) - 0.08, sy * (hy - 0.12) - 0.08, 0), (sx * (w / 2 - 0.12) + 0.08,
                                                                              sy * (hy - 0.12) + 0.08, 0.35), "wood_dk")
    f.box((-w / 2, -hy, 0.35), (w / 2, hy - 0.06, h), col, 0.03)
    drawers(f, -w / 2 + 0.1, w / 2 - 0.1, 0.45, h - 0.1, 2, 1, hy - 0.06, front)
    if lamp:
        table_lamp(b, f, 0, -0.1, h, "shade", "porcelain", 0.85)
    add(name, room, b)


def side_table(room, name, cx, cy, w=1.6, d=1.6, h=2.2, col="walnut", lamp=True, round_top=True):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z)
    if round_top:
        f.cyl(0, 0, h - 0.12, h, w / 2, col, 16)
        f.cyl(0, 0, 0, 0.1, w * 0.32, col, 12)
        f.rod((0, 0, 0.1), (0, 0, h - 0.12), 0.09, "brass", 6)
    else:
        f.box((-w / 2, -d / 2, h - 0.12), (w / 2, d / 2, h), col, 0.03)
        for sx in (-1, 1):
            for sy in (-1, 1):
                f.box((sx * (w / 2 - 0.15) - 0.07, sy * (d / 2 - 0.15) - 0.07, 0),
                      (sx * (w / 2 - 0.15) + 0.07, sy * (d / 2 - 0.15) + 0.07, h - 0.12), col)
    if lamp:
        table_lamp(b, f, 0, 0, h, "shade", "brass", 1.0)
    add(name, room, b)


def console(room, name, cx, cy, facing, w=4.0, d=1.4, h=3.0, col="walnut", lamp=True, bowl=True):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    hy = d / 2
    f.box((-w / 2, -hy, h - 0.15), (w / 2, hy, h), col, 0.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            f.box((sx * (w / 2 - 0.15) - 0.08, sy * (hy - 0.15) - 0.08, 0),
                  (sx * (w / 2 - 0.15) + 0.08, sy * (hy - 0.15) + 0.08, h - 0.15), col)
    f.box((-w / 2 + 0.1, -hy + 0.1, 0.55), (w / 2 - 0.1, hy - 0.1, 0.65), col)
    f.box((-w / 2 + 0.4, -hy + 0.2, h - 0.6), (w / 2 - 0.4, hy - 0.05, h - 0.15), col)   # apron drawer
    f.box((-0.25, hy - 0.05, h - 0.42), (0.25, hy + 0.02, h - 0.33), "brass")
    if lamp:
        table_lamp(b, f, -w / 2 + 0.6, 0, h, "shade", "porcelain", 0.9)
    if bowl:
        f.lathe([(0, h), (0.2, h), (0.45, h + 0.3), (0.4, h + 0.32), (0, h + 0.15)], 12, "c_cream", w / 2 - 0.8, 0)
    # basket on lower shelf
    f.box((-0.8, -hy + 0.2, 0.65), (0.8, hy - 0.2, 1.4), "rug_coir", 0.05)
    add(name, room, b)


def coffee_table(room, name, cx, cy, w, d, h=1.6, col="oak"):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z)
    f.prism(rrect(-w / 2, -d / 2, w / 2, d / 2, 0.35, 3), h - 0.18, h, col, 0.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            f.box((sx * (w / 2 - 0.35) - 0.1, sy * (d / 2 - 0.3) - 0.1, 0), (sx * (w / 2 - 0.35) + 0.1,
                                                                             sy * (d / 2 - 0.3) + 0.1, h - 0.18), "wood_dk")
    f.box((-w / 2 + 0.3, -d / 2 + 0.25, 0.35), (w / 2 - 0.3, d / 2 - 0.25, 0.45), "wood_dk")
    # magazines + tray
    f.box((-w / 2 + 0.6, -0.5, h), (-w / 2 + 1.9, 0.4, h + 0.08), "c_blue")
    f.box((-w / 2 + 0.7, -0.4, h + 0.08), (-w / 2 + 1.8, 0.35, h + 0.14), "c_cream")
    f.lathe([(0, h), (0.3, h), (0.38, h + 0.35), (0.3, h + 0.36), (0, h + 0.3)], 10, "porcelain", w / 2 - 1.0, 0.1)
    add(name, room, b)


def sofa(room, prefix, cx, cy, facing, seat_names, back_names, seat_w=3.2, depth=3.5, arm=0.85,
         frame="fab_blue", cush="fab_blue_c", legs="wood_dk", chaise=0.0, chaise_name=None, throw=None):
    """Sofa / armchair / sectional. Local +y = front. chaise > 0 extends the local-left seat forward."""
    z = ROOMS[room][4]
    n = len(seat_names)
    W = n * seat_w + 2 * arm
    hx, hy = W / 2, depth / 2
    b = B()
    f = Fr(b, cx, cy, z, facing)
    yf = hy + chaise
    for (x, y) in ((-hx + 0.3, -hy + 0.3), (hx - 0.3, -hy + 0.3), (-hx + 0.3, hy - 0.3), (hx - 0.3, hy - 0.3),
                   (-hx + 0.3, yf - 0.3)):
        f.box((x - 0.12, y - 0.12, 0), (x + 0.12, y + 0.12, 0.35), legs)
    f.box((-hx, -hy, 0.35), (hx, hy, 1.3), frame, 0.08)
    if chaise:
        f.box((-hx, hy - 0.2, 0.35), (-hx + arm + seat_w, yf, 1.3), frame, 0.08)
    f.box((-hx, -hy, 1.3), (-hx + arm, yf, 2.75), frame, 0.14)
    f.box((hx - arm, -hy, 1.3), (hx, hy, 2.75), frame, 0.14)
    f.box((-hx + arm, -hy, 1.3), (hx - arm, -hy + 0.8, 3.05), frame, 0.12)
    add(prefix + "_Frame", room, b)
    for i in range(n):
        x0 = -hx + arm + i * seat_w + 0.03
        x1 = x0 + seat_w - 0.06
        cb = B()
        cf = Fr(cb, cx, cy, z, facing)
        front = (yf if (chaise and i == 0) else hy) + 0.02
        cf.box((x0, -hy + 0.82, 1.32), (x1, front, 2.2), cush, 0.14)
        add(seat_names[i], room, cb, kind="cushion")
        if i < len(back_names):
            bb = B()
            bf = Fr(bb, cx, cy, z, facing)
            bf.box((x0, -hy + 0.82, 2.22), (x1, -hy + 1.65, 3.6), cush, 0.16)
            add(back_names[i], room, bb, kind="cushion")
    if throw:   # throw pillow sitting on the arm-side seat corner (decor, own object)
        tb = B()
        tf = Fr(tb, cx, cy, z, facing)
        x = hx - arm - 0.9
        tf.box((x - 0.65, -hy + 1.7, 2.2), (x + 0.65, -hy + 2.1, 3.3), throw, 0.15)
        add(prefix + "_ThrowPillow", room, tb)


def dining_chair(room, name, seat_name, cx, cy, facing, col="walnut", fab="fab_linen"):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    w, d = 1.9, 1.9
    for sx in (-1, 1):
        for sy in (-1, 1):
            f.box((sx * (w / 2 - 0.12) - 0.09, sy * (d / 2 - 0.12) - 0.09, 0),
                  (sx * (w / 2 - 0.12) + 0.09, sy * (d / 2 - 0.12) + 0.09, 1.65), col)
    f.box((-w / 2, -d / 2, 1.5), (w / 2, d / 2, 1.75), col, 0.03)
    for sx in (-1, 1):   # back posts
        f.box((sx * (w / 2 - 0.12) - 0.09, -d / 2, 1.75), (sx * (w / 2 - 0.12) + 0.09, -d / 2 + 0.18, 4.4), col, 0.02)
    f.box((-w / 2 + 0.1, -d / 2, 3.7), (w / 2 - 0.1, -d / 2 + 0.16, 4.35), col, 0.03)
    for x in (-0.45, 0, 0.45):
        f.box((x - 0.07, -d / 2 + 0.03, 2.25), (x + 0.07, -d / 2 + 0.13, 3.7), col)
    f.box((-w / 2 + 0.15, -d / 2 + 0.04, 2.2), (w / 2 - 0.15, -d / 2 + 0.14, 2.3), col)
    add(name, room, b)
    sb = B()
    sf = Fr(sb, cx, cy, z, facing)
    sf.box((-w / 2 + 0.06, -d / 2 + 0.2, 1.75), (w / 2 - 0.06, d / 2 - 0.04, 2.2), fab, 0.1)
    add(seat_name, room, sb, kind="cushion")


def simple_chair(room, name, cx, cy, facing, col="birch", seat="fab_green"):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    w = 1.8
    for sx in (-1, 1):
        for sy in (-1, 1):
            f.box((sx * 0.75 - 0.08, sy * 0.75 - 0.08, 0), (sx * 0.75 + 0.08, sy * 0.75 + 0.08, 1.7), col)
    f.box((-w / 2, -w / 2, 1.7), (w / 2, w / 2, 1.9), col, 0.03)
    f.box((-w / 2 + 0.1, -w / 2 + 0.15, 1.9), (w / 2 - 0.1, w / 2 - 0.1, 2.2), seat, 0.08)
    for sx in (-1, 1):
        f.box((sx * 0.75 - 0.08, -w / 2, 1.9), (sx * 0.75 + 0.08, -w / 2 + 0.16, 4.0), col)
    f.box((-w / 2 + 0.05, -w / 2, 3.2), (w / 2 - 0.05, -w / 2 + 0.14, 4.0), col, 0.03)
    add(name, room, b)


def bed(room, key, cx, cy, facing, W, L, frame="oak", head="fab_grey", blanket="blanket_m", npil=2,
        prefix=None, head_h=4.6):
    """Bed: frame + headboard (local -y), mattress, CA_Steam_<key>Blanket, CA_Steam_<key>Pillow1..n."""
    z = ROOMS[room][4]
    prefix = prefix or room
    hx, hy = W / 2, L / 2
    b = B()
    f = Fr(b, cx, cy, z, facing)
    for sx in (-1, 1):
        for y in (-hy + 0.5, hy - 0.3):
            f.box((sx * (hx - 0.3) - 0.15, y - 0.15, 0), (sx * (hx - 0.3) + 0.15, y + 0.15, 0.45), "wood_dk")
    f.box((-hx, -hy + 0.4, 0.45), (hx, hy, 1.45), frame, 0.06)
    f.box((-hx - 0.15, -hy, 0), (hx + 0.15, -hy + 0.4, head_h), frame, 0.06)
    f.box((-hx + 0.1, -hy + 0.4, 1.6), (hx - 0.1, -hy + 0.62, head_h - 0.3), head, 0.12)
    add(prefix + "_BedFrame", room, b)
    mb = B()
    mf = Fr(mb, cx, cy, z, facing)
    mf.box((-hx + 0.12, -hy + 0.64, 1.45), (hx - 0.12, hy - 0.1, 2.6), "bed_w", 0.12)
    add(prefix + "_Mattress", room, mb)
    bb = B()
    bf = Fr(bb, cx, cy, z, facing)
    rows = 1 if npil <= 2 else 2
    y0 = -hy + 0.64 + 2.05 + (0.45 if rows == 2 else 0.0)
    bf.box((-hx + 0.04, y0, 2.0), (hx - 0.04, hy - 0.02, 2.74), blanket, 0.1)
    bf.box((-hx + 0.08, y0 + 0.05, 2.74), (hx - 0.08, y0 + 0.75, 2.84), "bed_w", 0.04)   # folded sheet edge
    add(f"CA_Steam_{key}Blanket", room, bb, kind="cushion")
    pw = (W - 0.6) / npil if npil <= 2 else (W - 0.6) / 2
    rows = 1 if npil <= 2 else 2
    k = 0
    for r in range(rows):
        for i in range(2 if npil >= 2 else 1):
            k += 1
            pb = B()
            pf = Fr(pb, cx, cy, z, facing)
            x0 = -hx + 0.3 + i * pw + 0.05
            ya = -hy + 0.7 + r * 1.3
            za = 2.6
            pf.box((x0, ya, za), (x0 + pw - 0.1, ya + 1.25 - r * 0.25, za + 0.55 - r * 0.12),
                   "bed_w" if r == 0 else blanket, 0.18)
            add(f"CA_Steam_{key}Pillow{k}", room, pb, kind="cushion")


def pedal_bin(room, cx, cy, facing):
    """Kitchen-style pedal bin, 2.5 tall, 1.7 wide, 1.3 deep. Body origin = bottom centre, lid origin = hinge."""
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    f.prism(rrect(-0.8, -0.6, 0.8, 0.6, 0.3, 3), 0.0, 0.12, "black")
    f.prism(rrect(-0.85, -0.65, 0.85, 0.65, 0.32, 3), 0.12, 2.32, "steel", 0.02)
    f.box((-0.35, 0.55, 0.05), (0.35, 0.9, 0.2), "black", 0.03)      # pedal
    f.box((-0.5, -0.68, 2.12), (-0.3, -0.6, 2.32), "black")           # hinge blocks
    f.box((0.3, -0.68, 2.12), (0.5, -0.6, 2.32), "black")
    add(f"Bin_{room}", room, b, origin=tuple(f.p(0, 0, 0)), kind="bin", facing=facing)
    lb = B()
    lf = Fr(lb, cx, cy, z, facing)
    lf.prism(rrect(-0.86, -0.66, 0.86, 0.66, 0.33, 3), 2.32, 2.42, "steel", 0.02)
    lf.prism(rrect(-0.7, -0.5, 0.7, 0.5, 0.25, 3), 2.42, 2.5, "steel", 0.02)
    hinge = f.p(0, -0.66, 2.32)
    axis = f.M.to_3x3() @ Vector((1, 0, 0))
    add(f"Bin_{room}_Lid", room, lb, origin=tuple(hinge), kind="bin",
        hinge_point=[round(c, 3) for c in hinge], hinge_axis=[round(c, 3) for c in axis],
        open_note="rotate about hinge_axis so the front edge lifts (about 70 deg)")


def mirror(room, key, cx, cy, zc, facing, w, h, frame="brass", glass_name=None):
    """Wall mirror: frame bars (own object) + Glass_<key>Mirror box 0.1 thick."""
    b = B()
    f = Fr(b, cx, cy, zc, facing)
    t = 0.22
    f.box((-w / 2 - t, 0, -h / 2 - t), (w / 2 + t, 0.18, -h / 2), frame, 0.03)
    f.box((-w / 2 - t, 0, h / 2), (w / 2 + t, 0.18, h / 2 + t), frame, 0.03)
    f.box((-w / 2 - t, 0, -h / 2), (-w / 2, 0.18, h / 2), frame, 0.03)
    f.box((w / 2, 0, -h / 2), (w / 2 + t, 0.18, h / 2), frame, 0.03)
    f.box((-w / 2, 0, -h / 2), (w / 2, 0.02, h / 2), "wood_dk")   # backer
    add(f"{key}_MirrorFrame", room, b, kind="wall")
    gb = B()
    gf = Fr(gb, cx, cy, zc, facing)
    gf.box((-w / 2, 0.02, -h / 2), (w / 2, 0.12, h / 2), "mirror")
    add(glass_name or f"Glass_{key}Mirror", room, gb, kind="wall")


def beanbag(room, name, cx, cy, col):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z)
    f.ico((0, 0, 0.75), 1.3, col, (1.0, 1.0, 0.6), sub=2)
    f.ico((0, -0.45, 1.25), 0.85, col, (1.0, 0.7, 0.75), sub=1)
    # flatten the bottom onto the floor
    for v in b.bm.verts:
        if v.co.z < z:
            v.co.z = z
    add(name, room, b)


def linen_cabinet(room, name, cx, cy, facing, w=3.0, d=1.6, h=7.0):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    hy = d / 2
    f.box((-w / 2, -hy, 0), (w / 2, hy - 0.06, h), "paint_w", 0.03)
    for sx in (-1, 1):
        a, c = (-w / 2 + 0.06, -0.03) if sx < 0 else (0.03, w / 2 - 0.06)
        f.box((a, hy - 0.06, 3.0), (c, hy, h - 0.1), "paint_w", 0.02)
        f.box((sx * 0.25 - 0.04, hy, 3.6), (sx * 0.25 + 0.04, hy + 0.08, 4.4), "brass")
    drawers(f, -w / 2 + 0.08, w / 2 - 0.08, 0.2, 2.9, 2, 1, hy - 0.06, "paint_w", "brass")
    f.lathe([(0, h), (0.3, h), (0.35, h + 0.5), (0, h + 0.5)], 10, "rug_coir", -0.6, 0)
    add(name, room, b)


def toilet(room, name, cx, cy, facing):
    """Local: tank at -y against the wall (wall plane at y = -1.3)."""
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    f.box((-0.85, -1.3, 1.65), (0.85, -0.82, 3.05), "porcelain", 0.08)
    f.box((-0.9, -1.33, 3.05), (0.9, -0.78, 3.18), "porcelain", 0.04)
    f.box((0.45, -0.8, 2.75), (0.65, -0.74, 2.85), "chrome")
    ov = Sc(1, 1.25, 1)
    f.lathe([(0, 0), (0.42, 0), (0.46, 0.25), (0.5, 0.7), (0.62, 1.2), (0.66, 1.45), (0, 1.45)], 14, "porcelain",
            0, 0.15, 0, ov)
    f.box((-0.42, -0.9, 0), (0.42, 0.1, 1.45), "porcelain", 0.06)
    f.lathe([(0, 1.45), (0.7, 1.45), (0.7, 1.55), (0, 1.55)], 14, "porcelain", 0, 0.12, 0, ov)
    f.lathe([(0, 1.55), (0.66, 1.55), (0.62, 1.63), (0, 1.63)], 14, "porcelain", 0, 0.12, 0, ov)
    f.box((-0.55, -0.85, 1.45), (0.55, -0.55, 1.65), "porcelain", 0.03)
    add(name, room, b)


def pedestal_sink(room, name, cx, cy, facing):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    f.lathe([(0, 0), (0.42, 0), (0.3, 0.3), (0.24, 1.8), (0.4, 2.55), (0, 2.55)], 12, "porcelain", 0, 0.0)
    f.lathe([(0, 2.5), (0.5, 2.5), (1.0, 2.9), (1.02, 3.15), (0.88, 3.15), (0.8, 2.92), (0, 2.82)], 16,
            "porcelain", 0, 0.0)
    f.rod((0, -0.9, 3.0), (0, -0.9, 3.55), 0.07, "chrome")
    f.rod((0, -0.9, 3.55), (0, -0.45, 3.5), 0.06, "chrome")
    f.box((-0.3, -1.05, 3.0), (0.3, -0.95, 3.2), "chrome")
    add(name, room, b)


def towel_ring(room, name, cx, cy, zc, facing):
    b = B()
    f = Fr(b, cx, cy, zc, facing)
    f.box((-0.2, 0, 0.15), (0.2, 0.15, 0.45), "chrome", 0.03)
    path = [f.p(0.4 * math.cos(TAU * k / 12), 0.22, 0.4 * math.sin(TAU * k / 12) - 0.15) for k in range(12)]
    sec = [(0.045 * math.cos(TAU * i / 5), 0.045 * math.sin(TAU * i / 5)) for i in range(5)]
    b.sweep(path, sec, "chrome", f.M.to_3x3() @ Vector((0, 1, 0)), closed=True)
    f.rod((0, 0.12, 0.3), (0, 0.22, 0.25), 0.05, "chrome")
    f.box((-0.42, 0.16, -1.6), (0.42, 0.3, 0.22), "rug_sky", 0.03)   # towel
    add(name, room, b, kind="wall")


def vanity(room, name, cx, cy, facing, w=6.0, d=2.2, h=3.2, col="cab_navy", n_sinks=2):
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    hy = d / 2
    f.box((-w / 2 + 0.1, -hy, 0), (w / 2 - 0.1, hy - 0.3, 0.35), "wood_dk")
    f.box((-w / 2, -hy, 0.35), (w / 2, hy - 0.06, h - 0.2), col, 0.03)
    drawers(f, -w / 2 + 0.1, w / 2 - 0.1, 0.45, h - 0.3, 2, 2 * n_sinks if w > 4 else 2, hy - 0.06, col, "brass")
    f.box((-w / 2 - 0.05, -hy, h - 0.2), (w / 2 + 0.05, hy + 0.08, h), "quartz", 0.03)
    for i in range(n_sinks):
        x = (-w / 4 if n_sinks == 2 else 0) + (w / 2 * i if n_sinks == 2 else 0)
        f.lathe([(0, h), (0.4, h), (0.75, h + 0.35), (0.78, h + 0.55), (0.66, h + 0.55), (0.6, h + 0.4),
                 (0, h + 0.3)], 14, "porcelain", x, 0.1)
        f.rod((x, -hy + 0.25, h), (x, -hy + 0.25, h + 1.0), 0.06, "brass")
        f.rod((x, -hy + 0.25, h + 1.0), (x, -hy + 0.7, h + 0.92), 0.05, "brass")
    add(name, room, b)


def bathtub(room, name, cx, cy, facing, w=5.2, d=2.65, h=2.0, freestanding=False):
    """Local: long side along x. Alcove tub: apron front at +y."""
    z = ROOMS[room][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    if freestanding:
        f.basin((-w / 2 + 0.2, -d / 2 + 0.2, 0.3), (w / 2 - 0.2, d / 2 - 0.2, h), 0.3, h - 0.6, "porcelain",
                "porcelain", 0.2)
        for sx in (-1, 1):
            for sy in (-1, 1):
                f.box((sx * (w / 2 - 0.6) - 0.15, sy * (d / 2 - 0.5) - 0.15, 0),
                      (sx * (w / 2 - 0.6) + 0.15, sy * (d / 2 - 0.5) + 0.15, 0.35), "brass")
        f.rod((w / 2 - 0.15, 0, 0), (w / 2 - 0.15, 0, h + 1.2), 0.07, "brass")
        f.rod((w / 2 - 0.15, 0, h + 1.2), (w / 2 - 0.65, 0, h + 1.0), 0.06, "brass")
    else:
        f.basin((-w / 2, -d / 2, 0), (w / 2, d / 2, h), 0.32, h - 0.55, "porcelain", "porcelain", 0.04)
        f.rod((-w / 2 + 0.05, -0.0, h + 0.3), (-w / 2 + 0.5, 0.0, h + 0.25), 0.07, "chrome")
    add(name, room, b)


# ---------------------------------------------------------------- rooms
def build_office():
    rm, z = "Office", GZ
    one("Office_Desk", rm, lambda b: desk(b, -23, 0.5, z, "+Y", 6.0, 3.0))
    office_chair(rm, -23, 3.35, "-Y")
    one("Office_Monitor", rm, lambda b: monitor(b, -23, -0.4, z + 3.4, "+Y"))
    bookshelf(rm, "Office_Bookshelf", -23, 10.95, "-Y", 6.0, 1.4, 7.5, 5, "walnut", seed=3)
    filing_cabinet(rm, "Office_FilingCabinet", -34.45, 10.5, "-Y")
    rug(rm, "Office", -33.0, 2.43, -23.0, 9.0, "rug_navy", "rug_bord")
    plant(rm, "Office_Plant", -9.3, -8.5, 0.9, tall=True)
    pedal_bin(rm, -18.95, 1.2, "+Y")
    art(rm, "Office_Art", -8.35, 8.5, z + 7.0, "-X", 3.0, 2.4, ("rug_navy", "c_yellow"))
    floor_lamp(rm, "Office_FloorLamp", -34.6, -1.0 + 8.0)
    sofa(rm, "Office_Armchair", -30.0, 2.0, "+X", ["CA_Steam_OfficeArmchairSeat"], ["CA_Steam_OfficeArmchairBack"],
         seat_w=2.6, depth=3.3, arm=0.75, frame="leather", cush="leather", legs="wood_dk")


def desk(b, cx, cy, z, facing, w, d, col="oak", legs="blk_metal"):
    f = Fr(b, cx, cy, z, facing)
    hy = d / 2
    f.box((-w / 2, -hy, 3.25), (w / 2, hy, 3.4), col, 0.03)
    # drawer pedestal on the right, metal legs on the left
    f.box((w / 2 - 1.6, -hy + 0.1, 0), (w / 2 - 0.1, hy - 0.1, 3.25), col, 0.03)
    drawers(f, w / 2 - 1.55, w / 2 - 0.15, 0.15, 3.15, 3, 1, hy - 0.1, "birch")
    for sy in (-1, 1):
        f.box((-w / 2 + 0.15, sy * (hy - 0.2) - 0.08, 0), (-w / 2 + 0.31, sy * (hy - 0.2) + 0.08, 3.25), legs)
    f.box((-w / 2 + 0.15, -0.08, 0.3), (-w / 2 + 0.31, 0.08, 0.45), legs)
    f.box((-w / 2 + 0.15, -hy + 0.12, 0.3), (-w / 2 + 0.31, hy - 0.12, 0.45), legs)
    f.box((-w / 2 + 0.3, -hy + 0.05, 2.7), (w / 2 - 1.6, -hy + 0.15, 3.25), col)   # modesty panel


def monitor(b, cx, cy, z, facing):
    f = Fr(b, cx, cy, z, facing)
    f.box((-0.5, -0.35, 0), (0.5, 0.25, 0.06), "blk_metal", 0.02)
    f.box((-0.1, -0.2, 0.06), (0.1, -0.05, 1.0), "blk_metal")
    f.box((-1.5, -0.08, 0.7), (1.5, 0.08, 2.5), "black", 0.04)
    f.box((-1.42, 0.08, 0.78), (1.42, 0.1, 2.42), "screen")
    f.box((-1.1, 0.9, 0), (1.1, 1.55, 0.08), "plastic_g", 0.02)     # keyboard
    f.box((1.4, 1.0, 0), (1.72, 1.45, 0.1), "plastic_g", 0.03)      # mouse
    # desk lamp
    f.cyl(-2.2, 0.2, 0, 0.08, 0.3, "blk_metal", 10)
    f.rod((-2.2, 0.2, 0.08), (-2.3, 0.0, 1.3), 0.04, "blk_metal")
    f.rod((-2.3, 0.0, 1.3), (-1.9, 0.5, 1.6), 0.04, "blk_metal")
    f.lathe([(0, -0.3), (0.28, -0.3), (0.14, 0.0), (0, 0.0)], 10, "c_yellow", -1.9, 0.5, 1.75)


def office_chair(rm, cx, cy, facing):
    z = ROOMS[rm][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    for k in range(5):
        a = TAU * k / 5 + 0.3
        p = (1.0 * math.cos(a), 1.0 * math.sin(a), 0.28)
        f.rod((0, 0, 0.3), p, 0.07, "blk_metal", 5)
        f.box((p[0] - 0.12, p[1] - 0.12, 0), (p[0] + 0.12, p[1] + 0.12, 0.22), "black", 0.04)
    f.cyl(0, 0, 0.25, 0.45, 0.2, "blk_metal", 10)
    f.cyl(0, 0, 0.45, 1.65, 0.09, "chrome", 8)
    f.box((-0.8, -0.8, 1.6), (0.8, 0.8, 1.8), "blk_metal", 0.03)
    f.box((-0.15, -1.05, 1.65), (0.15, -0.9, 2.6), "blk_metal")
    f.box((-0.15, -1.05, 1.65), (0.15, -0.5, 1.8), "blk_metal")
    f.box((-0.95, -1.1, 2.4), (0.95, -0.85, 4.6), "fab_grey", 0.15)
    for sx in (-1, 1):
        f.box((sx * 1.05 - 0.08, -0.4, 1.7), (sx * 1.05 + 0.08, -0.25, 2.8), "blk_metal")
        f.box((sx * 1.05 - 0.12, -0.6, 2.8), (sx * 1.05 + 0.12, 0.45, 2.92), "black", 0.03)
        f.box((sx * 0.95 - 0.1, -0.4, 1.65), (sx * 1.05, -0.25, 1.75), "blk_metal")
    add("Office_Chair", rm, b)
    sb = B()
    sf = Fr(sb, cx, cy, z, facing)
    sf.box((-0.95, -0.85, 1.8), (0.95, 0.95, 2.25), "fab_grey", 0.12)
    add("CA_Steam_OfficeChairSeat", rm, sb, kind="cushion")


def filing_cabinet(rm, name, cx, cy, facing):
    z = ROOMS[rm][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    f.box((-0.9, -1.15, 0), (0.9, 1.09, 4.4), "steel_dk", 0.03)
    for i in range(3):
        za = 0.15 + i * 1.4
        f.box((-0.82, 1.09, za), (0.82, 1.15, za + 1.3), "steel", 0.02)
        f.box((-0.3, 1.15, za + 0.9), (0.3, 1.25, za + 1.0), "chrome")
        f.box((-0.25, 1.15, za + 1.08), (0.25, 1.17, za + 1.2), "paint_w")
    f.prism(rrect(-0.6, -0.4, 0.6, 0.4, 0.15, 2), 4.4, 4.5, "c_cream", x=0, y=0)   # paper tray
    add(name, rm, b)


def build_foyer():
    rm, z = "Foyer", GZ
    rug(rm, "Foyer", -2.5, -6.5, 6.5, 0.5, "rug_coir", "rug_bord_dk", 0.35)
    console(rm, "Foyer_Console", 10.95, 7.6, "-X", 4.0, 1.4, 3.0, "walnut")
    mirror(rm, "Foyer", 11.65, 7.6, z + 6.6, "-X", 3.0, 3.6, "brass", glass_name="Foyer_MirrorGlass")
    bench(rm, "Foyer_Bench", -6.9, 7.1, "+X", 3.4, 1.5)
    coat_rack(rm, "Foyer_CoatRack", -6.6, -8.3)
    plant(rm, "Foyer_Plant", -6.8, 10.6, 0.9)


def bench(rm, name, cx, cy, facing, w, d, col="oak", cushion="fab_terra"):
    z = ROOMS[rm][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    for sx in (-1, 1):
        f.box((sx * (w / 2 - 0.1) - 0.1, -d / 2, 0), (sx * (w / 2 - 0.1) + 0.1, d / 2, 1.55), col, 0.02)
    f.box((-w / 2, -d / 2, 1.4), (w / 2, d / 2, 1.6), col, 0.03)
    f.box((-w / 2 + 0.2, -d / 2 + 0.05, 0.4), (w / 2 - 0.2, d / 2 - 0.05, 0.5), col)
    f.box((-w / 2 + 0.05, -d / 2 + 0.05, 1.6), (w / 2 - 0.05, d / 2 - 0.05, 1.9), cushion, 0.1)
    # shoes / basket underneath
    f.box((-w / 2 + 0.4, -0.4, 0.5), (-w / 2 + 0.75, 0.45, 0.75), "black", 0.04)
    f.box((-w / 2 + 0.85, -0.4, 0.5), (-w / 2 + 1.2, 0.45, 0.75), "black", 0.04)
    f.box((0.2, -0.5, 0.5), (w / 2 - 0.4, 0.5, 1.2), "rug_coir", 0.05)
    add(name, rm, b)


def coat_rack(rm, name, cx, cy):
    z = ROOMS[rm][4]
    b = B()
    f = Fr(b, cx, cy, z)
    for k in range(3):
        a = TAU * k / 3
        f.rod((0, 0, 0.6), (0.8 * math.cos(a), 0.8 * math.sin(a), 0.05), 0.07, "walnut", 5)
    f.cyl(0, 0, 0.3, 6.4, 0.1, "walnut", 8)
    f.lathe([(0, 6.4), (0.14, 6.4), (0.1, 6.6), (0, 6.6)], 8, "walnut")
    for k in range(4):
        a = TAU * k / 4 + 0.4
        f.rod((0, 0, 5.8), (0.55 * math.cos(a), 0.55 * math.sin(a), 6.2), 0.05, "brass", 5)
    f.box((0.12, -0.3, 4.0), (0.45, 0.3, 5.85), "fab_green", 0.12)      # coat
    f.box((-0.42, -0.25, 4.4), (-0.12, 0.25, 5.75), "c_red", 0.1)       # scarf/bag
    add(name, rm, b)


def build_living():
    rm, z = "Living", GZ
    sofa(rm, "Living_Sofa", 35.2, 1.75, "+Y", [f"CA_Steam_LivingSofaSeat{i}" for i in (1, 2, 3)],
         [f"CA_Steam_LivingSofaBack{i}" for i in (1, 2, 3)], throw="fab_mustard")
    sofa(rm, "Living_Armchair1", 27.3, 5.85, "+X", ["CA_Steam_ArmchairSeat1"], ["CA_Steam_ArmchairBack1"],
         seat_w=2.8, depth=3.4, arm=0.8, frame="fab_mustard", cush="fab_mustard")
    sofa(rm, "Living_Armchair2", 41.1, 9.4, "-X", ["CA_Steam_ArmchairSeat2"], ["CA_Steam_ArmchairBack2"],
         seat_w=2.8, depth=3.4, arm=0.8, frame="fab_mustard", cush="fab_mustard")
    coffee_table(rm, "Living_CoffeeTable", 35.2, 6.8, 6.0, 2.4)
    tv_console(rm, "Living_TVConsole", 35.2, 10.85, "-Y", 6.2, 1.6, 2.0)
    tv(rm, "Living_TV", 35.2, 10.95, z + 2.0, "-Y", 5.6)
    side_table(rm, "Living_SideTable", 28.6, 1.6)
    console(rm, "Living_SofaTable", 35.2, -0.85, "-Y", 6.4, 1.3, 2.6, "walnut", lamp=False, bowl=True)
    sofa(rm, "Living_ReadingChair", 25.4, -5.0, "-X", ["CA_Steam_ReadingChairSeat"], ["CA_Steam_ReadingChairBack"],
         seat_w=2.8, depth=3.4, arm=0.8, frame="fab_green", cush="fab_green")
    bookshelf(rm, "Living_Bookshelf", 13.1, 8.6, "+X", 6.0, 1.4, 7.5, 5, "oak", seed=7)
    rug(rm, "Living", 25.0, -3.83, 41.0, 8.17, "rug_rust", "rug_bord", 0.5)
    floor_lamp(rm, "Living_FloorLamp", 13.3, -8.6)
    floor_lamp(rm, "Living_FloorLamp2", 42.6, 10.6)
    plant(rm, "Living_Plant1", 42.6, -8.6, 1.0, tall=True)
    plant(rm, "Living_Plant2", 18.0, 10.7, 0.95)
    art(rm, "Living_Art", 35.2, 11.65, z + 9.3, "-Y", 5.0, 2.8, ("fab_terra", "rug_sage"))


def tv_console(rm, name, cx, cy, facing, w, d, h, col="walnut"):
    z = ROOMS[rm][4]
    b = B()
    f = Fr(b, cx, cy, z, facing)
    hy = d / 2
    for sx in (-1, 1):
        f.box((sx * (w / 2 - 0.3) - 0.08, -hy + 0.2, 0), (sx * (w / 2 - 0.3) + 0.08, hy - 0.2, 0.4), "blk_metal")
    f.box((-w / 2, -hy, 0.4), (w / 2, hy - 0.06, h), col, 0.04)
    n = 3
    dw = (w - 0.2) / n
    for i in range(n):
        a = -w / 2 + 0.1 + i * dw + 0.03
        if i == 1:   # open media shelf with a box
            f.box((a, hy - 0.06, 0.55), (a + dw - 0.06, hy - 0.04, 0.62), col)
            f.box((a + 0.3, -hy + 0.3, 0.62), (a + dw - 0.4, hy - 0.2, 0.9), "black", 0.03)
        else:
            f.box((a, hy - 0.06, 0.5), (a + dw - 0.06, hy, h - 0.1), "birch", 0.02)
            f.box((a + dw / 2 - 0.25, hy, h - 0.35), (a + dw / 2 + 0.25, hy + 0.07, h - 0.28), "brass")
    add(name, rm, b)


def tv(rm, name, cx, cy, z0, facing, w):
    b = B()
    f = Fr(b, cx, cy, z0, facing)
    h = w * 9 / 16
    f.box((-0.8, -0.35, 0), (0.8, 0.35, 0.06), "blk_metal", 0.02)
    f.box((-0.12, -0.15, 0.06), (0.12, 0.0, 0.55), "blk_metal")
    f.box((-w / 2, -0.1, 0.4), (w / 2, 0.08, 0.4 + h), "black", 0.03)
    f.box((-w / 2 + 0.08, 0.08, 0.48), (w / 2 - 0.08, 0.1, 0.32 + h), "screen")
    add(name, rm, b)


def build_kitchen():
    rm, z = "Kitchen", GZ
    zt = z + 3.2           # cabinet top / counter underside
    zc = z + 3.6           # counter top (3.6 above floor)
    yb0, yb1 = 43.05, 45.4   # back run cabinet depth
    xl0, xl1 = -35.4, -33.05  # left run
    # --- base cabinets (back run, left run)
    def base_run(b, x0, x1, y0, y1, along_x, front_dir, ndoor):
        b.box((x0 + (0.1 if along_x else 0.0), y0, z), (x1 - (0.1 if along_x else 0), y1, z + 0.4), "wood_dk")
        if along_x:
            b.box((x0, y0 + 0.12 * (front_dir < 0), z + 0.0), (x1, y1, zt), "cab_sage")
        # doors
        if along_x:
            dw = (x1 - x0) / ndoor
            for i in range(ndoor):
                a, c = x0 + i * dw + 0.05, x0 + (i + 1) * dw - 0.05
                b.box((a, y0 - 0.06, z + 0.5), (c, y0, zt - 1.0), "cab_sage", 0.025)
                b.box((a, y0 - 0.06, zt - 0.92), (c, y0, zt - 0.1), "cab_sage", 0.025)
                m = (a + c) / 2
                b.box((m - 0.3, y0 - 0.14, zt - 0.56), (m + 0.3, y0 - 0.06, zt - 0.48), "brass")
                hx = c - 0.22 if i % 2 == 0 else a + 0.22
                b.box((hx - 0.04, y0 - 0.14, zt - 1.7), (hx + 0.04, y0 - 0.06, zt - 1.2), "brass")
        else:
            dw = (y1 - y0) / ndoor
            for i in range(ndoor):
                a, c = y0 + i * dw + 0.05, y0 + (i + 1) * dw - 0.05
                b.box((x1, a, z + 0.5), (x1 + 0.06, c, zt - 1.0), "cab_sage", 0.025)
                b.box((x1, a, zt - 0.92), (x1 + 0.06, c, zt - 0.1), "cab_sage", 0.025)
                m = (a + c) / 2
                b.box((x1 + 0.06, m - 0.3, zt - 0.56), (x1 + 0.14, m + 0.3, zt - 0.48), "brass")
                hy = c - 0.22 if i % 2 == 0 else a + 0.22
                b.box((x1 + 0.06, hy - 0.04, zt - 1.7), (x1 + 0.14, hy + 0.04, zt - 1.2), "brass")

    def back_cabs(b):
        b.box((-35.4, yb0, z + 0.4), (-30.55, yb1, zt), "cab_sage")
        base_run(b, -33.0, -30.55, yb0, yb1, True, -1, 1)
        b.box((-27.45, yb0, z + 0.4), (-21.05, yb1, zt), "cab_sage")
        base_run(b, -27.45, -21.05, yb0, yb1, True, -1, 3)
        b.box((-35.4, yb0, z), (-33.0, yb1, z + 0.4), "wood_dk")
    one("Kitchen_BaseCabinetsBack", rm, back_cabs, allow_window=True)

    def left_cabs(b):
        b.box((xl0, 29.4, z + 0.4), (xl1, yb0, zt), "cab_sage")
        b.box((xl0, 29.4, z), (xl1 - 0.1, yb0, z + 0.4), "wood_dk")
        base_run(b, xl0, xl1, 29.45, yb0 - 0.05, False, 1, 6)
    one("Kitchen_BaseCabinetsLeft", rm, left_cabs, allow_window=True)

    def sink_cab(b):
        b.box((-21.0, yb0, z + 0.4), (-17.05, yb1, zt), "cab_sage")
        base_run(b, -21.0, -17.05, yb0, yb1, True, -1, 2)
    one("Kitchen_SinkCabinet", rm, sink_cab, allow_window=True)

    # --- countertops (quartz, 0.4 thick, 0.1 overhang)
    def counter_l(b):
        b.prism([(-35.42, 29.3), (-32.95, 29.3), (-32.95, 42.95), (-30.55, 42.95), (-30.55, 45.42),
                 (-35.42, 45.42)], Matrix(), zt, zc, "quartz", 0.03)
    one("Kitchen_CounterCorner", rm, counter_l, allow_window=True)
    one("Kitchen_CounterBack", rm, lambda b: b.box((-27.45, 42.95, zt), (-21.0, 45.42, zc), "quartz", 0.03),
        allow_window=True)

    def counter_sink(b):
        b.basin((-21.0, 42.95, zt), (-17.05, 45.42, zc), 0.0001, 0.0, "quartz", "quartz")   # placeholder replaced
    # sink counter: quartz frame around a steel basin
    def sink_piece(b):
        b.box((-21.0, 42.95, zt), (-17.05, 43.35, zc), "quartz", 0.03)
        b.box((-21.0, 44.95, zt), (-17.05, 45.42, zc), "quartz", 0.03)
        b.box((-21.0, 43.35, zt), (-20.55, 44.95, zc), "quartz")
        b.box((-17.5, 43.35, zt), (-17.05, 44.95, zc), "quartz")
        b.basin((-20.55, 43.35, zt - 0.9), (-17.5, 44.95, zc - 0.02), 0.06, 0.85, "steel", "steel_dk", 0.0, 0.02)
        # faucet (low, at the back corner so the window stays wipeable)
        b.lathe([(0, zc), (0.12, zc), (0.1, zc + 0.15), (0, zc + 0.15)], 8, "chrome", T(-17.75, 45.15, 0))
        b.rod((-17.75, 45.15, zc + 0.1), (-17.75, 45.15, zc + 1.05), 0.06, "chrome")
        b.rod((-17.75, 45.15, zc + 1.05), (-18.35, 44.55, zc + 0.85), 0.05, "chrome")
        b.box((-17.85, 44.95, zc + 0.55), (-17.65, 45.1, zc + 0.62), "chrome")
    one("Kitchen_CounterSink", rm, sink_piece, allow_window=True)

    # --- dishwasher
    def dishwasher(b):
        b.box((-17.0, yb0 + 0.1, z), (-14.1, yb1, zt), "steel_dk")
        b.box((-16.95, yb0 + 0.04, z + 0.35), (-14.15, yb0 + 0.1, zt - 0.05), "steel", 0.03)
        b.rod((-16.6, yb0 - 0.05, zt - 0.4), (-14.5, yb0 - 0.05, zt - 0.4), 0.06, "chrome")
        b.box((-14.1, 42.95, zt), (-14.05, 45.42, zc), "quartz")
        b.box((-17.05, 42.95, zt), (-14.1, 45.42, zc), "quartz", 0.03)
    one("Kitchen_Dishwasher", rm, dishwasher, allow_window=True)

    # --- range
    def rng(b):
        b.box((-30.45, 42.9, z), (-27.55, 45.4, zc - 0.1), "steel", 0.03)
        b.box((-30.45, 42.9, zc - 0.1), (-27.55, 45.4, zc), "black", 0.02)
        b.box((-30.4, 45.0, zc), (-27.6, 45.4, zc + 0.7), "steel", 0.03)
        for (x, y, r) in ((-29.7, 43.6, 0.42), (-28.3, 43.6, 0.34), (-29.7, 44.6, 0.34), (-28.3, 44.6, 0.42)):
            b.lathe([(0, zc), (r, zc), (r, zc + 0.06), (0, zc + 0.06)], 12, "blk_metal", T(x, y, 0))
        b.box((-30.3, 42.84, z + 0.6), (-27.7, 42.9, zc - 0.9), "glass_dk", 0.02)
        b.box((-30.35, 42.84, z + 0.5), (-27.65, 42.86, z + 0.6), "steel")
        b.rod((-30.0, 42.65, zc - 0.75), (-28.0, 42.65, zc - 0.75), 0.06, "chrome")
        for x in (-30.0, -29.4, -28.6, -28.0):
            b.lathe([(0, 0), (0.1, 0), (0.1, 0.12), (0, 0.12)], 8, "black", T(x, 42.9, zc - 0.35) @ Rot(90, "X"))
    one("Kitchen_Range", rm, rng)

    # --- hood (canopy + chimney up to the ceiling)
    def hood(b):
        b.prism([(-30.6, 0), (-27.4, 0), (-28.2, 1.6), (-29.8, 1.6)], T(0, 45.4, 0) @ Rot(90, "X") @ Matrix(),
                0, 1.5, "steel", 0.02)
        b.box((-29.6, 44.3, z + 7.9), (-28.4, 45.4, CEIL[GZ]), "steel", 0.02)
    # canopy built as a box stack for clean axis-aligned shape
    def hood2(b):
        b.box((-30.6, 43.7, z + 6.4), (-27.4, 45.4, z + 6.75), "steel", 0.03)
        b.prism([(-30.6, 43.7), (-27.4, 43.7), (-27.4, 45.4), (-30.6, 45.4)], Matrix(), z + 6.75, z + 6.8, "steel")
        b.box((-30.2, 44.0, z + 6.8), (-27.8, 45.4, z + 7.9), "steel", 0.03)
        b.box((-29.6, 44.3, z + 7.9), (-28.4, 45.4, CEIL[GZ]), "steel", 0.02)
        b.box((-30.3, 43.75, z + 6.36), (-27.7, 44.95, z + 6.4), "steel_dk")
    one("Kitchen_Hood", rm, hood2, kind="wall")

    # --- upper cabinets (back wall only; keep the sink + side windows clear)
    def uppers(b, x0, x1, n):
        if True:
            b.box((x0, 44.1, z + 5.8), (x1, 45.4, z + 9.6), "cab_sage", 0.03)
            dw = (x1 - x0) / n
            for i in range(n):
                a, c = x0 + i * dw + 0.05, x0 + (i + 1) * dw - 0.05
                b.box((a, 44.04, z + 5.85), (c, 44.1, z + 9.55), "cab_sage", 0.025)
                hx = c - 0.25 if i % 2 == 0 else a + 0.25
                b.box((hx - 0.04, 43.96, z + 5.95), (hx + 0.04, 44.04, z + 6.5), "brass")
            b.box((x0, 44.0, z + 9.6), (x1, 45.4, z + 9.8), "paint_w")

    def upper_fridge(b):
        b.box((-13.75, 42.75, z + 7.3), (-10.75, 45.4, z + 9.6), "cab_sage", 0.03)    # above fridge
        b.box((-13.7, 42.69, z + 7.35), (-10.8, 42.75, z + 9.55), "cab_sage", 0.025)
        b.box((-12.6, 42.61, z + 7.5), (-11.9, 42.69, z + 7.58), "brass")
    one("Kitchen_UpperCabinetsL", rm, lambda b: uppers(b, -35.4, -30.75, 2), kind="wall")
    one("Kitchen_UpperCabinetsR", rm, lambda b: uppers(b, -27.25, -24.1, 1), kind="wall")
    one("Kitchen_UpperCabinetFridge", rm, upper_fridge, kind="wall")

    # --- fridge
    def fridge(b):
        b.box((-13.75, 42.8, z), (-10.75, 45.4, z + 7.1), "steel", 0.04)
        b.box((-13.7, 42.68, z + 2.9), (-12.27, 42.8, z + 7.0), "steel", 0.03)
        b.box((-12.23, 42.68, z + 2.9), (-10.8, 42.8, z + 7.0), "steel", 0.03)
        b.box((-13.7, 42.68, z + 0.2), (-10.8, 42.8, z + 2.82), "steel", 0.03)
        for x in (-12.45, -12.05):
            b.rod((x, 42.55, z + 3.6), (x, 42.55, z + 6.0), 0.05, "chrome")
            b.box((x - 0.04, 42.55, z + 3.6), (x + 0.04, 42.68, z + 3.68), "chrome")
            b.box((x - 0.04, 42.55, z + 5.92), (x + 0.04, 42.68, z + 6.0), "chrome")
        b.rod((-13.2, 42.55, z + 2.4), (-11.3, 42.55, z + 2.4), 0.05, "chrome")
        b.box((-13.35, 42.66, z + 4.6), (-12.65, 42.68, z + 5.6), "glass_dk")   # water dispenser
    one("Kitchen_Fridge", rm, fridge)

    # --- island
    def island(b):
        b.box((-23.6, 33.2, z), (-16.4, 36.3, z + 0.4), "wood_dk")
        b.box((-23.8, 33.2, z + 0.4), (-16.2, 36.3, zt), "cab_navy", 0.03)
        for i in range(3):   # drawer + door bank on the kitchen side (+Y)
            a = -23.7 + i * 2.5 + 0.05
            b.box((a, 36.3, z + 0.5), (a + 2.4, 36.36, zt - 1.0), "cab_navy", 0.025)
            b.box((a, 36.3, zt - 0.92), (a + 2.4, 36.36, zt - 0.1), "cab_navy", 0.025)
            b.box((a + 0.9, 36.36, zt - 0.56), (a + 1.5, 36.44, zt - 0.48), "brass")
        b.box((-24.2, 32.0, zt), (-15.8, 36.5, zc), "quartz", 0.03)
        b.box((-23.6, 33.1, z + 1.6), (-16.4, 33.2, zt - 0.2), "cab_navy")   # stool-side panel trim
        # fruit bowl
        b.lathe([(0, zc), (0.3, zc), (0.65, zc + 0.35), (0.6, zc + 0.37), (0, zc + 0.2)], 12, "walnut", T(-18.0, 35.0, 0))
        for (x, y, c) in ((-18.15, 35.0, "c_red"), (-17.85, 35.15, "c_yellow"), (-17.95, 34.8, "c_green")):
            b.ico((x, y, zc + 0.42), 0.2, c)
    one("Kitchen_Island", rm, island)
    for i, x in enumerate((-22.5, -20.0, -17.5)):
        one(f"Kitchen_Stool{i + 1}", rm, lambda b, x=x: stool(b, x, 30.95, z))
    # pendant lights over the island
    def pendants(b):
        for x in (-22.0, -18.0):
            b.lathe([(0, CEIL[GZ] - 0.1), (0.35, CEIL[GZ] - 0.1), (0.35, CEIL[GZ]), (0, CEIL[GZ])], 10, "blk_metal",
                    T(x, 34.25, 0))
            b.rod((x, 34.25, CEIL[GZ] - 0.1), (x, 34.25, z + 8.6), 0.03, "blk_metal", 4)
            b.lathe([(0, z + 7.6), (0.75, z + 7.6), (0.55, z + 8.3), (0.15, z + 8.65), (0, z + 8.65)], 14, "blk_metal",
                    T(x, 34.25, 0))
    one("Kitchen_Pendants", rm, pendants, kind="ceiling")
    # counter clutter: kettle, knife block, cutting board
    def clutter(b):
        b.lathe([(0, zc), (0.42, zc), (0.45, zc + 0.6), (0.3, zc + 0.85), (0, zc + 0.85)], 12, "c_red",
                T(-33.9, 40.0, 0))
        b.box((-34.6, 31.0, zc), (-33.7, 33.0, zc + 0.08), "birch", 0.02)
        b.box((-34.7, 34.0, zc), (-34.0, 34.6, zc + 0.9), "walnut", 0.04)
        b.lathe([(0, zc), (0.28, zc), (0.28, zc + 1.0), (0, zc + 1.0)], 10, "c_cream", T(-34.4, 29.9, 0))
        b.lathe([(0, zc), (0.24, zc), (0.24, zc + 0.8), (0, zc + 0.8)], 10, "c_cream", T(-33.8, 29.95, 0))
        b.box((-34.9, 44.6, zc), (-34.0, 45.3, zc + 1.1), "blk_metal", 0.04)   # coffee maker
    one("Kitchen_CounterDecor", rm, clutter, allow_window=True)
    rug(rm, "Kitchen", -28.0, 37.8, -16.0, 41.3, "rug_olive", "rug_bord", 0.4)
    pedal_bin(rm, -34.75, 26.9, "+X")


def stool(b, x, y, z):
    f = Fr(b, x, y, z)
    for k in range(4):
        a = TAU * k / 4 + R(45)
        f.rod((0.55 * math.cos(a), 0.55 * math.sin(a), 0), (0.42 * math.cos(a), 0.42 * math.sin(a), 2.7), 0.06,
              "blk_metal", 5)
    path = [f.p(0.5 * math.cos(TAU * k / 10), 0.5 * math.sin(TAU * k / 10), 0.9) for k in range(10)]
    sec = [(0.04 * math.cos(TAU * i / 4), 0.04 * math.sin(TAU * i / 4)) for i in range(4)]
    b.sweep(path, sec, "blk_metal", Vector((0, 0, 1)), closed=True)
    f.lathe([(0, 2.65), (0.72, 2.65), (0.75, 2.8), (0.7, 2.9), (0, 2.92)], 14, "oak")


def build_dining():
    rm, z = "Dining", GZ
    def table(b):
        f = Fr(b, 9.0, 34.2, z)
        f.box((-4.0, -2.2, 3.1), (4.0, 2.2, 3.4), "walnut", 0.04)
        f.box((-3.6, -1.85, 2.75), (3.6, 1.85, 3.1), "walnut")
        for sx in (-1, 1):
            for sy in (-1, 1):
                f.box((sx * 3.45 - 0.2, sy * 1.7 - 0.2, 0), (sx * 3.45 + 0.2, sy * 1.7 + 0.2, 3.1), "walnut", 0.03)
        f.box((-2.2, -0.5, 3.4), (2.2, 0.5, 3.42), "fab_linen")       # runner
        f.lathe([(0, 3.42), (0.25, 3.42), (0.3, 3.8), (0.12, 4.3), (0.08, 4.5), (0, 4.5)], 10, "glass_dk", 0.0, 0.0)
        for x in (-1.2, 1.2):
            f.cyl(x, 0, 3.42, 3.6, 0.22, "brass", 8)
            f.cyl(x, 0, 3.6, 4.4, 0.07, "c_cream", 6)
    one("Dining_Table", rm, table)
    rug(rm, "Dining", 1.5, 28.7, 15.5, 39.7, "rug_navy", "rug_bord", 0.5)
    chairs = [((7.0, 30.6), "+Y"), ((11.0, 30.6), "+Y"), ((7.0, 37.8), "-Y"), ((11.0, 37.8), "-Y"),
              ((3.7, 34.2), "+X"), ((14.3, 34.2), "-X")]
    for i, ((x, y), fc) in enumerate(chairs):
        dining_chair(rm, f"Dining_Chair{i + 1}", f"CA_Steam_DiningSeat{i + 1}", x, y, fc)
    dresser(rm, "Dining_Sideboard", 18.2, 44.65, "-Y", 6.0, 1.6, 3.2, "walnut", "walnut", rows=2, cols=3,
            decor=True)
    def pendant(b):
        c = CEIL[GZ]
        b.lathe([(0, c - 0.12), (0.5, c - 0.12), (0.5, c), (0, c)], 10, "brass", T(9.0, 34.2, 0))
        for x in (-2.0, 0.0, 2.0):
            b.rod((9.0 + x, 34.2, c - 0.12), (9.0 + x, 34.2, z + 9.2), 0.03, "blk_metal", 4)
        b.box((5.6, 33.9, z + 9.0), (12.4, 34.5, z + 9.2), "brass", 0.03)
        for x in (-2.4, 0.0, 2.4):
            b.lathe([(0, z + 8.1), (0.6, z + 8.1), (0.6, z + 8.2), (0.3, z + 8.95), (0, z + 9.0)], 14, "brass",
                    T(9.0 + x, 34.2, 0))
    one("Dining_Pendant", rm, pendant, kind="ceiling")
    plant(rm, "Dining_Plant", -0.6, 44.6, 1.0, tall=True)
    art(rm, "Dining_Art", 15.0, 24.35, z + 7.5, "+Y", 1.5, 1.5, ("c_yellow", "rug_sage"))


def build_family():
    rm, z = "Family", GZ
    sofa(rm, "Family_Sectional", 36.2, 35.65, "-Y", [f"CA_Steam_FamilySofaSeat{i}" for i in (1, 2, 3)],
         [f"CA_Steam_FamilySofaBack{i}" for i in (1, 2, 3)], frame="fab_oat", cush="fab_oat_c", chaise=2.8,
         throw="fab_terra")
    def tv_unit(b):
        f = Fr(b, 38.7, 25.15, z, "+Y")
        f.box((-3.3, -0.8, 0), (3.3, 0.74, 0.3), "wood_dk")
        f.box((-3.3, -0.8, 0.3), (3.3, 0.74, 2.2), "oak", 0.04)
        for i in range(4):
            a = -3.2 + i * 1.6 + 0.03
            f.box((a, 0.74, 0.4), (a + 1.54, 0.8, 2.1), "birch", 0.02)
            f.box((a + 0.6, 0.8, 1.75), (a + 0.94, 0.86, 1.82), "brass")
        # wall shelf above the TV
        f.box((-3.1, -0.8, 7.9), (3.1, 0.1, 8.1), "oak", 0.03)
        for x in (-2.6, 2.6):
            f.box((x - 0.06, -0.8, 7.5), (x + 0.06, -0.3, 7.9), "blk_metal")
        f.box((-2.4, -0.5, 8.1), (-1.6, -0.0, 8.8), "c_cream", 0.03)
        f.box((1.2, -0.6, 8.1), (2.6, -0.1, 8.4), "c_blue", 0.02)
        f.lathe([(0, 8.1), (0.2, 8.1), (0.25, 8.6), (0, 8.6)], 8, "pot", 0.4, -0.35)
    one("Family_TVUnit", rm, tv_unit)
    tv(rm, "Family_TV", 38.7, 25.2, z + 2.2, "+Y", 6.0)
    coffee_table(rm, "Family_CoffeeTable", 34.0, 29.8, 5.0, 2.4, col="walnut")
    side_table(rm, "Family_SideTable1", 29.6, 35.6)
    side_table(rm, "Family_SideTable2", 42.6, 38.6, 1.5, 1.5, 2.1, lamp=False)
    rug(rm, "Family", 27.0, 27.0, 41.0, 38.0, "rug_sand", "rug_bord_dk", 0.4)
    plant(rm, "Family_Plant", 42.6, 44.5, 1.0, tall=True)
    floor_lamp(rm, "Family_FloorLamp", 19.5, 25.6)
    art(rm, "Family_Art", 24.0, 24.35, z + 7.0, "+Y", 4.0, 3.0, ("rug_navy", "fab_mustard"))


def build_laundry():
    rm, z = "Laundry", GZ
    def machine(b, cx, dryer):
        f = Fr(b, cx, 13.9, z, "+Y")
        f.box((-1.5, -1.5, 0), (1.5, 1.45, 3.6), "appliance", 0.06)
        f.box((-1.45, 1.0, 3.0), (1.45, 1.47, 3.55), "plastic_g", 0.03)
        f.box((0.4, 1.47, 3.15), (1.1, 1.5, 3.4), "screen")
        f.lathe([(0, 3.2), (0.13, 3.2), (0.13, 3.3), (0, 3.3)], 8, "chrome", -0.8, 1.5, 0, Matrix())
        ring = T(0, 1.45, 1.6) @ Rot(-90, "X")
        f.b.lathe([(0, 0), (1.0, 0), (1.0, 0.1), (0.85, 0.14), (0, 0.14)], 16, "chrome", f.M @ ring)
        f.b.lathe([(0, 0.1), (0.78, 0.1), (0.7, 0.16), (0, 0.16)], 16, "glass_dk" if not dryer else "steel_dk",
                  f.M @ ring)
    one("Laundry_Washer", rm, lambda b: machine(b, -30.5, False))
    one("Laundry_Dryer", rm, lambda b: machine(b, -27.4, True))
    def shelf(b):
        b.box((-32.0, 12.35, z + 7.0), (-25.9, 13.6, z + 7.2), "oak", 0.03)
        for x in (-31.5, -26.4):
            b.box((x - 0.06, 12.35, z + 6.4), (x + 0.06, 13.3, z + 7.0), "blk_metal")
        for (x, c, h) in ((-31.3, "c_blue", 1.1), (-30.6, "c_yellow", 0.9), (-29.9, "fab_terra", 1.0)):
            b.box((x - 0.3, 12.6, z + 7.2), (x + 0.3, 13.2, z + 7.2 + h), c, 0.08)
        b.box((-28.8, 12.5, z + 7.2), (-27.0, 13.4, z + 7.9), "rug_coir", 0.05)      # basket
        b.box((-26.8, 12.6, z + 7.2), (-26.2, 13.3, z + 7.8), "bed_w", 0.05)         # towels
    one("Laundry_Shelf", rm, shelf, kind="wall")
    bench(rm, "Laundry_Bench", -24.05, 13.15, "+Y", 3.3, 1.6, "birch", "fab_green")
    def hooks(b):
        b.box((-25.5, 12.35, z + 5.6), (-22.6, 12.5, z + 6.0), "oak", 0.02)
        for x in (-25.0, -24.0, -23.0):
            b.rod((x, 12.5, z + 5.8), (x, 12.85, z + 6.1), 0.05, "brass", 5)
        b.box((-24.35, 12.5, z + 4.0), (-23.65, 12.95, z + 5.9), "c_blue", 0.1)    # rain jacket
    one("Laundry_CoatHooks", rm, hooks, kind="wall")
    def util_sink(b):
        f = Fr(b, -34.2, 22.55, z, "-Y")
        for sx in (-1, 1):
            for sy in (-1, 1):
                f.box((sx * 0.95 - 0.08, sy * 0.85 - 0.08, 0), (sx * 0.95 + 0.08, sy * 0.85 + 0.08, 2.6), "plastic_g")
        f.box((-1.0, -0.9, 1.0), (1.0, 0.9, 1.1), "plastic_g")
        f.basin((-1.15, -1.1, 2.5), (1.15, 1.1, 3.5), 0.15, 0.85, "porcelain", "porcelain", 0.04)
        f.rod((0, -0.95, 3.5), (0, -0.95, 4.4), 0.07, "chrome")
        f.rod((0, -0.95, 4.4), (0, -0.4, 4.3), 0.06, "chrome")
    one("Laundry_UtilitySink", rm, util_sink)
    rug(rm, "Laundry", -32.5, 16.2, -25.5, 20.2, "rug_grey", "rug_bord", 0.35)
    pedal_bin(rm, -24.0, 23.0, "-Y")


def build_halfbath():
    rm, z = "HalfBath", GZ
    pedestal_sink(rm, "HalfBath_Sink", -16.5, 13.4, "+Y")
    rug(rm, "HalfBath", -19.16, 15.81, -15.66, 20.81, "rug_cream", "rug_grey", 0.3)
    mirror(rm, "HalfBath", -16.5, 12.35, z + 6.7, "+Y", 2.2, 3.0, "brass")
    toilet(rm, "HalfBath_Toilet", -13.65, 17.0, "-X")
    towel_ring(rm, "HalfBath_TowelRing", -12.35, 20.0, z + 5.6, "-X")
    pedal_bin(rm, -14.0, 13.0, "+Y")
    plant(rm, "HalfBath_Plant", -20.8, 13.2, 0.7)


def build_pantry():
    rm, z = "Pantry", GZ
    def shelving(b, cx, cy, facing, w, d, seed):
        f = Fr(b, cx, cy, z, facing)
        h, n = 8.0, 5
        for sx in (-1, 1):
            f.box((sx * w / 2 - (0.15 if sx > 0 else 0), -d / 2, 0), (sx * w / 2 + (0.15 if sx < 0 else 0), d / 2, h),
                  "birch", 0.02)
        for i in range(n):
            zz = 0.3 + i * (h - 0.3) / (n - 0.2)
            f.box((-w / 2 + 0.15, -d / 2, zz), (w / 2 - 0.15, d / 2, zz + 0.12), "birch", 0.02)
        rnd = random.Random(seed)
        for i in range(n):
            zz = 0.3 + i * (h - 0.3) / (n - 0.2) + 0.12
            x = -w / 2 + 0.3
            while x < w / 2 - 0.8:
                k = rnd.random()
                if k < 0.45:      # cereal / food box
                    wd = rnd.uniform(0.45, 0.8)
                    f.box((x, -d / 2 + 0.2, zz), (x + wd, -d / 2 + 0.2 + rnd.uniform(0.35, 0.6), zz + rnd.uniform(0.8, 1.2)),
                          rnd.choice(["c_red", "c_yellow", "c_green", "c_blue", "cardboard"]), 0.02)
                    x += wd + 0.08
                elif k < 0.8:     # jar with lid
                    r = rnd.uniform(0.18, 0.26)
                    hh = rnd.uniform(0.5, 0.8)
                    f.lathe([(0, zz), (r, zz), (r, zz + hh), (0, zz + hh)], 8, "glass_dk", x + r, -d / 2 + 0.6)
                    f.lathe([(0, zz + hh), (r * 0.9, zz + hh), (r * 0.9, zz + hh + 0.1), (0, zz + hh + 0.1)], 8,
                            rnd.choice(["brass", "c_red", "paint_w"]), x + r, -d / 2 + 0.6)
                    x += 2 * r + 0.1
                else:             # can stack
                    for j in range(2):
                        f.lathe([(0, zz + j * 0.42), (0.17, zz + j * 0.42), (0.17, zz + j * 0.42 + 0.4),
                                 (0, zz + j * 0.42 + 0.4)], 8, rnd.choice(["c_red", "c_green", "steel"]), x + 0.17,
                                -d / 2 + 0.5)
                    x += 0.45
    one("Pantry_ShelvesLeft", rm, lambda b: shelving(b, -10.9, 16.4, "+X", 8.0, 1.5, 11))
    one("Pantry_ShelvesFront", rm, lambda b: shelving(b, -7.25, 13.1, "+Y", 5.6, 1.5, 12))
    def floor_items(b):
        b.box((-9.2, 19.6, z), (-8.0, 20.4, z + 1.5), "rug_coir", 0.05)      # potato basket
        b.box((-9.4, 18.2, z), (-8.4, 19.2, z + 0.9), "cardboard", 0.03)


def build_hall():
    rm, z = "Hall", GZ
    console(rm, "Hall_Console", -1.5, 22.95, "-Y", 4.0, 1.4, 3.0, "oak")
    art(rm, "Hall_Art1", -1.5, 23.65, z + 7.0, "-Y", 3.0, 2.2, ("rug_sage", "art_a"))
    art(rm, "Hall_Art2", 9.8, 12.35, z + 7.0, "+Y", 2.2, 3.0, ("rug_navy", "c_cream"))
    rug(rm, "Hall", 2.25, 14.5, 6.75, 21.5, "rug_red", "rug_bord_dk", 0.4)
    rm2 = "StairHall"
    console(rm2, "StairHall_Console", 39.5, 22.95, "-Y", 4.0, 1.4, 3.0, "walnut", lamp=True, bowl=False)
    rug(rm2, "StairHall", 20.75, 18.61, 40.75, 21.81, "rug_red", "rug_bord_dk", 0.35)
    art(rm2, "StairHall_Art", 39.5, 23.65, z + 7.2, "-Y", 3.6, 2.6, ("c_yellow", "rug_navy"))


def build_garage():
    rm, z = "Garage", GARZ
    def workbench(b):
        f = Fr(b, -58.0, 28.25, z, "-Y")
        f.box((-4.0, -1.2, 3.0), (4.0, 1.2, 3.25), "birch", 0.03)
        for sx in (-1, 1):
            for sy in (-1, 1):
                f.box((sx * 3.75 - 0.15, sy * 0.95 - 0.15, 0), (sx * 3.75 + 0.15, sy * 0.95 + 0.15, 3.0), "steel_dk")
        f.box((-3.8, -1.0, 0.6), (3.8, 1.0, 0.72), "birch")
        f.box((-3.6, -0.9, 0.72), (-2.0, 0.6, 1.6), "c_red", 0.04)          # tool chest
        f.box((1.0, -0.8, 0.72), (2.4, 0.5, 1.4), "cardboard", 0.03)
        f.box((2.9, 0.6, 3.25), (3.6, 1.1, 3.75), "blk_metal", 0.03)        # vise
        f.box((-1.0, -0.6, 3.25), (0.4, 0.2, 3.55), "c_yellow", 0.05)       # drill case
    one("Garage_Workbench", rm, workbench)
    def pegboard(b):
        b.box((-61.8, 29.25, z + 4.2), (-54.2, 29.45, z + 8.6), "peg", 0.02)
        b.box((-61.9, 29.25, z + 4.1), (-54.1, 29.4, z + 4.2), "wood_dk")
        rnd = random.Random(5)
        x = -61.3
        while x < -54.8:
            kind = rnd.random()
            if kind < 0.35:   # hammer
                b.box((x - 0.06, 29.05, z + 5.0), (x + 0.06, 29.25, z + 6.6), "walnut")
                b.box((x - 0.3, 29.05, z + 6.6), (x + 0.3, 29.25, z + 6.85), "blk_metal")
            elif kind < 0.7:  # wrench
                b.box((x - 0.05, 29.15, z + 5.2), (x + 0.05, 29.25, z + 6.9), "chrome")
                b.box((x - 0.18, 29.15, z + 6.9), (x + 0.18, 29.25, z + 7.2), "chrome")
            else:             # saw / screwdriver
                b.box((x - 0.06, 29.1, z + 5.6), (x + 0.06, 29.25, z + 6.3), "c_red")
                b.box((x - 0.02, 29.15, z + 6.3), (x + 0.02, 29.25, z + 7.2), "chrome")
            x += rnd.uniform(0.55, 0.85)
        b.box((-61.3, 29.1, z + 7.6), (-58.2, 29.25, z + 8.3), "steel_dk")   # shelf strip
        for xx in (-60.8, -59.9, -59.0):
            b.lathe([(0, z + 7.6), (0.2, z + 7.6), (0.2, z + 8.0), (0, z + 8.0)], 6, "c_yellow", T(xx, 28.95, 0))
    one("Garage_Pegboard", rm, pegboard, kind="wall")

    def shelving(b, cx, cy, facing, w, d, seed):
        f = Fr(b, cx, cy, z, facing)
        h = 7.5
        for sx in (-1, 1):
            for sy in (-1, 1):
                f.box((sx * w / 2 - (0.12 if sx > 0 else 0), sy * d / 2 - (0.12 if sy > 0 else 0), 0),
                      (sx * w / 2 + (0.12 if sx < 0 else 0), sy * d / 2 + (0.12 if sy < 0 else 0), h), "steel_dk")
        rnd = random.Random(seed)
        for i in range(4):
            zz = 0.4 + i * 2.2
            f.box((-w / 2, -d / 2, zz), (w / 2, d / 2, zz + 0.1), "steel")
            x = -w / 2 + 0.2
            while x < w / 2 - 1.0 and zz < 7:
                wd = rnd.uniform(0.9, 1.6)
                hh = rnd.uniform(0.7, 1.5)
                if x + wd > w / 2 - 0.15:
                    break
                c = "cardboard" if rnd.random() < 0.65 else rnd.choice(["tub_blue", "c_red", "plastic_g"])
                f.box((x, -d / 2 + 0.15, zz + 0.1), (x + wd, d / 2 - 0.15, zz + 0.1 + min(hh, 1.95)), c, 0.03)
                x += wd + rnd.uniform(0.1, 0.4)
    one("Garage_ShelvingBack", rm, lambda b: shelving(b, -48.0, 28.45, "-Y", 6.0, 2.0, 21))
    one("Garage_ShelvingSide", rm, lambda b: shelving(b, -37.55, 25.5, "-X", 6.0, 2.0, 22))
    def tubs(b):
        for (y, k) in ((3.1, 0), (6.6, 1)):
            f = Fr(b, -37.65, y, z, "-X")
            for lvl in range(2 if k == 0 else 1):
                zz = lvl * 1.95
                f.prism(rrect(-1.6, -1.05, 1.6, 1.05, 0.25, 2), zz, zz + 1.7, "tub_blue" if lvl == 0 else "plastic_g",
                        0.03)
                f.prism(rrect(-1.65, -1.1, 1.65, 1.1, 0.27, 2), zz + 1.7, zz + 1.92, "c_yellow" if k else "plastic_g",
                        0.03)
    one("Garage_StorageTubs", rm, tubs)
    def misc(b):   # broom + bucket by the workbench, ladder against the back wall
        b.lathe([(0, z), (0.55, z), (0.7, z + 1.3), (0, z + 1.3)], 12, "c_yellow", T(-63.5, 28.6, 0))
        b.box((-66.0, 29.2, z), (-64.9, 29.45, z + 9.0), "steel")
        b.box((-68.0, 29.2, z), (-66.9, 29.45, z + 9.0), "steel")
        for i in range(8):
            b.box((-66.9, 29.25, z + 0.8 + i * 1.05), (-66.0, 29.4, z + 0.9 + i * 1.05), "steel")
    one("Garage_Misc", rm, misc)


def build_bedroom2():
    rm, z = "Bedroom2", UZ
    bed(rm, "Bedroom2", -29.8, 7.7, "-Y", 5.6, 7.9, "birch", "fab_grey", "blanket_2", 2)
    nightstand(rm, "Bedroom2_Nightstand1", -33.75, 10.85, "-Y")
    nightstand(rm, "Bedroom2_Nightstand2", -25.85, 10.85, "-Y")
    dresser(rm, "Bedroom2_Dresser", -5.15, 8.4, "-X", 5.0, 1.6, 3.6, "birch", "paint_w")
    one("Bedroom2_Desk", rm, lambda b: kid_desk(b, -5.4, -5.5, z, "-X", 4.0, 2.1))
    simple_chair(rm, "Bedroom2_DeskChair", -7.6, -5.5, "+X")
    rug(rm, "Bedroom2", -31.36, -1.0, -17.36, 9.0, "rug_sky", "rug_bord", 0.5)
    pedal_bin(rm, -5.2, -8.8, "+Y")
    art(rm, "Bedroom2_Art", -29.8, 11.65, z + 6.6, "-Y", 4.0, 2.2, ("blanket_2", "c_yellow"))
    plant(rm, "Bedroom2_Plant", -14.6, 10.9, 0.85)
    bookshelf(rm, "Bedroom2_Bookshelf", -34.75, -7.4, "+X", 4.0, 1.4, 6.0, 4, "paint_w", seed=8)
    beanbag(rm, "Bedroom2_BeanBag", -33.0, -1.2, "c_yellow")


def kid_desk(b, cx, cy, z, facing, w, d):
    f = Fr(b, cx, cy, z, facing)
    hy = d / 2
    f.box((-w / 2, -hy, 3.2), (w / 2, hy, 3.35), "paint_w", 0.03)
    for sx in (-1, 1):
        f.box((sx * w / 2 - (0.15 if sx > 0 else 0), -hy + 0.05, 0), (sx * w / 2 + (0.15 if sx < 0 else 0), hy - 0.05,
                                                                       3.2), "paint_w", 0.02)
    f.box((-w / 2 + 0.15, -hy + 0.05, 2.6), (w / 2 - 0.15, -hy + 0.15, 3.2), "paint_w")
    # hutch shelf on the back edge
    f.box((-w / 2, -hy, 3.35), (-w / 2 + 0.12, -hy + 0.7, 5.2), "paint_w")
    f.box((w / 2 - 0.12, -hy, 3.35), (w / 2, -hy + 0.7, 5.2), "paint_w")
    f.box((-w / 2, -hy, 5.2), (w / 2, -hy + 0.7, 5.32), "paint_w", 0.02)
    rnd = random.Random(int(abs(cx) * 10))
    books_row(f, rnd, -w / 2 + 0.2, 0.3, -hy + 0.05, -hy + 0.6, 3.35, 1.4)
    f.box((0.7, -0.2, 3.35), (1.6, 0.5, 3.4), "c_cream")                   # notebook
    table_lamp(b, f, 1.3, -hy + 0.4, 3.35, "c_yellow", "paint_w", 0.7)


def build_bedroom3():
    rm, z = "Bedroom3", UZ
    bed(rm, "Bedroom3", 20.0, 7.7, "-Y", 5.6, 7.9, "walnut", "fab_linen", "blanket_3", 2)
    nightstand(rm, "Bedroom3_Nightstand1", 16.25, 10.85, "-Y", col="walnut")
    nightstand(rm, "Bedroom3_Nightstand2", 23.75, 10.85, "-Y", col="walnut")
    dresser(rm, "Bedroom3_Dresser", 13.15, 8.4, "+X", 5.0, 1.6, 3.6, "walnut", "birch")
    one("Bedroom3_Desk", rm, lambda b: kid_desk(b, 42.4, -6.5, z, "-X", 4.0, 2.1))
    simple_chair(rm, "Bedroom3_DeskChair", 40.2, -6.5, "+X", "walnut", "fab_terra")
    rug(rm, "Bedroom3", 15.0, -2.2, 29.0, 7.8, "rug_lav", "rug_bord", 0.5)
    pedal_bin(rm, 42.8, -3.3, "-X")
    art(rm, "Bedroom3_Art", 20.0, 11.65, z + 6.6, "-Y", 4.0, 2.2, ("blanket_3", "rug_navy"))
    plant(rm, "Bedroom3_Plant", 13.2, -8.6, 0.85, tall=True)
    bookshelf(rm, "Bedroom3_Bookshelf", 43.0, 8.55, "-X", 4.0, 0.9, 6.0, 4, "walnut", seed=9)
    beanbag(rm, "Bedroom3_BeanBag", 28.5, 9.5, "fab_terra")


def build_bath2():
    rm, z = "Bath2", UZ
    bathtub(rm, "Bath2_Tub", 10.325, -6.85, "-X", 5.2, 2.65, 2.0)
    def shower(b):
        # wall riser + head on the +X wall, curtain rod (L) from the front wall, curtain bunched at the wall end
        b.box((11.45, -6.95, z + 2.6), (11.65, -6.75, z + 3.0), "chrome")
        b.rod((11.55, -6.85, z + 3.0), (11.55, -6.85, z + 7.3), 0.06, "chrome")
        b.rod((11.55, -6.85, z + 7.3), (11.0, -6.85, z + 7.0), 0.06, "chrome")
        b.lathe([(0, -0.2), (0.32, -0.2), (0.2, 0.05), (0, 0.05)], 10, "chrome", T(11.0, -6.85, z + 7.0))
        b.rod((9.1, -9.45, z + 7.8), (9.1, -4.15, z + 7.8), 0.05, "chrome")
        b.rod((9.1, -4.15, z + 7.8), (11.65, -4.15, z + 7.8), 0.05, "chrome")
        for y in (-9.4, -4.2):
            pass
        b.box((11.55, -4.25, z + 7.65), (11.65, -4.05, z + 7.95), "chrome")
        b.box((9.05, -9.45, z + 7.65), (9.15, -9.35, z + 7.95), "chrome")
    one("Bath2_Shower", rm, shower, kind="wall")
    def curtain(b):
        for k in range(5):
            y = -5.75 + k * 0.32
            b.box((9.0 + (k % 2) * 0.12, y, z + 2.3), (9.14 + (k % 2) * 0.12, y + 0.34, z + 7.75), "rug_sky")
    one("Bath2_ShowerCurtain", rm, curtain)
    vanity(rm, "Bath2_Vanity", -2.55, 8.6, "+X", 6.0, 2.2, 3.2, "cab_sage")
    mirror(rm, "Bath2", -3.65, 8.6, z + 5.9, "+X", 5.4, 3.2, "paint_w")
    toilet(rm, "Bath2_Toilet", -2.35, -6.7, "+X")
    rug(rm, "Bath2", 3.55, -7.5, 8.55, -3.5, "rug_sky", "rug_bord", 0.3)
    pedal_bin(rm, -3.0, -8.6, "+X")
    towel_ring(rm, "Bath2_TowelRing", 11.65, 10.6, z + 5.6, "-X")
    linen_cabinet(rm, "Bath2_LinenCabinet", 10.85, 7.0, "-X")


def build_upperhall():
    rm, z = "UpperHall", UZ
    rug(rm, "UpperHall", -29.0, 16.0, 7.0, 20.0, "rug_sage", "rug_bord", 0.45)
    console(rm, "UpperHall_SideTable", 39.0, 23.0, "-Y", 4.0, 1.3, 3.0, "oak", lamp=True, bowl=True)
    art(rm, "UpperHall_Art1", 39.0, 23.65, z + 6.8, "-Y", 3.0, 2.2, ("rug_rust", "c_cream"))
    art(rm, "UpperHall_Art2", -10.0, 12.35, z + 6.5, "+Y", 3.6, 2.4, ("art_b", "c_yellow"))
    art(rm, "UpperHall_Art3", -33.0, 23.65, z + 6.5, "-Y", 2.0, 2.6, ("rug_lav", "rug_sage"))
    plant(rm, "UpperHall_Plant", 35.6, 22.85, 0.9, tall=False)


def build_masterbath():
    rm, z = "MasterBath", UZ
    def stall(b):
        b.basin((-35.45, 40.6, z), (-30.6, 45.45, z + 0.35), 0.2, 0.2, "porcelain", "porcelain", 0.03)
        b.box((-35.45, 45.25, z + 0.35), (-35.25, 45.45, z + 7.4), "chrome")                       # corner post
        b.box((-30.75, 40.6, z + 0.35), (-30.6, 40.75, z + 7.4), "chrome")
        b.box((-35.45, 40.6, z + 0.35), (-35.3, 40.75, z + 7.4), "chrome")
        b.box((-30.75, 45.3, z + 0.35), (-30.6, 45.45, z + 7.4), "chrome")
        b.box((-35.45, 40.6, z + 7.4), (-30.6, 40.75, z + 7.55), "chrome")
        b.box((-30.75, 40.6, z + 7.4), (-30.6, 45.45, z + 7.55), "chrome")
        b.rod((-33.0, 45.35, z + 4.0), (-33.0, 45.35, z + 7.0), 0.06, "chrome")
        b.rod((-33.0, 45.35, z + 7.0), (-33.0, 44.7, z + 6.8), 0.06, "chrome")
        b.lathe([(0, -0.15), (0.4, -0.15), (0.4, 0.0), (0, 0.0)], 12, "chrome", T(-33.0, 44.7, z + 6.8))
        b.box((-33.25, 45.3, z + 3.6), (-32.75, 45.45, z + 4.1), "chrome")
        b.box((-35.45, 43.0, z + 3.5), (-35.0, 44.4, z + 3.6), "chrome")                          # niche shelf
        b.box((-35.35, 43.2, z + 3.6), (-35.05, 43.5, z + 4.3), "c_blue", 0.05)
    one("MasterBath_ShowerStall", rm, stall)
    def glass(b):
        b.box((-35.3, 40.62, z + 0.35), (-30.75, 40.72, z + 7.4), "shower_gl")
        b.box((-30.73, 40.75, z + 0.35), (-30.63, 45.3, z + 7.4), "shower_gl")
        b.box((-31.6, 40.5, z + 3.2), (-31.5, 40.62, z + 4.8), "chrome")
    one("MasterBath_ShowerGlass", rm, glass)
    bathtub(rm, "MasterBath_Tub", -17.3, 43.6, "-Y", 5.4, 3.0, 2.0, freestanding=True)
    vanity(rm, "MasterBath_Vanity", -17.5, 25.45, "+Y", 6.0, 2.2, 3.2, "walnut")
    mirror(rm, "MasterBath", -17.5, 24.35, z + 5.9, "+Y", 5.4, 3.2, "brass")
    toilet(rm, "MasterBath_Toilet", -34.15, 26.5, "+X")
    rug(rm, "MasterBath", -24.5, 27.03, -16.5, 32.03, "rug_cream", "rug_grey", 0.3)
    pedal_bin(rm, -34.8, 28.9, "+X")
    towel_ring(rm, "MasterBath_TowelRing", -14.35, 40.0, z + 5.6, "-X")
    plant(rm, "MasterBath_Plant", -29.2, 39.3, 0.9, tall=True)
    def towel_stool(b):
        f = Fr(b, -22.2, 43.6, z)
        f.lathe([(0, 0), (0.6, 0), (0.6, 1.4), (0, 1.4)], 12, "walnut")
        f.box((-0.45, -0.35, 1.4), (0.45, 0.35, 1.62), "bed_w", 0.06)
        f.box((-0.4, -0.3, 1.62), (0.4, 0.3, 1.82), "rug_sky", 0.06)
    one("MasterBath_TowelStool", rm, towel_stool)


def build_closet():
    rm, z = "Closet", UZ
    def unit(b, cx, cy, facing, w, seed):
        f = Fr(b, cx, cy, z, facing)
        d = 1.9
        hy = d / 2
        for sx in (-1, 1):
            f.box((sx * w / 2 - (0.12 if sx > 0 else 0), -hy, 0), (sx * w / 2 + (0.12 if sx < 0 else 0), hy, 8.6), "paint_w",
                  0.02)
        f.box((-w / 2, -hy, 0), (w / 2, hy, 0.3), "paint_w")
        for zz in (6.6, 8.5):
            f.box((-w / 2 + 0.12, -hy, zz), (w / 2 - 0.12, hy, zz + 0.12), "paint_w", 0.02)
        f.box((-w / 2 + 0.12, -hy, 3.1), (w / 2 - 0.12, hy, 3.22), "paint_w", 0.02)
        f.rod((-w / 2 + 0.12, 0, 6.25), (w / 2 - 0.12, 0, 6.25), 0.06, "chrome")
        f.rod((-w / 2 + 0.12, 0, 2.85), (w / 2 - 0.12, 0, 2.85), 0.06, "chrome")
        rnd = random.Random(seed)
        cols = ["c_blue", "bed_w", "fab_grey", "c_red", "fab_green", "rug_navy", "fab_linen", "blanket_3", "black"]
        BAS = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # (u, v, w) -> (y, z, x)
        for (zr, low) in ((6.25, 3.35), (2.85, 0.4)):
            x = -w / 2 + 0.3
            while x < w / 2 - 0.35:
                t = rnd.uniform(0.16, 0.26)
                zt = zr - 0.2
                zb = zt - rnd.uniform(0.55, 1.0) * (zt - low)
                sh = [(-0.72, zb), (0.72, zb), (0.72, zt - 0.4), (0.42, zt), (-0.42, zt), (-0.72, zt - 0.4)]
                b.prism(sh, f.M @ T(x, 0, 0) @ BAS, 0, t, rnd.choice(cols), 0.02)
                f.rod((x + t / 2, 0, zt - 0.02), (x + t / 2, 0, zr + 0.08), 0.022, "chrome", 4)
                x += t + 0.05
        for zz in (6.72, 8.62):     # folded stacks on the shelves
            x = -w / 2 + 0.3
            while x < w / 2 - 1.2:
                hh = rnd.uniform(0.4, 0.75) if zz < 8 else rnd.uniform(0.4, 0.6)
                f.box((x, -0.6, zz), (x + 0.9, 0.6, zz + hh), rnd.choice(cols), 0.06)
                x += 1.05
    one("Closet_RailUnitL1", rm, lambda b: unit(b, -12.7, 29.2, "+X", 3.4, 31))
    one("Closet_RailUnitL2", rm, lambda b: unit(b, -12.7, 41.45, "+X", 4.7, 32))
    one("Closet_RailUnitR1", rm, lambda b: unit(b, -3.3, 29.2, "-X", 3.4, 33))
    one("Closet_RailUnitR2", rm, lambda b: unit(b, -3.3, 41.45, "-X", 4.7, 34))
    def shoes(b):
        f = Fr(b, -8.0, 44.85, z, "-Y")
        w, d = 6.0, 1.2
        for sx in (-1, 1):
            f.box((sx * w / 2 - (0.12 if sx > 0 else 0), -d / 2, 0), (sx * w / 2 + (0.12 if sx < 0 else 0), d / 2, 2.2),
                  "oak", 0.02)
        rnd = random.Random(41)
        for zz in (0.0, 1.05, 2.1):
            f.box((-w / 2 + 0.12, -d / 2, zz), (w / 2 - 0.12, d / 2, zz + 0.1), "oak", 0.02)
            if zz > 2:
                continue
            x = -w / 2 + 0.3
            while x < w / 2 - 0.7:
                c = rnd.choice(["black", "leather", "bed_w", "c_red", "rug_navy"])
                for k in (0, 0.27):
                    f.box((x + k, -0.45, zz + 0.1), (x + k + 0.22, 0.45, zz + 0.32), c, 0.04)
                    f.box((x + k, -0.45, zz + 0.32), (x + k + 0.22, -0.15, zz + 0.55), c, 0.04)
                x += 0.72
    one("Closet_ShoeRack", rm, shoes)
    def ottoman(b):
        f = Fr(b, -8.0, 35.0, z)
        f.prism(rrect(-1.2, -1.2, 1.2, 1.2, 0.4, 3), 0.0, 0.25, "wood_dk")
        f.prism(rrect(-1.25, -1.25, 1.25, 1.25, 0.45, 3), 0.25, 1.8, "fab_grey", 0.1)


def build_master():
    rm, z = "Master", UZ
    bed(rm, "Master", 32.0, 28.6, "+Y", 7.6, 8.5, "walnut", "fab_linen", "blanket_m", 4, head_h=5.0)
    nightstand(rm, "Master_Nightstand1", 26.95, 25.15, "+Y", 1.9, 1.6, 2.4, "walnut", "walnut")
    nightstand(rm, "Master_Nightstand2", 37.05, 25.15, "+Y", 1.9, 1.6, 2.4, "walnut", "walnut")
    dresser(rm, "Master_Dresser", 6.0, 25.15, "+Y", 6.0, 1.6, 3.6, "walnut", "walnut", rows=3, cols=3)
    mirror(rm, "MasterDresser", 6.0, 24.35, z + 6.4, "+Y", 3.6, 2.6, "brass", glass_name="Master_DresserMirrorGlass")
    # master armchair: seat + back cushions
    sofa(rm, "Master_Armchair", 41.75, 43.0, "-X", ["CA_Steam_MasterChairSeat"], ["CA_Steam_MasterChairBack"],
         seat_w=2.6, depth=3.4, arm=0.6, frame="fab_green", cush="fab_green")
    side_table(rm, "Master_ReadingTable", 42.6, 40.2 - 0.6, 1.3, 1.3, 2.1, lamp=False)
    rug(rm, "Master", 23.0, 27.0, 41.0, 39.0, "rug_cream", "rug_bord_dk", 0.45)
    tv_console(rm, "Master_TVConsole", 13.8, 25.15, "+Y", 5.6, 1.6, 2.0, "walnut")
    tv(rm, "Master_TV", 13.8, 25.0, z + 2.0, "+Y", 5.0)
    sofa(rm, "Master_Loveseat", 13.8, 33.5, "-Y", ["CA_Steam_MasterLoveseatSeat1", "CA_Steam_MasterLoveseatSeat2"],
         ["CA_Steam_MasterLoveseatBack1", "CA_Steam_MasterLoveseatBack2"], seat_w=2.9, depth=3.5, arm=0.85,
         frame="fab_blue", cush="fab_blue_c", throw="fab_mustard")
    plant(rm, "Master_Plant", -0.6, 44.6, 0.95, tall=True)
    art(rm, "Master_Art", 32.0, 24.35, z + 7.4, "+Y", 6.0, 2.4, ("rug_sage", "fab_linen"))
    def bench_end(b):
        pass
    bench(rm, "Master_WindowBench", 6.0, 44.75, "-Y", 6.0, 1.4, "walnut", "fab_linen")


# ---------------------------------------------------------------- checks
def bounds(ob):
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    mn = Vector([min(v[k] for v in vs) for k in range(3)])
    mx = Vector([max(v[k] for v in vs) for k in range(3)])
    return mn, mx


def overlap2(a0, a1, b0, b1, eps=1e-4):
    return a0[0] < b1[0] - eps and b0[0] < a1[0] - eps and a0[1] < b1[1] - eps and b0[1] < a1[1] - eps


def floor_of(room):
    return ROOMS[room][4]


def door_zone(door, room):
    rooms, ax, c, m, w = door
    x0, x1, y0, y1 = interior(room, 0.0)
    hw = w / 2 + 1.0
    if ax == "x":
        if abs(c - x0) < 1.0:
            return (x0, m - hw), (x0 + 3.0, m + hw)
        return (x1 - 3.0, m - hw), (x1, m + hw)
    if abs(c - y0) < 1.0:
        return (m - hw, y0), (m + hw, y0 + 3.0)
    return (m - hw, y1 - 3.0), (m + hw, y1)


def window_zone(win):
    room, ax, c, m, hw = win
    x0, x1, y0, y1 = interior(room, 0.0)
    if ax == "x":
        if abs(c - x0) < 1.0:
            return (x0, m - hw), (x0 + 1.5, m + hw)
        return (x1 - 1.5, m - hw), (x1, m + hw)
    if abs(c - y0) < 1.0:
        return (m - hw, y0), (m + hw, y0 + 1.5)
    return (m - hw, y1 - 1.5), (m + hw, y1)


REQUIRED = {
    "Office": ["CA_Steam_OfficeChairSeat", "CA_Vacuum_OfficeRug", "Bin_Office"],
    "Foyer": ["CA_Vacuum_FoyerRug"],
    "Living": [f"CA_Steam_LivingSofaSeat{i}" for i in (1, 2, 3)] + [f"CA_Steam_LivingSofaBack{i}" for i in (1, 2, 3)]
    + ["CA_Steam_ArmchairSeat1", "CA_Steam_ArmchairSeat2", "CA_Steam_ArmchairBack1", "CA_Steam_ArmchairBack2",
       "CA_Vacuum_LivingRug"],
    "Family": [f"CA_Steam_FamilySofaSeat{i}" for i in (1, 2, 3)] + [f"CA_Steam_FamilySofaBack{i}" for i in (1, 2, 3)]
    + ["CA_Vacuum_FamilyRug"],
    "Kitchen": ["CA_Vacuum_KitchenRug", "Bin_Kitchen", "Bin_Kitchen_Lid"],
    "Dining": [f"CA_Steam_DiningSeat{i}" for i in range(1, 7)],
    "Laundry": ["CA_Vacuum_LaundryRug", "Bin_Laundry"],
    "HalfBath": ["Glass_HalfBathMirror", "Bin_HalfBath"],
    "Hall": ["CA_Vacuum_HallRug"],
    "Bedroom2": ["CA_Steam_Bedroom2Blanket", "CA_Steam_Bedroom2Pillow1", "CA_Steam_Bedroom2Pillow2",
                 "CA_Vacuum_Bedroom2Rug", "Bin_Bedroom2"],
    "Bedroom3": ["CA_Steam_Bedroom3Blanket", "CA_Steam_Bedroom3Pillow1", "CA_Steam_Bedroom3Pillow2",
                 "CA_Vacuum_Bedroom3Rug", "Bin_Bedroom3"],
    "Bath2": ["Glass_Bath2Mirror", "CA_Vacuum_Bath2Rug", "Bin_Bath2"],
    "Master": ["CA_Steam_MasterBlanket", "CA_Steam_MasterPillow1", "CA_Steam_MasterPillow2",
               "CA_Steam_MasterChairSeat", "CA_Vacuum_MasterRug"],
    "MasterBath": ["Glass_MasterBathMirror", "CA_Vacuum_MasterBathRug", "Bin_MasterBath"],
    "UpperHall": ["CA_Vacuum_UpperHallRug"],
}


def path_check(info):
    """Per room (open plan merged): door points must be connected by a path ~6 wide (clearance 2.75)."""
    res = 0.5
    rad = 2.75
    groups = [[r] for r in ROOMS if r not in OPEN_PLAN] + [list(OPEN_PLAN)]
    out = {}
    for g in groups:
        boxes = [interior(r, 0.0) for r in g] if len(g) == 1 else [(-35.45, 43.45, 24.35, 45.45)]
        X0 = min(b[0] for b in boxes) - 4
        X1 = max(b[1] for b in boxes) + 4
        Y0 = min(b[2] for b in boxes) - 4
        Y1 = max(b[3] for b in boxes) + 4
        xs = np.arange(X0 + res / 2, X1, res)
        ys = np.arange(Y0 + res / 2, Y1, res)
        gx, gy = np.meshgrid(xs, ys, indexing="ij")
        inside = np.zeros(gx.shape, bool)
        for (a, b2, c, d) in boxes:
            inside |= (gx >= a) & (gx <= b2) & (gy >= c) & (gy <= d)
        doors = [dd for dd in DOORS if any(r in dd[0] for r in g)]
        pts = []
        for dd in doors:
            rooms, ax, c, m, w = dd
            # doorway opening (through the wall) is free space
            if ax == "x":
                inside |= (np.abs(gx - c) <= 3.0) & (np.abs(gy - m) <= w / 2)
                side = 1 if any(interior(r, 0)[0] >= c - 1 for r in g if r in rooms) else -1
                pts.append((c + side * 1.0, m))
            else:
                inside |= (np.abs(gy - c) <= 3.0) & (np.abs(gx - m) <= w / 2)
                side = 1 if any(interior(r, 0)[2] >= c - 1 for r in g if r in rooms) else -1
                pts.append((m, c + side * 1.0))
            # beyond the doorway: open space so the jambs are the only pinch
            if ax == "x":
                inside |= (np.abs(gx - (c - side * 4.5)) <= 1.5) & (np.abs(gy - m) <= w / 2 + 3)
            else:
                inside |= (np.abs(gy - (c - side * 4.5)) <= 1.5) & (np.abs(gx - m) <= w / 2 + 3)
        blocked = ~inside
        for o in info:
            if o["room"] not in g or o["kind"] in ("rug", "wall", "ceiling", "cushion"):
                continue
            if o["min"][2] > floor_of(o["room"]) + 4.5:
                continue
            a, b2 = o["min"], o["max"]
            blocked |= (gx >= a[0]) & (gx <= b2[0]) & (gy >= a[1]) & (gy <= b2[1])
        bpts = np.stack([gx[blocked], gy[blocked]], 1)
        fpts = np.stack([gx.ravel(), gy.ravel()], 1)
        clear = np.full(fpts.shape[0], 99.0)
        for k in range(0, bpts.shape[0], 4000):
            d = np.sqrt(((fpts[:, None, :] - bpts[None, k:k + 4000, :]) ** 2).sum(-1)).min(1)
            clear = np.minimum(clear, d)
        ok = (clear >= rad).reshape(gx.shape)
        # flood from the first door point
        def cell(p):
            i = int((p[0] - X0) / res)
            j = int((p[1] - Y0) / res)
            best = None
            for di in range(-6, 7):
                for dj in range(-6, 7):
                    ii, jj = i + di, j + dj
                    if 0 <= ii < ok.shape[0] and 0 <= jj < ok.shape[1] and ok[ii, jj]:
                        dd2 = di * di + dj * dj
                        if best is None or dd2 < best[0]:
                            best = (dd2, ii, jj)
            return None if best is None else (best[1], best[2])
        cells = [cell(p) for p in pts]
        reach = np.zeros_like(ok)
        start = next((c for c in cells if c), None)
        if start:
            stack = [start]
            reach[start] = True
            while stack:
                i, j = stack.pop()
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ii, jj = i + di, j + dj
                    if 0 <= ii < ok.shape[0] and 0 <= jj < ok.shape[1] and ok[ii, jj] and not reach[ii, jj]:
                        reach[ii, jj] = True
                        stack.append((ii, jj))
        status = []
        for dd, p, c in zip(doors, pts, cells):
            status.append({"door": "/".join(dd[0]), "at": [round(p[0], 1), round(p[1], 1)],
                           "ok": bool(c is not None and reach[c])})
        out["+".join(g)] = status
    return out


def run_checks(info):
    issues = []
    names = [o["name"] for o in info]
    if len(names) != len(set(names)) or any("." in n for n in names):
        issues.append("duplicate or auto-renamed names")
    byname = {o["name"]: o for o in info}
    for room, req in REQUIRED.items():
        for n in req:
            if n not in byname:
                issues.append(f"missing {n}")
            elif byname[n]["room"] != room:
                issues.append(f"{n} in {byname[n]['room']} (expected {room})")
    for o in info:
        if o["tris"] >= 10000:
            issues.append(f"{o['name']} has {o['tris']} tris")
        rm = o["room"]
        z = floor_of(rm)
        if rm in OPEN_PLAN:
            ib = (-35.45, 43.45, 24.35, 45.45)
        else:
            x0, x1, y0, y1 = interior(rm, 0.0)
            ib = (x0, x1, y0, y1)
        a, b = o["min"], o["max"]
        t = 0.051
        if a[0] < ib[0] - t or b[0] > ib[1] + t or a[1] < ib[2] - t or b[1] > ib[3] + t:
            issues.append(f"{o['name']} outside {rm} interior {ib}: {a} {b}")
        if a[2] < z - 0.01 or b[2] > CEIL[z] + 0.01:
            issues.append(f"{o['name']} z {a[2]:.2f}..{b[2]:.2f} outside floor {z}..ceiling {CEIL[z]}")
        if overlap2(a, b, (STAIR[0], STAIR[2]), (STAIR[1], STAIR[3])) and rm != "Garage":
            issues.append(f"{o['name']} inside stair footprint")
        # windows: nothing taller than the sill within 1.5 of a window's inside face
        if not o.get("allow_window") and z in SILL:
            for w in WINDOWS:
                if w[0] != rm and not (rm in OPEN_PLAN and w[0] in OPEN_PLAN):
                    continue
                lo, hi = window_zone(w)
                if overlap2(a, b, lo, hi) and b[2] > SILL[z] + 0.01 and o["kind"] != "rug":
                    issues.append(f"{o['name']} blocks window {w[:2]} centre {w[3]} (top {b[2]:.2f})")
        # doorways
        if o["kind"] not in ("rug", "ceiling") and not (o["kind"] == "wall" and a[2] > z + 9):
            for d in DOORS:
                rooms_ = d[0]
                if rm not in rooms_ and not (rm in OPEN_PLAN and any(r in OPEN_PLAN for r in rooms_)):
                    continue
                for r in rooms_:
                    if r != rm and not (rm in OPEN_PLAN and r in OPEN_PLAN):
                        continue
                    lo, hi = door_zone(d, r)
                    if overlap2(a, b, lo, hi):
                        issues.append(f"{o['name']} in doorway zone {'/'.join(rooms_)} @ {d[3]}")
    rugs = [o for o in info if o["kind"] == "rug"]
    for r in rugs:
        ra, rb = r["min"], r["max"]
        if abs(ra[2] - floor_of(r["room"])) > 1e-3 or abs(rb[2] - ra[2] - 0.15) > 1e-3:
            issues.append(f"{r['name']} not a 0.15 box on the floor")
        x0, x1, y0, y1 = interior(r["room"], 0.0)
        if ra[0] < x0 + 1 or rb[0] > x1 - 1 or ra[1] < y0 + 1 or rb[1] > y1 - 1:
            issues.append(f"{r['name']} closer than 1 stud to a wall")
        for o in info:
            if o is r or abs(floor_of(o["room"]) - floor_of(r["room"])) > 0.1:
                continue
            if o["kind"] == "ceiling":
                continue
            # big area rugs may go under sofas, beds, chairs and tables (covered cells get no dust);
            # only storage pieces and fixtures must stay off them
            if any(t in o["name"] for t in RUG_BLOCKERS) and overlap2(o["min"], o["max"], ra, rb):
                issues.append(f"{o['name']} stands on {r['name']}")
    return issues


# ---------------------------------------------------------------- main
def main():
    global PALMAT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PALMAT = make_palette()
    for fn in (build_office, build_foyer, build_living, build_kitchen, build_dining, build_family, build_laundry,
               build_halfbath, build_pantry, build_hall, build_garage, build_bedroom2, build_bedroom3, build_bath2,
               build_upperhall, build_masterbath, build_closet, build_master):
        fn()
    bpy.context.view_layer.update()

    info = []
    total = 0
    data = {"_palette": {k: {"hex": "#" + v[0], "material": v[1]} for k, v in PAL.items()}}
    for o in OBJS:
        ob = o["ob"]
        mn, mx = bounds(ob)
        tris = len(ob.data.polygons)
        total += tris
        ent = {"room": o["room"], "tris": tris, "min": [round(c, 3) for c in mn], "max": [round(c, 3) for c in mx],
               "origin": [round(c, 3) for c in ob.location], "material": o["hint"], "main_role": o["role"]}
        for k in ("hinge_point", "hinge_axis", "open_note"):
            if k in o:
                ent[k] = o[k]
        data[ob.name] = ent
        info.append(dict(name=ob.name, room=o["room"], kind=o.get("kind", "furniture"), tris=tris,
                         min=list(mn), max=list(mx), allow_window=o.get("allow_window", False)))
    issues = run_checks(info)
    paths = path_check(info)
    print("=" * 70)
    print(f"OBJECTS {len(OBJS)}  TOTAL tris {total}  max {max(i['tris'] for i in info)}")
    for i in issues:
        print("ISSUE", i)
    print(f"{len(issues)} issues")
    for g, st in paths.items():
        bad = [s for s in st if not s["ok"]]
        print("PATH", g, "OK" if not bad else f"BLOCKED {bad}")
    data["_checks"] = {"issues": issues, "paths": paths, "total_tris": total, "objects": len(OBJS)}
    data["_notes"] = {
        "units": "1 unit = 1 stud, Z up (Blender), front of house -Y, world coordinates (not recentred)",
        "assumed_doors": [{"rooms": d[0], "wall": f"{d[1]}={d[2]}", "centre": d[3], "width": d[4]} for d in DOORS],
        "assumed_windows": [{"room": w[0], "wall": f"{w[1]}={w[2]}", "centre": w[3]} for w in WINDOWS],
        "bins": "Bin_<Room> origin = bottom centre; Bin_<Room>_Lid origin = rear hinge, rotate about hinge_axis",
    }
    with open(os.path.join(OUT, "HouseFurniture_parts.json"), "w") as fh:
        json.dump(data, fh, indent=1)
    bpy.context.preferences.filepaths.save_version = 0   # no .blend1 backups
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "HouseFurniture.blend"))
    bpy.ops.object.select_all(action="DESELECT")
    for o in OBJS:
        o["ob"].select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "HouseFurniture.glb"), export_format="GLB",
                              use_selection=True, export_apply=True, export_yup=True, export_image_format="AUTO")


if __name__ == "__main__":
    main()
