"""A2 laundry: front-load washer, matching dryer, top-load washer, utility sink (ASSET_LIB.md 4.2).

Brief (style A, clean realistic; matches gen_kitchen_appliances: white 'appliance' bodies, chrome / steel trim,
'panel_dk' control fascias with a 'display' readout, rubber feet)
- Seen from walking distance in the laundry room, close-up when the player wipes the glass, the lint filter or
  scrubs the sink. Sizes copy the old Suburban House (reference/suburban-house/HouseFurniture.py build_laundry):
  * WasherA        3.0 W x ~2.95 D (with door) x 3.6 H front-loader. Silhouette: white cube, big round chrome
                   porthole door low-centre, dark control band across the top front.
                   Parts: feet, body, top slab, console band (drawer slot + dark fascia), DetergentDrawer (moving,
                   kept), dial on a chrome bezel, display, buttons, programme dots, Door ring + grip (moving, kept),
                   CleanGlass (porthole dome, kept), drum disc behind the glass, hinge block, pump-filter hatch,
                   water inlets + drain stub on the back.
  * DryerA         same body and size. Silhouette: twin of the washer with a dark tinted window, a slotted lint
                   drawer low on the front and a round exhaust vent on the back.
                   Parts as the washer but: steel door ring, CleanWindow (door glass over a steel drum), CleanLintFilter (moving, kept)
                   in a dark recess, rear Vent duct + collar + louvres.
  * WasherTopLoadA 3.0 W x 2.6 D x 3.87 H (deck 3.25, console top 3.87). Silhouette: white box, flat lid on top, sloped control
                   console along the back edge. Parts: body, Lid (moving, kept) with CleanLidGlass (tinted, kept),
                   lid seam plate, console wedge + sloped dark fascia, dial, display, buttons.
  * UtilitySinkA   2.3 W x 2.1 D, rim 3.5 (old Laundry_UtilitySink). Silhouette: deep white plastic tub on four
                   splayed legs with a lower shelf, two-handle faucet on the back deck.
                   Parts: Tub (outer + rim), CleanBasin (inside), drain, legs + rubber feet, side rails, shelf,
                   P-trap into the wall, faucet (deck plates, bar, spout, handles).
- Joins: feet go up into the body, door ring sits into the drum disc on the face, grips go into the ring,
  console band and drawers embed into the body front, legs go into the tub underside, trap goes into the wall plane.
- Budget: <= 4,000 tris each.
"""

import math
import os
import sys

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
sys.path.insert(0, HERE)
from lib_common import Library, R  # noqa: E402
from gen_kitchen_appliances import FRONT_ROT, hull  # noqa: E402
from gen_bath import RR, C, aim, disc, join_parts, loft, smooth  # noqa: E402

BODY = "appliance"


# ------------------------------------------------------------------ helpers
def lathe_at(a, role, prof, swatch, M, seg=20, closed=False, keep=False):
    """Lathe a (r, t) profile with local +Z along M's z axis (aim())."""
    return a.lathe(role, prof, swatch, seg=seg, loc=M.to_translation(), rot=M.to_euler(), closed=closed, keep=keep)


def dial(a, role, p, n, up, r=0.15, depth=0.16, swatch=BODY, bezel="chrome"):
    """Programme dial on a chrome bezel: skirted cylinder with a grip fin and an indicator line.
    p = point on the panel face, n = face normal (out), up = in-plane up direction."""
    p, n, up = Vector(p), Vector(n).normalized(), Vector(up).normalized()
    M = aim(p - n * 0.01, n)
    lathe_at(a, role + "Bezel", [(0, 0), (r * 1.5, 0), (r * 1.5, 0.025), (r * 1.32, 0.045), (0, 0.045)], bezel, M)
    lathe_at(a, role, [(0, 0.02), (r * 1.12, 0.02), (r * 1.12, 0.05), (r, 0.065), (r * 0.97, depth - 0.02),
                       (r * 0.88, depth), (0, depth)], swatch, M, seg=20)
    c = p + n * (depth - 0.01)
    a.tube(role + "Fin", c - up * r * 0.78, c + up * r * 0.78, 0.045, 0.045, swatch, seg=8, cap_round=1.0)
    a.tube(role + "Mark", c + n * 0.035 + up * r * 0.25, c + n * 0.035 + up * r * 0.7, 0.014, 0.014, "black", seg=6)
    # programme dots round the upper half of the bezel
    side = up.cross(n).normalized()
    for i in range(5):
        ang = R(25 + i * 32.5)
        q = p + (side * math.cos(ang) + up * math.sin(ang)) * r * 1.62
        lathe_at(a, f"{role}Dot{i}", [(0, -0.01), (0.022, -0.01), (0.022, 0.006), (0, 0.009)], "chrome",
                 aim(q, n), seg=6)


