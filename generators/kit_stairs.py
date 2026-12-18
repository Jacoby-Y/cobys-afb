"""Shell kit part 4: stairs, rails, porch, balcony, garage door bits, exposed beam (kit/KIT_SPEC.md).

Replaces the old Suburban House pieces (reference/suburban-house/HouseShell.py): build_stairs() Stair_Step_01..16, Stair_Skirt,
Stair_Handrail, Stair_WallRail, Stair_OpeningRailing; build_porch() CA_PressureWash_Porch, Porch_Step_1/2,
Porch_Post_L/R, Porch_Beam, Porch_Roof, Porch_Gutter; build_balcony() Balcony_Deck, Balcony_Beam, Balcony_Post_L/M/R,
Balcony_Railing; build_garage_bits() Garage_DoorTrim, Garage_Door, Garage_DoorTracks, Garage_Opener; build_walls()
Garage_MudroomStep; CA_PressureWash_GarageFloor, Garage_Threshold; Beam_KitchenDining, Beam_DiningFamily.

Brief
- Seen at standing height (avatar ~5) while walking up the stairs, along the upstairs gallery, on the porch and in the
  garage. Style A, clean realistic: white painted trim (risers, stringers, balusters, posts, casings), dark stained
  handrails and treads, real nosings, raised-panel sectional garage door, shingle courses as geometry.
- Numbers: stair 16 risers of 0.95 (1.2 -> 16.4), run 21/16, 4.7 wide between skirt boards (old house). Rail 3.0 above
  the nosing line; gallery rail 3.5 cap, posts 3.75; balcony rail 3.6. Porch 28 x 6.7 slab, top 1.2, two steps to
  grade (3 risers of 0.4), posts 1.3 in from each end, beam 11.8 - 13.45, shed roof 15.0 at the wall -> 12.6 at the eave
  10.5 out. Balcony 30 x 7.5, deck top 16.4 on 3 posts. Garage door 26 x 11 opening, door 26.4 x 11.15 behind it,
  4 sections, ceiling 13.0 above the garage floor.
- Silhouettes: stair = white sawtooth of risers under dark nosed treads between deep white skirt boards; rails = white
  balusters under a dark mushroom rail, square newels with dark caps; porch = two white columns under a beam and a
  low dark shingled shed roof with a white fascia and gutter; garage door = white panel grid with a window row.
- Collision: stair steps are one kept solid block each (Box per step = clean stepping, no slope). Treads, skirts and
  soffit don't collide. Stair handrail + porch: PreciseConvexDecomposition. Everything else Box, with thin detail
  (tracks, trim, gutters, shingles, wall rail) non-colliding so no merged mesh's bounding box blocks a walkway.
- Budget: stair <= 4,000; porch / garage door <= 5,000; others <= 2,500.
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "st3f_paint": ("27342C", 0.35, 0.25, "SmoothPlastic", 0),     # prewar stair: dark green enamel steel
    "st3f_nosing": ("5C6061", 0.5, 0.6, "SmoothPlastic", 0),      # worn cast nosing / pan lip
    "st3f_terrazzo": ("CEC9BE", 0.45, 0.0, "SmoothPlastic", 0),   # worn grey-white tread insert
    "st3f_terrazzo_dk": ("9C978D", 0.45, 0.0, "SmoothPlastic", 0),  # landing border band
    "st3f_wood": ("3D281B", 0.3, 0.0, "SmoothPlastic", 0),        # dark varnished handrail
    "st3f_terrazzo_w": ("BDB7AB", 0.5, 0.0, "SmoothPlastic", 0),  # worn walking path down the treads
    "st3f_soffit": ("E0D8C6", 0.8, 0.0, "SmoothPlastic", 0),      # old painted plaster soffit, yellowed
})

RISE, RUN, SW = 0.95, 21 / 16, 4.7        # old house stair
PCD = "PreciseConvexDecomposition"


# ------------------------------------------------------------------ geometry accumulator
class Acc:
    """Convex pieces (hulls of points) collected per (role, swatch, keep, collide) into one bmesh each."""

    def __init__(self, a):
        self.a = a
        self.bms = {}

    def hull(self, pts, sw, role=None, bev=0.0, keep=False, collide=True):
        key = (role or sw, sw, keep, collide)
        bm = self.bms.setdefault(key, bmesh.new())
        vs = [bm.verts.new(p) for p in pts]
        res = bmesh.ops.convex_hull(bm, input=vs, use_existing_faces=False)
        junk = list({v for v in res["geom_interior"] + res["geom_unused"] if isinstance(v, bmesh.types.BMVert)})
        if junk:
            bmesh.ops.delete(bm, geom=junk, context="VERTS")
        faces = [f for f in res["geom"] if isinstance(f, bmesh.types.BMFace) and f.is_valid]
        if not faces:
            return
        edges = list({e for f in faces for e in f.edges})
        out = bmesh.ops.dissolve_limit(bm, angle_limit=0.002, verts=[], edges=edges)
        faces = [f for f in out["region"] if f.is_valid]
        if bev > 0 and faces:
            bm.normal_update()
            sharp = [e for e in {e for f in faces for e in f.edges} if e.is_manifold and e.calc_face_angle(0) > 0.5]
            short = min(e.calc_length() for e in sharp) if sharp else 1
            bmesh.ops.bevel(bm, geom=sharp, offset=min(bev, short * 0.3), offset_type="OFFSET", segments=1,
                            profile=0.5, affect="EDGES", clamp_overlap=True)

    def box(self, lo, hi, sw, role=None, bev=0.03, keep=False, collide=True):
        self.hull([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])],
                  sw, role, bev, keep, collide)

    def run(self, xa, xb, za, zb, prof, sw, role=None, bev=0.0, keep=False, collide=True, y0=0.0):
        """Straight (possibly sloped) bar along X: profile (y, dz) placed at (xa, za) and (xb, zb)."""
        self.hull([(x, y0 + y, z + dz) for x, z in ((xa, za), (xb, zb)) for y, dz in prof], sw, role, bev, keep,
                  collide)

    def finish(self):
        for (role, sw, keep, collide), bm in self.bms.items():
            bm.normal_update()
            self.a._finish(role, bm, sw, keep=keep, collide=collide)


def sym(pts):
    """Mirror a half profile [(y, dz), ...] given for y >= 0 into a full one."""
    return [(s * y, dz) for y, dz in pts for s in ((1, -1) if y else (1,))]


RAIL_CAP = sym([(0.18, 0.0), (0.18, 0.1), (0.13, 0.22), (0.06, 0.275), (0.0, 0.29)])   # mushroom handrail
RAIL_SHOE = sym([(0.09, -0.1), (0.09, 0.02)])


def clip(poly, axis, val, keep_ge):
    """Sutherland-Hodgman clip of a convex 2D polygon against axis >= val (keep_ge) or <= val."""
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ina = (a[axis] >= val) if keep_ge else (a[axis] <= val)
        inb = (b[axis] >= val) if keep_ge else (b[axis] <= val)
        if ina:
            out.append(a)
        if ina != inb:
            t = (val - a[axis]) / (b[axis] - a[axis])
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return out


def no_collide(a, keep_roles=()):
    """Mark every part non-colliding except roles listed (merged meshes keep the first part's flag)."""
    for ob in a.parts:
        if not any(ob.name.split(".")[0].endswith("_" + r) for r in keep_roles):
            ob["collide"] = False


def note_refs(a, refs, axes="x right, y back (+Y, away from the front), z up"):
    """Append 'label at pivot + (dx, dy, dz)' notes, computed from the built geometry (asset-local coords)."""
    lo, hi = bbox(a.rec["objects"])
    if a.rec.get("pivot") == "wall":
        pv = Vector(((lo.x + hi.x) / 2, hi.y, (lo.z + hi.z) / 2))
    else:
        pv = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    bits = []
    for label, p in refs:
        d = Vector(p) - pv
        bits.append(f"{label} at pivot + ({d.x:+.2f}, {d.y:+.2f}, {d.z:+.2f})")
    a.rec["notes"] += " Offsets (" + axes + "): " + "; ".join(bits) + "."


# ================================================================== stairs
def stair(lib, name, n, rise=RISE, run=RUN, W=SW):
    L, H = n * run, n * rise
    with lib.asset(name, category="ShellStairs", collision="Box",
                   notes=(f"Straight stair, {n} risers of {rise:g}, run {run:.4f}, {W:g} wide between the skirt "
                          f"boards, rises toward +X, total rise {H:.2f}. The top tread is flush with the upper floor "
                          f"(finish to finish). Each step is a kept solid block {name}_StepNN (Box collision, so "
                          f"stepping is clean); treads, skirts and soffit are non-colliding. Open underneath "
                          f"(sloped soffit).")) as a:
        acc = Acc(a)
        for i in range(1, n + 1):
            x0, x1, top = (i - 1) * run, i * run, i * rise
            zb = max(0.0, top - rise - 0.15)
            acc.box((x0, -W / 2, zb), (x1, W / 2, top - 0.03), "trim", role=f"Step{i:02d}", keep=True, bev=0.0)
            t = a.rbox("Tread", (x0 - 0.12, -W / 2 - 0.02, top - 0.12), (x1, W / 2 + 0.02, top), "stair_tread",
                       bev=0.045, seg=2)
            t["collide"] = False
            # cove moulding under the nosing
            acc.hull([(x, y, z) for y in (-W / 2 + 0.01, W / 2 - 0.01)
                      for x, z in ((x0 + 0.01, top - 0.12), (x0 - 0.07, top - 0.12), (x0 + 0.01, top - 0.2))],
                     "trim", "Skirt", collide=False)
        # skirt / stringer boards both sides: top 0.45 over the nosing line, bottom under the soffit
        def zn(x):
            return (x / run + 1) * rise

        def zs(x):            # soffit top line (back-bottom corners of the step blocks)
            return (x / run) * rise - rise - 0.15

        poly = [(0, zn(0) + 0.45), (L, zn(L) + 0.45), (L, zs(L) - 0.1), (0, zs(0) - 0.1)]
        poly = clip(clip(poly, 1, 0.0, True), 1, H + 0.6, False)
        for s in (-1, 1):
            y0, y1 = sorted((s * (W / 2 - 0.03), s * (W / 2 + 0.16)))
            acc.hull([(x, y, z) for x, z in poly for y in (y0, y1)], "trim", "Skirt", bev=0.03, collide=False)
            # cap moulding on the top edge of the skirt
            y2, y3 = sorted((s * (W / 2 + 0.1), s * (W / 2 + 0.22)))
            top = clip([(0, zn(0) + 0.33), (L, zn(L) + 0.33), (L, zn(L) + 0.47), (0, zn(0) + 0.47)], 1, H + 0.6,
                       False)
            acc.hull([(x, y, z) for x, z in top for y in (y2, y3)], "trim", "Skirt", bev=0.03, collide=False)
        soff = clip(clip([(0, zs(0)), (L, zs(L)), (L, zs(L) - 0.08), (0, zs(0) - 0.08)], 1, 0.0, True), 0, L, False)
        acc.hull([(x, y, z) for x, z in soff for y in (-W / 2 + 0.01, W / 2 - 0.01)], "ceiling", "Soffit",
                 collide=False)
        acc.finish()
    note_refs(a, [("bottom riser face, stair centre line, floor", (0, 0, 0)),
                  ("top edge (upper floor starts), floor level", (L, 0, H))])


def newel(acc, cx, z0, h):
    acc.box((cx - 0.32, -0.32, z0), (cx + 0.32, 0.32, z0 + 0.55), "trim", "Trim", bev=0.04)
    acc.box((cx - 0.29, -0.29, z0 + 0.5), (cx + 0.29, 0.29, z0 + 0.68), "trim", "Trim", bev=0.04)
    acc.box((cx - 0.25, -0.25, z0 + 0.6), (cx + 0.25, 0.25, z0 + h - 0.45), "trim", "Trim", bev=0.05)
    acc.box((cx - 0.29, -0.29, z0 + h - 0.5), (cx + 0.29, 0.29, z0 + h - 0.38), "trim", "Trim", bev=0.03)
    acc.box((cx - 0.32, -0.32, z0 + h - 0.4), (cx + 0.32, 0.32, z0 + h - 0.2), "rail", "Rail", bev=0.04)
    acc.hull([(cx + sx * r, sy * r, z) for r, z in ((0.3, z0 + h - 0.21), (0.1, z0 + h)) for sx in (-1, 1)
              for sy in (-1, 1)], "rail", "Rail", bev=0.02)


def stair_rail(lib, name, n, rise=RISE, run=RUN, W=SW):
    L, H = n * run, n * rise

    def zn(x):
        return (x / run + 1) * rise

    def zr(x):                # underside of the rail cap
        return zn(x) + 2.88

    with lib.asset(name, category="ShellStairs", collision=PCD,
                   notes=(f"Handrail run for the open side of the {n}-riser stair: bottom newel on the floor, top "
                          f"newel on the upper floor, 2 balusters per tread, mushroom rail 3.0 above the nosing "
                          f"line. Same X extent as StairStraight{n}, so put its pivot at the stair pivot moved "
                          f"sideways by +-{W / 2 - 0.3:.2f} (inside the skirt board) and turn it to match.")) as a:
        acc = Acc(a)
        xa, xb = 0.2, L - 0.32
        newel(acc, xa, 0.0, 4.8)
        newel(acc, xb, H, 4.4)
        acc.run(xa, xb, zr(xa), zr(xb), RAIL_CAP, "rail", "Rail", bev=0.02)
        acc.run(xa, xb, zr(xa), zr(xb), RAIL_SHOE, "rail", "Rail")
        for i in range(1, n):
            for dx in (-0.33, 0.33):
                x = (i - 0.5) * run + dx
                if x < 0.52 + 0.12 or x > L - 0.64 - 0.12:
                    continue
                z0 = i * rise - 0.02
                acc.box((x - 0.095, -0.095, z0), (x + 0.095, 0.095, z0 + 0.45), "trim", "Trim", bev=0.02)
                acc.box((x - 0.065, -0.065, z0 + 0.4), (x + 0.065, 0.065, zr(x) - 0.05), "trim", "Trim", bev=0.0)
        acc.finish()


def wall_rail(lib, name, n, rise=RISE, run=RUN):
    L = n * run

    def zc(x):                # rail centre
        return (x / run + 1) * rise + 3.0

    with lib.asset(name, category="ShellStairs", collision="Box", pivot="wall",
                   notes=(f"Wall-mounted handrail for the wall side of the {n}-riser stair: round rail 0.32 off "
                          f"the wall, returned into the wall at both ends, steel brackets. Wall pivot (back = wall "
                          f"face). Non-colliding.")) as a:
        xa, xb = 0.7, L - 1.4
        y = -0.32
        a.tube("Rail", (xa, y, zc(xa)), (xb, y, zc(xb)), 0.13, 0.13, "rail", seg=12, cap_round=1.0)
        for x in (xa, xb):
            a.tube("Rail", (x, y, zc(x)), (x, 0.0, zc(x)), 0.13, 0.13, "rail", seg=12)
            a.lathe("Rose", [(0, 0), (0.2, 0), (0.2, 0.025), (0.15, 0.06), (0, 0.06)], "steel_dk", seg=16,
                    loc=(x, 0.0, zc(x)), rot=(R(90), 0, 0))
        nb = max(2, round((xb - xa) / 5.5) + 1)
        for j in range(nb):
            x = xa + 0.9 + j * (xb - xa - 1.8) / (nb - 1)
            zb = zc(x) - 0.4
            a.lathe("Rose", [(0, 0), (0.15, 0), (0.15, 0.025), (0.11, 0.05), (0, 0.05)], "steel_dk", seg=16,
                    loc=(x, 0.0, zb), rot=(R(90), 0, 0))
            a.tube("Bracket", (x, -0.03, zb), (x, y, zb), 0.035, 0.035, "steel_dk", seg=8)
            a.tube("Bracket", (x, y, zb - 0.035), (x, y, zc(x) - 0.1), 0.035, 0.03, "steel_dk", seg=8)
            a.rbox("Bracket", (x - 0.1, y - 0.06, zc(x) - 0.15), (x + 0.1, y + 0.06, zc(x) - 0.08), "steel_dk",
                   bev=0.02)
        no_collide(a)
    note_refs(a, [("stair bottom riser face at floor level, wall face", (0, 0, 0))],
              axes="x along the stair, y back = into the wall, z up")


def gallery_rail(lib, name, L):
    with lib.asset(name, category="ShellStairs", collision="Box",
                   notes=(f"Upstairs gallery / open hall railing, {L:g} long post centre to post centre (posts on "
                          f"the grid points), cap rail 3.5, posts 3.75. Stands on the floor finish.")) as a:
        acc = Acc(a)
        posts = [-L / 2, L / 2] + ([0.0] if L >= 12 else [])
        for px in posts:
            acc.box((px - 0.25, -0.25, 0), (px + 0.25, 0.25, 0.32), "trim", "Trim", bev=0.03)
            acc.box((px - 0.21, -0.21, 0.28), (px + 0.21, 0.21, 3.6), "trim", "Trim", bev=0.04)
            acc.box((px - 0.27, -0.27, 3.56), (px + 0.27, 0.27, 3.75), "rail", "Rail", bev=0.04)
        posts.sort()
        for p, q in zip(posts, posts[1:]):
            s0, s1 = p + 0.18, q - 0.18
            acc.box((s0, -0.11, 0), (s1, 0.11, 0.22), "trim", "Trim", bev=0.03)
            acc.box((s0, -0.1, 3.1), (s1, 0.1, 3.26), "trim", "Trim", bev=0.02)
            acc.run(s0, s1, 3.22, 3.22, RAIL_CAP, "rail", "Rail", bev=0.02)
            span = s1 - s0 - 0.06
            m = math.ceil(span / 0.48)
            for j in range(m):
                x = s0 + 0.03 + (j + 0.5) * span / m
                acc.box((x - 0.07, -0.07, 0.2), (x + 0.07, 0.07, 3.12), "trim", "Trim", bev=0.015)
        acc.finish()


def balcony_rail(lib, name, L):
    with lib.asset(name, category="ShellPorch", collision="Box",
                   notes=(f"Exterior balcony / deck railing, {L:g} long post centre to post centre, top 3.6. "
                          f"Stands on the deck top.")) as a:
        acc = Acc(a)
        for px in (-L / 2, L / 2):
            acc.box((px - 0.25, -0.25, 0), (px + 0.25, 0.25, 3.62), "trim", "Trim", bev=0.04)
            acc.box((px - 0.31, -0.31, 3.58), (px + 0.31, 0.31, 3.68), "trim", "Trim", bev=0.03)
            acc.hull([(px + sx * r, sy * r, z) for r, z in ((0.31, 3.66), (0.08, 3.82)) for sx in (-1, 1)
                      for sy in (-1, 1)], "trim", "Trim", bev=0.015)
        s0, s1 = -L / 2 + 0.22, L / 2 - 0.22
        acc.box((s0, -0.12, 0.3), (s1, 0.12, 0.5), "trim", "Trim", bev=0.03)
        acc.box((s0, -0.12, 3.18), (s1, 0.12, 3.42), "trim", "Trim", bev=0.03)
        acc.box((s0, -0.3, 3.4), (s1, 0.3, 3.54), "trim", "Trim", bev=0.035)
        span = s1 - s0 - 0.06
        m = math.ceil(span / 0.5)
        for j in range(m):
            x = s0 + 0.03 + (j + 0.5) * span / m
            acc.box((x - 0.075, -0.075, 0.46), (x + 0.075, 0.075, 3.22), "trim", "Trim", bev=0.015)
        acc.finish()


def exposed_beam(lib, name, L):
    with lib.asset(name, category="ShellStairs", collision="Box",
                   notes=(f"Painted exposed ceiling beam, {L:g} long, 0.8 wide, 1.2 deep (old open-plan beams). "
                          f"Top is the ceiling plane: place the pivot 1.2 below the ceiling.")) as a:
        acc = Acc(a)
        acc.box((-L / 2, -0.4, 0), (L / 2, 0.4, 1.2), "trim", "Body", bev=0.06)
        for s in (-1, 1):       # small cove moulding where the beam meets the ceiling
            acc.hull([(x, y, z) for x in (-L / 2 + 0.02, L / 2 - 0.02)
                      for y, z in ((s * 0.38, 1.2), (s * 0.56, 1.2), (s * 0.38, 1.02))], "trim", "Body")
            acc.box((-L / 2 + 0.02, min(s * 0.36, s * 0.42), 0.1), (L / 2 - 0.02, max(s * 0.36, s * 0.42), 0.16),
                    "trim", "Body", bev=0.02)   # bead line on each face
        acc.finish()


# ================================================================== prewar walk-up stair (Apt 3F, 1.5 studs/ft)
# Switchback: each 16-stud storey = two flights of 8 rise with a half landing. Each flight: 12 risers of 2/3
# (8"), 12 runs of 1.4375 (11.5") = 17.25 long, the 12th run being the top tread flush with the landing / floor
# (same convention as StairStraight16). 5.85 wide over the stringer flanges, 5.41 clear between the webs.
# Flight frame: rises toward +X from the bottom riser line x = 0; open (well) side = -Y, wall side = +Y.
PW_N, PW_H, PW_L, PW_W = 12, 8.0, 17.25, 5.85
PW_R, PW_T = PW_H / PW_N, PW_L / PW_N
PW_FL = 0.22                              # stringer channel flange depth (toes out)
PW_WC = PW_W - 2 * PW_FL                  # clear width between stringer webs
PW_WELL = 1.8                             # gap between the two flights' flange toes
PW_YB = -(PW_WC / 2 + PW_FL / 2)          # baluster / post line: centre of the well-side top flange
PW_RH = 4.25                              # handrail top above the nosing line (34")
PW_PX = 0.3                               # post centres: x = -0.3 (bottom newel) and L + 0.3 (top post)
PW_LR = PW_WELL + PW_FL                   # landing rail: post centre to post centre across the well
PW_LH = 4.5                               # landing guard rail top (36")
PW_LT = 1.0                               # landing depth: top of finish above the bottom of the header
PW_PIVOT = {}                             # asset name -> pivot (bbox bottom centre) in the build frame
HAND = sym([(0.15, 0.0), (0.15, 0.07), (0.13, 0.17), (0.08, 0.235), (0.0, 0.26)])   # rounded wood handrail
CORE = sym([(0.1, -0.06), (0.1, 0.01)])                                              # steel core bar under it


def pw_zn(x):
    """Nosing line (through every nosing) of the prewar flight."""
    return (x / PW_T + 1) * PW_R


def pivot_of(a):
    lo, hi = bbox(a.rec["objects"])
    return Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))


