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

Big Boy Movies back of house (janitor closet / utility):
  * MopSinkA       3.6 W x 3.6 D floor-mounted janitor mop basin: terrazzo body with a 1.25 curb, stainless cap on
                   the curb, sloped floor to a centre strainer, stainless wall guard behind it (back = +Y, against the
                   wall; pivot bottom centre), wall service faucet (two cross handles, vacuum breaker, wall brace),
                   hose from the spout lying in the basin, pail hook on the spout. CleanBasin = inside (scrub).
  * WaterHeaterA   2.4 dia tank x 7.0 tall commercial electric water heater on a 1.0 tall steel stand: jacket,
                   top cover, cold / hot nipples with unions + copper risers (cut at 7.0 for the ceiling run), shutoff
                   valve, junction box + conduit, two element access covers, rating plate, T&P valve with a copper
                   discharge pipe down the front right to 0.35 above the floor, brass drain valve. No moving parts.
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
from palette import PALETTE  # noqa: E402

BODY = "appliance"

PALETTE.update({
    "mopsink_terrazzo": ("CBC5B8", 0.45, 0.0, "SmoothPlastic", 0),   # MopSinkA terrazzo basin
    "wh_jacket": ("D8D8D0", 0.4, 0.2, "SmoothPlastic", 0),           # WaterHeaterA enamelled jacket
    "wh_copper": ("B4703F", 0.35, 1.0, "SmoothPlastic", 0),          # WaterHeaterA copper pipe
    "wh_valve_red": ("C2362C", 0.45, 0.0, "SmoothPlastic", 0),       # WaterHeaterA shutoff lever
})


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