def button(a, role, p, n, r=0.055, swatch="chrome"):
    lathe_at(a, role, [(0, -0.02), (r, -0.02), (r, 0.02), (r * 0.8, 0.04), (0, 0.045)], swatch, aim(p, n), seg=12)


def feet(a, hx, yf, yb, inset=0.25):
    for i, (x, y) in enumerate(((-hx + inset, yf + inset), (hx - inset, yf + inset), (-hx + inset, yb - inset),
                                (hx - inset, yb - inset))):
        a.lathe(f"Foot{i}", [(0, 0), (0.13, 0), (0.135, 0.03), (0.09, 0.06), (0.08, 0.2), (0, 0.2)], "rubber", seg=12,
                loc=(x, y, 0))


def cabinet(a, w, d, h, z0=0.12):
    """White machine cabinet: body on rubber feet with a top slab overhanging a hair (reads as the lid seam)."""
    hx, yf, yb = w / 2, -d / 2, d / 2
    feet(a, hx, yf, yb)
    a.rbox("Body", (-hx, yf, z0), (hx, yb, h - 0.08), BODY, bev=0.07, seg=2)
    a.rbox("Top", (-hx - 0.015, yf - 0.015, h - 0.13), (hx + 0.015, yb + 0.015, h), BODY, bev=0.05, seg=2)
    # back: dark service panel so the rear is not a blank slab
    a.rbox("BackPanel", (-hx + 0.45, yb - 0.04, z0 + 0.4), (hx - 0.45, yb + 0.02, z0 + 1.6), "plastic_g", bev=0.03)
    return hx, yf, yb


def porthole(a, cx, cz, yf, ring_sw, glass_role, glass_sw, drum=True):
    """Round front door: drum disc on the face, door ring + grip (moving, kept), domed glass (kept)."""
    face = Vector((cx, yf, cz))
    M = aim(face, (0, -1, 0))
    # hinge block on the left, set into the face and the ring edge
    a.rbox("Hinge", (cx - 1.1, yf - 0.13, cz - 0.24), (cx - 0.92, yf + 0.03, cz + 0.24), "plastic_g", bev=0.05, seg=2)
    if drum:  # steel drum seen through the clear glass: flat face with a raised lip and a baffle ring
        lathe_at(a, "Drum", [(0, -0.02), (0.82, -0.02), (0.82, 0.05), (0.74, 0.06), (0.62, 0.035), (0.3, 0.03),
                             (0.26, 0.05), (0, 0.05)], "steel_dk", M, seg=24)
    else:     # dryer: dark gasket face behind the tinted window
        lathe_at(a, "Gasket", [(0, -0.02), (0.82, -0.02), (0.82, 0.06), (0, 0.06)], "panel_dk", M, seg=32)
    ring = lathe_at(a, "Door", [(0.7, 0.03), (0.98, 0.03), (1.03, 0.07), (1.04, 0.15), (1.0, 0.22), (0.9, 0.26),
                                (0.79, 0.255), (0.72, 0.22), (0.7, 0.16)], ring_sw, M, seg=28, closed=True, keep=True)
    grip = a.rbox("DoorGrip", (cx + 0.9, yf - 0.27, cz - 0.26), (cx + 1.07, yf - 0.12, cz + 0.26), ring_sw, bev=0.06,
                  seg=2, keep=True)
    join_parts(a, [ring, grip])
    lathe_at(a, glass_role, [(0, 0.07), (0.74, 0.07), (0.74, 0.19), (0.66, 0.235), (0.45, 0.27), (0.2, 0.285),
                             (0, 0.288)], glass_sw, M, seg=28)