def stair_prewar(lib, name):
    n, r, t, L, H, Wc = PW_N, PW_R, PW_T, PW_L, PW_H, PW_WC

    def zt(x):                 # stringer top edge: 0.3 over the nosing line, level 0.3 over the top floor
        return min(pw_zn(x) + 0.3, H + 0.3)

    def zb(x):                 # stringer bottom edge: under the step blocks' sawtooth soffit
        return (x / t) * r - r - 0.25

    with lib.asset(name, category="ShellStairs", collision="Box",
                   notes=(f"Prewar walk-up stair flight (Apt 3F, 1.5 studs/ft): {n} risers of {r:.4f} (8\"), {n} "
                          f"runs of {t:.4f} (11.5\") = {L:g} long, total rise {H:g}; the top tread is flush with "
                          f"the landing / floor (finish to finish), which starts at x = {L:g} from the bottom "
                          f"riser. {PW_W:g} wide over the stringer flanges ({Wc:.2f} clear). Steel-pan treads with "
                          f"a worn terrazzo insert and cast nosing, dark green enamel risers, closed C-channel "
                          f"stringers both sides (toes out), painted plaster soffit. Rises toward +X; open/well side = -Y (front), wall "
                          f"side = +Y. Each step is a kept solid block {name}_StepNN (Box collision, clean "
                          f"stepping); inserts, nosings and stringers don't collide. Pair with StairPrewarRail8 "
                          f"(offset below), StairPrewarLanding, StairPrewarLandingRail.")) as a:
        acc = Acc(a)
        for i in range(1, n + 1):
            x0, x1, top = (i - 1) * t, i * t, i * r
            xb = x1 + 0.05 if i < n else L
            acc.box((x0 + 0.05, -Wc / 2 - 0.02, max(0.0, top - r - 0.15)), (xb, Wc / 2 + 0.02, top - 0.03),
                    "st3f_paint", role=f"Step{i:02d}", keep=True, bev=0.0)
            # cast nosing / pan lip (slightly proud of the worn insert), then the terrazzo-look insert
            acc.box((x0 - 0.07, -Wc / 2 - 0.01, top - 0.16), (x0 + 0.16, Wc / 2 + 0.01, top), "st3f_nosing",
                    "Nosing", bev=0.03, collide=False)
            xe = xb + (0.02 if i < n else 0.0)
            wp = Wc * 0.3                            # worn path: middle 60 %, a hair lower and greyer
            for ya, yb_ in ((-Wc / 2 + 0.005, -wp), (wp, Wc / 2 - 0.005)):
                acc.box((x0 + 0.15, ya, top - 0.1), (xe, yb_, top - 0.015), "st3f_terrazzo", "Tread", bev=0.02,
                        collide=False)
            acc.box((x0 + 0.15, -wp - 0.01, top - 0.1), (xe, wp + 0.01, top - 0.025), "st3f_terrazzo_w",
                    "TreadWorn", bev=0.0, collide=False)
        # closed C-channel stringers: web against the step ends, flanges pointing away from the stair
        xs = -0.1
        poly = [(xs, zt(xs)), (L, pw_zn(L) + 0.3), (L, zb(L)), (xs, zb(xs))]
        poly = clip(clip(poly, 1, 0.0, True), 1, H + 0.3, False)
        xk = L - t                                   # stringer top turns level here
        xg = t * (1 + 0.25 / r)                      # bottom edge meets the floor here
        # painted plaster soffit under the pans, between the stringer webs
        zsf = lambda x: (x / t) * r - r - 0.15  # noqa: E731  (back-bottom corners of the step blocks)
        sf = clip(clip([(0.0, zsf(0.0)), (L, zsf(L)), (L, zsf(L) - 0.06), (0.0, zsf(0.0) - 0.06)], 1, 0.0, True),
                  0, L, False)
        acc.hull([(x, y, z) for x, z in sf for y in (-Wc / 2, Wc / 2)], "st3f_soffit", "Soffit", collide=False)
        for s in (-1, 1):
            w0, w1 = sorted((s * (Wc / 2 - 0.01), s * (Wc / 2 + 0.07)))
            acc.hull([(x, y, z) for x, z in poly for y in (w0, w1)], "st3f_paint", "Stringer", bev=0.02,
                     collide=False)
            f0, f1 = sorted((s * Wc / 2, s * PW_W / 2))
            for (xa, za), (xb_, zb_) in (((xs, zt(xs)), (xk + 0.04, H + 0.3)), ((xk - 0.04, H + 0.3), (L, H + 0.3))):
                acc.hull([(x, y, z) for x, z_ in ((xa, za), (xb_, zb_)) for z in (z_ - 0.08, z_) for y in (f0, f1)],
                         "st3f_paint", "Stringer", bev=0.02, collide=False)
            acc.hull([(x, y, z) for x, z_ in ((xg, 0.0), (L, zb(L))) for z in (z_, z_ + 0.08) for y in (f0, f1)],
                     "st3f_paint", "Stringer", bev=0.02, collide=False)
            acc.box((xs, f0, 0.0), (xs + 0.08, f1, zt(xs) - 0.04), "st3f_paint", "Stringer", bev=0.02,
                    collide=False)                    # plumb-cut end plate at the foot
            acc.box((xs - 0.02, f0, 0.0), (xg - 0.1, f1, 0.06), "st3f_paint", "Stringer", bev=0.02,
                    collide=False)                    # base angle bolted to the floor
            for k in range(1, 6):                    # rivet / bolt heads along the web
                x = k * L / 6
                zc = (zt(x) + zb(x)) / 2
                yo0, yo1 = sorted((s * (Wc / 2 + 0.06), s * (Wc / 2 + 0.1)))
                acc.box((x - 0.06, yo0, zc - 0.06), (x + 0.06, yo1, zc + 0.06), "st3f_paint", "Stringer",
                        bev=0.015, collide=False)
        acc.finish()
    PW_PIVOT[name] = pivot_of(a)
    note_refs(a, [("bottom riser line, flight centre line, floor (reference point R)", (0, 0, 0)),
                  ("top: landing / floor edge at the flight centre line", (L, 0, H))],
              axes="x along the rise, y toward the wall side, z up")


