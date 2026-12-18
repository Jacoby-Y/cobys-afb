"""F7 soft goods: rugs, runners, towel stool, shower curtain (ASSET_LIB.md 4.3).

Brief
- RugRect<W>x<D> / RunnerRect<W>x<D>: one asset per distinct size in the Suburban House (W along X, D along Y,
  studs, "p" for the decimal point). Flat (0.16 body, 0.19 with border), bottom on z = 0, softly rolled edge.
  Looks: bordered (outer border + thin inner line inset from it), bound (plain field, bound edge), striped
  runner (end stripes + bound edge + fringe). Seen from above at 5-15 studs while vacuuming.
  The body is its own mesh <Asset>_CleanRug (keep) and covers the full footprint; border/stripes/fringe are
  merged by swatch on top. Budget <= 300 tris each.
- TowelStool A: 1.2 x 1.2 x 1.8. Silhouette: round wood seat on four splayed legs with a ring stretcher, two
  folded towels stacked on the seat. Budget <= 600.
- ShowerCurtainA: 1.6 wide x 5.4 tall x ~0.3. Silhouette: pleated curtain hanging from rings on a chrome rod.
  Pleats = sine cross-section, deeper toward the hem, gathered at the rings. Budget <= 1500.
- EntryMatA (Big Boy Movies entrance): 24 x 9 x 0.06 commercial walk-off mat. Black rubber border with a ramped
  edge, charcoal carpet with ribs along Y (walking direction) = EntryMatA_CleanRug (vacuum). Budget <= 800.
"""

import math
import os
import sys

import bmesh

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({"mat_char": ("5A5F67", 0.95, 0.0, "SmoothPlastic", 0)})   # walk-off mat carpet (EntryMatA)

BODY_H = 0.16     # rug body thickness (old house: 0.15)
TOP_H = 0.19      # top of border / stripes


def fmt(v):
    s = f"{v:g}"
    return s.replace(".", "p")


def frame(a, role, x0, y0, x1, y1, w, zb, zt, c, swatch):
    """Rectangular ring (mitred corners), width w, bottom zb, top zt with chamfer c on both top edges."""
    prof = [(0, zb), (0, zt - c), (c, zt), (w - c, zt), (w, zt - c), (w, zb)]
    bm = bmesh.new()
    rows = []
    for d, z in prof:
        pts = [(x0 + d, y0 + d), (x1 - d, y0 + d), (x1 - d, y1 - d), (x0 + d, y1 - d)]
        rows.append([bm.verts.new((px, py, z)) for px, py in pts])
    n = len(prof)
    for k in range(n):
        r0, r1 = rows[k], rows[(k + 1) % n]
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    return a._finish(role, bm, swatch)


