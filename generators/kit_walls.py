"""Shell kit part 1: walls, floor tiles, ceiling tiles, upper slab (kit/KIT_SPEC.md).

Replaces the old Suburban House shell boxes (reference/suburban-house/HouseShell.py build_walls(), build_skin(),
build_floors()): Wall_*, Siding_*, Baseboard_*, Trim_CornerBoards, Trim_WaterTable / Trim_BellyBand,
Floor_* / CA_Vacuum_*, Ceiling_*, UpperSlab_*, Garage_Ceiling, CA_PressureWash_GarageFloor.

Brief
- Seen from the yard and from inside rooms at standing height (avatar ~5). Walls are the backdrop for every room, so
  the read is: crisp lap siding with a dark shadow line under each course, white corner boards, a white water table /
  belly band at the base, smooth plaster inside with a white baseboard. Floors read as boards / tiles with real seams.
- Numbers (KIT_SPEC): grid 2, wall lengths 2/4/8/12/16 centre-line to centre-line, exterior walls 1.0 thick,
  interior 0.6, centred on the wall line (y = 0). Exterior face -Y (siding), interior +Y (plaster). Wall base z = 0 =
  top of the floor structure; floor finish 0.2 on top. Heights: ground 15.2 (G), upper 13.8 (U), garage 13.0 (Gar).
- Openings (clean rectangular holes, centred along the piece): window sill 3.0, 7 tall (4 / 6 in an 8 wall, 8 in a
  12 wall); interior door 6 x 9; front door 7 x 10 in a 12 wall; slider 12 x 9 in a 16 wall; garage door 26 x 11 in a
  30 wall. The opening units' casings lap 0.35 onto each face, so trims (baseboard, water table) stop 0.35 from a
  door edge and butt the casing; siding runs to the hole edge under the casing.
- Section of an exterior wall (y): siding -0.50 .. -0.32 (lap courses, butt 0.18 thick at the bottom of each course,
  0.04 at the top), core (wall_core, hidden) -0.33 .. 0.47, plaster skin 0.46 .. 0.50, baseboard 0.50 .. 0.60 and a
  water table / belly band trim -0.60 .. -0.50 at the base, so the bbox stays centred on the wall line.
- Siding: each course is one prism along the whole length (bevelled butt edge, no bevel at the piece ends so pieces
  tile), a thin siding_sh shadow strip under each butt. Courses start on top of the base trim (z 0.72) and divide the
  rest of the storey evenly (~0.8 exposure), so every piece of one storey lines up course for course.
- Corner: 1.0 x 1.0 column on the corner point with two white corner boards (outside faces -Y and +X), covering the
  ends of both walls. End cap: trim boards wrapping a free wall end.
- Floor tiles span z 0 .. 0.2; the walkable top is <Asset>_CleanFloor (concrete: _CleanSurface, garage floor).
- Budget: <= 2,500 tris per wall piece, <= 600 per floor tile.
- Big Boy Movies: IntWall4L / 8L / 16L and IntWallDoorL (lobby interior walls 18 tall, same build as IntWall*G; door
  opening 4.5 x 9 in the 8 piece). TileWainscot4 / 8 / 16: restroom tile lining (wall pivot) for an interior wall face,
  6.2 tall x 0.15 deep: grout bed, white 0.8 tiles with 0.04 grooves, grey sanitary cove and bullnose cap; it buries
  the wall's baseboard. No moving or Clean parts.
"""

import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Asset, Library  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({"tile_trim": ("8F979C", 0.35, 0.0, "SmoothPlastic", 0)})   # grey cove / bullnose trim tile (TileWainscot)


def fuse_kept(asset):
    """Kept parts (Clean*, PlasterFront/Back) are built from many prisms: join each role into one mesh."""
    groups = {}
    for ob in asset.parts:
        if ob["keep"]:
            groups.setdefault(ob.name.split(".")[0], []).append(ob)
    for name, obs in groups.items():
        if len(obs) > 1:
            with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs,
                                           selected_objects=obs):
                bpy.ops.object.join()
            for o in obs[1:]:
                asset.parts.remove(o)
        obs[0].name = obs[0].data.name = name


