"""Review renders for HouseFurniture (palette textures, Workbench).
Run: "D:/blender.exe" --background --factory-startup --python HouseFurniture_render.py [-- tag ...]
Opens HouseFurniture.blend, adds render-only context (room floors, room outlines, simple walls with
the assumed door gaps, an avatar-sized block) and writes renders/furniture_*.png. Nothing is saved.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

OUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OUT)
sys.dont_write_bytecode = True
import HouseFurniture as HF  # noqa: E402  (constants only; main() is guarded)

REN = os.path.join(OUT, "renders")
os.makedirs(REN, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "HouseFurniture.blend"))
scene = bpy.context.scene
FURN = [o for o in scene.objects if o.type == "MESH"]
want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def mat(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    return m


def box(name, lo, hi, m, coll):
    bpy.ops.mesh.primitive_cube_add(size=1, location=[(lo[k] + hi[k]) / 2 for k in range(3)])
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = [max(hi[k] - lo[k], 1e-3) for k in range(3)]
    ob.data.materials.append(m)
    for c in ob.users_collection:
        c.objects.unlink(ob)
    coll.objects.link(ob)
    return ob


def coll(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


FLOORCOL = {"Wood": (0.62, 0.48, 0.34), "Tile": (0.78, 0.78, 0.76), "Slate": (0.36, 0.38, 0.4),
            "Carpet": (0.72, 0.69, 0.64), "Concrete": (0.6, 0.6, 0.58)}
FLOORTYPE = {"Office": "Wood", "Foyer": "Slate", "Living": "Wood", "Laundry": "Tile", "HalfBath": "Tile",
             "Pantry": "Wood", "Hall": "Wood", "StairHall": "Wood", "Kitchen": "Tile", "Dining": "Wood",
             "Family": "Wood", "Garage": "Concrete", "Bedroom2": "Carpet", "Bath2": "Tile", "Bedroom3": "Carpet",
             "UpperHall": "Wood", "MasterBath": "Tile", "Closet": "Carpet", "Master": "Carpet"}

floors = {HF.GZ: coll("CtxFloorG"), HF.UZ: coll("CtxFloorU")}
outl = {HF.GZ: coll("CtxOutlineG"), HF.UZ: coll("CtxOutlineU")}
walls = {HF.GZ: coll("CtxWallsG"), HF.UZ: coll("CtxWallsU")}
m_line = mat("Line", (0.9, 0.1, 0.1))
m_door = mat("Door", (0.1, 0.75, 0.2))
m_win = mat("Win", (0.15, 0.45, 0.95))
m_wall = mat("Wall", (0.93, 0.91, 0.87))
m_stair = mat("Stair", (0.95, 0.7, 0.2))
for rname, (x0, x1, y0, y1, z) in HF.ROOMS.items():
    key = HF.UZ if z == HF.UZ else HF.GZ
    box("F_" + rname, (x0, y0, z - 0.2), (x1, y1, z - 0.002), mat("F" + FLOORTYPE[rname], FLOORCOL[FLOORTYPE[rname]]),
        floors[key])
    lz = HF.CEIL[z] - 0.5
    t = 0.12
    for (a, b) in (((x0, y0), (x1, y0 + t)), ((x0, y1 - t), (x1, y1)), ((x0, y0), (x0 + t, y1)), ((x1 - t, y0), (x1, y1))):
        box("O_" + rname, (a[0], a[1], lz), (b[0], b[1], lz + 0.1), m_line, outl[key])
    # simple context walls: one 0.3 layer inside each room edge, with gaps at the assumed doors
    ix0, ix1, iy0, iy1 = HF.interior(rname, 0.0)
    top = HF.CEIL[z]
    edges = [("y", y0, iy0 - 0.3 if False else iy0 - 0.25, x0, x1), ("y", y1, iy1 + 0.25, x0, x1),
             ("x", x0, ix0 - 0.25, y0, y1), ("x", x1, ix1 + 0.25, y0, y1)]
    for ax, c, face, a0, a1 in edges:
        if rname in HF.OPEN_PLAN and ((ax == "x" and c in (-2, 18))):
            continue
        gaps = []
        for d in HF.DOORS:
            if rname in d[0] and d[1] == ax and abs(d[2] - c) < 0.01:
                gaps.append((d[3] - d[4] / 2, d[3] + d[4] / 2))
        if rname in ("StairHall", "UpperHall") and ax == "x" and c == 12:
            gaps.append((14, 24))
        segs = [(a0, a1)]
        for g0, g1 in gaps:
            nxt = []
            for s0, s1 in segs:
                if g1 <= s0 or g0 >= s1:
                    nxt.append((s0, s1))
                else:
                    if g0 > s0:
                        nxt.append((s0, g0))
                    if g1 < s1:
                        nxt.append((g1, s1))
            segs = nxt
        for s0, s1 in segs:
            if ax == "y":
                lo, hi = (s0, min(c, face), z), (s1, max(c, face), top)
            else:
                lo, hi = (min(c, face), s0, z), (max(c, face), s1, top)
            box("W_" + rname, lo, hi, m_wall, walls[z if z == HF.UZ else HF.GZ])
    if z == HF.GARZ:
        pass
for d in HF.DOORS:
    rooms, ax, c, m, w = d
    z = HF.ROOMS[rooms[0]][4]
    key = HF.UZ if z == HF.UZ else HF.GZ
    lz = HF.CEIL[z] - 0.3
    if ax == "x":
        box("D", (c - 0.6, m - w / 2, lz), (c + 0.6, m + w / 2, lz + 0.1), m_door, outl[key])
    else:
        box("D", (m - w / 2, c - 0.6, lz), (m + w / 2, c + 0.6, lz + 0.1), m_door, outl[key])
for wdef in HF.WINDOWS:
    room, ax, c, m, hw = wdef
    z = HF.ROOMS[room][4]
    lz = HF.CEIL[z] - 0.3
    if ax == "x":
        box("Wn", (c - 0.6, m - hw + 1, lz), (c + 0.6, m + hw - 1, lz + 0.1), m_win, outl[z])
    else:
        box("Wn", (m - hw + 1, c - 0.6, lz), (m + hw - 1, c + 0.6, lz + 0.1), m_win, outl[z])
for z, key in ((HF.GZ, HF.GZ), (HF.UZ, HF.UZ)):
    s = HF.STAIR
    lz = HF.CEIL[z] - 0.4
    for (a, b) in (((s[0], s[2]), (s[1], s[2] + 0.2)), ((s[0], s[3] - 0.2), (s[1], s[3])),
                   ((s[0], s[2]), (s[0] + 0.2, s[3])), ((s[1] - 0.2, s[2]), (s[1], s[3]))):
        box("S", (a[0], a[1], lz), (b[0], b[1], lz + 0.1), m_stair, outl[key])
# avatar reference blocks (5 studs)
avc = coll("CtxAvatar")
m_av = mat("Avatar", (0.85, 0.35, 0.2))
for (x, y, z) in ((24.0, 8.0, HF.GZ), (-12.0, 31.0, HF.GZ), (20.0, 38.0, HF.UZ)):
    box("Avatar", (x - 0.8, y - 0.4, z), (x + 0.8, y + 0.4, z + 5.0), m_av, avc)

cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_start = 0.05
cam.data.clip_end = 500
scene.render.engine = "BLENDER_WORKBENCH"
scene.view_settings.view_transform = "Standard"
sh = scene.display.shading
sh.light = "STUDIO"
sh.color_type = "TEXTURE"
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.show_object_outline = True
sh.object_outline_color = (0.15, 0.15, 0.15)
sh.show_specular_highlight = False
sh.show_shadows = True
sh.shadow_intensity = 0.25
scene.world = scene.world or bpy.data.worlds.new("W")
scene.world.color = (0.75, 0.78, 0.82)
scene.display.light_direction = (0.35, -0.45, 0.82)


def show(objs_on):
    on = set(objs_on)
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = o not in on


def furn(level):
    if level == "G":
        return [o for o in FURN if min((o.matrix_world @ Vector(c)).z for c in o.bound_box) < 15.0]
    return [o for o in FURN if min((o.matrix_world @ Vector(c)).z for c in o.bound_box) > 15.5]


def render(tag, loc, tgt, fov=None, ortho=None, res=(1600, 1000)):
    if want and tag not in want:
        return
    scene.render.resolution_x, scene.render.resolution_y = res
    sh.light = "FLAT" if ortho else "STUDIO"
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    else:
        cam.data.type = "PERSP"
        cam.data.sensor_fit = "VERTICAL"
        cam.data.angle = math.radians(fov)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(REN, "furniture_" + tag + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDER", scene.render.filepath)


ctx = lambda c: list(c.objects)
avatars = ctx(avc)
# top-down plans (no walls): furniture + floors + red room outlines, green = assumed doors, blue = assumed windows
show(furn("G") + ctx(floors[HF.GZ]) + ctx(outl[HF.GZ]) + avatars[:2])
render("plan_ground", (-13, 18, 120), (-13, 18.001, 0), ortho=120, res=(2200, 1200))
show(furn("U") + ctx(floors[HF.UZ]) + ctx(outl[HF.UZ]) + avatars[2:])
render("plan_upper", (4, 18, 140), (4, 18.001, 0), ortho=88, res=(1800, 1300))
# eye-level views (Roblox-like 70 deg vertical FOV) with context walls
show(furn("G") + ctx(floors[HF.GZ]) + ctx(walls[HF.GZ]))
render("eye_living", (14.5, -7.5, 6.4), (34.0, 6.5, 3.2), 70)
render("eye_living2", (40.5, 12.0, 6.4), (24.0, -2.0, 2.8), 70)
render("eye_kitchen", (3.5, 27.0, 6.4), (-22.0, 40.0, 4.0), 70)
render("eye_kitchen2", (-24.0, 27.0, 6.4), (-24.0, 44.0, 4.4), 70)
render("eye_family", (20.0, 44.0, 6.4), (37.0, 30.0, 3.0), 70)
render("eye_office", (-10.0, 10.0, 6.4), (-26.0, -3.0, 2.5), 70)
render("eye_garage", (-50.0, -8.0, 6.0), (-50.0, 28.0, 3.0), 70)
show(furn("U") + ctx(floors[HF.UZ]) + ctx(walls[HF.UZ]))
render("eye_master", (2.5, 27.5, 21.6), (32.0, 33.0, 18.2), 70)
render("eye_master2", (40.0, 43.0, 21.6), (24.0, 28.0, 18.0), 70)
render("eye_bedroom2", (-8.0, -8.0, 21.6), (-28.0, 6.0, 18.0), 70)
render("eye_bath2", (6.0, 10.5, 21.6), (6.0, -6.0, 18.0), 70)
render("eye_masterbath", (-16.0, 33.0, 21.6), (-30.0, 42.0, 18.0), 70)
render("eye_closet", (-8.0, 26.0, 21.6), (-8.0, 44.0, 18.0), 70)
