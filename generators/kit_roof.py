"""Shell kit part 3: roof modules, gutters and downspouts, exterior trim runs, foundation strips, chimney
(kit/KIT_SPEC.md, ASSET_LIB.md section 5 "Trim / Roof / Foundation").

Replaces the old Suburban House roof and skin trim (reference/suburban-house/HouseShell.py build_roofs(), build_skin(),
build_porch() gutter bits): Roof_Main, Roof_Main_Ridges, Roof_Main_Courses, Roof_Garage, Roof_Garage_Ridge,
Garage_GableFront / Garage_GableBack, Gutters_Main, Gutter_Garage, Downspout_*, Trim_Frieze, Trim_BellyBand,
Trim_WaterTable, Trim_GarageBand, Trim_CornerBoards, Foundation_Brick.

Brief
- Seen from the street, the yard and the roof itself (players can walk on it), avatar ~5 studs. The read: a dark grey
  asphalt roof with real shingle courses (slotted 3-tab look), a darker ridge / hip cap, a white fascia with a white
  vented soffit under deep (2 stud) eaves, white K-style gutters with downspouts down the walls, white trim bands on
  sage lap siding and a brick-faced foundation band.
- Numbers (KIT_SPEC + HOUSE_SPEC): wall lines on a 2 grid, exterior walls 1.0 thick centred on the wall line, wall
  top of the main house 30.0 (ground 15.2 + upper 13.8 over the 1.0 slab), garage wall top 13.6 (13.0 over the 0.6
  floor). Eaves overhang 2 from the outer wall face. Main house: hip roof, span 56 (wall lines y -10 .. 46), pitch
  5/12, length 80 (x -36 .. 44) = hip end 28 + gable middle 24 (16 + 8) + hip end 28. Garage: gable roof, ridge along
  Y, span 34 (x -70 .. -36), pitch 6/12, length 40 (y -10 .. 30); its +X side dies into the house wall (no eave).
- Every roof piece is built with its pivot z = 0 = the wall top: the fascia and the soffit bottoms sit exactly at
  z 0, so a piece placed on the 30.0 wall top has pivot z = 30.0. Eave section (y across the ridge, outward):
  outer wall face at S/2 + 0.5, soffit to S/2 + 2.5, fascia 0.15 x 0.8, deck (sheathing, dark edge) 0.2 thick
  overhanging the fascia by 0.05, shingle courses 1.0 exposure, 0.09 butt, slots every 8/3 (offset half a slot on
  every other course, phase locked to the piece ends so pieces tile), ridge / hip caps of overlapping V shingles.
- Shingle course = one bevel-wedged strip per course with a slotted lower edge (top face + butt + slot walls; the
  hidden underside and back are not built). Slots and the deck underneath are dark (`ridge`).
- Budgets: roof sections <= 6,000 tris, everything else <= 2,500. Collision Hull on roof pieces (walkable slope);
  trims, gutters, caps, vents non-colliding.
"""

import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, bbox  # noqa: E402

# ------------------------------------------------------------------ numbers
OVH = 2.0          # eave overhang from the outer wall face
FT, FZ = 0.15, 0.8  # fascia thickness / height (bottom at the wall top, z 0)
DOV = 0.05         # deck overhang past the fascia
TD = 0.2           # deck (sheathing) thickness, perpendicular to the slope
T = 0.09           # shingle butt thickness
E = 1.0            # shingle exposure (along the slope)
S0 = -0.06         # first course starts 0.06 past the deck edge (drip)
PITCH = 8.0 / 3.0  # slot spacing: divides 8, so every 8/16 piece tiles slot for slot
NW, NH = 0.1, 0.55  # slot width / depth
SOF = 0.08         # soffit panel thickness (bottom at z 0)
BODY_Z = 0.05      # hidden roof body starts here (above the soffit bottom, below its top)
VENT_W = 0.4       # continuous soffit vent strip
RD = 0.95          # rake overhang depth: deck top to rake soffit (vertical)
RAKE_O = 2.0       # rake overhang from the gable outer face
CAP_W = 0.5        # half width of ridge / hip caps (horizontal)
# lap siding numbers copied from kit_walls.py so gable siding matches the wall pieces
SID_OUT, SID_IN, SID_TOP = -0.50, -0.32, -0.36
WT_TOP, SID_E = 0.72, 0.8

R90 = Matrix.Rotation(math.radians(90), 4, "Z")      # section frame (end at -X) -> end-piece frame (end at -Y)


# ------------------------------------------------------------------ geometry accumulator
class Acc:
    """Collects geometry per (role, swatch, raw, collide) into one bmesh each. hull(): convex hull of points with an
    optional chamfer. face(): raw polygon (counter-clockwise seen from outside, no normal recalculation): used for
    the open shingle strips. prism(): a closed profile extruded along X or Y with flat (tileable) ends.
    xf: transform applied to every point (end pieces are built in the section frame and turned 90 deg)."""

    def __init__(self, a, xf=None):
        self.a = a
        self.bms = {}
        self.xf = xf or Matrix.Identity(4)

    def _bm(self, role, sw, raw, collide):
        return self.bms.setdefault((role or sw, sw, raw, collide), bmesh.new())

    def hull(self, pts, sw, role=None, bev=0.0, collide=True):
        bm = self._bm(role, sw, False, collide)
        vs = [bm.verts.new(self.xf @ Vector(p)) for p in pts]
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
            if sharp:
                short = min(e.calc_length() for e in sharp)
                bmesh.ops.bevel(bm, geom=sharp, offset=min(bev, short * 0.3), offset_type="OFFSET", segments=1,
                                profile=0.5, affect="EDGES", clamp_overlap=True)

    def box(self, lo, hi, sw, role=None, bev=0.03, collide=True):
        self.hull([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], sw, role,
                  bev, collide)

    def face(self, pts, sw, role=None, collide=False):
        bm = self._bm(role, sw, True, collide)
        bm.faces.new([bm.verts.new(self.xf @ Vector(p)) for p in pts])

    def prism(self, prof, a0, a1, sw, axis="x", role=None, collide=True):
        """prof: closed (h, z) polygon, h = y for axis x, x for axis y. Ends flat (no chamfer) so runs tile."""
        bm = self._bm(role, sw, False, collide)

        def P(t, h, z):
            return self.xf @ Vector((t, h, z) if axis == "x" else (h, t, z))
        A = [bm.verts.new(P(a0, h, z)) for h, z in prof]
        B = [bm.verts.new(P(a1, h, z)) for h, z in prof]
        n = len(prof)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], A[j], B[j], B[i]))
        bm.faces.new(A)
        bm.faces.new(list(reversed(B)))

    def finish(self):
        for (role, sw, raw, collide), bm in self.bms.items():
            bm.normal_update()
            self.a._finish(role, bm, sw, recalc=not raw, collide=collide)


def board(h0, h1, z0, z1, ch=0.03):
    """Rectangular (h, z) board profile, outward = -h (h0 < h1, h0 is the outer face), outer edges chamfered."""
    return [(h1, z0), (h0 + ch, z0), (h0, z0 + ch), (h0, z1 - ch), (h0 + ch, z1), (h1, z1)]


def pivot_of(objs):
    lo, hi = bbox(objs)
    return Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)), lo, hi