_asset_exit = Asset.__exit__


def _exit(self, et, ev, tb):
    if not et:
        fuse_kept(self)
    return _asset_exit(self, et, ev, tb)


Asset.__exit__ = _exit

# ------------------------------------------------------------------ numbers
H_G, H_U, H_GAR = 15.2, 13.8, 13.0
EXT_T, INT_T = 1.0, 0.6
SID_OUT, SID_IN = -0.50, -0.32      # siding outer plane (butts) / back (embedded 0.01 in the core)
SID_TOP_Y = -0.36                   # outer face at the top of a course (thin end)
CORE_EXT = (-0.33, 0.47)
SKIN = 0.04
WT_TOP = 0.72                       # top of the water table / belly band, first course starts here
EXPOSURE = 0.8
BB_TOP = 0.8                        # baseboard top (0.6 visible above the 0.2 floor finish)
CASING = 0.35                       # opening casing lap: trims stop here


def courses(h):
    n = max(1, round((h - WT_TOP) / EXPOSURE))
    e = (h - WT_TOP) / n
    return [(WT_TOP + i * e, WT_TOP + (i + 1) * e) for i in range(n)]


# ------------------------------------------------------------------ geometry helpers
def rects_minus(x0, x1, z0, z1, holes):
    """Rectangle [x0,x1] x [z0,z1] minus holes (hx0, hx1, hz0, hz1) -> list of rectangles (columns merged)."""
    xs = sorted({x0, x1} | {min(max(h[i], x0), x1) for h in holes for i in (0, 1)})
    cols = []
    for a, b in zip(xs, xs[1:]):
        if b - a < 1e-6:
            continue
        m = (a + b) / 2
        iv = [[z0, z1]]
        for hx0, hx1, hz0, hz1 in holes:
            if hx0 < m < hx1:
                nv = []
                for r0, r1 in iv:
                    if hz1 <= r0 or hz0 >= r1:
                        nv.append([r0, r1])
                        continue
                    if hz0 > r0:
                        nv.append([r0, hz0])
                    if hz1 < r1:
                        nv.append([hz1, r1])
                iv = nv
        iv = [tuple(r) for r in iv if r[1] - r[0] > 1e-4]
        if cols and cols[-1][2] == iv and abs(cols[-1][1] - a) < 1e-6:
            cols[-1][1] = b
        else:
            cols.append([a, b, iv])
    return [(a, b, za, zb) for a, b, iv in cols for za, zb in iv]


def prism(a, role, prof, x0, x1, swatch, collide=True, keep=False):
    """Extrude a convex (y, z) profile along X from x0 to x1. Ends are left unbevelled so pieces tile."""
    bm = bmesh.new()
    A = [bm.verts.new((x0, y, z)) for y, z in prof]
    B = [bm.verts.new((x1, y, z)) for y, z in prof]
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bm.faces.new(A)
    bm.faces.new(list(reversed(B)))
    ob = a._finish(role, bm, swatch, keep=keep, collide=collide)
    return ob


def box(a, role, lo, hi, swatch, collide=True, keep=False):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    return prism(a, role, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, swatch, collide, keep)


def frustum(bm, x0, y0, x1, y1, z0, z1, ins):
    """Tile: footprint box with the top inset by ins (chamfered top edges); no bottom face."""
    lo = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0))]
    hi = [bm.verts.new(p) for p in ((x0 + ins, y0 + ins, z1), (x1 - ins, y0 + ins, z1), (x1 - ins, y1 - ins, z1),
                                    (x0 + ins, y1 - ins, z1))]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(hi)


