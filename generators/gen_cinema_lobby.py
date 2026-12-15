"""Cinema lobby (Big Boy Movies): art-deco movie-palace lobby pieces (ASSET_LIB.md section 12).

Rebuilds of the one-off lobby meshes of the old Starlight Cinema map, remade in style A at the sizes measured in
Studio (theater lobby: 78 x 29 interior, ceiling 15.8, plaster lining 15 tall, picture rail at 11.2).
Look: limestone / cream plaster, brass (gold) trim, deep red velvet, walnut. Front = -Y, 1 unit = 1 stud.
Wall pieces use pivot="wall" (centre of the back face, back = +Y): their back is flat at y = 0 and they stand out
toward -Y.

Brief
- Seen from standing height (~5-stud avatar) across a 29-deep lobby; ceiling pieces are seen from 10-15 studs below.
- CinemaWainscotPanel 4.08 x 4.6 x 0.4: walnut skirting, stiles and rails, a raised-and-fielded centre panel
  (sloped field edges), a brass bead round the field and a stepped cap moulding on top. Repeats x30: lean.
- CinemaCornice4 / CinemaCornice8 (1.45 x 1.2) + CinemaCorniceCorner: stepped deco profile (three small steps,
  a brass band, a deep cove and a crown fascia) swept along the wall; the corner piece is the same profile mitred
  round an inside corner.
- CinemaPictureRail8: 0.18 x 0.12 brass rail with a rounded front, 8 long.
- CinemaWallPanel: 8 x 15 blue-grey plaster lining board, 0.2 thick, small chamfer.
- CinemaPilaster 2.5 x 15 x 1.09: stepped limestone plinth with a brass band, fluted shaft (5 flutes), brass
  necking band, three-step capital with a brass chevron fan. Silhouette: a tall fluted column flattened onto the wall,
  widening in steps at the top and bottom.
- CinemaPortal 11.4 x 12.85 x 0.7: three stepped limestone frames round an 8 x 8.4 doorway, a brass band (8.4 x 0.25)
  over the opening, a stepped ziggurat crown and a brass sunray fan; flat head panel for the "SCREEN" sign.
- CinemaCoffer 6 x 6 x 0.85: cream plaster beam frame stepping up twice into a recess, brass bead, a 3.2 x 3.2 dim
  warm Neon glow panel (kept separate as <Asset>_Glow). Repeats x48: lean, no Light object.
- CinemaChandelier 5.4 x 4.25 x 5.4: inverted wedding-cake of three frosted glass bands joined by brass step rings,
  frosted bowl and finial underneath, brass rod, hanger rods and ceiling canopy, glowing core holding one soft light.
- CinemaBanquette 6.54 dia x 1.75: round lobby settee: brass toe ring, walnut plinth, deep red seat ring with
  piping and tufting buttons (CleanCushion) and a channel-tufted back roll round the inside (CleanBack).
- CinemaBanquetteColumn 2.7 dia x ~3.9: fluted brass centre column with a brass planter bowl and soil (_Soil).
- CinemaBoxOfficeBackdrop 26.6 x 10.6 x 0.45: walnut board wall with reveals, brass perimeter frame, brass sunray
  inlay fanning from behind the counter, a showtimes board (_ArtFace) and a sign band (_TextFace).
- CinemaBoxOfficeBackdropS 18 x 10 x 0.45 (added 2026-12-14, Big Boy Movies v2, for the 21-wide box office wall):
  the same walnut / brass / sunray design scaled down: 8 boards, showtimes board 9.2 x 3.2 (_ArtFace), sign band
  12 x 1.0 (_TextFace), plus two small brass-framed "now showing" poster panels 2.1 x 3.05 (_PosterL / _PosterR) either side.
- CinemaSconce 1.3 x 1.55 x 0.35: brass back plate, frosted fan shade (dim warm Neon) with brass ribs, stepped
  brass cap 1.3 wide; one soft light (0.3).
- Budgets: decor <= 600 where small, furniture <= 2,500, banquette (upholstery) <= 6,000.

Pivot note: the library installer supports bottom-centre and wall pivots only. Ceiling pieces (coffer, chandelier)
keep the bottom-centre pivot; their top is the ceiling contact, so place them with pivot y = ceiling - height
(height in each asset's notes), as gen_lighting.py does.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402
from gen_bath import join_parts, no_collide  # noqa: E402

CAT = "CinemaLobby"

PALETTE.update({
    "cin_limestone": ("D8CCB2", 0.6, 0.0, "SmoothPlastic", 0),    # limestone / cream stone
    "cin_cream": ("E9DFC9", 0.7, 0.0, "SmoothPlastic", 0),        # cream ceiling plaster
    "cin_plaster_bg": ("8F9BA8", 0.8, 0.0, "SmoothPlastic", 0),   # blue-grey lining plaster
    "cin_red": ("7C1E25", 0.9, 0.0, "SmoothPlastic", 0),          # deep red velvet
    "cin_red_dk": ("561318", 0.9, 0.0, "SmoothPlastic", 0),       # piping, buttons
    "cin_glow": ("D9BC8A", 0.3, 0.0, "Neon", 0),                  # dim warm glow (darker colour = dimmer Neon)
    "cin_board": ("17181B", 0.5, 0.0, "SmoothPlastic", 0),        # showtimes board / sign ground
})


# ------------------------------------------------------------------ geometry helpers
def _bevel(bm, bev, seg):
    if bev > 0:
        edges = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=edges, offset=bev, offset_type="OFFSET", segments=seg, profile=0.5,
                        affect="EDGES", clamp_overlap=True)


def extrude(a, role, pts, axis, t0, t1, swatch, bev=0.0, seg=1, keep=False):
    """2D polygon extruded between t0 and t1 along an axis. axis 'y': pts are (x, z); 'z': (x, y); 'x': (y, z)."""
    bm = bmesh.new()

    def P(u, v, t):
        return {"y": (u, t, v), "z": (u, v, t), "x": (t, u, v)}[axis]
    A = [bm.verts.new(P(u, v, t0)) for u, v in pts]
    B = [bm.verts.new(P(u, v, t1)) for u, v in pts]
    n = len(pts)
    bm.faces.new(A)
    bm.faces.new(list(reversed(B)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    _bevel(bm, bev, seg)
    return a._finish(role, bm, swatch, keep=keep)


def run(a, role, prof, path, swatch, keep=False):
    """Moulding: closed profile [(d, z)] (d = distance out from the wall, toward the right of travel) swept along a
    polyline path [(x, y)] on the floor plane with mitred corners and capped ends."""
    bm = bmesh.new()
    path = [Vector((p[0], p[1], 0)) for p in path]
    rings = []
    for i, p in enumerate(path):
        ns = []
        if i > 0:
            d = (p - path[i - 1]).normalized()
            ns.append(Vector((d.y, -d.x, 0)))
        if i < len(path) - 1:
            d = (path[i + 1] - p).normalized()
            ns.append(Vector((d.y, -d.x, 0)))
        n = sum(ns, Vector()).normalized()
        k = 1 / max(0.2, n.dot(ns[0]))
        rings.append([bm.verts.new(p + n * dd * k + Vector((0, 0, z))) for dd, z in prof])
    m = len(prof)
    for j in range(len(rings) - 1):
        A, B = rings[j], rings[j + 1]
        for i in range(m):
            i2 = (i + 1) % m
            bm.faces.new((A[i], A[i2], B[i2], B[i]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    return a._finish(role, bm, swatch, keep=keep)


def rev(a, role, prof, swatch, seg=32, mod=None, closed=False, loc=(0, 0, 0), keep=False):
    """Revolve an (r, z) profile; mod(theta, i) scales the radius of profile point i (flutes, channels)."""
    bm = bmesh.new()
    rings = []
    for i, (r, z) in enumerate(prof):
        if r <= 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
            continue
        ring = []
        for s in range(seg):
            th = math.tau * s / seg
            rr = r * (mod(th, i) if mod else 1.0)
            ring.append(bm.verts.new((rr * math.cos(th), rr * math.sin(th), z)))
        rings.append(ring)
    pairs = list(range(len(rings) - 1)) + ([len(rings) - 1] if closed else [])
    for j in pairs:
        A, B = rings[j], rings[(j + 1) % len(rings)]
        if len(A) == 1 and len(B) == 1:
            continue
        for s in range(seg):
            s2 = (s + 1) % seg
            if len(A) == 1:
                bm.faces.new((A[0], B[s2], B[s]))
            elif len(B) == 1:
                bm.faces.new((A[s], A[s2], B[0]))
            else:
                bm.faces.new((A[s], A[s2], B[s2], B[s]))
    return a._finish(role, bm, swatch, loc=loc, keep=keep)


def frame_ring(a, role, hx, hy, prof, swatch, keep=False):
    """Square-ish moulding ring in the floor plane: closed profile [(inset u from the outer edge, z)] swept round a
    hx x hy rectangle with exact mitres (coffer beams)."""
    bm = bmesh.new()
    loops = [[bm.verts.new((x, y, z)) for x, y in ((hx - u, hy - u), (-hx + u, hy - u), (-hx + u, -hy + u),
                                                    (hx - u, -hy + u))] for u, z in prof]
    L = len(loops)
    for j in range(L):
        A, B = loops[j], loops[(j + 1) % L]
        for i in range(4):
            bm.faces.new((A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]))
    return a._finish(role, bm, swatch, keep=keep)


def panel(a, role, cx, cz, w, h, y_back, depth, swatch, taper=None, bev=0.04, seg=1, keep=False):
    """Flat panel facing -Y: w wide, h tall, centred on (cx, cz), from y_back out to y_back - depth.
    taper=(sx, sz) shrinks the front face (raised-and-fielded panel)."""
    c = Vector((cx, y_back - depth / 2, cz))
    hs = Vector((w / 2, h / 2, depth / 2))
    return a.rbox(role, c - hs, c + hs, swatch, bev=bev, seg=seg, rot=(R(90), 0, 0), taper=taper, keep=keep)


def u_frame(w_out, h_out, w_in, h_in):
    """Doorway frame outline (x, z): outer w_out x h_out, opening w_in x h_in at the bottom centre."""
    return [(-w_out / 2, 0), (-w_in / 2, 0), (-w_in / 2, h_in), (w_in / 2, h_in), (w_in / 2, 0), (w_out / 2, 0),
            (w_out / 2, h_out), (-w_out / 2, h_out)]


def ceiling_note(a, what):
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    h = hi.z - lo.z
    a.rec["notes"] = (f"{what} Hangs from the ceiling: the library only supports bottom-centre pivots, so the top "
                      f"({h:.2f} above the pivot) is the ceiling contact; place it with pivot y = ceiling - {h:.2f} "
                      f"(lobby ceiling 15.8 above the slab top -> pivot y = 0.6 + 15.8 - {h:.2f}). " + a.rec["notes"])


# ------------------------------------------------------------------ CinemaWainscotPanel
def wainscot(lib, name="CinemaWainscotPanel", W=4.08, H=4.6):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Walnut wainscot bay, 4.08 wide x 4.6 tall x 0.4 deep, butt panels side by side along the "
                         "wall (centres 4.08 apart). Back flat on the wall at the pivot; bottom on the floor "
                         "(pivot y = floor + 2.3). Raised-and-fielded centre panel, brass bead, cap moulding.") as a:
        hw = W / 2
        a.rbox("Back", (-hw, -0.12, 0.0), (hw, 0.0, 4.25), "walnut", bev=0.03)
        # skirting with a stepped top
        a.rbox("Skirt", (-hw, -0.3, 0.0), (hw, -0.05, 0.42), "wood_dk", bev=0.04, seg=1)
        a.rbox("SkirtStep", (-hw, -0.24, 0.38), (hw, -0.05, 0.52), "walnut", bev=0.03)
        # frame: stiles and rails (stand 0.12 proud of the back board)
        st = 0.42
        a.rbox("StileL", (-hw, -0.24, 0.5), (-hw + st, -0.08, 4.25), "walnut", bev=0.04)
        a.rbox("StileR", (hw - st, -0.24, 0.5), (hw, -0.08, 4.25), "walnut", bev=0.04)
        a.rbox("RailB", (-hw + st - 0.02, -0.24, 0.5), (hw - st + 0.02, -0.08, 1.0), "walnut", bev=0.04)
        a.rbox("RailT", (-hw + st - 0.02, -0.24, 3.65), (hw - st + 0.02, -0.08, 4.25), "walnut", bev=0.04)
        # raised and fielded panel inside the frame opening (x +-1.62, z 1.0 .. 3.65)
        fw, fh = 2 * (hw - st) - 0.08, 3.65 - 1.0 - 0.08
        panel(a, "Field", 0, (1.0 + 3.65) / 2, fw, fh, -0.08, 0.14, "walnut", taper=(0.84, 0.88), bev=0.03)
        # brass bead in the frame opening edge
        bx, bz0, bz1 = hw - st, 1.0, 3.65
        bead = [(bx, bz1), (-bx, bz1), (-bx, bz0), (bx, bz0)]
        inner = [(bx - 0.05, bz1 - 0.05), (-bx + 0.05, bz1 - 0.05), (-bx + 0.05, bz0 + 0.05), (bx - 0.05, bz0 + 0.05)]
        for i in range(4):
            j = (i + 1) % 4
            extrude(a, f"Bead{i}", [bead[i], bead[j], inner[j], inner[i]], "y", -0.08, -0.27, "brass")
        # cap moulding (stepped deco cap) along the top
        cap = [(0.0, 4.2), (0.3, 4.2), (0.33, 4.24), (0.33, 4.36), (0.4, 4.4), (0.4, 4.52), (0.36, 4.6), (0.0, 4.6)]
        run(a, "Cap", cap, [(-hw, 0), (hw, 0)], "walnut")
        no_collide(a, "Bead0", "Bead1", "Bead2", "Bead3")


# ------------------------------------------------------------------ CinemaCornice
CORNICE = ([(0.0, 0.0), (0.2, 0.0), (0.24, 0.04), (0.24, 0.2), (0.4, 0.2), (0.44, 0.24), (0.44, 0.42), (0.6, 0.42),
            (0.64, 0.46), (0.64, 0.62), (0.68, 0.66)]
           + [(1.08 - 0.4 * math.cos(R(t)), 0.66 + 0.4 * math.sin(R(t))) for t in (18, 36, 54, 72, 90)]
           + [(1.12, 1.06), (1.16, 1.1), (1.16, 1.28), (1.2, 1.32), (1.2, 1.45), (0.0, 1.45)])
CORNICE_BAND = [(0.62, 0.48), (0.68, 0.48), (0.69, 0.5), (0.69, 0.58), (0.68, 0.6), (0.62, 0.6)]


def cornice(lib, name, L):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes=f"Lobby cornice run, {L} long x 1.45 tall x 1.2 deep, stepped deco profile with a brass band. "
                         f"Back on the wall, top flush with the ceiling: pivot y = ceiling - 0.725 (lobby: 0.6 + 15.8 - "
                         f"0.725 = 15.675). Runs butt end to end; use CinemaCorniceCorner at inside corners.") as a:
        run(a, "Body", CORNICE, [(-L / 2, 0), (L / 2, 0)], "cin_cream")
        run(a, "Band", CORNICE_BAND, [(-L / 2, 0), (L / 2, 0)], "brass")
        no_collide(a)


def cornice_corner(lib, name="CinemaCorniceCorner", leg=2.0):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Inside-corner cornice: the same profile mitred round a 90 degree inside corner, 2 studs along "
                         "each wall from the corner. Its back face (pivot) lies on the main wall; the corner itself is "
                         "1.0 to the pivot's right (Blender +X) and the second leg runs out from the wall toward the "
                         "front along the side wall. Height and y placement as CinemaCornice4/8.") as a:
        path = [(-leg, 0), (0, 0), (0, -leg)]
        run(a, "Body", CORNICE, path, "cin_cream")
        run(a, "Band", CORNICE_BAND, path, "brass")
        no_collide(a)


# ------------------------------------------------------------------ CinemaPictureRail
def picture_rail(lib, name="CinemaPictureRail8", L=8.0):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Brass picture rail 8 long x 0.18 tall x 0.12 deep, rounded front. Old lobby height: centre "
                         "y = 11.2. Butt runs end to end. Non-colliding.") as a:
        prof = [(0.0, 0.0), (0.07, 0.0), (0.1, 0.02), (0.12, 0.06), (0.12, 0.11), (0.1, 0.155), (0.06, 0.18),
                (0.0, 0.18)]
        run(a, "Rail", prof, [(-L / 2, 0), (L / 2, 0)], "brass")
        no_collide(a)


# ------------------------------------------------------------------ CinemaWallPanel
def wall_panel(lib, name="CinemaWallPanel", W=8.0, H=15.0):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Plain blue-grey plaster lining panel 8 x 15 x 0.2, butt edge to edge along the wall "
                         "(centres 8 apart, pivot y = floor + 7.5). Recolour in Studio if needed.") as a:
        a.rbox("Body", (-W / 2, -0.2, 0.0), (W / 2, 0.0, H), "cin_plaster_bg", bev=0.04, seg=1)


# ------------------------------------------------------------------ CinemaPilaster
def pilaster(lib, name="CinemaPilaster", W=2.5, H=15.0, D=1.09):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Fluted deco pilaster 2.5 wide x 15 tall x 1.09 deep (limestone, brass bands and capital "
                         "fan). Back on the wall, pivot y = floor + 7.5. Old lobby: 20 copies between the wainscot "
                         "bays.") as a:
        hw = W / 2
        # plinth: two steps + brass band
        a.rbox("Plinth1", (-hw, -D, 0.0), (hw, 0.0, 0.55), "cin_limestone", bev=0.05, seg=2)
        a.rbox("Plinth2", (-hw + 0.1, -D + 0.1, 0.5), (hw - 0.1, 0.0, 1.0), "cin_limestone", bev=0.05, seg=2)
        a.rbox("BandB", (-hw + 0.14, -D + 0.06, 0.98), (hw - 0.14, 0.0, 1.12), "brass", bev=0.03)
        # fluted shaft: 5 flutes cut into the front face (cross-section extruded up)
        sw, sd = 1.05, 0.85
        pts = [(-sw, 0.0), (-sw, -sd + 0.06), (-sw + 0.06, -sd)]
        nfl, fr = 5, 0.13
        pitch = (2 * sw - 0.36) / nfl
        for k in range(nfl):
            cx = -sw + 0.18 + pitch * (k + 0.5)
            for t in range(0, 181, 30):
                ang = R(180 - t)
                pts.append((cx + fr * math.cos(ang), -sd + fr * 0.8 * math.sin(ang)))
        pts += [(sw - 0.06, -sd), (sw, -sd + 0.06), (sw, 0.0)]
        extrude(a, "Shaft", pts, "z", 1.08, 12.62, "cin_limestone")
        # brass strips in the flutes (gold accents, low part only)
        for k in range(nfl):
            cx = -sw + 0.18 + pitch * (k + 0.5)
            a.tube(f"Flute{k}", (cx, -sd + 0.07, 1.1), (cx, -sd + 0.07, 2.3), 0.05, 0.05, "brass", seg=6,
                   cap_round=0.8)
        # necking band + stepped capital
        a.rbox("BandT", (-sw - 0.04, -sd - 0.06, 12.55), (sw + 0.04, 0.0, 12.72), "brass", bev=0.03)
        a.rbox("Cap1", (-hw + 0.16, -D + 0.14, 12.7), (hw - 0.16, 0.0, 13.45), "cin_limestone", bev=0.05, seg=2)
        a.rbox("Cap2", (-hw + 0.06, -D + 0.05, 13.4), (hw - 0.06, 0.0, 14.2), "cin_limestone", bev=0.05, seg=2)
        a.rbox("Cap3", (-hw, -D + 0.04, 14.15), (hw, 0.0, H), "cin_limestone", bev=0.05, seg=2)
        # chevron fan on the capital front (brass rays from the necking)
        y0 = -D + 0.14
        for k, ang in enumerate((-50, -25, 0, 25, 50)):
            L = 0.62 if ang else 0.68
            c = Vector((math.sin(R(ang)) * L / 2, y0 - 0.015, 12.7 + math.cos(R(ang)) * L / 2))
            a.rbox(f"Ray{k}", c - Vector((0.05, 0.035, L / 2)), c + Vector((0.05, 0.035, L / 2)), "brass", bev=0.02,
                   rot=(0, R(ang), 0))
        a.rbox("Chev", (-0.9, -D, 14.45), (0.9, -D + 0.06, 14.6), "brass", bev=0.02)
        no_collide(a, *[f"Flute{k}" for k in range(nfl)], *[f"Ray{k}" for k in range(5)], "Chev")


# ------------------------------------------------------------------ CinemaPortal
def portal(lib, name="CinemaPortal", W=11.4, H=12.85, ow=8.0, oh=8.4):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Auditorium doorway surround 11.4 wide x 12.85 tall x 0.7 deep (limestone, three stepped "
                         "frames, brass band 8.4 x 0.25 over the opening, ziggurat crown with a brass sunray fan). "
                         "Opening 8.0 wide x 8.4 tall at the bottom centre: line it up with the dividing-wall "
                         "doorway. Back on the wall, pivot y = floor + 6.425. The flat head panel (z 8.8-10.5 on the inner "
                         "frame) is where the separate 'SCREEN' sign (4.6 x 1.2) goes.") as a:
        # three stepped frames, each one deeper and closer to the opening
        steps = [(W, 11.2, 0.0, 0.26, "Frame1"), (W - 1.0, 10.9, 0.22, 0.44, "Frame2"),
                 (W - 2.0, 10.6, 0.4, 0.6, "Frame3")]
        for w_out, h_out, yb, yf, role in steps:
            extrude(a, role, u_frame(w_out, h_out, ow, oh), "y", min(0.0, -yb + 0.02), -yf, "cin_limestone", bev=0.05, seg=1)
        # ziggurat crown above the frames
        a.rbox("Crown1", (-4.2, -0.56, 10.55), (4.2, 0.0, 11.5), "cin_limestone", bev=0.05, seg=2)
        a.rbox("Crown2", (-2.9, -0.5, 11.45), (2.9, 0.0, 12.2), "cin_limestone", bev=0.05, seg=2)
        a.rbox("Crown3", (-1.6, -0.44, 12.15), (1.6, 0.0, H), "cin_limestone", bev=0.05, seg=2)
        # brass band over the opening and brass edge beads on the inner frame
        a.rbox("Band", (-4.2, -0.7, oh + 0.12), (4.2, -0.5, oh + 0.37), "brass", bev=0.04, seg=1)
        for s in (-1, 1):
            a.rbox(f"Jamb{s}", (s * (ow / 2) - 0.06, -0.68, 0.0), (s * (ow / 2) + 0.06, -0.52, oh), "brass", bev=0.03)
        # sunray fan rising from the crown base: a half sun and rays set into the stepped crown (backs embedded)
        cz = 10.6
        half = [(0.7 * math.cos(R(t)), cz + 0.7 * math.sin(R(t))) for t in range(0, 181, 15)]
        extrude(a, "Sun", half, "y", -0.4, -0.66, "brass", bev=0.03)
        for k in range(9):
            ang = R(10 + 20 * k)
            L = 1.25 if k % 2 == 0 else 0.85
            c = Vector((math.cos(ang) * (0.75 + L / 2), -0.52, cz + math.sin(ang) * (0.75 + L / 2)))
            a.rbox(f"Ray{k}", c - Vector((L / 2, 0.105, 0.05)), c + Vector((L / 2, 0.105, 0.05)), "brass", bev=0.02,
                   rot=(0, -ang, 0))
        no_collide(a, "Sun", *[f"Ray{k}" for k in range(9)])


# ------------------------------------------------------------------ CinemaCoffer
def coffer(lib, name="CinemaCoffer", S=6.0, D=0.85, G=3.2):
    with lib.asset(name, CAT, "Box",
                   notes="Coffered ceiling tile 6 x 6 x 0.85: cream beam frame stepping up into a recess with a "
                         "3.2 x 3.2 dim warm glow panel (Neon, kept separate as CinemaCoffer_Glow, no Light object: "
                         "48 copies). Tiles butt on a 6-stud grid (old lobby: 8 x 6 grid). Non-colliding.") as a:
        h, g = S / 2, G / 2
        prof = [(0.0, D), (0.0, 0.05), (0.05, 0.0), (0.5, 0.0), (0.55, 0.05), (0.55, 0.3), (0.85, 0.3),
                (0.9, 0.35), (0.9, 0.55), (h - g - 0.02, 0.55), (h - g - 0.02, D)]
        frame_ring(a, "Frame", h, h, prof, "cin_cream")
        frame_ring(a, "Bead", h, h, [(0.53, 0.12), (0.6, 0.12), (0.6, 0.2), (0.53, 0.2)], "brass")
        a.rbox("Glow", (-g - 0.04, -g - 0.04, 0.6), (g + 0.04, g + 0.04, D - 0.01), "cin_glow", bev=0.04, keep=True)
        no_collide(a)
        ceiling_note(a, "")


# ------------------------------------------------------------------ CinemaChandelier
def chandelier(lib, name="CinemaChandelier"):
    with lib.asset(name, CAT, "Box",
                   notes="Deco tiered chandelier 5.4 dia: three frosted glass bands stepping in toward the bottom, brass "
                         "step rings, bowl and finial, glowing core holding one soft PointLight (0.36). "
                         "Non-colliding.") as a:
        Ht = 4.25
        tiers = [(2.64, 2.0, 2.62), (2.0, 1.36, 2.0), (1.32, 0.76, 1.38)]  # r, z bottom, z top
        for i, (r, zb, zt) in enumerate(tiers):
            rb = r * 0.96
            rev(a, f"Glass{i}", [(rb, zb + 0.05), (r - 0.02, zt - 0.05), (r - 0.07, zt - 0.05), (rb - 0.05, zb + 0.05)],
                "frosted", seg=28, closed=True)
            # brass rim at the top of the band (also the step ring from the tier above)
            r_in = tiers[i + 1][0] - 0.1 if i + 1 < len(tiers) else 0.0
            rev(a, f"RimT{i}", [(r + 0.05, zt - 0.08), (r + 0.06, zt + 0.02), (r - 0.1, zt + 0.04),
                                (r - 0.1, zt - 0.08)], "brass", seg=28, closed=True)
            # bottom: thin brass bead on the outer edge + a frosted glass step ring in to the tier below
            rev(a, f"RimB{i}", [(rb + 0.06, zb + 0.02), (rb + 0.06, zb + 0.12), (rb - 0.12, zb + 0.12),
                                (rb - 0.12, zb + 0.02)], "brass", seg=24, closed=True)
            r_in = r_in if r_in else 0.62
            rev(a, f"Step{i}", [(rb - 0.08, zb + 0.04), (rb - 0.08, zb + 0.1), (r_in, zb + 0.1), (r_in, zb + 0.04)],
                "frosted", seg=24, closed=True)
            # spokes from the rod to the top rim (top tier only; the lower tiers hang off the glass steps)
            for k in range(6 if i == 0 else 0):
                ang = math.tau * k / 6 + 0.26 * i
                a.tube(f"Spoke{i}{k}", (0.08 * math.cos(ang), 0.08 * math.sin(ang), zt - 0.02),
                       ((r - 0.06) * math.cos(ang), (r - 0.06) * math.sin(ang), zt - 0.02), 0.035, 0.035, "brass",
                       seg=6)
        # frosted bowl under the lowest tier, finial
        bowl = smooth_profile([(0.72, 0.8), (0.66, 0.5), (0.45, 0.3), (0.0, 0.22)], 3)
        rev(a, "Bowl", [(0.0, 0.82)] + bowl, "frosted", seg=28)
        rev(a, "Finial", [(0, 0.0), (0.05, 0.0), (0.1, 0.08), (0.08, 0.16), (0.12, 0.24), (0.06, 0.3), (0, 0.3)],
            "brass", seg=14)
        # glowing core inside the tiers
        rev(a, "Bulb", [(0, 0.85)] + smooth_profile([(0.35, 0.9), (0.45, 1.4), (0.4, 2.1), (0.2, 2.5)], 2)
            + [(0, 2.55)], "bulb", seg=16)
        # rod, hanger rods and canopy
        a.tube("Rod", (0, 0, 2.5), (0, 0, Ht - 0.1), 0.07, 0.07, "brass", seg=10)
        rev(a, "Canopy", [(0, Ht - 0.2), (0.5, Ht - 0.2), (0.6, Ht - 0.12), (0.62, Ht), (0, Ht)], "brass", seg=24)
        for k in range(4):
            ang = math.tau * k / 4 + R(45)
            a.tube(f"Hanger{k}", (0.42 * math.cos(ang), 0.42 * math.sin(ang), Ht - 0.15),
                   (2.55 * math.cos(ang), 2.55 * math.sin(ang), 2.64), 0.03, 0.03, "brass", seg=6)
        no_collide(a)
        a.light("Bulb", brightness=0.36, range_=22, color="FFDDB0")
        ceiling_note(a, "")


# ------------------------------------------------------------------ CinemaBanquette
def banquette(lib, name="CinemaBanquette", Ro=3.235, Ri=1.4):
    with lib.asset(name, CAT, "Hull",
                   notes="Round lobby banquette 6.54 dia x 1.75: seat ring (CinemaBanquette_CleanCushion, steam) and "
                         "channel-tufted back roll round the inside (CinemaBanquette_CleanBack, steam), walnut plinth, "
                         "brass toe ring. Open centre 2.8 dia: place CinemaBanquetteColumn at the same pivot. Seat top "
                         "~1.28 above the floor.") as a:
        # plinth: recessed brass toe ring, walnut skirt with a top lip
        rev(a, "Toe", [(Ri, 0.0), (Ro - 0.32, 0.0), (Ro - 0.3, 0.02), (Ro - 0.3, 0.16), (Ri, 0.16)], "brass", seg=48,
            closed=True)
        rev(a, "Skirt", [(Ri, 0.14), (Ro - 0.12, 0.14), (Ro - 0.08, 0.18), (Ro - 0.08, 0.72), (Ro - 0.12, 0.76),
                         (Ri, 0.76)], "walnut", seg=48, closed=True)
        # seat cushion ring: crowned top, rolled outer edge
        top = smooth_profile([(Ro - 0.02, 0.92), (Ro, 1.08), (Ro - 0.1, 1.22), (Ro - 0.45, 1.28), (2.4, 1.29),
                              (Ri + 0.4, 1.26)], 3)
        cushion = rev(a, "CleanCushion", [(Ri + 0.4, 0.72), (Ro - 0.1, 0.72)] + top, "cin_red", seg=48, closed=True)
        # tufting buttons sunk into the seat top
        btns = []
        for k in range(16):
            ang = math.tau * (k + 0.5) / 16
            r = 2.55
            btns.append(rev(a, f"Btn{k}", [(0, 1.27), (0.07, 1.27), (0.06, 1.3), (0, 1.31)], "cin_red_dk", seg=8,
                            loc=(r * math.cos(ang), r * math.sin(ang), 0), keep=True))
        join_parts(a, [cushion] + btns)
        # piping round the seat edge
        rev(a, "Piping", [(Ro + 0.005, 1.04), (Ro + 0.035, 1.07), (Ro + 0.005, 1.1), (Ro - 0.04, 1.07)],
            "cin_red_dk", seg=48, closed=True)

        # channel-tufted back roll: 16 vertical channels on the outer face
        def chan(th, i):
            return 1.0 - (0.03 * (1 - abs(math.cos(th * 8))) ** 3 if i in (1, 2, 3, 4) else 0.0)
        back = [(Ri, 1.05), (Ri + 0.62, 1.05), (Ri + 0.58, 1.3), (Ri + 0.5, 1.55), (Ri + 0.36, 1.72),
                (Ri + 0.18, 1.75), (Ri + 0.02, 1.68)]
        rev(a, "CleanBack", back, "cin_red", seg=64, mod=chan, closed=True)


def banquette_column(lib, name="CinemaBanquetteColumn"):
    with lib.asset(name, CAT, "Hull",
                   notes="Fluted brass centre column 2.7 dia x 3.1 for CinemaBanquette (same pivot), with a brass "
                         "planter bowl on top and soil (CinemaBanquetteColumn_Soil, 2.2 dia, top ~3.72). Plant: put "
                         "PlantPeaceLilyA (gen_plants, pot r 0.6 x 1.5) on the same pivot at y + 2.3 so its pot "
                         "hides inside the bowl and column; PlantMonsteraA (pivot y + 2.35) for a bigger spread.") as a:
        prof = [(0, 0.0), (1.3, 0.0), (1.35, 0.05), (1.35, 0.3), (1.2, 0.36), (1.12, 0.45),
                (1.12, 2.7), (1.2, 2.78), (1.35, 2.84), (1.35, 3.05), (1.3, 3.1), (0, 3.1)]

        def mod(th, i):
            return 1.0 - (0.05 * abs(math.sin(th * 10)) ** 0.6 if i in (5, 6) else 0.0)
        rev(a, "Column", prof, "brass", seg=60, mod=mod)
        # walnut band near the base for contrast
        rev(a, "Band", [(1.1, 0.42), (1.16, 0.44), (1.16, 0.62), (1.1, 0.64)], "walnut", seg=40, closed=True)
        # planter bowl: stepped deco bowl, hollow, sitting on the column top
        outer = [(0.95, 3.08), (1.05, 3.2), (1.05, 3.35), (1.2, 3.4), (1.2, 3.62), (1.3, 3.68), (1.3, 3.82)]
        inner = [(1.18, 3.82), (1.15, 3.72), (0.9, 3.4), (0.0, 3.4)]
        rev(a, "Bowl", [(0, 3.08)] + outer + inner, "brass", seg=32)
        rev(a, "Soil", [(0, 3.62), (1.12, 3.62), (1.14, 3.7), (0.6, 3.72), (0, 3.73)], "soil", seg=32, keep=True)


# ------------------------------------------------------------------ CinemaBoxOfficeBackdrop
def backdrop(lib, name="CinemaBoxOfficeBackdrop", W=26.6, H=10.6, D=0.45):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Box office backdrop wall 26.6 x 10.6 x 0.45: walnut boards with reveals, brass perimeter "
                         "frame, brass sunray inlay. CinemaBoxOfficeBackdrop_ArtFace = showtimes board (12 x 3.6, "
                         "z 5.0-8.6 above the floor, front face at y -0.33): put the showtimes image / SurfaceGui on its "
                         "Front face. CinemaBoxOfficeBackdrop_TextFace = sign band (16 x 1.2, z 9.0-10.2): SurfaceGui "
                         "Front face, text 'BIG BOY MOVIES' / 'BOX OFFICE'. Back on the wall, pivot y = floor + "
                         "5.3; the counter (7.15 tall trim) stands in front of the centre.") as a:
        hw = W / 2
        a.rbox("Back", (-hw + 0.2, -0.16, 0.2), (hw - 0.2, 0.0, H - 0.2), "wood_dk")
        # vertical walnut boards with 0.06 reveals
        n = 12
        bw = (W - 0.8) / n
        for k in range(n):
            x0 = -hw + 0.4 + k * bw
            a.rbox(f"Board{k}", (x0 + 0.03, -0.26, 0.4), (x0 + bw - 0.03, -0.14, H - 0.4), "walnut", bev=0.03)
        # brass frame (mitred), front at y -0.45
        o = [(-hw, 0), (hw, 0), (hw, H), (-hw, H)]
        f = 0.4
        i_ = [(-hw + f, f), (hw - f, f), (hw - f, H - f), (-hw + f, H - f)]
        for k in range(4):
            j = (k + 1) % 4
            extrude(a, f"Frame{k}", [o[k], o[j], i_[j], i_[k]], "y", 0.0, -D, "brass", bev=0.04)
        # sunray inlay: rays fan from a half sun on the bottom frame (behind the counter) out to the frame
        cz, r0 = f, 2.4
        for k in range(17):
            ang = R(8 + 164 * k / 16)
            dx, dz = math.cos(ang), math.sin(ang)
            ts = []
            if abs(dx) > 1e-4:
                ts.append(((hw - f - 0.15) * (1 if dx > 0 else 1)) / abs(dx))
            ts.append((H - f - 0.15 - cz) / dz)
            L = min(ts) - r0
            mid = Vector((dx * (r0 + L / 2), -0.28, cz + dz * (r0 + L / 2)))
            w = 0.2 if k % 2 == 0 else 0.11
            a.rbox(f"Ray{k}", mid - Vector((L / 2, 0.06, w / 2)), mid + Vector((L / 2, 0.06, w / 2)), "brass",
                   bev=0.015, rot=(0, -ang, 0))
        # half sun at the ray origin
        half = [(2.2 * math.cos(R(t)), cz - 0.02 + 2.2 * math.sin(R(t))) for t in range(0, 181, 12)]
        extrude(a, "Sun", half, "y", -0.2, -0.36, "brass", bev=0.04)
        # showtimes board: brass frame + flat art face
        bx, z0, z1 = 6.0, 5.0, 8.6
        a.rbox("BoardFrame", (-bx - 0.15, -0.36, z0 - 0.15), (bx + 0.15, -0.14, z1 + 0.15), "brass", bev=0.04, seg=2)
        a.rbox("ArtFace", (-bx, -0.42, z0), (bx, -0.3, z1), "cin_board", bev=0.02, keep=True)
        # sign band
        a.rbox("SignFrame", (-8.15, -0.36, 8.85), (8.15, -0.14, 10.35), "brass", bev=0.04, seg=2)
        a.rbox("TextFace", (-8.0, -0.42, 9.0), (8.0, -0.3, 10.2), "cin_red", bev=0.02, keep=True)
        no_collide(a, *[f"Ray{k}" for k in range(17)], "Sun")


def backdrop_small(lib, name="CinemaBoxOfficeBackdropS", W=18.0, H=10.0, D=0.45):
    """CinemaBoxOfficeBackdrop design at a smaller size (own function: the original stays untouched)."""
    bx, z0, z1 = 4.6, 4.7, 7.9          # showtimes board half width, bottom, top
    sx_, s0, s1 = 6.0, 8.35, 9.35       # sign band half width, bottom, top
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes=f"Smaller box office backdrop wall {W:.0f} x {H:.0f} x {D}, for the 21-wide box office wall: "
                         f"walnut boards with reveals, brass perimeter frame, brass sunray inlay. "
                         f"{name}_ArtFace = showtimes board ({2 * bx:.1f} x {z1 - z0:.1f}, z {z0}-{z1} above the "
                         f"floor, front face at y -0.42): showtimes image / SurfaceGui on its Front face. {name}_TextFace "
                         f"= sign band ({2 * sx_:.0f} x {s1 - s0:.1f}, z {s0}-{s1}): SurfaceGui Front face, 'BOX OFFICE'. "
                         f"{name}_PosterL / _PosterR = small poster panels (2.1 x 3.05, z 4.55-7.6) either side of the "
                         f"board: poster images on their Front faces. Back on the wall, pivot y = floor + {H / 2:.1f}; "
                         f"the box office counter stands in front of the centre.") as a:
        hw = W / 2
        a.rbox("Back", (-hw + 0.2, -0.16, 0.2), (hw - 0.2, 0.0, H - 0.2), "wood_dk")
        n = 8
        bw = (W - 0.8) / n
        for k in range(n):
            x0 = -hw + 0.4 + k * bw
            a.rbox(f"Board{k}", (x0 + 0.03, -0.26, 0.4), (x0 + bw - 0.03, -0.14, H - 0.4), "walnut", bev=0.03)
        o = [(-hw, 0), (hw, 0), (hw, H), (-hw, H)]
        f = 0.4
        i_ = [(-hw + f, f), (hw - f, f), (hw - f, H - f), (-hw + f, H - f)]
        for k in range(4):
            j = (k + 1) % 4
            extrude(a, f"Frame{k}", [o[k], o[j], i_[j], i_[k]], "y", 0.0, -D, "brass", bev=0.04)
        # sunray inlay fanning from a half sun on the bottom frame
        cz, r0 = f, 2.0
        nr = 13
        for k in range(nr):
            ang = R(10 + 160 * k / (nr - 1))
            dx, dz = math.cos(ang), math.sin(ang)
            ts = [(hw - f - 0.15) / abs(dx)] if abs(dx) > 1e-4 else []
            ts.append((H - f - 0.15 - cz) / dz)
            L = min(ts) - r0
            mid = Vector((dx * (r0 + L / 2), -0.28, cz + dz * (r0 + L / 2)))
            w = 0.18 if k % 2 == 0 else 0.1
            a.rbox(f"Ray{k}", mid - Vector((L / 2, 0.06, w / 2)), mid + Vector((L / 2, 0.06, w / 2)), "brass",
                   bev=0.015, rot=(0, -ang, 0))
        half = [(1.8 * math.cos(R(t)), cz - 0.02 + 1.8 * math.sin(R(t))) for t in range(0, 181, 12)]
        extrude(a, "Sun", half, "y", -0.2, -0.36, "brass", bev=0.04)
        # showtimes board, sign band, two poster panels
        a.rbox("BoardFrame", (-bx - 0.15, -0.36, z0 - 0.15), (bx + 0.15, -0.14, z1 + 0.15), "brass", bev=0.04, seg=2)
        a.rbox("ArtFace", (-bx, -0.42, z0), (bx, -0.3, z1), "cin_board", bev=0.02, keep=True)
        a.rbox("SignFrame", (-sx_ - 0.15, -0.36, s0 - 0.15), (sx_ + 0.15, -0.14, s1 + 0.15), "brass", bev=0.04, seg=2)
        a.rbox("TextFace", (-sx_, -0.42, s0), (sx_, -0.3, s1), "cin_red", bev=0.02, keep=True)
        for side, role in ((-1, "PosterL"), (1, "PosterR")):
            xc = side * 6.8
            a.rbox(f"{role}Frame", (xc - 1.2, -0.36, 4.4), (xc + 1.2, -0.14, 7.75), "brass", bev=0.04, seg=2)
            a.rbox(role, (xc - 1.05, -0.42, 4.55), (xc + 1.05, -0.3, 7.6), "cin_board", bev=0.02, keep=True)
        no_collide(a, *[f"Ray{k}" for k in range(nr)], "Sun")


# ------------------------------------------------------------------ CinemaSconce
def sconce(lib, name="CinemaSconce"):
    with lib.asset(name, CAT, "Box", pivot="wall",
                   notes="Deco fan wall sconce: brass back plate 1.1 x 1.4, frosted glowing fan shade (dim warm Neon) "
                         "with brass ribs, stepped brass cap 1.3 wide on top; 1.55 tall overall, 0.35 deep. One soft "
                         "PointLight 0.3. Old lobby: 20 copies. Non-colliding.") as a:
        a.rbox("Plate", (-0.55, -0.08, 0.0), (0.55, 0.0, 1.4), "brass", bev=0.03, seg=2, taper=None)
        a.rbox("PlateStep", (-0.4, -0.12, 0.1), (0.4, -0.06, 1.3), "brass", bev=0.02)
        # fan shade: half-ellipse section, narrow at the bottom, wide at the top (solid glowing body)
        def half(hx, d, z, n=10):
            return [(hx * math.cos(math.pi * k / n), -d * math.sin(math.pi * k / n), z) for k in range(n + 1)]
        bm = bmesh.new()
        secs = [half(0.18, 0.1, 0.12), half(0.3, 0.16, 0.35), half(0.42, 0.2, 0.8), half(0.48, 0.21, 1.38)]
        loops = [[bm.verts.new((x, y - 0.1, z)) for x, y, z in s] for s in secs]
        m = len(loops[0])
        for j in range(len(loops) - 1):
            A, B = loops[j], loops[j + 1]
            for i in range(m):
                i2 = (i + 1) % m
                bm.faces.new((A[i], A[i2], B[i2], B[i]))
        bm.faces.new(loops[0])
        bm.faces.new(list(reversed(loops[-1])))
        a._finish("Bulb", bm, "cin_glow")
        # brass ribs over the shade + bottom cup
        for k, t in enumerate((0.3, 0.5, 0.7)):
            ang = math.pi * t
            p = [(r * math.cos(ang) * 1.04, -0.1 - dd * math.sin(ang) * 1.04, z)
                 for r, dd, z in ((0.19, 0.105, 0.12), (0.31, 0.165, 0.35), (0.43, 0.205, 0.8), (0.49, 0.215, 1.36))]
            a.sweep(f"Rib{k}", p, 0.025, "brass", res=4)
        a.rbox("Cup", (-0.22, -0.23, 0.04), (0.22, -0.02, 0.16), "brass", bev=0.04, seg=2)
        # stepped cap 1.3 wide
        a.rbox("Cap1", (-0.6, -0.35, 1.36), (0.6, 0.0, 1.46), "brass", bev=0.03, seg=1)
        a.rbox("Cap2", (-0.65, -0.32, 1.45), (0.65, 0.0, 1.55), "brass", bev=0.03, seg=1)
        no_collide(a)
        a.light("Bulb", brightness=0.3, range_=10, color="FFDDB0")


if __name__ == "__main__":
    lib = Library("gen_cinema_lobby")
    wainscot(lib)
    cornice(lib, "CinemaCornice4", 4.0)
    cornice(lib, "CinemaCornice8", 8.0)
    cornice_corner(lib)
    picture_rail(lib)
    wall_panel(lib)
    pilaster(lib)
    portal(lib)
    coffer(lib)
    chandelier(lib)
    banquette(lib)
    banquette_column(lib)
    backdrop(lib)
    sconce(lib)
    backdrop_small(lib)
    lib.finish()
