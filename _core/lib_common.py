"""Asset library core: shared by every generator (see ASSET_LIB.md section 3).

Usage in a generator (generators/gen_<family>.py):

    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
    from lib_common import Library, R

    lib = Library("gen_cabinets")
    with lib.asset("NightstandA", category="Storage", collision="Box") as a:
        a.rbox("Body", (-0.9, -0.75, 0.45), (0.9, 0.78, 2.3), "walnut", bev=0.04, seg=2)
        a.rbox("Drawer1", lo, hi, "walnut", bev=0.03, seg=2, keep=True)   # moving part: not merged
        a.tube("Pull1", p0, p1, 0.03, 0.03, "brass")
    lib.finish()

Run: "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python gen_x.py
Writes out/<generator>/: <gen>.blend, <gen>.glb, <gen>.json (manifest),
<gen>.install.luau (Studio installer with the manifest embedded) and renders/overview_front|back.png
(committed, compressed by finish()). Review-only images go to review/<generator>/ (gitignored): for families
laid out in several rows, review/<generator>/rows/row_NN.png. finish() fails if an asset name is
already used by another family (library or misc). Held items: a.grip((x, y, z)) marks the hand position.
Then check with the 3d-modeling inspector:
  blender --background --factory-startup --python ~/.claude/skills/3d-modeling/scripts/inspect_glb.py -- <gen>.glb review/<gen>/inspect --unit 0.28 studs --ref 1.4

Rules the helpers enforce:
- Build each asset at the origin: standing on z = 0, front facing -Y, 1 unit = 1 stud.
- Colours only through palette swatches. Parts sharing a swatch are merged into one mesh per asset
  (<Asset>_<swatch>) unless keep=True (cleaning surfaces, lids, doors, drawers) or the role starts
  with "Clean" (cleaning surfaces are always kept).
- Smooth shading with edges sharper than 35 degrees kept crisp (style A).
"""

import glob
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

CORE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CORE)
from palette import PALETTE, REFLECTANCE  # noqa: E402

LIB_ROOT = os.path.dirname(CORE)
MISC_ROOT = os.path.join(LIB_ROOT, "misc")
# review/: every image that is only for checking (row renders, inspector sheets, test scenes, screenshots).
# Gitignored as a whole; delete it any time, builds recreate what they need.
REVIEW_ROOT = os.path.join(LIB_ROOT, "review")
R = math.radians
SHARP_ANGLE = 35
# Manifest format version. 2: grip, libraryRoot, buildHash. Bump when the manifest format changes.
LIBRARY_VERSION = 2


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def write_atomic(path, text):
    """Write via a temp file + rename, so a tool reading out/ mid-build never sees half a file."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)


def compress_renders(folder):
    """Shrink the committed renders right after they are written (tools/compress_images.py, needs uv +
    pillow). Blender's Python has no pillow, so it runs as a subprocess; if uv is missing it only warns."""
    tool = os.path.join(LIB_ROOT, "tools", "compress_images.py")
    try:
        subprocess.run(["uv", "run", "--no-project", "--with", "pillow", "python", tool, "--min-age", "0", folder],
                       check=True)
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"WARNING: renders not compressed ({e}); run: uv run --no-project --with pillow python "
              f"tools/compress_images.py {folder}")


def manifest_paths():
    """Every built manifest (out/<family>/<family>.json), library and misc."""
    found = []
    for out in (os.path.join(LIB_ROOT, "out"), os.path.join(MISC_ROOT, "out")):
        for path in glob.glob(os.path.join(out, "*", "*.json")):
            if os.path.splitext(os.path.basename(path))[0] == os.path.basename(os.path.dirname(path)):
                found.append(path)
    return sorted(found)


