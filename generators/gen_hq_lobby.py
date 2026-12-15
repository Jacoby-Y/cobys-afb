"""Big Boy Cleaners HQ: lobby and staff furniture (cleaning company HQ, the game's main lobby).

Scale for this building: 1 ft = 1.5 studs (doors 3 ft = 4.5 studs). Seat tops 18 in = 2.25, desk height 29 in = 3.6,
counter 36 in = 4.5, transaction ledge 42 in = 5.25. Front = -Y, pivot bottom centre (HqWallSink: wall pivot,
back = +Y). 1 unit = 1 stud. Every name starts with "Hq". Studio category: HQ. Brand colours from the work van:
blue 2F7DE1, navy 14233F, yellow FFC83D, white F6F5EF.

Brief (seen at walking distance in the lobby / staff rooms; avatar ~5 studs)
- HqBeamSeat4 / HqBeamSeat3: airport-style beam seating. Silhouette: a row of navy padded seats with reclined backs
  on one steel beam, two T-legs, black arm pads between the seats. Seat pitch 2.9, seat top 2.25, back top 4.1,
  arm top 3.1. Joins: legs go into the beam, seat brackets into beam + pans, spines from the brackets into the back
  shells, arm posts out of the beam into the pads. Cushions CleanSeat<i> / CleanBack<i> (separate).
- HqServiceCounter 19.5 x 3.9 x 5.25: wood-panelled customer front with a navy kick plate and a blue pinstripe,
  quartz transaction ledge at 5.25 (CleanLedge); staff side worktop at 3.6 (CleanWorktop) with two knee spaces, a
  3-drawer pedestal, a file pedestal and a door/drawer cabinet bank (navy fronts, steel bar pulls).
- HqBackCounter 15 x 3.0 x 4.95: back counter, toe kick, 5 bays (drawer over door), quartz top at 4.5 (CleanTop),
  4 in backsplash. Back goes against the wall (+Y).
- HqPrinter 2.4 x 2.2 x 2.0: desktop laser MFP: paper drawer, output bay with paper, scanner with lid (Lid, kept),
  control strip with a small screen and buttons, side vents.
- HqGuestChair 2.9 x 3.0 x 4.1: chrome sled base (two closed side loops: floor runner -> front leg -> arm -> back
  leg), cross rails, charcoal upholstered seat (CleanSeat) and back (CleanBack) on black shells, arm pads.
- HqWallSink (wall pivot): accessible wall-hung vitreous china lavatory 2.5 W x 2.3 out, integral backsplash,
  single-hole faucet with a long lever, chrome tailpiece + P-trap into the wall, two angle stops with risers.
  Rim at 34 in = 4.25 above the floor (see notes for the pivot height).
- HqSnackVending 4.5 x 4.5 x 9.0: snack vendor: dark cabinet, black door, lit header, glass window (CleanGlass)
  showing 6 trays of snack packets behind price strips, keypad column (display, keys, coin, bill, card, return cup),
  push flap (Flap, kept) over the pickup bin.
- HqLockerBench 6.75 x 1.5 x 2.25: maple top on two steel pedestals with floor flanges and top channels.
- HqFoldingTable 9.0 x 3.0 x 3.6: white blow-moulded top on grey steel folding legs (U frames, cross bars, fold
  braces into a centre rail), rubber feet.
- HqFurnace: commercial upflow furnace 3.75 x 3.75 x 7.5 on an isolation pad: beige cabinet with louvred lower door
  and upper blower door, supply plenum transition up into a rectangular duct stub (to 10.2), side return plenum with
  filter door and its own duct stub, PVC vent pipes, gas line with yellow valve and drip leg, disconnect + conduit.
Budget: furniture <= 2,500, upholstery <= 6,000 (beam seats), appliances / counters <= 4,000.
"""

import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_chairs import slab, bar, pipe, crown  # noqa: E402
from gen_bath import loft, C, RR, smooth, aim  # noqa: E402
from gen_bath import disc as fitting  # noqa: E402

CAT = "HQ"

PALETTE.update({
    "hql_navy": ("14233F", 0.45, 0.0, "SmoothPlastic", 0),       # brand navy (kick plates, cabinet fronts)
    "hql_vinyl": ("1F3253", 0.5, 0.0, "SmoothPlastic", 0),       # navy vinyl upholstery
    "hql_blue": ("2F7DE1", 0.45, 0.0, "SmoothPlastic", 0),       # brand blue
    "hql_yellow": ("FFC83D", 0.45, 0.0, "SmoothPlastic", 0),     # brand yellow
    "hql_white": ("F6F5EF", 0.45, 0.0, "SmoothPlastic", 0),      # brand white (carcasses, table top)
    "hql_laminate": ("D7D5CF", 0.5, 0.0, "SmoothPlastic", 0),    # worktop laminate
    "hql_charcoal": ("3B3F46", 0.9, 0.0, "SmoothPlastic", 0),    # guest chair fabric
    "hql_print": ("E3E4E1", 0.4, 0.0, "SmoothPlastic", 0),       # printer body
    "hql_furnace": ("CFC8B8", 0.5, 0.0, "SmoothPlastic", 0),     # furnace cabinet (almond)
    "hql_pvc": ("F2F2EE", 0.4, 0.0, "SmoothPlastic", 0),         # PVC vent pipe
    "hql_paper": ("F5F3EC", 0.85, 0.0, "SmoothPlastic", 0),
    "hql_snk_red": ("D8402F", 0.4, 0.0, "SmoothPlastic", 0),     # snack packets
    "hql_snk_org": ("E98A2B", 0.4, 0.0, "SmoothPlastic", 0),
    "hql_snk_grn": ("4E9A45", 0.4, 0.0, "SmoothPlastic", 0),
    "hql_snk_pur": ("6A4C9C", 0.4, 0.0, "SmoothPlastic", 0),
    "hql_snk_brn": ("6B4128", 0.4, 0.0, "SmoothPlastic", 0),
})


def box(a, role, x0, x1, y0, y1, z0, z1, sw, bev=0.03, seg=1, keep=False, rot=(0, 0, 0)):
    return a.rbox(role, (x0, y0, z0), (x1, y1, z1), sw, bev=bev, seg=seg, keep=keep, rot=rot)


def cyl(a, role, r, z0, z1, sw, loc=(0, 0, 0), rot=(0, 0, 0), seg=16, ch=0.015):
    ch = min(ch, r * 0.3, (z1 - z0) * 0.3)
    prof = [(0, z0), (r - ch, z0), (r, z0 + ch), (r, z1 - ch), (r - ch, z1), (0, z1)]
    return a.lathe(role, prof, sw, seg=seg, loc=loc, rot=rot)


