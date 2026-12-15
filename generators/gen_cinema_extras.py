"""Big Boy Movies extras (ASSET_LIB.md section 13): lobby games, a movie standee and back-of-house stock.
Lobby pieces follow the art-deco lobby (deep red, brass, cream) with bolder arcade colours; stock is plain commercial.

Front = -Y, 1 unit = 1 stud, pivot bottom centre. Studio category: CinemaProps.

- ArcadeCabinetA 2.84 x 2.9 x 8.04: upright arcade cabinet. Purple side panels with flat colour art (teal + yellow
  bands, a yellow lightning bolt), black body, screen tilted back ~9 deg (ArcadeCabinetA_CleanScreen) in a recessed
  hood, control panel with joystick + 6 buttons, lit marquee (Neon, PointLight 0.25), brass kick band.
  Moving: ArcadeCabinetA_CoinDoor (hinge on its -X edge).
- ClawMachineA 4.2 x 4.57 x 9.0 (control ledge sticks out at the front): claw crane. Red base with brass deco trim,
  4 glass panes = ClawMachineA_CleanGlass (one mesh), plush prize pile (soft lumps under 6 lofted bears, a heart and a
  star), frosted prize chute in the front-left corner, lit header (Neon, PointLight 0.3). Moving: ClawMachineA_Gantry
  (slides along Y on the rails), ClawMachineA_Claw (rides the gantry in X, cable + claw drop in Z),
  ClawMachineA_PrizeDoor (flap, hinge on its top edge).
- MovieStandeeA 5.82 x 3.09 x 7.9: cardboard standee: red sunburst back panel with an arched top, navy hero silhouette
  and a yellow star on raised layers (cardboard edges visible), black title block whose cream centre is
  MovieStandeeA_ArtFace (flat, Face = Front, for a poster/title image), printed base box, folded easel strut behind.
- CinemaSyrupBoxes 5.2 x 4.8 x 2.41: bag-in-box soda syrup cartons (1.2 x 0.9 x 1.0, red + white printed bands, spout
  caps on the front row) on a dark plastic pallet; 16 on the bottom layer (4 fully hidden ones left out), 9 on top.
- PopcornKernelSacks 4.62 x 5.25 x 2.27: six 50 lb woven poly kernel sacks (shaped, flattened stitched ends with seam
  tape, creases near the ends, printed label on the top two) in three interlocked layers on a wooden pallet.
- CinemaFilmReels 1.58 x 1.57 x 0.78: three round metal film cans (slightly offset) with a film reel on top
  (spoked flange, film pack). Projection booth shelf decor, non-colliding.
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
from gen_bath import C, RR, loft, join_parts, no_collide  # noqa: E402
from gen_electronics import tilted  # noqa: E402
from gen_cinema_props import ziggurat  # noqa: E402  (also registers the cin_* swatches)

CAT = "CinemaProps"

PALETTE.update({
    "arc_purple": ("3B2457", 0.45, 0.0, "SmoothPlastic", 0),     # arcade side panels
    "arc_teal": ("1F9A9A", 0.45, 0.0, "SmoothPlastic", 0),       # arcade art band
    "arc_yellow": ("F4C531", 0.45, 0.0, "SmoothPlastic", 0),     # arcade art / standee star
    "arc_pink": ("E98AAE", 0.92, 0.0, "SmoothPlastic", 0),       # plush
    "arc_plush_blue": ("6FA8DC", 0.92, 0.0, "SmoothPlastic", 0),  # plush
    "sack_poly": ("E9E3D2", 0.85, 0.0, "SmoothPlastic", 0),      # woven poly sack
    "pallet_pine": ("C8A678", 0.75, 0.0, "SmoothPlastic", 0),    # pallet wood
    "pallet_plastic": ("2E3A4A", 0.6, 0.0, "SmoothPlastic", 0),  # plastic pallet
    "reel_film": ("2A1E18", 0.4, 0.0, "SmoothPlastic", 0),       # film stock on a reel
})


# ------------------------------------------------------------------ helpers
def prism(a, role, pts, axis, t0, t1, swatch, bev=0.0, seg=1, keep=False):
    """Extrude a 2D outline between t0 and t1 along axis: 'x' -> pts are (y, z), 'y' -> (x, z), 'z' -> (x, y)."""
    def P(u, v, t):
        return {"x": (t, u, v), "y": (u, t, v), "z": (u, v, t)}[axis]
    bm = bmesh.new()
    A = [bm.verts.new(P(u, v, t0)) for u, v in pts]
    B = [bm.verts.new(P(u, v, t1)) for u, v in pts]
    bm.faces.new(A)
    bm.faces.new(list(reversed(B)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev > 0:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=seg, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    return a._finish(role, bm, swatch, keep=keep)


def star_pts(cx, cz, Ro, Ri, n=5, rot=90):
    return [(cx + (Ro if i % 2 == 0 else Ri) * math.cos(R(rot + i * 180 / n)),
             cz + (Ro if i % 2 == 0 else Ri) * math.sin(R(rot + i * 180 / n))) for i in range(2 * n)]


def heart_pts(s=1.0):
    pts = []
    for i in range(14):
        t = math.tau * i / 14
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x * s / 32, y * s / 32))
    return pts


# ------------------------------------------------------------------ arcade cabinet
def arcade(lib, name="ArcadeCabinetA"):
    note = ("Upright arcade cabinet 2.84 x 2.9 x 8.04. Screen = ArcadeCabinetA_CleanScreen (tilted back ~9 deg in a "
            "recessed hood; put attract-mode art on it with a SurfaceGui, Face = Front). Marquee is Neon with a soft "
            "PointLight (0.25). Coin door ArcadeCabinetA_CoinDoor is separate (hinge on its -X edge, swings out -Y). "
            "Stands against a wall or in a row; back is plain with a service panel.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        hx = 1.4
        side = [(1.3, 0.0), (-1.22, 0.0), (-1.22, 2.98), (-1.56, 3.3), (-1.56, 3.6), (-1.0, 3.85), (-1.12, 6.2),
                (-1.12, 7.65), (-0.95, 8.0), (1.3, 8.0)]
        for s in (-1, 1):
            xa, xb = sorted((s * hx, s * (hx - 0.12)))
            prism(a, f"Side{s}", side, "x", xa, xb, "arc_purple", bev=0.04)
            # flat colour art on the outer face
            xo0, xo1 = sorted((s * (hx - 0.01), s * (hx + 0.018)))
            prism(a, f"ArtBand1{s}", [(-1.05, 0.9), (1.15, 3.1), (1.15, 3.55), (-1.05, 1.35)], "x", xo0, xo1,
                  "arc_teal")
            prism(a, f"ArtBand2{s}", [(-1.05, 1.6), (1.15, 3.8), (1.15, 4.05), (-1.05, 1.85)], "x", xo0, xo1,
                  "arc_yellow")
            prism(a, f"Bolt{s}", [(0.75, 7.3), (0.0, 5.9), (0.45, 5.9), (-0.25, 4.6), (1.0, 6.3), (0.5, 6.3),
                                  (1.05, 7.3)], "x", xo0, xo1, "arc_yellow")
            prism(a, f"ArtDisc{s}", [(0.55 + 0.42 * math.cos(math.tau * i / 12), 2.0 + 0.42 * math.sin(math.tau * i / 12))
                                     for i in range(12)], "x", xo0, xo1, "cin_red")
        body = [(1.25, 0.0), (-1.18, 0.0), (-1.18, 3.0), (-1.5, 3.3), (-1.5, 3.55), (-0.9, 3.8), (-0.55, 6.1),
                (-1.05, 6.2), (-1.05, 7.6), (-0.9, 7.92), (1.25, 7.92)]
        prism(a, "Body", body, "x", -hx + 0.1, hx - 0.1, "black", bev=0.04)
        # brass kick band + top trim (deco tie-in)
        a.rbox("Kick", (-hx + 0.1, -1.22, 0.0), (hx - 0.1, -1.1, 0.32), "brass", bev=0.02)
        a.rbox("TopTrim", (-hx - 0.02, -1.0, 7.84), (hx + 0.02, -0.82, 8.04), "brass", bev=0.03)
        # coin door (moving) with two coin slots + lit reject buttons
        cd = [a.rbox("CoinDoor", (-0.55, -1.24, 1.45), (0.55, -1.16, 2.55), "steel_dk", bev=0.03, keep=True)]
        for i, x in enumerate((-0.25, 0.25)):
            cd.append(a.rbox(f"CoinBezel{i}", (x - 0.13, -1.28, 2.05), (x + 0.13, -1.22, 2.35), "chrome", bev=0.015,
                             keep=True))
            cd.append(a.rbox(f"CoinSlot{i}", (x - 0.02, -1.295, 2.12), (x + 0.02, -1.27, 2.28), "black", bev=0.005,
                             keep=True))
            cd.append(a.rbox(f"CoinBtn{i}", (x - 0.08, -1.28, 1.8), (x + 0.08, -1.22, 1.95), "tomato", bev=0.02,
                             keep=True))
        cd.append(a.rbox("CoinLock", (-0.05, -1.26, 1.58), (0.05, -1.2, 1.68), "chrome", bev=0.015, keep=True))
        join_parts(a, cd)
        # control panel: printed plate, joystick, 6 buttons, 2 start buttons
        cpA = Vector((0, -1.5, 3.55))
        ang = math.degrees(math.atan2(0.25, 0.6))
        M = Matrix.Rotation(R(ang), 3, "X")
        tilted(a, "CPPlate", cpA, (-1.28, 0.02, -0.02), (1.28, 0.64, 0.025), ang, "arc_teal", bev=0.012)
        tilted(a, "CPEdge", cpA, (-1.3, -0.04, -0.28), (1.3, 0.05, 0.035), ang, "brass", bev=0.015)
        nrm = M @ Vector((0, 0, 1))

        def on_panel(x, y):
            return cpA + M @ Vector((x, y, 0.02))
        p = on_panel(-0.6, 0.32)
        a.tube("StickBoot", p - nrm * 0.02, p + nrm * 0.05, 0.11, 0.09, "black", seg=10)
        a.tube("Stick", p, p + nrm * 0.36, 0.025, 0.025, "chrome", seg=6)
        a.lathe("StickBall", smooth_profile([(0, -0.1), (0.08, -0.07), (0.1, 0.0), (0.08, 0.07), (0, 0.1)], 1),
                "tomato", seg=10, loc=tuple(p + nrm * 0.42), rot=(R(ang), 0, 0))
        cols = ("tomato", "arc_yellow", "arc_plush_blue")
        for r_, y in enumerate((0.24, 0.44)):
            for c, x in enumerate((0.12, 0.42, 0.72)):
                q = on_panel(x + r_ * 0.08, y)
                a.tube(f"Btn{r_}{c}", q - nrm * 0.03, q + nrm * 0.05, 0.075, 0.07, cols[c], seg=10)
        for i, x in enumerate((-0.15, 0.15)):
            q = on_panel(x, 0.56)
            a.tube(f"Start{i}", q - nrm * 0.03, q + nrm * 0.035, 0.045, 0.045, "paint_w", seg=8)
        # screen: bezel + glass in the recessed hood
        sang = -math.degrees(math.atan2(0.35, 2.3))
        sb = Vector((0, -0.9, 3.8))
        tilted(a, "Bezel", sb, (-1.28, -0.03, 0.04), (1.28, 0.06, 2.28), sang, "panel_dk", bev=0.03)
        tilted(a, "CleanScreen", sb, (-1.0, -0.06, 0.3), (1.0, -0.02, 2.02), sang, "screen", bev=0.01)
        for i in range(5):    # speaker slots above the screen
            tilted(a, f"Grille{i}", sb, (-0.5 + i * 0.25 - 0.08, -0.045, 2.08), (-0.5 + i * 0.25 + 0.08, -0.02, 2.2),
                   sang, "black", bev=0.01)
        # marquee: brass frame + neon panel
        a.rbox("MarqFrame", (-hx + 0.1, -1.13, 6.24), (hx - 0.1, -1.03, 7.58), "brass", bev=0.03)
        a.rbox("Marquee", (-hx + 0.2, -1.17, 6.34), (hx - 0.2, -1.1, 7.48), "cin_glow", bev=0.015)
        ziggurat(a, "MarqZig", 0.0, -1.17, 6.42, (1.6, 1.1, 0.6), 0.1, "cin_red", depth=0.03)
        a.light("Marquee", brightness=0.25, range_=9, color="FFD9A0")
        # back service panel + vent
        a.rbox("BackPanel", (-0.85, 1.22, 1.0), (0.85, 1.3, 5.5), "panel_dk", bev=0.03)
        for i in range(6):
            z = 4.6 + i * 0.14
            a.rbox(f"Vent{i}", (-0.6, 1.28, z), (0.6, 1.32, z + 0.06), "black", bev=0.01)
        a.rbox("BackLock", (0.6, 1.28, 3.0), (0.72, 1.34, 3.12), "chrome", bev=0.015)


# ------------------------------------------------------------------ claw machine
def bear(a, role, M, s, swatch):
    """Plush teddy lying in the pile: lofted pear body + round head + two ears (M places it, s scales)."""
    S = M @ Matrix.Scale(s, 4)
    loft(a, role, [C(0.2, 0.0), C(0.36, 0.12), C(0.36, 0.38), C(0.22, 0.56)], swatch, k=2, cap0=True, cap1=True,
         M=S, sharp=70)
    loft(a, role + "H", [C(0.22, 0.52), C(0.31, 0.7), C(0.2, 0.95)], swatch, k=2, cap0=True, cap1=True, M=S,
         sharp=70)
    for sx in (-1, 1):
        p0, p1 = S @ Vector((sx * 0.14, 0.02, 0.8)), S @ Vector((sx * 0.3, 0.02, 0.97))
        a.tube(f"{role}E{sx}", p0, p1, 0.13 * s, 0.1 * s, swatch, seg=6)


def lump(a, role, x, y, z, yaw, tilt, swatch, sx=1.0):
    """Soft bean-shaped plush lump for the bottom of the prize pile (lofted rounded sections, smooth)."""
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(R(yaw), 4, "Z") @ Matrix.Rotation(R(tilt), 4, "X")
    loft(a, role, [RR(0.36 * sx, 0.28, 0.24, 0.0), RR(0.46 * sx, 0.36, 0.3, 0.2), RR(0.28 * sx, 0.2, 0.18, 0.42)],
         swatch, k=2, cap0=True, cap1=True, M=M, sharp=70)


def claw_machine(lib, name="ClawMachineA"):
    note = ("Claw crane 4.2 x 4.57 x 9.0 (control ledge sticks out 0.45 at the front). Glass = ClawMachineA_CleanGlass "
            "(4 panes, one mesh, window wiping). Moving parts: ClawMachineA_Gantry (bridge, slides along Y on the two "
            "rails), ClawMachineA_Claw (carriage + cable + claw, moves in X along the gantry and drops in Z), "
            "ClawMachineA_PrizeDoor (prize flap at the front-left, hinge on its top edge). The frosted chute in the "
            "front-left corner drops prizes to that flap. Plush pile = ClawMachineA_<swatch> meshes (soft lumps, bears, "
            "a heart, a star). Header is Neon with a soft PointLight (0.3).")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        h = 2.0
        # base cabinet
        a.rbox("Plinth", (-h + 0.1, -h + 0.1, 0.0), (h - 0.1, h - 0.1, 0.3), "black", bev=0.04)
        a.rbox("Base", (-h, -h, 0.25), (h, h, 3.0), "cin_red", bev=0.06)
        a.rbox("KickBand", (-h - 0.02, -h - 0.02, 0.25), (h + 0.02, h + 0.02, 0.4), "brass", bev=0.02)
        a.rbox("TopBand", (-h - 0.04, -h - 0.04, 2.92), (h + 0.04, h + 0.04, 3.08), "brass", bev=0.025)
        for s in (-1, 1):     # deco panels on the sides
            a.rbox(f"SideTrim{s}", (s * h - 0.04, -1.45, 0.65), (s * h + 0.04, 1.45, 2.55), "brass", bev=0.02)
            a.rbox(f"SidePanel{s}", (s * h - 0.07, -1.38, 0.72), (s * h + 0.07, 1.38, 2.48), "cin_red", bev=0.02)
        ziggurat(a, "Zig", 0.4, -h, 0.75, (1.6, 1.15, 0.7, 0.3), 0.14, "brass", depth=0.04)
        # coin box (front right)
        a.rbox("CoinPlate", (0.95, -h - 0.06, 1.55), (1.65, -h + 0.02, 2.45), "chrome", bev=0.03)
        a.rbox("CoinSlot", (1.27, -h - 0.08, 2.0), (1.33, -h - 0.04, 2.3), "black", bev=0.008)
        a.rbox("CoinBtn", (1.2, -h - 0.09, 1.68), (1.4, -h - 0.04, 1.85), "tomato", bev=0.02)
        a.rbox("BillSlot", (1.1, -h - 0.08, 2.35), (1.5, -h - 0.04, 2.4), "black", bev=0.008)
        # prize door (front left): chrome frame + moving flap
        a.rbox("ChuteFrame", (-1.7, -h - 0.06, 0.55), (-0.6, -h + 0.02, 1.6), "chrome", bev=0.03)
        a.rbox("ChuteHole", (-1.6, -h - 0.07, 0.65), (-0.7, -h - 0.03, 1.5), "black", bev=0.01)
        a.rbox("PrizeDoor", (-1.58, -h - 0.11, 0.8), (-0.72, -h - 0.06, 1.5), "panel_dk", bev=0.02, keep=True)
        # control ledge
        a.rbox("Ledge", (-1.6, -h - 0.45, 2.7), (1.6, -h + 0.1, 3.0), "black", bev=0.05)
        a.rbox("LedgeTrim", (-1.62, -h - 0.47, 2.68), (1.62, -h - 0.38, 2.76), "brass", bev=0.015)
        a.tube("Stick", (-0.6, -h - 0.2, 2.98), (-0.6, -h - 0.2, 3.38), 0.03, 0.03, "chrome", seg=6)
        a.lathe("StickBall", smooth_profile([(0, 3.32), (0.09, 3.35), (0.11, 3.43), (0.09, 3.51), (0, 3.54)], 1),
                "tomato", seg=10, loc=(-0.6, -h - 0.2, 0))
        a.lathe("GrabBtn", smooth_profile([(0, 2.96), (0.19, 2.96), (0.2, 3.02), (0.17, 3.07), (0, 3.08)], 1),
                "arc_yellow", seg=12, loc=(0.6, -h - 0.2, 0))
        # glass box: posts, deck, panes
        z0, z1 = 3.05, 7.5
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.rbox(f"Post{sx}{sy}", (sx * h - 0.08, sy * h - 0.08, z0 - 0.02), (sx * h + 0.08, sy * h + 0.08, z1 + 0.02),
                       "brass", bev=0.025)
        a.rbox("Deck", (-h + 0.02, -h + 0.02, 3.0), (h - 0.02, h - 0.02, 3.12), "panel_dk", bev=0.02)
        panes = [a.rbox("CleanGlass", (-h + 0.06, -h - 0.02, z0), (h - 0.06, -h + 0.02, z1), "glass")]
        panes.append(a.rbox("CleanGlassB", (-h + 0.06, h - 0.02, z0), (h - 0.06, h + 0.02, z1), "glass",
                            keep=True))
        for sx in (-1, 1):
            panes.append(a.rbox(f"CleanGlassS{sx}", (sx * h - 0.02, -h + 0.06, z0), (sx * h + 0.02, h - 0.06, z1),
                                "glass", keep=True))
        join_parts(a, panes)
        # prize chute (frosted acrylic) in the front-left corner
        cx0, cy0 = -h + 0.08, -h + 0.08
        a.rbox("ChuteWallX", (-0.78, cy0, 3.1), (-0.73, -0.78, 4.4), "frosted", bev=0.01)
        a.rbox("ChuteWallY", (cx0, -0.83, 3.1), (-0.73, -0.78, 4.4), "frosted", bev=0.01)
        a.rbox("ChuteRimX", (-0.8, cy0, 4.38), (-0.71, -0.76, 4.46), "chrome", bev=0.015)
        a.rbox("ChuteRimY", (cx0, -0.85, 4.38), (-0.71, -0.76, 4.46), "chrome", bev=0.015)
        # plush pile (hand placed: x, y, z, yaw, roll, scale, swatch)
        fz = 3.12
        # bottom layer: soft lumps packed over the floor (not in the chute corner)
        lumps = [(-1.45, 1.5, 20, "fl_pur"), (-0.5, 1.55, -10, "arc_plush_blue"), (0.45, 1.5, 35, "fab_yellow"),
                 (1.45, 1.45, -25, "canopy_teal"), (-1.5, 0.45, 80, "fab_oat_c"), (1.5, 0.45, 95, "arc_pink"),
                 (-0.25, -1.45, 5, "canopy_teal"), (0.65, -1.5, -15, "fl_pur"), (1.5, -1.45, 60, "fab_oat_c"),
                 (0.45, 0.35, 40, "arc_pink"), (-0.55, 0.4, -50, "fab_yellow"), (0.6, -0.6, 70, "arc_plush_blue")]
        for i, (x, y, yaw, sw) in enumerate(lumps):
            lump(a, f"Lump{i}", x, y, fz - 0.03, yaw, 6 if i % 2 else -5, sw, sx=1.1 if i % 3 == 0 else 1.0)
        bears = [(-0.15, -1.05, 0.24, 30, 0, 0.95, "arc_pink"), (1.1, -1.0, 0.26, -60, 10, 0.95, "fab_oat_c"),
                 (1.3, 0.55, 0.3, 160, 6, 0.95, "fab_yellow"), (-1.15, 0.95, 0.3, -20, 0, 1.0, "fl_pur"),
                 (0.0, 1.0, 0.02, 70, 0, 1.0, "canopy_teal"), (0.25, -0.05, 0.36, 200, 14, 0.9, "fab_oat_c")]
        for i, (x, y, dz, yaw, roll, s, sw) in enumerate(bears):
            Mb = (Matrix.Translation((x, y, fz + 0.3 * s + dz)) @ Matrix.Rotation(R(yaw), 4, "Z")
                  @ Matrix.Rotation(R(roll), 4, "Y") @ Matrix.Rotation(R(-90), 4, "X")
                  @ Matrix.Translation((0, 0, -0.5 * s)))
            bear(a, f"Bear{i}", Mb, s, sw)
        shapes = [("heart", -1.3, 1.35, 0.33, 25, 8, 0.95, "tomato"), ("star", 0.9, 1.15, 0.36, -15, 12, 0.85, "arc_yellow")]
        for i, (kind, x, y, dz, yaw, tilt, s, sw) in enumerate(shapes):
            pts = heart_pts(1.0 * s) if kind == "heart" else star_pts(0, 0, 0.55 * s, 0.27 * s)
            t = 0.17 * s
            ob = prism(a, f"Plush{i}", pts, "z", -t, t, sw, bev=0.08 * s)
            ob.rotation_euler = (R(tilt), 0, R(yaw))
            ob.location = (x, y, fz + t * 0.9 + dz)
        # gantry: rails on the side posts, bridge, claw
        for sx in (-1, 1):
            a.tube(f"Rail{sx}", (sx * 1.88, -h - 0.02, 7.45), (sx * 1.88, h + 0.02, 7.45), 0.06, 0.06, "chrome", seg=6)
        gy = 0.25
        g = [a.rbox("Gantry", (-1.8, gy - 0.12, 7.28), (1.8, gy + 0.12, 7.42), "steel_dk", bev=0.03, keep=True)]
        for sx in (-1, 1):
            g.append(a.rbox(f"Truck{sx}", (sx * 1.88 - 0.12, gy - 0.2, 7.3), (sx * 1.88 + 0.12, gy + 0.2, 7.42),
                            "steel_dk", bev=0.03, keep=True))
        join_parts(a, g)
        cx = 0.5
        c = [a.rbox("Claw", (cx - 0.18, gy - 0.18, 7.05), (cx + 0.18, gy + 0.18, 7.3), "chrome", bev=0.04, keep=True)]
        c.append(a.tube("ClawCable", (cx, gy, 6.0), (cx, gy, 7.08), 0.018, 0.018, "black", seg=6, keep=True))
        c.append(a.lathe("ClawHub", smooth_profile([(0, 5.62), (0.12, 5.6), (0.17, 5.72), (0.16, 5.9), (0.1, 6.02),
                                                    (0, 6.04)], 1), "chrome", seg=10, loc=(cx, gy, 0), keep=True))
        for k in range(3):
            t = R(90 + k * 120)
            d = Vector((math.cos(t), math.sin(t), 0))
            base = Vector((cx, gy, 5.72)) + d * 0.12
            knee = Vector((cx, gy, 5.42)) + d * 0.36
            tip = Vector((cx, gy, 5.12)) + d * 0.2
            c.append(a.tube(f"ClawUp{k}", base, knee, 0.035, 0.03, "chrome", seg=5, keep=True))
            c.append(a.tube(f"ClawLo{k}", knee + (knee - tip).normalized() * 0.02, tip, 0.03, 0.02, "chrome", seg=5,
                            keep=True))
        join_parts(a, c)
        # header: red box, neon panel in a brass frame
        a.rbox("Header", (-h - 0.08, -h - 0.08, 7.48), (h + 0.08, h + 0.08, 9.0), "cin_red", bev=0.06)
        a.rbox("HeadTrim", (-h - 0.1, -h - 0.1, 7.46), (h + 0.1, h + 0.1, 7.58), "brass", bev=0.02)
        a.rbox("HeadCap", (-h - 0.1, -h - 0.1, 8.84), (h + 0.1, h + 0.1, 8.94), "brass", bev=0.02)
        a.rbox("HeadFrame", (-1.75, -h - 0.13, 7.72), (1.75, -h - 0.06, 8.78), "brass", bev=0.025)
        a.rbox("HeadGlow", (-1.62, -h - 0.17, 7.82), (1.62, -h - 0.11, 8.68), "cin_glow", bev=0.015)
        a.light("HeadGlow", brightness=0.3, range_=10, color="FFD9A0")


# ------------------------------------------------------------------ movie standee
def standee(lib, name="MovieStandeeA"):
    note = ("Cardboard movie standee 5.82 x 3.09 x 7.9 on a folded easel strut (behind, +Y). Layered cut-outs with "
            "visible cardboard edges: red sunburst back panel, navy hero silhouette, yellow star, black title block. "
            "Title image goes on MovieStandeeA_ArtFace (flat, Face = Front, 4.9 x 1.1). Pivot bottom centre; "
            "the easel foot reaches 2.1 behind the board, keep that clear of walls.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        def layer(role, pts, y0, swatch, t=0.06):
            prism(a, role, pts, "y", y0, y0 + t, "cardboard", bev=0.012)
            prism(a, role + "Skin", pts, "y", y0 - 0.012, y0 + 0.004, swatch)
        # back panel: arched top
        arch = [(2.9 - 5.8 * i / 10, 6.2 + 1.7 * math.sin(math.pi * i / 10)) for i in range(11)]
        layer("Back", [(-2.9, 0.0), (2.9, 0.0)] + arch, 0.0, "cin_red")
        c = (-0.7, 5.6)
        for i, ang in enumerate((15, 40, 65, 90, 115, 140, 165)):
            p1 = (c[0] + 1.85 * math.cos(R(ang - 6)), c[1] + 1.85 * math.sin(R(ang - 6)))
            p2 = (c[0] + 1.85 * math.cos(R(ang + 6)), c[1] + 1.85 * math.sin(R(ang + 6)))
            prism(a, f"Ray{i}", [c, p1, p2], "y", -0.02, -0.006, "orange")
        # hero silhouette (long coat, hands on hips), raised layer
        # (long coat flaring at the hem, hands on hips, fedora with a wide brim tilted down to the right)
        hero = [(-1.5, 0.6), (1.5, 0.6), (1.6, 2.4), (1.5, 3.4), (1.6, 4.15), (2.15, 4.55), (1.75, 5.55),
                (1.25, 5.92), (0.42, 6.12), (0.36, 6.33), (0.5, 6.5), (0.56, 6.78), (0.5, 6.95), (0.9, 7.0),
                (0.95, 7.08), (0.5, 7.16), (0.44, 7.6), (0.1, 7.68), (0.0, 7.62), (-0.1, 7.68), (-0.42, 7.62),
                (-0.48, 7.22), (-0.82, 7.2), (-0.84, 7.12), (-0.52, 7.0), (-0.56, 6.78), (-0.5, 6.5), (-0.36, 6.33),
                (-0.42, 6.12), (-1.25, 5.92), (-1.75, 5.55), (-2.15, 4.55), (-1.6, 4.15), (-1.5, 3.4), (-1.6, 2.4)]
        hero = [(x - 0.7, z - 0.1) for x, z in hero]
        layer("Hero", hero, -0.3, "cab_navy")
        # rim light down the hero's right side (thin cream sliver)
        edge = [(1.6, 2.4), (1.5, 3.4), (1.6, 4.15), (2.15, 4.55), (1.75, 5.55), (1.25, 5.92)]
        rim = edge[:-1] + [(1.25, 5.92)] + [(x - 0.1, z - 0.03) for x, z in reversed(edge[:-1])]
        prism(a, "Rim", [(x - 0.7, z - 0.1) for x, z in rim], "y", -0.318, -0.306, "cin_cream")
        # star cut-out on the right
        layer("Star", star_pts(1.85, 5.1, 0.85, 0.38), -0.2, "arc_yellow")
        # spacers (foam blocks) between the layers
        for i, (x, z) in enumerate(((-0.7, 4.8), (-0.9, 3.0), (-0.4, 6.6))):
            a.rbox(f"Spacer{i}", (x - 0.18, -0.25, z - 0.18), (x + 0.18, 0.01, z + 0.18), "cardboard", bev=0.03)
        a.rbox("SpacerStar", (1.67, -0.15, 4.92), (2.03, 0.01, 5.28), "cardboard", bev=0.03)
        # title block (front layer) with stepped corners + ArtFace
        tb = [(-2.6, 0.88), (2.6, 0.88), (2.6, 2.0), (2.4, 2.0), (2.4, 2.2), (-2.4, 2.2), (-2.4, 2.0), (-2.6, 2.0)]
        layer("Title", tb, -0.5, "black")
        a.rbox("ArtFace", (-2.45, -0.522, 1.0), (2.45, -0.506, 2.08), "cin_cream", keep=True)
        for i, (x, z) in enumerate(((-0.7, 1.5), (2.0, 1.5))):
            y1 = -0.29 if i == 0 else 0.01
            a.rbox(f"TSpacer{i}", (x - 0.2, -0.45, z - 0.18), (x + 0.2, y1, z + 0.18), "cardboard", bev=0.03)
        # printed base box
        a.rbox("BaseBox", (-2.9, -1.0, 0.0), (2.9, -0.28, 0.9), "black", bev=0.03)
        a.rbox("BaseStripe", (-2.91, -1.012, 0.55), (2.91, -0.27, 0.68), "arc_yellow")
        a.rbox("BaseStripe2", (-2.91, -1.012, 0.2), (2.91, -0.27, 0.26), "cin_red")
        # easel: glued flap + folded strut down to the floor
        a.rbox("EaselFlap", (-0.8, 0.05, 4.5), (0.8, 0.1, 6.0), "cardboard", bev=0.012)
        prism(a, "Strut", [(0.07, 5.95), (0.13, 5.95), (2.08, 0.0), (2.0, 0.0)], "x", -0.75, 0.75, "cardboard",
              bev=0.012)
        a.rbox("StrutFold", (-0.78, 0.04, 5.88), (0.78, 0.16, 6.02), "cardboard_dk", bev=0.012)


# ------------------------------------------------------------------ syrup boxes
def syrup_boxes(lib, name="CinemaSyrupBoxes"):
    note = ("Bag-in-box soda syrup cartons (1.2 x 0.9 x 1.0) on a dark plastic pallet, 5.2 x 4.8 x 2.41. 16 cartons on "
            "the bottom layer (the 4 fully hidden ones are left out), 9 stacked at the back-left on top; spout caps "
            "on the front (-Y) row. Static stock "
            "for the back of house.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        W, D, H, g = 1.2, 0.9, 1.0, 0.0
        nx, ny = 4, 5
        tx, ty = nx * W + (nx - 1) * g, ny * D + (ny - 1) * g
        px, py = tx / 2 + 0.2, ty / 2 + 0.15
        # plastic pallet: deck, 3 runners, perimeter lip
        a.rbox("Deck", (-px, -py, 0.28), (px, py, 0.42), "pallet_plastic", bev=0.04)
        for i, x in enumerate((-px + 0.3, 0.0, px - 0.3)):
            a.rbox(f"Runner{i}", (x - 0.28, -py, 0.0), (x + 0.28, py, 0.3), "pallet_plastic", bev=0.04)
        for i, y in enumerate((-py + 0.35, 0.0, py - 0.35)):
            a.rbox(f"Cross{i}", (-px, y - 0.2, 0.12), (px, y + 0.2, 0.3), "pallet_plastic", bev=0.03)
        z0 = 0.42

        def carton(tag, i, j, k, cap, faces):
            """faces: the carton's outward faces ('-y', '+y', '-x', '+x') that get the printed bands."""
            x = -tx / 2 + W / 2 + i * (W + g)
            y = -ty / 2 + D / 2 + j * (D + g)
            zb = z0 + k * (H - 0.01)
            a.rbox(f"Box{tag}", (x - W / 2, y - D / 2, zb), (x + W / 2, y + D / 2, zb + H), "cardboard", bev=0.03)
            m = 0.07   # print margin from the carton edges, so every carton reads on its own
            for f in faces:
                ax = 0 if f[1] == "x" else 1
                sgn = -1 if f[0] == "-" else 1
                c = (x, y)[ax] + sgn * ((W, D)[ax] / 2)
                for nm, za, zb2, sw in (("R", 0.55, 0.78, "tomato"), ("W", 0.81, 0.87, "paint_w")):
                    lo, hi = [0, 0, zb + za], [0, 0, zb + zb2]
                    lo[ax], hi[ax] = (c - 0.01, c + 0.008) if sgn > 0 else (c - 0.008, c + 0.01)
                    o = 1 - ax
                    lo[o], hi[o] = (x, y)[o] - (W, D)[o] / 2 + m, (x, y)[o] + (W, D)[o] / 2 - m
                    a.rbox(f"Band{nm}{tag}{f}", tuple(lo), tuple(hi), sw)
            if cap:
                a.rbox(f"Knock{tag}", (x - 0.2, y - D / 2 - 0.012, zb + 0.12), (x + 0.2, y - D / 2 + 0.01, zb + 0.42),
                       "cardboard_dk")
                a.lathe(f"Cap{tag}", [(0, 0), (0.12, 0), (0.12, 0.07), (0.09, 0.1), (0, 0.1)],
                        "paint_w", seg=6, loc=(x, y - D / 2 - 0.005, zb + 0.27), rot=(R(90), 0, 0))
        for i in range(nx):
            for j in range(ny):
                if not (i in (1, 2) and j in (2, 3)):    # fully hidden inside the stack: skip
                    faces = [f for f, on in (("-y", j == 0), ("+y", j == ny - 1), ("-x", i == 0), ("+x", i == nx - 1))
                             if on]
                    carton(f"0{i}{j}", i, j, 0, j == 0, faces)
        for i in range(3):
            for j in range(2, 5):
                faces = [f for f, on in (("-y", j == 2), ("+y", j == 4), ("-x", i == 0), ("+x", i == 2)) if on]
                carton(f"1{i}{j}", i, j, 1, j == 2, faces)