def rel(objs, pts):
    """Positions of named reference points relative to the asset pivot (bottom centre), as text."""
    piv = pivot_of(objs)[0]
    return "; ".join(f"{k} at pivot ({(v - piv).x:+.2f}, {(v - piv).y:+.2f}, {(v - piv).z:+.2f})"
                     for k, v in pts.items())


# ------------------------------------------------------------------ roof geometry
class Plane:
    """A roof face: O = deck top on the eave edge, S = up-slope, N = out of the roof, U = S x N (along the eave)."""

    def __init__(self, O, S, N):
        self.O, self.S, self.N = Vector(O), Vector(S).normalized(), Vector(N).normalized()
        self.U = self.S.cross(self.N)

    def p(self, u, s, n):
        return tuple(self.O + self.U * u + self.S * s + self.N * n)


class Roof:
    """Section frame: ridge along X at y = 0, eaves at y = +-ee, wall top z = 0, wall lines at y = +-S/2."""

    def __init__(self, S, k):
        self.S, self.k = S, k
        self.d = S / 2 + 0.5                 # outer wall face
        self.e = self.d + OVH                # fascia back face
        self.ee = self.e + FT + DOV          # deck edge
        self.nrm = math.hypot(1, k)
        self.c, self.sn = 1 / self.nrm, k / self.nrm
        self.tv = TD * self.nrm              # deck thickness, vertical
        self.Zedge = FZ + self.tv - k * (FT + DOV)   # deck top at the deck edge (deck bottom = FZ at the fascia)
        self.Ls = self.ee * self.nrm         # slope length, deck edge -> ridge
        self.yc = S / 2 - 0.5                # abutting side: face of the neighbouring (house) wall

    def zt(self, y):
        return self.Zedge + self.k * (self.ee - abs(y))

    def zdb(self, y):
        return self.zt(y) - self.tv

    def s_of(self, y):
        return (self.ee - abs(y)) * self.nrm

    def plane(self, side):
        return Plane((0, side * self.ee, self.Zedge), (0, -side * self.c, self.sn), (0, side * self.sn, self.c))

    def hip_plane(self):
        return Plane((-self.ee, 0, self.Zedge), (self.c, 0, self.sn), (-self.sn, 0, self.c))


def notch_fn(ref, sgn):
    """Slot positions along a face: world coordinate ref + PITCH * (i + 0.25 + 0.5 * odd course); u = sgn * coord."""
    def f(ci, u0, u1):
        a, b = sorted((sgn * u0, sgn * u1))
        off = 0.25 + 0.5 * (ci % 2)
        i0 = math.floor((a - ref) / PITCH - off) - 1
        out = []
        i = i0
        while True:
            x = ref + PITCH * (i + off)
            if x > b:
                break
            if x >= a:
                out.append(sgn * x)
            i += 1
        return sorted(out)
    return f


def courses(acc, pl, urange, smin, smax, notch, ends=(True, True), sw="roof"):
    """Shingle courses on plane pl between slope coords smin..smax; urange(s) -> (u0, u1) clip of the face."""
    ci = -1
    while True:
        ci += 1
        s0 = S0 + ci * E
        s1 = s0 + E
        if s0 >= smax - 0.03:
            break
        if s1 <= smin + 0.03:
            continue
        a, b = max(s0, smin), min(s1, smax)

        def nt(s, s0=s0):
            return T * (1 - (s - s0) / E)
        ua0, ua1 = urange(a)
        ub0, ub1 = urange(b)
        if ua1 - ua0 < 0.1:
            continue
        low = [(ua0, a)]
        if a == s0:
            h = min(NH, (b - a) * 0.7)
            r0, r1 = urange(a + h)
            for uc in notch(ci, ua0, ua1):
                if uc - NW / 2 < max(ua0, r0) + 0.2 or uc + NW / 2 > min(ua1, r1) - 0.2:
                    continue
                low += [(uc - NW / 2, a), (uc - NW / 2, a + h), (uc + NW / 2, a + h), (uc + NW / 2, a)]
        low.append((ua1, a))
        up = [(ub1, b), (ub0, b)] if ub1 - ub0 > 2e-3 else [((ub0 + ub1) / 2, b)]
        poly = low + up
        acc.face([pl.p(u, s, nt(s)) for u, s in poly], sw)
        for (u0, s0_), (u1, s1_) in zip(low, low[1:]):
            acc.face([pl.p(u0, s0_, nt(s0_)), pl.p(u0, s0_, 0), pl.p(u1, s1_, 0), pl.p(u1, s1_, nt(s1_))], sw)
        if ends[0]:
            (pu, ps), (qu, qs) = up[-1], low[0]
            acc.face([pl.p(pu, ps, nt(ps)), pl.p(pu, ps, 0), pl.p(qu, qs, 0), pl.p(qu, qs, nt(qs))], sw)
        if ends[1]:
            (pu, ps), (qu, qs) = low[-1], up[0]
            acc.face([pl.p(pu, ps, nt(ps)), pl.p(pu, ps, 0), pl.p(qu, qs, 0), pl.p(qu, qs, nt(qs))], sw)


def cap_run(acc, A, B, H, sw="ridge", piece=1.0, step=0.85):
    """Ridge / hip cap: overlapping V shingles along the plan line A -> B (thick butt at the A end of each piece).
    H(x, y) = roof surface height (top of the shingles)."""
    A, B = Vector((A[0], A[1], 0)), Vector((B[0], B[1], 0))
    L = (B - A).length
    dv = (B - A) / L
    w = Vector((-dv.y, dv.x, 0))
    q = 0.0
    while q < L - 0.05:
        q1 = min(q + piece, L)
        pts = []
        for qq, th in ((q, 0.11), (q1, 0.05)):
            C = A + dv * qq
            for sg in (-1, 1):
                P = C + w * (sg * CAP_W)
                z = H(P.x, P.y)
                pts += [(P.x, P.y, z - 0.03), (P.x, P.y, z + th * 0.6)]
            zc = H(C.x, C.y)
            pts += [(C.x, C.y, zc + th + 0.05), (C.x, C.y, zc - 0.12)]
        acc.hull(pts, sw, "Cap", collide=False)
        q += step


def eave(acc, R, side, x0, x1, xs0=None, soffit=True):
    """Fascia (x0..x1), soffit panels with a recessed vent strip (xs0..x1) along one eave of the section frame."""
    e, d = R.e, R.d
    xs0 = x0 if xs0 is None else xs0
    # fascia: outward = side; build with h = side * y so the profile helper's outward is -h
    prof = board(-(e + FT), -e, 0.0, FZ)
    acc.prism([(-side * h, z) for h, z in prof], x0, x1, "trim", role="Fascia")
    if not soffit:
        return
    vc = (d + e) / 2
    for h0, h1 in ((d - 0.1, vc - VENT_W / 2), (vc + VENT_W / 2, e + 0.02)):
        acc.prism([(side * h0, 0), (side * h1, 0), (side * h1, SOF), (side * h0, SOF)], xs0, x1, "soffit",
                  role="Soffit")
    acc.prism([(side * (vc - VENT_W / 2 - 0.01), 0.03), (side * (vc + VENT_W / 2 + 0.01), 0.03),
               (side * (vc + VENT_W / 2 + 0.01), SOF + 0.01), (side * (vc - VENT_W / 2 - 0.01), SOF + 0.01)],
              xs0, x1, "gutter_in", role="Vent", collide=False)