def bar_pull(a, role, cx, yface, zc, w, sw="steel", out=1):
    """Steel bar pull on a front facing -Y (out=-1) or +Y (out=1): bar on two posts, posts into the front."""
    for k, sx in enumerate((-1, 1)):
        x = cx + sx * (w / 2 - 0.06)
        y0, y1 = sorted((yface - out * 0.02, yface + out * 0.1))
        box(a, f"{role}Post{k}", x - 0.03, x + 0.03, y0, y1, zc - 0.03, zc + 0.03, sw, bev=0.01)
    y0, y1 = sorted((yface + out * 0.08, yface + out * 0.15))
    box(a, role, cx - w / 2, cx + w / 2, y0, y1, zc - 0.035, zc + 0.035, sw, bev=0.02)


# ================================================================== beam seating
def beam_seat(lib, name, n):
    P = 2.9
    hw = n * P / 2
    cw = P - 0.34
    lx = hw - P
    note = (f"Beam seating, {n} navy vinyl seats on one steel beam, seat pitch {P}, seat top 2.25, arm top 3.1, back "
            f"top 4.1. Two T-legs at x = +-{lx:.2f}. Seat and back cushions are separate: {name}_CleanSeat1..{n} and "
            f"_CleanBack1..{n} (1 = -X end). Rows back to back: 0.3 gap between the backs.")
    with lib.asset(name, category=CAT, collision="Hull", notes=note) as a:
        # beam + end caps
        box(a, "Beam", -hw + 0.15, hw - 0.15, -0.04, 0.3, 1.2, 1.5, "steel", bev=0.04, seg=2)
        for s in (-1, 1):
            xe = s * (hw - 0.15)
            box(a, f"BeamCap{s}", min(xe, xe + s * 0.05), max(xe, xe + s * 0.05) + 0.0, -0.06, 0.32, 1.18, 1.52,
                "black", bev=0.02)
        # T-legs: tapered post into the beam, foot bar along Y with glides
        for s in (-1, 1):
            x = s * lx
            a.rbox(f"LegPost{s}", (x - 0.17, -0.02, 0.1), (x + 0.17, 0.26, 1.25), "steel", bev=0.04, seg=2,
                   taper=(0.75, 0.85))
            bar(a, f"Foot{s}", [(x, -1.35, 0.1), (x, 0.12, 0.13), (x, 1.25, 0.1)], [(0.3, 0.16), (0.36, 0.2),
                                                                                     (0.3, 0.16)],
                "steel", hint=(0, 0, 1), corner=0.05, cseg=2, cap=0.03)
            for k, y in enumerate((-1.25, 1.15)):
                box(a, f"Glide{s}{k}", x - 0.13, x + 0.13, y - 0.12, y + 0.12, 0.0, 0.06, "rubber", bev=0.02)
        tilt = R(80)
        up = Vector((0, math.cos(tilt), math.sin(tilt)))
        nb = Vector((0, math.sin(tilt), -math.cos(tilt)))
        bh = 1.75
        for i in range(n):
            xc = -hw + P / 2 + i * P
            box(a, f"Bracket{i}", xc - 0.55, xc + 0.55, -0.02, 0.3, 1.45, 1.9, "steel_dk", bev=0.03)
            slab(a, f"Pan{i}", cw, 2.3, 0.12, "black", r=0.3, rb=0.0, rt=0.04, segs=2, inner=(), tseg=1,
                 loc=(xc, -0.3, 1.86))
            slab(a, f"CleanSeat{i + 1}", cw, 2.3, 0.33, "hql_vinyl", r=0.32, rb=0.06, rt=0.13, segs=2, inner=(0.7,),
                 shape=crown(cw, 2.3, 0.035, front_drop=0.06), loc=(xc, -0.3, 1.94))
            bl = Vector((xc, 0.95, 2.35))
            slab(a, f"CleanBack{i + 1}", cw, bh, 0.28, "hql_vinyl", r=0.32, rb=0.05, rt=0.11, segs=2, inner=(0.7,),
                 shape=crown(cw, bh, 0.03), loc=bl + up * (bh / 2), rot=(tilt, 0, 0))
            slab(a, f"BackShell{i}", cw - 0.06, bh - 0.06, 0.08, "black", r=0.3, rb=0.0, rt=0.03, segs=2, inner=(),
                 tseg=1, loc=bl + up * (bh / 2) - nb * 0.02, rot=(tilt + math.pi, 0, 0))
            sp = lambda ly: bl + up * ly + nb * 0.1  # noqa: E731
            bar(a, f"Spine{i}", [(xc, 0.15, 1.7), (xc, 0.75, 1.72), sp(0.0), sp(1.1)],
                [(0.12, 0.42), (0.12, 0.4), (0.12, 0.38), (0.12, 0.34)], "steel_dk", hint=(1, 0, 0), corner=0.03,
                cseg=1, cap=0.02)
        for i in range(n + 1):
            x = -hw + i * P
            x0 = max(-(hw - 0.35), min(hw - 0.35, x))
            pts = [(x0, 0.13, 1.33)]
            if abs(x0 - x) > 1e-6:
                pts.append((x, 0.13, 1.62))
            pts += [(x, 0.13, 1.95), (x, -0.5, 2.98)]
            bar(a, f"ArmPost{i}", pts, (0.18, 0.26), "steel", hint=(0, 1, 0), corner=0.04, cseg=1, cap=0.02)
            slab(a, f"ArmPad{i}", 0.3, 1.9, 0.15, "black", r=0.13, rb=0.03, rt=0.06, segs=2, inner=(), tseg=2,
                 loc=(x, -0.35, 2.95))


