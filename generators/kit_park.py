"""Linden Park ground kit: turf tiles, asphalt paths and loop curve, granite edging, plaza disc, paver pads, play
rubber, service pad, dog-run gravel and the natural pond tile (the hero piece).

Map scale 1 ft = 1.5 studs, 1 Blender unit = 1 stud. Heights once placed (top surface above world ground y = 0):
turf 0.1 (tiles are 0.2 thick: place their pivot at y = -0.1), asphalt paths 0.25 (pivot y = 0, they sink 0.1 into
the turf), edging 0.3, plaza and pads 0.28 (rims 0.3), play rubber 0.3 (curb 0.38), service pad 0.28, dog run ~0.2.
Front = -Y. Pivot bottom centre, except:
- curves (path / edging): pivot at the arc's circle centre. The installer puts the pivot at the bounding-box bottom
  centre, so each curve carries a tiny invisible, non-colliding <Asset>_PivotMarker that makes the box centre fall on
  the circle centre. Keep it.
- the pond: bounding-box bottom = the basin base at -2.2 below the lawn level 0, see ParkPondNatural notes.

Orientation in Studio (from install_asset.luau: meshes land as Roblox (x, z, -y), then the pivot (LookVector +Z) is
turned to identity): at rotation 0 Blender -Y = world -Z (north), Blender +Y = world +Z (south) and Blender +X =
world -X (west). So plan x (world +X, east) maps to Blender -X: the pond outline is built with PLAN_X = -1.

Brief: seen from standing height and from the follow camera while raking leaves / picking trash, so detail is in the
plan view: joints, paver patterns, worn crack seals, muddy banks and waterline stones. Style A, sturdy municipal park.
"""

import math
import os
import random
import sys

import bmesh
from mathutils import Vector, geometry

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from palette import PALETTE, REFLECTANCE  # noqa: E402

PALETTE.update({
    "pkg_asphalt": ("4A4A4C", 0.9, 0.0, "Asphalt", 0),          # park path asphalt, sun-faded
    "pkg_asphalt_seal": ("2A2A2C", 0.7, 0.0, "Asphalt", 0),     # tar crack seal
    "pkg_asphalt_patch": ("3C3D40", 0.85, 0.0, "Asphalt", 0),   # newer patch
    "pkg_granite": ("8E8C87", 0.55, 0.0, "SmoothPlastic", 0),   # granite curb / rims
    "pkg_paver_dk": ("86837D", 0.6, 0.0, "SmoothPlastic", 0),   # darker paver
    "pkg_grout": ("6F6B65", 0.9, 0.0, "Concrete", 0),           # paver bedding / joints
    "pkg_rubber_terra": ("A5634E", 0.95, 0.0, "Rubber", 0),     # poured play rubber
    "pkg_rubber_bluegrey": ("6E7F8B", 0.95, 0.0, "Rubber", 0),
    "pkg_rubber_sand": ("B7A68A", 0.95, 0.0, "Rubber", 0),
    "pkg_conc_stain": ("A29D94", 0.9, 0.0, "Concrete", 0),      # water stain on the service pad
    "pkg_conc_oil": ("7E7A74", 0.9, 0.0, "Concrete", 0),        # oil drip
    "pkg_dg_tan": ("B39A73", 0.95, 0.0, "Ground", 0),           # decomposed granite
    "pkg_dg_worn": ("9A8463", 0.95, 0.0, "Ground", 0),          # compacted, worn DG
    "pkg_pond_mud": ("76654A", 0.95, 0.0, "Mud", 0),
    "pkg_pond_stone_dk": ("7A7770", 0.6, 0.0, "SmoothPlastic", 0),
    "pkg_pond_stone": ("989489", 0.6, 0.0, "SmoothPlastic", 0),
    "pkg_pond_stone_warm": ("9C8B72", 0.65, 0.0, "SmoothPlastic", 0),
    "pkg_pond_sedge": ("55743A", 0.9, 0.0, "SmoothPlastic", 0),
    "pkg_pond_sedge_lt": ("7C9446", 0.9, 0.0, "SmoothPlastic", 0),
    "pkg_pond_sedge_dry": ("B09C5C", 0.9, 0.0, "SmoothPlastic", 0),
    "pkg_pond_deep": ("264B47", 0.15, 0.0, "SmoothPlastic", 0.8),
    "pkg_pond_water": ("4F7D72", 0.15, 0.0, "SmoothPlastic", 0.35),
    "pkg_pivot_marker": ("FF00FF", 1.0, 0.0, "SmoothPlastic", 1.0),
})
REFLECTANCE["pkg_pond_water"] = 0.15

from lib_common import Library  # noqa: E402
from gen_street import slab  # noqa: E402
from gen_shrubs import Cards, blade  # noqa: E402

FT = 1.5
CAT = "Landscape"
PLAN_X = -1   # plan +x (east) -> Blender -X, see the module docstring


# ------------------------------------------------------------------ small geometry helpers
def inset_poly(pts, c):
    """Convex CCW polygon (x, y) offset inward by c (edge lines moved left, corners re-intersected)."""
    n = len(pts)
    lines = []
    for i in range(n):
        p, q = Vector(pts[i]), Vector(pts[(i + 1) % n])
        t = (q - p).normalized()
        nrm = Vector((-t.y, t.x))
        lines.append((p + nrm * c, t))
    out = []
    for i in range(n):
        (p1, t1), (p2, t2) = lines[i - 1], lines[i]
        den = t1.x * t2.y - t1.y * t2.x
        if abs(den) < 1e-9:
            out.append(tuple(p2))
            continue
        d = p2 - p1
        s = (d.x * t2.y - d.y * t2.x) / den
        out.append(tuple(p1 + t1 * s))
    return out


def ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if a > 0 else pts[::-1]


def add_paver(bm, pts, zb, zt, c):
    """Open-bottom chamfered prism (paver / tile) on CCW outline pts, sides zb..zt-c, chamfer c to the top."""
    pts = ccw(pts)
    top = inset_poly(pts, c)
    b = [bm.verts.new((x, y, zb)) for x, y in pts]
    m = [bm.verts.new((x, y, zt - c)) for x, y in pts]
    t = [bm.verts.new((x, y, zt)) for x, y in top]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((b[i], b[j], m[j], m[i]))
        bm.faces.new((m[i], m[j], t[j], t[i]))
    bm.faces.new(t)


def add_prism(bm, pts, zb, zt):
    """Closed straight prism on a polygon (any shape; caps by triangle fill)."""
    pts = ccw(pts)
    b = [bm.verts.new((x, y, zb)) for x, y in pts]
    t = [bm.verts.new((x, y, zt)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((b[i], b[j], t[j], t[i]))
    for ring in (b, t):
        es = [bm.edges.get((ring[i], ring[(i + 1) % n])) for i in range(n)]
        bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=es)


def profile_sweep(a, role, prof, frames, swatch, keep=False, collide=True, sharp=35):
    """Closed solid: a closed (u, z) profile swept through frames [(origin (x, y), lateral unit (nx, ny))]."""
    bm = bmesh.new()
    rings = []
    for (ox, oy), (nx, ny) in frames:
        rings.append([bm.verts.new((ox + nx * u, oy + ny * u, z)) for u, z in prof])
    m = len(prof)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1][::-1])
    return a._finish(role, bm, swatch, keep=keep, collide=collide, sharp=sharp)


