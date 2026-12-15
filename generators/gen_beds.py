"""F5 beds: bed frames and their soft goods (ASSET_LIB.md 4.1).

Contents: BedQueenA, BedSingleA (frames), MattressQueenA, MattressSingleA, PillowQueenA, PillowSingleA,
BlanketQueenA, BlanketSingleA. Sizes and heights copy the old Suburban House beds (HouseFurniture.py bed()).

Brief
- Seen from standing height while steam-cleaning pillows and blankets and vacuuming round the bed.
- BedQueenA ~7.9 W x 8.5 L x 5.0 H (old Master_BedFrame), BedSingleA ~5.9 x 7.9 x 4.6 (old Bedroom2/3).
  Foot of the bed = front = -Y, headboard at +Y.
- Style A, matching NightstandA: walnut, small bevels, mid-century tapered splayed legs.
- Silhouette: low walnut platform on tapered legs, tall headboard with two posts, a cap rail and a
  channel-tufted upholstered panel.
- Frame parts: Post x2 (cap on top, tapered leg into the bottom), TopRail + Crown, BottomRail, BackBoard,
  Panel (channel tufted, between posts/rails), SideRail x2 + FootRail, Lip (tray edge round the mattress),
  Deck (hidden platform the mattress rests on), Leg x4 (front + middle) into the rails.
- Soft goods (built in frame space, so their placement on the frame is known and written into notes):
  Mattress: rounded rectangle lofted from a profile with piped beads at top and bottom edges, top at 2.6.
  Pillow (CleanPillow): two sewn panels meeting in a crisp seam, lens cross-section, flat bottom,
  dog-eared (pinched) corners, slight centre dent. Sits on the mattress top at the headboard.
  Blanket (CleanBlanket): shell draped over the lower mattress (rounded over the edges, hanging ~0.6 down
  the sides and foot, corners hang lower), soft ripples on the drapes, top hem folded back on itself.
- Budget: frames <= 2,500 tris, each soft piece well under 2,000.
"""

import json
import math
import os
import sys

import bmesh

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox  # noqa: E402

MATTRESS_Z = 1.45   # mattress bottom (deck top), old layout
MATTRESS_T = 1.15   # mattress thickness -> top at 2.6


# ------------------------------------------------------------------ shape helpers
def rrect(hw, hd, rc, k):
    """Rounded rectangle outline, CCW, 4 * (k + 1) points (x, y)."""
    rc = max(rc, 0.004)
    pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(k + 1):
            ang = R(a0 + 90 * i / k)
            pts.append((sx * (hw - rc) + rc * math.cos(ang), sy * (hd - rc) + rc * math.sin(ang)))
    return pts


def loft(a, role, swatch, prof, hw, hd, rc, k, c=(0, 0, 0), keep=False):
    """Rings of a rounded rectangle offset by d at height z for each (d, z) in prof; capped ends."""
    bm = bmesh.new()
    rings = []
    for d, z in prof:
        rings.append([bm.verts.new((c[0] + x, c[1] + y, c[2] + z)) for x, y in rrect(hw + d, hd + d, rc + d, k)])
    n = len(rings[0])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    return a._finish(role, bm, swatch, keep=keep)


def grid_shell(bm, top, bot):
    """Faces for two matching vertex grids (lists of rows) plus the boundary strip that closes them."""
    nu, nv = len(top), len(top[0])
    for g in (top, bot):
        for i in range(nu - 1):
            for j in range(nv - 1):
                bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
    ring = ([(i, 0) for i in range(nu - 1)] + [(nu - 1, j) for j in range(nv - 1)] +
            [(i, nv - 1) for i in range(nu - 1, 0, -1)] + [(0, j) for j in range(nv - 1, 0, -1)])
    for k in range(len(ring)):
        (i0, j0), (i1, j1) = ring[k], ring[(k + 1) % len(ring)]
        bm.faces.new((top[i0][j0], top[i1][j1], bot[i1][j1], bot[i0][j0]))


