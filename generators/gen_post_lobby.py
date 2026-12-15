"""Post office lobby and service counter (NEXT_MODELS.md "Post office: lobby and service counter").

Generic small-town post office: plain blue / red / white only, no real postal service names, logos or official
colours. Lettering is simple raised bars on plates (read as text from a distance; put real text on with a
SurfaceGui if needed). Front = -Y, 1 unit = 1 stud, pivot bottom centre (wall pieces: wall pivot, back centre).
Every name starts with "Post". Studio category: PostLobby.

Counter system (all counter pieces share one section: top 3.7 high, top -1.4..+1.4 deep, laminate skin face at
y = -1.2, customer side -Y, clerk side +Y). Pieces butt end to end on the same line (pivot y = 0):
- PostCounter8 / PostCounter16: straight runs, laminate front with reveals, red pinstripe and blue band, stainless
  kick plate, top with a dark blue bullnose edge; clerk side open shelving.
- PostCounterEndL / PostCounterEndR (2 long): finished end, front wraps round the end; L closes a run's -X end,
  R its +X end.
- PostCounterCorner (2.8 x 2.8): outside corner, customer faces -Y and -X. A run along X attaches on its +X face;
  a run turned -90 (front facing -X) attaches on its +Y face.
- PostCounterGate (4 long): piers + lift-up top flap + swing half door (moving parts, see notes).
- PostCounterScreen8: bandit screen (glass partition) for an 8 run, three windows with speak-through grilles and
  a pass-through slot + deal tray each. Sits on the counter top (pivot at 3.7 on the counter line).
Counter-top / under-counter equipment uses the counter's rotation (customer -Y, clerk +Y):
- PostClerkStation (POS monitor + keyboard facing the clerk, handheld scanner in cradle, receipt printer,
  customer card reader facing -Y), PostScaleCounter (platter + double-sided display), PostCashDrawer (under-counter
  till, drawer opens toward the clerk), PostStampRack (rubber stamps, dater, ink pad).
Lobby:
- PostScaleFloor, PostStanchion + PostStanchionBelt, PostSignWaitHere + PostDecalWaitHere, PostWritingTable,
  PostPenChain, PostFormsRack (wall), PostFormsKiosk, PostSelfKiosk, PostStampVending, PostBoxDisplay,
  PostRetailRack, PostPackStation, PostDropSlots (wall), PostLobbyDropBin, PostNoticeCase (wall),
  PostStampDisplayCase, PostMural (wall), PostFlagIndoor, PostLobbyBench.
"""

import math
import os
import sys
from contextlib import contextmanager

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R, smooth_profile  # noqa: E402
from gen_bath import flat2d, join_parts, no_collide  # noqa: E402
from gen_electronics import tilted  # noqa: E402

CAT = "PostLobby"

# counter section
TOP_Z = 3.7          # counter top surface
TOP_T = 0.14         # top thickness
YT0, YT1 = -1.4, 1.4  # top front / back edge
YF = -1.2            # front laminate skin face
YB = 1.3             # carcass back (clerk side)
SKIN = 0.12          # skin thickness


# ================================================================== helpers
@contextmanager
def moved(a, loc=(0, 0, 0), rz=0.0, rx=0.0):
    """Build a sub-item around the origin (front -Y), then turn it rz deg about Z (after rx about X) and move it
    to loc. Applies to every part created inside the block."""
    n0 = len(a.parts)
    yield
    bpy.context.view_layer.update()
    M = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(R(rz), 4, "Z") @ Matrix.Rotation(R(rx), 4, "X")
    for ob in a.parts[n0:]:
        ob.matrix_world = M @ ob.matrix_world


def text_line(a, role, cx, yface, zc, words, h, swatch, depth=0.025):
    """A line of 'lettering': one raised bar per word (widths), centred on cx, standing out of a face at yface
    (towards -Y)."""
    gap = h * 0.9
    total = sum(words) + gap * (len(words) - 1)
    x = cx - total / 2
    for i, w in enumerate(words):
        a.rbox(f"{role}{i}", (x, yface - depth, zc - h / 2), (x + w, yface + 0.01, zc + h / 2), swatch,
               bev=min(0.008, h * 0.2))
        x += w + gap


def disc(a, role, r, z0, z1, swatch, loc=(0, 0, 0), rot=(0, 0, 0), seg=16, ch=0.01, keep=False):
    """Short chamfered cylinder along local Z."""
    ch = min(ch, r * 0.3, (z1 - z0) * 0.3)
    prof = ([(0, z0), (r - ch, z0), (r, z0 + ch), (r, z1 - ch), (r - ch, z1), (0, z1)] if ch > 0 else
            [(0, z0), (r, z0), (r, z1), (0, z1)])
    return a.lathe(role, prof, swatch, seg=seg, loc=loc, rot=rot, keep=keep)


def ring(a, role, Rm, r, swatch, loc, rot, seg=14, k=6, keep=False):
    prof = [(Rm + r * math.cos(t), r * math.sin(t)) for t in (i * math.tau / k for i in range(k))]
    return a.lathe(role, prof, swatch, seg=seg, closed=True, loc=loc, rot=rot, keep=keep)


def sheet(a, role, P, u0, u1, v0, v1, swatch, nu=10, nv=2, t=0.02, keep=False):
    """Thin cloth slab: P(u, v) -> (x, y, z) mid-surface, thickness t along Y."""
    bm = bmesh.new()

    def grid(off):
        out = []
        for i in range(nu + 1):
            col = []
            for j in range(nv + 1):
                x, y, z = P(u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv)
                col.append(bm.verts.new((x, y + off, z)))
            out.append(col)
        return out
    F, B = grid(-t / 2), grid(t / 2)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((F[i][j], F[i + 1][j], F[i + 1][j + 1], F[i][j + 1]))
            bm.faces.new((B[i][j], B[i][j + 1], B[i + 1][j + 1], B[i + 1][j]))
    for i in range(nu):
        bm.faces.new((F[i][0], B[i][0], B[i + 1][0], F[i + 1][0]))
        bm.faces.new((F[i][nv], F[i + 1][nv], B[i + 1][nv], B[i][nv]))
    for j in range(nv):
        bm.faces.new((F[0][j], F[0][j + 1], B[0][j + 1], B[0][j]))
        bm.faces.new((F[nu][j], B[nu][j], B[nu][j + 1], F[nu][j + 1]))
    return a._finish(role, bm, swatch, keep=keep, sharp=50)


def plate_sign(a, role, cx, yface, z0, w, h, words_rows, base="post_white", ink="post_blue", band=None, t=0.06,
               bev=0.03):
    """Sign plate (front face at yface, thickness t back from it) with rows of raised word bars; band = swatch for
    a header stripe across the top."""
    a.rbox(role, (cx - w / 2, yface, z0), (cx + w / 2, yface + t, z0 + h), base, bev=bev)
    n = len(words_rows)
    bh = h * 0.13 if n > 1 else h * 0.22
    top = z0 + h
    if band:
        bz = h * 0.2
        a.rbox(role + "Band", (cx - w / 2 + 0.04, yface - 0.012, top - bz - 0.04), (cx + w / 2 - 0.04, yface + 0.02,
                                                                                    top - 0.04), band, bev=0.01)
        top -= bz + 0.04
    span = top - z0
    for i, words in enumerate(words_rows):
        zc = top - span * (i + 0.5) / n
        text_line(a, f"{role}Txt{i}", cx, yface, zc, words, bh, ink, depth=0.02)


# ================================================================== counter pieces
def counter_body(a, x0, x1, end_l=True, end_r=True, panels=None, tag=""):
    """Straight counter carcass from x0 to x1 (skin, kick plate, bands, clerk-side shelving). Returns nothing."""
    zt0 = TOP_Z - TOP_T
    a.rbox(f"Skin{tag}", (x0, YF, 0.0), (x1, YF + SKIN, zt0 + 0.01), "laminate_post", bev=0.03, seg=2)
    a.rbox(f"Kick{tag}", (x0 + 0.01, YF - 0.03, 0.02), (x1 - 0.01, YF + 0.02, 0.55), "steel_dk", bev=0.015)
    a.rbox(f"Pin{tag}", (x0, YF - 0.012, 2.86), (x1, YF + 0.02, 2.92), "post_red", bev=0.008)
    a.rbox(f"Band{tag}", (x0, YF - 0.025, 3.0), (x1, YF + 0.02, 3.3), "post_blue", bev=0.012)
    n = panels or max(1, round((x1 - x0) / 2.7))
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        a.rbox(f"Reveal{tag}{i}", (x - 0.025, YF - 0.006, 0.55), (x + 0.025, YF + 0.02, 2.86), "panel_dk", bev=0.006)
    # clerk side: plinth, deck, shelf, dividers
    a.rbox(f"Plinth{tag}", (x0 + 0.05, YF + SKIN - 0.01, 0.0), (x1 - 0.05, YB - 0.2, 0.42), "black", bev=0.02)
    a.rbox(f"Deck{tag}", (x0 + 0.05, YF + SKIN - 0.01, 0.4), (x1 - 0.05, YB, 0.5), "laminate_post", bev=0.02)
    a.rbox(f"Shelf{tag}", (x0 + 0.05, YF + SKIN - 0.01, 1.85), (x1 - 0.05, YB - 0.05, 1.93), "laminate_post",
           bev=0.02)
    a.rbox(f"Rail{tag}", (x0 + 0.05, YB - 0.12, zt0 - 0.32), (x1 - 0.05, YB, zt0 + 0.01), "laminate_post", bev=0.02)
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        a.rbox(f"Div{tag}{i}", (x - 0.04, YF + SKIN - 0.01, 0.48), (x + 0.04, YB, zt0 + 0.01), "laminate_post",
               bev=0.015)
    for s, on in ((-1, end_l), (1, end_r)):
        if on:
            xe = x0 if s < 0 else x1
            a.rbox(f"End{tag}{s}", (min(xe, xe - s * 0.1), YF, 0.0), (max(xe, xe - s * 0.1), YB, zt0 + 0.01),
                   "laminate_post", bev=0.03, seg=2)


def counter_top(a, x0, x1, tag="", keep=False, y0=YT0, y1=YT1):
    zt0 = TOP_Z - TOP_T
    t = a.rbox(f"Top{tag}", (x0, y0, zt0), (x1, y1, TOP_Z), "laminate_post", bev=0.02, keep=keep)
    e = a.tube(f"Nose{tag}", (x0, y0 + 0.02, zt0 + TOP_T / 2), (x1, y0 + 0.02, zt0 + TOP_T / 2), TOP_T / 2 + 0.008,
               TOP_T / 2 + 0.008, "post_blue_dk", seg=10, keep=keep)
    return t, e


def service_counter(lib, name, W):
    note = (f"Service counter straight run {W} long x 2.8 deep, top {TOP_Z} high. Laminate front (customer side -Y) "
            "with panel reveals, red pinstripe and blue band, stainless kick plate 0.55 tall; laminate top with a dark "
            "blue bullnose front edge (top overhangs the skin 0.2). Clerk side (+Y) is open shelving (deck, one "
            "shelf, dividers). Runs butt end to end on one line (pivot y = 0); finish the ends with PostCounterEndL "
            "/ R or PostCounterCorner. PostCounterScreen8 sits on top (pivot at counter top, same x, y = 0).")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        counter_body(a, -W / 2, W / 2)
        counter_top(a, -W / 2, W / 2)


