"""Scratch check (not an asset): import gen_beds.glb, put each bed's soft goods on its frame using
gen_beds.layout.json, render the assembled queen and single beds.
Run: blender --background --factory-startup --python out/gen_beds/check_assembly.py"""

import json
import math
import os

import bpy
from mathutils import Euler, Vector

OUT = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(OUT, "gen_beds.glb"))
man = {a["name"]: a for a in json.load(open(os.path.join(OUT, "gen_beds.json")))["assets"]}
layout = json.load(open(os.path.join(OUT, "gen_beds.layout.json")))
src = {}
for ob in list(bpy.data.objects):
    if ob.type == "MESH":
        src.setdefault(ob.name.split("_")[0], []).append(ob)

frames = {"BedQueenA": Vector((0, 0, 0)), "BedSingleA": Vector((12, 0, 0))}
orig = {ob.name: ob.location.copy() for obs in src.values() for ob in obs}
used = set()
for item in layout:
    name, frame = item["asset"], item["frame"]
    move = frames[frame] + Vector(item["bottomCenter"]) - Vector(man[name]["bottomCenter"])
    for ob in src[name]:
        o = ob
        if name in used:  # second pillow: a copy
            o = ob.copy()
            bpy.context.scene.collection.objects.link(o)
        o.location = orig[ob.name] + move
    used.add(name)

sc = bpy.context.scene
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.5
sun.rotation_euler = Euler((math.radians(48), math.radians(8), math.radians(-35)))
sc.collection.objects.link(sun)
w = bpy.data.worlds.new("W")
sc.world = w
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.66, 0.72, 1)
bpy.ops.mesh.primitive_plane_add(size=60, location=(6, 0, -0.002))
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 1400, 900
for nm, tgt, d, dist in (("assembly_queen", Vector((0, 0, 2.0)), Vector((-0.7, -1.0, 0.75)), 17),
                         ("assembly_queen_side", Vector((0, 0, 2.0)), Vector((-1.0, -0.12, 0.25)), 14),
                         ("assembly_queen_head", Vector((0, 2.5, 2.8)), Vector((0.5, -1.0, 0.9)), 7),
                         ("assembly_queen_foot", Vector((3.6, -4.0, 1.9)), Vector((1.0, -0.8, 0.35)), 4.5),
                         ("assembly_single", Vector((12, 0, 2.0)), Vector((0.7, -1.0, 0.7)), 15)):
    cam.location = tgt + d.normalized() * dist
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 35
    sc.render.filepath = os.path.join(OUT, "renders", nm + ".png")
    bpy.ops.render.render(write_still=True)
print("ASSEMBLY DONE")

# intersection check between placed pieces (blanket must clear the mattress; pillow sinks 0.01 on purpose)
from mathutils.bvhtree import BVHTree  # noqa: E402


def tree(name):
    dg = bpy.context.evaluated_depsgraph_get()
    vs, fs = [], []
    for ob in src[name]:
        me = ob.evaluated_get(dg).to_mesh()
        off = len(vs)
        vs += [ob.matrix_world @ v.co for v in me.vertices]
        fs += [[off + i for i in p.vertices] for p in me.polygons]
    return BVHTree.FromPolygons(vs, fs)


bpy.context.view_layer.update()
for size in ("Queen", "Single"):
    for a_, b_ in (("Blanket", "Mattress"), ("Blanket", "Bed"), ("Pillow", "Bed"), ("Mattress", "Bed"),
                   ("Pillow", "Blanket")):
        n = len(tree(f"{a_}{size}A").overlap(tree(f"{b_}{size}A")))
        print(f"OVERLAP {a_}{size}A x {b_}{size}A: {n} triangle pairs")

ob = src["BlanketQueenA"][0]
me = ob.data
pairs = tree("BlanketQueenA").overlap(tree("MattressQueenA"))
pts = sorted({tuple(round(c, 2) for c in (ob.matrix_world @ me.polygons[i].center)) for i, _ in pairs})
print("BLANKET OVERLAP AT", pts[:12], "...", len(pts))
mo = src["MattressQueenA"][0]
print("MATTRESS OVERLAP AT", sorted({tuple(round(c, 2) for c in (mo.matrix_world @ mo.data.polygons[j].center)) for _, j in pairs})[:8])
pairs = tree("MattressQueenA").overlap(tree("BedQueenA"))
print("MATTRESS-FRAME AT", sorted({tuple(round(c, 2) for c in (mo.matrix_world @ mo.data.polygons[i].center)) for i, _ in pairs})[:10])
