"""Big Boy Movies auditorium front: screen, crash-torn screen, stage curtains, valance, wall up-light.

Sizes from the theater measured in Studio (scratchpad theater_dims.md, Auditorium): screen frame top bar 62 wide,
frame bars 1.0 x 0.4, screen ~60 x 17; curtains 7.5 x 21.9 x 1.5 one each side; wall light 0.5 x 1 x 1 at y = 21.5
(12 of them); crash debris: torn screen left 28.5 x 17, right 15.5 x 17, top 16 x 6.4, 12 flaps 1.4 x 1.8, bent
frame bars 4-5 long. The auditorium ceiling is 25.8 and the stage top 3.6 (world), so the screen surface is 60 x 17
(the measured screen and torn-piece height): on the stage the surface runs 4.6 -> 21.6 and the top bar ends at 22.6.

Brief - CinemaScreen 62 x 19 (frame) x ~3.6 deep (rear braces): black velvet masking frame (mitre-free bars, small
  bevels, thin brass line on the top and bottom bars) round a matte white screen ScreenFace 60 x 17 set 0.1 behind
  the frame face; behind it a steel truss (7 posts, top + bottom rails) and 4 kick braces down to floor plates so
  it stands on its own. Silhouette: a huge flat black-edged rectangle; the truss only reads from behind.
Brief - CinemaScreenTorn: the same frame and truss after the van came through the back wall. The hole lines up with
  the back-wall hole (x -1.5 .. 14.5 from the screen centre, i.e. the measured BackWall_L 37 / hole 19 / R 24 split):
  left section 28.5 x 17 and right section 15.5 x 17 with jagged torn inner edges, a torn top section 16 x 6.4 still
  hanging from the top bar (tipped forward 7 deg), 12 hanging flaps (separate parts, curled forward) and the bottom
  bar broken in two bent pieces (4.6 and 4.4 long) pushed forward. Posts / rails in the hole are gone.
Brief - CinemaCurtain 7.5 x 21.9 x ~1.4: deep red velvet stage curtain hanging from a black track, sine-wave pleats
  (9 pleats, tighter and deeper where it is gathered), tied back at 7.5 high toward the outer (-X) side with a gold
  rope loop, a wall hook and a gold tassel, flaring out again to the floor. This is the LEFT curtain (as the audience
  sees it); the right one is the same asset turned 180 deg about Y (its tie-back then sits on the far side) or
  mirrored in X. CleanFabric = the velvet (steam).
Brief - CinemaValance 16 x 2.7 x 1.05: box pelmet across the top of the curtains: velvet board, pleated front with
  three swags on the hem, gold braid along the top edge, gold fringe cord along the hem, small tassels where the
  swags meet. Wall pivot (back centre).
Brief - CinemaAudWallLight 1.0 wide x 1.0 tall x 0.5 deep: art deco half-bowl up-light: stepped brass back plate,
  frosted half-bowl with two brass ribs and a finial, warm glow disc at the top, PointLight 0.3.
"""

import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_bath import no_collide  # noqa: E402

PALETTE.update({
    "cin_mask": ("141315", 0.95, 0.0, "SmoothPlastic", 0),     # black velvet masking
    "cin_screen": ("E9E8E2", 0.7, 0.0, "SmoothPlastic", 0),    # matte perforated screen vinyl
    "cin_velvet": ("6E1019", 0.95, 0.0, "SmoothPlastic", 0),   # deep red curtain velvet
    "cin_gold": ("D2A444", 0.4, 0.6, "SmoothPlastic", 0),      # gold rope / tassels / braid
    "cin_frost": ("F2E4CC", 0.3, 0.0, "Glass", 0.15),          # frosted light shell
    "cin_glow": ("FFD9A0", 0.3, 0.0, "Neon", 0),               # warm glow
})

