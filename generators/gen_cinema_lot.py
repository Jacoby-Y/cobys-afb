"""Big Boy Movies: car park outside the theater (ground pieces).

Sizes from the theater measured in Studio (theater_dims.md): car park asphalt 68 x 32, bay lines 0.5 x 26 (wheat),
kerbs 1 x 0.6, pavement 88 x 6 x 0.6 (top 0.6 = the building's ground slab top), van bay text 8 x 2, dumpster pad
14 x 12 x 0.15. Front = -Y, 1 unit = 1 stud, pivot bottom centre. Style and helpers follow gen_street.

- CinemaParkingBayLines: one 8-wide bay: two 0.5 x 26 lines (centres 8 apart) with a short T-tick at the aisle end
  (-Y) of each. CinemaParkingBayLine: one line + tick, to extend a row (bay N+1 = one more line 8 further on).
- CinemaVanBayMarking: the word VAN, 8 x 2, letters stand up toward +Y (read from the aisle, -Y).
  Paint pieces are 0.02 thick, raised on the asphalt (place them on the asphalt top).
- CinemaKerb8 / CinemaKerb16: 1 wide x 0.6 tall concrete kerb in 4-long stones; road side (-Y) top edge rounded.
  CinemaKerbCorner: 1 x 1 outside corner, rounded on the road sides (-X and -Y).
- CinemaPavementSlab: 8 x 6 x 0.6 pavement, 2 x 2 flags with joint grooves, CleanSurface = pressure wash.
- CinemaAsphaltSlab: 16 x 16 x 0.3 asphalt (Asphalt material), tiles in both directions.
- CinemaDumpsterPad: 14 x 12 x 0.15 concrete pad, 2 x 2 panels, bevelled edges, CleanSurface = pressure wash.
"""

import math
import os
import sys

import bmesh

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_street import slab  # noqa: E402

PALETTE.update({
    "cin_line_wheat": ("E3CF96", 0.6, 0.0, "SmoothPlastic", 0),   # car park bay paint (wheat)
})

PAINT = 0.02