@contextmanager
def render_slot():
    """Hold one of AFB_RENDER_SLOTS (default 2) machine-wide render slots, so parallel family builds
    don't all render at once and run the GPU out of memory. The lock is freed if Blender dies."""
    try:
        import msvcrt
    except ImportError:  # not Windows: no limit
        yield
        return
    n = max(1, int(os.environ.get("AFB_RENDER_SLOTS", "2")))
    lockdir = os.path.join(tempfile.gettempdir(), "afb_render_slots")
    os.makedirs(lockdir, exist_ok=True)
    waited = False
    while True:
        for k in range(n):
            fh = open(os.path.join(lockdir, f"slot{k}"), "a+b")
            fh.seek(0)
            try:
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                fh.close()
                continue
            try:
                yield
            finally:
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                fh.close()
            return
        if not waited:
            print(f"waiting for a render slot ({n} in use; set AFB_RENDER_SLOTS to change)")
            waited = True
        time.sleep(2)


class Library:
    def __init__(self, generator, root=LIB_ROOT):
        # root: folder whose out/ gets the build; misc generators pass the misc/ folder.
        # Misc families install into ServerStorage.MiscLibrary, so they stay out of AssetLibrary.rbxm.
        self.generator = generator
        is_lib = os.path.normcase(os.path.abspath(root)) == os.path.normcase(os.path.abspath(LIB_ROOT))
        self.library_root = "AssetLibrary" if is_lib else "MiscLibrary"
        self.out = os.path.join(root, "out", generator)
        self.review = os.path.join(REVIEW_ROOT, generator)
        os.makedirs(os.path.join(self.out, "renders"), exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.mats = {}
        self.assets = []  # dicts: name, category, collision, objects, light, notes

    # ------------------------------------------------------------- materials
    def mat(self, swatch):
        if swatch not in PALETTE:
            raise KeyError(f"unknown swatch '{swatch}': add it to _core/palette.py")
        if swatch in self.mats:
            return self.mats[swatch]
        hexs, rough, metal, _rbx, alpha = PALETTE[swatch]
        m = bpy.data.materials.new(swatch)
        rgb = [srgb_to_lin(int(hexs[i:i + 2], 16) / 255) for i in (0, 2, 4)]
        m.diffuse_color = (*rgb, 1)
        m.roughness, m.metallic = rough, metal
        bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*rgb, 1)
            bsdf.inputs["Roughness"].default_value = rough
            bsdf.inputs["Metallic"].default_value = metal
            if rough >= 0.85:  # matte swatches (fabric, bark, leaves): no plastic sheen
                bsdf.inputs["Specular IOR Level"].default_value = 0.15
            if alpha:
                bsdf.inputs["Alpha"].default_value = 1 - alpha
            if PALETTE[swatch][3] == "Neon":
                bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
                bsdf.inputs["Emission Strength"].default_value = 3.0
        self.mats[swatch] = m
        return m

    # ------------------------------------------------------------- assets
    def asset(self, name, category, collision="Box", notes="", pivot="bottom"):
        """pivot: "bottom" (bottom centre) or "wall" (centre of the back face, back = +Y)."""
        if "_" in name:
            raise ValueError("asset names are PascalCase without underscores")
        if any(x["name"] == name for x in self.assets):
            raise ValueError(f"asset name '{name}' used twice in {self.generator}")
        a = Asset(self, name, category, collision, notes)
        a.rec["pivot"] = pivot
        return a

    def check_names(self):
        """Asset names are global: Place finds assets by name alone, and the installer replaces a same-named
        model. Fail the build if another family (library or misc) already ships one of these names."""
        mine = {a["name"] for a in self.assets}
        clashes = []
        for path in manifest_paths():
            if os.path.splitext(os.path.basename(path))[0] == self.generator:
                continue
            try:
                with open(path, encoding="utf-8") as fh:
                    other = json.load(fh)
            except (OSError, ValueError):
                print(f"WARNING: could not read {path} for the name check (being written?)")
                continue
            clashes += [f"{e['name']} (also in {other.get('generator', path)})"
                        for e in other.get("assets", []) if e["name"] in mine]
        if clashes:
            raise ValueError("asset names already used by another family, rename them: " + ", ".join(clashes))

    def layout_rows(self, gap):
        """Grid the assets for review: rows along +X, wrapping to a new row further back (+Y) so a big family
        still renders readably. Returns the rows (lists of asset records)."""
        sizes = []
        for a in self.assets:
            lo, hi = bbox(a["objects"])
            sizes.append((a, lo, hi))
        area = sum((hi.x - lo.x + gap) * (hi.y - lo.y + gap) for _a, lo, hi in sizes)
        row_len = max(20.0, math.sqrt(area) * 1.8)
        rows, cur, x = [], [], 0.0
        for item in sizes:
            w = item[2].x - item[1].x
            if cur and x + w > row_len:
                rows.append(cur)
                cur, x = [], 0.0
            cur.append(item)
            x += w + gap
        rows.append(cur)
        y_prev = None
        for row in rows:
            depth = max(hi.y - lo.y for _a, lo, hi in row)
            yc = 0.0 if y_prev is None else y_prev + gap * 2 + depth / 2
            x = 0.0
            for a, lo, hi in row:
                w = hi.x - lo.x
                shift = Vector((x + w / 2 - (lo.x + hi.x) / 2, yc - (lo.y + hi.y) / 2, -lo.z))
                for ob in a["objects"]:
                    ob.location += shift
                if a.get("grip") is not None:
                    a["grip"] = a["grip"] + shift
                x += w + gap
            y_prev = yc + depth / 2
        bpy.context.view_layer.update()
        return [[a for a, _lo, _hi in row] for row in rows]

    def finish(self, gap=2.5, render=True):
        self.check_names()
        rows = self.layout_rows(gap)
        manifest = {"generator": self.generator, "libraryVersion": LIBRARY_VERSION,
                    "libraryRoot": self.library_root,
                    "importName": f"_LibImport_{self.generator}", "assets": []}
        for a in self.assets:
            lo, hi = bbox(a["objects"])
            w = hi.x - lo.x
            parts = {}
            tris = 0
            for ob in a["objects"]:
                plo, phi = bbox([ob])
                sw = ob["swatch"]
                t = sum(len(p.vertices) - 2 for p in ob.data.polygons)
                tris += t
                hexs, _r, _m, rbx, alpha = PALETTE[sw]
                parts[ob.name] = {"swatch": sw, "color": hexs, "material": rbx, "transparency": alpha,
                                  "center": list((plo + phi) / 2), "tris": t, "collide": bool(ob.get("collide", True)),
                                  "doubleSided": bool(ob.get("double_sided", False)),
                                  "reflectance": REFLECTANCE.get(sw, 0)}
            entry = {"name": a["name"], "category": a["category"], "collision": a["collision"],
                     "size": list(hi - lo), "bottomCenter": [(lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z],
                     "tris": tris, "parts": parts, "notes": a["notes"]}
            if a.get("pivot", "bottom") != "bottom":
                entry["pivot"] = a["pivot"]
            if a["light"]:
                entry["light"] = a["light"]
            if a.get("grip") is not None:
                entry["grip"] = list(a["grip"])
            manifest["assets"].append(entry)
            print(f"ASSET {a['name']}: {tris} tris, size {w:.2f} x {hi.y - lo.y:.2f} x {hi.z - lo.z:.2f}, "
                  f"{len(parts)} meshes")

        # export: every library mesh, one GLB
        bpy.ops.object.select_all(action="DESELECT")
        meshes = [ob for a in self.assets for ob in a["objects"]]
        for ob in meshes:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        glb = os.path.join(self.out, f"{self.generator}.glb")
        bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_apply=True, export_lights=False,
                                  export_cameras=False)
        bpy.ops.object.select_all(action="DESELECT")
        # buildHash: which build a Studio install came from (installer sets the BuildHash attribute; UPLOADS.md
        # records it next to the upload ID)
        with open(glb, "rb") as fh:
            manifest["buildHash"] = hashlib.sha1(fh.read()).hexdigest()[:12]
        write_atomic(os.path.join(self.out, f"{self.generator}.json"), json.dumps(manifest, indent=1))
        write_installer(self, manifest)
        lo, hi = bbox(meshes)
        if render:
            with render_slot():
                self.render_overview(rows, lo, hi)
            compress_renders(os.path.join(self.out, "renders"))
        self.setup_viewport(lo, hi)
        bpy.context.preferences.filepaths.save_version = 0  # no .blend1 backup next to the output
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(self.out, f"{self.generator}.blend"))
        print("DONE", glb, "build", manifest["buildHash"])

    # ------------------------------------------------------------- review helpers
    def _floor_and_light(self, lo, hi):
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1,
                              size=max(20, (hi.x - lo.x) * 1.2, (hi.y - lo.y) * 1.2))
        me = bpy.data.meshes.new("ReviewFloor")
        bm.to_mesh(me)
        bm.free()
        fl = bpy.data.objects.new("ReviewFloor", me)
        fl.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, -0.003)
        m = bpy.data.materials.new("review_floor")
        m.diffuse_color = (0.68, 0.66, 0.62, 1)
        node = m.node_tree.nodes.get("Principled BSDF")
        node.inputs["Base Color"].default_value = (0.68, 0.66, 0.62, 1)
        me.materials.append(m)
        self.scene.collection.objects.link(fl)
        sun = bpy.data.objects.new("ReviewSun", bpy.data.lights.new("ReviewSun", "SUN"))
        sun.data.energy = 3.5
        sun.data.angle = R(8)
        sun.rotation_euler = Euler((R(48), R(8), R(-35)))
        self.scene.collection.objects.link(sun)
        world = bpy.data.worlds.new("World")
        self.scene.world = world
        bg = world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = (0.62, 0.66, 0.72, 1)
        bg.inputs["Strength"].default_value = 0.9

    def _frame(self, cam, lo, hi, d, fill=0.9):
        """Aim cam along -d at the box lo..hi, then move and lens-shift it until the box's corners fill
        `fill` of the frame, centred."""
        from bpy_extras.object_utils import world_to_camera_view
        corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
        target = (lo + hi) / 2
        aspect = self.scene.render.resolution_y / self.scene.render.resolution_x
        cam.data.lens = 35
        cam.data.shift_x = cam.data.shift_y = 0
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        dist = max((hi - lo).length, 4.0)
        for _ in range(8):
            cam.location = target + d.normalized() * dist
            bpy.context.view_layer.update()
            pts = [world_to_camera_view(self.scene, cam, c) for c in corners]
            if any(p.z <= 0 for p in pts):  # a corner behind the camera: back off
                dist *= 1.5
                continue
            xs, ys = [p.x for p in pts], [p.y for p in pts]
            cam.data.shift_x += ((min(xs) + max(xs)) / 2 - 0.5)
            cam.data.shift_y += ((min(ys) + max(ys)) / 2 - 0.5) * aspect
            extent = max(max(xs) - min(xs), max(ys) - min(ys))
            dist *= max(0.5, min(2.0, extent / fill))

    def _shoot(self, cam, objs, views, folder):
        """Render objs from each (name, direction) in views, framed on their bounds."""
        lo, hi = bbox(objs)
        for nm, d in views:
            self._frame(cam, lo, hi, d)
            self.scene.render.filepath = os.path.join(folder, nm + ".png")
            bpy.ops.render.render(write_still=True)

    def render_overview(self, rows, lo, hi):
        """renders/overview_front|back.png (committed): the whole family. With more than one row, also
        review/<generator>/rows/row_NN.png per row, other rows hidden, so every asset is big enough to check
        (review/ is gitignored)."""
        self._floor_and_light(lo, hi)
        cam = bpy.data.objects.new("ReviewCam", bpy.data.cameras.new("ReviewCam"))
        self.scene.collection.objects.link(cam)
        self.scene.camera = cam
        self.scene.render.engine = "BLENDER_EEVEE"
        self.scene.render.resolution_x, self.scene.render.resolution_y = 1600, 900
        meshes = [ob for a in self.assets for ob in a["objects"]]
        self._shoot(cam, meshes, (("overview_front", Vector((-0.35, -1.0, 0.45))),
                                  ("overview_back", Vector((0.35, 1.0, 0.5)))), os.path.join(self.out, "renders"))
        shutil.rmtree(os.path.join(self.out, "renders", "rows"), ignore_errors=True)  # old location
        rows_dir = os.path.join(self.review, "rows")
        shutil.rmtree(rows_dir, ignore_errors=True)
        if len(rows) < 2:
            return
        os.makedirs(rows_dir, exist_ok=True)
        for k, row in enumerate(rows, 1):
            objs = [ob for a in row for ob in a["objects"]]
            for ob in meshes:
                ob.hide_render = ob not in objs
            self._shoot(cam, objs, ((f"row_{k:02d}", Vector((-0.25, -1.0, 0.4))),), rows_dir)
        for ob in meshes:
            ob.hide_render = False

    def setup_viewport(self, lo, hi):
        for scr in bpy.data.screens:
            for area in scr.areas:
                if area.type == "VIEW_3D":
                    for sp in area.spaces:
                        if sp.type == "VIEW_3D":
                            sp.shading.type = "MATERIAL"
                            if sp.region_3d:
                                sp.region_3d.view_location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 1.5)
                                sp.region_3d.view_distance = max(12, (hi.x - lo.x) * 0.9, (hi.y - lo.y) * 1.2)
                                sp.region_3d.view_rotation = Euler((R(65), 0, R(-25))).to_quaternion()


