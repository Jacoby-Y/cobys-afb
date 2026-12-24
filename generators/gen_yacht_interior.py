"""Mini Yacht interior: salon, galley, cabins, heads (Cleaning Contracts ocean pack, map MiniYacht).

Brief
- 78 ft motor yacht, 1.5 studs/ft. Seen in first person from standing height, right up close in narrow cabins.
- Boat joinery: varnished teak carcasses with radiused corners on a recessed navy toe kick, framed doors and
  drawers on a dark reveal, flush chrome push-button latches, a raised fiddle rail round every top, louvred
  locker doors, everything built in. Cream upholstery, navy accents, chrome pedestals bolted to the sole.
- Every piece matches its box in the blockout (footprint) and faces -Y; backs are flat for a bulkhead.
- Soft surfaces, glass, basins and bowls are separate Clean* meshes.
- Placement notes per asset are in the manifest; gen_bath.ShowerStallA is reused with YachtShowerGrate on its tray.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
from lib_common import Library, R  # noqa: E402
import gen_bath as H  # noqa: E402
import gen_beds as B  # noqa: E402
import gen_upholstery as U  # noqa: E402

CAT = "YachtInterior"
TEAK, DARK, NAVY, CREAM = "teak", "wood_dk", "sea_navy", "sea_canvas"
KICK = 0.3


# ------------------------------------------------------------------ joinery helpers
def rr(x0, x1, y0, y1, r, z):
    return H.RR((x1 - x0) / 2, (y1 - y0) / 2, r, z, (x0 + x1) / 2, (y0 + y1) / 2)


def block(a, role, x0, x1, y0, y1, z0, z1, sw, r=0.12, e=0.03, k=3, keep=False):
    """Solid with radiused vertical corners (r) and a small chamfer (e) top and bottom."""
    return H.loft(a, role, [rr(x0 + e, x1 - e, y0 + e, y1 - e, max(r - e, 0.01), z0), rr(x0, x1, y0, y1, r, z0 + e),
                            rr(x0, x1, y0, y1, r, z1 - e), rr(x0 + e, x1 - e, y0 + e, y1 - e, max(r - e, 0.01), z1)],
                  sw, k=k, cap0=True, cap1=True, wn=True, keep=keep)


def fiddle(a, role, x0, x1, y0, y1, z, h=0.13, w=0.1, r=0.14, sw=TEAK):
    """Raised lip round a top that stops things sliding off at sea."""
    c = 0.025
    return H.loft(a, role, [rr(x0, x1, y0, y1, r, z - 0.03), rr(x0, x1, y0, y1, r, z + h - c),
                            rr(x0 + c, x1 - c, y0 + c, y1 - c, r - c, z + h),
                            rr(x0 + w - c, x1 - w + c, y0 + w - c, y1 - w + c, max(r - w + c, 0.03), z + h),
                            rr(x0 + w, x1 - w, y0 + w, y1 - w, max(r - w, 0.02), z + h - c),
                            rr(x0 + w, x1 - w, y0 + w, y1 - w, max(r - w, 0.02), z - 0.03)], sw, k=3)


def leaf(a, role, x0, x1, z0, z1, y, sw=TEAK, t=0.07, frame=0.2, sink=0.035, keep=False):
    """Door or drawer front standing t proud of the plane y (front = -Y), with a sunk centre panel."""
    bm = bmesh.new()

    def ring(ins, yy):
        return [bm.verts.new((x, yy, z)) for x, z in ((x0 + ins, z0 + ins), (x1 - ins, z0 + ins),
                                                      (x1 - ins, z1 - ins), (x0 + ins, z1 - ins))]
    f = min(frame, (x1 - x0) * 0.24, (z1 - z0) * 0.24)
    rows = [ring(0, y + 0.02), ring(0, y - t + 0.025), ring(0.025, y - t)]
    if sink:
        rows += [ring(f, y - t), ring(f + 0.03, y - t + sink)]
    for p, q in zip(rows, rows[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((p[i], p[j], q[j], q[i]))
    bm.faces.new(rows[-1])
    bm.faces.new(rows[0][::-1])
    return a._finish(role, bm, sw, keep=keep)


def louvre(a, role, x0, x1, z0, z1, y, t=0.08, frame=0.2):
    """Louvred locker door: stiles and rails round tilted slats over a dark back."""
    y0, y1 = y - t, y + 0.02
    zm = (z0 + z1) / 2
    for s, (xa, xb) in (("L", (x0, x0 + frame)), ("R", (x1 - frame, x1))):
        a.rbox(f"{role}Stile{s}", (xa, y0, z0), (xb, y1, z1), TEAK, bev=0.02)
    for s, (za, zb) in (("B", (z0, z0 + frame * 1.3)), ("M", (zm - 0.12, zm + 0.12)), ("T", (z1 - frame, z1))):
        a.rbox(f"{role}Rail{s}", (x0 + frame - 0.01, y0 + 0.006, za), (x1 - frame + 0.01, y1, zb), TEAK, bev=0.015)
    for s, za, zb in (("Lo", z0 + frame * 1.3, zm - 0.12), ("Hi", zm + 0.12, z1 - frame)):
        n = max(3, round((zb - za) / 0.2))
        p = (zb - za) / n
        for i in range(n):
            zc = za + p * (i + 0.5)
            a.rbox(f"{role}Slat{s}{i}", (x0 + frame - 0.02, y - 0.05, zc - p * 0.56), (x1 - frame + 0.02, y - 0.02, zc + p * 0.56),
                   TEAK, bev=0.0, rot=(R(-20), 0, 0))


def latch(a, role, x, z, y):
    """Flush chrome push-button latch on a face at y."""
    H.disc(a, role, (x, y + 0.01, z), (0, -1, 0), [(0.075, 0), (0.075, 0.025), (0.05, 0.035), (0.04, 0.02)], "chrome", k=3)


def reveal(a, role, x0, x1, z0, z1, y):
    a.rbox(role, (x0, y - 0.012, z0), (x1, y + 0.03, z1), DARK)


def carcass(a, W, D, H_, top="teak", fid=True, tt=0.13, yb=None, set_=0.1):
    """Toe kick, body and top. Returns the y of the body's front plane."""
    hx, hy = W / 2, D / 2
    a.rbox("Kick", (-hx + 0.12, -hy + set_ + 0.22, 0), (hx - 0.12, hy - 0.03, KICK + 0.03), NAVY, bev=0.02)
    block(a, "Body", -hx + 0.05, hx - 0.05, -hy + set_, hy, KICK, H_ - tt + 0.02, TEAK)
    block(a, "Top", -hx, hx, -hy, hy, H_ - tt, H_, top, r=0.16, e=0.035)
    if fid:
        fiddle(a, "Fiddle", -hx + 0.02, hx - 0.02, -hy + 0.02, hy - 0.01, H_)
    return -hy + set_


