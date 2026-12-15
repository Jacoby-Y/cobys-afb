"""Y5 outbuildings: backyard garden shed + a smaller colour variant (ASSET_LIB.md 4.4).

Sizes copy the old Suburban House shed (reference/suburban-house/HouseYard.py build_shed(), SHED = 10 x 8 centred (-66, 68)):
concrete base 0.6 tall, walls to 7.5, gable roof pitched along X (ridge runs along Y), 3 x 6.5 door centred on the
front (-Y, faces the house), 3 x 2.5 window centred on the right (+X) wall at z 3.5-6. Front = -Y, 1 unit = 1 stud.

Brief
- Seen from across the backyard and up close (players walk round it, open the door, wipe the window).
- Style A, clean realistic: detail is geometry, not texture. Lap siding = real board courses with a chamfered drip
  edge; asphalt shingles = staggered tab courses with gaps; ridge cap shingles; white corner boards, casings, frieze,
  fascia and rake boards; exposed rafter tails under the eaves; louvered gable vents.
- ShedA 10 W x 8 D walls (10.7 x 8.7 slab, roof 11.6 x 9.4), ridge ~11.3. Silhouette: blue-grey box on a concrete
  slab under a dark pitched roof with deep overhangs, white-trimmed door with a Z-brace.
- ShedB: smaller 8 x 6 sage / cream / brown version of the same kit.
- Parts: Slab (concrete), Core (birch: sheathing walls, rafters, deck = plywood seen inside), Siding, Trim, Shingles,
  Door + DoorBrace + DoorHardware (moving, kept separate), CleanGlass (window), metal (fixed hinge leaves, vent backs).
- Joins: siding sits on the slab lip and tucks under the corner boards / casings / frieze; rafters sit on the walls
  and carry the deck; shingles lie on the deck; trim boards embed into the siding.
- Budget: building <= 8,000 tris. Collision Default (hollow: players can step inside through the door).
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library  # noqa: E402
from palette import PALETTE  # noqa: E402

# new swatches (old shed colours from HouseYard.py PAL "shed" / "shed_roof"; ShedB roof brown)
PALETTE.update({
    "shed_blue": ("94A8B8", 0.5, 0.0, "SmoothPlastic", 0),
    "shingle": ("4B4E54", 0.85, 0.0, "SmoothPlastic", 0),
    "shingle_br": ("5E4B3C", 0.85, 0.0, "SmoothPlastic", 0),
})


# ------------------------------------------------------------------ geometry accumulator
class Acc:
    """Collects convex pieces per (role, swatch) into one bmesh each; pieces are convex hulls of points, with
    an optional chamfer on their sharp edges."""

    def __init__(self, a):
        self.a = a
        self.bms = {}

    def hull(self, pts, sw, role=None, bev=0.0, keep=False):
        key = (role or sw, sw, keep)
        bm = self.bms.setdefault(key, bmesh.new())
        vs = [bm.verts.new(p) for p in pts]
        res = bmesh.ops.convex_hull(bm, input=vs, use_existing_faces=False)
        junk = list({v for v in res["geom_interior"] + res["geom_unused"] if isinstance(v, bmesh.types.BMVert)})
        if junk:
            bmesh.ops.delete(bm, geom=junk, context="VERTS")
        faces = [f for f in res["geom"] if isinstance(f, bmesh.types.BMFace) and f.is_valid]
        if not faces:
            return
        edges = list({e for f in faces for e in f.edges})
        out = bmesh.ops.dissolve_limit(bm, angle_limit=0.002, verts=[], edges=edges)
        faces = [f for f in out["region"] if f.is_valid]
        if bev > 0 and faces:
            bm.normal_update()
            sharp = [e for e in {e for f in faces for e in f.edges} if e.is_manifold and e.calc_face_angle(0) > 0.5]
            short = min(e.calc_length() for e in sharp) if sharp else 1
            bmesh.ops.bevel(bm, geom=sharp, offset=min(bev, short * 0.3), offset_type="OFFSET", segments=1,
                            profile=0.5, affect="EDGES", clamp_overlap=True)

    def finish(self):
        for (role, sw, keep), bm in self.bms.items():
            bm.normal_update()
            self.a._finish(role, bm, sw, keep=keep)


class Wall:
    """Maps wall-local (u along the wall, n out of the wall face, z up) to world coordinates."""

    def __init__(self, side, W, D):
        self.side, self.W, self.D = side, W, D

    def p(self, u, n, z):
        W, D = self.W / 2, self.D / 2
        return {"front": (u, -D - n, z), "back": (-u, D + n, z),
                "left": (-W - n, -u, z), "right": (W + n, u, z)}[self.side]

    def box(self, acc, u0, u1, n0, n1, z0, z1, sw, bev=0.03, role=None, keep=False):
        acc.hull([self.p(u, n, z) for u in (u0, u1) for n in (n0, n1) for z in (z0, z1)], sw, role, bev, keep)

    def poly(self, acc, uz, n0, n1, sw, bev=0.0, role=None, keep=False):
        acc.hull([self.p(u, n, z) for u, z in uz for n in (n0, n1)], sw, role, bev, keep)


def clip(poly, axis, val, keep_ge):
    """Sutherland-Hodgman clip of a convex (u, z) polygon against axis >= val (keep_ge) or <= val."""
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ina = (a[axis] >= val) if keep_ge else (a[axis] <= val)
        inb = (b[axis] >= val) if keep_ge else (b[axis] <= val)
        if ina:
            out.append(a)
        if ina != inb:
            t = (val - a[axis]) / (b[axis] - a[axis])
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return out


def area(poly):
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                   for i in range(len(poly)))) / 2 if len(poly) > 2 else 0


# ------------------------------------------------------------------ shed
def shed(lib, name, W=10.0, D=8.0, WZ1=7.5, door=(3.0, 7.1), win=(3.0, 3.5, 6.0), siding="shed_blue",
         trim="paint_w", roof="shingle", vents=True, notes=""):
    BZ = 0.6                      # slab top = floor
    CT = 0.3                      # core (sheathing) wall thickness, inward from n = 0
    k = 0.6                       # roof pitch (rise / run), old shed: 3 over 5
    nrm = math.hypot(1, k)
    HR = 0.32                     # rafter depth (perpendicular)
    hrn = HR * nrm                # ... vertical
    TD = 0.18                     # deck thickness (perpendicular)
    tv = TD * nrm
    OVX, OVY = 0.75, 0.6          # eave / gable overhang
    xe = W / 2 + OVX              # eave x
    apex = WZ1 + k * W / 2 + hrn  # deck underside at the ridge (= gable top)

    def z_rb(x):                  # rafter bottom (sits on the side walls at WZ1)
        return WZ1 + k * (W / 2 - abs(x))

    def z_du(x):                  # deck underside = rafter top
        return z_rb(x) + hrn

    dw, dz1 = door
    du0, du1 = -dw / 2, dw / 2
    ww, wz0, wz1 = win
    wu0, wu1 = -ww / 2, ww / 2
    vent = (-0.7, 0.7, apex - 2.55, apex - 1.55)          # gable vent (u0, u1, z0, z1)

    hinge_x = du0 - 0.02                                   # strap-hinge barrel axis
    with lib.asset(name, category="Yard", collision="Default",
                   notes=(f"Garden shed, walls {W:g} x {D:g}, door on the front (-Y). Door = {name}_Door + "
                          f"{name}_DoorBrace + {name}_DoorHardware (weld the two to {name}_Door): hinged on its "
                          f"left edge (seen from outside), hinge line vertical at x = {hinge_x:.2f}, "
                          f"y = {-D / 2 - 0.08:.2f} (pivot space), z {BZ:.2f}-{dz1:.2f}; opens outward (to -Y). "
                          f"{name}_CleanGlass = window glass on the +X wall. Hollow inside (floor = slab top "
                          f"z {BZ:g}); collision Default. " + notes)) as a:
        acc = Acc(a)
        walls = {s: Wall(s, W, D) for s in ("front", "back", "left", "right")}

        # ---- slab
        acc.hull([(x, y, z) for x in (-W / 2 - 0.35, W / 2 + 0.35) for y in (-D / 2 - 0.35, D / 2 + 0.35)
                  for z in (0, BZ)], "concrete", "Slab", bev=0.06)

        # ---- core walls (plywood sheathing, n -CT..0) with openings cut
        gable = [(-W / 2, BZ), (W / 2, BZ), (W / 2, WZ1 + hrn), (0, apex), (-W / 2, WZ1 + hrn)]
        side = [(-D / 2 + CT, BZ), (D / 2 - CT, BZ), (D / 2 - CT, WZ1), (-D / 2 + CT, WZ1)]
        core_open = {"front": (du0, du1, BZ, dz1), "back": None, "left": None, "right": (wu0, wu1, wz0, wz1)}
        for s, wl in walls.items():
            reg = gable if s in ("front", "back") else side
            op = core_open[s]
            if op is None:
                pieces = [reg]
            else:
                u0, u1, z0, z1 = op
                band = clip(clip(reg, 1, z0, True), 1, z1, False)
                pieces = [clip(reg, 1, z0, False), clip(reg, 1, z1, True),
                          clip(band, 0, u0, False), clip(band, 0, u1, True)]
            for pc in pieces:
                if area(pc) > 1e-3:
                    wl.poly(acc, pc, -CT, 0.0, "birch", role="Core")

        # ---- lap siding: courses with a chamfered drip edge, ends tucked under the trim
        nC = round((WZ1 - BZ) / 0.5)
        E = (WZ1 - BZ) / nC
        TB = 0.13
        sid_open = {"front": [(du0, du1, BZ, dz1)] + ([vent] if vents else []),
                    "back": [vent] if vents else [], "left": [], "right": [(wu0, wu1, wz0, wz1)]}
        for s, wl in walls.items():
            gab = s in ("front", "back")
            half = (W if gab else D) / 2 - 0.3

            def u_end(z, gab=gab, half=half):
                return min(half, (apex - z) / k - 0.04) if gab else half

            zb = BZ - 0.03
            while True:
                zt = zb + E + 0.1
                if not gab and zb > WZ1 - 0.15:
                    break
                if gab and u_end(zb) < 0.25:
                    break
                if not gab:
                    zt = min(zt, WZ1 + 0.05)
                elif u_end(zt) < 0.05:
                    zt = apex - 0.09 * k
                prof = [(0.0, zb), (TB - 0.035, zb), (TB, zb + 0.035), (0.03, zt), (0.0, zt)]
                # spans: full course minus openings crossing it
                cuts = sorted(o for o in sid_open[s] if o[2] < zt and o[3] > zb)
                segs = []
                left = None
                for o in cuts:
                    segs.append((left, o[0]))
                    left = o[1]
                segs.append((left, None))
                for ua, ub in segs:
                    pts = []
                    for n, z in prof:
                        ue = u_end(z)
                        a0 = -ue if ua is None else ua
                        b0 = ue if ub is None else ub
                        if b0 - a0 < 0.05:
                            continue
                        pts += [wl.p(a0, n, z), wl.p(b0, n, z)]
                    if len(pts) >= 8:
                        acc.hull(pts, siding, "Siding")
                zb += E

        # ---- corner boards (L of two boards per corner)
        ztop_c = WZ1 + hrn - 0.02
        for s, wl in walls.items():
            half = (W if s in ("front", "back") else D) / 2
            for sg in (-1, 1):
                u0, u1 = sorted((sg * (half - 0.45), sg * (half + 0.2)))
                wl.box(acc, u0, u1, 0.0, 0.2, BZ - 0.02, ztop_c, trim, role="Trim")

        # ---- side-wall frieze boards (close the rafter bays over the walls)
        for s in ("left", "right"):
            walls[s].box(acc, -D / 2 - 0.2, D / 2 + 0.2, -CT, 0.18, WZ1 - 0.42, z_du(W / 2) + 0.02, trim, role="Trim")

        # ---- front door opening: casing, jambs, threshold
        fw = walls["front"]
        cw = 0.35
        fw.box(acc, du0 - cw, du0, 0.0, 0.2, BZ - 0.02, dz1 + cw, trim, role="Trim")
        fw.box(acc, du1, du1 + cw, 0.0, 0.2, BZ - 0.02, dz1 + cw, trim, role="Trim")
        fw.box(acc, du0 - cw - 0.05, du1 + cw + 0.05, 0.0, 0.22, dz1, dz1 + cw + 0.05, trim, role="Trim")
        fw.box(acc, du0 - cw - 0.12, du1 + cw + 0.12, 0.0, 0.3, dz1 + cw + 0.03, dz1 + cw + 0.13, trim, role="Trim")
        for u0, u1 in ((du0 - 0.01, du0 + 0.06), (du1 - 0.06, du1 + 0.01)):
            fw.box(acc, u0, u1, -CT - 0.02, 0.02, BZ - 0.02, dz1 + 0.01, trim, role="Trim", bev=0)
        fw.box(acc, du0, du1, -CT - 0.02, 0.02, dz1 - 0.06, dz1 + 0.01, trim, role="Trim", bev=0)
        fw.box(acc, du0 - 0.02, du1 + 0.02, -CT - 0.04, 0.24, BZ - 0.05, BZ + 0.06, "wood_dk", role="Threshold",
               bev=0.02)

        # ---- door leaf (moving): vertical V-groove planks, Z-brace, strap hinges, D-pull
        lu0, lu1 = du0 + 0.06 + 0.02, du1 - 0.06 - 0.02
        lz0, lz1 = BZ + 0.08, dz1 - 0.08
        n0, n1 = -0.2, -0.06
        npl = 5
        pw = (lu1 - lu0) / npl
        for i in range(npl):
            fw.box(acc, lu0 + i * pw, lu0 + (i + 1) * pw, n0, n1, lz0, lz1, siding, role="Door", keep=True, bev=0.035)
        bn0, bn1 = n1 - 0.01, n1 + 0.1           # brace boards
        bw = 0.42
        su0, su1 = lu0 + bw, lu1 - bw            # inner edges of the stiles
        r0, r1 = lz0 + 0.3, lz1 - 0.3            # rail centres
        fw.box(acc, lu0, su0, bn0, bn1, lz0 + 0.02, lz1 - 0.02, trim, role="DoorBrace", keep=True)
        fw.box(acc, su1, lu1, bn0, bn1, lz0 + 0.02, lz1 - 0.02, trim, role="DoorBrace", keep=True)
        for zc in (r0, r1):
            fw.box(acc, su0 - 0.02, su1 + 0.02, bn0, bn1, zc - bw / 2, zc + bw / 2, trim, role="DoorBrace", keep=True)
        za, zb_ = r0 + bw / 2 - 0.02, r1 - bw / 2 + 0.02     # diagonal: hinge side bottom -> latch side top
        ang = math.atan2(zb_ - za, su1 - su0)
        hv = bw / math.cos(ang)
        fw.poly(acc, [(su0, za), (su0, za + hv), (su1, zb_), (su1, zb_ - hv)], bn0 + 0.005, bn1 - 0.005, trim,
                bev=0.03, role="DoorBrace", keep=True)
        # strap hinges over the rails + barrels on the hinge line, fixed leaves on the casing
        hn = bn1
        for zc in (r0, r1):
            fw.poly(acc, [(du0 - 0.02, zc - 0.11), (du0 + 1.1, zc - 0.11), (du0 + 1.4, zc - 0.03),
                          (du0 + 1.4, zc + 0.03), (du0 + 1.1, zc + 0.11), (du0 - 0.02, zc + 0.11)],
                    hn - 0.01, hn + 0.03, "blk_metal", bev=0.01, role="DoorHardware", keep=True)
            ring = [(du0 - 0.02 + 0.07 * math.cos(t), hn + 0.04 + 0.07 * math.sin(t))
                    for t in (i * math.tau / 6 for i in range(6))]
            acc.hull([fw.p(u, n, z) for u, n in ring for z in (zc - 0.2, zc + 0.2)], "blk_metal",
                     "DoorHardware", keep=True)
            fw.box(acc, du0 - 0.32, du0 - 0.06, 0.19, 0.23, zc - 0.17, zc + 0.17, "blk_metal", role="Metal",
                   bev=0.01)
        hu = lu1 - bw / 2                          # D-pull on the latch stile
        hz = 3.0 + BZ
        for z in (hz - 0.35, hz + 0.35):
            fw.box(acc, hu - 0.05, hu + 0.05, bn1 - 0.01, bn1 + 0.04, z - 0.09, z + 0.09, "blk_metal",
                   role="DoorHardware", keep=True, bev=0.012)
            fw.box(acc, hu - 0.035, hu + 0.035, bn1, bn1 + 0.2, z - 0.035, z + 0.035, "blk_metal",
                   role="DoorHardware", keep=True, bev=0.01)
        fw.box(acc, hu - 0.04, hu + 0.04, bn1 + 0.13, bn1 + 0.21, hz - 0.42, hz + 0.42, "blk_metal",
               role="DoorHardware", keep=True, bev=0.02)

        # ---- window on the +X wall: casing, sill + apron, jamb liners, sash, glass, muntins
        rw = walls["right"]
        rw.box(acc, wu0 - cw, wu0, 0.0, 0.2, wz0, wz1 + cw, trim, role="Trim")
        rw.box(acc, wu1, wu1 + cw, 0.0, 0.2, wz0, wz1 + cw, trim, role="Trim")
        rw.box(acc, wu0 - cw - 0.05, wu1 + cw + 0.05, 0.0, 0.22, wz1, wz1 + cw + 0.05, trim, role="Trim")
        rw.box(acc, wu0 - cw - 0.15, wu1 + cw + 0.15, -CT + 0.05, 0.38, wz0 - 0.16, wz0 + 0.02, trim, role="Trim")
        rw.box(acc, wu0 - cw + 0.05, wu1 + cw - 0.05, 0.0, 0.17, wz0 - 0.5, wz0 - 0.14, trim, role="Trim")
        for u0, u1 in ((wu0 - 0.01, wu0 + 0.06), (wu1 - 0.06, wu1 + 0.01)):
            rw.box(acc, u0, u1, -CT - 0.02, 0.02, wz0, wz1, trim, role="Trim", bev=0)
        rw.box(acc, wu0, wu1, -CT - 0.02, 0.02, wz1 - 0.06, wz1 + 0.01, trim, role="Trim", bev=0)
        sf = 0.16
        sn0, sn1 = -0.22, -0.06
        rw.box(acc, wu0 + 0.05, wu0 + 0.05 + sf, sn0, sn1, wz0 + 0.01, wz1 - 0.05, trim, role="Trim", bev=0.02)
        rw.box(acc, wu1 - 0.05 - sf, wu1 - 0.05, sn0, sn1, wz0 + 0.01, wz1 - 0.05, trim, role="Trim", bev=0.02)
        rw.box(acc, wu0 + 0.05, wu1 - 0.05, sn0, sn1, wz1 - 0.05 - sf, wz1 - 0.05, trim, role="Trim", bev=0.02)
        rw.box(acc, wu0 + 0.05, wu1 - 0.05, sn0, sn1, wz0 + 0.01, wz0 + 0.01 + sf, trim, role="Trim", bev=0.02)
        gi = 0.05 + sf - 0.04
        rw.box(acc, wu0 + gi, wu1 - gi, -0.16, -0.12, wz0 + 0.01 + sf - 0.04, wz1 - 0.05 - sf + 0.04, "glass",
               role="CleanGlass", keep=True, bev=0.01)
        mc_u, mc_z = (wu0 + wu1) / 2, (wz0 + 0.01 + sf + wz1 - 0.05 - sf) / 2
        rw.box(acc, mc_u - 0.05, mc_u + 0.05, -0.13, -0.05, wz0 + 0.1, wz1 - 0.1, trim, role="Trim", bev=0.015)
        rw.box(acc, wu0 + 0.1, wu1 - 0.1, -0.13, -0.05, mc_z - 0.05, mc_z + 0.05, trim, role="Trim", bev=0.015)

        # ---- louvered gable vents (front + back)
        if vents:
            v0, v1, vz0, vz1 = vent
            for s in ("front", "back"):
                wl = walls[s]
                wl.box(acc, v0 + 0.05, v1 - 0.05, -0.02, 0.03, vz0 + 0.05, vz1 - 0.05, "black", role="VentBack",
                       bev=0.0)
                wl.box(acc, v0 - 0.2, v0, 0.0, 0.2, vz0 - 0.2, vz1 + 0.2, trim, role="Trim")
                wl.box(acc, v1, v1 + 0.2, 0.0, 0.2, vz0 - 0.2, vz1 + 0.2, trim, role="Trim")
                wl.box(acc, v0, v1, 0.0, 0.2, vz1, vz1 + 0.2, trim, role="Trim")
                wl.box(acc, v0, v1, 0.0, 0.24, vz0 - 0.2, vz0, trim, role="Trim")
                nl = 4
                for i in range(nl):
                    zc = vz0 + (i + 0.5) * (vz1 - vz0) / nl
                    wl.poly(acc, [(v0 - 0.01, zc - 0.1), (v1 + 0.01, zc - 0.1), (v1 + 0.01, zc + 0.08),
                                  (v0 - 0.01, zc + 0.08)], 0.02, 0.06, trim, role="Trim")
                    wl.poly(acc, [(v0 - 0.01, zc - 0.11), (v1 + 0.01, zc - 0.11), (v1 + 0.01, zc - 0.07),
                                  (v0 - 0.01, zc - 0.07), (v0 - 0.01, zc + 0.12), (v1 + 0.01, zc + 0.12)],
                            0.02, 0.17, trim, role="Trim")

        # ---- rafters (sit on the side walls, tails exposed under the eaves) + ridge board + deck
        nR = max(3, math.ceil(D / 1.75) + 1)
        for i in range(nR):
            y = -(D / 2 - 0.16) + i * (D - 0.32) / (nR - 1)
            for sg in (-1, 1):
                xa, xb = sg * 0.07, sg * (xe - 0.1)
                acc.hull([(x, y + dy, z) for x in (xa, xb) for dy in (-0.075, 0.075)
                          for z in (z_rb(x), z_du(x) + 0.01)], "birch", "Core")
        acc.hull([(x, y, z) for x in (-0.075, 0.075) for y in (-D / 2 + 0.1, D / 2 - 0.1)
                  for z in (z_rb(0) - 0.15, apex + 0.01)], "birch", "Core")
        yR = D / 2 + OVY
        for sg in (-1, 1):
            acc.hull([(x, y, z) for x in (0.0, sg * xe) for y in (-yR, yR) for z in (z_du(x), z_du(x) + tv)],
                     "birch", "Core")

        # ---- fascia (eaves) and rake boards (gable ends)
        for sg in (-1, 1):
            x0, x1 = sorted((sg * (xe - 0.01), sg * (xe + 0.12)))
            acc.hull([(x, y, z) for x in (x0, x1) for y in (-yR - 0.13, yR + 0.13)
                      for z in (z_du(xe) - 0.3, z_du(x) + tv)], trim, "Trim", bev=0.03)   # top follows the pitch
            # dark underlayment over the deck and fascia: what shows through the shingle gaps
            acc.hull([(x, y, z_du(x) + tv + dz) for x in (0.0, sg * (xe + 0.12)) for y in (-yR, yR)
                      for dz in (-0.01, 0.015)], roof, "Shingles")
            for ys in (-1, 1):
                y0, y1 = sorted((ys * (yR - 0.01), ys * (yR + 0.13)))
                pts = []
                for x in (0.0, sg * (xe + 0.12)):
                    for z in (z_du(x) - 0.3, z_du(x) + tv + 0.08):
                        pts += [(x, y0, z), (x, y1, z)]
                acc.hull(pts, trim, "Trim", bev=0.03)

        # ---- shingles: staggered tab courses on the deck, gaps between tabs
        Ls = xe * nrm                                  # slope length (top of deck, eave -> ridge)
        Es, lap, tw, gap = 0.5, 0.28, 1.25, 0.06
        for sg in (-1, 1):
            up = Vector((-sg, 0, k)).normalized()
            nv = Vector((sg * k, 0, 1)).normalized()
            base = Vector((sg * xe, 0, z_du(xe))) + nv * TD

            def P(s, y, n, up=up, nv=nv, base=base):
                q = base + up * s + nv * n
                return (q.x, y, q.z)

            i = 0
            s0 = -0.08
            while s0 < Ls - 0.2:
                s1 = min(s0 + Es + lap, Ls - 0.02)
                off = (tw / 2) * (i % 2)
                y = -yR - 0.06 - off
                while y < yR + 0.06:
                    ya, yb = max(y, -yR - 0.06), min(y + tw - gap, yR + 0.06)
                    if yb - ya > 0.1:
                        acc.hull([P(s, yy, n) for yy in (ya, yb) for s, n in
                                  ((s0, 0.0), (s0, 0.075), (s1, 0.025), (s1, 0.0))], roof, "Shingles")
                    y += tw
                s0 += Es
                i += 1
        # ridge cap shingles: overlapping V pieces along the ridge, thick end facing -Y
        ztop = apex + tv + 0.02
        cx = 0.5 / nrm
        y = -yR - 0.08
        while y < yR + 0.08:
            y1 = min(y + 0.95, yR + 0.08)
            pts = []
            for yy, t in ((y, 0.11), (y1, 0.05)):
                for sg in (-1, 1):
                    pts += [(sg * cx, yy, ztop - k * cx - 0.02), (sg * cx, yy, ztop - k * cx + t)]
                pts += [(0, yy, ztop + t + 0.02), (0, yy, ztop - 0.1)]
            acc.hull(pts, roof, "Shingles")
            y += 0.82

        acc.finish()


if __name__ == "__main__":
    lib = Library("gen_outbuildings")
    shed(lib, "ShedA")
    shed(lib, "ShedB", W=8.0, D=6.0, WZ1=7.2, win=(2.4, 3.5, 5.6), siding="cab_sage", trim="paint_cr",
         roof="shingle_br", vents=False, notes="Smaller colour variant of ShedA (sage / cream / brown).")
    lib.finish()
