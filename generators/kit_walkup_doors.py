"""Apt 3F (prewar NYC walk-up): doors and windows that sit INSIDE the kit_walkup wall openings.

Category "WalkupOpenings". Scale 1.5 studs/ft (Apt 3F). Copies the structure of kit_openings.py (opening space,
kept Frame / Leaf / sash meshes, `_Clean` glass), but every unit here is frame + leaf only: the casings, the window
stool and the reveal plaster belong to the kit_walkup wall pieces.

Brief
- Seen at arm's length inside a cramped, worn renter apartment and its corridor. Old, many coats of paint, nothing
  new or designer: chocolate-brown painted steel entry doors in steel frames on marble saddles, cream 5-panel wood
  doors with crystal knobs, white louvred bifolds, a grey steel compactor-closet door, 2-over-2 painted sash windows
  (white gone cream) and a black folding scissor gate on the fire-escape window.
- Opening space: x along the wall (opening centred on x = 0), y across the wall (wall centre line y = 0; -Y = front:
  corridor side for the entry / chute doors, exterior for windows, room side for interior doors and closets),
  z up from the bottom of the opening (floor top for doors, sill for windows). The library re-pivots each asset to
  its bbox bottom centre; every manifest note gives the opening pivot relative to the asset pivot.
- Openings (studs): entry 4.5 x 10 in a 1.5 wall; bedroom 4.0 x 10 and bath 3.5 x 10 in 1.0 walls; coat closet 3.0 x
  10, bedroom closet 9.0 x 10, compactor closet 3.0 x 10 (1.0 walls); windows 5.25 / 6.0 x 6.75 in a 1.5 wall.
- Parts: `<Asset>_Frame` (jambs, head, stops; collides), `<Asset>_Leaf` + hardware groups that move with it,
  `<Asset>_SashUpper` / `_SashLower`, `<Asset>_CleanGlassUpper` / `_CleanGlassLower` (one pane mesh per sash, the
  squeegee target), bifold `_PanelA1..` per panel, gate `_Gate` (the folding lattice).
- Budget: <= 2,500 tris per unit (entry door <= 3,500, the 4-panel bifold <= 3,000).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402

CAT = "WalkupOpenings"
SCALE_NOTE = "1.5 studs/ft (Apt 3F)."

PALETTE.update({
    "wkd_door_brown": ("5A3A2A", 0.4, 0.0, "SmoothPlastic", 0),     # painted steel entry door
    "wkd_frame_brown": ("4A2F22", 0.42, 0.0, "SmoothPlastic", 0),   # its steel frame, a coat darker
    "wkd_marble": ("E4E0D6", 0.25, 0.0, "SmoothPlastic", 0),        # marble saddle
    "wkd_paint_cream": ("E8DEC6", 0.45, 0.0, "SmoothPlastic", 0),   # many coats on old wood doors
    "wkd_crystal": ("DCE7E6", 0.05, 0.0, "Glass", 0.3),             # glass door knob
    "wkd_bifold_white": ("EDE9DD", 0.45, 0.0, "SmoothPlastic", 0),
    "wkd_steel_grey": ("858B90", 0.45, 0.0, "SmoothPlastic", 0),    # painted steel service door
    "wkd_label_black": ("1F2022", 0.5, 0.0, "SmoothPlastic", 0),
    "wkd_label_white": ("E8E4D8", 0.6, 0.0, "SmoothPlastic", 0),
    "wkd_sash_white": ("ECE4CF", 0.45, 0.0, "SmoothPlastic", 0),    # white paint gone cream
    "wkd_cord": ("B6A47F", 0.9, 0.0, "SmoothPlastic", 0),           # sash cord
    "wkd_gate_black": ("252527", 0.5, 0.0, "SmoothPlastic", 0),     # painted steel gate
})

TO_NY = (R(90), 0, 0)     # lathe +Z -> -Y
TO_PY = (R(-90), 0, 0)    # lathe +Z -> +Y
TO_PX = (0, R(90), 0)     # lathe +Z -> +X
TO_NX = (0, R(-90), 0)


# ------------------------------------------------------------------ builder
class Unit:
    """Shapes in opening space. grp=None: loose part, merged per swatch. grp="Frame" / "Leaf"...: kept parts joined
    into one <Asset>_<grp> mesh (one swatch per group)."""

    def __init__(self, a):
        self.a = a
        self.groups = {}
        self.n = 0

    def _role(self, role, grp):
        self.n += 1
        if grp:
            return grp if grp not in self.groups else f"{grp}x{self.n}"
        return role if role.startswith("Clean") else f"{role}{self.n}"

    def _put(self, ob, grp):
        ob["collide"] = False
        if grp:
            g = self.groups.setdefault(grp, [])
            if g and g[0]["swatch"] != ob["swatch"]:
                raise ValueError(f"{self.a.name}: group {grp} mixes {g[0]['swatch']} and {ob['swatch']}")
            g.append(ob)
        return ob

    def box(self, role, lo, hi, sw, bev=0.03, grp=None, seg=1, rot=(0, 0, 0)):
        ob = self.a.rbox(self._role(role, grp), lo, hi, sw, bev=bev, seg=seg, keep=bool(grp), rot=rot)
        return self._put(ob, grp)

    def lathe(self, role, prof, sw, loc, rot, grp=None, seg=12):
        ob = self.a.lathe(self._role(role, grp), prof, sw, seg=seg, loc=loc, rot=rot, keep=bool(grp))
        return self._put(ob, grp)

    def tube(self, role, p0, p1, r, sw, grp=None, seg=8, cap=0.6):
        ob = self.a.tube(self._role(role, grp), p0, p1, r, r, sw, seg=seg, cap_round=cap, keep=bool(grp))
        return self._put(ob, grp)

    def sweep(self, role, pts, r, sw, grp=None):
        ob = self.a.sweep(self._role(role, grp), pts, r, sw, res=4, keep=bool(grp))
        return self._put(ob, grp)

    def strap(self, role, p0, p1, w, y0, y1, sw, grp=None, bev=0.0):
        """Flat bar in the XZ plane from p0 = (x, z) to p1, width w, between y0 and y1."""
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        cx, cz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        return self.box(role, (cx - L / 2, y0, cz - w / 2), (cx + L / 2, y1, cz + w / 2), sw, bev=bev, grp=grp,
                        rot=(0, -math.atan2(dz, dx), 0))

    def prism_yz(self, role, pts, x0, x1, sw, bev=0.03, grp=None):
        """Polygon in the YZ plane, extruded from x0 to x1, chamfered."""
        bm = bmesh.new()
        f = [bm.verts.new((x0, y, z)) for y, z in pts]
        b = [bm.verts.new((x1, y, z)) for y, z in pts]
        bm.faces.new(f)
        bm.faces.new(b[::-1])
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((f[i], f[j], b[j], b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
        ob = self.a._finish(self._role(role, grp), bm, sw, keep=bool(grp))
        return self._put(ob, grp)

    def done(self, collide_groups=("Frame",)):
        for g, obs in self.groups.items():
            for o in obs:
                o["collide"] = g in collide_groups
            if len(obs) > 1:
                gone = {id(o) for o in obs[1:]}
                self.a.parts = [p for p in self.a.parts if id(p) not in gone]
                with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs,
                                               selected_objects=obs):
                    bpy.ops.object.join()
        bpy.context.view_layer.update()
        lo, hi = bbox(self.a.parts)
        d = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
        return (f"Opening pivot (bottom centre of the opening, on the wall centre line) = asset pivot + Blender "
                f"({d.x:+.2f}, {d.y:+.2f}, {d.z:+.2f}) = Roblox model-local ({-d.x:+.2f}, {d.z:+.2f}, {d.y:+.2f}) "
                f"(local -Z = LookVector = front).")


def knob_prof():
    return [(0, 0), (0.13, 0), (0.13, 0.03), (0.08, 0.055), (0.045, 0.08), (0.04, 0.14), (0.08, 0.17),
            (0.11, 0.22), (0.106, 0.27), (0.06, 0.3), (0, 0.31)]


def rose_prof(r=0.12, h=0.045):
    return [(0, 0), (r, 0), (r, h * 0.6), (r * 0.75, h), (0, h)]


def frame_box(u, W, H, T, jt, sw, stop=None, z_stop=0.0, head=True):
    """Jambs + head across the full wall depth, optional stop band (ya, yb) on both jambs and the head."""
    h = T / 2
    x0, x1 = -W / 2, W / 2
    u.box("Jamb", (x0, -h, 0), (x0 + jt, h, H), sw, bev=0.025, grp="Frame")
    u.box("Jamb", (x1 - jt, -h, 0), (x1, h, H), sw, bev=0.025, grp="Frame")
    if head:
        u.box("Head", (x0 + jt - 0.02, -h, H - jt), (x1 - jt + 0.02, h, H), sw, bev=0.025, grp="Frame")
    if stop:
        ya, yb = stop
        cx0, cx1 = x0 + jt, x1 - jt
        u.box("Stop", (cx0 - 0.02, ya, z_stop), (cx0 + 0.09, yb, H - jt + 0.02), sw, bev=0.02, grp="Frame")
        u.box("Stop", (cx1 - 0.09, ya, z_stop), (cx1 + 0.02, yb, H - jt + 0.02), sw, bev=0.02, grp="Frame")
        u.box("Stop", (cx0 + 0.07, ya, H - jt - 0.09), (cx1 - 0.07, yb, H - jt + 0.02), sw, bev=0.02, grp="Frame")


def butt_hinges(u, x, y, zs, sw, length=0.5, ball=True):
    """Butt hinge knuckles on the hinge edge (barrel centre x, y), with ball finials."""
    for z in zs:
        u.tube("Hinge", (x, y, z), (x, y, z + length), 0.04, sw, seg=8, cap=0)
        u.box("HingeLeaf", (x - 0.15, y - 0.012, z + 0.02), (x + 0.15, y + 0.012, z + length - 0.02), sw, bev=0)
        if ball:
            for zz, s in ((z + length, 1), (z, -1)):
                u.lathe("Finial", [(0, 0), (0.035, 0), (0.045, 0.03 * s), (0.03, 0.06 * s), (0, 0.065 * s)]
                        if s > 0 else [(0, -0.065), (0.03, -0.06), (0.045, -0.03), (0.035, 0), (0, 0)],
                        sw, (x, y, zz), (0, 0, 0), seg=8)


# segment glyphs on a 3 x 5 cell grid: (col0, row0, col1, row1) bars, rows from the bottom
GLYPHS = {
    # clipped corners + split spine so the 3 reads round (a square 3 reads as a backwards E)
    "3": [(0, 4, 1.3, 4), (0.7, 2, 1.3, 2), (0, 0, 1.3, 0), (2, 2.7, 2, 3.3), (2, 0.7, 2, 1.3),
          (1.65, 3.65, 1.65, 3.65), (1.65, 2.35, 1.65, 2.35), (1.65, 1.65, 1.65, 1.65), (1.65, 0.35, 1.65, 0.35)],
    "F": [(0, 0, 0, 4), (0, 4, 2, 4), (0, 2, 1.4, 2)],
    "C": [(0, 0, 0, 4), (0, 4, 2, 4), (0, 0, 2, 0)],
    "O": [(0, 0, 0, 4), (2, 0, 2, 4), (0, 4, 2, 4), (0, 0, 2, 0)],
    "M": [(0, 0, 0, 4), (2, 0, 2, 4), (1, 2, 1, 4), (0, 4, 2, 4)],
    "P": [(0, 0, 0, 4), (0, 4, 2, 4), (2, 2, 2, 4), (0, 2, 2, 2)],
    "A": [(0, 0, 0, 4), (2, 0, 2, 4), (0, 4, 2, 4), (0, 2, 2, 2)],
    "T": [(0, 4, 2, 4), (1, 0, 1, 4)],
    "R": [(0, 0, 0, 4), (0, 4, 2, 4), (2, 2, 2, 4), (0, 2, 2, 2), (1.5, 0, 1.5, 2)],
    "#": [(0, 0, 2, 4)],          # blank raised block (neighbour doors: number not readable)
}


def glyph(u, ch, cx, cz, y0, y1, sw, grp, w=0.15, hgt=0.25, t=0.035, bev=0.006):
    sx, sz = w / 2, hgt / 4
    for c0, r0, c1, r1 in GLYPHS[ch]:
        xa, xb = cx - w / 2 + c0 * sx - t / 2, cx - w / 2 + c1 * sx + t / 2
        za, zb = cz - hgt / 2 + r0 * sz - t / 2, cz - hgt / 2 + r1 * sz + t / 2
        u.box("Glyph", (xa, y0, za), (xb, y1, zb), sw, bev=bev, grp=grp)


# ------------------------------------------------------------------ entry door
def entry_door(lib, name, police=True):
    W, H, T = 4.5, 10.0, 1.5
    h, jt = T / 2, 0.22
    with lib.asset(name, category=CAT, collision="PreciseConvexDecomposition") as a:
        u = Unit(a)
        stop = (-0.62, -0.42)
        frame_box(u, W, H, T, jt, "wkd_frame_brown", stop=stop, z_stop=0.1)
        # marble saddle between the jambs, chamfered both long edges
        u.box("Saddle", (-W / 2 + jt - 0.01, -h, 0), (W / 2 - jt + 0.01, h, 0.1), "wkd_marble", bev=0.035)
        lx0, lx1 = -W / 2 + jt + 0.025, W / 2 - jt - 0.025
        ly0, ly1 = -0.425, -0.185
        lz0, lz1 = 0.13, H - jt - 0.03
        # flush steel slab; a hemmed edge band reads as the steel skin wrapping the core
        u.box("Slab", (lx0, ly0, lz0), (lx1, ly1, lz1), "wkd_door_brown", bev=0.035, grp="Leaf")
        for yy0, yy1 in ((ly0 - 0.012, ly0 + 0.01), (ly1 - 0.01, ly1 + 0.012)):
            # two shallow stamped panels per face (old NYC steel doors), upper tall, lower short
            for za, zb in ((5.3, 9.0), (1.5, 4.0)):
                u.box("Stamp", (lx0 + 0.45, yy0, za), (lx1 - 0.45, yy1, zb), "wkd_door_brown", bev=0.012,
                      grp="Leaf")
        # --- corridor face (-Y): kick plate, knob, deadbolt cylinder, peephole, number plate
        ef = ly0 - 0.012                         # stamped panel face
        u.box("Kick", (lx0 + 0.08, ly0 - 0.03, lz0 + 0.1), (lx1 - 0.08, ly0 + 0.005, lz0 + 1.25), "brass",
              bev=0.012, grp="LeafHardware")
        kx, kz, dz = lx0 + 0.36, 4.5, 5.55
        for yy, rot, sgn in ((ly0 + 0.005, TO_NY, -1), (ly1 - 0.005, TO_PY, 1)):
            u.lathe("Rose", rose_prof(0.13, 0.05), "brass", (kx, yy, kz), rot, grp="LeafHardware", seg=12)
            u.lathe("Knob", knob_prof(), "brass", (kx, yy, kz), rot, grp="LeafHardware", seg=12)
            u.lathe("Bolt", [(0, 0), (0.12, 0), (0.12, 0.03), (0.09, 0.06), (0.075, 0.08), (0.075, 0.13),
                             (0, 0.13)], "brass", (kx, yy, dz), rot, grp="LeafHardware", seg=12)
        u.box("Turn", (kx - 0.025, ly1 + 0.12, dz - 0.1), (kx + 0.025, ly1 + 0.19, dz + 0.1), "brass", bev=0,
              grp="LeafHardware")
        u.box("KeySlot", (kx - 0.012, ly0 - 0.135, dz - 0.05), (kx + 0.012, ly0 - 0.1, dz + 0.05), "black", bev=0,
              grp="LeafBlack")
        u.lathe("Peep", [(0, 0), (0.07, 0), (0.07, 0.02), (0.05, 0.05), (0.03, 0.06), (0, 0.06)], "brass",
                (0, ef + 0.005, 7.25), TO_NY, grp="LeafHardware", seg=10)
        u.lathe("PeepIn", [(0, 0), (0.08, 0), (0.08, 0.03), (0.06, 0.05), (0, 0.05)], "brass",
                (0, ly1 + 0.007, 7.25), TO_PY, grp="LeafHardware", seg=10)
        pz = 8.1
        u.box("NumPlate", (-0.3, ef - 0.03, pz - 0.22), (0.3, ef + 0.005, pz + 0.22), "brass", bev=0.02,
              grp="LeafHardware")
        chars = "3F" if police else "##"
        for k, ch in enumerate(chars):
            glyph(u, ch, -0.11 + 0.22 * k, pz, ef - 0.055, ef - 0.025, "wkd_label_black", "LeafNumber")
        # --- inside face (+Y): chain guard track, door closer
        u.box("ChainTrack", (-1.55, ly1 - 0.005, 6.35), (-0.95, ly1 + 0.05, 6.47), "brass", bev=0.012,
              grp="LeafHardware")
        u.box("ChainSlot", (-1.5, ly1 + 0.045, 6.395), (-1.0, ly1 + 0.06, 6.425), "black", bev=0,
              grp="LeafBlack")
        # closer body + parallel arm to a shoe under the head (painted over, same brown)
        u.box("Closer", (0.55, ly1 - 0.01, 8.85), (1.75, ly1 + 0.22, 9.3), "wkd_door_brown", bev=0.06, seg=2,
              grp="Leaf")
        u.tube("Spindle", (0.75, ly1 + 0.1, 9.28), (0.75, ly1 + 0.1, 9.42), 0.035, "wkd_door_brown", grp="Leaf",
               cap=0)
        u.strap("Arm", (0.75, 9.4), (0.15, 9.45), 0.07, ly1 + 0.06, ly1 + 0.13, "wkd_door_brown", grp="Leaf",
                bev=0.01)
        u.tube("Arm2", (0.15, ly1 + 0.1, 9.45), (0.2, 0.42, 9.6), 0.035, "wkd_door_brown", grp="Leaf", cap=0.5)
        u.box("Shoe", (0.08, 0.32, 9.58), (0.36, 0.56, H - jt + 0.01), "wkd_frame_brown", bev=0.02)
        # chain: anchor on the latch jamb soffit, links hanging loose down the jamb (unhooked), knob at the end,
        # so it reads right with the leaf open or shut
        ax = -W / 2 + jt
        u.box("ChainAnchor", (ax - 0.01, 0.05, 6.27), (ax + 0.035, 0.33, 6.55), "brass", bev=0.01)
        p0, p1 = Vector((ax + 0.045, 0.19, 6.3)), Vector((ax + 0.045, 0.19, 5.55))
        n = 9
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            q0 = p0.lerp(p1, t0)
            q1 = p0.lerp(p1, t1)
            d = q1 - q0
            c = (q0 + q1) / 2
            L = d.length + 0.04
            yaw = math.atan2(d.y, d.x)
            pitch = math.atan2(d.z, math.hypot(d.x, d.y))
            # alternate link planes, flat links reading as a chain
            ww, tt = (0.045, 0.014) if i % 2 else (0.014, 0.045)
            ob = a.rbox(f"Link{i}", (c.x - L / 2, c.y - ww / 2, c.z - tt / 2), (c.x + L / 2, c.y + ww / 2, c.z + tt / 2),
                        "brass", bev=0, rot=(0, -pitch, yaw))
            u._put(ob, None)
        u.lathe("ChainKnob", [(0, 0), (0.035, 0), (0.035, 0.05), (0.05, 0.07), (0.04, 0.1), (0, 0.105)], "brass",
                (ax + 0.045, 0.19, 5.56), (math.pi, 0, 0), seg=8)
        # hinges on the inside face, hinge edge +X; the leaf swings in (+Y)
        hx = lx1 + 0.02
        butt_hinges(u, hx, ly1 + 0.012, (0.9, 4.6, 8.4), "wkd_frame_brown", length=0.55)
        notes_bar = ""
        if police:
            # police lock: lock box on the leaf, diagonal bar into a floor plate socket (bar kept separate)
            u.box("LockBox", (-0.28, ly1 - 0.01, 3.62), (0.28, ly1 + 0.17, 4.42), "steel_dk", bev=0.04, seg=2,
                  grp="LeafPoliceLock")
            u.lathe("LockCyl", rose_prof(0.09, 0.05), "steel_dk", (0, ly0 + 0.005, 4.0), TO_NY, seg=10,
                    grp="LeafPoliceLock")
            u.box("BarCollar", (-0.12, ly1 + 0.12, 3.82), (0.12, ly1 + 0.3, 4.08), "steel_dk", bev=0.03,
                  grp="LeafPoliceLock")
            top = Vector((0, ly1 + 0.2, 3.95))
            foot = Vector((0, 3.0, 0.13))
            u.tube("Bar", top, foot, 0.055, "steel", grp="PoliceBar", seg=8, cap=0.5)
            u.box("FloorPlate", (-0.3, 2.68, 0), (0.3, 3.32, 0.05), "steel_dk", bev=0.02)
            u.lathe("Socket", [(0, 0), (0.12, 0), (0.12, 0.05), (0.1, 0.13), (0, 0.13)], "steel_dk",
                    (0, 3.02, 0.04), (0, 0, 0), seg=10)
            for sx in (-0.2, 0.2):
                for sy in (2.78, 3.22):
                    u.lathe("Screw", rose_prof(0.03, 0.02), "steel_dk", (sx, sy, 0.045), (0, 0, 0), seg=6)
            notes_bar = (f" Inside: {name}_LeafPoliceLock (lock box, moves with the leaf) and {name}_PoliceBar (steel "
                         f"bar from the lock box down to a floor-plate socket 3.0 into the room; separate so the game can "
                         f"hide or swing it before the leaf opens). The floor plate is fixed.")
        off = u.done()
        a.rec["notes"] = (
            f"Prewar walk-up apartment entry door for a 4.5 x 10 opening in a 1.5 wall. -Y = corridor. Painted "
            f"chocolate-brown steel leaf {name}_Leaf (stamped panels, door closer) closed against the frame stops on "
            f"the corridor side, swings in (+Y); {name}_LeafHardware (brass knob, deadbolt, peephole, number plate, "
            f"kick plate, chain track) and {name}_LeafNumber "
            f"({'3F glyphs' if police else 'blank raised glyph blocks'}) move with it. Hinge line (opening space): "
            f"x = {hx:.3f}, y = {ly1 + 0.012:.3f}, vertical. Chain hangs unhooked from the latch-jamb soffit (fixed). "
            f"Marble saddle 0.1 tall.{notes_bar} Frame collides; leaf and hardware do not. "
            f"{'Apartment 3F (inside seen).' if police else 'Neighbour doors 3A-3D: only the corridor side is seen.'} "
            f"{SCALE_NOTE} {off}")


# ------------------------------------------------------------------ 5-panel interior doors
def five_panel_door(lib, name, W, saddle=False):
    H, T = 10.0, 1.0
    h, jt = T / 2, 0.12
    sw = "wkd_paint_cream"
    with lib.asset(name, category=CAT, collision="PreciseConvexDecomposition") as a:
        u = Unit(a)
        ly0, ly1 = -0.43, -0.215                 # leaf on the -Y side of the stops, swings toward -Y
        z_floor = 0.08 if saddle else 0.0
        frame_box(u, W, H, T, jt, sw, stop=(-0.22, -0.09), z_stop=z_floor)
        if saddle:
            u.box("Saddle", (-W / 2 + jt - 0.01, -h, 0), (W / 2 - jt + 0.01, h, 0.08), "wkd_marble", bev=0.03)
        lx0, lx1 = -W / 2 + jt + 0.025, W / 2 - jt - 0.025
        lz0, lz1 = z_floor + 0.05, H - jt - 0.025
        st, top, bot, mid = 0.55, 0.55, 1.05, 0.42
        u.box("LStile", (lx0, ly0, lz0), (lx0 + st, ly1, lz1), sw, bev=0.045, grp="Leaf")
        u.box("LStile", (lx1 - st, ly0, lz0), (lx1, ly1, lz1), sw, bev=0.045, grp="Leaf")
        ph = (lz1 - lz0 - top - bot - 4 * mid) / 5
        rails = [(lz0, lz0 + bot)]
        z = lz0 + bot
        for k in range(4):
            z += ph
            rails.append((z, z + mid))
            z += mid
        rails.append((lz1 - top, lz1))
        for za, zb in rails:
            u.box("LRail", (lx0 + st - 0.03, ly0, za), (lx1 - st + 0.03, ly1, zb), sw, bev=0.045, grp="Leaf")
        yc = (ly0 + ly1) / 2
        for (_, za), (zb, _) in zip(rails[:-1], rails[1:]):
            # recessed flat panel with a rounded sticking bead (a thin frame proud of the panel) both faces
            u.box("LPanel", (lx0 + st - 0.03, yc - 0.04, za - 0.03), (lx1 - st + 0.03, yc + 0.04, zb + 0.03), sw,
                  bev=0.015, grp="Leaf")
            for s in (-1, 1):
                ya, yb = (ly0 + 0.02, yc - 0.03) if s < 0 else (yc + 0.03, ly1 - 0.02)
                bx0, bx1, bz0, bz1 = lx0 + st - 0.005, lx1 - st + 0.005, za - 0.005, zb + 0.005
                b = 0.06
                u.box("Bead", (bx0, ya, bz0), (bx1, yb, bz0 + b), sw, bev=0, grp="Leaf")
                u.box("Bead", (bx0, ya, bz1 - b), (bx1, yb, bz1), sw, bev=0, grp="Leaf")
                u.box("Bead", (bx0, ya, bz0), (bx0 + b, yb, bz1), sw, bev=0, grp="Leaf")
                u.box("Bead", (bx1 - b, ya, bz0), (bx1, yb, bz1), sw, bev=0, grp="Leaf")
        # mortise lockset on the -X (latch) stile: escutcheon plates, brass rose + shank, crystal knob, keyhole
        kx, kz = lx0 + 0.3, 4.5
        for yy, rot in ((ly0, TO_NY), (ly1, TO_PY)):
            sgn = -1 if yy < 0 and yy == ly0 else 1
            y0, y1 = (yy - 0.025, yy + 0.005) if sgn < 0 else (yy - 0.005, yy + 0.025)
            u.box("Escutcheon", (kx - 0.1, y0, kz - 0.72), (kx + 0.1, y1, kz + 0.18), "brass", bev=0.02,
                  grp="LeafHardware")
            yk = yy + sgn * 0.02
            u.lathe("Rose", rose_prof(0.085, 0.05), "brass", (kx, yk, kz), rot, grp="LeafHardware", seg=10)
            u.tube("Shank", (kx, yk, kz), (kx, yk + sgn * 0.13, kz), 0.032, "brass", grp="LeafHardware", cap=0)
            u.lathe("Crystal", [(0, 0), (0.05, 0), (0.1, 0.04), (0.13, 0.09), (0.13, 0.13), (0.1, 0.17),
                                (0, 0.18)], "wkd_crystal", (kx, yk + sgn * 0.12, kz), rot, grp="LeafKnob", seg=8)
            ky = (y0 - 0.008, y0 + 0.01) if sgn < 0 else (y1 - 0.01, y1 + 0.008)
            u.box("Keyhole", (kx - 0.02, ky[0], kz - 0.52), (kx + 0.02, ky[1], kz - 0.42), "black", bev=0,
                  grp="LeafBlack")
            u.lathe("KeyholeTop", [(0, 0), (0.035, 0), (0.035, 0.018), (0, 0.018)], "black",
                    (kx, y0 + 0.01 if sgn < 0 else y1 - 0.01, kz - 0.4), rot, grp="LeafBlack", seg=8)
        u.box("Faceplate", (lx0 - 0.01, ly0 + 0.05, kz - 0.75), (lx0 + 0.005, ly1 - 0.05, kz + 0.25), "brass",
              bev=0.005, grp="LeafHardware")
        hx = lx1 + 0.015
        butt_hinges(u, hx, ly0 - 0.012, (1.1, 8.0), sw, length=0.55)   # painted over with the door
        off = u.done()
        a.rec["notes"] = (
            f"Old wood 5-panel interior door for a {W:g} x 10 opening in a 1.0 wall"
            f"{' (bath: marble saddle 0.08 tall)' if saddle else ''}. Thick cream paint, recessed panels with a "
            f"rounded bead. Leaf {name}_Leaf closed against the stops, swings toward -Y; {name}_LeafHardware (brass "
            f"mortise escutcheons, roses, faceplate) and {name}_LeafKnob (faceted crystal knobs, Glass) move with it. "
            f"Hinge line (opening space): x = {hx:.3f}, y = {ly0 - 0.012:.3f}, vertical; rotate the unit 180 deg to "
            f"swing the other way, mirror X for a left-hand door. Knob 4.5 above the floor. Frame (jambs, head, "
            f"stops, painted cream) collides; leaf and hardware do not. {SCALE_NOTE} {off}")


# ------------------------------------------------------------------ louvred bifolds
def bifold(lib, name, W):
    H, T = 10.0, 1.0
    h, jt = T / 2, 0.12
    sw = "wkd_bifold_white"
    with lib.asset(name, category=CAT, collision="PreciseConvexDecomposition") as a:
        u = Unit(a)
        frame_box(u, W, H, T, jt, sw)
        cx0, cx1 = -W / 2 + jt, W / 2 - jt
        u.box("Track", (cx0 - 0.01, -0.42, H - jt - 0.14), (cx1 + 0.01, -0.22, H - jt + 0.01), "steel", bev=0.02)
        py0, py1 = -0.4, -0.245
        pz0, pz1 = 0.08, H - jt - 0.12
        pairs = [(cx1, -1)] if W < 5 else [(cx0, 1), (cx1, -1)]     # pivot jamb x, direction toward the lead
        span = (cx1 - cx0) / (2 * len(pairs))                          # panel pitch
        gap = 0.012
        names = []
        for pi, (xj, d) in enumerate(pairs):
            tag = "AB"[pi]
            for k in range(2):
                xa = xj + d * (k * span + gap)
                xb = xj + d * ((k + 1) * span - gap)
                x0, x1 = min(xa, xb), max(xa, xb)
                grp = f"Panel{tag}{k + 1}"
                names.append(grp)
                st, tr, br, mr = 0.2, 0.3, 0.45, 0.3
                zm = 4.2
                u.box("PStile", (x0, py0, pz0), (x0 + st, py1, pz1), sw, bev=0.03, grp=grp)
                u.box("PStile", (x1 - st, py0, pz0), (x1, py1, pz1), sw, bev=0.03, grp=grp)
                for za, zb in ((pz0, pz0 + br), (zm, zm + mr), (pz1 - tr, pz1)):
                    u.box("PRail", (x0 + st - 0.02, py0, za), (x1 - st + 0.02, py1, zb), sw, bev=0.03, grp=grp)
                yc = (py0 + py1) / 2
                for la, lb in ((pz0 + br, zm), (zm + mr, pz1 - tr)):
                    nn = max(3, int(round((lb - la) / 0.27)))
                    for j in range(nn):
                        zz = la + (lb - la) * (j + 0.5) / nn
                        u.box("Louvre", (x0 + st - 0.02, yc - 0.075, zz - 0.014), (x1 - st + 0.02, yc + 0.075, zz + 0.014),
                              sw, bev=0, grp=grp, rot=(R(-42), 0, 0))
                if k == 1:
                    # knob on the lead panel near the fold line, room face
                    xk = xj + d * (span + 0.17)
                    u.lathe("Knob", [(0, 0), (0.06, 0), (0.06, 0.02), (0.025, 0.05), (0.025, 0.08), (0.075, 0.11),
                                     (0.07, 0.15), (0, 0.16)], "brass", (xk, py0 + 0.005, 4.35), TO_NY, seg=10,
                            grp=f"Knob{tag}")
            # floor pivot bracket at the jamb
            xa, xb = sorted((xj - d * 0.01, xj + d * 0.35))
            u.box("Pivot", (xa, py0 - 0.05, 0), (xb, py1 + 0.05, 0.07), "steel", bev=0.015)
        off = u.done()
        a.rec["notes"] = (
            f"Painted white louvred bifold closet door for a {W:g} x 10 opening in a 1.0 wall"
            f"{' (two bifold pairs meeting in the middle)' if len(pairs) > 1 else ' (one pair, pivots at the +X jamb)'}. "
            f"Panels {', '.join(f'{name}_{p}' for p in names)} are separate meshes (closed, flat in a line on the "
            f"room side, -Y); the brass knob {name}_KnobA{'/B' if len(pairs) > 1 else ''} sits on each lead panel "
            f"(the 2nd of each pair) near the fold. Steel top track under the head, floor pivot brackets at the "
            f"jambs. Frame collides; panels do not. {SCALE_NOTE} {off}")


# ------------------------------------------------------------------ compactor closet door
def chute_door(lib, name):
    W, H, T = 3.0, 10.0, 1.0
    h, jt = T / 2, 0.15
    sw = "wkd_steel_grey"
    with lib.asset(name, category=CAT, collision="PreciseConvexDecomposition") as a:
        u = Unit(a)
        LH = 7.5
        stop = (-0.24, -0.1)
        frame_box(u, W, H, T, jt, sw, stop=None)
        cx0, cx1 = -W / 2 + jt, W / 2 - jt
        tz0, tz1 = LH + 0.1, LH + 0.32                 # transom bar
        u.box("TransomBar", (cx0 - 0.02, -h, tz0), (cx1 + 0.02, h, tz1), sw, bev=0.025, grp="Frame")
        ya, yb = stop
        u.box("Stop", (cx0 - 0.02, ya, 0), (cx0 + 0.09, yb, tz0 + 0.02), sw, bev=0.02, grp="Frame")
        u.box("Stop", (cx1 - 0.09, ya, 0), (cx1 + 0.02, yb, tz0 + 0.02), sw, bev=0.02, grp="Frame")
        u.box("Stop", (cx0 + 0.07, ya, tz0 - 0.09), (cx1 - 0.07, yb, tz0 + 0.02), sw, bev=0.02, grp="Frame")
        # steel transom panel above, screwed to the frame
        u.box("Transom", (cx0 - 0.02, -0.45, tz1 - 0.02), (cx1 + 0.02, -0.33, H - jt + 0.02), sw, bev=0.02,
              grp="Frame")
        for sx in (cx0 + 0.15, cx1 - 0.15):
            for sz in (tz1 + 0.15, H - jt - 0.15):
                u.lathe("Screw", rose_prof(0.035, 0.025), "steel_dk", (sx, -0.445, sz), TO_NY, seg=6)
        lx0, lx1 = cx0 + 0.025, cx1 - 0.025
        ly0, ly1 = -0.465, -0.24
        lz0, lz1 = 0.05, tz0 - 0.025
        u.box("Slab", (lx0, ly0, lz0), (lx1, ly1, lz1), sw, bev=0.035, grp="Leaf")
        # louvred vent low in the leaf (corridor face)
        vx0, vx1, vz0, vz1 = -0.6, 0.6, 0.7, 1.55
        u.box("VentFrame", (vx0, ly0 - 0.03, vz0), (vx1, ly0 + 0.01, vz0 + 0.08), sw, bev=0.012, grp="Leaf")
        u.box("VentFrame", (vx0, ly0 - 0.03, vz1 - 0.08), (vx1, ly0 + 0.01, vz1), sw, bev=0.012, grp="Leaf")
        u.box("VentFrame", (vx0, ly0 - 0.03, vz0), (vx0 + 0.08, ly0 + 0.01, vz1), sw, bev=0.012, grp="Leaf")
        u.box("VentFrame", (vx1 - 0.08, ly0 - 0.03, vz0), (vx1, ly0 + 0.01, vz1), sw, bev=0.012, grp="Leaf")
        u.box("VentBack", (vx0 + 0.06, ly0 - 0.004, vz0 + 0.06), (vx1 - 0.06, ly0 + 0.01, vz1 - 0.06), "black", bev=0)
        for j in range(5):
            zz = vz0 + 0.08 + (vz1 - vz0 - 0.16) * (j + 0.5) / 5
            u.box("VentSlat", (vx0 + 0.07, ly0 - 0.06, zz - 0.012), (vx1 - 0.07, ly0 + 0.0, zz + 0.012), sw, bev=0,
                  grp="Leaf", rot=(R(35), 0, 0))
        # stencilled COMPACTOR: off-white painted band, black block letters on it
        lz = 5.9
        u.box("Label", (-1.02, ly0 - 0.012, lz - 0.2), (1.02, ly0 + 0.005, lz + 0.2), "wkd_label_white", bev=0.006,
              grp="LeafLabel")
        for k, ch in enumerate("COMPACTOR"):
            glyph(u, ch, -0.84 + k * 0.21, lz, ly0 - 0.024, ly0 - 0.008, "wkd_label_black", "LeafStencil",
                  w=0.12, hgt=0.24, t=0.03, bev=0)
        # lever handle + rose on both faces (latch side -X), key cylinder corridor side
        kx, kz = lx0 + 0.3, 4.5
        for yy, rot, s in ((ly0, TO_NY, -1), (ly1, TO_PY, 1)):
            u.lathe("Rose", rose_prof(0.11, 0.05), "steel_dk", (kx, yy - s * 0.005, kz), rot, grp="LeafHandle", seg=10)
            u.tube("Neck", (kx, yy, kz), (kx, yy + s * 0.2, kz), 0.04, "steel_dk", grp="LeafHandle", cap=0)
            u.tube("Lever", (kx - 0.03, yy + s * 0.2, kz), (kx + 0.5, yy + s * 0.22, kz - 0.03), 0.04, "steel_dk",
                   grp="LeafHandle")
        u.lathe("Cyl", rose_prof(0.06, 0.05), "steel_dk", (kx, ly0 + 0.005, kz - 0.35), TO_NY, grp="LeafHandle",
                seg=10)
        # closer on the corridor (pull) side under the transom bar
        u.box("Closer", (0.15, ly0 - 0.22, lz1 - 0.42), (1.15, ly0 + 0.01, lz1 - 0.05), sw, bev=0.05, seg=2,
              grp="Leaf")
        u.strap("Arm", (0.35, lz1 - 0.1), (-0.2, tz0 + 0.1), 0.06, ly0 - 0.17, ly0 - 0.1, sw, grp="Leaf", bev=0.01)
        u.box("Shoe", (-0.35, ly0 - 0.2, tz0), (-0.05, -h + 0.02, tz0 + 0.2), sw, bev=0.02)
        hx = lx1 + 0.015
        butt_hinges(u, hx, ly0 - 0.012, (0.8, 3.6, 6.4), sw, length=0.45)
        off = u.done()
        a.rec["notes"] = (
            f"Compactor / trash chute closet door for a 3.0 x 10 opening in a 1.0 corridor wall (-Y = corridor). "
            f"Painted grey steel frame with a transom bar at {tz0:.2f}-{tz1:.2f} and a screwed steel transom panel "
            f"above (Frame, collides). Leaf {name}_Leaf ({lx1 - lx0:.2f} x {lz1 - lz0:.2f}, louvred vent, closer) "
            f"swings out toward -Y; {name}_LeafHandle (levers, cylinder), {name}_LeafLabel and {name}_LeafStencil "
            f"(off-white painted band with black block letters COMPACTOR) move with it. "
            f"Hinge line (opening space): x = {hx:.3f}, y = {ly0 - 0.012:.3f}. {SCALE_NOTE} {off}")


# ------------------------------------------------------------------ 2-over-2 double-hung windows
def sash(u, grp, x0, x1, z0, z1, y0, y1, bottom, top, gname, horns=False):
    st = 0.21
    sw = "wkd_sash_white"
    zs0 = z0 - (0.3 if horns else 0)
    u.box("Stile", (x0, y0, zs0), (x0 + st, y1, z1), sw, bev=0.025, grp=grp)
    u.box("Stile", (x1 - st, y0, zs0), (x1, y1, z1), sw, bev=0.025, grp=grp)
    if horns:   # ogee lugs: the stile ends taper below the meeting rail
        for xa, xb in ((x0, x0 + st), (x1 - st, x1)):
            u.prism_yz("Horn", [(y0 + 0.02, zs0 - 0.12), (y1 - 0.02, zs0 - 0.12), (y1 - 0.02, zs0 + 0.01),
                                (y0 + 0.02, zs0 + 0.01)], xa + 0.03, xb - 0.03, sw, bev=0.02, grp=grp)
    u.box("Rail", (x0 + st - 0.02, y0, z0), (x1 - st + 0.02, y1, z0 + bottom), sw, bev=0.025, grp=grp)
    u.box("Rail", (x0 + st - 0.02, y0, z1 - top), (x1 - st + 0.02, y1, z1), sw, bev=0.025, grp=grp)
    yc = (y0 + y1) / 2
    gx0, gx1, gz0, gz1 = x0 + st - 0.04, x1 - st + 0.04, z0 + bottom - 0.04, z1 - top + 0.04
    u.box(gname, (gx0, yc - 0.018, gz0), (gx1, yc + 0.018, gz1), "glass", bev=0.008)
    # one vertical muntin: 2 lites per sash
    u.box("Muntin", (-0.05, yc - 0.065, z0 + bottom - 0.02), (0.05, yc + 0.065, z1 - top + 0.02), sw, bev=0.02,
          grp=grp)
    return yc


def window(lib, name, W):
    H, T = 6.75, 1.5
    h, jw = T / 2, 0.22
    x0, x1 = -W / 2, W / 2
    sw = "wkd_sash_white"
    with lib.asset(name, category=CAT, collision="Box") as a:
        u = Unit(a)
        yi = 0.0                                   # room-side edge of the frame (the reveal plaster runs on to +h)
        u.box("Jamb", (x0, -h, 0), (x0 + jw, yi, H), sw, grp="Frame")
        u.box("Jamb", (x1 - jw, -h, 0), (x1, yi, H), sw, grp="Frame")
        u.box("Head", (x0 + jw - 0.02, -h, H - jw), (x1 - jw + 0.02, yi, H), sw, grp="Frame")
        u.prism_yz("Sill", [(-h, 0), (yi, 0), (yi, 0.24), (-0.3, 0.24), (-h, 0.13)], x0 + jw - 0.02, x1 - jw + 0.02,
                   sw, grp="Frame")
        cx0, cx1, cz0, cz1 = x0 + jw, x1 - jw, 0.24, H - jw
        # blind stop (outside), parting bead, interior stop on both jambs and the head
        for ya, yb in ((-0.72, -0.6), (-0.4, -0.35), (-0.17, -0.06)):
            zb = 0.13 if ya < -0.6 else (0.17 if ya < -0.3 else 0.22)
            u.box("Stop", (cx0 - 0.02, ya, zb), (cx0 + 0.07, yb, cz1 + 0.02), sw, bev=0.015, grp="Frame")
            u.box("Stop", (cx1 - 0.07, ya, zb), (cx1 + 0.02, yb, cz1 + 0.02), sw, bev=0.015, grp="Frame")
            u.box("Stop", (cx0 + 0.05, ya, cz1 - 0.07), (cx1 - 0.05, yb, cz1 + 0.02), sw, bev=0.015, grp="Frame")
        zm = (cz0 + cz1) / 2
        sx0, sx1 = cx0 - 0.01, cx1 + 0.01
        # upper sash on the outer track (with horns), lower sash on the inner track; meeting rails level at zm+0.1
        sash(u, "SashUpper", sx0, sx1, zm - 0.1, cz1 + 0.02, -0.59, -0.41, 0.2, 0.21, "CleanGlassUpper", horns=True)
        sash(u, "SashLower", sx0, sx1, cz0 - 0.02, zm + 0.1, -0.34, -0.18, 0.38, 0.2, "CleanGlassLower")
        # sash lock: keeper on the upper meeting rail, cam + lever on the lower one
        zt = zm + 0.1
        u.box("Keeper", (-0.2, -0.53, zt - 0.005), (-0.04, -0.41, zt + 0.05), "brass", bev=0.012, grp="SashUpperLock")
        u.box("LockBase", (-0.05, -0.33, zt - 0.005), (0.17, -0.19, zt + 0.035), "brass", bev=0.012,
              grp="SashLowerLock")
        u.lathe("LockCam", [(0, 0), (0.075, 0), (0.075, 0.03), (0.05, 0.05), (0, 0.055)], "brass",
                (0.06, -0.26, zt + 0.03), (0, 0, 0), seg=10, grp="SashLowerLock")
        u.strap("LockLever", (0.06, zt + 0.07), (0.27, zt + 0.07), 0.03, -0.275, -0.245, "brass",
                grp="SashLowerLock", bev=0.008)
        u.box("LeverEnd", (0.24, -0.285, zt + 0.05), (0.3, -0.235, zt + 0.1), "brass", bev=0.012, grp="SashLowerLock")
        # two hook lifts on the lower sash bottom rail (room face)
        for xl in (cx0 + 0.75, cx1 - 0.75):
            u.box("LiftPlate", (xl - 0.11, -0.19, cz0 + 0.12), (xl + 0.11, -0.165, cz0 + 0.27), "brass", bev=0.01,
                  grp="SashLowerLock")
            u.box("LiftHook", (xl - 0.09, -0.18, cz0 + 0.12), (xl + 0.09, -0.08, cz0 + 0.155), "brass", bev=0.01,
                  grp="SashLowerLock")
            u.box("LiftLip", (xl - 0.09, -0.11, cz0 + 0.12), (xl + 0.09, -0.08, cz0 + 0.22), "brass", bev=0.01,
                  grp="SashLowerLock")
        # pulleys near the top of each jamb (both tracks) and the lower sash cords
        for xs, s in ((cx0, 1), (cx1, -1)):
            for yp in (-0.5, -0.26):
                xa, xb = sorted((xs - s * 0.01, xs + s * 0.025))
                u.box("Pulley", (xa, yp - 0.07, cz1 - 0.75), (xb, yp + 0.07, cz1 - 0.35), "brass", bev=0.01)
            xa, xb = sorted((xs - s * 0.012, xs + s * 0.018))
            u.box("Cord", (xa, -0.275, zm + 0.02), (xb, -0.245, cz1 - 0.5), "wkd_cord", bev=0)
        off = u.done()
        a.rec["notes"] = (
            f"Old painted-wood 2-over-2 double-hung window for a {W:g} x {H:g} opening in a 1.5 exterior wall (sill "
            f"3.75 above the floor, head 10.5). -Y = exterior. The frame fills the outer part of the reveal (y "
            f"{-h:.2f} to {yi:.2f} from the wall centre); the room-side reveal and stool are the wall's. Moving parts: "
            f"{name}_SashUpper (outer track, ogee horns) + {name}_SashUpperLock, {name}_SashLower (inner track) + "
            f"{name}_SashLowerLock (sash lock cam, two hook lifts). Glass (squeegee targets, one pane mesh per sash, "
            f"move with their sash): {name}_CleanGlassUpper, {name}_CleanGlassLower. Sash cords and pulleys are "
            f"fixed. Frame collides as a Box; sashes and glass do not. {SCALE_NOTE} {off}")


# ------------------------------------------------------------------ folding scissor gate
def scissor_gate(lib, name, W=6.0):
    H, T = 6.75, 1.5
    h = T / 2
    sw = "wkd_gate_black"
    with lib.asset(name, category=CAT, collision="Box") as a:
        u = Unit(a)
        gx0, gx1 = -W / 2 + 0.02, W / 2 - 0.02
        ty0, ty1 = 0.6, 0.86                       # tracks; room face of the wall at y = +0.75
        u.box("TrackBot", (gx0, ty0, 0), (gx1, ty1, 0.1), sw, bev=0.02, grp="Frame")
        u.box("TrackTop", (gx0, ty0, H - 0.16), (gx1, ty1, H - 0.01), sw, bev=0.02, grp="Frame")
        # two fixed U-channel posts screwed to the reveal jambs
        pw = 0.16
        for xa, xb in ((gx0, gx0 + pw), (gx1 - pw, gx1)):
            u.box("Post", (xa, ty0 + 0.02, 0.08), (xb, ty1 - 0.02, H - 0.14), sw, bev=0.02, grp="Frame")
        # pickets (vertical channels) and the diamond lattice between them, all one folding mesh
        n = 9
        px0, px1 = gx0 + pw + 0.06, gx1 - pw - 0.06
        xs = [px0 + (px1 - px0) * i / n for i in range(n + 1)]
        py0, py1 = 0.66, 0.78
        for x in xs:
            u.box("Picket", (x - 0.045, py0, 0.08), (x + 0.045, py1, H - 0.14), sw, bev=0.015, grp="Gate")
            u.box("Roller", (x - 0.06, py0 - 0.02, 0.09), (x + 0.06, py1 + 0.02, 0.18), sw, bev=0, grp="Gate")
        tiers = 5
        z0, z1 = 0.35, H - 0.4
        th = (z1 - z0) / tiers
        ly0, ly1 = py1 - 0.005, py1 + 0.03          # lattice straps on the room face of the pickets
        for i in range(n):
            xa, xb = xs[i], xs[i + 1]
            for k in range(tiers):
                za, zb = z0 + k * th, z0 + (k + 1) * th
                u.strap("Lat", (xa, za), (xb, zb), 0.075, ly0, ly1, sw, grp="Gate")
                u.strap("Lat", (xa, zb), (xb, za), 0.075, ly0 - 0.03, ly0 + 0.005, sw, grp="Gate")
        # padlock hasp: staple on the -X post, hasp strap on the first picket, brass padlock through the staple
        hz = 3.6
        u.box("HaspStrap", (gx0 + pw - 0.05, ly1 - 0.01, hz - 0.08), (xs[0] + 0.04, ly1 + 0.03, hz + 0.08), sw,
              bev=0.012, grp="Gate")
        u.box("StaplePlate", (gx0 + 0.03, ty1 - 0.03, hz - 0.2), (gx0 + pw - 0.01, ty1 + 0.0, hz + 0.2), sw,
              bev=0.012, grp="Frame")
        u.tube("Staple", (gx0 + 0.08, ty1 - 0.01, hz + 0.1), (gx0 + 0.08, ty1 + 0.1, hz + 0.1), 0.02, sw, grp="Frame",
               cap=0)
        u.tube("Staple2", (gx0 + 0.08, ty1 + 0.1, hz + 0.1), (gx0 + 0.08, ty1 + 0.1, hz - 0.1), 0.02, sw, grp="Frame",
               cap=0.5)
        u.tube("Staple3", (gx0 + 0.08, ty1 + 0.1, hz - 0.1), (gx0 + 0.08, ty1 - 0.01, hz - 0.1), 0.02, sw,
               grp="Frame", cap=0)
        # padlock: brass body hanging below, steel shackle through the staple
        bx, by = gx0 + 0.08, ty1 + 0.045
        u.box("LockBody", (bx - 0.1, by - 0.045, hz - 0.42), (bx + 0.1, by + 0.045, hz - 0.2), "brass", bev=0.03)
        # shackle hooks over the staple's bottom bar (z hz - 0.1)
        u.sweep("Shackle", [(bx - 0.06, by, hz - 0.22), (bx - 0.06, by, hz - 0.13), (bx, by, hz - 0.085),
                            (bx + 0.06, by, hz - 0.13), (bx + 0.06, by, hz - 0.22)], 0.018, "steel")
        off = u.done()
        a.rec["notes"] = (
            f"Folding scissor security gate (NYC fire-escape type) for the room side of the {W:g} x {H:g} window "
            f"(WindowDH2over2B). Sits in the reveal against the room face (y {ty0:.2f} to {ty1 + 0.13:.2f} from the "
            f"wall centre, wall room face at +{h:.2f}), bottom track on the opening bottom (z 0 = sill 3.75): if the "
            f"wall's stool board is proud of the opening bottom, raise the gate by its thickness. Frame (tracks, "
            f"posts, staple) collides as a Box; {name}_Gate (pickets + diamond lattice) is one kept mesh that folds "
            f"toward +X; brass padlock on the -X staple. {SCALE_NOTE} {off}")


if __name__ == "__main__":
    lib = Library("kit_walkup_doors")
    entry_door(lib, "DoorWalkupEntry", police=True)
    entry_door(lib, "DoorWalkupEntryLocked", police=False)
    five_panel_door(lib, "DoorInterior5PanelA", 4.0)
    five_panel_door(lib, "DoorInterior5PanelB", 3.5, saddle=True)
    bifold(lib, "DoorBifoldLouvred3", 3.0)
    bifold(lib, "DoorBifoldLouvred9", 9.0)
    chute_door(lib, "DoorChuteSteel")
    window(lib, "WindowDH2over2A", 5.25)
    window(lib, "WindowDH2over2B", 6.0)
    scissor_gate(lib, "WindowGateScissor6", 6.0)
    lib.finish()
