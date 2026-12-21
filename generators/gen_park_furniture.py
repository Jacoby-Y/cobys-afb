"""Linden Park furniture: benches, lamp, bins, signs, bike rack, map board, fountain, railing, picnic table, grill,
concrete chess table and stool for the old municipal city park map (Cleaning Contracts).

Brief
- An old, well-kept municipal city park with a Central Park feel, seen from walking distance (3-30 studs). Style A
  clean realistic: green-black cast iron, oak slats, black steel, galvanised steel, grey precast concrete. Sturdy,
  a bit worn, nothing backyard or plastic.
- Scale: 1 stud = 0.28 m, avatar ~5 studs; the map uses 1 ft = 1.5 studs (a 6 ft bench is 9 studs long).
- Park versions of library pieces: PostBench (bench), StreetLampA (lamp), PostTrashCan / BinRecycleA (bins),
  GrillKettleA (grill). New assets, built here; the source generators are not changed.
- Silhouettes: ParkBench = long slatted seat with a curved slatted back between two scrolled cast-iron ends;
  ParkLampAcorn12 = thin fluted black post with a fat fluted foot and a pale acorn globe; ParkTrashCan = black
  slatted drum on short legs, open top; ParkRecycleBin = the same drum under a blue lid with a round hole;
  ParkNameSign = wide carved board between two square posts with pyramid caps; BikeRackHoop4 = four inverted-U
  hoops on two ground rails; ParkMapBoard = notice board under a little gabled roof on two posts;
  DrinkingFountainPedestal = fluted post with a steel bowl; ParkRailing14 = picket railing on three posts;
  ParkSignPost = pipe post with a small white plate; PicnicTable6 = slat table with attached benches on an
  A-frame; ParkGrillPost = steel box grill on one post; ChessTableConcrete = square concrete top on a tapered
  pedestal with an inlaid board; StoolConcrete = round concrete drum stool with a flared foot.
- Joins: every leg, stroke, slat and rail overlaps what it rests on (0.01-0.05); bolts sit 0.01 into the wood.
- Kept parts: ParkTrashCan_Liner (bag), ParkMapBoard_Face (map image), ParkSignPost_Face (sign face),
  ParkGrillPost_CleanGrate (cooking grate, hinged at the back).
- Budgets: furniture <= 2,500 tris; lamp and name sign <= 4,000.
Front = -Y, 1 unit = 1 stud, pivot bottom centre.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
sys.path.insert(0, HERE)
from lib_common import Library, R, bbox, smooth_profile  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402
from gen_bath import join_parts, no_collide  # noqa: E402
from gen_chairs import bar, pipe  # noqa: E402
from gen_play_patio import hull, rot_to, torus  # noqa: E402

PALETTE.update({
    "pkf_iron": ("1E2A23", 0.5, 0.45, "SmoothPlastic", 0),        # green-black painted cast iron
    "pkf_oak": ("A07A50", 0.6, 0.0, "SmoothPlastic", 0),          # weathered oak slats
    "pkf_galv": ("A3A8AA", 0.42, 0.75, "SmoothPlastic", 0),       # galvanised steel
    "pkf_concrete": ("ABA79F", 0.85, 0.0, "SmoothPlastic", 0),    # precast concrete furniture / footings
    "pkf_bag": ("141517", 0.6, 0.0, "SmoothPlastic", 0),         # black liner bag
    "pkf_rec_blue": ("2A5C9C", 0.45, 0.1, "SmoothPlastic", 0),    # recycling lid
    "pkf_letter": ("E6D9B4", 0.5, 0.0, "SmoothPlastic", 0),       # cream carved letters
    "pkf_green": ("2D4636", 0.55, 0.0, "SmoothPlastic", 0),       # park-green painted wood
    "pkf_roof": ("3A443E", 0.6, 0.3, "SmoothPlastic", 0),         # standing-seam roof
    "pkf_map": ("E5DFCC", 0.7, 0.0, "SmoothPlastic", 0),          # map face placeholder
    "pkf_globe": ("F2EEE2", 0.2, 0.0, "Glass", 0.2),              # frosted acorn globe
    "pkf_chess_lt": ("D9D2C0", 0.4, 0.0, "SmoothPlastic", 0),     # light inlaid squares
    "pkf_ash": ("2A2725", 0.95, 0.0, "SmoothPlastic", 0),         # ash / charcoal bed
})
REFLECTANCE.update({"pkf_iron": 0.04, "pkf_galv": 0.08})

UP = Vector((0, 0, 1))
FONT_SERIF = ["C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/timesbd.ttf"]
FONT_SANS = ["C:/Windows/Fonts/arialbd.ttf"]


# ------------------------------------------------------------------ helpers
def bolt(a, role, p, n, sw="steel_dk", r=0.05, h=0.035):
    """Carriage-bolt dome on a surface at p, facing n (sunk 0.01)."""
    a.lathe(role, [(0, -0.01), (r, -0.01), (r * 0.75, h * 0.7), (0, h)], sw, seg=6, loc=p, rot=rot_to(n))


def lathe_f(a, role, prof, swatch, seg, flutes, depth, loc=(0, 0, 0)):
    """Lathe with fluting: prof = [(r, z, f)], f = 0..1 groove strength on that ring (12-16 flutes reads as a
    fluted column); seg should be 4 * flutes."""
    bm = bmesh.new()
    rings = []
    for r, z, f in prof:
        if r <= 0:
            rings.append([bm.verts.new((0, 0, z))])
            continue
        ring = []
        for i in range(seg):
            t = math.tau * i / seg
            rr = r * (1 - depth * f * (0.5 - 0.5 * math.cos(flutes * t)))
            ring.append(bm.verts.new((rr * math.cos(t), rr * math.sin(t), z)))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        if len(A) == 1 and len(B) == 1:
            continue
        if len(A) == 1:
            for i in range(seg):
                bm.faces.new((A[0], B[i], B[(i + 1) % seg]))
        elif len(B) == 1:
            for i in range(seg):
                bm.faces.new((A[i], B[0], A[(i + 1) % seg]))
        else:
            for i in range(seg):
                i2 = (i + 1) % seg
                bm.faces.new((A[i], A[i2], B[i2], B[i]))
    return a._finish(role, bm, swatch, loc=loc)


def load_font(paths):
    for p in paths:
        if os.path.exists(p):
            return bpy.data.fonts.load(p, check_existing=True)
    return bpy.data.fonts.load("<builtin>", check_existing=True)


def text(a, role, txt, center, height, swatch, depth=0.04, max_w=None, back=False, font=FONT_SANS, res=1):
    """Blender text converted to mesh: letters `height` tall raised `depth` off a surface, with fully
    chamfered (carved) sides. center = (x, y, z) of the letters' middle on the surface plane; they stand out
    toward -Y (back=True: toward +Y). The open base edge sits 0.006 inside the surface."""
    cu = bpy.data.curves.new(role + "_txt", "FONT")
    cu.body = txt
    cu.font = load_font(font)
    cu.size = 1.0
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.extrude = 0.0
    cu.bevel_depth = depth
    cu.bevel_resolution = 0
    cu.resolution_u = res
    tmp = bpy.data.objects.new(role + "_tmp", cu)
    a.lib.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    # the back half of the bevel (z < 0) would be inside the surface: drop it
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z < 1e-4 for v in f.verts)], context="FACES")
    # every bevel face must face out of the surface (+z here). The letters are open shells (base cut away), so
    # recalc_face_normals guesses per island and turned some letters inside out (invisible in Roblox, which
    # draws one side): orient them by hand and keep it (recalc=False below).
    for f in bm.faces:
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    s = height / (max(ys) - min(ys))
    if max_w and (max(xs) - min(xs)) * s > max_w:
        s = max_w / (max(xs) - min(xs))
    c = Vector(center)
    for v in bm.verts:
        x, y, z = (v.co.x - cx) * s, (v.co.y - cy) * s, v.co.z - 0.006
        v.co = c + (Vector((-x, z, y)) if back else Vector((x, -z, y)))
    return a._finish(role, bm, swatch, recalc=False)


def flat_xy(a, role, pts, z0, z1, swatch):
    """Prism from an (x, y) outline, z0 up to z1 (painted marks lying on a lid)."""
    if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])) < 0:
        pts = pts[::-1]
    bm = bmesh.new()
    b = [bm.verts.new((x, y, z0)) for x, y in pts]
    t = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        i2 = (i + 1) % n
        bm.faces.new((b[i], b[i2], t[i2], t[i]))
    bm.faces.new(list(reversed(b)))
    bm.faces.new(t)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="EAR_CLIP")
    return a._finish(role, bm, swatch, recalc=False, sharp=30)


def at_z(poly, z):
    """Point and unit tangent on a (y, z) polyline where it reaches height z (polyline rising in z)."""
    for (y0, z0), (y1, z1) in zip(poly, poly[1:]):
        if z0 <= z <= z1 and z1 > z0:
            t = (z - z0) / (z1 - z0)
            d = Vector((y1 - y0, z1 - z0)).normalized()
            return Vector((y0 + (y1 - y0) * t, z)), d
    raise ValueError(f"z {z} not on the polyline")


# ------------------------------------------------------------------ ParkBench
def park_bench(lib, name="ParkBench"):
    with lib.asset(name, category="Street", collision="Hull") as a:
        hx = 4.5
        IR = "pkf_iron"
        back = smooth_profile([(1.3, 0.05), (1.06, 1.0), (0.9, 1.95), (0.95, 2.7), (1.1, 3.35), (1.24, 3.85),
                               (1.42, 4.2)], 1)
        seat = [(-1.47, 2.03), (-0.3, 2.0), (0.95, 1.96)]

        def rail_top(y):
            return 2.03 - 0.07 * (y + 1.47) / 2.42 + 0.12

        def stroke(role, pts2, x, w, d=0.2, sw=IR, cap=0.0):
            bar(a, role, [(x, y, z) for y, z in pts2], (w, d), sw, hint=(1, 0, 0), corner=0.05, cseg=1, cap=cap)

        for k, x in enumerate((-3.85, 0.0, 3.85)):
            end = k != 1
            stroke(f"Back{k}", back, x, 0.26)
            stroke(f"Rail{k}", seat, x, 0.24)
            stroke(f"Stretch{k}", [(-1.26, 0.55), (1.13, 0.55)], x, 0.16, 0.16)
            if end:
                stroke(f"Front{k}", smooth_profile([(-1.32, 0.05), (-1.22, 1.0), (-1.2, 2.0), (-1.26, 3.0)], 2), x,
                       0.24)
                # armrest: from the back support forward to a scrolled end over the front leg
                stroke(f"Arm{k}", smooth_profile([(1.12, 3.16), (0.2, 3.13), (-0.8, 3.09), (-1.32, 3.05),
                                                  (-1.52, 2.93), (-1.5, 2.77), (-1.38, 2.74)], 1), x, 0.2, 0.32, cap=0.03)
                # cast scroll brace from the rear leg up under the seat rail
                stroke(f"Brace{k}", smooth_profile([(1.02, 1.15), (0.55, 1.35), (0.05, 1.72), (-0.3, 1.99)], 1), x,
                       0.13, 0.15)
            else:
                stroke(f"Front{k}", [(-1.26, 0.05), (-1.2, 2.02)], x, 0.22)
            for y in (-1.3, 1.3):
                a.rbox(f"Foot{k}{y:+.0f}", (x - 0.17, y - 0.22, 0.0), (x + 0.17, y + 0.22, 0.09), IR, bev=0.03)
        # tie rod between the ends, through the low stretchers, with nuts
        a.tube("TieRod", (-4.02, -0.05, 0.55), (4.02, -0.05, 0.55), 0.045, 0.045, IR, seg=8)
        for s in (-1, 1):
            a.lathe(f"Nut{s}", [(0, 0), (0.09, 0), (0.09, 0.06), (0.06, 0.08), (0, 0.08)], "steel_dk", seg=6,
                    loc=(s * 3.94, -0.05, 0.55), rot=rot_to((s, 0, 0)))
        # seat slats on the rails (front slat rounder: waterfall edge)
        ys = [-1.25 + 0.46 * i for i in range(5)]
        for i, y in enumerate(ys):
            z0 = rail_top(y) - 0.015
            a.rbox(f"Slat{i}", (-hx, y - 0.2, z0), (hx, y + 0.2, z0 + 0.15), "pkf_oak", bev=0.06 if i == 0 else 0.04,
                   seg=2 if i == 0 else 1)
            for x in (-3.85, 3.85):
                bolt(a, f"SlatBolt{i}{x:+.0f}", (x, y, z0 + 0.15), (0, 0, 1))
        # back slats on the front of the curved back supports
        for i, z in enumerate((2.62, 3.08, 3.54, 4.0)):
            p, t = at_z(back, z)
            nrm = Vector((-t.y, t.x))
            if nrm.x > 0:
                nrm = -nrm
            c = p + nrm * (0.13 + 0.07 - 0.01)
            th = math.atan2(-t.x, t.y)
            a.rbox(f"BackSlat{i}", (-hx, c.x - 0.07, c.y - 0.19), (hx, c.x + 0.07, c.y + 0.19), "pkf_oak", bev=0.04,
                   rot=(th, 0, 0))
            for x in (-3.85, 3.85):
                q = c + nrm * 0.07
                bolt(a, f"BackBolt{i}{x:+.0f}", (x, q.x, q.y), (0, nrm.x, nrm.y))
        a.rec["notes"] = (
            "Park bench 9 long: five oak seat slats (seat top ~2.25) and four oak back slats (top ~4.2) on two "
            "scrolled green-black cast-iron ends with armrests and a centre support, tie rod low between the ends, "
            "carriage bolts. Finished underside (can be laid on its side). Front = -Y. Hull collision.")


# ------------------------------------------------------------------ ParkLampAcorn12
def park_lamp(lib, name="ParkLampAcorn12"):
    with lib.asset(name, category="Lighting", collision="Default") as a:
        BK = "blk_metal"
        # foot plinth and mouldings
        a.lathe("Plinth", [(0, 0), (0.8, 0), (0.82, 0.06), (0.8, 0.14), (0.72, 0.2), (0.72, 0.32), (0.64, 0.38),
                           (0.68, 0.46), (0.6, 0.56), (0.52, 0.6), (0, 0.6)], BK, seg=24)
        # fluted foot body
        lathe_f(a, "FootBody", [(0, 0.55, 0), (0.55, 0.55, 0), (0.55, 0.62, 1), (0.47, 2.25, 1), (0.47, 2.3, 0),
                                (0, 2.3, 0)], BK, seg=48, flutes=12, depth=0.12)
        a.lathe("FootCap", [(0, 2.22), (0.53, 2.22), (0.57, 2.3), (0.56, 2.42), (0.46, 2.5), (0.36, 2.66),
                            (0.31, 2.85), (0.26, 3.0), (0, 3.0)], BK, seg=24)
        # fluted shaft
        lathe_f(a, "Shaft", [(0, 2.95, 0), (0.25, 2.95, 0), (0.25, 3.02, 1), (0.19, 14.6, 1), (0.19, 14.66, 0),
                             (0, 14.66, 0)], BK, seg=48, flutes=12, depth=0.14)
        # access door on the foot (front)
        a.rbox("Hatch", (-0.17, -0.56, 1.0), (0.17, -0.44, 1.75), BK, bev=0.03)
        # collar and luminaire fitter
        a.lathe("Fitter", [(0, 14.55), (0.24, 14.55), (0.28, 14.62), (0.28, 14.82), (0.22, 14.9), (0.22, 15.0),
                           (0.3, 15.15), (0.44, 15.35), (0.52, 15.45), (0.53, 15.58), (0.44, 15.62), (0, 15.62)],
                BK, seg=24)
        # bulb on a socket, inside the globe
        a.tube("Socket", (0, 0, 15.5), (0, 0, 15.95), 0.1, 0.09, BK, seg=10)
        a.lathe("Bulb", [(0, 15.88), (0.1, 15.9), (0.2, 16.08), (0.21, 16.3), (0.14, 16.48), (0, 16.53)], "bulb",
                seg=12)
        # acorn globe
        g = smooth_profile([(0.38, 15.56), (0.55, 15.76), (0.66, 16.05), (0.68, 16.35), (0.6, 16.72), (0.45, 17.03),
                            (0.3, 17.24), (0.2, 17.36)], 2)
        a.lathe("Globe", [(0, 15.56)] + g + [(0, 17.36)], "pkf_globe", seg=24)
        # cap and finial
        a.lathe("Cap", [(0, 17.3), (0.24, 17.3), (0.27, 17.36), (0.24, 17.48), (0.16, 17.58), (0.07, 17.62),
                        (0.06, 17.7), (0.1, 17.76), (0.1, 17.82), (0.06, 17.87), (0.075, 17.9), (0.03, 17.98),
                        (0, 18.0)], BK, seg=16)
        a.light("Bulb", brightness=0.5, range_=30, color="FFE2B8", shadows=True)
        a.rec["notes"] = (
            "Acorn park lamp 18 tall: black fluted cast post (fluted foot, access door on the front), collar, "
            "frosted acorn globe (Glass) with a glowing bulb inside (PointLight 0.5, range 30, warm white) and a "
            "finial. Pivot bottom centre, centred on the post.")


# ------------------------------------------------------------------ bins
def slat_can(a, ztop, sw="blk_metal", Rr=1.44, top_ring=True, slat_top=None):
    """Black slatted steel drum on four short legs; returns nothing. Top ring top at ztop."""
    for i in range(4):
        t = math.tau * (i + 0.5) / 4
        x, y = 1.25 * math.cos(t), 1.25 * math.sin(t)
        a.rbox(f"Leg{i}", (x - 0.13, y - 0.13, 0.0), (x + 0.13, y + 0.13, 0.48), sw, bev=0.04, rot=(0, 0, t))
        a.lathe(f"LegFoot{i}", [(0, 0), (0.2, 0), (0.2, 0.05), (0.14, 0.09), (0, 0.09)], "rubber", seg=6,
                loc=(x, y, 0))
    a.lathe("BaseRing", [(1.32, 0.38), (1.52, 0.38), (1.54, 0.45), (1.52, 0.52), (1.32, 0.52)], sw, seg=24,
            closed=True)
    n = 20
    for i in range(n):
        t = math.tau * i / n
        x, y = Rr * math.cos(t), Rr * math.sin(t)
        a.rbox(f"Slat{i}", (x - 0.16, y - 0.035, 0.46), (x + 0.16, y + 0.035, slat_top or ztop - 0.12), sw, bev=0.02,
               rot=(0, 0, t - math.pi / 2))
    zb = 0.42 + (ztop - 0.42) * 0.5
    a.lathe("MidBand", [(1.4, zb), (1.53, zb), (1.54, zb + 0.08), (1.53, zb + 0.16), (1.4, zb + 0.16)], sw,
            seg=24, closed=True)
    if top_ring:
        a.lathe("TopRing", [(1.38, ztop - 0.22), (1.53, ztop - 0.22), (1.56, ztop - 0.16), (1.56, ztop - 0.05),
                            (1.52, ztop), (1.42, ztop), (1.38, ztop - 0.04)], sw, seg=24, closed=True)


def park_trash_can(lib, name="ParkTrashCan"):
    with lib.asset(name, category="Bins", collision="Hull") as a:
        top = 4.45
        slat_can(a, top)
        # liner bag: up the inside, its edge rolled over the inner half of the top ring
        a.lathe("Liner", [(0, 0.5), (1.32, 0.5), (1.35, top - 0.1), (1.38, top + 0.02), (1.43, top + 0.05),
                          (1.47, top + 0.01), (1.42, top - 0.03), (1.31, top - 0.1), (1.28, 0.62), (0, 0.62)],
                "pkf_bag", seg=24, keep=True)
        a.rec["notes"] = (
            "Open-top park trash can, 3 across x 4.5 tall: 22 black steel slats between a base ring, mid band and "
            "rolled top ring on four short legs. Liner = ParkTrashCan_Liner (kept, black bag, its rim rolled over "
            "the top ring at 4.5); empty trash in from the top. Hull collision.")


def recycle_mark(a, cz):
    """Three chasing arrows round the lid opening (original, simple)."""
    r0, r1 = 0.87, 0.99
    for k in range(3):
        a0, a1 = 120 * k + 12, 120 * k + 92
        arc_o = [(r1 * math.cos(R(a0 + (a1 - a0) * i / 5)), r1 * math.sin(R(a0 + (a1 - a0) * i / 5)))
                 for i in range(6)]
        head = [(1.13 * math.cos(R(a1)), 1.13 * math.sin(R(a1))),
                (0.93 * math.cos(R(a1 + 24)), 0.93 * math.sin(R(a1 + 24))),
                (0.73 * math.cos(R(a1)), 0.73 * math.sin(R(a1)))]
        arc_i = [(r0 * math.cos(R(a1 - (a1 - a0) * i / 5)), r0 * math.sin(R(a1 - (a1 - a0) * i / 5)))
                 for i in range(6)]
        flat_xy(a, f"Mark{k}", arc_o + head + arc_i, cz - 0.04, cz + 0.025, "paint_w")


def park_recycle_bin(lib, name="ParkRecycleBin"):
    with lib.asset(name, category="Bins", collision="Hull") as a:
        top = 4.2
        slat_can(a, top, top_ring=False, slat_top=4.32)
        a.lathe("Bag", [(0, 0.5), (1.33, 0.5), (1.35, top - 0.12), (0, top - 0.12)], "pkf_bag", seg=16)
        # blue lid with a round opening (rolled lip going down into the can) and a skirt over the top ring
        a.lathe("Lid", [(0.5, 4.12), (0.5, 4.42), (0.56, 4.49), (0.66, 4.5), (1.3, 4.48), (1.5, 4.42), (1.58, 4.32),
                        (1.59, 4.1), (1.53, 4.1), (1.52, 4.29), (1.3, 4.39), (0.66, 4.41), (0.58, 4.12)],
                "pkf_rec_blue", seg=22, closed=True)
        recycle_mark(a, 4.49)
        a.rec["notes"] = (
            "Park recycling bin, 3.2 across x 4.5 tall: the ParkTrashCan slatted body under a blue lid with a "
            "round 1.0 opening (drop recyclables through it) and a white three-arrow mark on the lid. Hull "
            "collision.")


# ------------------------------------------------------------------ ParkNameSign
def park_name_sign(lib, name="ParkNameSign"):
    with lib.asset(name, category="Street", collision="Box") as a:
        px = 4.0
        for s in (-1, 1):
            x = s * px
            a.rbox(f"Footing{s}", (x - 0.6, -0.6, 0.0), (x + 0.6, 0.6, 0.35), "pkf_concrete", bev=0.06, seg=2)
            a.rbox(f"Post{s}", (x - 0.375, -0.375, 0.3), (x + 0.375, 0.375, 7.05), "pkf_oak", bev=0.05, seg=2)
            a.rbox(f"CapBase{s}", (x - 0.44, -0.44, 7.0), (x + 0.44, 0.44, 7.13), "pkf_oak", bev=0.04)
            hull(a, f"Cap{s}", [(x + dx * 0.42, dy * 0.42, 7.12) for dx in (-1, 1) for dy in (-1, 1)]
                 + [(x, 0, 7.5)], "pkf_oak", bev=0.03, seg=1)
        bx0, bx1, bz0, bz1, T = -3.68, 3.68, 3.9, 6.5, 0.18
        a.rbox("Board", (bx0, -T, bz0), (bx1, T, bz1), "wood_dk", bev=0.05, seg=2)
        a.rbox("Rail", (bx0, -0.12, 2.75), (bx1, 0.12, 3.05), "wood_dk", bev=0.04)
        # raised oak border on both faces
        w = 0.18
        for f in (-1, 1):
            y0, y1 = (-T - 0.06, -T + 0.02) if f < 0 else (T - 0.02, T + 0.06)
            a.rbox(f"BorderT{f}", (bx0 + 0.12, y0, bz1 - 0.12 - w), (bx1 - 0.12, y1, bz1 - 0.12), "pkf_oak", bev=0.025)
            a.rbox(f"BorderB{f}", (bx0 + 0.12, y0, bz0 + 0.12), (bx1 - 0.12, y1, bz0 + 0.12 + w), "pkf_oak", bev=0.025)
            for s in (-1, 1):
                xa = s * (bx1 - 0.12)
                a.rbox(f"BorderS{f}{s}", (min(xa, xa - s * w), y0, bz0 + 0.12), (max(xa, xa - s * w), y1,
                       bz1 - 0.12), "pkf_oak", bev=0.025)
            text(a, f"Letters{f}", "BIG BOY PARK", (0, f * T, (bz0 + bz1) / 2), 0.95, "pkf_letter",
                 depth=0.05, max_w=6.3, back=f > 0, font=FONT_SERIF)
        a.rec["notes"] = (
            "Park entrance sign 9 wide x 7.5 tall: dark stained board with raised cream BIG BOY PARK letters and an "
            "oak border on both faces (front -Y and back +Y), a lower rail, two 0.75 oak posts with pyramid caps "
            "on concrete footings. Box collision.")


# ------------------------------------------------------------------ BikeRackHoop4
def bike_rack(lib, name="BikeRackHoop4"):
    with lib.asset(name, category="Street", collision="Box") as a:
        G = "pkf_galv"
        for s in (-1, 1):
            a.rbox(f"BaseRail{s}", (-6.0, s * 1.2 - 0.16, 0.0), (6.0, s * 1.2 + 0.16, 0.12), G, bev=0.03)
        for k, x in enumerate((-4.5, -1.5, 1.5, 4.5)):
            pipe(a, f"Hoop{k}", [(x, -1.2, 0.08), (x, -1.2, 3.9), (x, 1.2, 3.9), (x, 1.2, 0.08)], 0.1, G,
                 fillet=1.0, seg=10, arc=6)
            for s in (-1, 1):
                a.lathe(f"Collar{k}{s}", [(0, 0.1), (0.17, 0.1), (0.15, 0.24), (0, 0.24)], G, seg=10,
                        loc=(x, s * 1.2, 0))
        for k, x in enumerate((-5.7, 0.0, 5.7)):
            for s in (-1, 1):
                a.rbox(f"Anchor{k}{s}", (x - 0.25, s * 1.2 - 0.25, 0.0), (x + 0.25, s * 1.2 + 0.25, 0.07),
                       "steel_dk", bev=0.02)
                bolt(a, f"AnchorBolt{k}{s}", (x, s * 1.2 + s * 0.17, 0.07), (0, 0, 1), r=0.06, h=0.05)
        a.rec["notes"] = (
            "Bike rack 12 long: four galvanised inverted-U hoops (2.4 wide, 4 tall, 3 apart) welded to two ground "
            "rails, bolted down at the ends and middle. Bikes park along Y either side of a hoop. Box collision.")


# ------------------------------------------------------------------ ParkMapBoard
def park_map_board(lib, name="ParkMapBoard"):
    with lib.asset(name, category="Street", collision="Box") as a:
        GR = "pkf_green"
        for s in (-1, 1):
            x = s * 4.0
            a.rbox(f"Footing{s}", (x - 0.5, -0.5, 0.0), (x + 0.5, 0.5, 0.3), "pkf_concrete", bev=0.05, seg=2)
            a.rbox(f"Post{s}", (x - 0.3, -0.3, 0.25), (x + 0.3, 0.3, 8.05), GR, bev=0.05, seg=2)
        # case: back board + frame, face recessed behind the frame front
        a.rbox("BackBoard", (-3.75, -0.06, 2.0), (3.75, 0.25, 7.64), GR, bev=0.04)
        fw, fy0, fy1 = 0.32, -0.34, 0.0
        a.rbox("FrameT", (-3.75, fy0, 7.4 - fw), (3.75, fy1, 7.64), GR, bev=0.04)
        a.rbox("FrameB", (-3.75, fy0, 2.0), (3.75, fy1, 2.0 + fw), GR, bev=0.04)
        for s in (-1, 1):
            a.rbox(f"FrameS{s}", (min(s * 3.75, s * (3.75 - fw)), fy0, 2.0), (max(s * 3.75, s * (3.75 - fw)), fy1,
                   7.4), GR, bev=0.04)
        a.rbox("Sill", (-3.8, -0.46, 1.86), (3.8, 0.3, 2.04), GR, bev=0.04)
        a.rbox("Face", (-3.45, -0.1, 2.3), (3.45, -0.04, 7.1), "pkf_map", bev=0.01, keep=True)
        # roof: header beam on the posts, gables, two slopes, ridge cap
        a.rbox("Header", (-4.35, -0.32, 7.6), (4.35, 0.32, 8.1), GR, bev=0.04)
        for s in (-1, 1):
            x0, x1 = s * 4.05, s * 4.3
            hull(a, f"Gable{s}", [(x, y, z) for x in (x0, x1) for y in (-0.92, 0.92) for z in (8.0, 8.14)]
                 + [(x, 0, 9.04) for x in (x0, x1)], GR, bev=0.03, seg=1)
        L = math.hypot(1.0, 0.98)
        for s in (-1, 1):
            cy, cz = s * 0.5, 8.04 + 0.49 + 0.06
            a.rbox(f"Roof{s}", (-4.5, cy - L / 2, cz - 0.06), (4.5, cy + L / 2, cz + 0.06), "pkf_roof", bev=0.03,
                   rot=(-s * math.atan2(0.98, 1.0), 0, 0))
            for k in range(7):   # standing seams
                x = -3.9 + 1.3 * k
                a.rbox(f"Seam{s}{k}", (x - 0.03, cy - L / 2 + 0.02, cz + 0.04), (x + 0.03, cy + L / 2 - 0.02, cz + 0.11),
                       "pkf_roof", bev=0.015, rot=(-s * math.atan2(0.98, 1.0), 0, 0))
        a.tube("Ridge", (-4.55, 0, 9.03), (4.55, 0, 9.03), 0.1, 0.1, "pkf_roof", seg=8, cap_round=0.4)
        a.rec["notes"] = (
            "Park map / notice board 9 wide x 9 tall under a gabled standing-seam roof on two green posts with "
            "concrete footings. Map face = ParkMapBoard_Face (kept, flat 6.9 x 4.8 panel, front face at y -0.10 "
            "facing -Y, bottom 2.3 above the pivot): put a map image (SurfaceGui / Decal) on its Front face. "
            "Box collision.")


# ------------------------------------------------------------------ DrinkingFountainPedestal
def fountain(lib, name="DrinkingFountainPedestal"):
    with lib.asset(name, category="Street", collision="Hull") as a:
        IR = "pkf_iron"
        a.lathe("Plinth", [(0, 0), (0.75, 0), (0.77, 0.06), (0.75, 0.15), (0.64, 0.22), (0.64, 0.3), (0.52, 0.38),
                           (0.44, 0.44), (0, 0.44)], IR, seg=24)
        lathe_f(a, "Column", [(0, 0.4, 0), (0.38, 0.4, 0), (0.38, 0.46, 1), (0.33, 3.55, 1), (0.33, 3.6, 0),
                              (0, 3.6, 0)], IR, seg=48, flutes=12, depth=0.13)
        a.lathe("Capital", [(0, 3.52), (0.38, 3.52), (0.42, 3.6), (0.42, 3.7), (0.5, 3.8), (0.58, 3.95),
                            (0, 3.95)], IR, seg=24)
        # steel bowl: outside up to a rolled rim, inside down to the drain
        a.lathe("Bowl", smooth_profile([(0, 3.86), (0.5, 3.88), (0.75, 4.05), (0.9, 4.3), (0.95, 4.45)], 2)
                + [(0.95, 4.5), (0.9, 4.5), (0.88, 4.44)]
                + smooth_profile([(0.86, 4.42), (0.7, 4.22), (0.4, 4.14), (0, 4.12)], 2)[1:], "steel", seg=28)
        a.lathe("Drain", [(0, 4.1), (0.13, 4.1), (0.13, 4.14), (0.1, 4.15), (0, 4.15)], "steel_dk", seg=12)
        for i in range(3):   # drain slots
            a.rbox(f"DrainSlot{i}", (-0.08, -0.06 + i * 0.05 - 0.012, 4.14), (0.08, -0.06 + i * 0.05 + 0.012, 4.155),
                   "black")
        # bubbler head with a guard, near the back
        a.tube("BubblerStem", (0, 0.32, 4.12), (0, 0.28, 4.44), 0.07, 0.06, "chrome", seg=10)
        a.lathe("Bubbler", [(0, 4.4), (0.1, 4.4), (0.12, 4.48), (0.08, 4.55), (0, 4.56)], "chrome", seg=10,
                loc=(0, 0.27, 0))
        pipe(a, "Guard", [(-0.12, 0.33, 4.36), (-0.12, 0.2, 4.6), (0.12, 0.2, 4.6), (0.12, 0.33, 4.36)], 0.025,
             "chrome", fillet=0.06, seg=6, arc=2)
        # push button housing on the front of the bowl
        a.rbox("ButtonBox", (-0.2, -1.07, 4.16), (0.2, -0.8, 4.44), "steel", bev=0.05, seg=2)
        a.lathe("Button", [(0, -0.02), (0.11, -0.02), (0.11, 0.04), (0.09, 0.07), (0, 0.075)], "brass", seg=12,
                loc=(0, -1.07, 4.3), rot=rot_to((0, -1, 0)))
        a.rec["notes"] = (
            "Outdoor drinking fountain 4.5 tall (bowl rim at 4.5): fluted green-black cast post on a moulded "
            "plinth, steel bowl with a drain, chrome bubbler with a guard at the back, brass push button on the "
            "front (-Y). Hull collision.")


# ------------------------------------------------------------------ ParkRailing14
def railing(lib, name="ParkRailing14"):
    with lib.asset(name, category="Street", collision="Box") as a:
        BK = "blk_metal"
        L = 10.35
        for k, x in enumerate((-L, 0.0, L)):
            a.rbox(f"Plate{k}", (x - 0.36, -0.36, 0.0), (x + 0.36, 0.36, 0.08), BK, bev=0.025)
            for d in (-1, 1):
                bolt(a, f"PlateBolt{k}{d}", (x + d * 0.24, d * 0.24, 0.08), (0, 0, 1), sw=BK, r=0.05)
            a.rbox(f"Post{k}", (x - 0.15, -0.15, 0.06), (x + 0.15, 0.15, 5.0), BK, bev=0.03)
            a.lathe(f"Finial{k}", [(0, 4.96), (0.19, 4.96), (0.19, 5.03), (0.09, 5.07), (0.135, 5.14), (0.1, 5.22),
                                   (0, 5.25)], BK, seg=10,
                    loc=(x, 0, 0))
        a.rbox("TopRail", (-L, -0.1, 4.72), (L, 0.1, 4.88), BK, bev=0.03)
        a.rbox("MidRail", (-L, -0.07, 4.3), (L, 0.07, 4.42), BK, bev=0.025)
        a.rbox("BottomRail", (-L, -0.07, 0.55), (L, 0.07, 0.67), BK, bev=0.025)
        for b, (x0, x1) in enumerate(((-L + 0.15, -0.15), (0.15, L - 0.15))):
            n = int((x1 - x0) / 0.55)
            step = (x1 - x0) / n
            for i in range(n):
                x = x0 + step * (i + 0.5)
                a.rbox(f"Picket{b}{i}", (x - 0.045, -0.045, 0.6), (x + 0.045, 0.045, 4.76), BK, bev=0.015)
        a.rec["notes"] = (
            "Black steel railing run 21 long x 5.25 tall: top rail (4.88), mid rail, bottom rail, square pickets "
            "~0.55 apart, three posts with ball finials on bolted base plates. Pivot at the centre of the run on "
            "the rail line (centre post). Runs along X; chain runs 20.7 apart (post to post) or share end posts. "
            "Box collision.")


# ------------------------------------------------------------------ ParkSignPost
def sign_post(lib, name="ParkSignPost"):
    with lib.asset(name, category="Street", collision="Box") as a:
        G = "pkf_galv"
        a.lathe("Collar", [(0, 0), (0.24, 0), (0.24, 0.1), (0.16, 0.16), (0, 0.16)], "pkf_concrete", seg=12)
        a.tube("Post", (0, 0, 0.08), (0, 0, 7.32), 0.11, 0.11, G, seg=12)
        a.lathe("PostCap", [(0, 7.28), (0.13, 7.28), (0.13, 7.36)] + smooth_profile([(0.13, 7.36), (0.1, 7.45),
                                                                                    (0, 7.5)], 2)[1:], G, seg=12)
        a.rbox("Blank", (-1.3, -0.2, 5.5), (1.3, -0.14, 7.1), "steel", bev=0.02)
        a.rbox("Face", (-1.27, -0.215, 5.53), (1.27, -0.195, 7.07), "post_white", bev=0.006, keep=True)
        w, y0, y1 = 0.07, -0.226, -0.21
        a.rbox("BorderT", (-1.17, y0, 6.9), (1.17, y1, 6.9 + w), "post_red", bev=0.006)
        a.rbox("BorderB", (-1.17, y0, 5.7 - w), (1.17, y1, 5.7), "post_red", bev=0.006)
        for s in (-1, 1):
            a.rbox(f"BorderS{s}", (min(s * 1.17, s * (1.17 - w)), y0, 5.63), (max(s * 1.17, s * (1.17 - w)), y1, 6.97),
                   "post_red", bev=0.006)
        text(a, "Text1", "NO", (0, -0.215, 6.55), 0.42, "post_red", depth=0.015, max_w=2.0)
        text(a, "Text2", "SWIMMING", (0, -0.215, 6.0), 0.42, "post_red", depth=0.015, max_w=2.05)
        for z in (5.85, 6.75):   # clamp straps round the post
            a.rbox(f"Clamp{z:.1f}", (-0.17, -0.16, z - 0.07), (0.17, 0.15, z + 0.07), "steel_dk", bev=0.03)
        a.rec["notes"] = (
            "Pond sign post 7.5 tall: galvanised pipe post in a small concrete collar, 2.6 x 1.6 sign (top 7.1) "
            "reading NO SWIMMING in red with a red border. Face = ParkSignPost_Face (kept, white, flat, front face "
            "at y -0.215 facing -Y) for a decal or recolour; the red letters and border sit on top of it. "
            "Box collision.")


# ------------------------------------------------------------------ PicnicTable6
def picnic_table(lib, name="PicnicTable6"):
    with lib.asset(name, category="Yard", collision="Hull") as a:
        G, OK = "pkf_galv", "pkf_oak"
        hx = 4.5
        tops = [-1.94 + 0.79 * i for i in range(5)]
        for i, y0 in enumerate(tops):
            a.rbox(f"Top{i}", (-hx, y0, 3.59), (hx, y0 + 0.72, 3.75), OK, bev=0.05)
        seats = [(2.65, 3.27), (3.33, 3.95)]
        for s in (-1, 1):
            for j, (y0, y1) in enumerate(seats):
                ya, yb = sorted((s * y0, s * y1))
                a.rbox(f"Seat{s}{j}", (-hx, ya, 2.085), (hx, yb, 2.25), OK, bev=0.05)
        for k, x in enumerate((-3.4, 3.4)):
            pipe(a, f"Frame{k}", [(x, -3.62, 0.08), (x, -1.2, 3.5), (x, 1.2, 3.5), (x, 3.62, 0.08)], 0.09, G,
                 fillet=0.35, seg=10, arc=3)
            pipe(a, f"SeatBearer{k}", [(x, -4.05, 2.01), (x, 4.05, 2.01)], 0.09, G, seg=10)
            a.rbox(f"TopBearer{k}", (x - 0.09, -1.9, 3.45), (x + 0.09, 1.9, 3.6), G, bev=0.03)
            for s in (-1, 1):
                a.rbox(f"Foot{k}{s}", (x - 0.2, s * 3.66 - 0.22, 0.0), (x + 0.2, s * 3.66 + 0.22, 0.08), G, bev=0.03)
                for y0, y1 in seats:
                    bolt(a, f"SeatBolt{k}{s}{y0}", (x, s * (y0 + y1) / 2, 2.25), (0, 0, 1))
            for i, y0 in enumerate(tops):
                bolt(a, f"TopBolt{k}{i}", (x, y0 + 0.36, 3.75), (0, 0, 1))
        pipe(a, "Spine", [(-3.45, 0, 3.4), (3.45, 0, 3.4)], 0.08, G, seg=10)
        for s in (-1, 1):   # diagonal braces from the spine out to the seat bearers
            for k, x in enumerate((-3.4, 3.4)):
                pipe(a, f"Brace{k}{s}", [(x * 0.55, 0, 3.38), (x, s * 2.3, 2.03)], 0.06, G, seg=8)
        a.rec["notes"] = (
            "Park picnic table 9 x 8.3: five oak top slats (top 3.75), two oak seat slats each side (seat top "
            "2.25), galvanised pipe A-frames with seat bearers, spine and braces, carriage bolts. Seats run along "
            "X on both sides (-Y and +Y). Hull collision.")


# ------------------------------------------------------------------ ParkGrillPost
def grill_post(lib, name="ParkGrillPost"):
    with lib.asset(name, category="Yard", collision="Hull") as a:
        BK = "blk_metal"
        a.lathe("Footing", [(0, 0), (0.72, 0), (0.72, 0.3), (0.64, 0.38), (0, 0.38)], "pkf_concrete", seg=20)
        a.tube("Post", (0, 0, 0.3), (0, 0, 3.45), 0.17, 0.17, BK, seg=12)
        a.lathe("Swivel", [(0, 3.3), (0.26, 3.3), (0.3, 3.36), (0.3, 3.56), (0.26, 3.62), (0, 3.62)], "steel_dk", seg=16)
        a.tube("SwivelPin", (0.28, 0, 3.46), (0.42, 0, 3.46), 0.04, 0.04, "steel_dk", seg=6)
        a.rbox("Bracket", (-0.7, -0.4, 3.58), (0.7, 0.4, 3.72), BK, bev=0.03)
        hx, hy, z0, z1, t = 1.35, 0.9, 3.7, 4.55, 0.07
        a.rbox("BoxFloor", (-hx, -hy, z0), (hx, hy, z0 + 0.09), BK, bev=0.03)
        a.rbox("BoxF", (-hx, -hy, z0), (hx, -hy + t, z1), BK, bev=0.025)
        a.rbox("BoxB", (-hx, hy - t, z0), (hx, hy, z1 + 0.55), BK, bev=0.025)
        for s in (-1, 1):
            # side walls rise to a sloped wind guard at the back
            hull(a, f"BoxS{s}", [(s * hx, y, z) for y, z in ((-hy, z0), (hy, z0), (hy, z1 + 0.55), (0.1, z1 + 0.2),
                                                              (-hy, z1))]
                 + [(s * (hx - t), y, z) for y, z in ((-hy, z0), (hy, z0), (hy, z1 + 0.55), (0.1, z1 + 0.2),
                                                       (-hy, z1))], BK, bev=0.02, seg=1)
        # rolled front lip and side grips
        a.tube("Lip", (-hx - 0.02, -hy - 0.02, z1 - 0.02), (hx + 0.02, -hy - 0.02, z1 - 0.02), 0.05, 0.05, BK, seg=8)
        for s in (-1, 1):
            pipe(a, f"Grip{s}", [(s * hx, -0.4, 4.3), (s * (hx + 0.18), -0.4, 4.3), (s * (hx + 0.18), 0.4, 4.3),
                                 (s * hx, 0.4, 4.3)], 0.035, "steel_dk", fillet=0.08, seg=6, arc=2)
        # draft vents on the front wall
        for i in range(3):
            x = -0.5 + 0.5 * i
            a.rbox(f"Vent{i}", (x - 0.16, -hy - 0.012, 3.95), (x + 0.16, -hy + 0.01, 4.03), "pkf_ash", bev=0.008)
        a.rbox("Ash", (-hx + t, -hy + t, z0 + 0.08), (hx - t, hy - t, z0 + 0.2), "pkf_ash", bev=0.03)
        # cooking grate (kept): frame + bars, hinge knuckles at the back, lift handle at the front
        gz = 4.45
        gx, gy = hx - t - 0.03, hy - t - 0.03
        g = [a.rbox("CleanGrate", (-gx, -gy, gz - 0.04), (gx, -gy + 0.06, gz + 0.03), "steel_dk", bev=0.015,
                    keep=True)]
        g.append(a.rbox("CleanGrateBk", (-gx, gy - 0.06, gz - 0.04), (gx, gy, gz + 0.03), "steel_dk", bev=0.015,
                        keep=True))
        for s in (-1, 1):
            g.append(a.rbox(f"CleanGrateS{s}", (min(s * gx, s * (gx - 0.06)), -gy, gz - 0.04),
                            (max(s * gx, s * (gx - 0.06)), gy, gz + 0.03), "steel_dk", bev=0.015, keep=True))
        for i in range(13):
            x = -gx + 0.1 + i * (2 * gx - 0.2) / 12
            g.append(a.tube(f"CleanGrateBar{i}", (x, -gy + 0.02, gz), (x, gy - 0.02, gz), 0.022, 0.022, "steel_dk",
                            seg=4, keep=True))
        for s in (-1, 1):
            g.append(a.tube(f"CleanGrateKnuckle{s}", (s * 0.9 - 0.15, gy - 0.02, gz), (s * 0.9 + 0.15, gy - 0.02, gz),
                            0.05, 0.05, "steel_dk", seg=8, keep=True))
        g.append(pipe(a, "CleanGrateHandle", [(-0.3, -gy + 0.03, gz + 0.02), (-0.3, -gy - 0.06, gz + 0.14),
                                              (0.3, -gy - 0.06, gz + 0.14), (0.3, -gy + 0.03, gz + 0.02)], 0.025,
                      "steel_dk", fillet=0.05, seg=6, arc=2, keep=True))
        join_parts(a, g)
        a.tube("HingeRod", (-hx + t, gy - 0.02, gz), (hx - t, gy - 0.02, gz), 0.025, 0.025, "steel_dk", seg=6)
        no_collide(a, "CleanGrate")
        a.rec["notes"] = (
            "Park charcoal grill 2.8 x 1.9 box on one steel post (swivel collar) in a concrete footing; cooking "
            "grate at 4.45. CleanGrate = ParkGrillPost_CleanGrate (kept, the cleaning surface, non-colliding): it "
            "hinges along X at the back, y +0.80, z 4.45 above the pivot; rotate the front edge up to open. Raised "
            "wind guard at the back, front lip, side grips, ash bed. Hull collision.")


# ------------------------------------------------------------------ ChessTableConcrete
def checker(a, cx, cy, z_top, z_bot, n, sq, light, dark):
    """Inlaid n x n board: flat squares at z_top, light edge walls down to z_bot (inside the slab)."""
    half = n * sq / 2
    bl, bd = bmesh.new(), bmesh.new()
    for i in range(n):
        for j in range(n):
            bm = bd if (i + j) % 2 == 0 else bl
            x0, y0 = cx - half + i * sq, cy - half + j * sq
            vs = [bm.verts.new((x, y, z_top)) for x, y in ((x0, y0), (x0 + sq, y0), (x0 + sq, y0 + sq), (x0, y0 + sq))]
            bm.faces.new(vs)
    c = [(cx - half, cy - half), (cx + half, cy - half), (cx + half, cy + half), (cx - half, cy + half)]
    for k in range(4):
        (x0, y0), (x1, y1) = c[k], c[(k + 1) % 4]
        vs = [bl.verts.new(p) for p in ((x0, y0, z_bot), (x1, y1, z_bot), (x1, y1, z_top), (x0, y0, z_top))]
        bl.faces.new(vs)
    for bm in (bl, bd):
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    a._finish("BoardLight", bl, light, recalc=False, smooth=False)
    a._finish("BoardDark", bd, dark, recalc=False, smooth=False)


def chess_table(lib, name="ChessTableConcrete"):
    with lib.asset(name, category="Yard", collision="Box") as a:
        C = "pkf_concrete"
        h = 1.875
        a.rbox("Plinth", (-0.95, -0.95, 0.0), (0.95, 0.95, 0.3), C, bev=0.06, seg=2)
        a.rbox("Pedestal", (-0.5, -0.5, 0.25), (0.5, 0.5, 3.0), C, bev=0.06, seg=2, taper=(1.25, 1.25))
        a.rbox("Corbel", (-0.85, -0.85, 2.95), (0.85, 0.85, 3.4), C, bev=0.06, seg=2, taper=(1.25, 1.25))
        a.rbox("Top", (-h, -h, 3.35), (h, h, 3.735), C, bev=0.08, seg=2)
        checker(a, 0, 0, 3.75, 3.72, 8, 0.33, "pkf_chess_lt", "granite_dk")
        a.rec["notes"] = (
            "Precast concrete chess table: 3.75 square top at 3.75 with an inlaid 8 x 8 board (2.64 square, "
            "light / dark stone squares), tapered pedestal on a plinth. Pair with four StoolConcrete. Box collision.")


def stool(lib, name="StoolConcrete"):
    with lib.asset(name, category="Yard", collision="Hull") as a:
        prof = ([(0, 0), (0.86, 0), (0.9, 0.05)]
                + smooth_profile([(0.9, 0.08), (0.82, 0.3), (0.75, 0.75), (0.73, 1.4), (0.76, 1.85), (0.86, 2.08)], 2)
                + [(0.9, 2.14), (0.9, 2.2), (0.86, 2.25), (0, 2.25)])
        a.lathe("Body", prof, "pkf_concrete", seg=28)
        a.rec["notes"] = ("Round precast concrete stool 1.8 across, seat 2.25 high, slightly flared foot. "
                          "Hull collision.")


if __name__ == "__main__":
    lib = Library("gen_park_furniture")
    park_bench(lib)
    park_lamp(lib)
    park_trash_can(lib)
    park_recycle_bin(lib)
    park_name_sign(lib)
    bike_rack(lib)
    park_map_board(lib)
    fountain(lib)
    railing(lib)
    sign_post(lib)
    picnic_table(lib)
    grill_post(lib)
    chess_table(lib)
    stool(lib)
    lib.finish()
