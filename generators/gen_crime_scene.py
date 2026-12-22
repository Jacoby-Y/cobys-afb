"""Crime scene and police pieces for the Alleyway map (Cleaning Contracts): tape, sawhorse, evidence markers, chalk
outline, broken glass, duffel bag, patrol car and forensics van. Fictional "CITY POLICE": no real department, badge
or logo.

Brief
- A working downtown back alley at an active crime scene, seen from walking distance (3-40 studs). Style A clean
  realistic, municipal and a bit worn. 1 ft = 1.5 studs, avatar ~5 studs.
- Silhouettes: PoliceTapeSpan30 = two thin posts with a sagging ribbon; PoliceTapeVanWrap = a ribbon loop with one
  tail to the ground; PoliceSawhorseA = long board on two A-frames; EvidenceMarkerN = little folded tent;
  ChalkOutlineA = one closed line round a sprawled figure; DuffelBagA = sagging loaf with loop handles;
  PoliceCruiserA = SedanA with a light bar and push bar; ForensicsVanA = cutaway cab with a taller square box.
- Joins: tape ends run into the posts; rails are bolted through the legs; straps, zip and pocket are laid on the bag
  surface; cruiser and van details are conformed onto the body; letters stand on the surface.
- Budgets: evidence markers < 150 tris, small props <= 600, furniture <= 2,500, vehicles like SedanA (~9-11k).
- PoliceCruiserA is gen_vehicles.sedan() built through a subclass of Asset that swaps the paint, splits the doors off
  in white and adds the police kit, so it stays the same car as SedanA.
Front = -Y, pivot bottom centre, tyres / feet on z = 0.
"""

import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
sys.path.insert(0, HERE)
from lib_common import Asset, Library, R  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402
from gen_vehicles import (FRAMES, SD_ROOF, SD_TOP, clamp, conform, grow, lerp, rrect, sd_rod, sedan,  # noqa: E402
                          strip)
from gen_post_dock import arch, box, side_prism, wheel, wipers  # noqa: E402

PALETTE.update({
    "cs_tape": ("F2C413", 0.45, 0.0, "SmoothPlastic", 0),      # barrier tape / evidence marker yellow
    "cs_ink": ("15161A", 0.6, 0.0, "SmoothPlastic", 0),        # printed black lettering
    "cs_post": ("8D9498", 0.42, 0.75, "SmoothPlastic", 0),     # galvanised posts
    "cs_white": ("E9E9E4", 0.35, 0.0, "SmoothPlastic", 0),     # vehicle white
    "cs_board": ("DEDBD0", 0.6, 0.0, "SmoothPlastic", 0),      # worn white painted board
    "cs_navy": ("1F3358", 0.45, 0.0, "SmoothPlastic", 0),      # navy stripes and lettering
    "cs_black": ("17191E", 0.28, 0.15, "SmoothPlastic", 0),    # patrol car black paint
    "cs_red": ("E0202B", 0.3, 0.0, "Neon", 0),                 # light bar red
    "cs_blue": ("2257E6", 0.3, 0.0, "Neon", 0),                # light bar blue
    "cs_chalk": ("ECEAE2", 0.95, 0.0, "SmoothPlastic", 0),
    "cs_shard": ("A9CFC8", 0.05, 0.0, "Glass", 0.3),           # green-edged broken window glass
    "cs_canvas": ("5C6249", 0.9, 0.0, "SmoothPlastic", 0),     # olive duffel canvas
    "cs_canvas_dk": ("434834", 0.9, 0.0, "SmoothPlastic", 0),  # pocket and end panels
    "cs_web": ("1D1E1D", 0.85, 0.0, "SmoothPlastic", 0),       # webbing straps, zip tape
})
REFLECTANCE.update({"cs_post": 0.08, "cs_black": 0.05})

CAT = "CrimeScene"
UP = Vector((0, 0, 1))
FONT = "C:/Windows/Fonts/arialbd.ttf"
POLICE_LINE = "POLICE LINE DO NOT CROSS"


