"""Downtown facade strips (category KitTownFacade): storey-high facade layers that the town builder stacks onto the
front (and street-facing sides) of plain Part building bodies, plus a mast-arm traffic signal and a tree grate.

Brief
- What / where: view-only downtown around the HQ garage and the brick movie theater. Seen from sidewalks and plazas
  20-150 studs away and from far off in haze; never touched up close except the ground-floor shopfronts (sidewalk,
  5-20 studs). Detail goes into the ground storey; upper storeys and cornices read from silhouette, colour and the
  shadow lines of recessed windows, sills, lintels and bands.
- Scale: 1 stud = 1 Blender unit, 1 ft = 1.5 studs, player ~5 studs. Storey = 15 studs exactly (ground and upper).
  Windows 4.5 x 8 (3 x 5.3 ft) double-hung, shop doors 3.5 x 9.2, sign band at 11-13.5, shopfront cornice to 15.
- Layer: back face on y = 0 (the body's wall plane), detail toward -Y: upper walls 0.5-0.9 proud, ground piers 1.5,
  cornices to ~2, awnings to 4. Pivot (in Blender) = bottom centre on the wall plane, front = -Y. Widths 16 / 24 / 32
  exactly (x = -W/2..W/2). Nothing crosses x = +-W/2, so strips tile side by side with any widths; edge elements are
  split in half at the strip edge (half piers, half mullions, half precast joints) and horizontal courses run edge to
  edge with flat (unbevelled) ends, so neighbours meet as one element with no gap, double post or z-fight. Storeys
  stack on the 15 grid with nothing bevelled at z = 0 / 15 where an element continues (curtain wall mullions).
- Styles: BrickRed (red brick, white 1-over-1 sashes, stone sills / lintels with keystones, soldier band, brick
  corbel-table cornice with stone coping), BrickTan (buff brick, paired bronze windows in a limestone surround, belt
  course, limestone modillion cornice), Stucco (cream render, tall divided-lite casements with iron balconets, cafe
  front with awnings, moulded cornice, metal coping), Precast (precast spandrel bands, ribbon windows with mullions
  every 4, lobby with canopy), Glass (curtain wall: deep mullions every 8, light every 4, transoms at floor line and
  10.4, spandrel panels, lobby with canopy).
- Silhouette: a flat wall plane broken by a regular rhythm of dark recessed windows; deep piers, sign band and a
  projecting cornice line at 13.5-15 on the ground storey; a projecting cornice / coping at the top.
- Parts per asset (one mesh per role): _Wall (recolour per building), _Trim, _Frame, _Glass, _Door, _Sign
  (recolour), _Awning (recolour), _Metal. Joints: everything is either backed on y = 0 or embedded >= 0.03 into a
  backed part (frames into reveals, sills / lintels into the wall, glass into frames, awning into the sign rail).
- Budget: Upper <= 2,500 tris at W 32, Ground <= 4,000, Cornice <= 800; TrafficSignal <= 4,000; TreeGrate <= 1,500.
  No per-brick geometry: brick reads from colour plus bands, sills and lintels.

Mounting in Studio: the installer puts the pivot at the bbox bottom centre, so the back face (wall plane) is
size.Z / 2 behind the pivot (each asset's notes give the number). Place the pivot at wallPoint + front * size.Z / 2
with LookVector = front (away from the body).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, bbox  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402

CAT = "KitTownFacade"
H = 15.0
WIDTHS = (16, 24, 32)
EPS = 1e-5

PALETTE.update({
    "tf_brick_red": ("8E4634", 0.85, 0.0, "SmoothPlastic", 0),
    "tf_brick_tan": ("BBA483", 0.85, 0.0, "SmoothPlastic", 0),
    "tf_stucco": ("DDC8A4", 0.8, 0.0, "SmoothPlastic", 0),
    "tf_stucco_trim": ("F1EBDF", 0.75, 0.0, "SmoothPlastic", 0),
    "tf_precast": ("BEB8AC", 0.75, 0.0, "SmoothPlastic", 0),
    "tf_precast_dk": ("9E998F", 0.75, 0.0, "SmoothPlastic", 0),
    "tf_spandrel": ("56636E", 0.35, 0.2, "SmoothPlastic", 0),
    "tf_sash_white": ("F1EFE9", 0.5, 0.0, "SmoothPlastic", 0),
    "tf_storefront_dk": ("2C3430", 0.45, 0.0, "SmoothPlastic", 0),
    "tf_bronze": ("4A3F35", 0.4, 0.5, "SmoothPlastic", 0),
    "tf_casement": ("30453A", 0.45, 0.0, "SmoothPlastic", 0),
    "tf_alu": ("B7BCC1", 0.3, 0.7, "SmoothPlastic", 0),
    "tf_mullion": ("A3AAB1", 0.35, 0.6, "SmoothPlastic", 0),
    "tf_glass_up": ("232E38", 0.05, 0.3, "Glass", 0),
    "tf_glass_shop": ("2C3A45", 0.05, 0.3, "Glass", 0),
    "tf_door_wood": ("5B3B28", 0.5, 0.0, "SmoothPlastic", 0),
    "tf_sign": ("33423C", 0.45, 0.0, "SmoothPlastic", 0),
    "tf_awning": ("2F5D4C", 0.9, 0.0, "SmoothPlastic", 0),
    "tf_metal": ("2F3236", 0.45, 0.6, "SmoothPlastic", 0),
    "tf_terrazzo": ("BDB6A8", 0.4, 0.0, "SmoothPlastic", 0),
    "tf_galv": ("A7ACAE", 0.4, 0.8, "SmoothPlastic", 0),
    "tf_signal_blk": ("1F2023", 0.5, 0.0, "SmoothPlastic", 0),
    "tf_lamp_red": ("7A231C", 0.2, 0.0, "SmoothPlastic", 0),
    "tf_lamp_amber": ("8C5E16", 0.2, 0.0, "SmoothPlastic", 0),
    "tf_lamp_green": ("1E5E40", 0.2, 0.0, "SmoothPlastic", 0),
    "tf_streetsign": ("1F6B45", 0.45, 0.0, "SmoothPlastic", 0),
    "tf_sign_white": ("F4F4F0", 0.45, 0.0, "SmoothPlastic", 0),
    "tf_iron": ("3E3F42", 0.5, 0.5, "SmoothPlastic", 0),
})
REFLECTANCE.update({"tf_galv": 0.1, "tf_alu": 0.08, "tf_mullion": 0.06, "tf_glass_up": 0.12,
                    "tf_glass_shop": 0.1, "tf_bronze": 0.05, "tf_metal": 0.04, "tf_iron": 0.04})


# ------------------------------------------------------------------ geometry kit: one bmesh per role
def _on_plane(v, plane):
    ax, val = plane
    return abs(v.co[ax] - val) < 1e-4


def _bevel(bm, bev, flat, only=None):
    """Chamfer every sharp edge except edges lying in one of the flat planes (seams, back, storey lines)."""
    if bev <= 0:
        return
    sel = []
    for e in bm.edges:
        if not e.is_manifold or e.calc_face_angle(0) < 0.5:
            continue
        if any(_on_plane(e.verts[0], p) and _on_plane(e.verts[1], p) for p in flat):
            continue
        if only and not only(e):
            continue
        sel.append(e)
    if sel:
        bmesh.ops.bevel(bm, geom=sel, offset=bev, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES",
                        clamp_overlap=True)


def _drop_back(bm):
    """Faces on the wall plane y = 0 facing the body are never seen: delete them."""
    dead = [f for f in bm.faces if all(abs(v.co.y) < 1e-4 for v in f.verts)]
    if dead:
        bmesh.ops.delete(bm, geom=dead, context="FACES_ONLY")


def _oface(bm, vs, out):
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.dot(Vector(out)) < 0:
        f.normal_flip()
    return f


class K:
    def __init__(self, a, W, roles, cont=False, seams=True):
        """roles: role -> swatch. cont: elements may continue across z = 0 / H (no bevels there)."""
        self.a, self.W, self.roles = a, W, roles
        self.bms = {}
        self.nocollide = set()
        self.flat = [(1, 0.0)]
        if seams:
            self.flat += [(0, -W / 2), (0, W / 2)]
        if cont:
            self.flat += [(2, 0.0), (2, H)]

    def put(self, role, bm, M=None):
        if role not in self.roles:
            raise KeyError(f"{self.a.name}: role {role} has no swatch")
        if M is not None:
            bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
        dst = self.bms.setdefault(role, bmesh.new())
        mp = {v: dst.verts.new(v.co) for v in bm.verts}
        for f in bm.faces:
            try:
                dst.faces.new([mp[v] for v in f.verts])
            except ValueError:
                pass
        bm.free()

    # ---- shapes
    def box(self, role, lo, hi, bev=0.04, flat=None, extra_flat=(), keep_back=False):
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        bm = bmesh.new()
        vs = [bm.verts.new((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            bm.faces.new([vs[i] for i in q])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        _bevel(bm, bev, (self.flat if flat is None else flat) + list(extra_flat))
        if not keep_back:
            _drop_back(bm)
        self.put(role, bm)

    def prism(self, role, pts, x0=None, x1=None, keep_back=False):
        """Closed (y, z) profile extruded along x (default edge to edge). Ends stay flat so neighbours butt."""
        x0 = -self.W / 2 if x0 is None else x0
        x1 = self.W / 2 if x1 is None else x1
        bm = bmesh.new()
        A = [bm.verts.new((x0, y, z)) for y, z in pts]
        B = [bm.verts.new((x1, y, z)) for y, z in pts]
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], A[j], B[j], B[i]))
        bm.faces.new(A)
        bm.faces.new(B[::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if not keep_back:
            _drop_back(bm)
        self.put(role, bm)

    def prism_y(self, role, pts, y0, y1, bev=0.0):
        """Closed (x, z) outline extruded along y (front y0, back y1)."""
        bm = bmesh.new()
        A = [bm.verts.new((x, y0, z)) for x, z in pts]
        B = [bm.verts.new((x, y1, z)) for x, z in pts]
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], A[j], B[j], B[i]))
        bm.faces.new(A)
        bm.faces.new(B[::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        _bevel(bm, bev, self.flat)
        _drop_back(bm)
        self.put(role, bm)

    def ring(self, role, x0, x1, z0, z1, wl, wr, wb, wt, y0, y1, bev=0.03):
        """Rectangular frame (outer x0..x1, z0..z1; member widths l, r, b, t), front y0, back y1."""
        bm = bmesh.new()
        O = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        I_ = [(x0 + wl, z0 + wb), (x1 - wr, z0 + wb), (x1 - wr, z1 - wt), (x0 + wl, z1 - wt)]
        Of = [bm.verts.new((x, y0, z)) for x, z in O]
        Ob = [bm.verts.new((x, y1, z)) for x, z in O]
        If = [bm.verts.new((x, y0, z)) for x, z in I_]
        Ib = [bm.verts.new((x, y1, z)) for x, z in I_]
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((Of[i], Of[j], If[j], If[i]))
            bm.faces.new((Ob[i], Ib[i], Ib[j], Ob[j]))
            bm.faces.new((Of[i], Ob[i], Ob[j], Of[j]))
            bm.faces.new((If[i], If[j], Ib[j], Ib[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        _bevel(bm, bev, self.flat, only=lambda e: abs(e.verts[0].co.y - y0) < 1e-4 and abs(e.verts[1].co.y - y0) < 1e-4)
        _drop_back(bm)
        self.put(role, bm)

    def slab(self, role, x0, x1, z0, z1, yf, holes, bev=0.05, yb=0.0, caps=True):
        """Wall cladding x0..x1, z0..z1 from face yf back to yb, with rectangular holes (hx0, hx1, hz0, hz1).
        Front quads on a conforming grid, reveals into every hole, caps on the outer edges (not on y = yb)."""
        xs = sorted({x0, x1} | {min(max(h[i], x0), x1) for h in holes for i in (0, 1)})
        zs = sorted({z0, z1} | {min(max(h[i], z0), z1) for h in holes for i in (2, 3)})

        def solid(i, j):
            if i < 0 or j < 0 or i >= len(xs) - 1 or j >= len(zs) - 1:
                return None
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            return not any(h[0] < cx < h[1] and h[2] < cz < h[3] for h in holes)

        bm = bmesh.new()
        F, B = {}, {}

        def fv(i, j):
            if (i, j) not in F:
                F[(i, j)] = bm.verts.new((xs[i], yf, zs[j]))
            return F[(i, j)]

        def bv(i, j):
            if (i, j) not in B:
                B[(i, j)] = bm.verts.new((xs[i], yb, zs[j]))
            return B[(i, j)]

        for i in range(len(xs) - 1):
            for j in range(len(zs) - 1):
                if not solid(i, j):
                    continue
                _oface(bm, (fv(i, j), fv(i + 1, j), fv(i + 1, j + 1), fv(i, j + 1)), (0, -1, 0))
                for (di, dj), (a, b), out in (((-1, 0), ((i, j), (i, j + 1)), (-1, 0, 0)),
                                              ((1, 0), ((i + 1, j), (i + 1, j + 1)), (1, 0, 0)),
                                              ((0, -1), ((i, j), (i + 1, j)), (0, 0, -1)),
                                              ((0, 1), ((i, j + 1), (i + 1, j + 1)), (0, 0, 1))):
                    nb = solid(i + di, j + dj)
                    if nb is True or (nb is None and not caps):
                        continue
                    _oface(bm, (fv(*a), fv(*b), bv(*b), bv(*a)), out)
        _bevel(bm, bev, self.flat)
        self.put(role, bm)

    def tube(self, role, p0, p1, r0, r1=None, seg=8, caps=True):
        r1 = r0 if r1 is None else r1
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        bm = bmesh.new()
        A, Bv = [], []
        for k in range(seg):
            t = math.tau * (k + 0.5) / seg
            c, s = math.cos(t), math.sin(t)
            A.append(bm.verts.new(p0 + q @ Vector((r0 * c, r0 * s, 0))))
            Bv.append(bm.verts.new(p0 + q @ Vector((r1 * c, r1 * s, d.length))))
        for k in range(seg):
            m = (k + 1) % seg
            bm.faces.new((A[k], A[m], Bv[m], Bv[k]))
        if caps:
            bm.faces.new(A[::-1])
            bm.faces.new(Bv)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        self.put(role, bm)

    def lathe(self, role, prof, seg=16, M=None):
        """(r, z) profile revolved about local Z (start and end at r = 0 for a closed solid)."""
        bm = bmesh.new()
        rings = []
        for r, z in prof:
            if r < 1e-6:
                rings.append([bm.verts.new((0, 0, z))])
            else:
                rings.append([bm.verts.new((r * math.cos(math.tau * k / seg), r * math.sin(math.tau * k / seg), z))
                              for k in range(seg)])
        for ra, rb in zip(rings, rings[1:]):
            for k in range(seg):
                m = (k + 1) % seg
                if len(ra) == 1 and len(rb) == 1:
                    continue
                if len(ra) == 1:
                    bm.faces.new((ra[0], rb[m], rb[k]))
                elif len(rb) == 1:
                    bm.faces.new((ra[k], ra[m], rb[0]))
                else:
                    bm.faces.new((ra[k], ra[m], rb[m], rb[k]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        self.put(role, bm, M)

    def done(self, notes):
        for role, bm in self.bms.items():
            self.a._finish(role, bm, self.roles[role], keep=True, recalc=False,
                           collide=role not in self.nocollide)
        bpy.context.view_layer.update()
        lo, hi = bbox(self.a.parts)
        d = (hi.y - lo.y) / 2
        self.a.rec["notes"] = (notes + f" Mounting: back face (wall plane) = Blender y 0 = {d:.2f} behind the pivot "
                                       f"(bbox bottom centre); put the pivot {d:.2f} out from the body face, LookVector "
                                       f"away from the body.").strip()


# ------------------------------------------------------------------ shared pieces
def bays(W, step=8):
    """Window centres: one per `step` of width, centred in each module."""
    return [-W / 2 + step / 2 + step * k for k in range(int(W // step))]


def dh_window(k, c, sill, head, w, frame="Frame"):
    """1-over-1 double-hung window in an opening c +- w/2, sill..head, set back to the wall plane."""
    x0, x1 = c - w / 2, c + w / 2
    k.ring(frame, x0, x1, sill, head, 0.3, 0.3, 0.25, 0.3, -0.22, 0.0)
    ix0, ix1, iz0, iz1 = x0 + 0.3, x1 - 0.3, sill + 0.25, head - 0.3
    mid = (iz0 + iz1) / 2
    k.ring(frame, ix0 - 0.03, ix1 + 0.03, iz0 - 0.02, mid + 0.1, 0.24, 0.24, 0.34, 0.16, -0.3, -0.14)
    k.ring(frame, ix0 - 0.03, ix1 + 0.03, mid - 0.08, iz1 + 0.02, 0.24, 0.24, 0.16, 0.24, -0.2, -0.04)
    k.box("Glass", (ix0 - 0.08, -0.17, iz0 - 0.05), (ix1 + 0.08, -0.13, iz1 + 0.05), bev=0)


def awning(k, x0, x1, ztop, proj, drop, yw, wings=True):
    """Shed awning: fabric from the mount (yw, ztop) sloping out to y = -proj, valance `0.7` deep, optional
    triangular side wings, a front bar and struts back to the wall."""
    zf = ztop - drop
    t = 0.05
    pts = [(yw, ztop), (-proj, zf), (-proj, zf - 0.75), (-proj + t, zf - 0.75), (-proj + t, zf - 0.03),
           (yw, ztop - 0.07)]
    k.prism("Awning", pts, x0, x1)
    if wings:
        tri = [(yw, ztop - 0.04), (-proj + t, zf - 0.02), (yw, zf - 0.02)]
        k.prism("Awning", tri, x0, x0 + t)
        k.prism("Awning", tri, x1 - t, x1)
    k.tube("Metal", (x0 + 0.02, -proj + 0.09, zf - 0.08), (x1 - 0.02, -proj + 0.09, zf - 0.08), 0.06, seg=8)
    n = max(2, int(round((x1 - x0) / 7)) + 1)
    for i in range(n):
        x = x0 + 0.25 + (x1 - x0 - 0.5) * i / (n - 1)
        za = ztop - 0.75
        k.tube("Metal", (x, yw + 0.02, za), (x, -proj + 0.12, zf - 0.08), 0.045, seg=6)
        k.box("Metal", (x - 0.13, yw - 0.08, za - 0.22), (x + 0.13, yw + 0.12, za + 0.22), bev=0.02)
    k.nocollide.add("Awning")


# ------------------------------------------------------------------ BrickRed
def brickred_upper(k, W):
    WF = -0.6
    holes = []
    for c in bays(W):
        holes.append((c - 2.25, c + 2.25, 3.75, 11.75))
    k.slab("Wall", -W / 2, W / 2, 0, H, WF, holes)
    for c in bays(W):
        dh_window(k, c, 3.75, 11.75, 4.5)
        k.box("Trim", (c - 2.7, WF - 0.32, 3.38), (c + 2.7, -0.1, 3.8), bev=0.05)          # sill
        k.box("Trim", (c - 2.85, WF - 0.12, 11.68), (c + 2.85, WF + 0.25, 12.9), bev=0.05)  # lintel
        k.box("Trim", (c - 0.42, WF - 0.22, 11.58), (c + 0.42, WF + 0.2, 13.05), bev=0.05)  # keystone
    # soldier course band below the next floor: a flat raised brick course, edge to edge
    k.prism("Wall", [(WF + 0.1, 13.55), (WF - 0.06, 13.55), (WF - 0.09, 13.58), (WF - 0.09, 14.42),
                     (WF - 0.06, 14.45), (WF + 0.1, 14.45)])


def storefront_bay(k, x0, x1, sf, zb, zh, ztr, nmax=6.0, jamb_l=True, jamb_r=True):
    """Shop window bay x0..x1 in the storefront plane sf (frame front), sill zb, head zh, transom bar at ztr."""
    fy0, fy1 = sf, sf + 0.42
    k.box("Frame", (x0, fy0, zb), (x1, fy1, zb + 0.3), bev=0.03)                  # sill rail
    k.box("Frame", (x0, fy0, zh - 0.38), (x1, fy1, zh), bev=0.03)                 # head rail
    k.box("Frame", (x0, fy0 + 0.02, ztr), (x1, fy1, ztr + 0.28), bev=0.03)        # transom bar
    n = max(1, int(math.ceil((x1 - x0) / nmax)))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        if (i == 0 and not jamb_l) or (i == n and not jamb_r):
            continue
        w = 0.3 if i in (0, n) else 0.22
        xa = x if i == 0 else (x - w if i == n else x - w / 2)
        k.box("Frame", (xa, fy0, zb + 0.28), (xa + w, fy1, zh - 0.36), bev=0.03)
    k.box("Glass", (x0 + 0.05, sf + 0.16, zb + 0.2), (x1 - 0.05, sf + 0.22, zh - 0.2), bev=0)


def recessed_door(k, dx, sf, pf, wall_role, zt, door_w=3.5, back=-0.2):
    """Recessed shop entry centred on dx: returns, soffit, frame, door leaf with glass, pull, threshold."""
    rw = door_w / 2 + 0.75            # half recess width
    for s in (-1, 1):
        xa, xb = sorted((dx + s * rw, dx + s * (rw - 0.5)))
        k.box(wall_role, (xa, sf, 0), (xb, 0, zt), bev=0.04)                      # side return
    k.box("Frame", (dx - rw, sf, zt - 0.02), (dx + rw, 0, zt + 0.3), bev=0.03)    # recess soffit at the transom
    hw = door_w / 2
    for s in (-1, 1):
        xa, xb = sorted((dx + s * hw, dx + s * (hw + 0.28)))
        k.box("Frame", (xa, back - 0.25, 0), (xb, 0, zt), bev=0.03)               # door jamb
    k.box("Frame", (dx - hw - 0.25, back - 0.25, zt - 0.3), (dx + hw + 0.25, 0, zt + 0.02), bev=0.03)
    k.ring("Door", dx - hw - 0.03, dx + hw + 0.03, 0.06, zt - 0.32, 0.45, 0.45, 1.25, 0.5, back - 0.22, back + 0.02)
    k.box("Glass", (dx - hw + 0.4, back - 0.14, 1.25), (dx + hw - 0.4, back - 0.08, zt - 0.75), bev=0)
    k.tube("Metal", (dx + hw - 0.42, back - 0.45, 3.6), (dx + hw - 0.42, back - 0.45, 5.8), 0.06, seg=8)
    for z in (3.8, 5.6):
        k.tube("Metal", (dx + hw - 0.42, back - 0.47, z), (dx + hw - 0.42, back - 0.15, z), 0.04, seg=6)
    k.box("Trim", (dx - rw, pf, 0), (dx + rw, 0, 0.04), bev=0)                    # terrazzo threshold
    k.box("Glass", (dx - rw + 0.05, sf + 0.16, zt + 0.2), (dx + rw - 0.05, sf + 0.22, 10.6), bev=0)


def brick_ground(k, W, wall_tag, door=None, awn=False, tan=False):
    """Brick shopfront: half piers at the strip edges, brick bulkhead, storefront, recessed entry, sign band,
    storefront cornice. door = x of the entry centre or None."""
    PF, SF = -1.5, -1.3
    p = 1.5
    cx0, cx1 = -W / 2 + p, W / 2 - p
    ZT, ZH = 9.2, 10.95                     # transom bar, storefront head
    for s in (-1, 1):
        xa, xb = sorted((s * W / 2, s * (W / 2 - p)))
        xpa, xpb = sorted((s * W / 2, s * (W / 2 - p - 0.12)))
        k.box("Trim", (xpa, PF - 0.12, 0), (xpb, 0, 1.0), bev=0.05)                 # stone plinth
        k.box("Wall", (xa, PF, 0.95), (xb, 0, 13.0), bev=0.05)                      # brick pier
        k.box("Trim", (xpa, PF - 0.12, 12.9), (xpb, 0, 13.62), bev=0.05)            # pier cap
        if tan:
            for zb in (4.4, 8.1):
                k.box("Trim", (xpa, PF - 0.08, zb), (xpb, 0, zb + 0.55), bev=0.04)  # limestone bands
    # sign band: brick backing, recessed sign panel, stone rails
    k.box("Wall", (cx0 - 0.05, -1.0, ZH - 0.05), (cx1 + 0.05, 0, 13.6), bev=0.0)
    k.box("Sign", (cx0 + 0.4, -1.12, 11.4), (cx1 - 0.4, -0.95, 13.1), bev=0.04)
    k.box("Trim", (cx0 - 0.02, -1.22, ZH - 0.05), (cx1 + 0.02, -0.95, 11.32), bev=0.04)
    # storefront cornice / belt across the full strip
    k.prism("Trim", [(0, 13.55), (-1.62, 13.55), (-1.62, 13.95), (-1.8, 14.05), (-1.8, 14.22), (-2.0, 14.28),
                     (-2.0, 14.8), (-1.94, 15.0), (0, 15.0)])
    # storefront bays and entry
    segs = []
    if door is None:
        segs.append((cx0, cx1))
        rw = 0
    else:
        rw = 3.5 / 2 + 0.75
        segs += [(cx0, door - rw), (door + rw, cx1)]
    for xa, xb in segs:
        if xb - xa < 0.5:
            continue
        bulk = "Trim" if tan else "Wall"
        k.box(bulk, (xa, SF - 0.05, 0), (xb, 0, 1.85), bev=0.04)                    # bulkhead
        k.box("Trim", (xa, SF - 0.2, 1.8), (xb, -0.4, 2.08), bev=0.04)             # bulkhead cap
        storefront_bay(k, xa, xb, SF, 2.0, ZH, ZT)
    if door is not None:
        recessed_door(k, door, SF, PF, "Wall", ZT)
    if awn:
        awning(k, cx0, cx1, ZH + 0.25, 4.2, 2.35, -1.2)


def brickred_cornice(k, W):
    WF = -0.6
    k.prism("Wall", [(0, 0), (WF, 0), (WF, 1.05), (0, 1.05)])
    # dentil-like corbel blocks every 2 (centred in each 2-stud module so neighbours keep the rhythm)
    for i in range(int(W // 2)):
        x = -W / 2 + 1 + 2 * i
        k.box("Wall", (x - 0.45, WF - 0.22, 1.0), (x + 0.45, WF + 0.1, 1.55), bev=0.03, flat=[(1, 0.0)])
    k.prism("Wall", [(0, 1.5), (WF - 0.3, 1.5), (WF - 0.3, 1.82), (WF - 0.48, 1.82), (WF - 0.48, 2.15),
                     (WF - 0.4, 2.15), (WF - 0.4, 3.05), (0, 3.05)])
    k.prism("Trim", [(0, 3.0), (WF - 0.62, 3.0), (WF - 0.62, 3.08), (WF - 0.68, 3.08), (WF - 0.68, 3.36),
                     (WF - 0.6, 3.45), (-0.2, 3.58), (0, 3.58)])


# ------------------------------------------------------------------ BrickTan
TAN_PAIRS = {16: [0.0], 24: [-6.0, 6.0], 32: [-8.0, 8.0]}


def brickan_upper(k, W):
    WF = -0.6
    sill, head = 3.9, 11.4
    holes = [(c - 3.8, c + 3.8, sill, head) for c in TAN_PAIRS[W]]
    k.slab("Wall", -W / 2, W / 2, 0, H, WF, holes)
    # limestone belt course at the floor line
    k.prism("Trim", [(0, 0), (WF - 0.1, 0), (WF - 0.14, 0.04), (WF - 0.14, 0.56), (WF - 0.1, 0.6), (0, 0.6)])
    for zb in (1.55, 2.25, 12.85, 13.55):     # raised brick band courses below the sills and above the heads
        k.prism("Wall", [(WF + 0.1, zb), (WF - 0.05, zb), (WF - 0.07, zb + 0.02), (WF - 0.07, zb + 0.3),
                         (WF - 0.05, zb + 0.32), (WF + 0.1, zb + 0.32)])
    for c in TAN_PAIRS[W]:
        # limestone surround (laps 0.06 over the reveal), sill block, stone mullion
        k.ring("Trim", c - 4.5, c + 4.5, sill - 0.6, head + 0.75, 0.76, 0.76, 0.66, 0.81, WF - 0.12, WF + 0.04,
               bev=0.04)
        k.box("Trim", (c - 4.75, WF - 0.3, sill - 0.75), (c + 4.75, WF + 0.1, sill - 0.3), bev=0.05)
        k.box("Trim", (c - 0.5, WF - 0.1, sill - 0.05), (c + 0.5, 0, head + 0.05), bev=0.04)
        for s in (-1, 1):
            x0, x1 = sorted((c + s * 0.5, c + s * 3.8))
            k.ring("Frame", x0 - 0.02, x1 + 0.02, sill, head, 0.26, 0.26, 0.3, 0.3, -0.24, 0.0)
            zt = sill + 2.4
            k.box("Frame", (x0 + 0.2, -0.24, zt), (x1 - 0.2, -0.04, zt + 0.2), bev=0.03)   # hopper rail
            k.box("Glass", (x0 + 0.18, -0.15, sill + 0.2), (x1 - 0.18, -0.11, head - 0.2), bev=0)


def brickan_cornice(k, W):
    WF = -0.6
    k.prism("Wall", [(0, 0), (WF, 0), (WF, 1.1), (0, 1.1)])
    k.prism("Trim", [(0, 1.05), (WF - 0.12, 1.05), (WF - 0.12, 1.6), (WF - 0.3, 1.66), (WF - 0.3, 1.8),
                     (0, 1.8)])                                                    # frieze + bed mould
    for i in range(int(W // 2)):                                                   # modillions
        x = -W / 2 + 1 + 2 * i
        k.box("Trim", (x - 0.3, WF - 1.2, 1.7), (x + 0.3, WF - 0.25, 2.06), bev=0.03, flat=[(1, 0.0)])
    k.prism("Trim", [(0, 2.0), (WF - 1.25, 2.0), (WF - 1.25, 2.1), (WF - 1.32, 2.12), (WF - 1.32, 2.5),
                     (WF - 1.2, 2.62), (WF - 1.05, 2.66), (WF - 0.2, 2.72), (0, 2.72)])  # corona + cyma
    k.prism("Wall", [(0, 2.7), (WF + 0.05, 2.7), (WF + 0.05, 3.5), (0, 3.5)])
    k.prism("Trim", [(0, 3.45), (WF - 0.12, 3.45), (WF - 0.12, 3.7), (WF + 0.0, 3.8), (0, 3.82)])


# ------------------------------------------------------------------ Stucco
def casement(k, c, sill, head, w, ztr):
    x0, x1 = c - w / 2, c + w / 2
    k.ring("Frame", x0, x1, sill, head, 0.26, 0.26, 0.26, 0.26, -0.22, 0.0)
    ix0, ix1, iz0, iz1 = x0 + 0.26, x1 - 0.26, sill + 0.26, head - 0.26
    k.box("Frame", (ix0 - 0.02, -0.22, ztr), (ix1 + 0.02, -0.02, ztr + 0.22), bev=0.03)        # transom
    for s in (-1, 1):                                                                         # two leaves
        la, lb = sorted((c, c + s * (w / 2 - 0.24)))
        la, lb = la - (0.01 if s > 0 else -0.01), lb
        k.ring("Frame", la, lb, iz0 - 0.02, ztr + 0.02, 0.2, 0.2, 0.28, 0.2, -0.3, -0.1, bev=0)
        gx0, gx1 = la + 0.2, lb - 0.2
        for zz in (iz0 + (ztr - iz0) * f for f in (1 / 3, 2 / 3)):                             # glazing bars
            k.box("Frame", (gx0 - 0.02, -0.26, zz - 0.04), (gx1 + 0.02, -0.14, zz + 0.04), bev=0)
    k.box("Frame", (c - 0.05, -0.26, ztr + 0.2), (c + 0.05, -0.14, iz1 + 0.02), bev=0)        # transom bar
    k.box("Glass", (ix0 - 0.05, -0.19, iz0 - 0.05), (ix1 + 0.05, -0.15, iz1 + 0.05), bev=0)


def balconet(k, c, z0, w, yf, WF):
    """Juliet balcony rail across an opening, fixed to the jambs with brackets."""
    x0, x1 = c - w / 2, c + w / 2
    zt = z0 + 3.3
    for s in (x0, x1):
        k.box("Metal", (s - 0.07, yf - 0.07, z0), (s + 0.07, yf + 0.07, zt + 0.08), bev=0, flat=[(1, 0.0)])
        for z in (z0 + 0.3, zt - 0.2):
            k.box("Metal", (s - 0.05, yf, z - 0.05), (s + 0.05, WF + 0.05, z + 0.05), bev=0, flat=[(1, 0.0)])
    k.box("Metal", (x0, yf - 0.08, zt - 0.06), (x1, yf + 0.08, zt + 0.06), bev=0, flat=[(1, 0.0)])
    k.box("Metal", (x0, yf - 0.04, z0 + 0.3), (x1, yf + 0.04, z0 + 0.4), bev=0, flat=[(1, 0.0)])
    n = int((w - 0.2) / 0.5)
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        k.box("Metal", (x - 0.03, yf - 0.03, z0 + 0.35), (x + 0.03, yf + 0.03, zt - 0.02), bev=0, flat=[(1, 0.0)])
    k.nocollide.add("Metal")


def stucco_upper(k, W):
    WF = -0.5
    sill, head, w = 2.8, 11.6, 4.0
    holes = [(c - w / 2, c + w / 2, sill, head) for c in bays(W)]
    k.slab("Wall", -W / 2, W / 2, 0, H, WF, holes)
    k.prism("Trim", [(0, 0), (WF - 0.08, 0), (WF - 0.1, 0.03), (WF - 0.1, 0.42), (WF - 0.08, 0.45), (0, 0.45)])
    for c in bays(W):
        k.ring("Trim", c - w / 2 - 0.45, c + w / 2 + 0.45, sill - 0.35, head + 0.45, 0.5, 0.5, 0.4, 0.5,
               WF - 0.08, WF + 0.03, bev=0.03)
        k.box("Trim", (c - w / 2 - 0.65, WF - 0.22, head + 0.4), (c + w / 2 + 0.65, WF + 0.05, head + 0.85),
              bev=0.04)                                                               # head cap
        k.box("Trim", (c - w / 2 - 0.55, WF - 0.2, sill - 0.45), (c + w / 2 + 0.55, -0.15, sill + 0.03),
              bev=0.04)                                                               # sill
        casement(k, c, sill, head, w, 9.6)
        balconet(k, c, sill, w + 0.9, WF - 0.55, WF)


def stucco_ground(k, W, awn=False):
    WF = -0.5
    lay = {16: [("win", 0.0, 9.0)],
           24: [("win", -6.0, 7.0), ("door", 5.5, 4.2)],
           32: [("win", -9.5, 8.0), ("door", 0.0, 4.2), ("win", 9.5, 8.0)]}[W]
    zs, zh = 1.4, 10.6
    holes = []
    for kind, c, w in lay:
        holes.append((c - w / 2, c + w / 2, zs if kind == "win" else 0.0, zh))
    k.slab("Wall", -W / 2, W / 2, 0, H, WF, holes)
    # plinth (split around the door openings), string course at the top
    xs = [-W / 2]
    for kind, c, w in lay:
        if kind == "door":
            xs += [c - w / 2 - 0.25, c + w / 2 + 0.25]
    xs.append(W / 2)
    for xa, xb in zip(xs[0::2], xs[1::2]):
        k.box("Trim", (xa, WF - 0.14, 0), (xb, WF + 0.1, 1.0), bev=0.04)
    k.prism("Trim", [(0, 13.9), (WF - 0.12, 13.9), (WF - 0.3, 14.1), (WF - 0.3, 14.3), (WF - 0.5, 14.42),
                     (WF - 0.5, 14.75), (WF - 0.42, 15.0), (0, 15.0)])
    k.box("Sign", (-W / 2 + 2.0, WF - 0.14, 11.4), (W / 2 - 2.0, WF + 0.05, 13.3), bev=0.04)
    for x in bays(W, 8):                                                                # gooseneck sign lamps
        k.tube("Metal", (x, WF + 0.05, 13.55), (x, WF - 0.55, 13.95), 0.05, seg=6)
        k.tube("Metal", (x, WF - 0.55, 13.95), (x, WF - 0.95, 13.7), 0.05, seg=6)
        k.lathe("Metal", [(0, 13.72), (0.28, 13.4), (0.32, 13.36), (0, 13.42)], seg=10,
                M=Matrix.Translation((x, WF - 0.95, 0)))
    for kind, c, w in lay:
        x0, x1 = c - w / 2, c + w / 2
        k.box("Trim", (x0 - 0.35, WF - 0.12, zh - 0.05), (x1 + 0.35, WF + 0.05, zh + 0.5), bev=0.04)  # head band
        if kind == "win":
            k.ring("Frame", x0, x1, zs, zh, 0.3, 0.3, 0.3, 0.3, -0.26, 0.0)
            k.box("Frame", (x0 + 0.25, -0.3, zs + 0.25), (x1 - 0.25, -0.06, zs + 1.0), bev=0.03)  # low panel
            k.box("Frame", (x0 + 0.25, -0.26, 8.5), (x1 - 0.25, -0.06, 8.75), bev=0.03)           # transom
            n = int(round((w - 0.6) / 1.4))
            for i in range(1, n):
                x = x0 + 0.3 + (w - 0.6) * i / n
                k.box("Frame", (x - 0.06, -0.24, zs + 0.95), (x + 0.06, -0.08, zh - 0.25), bev=0)
            k.box("Frame", (x0 + 0.28, -0.22, 5.0), (x1 - 0.28, -0.1, 5.1), bev=0)
            k.box("Glass", (x0 + 0.2, -0.18, zs + 0.9), (x1 - 0.2, -0.14, zh - 0.2), bev=0)
            k.box("Trim", (x0 - 0.2, WF - 0.25, zs - 0.3), (x1 + 0.2, -0.2, zs + 0.03), bev=0.04)  # sill
        else:
            k.ring("Frame", x0, x1, 0.0, zh, 0.3, 0.3, 0.0001, 0.3, -0.26, 0.0)
            k.box("Frame", (x0 + 0.25, -0.26, 8.6), (x1 - 0.25, -0.06, 8.85), bev=0.03)
            k.box("Glass", (x0 + 0.2, -0.18, 8.8), (x1 - 0.2, -0.14, zh - 0.2), bev=0)
            dx0, dx1 = x0 + 0.3, x1 - 0.3
            k.ring("Door", dx0, dx1, 0.05, 8.62, 0.42, 0.42, 1.2, 0.45, -0.24, -0.04)
            k.box("Door", (dx0 + 0.3, -0.22, 4.2), (dx1 - 0.3, -0.06, 4.35), bev=0)
            k.box("Glass", (dx0 + 0.35, -0.16, 1.15), (dx1 - 0.35, -0.12, 8.22), bev=0)
            k.tube("Metal", (dx1 - 0.4, -0.5, 3.4), (dx1 - 0.4, -0.5, 5.4), 0.05, seg=8)
            for z in (3.6, 5.2):
                k.tube("Metal", (dx1 - 0.4, -0.52, z), (dx1 - 0.4, -0.2, z), 0.035, seg=6)
            k.box("Trim", (x0, WF - 0.3, 0), (x1, 0, 0.04), bev=0)                                  # threshold
        if awn and kind == "win":
            awning(k, x0 - 0.3, x1 + 0.3, zh + 0.45, 3.4, 1.9, WF - 0.12)


def stucco_cornice(k, W):
    WF = -0.5
    k.prism("Wall", [(0, 0), (WF, 0), (WF, 2.95), (0, 2.95)])
    k.prism("Trim", [(0, 0.0), (WF - 0.12, 0.0), (WF - 0.12, 0.35), (WF - 0.3, 0.45), (WF - 0.3, 0.6),
                     (WF - 0.55, 0.75), (WF - 0.75, 0.95), (WF - 0.95, 1.08), (WF - 1.15, 1.12), (WF - 1.15, 1.5),
                     (WF - 1.05, 1.6), (WF - 0.2, 1.68), (0, 1.68)])
    for i in range(int(W // 2)):                                                   # small console brackets
        x = -W / 2 + 1 + 2 * i
        k.prism_y("Trim", [(x - 0.2, 0.6), (x + 0.2, 0.6), (x + 0.2, 1.1), (x - 0.2, 1.1)], WF - 0.85, WF - 0.2)
    k.prism("Metal", [(0, 2.9), (WF - 0.18, 2.9), (WF - 0.18, 2.72), (WF - 0.12, 2.72), (WF - 0.12, 2.85),
                      (WF + 0.02, 2.85), (WF + 0.02, 2.9), (WF + 0.02, 3.05), (WF - 0.2, 3.05), (WF - 0.2, 3.08),
                      (0, 3.14)])


# ------------------------------------------------------------------ Precast
def precast_upper(k, W):
    PF = -0.9
    jf = [(1, 0.0)]                                   # precast: chamfer the strip ends too (panel joints)
    k.box("Wall", (-W / 2, PF, 0), (W / 2, 0, 4.0), bev=0.07, flat=jf)
    k.box("Wall", (-W / 2, PF, 11.0), (W / 2, 0, H), bev=0.07, flat=jf)
    k.box("Trim", (-W / 2, PF - 0.16, 3.62), (W / 2, -0.3, 4.12), bev=0.04, flat=jf)   # cast sill band
    ribbon(k, W, 4.0, 11.0)


def ribbon(k, W, z0, z1, door=None):
    """Ribbon window between z0 and z1: sill and head rails, mullions every 4 (halves at the strip edges)."""
    k.prism("Frame", [(0, z0 - 0.05), (-0.46, z0 - 0.05), (-0.46, z0 + 0.28), (0, z0 + 0.28)])
    k.prism("Frame", [(0, z1 - 0.28), (-0.46, z1 - 0.28), (-0.46, z1 + 0.05), (0, z1 + 0.05)])
    for i in range(int(W // 4) + 1):
        x = -W / 2 + 4 * i
        xa, xb = max(-W / 2, x - 0.16), min(W / 2, x + 0.16)
        k.box("Frame", (xa, -0.52, z0 + 0.25), (xb, 0, z1 - 0.25), bev=0.03)
    k.box("Glass", (-W / 2, -0.3, z0 + 0.2), (W / 2, -0.26, z1 - 0.2), bev=0)


def lobby_doors(k, x0, x1, ztop, sf, frame="Door"):
    """Pair of glass doors filling x0..x1 from 0 to ztop at the storefront plane sf (front)."""
    xm = (x0 + x1) / 2
    for a, b in ((x0, xm), (xm, x1)):
        k.ring(frame, a + 0.03, b - 0.03, 0.05, ztop - 0.03, 0.38, 0.38, 0.75, 0.38, sf, sf + 0.2)
        k.box("Glass", (a + 0.3, sf + 0.08, 0.7), (b - 0.3, sf + 0.13, ztop - 0.33), bev=0)
        hx = b - 0.22 if a == x0 else a + 0.22
        k.tube("Metal", (hx, sf - 0.25, 2.6), (hx, sf - 0.25, 6.6), 0.06, seg=8)
        for z in (2.9, 6.3):
            k.tube("Metal", (hx, sf - 0.27, z), (hx, sf + 0.05, z), 0.04, seg=6)


def canopy(k, x0, x1, z, proj, yw):
    k.box("Metal", (x0, -proj, z), (x1, yw + 0.05, z + 0.42), bev=0.05)
    for x in (x0 + 0.8, x1 - 0.8):
        k.tube("Metal", (x, -proj + 0.25, z + 0.35), (x, yw + 0.05, z + 3.0), 0.05, seg=6)
        k.box("Metal", (x - 0.15, yw - 0.06, z + 2.8), (x + 0.15, yw + 0.06, z + 3.2), bev=0.02)
    k.nocollide.add("Metal")


def precast_ground(k, W, door):
    PF = -0.9
    jf = [(1, 0.0)]
    for s in (-1, 1):
        xa, xb = sorted((s * W / 2, s * (W / 2 - 1.0)))
        k.box("Wall", (xa, PF, 0), (xb, 0, 11.05), bev=0.06)                    # half columns
        k.box("Trim", (xa if s < 0 else xa - 0.1, PF - 0.08, 0), (xb + 0.1 if s < 0 else xb, 0, 0.9), bev=0.04)
    k.box("Wall", (-W / 2, PF, 11.0), (W / 2, 0, H), bev=0.07, flat=jf)        # fascia band
    sw = min(W - 6, 20)
    k.box("Sign", (-sw / 2, PF - 0.14, 12.0), (sw / 2, PF + 0.05, 14.0), bev=0.04)
    cx0, cx1 = -W / 2 + 1.0, W / 2 - 1.0
    zh, zt = 11.0, 9.3
    k.box("Trim", (cx0, -0.62, 0), (cx1, 0, 0.5), bev=0.04)                       # granite kick base
    k.prism("Frame", [(0, 0.45), (-0.48, 0.45), (-0.48, 0.75), (0, 0.75)], cx0, cx1)
    k.prism("Frame", [(0, zh - 0.3), (-0.48, zh - 0.3), (-0.48, zh + 0.05), (0, zh + 0.05)], cx0, cx1)
    dx0 = dx1 = None
    if door:
        dx0, dx1 = -3.85, 3.85
    k.prism("Frame", [(0, zt), (-0.48, zt), (-0.48, zt + 0.3), (0, zt + 0.3)], cx0, cx1)
    for i in range(1, int(W // 4)):
        x = -W / 2 + 4 * i
        z0 = 0.7
        if door and abs(x) < 4.1:
            z0 = zt + 0.25
        k.box("Frame", (x - 0.17, -0.55, z0), (x + 0.17, 0, zh - 0.25), bev=0.03)
    for xa, xb in ((cx0, dx0), (dx1, cx1)) if door else ((cx0, cx1),):
        k.box("Glass", (xa, -0.3, 0.7), (xb, -0.26, zh - 0.25), bev=0)
    if door:
        k.box("Frame", (dx0 - 0.17, -0.55, 0.0), (dx0 + 0.15, 0, zt + 0.05), bev=0.03)
        k.box("Frame", (dx1 - 0.15, -0.55, 0.0), (dx1 + 0.17, 0, zt + 0.05), bev=0.03)
        k.box("Glass", (dx0, -0.3, zt + 0.25), (dx1, -0.26, zh - 0.25), bev=0)
        k.box("Trim", (dx0, -0.62, 0), (dx1, 0, 0.04), bev=0)
        k.box("Frame", (dx0, -0.42, 0.0), (dx1, -0.02, 0.05), bev=0)
        lobby_doors(k, dx0 + 0.15, dx1 - 0.15, zt, -0.4)
        canopy(k, -5.5, 5.5, zh, 3.4, PF)


def precast_cornice(k, W):
    PF = -0.9
    k.box("Wall", (-W / 2, PF, 0), (W / 2, 0, 3.2), bev=0.07, flat=[(1, 0.0)])
    k.prism("Metal", [(0, 3.12), (PF - 0.14, 3.12), (PF - 0.14, 2.86), (PF - 0.08, 2.86), (PF - 0.08, 3.06),
                      (PF + 0.1, 3.06), (PF + 0.1, 3.12), (PF + 0.1, 3.3), (PF - 0.16, 3.3), (PF - 0.16, 3.34),
                      (0, 3.42)])


# ------------------------------------------------------------------ Glass curtain wall
def cw_verticals(k, W, z0, z1, skip=()):
    for i in range(int(W // 4) + 1):
        x = -W / 2 + 4 * i
        if any(a <= x <= b for a, b in skip):
            continue
        prim = i % 2 == 0
        hw = 0.22 if prim else 0.13
        xa, xb = max(-W / 2, x - hw), min(W / 2, x + hw)
        k.box("Frame", (xa, -1.0 if prim else -0.56, z0), (xb, 0, z1), bev=0.03)


def glass_upper(k, W):
    k.prism("Frame", [(0, 0), (-0.6, 0), (-0.6, 0.25), (0, 0.25)])
    k.prism("Frame", [(0, 14.75), (-0.6, 14.75), (-0.6, 15.0), (0, 15.0)])
    k.prism("Frame", [(0, 10.4), (-0.6, 10.4), (-0.6, 10.85), (0, 10.85)])
    k.box("Glass", (-W / 2, -0.36, 0.2), (W / 2, -0.3, 10.45), bev=0)
    k.box("Wall", (-W / 2, -0.36, 10.8), (W / 2, 0, 14.8), bev=0)
    cw_verticals(k, W, 0, H)


def glass_ground(k, W, door):
    k.prism("Trim", [(0, 0), (-0.7, 0), (-0.7, 0.42), (-0.62, 0.5), (0, 0.5)])     # granite base
    k.prism("Frame", [(0, 0.45), (-0.6, 0.45), (-0.6, 0.7), (0, 0.7)])
    k.prism("Frame", [(0, 10.9), (-0.6, 10.9), (-0.6, 11.35), (0, 11.35)])
    k.prism("Frame", [(0, 14.75), (-0.6, 14.75), (-0.6, 15.0), (0, 15.0)])
    k.box("Wall", (-W / 2, -0.36, 11.3), (W / 2, 0, 14.8), bev=0)
    sw = min(W - 6, 20)
    k.box("Sign", (-sw / 2, -0.58, 11.95), (sw / 2, -0.3, 14.1), bev=0.04)
    zt = 9.3
    if door:
        dx0, dx1 = -3.9, 3.9
        k.box("Glass", (-W / 2, -0.36, 0.65), (dx0, -0.3, 10.95), bev=0)
        k.box("Glass", (dx1, -0.36, 0.65), (W / 2, -0.3, 10.95), bev=0)
        k.box("Glass", (dx0, -0.36, zt + 0.25), (dx1, -0.3, 10.95), bev=0)
        k.box("Frame", (dx0, -0.6, zt), (dx1, 0, zt + 0.3), bev=0.03)
        cw_verticals(k, W, 0.5, 11.0, skip=[(-0.5, 0.5)])
        k.box("Frame", (-0.22, -1.0, zt), (0.22, 0, 11.0), bev=0.03)
        k.box("Frame", (dx0, -0.4, 0.0), (dx1, 0, 0.06), bev=0)
        k.box("Trim", (dx0 + 0.1, -0.72, 0), (dx1 - 0.1, 0, 0.04), bev=0)
        lobby_doors(k, dx0 + 0.12, dx1 - 0.12, zt, -0.42)
        canopy(k, -5.5, 5.5, 11.35, 3.4, -0.36)
    else:
        k.box("Glass", (-W / 2, -0.36, 0.65), (W / 2, -0.3, 10.95), bev=0)
        cw_verticals(k, W, 0.5, 11.0)


def glass_cornice(k, W):
    k.box("Wall", (-W / 2, -0.36, 0), (W / 2, 0, 2.9), bev=0)
    cw_verticals(k, W, 0, 2.95)
    k.prism("Metal", [(0, 2.85), (-1.1, 2.85), (-1.1, 2.62), (-1.04, 2.62), (-1.04, 2.8), (-0.95, 2.8),
                      (-0.95, 3.1), (-1.12, 3.1), (-1.12, 3.14), (0, 3.22)])


# ------------------------------------------------------------------ styles table
STYLES = {
    "BrickRed": dict(
        up=dict(Wall="tf_brick_red", Trim="limestone", Frame="tf_sash_white", Glass="tf_glass_up"),
        gr=dict(Wall="tf_brick_red", Trim="limestone", Frame="tf_storefront_dk", Glass="tf_glass_shop",
                Door="tf_door_wood", Sign="tf_sign", Awning="tf_awning", Metal="tf_metal"),
        co=dict(Wall="tf_brick_red", Trim="limestone"),
        upper=brickred_upper, cornice=brickred_cornice,
        ground=lambda k, W: brick_ground(k, W, "red", door=None if W == 16 else 0.0, awn=W == 32)),
    "BrickTan": dict(
        up=dict(Wall="tf_brick_tan", Trim="limestone", Frame="tf_bronze", Glass="tf_glass_up"),
        gr=dict(Wall="tf_brick_tan", Trim="limestone", Frame="tf_bronze", Glass="tf_glass_shop",
                Door="tf_bronze", Sign="tf_sign", Awning="tf_awning", Metal="tf_metal"),
        co=dict(Wall="tf_brick_tan", Trim="limestone"),
        upper=brickan_upper, cornice=brickan_cornice,
        ground=lambda k, W: brick_ground(k, W, "tan", door={16: None, 24: 5.0, 32: -6.0}[W], awn=W == 32,
                                         tan=True)),
    "Stucco": dict(
        up=dict(Wall="tf_stucco", Trim="tf_stucco_trim", Frame="tf_casement", Glass="tf_glass_up",
                Metal="tf_metal"),
        gr=dict(Wall="tf_stucco", Trim="tf_stucco_trim", Frame="tf_casement", Glass="tf_glass_shop",
                Door="tf_casement", Sign="tf_sign", Awning="tf_awning", Metal="tf_metal"),
        co=dict(Wall="tf_stucco", Trim="tf_stucco_trim", Metal="tf_metal"),
        upper=stucco_upper, cornice=stucco_cornice,
        ground=lambda k, W: stucco_ground(k, W, awn=W == 32)),
    "Precast": dict(
        up=dict(Wall="tf_precast", Trim="tf_precast_dk", Frame="tf_alu", Glass="tf_glass_up"),
        gr=dict(Wall="tf_precast", Trim="tf_precast_dk", Frame="tf_alu", Glass="tf_glass_shop", Door="tf_alu",
                Sign="tf_sign", Metal="tf_metal"),
        co=dict(Wall="tf_precast", Metal="tf_metal"),
        upper=precast_upper, cornice=precast_cornice,
        ground=lambda k, W: precast_ground(k, W, door=W != 16)),
    "Glass": dict(
        up=dict(Wall="tf_spandrel", Frame="tf_mullion", Glass="tf_glass_up"),
        gr=dict(Wall="tf_spandrel", Trim="granite_dk", Frame="tf_mullion", Glass="tf_glass_shop",
                Door="tf_mullion", Sign="tf_sign", Metal="tf_metal"),
        co=dict(Wall="tf_spandrel", Frame="tf_mullion", Metal="tf_metal"),
        upper=glass_upper, cornice=glass_cornice,
        ground=lambda k, W: glass_ground(k, W, door=W != 16)),
}

ROLE_NOTE = ("Roles: _Wall (recolour per building), _Trim, _Frame, _Glass, _Door, _Sign (blank sign band, "
             "recolour / SurfaceGui), _Awning (recolour), _Metal.")


# ------------------------------------------------------------------ traffic signal and tree grate
def traffic_signal(lib):
    roles = dict(Pole="tf_galv", Metal="tf_galv", Head="tf_signal_blk", LampRed="tf_lamp_red",
                 LampAmber="tf_lamp_amber", LampGreen="tf_lamp_green", Sign="tf_streetsign",
                 SignFace="tf_sign_white", Base="concrete")
    with lib.asset("TownTrafficSignal", category=CAT, collision="Box") as a:
        k = K(a, 4, roles, seams=False)
        k.flat = []
        # concrete foundation collar + anchor-bolt base plate + transformer base
        k.lathe("Base", [(0, 0), (1.3, 0), (1.3, 0.25), (1.22, 0.33), (0, 0.33)], seg=16)
        k.box("Pole", (-0.85, -0.85, 0.3), (0.85, 0.85, 0.48), bev=0.05)
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.lathe("Pole", [(0, 0.45), (0.11, 0.45), (0.11, 0.62), (0.07, 0.68), (0, 0.68)], seg=6,
                        M=Matrix.Translation((sx * 0.62, sy * 0.62, 0)))
        k.box("Pole", (-0.62, -0.62, 0.45), (0.62, 0.62, 2.6), bev=0.06)
        k.lathe("Pole", [(0, 2.55), (0.5, 2.55), (0.5, 2.75), (0.36, 2.85), (0.34, 2.85), (0.3, 22.0),
                         (0.33, 22.05), (0.33, 22.25), (0.2, 22.45), (0, 22.5)], seg=16)
        k.nocollide.add("Metal")
        # mast arm toward -Y, rising slightly, with the clamp plate and a tapered end cap
        za = 18.0
        k.box("Metal", (-0.42, -0.42, za - 0.7), (0.42, -0.2, za + 0.7), bev=0.04)
        k.lathe("Metal", [(0, 0), (0.25, 0), (0.25, 0.25), (0.21, 0.4), (0.12, 21.8), (0.13, 21.9), (0, 22.0)],
                seg=12, M=Matrix.Translation((0, -0.3, za)) @ Matrix.Rotation(math.radians(87.0), 4, "X"))
        def arm_z(y):
            return za + (-0.3 - y) * math.tan(math.radians(3.0))
        # signal heads facing -X (toward traffic approaching along +X), hung under the arm
        for yh in (-11.0, -18.5):
            zt = arm_z(yh) - 0.22
            k.tube("Metal", (0, yh, zt + 0.35), (0, yh, zt - 0.55), 0.09, seg=8)
            k.box("Metal", (-0.22, yh - 0.22, zt - 0.1), (0.22, yh + 0.22, zt + 0.3), bev=0.03)
            ht, hb = zt - 0.5, zt - 0.5 - 5.4
            k.box("Head", (-0.6, yh - 0.85, hb), (0.6, yh + 0.85, ht), bev=0.08)
            k.box("Head", (-0.72, yh - 1.4, hb - 0.4), (-0.6, yh + 1.4, ht + 0.4), bev=0.03)      # backplate
            for i, role in enumerate(("LampRed", "LampAmber", "LampGreen")):
                zc = ht - 0.95 - i * 1.75
                k.lathe("Head", [(0.62, 0), (0.68, 0), (0.68, 0.95), (0.62, 0.95)], seg=14,
                        M=Matrix.Translation((-0.62, yh, zc)) @ Matrix.Rotation(-math.pi / 2, 4, "Y"))
                k.lathe(role, [(0, 0), (0.6, 0), (0.6, 0.06), (0.4, 0.14), (0, 0.17)], seg=14,
                        M=Matrix.Translation((-0.64, yh, zc)) @ Matrix.Rotation(-math.pi / 2, 4, "Y"))
            k.nocollide |= {"Head", "LampRed", "LampAmber", "LampGreen"}
        # street name sign on the arm (both faces), hung from two clamps
        ys0, ys1 = -3.2, -9.0
        zs = arm_z((ys0 + ys1) / 2) - 0.45
        for y in (ys0 - 0.6, ys1 + 0.6):
            k.box("Metal", (-0.07, y - 0.1, zs - 0.1), (0.07, y + 0.1, arm_z(y) + 0.05), bev=0.02)
        k.box("Sign", (-0.05, ys1, zs - 1.35), (0.05, ys0, zs), bev=0.02)
        k.nocollide |= {"Sign", "SignFace"}
        for s in (-1, 1):  # white border on both faces
            b2 = bmesh.new()
            y0, y1, z0, z1 = ys1 + 0.06, ys0 - 0.06, zs - 1.29, zs - 0.06
            for (ya, yb, za_, zb) in ((y0, y1, z0, z0 + 0.08), (y0, y1, z1 - 0.08, z1), (y0, y0 + 0.08, z0, z1),
                                      (y1 - 0.08, y1, z0, z1)):
                xs = sorted((s * 0.04, s * 0.065))
                vs = [b2.verts.new((x, y, z)) for z in (za_, zb) for y in (ya, yb) for x in xs]
                for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
                    b2.faces.new([vs[i] for i in q])
            bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
            k.put("SignFace", b2)
        k.done("US mast-arm traffic signal: galvanised pole 22.5 tall on a transformer base and concrete collar, "
               "22-long mast arm toward -Y (over the road in front) at 18, two 3-lamp heads with tunnel visors and "
               "backplates facing -X (toward traffic travelling +X; turn the model to suit), street-name sign "
               "(blank green plate with white border, both faces). Lamps are separate parts _LampRed, _LampAmber, "
               "_LampGreen (unlit lens colours; set Material Neon / brighter Color to light one). Only the pole "
               "and base collide; arm, heads and sign don't.")
        a.rec["notes"] = a.rec["notes"].split(" Mounting:")[0] + " Pivot = bottom centre of the pole base."


def tree_grate(lib):
    roles = dict(Metal="tf_iron", Soil="soil")
    with lib.asset("TownTreeGrate", category=CAT, collision="Box") as a:
        k = K(a, 5, roles, seams=False)
        k.flat = [(2, 0.0)]
        S, T = 2.5, 0.02
        k.box("Soil", (-S + 0.1, -S + 0.1, 0), (S - 0.1, S - 0.1, 0.008), bev=0)
        # square frame
        for lo, hi in (((-S, -S, 0), (S, -S + 0.3, T)), ((-S, S - 0.3, 0), (S, S, T)),
                       ((-S, -S + 0.25, 0), (-S + 0.3, S - 0.25, T)), ((S - 0.3, -S + 0.25, 0), (S, S - 0.25, T))):
            k.box("Metal", lo, hi, bev=0.012)
        # concentric rings (trunk opening r 0.95)
        for r0, r1 in ((0.95, 1.12), (1.62, 1.74), (2.12, 2.24)):
            k.lathe("Metal", [(r0, 0), (r1, 0), (r1, T), (r0, T)], seg=32)
        # radial bars from the inner ring to the frame
        n = 24
        for i in range(n):
            t = math.tau * i / n
            dx, dy = math.cos(t), math.sin(t)
            reach = (S - 0.28) / max(abs(dx), abs(dy))
            p0 = Vector((dx, dy, 0)) * 1.08
            p1 = Vector((dx, dy, 0)) * reach
            side = Vector((-dy, dx, 0)) * 0.045
            b2 = bmesh.new()
            vs = [b2.verts.new(p + sd + Vector((0, 0, z))) for z in (0, T - 0.002) for p in (p0, p1)
                  for sd in (-side, side)]
            for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
                b2.faces.new([vs[j] for j in q])
            bmesh.ops.recalc_face_normals(b2, faces=b2.faces[:])
            k.put("Metal", b2)
        k.done("Cast-iron tree grate 5 x 5, top at 0.02: lay it on the sidewalk (pivot = bottom centre) and stand "
               "the street tree in the 1.9 opening. _Metal = grate, _Soil = dark pit showing through the slots.")
        a.rec["notes"] = a.rec["notes"].split(" Mounting:")[0]


# ------------------------------------------------------------------ build
def main():
    lib = Library("kit_town_facades")
    for style, st in STYLES.items():
        for W in WIDTHS:
            for kind, key, fn, cont, budget in (("Ground", "gr", st["ground"], False, 4000),
                                                ("Upper", "up", st["upper"], style == "Glass", 2500),
                                                ("Cornice", "co", st["cornice"], False, 800)):
                name = f"TownFacade{style}{kind}{W}"
                with lib.asset(name, category=CAT, collision="Box") as a:
                    k = K(a, W, st[key], cont=cont)
                    fn(k, W)
                    tall = {"Ground": "15 (ground storey)", "Upper": "15 (one upper storey)",
                            "Cornice": "parapet + cornice on top of the last storey"}[kind]
                    k.done(f"{style} facade strip {W} wide x {tall}; back face on the body's wall plane, front -Y. "
                           f"Tiles edge to edge with any other {style} strip (16 / 24 / 32) and stacks every 15. "
                           + ROLE_NOTE)
    traffic_signal(lib)
    tree_grate(lib)
    lib.finish(gap=4.0)


main()