def console_band(a, hx, yf, h, z0):
    """Raised control band across the top front; returns its front y."""
    a.rbox("Console", (-hx + 0.01, yf - 0.05, z0), (hx - 0.01, yf + 0.1, h - 0.14), BODY, bev=0.04, seg=2)
    return yf - 0.05


# ------------------------------------------------------------------ front-load washer
def washer(lib, name="WasherA", w=3.0, d=2.6, h=3.6):
    with lib.asset(name, category="Laundry", collision="Box",
                   notes="Front-load washer. CleanGlass = porthole glass (wipe). Door (ring + grip, hinge on the "
                         "left at x -1.05) and DetergentDrawer are kept separate so they can animate.") as a:
        hx, yf, yb = cabinet(a, w, d, h)
        cz0, cz1 = h - 0.72, h - 0.14
        yc = console_band(a, hx, yf, h, cz0)
        cz = (cz0 + cz1) / 2
        # detergent drawer on the left in a dark slot, dark fascia with dial / display / buttons on the right
        a.rbox("DrawerSlot", (-hx + 0.08, yc - 0.015, cz0 + 0.07), (-0.6, yc + 0.02, cz1 - 0.05), "panel_dk", bev=0.02)
        dr = a.rbox("DetergentDrawer", (-hx + 0.11, yc - 0.075, cz0 + 0.1), (-0.63, yc + 0.0, cz1 - 0.08), BODY,
                    bev=0.035, seg=2, keep=True)
        lip = a.rbox("DrawerLip", (-hx + 0.32, yc - 0.12, cz0 + 0.1), (-0.85, yc - 0.05, cz0 + 0.17), BODY,
                     bev=0.025, keep=True)
        join_parts(a, [dr, lip])
        a.rbox("Fascia", (-0.5, yc - 0.03, cz0 + 0.07), (hx - 0.08, yc + 0.02, cz1 - 0.03), "panel_dk", bev=0.03, seg=2)
        dial(a, "Dial", (0.05, yc - 0.03, cz), (0, -1, 0), (0, 0, 1), r=0.14)
        a.rbox("Display", (0.42, yc - 0.06, cz - 0.11), (0.98, yc - 0.01, cz + 0.11), "display", bev=0.02)
        for i, (x, z) in enumerate(((1.13, cz + 0.08), (1.29, cz + 0.08), (1.13, cz - 0.08), (1.29, cz - 0.08))):
            button(a, f"Button{i}", (x, yc - 0.03, z), (0, -1, 0))
        # porthole door, pump-filter hatch bottom right
        porthole(a, 0.0, 1.55, yf, "chrome", "CleanGlass", "glass", drum=True)
        a.rbox("HatchSeam", (0.74, yf - 0.012, 0.24), (1.34, yf + 0.03, 0.5), "panel_dk", bev=0.02)
        a.rbox("Hatch", (0.76, yf - 0.035, 0.26), (1.32, yf + 0.01, 0.48), BODY, bev=0.025, seg=2)
        # back: hot / cold inlet valves and the drain hose stub
        for i, (x, sw) in enumerate(((-0.55, "brass"), (-0.2, "chrome"))):
            a.tube(f"Inlet{i}", (x, yb - 0.05, h - 0.48), (x, yb + 0.2, h - 0.48), 0.065, 0.065, sw, seg=10)
            a.tube(f"InletNut{i}", (x, yb + 0.12, h - 0.48), (x, yb + 0.22, h - 0.48), 0.09, 0.09, sw, seg=6)
        a.tube("DrainStub", (0.7, yb - 0.05, h - 0.55), (0.7, yb + 0.22, h - 0.55), 0.09, 0.09, "plastic_g", seg=12,
               cap_round=0.3)


