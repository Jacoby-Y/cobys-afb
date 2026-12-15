"""Cinema lobby props for Big Boy Movies (ASSET_LIB.md section 12): art-deco lobby style, walnut, cream marble,
brass trim and deep red. Sizes follow the theater measured in Studio (theater_dims.md, 2026-12-14).

Front = -Y, 1 unit = 1 stud, pivot bottom centre (menu board: wall pivot, back centre). Every asset name starts with
"Cinema" so nothing clashes with the rest of the library. Studio category: CinemaProps.

- CinemaCounter 12.7 x 4.96 x 3.6: box office / concessions counter. Walnut body with reeded piers, cream marble
  top with a front overhang, glass candy display (CleanGlass) in brass frames, warm glow strip under the top lip.
- CinemaCounterEnd 5.0 x 4.96 x 3.6: matching return / end piece (no display, reeded front).
- CinemaPopcornCart 3.5 x 2.3 x 5.2: red cart on two spoked wheels, glass case (CleanGlass, all 4 sides), kettle
  hanging inside, popcorn heap (separate _Popcorn part), brass trim, small warm lamp.
- CinemaSodaFountain: countertop fountain, 4 nozzles + levers (separate), drip tray, branding panel (_TextFace).
- CinemaCupStack / CinemaCupStackLarge: nested paper soda cups.
- CinemaTicketScreen, CinemaTicketPrinter, CinemaServiceBell: counter-top items.
- CinemaKiosk 1.7 x 1.4 x 5.8: black self-service ticket kiosk, tilted screen (CleanScreen), card + ticket slots.
- CinemaStanchion 1.0 dia x 3.42 + CinemaStanchionBelt (6-long belt span, see notes to stretch it).
- CinemaRopePost (brass, eye hooks) + CinemaVelvetRope (crimson rope sagging between posts 4 apart).
- CinemaMenuBoard 4.3 x 4.1: wall-mounted brass deco frame, black board with a flat _ArtFace.
"""

import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R, smooth_profile  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402
from gen_bath import RR, loft, join_parts, no_collide  # noqa: E402
from gen_electronics import tilted  # noqa: E402

CAT = "CinemaProps"

PALETTE.update({
    "cin_marble": ("E8DFCB", 0.25, 0.0, "SmoothPlastic", 0),   # cream marble (colour only, no texture)
    "cin_red": ("8C1C24", 0.45, 0.0, "SmoothPlastic", 0),      # deep deco red paint
    "cin_velvet": ("9A1428", 0.92, 0.0, "SmoothPlastic", 0),   # crimson velvet rope
    "cin_belt": ("7E1A22", 0.6, 0.0, "SmoothPlastic", 0),      # stanchion belt webbing
    "cin_glow": ("F2B86A", 0.3, 0.0, "Neon", 0),               # warm, dim glow strip / lamp
    "cin_popcorn": ("F2D27E", 0.85, 0.0, "SmoothPlastic", 0),
    "cin_paper": ("F4F0E6", 0.8, 0.0, "SmoothPlastic", 0),     # paper cups, tickets
    "cin_board": ("141416", 0.5, 0.0, "SmoothPlastic", 0),     # menu board black
    "cin_cream": ("EFE3C4", 0.5, 0.0, "SmoothPlastic", 0),     # sign panels behind SurfaceGui text
    "cin_led": ("7FE08A", 0.3, 0.0, "Neon", 0),                # tiny status LED
})
REFLECTANCE.update({"cin_marble": 0.05})


def ring(a, role, Rm, r, swatch, loc, rot, seg=16, k=6, keep=False):
    """Torus: ring radius Rm, wire radius r, axis = local Z."""
    prof = [(Rm + r * math.cos(t), r * math.sin(t)) for t in (i * math.tau / k for i in range(k))]
    return a.lathe(role, prof, swatch, seg=seg, closed=True, loc=loc, rot=rot, keep=keep)


def ziggurat(a, role, cx, yface, z0, widths, step, swatch, depth=0.05):
    """Stepped art-deco motif on a front face (yface = face y, -Y side), widest step at the bottom."""
    for i, w in enumerate(widths):
        a.rbox(f"{role}{i}", (cx - w / 2, yface - depth, z0 + i * step), (cx + w / 2, yface + 0.02, z0 + (i + 1) * step),
               swatch, bev=0.015)


