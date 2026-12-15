"""F1 cabinets: case furniture with doors / drawers (ASSET_LIB.md 4.1).

Contents
- Bedroom: NightstandA (Phase 0, approved), NightstandB, NightstandC, DresserA, DresserB, DresserC
- Kitchen: KitchenBaseA (run piece), KitchenBaseEndL (left end), KitchenBaseCorner, KitchenSinkBase,
  KitchenCounterA (counter-only filler over the dishwasher), KitchenUpperL, KitchenUpperR, KitchenUpperFridge,
  KitchenIsland
- Bath: VanityDoubleA, VanityDoubleB, VanitySingleA (quartz top with integrated porcelain basins + faucets),
  LinenCabinetA
- Living / hall / office: SideboardA, TVConsoleA, TVConsoleB, TVUnitA, ConsoleA, ConsoleB, ConsoleC,
  FilingCabinetA
- Back of house (Big Boy Movies staff room): StaffLockerBank 22.5 x 1.8 x 8.05 (10 full-height 18" steel
  lockers), StaffLockerBank5 11.25 x 1.8 x 8.05 (5 lockers). Powder-coated blue-grey steel on a black plinth;
  each door has top + bottom pressed louvre vents, a brass number plate (blank, for a SurfaceGui number) and a
  chrome lift handle + padlock plate on the right. Doors are fixed (merged into one door mesh per bank, swatch
  locker_door); the dark recess plate behind them makes the door gaps read. Back flat against the wall (+Y).
Sizes and colours copy the old Suburban House (reference/suburban-house/HouseFurniture.py).

Brief
- Seen from standing height while vacuuming round them and wiping counters; kitchen pieces are seen close up.
- Style A, matching NightstandA: real proportions, small chamfers, walnut / oak / birch case goods on tapered
  splayed legs, painted shaker kitchen (sage, navy island), quartz counters, brass / chrome hardware.
- Kitchen: carcass 3.2 tall (0.35 recessed toe kick), 0.4 quartz counter -> counter surface 3.6 above the floor
  (old house zt / zc). Carcass depth 2.3, counter 2.45 deep (0.15 nose). Uppers 3.8 + 0.2 crown, hung with their
  bottom 5.8 above the floor (top 9.8), above-fridge upper 2.3 + 0.2 crown hung at 7.3.
- Silhouettes: kitchen = plain box with a thick light slab on top and a dark kick; dressers / sideboard = long
  low box on splayed legs; consoles = thin top on four tapered legs with an apron; vanity = navy/sage box with a
  pale top and two basins + gooseneck faucets.
- Joins: fronts sink 0.02 into the case, a dark recess plate behind each bay makes door / drawer gaps read as
  shadow, pull posts go into the fronts, legs go into the case bottom, counters overlap the carcass top, basins
  are lined into the counter cut-out.
- Doors / drawers do not animate in the old house, so they merge with the case (one mesh per swatch).
  NightstandA keeps its separate drawers (approved Phase 0 asset); B and C share its code.
- Cleaning: the old house cleans none of these surfaces. Countertops (CleanCounter) and vanity basins
  (CleanBasin1/2) are kept as separate meshes anyway, as the obvious wipe targets (same as A1's appliances).
- Budget: <= 2,500 tris each. Collision Box.
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "locker_body": ("6F7E8A", 0.4, 0.5, "SmoothPlastic", 0),   # StaffLockerBank powder-coated steel case
    "locker_door": ("8494A1", 0.38, 0.5, "SmoothPlastic", 0),  # StaffLockerBank doors (a shade lighter)
})

# kitchen metrics (old house build_kitchen: zt = 3.2 cabinet top, zc = 3.6 counter top)
K_TOP = 3.2      # carcass top / counter underside
K_CT = 3.6       # counter surface
K_KICK = 0.35    # toe kick height
K_FRONT = -1.1   # carcass front face
K_BACK = 1.2     # carcass back (wall)
K_NOSE = -1.25   # counter front edge
K_DRAWER = 0.72  # top drawer height in a base unit
SINK_OPEN = (2.36, 1.32, 0.21)  # countertop cut-out for KitchenSinkA (body 2.34 x 1.30, rim 2.60 x 1.80)
SINK_SHIFT = 0.13               # opening centre this far in front of the counter's depth centre


# ------------------------------------------------------------------ Phase 0 (unchanged)
def nightstand(lib, name, w=1.9, d=1.6, h=2.4, wood="walnut", front="walnut", pull="brass", legs=0.45):
    hx, hy = w / 2, d / 2
    with lib.asset(name, category="Storage", collision="Box") as a:
        # four tapered legs, splayed slightly outwards, tops buried in the case bottom
        for sx in (-1, 1):
            for sy in (-1, 1):
                top = (sx * (hx - 0.2), sy * (hy - 0.2), legs + 0.08)
                foot = (sx * (hx - 0.13), sy * (hy - 0.13), 0.0)
                a.tube(f"Leg{'L' if sx < 0 else 'R'}{'F' if sy < 0 else 'B'}", foot, top, 0.045, 0.075, wood, seg=10)
        # case and overhanging top
        a.rbox("Case", (-hx + 0.04, -hy + 0.06, legs), (hx - 0.04, hy - 0.02, h - 0.1), wood, bev=0.03, seg=2)
        a.rbox("Top", (-hx, -hy, h - 0.13), (hx, hy, h), wood, bev=0.035, seg=2)
        # dark recess behind the drawers so the gaps read as shadow
        fy = -hy + 0.06  # case front face
        a.rbox("Recess", (-hx + 0.1, fy - 0.01, legs + 0.06), (hx - 0.1, fy + 0.05, h - 0.17), "wood_dk")
        # two drawers (separate pieces), brass bar pull on each
        z0, z1 = legs + 0.08, h - 0.19
        mid = (z0 + z1) / 2
        for i, (dz0, dz1) in enumerate(((z0, mid - 0.025), (mid + 0.025, z1))):
            a.rbox(f"Drawer{i + 1}", (-hx + 0.08, fy - 0.07, dz0), (hx - 0.08, fy + 0.02, dz1), front, bev=0.025,
                   seg=2, keep=True)
            zc = (dz0 + dz1) / 2
            py = fy - 0.07
            a.tube(f"Pull{i + 1}", (-0.28, py - 0.13, zc), (0.28, py - 0.13, zc), 0.028, 0.028, pull, seg=10,
                   cap_round=1.0)
            for px in (-0.22, 0.22):
                a.tube(f"PullPost{i + 1}{'L' if px < 0 else 'R'}", (px, py + 0.02, zc), (px, py - 0.14, zc), 0.022,
                       0.022, pull, seg=8)


# ------------------------------------------------------------------ shape helpers
def rrect(cx, cy, w, d, r, k=3):
    """Rounded rectangle outline (CCW) centred on (cx, cy)."""
    r = max(0.004, min(r, 0.49 * w, 0.49 * d))
    pts = []
    for qx, qy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180),
                       (w / 2 - r, -d / 2 + r, 270)):
        for i in range(k + 1):
            ang = R(a0 + 90 * i / k)
            pts.append((cx + qx + r * math.cos(ang), cy + qy + r * math.sin(ang)))
    return pts


def offset_poly(pts, d):
    """Mitred offset of a CCW polygon: d > 0 grows it, d < 0 shrinks it."""
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2 = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        e1, e2 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n1, n2 = Vector((e1.y, -e1.x)), Vector((e2.y, -e2.x))
        k = d / max(0.2, 1 + n1.dot(n2))
        out.append(tuple(p1 + (n1 + n2) * k))
    return out


def slab(a, role, sw, outline, z0, z1, holes=(), bev=0.04):
    """Counter slab from a CCW outline with chamfered top / bottom edges and optional cut-outs (CCW too);
    cut-outs get a chamfer on their top edge."""
    bm = bmesh.new()

    def ring(pts, z):
        return [bm.verts.new((p[0], p[1], z)) for p in pts]

    def wall(r0, r1):
        n = len(r0)
        for i in range(n):
            bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))

    def edges(r):
        return [bm.edges.get((r[i], r[(i + 1) % len(r)])) for i in range(len(r))]

    rings = [ring(offset_poly(outline, -bev), z0), ring(outline, z0 + bev), ring(outline, z1 - bev),
             ring(offset_poly(outline, -bev), z1)]
    for r0, r1 in zip(rings, rings[1:]):
        wall(r0, r1)
    top, bot = edges(rings[-1]), edges(rings[0])
    for h in holes:
        hr = [ring(h, z0), ring(h, z1 - bev), ring(offset_poly(h, bev), z1)]
        for r0, r1 in zip(hr, hr[1:]):
            wall(r0, r1)
        top += edges(hr[-1])
        bot += edges(hr[0])
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=top, normal=(0, 0, 1))
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bot, normal=(0, 0, -1))
    return a._finish(role, bm, sw)


FACES = {"-Y": (1, -1), "+Y": (1, 1), "-X": (0, -1), "+X": (0, 1)}


def panel(a, role, lo, hi, sw, face="-Y", inset=0.0, depth=0.04, bev=0.03):
    """Door / drawer front: chamfered slab; inset > 0 makes a shaker door (recessed centre panel on 'face')."""
    lo, hi = Vector(lo), Vector(hi)
    h = (hi - lo) / 2
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * h.x, v.co.y * h.y, v.co.z * h.z))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bev, min(h) * 0.9), offset_type="OFFSET", segments=1,
                    profile=0.5, affect="EDGES", clamp_overlap=True)
    if inset > 0:
        bm.normal_update()
        ax, sg = FACES[face]
        f = max((f for f in bm.faces if f.normal[ax] * sg > 0.99), key=lambda f: f.calc_area())
        # frame ring, then a sloped 45-degree step down to the recessed centre panel (catches light)
        bmesh.ops.inset_individual(bm, faces=[f], thickness=inset - 0.04, depth=0)
        bmesh.ops.inset_individual(bm, faces=[f], thickness=0.04, depth=-depth)
    return a._finish(role, bm, sw, loc=(lo + hi) / 2)


def prism_x(a, role, prof, x0, x1, sw, bev=0.03):
    """A (y, z) profile (CCW seen from +X) extruded from x0 to x1, sharp edges chamfered."""
    bm = bmesh.new()
    r0 = [bm.verts.new((x0, y, z)) for y, z in prof]
    r1 = [bm.verts.new((x1, y, z)) for y, z in prof]
    n = len(prof)
    for i in range(n):
        bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
    bm.faces.new(r0[::-1])
    bm.faces.new(r1)
    bm.normal_update()
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
    bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES",
                    clamp_overlap=True)
    return a._finish(role, bm, sw)


def round_since(a, n0, angle=50):
    """Low-segment round parts (pulls, knobs, faucets): smooth across the 45-60 degree facets, keep real corners."""
    for ob in a.parts[n0:]:
        ob.data.set_sharp_from_angle(angle=R(angle))


def bar_pull(a, role, x, z, y_face, L, sw, vertical=False, out=0.11, r=0.026):
    """Round bar on two posts; posts go 0.05 into the front at y_face (reaches a shaker recess too)."""
    n0 = len(a.parts)
    _bar_pull(a, role, x, z, y_face, L, sw, vertical, out, r)
    round_since(a, n0, 65)


def _bar_pull(a, role, x, z, y_face, L, sw, vertical, out, r):
    py = y_face - out
    if vertical:
        a.tube(role, (x, py, z - L / 2), (x, py, z + L / 2), r, r, sw, seg=8)
        posts = [(x, z - L / 2 + 0.07), (x, z + L / 2 - 0.07)]
    else:
        a.tube(role, (x - L / 2, py, z), (x + L / 2, py, z), r, r, sw, seg=8)
        posts = [(x - L / 2 + 0.07, z), (x + L / 2 - 0.07, z)]
    for i, (px, pz) in enumerate(posts):
        a.tube(f"{role}Post{i}", (px, y_face + 0.05, pz), (px, py, pz), r * 0.7, r * 0.7, sw, seg=6)


def knob(a, role, x, z, y_face, sw, r=0.07):
    prof = [(0, -0.05), (r * 0.45, -0.05), (r * 0.45, 0.06), (r, 0.11), (0, 0.155)]
    n0 = len(a.parts)
    a.lathe(role, prof, sw, seg=8, loc=(x, y_face, z), rot=(R(90), 0, 0))
    round_since(a, n0)


def fronts(a, bays, xa, xb, za, zb, fy, sw, hw, style="slab", gap=0.06, t=0.08, door_pull="top", recess="wood_dk",
           tag="", grad=True, top_h=K_DRAWER, pull="bar"):
    """Fill the front plane y = fy between xa..xb, za..zb with bays of doors / drawers (facing -Y).
    bays: (kind, weight); kinds: drawers<n>, door, doors2, drawer_door, sink (false front over 2 doors),
    false_door (false front over 1 door), open. Returns [(kind, x0, x1)]."""
    tot = sum(w for _, w in bays)
    x = xa
    out = []
    inset = 0.17 if style == "shaker" else 0.0
    yf = fy - t
    for bi, (kind, wgt) in enumerate(bays):
        x0 = x
        x1 = x = x + (xb - xa) * wgt / tot
        out.append((kind, x0, x1))
        if kind == "open":
            continue
        if recess:
            a.rbox(f"Recess{tag}{bi}", (x0 + 0.01, fy - 0.012, za + 0.01), (x1 - 0.01, fy + 0.04, zb - 0.01), recess)
        cells = []  # x0, x1, z0, z1, what
        if kind.startswith("drawers"):
            n = int(kind[7:])
            ws = [1.0 + (0.12 * (n - 1 - i) if grad and n > 2 else 0) for i in range(n)]  # deeper drawers low
            z = za
            for w in ws:
                z1 = z + (zb - za) * w / sum(ws)
                cells.append((x0, x1, z, z1, "drawer"))
                z = z1
        else:
            zd = zb
            if kind in ("drawer_door", "sink", "false_door"):
                zd = zb - top_h
                cells.append((x0, x1, zd, zb, "drawer" if kind == "drawer_door" else "false"))
            if kind in ("doors2", "sink"):
                xm = (x0 + x1) / 2
                cells += [(x0, xm, za, zd, "doorR"), (xm, x1, za, zd, "doorL")]
            else:
                cells.append((x0, x1, za, zd, "doorR" if (x0 + x1) / 2 < 0.01 else "doorL"))
        for ci, (c0, c1, z0, z1, what) in enumerate(cells):
            c0, c1, z0, z1 = c0 + gap / 2, c1 - gap / 2, z0 + gap / 2, z1 - gap / 2
            role = f"Front{tag}{bi}{ci}"
            ins = inset if (what.startswith("door") or z1 - z0 > 0.75) else (0.1 if inset and what != "false" else 0)
            if what == "false" and inset:
                ins = 0.1
            panel(a, role, (c0, yf, z0), (c1, fy + 0.02, z1), sw, inset=min(ins, (z1 - z0) * 0.25), bev=0.03)
            zc = (z0 + z1) / 2
            if what == "drawer":
                L = max(0.4, min(0.75, 0.32 * (c1 - c0)))
                if pull == "knob":
                    knob(a, role + "Knob", (c0 + c1) / 2, zc, yf, hw)
                else:
                    bar_pull(a, role + "Pull", (c0 + c1) / 2, zc, yf, L, hw)
            elif what.startswith("door"):
                edge = ins / 2 if ins else 0.2
                px = c1 - edge if what == "doorR" else c0 + edge
                pz = {"top": z1 - 0.45, "bottom": z0 + 0.45, "mid": zc}[door_pull]
                if pull == "knob":
                    knob(a, role + "Knob", px, pz, yf, hw)
                else:
                    bar_pull(a, role + "Pull", px, pz, yf, 0.5, hw, vertical=True)
    return out


def splay_legs(a, hx, hy, top_z, wood, inset=0.2, r0=0.045, r1=0.075):
    """NightstandA legs: tapered, splayed out a little, tops buried in the case bottom."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            top = (sx * (hx - inset), sy * (hy - inset), top_z)
            foot = (sx * (hx - inset + 0.07), sy * (hy - inset + 0.07), 0.0)
            a.tube(f"Leg{'L' if sx < 0 else 'R'}{'F' if sy < 0 else 'B'}", foot, top, r0, r1, wood, seg=10)