# ------------------------------------------------------------------ wall layers
def siding(a, L, h, holes):
    """Lap siding courses on the -Y face, cut around the holes."""
    x0, x1 = -L / 2, L / 2
    for k, (cb, ct) in enumerate(courses(h)):
        def yo(z):
            return SID_OUT + (SID_TOP_Y - SID_OUT) * (z - cb) / (ct - cb)
        for xa, xb, za, zb in rects_minus(x0, x1, cb, ct, holes):
            if abs(za - cb) < 1e-6:     # real butt edge: chamfered
                prof = [(SID_IN, za), (SID_OUT + 0.03, za), (yo(za + 0.03), za + 0.03), (yo(zb), zb), (SID_IN, zb)]
            else:                        # clipped by a window head: plain cut (under the casing)
                prof = [(SID_IN, za), (yo(za), za), (yo(zb), zb), (SID_IN, zb)]
            prism(a, "Siding", prof, xa, xb, "siding", collide=False)
        if k == 0:
            continue
        # shadow line under the butt (dark strip, embedded in the course below)
        for xa, xb, za, zb in rects_minus(x0, x1, cb - 0.06, cb + 0.005, holes):
            prism(a, "SidingShadow", [(SID_TOP_Y + 0.006, za), (SID_OUT + 0.012, za), (SID_OUT + 0.012, zb),
                                      (SID_TOP_Y + 0.006, zb)], xa, xb, "siding_sh", collide=False)


def trim_holes(holes, top):
    """Door-like holes (reaching the base) widened by the casing lap: trims along the base stop there."""
    return [(hx0 - CASING, hx1 + CASING, hz0, hz1) for hx0, hx1, hz0, hz1 in holes if hz0 < top]


def base_trim(a, L, holes):
    """Water table (ground) / belly band (upper): white board at the base of the siding with a sloped drip top."""
    prof = [(SID_IN, 0.0), (-0.60, 0.0), (-0.60, 0.6), (SID_OUT, WT_TOP), (SID_IN, WT_TOP)]
    for xa, xb, za, zb in rects_minus(-L / 2, L / 2, 0.0, WT_TOP, trim_holes(holes, WT_TOP)):
        prism(a, "WaterTable", prof, xa, xb, "trim", collide=False)


def baseboard(a, L, holes, face, side):
    """Baseboard on the face at y = face, protruding toward side (+1 / -1): 0.1 thick, rounded cap."""
    prof = [(face - 0.04, 0.0), (face + 0.10, 0.0), (face + 0.10, 0.62), (face + 0.07, 0.74), (face + 0.035, BB_TOP),
            (face - 0.04, BB_TOP)]
    if side < 0:                 # mirror to the -Y face (face is given as +distance)
        prof = [(-y, z) for y, z in prof]
    for xa, xb, za, zb in rects_minus(-L / 2, L / 2, 0.0, BB_TOP, trim_holes(holes, BB_TOP)):
        prism(a, "Baseboard", prof, xa, xb, "trim", collide=False)


def slab_layer(a, role, L, h, y0, y1, holes, swatch, keep=False):
    for xa, xb, za, zb in rects_minus(-L / 2, L / 2, 0.0, h, holes):
        box(a, role, (xa, y0, za), (xb, y1, zb), swatch, keep=keep)


def ext_wall(a, L, h, holes, inside="plaster"):
    """Exterior wall: siding out (-Y), plaster + baseboard in (+Y); inside='drywall' for garage walls (no baseboard)."""
    slab_layer(a, "Core", L, h, CORE_EXT[0], CORE_EXT[1], holes, "wall_core")
    slab_layer(a, "Inside", L, h, 0.5 - SKIN, 0.5, holes, inside)
    siding(a, L, h, holes)
    base_trim(a, L, holes)
    baseboard(a, L, holes, 0.5, 1)


def house_garage_wall(a, L, h, holes):
    """House / garage wall, 1.0 thick: drywall on the garage side (-Y), plaster + baseboard on the house side (+Y)."""
    slab_layer(a, "Core", L, h, -0.47, 0.47, holes, "wall_core")
    slab_layer(a, "Drywall", L, h, -0.5, -0.5 + SKIN, holes, "drywall")
    slab_layer(a, "Plaster", L, h, 0.5 - SKIN, 0.5, holes, "plaster")
    baseboard(a, L, holes, 0.5, 1)
    baseboard(a, L, holes, 0.5, -1)


