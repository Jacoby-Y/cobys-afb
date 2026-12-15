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

Concession stand equipment (ASSET_LIB.md section 13, 2026-12-14; customer side -Y unless noted):
- CinemaBackCounter 12.7 x 3.9 x 3.6: plain walnut back counter run piece (4 = 50.8 long), drawers over cupboard
  doors (static), brass bar pulls, marble top. CinemaBackCounterEnd 4.0 x 3.9 x 3.6: filler / end piece.
- CinemaPopcornKettle 3.3 x 2.5 x 4.0: counter-top popcorn machine, red/brass, glass case (_CleanGlass), hanging
  kettle, separate _Popcorn heap, _TextFace header, warm lamp.
- CinemaPopcornWarmer 6.0 x 3.3 x 3.0: counter-top glass warming cabinet (_CleanGlass incl. staff sliding doors),
  _Popcorn heap with a scoop, heat-lamp strips + light.
- CinemaIceBin 3.3 x 2.5 x 1.5: stainless ice bin with ice, scoop; sliding _Lid (moving, slides along Y).
- CinemaHotDogRoller 3.0 x 2.5 x 2.1: 8 rollers, 9 hot dogs, curved sneeze guard (_CleanGlass).
- CinemaNachoWarmer 3.0 x 1.9 x 1.95: cheese dispenser with pump + chip warmer (_CleanGlass hood, _Chips heap).
- CashRegisterA 1.6 x 1.5 x 1.5: POS terminal, tilted _CleanScreen, cash _Drawer (moving), card reader, printer.
- CinemaCandyCase 12.0 x 2.1 x 3.6: walnut/brass glass candy case (_CleanGlass), candy boxes on two tiers.
- CounterGateA 4.8 x 0.46 x 3.6: swing gate, hinge post at -X; _Leaf + _LeafTrim move together (hinge x -2.1).
- CinemaCondimentStation 12.0 x 3.0 x 3.6 (pumps to 4.5): butter pumps, napkins, straws, salt; waste _Flap (moving).
- CinemaPopcornBucketStack 1.25 dia x 1.5: nested red/white striped popcorn buckets (non-colliding).
"""

import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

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


# ================================================================== concession stand equipment (2026-12-14)
PALETTE.update({
    "cinc_ice": ("DDEFF6", 0.1, 0.0, "Glass", 0.3),           # ice cubes
    "cinc_hotdog": ("A9472E", 0.45, 0.0, "SmoothPlastic", 0),  # roller-grill hot dogs
    "cinc_cheese": ("F0A21C", 0.35, 0.0, "SmoothPlastic", 0),  # nacho cheese
    "cinc_chip": ("E6B95C", 0.8, 0.0, "SmoothPlastic", 0),     # tortilla chips
    "cinc_butter": ("F4D24A", 0.3, 0.0, "SmoothPlastic", 0),   # butter topping labels
    "cinc_blue": ("2D5DA6", 0.45, 0.0, "SmoothPlastic", 0),    # candy boxes
    "cinc_green": ("3E8A4A", 0.45, 0.0, "SmoothPlastic", 0),
    "cinc_purple": ("6A3A8B", 0.45, 0.0, "SmoothPlastic", 0),
    "cinc_orange": ("E07A27", 0.45, 0.0, "SmoothPlastic", 0),
})
REFLECTANCE.update({"cinc_ice": 0.1})


def popcorn_heap(a, role, hx, hy, zd, H, cx=0.0, cy=0.0, swatch="cin_popcorn", bits=8, bit_prof=None, bit_seg=5):
    """Lumpy heap (like CinemaPopcornCart's) centred on (cx, cy), base hx x hy at zd, height H, plus a few loose
    pieces on top, all one kept mesh <role>. bit_prof/bit_seg shape the loose pieces (seg 3 + flat = chips)."""
    fx, fy, fz = hx / 1.42, hy / 0.85, H / 0.86
    base = ((1.42, 0.85, 0.3, 0), (1.4, 0.83, 0.3, 0.18), (1.32, 0.78, 0.3, 0.36), (1.18, 0.68, 0.28, 0.52),
            (0.98, 0.56, 0.26, 0.66), (0.72, 0.42, 0.22, 0.78), (0.4, 0.24, 0.16, 0.86))
    secs = [RR(x * fx, y * fy, r * min(fx, fy), zd + z * fz, cx, cy) for x, y, r, z in base]
    heap = loft(a, role, secs, swatch, k=6, cap0=True, cap1=True, keep=True)
    amp = min(1.0, max(0.5, H / 0.86))
    top = []
    for v in heap.data.vertices:
        p = v.co
        if p.z > zd + 0.02:
            q = Vector((p.x - cx, p.y - cy, p.z))
            n = amp * (0.06 * math.sin(17 * q.x + 5 * q.y) * math.sin(19 * q.y + 7 * q.z)
                       + 0.04 * math.sin(29 * q.x + 23 * q.z + 1.3) * math.cos(31 * q.y))
            d = Vector((q.x, q.y * 1.4, (q.z - zd) * 1.2)).normalized()
            v.co = p + d * n
            if p.z > zd + 0.5 * H:
                top.append(v.co.copy())
    prof = bit_prof or [(0, -0.1), (0.09, -0.06), (0.12, 0.0), (0.08, 0.07), (0, 0.1)]
    obs = [heap]
    step = max(1, len(top) // max(1, bits))
    for i, p in enumerate(top[::step][:bits]):
        obs.append(a.lathe(f"{role}Bit{i}", prof, swatch, seg=bit_seg, loc=tuple(p), rot=(R(37 * i), R(53 * i), 0),
                           keep=True))
    join_parts(a, obs)
    return heap


def arc_plate(a, role, x0, x1, cy, cz, rad, thick, t0, t1, swatch, n=10, keep=False):
    """Curved plate (sneeze guard): an arc in the YZ plane around (cy, cz), radius rad..rad+thick, angles t0..t1
    (degrees, 0 = +Y, 90 = up), running from x0 to x1."""
    bm = bmesh.new()
    rows = []
    for i in range(n + 1):
        t = R(t0 + (t1 - t0) * i / n)
        c, s = math.cos(t), math.sin(t)
        rows.append([bm.verts.new((x, cy + r * c, cz + r * s)) for x, r in
                     ((x0, rad), (x1, rad), (x1, rad + thick), (x0, rad + thick))])
    for i in range(n):
        A, B = rows[i], rows[i + 1]
        for j in range(4):
            bm.faces.new((A[j], A[(j + 1) % 4], B[(j + 1) % 4], B[j]))
    bm.faces.new(rows[0])
    bm.faces.new(list(reversed(rows[-1])))
    return a._finish(role, bm, swatch, keep=keep)


def lathe_strips(a, role, prof, swatch, seg, every=2, offset=0.004):
    """Vertical stripes on a lathed surface: angle steps 0, every, 2*every... (out of seg) of the (r, z) profile,
    pushed out by offset. Open surface, wound to face outwards."""
    bm = bmesh.new()
    for k in range(0, seg, every):
        cols = []
        for t in (k * math.tau / seg, (k + 1) * math.tau / seg):
            cols.append([bm.verts.new(((r + offset) * math.cos(t), (r + offset) * math.sin(t), z)) for r, z in prof])
        A, B = cols
        for j in range(len(prof) - 1):
            bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
    return a._finish(role, bm, swatch, recalc=False)


def place_group(a, obs, loc, rot):
    """Join kept parts (built around the origin) into obs[0], then move/turn the group as one; it then merges by
    swatch like any static part."""
    join_parts(a, obs)
    ob = obs[0]
    # join keeps obs[0]'s origin: shift so the group's origin is the world origin it was modelled around
    off = ob.location.copy()
    ob.data.transform(Matrix.Translation(off))
    ob.location = loc
    ob.rotation_euler = rot
    ob["keep"] = False
    return ob


# ------------------------------------------------------------------ back counter
def back_counter(lib, name, W=12.7):
    D = 3.9
    hx, yf, yb = W / 2, -D / 2, D / 2
    ybf = yf + 0.12                 # cabinet face (the top overhangs it)
    n = max(1, round(W / 2.5))
    note = (f"Plain back counter run piece {W} x {D} x 3.6 for behind the concessions counter (back against a wall at "
            f"+Y, staff side -Y). Walnut carcass, {n} drawers over {n} cupboard doors (not separate, they don't open), "
            "brass bar pulls, cream marble top 0.18 thick, recessed dark toe kick. Machines (popcorn kettle, ice bin, "
            "hot dog roller...) stand on the top at 3.6. ")
    note += ("Run of 4 = 50.8 long; butt the pieces end to end (pivots 12.7 apart)." if W > 6 else
             "Filler / end piece for the back counter run: put it at the end of a CinemaBackCounter run.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Plinth", (-hx + 0.04, ybf + 0.2, 0.0), (hx - 0.04, yb - 0.04, 0.36), "wood_dk", bev=0.03)
        a.rbox("Body", (-hx, ybf, 0.34), (hx, yb, 3.44), "walnut", bev=0.04, seg=2)
        bw = (W - 0.16) / n
        for i in range(n):
            x0 = -hx + 0.08 + i * bw
            xc = x0 + bw / 2
            a.rbox(f"Drawer{i}", (x0 + 0.04, ybf - 0.07, 2.74), (x0 + bw - 0.04, ybf + 0.02, 3.32), "walnut", bev=0.03)
            a.rbox(f"DrawerPull{i}", (xc - 0.32, ybf - 0.14, 2.99), (xc + 0.32, ybf - 0.05, 3.06), "brass", bev=0.02)
            a.rbox(f"Door{i}", (x0 + 0.04, ybf - 0.07, 0.44), (x0 + bw - 0.04, ybf + 0.02, 2.68), "walnut", bev=0.03)
            a.rbox(f"DoorPanel{i}", (x0 + 0.3, ybf - 0.1, 0.72), (x0 + bw - 0.3, ybf - 0.05, 2.4), "walnut", bev=0.03)
            kx = x0 + bw - 0.22 if i % 2 == 0 else x0 + 0.22
            a.rbox(f"DoorPull{i}", (kx - 0.035, ybf - 0.15, 1.85), (kx + 0.035, ybf - 0.05, 2.45), "brass", bev=0.02)
        a.rbox("Top", (-hx, yf, 3.42), (hx, yb, 3.6), "cin_marble", bev=0.05, seg=2)
        a.rbox("Inlay", (-hx + 0.06, yf - 0.012, 3.48), (hx - 0.06, yf + 0.04, 3.53), "brass", bev=0.01)


# ------------------------------------------------------------------ popcorn kettle (counter-top)
def popcorn_kettle(lib, name="CinemaPopcornKettle"):
    note = ("Counter-top popcorn machine 3.3 x 2.5 x 4.0: stands on a counter top (pivot = its feet). Red cabinet with "
            "brass trim and a control panel (3 switches, warm pilot light), glass case = "
            "CinemaPopcornKettle_CleanGlass (front doors, sides and back in one mesh, window wiping). Kettle hangs from "
            "the roof inside the case; popcorn heap = CinemaPopcornKettle_Popcorn (separate, can be shrunk/hidden). "
            "Header CinemaPopcornKettle_TextFace on the front of the roof: put 'POPCORN' on it with a SurfaceGui "
            "(Face = Front). Soft warm PointLight (0.26) on the lamp under the roof.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        bx, by = 1.58, 1.18
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.lathe(f"Foot{sx}{sy}", smooth_profile([(0, 0), (0.1, 0), (0.12, 0.05), (0.09, 0.12), (0, 0.13)], 1),
                        "brass", seg=8, loc=(sx * (bx - 0.2), sy * (by - 0.2), 0))
        a.rbox("Cabinet", (-bx, -by, 0.11), (bx, by, 1.0), "cin_red", bev=0.05, seg=2)
        a.rbox("CabBand", (-bx - 0.03, -by - 0.03, 0.94), (bx + 0.03, by + 0.03, 1.06), "brass", bev=0.02)
        a.rbox("CabKick", (-bx - 0.02, -by - 0.02, 0.11), (bx + 0.02, by + 0.02, 0.18), "brass", bev=0.015)
        ziggurat(a, "Zig", -0.55, -by, 0.32, (1.5, 1.05, 0.6, 0.2), 0.12, "brass", depth=0.04)
        a.rbox("CtrlPlate", (0.55, -by - 0.03, 0.3), (1.38, -by + 0.02, 0.82), "blk_metal", bev=0.02)
        for i, x in enumerate((0.72, 0.92, 1.12)):
            a.rbox(f"SwitchBase{i}", (x - 0.06, -by - 0.06, 0.5), (x + 0.06, -by - 0.01, 0.64), "chrome", bev=0.015)
            a.tube(f"Switch{i}", (x, -by - 0.04, 0.57), (x, -by - 0.16, 0.6 + 0.03 * (i - 1)), 0.018, 0.022, "black",
                   seg=6, cap_round=0.8)
        a.lathe("Pilot", smooth_profile([(0, 0), (0.05, 0), (0.05, 0.03), (0.03, 0.05), (0, 0.055)], 1), "cin_glow",
                seg=8, loc=(1.24, -by + 0.01, 0.4), rot=(R(90), 0, 0))
        # glass case
        cx, cy, z0, z1 = 1.5, 1.1, 1.05, 3.42
        a.rbox("Floor", (-cx, -cy, 1.0), (cx, cy, z0 + 0.02), "steel", bev=0.01)
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.rbox(f"Post{sx}{sy}", (sx * cx - 0.07, sy * cy - 0.07, z0 - 0.01),
                       (sx * cx + 0.07, sy * cy + 0.07, z1 + 0.01), "brass", bev=0.025)
        a.rbox("Mullion", (-0.04, -cy - 0.05, z0), (0.04, -cy + 0.03, z1), "brass", bev=0.012)
        for s in (-1, 1):
            a.tube(f"DoorKnob{s}", (s * 0.16, -cy, 2.2), (s * 0.16, -cy - 0.12, 2.2), 0.035, 0.045, "brass",
                   seg=8, cap_round=0.8)
        panes = [a.rbox("CleanGlass", (-cx + 0.05, -cy - 0.02, z0), (cx - 0.05, -cy + 0.02, z1), "glass", bev=0.008),
                 a.rbox("CleanGlassB", (-cx + 0.05, cy - 0.02, z0), (cx - 0.05, cy + 0.02, z1), "glass", bev=0.008,
                        keep=True)]
        for sx in (-1, 1):
            panes.append(a.rbox(f"CleanGlassS{sx}", (sx * cx - 0.02, -cy + 0.05, z0), (sx * cx + 0.02, cy - 0.05, z1),
                                "glass", bev=0.008, keep=True))
        join_parts(a, panes)
        # roof: red header band (text face), brass trim, stepped cap, finial
        a.rbox("RoofBand", (-bx, -by, z1), (bx, by, 3.78), "cin_red", bev=0.04)
        a.rbox("TextFace", (-1.22, -by - 0.03, z1 + 0.05), (1.22, -by + 0.02, 3.73), "cin_cream", bev=0.01, keep=True)
        a.rbox("RoofTrim", (-bx - 0.04, -by - 0.04, 3.76), (bx + 0.04, by + 0.04, 3.83), "brass", bev=0.02)
        a.rbox("RoofCap", (-bx + 0.06, -by + 0.06, 3.81), (bx - 0.06, by - 0.06, 3.95), "cin_red", bev=0.05, seg=2,
               taper=(0.9, 0.86))
        a.lathe("Finial", smooth_profile([(0, 0), (0.1, 0), (0.08, 0.03), (0.04, 0.05), (0.05, 0.07), (0, 0.09)], 1),
                "brass", seg=10, loc=(0, 0, 3.93))
        # kettle hanging from the roof
        ky = 0.1
        a.rbox("Motor", (-0.24, ky - 0.2, 3.1), (0.24, ky + 0.2, 3.3), "steel_dk", bev=0.05, seg=2)
        a.tube("Rod", (0, ky, 3.28), (0, ky, z1 + 0.02), 0.04, 0.04, "steel_dk", seg=8)
        kz = 2.42
        pot = smooth_profile([(0, kz), (0.4, kz), (0.58, kz + 0.06), (0.63, kz + 0.2), (0.64, kz + 0.42),
                              (0.67, kz + 0.46), (0.6, kz + 0.47), (0, kz + 0.47)], 2)
        a.lathe("Kettle", pot, "steel", seg=14, loc=(0, ky, 0))
        a.lathe("KettleLid", smooth_profile([(0, kz + 0.46), (0.62, kz + 0.46), (0.5, kz + 0.52), (0.25, kz + 0.56),
                                             (0, kz + 0.57)], 1), "steel", seg=14, loc=(0, ky, 0))
        a.tube("Stem", (0, ky, kz + 0.54), (0, ky, 3.12), 0.05, 0.05, "steel_dk", seg=8)
        for s in (-1, 1):
            a.tube(f"Lug{s}", (s * 0.6, ky, kz + 0.3), (s * 0.84, ky, kz + 0.3), 0.04, 0.04, "black", seg=8)
        # tipping handle out to the right post
        a.tube("TipRod", (0.82, ky, kz + 0.3), (cx - 0.05, ky, kz + 0.3), 0.025, 0.025, "steel_dk", seg=6)
        a.tube("TipKnob", (cx - 0.12, ky, kz + 0.28), (cx - 0.12, ky, kz + 0.62), 0.03, 0.04, "black", seg=8,
               cap_round=0.8)
        popcorn_heap(a, "Popcorn", 1.28, 0.9, z0, 0.78)
        a.lathe("LampCup", [(0, 3.32), (0.12, 3.32), (0.14, z1 + 0.01), (0, z1 + 0.01)], "brass", seg=12,
                loc=(0, -0.75, 0))
        a.lathe("Lamp", smooth_profile([(0, 3.22), (0.07, 3.24), (0.09, 3.29), (0.07, 3.33), (0, 3.33)], 2),
                "cin_glow", seg=10, loc=(0, -0.75, 0))
        a.light("Lamp", brightness=0.26, range_=8, color="FFD9A0")


# ------------------------------------------------------------------ popcorn warmer (counter-top glass cabinet)
def popcorn_warmer(lib, name="CinemaPopcornWarmer"):
    note = ("Counter-top popcorn warming cabinet 6.0 x 3.3 x 3.0: stainless base with a red deco front, glass box = "
            "CinemaPopcornWarmer_CleanGlass (customer front, ends and the two staff-side sliding doors in one mesh, "
            "window wiping). Popcorn heap = CinemaPopcornWarmer_Popcorn (separate) with a steel scoop on it. Two warm "
            "heat-lamp strips under the roof (Neon) with a soft PointLight (0.3). Staff side = +Y.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        hx, hy = 3.0, 1.65
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.lathe(f"Foot{sx}{sy}", [(0, 0), (0.12, 0), (0.12, 0.1), (0, 0.1)], "rubber", seg=8,
                        loc=(sx * (hx - 0.3), sy * (hy - 0.3), 0))
        a.rbox("Base", (-hx, -hy, 0.08), (hx, hy, 0.62), "steel", bev=0.05, seg=2)
        a.rbox("BaseFront", (-hx + 0.3, -hy - 0.03, 0.16), (hx - 0.3, -hy + 0.02, 0.54), "cin_red", bev=0.02)
        a.rbox("BaseTrim", (-hx + 0.25, -hy - 0.05, 0.5), (hx - 0.25, -hy + 0.01, 0.56), "brass", bev=0.012)
        a.rbox("BaseTrimB", (-hx + 0.25, -hy - 0.05, 0.14), (hx - 0.25, -hy + 0.01, 0.2), "brass", bev=0.012)
        ziggurat(a, "Zig", 0.0, -hy - 0.02, 0.2, (1.6, 1.1, 0.6), 0.1, "brass", depth=0.03)
        a.rbox("Switch", (2.2, hy - 0.02, 0.28), (2.4, hy + 0.05, 0.42), "black", bev=0.015)
        a.rbox("PilotLed", (2.55, hy - 0.02, 0.32), (2.65, hy + 0.04, 0.38), "cin_glow", bev=0.01)
        a.rbox("Pan", (-hx + 0.12, -hy + 0.12, 0.6), (hx - 0.12, hy - 0.12, 0.66), "steel_dk", bev=0.02)
        # glass box: posts, tracks, panes
        cx, cy, z0, z1 = hx - 0.08, hy - 0.08, 0.62, 2.7
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.rbox(f"Post{sx}{sy}", (sx * cx - 0.07, sy * cy - 0.07, z0 - 0.01),
                       (sx * cx + 0.07, sy * cy + 0.07, z1 + 0.01), "steel", bev=0.025)
        for s in (-1, 1):
            a.rbox(f"Track{s}", (-cx, s * cy - 0.08, z0 - 0.01), (cx, s * cy + 0.08, z0 + 0.07), "steel", bev=0.015)
        a.rbox("MidPost", (-0.05, -cy - 0.06, z0), (0.05, -cy + 0.04, z1), "steel", bev=0.015)
        panes = [a.rbox("CleanGlass", (-cx + 0.05, -cy - 0.02, z0 + 0.05), (cx - 0.05, -cy + 0.02, z1), "glass",
                        bev=0.008)]
        for k, (x0, x1, dy) in enumerate(((-cx + 0.05, 0.12, -0.035), (-0.12, cx - 0.05, 0.035))):
            panes.append(a.rbox(f"CleanGlassD{k}", (x0, cy + dy - 0.02, z0 + 0.05), (x1, cy + dy + 0.02, z1),
                                "glass", bev=0.008, keep=True))
        for sx in (-1, 1):
            panes.append(a.rbox(f"CleanGlassS{sx}", (sx * cx - 0.02, -cy + 0.05, z0), (sx * cx + 0.02, cy - 0.05, z1),
                                "glass", bev=0.008, keep=True))
        join_parts(a, panes)
        for k, (x, y) in enumerate(((-0.5, cy - 0.015), (0.5, cy + 0.055))):   # finger grips on the sliding doors
            a.rbox(f"DoorGrip{k}", (x - 0.05, y - 0.01, 1.4), (x + 0.05, y + 0.05, 1.85), "chrome", bev=0.015)
        # roof with heat-lamp strips underneath
        a.rbox("Roof", (-hx, -hy, z1), (hx, hy, 2.92), "steel", bev=0.05, seg=2)
        a.rbox("RoofTrim", (-hx - 0.02, -hy - 0.02, 2.76), (hx + 0.02, hy + 0.02, 2.84), "brass", bev=0.012)
        a.rbox("RoofCap", (-hx + 0.25, -hy + 0.25, 2.9), (hx - 0.25, hy - 0.25, 3.0), "steel_dk", bev=0.03)
        for s in (-1, 1):
            a.rbox(f"LampHousing{s}", (-hx + 0.4, s * 0.55 - 0.16, z1 - 0.12), (hx - 0.4, s * 0.55 + 0.16, z1 + 0.01),
                   "steel_dk", bev=0.02)
            a.rbox(f"Heat{s}", (-hx + 0.5, s * 0.55 - 0.08, z1 - 0.16), (hx - 0.5, s * 0.55 + 0.08, z1 - 0.1),
                   "cin_glow", bev=0.02)
        a.light("Heat-1", brightness=0.3, range_=8, color="FFC98A")
        popcorn_heap(a, "Popcorn", 2.55, 1.2, 0.65, 1.0)
        # steel scoop lying on the heap, handle towards the staff side
        sc = [a.rbox("ScoopBase", (-0.3, -0.35, -0.02), (0.3, 0.3, 0.02), "chrome", bev=0.01, keep=True)]
        for s in (-1, 1):
            sc.append(a.rbox(f"ScoopSide{s}", (s * 0.3 - 0.02, -0.35, -0.02), (s * 0.3 + 0.02, 0.3, 0.22), "chrome",
                             bev=0.01, keep=True))
        sc.append(a.rbox("ScoopBack", (-0.32, 0.28, -0.02), (0.32, 0.32, 0.26), "chrome", bev=0.01, keep=True))
        sc.append(a.tube("ScoopHandle", (0, 0.3, 0.14), (0, 0.85, 0.24), 0.04, 0.045, "chrome", seg=8, keep=True))
        place_group(a, sc, (1.35, 0.35, 1.36), (R(-14), 0, R(25)))


# ------------------------------------------------------------------ ice bin
def ice_bin(lib, name="CinemaIceBin"):
    note = ("Stainless ice bin 3.3 x 2.5 x 1.5 for the back counter top (or drop it into a counter: the box below the "
            "flanged rim is 1.3 deep). Open well full of ice (cinc_ice, glassy) with a plastic scoop. Sliding lid = "
            "CinemaIceBin_Lid (separate, moving: slides along Y in its rails; as built it covers the back half, slide "
            "it -Y by 1.1 to close). Drain valve on the front.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        hx, hy, zt = 1.58, 1.18, 1.32
        w = 0.08
        a.rbox("Floor", (-hx, -hy, 0.0), (hx, hy, 0.12), "steel", bev=0.03)
        a.rbox("WallF", (-hx, -hy, 0.0), (hx, -hy + w, zt), "steel", bev=0.03)
        a.rbox("WallB", (-hx, hy - w, 0.0), (hx, hy, zt), "steel", bev=0.03)
        a.rbox("WallL", (-hx, -hy, 0.0), (-hx + w, hy, zt), "steel", bev=0.03)
        a.rbox("WallR", (hx - w, -hy, 0.0), (hx, hy, zt), "steel", bev=0.03)
        f = 0.2
        for k, (xa, ya, xb, yb) in enumerate(((-hx - 0.07, -hy - 0.07, hx + 0.07, -hy + f),
                                              (-hx - 0.07, hy - f, hx + 0.07, hy + 0.07),
                                              (-hx - 0.07, -hy - 0.07, -hx + f, hy + 0.07),
                                              (hx - f, -hy - 0.07, hx + 0.07, hy + 0.07))):
            a.rbox(f"Rim{k}", (xa, ya, zt - 0.02), (xb, yb, zt + 0.08), "steel", bev=0.025)
        for s in (-1, 1):   # lid rails on the side rims
            a.rbox(f"Rail{s}", (s * (hx - 0.08) - 0.06, -hy - 0.02, zt + 0.06), (s * (hx - 0.08) + 0.06, hy + 0.02,
                                                                               zt + 0.13), "steel_dk", bev=0.015)
        a.tube("Drain", (0.9, -hy + 0.02, 0.25), (0.9, -hy - 0.18, 0.25), 0.06, 0.06, "chrome", seg=8)
        a.tube("DrainKnob", (0.9, -hy - 0.12, 0.25), (0.9, -hy - 0.12, 0.42), 0.025, 0.03, "black", seg=6,
               cap_round=0.8)
        # ice: a mounded bed plus loose cubes
        a.rbox("IceBed", (-hx + w - 0.01, -hy + w - 0.01, 0.1), (hx - w + 0.01, hy - w + 0.01, 1.02), "cinc_ice",
               bev=0.06, seg=2, cuts=3, bulge=(0, 0, 0.12))
        k = 0
        for i in range(6):
            for j in range(3):
                x = -1.2 + i * 0.48 + 0.1 * ((j * 7 + i * 3) % 3 - 1)
                y = -0.8 + j * 0.42 + 0.08 * ((i * 5 + j) % 3 - 1)
                z = 1.0 + 0.1 * (1 - (x / hx) ** 2) * (1 - (y / hy) ** 2)
                s = 0.11 + 0.02 * ((i + j) % 3)
                a.rbox(f"Cube{k}", (x - s, y - s, z - s * 0.9), (x + s, y + s, z + s * 0.9), "cinc_ice", bev=0.025,
                       rot=(R(17 * k % 40), R(29 * k % 35), R(41 * k % 90)))
                k += 1
        sc = [a.rbox("ScoopCup", (-0.2, -0.22, -0.12), (0.2, 0.22, 0.12), "plastic_g", bev=0.05, seg=2, keep=True),
              a.tube("ScoopHandle", (0, 0.18, 0.0), (0, 0.62, 0.06), 0.04, 0.045, "plastic_g", seg=8, keep=True)]
        place_group(a, sc, (-0.95, -0.55, 1.12), (R(-12), R(10), R(-20)))
        lid = [a.rbox("Lid", (-hx + 0.02, -0.05, zt + 0.12), (hx - 0.02, hy + 0.02, zt + 0.19), "steel", bev=0.02,
                      keep=True),
               a.rbox("LidPull", (-0.6, -0.12, zt + 0.17), (0.6, 0.06, zt + 0.25), "steel", bev=0.025, keep=True)]
        join_parts(a, lid)


# ------------------------------------------------------------------ hot dog roller
def hotdog_roller(lib, name="CinemaHotDogRoller"):
    note = ("Hot dog roller grill 3.0 x 2.5 x 2.1 for the counter top: stainless body, 8 chrome rollers running "
            "left-right with 9 hot dogs in the gaps, drip tray, front controls (2 knobs, 2 pilot lights). Curved "
            "sneeze guard = CinemaHotDogRoller_CleanGlass (window wiping) on chrome end bows; open at the back (staff "
            "side, +Y).")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        hx, hy = 1.5, 1.22
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.lathe(f"Foot{sx}{sy}", [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], "rubber", seg=8,
                        loc=(sx * (hx - 0.2), sy * (hy - 0.2), 0))
        a.rbox("Body", (-hx, -hy, 0.08), (hx, hy, 0.55), "steel", bev=0.05, seg=2)
        a.rbox("Ctrl", (-1.3, -hy - 0.03, 0.14), (1.3, -hy + 0.02, 0.48), "blk_metal", bev=0.02)
        for s in (-1, 1):
            a.lathe(f"Knob{s}", smooth_profile([(0, 0), (0.09, 0), (0.09, 0.05), (0.07, 0.09), (0, 0.1)], 1), "chrome",
                    seg=10, loc=(s * 0.75, -hy - 0.01, 0.31), rot=(R(90), 0, 0))
            a.lathe(f"Pilot{s}", smooth_profile([(0, 0), (0.04, 0), (0.04, 0.02), (0.02, 0.04), (0, 0.045)], 1),
                    "cin_glow", seg=8, loc=(s * 0.3, -hy - 0.01, 0.31), rot=(R(90), 0, 0))
        a.rbox("Tray", (-1.3, -hy + 0.12, 0.5), (1.3, hy - 0.12, 0.6), "steel_dk", bev=0.02)
        for s in (-1, 1):
            a.rbox(f"Cheek{s}", (s * 1.37 - 0.08, -hy + 0.1, 0.5), (s * 1.37 + 0.08, hy - 0.1, 0.9), "steel",
                   bev=0.03)
        n, rr, rz = 8, 0.085, 0.75
        pitch = 0.27
        ys = [-pitch * (n - 1) / 2 + i * pitch for i in range(n)]
        for i, y in enumerate(ys):
            a.tube(f"Roller{i}", (-1.34, y, rz), (1.34, y, rz), rr, rr, "chrome", seg=10)
        dr = 0.068
        dz = rz + math.sqrt((rr + dr) ** 2 - (pitch / 2) ** 2) - 0.012
        dogs = ((0, (-0.6, 0.55)), (1, (-0.1,)), (2, (-0.65, 0.5)), (3, (0.1,)), (4, (-0.5, 0.6)), (5, (-0.2,)))
        for gi, xs in dogs:
            y = (ys[gi] + ys[gi + 1]) / 2
            for x in xs:
                a.tube(f"Dog{gi}{x}", (x - 0.45, y, dz), (x + 0.45, y, dz), dr, dr, "cinc_hotdog", seg=6, cap_round=0.9)
        # sneeze guard: curved glass on chrome bows
        cy, cz, rad = 0.0, 0.9, 1.15
        arc_plate(a, "CleanGlass", -1.44, 1.44, cy, cz, rad, 0.03, 180, 75, "glass", n=10)
        for s in (-1, 1):
            x = s * 1.46
            pts = [(x, cy + (rad + 0.015) * math.cos(R(t)), cz + (rad + 0.015) * math.sin(R(t)))
                   for t in (180, 150, 120, 95, 75)]
            a.sweep(f"Bow{s}", pts, 0.035, "chrome", res=4)
            a.tube(f"FrontPost{s}", (x, -rad - 0.015, 0.5), (x, -rad - 0.015, cz + 0.02), 0.035, 0.035, "chrome", seg=8)
            ex, ez = cy + (rad + 0.015) * math.cos(R(75)), cz + (rad + 0.015) * math.sin(R(75))
            a.tube(f"RearPost{s}", (x, ex, 0.5), (x, ex, ez + 0.02), 0.035, 0.035, "chrome", seg=8)


# ------------------------------------------------------------------ nacho cheese warmer
CHIP = [(0, -0.008), (0.13, -0.004), (0.13, 0.004), (0, 0.008)]


def nacho_warmer(lib, name="CinemaNachoWarmer"):
    note = ("Nacho station 3.0 x 1.9 x 1.95 for the counter top: left, a stainless cheese dispenser with a hand pump "
            "on top (black push head, spout over a drip tray); right, a heated chip warmer with a glass hood = "
            "CinemaNachoWarmer_CleanGlass (window wiping) over a heap of chips = CinemaNachoWarmer_Chips (separate). "
            "A paper nacho tray with chips and cheese sits on the drip tray. Small warm light (0.24).")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        x0, x1, y0, y1 = -1.5, -0.2, -0.55, 0.9
        a.rbox("CheeseBody", (x0, y0, 0.0), (x1, y1, 1.45), "steel", bev=0.06, seg=2)
        a.rbox("CheeseDoor", (x0 + 0.12, y0 - 0.03, 0.55), (x1 - 0.12, y0 + 0.02, 1.32), "steel", bev=0.03)
        a.rbox("CheeseLabel", (x0 + 0.25, y0 - 0.05, 0.95), (x1 - 0.25, y0 - 0.01, 1.2), "cinc_cheese", bev=0.015)
        a.rbox("DoorPull", (x0 + 0.45, y0 - 0.1, 0.62), (x1 - 0.45, y0 - 0.02, 0.68), "chrome", bev=0.015)
        xc = (x0 + x1) / 2
        a.lathe("PumpBase", smooth_profile([(0, 1.43), (0.2, 1.43), (0.2, 1.5), (0.14, 1.55), (0, 1.55)], 1),
                "chrome", seg=12, loc=(xc, -0.1, 0))
        a.tube("PumpShaft", (xc, -0.1, 1.5), (xc, -0.1, 1.82), 0.045, 0.045, "chrome", seg=8)
        a.rbox("PumpHead", (xc - 0.17, -0.3, 1.78), (xc + 0.17, 0.08, 1.95), "black", bev=0.05, seg=2)
        a.sweep("Spout", [(xc, -0.25, 1.86), (xc, -0.6, 1.86), (xc, -0.82, 1.78), (xc, -0.86, 1.62)], 0.035,
                "chrome", res=4)
        a.rbox("DripTray", (x0 + 0.1, -0.98, 0.0), (x1 - 0.1, y0 + 0.02, 0.1), "steel_dk", bev=0.02)
        a.rbox("Boat", (xc - 0.32, -0.95, 0.09), (xc + 0.32, -0.6, 0.22), "cin_paper", bev=0.03, taper=(1.12, 1.15))
        a.rbox("BoatCheese", (xc - 0.18, -0.86, 0.19), (xc + 0.12, -0.68, 0.26), "cinc_cheese", bev=0.03, seg=2)
        for i in range(5):
            a.lathe(f"BoatChip{i}", CHIP, "cinc_chip", seg=3, loc=(xc - 0.2 + i * 0.1, -0.78 + 0.04 * (i % 2), 0.24),
                    rot=(R(30 + 20 * i), R(15 * i), R(40 * i)))
        # chip warmer
        cx0, cx1, cy0, cy1 = -0.24, 1.5, -0.85, 0.9
        a.rbox("WarmBase", (cx0, cy0, 0.0), (cx1, cy1, 0.4), "steel", bev=0.05, seg=2)
        a.rbox("WarmPan", (cx0 + 0.1, cy0 + 0.1, 0.38), (cx1 - 0.1, cy1 - 0.1, 0.44), "steel_dk", bev=0.02)
        a.rbox("WarmSwitch", (1.1, cy0 - 0.03, 0.14), (1.3, cy0 + 0.02, 0.28), "black", bev=0.015)
        z0, z1 = 0.4, 1.25
        hx0, hx1, hy0, hy1 = cx0 + 0.06, cx1 - 0.06, cy0 + 0.06, cy1 - 0.06
        for k, (xx, yy) in enumerate(((hx0, hy0), (hx0, hy1), (hx1, hy0), (hx1, hy1))):
            a.rbox(f"HoodPost{k}", (xx - 0.05, yy - 0.05, z0 - 0.01), (xx + 0.05, yy + 0.05, z1 + 0.01), "steel",
                   bev=0.015)
        g = [a.rbox("CleanGlass", (hx0 + 0.03, hy0 - 0.015, z0), (hx1 - 0.03, hy0 + 0.015, z1), "glass", bev=0.006)]
        g.append(a.rbox("CleanGlassB", (hx0 + 0.03, hy1 - 0.015, z0 + 0.2), (hx1 - 0.03, hy1 + 0.015, z1), "glass",
                        bev=0.006, keep=True))
        for k, xx in enumerate((hx0, hx1)):
            g.append(a.rbox(f"CleanGlassS{k}", (xx - 0.015, hy0 + 0.03, z0), (xx + 0.015, hy1 - 0.03, z1), "glass",
                            bev=0.006, keep=True))
        join_parts(a, g)
        a.rbox("HoodTop", (cx0, cy0, z1), (cx1, cy1, 1.38), "steel", bev=0.04, seg=2)
        for k, x in enumerate((0.15, 1.1)):
            a.rbox(f"HoodLug{k}", (x - 0.04, cy0 - 0.1, 1.27), (x + 0.04, cy0 + 0.02, 1.33), "chrome", bev=0.012)
        a.tube("HoodHandle", (0.08, cy0 - 0.09, 1.3), (1.17, cy0 - 0.09, 1.3), 0.03, 0.03, "chrome", seg=8)
        a.rbox("HoodLamp", (cx0 + 0.3, -0.12, z1 - 0.05), (cx1 - 0.3, 0.12, z1 + 0.01), "cin_glow", bev=0.015)
        a.light("HoodLamp", brightness=0.24, range_=6, color="FFC98A")
        popcorn_heap(a, "Chips", 0.66, 0.66, 0.44, 0.55, cx=(cx0 + cx1) / 2, cy=0.02, swatch="cinc_chip", bits=10,
                     bit_prof=CHIP, bit_seg=3)


# ------------------------------------------------------------------ cash register
def cash_register(lib, name="CashRegisterA"):
    note = ("POS terminal 1.6 x 1.5 x 1.5 for a counter top: black cash drawer (CashRegisterA_Drawer = drawer front, "
            "separate, slides -Y ~0.9 to open), touchscreen tilted back 20 deg on a stand (CashRegisterA_CleanScreen, "
            "faces the cashier at -Y; put a UI SurfaceGui on it), card reader with keypad on the left, receipt printer "
            "on the right. The cashier stands at -Y.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("DrawerBox", (-0.78, -0.62, 0.0), (0.78, 0.78, 0.4), "black", bev=0.04, seg=2)
        a.rbox("Drawer", (-0.74, -0.68, 0.04), (0.74, -0.6, 0.37), "panel_dk", bev=0.025, keep=True)
        a.rbox("Lock", (0.5, -0.71, 0.24), (0.6, -0.66, 0.32), "chrome", bev=0.015)
        a.rbox("Pull", (-0.35, -0.72, 0.08), (0.35, -0.66, 0.13), "blk_metal", bev=0.015)
        a.rbox("StandFoot", (-0.32, 0.05, 0.38), (0.32, 0.6, 0.46), "blk_metal", bev=0.03, seg=2)
        a.tube("Neck", (0, 0.4, 0.42), (0, 0.32, 0.95), 0.07, 0.06, "blk_metal", seg=10)
        ang = -20
        base = (0, 0.18, 0.78)
        tilted(a, "Hinge", base, (-0.14, 0.04, 0.12), (0.14, 0.2, 0.3), ang, "blk_metal", bev=0.03)
        tilted(a, "Bezel", base, (-0.6, -0.04, 0.0), (0.6, 0.06, 0.78), ang, "black", bev=0.03, seg=2)
        tilted(a, "CleanScreen", base, (-0.54, -0.06, 0.06), (0.54, -0.03, 0.72), ang, "screen", bev=0.008)
        tilted(a, "Back", base, (-0.4, 0.04, 0.14), (0.4, 0.1, 0.6), ang, "panel_dk", bev=0.03)
        cb = (-0.52, -0.4, 0.39)
        tilted(a, "Reader", cb, (-0.17, -0.12, 0.0), (0.17, 0.2, 0.12), 12, "black", bev=0.03, seg=2)
        tilted(a, "ReaderLcd", cb, (-0.12, 0.08, 0.11), (0.12, 0.17, 0.135), 12, "display", bev=0.008)
        k = 0
        for r in range(3):
            for c in range(3):
                x, y = -0.08 + c * 0.08, -0.07 + r * 0.045
                tilted(a, f"Key{k}", cb, (x - 0.03, y - 0.017, 0.11), (x + 0.03, y + 0.017, 0.14), 12, "steel",
                       bev=0.006)
                k += 1
        tilted(a, "ChipSlot", cb, (-0.11, -0.13, 0.02), (0.11, -0.11, 0.05), 12, "steel_dk", bev=0.005)
        a.rbox("Printer", (0.36, -0.4, 0.38), (0.74, 0.05, 0.7), "panel_dk", bev=0.04, seg=2)
        a.rbox("PrinterLid", (0.38, -0.3, 0.68), (0.72, 0.03, 0.74), "black", bev=0.02)
        a.rbox("Receipt", (0.45, -0.37, 0.69), (0.65, -0.34, 0.95), "cin_paper", bev=0.004, rot=(R(-15), 0, 0))
        a.rbox("PrinterLed", (0.63, -0.43, 0.45), (0.68, -0.39, 0.5), "cin_led", bev=0.008)


# ------------------------------------------------------------------ candy case
def candy_case(lib, name="CinemaCandyCase"):
    note = ("Free-standing glass candy display case 12.0 x 2.1 x 3.6 (art deco, matches CinemaCounter): walnut base "
            "with brass ziggurats, brass-framed glass box = CinemaCandyCase_CleanGlass (front, top, ends and the "
            "staff-side sliding doors, one mesh, window wiping). Candy boxes on the red felt floor (front row) and on "
            "a walnut riser step (back row). Customer side -Y, staff side +Y.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        hx, hy = 6.0, 1.05
        a.rbox("Plinth", (-hx + 0.1, -hy + 0.12, 0.0), (hx - 0.1, hy - 0.12, 0.3), "wood_dk", bev=0.03)
        a.rbox("KickBand", (-hx + 0.05, -hy + 0.06, 0.24), (hx - 0.05, hy - 0.06, 0.34), "brass", bev=0.02)
        a.rbox("Base", (-hx, -hy, 0.32), (hx, hy, 1.22), "walnut", bev=0.05, seg=2)
        bays = 4
        bw = (2 * hx - 0.3) / bays
        for i in range(bays):
            xa = -hx + 0.15 + i * bw
            for s, y in ((-1, -hy), (1, hy)):
                a.rbox(f"Panel{i}{s}", (xa + 0.12, y - 0.04, 0.45), (xa + bw - 0.12, y + 0.04, 1.08), "walnut",
                       bev=0.03)
            ziggurat(a, f"Zig{i}", xa + bw / 2, -hy - 0.03, 0.52, (1.2, 0.8, 0.4), 0.1, "brass", depth=0.03)
        a.rbox("BaseBand", (-hx - 0.02, -hy - 0.02, 1.14), (hx + 0.02, hy + 0.02, 1.24), "brass", bev=0.02)
        a.rbox("Felt", (-hx + 0.08, -hy + 0.08, 1.22), (hx - 0.08, hy - 0.08, 1.26), "cin_red", bev=0.01)
        a.rbox("Riser", (-hx + 0.1, 0.0, 1.24), (hx - 0.1, hy - 0.12, 2.1), "walnut", bev=0.04)
        a.rbox("RiserTop", (-hx + 0.1, -0.02, 2.08), (hx - 0.1, hy - 0.12, 2.13), "cin_red", bev=0.01)
        a.rbox("RiserTrim", (-hx + 0.12, -0.04, 1.98), (hx - 0.12, 0.02, 2.04), "brass", bev=0.012)
        z0, z1 = 1.24, 3.52
        cx, cy = hx - 0.06, hy - 0.06
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.rbox(f"Post{sx}{sy}", (sx * cx - 0.06, sy * cy - 0.06, z0 - 0.02), (sx * cx + 0.06, sy * cy + 0.06,
                                                                                    3.6), "brass", bev=0.02)
        for x in (-2.0, 2.0):
            a.rbox(f"Mullion{x}", (x - 0.04, -cy - 0.05, z0), (x + 0.04, -cy + 0.03, z1), "brass", bev=0.012)
        for sy in (-1, 1):
            a.rbox(f"TopRail{sy}", (-cx, sy * cy - 0.06, z1 - 0.02), (cx, sy * cy + 0.06, 3.6), "brass", bev=0.02)
        for sx in (-1, 1):
            a.rbox(f"EndRail{sx}", (sx * cx - 0.06, -cy, z1 - 0.02), (sx * cx + 0.06, cy, 3.6), "brass", bev=0.02)
        a.rbox("TopBar", (-0.04, -cy, 3.5), (0.04, cy, 3.58), "brass", bev=0.012)
        g = [a.rbox("CleanGlass", (-cx + 0.05, -cy - 0.02, z0), (cx - 0.05, -cy + 0.02, z1), "glass", bev=0.008)]
        g.append(a.rbox("CleanGlassTop", (-cx + 0.05, -cy + 0.05, z1 - 0.02), (cx - 0.05, cy - 0.05, z1 + 0.02),
                        "glass", bev=0.008, keep=True))
        for sx in (-1, 1):
            g.append(a.rbox(f"CleanGlassS{sx}", (sx * cx - 0.02, -cy + 0.05, z0), (sx * cx + 0.02, cy - 0.05, z1),
                            "glass", bev=0.008, keep=True))
        for k, (xa, xb, dy) in enumerate(((-cx + 0.05, 0.1, -0.035), (-0.1, cx - 0.05, 0.035))):
            g.append(a.rbox(f"CleanGlassD{k}", (xa, cy + dy - 0.02, 2.11), (xb, cy + dy + 0.02, z1), "glass",
                            bev=0.008, keep=True))
        join_parts(a, g)
        for k, (x, y) in enumerate(((-0.6, cy - 0.015), (0.6, cy + 0.055))):
            a.rbox(f"DoorPull{k}", (x - 0.04, y - 0.01, 2.6), (x + 0.04, y + 0.05, 3.0), "brass", bev=0.012)
        sw = ("cin_red", "cinc_blue", "cin_popcorn", "cinc_green", "cinc_purple", "cinc_orange", "black", "cin_cream")
        n = 12
        pitch = (2 * hx - 0.6) / n
        for row, (ya, yb, zb) in enumerate(((-0.78, -0.4, 1.26), (0.2, 0.62, 2.13))):
            for i in range(n):
                x = -hx + 0.3 + pitch * (i + 0.5)
                w = 0.62 if (i + row) % 3 else 0.7
                h = (0.58, 0.72, 0.5, 0.66)[(i + 2 * row) % 4]
                a.rbox(f"Candy{row}{i}", (x - w / 2, ya, zb - 0.01), (x + w / 2, yb, zb + h), sw[(i * 3 + row * 5) % 8],
                       bev=0.025)


# ------------------------------------------------------------------ counter gate
def counter_gate(lib, name="CounterGateA"):
    note = ("Swing gate that closes a 4.8 gap in the counter, 4.8 x 0.46 x 3.6. Walnut hinge post at -X (stands "
            "against the counter end) with brass barrel hinges; the leaf is CounterGateA_Leaf (walnut) + "
            "CounterGateA_LeafTrim (brass kick plate, rails, push plates, hinge straps): both move together. Hinge "
            "axis: vertical line x = -2.1, y = 0 (pivot space); swings +-90 deg (double-acting cafe gate). Leaf free "
            "end at x = +2.36, leaving a 0.04 gap to the counter it meets.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        px0, px1 = -2.4, -2.12
        a.rbox("Post", (px0, -0.2, 0.0), (px1, 0.2, 3.5), "walnut", bev=0.04, seg=2)
        a.rbox("PostCap", (px0 - 0.03, -0.23, 3.48), (px1 + 0.03, 0.23, 3.6), "brass", bev=0.03)
        a.rbox("PostFoot", (px0 - 0.03, -0.23, 0.0), (px1 + 0.03, 0.23, 0.2), "brass", bev=0.02)
        for k, z in enumerate((0.75, 2.85)):
            a.tube(f"Hinge{k}", (-2.1, 0.0, z - 0.25), (-2.1, 0.0, z + 0.25), 0.06, 0.06, "brass", seg=10,
                   cap_round=0.5)
            a.rbox(f"HingeLeafP{k}", (px1 - 0.02, -0.03, z - 0.22), (-2.08, 0.03, z + 0.22), "brass", bev=0.01)
        lx0, lx1 = -2.06, 2.36
        leaf = [a.rbox("Leaf", (lx0, -0.065, 0.3), (lx1, 0.065, 3.38), "walnut", bev=0.03, keep=True)]
        for s in (-1, 1):
            for k, (za, zb) in enumerate(((1.45, 2.8),)):
                leaf.append(a.rbox(f"LeafPanel{s}{k}", (lx0 + 0.45, s * 0.065 - 0.03, za), (lx1 - 0.75, s * 0.065 + 0.03, zb),
                                   "walnut", bev=0.03, keep=True))
        join_parts(a, leaf)
        t = [a.rbox("LeafTrim", (lx0 + 0.02, -0.085, 0.3), (lx1 - 0.02, 0.085, 0.62), "brass", bev=0.02, keep=True)]
        t.append(a.rbox("LeafTopRail", (lx0 + 0.02, -0.085, 3.28), (lx1 - 0.02, 0.085, 3.4), "brass", bev=0.02,
                        keep=True))
        for s in (-1, 1):
            t.append(a.rbox(f"LeafLineB{s}", (lx0 + 0.25, s * 0.065 - 0.015, 0.9), (lx1 - 0.25, s * 0.065 + 0.015,
                                                                                    0.95), "brass", bev=0.008,
                            keep=True))
            t.append(a.rbox(f"LeafLineT{s}", (lx0 + 0.25, s * 0.065 - 0.015, 2.95), (lx1 - 0.25, s * 0.065 + 0.015,
                                                                                     3.0), "brass", bev=0.008,
                            keep=True))
            for i, w in enumerate((1.4, 0.95, 0.5)):
                t.append(a.rbox(f"LeafZig{s}{i}", (0.15 - w / 2, s * 0.065 - 0.02, 1.0 + i * 0.12),
                                (0.15 + w / 2, s * 0.065 + 0.02, 1.12 + i * 0.12), "brass", bev=0.01, keep=True))
            t.append(a.rbox(f"LeafPush{s}", (1.75, s * 0.065 - 0.02, 1.9), (2.2, s * 0.065 + 0.02, 2.6), "brass",
                            bev=0.012, keep=True))
        for k, z in enumerate((0.75, 2.85)):
            t.append(a.rbox(f"HingeLeafL{k}", (-2.09, -0.075, z - 0.22), (-1.85, 0.075, z + 0.22), "brass", bev=0.01,
                            keep=True))
        join_parts(a, t)


# ------------------------------------------------------------------ condiment station
def condiment_station(lib, name="CinemaCondimentStation"):
    note = ("Lobby condiment counter 12.0 x 3.0 x 3.6 (top at 3.05, walnut back upstand to 3.6): walnut cabinet with "
            "brass trim, cream marble top. On top: 2 butter topping pumps (black push heads, spouts over drip cups), "
            "2 chrome napkin dispensers, a straw holder, 4 popcorn salt shakers. Centre front: brass-framed waste "
            "opening with a swing flap (CinemaCondimentStation_Flap, separate, hinged along its top edge at z 2.59, "
            "swings inward +Y) and a bin door below. The butter pumps reach 4.5 above the floor. Customer side -Y; back against a wall or a pillar at +Y.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        hx, yf, yb = 6.0, -1.5, 1.5
        ybf = yf + 0.12
        zt = 3.05
        a.rbox("Plinth", (-hx + 0.05, ybf + 0.2, 0.0), (hx - 0.05, yb - 0.05, 0.34), "wood_dk", bev=0.03)
        a.rbox("KickBand", (-hx + 0.04, ybf + 0.14, 0.26), (hx - 0.04, ybf + 0.24, 0.36), "brass", bev=0.015)
        a.rbox("Body", (-hx, ybf, 0.32), (hx, yb, zt - 0.16), "walnut", bev=0.04, seg=2)
        for k, (xa, xb) in enumerate(((-5.85, -3.45), (-3.35, -1.1), (1.1, 3.35), (3.45, 5.85))):
            a.rbox(f"Door{k}", (xa, ybf - 0.07, 0.45), (xb, ybf + 0.02, 2.72), "walnut", bev=0.03)
            a.rbox(f"DoorPanel{k}", (xa + 0.25, ybf - 0.1, 0.7), (xb - 0.25, ybf - 0.05, 2.47), "walnut", bev=0.03)
            kx = xb - 0.2 if k % 2 == 0 else xa + 0.2
            a.rbox(f"DoorPull{k}", (kx - 0.035, ybf - 0.15, 1.6), (kx + 0.035, ybf - 0.05, 2.2), "brass", bev=0.02)
        ox, oz0, oz1 = 0.75, 1.95, 2.62
        a.rbox("BinDoor", (-0.95, ybf - 0.07, 0.45), (0.95, ybf + 0.02, 1.72), "walnut", bev=0.03)
        a.rbox("BinPull", (-0.3, ybf - 0.15, 1.5), (0.3, ybf - 0.05, 1.57), "brass", bev=0.02)
        a.rbox("OpenShadow", (-ox, ybf - 0.035, oz0), (ox, ybf + 0.01, oz1), "black", bev=0.01)
        for k, (xa, za, xb, zb) in enumerate(((-ox - 0.1, oz0 - 0.1, ox + 0.1, oz0), (-ox - 0.1, oz1, ox + 0.1, oz1 + 0.1),
                                              (-ox - 0.1, oz0 - 0.1, -ox, oz1 + 0.1), (ox, oz0 - 0.1, ox + 0.1, oz1 + 0.1))):
            a.rbox(f"OpenFrame{k}", (xa, ybf - 0.08, za), (xb, ybf + 0.03, zb), "brass", bev=0.02)
        a.rbox("Flap", (-ox + 0.05, ybf - 0.075, oz0 + 0.05), (ox - 0.05, ybf - 0.03, oz1 - 0.03), "walnut", bev=0.015,
               keep=True)
        a.rbox("TopBand", (-hx + 0.02, ybf - 0.04, zt - 0.3), (hx - 0.02, ybf + 0.1, zt - 0.17), "brass", bev=0.02)
        a.rbox("Top", (-hx, yf, zt - 0.2), (hx, yb, zt), "cin_marble", bev=0.05, seg=2)
        a.rbox("Inlay", (-hx + 0.06, yf - 0.012, zt - 0.13), (hx - 0.06, yf + 0.04, zt - 0.08), "brass", bev=0.01)
        a.rbox("Upstand", (-hx, yb - 0.3, zt - 0.02), (hx, yb, 3.52), "walnut", bev=0.04)
        a.rbox("UpstandCap", (-hx - 0.02, yb - 0.33, 3.5), (hx + 0.02, yb + 0.02, 3.6), "brass", bev=0.025)
        for s in (-1, 1):
            x = s * 4.2
            a.rbox(f"ButterBody{s}", (x - 0.42, -0.4, zt - 0.02), (x + 0.42, 0.6, zt + 1.0), "steel", bev=0.05, seg=2)
            a.rbox(f"ButterLabel{s}", (x - 0.3, -0.43, zt + 0.55), (x + 0.3, -0.38, zt + 0.85), "cinc_butter",
                   bev=0.015)
            a.tube(f"ButterShaft{s}", (x, 0.1, zt + 0.98), (x, 0.1, zt + 1.3), 0.05, 0.05, "chrome", seg=8)
            a.rbox(f"ButterHead{s}", (x - 0.2, -0.12, zt + 1.26), (x + 0.2, 0.3, zt + 1.44), "black", bev=0.05, seg=2)
            a.sweep(f"ButterSpout{s}", [(x, -0.08, zt + 1.35), (x, -0.45, zt + 1.35), (x, -0.68, zt + 1.27),
                                        (x, -0.72, zt + 1.08)], 0.035, "chrome", res=4)
            a.lathe(f"ButterCup{s}", [(0, 0), (0.24, 0), (0.26, 0.12), (0.22, 0.12), (0.2, 0.03), (0, 0.03)], "steel_dk",
                    seg=12, loc=(x, -0.72, zt - 0.01))
        for s in (-1, 1):
            x = s * 2.6
            a.rbox(f"Napkin{s}", (x - 0.3, -0.45, zt - 0.02), (x + 0.3, 0.15, zt + 0.82), "chrome", bev=0.05, seg=2)
            a.rbox(f"NapkinSlot{s}", (x - 0.2, -0.47, zt + 0.12), (x + 0.2, -0.43, zt + 0.7), "black", bev=0.01)
            a.rbox(f"NapkinPaper{s}", (x - 0.17, -0.5, zt + 0.15), (x + 0.17, -0.44, zt + 0.67), "cin_paper",
                   bev=0.01)
        sx = -1.2
        a.lathe("StrawCup", [(0, 0), (0.22, 0), (0.24, 0.02), (0.22, 0.7), (0.2, 0.7), (0.19, 0.06), (0, 0.06)],
                "chrome", seg=10, loc=(sx, -0.1, zt - 0.01))
        for i in range(9):
            t = i * math.tau / 9
            r = 0.12 if i % 2 else 0.06
            bx, by = sx + r * math.cos(t), -0.1 + r * math.sin(t)
            a.tube(f"Straw{i}", (bx, by, zt + 0.04), (bx + 0.07 * math.cos(t), by + 0.07 * math.sin(t), zt + 1.1),
                   0.018, 0.018, "cin_red" if i % 3 == 0 else "cin_paper", seg=5)
        for i, x in enumerate((0.75, 1.05, 1.35, 1.65)):
            y = -0.3 + 0.12 * (i % 2)
            a.lathe(f"Shaker{i}", smooth_profile([(0, 0), (0.1, 0), (0.11, 0.05), (0.1, 0.32), (0.09, 0.36),
                                                  (0, 0.36)], 1), "glass", seg=8, loc=(x, y, zt - 0.01))
            a.lathe(f"Salt{i}", [(0, -0.005), (0.09, -0.005), (0.09, 0.2), (0, 0.2)], "cin_paper", seg=8,
                    loc=(x, y, zt - 0.01))
            a.lathe(f"ShakerCap{i}", smooth_profile([(0, 0.33), (0.095, 0.33), (0.1, 0.4), (0.07, 0.46), (0, 0.47)], 1),
                    "chrome", seg=8, loc=(x, y, zt - 0.01))


# ------------------------------------------------------------------ popcorn bucket stack
def bucket_stack(lib, name="CinemaPopcornBucketStack"):
    rb, rt, H, n, step, seg = 0.4, 0.6, 1.05, 4, 0.16, 14
    note = (f"{n} nested paper popcorn buckets (mouth {2 * rt:.1f} dia, {H} tall each), red and white stripes. "
            "Non-colliding decor for the counter top / back shelves.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        def r_at(z, base):
            return rb + (rt - rb) * (z - base) / H
        prof = [(0, 0), (rb - 0.02, 0), (rb, 0.03)]
        for i in range(n):
            base = i * step
            rim = base + H
            prof.append((r_at(rim - 0.05, base), rim - 0.05))
            prof.append((rt + 0.02, rim))
            if i < n - 1:
                prof.append((r_at(rim + 0.004, base + step), rim + 0.004))
        top = (n - 1) * step + H
        outer = list(prof[2:])
        prof += [(rt - 0.02, top + 0.005), (r_at(top - 0.2, (n - 1) * step) - 0.02, top - 0.2), (0, top - 0.2)]
        a.lathe("Buckets", prof, "cin_paper", seg=seg)
        lathe_strips(a, "Stripes", outer, "cin_red", seg, every=2, offset=0.004)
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
    back_counter(lib, "CinemaBackCounter")
    back_counter(lib, "CinemaBackCounterEnd", W=4.0)
    popcorn_kettle(lib)
    popcorn_warmer(lib)
    ice_bin(lib)
    hotdog_roller(lib)
    nacho_warmer(lib)
    cash_register(lib)
    candy_case(lib)
    counter_gate(lib)
    condiment_station(lib)
    bucket_stack(lib)
    lib.finish()