def channel_panel(a, role, swatch, x0, x1, z0, z1, y_back, y_seam, bulge, nch, rows=8):
    """Channel-tufted upholstered panel facing -Y: nch vertical puffy channels between sewn seams."""
    bm = bmesh.new()
    xs, cs = [], []
    for c in range(nch):
        for q in (0, 0.2, 0.5, 0.8) if c < nch - 1 else (0, 0.2, 0.5, 0.8, 1.0):
            xs.append(x0 + (x1 - x0) * (c + q) / nch)
            cs.append(math.sin(math.pi * q) ** 0.55)
    zs, es = [], []
    for r in range(rows + 1):
        u = math.sin(math.pi / 2 * (-1 + 2 * r / rows))
        zs.append(z0 + (z1 - z0) * (u + 1) / 2)
        es.append(max(0.0, 1 - abs(u) ** 5) ** 0.5)
    front = [[bm.verts.new((x, y_seam - bulge * cv * ev, z)) for z, ev in zip(zs, es)] for x, cv in zip(xs, cs)]
    nu, nv = len(xs), len(zs)
    for i in range(nu - 1):
        for j in range(nv - 1):
            bm.faces.new((front[i][j], front[i + 1][j], front[i + 1][j + 1], front[i][j + 1]))
    ring = ([(i, 0) for i in range(nu - 1)] + [(nu - 1, j) for j in range(nv - 1)] +
            [(i, nv - 1) for i in range(nu - 1, 0, -1)] + [(0, j) for j in range(nv - 1, 0, -1)])
    back = [bm.verts.new((xs[i], y_back, zs[j])) for i, j in ring]
    for k in range(len(ring)):
        (i0, j0), (i1, j1) = ring[k], ring[(k + 1) % len(ring)]
        bm.faces.new((front[i0][j0], front[i1][j1], back[(k + 1) % len(ring)], back[k]))
    bm.faces.new(back)
    return a._finish(role, bm, swatch)


def pillow_mesh(a, role, swatch, cx, cy, z0, w, d, h, ns=16, nt=10):
    """Two sewn panels: lens cross-section, crisp seam, flat bottom, pinched dog-ear corners."""
    hw, hd = w / 2, d / 2
    ht, hb = h * 0.66, h * 0.34
    ss = [math.sin(math.pi / 2 * (-1 + 2 * i / ns)) for i in range(ns + 1)]
    ts = [math.sin(math.pi / 2 * (-1 + 2 * j / nt)) for j in range(nt + 1)]
    bm = bmesh.new()
    for top in (True, False):
        g = []
        for s in ss:
            row = []
            for t in ts:
                f = (1 - abs(s) ** 3.5) * (1 - abs(t) ** 2.4)
                x = s * hw * (1 - 0.03 * (1 - t * t))
                y = t * hd * (1 - 0.07 * (1 - s * s))
                if top:
                    dent = 1 - 0.07 * math.exp(-(s * s / 0.2 + t * t / 0.5))
                    z = ht * (1 - (1 - f) ** 1.7) * dent + 0.02 * s * f  # full dome; tiny sag to one end
                else:
                    z = -hb * (1 - (1 - f) ** 3)  # flattens out where it rests
                row.append(bm.verts.new((cx + x, cy + y, z0 + hb + z)))
            g.append(row)
        for i in range(ns):
            for j in range(nt):
                bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    return a._finish(role, bm, swatch, keep=True)