# ------------------------------------------------------------------ counter
def counter(lib, name, W=12.7, D=4.96, display=True):
    hx = W / 2
    yf, yb = -2.0, 2.3          # body front / back (top overhangs the front by 0.48)
    zt0, zt1 = 3.05, 3.6        # marble top
    note = (f"Art-deco counter {W} x {D} x {zt1}: walnut body, cream marble top {zt1 - zt0:.2f} thick overhanging the "
            "customer side (-Y) by 0.48, brass trim, a dim warm glow strip (Neon) under the front lip with a soft "
            "PointLight (0.22). Staff side (+Y) has decorative cupboard doors (not separate, they don't open). ")
    if display:
        note += ("Centre front is an 8.7-wide candy display: glass = CinemaCounter_CleanGlass (window wiping, one mesh, "
                 "3 panes between brass mullions), shelf + candy boxes behind it. The Studio box office also had a "
                 "trim frame up to 7.15 tall above the counter: that belongs to the backdrop/sign family, not here.")
    else:
        note += "Return / end piece without a display; stands against the end of CinemaCounter, turned 90 deg."
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        # plinth (recessed toe kick) + brass kick band
        a.rbox("Plinth", (-hx + 0.12, yf + 0.14, 0.0), (hx - 0.12, yb - 0.14, 0.34), "wood_dk", bev=0.04)
        a.rbox("KickBand", (-hx + 0.02, yf - 0.03, 0.3), (hx - 0.02, yf + 0.12, 0.42), "brass", bev=0.02)
        dw = 4.35 if display else 0.0
        if display:
            for s in (-1, 1):   # piers either side of the display
                xa, xb = sorted((s * hx, s * dw))
                a.rbox(f"Pier{s}", (xa, yf, 0.32), (xb, yb, zt0 + 0.01), "walnut", bev=0.05, seg=2)
            # display cavity: floor, header, red back, marble shelf, brass frame, glass
            a.rbox("DispFloor", (-dw - 0.02, yf + 0.04, 0.32), (dw + 0.02, yb, 0.62), "walnut", bev=0.03)
            a.rbox("DispHead", (-dw - 0.02, yf, 2.7), (dw + 0.02, yb, zt0 + 0.01), "walnut", bev=0.04, seg=2)
            a.rbox("DispBack", (-dw - 0.02, yf + 0.76, 0.6), (dw + 0.02, yf + 0.86, 2.72), "cin_red", bev=0.02)
            a.rbox("Core", (-dw - 0.02, yf + 0.84, 0.6), (dw + 0.02, yb, 2.72), "walnut", bev=0.03)
            a.rbox("Shelf", (-dw - 0.02, yf + 0.18, 1.62), (dw + 0.02, yf + 0.8, 1.68), "cin_marble", bev=0.015)
            for x in (-2.9, 0.0, 2.9):   # brass shelf brackets
                a.rbox(f"ShelfBr{x}", (x - 0.04, yf + 0.5, 1.44), (x + 0.04, yf + 0.78, 1.63), "brass", bev=0.01)
            a.rbox("FrameB", (-dw - 0.06, yf - 0.04, 0.56), (dw + 0.06, yf + 0.14, 0.68), "brass", bev=0.02)
            a.rbox("FrameT", (-dw - 0.06, yf - 0.04, 2.62), (dw + 0.06, yf + 0.14, 2.74), "brass", bev=0.02)
            for x in (-dw, dw):
                a.rbox(f"FrameS{x}", (x - 0.07, yf - 0.04, 0.56), (x + 0.07, yf + 0.14, 2.74), "brass", bev=0.02)
            for x in (-1.45, 1.45):
                a.rbox(f"Mullion{x}", (x - 0.04, yf - 0.02, 0.6), (x + 0.04, yf + 0.13, 2.7), "brass", bev=0.012)
            a.rbox("CleanGlass", (-dw + 0.02, yf + 0.05, 0.64), (dw - 0.02, yf + 0.09, 2.66), "glass", bev=0.01)
            # candy boxes on the floor and shelf (lean, deliberate rhythm)
            sw = ("cin_red", "cin_popcorn", "cin_cream", "cin_red", "black", "cin_popcorn", "cin_cream", "cin_red")
            for i in range(8):
                x = -3.75 + i * 1.07
                h = 0.5 if i % 2 else 0.62
                a.rbox(f"BoxF{i}", (x - 0.32, yf + 0.25, 0.615), (x + 0.32, yf + 0.65, 0.615 + h), sw[i], bev=0.025)
                h2 = 0.44 if i % 3 else 0.56
                a.rbox(f"BoxS{i}", (x - 0.3, yf + 0.28, 1.675), (x + 0.3, yf + 0.66, 1.675 + h2), sw[(i + 3) % 8],
                       bev=0.025)
        else:
            a.rbox("Body", (-hx, yf, 0.32), (hx, yb, zt0 + 0.01), "walnut", bev=0.05, seg=2)
        # reeded (fluted) piers: half-sunk walnut reeds on the front
        spans = [(-hx, -dw), (dw, hx)] if display else [(-hx, hx)]
        for xa, xb in spans:
            w = xb - xa
            n = max(4, int((w - 0.5) / 0.3))
            pitch = (w - 0.5) / n
            for i in range(n + 1):
                x = xa + 0.25 + i * pitch
                a.tube(f"Reed{xa:.1f}_{i}", (x, yf + 0.02, 0.38), (x, yf + 0.02, 2.93), 0.075, 0.075, "walnut", seg=8)
            ziggurat(a, f"Zig{xa:.1f}", (xa + xb) / 2, yf, 2.56, (min(1.4, w * 0.7), min(0.95, w * 0.48), 0.5), 0.1,
                     "brass")
        # brass band under the top, glow strip in a brass channel under the overhang
        a.rbox("TopBand", (-hx + 0.02, yf - 0.05, 2.9), (hx - 0.02, yf + 0.1, zt0 + 0.01), "brass", bev=0.02)
        a.rbox("GlowChannel", (-hx + 0.3, yf - 0.4, 2.97), (hx - 0.3, yf - 0.25, zt0 + 0.01), "brass", bev=0.015)
        a.rbox("Glow", (-hx + 0.36, yf - 0.36, 2.94), (hx - 0.36, yf - 0.29, 2.975), "cin_glow", bev=0.008)
        a.light("Glow", brightness=0.22, range_=8, color="FFD9A0")
        # marble top with a thin brass inlay line on the front edge
        a.rbox("Top", (-hx, -D / 2, zt0), (hx, D / 2, zt1), "cin_marble", bev=0.08, seg=2)
        a.rbox("Inlay", (-hx + 0.1, -D / 2 - 0.012, zt0 + 0.2), (hx - 0.1, -D / 2 + 0.05, zt0 + 0.26), "brass",
               bev=0.01)
        # staff side cupboard doors + brass knobs
        n = max(2, round(W / 2.5))
        dwid = (W - 0.4) / n
        for i in range(n):
            x0 = -hx + 0.2 + i * dwid
            a.rbox(f"Door{i}", (x0 + 0.05, yb - 0.02, 0.5), (x0 + dwid - 0.05, yb + 0.05, 2.75), "walnut", bev=0.03)
            a.rbox(f"DoorPanel{i}", (x0 + 0.3, yb + 0.03, 0.75), (x0 + dwid - 0.3, yb + 0.08, 2.5), "walnut", bev=0.03)
            kx = x0 + dwid - 0.2 if i % 2 == 0 else x0 + 0.2
            a.tube(f"Knob{i}", (kx, yb + 0.04, 1.9), (kx, yb + 0.16, 1.9), 0.05, 0.06, "brass", seg=10, cap_round=0.8)