# ------------------------------------------------------------------ case furniture (dressers, sideboard, TV)
def build_case(a, W, D, H, bays, wood, front, base="taper", base_h=0.45, hw="brass", style="slab", top_sw=None,
               top_t=0.13, over=0.05, recess="wood_dk", door_pull="top", base_sw="wood_dk", hollow_top=0.0,
               pull="bar", fy_in=0.0):
    """Case on a base with an overhanging top; returns (fy, bay list). hollow_top > 0 leaves the top of the
    case open that deep (four rails only) so a basin can drop in."""
    hx, hy = W / 2, D / 2
    top_sw = top_sw or wood
    cx0, cx1 = -hx + over, hx - over
    fy = -hy + over + 0.01 + fy_in
    zc0 = base_h
    zc1 = H - top_t + 0.03 if top_t else H
    # base
    if base == "taper":
        splay_legs(a, hx - over, hy - 0.03, base_h + 0.08, wood, inset=0.22)
    elif base == "plinth":
        a.rbox("Plinth", (cx0 + 0.1, fy + 0.18, 0), (cx1 - 0.1, hy - 0.1, base_h + 0.04), base_sw, bev=0.03)
    elif base == "metal":
        for sx in (-1, 1):
            x = sx * (hx - over - 0.35)
            a.rbox(f"Leg{'L' if sx < 0 else 'R'}", (x - 0.05, fy + 0.12, 0), (x + 0.05, hy - 0.14, base_h + 0.05),
                   "blk_metal", bev=0.03, seg=2)
            a.rbox(f"Foot{'L' if sx < 0 else 'R'}", (x - 0.08, fy + 0.1, 0), (x + 0.08, hy - 0.12, 0.05),
                   "blk_metal", bev=0.02)
    # top
    if top_t:
        a.rbox("Top", (-hx, -hy, H - top_t), (hx, hy, H), top_sw, bev=0.035, seg=2)
    # fronts first (to know where the open bays are)
    gap = 0.06
    xa, xb = cx0 + 0.07, cx1 - 0.07
    za, zb = zc0 + 0.07, zc1 - (0.1 if top_t else 0.07)
    lay = fronts(a, bays, xa, xb, za, zb, fy, front, hw, style=style, gap=gap, door_pull=door_pull, recess=recess,
                 pull=pull)
    zs = zc1 - hollow_top if hollow_top else zc1
    if not any(k == "open" for k, _, _ in lay):
        ci = 0.02 if hollow_top else 0.0  # hollow top: full-height side / back panels wrap the box (no seam)
        a.rbox("Case", (cx0 + ci, fy + ci / 2, zc0), (cx1 - ci, hy - 0.02 - ci, zs), wood, bev=0.03, seg=1)
    else:
        od = D * 0.62
        a.rbox("CaseBack", (cx0, fy + od - 0.02, zc0), (cx1, hy - 0.02, zs), wood, bev=0.03)
        a.rbox("CaseBottom", (cx0, fy, zc0), (cx1, hy - 0.02, zc0 + 0.12), wood, bev=0.03)
        a.rbox("CaseTop", (cx0, fy, zs - 0.12), (cx1, hy - 0.02, zs), wood, bev=0.03)
        # closed spans (merged runs of closed bays, end stiles included), open bays get 0.06 side walls
        spans, cur = [], [cx0, None]
        for k, x0, x1 in lay:
            if k == "open":
                spans.append((cur[0], x0 + 0.06))
                cur = [x1 - 0.06, None]
                a.rbox(f"Shelf{x0:.1f}", (x0 + 0.04, fy + 0.04, (zc0 + zs) / 2 - 0.04),
                       (x1 - 0.04, fy + od, (zc0 + zs) / 2 + 0.04), wood, bev=0.03)
        spans.append((cur[0], cx1))
        for i, (s0, s1) in enumerate(spans):
            a.rbox(f"CaseBlock{i}", (s0, fy, zc0), (s1, hy - 0.02, zs), wood, bev=0.03)
    if hollow_top:
        for nm, lo, hi in (("RailF", (cx0, fy, zs - 0.03), (cx1, fy + 0.08, zc1)),
                           ("RailB", (cx0, hy - 0.1, zc0), (cx1, hy - 0.02, zc1)),
                           ("RailL", (cx0, fy, zc0), (cx0 + 0.08, hy - 0.02, zc1)),
                           ("RailR", (cx1 - 0.08, fy, zc0), (cx1, hy - 0.02, zc1))):
            a.rbox(nm, lo, hi, wood, bev=0.02)
    return fy, lay