# ------------------------------------------------------------------ MopSinkA
def mop_sink(lib, name="MopSinkA", S=3.6, curb=1.25):
    h = S / 2
    with lib.asset(name, category="Laundry", collision="Box",
                   notes=f"Floor janitor mop basin {S} x {S}, curb {curb}; back (+Y) against the wall, pivot bottom "
                         "centre (not a wall pivot). Wall guard + faucet sit on the back edge. CleanBasin = inside "
                         "(scrub).") as a:
        t = 0.3                              # curb wall thickness
        ih = h - t
        fz = 0.3                             # basin floor
        body = [RR(h - 0.04, h - 0.04, 0.1, 0.0), RR(h, h, 0.14, 0.04), RR(h, h, 0.14, curb - 0.08),
                RR(h - 0.04, h - 0.04, 0.12, curb - 0.04), RR(ih + 0.04, ih + 0.04, 0.06, curb - 0.04),
                RR(ih, ih, 0.04, curb - 0.08)]
        loft(a, "Body", body, "mopsink_terrazzo", k=4, cap0=True, wn=True)
        inside = [RR(ih, ih, 0.04, curb - 0.08), RR(ih, ih, 0.04, fz + 0.08), RR(ih - 0.05, ih - 0.05, 0.04, fz),
                  RR(0.5, 0.5, 0.4, fz - 0.03), RR(0.2, 0.2, 0.2, fz - 0.06)]
        loft(a, "CleanBasin", inside, "mopsink_terrazzo", k=4, cap1=True, wn=True)
        disc(a, "Drain", (0, 0, fz - 0.065), (0, 0, 1), [(0.2, 0), (0.2, 0.02), (0.16, 0.04), (0.0, 0.05)], "steel",
             k=4)
        # stainless cap over the whole curb (U section, ends tucked into the terrazzo)
        cap = [RR(h - 0.02, h - 0.02, 0.15, curb - 0.16), RR(h + 0.03, h + 0.03, 0.16, curb - 0.14),
               RR(h + 0.03, h + 0.03, 0.16, curb - 0.01), RR(h, h, 0.15, curb + 0.02),
               RR(ih + 0.0, ih + 0.0, 0.04, curb + 0.02), RR(ih - 0.03, ih - 0.03, 0.03, curb - 0.01),
               RR(ih - 0.03, ih - 0.03, 0.03, curb - 0.14), RR(ih + 0.02, ih + 0.02, 0.04, curb - 0.16)]
        loft(a, "Cap", cap, "steel", k=4, closed=True)
        # stainless wall guard behind the basin, standing on the back curb
        wy = h - 0.06                        # guard front face (wall plane = h)
        a.rbox("Guard", (-h, wy, curb - 0.05), (h, h, 4.6), "steel", bev=0.02)
        a.rbox("GuardCap", (-h - 0.01, wy - 0.03, 4.54), (h + 0.01, h, 4.64), "steel", bev=0.02)
        # wall service faucet: flanges, arms, body bar, cross handles, vacuum breaker, spout, wall brace
        fz_ = 3.7
        by = wy - 0.3
        n0 = len(a.parts)
        for s in (-1, 1):
            x = s * 0.36
            disc(a, f"Flange{s}", (x, wy + 0.01, fz_), (0, -1, 0), [(0.13, 0), (0.13, 0.02), (0.09, 0.05)], "chrome")
            a.tube(f"Arm{s}", (x, wy + 0.02, fz_), (x, by - 0.02, fz_), 0.055, 0.055, "chrome", seg=12)
            a.tube(f"Bonnet{s}", (x, by, fz_), (x, by, fz_ + 0.22), 0.065, 0.05, "chrome", seg=12)
            for j, (dx, dy) in enumerate(((1, 0), (0, 1))):
                a.tube(f"Cross{s}{j}", (x - dx * 0.13, by - dy * 0.13, fz_ + 0.24),
                       (x + dx * 0.13, by + dy * 0.13, fz_ + 0.24), 0.026, 0.026, "chrome", seg=8, cap_round=1.0)
            lathe_at(a, f"Index{s}", [(0, -0.03), (0.05, -0.03), (0.05, 0.02), (0, 0.04)],
                     "paint_w" if s > 0 else "chrome", aim((x, by, fz_ + 0.25), (0, 0, 1)), seg=10)
        a.tube("BodyBar", (-0.42, by, fz_), (0.42, by, fz_), 0.075, 0.075, "chrome", seg=12, cap_round=0.4)
        a.tube("Breaker", (0, by, fz_), (0, by, fz_ + 0.5), 0.06, 0.06, "chrome", seg=12)
        lathe_at(a, "BreakerCap", [(0, 0), (0.09, 0), (0.09, 0.08), (0.06, 0.12), (0, 0.12)], "chrome",
                 aim((0, by, fz_ + 0.48), (0, 0, 1)), seg=12)
        sp = [(0, by, fz_), (0, by - 0.08, fz_ - 0.1), (0, by - 0.2, fz_ - 0.3), (0, by - 0.26, fz_ - 0.55)]
        a.sweep("Spout", sp, 0.055, "chrome", res=5)
        oz = fz_ - 0.55
        oy = by - 0.26
        a.tube("Outlet", (0, oy, oz + 0.02), (0, oy, oz - 0.14), 0.07, 0.07, "chrome", seg=12)
        # wall brace from the spout back to the guard
        a.tube("Brace", (0, oy + 0.03, oz + 0.05), (0, wy + 0.02, oz - 0.15), 0.025, 0.025, "chrome", seg=8)
        disc(a, "BraceFlange", (0, wy + 0.01, oz - 0.15), (0, -1, 0), [(0.07, 0), (0.07, 0.02), (0.05, 0.035)],
             "chrome")
        # pail hook: J hook welded to the front of the spout
        a.sweep("PailHook", [(0, oy - 0.04, oz + 0.12), (0, oy - 0.18, oz + 0.1), (0, oy - 0.25, oz - 0.02),
                             (0, oy - 0.2, oz - 0.12), (0, oy - 0.13, oz - 0.08)], 0.022, "chrome", res=4)
        n1 = len(a.parts)
        for ob in a.parts[n0:n1]:
            ob.data.set_sharp_from_angle(angle=R(60))
        # hose: from the outlet down into the basin, lying in a loose loop on the floor
        hz = fz + 0.05
        hose = [(0, oy, oz - 0.12), (0, oy - 0.02, oz - 0.6), (0.05, oy - 0.15, 1.6), (0.2, oy - 0.45, 0.8),
                (0.35, 0.6, hz + 0.08), (0.75, 0.1, hz), (0.6, -0.6, hz), (-0.1, -0.85, hz), (-0.75, -0.4, hz),
                (-0.7, 0.3, hz), (-0.25, 0.55, hz)]
        a.sweep("Hose", hose, 0.06, "rubber", res=4)
        e0, e1 = Vector(hose[-1]), Vector(hose[-2])
        a.tube("HoseEnd", e0 + (e1 - e0).normalized() * 0.08, e0 - (e1 - e0).normalized() * 0.1, 0.075, 0.065, "brass",
               seg=10)


