"""Review renders for HouseYard (Workbench, palette texture on).
Run: blender --background --factory-startup --python HouseYard_render.py
Opens HouseYard.blend, adds a ground plane + the house/garage/porch footprints (outline rectangles and
grey placeholder volumes, render-only, never exported) and writes renders/yard_*.png.
"""
import math
import os

import bpy
from mathutils import Vector

OUT = os.path.dirname(os.path.abspath(__file__))
REN = os.path.join(OUT, "renders")
os.makedirs(REN, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "HouseYard.blend"))
scene = bpy.context.scene


def mat(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    return m


def cube(name, lo, hi, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=[(a + b) / 2 for a, b in zip(lo, hi)])
    o = bpy.context.active_object
    o.name = name
    o.scale = [b - a for a, b in zip(lo, hi)]
    o.data.materials.append(m)
    return o


ground = cube("_Ground", (-160, -140, -0.4), (140, 130, -0.01), mat("_g", (0.42, 0.47, 0.40)))
FP = {"MainHouse": (-36, 44, -10, 46, 30), "Garage": (-70, -36, -10, 30, 14), "Porch": (-10, 18, -20, -10, 1.0)}
red = mat("_fp_line", (0.9, 0.1, 0.1))
vol = mat("_fp_vol", (0.80, 0.80, 0.78))
outlines, volumes = [], []
for n, (x0, x1, y0, y1, h) in FP.items():
    w = 0.35
    for lo, hi in (((x0, y0 - w), (x1, y0 + w)), ((x0, y1 - w), (x1, y1 + w)),
                   ((x0 - w, y0), (x0 + w, y1)), ((x1 - w, y0), (x1 + w, y1))):
        outlines.append(cube("_fpl_" + n, (lo[0], lo[1], 0), (hi[0], hi[1], 1.5), red))
    volumes.append(cube("_fpv_" + n, (x0, y0, 0), (x1, y1, h), vol))
# balcony placeholder (deck at 16.4)
volumes.append(cube("_fpv_Balcony", (6, 46, 15.6), (36, 54, 16.4), vol))

cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.sensor_fit = "VERTICAL"
cam.data.clip_start = 0.1
cam.data.clip_end = 2000
scene.render.engine = "BLENDER_WORKBENCH"
scene.view_settings.view_transform = "Standard"
sh = scene.display.shading
sh.light = "STUDIO"
sh.color_type = "TEXTURE"
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.show_object_outline = False
sh.show_specular_highlight = False
sh.show_shadows = True
scene.world = scene.world or bpy.data.worlds.new("W")
scene.world.color = (0.62, 0.74, 0.86)


def shot(tag, loc, tgt, fov=None, ortho=None, res=(1600, 1000), show_outlines=False, show_vol=True, shadows=True):
    sh.show_shadows = shadows
    for o in outlines:
        o.hide_render = not show_outlines
    for o in volumes:
        o.hide_render = not show_vol
    scene.render.resolution_x, scene.render.resolution_y = res
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    else:
        cam.data.type = "PERSP"
        cam.data.angle = math.radians(fov)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(REN, "yard_" + tag + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDER", scene.render.filepath)


# top-down site plan, footprints as red outlines (no volumes)
cam_up = (-10, -6, 300)
shot("a_siteplan", cam_up, (-10, -5.99, 0), ortho=215, res=(1700, 1800), show_outlines=True, show_vol=False, shadows=False)
shot("b_front_street", (6, -100, 7), (6, -30, 6), fov=70)
shot("c_backyard34", (75, 100, 40), (-5, 55, 0), fov=60)
shot("d_front_aerial", (-60, -120, 55), (-5, -40, 0), fov=55)
shot("e_leftstrip_bins", (-77, -4, 7), (-74.5, 13, 2), fov=55)
shot("f_sideyard_gate", (56, -24, 7), (52, 44, 3), fov=60)
shot("g_patio_close", (30, 76, 10), (0, 54, 3), fov=60)