# ------------------------------------------------------------------ helpers
def flat_text(txt, height, max_w=None, res=1, squash=1.0):
    """Filled 2D letters centred on (0, 0), +Z normal. Returns a triangulated bmesh and its width."""
    cu = bpy.data.curves.new("cs_txt", "FONT")
    cu.body = txt
    cu.font = bpy.data.fonts.load(FONT if os.path.exists(FONT) else "<builtin>", check_existing=True)
    cu.size = 1.0
    cu.resolution_u = res
    ob = bpy.data.objects.new("cs_txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    xs, ys = [v.co.x for v in bm.verts], [v.co.y for v in bm.verts]
    s = height / (max(ys) - min(ys))
    sx = s * squash
    if max_w and (max(xs) - min(xs)) * sx > max_w:
        k = max_w / ((max(xs) - min(xs)) * sx)
        s, sx = s * k, sx * k
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    for v in bm.verts:
        v.co = Vector(((v.co.x - cx) * sx, (v.co.y - cy) * s, 0))
    return bm, (max(xs) - min(xs)) * sx


def lettering(a, role, txt, P, height, sw, out=0.02, inn=0.02, max_w=None, res=1, squash=1.0, walls=True):
    """Letters laid on a surface. P(u, v, d) = surface point at (u right, v up), d outward. With walls the letters
    are solid down to `inn` inside the surface; without, a flat print `out` above it."""
    bm, w = flat_text(txt, height, max_w, res, squash)
    flat = {v: (v.co.x, v.co.y) for v in bm.verts}
    edges = []
    if walls:
        for e in bm.edges:
            if len(e.link_faces) == 1:
                for lp in e.link_faces[0].loops:
                    if lp.edge == e:
                        edges.append((lp.vert, lp.link_loop_next.vert))
    for v, (u, h) in flat.items():
        v.co = P(u, h, out)
    back = {}
    for va, vb in edges:
        for v in (va, vb):
            if v not in back:
                back[v] = bm.verts.new(P(*flat[v], -inn))
    for va, vb in edges:
        bm.faces.new((vb, va, back[va], back[vb]))
    a._finish(role, bm, sw, recalc=False)
    return w


def on_body(bvh, frame, cu, cv):
    """P(u, v, d) for lettering(): projected onto a body from one side, centred at frame coords (cu, cv).
    Reads correctly from outside on every side."""
    O, U, V, D = FRAMES[frame]
    m = -1 if frame in ("-X", "rear") else 1

    def P(u, v, d):
        org = O + U * (cu + m * u) + V * (cv + v)
        h = bvh.ray_cast(org, D, 200.0)[0]
        if h is None:
            raise ValueError(f"lettering misses the body at {frame} {cu + m * u:.2f}, {cv + v:.2f}")
        return h - D * d
    return P


def on_plane(c, right, up):
    c, right, up = Vector(c), Vector(right).normalized(), Vector(up).normalized()
    n = right.cross(up)
    return lambda u, v, d: c + right * u + up * v + n * d


def ribbon(a, role, pts, nrms, w, t, sw, closed=False, keep=False):
    """Flat strap along pts: width w across, thickness t along the given normals (centred on the path)."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    bm = bmesh.new()
    rings = []
    for i in range(n):
        p0 = pts[(i - 1) % n] if closed else pts[max(i - 1, 0)]
        p1 = pts[(i + 1) % n] if closed else pts[min(i + 1, n - 1)]
        tg = (p1 - p0).normalized()
        nr = Vector(nrms[i])
        nr = (nr - tg * nr.dot(tg)).normalized()
        s = nr.cross(tg)
        rings.append([bm.verts.new(pts[i] + s * (w / 2 * q) + nr * (t / 2 * r))
                      for q, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(4):
            bm.faces.new((A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]))
    if not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    return a._finish(role, bm, sw, keep=keep)


class TapePath:
    """A tape: centreline points with the tape's outward normal at each, read back by arc length so the printed
    letters lie exactly on the faceted ribbon."""

    def __init__(self, pts, nrms, closed=False):
        self.p = [Vector(p) for p in pts]
        self.n = [Vector(n).normalized() for n in nrms]
        self.closed = closed
        if closed:
            self.p.append(self.p[0].copy())
            self.n.append(self.n[0].copy())
        self.s = [0.0]
        for q0, q1 in zip(self.p, self.p[1:]):
            self.s.append(self.s[-1] + (q1 - q0).length)
        self.len = self.s[-1]

    def mesh(self, a, role, w, t, sw):
        k = -1 if self.closed else None
        return ribbon(a, role, self.p[:k], self.n[:k], w, t, sw, closed=self.closed)

    def at(self, s):
        s = clamp(s, 0.0, self.len - 1e-6)
        i = max(j for j in range(len(self.s) - 1) if self.s[j] <= s)
        f = (s - self.s[i]) / (self.s[i + 1] - self.s[i])
        p = self.p[i].lerp(self.p[i + 1], f)
        n = self.n[i].lerp(self.n[i + 1], f)
        tg = (self.p[i + 1] - self.p[i]).normalized()
        return p, (n - tg * n.dot(tg)).normalized(), tg

    def printer(self, s0, side=1):
        """P(u, v, d) for lettering() centred at arc length s0 on the outer (1) or inner (-1) face."""
        def P(u, v, d):
            p, n, tg = self.at(s0 + side * u)
            up = tg.cross(n)
            up = up if up.z > 0 else -up
            return p + up * v + n * (side * d)
        return P


# ------------------------------------------------------------------ tape
def tape_span(lib):
    with lib.asset("PoliceTapeSpan30", category=CAT, collision="Box",
                   notes="30-stud run of police tape between two thin steel stakes on flat-bar feet, printed on both "
                         "faces. Only 0.15 deep, so it can stand across an alley mouth.") as a:
        px = 14.45
        for s in (1, -1):
            a.tube(f"Post{s}", (s * px, 0, 0), (s * px, 0, 4.36), 0.068, 0.068, "cs_post", seg=8)
            a.lathe(f"Cap{s}", [(0, 0), (0.075, 0), (0.075, 0.06), (0.04, 0.1), (0, 0.1)], "black", seg=6,
                    loc=(s * px, 0, 4.3))
            box(a, f"Foot{s}", (s * px - 0.55, -0.075, 0), (s * px + 0.55, 0.075, 0.07), "cs_post", bev=0.02)
            for q in (1, -1):
                side_prism(a, f"Gusset{s}{q}", [(s * px, 0.05), (s * px + q * 0.34, 0.05), (s * px, 0.5)], -0.03, 0.03,
                           "cs_post", bev=0.0, axis="y")
            # two turns of tape round the post, and the tied-off end hanging down beside it
            a.tube(f"Turn{s}", (s * px, 0, 3.74), (s * px, 0, 4.2), 0.075, 0.075, "cs_tape", seg=8)
            tail = [(s * (px + 0.02), 0, 3.86), (s * (px + 0.17), 0.012, 3.62), (s * (px + 0.24), -0.01, 3.2),
                    (s * (px + 0.2), 0.015, 2.8), (s * (px + 0.3), 0, 2.38 + 0.12 * s)]
            ribbon(a, f"Tail{s}", tail, [(0, -1, 0)] * 5, 0.3, 0.025, "cs_tape")
        n = 48
        pts, nr = [], []
        for i in range(n + 1):
            x = -px + 2 * px * i / n
            q = x / px
            z = 3.98 - 0.42 * (1 - q * q) + 0.03 * math.sin(x * 0.9)
            tw = R(13) * math.sin(x * 0.55 + 0.6) * (1 - q ** 8)
            pts.append((x, 0, z))
            nr.append((0, -math.cos(tw), math.sin(tw)))
        tp = TapePath(pts, nr)
        tp.mesh(a, "Tape", 0.44, 0.024, "cs_tape")
        for side in (1, -1):
            for k in range(3):
                lettering(a, f"Print{side}{k}", POLICE_LINE, tp.printer(tp.len * (k + 0.5) / 3, side), 0.27, "cs_ink",
                          out=0.012 + 0.013, max_w=6.0, squash=1.25, walls=False)


def tape_wrap(lib):
    with lib.asset("PoliceTapeVanWrap", category=CAT, collision="Box",
                   notes="Tape only: a loop that goes round the parked work van (footprint 30.6 x 11, tape 3.75-4.4 "
                         "above the ground). Intentionally floating: it rests on the van. One loose tail hangs to "
                         "the ground, so the pivot is at ground level.") as a:
        hx, hy, r = 15.34, 5.54, 0.4

        def side(p0, p1, spans, sag, n):
            out = []
            p0, p1 = Vector(p0), Vector(p1)
            for i in range(n + 1):
                f = i / n
                z = 4.17 - sag * abs(math.sin(math.pi * f * spans)) ** 1.3
                p = p0.lerp(p1, f)
                out.append(Vector((p.x, p.y, z)))
            return out
        runs = [side((-hx + r, -hy, 0), (hx - r, -hy, 0), 2, 0.19, 40), side((hx, -hy + r, 0), (hx, hy - r, 0), 1, 0.1, 12),
                side((hx - r, hy, 0), (-hx + r, hy, 0), 3, 0.15, 40), side((-hx, hy - r, 0), (-hx, -hy + r, 0), 1, 0.1, 12)]
        base = [(0, -1), (1, 0), (0, 1), (-1, 0)]
        pts, nr, marks = [], [], []
        for j, run in enumerate(runs):
            n0 = Vector((*base[j], 0))
            n1 = Vector((*base[(j + 1) % 4], 0))
            marks.append((len(pts), len(pts) + len(run) - 1))
            for i, p in enumerate(run):
                f = i / (len(run) - 1)
                pts.append(p)
                nr.append(n0 + UP * (0.07 * math.sin(f * math.pi) * math.sin(f * 9 + j)))
            c = run[-1] - n0 * r
            for ang in (30, 60):
                d = n0 * math.cos(R(ang)) + n1 * math.sin(R(ang))
                pts.append(Vector((c.x, c.y, 4.17)) + d * r)
                nr.append(d)
        tp = TapePath(pts, nr, closed=True)
        tp.mesh(a, "Tape", 0.44, 0.03, "cs_tape")
        for j, (i0, i1) in enumerate(marks):
            n = 3 if j % 2 == 0 else 1
            for k in range(n):
                lettering(a, f"Print{j}{k}", POLICE_LINE,
                          tp.printer(lerp(tp.s[i0], tp.s[i1], (k + 0.5) / n)), 0.27, "cs_ink", out=0.015 + 0.013,
                          max_w=6.0, squash=1.25, walls=False)
        # knot and the loose tail down to the ground
        xk = 5.1
        zk = tp.at(tp.s[marks[0][0]] + xk + hx - r)[0].z
        a.rbox("Knot", (xk - 0.16, -hy - 0.055, zk - 0.2), (xk + 0.16, -hy + 0.01, zk + 0.2), "cs_tape", bev=0.03,
               rot=(0, R(24), 0))
        tail, tn = [], []
        for i in range(15):
            f = i / 14
            z = lerp(zk - 0.05, 0.03, f)
            tail.append((xk + 0.1 + 0.42 * math.sin(f * 4.6) * (0.35 + f * 0.65), -hy - 0.035, z))
            tn.append((0.12 * math.sin(f * 9), -1, 0))
        ribbon(a, "Tail", tail, tn, 0.36, 0.025, "cs_tape")
        tail2 = [(xk - 0.05, -hy - 0.03, zk - 0.05), (xk - 0.3, -hy - 0.035, zk - 0.35), (xk - 0.42, -hy - 0.03, zk - 0.85),
                 (xk - 0.36, -hy - 0.035, zk - 1.3)]
        ribbon(a, "Tail2", tail2, [(0, -1, 0)] * 4, 0.36, 0.025, "cs_tape")


# ------------------------------------------------------------------ sawhorse
def sawhorse(lib):
    with lib.asset("PoliceSawhorseA", category=CAT, collision="Box",
                   notes="Timber police barricade: striped top board with CITY POLICE lettering, lower rail, two "
                         "A-frames.") as a:
        W, zt0, zt1, ty = 4.5, 3.3, 4.36, 0.12
        # top board and its painted stripes / letters on both faces
        a.rbox("Board", (-W, -ty, zt0), (W, ty, zt1), "cs_board", bev=0.035)
        for f in (1, -1):
            y0, y1 = sorted((f * (ty - 0.02), f * (ty + 0.018)))
            for s in (1, -1):
                for k in range(3):
                    x = s * (4.42 - k * 0.78)
                    p = [(x, zt0 + 0.04), (x - s * 0.4, zt0 + 0.04), (x - s * 0.4 - 0.42 * s, zt1 - 0.04),
                         (x - s * 0.42, zt1 - 0.04)]
                    side_prism(a, f"Stripe{f}{s}{k}", p, y0, y1, "cs_navy", bev=0.0, axis="y")
            lettering(a, f"Text{f}", "CITY POLICE", on_plane((0, f * -ty, (zt0 + zt1) / 2), (f, 0, 0), UP), 0.56,
                      "cs_navy", out=0.02, max_w=3.55, res=2)
        # lower rail, sitting between the legs
        a.rbox("Rail", (-4.1, -0.1, 1.45), (4.1, 0.1, 2.0), "cs_board", bev=0.03)
        for s in (1, -1):
            x = s * 3.55
            for f in (1, -1):
                # legs: from the feet (|y| 1.5) up to either side of the board
                side_prism(a, f"Leg{s}{f}", [(f * 1.5, 0), (f * 1.2, 0), (f * 0.105, 4.1), (f * 0.105, 4.5),
                                             (f * 0.28, 4.5), (f * 0.33, 4.38)], x - 0.19, x + 0.19, "cs_navy", bev=0.025)
                a.lathe(f"Bolt{s}{f}", [(0.16, 0), (0.16, 0.03), (0.09, 0.05), (0.08, 0.11), (0, 0.12)], "cs_post",
                        seg=8, loc=(x, f * 0.42, 3.72), rot=(R(-90 * f) + f * R(16), 0, 0))
            # cross braces under the rail and near the feet
            a.rbox(f"Brace{s}", (x - 0.27, -0.95, 1.12), (x - 0.13, 0.95, 1.5), "cs_navy", bev=0.025)
            a.rbox(f"BraceIn{s}", (x + 0.13, -0.95, 1.12), (x + 0.27, 0.95, 1.5), "cs_navy", bev=0.025)


# ------------------------------------------------------------------ evidence markers
def marker(lib, n):
    with lib.asset(f"EvidenceMarker{n}", category=CAT, collision="Box",
                   notes=f"Folded evidence tent, number {n} on both faces.") as a:
        side_prism(a, "Tent", [(-0.45, 0), (-0.04, 1.2), (0.04, 1.2), (0.45, 0), (0.385, 0), (0, 1.12), (-0.385, 0)],
                   -0.525, 0.525, "cs_tape", bev=0.0)
        for f in (1, -1):
            up = Vector((0, f * 0.41, 1.2)).normalized()
            c = Vector((0, f * -0.45, 0)) + up * 0.62
            lettering(a, f"Num{f}", str(n), on_plane(c, (f, 0, 0), up), 0.8, "cs_ink", out=0.012, walls=False,
                      res=1 if n == 8 else 2)


# ------------------------------------------------------------------ chalk outline
def chalk(lib):
    """The line is the contour of a smooth union of tapered limbs, so it is one clean closed stroke."""
    limbs = [  # x0, y0, r0, x1, y1, r1
        (-3.6, 0.42, 0.68, -3.45, 0.38, 0.68),                                      # head
        (-2.9, 0.24, 0.27, -2.2, 0.08, 0.36),                                         # neck
        (-1.95, 0.62, 0.52, -1.95, -0.55, 0.52), (-1.9, 0.0, 0.92, 0.35, 0.0, 0.76),  # shoulders, torso
        (0.4, 0.34, 0.56, 0.45, -0.32, 0.56),                                       # hips
        (-1.95, 0.8, 0.4, -1.75, 2.0, 0.34), (-1.75, 2.0, 0.34, -3.1, 2.5, 0.27),   # arm bent up beside the head
        (-3.1, 2.5, 0.27, -3.5, 2.52, 0.32),
        (-1.9, -0.75, 0.4, -0.95, -1.95, 0.33), (-0.95, -1.95, 0.33, 0.25, -2.3, 0.26),  # arm flung out below
        (0.25, -2.3, 0.26, 0.6, -2.3, 0.31),
        (0.5, 0.42, 0.54, 2.6, 0.95, 0.42), (2.6, 0.95, 0.42, 4.5, 0.75, 0.32),     # straight leg
        (4.5, 0.75, 0.32, 4.72, 1.15, 0.26),
        (0.55, -0.4, 0.54, 2.35, -1.45, 0.44), (2.35, -1.45, 0.44, 3.95, -0.85, 0.31),  # bent leg
        (3.95, -0.85, 0.31, 4.25, -1.2, 0.27),
    ]

    def sdf(x, y):
        d = 1e9
        for x0, y0, r0, x1, y1, r1 in limbs:
            dx, dy = x1 - x0, y1 - y0
            t = clamp(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy))
            e = math.hypot(x - x0 - dx * t, y - y0 - dy * t) - lerp(r0, r1, t)
            k = 0.16
            h = clamp(0.5 + 0.5 * (d - e) / k)
            d = lerp(d, e, h) - k * h * (1 - h)
        return d
    g, x0, y0, nx, ny = 0.1, -4.6, -3.1, 101, 66
    F = [[sdf(x0 + i * g, y0 + j * g) for j in range(ny)] for i in range(nx)]
    nxt = {}

    def cut(i0, j0, i1, j1):
        key = (min((i0, j0), (i1, j1)), max((i0, j0), (i1, j1)))
        f0, f1 = F[i0][j0], F[i1][j1]
        t = f0 / (f0 - f1)
        return key, Vector((x0 + g * lerp(i0, i1, t), y0 + g * lerp(j0, j1, t)))
    where = {}
    for i in range(nx - 1):
        for j in range(ny - 1):
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            ins, outs = [], []
            for a0, a1 in zip(c, c[1:] + c[:1]):
                f0, f1 = F[a0[0]][a0[1]] < 0, F[a1[0]][a1[1]] < 0
                if f0 != f1:
                    k, p = cut(*a0, *a1)
                    where[k] = p
                    (outs if f0 else ins).append(k)
            for k0, k1 in zip(outs, ins):
                nxt[k0] = k1
    loops, seen = [], set()
    for k in list(nxt):
        if k in seen:
            continue
        lp = []
        while k not in seen:
            seen.add(k)
            lp.append(where[k])
            k = nxt[k]
        loops.append(lp)
    loops.sort(key=len, reverse=True)
    print("chalk loops:", [len(lp) for lp in loops])
    lp = loops[0]
    # even spacing, light smoothing, exact outer size
    n, w = 99, 0.25

    def resample(src, m, weight):
        acc = [0.0]
        for i, p in enumerate(src):
            q = src[(i + 1) % len(src)]
            acc.append(acc[-1] + (q - p).length * weight[i])
        out, k = [], 0
        for i in range(m):
            t = acc[-1] * i / m
            while acc[k + 1] < t:
                k += 1
            out.append(src[k].lerp(src[(k + 1) % len(src)], (t - acc[k]) / max(1e-9, acc[k + 1] - acc[k])))
        return out

    fine = resample(lp, 400, [1.0] * len(lp))
    for _ in range(4):
        fine = [fine[i] * 0.5 + (fine[i - 1] + fine[(i + 1) % 400]) * 0.25 for i in range(400)]
    # more points where the line turns (hands, feet, head), fewer on the straights
    turn = []
    for i in range(400):
        d0, d1 = fine[i] - fine[i - 4], fine[(i + 4) % 400] - fine[i]
        turn.append(abs(d0.angle_signed(d1)))
    turn = [sum(turn[(i + j) % 400] for j in range(-5, 6)) / 11 for i in range(400)]
    pts = resample(fine, n, [0.35 + 3.0 * t for t in turn])
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts)))
    pts = [Vector(((p.x - lo.x) / (hi.x - lo.x) * (9 - w) - (9 - w) / 2,
                   (p.y - lo.y) / (hi.y - lo.y) * (5 - w) - (5 - w) / 2)) for p in pts]
    with lib.asset("ChalkOutlineA", category=CAT, collision="Box",
                   notes="Flat chalk line round a fallen figure lying along X (head at -X), 0.04 thick. Lay it on the "
                         "ground; decal-like, no collision needed.") as a:
        bm = bmesh.new()
        rings = []
        for i, p in enumerate(pts):
            tg = (pts[(i + 1) % n] - pts[i - 1]).normalized()
            m = Vector((-tg.y, tg.x))
            hw = w / 2 * (1 + 0.1 * math.sin(i * 1.7) * math.sin(i * 0.37))
            rings.append([bm.verts.new((*(p + m * q), z)) for q, z in
                          ((-hw, 0), (-hw + 0.03, 0.04), (hw - 0.03, 0.04), (hw, 0))])
        for i in range(n):
            A, B = rings[i], rings[(i + 1) % n]
            for j in range(3):
                f = bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
                f.normal_update()
                if f.normal.z < 0:
                    f.normal_flip()
        a._finish("Line", bm, "cs_chalk", recalc=False, collide=False)


# ------------------------------------------------------------------ broken glass
def broken_glass(lib):
    rng = random.Random(12)
    with lib.asset("BrokenGlassA", category=CAT, collision="Box",
                   notes="Scatter of broken window glass, every shard lying on the ground.") as a:
        bm = bmesh.new()
        placed = []
        sizes = [0.4, 0.36, 0.33, 0.3, 0.27, 0.25, 0.23, 0.2, 0.18] + [0.15] * 8 + [0.1] * 14
        for r in sizes:
            for _ in range(400):
                spread = 0.75 if r > 0.24 else 1.12
                q = rng.random() ** 0.6 * spread
                t = rng.random() * math.tau
                x, y = q * math.cos(t), q * math.sin(t)
                if max(abs(x), abs(y)) + r < 1.2 and all(math.hypot(x - u, y - v) > (r + o) * 0.98
                                                         for u, v, o in placed):
                    break
            else:
                continue
            placed.append((x, y, r))
            n = rng.choice((3, 4, 4, 5)) if r > 0.12 else 3
            a0 = rng.random() * math.tau
            out = []
            for k in range(n):
                ang = a0 + math.tau * (k + rng.uniform(-0.22, 0.22)) / n
                rr = r * rng.uniform(0.62, 1.0)
                out.append(Vector((rr * math.cos(ang) * 1.12, rr * math.sin(ang) * 0.86, 0)))
            tilt = Matrix.Rotation(R(rng.uniform(0, 12) if r > 0.12 else 0), 3,
                                   Vector((math.cos(t), math.sin(t), 0)))
            spin = Matrix.Rotation(rng.random() * math.tau, 3, "Z")
            th = 0.02
            lo = [tilt @ spin @ p for p in out]
            hi = [tilt @ spin @ (p * 0.96 + UP * th) for p in out]
            dz = min(p.z for p in lo + hi)
            vs = [[bm.verts.new((p.x + x, p.y + y, min(0.12, p.z - dz))) for p in ring] for ring in (lo, hi)]
            for k in range(n):
                bm.faces.new((vs[0][k], vs[0][(k + 1) % n], vs[1][(k + 1) % n], vs[1][k]))
            bm.faces.new(vs[0][::-1])
            bm.faces.new(vs[1])
        for ax in (0, 1):   # exact 2.4 x 2.4 x 0.12
            lo, hi = min(v.co[ax] for v in bm.verts), max(v.co[ax] for v in bm.verts)
            for v in bm.verts:
                v.co[ax] = (v.co[ax] - (lo + hi) / 2) * 2.4 / (hi - lo)
        top = max(v.co.z for v in bm.verts)
        for v in bm.verts:
            v.co.z *= 0.12 / top
        a._finish("Shards", bm, "cs_shard", smooth=False)


# ------------------------------------------------------------------ duffel bag
def bag_surface(x, deg, d=0.0):
    """Point on the slumped bag at x, deg round the section (0 = front -Y, 90 = top, 180 = back), d outward."""
    q = abs(x) / 1.6
    end = 1 - max(0.0, (q - 0.78) / 0.22) ** 2 * 0.2                       # rounded shoulders towards the ends
    w = 0.755 * end * (1 + 0.03 * math.cos(x * 2.3 + 0.5))
    h = 1.24 * end - 0.2 * math.exp(-((x - 0.15) / 0.75) ** 2)            # sags in the middle
    t = R(deg)
    c, s = math.cos(t), math.sin(t)
    fold = 0.028 * math.sin(x * 9 + 2.2 * math.sin(t * 2)) * max(0.0, s) ** 0.5 * abs(c) ** 0.5
    e = 0.62 if s < 0 else 0.86
    y = -(w + fold) * math.copysign(abs(c) ** e, c)
    z = h * (0.42 + (0.58 if s > 0 else 0.42) * math.copysign(abs(s) ** (0.5 if s < 0 else 0.9), s))
    n = Vector((0, -c / w, s / (h / 2))).normalized()
    p = Vector((x, y, max(0.0, z))) + n * d
    return p


def bag_normal(x, deg):
    return (bag_surface(x, deg, 0.1) - bag_surface(x, deg)).normalized()


def duffel(lib):
    with lib.asset("DuffelBagA", category=CAT, collision="Box",
                   notes="Half-empty canvas duffel, slumped in the middle: zip along the top, two webbing handles, "
                         "front pocket.") as a:
        xs = [-1.6 + 3.2 * i / 22 for i in range(23)]
        nseg = 20
        bm = bmesh.new()
        rings = [[bm.verts.new(bag_surface(x, 360 * k / nseg)) for k in range(nseg)] for x in xs]
        for A, B in zip(rings, rings[1:]):
            for k in range(nseg):
                bm.faces.new((A[k], A[(k + 1) % nseg], B[(k + 1) % nseg], B[k]))
        a._finish("Bag", bm, "cs_canvas", sharp=50)
        # end panels: slightly domed discs with a piped seam
        for s in (1, -1):
            bm = bmesh.new()
            pr = [bag_surface(s * 1.6, 360 * k / nseg) for k in range(nseg)]
            c = sum(pr, Vector()) / nseg
            prev = [bm.verts.new(p) for p in pr]
            for f, dx in ((0.7, 0.035), (0.35, 0.048)):
                cur = [bm.verts.new(c + (p - c) * f + Vector((s * dx, 0, 0))) for p in pr]
                for k in range(nseg):
                    bm.faces.new((prev[k], prev[(k + 1) % nseg], cur[(k + 1) % nseg], cur[k]))
                prev = cur
            bm.faces.new(prev)
            bm.normal_update()
            for f in bm.faces:
                if f.normal.x * s < 0:
                    f.normal_flip()
            a._finish(f"End{s}", bm, "cs_canvas_dk", recalc=False, sharp=50)
            pipe = [p + Vector((0, 0, max(0.0, 0.032 - p.z))) for p in pr]
            sd_rod(a, f"Pipe{s}", pipe + [pipe[0]], 0.032, "cs_web", n=5)
            # carry tab on the end
            ribbon(a, f"Tab{s}", [(s * 1.6, 0, 0.98), (s * 1.632, 0, 0.8), (s * 1.632, 0, 0.62), (s * 1.6, 0, 0.44)],
                   [(s, 0, 0)] * 4, 0.24, 0.035, "cs_web")
        # zip: dark tape on top with a bright chain and a puller
        zx = [-1.2 + 2.4 * i / 12 for i in range(13)]
        ribbon(a, "ZipTape", [bag_surface(x, 90, 0.008) for x in zx], [UP] * 13, 0.2, 0.03, "cs_web")
        ribbon(a, "ZipChain", [bag_surface(x, 90, 0.022) for x in zx], [UP] * 13, 0.05, 0.03, "steel_dk")
        p = bag_surface(0.95, 90, 0.04)
        a.rbox("Slider", p - Vector((0.06, 0.045, 0.02)), p + Vector((0.06, 0.045, 0.035)), "steel_dk", bev=0.015)
        a.rbox("Puller", p + Vector((0.02, -0.03, 0.0)), p + Vector((0.24, 0.03, 0.025)), "steel_dk", bev=0.01,
               rot=(0, R(6), R(24)))
        # front pocket: a second layer of canvas laid on the front face, with a flap line
        px = [-0.5 + i * 0.125 for i in range(9)]
        for role, d0, d1, d, sw in (("Pocket", -13, 30, 0.06, "cs_canvas"), ("Flap", 16, 38, 0.085, "cs_canvas_dk")):
            bm = bmesh.new()
            degs = [lerp(d0, d1, j / 4) for j in range(5)]
            g = [[bm.verts.new(bag_surface(x, t, d)) for t in degs] for x in px]
            for i in range(8):
                for j in range(4):
                    bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
            rim = ([(i, 0) for i in range(9)] + [(8, j) for j in range(1, 5)] + [(i, 4) for i in range(7, -1, -1)] +
                   [(0, j) for j in range(3, 0, -1)])
            back = [bm.verts.new(bag_surface(px[i], degs[j], -0.03)) for i, j in rim]
            for k in range(len(rim)):
                k2 = (k + 1) % len(rim)
                (i0, j0), (i1, j1) = rim[k], rim[k2]
                bm.faces.new((g[i1][j1], g[i0][j0], back[k], back[k2]))
            a._finish(role, bm, sw, recalc=False)
        # webbing: up each side at x = +-0.78, front handle flopped forward, back handle standing up
        hxs = 0.78
        for role, d0, dtop, mid, lift in (("Front", -40, 48, 74, 0.07), ("Back", 220, 122, 97, 0.39)):
            pts, nr = [], []
            up = [lerp(d0, dtop, i / 6) for i in range(7)]
            for dg in up:
                pts.append(bag_surface(-hxs, dg, 0.02))
                nr.append(bag_normal(-hxs, dg))
            for i in range(1, 12):
                f = i / 12
                b = math.sin(math.pi * f)
                x = -hxs * math.cos(math.pi * f)
                dg = lerp(dtop, mid, b ** 0.9)
                pts.append(bag_surface(x, dg, 0.02 + lift * b))
                nr.append(bag_normal(x, dg))
            for dg in reversed(up):
                pts.append(bag_surface(hxs, dg, 0.02))
                nr.append(bag_normal(hxs, dg))
            ribbon(a, "Strap" + role, pts, nr, 0.17, 0.04, "cs_web")


# ------------------------------------------------------------------ patrol car
class CruiserAsset(Asset):
    """Takes sedan()'s parts as they come: black paint, white doors, then the police kit before merging."""
    DOOR = (-4.9, 4.25, 1.62)

    def _finish(self, role, bm, swatch, *args, **kw):
        if swatch == "veh_paint":
            swatch = "cs_black"
            if role == "Body":
                y0, y1, z0 = self.DOOR
                for co, no in (((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0)), ((0, 0, z0), (0, 0, 1))):
                    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co,
                                           plane_no=no)
                bm.normal_update()
                self.bvh = BVHTree.FromBMesh(bm)
                doors = bm.copy()

                def door(f):
                    c = f.calc_center_median()
                    return y0 < c.y < y1 and c.z > z0 and abs(c.x) > 3.9
                bmesh.ops.delete(doors, geom=[f for f in doors.faces if not door(f)], context="FACES")
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if door(f)], context="FACES")
                super()._finish("Doors", doors, "cs_white", recalc=False)
                kw["recalc"] = False
        return super()._finish(role, bm, swatch, *args, **kw)

    def __exit__(self, et, ev, tb):
        if not et:
            police_kit(self)
        return super().__exit__(et, ev, tb)