# ------------------------------------------------------------------ kernel sacks
def sack(a, role, cx, cy, cz, yaw, L=4.5, hw=1.1, ht=0.28, crease=0):
    """Filled woven sack lying flat, length along local Y (then yawed): lofted sections with flattened, stitched
    ends and a few creases near the ends."""
    Rm = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(R(yaw), 4, "Z") @ Matrix.Rotation(R(-90), 4, "X")
    hl = L / 2
    # ends flatten into a wide seam with dog-eared corners; the filled middle is narrower and thick
    prof = [(-1.0, 1.1, 0.045), (-0.975, 1.14, 0.07), (-0.93, 1.1, 0.17), (-0.85, 1.05, 0.24), (-0.7, 1.04, 0.27),
            (0.0, 1.06, 0.285), (0.7, 1.04, 0.27), (0.85, 1.05, 0.24),
            (0.93, 1.1, 0.17), (0.975, 1.14, 0.07), (1.0, 1.1, 0.045)]
    secs = []
    for t, w, th in prof:
        hx, hy = w * hw / 1.1, th * ht / 0.28
        secs.append(RR(hx, hy, hy * 0.92, t * hl))
    ob = loft(a, role, secs, "sack_poly", k=3, cap0=True, cap1=True, M=Rm, sharp=50)
    # creases: dents on the top/bottom faces near the ends (folds where the fill thins out)
    Rinv = Rm.inverted()
    for v in ob.data.vertices:
        p = Rinv @ v.co
        t = p.z / hl
        if 0.55 < abs(t) < 0.95:
            amp = 0.06 * math.sin((abs(t) - 0.55) / 0.4 * math.pi) * math.cos(p.x * 2.3 + crease)
            p.y += amp * (1 if p.y > 0 else -1) * (-1)
            v.co = Rm @ p
    # stitched seam tape across both flattened ends
    for s in (-1, 1):
        q = Rm @ Vector((0, 0, s * (hl - 0.07)))
        e = Rm.to_3x3() @ Vector((1, 0, 0))
        ang = math.atan2(e.y, e.x)
        st = a.rbox(f"{role}Stitch{s}", (q.x - hw + 0.06, q.y - 0.035, q.z - 0.085),
                    (q.x + hw - 0.06, q.y + 0.035, q.z + 0.085), "twine")
        st.rotation_euler = (0, 0, ang)
    return Rm