def int_wall(a, L, h, holes):
    """Interior wall 0.6: plaster both sides (separate meshes, so each room side can be recoloured) + baseboards."""
    t = INT_T / 2
    slab_layer(a, "Core", L, h, -t + 0.03, t - 0.03, holes, "wall_core")
    slab_layer(a, "PlasterFront", L, h, -t, -t + SKIN, holes, "plaster", keep=True)
    slab_layer(a, "PlasterBack", L, h, t - SKIN, t, holes, "plaster", keep=True)
    baseboard(a, L, holes, t, 1)
    baseboard(a, L, holes, t, -1)


def no_collide_note(kind):
    return {"ext": "Siding, shadow strips and trims are non-colliding; the core and inside skin collide.",
            "int": "Baseboards are non-colliding; core and plaster collide."}[kind]


def window(w):
    return [(-w / 2, w / 2, 3.0, 10.0)]


def door(w, ht):
    return [(-w / 2, w / 2, -0.01, ht)]


# ------------------------------------------------------------------ build
lib = Library("kit_walls")
HEIGHTS = (("G", H_G, "ground storey"), ("U", H_U, "upper storey"))
LENGTHS = (2, 4, 8, 12, 16)
PCD = "PreciseConvexDecomposition"

for suf, h, label in HEIGHTS:
    for L in LENGTHS:
        with lib.asset(f"ExtWall{L}{suf}", "ShellWalls", "Box",
                       notes=f"Exterior wall {L} long (centre-line to centre-line), {label} {h} tall, 1.0 thick. "
                             "Siding -Y, plaster + baseboard +Y. Pivot = wall line at the base. "
                             + no_collide_note("ext")) as a:
            ext_wall(a, L, h, [])
    for w, L in ((4, 8), (6, 8), (8, 12)):
        with lib.asset(f"ExtWallWin{w}{suf}", "ShellWalls", PCD,
                       notes=f"Exterior wall {L} long with a centred window opening {w} wide, sill 3.0, head 10.0 "
                             f"({label}, {h} tall). Fill with the {w}-wide window unit at the wall line, z 3.0. "
                             "PCD collision so the opening stays open for raycasts to the glass. "
                             + no_collide_note("ext")) as a:
            ext_wall(a, L, h, window(w))
    for nm, w, ht, L, what in (("Door", 6, 9.0, 8, "interior-type door 6 x 9"),
                               ("FrontDoor", 7, 10.0, 12, "front door 7 x 10"),
                               ("Slider", 12, 9.0, 16, "sliding patio / balcony door 12 x 9"),
                               ("FrontDoorWide", 12, 10.0, 16, "front door with sidelights 12 x 10")):
        with lib.asset(f"ExtWall{nm}{suf}", "ShellWalls", PCD,
                       notes=f"Exterior wall {L} long with a centred {what} opening from the base ({label}, {h} "
                             "tall). Water table and baseboard stop 0.35 from the opening (they butt the casing). "
                             + no_collide_note("ext")) as a:
            ext_wall(a, L, h, door(w, ht))
    for nm, hh in ((suf, h),):
        with lib.asset(f"ExtCorner{nm}", "ShellWalls", "Box",
                       notes=f"Outside corner, {label} {hh} tall: 1.0 x 1.0 column centred on the corner point (where "
                             "the two wall lines cross) with white corner boards on the -Y and +X faces (1.24 wide, "
                             "0.15 proud). As built it is the right-hand corner of a wall facing -Y; rotate -90 deg "
                             "about Z for the left-hand corner. The walls run to the corner point; the column and "
                             "boards hide their ends.") as a:
            box(a, "Column", (-0.5, -0.5, 0), (0.5, 0.5, hh), "wall_core")
            a.rbox("BoardFront", (-0.62, -0.62, 0), (0.62, -0.47, hh), "trim", bev=0.025, seg=1)
            a.rbox("BoardSide", (0.47, -0.47, 0), (0.62, 0.62, hh), "trim", bev=0.025, seg=1)
        with lib.asset(f"ExtEndCap{nm}", "ShellWalls", "Box",
                       notes=f"Free end of an exterior wall, {label} {hh} tall. The wall runs to -X and ends at "
                             "x = +0.24 from this pivot (bbox x -0.62 .. +0.14 about the wall end): end board 0.14 "
                             "over the end, corner board on the siding (-Y) and a trim strip on the plaster (+Y).") as a:
            a.rbox("EndBoard", (0.0, -0.62, 0), (0.14, 0.62, hh), "trim", bev=0.025, seg=1)
            a.rbox("BoardFront", (-0.62, -0.62, 0), (0.02, -0.47, hh), "trim", bev=0.025, seg=1)
            a.rbox("BoardBack", (-0.62, 0.47, 0), (0.02, 0.62, hh), "trim", bev=0.025, seg=1)
            box(a, "Core", (-0.62, -0.47, 0), (0.01, 0.47, hh), "wall_core")