class CruiserLib:
    """Stands in for Library inside sedan(): same scene and materials, CruiserAsset instead of Asset."""

    def __init__(self, lib):
        self.lib = lib

    def asset(self, name, category, collision="Box", notes=""):
        self.lib.asset(name + "Check", category)  # same name checks
        c = bpy.data.collections.get(name + "Check")
        bpy.data.collections.remove(c)
        a = CruiserAsset(self.lib, name, CAT, collision, notes)
        a.rec["pivot"] = "bottom"
        return a


def light_bar(a, c, w, d, h, tag=""):
    """Roof light bar: black base on two feet, red (-X) and blue (+X) lenses, clear centre. The lenses stay separate
    meshes (LightRed / LightBlue) so the game can flash them."""
    x, y, z = c
    hw = w / 2
    for s in (1, -1):
        a.rbox(f"BarFoot{tag}{s}", (x + s * hw * 0.62 - 0.18, y - d * 0.35, z - 0.16), (x + s * hw * 0.62 + 0.18, y + d * 0.35, z + 0.1),
               "blk_metal", bev=0.03)
    a.rbox("BarBase" + tag, (x - hw, y - d / 2, z + 0.06), (x + hw, y + d / 2, z + 0.22), "black", bev=0.05)
    for s, role, sw in ((-1, "LightRed", "cs_red"), (1, "LightBlue", "cs_blue")):
        x0, x1 = sorted((x + s * 0.62, x + s * (hw - 0.04)))
        a.rbox(role, (x0, y - d / 2 + 0.04, z + 0.2), (x1, y + d / 2 - 0.04, z + h), sw, bev=0.11, seg=2, keep=True)
        for k in (1, 2):      # dark dividers between the lamp modules
            xd = lerp(x + s * 0.62, x + s * hw, k / 3)
            a.rbox(f"BarRib{tag}{s}{k}", (xd - 0.03, y - d / 2 + 0.02, z + 0.2), (xd + 0.03, y + d / 2 - 0.02, z + h + 0.015),
                   "black", bev=0.015)
    a.rbox("BarMid" + tag, (x - 0.64, y - d / 2 + 0.05, z + 0.2), (x + 0.64, y + d / 2 - 0.05, z + h - 0.03), "veh_head",
           bev=0.08)


