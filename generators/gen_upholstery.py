"""F4 upholstery: sofas, sectional, loveseat, armchair, bean bag, throw pillow (ASSET_LIB.md 4.1).

Every cushion the player steam-cleans is its own mesh named <Asset>_Clean<Part> (never merged), matching the
CA_Steam_* parts of the old Suburban House furniture (reference/suburban-house/HouseFurniture.py, sofa() / beanbag()).

Brief - shared upholstery style (style A, clean realistic)
- Seen from standing height across a living room; players walk up and steam the cushions, so seat and back
  cushions get the detail: crowned tops, rounded boxed edges, a welt (piping) round the show face, a slight
  outward belly on the boxing and a back-weighted crown (the front, where people sit, is a little lower).
- Frame: plinth/deck on short tapered wood legs, track arms with a slight top flare and a piped front panel,
  a rounded back rail. Back cushions lean back 8 degrees and stand 0.25 above the back rail (as in the old
  house, where backs rose above the frame).
- Sizes follow the old house sofa(): arm 0.85, seat width 3.2 (sofa) / 2.9 (loveseat) / 2.7 (armchair),
  depth 3.5; seat top ~1.8, arms 2.35, back rail 2.85, back cushions ~3.1.
- Silhouette: long low seat boxed in by two arms, a row of pillowy back cushions above a lower back rail.
- Joins: legs sink into the plinth, arms and back rail overlap the plinth, seat cushions sink into the deck
  and touch each other, back cushions sink into the seat cushions and the back rail.
- Facing -Y. Seat/back numbering follows the old house: Seat1 is at +X (the viewer's right when facing the
  front), so the sectional chaise (old Seat1) is on +X.
- Budget: upholstery <= 6000 tris per asset; pillow and bean bag far less.

Brief - BeanBagA: 2.5 x 2.6 x 1.9 teardrop sack, low seat dip in front, backrest hump at the back, soft
  vertical folds round the base, flat on the floor. Not steam-cleaned in the old house (no Clean part).
Brief - ThrowPillowA: 1.3 W x 0.4 D x 1.1 H upright square pillow: thick centre tapering to a piped seam,
  bowed-in sides, pointed corners, a small dent in the top edge.
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R  # noqa: E402


# ------------------------------------------------------------------ soft box (cushions, arms, rails)
def _axis(H, r, n_mid, band):
    """Grid coordinates along one axis: rounding band rows at tan-spaced offsets so the rounded edge gets
    evenly spaced angles, plus n_mid even rows across the flat middle."""
    inner = H - r
    offs = [math.tan(R(90 / (2 * band) * k)) * r for k in range(1, band)]
    left = [-H] + [-(inner + o) for o in reversed(offs)] + [-inner]
    mid = [-inner + 2 * inner * k / n_mid for k in range(1, n_mid)]
    right = [-c for c in reversed(left)]
    return left + mid + right


def soft_box(size, r, n=(4, 3, 1), band=2, crown=0.0, crown_back=0.0, sag=0.0, bulge=0.0, flare=0.0,
             flare_axis=2, pipe=0.0, pipe_pts=(6, 5), pipe_sides=5, bottom_crown=0.3):
    """Closed rounded box centred on the origin, size=(w, d, h), edge radius r. Deforms after rounding:
    crown = dome on the +Z face (bottom_crown x that on -Z), sag lowers the crown towards -Y (sat-on front),
    bulge = boxing bellies out at mid height, flare widens X towards the + end of flare_axis.
    pipe > 0 adds a welt (tube of that radius) round the +Z face, on the rounded edge."""
    hx, hy, hz = (s / 2 for s in size)
    r = min(r, 0.95 * min(hx, hy, hz))
    xs, ys, zs = _axis(hx, r, n[0], band), _axis(hy, r, n[1], band), _axis(hz, r, n[2], band)
    h = Vector((hx, hy, hz))
    inner = h - Vector((r, r, r))

    def deform(p):
        u, v, w = (max(-1.0, min(1.0, p[i] / h[i])) for i in range(3))
        fu, fv, fw = 1 - u * u, 1 - v * v, 1 - w * w
        top = (w + 1) / 2
        lift = crown * (1 - sag * (1 - v) / 2) * fu * fv
        q = p.copy()
        q.z += lift * top - bottom_crown * lift * (1 - top)
        q.x += bulge * u * fw * (0.4 + 0.6 * fv)
        q.y += bulge * v * fw * (0.4 + 0.6 * fu)
        if flare:
            t = (max(-1.0, min(1.0, p[flare_axis] / h[flare_axis])) + 1) / 2
            q.x += flare * u * t * t
        return q

    bm = bmesh.new()
    V = {}
    nx, ny, nz = len(xs), len(ys), len(zs)

    def vert(i, j, k):
        key = (i, j, k)
        if key not in V:
            q = Vector((xs[i], ys[j], zs[k]))
            c = Vector([max(-inner[a], min(inner[a], q[a])) for a in range(3)])
            d = q - c
            p = c + d.normalized() * r if d.length > 1e-9 else q
            V[key] = bm.verts.new(deform(p))
        return V[key]

    for k in (0, nz - 1):
        for i in range(nx - 1):
            for j in range(ny - 1):
                bm.faces.new((vert(i, j, k), vert(i + 1, j, k), vert(i + 1, j + 1, k), vert(i, j + 1, k)))
    for i in (0, nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                bm.faces.new((vert(i, j, k), vert(i, j + 1, k), vert(i, j + 1, k + 1), vert(i, j, k + 1)))
    for j in (0, ny - 1):
        for i in range(nx - 1):
            for k in range(nz - 1):
                bm.faces.new((vert(i, j, k), vert(i + 1, j, k), vert(i + 1, j, k + 1), vert(i, j, k + 1)))

    nbody = len(bm.verts)
    if pipe:
        # welt path: the 45-degree line of the top rounded edge, pushed out so the tube shows ~1/3 proud
        s45 = math.sqrt(0.5)
        rr = r + pipe * 0.25
        pts, nrm = [], []
        corners = ((inner.x, inner.y, 0), (-inner.x, inner.y, 90), (-inner.x, -inner.y, 180),
                   (inner.x, -inner.y, 270))
        arc = 2
        for ci, (cx, cy, a0) in enumerate(corners):
            for s in range(arc + 1):
                a = R(a0 + 90 * s / arc)
                d = Vector((math.cos(a) * s45, math.sin(a) * s45, s45))
                pts.append(Vector((cx, cy, inner.z)) + d * rr)
                nrm.append(d)
            # straight run to the next corner
            nx2, ny2, a1 = corners[(ci + 1) % 4]
            a = R(a0 + 90)
            d = Vector((math.cos(a) * s45, math.sin(a) * s45, s45))
            p0 = Vector((cx, cy, inner.z)) + d * rr
            p1 = Vector((nx2, ny2, inner.z)) + d * rr
            m = pipe_pts[0] if ci % 2 == 0 else pipe_pts[1]  # along X runs on even corners, Y on odd
            for s in range(1, m):
                pts.append(p0.lerp(p1, s / m))
                nrm.append(d)
        pts = [deform(p) for p in pts]
        N = len(pts)
        rings = []
        for i in range(N):
            T = (pts[(i + 1) % N] - pts[i - 1]).normalized()
            Nn = (nrm[i] - T * nrm[i].dot(T)).normalized()
            B = T.cross(Nn)
            rings.append([bm.verts.new(pts[i] + pipe * (math.cos(t) * Nn + math.sin(t) * B))
                          for t in (math.tau * s / pipe_sides for s in range(pipe_sides))])
        for i in range(N):
            a, b = rings[i], rings[(i + 1) % N]
            for s in range(pipe_sides):
                s2 = (s + 1) % pipe_sides
                bm.faces.new((a[s], a[s2], b[s2], b[s]))
    return bm, nbody


def unsharp_from(ob, first):
    """Welt tubes have few sides (72 deg apart), which the 35-degree rule would flat-shade into a hard frame:
    smooth every edge from vertex index `first` on (the tube), keeping the body's crisp edges."""
    att = ob.data.attributes.get("sharp_edge")
    if att:
        for e in ob.data.edges:
            if e.vertices[0] >= first:
                att.data[e.index].value = False