# garage (single storey 13.0): siding out, drywall in
for L in LENGTHS:
    with lib.asset(f"GarageWall{L}", "ShellWalls", "Box",
                   notes=f"Garage exterior wall {L} long, {H_GAR} tall (garage floor to ceiling), siding -Y, drywall "
                         "+Y, no baseboard. " + no_collide_note("ext")) as a:
        ext_wall(a, L, H_GAR, [], inside="drywall")
with lib.asset("GarageWallWin4", "ShellWalls", PCD,
               notes=f"Garage exterior wall 8 long, {H_GAR} tall, window opening 4 wide, sill 3.0, head 10.0. "
                     + no_collide_note("ext")) as a:
    ext_wall(a, 8, H_GAR, window(4), inside="drywall")
with lib.asset("GarageWallWin5x4", "ShellWalls", PCD,
               notes=f"Garage exterior wall 8 long, {H_GAR} tall, centred window opening 5 wide x 4 tall, sill 4.4, "
                     "head 8.4 above the wall base (old garage windows z 5 to 9 over the 0.6 garage floor). "
                     + no_collide_note("ext")) as a:
    ext_wall(a, 8, H_GAR, [(-2.5, 2.5, 4.4, 8.4)], inside="drywall")
with lib.asset("ExtWallGarageDoor", "ShellWalls", PCD,
               notes=f"Garage front wall 30 long, {H_GAR} tall, centred garage door opening 26 wide x 11 tall from "
                     "the base. Siding -Y, drywall +Y. " + no_collide_note("ext")) as a:
    ext_wall(a, 30, H_GAR, door(26, 11.0), inside="drywall")
with lib.asset("GarageCorner", "ShellWalls", "Box",
               notes=f"Outside corner for the garage, {H_GAR} tall (see ExtCornerG).") as a:
    box(a, "Column", (-0.5, -0.5, 0), (0.5, 0.5, H_GAR), "wall_core")
    a.rbox("BoardFront", (-0.62, -0.62, 0), (0.62, -0.47, H_GAR), "trim", bev=0.025, seg=1)
    a.rbox("BoardSide", (0.47, -0.47, 0), (0.62, 0.62, H_GAR), "trim", bev=0.025, seg=1)
for L in LENGTHS:
    with lib.asset(f"GarageHouseWall{L}G", "ShellWalls", "Box",
                   notes=f"House / garage wall {L} long, ground storey {H_G} tall, 1.0 thick: drywall on the garage "
                         "side (-Y), plaster + baseboard on the house side (+Y). Base at the house slab top (the "
                         "garage floor is 0.4 lower; the foundation face covers that step).") as a:
        house_garage_wall(a, L, H_G, [])
with lib.asset("GarageHouseWallDoorG", "ShellWalls", PCD,
               notes=f"House / garage wall 8 long with a centred door opening 6 x 9 (mudroom door), {H_G} tall.") as a:
    house_garage_wall(a, 8, H_G, door(6, 9.0))