def police_kit(a):
    bvh = a.bvh
    light_bar(a, (0, 0.9, SD_ROOF(0.9) + 0.12), 5.6, 1.15, 0.62)
    # lettering: stacked on the front doors, POLICE on the boot bar, unit number on the rear quarters
    for fr in ("+X", "-X"):
        lettering(a, "TxtCity" + fr, "CITY", on_body(bvh, fr, -2.5, 3.42), 0.46, "cs_ink", res=2, inn=0.03, max_w=2.6,
                  squash=1.25)
        lettering(a, "TxtPolice" + fr, "POLICE", on_body(bvh, fr, -2.5, 2.6), 0.88, "cs_ink", res=2, inn=0.03,
                  max_w=3.9)
        for yd in (-4.86, -0.05, 4.25):   # sedan()'s own seams dip under the curved door skin: finer, a touch prouder
            conform(a, f"DoorSeam{fr}{yd}", strip((yd, 1.62), (yd, SD_TOP(yd) - 0.08), 0.055), fr, 0.022, 0.06, "black",
                    bvh, step=(0.8, 0.3))
        conform(a, "DoorStripe" + fr, strip((-4.8, 1.84), (4.18, 1.84), 0.16), fr, 0.012, 0.05, "cs_navy", bvh,
                step=(1.2, 0.3))
        lettering(a, "TxtUnit" + fr, "27", on_body(bvh, fr, 9.9, 3.05), 0.55, "cs_white", res=2, inn=0.03)
    lettering(a, "TxtBoot", "POLICE", on_body(bvh, "rear", 0, 4.02), 0.27, "cs_white", out=0.06, inn=0.0, squash=1.5)
    # push bar: two plates off the bumper, cross tubes and a wrap round the lamps' lower corner
    for s in (1, -1):
        side_prism(a, f"PushPlate{s}", [(-11.3, 1.35), (-12.05, 1.2), (-12.3, 1.45), (-12.3, 3.25), (-12.1, 3.5),
                                        (-11.95, 3.4), (-11.95, 1.95), (-11.3, 1.85)],
                   s * 1.25 - 0.09, s * 1.25 + 0.09, "blk_metal", bev=0.025)
        a.rbox(f"PushPad{s}", (s * 1.25 - 0.13, -12.4, 1.55), (s * 1.25 + 0.13, -12.24, 3.2), "rubber", bev=0.04)
        # wing hoops, back into the bumper corner
        sd_rod(a, f"PushWing{s}", [(s * 1.2, -12.12, 3.05), (s * 2.5, -12.02, 3.0), (s * 3.3, -11.72, 2.85),
                                   (s * 3.55, -11.55, 2.45), (s * 3.4, -11.62, 2.05), (s * 2.6, -11.98, 1.75), (s * 1.2, -12.12, 1.7)],
               0.085, "blk_metal", n=6)
        a.tube(f"PushStay{s}", (s * 3.5, -11.6, 2.45), (s * 3.45, -10.9, 2.4), 0.07, 0.07, "blk_metal", seg=6)
    for z in (1.75, 2.45, 3.1):
        a.tube(f"PushBar{z}", (-1.3, -12.12, z), (1.3, -12.12, z), 0.085, 0.085, "blk_metal", seg=8)
    # pillar spotlights and boot aerial
    for s in (1, -1):
        y, z = -4.75, SD_TOP(-4.75) + 0.62
        a.tube(f"SpotArm{s}", (s * 3.7, y + 0.1, z - 0.1), (s * 4.12, y - 0.12, z + 0.06), 0.06, 0.06, "chrome", seg=6)
        a.lathe(f"Spot{s}", [(0, -0.3), (0.16, -0.24), (0.27, 0.0), (0.27, 0.07), (0, 0.07)], "chrome", seg=12,
                loc=(s * 4.2, y - 0.22, z + 0.1), rot=(R(90), 0, 0))
        a.lathe(f"SpotLens{s}", [(0, 0), (0.22, 0), (0.2, 0.03), (0, 0.05)], "veh_head", seg=12,
                loc=(s * 4.2, y - 0.27, z + 0.1), rot=(R(90), 0, 0))
    zb = SD_TOP(8.6) + 0.1
    a.lathe("AerialBase", [(0, -0.05), (0.13, -0.05), (0.13, 0.05), (0.05, 0.13), (0, 0.13)], "black", seg=8,
            loc=(1.6, 8.6, zb))
    a.tube("Aerial", (1.6, 8.6, zb), (1.6, 8.95, zb + 2.3), 0.028, 0.018, "black", seg=5)