def cast_newel(acc, cx, cy, z0, top):
    """Cast-iron newel: plinth, base moulding, tapered panelled shaft, necking, cap and ball finial."""
    def sq(h, za, zb_, bev, h2=None):
        h2 = h if h2 is None else h2
        acc.hull([(cx + sx * hh, cy + sy * hh, z) for hh, z in ((h, za), (h2, zb_)) for sx in (-1, 1)
                  for sy in (-1, 1)], "st3f_paint", "Newel", bev=bev)
    sq(0.31, z0, z0 + 0.3, 0.03)
    sq(0.28, z0 + 0.28, z0 + 0.4, 0.03, 0.24)
    sq(0.22, z0 + 0.38, top - 0.62, 0.025, 0.19)
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):        # raised panel on each face
        za, zb_ = z0 + 0.75, top - 1.15
        if sx:
            x0, x1 = sorted((cx + sx * 0.18, cx + sx * 0.235))
            acc.box((x0, cy - 0.13, za), (x1, cy + 0.13, zb_), "st3f_paint", "Newel", bev=0.015)
        else:
            y0, y1 = sorted((cy + sy * 0.18, cy + sy * 0.235))
            acc.box((cx - 0.13, y0, za), (cx + 0.13, y1, zb_), "st3f_paint", "Newel", bev=0.015)
    sq(0.23, top - 0.64, top - 0.54, 0.02)
    sq(0.27, top - 0.56, top - 0.4, 0.03, 0.3)
    sq(0.3, top - 0.42, top - 0.3, 0.03)
    acc.hull([(cx + 0.13 * math.cos(u) * math.cos(v), cy + 0.13 * math.sin(u) * math.cos(v),
               top - 0.17 + 0.13 * math.sin(v)) for u in (k * math.tau / 10 for k in range(10))
              for v in (-1.2, -0.6, 0.0, 0.6, 1.2)], "st3f_paint", "Newel")
    sq(0.1, top - 0.32, top - 0.27, 0.01, 0.06)