def put(a, role, built, swatch, center, rot=(0, 0, 0), keep=False):
    bm, nbody = built
    ob = a._finish(role, bm, swatch, loc=Vector(center), rot=rot, keep=keep)
    unsharp_from(ob, nbody)
    return ob


# ------------------------------------------------------------------ sofa family
Z_LEG, Z_DECK, ARM_TOP, BACK_TOP = 0.36, 1.0, 2.35, 2.85
SEAT_Z0, SEAT_Z1 = 0.95, 1.78
BACK_H, BACK_T, BACK_TILT = 1.3, 0.78, 8


def sofa(lib, name, n, seat_w=3.2, depth=3.5, arm=0.85, frame="fab_blue", cush="fab_blue_c", legs="wood_dk",
         chaise=0.0, collision="Hull", notes=""):
    W = n * seat_w + 2 * arm
    hx, hy = W / 2, depth / 2
    yf, yb = -hy, hy
    ycf = yf - chaise  # chaise front (column 1, +X side)
    rail_y = yb - 0.7  # front face of the back rail
    with lib.asset(name, category="Seating", collision=collision, notes=notes) as a:
        # --- legs: tapered, slightly splayed, tops sunk into the plinth
        spots = [(-hx + 0.32, yf + 0.32), (-hx + 0.32, yb - 0.32), (hx - 0.32, yb - 0.32)]
        if chaise:
            spots += [(hx - 0.32, ycf + 0.32), (hx - arm - seat_w + 0.32, ycf + 0.32)]
        else:
            spots += [(hx - 0.32, yf + 0.32)]
        if W > 9:  # long sofas: hidden centre feet at the back
            spots += [(0, yb - 0.32)]
        for k, (x, y) in enumerate(spots):
            sx, sy = (1 if x > 0 else -1 if x < 0 else 0), (1 if y > 0 else -1)
            a.tube(f"Leg{k + 1}", (x + sx * 0.04, y + sy * 0.04, 0), (x, y, Z_LEG + 0.08), 0.05, 0.075, legs, seg=8)
        # --- plinth / deck (and the chaise deck): only the front shows, a plain bevelled box
        bx0, bx1 = -hx + arm - 0.15, hx - arm + 0.15
        a.rbox("Deck", (bx0, yf + 0.03, Z_LEG - 0.02), (bx1, rail_y + 0.2, Z_DECK), frame, bev=0.08, seg=2)
        if chaise:
            cx0, cx1 = hx - arm - seat_w, hx - arm + 0.15
            a.rbox("ChaiseDeck", (cx0, ycf + 0.03, Z_LEG - 0.02), (cx1, yf + 0.4, Z_DECK), frame, bev=0.08, seg=2)
        # --- arms: built with local +Z = front panel (piped), local +Y = up; flared top
        for side in (-1, 1):
            y0 = ycf if (chaise and side > 0) else yf
            ah = ARM_TOP - (Z_LEG - 0.02)
            ad = yb - y0
            bm = soft_box((arm - 0.04, ah, ad), 0.2, n=(1, 2, 2), crown=0.03, bottom_crown=0.0,
                          bulge=0.015, flare=0.03, flare_axis=1, pipe=0.032, pipe_pts=(1, 3))
            put(a, f"Arm{'L' if side < 0 else 'R'}", bm, frame,
                (side * (hx - arm / 2), (y0 + yb) / 2, Z_LEG - 0.02 + ah / 2), rot=(R(90), 0, 0))
        # --- back rail
        rx0, rx1 = -hx + arm - 0.12, hx - arm + 0.12
        put(a, "BackRail", soft_box((rx1 - rx0, yb - rail_y, BACK_TOP - (Z_LEG - 0.02)), 0.17,
                                    n=(3, 1, 1), crown=0.03, bottom_crown=0.0, bulge=0.012),
            frame, ((rx0 + rx1) / 2, (rail_y + yb) / 2, (Z_LEG - 0.02 + BACK_TOP) / 2))
        # --- cushions: Seat1 / Back1 at +X (old house numbering)
        for i in range(n):
            x1 = hx - arm - i * seat_w + 0.02
            x0 = hx - arm - (i + 1) * seat_w - 0.02
            front = (ycf if (chaise and i == 0) else yf) - 0.06
            back = rail_y + 0.08
            sd = back - front
            bm = soft_box((x1 - x0, sd, SEAT_Z1 - SEAT_Z0), 0.16, n=(3, 3 if sd < 4 else 4, 1), crown=0.1,
                          sag=0.35, bulge=0.03, pipe=0.034, pipe_pts=(3, 3 if sd < 4 else 4))
            put(a, f"CleanSeat{i + 1 if n > 1 else ''}", bm, cush, ((x0 + x1) / 2, (front + back) / 2, (SEAT_Z0 + SEAT_Z1) / 2))
            # back cushion: local +Z (crowned, piped) -> front, local +Y -> up, leaning back BACK_TILT
            bm = soft_box((x1 - x0 - 0.01, BACK_H, BACK_T), 0.2, n=(3, 3, 1), crown=0.13, sag=-0.3, bulge=0.035,
                          bottom_crown=0.15, pipe=0.034, pipe_pts=(3, 2))
            yc = rail_y - BACK_T / 2 + 0.06
            zc = SEAT_Z1 - 0.06 + BACK_H / 2 * math.cos(R(BACK_TILT))
            put(a, f"CleanBack{i + 1 if n > 1 else ''}", bm, cush, ((x0 + x1) / 2, yc, zc), rot=(R(90 - BACK_TILT), 0, 0))