def case_asset(lib, name, W, D, H, bays, wood, front, category="Storage", notes="", **kw):
    with lib.asset(name, category=category, collision="Box", notes=notes) as a:
        build_case(a, W, D, H, bays, wood, front, **kw)


# ------------------------------------------------------------------ kitchen
def kitchen_base(lib, name, W, bays, kind="run", cab="cab_sage", hw="brass"):
    """Base unit: carcass 0..3.2 on a recessed kick, quartz counter 3.2..3.6, flush sides so units tile."""
    hx = W / 2
    notes = (f"Kitchen base unit {W} wide. Counter surface {K_CT} above the floor (carcass top {K_TOP}). "
             "Sides are flush so units butt together in a run. CleanCounter = wipe surface.")
    with lib.asset(name, category="Kitchen", collision="Box", notes=notes) as a:
        a.rbox("Kick", (-hx + 0.02, K_FRONT + 0.22, 0), (hx - 0.02, K_BACK - 0.05, K_KICK + 0.04), "wood_dk", bev=0.03)
        if kind == "sink":
            t = 0.07
            for nm, lo, hi in (("SideL", (-hx, K_FRONT, K_KICK), (-hx + t, K_BACK, K_TOP)),
                               ("SideR", (hx - t, K_FRONT, K_KICK), (hx, K_BACK, K_TOP)),
                               ("Back", (-hx, K_BACK - t, K_KICK), (hx, K_BACK, K_TOP)),
                               ("Deck", (-hx, K_FRONT, K_KICK), (hx, K_BACK, K_KICK + 0.12)),
                               ("RailF", (-hx, K_FRONT, K_TOP - 0.14), (hx, K_FRONT + 0.1, K_TOP)),
                               ("RailB", (-hx, K_BACK - 0.3, K_TOP - 0.14), (hx, K_BACK, K_TOP))):
                a.rbox(nm, lo, hi, cab, bev=0.03)
        else:
            a.rbox("Carcass", (-hx, K_FRONT, K_KICK), (hx, K_BACK, K_TOP), cab, bev=0.03)
        fronts(a, bays, -hx + 0.005, hx - 0.005, K_KICK + 0.08, K_TOP - 0.05, K_FRONT, cab, hw, style="shaker",
               gap=0.06, t=0.07, grad=False)
        x0 = -hx
        if kind == "endL":
            # finished end panel down to the floor, counter returns over it
            a.rbox("EndPanel", (-hx - 0.07, K_FRONT - 0.07, 0), (-hx + 0.02, K_BACK, K_TOP), cab, bev=0.03, seg=2)
            x0 = -hx - 0.07 - 0.1
        holes = []
        if kind == "sink":
            yc = (K_NOSE + K_BACK) / 2
            ow, od, orad = SINK_OPEN
            holes = [rrect(0, yc - SINK_SHIFT, ow, od, orad, 4)]
        slab(a, "CleanCounter", "quartz", [(x0, K_NOSE), (hx, K_NOSE), (hx, K_BACK), (x0, K_BACK)], K_TOP - 0.01,
             K_CT, holes=holes, bev=0.04)
    if kind == "sink":
        rec = lib.assets[-1]
        lo, hi = bbox(rec["objects"])
        cy = (K_NOSE + K_BACK) / 2 - SINK_SHIFT - (lo.y + hi.y) / 2
        rec["notes"] += (f" Sink cut-out {SINK_OPEN[0]} x {SINK_OPEN[1]} (corner r {SINK_OPEN[2]}) for KitchenSinkA "
                         f"(rim 2.60 x 1.80, body 2.34 x 1.30): opening centre at x 0, y {cy:+.3f} from the pivot "
                         f"({SINK_SHIFT} in front of the counter's depth centre); the sink rim sits on the counter "
                         f"surface at {K_CT}. Carcass is hollow under the opening (no faucet: A1's sink has one).")


