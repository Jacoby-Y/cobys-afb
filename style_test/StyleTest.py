"""Cleaning Contracts - asset library STYLE TEST: fridge, couch and kitchen bin in 3 styles.

Run: "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python StyleTest.py
Writes next to this script: StyleTest.blend (grid to review), StyleTest.glb (props only, for the
inspector), renders/*.png.

Brief
- Units: 1 Blender unit = 1 stud (avatar ~5 studs). Z up, front of every prop = -Y, origin bottom centre.
- Fridge: kitchen, seen from walking distance. 3.2 W x 2.8 D x 7.2 H. Silhouette: tall upright slab with
  long handles. Budget <= 4000 tris.
- Couch: 3-seat sofa, players steam its cushions. ~9.8 W x 3.6 D x 3.1 H, seat top ~1.6. Silhouette: long
  low seat boxed in by arms, back cushions above. Cushions and pillows are separate pieces. Budget <= 3000.
- Bin: kitchen pedal bin, players empty it. ~1.3 dia x 2.2 H. Silhouette: short drum with a lid and a foot
  pedal. Lid is separate (it animates). Budget <= 1200.
Styles (rows): A clean realistic, B cozy rounded, C crisp low-poly.
Parts are named <Prop>_<Role>, e.g. AFridge_DoorL, so the 3d-modeling inspector groups them.
"""

import math
import os

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

OUT = os.path.dirname(os.path.abspath(__file__))
REN = os.path.join(OUT, "renders")
os.makedirs(REN, exist_ok=True)
R = math.radians

# ------------------------------------------------------------------ scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
SCN = bpy.context.scene
SCN.unit_settings.system = "NONE"


def collection(name):
    c = bpy.data.collections.new(name)
    SCN.collection.children.link(c)
    return c


COL = SCN.collection  # current target collection, swapped per style row
PROP_OBJECTS = []      # exported / inspected meshes

# ------------------------------------------------------------------ materials
MATS = {}


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mat(hexs, rough=0.6, metal=0.0, emit=0.0):
    key = (hexs, rough, metal, emit)
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new(f"M_{hexs}_{int(rough*100)}_{int(metal*100)}")
    rgb = [srgb_to_lin(int(hexs[i:i + 2], 16) / 255) for i in (0, 2, 4)]
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if emit:
            bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
            bsdf.inputs["Emission Strength"].default_value = emit
    MATS[key] = m
    return m


# ------------------------------------------------------------------ mesh helpers
SHADE = {"smooth": False, "angle": 35}  # set per style


def finish(name, bm, m, loc=(0, 0, 0), rot=(0, 0, 0), prop=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    if SHADE["smooth"]:
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=R(SHADE["angle"]))
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    COL.objects.link(ob)
    if prop:
        PROP_OBJECTS.append(ob)
    return ob


def rbox(name, lo, hi, m, bev=0.0, seg=1, cuts=0, bulge=(0, 0, 0), rot=(0, 0, 0)):
    """Box from corner lo to corner hi (prop-local), chamfered/rounded edges, optional pillow bulge.
    Mesh is centred on its own origin so rot turns it about its centre."""
    lo, hi = Vector(lo), Vector(hi)
    h = (hi - lo) / 2
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        v.co = Vector((v.co.x * h.x, v.co.y * h.y, v.co.z * h.z))
    if bev > 0:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=min(bev, min(h) * 0.95), offset_type="OFFSET",
                        segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)
    if any(bulge):
        for v in bm.verts:
            p = v.co.copy()
            f = [max(0.0, 1 - (p[i] / h[i]) ** 2) for i in range(3)]
            for i in range(3):
                if bulge[i]:
                    j, k = [a for a in range(3) if a != i]
                    v.co[i] = p[i] * (1 + bulge[i] * f[j] * f[k])
    return finish(name, bm, m, loc=(lo + hi) / 2, rot=rot)