def flashing(acc, R, cut, x0, x1):
    """Step flashing where the roof dies into a taller wall (cut side, wall face at y = cut * yc)."""
    yc = R.yc
    y1, y2 = yc - 0.01, yc - 0.45
    pts = []
    for x in (x0, x1):
        pts += [(x, cut * y1, R.zt(yc) + 0.6), (x, cut * (y1 - 0.06), R.zt(yc) + 0.6),
                (x, cut * y1, R.zt(yc) - 0.05),
                (x, cut * y2, R.zt(y2) + T * 0.6), (x, cut * y2, R.zt(y2) + T * 0.6 + 0.04)]
    acc.hull(pts, "blk_metal", "Flashing", collide=False)


def roof_section(lib, name, R, L, cut=0):
    x0, x1 = -L / 2, L / 2
    ycut = R.yc + 0.2                     # abutting side runs 0.2 into the neighbouring wall (hidden in its siding)
    with lib.asset(name, category="ShellRoof", collision="Hull") as a:
        acc = Acc(a)

        def yend(s, outer):
            return s * (ycut if s == cut else outer)
        pts = []
        for x in (x0, x1):
            pts.append((x, 0, R.zdb(0)))
            for s in (-1, 1):
                ys = yend(s, R.e)
                pts += [(x, ys, BODY_Z), (x, ys, R.zdb(ys))]
        acc.hull(pts, "soffit", "Body")
        for s in (-1, 1):
            ys = yend(s, R.ee)
            acc.hull([(x, y, z) for x in (x0, x1) for y in (0, ys) for z in (R.zdb(y), R.zt(y))], "ridge", "Deck")
            pl = R.plane(s)
            smin = R.s_of(ycut) if s == cut else -1.0
            ur = (lambda q: (x0, x1)) if s < 0 else (lambda q: (-x1, -x0))
            courses(acc, pl, ur, smin, R.Ls, notch_fn(x0, -s))
            if s != cut:
                eave(acc, R, s, x0, x1)
            else:
                flashing(acc, R, cut, x0, x1)
        cap_run(acc, (x0, 0), (x1, 0), lambda x, y: R.zt(y) + T * 0.55)
        acc.finish()
    objs = a.rec["objects"]
    piv, lo, hi = pivot_of(objs)
    ref = {"wall top / eave reference (front wall line)": Vector((0, -R.S / 2, 0)),
           "ridge line": Vector((0, 0, 0))}
    side_txt = ("both eaves free" if not cut else
                f"the +Y side has no eave: it dies into a taller wall whose outer face is at wall line - 0.5 "
                f"(the roof runs 0.2 into that wall's siding, with step flashing on top)")
    a.rec["notes"] = (
        f"Gable roof section, span {R.S:g} (wall line to wall line), pitch {round(R.k * 12):g}/12, length {L:g} "
        f"along X (ridge along X), {side_txt}. EAVE HEIGHT REFERENCE: pivot z = the wall top (fascia and soffit "
        f"bottoms sit exactly on it), so on the main house place pivot z = 30.0 (garage 13.6). The wall lines are at "
        f"y = ridge line -+ {R.S / 2:g}; {rel(objs, ref)}. Ridge deck top {R.zt(0):.2f} above the wall top, "
        f"overall height {hi.z - lo.z:.2f}. Ends at x = +-{L / 2:g} are flat joints: butt sections end to end on the "
        f"2 grid (slots stay in phase), close the run with RoofHipCorner* or RoofGableEnd* pieces. Shingles, caps, "
        f"vents non-colliding; body + deck Hull (walkable).")


def hip_corner(lib, name, R, half):
    """Half a hip end. Built in the section frame (hip at -X, joint plane x = 0, half = -1 -> y <= 0) and turned so
    the hip face looks -Y."""
    e, d, ee, k = R.e, R.d, R.ee, R.k
    h = half
    with lib.asset(name, category="ShellRoof", collision="Hull") as a:
        acc = Acc(a, R90)
        acc.hull([(-e, 0, BODY_Z), (0, 0, BODY_Z), (-e, h * e, BODY_Z), (0, h * e, BODY_Z),
                  (-e, h * e, FZ), (0, h * e, FZ), (-e, 0, FZ), (0, 0, R.zdb(0))], "soffit", "Body")

        def ztop(x, y):
            return R.Zedge + k * min(ee - abs(y), ee + x)
        for tri in (((-ee, h * ee), (0, h * ee), (0, 0)), ((-ee, h * ee), (-ee, 0), (0, 0))):
            acc.hull([(x, y, ztop(x, y) - dz) for x, y in tri for dz in (0, R.tv)], "ridge", "Deck")
        # side slope (trapezoid -> triangle up to the hip line) and half the hip face
        if h < 0:
            courses(acc, R.plane(-1), lambda s: (-ee + s * R.c, 0.0), -1, R.Ls, notch_fn(0.0, 1), ends=(False, False))
            courses(acc, R.hip_plane(), lambda s: (0.0, ee - s * R.c), -1, R.Ls, notch_fn(0.0, -1),
                    ends=(False, False))
        else:
            courses(acc, R.plane(1), lambda s: (0.0, ee - s * R.c), -1, R.Ls, notch_fn(0.0, -1), ends=(False, False))
            courses(acc, R.hip_plane(), lambda s: (-(ee - s * R.c), 0.0), -1, R.Ls, notch_fn(0.0, -1),
                    ends=(False, False))
        cap_run(acc, (-ee - 0.04, h * (ee + 0.04)), (0, 0), lambda x, y: ztop(min(x, 0), y) + T * 0.55)
        # eave along the side (x -e-FT .. 0) and along the hip end (y 0 .. h(e+FT))
        eave(acc, R, h, -e - FT, 0.0, soffit=False)
        prof = board(-(e + FT), -e, 0.0, FZ)
        yr = sorted((0.0, h * (e + FT)))
        acc.prism(prof, yr[0], yr[1], "trim", axis="y", role="Fascia")
        # soffit panels + vent strips along both eaves, mitred on the corner diagonal (x = -|y|)
        vc = (d + e) / 2
        for t0, t1, z0, z1, sw, role, col in ((d - 0.1, vc - VENT_W / 2, 0.0, SOF, "soffit", "Soffit", True),
                                              (vc + VENT_W / 2, e + 0.02, 0.0, SOF, "soffit", "Soffit", True),
                                              (vc - VENT_W / 2 - 0.01, vc + VENT_W / 2 + 0.01, 0.03, SOF + 0.01,
                                               "gutter_in", "Vent", False)):
            for quad in (((-t0, h * t0), (0, h * t0), (0, h * t1), (-t1, h * t1)),
                         ((-t0, h * t0), (-t0, 0), (-t1, 0), (-t1, h * t1))):
                acc.hull([(x, y, z) for x, y in quad for z in (z0, z1)], sw, role, collide=col)
        acc.finish()
    objs = a.rec["objects"]
    ref = {"joint/ridge point (where the ridge starts and the gable sections butt on)": R90 @ Vector((0, 0, 0)),
           "end wall line x side-wall line corner": R90 @ Vector((-R.S / 2, h * R.S / 2, 0))}
    lr = "right" if h < 0 else "left"
    a.rec["notes"] = (
        f"Hip roof corner: the {lr} half (seen from outside, looking at the hip face) of a hip end for span "
        f"{R.S:g}, pitch {round(k * 12):g}/12. Pair it with the other half to close a run of RoofGableS"
        f"{R.S:g}P{round(k * 12):g} sections: the hip face looks -Y, the sections run on from its +Y edge "
        f"(the joint plane) along +Y, so turn it 90 deg to meet sections whose ridge runs along X. EAVE HEIGHT "
        f"REFERENCE: pivot z = wall top (place on the 30.0 wall top). The hip end covers {R.S / 2:g} from the end "
        f"wall line to the ridge start. {rel(objs, ref)}. Both halves at one end share the same joint/ridge point; "
        f"at the far end use the same two pieces turned 180 deg. Hull collision (walkable).")


