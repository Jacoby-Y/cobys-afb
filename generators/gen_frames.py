"""D1 frames: framed wall art in the house's sizes, canvas print, posters, wall / round / dresser mirrors (ASSET_LIB.md 4.3).

Sizes copy the old Suburban House (reference/suburban-house/HouseFurniture.py art() and mirror()). Wall pieces use pivot="wall":
origin = centre of the back face, back flat on the wall at y = 0, the piece stands out toward -Y. Front = -Y.

Brief
- Seen from standing height at arm's length: frames are read as picture frames, mirrors as clean glass in a frame.
- Style A, clean realistic: framed art = mitred moulding (stepped profile swept round the rectangle so the corners are
  true 45 degree mitres), a white mat, a canvas panel and an abstract colour-block composition (rectangles, discs,
  half discs, triangles) built as slightly raised geometry in palette colours, a different composition per asset.
- ArtFrameA..K: outer sizes of every distinct art() call in the old house (1.5x1.5 .. 6.0x2.4). <= 600 tris each.
- CanvasPrintA 3.0 x 2.4 x 0.2: frameless gallery-wrapped canvas, the colour bands run round the side edges.
- PosterA (thin frame) 2.2 x 3.0, PosterClipA (paper held by two clip bars) 2.0 x 2.8.
- Mirrors (glass = separate <Asset>_CleanMirror part, the `mirror` swatch; these get wiped): WallMirrorTallA
  (foyer 3.0x3.6 glass), WallMirrorSmallA (half bath 2.2x3.0), WallMirrorWideA (master bath 5.4x3.2, brass),
  WallMirrorWhiteA (bath 2 5.4x3.2, white frame), DresserMirrorA (master dresser 3.6x2.6, walnut + brass bead),
  RoundMirrorA (3.2 dia). Old frame bars were 0.22 wide around the glass: outer = glass + 0.44.
- Everything non-colliding (all are thin wall decor), collision Box.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "art_lav": ("A99BC4", 0.85, 0.0, "SmoothPlastic", 0),
})


# ------------------------------------------------------------------ helpers
def no_collide(a):
    for ob in a.parts:
        ob["collide"] = False


def outline(shape, hx, hz, n):
    if shape == "rect":
        return [(hx, hz), (-hx, hz), (-hx, -hz), (hx, -hz)]
    return [(hx * math.cos(math.tau * i / n), hz * math.sin(math.tau * i / n)) for i in range(n)]


def ring(a, role, shape, hx, hz, prof, swatch, n=40):
    """Moulding: closed profile [(inset from the outer edge, height out of the wall)] swept round the outline.
    The loops are the same rectangle / ellipse inset by u, so rectangle corners are exact mitres."""
    bm = bmesh.new()
    loops = []
    for u, d in prof:
        pts = outline(shape, hx - u, hz - u if shape == "rect" else hz - u, n)
        loops.append([bm.verts.new((x, -d, z)) for x, z in pts])
    m, L = len(loops[0]), len(loops)
    for j in range(L):
        A, B = loops[j], loops[(j + 1) % L]
        for i in range(m):
            bm.faces.new((A[i], A[(i + 1) % m], B[(i + 1) % m], B[i]))
    return a._finish(role, bm, swatch)


def prism(a, role, pts, y_back, y_front, swatch, keep=False, collide=True):
    """Flat polygon (x, z) extruded from y_back (toward the wall) to y_front (toward -Y)."""
    bm = bmesh.new()
    back = [bm.verts.new((x, y_back, z)) for x, z in pts]
    front = [bm.verts.new((x, y_front, z)) for x, z in pts]
    n = len(pts)
    bm.faces.new(back)
    bm.faces.new(front)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((back[i], back[j], front[j], front[i]))
    return a._finish(role, bm, swatch, keep=keep)


def circle_pts(cx, cz, r, n=20, a0=0.0, a1=math.tau, close=False):
    full = abs(a1 - a0 - math.tau) < 1e-6
    k = n if full else n + 1
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / (n if not full else n)),
            cz + r * math.sin(a0 + (a1 - a0) * i / (n if not full else n))) for i in range(k)]
    return pts


# ------------------------------------------------------------------ abstract compositions
def compose(a, kind, cx, cz, yf, cols):
    """Raised colour-block composition on a canvas of half sizes cx, cz whose front face is at y = yf.
    Coordinates are fractions of the half sizes; shapes are 0.018 thick and embedded 0.004 into the canvas."""
    yb, yfr = yf + 0.004, yf - 0.014
    m = min(cx, cz)
    k = [0]

    def sh(pts, c):
        k[0] += 1
        prism(a, f"Art{k[0]}", pts, yb, yfr, cols[c])

    def rect(u0, v0, u1, v1, c):
        x0, x1, z0, z1 = u0 * cx, u1 * cx, v0 * cz, v1 * cz
        sh([(x1, z1), (x0, z1), (x0, z0), (x1, z0)], c)

    def disc(u, v, rf, c, n=20):
        sh(circle_pts(u * cx, v * cz, rf * m, n), c)

    def half(u, v, rf, c, n=14):
        sh(circle_pts(u * cx, v * cz, rf * m, n, 0.0, math.pi), c)

    def tri(p0, p1, p2, c):
        sh([(p0[0] * cx, p0[1] * cz), (p1[0] * cx, p1[1] * cz), (p2[0] * cx, p2[1] * cz)][::-1], c)

    if kind == "blocks":
        rect(-0.86, -0.72, -0.08, 0.78, 0)
        rect(0.04, -0.72, 0.86, -0.06, 1)
        disc(0.45, 0.40, 0.34, 2)
        rect(0.04, 0.0, 0.86, 0.06, 3)
    elif kind == "sun":
        half(0.0, -0.08, 0.55, 0)
        rect(-0.9, -0.20, 0.9, -0.34, 1)
        rect(-0.9, -0.46, 0.9, -0.58, 2)
        rect(-0.9, -0.70, 0.9, -0.80, 3)
        disc(-0.6, 0.55, 0.14, 3, 16)
    elif kind == "stripes":
        xs = [-0.9, -0.62, -0.38, -0.05, 0.22, 0.52, 0.9]
        tops = [0.55, 0.85, 0.3, 0.7, 0.45, 0.8]
        for i in range(6):
            rect(xs[i] + 0.03, -0.85, xs[i + 1] - 0.03, tops[i], i % 4)
        disc(0.1, -0.1, 0.2, 3, 16)
    elif kind == "arches":
        for i, (u, h, c) in enumerate(((-0.55, 0.15, 0), (0.0, 0.45, 1), (0.55, 0.0, 2))):
            rf = 0.3 if cx > cz else 0.2           # arch half width as a fraction of m
            ux = rf * m / cx
            rect(u - ux, -0.8, u + ux, h, c)
            half(u, h, rf, c)
        rect(-0.9, -0.88, 0.9, -0.8, 3)
    elif kind == "peaks":
        tri((-0.9, -0.75), (-0.2, 0.55), (0.5, -0.75), 0)
        tri((-0.1, -0.75), (0.55, 0.2), (0.95, -0.75), 1)
        disc(0.5, 0.58, 0.2, 2, 18)
        rect(-0.9, -0.88, 0.95, -0.75, 3)
    elif kind == "dots":
        disc(-0.5, 0.15, 0.42, 0)
        disc(0.0, -0.1, 0.3, 1)
        disc(0.5, 0.2, 0.36, 2)
        rect(-0.8, -0.65, 0.8, -0.58, 3)
    elif kind == "grid":
        rect(-0.85, 0.05, -0.1, 0.8, 0)
        rect(0.0, 0.05, 0.85, 0.8, 1)
        rect(-0.85, -0.8, 0.0, -0.1, 2)
        rect(0.1, -0.8, 0.85, -0.1, 3)
    elif kind == "waves":
        rect(-0.9, 0.35, 0.9, 0.5, 0)
        rect(-0.9, 0.0, 0.9, 0.15, 1)
        rect(-0.9, -0.35, 0.9, -0.2, 2)
        disc(0.6, -0.65, 0.16, 3, 16)
        rect(-0.9, -0.8, 0.2, -0.7, 3)


# ------------------------------------------------------------------ framed art
def art_frame(lib, name, w, h, kind, bg, cols, frame, **_):
    hx, hz = w / 2, h / 2
    fw = min(0.26, max(0.16, 0.09 * min(w, h) + 0.04))
    mat = min(0.34, max(0.12, 0.11 * min(w, h)))
    with lib.asset(name, category="Decor", collision="Box", pivot="wall",
                   notes=f"Framed abstract art {w} x {h}, wall pivot (back centre). Image = Canvas + raised "
                         f"Art* shapes (swappable). Non-colliding.") as a:
        prof = [(0, 0), (0, 0.15), (0.03, 0.18), (0.4 * fw, 0.20), (0.6 * fw, 0.17), (0.7 * fw, 0.12),
                (0.85 * fw, 0.12), (fw, 0.16), (fw, 0)]
        ring(a, "Frame", "rect", hx, hz, prof, frame)
        a.rbox("Mat", (-hx + fw - 0.02, -0.09, -hz + fw - 0.02), (hx - fw + 0.02, 0.0, hz - fw + 0.02), "paint_w",
               bev=0.01)
        cxh, czh = hx - fw - mat, hz - fw - mat
        a.rbox("Canvas", (-cxh, -0.115, -czh), (cxh, -0.07, czh), bg, bev=0.008)
        compose(a, kind, cxh, czh, -0.115, cols)
        no_collide(a)


ART = [
    # name, w, h, kind, bg, cols, frame            old: placed
    ("ArtFrameA", 1.5, 1.5, "dots", "rug_cream", ("fab_yellow", "rug_olive", "fab_terra", "rug_navy"), "wood_dk"),    # Dining_Art
    ("ArtFrameB", 3.0, 2.2, "sun", "paint_cr", ("rug_olive", "fab_blue", "fab_terra", "rug_navy"), "walnut"),       # Hall_Art1, UpperHall_Art1
    ("ArtFrameC", 2.2, 3.0, "peaks", "rug_cream", ("rug_navy", "fab_blue", "fab_mustard", "paint_cr"), "wood_dk"),  # Hall_Art2
    ("ArtFrameD", 3.0, 2.4, "blocks", "fab_linen", ("rug_navy", "fab_yellow", "fab_terra", "wood_dk"), "black"),    # Office_Art
    ("ArtFrameE", 4.0, 2.2, "waves", "rug_cream", ("blanket_2", "fab_yellow", "rug_navy", "fab_terra"), "oak"),     # Bedroom2/3_Art
    ("ArtFrameF", 3.6, 2.6, "stripes", "paint_cr", ("fab_yellow", "rug_navy", "fab_terra", "rug_olive"), "wood_dk"),  # StairHall_Art
    ("ArtFrameG", 5.0, 2.8, "arches", "fab_linen", ("fab_terra", "rug_olive", "fab_mustard", "rug_navy"), "walnut"),  # Living_Art
    ("ArtFrameH", 4.0, 3.0, "grid", "rug_cream", ("rug_navy", "fab_mustard", "fab_blue", "rug_rust"), "black"),     # Family_Art
    ("ArtFrameI", 6.0, 2.4, "sun", "fab_linen", ("rug_olive", "fab_oat", "fab_terra", "paint_cr"), "wood_dk"),      # Master_Art
    ("ArtFrameJ", 2.0, 2.6, "dots", "paint_cr", ("art_lav", "rug_olive", "fab_blue", "rug_rust"), "walnut"),        # UpperHall_Art3
    ("ArtFrameK", 3.6, 2.4, "peaks", "paint_cr", ("fab_mustard", "fab_blue", "rug_rust", "rug_navy"), "oak"),       # UpperHall_Art2
]


# ------------------------------------------------------------------ canvas print and posters
def canvas_print(lib, name="CanvasPrintA", w=3.0, h=2.4, d=0.2):
    hx, hz = w / 2, h / 2
    with lib.asset(name, category="Decor", collision="Box", pivot="wall",
                   notes="Frameless gallery-wrapped canvas 3.0 x 2.4 x 0.2, wall pivot. Colour bands wrap round the "
                         "side edges. Non-colliding.") as a:
        a.rbox("Body", (-hx, -d, -hz), (hx, 0.0, hz), "rug_cream", bev=0.02)
        cols = ("fab_terra", "rug_navy", "fab_mustard", "rug_olive")
        # bands that run over the side edges (wrapped canvas)
        a.rbox("WrapBand1", (-hx - 0.002, -d - 0.004, hz * 0.30), (hx + 0.002, -d * 0.4, hz * 0.52), "rug_navy",
               bev=0.012)
        a.rbox("WrapBand2", (-hx - 0.002, -d - 0.004, -hz * 0.50), (hx + 0.002, -d * 0.4, -hz * 0.30), "fab_terra",
               bev=0.012)
        compose(a, "sun", hx * 0.98, hz * 0.98, -d - 0.004, cols)
        no_collide(a)


def poster_framed(lib, name="PosterA", w=2.2, h=3.0):
    hx, hz = w / 2, h / 2
    fw = 0.1
    with lib.asset(name, category="Decor", collision="Box", pivot="wall",
                   notes="Poster 2.2 x 3.0 in a thin black frame, wall pivot. Non-colliding.") as a:
        ring(a, "Frame", "rect", hx, hz, [(0, 0), (0, 0.1), (0.07, 0.1), (fw, 0.06), (fw, 0)], "black")
        a.rbox("Paper", (-hx + fw - 0.01, -0.05, -hz + fw - 0.01), (hx - fw + 0.01, 0.0, hz - fw + 0.01), "paint_w",
               bev=0.006)
        ih, iz = hx - fw - 0.1, hz - fw - 0.1
        a.rbox("Image", (-ih, -0.062, -iz * 0.9), (ih, -0.04, iz), "fab_oat", bev=0.005)
        compose(a, "peaks", ih, iz * 0.95, -0.062, ("rug_navy", "fab_terra", "fab_mustard", "rug_olive"))
        no_collide(a)


def poster_clip(lib, name="PosterClipA", w=2.0, h=2.8):
    hx, hz = w / 2, h / 2
    with lib.asset(name, category="Decor", collision="Box", pivot="wall",
                   notes="Unframed poster 2.0 x 2.8 held by two black clip bars (top / bottom), wall pivot. "
                         "Non-colliding.") as a:
        a.rbox("Paper", (-hx, -0.04, -hz), (hx, 0.0, hz), "paint_w", bev=0.006)
        ih, iz = hx - 0.14, hz - 0.3
        a.rbox("Image", (-ih, -0.055, -iz), (ih, -0.035, iz), "rug_cream", bev=0.005)
        compose(a, "stripes", ih, iz, -0.055, ("rug_rust", "fab_blue", "fab_mustard", "rug_olive"))
        for sz, nm in ((hz - 0.12, "ClipTop"), (-hz + 0.12, "ClipBottom")):
            a.rbox(nm, (-hx - 0.04, -0.11, sz - 0.12), (hx + 0.04, 0.0, sz + 0.12), "black", bev=0.03, seg=1)
        no_collide(a)


# ------------------------------------------------------------------ mirrors
def wall_mirror(lib, name, gw, gh, frame, bead=None, fw=0.22, note=""):
    ow, oh = gw + 2 * fw, gh + 2 * fw
    hx, hz = ow / 2, oh / 2
    with lib.asset(name, category="Decor", collision="Box", pivot="wall",
                   notes=f"Wall mirror, glass {gw} x {gh}, outer {ow:.2f} x {oh:.2f}, wall pivot. "
                         f"CleanMirror = the glass (wipe). {note} Non-colliding.") as a:
        prof = [(0, 0), (0, 0.14), (0.03, 0.17), (0.3 * fw, 0.18), (0.45 * fw, 0.14), (0.6 * fw, 0.14),
                (0.72 * fw, 0.17), (0.88 * fw, 0.17), (fw, 0.13), (fw, 0)]
        ring(a, "Frame", "rect", hx, hz, prof, frame)
        if bead:   # inner bead in a second colour, stands slightly proud of the lip
            ring(a, "Bead", "rect", hx - fw + 0.1, hz - fw + 0.1,
                 [(0, 0.10), (0, 0.145), (0.025, 0.155), (0.1, 0.13), (0.1, 0.10)], bead)
        a.rbox("Backer", (-hx + fw - 0.05, -0.05, -hz + fw - 0.05), (hx - fw + 0.05, 0.0, hz - fw + 0.05), "wood_dk")
        a.rbox("CleanMirror", (-gw / 2 - 0.04, -0.095, -gh / 2 - 0.04), (gw / 2 + 0.04, -0.05, gh / 2 + 0.04),
               "mirror", bev=0.012)
        no_collide(a)


def round_mirror(lib, name="RoundMirrorA", dia=3.2, fw=0.24):
    r = dia / 2 + fw
    with lib.asset(name, category="Decor", collision="Box", pivot="wall",
                   notes=f"Round wall mirror, glass dia {dia}, outer dia {2 * r:.2f}, brass frame, wall pivot. "
                         "CleanMirror = the glass (wipe). Non-colliding.") as a:
        prof = [(0, 0), (0, 0.14), (0.03, 0.17), (0.3 * fw, 0.19), (0.5 * fw, 0.15), (0.65 * fw, 0.15),
                (0.8 * fw, 0.17), (fw, 0.13), (fw, 0)]
        ring(a, "Frame", "ellipse", r, r, prof, "brass", n=48)
        prism(a, "Backer", circle_pts(0, 0, r - fw + 0.05, 48), -0.05, 0.0, "wood_dk")
        prism(a, "CleanMirror", circle_pts(0, 0, dia / 2 + 0.04, 48), -0.095, -0.05, "mirror", keep=True)
        no_collide(a)


if __name__ == "__main__":
    lib = Library("gen_frames")
    for nm, w, h, kind, bg, cols, fr in ART:
        art_frame(lib, nm, w, h, kind, bg, cols, fr)
    canvas_print(lib)
    poster_framed(lib)
    poster_clip(lib)
    wall_mirror(lib, "WallMirrorTallA", 3.0, 3.6, "brass", note="Old Foyer_MirrorFrame / Foyer_MirrorGlass.")
    wall_mirror(lib, "WallMirrorSmallA", 2.2, 3.0, "brass", note="Old HalfBath_MirrorFrame / Glass_HalfBathMirror.")
    wall_mirror(lib, "WallMirrorWideA", 5.4, 3.2, "brass", note="Old MasterBath_MirrorFrame / Glass_MasterBathMirror.")
    wall_mirror(lib, "WallMirrorWhiteA", 5.4, 3.2, "paint_w", note="Old Bath2_MirrorFrame / Glass_Bath2Mirror.")
    wall_mirror(lib, "DresserMirrorA", 3.6, 2.6, "walnut", bead="brass", fw=0.3,
                note="Old MasterDresser_MirrorFrame / Master_DresserMirrorGlass.")
    round_mirror(lib)
    lib.finish()
