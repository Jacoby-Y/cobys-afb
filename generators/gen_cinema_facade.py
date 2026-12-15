"""Big Boy Movies (theater) facade: art-deco front pieces mounted on the brick front wall (ASSET_LIB.md 12).

Category "CinemaFacade". Sizes from the measured Studio theater (scratchpad theater_dims.md, Facade section).
1 unit = 1 stud, front = -Y, every piece is built with its BACK face on y = 0 (the wall face) and stands out toward
-Y. The library pivot is the bbox bottom centre, so each manifest note says how far the back face is behind the pivot.

Brief
- Seen from the car park / pavement (6-40 studs away) and up close while pressure washing the lower facade.
- Style A, clean realistic art deco: cream limestone (SmoothPlastic colour) laid in courses with real modelled
  joints (full-depth blocks over a darker recessed mortar core, joints 0.06), gold metal caps / bands / strips,
  black polished granite plinth, soft amber neon on the tower sunburst and star.
- Silhouette: a long cream wall band of blocks, punctuated by fluted pilasters with gold caps, a stepped cornice on
  top, a stepped ziggurat tower in the middle with ribs and a sunburst, a glass-and-gold entrance in the middle.
- Pieces (all assets start with Cinema):
  CinemaCladPanel8 / 16 (8 or 16 x 15.6 x 0.5)  limestone cladding, running-bond blocks 4 x 1.95; blocks = _CleanFace
  CinemaCladLintel 16 x 5.6 x 0.5                cladding over the entrance (3 courses), _CleanFace
  CinemaFacadePilaster 2.0 x 14.4 x 0.7          fluted shaft 1.6 x 0.5 (3 flutes 0.16), stepped base, gold cap
  CinemaFacadeCornice8 / 16 (x 1.0 x 1.6)        stepped cornice run with a 0.25 gold strip
  CinemaPlinth8 / 16 (x 1.2 x 0.8)               black granite plinth in 4-long slabs, _CleanFace
  CinemaTower 26 x 21.9 x 2.4                    ziggurat crown (tiers 26x12.8x2.4, 18x3.5x2.0, 10x2.5x1.6), 12 ribs,
                                                 gold bands, sunburst (gold core + 12 neon rays) and neon star topper
  CinemaEntranceDoors 16.6 x 10 x 1.7            static storefront: posts, mullion, head, transom + glass, threshold
  CinemaEntranceDoorLeaf 3.5 x 8 x 1.0           one glass leaf (gold frame, brass push bars + kick plates), placed x4
  CinemaBoxOfficeWindow 6 x 7.4 x 1.7            gold frame, glass with speaking grille + money slot, wood sill, sign
- Budget: panels <= 2,500 (repeated a handful of times), tower <= 4,000 (hero), the rest <= 2,500.
"""

import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402

CAT = "CinemaFacade"

PALETTE.update({
    "cin_lime": ("E4D9C2", 0.6, 0.0, "SmoothPlastic", 0),        # cream limestone
    "cin_lime_dk": ("D3C6AB", 0.65, 0.0, "SmoothPlastic", 0),    # limestone in shadowed recesses (flutes)
    "cin_joint": ("A89C84", 0.85, 0.0, "SmoothPlastic", 0),      # mortar joints
    "cin_gold": ("C9A13F", 0.3, 1.0, "SmoothPlastic", 0),        # deco gold metal
    "cin_granite": ("1C1D20", 0.2, 0.0, "SmoothPlastic", 0),     # black polished granite
    "cin_neon_amber": ("FFB765", 0.3, 0.0, "Neon", 0),
    "cin_neon_gold": ("FFD98C", 0.3, 0.0, "Neon", 0),
    "cin_sign": ("17191C", 0.35, 0.0, "SmoothPlastic", 0),       # sign plate (SurfaceGui target)
})
REFLECTANCE.update({"cin_gold": 0.15, "cin_granite": 0.08})

JOINT = 0.06        # mortar joint width
INSET = 0.08        # core recess behind the block faces


# ------------------------------------------------------------------ helpers
class Groups:
    """Kept parts collected per group name and joined into one <Asset>_<grp> mesh at the end."""

    def __init__(self, a):
        self.a = a
        self.g = {}
        self.n = 0

    def role(self, grp):
        self.n += 1
        return grp if grp not in self.g else f"{grp}x{self.n}"

    def add(self, grp, ob, collide=True):
        ob["collide"] = bool(collide)
        self.g.setdefault(grp, []).append(ob)
        return ob

    def box(self, grp, lo, hi, sw, bev=0.03, seg=1, collide=True, rot=(0, 0, 0), taper=None):
        return self.add(grp, self.a.rbox(self.role(grp), lo, hi, sw, bev=bev, seg=seg, keep=True, rot=rot,
                                         taper=taper), collide)

    def done(self):
        for grp, obs in self.g.items():
            if len(obs) > 1:
                gone = {id(o) for o in obs[1:]}
                self.a.parts = [p for p in self.a.parts if id(p) not in gone]
                with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs,
                                               selected_objects=obs):
                    bpy.ops.object.join()
            ob = obs[0]
            ob.name = ob.data.name = f"{self.a.name}_{grp}"