def gable_end(lib, name, R, cut=0, vent=True):
    """Gable end: gable wall triangle with siding, rake overhang (rake boards, rake soffit, eave box returns),
    shingles and ridge cap over the overhang. Built in the section frame (gable at -X, wall line x = 0 = joint
    plane), turned so the gable faces -Y. cut = section-frame side that dies into a taller wall."""
    e, d, ee, k = R.e, R.d, R.ee, R.k
    xo = -0.5 - RAKE_O          # rake overhang structure / rake board back
    xrb = xo - FT               # rake board face
    xdk = xrb - DOV             # deck end
    ycut = R.yc + 0.2
    sides = [s for s in (-1, 1) if s != cut]
    Rtop = R.zt(0) - RD         # rake soffit height at the ridge line

    def yend(s, outer):
        return s * (ycut if s == cut else outer)
    with lib.asset(name, category="ShellRoof", collision="Hull") as a:
        acc = Acc(a, R90)
        # rake overhang body (bottom = sloped rake soffit) and eave box returns
        for s in (-1, 1):
            ys = yend(s, e)
            acc.hull([(x, y, z) for x in (xo, 0) for y in (0, ys) for z in (R.zt(y) - RD, R.zdb(y))], "soffit",
                     "Body")
        for s in sides:
            acc.hull([(x, y, z) for x in (xo, 0) for y in (s * (d - 0.1), s * e) for z in (BODY_Z, R.zdb(y))],
                     "soffit", "Body")
            eave(acc, R, s, xrb, 0.0, xs0=xo)
        # deck, courses, cap
        for s in (-1, 1):
            ys = yend(s, ee)
            acc.hull([(x, y, z) for x in (xdk, 0) for y in (0, ys) for z in (R.zdb(y), R.zt(y))], "ridge", "Deck")
            smin = R.s_of(ycut) if s == cut else -1.0
            ur = (lambda q: (xdk - 0.06, 0.0)) if s < 0 else (lambda q: (0.0, -(xdk - 0.06)))
            courses(acc, R.plane(s), ur, smin, R.Ls, notch_fn(0.0, -s), ends=(s < 0, s > 0))
            if s == cut:
                flashing(acc, R, cut, xdk, 0.0)
        cap_run(acc, (xdk - 0.1, 0), (0, 0), lambda x, y: R.zt(y) + T * 0.55)
        # rake boards (sloped band) + box-return end boards at the eaves
        for s in (-1, 1):
            ys = yend(s, e + FT)
            acc.hull([(x, y, z) for x in (xrb, xo) for y in (0, ys)
                      for z in (max(0.0, R.zt(y) - RD - 0.07), R.zt(y) + 0.015)], "trim", "Rake", bev=0.03)
            if s != cut:
                acc.hull([(x, y, z) for x in (xrb, xo) for y in (s * (d - 0.35), s * (e + FT))
                          for z in (0.0, R.zt(y) - R.tv * 0.5)], "trim", "Rake", bev=0.03)
        # gable wall: core, base band, lap siding (clipped to the rake soffit), louvered vent
        yl, yr_ = -(ycut if cut == -1 else d), (ycut if cut == 1 else d)

        def rs(y):
            return R.zt(y) - RD + 0.05
        acc.hull([(x, y, z) for x in (-0.33, 0.0) for y, z in ((yl, 0), (yr_, 0), (yr_, rs(yr_)), (0, rs(0)),
                                                                (yl, rs(yl)))], "wall_core", "Core")
        acc.prism([(SID_IN, 0.0), (-0.60, 0.0), (-0.60, 0.6), (SID_OUT, WT_TOP), (SID_IN, WT_TOP)], yl, yr_, "trim",
                  axis="y", role="Band", collide=False)
        vw, vh = 3.0, 2.2
        vz0 = 3.6
        hole = (-vw / 2 - 0.05, vw / 2 + 0.05, vz0 - 0.05, vz0 + vh + 0.05) if vent else None

        def yr(z):
            return (Rtop - z) / k
        zb = WT_TOP
        first = True
        while yr(zb) > 0.3:
            zt = zb + SID_E

            def xo_(z, zb=zb, zt=zt):
                return SID_OUT + (SID_TOP - SID_OUT) * (z - zb) / (zt - zb)
            prof = [(SID_IN, zb), (SID_OUT + 0.03, zb), (xo_(zb + 0.03), zb + 0.03), (xo_(zt), zt), (SID_IN, zt)]
            spans = [(yl, yr_)]
            if hole and hole[2] < zt and hole[3] > zb:
                spans = [(yl, hole[0]), (hole[1], yr_)]
            for ya, yb in spans:
                pts = []
                for x, z in prof:
                    a0, b0 = max(ya, -yr(z), yl), min(yb, yr(z), yr_)
                    if b0 - a0 < 0.02:
                        m = (a0 + b0) / 2
                        a0, b0 = m - 0.01, m + 0.01
                    pts += [(x, a0, z), (x, b0, z)]
                acc.hull(pts, "siding", "Siding", collide=True)
                if not first:
                    sh = []
                    for x, z in ((SID_TOP + 0.006, zb - 0.06), (SID_OUT + 0.012, zb - 0.06),
                                 (SID_OUT + 0.012, zb + 0.005), (SID_TOP + 0.006, zb + 0.005)):
                        a0, b0 = max(ya, -yr(z), yl), min(yb, yr(z), yr_)
                        sh += [(x, a0, z), (x, b0, z)]
                    acc.hull(sh, "siding_sh", "SidingShadow", collide=False)
            first = False
            zb = zt
        if vent:
            u0, u1, z0, z1 = -vw / 2, vw / 2, vz0, vz0 + vh
            acc.box((-0.37, u0, z0), (-0.31, u1, z1), "black", "VentBack", bev=0.0, collide=False)
            fr = 0.24
            for lo_, hi_ in (((-0.56, u0 - fr, z0 - fr), (-0.32, u0, z1 + fr)),
                             ((-0.56, u1, z0 - fr), (-0.32, u1 + fr, z1 + fr)),
                             ((-0.56, u0, z1), (-0.32, u1, z1 + fr)),
                             ((-0.62, u0 - fr - 0.06, z0 - fr - 0.06), (-0.32, u1 + fr + 0.06, z0))):
                acc.box(lo_, hi_, "trim", "VentTrim", bev=0.025, collide=False)
            nl = 5
            for i in range(nl):
                zc = z0 + (i + 0.5) * (z1 - z0) / nl
                acc.hull([(x, y, z) for y in (u0 - 0.01, u1 + 0.01)
                          for x, z in ((-0.33, zc + 0.16), (-0.37, zc + 0.19), (-0.5, zc - 0.12), (-0.46, zc - 0.16))],
                         "trim", "VentTrim", collide=False)
        acc.finish()
    objs = a.rec["objects"]
    ref = {"gable wall line / joint plane centre (ridge line)": R90 @ Vector((0, 0, 0)),
           "side wall line": R90 @ Vector((0, -R.S / 2, 0))}
    abut = {0: "both eaves free", 1: "its left side (seen from outside) dies into a taller wall",
            -1: "its right side (seen from outside) dies into a taller wall"}[cut]
    a.rec["notes"] = (
        f"Gable end for RoofGableS{R.S:g}P{round(k * 12):g} sections ({abut}): gable wall triangle (core, lap siding "
        f"matching kit_walls, base band, louvered vent 3.0 x 2.2 at {vz0:g}-{vz0 + vh:g} above the wall top), "
        f"{RAKE_O:g} rake overhang with rake boards, sloped rake soffit, eave box returns, shingles and ridge cap. "
        f"The gable faces -Y; the gable wall line is the joint plane: sections run on from it along +Y (turn them 90 "
        f"deg so their ridge runs along Y). EAVE HEIGHT REFERENCE: pivot z = wall top (garage 13.6). "
        f"{rel(objs, ref)}. The gable wall sits on the end wall piece (its siding starts above a base band at z 0). "
        f"Hull collision.")