def blanket_mesh(a, role, swatch, hw, y_head, y_foot, zt, t=0.06, rr=0.2, drop=0.6, fold=0.85, flat_a=10,
                 flat_b=9, waves_a=2, waves_b=2.25):
    """Blanket draped over a mattress top (half width hw, foot edge y_foot, top zt), from y_head to the foot.

    The surface is offset n from a rounded box (edge radius rr): flat on top, rolled over the edges, then
    hanging straight down (drop below the top) with a slight flare and soft ripples; corners hang lower.
    The head end curls over and lies back on itself as a folded hem (width fold)."""
    n0 = t / 2 + 0.045       # mid-surface clearance above the mattress
    rf = t / 2 + 0.012       # curl radius of the folded hem
    fx = hw - rr
    Ly = y_head - (y_foot + rr)
    arc = rr * math.pi / 2
    Ld = arc + (drop - rr)   # arc length from the edge round start to the hem
    flare, amp = 0.09, 0.05

    def point(av, b, n):
        ea = max(0.0, abs(av) - fx)
        eb = max(0.0, b - Ly)
        xc = max(-fx, min(fx, av))
        yc = y_head - min(b, Ly)
        e2 = math.hypot(ea, eb)
        if e2 < 1e-9:
            return (xc, yc, zt + n)
        dx, dy = math.copysign(ea / e2, av), -eb / e2
        e = (ea ** 3 + eb ** 3) ** (1 / 3)  # corners hang a little lower than the sides, not to a spike
        if e <= arc:
            th = e / rr
            rn = rr + n + 0.035 * math.sin(th)  # extra room over the edge roll: facets must not cut in
            hh = rn * math.sin(th)
            z = zt - rr + rn * math.cos(th)
        else:
            ex = e - arc
            s = ex / (Ld - arc)
            # soft folds: whole waves along each side (sampled >= 4 per wave so the hem never zigzags)
            ph_b = 2 * math.pi * waves_b * b / Ly
            ph_a = 2 * math.pi * waves_a * (av + fx) / (2 * fx)
            rip = dx * dx * math.sin(ph_b) + dy * dy * math.sin(ph_a)
            rip2 = dx * dx * math.sin(ph_b + 1.2) + dy * dy * math.sin(ph_a + 1.2)
            hh = rr + n + 0.035 + flare * ex * ex + amp * s * (0.5 + 0.5 * rip)
            z = zt - rr - ex + 0.035 * s * rip2
        return (xc + dx * hh, yc + dy * hh, z)

    # sample positions across (a) and along (b)
    edge = [arc * k / 2 for k in range(3)] + [arc + (Ld - arc) * k / 3 for k in range(1, 4)]
    a_vals = ([-(fx + e) for e in reversed(edge[1:])] + [-fx + 2 * fx * k / flat_a for k in range(flat_a + 1)] +
              [fx + e for e in edge[1:]])
    pr = math.pi * rf
    b_raw = ([-(pr + fold), -(pr + fold * 0.5), -pr, -pr * 2 / 3, -pr / 3] +
             [Ly * k / flat_b for k in range(flat_b + 1)] + [Ly + e for e in edge[1:]])

    def along(b, o):
        """(b_eff, n) for raw length b and thickness side o (+ = side facing up on the main layer)."""
        if b >= 0:
            return b, n0 + o
        s = -b
        if s <= pr:
            ph = s / rf
            return -(rf - o) * math.sin(ph), n0 + rf - (rf - o) * math.cos(ph)
        return s - pr, n0 + 2 * rf - o

    bm = bmesh.new()
    grids = []
    for o in (t / 2, -t / 2):
        g = []
        for av in a_vals:
            row = []
            for b in b_raw:
                be, n = along(b, o)
                row.append(bm.verts.new(point(av, be, n)))
            g.append(row)
        grids.append(g)
    grid_shell(bm, grids[0], grids[1])
    return a._finish(role, bm, swatch, keep=True)


