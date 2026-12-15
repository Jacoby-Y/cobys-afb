"""Big Boy Cleaners HQ (the game's lobby): queueing and sign props. Names start with Hq.

Scale: 1 ft = 1.5 studs for this building (doors 3 ft = 4.5 wide). Front = -Y, 1 unit = 1 stud. Pivot bottom
centre unless a note says wall (Studio pivot = centre of the back face, back = +Y on the wall).

Brief
- A cleaning company's garage-style HQ: brand navy #14233F, blue #2F7DE1, yellow #FFC83D, white #F6F5EF. Signs read
  from across the yard / the bays, so letters are bold raised block letters (deco_text from gen_cinema_signs, with
  the missing glyphs added here) on flat navy or white faces, with a yellow trim line as the brand accent.
- HqCrewZoneMarking 13.5 x 15 floor paint: yellow edge lines + 45 deg hatching in a 1.2 border, CREW ZONE at the
  front edge. HqAccessAisleHatch 7.5 x 27: blue outline + hatching. Paint is 0.02 thick (letters 0.025), no collision.
- HqBayStatusSign: navy cabinet 9.8 x 5.1 with a flat 9 x 4.5 Face (SurfaceGui) and a yellow trim line, hung on two
  rods 4 long with beam clamps. HqSignBand 30 x 3.5 facade band with a round squeegee badge and BIG BOY CLEANERS.
  HqBayNumber1..4 5 x 1.6 plates. HqPylonSign ~16 tall, two navy posts on concrete piers, two-sided cabinet.
- HqDispatchKiosk 1.6 x 1.2 x 5.2 pedestal with an angled touch screen (Screen), HqNewspaperBox (THE DAILY GRIME,
  yellow coin-op box with a window and a folded paper), HqBrochureRack (3-tier acrylic rack, tri-fold leaflets).
- HqHighBayLight (2.5 dia aluminium bell on a cord) and HqWallPackLight (bronze wall pack, glowing refractor).
- Budgets: paint and plates <= 2,500, signs / kiosk <= 4,000 (the two-sided pylon is the hero piece).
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
from gen_cinema_signs import (GLYPHS, X, Y, Z, area2, deco_text, frame, face_frame, glyph_width,  # noqa: E402
                              prism, stroke_outline)
from gen_cinema_lot import paint_shape  # noqa: E402
from gen_electronics import tilted  # noqa: E402
from gen_lighting import shell  # noqa: E402

PALETTE.update({
    "hqp_navy": ("14233F", 0.4, 0.1, "SmoothPlastic", 0),        # brand navy: sign bodies, posts, kiosk
    "hqp_face": ("101B33", 0.5, 0.0, "SmoothPlastic", 0),        # dark navy SurfaceGui faces
    "hqp_blue": ("2F7DE1", 0.4, 0.0, "SmoothPlastic", 0),        # brand blue
    "hqp_yellow": ("FFC83D", 0.4, 0.0, "SmoothPlastic", 0),      # brand yellow trim / letters
    "hqp_white": ("F6F5EF", 0.4, 0.0, "SmoothPlastic", 0),       # brand white letters / faces
    "hqp_paint_y": ("F2BE3A", 0.75, 0.0, "SmoothPlastic", 0),    # floor paint, yellow
    "hqp_paint_b": ("2F6FCC", 0.75, 0.0, "SmoothPlastic", 0),    # floor paint, access-aisle blue
    "hqp_screen": ("23558F", 0.1, 0.0, "Glass", 0),              # kiosk touch screen (dark blue glass)
    "hqp_box_y": ("F5BE2E", 0.45, 0.0, "SmoothPlastic", 0),      # newspaper box body
    "hqp_ink": ("1A1A1C", 0.6, 0.0, "SmoothPlastic", 0),         # newspaper box lettering, headline bars
    "hqp_bronze": ("3B342D", 0.45, 0.3, "SmoothPlastic", 0),     # wall pack housing
    "hqp_alu": ("C9CDD2", 0.3, 0.8, "SmoothPlastic", 0),         # high-bay reflector
})

CAT = "HqProps"
PAINT = 0.02

# ------------------------------------------------------------------ extra glyphs (stroke centrelines, unit box)
GLYPHS.update({
    "A": (1.05, [[(0, 0), (0.5, 1), (1, 0)], [(0.24, 0.34), (0.76, 0.34)]]),
    "D": (1.0, [[(0, 0), (0, 1)], [(0, 1), (0.68, 1), (1, 0.76), (1, 0.24), (0.68, 0), (0, 0)]]),
    "H": (1.0, [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, 0.5), (1, 0.5)]]),
    "L": (0.8, [[(0, 1), (0, 0), (1, 0)]]),
    "P": (0.95, [[(0, 0), (0, 1), (0.74, 1), (1, 0.82), (1, 0.62), (0.76, 0.44), (0, 0.44)]]),
    "W": (1.4, [[(0, 1), (0.24, 0), (0.5, 0.62), (0.76, 0), (1, 1)]]),
    "Z": (0.95, [[(0, 1), (1, 1), (0, 0), (1, 0)]]),
    "2": (0.85, [[(0, 0.78), (0.22, 1), (0.78, 1), (1, 0.8), (1, 0.62), (0, 0.12), (0, 0), (1, 0)]]),
    "3": (0.85, [[(0, 1), (0.78, 1), (1, 0.82), (1, 0.66), (0.8, 0.5), (0.3, 0.5)],
                 [(0.8, 0.5), (1, 0.34), (1, 0.18), (0.78, 0), (0, 0)]]),
    "4": (0.9, [[(0.74, 0), (0.74, 1), (0, 0.3), (1, 0.3)]]),
    "&": (1.0, [[(1, 0), (0.25, 0.74)],
                [(0.25, 0.66), (0.25, 0.9), (0.4, 1), (0.6, 1), (0.74, 0.88), (0.74, 0.74), (0.52, 0.56)],
                [(0.5, 0.57), (0, 0.3), (0, 0.12), (0.2, 0), (0.55, 0), (0.95, 0.42)]]),
})


# ------------------------------------------------------------------ helpers
def flat_prism(a, role, poly, d, swatch, M):
    """Like prism() but without the chamfer: a cheap raised letter stroke for small print (back left open)."""
    if area2(poly) < 0:
        poly = poly[::-1]
    bm = bmesh.new()
    A = [bm.verts.new(M @ Vector((x, 0.0, z))) for x, z in poly]
    B = [bm.verts.new(M @ Vector((x, -d, z))) for x, z in poly]
    n = len(poly)
    for i in range(n):
        i2 = (i + 1) % n
        bm.faces.new((A[i], A[i2], B[i2], B[i]))
    bm.faces.new(B)
    return a._finish(role, bm, swatch, recalc=False)


def small_text(a, role, txt, H, swatch, M, d=0.03, fit=None, s=None):
    """Centred line of flat (unchamfered) block letters, for small print. Same layout as deco_text."""
    W, s, gap = 0.62 * H, (s if s is not None else 0.19 * H), 0.16 * H
    tw = sum(glyph_width(ch, W, s) for ch in txt) + gap * (len(txt) - 1)
    if fit and tw > fit:
        f = fit / tw
        W, gap = W * f, gap * f
        tw = sum(glyph_width(ch, W, s) for ch in txt) + gap * (len(txt) - 1)
    x = -tw / 2
    for ch in txt:
        w = glyph_width(ch, W, s)
        h = s / 2
        span_x, span_z = max(w - s, 0.0), H - s
        for pl in GLYPHS[ch][1]:
            pts = [(x + h + u * span_x, h + v * span_z) for u, v in pl]
            flat_prism(a, role, stroke_outline(pts, h, (x, 0.0, x + w, H)), d, swatch, M)
        x += w + gap
    return tw


def clip_rect(poly, x0, y0, x1, y1):
    """Sutherland-Hodgman clip of a convex polygon to an axis-aligned rectangle."""
    def clip(pts, inside, cut):
        out = []
        for i in range(len(pts)):
            p, q = pts[i - 1], pts[i]
            if inside(q):
                if not inside(p):
                    out.append(cut(p, q))
                out.append(q)
            elif inside(p):
                out.append(cut(p, q))
        return out

    def cx(v):
        return lambda p, q: (v, p[1] + (q[1] - p[1]) * (v - p[0]) / (q[0] - p[0]))

    def cy(v):
        return lambda p, q: (p[0] + (q[0] - p[0]) * (v - p[1]) / (q[1] - p[1]), v)

    for inside, cut in ((lambda p: p[0] >= x0, cx(x0)), (lambda p: p[0] <= x1, cx(x1)),
                        (lambda p: p[1] >= y0, cy(y0)), (lambda p: p[1] <= y1, cy(y1))):
        if not poly:
            return []
        poly = clip(poly, inside, cut)
    return poly


def hatch(a, role, rects, w, pitch, swatch, flip=False):
    """45-degree stripes (perpendicular width w, every pitch) clipped to each rect (x0, y0, x1, y1)."""
    sx = -1 if flip else 1
    k_w, k_p = w * math.sqrt(2), pitch * math.sqrt(2)
    L = 100.0
    for (x0, y0, x1, y1) in rects:
        lo = min(sx * x0, sx * x1) - y1 - k_w
        hi = max(sx * x0, sx * x1) - y0
        k = math.floor(lo / k_p) * k_p
        while k <= hi:
            # stripe: k <= sx*x - y <= k + k_w
            quad = [(sx * (k + t), t) for t in (-L, L)] + [(sx * (k + k_w + t), t) for t in (L, -L)]
            pc = clip_rect(quad, x0, y0, x1, y1)
            if len(pc) >= 3 and abs(area2(pc)) > 0.004:
                paint_shape(a, role, [pc], swatch)
            k += k_p


def ring(x0, y0, x1, y1, t):
    return [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [(x0 + t, y0 + t), (x0 + t, y1 - t), (x1 - t, y1 - t),
                                                       (x1 - t, y0 + t)]]


def floor_frame(y):
    """Flat lettering on the floor: local x -> +X, letters stand up toward +Y (read from -Y), out of the face = +Z."""
    return frame(X, Z, (0.0, y, 0.0))


def trim_ring(a, role, cx, cz, w, h, t, y0, y1, swatch, bev=0.012):
    """Thin rectangular line (4 bars) on a -Y face, outer size w x h centred at (cx, cz)."""
    x0, x1, z0, z1 = cx - w / 2, cx + w / 2, cz - h / 2, cz + h / 2
    a.rbox(role, (x0, y0, z0), (x1, y1, z0 + t), swatch, bev=bev)
    a.rbox(role, (x0, y0, z1 - t), (x1, y1, z1), swatch, bev=bev)
    a.rbox(role, (x0, y0, z0 + t - 0.005), (x0 + t, y1, z1 - t + 0.005), swatch, bev=bev)
    a.rbox(role, (x1 - t, y0, z0 + t - 0.005), (x1, y1, z1 - t + 0.005), swatch, bev=bev)


def screws(a, role, pts, y, r=0.05, swatch="steel"):
    for x, z in pts:
        a.lathe(role, [(0, 0), (r, 0), (r * 0.85, r * 0.6), (0, r * 0.75)], swatch, seg=8, loc=(x, y + 0.01, z),
                rot=(R(90), 0, 0))


# ------------------------------------------------------------------ 1. HqCrewZoneMarking
def crew_zone(lib, name="HqCrewZoneMarking"):
    W, L, B, ln = 13.5, 15.0, 1.2, 0.16
    hx, hy = W / 2, L / 2
    with lib.asset(name, category=CAT, collision="Box") as a:
        o = ring(-hx, -hy, hx, hy, ln)
        paint_shape(a, "Paint", o, "hqp_paint_y")
        paint_shape(a, "Paint", ring(-hx + B - ln, -hy + B - ln, hx - B + ln, hy - B + ln, ln), "hqp_paint_y")
        i0, i1 = ln, B - ln   # hatched band between the two lines
        rects = [(-hx + i0, -hy + i0, hx - i0, -hy + i1), (-hx + i0, hy - i1, hx - i0, hy - i0),
                 (-hx + i0, -hy + i1, -hx + i1, hy - i1), (hx - i1, -hy + i1, hx - i0, hy - i1)]
        hatch(a, "Paint", rects, 0.32, 0.95, "hqp_paint_y")
        th = 1.0
        tw = deco_text(a, "Paint", "CREW ZONE", th, "hqp_paint_y", floor_frame(-hy + B + 0.35), W=0.66, s=0.2,
                       gap=0.2, d=0.025, c=0.006, fit=W - 2 * B - 1.0)
        no_collide(a)
        a.rec["notes"] = (
            f"Yellow floor paint {W} x {L} (9 x 10 ft): two 0.16 edge lines with 45 deg hatching in a {B} border, "
            f"'CREW ZONE' ({th} tall, {tw:.1f} wide) inside the front (-Y) edge, letters standing up toward +Y so "
            "they read from the front. Paint 0.02 thick, letters 0.025; place the pivot on the floor top (raised, "
            "no z-fighting). One merged part HqCrewZoneMarking_Paint, non-colliding.")


# ------------------------------------------------------------------ 9. HqAccessAisleHatch
def aisle_hatch(lib, name="HqAccessAisleHatch"):
    W, L, ln = 7.5, 27.0, 0.3
    hx, hy = W / 2, L / 2
    with lib.asset(name, category=CAT, collision="Box") as a:
        paint_shape(a, "Paint", ring(-hx, -hy, hx, hy, ln), "hqp_paint_b")
        hatch(a, "Paint", [(-hx + ln, -hy + ln, hx - ln, hy - ln)], 0.36, 1.6, "hqp_paint_b", flip=True)
        no_collide(a)
        a.rec["notes"] = (
            f"Blue access-aisle hatching {W} x {L} (long side along Y): 0.3 outline + 45 deg stripes 0.36 wide every "
            "1.6. Paint 0.02 thick; pivot on the asphalt / slab top. Goes beside an accessible bay. Non-colliding.")


# ------------------------------------------------------------------ 2. HqBayStatusSign
def bay_status_sign(lib, name="HqBayStatusSign", rod=4.0):
    W, H, D = 9.8, 5.1, 0.5
    with lib.asset(name, category=CAT, collision="Box") as a:
        hx = W / 2
        a.rbox("Body", (-hx, -D / 2, 0.0), (hx, D / 2, H), "hqp_navy", bev=0.1, seg=2)
        fw, fh = 9.0, 4.5
        zc = H / 2
        a.rbox("Face", (-fw / 2, -D / 2 - 0.04, zc - fh / 2), (fw / 2, -D / 2 + 0.05, zc + fh / 2), "hqp_face",
               bev=0.015, keep=True)
        trim_ring(a, "Trim", 0.0, zc, fw + 0.36, fh + 0.3, 0.07, -D / 2 - 0.035, -D / 2 + 0.03, "hqp_yellow")
        # back: inset panel with a yellow line, service screws
        a.rbox("BackPanel", (-hx + 0.3, D / 2 - 0.03, 0.3), (hx - 0.3, D / 2 + 0.03, H - 0.3), "hqp_navy", bev=0.02)
        trim_ring(a, "Trim", 0.0, zc, W - 0.8, H - 0.8, 0.06, D / 2 + 0.0, D / 2 + 0.05, "hqp_yellow")
        screws(a, "Screw", [(x, z) for x in (-hx + 0.15, hx - 0.15) for z in (0.25, H - 0.25)], -D / 2 - 0.01,
               r=0.05)
        # hanger: top eye plates, rods, beam clamps on top
        top = H + rod
        for sx in (-3.6, 3.6):
            a.rbox("Tab", (sx - 0.22, -0.05, H - 0.15), (sx + 0.22, 0.05, H + 0.28), "steel_dk", bev=0.03)
            a.tube("Rod", (sx, 0, H + 0.1), (sx, 0, top - 0.12), 0.055, 0.055, "steel_dk", seg=8)
            a.lathe("Nut", [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], "steel_dk", seg=6, loc=(sx, 0, H + 0.28))
            a.rbox("Clamp", (sx - 0.22, -0.2, top - 0.24), (sx + 0.22, 0.2, top - 0.06), "steel_dk", bev=0.03)
            a.rbox("ClampJaw", (sx - 0.22, -0.2, top - 0.08), (sx + 0.22, -0.1, top), "steel_dk", bev=0.02)
            a.rbox("ClampJaw", (sx - 0.22, 0.1, top - 0.08), (sx + 0.22, 0.2, top), "steel_dk", bev=0.02)
        no_collide(a, "Tab", "Rod", "Nut", "Clamp", "ClampJaw", "Screw")
        a.rec["notes"] = (
            f"Bay status sign hung from a ceiling joist: navy cabinet {W} x {D} x {H} with a yellow trim line. "
            f"SurfaceGui target = {name}_Face: flat {fw} x {fh}, dark navy SmoothPlastic, on the FRONT (Blender -Y "
            "= the model's front, the side the pivot LookVector points to; the same as the library's other "
            "SurfaceGui faces, e.g. MovieStandeeA_ArtFace, which use Face = Front; check once in Studio). "
            f"Two steel rods {rod:g} long from the sign top to two beam clamps; the clamp tops (z = {top:.2f}) "
            "touch the joist bottom. PIVOT: the library pivot is the bottom centre of the sign, so place it with "
            f"pivot y = joist bottom - {top:.2f} (the rod tops are {top:.2f} above the pivot, at x = +-3.6). "
            "Cabinet collides (Box); rods and clamps do not.")


# ------------------------------------------------------------------ 3. HqSignBand
def badge(a, M, r):
    """Round brand badge: navy rim, blue disc, yellow squeegee with a white handle, white sparkle. M: face frame
    (origin at the badge centre on the face)."""
    def disc(role, rr, y0, y1, sw, seg=32):
        prof = [(0, y0), (rr, y0), (rr, y1 - 0.02), (rr - 0.02, y1), (0, y1)]
        q = M.to_3x3().to_quaternion() @ Matrix.Rotation(R(90), 3, "X").to_quaternion()
        return a.lathe(role, prof, sw, seg=seg, loc=M.translation, rot=q.to_euler())
    disc("BadgeRim", r, 0.0, 0.12, "hqp_navy")
    disc("BadgeDisc", r - 0.14, 0.1, 0.16, "hqp_blue")
    ang = R(28)
    c, s_ = math.cos(ang), math.sin(ang)

    def rot2(x, z):
        return (x * c - z * s_, x * s_ + z * c)
    blade = [rot2(x, z) for x, z in ((-0.62 * r, -0.28 * r), (0.62 * r, -0.28 * r), (0.62 * r, -0.08 * r),
                                     (-0.62 * r, -0.08 * r))]
    Mf = M @ Matrix.Translation((0, -0.155, 0))
    prism(a, "BadgeBlade", blade, 0.07, 0.015, "hqp_yellow", Mf)
    handle = [rot2(x, z) for x, z in ((-0.09 * r, -0.1 * r), (0.09 * r, -0.1 * r), (0.09 * r, 0.6 * r),
                                      (-0.09 * r, 0.6 * r))]
    prism(a, "BadgeHandle", handle, 0.06, 0.015, "hqp_white", Mf)
    st = [(0.42 * r + (0.3 * r if i % 2 == 0 else 0.07 * r) * math.sin(math.pi * i / 4),
           0.4 * r + (0.3 * r if i % 2 == 0 else 0.07 * r) * math.cos(math.pi * i / 4)) for i in range(8)][::-1]
    prism(a, "BadgeStar", st, 0.06, 0.012, "hqp_white", Mf)


def sign_band(lib, name="HqSignBand"):
    W, H, D = 30.0, 3.5, 0.4
    hx = W / 2
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        a.rbox("Band", (-hx, -D, 0.0), (hx, 0.0, H), "hqp_navy", bev=0.08, seg=2)
        # yellow trim line along the bottom, thin white line on top
        a.rbox("TrimY", (-hx + 0.25, -D - 0.04, 0.32), (hx - 0.25, -D + 0.02, 0.5), "hqp_yellow", bev=0.02)
        a.rbox("TrimW", (-hx + 0.25, -D - 0.03, H - 0.34), (hx - 0.25, -D + 0.02, H - 0.26), "hqp_white", bev=0.015)
        badge(a, face_frame("-Y", (-hx + 2.0, -D + 0.01, 1.85)), 1.25)
        th = 2.0
        tw = deco_text(a, "Letters", "BIG BOY CLEANERS", th, "hqp_white", face_frame("-Y", (1.6, -D + 0.01, 0.82)),
                       W=1.3, s=0.46, gap=0.3, d=0.16, c=0.04, fit=W - 5.2)
        no_collide(a, "Letters")
        a.rec["notes"] = (
            f"Facade sign band {W} x {H} x {D}: navy band, raised white letters 'BIG BOY CLEANERS' ({th} tall, "
            f"{tw:.1f} wide), round brand badge (squeegee + sparkle) at the left end, yellow line along the bottom. "
            f"Wall pivot: Studio pivot = centre of the back face, the band bottom is {H / 2:.2f} below it.")


# ------------------------------------------------------------------ 4. HqBayNumber1..4
def bay_number(lib, n):
    name = f"HqBayNumber{n}"
    W, H, D = 5.0, 1.6, 0.16
    hx = W / 2
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        a.rbox("Plate", (-hx, -D, 0.0), (hx, 0.0, H), "hqp_navy", bev=0.05, seg=2)
        trim_ring(a, "Trim", 0.0, H / 2, W - 0.24, H - 0.24, 0.06, -D - 0.025, -D + 0.02, "hqp_yellow", bev=0.01)
        deco_text(a, "Letters", f"BAY {n}", 0.95, "hqp_yellow", face_frame("-Y", (0.0, -D + 0.01, (H - 0.95) / 2)),
                  W=0.66, s=0.21, gap=0.18, d=0.06, c=0.015, fit=W - 0.9)
        screws(a, "Screw", [(x, H / 2) for x in (-hx + 0.3, hx - 0.3)], -D - 0.01, r=0.045)
        no_collide(a)
        a.rec["notes"] = (
            f"Bay number plate {W} x {H}: navy plate, yellow rim line and raised yellow 'BAY {n}'. Goes over garage "
            f"door {n}. Wall pivot (bottom edge {H / 2:.2f} below it). Non-colliding.")


# ------------------------------------------------------------------ 5. HqPylonSign
def pylon(lib, name="HqPylonSign"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        px, pw = 4.85, 0.5
        z0c, z1c = 11.0, 15.5
        cw, cd = 9.2, 1.1
        for sx in (-px, px):
            a.rbox("Pier", (sx - 0.6, -0.6, 0.0), (sx + 0.6, 0.6, 0.45), "concrete", bev=0.07)
            a.rbox("BasePlate", (sx - 0.42, -0.42, 0.43), (sx + 0.42, 0.42, 0.5), "steel_dk", bev=0.015)
            for bx in (-0.3, 0.3):
                for by in (-0.3, 0.3):
                    a.lathe("Bolt", [(0, 0), (0.06, 0), (0.06, 0.1), (0, 0.1)], "steel_dk", seg=6,
                            loc=(sx + bx, by, 0.46))
            a.rbox("Post", (sx - pw / 2, -pw / 2, 0.48), (sx + pw / 2, pw / 2, z1c + 0.05), "hqp_navy", bev=0.05)
        hx = cw / 2
        a.rbox("Cabinet", (-hx - 0.05, -cd / 2, z0c), (hx + 0.05, cd / 2, z1c), "hqp_navy", bev=0.08)
        a.rbox("Cap", (-px - 0.4, -cd / 2 - 0.15, z1c - 0.02), (px + 0.4, cd / 2 + 0.15, z1c + 0.38), "hqp_navy",
               bev=0.08, seg=2)
        a.rbox("CapTrim", (-px - 0.32, -cd / 2 - 0.1, z1c - 0.1), (px + 0.32, cd / 2 + 0.1, z1c + 0.02),
               "hqp_yellow", bev=0.03)
        a.rbox("Skirt", (-hx + 0.2, -cd / 2 + 0.1, z0c - 0.25), (hx - 0.2, cd / 2 - 0.1, z0c + 0.05), "hqp_navy",
               bev=0.04)
        fx0, fx1, fz0, fz1 = -hx + 0.35, hx - 0.35, z0c + 0.3, z1c - 0.3
        for side in (-1, 1):
            yf = side * (cd / 2 + 0.04)        # white face front
            yb = side * (cd / 2 - 0.03)
            ya, yb_ = sorted((yf, yb))
            a.rbox("FaceWhite", (fx0, ya, fz0), (fx1, yb_, fz1), "hqp_white", bev=0.03)
            yn = side * (cd / 2 + 0.06)
            ya, yb_ = sorted((yn, yb))
            a.rbox("FaceBand", (fx0, ya, fz0), (fx1, yb_, fz0 + 0.8), "hqp_navy", bev=0.02)
            yy = side * (cd / 2 + 0.055)
            ya, yb_ = sorted((yy, yb))
            a.rbox("FaceBar", (fx0 + 0.2, ya, fz0 + 0.92), (fx1 - 0.2, yb_, fz0 + 1.08), "hqp_yellow", bev=0.02)
            if side < 0:
                def F(y, z):
                    return face_frame("-Y", (0.0, y + 0.005, z))
            else:
                def F(y, z):
                    return frame(-X, Y, (0.0, y - 0.005, z))
            deco_text(a, "LettersB", "BIG BOY", 1.3, "hqp_blue", F(yf, fz0 + 2.25), W=0.95, s=0.32, gap=0.2, d=0.1,
                      c=0.025, fit=fx1 - fx0 - 0.6)
            small_text(a, "LettersN", "CLEANERS", 0.88, "hqp_navy", F(yf, fz0 + 1.24), d=0.08, s=0.22,
                       fit=fx1 - fx0 - 0.6)
            small_text(a, "LettersW", "COMMERCIAL & HOME CLEANING", 0.36, "hqp_white", F(yn, fz0 + 0.22), d=0.035,
                       fit=fx1 - fx0 - 0.5)
        no_collide(a, "LettersB", "LettersN", "LettersW")
        a.rec["notes"] = (
            f"Freestanding pylon sign, two-sided (same face front -Y and back +Y): navy cabinet {cw} x {cd} x "
            f"{z1c - z0c:g} (bottom {z0c:g} above the ground) on two navy 0.5 steel posts {2 * px:g} apart on concrete "
            "piers with base plates; yellow line under the cap. Faces: white, raised blue 'BIG BOY', navy "
            "'CLEANERS', yellow bar, navy band with white 'COMMERCIAL & HOME CLEANING'. Pivot bottom centre (ground "
            "contact under the piers). Collides (Box).")


# ------------------------------------------------------------------ 6. HqDispatchKiosk
def dispatch_kiosk(lib, name="HqDispatchKiosk"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        a.rbox("Plinth", (-0.8, -0.6, 0.0), (0.8, 0.6, 0.22), "panel_dk", bev=0.05, seg=2)
        a.rbox("Column", (-0.68, -0.48, 0.2), (0.68, 0.48, 4.1), "hqp_navy", bev=0.12, seg=2)
        a.rbox("Kick", (-0.7, -0.5, 0.21), (0.7, 0.5, 0.36), "steel", bev=0.02)
        # blue stripe down the front and both sides, yellow pin line beside the front one
        a.rbox("Stripe", (-0.14, -0.515, 0.45), (0.14, -0.46, 2.55), "hqp_blue", bev=0.015)
        a.rbox("Pin", (0.2, -0.505, 0.45), (0.25, -0.46, 2.55), "hqp_yellow", bev=0.01)
        for sx in (-1, 1):
            a.rbox("Stripe", (min(sx * 0.66, sx * 0.695), -0.1, 0.45), (max(sx * 0.66, sx * 0.695), 0.1, 3.75),
                   "hqp_blue", bev=0.012)
        # DISPATCH label plate
        a.rbox("LabelPlate", (-0.64, -0.53, 2.8), (0.64, -0.46, 3.22), "hqp_white", bev=0.02)
        small_text(a, "Label", "DISPATCH", 0.2, "hqp_navy", face_frame("-Y", (0.0, -0.53 + 0.005, 2.91)), d=0.025,
                   fit=1.16, s=0.045)
        # receipt slot under the label
        a.rbox("SlotBezel", (-0.32, -0.52, 2.35), (0.32, -0.46, 2.55), "steel", bev=0.02)
        a.rbox("Slot", (-0.25, -0.53, 2.43), (0.25, -0.5, 2.47), "black", bev=0.004)
        # angled head (tilted back 22 deg) with the touch screen
        ang = -22
        base = (0, -0.6, 3.86)
        tilted(a, "Head", base, (-0.78, 0.0, 0.0), (0.78, 0.85, 1.5), ang, "hqp_navy", bev=0.08, seg=2)
        tilted(a, "Screen", base, (-0.64, -0.035, 0.18), (0.64, 0.03, 1.34), ang, "hqp_screen", bev=0.012)
        tilted(a, "HeadTrim", base, (-0.79, -0.01, -0.02), (0.79, 0.4, 0.08), ang, "hqp_yellow", bev=0.02)
        a.rbox("Ledge", (-0.72, -0.72, 3.68), (0.72, -0.4, 3.9), "hqp_navy", bev=0.05, seg=2)
        for ob in a.parts:
            if ob.name.endswith("_Screen"):
                ob["keep"] = True
        a.rec["notes"] = (
            "Dispatch kiosk 1.6 x 1.2 x ~5.2: navy pedestal, blue stripe (front + sides) with a yellow pin line, white "
            "label plate 'DISPATCH', receipt slot, head tilted back 22 deg. Touch screen = HqDispatchKiosk_Screen "
            "(1.28 x 1.16, dark blue Glass, kept separate, faces the front -Y tilted up 22 deg) for a SurfaceGui "
            "(Face = Front, as the library's other screens). Pivot bottom centre. Collides (Box).")


# ------------------------------------------------------------------ 7. HqNewspaperBox
def newspaper_box(lib, name="HqNewspaperBox"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        W, D = 1.6, 1.4
        hx, hy = W / 2, D / 2
        zb, zt = 1.25, 4.15
        # pedestal: foot plate with bolts, square column
        a.rbox("Foot", (-0.6, -0.55, 0.0), (0.6, 0.55, 0.08), "hqp_ink", bev=0.025)
        for bx in (-0.45, 0.45):
            for by in (-0.4, 0.4):
                a.lathe("Bolt", [(0, 0), (0.045, 0), (0.045, 0.06), (0, 0.07)], "steel", seg=6, loc=(bx, by, 0.07))
        a.rbox("Leg", (-0.22, -0.22, 0.06), (0.22, 0.22, zb + 0.05), "hqp_ink", bev=0.04)
        a.rbox("Saddle", (-0.55, -0.5, zb - 0.12), (0.55, 0.5, zb + 0.02), "hqp_ink", bev=0.03)
        # body (front face recessed at -0.55 behind the window), domed hood
        yb = -0.55
        a.rbox("Body", (-hx, yb, zb), (hx, hy, zt), "hqp_box_y", bev=0.06, seg=2)
        a.rbox("Hood", (-hx - 0.04, -hy - 0.06, zt - 0.05), (hx + 0.04, hy + 0.04, 4.5), "hqp_box_y", bev=0.1, seg=2,
               taper=(0.94, 0.9))
        # front skin around the window (window x -0.64..0.2, z 2.85..3.85)
        wx0, wx1, wz0, wz1 = -0.64, 0.2, 2.85, 3.85
        yf = -hy
        a.rbox("Front", (-hx, yf, zb), (hx, yb + 0.02, wz0), "hqp_box_y", bev=0.05, seg=2)
        a.rbox("Front", (-hx, yf, wz1), (hx, yb + 0.02, zt), "hqp_box_y", bev=0.05)
        a.rbox("Front", (-hx, yf, wz0 - 0.02), (wx0, yb + 0.02, wz1 + 0.02), "hqp_box_y", bev=0.04)
        a.rbox("Front", (wx1, yf, wz0 - 0.02), (hx, yb + 0.02, wz1 + 0.02), "hqp_box_y", bev=0.04)
        # door seam + window gasket, glass, paper behind
        trim_ring(a, "Gasket", (wx0 + wx1) / 2, (wz0 + wz1) / 2, wx1 - wx0 + 0.1, wz1 - wz0 + 0.1, 0.05,
                  yf - 0.015, yf + 0.03, "hqp_ink", bev=0.01)
        trim_ring(a, "Seam", -0.25, 3.275, 1.02, 1.55, 0.02, yf - 0.006, yf + 0.01, "hqp_ink", bev=0.004)
        a.rbox("Liner", (wx0 - 0.02, yb - 0.02, wz0 - 0.02), (wx1 + 0.02, yb + 0.03, wz1 + 0.02), "hqp_ink", bev=0.005)
        a.rbox("Glass", (wx0 - 0.03, yf + 0.04, wz0 - 0.03), (wx1 + 0.03, yf + 0.06, wz1 + 0.03), "glass", keep=True)
        px0, px1, pz0, pz1 = wx0 + 0.07, wx1 - 0.07, wz0 + 0.04, wz1 - 0.06
        a.rbox("Paper", (px0, yb - 0.08, pz0), (px1, yb - 0.01, pz1), "paper_w", bev=0.02)
        a.rbox("Masthead", (px0 + 0.06, yb - 0.085, pz1 - 0.2), (px1 - 0.06, yb - 0.07, pz1 - 0.06), "hqp_ink",
               bev=0.003)
        for i, (x0, x1) in enumerate(((px0 + 0.06, px1 - 0.06), (px0 + 0.06, px1 - 0.18), (px0 + 0.06, px0 + 0.3),
                                      (px0 + 0.36, px1 - 0.06), (px0 + 0.06, px0 + 0.3), (px0 + 0.36, px1 - 0.06))):
            z = pz1 - 0.32 - i * 0.1
            a.rbox("Headline", (x0, yb - 0.085, z - (0.05 if i < 2 else 0.025)), (x1, yb - 0.07, z), "hqp_ink",
                   bev=0.002)
        a.rbox("Photo", (px0 + 0.06, yb - 0.085, pz0 + 0.06), (px0 + 0.3, yb - 0.07, pz0 + 0.26), "steel_dk",
               bev=0.003)
        # pull handle under the window
        a.rbox("Handle", (-0.42, yf - 0.1, 2.62), (-0.02, yf - 0.04, 2.7), "steel", bev=0.02)
        for hxp in (-0.38, -0.06):
            a.rbox("HandlePost", (hxp - 0.03, yf - 0.08, 2.63), (hxp + 0.03, yf + 0.02, 2.69), "steel", bev=0.01)
        # coin mechanism at the right of the door
        cx0, cx1 = 0.3, 0.74
        a.rbox("Coin", (cx0, yf - 0.12, 3.0), (cx1, yf + 0.02, 3.8), "steel", bev=0.035, seg=2)
        a.rbox("CoinSlot", (0.46, yf - 0.13, 3.55), (0.58, yf - 0.1, 3.7), "hqp_ink", bev=0.005)
        a.rbox("CoinReturn", (0.44, yf - 0.16, 3.16), (0.6, yf - 0.1, 3.3), "hqp_ink", bev=0.02)
        a.rbox("PriceTag", (0.36, yf - 0.125, 3.36), (0.68, yf - 0.11, 3.48), "hqp_white", bev=0.004)
        # lettering: front (two lines) and both sides
        Mf = face_frame("-Y", (0.0, yf + 0.005, 0.0))
        small_text(a, "Ink", "THE DAILY", 0.2, "hqp_ink", Mf @ Matrix.Translation((0, 0, 2.2)), d=0.025, fit=1.3)
        deco_text(a, "Ink", "GRIME", 0.42, "hqp_ink", Mf @ Matrix.Translation((0, 0, 1.62)), W=0.3, s=0.085, gap=0.07,
                  d=0.035, c=0.01, fit=1.36)
        a.rbox("Rule", (-0.68, yf - 0.02, 1.5), (0.68, yf + 0.01, 1.54), "hqp_ink", bev=0.005)
        for sx in (-1, 1):
            if sx < 0:
                Ms = frame(-Y, -X, (-hx - 0.0 + 0.005, 0.0, 0.0))
            else:
                Ms = frame(Y, X, (hx - 0.005, 0.0, 0.0))
            small_text(a, "Ink", "THE DAILY", 0.2, "hqp_ink", Ms @ Matrix.Translation((0, 0, 3.4)), d=0.025, fit=1.2)
            deco_text(a, "Ink", "GRIME", 0.42, "hqp_ink", Ms @ Matrix.Translation((0, 0, 2.82)), W=0.3, s=0.085,
                      gap=0.07, d=0.035, c=0.01, fit=1.2)
        for ob in a.parts:
            if ob.name.endswith("_Glass"):
                ob["double_sided"] = True
        a.rec["notes"] = (
            "Coin-op newspaper box 'THE DAILY GRIME' (the game's job newspaper), 1.6 x 1.4 x 4.5: yellow body and "
            "hood on a black pedestal, black lettering on the front and both sides, door window (HqNewspaperBox_Glass, "
            "double-sided) showing a folded paper, coin mechanism on the right with a price tag, pull handle. "
            "Front = -Y (window side). Pivot bottom centre. Collides (Box).")


# ------------------------------------------------------------------ 8. HqBrochureRack
def brochure_rack(lib, name="HqBrochureRack"):
    covers = (("hqp_blue", "hqp_yellow", "hqp_navy"), ("hqp_navy", "hqp_blue", "hqp_yellow"),
              ("hqp_yellow", "hqp_navy", "hqp_blue"))
    with lib.asset(name, category=CAT, collision="Box") as a:
        W = 1.4
        hx = W / 2
        a.rbox("Base", (-hx, -0.45, 0.0), (hx, 0.45, 0.05), "hqp_navy", bev=0.015)
        # stepped acrylic sides: tiers at y fronts -0.4, -0.12, 0.16; shelf heights 0.05, 0.3, 0.55
        tiers = [(-0.4, 0.05), (-0.12, 0.3), (0.16, 0.55)]
        prof = [(-0.42, 0.04), (0.44, 0.04), (0.44, 1.35), (0.14, 1.35), (0.14, 0.95), (-0.14, 0.95), (-0.14, 0.7),
                (-0.42, 0.7)]
        for sx in (-hx, hx - 0.04):
            prism(a, "Side", prof, 0.04, 0.008, "glass", frame(Y, X, (sx, 0.0, 0.0)), both=True)
        a.rbox("Back", (-hx + 0.03, 0.4, 0.04), (hx - 0.03, 0.44, 1.33), "glass")
        pw = (W - 0.08) / 3
        for t, (yf, zs) in enumerate(tiers):
            yback = yf + 0.26
            a.rbox("Shelf", (-hx + 0.03, yf, zs), (hx - 0.03, yback, zs + 0.03), "glass")
            a.rbox("Lip", (-hx + 0.03, yf, zs), (hx - 0.03, yf + 0.03, zs + 0.34), "glass")
            if t > 0:
                a.rbox("Riser", (-hx + 0.03, yf - 0.03, 0.04), (hx - 0.03, yf, zs + 0.03), "glass")
            for i in range(3):
                if i:
                    xd = -hx + 0.04 + pw * i
                    a.rbox("Divider", (xd - 0.012, yf + 0.03, zs + 0.02), (xd + 0.012, yback, zs + 0.2), "glass")
                cx = -hx + 0.04 + pw * (i + 0.5)
                sw = covers[t][i]
                # tri-fold leaflet leaning back 10 deg against the pocket back
                base = (cx, yf + 0.06, zs + 0.03)
                tilted(a, "Leaflet", base, (-0.18, 0.0, 0.0), (0.18, 0.07, 0.62), -10, "paper_w", bev=0.006)
                tilted(a, "Cover", base, (-0.175, -0.008, 0.02), (0.175, 0.01, 0.6), -10, sw, bev=0.004)
                band = "hqp_white" if sw != "hqp_white" else "hqp_navy"
                tilted(a, "CoverBand", base, (-0.176, -0.014, 0.34), (0.176, 0.0, 0.42), -10, band, bev=0.003)
                tilted(a, "CoverDot", base, (-0.06, -0.016, 0.46), (0.06, 0.0, 0.54), -10, "hqp_white", bev=0.01)
        # merge the cover pieces per swatch (roles differ only to keep variety readable in code)
        for ob in a.parts:
            if ob.name.endswith("_Back") or ob.name.endswith("_Side") or ob["swatch"] == "glass":
                ob["double_sided"] = True
        a.rec["notes"] = (
            "Countertop brochure rack 1.4 x 0.9 x 1.35: clear acrylic, three stepped tiers of three pockets, each with "
            "a tri-fold leaflet (blue / yellow / navy covers with a white band) leaning back 10 deg, navy base. "
            "Front = -Y (lowest tier). Pivot bottom centre: set it on a counter top. Collides (Box).")


# ------------------------------------------------------------------ 10. HqHighBayLight
def high_bay(lib, name="HqHighBayLight"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        r = 1.25
        bell = smooth_profile([(r, 0.0), (r * 0.93, 0.28), (r * 0.72, 0.62), (r * 0.5, 0.9), (0.42, 1.08)], 2)
        shell(a, "Reflector", bell, 0.03, "hqp_alu", seg=24)
        a.lathe("Rim", [(r - 0.03, -0.02), (r + 0.06, -0.02), (r + 0.06, 0.05), (r - 0.03, 0.05)], "hqp_alu", seg=24,
                closed=True)
        # driver housing with cooling fins
        prof = [(0, 0.98)]
        z = 1.02
        for i in range(5):
            prof += [(0.46, z), (0.52, z + 0.03), (0.52, z + 0.06), (0.46, z + 0.09)]
            z += 0.1
        prof += [(0.46, z), (0.4, z + 0.06), (0.14, z + 0.08), (0, z + 0.08)]
        a.lathe("Driver", prof, "steel_dk", seg=16)
        ztop = z + 0.08
        a.lathe("Lens", [(0, 0.9), (0.4, 0.9), (0.42, 0.94), (0.42, 1.0), (0, 1.0)], "bulb", seg=20)
        # hook eye, short chain-like cord, ceiling hook plate
        eye = [(0.0, 0.0, ztop - 0.02), (0.1, 0.0, ztop + 0.05), (0.12, 0.0, ztop + 0.18), (0.0, 0.0, ztop + 0.28),
               (-0.12, 0.0, ztop + 0.18), (-0.1, 0.0, ztop + 0.05), (0.0, 0.0, ztop - 0.02)]
        a.sweep("Eye", eye, 0.025, "steel", res=3)
        top = ztop + 1.6
        a.tube("Cord", (0, 0, ztop + 0.22), (0, 0, top - 0.12), 0.03, 0.03, "black", seg=8)
        a.lathe("Ferrule", [(0, ztop + 0.18), (0.05, ztop + 0.18), (0.05, ztop + 0.34), (0, ztop + 0.34)], "steel",
                seg=8)
        a.lathe("Canopy", [(0, top - 0.14), (0.26, top - 0.14), (0.3, top - 0.08), (0.3, top), (0, top)], "steel_dk",
                seg=16)
        no_collide(a)
        a.light("Lens", brightness=0.4, range_=40, color="F4F1E8")
        a.rec["notes"] = (
            f"Industrial LED high-bay: aluminium bell reflector {2 * (r + 0.06):.2f} dia, finned driver, glowing lens "
            f"inside the bell (soft white PointLight 0.4, range 40), hook eye and a 1.4 cord to a ceiling canopy. "
            f"Hangs from its top: the canopy top is {top:.2f} above the library pivot (bottom centre = reflector rim), "
            f"so place it with pivot y = joist / ceiling bottom - {top:.2f}. Non-colliding.")


# ------------------------------------------------------------------ 11. HqWallPackLight
def wall_pack(lib, name="HqWallPackLight"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall") as a:
        hw = 0.62
        a.rbox("Backplate", (-hw - 0.04, -0.12, 0.0), (hw + 0.04, 0.0, 1.12), "hqp_bronze", bev=0.04, seg=2)
        a.rbox("Housing", (-hw, -0.82, 0.62), (hw, -0.08, 1.1), "hqp_bronze", bev=0.07, seg=2, taper=(0.96, 0.92))
        lens = [(-0.08, 0.08), (-0.08, 0.66), (-0.76, 0.66), (-0.52, 0.08)]
        prism(a, "Lens", lens, 2 * hw - 0.12, 0.02, "bulb", frame(Y, X, (-hw + 0.06, 0.0, 0.0)), both=True)
        for sx in (-hw, hw - 0.08):
            prism(a, "Cheek", [(-0.08, 0.04), (-0.08, 0.68), (-0.8, 0.68), (-0.54, 0.04)], 0.08, 0.02, "hqp_bronze",
                  frame(Y, X, (sx, 0.0, 0.0)), both=True)
        a.rbox("Sill", (-hw, -0.56, 0.02), (hw, -0.06, 0.12), "hqp_bronze", bev=0.03)
        # wire guard bars across the refractor
        for f in (0.35, 0.7):
            zb = 0.08 + 0.58 * f
            yb = -0.52 - 0.24 * f
            a.rbox("Guard", (-hw + 0.02, yb - 0.06, zb - 0.025), (hw - 0.02, yb - 0.01, zb + 0.025), "hqp_bronze",
                   bev=0.012)
        a.rbox("Photocell", (-0.08, -0.5, 1.08), (0.08, -0.34, 1.2), "plastic_g", bev=0.03)
        no_collide(a)
        a.light("Lens", brightness=0.5, range_=22, color="FFE9C8")
        a.rec["notes"] = (
            "Exterior LED wall pack (dark bronze) with a glowing refractor angled down and two guard bars, photocell "
            "on top; soft warm PointLight 0.5, range 22. 1.32 wide x 0.82 out x 1.2 tall. Wall pivot: Studio pivot = "
            "centre of the back plate (0.6 above its bottom). Mount ~1.5 above a door head. Non-colliding.")


if __name__ == "__main__":
    lib = Library("gen_hq_props")
    crew_zone(lib)
    bay_status_sign(lib)
    bay_status_sign(lib, "HqBayStatusSignDrop", rod=19.55 - 5.1)
    sign_band(lib)
    for n in (1, 2, 3, 4):
        bay_number(lib, n)
    pylon(lib)
    dispatch_kiosk(lib)
    newspaper_box(lib)
    brochure_rack(lib)
    aisle_hatch(lib)
    high_bay(lib)
    wall_pack(lib)
    lib.finish()