def cap_asset(lib, name, R, hip=False, L=8.0):
    with lib.asset(name, category="ShellRoof", collision="Box") as a:
        if not hip:
            acc = Acc(a)
            cap_run(acc, (-L / 2, 0), (L / 2, 0), lambda x, y: R.zt(y) + T * 0.55)
            acc.finish()
            ref_z = R.zt(0)
            desc = (f"Ridge cap run {L:g} long along X for pitch {round(R.k * 12):g}/12 (overlapping V shingles, "
                    f"thick butts facing -X).")
        else:
            hs = math.atan(R.k / math.sqrt(2))
            q = L * math.cos(hs) / math.sqrt(2)      # plan offset along each axis for 8 along the hip
            c0 = -R.ee / 2 - q / 2
            xf = Matrix.Rotation(math.radians(45), 4, "Z") @ Matrix.Translation((-c0, -c0, 0))
            acc = Acc(a, xf)

            def ztop(x, y):
                return R.Zedge + R.k * min(R.ee - abs(y), R.ee + x)
            cap_run(acc, (c0, c0), (c0 + q, c0 + q), lambda x, y: ztop(x, y) + T * 0.55)
            acc.finish()
            ref_z = ztop(c0, c0)
            desc = (f"Hip cap run {L:g} long (measured along the hip) for pitch {round(R.k * 12):g}/12: lies along +Y "
                    f"rising at {math.degrees(hs):.1f} deg (the hip slope), thick butts facing down-slope.")
    objs = a.rec["objects"]
    piv, lo, hi = pivot_of(objs)
    a.rec["notes"] = (desc + f" Spare part for custom roofs (the kit sections and hip corners carry their own caps). "
                      f"Its pivot is {ref_z - lo.z:.2f} below the roof deck top on the ridge/hip line at its low "
                      f"end. Non-colliding.")


# ------------------------------------------------------------------ gutters and downspouts
def gutter_outer():
    """K-style outer profile (y, z): back flat (y 0) against the fascia, front ogee toward -Y. Open polyline."""
    return [(0.0, 0.52), (0.0, 0.04), (-0.04, 0.0), (-0.36, 0.0), (-0.43, 0.05), (-0.45, 0.2), (-0.5, 0.25),
            (-0.55, 0.3), (-0.57, 0.42), (-0.6, 0.52)]


def offset_line(pts, t):
    """Offset an open polyline by t to the right of its direction (mitred)."""
    out = []
    n = len(pts)
    for i in range(n):
        ns = []
        for j in (i - 1, i):
            if 0 <= j < n - 1:
                dy, dz = pts[j + 1][0] - pts[j][0], pts[j + 1][1] - pts[j][1]
                ln = math.hypot(dy, dz)
                ns.append((dz / ln, -dy / ln))
        ny, nz = (sum(v[0] for v in ns), sum(v[1] for v in ns))
        ln = math.hypot(ny, nz)
        ny, nz = ny / ln, nz / ln
        cosh = max(0.5, ny * ns[0][0] + nz * ns[0][1])
        out.append((pts[i][0] + ny * t / cosh, pts[i][1] + nz * t / cosh))
    return out


GT = 0.035          # gutter wall thickness
GUT_TOP = 0.52


def gutter_profiles():
    outer = gutter_outer()
    inner = offset_line(outer, GT)
    shell = outer + inner[::-1]
    liner_in = offset_line(outer, GT + 0.012)
    liner = inner[1:-1] + liner_in[1:-1][::-1]
    return shell, liner


def gutter_run(lib, name, L):
    shell, liner = gutter_profiles()
    with lib.asset(name, category="ShellRoof", collision="Box") as a:
        acc = Acc(a)
        x0, x1 = -L / 2, L / 2
        acc.prism(shell, x0, x1, "gutter", role="Shell", collide=False)
        acc.prism(liner, x0, x1, "gutter_in", role="Liner", collide=False)
        # rolled front bead + back flange
        acc.prism(board(-0.64, -0.55, 0.47, GUT_TOP + 0.02, ch=0.02), x0, x1, "gutter", role="Shell", collide=False)
        # hidden hangers every 2 (clip on the bead, screw through the back into the fascia)
        n = int(round(L / 2))
        for i in range(n):
            x = x0 + 1.0 + 2.0 * i
            acc.box((x - 0.07, -0.6, 0.45), (x + 0.07, 0.0, 0.5), "gutter", "Shell", bev=0.015, collide=False)
            acc.box((x - 0.05, -0.12, 0.42), (x + 0.05, -0.02, 0.5), "gutter_in", "Liner", bev=0.01, collide=False)
        acc.finish()
    objs = a.rec["objects"]
    a.rec["notes"] = (
        f"K-style gutter run {L:g} long along X with hidden hangers every 2 (ends open: close with GutterEndCap or "
        f"GutterCornerOut). The back (+Y face) goes flat against the fascia face; pivot z = wall top + 0.23 (gutter "
        f"top 0.05 under the fascia top, the shingle drip lands in it). "
        f"Fascia face = roof deck edge - 0.05: on RoofGableS56P5 it is {28 + 0.5 + OVH + FT:.2f} from the ridge line "
        f"(span S: S/2 + 2.65). {rel(objs, {'back face centre at the bottom': Vector((0, 0, 0))})}. Non-colliding.")