def kitchen_corner(lib, name, cab="cab_sage", hw="brass"):
    """Inside-corner unit for an L: back arm along +Y wall, left arm along -X wall, bifold door in the notch."""
    S, dp = 3.6, K_BACK - K_FRONT  # outer square, carcass depth
    x_l, x_r = -S / 2, S / 2
    y_b, y_f = K_BACK, K_BACK - S           # back wall, front end of the left arm
    xn = x_l + dp                           # left arm front face (faces +X)
    with lib.asset(name, category="Kitchen", collision="Box",
                   notes=(f"Inside-corner base unit, {S} x {S} footprint, back (+Y) and left (-X) against the walls. "
                          "Runs continue to the right of the back arm and in front of the left arm (turned 90 deg). "
                          f"Counter surface {K_CT}. Bifold corner door. CleanCounter = wipe surface.")) as a:
        a.rbox("CarcassBack", (x_l, K_FRONT, K_KICK), (x_r, y_b, K_TOP), cab, bev=0.03)
        a.rbox("CarcassLeft", (x_l, y_f, K_KICK), (xn, K_FRONT + 0.05, K_TOP), cab, bev=0.03)
        a.rbox("KickBack", (x_l + 0.02, K_FRONT + 0.22, 0), (x_r - 0.02, y_b - 0.05, K_KICK + 0.04), "wood_dk", bev=0.03)
        a.rbox("KickLeft", (x_l + 0.05, y_f + 0.02, 0), (xn - 0.22, K_FRONT + 0.3, K_KICK + 0.04), "wood_dk", bev=0.03)
        z0, z1 = K_KICK + 0.11, K_TOP - 0.08
        a.rbox("Recess1", (xn + 0.01, K_FRONT - 0.012, z0 - 0.02), (x_r - 0.01, K_FRONT + 0.04, z1 + 0.02), "wood_dk")
        a.rbox("Recess2", (xn - 0.04, y_f + 0.01, z0 - 0.02), (xn + 0.012, K_FRONT - 0.01, z1 + 0.02), "wood_dk")
        panel(a, "Door1", (xn + 0.07, K_FRONT - 0.07, z0), (x_r - 0.03, K_FRONT + 0.02, z1), cab, inset=0.17)
        panel(a, "Door2", (xn - 0.02, y_f + 0.03, z0), (xn + 0.07, K_FRONT - 0.07, z1), cab, face="+X", inset=0.17)
        bar_pull(a, "Pull", xn + 0.3, z1 - 0.45, K_FRONT - 0.07, 0.5, hw, vertical=True)
        nx, ny = xn + 0.15, K_NOSE
        slab(a, "CleanCounter", "quartz", [(x_l, y_f), (nx, y_f), (nx, ny), (x_r, ny), (x_r, y_b), (x_l, y_b)],
             K_TOP - 0.01, K_CT, bev=0.04)