# ------------------------------------------------------------------ popcorn cart
def spoked_wheel(a, tag, cx, cy, Rw, w):
    rot = (0, math.pi / 2, 0)       # lathe axis Z -> X
    cz = Rw
    tyre = [(Rw - 0.1, -w / 2), (Rw - 0.03, -w / 2), (Rw, -w / 4), (Rw, w / 4), (Rw - 0.03, w / 2), (Rw - 0.1, w / 2)]
    a.lathe(f"Tyre{tag}", tyre, "black", seg=16, closed=True, loc=(cx, cy, cz), rot=rot)
    rim = [(Rw - 0.16, -w * 0.38), (Rw - 0.08, -w * 0.38), (Rw - 0.08, w * 0.38), (Rw - 0.16, w * 0.38)]
    a.lathe(f"Rim{tag}", rim, "cin_red", seg=16, closed=True, loc=(cx, cy, cz), rot=rot)
    hub = [(0, -w * 0.8), (0.07, -w * 0.8), (0.11, -w * 0.55), (0.11, w * 0.55), (0.07, w * 0.8), (0, w * 0.8)]
    a.lathe(f"Hub{tag}", hub, "brass", seg=8, loc=(cx, cy, cz), rot=rot)
    for i in range(6):
        t = i * math.tau / 6
        c, s = math.cos(t), math.sin(t)
        a.tube(f"Spoke{tag}{i}", (cx, cy + 0.08 * c, cz + 0.08 * s), (cx, cy + (Rw - 0.13) * c, cz + (Rw - 0.13) * s),
               0.03, 0.022, "cin_red", seg=4)