# ------------------------------------------------------------------ dryer
def dryer(lib, name="DryerA", w=3.0, d=2.6, h=3.6):
    with lib.asset(name, category="Laundry", collision="Box",
                   notes="Front-load dryer, matches WasherA (stack side by side). CleanWindow = door glass, "
                         "CleanLintFilter = slide-out lint drawer low on the front (both wipe / empty targets). Door "
                         "(hinge on the left) and CleanLintFilter are kept separate. Exhaust vent on the back.") as a:
        hx, yf, yb = cabinet(a, w, d, h)
        cz0, cz1 = h - 0.72, h - 0.14
        yc = console_band(a, hx, yf, h, cz0)
        cz = (cz0 + cz1) / 2
        a.rbox("Fascia", (-hx + 0.08, yc - 0.03, cz0 + 0.07), (hx - 0.08, yc + 0.02, cz1 - 0.03), "panel_dk", bev=0.03,
               seg=2)
        dial(a, "Dial", (0.9, yc - 0.03, cz), (0, -1, 0), (0, 0, 1), r=0.14)
        a.rbox("Display", (-0.35, yc - 0.06, cz - 0.11), (0.35, yc - 0.01, cz + 0.11), "display", bev=0.02)
        for i, x in enumerate((-1.25, -1.05, -0.85, -0.65)):
            button(a, f"Button{i}", (x, yc - 0.03, cz), (0, -1, 0))
        porthole(a, 0.0, 1.62, yf, "steel", "CleanWindow", "glass", drum=True)
        # lint drawer: dark recess + plastic filter with raised ribs (ribs move with it)
        a.rbox("LintRecess", (-0.95, yf - 0.012, 0.24), (0.95, yf + 0.03, 0.52), "panel_dk", bev=0.02)
        parts = [a.rbox("CleanLintFilter", (-0.9, yf - 0.06, 0.27), (0.9, yf + 0.0, 0.49), "plastic_g", bev=0.025,
                        seg=2, keep=True)]
        for i in range(7):
            x = -0.66 + i * 0.22
            parts.append(a.rbox(f"LintRib{i}", (x - 0.025, yf - 0.09, 0.31), (x + 0.025, yf - 0.04, 0.45),
                                "plastic_g", bev=0.012, keep=True))
        join_parts(a, parts)
        # back: round exhaust vent duct with a collar and a louvred intake grille
        vx, vz = 0.85, 0.85
        Mv = aim((vx, yb - 0.05, vz), (0, 1, 0))       # open duct: thin-walled ring, dark inside
        lathe_at(a, "Vent", [(0.19, 0.0), (0.22, 0.0), (0.22, 0.37), (0.205, 0.38), (0.19, 0.37)], "steel_dk", Mv,
                 seg=12, closed=True)
        lathe_at(a, "VentHole", [(0, 0.1), (0.2, 0.1), (0.2, 0.14), (0, 0.14)], "black", Mv, seg=12)
        a.tube("VentCollar", (vx, yb - 0.02, vz), (vx, yb + 0.1, vz), 0.29, 0.29, "steel", seg=14)
        for i in range(4):
            z = h - 1.45 + i * 0.2
            a.rbox(f"Louvre{i}", (-1.0, yb + 0.0, z), (0.0, yb + 0.07, z + 0.08), "panel_dk", bev=0.015)


