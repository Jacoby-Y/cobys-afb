"""Coffee shop shell kit (Big Boy Coffee): the walls, brick, storefront, both window states, floors and facade of
one small cafe between two buildings, sized from its floor plan (1 ft = 1.5 studs).

Brief
- Seen from inside at eye height (walls, floors) and from the park across the street (storefront, facade).
  An old brick shopfront with dark green woodwork; warm plaster and walnut wainscot inside. Avatar ~5 tall.
- Shell 45 wide x 60 deep, walls 1.0 thick, ceiling 18, facade to 32. Front door 4.5 x 10, windows 15 x 15 from a
  2.3 sill. The smashed window leaves |x| < 5.2 clear up to 9.6 for the van.
- Origins: walls stand on z = 0, centred on their line, length along X, the cafe / finished face -Y.
  Storefront pieces: x = 0 at the middle of the piece, -Y = street.
- Budgets: walls <= 2,000, brick walls <= 9,000 (hand-laid bricks), floors <= 6,000.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library  # noqa: E402
from cafe_geo import add_box, boxes, h01, mesh, origins, prism, text  # noqa: E402

lib = Library("kit_cafe")
H = 18.0


def rects_minus(x0, x1, z0, z1, holes):
    """Rectangle minus holes (hx0, hx1, hz0, hz1) -> rectangles."""
    xs = sorted({x0, x1} | {min(max(h[i], x0), x1) for h in holes for i in (0, 1)})
    out = []
    for a, b in zip(xs, xs[1:]):
        if b - a < 1e-6:
            continue
        m = (a + b) / 2
        z = z0
        for hz0, hz1 in sorted((h[2], h[3]) for h in holes if h[0] < m < h[1]):
            if hz0 > z + 1e-6:
                out.append((a, b, z, hz0))
            z = max(z, hz1)
        if z1 > z + 1e-6:
            out.append((a, b, z, z1))
    return out


# ------------------------------------------------------------------ interior walls
def wall(name, length, doors=(), front="caf_plaster", back="caf_back", wainscot=True, notes=""):
    """doors: centre x of each 4.5 x 10 opening. Front face gets a walnut wainscot when `wainscot`."""
    half = length / 2
    holes = [(d - 2.25, d + 2.25, 0, 10) for d in doors]
    fidelity = "PreciseConvexDecomposition" if doors else "Box"  # a box would block the doorways
    with lib.asset(name, category="ShellCafe", collision=fidelity, notes=notes) as a:
        cells = rects_minus(-half, half, 0, H, holes)
        boxes(a, "Front", front, [((x0, -0.5, z0), (x1, 0, z1)) for x0, x1, z0, z1 in cells])
        boxes(a, "Back", back, [((x0, 0, z0), (x1, 0.5, z1)) for x0, x1, z0, z1 in cells])
        runs = rects_minus(-half, half, 0, 1, holes)  # floor-level runs between the doors
        boxes(a, "BaseBack", "trim", [((x0, 0.45, 0), (x1, 0.6, 0.45)) for x0, x1, _z0, _z1 in runs])
        if wainscot:
            boards, rails = [], []
            for x0, x1, _z0, _z1 in runs:
                n = max(1, int(round((x1 - x0) / 0.8)))
                w = (x1 - x0) / n
                boards += [((x0 + k * w + 0.03, -0.6, 0.5), (x0 + (k + 1) * w - 0.03, -0.45, 4.3)) for k in range(n)]
                rails += [((x0, -0.66, 0), (x1, -0.45, 0.5)), ((x0, -0.68, 4.3), (x1, -0.45, 4.62))]
            boxes(a, "Boards", "walnut", boards)
            boxes(a, "Rails", "wood_dk", rails)
        else:
            boxes(a, "BaseFront", "trim", [((x0, -0.6, 0), (x1, -0.45, 0.45)) for x0, x1, _z0, _z1 in runs])
        # casings and jamb liners around every door
        trims = []
        for d in doors:
            for y0, y1 in ((-0.72, -0.5), (0.5, 0.72)):
                trims += [((d - 2.62, y0, 0), (d - 2.22, y1, 10.0)), ((d + 2.22, y0, 0), (d + 2.62, y1, 10.0)),
                          ((d - 2.75, y0, 10.0), (d + 2.75, y1, 10.5))]
            trims += [((d - 2.27, -0.52, 0), (d - 2.22, 0.52, 10)), ((d + 2.22, -0.52, 0), (d + 2.27, 0.52, 10)),
                      ((d - 2.25, -0.52, 9.95), (d + 2.25, 0.52, 10.02))]
        if trims:
            boxes(a, "Casing", "wood_dk" if wainscot else "trim", trims)


# wall behind the counter (plan y 14, x 0..30): doors at x 4..7 and 16..19 ft
wall("CafeWallCounter45", 45.0, doors=(-14.25, 3.75))
# utility / restroom wall (plan y 6, x 0..8)
wall("CafeWallUtility12", 12.0, front="caf_back", wainscot=False)
# kitchen side wall (plan x 8, y 0..14), utility door y 1.5..4.5; local +x runs toward the back
wall("CafeWallKitchen21", 21.0, doors=(6.0,), front="caf_back", wainscot=False)
# kitchen / storage wall (plan x 20, y 0..14), doors y 2.5..5.5 and 9..12; local +x toward the back
wall("CafeWallStore21", 21.0, doors=(4.5, -5.25), front="caf_back", wainscot=False)
wall("CafeWallOffice15", 15.0, front="caf_back", wainscot=False)
# back wall (plan y 0), back door x 16..19 ft
wall("CafeWallBack45", 45.0, doors=(3.75,), front="caf_back", wainscot=False)
# side walls behind the kitchen
wall("CafeWallSide21", 21.0, front="caf_back", wainscot=False)


# ------------------------------------------------------------------ brick
def brick_face(bm_a, bm_b, x0, x1, z0, z1, y_mort, y_face, holes=(), row0=0):
    """Running-bond bricks standing y_mort -> y_face, chamfered; two shades."""
    bw, bh, jx, jz, ins = 1.8, 0.72, 0.1, 0.08, 0.03
    for c in range(int((z1 - z0) / bh + 0.999)):
        za, zb = z0 + c * bh, min(z0 + (c + 1) * bh - jz, z1)
        off = -((c + row0) % 2) * bw / 2
        k = 0
        while x0 + off + k * bw < x1:
            xa, xb = max(x0, x0 + off + k * bw), min(x1, x0 + off + (k + 1) * bw - jx)
            k += 1
            if xb - xa < 0.15 or zb - za < 0.15:
                continue
            if any(xa < h[1] and xb > h[0] and za < h[3] and zb > h[2] for h in holes):
                continue
            bm = bm_b if h01(c, k, 3) < 0.3 else bm_a
            back = [bm.verts.new(p) for p in ((xa, y_mort, za), (xb, y_mort, za), (xb, y_mort, zb), (xa, y_mort, zb))]
            s = 1 if y_face > y_mort else -1
            front = [bm.verts.new(p) for p in ((xa + ins, y_face, za + ins), (xb - ins, y_face, za + ins),
                                               (xb - ins, y_face, zb - ins), (xa + ins, y_face, zb - ins))]
            for i in range(4):
                j = (i + 1) % 4
                q = (back[i], back[j], front[j], front[i]) if s < 0 else (back[j], back[i], front[i], front[j])
                bm.faces.new(q)
            bm.faces.new(front if s < 0 else list(reversed(front)))


def brick_part(a, x0, x1, z0, z1, y_mort, y_face, holes=()):
    import bmesh
    A, B = bmesh.new(), bmesh.new()
    brick_face(A, B, x0, x1, z0, z1, y_mort, y_face, holes)
    a._finish("BrickA", A, "caf_brick", recalc=False)
    a._finish("BrickB", B, "caf_brick_lt", recalc=False)


# exposed brick party wall along the cafe (plan y 14..40 = 39 studs)
with lib.asset("CafeBrickSide39", category="ShellCafe") as a:
    boxes(a, "Core", "mortar", [((-19.5, -0.44, 0), (19.5, 0.5, H))])
    brick_part(a, -19.5, 19.5, 0.45, H, -0.44, -0.54)
    boxes(a, "Base", "wood_dk", [((-19.5, -0.64, 0), (19.5, -0.44, 0.45))])


# ------------------------------------------------------------------ storefront (street = -Y)
# piers, header and door surround; the two windows are separate assets
PIERS = [(-22.5, -20.25), (-5.25, -2.25), (2.25, 5.25), (20.25, 22.5)]
with lib.asset("CafeStorefront45", category="ShellCafe", collision="PreciseConvexDecomposition") as a:
    boxes(a, "Core", "mortar", [((x0, -0.42, 0), (x1, 0.3, H)) for x0, x1 in PIERS] +
          [((-20.25, -0.42, 17.3), (-5.25, 0.3, H)), ((5.25, -0.42, 17.3), (20.25, 0.3, H)),
           ((-2.25, -0.42, 17.3), (2.25, 0.3, H))])
    import bmesh
    A, B = bmesh.new(), bmesh.new()
    for x0, x1 in PIERS:
        brick_face(A, B, x0, x1, 1.0, H, -0.42, -0.53)
    a._finish("BrickA", A, "caf_brick", recalc=False)
    a._finish("BrickB", B, "caf_brick_lt", recalc=False)
    boxes(a, "Plinth", "limestone", [((x0, -0.68, 0), (x1, -0.42, 1.0)) for x0, x1 in PIERS])
    boxes(a, "Inside", "caf_plaster", [((x0, 0.3, 0), (x1, 0.5, H)) for x0, x1 in PIERS] +
          [((-20.25, 0.3, 17.3), (-5.25, 0.5, H)), ((5.25, 0.3, 17.3), (20.25, 0.5, H)),
           ((-2.25, 0.3, 17.3), (2.25, 0.5, H))])
    boxes(a, "Lintel", "limestone", [((-20.6, -0.66, 17.3), (-4.9, -0.42, 18.0)), ((4.9, -0.66, 17.3), (20.6, -0.42, 18.0))])
    # door surround and the transom light above the door
    boxes(a, "DoorFrame", "caf_green", [((-2.55, -0.62, 0), (-2.2, 0.5, 17.3)), ((2.2, -0.62, 0), (2.55, 0.5, 17.3)),
                                        ((-2.2, -0.62, 10.0), (2.2, 0.5, 10.5)), ((-2.2, -0.62, 16.8), (2.2, 0.5, 17.3)),
                                        ((-0.08, -0.2, 10.5), (0.08, 0.05, 16.8))])
    boxes(a, "CleanTransom", "glass", [((-2.2, -0.08, 10.5), (2.2, -0.02, 16.8))])

# front door: its own unit, 4.4 x 10, street face -Y
with lib.asset("CafeFrontDoor", category="ShellCafe") as a:
    for nm, lo, hi in (("StileL", (-2.15, -0.2, 0), (-1.6, 0.2, 9.95)), ("StileR", (1.6, -0.2, 0), (2.15, 0.2, 9.95)),
                       ("Bottom", (-1.6, -0.2, 0), (1.6, 0.2, 1.0)), ("Mid", (-1.6, -0.2, 3.9), (1.6, 0.2, 4.5)),
                       ("Top", (-1.6, -0.2, 9.35), (1.6, 0.2, 9.95)), ("Panel", (-1.6, -0.08, 1.0), (1.6, 0.08, 3.9)),
                       ("Muntin", (-0.07, -0.12, 4.5), (0.07, 0.12, 9.35)),
                       ("Muntin2", (-1.6, -0.12, 6.85), (1.6, 0.12, 7.0))):
        a.rbox(nm, lo, hi, "caf_green", bev=0.05)
    a.rbox("Raised", (-1.3, -0.15, 1.3), (1.3, 0.15, 3.6), "caf_green", bev=0.07)
    boxes(a, "CleanGlass", "glass", [((-1.6, -0.03, 4.5), (1.6, 0.03, 9.35))])
    for y in (-1, 1):
        a.rbox(f"Plate{y}", (1.68, 0.2 * y - 0.04, 4.3), (2.02, 0.2 * y + 0.04, 5.5), "brass", bev=0.03)
        a.sweep(f"Handle{y}", [(1.85, 0.24 * y, 4.55), (1.85, 0.52 * y, 4.7), (1.85, 0.52 * y, 5.1),
                               (1.85, 0.24 * y, 5.25)], 0.07, "brass", res=4)
    # CLOSED card hanging inside the glass, readable from the street
    a.rbox("Card", (-0.95, -0.1, 7.2), (0.95, -0.04, 8.3), "caf_cream", bev=0.02)
    text(a, "Closed", "CLOSED", 0.46, (0, -0.112, 7.75), "caf_red", depth=0.04)
    for x in (-0.6, 0.6):
        a.tube(f"String{x}", (x, -0.07, 8.28), (0, -0.07, 9.4), 0.015, 0.015, "blk_metal", seg=6)


# ------------------------------------------------------------------ windows (15 wide, 2.3 sill, 15 tall)
def bulkhead_panel(a, x0, x1, tag):
    """Green panelled wood under a window."""
    a.rbox(f"Bulk{tag}", (x0, -0.45, 0), (x1, 0.3, 2.16), "caf_green", bev=0.03)
    n = max(1, int(round((x1 - x0) / 3.6)))
    w = (x1 - x0) / n
    for i in range(n):
        if w > 1.0:
            a.rbox(f"Field{tag}{i}", (x0 + i * w + 0.35, -0.56, 0.4), (x0 + (i + 1) * w - 0.35, -0.4, 1.7),
                   "caf_green", bev=0.09)
    a.rbox(f"InsideBulk{tag}", (x0, 0.3, 0), (x1, 0.5, 2.16), "walnut", bev=0.02)


with lib.asset("CafeWindow15", category="ShellCafe") as a:
    bulkhead_panel(a, -7.5, 7.5, "M")
    a.rbox("Sill", (-7.5, -0.8, 2.1), (7.5, 0.75, 2.42), "limestone", bev=0.06)
    for nm, lo, hi in (("L", (-7.5, -0.35, 2.4), (-7.1, 0.35, 17.3)), ("R", (7.1, -0.35, 2.4), (7.5, 0.35, 17.3)),
                       ("B", (-7.1, -0.35, 2.4), (7.1, 0.35, 2.75)), ("T", (-7.1, -0.35, 16.9), (7.1, 0.35, 17.3)),
                       ("Transom", (-7.1, -0.32, 12.8), (7.1, 0.32, 13.15)),
                       ("M1", (-2.45, -0.25, 13.15), (-2.25, 0.25, 16.9)), ("M2", (2.25, -0.25, 13.15), (2.45, 0.25, 16.9))):
        a.rbox(nm, lo, hi, "caf_green", bev=0.05)
    boxes(a, "CleanGlass", "glass", [((-7.1, -0.03, 2.75), (7.1, 0.03, 12.8)), ((-7.1, -0.03, 13.15), (7.1, 0.03, 16.9))])
    text(a, "Name", "BIG BOY COFFEE", 1.15, (0, -0.042, 9.6), "caf_cream", depth=0.03)
    text(a, "Sub", "ROASTED HERE  \u00b7  EST. 1998", 0.55, (0, -0.042, 8.35), "caf_cream", depth=0.03)

with lib.asset("CafeWindowSmashed15", category="ShellCafe", collision="PreciseConvexDecomposition") as a:
    # the frame, transom and top lights held; the van only punched out what it needed to
    # (it is 10 wide and 9.2 tall where it passes through, so the hole stays just outside that)
    for nm, lo, hi in (("L", (-7.5, -0.35, 2.4), (-7.1, 0.35, 17.3)), ("R", (7.1, -0.35, 2.4), (7.5, 0.35, 17.3)),
                       ("T", (-7.1, -0.35, 16.9), (7.1, 0.35, 17.3)),
                       ("Transom", (-7.1, -0.32, 12.8), (7.1, 0.32, 13.15)),
                       ("M1", (-2.45, -0.25, 13.15), (-2.25, 0.25, 16.9)), ("M2", (2.25, -0.25, 13.15), (2.45, 0.25, 16.9))):
        a.rbox(nm, lo, hi, "caf_green", bev=0.05)
    for s, tag in ((-1, "L"), (1, "R")):
        bulkhead_panel(a, min(s * 7.5, s * 5.85), max(s * 7.5, s * 5.85), tag)
        prism(a, f"Ragged{tag}", [(s * 5.85, 0), (s * 5.25, 0), (s * 5.65, 0.55), (s * 5.2, 0.9), (s * 5.7, 1.35),
                                  (s * 5.35, 2.1), (s * 5.85, 2.1)], -0.4, 0.28, "caf_green")
        prism(a, f"Sill{tag}", [(s * 7.5, 2.1), (s * 5.55, 2.1), (s * 5.2, 2.3), (s * 5.75, 2.42), (s * 7.5, 2.42)],
              -0.8, 0.75, "limestone")
        prism(a, f"Rail{tag}", [(s * 7.1, 2.4), (s * 5.7, 2.4), (s * 5.45, 2.6), (s * 5.95, 2.75), (s * 7.1, 2.75)],
              -0.35, 0.35, "caf_green")

    # the lower pane: a ring of glass between a jagged, van-shaped hole and the frame
    def teeth(pts):
        out = []
        for (x0, z0, ox0, oz0), (x1, z1, ox1, oz1) in zip(pts, pts[1:]):
            out.append((x0, z0, ox0, oz0))
            out.append(((x0 + x1) / 2, (z0 + z1) / 2, (ox0 + ox1) / 2, (oz0 + oz1) / 2))
        out.append(pts[-1])
        ring = []
        for i, (x, z, ox, oz) in enumerate(out):
            d = 0.05 if i % 2 == 0 else 0.3 + 0.55 * h01(i, 11)
            if i in (0, len(out) - 1):
                d = 0.3
            dx, dz = ox - x, oz - z
            n = math.hypot(dx, dz)
            ring.append(((x + dx / n * d, z + dz / n * d), (ox, oz)))
        return ring

    left = [(-5.2, 2.75, -7.1, 2.75), (-5.25, 4.3, -7.1, 4.4), (-5.2, 6.0, -7.1, 6.3), (-5.25, 7.7, -7.1, 8.4),
            (-5.15, 8.8, -7.1, 10.4), (-4.55, 9.45, -7.1, 12.8)]
    top = [(-3.1, 9.6, -3.9, 12.8), (-1.5, 9.55, -1.9, 12.8), (0.1, 9.65, 0.1, 12.8), (1.7, 9.55, 2.1, 12.8),
           (3.2, 9.6, 4.0, 12.8)]
    right = [(-x, z, -ox, oz) for x, z, ox, oz in reversed(left)]
    ring = teeth(left + top + right)

    def shards(bm):
        for (i0, o0), (i1, o1) in zip(ring, ring[1:]):
            q = [i0, o0, o1, i1]
            A = [bm.verts.new((x, -0.03, z)) for x, z in q]
            B = [bm.verts.new((x, 0.03, z)) for x, z in q]
            bm.faces.new(A)
            bm.faces.new(list(reversed(B)))
            bm.faces.new((A[3], A[0], B[0], B[3]))  # the broken edge
    mesh(a, "CleanShards", "glass", shards, keep=True)

    def cracks(bm):
        for k, i in enumerate(range(3, len(ring) - 2, 4)):
            (x, z), (ox, oz) = ring[i]
            dx, dz = ox - x, oz - z
            n = math.hypot(dx, dz)
            px, pz = -dz / n, dx / n
            reach = 0.55 + 0.4 * h01(k, 12)
            pts = [(x + dx * reach * t + px * j, z + dz * reach * t + pz * j)
                   for t, j in ((0, 0), (0.35, 0.22 * (h01(k, 1) - 0.5)), (0.65, 0.3 * (h01(k, 2) - 0.5)), (1, 0.0))]
            for s, ((x0, z0), (x1, z1)) in enumerate(zip(pts, pts[1:])):
                m = math.hypot(x1 - x0, z1 - z0)
                ux, uz = -(z1 - z0) / m, (x1 - x0) / m
                w0, w1 = 0.035 - s * 0.01, 0.035 - (s + 1) * 0.01
                q = [(x0 + ux * w0, z0 + uz * w0), (x0 - ux * w0, z0 - uz * w0),
                     (x1 - ux * w1, z1 - uz * w1), (x1 + ux * w1, z1 + uz * w1)]
                A = [bm.verts.new((qx, -0.05, qz)) for qx, qz in q]
                B = [bm.verts.new((qx, 0.05, qz)) for qx, qz in q]
                bm.faces.new(A)
                bm.faces.new(list(reversed(B)))
                for e in range(4):
                    f = (e + 1) % 4
                    bm.faces.new((A[f], A[e], B[e], B[f]))
    mesh(a, "Cracks", "porcelain", cracks, keep=True, collide=False)


# ------------------------------------------------------------------ facade above the shop (z 18..32)
with lib.asset("CafeFacadeTop45", category="ShellCafe") as a:
    holes = [(-13.6, -7.4, 23.4, 29.4), (7.4, 13.6, 23.4, 29.4)]
    cells = rects_minus(-22.5, 22.5, H, 31.0, holes)
    boxes(a, "Core", "mortar", [((x0, -0.42, z0), (x1, 0.5, z1)) for x0, x1, z0, z1 in cells])
    brick_part(a, -22.5, 22.5, H + 0.05, 31.0, -0.42, -0.53, holes=holes + [(-19.2, 19.2, 18.2, 22.0)])
    # sign board with a moulded frame and raised name
    a.rbox("Board", (-19.0, -0.75, 18.4), (19.0, -0.38, 21.8), "caf_green", bev=0.05)
    for nm, lo, hi in (("FrT", (-19.2, -0.9, 21.7), (19.2, -0.45, 22.05)), ("FrB", (-19.2, -0.9, 18.15), (19.2, -0.45, 18.5)),
                       ("FrL", (-19.2, -0.9, 18.5), (-18.85, -0.45, 21.7)), ("FrR", (18.85, -0.9, 18.5), (19.2, -0.45, 21.7))):
        a.rbox(nm, lo, hi, "walnut", bev=0.06)
    text(a, "Name", "BIG BOY COFFEE", 2.75, (0, -0.83, 20.1), "caf_cream", depth=0.18)
    # two upper sash windows with stone sills and lintels
    for i, (x0, x1, z0, z1) in enumerate(holes):
        a.rbox(f"WSill{i}", (x0 - 0.5, -0.9, z0 - 0.45), (x1 + 0.5, -0.2, z0), "limestone", bev=0.06)
        a.rbox(f"WLintel{i}", (x0 - 0.5, -0.7, z1), (x1 + 0.5, -0.2, z1 + 0.6), "limestone", bev=0.06)
        boxes(a, f"WFrame{i}", "caf_cream", [((x0, -0.4, z0), (x0 + 0.3, 0.1, z1)), ((x1 - 0.3, -0.4, z0), (x1, 0.1, z1)),
                                            ((x0, -0.4, z0), (x1, 0.1, z0 + 0.3)), ((x0, -0.4, z1 - 0.3), (x1, 0.1, z1)),
                                            ((x0, -0.42, 26.25), (x1, 0.1, 26.55)),
                                            (((x0 + x1) / 2 - 0.08, -0.34, z0), ((x0 + x1) / 2 + 0.08, 0.0, z1))])
        boxes(a, f"WDark{i}", "panel_dk", [((x0, 0.1, z0), (x1, 0.45, z1))])
        boxes(a, f"CleanGlass{i}", "glass", [((x0 + 0.3, -0.22, z0 + 0.3), (x1 - 0.3, -0.18, z1 - 0.3))])
    # cornice and parapet coping
    boxes(a, "Dentils", "limestone", [((-22.2 + i * 1.5, -0.85, 30.5), (-21.4 + i * 1.5, -0.45, 31.0)) for i in range(30)])
    a.rbox("Cornice", (-22.5, -1.15, 31.0), (22.5, 0.5, 31.6), "limestone", bev=0.12)
    a.rbox("Coping", (-22.5, -0.75, 31.6), (22.5, 0.65, 32.0), "limestone", bev=0.08)


# ------------------------------------------------------------------ floors (top at z 0.2)
def planks(name, w, d, sw_a, sw_b, board=0.75, category="ShellCafe"):
    with lib.asset(name, category=category) as a:
        boxes(a, "Base", "wood_dk", [((-w / 2, -d / 2, 0), (w / 2, d / 2, 0.14))])
        A, B = [], []
        cols = int(round(w / board))
        cw = w / cols
        for c in range(cols):
            y, k = -d / 2, 0
            while y < d / 2 - 0.01:
                ln = 3.0 + 6.0 * h01(c, k, 1)
                if k == 0:
                    ln = 1.0 + 6.0 * h01(c, 7, 2)
                y1 = min(d / 2, y + ln)
                (B if h01(c, k, 4) < 0.35 else A).append(
                    ((-w / 2 + c * cw + 0.015, y + 0.015, 0.1), (-w / 2 + (c + 1) * cw - 0.015, y1 - 0.015, 0.2)))
                y, k = y1, k + 1
        boxes(a, "PlankA", sw_a, A)
        boxes(a, "PlankB", sw_b, B)


def tiles(name, w, d, size, swatch, grout="grout"):
    with lib.asset(name, category="ShellCafe") as a:
        boxes(a, "Grout", grout, [((-w / 2, -d / 2, 0), (w / 2, d / 2, 0.15))])
        nx, ny = int(round(w / size)), int(round(d / size))
        sx, sy = w / nx, d / ny
        boxes(a, "Tiles", swatch, [((-w / 2 + i * sx + 0.04, -d / 2 + j * sy + 0.04, 0.1),
                                    (-w / 2 + (i + 1) * sx - 0.04, -d / 2 + (j + 1) * sy - 0.04, 0.2))
                                   for i in range(nx) for j in range(ny)])


planks("CafeFloorWood", 45.0, 39.0, "floor_wood", "floor_wood_dk")
planks("CafeFloorOffice", 15.0, 10.5, "lino", "laminate_post", board=1.0)
tiles("CafeFloorQuarry", 18.0, 21.0, 1.5, "caf_quarry")

with lib.asset("CafeFloorHex", category="ShellCafe") as a:
    W = 12.0
    boxes(a, "Grout", "grout", [((-W / 2, -W / 2, 0), (W / 2, W / 2, 0.15))])

    def hexes(bm, dark):
        r = 0.46
        dx, dy = r * 1.5, r * math.sqrt(3)
        for i in range(int(W / dx) + 2):
            for j in range(int(W / dy) + 2):
                cx, cy = -W / 2 + i * dx, -W / 2 + j * dy + (i % 2) * dy / 2
                if (h01(i // 2, j // 2, 9) < 0.09) != dark:
                    continue
                pts = []
                for k in range(6):
                    ang = k * math.pi / 3
                    p = (min(W / 2, max(-W / 2, cx + (r - 0.03) * math.cos(ang))),
                         min(W / 2, max(-W / 2, cy + (r - 0.03) * math.sin(ang))))
                    pts.append(p)
                area = sum(pts[k][0] * pts[(k + 1) % 6][1] - pts[(k + 1) % 6][0] * pts[k][1] for k in range(6)) / 2
                if area < 0.04:
                    continue
                pts = [p for k, p in enumerate(pts) if math.dist(p, pts[k - 1]) > 1e-4]
                top = [bm.verts.new((x, y, 0.2)) for x, y in pts]
                bot = [bm.verts.new((x, y, 0.1)) for x, y in pts]
                bm.faces.new(top)
                for k in range(len(pts)):
                    m = (k + 1) % len(pts)
                    bm.faces.new((top[k], bot[k], bot[m], top[m]))
    mesh(a, "White", "porcelain", lambda bm: hexes(bm, False))
    mesh(a, "Dark", "panel_dk", lambda bm: hexes(bm, True))

for nm, w, d in (("CafeFloorUtility", 12.0, 9.0), ("CafeFloorStorage", 15.0, 10.5)):
    with lib.asset(nm, category="ShellCafe") as a:
        boxes(a, "Slab", "concrete_dk", [((-w / 2, -d / 2, 0), (-0.02, d / 2, 0.2)), ((0.02, -d / 2, 0), (w / 2, d / 2, 0.2))])
        boxes(a, "Joint", "panel_dk", [((-0.02, -d / 2, 0), (0.02, d / 2, 0.17))])

origins(lib, os.path.join(lib.out, "origins.luau"))
lib.finish()