# ------------------------------------------------------------------ bean bag
def beanbag(lib, name, fab="fab_terra"):
    with lib.asset(name, category="Seating", collision="Hull",
                   notes="Not steam-cleaned in the old house; one fabric mesh.") as a:
        prof = [(0.0, 0.0), (0.8, 0.0), (1.08, 0.03), (1.21, 0.13), (1.27, 0.3), (1.27, 0.5), (1.22, 0.72), (1.12, 0.92),
                (0.96, 1.12), (0.76, 1.28), (0.52, 1.4), (0.27, 1.47), (0.0, 1.5)]
        seg = 40
        bm = bmesh.new()
        rings = []
        for r, z in prof:
            if r == 0:
                rings.append([bm.verts.new((0, 0, z))])
                continue
            ring = []
            for s in range(seg):
                t = math.tau * s / seg
                ring.append(bm.verts.new((r * math.cos(t), r * math.sin(t), z)))
            rings.append(ring)
        for k in range(len(rings) - 1):
            A, B = rings[k], rings[k + 1]
            for s in range(seg):
                s2 = (s + 1) % seg
                if len(A) == 1:
                    bm.faces.new((A[0], B[s], B[s2]))
                elif len(B) == 1:
                    bm.faces.new((A[s], A[s2], B[0]))
                else:
                    bm.faces.new((A[s], A[s2], B[s2], B[s]))
        for v in bm.verts:
            x, y, z = v.co
            rxy = math.hypot(x, y)
            t = math.atan2(y, x)
            hz = z / 1.5

            def ss(e0, e1, q):
                q = max(0.0, min(1.0, (q - e0) / (e1 - e0)))
                return q * q * (3 - 2 * q)
            # backrest: the back of the sack stands up and leans back a little
            lift = ss(-0.4, 0.9, y) * hz ** 1.5
            v.co.z += 0.8 * lift
            v.co.y += 0.16 * lift
            # seat: a wide slump where someone sat, centred a little in front of the middle
            dip = math.exp(-((x / 0.72) ** 2 + ((y + 0.25) / 0.7) ** 2))
            v.co.z -= 0.52 * dip * hz ** 2
            # the front lip rolls forward and down
            v.co.y -= 0.08 * ss(0.2, 1.0, -y) * math.sin(math.pi * min(1.0, hz))
            # soft vertical folds where the sack slumps (strongest at the waist, none on the floor)
            if rxy > 1e-6 and z > 0.001:
                fold = 0.03 * math.sin(7 * t + 0.6) * math.sin(math.pi * min(1.0, hz * 1.3))
                v.co.x += x / rxy * fold
                v.co.y += y / rxy * fold
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        a._finish("Body", bm, fab, sharp=None)