SW, SH = 60.0, 17.0       # screen surface
FB = 1.0                  # frame bar width
Z0 = FB                   # surface bottom (pivot = bottom of the frame)
HOLE = (-1.5, 14.5)       # torn hole x range (lines up with the back-wall hole)


# ------------------------------------------------------------------ helpers
def slab(a, role, outline, y0, y1, swatch, keep=False, M=None):
    """Flat plate from a (x, z) outline (any order, may be concave), between y0 and y1."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y0, z)) for x, z in outline]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f], use_keep_orig=True)
    for v in ext["geom"]:
        if isinstance(v, bmesh.types.BMVert):
            v.co.y = y1
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], ngon_method="EAR_CLIP")
    if M is not None:
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return a._finish(role, bm, swatch, keep=keep)


def bar_path(a, role, pts, hw, hd, swatch, up=(0, 0, 1), bev=0.05):
    """Rectangular bar along a polyline: hw = half size along `up`, hd = half size across it."""
    pts = [Vector(p) for p in pts]
    U0 = Vector(up)
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        T = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        N1 = (U0 - T * U0.dot(T)).normalized()
        N2 = T.cross(N1)
        rings.append([bm.verts.new(p + N1 * su * hw + N2 * sd * hd) for su, sd in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    for A, B in zip(rings, rings[1:]):
        for k in range(4):
            bm.faces.new((A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.9]
    bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES",
                    clamp_overlap=True)
    return a._finish(role, bm, swatch)


def half_lathe(a, role, prof, swatch, seg=12, loc=(0, 0, 0), closed=False):
    """Revolve a (r, z) profile half way round Z, through -Y (wall-mounted bowls: the open side is the wall)."""
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    if closed:
        es.append(bm.edges.new((vs[-1], vs[0])))
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, -1), angle=math.pi, steps=seg, use_merge=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    return a._finish(role, bm, swatch, loc=loc)


def solid_sheet(a, role, grid, thick, swatch, keep=False, sharp=None):
    """grid[row][col] = Vector: a cloth surface given thickness (double-sided solid)."""
    bm = bmesh.new()
    V = [[bm.verts.new(p) for p in row] for row in grid]
    for j in range(len(V) - 1):
        for i in range(len(V[0]) - 1):
            bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=thick)
    return a._finish(role, bm, swatch, keep=keep, sharp=sharp)


def tassel(a, role, x, y, ztop, L=1.0, r=0.2, seg=10, per=2):
    """Gold tassel hanging from ztop: knob, waist, flared skirt."""
    prof = smooth_profile([(0.0, 0.0), (r, 0.03), (r * 0.82, L * 0.35), (r * 0.5, L * 0.55), (r * 0.6, L * 0.64),
                           (r * 0.55, L * 0.72), (r * 0.7, L * 0.84), (r * 0.45, L * 0.97), (0.0, L)], per)
    return a.lathe(role, prof, "cin_gold", seg=seg, loc=(x, y, ztop - L))


# ------------------------------------------------------------------ screen frame + truss
def frame(a, torn=False):
    W2 = SW / 2 + FB
    top0 = Z0 + SH
    if torn:
        a.rbox("BarBottomL", (-W2, -0.2, 0.0), (HOLE[0] - 2.0, 0.2, FB), "cin_mask", bev=0.06, seg=2)
        a.rbox("BarBottomR", (HOLE[1] + 2.0, -0.2, 0.0), (W2, 0.2, FB), "cin_mask", bev=0.06, seg=2)
    else:
        a.rbox("BarBottom", (-W2, -0.2, 0.0), (W2, 0.2, FB), "cin_mask", bev=0.06, seg=2)
    a.rbox("BarTop", (-W2, -0.2, top0), (W2, 0.2, top0 + FB), "cin_mask", bev=0.06, seg=2)
    for sx in (-1, 1):
        xa, xb = sorted((sx * SW / 2, sx * W2))
        a.rbox(f"BarSide{sx}", (xa, -0.2, FB - 0.05), (xb, 0.2, top0 + 0.05), "cin_mask", bev=0.06, seg=2)
    # thin brass lines on the top and bottom bars
    a.rbox("LineTop", (-W2 + 0.4, -0.24, top0 + 0.44), (W2 - 0.4, -0.16, top0 + 0.56), "brass", bev=0.02)
    if torn:
        a.rbox("LineBotL", (-W2 + 0.4, -0.24, 0.44), (HOLE[0] - 2.2, -0.16, 0.56), "brass", bev=0.02)
        a.rbox("LineBotR", (HOLE[1] + 2.2, -0.24, 0.44), (W2 - 0.4, -0.16, 0.56), "brass", bev=0.02)
    else:
        a.rbox("LineBot", (-W2 + 0.4, -0.24, 0.44), (W2 - 0.4, -0.16, 0.56), "brass", bev=0.02)
    # rear truss: posts, rails, kick braces with floor plates
    posts = [-30.0, -20.0, -10.0, 0.0, 10.0, 20.0, 30.0]
    for x in posts:
        if torn and HOLE[0] - 1 < x < HOLE[1] + 1:
            continue
        a.rbox(f"Post{x}", (x - 0.15, 0.12, 0.0), (x + 0.15, 0.42, top0 + 0.8), "blk_metal", bev=0.03)
    if torn:
        a.rbox("RailBotL", (-30.2, 0.4, 0.5), (HOLE[0] - 2.5, 0.62, 0.75), "blk_metal", bev=0.03)
        a.rbox("RailBotR", (HOLE[1] + 3.5, 0.4, 0.5), (30.2, 0.62, 0.75), "blk_metal", bev=0.03)
    else:
        a.rbox("RailBot", (-30.2, 0.4, 0.5), (30.2, 0.62, 0.75), "blk_metal", bev=0.03)
    a.rbox("RailMidL", (-30.2, 0.4, 9.0), (HOLE[0] - 2.5 if torn else 30.2, 0.62, 9.25), "blk_metal", bev=0.03)
    if torn:
        a.rbox("RailMidR", (HOLE[1] + 3.5, 0.4, 9.0), (30.2, 0.62, 9.25), "blk_metal", bev=0.03)
    a.rbox("RailTop", (-30.2, 0.4, top0 + 0.3), (30.2, 0.62, top0 + 0.55), "blk_metal", bev=0.03)
    for x in (-30.0, -10.0, 20.0, 30.0) if torn else (-30.0, -10.0, 10.0, 30.0):
        a.tube(f"Brace{x}", (x, 0.35, 12.0), (x, 3.4, 0.12), 0.11, 0.11, "blk_metal", seg=8)
        a.rbox(f"Plate{x}", (x - 0.4, 2.9, 0.0), (x + 0.4, 3.6, 0.12), "blk_metal", bev=0.03)


def screen(lib, name="CinemaScreen"):
    with lib.asset(name, category="CinemaAuditorium", collision="Box") as a:
        frame(a)
        a.rbox("ScreenFace", (-SW / 2 - 0.15, 0.0, Z0 - 0.1), (SW / 2 + 0.15, 0.08, Z0 + SH + 0.1), "cin_screen",
               bev=0.02, keep=True)
        no_collide(a, "Brace-30.0", "Brace-10.0", "Brace10.0", "Brace30.0")
        a.rec["notes"] = (
            f"Cinema screen: visible surface {SW:.0f} x {SH:.0f} (CinemaScreen_ScreenFace, matte white, perforated "
            "screen vinyl: perforations are too fine to model, add a faint SurfaceGui/Decal if wanted; also the face "
            "to put a projected-film SurfaceGui on, front face) inside a 62 x 19 black masking frame (bars 1.0 x 0.4). "
            f"Pivot = bottom of the frame: the surface starts {Z0:.1f} above it. On the 3-tall stage (top y 3.6) the "
            "surface runs 4.6 to 21.6 and the frame top is 22.6, under the 25.8 ceiling. Steel truss and kick "
            "braces behind (the asset is ~3.6 deep: keep 3.6 clear behind the frame).")


# ------------------------------------------------------------------ torn screen
def jag(p0, p1, n, amp, seed, side):
    """Points from p0 to p1 (x, z) with a torn zig-zag pushed sideways by up to amp (side = +-1 picks which way)."""
    out = []
    for k in range(1, n):
        t = k / n
        x = p0[0] + (p1[0] - p0[0]) * t
        z = p0[1] + (p1[1] - p0[1]) * t
        j = (math.sin(seed * 12.9898 + k * 78.233) * 43758.5453) % 1.0
        j2 = (math.sin(seed * 4.1414 + k * 19.19) * 23421.631) % 1.0
        # irregular tear: a slow wander plus sharp teeth of random depth, now and then a deep notch
        off = amp * (0.45 + 0.35 * math.sin(k * 0.9 + seed) + (0.5 * j - 0.25) * (1.4 if j2 > 0.7 else 0.8))
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        nx, nz = -dz / L * side, dx / L * side
        out.append((x + nx * off, z + nz * off))
    return out


def flap(a, role, x, y, ztop, w=1.4, h=1.8, curl=0.7, tilt=0.0, seed=0):
    """Torn hanging flap: tapering ragged sheet curling forward (-Y) from its top edge."""
    cols, rows = 4, 5
    grid = []
    for j in range(rows + 1):
        t = j / rows                                   # 0 at the top edge, 1 at the tip
        half = w / 2 * (1 - 0.65 * t)
        row = []
        for i in range(cols + 1):
            u = i / cols * 2 - 1
            rag = 0.12 * math.sin(seed * 3.1 + i * 2.3 + j * 1.7) * t
            px = u * half + rag
            pz = -h * t + (0.18 * abs(math.sin(seed + i * 1.9)) * (t == 1))
            py = -curl * t * t - 0.08 * u * u * t
            p = Vector((px, py, pz))
            p = Matrix.Rotation(tilt, 3, "Y") @ p
            row.append(p + Vector((x, y, ztop)))
        grid.append(row)
    return solid_sheet(a, role, grid, 0.04, "cin_screen", keep=True, sharp=None)


def screen_torn(lib, name="CinemaScreenTorn"):
    with lib.asset(name, category="CinemaAuditorium", collision="Box") as a:
        frame(a, torn=True)
        zb, zt = Z0 - 0.1, Z0 + SH + 0.1
        zc = Z0 + SH - 6.4                       # bottom of the hanging top section (nominal)
        x0, x1 = HOLE
        ys = (0.0, 0.06)
        # left section: jagged right edge from the floor up to the corner where the top section starts
        edgeL = [(x0 - 0.6, zb)] + jag((x0 - 0.6, zb), (x0, zc), 15, 1.6, 1, 1) + [(x0, zc), (x0, zt)]
        slab(a, "ScreenFaceL", [(-SW / 2 - 0.15, zb)] + edgeL + [(-SW / 2 - 0.15, zt)], *ys, "cin_screen", keep=True)
        edgeR = [(x1, zt), (x1, zc)] + jag((x1, zc), (x1 + 0.8, zb), 15, 1.5, 2, 1) + [(x1 + 0.8, zb)]
        slab(a, "ScreenFaceR", edgeR + [(SW / 2 + 0.15, zb), (SW / 2 + 0.15, zt)], *ys, "cin_screen", keep=True)
        # top section: still hangs from the top bar, ragged bottom edge, tipped forward 7 degrees
        edgeT = [(x0, zc)] + jag((x0, zc), (x1, zc), 19, 1.3, 3, 1) + [(x1, zc)]
        pivot = Vector((0, 0.03, zt))
        M = (Matrix.Translation(pivot) @ Matrix.Rotation(R(-7), 4, "X") @ Matrix.Translation(-pivot))
        slab(a, "ScreenFaceTop", edgeT + [(x1, zt), (x0, zt)], *ys, "cin_screen", keep=True, M=M)
        # 12 flaps: 6 along the top section's torn hem, 3 down each torn side
        k = 0
        tip = math.tan(R(7))
        for t in (0.08, 0.24, 0.4, 0.56, 0.72, 0.9):
            x = x0 + (x1 - x0) * t
            # hem height near x: nearest jag point, a little above so the flap embeds in the section
            hz = min(edgeT, key=lambda p: abs(p[0] - x))[1] + 0.35
            yv = 0.03 - (zt - hz) * tip
            k += 1
            flap(a, f"Flap{k:02d}", x, yv + 0.01, hz, h=1.8 - 0.2 * (k % 2), curl=0.5 + 0.15 * (k % 3),
                 tilt=R(8 * math.sin(k * 1.3)), seed=k)
        for side, edge in ((-1, edgeL), (1, edgeR)):
            for zf in (zb + 3.2, zb + 6.4, zb + 9.6):
                zt_f = zf + 0.3
                px = next(p0[0] + (p1[0] - p0[0]) * (zt_f - p0[1]) / (p1[1] - p0[1])
                          for p0, p1 in zip(edge, edge[1:]) if min(p0[1], p1[1]) <= zt_f <= max(p0[1], p1[1])
                          and p0[1] != p1[1])
                k += 1
                flap(a, f"Flap{k:02d}", px - side * 0.25, 0.02, zf + 0.3, w=1.3, curl=0.45 + 0.1 * (k % 2),
                     tilt=R(-side * (10 + 6 * (k % 3))), seed=k)
        # bent bottom-bar pieces pushed forward by the van (each 4.4-4.6 long)
        bar_path(a, "BentBarL", [(x0 - 2.1, 0.0, 0.5), (x0 - 0.6, -0.1, 0.5), (x0 + 0.6, -0.9, 0.52),
                                 (x0 + 1.2, -2.6, 0.5), (x0 + 1.0, -3.4, 0.5)], 0.5, 0.2, "cin_mask")
        bar_path(a, "BentBarR", [(x1 + 2.1, 0.0, 0.5), (x1 + 0.7, -0.15, 0.5), (x1 - 0.4, -1.1, 0.52),
                                 (x1 - 0.9, -2.7, 0.5), (x1 - 0.7, -3.3, 0.5)], 0.5, 0.2, "cin_mask")
        no_collide(a, *[f"Flap{i:02d}" for i in range(1, 13)])
        a.rec["notes"] = (
            "Crash-torn screen, same 62 x 19 frame and pivot as CinemaScreen. Hole x -1.5..14.5 from the centre "
            "(lines up with the back-wall hole). Screen parts: CinemaScreenTorn_ScreenFaceL (28.5 x 17), _ScreenFaceR "
            "(15.5 x 17), _ScreenFaceTop (16 x 6.4, hangs from the top bar, tipped forward 7 deg). 12 hanging flaps "
            "CinemaScreenTorn_Flap01..Flap12 (non-colliding, ~1.4 x 1.8): each hangs from its top edge (the highest "
            "edge of the part) - to sway, rotate it a few degrees about a horizontal axis through that edge. "
            "Flap01-06 hang from the top section, 07-09 from the left tear, 10-12 from the right tear. Bottom bar "
            "broken: BentBarL / BentBarR pieces bent forward up to 3.4 in front of the frame.")


# ------------------------------------------------------------------ curtain
CT, TIE = 21.75, 7.5


def curtain(lib, name="CinemaCurtain"):
    with lib.asset(name, category="CinemaAuditorium", collision="Box") as a:
        xo = -3.62
        N, per = 9, 5
        zs = [0.0, 0.5, 1.6, 3.0, 4.4, 5.6, 6.6, 7.2, 7.5, 7.9, 8.6, 9.8, 11.6, 13.8, 16.2, 18.6, 20.6, CT]

        def width(z):
            if z >= TIE:
                s = (z - TIE) / (CT - TIE)
                return 2.3 + 5.0 * (1 - (1 - s) ** 1.6)
            s = (TIE - z) / TIE
            return 2.3 + 1.4 * s ** 1.2

        grid = []
        for z in zs:
            w = width(z)
            A = min(0.5, 0.15 * (7.3 / w) ** 0.9)
            row = []
            for i in range(N * per + 1):
                u = i / (N * per)
                x = xo + u * w
                y = -A * math.sin(math.tau * N * u + 0.3 * z) - 0.12 * math.sin(math.pi * u) * (w < 4)
                row.append(Vector((x, y, z)))
            grid.append(row)
        solid_sheet(a, "CleanFabric", grid, 0.07, "cin_velvet", keep=True)
        a.rbox("Track", (-3.75, -0.24, CT - 0.08), (3.75, 0.24, CT + 0.15), "blk_metal", bev=0.04)
        # tie-back: gold rope loop round the gathered bundle, wall hook on the outer side, tassel
        cx, ra, rb = xo + 1.15, 1.25, 0.6
        pts = []
        for k in range(13):
            t = math.pi + math.tau * k / 12
            pts.append((cx + ra * math.cos(t), rb * math.sin(t), TIE - 0.15 * max(0, -math.sin(t))))
        a.sweep("Rope", pts, 0.095, "cin_gold", res=4)
        a.lathe("Hook", [(0, 0), (0.12, 0), (0.13, 0.04), (0.07, 0.08), (0.09, 0.13), (0, 0.15)], "cin_gold", seg=10,
                loc=(cx - ra + 0.04, 0, TIE), rot=(0, R(-90), 0))
        a.tube("Cord", (cx - 0.7, -rb * 0.85, TIE - 0.12), (cx - 0.75, -rb * 0.9, TIE - 0.75), 0.035, 0.035,
               "cin_gold", seg=6)
        tassel(a, "Tassel", cx - 0.75, -rb * 0.9, TIE - 0.7, L=1.45, r=0.26)
        no_collide(a, "Rope", "Hook", "Cord", "Tassel")
        a.rec["notes"] = (
            "LEFT stage curtain (as the audience sees it), 7.5 wide x 21.9 tall: deep red velvet with sine-wave "
            "pleats, hung from a black ceiling track, tied back toward the outer (-X) side at 7.5 high by a gold rope "
            "with a wall hook and tassel. Right curtain = this asset turned 180 deg (or mirrored in X). "
            "CinemaCurtain_CleanFabric = the velvet (steam). Velvet is a double-sided solid 0.07 thick.")


def valance(lib, name="CinemaValance", L=16.0, H=2.7, D=1.0):
    with lib.asset(name, category="CinemaAuditorium", collision="Box", pivot="wall") as a:
        N, per, swags = 24, 3, 3
        cols = N * per + 1

        def hem(u):
            f = (u * swags) % 1.0
            return 0.75 * (1 - math.sin(math.pi * f))

        def py(u, z):
            return -D + 0.09 * math.sin(math.tau * N * u) * (0.6 + 0.4 * (H - z) / H)

        grid = []
        for j in range(7):
            t = j / 6
            row = []
            for i in range(cols):
                u = i / (cols - 1)
                z = hem(u) + (H - 0.12 - hem(u)) * t
                row.append(Vector((-L / 2 + u * L, py(u, z), z)))
            grid.append(row)
        solid_sheet(a, "CleanFabric", grid, 0.07, "cin_velvet", keep=True)
        a.rbox("Board", (-L / 2 - 0.05, -D - 0.06, H - 0.16), (L / 2 + 0.05, 0.0, H), "cin_velvet", bev=0.05, seg=2)
        for sx in (-1, 1):
            xa, xb = sorted((sx * (L / 2 - 0.02), sx * (L / 2 + 0.06)))
            a.rbox(f"Return{sx}", (xa, -D - 0.05, 0.75), (xb, 0.0, H - 0.05), "cin_velvet", bev=0.03)
        a.rbox("Braid", (-L / 2 - 0.06, -D - 0.12, H - 0.36), (L / 2 + 0.06, -D - 0.02, H - 0.2), "cin_gold",
               bev=0.03)
        fr = [[], []]
        for i in range(0, cols, 2):
            u = i / (cols - 1)
            x, y, z = -L / 2 + u * L, py(u, hem(u)) - 0.06, hem(u)
            fr[0].append(Vector((x, y - 0.03, z - 0.22)))
            fr[1].append(Vector((x, y, z + 0.1)))
        solid_sheet(a, "Fringe", fr, 0.05, "cin_gold")
        for k in range(swags + 1):
            x = -L / 2 + L * k / swags
            x = max(-L / 2 + 0.25, min(L / 2 - 0.25, x))
            tassel(a, f"Tassel{k}", x, -D - 0.05, 0.85, L=0.8, r=0.15, seg=8, per=1)
        no_collide(a)
        a.rec["notes"] = (
            f"Velvet valance (pelmet), {L:.0f} long x {H} tall x ~{D + 0.15:.2f} deep, three swags on the hem, gold "
            "braid, fringe cord and tassels. Wall pivot (back centre): hang it on the wall above the curtains / "
            "screen. CinemaValance_CleanFabric = the pleated front (steam). Non-colliding.")


# ------------------------------------------------------------------ wall up-light
def wall_light(lib, name="CinemaAudWallLight"):
    with lib.asset(name, category="CinemaAuditorium", collision="Box", pivot="wall") as a:
        a.rbox("Plate", (-0.42, -0.05, 0.0), (0.42, 0.0, 1.0), "brass", bev=0.02)
        a.rbox("Plate2", (-0.3, -0.08, 0.08), (0.3, -0.03, 0.92), "brass", bev=0.015)
        cy = -0.06
        bowl = smooth_profile([(0.04, 0.22), (0.2, 0.31), (0.36, 0.5), (0.45, 0.88)], 2)
        half_lathe(a, "Bowl", [(0.0, 0.2)] + bowl + [(0.45, 0.9), (0.42, 0.9), (0.33, 0.52), (0.0, 0.26)],
                   "cin_frost", seg=12, loc=(0, cy, 0))
        a.rbox("Fin", (-0.06, -0.16, 0.02), (0.06, -0.03, 0.34), "brass", bev=0.02)
        for z, r in ((0.5, 0.36), (0.74, 0.432)):
            ring = [(r + 0.025 * math.cos(t), z + 0.025 * math.sin(t)) for t in
                    (math.tau * (k + 0.5) / 4 for k in range(4))]
            half_lathe(a, f"Rib{z}", ring, "brass", seg=10, loc=(0, cy, 0), closed=True)
        half_lathe(a, "Finial", [(0.0, 0.0), (0.06, 0.02), (0.04, 0.12), (0.09, 0.22), (0.0, 0.24)],
                   "brass", seg=6, loc=(0, cy, 0))
        half_lathe(a, "Glow", [(0.0, 0.84), (0.425, 0.84)], "cin_glow", seg=12, loc=(0, cy, 0))
        no_collide(a)
        a.light("Glow", brightness=0.3, range_=12, color="FFD9A8")
        a.rec["notes"] = (
            "Art deco half-bowl wall up-light, 1.0 wide x 1.0 tall x 0.5 deep, wall pivot (back centre). Mount with "
            "the centre at y = 21.5 (12 of them round the auditorium). Glow disc = Neon; soft PointLight 0.3, range 12. "
            "Non-colliding.")


if __name__ == "__main__":
    lib = Library("gen_cinema_screen")
    screen(lib)
    screen_torn(lib)
    curtain(lib)
    valance(lib)
    wall_light(lib)
    lib.finish()