def fronts(a, y, x0, x1, z0, z1, cols, tag="", gap=0.05):
    """Fronts over one dark reveal. cols: (width share, [(height share, kind)] bottom to top);
    kind = drawer | doorL | doorR | louvreL | louvreR (L/R = the hinge side; the latch sits opposite)."""
    reveal(a, f"Reveal{tag}", x0, x1, z0, z1, y)
    tw = sum(c[0] for c in cols)
    x = x0
    for i, (w, rows) in enumerate(cols):
        xa, xb = x, x + (x1 - x0) * w / tw
        x = xb
        th = sum(q[0] for q in rows)
        z = z0
        for j, (h, kind) in enumerate(rows):
            za, zb = z, z + (z1 - z0) * h / th
            z = zb
            n = f"{tag}{i}{j}"
            p = (xa + gap / 2, xb - gap / 2, za + gap / 2, zb - gap / 2)
            if kind.startswith("louvre"):
                louvre(a, f"Door{n}", *p, y)
            else:
                leaf(a, f"Front{n}", *p, y, frame=0.13 if kind == "drawer" else 0.22)
            if kind.startswith("mirror"):
                a.rbox(f"CleanMirror{i}", (p[0] + 0.2, y - 0.055, p[2] + 0.2), (p[1] - 0.2, y - 0.02, p[3] - 0.2), "mirror")
            if kind == "drawer":
                latch(a, f"Latch{n}", (xa + xb) / 2, (za + zb) / 2, y - 0.036)
            else:
                lx = xb - 0.15 if kind.endswith("L") else xa + 0.15
                latch(a, f"Latch{n}", lx, min((za + zb) / 2, 3.7), y - 0.071)