def fringe(a, role, x_edge, side, hy, swatch, teeth):
    """Flat sawtooth tassel strip poking out of one short end (side = +1 / -1)."""
    xs = x_edge - side * 0.2        # tucked under the body
    x_base = x_edge + side * 0.12
    x_tip = x_edge + side * 0.42
    ys = [-hy + 0.12 + (2 * hy - 0.24) * k / teeth for k in range(teeth + 1)]
    bm = bmesh.new()
    pts = [(xs, ys[0])]
    for k in range(teeth):
        pts.append((x_base, ys[k]))
        pts.append((x_tip, (ys[k] + ys[k + 1]) / 2))
    pts += [(x_base, ys[-1]), (xs, ys[-1])]
    if side < 0:
        pts.reverse()
    vs = [bm.verts.new((px, py, 0.0)) for px, py in pts]
    f = bm.faces.new(vs)
    res = bmesh.ops.extrude_face_region(bm, geom=[f])
    top = [e for e in res["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top, vec=(0, 0, 0.045))
    return a._finish(role, bm, swatch, smooth=False)


def rug(lib, kind, W, D, field, border, look, line=None, teeth=0, stripes=0, name=None):
    prefix = "Runner" if kind == "runner" else "Rug"
    name = name or f"{prefix}Rect{fmt(W)}x{fmt(D)}"
    hx, hy = W / 2, D / 2
    with lib.asset(name, category="Soft", collision="Box") as a:
        a.rbox("CleanRug", (-hx, -hy, 0), (hx, hy, BODY_H), field, bev=0.07, seg=2, keep=True)
        m = 0.06                                   # border sits just inside the rolled edge
        bw = min(0.5, max(0.22, 0.045 * min(W, D) + 0.12))
        if look == "bordered":
            frame(a, "Border", -hx + m, -hy + m, hx - m, hy - m, bw, 0.1, TOP_H, 0.03, border)
            g = bw + 0.22
            frame(a, "Line", -hx + m + g, -hy + m + g, hx - m - g, hy - m - g, 0.1, 0.1, BODY_H + 0.025, 0.02,
                  line or border)
        elif look == "bound":
            frame(a, "Binding", -hx + m, -hy + m, hx - m, hy - m, 0.2, 0.1, TOP_H, 0.03, border)
        elif look == "striped":
            frame(a, "Binding", -hx + m, -hy + m, hx - m, hy - m, 0.2, 0.1, TOP_H, 0.03, border)
            span = W - 2 * (m + 0.2) - 0.6
            for i in range(stripes):
                x = -span / 2 + span * i / max(1, stripes - 1)
                a.rbox(f"Stripe{i}", (x - 0.14, -hy + m + 0.3, 0.12), (x + 0.14, hy - m - 0.3, BODY_H + 0.02),
                       line or border, bev=0)
        if teeth:
            fringe(a, "FringeL", -hx, -1, hy, border, teeth)
            fringe(a, "FringeR", hx, 1, hy, border, teeth)


def towel(a, role, L, w, h, z0, swatch, rot=0.0, flip=1):
    """Towel folded in thirds: half-round roll on one long side, three stacked layer edges (hem grooves between)
    on the other, softly crowned top. Centred on x = y = 0, bottom at z0."""
    r = h / 2
    cy = -w / 2 + r
    pr = []                                        # section (y, z): roll, crowned top, layer edges
    for k in range(7):
        ang = -math.pi / 2 - math.pi * k / 6
        pr.append((cy + r * math.cos(ang), r + r * math.sin(ang)))
    pr += [(0.0, h + 0.012)]
    for i in range(3):
        zt, zb = h - i * h / 3, h - (i + 1) * h / 3
        pr += [(w / 2 - 0.03, zt), (w / 2, zt - 0.045), (w / 2, zb + 0.045)]
    pr.append((w / 2 - 0.03, 0.0))
    bm = bmesh.new()
    rings = [[bm.verts.new((x, flip * y, z)) for y, z in pr] for x in (-L / 2, L / 2)]
    n = len(pr)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[1][::-1])
    return a._finish(role, bm, swatch, loc=(0, 0, z0), rot=(0, 0, rot))


def towel_stool(lib):
    with lib.asset("TowelStoolA", category="Soft", collision="Hull") as a:
        R = 0.6
        # round seat with rolled rim
        a.lathe("Seat", [(0, 1.2), (R - 0.07, 1.2), (R - 0.02, 1.215), (R, 1.25), (R, 1.3), (R - 0.03, 1.345),
                         (R - 0.1, 1.36), (0, 1.36)], "walnut", seg=20)
        # four splayed legs, sunk into the seat; ring stretcher through the legs
        for i in range(4):
            ang = math.radians(45 + 90 * i)
            top = (0.4 * math.cos(ang), 0.4 * math.sin(ang), 1.26)
            bot = (0.5 * math.cos(ang), 0.5 * math.sin(ang), 0.0)
            a.tube(f"Leg{i}", bot, top, 0.055, 0.075, "walnut", seg=6)
        rr = 0.455
        ring = a.lathe("Ring", [(rr - 0.04, 0.4), (rr, 0.37), (rr + 0.04, 0.4), (rr, 0.43)], "walnut", seg=20,
                closed=True)
        # folded towels: wide cream one under a smaller blue one, rounded folds, slightly offset
        ring.data.set_sharp_from_angle(angle=math.pi)   # fully smooth: reads as a round hoop
        towel(a, "TowelA", 1.0, 0.76, 0.27, 1.33, "bed_w", rot=0.05)
        towel(a, "TowelB", 0.78, 0.58, 0.23, 1.57, "fab_blue_c", rot=0.2, flip=-1)


def curtain(lib):
    with lib.asset("ShowerCurtainA", category="Soft", collision="Box") as a:
        import bmesh as bm_
        P, per = 6, 5                   # pleats, samples per pleat
        N = P * per
        x0, x1 = -0.75, 0.75
        rod_z = 5.3
        ring_r, ring_t = 0.1, 0.028
        ring_cz = rod_z - 0.03
        top_z = ring_cz - 0.09
        zs = [0.0, 0.9, 2.2, 3.7, top_z]
        amp = [0.125, 0.115, 0.1, 0.075, 0.045]
        t = 0.025
        bm = bm_.new()
        front, back = [], []
        for j, z in enumerate(zs):
            fr, bk = [], []
            for i in range(N + 1):
                x = x0 + (x1 - x0) * i / N
                y = amp[j] * math.sin(math.tau * i / per)
                # hem sways slightly
                if j == 0:
                    y += 0.02 * math.sin(math.tau * i / N * 1.5)
                fr.append(bm.verts.new((x, y - t, z)))
                bk.append(bm.verts.new((x, y + t, z)))
            front.append(fr)
            back.append(bk)
        for j in range(len(zs) - 1):
            for i in range(N):
                bm.faces.new((front[j][i], front[j][i + 1], front[j + 1][i + 1], front[j + 1][i]))
                bm.faces.new((back[j][i + 1], back[j][i], back[j + 1][i], back[j + 1][i + 1]))
        for i in range(N):
            bm.faces.new((front[-1][i], front[-1][i + 1], back[-1][i + 1], back[-1][i]))
            bm.faces.new((front[0][i + 1], front[0][i], back[0][i], back[0][i + 1]))
        for j in range(len(zs) - 1):
            bm.faces.new((front[j][0], front[j + 1][0], back[j + 1][0], back[j][0]))
            bm.faces.new((front[j + 1][N], front[j][N], back[j][N], back[j + 1][N]))
        a._finish("Curtain", bm, "fab_blue_c", sharp=60, double_sided=False)
        # rod + rings
        a.tube("Rod", (-0.78, 0, rod_z), (0.78, 0, rod_z), 0.05, 0.05, "chrome", seg=8, cap_round=0.7)
        for k in range(P + 1):
            x = x0 + (x1 - x0) * k / P
            prof = [(ring_r - ring_t, 0), (ring_r, -ring_t), (ring_r + ring_t, 0), (ring_r, ring_t)]
            a.lathe(f"Ring{k}", prof, "chrome", seg=10, loc=(x, 0, ring_cz), rot=(0, math.pi / 2, 0), closed=True)


def ring_prof(a, role, x0, y0, x1, y1, prof, swatch):
    """Rectangular ring (mitred corners) with any (inset d, z) cross-section, closed back to the first point."""
    bm = bmesh.new()
    rows = []
    for d, z in prof:
        pts = [(x0 + d, y0 + d), (x1 - d, y0 + d), (x1 - d, y1 - d), (x0 + d, y1 - d)]
        rows.append([bm.verts.new((px, py, z)) for px, py in pts])
    n = len(prof)
    for k in range(n):
        r0, r1 = rows[k], rows[(k + 1) % n]
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    return a._finish(role, bm, swatch)


def entry_mat(lib, name="EntryMatA", W=24.0, D=9.0):
    """Commercial walk-off mat: rubber border with a ramped edge, ribbed carpet field (ribs along Y, the walking
    direction) as one CleanRug mesh."""
    hx, hy, bw, top = W / 2, D / 2, 0.45, 0.06
    with lib.asset(name, category="Soft", collision="Box",
                   notes=f"Commercial walk-off entrance mat {W:g} x {D:g} x 0.06: black rubber border with a ramped "
                         "edge, charcoal ribbed carpet (ribs run along Y, the walking direction: lay it with Y through "
                         "the doors). Carpet = EntryMatA_CleanRug (vacuum area). Pivot bottom centre, sits on the floor "
                         "finish.") as a:
        ring_prof(a, "Border", -hx, -hy, hx, hy, [(0, 0.0), (0, 0.008), (0.3, top), (bw, top), (bw, 0.0)], "rubber")
        # carpet: base pad tucked under the border lip + ribs
        fx, fy = hx - bw + 0.02, hy - bw + 0.02
        bm = bmesh.new()

        def block(prof, y0, y1):
            A = [bm.verts.new((x, y0, z)) for x, z in prof]
            B = [bm.verts.new((x, y1, z)) for x, z in prof]
            n = len(prof)
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((A[i], B[i], B[j], A[j]))
            bm.faces.new(A[::-1])
            bm.faces.new(B)
        block([(-fx, 0.0), (fx, 0.0), (fx, 0.034), (-fx, 0.034)], -fy, fy)
        n = round(2 * fx / 0.45)
        pitch = 2 * fx / n
        for i in range(n):
            xc = -fx + (i + 0.5) * pitch
            block([(xc - 0.16, 0.03), (xc + 0.16, 0.03), (xc + 0.12, 0.057), (xc - 0.12, 0.057)], -fy, fy)
        a._finish("CleanRug", bm, "mat_char")


# ------------------------------------------------------------------ Apt 3F (1.5 studs/ft)
PALETTE.update({
    "s3f_cotton": ("EAE2CF", 0.92, 0.0, "SmoothPlastic", 0),    # cheap cream cotton curtain, a bit sun-faded
    "s3f_rod_w": ("EFEDE6", 0.4, 0.1, "SmoothPlastic", 0),     # white enamelled tension rod
    "s3f_rod_tip": ("C9C7C0", 0.7, 0.0, "SmoothPlastic", 0),   # grey rubber tension-rod end caps
})


def curtain_panel(a, role, xo, xi_top, xi_hem, folds, sw):
    """One rod-pocket cotton panel gathered on the rod: outer edge at xo, inner (leading) edge at xi_top on the rod
    flaring to xi_hem at the hem. Section = rounded wave (folds deepen toward the hem), real thickness, a
    double-thick hem band and a fat rod pocket with a little header ruffle above the rod (rod centre at y = 0).
    Rows: (z, fold amplitude, half thickness)."""
    rows = [(0.0, 0.16, 0.036), (0.3, 0.155, 0.04), (0.34, 0.15, 0.024), (2.6, 0.125, 0.024),
            (5.75, 0.075, 0.024), (6.25, 0.03, 0.08), (6.48, 0.03, 0.085), (6.62, 0.045, 0.03)]
    per = 6
    N = folds * per
    bm = bmesh.new()
    F, B = [], []
    for z, amp, t in rows:
        f = max(0.0, min(1.0, (6.25 - z) / 6.25))       # 0 at the rod, 1 at the hem
        xi = xi_top + (xi_hem - xi_top) * f
        fr, bk = [], []
        for i in range(N + 1):
            u = i / N
            x = xo + (xi - xo) * u
            ph = math.tau * i / per
            # rounded wave: flattened sine reads as soft cloth folds rather than a zigzag
            w = math.sin(ph)
            w = math.copysign(abs(w) ** 0.7, w)
            e = min(1.0, 4 * min(u, 1 - u) + 0.25)      # edges fold less (hemmed side turns)
            k = 1.0 + 0.22 * math.sin(2.3 * (i // per) + 1.1 * xo)   # folds not all the same depth
            y = amp * w * e * k
            if z < 0.4:                                   # hem sways a touch
                y += 0.025 * math.sin(math.tau * u * 1.3 + 0.6)
            fr.append(bm.verts.new((x, y - t, z)))
            bk.append(bm.verts.new((x, y + t, z)))
        F.append(fr)
        B.append(bk)
    n = len(rows)
    for j in range(n - 1):
        for i in range(N):
            bm.faces.new((F[j][i], F[j][i + 1], F[j + 1][i + 1], F[j + 1][i]))
            bm.faces.new((B[j][i + 1], B[j][i], B[j + 1][i], B[j + 1][i + 1]))
        bm.faces.new((F[j][0], F[j + 1][0], B[j + 1][0], B[j][0]))
        bm.faces.new((F[j + 1][N], F[j][N], B[j][N], B[j + 1][N]))
    for i in range(N):
        bm.faces.new((F[-1][i], F[-1][i + 1], B[-1][i + 1], B[-1][i]))
        bm.faces.new((F[0][i + 1], F[0][i], B[0][i], B[0][i + 1]))
    return a._finish(role, bm, sw, sharp=70)


def curtain_pair(lib, name="CurtainPanelA"):
    """Pair of cheap cream cotton rod-pocket panels on a white tension rod, gathered to the sides so the glass is
    clear. Sized for the 6.0-wide living-room window reveal (rod 6.3 incl. rubber caps pressed into the jambs);
    scale X 0.875 for the 5.25 bedroom window. Each panel ~2.4 flat width gathered to ~1.4."""
    rod_z, L = 6.45, 6.3
    with lib.asset(name, category="Soft", collision="Box", pivot="wall",
                   notes="Apt 3F, 1.5 studs/ft: pair of cream cotton curtain panels (rod pocket, ~2.4 flat width each, "
                         "gathered to ~1.4 at the sides so the glass stays clear) on a white tension rod 6.3 long. "
                         "6.62 tall (hem to header): inside a sill 3.75 / head 10.5 reveal put the bottom at ~3.85. "
                         "Pivot 'wall' = centre of the back face of the bounding box (back = +Y, mid-height, rod centred "
                         "in X; rod centre is 3.14 above the pivot). Mount inside the reveal with the back ~0.15 off the "
                         "glass; rod caps sit 0.15 into each jamb of a 6.0 opening. For the 5.25 bedroom window scale "
                         "X by 0.875.") as a:
        for s, tag in ((-1, "L"), (1, "R")):
            curtain_panel(a, f"Panel{tag}", s * 2.97, s * 1.55, s * 1.38, 5, "s3f_cotton")
        a.tube("Rod", (-L / 2 + 0.12, 0, rod_z), (L / 2 - 0.12, 0, rod_z), 0.045, 0.045, "s3f_rod_w", seg=8)
        a.tube("RodInner", (-1.2, 0, rod_z), (1.2, 0, rod_z), 0.052, 0.052, "s3f_rod_w", seg=8)   # telescoping sleeve
        for s in (-1, 1):
            a.lathe(f"Cap{s}", [(0, 0), (0.075, 0), (0.085, 0.03), (0.085, 0.1), (0.06, 0.15), (0, 0.15)], "s3f_rod_tip",
                    seg=8, loc=(s * L / 2, 0, rod_z), rot=(0, -s * math.pi / 2, 0))


if __name__ == "__main__":
    lib = Library("gen_soft")
    # bordered: border + thin inset line (field, border, line)
    rug(lib, "rug", 18, 12, "rug_cream", "rug_bord_dk", "bordered", line="rug_rust")           # Master
    rug(lib, "rug", 16, 12, "rug_rust", "rug_bord", "bordered", line="rug_bord_dk")            # Living
    rug(lib, "rug", 14, 11, "rug_navy", "rug_bord", "bordered", line="rug_rust")               # Family, Dining
    rug(lib, "rug", 14, 10, "fab_blue_c", "rug_bord", "bound")                                 # Bedroom2, Bedroom3
    rug(lib, "rug", 10, 6.6, "rug_navy", "rug_bord", "bound")                                  # Office
    rug(lib, "rug", 9, 7, "fab_oat", "rug_bord_dk", "bordered", line="rug_bord")               # Foyer
    rug(lib, "rug", 8, 5, "rug_cream", "fab_grey", "bound")                                    # MasterBath
    rug(lib, "rug", 7, 4, "fab_grey", "rug_bord", "bound")                                     # Laundry
    rug(lib, "rug", 5, 4, "fab_blue_c", "rug_bord", "bound")                                   # Bath2
    rug(lib, "rug", 4.5, 7, "rug_rust", "rug_bord_dk", "bordered", line="rug_bord")            # Hall
    rug(lib, "rug", 3.5, 5, "rug_cream", "fab_grey", "bound")                                  # HalfBath
    rug(lib, "runner", 12, 3.5, "rug_olive", "rug_bord", "striped", line="rug_bord_dk", teeth=4, stripes=4)   # Kitchen
    rug(lib, "runner", 20, 3.2, "rug_rust", "rug_bord_dk", "striped", line="rug_bord", teeth=4, stripes=5)   # StairHall
    rug(lib, "runner", 36, 4, "fab_green", "rug_bord", "striped", line="rug_bord_dk", teeth=4, stripes=5)   # UpperHall
    towel_stool(lib)
    curtain(lib)
    entry_mat(lib)
    curtain_pair(lib)
    lib.finish()