class Asset:
    def __init__(self, lib, name, category, collision, notes):
        self.lib, self.name = lib, name
        self.col = bpy.data.collections.new(name)
        lib.scene.collection.children.link(self.col)
        self.rec = {"name": name, "category": category, "collision": collision, "objects": [], "light": None,
                    "notes": notes, "grip": None}
        self.parts = []

    def grip(self, pos):
        """Held items (weapons, tools): the hand's grip point, in final asset coordinates (studs, after any
        scaling). The pivot stays at the bottom centre; in Studio the Model gets a 'Grip' Attachment there
        (oriented like the pivot: LookVector = front) and a GripOffset attribute (grip in pivot space)."""
        self.rec["grip"] = Vector(pos)

    def __enter__(self):
        return self

    def __exit__(self, et, ev, tb):
        if et:
            return False
        self.rec["objects"] = merge_by_swatch(self)
        # kept parts are exported under their own name: two with one role end up as '<name>' and '<name>.001'
        dup = sorted(ob.name for ob in self.rec["objects"] if ob.name[-4:-3] == "." and ob.name[-3:].isdigit())
        if dup:
            raise ValueError(f"{self.name}: separate (keep=True) parts share a role, give each its own role "
                             f"(e.g. WheelFL, WheelFR): {', '.join(dup)}")
        self.lib.assets.append(self.rec)
        return False

    # ---------------------------------------------------------- shapes (prop-local coordinates)
    def _finish(self, role, bm, swatch, loc=(0, 0, 0), rot=(0, 0, 0), keep=False, smooth=True, recalc=True,
                sharp=SHARP_ANGLE, collide=True, normals=None, double_sided=False):
        """recalc=False keeps hand-wound normals; sharp=None smooths every edge (bark);
        collide=False makes the Roblox part non-colliding and non-queryable (leaves, grass);
        normals = one custom normal per bm vertex (foliage shading); double_sided sets MeshPart.DoubleSided."""
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        name = f"{self.name}_{role}"
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(self.lib.mat(swatch))
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
            if sharp is not None and normals is None:
                me.set_sharp_from_angle(angle=R(sharp))
        if normals is not None:
            me.normals_split_custom_set_from_vertices(normals)
        ob = bpy.data.objects.new(name, me)
        ob.location = loc
        ob.rotation_euler = rot
        ob["swatch"] = swatch
        ob["collide"] = bool(collide)
        ob["double_sided"] = bool(double_sided)
        ob["keep"] = bool(keep or role.startswith("Clean"))
        self.col.objects.link(ob)
        self.parts.append(ob)
        return ob

    def rbox(self, role, lo, hi, swatch, bev=0.0, seg=1, cuts=0, bulge=(0, 0, 0), rot=(0, 0, 0), keep=False,
             taper=None):
        """Box from corner lo to hi, chamfered/rounded edges (bev, seg), optional pillow bulge (needs cuts)
        and taper=(sx, sy) scaling the top face. Rotates about its own centre."""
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
        if taper:
            for v in bm.verts:
                t = (v.co.z + h.z) / (2 * h.z)
                v.co.x *= 1 + (taper[0] - 1) * t
                v.co.y *= 1 + (taper[1] - 1) * t
        return self._finish(role, bm, swatch, loc=(lo + hi) / 2, rot=rot, keep=keep)

    def lathe(self, role, prof, swatch, seg=32, loc=(0, 0, 0), rot=(0, 0, 0), closed=False, keep=False,
              smooth=True):
        """Revolve a (radius, z) profile around local Z. Start and end at r = 0 for a solid, or closed=True
        for a ring section (lamp shade, pot wall)."""
        bm = bmesh.new()
        vs = [bm.verts.new((r, 0, z)) for r, z in prof]
        es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
        if closed:
            es.append(bm.edges.new((vs[-1], vs[0])))
        bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau, steps=seg,
                       use_merge=True)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        return self._finish(role, bm, swatch, loc=loc, rot=rot, keep=keep, smooth=smooth)

    def tube(self, role, p0, p1, r0, r1, swatch, seg=12, cap_round=0.0, keep=False):
        """Tapered rod from p0 to p1; cap_round > 0 rounds both ends."""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        prof = [(0, 0), (r0, 0), (r1, L), (0, L)]
        if cap_round:
            prof = ([(0, -cap_round * r0)] +
                    [(r0 * math.sin(a), -cap_round * r0 * math.cos(a)) for a in (R(35), R(70))] +
                    [(r0, 0), (r1, L)] +
                    [(r1 * math.sin(a), L + cap_round * r1 * math.cos(a)) for a in (R(70), R(35))] +
                    [(0, L + cap_round * r1)])
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        return self.lathe(role, prof, swatch, seg=seg, loc=p0, rot=q.to_euler(), keep=keep)

    def sweep(self, role, pts, r, swatch, res=10, keep=False):
        """Round rod along a smooth curve through pts."""
        cu = bpy.data.curves.new(role + "_crv", "CURVE")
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
        tmp = bpy.data.objects.new(role + "_tmp", cu)
        self.lib.scene.collection.objects.link(tmp)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
        bpy.data.objects.remove(tmp)
        bpy.data.curves.remove(cu)
        bm = bmesh.new()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        return self._finish(role, bm, swatch, keep=keep)

    # Rooms are small with pale walls: a few lights at 1.0 washed the Suburban House out to white (user, 2026-12-14).
    # Indoor lights stay at or under 0.45; only outdoor lights (street lamp) may go up to 0.6.
    MAX_LIGHT_BRIGHTNESS = 0.6

    def light(self, role, kind="PointLight", brightness=0.3, range_=10, color="FFE2B8", shadows=False):
        """A Roblox light added to part <role> (after merging, the part holding that role's swatch)."""
        brightness = min(brightness, self.MAX_LIGHT_BRIGHTNESS)
        self.rec["light"] = {"role": role, "kind": kind, "brightness": brightness, "range": range_, "color": color,
                             "shadows": shadows}