def gutter_endcap(lib):
    outer = gutter_outer()
    with lib.asset("GutterEndCap", category="ShellRoof", collision="Box") as a:
        acc = Acc(a)
        acc.prism(outer, -0.03, 0.03, "gutter", axis="x", role="Shell", collide=False)
        acc.box((-0.05, -0.64, 0.47), (0.05, -0.55, GUT_TOP + 0.02), "gutter", "Shell", bev=0.02, collide=False)
        acc.finish()
    a.rec["notes"] = ("End cap plate for the K-style gutter runs (same profile, 0.06 thick, symmetric so it fits "
                      "either end). Back (+Y) against the fascia, pivot z = wall top + 0.23, centred on the run end. "
                      "Non-colliding.")


def gutter_corner(lib):
    """Outside corner: arm A along X (back on plane y = 0, x <= mitre), arm B along Y (back on x = 0, y >= mitre),
    mitred on the line x = -y (o = outward offset)."""
    shell, liner = gutter_profiles()
    with lib.asset("GutterCornerOut", category="ShellRoof", collision="Box") as a:
        acc = Acc(a)
        arm = 1.2
        for prof, sw, role in ((shell, "gutter", "Shell"), (liner, "gutter_in", "Liner")):
            for which in ("A", "B"):
                bm = acc._bm(role, sw, False, False)
                if which == "A":       # (y, z) profile, x from -arm to mitre (x = -y)
                    S = [bm.verts.new((-arm, y, z)) for y, z in prof]
                    M = [bm.verts.new((-y, y, z)) for y, z in prof]
                else:                  # turned: outward +X, profile y -> x = -y, y from mitre to +arm
                    S = [bm.verts.new((-y, arm, z)) for y, z in prof]
                    M = [bm.verts.new((-y, y, z)) for y, z in prof]
                n = len(prof)
                for i in range(n):
                    j = (i + 1) % n
                    bm.faces.new((S[i], S[j], M[j], M[i]))
                bm.faces.new(S)
                bm.faces.new(list(reversed(M)))
        acc.prism(board(-0.64, -0.55, 0.47, GUT_TOP + 0.02, ch=0.02), -arm, 0.6, "gutter", role="Shell",
                  collide=False)
        acc.prism([(-h, z) for h, z in board(-0.64, -0.55, 0.47, GUT_TOP + 0.02, ch=0.02)], -0.6, arm, "gutter",
                  axis="y", role="Shell", collide=False)
        acc.finish()
    objs = a.rec["objects"]
    a.rec["notes"] = ("Outside corner (mitred) for the K-style gutter: one arm runs along X (back on the -Y fascia "
                      "face), the other along Y (back on the +X fascia face), each 1.2 past the fascia corner; runs "
                      "butt onto the arm ends. Pivot z = wall top + 0.23. "
                      + rel(objs, {"fascia outer corner": Vector((0, 0, 0))})
                      + ". For the other three corners of a hip roof turn it 90/180/270 deg. Non-colliding.")


def downspout(lib, name, H):
    """Rectangular downspout on a wall (wall face = plane y = 0, outside = -Y). Outlet drops from the gutter bottom
    at height H (y = -yo), 45 deg offset back to the wall, straps, kick-out elbow onto a concrete splash block."""
    yo = OVH + FT + 0.31          # gutter centre from the outer wall face
    yw = 0.5                      # pipe centre from the siding face (clears the 0.3-proud trim bands)
    WX, WD = 0.42, 0.3
    with lib.asset(name, category="ShellRoof", collision="Box") as a:
        acc = Acc(a)
        zt = H - 0.35
        zo = zt - (yo - yw)
        path = [Vector(p) for p in ((0, -yo, H + 0.14), (0, -yo, zt), (0, -yw, zo), (0, -yw, 0.85),
                                    (0, -yw - 0.5, 0.38), (0, -yw - 1.05, 0.26))]

        def rect(P, dv):
            dv = dv.normalized()
            side = Vector((1, 0, 0))
            dep = dv.cross(side).normalized()
            return [tuple(P + side * sx * WX / 2 + dep * sy * WD / 2) for sx in (-1, 1) for sy in (-1, 1)]
        dirs = [(path[i + 1] - path[i]) for i in range(len(path) - 1)]
        for i, dv in enumerate(dirs):
            acc.hull(rect(path[i], dv) + rect(path[i + 1], dv), "gutter", "Pipe", bev=0.04, collide=False)
            if i > 0:                                  # elbow block at the bend
                acc.hull(rect(path[i], dirs[i - 1]) + rect(path[i], dv)
                         + [tuple(path[i] + dirs[i - 1].normalized() * 0.08 + Vector((sx * WX / 2 * 1.06, 0, 0)))
                            for sx in (-1, 1)], "gutter", "Pipe", bev=0.04, collide=False)
        # outlet flange in the gutter bottom
        acc.box((-0.28, -yo - 0.21, H - 0.04), (0.28, -yo + 0.21, H + 0.03), "gutter", "Pipe", bev=0.015,
                collide=False)
        # straps to the wall
        zs = [3.0]
        while zs[-1] + 7.5 < zo - 1.0:
            zs.append(zs[-1] + 7.5)
        zs.append(zo - 0.8)
        for z in zs:
            acc.box((-WX / 2 - 0.04, -yw - WD / 2 - 0.04, z - 0.08), (WX / 2 + 0.04, 0.03, z + 0.08), "gutter",
                    "Pipe", bev=0.02, collide=False)
            for sx in (-1, 1):
                acc.box((sx * (WX / 2 + 0.02) - 0.1, -0.06, z - 0.12), (sx * (WX / 2 + 0.02) + 0.1, 0.03, z + 0.12),
                        "gutter", "Pipe", bev=0.02, collide=False)
        # splash block: sloped channel
        y0, y1 = -yw - 0.55, -yw - 2.65
        acc.hull([(x, y, z) for x in (-0.55, 0.55) for y, z in ((y0, 0), (y0, 0.2), (y1, 0), (y1, 0.08))],
                 "concrete", "Splash", bev=0.03, collide=False)
        for sx in (-1, 1):
            acc.hull([(x, y, z) for x in (sx * 0.4, sx * 0.55) for y, z in ((y0, 0.05), (y0, 0.32), (y1, 0.05),
                                                                              (y1, 0.16))],
                     "concrete", "Splash", bev=0.03, collide=False)
        acc.hull([(x, y, z) for x in (-0.55, 0.55) for y, z in ((y0, 0.05), (y0, 0.34), (y0 - 0.18, 0.05),
                                                               (y0 - 0.18, 0.32))], "concrete", "Splash",
                 bev=0.03, collide=False)
        acc.finish()
    objs = a.rec["objects"]
    a.rec["notes"] = (
        f"Downspout for a gutter whose bottom is {H:g} above the ground (pivot z = ground): drop outlet into the "
        f"gutter, 45 deg offset back to the wall, straps every 7.5, kick-out elbow onto a concrete splash block. "
        f"The wall face is the back (+Y) plane; "
        + rel(objs, {"wall face at ground (pipe centre line)": Vector((0, 0, 0)),
                     "gutter outlet (gutter bottom)": Vector((0, -yo, H))})
        + f". Gutter centre {yo:.2f} out from the outer wall face. Non-colliding.")