def prism(a, role, pts, axis, t0, t1, sw, bev=0.03, keep=False):
    """Polygon extruded and chamfered. axis "x": pts are (y, z), extruded x = t0..t1.
    axis "y": pts are (x, z), extruded y = t0..t1."""
    bm = bmesh.new()

    def P(p, t):
        return (t, p[0], p[1]) if axis == "x" else (p[0], t, p[1])
    f = [bm.verts.new(P(p, t0)) for p in pts]
    b = [bm.verts.new(P(p, t1)) for p in pts]
    bm.faces.new(f)
    bm.faces.new(b[::-1])
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((f[i], f[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    return a._finish(role, bm, sw, keep=keep)


def no_collide(a, *roles):
    for ob in a.parts:
        if not roles or any(ob.name == f"{a.name}_{r}" or ob.name.startswith(f"{a.name}_{r}x") for r in roles):
            ob["collide"] = False


def back_note(a, extra=""):
    """Note: where the back face (wall contact) is relative to the library pivot (bbox bottom centre)."""
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    d = (hi.y - lo.y) / 2
    a.rec["notes"] = (f"{extra} Mounting: the back face (flat, Blender y = 0) is {d:.2f} behind the pivot (pivot = "
                      f"bbox bottom centre; Roblox model-local back face at Z = {d:+.2f}, i.e. opposite the "
                      f"LookVector). To mount on a wall face, put the pivot {d:.2f} out from the wall, LookVector "
                      f"pointing away from the wall.").strip()


def courses(g, x0, x1, z0, z1, n, blen, y0, y1, grp="CleanFace", sw="cin_lime", start_half=False, bev=0.04):
    """Running-bond limestone blocks between x0..x1, z0..z1 in n courses (full depth y0..y1), joints JOINT wide.
    Even courses start with a full block, odd ones with a half block (or the other way round)."""
    h = (z1 - z0) / n
    j = JOINT / 2
    for c in range(n):
        za, zb = z0 + c * h + (j if c else 0), z0 + (c + 1) * h - (j if c < n - 1 else 0)
        off = blen / 2 if (c % 2 == 1) != start_half else 0.0
        xs = [x0]
        x = x0 + (off if off else blen)
        while x < x1 - 1e-6:
            xs.append(x)
            x += blen
        xs.append(x1)
        for k in range(len(xs) - 1):
            xa = xs[k] + (j if k else 0)
            xb = xs[k + 1] - (j if k < len(xs) - 2 else 0)
            if xb - xa < 0.2:
                continue
            g.box(grp, (xa, y0, za), (xb, y1, zb), sw, bev=bev)


# ------------------------------------------------------------------ cladding
def clad_panel(lib, name, W, H=15.6, D=0.5, n=8, lintel=False):
    with lib.asset(name, category=CAT, collision="Box") as a:
        g = Groups(a)
        # mortar core: recessed INSET behind the block faces, the joints show it
        a.rbox("Core", (-W / 2 + INSET, -D + INSET, INSET * 0.5), (W / 2 - INSET, -0.02, H - INSET * 0.5),
               "cin_joint", bev=0.0)
        courses(g, -W / 2, W / 2, 0, H, n, 4.0, -D, 0.0, start_half=lintel)
        g.done()
        if lintel:
            txt = (f"Limestone cladding {W:g} x {H:g} x {D:g} over the 16-wide entrance ({n} courses, running bond, "
                   f"modelled 0.06 joints). Sits on the wall lintel above CinemaEntranceDoors (bottom 10.0 above "
                   f"the slab top if the doors are placed on the slab).")
        else:
            txt = (f"Limestone cladding panel {W:g} x {H:g} x {D:g}: {n} courses of 4-long blocks in running bond "
                   f"(half blocks at alternate ends so panels butt into a continuous bond), modelled 0.06 joints "
                   f"over a darker mortar core. Panels sit on the slab; the plinth (CinemaPlinth*) stands in front "
                   f"of the lowest 1.2. Two CinemaCladPanel16 per side replace the measured 32.2 panels.")
        back_note(a, txt + f" {name}_CleanFace = every block (pressure wash). Collides (Box).")


# ------------------------------------------------------------------ pilaster
def pilaster(lib, name="CinemaFacadePilaster"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        g = Groups(a)
        H, D = 15.6, 0.5
        zp = 1.2                         # granite pedestal top (= plinth top)
        zb, zc = zp + 0.55, 15.0         # top of the limestone base, bottom of the cap
        fil = (1.6 - 3 * 0.16) / 4       # 4 fillets + 3 flutes of 0.16 = 1.6
        # recessed core the flutes show (shadowed limestone)
        a.rbox("Core", (-0.78, -D + 0.14, zb - 0.05), (0.78, -0.01, zc + 0.05), "cin_lime_dk", bev=0.02)
        # fillets, in 3 drums with fine joints
        drums = [zb, 6.2, 10.6, zc]
        for k in range(4):
            xa = -0.8 + k * (fil + 0.16)
            for d in range(3):
                za = drums[d] + (0.03 if d else 0)
                zt = drums[d + 1] - (0.03 if d < 2 else 0)
                g.box("CleanFace", (xa, -D, za), (xa + fil, -0.02, zt), "cin_lime", bev=0.035)
        # black granite pedestal breaking forward of the plinth (same 1.2 height and top wash), washable
        g.add("CleanBase", prism(a, g.role("CleanBase"), [(-0.02, 0.0), (-0.8, 0.0), (-0.8, 1.02), (-0.66, zp),
                                                          (-0.02, zp)], "x", -1.0, 1.0, "cin_granite", bev=0.03,
                                 keep=True))
        # stepped base (limestone, washable)
        g.box("CleanFace", (-0.95, -0.66, zp - 0.02), (0.95, -0.02, zp + 0.3), "cin_lime", bev=0.04)
        g.box("CleanFace", (-0.87, -0.6, zp + 0.28), (0.87, -0.02, zb + 0.02), "cin_lime", bev=0.04)
        # gold cap 2.0 x 0.6 x 0.7, two steps + three short deco fins
        a.rbox("CapLow", (-0.9, -0.6, zc - 0.02), (0.9, 0.0, zc + 0.25), "cin_gold", bev=0.04)
        a.rbox("CapTop", (-1.0, -0.7, zc + 0.23), (1.0, 0.0, H), "cin_gold", bev=0.05)
        for x in (-0.44, 0.0, 0.44):
            a.rbox(f"Fin{x}", (x - 0.07, -0.66, zc - 0.32), (x + 0.07, -0.55, zc + 0.02), "cin_gold", bev=0.025)
        g.done()
        back_note(a, "Fluted art-deco pilaster, 15.6 tall overall: black granite pedestal 2.0 x 1.2 x 0.8 (matches "
                     "the plinth height and top wash; it breaks forward of the plinth), stepped limestone base 1.9 x "
                     "0.55, shaft 1.6 x 0.5 with 3 flutes (0.16 wide, 13.2 long) = 14.4 above the plinth, gold "
                     "stepped cap 2.0 x 0.6 x 0.7 under the cornice. Mount with the back on the FACE of the cladding "
                     "(0.5 out from the brick), standing on the slab; the cap top then meets the cornice at 15.6. "
                     f"8 copies. {name}_CleanFace = shaft fillets + limestone base, {name}_CleanBase = granite "
                     "pedestal (both pressure wash). Collides (Box).")


# ------------------------------------------------------------------ cornice / plinth
def cornice(lib, name, L):
    with lib.asset(name, category=CAT, collision="Box") as a:
        prof = [(0.0, 0.0), (-0.9, 0.0), (-0.9, 0.3), (-1.18, 0.3), (-1.18, 0.55), (-1.6, 0.55),
                (-1.6, 0.92), (-1.52, 1.0), (0.0, 1.0)]
        prism(a, "Body", prof, "x", -L / 2, L / 2, "cin_lime", bev=0.035)
        # small dentil step under the corona
        prism(a, "Bed", [(-1.15, 0.5), (-1.32, 0.5), (-1.32, 0.57), (-1.15, 0.57)], "x", -L / 2 + 0.01,
              L / 2 - 0.01, "cin_lime", bev=0.015)
        # gold strip 0.25 tall on the middle step
        a.rbox("GoldStrip", (-L / 2, -1.25, 0.3), (L / 2, -1.12, 0.55), "cin_gold", bev=0.03)
        back_note(a, f"Stepped art-deco cornice run {L:g} long, 1.0 tall x 1.6 deep, gold strip 0.25 on the middle "
                     f"step. Sits on top of the cladding (15.6 above the slab); runs butt end to end (81.2 across "
                     f"the front: five 16s + an 8 cut / overlapped at the ends). Square ends. Collides (Box).")


def plinth(lib, name, L):
    with lib.asset(name, category=CAT, collision="Box") as a:
        g = Groups(a)
        a.rbox("Core", (-L / 2 + 0.05, -0.74, 0.01), (L / 2 - 0.05, -0.02, 1.14), "black", bev=0.0)
        prof = [(0.0, 0.0), (-0.8, 0.0), (-0.8, 1.02), (-0.66, 1.2), (0.0, 1.2)]
        nslab = max(1, int(round(L / 4)))
        s = L / nslab
        for k in range(nslab):
            xa = -L / 2 + k * s + (0.025 if k else 0)
            xb = -L / 2 + (k + 1) * s - (0.025 if k < nslab - 1 else 0)
            g.add("CleanFace", prism(a, g.role("CleanFace"), prof, "x", xa, xb, "cin_granite", bev=0.03, keep=True))
        g.done()
        back_note(a, f"Black polished granite plinth {L:g} long x 1.2 tall x 0.8 deep, 4-long slabs with fine "
                     f"joints and a sloped top wash. Stands on the slab in front of the cladding foot. "
                     f"{name}_CleanFace = the slabs (pressure wash). Collides (Box).")


# ------------------------------------------------------------------ tower
def star_pts(r_out, r_in, n=5, rot=math.pi / 2):
    pts = []
    for i in range(2 * n):
        r = r_out if i % 2 == 0 else r_in
        t = rot + math.pi * i / n
        pts.append((r * math.cos(t), r * math.sin(t)))
    return pts


def tower(lib, name="CinemaTower"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        g = Groups(a)
        tiers = [(26.0, 12.8, 2.4, 6, 6.5), (18.0, 3.5, 2.0, 2, 6.0), (10.0, 2.5, 1.6, 1, 5.0)]
        z = 0.0
        tops = []
        for k, (W, H, D, n, bl) in enumerate(tiers):
            a.rbox(f"Core{k}", (-W / 2 + INSET, -D + INSET, z + 0.02), (W / 2 - INSET, -0.02, z + H - 0.02),
                   "cin_joint", bev=0.0)
            courses(g, -W / 2, W / 2, z, z + H, n, bl, -D, 0.0, grp="Stone", start_half=(k == 1), bev=0.05)
            # gold band capping the tier (overhangs a touch)
            a.rbox(f"Band{k}", (-W / 2 - 0.12, -D - 0.12, z + H - 0.05), (W / 2 + 0.12, 0.0, z + H + 0.3),
                   "cin_gold", bev=0.05)
            tops.append((z, z + H + 0.3, W, D))
            z += H + 0.3
        # base band under tier 1
        a.rbox("BandBase", (-13.1, -2.5, 0.0), (13.1, 0.0, 0.3), "cin_gold", bev=0.05)
        # 12 vertical ribs on tier 1, six each side of the sunburst
        D1 = 2.4
        for s in (-1, 1):
            for i in range(6):
                x = s * (6.6 + i * 1.12)
                a.rbox(f"Rib{s}{i}", (x - 0.25, -D1 - 0.32, 0.65), (x + 0.25, -D1 + 0.03, 12.15), "cin_lime",
                       bev=0.07, taper=None)
                a.rbox(f"RibCap{s}{i}", (x - 0.3, -D1 - 0.38, 11.9), (x + 0.3, -D1 + 0.03, 12.3), "cin_gold",
                       bev=0.05)
        # tier 2 / 3: short gold pilaster strips at the ends
        for (z0, z1, W, D) in tops[1:]:
            for s in (-1, 1):
                x = s * (W / 2 - 0.7)
                a.rbox(f"Strip{z0}{s}", (x - 0.12, -D - 0.08, z0 + 0.3), (x + 0.12, -D + 0.03, z1 - 0.3),
                       "cin_gold", bev=0.03)
        # sunburst on tier 1: gold core disc (2.2 dia) + 12 neon rays 0.25 x 4.2
        cz, yf = 6.8, -D1
        core = [(0, 0), (1.1, 0), (1.1, 0.12), (1.0, 0.22), (0.55, 0.26), (0.5, 0.32), (0, 0.32)]
        a.lathe("SunCore", core, "cin_gold", seg=20, loc=(0, yf + 0.04, cz), rot=(R(90), 0, 0))
        a.lathe("SunBezel", [(0, 0), (1.32, 0), (1.32, 0.08), (1.22, 0.12), (0, 0.12)], "cin_gold", seg=20,
                loc=(0, yf + 0.04, cz), rot=(R(90), 0, 0))
        for i in range(12):
            t = math.tau * i / 12
            r0, r1 = 1.2, 1.2 + 4.2
            c, sn = math.cos(t), math.sin(t)
            uv = [(r0, -0.14), (r1 - 0.12, -0.06), (r1, 0.0), (r1 - 0.12, 0.06), (r0, 0.14)]
            pts = [(u * c - v * sn, cz + u * sn + v * c) for u, v in uv]
            ray = prism(a, g.role("SunburstNeon"), pts, "y", yf - 0.14, yf + 0.04, "cin_neon_amber", bev=0.0,
                        keep=True)
            g.add("SunburstNeon", ray, collide=False)
        # neon star topper on a gold stem: 5 spikes 2.4 long round a 1.4 core
        zt = z
        a.rbox("StemFoot", (-0.6, -1.0, zt - 0.05), (0.6, -0.02, zt + 0.25), "cin_gold", bev=0.05)
        sc = zt + 1.4 + 3.1 * 0.81
        a.tube("Stem", (0, -0.5, zt + 0.2), (0, -0.5, sc), 0.14, 0.11, "cin_gold", seg=12)
        back = star_pts(3.25, 1.05)
        g.add("StarNeon", prism(a, g.role("StarNeon"), [(x, z + sc) for x, z in star_pts(3.1, 0.92)], "y",
                                -0.72, -0.48, "cin_neon_gold", bev=0.04, keep=True), collide=False)
        prism(a, "StarBack", [(x, z + sc) for x, z in back], "y", -0.5, -0.32, "cin_gold", bev=0.03)
        a.lathe("StarCore", [(0, 0), (0.7, 0), (0.7, 0.08), (0.6, 0.16), (0, 0.18)], "cin_gold", seg=20,
                loc=(0, -0.7, sc), rot=(R(90), 0, 0))
        g.done()
        no_collide(a, "StarBack", "StarCore", "Stem")
        back_note(a, "Art-deco centre tower crown in one piece: tier 1 26 x 12.8 x 2.4 (limestone courses, 12 ribs "
                     "0.5 x 11.5 with gold caps, gold bands), tier 2 18 x 3.5 x 2.0, tier 3 10 x 2.5 x 1.6, a gold "
                     "sunburst core 2.2 dia with 12 neon rays 0.25 x 4.2 (CinemaTower_SunburstNeon, soft amber Neon) "
                     "and a star topper (gold core 1.4 + 5 spikes 2.4: CinemaTower_StarNeon, warm gold Neon) on a "
                     "stem. Bottom of tier 1 goes at 17.2 above the ground (on top of the cornice line); the back "
                     "face goes against the front wall line. Neon parts and the star do not collide; stone collides.")


# ------------------------------------------------------------------ entrance
LEAF_W, LEAF_H, LEAF_T = 3.5, 8.0, 0.35
HINGE_X = LEAF_W / 2 - 0.14     # leaf pivot-pin axis, inset from the hinge edge (+X)


def entrance_doors(lib, name="CinemaEntranceDoors"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        g = Groups(a)
        hd = 0.35          # frame half depth (frame y -0.35..0.35, leaf plane y = 0)
        thr = 0.12         # threshold height
        zl0 = thr + 0.03   # leaf bottom
        zh = zl0 + LEAF_H + 0.05
        # side posts, centre mullion, head, transom bars, top rail (gold storefront)
        for s in (-1, 1):
            xa, xb = sorted((s * 8.3, s * 7.85))
            g.box("Frame", (xa, -hd, 0.0), (xb, hd, 10.0), "cin_gold", bev=0.05)
            # door stops on the posts (leaves close against them)
            xs = sorted((s * 7.85, s * 7.8))
            g.box("Frame", (xs[0] - 0.01, 0.18, thr), (xs[1] + 0.01, 0.3, zh), "cin_gold", bev=0.015)
        g.box("Frame", (-0.45, -hd, thr - 0.02), (0.45, hd, zh + 0.02), "cin_gold", bev=0.05)
        g.box("Frame", (-7.87, -hd, zh), (7.87, hd, zh + 0.4), "cin_gold", bev=0.05)
        g.box("Frame", (-7.87, -hd, 9.75), (7.87, hd, 10.0), "cin_gold", bev=0.04)
        for x in (-4.15, 0.0, 4.15):
            g.box("Frame", (x - 0.12, -0.2, zh + 0.38), (x + 0.12, 0.2, 9.77), "cin_gold", bev=0.03)
        # deco detail: stepped fluting on the posts' faces
        for s in (-1, 1):
            for fx in (0.13, 0.32):
                x = s * (7.85 + fx)
                g.box("Frame", (x - 0.04, -hd - 0.04, 0.6), (x + 0.04, -hd + 0.02, 9.6), "cin_gold", bev=0.015)
        # transom glass (one pane behind the bars), both sides wiped
        g.box("CleanGlass", (-7.87, -0.03, zh + 0.35), (7.87, 0.03, 9.8), "glass", bev=0.0)
        # granite threshold 16.6 x 1.7 with a chamfered nose
        g.add("Threshold", prism(a, g.role("Threshold"), [(-1.0, 0.0), (0.7, 0.0), (0.7, thr), (-0.92, thr),
                                                          (-1.0, 0.05)], "x", -8.3, 8.3, "cin_granite", bev=0.02,
                                 keep=True))
        # floor pivot plates at each leaf's hinge pin
        g.done()
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        cy = (lo.y + hi.y) / 2
        leaves = []
        for k, (xc, rot, ang) in enumerate(((-5.98, 180, -90), (-2.32, 0, 90), (2.32, 180, -90), (5.98, 0, 90))):
            hx = xc + (HINGE_X if rot == 0 else -HINGE_X)
            leaves.append(f"L{k + 1}: leaf pivot at set pivot + Roblox local ({-xc:+.2f}, {zl0:.2f}, {-cy:+.2f}), "
                          f"leaf turned {rot} deg, hinge axis at set-local X {-hx:+.2f}, OpenAngle {ang:+d}")
        a.rec["notes"] = (
            "Static glass entrance set 16.6 wide x 10 tall for the 16-wide front opening: gold side posts (with "
            "fluting), centre mullion, head 16 x 0.4, transom with 3 bars over CinemaEntranceDoors_CleanGlass "
            "(transom glass, window wipe both sides), black granite threshold 16.6 x 1.7 (0.12 tall). The leaf "
            "plane is Blender y = 0 = the middle of the 0.7-deep frame; centre it in the 1.0 brick wall opening. "
            f"Pivot = bbox bottom centre (the threshold nose makes the bbox centre {-cy:.2f} in front of the leaf "
            "plane). Place 4 CinemaEntranceDoorLeaf (two pairs meeting in the middle of each 7.4 opening, hinges on "
            "the outer posts and the mullion), each as its own Door model (tag Door, Hinge part on the hinge axis, "
            "OpenAngle so they swing OUT to the street). Roblox model-local of this set (X = -Blender x): "
            + "; ".join(leaves) + ". Frame and threshold collide; glass collides.")


def door_leaf(lib, name="CinemaEntranceDoorLeaf"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        g = Groups(a)
        W, H, T = LEAF_W, LEAF_H, LEAF_T
        hx, ht = W / 2, T / 2
        st, tr, br = 0.25, 0.3, 0.8
        # gold frame: stiles, top rail, bottom rail
        for s in (-1, 1):
            xa, xb = sorted((s * hx, s * (hx - st)))
            g.box("Leaf", (xa, -ht, 0.0), (xb, ht, H), "cin_gold", bev=0.04)
        g.box("Leaf", (-hx + st - 0.02, -ht, H - tr), (hx - st + 0.02, ht, H), "cin_gold", bev=0.04)
        g.box("Leaf", (-hx + st - 0.02, -ht, 0.0), (hx - st + 0.02, ht, br), "cin_gold", bev=0.04)
        # glazing beads both faces
        gx0, gx1, gz0, gz1 = -hx + st, hx - st, br, H - tr
        for sy in (-1, 1):
            ya, yb = sorted((sy * 0.06, sy * 0.13))
            g.box("Leaf", (gx0 - 0.01, ya, gz0 - 0.01), (gx0 + 0.07, yb, gz1 + 0.01), "cin_gold", bev=0.015)
            g.box("Leaf", (gx1 - 0.07, ya, gz0 - 0.01), (gx1 + 0.01, yb, gz1 + 0.01), "cin_gold", bev=0.015)
            g.box("Leaf", (gx0, ya, gz0 - 0.01), (gx1, yb, gz0 + 0.07), "cin_gold", bev=0.015)
            g.box("Leaf", (gx0, ya, gz1 - 0.07), (gx1, yb, gz1 + 0.01), "cin_gold", bev=0.015)
        # pivot-pin caps (top and bottom, on the hinge stile) both faces
        for z in (0.35, H - 0.15):
            g.add("Leaf", a.tube(g.role("Leaf"), (HINGE_X, -ht - 0.03, z), (HINGE_X, ht + 0.03, z), 0.09, 0.09,
                                 "cin_gold", seg=12), True)
        # glass
        g.box("CleanGlass", (gx0 - 0.04, -0.03, gz0 - 0.04), (gx1 + 0.04, 0.03, gz1 + 0.04), "glass", bev=0.0)
        # brass push bar (2.8 long, both faces) on standoffs + kick plates 3.5 x 0.8 both faces
        zb = 3.6
        for sy in (-1, 1):
            yb = sy * 0.5
            g.add("LeafHandle", a.tube(g.role("LeafHandle"), (-1.4, yb, zb), (1.4, yb, zb), 0.065, 0.065, "brass",
                                       seg=12, cap_round=0.8), False)
            for x in (-1, 1):   # standoffs angle out from the stiles to the bar ends
                xs = x * (hx - st / 2)
                g.add("LeafHandle", a.tube(g.role("LeafHandle"), (xs, sy * (ht - 0.02), zb), (x * 1.32, yb, zb),
                                           0.05, 0.05, "brass", seg=10), False)
                g.add("LeafHandle", a.lathe(g.role("LeafHandle"), [(0, 0), (0.11, 0), (0.11, 0.03), (0.07, 0.05),
                                                                   (0, 0.05)], "brass", seg=12,
                                            loc=(xs, sy * (ht - 0.01), zb), rot=(R(-90 * sy), 0, 0)), False)
            ya, yb2 = sorted((sy * (ht - 0.01), sy * (ht + 0.03)))
            g.box("LeafHandle", (-hx + 0.03, ya, 0.03), (hx - 0.03, yb2, br - 0.03), "brass", bev=0.012,
                  collide=False)
        g.done()
        a.rec["notes"] = (
            f"One glass entrance door leaf {W:g} x {H:g} (gold frame 0.25 x {H:g} x 0.35, bottom rail 0.8, glass "
            f"{gx1 - gx0:.1f} x {gz1 - gz0:.1f}), brass push bar 2.8 long and kick plate 3.5 x 0.8 on BOTH faces, so "
            f"the leaf is identical turned 180 deg (that is how to get the other hand). Parts: {name}_Leaf (gold "
            f"frame + beads + pivot caps, collides), {name}_CleanGlass (glass, window wipe both sides, collides), "
            f"{name}_LeafHandle (push bars + kick plates, non-colliding). For the Door system (Systems/Doors.md): "
            f"put all three in a Model tagged Door with an invisible Hinge part (PrimaryPart) standing on the "
            f"pivot-pin axis: Blender x = {HINGE_X:+.2f}, y = 0 = Roblox model-local X = {-HINGE_X:+.2f}, Z = 0 "
            f"from the leaf pivot (bbox bottom centre), vertical, height {H:g}. Unturned (0 deg) the hinge is on "
            f"the right seen from the street side; OpenAngle +90 swings it out to the street. Turned 180 deg the "
            f"hinge is on the left; use OpenAngle -90. Leaf bottom sits 0.15 above the entrance set pivot (on the "
            f"threshold, 0.03 clearance). Positions for all 4 leaves: see CinemaEntranceDoors notes.")


# ------------------------------------------------------------------ box office window
def box_office(lib, name="CinemaBoxOfficeWindow"):
    with lib.asset(name, category=CAT, collision="Box") as a:
        g = Groups(a)
        D = 0.75
        gz0, gz1 = 0.42, 5.8         # glass bottom / top (5.4 tall incl. the slot strip)
        # gold frame: stiles, head panel behind the sign, bottom rail on the sill
        for s in (-1, 1):
            xa, xb = sorted((s * 3.0, s * 2.6))
            g.box("Frame", (xa, -D, 0.38), (xb, 0.0, 7.4), "cin_gold", bev=0.05)
            # deco stepped reeding on the stile faces
            x = s * 2.8
            g.box("Frame", (x - 0.05, -D - 0.04, 0.6), (x + 0.05, -D + 0.02, 5.6), "cin_gold", bev=0.02)
        g.box("Frame", (-2.62, -D, gz1 - 0.06), (2.62, 0.0, 7.4), "cin_gold", bev=0.05)
        # wooden sill 6 x 0.4 x 1.7 (back on the wall)
        a.rbox("Sill", (-3.0, -1.7, 0.0), (3.0, 0.0, 0.4), "walnut", bev=0.06, seg=2)
        # dark booth backing behind the glass (delete it if the window is set over a real opening)
        a.rbox("Backing", (-2.64, -0.14, 0.38), (2.64, -0.02, gz1), "panel_dk", bev=0.0)
        # glazing beads (front face)
        for xa, xb, za, zb in ((-2.62, -2.52, gz0, gz1), (2.52, 2.62, gz0, gz1), (-2.6, 2.6, gz1 - 0.1, gz1)):
            g.box("Frame", (xa, -0.5, za), (xb, -0.36, zb), "cin_gold", bev=0.015)
        # glass 5.2 wide with the money slot cut at the bottom middle (slot 1.3 wide x 0.3 tall)
        yg0, yg1 = -0.4, -0.34
        g.box("CleanGlass", (-2.62, yg0, 0.75), (2.62, yg1, gz1 - 0.02), "glass", bev=0.0)
        g.box("CleanGlass", (-2.62, yg0, gz0), (-0.65, yg1, 0.75), "glass", bev=0.0)
        g.box("CleanGlass", (0.65, yg0, gz0), (2.62, yg1, 0.75), "glass", bev=0.0)
        # money slot: gold U-trim round the slot and a dished brass deal tray through it
        g.box("Frame", (-0.72, -0.52, 0.4), (-0.62, -0.22, 0.8), "cin_gold", bev=0.02)
        g.box("Frame", (0.62, -0.52, 0.4), (0.72, -0.22, 0.8), "cin_gold", bev=0.02)
        g.box("Frame", (-0.72, -0.52, 0.72), (0.72, -0.22, 0.82), "cin_gold", bev=0.02)
        a.rbox("TrayRim", (-0.62, -1.15, 0.38), (0.62, 0.0, 0.45), "brass", bev=0.02)
        a.rbox("TrayLip", (-0.62, -1.18, 0.38), (0.62, -1.08, 0.52), "brass", bev=0.02)
        # speaking grille: gold ring through the glass with 5 slats
        gz = 3.5
        for sy, y in ((1, yg0 - 0.02), (-1, yg1 + 0.02)):
            a.lathe(f"GrilleRing{sy}", [(0.42, 0), (0.5, 0), (0.5, 0.05), (0.46, 0.08), (0.42, 0.08)], "cin_gold",
                    seg=24, loc=(0, y, gz), rot=(R(90 if sy > 0 else -90), 0, 0), closed=True)
        for k in range(5):
            dz = (k - 2) * 0.16
            w = math.sqrt(max(0.43 ** 2 - dz ** 2, 0.01))
            a.rbox(f"Slat{k}", (-w, yg0 - 0.05, gz + dz - 0.035), (w, yg1 + 0.05, gz + dz + 0.035), "cin_gold",
                   bev=0.015)
        # sign plate 5.6 x 1.6 on the head (flat dark face for a SurfaceGui), gold border
        a.rbox("SignBorder", (-2.85, -D - 0.06, 5.77), (2.85, -D + 0.02, 7.38), "cin_gold", bev=0.03)
        g.box("TextFace", (-2.75, -D - 0.1, 5.85), (2.75, -D - 0.04, 7.3), "cin_sign", bev=0.015)
        g.done()
        no_collide(a, "TextFace")
        back_note(a, "Outside box-office window: gold frame 6 x 7.4 x 0.75 with deco reeding, glass 5.2 x 5.4 "
                     "(CinemaBoxOfficeWindow_CleanGlass, window wipe both sides) with a round gold speaking grille "
                     "at 3.5 and a money slot (1.3 wide) over a brass deal tray at the bottom, walnut sill 6 x 0.4 x "
                     "1.7, sign plate 5.6 x 1.6 above (CinemaBoxOfficeWindow_TextFace: dark flat plate for a "
                     "SurfaceGui, e.g. 'TICKETS'; its front is the MeshPart's Back face given the importer's "
                     "180-degree part orientation, check in Studio). A dark booth backing "
                     "(CinemaBoxOfficeWindow_panel_dk) sits behind the glass: delete it if the window goes over a "
                     "real opening. Mount on the facade with the sill bottom at counter height (about 3.6 above the "
                     "slab). Frame, glass and sill collide; the sign face does not. 2 copies.")


# ------------------------------------------------------------------ main
if __name__ == "__main__":
    lib = Library("gen_cinema_facade")
    clad_panel(lib, "CinemaCladPanel16", 16.0)
    clad_panel(lib, "CinemaCladPanel8", 8.0)
    clad_panel(lib, "CinemaCladLintel", 16.0, H=5.6, n=3, lintel=True)
    pilaster(lib)
    cornice(lib, "CinemaFacadeCornice16", 16.0)
    cornice(lib, "CinemaFacadeCornice8", 8.0)
    plinth(lib, "CinemaPlinth16", 16.0)
    plinth(lib, "CinemaPlinth8", 8.0)
    tower(lib)
    entrance_doors(lib)
    door_leaf(lib)
    box_office(lib)
    lib.finish()