def slab_profile(w, h, bev, seg=2, z0=0.0):
    """Cross-section of a slab w wide (u = -w/2..w/2), z0..h, top side edges rounded by bev."""
    pr = [(-w / 2, z0), (w / 2, z0)]
    for k in range(seg + 1):
        t = math.pi / 2 * k / seg
        pr.append((w / 2 - bev + bev * math.cos(t), h - bev + bev * math.sin(t)))
    for k in range(seg + 1):
        t = math.pi / 2 + math.pi / 2 * k / seg
        pr.append((-w / 2 + bev + bev * math.cos(t), h - bev + bev * math.sin(t)))
    return pr


def box_bm(lo, hi, bev, seg=1):
    lo, hi = Vector(lo), Vector(hi)
    h = (hi - lo) / 2
    c = (lo + hi) / 2
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * h.x + c.x, v.co.y * h.y + c.y, v.co.z * h.z + c.z))
    if bev > 0:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=min(bev, min(h) * 0.95), offset_type="OFFSET", segments=seg,
                        profile=0.5, affect="EDGES", clamp_overlap=True)
    return bm


def bent_stone(a, role, r, w, th0, th1, z1, swatch, bev=0.06, seg=2, cuts=4, z0=0.0, keep=False):
    """Bevelled curb stone bent onto an arc: centreline radius r, width w (radially), angles th0..th1 (rad)."""
    L = r * (th1 - th0)
    bm = box_bm((-L / 2, -w / 2, z0), (L / 2, w / 2, z1), bev, seg)
    for k in range(1, cuts):
        x = -L / 2 + L * k / cuts
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0),
                               plane_no=(1, 0, 0))
    thc = (th0 + th1) / 2
    for v in bm.verts:
        x, y, z = v.co
        th = thc + x / r
        rad = r + y
        v.co = Vector((rad * math.cos(th), rad * math.sin(th), z))
    return a._finish(role, bm, swatch, keep=keep)


def pivot_marker(a, geom_lo, geom_hi, z=0.05):
    """Invisible, non-colliding speck that makes the bounding-box centre land on the origin (the arc centre)."""
    mx = -geom_hi[0] if geom_lo[0] + geom_hi[0] > 0 else -geom_lo[0]
    my = -geom_hi[1] if geom_lo[1] + geom_hi[1] > 0 else -geom_lo[1]
    ob = a.rbox("PivotMarker", (mx - 0.02, my - 0.02, z - 0.02), (mx + 0.02, my + 0.02, z + 0.02),
                "pkg_pivot_marker", keep=True)
    ob["collide"] = False
    return ob


def ribbon(a, role, pts, w, z0, z1, swatch, collide=False, taper=True):
    """Thin flat strip along a polyline (crack seal), narrowing to 30 % at both ends."""
    bm = bmesh.new()
    n = len(pts)
    rings = []
    for i in range(n):
        p = Vector(pts[i])
        t = (Vector(pts[min(n - 1, i + 1)]) - Vector(pts[max(0, i - 1)])).normalized()
        nx, ny = -t.y, t.x
        f = i / (n - 1)
        k = (0.3 + 0.7 * math.sin(math.pi * f) ** 0.5) if taper else 1.0
        hw = w / 2 * k
        rings.append([bm.verts.new((p.x + nx * u, p.y + ny * u, z)) for u, z in
                      ((-hw, z0), (hw, z0), (hw, z1), (-hw, z1))])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1][::-1])
    return a._finish(role, bm, swatch, collide=collide)


def wander(rng, n, amp):
    """Smooth random lateral offsets (n values) for crack lines."""
    raw = [rng.uniform(-1, 1) for _ in range(n + 4)]
    sm = [(raw[i] + 2 * raw[i + 1] + 3 * raw[i + 2] + 2 * raw[i + 3] + raw[i + 4]) / 9 for i in range(n)]
    return [v * amp * 2.2 for v in sm]


def blob(cx, cy, rx, ry, n, rng, wob=0.15, rot=0.0):
    pts = []
    ph = [rng.uniform(0, 6.28) for _ in range(3)]
    for i in range(n):
        t = math.tau * i / n
        k = 1 + wob * (0.6 * math.sin(2 * t + ph[0]) + 0.3 * math.sin(3 * t + ph[1]) + 0.2 * math.sin(5 * t + ph[2]))
        x, y = math.cos(t) * rx * k, math.sin(t) * ry * k
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
    return pts


def flat_shape(a, role, pts, z0, z1, swatch, collide=False):
    bm = bmesh.new()
    add_prism(bm, pts, z0, z1)
    return a._finish(role, bm, swatch, collide=collide)


# ------------------------------------------------------------------ turf
def turf_tile(lib, name, s, swatch):
    with lib.asset(name, CAT, "Box",
                   notes=f"Lawn tile {s:g} x {s:g} x 0.2 ({s / FT:g} ft square). Place the pivot at y = -0.1 so the "
                         f"top is at 0.1. Tiles butt edge to edge with square edges (no bevel: a rounded edge "
                         f"showed a dark line at every seam) and all use the turf green, so a lawn of tiles reads "
                         f"as one (the Grass material's texture is world-mapped).") as a:
        a.rbox("Turf", (-s / 2, -s / 2, 0), (s / 2, s / 2, 0.2), swatch, bev=0.0)


# ------------------------------------------------------------------ asphalt paths
def path_cracks(a, L, W, rng, top):
    """Worn look: a tar-sealed crack or two and maybe a newer patch, all 0.012 proud and non-colliding."""
    n = 0 if L < 4 else (1 if L < 10 else 2)
    if L < 4 and rng.random() < 0.6:
        n = 1
    for k in range(n):
        y = rng.uniform(-L / 2 + 1.0, L / 2 - 1.0)
        if rng.random() < 0.7:     # transverse crack, across most of the width
            x0, x1 = -W / 2 + rng.uniform(0.6, 2.0), W / 2 - rng.uniform(0.6, 2.0)
            m = 12
            off = wander(rng, m, 0.35)
            pts = [(x0 + (x1 - x0) * i / (m - 1), y + off[i]) for i in range(m)]
        else:                      # meandering longitudinal crack
            x = rng.uniform(-W / 4, W / 4)
            y0, y1 = max(-L / 2 + 0.6, y - 4), min(L / 2 - 0.6, y + 4)
            m = 12
            off = wander(rng, m, 0.4)
            pts = [(x + off[i], y0 + (y1 - y0) * i / (m - 1)) for i in range(m)]
        ribbon(a, f"Seal{k}", pts, rng.uniform(0.14, 0.22), top - 0.01, top + 0.012, "pkg_asphalt_seal")
    if L >= 10 and rng.random() < 0.8:
        pw, pl = rng.uniform(2.2, min(4.5, W * 0.45)), rng.uniform(2.0, 3.5)
        px = rng.uniform(-W / 2 + pw / 2 + 0.8, W / 2 - pw / 2 - 0.8)
        py = rng.uniform(-L / 2 + pl / 2 + 0.8, L / 2 - pl / 2 - 0.8)
        pts = [(px - pw / 2, py - pl / 2), (px + pw / 2, py - pl / 2 + 0.1), (px + pw / 2 - 0.05, py + pl / 2),
               (px - pw / 2 + 0.08, py + pl / 2 - 0.06)]
        bm = bmesh.new()
        add_paver(bm, pts, top - 0.01, top + 0.012, 0.01)
        a._finish("Patch", bm, "pkg_asphalt_patch", collide=False)