# ------------------------------------------------------------------ assets
def bed_frame(lib, name, W, L, head_h, wood="walnut", fabric="fab_linen", nch=8):
    """Platform bed. W, L = old bed W, L (rail width, overall length); headboard posts stick out 0.15."""
    hx, hy = W / 2, L / 2
    with lib.asset(name, category="Beds", collision="Box") as a:
        # headboard: posts with caps, tapered legs below
        for sx in (-1, 1):
            a.rbox(f"Post{'L' if sx < 0 else 'R'}", (sx * hx - 0.15, hy - 0.42, 0.5), (sx * hx + 0.15, hy, head_h - 0.1),
                   wood, bev=0.04, seg=2)
            a.rbox(f"Cap{'L' if sx < 0 else 'R'}", (sx * hx - 0.18, hy - 0.45, head_h - 0.16),
                   (sx * hx + 0.18, hy + 0.03, head_h), wood, bev=0.05, seg=2)
            a.tube(f"PostLeg{'L' if sx < 0 else 'R'}", (sx * (hx + 0.03), hy - 0.18, 0), (sx * hx, hy - 0.21, 0.56),
                   0.065, 0.11, wood, seg=10)
        a.rbox("TopRail", (-hx + 0.13, hy - 0.38, head_h - 0.56), (hx - 0.13, hy - 0.05, head_h - 0.12), wood,
               bev=0.04, seg=2)
        a.rbox("Crown", (-hx + 0.16, hy - 0.43, head_h - 0.17), (hx - 0.16, hy + 0.01, head_h - 0.05), wood,
               bev=0.04, seg=2)
        a.rbox("BottomRail", (-hx + 0.13, hy - 0.38, 0.55), (hx - 0.13, hy - 0.06, 1.5), wood, bev=0.04, seg=2)
        a.rbox("BackBoard", (-hx + 0.13, hy - 0.3, 1.45), (hx - 0.13, hy - 0.1, head_h - 0.5), wood, bev=0.02)
        channel_panel(a, "Panel", fabric, -hx + 0.13, hx - 0.13, 1.48, head_h - 0.53, hy - 0.28, hy - 0.5, 0.13,
                      nch, rows=6)
        # platform: side + foot rails, tray lip round the mattress, hidden deck
        for sx in (-1, 1):
            side = "L" if sx < 0 else "R"
            x0, x1 = sorted((sx * (hx - 0.2), sx * hx))
            a.rbox(f"SideRail{side}", (x0, -hy + 0.19, 0.55), (x1, hy - 0.36, 1.42), wood, bev=0.04, seg=2)
            x0, x1 = sorted((sx * (hx - 0.1), sx * (hx + 0.03)))
            a.rbox(f"SideLip{side}", (x0, -hy - 0.02, 1.36), (x1, hy - 0.36, 1.52), wood, bev=0.035, seg=2)
        a.rbox("FootRail", (-hx, -hy, 0.55), (hx, -hy + 0.2, 1.42), wood, bev=0.04, seg=2)
        a.rbox("FootLip", (-hx + 0.095, -hy - 0.02, 1.36), (hx - 0.095, -hy + 0.08, 1.515), wood, bev=0.035, seg=2)
        a.rbox("Deck", (-hx + 0.15, -hy + 0.15, 1.25), (hx - 0.15, hy - 0.36, MATTRESS_Z), wood, bev=0.02)
        # tapered splayed legs (NightstandA style): foot corners and mid-sides, tops buried in the rails
        for sx in (-1, 1):
            side = "L" if sx < 0 else "R"
            a.tube(f"LegF{side}", (sx * (hx - 0.08), -hy + 0.08, 0), (sx * (hx - 0.15), -hy + 0.15, 0.62),
                   0.065, 0.11, wood, seg=10)
            a.tube(f"LegM{side}", (sx * (hx - 0.06), -0.3, 0), (sx * (hx - 0.13), -0.3, 0.62), 0.065, 0.11, wood,
                   seg=10)