# ------------------------------------------------------------------ WaterHeaterA
def water_heater(lib, name="WaterHeaterA", R_=1.2, top=6.25, stand=1.0):
    with lib.asset(name, category="Laundry", collision="Box",
                   notes="Commercial electric tank water heater on a steel stand, 2.4 dia tank, 7.0 tall to the "
                         "pipe stubs (cut where the ceiling run continues). T&P discharge pipe on the front right.") as a:
        # steel stand: angle legs, top plate, braces, foot pads
        L = 1.12
        for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            x, y = sx * L, sy * L
            a.rbox(f"LegA{i}", (x - 0.08, y - 0.08, 0.04), (x + 0.08, y + 0.08, stand - 0.04), "steel_dk", bev=0.02)
            a.rbox(f"Pad{i}", (x - 0.13, y - 0.13, 0.0), (x + 0.13, y + 0.13, 0.06), "steel_dk", bev=0.02)
        a.rbox("StandTop", (-L - 0.1, -L - 0.1, stand - 0.1), (L + 0.1, L + 0.1, stand), "steel_dk", bev=0.03)
        for s in (-1, 1):
            a.rbox(f"BraceX{s}", (-L, s * L - 0.04, 0.32), (L, s * L + 0.04, 0.42), "steel_dk", bev=0.015)
            a.rbox(f"BraceY{s}", (s * L - 0.04, -L, 0.32), (s * L + 0.04, L, 0.42), "steel_dk", bev=0.015)
        # tank: base ring, jacket with a rolled shoulder, top cover
        z0 = stand
        a.lathe("BaseRing", [(0, z0 - 0.01), (R_ - 0.02, z0 - 0.01), (R_ + 0.02, z0 + 0.03), (R_ + 0.02, z0 + 0.2),
                             (R_ - 0.02, z0 + 0.24), (0, z0 + 0.24)], "panel_dk", seg=32)
        jacket = [(0, z0 + 0.15), (R_ - 0.01, z0 + 0.15), (R_, z0 + 0.2), (R_, top - 0.25), (R_ - 0.03, top - 0.12),
                  (R_ - 0.1, top - 0.04), (R_ - 0.2, top), (0, top)]
        a.lathe("Jacket", jacket, "wh_jacket", seg=32)
        a.lathe("TopCover", [(0, top - 0.02), (R_ - 0.24, top - 0.02), (R_ - 0.26, top + 0.04), (R_ - 0.3, top + 0.06),
                             (0, top + 0.06)], "panel_dk", seg=32)

        def az(theta, r, z):
            """Point on azimuth theta (deg, 0 = front -Y, + towards +X) at radius r."""
            t = R(theta)
            return Vector((r * math.sin(t), -r * math.cos(t), z))

        def flat_on(role, theta, z0_, z1_, w, sw, out=0.03):
            """Thin plate standing on the jacket at azimuth theta (embedded at its edges)."""
            sag = R_ - math.sqrt(R_ * R_ - (w / 2) ** 2)
            ob = a.rbox(role, (-w / 2, -R_ - out, z0_), (w / 2, -R_ + sag + 0.02, z1_), sw, bev=0.015)
            ob.rotation_euler = (0, 0, R(theta))
            ob.location = Matrix.Rotation(R(theta), 3, "Z") @ ob.location
            return ob

        # element access covers + rating plate
        flat_on("CoverUpper", 0, 4.9, 5.55, 0.6, "wh_jacket", out=0.04)
        flat_on("CoverLower", 0, 1.75, 2.4, 0.6, "wh_jacket", out=0.04)
        flat_on("Rating", -42, 3.0, 4.1, 0.62, "steel", out=0.015)
        flat_on("RatingText", -42, 3.15, 3.95, 0.5, "paint_w", out=0.025)
        flat_on("Warning", 0, 4.45, 4.7, 0.5, "wh_valve_red", out=0.02)
        # cold / hot connections: steel nipple, brass union, copper riser to 7.0
        for s, red in ((-1, False), (1, True)):
            x = s * 0.55
            a.tube(f"Nipple{s}", (x, 0, top - 0.05), (x, 0, top + 0.25), 0.065, 0.065, "steel_dk", seg=12)
            a.lathe(f"Union{s}", [(0, 0), (0.1, 0), (0.11, 0.02), (0.11, 0.14), (0.1, 0.16), (0, 0.16)], "brass",
                    seg=8, loc=(x, 0, top + 0.22))
            a.tube(f"Riser{s}", (x, 0, top + 0.35), (x, 0, 7.0), 0.07, 0.07, "wh_copper", seg=12)
            if not red:   # ball shutoff on the cold side
                a.lathe("Valve", [(0, 0), (0.1, 0), (0.12, 0.05), (0.12, 0.17), (0.1, 0.22), (0, 0.22)], "brass",
                        seg=10, loc=(x, 0, top + 0.42))
                a.tube("ValveStem", (x, 0, top + 0.53), (x, -0.16, top + 0.53), 0.025, 0.025, "brass", seg=6)
                a.rbox("ValveLever", (x - 0.05, -0.5, top + 0.5), (x + 0.05, -0.14, top + 0.56), "wh_valve_red",
                       bev=0.02)
        # electric junction box + flexible conduit up to the ceiling run
        a.rbox("JBox", (-0.22, 0.38, top + 0.02), (0.22, 0.78, top + 0.3), "steel_dk", bev=0.03)
        a.tube("Conduit", (0, 0.58, top + 0.28), (0, 0.58, 7.0), 0.045, 0.045, "steel_dk", seg=8)
        # T&P relief valve on the front right, discharge pipe down to just above the floor
        th = 40
        tz = top - 0.55
        v0, v1 = az(th, R_ - 0.05, tz), az(th, R_ + 0.22, tz)
        a.tube("TPBoss", v0, v1, 0.07, 0.07, "brass", seg=10)
        vb = az(th, R_ + 0.3, tz)
        a.lathe("TPBody", [(0, -0.12), (0.1, -0.12), (0.11, 0.0), (0.1, 0.14), (0.06, 0.2), (0, 0.2)], "brass", seg=10,
                loc=vb)
        lv = az(th, R_ + 0.3, tz + 0.2)
        a.rbox("TPLever", (lv.x - 0.03, lv.y - 0.03, lv.z - 0.02), (lv.x + 0.03, lv.y + 0.03, lv.z + 0.03), "brass",
               bev=0.01)
        a.tube("TPLeverArm", lv, az(th - 9, R_ + 0.3, tz + 0.18), 0.02, 0.02, "brass", seg=6)
        pr = R_ + 0.3
        a.tube("TPPipe", az(th, pr, tz - 0.08), az(th, pr, 0.35), 0.06, 0.06, "wh_copper", seg=10)
        for i, zc in enumerate((3.8, 1.6)):   # clips holding the pipe off the jacket
            a.tube(f"Clip{i}", az(th, R_ - 0.03, zc), az(th, pr, zc), 0.035, 0.035, "steel_dk", seg=6)
        # drain valve at the bottom front
        dz = z0 + 0.45
        a.tube("DrainNipple", az(0, R_ - 0.05, dz), az(0, R_ + 0.16, dz), 0.055, 0.055, "brass", seg=10)
        a.lathe("DrainBody", [(0, -0.08), (0.08, -0.08), (0.09, 0.05), (0.06, 0.1), (0, 0.1)], "brass", seg=10,
                loc=az(0, R_ + 0.2, dz))
        a.tube("DrainBib", az(0, R_ + 0.2, dz - 0.02), az(0, R_ + 0.2, dz - 0.18), 0.045, 0.045, "brass", seg=10)


if __name__ == "__main__":
    lib = Library("gen_laundry")
    washer(lib)
    dryer(lib)
    top_loader(lib)
    utility_sink(lib)
    mop_sink(lib)
    water_heater(lib)
    lib.finish()
