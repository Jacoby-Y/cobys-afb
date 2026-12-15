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

Big Boy Movies v2 (single-screen auditorium: 42 tall, screen 28 tall on a 3-tall stage), added 2026-12-14:
Brief - CinemaScreenTorn66 66 x 28 (frame) x ~4.4 deep (rear braces): the CinemaScreenTorn build at the new size.
  Black masking frame (bars 1.0 x 0.4, brass line top and bottom) round a 64 x 26 matte white screen; steel truss
  behind (posts every 8, three rails, four kick braces to floor plates). The van came through the bottom centre:
  a ragged hole ~16 wide x ~12 tall (x -8.6..8.4, up to z ~12.5), bottom bar and bottom rail broken, two bent bar
  pieces pushed forward, 9 curling torn strips (kept parts Curl01..09) round the hole edge. Pivot = bottom of the
  frame (= stage top). Silhouette: huge black-edged rectangle with a jagged arch bitten out of the bottom middle.
Brief - CinemaScreenFlap66 ~5 x 6: a big torn sheet of screen vinyl that drapes down from the top of the hole,
  curling forward, two soft folds, ragged tapering hem. One kept part (_CleanFlap). Hang it from its top edge.
Brief - CinemaScreenSpeaker 4.5 x 3.75 x 9: behind-screen 2-way cinema speaker: black bass cabinet with two 15"
  woofers (dust caps, surrounds, steel-black frames) and two tuned port slots, a big hollow constant-directivity horn
  on top (flat bottom resting on the cabinet, flaring 4.3 x 3.0 at the mouth), a compression driver behind the horn
  throat, on a low black steel stand (runners, posts, rails). Silhouette: tall black box with a flared horn mouth.
Brief - CinemaSubwoofer 6 x 3 x 4: black floor sub cabinet, two 18" drivers side by side, full-width port slot
  under them, steel corner protectors on the front, recessed side handles, rubber feet.
Brief - CinemaProjector 4 x ~4.9 x 5.7: digital cinema projector on its pedestal. Pedestal 4 x 4.2 x 3: dark
  console with a recessed kick, front access door with handle, side vent slots, steel top plate, levelling feet.
  Projector 3.2 x 3.9 x 2.3 light-grey body on rubber pads: black front fascia, lens barrel (mount ring, ribbed
  focus ring, hood, dark glass) off-centre to the left at the front (-Y), front and side vent louvres, raised lamp
  house at the back top with an exhaust collar, side control panel with a small display. One asset, pivot at the
  pedestal bottom. Budget: speaker / sub / projector <= 4,000 (appliance), torn screen <= 4,000 (hero).