def square_post(acc, cx, cy, z0, top):
    """Plain square steel landing post with a base plate and a moulded cap."""
    def sq(h, za, zb_, bev, h2=None):
        h2 = h if h2 is None else h2
        acc.hull([(cx + sx * hh, cy + sy * hh, z) for hh, z in ((h, za), (h2, zb_)) for sx in (-1, 1)
                  for sy in (-1, 1)], "st3f_paint", "Newel", bev=bev)
    sq(0.26, z0, z0 + 0.06, 0.02)
    sq(0.18, z0 + 0.04, top - 0.2, 0.025)
    sq(0.23, top - 0.22, top - 0.1, 0.03)
    sq(0.21, top - 0.12, top, 0.03, 0.08)


def stair_prewar_rail(lib, name, flight):
    L, H = PW_L, PW_H
    y = PW_YB

    def hb(x):                 # handrail bottom (wood) line
        return pw_zn(x) + PW_RH - 0.26

    def zst(x):                # top of the well-side stringer flange the balusters stand on
        return min(pw_zn(x) + 0.3, H + 0.3)

    with lib.asset(name, category="ShellStairs", collision=PCD,
                   notes=(f"Railing for the open (well) side of {flight}: square painted steel balusters welded "
                          f"onto the stringer's top flange, steel core bar and a rounded dark varnished wood "
                          f"handrail {PW_RH:g} (34\") above the nosing line, cast-iron newel on the floor at the "
                          f"bottom, plain square steel post on the landing at the top. Built in the flight's "
                          f"frame: post centres at x = -{PW_PX:g} and {L:g} + {PW_PX:g} from the bottom riser, "
                          f"on the line y = {PW_YB:.3f} (well side).")) as a:
        acc = Acc(a)
        xa, xb = -PW_PX, L + PW_PX
        top_a = hb(xa) + 0.26 + 0.75
        cast_newel(acc, xa, y, 0.0, top_a)
        square_post(acc, xb, y, H, hb(xb) + 0.26 + 0.3)
        acc.run(xa, xb, hb(xa), hb(xb), HAND, "st3f_wood", "Handrail", bev=0.02, y0=y)
        acc.run(xa, xb, hb(xa), hb(xb), CORE, "st3f_paint", "Baluster", y0=y)
        x0, x1 = xa + 0.42, xb - 0.32
        m = math.ceil((x1 - x0) / 0.62)
        for j in range(m + 1):
            x = x0 + j * (x1 - x0) / m
            zb_ = zst(x) - 0.03
            acc.box((x - 0.05, y - 0.05, zb_), (x + 0.05, y + 0.05, hb(x) - 0.03), "st3f_paint", "Baluster",
                    bev=0.0)
            acc.box((x - 0.08, y - 0.08, zb_ + 0.02), (x + 0.08, y + 0.08, zb_ + 0.12), "st3f_paint", "Baluster",
                    bev=0.015)
        acc.finish()
    off = pivot_of(a) - PW_PIVOT[flight]
    a.rec["notes"] += (f" Place at the {flight} pivot + ({off.x:+.3f}, {off.y:+.3f}, {off.z:+.3f}) in the flight's "
                       f"axes (x along the rise, y toward the wall side), same turn.")
    note_refs(a, [("flight reference point R (bottom riser line, flight centre line, floor)", (0, 0, 0))],
              axes="x along the rise, y toward the wall side, z up")
    return off


