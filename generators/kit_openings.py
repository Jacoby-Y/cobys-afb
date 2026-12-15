"""Shell kit part 2: units that fill the wall openings (kit/KIT_SPEC.md, ASSET_LIB.md 5).

Category "ShellOpenings". Matches the openings cut by kit_walls.py and the old Suburban House
(reference/suburban-house/HouseShell.py build_windows, build_doors, build_entry, slider).

Brief
- Seen from the yard (exterior side, -Y) and from inside rooms at arm's length (players wipe the glass from both
  sides). Style A, clean realistic: white painted trim (`trim`), real double-hung construction (two sashes on
  separate tracks, meeting rails overlapping, stops and parting bead), casings that lap 0.35+ onto each wall face
  so the cut edge of the wall never shows. Small chamfers (0.02-0.06) on every board.
- Built in OPENING space: x along the wall (opening centred on x = 0), y across the wall (wall line y = 0,
  exterior face y = -T/2, interior face +T/2), z up from the bottom of the opening (window sill / wall base).
  The library re-pivots each asset to its bbox bottom centre; every asset's notes give where the opening pivot
  is relative to the asset pivot.
- Sizes (KIT_SPEC): windows 4 / 6 / 8 wide x 7 tall in a 1.0 exterior wall (sill 3.0 above the wall base);
  interior door 6 x 9 in a 0.6 wall; front door 7 x 10 in a 1.0 wall; slider 12 x 9 in a 1.0 wall;
  garage-to-house door 6 x 9 in a 1.0 wall.
- Silhouettes: window = white box frame with a drip-capped head and a projecting sill, two sashes split by a
  meeting rail. Front door = navy panelled leaf with a row of three lites, brass handle set, framed by
  pilasters under an entablature and a low pediment. Slider = wide white frame, two tall glass panels on two
  tracks overlapping at the middle.
- Parts: `<Asset>_Frame` (jambs, head, sill, stops, sashes / fixed panel: one kept mesh, colliding);
  `<Asset>_trim` (casings, stools, aprons: merged, non-colliding); `<Asset>_CleanGlass[N]` (each pane,
  non-colliding); doors: `<Asset>_Leaf` (+ `_LeafKnob` / `_LeafHandle`, which move with it, non-colliding);
  slider: `<Asset>_SlidePanel` + `_SlideHandle` (non-colliding).
- Budget: <= 2,500 tris per unit, front door <= 3,500.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox, smooth_profile  # noqa: E402

CAT = "ShellOpenings"
TE, TI = 1.0, 0.6            # exterior / interior wall thickness
WIN_H = 7.0                  # window opening height
CE, CEt = 0.6, 0.14          # exterior casing width / proud
CI, CIt = 0.45, 0.12         # interior casing width / proud
FLOOR = 0.2                  # floor finish above the wall base


# ------------------------------------------------------------------ builder
class Unit:
    """Boxes in opening space. grp=None: loose part, merged per swatch (non-colliding unless collide=True).
    grp="Frame" / "Leaf"...: kept parts joined into one <Asset>_<grp> mesh."""

    def __init__(self, a):
        self.a = a
        self.groups = {}
        self.n = 0

    def _put(self, ob, grp, collide):
        ob["collide"] = bool(collide)
        if grp:
            self.groups.setdefault(grp, []).append(ob)
        return ob

    def _role(self, role, grp):
        self.n += 1
        if grp:
            return grp if grp not in self.groups else f"{grp}x{self.n}"
        return f"{role}{self.n}" if not role.startswith("Clean") else role

    def box(self, role, lo, hi, sw, bev=0.03, grp=None, collide=False, rot=(0, 0, 0)):
        ob = self.a.rbox(self._role(role, grp), lo, hi, sw, bev=bev, seg=1, keep=bool(grp), rot=rot)
        return self._put(ob, grp, collide)

    def lathe(self, role, prof, sw, loc, rot, grp=None, seg=12):
        ob = self.a.lathe(self._role(role, grp), prof, sw, seg=seg, loc=loc, rot=rot, keep=bool(grp))
        return self._put(ob, grp, False)

    def tube(self, role, p0, p1, r, sw, grp=None, seg=10, cap=0.6):
        ob = self.a.tube(self._role(role, grp), p0, p1, r, r, sw, seg=seg, cap_round=cap, keep=bool(grp))
        return self._put(ob, grp, False)

    def sweep(self, role, pts, r, sw, grp=None):
        ob = self.a.sweep(self._role(role, grp), pts, r, sw, res=4, keep=bool(grp))
        return self._put(ob, grp, False)

    def prism(self, role, pts, y0, y1, sw, bev=0.03, grp=None):
        """Polygon in the XZ plane, extruded from y0 to y1, chamfered."""
        bm = bmesh.new()
        f = [bm.verts.new((x, y0, z)) for x, z in pts]
        b = [bm.verts.new((x, y1, z)) for x, z in pts]
        bm.faces.new(f)
        bm.faces.new(b[::-1])
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((f[i], f[j], b[j], b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
        ob = self.a._finish(self._role(role, grp), bm, sw, keep=bool(grp))
        return self._put(ob, grp, False)

    def done(self, collide_groups=("Frame",)):
        for g, obs in self.groups.items():
            for o in obs:
                o["collide"] = g in collide_groups
            if len(obs) > 1:
                gone = {id(o) for o in obs[1:]}
                self.a.parts = [p for p in self.a.parts if id(p) not in gone]
                with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs,
                                               selected_objects=obs):
                    bpy.ops.object.join()
        bpy.context.view_layer.update()
        lo, hi = bbox(self.a.parts)
        # opening pivot (0, 0, 0) relative to the library pivot (bbox bottom centre)
        d = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
        self.offset = d
        return (f"Opening pivot (bottom centre of the opening, on the wall line) = asset pivot + Blender "
                f"({d.x:+.2f}, {d.y:+.2f}, {d.z:+.2f}) = Roblox model-local ({-d.x:+.2f}, {d.z:+.2f}, {d.y:+.2f}) "
                f"(local -Z = LookVector = exterior side).")


def knob_prof():
    return [(0, 0), (0.15, 0), (0.15, 0.03), (0.09, 0.06), (0.05, 0.09), (0.045, 0.16), (0.09, 0.2),
            (0.122, 0.26), (0.118, 0.31), (0.07, 0.35), (0, 0.36)]


def rose_prof(r=0.13, h=0.05):
    return [(0, 0), (r, 0), (r, h * 0.6), (r * 0.75, h), (0, h)]


TO_NY = (R(90), 0, 0)     # lathe +Z -> -Y
TO_PY = (R(-90), 0, 0)    # lathe +Z -> +Y


# ------------------------------------------------------------------ shared trim
def ext_window_head(u, x0, x1, H, h, drip=True):
    """Exterior head casing + drip cap above an opening (face y = -h)."""
    u.box("ExtHead", (x0 - CE, -h - CEt, H - 0.02), (x1 + CE, -h + 0.02, H + 0.6), "trim")
    if drip:
        u.box("ExtDrip", (x0 - CE - 0.12, -h - 0.3, H + 0.58), (x1 + CE + 0.12, -h + 0.02, H + 0.72), "trim",
              bev=0.04)


def int_casing(u, x0, x1, H, h, z0, sgn=1, plinth=True):
    """Interior-style casing on face y = sgn*h: legs, head with a cap band, optional plinth blocks."""
    yf = sgn * h
    ylo, yhi = (yf - 0.02, yf + CIt) if sgn > 0 else (yf - CIt, yf + 0.02)
    pl = 0.75 if plinth else 0
    for xa, xb in ((x0 - CI, x0 + 0.02), (x1 - 0.02, x1 + CI)):
        u.box("IntLeg", (xa, ylo, z0 + pl - 0.02), (xb, yhi, H), "trim")
        if plinth:
            py = (ylo, yhi + 0.05) if sgn > 0 else (ylo - 0.05, yhi)
            u.box("Plinth", (xa - 0.03, py[0], z0), (xb + 0.03, py[1], z0 + pl), "trim", bev=0.035)
    hy = (ylo, yhi + 0.02) if sgn > 0 else (ylo - 0.02, yhi)
    u.box("IntHead", (x0 - CI - 0.03, hy[0], H - 0.02), (x1 + CI + 0.03, hy[1], H + CI), "trim")
    cy = (ylo, yhi + 0.06) if sgn > 0 else (ylo - 0.06, yhi)
    u.box("IntCap", (x0 - CI - 0.09, cy[0], H + CI - 0.01), (x1 + CI + 0.09, cy[1], H + CI + 0.1), "trim", bev=0.03)


def hinges(u, x, y, zs, sw="brass"):
    for z in zs:
        u.tube("Hinge", (x, y, z), (x, y, z + 0.42), 0.045, sw, seg=8, cap=0)
        u.box("HingeLeaf", (x - 0.05, y - 0.012 if y < 0 else y - 0.002, z + 0.01),
              (x + 0.05, y + 0.002 if y < 0 else y + 0.012, z + 0.41), sw, bev=0)


# ------------------------------------------------------------------ windows
def sash(u, x0, x1, z0, z1, y0, y1, bottom, top, glass, gname, grid, cols, sw_glass, hbar=True):
    """One sash (stiles + rails) with its pane; grid adds muntins (cols x 2 lites)."""
    st = 0.22
    u.box("Stile", (x0, y0, z0), (x0 + st, y1, z1), "trim", bev=0.02, grp="Frame")
    u.box("Stile", (x1 - st, y0, z0), (x1, y1, z1), "trim", bev=0.02, grp="Frame")
    u.box("Rail", (x0 + st - 0.02, y0, z0), (x1 - st + 0.02, y1, z0 + bottom), "trim", bev=0.02, grp="Frame")
    u.box("Rail", (x0 + st - 0.02, y0, z1 - top), (x1 - st + 0.02, y1, z1), "trim", bev=0.02, grp="Frame")
    gx0, gx1, gz0, gz1 = x0 + st - 0.04, x1 - st + 0.04, z0 + bottom - 0.04, z1 - top + 0.04
    yc = (y0 + y1) / 2
    u.box(gname, (gx0, yc - 0.02, gz0), (gx1, yc + 0.02, gz1), sw_glass, bev=0.01)
    if grid:
        ix0, ix1, iz0, iz1 = x0 + st, x1 - st, z0 + bottom, z1 - top
        for k in range(1, cols):
            xm = ix0 + (ix1 - ix0) * k / cols
            u.box("Muntin", (xm - 0.045, yc - 0.06, iz0 - 0.02), (xm + 0.045, yc + 0.06, iz1 + 0.02), "trim",
                  bev=0.015, grp="Frame")
        zm = (iz0 + iz1) / 2
        if hbar:
            u.box("Muntin", (ix0 - 0.02, yc - 0.055, zm - 0.045), (ix1 + 0.02, yc + 0.055, zm + 0.045), "trim",
                  bev=0.015, grp="Frame")


def window(lib, name, W, kind="dh", grid=False, frosted=False, H=WIN_H, cols=None, sill_note="sill 3.0 above the wall base",
           counter=False):
    """counter=True: over-counter variant (short opening above a kitchen counter): no interior apron under the stool
    (the counter / backsplash is there), a small bed moulding under the stool instead. Same stool depth as the other
    windows, so the bbox (and the placement offset) is the same as every window."""
    T = TE
    h = T / 2
    x0, x1 = -W / 2, W / 2
    jw = 0.3
    gl = "frosted" if frosted else "glass"
    with lib.asset(name, category=CAT, collision="Box") as a:
        u = Unit(a)
        # --- frame: jambs, head, sill (inner part full height, outer part low so the sill nose runs in)
        u.box("Jamb", (x0, -h, 0), (x0 + jw, h, H), "trim", grp="Frame")
        u.box("Jamb", (x1 - jw, -h, 0), (x1, h, H), "trim", grp="Frame")
        u.box("Head", (x0 + jw - 0.02, -h, H - jw), (x1 - jw + 0.02, h, H), "trim", grp="Frame")
        u.box("Sill", (x0 + jw - 0.02, -0.3, 0), (x1 - jw + 0.02, h, 0.3), "trim", grp="Frame")
        cx0, cx1, cz0, cz1 = x0 + jw, x1 - jw, 0.3, H - jw
        # stops: exterior blind stop, parting bead (dh only), interior stop, on both jambs and the head
        stops = [(-0.29, -0.2), (0.2, 0.29)] + ([(-0.03, 0.03)] if kind == "dh" else [])
        for ya, yb in stops:
            u.box("Stop", (cx0 - 0.02, ya, cz0 - 0.02), (cx0 + 0.07, yb, cz1 + 0.02), "trim", bev=0.015, grp="Frame")
            u.box("Stop", (cx1 - 0.07, ya, cz0 - 0.02), (cx1 + 0.02, yb, cz1 + 0.02), "trim", bev=0.015, grp="Frame")
            u.box("Stop", (cx0 + 0.05, ya, cz1 - 0.07), (cx1 - 0.05, yb, cz1 + 0.02), "trim", bev=0.015, grp="Frame")
        cols = cols or max(2, int(W // 2))
        if kind == "dh":
            zm = (cz0 + cz1) / 2
            # upper sash on the outer track, lower sash on the inner track; meeting rails overlap in z
            sash(u, cx0 - 0.01, cx1 + 0.01, zm - 0.1, cz1 + 0.02, -0.19, -0.03, 0.2, 0.22, gl, "CleanGlass2",
                 grid, cols, gl)
            sash(u, cx0 - 0.01, cx1 + 0.01, cz0 - 0.02, zm + 0.1, 0.03, 0.19, 0.36, 0.2, gl, "CleanGlass1",
                 grid, cols, gl)
            # sash lock on the meeting rails, two lifts on the lower sash bottom rail (interior side)
            u.box("Lock", (-0.16, -0.1, zm + 0.1), (0.16, 0.2, zm + 0.16), "brass", bev=0.015)
            u.box("LockBase", (-0.1, 0.02, zm + 0.08), (0.1, 0.17, zm + 0.12), "brass", bev=0.01)
            for xl in (cx0 + 0.6, cx1 - 0.6):
                u.box("Lift", (xl - 0.13, 0.18, cz0 + 0.12), (xl + 0.13, 0.26, cz0 + 0.2), "brass", bev=0.015)
            panes = "CleanGlass1 = lower sash pane, CleanGlass2 = upper sash pane"
        else:
            # fixed picture sash in the middle of the frame (pane: CleanGlass)
            sash(u, cx0 - 0.01, cx1 + 0.01, cz0 - 0.02, cz1 + 0.02, -0.09, 0.09, 0.3, 0.26, gl, "CleanGlass",
                 grid, cols, gl, hbar=H > 5)
            panes = "CleanGlass = the fixed pane"
        # --- exterior: sill nose, apron under it, casing legs, head + drip cap
        u.box("SillNose", (x0 - CE - 0.15, -h - 0.42, -0.2), (x1 + CE + 0.15, -0.28, 0.12), "trim", bev=0.05)
        u.box("SillDrip", (x0 - CE - 0.1, -h - 0.4, -0.26), (x1 + CE + 0.1, -h - 0.3, -0.18), "trim", bev=0.02)
        u.box("ExtApron", (x0 - CE + 0.05, -h - 0.1, -0.7), (x1 + CE - 0.05, -h + 0.02, -0.18), "trim")
        for xa, xb in ((x0 - CE, x0 + 0.02), (x1 - 0.02, x1 + CE)):
            u.box("ExtLeg", (xa, -h - CEt, 0.1), (xb, -h + 0.02, H), "trim")
        ext_window_head(u, x0, x1, H, h)
        # --- interior: stool, apron, casing
        u.box("Stool", (x0 - CI - 0.12, h - 0.25, 0.1), (x1 + CI + 0.12, h + 0.42, 0.32), "trim",
              bev=0.05)
        if counter:   # small bed moulding under the stool nose instead of a full apron
            u.box("StoolBed", (x0 - CI + 0.03, h - 0.02, 0.0), (x1 + CI - 0.03, h + 0.1, 0.12), "trim", bev=0.02)
        else:
            u.box("IntApron", (x0 - CI + 0.03, h - 0.02, -0.5), (x1 + CI - 0.03, h + 0.1, 0.12), "trim")
        for xa, xb in ((x0 - CI, x0 + 0.02), (x1 - 0.02, x1 + CI)):
            u.box("IntLeg", (xa, h - 0.02, 0.3), (xb, h + CIt, H), "trim")
        u.box("IntHead", (x0 - CI - 0.03, h - 0.02, H - 0.02), (x1 + CI + 0.03, h + CIt + 0.02, H + CI), "trim")
        u.box("IntCap", (x0 - CI - 0.08, h - 0.02, H + CI - 0.01), (x1 + CI + 0.08, h + CIt + 0.06, H + CI + 0.09),
              "trim", bev=0.03)
        off = u.done()
        style = {"dh": "Double-hung", "pic": "Fixed picture"}[kind]
        a.rec["notes"] = (
            f"{style} window for a {W:g} x {H:g} opening in a {T:g} exterior wall ({sill_note})"
            f"{', muntin grid' if grid else ''}{', frosted glass (bathrooms)' if frosted else ''}. {panes}. "
            f"Frame (jambs, sill, head, stops, sashes) collides as a Box that fills the opening; casings, stool, "
            f"aprons and glass are non-colliding. Exterior = -Y. {off}")


def shutters(lib, name, W):
    H, h = WIN_H, TE / 2
    sw = {4: 1.9, 6: 2.6, 8: 3.2}[W]
    with lib.asset(name, category=CAT, collision="Box") as a:
        u = Unit(a)
        y0, y1 = -h - 0.17, -h + 0.02          # proud of the siding, embedded 0.02
        z0, z1 = 0.1, H
        zm = (z0 + z1) / 2 + 0.3
        for side in (-1, 1):
            xi = side * (W / 2 + CE + 0.08)
            xo = xi + side * sw
            xa, xb = min(xi, xo), max(xi, xo)
            st = 0.28
            u.box("Stile", (xa, y0, z0), (xa + st, y1, z1), "shutter", bev=0.025)
            u.box("Stile", (xb - st, y0, z0), (xb, y1, z1), "shutter", bev=0.025)
            for ra, rb in ((z0, z0 + 0.42), (zm - 0.17, zm + 0.17), (z1 - 0.36, z1)):
                u.box("Rail", (xa + st - 0.02, y0 + 0.01, ra), (xb - st + 0.02, y1 - 0.01, rb), "shutter", bev=0.025)
            # louvres: tilted slats between the stiles, upper and lower panels
            for la, lb in ((z0 + 0.42, zm - 0.17), (zm + 0.17, z1 - 0.36)):
                n = max(3, int(round((lb - la) / 0.22)))
                for k in range(n):
                    zz = la + (lb - la) * (k + 0.5) / n
                    u.box("Louvre", (xa + st - 0.02, (y0 + y1) / 2 - 0.11, zz - 0.016),
                          (xb - st + 0.02, (y0 + y1) / 2 + 0.11, zz + 0.016), "shutter", bev=0, rot=(R(-38), 0, 0))
            # shutter dog (holdback) at the outer bottom corner, two hinge straps at the inner stile
            xd = xo + side * 0.22
            u.lathe("DogRose", rose_prof(0.07, 0.04), "blk_metal", (xd, -h + 0.02, z0 + 0.9), TO_NY, seg=8)
            # S-shaped holdback: stem out of the rose, then a curl back toward the shutter edge
            u.tube("Dog", (xd, -h - 0.02, z0 + 0.9), (xd, -h - 0.13, z0 + 0.9), 0.024, "blk_metal", seg=6, cap=0)
            u.tube("Dog", (xd, -h - 0.13, z0 + 0.9), (xd - side * 0.1, -h - 0.13, z0 + 1.02), 0.024, "blk_metal",
                   seg=6, cap=0.5)
            u.tube("Dog", (xd - side * 0.1, -h - 0.13, z0 + 1.02), (xd - side * 0.03, -h - 0.13, z0 + 1.14), 0.024,
                   "blk_metal", seg=6, cap=0.5)
            for zh in (z0 + 0.7, z1 - 0.7):
                u.box("Strap", (min(xi - side * 0.06, xi + side * 0.55), y0 - 0.03, zh - 0.06),
                      (max(xi - side * 0.06, xi + side * 0.55), y0 + 0.01, zh + 0.06), "blk_metal", bev=0.01)
        off = u.done()
        a.rec["notes"] = (f"Pair of louvered black shutters for the {W:g} x {H:g} windows (WindowDH{W:g}*): place with "
                          f"the SAME opening pivot as the window (they sit just outside its 0.6 exterior casing, "
                          f"flat on the siding). Each shutter {sw:g} wide. Non-colliding decor. {off}")
        for ob in a.parts:
            ob["collide"] = False


# ------------------------------------------------------------------ doors
def door_frame(u, W, H, T, jt, stop_y=None, sill=None):
    h = T / 2
    x0, x1 = -W / 2, W / 2
    u.box("Jamb", (x0, -h, 0), (x0 + jt, h, H), "trim", grp="Frame")
    u.box("Jamb", (x1 - jt, -h, 0), (x1, h, H), "trim", grp="Frame")
    u.box("Head", (x0 + jt - 0.02, -h, H - jt), (x1 - jt + 0.02, h, H), "trim", grp="Frame")
    if stop_y:
        ya, yb = stop_y
        cx0, cx1 = x0 + jt, x1 - jt
        u.box("Stop", (cx0 - 0.02, ya, sill or 0), (cx0 + 0.08, yb, H - jt + 0.02), "trim", bev=0.02, grp="Frame")
        u.box("Stop", (cx1 - 0.08, ya, sill or 0), (cx1 + 0.02, yb, H - jt + 0.02), "trim", bev=0.02, grp="Frame")
        u.box("Stop", (cx0 + 0.06, ya, H - jt - 0.08), (cx1 - 0.06, yb, H - jt + 0.02), "trim", bev=0.02,
              grp="Frame")


def leaf_panels(u, lx0, lx1, ly0, ly1, rows, sw, mull=True, raised=True, st=0.55, top=None):
    """Stile-and-rail leaf: rows = [(z_rail_bottom, z_rail_top), ...] for each rail (bottom to top);
    panels fill the gaps between rails, split in two by a centre mullion when mull."""
    yc = (ly0 + ly1) / 2
    u.box("LStile", (lx0, ly0, rows[0][0]), (lx0 + st, ly1, top or rows[-1][1]), sw, bev=0.02, grp="Leaf")
    u.box("LStile", (lx1 - st, ly0, rows[0][0]), (lx1, ly1, top or rows[-1][1]), sw, bev=0.02, grp="Leaf")
    for za, zb in rows:
        u.box("LRail", (lx0 + st - 0.02, ly0, za), (lx1 - st + 0.02, ly1, zb), sw, bev=0.02, grp="Leaf")
    ix0, ix1 = lx0 + st, lx1 - st
    for (_, za), (zb, _) in zip(rows[:-1], rows[1:]):
        cols = [(ix0, ix1)]
        if mull:
            mw = 0.22
            u.box("LMull", (-mw, ly0, za - 0.02), (mw, ly1, zb + 0.02), sw, bev=0.02, grp="Leaf")
            cols = [(ix0, -mw), (mw, ix1)]
        for pa, pb in cols:
            u.box("LPanel", (pa - 0.02, yc - 0.035, za - 0.02), (pb + 0.02, yc + 0.035, zb + 0.02), sw, bev=0.01,
                  grp="Leaf")
            if raised:   # raised field with a chamfer, both faces
                t = (ly1 - ly0) / 2 - 0.025
                u.box("LField", (pa + 0.2, yc - t, za + 0.2), (pb - 0.2, yc + t, zb - 0.2), sw, bev=0.05,
                      grp="Leaf")


def interior_door(lib, name, style="shaker"):
    W, H, T = 6.0, 9.0, TI
    h, jt = T / 2, 0.15
    with lib.asset(name, category=CAT, collision="PreciseConvexDecomposition") as a:
        u = Unit(a)
        ly0, ly1 = -0.21, -0.03                  # leaf on the -Y side of the stops, swings toward -Y
        door_frame(u, W, H, T, jt, stop_y=(-0.03, 0.12))
        lx0, lx1 = -W / 2 + jt + 0.03, W / 2 - jt - 0.03
        lz0, lz1 = FLOOR + 0.04, H - jt - 0.03
        if style == "shaker":
            rows = [(lz0, lz0 + 1.0), (3.65, 4.35), (lz1 - 0.55, lz1)]
            leaf_panels(u, lx0, lx1, ly0, ly1, rows, "door_int", mull=False, raised=False)
        else:   # 6-panel: short top pair, tall middle pair, bottom pair
            rows = [(lz0, lz0 + 1.0), (3.65, 4.35), (6.75, 7.15), (lz1 - 0.55, lz1)]
            leaf_panels(u, lx0, lx1, ly0, ly1, rows, "door_int", mull=True, raised=True)
        # knob set on the -X (latch) side, both faces
        kx, kz = lx0 + 0.32, 3.95
        u.lathe("Knob", knob_prof(), "brass", (kx, ly0 + 0.01, kz), TO_NY, grp="LeafKnob")
        u.lathe("Knob", knob_prof(), "brass", (kx, ly1 - 0.01, kz), TO_PY, grp="LeafKnob")
        u.box("Latch", (lx0 - 0.01, ly0 + 0.04, kz - 0.12), (lx0 + 0.01, ly1 - 0.04, kz + 0.12), "brass", bev=0.005,
              grp="LeafKnob")
        hx = W / 2 - jt - 0.005
        hinges(u, hx, ly0 - 0.02, (0.9, 4.3, 7.7))
        int_casing(u, -W / 2, W / 2, H, h, 0.0, sgn=-1)
        int_casing(u, -W / 2, W / 2, H, h, 0.0, sgn=1)
        off = u.done()
        a.rec["notes"] = (
            f"Interior door unit ({'shaker 2-panel' if style == 'shaker' else '6-panel raised'}) for a 6 x 9 opening "
            f"in a 0.6 interior wall. Leaf = {name}_Leaf, closed in the frame; {name}_LeafKnob moves with it. Hinge "
            f"line (opening space): x = {hx + 0.0:.3f}, y = {ly0 - 0.02:.2f}, vertical; the leaf swings toward -Y "
            f"(rotate the unit 180 deg to swing the other way, mirror X for a left-hand door). Knob height 3.75 "
            f"above the floor finish. Frame (jambs, head, stops) collides; casings, leaf, knob, hinges do not. "
            f"Casings with plinth blocks cover the baseboard ends. {off}")


def cased_opening(lib, name):
    W, H, T = 6.0, 9.0, TI
    h = T / 2
    with lib.asset(name, category=CAT, collision="PreciseConvexDecomposition") as a:
        u = Unit(a)
        door_frame(u, W, H, T, 0.15)
        int_casing(u, -W / 2, W / 2, H, h, 0.0, sgn=-1)
        int_casing(u, -W / 2, W / 2, H, h, 0.0, sgn=1)
        off = u.done()
        a.rec["notes"] = (f"Cased opening (frame only, no leaf) for a 6 x 9 opening in a 0.6 interior wall: flat jambs "
                          f"and head (collide), casings with plinth blocks both sides (non-colliding). {off}")


def handleset(u, x, z, yf_ext, yf_int, grp):
    """Brass front-door handleset: exterior grip on a tall escutcheon + deadbolt, interior lever + thumb turn."""
    e0 = yf_ext
    u.box("Plate", (x - 0.13, e0 - 0.05, z - 0.55), (x + 0.13, e0 + 0.01, z + 0.95), "brass", bev=0.035, grp=grp)
    # grip: bar on two angled standoffs
    u.tube("Grip", (x, e0 - 0.27, z - 0.32), (x, e0 - 0.3, z + 0.62), 0.045, "brass", grp=grp, seg=8)
    u.tube("GripPost", (x, e0 - 0.01, z + 0.74), (x, e0 - 0.29, z + 0.6), 0.04, "brass", grp=grp, seg=8, cap=0)
    u.tube("GripPost", (x, e0 - 0.01, z - 0.42), (x, e0 - 0.27, z - 0.3), 0.04, "brass", grp=grp, seg=8, cap=0)
    u.box("Thumb", (x - 0.035, e0 - 0.2, z + 0.62), (x + 0.035, e0 - 0.03, z + 0.68), "brass", bev=0, grp=grp)
    for yy, rot in ((e0 + 0.01, TO_NY), (yf_int - 0.01, TO_PY)):
        u.lathe("Bolt", [(0, 0), (0.13, 0), (0.12, 0.04), (0.08, 0.06), (0.075, 0.17), (0, 0.17)], "brass", (x, yy, z + 1.35), rot, grp=grp, seg=10)
    u.box("Turn", (x - 0.03, yf_int + 0.16, z + 1.25), (x + 0.03, yf_int + 0.22, z + 1.45), "brass", bev=0, grp=grp)
    u.lathe("LeverRose", rose_prof(0.13, 0.05), "brass", (x, yf_int - 0.01, z + 0.1), TO_PY, grp=grp)
    u.tube("LeverNeck", (x, yf_int + 0.02, z + 0.1), (x, yf_int + 0.22, z + 0.1), 0.045, "brass", grp=grp, seg=8, cap=0)
    u.tube("Lever", (x - 0.02, yf_int + 0.22, z + 0.1), (x + 0.5, yf_int + 0.26, z + 0.08), 0.04, "brass", grp=grp, seg=8)


def front_door(lib, name, sidelights=False):
    Wd, H, T = 7.0, 10.0, TE
    W = 12.0 if sidelights else Wd
    h, jt = T / 2, 0.25
    x0, x1 = -W / 2, W / 2
    with lib.asset(name, category=CAT, collision="PreciseConvexDecomposition") as a:
        u = Unit(a)
        ly0, ly1 = -0.1, 0.15                     # leaf: exterior stops on its -Y side, swings in (+Y)
        stop = (-0.25, -0.1)
        sill = 0.3
        if sidelights:
            # outer jambs, head over all, two mullion posts (they are the door jambs), sidelight sills
            u.box("Jamb", (x0, -h, 0), (x0 + jt, h, H), "trim", grp="Frame")
            u.box("Jamb", (x1 - jt, -h, 0), (x1, h, H), "trim", grp="Frame")
            u.box("Head", (x0 + jt - 0.02, -h, H - jt), (x1 - jt + 0.02, h, H), "trim", grp="Frame")
            for s in (-1, 1):
                xa, xb = sorted((s * (Wd / 2 + 0.25), s * (Wd / 2 - jt)))
                u.box("Mullion", (xa, -h, 0), (xb, h, H - jt + 0.02), "trim", grp="Frame")
                sa, sb = sorted((s * (W / 2 - jt + 0.02), s * (Wd / 2 + 0.25 - 0.02)))
                # sidelight: sill, raised bottom panel, glass with two bars
                u.box("SlSill", (sa, -h, 0), (sb, h, sill), "trim", grp="Frame")
                u.box("SlPanel", (sa, -0.12, sill - 0.02), (sb, 0.12, 2.6), "trim", grp="Frame")
                u.box("SlField", (sa + 0.25, -0.17, 0.75), (sb - 0.25, 0.17, 2.3), "trim", bev=0.04, grp="Frame")
                u.box("SlRail", (sa, -0.14, 2.55), (sb, 0.14, 2.75), "trim", grp="Frame")
                u.box(f"CleanGlass{4 if s < 0 else 5}", (sa - 0.02, -0.02, 2.71), (sb + 0.02, 0.02, H - jt + 0.02),
                      "glass", bev=0.01)
                for zb in (5.0, 7.6):
                    u.box("SlBar", (sa - 0.02, -0.09, zb - 0.06), (sb + 0.02, 0.09, zb + 0.06), "trim", bev=0,
                          grp="Frame")
            dx0, dx1 = -Wd / 2 + jt, Wd / 2 - jt
            ya, yb = stop
            for xs in (dx0 - 0.02, dx1 - 0.08):
                u.box("Stop", (xs, ya, sill), (xs + 0.1, yb, H - jt + 0.02), "trim", bev=0.02, grp="Frame")
            u.box("Stop", (dx0 + 0.06, ya, H - jt - 0.08), (dx1 - 0.06, yb, H - jt + 0.02), "trim", bev=0.02,
                  grp="Frame")
        else:
            door_frame(u, Wd, H, T, jt, stop_y=stop, sill=sill)
        # threshold (hardwood, nosed out past the wall face)
        u.box("Threshold", (-Wd / 2 + jt - 0.02, -h - 0.14, 0), (Wd / 2 - jt + 0.02, h, sill), "oak", bev=0.05)
        # leaf: navy stile-and-rail door, 4 raised panels, 3 lites over a dentil shelf
        lx0, lx1 = -Wd / 2 + jt + 0.03, Wd / 2 - jt - 0.03
        lz0, lz1 = sill + 0.02, H - jt - 0.03
        st = 0.72
        rows = [(lz0, lz0 + 1.15), (4.15, 4.9), (6.95, 7.6)]
        leaf_panels(u, lx0, lx1, ly0, ly1, rows, "door_navy", mull=True, raised=True, st=st, top=lz1)
        u.box("LTop", (lx0 + st - 0.02, ly0, 9.0), (lx1 - st + 0.02, ly1, lz1), "door_navy", bev=0.02, grp="Leaf")
        ix0, ix1 = lx0 + st, lx1 - st
        lw = (ix1 - ix0 - 2 * 0.18) / 3
        yc = (ly0 + ly1) / 2
        for k in range(3):
            ga = ix0 + k * (lw + 0.18)
            u.box(f"CleanGlass{k + 1}", (ga - 0.03, yc - 0.02, 7.57), (ga + lw + 0.03, yc + 0.02, 9.03), "glass",
                  bev=0.01)
            if k:
                u.box("LMuntin", (ga - 0.18, ly0, 7.58), (ga, ly1, 9.02), "door_navy", bev=0.02, grp="Leaf")
            for gy0, gy1 in ((ly0 - 0.03, yc - 0.02),):   # glazing beads (exterior face)
                u.box("LBead", (ga - 0.01, gy0, 7.58), (ga + 0.07, gy1, 9.02), "door_navy", bev=0, grp="Leaf")
                u.box("LBead", (ga + lw - 0.07, gy0, 7.58), (ga + lw + 0.01, gy1, 9.02), "door_navy", bev=0,
                      grp="Leaf")
        # shelf on the exterior face under the lites
        u.box("LShelf", (ix0 - 0.1, ly0 - 0.13, 7.42), (ix1 + 0.1, ly0 + 0.01, 7.56), "door_navy", bev=0.03, grp="Leaf")
        # brass handleset on the -X (latch) side, kick plate on the exterior
        hx, hz = lx0 + 0.42, 4.3
        handleset(u, hx, hz, ly0, ly1, "LeafHandle")
        u.box("Kick", (lx0 + 0.12, ly0 - 0.035, lz0 + 0.12), (lx1 - 0.12, ly0 + 0.005, lz0 + 0.95), "brass",
              bev=0.015, grp="LeafHandle")
        hxl = Wd / 2 - jt - 0.005
        hinges(u, hxl, ly1 + 0.02, (1.2, 4.8, 8.4))
        # --- exterior: pilasters on plinths, entablature, pediment
        yo = -h
        for xa, xb in ((x0 - 0.8, x0 + 0.02), (x1 - 0.02, x1 + 0.8)):
            u.box("PilBase", (xa - 0.06, yo - 0.27, 0), (xb + 0.04, yo + 0.02, 0.95), "trim", bev=0.04)
            u.box("Pilaster", (xa, yo - 0.2, 0.9), (xb, yo + 0.02, H), "trim")
            for fx in (() if W > Wd else (0.25, 0.53)):    # two raised fillets read as fluting (not on the wide unit)
                u.box("Flute", (xa + fx - 0.05, yo - 0.24, 1.25), (xa + fx + 0.05, yo - 0.18, H - 0.45), "trim",
                      bev=0)
            u.box("PilCap", (xa - 0.06, yo - 0.27, H - 0.2), (xb + 0.06, yo + 0.02, H + 0.02), "trim", bev=0.035)
        bx = W / 2 + 0.95
        u.box("Frieze", (x0 - 0.86, yo - 0.2, H), (x1 + 0.86, yo + 0.02, H + 0.75), "trim")
        u.box("Crown", (x0 - 0.95, yo - 0.33, H + 0.68), (x1 + 0.95, yo + 0.02, H + 0.8), "trim", bev=0.03)
        u.box("Cornice", (-bx - 0.05, yo - 0.46, H + 0.78), (bx + 0.05, yo + 0.02, H + 0.98), "trim", bev=0.05)
        zc, rise = H + 0.96, (1.15 if not sidelights else 1.5)
        u.prism("Tympanum", [(-bx + 0.25, zc), (bx - 0.25, zc), (0, zc + rise - 0.12)], yo - 0.18, yo + 0.02, "trim")
        th = math.atan2(rise, bx)
        L = math.hypot(bx, rise) + 0.25
        for s in (-1, 1):
            cx, cz = s * bx / 2, zc + rise / 2 + 0.02
            u.box("Rake", (cx - L / 2, yo - 0.44, cz - 0.1), (cx + L / 2, yo + 0.02, cz + 0.1), "trim", bev=0.04,
                  rot=(0, s * th, 0))
        # --- interior casing
        int_casing(u, x0, x1, H, h, 0.0, sgn=1)
        off = u.done()
        lites = "CleanGlass1-3 = the three lites in the leaf (move with the leaf)"
        if sidelights:
            lites += "; CleanGlass4 / CleanGlass5 = left / right sidelights"
        a.rec["notes"] = (
            f"Front door unit for a {W:g} x {H:g} opening in a 1.0 exterior wall"
            f"{' (door 7 wide between two 2.25 sidelights; needs a 12 x 10 wall opening)' if sidelights else ''}. "
            f"Navy leaf {name}_Leaf closed in the frame, {name}_LeafHandle (brass handleset + kick plate) moves with "
            f"it; {lites}. Hinge line (opening space): x = {hxl:.3f}, y = {ly1 + 0.02:.2f}, vertical; the leaf "
            f"swings in (+Y). Exterior: pilasters, entablature and a low pediment (top {zc + rise + 0.1:.2f} above "
            f"the base). Frame collides (PreciseConvexDecomposition); casings, leaf, glass do not. Oak threshold "
            f"0.3 tall (interior floor finish 0.2). {off}")


def slider(lib, name):
    W, H, T = 12.0, 9.0, TE
    h, jt = T / 2, 0.35
    x0, x1 = -W / 2, W / 2
    with lib.asset(name, category=CAT, collision="PreciseConvexDecomposition") as a:
        u = Unit(a)
        u.box("Jamb", (x0, -h, 0), (x0 + jt, h, H), "trim", grp="Frame")
        u.box("Jamb", (x1 - jt, -h, 0), (x1, h, H), "trim", grp="Frame")
        u.box("Head", (x0 + jt - 0.02, -h, H - 0.3), (x1 - jt + 0.02, h, H), "trim", grp="Frame")
        u.box("Sill", (x0 + jt - 0.02, -h, 0), (x1 - jt + 0.02, h, 0.35), "trim", grp="Frame")
        u.box("SillNose", (x0 - 0.1, -h - 0.32, 0), (x1 + 0.1, -h + 0.05, 0.3), "trim", bev=0.05)
        # two tracks on the sill and two head channels (steel)
        for yt in (-0.15, 0.15):
            u.box("Track", (x0 + jt - 0.02, yt - 0.025, 0.33), (x1 - jt + 0.02, yt + 0.025, 0.46), "steel_dk",
                  bev=0.01)
        for yt in (-0.29, -0.01, 0.29):
            ya, yb = (yt - 0.02, yt + 0.02) if abs(yt) > 0.1 else (-0.02, 0.02)
            u.box("Channel", (x0 + jt - 0.02, ya, H - 0.42), (x1 - jt + 0.02, yb, H - 0.28), "steel_dk", bev=0.005)
        pz0, pz1 = 0.44, H - 0.3 + 0.02

        def panel(xa, xb, ya, yb, grp, gname):
            st, tr, br = 0.4, 0.45, 0.5
            u.box("PStile", (xa, ya, pz0), (xa + st, yb, pz1), "trim", bev=0.025, grp=grp)
            u.box("PStile", (xb - st, ya, pz0), (xb, yb, pz1), "trim", bev=0.025, grp=grp)
            u.box("PRail", (xa + st - 0.02, ya, pz0), (xb - st + 0.02, yb, pz0 + br), "trim", bev=0.025, grp=grp)
            u.box("PRail", (xa + st - 0.02, ya, pz1 - tr), (xb - st + 0.02, yb, pz1), "trim", bev=0.025, grp=grp)
            yc = (ya + yb) / 2
            u.box(gname, (xa + st - 0.04, yc - 0.025, pz0 + br - 0.04), (xb - st + 0.04, yc + 0.025, pz1 - tr + 0.04),
                  "glass", bev=0.01)

        # fixed panel on the outer (exterior) track, sliding panel on the inner track; meeting stiles overlap 0.8
        panel(x0 + jt - 0.02, 0.4, -0.27, -0.03, "Frame", "CleanGlass1")
        panel(-0.4, x1 - jt + 0.02, 0.03, 0.27, "SlidePanel", "CleanGlass2")
        # handle on the sliding panel's jamb-side stile: interior pull + flush exterior pull + latch on the jamb
        hx = x1 - jt - 0.22
        u.box("Pull", (hx - 0.07, 0.25, 3.5), (hx + 0.07, 0.31, 4.95), "steel_dk", bev=0.02, grp="SlideHandle")
        u.box("Grip", (hx - 0.05, 0.3, 3.6), (hx + 0.05, 0.42, 4.85), "steel_dk", bev=0.03, grp="SlideHandle")
        u.box("ExtPull", (hx - 0.06, 0.0, 3.8), (hx + 0.06, 0.05, 4.6), "steel_dk", bev=0.015, grp="SlideHandle")
        u.box("Keeper", (x1 - jt - 0.03, 0.1, 4.0), (x1 - jt + 0.01, 0.24, 4.45), "steel_dk", bev=0.01)
        # exterior casing + drip cap, interior casing with plinths
        for xa, xb in ((x0 - CE, x0 + 0.02), (x1 - 0.02, x1 + CE)):
            u.box("ExtLeg", (xa, -h - CEt, 0), (xb, -h + 0.02, H), "trim")
        ext_window_head(u, x0, x1, H, h)
        int_casing(u, x0, x1, H, h, 0.0, sgn=1)
        off = u.done()
        a.rec["notes"] = (
            f"Sliding patio / balcony door for a 12 x 9 opening in a 1.0 exterior wall. Fixed panel (left, -X, on the "
            f"outer track; part of {name}_Frame, collides) + {name}_SlidePanel (right, inner track, closed; slides "
            f"toward -X by up to {W / 2 - jt - 0.4:.2f} to stack behind the fixed panel; non-colliding) "
            f"with {name}_SlideHandle moving with it. CleanGlass1 = fixed pane, CleanGlass2 = sliding pane. "
            f"Old house: patio left ajar 3.4, balcony fully open. {off}")


def exterior_door(lib, name):
    W, H, T = 6.0, 9.0, TE
    h, jt = T / 2, 0.2
    with lib.asset(name, category=CAT, collision="PreciseConvexDecomposition") as a:
        u = Unit(a)
        sill = 0.25
        ly0, ly1 = -0.1, 0.12
        door_frame(u, W, H, T, jt, stop_y=(-0.24, -0.1), sill=sill)
        u.box("Threshold", (-W / 2 + jt - 0.02, -h - 0.1, 0), (W / 2 - jt + 0.02, h, sill), "steel", bev=0.04)
        lx0, lx1 = -W / 2 + jt + 0.03, W / 2 - jt - 0.03
        # plain flush leaf (a slab with a slight edge chamfer)
        u.box("Slab", (lx0, ly0, sill + 0.02), (lx1, ly1, H - jt - 0.03), "door_int", bev=0.03, grp="Leaf")
        kx, kz = lx0 + 0.32, 3.95
        u.lathe("Knob", knob_prof(), "brass", (kx, ly0 + 0.01, kz), TO_NY, grp="LeafKnob")
        u.lathe("Knob", knob_prof(), "brass", (kx, ly1 - 0.01, kz), TO_PY, grp="LeafKnob")
        for yy, rot in ((ly0 + 0.01, TO_NY), (ly1 - 0.01, TO_PY)):
            u.lathe("Bolt", [(0, 0), (0.12, 0), (0.12, 0.03), (0.085, 0.06), (0.07, 0.08), (0.07, 0.14), (0, 0.14)],
                    "brass", (kx, yy, kz + 0.75), rot, grp="LeafKnob")
        hinges(u, W / 2 - jt - 0.005, ly1 + 0.02, (0.9, 4.3, 7.7))
        int_casing(u, -W / 2, W / 2, H, h, 0.0, sgn=-1)
        int_casing(u, -W / 2, W / 2, H, h, 0.0, sgn=1)
        off = u.done()
        a.rec["notes"] = (
            f"Garage-to-house door for a 6 x 9 opening in a 1.0 wall: plain flush leaf {name}_Leaf (closed) with "
            f"{name}_LeafKnob (knob + deadbolt both faces) moving with it; steel threshold {sill} tall. Hinge line "
            f"(opening space): x = {W / 2 - jt - 0.005:.3f}, y = {ly1 + 0.02:.2f}; swings toward +Y (the house side; "
            f"put +Y toward the mudroom). Casings with plinths both faces. Frame collides; casings and leaf do not. "
            f"The old house adds a concrete step on the garage side (not part of this unit). {off}")


if __name__ == "__main__":
    lib = Library("kit_openings")
    for W in (4, 6, 8):
        window(lib, f"WindowDH{W}", W)
        window(lib, f"WindowDH{W}Grid", W, grid=True)
    window(lib, "WindowDH4Frosted", 4, frosted=True)
    window(lib, "WindowDH6Frosted", 6, frosted=True)
    window(lib, "WindowPicture8", 8, kind="pic")
    window(lib, "WindowFixed5x4", 5, kind="pic", grid=True, H=4.0, cols=2,
           sill_note="small fixed garage window, 2-lite muntin; old house sill at world z 5, i.e. 4.4 above the 0.6 garage floor")
    for W in (4, 6, 8):
        shutters(lib, f"ShuttersW{W}", W)
    interior_door(lib, "DoorInteriorShaker", "shaker")
    interior_door(lib, "DoorInterior6Panel", "6panel")
    cased_opening(lib, "DoorCasedOpening6")
    front_door(lib, "DoorFront7")
    front_door(lib, "DoorFront7Sidelights", sidelights=True)
    slider(lib, "DoorSlider12")
    exterior_door(lib, "DoorExterior6")
    window(lib, "WindowOverCounter6", 6, H=5.6, counter=True,
           sill_note="over-counter kitchen window: sill 4.4 above the wall base (4.2 above the floor finish, 0.6 above "
                     "the 3.6 counter surface), head 10.0 like every other window; fits ExtWallWin6CounterG. "
                     "No interior apron (small bed moulding under the stool)")
    lib.finish()
