"""Town neighbour houses: four closed exterior shells (+ a far LOD of each) for the streets round the Suburban House.

Brief
- What / where: view-only neighbour houses (never entered, no interiors), seen over the backyard fence and from the
  street at 20-60 studs, and in haze up to ~1500 studs. Hundreds of copies via mesh instancing, recoloured per instance
  in Studio (siding, shutters, door, roof), so every colour role is its own MeshPart and tris matter.
- Scale (matches reference/suburban-house + kit/KIT_SPEC.md): 1 stud = 1 unit, 1 ft = 1.5 studs, player ~5.
  Foundation 0-1.0 (floor 1.0), ground storey to 16.2, two-storey eave (wall top) 30, one-storey eave 14-16.
  Double-hung windows 4.5 x 7-7.5, sill 3 above the floor; doors ~4.4 x 9-9.4; garage doors 18 x 10-10.5.
  Pivot = bottom centre of the whole house (installer: bbox bottom centre), front = -Y.
- Art direction: "clean realistic", same as the kit house: lap siding as real board courses with a butt edge, white
  corner boards / water table / frieze / casings / fascia / rakes, dark shingle roofs as course geometry, double-hung
  windows with sash rings and grids, louvred shutters, gutters and downspouts. No textures, one mesh per colour role.
- Silhouettes (one sentence each):
  TownColonialA  - tall symmetrical side-gable box with a lower side-gable garage wing on the right, a pedimented
                   portico on two columns in the middle and a brick chimney on the left gable.
  TownRanchA     - long low hip roof, picture window, recessed porch with one post, double garage at the right end.
  TownCraftsmanA - steep front gable over a full-width low-gable porch on brick piers with tapered columns, open eaves
                   with rafter tails and knee braces, low garage wing set back on the left.
  TownSnoutA     - two-storey hip box with a hip-roofed two-car garage thrust 20 studs forward, a shed-roof entry
                   porch tucked into the corner, stone wainscot.
- Parts and joints: Siding = closed core walls (convex hulls, so no see-through gap anywhere) + lap courses whose
  back edge is embedded 0.012 in the core; trims sit on/into the siding plane (embedded 0.05 in the core); roof deck
  slabs (white underside = rake soffit) carry the shingle courses (embedded 0.015); boxed eaves = fascia + soffit +
  eave-return panel, closed against the walls; gutters hang off the fascia, downspouts are strapped into the siding.
  Openings are not holes: glass / doors are thin slabs embedded in the core with casings lapping the siding cut.
- Roles (MeshParts): Siding, Trim, Roof, Glass, Door, GarageDoor, Foundation, Brick (chimney, piers, stone wainscot),
  Shutter. Gutters/downspouts are white aluminium and live in Trim.
- Budget: full <= 20,000 tris (aim 10-16k); Low <= 1,000 (cores, roof slabs, flat window/door panels, same outline).
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "town_siding_gb": ("A7B4BE", 0.6, 0.0, "SmoothPlastic", 0),      # colonial: grey-blue
    "town_siding_tan": ("CDBC9C", 0.6, 0.0, "SmoothPlastic", 0),     # ranch: tan
    "town_siding_sage": ("97A486", 0.6, 0.0, "SmoothPlastic", 0),    # craftsman: sage
    "town_siding_greige": ("C9C2B4", 0.6, 0.0, "SmoothPlastic", 0),  # snout: greige
    "town_trim_cream": ("EEE8D6", 0.5, 0.0, "SmoothPlastic", 0),     # craftsman trim
    "town_glass": ("36434E", 0.3, 0.0, "SmoothPlastic", 0),          # opaque dark blue-grey, not reflective
    "town_found": ("A9A59D", 0.85, 0.0, "SmoothPlastic", 0),         # concrete foundation / stoops
    "town_door_red": ("7B2B27", 0.45, 0.0, "SmoothPlastic", 0),
    "town_door_oak": ("7A5434", 0.5, 0.0, "SmoothPlastic", 0),
    "town_door_blk": ("2B2D30", 0.45, 0.0, "SmoothPlastic", 0),
    "town_shutter_grn": ("2E3D33", 0.5, 0.0, "SmoothPlastic", 0),
    "town_roof_wd": ("5F5B57", 0.85, 0.0, "SmoothPlastic", 0),       # weathered-wood grey shingles
    "town_roof_br": ("5A4A3E", 0.85, 0.0, "SmoothPlastic", 0),       # brown shingles
    "town_stone": ("8E8679", 0.85, 0.0, "SmoothPlastic", 0),         # cultured-stone wainscot
})

Z = Vector((0.0, 0.0, 1.0))
CAT = "TownHouses"


def newell(pts):
    n = Vector((0.0, 0.0, 0.0))
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


def subtract(a, b, holes):
    """[a, b] minus the (h0, h1) intervals."""
    segs = []
    cur = a
    for h0, h1 in sorted(holes):
        if h1 <= cur or h0 >= b:
            continue
        if h0 > cur:
            segs.append((cur, h0))
        cur = max(cur, h1)
    if b > cur:
        segs.append((cur, b))
    return [s for s in segs if s[1] - s[0] > 0.05]


# ------------------------------------------------------------------ geometry accumulator
class Acc:
    """One bmesh per colour role; every piece is built with outward normals (hulls: recalculated on the closed
    piece; open strips: wound to an expected direction). Each role becomes one kept MeshPart <Asset>_<Role>."""

    def __init__(self, a, sw, lod):
        self.a, self.sw, self.lod = a, sw, lod
        self.bms = {}

    def _bm(self, role):
        if role not in self.bms:
            self.bms[role] = bmesh.new()
        return self.bms[role]

    def poly(self, bm, vs, expect):
        out = []
        for v in vs:
            if not out or (v.co - out[-1].co).length > 1e-5:
                out.append(v)
        if len(out) > 2 and (out[0].co - out[-1].co).length < 1e-5:
            out.pop()
        if len(out) < 3 or len(set(out)) < len(out):
            return
        n = newell([v.co for v in out])
        if n.length < 1e-7:
            return
        if n.dot(expect) < 0:
            out.reverse()
        try:
            bm.faces.new(out)
        except ValueError:
            pass

    def grid(self, role, rows, expect):
        """rows: lists of points (same length); faces between consecutive rows / columns.
        expect(j, i) -> outward vector for the face between rows j, j+1 and columns i, i+1."""
        bm = self._bm(role)
        V = [[bm.verts.new(p) for p in row] for row in rows]
        for j in range(len(V) - 1):
            for i in range(len(V[j]) - 1):
                self.poly(bm, [V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]], expect(j, i))
        return V

    def hull(self, role, pts, bev=0.0):
        tmp = bmesh.new()
        vs = [tmp.verts.new(p) for p in pts]
        try:
            res = bmesh.ops.convex_hull(tmp, input=vs, use_existing_faces=False)
        except Exception:
            tmp.free()
            return
        junk = list({v for v in res["geom_interior"] + res["geom_unused"] if isinstance(v, bmesh.types.BMVert)})
        if junk:
            bmesh.ops.delete(tmp, geom=junk, context="VERTS")
        if not tmp.faces:
            tmp.free()
            return
        bmesh.ops.dissolve_limit(tmp, angle_limit=0.002, verts=tmp.verts[:], edges=tmp.edges[:])
        if bev > 0 and not self.lod:
            tmp.normal_update()
            sharp = [e for e in tmp.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
            if sharp:
                short = min(e.calc_length() for e in sharp)
                bmesh.ops.bevel(tmp, geom=sharp, offset=min(bev, short * 0.3), offset_type="OFFSET", segments=1,
                                profile=0.5, affect="EDGES", clamp_overlap=True)
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
        bm = self._bm(role)
        m = {v: bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            try:
                bm.faces.new([m[v] for v in f.verts])
            except ValueError:
                pass
        tmp.free()

    def box(self, role, lo, hi, bev=0.0):
        self.hull(role, [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], bev)

    def fbox(self, role, f, u0, u1, n0, n1, z0, z1, bev=0.0):
        self.hull(role, [f.p(u, n, z) for u in (u0, u1) for n in (n0, n1) for z in (z0, z1)], bev)

    def fprof(self, role, f, u0, u1, prof, bev=0.0):
        """Extrude an (n, z) profile along the face from u0 to u1 (convex hull)."""
        self.hull(role, [f.p(u, n, z) for u in (u0, u1) for n, z in prof], bev)

    def frust(self, role, f, u0, u1, z0, z1, n0, n1, ins):
        """Raised panel: back rectangle at n0, front rectangle inset by ins at n1."""
        self.hull(role, [f.p(u, n0, z) for u in (u0, u1) for z in (z0, z1)] +
                  [f.p(u, n1, z) for u in (u0 + ins, u1 - ins) for z in (z0 + ins, z1 - ins)])

    def panel(self, role, f, u0, u1, n0, n1, z0, z1, faces="flrbt"):
        """LOD panel: box without its back face (buried in the wall), 10 tris; faces="flr" keeps only the front
        and the two ends (6 tris, for small proud panels seen from afar)."""
        bm = self._bm(role)
        V = {(i, j, k): bm.verts.new(f.p((u0, u1)[i], (n0, n1)[j], (z0, z1)[k]))
             for i in (0, 1) for j in (0, 1) for k in (0, 1)}
        if "f" in faces:
            self.poly(bm, [V[0, 1, 0], V[1, 1, 0], V[1, 1, 1], V[0, 1, 1]], f.N)
        if "l" in faces:
            self.poly(bm, [V[0, 0, 0], V[0, 1, 0], V[0, 1, 1], V[0, 0, 1]], -f.d)
        if "r" in faces:
            self.poly(bm, [V[1, 0, 0], V[1, 1, 0], V[1, 1, 1], V[1, 0, 1]], f.d)
        if "b" in faces:
            self.poly(bm, [V[0, 0, 0], V[1, 0, 0], V[1, 1, 0], V[0, 1, 0]], -Z)
        if "t" in faces:
            self.poly(bm, [V[0, 0, 1], V[1, 0, 1], V[1, 1, 1], V[0, 1, 1]], Z)

    def quad(self, role, f, u0, u1, n, z0, z1):
        """Flat front-facing quad (2 tris) at depth n; LOD trim behind a proud panel that pierces it."""
        bm = self._bm(role)
        vs = [bm.verts.new(f.p(u, n, z)) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))]
        self.poly(bm, vs, f.N)

    def sweep(self, role, f, path, closed, prof, caps=True):
        """Sweep an (r, n) profile along a (u, z) path in the face plane. r is the offset outward from the path
        (path runs clockwise round an opening, so outward = left of travel), n = depth off the wall. The profile
        runs back-inner -> front -> back-outer (its back side stays open, buried in the wall)."""
        P = [Vector(p) for p in path]
        nseg = len(P) if closed else len(P) - 1
        segN = []
        for i in range(nseg):
            d = (P[(i + 1) % len(P)] - P[i]).normalized()
            segN.append(Vector((-d.y, d.x)))
        M = []
        for i in range(len(P)):
            if closed:
                n0, n1 = segN[i - 1], segN[i % nseg]
            else:
                n0 = segN[i - 1] if i > 0 else segN[0]
                n1 = segN[i] if i < nseg else segN[-1]
            m = n0 + n1
            m = m / max(m.dot(n0), 1e-3)
            M.append(m)
        bm = self._bm(role)
        V = [[bm.verts.new(f.p(P[i].x + M[i].x * r, n, P[i].y + M[i].y * r)) for r, n in prof]
             for i in range(len(P))]
        for i in range(nseg):
            i1 = (i + 1) % len(P)
            Rw = f.vec(segN[i].x, segN[i].y)
            for j in range(len(prof) - 1):
                dr = prof[j + 1][0] - prof[j][0]
                dn = prof[j + 1][1] - prof[j][1]
                self.poly(bm, [V[i][j], V[i1][j], V[i1][j + 1], V[i][j + 1]], Rw * (-dn) + f.N * dr)
        if not closed and caps:
            t0 = (P[1] - P[0]).normalized()
            t1 = (P[-1] - P[-2]).normalized()
            self.poly(bm, V[0], -f.vec(t0.x, t0.y))
            self.poly(bm, V[-1], f.vec(t1.x, t1.y))

    def lathe(self, role, cx, cy, prof, seg=12):
        """(r, z) profile revolved round a vertical axis at (cx, cy)."""
        bm = self._bm(role)
        angs = [math.tau * (i + 0.5) / seg for i in range(seg)]
        rings = [[bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z)) for a in angs] for r, z in prof]
        for j in range(len(prof) - 1):
            dr = prof[j + 1][0] - prof[j][0]
            dz = prof[j + 1][1] - prof[j][1]
            for i in range(seg):
                am = math.tau * (i + 1) / seg
                rad = Vector((math.cos(am), math.sin(am), 0))
                self.poly(bm, [rings[j][i], rings[j][(i + 1) % seg], rings[j + 1][(i + 1) % seg], rings[j + 1][i]],
                          rad * dz + Z * (-dr))
        if prof[0][0] > 0:
            self.poly(bm, rings[0], -Z)
        if prof[-1][0] > 0:
            self.poly(bm, rings[-1], Z)

    def finish(self):
        for role, bm in self.bms.items():
            loose = [v for v in bm.verts if not v.link_faces]
            if loose:
                bmesh.ops.delete(bm, geom=loose, context="VERTS")
            if not bm.faces:
                bm.free()
                continue
            bm.normal_update()
            self.a._finish(role, bm, self.sw[role], keep=True, recalc=False)


# ------------------------------------------------------------------ frames, wall faces
class Frame:
    """Block-local -> world. rot 0: identity; rot 90: local +x -> world +y (ridge along world Y,
    local -x end = world front)."""

    def __init__(self, cx, cy, rot=0):
        self.c = Vector((cx, cy, 0.0))
        self.rot = rot

    def vv(self, v):
        v = Vector(v)
        return v.copy() if self.rot == 0 else Vector((-v.y, v.x, v.z))

    def w(self, x, y, z):
        return self.c + self.vv((x, y, z))


DOORS = ("door", "gdoor", "slider")


class Face:
    """An exterior wall plane. u along the wall (d), n out of the wall (N), z up. tops: lines (a, b) with
    wall top z = min(a + b*u). ends: corner type at u0 / u1: 'out' (outside corner board), 'in' (inside corner
    stick) or 'none' (continues flush into the next face)."""

    def __init__(self, o, d, u0, u1, tops, fh=1.0, zs=1.62, ends=("out", "out"), wt=True, cb_z0=None,
                 wains=None, found=True):
        self.o = Vector((o[0], o[1], 0.0))
        self.d = Vector((d[0], d[1], 0.0)).normalized()
        self.N = Vector((self.d.y, -self.d.x, 0.0))
        self.u0, self.u1, self.tops = u0, u1, tops
        self.fh, self.zs, self.ends, self.wt, self.found = fh, zs, ends, wt, found
        self.cb_z0 = fh if cb_z0 is None else cb_z0
        self.wains = wains
        if wains:
            self.zs = wains + 0.18
        self.ops, self.holes = [], []

    def p(self, u, n, z):
        return self.o + self.d * u + self.N * n + Vector((0, 0, z))

    def vec(self, du, dz):
        return self.d * du + Z * dz

    def u_at(self, c):
        return (c - self.o.x) * self.d.x if abs(self.d.x) > 0.5 else (c - self.o.y) * self.d.y

    def top(self, u):
        return min(a + b * u for a, b in self.tops)

    def lim(self):
        ea = 0.0 if self.ends[0] == "none" else 0.02
        eb = 0.0 if self.ends[1] == "none" else 0.02
        return self.u0 + ea, self.u1 - eb

    def rng(self, z):
        lo, hi = self.lim()
        for a, b in self.tops:
            if b > 1e-9:
                lo = max(lo, (z - a) / b)
            elif b < -1e-9:
                hi = min(hi, (z - a) / b)
            elif z > a + 1e-9:
                return None
        return (lo, hi) if hi >= lo else None

    def peak(self):
        lo, hi = self.lim()
        cand = [lo, hi]
        for i, (a1, b1) in enumerate(self.tops):
            for a2, b2 in self.tops[i + 1:]:
                if abs(b1 - b2) > 1e-9:
                    u = (a2 - a1) / (b1 - b2)
                    if lo < u < hi:
                        cand.append(u)
        best = max(cand, key=self.top)
        return self.top(best), best

    # ---- openings (registered before dressing so the siding is cut round them)
    def _add(self, op, ext, cz0, cz1):
        """Siding hole = the outer extent of the opening's trim (u inset 0.12 under the casing). Courses only
        partly inside it in height are clipped 0.1 inside the trim edge instead of being cut away whole."""
        self.ops.append(op)
        self.holes.append((op["uc"] - op["w"] / 2 - ext, op["uc"] + op["w"] / 2 + ext, cz0, cz1, 0.1))

    def win(self, c, z0, w, h, units=None, shutters=0.0):
        uc = self.u_at(c)
        units = units or [(w, "dh", (1, 1), (1, 1))]
        self._add(dict(kind="win", uc=uc, z0=z0, w=w, h=h, units=units, shw=shutters), 0.45 - 0.12, z0 - 0.6,
                  z0 + h + 0.45 + 0.24)

    def door(self, c, z0, w, h, style="panel6", transom=0.0):
        zt = z0 + h + (transom + 0.18 if transom else 0.0)
        self._add(dict(kind="door", uc=self.u_at(c), z0=z0, w=w, h=h, style=style, transom=transom), 0.5 - 0.12,
                  -1, zt + 0.5 + 0.24)

    def gdoor(self, c, z0, w, h, cols=8, glass_top=False):
        self._add(dict(kind="gdoor", uc=self.u_at(c), z0=z0, w=w, h=h, cols=cols, glass_top=glass_top),
                  0.55 - 0.12, -1, z0 + h + 0.55 + 0.24)

    def slider(self, c, z0, w, h):
        self._add(dict(kind="slider", uc=self.u_at(c), z0=z0, w=w, h=h), 0.45 - 0.12, -1, z0 + h + 0.45 + 0.24)

    def vent(self, c, z0, w, h):
        self._add(dict(kind="vent", uc=self.u_at(c), z0=z0, w=w, h=h), 0.4 - 0.12, z0 - 0.4, z0 + h + 0.4)

    def hide(self, c0, c1, z0, z1):
        a, b = sorted((self.u_at(c0), self.u_at(c1)))
        self.holes.append((a, b, z0, z1, 0.0))


def ext_of(f, i):
    return 0.22 if f.ends[i] == "out" else 0.0


# ------------------------------------------------------------------ wall dressing
def dress(acc, f, lod):
    """Foundation strip, water table, lap siding, corner boards, frieze."""
    if f.found and f.fh:
        holes = [(op["uc"] - op["w"] / 2, op["uc"] + op["w"] / 2) for op in f.ops
                 if op["kind"] in DOORS and op["z0"] < f.fh - 0.01]
        e0 = 0.08 if f.ends[0] == "out" else 0.0
        e1 = 0.08 if f.ends[1] == "out" else 0.0
        for a, b in subtract(f.u0 - e0, f.u1 + e1, holes):
            if lod:
                acc.panel("Foundation", f, a, b, -0.3, 0.07, 0.0, f.fh)
            else:
                acc.fbox("Foundation", f, a, b, -0.3, 0.07, 0.0, f.fh, bev=0.04)
    if lod:
        if f.wains:     # stone wainscot as one flat band so the LOD keeps the colour block
            holes = [(h[0], h[1]) for h in f.holes if h[2] < f.wains]
            for a, b in subtract(f.u0, f.u1, holes):
                acc.panel("Brick", f, a, b, -0.05, 0.2, (f.fh or 1.0) - 0.05, f.wains)
        return
    lo, hi = f.u0 - ext_of(f, 0), f.u1 + ext_of(f, 1)
    door_holes = [(op["uc"] - op["w"] / 2 - 0.4, op["uc"] + op["w"] / 2 + 0.4) for op in f.ops
                  if op["kind"] in DOORS and op["z0"] < 1.7]
    if f.wains:
        wainscot(acc, f, lo, hi, door_holes)
    elif f.wt:
        zb = (f.fh or 1.0) - 0.05
        for a, b in subtract(lo, hi, door_holes):
            acc.fprof("Trim", f, a, b, [(-0.05, zb), (0.22, zb), (0.22, 1.48), (0.0, 1.7)], bev=0.03)
    siding(acc, f)
    # corner boards
    for i, u in ((0, f.u0), (1, f.u1)):
        kind = f.ends[i]
        if kind == "none":
            continue
        zt = f.top(u) + 0.06
        z0 = f.cb_z0
        if kind == "out":
            a, b = (u - 0.22, u + 0.6) if i == 0 else (u - 0.6, u + 0.22)
            acc.fbox("Trim", f, a, b, -0.05, 0.22, z0, zt, bev=0.04)
        else:
            a, b = (u, u + 0.45) if i == 0 else (u - 0.45, u)
            acc.fbox("Trim", f, a, b, -0.05, 0.38, z0, zt, bev=0.03)
    frieze(acc, f, lo, hi)


def frieze(acc, f, lo, hi):
    """Frieze board under the soffit / along the rake: covers the top ends of the siding courses."""
    cand = {lo, hi}
    for i, (a1, b1) in enumerate(f.tops):
        for a2, b2 in f.tops[i + 1:]:
            if abs(b1 - b2) > 1e-9:
                u = (a2 - a1) / (b1 - b2)
                if lo < u < hi:
                    cand.add(u)
    us = sorted(cand)
    for ua, ub in zip(us, us[1:]):
        um = (ua + ub) / 2
        a, b = min(f.tops, key=lambda t: t[0] + t[1] * um)
        pts = []
        for u in (ua, ub):
            zt = a + b * u
            for n in (-0.05, 0.2):
                pts += [f.p(u, n, zt - 0.7), f.p(u, n, zt + 0.07)]
        acc.hull("Trim", pts, bev=0.03)


def clip_prof(prof, zlo, zhi):
    """Clip an (n, z) polyline (z non-decreasing) to zlo <= z <= zhi."""
    out = []
    for (n0, z0), (n1, z1) in zip(prof, prof[1:]):
        for (n, z) in ((n0, z0),):
            if zlo - 1e-9 <= z <= zhi + 1e-9 and (not out or out[-1] != (n, z)):
                out.append((n, z))
        for zc in (zlo, zhi):
            if (z0 - zc) * (z1 - zc) < 0:
                t = (zc - z0) / (z1 - z0)
                out.append((n0 + t * (n1 - n0), zc))
    n, z = prof[-1]
    if zlo - 1e-9 <= z <= zhi + 1e-9:
        out.append((n, z))
    out.sort(key=lambda p: p[1])
    return out if len(out) > 1 else []


def siding(acc, f, E=0.8, TB=0.15):
    """Lap siding: one welded strip per course per clear span; profile (n, z): underside, butt, sloped face.
    Across a hole the course is cut, or (if it only partly overlaps the hole in height) clipped to tuck under
    the trim that bounds the hole."""
    zpk, upk = f.peak()
    z = f.zs
    while z < zpk - 0.1:
        za, zb = z, z + E
        prof = [(-0.012, za), (TB, za), (TB, za + 0.07), (0.02, zb + 0.012)]
        hs = [h for h in f.holes if h[2] < zb and h[3] > za]
        brk = sorted({h[0] for h in hs} | {h[1] for h in hs})
        spans = list(zip([None] + brk, brk + [None]))
        for ua, ub in spans:
            if ua is not None and ub is not None:
                um = (ua + ub) / 2
                cov = [h for h in hs if h[0] < um < h[1]]
            else:
                cov = []        # the open-ended spans at both ends are never inside a hole
            if cov:
                hz0 = min(h[2] for h in cov)
                hz1 = max(h[3] for h in cov)
                tk = max(h[4] for h in cov)
                pieces = [clip_prof(prof, -1e9, hz0 + tk), clip_prof(prof, hz1 - tk, 1e9)]
            else:
                pieces = [prof]
            for pc in pieces:
                if len(pc) < 2:
                    continue
                rows = []
                for n, zz in pc:
                    zz = min(zz, zpk)
                    r = f.rng(zz) or (upk, upk)
                    a = r[0] if ua is None else max(ua, r[0])
                    b = r[1] if ub is None else min(ub, r[1])
                    if b < a:
                        b = a
                    rows.append((n, zz, a, b))
                if all(b - a < 1e-3 for _n, _z, a, b in rows):
                    continue
                grid_rows = [[f.p(a, n, zz), f.p(b, n, zz)] for n, zz, a, b in rows]
                exps = [f.N * (pc[j + 1][1] - pc[j][1]) + Z * (-(pc[j + 1][0] - pc[j][0])) for j in range(len(pc) - 1)]
                acc.grid("Siding", grid_rows, lambda j, i, e=exps: e[j])
        z += E


def wainscot(acc, f, lo, hi, door_holes):
    """Cultured-stone wainscot (Brick role): mortar bed + staggered stones of varied length, stone cap."""
    zt = f.wains
    z0 = (f.fh or 1.0) - 0.05
    win_holes = [(h[0], h[1]) for h in f.holes if h[2] < zt]
    holes = door_holes + win_holes
    lengths = (3.1, 4.4, 2.6, 3.8, 5.0, 2.9, 4.1)
    for a, b in subtract(lo, hi, holes):
        acc.fbox("Foundation", f, a, b, -0.05, 0.13, z0, zt)
        nc = max(1, round((zt - z0) / 0.62))
        ch = (zt - z0) / nc
        for i in range(nc):
            u = a + (0.0 if i % 2 == 0 else -1.6)
            k = i * 3
            while u < b:
                L = lengths[k % len(lengths)]
                ua, ub = max(u, a), min(u + L, b)
                if ub - ua > 0.3:
                    acc.fbox("Brick", f, ua + 0.04, ub - 0.04, -0.05, 0.2 + 0.02 * (k % 3),
                             z0 + i * ch + 0.04, z0 + (i + 1) * ch - 0.04)
                u += L
                k += 1
        acc.fprof("Foundation", f, a - 0.05, b + 0.05,
                  [(-0.05, zt - 0.05), (0.34, zt - 0.05), (0.34, zt + 0.07), (0.0, zt + 0.24)], bev=0.03)


# ------------------------------------------------------------------ openings
def casing_prof(cw, nf=0.25, c=0.05):
    return [(0.0, -0.05), (0.0, nf - c), (c, nf), (cw - c, nf), (cw, nf - c), (cw, -0.05)]


def sash(acc, f, pa, pb, za, zb, nf, grid, sr=0.2, verticals=True):
    ia, ib, iz0, iz1 = pa + sr, pb - sr, za + sr, zb - sr
    acc.sweep("Trim", f, [(ia, iz0), (ia, iz1), (ib, iz1), (ib, iz0)], True,
              [(0.0, -0.05), (0.0, nf), (sr, nf), (sr, -0.05)])
    gc, gr = grid
    for i in range(1, gc if verticals else 1):
        u = ia + (ib - ia) * i / gc
        acc.fbox("Trim", f, u - 0.045, u + 0.045, -0.05, nf - 0.03, iz0 - 0.02, iz1 + 0.02)
    for i in range(1, gr):
        z = iz0 + (iz1 - iz0) * i / gr
        acc.fbox("Trim", f, ia - 0.02, ib + 0.02, -0.05, nf - 0.03, z - 0.045, z + 0.045)


def shutter(acc, f, a, b, z0, z1, lod):
    if lod:
        acc.panel("Shutter", f, a, b, -0.05, 0.3, z0, z1, faces="flr")
        return
    o = 0.13                      # mounted on the siding face (back plane cuts the course butts)
    acc.fbox("Shutter", f, a, b, -0.05 + o, 0.1 + o, z0, z1)
    st = 0.26
    acc.fbox("Shutter", f, a, a + st, 0.05 + o, 0.24 + o, z0, z1)
    acc.fbox("Shutter", f, b - st, b, 0.05 + o, 0.24 + o, z0, z1)
    zm = z0 + (z1 - z0) * 0.52
    for r0, r1 in ((z0, z0 + 0.32), (zm - 0.15, zm + 0.15), (z1 - 0.32, z1)):
        acc.fbox("Shutter", f, a + st - 0.02, b - st + 0.02, 0.05 + o, 0.22 + o, r0, r1)
    for p0, p1 in ((z0 + 0.32, zm - 0.15), (zm + 0.15, z1 - 0.32)):
        n = max(1, round((p1 - p0) / 0.4))
        E = (p1 - p0) / n
        for i in range(n):
            za = p0 + i * E
            prof = [(0.06 + o, za), (0.19 + o, za), (0.07 + o, za + E + 0.004)]
            rows = [[f.p(a + st - 0.01, nn, zz), f.p(b - st + 0.01, nn, zz)] for nn, zz in prof]
            exps = [f.N * (prof[j + 1][1] - prof[j][1]) + Z * (-(prof[j + 1][0] - prof[j][0])) for j in range(2)]
            acc.grid("Shutter", rows, lambda j, i_, e=exps: e[j])


def head_cap(acc, f, ua, ub, zt, cw, deep=0.34):
    acc.fprof("Trim", f, ua - cw - 0.1, ub + cw + 0.1,
              [(-0.05, zt + cw - 0.02), (deep, zt + cw - 0.02), (deep, zt + cw + 0.1), (-0.05, zt + cw + 0.24)])


def build_win(acc, f, op, lod):
    uc, z0, w, h = op["uc"], op["z0"], op["w"], op["h"]
    z1, ua, ub = z0 + h, uc - w / 2, uc + w / 2
    cw, shw = 0.45, op["shw"]
    if lod:
        acc.panel("Glass", f, ua, ub, -0.05, 0.12, z0, z1, faces="flr")
        if shw:
            shutter(acc, f, ua - cw - shw, ua - cw + 0.05, z0, z1, True)
            shutter(acc, f, ub + cw - 0.05, ub + cw + shw, z0, z1, True)
        else:
            acc.quad("Trim", f, ua - cw, ub + cw, 0.07, z0 - 0.3, z1 + cw)
        return
    acc.fbox("Glass", f, ua, ub, -0.05, 0.03, z0, z1)
    acc.sweep("Trim", f, [(ua, z0 - 0.1), (ua, z1), (ub, z1), (ub, z0 - 0.1)], False, casing_prof(cw))
    head_cap(acc, f, ua, ub, z1, cw)
    acc.fprof("Trim", f, ua - cw - 0.14, ub + cw + 0.14,
              [(-0.05, z0 - 0.22), (0.33, z0 - 0.22), (0.4, z0 - 0.15), (0.4, z0 - 0.08), (-0.05, z0 + 0.06)])
    acc.fbox("Trim", f, ua - cw + 0.1, ub + cw - 0.1, -0.05, 0.17, z0 - 0.6, z0 - 0.2)
    p = ua
    units = op["units"]
    for i, (uw, typ, gu, gl) in enumerate(units):
        pa, pb = p, p + uw
        if typ == "dh":
            zm = z0 + h / 2
            sash(acc, f, pa, pb, z0, zm + 0.06, 0.13, gl, verticals=gl[0] != gu[0])
            sash(acc, f, pa, pb, zm - 0.06, z1, 0.09, gu, verticals=gl[0] != gu[0])
            if gl[0] == gu[0]:     # same columns top and bottom: one muntin through both sashes
                for k in range(1, gu[0]):
                    u = pa + 0.2 + (uw - 0.4) * k / gu[0]
                    acc.fbox("Trim", f, u - 0.045, u + 0.045, -0.05, 0.1, z0 + 0.18, z1 - 0.18)
        else:
            sash(acc, f, pa, pb, z0, z1, 0.11, gu)
        p = pb
        if i < len(units) - 1:
            acc.fbox("Trim", f, p, p + 0.4, -0.05, 0.23, z0 - 0.1, z1 + 0.02, bev=0.03)
            p += 0.4
    if shw:
        shutter(acc, f, ua - cw - shw, ua - cw + 0.02, z0, z1, False)
        shutter(acc, f, ub + cw - 0.02, ub + cw + shw, z0, z1, False)


def build_door(acc, f, op, lod):
    uc, z0, w, h, tr = op["uc"], op["z0"], op["w"], op["h"], op["transom"]
    ua, ub, z1 = uc - w / 2, uc + w / 2, z0 + h
    zt = z1 + (tr + 0.18 if tr else 0.0)
    cw = 0.5
    if lod:
        acc.quad("Trim", f, ua - cw, ub + cw, 0.07, z0, zt + cw)
        acc.panel("Door", f, ua, ub, -0.05, 0.12, z0, z1, faces="flrt")
        if tr:
            acc.panel("Glass", f, ua, ub, -0.05, 0.12, z1 + 0.18, zt, faces="flr")
        return
    acc.sweep("Trim", f, [(ua, z0), (ua, zt), (ub, zt), (ub, z0)], False, casing_prof(cw, 0.27))
    head_cap(acc, f, ua, ub, zt, cw, 0.38)
    acc.fbox("Trim", f, ua - 0.06, ub + 0.06, -0.05, 0.34, z0 - 0.06, z0 + 0.05, bev=0.02)
    if tr:
        acc.fbox("Trim", f, ua, ub, -0.05, 0.16, z1, z1 + 0.18)
        acc.fbox("Glass", f, ua, ub, -0.05, 0.02, z1 + 0.18, zt)
        for i in (1, 2, 3):
            u = ua + w * i / 4
            acc.fbox("Trim", f, u - 0.05, u + 0.05, -0.05, 0.08, z1 + 0.16, zt + 0.02)
    st = op["style"]
    D = "Door"
    if st == "panel6":
        acc.fbox(D, f, ua, ub, -0.05, 0.07, z0 + 0.02, z1, bev=0.03)
        for r0, r1 in ((0.075, 0.39), (0.455, 0.67), (0.73, 0.945)):
            for c0, c1 in ((ua + 0.45, uc - 0.2), (uc + 0.2, ub - 0.45)):
                acc.frust(D, f, c0, c1, z0 + h * r0, z0 + h * r1, 0.06, 0.12, 0.1)
    elif st in ("craft", "half"):
        zg = z0 + h * (0.62 if st == "craft" else 0.5)
        acc.fbox(D, f, ua, ub, -0.05, 0.07, z0 + 0.02, zg, bev=0.03)
        acc.fbox(D, f, ua, ua + 0.5, -0.05, 0.07, zg - 0.05, z1, bev=0.03)
        acc.fbox(D, f, ub - 0.5, ub, -0.05, 0.07, zg - 0.05, z1, bev=0.03)
        acc.fbox(D, f, ua + 0.45, ub - 0.45, -0.05, 0.07, z1 - 0.5, z1, bev=0.03)
        acc.fbox("Glass", f, ua + 0.45, ub - 0.45, -0.05, 0.0, zg - 0.05, z1 - 0.45)
        nl = 3 if st == "craft" else 2
        for i in range(1, nl):
            u = ua + 0.5 + (w - 1.0) * i / nl
            acc.fbox(D, f, u - 0.06, u + 0.06, -0.05, 0.05, zg - 0.05, z1 - 0.45)
        if st == "half":
            zm = (zg + z1 - 0.5) / 2
            acc.fbox(D, f, ua + 0.45, ub - 0.45, -0.05, 0.05, zm - 0.06, zm + 0.06)
        else:
            acc.fbox(D, f, ua + 0.2, ub - 0.2, 0.06, 0.26, zg - 0.14, zg + 0.04, bev=0.02)
        for c0, c1 in ((ua + 0.45, uc - 0.2), (uc + 0.2, ub - 0.45)):
            acc.frust(D, f, c0, c1, z0 + 0.6, zg - 0.45, 0.06, 0.12, 0.1)
    else:  # modern: slab with a tall glass strip on the latch side and a long black pull
        acc.fbox(D, f, ua, ub - 1.2, -0.05, 0.07, z0 + 0.02, z1, bev=0.03)
        acc.fbox(D, f, ub - 0.6, ub, -0.05, 0.07, z0 + 0.02, z1, bev=0.03)
        acc.fbox(D, f, ub - 1.25, ub - 0.55, -0.05, 0.07, z0 + 0.02, z0 + 0.8, bev=0.02)
        acc.fbox(D, f, ub - 1.25, ub - 0.55, -0.05, 0.07, z1 - 0.8, z1, bev=0.02)
        acc.fbox("Glass", f, ub - 1.25, ub - 0.55, -0.05, 0.0, z0 + 0.75, z1 - 0.75)
        acc.fbox("Glass", f, ub - 1.5, ub - 1.36, 0.05, 0.3, z0 + 3.0, z0 + 6.2, bev=0.02)


def build_gdoor(acc, f, op, lod):
    uc, z0, w, h = op["uc"], op["z0"], op["w"], op["h"]
    ua, ub, z1 = uc - w / 2, uc + w / 2, z0 + h
    cw = 0.55
    if lod:
        acc.quad("Trim", f, ua - cw, ub + cw, 0.07, z0, z1 + cw)
        acc.panel("GarageDoor", f, ua, ub, -0.05, 0.12, z0, z1, faces="flrt")
        return
    G = "GarageDoor"
    acc.fbox(G, f, ua, ub, -0.05, 0.02, z0, z1)
    nsec, gap = 4, 0.07
    sh = (h - gap * (nsec - 1)) / nsec
    cols = op["cols"]
    pw = (w - 1.0 - 0.3 * (cols - 1)) / cols
    for i in range(nsec):
        s0 = z0 + i * (sh + gap)
        acc.fbox(G, f, ua + 0.02, ub - 0.02, -0.02, 0.1, s0, s0 + sh)
        for j in range(cols):
            c0 = ua + 0.5 + j * (pw + 0.3)
            if op["glass_top"] and i == nsec - 1:
                acc.fbox("Glass", f, c0, c0 + pw, 0.06, 0.13, s0 + 0.35, s0 + sh - 0.3)
            else:
                acc.frust(G, f, c0, c0 + pw, s0 + 0.3, s0 + sh - 0.3, 0.09, 0.16, 0.1)
    acc.sweep("Trim", f, [(ua, z0), (ua, z1), (ub, z1), (ub, z0)], False, casing_prof(cw, 0.28))
    head_cap(acc, f, ua, ub, z1, cw, 0.38)


def build_slider(acc, f, op, lod):
    uc, z0, w, h = op["uc"], op["z0"], op["w"], op["h"]
    ua, ub, z1 = uc - w / 2, uc + w / 2, z0 + h
    cw = 0.45
    if lod:
        acc.quad("Trim", f, ua - cw, ub + cw, 0.07, z0, z1 + cw)
        acc.panel("Glass", f, ua + 0.2, ub - 0.2, -0.05, 0.12, z0 + 0.2, z1 - 0.2, faces="flr")
        return
    acc.fbox("Glass", f, ua, ub, -0.05, 0.02, z0, z1)
    acc.sweep("Trim", f, [(ua, z0), (ua, z1), (ub, z1), (ub, z0)], False, casing_prof(cw))
    head_cap(acc, f, ua, ub, z1, cw)
    acc.fbox("Trim", f, ua - 0.06, ub + 0.06, -0.05, 0.3, z0 - 0.06, z0 + 0.05, bev=0.02)
    sash(acc, f, ua, uc + 0.06, z0, z1, 0.15, (1, 1), sr=0.3)
    sash(acc, f, uc - 0.06, ub, z0, z1, 0.1, (1, 1), sr=0.3)


def build_vent(acc, f, op, lod):
    uc, z0, w, h = op["uc"], op["z0"], op["w"], op["h"]
    ua, ub, z1 = uc - w / 2, uc + w / 2, z0 + h
    if lod:
        acc.panel("Trim", f, ua - 0.4, ub + 0.4, -0.05, 0.1, z0 - 0.4, z1 + 0.4, faces="flr")
        return
    acc.fbox("Glass", f, ua, ub, -0.05, 0.02, z0, z1)
    acc.sweep("Trim", f, [(ua, z0), (ua, z1), (ub, z1), (ub, z0)], True, casing_prof(0.4, 0.24))
    n = max(2, round(h / 0.32))
    E = h / n
    for i in range(n):
        za = z0 + i * E
        prof = [(0.0, za), (0.17, za), (0.02, za + E + 0.004)]
        rows = [[f.p(ua - 0.01, nn, zz), f.p(ub + 0.01, nn, zz)] for nn, zz in prof]
        exps = [f.N * (prof[j + 1][1] - prof[j][1]) + Z * (-(prof[j + 1][0] - prof[j][0])) for j in range(2)]
        acc.grid("Trim", rows, lambda j, i_, e=exps: e[j])


BUILD = {"win": build_win, "door": build_door, "gdoor": build_gdoor, "slider": build_slider, "vent": build_vent}


def walls(acc, faces, lod):
    for f in faces:
        dress(acc, f, lod)
        for op in f.ops:
            BUILD[op["kind"]](acc, f, op, lod)


def dh(w, n=1, up=(3, 2), lo=None, mull=0.4):
    uw = (w - mull * (n - 1)) / n
    return [(uw, "dh", up, lo or up)] * n


# ------------------------------------------------------------------ roofs
class Plane:
    def __init__(self, rf, kind, sg):
        self.rf, self.kind, self.sg = rf, kind, sg
        k, nr = rf.k, rf.nr
        self.nl = Vector((0, sg * k, 1)) / nr if kind == "side" else Vector((sg * k, 0, 1)) / nr
        self.smax = rf.sr if kind == "side" else rf.W + rf.ov

    def lz(self, t, s, z):
        rf = self.rf
        if self.kind == "side":
            return rf.fr.w(t, self.sg * (rf.W + rf.ov - s), z)
        return rf.fr.w(self.sg * (rf.L + rf.ov - s), t, z)

    def pos(self, t, s, n):
        rf = self.rf
        base = self.lz(t, s, rf.ZT0 + rf.k * s)
        return base + rf.fr.vv(self.nl * n)

    def trange(self, s):
        rf = self.rf
        if self.kind == "side":
            return rf.xl(s), rf.xr(s)
        hw = rf.W + rf.ov - s
        return -hw, hw

    def T(self):
        return (self.pos(0, 1, 0) - self.pos(0, 0, 0)).normalized()

    def Nw(self):
        return self.rf.fr.vv(self.nl)


class Roof:
    """Roof over a block of half-length L (along the ridge, local x) and half-width W (local y), walls at
    x = +-L, y = +-W, wall top ZE. ends (local -x, +x): 'rake' (gable), 'hip' or 'wall' (abuts another wall).
    shed: one plane sloping down to -y from a wall at +y."""
    TD, FH, FT, HB = 0.3, 0.9, 0.14, 0.13

    def __init__(self, fr, L, W, ZE, k, ov=1.5, ovg=None, ends=("rake", "rake"), eave="boxed", shed=False,
                 gutters=True, spouts=(), braces=(), RD=0.95):
        self.fr, self.L, self.W, self.ZE, self.k, self.ov = fr, L, W, ZE, k, ov
        self.ovg = ov if ovg is None else ovg
        self.ends, self.eave, self.shed, self.gutters = ends, eave, shed, gutters
        self.spouts, self.braces, self.RD = spouts, braces, RD
        self.nr = math.hypot(1, k)
        self.tdz = self.TD * self.nr
        self.ZT0 = ZE + 0.3 + self.tdz - k * ov          # deck top at the eave edge
        self.zf = self.ZT0 - self.FH                       # fascia bottom
        self.ZS = self.zf + 0.08                           # soffit underside
        self.zw = self.ZT0 + k * ov - self.tdz             # deck underside over the eave wall line
        self.sr = 2 * W + ov + 0.12 if shed else W + ov
        self.zr = self.ZT0 + k * (W + ov) - self.tdz       # deck underside at the ridge line
        self.planes = [Plane(self, "side", -1)] + ([] if shed else [Plane(self, "side", 1)])
        for i, e in enumerate((-1, 1)):
            if ends[i] == "hip":
                self.planes.append(Plane(self, "end", e))

    def xend(self, i, s):
        e, sg = self.ends[i], (-1 if i == 0 else 1)
        if e == "hip":
            return sg * (self.L + self.ov - s)
        if e == "rake":
            return sg * (self.L + self.ovg)
        return sg * (self.L + 0.12)

    def xl(self, s):
        return self.xend(0, s)

    def xr(self, s):
        return self.xend(1, s)

    def height(self, x, y):
        k = self.k
        h = self.ZT0 + k * (y + self.W + self.ov) if self.shed else self.ZT0 + k * (self.W + self.ov - abs(y))
        for i, e in enumerate((-1, 1)):
            if self.ends[i] == "hip":
                h = min(h, self.ZT0 + k * (self.L + self.ov - e * x))
        return h

    # ---- walls
    def face_top(self, side):
        eave_top = self.ZS if self.eave == "boxed" else self.zw
        k = self.k
        if side in ("S", "N"):
            if self.shed and side == "N":
                return [(self.zw + 2 * k * self.W, 0.0)]
            return [(eave_top, 0.0)]
        e = self.ends[1 if side == "E" else 0]
        if e == "hip":
            return [(eave_top, 0.0)]
        if e == "wall":
            return None
        if self.shed:
            z0 = self.ZT0 + k * (self.W + self.ov) - self.tdz
            return [(z0, k)] if side == "E" else [(z0, -k)]
        return [(self.zr, -k), (self.zr, k)]

    def face(self, side, u0=None, u1=None, **kw):
        L, W = self.L, self.W
        o, d, r = {"S": ((0, -W), (1, 0), L), "N": ((0, W), (-1, 0), L),
                   "E": ((L, 0), (0, 1), W), "W": ((-L, 0), (0, -1), W)}[side]
        ow = self.fr.w(o[0], o[1], 0)
        dw = self.fr.vv((d[0], d[1], 0))
        return Face(ow, dw, -r if u0 is None else u0, r if u1 is None else u1, self.face_top(side), **kw)

    def core(self, acc, role="Siding", zbot=0.9):
        L, W, k = self.L, self.W, self.k
        x0 = -L - (0.1 if self.ends[0] == "wall" else 0.0)
        x1 = L + (0.1 if self.ends[1] == "wall" else 0.0)
        zt = self.zw + 0.08
        if self.shed:
            prof = [(-W, zbot), (W, zbot), (W, zt + 2 * k * W), (-W, zt)]
        elif "hip" in self.ends:
            prof = [(-W, zbot), (W, zbot), (W, zt), (-W, zt)]
        else:
            prof = [(-W, zbot), (W, zbot), (W, zt), (0, self.zr + 0.08), (-W, zt)]
        acc.hull(role, [self.fr.w(x, y, z) for x in (x0, x1) for y, z in prof])

    # ---- roof body
    def build(self, acc, lod):
        fr, k, L, W, ov = self.fr, self.k, self.L, self.W, self.ov
        FT, FH, HB = self.FT, self.FH, self.HB
        boxed = self.eave == "boxed"
        sides = (-1,) if self.shed else (-1, 1)
        for pl in self.planes:
            pts = []
            for s in (0.0, pl.smax):
                ta, tb = pl.trange(s)
                for t in ((ta, tb) if tb - ta > 1e-4 else (ta,)):
                    for n in ((-self.TD, HB) if lod else (-self.TD - 0.05, -0.05)):
                        pts.append(pl.pos(t, s, n))
            acc.hull("Roof" if lod else "Trim", pts)
            if not lod:
                shingles(acc, pl)
            # eave edge: fascia + gutter (boxed) ; soffit
            if boxed:
                ta, tb = pl.trange(0.0)
                ea = self.edge_ext(pl, 0)
                eb = self.edge_ext(pl, 1)
                if lod:
                    g = FT + (0.66 if self.gutters else 0.0)
                    ga = g if ea == "hip" else (FT if ea == "rake" else 0.0)
                    gb = g if eb == "hip" else (FT if eb == "rake" else 0.0)
                    acc.hull("Trim", [pl.lz(t, s, z) for t in (ta - ga, tb + gb) for s in (-g, 0.0)
                                      for z in (self.zf, self.ZT0 + 0.02)])
                else:
                    acc.hull("Trim", [pl.lz(t, s, z) for t in (ta - (FT if ea else 0), tb + (FT if eb else 0))
                                      for s in (-FT, 0.0) for z in (self.zf, self.ZT0 + 0.02)], bev=0.03)
                    if self.gutters:
                        ga = FT + 0.66 if ea == "hip" else (FT if ea == "rake" else 0.0)
                        gb = FT + 0.66 if eb == "hip" else (FT if eb == "rake" else 0.0)
                        prof = [(0.0, self.ZT0 - 0.12), (0.0, self.zf + 0.12), (0.12, self.zf + 0.02),
                                (0.48, self.zf + 0.06), (0.6, self.ZT0 - 0.5), (0.66, self.ZT0 - 0.12)]
                        acc.hull("Trim", [pl.lz(t, -FT - g, z) for t in (ta - ga, tb + gb) for g, z in prof])
                    s1 = ov + 0.1
                    pts = []
                    for s in (0.0, s1):
                        a, b = pl.trange(s)
                        for t in (a, b):
                            pts += [pl.lz(t, s, self.ZS), pl.lz(t, s, self.ZS + 0.08)]
                    acc.hull("Trim", pts)
        # ridge cap
        if not self.shed:
            xa, xb = self.xl(self.sr), self.xr(self.sr)
            if self.ends[0] == "rake":
                xa -= FT
            if self.ends[1] == "rake":
                xb += FT
            if xb - xa > 0.05:
                zc = self.ZT0 + k * (W + ov)
                pts = []
                for x in (xa, xb):
                    for y in (-0.42, 0.42):
                        zz = self.height(x, y) + HB - 0.02
                        pts += [fr.w(x, y, zz), fr.w(x, y, zz - 0.1)]
                    pts += [fr.w(x, 0, zc + HB + 0.15), fr.w(x, 0, zc - 0.05)]
                acc.hull("Roof", pts, bev=0.03)
        # hip caps
        if not lod:
            for i, e in enumerate((-1, 1)):
                if self.ends[i] != "hip":
                    continue
                for sg in sides:
                    P0 = Vector((e * (L + ov), sg * (W + ov)))
                    P1 = Vector((e * (L - W), 0.0))
                    d = (P1 - P0).normalized()
                    perp = Vector((-d.y, d.x))
                    pts = []
                    for P in (P0 - d * 0.12, P1):
                        hc = self.height(P.x, P.y)
                        for dl in (-0.38, 0.38):
                            q = P + perp * dl
                            hq = self.height(q.x, q.y) + HB - 0.02
                            pts += [fr.w(q.x, q.y, hq), fr.w(q.x, q.y, hq - 0.1)]
                        pts += [fr.w(P.x, P.y, hc + HB + 0.13), fr.w(P.x, P.y, hc - 0.05)]
                    acc.hull("Roof", pts, bev=0.02)
        # rake boards (+ eave return closures for boxed eaves)
        for i, e in enumerate((-1, 1)):
            if self.ends[i] != "rake":
                continue
            x0, x1 = e * (L + self.ovg), e * (L + self.ovg + FT)
            for sg in sides:
                pl = self.planes[0] if sg == -1 else self.planes[1]
                smax = pl.smax + (0.04 if not self.shed else 0.0)

                def zt_(s):
                    return self.ZT0 + k * s + (HB + 0.08) * self.nr

                def zb_(s):
                    z = self.ZT0 + k * s - self.RD
                    return max(self.zf, z) if boxed else z

                svals = [-FT, smax]
                if boxed and k > 0:
                    sk = (self.zf - self.ZT0 + self.RD) / k
                    if -FT < sk < smax:
                        svals.append(sk)
                pts = []
                for s in svals:
                    y = sg * (W + ov - s)
                    for x in (x0, x1):
                        pts += [fr.w(x, y, zt_(s)), fr.w(x, y, zb_(s))]
                acc.hull("Trim", pts, bev=0.03)
                if boxed and not lod:
                    xa, xb = sorted((e * (L - 0.05), e * (L + self.ovg)))
                    acc.hull("Trim", [fr.w(x, y, z) for x in (xa, xb) for y in (sg * (W - 0.06), sg * (W + 0.06))
                                      for z in (self.ZS, self.zw + 0.05)])
        if lod:
            return
        # open eaves: rafter tails
        if not boxed:
            n = max(2, int((2 * L - 2.0) / 2.0) + 1)
            for pl in self.planes:
                if pl.kind != "side":
                    continue
                for j in range(n):
                    xc = -L + 1.0 + (2 * L - 2.0) * j / (n - 1)
                    pts = []
                    for x in (xc - 0.13, xc + 0.13):
                        for s in (ov + 0.1, 0.18):
                            zt = self.ZT0 + k * s - self.tdz + 0.03
                            pts += [pl.lz(x, s, zt), pl.lz(x, s, zt - 0.55)]
                    acc.hull("Trim", pts, bev=0.02)
        # knee braces under the rakes
        for i, e in enumerate((-1, 1)):
            if self.ends[i] != "rake":
                continue
            for fr_ in self.braces:
                for sg in sides:
                    yc = sg * fr_ * W
                    zt = self.ZT0 + k * (W + ov - abs(yc)) - self.tdz

                    def P(dd, y, z):
                        return fr.w(e * (L + dd), y, z)

                    og = self.ovg
                    acc.hull("Trim", [P(dd, y, z) for dd in (-0.05, 0.42) for y in (yc - 0.24, yc + 0.24)
                                      for z in (zt - 2.8, zt + 0.03)], bev=0.03)
                    acc.hull("Trim", [P(dd, y, z) for dd in (-0.05, og - 0.1) for y in (yc - 0.24, yc + 0.24)
                                      for z in (zt - 0.5, zt + 0.03)], bev=0.03)
                    acc.hull("Trim", [P(dd, y, z) for y in (yc - 0.18, yc + 0.18)
                                      for dd, z in ((0.2, zt - 2.6), (0.2, zt - 2.1), (og - 0.45, zt - 0.4),
                                                    (og - 1.0, zt - 0.4))], bev=0.02)
        # downspouts
        if boxed and self.gutters:
            for sg, ex in self.spouts:
                x = ex * (L - 0.8)
                yp = sg * (W + 0.32)
                yg = sg * (W + ov + FT + 0.33)
                acc.hull("Trim", [fr.w(xx, y, z) for xx in (x - 0.17, x + 0.17) for y, zz in
                                  ((yg, (self.ZS - 0.1, self.ZS + 0.25)), (yp, (self.ZS - 1.35, self.ZS - 1.0)))
                                  for y in (y - 0.17, y + 0.17) for z in zz])
                acc.hull("Trim", [fr.w(xx, y, z) for xx in (x - 0.18, x + 0.18) for y in (yp - 0.2, yp + 0.2)
                                  for z in (0.4, self.ZS - 1.0)])
                acc.hull("Trim", [fr.w(xx, y, z) for xx in (x - 0.18, x + 0.18) for y, zz in
                                  ((yp, (0.35, 0.95)), (sg * (W + 1.25), (0.08, 0.42)))
                                  for y in (y - 0.18, y + 0.18) for z in zz])

    def edge_ext(self, pl, side):
        """What the eave edge of plane pl meets at its start (0) / end (1): 'hip', 'rake' or None (wall)."""
        if pl.kind == "end":
            return "hip"
        e = self.ends[side]
        return e if e in ("hip", "rake") else None


def shingles(acc, pl, E=0.8):
    rf = pl.rf
    ds = E / rf.nr
    T, Nw = pl.T(), pl.Nw()
    s = -0.07
    while s < pl.smax - 0.04:
        sa, sb = s, min(s + ds, pl.smax + 0.03)
        prof = [(sa, -0.065), (sa, rf.HB), (min(sa + 0.05, sb), rf.HB), (sb, 0.012)]
        rows = []
        for ss, n in prof:
            ta, tb = pl.trange(min(ss, pl.smax))
            if tb < ta:
                ta = tb = (ta + tb) / 2
            rows.append([pl.pos(ta, ss, n), pl.pos(tb, ss, n)])
        exps = [T * (-(prof[j + 1][1] - prof[j][1])) + Nw * (prof[j + 1][0] - prof[j][0]) for j in range(3)]
        acc.grid("Roof", rows, lambda j, i, e=exps: e[j])
        s += ds


# ------------------------------------------------------------------ props
def column_round(acc, x, y, z0, z1, lod):
    """Tuscan column: plinth, turned base, tapered shaft, capital, abacus (z1 = underside of the beam)."""
    if lod:
        acc.lathe("Trim", x, y, [(0.55, z0), (0.45, z1 + 0.05)], seg=6)
        return
    acc.box("Trim", (x - 0.65, y - 0.65, z0), (x + 0.65, y + 0.65, z0 + 0.36), bev=0.04)
    a = z0 + 0.34
    prof = [(0.0, a), (0.6, a), (0.6, a + 0.12), (0.53, a + 0.24), (0.56, a + 0.36), (0.5, a + 0.5),
            (0.44, z1 - 0.75), (0.48, z1 - 0.62), (0.48, z1 - 0.5), (0.58, z1 - 0.38), (0.58, z1 - 0.3), (0.0, z1 - 0.3)]
    acc.lathe("Trim", x, y, prof, seg=12)
    acc.box("Trim", (x - 0.64, y - 0.64, z1 - 0.34), (x + 0.64, y + 0.64, z1 + 0.05), bev=0.03)


def column_square(acc, x, y, z0, z1, b0, b1, lod, base=True):
    """Square (tapered when b1 < b0) column from z0 to z1 (into the beam), base and cap boards."""
    if lod:
        acc.hull("Trim", [(x + sx * b / 2, y + sy * b / 2, z) for b, z in ((b0, z0), (b1, z1 + 0.05))
                          for sx in (-1, 1) for sy in (-1, 1)])
        return
    if base:
        acc.box("Trim", (x - b0 / 2 - 0.12, y - b0 / 2 - 0.12, z0), (x + b0 / 2 + 0.12, y + b0 / 2 + 0.12, z0 + 0.45),
                bev=0.04)
    acc.hull("Trim", [(x + sx * b / 2, y + sy * b / 2, z) for b, z in ((b0, z0 + 0.4), (b1, z1 - 0.4))
                      for sx in (-1, 1) for sy in (-1, 1)], bev=0.04)
    acc.box("Trim", (x - b1 / 2 - 0.12, y - b1 / 2 - 0.12, z1 - 0.45), (x + b1 / 2 + 0.12, y + b1 / 2 + 0.12, z1 + 0.05),
            bev=0.04)


def brick_pier(acc, x, y, s, z0, z1, lod):
    if lod:
        acc.box("Brick", (x - s / 2, y - s / 2, z0), (x + s / 2, y + s / 2, z1 + 0.4))
        return
    acc.box("Foundation", (x - s / 2, y - s / 2, z0), (x + s / 2, y + s / 2, z1))
    n = max(1, round((z1 - z0) / 0.7))
    ch = (z1 - z0) / n
    for i in range(n):
        acc.box("Brick", (x - s / 2 - 0.05, y - s / 2 - 0.05, z0 + i * ch + 0.04),
                (x + s / 2 + 0.05, y + s / 2 + 0.05, z0 + (i + 1) * ch - 0.04))
    acc.box("Foundation", (x - s / 2 - 0.25, y - s / 2 - 0.25, z1 - 0.02), (x + s / 2 + 0.25, y + s / 2 + 0.25, z1 + 0.4),
            bev=0.04)


def chimney(acc, f, uc, lod, wb=5.8, db=2.9, z_sh=30.5, wt=4.0, dt=2.3, z_top=41.6):
    """Exterior brick chimney on a gable wall: wide base to z_sh, weathered shoulder, stack, corbel, crown, flues."""
    sh1 = z_sh + 1.1
    if lod:
        acc.fbox("Brick", f, uc - wb / 2 - 0.05, uc + wb / 2 + 0.05, -0.1, db + 0.05, 0.0, z_sh)
        acc.hull("Brick", [f.p(uc + s * w / 2, n, z) for s in (-1, 1) for w, d, z in ((wb, db, z_sh), (wt, dt, sh1))
                           for n in (-0.1, d)])
        acc.fbox("Brick", f, uc - wt / 2, uc + wt / 2, -0.1, dt, sh1, z_top + 0.85)
        return
    acc.fbox("Foundation", f, uc - wb / 2, uc + wb / 2, -0.1, db, 0.0, z_sh)
    acc.hull("Foundation", [f.p(uc + s * w / 2, n, z) for s in (-1, 1)
                            for w, d, z in ((wb + 0.1, db + 0.05, z_sh), (wt, dt, sh1)) for n in (-0.1, d)])
    acc.fbox("Foundation", f, uc - wt / 2, uc + wt / 2, -0.1, dt, sh1 - 0.1, z_top)
    for (w, d, za, zb) in ((wb, db, 0.0, z_sh), (wt, dt, sh1, z_top - 0.5)):
        n = max(1, round((zb - za) / 0.7))
        ch = (zb - za) / n
        for i in range(n):
            acc.fbox("Brick", f, uc - w / 2 - 0.05, uc + w / 2 + 0.05, -0.05, d + 0.05, za + i * ch + 0.04,
                     za + (i + 1) * ch - 0.04)
    acc.fbox("Brick", f, uc - wt / 2 - 0.22, uc + wt / 2 + 0.22, -0.05, dt + 0.22, z_top - 0.5, z_top - 0.06)
    acc.hull("Foundation", [f.p(uc + s * (wt / 2 + 0.3), n, z) for s in (-1, 1) for n in (-0.05, dt + 0.3)
                            for z in (z_top - 0.1, z_top + 0.12)] +
             [f.p(uc + s * (wt / 2 - 0.3), n, z_top + 0.32) for s in (-1, 1) for n in (0.3, dt - 0.3)], bev=0.03)
    for du in (-0.85, 0.85):
        acc.fbox("Brick", f, uc + du - 0.42, uc + du + 0.42, dt / 2 - 0.42, dt / 2 + 0.42, z_top + 0.2, z_top + 0.85,
                 bev=0.03)


def slab(acc, lo, hi, lod, bev=0.04):
    acc.box("Foundation", lo, hi, 0.0 if lod else bev)


# ------------------------------------------------------------------ houses
def colonial(lib, name, lod):
    SW = dict(Siding="town_siding_gb", Trim="trim", Roof="roof", Glass="town_glass", Door="town_door_red",
              GarageDoor="garage_door", Foundation="town_found", Brick="brick", Shutter="shutter")
    notes = ("View-only neighbour house: 2-storey side-gable colonial 58 x 34 (wall top 30) + 1-storey garage wing "
             "26 x 28 on the right (+X, wall top 14), pedimented portico, brick chimney on the left gable. Closed "
             "shell, no interior. Recolour per instance: _Siding, _Shutter, _Door, _Roof." +
             (" FAR LOD of TownColonialA: same outline and pivot." if lod else ""))
    with lib.asset(name, category=CAT, collision="Box", notes=notes) as a:
        acc = Acc(a, SW, lod)
        main = Roof(Frame(-13, 0, 0), 29, 17, 30.0, 0.5, ov=1.5, ovg=1.2,
                    spouts=((-1, -1), (-1, 1), (1, -1), (1, 1)))
        gar = Roof(Frame(29, 1, 0), 13, 14, 14.0, 0.5, ov=1.5, ovg=1.2, ends=("wall", "rake"),
                   spouts=((-1, 1), (1, 1)))
        por = Roof(Frame(-13, -19.95, 90), 2.95, 4.6, 13.4, 0.5, ov=0.6, ovg=0.6, ends=("rake", "wall"),
                   gutters=False)
        F, R, B, Lf = main.face("S"), main.face("E"), main.face("N"), main.face("W")
        GF = gar.face("S", fh=0.45, ends=("in", "out"))
        GR = gar.face("E", fh=0.45)
        GB = gar.face("N", fh=0.45, ends=("out", "in"))
        # front: 4 down + door, 5 up, all shuttered 6-over-6
        for x in (-35, -24, -2, 9):
            F.win(x, 4.0, 4.5, 7.5, dh(4.5), shutters=2.25)
        F.door(-13, 1.0, 4.4, 9.4, "panel6", transom=1.2)
        for x in (-35, -24, -13, -2, 9):
            F.win(x, 19.2, 4.5, 7.0, dh(4.5), shutters=2.25)
        # right gable (garage below): attic louvre
        R.hide(-13.1, 15.1, 0.0, 14.6)
        R.vent(1.0, 33.0, 2.4, 3.0)
        # left gable: chimney between two windows per storey
        Lf.hide(-3.0, 3.0, 0.0, 60.0)
        for y in (-9, 9):
            Lf.win(y, 4.0, 4.5, 7.5, dh(4.5))
            Lf.win(y, 19.2, 4.5, 7.0, dh(4.5))
        # back
        for x in (-35, -24, -2, 9):
            B.win(x, 19.2, 4.5, 7.0, dh(4.5))
        B.win(-13, 21.7, 3.0, 4.5, dh(3.0, up=(2, 1)))
        for x in (-35, -24, 9):
            B.win(x, 4.0, 4.5, 7.5, dh(4.5))
        B.slider(-11, 1.0, 9.0, 8.8)
        B.win(1, 6.2, 5.2, 5.0, dh(5.2, 2, up=(2, 2)))
        # garage
        GF.gdoor(29, 0.45, 18.0, 10.5, cols=8)
        GR.door(9, 0.45, 4.2, 9.2, "half")
        GR.win(-6, 4.5, 4.0, 6.0, dh(4.0))
        GR.vent(1, 15.6, 2.2, 2.2)
        GB.win(29, 5.0, 4.5, 6.0, dh(4.5))
        faces = [F, R, B, Lf, GF, GR, GB]
        walls(acc, faces, lod)
        for rf in (main, gar):
            rf.core(acc)
            rf.build(acc, lod)
        # portico: entablature + pediment block on two Tuscan columns, stoop
        por.core(acc, "Trim", zbot=12.45)
        por.build(acc, lod)
        if not lod:
            acc.box("Trim", (-17.9, -23.25, 13.28), (-8.1, -22.75, 13.62), bev=0.03)
            acc.box("Trim", (-17.75, -23.05, 12.45), (-8.25, -22.8, 13.3), bev=0.02)
        for x in (-16.85, -9.15):
            column_round(acc, x, -22.1, 1.0, 12.45, lod)
        slab(acc, (-18.6, -24.6, 0.0), (-7.4, -16.9, 1.0), lod)
        slab(acc, (-17.4, -26.1, 0.0), (-8.6, -24.5, 0.5), lod)
        # back stoop at the slider
        slab(acc, (-16.0, 16.9, 0.0), (-6.0, 20.6, 1.0), lod)
        slab(acc, (-14.0, 20.5, 0.0), (-8.0, 21.9, 0.5), lod)
        chimney(acc, Lf, 0.0, lod)
        acc.finish()


def ranch(lib, name, lod):
    SW = dict(Siding="town_siding_tan", Trim="trim", Roof="town_roof_wd", Glass="town_glass", Door="door_navy",
              GarageDoor="garage_door", Foundation="town_found", Shutter="town_shutter_grn")
    notes = ("View-only neighbour house: 1-storey hip-roof ranch 80 x 34 (wall top 14.6), recessed front porch "
             "16 x 7 with one post, picture window, double garage at the right (+X) end. Closed shell, no interior." +
             (" FAR LOD of TownRanchA: same outline and pivot." if lod else ""))
    with lib.asset(name, category=CAT, collision="Box", notes=notes) as a:
        acc = Acc(a, SW, lod)
        rf = Roof(Frame(0, 0, 0), 40, 17, 14.6, 0.42, ov=1.6, ends=("hip", "hip"),
                  spouts=((-1, -1), (-1, 1), (1, -1), (1, 1)))
        top = [(rf.ZS, 0.0)]
        F1 = rf.face("S", u0=-40, u1=-6)
        F2 = rf.face("S", u0=10, u1=40)
        RB = Face((0, -10), (1, 0), -6, 10, top, ends=("in", "in"), wt=False, found=False)
        RL = Face((-6, 0), (0, 1), -17, -10, top, ends=("out", "in"), wt=False, found=False)
        RR = Face((10, 0), (0, -1), 10, 17, top, ends=("in", "out"), wt=False, found=False)
        E, N, Wf = rf.face("E"), rf.face("N"), rf.face("W")
        for x in (-34, -24):
            F1.win(x, 6.0, 4.5, 5.5, dh(4.5, up=(2, 2)), shutters=2.0)
        F1.win(-13, 4.5, 10.6, 6.5, [(2.4, "dh", (1, 2), (1, 1)), (5.0, "fix", (1, 1), (1, 1)),
                                     (2.4, "dh", (1, 2), (1, 1))])
        F2.win(14, 6.5, 3.0, 4.0, dh(3.0, up=(2, 2)))
        F2.gdoor(27, 0.3, 18.0, 10.5, cols=8)
        RB.door(-2, 1.0, 4.4, 9.2, "craft")
        RB.win(5.5, 5.0, 4.0, 5.0, dh(4.0, up=(2, 2)))
        E.win(2, 5.5, 4.5, 5.0, dh(4.5, up=(2, 2)))
        for y in (-7, 7):
            Wf.win(y, 6.0, 4.5, 5.5, dh(4.5, up=(2, 2)))
        for x in (-32, -22):
            N.win(x, 6.0, 4.5, 5.5, dh(4.5, up=(2, 2)))
        N.win(-13, 8.5, 3.0, 3.5, dh(3.0, up=(2, 1)))
        N.slider(-1, 1.0, 9.0, 8.6)
        N.win(10, 6.0, 6.0, 4.5, dh(6.0, 2, up=(2, 2)))
        N.door(30, 0.3, 4.2, 9.2, "half")
        walls(acc, [F1, F2, RB, RL, RR, E, N, Wf], lod)
        zt = rf.zw + 0.08
        for lo, hi in (((-40, -10), (40, 17)), ((-40, -17), (-6, -9.9)), ((10, -17), (40, -9.9))):
            acc.box("Siding", (lo[0], lo[1], 0.9), (hi[0], hi[1], zt))
        rf.build(acc, lod)
        # porch: ceiling, header, post, slab, step
        acc.box("Trim", (-6.05, -17.1, rf.ZS), (10.05, -9.95, rf.ZS + 0.08))
        acc.box("Trim", (-6.05, -17.3, rf.ZS - 1.1), (10.05, -16.75, rf.ZS + 0.04), 0.0 if lod else 0.04)
        column_square(acc, 2.0, -17.0, 0.9, rf.ZS - 1.1, 0.75, 0.75, lod)
        slab(acc, (-6.0, -17.7, 0.0), (10.0, -9.95, 0.9), lod)
        slab(acc, (-5.0, -19.2, 0.0), (1.0, -17.6, 0.45), lod)
        slab(acc, (-6.0, 16.9, 0.0), (4.0, 20.5, 1.0), lod)
        slab(acc, (-4.0, 20.4, 0.0), (2.0, 21.8, 0.5), lod)
        acc.finish()


def craftsman(lib, name, lod):
    SW = dict(Siding="town_siding_sage", Trim="town_trim_cream", Roof="town_roof_br", Glass="town_glass",
              Door="town_door_oak", GarageDoor="town_trim_cream", Foundation="town_found", Brick="brick")
    notes = ("View-only neighbour house: 1.5-storey front-gable craftsman 44 x 46 (wall top 16.2, pitch 0.65, open "
             "eaves with rafter tails, knee braces), full-width low-gable porch on brick piers with tapered columns, "
             "1-storey garage wing 24 x 24 on the left (-X) set back 10 from the porch. Closed shell, no interior." +
             (" FAR LOD of TownCraftsmanA: same outline and pivot." if lod else ""))
    with lib.asset(name, category=CAT, collision="Box", notes=notes) as a:
        acc = Acc(a, SW, lod)
        main = Roof(Frame(12, 0, 90), 23, 22, 16.2, 0.65, ov=1.8, ovg=1.8, eave="open", gutters=False,
                    braces=(0.5,), RD=1.15)
        por = Roof(Frame(12, -27, 90), 4, 22, 11.8, 0.3, ov=1.2, ovg=1.2, ends=("rake", "wall"), eave="open",
                   gutters=False, braces=(0.42,), RD=1.0)
        gar = Roof(Frame(-22, -9, 0), 12, 12, 12.0, 0.25, ov=1.5, ovg=1.5, ends=("rake", "wall"), eave="open",
                   gutters=False, braces=(0.5,), RD=1.0)
        FF, FR, FL, FB = main.face("W"), main.face("S"), main.face("N"), main.face("E")
        PF = por.face("W", fh=None, wt=False, found=False, zs=11.95, cb_z0=11.85)
        GF = gar.face("S", fh=0.3, ends=("out", "in"))
        GW = gar.face("W", fh=0.3)
        GB = gar.face("N", fh=0.3, ends=("in", "out"))
        twin = dh(6.8, 2, up=(3, 1), lo=(1, 1))
        FF.door(12, 1.0, 4.4, 9.0, "craft")
        for x in (0, 24):
            FF.win(x, 4.0, 6.8, 5.8, twin)
        FF.win(12, 20.2, 6.2, 5.8, dh(6.2, 2, up=(3, 1), lo=(1, 1)))
        FF.vent(12, 27.2, 1.8, 1.3)
        for y in (-15, -4, 7):
            FR.win(y, 4.0, 4.5, 7.0, dh(4.5, up=(3, 1), lo=(1, 1)))
        FR.win(16, 7.5, 3.0, 3.5, dh(3.0, up=(2, 1), lo=(1, 1)))
        FL.hide(-21.1, 3.1, 0.0, 12.9)
        for y in (9, 18):
            FL.win(y, 4.0, 4.5, 7.0, dh(4.5, up=(3, 1), lo=(1, 1)))
        FB.door(0, 1.0, 4.2, 9.2, "half")
        FB.win(22, 4.0, 4.5, 7.0, dh(4.5, up=(3, 1), lo=(1, 1)))
        FB.win(9, 6.0, 6.0, 4.5, dh(6.0, 2, up=(3, 1), lo=(1, 1)))
        FB.win(12, 20.2, 6.2, 5.8, dh(6.2, 2, up=(3, 1), lo=(1, 1)))
        FB.vent(12, 27.2, 1.8, 1.3)
        GF.gdoor(-22, 0.3, 18.0, 10.0, cols=6, glass_top=True)
        GW.win(-9, 4.5, 4.5, 5.5, dh(4.5, up=(3, 1), lo=(1, 1)))
        GB.door(-16, 0.3, 4.0, 9.2, "half")
        walls(acc, [FF, FR, FL, FB, PF, GF, GW, GB], lod)
        main.core(acc)
        gar.core(acc)
        por.core(acc, "Trim", zbot=10.6)
        for rf in (main, por, gar):
            rf.build(acc, lod)
        # porch: beams, piers + tapered columns, deck, steps; back stoop
        b = 0.0 if lod else 0.04
        acc.box("Trim", (-10.25, -31.3, 10.5), (34.25, -30.85, 11.95), b)
        acc.box("Trim", (-10.3, -31.3, 10.5), (-9.85, -22.95, 11.95), b)
        acc.box("Trim", (33.85, -31.3, 10.5), (34.3, -22.95, 11.95), b)
        for x in (-8.6, 5.0, 19.0, 32.6):
            brick_pier(acc, x, -30.1, 2.2, 1.0, 4.6, lod)
            column_square(acc, x, -30.1, 5.0, 10.55, 1.5, 1.0, lod)
        slab(acc, (-10.3, -31.5, 0.0), (34.3, -22.9, 1.0), lod)
        slab(acc, (7.5, -33.4, 0.0), (16.5, -31.4, 0.5), lod)
        slab(acc, (-3.0, 22.9, 0.0), (3.0, 26.0, 1.0), lod)
        slab(acc, (-2.2, 25.9, 0.0), (2.2, 27.3, 0.5), lod)
        acc.finish()


def snout(lib, name, lod):
    SW = dict(Siding="town_siding_greige", Trim="trim", Roof="roof", Glass="town_glass", Door="town_door_blk",
              GarageDoor="garage_door", Foundation="town_found", Brick="town_stone")
    notes = ("View-only neighbour house: modern 2-storey hip-roof 'snout' house 50 x 36 (wall top 30) with a hip-roof "
             "two-car garage 24 x 24 projecting 20 in front (wall top 14.6), shed-roof entry porch in the corner "
             "beside it, cultured-stone wainscot. Closed shell, no interior." +
             (" FAR LOD of TownSnoutA: same outline and pivot." if lod else ""))
    with lib.asset(name, category=CAT, collision="Box", notes=notes) as a:
        acc = Acc(a, SW, lod)
        main = Roof(Frame(0, 0, 0), 25, 18, 30.0, 0.42, ov=1.5, ends=("hip", "hip"),
                    spouts=((-1, -1), (-1, 1), (1, -1), (1, 1)))
        gar = Roof(Frame(9, -28, 90), 10, 12, 14.6, 0.42, ov=1.5, ends=("hip", "wall"),
                   spouts=((-1, -1), (1, -1)))
        por = Roof(Frame(-8.5, -22, 0), 5.5, 4, 11.0, 0.15, ov=0.8, ovg=0.8, ends=("rake", "wall"), shed=True,
                   gutters=False)
        F, E, N, Wf = main.face("S", wains=3.6), main.face("E"), main.face("N"), main.face("W")
        GF = gar.face("W", fh=0.45, wains=3.6)
        GR = gar.face("S", fh=0.45, ends=("out", "in"))
        GL = gar.face("N", fh=0.45, ends=("in", "out"))
        mod = dh(5.0, up=(1, 1), lo=(1, 1))
        F.hide(-3.1, 21.1, 0.0, 15.2)
        F.door(-8.5, 1.0, 4.0, 9.0, "modern")
        F.win(-20, 4.0, 5.0, 7.0, mod)
        for x in (-20, -8.5):
            F.win(x, 19.2, 5.0, 6.5, mod)
        for x in (-0.5, 18.5):
            F.win(x, 19.2, 4.0, 6.0, dh(4.0, up=(1, 1), lo=(1, 1)))
        F.win(9, 22.0, 3.0, 3.0, [(3.0, "fix", (1, 1), (1, 1))])
        for y in (-6, 8):
            E.win(y, 4.0, 4.5, 7.0, dh(4.5, up=(1, 1), lo=(1, 1)))
            E.win(y, 19.2, 4.5, 6.5, dh(4.5, up=(1, 1), lo=(1, 1)))
        for y in (-7, 7):
            Wf.win(y, 4.0, 4.5, 7.0, dh(4.5, up=(1, 1), lo=(1, 1)))
            Wf.win(y, 19.2, 4.5, 6.5, dh(4.5, up=(1, 1), lo=(1, 1)))
        for x in (-17, 18):
            N.win(x, 4.0, 4.5, 7.0, dh(4.5, up=(1, 1), lo=(1, 1)))
        N.slider(-5, 1.0, 9.0, 8.6)
        N.win(7, 6.0, 6.0, 4.5, dh(6.0, 2, up=(1, 1), lo=(1, 1)))
        for x in (-17, -6, 6, 17):
            N.win(x, 19.2, 4.5, 6.5, dh(4.5, up=(1, 1), lo=(1, 1)))
        GF.gdoor(9, 0.45, 18.0, 10.5, cols=4)
        GR.win(-30, 5.5, 4.0, 4.5, dh(4.0, up=(1, 1), lo=(1, 1)))
        GL.win(-32, 5.5, 4.0, 4.5, dh(4.0, up=(1, 1), lo=(1, 1)))
        walls(acc, [F, E, N, Wf, GF, GR, GL], lod)
        main.core(acc)
        gar.core(acc)
        por.core(acc, "Trim", zbot=por.ZS)
        for rf in (main, gar, por):
            rf.build(acc, lod)
        b = 0.0 if lod else 0.04
        acc.box("Trim", (-14.25, -26.3, por.ZS - 0.9), (-2.95, -25.85, por.ZS + 0.1), b)
        acc.box("Trim", (-14.3, -26.3, por.ZS - 0.9), (-13.85, -17.95, por.ZS + 0.1), b)
        column_square(acc, -13.4, -25.5, 0.9, por.ZS - 0.9, 0.95, 0.95, lod)
        slab(acc, (-14.6, -26.7, 0.0), (-2.95, -17.95, 0.9), lod)
        slab(acc, (-11.5, -28.1, 0.0), (-5.5, -26.6, 0.45), lod)
        slab(acc, (-10.0, 17.9, 0.0), (0.0, 21.5, 1.0), lod)
        slab(acc, (-8.0, 21.4, 0.0), (-2.0, 22.8, 0.5), lod)
        acc.finish()


if __name__ == "__main__":
    lib = Library("gen_town_houses")
    for fn, nm in ((colonial, "TownColonialA"), (ranch, "TownRanchA"), (craftsman, "TownCraftsmanA"),
                   (snout, "TownSnoutA")):
        fn(lib, nm, False)
        fn(lib, nm + "Low", True)
    lib.finish(gap=8.0)