# ------------------------------------------------------------------ top-load washer
def top_loader(lib, name="WasherTopLoadA", w=3.0, d=2.6, h=3.25):
    with lib.asset(name, category="Laundry", collision="Box",
                   notes="Top-load washer, deck at 3.25, sloped console at the back. Lid (hinged at its back edge) "
                         "is kept separate; CleanLidGlass = tinted lid window (wipe), kept.") as a:
        hx, yf, yb = cabinet(a, w, d, h)
        # sloped console wedge along the back
        cb, ct = yb - 0.62, yb - 0.42                 # console front edge at the bottom / top
        h1 = h + 0.62
        pts = [(x, y, z) for x in (-hx, hx) for (y, z) in ((cb, h - 0.02), (ct, h1), (yb, h1), (yb, h - 0.02))]
        hull(a, "ConsoleWedge", pts, BODY, bev=0.04, seg=2)
        nrm = Vector((0, -(h1 - h), ct - cb)).normalized()   # face normal (front, tilted up)
        up = Vector((0, ct - cb, h1 - h)).normalized()

        def on_face(x, s, off=0.0):    # point on the sloped face: s = distance up the slope
            return Vector((x, cb, h)) + up * s + nrm * off

        L = (Vector((0, ct, h1)) - Vector((0, cb, h))).length
        mid = on_face(0, L / 2)
        tilt = (math.atan2(up.y, up.z), 0, 0)          # rbox rotation: its Z along the slope
        tilt = (-tilt[0], 0, 0)
        c = mid + nrm * 0.0
        a.rbox("Fascia", (-hx + 0.12, c.y - 0.02, c.z - L / 2 + 0.09), (hx - 0.12, c.y + 0.02, c.z + L / 2 - 0.09),
               "panel_dk", bev=0.015, rot=tilt)
        fz = on_face(0, L / 2, 0.02)
        dial(a, "Dial", (0.85, fz.y, fz.z), nrm, up, r=0.14, depth=0.15)
        a.rbox("Display", (-0.4, fz.y - 0.025, fz.z - 0.1), (0.4, fz.y + 0.01, fz.z + 0.1), "display", bev=0.02,
               rot=tilt)
        for i, x in enumerate((-1.2, -1.0, -0.8)):
            button(a, f"Button{i}", on_face(x, L / 2, 0.02), nrm)
        # lid on the deck: dark seam plate, lid with a front finger lip, tinted window
        lf, lb = yf + 0.14, cb - 0.08
        a.rbox("LidSeam", (-hx + 0.12, lf - 0.02, h - 0.02), (hx - 0.12, lb + 0.02, h + 0.015), "panel_dk", bev=0.01)
        lid = a.rbox("Lid", (-hx + 0.15, lf, h - 0.01), (hx - 0.15, lb, h + 0.08), BODY, bev=0.04, seg=2, keep=True)
        lip = a.rbox("LidLip", (-0.5, lf - 0.06, h + 0.0), (0.5, lf + 0.1, h + 0.075), BODY, bev=0.03, keep=True)
        join_parts(a, [lid, lip])
        a.rbox("CleanLidGlass", (-hx + 0.45, lf + 0.35, h + 0.05), (hx - 0.45, lb - 0.25, h + 0.095), "screen",
               bev=0.03, seg=2)