def mattress(lib, name, W, L, swatch="bed_w"):
    """Mattress in frame space: half width W/2 - 0.12, from the foot (-L/2 + 0.1) to the headboard (L/2 - 0.64)."""
    hw = W / 2 - 0.12
    y0, y1 = -L / 2 + 0.1, L / 2 - 0.64
    T = MATTRESS_T
    prof = [(-0.2, 0), (-0.09, 0.0), (-0.035, 0.025), (-0.01, 0.065), (0, 0.1), (-0.01, 0.135), (-0.03, 0.17),
            (-0.022, 0.58), (-0.03, T - 0.17), (-0.01, T - 0.135), (0, T - 0.1), (-0.012, T - 0.065),
            (-0.045, T - 0.03), (-0.1, T - 0.006), (-0.17, T)]
    with lib.asset(name, category="Beds", collision="Box") as a:
        loft(a, "Body", swatch, prof, hw, (y1 - y0) / 2, 0.2, 4, c=(0, (y0 + y1) / 2, MATTRESS_Z))
    return hw, y0, y1


def pillow(lib, name, cx, cy, w, d=1.25, h=0.58, swatch="bed_w"):
    with lib.asset(name, category="Beds", collision="Box") as a:
        pillow_mesh(a, "CleanPillow", swatch, cx, cy, MATTRESS_Z + MATTRESS_T - 0.01, w, d, h)


def blanket(lib, name, hw, y_head, y_foot, swatch):
    with lib.asset(name, category="Beds", collision="Box") as a:
        blanket_mesh(a, "CleanBlanket", swatch, hw, y_head, y_foot, MATTRESS_Z + MATTRESS_T)


def placed(lib, frame, fc):
    """Remember where the last asset sits relative to its frame's pivot (written into its notes)."""
    rec = lib.assets[-1]
    lo, hi = bbox(rec["objects"])
    bc = [round((lo.x + hi.x) / 2 - fc[0], 3), round((lo.y + hi.y) / 2 - fc[1], 3), round(lo.z - fc[2], 3)]
    rec["notes"] = (f"Place on {frame}: bottom centre at {bc} from the frame pivot (studs, frame facing -Y). "
                    + rec["notes"]).strip()
    return {"asset": rec["name"], "frame": frame, "bottomCenter": bc}


def bed_set(lib, size, W, L, head_h, fabric, blanket_sw, pil_w, nch, layout):
    frame = f"Bed{size}A"
    bed_frame(lib, frame, W, L, head_h, fabric=fabric, nch=nch)
    flo, fhi = bbox(lib.assets[-1]["objects"])  # finish() puts the frame pivot at its bbox bottom centre
    fc = ((flo.x + fhi.x) / 2, (flo.y + fhi.y) / 2, flo.z)
    layout.append({"asset": frame, "frame": frame, "bottomCenter": [0, 0, 0]})
    hw, y0, y1 = mattress(lib, f"Mattress{size}A", W, L)
    layout.append(placed(lib, frame, fc))
    # pillows: one row against the headboard (old layout: 0.7 in from the frame head, 1.25 deep)
    py = L / 2 - 0.7 - 0.625
    pillow(lib, f"Pillow{size}A", -(pil_w / 2 + 0.05), py, pil_w)
    p = placed(lib, frame, fc)
    layout.append(p)
    layout.append({**p, "bottomCenter": [-p["bottomCenter"][0], p["bottomCenter"][1], p["bottomCenter"][2]]})
    # blanket: old head edge at frame head - 3.14 (queen, 2 pillow rows) / - 2.69 (single), down over the foot
    y_head = L / 2 - (3.14 if size == "Queen" else 2.69)
    blanket(lib, f"Blanket{size}A", hw, y_head, y0, blanket_sw)
    layout.append(placed(lib, frame, fc))


if __name__ == "__main__":
    lib = Library("gen_beds")
    layout = []
    bed_set(lib, "Queen", 7.6, 8.5, 5.0, "fab_linen", "blanket_m", 3.4, 8, layout)
    bed_set(lib, "Single", 5.6, 7.9, 4.6, "fab_grey", "blanket_2", 2.4, 6, layout)
    with open(os.path.join(lib.out, "gen_beds.layout.json"), "w", encoding="utf-8") as fh:
        json.dump(layout, fh, indent=1)
    lib.finish()