def stair_prewar_landing(lib, name):
    W = 2 * PW_W + PW_WELL        # spans both flights and the well
    D = PW_W
    T = PW_LT
    with lib.asset(name, category="ShellStairs", collision="Box",
                   notes=(f"Half landing for the prewar switchback stair: {W:g} wide (two {PW_W:g} flights + the "
                          f"{PW_WELL:g} well) x {D:g} deep, finish top {T:g} above the bottom of the steel header. "
                          f"Front (-Y) = the nosing edge the flights meet: cast nosing, C-channel header, "
                          f"terrazzo finish ({name}_CleanFloor, darker border {name}_CleanFloorBorder), channel joists underneath. "
                          f"Back and sides go against the stair hall walls.")) as a:
        acc = Acc(a)
        hw, y0, y1 = W / 2, -D / 2, D / 2
        # pan / slab body (collides)
        acc.box((-hw, y0 + 0.06, 0.45), (hw, y1, T - 0.03), "st3f_paint", "Body", bev=0.02)
        # front header channel, flanges toward the back (under the landing)
        acc.box((-hw, y0, 0.0), (hw, y0 + 0.08, T - 0.15), "st3f_paint", "Body", bev=0.02)
        acc.box((-hw, y0, 0.0), (hw, y0 + 0.3, 0.08), "st3f_paint", "Body", bev=0.02)
        # back channel and joists (front to back) under the pan
        acc.box((-hw, y1 - 0.3, 0.0), (hw, y1, 0.47), "st3f_paint", "Body", bev=0.02)
        for x in (-hw + 0.15, -PW_WELL / 2 - 0.1, PW_WELL / 2 + 0.1, hw - 0.15,
                  -hw + PW_W / 2, hw - PW_W / 2):
            acc.box((x - 0.1, y0 + 0.06, 0.08), (x + 0.1, y1 - 0.28, 0.47), "st3f_paint", "Body", bev=0.02)
        # cast nosing along the front edge, then terrazzo: dark border band + light field
        acc.box((-hw, y0 - 0.07, T - 0.16), (hw, y0 + 0.16, T), "st3f_nosing", "Nosing", bev=0.03, collide=False)
        bw = 0.45
        zf0, zf1 = T - 0.1, T - 0.015
        for lo, hi in (((-hw, y0 + 0.15, zf0), (hw, y0 + 0.15 + bw, zf1)), ((-hw, y1 - bw, zf0), (hw, y1, zf1)),
                       ((-hw, y0 + 0.15 + bw, zf0), (-hw + bw, y1 - bw, zf1)),
                       ((hw - bw, y0 + 0.15 + bw, zf0), (hw, y1 - bw, zf1))):
            acc.box(lo, hi, "st3f_terrazzo_dk", "CleanFloorBorder", bev=0.0, collide=False)
        acc.box((-hw + bw, y0 + 0.15 + bw, zf0), (hw - bw, y1 - bw, zf1 + 0.0), "st3f_terrazzo", "CleanFloor",
                bev=0.0, collide=False)
        acc.finish()
    note_refs(a, [("front nosing edge centre at the finish top (meets the flights' x = L line)", (0, y0, T))],
              axes="x along the edge, y back (away from the flights), z up")


def stair_prewar_landing_rail(lib, name):
    C = PW_LR
    with lib.asset(name, category="ShellStairs", collision="Box",
                   notes=(f"Short guard rail across the stair well at a landing or floor edge: {C:.2f} post centre "
                          f"to post centre (between one flight's top post and the next flight's newel, both on the "
                          f"line {PW_PX:g} in from the nosing edge), top {PW_LH:g} (36\"). No posts of its own: the "
                          f"ends run into the flight rails' posts. Same balusters, core bar and wood handrail as "
                          f"StairPrewarRail8.")) as a:
        acc = Acc(a)
        e = C / 2 - 0.12
        hb = PW_LH - 0.26
        acc.run(-e, e, hb, hb, HAND, "st3f_wood", "Handrail", bev=0.02)
        acc.run(-e, e, hb, hb, CORE, "st3f_paint", "Baluster")
        acc.box((-e, -0.07, 0.0), (e, 0.07, 0.08), "st3f_paint", "Baluster", bev=0.02)
        m = 3
        for j in range(m):
            x = -e + (j + 0.5) * 2 * e / m
            acc.box((x - 0.05, -0.05, 0.06), (x + 0.05, 0.05, hb - 0.03), "st3f_paint", "Baluster", bev=0.0)
        acc.finish()


# ================================================================== porch
def porch_post(acc, cx, cy, z0, z1, w=1.0, role="Trim"):
    h = w / 2
    acc.box((cx - h - 0.2, cy - h - 0.2, z0), (cx + h + 0.2, cy + h + 0.2, z0 + 0.55), "trim", role, bev=0.05)
    acc.box((cx - h - 0.13, cy - h - 0.13, z0 + 0.5), (cx + h + 0.13, cy + h + 0.13, z0 + 0.72), "trim", role,
            bev=0.06)
    acc.box((cx - h, cy - h, z0 + 0.6), (cx + h, cy + h, z1 - 0.55), "trim", role, bev=0.06)
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):     # recessed-panel look: raised flat panel on each face
        if sx:
            x0, x1 = sorted((cx + sx * (h - 0.02), cx + sx * (h + 0.04)))
            acc.box((x0, cy - h + 0.2, z0 + 1.3), (x1, cy + h - 0.2, z1 - 1.2), "trim", role, bev=0.02)
        else:
            y0, y1 = sorted((cy + sy * (h - 0.02), cy + sy * (h + 0.04)))
            acc.box((cx - h + 0.2, y0, z0 + 1.3), (cx + h - 0.2, y1, z1 - 1.2), "trim", role, bev=0.02)
    acc.box((cx - h - 0.07, cy - h - 0.07, z1 - 0.6), (cx + h + 0.07, cy + h + 0.07, z1 - 0.48), "trim", role,
            bev=0.03)
    acc.box((cx - h - 0.12, cy - h - 0.12, z1 - 0.5), (cx + h + 0.12, cy + h + 0.12, z1 - 0.22), "trim", role,
            bev=0.04)
    acc.box((cx - h - 0.2, cy - h - 0.2, z1 - 0.24), (cx + h + 0.2, cy + h + 0.2, z1), "trim", role, bev=0.05)


def porch(lib, name, W=28.0):
    D = 6.7                     # slab depth from the house face (y = 0) out to -Y
    TOP = 1.2
    k = (15.0 - 12.6) / 10.5    # roof pitch (old PORCH_SLOPE)
    E = 10.5                    # eave line (roof edge) out from the house face
    RW = W / 2 + 1.0            # roof half width (old roof 30 for a 28 porch)

    def zt(y):                  # roof deck top
        return 15.0 + k * y

    with lib.asset(name, category="ShellPorch", collision=PCD,
                   notes=(f"Front porch, {W:g} wide: concrete slab {D:g} deep with top {TOP:g} (= ground floor "
                          f"finish) and 2 steps down to grade (3 risers of 0.4), 2 square columns, beam, low shed "
                          f"roof (15.0 at the wall -> 12.6 at the eave, {E:g} out) with shingle courses, beadboard "
                          f"ceiling, fascia, gutter and downspout. Back edge (y max) goes against the house "
                          f"siding. {name}_CleanSurface = slab + step tops (pressure washed). Collision PCD; "
                          f"shingles, gutter and flashing are non-colliding.")) as a:
        acc = Acc(a)
        hw = W / 2
        # slab + steps
        acc.box((-hw, -D, 0), (hw, 0, TOP - 0.04), "concrete", "Slab", bev=0.06)
        acc.box((-hw, -D - 1.4, 0), (hw, -D + 0.02, TOP - 0.44), "concrete", "Slab", bev=0.06)
        acc.box((-hw, -D - 2.8, 0), (hw, -D - 1.38, TOP - 0.84), "concrete", "Slab", bev=0.06)
        for y0, y1, zt_ in ((-D, 0.0, TOP), (-D - 1.4, -D, TOP - 0.4), (-D - 2.8, -D - 1.4, TOP - 0.8)):
            acc.box((-hw + 0.03, y0 + 0.03, zt_ - 0.08), (hw - 0.03, y1 - (0.0 if y1 == 0 else 0.03), zt_),
                    "concrete", "CleanSurface", bev=0.03)
        # columns + beam
        py = -5.8
        for s in (-1, 1):
            porch_post(acc, s * (hw - 1.3), py, TOP, 11.8)
        acc.box((-hw, py - 0.6, 11.78), (hw, py + 0.6, 13.45), "trim", "Trim", bev=0.06)
        acc.box((-hw + 0.05, py - 0.7, 11.78), (hw - 0.05, py + 0.7, 11.9), "trim", "Trim", bev=0.03)
        # roof body (hidden core, its underside shows as the grooves between ceiling boards)
        acc.hull([(x, y, z) for x in (-RW, RW) for y in (-E, 0.0) for z in (zt(y) - 0.6, zt(y))],
                 "garage_seam", "Core")
        # beadboard ceiling boards (parallel to the house)
        nb = 26
        bw = E / nb
        for j in range(nb):
            y0, y1 = -E + 0.05 + j * bw, -E + 0.05 + (j + 1) * bw - 0.05
            y1 = min(y1, -0.02)
            acc.hull([(x, y, z) for x in (-RW + 0.05, RW - 0.05) for y in (y0, y1)
                      for z in (zt(y) - 0.65, zt(y) - 0.595)], "soffit", "Ceiling")
        # fascia, rake boards, frieze at the wall, flashing
        ze = zt(-E)
        acc.box((-RW - 0.12, -E - 0.14, ze - 0.8), (RW + 0.12, -E + 0.02, ze + 0.1), "trim", "Trim", bev=0.03)
        for s in (-1, 1):
            x0, x1 = sorted((s * (RW - 0.03), s * (RW + 0.12)))
            acc.hull([(x, y, z) for x in (x0, x1) for y in (-E - 0.14, 0.0) for z in (zt(y) - 0.8, zt(y) + 0.1)],
                     "trim", "Trim", bev=0.03)
        acc.box((-RW + 0.03, -0.2, zt(0) - 1.1), (RW - 0.03, 0.0, zt(0) - 0.6), "trim", "Trim", bev=0.03)
        acc.box((-RW - 0.12, -0.4, zt(0) - 0.02), (RW + 0.12, 0.05, zt(0) + 0.3), "gutter", "Flashing", bev=0.02,
                collide=False)
        # shingles: dark underlayment + staggered tab courses
        nrm = math.hypot(1, k)
        up = Vector((0, 1, k)).normalized()
        nv = Vector((0, -k, 1)).normalized()
        base = Vector((0, -E - 0.08, zt(-E)))
        Ls = E * nrm + 0.08

        def P(s, x, n_):
            q = base + up * s + nv * n_
            return (x, q.y, q.z)

        acc.hull([P(s, x, n_) for s in (0.0, Ls - 0.3) for x in (-RW - 0.06, RW + 0.06) for n_ in (-0.01, 0.012)],
                 "ridge", "Underlay", collide=False)
        Es, lap, tw, gap = 0.72, 0.3, 2.2, 0.07
        i = 0
        s0 = 0.0
        while s0 < Ls - 0.35:
            s1 = min(s0 + Es + lap, Ls - 0.25)
            off = (tw / 2) * (i % 2)
            x = -RW - 0.06 - off
            while x < RW + 0.06:
                xa, xb = max(x, -RW - 0.06), min(x + tw - gap, RW + 0.06)
                if xb - xa > 0.2:
                    acc.hull([P(s, xx, n_) for xx in (xa, xb) for s, n_ in
                              ((s0, 0.0), (s0, 0.08), (s1, 0.03), (s1, 0.0))], "roof", "Shingles", collide=False)
                x += tw
            s0 += Es
            i += 1
        # gutter (K style) along the eave + downspout at the +X end
        gz0, gz1 = ze - 0.62, ze - 0.06
        yb, yf = -E - 0.14, -E - 0.68
        acc.box((-RW - 0.15, yb - 0.04, gz0), (RW + 0.15, yb + 0.02, gz1), "gutter", "Gutter", bev=0.0, collide=False)
        acc.box((-RW - 0.15, yf, gz0), (RW + 0.15, yb, gz0 + 0.06), "gutter", "Gutter", bev=0.0, collide=False)
        acc.box((-RW - 0.15, yf, gz0), (RW + 0.15, yf + 0.06, gz1), "gutter", "Gutter", bev=0.0, collide=False)
        acc.box((-RW - 0.15, yf - 0.06, gz1 - 0.1), (RW + 0.15, yf + 0.06, gz1 + 0.02), "gutter", "Gutter",
                bev=0.02, collide=False)
        for s in (-1, 1):
            x0, x1 = sorted((s * (RW + 0.1), s * (RW + 0.16)))
            acc.box((x0, yf, gz0), (x1, yb, gz1 - 0.04), "gutter", "Gutter", bev=0.0, collide=False)
        acc.box((-RW - 0.1, yf + 0.06, gz0 + 0.06), (RW + 0.1, yb - 0.04, gz0 + 0.08), "gutter_in", "GutterIn",
                bev=0.0, collide=False)
        dx = RW - 0.55
        dy0, dy1 = yf + 0.1, yf + 0.45
        acc.box((dx - 0.2, dy0, 0.75), (dx + 0.2, dy1, gz0 + 0.03), "gutter", "Gutter", bev=0.03, collide=False)
        acc.hull([(x, y, z) for x in (dx - 0.2, dx + 0.2)
                  for y, z in ((dy0, 0.95), (dy1, 0.95), (dy1, 0.55), (dy0 - 0.9, 0.0), (dy0 - 0.9, 0.35),
                               (dy0 - 0.4, 0.8))], "gutter", "Gutter", bev=0.03, collide=False)
        for zz in (4.0, 9.0):   # straps
            acc.box((dx - 0.23, dy0 - 0.03, zz), (dx + 0.23, dy1 + 0.03, zz + 0.12), "gutter", "Gutter", bev=0.01,
                    collide=False)
        acc.finish()
    note_refs(a, [("house face (siding) at the porch centre, grade", (0, 0, 0)),
                  ("front door threshold line (porch top)", (0, 0, 1.2))])


