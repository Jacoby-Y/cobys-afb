"""Post office: mail and packages (NEXT_MODELS.md "Post office: mail and packages").

Small pickups and dressing props at real scale (1 stud = 0.28 m): letters, flats, mailers, parcels, stamps,
labels, rubber bands, mail trays, tubs and canvas sacks. Generic: no postal service names or logos; the
"priority-style" envelope is a plain white cardboard envelope with red and blue bands.

Style A, clean realistic, every swatch SmoothPlastic. 1 unit = 1 stud, standing on z = 0, front = -Y.
Flat items lie flat with their printed / address side up. Budgets: small decor <= 600 tris; sacks, trays and tubs
<= 1,500. Held items (letters, parcels, bundles, trays, tubs, sacks) carry a Grip at their centre (sack: the neck).
Separate parts: PostTubSealed_Lid (lift-off lid, kept).
"""

import math
import os
import sys
from contextlib import contextmanager

import bmesh
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R  # noqa: E402
from gen_bins import bucket, at, flipped  # noqa: E402
from gen_bath import join_parts  # noqa: E402

CAT = "PostMail"
INK = "panel_dk"      # printed / handwritten lines
TAPE = "paint_cr"     # packing tape (same as the clutter boxes)
STRING = "c_cream"    # cotton twine


# ------------------------------------------------------------------ helpers
def T(x=0.0, y=0.0, z=0.0, rx=0.0, ry=0.0, rz=0.0):
    return Matrix.Translation((x, y, z)) @ Euler((R(rx), R(ry), R(rz)), "XYZ").to_matrix().to_4x4()


@contextmanager
def xf(a, M):
    """Parts made inside the block are moved by M (nest for groups of groups)."""
    i0 = len(a.parts)
    yield
    for ob in a.parts[i0:]:
        ob.matrix_basis = M @ ob.matrix_basis


def bx(a, role, x0, x1, y0, y1, z0, z1, sw, bev=0.0, seg=1, **kw):
    return a.rbox(role, (x0, y0, z0), (x1, y1, z1), sw, bev=bev, seg=seg, **kw)


def prism(a, role, pts, z0, z1, sw, bev=0.0, keep=False):
    """Extrude a CCW (x, y) outline from z0 to z1, optional small chamfer."""
    bm = bmesh.new()
    b = [bm.verts.new((x, y, z0)) for x, y in pts]
    t = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    bm.faces.new(list(reversed(b)))
    bm.faces.new(t)
    for i in range(n):
        bm.faces.new((b[i], b[(i + 1) % n], t[(i + 1) % n], t[i]))
    if bev > 0:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    return a._finish(role, bm, sw, keep=keep)


def ring_flat(a, role, cx, cy, r0, r1, z0, z1, sw, seg=12):
    return a.lathe(role, [(r0, z0), (r1, z0), (r1, z1), (r0, z1)], sw, seg=seg, loc=(cx, cy, 0), closed=True)


def disc(a, role, cx, cy, r, z0, z1, sw, seg=12):
    return a.lathe(role, [(0, z0), (r, z0), (r, z1), (0, z1)], sw, seg=seg, loc=(cx, cy, 0))


def lines(a, role, x0, y0, lens, dy, z, sw, w=0.012):
    """Printed / written lines lying on a surface at height z (left-aligned at x0, going down in y)."""
    for i, L in enumerate(lens):
        y = y0 - i * dy
        bx(a, role, x0, x0 + L, y - w / 2, y + w / 2, z - 0.001, z + 0.0015, sw)


def cord(a, role, pts, r, sw, closed=False, sides=6, up=None, keep=False):
    """Tube along a polyline. r = radius or (rN, rB) for a flat strip (rN along the normal N, rB along T x N).
    up: fixed vector the normal is taken from (planar loops: the loop's plane normal, no twist);
    otherwise parallel transport."""
    rn, rb = (r, r) if not isinstance(r, tuple) else r
    P = [Vector(p) for p in pts]
    n = len(P)
    Ts = []
    for i in range(n):
        if closed:
            d = P[(i + 1) % n] - P[i - 1]
        else:
            d = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        Ts.append(d.normalized())
    bm = bmesh.new()
    rings = []
    if up is None:
        ref = Vector((0, 0, 1)) if abs(Ts[0].z) < 0.9 else Vector((1, 0, 0))
        N = Ts[0].cross(ref).normalized()
    for i in range(n):
        if up is not None:
            U = Vector(up)
            N = (U - Ts[i] * U.dot(Ts[i])).normalized()
        else:
            N = (N - Ts[i] * N.dot(Ts[i])).normalized()
        B = Ts[i].cross(N)
        rings.append([bm.verts.new(P[i] + rn * math.cos(k * math.tau / sides) * N
                                   + rb * math.sin(k * math.tau / sides) * B) for k in range(sides)])
    for j in range(n if closed else n - 1):
        A, Bq = rings[j], rings[(j + 1) % n]
        for k in range(sides):
            bm.faces.new((A[k], A[(k + 1) % sides], Bq[(k + 1) % sides], Bq[k]))
    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return a._finish(role, bm, sw, keep=keep)


def loft_rings(a, role, rings, sw, cap0=False, cap1=False, keep=False, double_sided=False, recalc=False):
    """Loft rings of points (same count, CCW seen from the end the loft goes towards): faces point outward."""
    bm = bmesh.new()
    L = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for j in range(len(L) - 1):
        A, B = L[j], L[j + 1]
        for i in range(n):
            bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    if cap0:
        bm.faces.new(list(reversed(L[0])))
    if cap1:
        bm.faces.new(L[-1])
    return a._finish(role, bm, sw, keep=keep, recalc=recalc, double_sided=double_sided)


def rrect_pts(w, d, r, k=2, cx=0.0, cy=0.0):
    """Rounded rectangle outline, CCW."""
    pts = []
    for qx, qy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180),
                       (w / 2 - r, -d / 2 + r, 270)):
        for i in range(k + 1):
            ang = R(a0 + 90 * i / k)
            pts.append((cx + qx + r * math.cos(ang), cy + qy + r * math.sin(ang)))
    return pts


def clipped_tag(w, d, c):
    """Shipping-tag outline (corners clipped at the -X end), CCW, centred."""
    return [(-w / 2, -d / 2 + c), (-w / 2 + c, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2 + c, d / 2),
            (-w / 2, d / 2 - c)]


def stamp_tile(a, role, x0, x1, y0, y1, z, pic="c_blue", accent="post_red"):
    """Postage stamp lying on a surface at z: cream paper, picture, value corner."""
    bx(a, role + "Base", x0, x1, y0, y1, z - 0.001, z + 0.0015, "c_cream")
    m = (x1 - x0) * 0.14
    bx(a, role + "Pic", x0 + m, x1 - m, y0 + m * 1.6, y1 - m, z, z + 0.0025, pic)
    bx(a, role + "Val", x0 + m, x0 + (x1 - x0) * 0.45, y0 + m * 0.4, y0 + m * 1.3, z, z + 0.0025, accent)


def barcode(a, role, x0, y0, w, h, z, n=14, sw="black"):
    """Vertical bars from x0 over width w, height h (in y), lying at z."""
    pat = [1.0, 0.5, 0.5, 1.5, 0.5, 1.0, 0.5, 2.0, 0.5, 1.0, 1.5, 0.5, 1.0, 0.5, 1.5, 0.5, 1.0, 0.5]
    pat = pat[:n]
    unit = w / (sum(pat) * 2)
    x = x0
    for i, p in enumerate(pat):
        bx(a, role, x, x + p * unit, y0, y0 + h, z - 0.001, z + 0.0015, sw)
        x += p * unit * 2


def ship_label(a, role, w, d, z=0.0, bars=14):
    """4 x 6 style shipping label lying at z (centred): service block, addresses, barcode, 2D code."""
    bx(a, role, -w / 2, w / 2, -d / 2, d / 2, z, z + 0.004, "paper_w", bev=0.0015)
    zt = z + 0.004
    bx(a, role + "Svc", -w / 2 + w * 0.06, -w / 2 + w * 0.3, d / 2 - d * 0.22, d / 2 - d * 0.05, zt - 0.001,
       zt + 0.0015, "black")
    lines(a, role + "From", -w / 2 + w * 0.36, d / 2 - d * 0.08, (w * 0.42, w * 0.34, w * 0.38), d * 0.045, zt, INK,
          w=d * 0.018)
    for y in (d / 2 - d * 0.25, -d / 2 + d * 0.42):
        bx(a, role + "Rule", -w / 2 + w * 0.04, w / 2 - w * 0.04, y - d * 0.006, y + d * 0.006, zt - 0.001,
           zt + 0.0015, "black")
    lines(a, role + "To", -w / 2 + w * 0.12, d / 2 - d * 0.32, (w * 0.62, w * 0.55, w * 0.68, w * 0.4),
          d * 0.055, zt, INK, w=d * 0.024)
    barcode(a, role + "Bar", -w / 2 + w * 0.1, -d / 2 + d * 0.2, w * 0.8, d * 0.17, zt, n=bars)
    bx(a, role + "Code", -w / 2 + w * 0.08, -w / 2 + w * 0.24, -d / 2 + d * 0.04, -d / 2 + d * 0.15, zt - 0.001,
       zt + 0.0015, "black")


# ------------------------------------------------------------------ letters and flats
def envelope(a, W=0.86, D=0.375, Tk=0.012, sw="paper_w", face="front", stamp=True, address=True, pic="c_blue",
             pre="Env", flap_open=False, simple=False):
    """Envelope lying flat at the origin. face='front': address side up; 'back': flap side up."""
    e = 0.004
    bx(a, pre + "Body", -W / 2, W / 2, -D / 2, D / 2, 0, Tk, sw, bev=0.0 if simple else min(0.004, Tk * 0.35))
    z = Tk
    if simple:   # buried in a stack: body only
        return
    if face == "front":
        if address:
            lines(a, pre + "Addr", -W * 0.1, -D * 0.02, (W * 0.33, W * 0.29, W * 0.22), D * 0.11, z, INK,
                  w=D * 0.032)
            lines(a, pre + "Ret", -W / 2 + W * 0.05, D / 2 - D * 0.1, (W * 0.17, W * 0.14, W * 0.15), D * 0.075, z,
                  INK, w=D * 0.022)
        if stamp:
            sw_, sd = D * 0.2, D * 0.24
            x1, y1 = W / 2 - W * 0.03, D / 2 - D * 0.07
            stamp_tile(a, pre + "Stamp", x1 - sw_, x1, y1 - sd, y1, z, pic)
            cx, cy = x1 - sw_ - D * 0.13, y1 - sd / 2
            ring_flat(a, pre + "Mark", cx, cy, D * 0.07, D * 0.085, z - 0.001, z + 0.0015, INK)
            for k in (-1, 0, 1):   # wavy cancellation bars
                y = cy + k * D * 0.045
                bx(a, pre + "Cancel", cx - D * 0.1 - W * 0.13, cx - D * 0.1, y - D * 0.008, y + D * 0.008,
                   z - 0.001, z + 0.0015, INK)
    else:
        # back: bottom flap under the top flap, both a hair proud with a chamfer so their edges catch light
        prism(a, pre + "FlapB", [(-W / 2 + e, -D / 2 + e), (W / 2 - e, -D / 2 + e), (0, D * 0.14)], z - 0.001,
              z + 0.002, sw, bev=0.0012)
        if not flap_open:
            prism(a, pre + "FlapT", [(-W / 2 + e, D / 2 - e), (0, -D * 0.1), (W / 2 - e, D / 2 - e)], z - 0.001,
                  z + 0.0038, sw, bev=0.0014)
        else:   # opened flap folded back, lying flat beyond the top edge
            prism(a, pre + "FlapT", [(-W / 2 + e, D / 2 - 0.002), (W / 2 - e, D / 2 - 0.002), (0, D / 2 + D * 0.48)],
                  0, 0.004, sw, bev=0.0012)