def path_slab(lib, wft, lft):
    W, L, H = wft * FT, lft * FT, 0.25
    name = f"ParkPath{wft:g}x{lft:g}"
    with lib.asset(name, CAT, "Box",
                   notes=f"Asphalt path {W:g} wide (X) x {L:g} long (Y) x {H:g} ({wft:g} x {lft:g} ft), no edging. "
                         f"Pivot y = 0: top at 0.25, bottom sinks 0.1 into the turf. Ends are cut square (no "
                         f"bevel) so pieces butt along Y; the long sides are rounded 0.06. Crack seals / patch are "
                         f"0.012 proud and non-colliding.") as a:
        prof = slab_profile(W, H, 0.06)
        profile_sweep(a, "Slab", prof, [((0, -L / 2), (1, 0)), ((0, L / 2), (1, 0))], "pkg_asphalt")
        path_cracks(a, L, W, random.Random(hash((wft, lft)) & 0xffff), H)


ARC0, ARC1 = -math.pi / 2, -math.pi / 2 + math.radians(22.5)


def path_curve(lib, name="ParkPathCurve22p5"):
    rc, W, H, n = 27.0, 15.0, 0.25, 10
    with lib.asset(name, CAT, "PreciseConvexDecomposition",
                   notes="22.5 deg arc of the 10 ft path: centreline r 27, inner r 19.5, outer r 34.5, 0.25 thick "
                         "(top 0.25 at pivot y = 0). PIVOT AT THE CIRCLE CENTRE (an invisible non-colliding "
                         "PivotMarker part centres the bounding box there; keep it). At rotation 0 the arc starts due "
                         "north of the centre (Blender -Y, world -Z) and sweeps toward Blender +X = world -X (west); "
                         "copies at yaw +22.5 / +45 / +67.5 (CFrame.Angles(0, rad, 0)) continue it into the "
                         "north-west quarter circle. Ends cut square on radial lines.") as a:
        prof = slab_profile(W, H, 0.06)
        frames = []
        for k in range(n + 1):
            th = ARC0 + (ARC1 - ARC0) * k / n
            c, s = math.cos(th), math.sin(th)
            frames.append(((rc * c, rc * s), (c, s)))
        ob = profile_sweep(a, "Slab", prof, frames, "pkg_asphalt")
        rng = random.Random(77)
        th = ARC0 + (ARC1 - ARC0) * 0.55
        off = wander(rng, 12, 0.012)
        pts = [((19.5 + 1.2 + 12.6 * i / 11) * math.cos(th + off[i]),
                (19.5 + 1.2 + 12.6 * i / 11) * math.sin(th + off[i])) for i in range(12)]
        ribbon(a, "Seal0", pts, 0.18, H - 0.01, H + 0.012, "pkg_asphalt_seal")
        pivot_marker(a, (0.0, -34.5), (34.5 * math.sin(math.radians(22.5)), -19.5 * math.cos(math.radians(22.5))))
        del ob


# ------------------------------------------------------------------ granite edging
EW, EH = 0.75, 0.3


def edge_straight(lib, lft):
    L = lft * FT
    n = max(1, round(L / 6.0))
    with lib.asset(f"ParkEdge{lft:g}", CAT, "Box",
                   notes=f"Granite curb edging {L:g} long (Y) x {EW:g} wide x {EH:g} tall ({lft:g} ft), {n} stone(s) "
                         f"with chamfered ends (the V joint). Pivot y = 0, top 0.3. Lay along a path edge with its "
                         f"centreline on the asphalt edge (it overlaps the path 0.375).") as a:
        sl = L / n
        for i in range(n):
            y0 = -L / 2 + i * sl
            a.rbox(f"Stone{i}", (-EW / 2, y0 - (0.005 if i else 0), 0), (EW / 2, y0 + sl + (0.005 if i < n - 1 else 0), EH), "pkg_granite", bev=0.06,
                   seg=2)


def edge_curve(lib, name, r, n_stones, which):
    with lib.asset(name, CAT, "PreciseConvexDecomposition",
                   notes=f"Granite curb edging on a 22.5 deg arc, centreline r {r:g} ({which} edge of the 10 ft loop "
                         f"path), {EW:g} wide x {EH:g} tall, {n_stones} bent stones. PIVOT AT THE CIRCLE CENTRE (keep "
                         f"the invisible PivotMarker part), same sweep as ParkPathCurve22p5: starts due north "
                         f"(world -Z) and sweeps toward world -X at rotation 0; step copies +22.5 deg yaw.") as a:
        span = (ARC1 - ARC0) / n_stones
        for i in range(n_stones):
            bent_stone(a, f"Stone{i}", r, EW, ARC0 + i * span - (0.005 / r if i else 0), ARC0 + (i + 1) * span + (0.005 / r if i < n_stones - 1 else 0), EH,
                       "pkg_granite", bev=0.06, seg=2, cuts=4 if r > 25 else 3)
        ro, ri = r + EW / 2, r - EW / 2
        pivot_marker(a, (0.0, -ro), (ro * math.sin(ARC1 - ARC0), -ri * math.cos(ARC1 - ARC0)))