def porch_post_asset(lib, name, h=10.6):
    with lib.asset(name, category="ShellPorch", collision="Box",
                   notes=(f"Square porch column {h:g} tall (slab top -> beam underside), base plinth and capital, "
                          f"raised panel on each face. Same column PorchA uses.")) as a:
        acc = Acc(a)
        porch_post(acc, 0, 0, 0.0, h)
        acc.finish()


# ================================================================== balcony
def balcony(lib, name, W=30.0, D=7.5, top=16.4):
    with lib.asset(name, category="ShellPorch", collision="Box",
                   notes=(f"Rear balcony deck {W:g} x {D:g}, deck top {top:g} above the post bases (= upper floor "
                          f"finish when the posts stand on grade 0), 3 posts, beam, joists, ledger, rim boards, "
                          f"plank deck. Back edge (y max) against the house siding. {name}_CleanSurface = deck "
                          f"planks (pressure washed). Posts are kept parts so each has its own Box; footings and "
                          f"post bases are non-colliding. Add BalconyRail8/12 on top.")) as a:
        acc = Acc(a)
        hw = W / 2
        py = -D + 0.4
        zbm0, zbm1 = top - 2.0, top - 1.15       # beam
        for tag, px in (("PostL", -hw + 0.4), ("PostM", 0.0), ("PostR", hw - 0.4)):
            acc.box((px - 0.65, py - 0.65, 0), (px + 0.65, py + 0.65, 0.45), "concrete", "Footing", bev=0.05,
                    collide=False)
            acc.box((px - 0.45, py - 0.45, 0.43), (px + 0.45, py + 0.45, 0.6), "blk_metal", "PostBase", bev=0.02,
                    collide=False)
            acc.box((px - 0.4, py - 0.4, 0.55), (px + 0.4, py + 0.4, zbm0 + 0.05), "trim", tag, bev=0.05, keep=True)
        acc.box((-hw, py - 0.42, zbm0), (hw, py + 0.42, zbm1), "trim", "Trim", bev=0.05)
        # joists, ledger, rim boards
        nj = round(W / 1.35)
        for j in range(nj + 1):
            x = -hw + 0.25 + j * (W - 0.5) / nj
            acc.box((x - 0.1, -D + 0.12, zbm1 - 0.05), (x + 0.1, -0.15, top - 0.2), "deck", "Joist", bev=0.0)
        acc.box((-hw + 0.1, -0.2, zbm1 - 0.1), (hw - 0.1, 0.02, top - 0.2), "trim", "Trim", bev=0.02)
        acc.box((-hw - 0.15, -D - 0.15, zbm1 - 0.1), (hw + 0.15, -D + 0.02, top - 0.15), "trim", "Trim", bev=0.03)
        for s in (-1, 1):
            x0, x1 = sorted((s * (hw - 0.02), s * (hw + 0.15)))
            acc.box((x0, -D, zbm1 - 0.1), (x1, 0.0, top - 0.15), "trim", "Trim", bev=0.03)
        # deck planks along X, staggered butt joints over joists
        npk = 13
        pw = D / npk
        jx = [-hw + 0.25 + j * (W - 0.5) / nj for j in range(nj + 1)]
        for p in range(npk):
            y0, y1 = -D + p * pw + 0.025, -D + (p + 1) * pw - 0.025
            cut = jx[nj // 2 + (3 if p % 2 else -3)]
            for xa, xb in ((-hw, cut - 0.03), (cut + 0.03, hw)):
                acc.box((xa, y0, top - 0.2), (xb, y1, top), "deck", "CleanSurface", bev=0.035)
        acc.finish()
    note_refs(a, [("house face (siding) at the deck centre, deck top", (0, 0, top))])


# ================================================================== garage
GW, GH = 26.0, 11.0          # opening
DW, DH = GW / 2 + 0.2, 11.15  # door half width, door height
TRX = 13.42                  # track centre x
CEIL = 13.0


def garage_door(lib, name, opened, windows=True):
    zO, yO = 11.41, 0.9       # open door: exterior face height, front edge y
    yC = 0.55                 # closed door: exterior face y (just behind the wall's inside face 0.5)

    def M(u, v, d):
        return (u, yO + v, zO + d) if opened else (u, yC + d, v)

    state = ("rolled up flat on the horizontal tracks under the ceiling (opening fully clear, 11 tall)" if opened
             else "closed in the opening")
    with lib.asset(name, category="ShellGarage", collision="Box",
                   notes=(f"Sectional garage door for the 26 x 11 opening, {state}: 4 raised-panel sections"
                          f"{' with a window row' if windows else ''}, exterior casing + drip cap, jamb liners, vinyl "
                          f"stops, vertical + curved + horizontal tracks with hangers to the ceiling ({CEIL:g} above "
                          f"the floor), torsion spring shaft with drums. {name}_Door (+ DoorSeam, DoorSeal, "
                          f"DoorHardware, CleanGlass) is the door leaf, kept separate so it can animate. Only the door "
                          f"collides. Pair with GarageOpenerA (same origin).")) as a:
        acc = Acc(a)

        def sbox(u0, u1, v0, v1, d0, d1, sw, role, bev=0.0, keep=True, collide=False):
            acc.hull([M(u, v, d) for u in (u0, u1) for v in (v0, v1) for d in (d0, d1)], sw, role, bev, keep, collide)

        def frustum(u0, u1, v0, v1, db, df, ins, sw, role):
            acc.hull([M(u, v, db) for u in (u0, u1) for v in (v0, v1)] +
                     [M(u, v, df) for u in (u0 + ins, u1 - ins) for v in (v0 + ins, v1 - ins)], sw, role, 0.0, True,
                     True)

        h = DH / 4
        npan, st = 8, 0.3
        pw = (2 * DW - 2 * 0.35 - (npan - 1) * st) / npan
        for k_ in range(4):
            v0, v1 = k_ * h, (k_ + 1) * h
            vb = v0 + (0.06 if k_ == 0 else 0.025)
            if k_ == 3 and windows:
                sbox(-DW, DW, vb, v0 + 0.45, 0, 0.15, "garage_door", "Door", 0.04, collide=True)
                sbox(-DW, DW, v1 - 0.4, v1 - 0.025, 0, 0.15, "garage_door", "Door", 0.04, collide=True)
                for j in range(npan + 1):
                    u0 = -DW if j == 0 else -DW + 0.35 + (j - 1) * (pw + st) + pw
                    u1 = u0 + (0.35 if j in (0, npan) else st)
                    sbox(u0 - 0.01, u1 + 0.01, v0 + 0.4, v1 - 0.35, 0, 0.15, "garage_door", "Door", 0.0,
                         collide=True)
                for j in range(npan):
                    u0 = -DW + 0.35 + j * (pw + st)
                    wa, wb, va, vbb = u0, u0 + pw, v0 + 0.45, v1 - 0.4
                    sbox(wa + 0.02, wb - 0.02, va + 0.02, vbb - 0.02, 0.06, 0.09, "glass", "CleanGlass", 0.0,
                         collide=True)
                    for (a0, a1, b0, b1) in ((wa - 0.12, wb + 0.12, va - 0.12, va), (wa - 0.12, wb + 0.12, vbb,
                                                                                       vbb + 0.12),
                                             (wa - 0.12, wa, va, vbb), (wb, wb + 0.12, va, vbb)):
                        sbox(a0, a1, b0, b1, -0.05, 0.02, "garage_door", "Door", 0.0, collide=True)
                    for (a0, a1, b0, b1) in ((wa, wb, va, va + 0.06), (wa, wb, vbb - 0.06, vbb),
                                             (wa, wa + 0.06, va, vbb), (wb - 0.06, wb, va, vbb)):   # glazing bead
                        sbox(a0, a1, b0, b1, 0.03, 0.12, "garage_door", "Door", 0.0, collide=True)
            else:
                sbox(-DW, DW, vb, v1 - 0.025, 0, 0.15, "garage_door", "Door", 0.04, collide=True)
                for j in range(npan):
                    u0 = -DW + 0.35 + j * (pw + st)
                    frustum(u0, u0 + pw, v0 + 0.42, v1 - 0.4, 0.01, -0.05, 0.1, "garage_door", "Door")
            if k_:
                sbox(-DW + 0.05, DW - 0.05, v0 - 0.06, v0 + 0.06, 0.03, 0.12, "garage_seam", "DoorSeam")
        sbox(-DW + 0.02, DW - 0.02, 0.0, 0.09, 0.0, 0.15, "rubber", "DoorSeal", 0.02)
        # hardware on the inside face: hinges, roller brackets + rollers, top strut, outside lift handle
        for k_ in (1, 2, 3):
            for u in (-DW * 2 / 3 + 0.3, -DW / 3, 0.0, DW / 3, DW * 2 / 3 - 0.3):
                sbox(u - 0.2, u + 0.2, k_ * h - 0.32, k_ * h + 0.32, 0.14, 0.2, "steel_dk", "DoorHardware")
        for v in (0.3, h, 2 * h, 3 * h, DH - 0.3):
            for s in (-1, 1):
                u0, u1 = sorted((s * (DW - 0.4), s * (DW - 0.02)))
                sbox(u0, u1, v - 0.3, v + 0.3, 0.14, 0.21, "steel_dk", "DoorHardware")
                u2, u3 = sorted((s * (DW - 0.1), s * (TRX + 0.02)))
                sbox(u2, u3, v - 0.04, v + 0.04, 0.2, 0.3, "steel_dk", "DoorHardware")
                ring = [(0.13 * math.cos(t), 0.13 * math.sin(t)) for t in (i * math.tau / 8 for i in range(8))]
                acc.hull([M(s * x, v + c, 0.29 + d) for x in (TRX - 0.06, TRX + 0.06) for c, d in ring],
                         "rubber", "DoorRollers", 0.0, True, False)
        sbox(-DW + 0.45, DW - 0.45, DH - 0.95, DH - 0.55, 0.14, 0.3, "steel_dk", "DoorHardware")
        sbox(-0.35, 0.35, 0.95, 1.07, -0.17, -0.1, "steel_dk", "DoorHardware", 0.02)
        for s in (-1, 1):
            u0, u1 = sorted((s * 0.27, s * 0.35))
            sbox(u0, u1, 0.95, 1.07, -0.17, 0.01, "steel_dk", "DoorHardware")

        # ---- frame: jamb liners, exterior casing + drip cap, vinyl stops
        for s in (-1, 1):
            x0, x1 = sorted((s * (GW / 2 - 0.15), s * GW / 2))
            acc.box((x0, -0.5, 0), (x1, 0.5, GH), "trim", "Trim", bev=0.0, collide=False)
            x0, x1 = sorted((s * (GW / 2 - 0.12), s * (GW / 2 + 0.45)))
            acc.box((x0, -0.66, 0), (x1, -0.48, GH + 0.45), "trim", "Trim", bev=0.03, collide=False)
            x0, x1 = sorted((s * (GW / 2 - 0.3), s * (GW / 2 - 0.13)))
            acc.box((x0, 0.42, 0), (x1, yC + 0.01, GH - 0.13), "garage_seam", "Stop", bev=0.0, collide=False)
        acc.box((-GW / 2, -0.5, GH - 0.15), (GW / 2, 0.5, GH), "trim", "Trim", bev=0.0, collide=False)
        acc.box((-GW / 2 - 0.45, -0.66, GH - 0.12), (GW / 2 + 0.45, -0.48, GH + 0.45), "trim", "Trim", bev=0.03,
                collide=False)
        acc.box((-GW / 2 - 0.6, -0.8, GH + 0.43), (GW / 2 + 0.6, -0.48, GH + 0.56), "trim", "Trim", bev=0.03,
                collide=False)
        acc.box((-GW / 2 + 0.13, 0.42, GH - 0.3), (GW / 2 - 0.13, yC + 0.01, GH - 0.13), "garage_seam", "Stop", bev=0.0,
                collide=False)

        # ---- tracks: vertical, 90 deg radius, horizontal (C channel, web outside, flanges toward the door)
        yv, Rr, zh = yC + 0.29, 0.8, zO + 0.29
        yend = yO + DH + 0.5
        path = [(yv, 0.0), (yv, zh - Rr)]
        for t in range(1, 5):
            ang = math.radians(90 * t / 4)
            path.append((yv + Rr - Rr * math.cos(ang), zh - Rr + Rr * math.sin(ang)))
        path.append((yend, zh))
        for s in (-1, 1):
            for (py0, pz0), (py1, pz1) in zip(path, path[1:]):
                tv = Vector((py1 - py0, pz1 - pz0)).normalized()
                nv = Vector((-tv.y, tv.x))
                ends = [(py0 - tv.x * 0.02, pz0 - tv.y * 0.02), (py1 + tv.x * 0.02, pz1 + tv.y * 0.02)]
                if pz0 == 0.0:
                    ends[0] = (py0, 0.0)
                for (x0, x1), (n0, n1) in (((13.5, 13.56), (-0.16, 0.16)), ((13.28, 13.56), (0.12, 0.16)),
                                           ((13.28, 13.56), (-0.16, -0.12))):
                    acc.hull([(s * x, ey + nv.x * nn, ez + nv.y * nn) for x in (x0, x1) for ey, ez in ends
                              for nn in (n0, n1)], "steel", "Track", collide=False)
            xa, xb = sorted((s * 13.54, s * 13.95))
            for zb in (1.2, 4.6, 8.0):
                acc.box((xa, 0.46, zb), (xb, yv + 0.1, zb + 0.3), "steel_dk", "Bracket", bev=0.0, collide=False)
            xa, xb = sorted((s * 13.55, s * 13.64))
            for yy in (6.6, yend - 0.25):
                acc.box((xa, yy - 0.09, zh - 0.15), (xb, yy + 0.09, CEIL), "steel_dk", "Bracket", bev=0.0,
                        collide=False)
            xa, xb = sorted((s * 13.54, s * 13.72))
            acc.box((xa, 0.46, zh - 0.1), (xb, 1.25, zh + 1.05), "steel_dk", "Bracket", bev=0.02, collide=False)
        acc.box((-13.64, yend - 0.35, CEIL - 0.12), (13.64, yend - 0.15, CEIL), "steel_dk", "Bracket", bev=0.0,
                collide=False)
        # torsion spring assembly on the header
        zs, ys = zh + 0.65, 0.95
        a.tube("Shaft", (-13.6, ys, zs), (13.6, ys, zs), 0.05, 0.05, "steel", seg=8)
        acc.box((-0.25, 0.46, zs - 0.35), (0.25, ys + 0.1, zs + 0.3), "steel_dk", "Bracket", bev=0.02,
                collide=False)
        for s in (-1, 1):
            a.tube("Drum", (s * 13.0, ys, zs), (s * 13.5, ys, zs), 0.22, 0.28, "steel_dk", seg=12)
            a.tube("Spring", (s * 0.4, ys, zs), (s * 6.2, ys, zs), 0.15, 0.15, "blk_metal", seg=12)
            for x in (0.25, 6.2):
                a.tube("Cone", (s * x, ys, zs), (s * (x + 0.25), ys, zs), 0.18, 0.18, "steel_dk", seg=12)
        acc.finish()
        no_collide(a, keep_roles=("Door", "CleanGlass", "DoorSeam", "DoorSeal"))
    note_refs(a, [("opening bottom centre on the wall line (place this at the wall line, garage floor)",
                   (0, 0, 0))])


def garage_opener(lib, name):
    with lib.asset(name, category="ShellGarage", collision="Box",
                   notes=(f"Ceiling garage door opener: motor unit with light lens, T-rail and belt to a header "
                          f"bracket on the wall above the door, trolley, straps to the ceiling ({CEIL:g} above the "
                          f"floor). Built in the same frame as GarageDoorClosed/Open (x = opening centre, y = wall "
                          f"line, z = garage floor). Non-colliding.")) as a:
        acc = Acc(a)
        y0, y1 = 13.3, 15.9
        acc.box((-0.35, 0.46, 12.15), (0.35, 0.75, 12.72), "steel_dk", "Bracket", bev=0.02)
        acc.hull([(x, y, z) for x in (-0.18, 0.18) for y in (0.6, y0 + 0.1) for z in (12.35, 12.41)], "steel",
                 "Rail")
        acc.hull([(x, y, z) for x in (-0.04, 0.04) for y in (0.6, y0 + 0.1) for z in (12.4, 12.62)], "steel",
                 "Rail")
        acc.box((-0.1, 0.72, 12.27), (0.1, 1.0, 12.64), "blk_metal", "Metal", bev=0.02)
        acc.box((-0.05, 0.9, 12.29), (0.05, y0 + 0.05, 12.36), "black", "Belt", bev=0.0)
        acc.box((-0.22, 1.25, 12.1), (0.22, 2.05, 12.37), "blk_metal", "Metal", bev=0.03)
        acc.box((-0.06, 1.5, 11.75), (0.06, 1.8, 12.12), "blk_metal", "Metal", bev=0.02)
        acc.hull([(x, y, z) for x in (-0.08, 0.08) for y, z in ((1.5, 11.78), (1.8, 11.78), (1.5, 11.6))],
                 "hydrant", "Release", bev=0.01)
        # motor unit
        acc.box((-1.0, y0, 11.72), (1.0, y1, 12.6), "appliance", "Body", bev=0.09)
        acc.box((-1.05, y0 - 0.05, 12.52), (1.05, y1 + 0.05, 12.72), "plastic_g", "Cover", bev=0.05)
        acc.box((-0.72, y0 + 0.35, 11.62), (0.72, y1 - 0.35, 11.76), "shade", "Lens", bev=0.05)
        for s in (-1, 1):
            for j in range(5):
                yy = y0 + 0.7 + j * 0.28
                x0, x1 = sorted((s * 0.97, s * 1.015))
                acc.box((x0, yy, 11.95), (x1, yy + 0.12, 12.4), "black", "Vent", bev=0.0)
            x0, x1 = sorted((s * 1.0, s * 1.08))
            acc.box((x0, 14.5, 12.2), (x1, 14.62, CEIL - 0.08), "steel_dk", "Bracket", bev=0.0)
        acc.box((-1.3, 14.45, CEIL - 0.1), (1.3, 14.67, CEIL), "steel_dk", "Bracket", bev=0.0)
        acc.box((0.45, y0 - 0.03, 12.15), (0.6, y0 + 0.02, 12.23), "display", "Led", bev=0.0)
        acc.finish()
        no_collide(a)
    note_refs(a, [("door opening bottom centre on the wall line, garage floor", (0, 0, 0))])


def garage_threshold(lib, name, L=26.0):
    with lib.asset(name, category="ShellGarage", collision="Box",
                   notes=(f"Concrete threshold curb under the garage door, {L:g} long, 0.6 tall (= garage slab "
                          f"top), wall-thick plus the door depth, with a rubber seal strip where the closed door "
                          f"lands. Front edge flush with the exterior wall face.")) as a:
        acc = Acc(a)
        acc.box((-L / 2, -0.5, 0), (L / 2, 0.85, 0.6), "concrete", "Body", bev=0.05)
        acc.hull([(x, y, z) for x in (-L / 2 + 0.15, L / 2 - 0.15)
                  for y, z in ((0.5, 0.58), (0.8, 0.58), (0.74, 0.66), (0.56, 0.66))], "rubber", "Seal",
                 collide=False)
        acc.finish()
    note_refs(a, [("wall line at the floor top", (0, 0, 0.6))])


def mudroom_step(lib, name, W=7.2, D=1.6, H=0.3):
    with lib.asset(name, category="ShellGarage", collision="Box",
                   notes=(f"Concrete step {W:g} x {D:g} x {H:g} on the garage floor in front of the garage -> "
                          f"mudroom door (garage floor 0.6 -> step 0.9 -> house finish 1.2). Back edge against "
                          f"the wall.")) as a:
        acc = Acc(a)
        acc.box((-W / 2, -D, 0), (W / 2, 0, H), "concrete", "Body", bev=0.06)
        acc.finish()


def garage_slab(lib, name, W=34.0, D=40.0, T=0.6):
    with lib.asset(name, category="ShellGarage", collision="Box",
                   notes=(f"Garage floor slab {W:g} x {D:g}, top {T:g}, sawn control joints. {name}_CleanSurface = "
                          f"the top (pressure washed). Front edge (-Y) at the door threshold.")) as a:
        acc = Acc(a)
        acc.box((-W / 2, -D / 2, 0), (W / 2, D / 2, T - 0.04), "concrete_dk", "Body", bev=0.04)
        nx, ny = 3, 4
        for i in range(nx):
            for j in range(ny):
                x0, x1 = -W / 2 + i * W / nx, -W / 2 + (i + 1) * W / nx
                y0, y1 = -D / 2 + j * D / ny, -D / 2 + (j + 1) * D / ny
                acc.box((x0 + (0.0 if i == 0 else 0.03), y0 + (0.0 if j == 0 else 0.03), T - 0.1),
                        (x1 - (0.0 if i == nx - 1 else 0.03), y1 - (0.0 if j == ny - 1 else 0.03), T),
                        "concrete", "CleanSurface", bev=0.02)
        acc.finish()


# ================================================================== main
if __name__ == "__main__":
    lib = Library("kit_stairs")
    stair(lib, "StairStraight16", 16)
    stair(lib, "StairStraight4", 4)
    stair_rail(lib, "StairRail16", 16)
    stair_rail(lib, "StairRail4", 4)
    wall_rail(lib, "WallRail16", 16)
    wall_rail(lib, "WallRail4", 4)
    gallery_rail(lib, "GalleryRail8", 8)
    gallery_rail(lib, "GalleryRail16", 16)
    exposed_beam(lib, "ExposedBeam12", 12)
    exposed_beam(lib, "ExposedBeam22", 21.2)
    porch(lib, "PorchA")
    porch_post_asset(lib, "PorchPostA")
    balcony(lib, "BalconyA")
    balcony_rail(lib, "BalconyRail8", 8)
    balcony_rail(lib, "BalconyRail12", 12)
    garage_door(lib, "GarageDoorClosed", opened=False)
    garage_door(lib, "GarageDoorOpen", opened=True)
    garage_opener(lib, "GarageOpenerA")
    garage_threshold(lib, "GarageThreshold26")
    mudroom_step(lib, "MudroomStepA")
    garage_slab(lib, "GarageSlabA")
    balcony_rail(lib, "BalconyRail15", 15)
    balcony_rail(lib, "BalconyRail7p5", 7.5)
    stair_prewar(lib, "StairPrewarFlight8")
    stair_prewar_rail(lib, "StairPrewarRail8", "StairPrewarFlight8")
    stair_prewar_landing(lib, "StairPrewarLanding")
    stair_prewar_landing_rail(lib, "StairPrewarLandingRail")
    lib.finish()