def env_sealed(lib, name, sw, face, stamp, address, pic="c_blue", notes=""):
    with lib.asset(name, CAT, "Box", notes=notes) as a:
        envelope(a, sw=sw, face=face, stamp=stamp, address=address, pic=pic)
        a.grip((0, 0, 0.006))


def env_open(lib, name="PostEnvelopeOpen"):
    with lib.asset(name, CAT, "Box", notes="Opened letter envelope, flap side up, flap folded back, the folded "
                                           "letter pulled half out with its top panel opened flat.") as a:
        W, D = 0.86, 0.375
        envelope(a, W=W, D=D, face="back", flap_open=True, pre="Env")
        # folded letter (3 layers) sliding out of the mouth, its last panel opened out flat on the table
        lw, ld = W * 0.8, D * 0.86
        y0, y1 = -ld * 0.55, ld * 0.45
        with xf(a, T(0.05, D / 2, 0, rz=9)):   # pulled out a little askew, so the open flap shows beside it
            bx(a, "Letter", -lw / 2, lw / 2, y0, y1, 0.003, 0.0095, "paper_w", bev=0.002)
            # opened panel: comes off the packet edge and slopes down onto the table, text lines on it
            with xf(a, T(0, y1, 0.0095, rx=-1.1)):
                bx(a, "Panel", -lw / 2, lw / 2, 0, ld, -0.003, 0.0, "paper_w", bev=0.001)
                lines(a, "Text", -lw / 2 + 0.04, ld - 0.04, (lw * 0.55, lw * 0.82, lw * 0.78, lw * 0.84, lw * 0.6),
                      ld * 0.15, 0.0, INK, w=0.009)
        a.grip((0, 0, 0.006))


def env_manila(lib, name="PostEnvelopeManila"):
    with lib.asset(name, CAT, "Box", notes="9 x 12 manila clasp envelope (large flat), flap side up, brass clasp.") as a:
        W, D, Tk = 1.09, 0.82, 0.016
        bx(a, "Body", -W / 2, W / 2, -D / 2, D / 2, 0, Tk, "manila", bev=0.004)
        # gummed flap across the top with a curved / trapezoid outline
        fy = D / 2 - 0.004
        prism(a, "Flap", [(-W / 2 + 0.005, fy), (-W / 2 + 0.1, fy - 0.2), (-0.12, fy - 0.27), (0.12, fy - 0.27),
                          (W / 2 - 0.1, fy - 0.2), (W / 2 - 0.005, fy)][::-1], Tk - 0.001, Tk + 0.004, "manila",
              bev=0.0016)
        # side seam lines (folded edges) down the back
        for s in (-1, 1):
            bx(a, "Seam", s * (W / 2 - 0.03) - 0.004, s * (W / 2 - 0.03) + 0.004, -D / 2 + 0.02, fy - 0.2,
               Tk - 0.001, Tk + 0.0012, "kraft")
        cz = Tk + 0.004
        cy = fy - 0.32
        disc(a, "Washer", 0, cy, 0.05, Tk - 0.001, Tk + 0.003, "cardboard", seg=12)   # reinforcement on the body
        # clasp: plate with two prongs bent flat through the flap hole
        bx(a, "ClaspPlate", -0.035, 0.035, cy - 0.012, cy + 0.012, Tk + 0.002, Tk + 0.0045, "brass", bev=0.001)
        for s in (-1, 1):
            with xf(a, T(0, cy, cz, rz=s * 4)):
                x0, x1 = sorted((s * 0.004, s * 0.07))
                bx(a, "Prong", x0, x1, -0.007, 0.007, -0.0025, 0.0015, "brass", bev=0.001)
        disc(a, "Hole", 0, cy + 0.035, 0.012, Tk + 0.0035, Tk + 0.0048, "kraft", seg=8)
        a.grip((0, 0, 0.008))


def mailer(lib, name, sw, bubble):
    kind = "bubble mailer (yellow, poly-lined)" if bubble else "padded mailer (kraft)"
    with lib.asset(name, CAT, "Box", notes=f"Padded envelope: {kind}, 8.5 x 12, address label up, crimped seal "
                                           "at the closed end and a flap at the open end.") as a:
        W, D, h = 1.09, 0.77, 0.03
        # pillowy body: bulged top and bottom, bottom kept on the floor
        bx(a, "Body", -W / 2 + 0.05, W / 2 - 0.05, -D / 2, D / 2, 0.0, 2 * h, sw, bev=h * 0.85, seg=3)
        zc = h
        # crimped seal at -X (closed end) and the flap at +X, both flat strips with crimp ridges
        bx(a, "Crimp", -W / 2, -W / 2 + 0.07, -D / 2, D / 2, zc - 0.006, zc + 0.006, sw, bev=0.003)
        for i in range(4):
            x = -W / 2 + 0.012 + i * 0.014
            bx(a, "Rib", x, x + 0.004, -D / 2 + 0.01, D / 2 - 0.01, zc + 0.004, zc + 0.0085, sw)
        bx(a, "Flap", W / 2 - 0.07, W / 2, -D / 2, D / 2, zc + h * 0.3 - 0.006, zc + h * 0.3 + 0.006, sw, bev=0.003)
        if bubble:   # red tear strip along the flap
            bx(a, "Tear", W / 2 - 0.05, W / 2 - 0.035, -D / 2 + 0.005, D / 2 + 0.008, zc + h * 0.3 + 0.004,
               zc + h * 0.3 + 0.0075, "post_red")
            bx(a, "TearTab", W / 2 - 0.06, W / 2 - 0.025, D / 2 - 0.005, D / 2 + 0.03, zc + h * 0.3 + 0.004,
               zc + h * 0.3 + 0.0075, "post_red", bev=0.002)
        ztop = 2 * h + 0.002
        with xf(a, T(0.05, -0.04, ztop - 0.004, rz=-2)):
            bx(a, "Label", -0.22, 0.22, -0.14, 0.14, 0, 0.004, "paper_w", bev=0.0015)
            lines(a, "Addr", -0.17, 0.07, (0.3, 0.26, 0.32, 0.18), 0.05, 0.004, INK, w=0.016)
        stamp_tile(a, "Postage", 0.33, 0.4, 0.22, 0.31, ztop - 0.002, "post_red", accent="c_blue")
        a.grip((0, 0, zc))


def env_priority(lib, name="PostEnvelopePriority"):
    with lib.asset(name, CAT, "Box", notes="Priority-style cardboard envelope, generic: white board with a red "
                                           "band and a blue band, no brand. Address side up.") as a:
        W, D, Tk = 1.13, 0.86, 0.02
        bx(a, "Body", -W / 2, W / 2, -D / 2, D / 2, 0, Tk, "post_white", bev=0.005)
        z = Tk
        bx(a, "RedBand", -W / 2 + 0.004, W / 2 - 0.004, D / 2 - 0.16, D / 2 - 0.1, z - 0.001, z + 0.002, "post_red")
        bx(a, "BlueBand", -W / 2 + 0.004, W / 2 - 0.004, -D / 2 + 0.03, -D / 2 + 0.13, z - 0.001, z + 0.002,
           "post_blue")
        bx(a, "BlueBlock", -W / 2 + 0.05, -W / 2 + 0.33, D / 2 - 0.09, D / 2 - 0.02, z - 0.001, z + 0.002,
           "post_blue")
        # address panel: printed outline + lines
        x0, x1, y0, y1 = -0.12, 0.45, -0.3, 0.16
        for xa, xb, ya, yb in ((x0, x1, y1 - 0.008, y1), (x0, x1, y0, y0 + 0.008), (x0, x0 + 0.008, y0, y1),
                               (x1 - 0.008, x1, y0, y1)):
            bx(a, "Panel", xa, xb, ya, yb, z - 0.001, z + 0.0015, "post_blue")
        lines(a, "Addr", x0 + 0.06, y1 - 0.1, (0.4, 0.34, 0.42, 0.24), 0.08, z, INK, w=0.022)
        lines(a, "From", -W / 2 + 0.06, D / 2 - 0.22, (0.26, 0.2, 0.23), 0.06, z, INK, w=0.016)
        stamp_tile(a, "Stamp", W / 2 - 0.16, W / 2 - 0.06, D / 2 - 0.32, D / 2 - 0.2, z)
        # peel-and-seal flap line along the top edge (on the front it shows as an edge step)
        bx(a, "Seal", -W / 2 + 0.004, W / 2 - 0.004, D / 2 - 0.05, D / 2 - 0.004, z - 0.001, z + 0.003, "post_white",
           bev=0.0012)
        a.grip((0, 0, 0.01))