# ------------------------------------------------------------------ throw pillow
def throw_pillow(lib, name, fab="fab_mustard", W=1.3, H=1.1, T=0.46, n=12, m=10):
    with lib.asset(name, category="Seating", collision="Box",
                   notes="Decor pillow for sofas; the whole pillow is the cleaning surface.") as a:
        bm = bmesh.new()

        def grid(c, k):  # sin spacing: dense near the seam where the shape turns fastest
            s = -1 + 2 * c / k
            return 0.5 * s + 0.5 * math.sin(math.pi / 2 * s)

        verts = {}
        for side in (1, -1):
            for i in range(n + 1):
                for j in range(m + 1):
                    edge = i in (0, n) or j in (0, m)
                    key = (i, j) if edge else (i, j, side)
                    if key in verts:
                        continue
                    u, v = grid(i, n), grid(j, m)
                    x = u * W / 2 * (1 - 0.07 * (1 - v * v))
                    z = v * H / 2 * (1 - 0.06 * (1 - u * u))
                    t = 0.0 if edge else (T / 2) * ((1 - u * u) * (1 - v * v)) ** 0.75
                    # karate-chop dent in the top edge
                    dent = math.exp(-(u / 0.28) ** 2) * max(0.0, v) ** 3
                    z -= 0.07 * dent
                    t *= 1 - 0.25 * dent
                    verts[key] = bm.verts.new((x, side * t, z + H / 2))
        for side in (1, -1):
            def g(i, j):
                return verts[(i, j)] if (i, j) in verts else verts[(i, j, side)]
            for i in range(n):
                for j in range(m):
                    bm.faces.new((g(i, j), g(i + 1, j), g(i + 1, j + 1), g(i, j + 1)))
        # piped seam round the edge
        loop = ([(i, 0) for i in range(n)] + [(n, j) for j in range(m)] + [(i, m) for i in range(n, 0, -1)]
                + [(0, j) for j in range(m, 0, -1)])
        pts = [verts[k].co.copy() for k in loop]
        N, pr, sides = len(pts), 0.028, 6
        nbody = len(bm.verts)
        ctr = Vector((0, 0, H / 2))
        rings = []
        for i in range(N):
            Tn = (pts[(i + 1) % N] - pts[i - 1]).normalized()
            out = pts[i] - ctr
            out = (out - Tn * out.dot(Tn)).normalized()
            B = Tn.cross(out)
            rings.append([bm.verts.new(pts[i] + pr * (math.cos(t) * out + math.sin(t) * B))
                          for t in (math.tau * s / sides for s in range(sides))])
        for i in range(N):
            A, Bq = rings[i], rings[(i + 1) % N]
            for s in range(sides):
                s2 = (s + 1) % sides
                bm.faces.new((A[s], A[s2], Bq[s2], Bq[s]))
        unsharp_from(a._finish("CleanPillow", bm, fab, rot=(R(-8), 0, 0)), nbody)


if __name__ == "__main__":
    lib = Library("gen_upholstery")
    sofa(lib, "SofaA", 3, notes="Old Living_Sofa. Clean parts = CA_Steam_LivingSofaSeat1-3 / Back1-3.")
    sofa(lib, "SectionalA", 3, frame="fab_oat", cush="fab_oat_c", chaise=2.8, collision="Default",
         notes="Old Family_Sectional (chaise on Seat1, +X). Clean parts = CA_Steam_FamilySofaSeat1-3 / Back1-3.")
    sofa(lib, "LoveseatA", 2, seat_w=2.9, notes="Old Master_Loveseat. Clean parts = CA_Steam_MasterLoveseatSeat1-2 / "
                                                "Back1-2.")
    sofa(lib, "ArmchairA", 1, seat_w=2.7, depth=3.4, arm=0.75, frame="fab_mustard", cush="fab_mustard_c",
         notes="Old Living_Armchair1/2, Living_ReadingChair (green), Master_Armchair (green, arm 0.6), "
               "Office_Armchair (leather): recolour in Studio. Clean parts = CA_Steam_*Seat / *Back.")
    beanbag(lib, "BeanBagA")
    throw_pillow(lib, "ThrowPillowA")
    lib.finish()