# ------------------------------------------------------------------ plaza disc
def plaza(lib, name="ParkPlazaRound26"):
    R_OUT = 19.5
    R_RIM = 18.4
    with lib.asset(name, CAT, "Hull",
                   notes="Round stone-paver plaza 26 ft (39 studs) across. Concrete bedding disc to 0.2, pavers to "
                         "0.28 (grey joints 0.1 between them): plain centre disc r 11 under the 14 ft fountain, then "
                         "4 rings of trapezoid pavers (dark / light / light / dark) with 8 dark radial spokes, and a "
                         "12-stone granite rim r 18.4..19.5 at 0.3. Pivot = centre, y = 0.") as a:
        a.lathe("Bed", [(0, 0), (R_RIM + 0.05, 0), (R_RIM + 0.05, 0.2), (0, 0.2)], "pkg_grout", seg=24)
        a.lathe("Centre", [(0, 0.15), (10.95, 0.15), (10.95, 0.25), (10.91, 0.275), (10.87, 0.28), (0, 0.28)],
                "granite_lt", seg=40)
        rings = [(11.05, 12.85, 32, "dk"), (12.85, 14.65, 40, "lt"), (14.65, 16.55, 40, "lt"),
                 (16.55, 18.4, 40, "dk")]
        g = 0.1
        bms = {"granite_lt": bmesh.new(), "pkg_paver_dk": bmesh.new()}
        for ri, (r0, r1, n, tone) in enumerate(rings):
            for j in range(n):
                ta, tb = math.tau * j / n, math.tau * (j + 1) / n
                spoke = (j % (n // 8) == 0) and tone == "lt"
                sw = "pkg_paver_dk" if (tone == "dk" or spoke) else "granite_lt"
                ra, rb = r0 + g / 2, r1 - g / 2
                pts = [(ra * math.cos(ta + g / 2 / ra), ra * math.sin(ta + g / 2 / ra)),
                       (rb * math.cos(ta + g / 2 / rb), rb * math.sin(ta + g / 2 / rb)),
                       (rb * math.cos(tb - g / 2 / rb), rb * math.sin(tb - g / 2 / rb)),
                       (ra * math.cos(tb - g / 2 / ra), ra * math.sin(tb - g / 2 / ra))]
                add_paver(bms[sw], pts, 0.15, 0.28, 0.025)
        for sw, bm in bms.items():
            a._finish("Pavers_" + sw, bm, sw)
        for i in range(12):
            t0, t1 = math.tau * i / 12, math.tau * (i + 1) / 12
            bent_stone(a, f"Rim{i}", (R_RIM + R_OUT) / 2, R_OUT - R_RIM, t0 + 0.004, t1 - 0.004, 0.3, "pkg_granite",
                       bev=0.05, seg=1, cuts=2)


# ------------------------------------------------------------------ paver pads
def paver_pad(lib, name, W, D, seed):
    rim = 0.9
    with lib.asset(name, CAT, "Box",
                   notes=f"Paver pad {W:g} x {D:g} (X x Y): running-bond grey pavers (two tones) to 0.28 on a "
                         f"concrete bed, granite rim {rim:g} wide at 0.3 all round. Pivot bottom centre, y = 0. Long "
                         f"side along X; turn 90 deg as needed.") as a:
        a.rbox("Bed", (-W / 2 + 0.1, -D / 2 + 0.1, 0), (W / 2 - 0.1, D / 2 - 0.1, 0.2), "pkg_grout", bev=0.03)
        x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
        a.rbox("RimN", (x0, y1 - rim, 0), (x1, y1, 0.3), "pkg_granite", bev=0.06, seg=2)
        a.rbox("RimS", (x0, y0, 0), (x1, y0 + rim, 0.3), "pkg_granite", bev=0.06, seg=2)
        a.rbox("RimW", (x0, y0 + rim - 0.04, 0), (x0 + rim, y1 - rim + 0.04, 0.3), "pkg_granite", bev=0.06, seg=2)
        a.rbox("RimE", (x1 - rim, y0 + rim - 0.04, 0), (x1, y1 - rim + 0.04, 0.3), "pkg_granite", bev=0.06, seg=2)
        ix0, ix1, iy0, iy1 = x0 + rim + 0.02, x1 - rim - 0.02, y0 + rim + 0.02, y1 - rim - 0.02
        rows = max(1, round((iy1 - iy0) / 1.5))
        ph = (iy1 - iy0) / rows
        cols = max(1, round((ix1 - ix0) / 3.0))
        pl = (ix1 - ix0) / cols
        g = 0.09
        rng = random.Random(seed)
        bms = {"granite_lt": bmesh.new(), "pkg_paver_dk": bmesh.new()}
        for j in range(rows):
            off = 0 if j % 2 == 0 else pl / 2
            ya, yb = iy0 + j * ph + g / 2, iy0 + (j + 1) * ph - g / 2
            for i in range(-1, cols + 1):
                xa, xb = ix0 + i * pl + off + g / 2, ix0 + (i + 1) * pl + off - g / 2
                xa, xb = max(xa, ix0 + g / 2), min(xb, ix1 - g / 2)
                if xb - xa < 0.4:
                    continue
                sw = "pkg_paver_dk" if rng.random() < 0.3 else "granite_lt"
                add_paver(bms[sw], [(xa, ya), (xb, ya), (xb, yb), (xa, yb)], 0.15, 0.28, 0.03)
        for sw, bm in bms.items():
            a._finish("Pavers_" + sw, bm, sw)


# ------------------------------------------------------------------ play rubber
def play_rubber(lib, name="ParkPlayRubber64x22"):
    W, D, cw = 96.0, 33.0, 0.6
    with lib.asset(name, CAT, "Box",
                   notes="Poured-rubber play surface 96 x 33 (64 x 22 ft): terracotta rubber top 0.3 with blue-grey "
                         "and sand inlay patches (0.015 proud, non-colliding), inside a 0.6 wide concrete curb with "
                         "top 0.38 (walk-over). Pivot bottom centre, y = 0. Rubber Material (check Enum.Material."
                         "Rubber in Studio).") as a:
        a.rbox("Rubber", (-W / 2 + cw - 0.05, -D / 2 + cw - 0.05, 0), (W / 2 - cw + 0.05, D / 2 - cw + 0.05, 0.3),
               "pkg_rubber_terra", bev=0.03)
        x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
        for nm, lo, hi in (("CurbN", (x0, y1 - cw, 0), (x1, y1, 0.38)), ("CurbS", (x0, y0, 0), (x1, y0 + cw, 0.38)),
                           ("CurbW", (x0, y0 + cw - 0.04, 0), (x0 + cw, y1 - cw + 0.04, 0.38)),
                           ("CurbE", (x1 - cw, y0 + cw - 0.04, 0), (x1, y1 - cw + 0.04, 0.38))):
            a.rbox(nm, lo, hi, "concrete", bev=0.08, seg=2)
        rng = random.Random(9)
        flat_shape(a, "PatchA", blob(-24, 2, 15, 8.5, 40, rng, 0.12, 0.2), 0.29, 0.315, "pkg_rubber_bluegrey")
        flat_shape(a, "PatchB", blob(22, -4, 11, 6.5, 36, rng, 0.14, -0.35), 0.29, 0.315, "pkg_rubber_bluegrey")
        flat_shape(a, "PatchC", blob(4, 9, 4.5, 3.6, 24, rng, 0.08), 0.29, 0.316, "pkg_rubber_sand")
        flat_shape(a, "PatchD", blob(38, 8, 3.6, 3.0, 22, rng, 0.08), 0.29, 0.316, "pkg_rubber_sand")


# ------------------------------------------------------------------ service pad
def service_pad(lib, name="ParkServicePad"):
    W, D, H = 24.75, 24.0, 0.28
    with lib.asset(name, CAT, "Box",
                   notes="Concrete service pad 24.75 x 24 x 0.28 (16.5 x 16 ft), 3 x 3 panels with thin saw-cut "
                         "joints, water stains and an oil drip (flat, non-colliding). Pivot bottom centre, y = 0, top "
                         "0.28. Dumpster / maintenance pad.") as a:
        slab(a, W, D, H, 3, 3, joint=0.1, clean=False, bev=0.04)
        rng = random.Random(4)
        flat_shape(a, "StainA", blob(-5.5, 3.0, 4.2, 2.6, 28, rng, 0.2, 0.5), H - 0.01, H + 0.008, "pkg_conc_stain")
        flat_shape(a, "StainB", blob(6.0, -6.5, 2.8, 2.0, 24, rng, 0.25, -0.4), H - 0.01, H + 0.008, "pkg_conc_stain")
        flat_shape(a, "OilA", blob(2.0, 2.5, 1.1, 0.8, 18, rng, 0.25), H - 0.01, H + 0.01, "pkg_conc_oil")
        flat_shape(a, "OilB", blob(3.1, 1.7, 0.45, 0.35, 12, rng, 0.2), H - 0.01, H + 0.01, "pkg_conc_oil")


# ------------------------------------------------------------------ dog run
def dog_run(lib, name="ParkDogRunGravel"):
    W, D = 63.0, 33.0
    e = 0.1
    hx, hy = W / 2 - e + 0.03, D / 2 - e + 0.03
    gate = (-6.0, -hy + 3.0)

    def hfun(x, y):
        edge = min(hx - abs(x), hy - abs(y))
        if edge <= 1e-6:
            return 0.17
        z = (0.205 + 0.012 * math.sin(x * 0.37 + 1.1) * math.sin(y * 0.51)
             + 0.006 * math.sin(x * 1.3 + y * 0.9) * math.cos(y * 1.7 - x * 0.4))
        z -= 0.03 * math.exp(-((edge - 3.2) ** 2) / 3.0)                                       # run track
        z -= 0.025 * math.exp(-(((x - gate[0]) / 7) ** 2 + ((y - gate[1]) / 3.5) ** 2))         # gate scuff
        return min(z, 0.17 + edge * 0.08) if edge < 1.0 else z

    with lib.asset(name, CAT, "Box",
                   notes="Dog-run surface 63 x 33 (42 x 22 ft): tan decomposed granite (Ground material), rim 0.17, "
                         "gently uneven to ~0.22, with a darker worn, dished track round the inside of the fence line "
                         "and a scuffed patch by the gate side (-Y, left of centre); the worn overlays are 0.01 proud and "
                         "non-colliding. Black steel landscape edging 0.1 wide at 0.24 all round. Pivot bottom centre, "
                         "y = 0.") as a:
        nx, ny = 40, 20
        bm = bmesh.new()
        grid = []
        for i in range(nx + 1):
            row = []
            for j in range(ny + 1):
                x = -hx + 2 * hx * i / nx
                y = -hy + 2 * hy * j / ny
                row.append(bm.verts.new((x, y, hfun(x, y))))
            grid.append(row)
        for i in range(nx):
            for j in range(ny):
                bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
        ring = ([(i, 0) for i in range(nx + 1)] + [(nx, j) for j in range(1, ny + 1)]
                + [(i, ny) for i in range(nx - 1, -1, -1)] + [(0, j) for j in range(ny - 1, 0, -1)])
        top = [grid[i][j] for i, j in ring]
        bot = [bm.verts.new((v.co.x, v.co.y, 0.0)) for v in top]
        for k in range(len(top)):
            k2 = (k + 1) % len(top)
            bm.faces.new((top[k], top[k2], bot[k2], bot[k]))
        bm.faces.new(bot)
        a._finish("Gravel", bm, "pkg_dg_tan")
        # worn track: a closed loop ribbon 3.2 in from the edge, draped on the surface, varying width
        rng = random.Random(8)
        ix, iy, rr = hx - 3.2, hy - 3.2, 4.0
        loop = []
        for side in range(4):
            cx = (ix - rr) * (1 if side in (0, 1) else -1)
            cy = (iy - rr) * (1 if side in (1, 2) else -1)
            a0 = -math.pi / 2 + side * math.pi / 2
            for k in range(5):
                t = a0 + math.pi / 2 * k / 4
                loop.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
        dense = []
        for i in range(len(loop)):
            p, q = loop[i], loop[(i + 1) % len(loop)]
            n = max(1, round(math.dist(p, q) / 1.6))
            dense += [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n)]
        m = len(dense)
        ph = [rng.uniform(0, 6.28) for _ in range(3)]
        bm = bmesh.new()
        rings = []
        for i, p in enumerate(dense):
            q0, q1 = dense[i - 1], dense[(i + 1) % m]
            tx, ty = q1[0] - q0[0], q1[1] - q0[1]
            L = math.hypot(tx, ty)
            nx_, ny_ = -ty / L, tx / L
            f = math.tau * i / m
            hw = 1.25 + 0.4 * math.sin(3 * f + ph[0]) + 0.25 * math.sin(7 * f + ph[1])
            wob = 0.5 * math.sin(5 * f + ph[2])
            row = []
            for u, dz in ((-1.0, -0.004), (-0.55, 0.014), (0.0, 0.016), (0.55, 0.014), (1.0, -0.004)):
                x = p[0] + nx_ * (u * hw + wob)
                y = p[1] + ny_ * (u * hw + wob)
                row.append(bm.verts.new((x, y, hfun(x, y) + dz)))
            rings.append(row)
        for i in range(m):
            r0, r1 = rings[i], rings[(i + 1) % m]
            for k in range(4):
                bm.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))
        a._finish("WornTrack", bm, "pkg_dg_worn", collide=False)
        # scuffed patch by the gate: a draped blob
        bm = bmesh.new()
        outline = blob(gate[0], gate[1] + 0.6, 6.0, 2.6, 24, rng, 0.18)
        c = bm.verts.new((gate[0], gate[1] + 0.6, hfun(gate[0], gate[1] + 0.6) + 0.016))
        mid = [bm.verts.new(((gate[0] + px) / 2, (gate[1] + 0.6 + py) / 2,
                             hfun((gate[0] + px) / 2, (gate[1] + 0.6 + py) / 2) + 0.014)) for px, py in outline]
        rim = [bm.verts.new((px, py, hfun(px, py) - 0.004)) for px, py in outline]
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((c, mid[i], mid[j]))
            bm.faces.new((mid[i], rim[i], rim[j], mid[j]))
        a._finish("Scuff", bm, "pkg_dg_worn", collide=False)
        x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
        for nm, lo, hi in (("EdgeN", (x0, y1 - e, 0), (x1, y1, 0.24)), ("EdgeS", (x0, y0, 0), (x1, y0 + e, 0.24)),
                           ("EdgeW", (x0, y0 + e - 0.02, 0), (x0 + e, y1 - e + 0.02, 0.24)),
                           ("EdgeE", (x1 - e, y0 + e - 0.02, 0), (x1, y1 - e + 0.02, 0.24))):
            a.rbox(nm, lo, hi, "blk_metal", bev=0.03, seg=1)


