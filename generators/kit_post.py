"""Post office shell kit (category KitPost): a generic 1930s small-town brick post office and a plain modern one on
one grid. Walls, corner, openings and the units that fill them, interior walls (vestibule, counter + roll-down grille,
PO box cut-out, lookout gallery strip), terrazzo / lino floors, pressed-tin ceiling, crown, oak wainscot, foundation,
granite entrance steps, entrance pediment, hip roof with cupola and flat roof with parapet. No real postal names,
logos or eagles: plain limestone, red brick, oak, brass and aluminium.

Brief
- Seen from the street (brick, limestone trim, tall windows, entrance frontispiece, roof and cupola against the sky)
  and from inside the lobby at standing height (avatar ~5): oak woodwork, terrazzo, pressed-tin ceiling, grille.
- Storey: CIVIC 18 tall (not the house 15.2): tall arched lobby windows (sill 3.4, head 14.4) and a 12.4 entrance
  need it, and the library already has 18-tall interior walls (IntWall4L / 8L / 16L, IntWallDoorL) and 18-tall
  cinema brick, which this kit reuses / matches. Ceiling (pressed tin) at 17.0, wall top 18.0 = roof pivot.
- Grid (kit/KIT_SPEC.md): 2-stud plan grid, walls 4 / 8 / 16 long centre-line to centre-line, exterior 1.0 thick,
  interior 0.6, pivot = wall line at the base (bbox centred on the wall line), exterior / lobby side = -Y.
- Exterior wall section (y): limestone base course -0.62 (z 0..2.4, two ashlar courses, washed top), brick relief
  face -0.50 over a mortar plane -0.44, core, plaster +0.46..+0.50, dark oak baseboard to +0.62; limestone band
  -0.60 at the top (17.4..18). Brick = the cinema module (2.0 x 1.0, face 1.86 x 0.90, 0.06 relief), running bond
  anchored at each piece's -X end, 15 courses from 2.4 to 17.4. Openings are cut on course lines (z 2.4 + k), so no
  brick is ever cut in height; bricks are cut clean at the opening sides and the unit's trim laps over the cut.
- Openings (centred on the piece): window 6 x 11 (sill 3.4, head 14.4) in PostExtWallWin8: one hole for both
  PostWindowTall6 and PostWindowArched6 (springline 11.4, radius 3; the unit fills the arch spandrels).
  Entrance 8 x 12.4 in PostExtWallEntry16 (PostDoorEntry). Storefront 12 x 10.4 in PostExtWallStorefront16
  (PostDoorStorefront). Interior (0.6): vestibule 8 x 10, counter 12 x 10, PO boxes 12 x 8.2, lookout strip
  12 x 1.2 at sill 12, workroom door = IntWallDoorL's 4.5 x 9.
- Silhouettes: arched window = tall white sash under a limestone arch with a keystone; entrance = oak and glass
  double doors with transom framed by limestone pilasters, frieze and cornice, pediment above; hip roof = dark slate
  hip with a white modillion cornice and an octagonal louvred cupola with a green dome and weathervane.
- Budgets: wall pieces <= 2,500 tris, units <= 4,000, floor tiles <= 600, tin ceiling <= 2,000, roofs <= 8,000 (hero).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Asset, Library, R, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "pk_core": ("8C8782", 0.9, 0.0, "SmoothPlastic", 0),       # hidden wall structure / cut faces
    "pk_lino_dk": ("A39C8A", 0.5, 0.0, "SmoothPlastic", 0),    # alternate workroom tile
    "pk_copper": ("6F9C8B", 0.55, 0.2, "SmoothPlastic", 0),    # verdigris cupola dome
})

CAT = "KitPost"
PCD = "PreciseConvexDecomposition"


# ------------------------------------------------------------------ fuse kept roles (as kit_cinema.py)
def fuse_kept(asset):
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


# ------------------------------------------------------------------ geometry helpers
def ext(a, role, prof, t0, t1, swatch, axis="x", keep=False, collide=True):
    """Extrude a closed 2D profile from t0 to t1 along axis ((y, z) for x, (x, z) for y). Flat ends (tileable)."""
    def P(t, u, v):
        return {"x": (t, u, v), "y": (u, t, v), "z": (u, v, t)}[axis]
    bm = bmesh.new()
    A = [bm.verts.new(P(t0, u, v)) for u, v in prof]
    B = [bm.verts.new(P(t1, u, v)) for u, v in prof]
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bm.faces.new(A)
    bm.faces.new(list(reversed(B)))
    return a._finish(role, bm, swatch, keep=keep, collide=collide)


def box(a, role, lo, hi, swatch, keep=False, collide=True):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    return ext(a, role, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, swatch, keep=keep, collide=collide)


def rb(a, role, lo, hi, swatch, bev=0.03, keep=False, rot=(0, 0, 0)):
    return a.rbox(role, lo, hi, swatch, bev=bev, seg=1, keep=keep, rot=rot)


def oface(bm, vs, out):
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.dot(Vector(out)) < 0:
        f.normal_flip()
    return f


def hull_bm(bm, pts):
    vs = [bm.verts.new(p) for p in pts]
    res = bmesh.ops.convex_hull(bm, input=vs, use_existing_faces=False)
    junk = list({v for v in res["geom_interior"] + res["geom_unused"] if isinstance(v, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(bm, geom=junk, context="VERTS")


def hull(a, role, pts, swatch, keep=False):
    bm = bmesh.new()
    hull_bm(bm, pts)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.01, verts=bm.verts[:], edges=bm.edges[:])
    return a._finish(role, bm, swatch, keep=keep, sharp=12)


def hulls(a, role, pt_lists, swatch, keep=False):
    """Many convex hulls in one mesh (shingle courses, modillions, links)."""
    bm = bmesh.new()
    for pts in pt_lists:
        hull_bm(bm, pts)
    return a._finish(role, bm, swatch, sharp=12, keep=keep)


def box_pts(lo, hi):
    return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


def poly_prism(a, role, pts, y0, y1, sw, bev=0.0, keep=False):
    """Polygon in the XZ plane (may be concave), extruded from y0 to y1."""
    bm = bmesh.new()
    f = [bm.verts.new((x, y0, z)) for x, z in pts]
    b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(f)
    bm.faces.new(b[::-1])
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((f[i], f[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev > 0:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    return a._finish(role, bm, sw, keep=keep)


def arc(cx, cz, r, t0, t1, n):
    return [(cx + r * math.cos(t0 + (t1 - t0) * i / n), cz + r * math.sin(t0 + (t1 - t0) * i / n))
            for i in range(n + 1)]


def ring(a, role, cx, cz, r0, r1, y0, y1, sw, n=16, bev=0.0, keep=False, t0=0.0, t1=math.pi):
    pts = arc(cx, cz, r1, t0, t1, n) + arc(cx, cz, r0, t1, t0, n)
    return poly_prism(a, role, pts, y0, y1, sw, bev=bev, keep=keep)


def rects_minus(x0, x1, z0, z1, holes):
    """Rectangle [x0,x1] x [z0,z1] minus holes (hx0, hx1, hz0, hz1) -> rectangles (as kit_walls.py)."""
    xs = sorted({x0, x1} | {min(max(h[i], x0), x1) for h in holes for i in (0, 1)})
    cols = []
    for a_, b_ in zip(xs, xs[1:]):
        if b_ - a_ < 1e-6:
            continue
        m = (a_ + b_) / 2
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
        if cols and cols[-1][2] == iv and abs(cols[-1][1] - a_) < 1e-6:
            cols[-1][1] = b_
        else:
            cols.append([a_, b_, iv])
    return [(a_, b_, za, zb) for a_, b_, iv in cols for za, zb in iv]


def x_free(x0, x1, holes, z0, z1):
    """x intervals of [x0, x1] not covered by any hole that overlaps z0..z1."""
    return [(xa, xb) for xa, xb, _za, _zb in rects_minus(x0, x1, z0, z1, holes) if abs(_za - z0) < 1e-6
            and abs(_zb - z1) < 1e-6]


def h01(i, j, k=0):
    v = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791)
    return (v % 1000) / 1000.0


def slab_hole(a, role, outer, hole, y0, y1, sw, bev=0.025, keep=False):
    """Slab (x0, x1, z0, z1) with a rectangular through-hole, chamfered, one mesh (as kit_cinema.py)."""
    bm = bmesh.new()
    x0, x1, z0, z1 = outer
    hx0, hx1, hz0, hz1 = hole
    O = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    I_ = [(hx0, hz0), (hx1, hz0), (hx1, hz1), (hx0, hz1)]
    Fo = [bm.verts.new((x, y0, z)) for x, z in O]
    Bo = [bm.verts.new((x, y1, z)) for x, z in O]
    Fi = [bm.verts.new((x, y0, z)) for x, z in I_]
    Bi = [bm.verts.new((x, y1, z)) for x, z in I_]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((Fo[i], Fo[j], Fi[j], Fi[i]))
        bm.faces.new((Bo[i], Bi[i], Bi[j], Bo[j]))
        bm.faces.new((Fo[i], Bo[i], Bo[j], Fo[j]))
        bm.faces.new((Fi[i], Fi[j], Bi[j], Bi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
    bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                    affect="EDGES", clamp_overlap=True)
    return a._finish(role, bm, sw, keep=keep)


def bar_xz(a, role, p0, p1, w, y0, y1, sw, keep=False, bev=0.012):
    """Straight bar in the XZ plane from p0 to p1 (x, z), width w, depth y0..y1 (muntins, radial bars)."""
    (x0, z0), (x1, z1) = p0, p1
    L = math.hypot(x1 - x0, z1 - z0)
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    th = math.atan2(z1 - z0, x1 - x0)
    return a.rbox(role, (cx - L / 2, y0, cz - w / 2), (cx + L / 2, y1, cz + w / 2), sw, bev=bev, seg=1, keep=keep,
                  rot=(0, -th, 0))


# ------------------------------------------------------------------ storey, brick
H = 18.0                     # civic storey: wall base to wall top (roof pivot)
BASE = 2.4                   # limestone base course top
BAND = 17.4                  # limestone top band bottom
NC = 15                      # brick courses 2.4 .. 17.4
CEIL = 17.0                  # ceiling (pressed tin) height above the wall base
BX, BZ, JX, JZ = 2.0, 1.0, 0.14, 0.10
Y_FACE, Y_MORT, INS = -0.50, -0.44, 0.03
CORE_Y = (-0.40, 0.46)
LITE_Z = 13.4                # courses from here up: lean bricks (face + bottom chamfer only)
LAP_I = 0.45                 # interior casing lap: baseboards stop this far from a door-like opening


def course_cells(c, x0, x1):
    off = (c % 2) * 1.0
    js = [x0 + off + BX * k for k in range(int((x1 - x0) / BX) + 2)]
    js = [j for j in js if x0 - 1e-6 <= j <= x1 + 1e-6]
    cuts = sorted(set([round(x0, 6), round(x1, 6)] + [round(j, 6) for j in js]))
    jset = set(round(j, 6) for j in js)
    return [(xa, xb, xa in jset, xb in jset) for xa, xb in zip(cuts, cuts[1:]) if xb - xa > 1e-6]


def relief_brick(bm, xa, xb, za, zb, open_l, open_r, lite=False, M=None, yf=Y_FACE):
    """Brick relief from the mortar plane out to yf (-Y), chamfered by a slanted inset. M maps local -> world."""
    M = M or (lambda p: Vector(p))
    yb = Y_MORT
    il = 0 if open_l else INS
    ir = 0 if open_r else INS
    c = M(((xa + xb) / 2, (yb + yf) / 2, (za + zb) / 2))
    b = [bm.verts.new(M(p)) for p in ((xa, yb, za), (xb, yb, za), (xb, yb, zb), (xa, yb, zb))]
    f = [bm.verts.new(M(p)) for p in ((xa + il, yf, za + INS), (xb - ir, yf, za + INS), (xb - ir, yf, zb - INS),
                                      (xa + il, yf, zb - INS))]

    def add(vs):
        fc = sum((v.co for v in vs), Vector()) / len(vs)
        oface(bm, vs, fc - c)
    add(f)
    add([b[0], b[1], f[1], f[0]])
    if lite:
        return
    add([b[3], b[2], f[2], f[3]])
    if not open_l:
        add([b[0], b[3], f[3], f[0]])
    if not open_r:
        add([b[1], b[2], f[2], f[1]])


def brick_courses(bm, x0, x1, z_base, n, holes=(), M=None, lite_from=LITE_Z):
    for c in range(n):
        z0 = z_base + c * BZ
        za, zb = z0 + JZ / 2, z0 + BZ - JZ / 2
        hs = [h for h in holes if za < h[3] and zb > h[2]]
        lite = z0 >= lite_from - 1e-6
        for xa, xb, jl, jr in course_cells(c, x0, x1):
            open_l = abs(xa - x0) < 1e-6 and not jl
            open_r = abs(xb - x1) < 1e-6 and not jr
            ba = xa if open_l else xa + JX / 2
            bb = xb if open_r else xb - JX / 2
            yf = Y_FACE + (0.015 if h01(c, int(round(xa * 2))) < 0.11 else 0.0)
            segs = [(ba, bb, open_l, open_r)]
            for hx0, hx1, _, _ in hs:
                ns = []
                for sa, sb, ol, orr in segs:
                    if sb <= hx0 or sa >= hx1:
                        ns.append((sa, sb, ol, orr))
                        continue
                    if sa < hx0:
                        ns.append((sa, hx0, ol, True))
                    if sb > hx1:
                        ns.append((hx1, sb, True, orr))
                segs = ns
            for sa, sb, ol, orr in segs:
                if sb - sa > 0.05:
                    relief_brick(bm, sa, sb, za, zb, ol, orr, lite=lite, M=M, yf=yf)


BASE_LO = [(-0.40, 0.0), (-0.62, 0.0), (-0.62, 1.15), (-0.59, 1.185), (-0.40, 1.185)]
BASE_HI = [(-0.40, 1.215), (-0.59, 1.215), (-0.62, 1.245), (-0.62, 2.2), (-0.50, 2.4), (-0.40, 2.4)]
BAND_P = [(-0.40, BAND), (-0.56, BAND), (-0.60, BAND + 0.04), (-0.60, H - 0.04), (-0.57, H), (-0.40, H)]
BASEBOARD = [(0.46, 0.0), (0.62, 0.0), (0.62, 0.62), (0.58, 0.72), (0.53, 0.8), (0.46, 0.8)]


def base_course(a, x0, x1, holes):
    """Limestone ashlar base: two courses (joints every 4, upper course offset 2), recessed 0.06 joints."""
    free = x_free(x0, x1, holes, 0.0, BASE)
    for fa, fb in free:
        box(a, "BaseBack", (fa, -0.58, 0.0), (fb, -0.40, BASE - 0.05), "mortar")
    for prof, off in ((BASE_LO, 0.0), (BASE_HI, 2.0)):
        js = sorted({x0, x1} | {x0 + off + 4 * k for k in range(int((x1 - x0) / 4) + 1) if x0 < x0 + off + 4 * k < x1})
        for ja, jb in zip(js, js[1:]):
            for fa, fb in free:
                sa, sb = max(ja, fa), min(jb, fb)
                if sb - sa < 0.05:
                    continue
                ga = 0.03 if abs(sa - ja) < 1e-6 and abs(ja - x0) > 1e-6 else 0.0
                gb = 0.03 if abs(sb - jb) < 1e-6 and abs(jb - x1) > 1e-6 else 0.0
                ext(a, "CleanBase", prof, sa + ga, sb - gb, "limestone")


def ext_wall(a, L, holes=()):
    """Exterior brick wall L long, H tall; holes (x0, x1, z0, z1) on course lines (z0 -0.01 for doors)."""
    x0, x1 = -L / 2, L / 2
    for xa, xb, za, zb in rects_minus(x0, x1, 0, H, holes):
        box(a, "Core", (xa, CORE_Y[0], za), (xb, CORE_Y[1], zb), "pk_core")
        box(a, "Plaster", (xa, CORE_Y[1], za), (xb, 0.5, zb), "plaster")
    for xa, xb, za, zb in rects_minus(x0, x1, BASE - 0.02, BAND + 0.02, holes):
        box(a, "CleanMortar", (xa, Y_MORT, za), (xb, -0.40, zb), "mortar")
    base_course(a, x0, x1, holes)
    for fa, fb in x_free(x0, x1, holes, BAND, H):
        ext(a, "CleanBand", BAND_P, fa, fb, "limestone")
    bm = bmesh.new()
    brick_courses(bm, x0, x1, BASE, NC, holes)
    a._finish("CleanBrick", bm, "brick", recalc=False)
    bh = [(hx0 - LAP_I, hx1 + LAP_I, hz0, hz1) for hx0, hx1, hz0, hz1 in holes if hz0 < 0.8]
    for fa, fb in x_free(x0, x1, bh, 0.0, 0.8):
        ext(a, "Baseboard", BASEBOARD, fa, fb, "wood_dk")


def mitre_arm(prof, x_far):
    """Front arm of a corner wrap: (y, z) profile along -X from the corner (mitre x = -y) to x_far."""
    return [(x_far, y, z) for y, z in prof] + [(-y, y, z) for y, z in prof]


def reflect(pts):
    return [(-y, -x, z) for x, y, z in pts]


def ext_corner(a):
    """Outside corner pier: mortar column on the corner point, limestone quoins (long / short alternating) on the
    -Y and +X faces, base course and top band wrapped round with mitres."""
    box(a, "Column", (-0.48, -0.48, 0), (0.48, 0.48, H), "mortar")
    for prof in ([(-0.30, 0.0), (-0.62, 0.0), (-0.62, 2.2), (-0.50, 2.4), (-0.30, 2.4)],
                 [(-0.30, BAND), (-0.56, BAND), (-0.60, BAND + 0.04), (-0.60, H - 0.04), (-0.57, H), (-0.30, H)]):
        arm = mitre_arm(prof, -1.42)
        hull(a, "CleanBase", arm, "limestone")
        hull(a, "CleanBase", reflect(arm), "limestone")
    for c in range(NC):
        za, zb = BASE + c + JZ / 2, BASE + c + BZ - JZ / 2
        lx, ly = (1.4, 0.4) if c % 2 == 0 else (0.4, 1.4)
        rb(a, "CleanQuoin", (-lx, -0.6, za), (0.6, -0.3, zb), "limestone", bev=0.03)
        rb(a, "CleanQuoin", (0.3, -0.6, za), (0.6, ly, zb), "limestone", bev=0.03)


def int_wall(a, L, holes=(), h=H, lap=LAP_I):
    """Interior wall 0.6: plaster both faces as separate kept meshes (_PlasterFront -Y / _PlasterBack +Y),
    dark oak baseboards both faces stopping `lap` from door-like openings."""
    x0, x1 = -L / 2, L / 2
    for xa, xb, za, zb in rects_minus(x0, x1, 0, h, holes):
        box(a, "Core", (xa, -0.27, za), (xb, 0.27, zb), "pk_core")
        box(a, "PlasterFront", (xa, -0.3, za), (xb, -0.26, zb), "plaster", keep=True)
        box(a, "PlasterBack", (xa, 0.26, za), (xb, 0.3, zb), "plaster", keep=True)
    bh = [(hx0 - lap, hx1 + lap, hz0, hz1) for hx0, hx1, hz0, hz1 in holes if hz0 < 0.8]
    prof = [(y - 0.2, z) for y, z in BASEBOARD]
    for fa, fb in x_free(x0, x1, bh, 0.0, 0.8):
        ext(a, "Baseboard", prof, fa, fb, "wood_dk")
        ext(a, "Baseboard", [(-y, z) for y, z in reversed(prof)], fa, fb, "wood_dk")


# ------------------------------------------------------------------ opening units: shared pieces
OFFSETS = {}  # unit name -> (Roblox local offset x, y, z, sill)


def opening_note(a, sill):
    """Opening pivot (bottom centre of the opening on the wall line) relative to the asset pivot (bbox bottom
    centre). Units are built in opening space, so the opening is at the origin."""
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    d = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
    rx, ry, rz = -d.x + 0.0, d.z, d.y
    OFFSETS[a.name] = (rx, ry, rz, sill)
    return (f"Opening pivot (bottom centre of the opening, on the wall line) = asset pivot + Blender "
            f"({d.x:+.2f}, {d.y:+.2f}, {d.z:+.2f}) = Roblox model-local ({rx:+.2f}, {ry:+.2f}, {rz:+.2f}); "
            f"Lib.fill(wall, \"{a.name}\") does this (sill {sill:g}).")


def sash(a, x0, x1, z0, z1, y0, y1, st, top, bot, cols, rows, glass_role, sw="trim", role="Frame"):
    """Sash ring + one pane + muntin grid (cols x rows lights)."""
    hx0, hx1, hz0, hz1 = x0 + st, x1 - st, z0 + bot, z1 - top
    slab_hole(a, role, (x0, x1, z0, z1), (hx0, hx1, hz0, hz1), y0, y1, sw, bev=0.02, keep=True)
    ym = (y0 + y1) / 2
    rb(a, glass_role, (hx0 - 0.02, ym - 0.015, hz0 - 0.02), (hx1 + 0.02, ym + 0.015, hz1 + 0.02), "glass", bev=0.005,
       keep=True)
    for i in range(1, cols):
        x = hx0 + (hx1 - hx0) * i / cols
        rb(a, role, (x - 0.035, y0 + 0.02, hz0 - 0.01), (x + 0.035, y1 - 0.02, hz1 + 0.01), sw, bev=0.01, keep=True)
    for j in range(1, rows):
        z = hz0 + (hz1 - hz0) * j / rows
        rb(a, role, (hx0 - 0.01, y0 + 0.02, z - 0.035), (hx1 + 0.01, y1 - 0.02, z + 0.035), sw, bev=0.01, keep=True)


def window_lower(a, sz):
    """Frame jambs to sz, sub-sill, two double-hung 6-over-6 sashes (0 .. sz), sash lock; stone sill outside, oak
    stool and apron inside."""
    for s in (-1, 1):
        xa, xb = sorted((s * 3.0, s * 2.82))
        rb(a, "Frame", (xa, -0.5, 0), (xb, 0.5, sz), "trim", bev=0.02, keep=True)
    rb(a, "Frame", (-2.84, -0.5, 0), (2.84, 0.5, 0.15), "trim", bev=0.02, keep=True)
    zm = (0.15 + sz) / 2
    sash(a, -2.82, 2.82, zm - 0.08, sz, -0.22, -0.06, 0.22, 0.22, 0.14, 3, 2, "CleanGlassUpper")
    sash(a, -2.82, 2.82, 0.15, zm + 0.08, -0.03, 0.13, 0.22, 0.14, 0.36, 3, 2, "CleanGlassLower")
    rb(a, "Lock", (-0.16, -0.12, zm + 0.08), (0.16, 0.12, zm + 0.14), "brass", bev=0.015)
    for xl in (-2.0, 2.0):
        rb(a, "Lift", (xl - 0.13, 0.12, 0.3), (xl + 0.13, 0.2, 0.38), "brass", bev=0.015)
    # stone sill (projecting, washed top, horns past the opening)
    ext(a, "Sill", [(-0.2, -0.55), (-0.84, -0.55), (-0.88, -0.5), (-0.88, -0.1), (-0.84, -0.05), (-0.5, 0.06),
                    (-0.2, 0.06)], -3.7, 3.7, "limestone")
    # oak stool and apron inside
    rb(a, "Stool", (-3.65, 0.14, 0.0), (3.65, 0.84, 0.17), "oak", bev=0.04)
    rb(a, "Apron", (-3.35, 0.48, -0.62), (3.35, 0.6, 0.01), "oak", bev=0.02)


def ext_brickmould(a, z1):
    for s in (-1, 1):
        xa, xb = sorted((s * 2.98, s * 3.24))
        rb(a, "Brickmould", (xa, -0.62, 0.05), (xb, -0.47, z1), "trim", bev=0.02)


# ------------------------------------------------------------------ units: windows
def window_tall(a):
    """6 x 11: 6-over-6 double hung (0 .. 8) + 3-light transom (8.3 .. 10.82); flat limestone lintel + keystone."""
    window_lower(a, 8.0)
    for s in (-1, 1):
        xa, xb = sorted((s * 3.0, s * 2.82))
        rb(a, "Frame", (xa, -0.5, 8.0), (xb, 0.5, 11.0), "trim", bev=0.02, keep=True)
    rb(a, "Frame", (-2.84, -0.5, 10.82), (2.84, 0.5, 11.0), "trim", bev=0.02, keep=True)
    rb(a, "Frame", (-2.84, -0.36, 7.98), (2.84, 0.3, 8.3), "trim", bev=0.02, keep=True)
    sash(a, -2.82, 2.82, 8.28, 10.84, -0.2, -0.04, 0.2, 0.2, 0.2, 3, 1, "CleanGlassTransom")
    ext_brickmould(a, 11.0)
    # flat arch lintel (slightly splayed ends) and keystone
    hull(a, "Lintel", [(x, y, z) for y in (-0.66, -0.46) for x, z in ((-3.75, 11.0), (3.75, 11.0), (-4.05, 12.0),
                                                                       (4.05, 12.0))], "limestone")
    hull(a, "Lintel", [(x, y, z) for y in (-0.74, -0.45) for x, z in ((-0.36, 10.85), (0.36, 10.85), (-0.48, 12.15),
                                                                       (0.48, 12.15))], "limestone")
    # oak casing inside
    for s in (-1, 1):
        xa, xb = sorted((s * 2.98, s * 3.5))
        rb(a, "Casing", (xa, 0.48, 0.15), (xb, 0.6, 11.02), "oak", bev=0.02)
    rb(a, "Casing", (-3.6, 0.48, 11.0), (3.6, 0.62, 11.55), "oak", bev=0.02)
    rb(a, "Casing", (-3.68, 0.48, 11.5), (3.68, 0.68, 11.64), "oak", bev=0.025)


def window_arched(a):
    """6 x 11 with a round head: double hung to the springline (8), fanlight with radial muntins, limestone arch
    surround with keystone and imposts; the unit fills the arch spandrels of the rectangular hole."""
    SP, Rr = 8.0, 3.0
    window_lower(a, SP - 0.15)
    for s in (-1, 1):   # jamb liners up to the arch liner (closes the springline)
        xa, xb = sorted((s * 3.0, s * 2.82))
        rb(a, "Frame", (xa, -0.5, SP - 0.2), (xb, 0.5, SP + 0.05), "trim", bev=0.0, keep=True)
    rb(a, "Frame", (-2.84, -0.36, SP - 0.17), (2.84, 0.3, SP + 0.1), "trim", bev=0.02, keep=True)
    ring(a, "Frame", 0, SP, 2.82, Rr, -0.5, 0.5, "trim", n=18, keep=True)
    # fanlight: sash ring, glass, inner ring and radial muntins
    ring(a, "Frame", 0, SP, 2.6, 2.84, -0.2, -0.04, "trim", n=18, keep=True)
    poly_prism(a, "CleanGlassArch", arc(0, SP + 0.08, 2.64, 0, math.pi, 18), -0.135, -0.105, "glass", keep=True)
    ring(a, "Frame", 0, SP + 0.08, 0.9, 0.98, -0.18, -0.06, "trim", n=10, keep=True)
    for k in range(1, 5):
        t = math.pi * k / 5
        bar_xz(a, "Frame", (0.95 * math.cos(t), SP + 0.08 + 0.95 * math.sin(t)),
               (2.62 * math.cos(t), SP + 0.08 + 2.62 * math.sin(t)), 0.07, -0.18, -0.06, "trim", keep=True)
    # spandrel infill (rect hole corners outside the arch): limestone outside, plaster inside
    n = 9
    for s in (-1, 1):
        pts = [(s * 3.0, SP), (s * 3.0, 11.0), (0.0, 11.0)] + [
            (s * Rr * math.cos(t), SP + Rr * math.sin(t)) for t in
            [math.pi / 2 - (math.pi / 2) * i / n for i in range(1, n)]]
        if s < 0:
            pts = pts[::-1]
        poly_prism(a, "Spandrel", pts, -0.5, 0.46, "limestone")
        poly_prism(a, "SpandrelPlaster", pts, 0.46, 0.5, "plaster")
    # limestone surround: jamb strips, imposts, archivolt, keystone, head band
    for s in (-1, 1):
        xa, xb = sorted((s * 2.99, s * 3.66))
        rb(a, "Surround", (xa, -0.64, 0.05), (xb, -0.47, 11.0), "limestone", bev=0.02)
        xa, xb = sorted((s * 2.96, s * 3.82))
        rb(a, "Surround", (xa, -0.72, SP - 0.45), (xb, -0.46, SP + 0.05), "limestone", bev=0.03)
    ring(a, "Surround", 0, SP, 3.0, 3.66, -0.68, -0.46, "limestone", n=18, bev=0.02)
    hull(a, "Surround", [(x, y, z) for y in (-0.78, -0.45) for x, z in ((-0.33, SP + 2.92), (0.33, SP + 2.92),
                                                                        (-0.46, SP + 4.0), (0.46, SP + 4.0))],
         "limestone")
    rb(a, "Surround", (-3.66, -0.62, 11.0), (3.66, -0.46, 11.65), "limestone", bev=0.02)
    # oak casing inside, arched
    for s in (-1, 1):
        xa, xb = sorted((s * 2.98, s * 3.5))
        rb(a, "Casing", (xa, 0.48, 0.15), (xb, 0.6, SP), "oak", bev=0.02)
    ring(a, "Casing", 0, SP, 2.98, 3.5, 0.48, 0.6, "oak", n=18, bev=0.015)


# ------------------------------------------------------------------ units: doors
def hinge_col(a, x, y, zs, sw, r=0.06):
    for z in zs:
        a.tube("Hinge", (x, y, z), (x, y, z + 0.55), r, r, sw, seg=8)


def leaf_notes(name, leaves, cy):
    return "; ".join(f"{s or 'Leaf'}: parts {name}_Leaf{s}*{' + ' + name + '_CleanGlass' + s if g else ''}, hinge "
                     f"axis at Roblox local X {-hx:+.2f}, Z {hy - cy:+.2f}"
                     for s, hx, hy, g in leaves)


def entry_leaf(a, S, xa, xb, hinge_left, z0, z1, ya, yb):
    """Oak stile-and-rail leaf, big glass with one bar, raised bottom panels, brass kick plates both faces,
    push bar inside (+Y), vertical pull outside (-Y)."""
    lf, br, gl = f"Leaf{S}", f"Leaf{S}Brass", f"CleanGlass{S}"
    hole = (xa + 0.45, xb - 0.45, z0 + 2.3, z1 - 0.45)
    slab_hole(a, lf, (xa, xb, z0, z1), hole, ya, yb, "oak", bev=0.035, keep=True)
    hx0, hx1, hz0, hz1 = hole
    ym = (ya + yb) / 2
    rb(a, gl, (hx0 - 0.02, ym - 0.02, hz0 - 0.02), (hx1 + 0.02, ym + 0.02, hz1 + 0.02), "glass", bev=0.005, keep=True)
    zb = hz0 + (hz1 - hz0) * 0.62
    rb(a, lf, (hx0 - 0.01, ya + 0.03, zb - 0.06), (hx1 + 0.01, yb - 0.03, zb + 0.06), "oak", bev=0.015, keep=True)
    for s, yface in ((-1, ya), (1, yb)):
        # glazing beads
        y2, y3 = sorted((yface, yface + s * 0.05))
        slab_hole(a, lf, (hx0 - 0.08, hx1 + 0.08, hz0 - 0.08, hz1 + 0.08), (hx0, hx1, hz0, hz1), y2, y3, "oak",
                  bev=0.015, keep=True)
        # raised panel in the bottom rail
        y4, y5 = sorted((yface - s * 0.02, yface + s * 0.07))
        rb(a, lf, (xa + 0.5, y4, z0 + 1.05), (xb - 0.5, y5, z0 + 2.05), "oak", bev=0.05, keep=True)
        # kick plate
        y6, y7 = sorted((yface - s * 0.005, yface + s * 0.025))
        rb(a, br, (xa + 0.06, y6, z0 + 0.05), (xb - 0.06, y7, z0 + 0.85), "brass", bev=0.008, keep=True)
    xl = xb - 0.35 if hinge_left else xa + 0.35
    # push bar inside, pull outside
    a.tube(br, (xa + 0.12, yb + 0.22, 4.0), (xb - 0.12, yb + 0.22, 4.0), 0.05, 0.05, "brass", seg=10, cap_round=0.8,
           keep=True)
    for x in (xa + 0.22, xb - 0.22):
        a.tube(br, (x, yb - 0.02, 4.0), (x, yb + 0.22, 4.0), 0.035, 0.035, "brass", seg=8, keep=True)
    a.tube(br, (xl, ya - 0.22, 3.2), (xl, ya - 0.22, 5.2), 0.05, 0.05, "brass", seg=10, cap_round=0.8, keep=True)
    for z in (3.45, 4.95):
        a.tube(br, (xl, ya + 0.02, z), (xl, ya - 0.22, z), 0.035, 0.035, "brass", seg=8, keep=True)


def door_entry(a):
    """Entrance 8 x 12.4 in a 1.0 brick wall: oak frame, two oak-and-glass leaves (outswing to -Y), 3-light transom,
    granite threshold, limestone pilasters on plinth blocks, frieze, cornice; oak casing inside."""
    for s in (-1, 1):
        xa, xb = sorted((s * 4.0, s * 3.75))
        rb(a, "Frame", (xa, -0.5, 0), (xb, 0.5, 12.4), "oak", bev=0.02, keep=True)
        xa, xb = sorted((s * 3.75, s * 3.68))
        rb(a, "Frame", (xa, -0.22, 0.2), (xb, -0.12, 9.3), "oak", bev=0.01, keep=True)
    rb(a, "Frame", (-3.77, -0.5, 12.15), (3.77, 0.5, 12.4), "oak", bev=0.02, keep=True)
    rb(a, "Frame", (-3.77, -0.44, 9.3), (3.77, 0.44, 9.88), "oak", bev=0.03, keep=True)
    rb(a, "Frame", (-3.7, -0.22, 9.22), (3.7, -0.12, 9.32), "oak", bev=0.01, keep=True)
    # transom: glass, two muntins, stops both sides of the glass
    rb(a, "CleanGlassTransom", (-3.77, -0.12, 9.86), (3.77, -0.08, 12.17), "glass", bev=0.005, keep=True)
    for x in (-1.25, 1.25):
        rb(a, "Frame", (x - 0.06, -0.2, 9.86), (x + 0.06, 0.0, 12.17), "oak", bev=0.012, keep=True)
    for ya, yb in ((-0.2, -0.12), (-0.08, 0.0)):
        rb(a, "Frame", (-3.76, ya, 9.86), (3.76, yb, 9.96), "oak", bev=0.01, keep=True)
        rb(a, "Frame", (-3.76, ya, 12.06), (3.76, yb, 12.16), "oak", bev=0.01, keep=True)
    # threshold
    rb(a, "Threshold", (-3.77, -0.62, 0.0), (3.77, 0.5, 0.2), "granite_lt", bev=0.03)
    rb(a, "Saddle", (-3.7, -0.48, 0.17), (3.7, -0.1, 0.24), "brass", bev=0.02)
    # leaves (outswing: faces y -0.42 / -0.22)
    z0, z1, ya, yb = 0.26, 9.28, -0.44, -0.24
    entry_leaf(a, "L", -3.73, -0.01, True, z0, z1, ya, yb)
    entry_leaf(a, "R", 0.01, 3.73, False, z0, z1, ya, yb)
    for x in (-3.74, 3.74):
        hinge_col(a, x, -0.46, (0.9, 4.4, 8.0), "brass")
    # limestone frontispiece
    for s in (-1, 1):
        xa, xb = sorted((s * 3.96, s * 5.45))
        rb(a, "Surround", (xa, -0.86, 0.0), (xb, -0.45, 2.4), "limestone", bev=0.04)
        rb(a, "Surround", (xa, -0.82, 2.3), (xb, -0.45, 2.55), "limestone", bev=0.03)
        xa, xb = sorted((s * 4.0, s * 5.3))
        rb(a, "Surround", (xa, -0.74, 2.5), (xb, -0.45, 12.25), "limestone", bev=0.03)
        for k in range(3):   # flutes as raised fillets between grooves
            xc = s * (4.3 + 0.35 * k)
            rb(a, "Surround", (xc - 0.08, -0.79, 2.9), (xc + 0.08, -0.7, 11.8), "limestone", bev=0.03)
        xa, xb = sorted((s * 3.92, s * 5.48))
        rb(a, "Surround", (xa, -0.84, 12.2), (xb, -0.45, 12.6), "limestone", bev=0.03)
    rb(a, "Surround", (-5.48, -0.84, 12.58), (5.48, -0.45, 12.88), "limestone", bev=0.03)
    rb(a, "Surround", (-5.3, -0.74, 12.86), (5.3, -0.45, 13.62), "limestone", bev=0.02)
    ext(a, "Surround", [(-0.45, 13.6), (-0.86, 13.6), (-0.92, 13.7), (-1.06, 13.84), (-1.06, 14.0), (-0.45, 14.0)],
        -5.8, 5.8, "limestone")
    # oak casing inside, with plinth blocks
    for s in (-1, 1):
        xa, xb = sorted((s * 3.98, s * 4.55))
        rb(a, "Casing", (xa, 0.48, 0.0), (xb, 0.62, 12.42), "oak", bev=0.02)
        xa, xb = sorted((s * 3.96, s * 4.62))
        rb(a, "Casing", (xa, 0.48, 0.0), (xb, 0.68, 1.1), "oak", bev=0.025)
    rb(a, "Casing", (-4.68, 0.48, 12.4), (4.68, 0.66, 13.05), "oak", bev=0.02)
    rb(a, "Casing", (-4.78, 0.48, 13.0), (4.78, 0.72, 13.16), "oak", bev=0.03)


def store_leaf(a, S, xa, xb, hinge_left, z0, z1):
    lf, pl, gl = f"Leaf{S}", f"Leaf{S}Pull", f"CleanGlass{S}"
    ya, yb = -0.1, 0.1
    hole = (xa + 0.3, xb - 0.3, z0 + 0.75, z1 - 0.3)
    slab_hole(a, lf, (xa, xb, z0, z1), hole, ya, yb, "steel", bev=0.02, keep=True)
    hx0, hx1, hz0, hz1 = hole
    rb(a, gl, (hx0 - 0.02, -0.015, hz0 - 0.02), (hx1 + 0.02, 0.015, hz1 + 0.02), "glass", bev=0.005, keep=True)
    for yface, s in ((ya, -1), (yb, 1)):
        y0, y1 = sorted((yface, yface + s * 0.03))
        slab_hole(a, lf, (hx0 - 0.05, hx1 + 0.05, hz0 - 0.05, hz1 + 0.05), (hx0, hx1, hz0, hz1), y0, y1, "steel",
                  bev=0.01, keep=True)
    xl = xb - 0.15 if hinge_left else xa + 0.15
    for s, yface in ((-1, ya), (1, yb)):
        yp = yface + s * 0.22
        a.tube(pl, (xl, yp, 3.0), (xl, yp, 5.6), 0.045, 0.045, "chrome", seg=10, cap_round=0.8, keep=True)
        for z in (3.2, 5.4):
            a.tube(pl, (xl, yface, z), (xl, yp, z), 0.03, 0.03, "chrome", seg=8, keep=True)


def door_storefront(a):
    """Storefront 12 x 10.4: aluminium (steel swatch) frame, two narrow-stile glass doors (6 wide) between
    sidelights, transom lights over all three bays; aluminium trim laps both wall faces."""
    for s in (-1, 1):
        xa, xb = sorted((s * 6.0, s * 5.8))
        rb(a, "Frame", (xa, -0.5, 0), (xb, 0.5, 10.4), "steel", bev=0.015, keep=True)
        xa, xb = sorted((s * 3.0, s * 3.3))
        rb(a, "Frame", (xa, -0.2, 0.2), (xb, 0.2, 10.22), "steel", bev=0.015, keep=True)
        xa, xb = sorted((s * 3.3, s * 5.8))
        rb(a, "Frame", (xa, -0.2, 0.2), (xb, 0.2, 0.9), "steel", bev=0.015, keep=True)
        xa, xb = sorted((s * 3.28, s * 5.82))
        rb(a, "CleanGlass", (xa, -0.015, 0.88), (xb, 0.015, 8.02), "glass", bev=0.005, keep=True)
        rb(a, "CleanGlass", (xa, -0.015, 8.33), (xb, 0.015, 10.22), "glass", bev=0.005, keep=True)
    rb(a, "Frame", (-5.82, -0.5, 10.2), (5.82, 0.5, 10.4), "steel", bev=0.015, keep=True)
    rb(a, "Frame", (-5.82, -0.2, 8.0), (5.82, 0.2, 8.35), "steel", bev=0.015, keep=True)
    rb(a, "Frame", (-5.82, -0.5, 0.0), (5.82, 0.5, 0.2), "steel", bev=0.02, keep=True)
    rb(a, "CleanGlass", (-3.02, -0.015, 8.33), (3.02, 0.015, 10.22), "glass", bev=0.005, keep=True)
    store_leaf(a, "L", -2.98, -0.02, True, 0.24, 7.97)
    store_leaf(a, "R", 0.02, 2.98, False, 0.24, 7.97)
    for x in (-2.99, 2.99):
        for z in (0.6, 7.3):   # pivots top and bottom
            rb(a, "Pivot", (x - 0.08, -0.12, z), (x + 0.08, 0.12, z + 0.3), "steel_dk", bev=0.02)
    # exterior and interior aluminium trim lapping the wall faces
    for y0, y1 in ((-0.66, -0.47), (0.47, 0.6)):
        for s in (-1, 1):
            xa, xb = sorted((s * 5.98, s * 6.28))
            rb(a, "Trim", (xa, y0, 0.0), (xb, y1, 10.68), "steel", bev=0.02)
        rb(a, "Trim", (-6.28, y0, 10.38), (6.28, y1, 10.68), "steel", bev=0.02)


def door_vestibule(a):
    """Vestibule inner doors, 8 x 10 in a 0.6 interior wall: oak frame, two oak-and-glass leaves, transom light,
    brass kick and push plates, oak casings both faces."""
    for s in (-1, 1):
        xa, xb = sorted((s * 4.0, s * 3.8))
        rb(a, "Frame", (xa, -0.3, 0), (xb, 0.3, 10.0), "oak", bev=0.02, keep=True)
        xa, xb = sorted((s * 3.8, s * 3.73))
        rb(a, "Frame", (xa, 0.1, 0.0), (xb, 0.18, 8.8), "oak", bev=0.01, keep=True)
    rb(a, "Frame", (-3.82, -0.3, 9.8), (3.82, 0.3, 10.0), "oak", bev=0.02, keep=True)
    rb(a, "Frame", (-3.82, -0.26, 8.8), (3.82, 0.26, 9.32), "oak", bev=0.03, keep=True)
    rb(a, "CleanGlassTransom", (-3.82, -0.02, 9.3), (3.82, 0.02, 9.82), "glass", bev=0.005, keep=True)
    for ya, yb in ((-0.1, -0.02), (0.02, 0.1)):
        rb(a, "Frame", (-3.8, ya, 9.3), (3.8, yb, 9.38), "oak", bev=0.01, keep=True)
        rb(a, "Frame", (-3.8, ya, 9.72), (3.8, yb, 9.8), "oak", bev=0.01, keep=True)
    for S, xa, xb, hl in (("L", -3.78, -0.01, True), ("R", 0.01, 3.78, False)):
        lf, br, gl = f"Leaf{S}", f"Leaf{S}Brass", f"CleanGlass{S}"
        z0, z1, ya, yb = 0.22, 8.78, -0.1, 0.1
        hole = (xa + 0.4, xb - 0.4, z0 + 2.2, z1 - 0.4)
        slab_hole(a, lf, (xa, xb, z0, z1), hole, ya, yb, "oak", bev=0.03, keep=True)
        hx0, hx1, hz0, hz1 = hole
        rb(a, gl, (hx0 - 0.02, -0.02, hz0 - 0.02), (hx1 + 0.02, 0.02, hz1 + 0.02), "glass", bev=0.005, keep=True)
        for s, yface in ((-1, ya), (1, yb)):
            y2, y3 = sorted((yface, yface + s * 0.045))
            slab_hole(a, lf, (hx0 - 0.07, hx1 + 0.07, hz0 - 0.07, hz1 + 0.07), hole, y2, y3, "oak", bev=0.012,
                      keep=True)
            y4, y5 = sorted((yface - s * 0.02, yface + s * 0.07))
            rb(a, lf, (xa + 0.45, y4, z0 + 0.95), (xb - 0.45, y5, z0 + 1.95), "oak", bev=0.05, keep=True)
            y6, y7 = sorted((yface - s * 0.005, yface + s * 0.025))
            rb(a, br, (xa + 0.06, y6, z0 + 0.05), (xb - 0.06, y7, z0 + 0.8), "brass", bev=0.008, keep=True)
            xp = (xb - 0.55) if hl else (xa + 0.55)
            rb(a, br, (xp - 0.18, y6, 3.6), (xp + 0.18, y7, 5.0), "brass", bev=0.008, keep=True)
    for x in (-3.79, 3.79):
        hinge_col(a, x, 0.0, (0.9, 4.3, 7.8), "brass", r=0.05)
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.28, s * 0.4))
        for sx in (-1, 1):
            xa, xb = sorted((sx * 3.98, sx * 4.5))
            rb(a, "Casing", (xa, y0, 0.0), (xb, y1, 10.02), "oak", bev=0.02)
        y2, y3 = sorted((s * 0.28, s * 0.44))
        rb(a, "Casing", (-4.6, y0, 10.0), (4.6, y1, 10.6), "oak", bev=0.02)
        rb(a, "Casing", (-4.68, y2, 10.56), (4.68, y3, 10.7), "oak", bev=0.025)


def door_workroom(a):
    """Workroom door for IntWallDoorL (4.5 x 9 in 0.6): oak frame and leaf, wired-glass vision lite, steel kick
    plates both faces, lever handles, oak casings both faces. Swings to -Y."""
    for s in (-1, 1):
        xa, xb = sorted((s * 2.25, s * 2.05))
        rb(a, "Frame", (xa, -0.3, 0), (xb, 0.3, 9.0), "oak", bev=0.02, keep=True)
        xa, xb = sorted((s * 2.05, s * 1.98))
        rb(a, "Frame", (xa, -0.07, 0.0), (xb, 0.01, 8.8), "oak", bev=0.01, keep=True)
    rb(a, "Frame", (-2.07, -0.3, 8.8), (2.07, 0.3, 9.0), "oak", bev=0.02, keep=True)
    rb(a, "Frame", (-2.0, -0.07, 8.72), (2.0, 0.01, 8.8), "oak", bev=0.01, keep=True)
    xa, xb, z0, z1, ya, yb = -2.02, 2.02, 0.06, 8.76, -0.25, -0.07
    hole = (-0.35, 0.35, 4.9, 7.6)
    slab_hole(a, "Leaf", (xa, xb, z0, z1), hole, ya, yb, "oak", bev=0.03, keep=True)
    rb(a, "CleanGlass", (hole[0] - 0.02, -0.175, hole[2] - 0.02), (hole[1] + 0.02, -0.145, hole[3] + 0.02), "glass",
       bev=0.005, keep=True)
    for s, yface in ((-1, ya), (1, yb)):
        y2, y3 = sorted((yface, yface + s * 0.04))
        slab_hole(a, "Leaf", (hole[0] - 0.07, hole[1] + 0.07, hole[2] - 0.07, hole[3] + 0.07), hole, y2, y3, "oak",
                  bev=0.012, keep=True)
        y6, y7 = sorted((yface - s * 0.005, yface + s * 0.025))
        rb(a, "LeafSteel", (xa + 0.06, y6, z0 + 0.06), (xb - 0.06, y7, z0 + 1.25), "steel", bev=0.008, keep=True)
        # lever: rose + lever arm
        xr = xb - 0.4
        y8, y9 = sorted((yface, yface + s * 0.06))
        a.lathe("LeafSteel", [(0, 0), (0.16, 0), (0.15, 0.05), (0.1, 0.07), (0, 0.07)], "steel", seg=12,
                loc=(xr, yface - s * 0.005, 4.0), rot=(R(-90 * s), 0, 0), keep=True)
        a.tube("LeafSteel", (xr, yface, 4.0), (xr, yface + s * 0.2, 4.0), 0.04, 0.04, "steel", seg=8, keep=True)
        a.tube("LeafSteel", (xr, yface + s * 0.2, 4.0), (xr - 0.55, yface + s * 0.2, 4.0), 0.035, 0.035, "steel",
               seg=8, cap_round=0.8, keep=True)
    hinge_col(a, -2.04, -0.26, (0.9, 4.3, 7.8), "steel", r=0.05)
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.28, s * 0.4))
        for sx in (-1, 1):
            xa_, xb_ = sorted((sx * 2.23, sx * 2.75))
            rb(a, "Casing", (xa_, y0, 0.0), (xb_, y1, 9.02), "oak", bev=0.02)
        y2, y3 = sorted((s * 0.28, s * 0.44))
        rb(a, "Casing", (-2.85, y0, 9.0), (2.85, y1, 9.55), "oak", bev=0.02)
        rb(a, "Casing", (-2.92, y2, 9.5), (2.92, y3, 9.64), "oak", bev=0.025)


# ------------------------------------------------------------------ units: counter grille, lookout strip
GR_DOWN = 3.8        # grille bottom when down: on a 3.6 counter top over the 0.2 floor


def counter_grille(a, down):
    """Counter opening 12 x 10 in a 0.6 wall: oak jamb liners, oak casing on the lobby face (-Y); on the workroom
    face (+Y) the roll-down security grille: two steel guides straddling the jambs, coil hood over the head, and
    the open-link curtain (kept, Curtain) down to GR_DOWN, or rolled up with only its bottom bar showing."""
    for s in (-1, 1):
        xa, xb = sorted((s * 6.0, s * 5.85))
        rb(a, "Frame", (xa, -0.3, 0), (xb, 0.29, 10.0), "oak", bev=0.02, keep=True)
        xa, xb = sorted((s * 5.98, s * 6.5))
        rb(a, "Casing", (xa, -0.4, 0.0), (xb, -0.28, 10.02), "oak", bev=0.02)
    rb(a, "Frame", (-5.87, -0.3, 9.85), (5.87, 0.29, 10.0), "oak", bev=0.02, keep=True)
    rb(a, "Casing", (-6.6, -0.4, 10.0), (6.6, -0.28, 10.6), "oak", bev=0.02)
    rb(a, "Casing", (-6.68, -0.44, 10.56), (6.68, -0.28, 10.7), "oak", bev=0.025)
    # guides: U channels straddling the opening edge on the +Y face
    for s in (-1, 1):
        xa, xb = sorted((s * 5.72, s * 6.3))
        rb(a, "Guide", (xa, 0.28, 0.0), (xb, 0.34, 10.0), "steel_dk", bev=0.015)
        for yy in (0.34, 0.52):
            rb(a, "Guide", (xa, yy, 0.0), (xb, yy + 0.06, 10.0), "steel_dk", bev=0.015)
        xa, xb = sorted((s * 6.24, s * 6.3))
        rb(a, "Guide", (xa, 0.34, 0.0), (xb, 0.52, 10.0), "steel_dk", bev=0.01)
    # hood over the head (rounded front) with end plates
    rb(a, "Hood", (-6.32, 0.28, 9.9), (6.32, 1.25, 11.2), "steel_dk", bev=0.12)
    for s in (-1, 1):
        xa, xb = sorted((s * 6.3, s * 6.38))
        rb(a, "Hood", (xa, 0.28, 9.85), (xb, 1.3, 11.25), "blk_metal", bev=0.02)
    # curtain: horizontal rods + staggered links, bottom bar with lift handles
    zb = GR_DOWN if down else 9.62
    rb(a, "CurtainBar" if down else "Bar", (-5.84, 0.38, zb), (5.84, 0.48, zb + 0.22), "steel", bev=0.03,
       keep=down)
    for x in (-1.5, 1.5):
        a.tube("CurtainBar" if down else "Bar", (x - 0.25, 0.48, zb + 0.08), (x + 0.25, 0.48, zb + 0.08), 0.03, 0.03,
               "steel", seg=6, keep=down)
    if down:
        rods, links = [], []
        z = zb + 0.22
        k = 0
        while z < 9.95:
            rods.append(box_pts((-5.84, 0.405, z - 0.025), (5.84, 0.455, z + 0.025)))
            z_next = min(z + 0.5, 10.0)
            off = 0.0 if k % 2 == 0 else 0.375
            x = -5.5 + off
            while x < 5.6:
                links.append(box_pts((x - 0.05, 0.395, z), (x + 0.05, 0.465, z_next)))
                x += 0.75
            z = z_next
            k += 1
        hulls(a, "Curtain", rods + links, "steel", keep=True)


def lookout_strip(a):
    """Lookout gallery strip 12 x 1.2 in a 0.6 workroom wall: steel frame and mullions every 2, one-way (mirror)
    panes, three down-tilted louvres on the workroom face (-Y) so the inspector above can look down unseen."""
    for s in (-1, 1):
        xa, xb = sorted((s * 6.0, s * 5.88))
        rb(a, "Frame", (xa, -0.3, 0), (xb, 0.3, 1.2), "steel_dk", bev=0.01, keep=True)
    rb(a, "Frame", (-5.9, -0.3, 0.0), (5.9, 0.3, 0.12), "steel_dk", bev=0.01, keep=True)
    rb(a, "Frame", (-5.9, -0.3, 1.08), (5.9, 0.3, 1.2), "steel_dk", bev=0.01, keep=True)
    for k in range(-2, 3):
        x = 2.0 * k
        rb(a, "Frame", (x - 0.06, -0.1, 0.1), (x + 0.06, 0.1, 1.1), "steel_dk", bev=0.01, keep=True)
    rb(a, "CleanGlass", (-5.9, -0.035, 0.1), (5.9, -0.005, 1.1), "mirror", bev=0.004, keep=True)
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.28, s * (0.5 if s < 0 else 0.36)))
        for sx in (-1, 1):
            xa, xb = sorted((sx * 5.98, sx * 6.3))
            rb(a, "Face", (xa, y0, -0.3), (xb, y1, 1.5), "steel_dk", bev=0.015)
        rb(a, "Face", (-6.3, y0, 1.2), (6.3, y1, 1.5), "steel_dk", bev=0.015)
        rb(a, "Face", (-6.3, y0, -0.3), (6.3, y1, 0.0), "steel_dk", bev=0.015)
    for z in (0.28, 0.62, 0.96):
        rb(a, "Louvre", (-6.0, -0.56, z - 0.02), (6.0, -0.3, z + 0.02), "steel_dk", bev=0.008, rot=(R(-32), 0, 0))


# ------------------------------------------------------------------ floors, ceiling, crown, wainscot
def terrazzo(a, n, band=()):
    """Terrazzo n x n, z 0..0.2, brass divider strips on a 4 grid (on the -X / -Y edges and inside only, so tiles
    chain without doubled strips). band: edges ('-Y', '-X') with a 1.6 dark border band."""
    h = n / 2
    bw = 1.6
    fx0 = -h + (bw if "-X" in band else 0)
    fy0 = -h + (bw if "-Y" in band else 0)
    box(a, "CleanFloor", (fx0, fy0, 0), (h, h, 0.2), "terrazzo")
    if "-Y" in band:
        box(a, "CleanFloorBorder", (-h, -h, 0), (h, fy0, 0.2), "terrazzo_bd")
    if "-X" in band:
        box(a, "CleanFloorBorder", (-h, fy0, 0), (fx0, h, 0.2), "terrazzo_bd")
    strips = []
    for k in range(int(n // 4)):
        c = -h + 4 * k
        strips.append(("x", c))
        strips.append(("y", c))
    if "-Y" in band:
        strips.append(("y", fy0 - 0.02))
        strips.append(("y", -h + 0.6))
    if "-X" in band:
        strips.append(("x", fx0 - 0.02))
        strips.append(("x", -h + 0.6))
    for ax, c in strips:
        if ax == "x":
            lo, hi = (c, -h, 0.1), (c + 0.04, h, 0.206)
        else:
            lo, hi = (-h, c, 0.1), (h, c + 0.04, 0.206)
        box(a, "Strip", lo, hi, "brass", collide=False)


def frustum(bm, x0, y0, x1, y1, z0, z1, ins):
    lo = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0))]
    hi = [bm.verts.new(p) for p in ((x0 + ins, y0 + ins, z1), (x1 - ins, y0 + ins, z1), (x1 - ins, y1 - ins, z1),
                                    (x0 + ins, y1 - ins, z1))]
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    for i in range(4):
        j = (i + 1) % 4
        vs = (lo[i], lo[j], hi[j], hi[i])
        oface(bm, vs, sum((v.co for v in vs), Vector()) / 4 - c)
    oface(bm, hi, (0, 0, 1))


def lino(a, n):
    """Workroom vinyl tile, 2 x 2, two tones in a checker that carries across tiles, tight joints."""
    h = n / 2
    box(a, "Base", (-h, -h, 0), (h, h, 0.15), "pk_lino_dk")
    k = round(n / 2)
    for dark, role, sw in ((0, "CleanFloor", "lino"), (1, "CleanFloorDark", "pk_lino_dk")):
        bm = bmesh.new()
        for i in range(k):
            for j in range(k):
                if (i + j) % 2 == dark:
                    x0, y0 = -h + 2 * i, -h + 2 * j
                    frustum(bm, x0 + 0.015, y0 + 0.015, x0 + 1.985, y0 + 1.985, 0.12, 0.2, 0.012)
        a._finish(role, bm, sw, recalc=False)


def tin_ceiling(a, n):
    """Pressed-tin ceiling n x n: sheet (0.08 .. 0.16), raised ribs on a 2 grid (on the -X / -Y edge of each cell,
    so tiles chain), an embossed square and a rosette in every 2 x 2 panel. Lowest point (rib bottoms) = pivot."""
    h = n / 2
    box(a, "Sheet", (-h, -h, 0.08), (h, h, 0.16), "ceiling")
    k = round(n / 2)
    for i in range(k):
        c = -h + 2 * i
        rb(a, "Rib", (c, -h, 0.0), (c + 0.14, h, 0.1), "ceiling", bev=0.03)
        rb(a, "Rib", (-h, c, 0.0), (h, c + 0.14, 0.1), "ceiling", bev=0.03)
    emb = []
    for i in range(k):
        for j in range(k):
            cx, cy = -h + 2 * i + 1.07, -h + 2 * j + 1.07
            for sx, sy, w, d in ((0, -0.58, 1.24, 0.08), (0, 0.58, 1.24, 0.08), (-0.58, 0, 0.08, 1.08),
                                 (0.58, 0, 0.08, 1.08)):
                emb.append(box_pts((cx + sx - w / 2, cy + sy - d / 2, 0.04), (cx + sx + w / 2, cy + sy + d / 2, 0.09)))
            a.lathe("Rosette", [(0, 0.02), (0.16, 0.03), (0.3, 0.05), (0.4, 0.09), (0, 0.09)], "ceiling", seg=8,
                    loc=(cx, cy, 0))
    hulls(a, "Emboss", emb, "ceiling")


CROWN = [(0.0, 0.0), (-0.06, 0.0), (-0.07, 0.05), (-0.13, 0.09), (-0.16, 0.14), (-0.2, 0.22), (-0.3, 0.33),
         (-0.42, 0.42), (-0.52, 0.5), (-0.6, 0.58), (-0.64, 0.66), (-0.7, 0.68), (-0.74, 0.74), (-0.76, 0.8),
         (0.0, 0.8)]


def wainscot(a, L):
    """Oak wainscot, back at y = 0 (on the plaster), face to -Y: dark base, rails, stiles every 2 (half stile at each
    end so runs chain), raised panels, moulded cap; 4.8 tall from the wall base."""
    h = L / 2
    box(a, "Back", (-h, -0.1, 0.8), (h, 0.0, 4.4), "oak")
    ext(a, "Base", [(0.0, 0.0), (-0.22, 0.0), (-0.22, 0.82), (-0.18, 0.9), (0.0, 0.9)], -h, h, "wood_dk")
    box(a, "Rail", (-h, -0.16, 0.88), (h, -0.08, 1.3), "oak")
    box(a, "Rail", (-h, -0.16, 3.8), (h, -0.08, 4.32), "oak")
    for k in range(int(L // 2) + 1):
        x = -h + 2 * k
        xa, xb = max(-h, x - 0.15), min(h, x + 0.15)
        box(a, "Stile", (xa, -0.16, 1.28), (xb, -0.08, 3.82), "oak")
    for k in range(int(L // 2)):
        x0 = -h + 2 * k + 0.15
        rb(a, "Panel", (x0 + 0.12, -0.17, 1.42), (x0 + 1.58, -0.08, 3.66), "oak", bev=0.07)
    ext(a, "Cap", [(0.0, 4.3), (-0.2, 4.3), (-0.2, 4.42), (-0.28, 4.5), (-0.3, 4.6), (-0.27, 4.7), (-0.2, 4.76),
                   (-0.1, 4.8), (0.0, 4.8)], -h, h, "oak")


# ------------------------------------------------------------------ foundation, steps, pediment
FOUND = 1.8


def foundation(a, L):
    """Granite foundation L long, 1.8 tall, 1.4 thick centred on the wall line (0.2 proud of the wall face both
    sides): rock-faced blocks 4 long with recessed joints, washed top edge."""
    h = L / 2
    box(a, "Core", (-h, -0.6, 0), (h, 0.6, FOUND), "pk_core")
    js = [-h + 4 * k for k in range(int(L // 4) + 1)]
    for ja, jb in zip(js, js[1:]):
        ga = 0.04 if abs(ja + h) > 1e-6 else 0.0
        gb = 0.04 if abs(jb - h) > 1e-6 else 0.0
        for s in (-1, 1):
            ya, yb = sorted((s * 0.55, s * 0.7))
            rb(a, "Block", (ja + ga, ya, 0.0), (jb - gb, yb, FOUND - 0.04), "granite_lt", bev=0.06)
    ext(a, "Cap", [(-0.7, FOUND - 0.12), (0.7, FOUND - 0.12), (0.7, FOUND - 0.05), (0.6, FOUND), (-0.6, FOUND),
                   (-0.7, FOUND - 0.05)], -h, h, "granite_lt")


STEP_W = 6.5         # half width of the stair between the cheek walls
STEP_R, STEP_T, LAND = 0.5, 1.2, 4.0


def steps(a):
    """Granite entrance steps: four 0.5 risers (treads 1.2 deep), a 4-deep landing at 2.0 (= floor finish on the
    1.8 foundation), granite cheek walls with a limestone cap, brass handrails on posts each side."""
    yfront = -(LAND + 3 * STEP_T)
    for k in range(4):
        zt = STEP_R * (k + 1)
        yf = -(LAND + STEP_T * (3 - k))
        rb(a, "CleanStep", (-STEP_W, yf, 0.0), (STEP_W, 0.0, zt), "granite_lt", bev=0.04)
    for s in (-1, 1):
        xa, xb = sorted((s * STEP_W, s * (STEP_W + 1.0)))
        hull(a, "Cheek", [(x, y, z) for x in (xa, xb) for y, z in ((yfront, 0.0), (yfront, 1.0), (-LAND, 2.6),
                                                                  (0.0, 2.6), (0.0, 0.0))], "granite_lt")
        xa, xb = sorted((s * (STEP_W - 0.08), s * (STEP_W + 1.08)))
        hull(a, "Cap", [(x, y, z) for x in (xa, xb) for y, z in ((yfront - 0.08, 0.95), (yfront - 0.08, 1.23),
                                                                (-LAND + 0.02, 2.55), (-LAND + 0.02, 2.83))],
             "limestone")
        rb(a, "Cap", (xa, -LAND - 0.02, 2.55), (xb, 0.0, 2.83), "limestone", bev=0.03)

    def rail_z(y):
        return (STEP_R + (y - yfront) * (STEP_R / STEP_T) if y < -LAND else 4 * STEP_R) + 3.0
    for s in (-1, 1):
        x = s * (STEP_W - 0.45)
        y0, y1, y2 = yfront + 0.5, -LAND, -0.8
        a.tube("Rail", (x, y0, rail_z(y0)), (x, y1, rail_z(y1)), 0.09, 0.09, "brass", seg=10)
        a.tube("Rail", (x, y1, rail_z(y1)), (x, y2, rail_z(y2)), 0.09, 0.09, "brass", seg=10)
        for y in (y0, y1, y2):
            a.lathe("Rail", [(0, -0.12), (0.1, -0.1), (0.13, 0), (0.1, 0.1), (0, 0.12)], "brass", seg=10,
                    loc=(x, y, rail_z(y)))
        for y, zt in ((y0, STEP_R), (-LAND - 0.6, 3 * STEP_R), (-1.0, 4 * STEP_R)):
            a.tube("Post", (x, y, zt - 0.05), (x, y, rail_z(y)), 0.065, 0.065, "brass", seg=10)
            a.lathe("Post", [(0, 0), (0.2, 0), (0.18, 0.05), (0.09, 0.1), (0, 0.1)], "brass", seg=10,
                    loc=(x, y, zt - 0.01))


def pediment(a):
    """Limestone pediment for the entrance: base cornice, recessed tympanum with a plain roundel, raking cornices,
    small apex block. Back at y = 0 (wall pivot)."""
    hw, zb = 5.8, 0.35
    m = 0.42
    ext(a, "Cornice", [(0.0, 0.0), (-0.9, 0.0), (-0.96, 0.08), (-1.0, 0.22), (-1.0, zb), (0.0, zb)], -hw, hw,
        "limestone")
    apex = zb + (hw - 0.6) * m
    poly_prism(a, "Tympanum", [(-(hw - 0.6), zb), (hw - 0.6, zb), (0, apex)], -0.6, 0.0, "limestone")
    for s in (-1, 1):
        x0 = s * hw
        pts = []
        for y in (-1.02, 0.0):
            pts += [(x0, y, zb - 0.02), (x0, y, zb + 0.42), (0.0, y, zb - 0.02 + hw * m), (0.0, y, zb + 0.42 + hw * m)]
        pts += [(x0, -1.08, zb + 0.3), (0.0, -1.08, zb + 0.3 + hw * m)]
        hull(a, "Rake", pts, "limestone")
    zc = zb + (apex - zb) * 0.38
    a.lathe("Roundel", [(0.0, 0.0), (0.62, 0.0), (0.62, 0.06), (0.55, 0.12), (0.45, 0.12), (0.42, 0.06),
                        (0.0, 0.06)], "limestone", seg=20, loc=(0, -0.58, zc), rot=(R(90), 0, 0))
    rb(a, "Apex", (-0.35, -0.7, zb + hw * m + 0.2), (0.35, -0.05, zb + hw * m + 0.85), "limestone", bev=0.04)


# ------------------------------------------------------------------ roofs (footprint 48 x 32 wall line to wall line)
FX, FY = 24.0, 16.0          # half footprint (wall lines)
EAVE = 2.0                   # eave edge beyond the wall line
SLOPE = 0.5                  # 6:12
Z_EAVE = 1.3                 # roof deck top at the eave edge (above the wall top)


def perim_hulls(a, role, prof, sw):
    """Closed ring round the footprint from an (out, z) convex profile (out = distance outside the wall line),
    four mitred hulls."""
    for side in range(4):
        pts = []
        for o, z in prof:
            ex, ey = FX + o, FY + o
            if side == 0:
                pts += [(-ex, -ey, z), (ex, -ey, z)]
            elif side == 1:
                pts += [(-ex, ey, z), (ex, ey, z)]
            elif side == 2:
                pts += [(-ex, -ey, z), (-ex, ey, z)]
            else:
                pts += [(ex, -ey, z), (ex, ey, z)]
        hull(a, role, pts, sw)


def hip_roof(a):
    ex, ey = FX + EAVE, FY + EAVE
    zr = Z_EAVE + ey * SLOPE
    rx = ex - ey
    # frieze plate on the wall tops, soffit, bed moulding, fascia, fascia cap
    perim_hulls(a, "Frieze", [(-0.5, 0.0), (0.5, 0.0), (0.5, 0.42), (-0.5, 0.42)], "trim")
    perim_hulls(a, "Soffit", [(0.48, 0.4), (EAVE, 0.4), (EAVE, 0.55), (0.48, 0.55)], "soffit")
    perim_hulls(a, "Bed", [(0.48, 0.25), (0.62, 0.25), (0.78, 0.42), (0.48, 0.42)], "trim")
    perim_hulls(a, "Fascia", [(EAVE - 0.2, 0.38), (EAVE + 0.02, 0.38), (EAVE + 0.02, Z_EAVE + 0.02),
                              (EAVE - 0.2, Z_EAVE + 0.02)], "trim")
    perim_hulls(a, "Fascia", [(EAVE - 0.2, Z_EAVE - 0.12), (EAVE + 0.12, Z_EAVE - 0.12), (EAVE + 0.16, Z_EAVE - 0.02),
                              (EAVE + 0.16, Z_EAVE + 0.06), (EAVE - 0.2, Z_EAVE + 0.06)], "trim")
    # modillions every 2 under the soffit
    mods = []
    for side in range(4):
        n_half = FX if side < 2 else FY
        for k in range(-int(n_half) + 1, int(n_half), 2):
            t = float(k)
            if side < 2:
                s = -1 if side == 0 else 1
                y0, y1 = sorted((s * (FY + 0.5), s * (FY + 1.7)))
                mods.append(box_pts((t - 0.15, y0, 0.12), (t + 0.15, y1, 0.42)))
            else:
                s = -1 if side == 2 else 1
                x0, x1 = sorted((s * (FX + 0.5), s * (FX + 1.7)))
                mods.append(box_pts((x0, t - 0.15, 0.12), (x1, t + 0.15, 0.42)))
    hulls(a, "Modillion", mods, "trim")
    # deck: convex hull of the hip
    deck = [(sx * ex, sy * ey, z) for sx in (-1, 1) for sy in (-1, 1) for z in (0.5, Z_EAVE)]
    deck += [(-rx, 0, zr), (rx, 0, zr)]
    hull(a, "Deck", deck, "ridge")
    # slate courses on the four slopes
    courses = []
    e = 0.95
    for side in range(4):
        long_side = side < 2
        E = ex if long_side else ey      # half length of the eave line of this slope
        k = 0
        while True:
            u0 = -0.12 + k * e
            if u0 >= ey - 0.05:
                break
            u1 = min(u0 + e + 0.35, ey)
            pts = []
            for u, dz_lo, dz_hi in ((u0, -0.03, 0.24), (u1, -0.03, 0.05)):
                half = max(E - u, 0.0)
                z = Z_EAVE + u * SLOPE
                for t in ((-half, half) if half > 1e-3 else (0.0,)):
                    for dz in (dz_lo, dz_hi):
                        d = ey - u if long_side else ex - u
                        if side == 0:
                            p = (t, -d, z + dz)
                        elif side == 1:
                            p = (t, d, z + dz)
                        elif side == 2:
                            p = (-d, t, z + dz)
                        else:
                            p = (d, t, z + dz)
                        pts.append(p)
            courses.append(pts)
            k += 1
    hulls(a, "Slate", courses, "roof")
    # hip and ridge caps
    caps = []

    def cap(p0, p1, w=0.3, up=0.3):
        d = Vector((p1[0] - p0[0], p1[1] - p0[1], 0)).normalized()
        n = Vector((-d.y, d.x, 0))
        pts = []
        for p in (p0, p1):
            P = Vector(p)
            pts += [P + Vector((0, 0, up)), P + n * w + Vector((0, 0, 0.02)), P - n * w + Vector((0, 0, 0.02)),
                    P + Vector((0, 0, -0.12))]
        caps.append([tuple(v) for v in pts])
    for sx in (-1, 1):
        for sy in (-1, 1):
            cap((sx * (ex + 0.1), sy * (ey + 0.1), Z_EAVE + 0.05), (sx * rx, 0, zr + 0.1))
    cap((-rx - 0.2, 0, zr + 0.1), (rx + 0.2, 0, zr + 0.1), up=0.32)
    hulls(a, "Cap", caps, "ridge")
    cupola(a, zr)
    return zr


def cupola(a, zr):
    """Octagonal louvred cupola on a panelled square base, ogee copper dome, brass ball finial and weathervane."""
    b = 2.2
    zb0 = zr - 1.5                         # buried in the hip (roof at y = +-2.2 is zr - 1.1)
    zt = zr + 1.5
    rb(a, "CupBase", (-b, -b, zb0), (b, b, zt), "trim", bev=0.04)
    for s in (-1, 1):
        ya, yb = sorted((s * (b - 0.02), s * (b + 0.06)))
        rb(a, "CupPanel", (-1.5, ya, zr + 0.1), (1.5, yb, zt - 0.3), "trim", bev=0.03)
        rb(a, "CupPanel", (ya, -1.5, zr + 0.1), (yb, 1.5, zt - 0.3), "trim", bev=0.03)
    rb(a, "CupBase", (-b - 0.25, -b - 0.25, zt - 0.05), (b + 0.25, b + 0.25, zt + 0.25), "trim", bev=0.06)
    z0, z1 = zt + 0.25, zt + 3.1
    r_out = 1.65
    a.lathe("CupCore", [(0, z0 - 0.02), (1.3, z0 - 0.02), (1.3, z1 + 0.02), (0, z1 + 0.02)], "shutter", seg=8)
    for k in range(8):
        t = math.tau * k / 8
        c = Vector((math.cos(t), math.sin(t), 0)) * (r_out - 0.08)
        rb(a, "CupPost", (c.x - 0.16, c.y - 0.16, z0 - 0.02), (c.x + 0.16, c.y + 0.16, z1 + 0.02), "trim", bev=0.03,
           rot=(0, 0, t))
        tm = t + math.tau / 16
        fw = 2 * r_out * math.sin(math.pi / 8) - 0.3
        rm = (r_out - 0.08) * math.cos(math.pi / 8) - 0.08
        for j in range(6):
            z = z0 + 0.3 + j * (z1 - z0 - 0.5) / 5
            cx, cy = rm * math.cos(tm), rm * math.sin(tm)
            rb(a, "Louvre", (cx - fw / 2, cy - 0.17, z - 0.025), (cx + fw / 2, cy + 0.17, z + 0.025), "trim",
               bev=0.0, rot=(R(35), 0, tm + math.pi / 2))
    a.lathe("CupCornice", [(0, z1), (1.75, z1), (1.95, z1 + 0.12), (2.0, z1 + 0.3), (0, z1 + 0.3)], "trim", seg=8)
    dome = [(1.85, z1 + 0.28), (1.85, z1 + 0.45), (1.75, z1 + 0.75), (1.45, z1 + 1.25), (0.9, z1 + 1.65),
            (0.45, z1 + 2.0), (0.22, z1 + 2.35), (0.0, z1 + 2.45)]
    a.lathe("Dome", [(0, z1 + 0.28)] + dome, "pk_copper", seg=8)
    zf = z1 + 2.4
    a.lathe("Finial", [(0, zf), (0.2, zf), (0.12, zf + 0.15), (0.1, zf + 0.3), (0.22, zf + 0.45), (0.25, zf + 0.6),
                       (0.2, zf + 0.75), (0, zf + 0.8)], "brass", seg=12)
    a.tube("Finial", (0, 0, zf + 0.75), (0, 0, zf + 2.2), 0.045, 0.03, "brass", seg=8)
    zv = zf + 1.75
    # weathervane: arrow shaft, head, tail plate (generic), N-S / E-W arms with ball tips
    a.tube("Vane", (-1.1, 0, zv), (1.0, 0, zv), 0.03, 0.03, "brass", seg=6)
    hull(a, "Vane", [(1.0, 0, zv + 0.22), (1.0, 0, zv - 0.22), (1.45, 0, zv), (1.0, 0.02, zv), (1.0, -0.02, zv)],
         "brass")
    hull(a, "Vane", [(x, y, z) for y in (-0.015, 0.015) for x, z in ((-1.5, zv + 0.4), (-1.5, zv - 0.15),
                                                                     (-0.9, zv + 0.05), (-0.9, zv - 0.02))], "brass")
    zc = zf + 1.2
    for p0, p1 in (((-0.8, 0, zc), (0.8, 0, zc)), ((0, -0.8, zc), (0, 0.8, zc))):
        a.tube("Vane", p0, p1, 0.025, 0.025, "brass", seg=6)
    for p in ((-0.8, 0, zc), (0.8, 0, zc), (0, -0.8, zc), (0, 0.8, zc)):
        a.lathe("Vane", [(0, -0.07), (0.07, 0), (0, 0.07)], "brass", seg=8, loc=p)


def flat_roof(a):
    """Flat roof: brick parapet (2 courses) on the wall line with a limestone coping, membrane deck with flashing,
    roof hatch, two vent stacks and scuppers through the back parapet."""
    PH = 2.0
    # parapet core (brick colour inside face), mortar plane + relief bricks outside, all four sides
    box(a, "Parapet", (-FX - 0.4, -FY - 0.4, 0), (FX + 0.4, -FY + 0.5, PH), "brick")
    box(a, "Parapet", (-FX - 0.4, FY - 0.5, 0), (FX + 0.4, FY + 0.4, PH), "brick")
    box(a, "Parapet", (-FX - 0.4, -FY + 0.5, 0), (-FX + 0.5, FY - 0.5, PH), "brick")
    box(a, "Parapet", (FX - 0.5, -FY + 0.5, 0), (FX + 0.4, FY - 0.5, PH), "brick")
    bm = bmesh.new()
    frames = (((0, -FY, 0), (1, 0, 0), (0, -1, 0), FX + 0.5), ((0, FY, 0), (-1, 0, 0), (0, 1, 0), FX + 0.5),
              ((FX, 0, 0), (0, 1, 0), (1, 0, 0), FY + 0.5), ((-FX, 0, 0), (0, -1, 0), (-1, 0, 0), FY + 0.5))
    for o, t, n, hl in frames:
        o, t, n = Vector(o), Vector(t), Vector(n)

        def M(p, o=o, t=t, n=n):
            return o + t * p[0] + n * (-p[1]) + Vector((0, 0, p[2]))
        mb = bmesh.new()
        brick_courses(bm, -hl, hl, 0.0, 2, M=M, lite_from=99)
        # mortar plane
        pts = [M((x, y, z)) for x in (-hl, hl) for y in (Y_MORT, -0.40) for z in (-0.02, PH + 0.02)]
        hull_bm(mb, [tuple(p) for p in pts])
        a._finish("CleanMortar", mb, "mortar")
    a._finish("CleanBrick", bm, "brick", recalc=False)
    # coping: mitred, overhanging 0.15 both sides, washed toward the roof, drip groove line
    perim_hulls(a, "Coping", [(-0.65, PH), (0.65, PH), (0.66, PH + 0.32), (0.55, PH + 0.42), (-0.55, PH + 0.48),
                              (-0.66, PH + 0.36)], "limestone")
    # deck and flashing
    box(a, "Deck", (-FX + 0.5, -FY + 0.5, 0.0), (FX - 0.5, FY - 0.5, 0.4), "roof")
    perim_hulls(a, "Flashing", [(-0.5, 0.4), (-0.42, 0.4), (-0.42, 1.25), (-0.5, 1.25)], "ridge")
    perim_hulls(a, "Flashing", [(-0.72, 0.38), (-0.5, 0.38), (-0.5, 0.62)], "ridge")
    # roof hatch
    rb(a, "Hatch", (6.0, 4.0, 0.38), (9.0, 7.0, 1.6), "steel_dk", bev=0.05)
    rb(a, "Hatch", (5.9, 3.9, 1.55), (9.1, 7.1, 1.75), "steel", bev=0.05)
    for x in (-10.0, 14.0):
        a.lathe("Vent", [(0, 0.38), (0.4, 0.38), (0.4, 0.5), (0.25, 0.55), (0.25, 2.6), (0, 2.6)], "steel_dk", seg=12,
                loc=(x, -6.0, 0))
        a.lathe("Vent", [(0, 2.5), (0.5, 2.5), (0.55, 2.62), (0.35, 2.9), (0, 2.95)], "steel_dk", seg=12,
                loc=(x, -6.0, 0))
    for x in (-12.0, 12.0):
        rb(a, "Scupper", (x - 0.5, FY - 0.6, 0.38), (x + 0.5, FY + 0.62, 0.9), "steel", bev=0.03)


# ================================================================== build
lib = Library("kit_post")

WALL_NOTE = (f"Pivot = wall line at the base (bbox centred on it); exterior brick = -Y, plaster + dark oak baseboard "
             f"= +Y. Civic storey {H:g} tall: limestone ashlar base course to {BASE:g} (two courses, joints every 4), "
             f"{NC} brick courses ({BASE:g} .. {BAND:g}, cinema brick module 2 x 1, running bond anchored at the -X "
             f"end), limestone band {BAND:g} .. {H:g}. Chain at (L1 + L2) / 2; PostExtCornerBrick on outside corners. "
             "Pressure wash: _CleanBrick, _CleanMortar, _CleanBase, _CleanBand.")

for L in (4, 8, 16):
    with lib.asset(f"PostExtWallBrick{L}", CAT, "Box",
                   notes=f"Post office brick exterior wall {L} long x {H:g} x 1.0. " + WALL_NOTE) as a:
        ext_wall(a, L)
with lib.asset("PostExtCornerBrick", CAT, "Box",
               notes=f"Outside corner pier {H:g} tall: mortar column on the corner point, limestone quoins "
                     "(alternating 1.4 / 0.4 long, 0.1 proud of the brick) on the -Y and +X faces, base course and "
                     "top band wrapped with mitres. Right-hand corner of a wall facing -Y (wall A runs to -X, wall B "
                     "to +Y); turn -90 for the left-hand one. Corner point = pivot + Blender (+0.4, -0.4) = Roblox "
                     "local X -0.4, Z -0.4 (same as CinemaBrickCorner*). Walls run to the corner point.") as a:
    ext_corner(a)

WIN_HOLE = [(-3.0, 3.0, BASE + 1, BASE + 12)]          # 6 x 11, sill 3.4, head 14.4 (course lines)
with lib.asset("PostExtWallWin8", CAT, PCD,
               notes="Brick wall 8 long with a centred window opening 6 wide x 11 tall, sill 3.4 / head 14.4 above the "
                     "wall base (on brick course lines). Fill with PostWindowTall6 (flat lintel, transom) or "
                     "PostWindowArched6 (round head; the unit fills the arch spandrels): Lib.fill(wall, name). "
                     + WALL_NOTE) as a:
    ext_wall(a, 8, WIN_HOLE)
with lib.asset("PostExtWallEntry16", CAT, PCD,
               notes="Brick wall 16 long with a centred entrance opening 8 wide x 12.4 tall from the wall base (base "
                     "course and bricks cut clean; the unit's limestone frontispiece laps 1.3-1.45 each side). Fill "
                     "with PostDoorEntry (Lib.fill); PostEntryPediment goes on its cornice. " + WALL_NOTE) as a:
    ext_wall(a, 16, [(-4.0, 4.0, -0.01, BASE + 10)])
with lib.asset("PostExtWallStorefront16", CAT, PCD,
               notes="Brick wall 16 long with a centred storefront opening 12 wide x 10.4 tall from the wall base (the "
                     "plain modern entry). Fill with PostDoorStorefront (Lib.fill). " + WALL_NOTE) as a:
    ext_wall(a, 16, [(-6.0, 6.0, -0.01, BASE + 8)])

UNITS = (
    ("PostWindowTall6", "Box", BASE + 1, window_tall,
     "Tall window for PostExtWallWin8 (6 x 11, sill 3.4): white 6-over-6 double-hung sashes (0 .. 8 above the sill; "
     "_CleanGlassLower / _CleanGlassUpper) under a 3-light transom (_CleanGlassTransom), white brickmould, projecting "
     "limestone sill, flat limestone lintel with keystone over the head; oak stool, apron and casing inside."),
    ("PostWindowArched6", "Box", BASE + 1, window_arched,
     "Round-headed window for PostExtWallWin8 (same 6 x 11 hole, sill 3.4; springline 8 above the sill = 11.4 above "
     "the wall base, radius 3): double-hung sashes to the springline, fanlight with radial muntins "
     "(_CleanGlassArch); the unit fills the hole's corners above the arch (limestone outside, plaster inside). "
     "Limestone surround: jamb strips, imposts, archivolt with keystone, head band; stone sill; oak arched casing."),
    ("PostDoorEntry", PCD, 0.0, door_entry,
     "Front entrance for PostExtWallEntry16 (8 x 12.4 opening): oak frame, two oak-and-glass leaves 3.72 x 9.02 "
     "(outswing to -Y, brass kick plates, push bars inside, pulls outside), 3-light transom (_CleanGlassTransom), "
     "granite threshold with brass saddle, limestone frontispiece (fluted pilasters on plinths, capitals, frieze, "
     "cornice to 14.0 above the wall base: PostEntryPediment sits on it). Oak casing with plinth blocks inside."),
    ("PostDoorStorefront", PCD, 0.0, door_storefront,
     "Modern storefront entry for PostExtWallStorefront16 (12 x 10.4): clear aluminium frame, two narrow-stile glass "
     "doors 2.96 x 7.73 (6 wide pair, centre-pivot hung, chrome pulls both faces) between 2.5-wide sidelights, "
     "transom lights over all three bays (fixed panes = _CleanGlass), aluminium trim lapping both wall faces."),
    ("PostDoorVestibule", PCD, 0.0, door_vestibule,
     "Vestibule inner doors for PostIntWallVestibule12 (8 x 10 in a 0.6 interior wall): oak frame, two oak-and-glass "
     "leaves 3.77 x 8.56 (brass kick and push plates both faces), transom light, oak casings both faces. With the "
     "inner doors locked the box lobby (vestibule side) stays open."),
    ("PostDoorWorkroom", PCD, 0.0, door_workroom,
     "Workroom door for IntWallDoorL (kit_walls: 8 long, 18 tall, 4.5 x 9 opening in a 0.6 wall): oak frame and "
     "leaf 4.04 x 8.7, narrow wired-glass vision lite (_CleanGlass), steel kick plates and lever handles both faces "
     "(LeafSteel), oak casings both faces. Swings to -Y."),
    ("PostCounterGrilleUp", PCD, 0.0, lambda a: counter_grille(a, False),
     "Counter opening trim + roll-down security grille, ROLLED UP, for PostIntWallCounter16 (12 x 10 opening from "
     "the wall base): oak jamb liners and lobby (-Y) casing; on the workroom face (+Y) two steel guides straddling "
     "the jambs and the coil hood over the head; only the bottom bar shows under the hood. Swap with "
     "PostCounterGrilleDown (same pivot / offset)."),
    ("PostCounterGrilleDown", PCD, 0.0, lambda a: counter_grille(a, True),
     f"Same as PostCounterGrilleUp with the open-link curtain DOWN: bottom bar at {GR_DOWN:g} above the wall base "
     "(on a 3.6 counter top over the 0.2 floor; the counter stands in the opening on the lobby side of the curtain, "
     "which runs in the +Y guides 0.41 behind the wall line). Curtain + bottom bar are kept parts "
     "(_Curtain, _CurtainBar) so a game can tween them up into the hood (9.62 = rolled up)."),
    ("PostLookoutStrip12", "Box", 12.0, lookout_strip,
     "Lookout gallery slot for PostIntWallLookout16 (12 x 1.2 opening, sill 12): steel frame, mullions every 2, "
     "one-way (mirror) glass _CleanGlass, three louvres tilted down on the workroom face (-Y) so an inspector in the "
     "gallery (+Y) can look down unseen."),
)

for name, coll, sill, fn, desc in UNITS:
    with lib.asset(name, CAT, coll) as a:
        fn(a)
        a.rec["notes"] = desc + " " + opening_note(a, sill)
        if name in ("PostDoorEntry", "PostDoorStorefront", "PostDoorVestibule"):
            bpy.context.view_layer.update()
            lo, hi = bbox(a.parts)
            cy = (lo.y + hi.y) / 2
            if name == "PostDoorEntry":
                lv = (("L", -3.73, -0.46, True), ("R", 3.73, -0.46, True))
            elif name == "PostDoorStorefront":
                lv = (("L", -2.98, 0.0, True), ("R", 2.98, 0.0, True))
            else:
                lv = (("L", -3.78, 0.0, True), ("R", 3.78, 0.0, True))
            a.rec["notes"] += " Moving parts (kept): " + leaf_notes(name, lv, cy) + "."
        elif name == "PostDoorWorkroom":
            bpy.context.view_layer.update()
            lo, hi = bbox(a.parts)
            cy = (lo.y + hi.y) / 2
            a.rec["notes"] += " Moving parts (kept): " + leaf_notes(name, (("", -2.04, -0.26, True),), cy) + "."

INT_NOTE = (f"Interior wall 0.6 thick, {H:g} tall (lobby height; same as IntWall*L, which serve as the plain post "
            "office interior walls). Plaster both faces as kept meshes _PlasterFront (-Y, lobby) / _PlasterBack (+Y) "
            "so each room can be recoloured; dark oak baseboards. Pivot = wall line at the base.")
with lib.asset("PostIntWallVestibule12", CAT, PCD,
               notes="Vestibule screen wall 12 long with a centred 8 x 10 opening from the base for PostDoorVestibule. "
                     "Build the vestibule with IntWall8L / 16L sides. " + INT_NOTE) as a:
    int_wall(a, 12, [(-4.0, 4.0, -0.01, 10.0)], lap=0.5)
with lib.asset("PostIntWallCounter16", CAT, PCD,
               notes="Lobby-to-workroom wall 16 long with a centred counter opening 12 wide x 10 tall from the base "
                     "(the service counter stands in it, lobby side). Fill with PostCounterGrilleUp / Down. "
                     + INT_NOTE) as a:
    int_wall(a, 16, [(-6.0, 6.0, -0.01, 10.0)], lap=0.5)
with lib.asset("PostIntWallBoxes16", CAT, PCD,
               notes="PO box wall 16 long with a centred cut-out 12 wide x 8.2 tall from the wall base, framed in oak "
                     "(0.5 wide casing lapping both faces, face of the lobby frame at y -0.42). Holds three PO box "
                     "banks (4.0 x 1.6 x 8.0, front at bank-local y -0.8) standing on the 0.2 floor: bank pivots at "
                     "wall-local Blender (x -4 / 0 / +4, y +0.38, z 0.2) = Roblox local (X +4 / 0 / -4, Y 0.2, "
                     "Z +0.38), same rotation as the wall; bank fronts are then flush with the frame face (-0.42) and "
                     "the banks stick 0.88 out of the workroom face (+Y). " + INT_NOTE) as a:
    int_wall(a, 16, [(-6.0, 6.0, -0.01, 8.2)], lap=0.5)
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.28, s * 0.42))
        for sx in (-1, 1):
            xa, xb = sorted((sx * 6.0, sx * 6.5))
            rb(a, "Frame", (xa, y0, 0.0), (xb, y1, 8.22), "oak", bev=0.02)
        rb(a, "Frame", (-6.6, y0, 8.2), (6.6, y1, 8.72), "oak", bev=0.02)
        y2, y3 = sorted((s * 0.28, s * 0.46))
        rb(a, "Frame", (-6.68, y2, 8.68), (6.68, y3, 8.82), "oak", bev=0.025)
with lib.asset("PostIntWallLookout16", CAT, PCD,
               notes="Workroom wall 16 long with a centred lookout slot 12 wide x 1.2 tall, sill 12.0 above the base "
                     "(workroom = -Y, inspectors' gallery = +Y). Fill with PostLookoutStrip12 (Lib.fill). "
                     + INT_NOTE) as a:
    int_wall(a, 16, [(-6.0, 6.0, 12.0, 13.2)])

for n in (8, 4):
    with lib.asset(f"PostFloorTerrazzo{n}", CAT, "Box",
                   notes=f"Lobby terrazzo {n} x {n}, z 0 .. 0.2: field PostFloorTerrazzo{n}_CleanFloor with brass "
                         "divider strips on a 4 grid (strips on the -X / -Y edges and inside only, so tiles chain "
                         "without doubled strips).") as a:
        terrazzo(a, n)
with lib.asset("PostFloorTerrazzoBorder8", CAT, "Box",
               notes="Terrazzo 8 x 8 with a 1.6 dark border band along its -Y edge (_CleanFloorBorder) and a brass "
                     "inlay line in the band; field _CleanFloor. Lay along the walls with the band toward the wall "
                     "(turn it). Corners: PostFloorTerrazzoCorner8.") as a:
    terrazzo(a, 8, ("-Y",))
with lib.asset("PostFloorTerrazzoCorner8", CAT, "Box",
               notes="Terrazzo 8 x 8 with the border band along its -Y and -X edges (outside corner of the band).") as a:
    terrazzo(a, 8, ("-Y", "-X"))
for n in (8, 4):
    with lib.asset(f"PostFloorLino{n}", CAT, "Box",
                   notes=f"Workroom vinyl / linoleum tile floor {n} x {n}, z 0 .. 0.2: 2 x 2 tiles in two tones "
                         "(checker carries across tiles), tight joints. _CleanFloor + _CleanFloorDark.") as a:
        lino(a, n)
for n in (8, 4):
    with lib.asset(f"PostCeilingTin{n}", CAT, "Box",
                   notes=f"Pressed-tin lobby ceiling {n} x {n} x 0.16 (white): ribs on a 2 grid, an embossed square and "
                         f"a rosette per panel. Pivot = bottom of the ribs: put it at {CEIL:g} above the wall base "
                         "(sheet at 17.08). Ribs sit on each tile's -X / -Y cell edges, so tiles chain on the 2 / 4 / "
                         "8 grid.") as a:
        tin_ceiling(a, n)
for L in (8, 4):
    with lib.asset(f"PostCrown{L}", CAT, "Box", pivot="wall",
                   notes=f"Crown moulding {L} long, 0.8 tall x 0.76 projection (white plaster ogee + cove). Wall pivot "
                         "(centre of the back face): back on the plaster face, top touching the ceiling at 17.0, i.e. "
                         "pivot 16.6 above the wall base. Flat ends: runs chain end to end; at inside corners let one "
                         "run butt the other's face.") as a:
        ext(a, "Crown", CROWN, -L / 2, L / 2, "ceiling")
for L in (8, 4):
    with lib.asset(f"PostWainscot{L}", CAT, "Box", pivot="wall",
                   notes=f"Lobby oak wainscot {L} long x 4.8 tall x 0.3 deep: dark base (covers the wall baseboard), "
                         "rails, stiles every 2 (half stile at each end, so runs chain into full stiles), raised panels, "
                         "moulded cap rail. Wall pivot (centre of the back face): back on the plaster face, bottom at "
                         "the wall base, i.e. pivot 2.4 above the wall base.") as a:
        wainscot(a, L)

for L in (8, 16):
    with lib.asset(f"PostFoundation{L}", CAT, "Box",
                   notes=f"Granite foundation {L} long x {FOUND:g} tall x 1.4 (centred on the wall line, 0.2 proud of "
                         "the wall faces), rock-faced blocks 4 long, washed cap. For a raised civic floor: put the "
                         f"walls on it (wall base = grade + {FOUND:g}, floor finish + landing at grade + 2.0). Chain at "
                         "(L1 + L2) / 2; PostFoundationCorner on outside corners.") as a:
        foundation(a, L)
with lib.asset("PostFoundationCorner", CAT, "Box",
               notes="Granite corner block 1.44 x 1.44 x 1.8: pivot = the corner point of the two wall lines (no "
                     "offset); covers the notch where two PostFoundation runs meet.") as a:
    rb(a, "Block", (-0.72, -0.72, 0.0), (0.72, 0.72, FOUND), "granite_lt", bev=0.06)
with lib.asset("PostEntrySteps", CAT, PCD) as a:
    steps(a)
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    cy = (lo.y + hi.y) / 2
    a.rec["notes"] = (
        "Granite entrance steps 15 wide (13 between limestone-capped cheek walls): four 0.5 risers, treads 1.2 deep, "
        "4-deep landing at 2.0 = the floor finish of a building on PostFoundation (1.8) + 0.2. Brass handrails on "
        "posts each side, 3.0 above the nosings, level over the landing. Tread tops _CleanStep (pressure wash). "
        f"Pivot = bbox bottom centre; the landing's back edge is at pivot + Blender (0, {hi.y - cy:+.2f}, 0): put it "
        "against the wall's exterior face, i.e. steps pivot = entry wall pivot + Roblox local "
        f"(0, -{FOUND:g}, {-0.5 - (hi.y - cy):+.2f}) (grade).")
with lib.asset("PostEntryPediment", CAT, "Box", pivot="wall") as a:
    pediment(a)
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    zc = (hi.z - lo.z) / 2
    a.rec["notes"] = (
        f"Limestone pediment over the entrance, {hi.x - lo.x:.1f} wide x {hi.z - lo.z:.2f} tall x {hi.y - lo.y:.2f} "
        "deep: base cornice, recessed tympanum with a plain roundel (no emblem), raking cornices, apex block. Wall "
        "pivot (centre of the back face): back on the brick face (entry wall-local y -0.5), bottom on PostDoorEntry's "
        f"cornice (14.0): pivot at entry wall-local Blender (0, -0.5, {14.0 + zc:.2f}) = Roblox local "
        f"(0, {14.0 + zc:.2f}, -0.5).")

with lib.asset("PostRoofHip48x32", CAT, "Hull") as a:
    zr = hip_roof(a)
    a.rec["notes"] = (
        f"Hip roof for a {2 * FX:g} x {2 * FY:g} footprint (wall line to wall line), 6:12 slate courses (0.95 "
        f"exposure), ridge {2 * (FX - FY):g} long at {zr:.1f} above the wall top, eaves {EAVE:g} beyond the wall lines "
        "with a white boxed cornice: frieze plate on the wall tops, bed moulding, modillions every 2, soffit, fascia. "
        "Octagonal louvred cupola on a panelled base at the ridge centre, verdigris ogee dome, brass ball finial and "
        "weathervane (plain arrow). Pivot = bbox bottom centre = the footprint centre on the wall top (z 18 above "
        "the wall base); front = -Y = the 48-long street side. Hull collision.")
with lib.asset("PostRoofFlat48x32", CAT, "Box") as a:
    flat_roof(a)
    a.rec["notes"] = (
        f"Flat roof for the same {2 * FX:g} x {2 * FY:g} footprint: brick parapet (2 courses, 1.0 thick on the wall "
        "lines) with a mitred limestone coping to 2.48 above the wall top, membrane deck (0.4), dark flashing, roof "
        "hatch, two vent stacks, two scuppers through the back (+Y) parapet. Pivot = footprint centre on the wall top. "
        "Pressure wash: _CleanBrick, _CleanMortar.")

lib.finish()

print("PLACE_OFFSETS")
for name, (x, y, z, sill) in OFFSETS.items():
    print(f'\t{{ "{name}", Vector3.new({x:.2f}, {y:.2f}, {z:.2f}), {sill:g} }},')