def kitchen_counter(lib, name, W):
    hx = W / 2
    with lib.asset(name, category="Kitchen", collision="Box",
                   notes=(f"Counter-only slab {W} wide, 0.4 thick: spans the dishwasher / gaps in a run. Place its "
                          f"pivot (bottom of the batten) {K_TOP - 0.12:.2f} above the floor so the surface is at {K_CT}.")) as a:
        a.rbox("Batten", (-hx + 0.05, K_BACK - 0.2, K_TOP - 0.12), (hx - 0.05, K_BACK, K_TOP), "wood_dk", bev=0.03)
        slab(a, "CleanCounter", "quartz", [(-hx, K_NOSE), (hx, K_NOSE), (hx, K_BACK), (-hx, K_BACK)], K_TOP - 0.01,
             K_CT, bev=0.04)


def kitchen_upper(lib, name, W, H=3.8, D=1.3, ndoor=2, cab="cab_sage", hw="brass", hang=5.8):
    hx, hy = W / 2, D / 2
    fy = -hy + 0.07
    with lib.asset(name, category="Kitchen", collision="Box", pivot="wall",
                   notes=(f"Wall cabinet, wall pivot (back centre): put the pivot on the wall {hang + (H + 0.2) / 2:.2f} above "
                          f"the floor (bottom {hang}, top {hang + H + 0.2:.1f}).")) as a:
        a.rbox("Carcass", (-hx, fy, 0), (hx, hy, H), cab, bev=0.03)
        fronts(a, [("doors2" if ndoor == 2 else "door", 1)], -hx + 0.03, hx - 0.03, 0.04, H - 0.04, fy, cab, hw,
               style="shaker", t=0.07, door_pull="bottom")
        # stepped crown
        a.rbox("Crown1", (-hx - 0.03, fy - 0.12, H - 0.02), (hx + 0.03, hy, H + 0.09), cab, bev=0.03)
        a.rbox("Crown2", (-hx - 0.08, fy - 0.19, H + 0.07), (hx + 0.08, hy, H + 0.2), cab, bev=0.04)


def kitchen_island(lib, name, W=7.6, D=3.1, cab="cab_navy", hw="brass"):
    hx, hy = W / 2, D / 2
    ob, of, os_ = 1.2, 0.15, 0.4  # counter overhang back (stools), front, sides
    with lib.asset(name, category="Kitchen", collision="Box",
                   notes=(f"Island {W} x {D} carcass, counter {W + 2 * os_:.1f} x {D + ob + of:.2f}, surface {K_CT}. "
                          f"Drawers / doors face -Y (kitchen side); stools go on the +Y side under the {ob} overhang. "
                          "Pivot is the bottom centre of the whole footprint (counter included). "
                          "CleanCounter = wipe surface.")) as a:
        a.rbox("Kick", (-hx + 0.2, -hy + 0.22, 0), (hx - 0.2, hy - 0.22, K_KICK + 0.04), "wood_dk", bev=0.03)
        a.rbox("Carcass", (-hx, -hy, K_KICK), (hx, hy, K_TOP), cab, bev=0.03)
        fronts(a, [("drawer_door", 1)] * 3, -hx + 0.05, hx - 0.05, K_KICK + 0.08, K_TOP - 0.05, -hy, cab, hw,
               style="shaker", t=0.07, grad=False)
        # fixed shaker panels on the seating side and the ends
        n = 3
        pw = (W - 0.2) / n
        for i in range(n):
            x0 = -hx + 0.1 + i * pw
            panel(a, f"BackPanel{i}", (x0 + 0.03, hy - 0.02, K_KICK + 0.08), (x0 + pw - 0.03, hy + 0.05, K_TOP - 0.08),
                  cab, face="+Y", inset=0.2)
        for sx in (-1, 1):
            x0, x1 = sorted((sx * (hx - 0.02), sx * (hx + 0.05)))
            panel(a, f"EndPanel{'L' if sx < 0 else 'R'}", (x0, -hy + 0.1, K_KICK + 0.08), (x1, hy - 0.1, K_TOP - 0.08),
                  cab, face="+X" if sx > 0 else "-X", inset=0.2)
        # corbels under the seating overhang, back into the carcass and up into the counter
        prof = [(hy - 0.05, K_TOP - 1.0), (hy + 0.12, K_TOP - 0.96)]
        for k in range(1, 6):
            t = k / 6
            prof.append((hy + 0.12 + 0.6 * math.sin(t * math.pi / 2), K_TOP - 0.96 + 0.9 * (1 - math.cos(t * math.pi / 2))))
        prof += [(hy + 0.75, K_TOP + 0.02), (hy - 0.05, K_TOP + 0.02)]
        for i, x in enumerate((-hx + 0.7, 0.0, hx - 0.7)):
            prism_x(a, f"Corbel{i}", prof, x - 0.09, x + 0.09, cab, bev=0.025)
        slab(a, "CleanCounter", "quartz", [(-hx - os_, -hy - of), (hx + os_, -hy - of), (hx + os_, hy + ob),
                                          (-hx - os_, hy + ob)], K_TOP - 0.01, K_CT, bev=0.04)