def postcard(lib, name, side):
    W, D, Tk = 0.54, 0.36, 0.008
    with lib.asset(name, CAT, "Box", notes=f"Postcard 4 x 6, {side} side up." + (
            " Picture: sky, hills, sun, red title banner." if side == "front" else
            " Message lines left, address lines and stamp right.")) as a:
        bx(a, "Card", -W / 2, W / 2, -D / 2, D / 2, 0, Tk, "paper_w", bev=0.002)
        z = Tk
        if side == "front":
            m = 0.025
            bx(a, "Sky", -W / 2 + m, W / 2 - m, -D / 2 + m, D / 2 - m, z - 0.001, z + 0.0015, "c_blue")
            hills = [(-W / 2 + m, -D / 2 + m), (W / 2 - m, -D / 2 + m), (W / 2 - m, 0.0), (0.16, 0.05), (0.05, -0.01),
                     (-0.08, 0.06), (-W / 2 + m, -0.03)]
            prism(a, "Hills", hills, z - 0.001, z + 0.0025, "c_green")
            hills2 = [(-W / 2 + m, -D / 2 + m), (0.1, -D / 2 + m), (-0.02, -0.06), (-0.14, -0.02), (-W / 2 + m, -0.07)]
            prism(a, "Field", hills2, z - 0.001, z + 0.0035, "leaf_lt")
            disc(a, "Sun", 0.15, 0.1, 0.04, z - 0.001, z + 0.0025, "c_yellow", seg=12)
            bx(a, "Banner", -W / 2 + 0.05, -W / 2 + 0.3, D / 2 - 0.1, D / 2 - 0.05, z - 0.001, z + 0.003, "post_red")
            lines(a, "Title", -W / 2 + 0.07, D / 2 - 0.075, (0.2,), 0.0, z + 0.003, "paper_w", w=0.012)
        else:
            bx(a, "Divide", -0.004, 0.004, -D / 2 + 0.04, D / 2 - 0.04, z - 0.001, z + 0.0015, INK)
            lines(a, "Msg", -W / 2 + 0.03, D / 2 - 0.06, (0.2, 0.22, 0.17, 0.21, 0.12), 0.055, z, INK, w=0.008)
            lines(a, "Addr", 0.04, -0.01, (0.18, 0.2, 0.15), 0.06, z, INK, w=0.008)
            bx(a, "StampBox", W / 2 - 0.1, W / 2 - 0.03, D / 2 - 0.11, D / 2 - 0.03, z - 0.001, z + 0.0012,
               "plastic_g")
            stamp_tile(a, "Stamp", W / 2 - 0.095, W / 2 - 0.035, D / 2 - 0.105, D / 2 - 0.035, z + 0.001, "post_red",
                       accent="c_blue")
        a.grip((0, 0, 0.004))


def greeting_card(lib, name="PostGreetingCard"):
    with lib.asset(name, CAT, "Box", notes="5 x 7 greeting card half out of a red envelope (flap open), card "
                                           "front with a green tree and gold star.") as a:
        W, D = 0.64, 0.45
        envelope(a, W=W, D=D, Tk=0.012, sw="c_red", face="back", flap_open=True, pre="Env")
        cw, cd = W * 0.93, D * 0.92
        yc = 0.1
        bx(a, "Card", -cw / 2, cw / 2, yc - cd / 2, yc + cd / 2, 0.012, 0.018, "c_cream", bev=0.002)
        z = 0.018
        with xf(a, T(0.0, yc + 0.07, z)):
            prism(a, "Tree", [(-0.1, -0.08), (0.1, -0.08), (0.0, 0.12)], -0.001, 0.0025, "c_green")
            bx(a, "Trunk", -0.015, 0.015, -0.11, -0.079, -0.001, 0.0025, "wood_dk")
            star = [(0.035 * (1 if k % 2 == 0 else 0.45) * math.cos(R(90 + 36 * k)),
                     0.035 * (1 if k % 2 == 0 else 0.45) * math.sin(R(90 + 36 * k)) + 0.13) for k in range(10)]
            prism(a, "Star", star, -0.001, 0.0035, "c_yellow")
        lines(a, "Greet", -0.12, yc - 0.16, (0.24,), 0.0, z, "c_red", w=0.014)
        a.grip((0, 0, 0.009))


# ------------------------------------------------------------------ bundles
def stack(a, items, pre="S", z0=0.0, fps=None):
    """items: (sw, W, D, Tk, yaw, dx, dy, face, stamp) envelopes stacked from z0; returns top z.
    fps collects footprints (M inverse, x0, x1, y0, y1, top) for hug_loop."""
    z = z0
    for i, (sw, W, D, Tk, yaw, dx, dy, face, st) in enumerate(items):
        M = T(dx, dy, z, rz=yaw)
        with xf(a, M):
            envelope(a, W=W, D=D, Tk=Tk, sw=sw, face=face, stamp=st, address=(face == "front"), pre=f"{pre}{i}",
                     simple=(i < len(items) - 1),
                     pic=("c_blue", "post_red", "c_green")[i % 3])
        if fps is not None:
            fps.append((M.inverted(), -W / 2, W / 2, -D / 2, D / 2, z + Tk))
        z += Tk - 0.0005
    return z + 0.0005


def hug_loop(fps, fixed, axis, zc, r, span=1.6, step=0.01):
    """Taut closed loop (band or twine) round a stack: axis 'x' = loop in the YZ plane at x = fixed, 'y' = in the
    XZ plane at y = fixed. Over the top it follows the upper convex hull of the stack (a stretched band bridges
    dips); underneath it runs flat at height zc (its centre). r = clearance off the surfaces."""
    def top(u):
        p = Vector((fixed, u, 0)) if axis == "x" else Vector((u, fixed, 0))
        h = None
        for Mi, x0, x1, y0, y1, zt in fps:
            q = Mi @ p
            if x0 <= q.x <= x1 and y0 <= q.y <= y1:
                h = zt if h is None else max(h, zt)
        return h
    sam = []
    for i in range(int(2 * span / step) + 1):
        u = -span + i * step
        h = top(u)
        if h is not None:
            sam.append((u, h + r))
    u0, u1 = sam[0][0] - r, sam[-1][0] + r
    pts = [(u0, sam[0][1] - r)] + sam + [(u1, sam[-1][1] - r)]
    hull = []
    for p in pts:   # upper hull, left to right
        while len(hull) >= 2 and ((hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1])
                                  - (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0])) >= 0:
            hull.pop()
        hull.append(p)
    loop = list(reversed(hull)) + [(u0, zc + r * 0.7), (u0 + r * 0.6, zc), (u1 - r * 0.6, zc), (u1, zc + r * 0.7)]
    out = []
    for u, z in loop:
        if not out or abs(out[-1][0] - u) + abs(out[-1][1] - z) > 1e-4:
            out.append((u, z))
    return [(fixed, u, z) if axis == "x" else (u, fixed, z) for u, z in out]


def band_loop(hd, z0, z1, x, rr=0.01, n=3):
    """Rounded-rectangle loop in the YZ plane at x (half depth hd, from z0 to z1)."""
    pts = []
    for cy, cz, a0 in ((hd - rr, z1 - rr, 0), (-hd + rr, z1 - rr, 90), (-hd + rr, z0 + rr, 180),
                       (hd - rr, z0 + rr, 270)):
        for k in range(n + 1):
            t = R(a0 + 90 * k / n)
            pts.append((x, cy + rr * math.cos(t), cz + rr * math.sin(t)))
    return pts


ENV_MIX = [("paper_w", 0.86, 0.375), ("paper_w", 0.86, 0.375), ("kraft", 0.82, 0.4), ("c_cream", 0.64, 0.45),
           ("paper_w", 0.86, 0.375), ("manila", 0.9, 0.42), ("paper_w", 0.86, 0.375), ("c_cream", 0.6, 0.42),
           ("kraft", 0.86, 0.375), ("paper_w", 0.86, 0.375)]
BAND = (0.022, 0.0045)   # rubber band strip: half width, half thickness


def env_bundle(lib, name="PostEnvelopeBundle"):
    with lib.asset(name, CAT, "Box", notes="Stack of ten mixed envelopes held by a rubber band.") as a:
        items = []
        for i, (sw, W, D) in enumerate(ENV_MIX):
            yaw = (-3, 2, -1, 4, -2, 1, 3, -4, 2, -1)[i]
            dx = (0.01, -0.02, 0.015, 0.0, -0.01, 0.02, 0.0, -0.015, 0.01, 0.0)[i]
            dy = (0.0, 0.01, -0.012, 0.0, 0.008, -0.01, 0.006, 0.0, -0.006, 0.0)[i]
            items.append((sw, W, D, 0.012, yaw, dx, dy, "front" if i == 9 else "back", i == 9))
        fps = []
        ztop = stack(a, items, z0=0.007, fps=fps)
        cord(a, "Band", hug_loop(fps, -0.18, "x", BAND[1], BAND[1] * 0.6), BAND, "rubber_band", closed=True,
             sides=4, up=(1, 0, 0))
        a.grip((0, 0, ztop / 2))


def junk_bundle(lib, name="PostJunkMailBundle"):
    with lib.asset(name, CAT, "Box", notes="Junk mail bundle: catalogue, magazine, folded flyer, window envelopes "
                                           "and a postcard, held with a rubber band.") as a:
        fps = []
        z = 0.007
        # catalogue (blue cover) and magazine (red cover) with cover pictures
        M = T(0.0, 0.0, z, rz=1)
        with xf(a, M):
            bx(a, "Cat", -0.41, 0.41, -0.53, 0.53, 0, 0.05, "paper_w", bev=0.006)
            bx(a, "CatCover", -0.412, 0.412, -0.532, 0.532, 0.045, 0.053, "c_blue", bev=0.003)
            bx(a, "CatPic", -0.3, 0.3, -0.36, 0.22, 0.052, 0.056, "c_cream")
            bx(a, "CatTitle", -0.3, 0.2, 0.32, 0.44, 0.052, 0.056, "paper_w")
        fps.append((M.inverted(), -0.412, 0.412, -0.532, 0.532, z + 0.053))
        z += 0.053
        M = T(0.03, -0.02, z, rz=-4)
        with xf(a, M):
            bx(a, "Mag", -0.375, 0.375, -0.5, 0.5, -0.0005, 0.025, "paper_w", bev=0.004)
            bx(a, "MagCover", -0.377, 0.377, -0.502, 0.502, 0.021, 0.027, "c_red", bev=0.002)
            bx(a, "MagPic", -0.28, 0.3, -0.42, 0.18, 0.026, 0.03, "c_yellow")
            bx(a, "MagTitle", -0.3, 0.3, 0.28, 0.42, 0.026, 0.03, "paper_w")
        fps.append((M.inverted(), -0.377, 0.377, -0.502, 0.502, z + 0.027))
        z += 0.027
        M = T(-0.08, 0.12, z, rz=3)
        with xf(a, M):     # folded flyer
            bx(a, "Flyer", -0.3, 0.3, -0.2, 0.2, -0.0005, 0.012, "c_yellow", bev=0.003)
            lines(a, "FlyerTxt", -0.24, 0.12, (0.4, 0.3, 0.44), 0.07, 0.012, "post_red", w=0.03)
        fps.append((M.inverted(), -0.3, 0.3, -0.2, 0.2, z + 0.012))
        z += 0.012
        for i, (yaw, dx, dy) in enumerate(((-2, 0.05, -0.18), (5, -0.04, -0.12))):
            M = T(dx, dy, z, rz=yaw)
            with xf(a, M):
                envelope(a, stamp=False, address=True, pre=f"Win{i}")
                bx(a, f"Window{i}", -0.15, 0.2, -0.1, 0.02, 0.0115, 0.0148, "glass")
            fps.append((M.inverted(), -0.43, 0.43, -0.1875, 0.1875, z + 0.012))
            z += 0.0115
        M = T(0.12, 0.25, z, rz=-7)
        with xf(a, M):
            bx(a, "Card", -0.27, 0.27, -0.18, 0.18, -0.0005, 0.008, "paper_w", bev=0.002)
            bx(a, "CardPic", -0.25, 0.25, -0.16, 0.16, 0.007, 0.0095, "c_green")
        fps.append((M.inverted(), -0.27, 0.27, -0.18, 0.18, z + 0.0095))
        z += 0.008
        cord(a, "Band", hug_loop(fps, 0.16, "x", BAND[1], BAND[1] * 0.6), (0.026, BAND[1]), "rubber_band",
             closed=True, sides=4, up=(1, 0, 0))
        a.grip((0, 0, z / 2))


