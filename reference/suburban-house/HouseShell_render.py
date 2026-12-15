"""Review renders for the shell, with the yard + furniture appended (Workbench, palette textures).
Run: D:/blender.exe --background --factory-startup --python HouseShell_render.py [-- tag ...]
Writes renders/shell_*.png. Plan views cut everything above a height (render-only, nothing is saved).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

OUT = os.path.dirname(os.path.abspath(__file__))
REN = os.path.join(OUT, "renders")
os.makedirs(REN, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "HouseShell.blend"))
scene = bpy.context.scene
for f in ("HouseYard.blend", "HouseFurniture.blend"):
    with bpy.data.libraries.load(os.path.join(OUT, f)) as (src, dst):
        dst.objects = list(src.objects)
    for o in dst.objects:
        if o is not None and o.type == "MESH":
            scene.collection.objects.link(o)

bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.2))
g = bpy.context.active_object
g.scale = (400, 400, 0.38)
gm = bpy.data.materials.new("_g")
gm.diffuse_color = (0.42, 0.47, 0.40, 1)
g.data.materials.append(gm)

MESH = [o for o in scene.objects if o.type == "MESH" and o is not g]
ZMIN = {o.name: min((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in MESH}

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
sh.show_specular_highlight = False
sh.show_shadows = True
scene.world = scene.world or bpy.data.worlds.new("W")
scene.world.color = (0.62, 0.74, 0.86)


def shot(tag, loc, tgt, fov=60, ortho=None, res=(1600, 1000), cut=None, hide=()):
    for o in MESH:
        o.hide_render = (cut is not None and ZMIN[o.name] >= cut) or any(o.name.startswith(h) for h in hide)
    scene.render.resolution_x, scene.render.resolution_y = res
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    else:
        cam.data.type = "PERSP"
        cam.data.angle = math.radians(fov)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(REN, "shell_" + tag + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDER", scene.render.filepath)


ROOF = ("Roof_", "Gutter", "Ceiling_", "UpperSlab_", "Garage_Ceiling", "Garage_Gable", "Porch_Roof", "Porch_Gutter",
        "Trim_Frieze", "Light_Garage", "Garage_Door", "Garage_Opener")
SHOTS = {
    "a_front": lambda: shot("a_front", (4, -105, 12), (0, 0, 14), fov=62),
    "b_front34": lambda: shot("b_front34", (70, -95, 40), (-12, 10, 10), fov=58),
    "c_back34": lambda: shot("c_back34", (75, 115, 45), (-10, 25, 10), fov=58),
    "d_plan_ground": lambda: shot("d_plan_ground", (-13, 18, 300), (-13, 18.01, 0), ortho=125, res=(1700, 1300),
                                  cut=13.0, hide=ROOF),
    "e_plan_upper": lambda: shot("e_plan_upper", (-13, 18, 300), (-13, 18.01, 0), ortho=125, res=(1700, 1300),
                                 cut=28.0, hide=ROOF),
    "f_eye_foyer": lambda: shot("f_eye_foyer", (2, -7, 6.2), (2, 22, 5), fov=75),
    "g_eye_stairs": lambda: shot("g_eye_stairs", (40, 22, 6.2), (14, 16, 10), fov=75),
    "h_eye_kitchen": lambda: shot("h_eye_kitchen", (40, 30, 6.2), (-30, 40, 4), fov=80),
    "i_eye_landing": lambda: shot("i_eye_landing", (34, 22, 21.4), (-30, 18, 19), fov=75),
    "j_eye_master": lambda: shot("j_eye_master", (2, 27, 21.4), (30, 50, 19), fov=78),
    "k_eye_garage": lambda: shot("k_eye_garage", (-53, -30, 6.2), (-53, 25, 5), fov=72),
    "l_eye_office": lambda: shot("l_eye_office", (-10, 10, 6.2), (-34, -9, 5), fov=75),
}
want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(SHOTS)
for k in want:
    SHOTS[k]()