# ------------------------------------------------------------------ profiles
def smooth_profile(pts, per_seg=4):
    """Catmull-Rom through (r, z) control points: a round, kink-free lathe profile. The first and last
    points are kept exactly (put r = 0 there to close the solid)."""
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(per_seg):
            t = k / per_seg
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


# ------------------------------------------------------------------ merge / bounds
def bbox(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for ob in objs:
        mw = ob.matrix_world
        for v in ob.data.vertices:
            w = mw @ v.co
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def merge_by_swatch(asset):
    bpy.context.view_layer.update()
    groups = {}
    keep = []
    for ob in asset.parts:
        (keep if ob["keep"] else groups.setdefault(ob["swatch"], [])).append(ob)
    light_role = asset.rec["light"]["role"] if asset.rec["light"] else None
    out = list(keep)
    for sw, obs in groups.items():
        target_name = f"{asset.name}_{sw}"
        if light_role and any(o.name == f"{asset.name}_{light_role}" for o in obs):
            asset.rec["light"]["part"] = target_name
        if len(obs) > 1:
            with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs,
                                           selected_objects=obs):
                bpy.ops.object.join()
        ob = obs[0]
        ob.name = ob.data.name = target_name
        out.append(ob)
    if light_role and "part" not in asset.rec["light"]:
        asset.rec["light"]["part"] = f"{asset.name}_{light_role}"
    # bake transforms so every exported mesh sits in asset space with an identity transform
    for ob in out:
        ob.data.transform(ob.matrix_world)
        ob.matrix_world = Matrix.Identity(4)
    return out