# ------------------------------------------------------------------ bathroom
def basin(a, role, sw, cx, cy, w, d, rc, ztop, depth, wall=0.05):
    """Integrated basin lining a counter cut-out: closed shell (outside hidden in the counter), drain added apart."""
    bm = bmesh.new()
    inner = [(-0.006, ztop), (-0.06, ztop - 0.14), (-0.2, ztop - depth + 0.09),
             (-0.34, ztop - depth)]
    outer = [(inner[0][0] + wall, ztop), (inner[2][0] + wall, inner[2][1] - wall), (inner[-1][0] + wall, ztop - depth - wall)]
    seq = outer[::-1] + inner
    rings = []
    for o, z in seq:
        rings.append([bm.verts.new((x, y, z)) for x, y in rrect(cx, cy, w + 2 * o, d + 2 * o, max(0.02, rc + o), 4)])
    n = len(rings[0])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1][::-1])
    return a._finish(role, bm, sw)


def vanity(lib, name, W, bays, cab, hw="brass", D=2.2, H=3.2, notes=""):
    hy = D / 2
    ct = 0.16
    with lib.asset(name, category="Bath", collision="Box",
                   notes=(f"Bathroom vanity, counter surface {H}. CleanCounter = quartz top, CleanBasin<n> = basins. "
                          + notes)) as a:
        fy, lay = build_case(a, W, D, H - ct + 0.02, bays, cab, cab, base="plinth", base_h=0.35, hw=hw,
                             style="shaker", top_t=0, over=0.04, recess="wood_dk", hollow_top=0.55, fy_in=0.06,
                             pull="knob")
        sinks = [(x0 + x1) / 2 for k, x0, x1 in lay if k in ("sink", "false_door")]
        bw, bd, br = 1.45, 0.95, 0.34
        by = -0.12
        holes = [rrect(x, by, bw, bd, br, 4) for x in sinks]
        hx = W / 2
        slab(a, "CleanCounter", "quartz", [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], H - ct, H, holes=holes,
             bev=0.035)
        zt = H
        for i, x in enumerate(sinks):
            zb = zt - 0.038 - 0.5  # basin floor
            n_f = len(a.parts) + 1
            basin(a, f"CleanBasin{i + 1}", "porcelain", x, by, bw, bd, br, zt - 0.038, 0.5)
            a.lathe(f"Drain{i}", [(0, zb - 0.02), (0.09, zb - 0.02), (0.09, zb + 0.015), (0.06, zb + 0.02),
                                  (0, zb + 0.02)], "chrome", seg=8, loc=(x, by, 0))
            # faucet: round base, tapered riser, arched spout (two straight runs meeting in a collar), side lever
            fyb = by + bd / 2 + 0.28
            a.lathe(f"FaucetBase{i}", [(0, zt - 0.02), (0.1, zt - 0.02), (0.1, zt + 0.03), (0.075, zt + 0.07),
                                       (0, zt + 0.07)], hw, seg=8, loc=(x, fyb, 0))
            top = zt + 0.8
            a.tube(f"FaucetRiser{i}", (x, fyb, zt + 0.04), (x, fyb, top), 0.05, 0.042, hw, seg=8)
            a.lathe(f"FaucetCollar{i}", [(0, top - 0.06), (0.055, top - 0.06), (0.055, top + 0.06), (0, top + 0.06)],
                    hw, seg=8, loc=(x, fyb, 0))
            a.tube(f"FaucetSpout{i}", (x, fyb + 0.01, top), (x, fyb - 0.42, top - 0.06), 0.04, 0.036, hw, seg=8)
            a.tube(f"FaucetTip{i}", (x, fyb - 0.41, top - 0.02), (x, fyb - 0.41, top - 0.2), 0.042, 0.042, hw, seg=8)
            # single lever on top of the collar, pointing back
            a.tube(f"FaucetLever{i}", (x, fyb, top + 0.03), (x, fyb + 0.28, top + 0.13), 0.028, 0.02, hw, seg=6)
            round_since(a, n_f)


def linen_cabinet(lib, name, W=3.0, D=1.6, H=7.0, sw="paint_w", hw="brass"):
    hx, hy = W / 2, D / 2
    fy = -hy + 0.1
    with lib.asset(name, category="Bath", collision="Box",
                   notes="Tall linen cabinet: two drawers under two shaker doors, plinth and stepped crown.") as a:
        a.rbox("Plinth", (-hx + 0.1, fy + 0.12, 0), (hx - 0.1, hy - 0.06, 0.4), sw, bev=0.03)
        a.rbox("Case", (-hx + 0.04, fy, 0.35), (hx - 0.04, hy - 0.02, H - 0.2), sw, bev=0.03)
        a.rbox("Crown1", (-hx, fy - 0.1, H - 0.23), (hx, hy, H - 0.1), sw, bev=0.035)
        a.rbox("Crown2", (-hx - 0.06, fy - 0.16, H - 0.12), (hx + 0.06, hy, H), sw, bev=0.04)
        fronts(a, [("drawers2", 1)], -hx + 0.11, hx - 0.11, 0.45, 2.95, fy, sw, hw, style="shaker", tag="D", grad=False)
        fronts(a, [("doors2", 1)], -hx + 0.11, hx - 0.11, 2.95, H - 0.3, fy, sw, hw, style="shaker", tag="U",
               door_pull="bottom")