# ------------------------------------------------------------------ trim runs, corner boards, foundation
def trim_run(lib, name, L, kind):
    """Trim boards on the siding face. Built with the wall line at y = 0 (outer siding face at -0.5): boards from
    y -0.40 (embedded in the siding) to -0.80 (0.3 proud)."""
    x0, x1 = -L / 2, L / 2
    spec = {
        "Frieze": (1.2, "frieze board under the soffit: top at the wall top (place pivot z = wall top - 1.2, "
                        "e.g. 28.8 on the main house)"),
        "BellyBand": (1.2, "belly band between storeys: place pivot z = storey line - 0.8 (old house 15.4, "
                           "storey line 16.2)"),
        "WaterTable": (0.9, "water table at the base of the ground-floor siding: place pivot z = wall base, sitting on the foundation strip "
                            "(1.0 on the main house); covers the walls kit base trim (0 .. 0.72)"),
        "GarageBand": (1.0, "garage band at the garage wall top / gable base: place pivot z = garage wall top - 0.3 "
                            "(old house 13.3)"),
    }[kind]
    Hh, how = spec
    with lib.asset(name, category="ShellTrim", collision="Box") as a:
        acc = Acc(a)
        if kind == "Frieze":
            acc.prism(board(-0.78, -0.40, 0.0, Hh - 0.14), x0, x1, "trim", role="Board", collide=False)
            acc.prism([(-0.40, Hh - 0.16), (-0.82, Hh - 0.16), (-0.86, Hh - 0.1), (-0.86, Hh), (-0.40, Hh)], x0, x1,
                      "trim", role="Board", collide=False)                 # bed moulding under the soffit
        elif kind == "BellyBand":
            acc.prism(board(-0.78, -0.40, 0.0, Hh - 0.12), x0, x1, "trim", role="Board", collide=False)
            acc.prism([(-0.40, Hh - 0.14), (-0.84, Hh - 0.14), (-0.86, Hh - 0.1), (-0.86, Hh - 0.07), (-0.40, Hh)],
                      x0, x1, "trim", role="Board", collide=False)        # drip cap
        elif kind == "WaterTable":
            acc.prism(board(-0.78, -0.40, 0.0, Hh - 0.15), x0, x1, "trim", role="Board", collide=False)
            acc.prism([(-0.40, Hh - 0.17), (-0.84, Hh - 0.17), (-0.86, Hh - 0.12), (-0.86, Hh - 0.08), (-0.40, Hh)],
                      x0, x1, "trim", role="Board", collide=False)
        else:
            acc.prism(board(-0.78, -0.40, 0.0, Hh - 0.1), x0, x1, "trim", role="Board", collide=False)
            acc.prism([(-0.40, Hh - 0.12), (-0.83, Hh - 0.12), (-0.85, Hh - 0.08), (-0.85, Hh - 0.04), (-0.40, Hh)],
                      x0, x1, "trim", role="Board", collide=False)
        acc.finish()
    objs = a.rec["objects"]
    a.rec["notes"] = (f"Trim run {L:g} long along X, {Hh:g} tall: {how}. Flat ends (runs butt end to end). "
                      + rel(objs, {"wall line": Vector((0, 0, 0))})
                      + " (the board is 0.3 proud of the siding face at wall line - 0.5). Non-colliding.")


def corner_boards(lib, name, Hh, label):
    with lib.asset(name, category="ShellTrim", collision="Box") as a:
        acc = Acc(a)
        # outside corner of the outer wall faces at (0, 0): -Y face along x <= 0, +X face along y >= 0
        acc.box((-1.05, -0.32, 0.0), (0.32, 0.06, Hh), "trim", "Board", bev=0.03, collide=False)
        acc.box((-0.06, -0.32, 0.0), (0.32, 1.05, Hh), "trim", "Board", bev=0.03, collide=False)
        acc.finish()
    objs = a.rec["objects"]
    a.rec["notes"] = (f"Exterior corner boards, {label} storey {Hh:g} tall: two 0.3-proud boards wrapping an outside "
                      f"corner (one on the -Y face, one on the +X face), pivot z = wall base. "
                      + rel(objs, {"outer wall faces corner (wall-line corner + (0.5, -0.5))": Vector((0, 0, 0))})
                      + ". Turn 90 deg per corner. Covers the kit_walls corner column boards. Non-colliding.")


def foundation(lib, name, L, brick):
    """Foundation strip under an exterior wall: ground z 0 to slab top 1.0. Wall line y = 0, exterior -Y."""
    x0, x1 = -L / 2, L / 2
    with lib.asset(name, category="ShellTrim", collision="Box") as a:
        acc = Acc(a)
        if not brick:
            acc.prism([(0.5, 0.0), (-0.75, 0.0), (-0.75, 0.9), (-0.66, 1.0), (0.5, 1.0)], x0, x1, "concrete",
                      role="Concrete")
            acc.prism([(-0.74, 0.12), (-0.78, 0.12), (-0.78, 0.2), (-0.74, 0.2)], x0, x1, "concrete_dk",
                      role="Reveal", collide=False)                       # ground-line reveal
        else:
            acc.prism([(0.5, 0.0), (-0.745, 0.0), (-0.745, 1.0), (0.5, 1.0)], x0, x1, "mortar", role="Mortar")
            BL, BH, J = 1.0, 1.0 / 3.0, 0.055
            bm = acc._bm("Brick", "brick", True, True)
            for j in range(3):
                z0, z1 = j * BH + J / 2, (j + 1) * BH - J / 2
                off = 0.5 * BL * (j % 2)
                xa = x0 - off
                while xa < x1 - 1e-6:
                    b0, b1 = max(xa + J / 2, x0), min(xa + BL - J / 2, x1)
                    if b1 - b0 > 0.1:
                        brick_box(bm, acc.xf, b0, b1, -0.78, -0.64, z0, z1, top_wash=(j == 2),
                                  cut=(b0 == x0, b1 == x1))
                    xa += BL
        acc.finish()
    objs = a.rec["objects"]
    kind = "brick-faced (3 courses of staggered bricks as geometry on a mortar core)" if brick else "plain concrete"
    a.rec["notes"] = (f"Foundation strip {L:g} long, {kind}, from the ground (pivot z = 0) to the slab top 1.0 "
                      f"(the wall pieces stand on it at z 1.0). "
                      + rel(objs, {"wall line": Vector((0, 0, 0))})
                      + "; the face is 0.28 proud of the siding so the water table sits on it. Flat ends"
                      + (", bricks stay in bond across 8/16 joints" if brick else "") + ". Box collision.")


