"""Cleaning-company HQ shell kit (category KitShop): Big Boy Cleaners HQ, a one-storey garage-style building.
Painted concrete block office wing, ribbed metal panel shop over a block base, overhead door bays, storefront,
dividing wall, bar joists + metal deck, flat roof, entrance canopy, dumpster enclosure.

Brief
- Seen from the car park (cream painted block, light grey ribbed panels, navy copings and trim, four big white
  overhead doors) and from inside the lobby / shop at standing height (avatar ~5).
- Scale: 1 ft = 1.5 studs, so every length is a multiple of 1.5. Exterior walls 1.5 thick, centred on the wall
  line (y = 0), exterior = -Y, pivot = wall line at the base, lengths wall line to wall line, chain at (L1 + L2) / 2.
- Office wall: block to 19.88, navy coping on top (top at 20) = 18 storey + 2 parapet.
  Shop wall: block base to 4.5 (6 courses), navy drip flashing, R-panel ribs every 1.5 to 31.88, coping to 32.
- Block: 1.5 x 0.75 face (12" x 6" at this scale, keeps the 2:1 look), 0.06 joints, running bond with the odd
  courses offset 0.75, anchored at each piece's -X end. Every piece length is a multiple of 1.5, so the bond carries
  across chained pieces with no seam. Blocks are shallow relief (0.04 proud of the joint plane), full chamfered
  relief up to 7.5, face + bottom chamfer above (never seen up close).
- Openings: steel door 4.5 x 9, entry 9 x 9, storefront sill 1.5 head 13.5 (full piece width, so storefront runs
  are any sum of the 4.5 / 9 / 12 / 24 pieces), overhead door 15 x 18 at a 21 bay pitch, divider door 9 x 9,
  view window 15 x 6 (sill 3.5).
- Silhouettes: navy-capped cream block box; tall grey ribbed shed with a row of white sectional doors between
  cream piers under a navy header band.
- Budgets: wall pieces <= ~3,500 (24 x 30 divider is the biggest), units <= 4,000, roof / small <= 1,500.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Asset, Library, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "shop_block": ("E4DCCB", 0.8, 0.0, "SmoothPlastic", 0),       # warm cream painted block
    "shop_block_jt": ("CBC1AC", 0.85, 0.0, "SmoothPlastic", 0),   # block joints / wall core / cut faces
    "shop_paint_in": ("ECE9E1", 0.8, 0.0, "SmoothPlastic", 0),    # interior paint
    "shop_panel": ("C6CBD0", 0.45, 0.3, "SmoothPlastic", 0),      # light grey ribbed metal panel
    "shop_navy": ("14233F", 0.45, 0.15, "SmoothPlastic", 0),      # brand navy trim / copings
    "shop_white": ("F6F5EF", 0.5, 0.0, "SmoothPlastic", 0),       # brand white door panels
    "shop_alu": ("B4B9BE", 0.3, 0.7, "SmoothPlastic", 0),         # clear anodised storefront aluminium
    "shop_joist": ("858C93", 0.55, 0.45, "SmoothPlastic", 0),     # primed steel joists
    "shop_deck": ("A9AFB4", 0.4, 0.6, "SmoothPlastic", 0),        # galvanised roof deck
    "shop_membrane": ("E1E3E0", 0.7, 0.0, "SmoothPlastic", 0),    # white-grey TPO roof membrane
    "shop_roofcore": ("8E9094", 0.9, 0.0, "SmoothPlastic", 0),    # roof slab edge / underside
    "shop_cap": ("C9C3B6", 0.85, 0.0, "SmoothPlastic", 0),        # precast enclosure cap
    "shop_soffit": ("E8EAEC", 0.5, 0.1, "SmoothPlastic", 0),      # canopy soffit panels
})

CAT = "KitShop"
PCD = "PreciseConvexDecomposition"


# ------------------------------------------------------------------ fuse kept parts that share a role
def fuse_kept(asset):
    groups = {}
    for ob in asset.parts:
        if ob["keep"]:
            groups.setdefault(ob.name.split(".")[0], []).append(ob)
    for name, obs in groups.items():
        sws = {o["swatch"] for o in obs}
        if len(sws) > 1:
            raise ValueError(f"kept role {name} mixes swatches {sws}")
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
    """Extrude a closed 2D profile from t0 to t1 along axis ((y, z) for x, (x, z) for y, (x, y) for z)."""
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


def hull(a, role, pts, swatch, keep=False):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    res = bmesh.ops.convex_hull(bm, input=vs, use_existing_faces=False)
    junk = list({v for v in res["geom_interior"] + res["geom_unused"] if isinstance(v, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(bm, geom=junk, context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=0.01, verts=bm.verts[:], edges=bm.edges[:])
    return a._finish(role, bm, swatch, keep=keep, sharp=12)


def slab_hole(a, role, outer, holes, y0, y1, sw, bev=0.02, keep=False):
    """Slab (x0, x1, z0, z1) in XZ, y0..y1 deep, with one rectangular through-hole, chamfered, one mesh."""
    bm = bmesh.new()
    x0, x1, z0, z1 = outer
    hx0, hx1, hz0, hz1 = holes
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
    if bev:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    return a._finish(role, bm, sw, keep=keep)


def rects_minus(x0, x1, z0, z1, holes):
    """Rectangle [x0,x1] x [z0,z1] minus holes (hx0, hx1, hz0, hz1) -> rectangles."""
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


def mirror_y(p):
    return Vector((p[0], -p[1], p[2]))


def corner_reflect(p):
    """Wall A runs along -X from the corner point with its exterior on -Y; wall B along +Y with its exterior on +X."""
    return Vector((-p[1], -p[0], p[2]))


# ------------------------------------------------------------------ painted block
BX, BZ, JX, JZ, INS = 1.5, 0.75, 0.06, 0.06, 0.035
FULL_BELOW = 7.5          # full chamfered relief below this height, face + bottom chamfer above


def relief(bm, xa, xb, za, zb, fl, yb, yf, lite, M):
    """One block relief from the joint plane yb out to the face yf. fl = (left, right, bottom, top) flags:
    'j' joint (chamfered side), 'c' cut at an opening (square side), 'o' continues into the next piece (no side)."""
    il, ir, ib, it = [INS if f == "j" else 0.0 for f in fl]
    c = M(((xa + xb) / 2, (yb + yf) / 2, (za + zb) / 2))
    b = [bm.verts.new(M(p)) for p in ((xa, yb, za), (xb, yb, za), (xb, yb, zb), (xa, yb, zb))]
    f = [bm.verts.new(M(p)) for p in ((xa + il, yf, za + ib), (xb - ir, yf, za + ib), (xb - ir, yf, zb - it),
                                      (xa + il, yf, zb - it))]

    def add(vs):
        fc = sum((v.co for v in vs), Vector()) / len(vs)
        oface(bm, vs, fc - c)
    add(f)
    if lite == 2 and fl[2] == "j":
        return
    if fl[2] != "o":
        add([b[0], b[1], f[1], f[0]])
    if lite and fl[2] == "j":
        return
    if fl[3] != "o":
        add([b[3], b[2], f[2], f[3]])
    if fl[0] != "o":
        add([b[0], b[3], f[3], f[0]])
    if fl[1] != "o":
        add([b[1], b[2], f[2], f[1]])


def block_face(bm, x0, x1, z0, zt, holes=(), yb=-0.71, yf=-0.75, M=None, full_below=FULL_BELOW, first=0,
               end_l="o", end_r="o", flat_above=99.0):
    """Running-bond block reliefs on one face, courses from z0 up to zt (last course cut by zt, open on top)."""
    M = M or (lambda p: Vector(p))
    n = int(math.ceil((zt - z0) / BZ - 1e-6))
    for c in range(n):
        za = z0 + c * BZ
        zb = min(za + BZ, zt)
        start = x0 + (BX / 2 if (c + first) % 2 else 0.0)
        js = [start + BX * k for k in range(int((x1 - x0) / BX) + 2)]
        js = [round(j, 6) for j in js if x0 - 1e-6 <= j <= x1 + 1e-6]
        cuts = sorted(set([round(x0, 6), round(x1, 6)] + js))
        for xa, xb in zip(cuts, cuts[1:]):
            if xb - xa < 1e-6:
                continue
            lf = "j" if xa in js else (end_l if abs(xa - x0) < 1e-6 else "o")
            rf = "j" if xb in js else (end_r if abs(xb - x1) < 1e-6 else "o")
            tf = "j" if za + BZ <= zt + 1e-6 else "o"
            bx0 = xa + (JX / 2 if lf == "j" else 0)
            bx1 = xb - (JX / 2 if rf == "j" else 0)
            bz0, bz1 = za + JZ / 2, zb - (JZ / 2 if tf == "j" else 0)
            for sa, sb, sza, szb in rects_minus(bx0, bx1, bz0, bz1, holes):
                fl = (lf if abs(sa - bx0) < 1e-6 else "c", rf if abs(sb - bx1) < 1e-6 else "c",
                      "j" if abs(sza - bz0) < 1e-6 else "c", tf if abs(szb - bz1) < 1e-6 else "c")
                if sb - sa > 0.04 and szb - sza > 0.04:
                    lite = 2 if za >= flat_above - 1e-6 else (1 if za >= full_below - 1e-6 else 0)
                    relief(bm, sa, sb, sza, szb, fl, yb, yf, lite, M)


# ------------------------------------------------------------------ wall sections
T = 0.75                  # half wall thickness (1.5 exterior walls)
Y_JT = -0.71              # block joint plane, exterior
Y_PAN, Y_RIB = -0.62, -0.75   # metal panel pan / rib crest
Y_IN = 0.72               # back of the interior paint skin
OFFICE_TOP, SHOP_TOP = 20.0, 32.0
BASE_TOP = 4.5            # block base of the shop walls (6 courses)
CAP_DROP = 0.12           # wall top sits this far under the coping top


def coping_prof(zt, half=T):
    """Navy U coping (y, z): exterior drip skirt on -Y, top washed 0.06 toward the roof (+Y)."""
    o, s, zw = half + 0.1, 0.42, zt - CAP_DROP
    return [(-o, zt - s), (-o, zt - 0.02), (-o + 0.02, zt), (o - 0.02, zt - 0.06), (o, zt - 0.08), (o, zt - s),
            (o - 0.07, zt - s), (o - 0.07, zw), (-o + 0.07, zw), (-o + 0.07, zt - s)]


def coping_solid(zt, half=T):
    o, s = half + 0.1, 0.42
    return [(-o, zt - s), (-o, zt - 0.02), (-o + 0.02, zt), (o - 0.02, zt - 0.06), (o, zt - 0.08), (o, zt - s)]


def drip_prof(z):
    """Navy base flashing between the block base and the panels (y, z)."""
    return [(-0.58, z - 0.08), (-0.88, z - 0.12), (-0.88, z - 0.04), (-0.78, z + 0.06), (-0.78, z + 0.38),
            (-0.58, z + 0.38)]


def coping(a, x0, x1, zt, holes=()):
    ext(a, "Coping", coping_prof(zt), x0, x1, "shop_navy")


def interior(a, x0, x1, zw, holes, role="Inside", y0=Y_IN, y1=T, sw="shop_paint_in"):
    for xa, xb, za, zb in rects_minus(x0, x1, 0, zw, holes):
        box(a, role, (xa, y0, za), (xb, y1, zb), sw, keep=True)


def block_wall(a, L, holes=(), zt=OFFICE_TOP):
    """Office exterior wall: painted block face (-Y), core, interior paint skin (_Inside), navy coping."""
    x0, x1 = -L / 2, L / 2
    zw = zt - CAP_DROP
    for xa, xb, za, zb in rects_minus(x0, x1, 0, zw, holes):
        box(a, "Core", (xa, Y_JT, za), (xb, Y_IN, zb), "shop_block_jt")
    bm = bmesh.new()
    block_face(bm, x0, x1, 0, zw, holes)
    a._finish("CleanBlock", bm, "shop_block", recalc=False)
    interior(a, x0, x1, zw, holes)
    for fa, fb, _za, _zb in rects_minus(x0, x1, zw - 0.5, zw, holes):
        coping(a, fa, fb, zt)


def panel_prof(xa, xb, x0):
    """R-panel cross-section (x, y) between xa and xb: ribs centred at x0 + 0.75 + 1.5k, closed at y -0.585."""
    pts = [(xa, None)]
    k0 = int(math.floor((xa - x0 - 0.75) / 1.5)) - 1
    for k in range(k0, k0 + int((xb - xa) / 1.5) + 4):
        xc = x0 + 0.75 + 1.5 * k
        for dx in (-0.22, -0.08, 0.08, 0.22):
            if xa + 1e-6 < xc + dx < xb - 1e-6:
                pts.append((xc + dx, None))
    pts.append((xb, None))

    def y_at(x):
        d = abs(((x - x0 - 0.75) + 0.75) % 1.5 - 0.75)
        if d <= 0.08:
            return Y_RIB
        if d >= 0.22:
            return Y_PAN
        return Y_RIB + (Y_PAN - Y_RIB) * (d - 0.08) / 0.14
    front = [(x, y_at(x)) for x, _ in pts]
    return front + [(xb, -0.585), (xa, -0.585)]


def metal_wall(a, L, holes=(), zt=SHOP_TOP, base_holes=None):
    """Shop exterior wall: block base to 4.5, navy drip flashing, R-panel to the coping, interior skin, coping."""
    x0, x1 = -L / 2, L / 2
    zw = zt - CAP_DROP
    base_holes = holes if base_holes is None else base_holes
    for xa, xb, za, zb in rects_minus(x0, x1, 0, BASE_TOP, base_holes):
        box(a, "Core", (xa, Y_JT, za), (xb, Y_IN, zb), "shop_block_jt")
    for xa, xb, za, zb in rects_minus(x0, x1, BASE_TOP, zw, holes):
        box(a, "Core", (xa, -0.60, za), (xb, Y_IN, zb), "shop_block_jt")
    bm = bmesh.new()
    block_face(bm, x0, x1, 0, BASE_TOP, base_holes)
    a._finish("CleanBlock", bm, "shop_block", recalc=False)
    for xa, xb, za, zb in rects_minus(x0, x1, BASE_TOP + 0.3, zw, holes):
        ext(a, "CleanPanel", panel_prof(xa, xb, x0), za, zb, "shop_panel", axis="z")
    for fa, fb, _za, _zb in rects_minus(x0, x1, BASE_TOP - 0.12, BASE_TOP + 0.38, holes):
        ext(a, "Flashing", drip_prof(BASE_TOP), fa, fb, "shop_navy")
    interior(a, x0, x1, zw, holes)
    coping(a, x0, x1, zt)


# ------------------------------------------------------------------ corners (pivot = the corner point)
def mitre_arms(a, role, prof, sw):
    """A profile (y, z) wrapped round the outside corner: arm along wall A (x 0 .. -y for y <= 0) and its
    reflection onto wall B; they meet on the diagonal."""
    clip = []
    n = len(prof)
    for i in range(n):
        p, q = prof[i], prof[(i + 1) % n]
        if p[0] <= 0:
            clip.append(p)
        if (p[0] < 0 < q[0]) or (q[0] < 0 < p[0]):
            t = -p[0] / (q[0] - p[0])
            clip.append((0.0, p[1] + t * (q[1] - p[1])))
    arm = [(0.0, y, z) for y, z in clip] + [(-y, y, z) for y, z in clip]
    hull(a, role, arm, sw)
    hull(a, role, [tuple(corner_reflect(p)) for p in arm], sw)


def notch_blocks(a, z0, zt):
    """Fill the outside notch (x 0..0.75, y -0.75..0) with core and block reliefs on both faces."""
    box(a, "Core", (0, -0.71, z0), (0.71, 0, zt), "shop_block_jt")
    bm = bmesh.new()
    block_face(bm, 0, 0.75, z0, zt, end_l="o", end_r="o")
    block_face(bm, 0, 0.75, z0, zt, M=corner_reflect, end_l="o", end_r="o")
    a._finish("CleanBlock", bm, "shop_block", recalc=False)


def block_corner(a, zt=OFFICE_TOP, store=False):
    zw = zt - CAP_DROP
    if store:
        notch_blocks(a, 0, 1.5)
        notch_blocks(a, 13.5, zw)
        # aluminium corner post filling the corner column between sill and head
        box(a, "Post", (0, -0.75, 1.5), (0.75, 0, 13.5), "shop_alu")
        rb(a, "Post", (-0.25, -0.95, 1.52), (0.95, -0.74, 13.48), "shop_alu", bev=0.03)
        rb(a, "Post", (0.74, -0.95, 1.52), (0.95, 0.25, 13.48), "shop_alu", bev=0.03)
        # sill flashing wrap
        mitre_arms(a, "Sill", [(-0.95, 1.38), (-0.95, 1.5), (0.0, 1.58), (0.0, 1.38)], "shop_alu")
    else:
        notch_blocks(a, 0, zw)
    mitre_arms(a, "Coping", coping_solid(zt), "shop_navy")


def metal_corner(a, zt=SHOP_TOP):
    zw = zt - CAP_DROP
    notch_blocks(a, 0, BASE_TOP)
    box(a, "Core", (0, -0.60, BASE_TOP), (0.60, 0, zw), "shop_block_jt")
    mitre_arms(a, "Flashing", drip_prof(BASE_TOP), "shop_navy")
    # outside corner trim, legs lapping 0.45 onto each wall's panels
    rb(a, "CornerTrim", (-0.45, -0.81, BASE_TOP + 0.3), (0.81, -0.76, zw - 0.2), "shop_navy", bev=0.015)
    rb(a, "CornerTrim", (0.76, -0.81, BASE_TOP + 0.3), (0.81, 0.45, zw - 0.2), "shop_navy", bev=0.015)
    mitre_arms(a, "Coping", coping_solid(zt), "shop_navy")


# ------------------------------------------------------------------ door trim in wall pieces
def door_trim(a, w, h, sw="shop_navy", t=0.32):
    """Hollow-metal style casings round a bare w x h opening on both faces (outside the hole) and reveal liners
    only in the outer 0.22 of the depth, so a 1.0-deep door frame fits centred on the wall line."""
    hw = w / 2
    for s in (-1, 1):
        ya, yb = sorted((s * (T - 0.01), s * (T + 0.05)))
        for sx in (-1, 1):
            xa, xb = sorted((sx * hw, sx * (hw + t)))
            rb(a, "Casing", (xa, ya, 0), (xb, yb, h + t), sw, bev=0.015)
        rb(a, "Casing", (-hw, ya, h), (hw, yb, h + t), sw, bev=0.015)
        ya, yb = sorted((s * 0.53, s * T))
        for sx in (-1, 1):
            xa, xb = sorted((sx * hw, sx * (hw - 0.05)))
            box(a, "Liner", (xa, ya, 0), (xb, yb, h), sw)
        box(a, "Liner", (-hw, ya, h - 0.05), (hw, yb, h), sw)


# ------------------------------------------------------------------ opening units: notes
OFFSETS = {}


def opening_note(a, sill):
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    d = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
    rx, ry, rz = -d.x + 0.0, d.z, d.y
    OFFSETS[a.name] = (rx, ry, rz, sill)
    return (f"Opening pivot (bottom centre of the opening, on the wall line) = asset pivot + Blender "
            f"({d.x:+.2f}, {d.y:+.2f}, {d.z:+.2f}) = Roblox model-local ({rx:+.2f}, {ry:+.2f}, {rz:+.2f}); "
            f"i.e. place the unit at the wall pivot (raised by the sill {sill:g}) shifted by "
            f"Roblox local ({-rx:+.2f}, {-ry:+.2f}, {-rz:+.2f}).")


def leaf_note(name, parts, hx, hy, cy):
    return (f"parts {', '.join(name + '_' + p for p in parts)}: hinge axis at Roblox local X {-hx:+.2f}, "
            f"Z {hy - cy:+.2f} (vertical)")


# ------------------------------------------------------------------ storefront / entry units
LINER = 0.06


def reveal_liner(a, L, Hh, sill=True):
    """Aluminium subframe lining the whole 1.5 depth of the opening (jambs, head) + sloped sill with drip."""
    hw = L / 2
    for s in (-1, 1):
        xa, xb = sorted((s * hw, s * (hw - LINER)))
        box(a, "Liner", (xa, -T, 0.08 if sill else 0.0), (xb, T, Hh), "shop_alu")
    box(a, "Liner", (-hw + LINER, -T, Hh - LINER), (hw - LINER, T, Hh), "shop_alu")
    if sill:
        ext(a, "Liner", [(T, -0.01), (T, 0.08), (-0.45, 0.08), (-0.95, -0.02), (-0.95, -0.14), (-0.9, -0.14),
                         (-0.9, -0.06), (-T, -0.01)], -hw, hw, "shop_alu")


def storefront(a, L):
    Hh = 12.0
    hw = L / 2 - LINER
    reveal_liner(a, L, Hh)
    n = max(1, int(round(L / 4.5)))
    fy0, fy1, fw = -0.45, 0.11, 0.3
    zb0, zb1 = 0.08, 0.53          # bottom rail
    zh0 = Hh - LINER - fw          # head
    zt0, zt1 = 7.35, 7.65          # transom (lines up with the entry door head at 9 above the floor)
    xs = [-hw + (2 * hw) * i / n for i in range(n + 1)]
    for i, x in enumerate(xs):
        xa = x if i == 0 else (x - fw if i == n else x - fw / 2)
        xb = xa + fw
        rb(a, "Frame", (xa, fy0, zb0), (xb, fy1, Hh - LINER), "shop_alu", bev=0.02)
        if 0 < i < n:   # pressure cap on the outside of the intermediate mullions
            rb(a, "Frame", (x - 0.11, fy0 - 0.09, zb1), (x + 0.11, fy0 + 0.01, zh0), "shop_alu", bev=0.02)
    rb(a, "Frame", (-hw + fw, fy0, zb0), (hw - fw, fy1, zb1), "shop_alu", bev=0.02)
    rb(a, "Frame", (-hw + fw, fy0, zh0), (hw - fw, fy1, Hh - LINER), "shop_alu", bev=0.02)
    for i in range(n):
        xa = xs[i] + (fw if i == 0 else fw / 2)
        xb = xs[i + 1] - (fw if i == n - 1 else fw / 2)
        rb(a, "Frame", (xa, fy0, zt0), (xb, fy1, zt1), "shop_alu", bev=0.02)
        for r, (za, zb) in enumerate(((zb1, zt0), (zt1, zh0))):
            rb(a, f"CleanGlass{i + 1}{'AB'[r]}", (xa - 0.05, -0.2, za - 0.05), (xb + 0.05, -0.14, zb + 0.05),
               "glass", bev=0.005, keep=True)


def entry_doors(a):
    """9 x 9 aluminium and glass pair: wide stiles, push bars inside, offset pulls outside, threshold."""
    W, Hh = 9.0, 9.0
    hw = W / 2
    reveal_liner(a, W, Hh, sill=False)
    rb(a, "Threshold", (-hw + LINER, -0.9, 0.0), (hw - LINER, T, 0.06), "shop_alu", bev=0.02)
    fw, fy0, fy1 = 0.35, -0.35, 0.21
    jx = hw - LINER - fw
    for s in (-1, 1):
        xa, xb = sorted((s * (hw - LINER), s * jx))
        rb(a, "Frame", (xa, fy0, 0.06), (xb, fy1, Hh - LINER), "shop_alu", bev=0.02)
    zt = Hh - LINER - 0.45
    rb(a, "Frame", (-jx, fy0, zt), (jx, fy1, Hh - LINER), "shop_alu", bev=0.02)
    # stops
    for s in (-1, 1):
        xa, xb = sorted((s * jx, s * (jx - 0.08)))
        box(a, "Frame", (xa, 0.0, 0.06), (xb, fy1, zt), "shop_alu")
    box(a, "Frame", (-jx, 0.0, zt - 0.08), (jx, fy1, zt), "shop_alu")
    ya, yb = -0.25, -0.03
    z0, z1 = 0.1, zt - 0.04
    for S, xa, xb, hinge in (("L", -jx + 0.03, -0.03, -jx), ("R", 0.03, jx - 0.03, jx)):
        lf = f"Leaf{S}"
        hole = (xa + 0.6, xb - 0.6, z0 + 1.2, z1 - 0.6)
        slab_hole(a, lf, (xa, xb, z0, z1), hole, ya, yb, "shop_alu", bev=0.025, keep=True)
        hx0, hx1, hz0, hz1 = hole
        rb(a, f"CleanGlass{S}", (hx0 - 0.03, -0.16, hz0 - 0.03), (hx1 + 0.03, -0.12, hz1 + 0.03), "glass",
           bev=0.005, keep=True)
        for yface, s in ((ya, -1), (yb, 1)):   # glazing beads
            y2, y3 = sorted((yface, yface + s * 0.04))
            slab_hole(a, lf, (hx0 - 0.07, hx1 + 0.07, hz0 - 0.07, hz1 + 0.07), (hx0, hx1, hz0, hz1), y2, y3,
                      "shop_alu", bev=0.012, keep=True)
        # push bar inside (+Y)
        yp = yb + 0.28
        a.tube(lf, (xa + 0.3, yp, 3.6), (xb - 0.3, yp, 3.6), 0.06, 0.06, "shop_alu", seg=10, cap_round=0.8,
               keep=True)
        for x in (xa + 0.3, xb - 0.3):
            a.tube(lf, (x, yb - 0.02, 3.6), (x, yp, 3.6), 0.04, 0.04, "shop_alu", seg=8, keep=True)
        # offset pull outside (-Y) near the meeting stile
        xl = xb - 0.3 if S == "L" else xa + 0.3
        yq = ya - 0.3
        a.tube(lf, (xl, yq, 2.6), (xl, yq, 5.6), 0.06, 0.06, "shop_alu", seg=10, cap_round=0.8, keep=True)
        for z in (2.9, 5.3):
            a.tube(lf, (xl, ya + 0.02, z), (xl, yq, z), 0.04, 0.04, "shop_alu", seg=8, keep=True)
        # pivots top and bottom (static, in the frame)
        xa, xb = sorted((hinge, hinge + (0.3 if S == "L" else -0.3)))
        rb(a, "Pivot", (xa, -0.22, 0.06), (xb, -0.06, 0.1), "steel_dk", bev=0.01)
    return jx


# ------------------------------------------------------------------ overhead door bay
BAY, OW, OH = 21.0, 15.0, 18.0
JL = 0.08                 # jamb liner thickness


def bay_wall(a):
    L = BAY
    x0, x1 = -L / 2, L / 2
    zt, zw = SHOP_TOP, SHOP_TOP - CAP_DROP
    hx, hz = OW / 2 + JL, OH + JL
    hole = [(-hx, hx, -0.01, hz)]
    HDR0, HDR1 = 17.95, 19.6
    # piers: painted block full height to the header
    for xa, xb, za, zb in rects_minus(x0, x1, 0, 18.0, hole):
        box(a, "Core", (xa, Y_JT, za), (xb, Y_IN, zb), "shop_block_jt")
    for xa, xb, za, zb in rects_minus(x0, x1, 18.0, zw, hole):
        box(a, "Core", (xa, -0.60, za), (xb, Y_IN, zb), "shop_block_jt")
    bm = bmesh.new()
    block_face(bm, x0, x1, 0, 18.0, hole + [(-hx, hx, 0, 18.0)])
    a._finish("CleanBlock", bm, "shop_block", recalc=False)
    # navy steel header band across the bay, drip on top, panels above
    rb(a, "Header", (x0, -0.86, HDR0), (x1, -0.60, HDR1), "shop_navy", bev=0.03)
    ext(a, "Header", drip_prof(HDR1 + 0.1), x0, x1, "shop_navy")
    ext(a, "CleanPanel", panel_prof(x0, x1, x0), HDR1 + 0.3, zw, "shop_panel", axis="z")
    interior(a, x0, x1, zw, hole)
    coping(a, x0, x1, zt)
    # steel jamb liners + head liner (clear opening exactly 15 x 18), exterior jamb angles
    for s in (-1, 1):
        xa, xb = sorted((s * hx, s * (hx - JL)))
        box(a, "Jamb", (xa, -T, 0), (xb, T, hz), "steel_dk")
        xa, xb = sorted((s * (hx - JL), s * (hx + 0.38)))
        rb(a, "Jamb", (xa, -0.81, 0), (xb, -0.745, HDR0 + 0.02), "steel_dk", bev=0.012)
    box(a, "Jamb", (-hx, -T, OH), (hx, T, hz), "steel_dk")


def overhead_door(a):
    """Sectional door leaf (moving, all parts Door*) behind the opening on the shop side, and static vertical
    tracks with jamb angles. Built in opening space: origin = bottom centre of the 15 x 18 opening on the wall line."""
    lx = OW / 2 + 0.25            # leaf laps 0.25 behind each jamb
    ly0, ly1 = 0.80, 1.05
    z0, z1 = 0.10, OH + 0.25
    nsec = 6
    sh = (z1 - z0) / nsec
    WIN = 4
    lites = []
    for k in range(nsec):
        za, zb = z0 + k * sh, z0 + (k + 1) * sh
        if k == WIN:
            nl = 6
            pitch = 2 * (lx - 0.35) / nl
            for i in range(nl):
                xc = -lx + 0.35 + pitch * (i + 0.5)
                lites.append((xc - 0.95, xc + 0.95, za + 1.0, za + 2.05))
            for xa, xb, sza, szb in rects_minus(-lx, lx, za, zb, lites):
                box(a, "Door", (xa, ly0, sza), (xb, ly1, szb), "shop_white", keep=True)
        else:
            rb(a, "Door", (-lx, ly0, za), (lx, ly1, zb), "shop_white", bev=0.05, keep=True)
            for f in (0.36, 0.64):   # embossed ribs
                zr = za + sh * f
                rb(a, "Door", (-lx + 0.3, ly0 - 0.025, zr - 0.05), (lx - 0.3, ly0 + 0.01, zr + 0.05), "shop_white",
                   bev=0.015, keep=True)
        if k >= 3:   # strut on the inside
            zs = za + sh * 0.5
            rb(a, "Door", (-lx + 0.2, ly1 - 0.01, zs - 0.12), (lx - 0.2, ly1 + 0.14, zs + 0.12), "shop_white",
               bev=0.02, keep=True)
    for hx0, hx1, hz0, hz1 in lites:
        slab_hole(a, "DoorTrim", (hx0 - 0.14, hx1 + 0.14, hz0 - 0.14, hz1 + 0.14), (hx0, hx1, hz0, hz1),
                  ly0 - 0.06, ly0 + 0.01, "shop_navy", bev=0.015, keep=True)
        slab_hole(a, "Door", (hx0 - 0.1, hx1 + 0.1, hz0 - 0.1, hz1 + 0.1), (hx0, hx1, hz0, hz1),
                  ly1 - 0.01, ly1 + 0.05, "shop_white", bev=0.012, keep=True)
        rb(a, "DoorGlass", (hx0 - 0.03, 0.9, hz0 - 0.03), (hx1 + 0.03, 0.95, hz1 + 0.03), "glass", bev=0.005,
           keep=True)
    # navy bottom retainer, rubber seal, lift handle
    rb(a, "DoorTrim", (-lx, ly0 - 0.03, z0), (lx, ly1 + 0.03, z0 + 0.22), "shop_navy", bev=0.02, keep=True)
    rb(a, "DoorSeal", (-lx + 0.02, 0.84, 0.0), (lx - 0.02, 1.01, z0 + 0.04), "rubber", bev=0.03, keep=True)
    yh = ly0 - 0.22
    a.tube("DoorTrim", (-0.5, yh, 1.6), (0.5, yh, 1.6), 0.055, 0.055, "shop_navy", seg=10, cap_round=0.8, keep=True)
    for x in (-0.4, 0.4):
        a.tube("DoorTrim", (x, ly0 + 0.01, 1.6), (x, yh, 1.6), 0.04, 0.04, "shop_navy", seg=8, keep=True)
    # hinges and rollers at every section joint (rollers sit on the track's front flange)
    tx0, tx1 = lx + 0.1, lx + 0.46       # track channel x
    ty0, ty1 = 0.84, 1.30
    yw = ty0 + 0.05 + 0.15
    for k in range(nsec + 1):
        zj = min(max(z0 + k * sh, z0 + 0.3), z1 - 0.3)
        for x in (-4.0, 0.0, 4.0):
            box(a, "Door", (x - 0.2, ly1 - 0.01, zj - 0.25), (x + 0.2, ly1 + 0.05, zj + 0.25), "shop_white",
                keep=True)
        for s in (-1, 1):
            xa, xb = sorted((s * (lx - 0.45), s * (lx - 0.05)))
            box(a, "Door", (xa, ly1 - 0.01, zj - 0.3), (xb, yw + 0.02, zj + 0.3), "shop_white", keep=True)
            a.tube("Door", (s * (lx - 0.25), yw, zj), (s * (tx0 + 0.18), yw, zj), 0.04, 0.04, "shop_white", seg=6,
                   keep=True)
            a.lathe("Door", [(0, -0.05), (0.16, -0.05), (0.16, 0.05), (0, 0.05)], "shop_white", seg=8,
                    loc=(s * (tx0 + 0.13), yw, zj), rot=(0, math.pi / 2, 0), keep=True)
    # static tracks: C channel opening toward the door, jamb angle bolted to the wall's inside face
    top = 26.6
    for s in (-1, 1):
        xa, xb = sorted((s * tx0, s * tx1))
        xw0, xw1 = sorted((s * (tx1 - 0.06), s * tx1))
        box(a, "Track", (xw0, ty0, 0), (xw1, ty1, top), "steel")
        box(a, "Track", (xa, ty0, 0), (xb, ty0 + 0.05, top), "steel")
        box(a, "Track", (xa, ty1 - 0.05, 0), (xb, ty1, top), "steel")
        xa, xb = sorted((s * (tx1 - 0.01), s * (tx1 + 0.05)))
        box(a, "Track", (xa, T - 0.01, 0), (xb, ty1, top), "steel")
        xa, xb = sorted((s * (tx1 - 0.01), s * (tx1 + 0.75)))
        box(a, "Track", (xa, T - 0.01, 0), (xb, T + 0.05, top), "steel")
        for zb in [1.0 + 4.5 * i for i in range(6)]:
            xa, xb = sorted((s * (tx1 + 0.05), s * (tx1 + 0.7)))
            rb(a, "Bolt", (xa, T + 0.04, zb), (xb, T + 0.09, zb + 0.2), "steel_dk", bev=0.01)
        # floor anchor plate and top cap
        xa, xb = sorted((s * (tx0 - 0.05), s * (tx1 + 0.8)))
        rb(a, "Anchor", (xa, T - 0.01, 0), (xb, ty1 + 0.1, 0.06), "steel_dk", bev=0.01)
        rb(a, "Anchor", (xa, T - 0.01, top), (xb, ty1 + 0.1, top + 0.06), "steel_dk", bev=0.01)
    return z1


# ------------------------------------------------------------------ dividing wall (1.0 thick, interior)
DH = 0.5


def div_wall(a, L, holes=(), h=30.0):
    x0, x1 = -L / 2, L / 2
    for xa, xb, za, zb in rects_minus(x0, x1, 0, h, holes):
        box(a, "Core", (xa, -0.46, za), (xb, 0.46, zb), "shop_block_jt")
    for role, M in (("PaintFront", None), ("PaintBack", mirror_y)):
        bm = bmesh.new()
        block_face(bm, x0, x1, 0, h, holes, yb=-0.46, yf=-0.5, M=M, full_below=0.0)
        a._finish(role, bm, "shop_paint_in", recalc=False, keep=True)


def int_frame(a, w, h, sill=0.0, t=0.3):
    """Navy hollow-metal frame for an opening in the 1.0 wall: jambs/head through the depth, casings lapping
    0.3 onto both faces. Built in opening space (z 0 = sill)."""
    hw = w / 2
    for s in (-1, 1):
        xa, xb = sorted((s * hw, s * (hw - t)))
        rb(a, "Frame", (xa, -DH, 0), (xb, DH, h), "shop_navy", bev=0.015)
    rb(a, "Frame", (-hw + t, -DH, h - t), (hw - t, DH, h), "shop_navy", bev=0.015)
    if sill:
        rb(a, "Frame", (-hw + t, -DH, 0), (hw - t, DH, t), "shop_navy", bev=0.015)
    zb = 0 if sill == 0 else -t
    for s in (-1, 1):
        ya, yb = sorted((s * (DH - 0.01), s * (DH + 0.06)))
        for sx in (-1, 1):
            xa, xb = sorted((sx * (hw - 0.02), sx * (hw + t)))
            rb(a, "Frame", (xa, ya, zb), (xb, yb, h + t), "shop_navy", bev=0.015)
        rb(a, "Frame", (-hw - 0.02, ya, h - 0.02), (hw + 0.02, yb, h + t), "shop_navy", bev=0.015)
        if sill:
            rb(a, "Frame", (-hw - 0.02, ya, -t), (hw + 0.02, yb, 0.02), "shop_navy", bev=0.015)


def int_doors(a):
    W, Hh, t = 9.0, 9.0, 0.3
    int_frame(a, W, Hh, t=t)
    jx = W / 2 - t
    zt = Hh - t
    for s in (-1, 1):   # stops
        xa, xb = sorted((s * jx, s * (jx - 0.07)))
        box(a, "Frame", (xa, -0.06, 0), (xb, DH - 0.02, zt), "shop_navy")
    box(a, "Frame", (-jx, -0.06, zt - 0.07), (jx, DH - 0.02, zt), "shop_navy")
    ya, yb = -0.29, -0.07
    z0, z1 = 0.06, zt - 0.03
    for S, xa, xb in (("L", -jx + 0.03, -0.03), ("R", 0.03, jx - 0.03)):
        lf, hw_, gl = f"Leaf{S}", f"Leaf{S}Hw", f"CleanGlass{S}"
        xl = xb - 0.9 if S == "L" else xa + 0.9      # vision panel near the meeting stile
        hole = (xl - 0.35, xl + 0.35, 4.6, 7.4)
        slab_hole(a, lf, (xa, xb, z0, z1), hole, ya, yb, "shop_white", bev=0.025, keep=True)
        hx0, hx1, hz0, hz1 = hole
        rb(a, gl, (hx0 - 0.03, -0.2, hz0 - 0.03), (hx1 + 0.03, -0.16, hz1 + 0.03), "glass", bev=0.005, keep=True)
        for yface, s in ((ya, -1), (yb, 1)):
            y2, y3 = sorted((yface - s * 0.01, yface + s * 0.05))
            slab_hole(a, lf, (hx0 - 0.1, hx1 + 0.1, hz0 - 0.1, hz1 + 0.1), (hx0, hx1, hz0, hz1), y2, y3,
                      "shop_white", bev=0.012, keep=True)
            y4, y5 = sorted((yface - s * 0.005, yface + s * 0.025))
            rb(a, hw_, (xa + 0.08, y4, z0 + 0.04), (xb - 0.08, y5, 1.0), "steel", bev=0.008, keep=True)
            # lever on a rose
            xr = xb - 0.35 if S == "L" else xa + 0.35
            yr = yface + s * 0.08
            a.tube(hw_, (xr, yface, 3.6), (xr, yr, 3.6), 0.12, 0.12, "steel", seg=12, keep=True)
            d = -1 if S == "L" else 1
            a.tube(hw_, (xr, yr + s * 0.02, 3.6), (xr + d * 0.7, yr + s * 0.02, 3.6), 0.05, 0.05, "steel", seg=8,
                   cap_round=0.8, keep=True)
        for z in (0.9, 4.3, 7.6):   # hinges (static, on the frame)
            hx = -jx if S == "L" else jx
            a.tube("Hinge", (hx, ya - 0.03, z), (hx, ya - 0.03, z + 0.5), 0.06, 0.06, "steel", seg=8)
    return jx, ya


def view_window(a):
    W, Hh, t = 15.0, 6.0, 0.3
    int_frame(a, W, Hh, sill=0.3, t=t)
    hw = W / 2 - t
    rb(a, "Frame", (-0.15, -DH, t), (0.15, DH, Hh - t), "shop_navy", bev=0.015)
    for i, (xa, xb) in enumerate(((-hw, -0.15), (0.15, hw))):
        rb(a, f"CleanGlass{i + 1}", (xa - 0.04, -0.03, t - 0.04), (xb + 0.04, 0.03, Hh - t + 0.04), "glass",
           bev=0.005, keep=True)
        for s in (-1, 1):   # glazing stops both sides
            ya, yb = sorted((s * 0.03, s * 0.12))
            slab_hole(a, "Frame", (xa, xb, t, Hh - t), (xa + 0.1, xb - 0.1, t + 0.1, Hh - t - 0.1), ya, yb,
                      "shop_navy", bev=0.01)


# ------------------------------------------------------------------ roof
def bar_joist(a, L=57.0):
    hl = L / 2
    for s in (-1, 1):
        top = [(0.03, 1.55), (0.1, 1.55), (0.1, 1.94), (0.33, 1.94), (0.33, 2.0), (0.03, 2.0)]
        bot = [(0.03, 0.0), (0.3, 0.0), (0.3, 0.06), (0.09, 0.06), (0.09, 0.4), (0.03, 0.4)]
        for prof, x0, x1 in ((top, -hl, hl), (bot, -hl + 1.5, hl - 1.5)):
            ext(a, "Chord", [(s * y, z) for y, z in (prof if s > 0 else prof[::-1])], x0, x1, "shop_joist")
    # web: zigzag of round bars between the chord angles
    xb0 = -hl + 1.5
    nb = int(round((L - 3.0) / 2.0))
    pts = [(-hl + 0.6, 1.8)]
    for i in range(nb + 1):
        pts.append((xb0 + 2.0 * i, 0.2))
        if i < nb:
            pts.append((xb0 + 2.0 * i + 1.0, 1.8))
    pts.append((hl - 0.6, 1.8))
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        a.tube("Web", (xa, 0, za), (xb, 0, zb), 0.065, 0.065, "shop_joist", seg=6)
    # bearing seats (shoes) at both ends
    for s in (-1, 1):
        xa, xb = sorted((s * (hl - 1.0), s * hl))
        rb(a, "Seat", (xa, -0.36, 1.5), (xb, 0.36, 1.56), "shop_joist", bev=0.01)
        for sy in (-1, 1):
            ya, yb = sorted((sy * 0.03, sy * 0.09))
            box(a, "Seat", (xa, ya, 1.5), (xb, yb, 1.6), "shop_joist")


def roof_deck(a, LX=21.0, LY=12.0):
    """Type B deck: flutes every 0.75 along Y, ribs running along X, 0.19 deep, 0.025 sheet."""
    n = int(round(LY / 0.75))
    top = []
    for i in range(n):
        y0 = -LY / 2 + 0.75 * i
        for dy, z in ((0.0, 0.19), (0.22, 0.19), (0.30, 0.025), (0.45, 0.025), (0.53, 0.19)):
            top.append((y0 + dy, z))
    top.append((LY / 2, 0.19))
    bot = [(y, z - 0.025) for y, z in top]
    ext(a, "Deck", top[::-1] + bot, -LX / 2, LX / 2, "shop_deck")


def roof_slab(a, N=12.0):
    h = N / 2
    box(a, "Slab", (-h, -h, 0), (h, h, 0.95), "shop_roofcore")
    box(a, "Membrane", (-h, -h, 0.95), (h, h, 1.0), "shop_membrane")
    for x in (-3.0, 3.0):
        rb(a, "Membrane", (x - 0.15, -h, 0.99), (x + 0.15, h, 1.02), "shop_membrane", bev=0.008)


def roof_drain(a):
    a.lathe("Flange", [(0, 0), (1.15, 0), (1.15, 0.03), (1.05, 0.06), (0, 0.06)], "blk_metal", seg=20)
    a.lathe("Flange", [(0, 0.05), (0.78, 0.05), (0.78, 0.16), (0.7, 0.2), (0, 0.2)], "blk_metal", seg=20)
    a.lathe("Sump", [(0, 0.19), (0.58, 0.19), (0.58, 0.21), (0, 0.21)], "rubber", seg=16)
    nr = 10
    for i in range(nr):
        t = math.tau * i / nr
        c, s = math.cos(t), math.sin(t)
        p0 = (0.6 * c, 0.6 * s, 0.18)
        p1 = (0.6 * c, 0.6 * s, 0.55)
        p2 = (0.22 * c, 0.22 * s, 0.82)
        a.tube("Dome", p0, p1, 0.04, 0.04, "blk_metal", seg=6)
        a.tube("Dome", p1, p2, 0.04, 0.04, "blk_metal", seg=6)
    a.lathe("Dome", [(0.62, 0.17), (0.62, 0.24), (0.55, 0.24), (0.55, 0.17)], "blk_metal", seg=20, closed=True)
    a.lathe("Dome", [(0.64, 0.5), (0.64, 0.56), (0.56, 0.56), (0.56, 0.5)], "blk_metal", seg=20, closed=True)
    a.lathe("Dome", [(0, 0.78), (0.28, 0.78), (0.26, 0.84), (0.15, 0.88), (0, 0.89)], "blk_metal", seg=16)


# ------------------------------------------------------------------ canopy
def canopy(a):
    W, D, H = 15.0, 6.0, 1.0
    hw = W / 2
    rb(a, "Fascia", (-hw, -D, 0), (hw, -D + 0.22, H), "shop_navy", bev=0.03)
    for s in (-1, 1):
        xa, xb = sorted((s * hw, s * (hw - 0.22)))
        rb(a, "Fascia", (xa, -D + 0.1, 0), (xb, -0.02, H), "shop_navy", bev=0.03)
    rb(a, "Fascia", (-hw + 0.1, -0.3, 0.05), (hw - 0.1, 0.0, H), "shop_navy", bev=0.02)   # wall ledger
    rb(a, "Fascia", (-hw - 0.04, -D - 0.04, H - 0.04), (hw + 0.04, -D + 0.3, H + 0.06), "shop_navy", bev=0.02)
    for s in (-1, 1):
        xa, xb = sorted((s * (hw + 0.04), s * (hw - 0.3)))
        rb(a, "Fascia", (xa, -D + 0.25, H - 0.04), (xb, -0.02, H + 0.06), "shop_navy", bev=0.02)
    # membrane roof inside the fascia, sloped toward the wall
    hull(a, "Roof", [(x, y, z) for x in (-hw + 0.2, hw - 0.2) for y, z in
                     ((-D + 0.2, 0.92), (-0.28, 0.82), (-0.28, 0.6), (-D + 0.2, 0.6))], "shop_membrane")
    # soffit planks with V joints, two downlights
    np_ = 10
    pw = (W - 0.44) / np_
    for i in range(np_):
        xa = -hw + 0.22 + pw * i
        rb(a, "Soffit", (xa, -D + 0.22, 0.12), (xa + pw, -0.3, 0.22), "shop_soffit", bev=0.025)
    for x in (-3.75, 3.75):
        a.lathe("Lamp", [(0, 0.07), (0.3, 0.07), (0.34, 0.1), (0.34, 0.14), (0, 0.14)], "shop_soffit", seg=16,
                loc=(x, -3.0, 0.0))
        a.lathe("Bulb", [(0, 0.09), (0.24, 0.09), (0.24, 0.13), (0, 0.13)], "bulb", seg=16, loc=(x, -3.0, 0.0))
    a.light("Bulb", "PointLight", brightness=0.5, range_=14, color="FFE9C8")
    # tie rods: lug on the fascia top, clevis plate on the wall
    for x in (-6.0, 6.0):
        p0, p1 = Vector((x, -D + 0.4, H + 0.15)), Vector((x, -0.12, H + 4.0))
        a.tube("Rod", p0, p1, 0.07, 0.07, "shop_navy", seg=8)
        rb(a, "Rod", (x - 0.05, -D + 0.2, H + 0.04), (x + 0.05, -D + 0.6, H + 0.3), "shop_navy", bev=0.01)
        rb(a, "Rod", (x - 0.3, -0.07, H + 3.6), (x + 0.3, 0.0, H + 4.4), "shop_navy", bev=0.015)
        rb(a, "Rod", (x - 0.05, -0.3, H + 3.85), (x + 0.05, -0.05, H + 4.15), "shop_navy", bev=0.01)


# ------------------------------------------------------------------ dumpster enclosure
def enclosure_wall(a, L):
    x0, x1 = -L / 2, L / 2
    zt = 5.25
    box(a, "Core", (x0, -0.46, 0), (x1, 0.46, zt + 0.02), "shop_block")
    for role, M in (("CleanBlock", None), ("CleanBlockBack", mirror_y)):
        bm = bmesh.new()
        block_face(bm, x0, x1, 0, zt, yb=-0.46, yf=-0.5, M=M)
        a._finish(role, bm, "shop_block", recalc=False)
    ext(a, "Cap", [(-0.6, zt), (0.6, zt), (0.6, zt + 0.55), (0.5, zt + 0.72), (0.0, zt + 0.75),
                   (-0.5, zt + 0.72), (-0.6, zt + 0.55)], x0, x1, "shop_cap")
    for s in (-1, 1):   # drip grooves under the cap overhang
        ya, yb = sorted((s * 0.5, s * 0.54))
        box(a, "Cap", (x0, ya, zt - 0.02), (x1, yb, zt + 0.01), "shop_block_jt")


def enclosure_gate(a):
    """Slatted steel leaf (one kept part, Gate) hung on a static galvanised post at -X."""
    px = -3.0
    rb(a, "Post", (px - 0.2, -0.2, 0), (px + 0.2, 0.2, 6.4), "steel", bev=0.03)
    rb(a, "Post", (px - 0.26, -0.26, 6.4), (px + 0.26, 0.26, 6.5), "steel", bev=0.03)
    hx = px + 0.28            # hinge axis
    x0, x1, z0, z1 = px + 0.35, 3.0, 0.3, 6.0
    fw = 0.2
    rb(a, "Gate", (x0, -0.1, z0), (x0 + fw, 0.1, z1), "shop_navy", bev=0.02, keep=True)
    rb(a, "Gate", (x1 - fw, -0.1, z0), (x1, 0.1, z1), "shop_navy", bev=0.02, keep=True)
    for za in (z0, (z0 + z1) / 2 - fw / 2, z1 - fw):
        rb(a, "Gate", (x0 + fw - 0.01, -0.1, za), (x1 - fw + 0.01, 0.1, za + fw), "shop_navy", bev=0.02, keep=True)
    # board-on-board slats: front and back rows, offset half a slat
    sw_, gap = 0.42, 0.12
    span = (x1 - fw) - (x0 + fw)
    n = int(span // (sw_ + gap))
    st = (x0 + fw) + (span - (n * (sw_ + gap) - gap)) / 2
    for row, (ya, yb), off in ((0, (-0.15, -0.09), 0.0), (1, (0.09, 0.15), (sw_ + gap) / 2)):
        for i in range(n - row):
            xa = st + off + i * (sw_ + gap)
            rb(a, "Gate", (xa, ya - 0.0, z0 + 0.05), (xa + sw_, yb, z1 - 0.05), "shop_navy", bev=0.02, keep=True)
    # hinge knuckles round the axis, straps onto the post
    for zh in (1.0, 5.0):
        a.tube("Gate", (hx, 0, zh), (hx, 0, zh + 0.45), 0.09, 0.09, "shop_navy", seg=10, keep=True)
        rb(a, "Gate", (hx, -0.05, zh + 0.1), (x0 + 0.1, 0.05, zh + 0.35), "shop_navy", bev=0.01, keep=True)
        a.tube("Hinge", (hx, 0, zh - 0.3), (hx, 0, zh), 0.09, 0.09, "steel", seg=10)
        rb(a, "Hinge", (px + 0.15, -0.05, zh - 0.28), (hx, 0.05, zh - 0.05), "steel", bev=0.01)
    # cane bolt (drop rod into the pavement) and latch on the free stile
    xr = x1 - 0.35
    a.tube("Gate", (xr, -0.24, 0.0), (xr, -0.24, 1.8), 0.05, 0.05, "shop_navy", seg=8, keep=True)
    for zg in (0.44, 1.4):
        rb(a, "Gate", (xr - 0.09, -0.32, zg), (xr + 0.09, -0.08, zg + 0.12), "shop_navy", bev=0.01, keep=True)
    a.tube("Gate", (xr, -0.24, 1.6), (xr - 0.35, -0.24, 1.6), 0.04, 0.04, "shop_navy", seg=8, keep=True)
    return hx


def corner_note(a, what):
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    a.rec["notes"] = (
        f"{what} Outside-corner filler: covers the notch two runs leave when both end on the corner point (wall "
        "lines), wraps the block reliefs and mitres the coping / flashing. Corner point = asset pivot + Blender "
        f"({-cx:+.2f}, {-cy:+.2f}, 0) = Roblox local ({cx:+.2f}, 0, {-cy:+.2f}). Turn 0: wall A along -X from the "
        "corner (exterior -Y), wall B along +Y (exterior +X); turn -90 / 180 / 90 going round the building.")


# ================================================================== build
lib = Library("kit_shop")


def lname(L):
    return f"{L:g}".replace(".", "p")


WALL_NOTE = ("Exterior wall 1.5 thick, centred on the wall line; pivot = wall line at the base; exterior (block / "
             "panel) = -Y. Lengths are wall line to wall line: chain at (L1 + L2) / 2 on the 1.5 grid. Block 1.5 x "
             "0.75 running bond anchored at the -X end (carries across any chain of these pieces). _CleanBlock / "
             "_CleanPanel = pressure wash; _Inside = interior paint skin (recolour per room).")
OFFICE_NOTE = ("Office wing: painted block to 19.88 with a navy coping, top 20 (18 storey + 2 parapet; roof slab "
               "top at 18). " + WALL_NOTE)
SHOP_NOTE = ("Shop: block base to 4.5, navy drip flashing, light grey R-panel (ribs every 1.5, at 0.75 from each "
             "piece end) to 31.88, navy coping, top 32 (30 + 2 parapet). " + WALL_NOTE)

for L in (1.5, 3, 6, 12, 24):
    with lib.asset(f"ShopBlockWall{lname(L)}", CAT, "Box", notes=f"{L:g} long. " + OFFICE_NOTE) as a:
        block_wall(a, L)
with lib.asset("ShopBlockCorner", CAT, "Box") as a:
    block_corner(a)
    corner_note(a, "Office wall corner, 20 tall.")
with lib.asset("ShopBlockWallDoor6", CAT, PCD,
               notes="6 long with a centred bare 4.5 x 9 opening from the base for a steel exterior door; navy "
                     "hollow-metal casings on both faces and reveal liners in the outer 0.22 of the depth, so a "
                     "1.0-deep door frame (e.g. CinemaExitDoor) fits centred on the wall line. " + OFFICE_NOTE) as a:
    block_wall(a, 6, [(-2.25, 2.25, -0.01, 9.0)])
    door_trim(a, 4.5, 9.0)
with lib.asset("ShopBlockWallEntry12", CAT, PCD,
               notes="12 long with a centred 9 x 9 opening from the base for ShopEntryDoors9. " + OFFICE_NOTE) as a:
    block_wall(a, 12, [(-4.5, 4.5, -0.01, 9.0)])
for L in (4.5, 9, 12, 24):
    with lib.asset(f"ShopBlockWallStore{lname(L)}", CAT, PCD,
                   notes=f"{L:g} long storefront wall: the opening is the full piece width, sill 1.5, head 13.5 "
                         f"(block below and above only), so storefront runs are any chain of the 4.5 / 9 / 12 / 24 "
                         f"pieces between solid walls (22.5 = 9 + 9 + 4.5). Fill with ShopStorefront{lname(L)}. "
                         f"Corner of two storefront runs: ShopBlockCornerStore. " + OFFICE_NOTE) as a:
        block_wall(a, L, [(-L / 2 - 0.01, L / 2 + 0.01, 1.5, 13.5)])
with lib.asset("ShopBlockCornerStore", CAT, "Box") as a:
    block_corner(a, store=True)
    corner_note(a, "Office corner where two storefront runs meet: block below 1.5 and above 13.5, aluminium corner "
                   "post between (the units' end jambs butt it).")

for L in (1.5, 3, 6, 12, 24):
    with lib.asset(f"ShopMetalWall{lname(L)}", CAT, "Box", notes=f"{L:g} long. " + SHOP_NOTE) as a:
        metal_wall(a, L)
with lib.asset("ShopMetalCorner", CAT, "Box") as a:
    metal_corner(a)
    corner_note(a, "Shop wall corner, 32 tall: block base, navy outside corner trim over the panels.")
with lib.asset("ShopMetalWallDoor6", CAT, PCD,
               notes="6 long with a centred bare 4.5 x 9 opening from the base for a steel exterior door; navy "
                     "casings both faces, reveal liners in the outer 0.22 of the depth (a 1.0-deep door frame fits "
                     "centred on the wall line). " + SHOP_NOTE) as a:
    metal_wall(a, 6, [(-2.25, 2.25, -0.01, 9.0)])
    door_trim(a, 4.5, 9.0)
with lib.asset("ShopBayWall21", CAT, PCD,
               notes="One overhead door bay, 21 long (the bay pitch): centred clear opening 15 wide x 18 tall from "
                     "the base, lined with dark steel jamb / head liners and exterior jamb angles; cream painted "
                     "block piers 3 wide each side (two bays side by side = a 6-wide pier), navy steel header band "
                     "17.95-19.6 across the whole bay, panels above, coping to 32. Chain bays every 21; end bays meet "
                     "ShopMetalCorner. Fill with ShopOverheadDoor15 (same pivot). " + SHOP_NOTE) as a:
    bay_wall(a)

for L in (1.5, 3, 6, 12, 24):
    with lib.asset(f"ShopDivWall{lname(L)}", CAT, "Box",
                   notes=f"Office / shop dividing wall {L:g} long, 1.0 thick, 30 tall, plain painted block both faces "
                         "(kept _PaintFront -Y / _PaintBack +Y for recolouring), pivot = wall line at the base. Block "
                         "bond as the exterior walls.") as a:
        div_wall(a, L)
with lib.asset("ShopDivWallDoor12", CAT, PCD,
               notes="Dividing wall 12 long, 1.0 thick, 30 tall, with a centred bare 9 x 9 opening from the base for "
                     "ShopDoorsInt9. Painted block both faces (_PaintFront / _PaintBack).") as a:
    div_wall(a, 12, [(-4.5, 4.5, -0.01, 9.0)])
with lib.asset("ShopDivWallDoor6", CAT, PCD,
               notes="Dividing wall 6 long, 1.0 thick, 30 tall, with a centred bare 4.5 x 9 door opening from the "
                     "base; navy hollow-metal casings (0.3 wide, faces at y +-0.535) on both faces. Fits CinemaExitDoor "
                     "centred on the wall line: place it at this wall's pivot + Roblox local (0, 0, -0.095) (its own "
                     "note); its 0.35 frame faces (y +-0.56) then cover these casings exactly. Painted block both "
                     "faces (_PaintFront / _PaintBack).") as a:
    div_wall(a, 6, [(-2.25, 2.25, -0.01, 9.0)])
    for s in (-1, 1):
        ya, yb = sorted((s * 0.495, s * 0.535))
        for sx in (-1, 1):
            xa, xb = sorted((sx * 2.25, sx * 2.55))
            rb(a, "Casing", (xa, ya, 0), (xb, yb, 9.3), "shop_navy", bev=0.012)
        rb(a, "Casing", (-2.25, ya, 9.0), (2.25, yb, 9.3), "shop_navy", bev=0.012)
with lib.asset("ShopDivWallView18", CAT, PCD,
               notes="Dividing wall 18 long, 1.0 thick, 30 tall, with a centred bare 15 x 6 view-window opening, "
                     "sill 3.5, head 9.5, for ShopViewWindow15 (office side either face). Painted block both faces "
                     "(_PaintFront / _PaintBack).") as a:
    div_wall(a, 18, [(-7.5, 7.5, 3.5, 9.5)])

# ------------------------------------------------------------------ units
with lib.asset("ShopOverheadDoor15", CAT, "Box") as a:
    z1 = overhead_door(a)
    note = opening_note(a, 0)
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    a.rec["notes"] = (
        "Sectional overhead door for ShopBayWall21's 15 x 18 opening: six white ribbed sections, one row of six "
        "navy-framed lites (section 5), navy bottom retainer and lift handle, rubber seal; leaf 15.5 wide, laps "
        f"0.25 behind each jamb and the header, top at {z1:.2f}. Hangs on the shop side (+Y) of the wall. MOVING: "
        "every part named ShopOverheadDoor15_Door* (Door white, DoorTrim navy, DoorGlass, DoorSeal: one swatch per "
        "MeshPart, so the leaf is 4 parts; weld them or move them together). Open = move them straight up (+Y in "
        "Roblox). Static parts (steel tracks with jamb angles to 26.6, bolts, anchor plates) are included. "
        f"Headroom: the leaf top is at {z1:.2f}, the tracks stop at 26.6 (under the 27 joists), so a straight "
        f"lift clears the tracks up to {26.6 - z1:.1f}; lifting the full 18 puts the leaf top at {z1 + 18:.1f}, "
        "through the joists and the 30-32 roof. Place at the ShopBayWall21 pivot (same rotation) + the offset: "
        + note)
with lib.asset("ShopEntryDoors9", CAT, PCD) as a:
    jx = entry_doors(a)
    note = opening_note(a, 0)
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    cy = (lo.y + hi.y) / 2
    a.rec["notes"] = (
        "Front entrance: 9 x 9 aluminium and glass door pair for ShopBlockWallEntry12 (full-depth aluminium reveal "
        "liner, threshold). Leaves 4.04 wide, wide stiles, push bars inside (+Y), offset pulls outside (-Y). "
        "Moving (kept): LeafL " + leaf_note(a.name, ("LeafL", "CleanGlassL"), -jx, -0.14, cy) + "; LeafR "
        + leaf_note(a.name, ("LeafR", "CleanGlassR"), jx, -0.14, cy) + "; leaves swing out (Blender -Y). "
        + note)
for L in (4.5, 9, 12, 24):
    with lib.asset(f"ShopStorefront{lname(L)}", CAT, "Box") as a:
        storefront(a, L)
        n = max(1, int(round(L / 4.5)))
        a.rec["notes"] = (
            f"Storefront unit {L:g} wide x 12 tall for ShopBlockWallStore{lname(L)} (sill 1.5): full-depth aluminium "
            f"reveal liner with a sloped drip sill, 4.5-deep frame, {n} bay(s) with mullions + pressure caps, "
            "transom at 7.5 above the sill (9 above the floor, level with the entry door head). Glass per pane: "
            "_CleanGlass<bay><A lower|B upper>. Units chain end to end (their jambs pair up into a stack mullion). "
            + opening_note(a, 1.5))
with lib.asset("ShopDoorsInt9", CAT, PCD) as a:
    jx, ya = int_doors(a)
    note = opening_note(a, 0)
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    cy = (lo.y + hi.y) / 2
    a.rec["notes"] = (
        "Interior double doors 9 x 9 (6 ft pair) for ShopDivWallDoor12: navy hollow-metal frame lapping both faces, "
        "white flush leaves 4.14 wide with narrow vision panels, steel kick plates and levers both sides. Moving "
        "(kept): LeafL " + leaf_note(a.name, ("LeafL", "LeafLHw", "CleanGlassL"), -jx, ya, cy) + "; LeafR "
        + leaf_note(a.name, ("LeafR", "LeafRHw", "CleanGlassR"), jx, ya, cy)
        + "; leaves swing to Blender -Y (local -Z). " + note)
with lib.asset("ShopViewWindow15", CAT, "Box") as a:
    view_window(a)
    a.rec["notes"] = (
        "Shop view window 15 x 6 for ShopDivWallView18 (sill 3.5): navy hollow-metal frame lapping both faces, "
        "centre mullion, two panes _CleanGlass1 / _CleanGlass2, glazing stops both sides. " + opening_note(a, 3.5))

# ------------------------------------------------------------------ roof, canopy, enclosure
with lib.asset("ShopBarJoist57", CAT, "Box",
               notes="Open-web steel bar joist, 57 long (wall line to wall line across the shop, north-south), 2 "
                     "deep: double-angle chords, round-bar web, bearing shoes at both ends (shoe bottom 1.5 above the "
                     "pivot, bottom chord stops 1.5 short of each end). Pivot = bottom-chord bottom centre: put it at "
                     "27 (shop clear height), top chord at 29 carries ShopRoofDeck21x12. Runs along Blender X.") as a:
    bar_joist(a)
with lib.asset("ShopRoofDeck21x12", CAT, "Box",
               notes="Galvanised ribbed roof deck panel 21 (along Blender X, the ribs' direction) x 12 x 0.19, flutes "
                     "every 0.75. Lay it with the ribs across the joists (ribs east-west when the joists run "
                     "north-south); pivot = flute bottoms, put it on the joist top chords (29).") as a:
    roof_deck(a)
with lib.asset("ShopRoofSlab12", CAT, "Box",
               notes="Flat roof slab 12 x 12 x 1.02: grey structure 0.95 + white-grey membrane, welded seams at x "
                     "+-3 (seams every 6 when tiles chain). Pivot bottom centre: office roof top 18 -> pivot 17 "
                     "(2 of parapet above). Use ShopRoofDrain on top.") as a:
    roof_slab(a)
with lib.asset("ShopRoofDrain", CAT, "Box",
               notes="Cast-iron roof drain: flange 2.3 across, clamp ring, ribbed dome strainer 0.89 tall. Pivot = "
                     "bottom centre: put it on the membrane top (slab pivot + 1.0).") as a:
    roof_drain(a)
with lib.asset("ShopCanopy15", CAT, "Box", pivot="wall") as a:
    canopy(a)
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    zc = (lo.z + hi.z) / 2
    a.rec["notes"] = (
        f"Flat entrance canopy {hi.x - lo.x:.1f} wide x 6 deep, 1.0 navy steel fascia all round with a cap, "
        "membrane top falling to the wall, white V-groove soffit with two downlights (PointLight 0.5), wall ledger "
        f"and two navy tie rods to wall clevis plates 4 above the fascia top. Wall pivot (centre of the back face, "
        f"{hi.z - lo.z:.2f} tall incl. the rods): the canopy underside is {zc - lo.z:.2f} below the pivot, i.e. "
        f"for an underside at 10 put the pivot at {10 + zc - lo.z:.2f} above the floor, back on the wall face.")
for L in (6, 12, 24):
    with lib.asset(f"ShopEnclosureWall{L}", CAT, "Box",
                   notes=f"Dumpster enclosure wall {L} long (end to end) x 6 tall x 1.0 thick: painted block both "
                         "faces (7 courses), precast cap 1.2 wide with drip grooves, top at 6. Pivot bottom centre; "
                         "at a corner run one wall to the other's outer face (overlap 0.5 hidden inside).") as a:
        enclosure_wall(a, L)
with lib.asset("ShopEnclosureGate6", CAT, "Box") as a:
    hx = enclosure_gate(a)
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    a.rec["notes"] = (
        "Dumpster enclosure gate: galvanised hinge post (static, 6.5) on the -X side and a 5.65 x 5.7 navy slatted "
        "steel leaf (board-on-board slats, frame, hinge knuckles, cane bolt touching the ground, latch). MOVING "
        f"(kept): {a.name}_Gate, hinge axis vertical at Roblox local X {-(hx - cx):+.2f}, Z {0 - cy:+.2f}; lift the "
        "cane bolt / ignore it when swinging. Overall ~6.2 wide: put the post against an enclosure wall end.")

lib.finish()

print("PLACE_OFFSETS")
for name, (x, y, z, sill) in OFFSETS.items():
    print(f'\t{{ "{name}", Vector3.new({x:.2f}, {y:.2f}, {z:.2f}), {sill:g} }},')
