"""Post office sorting room (back of house). Category "PostSorting". Generic: plain blue / red / white, no real
postal service names or logos.

Brief (style A, clean realistic; 1 unit = 1 stud = 0.28 m, avatar ~5 studs; front = -Y, pivot bottom centre,
wall pieces back centre)
- Seen at walking distance in a town post office workroom; carts and cases are bumped into, machines are hero props.
- Work surfaces 3.2-3.6 tall, carrier cases 6.8-6.9 tall (ledge at 3.2), wall pieces hang at eye level.
- Machines (PostLetterSorter, PostFacerCanceller, PostFlatSorter) are compact game-length sections (16-22 long),
  not the 30 m real machines; <= 4,000 tris each. Furniture <= 2,500, decor <= 600.
- Joins: shelves run into side panels, dividers into shelves, casters bolt into frames with a plate, swivel, fork
  cheeks and an axle, wire bars run into their frames, hooks go into their plates, straps into the bags.

Assets (W x D x H, see the manifest for exact sizes and tris):
  PostLetterCase       carrier case: centre section + two wings angled 25 deg, label lips, work ledge, steel stand
  PostLetterCaseL      L-shaped carrier station: 2-section main case + 90 deg return, corner unit, route plates
  PostFlatsCase        wide flats case, 5 x 5 big cells with a few flats in them, on a stand with a ledge
  PostPigeonholeShelf  wall-mounted oak pigeonhole shelf 8 x 4 cells with labels (wall pivot)
  PostSortingTable     slanted-top sorting table with a back riser shelf, lower shelf and front stop lip
  PostHamperCanvas     canvas hamper (BMC style) in a tube frame on four casters
  PostUCart            wire U-cart, two wire shelves between U handles, four casters
  PostTrayRack         rolling rack of six mail trays with letters
  PostSackRack         three-bay sack rack, open canvas sacks held on hooks, tags
  PostLetterSorter     DBCS-style letter sorter: feeder with letter stack, reader housing, 3 tiers x 22 bins,
                       light tower, operator screen. 22 long (game length)
  PostFlatSorter       flat sorting machine section: overhead carrier track on columns, two tiers of tilted bins,
                       tubs on the base shelf. 16 long
  PostParcelSortTable  parcel table with rails, two tiers of labelled bins behind, parcels
  PostSortConveyor     belt conveyor with three sort chutes and diverter arms, parcels on the belt
  PostFacerCanceller   hopper, transport channel with glass cover, canceller head, 5 stacker pockets, control
                       pedestal, light tower. 18 long (game length)
  PostTrayConveyor     short roller conveyor with two trays
  PostMeterMachine     tabletop postage meter with feed deck, display, keypad, scale plate
  PostStrappingMachine arch strapping machine on casters, strap coil
  PostSupervisorDesk   raised supervisor's platform: steps, railing, desk with a glazed window screen
  PostMailCage         accountable mail cage: wire mesh walls, hinged mesh door (kept), service window with shelf;
                       a walk-in room, so it is held to the 4,000 hero budget rather than 2,500
  PostSafe             registered mail safe, door kept (hinge notes)
  PostKeyCabinet       wall key keeper cabinet, door kept (hinge notes), keys on hook rails inside
  PostClipboardBoard   wall plank with hooks, route clipboards
  PostSatchelHook      leather carrier satchel hanging on a wall hook
  PostSatchelWorn      the satchel with its strap shaped as worn across the body (standalone)
  PostCarrierCap       carrier cap (blue, white badge, red band)
  PostRainJacketHook   carrier rain jacket on a wall hook (reflective band)
  PostScannerHolster   handheld delivery scanner in a nylon belt holster
  PostBulletinBoard    wall bulletin board: safety (red) and route (blue) notices
  PostSupplyShelf      wall-mounted steel shelves on standards with trays, tape, boxes, paper
Skipped: break room table and chairs (CafeTableA, CafeChairA, DiningTableA, DiningChairA already cover it).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R, bbox, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_bath import RR, loft, join_parts, no_collide, bent_pipe  # noqa: E402

PALETTE.update({
    "cork": ("B98B55", 0.95, 0.0, "SmoothPlastic", 0),          # same as gen_office_decor
    "ps_safe": ("525A5F", 0.4, 0.35, "SmoothPlastic", 0),       # registered mail safe steel
    "ps_frame": ("8D949A", 0.45, 0.3, "SmoothPlastic", 0),      # grey painted steel (case frames, machine frames)
    "ps_led_g": ("4BE37A", 0.3, 0.0, "Neon", 0),
    "ps_led_a": ("F2A93B", 0.3, 0.0, "Neon", 0),
    "ps_led_r": ("E5483B", 0.3, 0.0, "Neon", 0),
    "ps_warn": ("F2C230", 0.5, 0.0, "SmoothPlastic", 0),        # warning labels, stripe
    "ps_tape": ("C9A86A", 0.5, 0.0, "SmoothPlastic", 0),        # packing tape
    "ps_scan": ("7A1E22", 0.1, 0.0, "Glass", 0.2),              # scanner window
})

CAT = "PostSorting"
TO_NY = (R(90), 0, 0)   # lathe +Z -> -Y


# ------------------------------------------------------------------ helpers
def bx(a, role, lo, hi, sw, bev=0.02, seg=1, keep=False, rot=(0, 0, 0)):
    return a.rbox(role, lo, hi, sw, bev=bev, seg=seg, keep=keep, rot=rot)


def cb(a, role, c, s, sw, bev=0.02, rot=(0, 0, 0), keep=False, seg=1):
    c, s = Vector(c), Vector(s) / 2
    return a.rbox(role, c - s, c + s, sw, bev=bev, seg=seg, rot=rot, keep=keep)


def rod(a, role, p0, p1, r, sw, seg=8, keep=False):
    return a.tube(role, p0, p1, r, r, sw, seg=seg, keep=keep)


def xform(a, n0, M):
    """Apply matrix M to every part made since len(a.parts) was n0."""
    bpy.context.view_layer.update()
    for ob in a.parts[n0:]:
        ob.matrix_world = M @ ob.matrix_world


def rot_about(deg, p):
    p = Vector(p)
    return Matrix.Translation(p) @ Matrix.Rotation(R(deg), 4, "Z") @ Matrix.Translation(-p)


def prism(a, role, pts, z0, z1, sw, axis="z", bev=0.0):
    """Extrude a 2D polygon: axis z -> pts are (x, y); axis x -> pts are (y, z) extruded x0..x1 = z0..z1."""
    bm = bmesh.new()

    def P(u, v, w):
        return (u, v, w) if axis == "z" else (w, u, v)
    b = [bm.verts.new(P(u, v, z0)) for u, v in pts]
    t = [bm.verts.new(P(u, v, z1)) for u, v in pts]
    bm.faces.new(b[::-1])
    bm.faces.new(t)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((b[i], b[j], t[j], t[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    return a._finish(role, bm, sw)


def caster(a, role, x, y, top, r=0.18, w=0.12, swivel=True):
    """Caster bolted under a frame at height `top`: plate, swivel disc, fork cheeks, axle, tyre + hub on z = 0."""
    bx(a, role + "Plate", (x - 0.14, y - 0.14, top - 0.04), (x + 0.14, y + 0.14, top + 0.02), "blk_metal", bev=0.012)
    zc = r
    yo = y + (0.06 if swivel else 0.0)
    if swivel:
        a.lathe(role + "Swivel", [(0, 0), (0.1, 0), (0.1, 0.05), (0, 0.05)], "blk_metal", seg=10,
                loc=(x, y, top - 0.09))
    zt = top - (0.09 if swivel else 0.04)
    bx(a, role + "Bridge", (x - w / 2 - 0.04, yo - 0.08, zt - 0.05), (x + w / 2 + 0.04, yo + 0.08, zt + 0.01),
       "blk_metal", bev=0)
    for s in (-1, 1):
        x0, x1 = sorted((x + s * (w / 2 + 0.005), x + s * (w / 2 + 0.035)))
        bx(a, role + "Cheek", (x0, yo - 0.07, zc - 0.05), (x1, yo + 0.07, zt), "blk_metal", bev=0)
    rod(a, role + "Axle", (x - w / 2 - 0.05, yo, zc), (x + w / 2 + 0.05, yo, zc), 0.025, "steel", seg=6)
    rod(a, role + "Tyre", (x - w / 2, yo, zc), (x + w / 2, yo, zc), r, "rubber", seg=12)
    rod(a, role + "Hub", (x - w / 2 - 0.004, yo, zc), (x + w / 2 + 0.004, yo, zc), r * 0.55, "steel_dk", seg=8)


def foot(a, role, x, y, top, r=0.09):
    a.lathe(role, [(0, 0), (r, 0), (r * 0.6, 0.05), (r * 0.45, top), (0, top)], "rubber", seg=6, loc=(x, y, 0))


def cells(a, tag, x0, x1, z0, z1, yf, yb, nx, nz, sw, t=0.035, label="paper_w", lip=0.09, top_shelf=True):
    """Pigeonhole grid: nz+1 shelves (into the side panels) and nx-1 dividers (recessed 0.03 from the front),
    a label lip on the front of every shelf that carries a row."""
    for k in range(nz + 1):
        if k == nz and not top_shelf:
            continue
        z = z0 + (z1 - z0) * k / nz
        bx(a, tag + "Shelf", (x0 - 0.03, yf, z - t / 2), (x1 + 0.03, yb, z + t / 2), sw, bev=0)
        if label and k < nz:
            bx(a, tag + "Label", (x0 + 0.01, yf - 0.012, z - t / 2 - 0.004), (x1 - 0.01, yf + 0.012, z + lip),
               label, bev=0)
    for i in range(1, nx):
        x = x0 + (x1 - x0) * i / nx
        bx(a, tag + "Div", (x - t / 2, yf + 0.03, z0), (x + t / 2, yb - 0.01, z1), sw, bev=0)


def tray(a, role, cx, cy, z, hx, hy, H, sw, wall=0.04, taper=0.03, r=0.06, k=2, M=None, keep=False):
    """Open moulded tray / bin (hollow shell, tapered walls, rolled rim), bottom at z."""
    secs = [RR(hx - taper, hy - taper, r, z, cx, cy), RR(hx, hy, r + 0.01, z + H - 0.02, cx, cy),
            RR(hx + 0.015, hy + 0.015, r + 0.015, z + H, cx, cy),
            RR(hx - wall, hy - wall, max(r - wall, 0.02), z + H, cx, cy),
            RR(hx - wall - taper, hy - wall - taper, max(r - wall, 0.02), z + wall, cx, cy)]
    return loft(a, role, secs, sw, k=k, cap0=True, cap1=True, M=M, keep=keep)


def letters(a, role, x0, x1, y0, y1, z0, z1, n=0):
    """A block of letters standing on edge, with a couple of manila / kraft pieces sticking up."""
    bx(a, role, (x0, y0, z0), (x1, y1, z1), "paper_w", bev=0.01)
    if n:
        L = x1 - x0
        for i in range(n):
            xc = x0 + L * (i + 0.6) / (n + 0.3)
            sw = "manila" if i % 2 == 0 else "kraft"
            bx(a, role + "Flat", (xc - 0.02, y0 + 0.03, z0 + 0.01), (xc + 0.02, y1 - 0.03, z1 + 0.06 + 0.03 * (i % 3)),
               sw, bev=0)


def parcel(a, role, c, s, rz=0.0, tape=True, sw="cardboard"):
    """Cardboard box with a tape strip over the top and a shipping label."""
    c, s = Vector(c), Vector(s)
    n0 = len(a.parts)
    cb(a, role, (0, 0, s.z / 2), s, sw, bev=0.025)
    if tape:
        cb(a, role + "Tape", (0, 0, s.z - 0.005), (s.x + 0.012, 0.16, 0.03), "ps_tape", bev=0)
    cb(a, role + "Label", (s.x * 0.2, -s.y / 2 - 0.004, s.z * 0.55), (min(0.4, s.x * 0.4), 0.02, min(0.3, s.z * 0.4)),
       "paper_w", bev=0)
    xform(a, n0, Matrix.Translation(c) @ Matrix.Rotation(R(rz), 4, "Z"))


def light_tower(a, role, x, y, z, h=1.1):
    """Machine status light: pole, green / amber / red lenses, black cap."""
    rod(a, role + "Pole", (x, y, z - 0.05), (x, y, z + h - 0.75), 0.05, "steel", seg=8)
    zz = z + h - 0.78
    for sw in ("ps_led_g", "ps_led_a", "ps_led_r"):
        a.lathe(role + sw, [(0, 0), (0.12, 0), (0.12, 0.2), (0, 0.2)], sw, seg=12, loc=(x, y, zz))
        a.lathe(role + "Ring", [(0, 0), (0.125, 0), (0.125, 0.03), (0, 0.03)], "black", seg=12, loc=(x, y, zz + 0.2))
        zz += 0.23
    a.lathe(role + "Cap", [(0, 0), (0.125, 0), (0.11, 0.05), (0, 0.06)], "black", seg=12, loc=(x, y, zz))


def strap(a, role, pts, w, t, bend, sw, nb=5):
    """Flat strap (w wide, t thick) along a polyline with bent corners (bent_pipe with a flat section)."""
    pts = [Vector(p) for p in pts]
    path = [pts[0]]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        d0, d1 = (p1 - p0).normalized(), (p2 - p1).normalized()
        th = math.acos(max(-1.0, min(1.0, d0.dot(d1))))
        if th < 1e-4:
            path.append(p1)
            continue
        tt = min(bend * math.tan(th / 2), (p1 - p0).length * 0.49, (p2 - p1).length * 0.49)
        A, B = p1 - d0 * tt, p1 + d1 * tt
        for j in range(nb + 1):
            u = j / nb
            path.append((1 - u) ** 2 * A + 2 * (1 - u) * u * p1 + u * u * B)
    path.append(pts[-1])
    tans = [(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized() for i in range(len(path))]
    up = Vector((0, 1, 0))
    nrm = tans[0].cross(up)
    if nrm.length < 1e-4:
        nrm = tans[0].cross(Vector((1, 0, 0)))
    nrm.normalize()
    bm = bmesh.new()
    rings = []
    sec = [(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)]
    for i, p in enumerate(path):
        nrm = (nrm - tans[i] * nrm.dot(tans[i])).normalized()
        bi = tans[i].cross(nrm)
        rings.append([bm.verts.new(p + u * nrm + v * bi) for u, v in sec])
    for j in range(len(rings) - 1):
        A, B = rings[j], rings[j + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((A[k], A[k2], B[k2], B[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return a._finish(role, bm, sw, recalc=True, sharp=40)


# ------------------------------------------------------------------ carrier letter cases
CASE_FR, CASE_CELL = "ps_frame", "laminate_post"


def case_section(a, tag, x0, x1, nx, nz, yf=-0.5, yb=0.5, z0=3.4, z1=6.8, sides=(True, True), label="paper_w"):
    """One case section: side panels, top cap, bottom, back, pigeonholes."""
    for s, on in zip((x0, x1), sides):
        if on:
            lo, hi = (s - 0.06, s) if s == x0 else (s, s + 0.06)
            bx(a, tag + "Side", (lo, yf - 0.02, z0 - 0.1), (hi, yb, z1 + 0.06), CASE_FR, bev=0.02)
    bx(a, tag + "Top", (x0 - 0.07, yf - 0.05, z1 + 0.02), (x1 + 0.07, yb + 0.01, z1 + 0.1), CASE_FR, bev=0.025)
    bx(a, tag + "Bottom", (x0 - 0.01, yf - 0.03, z0 - 0.1), (x1 + 0.01, yb, z0 - 0.015), CASE_FR, bev=0)
    bx(a, tag + "Back", (x0 - 0.01, yb - 0.04, z0 - 0.02), (x1 + 0.01, yb, z1 + 0.03), CASE_FR, bev=0)
    cells(a, tag, x0, x1, z0, z1, yf, yb - 0.04, nx, nz, CASE_CELL, label=label)


def case_stand(a, tag, x0, x1, yf=-0.5, yb=0.5, ztop=3.3, shelf=True, xs=None):
    """Steel stand under a case section: square legs with levelling feet, side rails, lower shelf."""
    for x in (xs if xs is not None else (x0 + 0.12, x1 - 0.12)):
        for y in (yf + 0.12, yb - 0.12):
            bx(a, tag + "Leg", (x - 0.055, y - 0.055, 0.05), (x + 0.055, y + 0.055, ztop + 0.02), "steel_dk",
               bev=0.015)
            foot(a, tag + "Foot", x, y, 0.08)
        if shelf:
            bx(a, tag + "RailY", (x - 0.04, yf + 0.1, 0.55), (x + 0.04, yb - 0.1, 0.65), "steel_dk", bev=0.012)
    if shelf:
        bx(a, tag + "LowShelf", (x0 + 0.06, yf + 0.07, 0.65), (x1 - 0.06, yb - 0.07, 0.71), CASE_FR, bev=0.015)
    bx(a, tag + "RailX", (x0 + 0.08, yb - 0.17, ztop - 0.12), (x1 - 0.08, yb - 0.07, ztop - 0.02), "steel_dk",
       bev=0.012)


def ledge(a, tag, x0, x1, y0, y1=-0.3, z=3.2):
    bx(a, tag + "Ledge", (x0, y0, z - 0.08), (x1, y1, z), CASE_CELL, bev=0.025)
    bx(a, tag + "LedgeEdge", (x0 - 0.005, y0 - 0.02, z - 0.1), (x1 + 0.005, y0 + 0.04, z + 0.005), "steel_dk",
       bev=0.012)
    for x in (x0 + 0.25, x1 - 0.25):   # brackets under the ledge back into the case bottom / legs
        prism(a, tag + "LedgeBracket", [(y0 + 0.15, z - 0.08), (y1 + 0.05, z - 0.08), (y1 + 0.05, z - 0.7)],
              x - 0.03, x + 0.03, "steel_dk", axis="x")


def letter_case(lib, name="PostLetterCase"):
    ang, WC, WG = 25, 1.32, 2.2
    with lib.asset(name, CAT, "Box",
                   notes="Carrier letter case: centre section 2.64 wide + two 2.2 wings angled 25 deg toward the "
                         "carrier, 8 rows of pigeonholes (3.4-6.8) with label lips, work ledge at 3.2, steel stand "
                         "with a lower shelf.") as a:
        case_section(a, "C", -WC, WC, 8, 8)
        case_stand(a, "C", -WC, WC)
        ledge(a, "C", -WC, WC, -1.35)
        letters(a, "CMail", -0.9, -0.2, -1.1, -0.85, 3.2, 3.42)
        for s in (1, -1):
            n0 = len(a.parts)
            xa, xb = (0.0, WG) if s > 0 else (-WG, 0.0)
            case_section(a, "W", xa, xb, 6, 8, sides=(s < 0, s > 0))
            case_stand(a, "W", xa, xb, shelf=False, xs=(s * (WG - 0.12),))
            ledge(a, "W", xa + (0.1 if s > 0 else 0.0), xb - (0.0 if s > 0 else 0.1), -1.0)
            p = Vector((0, -0.5, 0))
            xform(a, n0, Matrix.Translation((s * (WC + 0.06), 0, 0)) @ rot_about(-s * ang, p))
            # back wedge filler between the centre and the wing (triangle in plan)
            ca = math.radians(ang)
            px = s * (WC + 0.06)
            prism(a, "Filler", [(s * WC, -0.45), (s * WC, 0.5), (px + s * math.sin(ca) * 0.98, -0.5 + math.cos(ca) * 0.98)],
                  3.3, 6.9, CASE_FR)


def letter_case_l(lib, name="PostLetterCaseL"):
    with lib.asset(name, CAT, "Box",
                   notes="L-shaped carrier station: main case 5.2 wide (two sections, 8 rows) with a 3.0 return case "
                         "at 90 deg on the right forming an L around the carrier, corner unit, ledges at 3.2, route "
                         "header plates (blue with white cards: SurfaceGui targets for the route numbers).") as a:
        case_section(a, "M", -2.6, 2.6, 14, 7)
        bx(a, "MPartition", (-0.04, -0.53, 3.3), (0.04, 0.5, 6.86), CASE_FR, bev=0)
        case_stand(a, "M", -2.6, 2.6, xs=(-2.48, 0.0, 2.48))
        for xc in (-1.3, 1.3):
            bx(a, "MHeader", (xc - 0.75, -0.6, 6.86), (xc + 0.75, -0.48, 7.42), "post_blue", bev=0.03)
            bx(a, "MCard", (xc - 0.45, -0.625, 7.0), (xc + 0.45, -0.58, 7.34), "paper_w", bev=0)
        ledge(a, "M", -2.6, 2.6, -1.4)
        letters(a, "MMail", -1.8, -0.9, -1.15, -0.85, 3.2, 3.44, n=2)
        # return case: built along +X, turned -90 about its front-inner corner so it runs toward -Y facing -X
        n0 = len(a.parts)
        case_section(a, "R", 0.0, 2.9, 8, 7, sides=(False, True))
        case_stand(a, "R", 0.0, 2.9, shelf=False, xs=(2.78,))
        bx(a, "RHeader", (0.7, -0.6, 6.86), (2.2, -0.48, 7.42), "post_blue", bev=0.03)
        bx(a, "RCard", (1.0, -0.625, 7.0), (1.9, -0.58, 7.34), "paper_w", bev=0)
        ledge(a, "R", 0.84, 2.9, -1.4)
        xform(a, n0, Matrix.Translation((2.68, -0.56, 0)) @ Matrix.Rotation(R(-90), 4, "Z") @
              Matrix.Translation((0, 0.5, 0)))
        # corner unit fills the square behind the inside corner
        bx(a, "Corner", (2.63, -0.56, 3.3), (3.68, 0.5, 6.9), CASE_FR, bev=0.02)
        bx(a, "CornerCap", (2.58, -0.58, 6.88), (3.7, 0.52, 6.96), CASE_FR, bev=0.02)
        for y in (-0.4, 0.38):
            bx(a, "CornerLeg", (3.5, y - 0.055, 0.05), (3.61, y + 0.055, 3.32), "steel_dk", bev=0.015)
            foot(a, "CornerFoot", 3.555, y, 0.08)


def flats_case(lib, name="PostFlatsCase"):
    with lib.asset(name, CAT, "Box",
                   notes="Flats case for magazines and large envelopes: 4.2 wide, 5 x 5 big cells (3.3-6.6), 1.4 "
                         "deep, ledge at 3.2, steel stand with a lower shelf, a few flats in the cells.") as a:
        yf, yb = -0.7, 0.7
        case_section(a, "F", -2.1, 2.1, 5, 5, yf=yf, yb=yb, z0=3.3, z1=6.6)
        case_stand(a, "F", -2.1, 2.1, yf=yf, yb=yb, ztop=3.2)
        ledge(a, "F", -2.1, 2.1, -1.4, -0.45, z=3.12)
        for i, (c, r, sw) in enumerate(((0, 0, "manila"), (2, 1, "kraft"), (3, 3, "manila"), (1, 4, "paper_w"),
                                        (4, 2, "mailer_y"), (0, 3, "manila"))):
            x = -2.1 + 0.84 * c + 0.42
            z = 3.3 + 0.66 * r + 0.01
            bx(a, f"Flat{i}", (x - 0.3, yf + 0.15, z), (x + 0.3, yb - 0.15, z + 0.04 + 0.03 * (i % 2)), sw, bev=0.01)


def pigeonhole_shelf(lib, name="PostPigeonholeShelf"):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Wall-mounted oak pigeonhole shelf 4.0 x 2.5, 1.0 deep, 8 x 4 cells with label lips, hung "
                         "on a french cleat (back = wall). Mount with the bottom at ~3.6.") as a:
        x0, x1, z0, z1, yf, yb = -2.0, 2.0, 0.0, 2.4, -1.0, 0.0
        for s in (x0, x1):
            lo, hi = (s - 0.08, s) if s == x0 else (s, s + 0.08)
            bx(a, "Side", (lo, yf, z0 - 0.08), (hi, yb, z1 + 0.08), "oak", bev=0.025)
        bx(a, "Top", (x0 - 0.1, yf - 0.03, z1 + 0.05), (x1 + 0.1, yb, z1 + 0.14), "oak", bev=0.03)
        bx(a, "Bottom", (x0, yf, z0 - 0.08), (x1, yb, z0 + 0.0), "oak", bev=0.02)
        bx(a, "Back", (x0, yb - 0.05, z0), (x1, yb, z1), "oak", bev=0)
        cells(a, "P", x0, x1, z0, z1, yf, yb - 0.05, 8, 4, "oak", t=0.045, top_shelf=False)
        bx(a, "Cleat", (x0 + 0.2, yb - 0.02, z1 - 0.35), (x1 - 0.2, yb + 0.06, z1 - 0.12), "wood_dk", bev=0.015)
        letters(a, "Mail", -1.85, -1.25, -0.8, -0.2, 0.02, 0.3)
        letters(a, "Mail", 0.55, 0.88, -0.75, -0.25, 1.22, 1.45)


# ------------------------------------------------------------------ sorting table
def sorting_table(lib, name="PostSortingTable"):
    with lib.asset(name, CAT, "Box",
                   notes="Sorting table 6 x 3: slanted top (3.2 at the front, 3.6 at the back) with a front stop lip, "
                         "back riser with a small shelf, steel legs and a lower shelf.") as a:
        W, y0, y1 = 3.0, -1.5, 1.3
        zf, zb = 3.2, 3.6
        tilt = math.atan2(zb - zf, y1 - y0)
        L = math.hypot(zb - zf, y1 - y0)
        cz = (zf + zb) / 2 - 0.05
        cb(a, "Top", (0, (y0 + y1) / 2, cz), (2 * W, L, 0.1), "laminate_post", bev=0.03, rot=(tilt, 0, 0))
        cb(a, "TopEdge", (0, y0 + 0.01, zf - 0.05), (2 * W + 0.02, 0.06, 0.14), "steel_dk", bev=0.015,
           rot=(tilt, 0, 0))
        cb(a, "Lip", (0, y0 + 0.12, zf + 0.06), (2 * W - 0.1, 0.05, 0.14), "steel", bev=0.012)
        # side aprons under the slanted top
        slope = math.tan(tilt)

        def under(y):   # underside of the slanted top at y, plus a little so supports go into it
            return cz - 0.05 / math.cos(tilt) + (y - (y0 + y1) / 2) * slope + 0.02
        for s in (-1, 1):
            prism(a, "Apron", [(y0 + 0.1, under(y0 + 0.1)), (y1 - 0.05, under(y1 - 0.05)), (y1 - 0.05, zb - 0.45),
                               (y0 + 0.1, zf - 0.45)], s * W - 0.15 * s - 0.03, s * W - 0.15 * s + 0.03, "steel_dk",
                  axis="x")
        for x in (-W + 0.15, W - 0.15):
            for y, zt in ((y0 + 0.18, under(y0 + 0.18)), (y1 - 0.12, under(y1 - 0.12))):
                bx(a, "Leg", (x - 0.06, y - 0.06, 0.06), (x + 0.06, y + 0.06, zt), "steel_dk", bev=0.015)
                foot(a, "Foot", x, y, 0.09)
        bx(a, "LowShelf", (-W + 0.08, y0 + 0.1, 0.7), (W - 0.08, y1 - 0.05, 0.77), "laminate_post", bev=0.02)
        for y in (y0 + 0.18, y1 - 0.12):
            bx(a, "ShelfRail", (-W + 0.1, y - 0.04, 0.62), (W - 0.1, y + 0.04, 0.72), "steel_dk", bev=0.012)
        # back riser with a top shelf
        bx(a, "Riser", (-W + 0.05, y1 - 0.08, zb - 0.1), (W - 0.05, y1 + 0.0, zb + 1.1), "laminate_post", bev=0.02)
        bx(a, "RiserShelf", (-W + 0.05, y1 - 0.55, zb + 1.05), (W - 0.05, y1 + 0.0, zb + 1.13), "laminate_post",
           bev=0.02)
        for x in (-W + 0.3, 0.0, W - 0.3):
            prism(a, "RiserBracket", [(y1 - 0.5, zb + 1.05), (y1 - 0.08, zb + 1.05), (y1 - 0.08, zb + 0.6)],
                  x - 0.025, x + 0.025, "steel_dk", axis="x")
        # mail on the top: a stack and a rubber-banded bundle on the riser shelf
        n0 = len(a.parts)
        bx(a, "Stack", (-1.6, -0.6, 0.0), (-0.9, -0.15, 0.28), "paper_w", bev=0.01)
        bx(a, "StackBand", (-1.32, -0.62, -0.01), (-1.26, -0.13, 0.29), "rubber_band", bev=0)
        bx(a, "Flat", (0.6, -0.9, 0.0), (1.5, -0.25, 0.05), "manila", bev=0.01)
        ztop0 = cz + 0.05 / math.cos(tilt) - (y0 + y1) / 2 * slope - 0.005
        xform(a, n0, Matrix.Translation((0, 0, ztop0)) @ Matrix.Rotation(tilt, 4, "X"))
        letters(a, "ShelfMail", 1.0, 1.9, y1 - 0.45, y1 - 0.12, zb + 1.13, zb + 1.38, n=2)


# ------------------------------------------------------------------ hamper, U-cart, tray rack, sack rack
def bag(a, role, cx, cy, ztop, hx, hy, depth, sw, wall=0.035, sag=0.1, k=3, bottom_r=0.25):
    """Open fabric bag hanging from its rim at ztop: straight-ish sides bellying out a little, rounded bottom."""
    zb = ztop - depth
    out = [RR(hx - bottom_r, hy - bottom_r, 0.1, zb, cx, cy),
           RR(hx - bottom_r * 0.3, hy - bottom_r * 0.3, 0.2, zb + bottom_r * 0.45, cx, cy),
           RR(hx + sag, hy + sag * 0.7, 0.24, zb + depth * 0.45, cx, cy),
           RR(hx + sag * 0.4, hy + sag * 0.3, 0.2, ztop - 0.25, cx, cy),
           RR(hx, hy, 0.15, ztop, cx, cy)]
    inn = [RR(s[0] - wall, s[1] - wall, max(s[2] - wall, 0.04), s[3] - (wall if i == 0 else 0), cx, cy)
           for i, s in enumerate(out)]
    secs = out + inn[::-1]
    return loft(a, role, secs, sw, k=k, cap0=True, cap1=True)


def hamper(lib, name="PostHamperCanvas"):
    with lib.asset(name, CAT, "Box",
                   notes="Canvas mail hamper (BMC style) 4.2 x 2.8 x 3.3: canvas bag hemmed over a steel tube frame, "
                         "four swivel casters (r 0.2). Push from either end. Collision Box.") as a:
        hx, hy, zt, zf = 1.95, 1.25, 3.2, 0.62
        bag(a, "Bag", 0, 0, zt + 0.02, hx - 0.03, hy - 0.03, zt + 0.02 - zf - 0.035, "canvas", sag=0.02, bottom_r=0.2)
        # frame: top rim, corner posts, base frame + cross bars
        corners = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
        for z in (zt, zf):
            for i in range(4):
                p, q = corners[i], corners[(i + 1) % 4]
                rod(a, "Rail", (p[0], p[1], z), (q[0], q[1], z), 0.055, "steel", seg=8)
        for x, y in corners:
            rod(a, "Post", (x, y, zf - 0.06), (x, y, zt + 0.06), 0.055, "steel", seg=8)
        for x in (-0.65, 0.65):
            rod(a, "Cross", (x, -hy, zf), (x, hy, zf), 0.045, "steel", seg=8)
        for x in (-hx, hx):  # push handles at both ends, above the rim
            bent_pipe(a, "Handle", [(x, -hy + 0.3, zt), (x + math.copysign(0.25, x), -hy + 0.3, zt + 0.25),
                                    (x + math.copysign(0.25, x), hy - 0.3, zt + 0.25), (x, hy - 0.3, zt)],
                      0.045, 0.12, "steel", seg=8, nb=3)
        # hem: canvas_dk band folded over the top rim
        for (lo, hi) in (((-hx - 0.08, -hy - 0.08), (hx + 0.08, -hy + 0.06)), ((-hx - 0.08, hy - 0.06), (hx + 0.08, hy + 0.08)),
                         ((-hx - 0.08, -hy + 0.06), (-hx + 0.06, hy - 0.06)), ((hx - 0.06, -hy + 0.06), (hx + 0.08, hy - 0.06))):
            bx(a, "Hem", (lo[0], lo[1], zt - 0.22), (hi[0], hi[1], zt + 0.08), "canvas_dk", bev=0.03)
        bx(a, "Tag", (-0.35, -hy - 0.1, zt - 0.6), (0.35, -hy - 0.065, zt - 0.15), "paper_w", bev=0.01)
        for x, y in corners:
            caster(a, f"C{x > 0:d}{y > 0:d}", x * 0.93, y * 0.88, zf - 0.03, r=0.2)
        for x, y in corners:  # gusset plates from the frame corner over the caster plates
            bx(a, "Gusset", (min(x, x * 0.93) - 0.03, min(y, y * 0.88) - 0.03, zf - 0.05),
               (max(x, x * 0.93) + 0.03, max(y, y * 0.88) + 0.03, zf + 0.02), "steel_dk", bev=0)


def wire_deck(a, tag, x0, x1, y0, y1, z, n=8):
    """Wire shelf: round perimeter frame, flat slats along X, two cross supports."""
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        p, q = c[i], c[(i + 1) % 4]
        rod(a, tag + "Frame", (p[0], p[1], z), (q[0], q[1], z), 0.035, "steel", seg=6)
    for i in range(1, n):
        y = y0 + (y1 - y0) * i / n
        bx(a, tag + "Slat", (x0 - 0.02, y - 0.015, z - 0.025), (x1 + 0.02, y + 0.015, z + 0.02), "steel", bev=0)
    for x in (x0 + (x1 - x0) / 3, x0 + 2 * (x1 - x0) / 3):
        bx(a, tag + "Support", (x - 0.02, y0, z - 0.07), (x + 0.02, y1, z - 0.02), "steel", bev=0)


def u_cart(lib, name="PostUCart"):
    with lib.asset(name, CAT, "Box",
                   notes="Wire U-cart 3.9 x 2.2 x 3.6: two U-shaped end handles, two wire shelves (0.55 and 2.2), "
                         "four casters (r 0.17), a mail tray on the top shelf.") as a:
        hx, hy = 1.8, 0.95
        for x in (-hx, hx):
            bent_pipe(a, "U", [(x, -hy, 0.5), (x, -hy, 3.5), (x, hy, 3.5), (x, hy, 0.5)], 0.055, 0.3, "steel",
                      seg=8, nb=4)
            for z in (1.35, 2.9):
                rod(a, "EndBar", (x, -hy, z), (x, hy, z), 0.03, "steel", seg=6)
        for z in (0.55, 2.2):
            wire_deck(a, f"D{z}", -hx, hx, -hy, hy, z)
        for x, y in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
            caster(a, "C", x * 0.92, y * 0.85, 0.47, r=0.17)
            bx(a, "Mount", (min(x, x * 0.92) - 0.06, min(y, y * 0.85) - 0.06, 0.45),
               (max(x, x * 0.92) + 0.06, max(y, y * 0.85) + 0.06, 0.53), "steel_dk", bev=0)
        tray(a, "Tray", -0.6, 0, 2.22, 0.95, 0.55, 0.45, "post_white")
        letters(a, "Mail", -1.4, 0.2, -0.3, 0.3, 2.255, 2.6, n=2)
        parcel(a, "Box", (0.95, -0.1, 0.565), (1.0, 0.9, 0.7))


def tray_rack(lib, name="PostTrayRack"):
    with lib.asset(name, CAT, "Box",
                   notes="Rolling tray rack 2.8 x 1.8 x 5.6: steel posts, six levels of angle rails, each holding a "
                         "white mail tray of letters (top tray empty), four casters.") as a:
        hx, hy = 1.35, 0.85
        for x in (-hx, hx):
            for y in (-hy, hy):
                bx(a, "Post", (x - 0.06, y - 0.06, 0.4), (x + 0.06, y + 0.06, 5.6), "ps_frame", bev=0.015)
                caster(a, "C", x, y, 0.42, r=0.16)
            for z in (0.52, 5.55):
                bx(a, "EndRail", (x - 0.05, -hy, z - 0.06), (x + 0.05, hy, z + 0.06), "ps_frame", bev=0.012)
        for y in (-hy, hy):
            for z in (0.52, 5.55):
                bx(a, "SideRail", (-hx, y - 0.05, z - 0.06), (hx, y + 0.05, z + 0.06), "ps_frame", bev=0.012)
        for x in (-hx, hx):  # diagonal brace on each end
            cb(a, "Brace", (x, 0, 1.3), (0.04, 0.04, 2.3), "ps_frame", bev=0, rot=(math.atan2(2 * hy, 1.5), 0, 0))
        for i in range(6):
            z = 0.75 + i * 0.8
            for s in (-1, 1):  # angle rails along Y on each end, trays slide in from the front
                ax0, ax1 = sorted((s * hx, s * (hx - 0.3)))
                bx(a, "Angle", (ax0, -hy, z - 0.04), (ax1, hy, z), "steel", bev=0)
            tray(a, "Tray", 0, 0, z, 1.15, 0.72, 0.5, "post_white")
            if i < 5:
                letters(a, f"Mail{i}", -0.95 + 0.1 * (i % 2), 0.95 - 0.25 * (i % 3), -0.5, 0.5, z + 0.04,
                        z + 0.42 + 0.04 * (i % 2), n=(i % 3))


def sack_rack(lib, name="PostSackRack"):
    with lib.asset(name, CAT, "Box",
                   notes="Three-bay sack rack 5.6 x 2.4 x 4.4: tube frame on feet, open canvas mail sacks held on "
                         "front and back hooks, manila tags. Sacks are not separate parts.") as a:
        hx, hy, zt = 2.7, 1.05, 4.2
        for x in (-hx, hx):
            for y in (-hy, hy):
                rod(a, "Post", (x, y, 0.05), (x, y, zt + 0.05), 0.07, "steel", seg=8)
                bx(a, "FootPlate", (x - 0.15, y - 0.15, 0.0), (x + 0.15, y + 0.15, 0.06), "steel_dk", bev=0.01)
            rod(a, "Base", (x, -hy, 0.35), (x, hy, 0.35), 0.06, "steel", seg=8)
        for y in (-hy, hy):
            rod(a, "TopRail", (-hx - 0.05, y, zt), (hx + 0.05, y, zt), 0.06, "steel", seg=8)
            rod(a, "LowRail", (-hx, y, 0.35), (hx, y, 0.35), 0.05, "steel", seg=8)
        for x in (-hx, -0.9, 0.9, hx):
            rod(a, "Cross", (x, -hy - 0.04, zt), (x, hy + 0.04, zt), 0.05, "steel", seg=8)
        for i, xc in enumerate((-1.8, 0.0, 1.8)):
            dep = (2.7, 3.2, 2.4)[i]
            bag(a, f"Sack{i}", xc, 0, zt - 0.08, 0.75, 0.95, dep, "canvas", sag=0.12, bottom_r=0.35)
            for y in (-1, 1):
                bx(a, "Hem", (xc - 0.79, y * 0.98 - 0.05, zt - 0.3), (xc + 0.79, y * 0.98 + 0.05, zt - 0.04),
                   "canvas_dk", bev=0.02)
                bent_pipe(a, "Hook", [(xc, y * hy, zt + 0.05), (xc, y * (hy - 0.12), zt + 0.05),
                                      (xc, y * (hy - 0.12), zt - 0.22)], 0.025, 0.05, "steel_dk", seg=6, nb=2)
            bx(a, "Tag", (xc - 0.25, -1.09, zt - 0.8), (xc + 0.15, -1.06, zt - 0.5), "manila", bev=0.008)
            rod(a, "TagString", (xc - 0.05, -1.075, zt - 0.53), (xc - 0.05, -1.0, zt - 0.2), 0.012, "paper_w", seg=4)


# ------------------------------------------------------------------ machines
def letter_sorter(lib, name="PostLetterSorter"):
    with lib.asset(name, CAT, "Box",
                   notes="Delivery bar code sorter (DBCS) style letter sorting machine, game length 22 (real ones "
                         "are 3x longer): feeder at the -X end with a letter stack on the feed belt and an operator "
                         "screen, reader / transport housing on top with a clear cover, 3 tiers x 22 bin pockets on "
                         "the front with label lips and some mail, status light tower. Hero prop.") as a:
        X0, X1 = -7.0, 11.0
        yf, yb = -1.2, 1.2
        # base cabinet: kick plate, white panels, blue band
        bx(a, "Kick", (X0 - 4.0 + 0.1, yf + 0.1, 0.0), (X1 - 0.1, yb - 0.1, 0.25), "black", bev=0.02)
        bx(a, "Base", (X0, yf, 0.22), (X1, yb, 1.4), "post_white", bev=0.04)
        bx(a, "Band", (X0 - 0.01, yf - 0.02, 1.25), (X1 + 0.01, yb + 0.02, 1.4), "post_blue", bev=0.015)
        for i in range(6):   # door seams
            x = X0 + (X1 - X0) * (i + 1) / 7
            bx(a, "Seam", (x - 0.02, yf - 0.012, 0.3), (x + 0.02, yf + 0.01, 1.2), "steel_dk", bev=0)
        # bins: 3 tiers on the front, 22 columns
        z0, z1 = 1.42, 4.42
        bx(a, "BinBack", (X0, 0.05, z0 - 0.1), (X1, 0.15, z1 + 0.05), "plastic_g", bev=0.02)
        bx(a, "BinSideL", (X0 - 0.06, yf + 0.1, z0 - 0.1), (X0, 0.1, z1 + 0.05), "post_white", bev=0.02)
        bx(a, "BinSideR", (X1, yf + 0.1, z0 - 0.1), (X1 + 0.06, 0.1, z1 + 0.05), "post_white", bev=0.02)
        cells(a, "B", X0, X1, z0, z1, yf + 0.1, 0.06, 22, 3, "post_white", t=0.05, label="paper_w", lip=0.12)
        import random
        rnd = random.Random(7)
        cw = (X1 - X0) / 22
        for t in range(3):
            for c in rnd.sample(range(22), 5):
                x = X0 + cw * c
                h = 0.35 + rnd.random() * 0.4
                bx(a, "Mail", (x + 0.1, yf + 0.35, z0 + t + 0.02), (x + cw - 0.1, 0.0, z0 + t + 0.02 + h), "paper_w",
                   bev=0.01)
        # columns up from the base to the top housing at the back
        # rear panel, top transport housing, clear cover
        bx(a, "Rear", (X0, 0.15, 1.38), (X1, yb, 5.0), "post_white", bev=0.03)
        for i in range(4):
            x = X0 + 1.5 + i * 4.5
            for k in range(3):
                bx(a, "Vent", (x, yb - 0.01, 2.4 + k * 0.25), (x + 1.4, yb + 0.02, 2.5 + k * 0.25), "plastic_g", bev=0)
        bx(a, "Housing", (X0 - 0.1, -0.6, 5.0), (X1 + 0.1, yb, 5.9), "post_white", bev=0.05)
        bx(a, "HousingBand", (X0 - 0.11, -0.62, 5.7), (X1 + 0.11, yb + 0.02, 5.82), "post_blue", bev=0.015)
        bx(a, "Track", (X0, -1.0, 4.42), (X1, -0.55, 4.54), "blk_metal", bev=0.01)
        bx(a, "Cover", (X0 + 0.05, -1.05, 4.54), (X1 - 0.05, -0.58, 5.1), "glass", bev=0.02)
        bx(a, "CoverEdge", (X0 + 0.04, -1.08, 4.42), (X1 - 0.04, -0.98, 4.6), "post_blue", bev=0.015)
        # feeder: cabinet, feed deck with belt and letter stack, paddle, operator screen
        F0 = X0 - 4.0
        bx(a, "FeedCab", (F0, yf, 0.22), (X0 + 0.02, yb, 3.2), "post_white", bev=0.04)
        bx(a, "FeedBand", (F0 - 0.01, yf - 0.02, 3.0), (X0, yb + 0.02, 3.12), "post_blue", bev=0.015)
        bx(a, "FeedDeck", (F0 - 0.05, yf - 0.1, 3.2), (X0 + 0.02, yb, 3.32), "ps_frame", bev=0.03)
        bx(a, "FeedBelt", (F0 + 0.3, -0.7, 3.32), (X0 - 0.1, -0.3, 3.36), "black", bev=0)
        bx(a, "FeedWall", (F0 + 0.2, -0.3, 3.3), (X0 + 0.02, -0.15, 4.0), "ps_frame", bev=0.02)
        bx(a, "FeedStack", (F0 + 1.0, -0.66, 3.35), (F0 + 2.6, -0.32, 3.92), "paper_w", bev=0.01)
        for i, x in enumerate((F0 + 1.3, F0 + 2.0)):
            bx(a, f"FeedFlat{i}", (x, -0.64, 3.36), (x + 0.04, -0.34, 3.98), "manila", bev=0)
        bx(a, "Paddle", (F0 + 2.65, -0.72, 3.36), (F0 + 2.75, -0.28, 4.05), "post_red", bev=0.02)
        rod(a, "PaddleArm", (F0 + 2.7, -0.3, 3.95), (F0 + 2.7, -0.12, 3.95), 0.03, "steel", seg=6)
        bx(a, "Transfer", (X0 - 0.5, -0.4, 3.32), (X0 + 0.1, 0.4, 5.0), "post_white", bev=0.03)
        rod(a, "ArmPole", (F0 + 0.4, 0.8, 3.3), (F0 + 0.4, 0.8, 5.1), 0.06, "steel", seg=8)
        bx(a, "Arm", (F0 + 0.35, -0.03, 5.0), (F0 + 0.45, 0.85, 5.1), "steel", bev=0.01)
        bx(a, "Screen", (F0 + 0.0, -0.08, 4.6), (F0 + 0.9, 0.0, 5.3), "black", bev=0.03)
        bx(a, "ScreenGlass", (F0 + 0.06, -0.1, 4.66), (F0 + 0.84, -0.07, 5.24), "screen", bev=0)
        bx(a, "EStop", (F0 - 0.1, -0.95, 2.4), (F0 + 0.0, -0.65, 2.7), "ps_warn", bev=0.01)
        rod(a, "EStopBtn", (F0 - 0.08, -0.8, 2.55), (F0 - 0.2, -0.8, 2.55), 0.1, "post_red", seg=10)
        light_tower(a, "Tower", X1 - 0.4, 0.6, 5.9)


def flat_sorter(lib, name="PostFlatSorter"):
    with lib.asset(name, CAT, "Box",
                   notes="Flat sorting machine section, game length 16 (a module: place several in a row): steel "
                         "columns carry an overhead carrier track (blue beam, white housing) at 6.4-7.4; two tiers of "
                         "tilted flat bins (12 each) with labels and flats; flat tubs on the base shelf.") as a:
        X0, X1 = -8.0, 8.0
        for x in (X0 + 0.25, 0.0, X1 - 0.25):
            bx(a, "Column", (x - 0.18, 0.5, 0.0), (x + 0.18, 0.86, 6.45), "ps_frame", bev=0.03)
            bx(a, "ColumnFoot", (x - 0.35, 0.3, 0.0), (x + 0.35, 1.05, 0.1), "steel_dk", bev=0.02)
            bx(a, "Arm", (x - 0.12, -1.3, 6.0), (x + 0.12, 0.86, 6.4), "ps_frame", bev=0.02)
        bx(a, "Beam", (X0, -1.5, 6.4), (X1, 0.9, 6.8), "post_blue_dk", bev=0.04)
        bx(a, "Housing", (X0 + 0.05, -1.45, 6.8), (X1 - 0.05, 0.85, 7.45), "post_white", bev=0.05)
        bx(a, "Stripe", (X0 + 0.04, -1.47, 7.0), (X1 - 0.04, 0.87, 7.12), "post_red", bev=0.01)
        # carriers hanging under the beam: clips holding flats
        for i in range(10):
            x = X0 + 0.9 + i * 1.6
            bx(a, "Carrier", (x - 0.25, -1.1, 5.75), (x + 0.25, -0.75, 6.4), "plastic_g", bev=0.02)
            if i % 3 != 1:
                bx(a, "CarrierFlat", (x - 0.4, -0.95, 4.9), (x + 0.4, -0.9, 5.8), ("manila", "paper_w", "kraft")[i % 3],
                   bev=0.01)
        # bin frame: back plane, two tiers of tilted bins
        bx(a, "BinBack", (X0, 0.35, 0.9), (X1, 0.52, 4.8), "post_white", bev=0.03)
        bx(a, "BaseShelf", (X0, -1.0, 0.45), (X1, 0.52, 0.55), "ps_frame", bev=0.02)
        for x in (X0 + 0.25, -4.0, 0.0, 4.0, X1 - 0.25):
            bx(a, "ShelfLeg", (x - 0.06, -0.95, 0.0), (x + 0.06, -0.83, 0.5), "steel_dk", bev=0.01)
        tilt = R(18)
        for t, zt in enumerate((2.0, 3.6)):
            n0 = len(a.parts)
            # tier built level (front at y = -1.3), then tilted back about the back-bottom edge
            bx(a, "BinFloor", (X0 + 0.05, -1.3, 0.0), (X1 - 0.05, 0.0, 0.06), "post_white", bev=0.02)
            bx(a, "BinLip", (X0 + 0.05, -1.36, 0.0), (X1 - 0.05, -1.28, 0.35), "post_blue", bev=0.02)
            bx(a, "BinLabel", (X0 + 0.2, -1.375, 0.1), (X1 - 0.2, -1.355, 0.28), "paper_w", bev=0)
            for i in range(13):
                x = X0 + 0.05 + (X1 - X0 - 0.1) * i / 12
                bx(a, "BinDiv", (x - 0.03, -1.28, 0.05), (x + 0.03, 0.0, 1.1), "plastic_g", bev=0)
            for i in (1, 4, 5, 9, 10):
                x = X0 + 0.05 + (X1 - X0 - 0.1) * (i + 0.5) / 12
                bx(a, "BinFlat", (x - 0.45, -1.2, 0.06), (x + 0.45, -0.1, 0.14 + 0.05 * (i % 2)),
                   ("manila", "paper_w", "mailer_y")[i % 3], bev=0.01)
            xform(a, n0, Matrix.Translation((0, 0.38, zt)) @ Matrix.Rotation(tilt, 4, "X"))
            # brackets carrying the tier back to the bin back plane
            for x in (X0 + 0.4, 0.0, X1 - 0.4):
                yl = -1.1
                fy, fz = 0.38 + yl * math.cos(tilt), zt + yl * math.sin(tilt)
                prism(a, "TierBracket", [(fy, fz + 0.02), (0.38, zt + 0.02), (0.38, zt - 0.5)], x - 0.04,
                      x + 0.04, "steel_dk", axis="x")
        for i, x in enumerate((-6.0, -2.0, 2.0, 6.0)):
            tray(a, "Tub", x, -0.25, 0.55, 1.3, 0.6, 0.55, "post_blue", k=2)
            if i % 2 == 0:
                bx(a, "TubFlats", (x - 1.1, -0.65, 0.58), (x + 1.1, 0.15, 0.85), "manila", bev=0.01)
        light_tower(a, "Tower", X1 - 0.5, 0.0, 7.45)


def facer_canceller(lib, name="PostFacerCanceller"):
    with lib.asset(name, CAT, "Box",
                   notes="Facer-canceller, game length 18: hopper with a mail pile at the -X end, white cabinet with "
                         "door seams and blue band, transport channel on top under a clear cover, black canceller "
                         "head with ink drum and warning label, five stacker pockets with letters at the +X end, "
                         "control pedestal with stop button, reject bin, light tower. Hero prop.") as a:
        X0, X1, yf, yb = -9.0, 9.0, -1.3, 1.3
        bx(a, "Kick", (X0 + 0.1, yf + 0.1, 0.0), (X1 - 0.1, yb - 0.1, 0.25), "black", bev=0.02)
        bx(a, "Cab", (X0, yf, 0.22), (X1, yb, 3.0), "post_white", bev=0.05)
        bx(a, "Band", (X0 - 0.01, yf - 0.02, 2.7), (X1 + 0.01, yb + 0.02, 2.85), "post_blue", bev=0.015)
        for i in range(8):
            x = X0 + (X1 - X0) * (i + 1) / 9
            bx(a, "Seam", (x - 0.02, yf - 0.012, 0.35), (x + 0.02, yf + 0.01, 2.6), "steel_dk", bev=0)
            bx(a, "Latch", (x - 0.2, yf - 0.03, 1.5), (x - 0.08, yf + 0.01, 1.8), "plastic_g", bev=0.01)
        bx(a, "Deck", (X0 + 3.0, yf - 0.05, 3.0), (X1, yb, 3.1), "ps_frame", bev=0.02)
        # transport channel: two walls with a belt between, clear cover
        bx(a, "ChanBack", (X0 + 3.0, -0.1, 3.1), (X1 - 0.1, 0.15, 4.0), "ps_frame", bev=0.02)
        bx(a, "ChanFront", (X0 + 3.0, -0.75, 3.1), (X1 - 4.0, -0.6, 3.6), "ps_frame", bev=0.02)
        bx(a, "ChanBelt", (X0 + 3.0, -0.6, 3.1), (X1 - 0.1, -0.1, 3.14), "black", bev=0)
        for c0, c1 in ((X0 + 3.1, X0 + 7.15), (X0 + 8.85, X1 - 4.1)):
            bx(a, "Cover", (c0, -0.85, 3.6), (c1, 0.15, 3.65), "glass", bev=0.01)
        for x in (X0 + 3.2, X0 + 6.5, X1 - 4.25):
            bx(a, "CoverPost", (x - 0.05, -0.85, 3.1), (x + 0.05, -0.75, 3.62), "steel_dk", bev=0.01)
        for x in (X0 + 4.0, X0 + 5.5, X0 + 9.6):
            bx(a, "MailInChan", (x, -0.5, 3.14), (x + 0.07, -0.2, 3.62), "paper_w", bev=0)
        # hopper at the feed end
        bx(a, "HopperBase", (X0 + 0.05, yf + 0.1, 3.0), (X0 + 3.0, yb - 0.1, 3.15), "ps_frame", bev=0.02)
        tray(a, "Hopper", X0 + 1.5, 0.0, 3.15, 1.4, 1.1, 0.9, "post_white", k=2)
        bx(a, "HopperBand", (X0 + 0.08, -1.16, 3.75), (X0 + 2.92, -1.08, 3.9), "post_blue", bev=0.01)
        for i in range(7):
            x = X0 + 0.5 + i * 0.32
            bx(a, "Pile", (x, -0.8 + 0.06 * (i % 3), 3.2), (x + 0.3, 0.7 - 0.07 * (i % 2), 3.55 + 0.1 * (i % 3)),
               ("paper_w", "paper_w", "manila", "paper_w", "kraft")[i % 5], bev=0.01, rot=(0, R(8 * (i % 3 - 1)), 0))
        # canceller head
        hx = X0 + 8.0
        bx(a, "Head", (hx - 0.8, -0.1, 3.1), (hx + 0.8, 1.2, 4.6), "blk_metal", bev=0.05)
        a.lathe("InkDrum", [(0, 0), (0.24, 0), (0.24, 0.6), (0, 0.6)], "black", seg=16, loc=(hx, -0.33, 3.12))
        rod(a, "DrumHub", (hx, -0.33, 3.7), (hx, -0.33, 3.88), 0.1, "steel", seg=8)
        bx(a, "HeadArm", (hx - 0.1, -0.45, 3.8), (hx + 0.1, -0.05, 3.95), "blk_metal", bev=0.02)
        bx(a, "Warn", (hx - 0.4, -0.115, 4.0), (hx + 0.4, -0.09, 4.4), "ps_warn", bev=0.008)
        # stacker pockets at the output end
        for i in range(5):
            x = X1 - 3.8 + i * 0.75
            tray(a, f"Stacker{i}", 0, 0, 0, 0.33, 0.45, 0.9, "post_white", k=2, wall=0.03,
                 M=Matrix.Translation((x, -0.75, 3.08)) @ Matrix.Rotation(R(-10), 4, "X"))
            bx(a, f"StackMail{i}", (x - 0.22, -1.05, 3.13), (x + 0.22, -0.5, 3.4 + 0.12 * (i % 3)), "paper_w",
               bev=0.01, rot=(R(-10), 0, 0))
        # control pedestal and reject bin
        bx(a, "Pedestal", (X0 + 3.2, yf - 0.55, 0.0), (X0 + 3.5, yf - 0.25, 3.3), "ps_frame", bev=0.03)
        bx(a, "PedestalFoot", (X0 + 3.05, yf - 0.7, 0.0), (X0 + 3.65, yf - 0.1, 0.08), "steel_dk", bev=0.02)
        bx(a, "Panel", (X0 + 2.95, yf - 0.85, 3.3), (X0 + 3.75, yf - 0.15, 3.65), "panel_dk", bev=0.03,
           rot=(R(-20), 0, 0))
        rod(a, "StopBtn", (X0 + 3.15, yf - 0.55, 3.6), (X0 + 3.15, yf - 0.62, 3.78), 0.09, "post_red", seg=10)
        rod(a, "GoBtn", (X0 + 3.45, yf - 0.55, 3.6), (X0 + 3.45, yf - 0.6, 3.72), 0.06, "ps_led_g", seg=8)
        bx(a, "PanelScreen", (X0 + 3.3, yf - 0.7, 3.6), (X0 + 3.68, yf - 0.4, 3.68), "screen", bev=0,
           rot=(R(-20), 0, 0))
        tray(a, "Reject", X1 - 0.8, -1.8, 0.0, 0.6, 0.45, 1.2, "post_blue", k=2)
        light_tower(a, "Tower", X1 - 0.5, 0.7, 3.1, h=1.6)


def tray_conveyor(lib, name="PostTrayConveyor"):
    with lib.asset(name, CAT, "Box",
                   notes="Short roller conveyor for mail trays, 8.0 x 1.9, rollers at 3.0: channel side rails, 16 "
                         "rollers, two leg frames with braces, end stops, two trays of letters on it.") as a:
        hx, hw, zt = 4.0, 0.8, 3.0
        for s in (-1, 1):
            bx(a, "Rail", (-hx, s * hw - 0.05, zt - 0.3), (hx, s * hw + 0.05, zt + 0.05), "ps_frame", bev=0.015)
        for i in range(16):
            x = -hx + 0.25 + i * (2 * hx - 0.5) / 15
            rod(a, "Roller", (x, -hw + 0.04, zt - 0.08), (x, hw - 0.04, zt - 0.08), 0.085, "steel", seg=8)
        for x in (-hx + 0.4, hx - 0.4):
            for s in (-1, 1):
                bx(a, "Leg", (x - 0.06, s * hw - 0.06, 0.06), (x + 0.06, s * hw + 0.06, zt - 0.25), "steel_dk",
                   bev=0.015)
                foot(a, "Foot", x, s * hw, 0.09)
            bx(a, "Brace", (x - 0.04, -hw, 0.8), (x + 0.04, hw, 0.9), "steel_dk", bev=0.01)
        bx(a, "BraceX", (-hx + 0.4, -0.04, 0.85), (hx - 0.4, 0.04, 0.93), "steel_dk", bev=0.01)
        for x in (-hx, hx):
            bx(a, "Stop", (x - 0.06 if x > 0 else x, -hw, zt - 0.05), (x if x > 0 else x + 0.06, hw, zt + 0.3),
               "post_red", bev=0.02)
        for i, x in enumerate((-1.8, 1.4)):
            tray(a, f"Tray{i}", x, 0, zt - 0.005, 1.15, 0.62, 0.5, "post_white")
            letters(a, f"Mail{i}", x - 0.95, x + 0.6 + 0.3 * i, -0.45, 0.45, zt + 0.03, zt + 0.42, n=1 + i)


def meter_machine(lib, name="PostMeterMachine"):
    with lib.asset(name, CAT, "Box",
                   notes="Tabletop postage meter 2.0 x 1.2 x 0.8: feed deck with a back guide wall, printing head "
                         "housing, display and keypad, scale plate on top, tape slot. Sits on a table.") as a:
        bx(a, "Base", (-1.0, -0.55, 0.0), (1.0, 0.6, 0.3), "panel_dk", bev=0.04)
        bx(a, "Deck", (-1.0, -0.6, 0.3), (1.0, 0.05, 0.36), "plastic_g", bev=0.02)
        bx(a, "Guide", (-1.0, 0.05, 0.3), (1.0, 0.12, 0.5), "panel_dk", bev=0.015)
        bx(a, "Head", (-0.5, 0.05, 0.3), (0.95, 0.6, 0.78), "post_white", bev=0.05)
        bx(a, "HeadBand", (-0.51, 0.04, 0.45), (0.96, 0.61, 0.5), "post_blue", bev=0.01)
        bx(a, "Display", (-0.4, 0.03, 0.56), (0.15, 0.06, 0.72), "screen", bev=0.01)
        for i in range(2):
            for j in range(3):
                bx(a, "Key", (0.3 + j * 0.18, 0.02, 0.6 - i * 0.12 + 0.02), (0.42 + j * 0.18, 0.06, 0.68 - i * 0.12),
                   "plastic_g", bev=0.01)
        bx(a, "Scale", (-0.95, 0.15, 0.3), (-0.55, 0.55, 0.58), "panel_dk", bev=0.02)
        bx(a, "ScalePlate", (-0.97, 0.13, 0.58), (-0.53, 0.57, 0.62), "steel", bev=0.015)
        bx(a, "TapeSlot", (0.93, 0.2, 0.36), (0.97, 0.5, 0.42), "black", bev=0)
        bx(a, "Tape", (0.95, 0.25, 0.37), (1.08, 0.45, 0.39), "paper_w", bev=0)
        bx(a, "Envelope", (-0.8, -0.45, 0.36), (-0.1, -0.05, 0.38), "paper_w", bev=0.005)
        bx(a, "Indicia", (-0.3, -0.25, 0.379), (-0.14, -0.09, 0.386), "post_red", bev=0)


def strapping_machine(lib, name="PostStrappingMachine"):
    with lib.asset(name, CAT, "Box",
                   notes="Arch strapping machine 3.6 x 2.2 x 5.3: table cabinet (top 3.0) on four casters, strap "
                         "arch over the table slot, control box, strap coil on the side reel.") as a:
        hx, hy, zt = 1.6, 1.0, 3.0
        bx(a, "Cab", (-hx, -hy, 0.5), (hx, hy, zt - 0.1), "post_blue", bev=0.04)
        bx(a, "Top", (-hx - 0.05, -hy - 0.05, zt - 0.12), (hx + 0.05, hy + 0.05, zt), "steel", bev=0.02)
        bx(a, "Slot", (-1.25, -0.15, zt - 0.005), (1.25, 0.15, zt + 0.01), "black", bev=0)
        for s in (-1, 1):
            bx(a, "Door", (s * 0.05 if s > 0 else -hx + 0.15, -hy - 0.02, 0.65),
               (hx - 0.15 if s > 0 else -0.05, -hy + 0.01, zt - 0.3), "post_blue", bev=0.02)
            bx(a, "Pull", (s * 0.25 - 0.05, -hy - 0.07, 1.5), (s * 0.25 + 0.05, -hy - 0.01, 2.0), "steel", bev=0.01)
        # arch: two legs and a top, square section with a strap channel slot
        for s in (-1, 1):
            bx(a, "ArchLeg", (s * 1.35 - 0.15, -0.2, zt), (s * 1.35 + 0.15, 0.2, zt + 2.2), "ps_frame", bev=0.03)
            bx(a, "ArchSlot", (s * 1.2 - 0.01, -0.06, zt), (s * 1.2 + 0.01, 0.06, zt + 2.05), "black", bev=0)
        bx(a, "ArchTop", (-1.5, -0.2, zt + 2.05), (1.5, 0.2, zt + 2.35), "ps_frame", bev=0.03)
        bx(a, "ArchTopSlot", (-1.2, -0.06, zt + 2.04), (1.2, 0.06, zt + 2.06), "black", bev=0)
        bx(a, "Control", (hx - 0.1, -0.7, 2.0), (hx + 0.3, -0.1, 2.7), "panel_dk", bev=0.03)
        rod(a, "Btn", (hx + 0.29, -0.55, 2.5), (hx + 0.36, -0.55, 2.5), 0.06, "ps_led_g", seg=8)
        rod(a, "BtnStop", (hx + 0.29, -0.25, 2.5), (hx + 0.38, -0.25, 2.5), 0.08, "post_red", seg=8)
        # strap coil on a reel on the -X side
        rod(a, "ReelAxle", (-hx + 0.02, 0.2, 1.6), (-hx - 0.55, 0.2, 1.6), 0.05, "steel", seg=8)
        a.lathe("Coil", [(0.25, 0), (0.6, 0), (0.6, 0.3), (0.25, 0.3)], "post_white", seg=20, closed=True,
                loc=(-hx - 0.12, 0.2, 1.6), rot=(0, R(-90), 0))
        for s in (0.1, 0.41):
            a.lathe("ReelFlange", [(0, 0), (0.65, 0), (0.65, 0.03), (0, 0.03)], "steel_dk", seg=16,
                    loc=(-hx - s + 0.0, 0.2, 1.6), rot=(0, R(-90), 0))
        for x in (-hx + 0.2, hx - 0.2):
            for y in (-hy + 0.2, hy - 0.2):
                caster(a, "C", x, y, 0.52, r=0.17)
        parcel(a, "Box", (0, 0.0, zt), (1.4, 1.0, 0.8))


# ------------------------------------------------------------------ supervisor platform
def supervisor_desk(lib, name="PostSupervisorDesk"):
    with lib.asset(name, CAT, "Box",
                   notes="Raised supervisor's desk 6.6 x 5.8: platform 1.4 high with two steps at the back right, "
                         "railing on the back, desk counter along the front (top 4.4) with a glazed window screen "
                         "above (glass 4.6-6.6), short glazed side returns. Stand on the platform to watch the "
                         "floor.") as a:
        hx, y0, y1, P = 3.0, -2.5, 2.5, 1.4
        bx(a, "Platform", (-hx, y0, 0.0), (hx, y1, P - 0.05), "laminate_post", bev=0.04)
        bx(a, "Deck", (-hx - 0.03, y0 - 0.03, P - 0.08), (hx + 0.03, y1 + 0.03, P), "steel_dk", bev=0.02)
        bx(a, "Kick", (-hx + 0.05, y0 - 0.02, 0.0), (hx - 0.05, y1 + 0.02, 0.2), "black", bev=0)
        for i in range(2):  # steps behind the platform at the right
            z = P - (i + 1) * P / 3
            bx(a, "Step", (0.9, y1 - 0.02, 0.0), (hx, y1 + 0.75 * (i + 1), z + 0.0), "laminate_post", bev=0.03)
            bx(a, "Tread", (0.88, y1 + 0.75 * i - 0.02, z - 0.06), (hx + 0.02, y1 + 0.75 * (i + 1) + 0.02, z + 0.01),
               "steel_dk", bev=0.015)
        # front: modesty panel + desk top + glazed screen
        bx(a, "Front", (-hx, y0, P), (hx, y0 + 0.12, P + 3.0), "laminate_post", bev=0.03)
        bx(a, "DeskTop", (-hx, y0 - 0.06, P + 2.9), (hx, y0 + 1.7, P + 3.0), "oak", bev=0.03)
        for x in (-hx + 0.25, hx - 0.25):
            bx(a, "DeskEnd", (x - 0.06, y0 + 0.1, P), (x + 0.06, y0 + 1.6, P + 2.9), "laminate_post", bev=0.02)
        for x in (-hx, -hx / 3, hx / 3, hx):
            bx(a, "Mullion", (x - 0.06, y0, P + 3.0), (x + 0.06, y0 + 0.12, P + 5.2), "steel_dk", bev=0.015)
        bx(a, "Head", (-hx - 0.06, y0, P + 5.2), (hx + 0.06, y0 + 0.12, P + 5.32), "steel_dk", bev=0.015)
        bx(a, "Glass", (-hx, y0 + 0.04, P + 3.0), (hx, y0 + 0.08, P + 5.2), "glass", bev=0)
        for s in (-1, 1):  # side returns, half-height wall with glass
            x0, x1 = sorted((s * hx, s * (hx - 0.12)))
            bx(a, "SideWall", (x0, y0 + 0.12, P), (x1, y0 + 2.0, P + 3.0), "laminate_post", bev=0.02)
            bx(a, "SideGlass", (x0 + 0.04, y0 + 0.12, P + 3.0), (x1 - 0.04, y0 + 2.0, P + 4.4), "glass", bev=0)
            bx(a, "SidePost", (x0, y0 + 1.9, P + 3.0), (x1, y0 + 2.02, P + 4.52), "steel_dk", bev=0.01)
            bx(a, "SideHead", (x0, y0 + 0.12, P + 4.4), (x1, y0 + 2.02, P + 4.52), "steel_dk", bev=0.01)
        # railing: back and left side (steps open at the back right)
        for p, q in (((-hx + 0.1, y1 - 0.1), (0.8, y1 - 0.1)), ((-hx + 0.1, y0 + 2.1), (-hx + 0.1, y1 - 0.1))):
            for z in (P + 1.6, P + 3.4):
                rod(a, "Rail", (p[0], p[1], z), (q[0], q[1], z), 0.06, "steel", seg=8)
        for x, y in ((-hx + 0.1, y1 - 0.1), (0.8, y1 - 0.1), (-hx + 0.1, y0 + 2.1), (-1.1, y1 - 0.1)):
            rod(a, "RailPost", (x, y, P - 0.02), (x, y, P + 3.45), 0.065, "steel", seg=8)
        # on the desk: monitor, paper tray, clipboard
        bx(a, "MonBase", (-1.4, y0 + 0.9, P + 3.0), (-0.9, y0 + 1.3, P + 3.04), "black", bev=0.01)
        bx(a, "MonNeck", (-1.2, y0 + 1.1, P + 3.0), (-1.1, y0 + 1.18, P + 3.5), "black", bev=0.01)
        bx(a, "Monitor", (-1.75, y0 + 0.98, P + 3.4), (-0.55, y0 + 1.1, P + 4.15), "black", bev=0.02)
        bx(a, "MonScreen", (-1.7, y0 + 0.965, P + 3.45), (-0.6, y0 + 0.99, P + 4.1), "screen", bev=0)
        bx(a, "Clipboard", (0.4, y0 + 0.4, P + 3.0), (1.1, y0 + 1.3, P + 3.03), "kraft", bev=0.01)
        bx(a, "ClipPaper", (0.45, y0 + 0.45, P + 3.03), (1.05, y0 + 1.15, P + 3.04), "paper_w", bev=0)
        bx(a, "Clip", (0.6, y0 + 1.15, P + 3.03), (0.9, y0 + 1.27, P + 3.08), "steel", bev=0.01)
        tray(a, "InTray", 2.0, y0 + 0.9, P + 3.0, 0.45, 0.6, 0.2, "post_blue", k=2)
        bx(a, "InPaper", (1.65, y0 + 0.42, P + 3.03), (2.35, y0 + 1.38, P + 3.12), "paper_w", bev=0)


# ------------------------------------------------------------------ cage, safe, key cabinet
def mesh_panel(a, tag, axis, u0, u1, z0, z1, w, step=0.62, sw="steel", keep=False):
    """Wire mesh in a vertical plane: axis 'x' -> panel along X at y = w; 'y' -> along Y at x = w.
    Returns the parts (so a door can join them)."""
    out = []

    def B(lo, hi):
        if axis == "x":
            lo3, hi3 = (lo[0], w - 0.02, lo[1]), (hi[0], w + 0.02, hi[1])
        else:
            lo3, hi3 = (w - 0.02, lo[0], lo[1]), (w + 0.02, hi[0], hi[1])
        out.append(bx(a, tag + "Wire", lo3, hi3, sw, bev=0, keep=keep))
    nu = max(1, round((u1 - u0) / step))
    nz = max(1, round((z1 - z0) / step))
    for i in range(1, nu):
        u = u0 + (u1 - u0) * i / nu
        B((u - 0.018, z0 - 0.02), (u + 0.018, z1 + 0.02))
    for k in range(1, nz):
        z = z0 + (z1 - z0) * k / nz
        if axis == "x":
            lo3, hi3 = (u0 - 0.02, w - 0.035, z - 0.018), (u1 + 0.02, w - 0.005, z + 0.018)
        else:
            lo3, hi3 = (w - 0.035, u0 - 0.02, z - 0.018), (w - 0.005, u1 + 0.02, z + 0.018)
        out.append(bx(a, tag + "Wire", lo3, hi3, sw, bev=0, keep=keep))
    return out


def mail_cage(lib, name="PostMailCage"):
    with lib.asset(name, CAT, "PreciseConvexDecomposition",
                   notes="Accountable mail cage 8.2 x 6.2 x 8.0: wire mesh room on steel posts, open top. Front: "
                         "hinged mesh door 3.0 x 7.0 (PostMailCage_Door frame + PostMailCage_DoorMesh + "
                         "PostMailCage_DoorLock move together; hinge on the door's -X edge, vertical axis at "
                         "x = -3.45, y = -3.0 from the cage centre, opens outward to -Y) and a service window "
                         "(opening 2.4 x 1.6, sill shelf at 3.4). Collision PreciseConvexDecomposition so the "
                         "inside stays walkable.") as a:
        hx, hy, H = 4.0, 3.0, 8.0
        posts = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy), (0, hy), (-0.35, -hy), (0.45, -hy), (-hx, 0), (hx, 0),
                 (1.0, -hy), (3.4, -hy)]
        for x, y in posts:
            bx(a, "Post", (x - 0.08, y - 0.08, 0.0), (x + 0.08, y + 0.08, H), "steel_dk", bev=0.02)
            bx(a, "PostFoot", (x - 0.16, y - 0.16, 0.0), (x + 0.16, y + 0.16, 0.04), "steel_dk", bev=0.01)
        # top and bottom channels round the walls
        for z in (0.25, H - 0.05):
            for (p, q) in (((-hx, -hy), (hx, -hy)), ((hx, -hy), (hx, hy)), ((-hx, hy), (hx, hy)), ((-hx, -hy), (-hx, hy))):
                if p[1] == q[1]:
                    if z < 1 and p[1] == -hy:   # no bottom rail across the door
                        bx(a, "Chan", (0.45, p[1] - 0.05, z - 0.06), (q[0], p[1] + 0.05, z + 0.06), "steel_dk", bev=0.01)
                        continue
                    bx(a, "Chan", (p[0], p[1] - 0.05, z - 0.06), (q[0], p[1] + 0.05, z + 0.06), "steel_dk", bev=0.01)
                else:
                    bx(a, "Chan", (p[0] - 0.05, p[1], z - 0.06), (p[0] + 0.05, q[1], z + 0.06), "steel_dk", bev=0.01)
        mesh_panel(a, "Back", "x", -hx, hx, 0.25, H - 0.05, hy)
        mesh_panel(a, "L", "y", -hy, hy, 0.25, H - 0.05, -hx)
        mesh_panel(a, "R", "y", -hy, hy, 0.25, H - 0.05, hx)
        # front right: mesh around a service window (opening x 1.0..3.4, z 3.4..5.0)
        wx0, wx1, wz0, wz1 = 1.0, 3.4, 3.4, 5.0
        mesh_panel(a, "FL", "x", 0.45, wx0, 0.25, H - 0.05, -hy)
        mesh_panel(a, "FR", "x", wx1, hx, 0.25, H - 0.05, -hy)
        mesh_panel(a, "FB", "x", wx0, wx1, 0.25, wz0, -hy)
        mesh_panel(a, "FT", "x", wx0, wx1, wz1, H - 0.05, -hy)
        mesh_panel(a, "FM", "x", -0.35, 0.45, 0.25, H - 0.05, -hy)
        bx(a, "WinHead", (wx0 - 0.06, -hy - 0.06, wz1 - 0.06), (wx1 + 0.06, -hy + 0.06, wz1 + 0.06), "steel_dk", bev=0.01)
        bx(a, "Sill", (wx0 - 0.1, -hy - 0.55, wz0 - 0.08), (wx1 + 0.1, -hy + 0.45, wz0), "laminate_post", bev=0.02)
        for x in (wx0 + 0.3, wx1 - 0.3):
            prism(a, "SillBracket", [(-hy - 0.45, wz0 - 0.08), (-hy - 0.05, wz0 - 0.08), (-hy - 0.05, wz0 - 0.6)],
                  x - 0.03, x + 0.03, "steel_dk", axis="x")
        # door between the -X corner post and the post at x = -0.35
        dx0, dx1, dz1 = -hx + 0.12, -0.43, 7.0
        bx(a, "DoorHead", (-hx, -hy - 0.07, dz1 + 0.05), (-0.35, -hy + 0.07, dz1 + 0.17), "steel_dk", bev=0.01)
        mesh_panel(a, "Transom", "x", -hx, -0.35, dz1 + 0.17, H - 0.05, -hy)
        frame = []
        for lo, hi in (((dx0, dz1 - 0.1), (dx1, dz1)), ((dx0, 0.08), (dx1, 0.18)), ((dx0, 0.08), (dx0 + 0.1, dz1)),
                       ((dx1 - 0.1, 0.08), (dx1, dz1)), ((dx0, 3.4), (dx1, 3.48))):
            frame.append(bx(a, "Door", (lo[0], -hy - 0.05, lo[1]), (hi[0], -hy + 0.05, hi[1]), "steel_dk", bev=0.01,
                            keep=True))
        join_parts(a, frame)
        wires = mesh_panel(a, "DoorMesh", "x", dx0 + 0.1, dx1 - 0.1, 0.18, dz1 - 0.1, -hy, keep=True)
        join_parts(a, wires)
        wires[0].name = wires[0].data.name = f"{name}_DoorMesh"
        lock = [bx(a, "DoorLock", (dx1 - 0.4, -hy - 0.1, 3.3), (dx1 - 0.12, -hy + 0.1, 3.9), "blk_metal", bev=0.02,
                   keep=True)]
        lock.append(a.tube("DoorLockLever", (dx1 - 0.3, -hy - 0.1, 3.55), (dx1 - 0.3, -hy - 0.22, 3.55), 0.03, 0.03,
                           "blk_metal", seg=6, keep=True))
        lock.append(bx(a, "DoorLockGrip", (dx1 - 0.6, -hy - 0.25, 3.51), (dx1 - 0.28, -hy - 0.19, 3.59), "blk_metal",
                       bev=0.01, keep=True))
        join_parts(a, lock)
        for z in (0.8, 3.5, 6.3):
            rod(a, "Hinge", (dx0 - 0.02, -hy - 0.09, z), (dx0 - 0.02, -hy - 0.09, z + 0.4), 0.05, "steel", seg=8)


def safe(lib, name="PostSafe"):
    hx, y0, y1, H = 1.55, -1.2, 1.2, 5.0
    dz0, dz1, dx = 0.55, 4.6, 1.3
    yd = y0 - 0.16
    with lib.asset(name, CAT, "Box",
                   notes="Registered mail safe 3.1 x 2.5 x 5.0 on a plinth. Door 2.6 x 4.05 is separate and swings "
                         "on the +X edge: hinge line x = +1.35, y = -1.28 from the pivot, vertical. Door parts that "
                         "move together: PostSafe_Door, PostSafe_DoorChrome (wheel handle, dial ring, knob), "
                         "PostSafe_DoorDial, PostSafe_DoorPlate.") as a:
        bx(a, "Plinth", (-hx + 0.08, y0 + 0.08, 0.0), (hx - 0.08, y1 - 0.08, 0.25), "black", bev=0.03)
        bx(a, "Body", (-hx, y0, 0.22), (hx, y1, H), "ps_safe", bev=0.1, seg=2)
        bx(a, "DoorGap", (-dx - 0.05, y0 - 0.04, dz0 - 0.05), (dx + 0.05, y0 + 0.02, dz1 + 0.05), "black", bev=0.02)
        bx(a, "Door", (-dx, yd, dz0), (dx, y0 - 0.02, dz1), "ps_safe", bev=0.07, seg=2, keep=True)
        fw = 0.1
        for lo, hi in (((-dx - 0.05 - fw, dz0 - 0.05 - fw), (-dx - 0.05, dz1 + 0.05 + fw)),
                       ((dx + 0.05, dz0 - 0.05 - fw), (dx + 0.05 + fw, dz1 + 0.05 + fw)),
                       ((-dx - 0.05, dz0 - 0.05 - fw), (dx + 0.05, dz0 - 0.05)),
                       ((-dx - 0.05, dz1 + 0.05), (dx + 0.05, dz1 + 0.05 + fw))):
            bx(a, "Frame", (lo[0], y0 - 0.03, lo[1]), (hi[0], y0 + 0.02, hi[1]), "steel_dk", bev=0.012)
        for z in (dz0 + 0.4, dz1 - 1.0):
            a.lathe("Hinge", [(0, 0), (0.1, 0), (0.1, 0.6), (0.07, 0.64), (0, 0.65)], "steel_dk", seg=12,
                    loc=(dx + 0.05, y0 - 0.08, z))
            bx(a, "HingeLeaf", (dx + 0.02, y0 - 0.02, z + 0.05), (dx + 0.14, y0 + 0.01, z + 0.55), "steel_dk", bev=0.01)
        chrome = []
        hz = 2.2
        chrome.append(a.lathe("DoorChrome", [(0, 0), (0.18, 0), (0.18, 0.05), (0.14, 0.14), (0.09, 0.19), (0, 0.2)],
                              "chrome", seg=16, loc=(0, yd + 0.01, hz), rot=TO_NY, keep=True))
        for k in range(3):
            ang = R(90 + 120 * k)
            tip = (0.6 * math.cos(ang), yd - 0.16, hz + 0.6 * math.sin(ang))
            chrome.append(a.tube("DoorChromeSpoke", (0, yd - 0.14, hz), tip, 0.055, 0.045, "chrome", seg=8, keep=True))
            chrome.append(a.lathe("DoorChromeKnob", smooth_profile([(0, -0.08), (0.06, -0.07), (0.08, 0.0),
                                                                   (0.06, 0.07), (0, 0.08)], per_seg=2),
                                  "chrome", seg=10, loc=tip, keep=True))
        dzc = 3.35
        chrome.append(a.lathe("DoorChromeRing", [(0, 0), (0.3, 0), (0.3, 0.04), (0.27, 0.065), (0, 0.065)], "chrome",
                              seg=24, loc=(0, yd + 0.01, dzc), rot=TO_NY, keep=True))
        chrome.append(a.lathe("DoorChromeDialKnob", [(0, 0), (0.1, 0), (0.1, 0.18), (0.08, 0.22), (0, 0.22)],
                              "chrome", seg=12, loc=(0, yd - 0.1, dzc), rot=TO_NY, keep=True))
        a.lathe("DoorDial", [(0, 0), (0.24, 0), (0.24, 0.1), (0.21, 0.13), (0, 0.13)], "black", seg=24,
                loc=(0, yd - 0.01, dzc), rot=TO_NY, keep=True)
        join_parts(a, chrome)
        a.rbox("DoorPlate", (-0.5, yd - 0.025, 3.9), (0.5, yd + 0.01, 4.1), "brass", bev=0.012, keep=True)
        bx(a, "Index", (-0.025, yd - 0.035, dzc + 0.3), (0.025, yd + 0.01, dzc + 0.38), "brass", bev=0.006)
        bx(a, "Stripe", (-hx - 0.005, y0 + 0.3, 4.55), (hx + 0.005, y1 - 0.3, 4.65), "post_blue", bev=0)


def key_cabinet(lib, name="PostKeyCabinet"):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Wall key keeper cabinet 2.2 x 2.8 x 0.45 (wall pivot; mount bottom at ~4). Door is "
                         "separate: PostKeyCabinet_Door + PostKeyCabinet_DoorLock move together, piano hinge on the "
                         "-X edge (vertical axis at x = -1.1, y = -0.47 from the back centre), opens to ~110 deg. "
                         "Inside: three hook rails with 18 numbered keys (tags).") as a:
        hx, H, D = 1.1, 2.8, 0.45
        bx(a, "Back", (-hx, -0.04, 0.0), (hx, 0.0, H), "plastic_g", bev=0.015)
        for s in (-1, 1):
            x0, x1 = sorted((s * hx, s * (hx - 0.05)))
            bx(a, "Side", (x0, -D, 0.0), (x1, 0.0, H), "plastic_g", bev=0.015)
        bx(a, "Top", (-hx, -D, H - 0.05), (hx, 0.0, H), "plastic_g", bev=0.015)
        bx(a, "Bot", (-hx, -D, 0.0), (hx, 0.0, 0.05), "plastic_g", bev=0.015)
        for i, z in enumerate((2.3, 1.55, 0.8)):
            bx(a, "HookRail", (-hx + 0.1, -0.1, z - 0.06), (hx - 0.1, -0.04, z + 0.06), "steel_dk", bev=0.01)
            for j in range(6):
                x = -hx + 0.3 + j * 0.32
                bx(a, "Hook", (x - 0.015, -0.22, z - 0.015), (x + 0.015, -0.09, z + 0.015), "steel", bev=0)
                bx(a, "Key", (x - 0.04, -0.2, z - 0.32), (x + 0.04, -0.18, z + 0.005), "brass", bev=0)
                bx(a, "Tag", (x - 0.07, -0.21, z - 0.55), (x + 0.07, -0.2, z - 0.3),
                   ("paper_w", "post_red", "post_blue")[(i + j) % 3], bev=0)
        door = [bx(a, "Door", (-hx, -D - 0.05, 0.0), (hx, -D, H), "plastic_g", bev=0.02, keep=True)]
        door.append(bx(a, "DoorRib", (-hx + 0.15, -D - 0.075, 0.15), (hx - 0.15, -D - 0.045, H - 0.15), "plastic_g",
                       bev=0.02, keep=True))
        join_parts(a, door)
        lock = [a.lathe("DoorLock", [(0, 0), (0.08, 0), (0.08, 0.05), (0.06, 0.07), (0, 0.07)], "chrome", seg=12,
                        loc=(hx - 0.25, -D - 0.07, 1.5), rot=TO_NY, keep=True)]
        lock.append(bx(a, "DoorLockHandle", (hx - 0.3, -D - 0.16, 1.2), (hx - 0.2, -D - 0.06, 1.42), "chrome",
                       bev=0.02, keep=True))
        join_parts(a, lock)
        bx(a, "Hinge", (-hx - 0.03, -D - 0.04, 0.05), (-hx + 0.01, -D + 0.02, H - 0.05), "steel", bev=0.008)


# ------------------------------------------------------------------ wall dressing
def clipboard_board(lib, name="PostClipboardBoard"):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Route clipboard board: oak plank 6.0 x 2.3 on the wall with 2 rows x 5 hooks, route number "
                         "cards and 7 clipboards with route sheets. Wall pivot; mount the top at ~7.") as a:
        W, H = 3.0, 1.6
        H = 2.3
        bx(a, "Plank", (-W, -0.12, 0.0), (W, 0.0, H), "oak", bev=0.03)
        hold = [(0, 0), (0, 1), (0, 2), (0, 4), (1, 0), (1, 2), (1, 3)]
        for r in range(2):
            zr = 2.0 if r == 0 else 1.0
            for c in range(5):
                x = -W + 0.6 + c * 1.2
                bx(a, "Card", (x - 0.22, -0.125, zr + 0.06), (x + 0.22, -0.11, zr + 0.17), "paper_w", bev=0)
                bx(a, "HookBase", (x - 0.06, -0.15, zr - 0.08), (x + 0.06, -0.1, zr + 0.04), "steel_dk", bev=0.01)
                bx(a, "Hook", (x - 0.02, -0.3, zr - 0.02), (x + 0.02, -0.1, zr + 0.02), "steel_dk", bev=0)
                bx(a, "HookTip", (x - 0.02, -0.3, zr - 0.02), (x + 0.02, -0.26, zr + 0.1), "steel_dk", bev=0)
        for i, (r, c) in enumerate(hold):
            zr = 2.0 if r == 0 else 1.0
            x = -W + 0.6 + c * 1.2
            ztop, zbot = zr + 0.02, zr - 0.8
            yb = -0.12
            bx(a, "Board", (x - 0.36, yb - 0.035, zbot), (x + 0.36, yb, ztop), "kraft", bev=0.012)
            bx(a, "Sheet", (x - 0.3, yb - 0.045, zbot + 0.06), (x + 0.3, yb - 0.03, ztop - 0.16), "paper_w", bev=0)
            bx(a, "Clip", (x - 0.2, yb - 0.08, ztop - 0.2), (x + 0.2, yb - 0.03, ztop - 0.05), "steel", bev=0.012)
            bx(a, "SheetBand", (x - 0.26, yb - 0.05, ztop - 0.35), (x + 0.26, yb - 0.04, ztop - 0.27),
               ("post_blue", "post_red")[i % 2], bev=0)


def satchel_body(a, x=0.0, y=0.0, z=0.0):
    """Leather satchel: bag 1.4 x 0.45 x 1.05 (bottom at z), front flap, two buckle straps, gusset, D rings at the
    top corners. Returns the two strap anchor points."""
    hx, hy, H = 0.7, 0.22, 1.05
    bx(a, "Bag", (x - hx, y - hy, z), (x + hx, y + hy, z + H), "leather", bev=0.1, seg=2)
    bx(a, "Gusset", (x - hx - 0.012, y - hy + 0.08, z + 0.1), (x + hx + 0.012, y + hy - 0.08, z + H - 0.08),
       "wood_dk", bev=0.03)
    flap = H * 0.62
    bx(a, "Flap", (x - hx + 0.02, y - hy - 0.05, z + H - flap), (x + hx - 0.02, y - hy + 0.06, z + H + 0.03),
       "leather", bev=0.06, seg=2)
    bx(a, "FlapTop", (x - hx + 0.02, y - hy - 0.05, z + H - 0.02), (x + hx - 0.02, y + hy - 0.05, z + H + 0.04),
       "leather", bev=0.03)
    for s in (-1, 1):
        xs = x + s * 0.38
        bx(a, "Buckle", (xs - 0.075, y - hy - 0.08, z + H - flap - 0.05), (xs + 0.075, y - hy - 0.05,
                                                                          z + H - flap + 0.1), "brass", bev=0.01)
        bx(a, "BuckleStrap", (xs - 0.05, y - hy - 0.065, z + 0.15), (xs + 0.05, y - hy - 0.0, z + H - flap + 0.05),
           "wood_dk", bev=0.01)
        a.lathe("DRing", [(0.06, -0.015), (0.08, -0.015), (0.08, 0.015), (0.06, 0.015)], "brass", seg=10, closed=True,
                loc=(x + s * (hx - 0.02), y, z + H + 0.02), rot=(0, R(90), 0))
    return [(x - hx + 0.02, y, z + H + 0.05), (x + hx - 0.02, y, z + H + 0.05)]


def satchel_hook(lib, name="PostSatchelHook"):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Leather carrier satchel hanging by its strap on a wall coat hook. Wall pivot (hook plate "
                         "back); mount the hook at ~5.5.") as a:
        bx(a, "Plate", (-0.2, -0.05, 2.2), (0.2, 0.0, 2.75), "steel_dk", bev=0.015)
        bent_pipe(a, "Hook", [(0, -0.03, 2.45), (0, -0.35, 2.45), (0, -0.4, 2.62)], 0.04, 0.08, "steel_dk", seg=8, nb=3)
        pL, pR = satchel_body(a, 0, -0.28, 0.0)
        top = (0, -0.3, 2.5)
        strap(a, "Strap", [pL, (pL[0] + 0.15, -0.3, pL[2] + 0.6), top, (pR[0] - 0.15, -0.3, pR[2] + 0.6), pR],
              0.14, 0.03, 0.2, "leather")


def satchel_worn(lib, name="PostSatchelWorn"):
    with lib.asset(name, CAT, "Hull",
                   notes="Leather carrier satchel with the strap shaped as worn: bag at the hip, strap rising across "
                         "the chest, over the far shoulder and down the back (loop sized for a 5-stud avatar torso). "
                         "Standalone; weld to the character's torso (non-colliding when worn).") as a:
        pL, pR = satchel_body(a, 0, 0, 0)
        pts = [pL, (-0.75, 0.05, 1.5), (-0.95, 0.25, 2.3), (-0.9, 0.75, 2.75), (-0.55, 1.3, 2.4), (0.15, 1.35, 1.7),
               (0.75, 0.8, 1.25), pR]
        strap(a, "Strap", pts, 0.15, 0.035, 0.35, "leather")


def carrier_cap(lib, name="PostCarrierCap"):
    with lib.asset(name, CAT, "Hull",
                   notes="Carrier cap: blue six-panel crown, curved brim, red band, white badge patch, button. "
                         "0.95 x 1.25 x 0.5. Wear on the head (or place on a shelf).") as a:
        crown = smooth_profile([(0.46, 0.0), (0.47, 0.12), (0.43, 0.28), (0.32, 0.42), (0.15, 0.49), (0.0, 0.5)],
                               per_seg=2)
        a.lathe("Crown", [(0.0, 0.0)] + crown[:-1] + [(0.0, 0.5)], "post_blue", seg=16)
        a.lathe("Band", [(0.465, 0.0), (0.475, 0.0), (0.475, 0.09), (0.465, 0.09)], "post_red", seg=16, closed=True)
        a.lathe("Button", [(0, 0), (0.05, 0), (0.05, 0.03), (0, 0.04)], "post_blue", seg=8, loc=(0, 0, 0.485))
        # brim: half-ellipse plate curved down at the sides, root inside the crown
        bm = bmesh.new()
        n = 12
        top, bot = [], []
        for i in range(n + 1):
            t = math.pi * i / n
            x, y = 0.42 * math.cos(t), -0.2 - 0.62 * math.sin(t)
            z = 0.03 - 0.07 * (x / 0.42) ** 2 - 0.04 * math.sin(t)
            top.append(bm.verts.new((x, y, z + 0.025)))
            bot.append(bm.verts.new((x, y, z)))
        for i in range(n + 1):  # inner edge: arc inside the crown
            pass
        inner_t = [bm.verts.new((0.4 * math.cos(math.pi * i / n), -0.1 * math.sin(math.pi * i / n), 0.055))
                   for i in range(n + 1)]
        inner_b = [bm.verts.new((v.co.x, v.co.y, 0.03)) for v in inner_t]
        for i in range(n):
            bm.faces.new((top[i], top[i + 1], inner_t[i + 1], inner_t[i]))
            bm.faces.new((bot[i + 1], bot[i], inner_b[i], inner_b[i + 1]))
            bm.faces.new((bot[i], bot[i + 1], top[i + 1], top[i]))
        for i in range(n):
            bm.faces.new((inner_t[i + 1], inner_t[i], inner_b[i], inner_b[i + 1]))
        bm.faces.new((top[0], inner_t[0], inner_b[0], bot[0]))
        bm.faces.new((bot[n], inner_b[n], inner_t[n], top[n]))
        a._finish("Brim", bm, "post_blue_dk")
        n0 = len(a.parts)
        bx(a, "Badge", (-0.14, -0.03, -0.09), (0.14, 0.0, 0.09), "post_white", bev=0.02)
        bx(a, "BadgeStripe", (-0.11, -0.04, -0.02), (0.11, -0.02, 0.02), "post_red", bev=0)
        xform(a, n0, Matrix.Translation((0, -0.42, 0.24)) @ Matrix.Rotation(R(-22), 4, "X"))


def rain_jacket(lib, name="PostRainJacketHook"):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Carrier rain jacket hanging on a wall hook by its collar loop: blue shell, hood bunched at "
                         "the back, sleeves hanging, zip, white reflective band. Wall pivot; hook at ~5.5.") as a:
        bx(a, "Plate", (-0.2, -0.05, 3.3), (0.2, 0.0, 3.8), "steel_dk", bev=0.015)
        bent_pipe(a, "Hook", [(0, -0.03, 3.5), (0, -0.32, 3.5), (0, -0.36, 3.66)], 0.04, 0.08, "steel_dk", seg=8, nb=3)
        cy = -0.32
        # body: hanging shell, narrow at the collar, shoulders, slightly flared hem
        secs = [RR(0.75, 0.2, 0.15, 0.4, 0, cy), RR(0.72, 0.21, 0.15, 1.5, 0, cy), RR(0.75, 0.22, 0.16, 2.6, 0, cy),
                RR(0.62, 0.2, 0.14, 3.05, 0, cy), RR(0.25, 0.14, 0.1, 3.3, 0, cy)]
        loft(a, "Body", secs, "post_blue", k=3, cap0=True, cap1=True)
        bx(a, "Hood", (-0.33, cy + 0.0, 2.95), (0.33, cy + 0.3, 3.4), "post_blue", bev=0.12, seg=2)
        rod(a, "Loop", (0, -0.36, 3.3), (0, -0.36, 3.55), 0.025, "post_blue_dk", seg=6)
        for s in (-1, 1):  # sleeves from the shoulders, hanging down the sides
            bent_pipe(a, "Sleeve", [(s * 0.6, cy, 2.85), (s * 0.82, cy - 0.02, 2.5), (s * 0.84, cy - 0.04, 1.0)],
                      0.16, 0.3, "post_blue", seg=10, nb=3)
            rod(a, "Cuff", (s * 0.84, cy - 0.04, 1.1), (s * 0.84, cy - 0.04, 0.92), 0.165, "post_blue_dk", seg=10)
            rod(a, "SleeveBand", (s * 0.835, cy - 0.04, 1.55), (s * 0.835, cy - 0.04, 1.7), 0.17, "post_white", seg=10)
        loft(a, "Band", [RR(0.735, 0.215, 0.155, 1.15, 0, cy), RR(0.737, 0.217, 0.157, 1.33, 0, cy)], "post_white",
             k=3, cap0=False, cap1=False)
        bx(a, "Zip", (-0.025, cy - 0.235, 0.45), (0.025, cy - 0.2, 3.0), "post_blue_dk", bev=0)
        bx(a, "Hem", (-0.76, cy - 0.215, 0.38), (0.76, cy + 0.215, 0.5), "post_blue_dk", bev=0.03)
        for s in (-1, 1):
            bx(a, "Pocket", (s * 0.42 - 0.22, cy - 0.23, 0.7), (s * 0.42 + 0.22, cy - 0.19, 0.95), "post_blue_dk",
               bev=0.02)


def scanner_holster(lib, name="PostScannerHolster"):
    with lib.asset(name, CAT, "Box",
                   notes="Handheld delivery scanner (black / grey, screen, keypad, red scan window) sitting in a "
                         "black nylon belt holster with a belt clip. 0.45 x 0.3 x 1.0. Weld to the hip or lay on "
                         "a shelf.") as a:
        bag(a, "Holster", 0, 0, 0.62, 0.21, 0.11, 0.6, "black", wall=0.025, sag=0.0, k=2, bottom_r=0.06)
        bx(a, "Clip", (-0.12, 0.1, 0.12), (0.12, 0.16, 0.6), "blk_metal", bev=0.015)
        bx(a, "ClipTop", (-0.12, 0.07, 0.56), (0.12, 0.16, 0.64), "blk_metal", bev=0.015)
        bx(a, "Rim", (-0.24, -0.135, 0.52), (0.24, 0.135, 0.62), "black", bev=0.02)
        # scanner: grip in the holster, head above with screen and keys
        bx(a, "Grip", (-0.15, -0.07, 0.03), (0.15, 0.07, 0.75), "plastic_g", bev=0.04)
        bx(a, "Head", (-0.17, -0.085, 0.72), (0.17, 0.085, 1.0), "panel_dk", bev=0.04)
        bx(a, "Screen", (-0.12, -0.095, 0.82), (0.12, -0.075, 0.96), "screen", bev=0)
        for j in range(3):
            bx(a, "Key", (-0.11 + j * 0.08, -0.095, 0.75), (-0.05 + j * 0.08, -0.08, 0.79), "plastic_g", bev=0)
        bx(a, "ScanWin", (-0.1, -0.05, 0.995), (0.1, 0.05, 1.012), "ps_scan", bev=0)


def bulletin_board(lib, name="PostBulletinBoard"):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Bulletin board 6.0 x 4.0, blue frame: safety notices (red headers) on the left half, route "
                         "notices (blue headers) on the right, header bars. Wall pivot; mount the bottom at ~3.") as a:
        W, H, fw = 3.0, 4.0, 0.15
        bx(a, "Cork", (-W + fw - 0.02, -0.1, fw - 0.02), (W - fw + 0.02, 0.0, H - fw + 0.02), "cork", bev=0.008)
        for lo, hi in (((-W, 0), (W, fw)), ((-W, H - fw), (W, H)), ((-W, fw), (-W + fw, H - fw)), ((W - fw, fw), (W, H - fw)),
                       ((-0.05, fw), (0.05, H - fw))):
            bx(a, "Frame", (lo[0], -0.16, lo[1]), (hi[0], 0.0, hi[1]), "post_blue", bev=0.03)
        for s, sw in ((-1, "post_red"), (1, "post_blue_dk")):
            bx(a, "Header", (s * 1.5 - 1.2, -0.14, H - 0.6), (s * 1.5 + 1.2, -0.1, H - 0.25), sw, bev=0.015)
            bx(a, "HeaderText", (s * 1.5 - 0.8, -0.15, H - 0.47), (s * 1.5 + 0.8, -0.135, H - 0.38), "post_white", bev=0)
        notes = [(-2.2, 2.4, 0.9, 1.1, "post_red"), (-1.05, 2.5, 0.9, 0.95, "post_red"), (-2.1, 1.05, 1.1, 1.0, "ps_warn"),
                 (-0.85, 1.0, 0.85, 1.25, "post_red"), (0.9, 2.45, 1.0, 1.0, "post_blue"), (2.15, 2.3, 0.9, 1.25, "post_blue"),
                 (1.0, 0.95, 1.1, 1.0, "post_blue"), (2.2, 0.9, 0.8, 0.8, None)]
        for i, (cx, cz, w, h, hd) in enumerate(notes):
            yo = -0.115 - 0.006 * (i % 2)
            bx(a, "Note", (cx - w / 2, yo, cz - h / 2), (cx + w / 2, -0.095, cz + h / 2), "paper_w", bev=0)
            if hd:
                bx(a, "NoteHead", (cx - w / 2 + 0.06, yo - 0.008, cz + h / 2 - 0.22), (cx + w / 2 - 0.06, yo + 0.005,
                                                                                    cz + h / 2 - 0.06), hd, bev=0)
            for k in range(3):
                bx(a, "NoteLine", (cx - w / 2 + 0.1, yo - 0.006, cz + h / 2 - 0.38 - k * 0.15),
                   (cx + w / 2 - 0.1 - 0.15 * (k % 2), yo + 0.003, cz + h / 2 - 0.34 - k * 0.15), "plastic_g", bev=0)
            rod(a, "Pin", (cx, yo + 0.01, cz + h / 2 - 0.1), (cx, yo - 0.06, cz + h / 2 - 0.1), 0.035,
                ("post_red", "post_blue", "ps_warn")[i % 3], seg=6)


def supply_shelf(lib, name="PostSupplyShelf"):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Steel wall shelves 4.4 x 1.3: two slotted standards, three shelves on brackets with "
                         "supplies (stacked mail trays, tape rolls, rubber band box, paper packs, flat boxes, "
                         "parcels). Wall pivot; mount the bottom at ~1.5.") as a:
        W, D = 2.2, 1.25
        for x in (-1.5, 1.5):
            bx(a, "Standard", (x - 0.06, -0.06, 0.0), (x + 0.06, 0.0, 4.2), "steel_dk", bev=0.012)
            for z in (0.5, 1.7, 2.9, 4.0):
                bx(a, "Screw", (x - 0.025, -0.075, z - 0.025), (x + 0.025, -0.055, z + 0.025), "steel", bev=0)
        for i, z in enumerate((0.4, 1.8, 3.2)):
            for x in (-1.5, 1.5):
                prism(a, "Bracket", [(-0.06, z - 0.02), (-D + 0.1, z - 0.02), (-0.06, z - 0.55)], x - 0.025, x + 0.025,
                      "steel_dk", axis="x")
            bx(a, "Shelf", (-W, -D, z - 0.02), (W, -0.02, z + 0.04), "ps_frame", bev=0.015)
            bx(a, "ShelfLip", (-W, -D - 0.02, z - 0.12), (W, -D + 0.03, z + 0.06), "ps_frame", bev=0.015)
        zt = 0.04
        # bottom shelf: two stacked trays + paper packs
        for k in range(2):
            tray(a, "Tray", -1.1, -0.62, 0.4 + zt + k * 0.32, 0.9, 0.5, 0.33, "post_white", k=2)
        for k in range(3):
            bx(a, "Ream", (0.4, -1.05 + 0.02 * k, 0.44 + k * 0.22), (1.45, -0.3 + 0.02 * k, 0.66 + k * 0.22), "paper_w",
               bev=0.02)
        bx(a, "ReamWrap", (0.4 - 0.005, -1.06, 0.53), (1.45 + 0.005, -0.28, 0.58), "post_blue", bev=0)
        # middle shelf: tape rolls, rubber band box, label rolls
        for k, x in enumerate((-1.8, -1.35, -0.9)):
            a.lathe("TapeRoll", [(0.13, 0), (0.24, 0), (0.24, 0.2), (0.13, 0.2)], "ps_tape", seg=14, closed=True,
                    loc=(x, -0.6, 1.84 + (0.2 if k == 1 else 0.0)))
            if k == 1:
                a.lathe("TapeRoll", [(0.13, 0), (0.24, 0), (0.24, 0.2), (0.13, 0.2)], "ps_tape", seg=14, closed=True,
                        loc=(x, -0.6, 1.84))
        parcel(a, "Bands", (0.1, -0.6, 1.84), (0.8, 0.6, 0.5), tape=False)
        bx(a, "BandsLabel", (-0.2, -0.905, 2.0), (0.4, -0.895, 2.2), "rubber_band", bev=0)
        for k in range(2):
            a.lathe("LabelRoll", [(0.08, 0), (0.22, 0), (0.22, 0.3), (0.08, 0.3)], "paper_w", seg=14, closed=True,
                    loc=(1.1 + k * 0.5, -0.45, 2.055), rot=(R(90), 0, 0))
        # top shelf: flat-folded boxes and two parcels
        for k in range(4):
            bx(a, "FlatBox", (-1.9, -1.1 + 0.03 * k, 3.24 + k * 0.05), (-0.5, -0.2 + 0.03 * k, 3.29 + k * 0.05),
               "cardboard" if k % 2 == 0 else "cardboard_dk", bev=0.008)
        parcel(a, "Box1", (0.4, -0.65, 3.24), (1.0, 0.8, 0.7), rz=4)
        parcel(a, "Box2", (1.45, -0.6, 3.24), (0.75, 0.7, 0.5), rz=-6)


# ------------------------------------------------------------------ parcel table, sort conveyor
def parcel_sort_table(lib, name="PostParcelSortTable"):
    with lib.asset(name, CAT, "Box",
                   notes="Parcel sorting table 6.0 x 3.0 (top 3.2) with low side rails, steel legs and lower "
                         "shelf; behind it a frame with two sloped tiers of 4 blue bins with label cards; parcels on "
                         "the table.") as a:
        W, y0, y1, zt = 3.0, -1.5, 1.5, 3.2
        bx(a, "Top", (-W, y0, zt - 0.1), (W, y1, zt), "laminate_post", bev=0.03)
        bx(a, "TopEdge", (-W - 0.01, y0 - 0.02, zt - 0.14), (W + 0.01, y0 + 0.04, zt + 0.005), "steel_dk", bev=0.012)
        for s in (-1, 1):
            bx(a, "SideRail", (s * W - 0.05 if s > 0 else -W, y0, zt), (W if s > 0 else -W + 0.05, y1, zt + 0.35),
               "steel", bev=0.015)
        for x in (-W + 0.15, W - 0.15):
            for y in (y0 + 0.15, y1 - 0.15):
                bx(a, "Leg", (x - 0.06, y - 0.06, 0.06), (x + 0.06, y + 0.06, zt - 0.1), "steel_dk", bev=0.015)
                foot(a, "Foot", x, y, 0.09)
        bx(a, "LowShelf", (-W + 0.08, y0 + 0.08, 0.7), (W - 0.08, y1 - 0.08, 0.77), "laminate_post", bev=0.02)
        for y in (y0 + 0.15, y1 - 0.15):
            bx(a, "ShelfRail", (-W + 0.1, y - 0.04, 0.62), (W - 0.1, y + 0.04, 0.72), "steel_dk", bev=0.012)
        # bin frame behind the table
        yb = y1 + 0.05
        for x in (-W, W):
            bx(a, "FramePost", (x - 0.06 if x > 0 else x, yb, 0.0), (x if x > 0 else x + 0.06, yb + 1.3, 6.2), "steel_dk",
               bev=0.015)
        bx(a, "FrameTop", (-W, yb, 6.1), (W, yb + 1.3, 6.2), "steel_dk", bev=0.015)
        for t, z in enumerate((3.5, 4.8)):
            n0 = len(a.parts)
            bx(a, "TierShelf", (-W + 0.03, -0.65, -0.06), (W - 0.03, 0.65, 0.0), "ps_frame", bev=0.015)
            for i in range(4):
                x = -W + 0.75 + i * 1.5
                tray(a, "Bin", x, 0.0, 0.0, 0.68, 0.6, 0.75, "post_blue", k=2)
                bx(a, "BinCard", (x - 0.25, -0.64, 0.35), (x + 0.25, -0.59, 0.6), "paper_w", bev=0)
                if (i + t) % 2 == 0:
                    parcel(a, f"BinBox{t}{i}", (x - 0.05, 0.05, 0.03), (0.7, 0.6, 0.55), rz=10)
            xform(a, n0, Matrix.Translation((0, yb + 0.65, z)) @ Matrix.Rotation(R(-12), 4, "X"))
        for i, (x, y, s, rz) in enumerate(((-1.8, -0.4, (1.0, 0.8, 0.6), 8), (-0.5, 0.3, (1.3, 1.0, 0.9), -5),
                                           (1.0, -0.6, (0.7, 0.6, 0.45), 20), (2.0, 0.6, (0.9, 0.7, 0.5), -12))):
            parcel(a, f"Parcel{i}", (x, y, zt), s, rz=rz, sw="cardboard" if i % 2 == 0 else "kraft")


def sort_conveyor(lib, name="PostSortConveyor"):
    with lib.asset(name, CAT, "Box",
                   notes="Small package conveyor 14 long: belt at 3.0 between side frames, drums at both ends, "
                         "motor box, back guide rail, three sort chutes off the front side (steel slides to a "
                         "catch lip at 1.0) each with a red diverter arm across the belt, parcels on the belt.") as a:
        L, hw, zt = 7.0, 1.1, 3.0
        bx(a, "Belt", (-L + 0.2, -hw + 0.1, zt - 0.06), (L - 0.2, hw - 0.1, zt), "black", bev=0.01)
        for x in (-L + 0.2, L - 0.2):
            rod(a, "Drum", (x, -hw - 0.02, zt - 0.17), (x, hw + 0.02, zt - 0.17), 0.17, "steel_dk", seg=12)
        for s in (-1, 1):
            bx(a, "SideFrame", (-L, s * hw - 0.06, zt - 0.4), (L, s * hw + 0.06, zt + 0.05), "ps_frame", bev=0.02)
        bx(a, "Guide", (-L, hw - 0.04, zt + 0.05), (L, hw + 0.06, zt + 0.45), "ps_frame", bev=0.015)
        for x in (-L + 0.5, -2.3, 2.3, L - 0.5):
            for s in (-1, 1):
                bx(a, "Leg", (x - 0.07, s * hw - 0.07, 0.06), (x + 0.07, s * hw + 0.07, zt - 0.35), "steel_dk",
                   bev=0.015)
                foot(a, "Foot", x, s * hw, 0.09)
            bx(a, "Brace", (x - 0.04, -hw, 0.9), (x + 0.04, hw, 1.0), "steel_dk", bev=0.01)
        bx(a, "Motor", (L - 1.2, hw + 0.04, zt - 0.8), (L - 0.3, hw + 0.7, zt - 0.1), "post_blue", bev=0.04)
        rod(a, "MotorShaft", (L - 0.75, hw + 0.0, zt - 0.45), (L - 0.75, hw + 0.1, zt - 0.45), 0.08, "steel", seg=8)
        for i, xc in enumerate((-4.2, 0.0, 4.2)):
            n0 = len(a.parts)
            # chute built flat along -Y from the belt edge, then tilted down 30 deg
            bx(a, "Chute", (-0.8, -2.6, -0.05), (0.8, 0.0, 0.0), "steel", bev=0.015)
            for s in (-1, 1):
                bx(a, "ChuteSide", (s * 0.8 - 0.03, -2.6, -0.05), (s * 0.8 + 0.03, 0.0, 0.4), "steel", bev=0.01)
            xform(a, n0, Matrix.Translation((xc, -hw - 0.02, zt - 0.08)) @ Matrix.Rotation(R(30), 4, "X"))
            yl, zl = -hw - 0.02 - 2.6 * math.cos(R(30)), zt - 0.08 - 2.6 * math.sin(R(30))
            bx(a, "ChuteLip", (xc - 0.83, yl - 0.08, zl - 0.06), (xc + 0.83, yl + 0.04, zl + 0.3), "steel", bev=0.015)
            for s in (-1, 1):
                bx(a, "ChuteLeg", (xc + s * 0.7 - 0.05, yl + 0.0, 0.06), (xc + s * 0.7 + 0.05, yl + 0.12, zl + 0.0),
                   "steel_dk", bev=0.01)
                foot(a, "Foot", xc + s * 0.7, yl + 0.06, 0.09)
            # diverter: post on the back frame, arm angled across the belt toward the chute
            rod(a, "DivPost", (xc + 0.9, hw + 0.25, zt - 0.4), (xc + 0.9, hw + 0.25, zt + 0.55), 0.08, "steel_dk", seg=8)
            bx(a, "DivBracket", (xc + 0.8, hw - 0.04, zt - 0.4), (xc + 1.0, hw + 0.3, zt - 0.2), "steel_dk", bev=0.01)
            cb(a, "DivArm", (xc + 0.25, -0.05, zt + 0.25), (0.08, 2.4, 0.35), "post_red", bev=0.02, rot=(0, 0, R(-35)))
            bx(a, "DivLink", (xc + 0.84, 0.82, zt + 0.15), (xc + 0.98, hw + 0.3, zt + 0.35), "steel_dk", bev=0.01)
        for i, (x, s, rz) in enumerate(((-5.5, (1.0, 0.8, 0.6), 5), (-1.6, (0.7, 0.6, 0.45), -10), (2.6, (1.2, 0.9, 0.7), 12),
                                        (5.3, (0.8, 0.7, 0.5), -4))):
            parcel(a, f"Parcel{i}", (x, -0.1, zt), s, rz=rz, sw="cardboard" if i % 2 else "kraft")


if __name__ == "__main__":
    lib = Library("gen_post_sorting")
    letter_case(lib)
    letter_case_l(lib)
    flats_case(lib)
    pigeonhole_shelf(lib)
    sorting_table(lib)
    hamper(lib)
    u_cart(lib)
    tray_rack(lib)
    sack_rack(lib)
    letter_sorter(lib)
    flat_sorter(lib)
    parcel_sort_table(lib)
    sort_conveyor(lib)
    facer_canceller(lib)
    tray_conveyor(lib)
    meter_machine(lib)
    strapping_machine(lib)
    supervisor_desk(lib)
    mail_cage(lib)
    safe(lib)
    key_cabinet(lib)
    clipboard_board(lib)
    satchel_hook(lib)
    satchel_worn(lib)
    carrier_cap(lib)
    rain_jacket(lib)
    scanner_holster(lib)
    bulletin_board(lib)
    supply_shelf(lib)
    lib.finish()