def brick_box(bm, xf, x0, x1, y0, y1, z0, z1, ins=0.025, top_wash=False, cut=(False, False)):
    """Brick (raw faces, wound outward): box with the front (-Y) face inset (chamfered look); back face left off
    (it is inside the mortar).
    cut = flat (unchamfered) left / right ends where a brick is cut by the piece end."""
    ia, ib = (0.0 if cut[0] else ins), (0.0 if cut[1] else ins)
    back = [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
    front = [(x0 + ia, y0, z0 + ins), (x1 - ib, y0, z0 + ins), (x1 - ib, y0, z1 - ins - (0.03 if top_wash else 0)),
             (x0 + ia, y0, z1 - ins - (0.03 if top_wash else 0))]
    B = [bm.verts.new(xf @ Vector(p)) for p in back]
    F = [bm.verts.new(xf @ Vector(p)) for p in front]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((B[i], B[j], F[j], F[i]))
    bm.faces.new(F)


def chimney(lib, name="ChimneyA"):
    W, D = 3.0, 2.0          # core plan (x, y); brick skin BD outside it
    BD, BH, J = 0.16, 1.0 / 3.0, 0.055
    zb0, nC = 2.0, 17        # bricks from z 2.0 (below: plain block that sinks into the roof)
    zc = zb0 + nC * BH
    with lib.asset(name, category="ShellRoof", collision="Box") as a:
        acc = Acc(a)
        acc.box((-W / 2 - BD + 0.035, -D / 2 - BD + 0.035, 0.0), (W / 2 + BD - 0.035, D / 2 + BD - 0.035, zc + 0.1),
                "mortar", "Mortar", bev=0.0)
        acc.box((-W / 2 - BD, -D / 2 - BD, 0.0), (W / 2 + BD, D / 2 + BD, zb0 + 0.02), "brick", "Brick", bev=0.03)
        bm = acc._bm("Brick", "brick", True, True)

        def lay(span, nfull_half):
            """Split span into bricks: half=False -> n equal bricks ~1.0; True -> half, full..., half."""
            a0, a1 = span
            Lr = a1 - a0
            if not nfull_half:
                n = max(1, round(Lr / 1.05))
                return [(a0 + Lr * i / n, a0 + Lr * (i + 1) / n) for i in range(n)]
            n = max(1, round(Lr / 1.0))
            step = Lr / n
            cuts = [a0, a0 + step / 2] + [a0 + step / 2 + step * i for i in range(1, n)] + [a1]
            return list(zip(cuts, cuts[1:]))
        for j in range(nC):
            z0, z1 = zb0 + j * BH + J / 2, zb0 + (j + 1) * BH - J / 2
            even = j % 2 == 0
            # long faces (+-Y) wrap the corners on even courses, short faces (+-X) on odd courses
            xs = (-W / 2 - BD, W / 2 + BD) if even else (-W / 2, W / 2)
            ys = (-D / 2, D / 2) if even else (-D / 2 - BD, D / 2 + BD)
            for b0, b1 in lay(xs, not even):
                for sy in (-1, 1):
                    rot = Matrix.Identity(4) if sy < 0 else Matrix.Rotation(math.pi, 4, "Z")
                    u0, u1 = (b0, b1) if sy < 0 else (-b1, -b0)
                    brick_box(bm, acc.xf @ rot, u0, u1, -D / 2 - BD, -D / 2 + 0.01, z0, z1)
            for b0, b1 in lay(ys, even):
                for sx in (-1, 1):
                    rot = Matrix.Rotation(math.radians(90 if sx > 0 else -90), 4, "Z")
                    # local -Y face turned to +X (u -> y) or -X (u -> -y)
                    u0, u1 = (b0, b1) if sx > 0 else (-b1, -b0)
                    brick_box(bm, acc.xf @ rot, u0, u1, -W / 2 - BD, -W / 2 + 0.01, z0, z1)
        # corbel course, crown, flue
        acc.box((-W / 2 - BD - 0.12, -D / 2 - BD - 0.12, zc), (W / 2 + BD + 0.12, D / 2 + BD + 0.12, zc + 0.3),
                "brick", "Brick", bev=0.03)
        cw, cd = W / 2 + BD + 0.3, D / 2 + BD + 0.3
        acc.hull([(x, y, z) for x in (-cw, cw) for y in (-cd, cd) for z in (zc + 0.3, zc + 0.5)]
                 + [(x, y, zc + 0.68) for x in (-0.7, 0.7) for y in (-0.55, 0.55)], "stone_grey", "Crown", bev=0.03)
        for fx in (-0.55, 0.55):
            acc.box((fx - 0.42, -0.42, zc + 0.4), (fx + 0.42, 0.42, zc + 1.25), "ceramic_terra", "Flue", bev=0.04)
            acc.box((fx - 0.3, -0.3, zc + 0.9), (fx + 0.3, 0.3, zc + 1.27), "black", "FlueHole", bev=0.0,
                    collide=False)
        acc.finish()
    objs = a.rec["objects"]
    lo, hi = bbox(objs)
    a.rec["notes"] = (f"Brick chimney stack {W + 2 * BD:.2f} x {D + 2 * BD:.2f}, {hi.z - lo.z:.2f} tall: staggered "
                      f"brick courses as geometry on a mortar core from z {zb0:g}, corbel course, sloped concrete-look "
                      f"crown, two clay flues. The bottom {zb0:g} is a plain brick block meant to sink into the roof: "
                      f"place it so the roof surface crosses the stack between z 0.5 and {zb0:g} (e.g. on the +X hip "
                      f"or the garage gable side of the main roof). Box collision.")


# ------------------------------------------------------------------ build
if __name__ == "__main__":
    lib = Library("kit_roof")
    main_r = Roof(56, 5 / 12)
    gar_r = Roof(34, 6 / 12)
    # main house hip roof: hip corners + gable middle sections (24 = 16 + 8)
    roof_section(lib, "RoofGableS56P5L8", main_r, 8)
    roof_section(lib, "RoofGableS56P5L16", main_r, 16)
    hip_corner(lib, "RoofHipCornerS56P5R", main_r, -1)
    hip_corner(lib, "RoofHipCornerS56P5L", main_r, 1)
    # garage gable roof (40 = 16 + 16 + 8), its +X side dies into the house wall
    roof_section(lib, "RoofGableS34P6L8", gar_r, 8)
    roof_section(lib, "RoofGableS34P6L16", gar_r, 16)
    roof_section(lib, "RoofGableS34P6L8Abut", gar_r, 8, cut=1)
    roof_section(lib, "RoofGableS34P6L16Abut", gar_r, 16, cut=1)
    gable_end(lib, "RoofGableEndS34P6", gar_r)
    gable_end(lib, "RoofGableEndS34P6AbutR", gar_r, cut=-1)
    gable_end(lib, "RoofGableEndS34P6AbutL", gar_r, cut=1)
    cap_asset(lib, "RidgeCapP5L8", main_r)
    cap_asset(lib, "RidgeCapP6L8", gar_r)
    cap_asset(lib, "HipCapP5L8", main_r, hip=True)
    chimney(lib)
    gutter_run(lib, "GutterL8", 8)
    gutter_run(lib, "GutterL16", 16)
    gutter_endcap(lib)
    gutter_corner(lib)
    downspout(lib, "DownspoutH30", 30.23)
    downspout(lib, "DownspoutH14", 13.83)
    for kind in ("Frieze", "BellyBand", "WaterTable", "GarageBand"):
        for L in (8, 16):
            trim_run(lib, f"Trim{kind}L{L}", L, kind)
    corner_boards(lib, "TrimCornerG", 15.2, "ground")
    corner_boards(lib, "TrimCornerU", 13.8, "upper")
    corner_boards(lib, "TrimCornerGar", 13.0, "garage")
    for L in (8, 16):
        foundation(lib, f"FoundationL{L}", L, False)
        foundation(lib, f"FoundationBrickL{L}", L, True)
    lib.finish()