"""

import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R, bbox, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_bath import no_collide  # noqa: E402

PALETTE.update({
    "cin_mask": ("141315", 0.95, 0.0, "SmoothPlastic", 0),     # black velvet masking
    "cin_screen": ("E9E8E2", 0.7, 0.0, "SmoothPlastic", 0),    # matte perforated screen vinyl
    "cin_velvet": ("6E1019", 0.95, 0.0, "SmoothPlastic", 0),   # deep red curtain velvet
    "cin_gold": ("D2A444", 0.4, 0.6, "SmoothPlastic", 0),      # gold rope / tassels / braid
    "cin_frost": ("F2E4CC", 0.3, 0.0, "Glass", 0.15),          # frosted light shell
    "cin_glow": ("FFD9A0", 0.3, 0.0, "Neon", 0),               # warm glow
    "cinx_proj": ("B9BDC2", 0.45, 0.1, "SmoothPlastic", 0),    # projector body light grey
    "cinx_lens": ("16222C", 0.05, 0.3, "Glass", 0.1),          # projector lens glass, blue-black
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


# ------------------------------------------------------------------ v2: 66 x 28 torn screen + flap
W66, H66, FB66 = 66.0, 28.0, 1.0
SW66 = W66 - 2 * FB66            # screen surface 64 x 26
HOLE66 = (-8.6, 8.4)             # hole x range at the bottom
HTOP66 = 11.6                    # nominal hole top above the pivot (the tear wanders up to ~12.8)
FLAP66_X = -0.3                  # where CinemaScreenFlap66 is meant to hang (x from the screen centre)
_flap66_hang = {}


def peel(a, role, x, y, ztop, w=2.4, h=1.9, curl=1.2, tilt=0.0, seed=0):
    """Torn strip of screen vinyl peeling forward (-Y) off a tear edge: wide, only slightly tapered, rolling
    forward toward its ragged tip (the CinemaScreenTorn66 version of flap(): reads as peeled, not as teeth)."""
    cols, rows = 5, 6
    grid = []
    rot = Matrix.Rotation(tilt, 3, "Y")
    for j in range(rows + 1):
        t = j / rows
        half = w / 2 * (1 - 0.3 * t)
        row = []
        for i in range(cols + 1):
            u = i / cols * 2 - 1
            py = -0.6 * curl * h * t ** 2.2 - 0.1 * u * u * t   # rolls forward toward the tip
            pz = -h * t * (1 - 0.22 * curl * t)
            if j == rows:
                pz += 0.22 * math.sin(seed * 2.1 + i * 2.9)
            row.append(rot @ Vector((u * half + 0.08 * math.sin(seed + i * 1.7) * t, py, pz)) + Vector((x, y, ztop)))
        grid.append(row)
    return solid_sheet(a, role, grid, 0.05, "cin_screen", keep=True, sharp=None)


def screen_torn66(lib, name="CinemaScreenTorn66"):
    with lib.asset(name, category="CinemaAuditorium", collision="Box") as a:
        W2, top0 = W66 / 2, H66 - FB66
        x0, x1 = HOLE66
        bl, br = x0 - 0.9, x1 + 0.9                  # bottom bar broken off here
        a.rbox("BarBottomL", (-W2, -0.2, 0.0), (bl, 0.2, FB66), "cin_mask", bev=0.06, seg=2)
        a.rbox("BarBottomR", (br, -0.2, 0.0), (W2, 0.2, FB66), "cin_mask", bev=0.06, seg=2)
        a.rbox("BarTop", (-W2, -0.2, top0), (W2, 0.2, H66), "cin_mask", bev=0.06, seg=2)
        for sx in (-1, 1):
            xa, xb = sorted((sx * SW66 / 2, sx * W2))
            a.rbox(f"BarSide{sx}", (xa, -0.2, FB66 - 0.05), (xb, 0.2, top0 + 0.05), "cin_mask", bev=0.06, seg=2)
        a.rbox("LineTop", (-W2 + 0.4, -0.24, top0 + 0.44), (W2 - 0.4, -0.16, top0 + 0.56), "brass", bev=0.02)
        a.rbox("LineBotL", (-W2 + 0.4, -0.24, 0.44), (bl - 0.2, -0.16, 0.56), "brass", bev=0.02)
        a.rbox("LineBotR", (br + 0.2, -0.24, 0.44), (W2 - 0.4, -0.16, 0.56), "brass", bev=0.02)
        # rear truss: posts every 8 (the two by the hole moved out to +-9.6), rails, kick braces
        for x in (-32.0, -24.0, -16.0, -9.6, 9.6, 16.0, 24.0, 32.0):
            a.rbox(f"Post{x}", (x - 0.15, 0.12, 0.0), (x + 0.15, 0.42, top0 + 0.8), "blk_metal", bev=0.03)
        a.rbox("RailBotL", (-32.2, 0.4, 0.5), (-9.45, 0.62, 0.75), "blk_metal", bev=0.03)
        a.rbox("RailBotR", (9.45, 0.4, 0.5), (32.2, 0.62, 0.75), "blk_metal", bev=0.03)
        for z in (13.6, 20.4, top0 + 0.3):
            a.rbox(f"Rail{z}", (-32.2, 0.4, z), (32.2, 0.62, z + 0.25), "blk_metal", bev=0.03)
        braces = (-32.0, -16.0, 16.0, 32.0)
        for x in braces:
            a.tube(f"Brace{x}", (x, 0.35, 15.0), (x, 4.15, 0.12), 0.12, 0.12, "blk_metal", seg=8)
            a.rbox(f"Plate{x}", (x - 0.45, 3.7, 0.0), (x + 0.45, 4.5, 0.12), "blk_metal", bev=0.03)
        # screen: one sheet with a ragged arch torn out of the bottom middle
        zb, zt = FB66 - 0.1, top0 + 0.1
        cl, cr = (x0 + 1.3, HTOP66 - 0.9), (x1 - 1.1, HTOP66 - 0.5)
        left = [(x0, zb)] + jag((x0, zb), cl, 14, 1.4, 11, 1) + [cl]
        top = jag(cl, cr, 22, 1.3, 13, 1)
        right = [cr] + jag(cr, (x1, zb), 14, 1.4, 17, 1) + [(x1, zb)]
        xs = SW66 / 2 + 0.15
        slab(a, "ScreenFace", [(-xs, zb)] + left + top + right + [(xs, zb), (xs, zt), (-xs, zt)], 0.0, 0.08,
             "cin_screen", keep=True)
        hem = [cl] + top + [cr]

        def hem_z(x):
            return min(hem, key=lambda p: abs(p[0] - x))[1]
        _flap66_hang["z"] = hem_z(FLAP66_X) + 0.35
        # torn strips curling forward off the hole edge (kept, non-colliding)
        k = 0
        for x in (-6.4, -4.3, 3.3, 5.7):
            k += 1
            peel(a, f"Curl{k:02d}", x, 0.05, hem_z(x) + 0.4, w=2.3, h=1.9 + 0.3 * (k % 2), curl=1.0 + 0.2 * (k % 3),
                 tilt=R(7 * math.sin(k * 1.7)), seed=k + 20)
        for side, edge in ((-1, left), (1, right)):
            for zf in ((3.6, 7.8) if side < 0 else (4.8, 9.0)):
                px = next(p0[0] + (p1[0] - p0[0]) * (zf - p0[1]) / (p1[1] - p0[1])
                          for p0, p1 in zip(edge, edge[1:]) if min(p0[1], p1[1]) <= zf <= max(p0[1], p1[1])
                          and p0[1] != p1[1])
                k += 1
                peel(a, f"Curl{k:02d}", px - side * 0.45, 0.05, zf, w=1.8, h=2.0, curl=1.0 + 0.2 * (k % 2),
                     tilt=R(-side * (14 + 5 * (k % 3))), seed=k + 20)
        k += 1   # one long strip peeling down from the top of the arch, left of the big flap
        peel(a, f"Curl{k:02d}", -3.0, 0.05, hem_z(-3.0) + 0.4, w=1.5, h=3.4, curl=0.9, tilt=R(-5), seed=k + 20)
        ncurl = k
        # bottom-bar pieces bent forward by the van
        bar_path(a, "BentBarL", [(bl - 0.3, 0.0, 0.5), (bl + 1.3, -0.15, 0.5), (bl + 2.5, -1.0, 0.52),
                                 (bl + 3.1, -2.8, 0.5), (bl + 2.8, -3.7, 0.5)], 0.5, 0.2, "cin_mask")
        bar_path(a, "BentBarR", [(br + 0.3, 0.0, 0.5), (br - 1.2, -0.2, 0.5), (br - 2.4, -1.2, 0.52),
                                 (br - 2.9, -2.9, 0.5), (br - 2.6, -3.6, 0.5)], 0.5, 0.2, "cin_mask")
        no_collide(a, *[f"Curl{i:02d}" for i in range(1, ncurl + 1)], *[f"Brace{x}" for x in braces])
        a.rec["notes"] = (
            f"Crash-torn movie screen, 66 wide x 28 tall frame (black masking bars 1.0 x 0.4, brass line top and "
            f"bottom), screen surface 64 x 26 (CinemaScreenTorn66_ScreenFace, matte white, kept). Pivot = bottom of the "
            f"frame: stand it on the stage top. The van tore a ragged hole out of the bottom centre: x {x0}..{x1} "
            f"from the centre, up to ~{HTOP66:.1f}-12.8 above the pivot; the bottom bar and bottom truss rail are "
            f"broken there and two bent bar pieces (BentBarL / R) stick out up to 3.7 in front. Steel truss and kick "
            f"braces behind: keep ~4.5 clear behind the frame. {ncurl} torn strips curl forward off the hole edge "
            f"(CinemaScreenTorn66_Curl01..{ncurl:02d}, kept, non-colliding; each hangs from its highest edge). Hang "
            f"CinemaScreenFlap66 in the hole (see its notes).")


def screen_flap66(lib, name="CinemaScreenFlap66", w=5.0, h=6.0):
    with lib.asset(name, category="CinemaAuditorium", collision="Box") as a:
        cols, rows = 10, 12
        grid = []
        for j in range(rows + 1):
            t = j / rows                                       # 0 = attached top edge, 1 = hem
            half = w / 2 * (1 - 0.28 * t)
            twist = Matrix.Rotation(0.3 * t * t, 3, "Z")
            row = []
            for i in range(cols + 1):
                u = i / cols * 2 - 1
                fold = 0.4 * t * math.sin(math.pi * (u + 1) * 1.5)       # two soft folds, deeper toward the hem
                py = -1.3 * t * t - fold - 0.2 * u * u * t
                pz = h * (1 - t) + 0.35 * t ** 3
                if j == rows:                                             # ragged torn hem (less than a row step)
                    pz += 0.2 * math.sin(i * 2.7 + 1.3) + 0.12 * math.sin(i * 5.3)
                px = u * half + 0.15 * math.sin(math.pi * t)
                if i in (0, cols) and 0 < j:                              # torn side edges
                    px += 0.12 * math.sin(j * 2.3 + i) * t
                row.append(twist @ Vector((px, py, pz)))
            grid.append(row)
        solid_sheet(a, "CleanFlap", grid, 0.05, "cin_screen", keep=True, sharp=None)
        no_collide(a)
        bpy_update()
        lo, hi = bbox(a.parts)
        top_z = h - lo.z
        cy = (lo.y + hi.y) / 2
        hz = _flap66_hang.get("z", HTOP66)
        a.rec["notes"] = (
            f"Big torn sheet of screen vinyl ({w:.0f} wide at the top, ~{h:.0f} long) that drapes down from the top of "
            f"the CinemaScreenTorn66 hole, curling forward toward the seats. CinemaScreenFlap66_CleanFlap (kept, "
            f"non-colliding). Its straight top edge is the attached edge: {top_z:.2f} above the pivot and "
            f"{-cy:+.2f} from the pivot centre along the front axis (+ = toward the back). To hang it: same rotation as "
            f"the screen, pivot at screen pivot + ({FLAP66_X} across, {hz - top_z:.2f} up, {cy + 0.04:.2f} toward the "
            f"front), so the top edge sits {hz:.2f} up, overlapping the hole's torn top edge. To sway it, rotate a few "
            f"degrees about the top edge.")


def bpy_update():
    import bpy
    bpy.context.view_layer.update()


# ------------------------------------------------------------------ v2: speakers, subwoofer, projector
FR = (R(90), 0, 0)      # lathe +Z -> -Y (faces the front)
BK = (R(-90), 0, 0)     # lathe +Z -> +Y


def driver(a, role, x, y, z, r):
    """Cone driver on a baffle whose front face is at y: steel-black frame ring, rubber surround rolling into a
    shallow cone, grey dust cap. Everything sits in front of the baffle (z of the profile = distance out)."""
    a.lathe(role + "Frame", [(r * 0.88, -0.02), (r * 1.06, -0.02), (r * 1.06, 0.08), (r * 1.0, 0.15),
                             (r * 0.88, 0.15)], "blk_metal", seg=24, loc=(x, y, z), rot=FR, closed=True)
    cone = [(0.0, -0.02), (r * 0.93, -0.02)] + smooth_profile(
        [(r * 0.93, 0.12), (r * 0.87, 0.2), (r * 0.8, 0.12), (r * 0.3, 0.04)], 2)
    a.lathe(role + "Cone", cone + [(0.0, 0.03)], "rubber", seg=24, loc=(x, y, z), rot=FR)
    a.lathe(role + "Cap", [(0.0, 0.02), (r * 0.3, 0.02), (r * 0.27, 0.08), (r * 0.17, 0.13), (0.0, 0.15)],
            "steel_dk", seg=16, loc=(x, y, z), rot=FR)


def horn(a, role, y0, y1, zb, hw0, ht0, hw1, ht1, wall, swatch, n=5):
    """Hollow flared horn, flat bottom at zb: mouth (2*hw0 x ht0) at y0, throat (2*hw1 x ht1) at y1."""
    bm = bmesh.new()
    outer, inner = [], []
    for k in range(n + 1):
        t = k / n
        f = (1 - t) ** 2
        hw, ht = hw1 + (hw0 - hw1) * f, ht1 + (ht0 - ht1) * f
        yo = y0 + (y1 - y0) * t
        yi = y0 + (y1 - wall - y0) * t
        outer.append([bm.verts.new(p) for p in ((-hw, yo, zb), (hw, yo, zb), (hw, yo, zb + ht), (-hw, yo, zb + ht))])
        iw, it = hw - wall, ht - wall
        inner.append([bm.verts.new(p) for p in ((-iw, yi, zb + wall), (iw, yi, zb + wall), (iw, yi, zb + it),
                                                (-iw, yi, zb + it))])
    for rings in (outer, inner):
        for A, B in zip(rings, rings[1:]):
            for i in range(4):
                bm.faces.new((A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]))
        bm.faces.new(rings[-1])
    for i in range(4):
        bm.faces.new((outer[0][i], outer[0][(i + 1) % 4], inner[0][(i + 1) % 4], inner[0][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.9]
    bmesh.ops.bevel(bm, geom=sharp, offset=0.03, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES",
                    clamp_overlap=True)
    return a._finish(role, bm, swatch, recalc=False)


def screen_speaker(lib, name="CinemaScreenSpeaker"):
    with lib.asset(name, category="CinemaAuditorium", collision="Box") as a:
        # low steel stand: two runners, four posts, two cross rails
        for sx in (-1, 1):
            a.rbox(f"Runner{sx}", (sx * 1.9 - 0.15, -1.55, 0.0), (sx * 1.9 + 0.15, 1.55, 0.14), "blk_metal",
                   bev=0.03)
            for sy in (-1, 1):
                a.rbox(f"Leg{sx}{sy}", (sx * 1.9 - 0.1, sy * 1.3 - 0.1, 0.12), (sx * 1.9 + 0.1, sy * 1.3 + 0.1, 0.8),
                       "blk_metal", bev=0.02)
        for sy in (-1, 1):
            a.rbox(f"Rail{sy}", (-2.02, sy * 1.3 - 0.09, 0.64), (2.02, sy * 1.3 + 0.09, 0.82), "blk_metal", bev=0.03)
        # bass cabinet + baffle, two 15" woofers, two port slots
        zc0, zc1 = 0.8, 5.9
        a.rbox("Cabinet", (-2.25, -1.6, zc0), (2.25, 1.6, zc1), "black", bev=0.07, seg=2)
        a.rbox("Baffle", (-2.15, -1.65, zc0 + 0.1), (2.15, -1.55, zc1 - 0.1), "panel_dk", bev=0.03)
        for k, z in enumerate((2.2, 4.4)):
            driver(a, f"Woofer{k}", -0.35, -1.65, z, 0.95)
        for k, z in enumerate((1.25, 3.45)):
            a.rbox(f"Port{k}", (1.0, -1.69, z), (1.95, -1.6, z + 1.5), "rubber", bev=0.04)
        a.rbox("Badge", (1.1, -1.69, 5.2), (1.85, -1.64, 5.45), "steel_dk", bev=0.015)
        a.rbox("Terminal", (-0.45, 1.55, 1.5), (0.45, 1.66, 2.2), "steel_dk", bev=0.02)
        # constant-directivity horn on top with a compression driver behind the throat
        zb = zc1 - 0.02
        y1 = 1.25
        horn(a, "Horn", -1.62, y1, zb, 2.15, 3.0, 0.5, 0.9, 0.12, "black")
        a.lathe("Driver", [(0.0, 0.0), (0.42, 0.0), (0.42, 0.1), (0.55, 0.12), (0.55, 0.62), (0.48, 0.74),
                           (0.3, 0.84), (0.0, 0.86)], "blk_metal", seg=16, loc=(0, y1 - 0.05, zb + 0.45), rot=BK)
        # steel corner protectors on the cabinet front (also lift the read of the black box)
        for sx in (-1, 1):
            for z0, z1 in ((zc0 - 0.04, zc0 + 0.3), (zc1 - 0.3, zc1 + 0.02)):
                xa, xb = sorted((sx * 2.0, sx * 2.27))
                a.rbox(f"Corner{sx}{z0}", (xa, -1.68, z0), (xb, -1.36, z1), "steel_dk", bev=0.04, seg=2)
        no_collide(a, "Port0", "Port1", "Badge", "Terminal")
        a.rec["notes"] = (
            "Behind-screen cinema speaker, 4.5 wide x 3.75 deep x 8.9 tall: black bass cabinet with two 15\" woofers "
            "and two port slots, a big hollow horn on top (mouth 4.3 x 3.0), compression driver behind, on a low black "
            "steel stand. Front (horn mouth, woofers) = -Y: face it at the screen. Three of them behind "
            "CinemaScreenTorn66 (left, centre, right), ~1-2 studs behind the screen's truss.")


def subwoofer(lib, name="CinemaSubwoofer"):
    with lib.asset(name, category="CinemaAuditorium", collision="Box") as a:
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.lathe(f"Foot{sx}{sy}", [(0.0, 0.0), (0.22, 0.0), (0.22, 0.12), (0.16, 0.2), (0.0, 0.2)], "rubber",
                        seg=10, loc=(sx * 2.6, sy * 1.1, 0))
        a.rbox("Cabinet", (-3.0, -1.45, 0.17), (3.0, 1.5, 4.0), "black", bev=0.08, seg=2)
        a.rbox("Baffle", (-2.9, -1.5, 0.27), (2.9, -1.4, 3.9), "panel_dk", bev=0.03)
        for k, x in enumerate((-1.48, 1.48)):
            driver(a, f"Woofer{k}", x, -1.5, 2.4, 1.08)
        a.rbox("Port", (-2.6, -1.54, 0.45), (2.6, -1.45, 0.92), "rubber", bev=0.04)
        # steel corner protectors on the front corners
        for sx in (-1, 1):
            for z0, z1 in ((0.12, 0.5), (3.67, 4.05)):
                xa, xb = sorted((sx * 2.74, sx * 3.05))
                a.rbox(f"Corner{sx}{z0}", (xa, -1.52, z0), (xb, -1.18, z1), "steel_dk", bev=0.04, seg=2)
            # recessed side handle: steel cup plate with a black grip slot
            xa, xb = sorted((sx * 2.97, sx * 3.04))
            a.rbox(f"HandlePlate{sx}", (xa, -0.55, 2.7), (xb, 0.55, 3.35), "steel_dk", bev=0.02)
            xa, xb = sorted((sx * 3.02, sx * 3.06))
            a.rbox(f"HandleSlot{sx}", (xa, -0.38, 2.88), (xb, 0.38, 3.12), "black", bev=0.01)
        for sx in (-1, 1):
            for z0, z1 in ((0.12, 0.5), (3.67, 4.05)):
                xa, xb = sorted((sx * 2.74, sx * 3.05))
                a.rbox(f"BCorner{sx}{z0}", (xa, 1.2, z0), (xb, 1.55, z1), "steel_dk", bev=0.04, seg=2)
        a.rbox("Terminal", (-0.5, 1.45, 1.0), (0.5, 1.56, 1.7), "steel_dk", bev=0.02)
        for k in range(2):
            a.lathe(f"Jack{k}", [(0.0, 0.0), (0.12, 0.0), (0.12, 0.08), (0.0, 0.08)], "black", seg=10,
                    loc=(-0.2 + 0.4 * k, 1.54, 1.35), rot=BK)
        no_collide(a, "Port")
        a.rec["notes"] = (
            "Cinema subwoofer cabinet 6.1 wide x 3.05 deep x 4.05 tall: two 18\" drivers side by side, a port slot "
            "under them, steel corner protectors, recessed side handles, rubber feet. Front (drivers) = -Y. Stand "
            "on the auditorium floor or the stage behind/under the screen.")


def projector(lib, name="CinemaProjector"):
    with lib.asset(name, category="CinemaAuditorium", collision="Box") as a:
        # pedestal: levelling feet, recessed kick, dark console, front access door, side vents, steel top plate
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.lathe(f"Foot{sx}{sy}", [(0.0, 0.0), (0.18, 0.0), (0.18, 0.05), (0.07, 0.08), (0.07, 0.14),
                                          (0.0, 0.14)], "steel", seg=10, loc=(sx * 1.6, sy * 1.75, 0))
        a.rbox("Kick", (-1.8, -1.9, 0.1), (1.8, 1.9, 0.3), "black", bev=0.03)
        a.rbox("Console", (-1.9, -2.0, 0.26), (1.9, 2.0, 2.86), "panel_dk", bev=0.06, seg=2)
        a.rbox("Top", (-2.0, -2.1, 2.82), (2.0, 2.1, 3.0), "steel_dk", bev=0.04, seg=2)
        a.rbox("Door", (-1.55, -2.05, 0.45), (1.55, -1.97, 2.62), "blk_metal", bev=0.03)
        a.rbox("DoorHandle", (1.2, -2.12, 1.25), (1.3, -2.03, 1.95), "steel", bev=0.03)
        for sx in (-1, 1):
            for k in range(4):
                xa, xb = sorted((sx * 1.88, sx * 1.95))
                a.rbox(f"PVent{sx}{k}", (xa, -1.3, 1.95 + 0.17 * k), (xb, 1.3, 2.04 + 0.17 * k), "black", bev=0.015)
        # projector body on rubber pads
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.rbox(f"Pad{sx}{sy}", (sx * 1.3 - 0.18, sy * 1.5 - 0.18, 2.98), (sx * 1.3 + 0.18, sy * 1.5 + 0.18, 3.1),
                       "rubber", bev=0.03)
        zb, zt = 3.08, 5.35
        a.rbox("Body", (-1.6, -1.9, zb), (1.6, 1.9, zt), "cinx_proj", bev=0.12, seg=2)
        a.rbox("Fascia", (-1.52, -1.97, zb + 0.1), (1.52, -1.85, zt - 0.1), "black", bev=0.04)
        # lens: mount, barrel, focus ring, hood, dark glass (off-centre left, like most cinema projectors)
        lx, lz = -0.7, 4.2
        a.lathe("Lens", [(0.0, 0.0), (0.58, 0.0), (0.58, 0.12), (0.44, 0.16), (0.42, 0.95), (0.47, 1.0),
                         (0.5, 1.18), (0.5, 1.3), (0.45, 1.3), (0.4, 1.2), (0.0, 1.2)], "blk_metal", seg=20,
                loc=(lx, -1.95, lz), rot=FR)
        for k, z in enumerate((0.3, 0.66)):     # zoom and focus rings (rubber grips)
            a.lathe(f"Ring{k}", [(0.41, z), (0.47, z + 0.03), (0.47, z + 0.2), (0.41, z + 0.23)], "rubber", seg=20,
                    loc=(lx, -1.95, lz), rot=FR, closed=True)
        a.lathe("Glass", [(0.0, 1.18), (0.41, 1.18), (0.41, 1.21), (0.3, 1.24), (0.0, 1.25)], "cinx_lens", seg=16,
                loc=(lx, -1.95, lz), rot=FR)
        # front intake grille: dark panel with steel louvres
        a.rbox("FGrille", (0.05, -2.0, 3.45), (1.4, -1.93, 5.0), "rubber", bev=0.02)
        for k in range(6):
            z = 3.58 + 0.25 * k
            a.rbox(f"FLouvre{k}", (0.1, -2.05, z), (1.35, -1.97, z + 0.1), "steel_dk", bev=0.02)
        # side louvres on both sides, control panel with a small display on +X
        for sx in (-1, 1):
            xa, xb = sorted((sx * 1.56, sx * 1.64))
            a.rbox(f"SGrille{sx}", (xa, -1.4, 3.5), (xb, 0.6, 4.95), "black", bev=0.02)
            xa, xb = sorted((sx * 1.6, sx * 1.68))
            for k in range(6):
                z = 3.6 + 0.23 * k
                a.rbox(f"SLouvre{sx}{k}", (xa, -1.35, z), (xb, 0.55, z + 0.09), "cinx_proj", bev=0.02)
        a.rbox("Panel", (1.56, 0.85, 4.25), (1.66, 1.7, 5.05), "black", bev=0.02)
        a.rbox("Display", (1.62, 1.0, 4.6), (1.69, 1.55, 4.9), "display", bev=0.01)
        for k in range(3):
            a.lathe(f"Btn{k}", [(0.0, 0.0), (0.06, 0.0), (0.05, 0.05), (0.0, 0.06)], "steel", seg=8,
                    loc=(1.64, 1.05 + 0.22 * k, 4.4), rot=(0, R(90), 0))
        # lamp house on top at the back with an exhaust collar, rear connector panel
        a.rbox("LampHouse", (-1.15, -0.3, zt - 0.06), (1.15, 1.75, zt + 0.2), "cinx_proj", bev=0.06, seg=2)
        for k in range(4):
            a.rbox(f"TLouvre{k}", (-0.95, -0.15 + 0.2 * k, zt + 0.17), (0.95, -0.05 + 0.2 * k, zt + 0.23), "black",
                   bev=0.015)
        a.lathe("Exhaust", [(0.0, 0.0), (0.42, 0.0), (0.42, 0.05), (0.35, 0.08), (0.35, 0.22), (0.29, 0.22),
                            (0.29, 0.1), (0.0, 0.1)], "blk_metal", seg=20, loc=(0, 1.05, zt + 0.15))
        a.rbox("RearPanel", (-1.2, 1.85, 3.4), (1.2, 1.96, 4.6), "black", bev=0.02)
        for k in range(4):
            a.rbox(f"Jack{k}", (-0.9 + 0.5 * k, 1.93, 3.75), (-0.7 + 0.5 * k, 2.0, 3.95), "steel", bev=0.015)
        no_collide(a, *[f"FLouvre{k}" for k in range(6)], "FGrille", "Display", "Panel")
        a.rec["notes"] = (
            "Digital cinema projector on its pedestal, one asset, pivot = bottom of the pedestal (stand it on the "
            "booth floor). Pedestal 4.0 x 4.2 x 3.0 (front access door), projector body 3.2 x 3.8 x 2.3 on top "
            "(total height ~5.72). Lens at the front (-Y), off-centre 0.7 to the left, centre 4.2 above the pivot, "
            "glass front 1.3 in front of the body: aim the front at the projection port. Display = small blue status "
            "screen on the +X side panel.")


if __name__ == "__main__":
    lib = Library("gen_cinema_screen")
    screen(lib)
    screen_torn(lib)
    curtain(lib)
    valance(lib)
    wall_light(lib)
    screen_torn66(lib)
    screen_flap66(lib)
    screen_speaker(lib)
    subwoofer(lib)
    projector(lib)
    lib.finish()