# interior walls
for suf, h, label in HEIGHTS:
    for L in LENGTHS:
        with lib.asset(f"IntWall{L}{suf}", "ShellWalls", "Box",
                       notes=f"Interior wall {L} long, 0.6 thick, {label} {h} tall (runs up through the ceiling line "
                             "into the floor structure; ceiling tiles butt it). Plaster both sides as separate meshes "
                             "_PlasterFront (-Y) / _PlasterBack (+Y) so each room side can be recoloured. "
                             + no_collide_note("int")) as a:
            int_wall(a, L, h, [])
    with lib.asset(f"IntWallDoor{suf}", "ShellWalls", PCD,
                   notes=f"Interior wall 8 long with a centred door opening 6 x 9 from the base ({label}, {h} tall). "
                         "Baseboards stop 0.35 from the opening. " + no_collide_note("int")) as a:
        int_wall(a, 8, h, door(6, 9.0))


# ------------------------------------------------------------------ floors
def tile_floor(a, n, cells, top_sw, base_sw, gap=0.06, ins=0.025, clean="CleanFloor"):
    """Grout / groove base + tiles (one Clean mesh). cells: (x0, y0, x1, y1) in tile space."""
    box(a, "Base", (-n / 2, -n / 2, 0), (n / 2, n / 2, 0.15), base_sw)
    bm = bmesh.new()
    for x0, y0, x1, y1 in cells:
        frustum(bm, x0 + gap / 2, y0 + gap / 2, x1 - gap / 2, y1 - gap / 2, 0.12, 0.2, ins)
    a._finish(clean, bm, top_sw)


def grid_cells(n, s):
    k = round(n / s)
    s = n / k
    return [(-n / 2 + i * s, -n / 2 + j * s, -n / 2 + (i + 1) * s, -n / 2 + (j + 1) * s)
            for i in range(k) for j in range(k)]


def slate_cells(n):
    """Running bond, 4 x 2 slabs (period = tile size, so the pattern tiles)."""
    out = []
    rows = round(n / 2)
    for r in range(rows):
        y0 = -n / 2 + r * 2
        xs = [-n / 2 + i * 4 for i in range(round(n / 4) + 1)]
        if r % 2:
            xs = [-n / 2] + [x + 2 for x in xs[:-1]] + [n / 2]
        for x0, x1 in zip(xs, xs[1:]):
            out.append((x0, y0, x1, y0 + 2))
    return out


JOINTS = (-1.6, 2.4, -3.2, 0.8, 3.2, -0.8, 1.6, -2.4, 2.8, 0.0)


def wood_floor(a, n):
    """Plank floor: boards along X, 0.8 wide, staggered butt joints, chamfered top edges, dark groove base."""
    box(a, "Base", (-n / 2, -n / 2, 0), (n / 2, n / 2, 0.14), "wood_dk")
    rows = round(n / 0.8)
    w = n / rows
    g = 0.02
    for r in range(rows):
        ya, yb = -n / 2 + r * w + g, -n / 2 + (r + 1) * w - g
        prof = [(ya, 0.1), (yb, 0.1), (yb, 0.18), (yb - 0.02, 0.2), (ya + 0.02, 0.2), (ya, 0.18)]
        j = JOINTS[r % len(JOINTS)] * n / 8
        # butt joint gap only inside the tile: at the tile edge the board runs flush, so boards read as running on
        # into the next tile instead of every row ending on the same 8-stud line
        prism(a, "CleanFloor", prof, -n / 2, j - g, "floor_wood")
        prism(a, "CleanFloor", prof, j + g, n / 2, "floor_wood")


FLOORS = (
    ("Wood", "wood plank (boards along X, 0.8 wide, staggered joints)", lambda a, n: wood_floor(a, n)),
    ("Tile", "2 x 2 ceramic tile on grout", lambda a, n: tile_floor(a, n, grid_cells(n, 2), "tile", "grout")),
    ("BathTile", "small (~1.33) bath tile on grout",
     lambda a, n: tile_floor(a, n, grid_cells(n, 1.33), "tile_bath", "grout", gap=0.05, ins=0.02)),
    ("Slate", "4 x 2 slate slabs in running bond on grout",
     lambda a, n: tile_floor(a, n, slate_cells(n), "slate_tile", "grout", gap=0.07, ins=0.03)),
)
for nm, desc, fn in FLOORS:
    for n in (8, 4):
        with lib.asset(f"Floor{nm}{n}", "ShellFloors", "Box",
                       notes=f"Floor finish {n} x {n}, {desc}, z 0 .. 0.2 on the floor structure. Walkable top = "
                             f"Floor{nm}{n}_CleanFloor. Tiles seamlessly on the {n}-stud grid.") as a:
            fn(a, n)
