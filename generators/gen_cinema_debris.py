"""Big Boy Movies: van-crash debris (the work van broke through the auditorium's brick back wall).

Sizes from the theater measured in Studio (theater_dims.md): rubble chunks ~1.4 long, plaster flakes ~0.5 x 0.9,
screen scraps 1.65 x 0.62, dust piles 2.64 x 2.11 x 0.7. Front = -Y, 1 unit = 1 stud, pivot bottom centre.

Brief: seen from first person on the auditorium floor, picked up one at a time. Every pickup piece is one small,
lean asset (<= 300 tris) that sits flat on the floor:
- CinemaRubbleS / M / M2 / L: broken real-scale bricks (0.7 x 0.34 x 0.23) still mortared together, chipped corners
  and slanted fracture ends (convex hulls, so faces stay flat and crisp). Two brick tones so piles don't look copied.
- CinemaPlasterFlake / 2: broken plaster, painted face up, rough grey core below, paint chipped back from the edge.
- CinemaScreenScrap / 2: torn white screen fabric, ragged edges, curled, 0.025 thick (closed shell, no planes).
- CinemaDustPile / Small: one soft mound mesh each, <Asset>_CleanDust (vacuum target).
- CinemaRubbleHeap: static set dressing at the hole: a dust/mortar mound with bricks and plaster bedded into it.
"""

import math
import os
import random
import sys

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "cin_brick2": ("9C5843", 0.85, 0.0, "SmoothPlastic", 0),        # second brick tone (wall brick = "brick")
    "cin_plaster_paint": ("9FAAB5", 0.7, 0.0, "SmoothPlastic", 0),  # blue-grey painted plaster face
    "cin_plaster_raw": ("A9A49A", 0.95, 0.0, "SmoothPlastic", 0),   # rough grey plaster core / back
    "cin_screen": ("F2F1EC", 0.8, 0.0, "SmoothPlastic", 0),         # projection screen fabric
    "cin_dust": ("9E998F", 0.95, 0.0, "SmoothPlastic", 0),          # brick / plaster dust
})

BL, BW, BH, J = 0.70, 0.34, 0.23, 0.05   # brick length, width, height; mortar joint


# ------------------------------------------------------------------ helpers
def hull(a, role, pts, swatch, keep=False):
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.dissolve_limit(bm, angle_limit=R(1), verts=bm.verts[:], edges=bm.edges[:])
    return a._finish(role, bm, swatch, keep=keep)


def brick(a, role, x0, x1, z0, swatch, rng, y0=-BW / 2, chips=2, cut=None, M=None, bev=0.035, h=BH):
    """Chamfered brick from x0..x1 (y0..y0+BW, z0..z0+h) as a convex hull. chips = number of top corners knocked
    off (big chamfers); cut = "+x" / "-x" makes that end a slanted fracture face. M places it (heap)."""
    lo, hi = Vector((x0, y0, z0)), Vector((x1, y0 + BW, z0 + h))
    corners = [(sx, sy, sz) for sx in (0, 1) for sy in (0, 1) for sz in (0, 1)]
    tops = [c for c in corners if c[2] == 1]
    chipped = set(rng.sample(tops, min(chips, 4)))
    pts = []
    for c in corners:
        p = Vector([hi[i] if c[i] else lo[i] for i in range(3)])
        if cut and ((cut == "+x" and c[0]) or (cut == "-x" and not c[0])):
            # fracture: top of the end breaks back further than the bottom, one side more than the other
            k = (0.04 + 0.09 * c[2] + 0.04 * c[1]) * rng.uniform(0.8, 1.2)
            p.x += -k if c[0] else k
        d = [rng.uniform(0.05, 0.11) if c in chipped else bev for _ in range(3)]
        sgn = [-1 if c[i] else 1 for i in range(3)]
        for i in range(3):
            q = p.copy()
            q[i] += sgn[i] * d[i]
            for j in range(2):          # tiny jitter on the side faces only (keeps the bottom flat)
                k2 = (i + 1 + j) % 3
                if k2 != 2:
                    q[k2] += rng.uniform(-0.006, 0.006)
            pts.append(q)
    if M is not None:
        pts = [M @ p for p in pts]
    return hull(a, role, pts, swatch)


def mortar(a, role, lo, hi, rng, M=None, swatch="mortar"):
    """Mortar joint / crust: a slightly irregular slab (8-point hull)."""
    pts = []
    for sx in (0, 1):
        for sy in (0, 1):
            for sz in (0, 1):
                p = Vector((hi[0] if sx else lo[0], hi[1] if sy else lo[1], hi[2] if sz else lo[2]))
                p.x += rng.uniform(-0.02, 0.02)
                p.y += rng.uniform(-0.015, 0.015)
                pts.append(p)
    if M is not None:
        pts = [M @ p for p in pts]
    return hull(a, role, pts, swatch)


