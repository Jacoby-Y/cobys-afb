"""Inspect an exported GLB (or glTF): report floating parts and near-miss gaps per prop, then
render a contact sheet per prop to look at.

Run with Blender (any 4.x/5.x):
  blender --background --factory-startup --python .claude/skills/3d-modeling/scripts/inspect_glb.py \
      -- <file.glb> [out_dir] [options]

Options:
  --only A,B     only these props (name prefix before the first "_")
  --free R1,R2   roles meant to be detached (orbiting shards, sparkles, droplets): never FLOAT
  --wall         a component touching any face of the prop's bounding box counts as anchored
                 (wall sconces, hanging signs); default: only the ground (z = 0 or the prop's
                 lowest point, whichever is higher) counts
  --unit M NAME  report unit: metres per unit and its name (default 1 m; Roblox: 0.28 studs)
  --ref H        height in metres of the black reference figure on the scale tile (default 1.8,
                 an adult; Roblox avatar: 1.4)
  --front +Y|-Y  which Blender axis the model faces (default -Y, Blender's front view;
                 Roblox exports that map +Y to -Z: +Y)
  --gap G        near-miss threshold in report units (default 0.04 m worth)
  --norender     report only
  --res N        tile size in pixels (default 520)

Objects are grouped into props by the text before the first "_" (<Prop>_<Role> naming; an
object without "_" is its own prop). Marker_* objects are ignored.

Report lines:
  PROP   name: tris, size, islands (loose mesh pieces), components (groups that touch)
  FLOAT  name: a connected group of parts that touches nothing anchored (hovering)
  GAP    name: two groups that come closer than --gap but don't touch (a joint that was meant
         to meet and doesn't); the location is where they come closest
  SMOOTH name: share of faces smooth-shaded (high on hard-surface props reads as "playdough")
  TOTAL: problem counts

Sheet per prop (<out_dir>/<prop>_sheet.png), 3 x 2 tiles: front 3/4, back 3/4, side / top-down,
close-up of the first GAP (else the centre), black front silhouette beside the reference figure.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TOUCH = 0.004  # metres: closer than this counts as touching
CFG = {"unit": 1.0, "unit_name": "m", "gap": 0.04, "ref": 1.8, "front": -1.0}
STUD = 1.0  # metres per report unit, set from --unit
GAP = 0.04  # metres, set from --gap
AVATAR_H = 1.8  # metres, set from --ref


def parse_args():
    global STUD, GAP, AVATAR_H
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    opts = {"only": None, "wall": False, "render": True, "res": 520, "free": set()}
    gap_units = None
    pos = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--unit":
            CFG["unit"] = float(argv[i + 1])
            CFG["unit_name"] = argv[i + 2]
            i += 2
        elif a == "--ref":
            CFG["ref"] = float(argv[i + 1])
            i += 1
        elif a == "--front":
            CFG["front"] = -1.0 if argv[i + 1].strip().upper() == "-Y" else 1.0
            i += 1
        elif a == "--gap":
            gap_units = float(argv[i + 1])
            i += 1
        elif a == "--only":
            opts["only"] = set(argv[i + 1].split(","))
            i += 1
        elif a == "--free":
            opts["free"] = set(argv[i + 1].split(","))
            i += 1
        elif a == "--wall":
            opts["wall"] = True
        elif a == "--norender":
            opts["render"] = False
        elif a == "--res":
            opts["res"] = int(argv[i + 1])
            i += 1
        else:
            pos.append(a)
        i += 1
    if not pos:
        print(__doc__)
        sys.exit(1)
    STUD = CFG["unit"]
    GAP = gap_units * STUD if gap_units is not None else 0.04
    AVATAR_H = CFG["ref"]
    glb = os.path.abspath(pos[0])
    out = os.path.abspath(pos[1]) if len(pos) > 1 else os.path.splitext(glb)[0] + "_inspect"
    return glb, out, opts


def base_name(name):
    return name.split(".")[0]


class Island:
    def __init__(self, role, verts, polys):
        self.role = role
        self.verts = verts
        self.tree = BVHTree.FromPolygons(verts, polys, epsilon=0.0)
        self.lo = Vector(map(min, *verts)) if len(verts) > 1 else verts[0].copy()
        self.hi = Vector(map(max, *verts)) if len(verts) > 1 else verts[0].copy()


def islands_of(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bm.faces.ensure_lookup_table()
    role = base_name(obj.name).split("_", 1)[1] if "_" in obj.name else obj.name
    seen = set()
    out = []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, faces = [f], []
        seen.add(f.index)
        while stack:
            g = stack.pop()
            faces.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
        index, verts, polys = {}, [], []
        for g in faces:
            poly = []
            for v in g.verts:
                if v.index not in index:
                    index[v.index] = len(verts)
                    verts.append(v.co.copy())
                poly.append(index[v.index])
            polys.append(poly)
        out.append(Island(role, verts, polys))
    bm.free()
    return out


def boxes_near(a, b, pad):
    return all(not (a.lo[i] - pad > b.hi[i] or b.lo[i] - pad > a.hi[i]) for i in range(3))


def distance(a, b, limit):
    """Smallest distance between islands a and b, or None when farther than limit."""
    if not boxes_near(a, b, limit):
        return None
    if a.tree.overlap(b.tree):
        return 0.0
    best = None
    for src, dst in ((a, b), (b, a)):
        step = max(1, len(src.verts) // 1500)
        for p in src.verts[::step]:
            hit = dst.tree.find_nearest(p, limit)
            if hit[0] is not None and (best is None or hit[3] < best[0]):
                best = (hit[3], (p + hit[0]) / 2)
    return best


def studs(v):
    return f"({v.x / STUD:.2f}, {v.y / STUD:.2f}, {v.z / STUD:.2f})"


def inspect_prop(name, objs, wall, free):
    isl = []
    tris = 0
    smooth = faces = 0
    for o in objs:
        isl += islands_of(o)
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
        faces += len(o.data.polygons)
        smooth += sum(1 for p in o.data.polygons if p.use_smooth)
    lo = Vector(map(min, *[s.lo for s in isl])) if len(isl) > 1 else isl[0].lo
    hi = Vector(map(max, *[s.hi for s in isl])) if len(isl) > 1 else isl[0].hi

    parent = list(range(len(isl)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(isl)):
        for j in range(i + 1, len(isl)):
            if find(i) != find(j):
                d = distance(isl[i], isl[j], TOUCH)
                if d is not None and (d == 0.0 or d[0] <= TOUCH):
                    parent[find(i)] = find(j)

    comps = {}
    for i in range(len(isl)):
        comps.setdefault(find(i), []).append(i)

    def anchored(members):
        for i in members:
            s = isl[i]
            if s.role in free or s.lo.z <= max(lo.z, 0.0) + TOUCH:
                return True
            if wall and (s.lo.x <= lo.x + TOUCH or s.hi.x >= hi.x - TOUCH or s.lo.y <= lo.y + TOUCH or s.hi.y >= hi.y - TOUCH or s.hi.z >= hi.z - TOUCH):
                return True
        return False

    size = (hi - lo) / STUD
    print(f"PROP {name}: {tris} tris, size {size.x:.2f} x {size.y:.2f} x {size.z:.2f} {CFG['unit_name']}, {len(isl)} islands, {len(comps)} components")
    floats = gaps = 0
    keys = list(comps)
    for k in keys:
        if not anchored(comps[k]):
            m = comps[k]
            c_lo = Vector(map(min, *[isl[i].lo for i in m])) if len(m) > 1 else isl[m[0]].lo
            c_hi = Vector(map(max, *[isl[i].hi for i in m])) if len(m) > 1 else isl[m[0]].hi
            roles = sorted({isl[i].role for i in m})
            print(f"FLOAT  {name}: [{', '.join(roles)[:80]}] at {studs((c_lo + c_hi) / 2)}, size {studs(c_hi - c_lo)}")
            floats += 1
    hot = []
    for a in range(len(keys)):
        for b in range(a + 1, len(keys)):
            best = None
            for i in comps[keys[a]]:
                for j in comps[keys[b]]:
                    d = distance(isl[i], isl[j], GAP)
                    if d and d != 0.0 and (best is None or d[0] < best[0]):
                        best = (d[0], d[1], isl[i].role, isl[j].role)
            if best:
                print(f"GAP    {name}: {best[2]} / {best[3]} {best[0] / STUD:.3f} {CFG['unit_name']} apart at {studs(best[1])}")
                hot.append(best[1])
                gaps += 1
    share = smooth / faces if faces else 0
    if share > 0.5:
        print(f"SMOOTH {name}: {share:.0%} of faces smooth-shaded")
    return floats, gaps, lo, hi, hot


def set_viewport_colours():
    for m in bpy.data.materials:
        if m.use_nodes and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    c = n.inputs["Base Color"].default_value
                    m.diffuse_color = (c[0], c[1], c[2], 1)


def look(cam, target, direction, dist):
    cam.location = target + direction.normalized() * dist
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()


def render_sheet(name, objs, lo, hi, hot, out_dir, res):
    scene = bpy.context.scene
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = o not in objs
    centre = (lo + hi) / 2
    radius = max((hi - lo).length / 2, 0.05)
    cam = bpy.data.objects.get("InspectCam") or bpy.data.objects.new("InspectCam", bpy.data.cameras.new("InspectCam"))
    if cam.name not in scene.objects:
        scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.lens = 50
    cam.data.clip_start = 0.01
    cam.data.clip_end = 1000
    fov = cam.data.angle
    far = radius / math.tan(fov / 2) * 0.92
    sh = scene.display.shading
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = scene.render.resolution_y = res
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    world = scene.world or bpy.data.worlds.new("InspectWorld")
    scene.world = world

    fy = CFG["front"]  # +1: model faces +Y, -1: faces -Y
    focus = hot[0] if hot else centre
    out = focus - centre
    out.z = max(out.z, 0.0)
    if out.length < radius * 0.15:
        out = Vector((0.8, fy, 0.6))
    close_dir = out.normalized() + Vector((0.0, 0.0, 0.35))
    views = [
        ("front34", centre, Vector((0.7 * fy, fy, 0.45)), far),
        ("back34", centre, Vector((-0.7 * fy, -fy, 0.45)), far),
        ("side", centre, Vector((1.0, 0.0, 0.08)), far),
        ("top", centre, Vector((0.05, 0.15 * fy, 1.0)), far),
        ("close", focus, close_dir, far * 0.45),
    ]
    tiles = []
    for tag, target, d, dist in views:
        sh.light = "STUDIO"
        sh.color_type = "MATERIAL"
        sh.show_cavity = True
        sh.cavity_type = "BOTH"
        sh.show_object_outline = True
        sh.show_specular_highlight = True
        world.color = (0.30, 0.32, 0.34)
        look(cam, target, d, dist)
        path = os.path.join(out_dir, f"_{name}_{tag}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        tiles.append(path)

    # silhouette beside a 5-stud avatar block for scale
    bpy.ops.mesh.primitive_cube_add(size=1)
    av = bpy.context.active_object
    av.name = "InspectAvatar"
    w = AVATAR_H * 0.32  # reference figure: a block with adult-ish proportions
    av.scale = (w, w * 0.5, AVATAR_H)
    av.location = (lo.x - w * 1.2, centre.y, lo.z + AVATAR_H / 2)
    s_lo = Vector((lo.x - w * 1.8, lo.y, lo.z))
    s_hi = Vector((hi.x, hi.y, max(hi.z, lo.z + AVATAR_H)))
    s_c = (s_lo + s_hi) / 2
    s_r = (s_hi - s_lo).length / 2
    sh.light = "FLAT"
    sh.color_type = "SINGLE"
    sh.single_color = (0.02, 0.02, 0.02)
    sh.show_cavity = False
    sh.show_object_outline = False
    world.color = (0.92, 0.92, 0.92)
    look(cam, s_c, Vector((0.0, fy, 0.05)),s_r / math.tan(fov / 2) * 0.85)
    path = os.path.join(out_dir, f"_{name}_scale.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    tiles.append(path)
    bpy.data.objects.remove(av, do_unlink=True)

    # stitch the six tiles into one 3 x 2 sheet
    import numpy as np

    cols, rows = 3, 2
    sheet = np.zeros((rows * res, cols * res, 4), dtype=np.float32)
    for k, p in enumerate(tiles):
        img = bpy.data.images.load(p)
        px = np.array(img.pixels[:], dtype=np.float32).reshape(res, res, 4)
        r, c = divmod(k, cols)
        y0 = (rows - 1 - r) * res  # Blender pixel rows start at the bottom
        sheet[y0 : y0 + res, c * res : (c + 1) * res] = px
        bpy.data.images.remove(img)
        os.remove(p)
    out = bpy.data.images.new(f"{name}_sheet", cols * res, rows * res, alpha=True)
    out.pixels = sheet.ravel()
    out.filepath_raw = os.path.join(out_dir, f"{name}_sheet.png")
    out.file_format = "PNG"
    out.save()
    bpy.data.images.remove(out)
    print(f"SHEET  {name}: {os.path.join(out_dir, name + '_sheet.png')}")


def main():
    glb, out_dir, opts = parse_args()
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    set_viewport_colours()
    props = {}
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or base_name(o.name).startswith("Marker"):
            continue
        name = base_name(o.name).split("_")[0]
        if opts["only"] and name not in opts["only"]:
            continue
        if len(o.data.polygons) == 0:
            continue
        props.setdefault(name, []).append(o)
    if not props:
        print("No mesh props found (check --only).")
        return
    tf = tg = 0
    for name in sorted(props):
        f, g, lo, hi, hot = inspect_prop(name, props[name], opts["wall"], opts["free"])
        tf += f
        tg += g
        if opts["render"]:
            render_sheet(name, props[name], lo, hi, hot, out_dir, opts["res"])
    print(f"TOTAL {len(props)} props, {tf} floating, {tg} near-miss gaps. Sheets in {out_dir}")


main()