def cushion(a, role, x0, x1, y0, y1, z0, z1, sw=CREAM, n=(2, 2, 1)):
    U.put(a, role, U.soft_box((x1 - x0, y1 - y0, z1 - z0), 0.13, n=n, crown=0.07, sag=0.35, bulge=0.02, pipe=0.028,
                              pipe_pts=(2, 2), pipe_sides=4), sw, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def back_cushion(a, role, c, w, h, t, spin=0, tilt=9, sw=CREAM):
    """Upright cushion centred at c; spin 0 faces -Y, -90 faces -X."""
    ob = U.put(a, role, U.soft_box((w, h, t), 0.15, n=(2, 2, 1), crown=0.08, sag=-0.3, bulge=0.02, bottom_crown=0.1,
                                   pipe=0.028, pipe_pts=(2, 2), pipe_sides=4), sw, c)
    ob.rotation_euler = (Matrix.Rotation(R(spin), 3, "Z") @ Matrix.Rotation(R(90 - tilt), 3, "X")).to_euler()


SEAT0, SEAT1 = 1.02, 1.58


def berth_base(a, x0, x1, y0, y1, ndraw, back_h, kick=(1, 1)):
    """Teak settee box with drawers in the front, and a panelled back with a cap rail."""
    a.rbox("Kick", (x0 + 0.12 * kick[0], y0 + 0.25, 0), (x1 - 0.12 * kick[1], y1 - 0.03, KICK + 0.03), NAVY, bev=0.02)
    block(a, "Base", x0, x1, y0 + 0.08, y1, KICK, SEAT0 + 0.03, TEAK, r=0.1)
    fronts(a, y0 + 0.08, x0 + 0.14, x1 - 0.14, KICK + 0.08, SEAT0 - 0.06, [(1, [(1, "drawer")])] * ndraw, tag="F")
    a.rbox("BackPanel", (x0 + 0.02, y1 - 0.16, SEAT0 - 0.05), (x1 - 0.02, y1, back_h - 0.04), TEAK, bev=0.02)
    a.rbox("BackCap", (x0, y1 - 0.26, back_h - 0.1), (x1, y1, back_h), TEAK, bev=0.035, seg=2)


# ------------------------------------------------------------------ seating
def sofa_l(lib):
    note = "Main run of the salon L. Its -Y right end (viewer's right) is the corner: butt YachtSofaReturn against the front there."
    with lib.asset("YachtSofa", CAT, "Default", note) as a:
        hx, hy, bh = 6.3, 1.95, 2.6
        berth_base(a, -hx, hx, -hy, hy, 4, bh)
        a.rbox("SideBack", (hx - 0.16, -hy + 0.02, SEAT0 - 0.05), (hx, hy - 0.1, bh - 0.04), TEAK, bev=0.02)
        a.rbox("SideCap", (hx - 0.26, -hy, bh - 0.1), (hx, hy - 0.1, bh - 0.002), TEAK, bev=0.035, seg=2)
        a.rbox("EndArm", (-hx, -hy + 0.02, SEAT0 - 0.05), (-hx + 0.24, hy - 0.05, 2.12), TEAK, bev=0.06, seg=2)
        xs = [-hx + 0.24, -hx + 3.25, -hx + 6.13, 2.7]
        for i in range(3):
            cushion(a, f"CleanSeat{i + 1}", xs[i], xs[i + 1], -hy, hy - 0.62, SEAT0, SEAT1)
            back_cushion(a, f"CleanBack{i + 1}", ((xs[i] + xs[i + 1]) / 2, hy - 0.5, 2.14), xs[i + 1] - xs[i] - 0.02, 1.25, 0.5)
        cushion(a, "CleanSeat4", 2.7, hx - 0.15, -hy, hy - 0.62, SEAT0, SEAT1)
        back_cushion(a, "CleanBack4", (4.1, hy - 0.5, 2.14), 2.75, 1.25, 0.5)
        back_cushion(a, "CleanBack5", (hx - 0.5, -0.25, 2.14), 3.3, 1.25, 0.5, spin=-90)
    with lib.asset("YachtSofaReturn", CAT, "Default", "Short leg of the L; back rest on +X, open back (+Y) meets YachtSofa.") as a:
        hx, hy = 1.8, 1.5
        a.rbox("Kick", (-hx + 0.25, -hy + 0.2, 0), (hx - 0.03, hy, KICK + 0.03), NAVY, bev=0.02)
        block(a, "Base", -hx + 0.08, hx, -hy + 0.08, hy, KICK, SEAT0 + 0.03, TEAK, r=0.1)
        fronts(a, -hy + 0.08, -hx + 0.25, hx - 0.17, KICK + 0.08, SEAT0 - 0.06, [(1, [(1, "drawer")])], tag="F")
        a.rbox("SideBack", (hx - 0.16, -hy + 0.02, SEAT0 - 0.05), (hx, hy, bh - 0.04), TEAK, bev=0.02)
        a.rbox("SideCap", (hx - 0.26, -hy, bh - 0.1), (hx, hy, bh), TEAK, bev=0.035, seg=2)
        cushion(a, "CleanSeat", -hx, hx - 0.15, -hy, hy, SEAT0, SEAT1)
        back_cushion(a, "CleanBack", (hx - 0.5, 0, 2.14), 2.96, 1.25, 0.5, spin=-90)


def bench(lib, name, W, D, bh, nseat, note=""):
    with lib.asset(name, CAT, "Default", note) as a:
        hx, hy = W / 2, D / 2
        berth_base(a, -hx, hx, -hy, hy, 2, bh)
        sd = (W - 0.06) / nseat
        for i in range(nseat):
            x0 = -hx + 0.03 + i * sd
            cushion(a, f"CleanSeat{i + 1}", x0, x0 + sd, -hy, hy - 0.52, SEAT0, SEAT1)
            back_cushion(a, f"CleanBack{i + 1}", (x0 + sd / 2, hy - 0.42, (SEAT1 + bh) / 2 - 0.02), sd - 0.02, bh - SEAT1 + 0.08, 0.4, tilt=7)


# ------------------------------------------------------------------ tables
def pedestal(a, tag, x, y, z1, r=0.17):
    a.lathe(f"Ped{tag}", [(0, 0), (0.62, 0), (0.62, 0.04), (0.55, 0.075), (0.3, 0.11), (r + 0.03, 0.2), (r, 0.3), (r, z1 - 0.2),
                          (r + 0.06, z1 - 0.12), (0.5, z1 - 0.04), (0.5, z1 + 0.02), (0, z1 + 0.02)], "chrome", seg=20, loc=(x, y, 0))
    for i in range(4):
        q = math.tau * (i + 0.5) / 4
        a.tube(f"Bolt{tag}{i}", (x + 0.47 * math.cos(q), y + 0.47 * math.sin(q), 0.07), (x + 0.47 * math.cos(q), y + 0.47 * math.sin(q), 0.115),
               0.05, 0.04, "steel_dk", seg=6)


def table(lib, name, W, D, H_, peds, note=""):
    with lib.asset(name, CAT, "Default", note) as a:
        hx, hy = W / 2, D / 2
        block(a, "Top", -hx, hx, -hy, hy, H_ - 0.27, H_ - 0.11, TEAK, r=0.38, e=0.04, k=5)
        fiddle(a, "Fiddle", -hx + 0.01, hx - 0.01, -hy + 0.01, hy - 0.01, H_ - 0.11, h=0.11, w=0.12, r=0.37)
        # holly-and-dark inlay band just inside the fiddle, and planking lines
        z = H_ - 0.11
        for tag, ins, w, sw in (("Dk", 0.3, 0.1, DARK), ("Lt", 0.335, 0.03, "birch")):
            up = 0.008 if tag == "Dk" else 0.014
            H.loft(a, f"Inlay{tag}", [rr(-hx + ins, hx - ins, -hy + ins, hy - ins, 0.2, z - 0.01),
                                      rr(-hx + ins, hx - ins, -hy + ins, hy - ins, 0.2, z + up),
                                      rr(-hx + ins + w, hx - ins - w, -hy + ins + w, hy - ins - w, 0.12, z + up),
                                      rr(-hx + ins + w, hx - ins - w, -hy + ins + w, hy - ins - w, 0.12, z - 0.01)], sw, k=3)
        for i, (x, y) in enumerate(peds):
            a.rbox(f"Cleat{i}", (x - 0.6, y - 0.6, H_ - 0.36), (x + 0.6, y + 0.6, H_ - 0.25), TEAK, bev=0.03)
            pedestal(a, i, x, y, H_ - 0.36)


# ------------------------------------------------------------------ salon / cabin storage
def tv_cabinet(lib):
    with lib.asset("YachtTVCabinet", CAT, "Default", "TV on a lift out of the top; CleanScreen is the glass.") as a:
        W, D, h = 9.9, 2.33, 2.6
        y = carcass(a, W, D, h)
        fronts(a, y, -4.75, 4.75, 0.42, h - 0.24, [(1.3, [(1, "doorL")]), (1.3, [(1, "doorR")]), (2, [(1, "drawer"), (1, "drawer")]),
                                                   (1.3, [(1, "doorL")]), (1.3, [(1, "doorR")])])
        a.rbox("LiftPlate", (-3.0, 0.1, h - 0.01), (3.0, 0.75, h + 0.05), DARK, bev=0.02)
        for sx in (-1, 1):
            a.rbox(f"LiftPost{sx + 1}", (sx * 1.2 - 0.12, 0.42, h), (sx * 1.2 + 0.12, 0.56, h + 1.6), "steel_dk", bev=0.02)
        z0 = h + 0.24
        a.rbox("TV", (-2.85, 0.22, z0), (2.85, 0.44, z0 + 3.25), "panel_dk", bev=0.045, seg=2)
        a.rbox("CleanScreen", (-2.76, 0.205, z0 + 0.14), (2.76, 0.26, z0 + 3.16), "screen", bev=0.01)
        a.rbox("SoundBar", (-1.9, -0.62, h - 0.01), (1.9, -0.2, h + 0.25), "panel_dk", bev=0.08, seg=2)
        a.rbox("SoundGrille", (-1.75, -0.635, h + 0.05), (1.75, -0.58, h + 0.19), "black", bev=0.02)


def dresser(lib, name, W, D, mirror):
    with lib.asset(name, CAT, "Default") as a:
        h = 3.5
        y = carcass(a, W, D, h)
        rows = [(1.15, "drawer"), (1, "drawer"), (0.8, "drawer")]
        fronts(a, y, -W / 2 + 0.2, W / 2 - 0.2, 0.42, h - 0.24, [(1, rows), (1, rows)] if mirror else [(1, rows), (0.9, [(1, "louvreL")]), (1, rows)])
        if mirror:
            hx, yb = 2.1, D / 2
            z0, z1 = h - 0.02, h + 3.2
            a.rbox("MirrorBack", (-hx + 0.1, yb - 0.14, z0 + 0.1), (hx - 0.1, yb - 0.02, z1 - 0.1), TEAK, bev=0.01)
            for s, lo, hi in (("L", (-hx, yb - 0.24, z0), (-hx + 0.24, yb, z1)), ("R", (hx - 0.24, yb - 0.24, z0), (hx, yb, z1)),
                              ("T", (-hx + 0.05, yb - 0.23, z1 - 0.24), (hx - 0.05, yb - 0.005, z1 - 0.005)),
                              ("B", (-hx + 0.05, yb - 0.23, z0 + 0.12), (hx - 0.05, yb - 0.005, z0 + 0.36))):
                a.rbox(f"Mirror{s}", lo, hi, TEAK, bev=0.04, seg=2)
            a.rbox("CleanMirror", (-hx + 0.2, yb - 0.17, z0 + 0.3), (hx - 0.2, yb - 0.12, z1 - 0.2), "mirror", bev=0.0)


def nightstand(lib):
    with lib.asset("YachtNightstand", CAT, "Default") as a:
        y = carcass(a, 2.4, 2.25, 2.2)
        fronts(a, y, -1.0, 1.0, 0.42, 1.97, [(1, [(1.4, "doorL"), (0.8, "drawer")])])


def locker(lib, name, W, D, h, cols, x_in=0.2, note=""):
    """Full-height built-in: kick, body, crown moulding to the deckhead, fronts."""
    with lib.asset(name, CAT, "Box", note) as a:
        hx, hy = W / 2, D / 2
        a.rbox("Kick", (-hx + 0.12, -hy + 0.32, 0), (hx - 0.12, hy - 0.03, KICK + 0.03), NAVY, bev=0.02)
        block(a, "Body", -hx + 0.05, hx - 0.05, -hy + 0.1, hy, KICK, h - 0.2, TEAK, r=0.14)
        block(a, "Crown", -hx, hx, -hy, hy, h - 0.27, h, TEAK, r=0.18, e=0.07)
        fronts(a, -hy + 0.1, -hx + x_in, hx - x_in, 0.42, h - 0.38, cols)


def wardrobe_large(lib):
    """Master wardrobe: louvred outer doors, two mirrored centre doors, drawers below."""
    dr = (1.25, "drawer")
    locker(lib, "YachtWardrobeLarge", 8.1, 3.0, 8.0, [(1, [dr, (5.5, k)]) for k in ("louvreL", "mirrorL", "mirrorR", "louvreR")],
           note="CleanMirror1 / CleanMirror2 = the two mirrored doors.")


# ------------------------------------------------------------------ galley
def galley(lib):
    W, D, h = 10.05, 3.0, 3.6
    sx, sy = 2.78, -0.04
    with lib.asset("YachtGalleyCounter", CAT, "Default", "Sink cut-out at x +2.78 (viewer's right), y -0.04: drop YachtGalleySink in (its pivot 0.70 "
                   "below the counter top). YachtCooktop sits on the top at x -2.09 over the oven.") as a:
        hx, hy = W / 2, D / 2
        y = -hy + 0.2
        a.rbox("Kick", (-hx + 0.03, y + 0.22, 0), (hx - 0.03, hy - 0.03, KICK + 0.03), NAVY, bev=0.02)
        block(a, "Body", -hx + 0.03, hx - 0.03, y, hy, KICK, h - 0.8, TEAK, r=0.08)
        for s, (x0, x1) in (("L", (-hx + 0.03, sx - 1.15)), ("R", (sx + 1.15, hx - 0.03))):   # leave the sink bay open
            a.rbox(f"Upper{s}", (x0, y + 0.002, h - 0.84), (x1, hy - 0.002, h - 0.15), TEAK, bev=0.01)
        a.rbox("UpperF", (sx - 1.2, y + 0.004, h - 0.84), (sx + 1.2, y + 0.14, h - 0.15), TEAK, bev=0.01)
        top = a.rbox("Top", (-hx, -hy, h - 0.17), (hx, hy, h), "quartz", bev=0.04, seg=2)
        cut = block(a, "Cut", sx - 1.0, sx + 1.0, sy - 0.8, sy + 0.8 - 0.15, h - 0.5, h + 0.3, "quartz", r=0.2)
        H.bool_cut(a, top, cut)
        a.rbox("Splash", (-hx, hy - 0.12, h - 0.02), (hx, hy, h + 0.38), "quartz", bev=0.03)
        for i, (x0, x1) in enumerate(((-hx + 0.02, -3.5), (-0.68, 1.55))):   # fiddles along the open front edge
            a.rbox(f"Fid{i}", (x0, -hy + 0.02, h - 0.02), (x1, -hy + 0.12, h + 0.1), TEAK, bev=0.03)
        z0, z1 = 0.42, h - 0.24
        fronts(a, y, -4.9, -3.36, z0, z1, [(1, [(2.4, "doorL"), (1, "drawer")])], "A")
        fronts(a, y, -0.84, 1.28, z0, z1, [(1, [(1.3, "drawer"), (1, "drawer"), (0.8, "drawer")])], "B")
        fronts(a, y, 1.32, 4.24, z0, z1, [(1, [(1, "doorL")]), (1, [(1, "doorR")])], "C")
        fronts(a, y, 4.28, 4.92, z0, z1, [(1, [(1, "doorR")])], "D")
        # oven under the cooktop
        ox0, ox1 = -3.3, -0.9
        a.rbox("Oven", (ox0, y - 0.05, z0), (ox1, y + 0.05, z1), "steel", bev=0.03)
        a.rbox("OvenPanel", (ox0 + 0.05, y - 0.08, z1 - 0.5), (ox1 - 0.05, y, z1 - 0.05), "panel_dk", bev=0.02)
        a.rbox("OvenClock", (-2.32, y - 0.087, z1 - 0.36), (-1.88, y - 0.05, z1 - 0.2), "display")
        for i, kx in enumerate((-3.02, -2.7, -1.5, -1.18)):
            H.disc(a, f"OvenKnob{i}", (kx, y - 0.075, z1 - 0.28), (0, -1, 0), [(0.09, 0), (0.08, 0.09), (0.06, 0.1)], "chrome", k=3)
        a.rbox("OvenDoor", (ox0 + 0.05, y - 0.11, z0 + 0.12), (ox1 - 0.05, y, z1 - 0.55), "steel", bev=0.03)
        a.rbox("CleanOvenGlass", (ox0 + 0.35, y - 0.12, z0 + 0.42), (ox1 - 0.35, y - 0.06, z1 - 1.1), "screen", bev=0.01)
        rail(a, "OvenBar", ox0 + 0.25, ox1 - 0.25, y - 0.11, z1 - 0.78, 0.12)
    with lib.asset("YachtGalleySink", CAT, "Default", "Pivot is the basin underside: 0.70 below the counter top. Faucet at the back.") as a:
        z = 0.7
        # flange over the cut-out, basin below it
        H.loft(a, "Rim", [rr(-0.91, 0.91, -0.75, 0.55, 0.18, z - 0.005), rr(-1.2, 1.2, -1.02, 0.98, 0.2, z - 0.005), rr(-1.2, 1.2, -1.02, 0.98, 0.2, z + 0.02),
                          rr(-1.17, 1.17, -0.99, 0.95, 0.18, z + 0.045), rr(-0.92, 0.92, -0.76, 0.56, 0.2, z + 0.045),
                          rr(-0.89, 0.89, -0.73, 0.53, 0.18, z + 0.02)], "steel", k=4)
        H.loft(a, "CleanBasin", [rr(-0.89, 0.89, -0.73, 0.53, 0.18, z + 0.02), rr(-0.85, 0.85, -0.69, 0.49, 0.18, 0.2),
                                 rr(-0.75, 0.75, -0.59, 0.39, 0.14, 0.1), rr(-0.12, 0.12, -0.22, 0.02, 0.12, 0.07)], "steel", k=4, cap1=True)
        H.loft(a, "Shell", [rr(-0.8, 0.8, -0.64, 0.44, 0.16, 0.0), rr(-0.93, 0.93, -0.77, 0.57, 0.18, 0.12),
                            rr(-0.93, 0.93, -0.77, 0.57, 0.18, z + 0.01)], "steel_dk", k=4, cap0=True)
        H.disc(a, "Drain", (0, -0.1, 0.065), (0, 0, 1), [(0.17, 0), (0.17, 0.02), (0.12, 0.03), (0.1, 0.015)], "chrome")
        H.disc(a, "TapBase", (0, 0.77, z + 0.04), (0, 0, 1), [(0.14, 0), (0.14, 0.05), (0.09, 0.09), (0.075, 0.3)], "chrome")
        a.sweep("Tap", [(0, 0.77, z + 0.25), (0, 0.77, z + 1.1), (0, 0.45, z + 1.45), (0, 0.08, z + 1.2), (0, 0.04, z + 0.95)], 0.05, "chrome", res=5)
        a.tube("TapLever", (0.06, 0.77, z + 0.26), (0.36, 0.74, z + 0.36), 0.035, 0.026, "chrome", seg=8, cap_round=0.7)
        U_ = Vector((0.62, 0.77, z + 0.04))
        H.disc(a, "SoapPump", U_, (0, 0, 1), [(0.09, 0), (0.09, 0.04), (0.045, 0.07), (0.045, 0.22), (0.07, 0.24), (0.06, 0.3)], "chrome", k=3)
    with lib.asset("YachtCooktop", CAT, "Default", "Marine gas hob with a chrome pot rail; sits on the counter top.") as a:
        a.rbox("Glass", (-1.27, -1.05, 0), (1.27, 1.05, 0.09), "panel_dk", bev=0.035, seg=2)
        for i, (x, yy, r) in enumerate(((-0.6, 0.42, 0.3), (0.6, 0.42, 0.24), (-0.6, -0.36, 0.24), (0.6, -0.36, 0.32))):
            H.disc(a, f"Burner{i}", (x, yy, 0.08), (0, 0, 1), [(r, 0), (r, 0.05), (r * 0.8, 0.07), (r * 0.75, 0.11), (r * 0.6, 0.125)], "steel_dk", k=4)
            for j in range(4):
                q = math.pi / 2 * j + math.pi / 4
                c, s = math.cos(q), math.sin(q)
                a.rbox(f"Grate{i}{j}", (x + c * 0.27 - 0.22, yy + s * 0.27 - 0.025, 0.2), (x + c * 0.27 + 0.22, yy + s * 0.27 + 0.025, 0.25),
                       "black", bev=0.01, rot=(0, 0, q))
                a.tube(f"GrateLeg{i}{j}", (x + c * 0.45, yy + s * 0.45, 0.07), (x + c * 0.45, yy + s * 0.45, 0.24), 0.025, 0.025, "black", seg=6)
        for i, x in enumerate((-0.78, -0.26, 0.26, 0.78)):
            H.disc(a, f"Knob{i}", (x, -0.88, 0.08), (0, 0, 1), [(0.09, 0), (0.08, 0.1), (0.06, 0.12)], "chrome", k=3)
        z = 0.42
        H.bent_pipe(a, "PotRail", [(-1.18, -0.68, 0.06), (-1.18, -0.68, z), (-1.18, 0.96, z), (1.18, 0.96, z), (1.18, -0.68, z), (1.18, -0.68, 0.06)],
                    0.035, 0.12, "chrome", seg=8, nb=4)
        for i, x in enumerate((-1.18, 1.18)):
            a.tube(f"RailPost{i}", (x, 0.92, 0.06), (x, 0.92, z), 0.03, 0.03, "chrome", seg=8)
    with lib.asset("YachtGalleyFridge", CAT, "Box", "Built-in stainless fridge-freezer in a teak surround.") as a:
        hx, hy, h = 1.875, 1.835, 7.0
        y = -hy + 0.18
        a.rbox("Kick", (-hx + 0.05, y + 0.2, 0), (hx - 0.05, hy - 0.03, KICK + 0.03), NAVY, bev=0.02)
        block(a, "Body", -hx, hx, y, hy, KICK, h, TEAK, r=0.1)
        reveal(a, "Reveal", -hx + 0.17, hx - 0.17, 0.42, 6.05, y)
        for s, z0, z1 in (("Freezer", 0.46, 2.28), ("Door", 2.34, 6.01)):
            a.rbox(s, (-hx + 0.2, y - 0.1, z0), (hx - 0.2, y + 0.02, z1), "steel", bev=0.045, seg=2)
        rail(a, "FreezerBar", -1.2, 1.2, y - 0.1, 2.0, 0.1)
        vx = -hx + 0.48
        a.tube("DoorBar", (vx, y - 0.19, 2.75), (vx, y - 0.19, 4.9), 0.045, 0.045, "chrome", seg=10, cap_round=0.6)
        for i, z in enumerate((2.95, 4.7)):
            a.tube(f"DoorBarPost{i}", (vx, y - 0.08, z), (vx, y - 0.19, z), 0.035, 0.035, "chrome", seg=8)
        a.rbox("Display", (0.5, y - 0.108, 5.3), (1.1, y - 0.09, 5.55), "panel_dk", bev=0.0)
        a.rbox("DisplayLit", (0.62, y - 0.114, 5.37), (0.98, y - 0.1, 5.48), "display")
        reveal(a, "VentBack", -hx + 0.17, hx - 0.17, 6.2, 6.8, y)
        for i in range(5):
            a.rbox(f"Vent{i}", (-hx + 0.15, y - 0.05, 6.2 + i * 0.12), (hx - 0.15, y - 0.01, 6.32 + i * 0.12), TEAK, bev=0.0, rot=(R(-25), 0, 0))


def rail(a, role, x0, x1, y, z, out):
    """Horizontal chrome bar on two standoffs in front of a face at y."""
    a.tube(role, (x0, y - out + 0.03, z), (x1, y - out + 0.03, z), 0.045, 0.045, "chrome", seg=10, cap_round=0.6)
    for i, x in enumerate((x0 + 0.18, x1 - 0.18)):
        a.tube(f"{role}Post{i}", (x, y + 0.02, z), (x, y - out + 0.03, z), 0.035, 0.035, "chrome", seg=8)


def washer_dryer(lib):
    with lib.asset("YachtWasherDryerStack", CAT, "Box", "Slim stacked pair in a teak trim; built into the passage bulkhead with the trim on the wall face.") as a:
        hx, hy, h = 1.06, 1.5, 7.0
        yf = -hy + 0.12
        for s, x0, x1 in (("L", -hx - 0.13, -hx + 0.03), ("R", hx - 0.03, hx + 0.13)):
            a.rbox(f"Trim{s}", (x0, -hy + 0.05, 0), (x1, -hy + 0.3, h), TEAK, bev=0.03)
        a.rbox("TrimT", (-hx - 0.13, -hy + 0.045, h - 0.16), (hx + 0.13, -hy + 0.305, h + 0.02), TEAK, bev=0.03)
        a.rbox("Kick", (-hx, yf + 0.05, 0), (hx, hy, 0.3), NAVY, bev=0.02)
        for k, z0 in ((0, 0.28), (1, 3.58)):
            z1 = z0 + 3.27
            t = "Washer" if k == 0 else "Dryer"
            a.rbox(t, (-hx, yf, z0), (hx, hy, z1), "appliance", bev=0.05, seg=2)
            a.rbox(f"{t}Panel", (-hx + 0.08, yf - 0.02, z1 - 0.6), (hx - 0.08, yf + 0.05, z1 - 0.1), "panel_dk", bev=0.02)
            a.rbox(f"{t}Lit", (0.2, yf - 0.03, z1 - 0.45), (0.72, yf, z1 - 0.27), "display")
            H.disc(a, f"{t}Dial", (-0.45, yf - 0.01, z1 - 0.35), (0, -1, 0), [(0.17, 0), (0.16, 0.08), (0.13, 0.1)], "chrome", k=4)
            zc = z0 + 1.38
            H.disc(a, f"{t}Ring", (0, yf + 0.01, zc), (0, -1, 0), [(0.86, 0), (0.86, 0.06), (0.8, 0.1), (0.64, 0.1), (0.6, 0.05)], "chrome", k=7)
            H.disc(a, f"CleanGlass{t}", (0, yf + 0.0, zc), (0, -1, 0), [(0.63, 0.05), (0.6, 0.09), (0.4, 0.14), (0.15, 0.155)], "screen", k=7, keep=True)
            a.rbox(f"{t}Pull", (0.66, yf - 0.14, zc - 0.2), (0.78, yf - 0.02, zc + 0.2), "steel_dk", bev=0.03)


# ------------------------------------------------------------------ berths
def berth(lib, name, W, L, head_h, blanket, fdraw, sdraw, pillows, accent=None, lamps=2, note=""):
    """Built-in island berth: teak plinth with drawers, mattress in a lipped tray, padded headboard. Head +Y."""
    with lib.asset(name, CAT, "Default", note) as a:
        hx, hy = W / 2, L / 2
        zd, T = 1.42, 1.05
        yh = hy - 0.42                       # headboard front
        a.rbox("Kick", (-hx + 0.25, -hy + 0.3, 0), (hx - 0.25, hy - 0.05, KICK + 0.03), NAVY, bev=0.02)
        block(a, "Base", -hx + 0.08, hx - 0.08, -hy + 0.08, hy - 0.1, KICK, zd - 0.05, TEAK, r=0.3, k=4)
        block(a, "Deck", -hx, hx, -hy, hy - 0.05, zd - 0.12, zd + 0.02, TEAK, r=0.38, e=0.04, k=4)
        fronts(a, -hy + 0.08, -hx + 0.45, hx - 0.45, 0.4, zd - 0.17, [(1, [(1, "drawer")])] * fdraw, "F")
        for side in sdraw:                   # side drawers: built facing -Y, turned onto the side
            n0 = len(a.parts)
            fronts(a, 0, -1.7, 1.7, 0.4, zd - 0.17, [(1, [(1, "drawer")])] * 2, "SL" if side < 0 else "SR")
            M = Matrix.Translation((side * (hx - 0.08), -hy * 0.25, 0)) @ Matrix.Rotation(R(90 * side), 4, "Z")
            bpy.context.view_layer.update()
            for ob in a.parts[n0:]:
                ob.matrix_world = M @ ob.matrix_world
        hw = hx - 0.3
        y0, y1 = -hy + 0.3, yh + 0.04
        prof = [(-0.1, 0), (-0.02, 0.04), (0, 0.1), (-0.02, 0.17), (-0.02, T - 0.17), (0, T - 0.1), (-0.045, T - 0.03), (-0.17, T)]
        B.loft(a, "CleanMattress", "bed_w", prof, hw, (y1 - y0) / 2, 0.2, 3, c=(0, (y0 + y1) / 2, zd), keep=True)
        zt = zd + T
        B.blanket_mesh(a, "CleanBlanket", blanket, hw - 0.048, y1 - 2.75, y0 + 0.048, zt - 0.048, t=0.09, rr=0.2, drop=0.62, fold=0.75,
                       flat_a=8, flat_b=8)
        # headboard: teak frame, channel-tufted pad, cap shelf with a fiddle edge
        for s, x0, x1 in (("L", -hx, -hx + 0.24), ("R", hx - 0.24, hx)):
            a.rbox(f"Head{s}", (x0, yh, zd - 0.1), (x1, hy, head_h - 0.04), TEAK, bev=0.05, seg=2)
        a.rbox("HeadBack", (-hx + 0.1, hy - 0.2, zd - 0.1), (hx - 0.1, hy - 0.01, head_h - 0.05), TEAK, bev=0.01)
        a.rbox("HeadCap", (-hx - 0.0, yh - 0.05, head_h - 0.16), (hx, hy, head_h), TEAK, bev=0.045, seg=2)
        B.channel_panel(a, "CleanHeadboard", CREAM, -hx + 0.22, hx - 0.22, zd + 0.3, head_h - 0.14, hy - 0.15, yh + 0.12, 0.13,
                        max(4, round(W / 1.05)), rows=5)
        for i, (px, py, pw, tilt) in enumerate(pillows):
            ob = B.pillow_mesh(a, f"CleanPillow{i + 1}", "bed_w", 0, 0, 0, pw, 1.65, 0.62, ns=12, nt=8)
            ob.data.transform(Matrix.Translation((px, yh - py, zt - 0.02 + (0.55 if tilt else 0))) @ Matrix.Rotation(R(tilt), 4, "X"))
        if accent:
            ob = B.pillow_mesh(a, "CleanAccent", accent, 0, 0, 0, 2.6, 1.1, 0.55, ns=12, nt=8)
            ob.data.transform(Matrix.Translation((0, yh - 2.2, zt + 0.42)) @ Matrix.Rotation(R(48), 4, "X"))
        for i in range(lamps):               # swivel reading lamps under the cap
            x = (-1 if i == 0 else 1) * (hx - 0.5)
            z = head_h - 0.42
            H.disc(a, f"LampRose{i}", (x, yh + 0.13, z), (0, -1, 0), [(0.11, 0), (0.11, 0.13), (0.07, 0.17)], "brass", k=3)
            a.tube(f"LampArm{i}", (x, yh, z), (x, yh - 0.2, z + 0.06), 0.025, 0.025, "brass", seg=6)
            H.loft(a, f"LampHead{i}", [H.C(0.05, -0.12), H.C(0.075, -0.08), H.C(0.13, 0.14), H.C(0.115, 0.14), H.C(0.06, 0.0)], "brass", k=3,
                   cap0=True, cap1=True, M=H.aim((x, yh - 0.22, z + 0.06), (0, -0.5, -0.86)))


# ------------------------------------------------------------------ heads
def vanity(lib, name, W, D):
    with lib.asset(name, CAT, "Default", "CleanBasin and CleanMirror are the cleaning surfaces; back flat to the bulkhead.") as a:
        hx, hy, h = W / 2, D / 2, 3.4
        y = -hy + 0.1
        by, ry = -0.12, min(0.62, hy - 0.45)
        a.rbox("Kick", (-hx + 0.12, y + 0.22, 0), (hx - 0.12, hy - 0.03, KICK + 0.03), NAVY, bev=0.02)
        block(a, "Body", -hx + 0.05, hx - 0.05, y, hy, KICK, h - 0.75, TEAK)
        for s, lo, hi in (("F", (-hx + 0.06, y + 0.01, h - 0.8), (hx - 0.06, y + 0.14, h - 0.12)),
                          ("L", (-hx + 0.055, y + 0.05, h - 0.8), (-hx + 0.2, hy - 0.01, h - 0.12)),
                          ("R", (hx - 0.2, y + 0.05, h - 0.8), (hx - 0.055, hy - 0.01, h - 0.12))):
            a.rbox(f"Apron{s}", lo, hi, TEAK, bev=0.01)
        top = a.rbox("Top", (-hx, -hy, h - 0.16), (hx, hy, h), "quartz", bev=0.04, seg=2)
        sf = ry / 0.85
        cut = H.loft(a, "Cut", [H.C(0.85, h - 0.5, 0, by, sf, sf), H.C(0.85, h + 0.3, 0, by, sf, sf)], "quartz", k=7, cap0=True, cap1=True)
        H.bool_cut(a, top, cut)
        prof = [(0.93, h - 0.005), (0.93, h + 0.03), (0.88, h + 0.05), (0.82, h + 0.03)]
        H.loft(a, "Rim", [H.C(r, z, 0, by, sf, sf) for r, z in prof], "porcelain", k=7)
        H.loft(a, "CleanBasin", H.smooth([H.C(r, z, 0, by, sf, sf) for r, z in ((0.82, h + 0.03), (0.78, h - 0.12), (0.62, h - 0.38), (0.34, h - 0.52), (0.1, h - 0.55))], 2),
               "porcelain", k=7, cap1=True)
        H.disc(a, "Drain", (0, by, h - 0.555), (0, 0, 1), [(0.1, 0), (0.1, 0.02), (0.07, 0.03)], "chrome", k=3)
        ty = by + ry + 0.2
        H.disc(a, "TapBase", (0, ty, h - 0.01), (0, 0, 1), [(0.11, 0), (0.11, 0.05), (0.07, 0.09), (0.06, 0.3)], "chrome", k=4)
        a.sweep("Tap", [(0, ty, h + 0.2), (0, ty, h + 0.6), (0, ty - 0.26, h + 0.76), (0, ty - 0.46, h + 0.56)], 0.042, "chrome", res=4)
        a.tube("TapLever", (0.04, ty, h + 0.24), (0.28, ty - 0.02, h + 0.34), 0.03, 0.022, "chrome", seg=8, cap_round=0.7)
        fronts(a, y, -hx + 0.2, hx - 0.2, 0.42, h - 0.22, [(1, [(1, "louvreL")]), (1, [(1, "louvreR")])])
        # mirror back panel rising from the top
        z0, z1, yb = h - 0.02, 6.9, hy
        a.rbox("Splash", (-hx + 0.03, yb - 0.1, z0), (hx - 0.03, yb, z0 + 0.5), "quartz", bev=0.02)
        a.rbox("MirrorBox", (-hx + 0.12, yb - 0.16, z0 + 0.42), (hx - 0.12, yb, z1), TEAK, bev=0.05, seg=2)
        a.rbox("CleanMirror", (-hx + 0.32, yb - 0.19, z0 + 0.62), (hx - 0.32, yb - 0.12, z1 - 0.2), "mirror", bev=0.015)


def marine_toilet(lib):
    with lib.asset("YachtMarineToilet", CAT, "Default", "Electric marine head: CleanBowl = inside of the bowl; Seat and Lid separate.") as a:
        yb, SF, SB = -0.42, 1.26, 1.05
        # skirted one-piece pan
        H.loft(a, "Pan", H.smooth([H.C(0.62, 0.0, 0, yb, 1.15, 1.4), H.C(0.64, 0.05, 0, yb, 1.15, 1.4), H.C(0.6, 0.35, 0, yb, 1.15, 1.4),
                                   H.C(0.66, 0.9, 0, yb, 1.2, 1.3), H.C(0.76, 1.3, 0, yb, SF, SB), H.C(0.78, 1.42, 0, yb, SF, SB),
                                   H.C(0.74, 1.48, 0, yb, SF, SB), H.C(0.58, 1.46, 0, yb, SF, SB)], 2), "porcelain", k=7, cap0=True)
        H.loft(a, "CleanBowl", H.smooth([H.C(r, z, 0, yb, SF, SB) for r, z in ((0.58, 1.46), (0.55, 1.34), (0.46, 1.1), (0.3, 0.88), (0.14, 0.8))], 2),
               "porcelain", k=7, cap1=True)
        H.loft(a, "Water", [H.C(0.36, 0.94, 0, yb, SF, SB)], "glass", k=7, cap1=True)
        # teak shelf-box behind it hides the pump and hoses; flush panel on top
        block(a, "PumpBox", -1.18, 1.18, 0.55, 1.52, 0.0, 2.35, TEAK, r=0.1)
        block(a, "BoxTop", -1.2, 1.2, 0.5, 1.55, 2.32, 2.46, "quartz", r=0.12, e=0.03)
        H.loft(a, "Neck", [rr(-0.5, 0.5, 0.27, 0.7, 0.12, 0.0), rr(-0.5, 0.5, 0.27, 0.7, 0.12, 1.4), rr(-0.46, 0.46, 0.3, 0.66, 0.1, 1.46)],
               "porcelain", k=3, cap0=True, cap1=True, wn=True)
        leaf(a, "Hatch", -1.0, -0.62, 0.3, 1.9, 0.55, frame=0.08, sink=0.02)
        leaf(a, "Hatch2", 0.62, 1.0, 0.3, 1.9, 0.55, frame=0.08, sink=0.02)
        latch(a, "HatchLatch", -0.81, 1.6, 0.5)
        latch(a, "HatchLatch2", 0.81, 1.6, 0.5)
        seat = [(0.75, 1.475), (0.78, 1.51), (0.77, 1.57), (0.72, 1.6), (0.59, 1.6), (0.53, 1.57), (0.52, 1.52), (0.55, 1.475)]
        H.loft(a, "Seat", [H.C(r, z, 0, yb, SF, SB) for r, z in seat], "appliance", k=7, closed=True, keep=True)
        for sx in (-1, 1):
            a.tube(f"Hinge{sx + 1}", (sx * 0.4, 0.38, 1.52), (sx * 0.2, 0.38, 1.52), 0.055, 0.055, "chrome", seg=8, cap_round=0.6)
        lid = [H.C(r, z, 0, 0, SF, SB) for r, z in ((0.70, 0.0), (0.76, 0.012), (0.775, 0.035), (0.74, 0.065), (0.6, 0.075))]
        Rm = Matrix.Rotation(R(-94), 4, "X")
        hp = Rm @ Vector((0, 0.775 * SB, 0.035))
        H.loft(a, "Lid", lid, "appliance", k=7, cap0=True, cap1=True, M=Matrix.Translation(Vector((0, 0.42, 1.54)) - hp) @ Rm, keep=True)
        a.rbox("FlushPlate", (0.55, 0.75, 2.45), (1.0, 1.05, 2.49), "steel", bev=0.015)
        for i, x in enumerate((0.67, 0.88)):
            H.disc(a, f"FlushBtn{i}", (x, 0.9, 2.48), (0, 0, 1), [(0.07, 0), (0.07, 0.03), (0.05, 0.04)], "chrome", k=3)


def shower_grate(lib):
    with lib.asset("YachtShowerGrate", CAT, "Box", "Teak duckboard on ShowerStallA's tray: pivot 0.20 above the stall's pivot.") as a:
        s, n = 1.95, 13
        for i, y in enumerate((-1.55, 0, 1.55)):
            a.rbox(f"Batten{i}", (-s + 0.1, y - 0.12, 0), (s - 0.1, y + 0.12, 0.07), DARK, bev=0.01)
        p = 2 * s / n
        for i in range(n):
            x = -s + p * i
            a.rbox(f"Slat{i}", (x + 0.03, -s, 0.05), (x + p - 0.03, s, 0.15), "sea_teak_deck", bev=0.02)


# ------------------------------------------------------------------ build
if __name__ == "__main__":
    lib = Library("gen_yacht_interior")
    sofa_l(lib)
    table(lib, "YachtCoffeeTable", 5.1, 2.7, 1.5, [(-1.35, 0), (1.35, 0)])
    tv_cabinet(lib)
    bench(lib, "YachtDinetteBench", 5.55, 2.55, 3.0, 2)
    table(lib, "YachtDinetteTable", 3.6, 4.8, 2.7, [(0, 0)])
    bench(lib, "YachtCabinSettee", 6.3, 3.0, 2.75, 2)
    galley(lib)
    washer_dryer(lib)
    berth(lib, "YachtKingBed", 9.49, 10.01, 4.7, NAVY, 2, (-1, 1), [(-2.2, 1.0, 3.6, 0), (2.2, 1.0, 3.6, 0), (-2.1, 1.05, 3.4, 40), (2.1, 1.05, 3.4, 40)],
          accent=CREAM)
    berth(lib, "YachtQueenBed", 7.5, 10.01, 4.5, "sea_aqua", 2, (-1, 1), [(-1.75, 1.0, 3.1, 0), (1.75, 1.0, 3.1, 0)], accent=NAVY)
    berth(lib, "YachtSingleBed", 4.88, 9.38, 4.2, "fab_blue_c", 1, (), [(0, 1.0, 3.1, 0)], lamps=1)
    wardrobe_large(lib)
    dr = (1.25, "drawer")
    locker(lib, "YachtWardrobeSmall", 4.65, 2.85, 8.0, [(1, [dr, (5.5, "louvreL")]), (1, [dr, (5.5, "louvreR")])])
    locker(lib, "YachtHangingLocker", 2.55, 4.2, 8.0, [(1, [dr, (5.5, "louvreL")])])
    locker(lib, "YachtCoatLocker", 2.33, 2.33, 7.0, [(1, [(1, "louvreL")])])
    dresser(lib, "YachtDresser", 6.15, 2.7, False)
    dresser(lib, "YachtDresserMirror", 6.0, 2.55, True)
    nightstand(lib)
    vanity(lib, "YachtBathVanity", 3.3, 2.62)
    vanity(lib, "YachtBathVanitySlim", 3.38, 2.03)
    marine_toilet(lib)
    shower_grate(lib)
    H.towel_bar(lib, "YachtTowelRail", L=3.6)
    lib.assets[-1]["category"] = CAT
    lib.finish()