def letter_bundle_tag(lib, name="PostLetterBundleTagged"):
    with lib.asset(name, CAT, "Box", notes="Bundle of #10 letters tied crosswise with twine, bow knot on top and "
                                           "a manila routing tag tied on at the knot.") as a:
        items = []
        mix = ("paper_w", "kraft", "paper_w", "c_cream", "paper_w", "paper_w", "kraft", "paper_w")
        for i in range(8):
            items.append((mix[i], 0.86, 0.375, 0.012, (1.5, -1, 0.5, -1.5, 1, -0.5, 1.2, 0)[i],
                          (0.008, -0.008, 0.0, 0.01)[i % 4], (0.0, 0.005, -0.005, 0.0)[i % 4],
                          "front" if i == 7 else "back", i == 7))
        r = 0.009
        fps = []
        ztop = stack(a, items, z0=r * 1.2, fps=fps)
        cord(a, "TwineA", hug_loop(fps, 0.0, "x", r, r * 0.5), r, STRING, closed=True, sides=5, up=(1, 0, 0))
        cord(a, "TwineB", hug_loop(fps, 0.0, "y", r, r * 0.5), r, STRING, closed=True, sides=5, up=(0, 1, 0))
        # knot and bow at the crossing on top, tag tied to it
        kz = ztop + r * 0.5
        a.lathe("Knot", [(0, kz - 0.012), (0.018, kz - 0.006), (0.02, kz + 0.006), (0.01, kz + 0.016), (0, kz + 0.018)],
                STRING, seg=8)
        for s in (-1, 1):   # bow loops: flat ellipses lying on the top envelope, meeting at the knot
            c = Vector((s * 0.05, 0.004 * s, kz + 0.004))
            loop = [tuple(c + Vector((s * 0.05 * math.cos(t), 0.026 * math.sin(t), 0.004 * math.sin(t))))
                    for t in (math.tau * k / 9 for k in range(9))]
            cord(a, "Bow", loop, r * 0.75, STRING, closed=True, sides=5, up=(0, 0, 1))
        cord(a, "Tail", [(0.0, 0.0, kz), (0.05, -0.06, kz), (0.12, -0.1, kz - 0.002)], r * 0.8, STRING, sides=5)
        with xf(a, T(0.25, -0.12, kz - 0.006, rz=-20)):
            prism(a, "Tag", clipped_tag(0.28, 0.14, 0.035), 0, 0.006, "manila", bev=0.0015)
            ring_flat(a, "Eyelet", -0.1, 0.0, 0.012, 0.022, 0.0045, 0.008, "c_cream", seg=10)
            lines(a, "TagTxt", -0.06, 0.03, (0.16, 0.12, 0.14), 0.035, 0.006, INK, w=0.012)
        a.grip((0, 0, ztop / 2))


# ------------------------------------------------------------------ parcels
def parcel_body(a, W, D, H, tape=TAPE, label=True, seam=True):
    hx, hy = W / 2, D / 2
    a.rbox("Box", (-hx, -hy, 0), (hx, hy, H), "cardboard", bev=0.025, seg=1)
    if seam:
        bx(a, "Seam", -hx + 0.04, hx - 0.04, -0.008, 0.008, H - 0.005, H + 0.004, "cardboard_dk")
    tw = min(0.17, W * 0.22) / 2
    bx(a, "Tape", -hx + 0.01, hx - 0.01, -tw, tw, H - 0.004, H + 0.006, tape, bev=0.002)
    for s in (-1, 1):   # tape runs down over both ends
        x0, x1 = sorted((s * (hx - 0.004), s * (hx + 0.006)))
        bx(a, "TapeEnd", x0, x1, -tw, tw, H - min(0.4, H * 0.45), H - 0.01, tape)
    for s in (-1, 1):   # flap fold lines on the long sides, just under the top edge
        y0, y1 = sorted((s * (hy - 0.004), s * (hy + 0.003)))
        zf = H - 0.035
        bx(a, "FlapLine", -hx + 0.05, hx - 0.05, y0, y1, zf - 0.006, zf + 0.006, "cardboard_dk")


def parcel(lib, name, W, D, H, note):
    with lib.asset(name, CAT, "Box", notes=f"Mail parcel {note}: taped along the top seam and down the ends, "
                                           "shipping label with barcode on top.") as a:
        parcel_body(a, W, D, H)
        tw = min(0.17, W * 0.22) / 2
        lw = min(0.36, D / 2 - tw - 0.05)
        with xf(a, T(-W * 0.12, tw + 0.02 + lw / 2, H - 0.001, rz=90)):   # beside the tape, long side along X
            ship_label(a, "Label", lw, lw * 1.5, bars=10)
        if W > 1.6:   # large box: extra tape across both ends of the top
            for s in (-1, 1):
                bx(a, "TapeX", s * (W / 2 - 0.2) - 0.08, s * (W / 2 - 0.2) + 0.08, -D / 2 + 0.01, D / 2 - 0.01,
                   H - 0.004, H + 0.005, TAPE, bev=0.002)
        a.grip((0, 0, H / 2))


def face_y(cx, cz, hy):
    """Matrix putting local XY (y up) onto the -Y face at y = -hy, local +z pointing out (-Y)."""
    return T(cx, -hy, cz, rx=90)


def fragile_box(lib, name="PostBoxFragile"):
    with lib.asset(name, CAT, "Box", notes="Parcel with red fragile tape, a red fragile label (white glass icon) "
                                           "and 'this side up' arrows on the front.") as a:
        W, D, H = 1.3, 1.0, 0.85
        parcel_body(a, W, D, H, tape="post_red")
        with xf(a, T(0.25, 0.255, H - 0.001, rz=90)):
            ship_label(a, "Label", 0.3, 0.45, bars=10)
        # red label with a white wine-glass icon on the front face
        with xf(a, face_y(-0.25, 0.42, D / 2)):
            bx(a, "Fragile", -0.2, 0.2, -0.2, 0.2, -0.002, 0.004, "post_red", bev=0.002)
            glass = [(-0.06, -0.15), (0.06, -0.15), (0.06, -0.13), (0.012, -0.12), (0.012, -0.01), (0.05, 0.02),
                     (0.065, 0.13), (-0.065, 0.13), (-0.05, 0.02), (-0.012, -0.01), (-0.012, -0.12), (-0.06, -0.13)]
            prism(a, "Glass", glass, 0.002, 0.0065, "paper_w")
        # 'this side up' arrows on the front, right of the label
        for i, x in enumerate((0.22, 0.38)):
            with xf(a, face_y(x, 0.46, D / 2)):
                arrow = [(-0.025, -0.13), (0.025, -0.13), (0.025, 0.04), (0.07, 0.04), (0.0, 0.14), (-0.07, 0.04),
                         (-0.025, 0.04)]
                prism(a, "Arrow", arrow, -0.002, 0.0035, "black")
        bx(a, "ArrowBar", 0.13, 0.47, -D / 2 - 0.0035, -D / 2 + 0.002, 0.28, 0.3, "black")
        a.grip((0, 0, H / 2))