def plate(a, role, outline, z0, z1, swatch, bev=0.012, M=None, top_scale=1.0):
    """Extruded irregular outline (concave is fine): bottom at z0, top at z1 (top ring scaled by top_scale)."""
    bm = bmesh.new()
    n = len(outline)
    cx = sum(p[0] for p in outline) / n
    cy = sum(p[1] for p in outline) / n
    b = [bm.verts.new((x, y, z0)) for x, y in outline]
    t = [bm.verts.new((cx + (x - cx) * top_scale, cy + (y - cy) * top_scale, z1)) for x, y in outline]
    bm.faces.new(list(reversed(b)))
    bm.faces.new(t)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((b[i], b[j], t[j], t[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev:
        top_edges = [e for e in bm.edges if all(v.co.z > z1 - 1e-4 for v in e.verts)]
        bmesh.ops.bevel(bm, geom=top_edges, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    if M is not None:
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return a._finish(role, bm, swatch)


def ragged(rx, ry, n, rng, jag=0.18, cx=0.0, cy=0.0):
    """Broken-edge outline: ellipse rx x ry, every other point pulled in (jagged, concave)."""
    out = []
    sp = rng.uniform(0, math.tau)
    for i in range(n):
        t = sp + math.tau * i / n
        k = rng.uniform(0.86, 1.0) * (1 - jag * rng.uniform(0.3, 1.0) if rng.random() < 0.4 else 1)
        out.append((cx + math.cos(t) * rx * k, cy + math.sin(t) * ry * k))
    return out


def mound(a, role, rx, ry, H, swatch, seed, na=18, nr=5, lumps=(), keep=False, rim=0.03, power=1.4, soft=False):
    """Soft mound: polar grid, wobbly outline, low skirt (rim) and a flat bottom. lumps = (x, y, r, h)."""
    rng = random.Random(seed)
    wob = [rng.uniform(0.88, 1.06) for _ in range(na)]
    wob = [(wob[i - 1] + 2 * wob[i] + wob[(i + 1) % na]) / 4 for i in range(na)]
    bm = bmesh.new()

    def height(x, y, t):
        if soft:   # swept dust: rounded dome, no pointed tip
            z = rim + (H - rim) * max(0.0, 1 - t * t) ** 1.1
        else:
            z = rim + (H - rim) * max(0.0, 1 - t * t) ** power
        for lx, ly, lr, lh in lumps:
            d2 = ((x - lx) ** 2 + (y - ly) ** 2) / (lr * lr)
            z += lh * math.exp(-2.5 * d2) * min(1.0, (1 - t) * 4)
        return z

    rings = []
    for k in range(1, nr + 1):
        t = k / nr
        ring = []
        for i in range(na):
            ang = math.tau * i / na + (0.5 * math.tau / na if k % 2 else 0)
            w = wob[i] if k == nr else 1 + (wob[i] - 1) * t
            x, y = math.cos(ang) * rx * t * w, math.sin(ang) * ry * t * w
            z = height(x, y, t) + (rng.uniform(-0.012, 0.012) * H if k < nr else 0)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    top = bm.verts.new((0, 0, height(0, 0, 0)))
    r0 = rings[0]
    for i in range(na):
        bm.faces.new((top, r0[i], r0[(i + 1) % na]))
    for k in range(nr - 1):
        A, B = rings[k], rings[k + 1]
        for i in range(na):
            i2 = (i + 1) % na
            bm.faces.new((A[i], B[i], B[i2]))
            bm.faces.new((A[i], B[i2], A[i2]))
    outer = rings[-1]
    bot = [bm.verts.new((v.co.x, v.co.y, 0.0)) for v in outer]
    for i in range(na):
        i2 = (i + 1) % na
        bm.faces.new((outer[i], bot[i], bot[i2], outer[i2]))
    bm.faces.new(list(reversed(bot)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = a._finish(role, bm, swatch, keep=keep, sharp=None)
    return ob, height


def pickup(kind):
    return f"trash pickup item (TrashType = {kind}). "


# ------------------------------------------------------------------ rubble
def rubble_s(lib, name="CinemaRubbleS"):
    with lib.asset(name, category="Debris", collision="Box",
                   notes=pickup("Rubble") + "One broken brick with its mortar head joint and a crust of bed mortar "
                         "on top, chipped corners, fracture at +X. Sits flat, pivot bottom centre.") as a:
        rng = random.Random(11)
        brick(a, "Brick", -0.36, 0.40, 0.0, "brick", rng, chips=2, cut="+x")
        mortar(a, "HeadJoint", (-0.42, -BW / 2 + 0.03, 0.0), (-0.34, BW / 2 - 0.04, BH - 0.01), rng)
        mortar(a, "Crust", (-0.30, -BW / 2 + 0.05, BH - 0.02), (0.08, BW / 2 - 0.03, BH + 0.025), rng)


def rubble_m(lib, name="CinemaRubbleM"):
    with lib.asset(name, category="Debris", collision="Box",
                   notes=pickup("Rubble") + "Two bricks end to end, still mortared, a broken half brick bedded on "
                         "top over the joint. Sits flat, pivot bottom centre.") as a:
        rng = random.Random(23)
        x0 = -(2 * BL + J) / 2
        brick(a, "BrickA", x0, x0 + BL, 0.0, "brick", rng, chips=1)
        brick(a, "BrickB", x0 + BL + J, x0 + 2 * BL + J, 0.0, "cin_brick2", rng, chips=2, cut="+x")
        mortar(a, "Head", (x0 + BL - 0.02, -BW / 2 + 0.025, 0.0), (x0 + BL + J + 0.02, BW / 2 - 0.025, BH - 0.005), rng)
        mortar(a, "Bed", (x0 + 0.3, -BW / 2 + 0.035, BH - 0.02), (x0 + BL + J + 0.36, BW / 2 - 0.035, BH + J + 0.01), rng)
        brick(a, "BrickTop", x0 + 0.38, x0 + 0.38 + 0.52, BH + J, "brick", rng, chips=2, cut="-x")


def rubble_m2(lib, name="CinemaRubbleM2"):
    with lib.asset(name, category="Debris", collision="Box",
                   notes=pickup("Rubble") + "Shape variant of CinemaRubbleM: a stretcher-bond corner of wall, two "
                         "courses (one full brick + one broken brick below, one full brick + a broken end above). "
                         "Sits flat, pivot bottom centre.") as a:
        rng = random.Random(37)
        x0 = -0.7
        brick(a, "BrickA", x0, x0 + BL, 0.0, "cin_brick2", rng, chips=1, cut="-x")
        brick(a, "BrickB", x0 + BL + J, x0 + BL + J + 0.48, 0.0, "brick", rng, chips=2, cut="+x")
        mortar(a, "Head", (x0 + BL - 0.02, -BW / 2 + 0.03, 0.0), (x0 + BL + J + 0.02, BW / 2 - 0.03, BH - 0.005), rng)
        mortar(a, "Bed", (x0 + 0.3, -BW / 2 + 0.035, BH - 0.02), (x0 + 1.15, BW / 2 - 0.035, BH + J + 0.01), rng)
        xt = x0 + 0.33
        brick(a, "BrickC", xt, xt + BL, BH + J, "brick", rng, chips=2, y0=-BW / 2 + 0.02)
        brick(a, "BrickD", xt + BL + J, xt + BL + J + 0.36, BH + J, "cin_brick2", rng, chips=1, cut="+x",
              y0=-BW / 2 + 0.02)
        mortar(a, "Head2", (xt + BL - 0.02, -BW / 2 + 0.05, BH + J), (xt + BL + J + 0.02, BW / 2 - 0.02, 2 * BH + J - 0.005),
               rng)


def rubble_l(lib, name="CinemaRubbleL"):
    with lib.asset(name, category="Debris", collision="Box",
                   notes=pickup("Rubble") + "Three bricks in a mortared row with a broken brick bedded on top; "
                         "fracture faces at both ends. Sits flat, pivot bottom centre.") as a:
        rng = random.Random(53)
        x0 = -(3 * BL + 2 * J) / 2
        sw = ("brick", "cin_brick2", "brick")
        for i in range(3):
            xa = x0 + i * (BL + J)
            cut = "+x" if i == 2 else None
            brick(a, f"Brick{i}", xa, xa + BL, 0.0, sw[i], rng, chips=1 + (i % 2), cut=cut)
            if i < 2:
                mortar(a, f"Head{i}", (xa + BL - 0.02, -BW / 2 + 0.025, 0.0),
                       (xa + BL + J + 0.02, BW / 2 - 0.025, BH - 0.005), rng)
        mortar(a, "Bed", (x0 + BL * 0.65, -BW / 2 + 0.035, BH - 0.02), (x0 + 2 * BL + J + 0.2, BW / 2 - 0.035,
                                                                      BH + J + 0.01), rng)
        xt = x0 + BL * 0.75
        brick(a, "BrickTop", xt, xt + 0.6, BH + J, "cin_brick2", rng, chips=2, cut="+x")


# ------------------------------------------------------------------ plaster
def plaster(lib, name, seed, rx, ry, core, paint_k, n, notes):
    with lib.asset(name, category="Debris", collision="Box", notes=pickup("Plaster") + notes) as a:
        rng = random.Random(seed)
        out = ragged(rx, ry, n, rng, jag=0.32)
        plate(a, "Core", out, 0.0, core, "cin_plaster_raw", bev=0.015, top_scale=0.97)
        # paint skin: same outline pulled in unevenly (paint flaked back from the broken edge)
        ks = [paint_k * rng.uniform(0.86, 1.0) if rng.random() < 0.4 else 0.95 for _ in out]
        inner = [(x * k, y * k) for (x, y), k in zip(out, ks)]
        plate(a, "Paint", inner, core - 0.01, core + 0.025, "cin_plaster_paint", bev=0.008)


# ------------------------------------------------------------------ screen fabric
def screen_scrap(lib, name, seed, L=1.65, W=0.62, taper=0.0, curl=0.10, roll=0.07, fold=0.0, notes=""):
    with lib.asset(name, category="Debris", collision="Box", notes=pickup("ScreenScrap") + notes) as a:
        rng = random.Random(seed)
        nx, ny, T = 10, 4, 0.025
        bm = bmesh.new()
        top, bot = {}, {}
        for i in range(nx + 1):
            u = i / nx
            hw = W / 2 * (1 - taper * u)
            for j in range(ny + 1):
                v = j / ny
                x = -L / 2 + L * u
                y = -hw + 2 * hw * v
                edge_x = i in (0, nx)
                edge_y = j in (0, ny)
                if edge_x:      # torn ends: ragged
                    x += rng.uniform(-0.09, 0.06) * (1 if i else -1)
                if edge_y:      # torn sides: small zig-zag
                    y += (0.035 if (i % 2) else -0.01) * (1 if j else -1) + rng.uniform(-0.015, 0.015)
                s = 2 * u - 1
                z = curl * s * s + roll * v ** 3 + fold * max(0.0, u - 0.6) / 0.4 + rng.uniform(0, 0.006)
                top[i, j] = bm.verts.new((x, y, z + T))
                bot[i, j] = bm.verts.new((x, y, z))
        for i in range(nx):
            for j in range(ny):
                bm.faces.new((top[i, j], top[i + 1, j], top[i + 1, j + 1], top[i, j + 1]))
                bm.faces.new((bot[i, j], bot[i, j + 1], bot[i + 1, j + 1], bot[i + 1, j]))
        ring = ([(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)]
                + [(0, j) for j in range(ny, 0, -1)])
        for k in range(len(ring)):
            p, q = ring[k], ring[(k + 1) % len(ring)]
            bm.faces.new((top[p], bot[p], bot[q], top[q]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        a._finish("Fabric", bm, "cin_screen", sharp=60)


# ------------------------------------------------------------------ dust
def dust(lib, name, rx, ry, H, seed, lumps, notes):
    with lib.asset(name, category="Debris", collision="Box", notes=notes) as a:
        mound(a, "CleanDust", rx, ry, H, "cin_dust", seed, na=16, nr=6, lumps=lumps, soft=True)


# ------------------------------------------------------------------ heap
def heap(lib, name="CinemaRubbleHeap"):
    with lib.asset(name, category="Debris", collision="Box",
                   notes="Static set dressing at the hole in the auditorium back wall (NOT a pickup, NOT vacuumable): "
                         "a dust and mortar mound with bricks, broken bricks and plaster bedded into it. Pivot bottom "
                         "centre; the long side (X) goes along the wall, front (-Y) faces into the auditorium.") as a:
        rng = random.Random(77)
        RX, RY, H = 1.9, 1.4, 1.2
        _, hf = mound(a, "Mound", RX, RY, H, "mortar", 5, na=20, nr=5,
                      lumps=((0.6, 0.3, 0.6, 0.18), (-0.7, -0.2, 0.7, 0.12)))

        def surf(x, y):
            t = math.sqrt((x / RX) ** 2 + (y / RY) ** 2)
            return hf(x, y, t)

        placed = []
        tries = 0
        while len(placed) < 17 and tries < 600:
            tries += 1
            t = math.sqrt(rng.uniform(0.0, 0.66))
            ang = rng.uniform(0, math.tau)
            x, y = math.cos(ang) * RX * t, math.sin(ang) * RY * t
            if any((x - px) ** 2 + (y - py) ** 2 < 0.3 for px, py in placed):
                continue
            placed.append((x, y))
        for k, (x, y) in enumerate(placed):
            e = 0.04
            z = surf(x, y)
            n = Vector((-(surf(x + e, y) - surf(x - e, y)) / (2 * e), -(surf(x, y + e) - surf(x, y - e)) / (2 * e), 1))
            n.normalize()
            q = Vector((0, 0, 1)).rotation_difference(n)
            yaw = rng.uniform(0, math.tau)
            tilt = rng.uniform(-0.25, 0.25)
            M = (Matrix.Translation((x, y, z - 0.09)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(yaw, 4, "Z")
                 @ Matrix.Rotation(tilt, 4, "X"))
            if k % 5 == 4:   # plaster flake instead of a brick (bedded shallower so the painted face shows)
                M = Matrix.Translation((0, 0, 0.06)) @ M
                out = ragged(0.34, 0.25, 10, rng, jag=0.3)
                plate(a, f"Flake{k}", out, 0.0, 0.09, "cin_plaster_raw", M=M, top_scale=0.97)
                inner = [(px * 0.85, py * 0.85) for px, py in out]
                plate(a, f"FlakePaint{k}", inner, 0.08, 0.11, "cin_plaster_paint", M=M, bev=0.008)
                continue
            Lb = BL if k % 3 else rng.uniform(0.4, 0.55)
            sw = "brick" if k % 2 else "cin_brick2"
            brick(a, f"Brick{k}", -Lb / 2, Lb / 2, 0.0, sw, rng, chips=rng.randint(1, 3),
                  cut=None if k % 3 else "+x", M=M)
        # two bricks still mortared together, leaning on the low front slope
        x, y = 0.35, -RY * 0.55
        z = surf(x, y)
        M = Matrix.Translation((x, y, z - 0.12)) @ Matrix.Rotation(R(-22), 4, "X") @ Matrix.Rotation(R(15), 4, "Z")
        brick(a, "PairA", -BL - J / 2, -J / 2, 0.0, "brick", rng, chips=1, cut="-x", M=M)
        brick(a, "PairB", J / 2, BL + J / 2, 0.0, "cin_brick2", rng, chips=2, M=M)
        mortar(a, "PairJoint", (-J / 2 - 0.02, -BW / 2 + 0.03, 0.0), (J / 2 + 0.02, BW / 2 - 0.03, BH - 0.03), rng, M=M)


if __name__ == "__main__":
    lib = Library("gen_cinema_debris")
    rubble_s(lib)
    rubble_m(lib)
    rubble_m2(lib)
    rubble_l(lib)
    plaster(lib, "CinemaPlasterFlake", 101, 0.29, 0.5, 0.09, 0.86, 14,
            "Broken plaster, ~0.5 x 0.9: painted blue-grey face up, rough grey core and back, paint flaked back from "
            "the broken edge. Sits flat, pivot bottom centre.")
    plaster(lib, "CinemaPlasterFlake2", 202, 0.36, 0.38, 0.12, 0.78, 12,
            "Variant: chunkier, rounder broken plaster piece (~0.65 x 0.7), more paint missing. Sits flat, pivot bottom "
            "centre.")
    screen_scrap(lib, "CinemaScreenScrap", 7, W=0.56,
                 notes="Torn strip of white projection-screen fabric, 1.65 x 0.62, 0.025 thick (closed shell), ragged "
                       "ends, both ends curl up and one long edge rolls. Pivot bottom centre (lowest point of the "
                       "fabric).")
    screen_scrap(lib, "CinemaScreenScrap2", 9, L=1.5, W=0.66, taper=0.55, curl=0.05, roll=0.0, fold=0.16,
                 notes="Variant: tapered tear (wide end -X, narrow end +X) with the narrow end lifted in a soft fold. "
                       "0.025 thick. Pivot bottom centre.")
    dust(lib, "CinemaDustPile", 1.38, 1.1, 0.7, 3, ((0.35, 0.2, 0.5, 0.06), (-0.45, -0.25, 0.4, 0.05)),
         "Brick and plaster dust mound, 2.64 x 2.11 x 0.7. VACUUM target (not a pickup): the whole mesh is "
         "CinemaDustPile_CleanDust. Pivot bottom centre.")
    dust(lib, "CinemaDustPileSmall", 0.74, 0.58, 0.35, 4, ((0.15, -0.1, 0.3, 0.03),),
         "Small dust mound, 1.4 x 1.1 x 0.35. VACUUM target (not a pickup): the whole mesh is "
         "CinemaDustPileSmall_CleanDust. Pivot bottom centre.")
    heap(lib)
    lib.finish()