# ------------------------------------------------------------------ hall / office
def console_table(lib, name, W, D, H, wood, n_drawers=1, shelf=True, hw="brass", notes=""):
    hx, hy = W / 2, D / 2
    li = 0.16  # leg centre inset
    with lib.asset(name, category="Living", collision="Box", notes=notes) as a:
        a.rbox("Top", (-hx, -hy, H - 0.14), (hx, hy, H), wood, bev=0.04, seg=2)
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * (hx - li), sy * (hy - li)
                a.rbox(f"Leg{'L' if sx < 0 else 'R'}{'F' if sy < 0 else 'B'}", (x - 0.05, y - 0.05, 0),
                       (x + 0.05, y + 0.05, H - 0.12), wood, bev=0.03, taper=(1.65, 1.65))
        za, zb = H - 0.62, H - 0.12
        ya = -hy + li - 0.04
        a.rbox("ApronF", (-hx + li, ya, za), (hx - li, ya + 0.08, zb), wood, bev=0.03)
        a.rbox("ApronB", (-hx + li, hy - li - 0.04, za), (hx - li, hy - li + 0.04, zb), wood, bev=0.03)
        for sx in (-1, 1):
            x = sx * (hx - li)
            a.rbox(f"Apron{'L' if sx < 0 else 'R'}", (x - 0.04, -hy + li, za), (x + 0.04, hy - li, zb), wood, bev=0.03)
        dw = (W - 2 * li - 0.3) / n_drawers
        for i in range(n_drawers):
            x0 = -hx + li + 0.15 + i * dw
            a.rbox(f"Recess{i}", (x0 - 0.02, ya - 0.012, za + 0.05), (x0 + dw + 0.02, ya + 0.04, zb - 0.05), "wood_dk")
            panel(a, f"Drawer{i}", (x0 + 0.03, ya - 0.06, za + 0.07), (x0 + dw - 0.03, ya + 0.02, zb - 0.07), wood)
            knob(a, f"Knob{i}", x0 + dw / 2, (za + zb) / 2, ya - 0.06, hw)
        if shelf:
            a.rbox("Shelf", (-hx + li - 0.02, -hy + li - 0.02, 0.5), (hx - li + 0.02, hy - li + 0.02, 0.6), wood,
                   bev=0.03)
        else:
            for sx in (-1, 1):
                x = sx * (hx - li)
                a.rbox(f"Stretcher{'L' if sx < 0 else 'R'}", (x - 0.035, -hy + li, 0.45), (x + 0.035, hy - li, 0.55),
                       wood, bev=0.03)
            a.rbox("StretcherM", (-hx + li, -0.035, 0.45), (hx - li, 0.035, 0.55), wood, bev=0.03)


def filing_cabinet(lib, name, W=1.8, D=2.3, H=4.4):
    hx, hy = W / 2, D / 2
    fy = -hy + 0.07
    with lib.asset(name, category="Office", collision="Box",
                   notes="Three-drawer steel filing cabinet (old Office_FilingCabinet).") as a:
        a.rbox("Kick", (-hx + 0.1, fy + 0.1, 0), (hx - 0.1, hy - 0.1, 0.2), "black", bev=0.03)
        a.rbox("Body", (-hx, fy, 0.15), (hx, hy, H), "steel_dk", bev=0.04, seg=2)
        a.rbox("Recess", (-hx + 0.06, fy - 0.012, 0.22), (hx - 0.06, fy + 0.04, H - 0.08), "panel_dk")
        dh = (H - 0.34) / 3
        for i in range(3):
            z0 = 0.25 + i * dh
            z1 = z0 + dh - 0.06
            yf = fy - 0.07
            panel(a, f"Drawer{i}", (-hx + 0.08, yf, z0), (hx - 0.08, fy + 0.02, z1), "steel", bev=0.035)
            zc = z1 - 0.42
            bar_pull(a, f"Pull{i}", 0, zc, yf, 0.62, "chrome", out=0.09, r=0.03)
            a.rbox(f"LabelFrame{i}", (-0.3, yf - 0.03, zc + 0.14), (0.3, yf + 0.02, zc + 0.32), "chrome", bev=0.015)
            a.rbox(f"Label{i}", (-0.25, yf - 0.04, zc + 0.17), (0.25, yf - 0.02, zc + 0.29), "paint_w")
        a.lathe("Lock", [(0, 0), (0.07, 0), (0.07, 0.05), (0.05, 0.07), (0, 0.07)], "chrome", seg=10,
                loc=(hx - 0.3, fy - 0.07 + 0.02, H - 0.25), rot=(R(90), 0, 0))


# ------------------------------------------------------------------ staff lockers
def louvre(a, role, x0, x1, fy, z0, n, sw, h=0.12, d=0.045):
    """Pressed louvre vent: n hoods stacked up from z0 on a face at y = fy (front -Y). Each hood slopes out and
    down from the face to a lip; its open underside (facing down) reads as the dark slot. Back sits 0.03 inside."""
    prof = [(fy + 0.03, z0)]
    for k in range(n):
        zk = z0 + k * h
        prof += [(fy, zk), (fy - d, zk + 0.02), (fy, zk + h)] if k == 0 else [(fy - d, zk + 0.02), (fy, zk + h)]
    prof.append((fy + 0.03, z0 + n * h))
    prof = prof[::-1]   # CCW seen from +X is fixed by recalc anyway; keep a consistent loop
    bm = bmesh.new()
    r0 = [bm.verts.new((x0, y, z)) for y, z in prof]
    r1 = [bm.verts.new((x1, y, z)) for y, z in prof]
    m = len(prof)
    for i in range(m):
        bm.faces.new((r0[i], r0[(i + 1) % m], r1[(i + 1) % m], r1[i]))
    bm.faces.new(r0[::-1])
    bm.faces.new(r1)
    return a._finish(role, bm, sw)