def crushed_box(lib, name="PostBoxCrushed"):
    with lib.asset(name, CAT, "Box", notes="Damaged parcel: front-right top corner crushed in, crease lines, "
                                           "torn tape end.") as a:
        W, D, H = 1.3, 1.0, 0.8
        hx, hy = W / 2, D / 2
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=2.0)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
        for v in bm.verts:
            p = Vector((v.co.x * hx, v.co.y * hy, (v.co.z + 1) * H / 2))
            # distance in from the right face (u), the front face (v) and down from the top (w)
            u, vv, w = hx - p.x, p.y + hy, H - p.z
            f = max(0.0, 1 - (u + vv) / 0.7) * max(0.0, 1 - w / 0.6)
            if f > 0:
                # corner pressed down and in; the board buckles in a few sharp creases
                p.z -= 0.3 * f
                p.x -= 0.1 * f
                p.y += 0.08 * f
                crease = math.sin(17 * u + 11 * vv + 9 * w)
                p.x += 0.02 * f * crease
                p.y -= 0.02 * f * crease
            v.co = p
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.9]
        bmesh.ops.bevel(bm, geom=sharp, offset=0.018, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
        a._finish("Box", bm, "cardboard", sharp=22)
        # tape along the seam stops short of the crushed corner, torn end lifted
        tw = 0.085
        bx(a, "Seam", -hx + 0.04, hx - 0.5, -0.008, 0.008, H - 0.005, H + 0.004, "cardboard_dk")
        bx(a, "Tape", -hx + 0.01, hx - 0.52, -tw, tw, H - 0.004, H + 0.006, TAPE, bev=0.002)
        with xf(a, T(hx - 0.52, 0, H + 0.002, ry=-18)):
            bx(a, "TapeTorn", -0.01, 0.12, -tw, tw * 0.6, -0.003, 0.003, TAPE, bev=0.001)
        bx(a, "TapeEnd", -hx - 0.006, -hx + 0.004, -tw, tw, H - 0.36, H - 0.01, TAPE)
        with xf(a, T(-0.3, 0.255, H - 0.001, rz=90)):
            ship_label(a, "Label", 0.3, 0.45, bars=10)
        a.grip((0, 0, H / 2))


def tube_mailer(lib, name="PostTubeMailer"):
    with lib.asset(name, CAT, "Box", notes="Cardboard mailing tube (posters, plans) lying on its side, white "
                                           "plastic end caps, wrap-around label.") as a:
        L, r = 2.2, 0.14
        with xf(a, T(-L / 2, 0, r, ry=90)):
            a.lathe("Tube", [(0, 0.06), (r, 0.06), (r, L - 0.06), (0, L - 0.06)], "kraft", seg=12)
            for z0, z1, s in ((0.0, 0.1, 1), (L - 0.1, L, -1)):
                zo, zi = (z0, z1) if s > 0 else (z1, z0)
                a.lathe("Cap", [(0, zo), (r * 0.8, zo), (r + 0.012, zo + s * 0.012), (r + 0.012, zi),
                                (r - 0.01, zi), (0, zi)], "post_white", seg=12)
            a.lathe("Spiral1", [(r - 0.002, 0.5), (r + 0.002, 0.5), (r + 0.002, 0.515), (r - 0.002, 0.515)],
                    "cardboard_dk", seg=12, closed=True)
            a.lathe("Label", [(r - 0.002, 0.8), (r + 0.004, 0.8), (r + 0.004, 1.3), (r - 0.002, 1.3)],
                    "paper_w", seg=12, closed=True)
        # address lines on the top of the label (tube lies along X, top at z = 2r)
        lines(a, "Addr", -0.24, 0.02, (0.34, 0.28, 0.36), 0.02, 2 * r + 0.0035, INK, w=0.008)
        a.grip((0, 0, r))


def odd_package(lib, name="PostPackageOdd"):
    with lib.asset(name, CAT, "Hull", notes="Oddly shaped package wrapped in brown paper, tied with twine both "
                                            "ways, knot and bow on top.") as a:
        sec = [(-0.7, 0.0), (0.75, 0.0), (0.78, 0.34), (0.22, 0.72), (-0.36, 0.62), (-0.72, 0.3)]   # (x, z)
        hd = 0.42
        pts = [(x, y * hd, z) for x, z in sec for y in (-1, 1)]
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.dissolve_limit(bm, angle_limit=R(1), verts=bm.verts[:], edges=bm.edges[:])
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.3]
        bmesh.ops.bevel(bm, geom=sharp, offset=0.035, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
        a._finish("Wrap", bm, "kraft")
        # paper folds on the end faces (triangles pressed flat)
        for s in (-1, 1):   # local XY on the end face (y up, +z out): rz=180 flips the back one round
            with xf(a, T(0.02, s * hd, 0, rx=90, rz=0 if s < 0 else 180)):
                prism(a, "Fold", [(-0.62, 0.04), (0.66, 0.04), (0.12, 0.42)], -0.004, 0.009, "kraft", bev=0.003)
                prism(a, "FoldTop", [(-0.3, 0.56), (0.12, 0.47), (0.2, 0.62)], -0.004, 0.007, "kraft", bev=0.002)
        r = 0.012
        # twine around the long way (XZ outline at y = 0, slightly proud)
        from gen_cabinets import offset_poly
        out = offset_poly(sec, r * 0.6)
        loop = []
        n = len(out)
        for i in range(n):
            p0, p1 = Vector(out[i]), Vector(out[(i + 1) % n])
            for k in range(2):
                q = p0.lerp(p1, k / 2)
                loop.append((q.x, 0.0, q.y))
        cord(a, "TwineA", loop, r, STRING, closed=True, sides=5, up=(0, 1, 0))
        # twine the short way at x = 0.05: top of the outline there
        xs = 0.05
        ztop = 0.0
        for i in range(len(sec)):
            (x0, z0), (x1, z1) = sec[i], sec[(i + 1) % len(sec)]
            if min(x0, x1) <= xs <= max(x0, x1) and x0 != x1:
                ztop = max(ztop, z0 + (z1 - z0) * (xs - x0) / (x1 - x0))
        ztop += r * 0.6
        hdx = hd + r * 0.6
        cord(a, "TwineB", band_loop(hdx, -r * 0.6, ztop, xs, rr=0.03), r, STRING, closed=True, sides=5, up=(1, 0, 0))
        # knot and bow where the two cross on top
        kx = xs
        kz = ztop
        a.lathe("Knot", [(0, kz - 0.015), (0.025, kz - 0.005), (0.026, kz + 0.01), (0.012, kz + 0.022),
                         (0, kz + 0.024)], STRING, seg=8, loc=(kx, 0, 0))
        for s in (-1, 1):   # bow loops lying across the top, meeting at the knot
            c = Vector((kx + 0.004 * s, s * 0.065, kz + 0.008))
            loop = [tuple(c + Vector((0.032 * math.sin(t), s * 0.065 * math.cos(t), 0.006 * math.sin(t))))
                    for t in (math.tau * k / 7 for k in range(7))]
            cord(a, "Bow", loop, r * 0.75, STRING, closed=True, sides=5, up=(0, 0, 1))
        for s in (-1, 1):
            x2 = kx + 0.16
            cord(a, "Tail", [(kx, 0, kz), (kx + 0.08, s * 0.04, kz + 0.008),
                             (x2, s * 0.07, kz + 0.02)], r * 0.8, STRING, sides=5)
        a.grip((0, 0, 0.36))


# ------------------------------------------------------------------ forms, stamps, labels, bands
def certified_slip(lib, name="PostCertifiedSlip"):
    with lib.asset(name, CAT, "Box", notes="Certified mail slip: white form with a green band, barcode and "
                                           "tracking lines.") as a:
        W, D = 0.43, 0.27
        bx(a, "Slip", -W / 2, W / 2, -D / 2, D / 2, 0, 0.004, "paper_w", bev=0.0015)
        z = 0.004
        bx(a, "Band", -W / 2 + 0.003, W / 2 - 0.003, D / 2 - 0.06, D / 2 - 0.01, z - 0.001, z + 0.0015, "c_green")
        barcode(a, "Bar", -W / 2 + 0.03, D / 2 - 0.15, W * 0.6, 0.07, z)
        lines(a, "Txt", -W / 2 + 0.03, -0.02, (0.3, 0.22, 0.34, 0.18), 0.03, z, INK, w=0.008)
        a.grip((0, 0, 0.002))


def return_receipt(lib, name="PostReturnReceipt"):
    with lib.asset(name, CAT, "Box", notes="Return receipt card: green card, white address box, signature "
                                           "lines and a barcode.") as a:
        W, D = 0.55, 0.36
        bx(a, "Card", -W / 2, W / 2, -D / 2, D / 2, 0, 0.005, "c_green", bev=0.0015)
        z = 0.005
        bx(a, "Box", -W / 2 + 0.03, 0.05, -D / 2 + 0.03, 0.06, z - 0.001, z + 0.0015, "paper_w")
        lines(a, "Addr", -W / 2 + 0.05, 0.02, (0.2, 0.16, 0.22), 0.035, z + 0.0012, INK, w=0.008)
        lines(a, "Sig", 0.08, 0.05, (0.17, 0.17, 0.17), 0.05, z, "paper_w", w=0.006)
        barcode(a, "Bar", 0.08, -D / 2 + 0.03, 0.17, 0.06, z, n=12)
        lines(a, "Head", -W / 2 + 0.03, D / 2 - 0.04, (0.3, 0.22), 0.03, z, INK, w=0.01)
        a.grip((0, 0, 0.0025))


def single_stamp(lib, name="PostStamp"):
    with lib.asset(name, CAT, "Box", notes="Single postage stamp (real size, 2.2 x 2.6 cm), perforated edge.") as a:
        w, d, n = 0.08, 0.093, 6
        pts = []
        for (x0, y0), (x1, y1) in (((-w / 2, -d / 2), (w / 2, -d / 2)), ((w / 2, -d / 2), (w / 2, d / 2)),
                                   ((w / 2, d / 2), (-w / 2, d / 2)), ((-w / 2, d / 2), (-w / 2, -d / 2))):
            nx, ny = (y1 - y0), -(x1 - x0)
            ln = math.hypot(nx, ny)
            nx, ny = nx / ln, ny / ln
            for k in range(n):
                t0 = k / n
                tm = (k + 0.5) / n
                pts.append((x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0))
                pts.append((x0 + (x1 - x0) * tm - nx * 0.003, y0 + (y1 - y0) * tm - ny * 0.003))
        prism(a, "Paper", pts, 0, 0.003, "c_cream")
        stamp_tile(a, "Face", -w / 2 + 0.006, w / 2 - 0.006, -d / 2 + 0.006, d / 2 - 0.006, 0.003, "c_blue")
        disc(a, "Sun", 0.006, 0.02, 0.012, 0.004, 0.0062, "c_yellow", seg=8)


def stamp_sheet(lib, name="PostStampSheet"):
    with lib.asset(name, CAT, "Box", notes="Sheet of 20 stamps (4 x 5) with selvage border.") as a:
        W, D = 0.44, 0.52
        bx(a, "Sheet", -W / 2, W / 2, -D / 2, D / 2, 0, 0.003, "c_cream", bev=0.001)
        z = 0.003
        sw_, sd = 0.088, 0.093
        pics = ("c_blue", "post_red", "c_green", "c_blue")
        for i in range(4):
            for j in range(5):
                x = -2 * sw_ + i * sw_ + sw_ / 2
                y = -2.5 * sd + j * sd + sd / 2 - 0.01
                m = 0.012
                bx(a, "Pic", x - sw_ / 2 + m, x + sw_ / 2 - m, y - sd / 2 + m, y + sd / 2 - m, z - 0.001, z + 0.0015,
                   pics[(i + j) % 4])
        for i in range(1, 4):   # perforation rows (dotted lines)
            x = -2 * sw_ + i * sw_
            bx(a, "Perf", x - 0.0015, x + 0.0015, -2.5 * sd - 0.01, 2.5 * sd - 0.01, z - 0.001, z + 0.0008,
               "plastic_g")
        for j in range(1, 5):
            y = -2.5 * sd + j * sd - 0.01
            bx(a, "Perf", -2 * sw_, 2 * sw_, y - 0.0015, y + 0.0015, z - 0.001, z + 0.0008, "plastic_g")
        lines(a, "Selvage", -W / 2 + 0.02, D / 2 - 0.012, (0.2,), 0, z, INK, w=0.006)


def stamp_roll(lib, name="PostStampRoll"):
    with lib.asset(name, CAT, "Box", notes="Coil of stamps (roll of 100) lying flat, the end pulled out with "
                                           "three stamps showing.") as a:
        h = 0.09
        a.lathe("Core", [(0.045, 0.002), (0.055, 0.002), (0.055, h - 0.002), (0.045, h - 0.002)], "cardboard",
                seg=12, closed=True)
        a.lathe("Coil", [(0.054, 0.0), (0.12, 0.0), (0.12, h), (0.054, h)], "c_cream", seg=16, closed=True)
        a.lathe("Faces", [(0.1195, 0.012), (0.1225, 0.012), (0.1225, h - 0.012), (0.1195, h - 0.012)], "c_blue",
                seg=16, closed=True)
        for k in range(10):   # perforations between the stamps round the coil
            t = math.tau * k / 10
            with xf(a, T(0.1215 * math.cos(t), 0.1215 * math.sin(t), 0, rz=math.degrees(t))):
                bx(a, "Perf", -0.004, 0.003, -0.0035, 0.0035, 0.01, h - 0.01, "c_cream")
        # tail: a strip leaving the coil tangentially and lying on the floor, upright on its edge -> flat
        with xf(a, T(0.0, -0.12, 0, rz=0)):
            bx(a, "Tail", 0.0, 0.3, -0.004, 0.0, 0.0, h, "c_cream")
            for k in range(3):
                x = 0.02 + k * 0.093
                bx(a, "TailPic", x, x + 0.07, -0.0055, -0.002, 0.012, h - 0.012, ("post_red", "c_blue", "c_green")[k])


def stamp_booklet(lib, name="PostStampBooklet"):
    with lib.asset(name, CAT, "Box", notes="Folded stamp booklet (book of 20), cover up: blue cover, white panel "
                                           "with a stamp image.") as a:
        W, D, Tk = 0.24, 0.13, 0.012
        bx(a, "Cover", -W / 2, W / 2, -D / 2, D / 2, 0, Tk, "post_blue", bev=0.003)
        a.tube("Spine", (-W / 2 + 0.004, -D / 2 + 0.001, Tk / 2), (-W / 2 + 0.004, D / 2 - 0.001, Tk / 2), Tk / 2,
               Tk / 2, "post_blue", seg=8)
        bx(a, "Pages", W / 2 - 0.01, W / 2 + 0.002, -D / 2 + 0.006, D / 2 - 0.006, 0.002, Tk - 0.002, "c_cream")
        z = Tk
        bx(a, "Panel", -0.04, W / 2 - 0.015, -D / 2 + 0.015, D / 2 - 0.015, z - 0.001, z + 0.0015, "paper_w")
        stamp_tile(a, "Stamp", 0.02, 0.075, -0.03, 0.035, z + 0.001, "post_red", accent="c_blue")
        lines(a, "Txt", -W / 2 + 0.02, 0.03, (0.05, 0.04, 0.05), 0.025, z, "paper_w", w=0.007)


def meter_strip(lib, name="PostMeterStrip"):
    with lib.asset(name, CAT, "Box", notes="Postage meter strip: white strip with red indicia frame, amount and "
                                           "date lines.") as a:
        W, D = 0.55, 0.14
        bx(a, "Strip", -W / 2, W / 2, -D / 2, D / 2, 0, 0.003, "paper_w", bev=0.001)
        z = 0.003
        x0, x1, y0, y1 = 0.05, 0.25, -0.05, 0.05
        for xa, xb, ya, yb in ((x0, x1, y1 - 0.007, y1), (x0, x1, y0, y0 + 0.007), (x0, x0 + 0.007, y0, y1),
                               (x1 - 0.007, x1, y0, y1)):
            bx(a, "Frame", xa, xb, ya, yb, z - 0.001, z + 0.0015, "post_red")
        ring_flat(a, "Seal", 0.11, 0.0, 0.022, 0.028, z - 0.001, z + 0.0015, "post_red", seg=12)
        lines(a, "Amt", 0.15, 0.02, (0.08, 0.06, 0.07), 0.022, z, "post_red", w=0.008)
        lines(a, "Date", -0.2, 0.025, (0.14, 0.1, 0.12), 0.025, z, "post_red", w=0.007)
        for k in (-1, 0, 1):
            y = k * 0.02
            bx(a, "Wave", -W / 2 + 0.01, -0.22, y - 0.002, y + 0.002, z - 0.001, z + 0.0015, "post_red")


def shipping_label(lib, name="PostShippingLabel"):
    with lib.asset(name, CAT, "Box", notes="4 x 6 shipping label on its own (peeled), printed side up.") as a:
        ship_label(a, "Label", 0.36, 0.54)


def rubber_band(lib, name="PostRubberBand"):
    with lib.asset(name, CAT, "Box", notes="Single rubber band dropped on a surface (a loose loop).") as a:
        pts = []
        n = 20
        for k in range(n):
            t = math.tau * k / n
            r = 0.14 * (1 + 0.12 * math.sin(2 * t + 0.6) + 0.06 * math.sin(3 * t))
            pts.append((r * math.cos(t) * 1.15, r * math.sin(t) * 0.85, 0.0025))
        cord(a, "Band", pts, (0.0025, 0.009), "rubber_band", closed=True, sides=4, up=(0, 0, 1))


def rubber_band_ball(lib, name="PostRubberBandBall"):
    with lib.asset(name, CAT, "Box", notes="Ball of rubber bands, ~10 cm, mixed colours.") as a:
        Rr = 0.17
        prof = [(0, 0)] + [(Rr * math.sin(R(t)), Rr - Rr * math.cos(R(t))) for t in (26, 51, 77, 103, 129, 154)] + [
            (0, 2 * Rr)]
        a.lathe("Core", prof, "rubber_band", seg=12)
        axes = [(0.3, 0.2, 1.0), (1.0, 0.25, 0.2), (0.15, 1.0, -0.3), (0.7, -0.6, 0.5)]
        sws = ("c_red", "c_yellow", "c_blue", "c_green")
        for i, ax in enumerate(axes):
            u = Vector(ax).normalized()
            e1 = u.cross(Vector((0, 0, 1)) if abs(u.z) < 0.9 else Vector((1, 0, 0))).normalized()
            e2 = u.cross(e1)
            pts = [tuple(Vector((0, 0, Rr)) + (Rr * 0.995) * (math.cos(math.tau * k / 14) * e1
                                                               + math.sin(math.tau * k / 14) * e2)) for k in range(14)]
            cord(a, f"Ring{i}", pts, (0.014, 0.009), sws[i], closed=True, sides=4, up=tuple(u))


# ------------------------------------------------------------------ trays, sleeve, tubs
def tray(a, hx0, hy0, hx1, hy1, H, sw="plastic_g"):
    bucket(a, "Tray", sw, hx0, hy0, hx1, hy1, 0.05, 0.06, H, 0.03, 0.03, ease=0.03, bead=0.02, k=3)
    # hand holds: dark slots on both end walls
    for s in (-1, 1):
        zc = H - 0.12
        xw = hx0 + (hx1 - hx0) * zc / H
        x0, x1 = sorted((s * (xw - 0.012), s * (xw + 0.006)))
        bx(a, "Hold", x0, x1, -0.14, 0.14, zc - 0.035, zc + 0.035, "panel_dk", bev=0.012)
    # label holder on the front wall
    zc = H * 0.5
    yw = hy0 + (hy1 - hy0) * zc / H
    bx(a, "LabelCard", -0.2, 0.2, -yw - 0.006, -yw + 0.01, zc - 0.07, zc + 0.07, "paper_w", bev=0.004)


def tray_letter(lib, name, full):
    hx0, hy0, hx1, hy1, H = 1.02, 0.44, 1.08, 0.48, 0.45
    with lib.asset(name, CAT, "Box", notes="Plastic letter tray (2 ft), hand holds at both ends, label card on "
                                           "the front." + (" Full of letters standing on edge." if full else
                                                           " Empty.")) as a:
        tray(a, hx0, hy0, hx1, hy1, H)
        if full:
            mix = ("paper_w", "paper_w", "c_cream", "kraft", "paper_w", "manila", "paper_w", "c_cream")
            n = 30
            for i in range(n):
                x = -0.96 + i * (1.88 / (n - 1))
                lean = (6, -3, 2, 8, -5, 1, 4, -2, 7, 0)[i % 10]
                w = 0.375 if i % 7 else 0.42
                L = 0.86 if i % 5 else 0.78
                bx(a, "Letter", x - 0.006, x + 0.006, -L / 2, L / 2, 0.03, 0.03 + w, mix[i % len(mix)],
                   bev=0.0, rot=(0, R(lean), 0))
        a.grip((0, 0, H / 2))


def tray_flat(lib, name, full):
    hx0, hy0, hx1, hy1, H = 0.74, 0.53, 0.8, 0.58, 0.52
    with lib.asset(name, CAT, "Box", notes="Plastic flat tray (large envelopes / magazines), hand holds at both "
                                           "ends." + (" Full of flats standing on edge." if full else
                                                      " Empty.")) as a:
        tray(a, hx0, hy0, hx1, hy1, H)
        if full:
            mix = ("manila", "paper_w", "c_blue", "mailer_y", "manila", "kraft", "c_red", "paper_w", "manila")
            n = 16
            for i in range(n):
                x = -0.66 + i * (1.32 / (n - 1))
                lean = (5, -4, 2, 7, -2, 3, -6, 1)[i % 8]
                th = (0.016, 0.03, 0.022, 0.04)[i % 4]
                h = (0.78, 0.82, 0.74, 0.8, 0.7)[i % 5]
                bx(a, "Flat", x - th / 2, x + th / 2, -0.49, 0.49, 0.03, 0.03 + h, mix[i % len(mix)], bev=0.004,
                   rot=(0, R(lean), 0))
        a.grip((0, 0, H / 2))


def tray_sleeve(lib, name="PostTraySleeve"):
    with lib.asset(name, CAT, "Box", notes="Cardboard sleeve / lid for the letter tray (PostTrayLetter): slides "
                                           "over the tray from an end, folded-under flanges, label card on top. "
                                           "Shown on its own; over a tray place it at the tray's pivot.") as a:
        L, hy, H, t = 2.12, 0.52, 0.5, 0.02
        bx(a, "Top", -L / 2, L / 2, -hy, hy, H - t, H, "cardboard", bev=0.008)
        for s in (-1, 1):
            bx(a, "Side", -L / 2, L / 2, min(s * hy, s * (hy - t)), max(s * hy, s * (hy - t)), 0.0, H - 0.002,
               "cardboard", bev=0.008)
            bx(a, "Flange", -L / 2, L / 2, min(s * (hy - 0.14), s * (hy - 0.005)), max(s * (hy - 0.14), s * (hy - 0.005)),
               0.0, t, "cardboard", bev=0.006)
            bx(a, "Fold", -L / 2 + 0.03, L / 2 - 0.03, min(s * (hy - 0.006), s * (hy + 0.003)),
               max(s * (hy - 0.006), s * (hy + 0.003)), H - 0.06, H - 0.05, "cardboard_dk")
        bx(a, "Card", -0.25, 0.25, -0.14, 0.14, H - 0.001, H + 0.004, "paper_w", bev=0.0015)
        lines(a, "Txt", -0.2, 0.07, (0.34, 0.24, 0.3), 0.06, H + 0.004, INK, w=0.022)
        barcode(a, "Bar", 0.0, -0.12, 0.2, 0.06, H + 0.004, n=12)
        a.grip((0, 0, H / 2))


def tub(a, H=1.0, hx0=0.82, hy0=0.55, hx1=0.9, hy1=0.62):
    bucket(a, "Tub", "post_blue", hx0, hy0, hx1, hy1, 0.08, 0.1, H, 0.04, 0.05, ease=0.05, bead=0.03, k=3)
    for s in (-1, 1):
        zc = H - 0.16
        xw = hx0 + (hx1 - hx0) * zc / H
        bx(a, "Hold", min(s * (xw - 0.015), s * (xw + 0.006)), max(s * (xw - 0.015), s * (xw + 0.006)), -0.18, 0.18,
           zc - 0.045, zc + 0.045, "post_blue_dk", bev=0.015)
    zc = H * 0.45
    yw = hy0 + (hy1 - hy0) * zc / H
    bx(a, "LabelCard", -0.55, -0.15, -yw - 0.006, -yw + 0.012, zc - 0.1, zc + 0.1, "paper_w", bev=0.004)


def tub_sealed(lib, name="PostTubSealed"):
    H = 1.0
    with lib.asset(name, CAT, "Box", notes="Plastic mail tub with its lid on, sealed with a red plastic strap and "
                                           "seal tag. Lid = PostTubSealed_Lid (kept part; lifts straight up once "
                                           "the strap is cut).") as a:
        tub(a, H)
        lid = bucket(a, "Lid", "post_white", 0.95, 0.67, 0.95, 0.67, 0.11, 0.11, 0.13, 0.03, 0.04, ease=0.04,
                     M=flipped(H + 0.08), k=3, keep=True)
        ribs = [bx(a, "LidRib", -0.75, 0.75, y - 0.03, y + 0.03, H + 0.075, H + 0.1, "post_white", bev=0.012,
                   keep=True) for y in (-0.35, 0.35)]
        join_parts(a, [lid] + ribs)
        # strap over the lid and down both long sides
        sw = 0.025
        top = H + 0.1 + 0.003
        bx(a, "Strap", -sw, sw, -0.68, 0.68, H + 0.077, H + 0.083, "post_red")
        for s in (-1, 1):
            bx(a, "StrapSkirt", -sw, sw, min(s * 0.668, s * 0.676), max(s * 0.668, s * 0.676), H - 0.05, H + 0.083,
               "post_red")
            bx(a, "StrapTuck", -sw, sw, min(s * 0.615, s * 0.676), max(s * 0.615, s * 0.676), H - 0.056, H - 0.048,
               "post_red")
            zm = (0.12 + H - 0.05) / 2
            yw = 0.55 + 0.07 * zm / H
            y0, y1 = sorted((s * 0.648, s * 0.656))   # over the rim bead (H - 0.13 .. H - 0.03)
            bx(a, "StrapBead", -sw, sw, y0, y1, H - 0.14, H - 0.04, "post_red")
            bx(a, "StrapWall", -sw, sw, s * yw - 0.004, s * yw + 0.004, 0.12, H - 0.05, "post_red",
               rot=(-s * math.atan(0.07 / H), 0, 0))
        # seal: clamp block on the front strap with a dangling tag
        bx(a, "Seal", -0.045, 0.045, -0.705, -0.66, H - 0.03, H + 0.04, "post_red", bev=0.008)
        with xf(a, T(0.0, -0.69, H - 0.03, rx=-6)):
            bx(a, "SealTag", -0.045, 0.045, -0.006, 0.0, -0.17, 0.0, "post_red", bev=0.002)
        a.grip((0, 0, H / 2))


def tub_full(lib, name="PostTubFull"):
    H = 1.0
    with lib.asset(name, CAT, "Box", notes="Plastic mail tub, open and full: flats, a bundle of letters and a "
                                           "small parcel standing up past the rim.") as a:
        tub(a, H)
        mix = ("manila", "paper_w", "c_blue", "kraft", "mailer_y", "manila", "c_red", "paper_w")
        for i in range(8):   # flats on edge across the back half
            x = -0.72 + i * 0.065
            lean = (4, -3, 6, -2, 3, -5, 2, 0)[i]
            th = (0.02, 0.035, 0.025, 0.03)[i % 4]
            h = (1.05, 1.1, 0.98, 1.08)[i % 4]
            bx(a, "Flat", x - th / 2, x + th / 2, -0.52, 0.52, 0.05, 0.05 + h, mix[i], bev=0.004, rot=(0, R(lean), 0))
        # letters on edge in the middle
        for i in range(14):
            x = -0.15 + i * 0.03
            lean = (3, -2, 5, 0, -4, 2, 6)[i % 7]
            bx(a, "Letter", x - 0.006, x + 0.006, -0.43, 0.43, 0.05, 0.05 + (0.92 if i % 3 else 0.97),
               ("paper_w", "c_cream", "paper_w", "kraft")[i % 4], bev=0.0, rot=(0, R(lean), 0))
        # small parcel standing at the right end, top above the rim
        with xf(a, T(0.52, 0.0, 0.05, rz=4)):
            bx(a, "Parcel", -0.24, 0.24, -0.4, 0.4, 0.0, 1.08, "cardboard", bev=0.025)
            bx(a, "ParcelTape", -0.25, 0.25, -0.07, 0.07, 1.075, 1.086, TAPE)
            bx(a, "ParcelLabel", -0.16, 0.16, 0.1, 0.34, 1.078, 1.088, "paper_w", bev=0.002)
        a.grip((0, 0, H / 2))


# ------------------------------------------------------------------ sacks
def sack_ring(z, hx, hy, n, a5=0.0, a11=0.0, cx=0.0, cy=0.0, sq=2.4, ph=0.0, sag=0.0):
    """Ring of n points (CCW) round a superellipse with fold waves (5 and 11 per turn); sag drops the ring
    between its corners (hanging mouth)."""
    pts = []
    for i in range(n):
        t = math.tau * (i + 0.5) / n
        c, s = math.cos(t), math.sin(t)
        ex = math.copysign(abs(c) ** (2 / sq), c)
        ey = math.copysign(abs(s) ** (2 / sq), s)
        f = 1 + a5 * math.sin(5 * t + ph) + a11 * math.sin(11 * t + 1.7 * ph)
        pts.append(Vector((cx + hx * ex * f, cy + hy * ey * f, z - sag * math.cos(2 * t) ** 2)))
    return pts


def sack_full(lib, name="PostSackFull"):
    with lib.asset(name, CAT, "Hull", notes="Canvas mail sack, full, neck gathered and tied with a drawstring, "
                                            "darker stencil band, side seam and a manila address tag on the cord. "
                                            "Grip at the neck.") as a:
        n = 24
        S = [  # z, hx, hy, a5, a11, cx
            (0.0, 0.62, 0.46, 0.0, 0.0, 0.0),
            (0.06, 0.84, 0.64, 0.015, 0.0, 0.0),
            (0.22, 0.93, 0.71, 0.025, 0.006, 0.0),
            (0.7, 0.98, 0.76, 0.03, 0.008, 0.01),
            (1.3, 0.97, 0.75, 0.035, 0.008, 0.02),
            (1.9, 0.9, 0.69, 0.045, 0.01, 0.03),
            (2.35, 0.7, 0.55, 0.06, 0.03, 0.04),
            (2.7, 0.38, 0.32, 0.08, 0.08, 0.05),
            (2.9, 0.2, 0.18, 0.08, 0.12, 0.05),
            (3.0, 0.17, 0.16, 0.08, 0.12, 0.05),
            (3.12, 0.25, 0.22, 0.1, 0.18, 0.05),
            (3.28, 0.3, 0.27, 0.12, 0.2, 0.06),
            (3.34, 0.22, 0.2, 0.12, 0.2, 0.06),
        ]
        rings = [sack_ring(z, hx, hy, n, a5, a11, cx=cx) for z, hx, hy, a5, a11, cx in S]
        loft_rings(a, "Sack", rings, "canvas", cap0=True, cap1=True)
        # stencil band (darker) wrapped round the belly
        band = [[Vector((cx + (c.x - cx) * 1.012, c.y * 1.012, c.z)) for c in sack_ring(z, hx, hy, n, a5, a11, cx=cx)]
                for z, hx, hy, a5, a11, cx
                in ((1.12, 0.975, 0.753, 0.033, 0.008, 0.016), (1.3, 0.97, 0.75, 0.035, 0.008, 0.02),
                    (1.48, 0.955, 0.735, 0.038, 0.009, 0.023))]
        loft_rings(a, "Band", band, "canvas_dk", recalc=False, double_sided=True)
        # side seam up the +X side, slightly proud
        seam = []
        for z, hx, hy, a5, a11, cx in S[1:8]:
            p = sack_ring(z, hx, hy, 96, a5, a11, cx=cx)[0]
            q = Vector((p.x - cx, p.y, 0)).normalized()
            seam.append(p + q * 0.008)
        cord(a, "Seam", seam, (0.02, 0.012), "canvas_dk", sides=4)
        # drawstring round the neck at z 3.0, knot at the front with two hanging ends and a tag
        neck = [p + Vector((p.x - 0.05, p.y, 0)).normalized() * 0.02 for p in sack_ring(3.0, 0.2, 0.19, 16, cx=0.05)]
        cord(a, "Cord", neck, 0.028, "canvas_dk", closed=True, sides=6, up=(0, 0, 1))
        kx, ky, kz = 0.05, -0.21, 3.0
        a.lathe("Knot", [(0, -0.05), (0.05, -0.03), (0.055, 0.02), (0.03, 0.05), (0, 0.055)], "canvas_dk", seg=8,
                loc=(kx, ky - 0.02, kz))

        def surf(z, th, off):
            """Point on the sack surface at height z, angle th (front = -90 deg), pushed out by off."""
            zs = [s[0] for s in S]
            for i in range(len(S) - 1):
                if zs[i] <= z <= zs[i + 1]:
                    t = (z - zs[i]) / (zs[i + 1] - zs[i])
                    p = [S[i][j] + (S[i + 1][j] - S[i][j]) * t for j in range(6)]
                    break
            hx, hy, cx = p[1], p[2], p[5]
            c, s = math.cos(R(th)), math.sin(R(th))
            sq = 2.4
            ex = math.copysign(abs(c) ** (2 / sq), c)
            ey = math.copysign(abs(s) ** (2 / sq), s)
            v = Vector((cx + hx * ex, hy * ey, z))
            return v + Vector((v.x - cx, v.y, 0)).normalized() * off

        for th, ln in ((-96, 2.42), (-80, 2.5)):
            pts = [Vector((kx, ky - 0.03, kz - 0.03))] + [surf(z, th, 0.03) for z in (2.85, 2.7, ln)]
            cord(a, "CordEnd", pts, 0.022, "canvas_dk", sides=5)
        # tag hanging from the first cord end, lying on the shoulder
        tp, tq = surf(2.44, -96, 0.0), surf(2.1, -96, 0.006)
        tilt = math.degrees(math.atan2(tq.y - tp.y, tp.z - tq.z))
        with xf(a, T(tp.x, tp.y, tp.z, rx=tilt, rz=-6)):
            bx(a, "Tag", -0.11, 0.11, -0.006, 0.006, -0.36, 0.0, "manila", bev=0.003)
            bx(a, "TagTxt", -0.07, 0.07, -0.009, -0.004, -0.2, -0.18, INK)
            bx(a, "TagTxt", -0.07, 0.04, -0.009, -0.004, -0.26, -0.24, INK)
            bx(a, "Eyelet", -0.025, 0.025, -0.009, 0.009, -0.06, -0.01, "c_cream", bev=0.004)
        a.grip((0.05, 0.0, 3.0))


def sack_empty(lib, name="PostSackEmpty"):
    with lib.asset(name, CAT, "Box", notes="Empty canvas mail sack lying flat, a soft fold across the middle, "
                                           "gathered mouth with a loose drawstring and tag. Grip at the mouth.") as a:
        n = 20
        S = [  # y, half width, half thickness, ruffle
            (-1.72, 0.92, 0.02, 0.0), (-1.64, 1.0, 0.05, 0.0), (-1.1, 1.04, 0.06, 0.01), (-0.46, 1.03, 0.058, 0.01),
            (-0.36, 1.04, 0.075, 0.015), (-0.28, 1.045, 0.1, 0.02), (-0.2, 1.04, 0.075, 0.015), (0.6, 1.0, 0.065, 0.02), (1.15, 0.86, 0.075, 0.05),
            (1.45, 0.55, 0.09, 0.12), (1.55, 0.5, 0.1, 0.14), (1.68, 0.6, 0.08, 0.18), (1.74, 0.54, 0.05, 0.18),
        ]
        rings = []
        for y, w, th, ru in S:
            ring = []
            for i in range(n):
                t = math.tau * (i + 0.5) / n
                c, s = math.cos(t), math.sin(t)
                ex = math.copysign(abs(c) ** 0.45, c)
                x = w * ex * (1 + ru * 0.3 * math.sin(7 * t))
                wr = 0.02 * math.sin(4.0 * x + 3.0 * y) + 0.012 * math.sin(9 * x - 2 * y)
                z = th * (1 + s) + max(0.0, s) * (wr + ru * 0.25 * abs(math.sin(5 * t)))
                ring.append(Vector((x, y, z)))
            rings.append(ring[::-1])   # walking +Y: reverse so faces point out
        loft_rings(a, "Sack", rings, "canvas", cap0=True, cap1=True, recalc=True)
        # stencil band across the bag
        band = []
        for y in (-0.95, -0.8, -0.65):
            ring = []
            for i in range(n):
                t = math.tau * (i + 0.5) / n
                c, s = math.cos(t), math.sin(t)
                ex = math.copysign(abs(c) ** 0.45, c)
                w, th = 1.04 + 0.006, 0.058 + 0.004
                x = w * ex
                wr = 0.02 * math.sin(4.0 * x + 3.0 * y) + 0.012 * math.sin(9 * x - 2 * y)
                z = th * (1 + s) + max(0.0, s) * (wr + 0.01 * 0.25 * abs(math.sin(5 * t))) + 0.002 * s
                ring.append(Vector((x, y, max(z, 0.0))))
            band.append(ring[::-1])
        loft_rings(a, "Band", band, "canvas_dk", recalc=True)
        # loose drawstring round the mouth and trailing out on the floor, with a tag
        mouth = []
        for i in range(14):
            t = math.tau * i / 14
            mouth.append((0.53 * math.cos(t), 1.5, 0.1 + 0.105 * math.sin(t)))
        cord(a, "Cord", mouth, 0.024, "canvas_dk", closed=True, sides=5, up=(0, 1, 0))
        trail = [(0.5, 1.5, 0.08), (0.62, 1.62, 0.03), (0.8, 1.8, 0.02), (1.0, 1.85, 0.02), (1.2, 1.78, 0.02)]
        cord(a, "Trail", trail, 0.022, "canvas_dk", sides=5)
        with xf(a, T(1.32, 1.72, 0.0, rz=-25)):
            prism(a, "Tag", clipped_tag(0.3, 0.18, 0.045), 0.0, 0.012, "manila", bev=0.003)
            ring_flat(a, "Eyelet", -0.11, 0.0, 0.012, 0.024, 0.008, 0.016, "c_cream", seg=10)
            lines(a, "TagTxt", -0.06, 0.04, (0.15, 0.1, 0.13), 0.04, 0.012, INK, w=0.015)
        a.grip((0, 1.5, 0.1))


def sack_hanging(lib, name="PostSackHanging"):
    with lib.asset(name, CAT, "Box", notes="Single canvas mail sack hanging open on a steel sack stand (four "
                                           "hooks hold the mouth corners), half full: the mouth shows mail inside. "
                                           "Drop mail in from the top.") as a:
        n = 20
        S = [  # z, hx, hy, sq, a5, a11, sag
            (0.7, 0.32, 0.25, 2.0, 0.0, 0.0, 0.0),
            (0.78, 0.6, 0.46, 2.2, 0.01, 0.0, 0.0),
            (0.95, 0.84, 0.64, 2.5, 0.02, 0.005, 0.0),
            (1.3, 0.93, 0.7, 2.6, 0.03, 0.008, 0.0),
            (1.8, 0.92, 0.69, 2.8, 0.035, 0.01, 0.0),
            (2.4, 0.9, 0.66, 3.4, 0.045, 0.012, 0.01),
            (3.0, 0.93, 0.68, 4.2, 0.04, 0.012, 0.04),
            (3.5, 0.97, 0.71, 5.0, 0.025, 0.008, 0.08),
            (3.78, 1.0, 0.73, 6.0, 0.0, 0.0, 0.12),
        ]
        rings = [sack_ring(z, hx, hy, n, a5, a11, sq=sq, sag=sg) for z, hx, hy, sq, a5, a11, sg in S]
        loft_rings(a, "Sack", rings, "canvas", cap0=True, double_sided=True)
        # inside wall down to the contents (darker: in shadow), contents surface capped
        inner = [[Vector((v.x * k, v.y * k, v.z - dz)) for v in sack_ring(z, hx, hy, n, a5, a11, sq=sq, sag=sg)]
                 for (z, hx, hy, sq, a5, a11, sg), k, dz in ((S[8], 0.97, 0.0), (S[7], 0.96, 0.0), (S[6], 0.95, 0.0))]
        cz = S[6][0] - 0.02
        inner.append([Vector((v.x * 0.94, v.y * 0.94, cz)) for v in sack_ring(cz, 0.88, 0.64, n, sq=4.0)])
        loft_rings(a, "Inside", inner, "canvas_dk", cap1=True, double_sided=True)
        # hem round the mouth
        hem = [v + Vector((v.x, v.y, 0)).normalized() * 0.008 for v in rings[-1]]
        cord(a, "Hem", hem, 0.035, "canvas_dk", closed=True, sides=5, up=(0, 0, 1))
        # mail poking out of the contents
        for i, (x, y, yaw, sw) in enumerate(((-0.3, 0.1, 20, "paper_w"), (0.1, -0.15, -35, "manila"),
                                             (0.35, 0.2, 60, "kraft"))):
            with xf(a, T(x, y, cz - 0.05, rz=yaw, rx=(-12, 9, -6)[i])):
                bx(a, "Mail", -0.36 if sw != "kraft" else -0.2, 0.36 if sw != "kraft" else 0.2, -0.008, 0.008,
                   0.0, 0.36 if sw != "manila" else 0.5, sw, bev=0.003)
        # steel stand: base frame on the floor, four posts, top frame; hooks into the mouth corners
        X, Y, Z, r = 1.2, 0.95, 4.0, 0.035
        corners = [(X, Y), (-X, Y), (-X, -Y), (X, -Y)]
        for i in range(4):
            (x0, y0), (x1, y1) = corners[i], corners[(i + 1) % 4]
            a.tube("Base", (x0, y0, r), (x1, y1, r), r, r, "steel_dk", seg=6)
            a.tube("Rail", (x0, y0, Z), (x1, y1, Z), r, r, "steel_dk", seg=6)
            a.tube("Post", (x0, y0, 0.0), (x0, y0, Z + r), r, r, "steel_dk", seg=6)
            bx(a, "Foot", x0 - 0.07, x0 + 0.07, y0 - 0.07, y0 + 0.07, 0.0, 0.03, "black", bev=0.01)
        top = rings[-1]
        for k in range(4):
            ang = R(45 + 90 * k)
            # mouth corner point: ring vertex nearest that angle
            v = min(top, key=lambda p: (math.atan2(p.y, p.x) - math.atan2(math.sin(ang), math.cos(ang))) ** 2)
            sy = math.copysign(1, v.y)
            hook = [(v.x, sy * Y, Z + r * 0.4), (v.x, sy * (Y - 0.08), Z - 0.06), (v.x, sy * (abs(v.y) + 0.05),
                                                                                   v.z - 0.02),
                    (v.x, sy * (abs(v.y) - 0.02), v.z - 0.1), (v.x, sy * (abs(v.y) - 0.08), v.z - 0.02),
                    (v.x, sy * (abs(v.y) - 0.07), v.z + 0.05)]
            cord(a, f"Hook{k}", hook, 0.016, "steel", sides=5)


# ------------------------------------------------------------------ build
if __name__ == "__main__":
    lib = Library("gen_post_mail")
    env_sealed(lib, "PostEnvelopeWhite", "paper_w", "front", True, True,
               notes="#10 letter envelope, white, sealed, address side up with stamp and postmark.")
    env_sealed(lib, "PostEnvelopeWhitePlain", "paper_w", "back", False, False,
               notes="#10 letter envelope, white, sealed, no stamp or address: lies flap side up.")
    env_sealed(lib, "PostEnvelopeKraft", "kraft", "front", True, True, pic="post_red",
               notes="Kraft (brown) letter envelope, sealed, address side up with stamp and postmark.")
    env_sealed(lib, "PostEnvelopeKraftPlain", "kraft", "back", False, False,
               notes="Kraft (brown) letter envelope, sealed, no stamp or address: lies flap side up.")
    env_open(lib)
    env_manila(lib)
    mailer(lib, "PostMailerPadded", "kraft", False)
    mailer(lib, "PostMailerBubble", "mailer_y", True)
    env_priority(lib)
    postcard(lib, "PostPostcardFront", "front")
    postcard(lib, "PostPostcardBack", "back")
    greeting_card(lib)
    env_bundle(lib)
    junk_bundle(lib)
    letter_bundle_tag(lib)
    parcel(lib, "PostParcelSmall", 0.8, 0.6, 0.4, "small (22 x 17 x 11 cm)")
    parcel(lib, "PostParcelMedium", 1.3, 1.0, 0.8, "medium (36 x 28 x 22 cm)")
    parcel(lib, "PostParcelLarge", 2.0, 1.5, 1.2, "large (56 x 42 x 34 cm)")
    fragile_box(lib)
    crushed_box(lib)
    tube_mailer(lib)
    odd_package(lib)
    certified_slip(lib)
    return_receipt(lib)
    single_stamp(lib)
    stamp_sheet(lib)
    stamp_roll(lib)
    stamp_booklet(lib)
    meter_strip(lib)
    shipping_label(lib)
    rubber_band(lib)
    rubber_band_ball(lib)
    tray_letter(lib, "PostTrayLetter", False)
    tray_letter(lib, "PostTrayLetterFull", True)
    tray_flat(lib, "PostTrayFlat", False)
    tray_flat(lib, "PostTrayFlatFull", True)
    tray_sleeve(lib)
    tub_sealed(lib)
    tub_full(lib)
    sack_full(lib)
    sack_empty(lib)
    sack_hanging(lib)
    lib.finish(gap=1.2)