def kernel_sacks(lib, name="PopcornKernelSacks"):
    note = ("Six 50 lb popcorn kernel sacks (woven poly, 4.5 x 2.2 x 0.57 each), three interlocked layers on a "
            "wooden pallet, "
            "4.62 x 5.25 x 2.27. Top sacks carry a printed label. Static back-of-house stock.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        px, py = 2.25, 2.625
        for i, y in enumerate((-2.3, -1.15, 0.0, 1.15, 2.3)):     # deck boards
            a.rbox(f"Top{i}", (-px, y - 0.3, 0.52), (px, y + 0.3, 0.64), "pallet_pine", bev=0.03)
        for i, y in enumerate((-2.3, 0.0, 2.3)):
            a.rbox(f"Bot{i}", (-px, y - 0.3, 0.0), (px, y + 0.3, 0.12), "pallet_pine", bev=0.03)
        for i, x in enumerate((-2.0, 0.0, 2.0)):
            a.rbox(f"Stringer{i}", (x - 0.2, -py, 0.11), (x + 0.2, py, 0.53), "board", bev=0.03)
        zc = 0.64 + 0.26
        # interlocked like a real pallet: bottom and top layers run along Y, the middle layer across (X)
        lay = [((-1.06, 0.05, 0, 0.0), (1.06, -0.05, 0, 1.0)),
               ((0.04, -1.06, 0.53, 0.0), (-0.05, 1.08, 0.53, 2.0)),
               ((-1.03, 0.15, 1.06, 3.0), (1.02, -0.2, 1.06, 1.5))]
        yaws = ((0, 0), (90.5, 89.5), (-3, 4))
        for li, pair in enumerate(lay):
            for si, (x, y, dz, cr) in enumerate(pair):
                Rm = sack(a, f"Sack{li}{si}", x, y, zc + dz, yaws[li][si], crease=cr)
                if li == 2:   # printed label on the top sacks: red panel with a yellow corn badge
                    q = Rm @ Vector((0, -0.26, 0))   # local -y = world +z
                    yaw = R(yaws[li][si])
                    lb = a.rbox(f"Label{li}{si}", (q.x - 0.6, q.y - 0.85, q.z - 0.03), (q.x + 0.6, q.y + 0.85, q.z + 0.045),
                                "tomato", bev=0.01)
                    lb.rotation_euler = (0, 0, yaw)
                    bd = a.rbox(f"Badge{li}{si}", (q.x - 0.35, q.y - 0.2, q.z - 0.02), (q.x + 0.35, q.y + 0.45, q.z + 0.055),
                                "fl_yel", bev=0.01)
                    bd.rotation_euler = (0, 0, yaw)
                    # rotate the badge about the sack centre, not its own centre
                    off = Vector((0, 0.125, 0))
                    bd.location = q + Matrix.Rotation(yaw, 3, "Z") @ off + Vector((0, 0, 0.0125))


# ------------------------------------------------------------------ film reels
def film_reels(lib, name="CinemaFilmReels"):
    note = ("Three round metal film cans (1.5 dia, slightly offset) with a film reel on top, 1.58 x 1.57 x 0.78. "
            "Projection booth shelf decor, non-colliding.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        # can: chamfered base, wall, lid lip proud of the wall, lid top (the bottom face is never seen)
        prof = [(0.72, 0), (0.75, 0.025), (0.75, 0.15), (0.765, 0.16), (0.765, 0.2), (0, 0.2)]
        cans = (((0.0, 0.0), "steel_dk", 0), ((0.03, -0.02), "cin_red", 23), ((-0.02, 0.025), "steel", 47))
        z = 0.0
        for i, ((x, y), sw, rz) in enumerate(cans):
            a.lathe(f"Can{i}", [(r, h + z) for r, h in prof], sw, seg=16, loc=(x, y, 0), rot=(0, 0, R(rz)))
            z += 0.198
        # reel on the top can: bottom flange, film pack, top flange (rim + 3 spokes + hub); hidden faces left open
        rx, ry = -0.02, 0.025
        a.lathe("Flange", [(0.66, z - 0.004), (0.66, z + 0.02), (0, z + 0.02)], "chrome", seg=16, loc=(rx, ry, 0))
        a.lathe("Film", [(0.55, z + 0.015), (0.55, z + 0.155), (0.2, z + 0.155)], "reel_film", seg=16,
                loc=(rx, ry, 0))
        a.lathe("Rim", [(0.66, z + 0.015), (0.66, z + 0.18), (0.6, z + 0.18), (0.6, z + 0.015)], "chrome", seg=16,
                loc=(rx, ry, 0))
        a.lathe("Hub", [(0.2, z + 0.015), (0.2, z + 0.19), (0, z + 0.19)], "chrome", seg=8, loc=(rx, ry, 0))
        for k in range(3):
            t = R(30 + k * 120)
            a.rbox(f"Spoke{k}", (-0.04, 0.15, z + 0.155), (0.04, 0.63, z + 0.18), "chrome",
                   rot=(0, 0, t - R(90))).location = (rx + 0.39 * math.cos(t), ry + 0.39 * math.sin(t), z + 0.1675)
        no_collide(a)


if __name__ == "__main__":
    lib = Library("gen_cinema_extras")
    arcade(lib)
    claw_machine(lib)
    standee(lib)
    syrup_boxes(lib)
    kernel_sacks(lib)
    film_reels(lib)
    lib.finish()