def counter_end(lib, name, side):
    """side -1: finished end at -X (closes the -X end of a run placed at +X); +1 the mirror."""
    W = 2.0
    note = (f"Counter end piece {W} long: matching section with a finished end on {'-X' if side < 0 else '+X'} - the "
            "laminate front, kick plate and bands wrap round the end, top overhangs the end by 0.2 with the bullnose "
            f"turning the corner. Butts against the {'-X' if side < 0 else '+X'} end of a run: place its pivot "
            f"{W / 2 + 0.0} from that run's end along the counter line (pivot y = 0). Clerk side open.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        hx = W / 2
        counter_body(a, -hx, hx, end_l=side > 0, end_r=side < 0, panels=1)
        # end skin (wrapping), on the finished side
        xe = side * hx
        xs = sorted((xe, xe - side * SKIN))
        zt0 = TOP_Z - TOP_T
        a.rbox("EndSkin", (xs[0], YF, 0.0), (xs[1], YB, zt0 + 0.01), "laminate_post", bev=0.03, seg=2)
        xk = sorted((xe + side * 0.03, xe - side * 0.02))
        a.rbox("EndKick", (xk[0], YF - 0.03, 0.02), (xk[1], YB - 0.02, 0.55), "steel_dk", bev=0.015)
        xp = sorted((xe + side * 0.012, xe - side * 0.02))
        a.rbox("EndPin", (xp[0], YF - 0.012, 2.86), (xp[1], YB, 2.92), "post_red", bev=0.008)
        xb = sorted((xe + side * 0.025, xe - side * 0.02))
        a.rbox("EndBand", (xb[0], YF - 0.025, 3.0), (xb[1], YB, 3.3), "post_blue", bev=0.012)
        # top + bullnose along the front and round the end
        xt = sorted((-side * hx, xe + side * 0.2))
        a.rbox("Top", (xt[0], YT0, zt0), (xt[1], YT1, TOP_Z), "laminate_post", bev=0.02)
        rr = TOP_T / 2 + 0.008
        zc = zt0 + TOP_T / 2
        xc = xe + side * 0.18
        a.tube("Nose", (-side * hx, YT0 + 0.02, zc), (xc, YT0 + 0.02, zc), rr, rr, "post_blue_dk", seg=10)
        a.tube("NoseEnd", (xc, YT0 + 0.02, zc), (xc, YT1, zc), rr, rr, "post_blue_dk", seg=10)
        a.lathe("NoseCorner", smooth_profile([(0, -rr), (rr * 0.7, -rr * 0.7), (rr, 0), (rr * 0.7, rr * 0.7),
                                              (0, rr)], 1), "post_blue_dk", seg=10, loc=(xc, YT0 + 0.02, zc))


def counter_corner(lib, name="PostCounterCorner"):
    S = 2.8
    note = ("Outside corner block 2.8 x 2.8 for the service counter: customer faces -Y and -X, both with the kick "
            "plate, bands and blue bullnose top edge. A straight run along X attaches on its +X face (that run's "
            "pivot 1.4 + run length / 2 further along +X, same y); a run turned -90 deg (front facing -X) attaches "
            "on its +Y face. Clerk side is the inside corner (+X +Y).")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        h = S / 2
        zt0 = TOP_Z - TOP_T
        a.rbox("Core", (YF + SKIN - 0.01, YF + SKIN - 0.01, 0.0), (h, h - 0.1, zt0 + 0.01), "laminate_post", bev=0.03)
        # front along X (faces -Y) ...
        a.rbox("Skin0", (YF, YF, 0.0), (h, YF + SKIN, zt0 + 0.01), "laminate_post", bev=0.03, seg=2)
        a.rbox("Kick0", (YF - 0.03, YF - 0.03, 0.02), (h - 0.01, YF + 0.02, 0.55), "steel_dk", bev=0.015)
        a.rbox("Pin0", (YF - 0.012, YF - 0.012, 2.86), (h, YF + 0.02, 2.92), "post_red", bev=0.008)
        a.rbox("Band0", (YF - 0.025, YF - 0.025, 3.0), (h, YF + 0.02, 3.3), "post_blue", bev=0.012)
        # ... and along Y (faces -X)
        a.rbox("Skin1", (YF, YF, 0.0), (YF + SKIN, h, zt0 + 0.01), "laminate_post", bev=0.03, seg=2)
        a.rbox("Kick1", (YF - 0.03, YF - 0.03, 0.02), (YF + 0.02, h - 0.01, 0.55), "steel_dk", bev=0.015)
        a.rbox("Pin1", (YF - 0.012, YF - 0.012, 2.86), (YF + 0.02, h, 2.92), "post_red", bev=0.008)
        a.rbox("Band1", (YF - 0.025, YF - 0.025, 3.0), (YF + 0.02, h, 3.3), "post_blue", bev=0.012)
        a.rbox("Top", (YT0, YT0, zt0), (h, h, TOP_Z), "laminate_post", bev=0.02)
        rr = TOP_T / 2 + 0.008
        zc = zt0 + TOP_T / 2
        c = YT0 + 0.02
        a.tube("NoseX", (c, c, zc), (h, c, zc), rr, rr, "post_blue_dk", seg=10)
        a.tube("NoseY", (c, c, zc), (c, h, zc), rr, rr, "post_blue_dk", seg=10)
        a.lathe("NoseCorner", smooth_profile([(0, -rr), (rr * 0.7, -rr * 0.7), (rr, 0), (rr * 0.7, rr * 0.7),
                                              (0, rr)], 1), "post_blue_dk", seg=10, loc=(c, c, zc))


def counter_gate(lib, name="PostCounterGate"):
    W, P = 4.0, 0.5
    hx = W / 2
    xh = -hx + P          # flap hinge line (x), on the -X pier
    xd = hx - P           # door hinge line (x), on the +X pier
    note = (f"Counter section {W} long with a staff pass-through {W - 2 * P:.1f} wide between two {P} piers. "
            f"Moving parts: PostCounterGate_Flap + _FlapEdge (lift-up top, move together): hinge axis along Y at "
            f"x = {xh}, z = {TOP_Z} (pivot space); lifts up to 180 deg over onto the -X pier. PostCounterGate_Door "
            f"+ _DoorKick + _DoorBand + _DoorPin + _DoorLatch (swing half door, move together): vertical hinge at x = {xd - 0.03:.2f}, "
            f"y = {YF + 0.05:.2f}; swings toward the clerk side (+Y) up to 90 deg. Butts against runs like a straight "
            "piece.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        counter_body(a, -hx, xh, end_l=True, end_r=True, panels=1, tag="L")
        counter_body(a, xd, hx, end_l=True, end_r=True, panels=1, tag="R")
        counter_top(a, -hx, xh, tag="L")
        counter_top(a, xd, hx, tag="R")
        # lift-up flap (kept, moving)
        zt0 = TOP_Z - TOP_T
        ft, fe = counter_top(a, xh + 0.02, xd - 0.02, tag="FlapX", keep=True)
        ft.name = ft.data.name = f"{name}_Flap"
        fe.name = fe.data.name = f"{name}_FlapEdge"
        for k, y in enumerate((-0.8, 0.8)):   # surface butt hinges across the joint
            a.rbox(f"Hinge{k}", (xh - 0.18, y - 0.12, TOP_Z - 0.01), (xh + 0.18, y + 0.12, TOP_Z + 0.015), "steel",
                   bev=0.008)
            a.tube(f"Knuckle{k}", (xh, y - 0.12, TOP_Z + 0.02), (xh, y + 0.12, TOP_Z + 0.02), 0.03, 0.03, "steel", seg=8)
        # flap rest: a cleat on each pier under the flap edges
        for s, xc in ((-1, xh), (1, xd)):
            xa, xb = sorted((xc, xc - s * 0.16))
            a.rbox(f"Cleat{s}", (xa, YF + SKIN, zt0 - 0.12), (xb, YB - 0.1, zt0 + 0.005), "laminate_post", bev=0.015)
        # swing half door (kept, moving)
        dx0, dx1 = xh + 0.06, xd - 0.06
        a.rbox("Door", (dx0, YF, 0.12), (dx1, YF + 0.1, zt0 - 0.1), "laminate_post", bev=0.03, keep=True)
        a.rbox("DoorKick", (dx0 + 0.01, YF - 0.03, 0.14), (dx1 - 0.01, YF + 0.02, 0.55), "steel_dk", bev=0.015, keep=True)
        a.rbox("DoorBand", (dx0, YF - 0.025, 3.0), (dx1, YF + 0.02, 3.3), "post_blue", bev=0.012, keep=True)
        a.rbox("DoorPin", (dx0, YF - 0.012, 2.86), (dx1, YF + 0.02, 2.92), "post_red", bev=0.008, keep=True)
        a.rbox("DoorLatch", (dx0 + 0.15, YF + 0.09, 2.3), (dx0 + 0.3, YF + 0.22, 2.5), "steel", bev=0.02, keep=True)
        for k, z in enumerate((0.8, 2.6)):
            a.tube(f"DHinge{k}", (xd - 0.03, YF + 0.05, z - 0.18), (xd - 0.03, YF + 0.05, z + 0.18), 0.045, 0.045,
                   "steel", seg=8, cap_round=0.4)


def counter_screen(lib, name="PostCounterScreen8"):
    W, H = 8.0, 3.7
    hx = W / 2
    bays = 3
    bw = W / bays
    note = (f"Bandit screen for an 8 counter run: {W} x 0.9 x {H}, sits on the counter top (place the pivot at the "
            f"counter top, {TOP_Z} above the floor, on the counter line y = 0, same x as PostCounter8). Satin steel "
            "posts and rails, three glass windows (PostCounterScreen8_CleanGlass, one mesh) with a round speak-through "
            "grille at face height, and a pass-through slot (1.3 wide, 0.38 high) over a stainless deal tray that dips "
            "under the glass at the bottom of each window. Window number plates on the top rail.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        zg0, zslot = 0.1, 0.4
        glass = []
        for i in range(bays):
            cx = -hx + bw * (i + 0.5)
            xa, xb = cx - bw / 2 + 0.06, cx + bw / 2 - 0.06
            sx = 0.65
            glass.append(a.rbox(f"CleanGlass{i}", (xa, -0.03, zslot), (xb, 0.03, H - 0.12), "glass", bev=0.01,
                                keep=True))
            for s in (-1, 1):
                ga, gb = sorted((cx + s * sx, cx + s * (bw / 2 - 0.06)))
                glass.append(a.rbox(f"CleanGlassL{i}{s}", (ga, -0.03, zg0), (gb, 0.03, zslot + 0.02), "glass",
                                    bev=0.01, keep=True))
                # bottom channel under the glass beside the slot
                a.rbox(f"Shoe{i}{s}", (ga - 0.02 if s > 0 else ga, -0.07, 0.0),
                       (gb if s > 0 else gb + 0.02, 0.07, zg0 + 0.05), "steel", bev=0.015)
            # slot frame: header bar over the slot + side jambs
            a.rbox(f"SlotHead{i}", (cx - sx - 0.04, -0.07, zslot - 0.03), (cx + sx + 0.04, 0.07, zslot + 0.06),
                   "steel", bev=0.015)
            for s in (-1, 1):
                a.rbox(f"SlotJamb{i}{s}", (cx + s * sx - 0.04, -0.07, 0.0), (cx + s * sx + 0.04, 0.07, zslot),
                       "steel", bev=0.012)
            # deal tray: shallow stainless dish passing under the glass
            a.rbox(f"Tray{i}", (cx - 0.63, -0.45, 0.0), (cx + 0.63, 0.45, 0.035), "steel", bev=0.012)
            for s in (-1, 1):
                a.rbox(f"TrayLip{i}{s}", (cx - 0.6, s * 0.45 - 0.03, 0.0), (cx + 0.6, s * 0.45 + 0.03, 0.08),
                       "steel", bev=0.012)
            # speak-through grille: perforated steel disc set into the glass
            z = 1.55
            disc(a, f"Grille{i}", 0.26, -0.05, 0.05, "steel", loc=(cx, 0, z), rot=(R(90), 0, 0), seg=20, ch=0.015)
            for k, rr in enumerate((0.18, 0.11)):
                ring(a, f"GrilleRing{i}{k}", rr, 0.014, "steel_dk", (cx, -0.05, z), (R(90), 0, 0), seg=12, k=4)
            disc(a, f"GrilleHub{i}", 0.04, -0.07, 0.0, "steel_dk", loc=(cx, 0, z), rot=(R(90), 0, 0), seg=8)
            # window number plate (a single raised numeral bar per window count)
            a.rbox(f"NumPlate{i}", (cx - 0.28, -0.14, H - 0.1), (cx + 0.28, -0.08, H + 0.24), "post_blue", bev=0.02)
            for k in range(i + 1):
                xk = cx + (k - i / 2) * 0.12
                a.rbox(f"Num{i}{k}", (xk - 0.03, -0.16, H - 0.04), (xk + 0.03, -0.13, H + 0.18), "post_white",
                       bev=0.008)
        join_parts(a, glass)
        glass[0].name = glass[0].data.name = f"{name}_CleanGlass"
        for i in range(bays + 1):   # posts
            x = -hx + bw * i
            xa, xb = max(-hx, x - 0.08), min(hx, x + 0.08)
            a.rbox(f"Post{i}", (xa, -0.1, 0.0), (xb, 0.1, H), "steel", bev=0.025, seg=2)
            a.rbox(f"PostFoot{i}", (xa - (0.04 if i == 0 else 0), -0.18, 0.0),
                   (xb + (0.04 if i == bays else 0), 0.18, 0.06), "steel_dk", bev=0.015)
        a.rbox("TopRail", (-hx, -0.1, H - 0.14), (hx, 0.1, H), "steel", bev=0.025, seg=2)


# ================================================================== counter equipment
def clerk_station(lib, name="PostClerkStation"):
    note = ("Counter-top clerk station, 4.2 x 2.2, place on the counter top (pivot at 3.7) with the counter's rotation: "
            "customer -Y, clerk +Y. POS monitor (PostClerkStation_CleanScreen faces the clerk, +Y) with keyboard, "
            "receipt printer, handheld barcode scanner in its cradle, and a customer card reader on a swivel stand "
            "facing -Y. The scale is the separate PostScaleCounter.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        # --- POS monitor (built facing -Y, turned to face the clerk)
        with moved(a, loc=(-1.0, 0.35, 0), rz=180):
            a.rbox("MonFoot", (-0.38, -0.32, 0.0), (0.38, 0.3, 0.06), "black", bev=0.025, seg=2)
            a.tube("MonNeck", (0, 0.16, 0.05), (0, 0.16, 0.78), 0.06, 0.05, "blk_metal", seg=10)
            a.rbox("MonMount", (-0.14, 0.04, 0.55), (0.14, 0.2, 0.9), "blk_metal", bev=0.02)
            base = (0, -0.02, 0.42)
            tilted(a, "MonBezel", base, (-0.78, -0.05, 0.0), (0.78, 0.07, 0.98), -10, "black", bev=0.03, seg=2)
            tilted(a, "CleanScreen", base, (-0.72, -0.07, 0.1), (0.72, -0.03, 0.92), -10, "screen", bev=0.008)
            tilted(a, "MonLed", base, (0.6, -0.065, 0.035), (0.66, -0.04, 0.065), -10, "display", bev=0.004)
        # keyboard on the clerk side
        with moved(a, loc=(-1.0, 0.95, 0.013), rz=180):
            tilted(a, "Kbd", (0, 0, 0), (-0.6, -0.18, 0.0), (0.6, 0.18, 0.06), 4, "black", bev=0.02)
            for r in range(3):
                tilted(a, f"KeyRow{r}", (0, 0, 0), (-0.55, -0.14 + r * 0.1, 0.05), (0.55, -0.08 + r * 0.1, 0.08), 4,
                       "plastic_g", bev=0.01)
        # --- receipt printer facing the clerk
        with moved(a, loc=(0.35, 0.6, 0), rz=180):
            a.rbox("PrnBody", (-0.3, -0.35, 0.0), (0.3, 0.35, 0.42), "panel_dk", bev=0.05, seg=2)
            a.rbox("PrnLid", (-0.28, -0.26, 0.4), (0.28, 0.33, 0.47), "black", bev=0.025)
            a.rbox("PrnSlot", (-0.22, -0.37, 0.36), (0.22, -0.3, 0.39), "black", bev=0.005)
            a.rbox("Receipt", (-0.18, -0.36, 0.37), (0.18, -0.33, 0.68), "paper_w", bev=0.004, rot=(R(-12), 0, 0))
            a.rbox("PrnBtn", (0.16, -0.37, 0.12), (0.24, -0.32, 0.2), "steel", bev=0.01)
        # --- handheld scanner in its cradle
        with moved(a, loc=(0.6, -0.25, 0), rz=150):
            a.rbox("Cradle", (-0.16, -0.25, 0.0), (0.16, 0.2, 0.1), "black", bev=0.03, seg=2)
            a.rbox("CradleCup", (-0.13, -0.05, 0.08), (0.13, 0.17, 0.3), "black", bev=0.03, rot=(R(-18), 0, 0))
            tilted(a, "ScanGrip", (0, 0.05, 0.12), (-0.07, -0.08, 0.0), (0.07, 0.08, 0.42), -18, "panel_dk", bev=0.035)
            tilted(a, "ScanHead", (0, 0.05, 0.12), (-0.11, -0.32, 0.36), (0.11, 0.1, 0.56), -18, "panel_dk",
                   bev=0.045, seg=2)
            tilted(a, "ScanWindow", (0, 0.05, 0.12), (-0.08, -0.335, 0.39), (0.08, -0.3, 0.53), -18, "post_red",
                   bev=0.01)
            tilted(a, "ScanTrigger", (0, 0.05, 0.12), (-0.035, -0.12, 0.26), (0.035, -0.07, 0.36), -18, "black",
                   bev=0.012)
        a.sweep("ScanCord", [(0.6, -0.05, 0.06), (0.85, 0.1, 0.035), (1.0, 0.45, 0.035), (0.65, 0.6, 0.15)], 0.022,
                "black", res=4)
        # --- customer card reader on a swivel stand, facing -Y
        with moved(a, loc=(1.55, -0.55, 0)):
            disc(a, "CrBase", 0.24, 0.0, 0.05, "blk_metal", seg=16)
            a.tube("CrStem", (0, 0, 0.04), (0, 0.04, 0.38), 0.045, 0.045, "blk_metal", seg=8)
            base = (0, -0.02, 0.32)
            tilted(a, "Reader", base, (-0.2, -0.08, 0.0), (0.2, 0.08, 0.6), -32, "black", bev=0.04, seg=2)
            tilted(a, "ReaderLcd", base, (-0.14, -0.1, 0.36), (0.14, -0.06, 0.53), -32, "display", bev=0.008)
            k = 0
            for r in range(4):
                for c in range(3):
                    x, z = -0.1 + c * 0.1, 0.07 + r * 0.065
                    tilted(a, f"CrKey{k}", base, (x - 0.035, -0.105, z), (x + 0.035, -0.06, z + 0.045), -32,
                           "steel", bev=0.006)
                    k += 1
            tilted(a, "CrSlot", base, (-0.12, -0.06, 0.585), (0.12, 0.06, 0.62), -32, "steel_dk", bev=0.006)


def scale_counter(lib, name="PostScaleCounter"):
    note = ("Digital postal scale built into the counter top: low black body (0.2) with a 1.2 x 1.2 stainless platter, "
            "and a post at the back carrying a double-sided display head (weight readout on both faces: customer -Y, "
            "clerk +Y). Place on the counter top (pivot at 3.7) with the counter's rotation.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Body", (-0.7, -0.75, 0.0), (0.7, 0.85, 0.2), "black", bev=0.04, seg=2)
        a.rbox("Platter", (-0.62, -0.68, 0.19), (0.62, 0.55, 0.24), "steel", bev=0.02)
        a.rbox("PlatterLip", (-0.6, -0.66, 0.235), (0.6, 0.53, 0.25), "steel_dk", bev=0.005)
        a.rbox("Buttons", (-0.5, 0.6, 0.19), (0.5, 0.8, 0.23), "panel_dk", bev=0.012)
        for k in range(4):
            x = -0.36 + k * 0.24
            a.rbox(f"Btn{k}", (x - 0.07, 0.65, 0.22), (x + 0.07, 0.75, 0.25), "post_blue" if k else "post_red",
                   bev=0.01)
        a.tube("Post", (0.45, 0.72, 0.18), (0.45, 0.72, 1.1), 0.05, 0.05, "steel", seg=10)
        a.rbox("Head", (0.12, 0.6, 1.05), (0.78, 0.84, 1.37), "black", bev=0.04, seg=2)
        for s in (-1, 1):
            y = 0.72 + s * 0.12
            a.rbox(f"Lcd{s}", (0.18, min(y, y + s * 0.02), 1.12), (0.72, max(y, y + s * 0.02), 1.3), "display",
                   bev=0.006)


def scale_floor(lib, name="PostScaleFloor"):
    note = ("Floor package scale 2.2 x 2.3 x 3.6: low steel platform (0.28) on rubber feet with a ribbed rubber mat, "
            "column at the back and a tilted display head with readout and keypad facing -Y.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        for sx in (-1, 1):
            for sy in (-1, 1):
                disc(a, f"Foot{sx}{sy}", 0.1, 0.0, 0.06, "rubber", loc=(sx * 0.85, sy * 0.75 - 0.2, 0), seg=10)
        a.rbox("Base", (-1.05, -1.1, 0.05), (1.05, 0.7, 0.24), "steel_dk", bev=0.05, seg=2)
        a.rbox("Platform", (-1.0, -1.05, 0.22), (1.0, 0.65, 0.28), "steel", bev=0.02)
        a.rbox("Mat", (-0.85, -0.9, 0.27), (0.85, 0.5, 0.3), "rubber", bev=0.01)
        for i in range(7):
            y = -0.8 + i * 0.2
            a.rbox(f"Rib{i}", (-0.8, y - 0.03, 0.29), (0.8, y + 0.03, 0.315), "rubber", bev=0.01)
        a.rbox("ColFoot", (-0.32, 0.6, 0.0), (0.32, 1.15, 0.3), "steel_dk", bev=0.04, seg=2)
        a.rbox("Column", (-0.14, 0.75, 0.25), (0.14, 1.0, 3.1), "steel", bev=0.04, seg=2)
        base = (0, 0.8, 3.0)
        tilted(a, "Head", base, (-0.55, -0.2, 0.0), (0.55, 0.12, 0.62), -25, "black", bev=0.05, seg=2)
        tilted(a, "Lcd", base, (-0.42, -0.22, 0.34), (0.42, -0.18, 0.54), -25, "display", bev=0.008)
        for k in range(4):
            x = -0.33 + k * 0.22
            tilted(a, f"Key{k}", base, (x - 0.08, -0.225, 0.1), (x + 0.08, -0.18, 0.24), -25,
                   "post_red" if k == 3 else "steel", bev=0.01)


def cash_drawer(lib, name="PostCashDrawer"):
    note = ("Clerk's stamp / cash drawer that hangs under the counter top: steel housing 1.8 x 1.7 x 0.45 (place its "
            "pivot 0.45 under the top's underside, i.e. at 3.11, with the counter's rotation). The drawer opens toward "
            "the clerk (+Y) and is shown pulled out 0.7: PostCashDrawer_Drawer (front + till tray) and its contents "
            "_DrawerBills, _DrawerStamps, _DrawerCoins, _DrawerLock, _DrawerPull move together along Y (closed = -0.7). Mounting flanges on top.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Housing", (-0.9, -0.85, 0.0), (0.9, 0.82, 0.45), "steel_dk", bev=0.03, seg=2)
        for s in (-1, 1):
            a.rbox(f"Flange{s}", (s * 0.9 - 0.12, -0.8, 0.43), (s * 0.9 + 0.12, 0.75, 0.45), "steel_dk", bev=0.006)
        op = 0.7
        y1 = 0.82 + op
        dr = [a.rbox("Drawer", (-0.84, y1 - 0.08, 0.04), (0.84, y1, 0.42), "panel_dk", bev=0.025, keep=True)]
        dr.append(a.rbox("DrawerTray", (-0.8, -0.7 + op, 0.06), (0.8, y1 - 0.06, 0.1), "panel_dk", bev=0.01,
                         keep=True))
        for s in (-1, 1):
            dr.append(a.rbox(f"DrawerSide{s}", (s * 0.8 - 0.03, -0.7 + op, 0.06), (s * 0.8 + 0.03, y1 - 0.06, 0.32),
                             "panel_dk", bev=0.01, keep=True))
        dr.append(a.rbox("DrawerBack", (-0.8, -0.7 + op, 0.06), (0.8, -0.64 + op, 0.32), "panel_dk", bev=0.01,
                         keep=True))
        for k in range(1, 5):   # bill compartments at the back half, coin cups at the front
            x = -0.8 + k * 0.32
            dr.append(a.rbox(f"DrawerDiv{k}", (x - 0.015, -0.64 + op, 0.09), (x + 0.015, 0.2 + op, 0.26), "panel_dk",
                             bev=0.005, keep=True))
        dr.append(a.rbox("DrawerCross", (-0.8, 0.2 + op, 0.09), (0.8, 0.23 + op, 0.22), "panel_dk", bev=0.005,
                         keep=True))
        join_parts(a, dr)
        bills = [a.rbox(f"DrawerBills{k}", (-0.78 + k * 0.32 + 0.03, -0.6 + op, 0.1),
                        (-0.78 + (k + 1) * 0.32 - 0.05, 0.16 + op, 0.16 + 0.02 * k), "c_green", bev=0.01, keep=True)
                 for k in range(3)]
        join_parts(a, bills)
        stamps = [a.rbox("DrawerStamps", (0.2, -0.6 + op, 0.1), (0.42, 0.16 + op, 0.2), "post_blue", bev=0.01,
                         keep=True)]
        stamps.append(a.rbox("DrawerStamps2", (0.5, -0.6 + op, 0.1), (0.76, 0.16 + op, 0.17), "post_blue",
                             bev=0.01, keep=True))
        join_parts(a, stamps)
        coins = []
        for k in range(5):
            x = -0.64 + k * 0.32
            coins.append(disc(a, f"DrawerCoins{k}", 0.09, 0.1, 0.16 - 0.01 * k, "steel", loc=(x, 0.42 + op, 0), seg=10,
                              keep=True))
        join_parts(a, coins)
        a.rbox("DrawerLock", (0.55, y1 - 0.02, 0.2), (0.7, y1 + 0.03, 0.32), "chrome", bev=0.015, keep=True)
        a.rbox("DrawerPull", (-0.4, y1 - 0.02, 0.12), (0.4, y1 + 0.04, 0.18), "blk_metal", bev=0.015, keep=True)
        for nm in ("Bills", "Stamps", "Coins"):
            for ob in a.parts:
                if ob.name.startswith(f"{name}_Drawer{nm}"):
                    ob.name = ob.data.name = f"{name}_Drawer{nm}"


def stamp_rack(lib, name="PostStampRack"):
    note = ("Counter-top rubber stamp rack 1.3 x 0.75: walnut two-step rack holding five wood-handled rubber stamps, "
            "a black self-inking date stamp beside it and an open ink pad tin. Place on the counter top.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Base", (-0.65, -0.38, 0.0), (0.25, 0.32, 0.06), "walnut", bev=0.02)
        a.rbox("Step1", (-0.62, -0.08, 0.05), (0.22, 0.3, 0.2), "walnut", bev=0.02)
        handle = smooth_profile([(0, 0.0), (0.05, 0.0), (0.035, 0.05), (0.03, 0.16), (0.06, 0.22), (0.055, 0.26),
                                 (0, 0.28)], 1)
        for k in range(5):
            row = k // 3
            x = -0.5 + (k % 3) * 0.28 + row * 0.14
            y, z = (0.1, 0.2) if row == 0 else (-0.24, 0.06)
            a.rbox(f"Rubber{k}", (x - 0.1, y - 0.06, z), (x + 0.1, y + 0.06, z + 0.03), "black", bev=0.008)
            a.rbox(f"Mount{k}", (x - 0.1, y - 0.06, z + 0.025), (x + 0.1, y + 0.06, z + 0.07), "oak", bev=0.012)
            a.lathe(f"Handle{k}", [(r, zz + z + 0.065) for r, zz in handle], "wood_dk", seg=8)
        # self-inking dater
        x0 = 0.45
        a.rbox("DaterBase", (x0 - 0.14, -0.3, 0.0), (x0 + 0.14, -0.08, 0.04), "black", bev=0.01)
        for s in (-1, 1):
            a.rbox(f"DaterFrame{s}", (x0 + s * 0.13 - 0.02, -0.29, 0.03), (x0 + s * 0.13 + 0.02, -0.09, 0.3), "black",
                   bev=0.008)
        a.rbox("DaterBand", (x0 - 0.11, -0.27, 0.1), (x0 + 0.11, -0.11, 0.2), "post_blue", bev=0.015)
        a.rbox("DaterTop", (x0 - 0.15, -0.31, 0.28), (x0 + 0.15, -0.07, 0.36), "black", bev=0.025)
        # ink pad tin, lid open
        a.rbox("PadTin", (x0 - 0.2, 0.0, 0.0), (x0 + 0.2, 0.3, 0.05), "steel", bev=0.01)
        a.rbox("Pad", (x0 - 0.17, 0.03, 0.04), (x0 + 0.17, 0.27, 0.055), "post_blue_dk", bev=0.006)
        a.rbox("PadLid", (x0 - 0.2, 0.29, 0.03), (x0 + 0.2, 0.32, 0.33), "steel", bev=0.01, rot=(R(-12), 0, 0))


# ================================================================== queue
def stanchion(lib, name="PostStanchion"):
    note = ("Queue stanchion 0.95 dia x 3.3: black weighted base, satin steel post, black belt cassette with a blue "
            "cap. Belt slot faces +X with a stub of blue belt and the clip; the receiver slot is on -X. Use "
            "PostStanchionBelt for the stretched belt: its pivot goes 3.05 above the floor between two posts.")
    with lib.asset(name, category=CAT, collision="Hull", notes=note) as a:
        a.lathe("Pad", [(0, 0), (0.46, 0), (0.46, 0.03), (0, 0.03)], "rubber", seg=20)
        a.lathe("Base", smooth_profile([(0, 0.02), (0.48, 0.02), (0.48, 0.05), (0.42, 0.1), (0.2, 0.14),
                                        (0.1, 0.17), (0.08, 0.22), (0, 0.22)], 2), "blk_metal", seg=20)
        a.tube("Post", (0, 0, 0.18), (0, 0, 2.92), 0.06, 0.06, "steel", seg=12)
        a.lathe("Cassette", [(0, 2.88), (0.13, 2.88), (0.14, 2.9), (0.14, 3.22), (0.13, 3.24), (0, 3.24)], "black",
                seg=16)
        a.lathe("Cap", smooth_profile([(0, 3.22), (0.145, 3.22), (0.14, 3.26), (0.09, 3.3), (0, 3.31)], 1), "post_blue",
                seg=16)
        a.rbox("BeltStub", (0.11, -0.01, 3.05), (0.2, 0.01, 3.2), "post_blue", bev=0.004)
        a.rbox("Clip", (0.18, -0.04, 3.03), (0.28, 0.04, 3.22), "black", bev=0.015)
        a.rbox("Receiver", (-0.2, -0.05, 3.02), (-0.11, 0.05, 3.23), "steel_dk", bev=0.015)
        a.rbox("RecvSlot", (-0.205, -0.012, 3.04), (-0.18, 0.012, 3.21), "black", bev=0.003)


def stanchion_belt(lib, name="PostStanchionBelt"):
    note = ("Retractable queue belt, 6.0 span along X (blue webbing 0.16 tall, thin white edge lines) with the black "
            "end clip at +X. Place its pivot 3.05 above the floor between two PostStanchion posts 6.4 apart (centre to "
            "centre), along the line between them. To span posts D apart: set PostStanchionBelt_Belt.Size.X = D - 0.4 "
            "and move the clip so it ends at the far post. Non-colliding.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Belt", (0.0, -0.01, 0.02), (6.0, 0.01, 0.18), "post_blue", bev=0.004, keep=True)
        for z in (0.04, 0.155):
            a.rbox(f"Edge{z}", (0.0, -0.014, z - 0.006), (5.97, 0.014, z + 0.006), "post_white", bev=0.002)
        a.rbox("Clip", (5.95, -0.04, 0.0), (6.2, 0.04, 0.2), "black", bev=0.015)
        a.rbox("ClipTongue", (6.15, -0.012, 0.03), (6.22, 0.012, 0.17), "steel", bev=0.004)
        no_collide(a)


def sign_wait(lib, name="PostSignWaitHere"):
    note = ("Pedestal sign 'please wait here for the next available clerk' (lettering as raised bars): round black "
            "base, steel post, 1.7 x 1.1 white sign in a steel frame with a blue header and red underline, both "
            "faces. Top 4.6.")
    with lib.asset(name, category=CAT, collision="Hull", notes=note) as a:
        a.lathe("Base", smooth_profile([(0, 0), (0.5, 0), (0.5, 0.05), (0.42, 0.1), (0.15, 0.14), (0.08, 0.18),
                                        (0, 0.18)], 2), "blk_metal", seg=20)
        a.tube("Post", (0, 0, 0.15), (0, 0, 3.6), 0.055, 0.055, "steel", seg=12)
        a.rbox("Frame", (-0.9, -0.06, 3.45), (0.9, 0.06, 4.6), "steel", bev=0.03, seg=2)
        for s in (-1, 1):
            with moved(a, rz=0 if s < 0 else 180):
                yf = -0.07
                a.rbox(f"Face{s}", (-0.84, yf, 3.51), (0.84, yf + 0.03, 4.54), "post_white", bev=0.01)
                a.rbox(f"Head{s}", (-0.84, yf - 0.01, 4.24), (0.84, yf + 0.02, 4.54), "post_blue", bev=0.01)
                text_line(a, f"HeadTxt{s}", 0, yf - 0.01, 4.39, (0.5, 0.42), 0.1, "post_white", depth=0.015)
                text_line(a, f"L1{s}", 0, yf, 4.05, (0.32, 0.5, 0.18, 0.28), 0.075, "post_blue_dk", depth=0.015)
                text_line(a, f"L2{s}", 0, yf, 3.86, (0.4, 0.62, 0.38), 0.075, "post_blue_dk", depth=0.015)
                a.rbox(f"Under{s}", (-0.6, yf - 0.012, 3.66), (0.6, yf + 0.01, 3.7), "post_red", bev=0.006)


def decal_wait(lib, name="PostDecalWaitHere"):
    note = ("Floor decal 'wait here' 3.0 x 1.4 x 0.03: blue rounded plate with a white border, two white footprints and "
            "a line of raised lettering bars. Toes point +Y: give it the counter's rotation so customers face the counter. Lies on the floor; non-colliding.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Border", (-1.5, -0.7, 0.0), (1.5, 0.7, 0.015), "post_white", bev=0.006)
        a.rbox("Plate", (-1.42, -0.62, 0.006), (1.42, 0.62, 0.025), "post_blue", bev=0.006)
        for s in (-1, 1):
            x = s * 0.32
            for part, (r_x, r_y, y) in (("Fore", (0.14, 0.2, -0.04)), ("Heel", (0.11, 0.13, -0.34))):
                ob = disc(a, f"{part}{s}", 1.0, 0.015, 0.03, "post_white", loc=(x, y, 0), seg=16, ch=0)
                ob.scale = (r_x, r_y, 1.0)
            for k in range(4):
                tx = x - s * (1.5 - k) * 0.07
                r = 0.045 if k == 0 else 0.03
                disc(a, f"Toe{s}{k}", r, 0.015, 0.03, "post_white", loc=(tx, 0.22 - k * 0.025, 0), seg=8, ch=0)
        for k, w in enumerate((0.36, 0.44)):   # lettering bars lying flat, either side of the feet
            x = (-0.95 if k == 0 else 0.95)
            a.rbox(f"Word{k}", (x - w / 2, -0.07, 0.015), (x + w / 2, 0.07, 0.032), "post_white", bev=0.005)
        a.rbox("Arrow", (-0.12, 0.32, 0.015), (0.12, 0.5, 0.032), "post_white", bev=0.005)
        no_collide(a)


# ================================================================== writing / forms
def pen_chain_parts(a, tag, x, y, z, rz=0):
    """Pen holder (screwed to a face at y, holder centre at x, z), bead chain and pen lying on the surface z = zs
    below. Built for a holder on a -Y facing edge: pen lies toward -Y."""
    with moved(a, loc=(x, y, z), rz=rz):
        disc(a, f"PcHolder{tag}", 0.07, -0.03, 0.03, "steel", rot=(R(90), 0, 0), seg=12)
        ring(a, f"PcEye{tag}", 0.035, 0.01, "steel", (0, -0.04, -0.04), (0, R(90), 0), seg=8, k=4)
        a.sweep(f"PcChain{tag}", [(0, -0.04, -0.075), (0.05, -0.18, -0.1), (0.12, -0.38, -0.08), (0.16, -0.46, -0.05)],
                0.01, "steel", res=4)
        # pen lying on the surface: z of the holder centre is 0.08 above it
        p0, p1 = Vector((0.16, -0.48, -0.045)), Vector((0.35, -0.95, -0.045))
        a.tube(f"PcPen{tag}", p0, p1, 0.035, 0.03, "post_blue", seg=8, cap_round=0.4)
        a.tube(f"PcTip{tag}", p1 - (p1 - p0).normalized() * 0.02, p1 + (p1 - p0).normalized() * 0.07, 0.024, 0.008,
               "chrome", seg=8)
        a.rbox(f"PcClip{tag}", (0.205, -0.7, -0.02), (0.235, -0.55, -0.005), "chrome", bev=0.004, rot=(0, 0, R(22)))


def pen_chain(lib, name="PostPenChain"):
    note = ("Ballpoint pen on a bead chain, 0.5 x 1.0 x 0.15: round steel holder plate (stick it to the edge of a "
            "counter, back face at the pivot's +Y), chain looping down to the blue pen lying on the surface. Pivot = "
            "bottom of the pen (surface level); holder centre 0.08 above it. Non-colliding.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        pen_chain_parts(a, "", 0.0, 0.03, 0.08)
        no_collide(a)


def writing_table(lib, name="PostWritingTable"):
    W, D, H = 6.0, 2.8, 3.8
    note = (f"Customer writing table / standing desk {W} x {D} x {H + 0.55:.2f}, two-sided island: laminate top with a "
            "blue bullnose edge both sides, a raised centre spine with form trays and a pen on a bead chain on each "
            "side, laminate end pedestals on stainless kick plates, steel foot rails.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        hx, hy = W / 2, D / 2
        zt0 = H - 0.12
        for s in (-1, 1):
            x = s * (hx - 0.45)
            a.rbox(f"Ped{s}", (x - 0.12, -hy + 0.45, 0.0), (x + 0.12, hy - 0.45, zt0 + 0.01), "laminate_post", bev=0.03,
                   seg=2)
            a.rbox(f"PedKick{s}", (x - 0.14, -hy + 0.43, 0.0), (x + 0.14, hy - 0.43, 0.4), "steel_dk", bev=0.02)
        a.rbox("Modesty", (-hx + 0.55, -0.08, 0.9), (hx - 0.55, 0.08, zt0 + 0.01), "laminate_post", bev=0.02)
        a.rbox("ModBand", (-hx + 0.55, -0.1, zt0 - 0.35), (hx - 0.55, 0.1, zt0 - 0.15), "post_blue", bev=0.01)
        for s in (-1, 1):
            a.tube(f"FootRail{s}", (-hx + 0.55, s * 0.5, 0.7), (hx - 0.55, s * 0.5, 0.7), 0.05, 0.05, "steel", seg=10)
            for sx in (-1, 1):
                a.tube(f"RailLeg{s}{sx}", (sx * (hx - 0.6), s * 0.5, 0.7), (sx * (hx - 0.6), s * 0.08, 1.2), 0.035,
                       0.035, "steel", seg=8)
        a.rbox("Top", (-hx, -hy + 0.02, zt0), (hx, hy - 0.02, H), "laminate_post", bev=0.02)
        rr = 0.068
        for s in (-1, 1):
            a.tube(f"Nose{s}", (-hx, s * (hy - 0.02), zt0 + 0.06), (hx, s * (hy - 0.02), zt0 + 0.06), rr, rr,
                   "post_blue_dk", seg=10)
        # centre spine with form trays
        a.rbox("Spine", (-hx + 0.3, -0.22, H - 0.01), (hx - 0.3, 0.22, H + 0.4), "laminate_post", bev=0.03, seg=2)
        a.rbox("SpineCap", (-hx + 0.28, -0.25, H + 0.38), (hx - 0.28, 0.25, H + 0.45), "post_blue_dk", bev=0.02)
        forms = ("paper_w", "manila", "paper_w")
        for s in (-1, 1):
            for k, x in enumerate((-1.6, 0.0, 1.6)):
                with moved(a, loc=(x, 0, H), rz=0 if s < 0 else 180):
                    a.rbox(f"Tray{s}{k}", (-0.5, -0.5, 0.0), (0.5, -0.2, 0.06), "steel_dk", bev=0.012)
                    a.rbox(f"TrayLip{s}{k}", (-0.5, -0.5, 0.0), (0.5, -0.46, 0.12), "steel_dk", bev=0.012)
                    a.rbox(f"Forms{s}{k}", (-0.4, -0.44, 0.05), (0.4, -0.21, 0.1 + 0.02 * k), forms[k], bev=0.004)
            with moved(a, rz=0 if s < 0 else 180):
                pen_chain_parts(a, f"{s}", 2.4, -0.22, H + 0.08)


def pocket(a, tag, cx, z0, w, h, depth, form_sw, head_sw, yface=0.0, tilt=8):
    """Clear acrylic literature pocket on a board face at yface (pockets stand out toward -Y), with a stack of forms.
    Returns the glass part (callers join them into one CleanPockets mesh)."""
    hd = depth
    a.rbox(f"PkFloor{tag}", (cx - w / 2, yface - hd, z0), (cx + w / 2, yface, z0 + 0.04), "steel", bev=0.01)
    a.rbox(f"PkLabel{tag}", (cx - w * 0.3, yface - hd - 0.035, z0 + 0.01), (cx + w * 0.3, yface - hd + 0.01, z0 + 0.13),
           head_sw, bev=0.008)
    g = a.rbox(f"CleanPk{tag}", (cx - w / 2, yface - hd - 0.01, z0), (cx + w / 2, yface - hd + 0.02, z0 + h * 0.55),
               "glass", bev=0.008, keep=True)
    for s in (-1, 1):
        a.rbox(f"PkSide{tag}{s}", (cx + s * w / 2 - 0.015, yface - hd, z0), (cx + s * w / 2 + 0.015, yface,
                                                                              z0 + h * 0.55), "steel", bev=0.005)
    # forms: leaning back against the board, poking above the front
    fh = h * 0.85
    base = (cx, yface - hd * 0.6, z0 + 0.035)
    fw = w / 2 - 0.06
    tilted(a, f"PkForms{tag}", base, (-fw, -0.035, 0.0), (fw, 0.035, fh), -tilt, form_sw, bev=0.006)
    if head_sw:
        tilted(a, f"PkFormHd{tag}", base, (-fw, -0.042, fh * 0.82), (fw, -0.02, fh * 0.95), -tilt, head_sw,
               bev=0.004)
    return g


def forms_rack(lib, name="PostFormsRack"):
    note = ("Wall-mounted forms rack 3.6 x 0.42 x 3.9 (wall pivot, back centre; hang its bottom ~2.2 above the floor): "
            "white board in a steel frame, 3 x 3 clear acrylic pockets (PostFormsRack_CleanPockets, one mesh) of forms "
            "(customs, change of address, certified mail... colour-coded header bands), blue header plate.")
    with lib.asset(name, category=CAT, collision="Box", pivot="wall", notes=note) as a:
        W, H = 3.6, 3.9
        a.rbox("Board", (-W / 2, -0.08, 0.0), (W / 2, 0.0, H), "post_white", bev=0.02)
        for (xa, za, xb, zb) in ((-W / 2, 0, W / 2, 0.08), (-W / 2, 0, -W / 2 + 0.08, H - 0.5),
                                 (W / 2 - 0.08, 0, W / 2, H - 0.5)):
            a.rbox(f"Fr{xa}{za}{xb}", (xa, -0.12, za), (xb, 0.0, zb), "steel", bev=0.02)
        plate_sign(a, "Header", 0.0, -0.14, H - 0.52, W, 0.52, [(0.9, 0.55, 0.7)], base="post_blue", ink="post_white")
        heads = ("post_blue", "post_red", "c_green")
        forms = ("paper_w", "manila", "paper_w")
        g = []
        for r in range(3):
            for c in range(3):
                cx = -W / 2 + 0.2 + (W - 0.4) * (c + 0.5) / 3
                z0 = 0.2 + r * 1.07
                g.append(pocket(a, f"{r}{c}", cx, z0, 0.96, 0.95, 0.24, forms[(r + c) % 3], heads[(r * 2 + c) % 3],
                                yface=-0.08))
        join_parts(a, g)
        g[0].name = g[0].data.name = f"{name}_CleanPockets"


def forms_kiosk(lib, name="PostFormsKiosk"):
    note = ("Free-standing two-sided forms kiosk 2.6 x 1.2 x 6.0: steel base and posts, white boards, 3 x 2 clear "
            "pockets of forms per side (PostFormsKiosk_CleanPockets), blue header plate with lettering bars both sides.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Base", (-1.3, -0.6, 0.0), (1.3, 0.6, 0.18), "steel_dk", bev=0.04, seg=2)
        a.rbox("Plinth", (-1.15, -0.15, 0.15), (1.15, 0.15, 0.7), "post_blue_dk", bev=0.03)
        for s in (-1, 1):
            a.rbox(f"Post{s}", (s * 1.2 - 0.08, -0.12, 0.15), (s * 1.2 + 0.08, 0.12, 6.0), "steel", bev=0.03, seg=2)
        a.rbox("Core", (-1.12, -0.09, 0.68), (1.12, 0.09, 5.2), "post_white", bev=0.02)
        g = []
        heads = ("post_blue", "post_red", "c_green")
        for side in (0, 180):
            with moved(a, rz=side):
                for r in range(3):
                    for c in range(2):
                        cx = -0.55 + c * 1.1
                        g.append(pocket(a, f"{side}{r}{c}", cx, 0.95 + r * 1.4, 1.0, 1.2, 0.26, ("paper_w", "manila")
                                        [(r + c) % 2], heads[(r + c + side // 180) % 3], yface=-0.09))
                plate_sign(a, f"Header{side}", 0.0, -0.17, 5.2, 2.32, 0.7, [(0.7, 0.6)], base="post_blue",
                           ink="post_white", t=0.08)
        a.rbox("Cap", (-1.3, -0.2, 5.92), (1.3, 0.2, 6.02), "steel", bev=0.02)
        join_parts(a, g)
        g[0].name = g[0].data.name = f"{name}_CleanPockets"


# ================================================================== machines
def self_kiosk(lib, name="PostSelfKiosk"):
    note = ("Self-service kiosk 'weigh and pay' 3.3 x 1.9 x 6.2: white cabinet with blue bands, a built-in stainless "
            "scale platter on the right of the 3.4 counter (PostSelfKiosk_ScalePlatter, kept for weight triggers), a "
            "tilted touchscreen tower on the left (PostSelfKiosk_CleanScreen), card reader with keypad, label printer "
            "slot with a label sticking out, receipt slot, header plate with lettering bars.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Plinth", (-1.55, -0.8, 0.0), (1.55, 0.8, 0.3), "black", bev=0.03)
        a.rbox("Body", (-1.65, -0.95, 0.28), (1.65, 0.95, 3.3), "post_white", bev=0.06, seg=2)
        a.rbox("Band", (-1.66, -0.97, 2.6), (1.66, 0.97, 2.85), "post_blue", bev=0.015)
        a.rbox("Pin", (-1.66, -0.965, 2.5), (1.66, 0.965, 2.55), "post_red", bev=0.008)
        a.rbox("Kick", (-1.66, -0.97, 0.3), (1.66, -0.9, 0.6), "steel", bev=0.015)
        a.rbox("Top", (-1.7, -1.0, 3.28), (1.7, 1.0, 3.42), "laminate_post", bev=0.03)
        # scale on the right
        a.rbox("ScaleRim", (0.05, -0.8, 3.38), (1.55, 0.6, 3.46), "steel_dk", bev=0.02)
        a.rbox("ScalePlatter", (0.12, -0.73, 3.44), (1.48, 0.53, 3.5), "steel", bev=0.015, keep=True)
        # screen tower on the left
        a.rbox("Tower", (-1.6, 0.0, 3.4), (-0.05, 0.9, 6.0), "post_white", bev=0.06, seg=2)
        a.rbox("TowerBand", (-1.62, -0.02, 5.4), (-0.03, 0.92, 5.6), "post_blue", bev=0.012)
        base = (-0.82, 0.05, 3.7)
        tilted(a, "Bezel", base, (-0.72, -0.1, 0.0), (0.72, 0.1, 1.5), -14, "black", bev=0.04, seg=2)
        tilted(a, "CleanScreen", base, (-0.64, -0.12, 0.1), (0.64, -0.08, 1.4), -14, "screen", bev=0.008)
        # card reader / keypad on the ledge in front of the tower
        a.rbox("Ledge", (-1.55, -0.9, 3.4), (-0.1, 0.05, 3.62), "post_white", bev=0.04, seg=2)
        tilted(a, "Reader", (-0.45, -0.55, 3.6), (-0.25, -0.2, 0.0), (0.25, 0.2, 0.12), 8, "black", bev=0.03)
        for r in range(3):
            for c in range(3):
                x, y = -0.6 + c * 0.1, -0.68 + r * 0.08
                tilted(a, f"Key{r}{c}", (0, 0, 3.6), (x - 0.035, y - 0.028, 0.0), (x + 0.035, y + 0.028, 0.15), 8,
                       "steel", bev=0.006)
        a.rbox("CardSlot", (-0.3, -0.75, 3.7), (-0.15, -0.5, 3.74), "steel_dk", bev=0.008)
        # label printer slot + receipt slot on the cabinet front
        a.rbox("LabelBezel", (-1.3, -1.0, 2.05), (-0.2, -0.93, 2.35), "black", bev=0.02)
        a.rbox("LabelSlot", (-1.2, -1.02, 2.16), (-0.3, -0.98, 2.22), "panel_dk", bev=0.005)
        a.rbox("Label", (-1.0, -1.12, 2.17), (-0.5, -0.98, 2.19), "paper_w", bev=0.003, rot=(R(-20), 0, 0))
        a.rbox("RcptBezel", (0.3, -1.0, 2.05), (0.9, -0.93, 2.35), "black", bev=0.02)
        a.rbox("RcptSlot", (0.4, -1.02, 2.16), (0.8, -0.98, 2.22), "panel_dk", bev=0.005)
        for k in range(2):   # little arrow plates under the slots
            x = -0.75 if k == 0 else 0.6
            a.rbox(f"Arrow{k}", (x - 0.1, -0.985, 1.82), (x + 0.1, -0.94, 1.96), "post_blue", bev=0.01)
        plate_sign(a, "Header", -0.82, -0.04, 5.92, 1.7, 0.55, [(0.45, 0.35, 0.4)], base="post_blue", ink="post_white")


def stamp_vending(lib, name="PostStampVending"):
    note = ("Stamp vending machine 3.2 x 2.3 x 6.5: stainless cabinet with a blue header (lettering bars), a glass "
            "product window (PostStampVending_CleanGlass) showing three rows of stamp booklets and rolls in "
            "numbered slots, control panel with readout, keypad, coin slot, bill acceptor, card reader and a coin "
            "return cup. Dispensing bin flap PostStampVending_Flap (moving): hinge along X at z = 1.75, y = -1.18 "
            "(pivot space), pushes in up to 60 deg.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Plinth", (-1.5, -1.0, 0.0), (1.5, 1.05, 0.35), "black", bev=0.03)
        a.rbox("Body", (-1.6, -1.1, 0.33), (1.6, 1.15, 6.1), "steel", bev=0.06, seg=2)
        a.rbox("Header", (-1.62, -1.14, 5.5), (1.62, 1.17, 6.5), "post_blue", bev=0.06, seg=2)
        a.rbox("HeadStripe", (-1.63, -1.15, 5.42), (1.63, 1.18, 5.5), "post_red", bev=0.015)
        text_line(a, "HeadTxt", -0.2, -1.14, 6.05, (0.95, 0.85), 0.24, "post_white")
        a.rbox("HeadWhite", (0.95, -1.17, 5.65), (1.45, -1.1, 6.35), "post_white", bev=0.03)
        a.rbox("HeadStamp", (1.05, -1.19, 5.75), (1.35, -1.15, 6.25), "post_red", bev=0.015)
        # window
        wx0, wx1, wz0, wz1 = -1.4, 0.55, 2.2, 5.25
        # window: a deep bezel standing proud of the cabinet, dark back, product trays, glass at the front
        for (xa, za, xb, zb) in ((wx0 - 0.1, wz0 - 0.1, wx1 + 0.1, wz0), (wx0 - 0.1, wz1, wx1 + 0.1, wz1 + 0.1),
                                 (wx0 - 0.1, wz0, wx0, wz1), (wx1, wz0, wx1 + 0.1, wz1)):
            a.rbox(f"WinFrame{xa}{za}", (xa, -1.34, za), (xb, -1.08, zb), "steel_dk", bev=0.025)
        a.rbox("WinBack", (wx0, -1.13, wz0), (wx1, -1.09, wz1), "panel_dk", bev=0.01)
        a.rbox("CleanGlass", (wx0 - 0.02, -1.31, wz0 - 0.02), (wx1 + 0.02, -1.28, wz1 + 0.02), "glass", bev=0.008)
        prods = ("post_blue", "post_red", "paper_w", "manila")
        for r in range(3):
            z = wz0 + 0.15 + r * 1.0
            a.rbox(f"Tray{r}", (wx0 - 0.02, -1.27, z - 0.05), (wx1 + 0.02, -1.11, z), "steel", bev=0.01)
            for c in range(4):
                x = wx0 + 0.27 + c * 0.47
                sw = prods[(r + c) % 4]
                a.rbox(f"Prod{r}{c}", (x - 0.17, -1.2, z - 0.01), (x + 0.17, -1.12, z + 0.62), sw, bev=0.015)
                a.rbox(f"ProdEdge{r}{c}", (x - 0.13, -1.215, z + 0.42), (x + 0.13, -1.19, z + 0.52),
                       "post_white" if sw != "paper_w" else "post_blue", bev=0.006)
                a.rbox(f"PriceTag{r}{c}", (x - 0.12, -1.28, z - 0.13), (x + 0.12, -1.25, z - 0.02), "paper_w",
                       bev=0.005)
        # control panel
        cx = 1.1
        a.rbox("Panel", (cx - 0.38, -1.15, 2.2), (cx + 0.38, -1.08, 5.25), "panel_dk", bev=0.03)
        a.rbox("Readout", (cx - 0.28, -1.17, 4.6), (cx + 0.28, -1.13, 5.0), "display", bev=0.01)
        for r in range(4):
            for c in range(3):
                x, z = cx - 0.2 + c * 0.2, 3.65 + r * 0.22
                a.rbox(f"Key{r}{c}", (x - 0.07, -1.18, z - 0.07), (x + 0.07, -1.13, z + 0.07), "steel", bev=0.015)
        a.rbox("CoinBezel", (cx - 0.15, -1.18, 3.2), (cx + 0.15, -1.12, 3.45), "chrome", bev=0.02)
        a.rbox("CoinSlot", (cx - 0.02, -1.19, 3.25), (cx + 0.02, -1.16, 3.4), "black", bev=0.004)
        a.rbox("BillBezel", (cx - 0.3, -1.2, 2.7), (cx + 0.3, -1.12, 2.98), "black", bev=0.02)
        a.rbox("BillSlot", (cx - 0.22, -1.21, 2.82), (cx + 0.22, -1.18, 2.86), "panel_dk", bev=0.004)
        a.rbox("BillLed", (cx - 0.26, -1.205, 2.73), (cx + 0.26, -1.185, 2.76), "c_green", bev=0.004)
        a.rbox("CardSlot", (cx - 0.2, -1.18, 2.32), (cx + 0.2, -1.12, 2.5), "chrome", bev=0.015)
        a.rbox("ReturnCup", (cx - 0.22, -1.22, 1.15), (cx + 0.22, -1.1, 1.55), "steel_dk", bev=0.03)
        a.rbox("ReturnHole", (cx - 0.15, -1.23, 1.22), (cx + 0.15, -1.18, 1.42), "black", bev=0.02)
        # dispensing bin + flap
        a.rbox("BinFrame", (wx0 - 0.05, -1.16, 1.0), (wx1 + 0.05, -1.08, 1.85), "steel_dk", bev=0.025)
        a.rbox("BinHole", (wx0 + 0.05, -1.17, 1.1), (wx1 - 0.05, -1.12, 1.75), "black", bev=0.01)
        a.rbox("Flap", (wx0 + 0.08, -1.2, 1.12), (wx1 - 0.08, -1.17, 1.74), "glass", bev=0.008, keep=True)
        a.rbox("FlapPull", (wx0 + 0.6, -1.24, 1.15), (wx1 - 0.6, -1.19, 1.22), "steel", bev=0.01, keep=True)
        a.rbox("Vent", (-1.4, -1.13, 0.5), (1.4, -1.09, 0.8), "steel_dk", bev=0.02)
        for k in range(6):
            x = -1.2 + k * 0.48
            a.rbox(f"Slat{k}", (x - 0.18, -1.15, 0.58), (x + 0.18, -1.12, 0.72), "black", bev=0.008)


# ================================================================== retail
def flat_box(a, tag, cx, cy, z0, w, d, h, rot_z=0.0):
    """Flat-rate style shipping box standing upright: white with a blue band and a red stripe."""
    with moved(a, loc=(cx, cy, z0), rz=rot_z):
        a.rbox(f"Bx{tag}", (-w / 2, -d / 2, 0.0), (w / 2, d / 2, h), "post_white", bev=0.015)
        a.rbox(f"BxBand{tag}", (-w / 2 - 0.006, -d / 2 - 0.006, h * 0.62), (w / 2 + 0.006, d / 2 + 0.006, h * 0.82),
               "post_blue", bev=0.006)
        a.rbox(f"BxStripe{tag}", (-w / 2 - 0.008, -d / 2 - 0.008, h * 0.56), (w / 2 + 0.008, d / 2 + 0.008, h * 0.6),
               "post_red", bev=0.004)


def box_display(lib, name="PostBoxDisplay"):
    note = ("Envelope and box display rack 4.0 x 2.2 x 5.6: steel frame with three stepped shelves of flat-rate style "
            "boxes (white, blue band, red stripe) in three sizes on the left, slanted pockets of padded mailers, "
            "white envelopes and kraft envelopes on the right, blue header plate with lettering bars.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * 1.95, sy * 1.0
                a.rbox(f"Up{sx}{sy}", (x - 0.05, y - 0.05, 0.0), (x + 0.05, y + 0.05, 4.6 if sy > 0 else 1.0),
                       "steel_dk", bev=0.015)
        a.rbox("Back", (-1.95, 0.9, 0.3), (1.95, 0.96, 4.6), "post_white", bev=0.015)
        for sy in (-1, 1):
            a.rbox(f"BaseRail{sy}", (-1.95, sy * 1.0 - 0.05, 0.05), (1.95, sy * 1.0 + 0.05, 0.25), "steel_dk",
                   bev=0.015)
        steps = ((-1.0, 0.95, 0.3), (-0.35, 2.15, 0.25), (0.3, 3.35, 0.0))
        for k, (y0, z, _) in enumerate(steps):
            a.rbox(f"Shelf{k}", (-1.95, y0, z - 0.06), (1.95, 0.92, z), "steel", bev=0.015)
            a.rbox(f"Fence{k}", (-1.95, y0 - 0.02, z - 0.08), (1.95, y0 + 0.03, z + 0.18), "steel_dk", bev=0.01)
            for sx in (-1, 1):
                a.rbox(f"Brk{k}{sx}", (sx * 1.95 - 0.04, y0, z - 0.25), (sx * 1.95 + 0.04, 0.98, z - 0.05), "steel_dk",
                       bev=0.01)
        # boxes on the left half
        sizes = ((0.42, 0.55, 0.7), (0.5, 0.28, 0.95), (0.75, 0.2, 0.62))
        for k, (y0, z, _) in enumerate(steps):
            w, d, h = sizes[k]
            for i in range(2):
                flat_box(a, f"{k}{i}", -1.45 + i * (w + 0.1), y0 + 0.08 + d / 2, z, w, d, h)
        # mailers / envelopes in slanted pockets on the right half
        sw = (("mailer_y", "mailer_y"), ("paper_w", "kraft"), ("mailer_y", "manila"))
        for k, (y0, z, _) in enumerate(steps):
            for i in range(2):
                x = 0.45 + i * 0.75
                a.rbox(f"Env{k}{i}", (x - 0.3, y0 + 0.1, z), (x + 0.3, y0 + 0.22, z + 0.85), sw[k][i], bev=0.01,
                       rot=(R(-14), 0, 0))
                a.rbox(f"EnvB{k}{i}", (x - 0.3, y0 + 0.28, z), (x + 0.3, y0 + 0.4, z + 0.85), sw[k][i], bev=0.01,
                       rot=(R(-14), 0, 0))
                a.rbox(f"Pocket{k}{i}", (x - 0.34, y0 + 0.04, z - 0.01), (x + 0.34, y0 + 0.08, z + 0.35), "steel",
                       bev=0.01)
        plate_sign(a, "Header", 0.0, 0.87, 4.6, 3.95, 0.9, [(0.9, 0.5, 1.0)], base="post_blue", ink="post_white",
                   t=0.08)
        for sx in (-1, 1):
            a.rbox(f"HdPost{sx}", (sx * 1.95 - 0.05, 0.95, 4.55), (sx * 1.95 + 0.05, 1.05, 5.5), "steel_dk", bev=0.015)


def retail_rack(lib, name="PostRetailRack"):
    note = ("Retail gondola 4.0 x 1.7 x 6.3 (stand it against a wall): steel base deck and uprights, white pegboard "
            "back, peg hooks with packing tape and bubble mailers, a shelf of collectible stamp set folders and tape "
            "rolls, a three-tier greeting card rack with cards and coloured envelopes, blue header plate.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Deck", (-2.0, -0.85, 0.0), (2.0, 0.7, 0.45), "steel_dk", bev=0.03)
        a.rbox("Kick", (-2.0, -0.87, 0.02), (2.0, -0.8, 0.4), "post_blue_dk", bev=0.015)
        for s in (-1, 1):
            a.rbox(f"Up{s}", (s * 1.95 - 0.06, 0.55, 0.0), (s * 1.95 + 0.06, 0.75, 6.3), "steel", bev=0.02)
        a.rbox("Peg", (-1.9, 0.6, 0.45), (1.9, 0.68, 5.8), "post_white", bev=0.015)
        plate_sign(a, "Header", 0.0, 0.52, 5.75, 4.0, 0.55, [(0.8, 0.45)], base="post_blue", ink="post_white", t=0.08)
        # deck: boxes of mailers
        for i in range(3):
            x = -1.4 + i * 0.95
            a.rbox(f"Carton{i}", (x - 0.42, -0.7, 0.45), (x + 0.42, 0.5, 1.15), "cardboard", bev=0.02)
            a.rbox(f"CartonLbl{i}", (x - 0.25, -0.715, 0.7), (x + 0.25, -0.69, 0.95), "paper_w", bev=0.005)
        # shelf with stamp set folders + tape rolls
        z = 2.0
        a.rbox("Shelf", (-1.9, -0.6, z - 0.06), (1.9, 0.6, z), "steel", bev=0.015)
        a.rbox("ShelfLip", (-1.9, -0.62, z - 0.08), (1.9, -0.57, z + 0.12), "post_blue", bev=0.01)
        for s in (-1, 1):
            a.rbox(f"ShelfBr{s}", (s * 1.8 - 0.03, -0.55, z - 0.4), (s * 1.8 + 0.03, 0.6, z - 0.05), "steel_dk",
                   bev=0.01)
        folders = ("post_blue", "post_red", "post_white", "post_blue", "post_red")
        for i in range(5):
            x = -1.6 + i * 0.3
            a.rbox(f"Folder{i}", (x - 0.12, -0.15, z), (x + 0.12, 0.45, z + 0.9), folders[i], bev=0.012,
                   rot=(0, R(-6 if i == 4 else 0), 0))
            a.rbox(f"FolderStamp{i}", (x - 0.06, -0.165, z + 0.5), (x + 0.06, -0.14, z + 0.66),
                   "post_white" if folders[i] != "post_white" else "post_red", bev=0.004)
        for i in range(3):   # packing tape rolls stacked
            x = -0.05 + i * 0.42
            a.lathe(f"Tape{i}", [(0.1, z), (0.17, z), (0.17, z + 0.18), (0.1, z + 0.18)], "kraft", seg=12,
                    closed=True, loc=(x, -0.2, 0))
            a.lathe(f"Core{i}", [(0.085, z), (0.1, z), (0.1, z + 0.18), (0.085, z + 0.18)], "cardboard", seg=10,
                    closed=True, loc=(x, -0.2, 0))
        # peg hooks with hanging bubble mailers (left) and tape packs (left, lower)
        for r, zh in enumerate((3.95, 5.15)):
            for c in range(2):
                x = -1.45 + c * 0.8
                a.tube(f"Hook{r}{c}", (x, 0.6, zh), (x, -0.05, zh + 0.04), 0.02, 0.02, "chrome", seg=6)
                if r == 1:
                    a.rbox(f"Mailer{r}{c}", (x - 0.3, 0.1, zh - 1.05), (x + 0.3, 0.16, zh + 0.05), "mailer_y",
                           bev=0.02)
                    a.rbox(f"MailerB{r}{c}", (x - 0.3, 0.17, zh - 1.0), (x + 0.3, 0.22, zh + 0.05), "mailer_y",
                           bev=0.02)
                    a.rbox(f"MailerH{r}{c}", (x - 0.06, 0.08, zh - 0.06), (x + 0.06, 0.24, zh + 0.02), "post_white",
                           bev=0.01)
                else:
                    a.rbox(f"Card{r}{c}", (x - 0.3, 0.1, zh - 0.75), (x + 0.3, 0.16, zh + 0.05), "post_white",
                           bev=0.012)
                    a.rbox(f"CardBand{r}{c}", (x - 0.3, 0.09, zh - 0.15), (x + 0.3, 0.12, zh - 0.02), "post_blue",
                           bev=0.006)
                    disc(a, f"PackTape{r}{c}", 0.2, 0.0, 0.12, "kraft", loc=(x, 0.1, zh - 0.42), rot=(R(90), 0, 0),
                         seg=12)
        # greeting card tiers (right half)
        cols = ("c_red", "c_blue", "c_green", "c_yellow", "hyd_pink", "paper_w")
        for t in range(3):
            zt = 2.95 + t * 0.85
            a.rbox(f"Tier{t}", (0.25, -0.35 + t * 0.12, zt), (1.85, 0.62, zt + 0.06), "steel", bev=0.012)
            a.rbox(f"TierLip{t}", (0.25, -0.37 + t * 0.12, zt), (1.85, -0.32 + t * 0.12, zt + 0.2), "steel_dk",
                   bev=0.01)
            for k in range(3):
                x = 0.55 + k * 0.5
                c = cols[(k + t * 2) % len(cols)]
                a.rbox(f"Card{t}{k}", (x - 0.16, -0.25 + t * 0.12, zt + 0.05), (x + 0.16, -0.2 + t * 0.12, zt + 0.55),
                       "paper_w", bev=0.006, rot=(R(-10), 0, 0))
                a.rbox(f"CardArt{t}{k}", (x - 0.12, -0.265 + t * 0.12, zt + 0.15), (x + 0.12, -0.24 + t * 0.12,
                                                                                    zt + 0.45), c, bev=0.004,
                       rot=(R(-10), 0, 0))
                a.rbox(f"Env{t}{k}", (x - 0.17, -0.12 + t * 0.12, zt + 0.05), (x + 0.17, -0.08 + t * 0.12, zt + 0.45),
                       cols[(k + t * 2 + 3) % len(cols)], bev=0.006, rot=(R(-10), 0, 0))


def pack_station(lib, name="PostPackStation"):
    W, D, H = 6.0, 2.4, 3.6
    note = (f"Customer packaging station {W} x {D} x 5.0: laminate counter (top {H}) with blue band and kick plate, "
            "open shelf below with flat-packed boxes and mailers, back riser with a shelf of tape rolls; a packing "
            "tape gun and a pair of scissors lie on the top, each tethered to the riser by a steel cable.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        hx, hy = W / 2, D / 2
        zt0 = H - 0.12
        a.rbox("Plinth", (-hx + 0.1, -hy + 0.2, 0.0), (hx - 0.1, hy - 0.1, 0.4), "black", bev=0.02)
        for s in (-1, 1):
            xa, xb = sorted((s * hx, s * (hx - 0.12)))
            a.rbox(f"Side{s}", (xa, -hy + 0.05, 0.0), (xb, hy, zt0 + 0.01), "laminate_post", bev=0.03, seg=2)
            a.rbox(f"SideKick{s}", (xa - 0.02, -hy + 0.03, 0.0), (xb + 0.02, hy - 0.02, 0.4), "steel_dk", bev=0.015)
        a.rbox("Back", (-hx + 0.1, hy - 0.12, 0.4), (hx - 0.1, hy, zt0 + 0.01), "laminate_post", bev=0.02)
        a.rbox("Deck", (-hx + 0.1, -hy + 0.1, 0.38), (hx - 0.1, hy - 0.1, 0.46), "laminate_post", bev=0.015)
        a.rbox("Apron", (-hx + 0.1, -hy + 0.05, zt0 - 0.45), (hx - 0.1, -hy + 0.15, zt0 + 0.01), "laminate_post",
               bev=0.02)
        a.rbox("Band", (-hx + 0.1, -hy + 0.02, zt0 - 0.38), (hx - 0.1, -hy + 0.06, zt0 - 0.12), "post_blue",
               bev=0.01)
        a.rbox("Shelf", (-hx + 0.1, -hy + 0.2, 1.6), (hx - 0.1, hy - 0.1, 1.68), "laminate_post", bev=0.015)
        a.rbox("Top", (-hx - 0.05, -hy - 0.05, zt0), (hx + 0.05, hy, H), "laminate_post", bev=0.02)
        a.tube("Nose", (-hx - 0.05, -hy - 0.03, zt0 + 0.06), (hx + 0.05, -hy - 0.03, zt0 + 0.06), 0.068, 0.068,
               "post_blue_dk", seg=10)
        # flat-packed boxes + mailers below
        for i in range(4):
            a.rbox(f"Flat{i}", (-2.6, -0.8, 0.46 + i * 0.055), (-0.6, 0.9, 0.52 + i * 0.055), "cardboard", bev=0.012,
                   rot=(0, 0, R((-1) ** i * 2)))
        for i in range(3):
            a.rbox(f"Mailer{i}", (0.3, -0.6, 0.46 + i * 0.045), (1.6, 0.6, 0.51 + i * 0.045), "mailer_y", bev=0.02)
        flat_box(a, "S0", 2.2, 0.0, 0.46, 0.8, 0.6, 0.55)
        flat_box(a, "S1", 0.0, 0.2, 1.68, 1.1, 0.8, 0.35)
        for i in range(3):
            a.rbox(f"FlatU{i}", (-2.7, -0.6, 1.68 + i * 0.055), (-1.0, 0.85, 1.74 + i * 0.055), "cardboard", bev=0.012)
        # riser with a shelf of tape
        a.rbox("Riser", (-hx, hy - 0.35, H - 0.01), (hx, hy, H + 1.2), "laminate_post", bev=0.03, seg=2)
        a.rbox("RiserBand", (-hx, hy - 0.37, H + 0.95), (hx, hy - 0.33, H + 1.1), "post_blue", bev=0.01)
        a.rbox("RiserShelf", (-hx + 0.2, hy - 0.75, H + 0.55), (hx - 0.2, hy - 0.34, H + 0.62), "laminate_post",
               bev=0.015)
        for s in (-1, 1):
            a.rbox(f"RsBr{s}", (s * 2.4 - 0.03, hy - 0.7, H + 0.3), (s * 2.4 + 0.03, hy - 0.34, H + 0.56), "steel",
                   bev=0.008)
        for i in range(4):
            x = -1.8 + i * 0.45
            a.lathe(f"Roll{i}", [(0.09, 0), (0.17, 0), (0.17, 0.2), (0.09, 0.2)], "kraft", seg=12, closed=True,
                    loc=(x, hy - 0.55, H + 0.62))
        # tape gun on the top (front-left), tethered
        with moved(a, loc=(-1.3, -0.3, H), rz=-20):
            a.rbox("GunBase", (-0.12, -0.32, 0.0), (0.17, 0.32, 0.06), "post_red", bev=0.015)
            a.rbox("GunFrame", (0.1, -0.3, 0.03), (0.16, 0.12, 0.42), "post_red", bev=0.015)
            a.rbox("GunHandle", (0.06, 0.1, 0.0), (0.2, 0.42, 0.14), "black", bev=0.04, seg=2, rot=(R(30), 0, 0))
            a.lathe("GunTape", [(0.1, 0), (0.18, 0), (0.18, 0.18), (0.1, 0.18)], "kraft", seg=14, closed=True,
                    loc=(-0.09, -0.08, 0.24), rot=(0, R(90), 0))
            a.lathe("GunHub", [(0, 0), (0.11, 0), (0.11, 0.22), (0, 0.22)], "black", seg=10, loc=(-0.11, -0.08, 0.24),
                    rot=(0, R(90), 0))
            a.rbox("GunBlade", (-0.12, -0.42, 0.04), (0.12, -0.3, 0.07), "steel", bev=0.008)
            a.rbox("GunRoller", (-0.12, -0.35, 0.07), (0.12, -0.25, 0.14), "black", bev=0.03)
        # scissors on the top (front-right), tethered
        with moved(a, loc=(1.3, -0.4, H), rz=25):
            for s in (-1, 1):
                a.rbox(f"Blade{s}", (-0.03, -0.5, 0.0), (0.03, 0.09, 0.025), "steel", bev=0.008,
                       rot=(0, 0, R(s * 6)))
                ring(a, f"Loop{s}", 0.075, 0.022, "post_blue", (s * 0.08, 0.12, 0.025), (0, 0, 0), seg=10, k=4)
            disc(a, "Pivot", 0.025, 0.0, 0.04, "steel", seg=8)
        # cable tethers from the riser to each tool
        for k, (p, q) in enumerate((((-1.3, hy - 0.36, H + 0.4), (-1.05, 0.02, H + 0.06)),
                                    ((1.3, hy - 0.36, H + 0.4), (1.32, -0.19, H + 0.03)))):
            ring(a, f"Anchor{k}", 0.045, 0.012, "steel", p, (R(90), 0, 0), seg=8, k=4)
            m1 = (p[0], p[1] - 0.35, H + 0.06)
            a.sweep(f"Tether{k}", [(p[0], p[1] - 0.03, p[2] - 0.04), m1, ((m1[0] + q[0]) / 2, (m1[1] + q[1]) / 2, H + 0.025),
                                   q], 0.014, "steel", res=4)


# ================================================================== wall pieces and lobby fittings
def drop_slots(lib, name="PostDropSlots"):
    W, H = 5.2, 3.2
    note = (f"Lobby drop slots in the wall, stainless face plate {W} x {H} x 0.25 (wall pivot, back centre; hang its "
            "bottom ~2.0 above the floor). Two letter slots (local / out of town: lettering plates above with one "
            "and three word bars) with push-in flaps PostDropSlots_FlapLocal and _FlapOut (hinged along X at the top "
            "of each slot, swing inward +Y), and a pull-down package hopper PostDropSlots_Hopper (+ _HopperHandle) "
            "hinged along X at its bottom edge, z = 0.4, y = -0.22 (opens toward -Y, 45 deg).")
    with lib.asset(name, category=CAT, collision="Box", pivot="wall", notes=note) as a:
        hx = W / 2
        a.rbox("Plate", (-hx, -0.1, 0.0), (hx, 0.0, H), "steel", bev=0.04, seg=2)
        a.rbox("Trim", (-hx + 0.08, -0.12, H - 0.12), (hx - 0.08, -0.08, H - 0.06), "post_blue", bev=0.01)
        for k, (cx, words, role) in enumerate(((-1.3, (0.75,), "FlapLocal"), (1.3, (0.42, 0.3, 0.55), "FlapOut"))):
            zs = 2.1
            plate_sign(a, f"Lbl{k}", cx, -0.16, 2.45, 1.9, 0.42, [words], base="post_blue", ink="post_white", t=0.07)
            a.rbox(f"Rim{k}", (cx - 0.82, -0.16, zs - 0.2), (cx + 0.82, -0.09, zs + 0.2), "steel_dk", bev=0.03)
            a.rbox(f"Hole{k}", (cx - 0.7, -0.17, zs - 0.1), (cx + 0.7, -0.12, zs + 0.1), "black", bev=0.01)
            a.rbox(role, (cx - 0.68, -0.15, zs - 0.09), (cx + 0.68, -0.13, zs + 0.09), "steel", bev=0.006, keep=True,
                   rot=(R(12), 0, 0))
        # package hopper
        plate_sign(a, "LblPkg", 0.0, -0.16, 1.45, 2.4, 0.4, [(0.85, 0.55)], base="post_blue", ink="post_white",
                   t=0.07)
        a.rbox("HopFrame", (-1.25, -0.2, 0.25), (1.25, -0.08, 1.35), "steel_dk", bev=0.04, seg=2)
        a.rbox("HopHole", (-1.1, -0.21, 0.38), (1.1, -0.15, 1.22), "black", bev=0.02)
        a.rbox("Hopper", (-1.08, -0.24, 0.4), (1.08, -0.19, 1.2), "steel", bev=0.02, keep=True)
        hd = [a.rbox("HopperHandle", (-0.6, -0.36, 1.0), (0.6, -0.3, 1.12), "steel_dk", bev=0.025, keep=True)]
        for s in (-1, 1):
            hd.append(a.rbox(f"HopperHandleS{s}", (s * 0.6 - 0.05, -0.36, 1.0), (s * 0.6 + 0.05, -0.22, 1.12),
                             "steel_dk", bev=0.02, keep=True))
        join_parts(a, hd)
        for sx in (-1, 1):
            for sz in (0.15, H - 0.25):
                disc(a, f"Screw{sx}{sz:.1f}", 0.05, 0.09, 0.12, "steel_dk", loc=(sx * (hx - 0.15), 0, sz),
                     rot=(R(90), 0, 0), seg=8, ch=0.01)


def drop_bin(lib, name="PostLobbyDropBin"):
    note = ("Lobby package drop bin 2.6 x 2.4 x 4.3: blue steel cabinet on a dark plinth with a stainless pull-down "
            "hopper drum at the front top (PostLobbyDropBin_Hopper + _HopperHandle, move together: the drum turns "
            "about its own axis along X through y = -0.68, z = 3.35 in pivot space, handle rolling out and down "
            "toward -Y up to 70 deg), white lettering plate, red stripe, "
            "locked collection door at the back.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("Plinth", (-1.2, -1.0, 0.0), (1.2, 1.0, 0.3), "post_blue_dk", bev=0.04)
        a.rbox("Body", (-1.3, -1.15, 0.28), (1.3, 1.2, 3.9), "post_blue", bev=0.08, seg=2)
        a.rbox("TopCap", (-1.3, -1.15, 3.85), (1.3, 1.2, 4.3), "post_blue", bev=0.22, seg=4)
        a.rbox("Stripe", (-1.32, -1.17, 2.55), (1.32, 1.22, 2.65), "post_red", bev=0.012)
        # hopper drum, rotating about its own X axis
        a.rbox("HopFrame", (-0.95, -1.2, 2.95), (0.95, -1.1, 3.75), "steel_dk", bev=0.04, seg=2)
        a.lathe("Hopper", [(0, -0.82), (0.55, -0.82), (0.58, -0.8), (0.58, 0.8), (0.55, 0.82), (0, 0.82)], "steel",
                seg=24, loc=(0, -0.68, 3.35), rot=(0, R(90), 0), keep=True)
        a.rbox("HopperHandle", (-0.55, -1.37, 3.42), (0.55, -1.23, 3.55), "steel_dk", bev=0.04, keep=True)
        plate_sign(a, "Lbl", 0.0, -1.2, 1.4, 1.9, 0.8, [(0.7, 0.55), (0.45, 0.35, 0.5)], base="post_white",
                   ink="post_blue_dk", t=0.06)
        # back collection door
        a.rbox("BackDoor", (-1.0, 1.19, 0.5), (1.0, 1.24, 2.4), "post_blue", bev=0.03)
        a.rbox("Lock", (0.65, 1.23, 1.6), (0.85, 1.28, 1.8), "chrome", bev=0.02)
        for k, z in enumerate((0.8, 2.1)):
            a.tube(f"Hinge{k}", (-1.02, 1.24, z - 0.15), (-1.02, 1.24, z + 0.15), 0.04, 0.04, "steel_dk", seg=8)


def notice_case(lib, name="PostNoticeCase"):
    W, H = 5.0, 3.4
    note = (f"Public notice board / wanted posters case {W} x 0.4 x {H + 0.5:.1f} (wall pivot, back centre; hang its "
            "bottom ~2.6 above the floor): aluminium case, cork back with pinned notices and two 'wanted' posters "
            "(photo block + lettering lines), hinged glass door PostNoticeCase_Door (frame) + _CleanGlass move together: "
            "vertical hinge at x = -2.5, y = -0.38 (pivot space), opens toward -Y. Blue header plate above.")
    with lib.asset(name, category=CAT, collision="Box", pivot="wall", notes=note) as a:
        hx = W / 2
        a.rbox("Box", (-hx, -0.3, 0.0), (hx, 0.0, H), "steel", bev=0.04, seg=2)
        a.rbox("Cork", (-hx + 0.12, -0.32, 0.12), (hx - 0.12, -0.22, H - 0.12), "cardboard", bev=0.01)
        notices = [(-1.85, 1.2, 0.9, 1.15, "paper_w", True), (-0.75, 1.25, 0.9, 1.15, "paper_w", True),
                   (0.4, 1.9, 0.75, 1.0, "manila", False), (1.4, 2.0, 0.95, 0.8, "paper_w", False),
                   (0.45, 0.55, 0.8, 0.9, "paper_w", False), (1.55, 0.7, 0.9, 1.0, "mailer_y", False),
                   (-1.3, 2.75, 1.6, 0.45, "post_white", False)]
        for k, (x, z, w, h, sw, wanted) in enumerate(notices):
            a.rbox(f"Note{k}", (x - w / 2, -0.335, z - h / 2), (x + w / 2, -0.31, z + h / 2), sw, bev=0.006,
                   rot=(0, R((k % 3 - 1) * 2), 0))
            disc(a, f"Tack{k}", 0.035, 0.32, 0.36, "c_red" if k % 2 else "post_blue", loc=(x, 0, z + h / 2 - 0.08),
                 rot=(R(90), 0, 0), seg=6, ch=0.005)
            if wanted:
                a.rbox(f"WHead{k}", (x - w / 2 + 0.08, -0.355, z + h / 2 - 0.2), (x + w / 2 - 0.08, -0.33, z + h / 2 - 0.1),
                       "black", bev=0.004)
                a.rbox(f"Photo{k}", (x - 0.26, -0.355, z - 0.1), (x + 0.26, -0.33, z + 0.38), "panel_dk", bev=0.004)
                for li in range(3):
                    zl = z - 0.22 - li * 0.1
                    a.rbox(f"WLine{k}{li}", (x - w / 2 + 0.1, -0.35, zl - 0.02), (x + w / 2 - 0.1 - 0.12 * li, -0.33,
                                                                                    zl + 0.02), "plastic_g", bev=0.004)
            else:
                for li in range(3):
                    zl = z + h / 2 - 0.25 - li * 0.14
                    if zl < z - h / 2 + 0.1:
                        break
                    a.rbox(f"NLine{k}{li}", (x - w / 2 + 0.08, -0.35, zl - 0.02), (x + w / 2 - 0.08 - 0.1 * li, -0.33,
                                                                                    zl + 0.02), "plastic_g", bev=0.004)
        # door: frame + glass
        door = []
        for (xa, za, xb, zb) in ((-hx, 0.0, hx, 0.1), (-hx, H - 0.1, hx, H), (-hx, 0.0, -hx + 0.1, H),
                                 (hx - 0.1, 0.0, hx, H)):
            door.append(a.rbox(f"Door{xa}{za}{xb}", (xa, -0.4, za), (xb, -0.3, zb), "steel", bev=0.02, keep=True))
        join_parts(a, door)
        door[0].name = door[0].data.name = f"{name}_Door"
        a.rbox("CleanGlass", (-hx + 0.08, -0.39, 0.08), (hx - 0.08, -0.37, H - 0.08), "glass", bev=0.008)
        a.rbox("Lock", (hx - 0.3, -0.42, H / 2 - 0.1), (hx - 0.16, -0.38, H / 2 + 0.1), "chrome", bev=0.01)
        plate_sign(a, "Header", 0.0, -0.18, H - 0.06, 3.2, 0.56, [(0.9, 0.7)], base="post_blue", ink="post_white",
                   t=0.18)


def stamp_display_case(lib, name="PostStampDisplayCase"):
    W, D = 4.4, 2.2
    note = (f"Lobby stamp collection display case {W} x {D} x 3.6: walnut cabinet on tapered legs with a sloped glass "
            "top (PostStampDisplayCase_CleanGlass) over a navy felt bed of framed stamp sheets and single stamps, brass "
            "frame and a small brass plaque on the front apron.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        hx, hy = W / 2, D / 2
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * (hx - 0.2), sy * (hy - 0.2)
                a.rbox(f"Leg{sx}{sy}", (x - 0.1, y - 0.1, 0.0), (x + 0.1, y + 0.1, 2.0), "walnut", bev=0.03,
                       taper=(1.4, 1.4))
        a.rbox("Shelf", (-hx + 0.25, -hy + 0.25, 0.5), (hx - 0.25, hy - 0.25, 0.58), "walnut", bev=0.02)
        a.rbox("Box", (-hx, -hy, 1.95), (hx, hy, 2.9), "walnut", bev=0.04, seg=2)
        a.rbox("Apron", (-hx + 0.05, -hy - 0.03, 2.0), (hx - 0.05, -hy + 0.02, 2.1), "brass", bev=0.01)
        a.rbox("Plaque", (-0.5, -hy - 0.05, 2.3), (0.5, -hy + 0.01, 2.6), "brass", bev=0.02)
        text_line(a, "PlqTxt", 0.0, -hy - 0.05, 2.45, (0.3, 0.4), 0.07, "wood_dk", depth=0.012)
        # sloped bed + glass: bed from front (z 3.05) to back (z 3.45)
        ang = math.degrees(math.atan2(0.4, D - 0.3))
        base = (0, -hy + 0.15, 2.88)
        L = math.hypot(D - 0.3, 0.4)
        # side cheeks (walnut wedges)
        for s in (-1, 1):
            a.rbox(f"Cheek{s}", (s * hx - 0.12 if s > 0 else -hx, -hy, 2.88), (hx if s > 0 else -hx + 0.12, hy, 3.5),
                   "walnut", bev=0.03)
        a.rbox("BackRail", (-hx, hy - 0.15, 2.88), (hx, hy, 3.5), "walnut", bev=0.03)
        a.rbox("FrontRail", (-hx, -hy, 2.88), (hx, -hy + 0.15, 3.1), "walnut", bev=0.03)
        tilted(a, "Bed", base, (-hx + 0.12, 0.0, 0.0), (hx - 0.12, L, 0.06), ang, "fab_blue", bev=0.01)
        # stamp sheets (backing cards with a grid of stamps) and singles on the bed
        sheets = ((-1.4, 0.35), (0.0, 0.35), (1.4, 0.35), (-0.8, 1.25), (0.8, 1.25))
        colours = ("post_red", "post_blue", "c_green", "c_yellow", "fab_terra", "post_blue_dk")
        for k, (sx, sy) in enumerate(sheets):
            tilted(a, f"Card{k}", base, (sx - 0.5, sy - 0.32, 0.05), (sx + 0.5, sy + 0.32, 0.08), ang, "paper_w",
                   bev=0.006)
            for r in range(2):
                for c in range(3):
                    x, y = sx - 0.3 + c * 0.3, sy - 0.12 + r * 0.25
                    tilted(a, f"St{k}{r}{c}", base, (x - 0.1, y - 0.1, 0.07), (x + 0.1, y + 0.1, 0.095),
                           ang, colours[(k + r * 3 + c) % len(colours)], bev=0.004)
        tilted(a, "CleanGlass", (0, -hy + 0.08, 3.08), (-hx + 0.1, 0.0, 0.0), (hx - 0.1, L + 0.1, 0.04), ang, "glass",
               bev=0.006)
        tilted(a, "GlassFrameF", (0, -hy + 0.08, 3.08), (-hx + 0.05, -0.02, -0.02), (hx - 0.05, 0.08, 0.07), ang,
               "brass", bev=0.012)
        tilted(a, "GlassFrameB", (0, -hy + 0.08, 3.08), (-hx + 0.05, L + 0.02, -0.02), (hx - 0.05, L + 0.12, 0.07),
               ang, "brass", bev=0.012)


def mural(lib, name="PostMural"):
    W, H = 12.0, 5.5
    note = (f"Lobby mural panel {W} x 0.35 x {H} (wall pivot, back centre; hang its bottom ~6 above the floor, over "
            "the counter): oak frame around a low-relief generic small-town scene - sky and sun, layered hills, a "
            "river, a road with a little mail truck, houses with pitched roofs, a church steeple, the post office with "
            "its flag, trees in front.")
    with lib.asset(name, category=CAT, collision="Box", pivot="wall", notes=note) as a:
        hx = W / 2
        a.rbox("Back", (-hx + 0.15, -0.1, 0.15), (hx - 0.15, 0.0, H - 0.15), "fab_blue_c", bev=0.01)
        for (xa, za, xb, zb) in ((-hx, 0, hx, 0.3), (-hx, H - 0.3, hx, H), (-hx, 0, -hx + 0.3, H), (hx - 0.3, 0, hx, H)):
            a.rbox(f"Fr{xa}{za}{xb}", (xa, -0.35, za), (xb, 0.0, zb), "oak", bev=0.05, seg=2)
        a.rbox("FrBead", (-hx + 0.3, -0.36, 0.28), (hx - 0.3, -0.3, 0.33), "walnut", bev=0.01)
        # sun
        disc(a, "Sun", 0.55, -0.16, -0.1, "c_yellow", loc=(3.8, 0, 4.1), rot=(R(-90), 0, 0), seg=20, ch=0.02)
        # far hills
        def hill(z0, amp, phase, n=14):
            pts = [(-hx + 0.3, 0.3)]
            for i in range(n + 1):
                x = -hx + 0.3 + (W - 0.6) * i / n
                pts.append((x, z0 + amp * (0.6 + 0.4 * math.sin(x * 0.55 + phase)) + 0.25 * math.sin(x * 1.3 + phase)))
            pts.append((hx - 0.3, 0.3))
            return pts
        flat2d(a, "HillFar", hill(2.6, 0.8, 0.5), -0.05, -0.12, "leaf_lt")
        flat2d(a, "HillMid", hill(1.9, 0.6, 2.1), -0.05, -0.17, "leaf")
        # river (curving band) on the left
        flat2d(a, "River", [(-5.7, 0.3), (-4.4, 0.3), (-3.6, 1.0), (-3.9, 1.6), (-3.0, 2.2), (-3.4, 2.25), (-4.4, 1.7),
                            (-4.3, 1.0)], -0.12, -0.215, "hyd_blue")
        # ground band + road
        flat2d(a, "Ground", [(-hx + 0.3, 0.3), (hx - 0.3, 0.3), (hx - 0.3, 1.25), (-hx + 0.3, 1.25)], -0.1, -0.2,
               "leaf_lt")
        flat2d(a, "Road", [(-3.0, 0.3), (5.7, 0.3), (5.7, 0.75), (-3.0, 0.75)], -0.18, -0.24, "stone_grey")
        for i in range(6):
            x = -2.3 + i * 1.4
            a.rbox(f"Dash{i}", (x, -0.26, 0.5), (x + 0.6, -0.2, 0.56), "line_y", bev=0.01)
        # houses: (x, width, wall height, roof height, wall swatch, roof swatch)
        houses = ((-2.4, 1.0, 0.7, 0.45, "siding_w", "shingle_br"), (-1.2, 0.8, 0.6, 0.4, "brick", "shingle"),
                  (3.2, 0.9, 0.65, 0.45, "paint_cr", "shingle"), (4.4, 1.1, 0.75, 0.5, "siding", "shingle_br"))
        for k, (x, w, h, rh, sw, rs) in enumerate(houses):
            zb = 1.05
            flat2d(a, f"House{k}", [(x - w / 2, zb), (x + w / 2, zb), (x + w / 2, zb + h), (x - w / 2, zb + h)],
                   -0.15, -0.27, sw)
            flat2d(a, f"Roof{k}", [(x - w / 2 - 0.1, zb + h - 0.02), (x + w / 2 + 0.1, zb + h - 0.02),
                                   (x, zb + h + rh)], -0.15, -0.3, rs)
            a.rbox(f"Win{k}", (x - 0.15, -0.29, zb + h * 0.4), (x + 0.05, -0.25, zb + h * 0.7), "trim", bev=0.01)
            a.rbox(f"Dr{k}", (x + 0.12, -0.29, zb), (x + 0.3, -0.25, zb + h * 0.55), "wood_dk", bev=0.01)
        # church with steeple (on the far hill)
        cx = -0.1
        flat2d(a, "Church", [(cx - 0.45, 1.9), (cx + 0.45, 1.9), (cx + 0.45, 2.6), (cx - 0.45, 2.6)], -0.17, -0.22,
               "paint_w")
        flat2d(a, "ChurchRoof", [(cx - 0.55, 2.58), (cx + 0.55, 2.58), (cx, 2.95)], -0.17, -0.23, "shingle")
        flat2d(a, "Steeple", [(cx + 0.15, 2.5), (cx + 0.45, 2.5), (cx + 0.45, 3.2), (cx + 0.3, 3.75), (cx + 0.15, 3.2)],
               -0.17, -0.24, "paint_w")
        # the post office: brick, white columns, flag
        px = 1.55
        flat2d(a, "PO", [(px - 0.9, 1.0), (px + 0.9, 1.0), (px + 0.9, 1.95), (px - 0.9, 1.95)], -0.17, -0.29, "brick")
        flat2d(a, "POPed", [(px - 1.0, 1.93), (px + 1.0, 1.93), (px, 2.35)], -0.17, -0.3, "limestone")
        for i in range(4):
            x = px - 0.45 + i * 0.3
            a.rbox(f"Col{i}", (x - 0.05, -0.32, 1.05), (x + 0.05, -0.28, 1.9), "limestone", bev=0.01)
        a.rbox("POStep", (px - 0.7, -0.32, 0.95), (px + 0.7, -0.27, 1.05), "limestone", bev=0.01)
        a.rbox("FlagPole", (px + 1.15, -0.3, 1.0), (px + 1.19, -0.26, 3.0), "steel", bev=0.008)
        a.rbox("FlagR", (px + 1.19, -0.3, 2.55), (px + 1.75, -0.27, 2.95), "post_red", bev=0.008)
        a.rbox("FlagW", (px + 1.19, -0.31, 2.68), (px + 1.75, -0.29, 2.82), "post_white", bev=0.006)
        a.rbox("FlagB", (px + 1.19, -0.32, 2.76), (px + 1.42, -0.29, 2.95), "post_blue", bev=0.006)
        # little mail truck on the road
        a.rbox("Truck", (-1.6, -0.31, 0.42), (-0.85, -0.25, 0.85), "post_white", bev=0.03)
        a.rbox("TruckStripe", (-1.6, -0.33, 0.6), (-0.85, -0.3, 0.66), "post_blue", bev=0.008)
        a.rbox("TruckWin", (-1.0, -0.33, 0.7), (-0.88, -0.3, 0.82), "panel_dk", bev=0.008)
        for x in (-1.45, -1.0):
            disc(a, f"Wheel{x}", 0.09, -0.34, -0.25, "rubber", loc=(x, 0, 0.42), rot=(R(-90), 0, 0), seg=10, ch=0.01)
        # trees in front
        for k, (x, z, r) in enumerate(((-5.0, 1.55, 0.45), (-3.0, 1.45, 0.38), (-0.6, 1.4, 0.35), (2.7, 1.4, 0.32),
                                       (5.3, 1.55, 0.45), (0.6, 2.25, 0.25), (-1.6, 2.4, 0.28))):
            a.rbox(f"Trunk{k}", (x - 0.05, -0.31, z - r - 0.35), (x + 0.05, -0.12, z - r * 0.5), "bark", bev=0.008)
            disc(a, f"Crown{k}", r, -0.33, -0.12, "leaf_dk" if k % 2 else "leaf", loc=(x, 0, z), rot=(R(-90), 0, 0),
                 seg=12, ch=0.03)


def flag_indoor(lib, name="PostFlagIndoor"):
    note = ("Indoor flag on a pole stand, 2.1 x 1.4 x 8.6: weighted brass and walnut floor stand, two-piece oak pole "
            "with a brass joint and ball-and-spear finial, a generic red / white striped flag with a plain blue canton "
            "(no stars or emblem) hanging in soft folds from a white hoist sleeve. Non-colliding cloth (_Flag parts).")
    with lib.asset(name, category=CAT, collision="Hull", notes=note) as a:
        a.lathe("Stand", smooth_profile([(0, 0), (0.7, 0), (0.7, 0.08), (0.6, 0.16), (0.32, 0.22), (0.2, 0.32),
                                         (0.12, 0.5), (0.1, 0.62), (0, 0.62)], 2), "brass", seg=20)
        disc(a, "Pad", 0.68, 0.0, 0.03, "rubber", seg=20)
        a.tube("Pole1", (0, 0, 0.55), (0, 0, 4.2), 0.07, 0.065, "oak", seg=12)
        a.lathe("Joint", smooth_profile([(0, 4.1), (0.09, 4.1), (0.1, 4.2), (0.09, 4.3), (0, 4.3)], 1), "brass", seg=12)
        a.tube("Pole2", (0, 0, 4.2), (0, 0, 8.0), 0.065, 0.06, "oak", seg=12)
        a.lathe("Finial", smooth_profile([(0, 7.95), (0.08, 7.95), (0.09, 8.05), (0.05, 8.1), (0.14, 8.2),
                                          (0.15, 8.28), (0.12, 8.36), (0.04, 8.42), (0.07, 8.48), (0.02, 8.58),
                                          (0, 8.62)], 1), "brass", seg=12)
        # flag: u along the fly (0 = hoist), v down from the top
        Zt, Hf, Wv = 7.75, 2.9, 1.45

        def P(u, v):
            # heavy indoor flag: the fly falls away from the pole in soft vertical folds
            droop = 2.1 * u ** 1.5
            x = 0.03 + Wv * u ** 0.75 * (1 - 0.3 * v)
            y = 0.2 * math.sin(u * 3.5 * math.pi) * (0.2 + u) * (1 - 0.25 * v)
            z = Zt - v * Hf * (1 - 0.2 * u) - droop
            return x, y, z
        stripes = 7
        cu, cv = 0.42, 4 / stripes
        for k in range(stripes):
            v0, v1 = k / stripes, (k + 1) / stripes
            sw = "post_red" if k % 2 == 0 else "post_white"
            u0 = cu if v1 <= cv + 1e-6 else 0.0
            sheet(a, f"Flag{k}", P, u0, 1.0, v0, v1, sw, nu=12 if u0 else 16, nv=1, t=0.025)
        sheet(a, "FlagCanton", P, 0.0, cu, 0.0, cv, "post_blue", nu=6, nv=4, t=0.03)
        a.tube("Sleeve", (0, 0, Zt - Hf - 0.02), (0, 0, Zt + 0.02), 0.1, 0.1, "post_white", seg=12)
        a.lathe("SleeveTop", [(0, Zt), (0.12, Zt), (0.12, Zt + 0.05), (0, Zt + 0.05)], "brass", seg=12)
        no_collide(a, *[f"Flag{k}" for k in range(stripes)], "FlagCanton")


def lobby_bench(lib, name="PostLobbyBench"):
    W = 6.0
    note = (f"Lobby bench {W} x 2.1 x 3.3, oak: slatted seat (top 1.6) and back, solid end frames with shaped arms, a "
            "stretcher under the seat; dark walnut feet. Seat = PostLobbyBench_CleanSeat.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        hx = W / 2
        for s in (-1, 1):
            x = s * (hx - 0.15)
            a.rbox(f"LegF{s}", (x - 0.12, -0.9, 0.06), (x + 0.12, -0.7, 2.2), "oak", bev=0.04, seg=2)
            # rear leg rakes back and runs up as the back post
            a.rbox(f"LegB{s}", (x - 0.12, 0.6, 0.06), (x + 0.12, 0.8, 1.6), "oak", bev=0.04, seg=2)
            tilted(a, f"BackPost{s}", (x, 0.7, 1.5), (-0.12, -0.1, 0.0), (0.12, 0.1, 1.8), -12, "oak", bev=0.04, seg=2)
            a.rbox(f"SideRail{s}", (x - 0.1, -0.8, 1.2), (x + 0.1, 0.72, 1.42), "oak", bev=0.03)
            a.rbox(f"LowRail{s}", (x - 0.08, -0.8, 0.35), (x + 0.08, 0.72, 0.52), "oak", bev=0.03)
            a.rbox(f"Arm{s}", (x - 0.15, -1.05, 2.2), (x + 0.15, 0.92, 2.36), "oak", bev=0.05, seg=2)
            for y in (-0.8, 0.7):
                a.rbox(f"Foot{s}{y}", (x - 0.14, y - 0.12, 0.0), (x + 0.14, y + 0.12, 0.08), "walnut", bev=0.02)
        a.rbox("Stretcher", (-hx + 0.2, -0.05, 0.4), (hx - 0.2, 0.08, 0.6), "oak", bev=0.03)
        for s in (-1, 1):
            a.rbox(f"SeatRail{s}", (-hx + 0.2, s * 0.72 - 0.06, 1.2), (hx - 0.2, s * 0.72 + 0.06, 1.42), "oak",
                   bev=0.03)
        seat = []
        for i in range(5):
            y = -0.85 + i * 0.36
            seat.append(a.rbox(f"CleanSeat{i}", (-hx + 0.18, y, 1.42), (hx - 0.18, y + 0.3, 1.6), "oak", bev=0.04,
                               seg=2, keep=True))
        join_parts(a, seat)
        seat[0].name = seat[0].data.name = f"{name}_CleanSeat"
        for i in range(3):
            tilted(a, f"BackSlat{i}", (0, 0.7, 1.5), (-hx + 0.2, -0.16, 0.45 + i * 0.42), (hx - 0.2, -0.06, 0.75 + i * 0.42),
                   -12, "oak", bev=0.04, seg=2)


if __name__ == "__main__":
    lib = Library("gen_post_lobby")
    service_counter(lib, "PostCounter8", 8.0)
    service_counter(lib, "PostCounter16", 16.0)
    counter_end(lib, "PostCounterEndL", -1)
    counter_end(lib, "PostCounterEndR", 1)
    counter_corner(lib)
    counter_gate(lib)
    counter_screen(lib)
    clerk_station(lib)
    scale_counter(lib)
    cash_drawer(lib)
    stamp_rack(lib)
    scale_floor(lib)
    stanchion(lib)
    stanchion_belt(lib)
    sign_wait(lib)
    decal_wait(lib)
    writing_table(lib)
    pen_chain(lib)
    forms_rack(lib)
    forms_kiosk(lib)
    self_kiosk(lib)
    stamp_vending(lib)
    box_display(lib)
    retail_rack(lib)
    pack_station(lib)
    drop_slots(lib)
    drop_bin(lib)
    notice_case(lib)
    stamp_display_case(lib)
    mural(lib)
    flag_indoor(lib)
    lobby_bench(lib)
    lib.finish()