for n in (8, 4):
    with lib.asset(f"FloorCarpet{n}", "ShellFloors", "Box",
                   notes=f"Carpet {n} x {n}, z 0 .. 0.2, slightly rounded edge. Whole tile = FloorCarpet{n}_CleanFloor "
                         "(vacuum area).") as a:
        a.rbox("CleanFloor", (-n / 2, -n / 2, 0), (n / 2, n / 2, 0.2), "carpet", bev=0.04, seg=2)
    with lib.asset(f"FloorConcrete{n}", "ShellFloors", "Box",
                   notes=f"Concrete slab finish {n} x {n}, z 0 .. 0.2 (garage, utility). Whole tile = "
                         f"FloorConcrete{n}_CleanSurface (pressure washing, KIT_SPEC garage floor).") as a:
        a.rbox("CleanSurface", (-n / 2, -n / 2, 0), (n / 2, n / 2, 0.2), "concrete", bev=0.015, seg=1)

for n in (8, 4):
    with lib.asset(f"CeilingTile{n}", "ShellFloors", "Box",
                   notes=f"Ceiling finish {n} x {n}, 0.1 thick, hung under the structure: its top touches the "
                         "underside of the structure above (UpperSlab at 14.2 over the ground storey, roof structure "
                         "at 13.2 over the upper), so place its pivot (bottom) at 14.1 above the ground wall base or "
                         "13.1 above the upper wall base. Never put it at 14.2 under an UpperSlab: the bottom faces "
                         "would be coplanar and z-fight. No bevel, so tiles read as one smooth ceiling.") as a:
        box(a, "Ceiling", (-n / 2, -n / 2, 0), (n / 2, n / 2, 0.1), "ceiling")
    with lib.asset(f"UpperSlab{n}", "ShellFloors", "Box",
                   notes=f"Upper floor structure {n} x {n} x 1.0 (wall_core) between storeys: place at 14.2 above the "
                         "ground wall base (top = upper wall base, 15.2). Floor finish tiles go on top.") as a:
        box(a, "Slab", (-n / 2, -n / 2, 0), (n / 2, n / 2, 1.0), "wall_core")

# over-counter kitchen window wall (ground storey): short window opening above the counter, same head as the others
with lib.asset("ExtWallWin6CounterG", "ShellWalls", PCD,
               notes=f"Exterior wall 8 long with a centred over-counter window opening 6 wide x 5.6 tall: sill 4.4, "
                     f"head 10.0 above the wall base (ground storey, {H_G} tall). The sill is 0.6 above the 3.6 "
                     "kitchen counter (3.8 above the wall base). Fill with WindowOverCounter6 at the wall line, z 4.4. "
                     + no_collide_note("ext")) as a:
    ext_wall(a, 8, H_G, [(-3.0, 3.0, 4.4, 10.0)])

# ------------------------------------------------------------------ Big Boy Movies: lobby-height interior walls
H_L = 18.0          # theater lobby / concessions / box office ceiling height
for L in (4, 8, 16):
    with lib.asset(f"IntWall{L}L", "ShellWalls", "Box",
                   notes=f"Lobby interior wall {L} long, 0.6 thick, {H_L} tall (theater lobby side: ceiling 18). Same "
                         "build as IntWall*G: plaster both sides as separate meshes _PlasterFront (-Y) / _PlasterBack "
                         "(+Y), white baseboards. Pivot = wall line at the base. " + no_collide_note("int")) as a:
        int_wall(a, L, H_L, [])
with lib.asset("IntWallDoorL", "ShellWalls", PCD,
               notes=f"Lobby interior wall 8 long, {H_L} tall, with a centred door opening 4.5 wide x 9 tall from the "
                     "base (3 ft door). Baseboards stop 0.35 from the opening (a door unit's casing laps 0.35 onto each "
                     "face). " + no_collide_note("int")) as a:
    int_wall(a, 8, H_L, door(4.5, 9.0))