# ------------------------------------------------------------------ Studio installer
def write_installer(lib, manifest):
    """One-line Studio call to the InstallAsset ModuleScript (source: _core/install_asset.luau)."""
    code = ("return require(game.ServerStorage.AssetLibraryTools.InstallAsset:Clone())([==["
            + json.dumps(manifest, separators=(",", ":")) + "]==])\n")
    write_atomic(os.path.join(lib.out, f"{lib.generator}.install.luau"), code)
    # Big manifests do not fit in one execute_luau call: also write numbered parts. Run part1..N in order;
    # each stores a piece in a StringValue, the last one joins them and runs the installer.
    js = json.dumps(manifest, separators=(",", ":"))
    size = 30000
    pieces = [js[i:i + size] for i in range(0, len(js), size)]
    for old in os.listdir(lib.out):
        if old.startswith(f"{lib.generator}.install.part"):
            os.remove(os.path.join(lib.out, old))
    if len(pieces) > 1:
        n = len(pieces)
        for k, piece in enumerate(pieces, 1):
            lines = ["local tools = game.ServerStorage.AssetLibraryTools",
                     f"local f = tools:FindFirstChild(\"_Pending_{lib.generator}\")",
                     "if not f then f = Instance.new(\"Folder\"); "
                     f"f.Name = \"_Pending_{lib.generator}\"; f.Parent = tools end",
                     f"local v = Instance.new(\"StringValue\"); v.Name = \"{k:03d}\"; "
                     f"v.Value = [==[{piece}]==]; v.Parent = f"]
            if k == n:
                lines += ["local parts = f:GetChildren()",
                          "table.sort(parts, function(a, b) return a.Name < b.Name end)",
                          f"assert(#parts == {n}, \"missing parts: \" .. #parts .. \"/{n}\")",
                          "local s = {}",
                          "for _, p in parts do table.insert(s, p.Value) end",
                          "f:Destroy()",
                          "return require(tools.InstallAsset:Clone())(table.concat(s))"]
            else:
                lines.append(f"return \"stored part {k}/{n}\"")
            with open(os.path.join(lib.out, f"{lib.generator}.install.part{k}.luau"), "w", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