# ------------------------------------------------------------------ forensics van
def van_cab(a, prof, hw):
    """Cab: side profile extruded across, then narrowed above the belt line and at the nose; crisp small bevels."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((-hw, y, z)) for y, z in prof])
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(2 * hw, 0, 0), verts=[g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)])
    for co, no in (((0, 0, 5.55), (0, 0, 1)), ((0, -12.9, 0), (0, 1, 0))):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co, plane_no=no)
    for v in bm.verts:
        v.co.x *= lerp(1, 0.87, clamp((v.co.z - 5.55) / 3.45)) * lerp(1, 0.93, clamp((-12.9 - v.co.y) / 1.8))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
    bmesh.ops.bevel(bm, geom=sharp, offset=0.2, offset_type="OFFSET", segments=2, profile=0.5, affect="EDGES",
                    clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.normal_update()
    bvh = BVHTree.FromBMesh(bm)
    a._finish("Cab", bm, "cs_white")
    return bvh


def forensics_van(lib):
    with lib.asset("ForensicsVanA", category=CAT, collision="Box",
                   notes="Crime scene unit: cutaway cab with a 20-stud box body, navy stripe, FORENSICS on both sides "
                         "and the back. 10 wide over the mirrors, 30 long (Y), 11 tall. Separate meshes: "
                         "WheelFL/FR/RL/RR with Rim*, LightRed / LightBlue.") as a:
        Rw, ra, yf, yr = 1.7, 2.05, -11.6, 8.8
        W = "cs_white"
        cab = [(-5.9, 1.5), (-5.9, 9.0), (-9.0, 9.0), (-9.7, 8.6), (-12.0, 5.75), (-14.2, 5.0), (-14.7, 4.4),
               (-14.7, 1.5)] + arch(yf, Rw, ra, 1.5, n=10)
        bvh = van_cab(a, cab, 4.1)
        # box body with the rear arches cut in its skirt
        by0, by1, bz0, bz1, hb = -6.2, 14.2, 2.2, 10.2, 4.5
        prof = [(by1, bz0), (by1, bz1), (by0, bz1), (by0, bz0)] + arch(yr, Rw, ra, bz0, n=10)
        side_prism(a, "Box", prof, -hb, hb, W, bev=0.06)
        box(a, "Under", (-2.75, -14.2, 1.2), (2.75, 13.9, 3.9), "black", bev=0.0)
        # aluminium edge rails and corner posts of the box
        e = 0.05
        for s in (1, -1):
            x0, x1 = sorted((s * (hb - 0.25), s * (hb + e)))
            box(a, f"RailTop{s}", (x0, by0 - e, bz1 - 0.3), (x1, by1 + e, bz1 + e), "steel", bev=0.04)
            for k, (ya, yb) in enumerate(((by0 - e, yr - ra - 0.05), (yr + ra + 0.05, by1 + e))):
                box(a, f"RailLow{s}{k}", (x0, ya, bz0 - e), (x1, yb, bz0 + 0.28), "steel", bev=0.04)
            for k, (ya, yb) in enumerate(((by0 - e, by0 + 0.2), (by1 - 0.2, by1 + e))):
                box(a, f"Corner{s}{k}", (x0, ya, bz0), (x1, yb, bz1), "steel", bev=0.04)
        for k, (ya, yb) in enumerate(((by0 - e, by0 + 0.2), (by1 - 0.2, by1 + e))):
            box(a, f"RailEnd{k}", (-hb, ya, bz1 - 0.3), (hb, yb, bz1 + e), "steel", bev=0.04)
        # wheels, axles, arch trims
        for t, ay, xw, hw_ in (("F", yf, 3.45, 4.02), ("R", yr, 3.8, 4.44)):
            a.tube(f"Axle{t}", (-xw, ay, Rw), (xw, ay, Rw), 0.25, 0.25, "steel_dk", seg=8)
            for s, lr in ((1, "L"), (-1, "R")):
                wheel(a, t + lr, (s * xw, ay, Rw), Rw, 1.15, s, seg=20)
                xf = s * (xw + 0.575 - 0.22)
                for k in range(5):
                    ang = math.tau * k / 5
                    a.tube(f"Nut{t}{lr}{k}", (xf, ay + 0.5 * math.cos(ang), Rw + 0.5 * math.sin(ang)),
                           (xf + s * 0.1, ay + 0.5 * math.cos(ang), Rw + 0.5 * math.sin(ang)), 0.075, 0.075, "steel_dk", seg=5)
                pts = []
                for k in range(13):
                    q = R(-4 + 188 * k / 12)
                    y, z = ay + (ra + 0.03) * math.cos(q), Rw + (ra + 0.03) * math.sin(q)
                    k_ = lerp(1, 0.93, clamp((-12.9 - y) / 1.8)) if t == "F" else 1
                    pts.append((s * hw_ * k_, y, z))
                sd_rod(a, f"Arch{t}{lr}", pts, 0.13, "black", n=6)
                # dark inner wing: the arch roof seen past the tyre
                arc = [R(-4 + 188 * k / 12) for k in range(13)]
                hx = hw_ * (0.95 if t == "F" else 1) - 0.06
                ribbon(a, f"Liner{t}{lr}", [(s * (2.6 + hx) / 2, ay + (ra - 0.01) * math.cos(q), Rw + (ra - 0.01) * math.sin(q))
                                            for q in arc], [(0, math.cos(q), math.sin(q)) for q in arc], hx - 2.6, 0.05, "black")
        # ---- navy stripe: a broad band and a pin line, cab and box
        for s, fr in ((1, "+X"), (-1, "-X")):
            conform(a, f"BandCab{s}", [(-13.7, 3.95), (-6.3, 3.95), (-6.3, 4.85), (-13.2, 4.85)], fr, 0.02, 0.06,
                    "cs_navy", bvh, step=(1.0, 0.5))
            xs = sorted((s * (hb - 0.03), s * (hb + 0.02)))
            box(a, f"BandBox{s}", (xs[0], by0 + 0.2, 3.95), (xs[1], by1 - 0.2, 4.85), "cs_navy", bev=0.0)
            box(a, f"PinBox{s}", (xs[0], by0 + 0.2, 5.0), (xs[1], by1 - 0.2, 5.12), "cs_navy", bev=0.0)
            conform(a, f"PinCab{s}", strip((-13.0, 5.06), (-6.3, 5.06), 0.12), fr, 0.02, 0.06, "cs_navy", bvh,
                    step=(1.0, 0.5))
            side = on_plane((s * hb, 4.0, 7.75), (0, s, 0), UP)
            lettering(a, f"TxtMain{s}", "FORENSICS", side, 1.75, "cs_navy", res=2, max_w=13.5, squash=1.05)
            lettering(a, f"TxtSub{s}", "CRIME SCENE UNIT", on_plane((s * hb, 4.0, 5.95), (0, s, 0), UP), 0.62, "cs_ink",
                      res=1, max_w=11.0, squash=1.2)
            lettering(a, f"TxtDoor{s}", "CITY POLICE", on_body(bvh, fr, -7.9, 4.4), 0.46, W, out=0.035, inn=0.0,
                      max_w=2.75, res=1, squash=0.95)
            # equipment lockers in the skirt
            for k, (ya, yb) in enumerate(((-5.6, -1.9), (-1.6, 2.1), (2.4, 6.1))):
                xo = sorted((s * (hb - 0.03), s * (hb + 0.012)))
                box(a, f"LockGap{s}{k}", (xo[0], ya, 2.6), (xo[1], yb, 3.78), "black", bev=0.0)
                xo = sorted((s * (hb - 0.03), s * (hb + 0.045)))
                box(a, f"Lock{s}{k}", (xo[0], ya + 0.05, 2.65), (xo[1], yb - 0.05, 3.73), W, bev=0.02)
                xo = sorted((s * (hb + 0.03), s * (hb + 0.1)))
                box(a, f"LockGrip{s}{k}", (xo[0], (ya + yb) / 2 - 0.3, 3.32), (xo[1], (ya + yb) / 2 + 0.3, 3.5), "blk_metal", bev=0.0)
            for k, (y, z) in enumerate(((by0 + 0.55, 9.6), (4.0, 9.6), (by1 - 0.55, 9.6), (by1 - 0.55, 3.3))):
                xo = sorted((s * (hb - 0.03), s * (hb + 0.07)))
                box(a, f"Marker{s}{k}", (xo[0], y - 0.2, z - 0.08), (xo[1], y + 0.2, z + 0.08),
                    "veh_tail" if k > 1 else "veh_amber", bev=0.0)
            # ---- cab side: glass, door seams, handle, mirror, step
            conform(a, f"SideGlassRim{s}", grow([(-11.0, 6.0), (-6.65, 6.0), (-6.65, 8.35), (-9.5, 8.35)], 0.09), fr, 0.02,
                    0.08, "black", bvh, step=(1.1, 0.8))
            conform(a, f"SideGlass{s}", [(-11.0, 6.0), (-6.65, 6.0), (-6.65, 8.35), (-9.5, 8.35)], fr, 0.04, 0.08, "veh_glass",
                    bvh, step=(1.1, 0.8))
            conform(a, f"QuarterBar{s}", strip((-9.35, 5.95), (-9.35, 8.4), 0.16), fr, 0.06, 0.08, "black", bvh,
                    step=(0.4, 0.8))
            for y, zt in ((-9.42, 5.92), (-6.4, 8.55)):
                conform(a, f"DoorSeam{s}{y}", strip((y, 1.95), (y, zt), 0.055), fr, 0.03, 0.05, "black", bvh, step=(0.4, 0.8))
            conform(a, f"DoorSill{s}", strip((-9.42, 1.95), (-6.4, 1.95), 0.055), fr, 0.03, 0.05, "black", bvh,
                    step=(1.0, 0.4))
            conform(a, f"Handle{s}", rrect(-7.35, 5.3, -6.65, 5.52, 0.1, 2), fr, 0.1, 0.06, "black", bvh, step=0.4)
            x0, x1 = sorted((s * 3.3, s * 4.35))
            box(a, f"CabStep{s}", (x0, -9.3, 1.2), (x1, -6.5, 1.5), "blk_metal", bev=0.05)
            for zz in (6.35, 7.75):
                a.tube(f"MirArm{s}{zz}", (s * 3.7, -10.35, zz), (s * 4.72, -10.7, zz + 0.05), 0.06, 0.06, "black", seg=6)
            x0, x1 = sorted((s * 4.4, s * 5.0))
            a.rbox(f"MirHead{s}", (x0, -10.86, 6.1), (x1, -10.58, 8.0), "black", bev=0.1, seg=2)
            a.rbox(f"MirGlass{s}", (min(x0, x1) + 0.07, -10.62, 6.2), (max(x0, x1) - 0.07, -10.55, 7.9), "mirror", bev=0.02)
        # ---- nose
        screen = [(-3.45, 6.05), (3.45, 6.05), (3.12, 8.4), (-3.12, 8.4)]
        conform(a, "ScreenRim", grow(screen, 0.1), "front", 0.025, 0.1, "black", bvh, step=(1.2, 0.7))
        conform(a, "Screen", screen, "front", 0.05, 0.1, "veh_glass", bvh, step=(1.2, 0.7))
        wipers(a, (-12.0, 5.75), (-9.7, 8.6), (-2.7, 0.4), 2.3)
        gr = [(-1.95, 2.85), (1.95, 2.85), (2.1, 4.2), (-2.1, 4.2)]
        conform(a, "GrilleRim", grow(gr, 0.1), "front", 0.04, 0.1, "chrome", bvh, step=1.0)
        conform(a, "Grille", gr, "front", 0.07, 0.1, "black", bvh, step=1.0)
        for z in (3.15, 3.5, 3.85):
            conform(a, f"GrilleBar{z}", strip((-1.85, z), (1.85, z), 0.1), "front", 0.12, 0.1, "chrome", bvh, step=2.0)
        for s in (1, -1):
            lamp = [(s * u, v) for u, v in ((2.45, 3.1), (3.5, 3.2), (3.55, 4.15), (2.45, 4.1))]
            conform(a, f"HeadRim{s}", grow(lamp, 0.09), "front", 0.04, 0.1, "black", bvh, step=0.6)
            conform(a, f"Head{s}", lamp, "front", 0.09, 0.1, "veh_head", bvh, step=0.6)
            conform(a, f"Ind{s}", rrect(s * 3.0 - 0.5, 2.68, s * 3.0 + 0.5, 2.93, 0.08, 2), "front", 0.07, 0.1, "veh_amber",
                    bvh, step=0.5)
            conform(a, f"HoodSeam{s}", strip((s * 2.9, -14.0), (s * 3.3, -12.2), 0.05), "top", 0.016, 0.05, "black", bvh,
                    step=(0.4, 0.6))
        box(a, "BumperF", (-3.95, -14.97, 1.25), (3.95, -14.3, 2.5), "black", bev=0.14, seg=2)
        box(a, "PlateF", (-0.95, -15.0, 1.55), (0.95, -14.95, 2.1), "paint_w", bev=0.01)
        # ---- light bar on the cab roof, air-con and vent on the box roof
        light_bar(a, (0, -7.75, 9.1), 5.0, 1.05, 0.62)
        a.rbox("AcCurb", (-1.8, 0.0, 10.15), (1.8, 4.2, 10.32), "steel_dk", bev=0.03)
        a.rbox("AcUnit", (-1.7, 0.1, 10.28), (1.7, 4.1, 11.0), W, bev=0.16, seg=2)
        for k in range(4):
            a.rbox(f"AcSlot{k}", (-1.3, 0.07, 10.42 + k * 0.1), (1.3, 0.14, 10.46 + k * 0.1), "black")
        a.lathe("Vent", [(0, 0), (0.6, 0), (0.6, 0.18), (0.75, 0.2), (0.62, 0.42), (0, 0.5)], "plastic_g", seg=14,
                loc=(0, 9.5, 10.18))
        # ---- back: header, twin doors with windows and lock rods, lamps, step bumper
        yb = by1
        for s in (1, -1):
            x0, x1 = sorted((s * 0.03, s * 3.85))
            box(a, f"DoorBack{s}", (x0, yb - 0.05, 2.65), (x1, yb + 0.1, 9.15), W, bev=0.04)
            box(a, f"BandBack{s}", (x0 + 0.05, yb + 0.05, 3.95), (x1 - 0.05, yb + 0.12, 4.85), "cs_navy", bev=0.0)
            xa, xb = sorted((s * 0.85, s * 3.05))
            box(a, f"BackRim{s}", (xa - 0.1, yb + 0.05, 6.6), (xb + 0.1, yb + 0.14, 8.5), "black", bev=0.03)
            box(a, f"BackGlass{s}", (xa, yb + 0.1, 6.7), (xb, yb + 0.165, 8.4), "veh_glass", bev=0.02)
            a.tube(f"LockRod{s}", (s * 0.4, yb + 0.2, 2.7), (s * 0.4, yb + 0.2, 9.1), 0.055, 0.055, "steel", seg=6)
            for z in (2.95, 5.55, 8.85):
                box(a, f"RodClip{s}{z}", (s * 0.4 - 0.12, yb + 0.06, z - 0.1), (s * 0.4 + 0.12, yb + 0.27, z + 0.1), "steel_dk", bev=0.0)
            xa, xb = sorted((s * 0.36, s * 1.2))
            box(a, f"LockLever{s}", (xa, yb + 0.16, 5.45), (xb, yb + 0.28, 5.62), "steel_dk", bev=0.03)
            for z in (3.3, 5.4, 7.0, 8.8):
                xa, xb = sorted((s * 3.72, s * 4.1))
                box(a, f"Hinge{s}{z}", (xa, yb - 0.02, z - 0.14), (xb, yb + 0.17, z + 0.14), "steel", bev=0.0)
            box(a, f"TailBase{s}", (s * 4.18 - 0.24, yb, 2.65), (s * 4.18 + 0.24, yb + 0.12, 3.95 + 0.9), "black", bev=0.03)
            box(a, f"Tail{s}", (s * 4.18 - 0.18, yb + 0.06, 3.65), (s * 4.18 + 0.18, yb + 0.19, 4.78), "veh_tail", bev=0.04)
            box(a, f"TailInd{s}", (s * 4.18 - 0.18, yb + 0.06, 3.2), (s * 4.18 + 0.18, yb + 0.19, 3.6), "veh_amber", bev=0.04)
            box(a, f"TailRev{s}", (s * 4.18 - 0.18, yb + 0.06, 2.73), (s * 4.18 + 0.18, yb + 0.19, 3.15), "paint_w", bev=0.04)
        box(a, "DoorGap", (-0.05, yb - 0.02, 2.66), (0.05, yb + 0.05, 9.14), "black", bev=0.0)
        lettering(a, "TxtBack", "FORENSICS", on_plane((0, yb, 9.52), (-1, 0, 0), UP), 0.46, "cs_navy", res=1, squash=1.15)
        box(a, "BumperR", (-4.3, yb - 0.3, 1.3), (4.3, 14.97, 1.85), "blk_metal", bev=0.08)
        for k in range(7):
            box(a, f"Tread{k}", (-3.6 + k * 1.1, yb + 0.2, 1.82), (-3.0 + k * 1.1, 14.9, 1.88), "steel_dk", bev=0.0)
        for s in (1, -1):
            box(a, f"BumperArm{s}", (s * 2.2 - 0.25, 13.0, 1.3), (s * 2.2 + 0.25, yb, 2.3), "black", bev=0.03)
        box(a, "PlateR", (-0.95, 14.93, 1.34), (0.95, 15.0, 1.8), "paint_w", bev=0.0)


if __name__ == "__main__":
    lib = Library("gen_crime_scene")
    tape_span(lib)
    tape_wrap(lib)
    sawhorse(lib)
    for i in range(1, 10):
        marker(lib, i)
    chalk(lib)
    broken_glass(lib)
    duffel(lib)
    sedan(CruiserLib(lib), "PoliceCruiserA",
          "Fictional CITY POLICE patrol car: SedanA's body in black with white doors, light bar, push bar, spotlights. "
          "9.0 wide (10.6 over the mirrors), front = -Y. Separate meshes: Tyre/Rim/Disc + FL FR RL RR, Blinker1 / "
          "Blinker-1, LightRed / LightBlue (flash them).")
    forensics_van(lib)
    lib.finish()