def lathe(name, prof, m, seg=32, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Revolve a (radius, z) profile around local Z. Start/end the profile at r=0 to close it."""
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau, steps=seg,
                   use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    return finish(name, bm, m, loc=loc, rot=rot)


def tube(name, p0, p1, r0, r1, m, seg=12, cap_round=0.0):
    """Tapered rod from p0 to p1 (prop-local)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    L = d.length
    prof = [(0, 0), (r0, 0), (r1, L), (0, L)]
    if cap_round:
        prof = [(0, -cap_round * r0)] + [(r0 * math.sin(a), -cap_round * r0 * math.cos(a)) for a in
                                         (R(35), R(70))] + [(r0, 0), (r1, L)] + \
               [(r1 * math.sin(a), L + cap_round * r1 * math.cos(a)) for a in (R(70), R(35))] + \
               [(0, L + cap_round * r1)]
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return lathe(name, prof, m, seg=seg, loc=p0, rot=q.to_euler())


def sweep(name, pts, r, m, res=10):
    """Round rod along a smooth curve through pts (prop-local)."""
    cu = bpy.data.curves.new(name + "_crv", "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    cu.resolution_u = res
    cu.use_fill_caps = True
    tmp = bpy.data.objects.new(name + "_tmp", cu)
    SCN.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    return finish(name, bm, m)


def mirror_x(fn, name, *a, **k):
    """Call a builder twice, the second time with every x negated (args are lo/hi corner tuples)."""
    fn(name + "L", *a, **k)
    flip = []
    for v in a:
        if isinstance(v, tuple) and len(v) == 3 and all(isinstance(c, (int, float)) for c in v):
            flip.append((-v[0], v[1], v[2]))
        else:
            flip.append(v)
    if fn is rbox:  # lo/hi swap so lo stays the min corner
        flip[0], flip[1] = (flip[1][0], flip[0][1], flip[0][2]), (flip[0][0], flip[1][1], flip[1][2])
    fn(name + "R", *flip, **k)


# ================================================================== STYLE A: clean realistic
def fridge_a(P):
    steel = mat("C3C8CD", 0.32, 0.85)
    chrome = mat("E4E8EC", 0.15, 1.0)
    dark = mat("1E1F22", 0.7)
    panel = mat("2A2E33", 0.4)
    screen = mat("6FC3E0", 0.3, 0, 1.5)
    rbox(f"{P}_Body", (-1.6, -1.2, 0.28), (1.6, 1.4, 7.2), steel, bev=0.05, seg=2)
    rbox(f"{P}_Kick", (-1.5, -1.12, 0.0), (1.5, 1.3, 0.34), dark, bev=0.03, seg=1)
    for i in range(6):  # kick grille slots
        x = -1.0 + i * 0.4
        rbox(f"{P}_Grille{i}", (x - 0.12, -1.16, 0.1), (x + 0.12, -1.1, 0.22), panel, bev=0.01)
    rbox(f"{P}_Seam", (-0.04, -1.3, 2.7), (0.04, -1.15, 7.12), dark)
    rbox(f"{P}_DoorL", (-1.58, -1.4, 2.76), (-0.03, -1.16, 7.14), steel, bev=0.06, seg=3)
    rbox(f"{P}_DoorR", (0.03, -1.4, 2.76), (1.58, -1.16, 7.14), steel, bev=0.06, seg=3)
    rbox(f"{P}_Drawer", (-1.58, -1.4, 0.38), (1.58, -1.16, 2.7), steel, bev=0.06, seg=3)
    for s in (-1, 1):  # long vertical bar handles on the inner edges
        x = 0.24 * s
        tube(f"{P}_Handle{'L' if s < 0 else 'R'}", (x, -1.66, 3.35), (x, -1.66, 6.65), 0.06, 0.06, chrome,
             seg=14, cap_round=1.0)
        for z in (3.5, 6.5):
            tube(f"{P}_Post{'L' if s < 0 else 'R'}{int(z)}", (x, -1.35, z), (x, -1.68, z), 0.045, 0.045,
                 chrome, seg=10)
    tube(f"{P}_HandleDrawer", (-1.15, -1.66, 2.35), (1.15, -1.66, 2.35), 0.06, 0.06, chrome, seg=14,
         cap_round=1.0)
    for x in (-1.0, 1.0):
        tube(f"{P}_PostD{int(x*10)}", (x, -1.35, 2.35), (x, -1.68, 2.35), 0.045, 0.045, chrome, seg=10)
    # water + ice dispenser on the left door
    rbox(f"{P}_Dispenser", (-1.32, -1.43, 4.0), (-0.52, -1.3, 5.35), panel, bev=0.05, seg=2)
    rbox(f"{P}_DispLever", (-1.02, -1.5, 4.45), (-0.82, -1.38, 4.95), chrome, bev=0.03, seg=2)
    rbox(f"{P}_Display", (-1.2, -1.45, 5.55), (-0.64, -1.36, 5.8), screen, bev=0.02)
    # back: condenser panel with vent slots (the side players see when it's pulled out)
    rbox(f"{P}_BackPanel", (-1.3, 1.36, 0.5), (1.3, 1.48, 2.2), panel, bev=0.03)
    for i in range(5):
        z = 0.75 + i * 0.3
        rbox(f"{P}_Vent{i}", (-1.05, 1.44, z), (1.05, 1.52, z + 0.12), dark, bev=0.02)
    for x in (-1.45, 1.45):  # hinge caps
        rbox(f"{P}_Hinge{int(x*10)}", (x - 0.12, -1.36, 7.1), (x + 0.12, -1.15, 7.26), dark, bev=0.03, seg=2)


def couch_a(P):
    fab = mat("66798C", 0.9)
    cush = mat("8196A8", 0.92)
    wood = mat("6B4A30", 0.55)
    gold = mat("C79B3B", 0.9)
    for x in (-4.3, 4.3):
        for y in (-1.3, 1.45):
            tube(f"{P}_Leg{int(x)}{int(y*10)}", (x, y, 0.0), (x, y, 0.62), 0.065, 0.1, wood, seg=12)
    rbox(f"{P}_Base", (-4.85, -1.55, 0.5), (4.85, 1.8, 1.15), fab, bev=0.08, seg=3)
    rbox(f"{P}_ArmL", (-4.9, -1.6, 0.5), (-4.25, 1.8, 2.3), fab, bev=0.14, seg=3, cuts=2, bulge=(0.06, 0, 0.03))
    rbox(f"{P}_ArmR", (4.25, -1.6, 0.5), (4.9, 1.8, 2.3), fab, bev=0.14, seg=3, cuts=2, bulge=(0.06, 0, 0.03))
    rbox(f"{P}_Back", (-4.3, 1.25, 1.1), (4.3, 1.8, 3.0), fab, bev=0.12, seg=3)
    w = 8.5 / 3
    for i in range(3):
        x0 = -4.25 + i * w
        rbox(f"{P}_Seat{i+1}", (x0 + 0.02, -1.62, 1.1), (x0 + w - 0.02, 1.3, 1.64), cush, bev=0.13, seg=3,
             cuts=3, bulge=(0.02, 0.02, 0.14))
        rbox(f"{P}_BackCush{i+1}", (x0 + 0.03, 0.78, 1.58), (x0 + w - 0.03, 1.3, 2.95), cush, bev=0.14,
             seg=3, cuts=3, bulge=(0.02, 0.18, 0.03), rot=(R(-9), 0, 0))
    rbox(f"{P}_Pillow", (-3.95, 0.55, 1.5), (-2.85, 0.9, 2.6), gold, bev=0.12, seg=3, cuts=3,
         bulge=(0.05, 0.55, 0.05), rot=(R(-14), 0, R(12)))


def bin_a(P):
    steel = mat("C3C8CD", 0.3, 0.85)
    black = mat("1E1F22", 0.65)
    lathe(f"{P}_Base", [(0, 0), (0.6, 0), (0.63, 0.04), (0.63, 0.2), (0.58, 0.24), (0, 0.24)], black, seg=32)
    lathe(f"{P}_Body", [(0, 0.18), (0.58, 0.18), (0.6, 0.22), (0.64, 1.9), (0.665, 1.93), (0.665, 1.97),
                        (0, 1.97)], steel, seg=40)
    lathe(f"{P}_Lid", [(0, 1.95), (0.67, 1.95), (0.675, 1.99), (0.66, 2.03), (0.5, 2.11), (0.25, 2.16),
                       (0, 2.17)], steel, seg=40)
    rbox(f"{P}_Hinge", (-0.22, 0.56, 1.86), (0.22, 0.74, 2.02), black, bev=0.04, seg=2)
    rbox(f"{P}_Pedal", (-0.24, -0.8, 0.03), (0.24, -0.5, 0.15), black, bev=0.04, seg=2)


# ================================================================== STYLE B: cozy rounded
def fridge_b(P):
    mint = mat("8FD3BE", 0.45)
    mint_dk = mat("6FB8A2", 0.5)
    chrome = mat("E4E8EC", 0.15, 1.0)
    cream = mat("F3E6C8", 0.5)
    for x in (-1.15, 1.15):
        for y in (-0.85, 0.95):
            tube(f"{P}_Foot{int(x*10)}{int(y*10)}", (x, y, 0.0), (x, y, 0.5), 0.1, 0.14, chrome, seg=16)
    rbox(f"{P}_Body", (-1.5, -1.15, 0.36), (1.5, 1.35, 6.7), mint_dk, bev=0.48, seg=5)
    rbox(f"{P}_DoorTop", (-1.32, -1.38, 4.62), (1.32, -0.98, 6.5), mint, bev=0.34, seg=4, cuts=2,
         bulge=(0, 0.06, 0))
    rbox(f"{P}_DoorBottom", (-1.32, -1.38, 0.58), (1.32, -0.98, 4.5), mint, bev=0.34, seg=4, cuts=2,
         bulge=(0, 0.06, 0))
    for z0, z1 in ((5.05, 6.05), (2.85, 4.15)):  # curved retro handles on the right
        sweep(f"{P}_Handle{int(z0)}", [(0.98, -1.3, z0), (1.04, -1.62, z0 + 0.2), (1.04, -1.68, (z0 + z1) / 2),
                                       (1.04, -1.62, z1 - 0.2), (0.98, -1.3, z1)], 0.075, chrome)
    rbox(f"{P}_Badge", (-1.0, -1.46, 6.0), (-0.3, -1.34, 6.25), cream, bev=0.06, seg=3)


def couch_b(P):
    frame = mat("C4673F", 0.85)
    cush = mat("E08B60", 0.9)
    wood = mat("6B4A30", 0.5)
    cream = mat("F2E3C6", 0.9)
    teal = mat("3F8C8A", 0.9)
    for x in (-4.2, 4.2):
        for y in (-1.25, 1.35):
            lathe(f"{P}_Foot{int(x)}{int(y*10)}", [(0, 0), (0.16, 0), (0.24, 0.12), (0.25, 0.22), (0.2, 0.36),
                                                   (0.16, 0.42), (0, 0.42)], wood, seg=20, loc=(x, y, 0))
    rbox(f"{P}_Base", (-4.75, -1.62, 0.34), (4.75, 1.8, 1.2), frame, bev=0.3, seg=3, cuts=2, bulge=(0.02, 0.04, 0.04))
    for s, nm in ((-1, "L"), (1, "R")):
        x0, x1 = sorted((4.05 * s, 4.95 * s))
        rbox(f"{P}_Arm{nm}", (x0, -1.7, 0.34), (x1, 1.82, 2.0), frame, bev=0.34, seg=3, cuts=2,
             bulge=(0.08, 0.02, 0))
        xc = 4.5 * s
        tube(f"{P}_ArmRoll{nm}", (xc, -1.84, 2.05), (xc, 1.84, 2.05), 0.52, 0.52, frame, seg=24, cap_round=0.55)
    rbox(f"{P}_Back", (-4.3, 1.05, 1.0), (4.3, 1.85, 3.0), frame, bev=0.36, seg=3, cuts=2, bulge=(0.02, 0.08, 0.06))
    w = 8.1 / 3
    for i in range(3):
        x0 = -4.05 + i * w
        rbox(f"{P}_Seat{i+1}", (x0 + 0.03, -1.75, 1.08), (x0 + w - 0.03, 1.2, 1.9), cush, bev=0.28, seg=3,
             cuts=3, bulge=(0.04, 0.03, 0.28))
        rbox(f"{P}_BackCush{i+1}", (x0 + 0.05, 0.48, 1.8), (x0 + w - 0.05, 1.18, 3.15), cush, bev=0.32,
             seg=3, cuts=3, bulge=(0.04, 0.32, 0.04), rot=(R(-12), 0, 0))
    rbox(f"{P}_Pillow1", (-3.75, 0.15, 1.75), (-2.55, 0.6, 2.95), cream, bev=0.2, seg=2, cuts=3,
         bulge=(0.06, 0.7, 0.06), rot=(R(-16), 0, R(14)))
    rbox(f"{P}_Pillow2", (2.6, 0.15, 1.75), (3.7, 0.6, 2.85), teal, bev=0.2, seg=2, cuts=3,
         bulge=(0.06, 0.7, 0.06), rot=(R(-16), 0, R(-16)))


def bin_b(P):
    yellow = mat("F2C14E", 0.5)
    lid = mat("FFF4DE", 0.45)
    pedal = mat("D9932E", 0.55)
    lathe(f"{P}_Body", [(0, 0), (0.48, 0), (0.56, 0.04), (0.62, 0.2), (0.68, 0.7), (0.7, 1.1), (0.68, 1.5),
                        (0.63, 1.8), (0.6, 1.86), (0, 1.86)], yellow, seg=36)
    lathe(f"{P}_Lid", [(0, 1.8), (0.68, 1.8), (0.7, 1.86), (0.66, 1.96), (0.55, 2.08), (0.36, 2.16),
                       (0, 2.19)], lid, seg=36)
    lathe(f"{P}_LidKnob", [(0, 2.12), (0.1, 2.12), (0.15, 2.2), (0.15, 2.27), (0.1, 2.33), (0, 2.34)], pedal,
          seg=20)
    rbox(f"{P}_Pedal", (-0.26, -0.86, 0.02), (0.26, -0.52, 0.2), pedal, bev=0.08, seg=4)


# ================================================================== STYLE C: crisp low-poly
def fridge_c(P):
    cream = mat("F0EBDD", 0.5)
    cream_dk = mat("D9D2C0", 0.55)
    dark = mat("3A3D42", 0.6)
    rbox(f"{P}_Body", (-1.6, -1.2, 0.26), (1.6, 1.4, 7.0), cream_dk, bev=0.12)
    rbox(f"{P}_Kick", (-1.5, -1.1, 0.0), (1.5, 1.3, 0.32), dark, bev=0.05)
    rbox(f"{P}_DoorTop", (-1.55, -1.44, 4.98), (1.55, -1.14, 6.94), cream, bev=0.1)
    rbox(f"{P}_DoorBottom", (-1.55, -1.44, 0.34), (1.55, -1.14, 4.9), cream, bev=0.1)
    for z0, z1 in ((5.2, 6.3), (3.0, 4.6)):
        rbox(f"{P}_Handle{int(z0)}", (1.1, -1.76, z0), (1.3, -1.58, z1), dark, bev=0.05)
        for z in (z0 + 0.12, z1 - 0.12):
            rbox(f"{P}_Post{int(z*10)}", (1.14, -1.62, z - 0.07), (1.26, -1.4, z + 0.07), dark)
    for z in (1.0, 4.4, 5.4, 6.6):
        rbox(f"{P}_Hinge{int(z*10)}", (-1.66, -1.42, z - 0.14), (-1.5, -1.12, z + 0.14), dark, bev=0.03)


def couch_c(P):
    frame = mat("4E7A55", 0.85)
    cush = mat("6E9C70", 0.9)
    wood = mat("4B3527", 0.6)
    yellow = mat("E5C35A", 0.9)
    for x in (-4.3, 4.3):
        for y in (-1.3, 1.4):
            tube(f"{P}_Leg{int(x)}{int(y*10)}", (x, y, 0.0), (x, y, 0.55), 0.09, 0.12, wood, seg=6)
    rbox(f"{P}_Base", (-4.85, -1.55, 0.45), (4.85, 1.8, 1.15), frame, bev=0.1)
    rbox(f"{P}_ArmL", (-4.9, -1.62, 0.45), (-4.2, 1.8, 2.2), frame, bev=0.16)
    rbox(f"{P}_ArmR", (4.2, -1.62, 0.45), (4.9, 1.8, 2.2), frame, bev=0.16)
    rbox(f"{P}_Back", (-4.25, 1.2, 1.1), (4.25, 1.85, 3.0), frame, bev=0.14)
    w = 8.4 / 3
    for i in range(3):
        x0 = -4.2 + i * w
        rbox(f"{P}_Seat{i+1}", (x0 + 0.03, -1.65, 1.1), (x0 + w - 0.03, 1.25, 1.62), cush, bev=0.1, cuts=1,
             bulge=(0, 0, 0.18))
        rbox(f"{P}_BackCush{i+1}", (x0 + 0.04, 0.75, 1.56), (x0 + w - 0.04, 1.25, 2.9), cush, bev=0.1,
             cuts=1, bulge=(0, 0.3, 0), rot=(R(-10), 0, 0))
    rbox(f"{P}_Pillow", (-3.9, 0.45, 1.5), (-2.85, 0.85, 2.55), yellow, bev=0.08, cuts=1,
         bulge=(0, 0.6, 0), rot=(R(-14), 0, R(12)))


def bin_c(P):
    teal = mat("2E8C8C", 0.55)
    dark = mat("26363C", 0.6)
    lathe(f"{P}_Base", [(0, 0), (0.6, 0), (0.6, 0.16), (0, 0.16)], dark, seg=8)
    lathe(f"{P}_Body", [(0, 0.12), (0.55, 0.12), (0.64, 1.92), (0, 1.92)], teal, seg=8)
    lathe(f"{P}_Lid", [(0, 1.9), (0.7, 1.9), (0.7, 2.0), (0.45, 2.12), (0, 2.16)], dark, seg=8)
    rbox(f"{P}_Pedal", (-0.24, -0.8, 0.02), (0.24, -0.5, 0.14), dark, bev=0.03)
    rbox(f"{P}_Hinge", (-0.2, 0.52, 1.84), (0.2, 0.72, 2.0), dark, bev=0.03)


# ------------------------------------------------------------------ build the grid
STYLES = [
    ("A", "A  Clean realistic", (False, 35), (fridge_a, couch_a, bin_a)),
    ("B", "B  Cozy rounded", (True, 60), (fridge_b, couch_b, bin_b)),
    ("C", "C  Crisp low-poly", (False, 0), (fridge_c, couch_c, bin_c)),
]
COLS = (("Fridge", 0.0), ("Couch", 9.5), ("Bin", 18.0))
ROW_GAP = 10.0
label_mat = mat("2B2B2E", 0.8)
ref_mat = mat("8A8F96", 0.8)

for row, (key, title, (smooth, ang), builders) in enumerate(STYLES):
    COL = collection(title)
    SHADE["smooth"] = smooth or key == "A"
    SHADE["angle"] = ang
    y = row * ROW_GAP
    for (pname, x), fn in zip(COLS, builders):
        before = set(PROP_OBJECTS)
        fn(f"{key}{pname}")
        for ob in PROP_OBJECTS:
            if ob not in before:
                ob.location += Vector((x, y, 0))
    # row title, standing at the left
    cu = bpy.data.curves.new(f"Label_{key}", "FONT")
    cu.body = title
    cu.size = 1.1
    cu.extrude = 0.04
    cu.align_x = "RIGHT"
    lab = bpy.data.objects.new(f"Label_{key}", cu)
    lab.location = (-4.2, y, 2.6)
    lab.rotation_euler = (R(90), 0, 0)
    lab.data.materials.append(label_mat)
    COL.objects.link(lab)
    # 5-stud reference figure (not exported)
    SHADE["smooth"] = True
    SHADE["angle"] = 80
    lathe(f"Ref_Avatar{key}", [(0, 0), (0.55, 0), (0.6, 0.1), (0.6, 2.2), (0.75, 2.5), (0.8, 3.6), (0.5, 3.9),
                               (0.25, 3.95), (0.45, 4.2), (0.48, 4.6), (0.35, 4.92), (0, 5.0)], ref_mat,
          seg=16, loc=(-2.6, y + 0.4, 0))
    PROP_OBJECTS.pop()

# column titles lying on the floor in front of row A
COL = SCN.collection
for pname, x in COLS:
    cu = bpy.data.curves.new(f"Col_{pname}", "FONT")
    cu.body = pname
    cu.size = 1.2
    cu.align_x = "CENTER"
    cu.extrude = 0.02
    ob = bpy.data.objects.new(f"Col_{pname}", cu)
    ob.location = (x, -3.6, 0.01)
    ob.data.materials.append(label_mat)
    COL.objects.link(ob)

# floor
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40)
floor = finish("Floor", bm, mat("D8D4CC", 0.9), loc=(8, 9, -0.002), prop=False)

# ------------------------------------------------------------------ light, camera, render
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.5
sun.data.angle = R(8)
sun.rotation_euler = Euler((R(48), R(8), R(-35)))
SCN.collection.objects.link(sun)
world = bpy.data.worlds.new("World")
SCN.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.62, 0.66, 0.72, 1)
bg.inputs["Strength"].default_value = 0.9

cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
cam.data.lens = 40
SCN.collection.objects.link(cam)
SCN.camera = cam
try:
    SCN.render.engine = "BLENDER_EEVEE"
except TypeError:
    SCN.render.engine = "BLENDER_EEVEE_NEXT"
SCN.render.resolution_x, SCN.render.resolution_y = 1600, 900
SCN.view_settings.view_transform = "AgX" if "AgX" in [v for v in ("AgX",)] else "Standard"


def look(pos, target):
    cam.location = pos
    cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def shot(name, pos, target, lens=40):
    cam.data.lens = lens
    look(pos, target)
    SCN.render.filepath = os.path.join(REN, name + ".png")
    bpy.ops.render.render(write_still=True)


shot("overview", (-14, -22, 22), (9, 9, 1.5), 32)
STYLE_COLS = [bpy.data.collections[t] for _k, t, *_x in STYLES]
for row, (key, *_r) in enumerate(STYLES):
    y = row * ROW_GAP
    for c in STYLE_COLS:
        c.hide_render = c is not STYLE_COLS[row]
    shot(f"row{key}_front", (-6, y - 17, 7.5), (9, y, 2.4), 34)
    shot(f"row{key}_back", (26, y + 15, 8), (9, y, 2.4), 34)
for c in STYLE_COLS:
    c.hide_render = False

# ------------------------------------------------------------------ exports + viewport for review
bpy.ops.object.select_all(action="DESELECT")
for ob in PROP_OBJECTS:
    ob.select_set(True)
bpy.context.view_layer.objects.active = PROP_OBJECTS[0]
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "StyleTest.glb"), use_selection=True, export_apply=True)
bpy.ops.object.select_all(action="DESELECT")

for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type == "VIEW_3D":
            for sp in area.spaces:
                if sp.type == "VIEW_3D":
                    sp.shading.type = "MATERIAL"
                    r3 = sp.region_3d
                    if r3:
                        r3.view_perspective = "PERSP"
                        r3.view_location = (9, 9, 2)
                        r3.view_distance = 42
                        r3.view_rotation = Euler((R(60), 0, R(-32))).to_quaternion()

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "StyleTest.blend"))
tris = {}
for ob in PROP_OBJECTS:
    p = ob.name.split("_")[0]
    tris[p] = tris.get(p, 0) + sum(len(poly.vertices) - 2 for poly in ob.data.polygons)
print("TRIS", tris)
print("DONE")