# ------------------------------------------------------------------ utility sink
def utility_sink(lib, name="UtilitySinkA", w=2.3, d=2.1, rim=3.5):
    hx, hy = w / 2, d / 2
    with lib.asset(name, category="Laundry", collision="Box",
                   notes=f"Free-standing laundry tub {w} x {d}, rim {rim}, back (+Y) to the wall: the P-trap ends "
                         "at the back plane. CleanBasin = inside of the tub (scrub).") as a:
        cy = -0.1                                   # bowl opening pushed forward: faucet deck at the back
        ihx, ihy = hx - 0.13, hy - 0.33
        z0 = rim - 1.0                              # tub underside
        outer = [RR(hx - 0.2, hy - 0.2, 0.18, z0), RR(hx - 0.15, hy - 0.15, 0.2, z0 + 0.06),
                 RR(hx - 0.06, hy - 0.06, 0.22, rim - 0.3), RR(hx - 0.02, hy - 0.02, 0.24, rim - 0.1),
                 RR(hx, hy, 0.25, rim - 0.06), RR(hx, hy, 0.25, rim - 0.015), RR(hx - 0.03, hy - 0.03, 0.23, rim),
                 RR(ihx + 0.06, ihy + 0.06, 0.24, rim, 0, cy), RR(ihx, ihy, 0.22, rim - 0.04, 0, cy)]
        loft(a, "Tub", outer, BODY, k=6, cap0=True, wn=True)
        fz = z0 + 0.1                               # basin floor
        inside = [RR(ihx, ihy, 0.22, rim - 0.04, 0, cy), RR(ihx - 0.03, ihy - 0.03, 0.21, rim - 0.2, 0, cy),
                  RR(ihx - 0.12, ihy - 0.1, 0.2, fz + 0.2, 0, cy), RR(ihx - 0.16, ihy - 0.14, 0.17, fz + 0.03, 0, cy),
                  RR(ihx - 0.2, ihy - 0.18, 0.14, fz, 0, cy)]
        loft(a, "CleanBasin", smooth(inside, 2), BODY, k=6, cap1=True, wn=True)
        disc(a, "Drain", (0, cy, fz - 0.005), (0, 0, 1), [(0.14, 0), (0.14, 0.015), (0.11, 0.025)], "chrome", k=4)
        disc(a, "Strainer", (0, cy, fz), (0, 0, 1), [(0.1, 0), (0.1, 0.03)], "steel_dk", k=3)
        # splayed legs into the tub corners, rubber feet, side rails and a lower shelf
        top = Vector((hx - 0.38, hy - 0.36, z0 + 0.08))
        foot = Vector((hx - 0.12, hy - 0.12, 0.06))

        def leg_at(sx, sy, z):
            t = (z - foot.z) / (top.z - foot.z)
            p = foot.lerp(top, t)
            return Vector((sx * p.x, sy * p.y, z))

        for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            a.tube(f"Leg{i}", leg_at(sx, sy, 0.05), leg_at(sx, sy, top.z), 0.075, 0.065, "plastic_g", seg=10)
            a.lathe(f"LegFoot{i}", [(0, 0), (0.12, 0), (0.12, 0.04), (0.085, 0.1), (0.0, 0.12)], "rubber", seg=10,
                    loc=tuple(leg_at(sx, sy, 0.0)))
        rz = 0.95
        for sx in (-1, 1):
            a.tube(f"RailSide{sx}", leg_at(sx, -1, rz), leg_at(sx, 1, rz), 0.045, 0.045, "plastic_g", seg=8)
        p = leg_at(1, 1, rz)
        a.rbox("Shelf", (-p.x + 0.02, -p.y + 0.02, rz + 0.02), (p.x - 0.02, p.y - 0.02, rz + 0.1), "plastic_g",
               bev=0.03, seg=2)
        # drain tail + P-trap into the wall
        tp = [(0, cy, fz - 0.02), (0, cy, z0 - 0.5), (0, cy + 0.12, z0 - 0.78), (0, cy + 0.32, z0 - 0.62),
              (0, cy + 0.42, z0 - 0.48), (0, hy - 0.2, z0 - 0.45), (0, hy, z0 - 0.45)]
        a.sweep("Trap", tp, 0.08, "plastic_g", res=6)
        disc(a, "TrapFlange", (0, hy, z0 - 0.45), (0, -1, 0), [(0.15, 0), (0.15, 0.03), (0.11, 0.05)], "chrome")
        # two-handle faucet on the back deck: deck plates, bridge bar, swivel spout, cross handles
        fy = (cy + ihy + 0.06 + hy - 0.03) / 2
        for sx in (-1, 1):
            x = sx * 0.38
            disc(a, f"Deck{sx}", (x, fy, rim - 0.01), (0, 0, 1), [(0.11, 0), (0.11, 0.035), (0.08, 0.06)], "chrome")
            a.tube(f"Post{sx}", (x, fy, rim + 0.03), (x, fy, rim + 0.28), 0.05, 0.05, "chrome", seg=12)
            a.tube(f"Stem{sx}", (x, fy, rim + 0.24), (x, fy, rim + 0.42), 0.035, 0.035, "chrome", seg=10)
            for j, (dx, dy) in enumerate(((1, 0), (0, 1))):     # cross handle
                a.tube(f"Cross{sx}{j}", (x - dx * 0.13, fy - dy * 0.13, rim + 0.42),
                       (x + dx * 0.13, fy + dy * 0.13, rim + 0.42), 0.026, 0.026, "chrome", seg=8, cap_round=1.0)
            lathe_at(a, f"Cap{sx}", [(0, -0.03), (0.05, -0.03), (0.05, 0.02), (0, 0.04)], "chrome",
                     aim((x, fy, rim + 0.43), (0, 0, 1)), seg=10)
        a.tube("Bridge", (-0.38, fy, rim + 0.2), (0.38, fy, rim + 0.2), 0.06, 0.06, "chrome", seg=12, cap_round=0.4)
        a.tube("SpoutBase", (0, fy, rim + 0.15), (0, fy, rim + 0.42), 0.065, 0.06, "chrome", seg=14)
        a.sweep("Spout", [(0, fy, rim + 0.4), (0, fy - 0.05, rim + 0.62), (0, fy - 0.35, rim + 0.72),
                          (0, fy - 0.62, rim + 0.6), (0, fy - 0.68, rim + 0.38)], 0.045, "chrome", res=6)
        a.tube("Aerator", (0, fy - 0.68, rim + 0.42), (0, fy - 0.68, rim + 0.32), 0.055, 0.055, "chrome", seg=12)


if __name__ == "__main__":
    lib = Library("gen_laundry")
    washer(lib)
    dryer(lib)
    top_loader(lib)
    utility_sink(lib)
    lib.finish()
