"""Cinema signs (Big Boy Movies theater): blade sign, marquee, lobby signs, poster case, lobby poster.

Sizes match the measured theater (Workspace.Map.StarlightCinema, renamed Big Boy Movies). Front = -Y,
1 unit = 1 stud. Every asset here is wall-mounted (pivot="wall": the back face is flat on the wall at y = 0
and the piece stands out toward -Y). The Studio installer puts a wall pivot at the CENTRE of the back face
(half the height up); each asset's notes say how far below that the bottom edge is.

Brief
- Art-deco neon signage, seen from the street (blade sign, marquee, poster cases) and across the lobby
  (concessions / tickets / screen signs, big poster). Style A clean realistic: black metal sign boxes, brass
  trim, ivory raised deco letters, thin neon tubes (warm red + amber) for the glow. Lettering reads
  "BIG BOY MOVIES" (the old name STARLIGHT is gone).
- Letters: deco_text() builds raised block letters from stroke centrelines (polylines), offset to a
  mitred outline, extruded and chamfered on the front edge (bevelled extruded strokes). Corners outside
  the letter box are clipped flat, which gives the flat-bottomed V / flat-topped M of deco lettering.
  Back faces are left open (they sit on a sign face), so a letter costs ~40-110 tris.
- CinemaBladeSign 1.4 x 20 x 5.1: "BIG BOY" stacked upright (big letters) on both faces, "MOVIES" across
  a framed band at the bottom of both faces, star topper, neon outline + leading-edge tube, 2 brackets.
- CinemaMarquee 37.4 x 5.3 x 7.8: fascia + side returns, gold cap and corner posts, letter board
  (_TextFace) 33 x 2.8, crest with "BIG BOY MOVIES", 114 chase bulbs in one part (_Bulbs), 39 soffit
  downlights (_Downlights, one soft light), tie rods to the wall.
- CinemaConcessionsSign 14 x 2, CinemaSelfServiceSign 7 x 1.6 ("TICKETS"), CinemaScreenSign 4.6 x 1.2
  ("SCREEN 1"): brass-rimmed black panels, raised letters, neon outline, brass speed lines.
- CinemaPosterCase 5.9 x 9.8 x 0.75 (+ lamp hood): brass frame, _ArtFace, _CleanGlass, hood with soft light.
- CinemaLobbyPoster 13.2 x 10.2: stepped brass frame, _ArtFace, neon edge tube.
- Budgets: hero props <= 4,000 tris; the marquee may reach ~6,000 because of its 114 bulbs.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_bath import join_parts, no_collide  # noqa: E402

PALETTE.update({
    "neon_red": ("E5402F", 0.3, 0.0, "Neon", 0),
    "neon_amber": ("FFB547", 0.3, 0.0, "Neon", 0),
    "sign_ivory": ("F2E6C6", 0.4, 0.0, "SmoothPlastic", 0),
    "cin_poster": ("2E2742", 0.6, 0.0, "SmoothPlastic", 0),
})

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


# ------------------------------------------------------------------ frames / prisms
def frame(U, OUT, T):
    """Placement matrix for flat work: local x -> U (reading direction), local -y -> OUT (out of the face),
    local z -> up. T = where local (0, 0, 0) goes."""
    V = OUT.cross(U)  # up, keeps the frame right-handed
    C = -OUT
    return Matrix(((U.x, C.x, V.x, T[0]), (U.y, C.y, V.y, T[1]), (U.z, C.z, V.z, T[2]), (0, 0, 0, 1)))


def face_frame(face, T):
    """Frames for the faces used here: '-Y' (front), '-X', '+X' (blade sign sides)."""
    T = Vector(T)
    if face == "-Y":
        return frame(X, -Y, T)
    if face == "-X":
        return frame(-Y, -X, T)
    return frame(Y, X, T)


def area2(poly):
    return sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly))) / 2


def offset_closed(poly, c):
    """Mitred inward offset of a CCW polygon by c."""
    out = []
    n = len(poly)
    for i in range(n):
        a, p, b = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
        e1, e2 = (p - a).normalized(), (b - p).normalized()
        n1, n2 = Vector((-e1.y, e1.x)), Vector((-e2.y, e2.x))
        m = n1 + n2
        m = m.normalized() if m.length > 1e-6 else n1
        k = max(m.dot(n1), 0.35)
        out.append(tuple(p + m * (c / k)))
    return out


def prism(a, role, poly, d, c, swatch, M, both=False, keep=False):
    """Polygon (x, z) extruded from local y = 0 to y = -d, chamfered by c on the front edge (and the back edge
    when both=True, which also caps the back). Without both the back stays open (it sits on a surface)."""
    if area2(poly) < 0:
        poly = poly[::-1]
    inner = offset_closed(poly, c)
    if both:
        rings = [(inner, 0.0), (poly, -c), (poly, -(d - c)), (inner, -d)]
    else:
        rings = [(poly, 0.0), (poly, -(d - c)), (inner, -d)]
    bm = bmesh.new()
    loops = [[bm.verts.new(M @ Vector((x, y, z))) for x, z in pts] for pts, y in rings]
    n = len(poly)
    for j in range(len(loops) - 1):
        A, B = loops[j], loops[j + 1]
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((A[i], A[i2], B[i2], B[i]))
    bm.faces.new(loops[-1])
    if both:
        bm.faces.new(list(reversed(loops[0])))
    return a._finish(role, bm, swatch, keep=keep, recalc=False)


# ------------------------------------------------------------------ deco letters
# stroke centrelines in a unit box (0..1 across the centreline span, 0..1 up); width factor per glyph
GLYPHS = {
    "B": (1.0, [[(0, 0), (0, 1), (0.72, 1), (0.95, 0.84), (0.95, 0.68), (0.74, 0.52), (0, 0.52)],
                [(0.5, 0.52), (0.78, 0.52), (1, 0.36), (1, 0.16), (0.78, 0), (0, 0)]]),
    "C": (0.95, [[(1, 1), (0.25, 1), (0, 0.78), (0, 0.22), (0.25, 0), (1, 0)]]),
    "E": (0.85, [[(1, 1), (0, 1), (0, 0), (1, 0)], [(0, 0.52), (0.78, 0.52)]]),
    "G": (1.0, [[(1, 0.84), (1, 1), (0.25, 1), (0, 0.78), (0, 0.22), (0.25, 0), (1, 0), (1, 0.48), (0.55, 0.48)]]),
    "I": (0.0, [[(0.5, 0), (0.5, 1)]]),
    "K": (1.0, [[(0, 0), (0, 1)], [(1, 1), (0.02, 0.36)], [(0.36, 0.6), (1, 0)]]),
    "M": (1.25, [[(0, 0), (0, 1), (0.5, 0.42), (1, 1), (1, 0)]]),
    "N": (1.0, [[(0, 0), (0, 1), (1, 0), (1, 1)]]),
    "O": (1.0, [[(0.5, 0), (0.25, 0), (0, 0.22), (0, 0.78), (0.25, 1), (0.5, 1)],
                [(0.5, 1), (0.75, 1), (1, 0.78), (1, 0.22), (0.75, 0), (0.5, 0)]]),
    "R": (1.0, [[(0, 0), (0, 1), (0.74, 1), (1, 0.82), (1, 0.68), (0.76, 0.5), (0, 0.5)], [(0.5, 0.5), (1, 0)]]),
    "S": (0.95, [[(1, 1), (0.22, 1), (0, 0.82), (0, 0.66), (0.22, 0.5), (0.78, 0.5), (1, 0.34), (1, 0.18),
                  (0.78, 0), (0, 0)]]),
    "T": (0.95, [[(0, 1), (1, 1)], [(0.5, 1), (0.5, 0)]]),
    "V": (1.05, [[(0, 1), (0.5, 0), (1, 1)]]),
    "Y": (1.05, [[(0, 1), (0.5, 0.46), (1, 1)], [(0.5, 0.52), (0.5, 0)]]),
    "1": (0.55, [[(0, 0.76), (0.62, 1), (0.62, 0)]]),
    " ": (0.55, []),
}


def glyph_width(ch, W, s):
    f = GLYPHS[ch][0]
    return s if f == 0 else W * f


def stroke_outline(pts, h, box):
    """Mitred outline polygon (CCW) of a polyline of half width h, clipped to box (x0, z0, x1, z1)."""
    P = [Vector(p) for p in pts]
    n = len(P)
    # square caps: open ends run on by h (then the box clip squares them off at the letter edge)
    P[0] = P[0] - (P[1] - P[0]).normalized() * h
    P[-1] = P[-1] + (P[-1] - P[-2]).normalized() * h
    left, right = [], []
    for i in range(n):
        if i == 0:
            e = (P[1] - P[0]).normalized()
            m, k = Vector((-e.y, e.x)), 1.0
        elif i == n - 1:
            e = (P[-1] - P[-2]).normalized()
            m, k = Vector((-e.y, e.x)), 1.0
        else:
            e1, e2 = (P[i] - P[i - 1]).normalized(), (P[i + 1] - P[i]).normalized()
            n1, n2 = Vector((-e1.y, e1.x)), Vector((-e2.y, e2.x))
            m = (n1 + n2)
            m = m.normalized() if m.length > 1e-6 else n1
            k = max(m.dot(n1), 0.3)
        left.append(P[i] + m * (h / k))
        right.append(P[i] - m * (h / k))
    poly = right + left[::-1]
    x0, z0, x1, z1 = box
    out = []
    for p in poly:
        q = (min(max(p.x, x0), x1), min(max(p.y, z0), z1))
        if not out or (abs(q[0] - out[-1][0]) > 1e-4 or abs(q[1] - out[-1][1]) > 1e-4):
            out.append(q)
    if len(out) > 2 and abs(out[0][0] - out[-1][0]) < 1e-4 and abs(out[0][1] - out[-1][1]) < 1e-4:
        out.pop()
    if area2(out) < 0:
        out = out[::-1]
    return out


def deco_letter(a, role, ch, x0, H, W, s, d, c, swatch, M):
    """One raised letter with its left edge at local x0, baseline at local z = 0."""
    w = glyph_width(ch, W, s)
    h = s / 2
    span_x, span_z = max(w - s, 0.0), H - s
    for k, pl in enumerate(GLYPHS[ch][1]):
        pts = [(x0 + h + u * span_x, h + v * span_z) for u, v in pl]
        poly = stroke_outline(pts, h, (x0, 0.0, x0 + w, H))
        prism(a, role, poly, d, c, swatch, M)
    return w


def text_width(txt, H, W, s, gap):
    return sum(glyph_width(ch, W, s) for ch in txt) + gap * (len(txt) - 1)


def deco_text(a, role, txt, H, swatch, M, W=None, s=None, gap=None, d=0.1, c=0.03, fit=None):
    """Centred line of raised deco letters: local x centred on 0, baseline at local z = 0. fit = max width
    (scales the letter widths and gaps down if the line is too long)."""
    W = W if W is not None else 0.62 * H
    s = s if s is not None else 0.17 * H
    gap = gap if gap is not None else 0.16 * H
    tw = text_width(txt, H, W, s, gap)
    if fit and tw > fit:
        f = fit / tw
        W, gap = W * f, gap * f
        tw = text_width(txt, H, W, s, gap)
    x = -tw / 2
    for ch in txt:
        x += deco_letter(a, role, ch, x, H, W, s, d, c, swatch, M) + gap
    return tw


def star_poly(R_, r_, n=5):
    return [((R_ if i % 2 == 0 else r_) * math.sin(math.pi * i / n),
             (R_ if i % 2 == 0 else r_) * math.cos(math.pi * i / n)) for i in range(2 * n)][::-1]


def neon_rect(a, role, M, x0, z0, x1, z1, r, swatch, lift=0.0, seg=6):
    """Rectangle of neon tube on a face (local coords, tube centre at local y = -lift)."""
    pts = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    for i in range(4):
        p, q = pts[i], pts[(i + 1) % 4]
        dx, dz = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dz)
        ex, ez = dx / L * r * 0.9, dz / L * r * 0.9   # overlap into the next tube so corners close
        a.tube(role, M @ Vector((p[0] - ex, -lift, p[1] - ez)), M @ Vector((q[0] + ex, -lift, q[1] + ez)), r, r,
               swatch, seg=seg)


def dome(a, role, loc, r, rot, seg=8, swatch="bulb"):
    """Low-poly bulb dome (half sphere) pointing along the rotated local +Z, base at loc."""
    prof = [(0.98 * r, -0.12 * r), (0.72 * r, 0.7 * r), (0.0, r)]
    return a.lathe(role, prof, swatch, seg=seg, loc=loc, rot=rot, keep=True)


def no_collide_swatch(a, *swatches):
    for ob in a.parts:
        if ob["swatch"] in swatches:
            ob["collide"] = False


# ------------------------------------------------------------------ CinemaBladeSign
def blade_sign(lib, name="CinemaBladeSign"):
    with lib.asset(name, category="CinemaSigns", collision="Box", pivot="wall", notes="") as a:
        hx = 0.58
        yb, yf = -0.7, -5.0           # body back / front (wall at y = 0)
        yc, dep = (yb + yf) / 2, yb - yf
        z0, z1 = 1.2, 17.2
        a.rbox("Body", (-hx, yf, z0), (hx, yb, z1), "blk_metal", bev=0.08, seg=2)
        # brass bands top and bottom, stepped finial below, stepped crown above, star topper
        a.rbox("BandBot", (-hx - 0.06, yf - 0.06, z0 - 0.05), (hx + 0.06, yb + 0.06, z0 + 0.25), "brass", bev=0.05)
        a.rbox("BandTop", (-hx - 0.06, yf - 0.06, z1 - 0.25), (hx + 0.06, yb + 0.06, z1 + 0.05), "brass", bev=0.05)
        a.rbox("Fin1", (-0.48, yf + 0.5, 0.55), (0.48, yb - 0.5, z0 + 0.02), "blk_metal", bev=0.06)
        a.rbox("Fin2", (-0.34, yf + 1.1, 0.0), (0.34, yb - 1.1, 0.6), "brass", bev=0.06)
        a.rbox("Crown1", (-0.5, yf + 0.4, z1), (0.5, yb - 0.4, 17.62), "blk_metal", bev=0.06)
        a.rbox("Crown2", (-0.38, yf + 1.0, 17.58), (0.38, yb - 1.0, 18.0), "brass", bev=0.06)
        a.rbox("StarStem", (-0.12, yc - 0.14, 17.95), (0.12, yc + 0.14, 18.45), "brass", bev=0.03)
        sd = 0.42
        Ms = frame(-Y, -X, (sd / 2, yc, 18.95))
        prism(a, "Star", star_poly(1.05, 0.45), sd, 0.06, "brass", Ms, both=True)
        Mi = frame(-Y, -X, (sd / 2 + 0.07, yc, 18.95))   # neon inner star, standing proud on both sides
        prism(a, "StarNeon", star_poly(0.62, 0.27), sd + 0.14, 0.04, "neon_amber", Mi, both=True)
        # brackets: bar from the wall plate into the body, diagonal brace, wall plate with bolts
        for zb in (5.0, 14.0):
            a.rbox("Bracket", (-0.18, -2.6, zb - 0.18), (0.18, 0.0, zb + 0.18), "blk_metal", bev=0.05)
            a.rbox("Plate", (-0.5, -0.16, zb - 0.9), (0.5, 0.0, zb + 0.4), "blk_metal", bev=0.04)
            a.tube("Brace", (0, -0.1, zb - 0.75), (0, -0.8, zb - 0.05), 0.08, 0.08, "blk_metal", seg=8)
            for bx, bz in ((-0.3, zb + 0.22), (0.3, zb + 0.22), (-0.3, zb - 0.72), (0.3, zb - 0.72)):
                a.lathe("Bolt", [(0, 0), (0.08, 0), (0.07, 0.07), (0, 0.09)], "brass", seg=6,
                        loc=(bx, -0.15, bz), rot=(R(90), 0, 0))
        # leading-edge neon (amber) and the two faces
        a.tube("EdgeNeon", (0, yf - 0.03, z0 + 0.35), (0, yf - 0.03, z1 - 0.35), 0.08, 0.08, "neon_amber", seg=8)
        for face, xs in (("-X", -hx), ("+X", hx)):
            # local x runs across the face (reading direction), local z = world z
            sgn = 1 if xs > 0 else -1
            M = face_frame(face, (xs - 0.01 * sgn, yc, 0.0))   # letter backs sit 0.01 into the face
            half = dep / 2
            # MOVIES band: brass frame bars + text
            a.rbox("BandFrameZ", *_face_box(face, xs, yc, -half + 0.12, half - 0.12, 3.35, 3.55, 0.06),
                   "brass", bev=0.025)
            deco_text(a, "Letters", "MOVIES", 0.95, "sign_ivory", _lift(M, 2.35 - 0.95 / 2), W=0.6, s=0.17,
                      gap=0.1, d=0.1, c=0.03, fit=3.0)
            # BIG BOY stacked upright
            word = "BIGBOY"
            slots = [3.95 + i * 1.86 for i in (6, 5, 4, 2, 1, 0)]
            for ch, zc in zip(word, slots):
                w = glyph_width(ch, 1.55, 0.27)
                Mz = M @ Matrix.Translation((0, 0, zc))
                deco_letter(a, "Letters", ch, -w / 2, 1.5, 1.55, 0.27, 0.13, 0.04, "sign_ivory", Mz)
            # neon outline: full face and the MOVIES band, plus a short divider between BIG and BOY
            neon_rect(a, "Neon", M, -half + 0.22, z0 + 0.42, half - 0.22, z1 - 0.42, 0.06, "neon_red", lift=0.03)
            neon_rect(a, "Neon", M, -half + 0.42, 1.55, half - 0.42, 3.15, 0.045, "neon_red", lift=0.02)
            a.tube("Neon", M @ Vector((-0.9, -0.03, 10.28)), M @ Vector((0.9, -0.03, 10.28)), 0.05, 0.05,
                   "neon_amber", seg=6)
        no_collide_swatch(a, "neon_red", "neon_amber", "sign_ivory")
        a.rec["notes"] = (
            "Vertical art-deco blade sign: 'BIG BOY' stacked upright (1.5 tall letters) and 'MOVIES' across the "
            "bottom band, raised ivory letters on BOTH faces (+X and -X); neon red outline tubes, amber leading-edge "
            "tube, amber neon star topper on a brass star. The back (+Y) is the wall: two brackets 2.6 long with "
            "wall plates at 5.0 and 14.0 above the bottom. Studio pivot = centre of the back face, which is 10.0 "
            "above the bottom edge (so in the theater, with the bottom at y = 14, pivot the model to y = 24). "
            "Neon and letters are non-colliding. No light object: the glow comes from the Neon parts.")


def _face_box(face, xs, yc, u0, u1, z0, z1, t):
    """lo / hi corners of a thin box on a side face (u runs along the face from front to back)."""
    sgn = 1 if xs > 0 else -1
    if face == "-X":   # reading direction = -Y
        ys = (yc - u1, yc - u0)
    else:
        ys = (yc + u0, yc + u1)
    xa, xb = sorted((xs - sgn * 0.02, xs + sgn * t))
    return (xa, ys[0], z0), (xb, ys[1], z1)


def _lift(M, z):
    return M @ Matrix.Translation((0, 0, z))


# ------------------------------------------------------------------ CinemaMarquee
def marquee(lib, name="CinemaMarquee"):
    with lib.asset(name, category="CinemaSigns", collision="Box", pivot="wall", notes="") as a:
        fy0, fy1 = -7.6, -6.8      # fascia front / back
        a.rbox("Fascia", (-18.0, fy0, 0.0), (18.0, fy1, 3.8), "blk_metal", bev=0.06, seg=2)
        for s in (-1, 1):
            a.rbox("SideReturn", (min(s * 17.2, s * 18.0), fy0 + 0.2, 0.0), (max(s * 17.2, s * 18.0), -0.3, 3.8),
                   "blk_metal", bev=0.06, seg=2)
            # gold corner posts with a stepped cap
            a.rbox("CornerPost", (min(s * 17.9, s * 18.7), -7.8, 0.0), (max(s * 17.9, s * 18.7), -6.5, 4.12),
                   "brass", bev=0.06, seg=2)
            a.rbox("CornerCap", (min(s * 18.0, s * 18.6), -7.7, 4.08), (max(s * 18.0, s * 18.6), -6.6, 4.5),
                   "brass", bev=0.05)
        # canopy slab (soffit) and the wall ledger
        a.rbox("Canopy", (-17.25, -6.9, 0.3), (17.25, -0.25, 3.72), "blk_metal", bev=0.05)
        a.rbox("Soffit", (-17.15, -6.85, 0.26), (17.15, -0.3, 0.32), "paint_w", bev=0.02)
        a.rbox("Ledger", (-17.4, -0.3, 0.2), (17.4, 0.0, 1.6), "blk_metal", bev=0.05)
        # gold cap round the top of the fascia + gold bottom edge
        a.rbox("Cap", (-18.0, -7.75, 3.78), (18.0, -6.65, 4.1), "brass", bev=0.05)
        for s in (-1, 1):
            a.rbox("CapSide", (min(s * 17.1, s * 18.1), -6.75, 3.78), (max(s * 17.1, s * 18.1), -0.25, 4.1),
                   "brass", bev=0.05)
        # letter board: brass frame + changeable text face
        a.rbox("BoardFrame", (-16.65, -7.7, 0.42), (16.65, -7.55, 3.38), "brass", bev=0.04)
        a.rbox("TextFace", (-16.5, -7.74, 0.5), (16.5, -7.68, 3.3), "paint_w", bev=0.015, keep=True)
        # crest: stepped deco band on the cap carrying the name
        a.rbox("Crest", (-6.6, -7.72, 4.05), (6.6, -7.05, 5.2), "blk_metal", bev=0.05, seg=2)
        a.rbox("CrestStep", (-7.8, -7.66, 4.05), (7.8, -7.1, 4.55), "blk_metal", bev=0.05)
        a.rbox("CrestTop", (-6.7, -7.76, 5.1), (6.7, -7.0, 5.3), "brass", bev=0.04)
        a.rbox("CrestEnd", (-8.0, -7.7, 4.45), (8.0, -7.06, 4.6), "brass", bev=0.03)
        Mc = face_frame("-Y", (0, -7.72 + 0.01, 4.27))
        deco_text(a, "Letters", "BIG BOY MOVIES", 0.7, "sign_ivory", Mc, W=0.6, s=0.15, gap=0.16, d=0.09, c=0.025,
                  fit=12.4)
        neon_rect(a, "Neon", face_frame("-Y", (0, -7.72, 0)), -6.35, 4.12, 6.35, 5.06, 0.04, "neon_red", lift=0.02)
        # tie rods from the wall down to the fascia back
        for s in (-1, 1):
            a.tube("TieRod", (s * 11, -0.1, 5.05), (s * 11, -6.4, 3.62), 0.08, 0.08, "blk_metal", seg=8)
            a.rbox("RodPlate", (s * 11 - 0.35, -0.15, 4.7), (s * 11 + 0.35, 0.0, 5.3), "blk_metal", bev=0.04)
        # 114 chase bulbs, one Neon part
        br = 0.18
        bulbs = []
        n_row = 50
        xs = [-17.5 + 35.0 * i / (n_row - 1) for i in range(n_row)]
        for zr in (3.55, 0.25):
            for x in xs:
                bulbs.append(dome(a, "Bulbs", (x, fy0 - 0.01, zr), br, (R(90), 0, 0)))
        for s in (1, -1):
            for i in range(7):
                yb = -6.0 + 5.0 * i / 6
                bulbs.append(dome(a, "Bulbs", (s * 18.0 + s * 0.01, yb, 1.9), br, (0, R(90) * s, 0)))
        join_parts(a, bulbs)
        # 39 soffit downlights (3 rows x 13), one part with one soft light
        downs = []
        for yr in (-1.6, -3.6, -5.6):
            for i in range(13):
                x = -15.0 + 2.5 * i
                downs.append(a.lathe("Downlights", [(0.0, 0.06), (0.22, 0.06), (0.27, -0.04)], "bulb",
                                     seg=6, loc=(x, yr, 0.27), rot=(R(180), 0, 0), keep=True))
        join_parts(a, downs)
        a.light("Downlights", brightness=0.5, range_=16, color="FFDDB0")
        no_collide(a, "Bulbs", "Downlights", "TieRod", "RodPlate")
        no_collide_swatch(a, "neon_red", "sign_ivory")
        a.rec["notes"] = (
            "Art-deco marquee. Studio pivot = centre of the back face (on the wall), 2.65 above the bottom edge; "
            "the bottom of the fascia (underside, theater y ~10.5) is the lowest point, the canopy mounting "
            "(Ledger) runs 0.2-1.6 above it. Letter board: CinemaMarquee_TextFace (33 x 2.8, faces -Y/front) for a "
            "SurfaceGui with film titles. Crest reads BIG BOY MOVIES (raised letters). "
            "Bulbs: ALL 114 in ONE Neon part CinemaMarquee_Bulbs (swatch bulb), so the whole set can flash but not "
            "chase; per-bulb chasing needs separate parts (or split into 3 parts taking every third bulb for a "
            "3-phase chase). Layout (x along the front, z above the bottom edge, studs from the pivot axis): "
            "bulbs 0-49 front top row z = 3.55, x = -17.5 .. 17.5 step 0.714 (left to right as seen from the "
            "street = -X to +X); bulbs 50-99 front bottom row z = 0.25, same x; bulbs 100-106 right side face "
            "(+X), z = 1.9, from front to back y = 1.8 .. 6.8 in from the front face; bulbs 107-113 left side "
            "face (-X), same. Bulb diameter 0.36. Downlights: 39 lenses (3 rows x 13, x = -15 .. 15 step 2.5) in "
            "CinemaMarquee_Downlights with one soft PointLight (0.5, range 16).")


# ------------------------------------------------------------------ lobby signs
def panel_sign(lib, name, w, h, txt, th, notes_name, lines=True):
    with lib.asset(name, category="CinemaSigns", collision="Box", pivot="wall", notes="") as a:
        hx, hz = w / 2, h
        a.rbox("Backplate", (-hx, -0.14, 0.0), (hx, 0.0, hz), "brass", bev=0.05, seg=2)
        rim = 0.12 if h < 1.5 else 0.14
        a.rbox("Panel", (-hx + rim, -0.36, rim), (hx - rim, -0.1, hz - rim), "blk_metal", bev=0.05, seg=2)
        M = face_frame("-Y", (0, -0.36 + 0.01, 0))
        tw = deco_text(a, "Letters", txt, th, "sign_ivory", _lift(M, (hz - th) / 2), d=0.09, c=0.025,
                       fit=w - 2 * rim - (1.6 if lines else 0.5) * h)
        neon_rect(a, "Neon", M, -hx + rim + 0.13, rim + 0.13, hx - rim - 0.13, hz - rim - 0.13, 0.035 if h < 1.5
                  else 0.045, "neon_red", lift=0.02)
        if lines:   # brass deco speed lines either side of the text
            room = (hx - rim - 0.3) - (tw / 2 + 0.25)
            if room > 0.3:
                for s in (-1, 1):
                    for k, f in enumerate((0.75, 1.0, 0.75)):
                        zc = hz / 2 + (k - 1) * h * 0.17
                        L = room * f
                        x0 = s * (tw / 2 + 0.25)
                        x1 = x0 + s * L
                        a.rbox("Lines", (min(x0, x1), -0.42, zc - 0.035), (max(x0, x1), -0.33, zc + 0.035), "brass",
                               bev=0.02)
        no_collide(a)
        a.rec["notes"] = (f"Wall-mounted deco sign {w} x {h} reading '{txt}' in raised ivory letters on black, brass "
                          f"rim{', brass speed lines' if lines else ''} and a soft red neon outline. {notes_name} "
                          f"Studio pivot = centre of the back face ({h / 2:.2f} above the bottom edge). "
                          "Non-colliding. Glow comes from the Neon tube, no light object.")


# ------------------------------------------------------------------ CinemaPosterCase
def poster_case(lib, name="CinemaPosterCase"):
    with lib.asset(name, category="CinemaSigns", collision="Box", pivot="wall", notes="") as a:
        W, H, D, fb = 5.9, 9.8, 0.75, 0.35
        hx = W / 2
        a.rbox("Back", (-hx + 0.1, -0.2, 0.1), (hx - 0.1, 0.0, H - 0.1), "blk_metal", bev=0.04)
        # brass frame: stepped bars (outer bar + inner lip)
        a.rbox("FrameL", (-hx, -D, 0.0), (-hx + fb, -0.05, H), "brass", bev=0.06, seg=2)
        a.rbox("FrameR", (hx - fb, -D, 0.0), (hx, -0.05, H), "brass", bev=0.06, seg=2)
        a.rbox("FrameB", (-hx + fb - 0.05, -D, 0.0), (hx - fb + 0.05, -0.05, fb), "brass", bev=0.06, seg=2)
        a.rbox("FrameT", (-hx + fb - 0.05, -D, H - fb), (hx - fb + 0.05, -0.05, H), "brass", bev=0.06, seg=2)
        a.rbox("Lip", (-hx + fb - 0.06, -0.42, fb - 0.06), (hx - fb + 0.06, -0.2, fb + 0.02), "brass", bev=0.02)
        a.rbox("LipT", (-hx + fb - 0.06, -0.42, H - fb - 0.02), (hx - fb + 0.06, -0.2, H - fb + 0.06), "brass",
               bev=0.02)
        for cx in (-hx + fb / 2, hx - fb / 2):   # deco corner bosses: stepped brass squares
            for cz in (fb / 2, H - fb / 2):
                a.rbox("Boss", (cx - 0.17, -D - 0.06, cz - 0.17), (cx + 0.17, -D + 0.05, cz + 0.17), "brass", bev=0.04)
                a.rbox("Boss", (cx - 0.09, -D - 0.11, cz - 0.09), (cx + 0.09, -D - 0.04, cz + 0.09), "brass",
                       bev=0.025)
        a.rbox("ArtFace", (-2.6, -0.26, (H - 9.1) / 2), (2.6, -0.2, (H + 9.1) / 2), "cin_poster", bev=0.01, keep=True)
        a.rbox("CleanGlass", (-2.68, -0.6, (H - 9.1) / 2 - 0.08), (2.68, -0.56, (H + 9.1) / 2 + 0.08), "glass",
               keep=True)
        # lamp hood on a stem above the frame, soft light under it
        a.rbox("HoodStem", (-0.12, -0.5, H - 0.05), (0.12, -0.2, H + 0.35), "brass", bev=0.03)
        a.rbox("Hood", (-1.0, -1.5, H + 0.28), (1.0, -0.05, H + 0.58), "brass", bev=0.07, seg=2, taper=(0.92, 0.9))
        a.rbox("HoodLens", (-0.85, -1.38, H + 0.24), (0.85, -0.2, H + 0.3), "bulb", bev=0.02)
        a.light("HoodLens", brightness=0.45, range_=10, color="FFE2B8")
        for ob in a.parts:
            if ob.name.endswith("_CleanGlass"):
                ob["double_sided"] = True
        no_collide(a, "Hood", "HoodStem", "HoodLens")
        a.rec["notes"] = (
            "Lit poster case 5.9 x 9.8 x 0.75 (hood on top makes it 10.4 tall, 1.5 deep). Poster = "
            "CinemaPosterCase_ArtFace (5.2 x 9.1, faces -Y) for an image / SurfaceGui; glass in front = "
            "CinemaPosterCase_CleanGlass (wipeable, double-sided). Lamp hood with a soft PointLight (0.45). "
            "Studio pivot = centre of the back face, 5.2 above the bottom edge.")


# ------------------------------------------------------------------ CinemaLobbyPoster
def lobby_poster(lib, name="CinemaLobbyPoster"):
    with lib.asset(name, category="CinemaSigns", collision="Box", pivot="wall", notes="") as a:
        W, H, fb = 13.2, 10.2, 0.4
        hx = W / 2
        a.rbox("Back", (-hx + 0.1, -0.15, 0.1), (hx - 0.1, 0.0, H - 0.1), "blk_metal", bev=0.04)
        for nm, lo, hi in (("FrameL", (-hx, -0.5, 0), (-hx + fb, -0.05, H)), ("FrameR", (hx - fb, -0.5, 0), (hx, -0.05, H)),
                           ("FrameB", (-hx + fb - 0.05, -0.5, 0), (hx - fb + 0.05, -0.05, fb)),
                           ("FrameT", (-hx + fb - 0.05, -0.5, H - fb), (hx - fb + 0.05, -0.05, H))):
            a.rbox(nm, lo, hi, "brass", bev=0.07, seg=2)
        # stepped inner moulding (black) and deco corner blocks
        i = fb
        for nm, lo, hi in (("InL", (-hx + i - 0.02, -0.32, i), (-hx + i + 0.14, -0.12, H - i)),
                           ("InR", (hx - i - 0.14, -0.32, i), (hx - i + 0.02, -0.12, H - i)),
                           ("InB", (-hx + i, -0.32, i - 0.02), (hx - i, -0.12, i + 0.14)),
                           ("InT", (-hx + i, -0.32, H - i - 0.14), (hx - i, -0.12, H - i + 0.02))):
            a.rbox(nm, lo, hi, "blk_metal", bev=0.03)
        art_w, art_h = W - 2 * i - 0.28, H - 2 * i - 0.28
        a.rbox("ArtFace", (-art_w / 2, -0.18, (H - art_h) / 2), (art_w / 2, -0.12, (H + art_h) / 2), "cin_poster",
               bev=0.01, keep=True)
        # neon tube round the outer face of the frame
        M = face_frame("-Y", (0, -0.5, 0))
        neon_rect(a, "Neon", M, -hx + 0.2, 0.2, hx - 0.2, H - 0.2, 0.075, "neon_amber", lift=0.05, seg=8)
        no_collide(a)
        a.rec["notes"] = (
            f"Big framed lobby poster {W} x {H}: brass frame with a black inner step and an amber neon tube round "
            f"the frame face. Poster = CinemaLobbyPoster_ArtFace ({art_w:.2f} x {art_h:.2f}, faces -Y) for an "
            f"image / SurfaceGui. Studio pivot = centre of the back face ({H / 2:.2f} above the bottom edge). "
            "Non-colliding.")


if __name__ == "__main__":
    lib = Library("gen_cinema_signs")
    blade_sign(lib)
    marquee(lib)
    panel_sign(lib, "CinemaConcessionsSign", 14.0, 2.0, "CONCESSIONS", 1.05, "Over the concessions counter.")
    panel_sign(lib, "CinemaSelfServiceSign", 7.0, 1.6, "TICKETS", 0.85, "Over the self-service ticket kiosk.")
    panel_sign(lib, "CinemaScreenSign", 4.6, 1.2, "SCREEN 1", 0.62, "Over the auditorium doorway portal.",
               lines=False)
    poster_case(lib)
    lobby_poster(lib)
    lib.finish()