# ------------------------------------------------------------------ pond
POND_ROWS = [(111.2, 24.2, 45.3), (112.8, 17.6, 48.5), (114.2, 15.2, 51.9), (115.8, 13.5, 58.4),
             (117.2, 12.0, 72.8), (118.8, 10.9, 76.4), (120.2, 9.9, 78.6), (121.8, 9.0, 79.8),
             (123.2, 8.3, 80.5), (124.8, 7.9, 80.9), (126.2, 7.7, 81.0), (127.8, 7.8, 80.9),
             (129.2, 8.4, 80.5), (130.8, 9.3, 79.7), (132.2, 10.6, 78.1), (133.8, 12.4, 75.5),
             (135.2, 15.3, 71.3)]
TILE_W, TILE_D = 135.0, 52.5
VAN_REAR, VAN_FRONT, VAN_NOSE = (61.5, 111.5), (55.5, 121.8), (53.9, 124.6)


def plan(px, pz):
    return (PLAN_X * (px - 45.0) * FT, (pz - 122.5) * FT)


def pond_outline(spacing=2.0):
    """Organic closed shoreline (studs, CCW) from the strip table: control polygon -> Chaikin -> resample."""
    right = [(x1, z) for z, _x0, x1 in POND_ROWS]
    left = [(x0, z) for z, x0, _x1 in POND_ROWS]
    right.insert(4, (65.5, 116.55))       # keep the little bay on the north shore of the east lobe
    ctrl = ([(27.0, 110.45), (34.75, 110.25), (42.5, 110.45)] + right +
            [(66.0, 136.0), (52.0, 136.45), (36.0, 136.4), (21.0, 136.0)] + left[::-1])
    pts = [plan(x, z) for x, z in ctrl]
    for _ in range(4):
        new = []
        for i in range(len(pts)):
            p, q = pts[i], pts[(i + 1) % len(pts)]
            new.append((0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]))
            new.append((0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1]))
        pts = new
    pts = ccw(pts)
    # resample evenly
    seg = [math.dist(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
    per = sum(seg)
    n = max(24, round(per / spacing))
    out, acc, i = [], 0.0, 0
    for k in range(n):
        s = per * k / n
        while acc + seg[i] < s:
            acc += seg[i]
            i += 1
        t = (s - acc) / seg[i]
        p, q = pts[i], pts[(i + 1) % len(pts)]
        out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out, per


def outward_normals(pts, smooth=2):
    n = len(pts)
    raw = []
    for i in range(n):
        p, q = pts[i - 1], pts[(i + 1) % n]
        tx, ty = q[0] - p[0], q[1] - p[1]
        L = math.hypot(tx, ty)
        raw.append((ty / L, -tx / L))
    out = []
    for i in range(n):
        sx = sum(raw[(i + k) % n][0] for k in range(-smooth, smooth + 1))
        sy = sum(raw[(i + k) % n][1] for k in range(-smooth, smooth + 1))
        L = math.hypot(sx, sy)
        out.append((sx / L, sy / L))
    return out


def hermite(p0, p1, m0, m1, t):
    t2, t3 = t * t, t * t * t
    return (2 * t3 - 3 * t2 + 1) * p0 + (t3 - 2 * t2 + t) * m0 + (-2 * t3 + 3 * t2) * p1 + (t3 - t2) * m1


BANK_OUT, BANK_IN = 1.5, 4.8      # lawn edge 1.5 outside the waterline, bottom reached 4.8 inside (x local k)
Z_LAWN, Z_WATER, Z_BOTTOM, Z_BASE = 0.1, -0.3, -1.6, -2.2


def bank_z(d, k, ko=1.0):
    """Height across the bank at signed distance d from the waterline (+ = landward), bank width scales k
    (underwater) and ko (above water)."""
    if d >= BANK_OUT * ko:
        return Z_LAWN
    s = 0.3   # slope at the waterline (17 deg)
    if d >= 0:
        L = BANK_OUT * ko
        t = (L - d) / L
        return hermite(Z_LAWN, Z_WATER, 0.0, -s * L, t)
    L = BANK_IN * k
    if d <= -L:
        return Z_BOTTOM
    t = -d / L
    return hermite(Z_WATER, Z_BOTTOM, -s * L, 0.0, t)


def bottom_extra(x, y):
    """Bottom relief: tiny undulation, plus the deep hole under the van's nose (to -2.0)."""
    z = 0.035 * math.sin(x * 0.21 + 0.7) * math.sin(y * 0.33 + 1.9) + 0.02 * math.sin(x * 0.55 - y * 0.4)
    nx, ny = plan(*VAN_NOSE)
    z -= 0.41 * math.exp(-((x - nx) ** 2 + (y - ny) ** 2) / (2 * 6.5 ** 2))
    return z


def seg_dist(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / (ax * ax + ay * ay)))
    return math.hypot(p[0] - a[0] - ax * t, p[1] - a[1] - ay * t)


def point_in(p, poly):
    x, y = p
    ins = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            ins = not ins
    return ins


def pond_stone(a, role, cx, cy, rx, ry, hz, rot, tilt, rng, swatch, ground):
    """Rounded field stone sunk into the bank: low-poly ellipsoid, lumpy, flat-ish top; its equator and underside
    are pushed under the local ground (ground(x, y) -> z) so nothing overhangs."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=7, v_segments=4, radius=1.0)
    ph = rng.uniform(0, 6.28)
    g0 = ground(cx, cy)
    top = g0 + hz * rng.uniform(0.45, 0.7)
    for v in bm.verts:
        x, y, z = v.co
        ang = math.atan2(y, x)
        k = 1 + 0.12 * math.sin(2 * ang + ph) + 0.06 * math.sin(3 * ang - ph) + rng.uniform(-0.07, 0.07)
        x, y = x * rx * k, y * ry * k
        wx = cx + x * math.cos(rot) - y * math.sin(rot)
        wy = cy + x * math.sin(rot) + y * math.cos(rot)
        g = ground(wx, wy)
        if z > 0.9:
            wz = top + rng.uniform(-0.03, 0.02) + tilt * x
        elif z > 0.3:
            wz = top - hz * rng.uniform(0.22, 0.32) + tilt * x
        elif z > -0.3:
            wz = min(g - 0.04, top - hz * 0.7)
        else:
            wz = min(g, top - hz) - hz * 0.6
        v.co = Vector((wx, wy, wz))
    return a._finish(role, bm, swatch, smooth=False)


def pond(lib, name="ParkPondNatural"):
    shore, per = pond_outline(2.0)
    n = len(shore)
    nrm = outward_normals(shore, 2)
    rng = random.Random(1234)
    # bank-width scale along the shore (organic): 0.9..1.15, gentle variation
    ph = [rng.uniform(0, 6.28) for _ in range(3)]
    kk = [1.02 + 0.08 * math.sin(math.tau * i / n * 3 + ph[0]) + 0.05 * math.sin(math.tau * i / n * 7 + ph[1])
          for i in range(n)]
    ko = [1.1 + 0.25 * math.sin(math.tau * i / n * 5 + ph[2]) + 0.12 * math.sin(math.tau * i / n * 11 + ph[0])
          for i in range(n)]
    offs = [1.5, 0.75, 0.0, -0.9, -2.0, -3.3, -4.8]    # d values (inward ones scaled by kk)
    rings = []
    for d in offs:
        ring = []
        for i, (p, q) in enumerate(zip(shore, nrm)):
            dd = d * (kk[i] if d < 0 else ko[i])
            x, y = p[0] + q[0] * dd, p[1] + q[1] * dd
            w = min(1.0, max(0.0, -dd / (BANK_IN * kk[i]))) ** 2
            z = bank_z(dd, kk[i], ko[i]) + w * bottom_extra(x, y)
            ring.append((x, y, z))
        rings.append(ring)
    inner = [(x, y) for x, y, _z in rings[-1]]
    # interior grid points (bottom)
    interior = []
    xs = [p[0] for p in inner]
    ys = [p[1] for p in inner]
    step = 3.0
    gx = math.floor(min(xs))
    while gx < max(xs):
        gy = math.floor(min(ys))
        while gy < max(ys):
            p = (gx + (0.7 if int(gy / step) % 2 else 0.0), gy)
            if point_in(p, inner) and min(seg_dist(p, inner[i], inner[(i + 1) % n]) for i in range(n)) > 1.6:
                interior.append((p[0], p[1], Z_BOTTOM + bottom_extra(*p)))
            gy += step
        gx += step
    # constrained Delaunay of the whole basin top
    verts = [Vector((x, y)) for r in rings for x, y, _z in r] + [Vector((x, y)) for x, y, _z in interior]
    zs = [z for r in rings for _x, _y, z in r] + [z for _x, _y, z in interior]
    edges = [(ri * n + i, ri * n + (i + 1) % n) for ri in range(len(rings)) for i in range(n)]
    vco, _e, faces, orig_v, _oe, _of = geometry.delaunay_2d_cdt(verts, edges, [], 0, 1e-5)
    outer = [(x, y) for x, y, _z in rings[0]]
    zmap = []
    for k, co in enumerate(vco):
        src = orig_v[k]
        zmap.append(zs[src[0]] if src else Z_BOTTOM)
    if any(not s for s in orig_v):
        print("WARNING pond CDT added", sum(1 for s in orig_v if not s), "verts")
    out_idx = {}
    for k, src in enumerate(orig_v):
        for s in src:
            out_idx[s] = k

    with lib.asset(name, CAT, "PreciseConvexDecomposition",
                   notes="Pond ground tile 135 x 52.5 (plan x 0..90 ft, z 105..140 ft): replaces the turf in the "
                         "park's SW corner. Lawn top 0.1 (turf, 0.2 thick slab like the turf tiles), natural basin "
                         "(Mud) dug in it: banks <= 25 deg, waterline at -0.3 (its outline = the plan's water "
                         "table, smoothed), bottom -1.6, deepest -2.0 under the van's nose near plan (54, 124.5) ft. "
                         "PIVOT: the installer puts it at the bounding-box bottom centre = the footprint centre at the "
                         "basin base, 2.2 BELOW lawn level 0. Place the pivot at (plan (45, 122.5) ft, y = -2.2), "
                         "rotation 0, so lawn top = 0.1 and the water at -0.3. Built for plan +x = world +X (Blender "
                         "-X, see kit_park.py). ParkPondNatural_Water: kept flat water slab, top -0.3, 0.05 thick, "
                         "transparency 0.35, reflectance 0.15, non-colliding (players wade). Waterline stones: "
                         "rounded, non-colliding (no phantom bumps while wading), left out where the van crossed "
                         "the north-east shore. Collision PreciseConvexDecomposition for the bowl. Nothing under the "
                         "tile may stay above -2.2 (cut any ground/baseplate there).") as a:
        # --- basin (closed solid)
        bm = bmesh.new()
        bv = [bm.verts.new((co.x, co.y, zmap[k])) for k, co in enumerate(vco)]
        for f in faces:
            cx = sum(vco[i].x for i in f) / len(f)
            cy = sum(vco[i].y for i in f) / len(f)
            if point_in((cx, cy), outer):
                bm.faces.new([bv[i] for i in f])
        top_ring = [bv[out_idx[i]] for i in range(n)]
        base = [bm.verts.new((v.co.x, v.co.y, Z_BASE)) for v in top_ring]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((top_ring[i], top_ring[j], base[j], base[i]))
        bm.faces.new(base)
        a._finish("Basin", bm, "pkg_pond_mud")
        # --- lawn slab with the pond hole
        bm = bmesh.new()
        hx, hy = TILE_W / 2, TILE_D / 2
        rect = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
        es = []
        for loop in (rect, outer):
            vs = [bm.verts.new((x, y, -0.1)) for x, y in loop]
            es += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
        bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=es)
        ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
        bmesh.ops.translate(bm, vec=(0, 0, 0.2), verts=[g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)])
        a._finish("Lawn", bm, "turf")
        # --- water slab
        wpts = [(p[0] + q[0] * 0.5, p[1] + q[1] * 0.5) for p, q in zip(shore, nrm)]
        bm = bmesh.new()
        add_prism(bm, wpts, Z_WATER - 0.05, Z_WATER)
        w = a._finish("Water", bm, "pkg_pond_water", keep=True, collide=False)
        del w
        # --- deeper water toward the middle: two darker sheets inset from the shore
        for di, (inset, z) in enumerate(((4.2, -0.37), (8.0, -0.42))):
            soft = outward_normals(shore, 7)
            dpts = [(p[0] - q[0] * inset * (1 + 0.18 * math.sin(i * 0.37 + di * 2)),
                     p[1] - q[1] * inset * (1 + 0.18 * math.sin(i * 0.37 + di * 2)))
                    for i, (p, q) in enumerate(zip(shore, soft))]
            bm = bmesh.new()
            add_prism(bm, dpts, z - 0.01, z)
            a._finish(f"Deep{di}", bm, "pkg_pond_deep", keep=True, collide=False)
        # --- waterline stones
        vr, vn = plan(*VAN_REAR), plan(*VAN_NOSE)
        cum = [0.0]
        for i in range(n):
            cum.append(cum[-1] + math.dist(shore[i], shore[(i + 1) % n]))

        def at(s):
            s %= cum[-1]
            i = max(0, min(n - 1, next(k for k in range(n) if cum[k + 1] >= s)))
            t = (s - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
            p, q = shore[i], shore[(i + 1) % n]
            m0, m1 = nrm[i], nrm[(i + 1) % n]
            return ((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t),
                    (m0[0] + (m1[0] - m0[0]) * t, m0[1] + (m1[1] - m0[1]) * t), i)

        s, k, r_prev = 0.0, 0, 0.9
        srng = random.Random(55)
        while s < cum[-1] - 1.5:
            r = srng.uniform(0.6, 1.2) if srng.random() < 0.85 else srng.uniform(1.4, 1.8)
            s += r_prev * 0.85 + r * 0.85 + (srng.uniform(1.2, 4.0) if srng.random() < 0.3 else srng.uniform(-0.1, 0.4))
            if s >= cum[-1] - 1.0:
                break
            (px, py), (qx, qy), si = at(s)
            d = srng.uniform(-0.2, 0.35)
            cx, cy = px + qx * d, py + qy * d
            if seg_dist((cx, cy), vr, vn) < 5.0:
                r_prev = r
                continue

            def ground(x, y, px=px, py=py, qx=qx, qy=qy, si=si):
                return bank_z((x - px) * qx + (y - py) * qy, kk[si], ko[si])

            hz = srng.uniform(0.45, 0.65) * (1.2 if r > 1.3 else 1.0)
            sw = "pkg_pond_stone_dk" if srng.random() < 0.55 else "pkg_pond_stone"
            ang = math.atan2(qy, qx) + math.pi / 2 + srng.uniform(-0.4, 0.4)
            pond_stone(a, f"Stone{k}", cx, cy, r, r * srng.uniform(0.6, 0.85), hz, ang, srng.uniform(-0.05, 0.05),
                       srng, sw, ground)
            k += 1
            if srng.random() < 0.15:     # a smaller stone a step up the bank
                d2 = d + r + srng.uniform(0.3, 0.7)
                r2 = srng.uniform(0.4, 0.65)
                pond_stone(a, f"Stone{k}", px + qx * d2, py + qy * d2, r2, r2 * 0.75, srng.uniform(0.3, 0.42), ang + 0.8,
                           0.0, srng, "pkg_pond_stone", ground)
                k += 1
            r_prev = r
        # --- pebbles on the bank and sedge tufts that break up the shoreline
        def open_shore(x, y):
            px, pz = x / (PLAN_X * FT) + 45.0, y / FT + 122.5
            return seg_dist((x, y), vr, vn) > 6.0 and not (30 < px < 54 and pz < 113.8)

        prng = random.Random(91)
        cards = Cards()
        s = 0.0
        while s < cum[-1]:
            (px, py), (qx, qy), si = at(s)

            def ground(x, y, px=px, py=py, qx=qx, qy=qy, si=si):
                return bank_z((x - px) * qx + (y - py) * qy, kk[si], ko[si])

            for _ in range(prng.randint(0, 3)):
                d = prng.uniform(0.1, 1.5)
                tx, ty = prng.uniform(-1.2, 1.2) * -qy, prng.uniform(-1.2, 1.2) * qx
                cx, cy = px + qx * d + tx, py + qy * d + ty
                r = prng.uniform(0.16, 0.38)
                if open_shore(cx, cy):
                    sw = prng.choice(("pkg_pond_stone", "pkg_pond_stone_dk", "pkg_pond_stone_warm"))
                    pond_stone(a, f"Stone{k}", cx, cy, r, r * 0.75, r * 0.8, prng.uniform(0, 3.1), 0.0, prng, sw, ground)
                    k += 1
            if prng.random() < 0.62:
                d = prng.uniform(-0.35, 1.1)
                cx, cy = px + qx * d, py + qy * d
                if open_shore(cx, cy):
                    big = prng.random() < 0.3
                    n_bl = prng.randint(22, 30) if big else prng.randint(10, 18)
                    sw0 = prng.choice(("pkg_pond_sedge", "pkg_pond_sedge", "pkg_pond_sedge_lt"))
                    for i in range(n_bl):
                        ang = i * 2.39996 + prng.uniform(-0.3, 0.3)
                        rr = (0.6 if big else 0.4) * math.sqrt((i + 0.5) / n_bl)
                        tilt = 0.1 + 0.55 * rr + prng.uniform(0, 0.2)
                        dv = Vector((math.cos(ang) * math.sin(tilt), math.sin(ang) * math.sin(tilt), math.cos(tilt)))
                        bx, by = cx + math.cos(ang) * rr, cy + math.sin(ang) * rr
                        sw = "pkg_pond_sedge_dry" if prng.random() < 0.1 else sw0
                        blade(cards, sw, Vector((bx, by, ground(bx, by) - 0.05)), dv,
                              prng.uniform(1.6, 2.6) if big else prng.uniform(0.8, 1.6), 0.15, 0.2 + tilt * 0.7, 3,
                              prng, twist=prng.uniform(-0.6, 0.6))
            s += prng.uniform(1.8, 4.2)
        cards.finish(a, prefix="Sedge")
        for ob in a.parts:
            if "_Stone" in ob.name:
                ob["collide"] = False
        print(f"POND shoreline {per:.1f} studs, {n} ring pts, {len(interior)} interior pts, {k} stones; "
              f"bottom at front wheels {Z_BOTTOM + bottom_extra(*plan(*VAN_FRONT)):.2f}, "
              f"at nose {Z_BOTTOM + bottom_extra(*plan(*VAN_NOSE)):.2f}; rear wheels ground "
              f"{'lawn' if min(seg_dist(plan(*VAN_REAR), shore[i], shore[(i + 1) % n]) for i in range(n)) > BANK_OUT * 1.5 else 'BANK'}")


if __name__ == "__main__":
    lib = Library("kit_park")
    turf_tile(lib, "ParkTurfTile30", 30.0, "turf")
    turf_tile(lib, "ParkTurfTile15", 15.0, "turf")
    turf_tile(lib, "ParkTurfTile7", 7.5, "turf")
    # B tiles kept for the placed maps, same green now (the A/B checker showed the tile grid; 2026-12-21)
    turf_tile(lib, "ParkTurfTile30B", 30.0, "turf")
    turf_tile(lib, "ParkTurfTile15B", 15.0, "turf")
    for wft in (10, 8, 6, 5):
        for lft in (2, 4, 8, 16):
            path_slab(lib, wft, lft)
    path_curve(lib)
    for lft in (2, 4, 8, 16):
        edge_straight(lib, lft)
    edge_curve(lib, "ParkEdgeCurveIn22p5", 19.5, 2, "inner")
    edge_curve(lib, "ParkEdgeCurveOut22p5", 34.5, 3, "outer")
    plaza(lib)
    paver_pad(lib, "ParkPaverPad14x5", 21.0, 7.5, 3)
    paver_pad(lib, "ParkPaverPad20x14", 30.0, 21.0, 5)
    play_rubber(lib)
    service_pad(lib)
    dog_run(lib)
    pond(lib)
    lib.finish()