# ================================================================== service counter
def service_counter(lib, name="HqServiceCounter"):
    L = 19.5
    hx = L / 2
    YF = -1.62            # wood front core face
    ZL = 5.1              # ledge underside
    ZW = 3.45             # worktop underside (top 3.6)
    YC = 1.6              # staff cabinet fronts
    note = ("Reception / service counter 19.5 long. Customer side -Y: wood panels on a dark core, navy kick plate "
            "0.6 tall, blue pinstripe, quartz transaction ledge top at 5.25 (HqServiceCounter_CleanLedge, y -2.0 .. "
            "-0.75 in pivot space). Staff side +Y: laminate worktop at desk height 3.6 (CleanWorktop, y -0.9 .. 1.8), "
            "knee spaces at x -7.3 .. -1.9 and 0.4 .. 4.6 (3.45 clear), 3-drawer pedestal at the -X end, 2-drawer "
            "file pedestal in the middle, door/drawer cabinet bank at the +X end. Chairs (e.g. OfficeChairA) roll in "
            "from +Y. Both ends closed with wood end panels.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        # customer front
        box(a, "Core", -hx + 0.1, hx - 0.1, YF, -1.35, 0.0, ZL + 0.02, "wood_dk", bev=0.02)
        box(a, "Kick", -hx + 0.02, hx - 0.02, -1.72, YF + 0.04, 0.0, 0.6, "hql_navy", bev=0.025, seg=2)
        npan = 7
        pw = (L - 0.24) / npan
        for k in range(npan):
            x0 = -hx + 0.12 + k * pw
            box(a, f"Panel{k}", x0 + 0.03, x0 + pw - 0.03, -1.68, YF + 0.02, 0.62, 4.84, "teak", bev=0.035)
        box(a, "Stripe", -hx + 0.1, hx - 0.1, -1.69, YF + 0.02, 4.88, 5.0, "hql_blue", bev=0.015)
        box(a, "CleanLedge", -hx, hx, -2.0, -0.75, ZL, 5.25, "quartz", bev=0.04, seg=2)
        # staff side riser under the ledge, worktop with a navy edge band
        box(a, "Riser", -hx + 0.1, hx - 0.1, -1.37, -0.85, ZW - 0.05, ZL + 0.02, "hql_laminate", bev=0.02)
        box(a, "CleanWorktop", -hx + 0.08, hx - 0.08, -0.9, 1.78, ZW, 3.6, "hql_laminate", bev=0.03)
        box(a, "TopEdge", -hx + 0.08, hx - 0.08, 1.74, 1.83, ZW - 0.01, 3.61, "hql_navy", bev=0.02)
        # wood end panels (full height at the front, worktop height behind)
        for s in (-1, 1):
            xo, xi = s * hx, s * (hx - 0.14)
            x0, x1 = min(xo, xi), max(xo, xi)
            box(a, f"EndLow{s}", x0, x1, -1.7, 1.83, 0.0, 3.62, "teak", bev=0.04, seg=2)
            box(a, f"EndHigh{s}", x0, x1, -1.7, -0.8, 3.5, ZL + 0.02, "teak", bev=0.04, seg=2)
        # cable grommets in the knee-space zones
        for k, x in enumerate((-4.6, 2.5)):
            cyl(a, f"Grommet{k}", 0.16, 3.585, 3.615, "black", loc=(x, -0.55, 0), seg=14)
        # staff-side cabinets: carcass on a recessed plinth, navy fronts, bar pulls
        cabs = [(-hx + 0.13, -7.3, "drawers3"), (-1.9, 0.4, "files"), (4.6, hx - 0.13, "bank")]
        for c, (x0, x1, kind) in enumerate(cabs):
            box(a, f"Plinth{c}", x0 + 0.05, x1 - 0.05, -1.36, YC - 0.3, 0.0, 0.5, "black", bev=0.02)
            box(a, f"Carcass{c}", x0, x1, -1.37, YC, 0.46, ZW + 0.01, "hql_white", bev=0.03)
            fz0, fz1 = 0.52, ZW - 0.06
            if kind == "drawers3":
                zs = [fz0, fz0 + 0.95, fz0 + 1.9, fz1]
                cols = [(x0, x1)]
            elif kind == "files":
                zs = [fz0, fz0 + (fz1 - fz0) / 2, fz1]
                cols = [(x0, x1)]
            else:
                zs = None
                xm = (x0 + x1) / 2
                cols = [(x0, xm), (xm, x1)]
            for j, (c0, c1) in enumerate(cols):
                if zs:
                    for d in range(len(zs) - 1):
                        za, zb = zs[d] + 0.03, zs[d + 1] - 0.03
                        box(a, f"Front{c}{j}{d}", c0 + 0.05, c1 - 0.05, YC - 0.02, YC + 0.07, za, zb, "hql_navy",
                            bev=0.03)
                        bar_pull(a, f"Pull{c}{j}{d}", (c0 + c1) / 2, YC + 0.07, zb - 0.25, min(1.2, c1 - c0 - 0.6))
                else:
                    zd = fz1 - 0.75
                    box(a, f"Drawer{c}{j}", c0 + 0.05, c1 - 0.05, YC - 0.02, YC + 0.07, zd + 0.03, fz1 - 0.03,
                        "hql_navy", bev=0.03)
                    bar_pull(a, f"DPull{c}{j}", (c0 + c1) / 2, YC + 0.07, fz1 - 0.38, 1.2)
                    box(a, f"Door{c}{j}", c0 + 0.05, c1 - 0.05, YC - 0.02, YC + 0.07, fz0 + 0.03, zd - 0.03,
                        "hql_navy", bev=0.03)
                    xp = c1 - 0.3 if j == 0 else c0 + 0.3
                    for k, sz in enumerate((-1, 1)):
                        box(a, f"VPullPost{c}{j}{k}", xp - 0.03, xp + 0.03, YC + 0.05, YC + 0.17,
                            zd - 0.55 + sz * 0.45 - 0.03, zd - 0.55 + sz * 0.45 + 0.03, "steel", bev=0.01)
                    box(a, f"VPull{c}{j}", xp - 0.035, xp + 0.035, YC + 0.15, YC + 0.22, zd - 1.05, zd - 0.05,
                        "steel", bev=0.02)


# ================================================================== back counter
def back_counter(lib, name="HqBackCounter"):
    L = 15.0
    hx = L / 2
    note = ("Low back counter 15 long x 3.0 deep, quartz top at 4.5 (HqBackCounter_CleanTop) with a 4 in "
            "backsplash to 4.95. Back (+Y) against the wall. 5 bays: drawer over door, navy fronts, bar pulls, "
            "recessed black toe kick.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        box(a, "Plinth", -hx + 0.08, hx - 0.08, -1.05, 1.45, 0.0, 0.54, "black", bev=0.02)
        box(a, "Carcass", -hx, hx, -1.32, 1.5, 0.5, 4.36, "hql_white", bev=0.03)
        box(a, "CleanTop", -hx, hx, -1.52, 1.5, 4.33, 4.5, "quartz", bev=0.04, seg=2)
        box(a, "Splash", -hx, hx, 1.36, 1.5, 4.46, 4.95, "quartz", bev=0.03, seg=2)
        nb = 5
        bw = L / nb
        for k in range(nb):
            x0 = -hx + k * bw
            c0, c1 = x0 + 0.05, x0 + bw - 0.05
            box(a, f"Drawer{k}", c0, c1, -1.4, -1.3, 3.55, 4.27, "hql_navy", bev=0.03, seg=2)
            bar_pull(a, f"DPull{k}", (c0 + c1) / 2, -1.4, 3.91, 1.3, out=-1)
            box(a, f"Door{k}", c0, c1, -1.4, -1.3, 0.58, 3.49, "hql_navy", bev=0.03, seg=2)
            bar_pull(a, f"Pull{k}", (c0 + c1) / 2, -1.4, 3.18, 1.0, out=-1)


# ================================================================== printer
def printer(lib, name="HqPrinter"):
    note = ("Desktop laser printer / copier 2.4 x 2.2 x 2.0, sits on a desk or counter top. HqPrinter_Lid is the "
            "scanner lid (separate, hinge along its back edge y = 1.03, z = 1.75 in pivot space).")
    y0, y1 = -1.05, 1.05
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        for k, (x, y) in enumerate(((-0.95, -0.8), (0.95, -0.8), (-0.95, 0.8), (0.95, 0.8))):
            box(a, f"Foot{k}", x - 0.12, x + 0.12, y - 0.12, y + 0.12, 0.0, 0.05, "rubber", bev=0.015)
        box(a, "Body", -1.2, 1.2, y0, y1, 0.03, 1.47, "hql_print", bev=0.08, seg=2)
        # paper drawer
        box(a, "TraySeam", -1.08, 1.08, y0 - 0.03, y0 + 0.05, 0.08, 0.6, "panel_dk", bev=0.01)
        box(a, "Tray", -1.05, 1.05, y0 - 0.08, y0 + 0.02, 0.1, 0.58, "hql_print", bev=0.03, seg=2)
        box(a, "TrayGrip", -0.4, 0.4, y0 - 0.1, y0 - 0.04, 0.42, 0.5, "panel_dk", bev=0.015)
        box(a, "TrayLevel", 0.75, 0.95, y0 - 0.1, y0 - 0.06, 0.2, 0.36, "panel_dk", bev=0.01)
        # output bay: dark recess with a printed sheet
        box(a, "Bay", -1.0, 0.65, y0 - 0.02, -0.2, 0.95, 1.33, "panel_dk", bev=0.02)
        box(a, "BayFloor", -0.98, 0.63, y0 - 0.03, -0.25, 0.93, 0.98, "hql_print", bev=0.01)
        box(a, "OutPaper", -0.7, 0.35, y0 + 0.05, -0.3, 0.97, 1.0, "hql_paper", bev=0.005)
        box(a, "BayStop", -0.3, 0.0, y0 - 0.06, y0 + 0.08, 0.98, 1.03, "panel_dk", bev=0.01)
        # front cover seam + accent
        box(a, "CoverSeam", -1.12, 1.12, y0 - 0.02, y0 + 0.02, 0.88, 0.9, "panel_dk", bev=0.0)
        box(a, "Accent", 0.75, 1.1, y0 - 0.03, y0 + 0.02, 0.66, 0.8, "hql_blue", bev=0.01)
        # control strip with a small screen and buttons (front right)
        box(a, "Panel", 0.7, 1.15, y0 - 0.1, y0 + 0.02, 0.92, 1.4, "panel_dk", bev=0.03, seg=2)
        box(a, "Screen", 0.76, 1.09, y0 - 0.12, y0 - 0.08, 1.12, 1.34, "screen", bev=0.01)
        for k in range(3):
            x = 0.8 + k * 0.12
            box(a, f"Btn{k}", x - 0.04, x + 0.04, y0 - 0.13, y0 - 0.08, 0.97, 1.05, "hql_print", bev=0.01)
        box(a, "BtnGo", 1.04, 1.1, y0 - 0.13, y0 - 0.08, 0.97, 1.05, "hql_blue", bev=0.01)
        # side vents
        for k in range(5):
            z = 0.3 + k * 0.14
            box(a, f"Vent{k}", 1.17, 1.23, -0.55, 0.55, z, z + 0.06, "panel_dk", bev=0.01)
        # scanner + lid
        box(a, "Scanner", -1.2, 1.2, y0, y1, 1.43, 1.75, "hql_print", bev=0.06, seg=2)
        box(a, "ScanLine", -1.15, 1.15, y0 - 0.02, y0 + 0.02, 1.55, 1.58, "panel_dk", bev=0.0)
        box(a, "Lid", -1.18, 1.18, y0 + 0.03, y1 - 0.02, 1.74, 1.92, "hql_print", bev=0.05, seg=2, keep=True)
        box(a, "LidGrip", -0.35, 0.35, y0 - 0.0, y0 + 0.1, 1.78, 1.86, "panel_dk", bev=0.015)
        box(a, "Hinge0", -0.8, -0.45, y1 - 0.1, y1 + 0.02, 1.7, 1.86, "panel_dk", bev=0.02)
        box(a, "Hinge1", 0.45, 0.8, y1 - 0.1, y1 + 0.02, 1.7, 1.86, "panel_dk", bev=0.02)


# ================================================================== guest chair
def guest_chair(lib, name="HqGuestChair"):
    xs, rr = 1.3, 0.075
    note = ("Sled-base guest chair 2.9 x 3.0 x 4.1, chrome frame, charcoal upholstery. Seat top 2.3 "
            "(HqGuestChair_CleanSeat), back HqGuestChair_CleanBack. Arms at 3.15.")
    with lib.asset(name, category=CAT, collision="Hull", notes=note) as a:
        for s in (-1, 1):
            x = s * xs
            pipe(a, f"Sled{s}", [(x, -0.05, rr), (x, 1.3, rr), (x, 1.05, 3.05), (x, -1.1, 3.05), (x, -1.35, rr),
                                  (x, 0.05, rr)], rr, "chrome", fillet=0.32, seg=10)
            slab(a, f"ArmPad{s}", 0.3, 1.55, 0.12, "black", r=0.13, rb=0.03, rt=0.05, segs=2, inner=(), tseg=2,
                 loc=(x, -0.2, 3.07))
        # cross rails under the seat, between the legs (front leg y at z 1.85 ~ -1.21, back ~ 1.2)
        zr = 1.85
        yf = -1.35 + 0.25 * (zr - rr) / (3.05 - rr)
        yb = 1.3 - 0.25 * (zr - rr) / (3.05 - rr)
        a.tube("RailF", (-xs, yf, zr), (xs, yf, zr), rr * 0.9, rr * 0.9, "chrome", seg=10)
        a.tube("RailB", (-xs, yb, zr), (xs, yb, zr), rr * 0.9, rr * 0.9, "chrome", seg=10)
        for s in (-1, 1):
            a.tube(f"RailS{s}", (s * (xs - 0.35), yf, zr), (s * (xs - 0.35), yb, zr), 0.05, 0.05, "chrome", seg=8)
        slab(a, "SeatShell", 2.36, 2.3, 0.1, "black", r=0.3, rb=0.0, rt=0.03, segs=2, inner=(), tseg=1,
             loc=(0, -0.15, zr + 0.05))
        slab(a, "CleanSeat", 2.42, 2.35, 0.32, "hql_charcoal", r=0.34, rb=0.06, rt=0.13, segs=3, inner=(0.72, 0.4),
             shape=crown(2.42, 2.35, 0.035, front_drop=0.06), loc=(0, -0.15, zr + 0.12))
        tilt = R(80)
        up = Vector((0, math.cos(tilt), math.sin(tilt)))
        nb = Vector((0, math.sin(tilt), -math.cos(tilt)))
        bl = Vector((0, 1.02, 2.42))
        bh = 1.7
        slab(a, "CleanBack", 2.36, bh, 0.27, "hql_charcoal", r=0.38, rb=0.05, rt=0.11, segs=3, inner=(0.72, 0.4),
             shape=crown(2.36, bh, 0.03), loc=bl + up * (bh / 2), rot=(tilt, 0, 0))
        slab(a, "BackShell", 2.3, bh - 0.06, 0.08, "black", r=0.36, rb=0.0, rt=0.03, segs=2, inner=(), tseg=1,
             loc=bl + up * (bh / 2) - nb * 0.02, rot=(tilt + math.pi, 0, 0))
        # two back struts from the rear rail up into the back shell
        for s in (-1, 1):
            x = s * 0.7
            p1 = bl + up * 0.15 + nb * 0.08
            p2 = bl + up * 1.0 + nb * 0.08
            bar(a, f"Strut{s}", [(x, yb, zr - 0.02), (x, yb + 0.03, zr + 0.25), (x, p1.y, p1.z), (x, p2.y, p2.z)],
                (0.08, 0.22), "chrome", hint=(1, 0, 0), corner=0.03, cseg=1, cap=0.02)


# ================================================================== wall sink
RIM = 4.25   # 34 in accessible rim height above the floor


def wall_sink(lib, name="HqWallSink"):
    yw = 1.125             # wall plane (back)
    cy, cs = -0.15, 0.8    # bowl centre y / stretch
    with lib.asset(name, category=CAT, collision="Box", pivot="wall", notes="(filled below)") as a:
        secs = []
        for hx, hy, r, dz in ((0.85, 0.80, 0.38, -0.82), (1.05, 0.98, 0.45, -0.6), (1.2, 1.09, 0.48, -0.25),
                              (1.25, 1.125, 0.5, -0.08), (1.25, 1.125, 0.5, -0.025), (1.22, 1.10, 0.48, 0.0)):
            secs.append(RR(hx, hy, r, RIM + dz, 0, yw - hy))
        outer = smooth(secs, 2) + [C(0.9, RIM, 0, cy - 0.02, cs, cs), C(0.85, RIM - 0.03, 0, cy, cs, cs)]
        loft(a, "Bowl", outer, "porcelain", k=6, cap0=True, wn=True)
        inside = [C(0.85, RIM - 0.03, 0, cy, cs, cs), C(0.80, RIM - 0.15, 0, cy, cs, cs),
                  C(0.66, RIM - 0.33, 0, cy, cs, cs), C(0.42, RIM - 0.47, 0, cy, cs, cs),
                  C(0.12, RIM - 0.5, 0, cy, cs, cs)]
        loft(a, "CleanBasin", smooth(inside, 2), "porcelain", k=6, cap1=True)
        a.rbox("Splash", (-1.2, 0.93, RIM - 0.05), (1.2, yw, RIM + 0.42), "porcelain", bev=0.08, seg=2)
        fitting(a, "Drain", (0, cy, RIM - 0.505), (0, 0, 1), [(0.11, 0), (0.11, 0.015), (0.09, 0.025)], "chrome",
                k=4)
        # single-hole faucet, long accessible lever
        fy = 0.68
        loft(a, "FaucetBody", [C(0.12, RIM - 0.01), C(0.12, RIM + 0.04), C(0.085, RIM + 0.09), C(0.065, RIM + 0.15),
                               C(0.06, RIM + 0.44), C(0.065, RIM + 0.48), C(0.05, RIM + 0.52)], "chrome", k=3,
             cap0=True, cap1=True, M=Matrix.Translation((0, fy, 0)))
        a.sweep("Spout", [(0, fy, RIM + 0.4), (0, fy - 0.1, RIM + 0.47), (0, fy - 0.38, RIM + 0.43),
                          (0, fy - 0.52, RIM + 0.28)], 0.042, "chrome", res=4)
        a.tube("Lever", (0, fy, RIM + 0.5), (0.42, fy + 0.06, RIM + 0.55), 0.03, 0.024, "chrome", seg=12,
               cap_round=0.8)
        # tailpiece + P-trap into the wall
        zt = RIM - 0.5
        a.tube("Tail", (0, cy, zt + 0.02), (0, cy, RIM - 1.15), 0.07, 0.07, "chrome", seg=10)
        a.sweep("Trap", [(0, cy, RIM - 1.1), (0, cy, RIM - 1.42), (0, cy + 0.2, RIM - 1.55), (0, cy + 0.38, RIM - 1.4),
                         (0, cy + 0.6, RIM - 1.3), (0, yw - 0.02, RIM - 1.3)], 0.07, "chrome", res=3)
        fitting(a, "TrapRose", (0, yw, RIM - 1.3), (0, -1, 0), [(0.17, 0), (0.17, 0.03), (0.12, 0.06)], "chrome",
                k=3)
        # angle stops + risers up into the faucet's tail under the deck
        for s in (-1, 1):
            x = s * 0.55
            zs = RIM - 1.05
            fitting(a, f"StopRose{s}", (x, yw, zs), (0, -1, 0), [(0.13, 0), (0.13, 0.025), (0.09, 0.05)], "chrome",
                    k=3)
            a.tube(f"StopNip{s}", (x, yw - 0.01, zs), (x, yw - 0.3, zs), 0.045, 0.045, "chrome", seg=8)
            a.rbox(f"StopBody{s}", (x - 0.08, yw - 0.42, zs - 0.08), (x + 0.08, yw - 0.26, zs + 0.1), "chrome",
                   bev=0.04, seg=2)
            a.tube(f"StopKnob{s}", (x, yw - 0.42, zs), (x, yw - 0.56, zs), 0.07, 0.07, "chrome", seg=8,
                   cap_round=0.4)
            a.sweep(f"Riser{s}", [(x, yw - 0.34, zs + 0.08), (x, yw - 0.34, zs + 0.3), (x * 0.4, fy - 0.05, RIM - 0.68),
                                  (s * 0.08, fy, RIM - 0.74)], 0.03, "chrome", res=3)
        # hand-off: compute where the rim is relative to the wall pivot (centre of the back face)
    from lib_common import bbox
    lo, hi = bbox(lib.assets[-1]["objects"])
    zc = (lo.z + hi.z) / 2
    lib.assets[-1]["notes"] = (
        f"Accessible wall-hung lavatory, 2.5 W x {hi.y - lo.y:.2f} out x {hi.z - lo.z:.2f} H incl. trap and faucet. "
        f"Wall pivot (centre of the back face). Rim is {RIM - zc:.2f} above the pivot: for the 34 in accessible rim "
        f"({RIM}) put the pivot {zc:.2f} above the floor (rim 5.1 -> pivot {5.1 - RIM + zc:.2f}). HqWallSink_CleanBasin "
        f"= inside of the bowl. Single lever faucet, P-trap and two angle stops into the wall.")


# ================================================================== snack vending
def snack_vending(lib, name="HqSnackVending"):
    hx, yf, yb, H = 2.25, -2.25, 2.25, 9.0
    wx0, wx1, wz0, wz1 = -2.0, 0.85, 2.2, 8.35
    note = ("Snack vending machine 4.5 x 4.5 x 9.0. Glass window HqSnackVending_CleanGlass (x -2.0 .. 0.85, z 2.2 .. "
            "8.35 at y -2.2). Pickup flap HqSnackVending_Flap (moving): hinge along X at its top edge, z = 1.72, "
            "y = -2.3 (pivot space), pushes in up to 70 deg. Keypad column at the +X side. Header strip is a soft "
            "light (PointLight 0.25).")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        # levelling feet + cabinet shell (hollow behind the window)
        for k, (x, y) in enumerate(((-1.9, -1.8), (1.9, -1.8), (-1.9, 1.9), (1.9, 1.9))):
            box(a, f"Foot{k}", x - 0.16, x + 0.16, y - 0.16, y + 0.16, 0.0, 0.16, "black", bev=0.03)
        d = 0.2
        box(a, "SideL", -hx, -hx + d, yf + 0.15, yb, 0.12, H, "panel_dk", bev=0.05, seg=2)
        box(a, "SideR", hx - d, hx, yf + 0.15, yb, 0.12, H, "panel_dk", bev=0.05, seg=2)
        box(a, "Top", -hx + 0.1, hx - 0.1, yf + 0.15, yb, H - 0.2, H - 0.01, "panel_dk", bev=0.03)
        box(a, "Lower", -hx + 0.1, hx - 0.1, yf + 0.15, yb, 0.12, wz0, "panel_dk", bev=0.03)
        box(a, "Back", -hx + 0.1, hx - 0.1, 1.6, yb - 0.02, wz0 - 0.05, H - 0.15, "panel_dk", bev=0.03)
        box(a, "Column", wx1 + 0.08, hx - 0.1, yf + 0.15, 1.65, wz0 - 0.05, H - 0.15, "panel_dk", bev=0.03)
        box(a, "InnerBack", wx0 - 0.05, wx1 + 0.1, 1.55, 1.62, wz0 - 0.02, wz1 + 0.3, "hql_white", bev=0.01)
        # door frame round the window, lower panel, keypad column face
        box(a, "DoorLow", -hx, hx, yf, yf + 0.22, 0.18, wz0, "blk_metal", bev=0.05, seg=2)
        box(a, "DoorTop", -hx, hx, yf, yf + 0.22, wz1, H - 0.05, "blk_metal", bev=0.05, seg=2)
        box(a, "DoorL", -hx, wx0, yf, yf + 0.22, wz0 - 0.02, wz1 + 0.02, "blk_metal", bev=0.03)
        box(a, "DoorR", wx1, hx, yf, yf + 0.22, wz0 - 0.02, wz1 + 0.02, "blk_metal", bev=0.03)
        # lit header with a brand stripe
        box(a, "Header", -hx + 0.15, hx - 0.15, yf - 0.04, yf + 0.05, wz1 + 0.12, H - 0.18, "hql_blue", bev=0.03)
        box(a, "HeadStripe", -hx + 0.15, hx - 0.15, yf - 0.05, yf + 0.05, wz1 + 0.12, wz1 + 0.2, "hql_yellow",
            bev=0.01)
        box(a, "LightStrip", wx0 + 0.1, wx1 - 0.1, yf + 0.18, yf + 0.3, wz1 - 0.12, wz1 + 0.05, "bulb", bev=0.01)
        a.light("LightStrip", brightness=0.25, range_=7, color="F4F8FF")
        # window: glass in the frame, trays with packets and price strips
        box(a, "CleanGlass", wx0 - 0.03, wx1 + 0.03, yf + 0.05, yf + 0.09, wz0 - 0.03, wz1 + 0.03, "glass", bev=0.01)
        cols = ("hql_snk_red", "hql_snk_org", "hql_snk_grn", "hql_snk_pur", "hql_blue", "hql_snk_brn", "hql_yellow")
        rows = 6
        pitch = (wz1 - wz0 - 0.2) / rows
        ncol = 4
        cwid = (wx1 - wx0) / ncol
        for r in range(rows):
            z = wz0 + 0.15 + r * pitch
            box(a, f"Tray{r}", wx0 - 0.02, wx1 + 0.06, yf + 0.3, 1.58, z - 0.06, z, "steel", bev=0.0)
            box(a, f"Price{r}", wx0, wx1 + 0.04, yf + 0.18, yf + 0.32, z - 0.18, z - 0.0, "hql_white", bev=0.0)
            tall = 0.7 if r >= 3 else (0.45 if r == 2 else 0.6)
            wide = 0.52 if r >= 3 else 0.58
            for c in range(ncol):
                x = wx0 + cwid * (c + 0.5)
                sw = cols[(r * 2 + c) % len(cols)]
                ht = tall - (0.06 if (r + c) % 3 == 0 else 0.0)
                a.rbox(f"Pack{r}{c}", (x - wide / 2, yf + 0.38, z - 0.01), (x + wide / 2, yf + 0.62, z + ht), sw,
                       bev=0.05, seg=1, taper=(0.92, 0.75))
                box(a, f"Label{r}{c}", x - wide * 0.32, x + wide * 0.32, yf + 0.36, yf + 0.42, z + ht * 0.35,
                    z + ht * 0.6, "hql_white" if sw != "hql_yellow" else "hql_snk_red", bev=0.0)
            for c in range(1, ncol):
                x = wx0 + cwid * c
                box(a, f"Div{r}{c}", x - 0.015, x + 0.015, yf + 0.3, 1.58, z - 0.02, z + 0.22, "steel", bev=0.0)
        # keypad column
        cx = (wx1 + hx) / 2
        yp = yf - 0.03
        box(a, "Display", cx - 0.42, cx + 0.42, yp - 0.04, yp + 0.06, 7.1, 7.6, "display", bev=0.015)
        box(a, "DispBezel", cx - 0.5, cx + 0.5, yp - 0.01, yp + 0.06, 7.02, 7.68, "panel_dk", bev=0.02)
        for r in range(4):
            for c in range(3):
                x, z = cx - 0.3 + c * 0.3, 5.8 + r * 0.3
                box(a, f"Key{r}{c}", x - 0.1, x + 0.1, yp - 0.06, yp + 0.04, z - 0.1, z + 0.1, "steel", bev=0.02)
        box(a, "CoinBezel", cx - 0.18, cx + 0.18, yp - 0.07, yp + 0.04, 5.0, 5.35, "chrome", bev=0.03)
        box(a, "CoinSlot", cx - 0.025, cx + 0.025, yp - 0.09, yp - 0.04, 5.06, 5.29, "black", bev=0.005)
        box(a, "BillBezel", cx - 0.42, cx + 0.42, yp - 0.1, yp + 0.04, 4.3, 4.7, "black", bev=0.03)
        box(a, "BillSlot", cx - 0.32, cx + 0.32, yp - 0.12, yp - 0.07, 4.46, 4.52, "panel_dk", bev=0.005)
        box(a, "CardReader", cx - 0.32, cx + 0.32, yp - 0.1, yp + 0.04, 3.55, 4.05, "panel_dk", bev=0.03)
        box(a, "CardLed", cx - 0.2, cx + 0.2, yp - 0.12, yp - 0.08, 3.9, 3.96, "display", bev=0.005)
        box(a, "ReturnCup", cx - 0.3, cx + 0.3, yp - 0.12, yp + 0.04, 2.6, 3.15, "steel_dk", bev=0.04)
        box(a, "ReturnHole", cx - 0.2, cx + 0.2, yp - 0.14, yp - 0.08, 2.68, 3.0, "black", bev=0.03)
        # pickup bin + push flap
        box(a, "BinFrame", wx0 + 0.05, wx1 - 0.05, yf - 0.06, yf + 0.04, 0.6, 1.85, "steel_dk", bev=0.03)
        box(a, "BinHole", wx0 + 0.15, wx1 - 0.15, yf - 0.08, yf - 0.02, 0.7, 1.75, "black", bev=0.02)
        box(a, "Flap", wx0 + 0.2, wx1 - 0.2, yf - 0.12, yf - 0.06, 0.74, 1.72, "plastic_g", bev=0.02, keep=True)
        # kick vent
        box(a, "Vent", -hx + 0.2, hx - 0.2, yf - 0.03, yf + 0.04, 0.25, 0.5, "steel_dk", bev=0.02)
        for k in range(8):
            x = -1.75 + k * 0.5
            box(a, f"Slot{k}", x - 0.18, x + 0.18, yf - 0.05, yf - 0.01, 0.32, 0.43, "black", bev=0.0)


# ================================================================== locker bench
def locker_bench(lib, name="HqLockerBench"):
    L, D = 6.75, 1.5
    note = "Locker room bench 6.75 x 1.5, seat top 2.25: maple top (HqLockerBench_CleanTop) on two steel pedestals."
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("CleanTop", (-L / 2, -D / 2, 2.06), (L / 2, D / 2, 2.25), "birch", bev=0.05, seg=2)
        for s in (-1, 1):
            x = s * (L / 2 - 1.0)
            cyl(a, f"Flange{s}", 0.42, 0.0, 0.06, "steel", loc=(x, 0, 0), seg=18, ch=0.02)
            a.lathe(f"Collar{s}", [(0, 0.04), (0.2, 0.04), (0.2, 0.14), (0.16, 0.2), (0, 0.2)], "steel", seg=16,
                    loc=(x, 0, 0))
            a.tube(f"Post{s}", (x, 0, 0.15), (x, 0, 2.0), 0.15, 0.15, "steel", seg=16)
            for k in range(4):
                ang = math.pi / 4 + k * math.pi / 2
                cyl(a, f"Bolt{s}{k}", 0.045, 0.05, 0.09, "steel_dk", loc=(x + 0.31 * math.cos(ang),
                                                                         0.31 * math.sin(ang), 0), seg=6, ch=0.01)
            box(a, f"Channel{s}", x - 0.22, x + 0.22, -0.6, 0.6, 1.96, 2.08, "steel", bev=0.02)
            a.lathe(f"TopCollar{s}", [(0, 1.9), (0.16, 1.9), (0.2, 1.94), (0.2, 1.98), (0, 1.98)], "steel", seg=16,
                    loc=(x, 0, 0))


# ================================================================== folding table
def folding_table(lib, name="HqFoldingTable"):
    L, D, H = 9.0, 3.0, 3.6
    note = "Folding table 9.0 x 3.0 (2 x 6 ft), top 3.6: white blow-moulded top (HqFoldingTable_CleanTop), grey legs."
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        a.rbox("CleanTop", (-L / 2, -D / 2, H - 0.2), (L / 2, D / 2, H), "hql_white", bev=0.07, seg=2)
        box(a, "Lip", -L / 2 + 0.1, L / 2 - 0.1, -D / 2 + 0.1, D / 2 - 0.1, H - 0.28, H - 0.18, "hql_white",
            bev=0.02)
        zr = H - 0.26
        for sy in (-1, 1):
            box(a, f"Rail{sy}", -L / 2 + 0.4, L / 2 - 0.4, sy * 1.2 - 0.05, sy * 1.2 + 0.05, zr - 0.12, zr + 0.02,
                "steel_dk", bev=0.015)
        box(a, "Spine", -3.3, 3.3, -0.06, 0.06, zr - 0.12, zr + 0.02, "steel_dk", bev=0.015)
        for s in (-1, 1):
            x = s * 3.9
            pipe(a, f"Legs{s}", [(x, -1.15, 0.1), (x, -1.15, zr - 0.06), (x, 1.15, zr - 0.06), (x, 1.15, 0.1)], 0.07,
                 "steel_dk", fillet=0.25, seg=8)
            a.tube(f"Cross{s}", (x, -1.15, 1.2), (x, 1.15, 1.2), 0.055, 0.055, "steel_dk", seg=8)
            a.tube(f"Brace{s}", (x, 0, 1.2), (s * 3.0, 0, zr - 0.08), 0.05, 0.05, "steel_dk", seg=8)
            box(a, f"BraceClip{s}", s * 3.0 - 0.12, s * 3.0 + 0.12, -0.09, 0.09, zr - 0.15, zr, "steel_dk",
                bev=0.015)
            for sy in (-1, 1):
                box(a, f"Hinge{s}{sy}", x - 0.12, x + 0.12, sy * 1.2 - 0.1, sy * 1.2 + 0.1, zr - 0.18, zr + 0.02,
                    "steel_dk", bev=0.02)
                a.lathe(f"Foot{s}{sy}", [(0, 0), (0.09, 0), (0.1, 0.03), (0.09, 0.16), (0, 0.16)], "rubber", seg=10,
                        loc=(x, sy * 1.15, 0))


# ================================================================== furnace
def furnace(lib, name="HqFurnace"):
    h = 1.875
    note = ("Commercial upflow furnace / air handler: cabinet 3.75 x 3.75 x 7.5. CABINET_OFFSET "
            "Supply plenum + duct stub up to 10.2 (meet a ceiling duct there), return plenum on the +X side with a "
            "filter door and its own duct stub up to 10.2. PVC vent pipes and conduit on the -X side also rise to "
            "10.2; the gas line drops to the floor. Front (doors) faces -Y.")
    with lib.asset(name, category=CAT, collision="Box", notes=note) as a:
        box(a, "Pad", -h - 0.05, h + 0.05, -h - 0.05, h + 0.05, 0.0, 0.12, "rubber", bev=0.02)
        box(a, "Cabinet", -h, h, -h, h, 0.1, 7.5, "hql_furnace", bev=0.05, seg=2)
        yd = -h - 0.06
        # lower (burner) door with louvres, upper (blower) door
        box(a, "DoorSeam", -h + 0.08, h - 0.08, yd + 0.02, -h + 0.01, 0.31, 7.34, "panel_dk", bev=0.0)
        box(a, "DoorLow", -h + 0.12, h - 0.12, yd, -h + 0.02, 0.35, 3.95, "hql_furnace", bev=0.04, seg=2)
        for k in range(7):
            z = 2.3 + k * 0.2
            box(a, f"Louvre{k}", -1.2, 1.2, yd - 0.05, yd + 0.02, z, z + 0.1, "panel_dk", bev=0.015,
                rot=(R(-20), 0, 0))
        box(a, "SightGlass", -0.2, 0.2, yd - 0.04, yd + 0.02, 1.4, 1.65, "screen", bev=0.02)
        box(a, "DoorUp", -h + 0.12, h - 0.12, yd, -h + 0.02, 4.05, 7.3, "hql_furnace", bev=0.04, seg=2)
        for k, z in enumerate((3.75, 4.25)):
            box(a, f"Handle{k}", -0.35, 0.35, yd - 0.1, yd + 0.02, z - 0.06, z + 0.06, "panel_dk", bev=0.025)
        box(a, "Label", 0.7, 1.5, yd - 0.03, yd + 0.02, 6.3, 6.9, "steel", bev=0.01)
        box(a, "Warn", -1.5, -0.7, yd - 0.03, yd + 0.02, 6.5, 6.8, "hql_yellow", bev=0.01)
        # supply plenum: transition up into a rectangular duct stub
        loft(a, "Supply", [RR(1.8, 1.8, 0.05, 7.44), RR(1.82, 1.82, 0.05, 7.52), RR(1.82, 1.82, 0.05, 7.95),
                           RR(1.25, 0.85, 0.05, 8.65), RR(1.25, 0.85, 0.05, 10.2)], "steel", k=1, cap0=True,
             cap1=True, sharp=30)
        for k, z in enumerate((7.5, 9.3)):
            loft(a, f"Cleat{k}", [RR(1.29 if k else 1.86, 0.89 if k else 1.86, 0.05, z),
                                  RR(1.29 if k else 1.86, 0.89 if k else 1.86, 0.05, z + 0.1)], "steel_dk", k=1,
                 cap0=True, cap1=True)
        # return plenum on the +X side, filter door, duct stub
        box(a, "Return", h - 0.05, h + 1.4, -1.5, 1.5, 0.1, 6.2, "steel", bev=0.03)
        box(a, "FilterDoor", h + 0.15, h + 1.25, -1.56, -1.48, 0.4, 1.4, "steel_dk", bev=0.02)
        for k, x in enumerate((h + 0.3, h + 1.1)):
            cyl(a, f"Thumb{k}", 0.05, 0.0, 0.06, "black", loc=(x, -1.55, 0.9), rot=(R(90), 0, 0), seg=8)
        loft(a, "ReturnDuct", [RR(0.6, 1.2, 0.04, 6.15), RR(0.6, 1.2, 0.04, 10.2)], "steel", k=1, cap0=True,
             cap1=True, M=Matrix.Translation((h + 0.68, 0, 0)))
        loft(a, "ReturnCleat", [RR(0.64, 1.24, 0.04, 6.2), RR(0.64, 1.24, 0.04, 6.32)], "steel_dk", k=1, cap0=True,
             cap1=True, M=Matrix.Translation((h + 0.68, 0, 0)))
        # PVC intake / exhaust on the -X side
        for k, y in enumerate((0.6, 1.25)):
            a.sweep(f"Vent{k}", [(-h + 0.1, y, 6.4), (-h - 0.35, y, 6.4), (-h - 0.45, y, 6.6), (-h - 0.45, y, 10.2)],
                    0.17, "hql_pvc", res=4)
        # gas line: valve, drip leg to the floor
        gy = -0.6
        a.sweep("Gas", [(-h + 0.05, gy, 3.0), (-h - 0.4, gy, 3.0), (-h - 0.55, gy, 2.8), (-h - 0.55, gy, 0.04)], 0.07,
                "blk_metal", res=4)
        cyl(a, "GasFlange", 0.16, 0.0, 0.08, "blk_metal", loc=(-h - 0.55, gy, 0), seg=10)
        box(a, "Valve", -h - 0.32, -h - 0.12, gy - 0.1, gy + 0.1, 2.9, 3.1, "brass", bev=0.03)
        box(a, "ValveHandle", -h - 0.26, -h - 0.18, gy - 0.42, gy + 0.0, 3.08, 3.16, "hql_yellow", bev=0.02)
        # disconnect + conduit up
        box(a, "Disconnect", -h - 0.35, -h + 0.02, -1.4, -0.8, 4.6, 5.5, "plastic_g", bev=0.03)
        box(a, "DiscLever", -h - 0.42, -h - 0.3, -1.35, -1.25, 4.8, 5.2, "black", bev=0.02)
        a.tube("Conduit", (-h - 0.18, -1.1, 5.45), (-h - 0.18, -1.1, 10.2), 0.06, 0.06, "steel_dk", seg=8)
        # condensate line to the floor
        a.sweep("Condensate", [(-1.2, -h + 0.05, 0.6), (-1.2, -h - 0.2, 0.6), (-1.2, -h - 0.25, 0.4),
                               (-1.2, -h - 0.25, 0.12)], 0.05, "hql_pvc", res=4)
    from lib_common import bbox
    rec = lib.assets[-1]
    lo, hi = bbox(rec["objects"])
    rec["notes"] = rec["notes"].replace("CABINET_OFFSET", (
        f"The pivot (bottom centre of the whole bounds) is not the cabinet centre: the cabinet centre is at "
        f"x = {-(lo.x + hi.x) / 2:+.2f}, y = {-(lo.y + hi.y) / 2:+.2f} in pivot space (side return plenum at +X, "
        f"gas valve handle at -Y)."))


if __name__ == "__main__":
    lib = Library("gen_hq_lobby")
    beam_seat(lib, "HqBeamSeat4", 4)
    beam_seat(lib, "HqBeamSeat3", 3)
    service_counter(lib)
    back_counter(lib)
    printer(lib)
    guest_chair(lib)
    wall_sink(lib)
    snack_vending(lib)
    locker_bench(lib)
    folding_table(lib)
    furnace(lib)
    lib.finish()