def popcorn_cart(lib, name="CinemaPopcornCart"):
    note = ("Popcorn machine cart 3.5 x 2.3 x 5.2. Glass case = CinemaPopcornCart_CleanGlass (all 4 panes in one "
            "mesh, window wiping). Popcorn heap = CinemaPopcornCart_Popcorn (separate, could be shrunk/hidden). "
            "Kettle hangs from the roof inside the case. Small warm PointLight (0.28) on the Lamp bulb under the roof. "
            "Header panel CinemaPopcornCart_TextFace on the front of the roof band: put 'POPCORN' on it with a "
            "SurfaceGui (Face = Front). Two spoked wheels at the back, brass legs at the front.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        bx, by = 1.45, 0.95
        # cabinet
        a.rbox("Cabinet", (-bx, -by, 0.6), (bx, by, 2.6), "cin_red", bev=0.05)
        a.rbox("CabBase", (-bx - 0.04, -by - 0.04, 0.52), (bx + 0.04, by + 0.04, 0.68), "brass", bev=0.03)
        a.rbox("FrontPanel", (-bx + 0.22, -by - 0.04, 0.85), (bx - 0.22, -by + 0.02, 2.35), "cin_red", bev=0.03)
        for (xa, za, xb, zb) in ((-bx + 0.18, 0.81, bx - 0.18, 0.87), (-bx + 0.18, 2.33, bx - 0.18, 2.39),
                                 (-bx + 0.18, 0.81, -bx + 0.24, 2.39), (bx - 0.24, 0.81, bx - 0.18, 2.39)):
            a.rbox(f"PanelTrim{xa:.2f}{za:.2f}", (xa, -by - 0.06, za), (xb, -by + 0.02, zb), "brass", bev=0.01)
        ziggurat(a, "Zig", 0.0, -by - 0.04, 1.25, (1.4, 1.0, 0.6, 0.25), 0.16, "brass", depth=0.04)
        # rear access door (staff side) + knob
        a.rbox("RearDoor", (-0.9, by - 0.02, 0.85), (0.9, by + 0.05, 2.35), "cin_red", bev=0.03)
        a.tube("RearKnob", (0.7, by + 0.04, 1.6), (0.7, by + 0.16, 1.6), 0.05, 0.06, "brass", seg=8)
        # wheels at the back, legs with ball feet at the front
        wy, Rw = 0.35, 0.62
        for s in (-1, 1):
            spoked_wheel(a, s, s * (bx + 0.16), wy, Rw, 0.14)
            a.tube(f"Axle{s}", (s * (bx - 0.1), wy, Rw), (s * (bx + 0.26), wy, Rw), 0.05, 0.05, "brass", seg=8)
            a.tube(f"Leg{s}", (s * 1.15, -0.7, 0.12), (s * 1.15, -0.7, 0.62), 0.06, 0.08, "brass", seg=8)
            a.lathe(f"Foot{s}", smooth_profile([(0, 0), (0.1, 0.02), (0.13, 0.08), (0.08, 0.16), (0, 0.18)], 1),
                    "brass", seg=10, loc=(s * 1.15, -0.7, 0))
        # deck under the case
        a.rbox("Deck", (-1.62, -1.05, 2.58), (1.62, 1.05, 2.76), "cin_red", bev=0.04)
        a.rbox("DeckBand", (-1.65, -1.08, 2.6), (1.65, 1.08, 2.66), "brass", bev=0.015)
        # glass case: brass corner posts, 4 panes (one CleanGlass mesh)
        cx, cy, z0, z1 = 1.55, 0.95, 2.75, 4.5
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.rbox(f"Post{sx}{sy}", (sx * cx - 0.07, sy * cy - 0.07, z0 - 0.01), (sx * cx + 0.07, sy * cy + 0.07, z1 + 0.01),
                       "brass", bev=0.025)
        panes = [a.rbox("CleanGlass", (-cx + 0.05, -cy - 0.02, z0), (cx - 0.05, -cy + 0.02, z1), "glass", bev=0.008),
                 a.rbox("CleanGlassB", (-cx + 0.05, cy - 0.02, z0), (cx - 0.05, cy + 0.02, z1), "glass", bev=0.008,
                        keep=True)]
        for sx in (-1, 1):
            panes.append(a.rbox(f"CleanGlassS{sx}", (sx * cx - 0.02, -cy + 0.05, z0), (sx * cx + 0.02, cy - 0.05, z1),
                                "glass", bev=0.008, keep=True))
        join_parts(a, panes)
        # roof band (header) + stepped cap
        a.rbox("RoofBand", (-1.66, -1.06, z1), (1.66, 1.06, 4.92), "cin_red", bev=0.04)
        a.rbox("TextFace", (-1.3, -1.09, z1 + 0.05), (1.3, -1.04, 4.87), "cin_cream", bev=0.01, keep=True)
        a.rbox("RoofTrim", (-1.7, -1.1, 4.9), (1.7, 1.1, 4.97), "brass", bev=0.02)
        a.rbox("RoofCap", (-1.6, -1.0, 4.95), (1.6, 1.0, 5.12), "cin_red", bev=0.05, seg=2, taper=(0.92, 0.88))
        a.lathe("Finial", smooth_profile([(0, 0), (0.12, 0), (0.1, 0.03), (0.05, 0.05), (0.06, 0.08), (0, 0.1)], 1),
                "brass", seg=10, loc=(0, 0, 5.1))
        # kettle hanging from the roof: rod, motor housing, lid, pot, lugs
        a.tube("Rod", (0, 0, 4.3), (0, 0, z1 + 0.02), 0.04, 0.04, "steel_dk", seg=8)
        a.rbox("Motor", (-0.22, -0.18, 4.22), (0.22, 0.18, 4.4), "steel_dk", bev=0.05, seg=2)
        pot = smooth_profile([(0, 3.7), (0.4, 3.7), (0.58, 3.76), (0.63, 3.9), (0.64, 4.1), (0.67, 4.14),
                              (0.6, 4.15), (0, 4.15)], 2)
        a.lathe("Kettle", pot, "steel", seg=14)
        a.lathe("KettleLid", smooth_profile([(0, 4.14), (0.62, 4.14), (0.5, 4.2), (0.25, 4.24), (0, 4.25)], 1),
                "steel", seg=14)
        for s in (-1, 1):
            a.tube(f"Lug{s}", (s * 0.6, 0, 4.05), (s * 0.82, 0, 4.05), 0.04, 0.04, "black", seg=8)
        # popcorn heap (lumpy loft) + a few loose kernels on it, one separate mesh
        zd = z0
        secs = [RR(1.42, 0.85, 0.3, zd), RR(1.4, 0.83, 0.3, zd + 0.18), RR(1.32, 0.78, 0.3, zd + 0.36),
                RR(1.18, 0.68, 0.28, zd + 0.52), RR(0.98, 0.56, 0.26, zd + 0.66), RR(0.72, 0.42, 0.22, zd + 0.78),
                RR(0.4, 0.24, 0.16, zd + 0.86)]
        heap = loft(a, "Popcorn", secs, "cin_popcorn", k=6, cap0=True, cap1=True, keep=True)
        me = heap.data
        top_verts = []
        for v in me.vertices:
            p = v.co
            if p.z > zd + 0.02:
                n = (0.06 * math.sin(17 * p.x + 5 * p.y) * math.sin(19 * p.y + 7 * p.z)
                     + 0.04 * math.sin(29 * p.x + 23 * p.z + 1.3) * math.cos(31 * p.y))
                d = Vector((p.x, p.y * 1.4, (p.z - zd) * 1.2)).normalized()
                v.co = p + d * n
                if p.z > zd + 0.45:
                    top_verts.append(v.co.copy())
        kern = [heap]
        for i, p in enumerate(top_verts[1::4][:8]):
            prof = [(0, -0.1), (0.09, -0.06), (0.12, 0.0), (0.08, 0.07), (0, 0.1)]
            kern.append(a.lathe(f"Kernel{i}", prof, "cin_popcorn", seg=5, loc=tuple(p),
                                rot=(R(37 * i), R(53 * i), 0), keep=True))
        join_parts(a, kern)
        # lamp: small warm bulb in a brass cup under the roof, at the back
        a.lathe("LampCup", [(0, 4.42), (0.12, 4.42), (0.14, z1 + 0.01), (0, z1 + 0.01)], "brass", seg=12,
                loc=(0, 0.7, 0))
        a.lathe("Lamp", smooth_profile([(0, 4.31), (0.07, 4.33), (0.09, 4.38), (0.07, 4.43), (0, 4.43)], 2),
                "cin_glow", seg=10, loc=(0, 0.7, 0))
        a.light("Lamp", brightness=0.28, range_=9, color="FFD9A0")


# ------------------------------------------------------------------ soda fountain
def soda_fountain(lib, name="CinemaSodaFountain"):
    note = ("Countertop soda fountain 3.1 x 1.75 x 2.4: sits on a counter top (pivot = its base). 4 nozzles; each lever "
            "is a separate part CinemaSodaFountain_Lever1..4 (non-colliding, moves: rotate about X at its top edge so "
            "the bottom swings +Y ~12 deg when a cup pushes it). Branding panel CinemaSodaFountain_TextFace on the "
            "upper front: put the drinks brand / 'BIG BOY MOVIES' on it with a SurfaceGui (Face = Front). Drip tray "
            "with a grille at the front.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Body", (-1.5, -0.1, 0.0), (1.5, 0.85, 2.3), "steel", bev=0.06, seg=2)
        a.rbox("TopCap", (-1.55, -0.16, 2.28), (1.55, 0.9, 2.4), "brass", bev=0.03, seg=2)
        for i in range(5):   # rear cooling louvres + service panel seam
            z = 1.25 + i * 0.16
            a.rbox(f"Louvre{i}", (-0.9, 0.83, z), (0.9, 0.9, z + 0.07), "steel_dk", bev=0.015)
        a.rbox("ServicePanel", (-1.2, 0.83, 0.3), (1.2, 0.88, 1.05), "steel", bev=0.02)
        for s in (-1, 1):    # brass deco reeds on the side faces
            for k in range(3):
                y = 0.15 + k * 0.25
                a.tube(f"SideReed{s}{k}", (s * 1.5, y, 0.25), (s * 1.5, y, 2.1), 0.04, 0.04, "brass", seg=6)
        a.rbox("PanelBack", (-1.38, -0.14, 1.55), (1.38, -0.06, 2.2), "brass", bev=0.02)
        a.rbox("TextFace", (-1.3, -0.17, 1.6), (1.3, -0.11, 2.15), "cin_red", bev=0.01, keep=True)
        # valve block across the front with nozzles and flavour labels
        a.rbox("ValveBlock", (-1.42, -0.5, 1.08), (1.42, -0.05, 1.45), "steel", bev=0.05, seg=2)
        a.rbox("ValveTrim", (-1.44, -0.52, 1.4), (1.44, -0.08, 1.46), "chrome", bev=0.015)
        lab = ("cin_red", "cin_popcorn", "black", "cin_cream")
        for i, x in enumerate((-1.05, -0.35, 0.35, 1.05)):
            a.rbox(f"Label{i}", (x - 0.26, -0.53, 1.17), (x + 0.26, -0.48, 1.36), lab[i], bev=0.01)
            a.lathe(f"Nozzle{i}", smooth_profile([(0, 0.82), (0.05, 0.82), (0.07, 0.86), (0.075, 0.98), (0.1, 1.04),
                                                  (0.11, 1.09), (0, 1.09)], 1), "chrome", seg=10, loc=(x, -0.3, 0))
            lev = a.rbox(f"Lever{i + 1}", (x - 0.13, -0.16, 0.7), (x + 0.13, -0.11, 1.1), "black", bev=0.02, keep=True)
            lev.rotation_euler = (R(-8), 0, 0)
            lev["collide"] = False
        # drip tray with a grille
        a.rbox("Tray", (-1.5, -0.75, 0.0), (1.5, -0.05, 0.14), "steel_dk", bev=0.03)
        for i in range(12):
            x = -1.35 + i * (2.7 / 11)
            a.rbox(f"Grille{i}", (x - 0.04, -0.7, 0.12), (x + 0.04, -0.1, 0.17), "chrome", bev=0.012)
        a.rbox("Splash", (-1.48, -0.12, 0.14), (1.48, -0.08, 0.75), "steel_dk", bev=0.015)


# ------------------------------------------------------------------ cup stacks
def cup_stack(lib, name, rb, rt, H, n, step):
    note = (f"{n} nested paper soda cups (mouth {2 * rt:.2f}, height {H}), red band on the bottom cup. "
            "Non-colliding decor for the counter top.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        def r_at(z, base):
            return rb + (rt - rb) * (z - base) / H
        prof = [(0, 0), (rb - 0.02, 0), (rb, 0.03)]
        for i in range(n):
            base = i * step
            rim = base + H
            prof.append((rt + 0.015, rim))
            if i < n - 1:
                prof.append((r_at(rim + 0.004, base + step), rim + 0.004))
        top = (n - 1) * step + H
        prof += [(rt - 0.02, top + 0.005), (r_at(top - 0.25, (n - 1) * step) - 0.02, top - 0.25), (0, top - 0.25)]
        a.lathe("Cups", prof, "cin_paper", seg=14)
        z0, z1 = 0.12 * H, 0.62 * H
        band = [(r_at(z0, 0) + 0.003, z0), (r_at(z1, 0) + 0.003, z1), (r_at(z1, 0) - 0.01, z1), (r_at(z0, 0) - 0.01, z0)]
        a.lathe("Band", band, "cin_red", seg=14, closed=True)
        no_collide(a)


# ------------------------------------------------------------------ ticket screen, printer, bell
def ticket_screen(lib, name="CinemaTicketScreen"):
    note = ("Small customer-facing ticket screen on a stand, 1.1 x 0.55 x 1.12, stands on the counter top. Screen = "
            "CinemaTicketScreen_CleanScreen (wipeable glass; put a showtime/price SurfaceGui on its front).")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.lathe("Base", smooth_profile([(0, 0), (0.27, 0), (0.28, 0.02), (0.24, 0.05), (0.08, 0.07), (0, 0.07)], 1),
                "blk_metal", seg=16, loc=(0, 0.05, 0))
        a.tube("Neck", (0, 0.07, 0.05), (0, 0.07, 0.45), 0.045, 0.04, "chrome", seg=10)
        ang = -10
        a.rbox("Hinge", (-0.1, 0.0, 0.4), (0.1, 0.12, 0.5), "blk_metal", bev=0.03)
        tilted(a, "Bezel", (0, -0.02, 0.45), (-0.55, -0.04, 0.0), (0.55, 0.04, 0.68), ang, "black", bev=0.025, seg=2)
        tilted(a, "CleanScreen", (0, -0.02, 0.45), (-0.5, -0.06, 0.06), (0.5, -0.03, 0.63), ang, "screen", bev=0.008)
        tilted(a, "Back", (0, -0.02, 0.45), (-0.35, 0.03, 0.15), (0.35, 0.09, 0.53), ang, "panel_dk", bev=0.03)


def ticket_printer(lib, name="CinemaTicketPrinter"):
    note = ("Ticket printer 0.7 x 0.95 x 0.52 for the counter top: ticket slot on the front with a paper ticket "
            "half out (part of the paper mesh), green status LED.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Body", (-0.35, -0.4, 0.0), (0.35, 0.5, 0.42), "panel_dk", bev=0.05, seg=2)
        a.rbox("Lid", (-0.33, -0.25, 0.4), (0.33, 0.48, 0.5), "black", bev=0.04, seg=2)
        a.rbox("SlotBezel", (-0.24, -0.43, 0.26), (0.24, -0.36, 0.36), "chrome", bev=0.015)
        a.rbox("Slot", (-0.2, -0.445, 0.295), (0.2, -0.4, 0.325), "black", bev=0.005)
        a.rbox("Ticket", (-0.17, -0.68, 0.305), (0.17, -0.38, 0.315), "cin_paper", bev=0.003, rot=(R(-12), 0, 0))
        a.rbox("Led", (0.22, -0.43, 0.12), (0.27, -0.38, 0.16), "cin_led", bev=0.01)
        a.rbox("Button", (0.12, -0.43, 0.1), (0.18, -0.38, 0.18), "plastic_g", bev=0.012)
        for s in (-1, 1):
            a.rbox(f"Foot{s}", (s * 0.25 - 0.06, -0.32, -0.02), (s * 0.25 + 0.06, 0.42, 0.02), "rubber", bev=0.01)


def service_bell(lib, name="CinemaServiceBell"):
    with lib.asset(name, category=CAT, collision="Box",
                   notes="Classic chrome service bell on a black base, 0.36 dia x 0.3, for the counter top. "
                         "The plunger is part of the brass mesh (no separate moving part).") as a:
        a.lathe("Base", smooth_profile([(0, 0), (0.17, 0), (0.18, 0.02), (0.17, 0.06), (0, 0.06)], 1), "black", seg=16)
        a.lathe("Dome", smooth_profile([(0, 0.055), (0.15, 0.055), (0.145, 0.1), (0.12, 0.16), (0.07, 0.19),
                                        (0, 0.2)], 2), "chrome", seg=16)
        a.tube("Plunger", (0, 0, 0.19), (0, 0, 0.27), 0.012, 0.012, "brass", seg=8)
        a.lathe("Knob", smooth_profile([(0, 0.26), (0.03, 0.262), (0.035, 0.28), (0.02, 0.295), (0, 0.3)], 1),
                "brass", seg=8)


# ------------------------------------------------------------------ kiosk
def kiosk(lib, name="CinemaKiosk"):
    note = ("Self-service ticket kiosk 1.7 x 1.4 x 5.8, black. Screen = CinemaKiosk_CleanScreen (window wiping), "
            "tilted back 8 deg. Card slot (right, under the screen) and ticket printer slot (centre, waist height). "
            "Header CinemaKiosk_TextFace: put 'TICKETS' on it with a SurfaceGui (Face = Front). The 7 x 1.6 "
            "self-service sign above is a separate sign asset.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Plinth", (-0.85, -0.7, 0.0), (0.85, 0.7, 0.25), "blk_metal", bev=0.05, seg=2)
        a.rbox("Column", (-0.72, -0.55, 0.22), (0.72, 0.55, 5.3), "black", bev=0.1, seg=2)
        for s in (-1, 1):   # red deco side stripes
            a.rbox(f"Stripe{s}", (s * 0.72 - 0.02, -0.3, 0.6), (s * 0.72 + 0.02, 0.3, 4.8), "cin_red", bev=0.01)
            a.rbox(f"StripeB{s}", (s * 0.72 - 0.03, -0.035, 0.6), (s * 0.72 + 0.03, 0.035, 4.8), "brass", bev=0.01)
        a.rbox("Header", (-0.8, -0.62, 5.25), (0.8, 0.62, 5.8), "black", bev=0.08, seg=2)
        a.rbox("HeaderTrim", (-0.82, -0.64, 5.22), (0.82, 0.64, 5.3), "brass", bev=0.02)
        a.rbox("TextFace", (-0.68, -0.66, 5.36), (0.68, -0.6, 5.72), "cin_cream", bev=0.01, keep=True)
        # tilted screen head
        ang = -8
        base = (0, -0.78, 3.55)
        tilted(a, "Bezel", base, (-0.7, -0.05, 0.0), (0.7, 0.16, 1.55), ang, "blk_metal", bev=0.05, seg=2)
        tilted(a, "CleanScreen", base, (-0.62, -0.08, 0.12), (0.62, -0.03, 1.45), ang, "screen", bev=0.01)
        ziggurat(a, "Zig", 0.0, -0.55, 0.7, (1.0, 0.72, 0.44, 0.18), 0.14, "brass", depth=0.03)
        a.rbox("Ledge", (-0.7, -0.9, 3.35), (0.7, -0.5, 3.6), "blk_metal", bev=0.05, seg=2)
        # card slot (right) with a keypad, ticket printer slot (centre)
        a.rbox("CardBezel", (0.22, -0.63, 2.95), (0.6, -0.5, 3.25), "chrome", bev=0.03)
        a.rbox("CardSlot", (0.27, -0.645, 3.1), (0.55, -0.6, 3.14), "black", bev=0.005)
        a.rbox("Keypad", (-0.6, -0.62, 2.9), (0.05, -0.5, 3.25), "panel_dk", bev=0.03)
        for r in range(3):
            for c in range(3):
                x, z = -0.5 + c * 0.2, 2.97 + r * 0.09
                a.rbox(f"Key{r}{c}", (x - 0.07, -0.65, z), (x + 0.07, -0.6, z + 0.06), "steel", bev=0.01)
        a.rbox("PrintBezel", (-0.4, -0.63, 2.1), (0.4, -0.5, 2.36), "chrome", bev=0.03)
        a.rbox("PrintSlot", (-0.32, -0.645, 2.2), (0.32, -0.6, 2.24), "black", bev=0.005)
        a.rbox("Ticket", (-0.15, -0.82, 2.215), (0.15, -0.6, 2.225), "cin_paper", bev=0.003, rot=(R(-15), 0, 0))
        a.rbox("Kick", (-0.73, -0.57, 0.24), (0.73, 0.57, 0.42), "brass", bev=0.02)


# ------------------------------------------------------------------ stanchion + belt
def stanchion(lib, name="CinemaStanchion"):
    note = ("Queue stanchion 1.0 dia x 3.42: brass weighted base, chrome post, black belt cassette with a brass cap. "
            "Belt slot faces +X (Roblox local +X) with a stub of belt and clip showing; the belt receiver slot is on "
            "-X at the same height. Use CinemaStanchionBelt for the stretched belt: its bottom edge goes at 3.17 "
            "above this stanchion's pivot.")
    with lib.asset(name, category=CAT, collision="Hull", notes=note) as a:
        a.lathe("Pad", [(0, 0), (0.48, 0), (0.48, 0.03), (0, 0.03)], "rubber", seg=20)
        a.lathe("Base", smooth_profile([(0, 0.02), (0.5, 0.02), (0.5, 0.06), (0.44, 0.11), (0.25, 0.16),
                                        (0.12, 0.2), (0.09, 0.26), (0, 0.26)], 2), "brass", seg=20)
        a.tube("Post", (0, 0, 0.22), (0, 0, 3.02), 0.065, 0.065, "chrome", seg=12)
        a.lathe("Collar", smooth_profile([(0, 2.9), (0.1, 2.9), (0.12, 2.94), (0.1, 3.0), (0, 3.0)], 1), "brass",
                seg=12)
        a.lathe("Cassette", [(0, 2.98), (0.14, 2.98), (0.15, 3.0), (0.15, 3.33), (0.14, 3.35), (0, 3.35)], "black",
                seg=16)
        a.lathe("Cap", smooth_profile([(0, 3.33), (0.155, 3.33), (0.15, 3.37), (0.1, 3.41), (0, 3.42)], 1), "brass",
                seg=16)
        a.rbox("BeltStub", (0.12, -0.01, 3.17), (0.22, 0.01, 3.33), "cin_belt", bev=0.004)
        a.rbox("Clip", (0.2, -0.04, 3.15), (0.3, 0.04, 3.35), "black", bev=0.015)
        a.rbox("Receiver", (-0.21, -0.05, 3.14), (-0.12, 0.05, 3.36), "chrome", bev=0.015)
        a.rbox("ReceiverSlot", (-0.215, -0.012, 3.16), (-0.19, 0.012, 3.34), "black", bev=0.003)


def stanchion_belt(lib, name="CinemaStanchionBelt"):
    note = ("Retractable queue belt, 6.0-long span along X (red webbing 0.16 tall) with the black end clip at +X. "
            "Pivot (bottom centre) sits 3.1 from either end; the -X end (x = -3.1 from the pivot) tucks into a "
            "stanchion's cassette and the clip end (+X) hooks into the next stanchion's receiver. Place it with its "
            "pivot 3.15 above the floor (stanchion slot height), along the line between two posts. As built it spans "
            "posts 6.42 apart (belt starts 0.1 from the first post's centre). To span posts D apart (centre to "
            "centre): keep the belt's start 0.1 from the first post, set CinemaStanchionBelt_Belt.Size.X = D - 0.42 "
            "(re-centre it), and move the Clip parts so their centre is D - 0.25 from the first post's centre "
            "(Model:ScaleTo is uniform, so stretch the Belt part only). Non-colliding.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Belt", (0.0, -0.01, 0.02), (6.0, 0.01, 0.18), "cin_belt", bev=0.004, keep=True)
        a.rbox("Clip", (5.95, -0.04, 0.0), (6.2, 0.04, 0.2), "black", bev=0.015)
        a.rbox("ClipTongue", (6.15, -0.012, 0.03), (6.22, 0.012, 0.17), "chrome", bev=0.004)
        no_collide(a)


# ------------------------------------------------------------------ rope post + velvet rope
HOOK_Z = 2.2      # eye hook centre height on the rope post
HOOK_X = 0.17     # eye hook centre offset from the post axis


def rope_post(lib, name="CinemaRopePost"):
    note = (f"Brass rope barrier post 0.9 dia x 2.6 (weighted domed base, 0.24 post, 0.4 ball top). Eye hooks on "
            f"both sides (+X and -X), ring centres {HOOK_X} out from the post axis at {HOOK_Z} above the pivot. "
            "Space posts 4.0 apart (centre to centre) for CinemaVelvetRope.")
    with lib.asset(name, category=CAT, collision="Hull", notes=note) as a:
        a.lathe("Pad", [(0, 0), (0.43, 0), (0.43, 0.025), (0, 0.025)], "rubber", seg=20)
        a.lathe("Base", smooth_profile([(0, 0.02), (0.45, 0.02), (0.45, 0.07), (0.4, 0.13), (0.26, 0.2),
                                        (0.15, 0.25), (0.13, 0.3), (0, 0.3)], 2), "brass", seg=20)
        a.lathe("Post", smooth_profile([(0, 0.28), (0.13, 0.28), (0.1, 0.36), (0.12, 0.4), (0.11, 0.46),
                                        (0.105, 1.3), (0.1, 2.05), (0.12, 2.1), (0.12, 2.3), (0.1, 2.36),
                                        (0.14, 2.4), (0, 2.4)], 1), "brass", seg=14)
        a.lathe("Ball", smooth_profile([(0, 2.37), (0.12, 2.39), (0.19, 2.46), (0.2, 2.5), (0.18, 2.56),
                                        (0.11, 2.59), (0, 2.6)], 2), "brass", seg=14)
        for s in (-1, 1):
            ring(a, f"Eye{s}", 0.07, 0.018, "brass", (s * HOOK_X, 0, HOOK_Z), (R(90), 0, 0), seg=12, k=5)


def velvet_rope(lib, name="CinemaVelvetRope"):
    span = 4.0
    sag = 0.55
    tip = span / 2 - HOOK_X - 0.12     # hook reaches back into the eye ring
    zend = HOOK_Z - 0.2
    note = (f"Crimson velvet rope for two CinemaRopePost {span} apart (centre to centre), brass end caps and snap "
            f"hooks. The hooks reach the post eyes at {HOOK_Z} above the floor. Its pivot (bottom centre) is the "
            f"bottom of the sag, so place the pivot at floor + {zend - sag - 0.1:.2f}, midway between the posts, "
            "rope along X. Non-colliding.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        L = tip - 0.25
        pts = []
        for i in range(7):
            x = -L + 2 * L * i / 6
            pts.append((x, 0, zend - sag * (1 - (x / L) ** 2)))
        a.sweep("Rope", pts, 0.09, "cin_velvet", res=4)
        slope = 2 * sag / L                 # dz/dx at the right end
        d = Vector((1, 0, slope)).normalized()
        for s in (-1, 1):
            p = Vector((s * L, 0, zend))
            dd = Vector((s * d.x, 0, d.z))
            q0 = p - dd * 0.05
            q1 = p + dd * 0.2
            prof = smooth_profile([(0, 0), (0.1, 0.0), (0.115, 0.05), (0.11, 0.17), (0.07, 0.24), (0.035, 0.25),
                                   (0, 0.25)], 1)
            rot = Vector((0, 0, 1)).rotation_difference(dd).to_euler()
            a.lathe(f"Cap{s}", prof, "brass", seg=10, loc=tuple(q0), rot=tuple(rot))
            e = q1 + dd * 0.0
            ex = s * (span / 2 - HOOK_X)    # eye ring centre x
            hook = [tuple(e - dd * 0.03), (e.x + s * 0.06, 0, e.z + 0.06), (ex + s * 0.02, 0, HOOK_Z - 0.04),
                    (ex - s * 0.03, 0, HOOK_Z - 0.06), (ex - s * 0.06, 0, HOOK_Z - 0.01)]
            a.sweep(f"Hook{s}", hook, 0.025, "brass", res=3)
        no_collide(a)


# ------------------------------------------------------------------ menu board
def menu_board(lib, name="CinemaMenuBoard"):
    W, H, T = 4.3, 3.8, 0.3
    note = ("Wall-mounted menu board 4.3 x 4.1 x 0.3 (wall pivot, back centre): brass art-deco frame with stepped "
            "corners and a stepped crest, black board. Menu image / SurfaceGui goes on CinemaMenuBoard_ArtFace "
            "(flat, Face = Front, 3.7 x 3.2). Non-colliding.")
    with lib.asset(name, category=CAT, collision="Box", pivot="wall", notes=note) as a:
        hx, fw = W / 2, 0.24
        a.rbox("Backer", (-hx + 0.1, -0.12, 0.1), (hx - 0.1, 0.0, H - 0.1), "cin_board", bev=0.02)
        for (xa, za, xb, zb) in ((-hx, 0, hx, fw), (-hx, H - fw, hx, H), (-hx, 0, -hx + fw, H), (hx - fw, 0, hx, H)):
            a.rbox(f"Frame{xa}{za}", (xa, -T, za), (xb, 0.0, zb), "brass", bev=0.05, seg=2)
        ib = fw + 0.02
        for (xa, za, xb, zb) in ((-hx + ib, ib, hx - ib, ib + 0.05), (-hx + ib, H - ib - 0.05, hx - ib, H - ib),
                                 (-hx + ib, ib, -hx + ib + 0.05, H - ib), (hx - ib - 0.05, ib, hx - ib, H - ib)):
            a.rbox(f"Bead{xa}{za}", (xa, -0.2, za), (xb, -0.1, zb), "brass", bev=0.015)
        a.rbox("ArtFace", (-hx + ib + 0.08, -0.15, ib + 0.08), (hx - ib - 0.08, -0.1, H - ib - 0.08), "cin_board",
               bev=0.008, keep=True)
        for sx in (-1, 1):   # stepped corner blocks
            for zc in (0, H):
                for i, w in enumerate((0.42, 0.3, 0.18)):
                    cx = sx * (hx - 0.12)
                    cz = zc + (0.12 if zc == 0 else -0.12)
                    a.rbox(f"Corner{sx}{zc}{i}", (cx - w / 2, -T - 0.03 - i * 0.03, cz - w / 2),
                           (cx + w / 2, -T + 0.04 - i * 0.03, cz + w / 2), "brass", bev=0.02)
        # crest: stepped ziggurat above the top rail
        for i, w in enumerate((1.6, 1.1, 0.6)):
            a.rbox(f"Crest{i}", (-w / 2, -0.24 + i * 0.02, H - 0.05 + i * 0.1), (w / 2, 0.0, H + 0.1 + i * 0.1),
                   "brass", bev=0.025)
        for s in (-1, 1):   # little fan rays on the crest
            for k in range(3):
                ang = s * (25 + k * 22)
                a.rbox(f"Ray{s}{k}", (-0.03, -0.2, 0.0), (0.03, -0.02, 0.42), "brass", bev=0.01,
                       rot=(0, R(ang), 0)).location = (s * (0.15 + k * 0.14), -0.11, H + 0.2 - k * 0.04)
        no_collide(a)


if __name__ == "__main__":
    lib = Library("gen_cinema_props")
    counter(lib, "CinemaCounter")
    counter(lib, "CinemaCounterEnd", W=5.0, display=False)
    popcorn_cart(lib)
    soda_fountain(lib)
    cup_stack(lib, "CinemaCupStack", 0.15, 0.21, 0.62, 7, 0.1)
    cup_stack(lib, "CinemaCupStackLarge", 0.19, 0.27, 0.86, 7, 0.12)
    ticket_screen(lib)
    ticket_printer(lib)
    service_bell(lib)
    kiosk(lib)
    stanchion(lib)
    stanchion_belt(lib)
    rope_post(lib)
    velvet_rope(lib)
    menu_board(lib)
    lib.finish()