def locker_bank(lib, name, n=10, BW=2.25, D=1.8, H=8.05):
    W = n * BW
    hx, yf, yb = W / 2, -D / 2, D / 2
    with lib.asset(name, category="Storage", collision="Box",
                   notes=f"Bank of {n} full-height steel staff lockers ({BW} wide each), back (+Y) to the wall. "
                         "Doors are fixed (one merged door mesh); number plates are blank brass (SurfaceGui target)."
                   ) as a:
        cy = yf + 0.24                             # case front face (doors + handles stay inside the depth D)
        a.rbox("Plinth", (-hx + 0.04, cy + 0.08, 0.0), (hx - 0.04, yb - 0.04, 0.45), "black", bev=0.03)
        a.rbox("Top", (-hx, cy - 0.04, H - 0.12), (hx, yb, H), "locker_body", bev=0.03)
        a.rbox("Case", (-hx + 0.015, cy, 0.4), (hx - 0.015, yb, H - 0.1), "locker_body", bev=0.04)
        a.rbox("Recess", (-hx + 0.07, cy - 0.02, 0.5), (hx - 0.07, cy + 0.03, H - 0.2), "panel_dk")
        dy0, dy1 = cy - 0.09, cy - 0.01           # door slab (front, back): back sits into the recess plate
        dz0, dz1 = 0.55, H - 0.25
        for i in range(n):
            x0 = -hx + i * BW + 0.05
            x1 = -hx + (i + 1) * BW - 0.05
            xc = (x0 + x1) / 2
            a.rbox(f"Door{i}", (x0, dy0, dz0), (x1, dy1, dz1), "locker_door", bev=0.03)
            for j, z in enumerate((dz0 + 0.3, dz1 - 0.3 - 5 * 0.12)):
                louvre(a, f"Louvre{i}{j}", xc - 0.62, xc + 0.62, dy0, z, 5, "locker_door")
            # blank brass number plate under the top vents
            pz = dz1 - 0.3 - 5 * 0.12 - 0.32
            a.rbox(f"Number{i}", (xc - 0.24, dy0 - 0.025, pz - 0.11), (xc + 0.24, dy0 + 0.01, pz + 0.11), "brass",
                   bev=0.02)
            # chrome lift handle on a padlock plate, right-hand side (hinges left)
            hxp, hz = x1 - 0.3, 4.1
            a.rbox(f"Plate{i}", (hxp - 0.1, dy0 - 0.03, hz - 0.36), (hxp + 0.1, dy0 + 0.01, hz + 0.3), "chrome",
                   bev=0.02)
            a.rbox(f"Lift{i}", (hxp - 0.07, dy0 - 0.15, hz - 0.08), (hxp + 0.07, dy0 - 0.02, hz + 0.06), "chrome",
                   bev=0.03)
            a.rbox(f"Hasp{i}", (hxp - 0.035, dy0 - 0.1, hz - 0.3), (hxp + 0.035, dy0 - 0.02, hz - 0.18), "chrome",
                   bev=0.015)


# ------------------------------------------------------------------ build
if __name__ == "__main__":
    lib = Library("gen_cabinets")
    # bedroom
    nightstand(lib, "NightstandA")
    nightstand(lib, "NightstandB", w=1.7, h=2.3, wood="oak", front="birch")
    nightstand(lib, "NightstandC", w=1.7, h=2.3, wood="walnut", front="birch")
    case_asset(lib, "DresserA", 5.0, 1.6, 3.6, [("drawers3", 1), ("drawers3", 1)], "birch", "paint_w",
               base="plinth", base_h=0.4, base_sw="birch", notes="Painted cottage dresser (old Bedroom2_Dresser).")
    case_asset(lib, "DresserB", 5.0, 1.6, 3.6, [("drawers3", 1), ("drawers3", 1)], "walnut", "birch",
               base="taper", base_h=0.45, notes="Walnut dresser, birch drawers (old Bedroom3_Dresser).")
    case_asset(lib, "DresserC", 6.0, 1.6, 3.6, [("drawers3", 1)] * 3, "walnut", "walnut",
               base="taper", base_h=0.45, notes="Wide walnut dresser, matches NightstandA (old Master_Dresser).")
    # kitchen
    kitchen_base(lib, "KitchenBaseA", 2.4, [("drawer_door", 1)])
    kitchen_base(lib, "KitchenBaseEndL", 2.4, [("drawer_door", 1)], kind="endL")
    kitchen_corner(lib, "KitchenBaseCorner")
    kitchen_base(lib, "KitchenSinkBase", 3.6, [("sink", 1)], kind="sink")
    kitchen_counter(lib, "KitchenCounterA", 2.4)
    kitchen_upper(lib, "KitchenUpperL", 4.6)
    kitchen_upper(lib, "KitchenUpperR", 3.1)
    kitchen_upper(lib, "KitchenUpperFridge", 3.0, H=2.3, D=2.6, hang=7.3)
    kitchen_island(lib, "KitchenIsland")
    # bath
    vanity(lib, "VanityDoubleA", 6.0, [("sink", 2.3), ("drawers3", 1.25), ("sink", 2.3)], "cab_sage",
           notes="Old Bath2_Vanity.")
    vanity(lib, "VanityDoubleB", 6.0, [("sink", 2.3), ("drawers3", 1.25), ("sink", 2.3)], "walnut",
           notes="Old MasterBath_Vanity.")
    vanity(lib, "VanitySingleA", 3.6, [("sink", 2.2), ("drawers3", 1.2)], "cab_navy", hw="chrome",
           notes="Single-basin size for small bathrooms.")
    linen_cabinet(lib, "LinenCabinetA")
    # living / dining / hall / office
    case_asset(lib, "SideboardA", 6.0, 1.6, 3.2, [("door", 1), ("drawers3", 0.9), ("door", 1)], "walnut", "walnut",
               category="Living", base="taper", base_h=0.5, notes="Dining sideboard (old Dining_Sideboard).")
    case_asset(lib, "TVConsoleA", 6.2, 1.6, 2.0, [("door", 1), ("open", 1), ("door", 1)], "walnut", "birch",
               category="Living", base="metal", base_h=0.4, top_t=0.1,
               notes="Low TV console, open media shelf in the middle (old Living_TVConsole).")
    case_asset(lib, "TVConsoleB", 5.6, 1.6, 2.0, [("door", 1), ("drawers2", 1), ("door", 1)], "walnut", "birch",
               category="Living", base="taper", base_h=0.4, top_t=0.1, notes="Bedroom TV console (old Master_TVConsole).")
    case_asset(lib, "TVUnitA", 6.6, 1.55, 2.2, [("doors2", 1), ("doors2", 1)], "oak", "birch", category="Living",
               base="plinth", base_h=0.3, top_t=0.1, notes="Family-room TV unit on a dark plinth (old Family_TVUnit).")
    console_table(lib, "ConsoleA", 4.0, 1.4, 3.0, "walnut", 1, True,
                  notes="Hall / foyer console with lower shelf (old Foyer_Console, StairHall_Console).")
    console_table(lib, "ConsoleB", 4.0, 1.4, 3.0, "oak", 2, True, notes="Two-drawer hall console (old Hall_Console).")
    console_table(lib, "ConsoleC", 4.0, 1.3, 3.0, "oak", 2, False,
                  notes="Slim console with H-stretchers (old UpperHall_SideTable).")
    filing_cabinet(lib, "FilingCabinetA")
    # back of house (Big Boy Movies)
    locker_bank(lib, "StaffLockerBank", 10)
    locker_bank(lib, "StaffLockerBank5", 5)
    lib.finish()