# ------------------------------------------------------------------ helpers
def paint_shape(a, role, loops, swatch, z0=0.0, z1=PAINT, keep=False):
    """Flat painted shape: loops = [outer, hole, ...] of (x, y) points, filled and extruded z0..z1."""
    bm = bmesh.new()
    edges = []
    for lp in loops:
        vs = [bm.verts.new((x, y, z0)) for x, y in lp]
        edges += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    faces = bm.faces[:]
    ext = bmesh.ops.extrude_face_region(bm, geom=faces)
    bmesh.ops.translate(bm, vec=(0, 0, z1 - z0), verts=[g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.dissolve_limit(bm, angle_limit=0.01, verts=bm.verts[:], edges=bm.edges[:])
    return a._finish(role, bm, swatch, keep=keep)


def footprint_block(a, role, pts, road, H, swatch, road_bev=0.14, bev=0.03):
    """Extrude a footprint polygon (x, y) from 0 to H. road = indices i of edges (i -> i+1) on the road side:
    their top edges get a rounded road_bev, every other visible edge a small bev (bottom edges stay sharp)."""
    bm = bmesh.new()
    n = len(pts)
    b = [bm.verts.new((x, y, 0.0)) for x, y in pts]
    t = [bm.verts.new((x, y, H)) for x, y in pts]
    bm.faces.new(list(reversed(b)))
    bm.faces.new(t)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((b[i], b[j], t[j], t[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.edges.ensure_lookup_table()
    big = []
    for i in road:
        e = bm.edges.get((t[i], t[(i + 1) % n]))
        if e:
            big.append(e)
    if big:
        bmesh.ops.bevel(bm, geom=big, offset=road_bev, offset_type="OFFSET", segments=3, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    rest = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5
            and not all(v.co.z < 1e-4 for v in e.verts)]
    bmesh.ops.bevel(bm, geom=rest, offset=bev, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES",
                    clamp_overlap=True)
    return a._finish(role, bm, swatch)


# ------------------------------------------------------------------ paint
def bay_line(a, role, x):
    """One 0.5 x 26 line centred at x, running along Y, with a 1.6-wide T-tick at the aisle end (-Y)."""
    L, w, tick, tw = 26.0, 0.5, 1.6, 0.5
    y0, y1 = -L / 2, L / 2
    pts = [(x - w / 2, y1), (x - w / 2, y0 + tw), (x - tick / 2, y0 + tw), (x - tick / 2, y0), (x + tick / 2, y0),
           (x + tick / 2, y0 + tw), (x + w / 2, y0 + tw), (x + w / 2, y1)]
    return paint_shape(a, role, [pts], "cin_line_wheat")


def bay_lines(lib, name="CinemaParkingBayLines"):
    with lib.asset(name, category="Street", collision="Box",
                   notes="Painted lines for one 8-wide parking bay: two 0.5 x 26 wheat lines (centres 8 apart, so "
                         "7.5 clear between them) with a T-tick at the aisle end (-Y). 0.02 thick raised paint: set "
                         "the pivot on the asphalt top. Bay entrance = -Y, kerb end = +Y. For a row, place this once "
                         "and add CinemaParkingBayLine every 8 after it (two copies of this side by side would stack "
                         "a line on a line).") as a:
        bay_line(a, "LineL", -4.0)
        bay_line(a, "LineR", 4.0)


def bay_line_single(lib, name="CinemaParkingBayLine"):
    with lib.asset(name, category="Street", collision="Box",
                   notes="One bay line (0.5 x 26 + T-tick at the aisle end, -Y), wheat paint 0.02 thick. Extends a row "
                         "of CinemaParkingBayLines: one more every 8 studs.") as a:
        bay_line(a, "Line", 0.0)


def van_marking(lib, name="CinemaVanBayMarking"):
    hw = 1.1

    def lerp(p, q, y):
        return p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])

    V = [(-hw, 1), (-hw + 0.52, 1), (0, -0.33), (hw - 0.52, 1), (hw, 1), (0.28, -1), (-0.28, -1)]
    il0, il1 = (-hw + 0.52, -1), (0, 0.45)           # inner left leg line of the A
    ir0, ir1 = (hw - 0.52, -1), (0, 0.45)
    A_out = [(-hw, -1), il0, (lerp(il0, il1, -0.45), -0.45), (lerp(ir0, ir1, -0.45), -0.45), ir0, (hw, -1),
             (0.28, 1), (-0.28, 1)]
    A_hole = [(lerp(il0, il1, -0.05), -0.05), (0, 0.45), (lerp(ir0, ir1, -0.05), -0.05)]
    N = [(-hw, -1), (-0.62, -1), (-0.62, 0.3), (0.62, -1), (hw, -1), (hw, 1), (0.62, 1), (0.62, -0.3), (-0.62, 1),
         (-hw, 1)]
    with lib.asset(name, category="Street", collision="Box",
                   notes="The word VAN painted in the van bay: wheat paint letters 0.02 thick, 8 x 2 overall. Letters "
                         "stand up toward +Y, so the word reads from the aisle (-Y) looking into the bay; place it "
                         "near the bay entrance, centred between the bay lines, pivot on the asphalt top.") as a:
        for cx, loops, nm in ((-2.9, [V], "V"), (0.0, [A_out, A_hole], "A"), (2.9, [N], "N")):
            paint_shape(a, nm, [[(x + cx, y) for x, y in lp] for lp in loops], "cin_line_wheat")


# ------------------------------------------------------------------ kerbs
KERB_W, KERB_H, STONE = 1.0, 0.6, 4.0


def kerb(lib, L, name):
    n = int(round(L / STONE))
    with lib.asset(name, category="Street", collision="Box",
                   notes=f"Concrete kerb run {L:g} long (X) x {KERB_W:g} wide x {KERB_H:g} tall, {n} stones of "
                         f"{STONE:g} (bevelled ends make the joints). Road side = -Y (rounded top edge), pavement side "
                         f"+Y. Tiles along X every {L:g}; turn outside corners with CinemaKerbCorner.") as a:
        for i in range(n):
            x0 = -L / 2 + i * STONE
            pts = [(x0, -KERB_W / 2), (x0 + STONE, -KERB_W / 2), (x0 + STONE, KERB_W / 2), (x0, KERB_W / 2)]
            footprint_block(a, f"Stone{i}", pts, [0], KERB_H, "concrete")


def kerb_corner(lib, name="CinemaKerbCorner"):
    r, k = 0.6, 6
    h = KERB_W / 2
    arc = [(-h + r - r * math.sin(math.pi / 2 * j / k), -h + r - r * math.cos(math.pi / 2 * j / k)) for j in range(k + 1)]
    # arc runs from (-h + r, -h) round to (-h, -h + r)
    pts = [(h, -h), (h, h), (-h, h)] + arc[::-1]   # (-h, h) -> (-h, -h + r) -> ... -> (-h + r, -h) -> back to (h, -h)
    road = [2] + [3 + j for j in range(k)] + [3 + k]
    with lib.asset(name, category="Street", collision="Box",
                   notes=f"Outside kerb corner, {KERB_W:g} x {KERB_W:g} x {KERB_H:g}: road on the -X and -Y sides "
                         f"(rounded top edges, {r:g} radius on plan), pavement inside (+X +Y). Put it where a "
                         f"CinemaKerb run along X (road -Y) meets one along Y (road -X): rotate 90s for the other "
                         f"corners.") as a:
        footprint_block(a, "Body", pts, road, KERB_H, "concrete")


# ------------------------------------------------------------------ slabs
def pavement(lib, name="CinemaPavementSlab"):
    with lib.asset(name, category="Street", collision="Box",
                   notes="Pavement section 8 (X) x 6 (Y) x 0.6 (top 0.6 = the theater's ground slab top), 2 x 2 "
                         "flags with joint grooves; tiles along X every 8 (half joints at the ends). "
                         "CinemaPavementSlab_CleanSurface = pressure-wash tops (0.02 proud, joints stay un-washed). "
                         "Concrete material (ground slab).") as a:
        slab(a, 8.0, 6.0, 0.6, 2, 2, joint=0.2, ins_x=True)


def asphalt(lib, name="CinemaAsphaltSlab"):
    with lib.asset(name, category="Street", collision="Box",
                   notes="Asphalt car park slab 16 x 16 x 0.3, Asphalt material, tiles both ways every 16 (the 68 x 32 "
                         "car park = 4 x 2 tiles + a 4-wide strip, or scale the last column). Paint goes on top "
                         "(z 0.3).") as a:
        a.rbox("Slab", (-8, -8, 0.0), (8, 8, 0.3), "asphalt", bev=0.03)


def dumpster_pad(lib, name="CinemaDumpsterPad"):
    with lib.asset(name, category="Street", collision="Box",
                   notes="Concrete dumpster pad 14 (X) x 12 (Y) x 0.15, 2 x 2 panels with joint grooves and bevelled "
                         "edges. CinemaDumpsterPad_CleanSurface = pressure-wash tops. Concrete material (ground "
                         "slab).") as a:
        slab(a, 14.0, 12.0, 0.15, 2, 2, joint=0.2, bev=0.05)


if __name__ == "__main__":
    lib = Library("gen_cinema_lot")
    bay_lines(lib)
    bay_line_single(lib)
    van_marking(lib)
    kerb(lib, 8.0, "CinemaKerb8")
    kerb(lib, 16.0, "CinemaKerb16")
    kerb_corner(lib)
    pavement(lib)
    asphalt(lib)
    dumpster_pad(lib)
    lib.finish()