# ------------------------------------------------------------------ restroom tile wainscot lining
WS_T = 0.15                      # lining depth: tile face 0.15 off the plaster (covers the 0.1 baseboard)
WS_TILE = 0.8                    # field tile 0.8 x 0.8, grout joint 0.04
WS_COVE, WS_CAP0, WS_TOP = 0.6, 5.4, 6.2


def wall_tile(bm, x0, x1, z0, z1, yb, yf, ins):
    """Wall tile facing -Y: back at yb (buried in the grout bed), face at yf with chamfered edges (inset ins)."""
    b = [bm.verts.new(p) for p in ((x0, yb, z0), (x1, yb, z0), (x1, yb, z1), (x0, yb, z1))]
    f = [bm.verts.new(p) for p in ((x0 + ins, yf, z0 + ins), (x1 - ins, yf, z0 + ins), (x1 - ins, yf, z1 - ins),
                                   (x0 + ins, yf, z1 - ins))]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((b[i], b[j], f[j], f[i]))
    bm.faces.new(f)


def tile_wainscot(a, L):
    g = 0.04
    n = round(L / WS_TILE)
    xs = [-L / 2 + k * L / n for k in range(n + 1)]
    # grout bed: covers the wall face (and buries the 0.1 baseboard), top hidden under the bullnose
    box(a, "Bed", (-L / 2, -0.11, 0.0), (L / 2, 0.0, WS_TOP - 0.1), "grout")
    # field: 6 rows of 0.8 tiles, joints on a 0.8 grid from the piece end (half joints at the ends so pieces chain)
    rows = round((WS_CAP0 - WS_COVE) / WS_TILE)
    bm = bmesh.new()
    for r in range(rows):
        z0 = WS_COVE + r * WS_TILE
        for xa, xb in zip(xs, xs[1:]):
            wall_tile(bm, xa + g / 2, xb - g / 2, z0 + g / 2, z0 + WS_TILE - g / 2, -0.105, -WS_T, 0.02)
    a._finish("Tile", bm, "tile_bath")
    # sanitary cove base (toe out onto the floor, hidden below the 0.2 floor finish) and bullnose cap, same joints
    cove = [(-0.105, 0.0), (-0.32, 0.0), (-0.32, 0.22), (-0.235, 0.29), (-0.165, 0.4), (-WS_T, WS_COVE - g / 2),
            (-0.105, WS_COVE - g / 2)]
    cap = [(-0.105, WS_CAP0 + g / 2), (-WS_T, WS_CAP0 + g / 2), (-WS_T, 5.92), (-0.135, 6.06), (-0.095, 6.15),
           (-0.04, WS_TOP), (0.0, WS_TOP), (0.0, WS_TOP - 0.12)]
    for xa, xb in zip(xs, xs[1:]):
        prism(a, "Trim", cove, xa + g / 2, xb - g / 2, "tile_trim")
        prism(a, "Trim", cap, xa + g / 2, xb - g / 2, "tile_trim")


for L in (4, 8, 16):
    with lib.asset(f"TileWainscot{L}", "ShellWalls", "Box", pivot="wall",
                   notes=f"Restroom tile wainscot lining {L} long for an interior wall face: white 0.8 ceramic tile "
                         "with 0.04 grout joints, grey sanitary cove base and bullnose cap, 6.2 tall (6 above the 0.2 "
                         "floor finish), 0.15 deep (toe of the cove 0.32 at the floor, hidden under the floor finish). "
                         "Wall pivot = centre of the back face: back face on the plaster face (0.3 off the wall line of "
                         "an IntWall), bottom at the wall base, so the pivot sits 3.1 above the wall base. It buries "
                         "the wall's baseboard. Ends unbevelled with half joints: chain on the length (next pivot = "
                         "previous + (L1 + L2) / 2). Free ends show the grout bed: stop runs at a corner or door "
                         "casing.") as a:
        tile_wainscot(a, L)

lib.finish()
