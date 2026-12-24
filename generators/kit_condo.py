"""Ocean condo shell kit (Ocean map pack): walls, glass walls, windows, doors, floors and ceilings of one beach
condo, sized from its floor plan (vault Assets/floorplans/condo_plan.py, 1 ft = 1.5 studs).

Brief
- Seen from inside at eye height. Modern coastal: pale plaster, white shiplap, aqua and white tile, travertine and pale
  oak floors, slim dark aluminium glazing. The work van fell through the great room ceiling: the torn hole (drywall,
  snapped joists, sheathing, shingles) is the hero piece, seen from below at 5-15 studs.
- Silhouette: an L-shaped flat-roofed box, floor-to-ceiling glass on the water side.
- Walls 1.0 thick, 15 tall. Doors 4.5 x 10 clear, front door 5 x 10. Glass 13.6 tall. Floor pieces are 1.0 thick
  (solid under the finish) so their TOP goes at the map's floor level.
- Walls: length along X, front = -Y. Every asset's place in the OceanCondo map is written to
  out/kit_condo/placement.luau (map centre = 0, floor top = 0), worked out from the real bounding boxes.
- Doors: front = the side the leaf swings to. _Leaf, _LeafLever and _LeafHinges turn together about the pin given in
  the notes.
- Budgets: walls <= 3,000 (tiled ones <= 6,000), floors <= 4,000, openings <= 2,500, broken ceiling <= 8,000.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, bbox, smooth_profile  # noqa: E402
from palette import PALETTE  # noqa: E402
from cafe_geo import boxes, h01, mesh  # noqa: E402

PALETTE.update({
    "condo_trav": ("CDBEA5", 0.4, 0.0, "SmoothPlastic", 0),     # travertine floor tile
    "condo_trav_b": ("C3B296", 0.4, 0.0, "SmoothPlastic", 0),   # its darker tiles
    "condo_oak": ("C9A97F", 0.55, 0.0, "SmoothPlastic", 0),     # pale oak boards
    "condo_oak_b": ("BC9A6E", 0.55, 0.0, "SmoothPlastic", 0),
    "condo_mist": ("CBDAD6", 0.8, 0.0, "SmoothPlastic", 0),     # pale sea-green wall paint
    # not Glass material: Roblox hides see-through things (an ocean, water) behind Glass
    "condo_glass": ("D3E4E8", 0.05, 0.0, "SmoothPlastic", 0.78),
    "condo_insul": ("D99AA5", 0.95, 0.0, "SmoothPlastic", 0),   # pink fibreglass batts
    "condo_osb": ("A98352", 0.85, 0.0, "SmoothPlastic", 0),     # roof sheathing
    "condo_joist": ("CBA673", 0.75, 0.0, "SmoothPlastic", 0),   # framing lumber
    "condo_stain": ("DCD0B4", 0.85, 0.0, "SmoothPlastic", 0),   # rain stain on the ceiling
    "condo_kraft": ("B89468", 0.9, 0.0, "SmoothPlastic", 0),    # paper face of the batts
    "condo_gyp": ("CFC6B6", 0.9, 0.0, "SmoothPlastic", 0),      # torn gypsum / paper edge
})

CAT = "ShellCondo"
H = 15.0
GH = 13.6     # glass wall head
DH = 10.0     # door clear height
PCD = "PreciseConvexDecomposition"
lib = Library("kit_condo")
PLACE = []    # (asset, x, y, z, yaw, note)


def turn(yaw, x, y):
    """Blender local (x, y) -> map (X, Z) offset for an installed asset turned by yaw degrees."""
    t = math.radians(yaw)
    a, c = -x, y
    return a * math.cos(t) + c * math.sin(t), -a * math.sin(t) + c * math.cos(t)


CENTRES = {}


def put(name, X, Y, Z, yaw, tag=""):
    """The asset's modelling origin goes to map (X, Y, Z). Call after the asset is built."""
    if name not in CENTRES:
        rec = next(r for r in lib.assets if r["name"] == name)
        lo, hi = bbox(rec["objects"])
        CENTRES[name] = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)
    cx, cy, z0 = CENTRES[name]
    dx, dz = turn(yaw, cx, cy)
    PLACE.append((name, X + dx, Y + z0, Z + dz, yaw, tag))


def cells(x0, x1, z0, z1, holes):
    """Rectangle minus holes (hx0, hx1, hz0, hz1) -> rectangles."""
    xs = sorted({x0, x1} | {min(max(h[i], x0), x1) for h in holes for i in (0, 1)})
    out = []
    for a, b in zip(xs, xs[1:]):
        if b - a < 1e-6:
            continue
        m, z = (a + b) / 2, z0
        for h0, h1 in sorted((h[2], h[3]) for h in holes if h[0] < m < h[1]):
            if h0 > z + 1e-6:
                out.append((a, b, z, min(h0, z1)))
            z = max(z, h1)
        if z1 > z + 1e-6:
            out.append((a, b, z, z1))
    return out


def open_box(bm, lo, hi, back):
    """Box without the hidden face. back: 'y+', 'y-' or 'z-'."""
    v = [bm.verts.new((x, y, z)) for z in (lo[2], hi[2]) for y in (lo[1], hi[1]) for x in (lo[0], hi[0])]
    for k, f in {"z-": (0, 2, 3, 1), "z+": (4, 5, 7, 6), "y-": (0, 1, 5, 4), "y+": (2, 6, 7, 3), "x-": (0, 4, 6, 2),
                 "x+": (1, 3, 7, 5)}.items():
        if k != back:
            bm.faces.new([v[i] for i in f])


def shells(a, role, sw, items, back, keep=False, collide=False):
    def build(bm):
        for lo, hi in items:
            open_box(bm, lo, hi, back)
    bm = bmesh.new()
    build(bm)
    return a._finish(role, bm, sw, keep=keep, collide=collide, recalc=False)


# ------------------------------------------------------------------ walls
def tile_patch(a, side, tag, x0, x1, z0, z1, tw, th, sw, holes, bond=False):
    """Wall tile on one face: thin grout bed + tiles, cut round the holes."""
    s = -1 if side == "F" else 1
    back = "y+" if s < 0 else "y-"
    face, bed, top = 0.5 * s, 0.53 * s, 0.57 * s
    span = lambda p, q: (min(p, q), max(p, q))
    y0, y1 = span(face, bed)
    shells(a, f"Bed{tag}", "grout", [((p, y0, r), (q, y1, t)) for p, q, r, t in cells(x0, x1, z0, z1, holes)], back)
    nx, nz = max(1, round((x1 - x0) / tw)), max(1, round((z1 - z0) / th))
    w, h, g = (x1 - x0) / nx, (z1 - z0) / nz, 0.025
    y0, y1 = span(face, top)
    items = []
    for j in range(nz):
        off = w / 2 if bond and j % 2 else 0
        for i in range(-1 if off else 0, nx):
            p, q = max(x0, x0 + i * w + off), min(x1, x0 + (i + 1) * w + off)
            r, t = z0 + j * h, z0 + (j + 1) * h
            if q - p < 0.12:
                continue
            for c in cells(p, q, r, t, holes):
                if c[1] - c[0] > 0.12 and c[3] - c[2] > 0.12:
                    items.append(((c[0] + g, y0, c[2] + g), (c[1] - g, y1, c[3] - g)))
    if z0 == 0:      # bullnose strip finishing the top course
        y0, y1 = span(face, 0.64 * s)
        items += [((p, y0, r), (q, y1, t)) for p, q, r, t in cells(x0, x1, z1, z1 + 0.16, holes)]
    shells(a, f"Tile{tag}", sw, items, back)


def shiplap(a, side, tag, x0, x1, z0, z1, holes):
    s = -1 if side == "F" else 1
    n = round((z1 - z0) / 0.95)
    h = (z1 - z0) / n
    y0, y1 = sorted((0.5 * s, 0.57 * s))
    items = []
    for j in range(n):
        for p, q, r, t in cells(x0, x1, z0 + j * h, z0 + (j + 1) * h, holes):
            items.append(((p, y0, r + 0.03), (q, y1, t - 0.03)))
    shells(a, f"Ship{tag}", "trim", items, "y+" if s < 0 else "y-")


def wall(name, axis, line, a0, a1, front, back, holes=(), caps="", extra=(), notes=""):
    """axis 'x': runs along map X at Z = line, front = south (+Z). axis 'z': runs along map Z at X = line, front =
    west. All numbers are map coordinates. front / back: [(end, swatch, baseboard?), ...] from a0 on; swatch
    'sea_sand' = outside stucco. holes: (from, to, z0, z1). extra: (kind, side, from, to, z0, z1, [w, h, swatch,
    bond]). caps: 'lo'/'hi' = ends that show (swatch of that end's front run), '!' after it = an outside
    corner (stucco)."""
    mid = (a0 + a1) / 2
    hs = [(p - mid, q - mid, r, t) for p, q, r, t in holes]
    with lib.asset(name, CAT, collision=PCD if holes else "Box", notes=notes) as a:
        tiled = {"F": [], "B": []}
        for e in extra:
            if e[0] == "tile" and e[4] == 0:
                tiled[e[1]].append((e[2] - mid, e[3] - mid, 0, 1))
        for side, runs in (("F", front), ("B", back)):
            s = -1 if side == "F" else 1
            p, by, base = a0 - mid, {}, []
            for end, sw, bb in runs:
                q = end - mid
                y0, y1 = sorted((0.0, 0.5 * s))
                by.setdefault(sw, []).extend(((x0, y0, z0), (x1, y1, z1)) for x0, x1, z0, z1 in cells(p, q, 0, H, hs))
                if bb:
                    base += [(x0, x1) for x0, x1, _r, _t in cells(p, q, 0, 0.5, hs + tiled[side]) if _r == 0]
                p = q
            for sw, items in by.items():
                boxes(a, f"{side}{sw}", sw, items)
            y0, y1 = sorted((0.49 * s, 0.6 * s))
            y2 = 0.56 * s
            if base:   # baseboard with a small top step
                shells(a, f"Base{side}", "trim", [((x0, y0, 0), (x1, y1, 0.55)) for x0, x1 in base] +
                       [((x0, *sorted((0.49 * s, y2))[:1], 0.55), (x1, sorted((0.49 * s, y2))[1], 0.63)) for x0, x1 in base],
                       "z-")
        for c in caps.split():
            out, c = c.endswith("!"), c.rstrip("!")
            x = (a0 if c == "lo" else a1) - mid
            sw = "sea_sand" if out else (front[0] if c == "lo" else front[-1])[1]
            d = 0.03 * (-1 if c == "lo" else 1)
            shells(a, f"Cap{c}", sw, [((min(x, x + d), -0.5, 0), (max(x, x + d), 0.5, H))], "z-")
            if sw != "sea_sand":
                shells(a, f"BaseCap{c}", "trim", [((min(x, x + 4 * d), -0.6, 0), (max(x, x + 4 * d), 0.6, 0.55))], "z-")
        for i, e in enumerate(extra):
            kind, side, p, q, r, t = e[:6]
            if kind == "tile":
                tile_patch(a, side, i, p - mid, q - mid, r, t, *e[6:9], hs, *e[9:])
            else:
                shiplap(a, side, i, p - mid, q - mid, r, t, hs)
    put(name, *((mid, 0, line, 180) if axis == "x" else (line, 0, mid, 90)))


J = 0.12                              # jamb thickness: the wall hole is the clear opening + a jamb each side
door = lambda p, q: (p - J, q + J, 0, DH + J)
WT, WS, WH = 11.0, 4.3, 6.7           # window head, sill, height
win = lambda p, q, s=WS: (p, q, s, WT)
ST, PL, MI, PW = "sea_sand", "plaster", "condo_mist", "paint_w"
ext = lambda e: [(e, ST, False)]

wall("CondoWallFrontWest", "x", -31.5, -38, -4.5, [(-16.5, MI, True), (-4.5, MI, True)], ext(-4.5),
     holes=[win(-30, -24)], caps="lo!",
     extra=[("tile", "F", -16, -5, 0, 11.0, 1.5, 0.75, "tile_bath", True)])
wall("CondoWallFrontEast", "x", -31.5, -4.5, 38,
     [(6, PL, True), (16.5, PW, True), (24.75, PW, True), (38, MI, True)], ext(38), caps="hi!",
     holes=[(-2.25 - J, 3.0 + J, 0, DH + J), win(8.25, 12.0, 7.9)],
     extra=[("tile", "F", 25.25, 31.0, 0, 5.25, 1.5, 0.75, "tile_bath", True),
            ("tile", "F", 31.0, 37, 0, 11.25, 1.5, 0.75, "sea_aqua", True)])
wall("CondoWallWestBed", "z", -37.5, -31, -12, ext(-12), [(-12, MI, True)], holes=[win(-27, -21.75)])
wall("CondoWallWestKitchen", "z", -37.5, -12, 31, ext(31), [(31, PL, True)], holes=[win(-6, 0)],
     extra=[("tile", "B", -11.5, 2.4, 3.6, 8.4, 0.5, 1.6, "sea_aqua")])
wall("CondoWallEastBath", "z", 37.5, -31, -12, [(-12, MI, True)], ext(-12), holes=[win(-25.5, -21.75)],
     extra=[("tile", "F", -31, -24.75, 0, 11.25, 1.5, 0.75, "sea_aqua", True),
            ("tile", "F", -24.75, -12.5, 0, 5.25, 1.5, 0.75, "tile_bath", True)])
wall("CondoWallEastPrimary", "z", 37.5, -12, 16, [(16, PL, True)], ext(16), holes=[win(-9, -4.5)],
     extra=[("ship", "F", -11.5, 16, 0.65, 14.98)])
wall("CondoWallOcean", "x", 31.5, -38, 17, ext(17), [(17, PL, True)], caps="lo! hi!",
     holes=[(-36, -20.25, 0, GH), (-18.75, -2.25, 0, GH), (-0.75, 15, 0, GH)])
wall("CondoWallPrimaryOcean", "x", 16.5, 17, 38, ext(38), [(38, PL, True)], caps="hi!",
     holes=[(18, 36, 0, GH)])
wall("CondoWallGreatSide", "z", 16.5, -11.5, 31, [(31, PL, True)], [(16, PL, True), (31, ST, False)],
     holes=[door(-9.375, -4.875), (18, 30, 0, GH)])
wall("CondoWallCloset", "z", 16.5, -31, -12.5, [(-12.5, PW, True)], [(-12.5, PW, True)])
wall("CondoWallKitchen", "x", -12, -37, -4, [(-4, PL, True)], [(-16.5, MI, True), (-4, PL, True)], caps="hi",
     extra=[("tile", "F", -37, -21, 3.6, 8.4, 0.5, 1.6, "sea_aqua")])
wall("CondoWallBackEast", "x", -12, 5.5, 37, [(16.5, PL, True), (37, PL, True)],
     [(16.5, PW, True), (24.75, PW, True), (37, MI, True)], caps="lo",
     holes=[door(7.5, 12), door(18, 22.5), door(27, 31.5)],
     extra=[("tile", "B", 25.25, 37, 0, 5.25, 1.5, 0.75, "tile_bath", True)])
wall("CondoWallBedroom2", "z", -16.5, -31, -12.5, [(-12.5, MI, True)], [(-18.75, MI, True), (-12.5, PL, True)],
     holes=[door(-17.625, -13.125)],
     extra=[("tile", "B", -31, -26.5, 0, 11.0, 1.5, 0.75, "tile_bath", True),
            ("tile", "B", -26.5, -19.25, 0, 5.0, 1.5, 0.75, "tile_bath", True)])
wall("CondoWallBathHall", "x", -18.75, -16, -4, [(-4, PL, True)], [(-4, MI, True)], caps="hi",
     holes=[door(-10.5, -6)], extra=[("tile", "B", -16, -5, 0, 5.0, 1.5, 0.75, "tile_bath", True)])
wall("CondoWallBathEntry", "z", -4.5, -31, -19.25, [(-19.25, MI, True)], [(-19.25, PL, True)],
     extra=[("tile", "F", -31, -26.5, 0, 11.0, 1.5, 0.75, "tile_bath", True),
            ("tile", "F", -26.5, -19.25, 0, 5.0, 1.5, 0.75, "tile_bath", True),
            ("ship", "B", -31, -19.25, 0.65, 14.98)])
wall("CondoWallEntryLaundry", "z", 6, -31, -12.5, [(-12.5, PL, True)], [(-12.5, PW, True)],
     holes=[door(-28.5, -24)])
wall("CondoWallLaundryGear", "x", -22.5, 6.5, 16, [(16, PW, True)], [(16, PW, True)])
wall("CondoWallClosetEnsuite", "z", 24.75, -31, -12.5, [(-12.5, PW, True)], [(-12.5, MI, True)],
     extra=[("tile", "B", -31, -12.5, 0, 5.25, 1.5, 0.75, "tile_bath", True)])


# ------------------------------------------------------------------ doors (opening centre at x 0, wall line y 0)
def casing(a, w, h, sw="trim", faces=(-1, 1)):
    """Jamb liner + flat casings with a deeper head; w, h = clear opening."""
    x = w / 2
    for t, lo, hi in (("JL", (-x - J, -0.51, 0), (-x, 0.51, h + J)), ("JR", (x, -0.51, 0), (x + J, 0.51, h + J)),
                      ("JH", (-x, -0.51, h), (x, 0.51, h + J))):
        a.rbox(t, lo, hi, sw, bev=0.02)
    for s in faces:
        y0, y1 = sorted((0.47 * s, 0.66 * s))
        for t, lo, hi in (("CL", (-x - 0.5, y0, 0), (-x - 0.05, y1, h + 0.05)), ("CR", (x + 0.05, y0, 0), (x + 0.5, y1, h + 0.05))):
            a.rbox(f"{t}{s}", lo, hi, sw, bev=0.03)
        y0, y1 = sorted((0.47 * s, 0.7 * s))
        a.rbox(f"CH{s}", (-x - 0.6, y0, h + 0.05), (x + 0.6, y1, h + 0.62), sw, bev=0.03)


def lever(a, x, y, out, toward, tag):
    """Rose + lever handle on a face at y, pointing out (+-1), lever running toward (+-1)."""
    a.tube(f"Rose{tag}", (x, y - 0.02 * out, 3.9), (x, y + 0.07 * out, 3.9), 0.2, 0.18, "sea_iron", seg=20)
    a.tube(f"Neck{tag}", (x, y + 0.05 * out, 3.9), (x, y + 0.27 * out, 3.9), 0.065, 0.065, "sea_iron", seg=12)
    a.rbox(f"Lever{tag}", (min(x - 0.07 * toward, x + 0.75 * toward), min(y + 0.2 * out, y + 0.31 * out), 3.83),
           (max(x - 0.07 * toward, x + 0.75 * toward), max(y + 0.2 * out, y + 0.31 * out), 3.97), "sea_iron", bev=0.03, seg=2)


def group(a, start, role):
    """Join the parts made since `start` into one kept, non-colliding part."""
    import bpy
    obs = a.parts[start:]
    bpy.context.view_layer.update()
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs):
        bpy.ops.object.join()
    ob = obs[0]
    ob.name = ob.data.name = f"{a.name}_{role}"
    ob["keep"], ob["collide"] = True, False
    del a.parts[start + 1:]


DOOR_NOTE = "Clear 4.5 x 10. Leaf, LeafLever, LeafHinges turn about the pin at Blender x {x:.2f}, y {y:.2f}."
YF = -0.46          # the leaf's face on the swing side
for hand, s in (("L", -1), ("R", 1)):
    nm = f"CondoDoorInterior{hand}"
    with lib.asset(nm, CAT, collision=PCD, notes=DOOR_NOTE.format(x=s * 2.25, y=YF)) as a:
        casing(a, 4.5, DH)
        for t, lo, hi in (("SL", (-2.25, -0.17, 0), (-2.13, 0.05, DH)), ("SR", (2.13, -0.17, 0), (2.25, 0.05, DH)),
                          ("SH", (-2.13, -0.17, DH - 0.12), (2.13, 0.05, DH))):
            a.rbox(t, lo, hi, "trim", bev=0.02)
        # leaf: stiles, rails and three recessed panels, one kept mesh
        n0 = len(a.parts)
        L, Rr, y0, y1 = -2.21, 2.21, YF, YF + 0.28
        zs = [0.08, 0.95, 3.45, 4.0, 6.5, 7.05, 9.2, 9.94]
        a.rbox("StL", (L, y0, 0.08), (L + 0.62, y1, 9.94), "trim", bev=0.03)
        a.rbox("StR", (Rr - 0.62, y0, 0.08), (Rr, y1, 9.94), "trim", bev=0.03)
        for i in range(0, 8, 2):
            a.rbox(f"Rail{i}", (L + 0.6, y0 + 0.003, zs[i]), (Rr - 0.6, y1 - 0.003, zs[i + 1]), "trim", bev=0.03)
        for i in range(1, 7, 2):
            a.rbox(f"Panel{i}", (L + 0.6, y0 + 0.09, zs[i] - 0.03), (Rr - 0.6, y1 - 0.09, zs[i + 1] + 0.03), "trim")
        group(a, n0, "Leaf")
        a.parts[-1]["collide"] = True
        n0 = len(a.parts)
        for y, o in ((y0, -1), (y1, 1)):
            lever(a, -s * 1.9, y, o, s, f"{o}")
        a.rbox("Latch", (min(-s * 2.225, -s * 2.18), y0 + 0.07, 3.65), (max(-s * 2.225, -s * 2.18), y1 - 0.07, 4.15), "sea_iron")
        group(a, n0, "LeafLever")
        n0 = len(a.parts)
        for i, z in enumerate((0.9, 5.0, 9.0)):
            a.tube(f"Hinge{i}", (s * 2.225, YF - 0.02, z - 0.25), (s * 2.225, YF - 0.02, z + 0.25), 0.07, 0.07,
                   "sea_iron", seg=10, cap_round=0.5)
        group(a, n0, "LeafHinges")

with lib.asset("CondoFrontDoor", CAT, collision=PCD, notes="Clear 5.25 x 10, closed. Front = outside. Hinges at Blender x -2.62.") as a:
    casing(a, 5.25, DH)
    a.rbox("Saddle", (-2.62, -0.62, 0), (2.62, 0.62, 0.09), "steel_dk", bev=0.03)
    n0 = len(a.parts)
    y0, y1 = -0.16, 0.2
    # solid slab built round one tall frosted light
    for t, lo, hi in (("L", (-2.59, y0, 0.08), (0.75, y1, 9.95)), ("R", (1.45, y0, 0.08), (2.59, y1, 9.95)),
                      ("B", (0.74, y0, 0.1), (1.46, y1, 1.5)), ("T", (0.74, y0, 8.6), (1.46, y1, 9.95))):
        a.rbox(t, lo, hi, "sea_aqua", bev=0.025)
    for s, y in ((-1, y0), (1, y1)):     # four raised boards across the wide side
        for i in range(4):
            z = 0.55 + i * 2.32
            a.rbox(f"Bd{s}{i}", (-2.2, min(y - 0.01 * s, y + 0.055 * s), z), (0.4, max(y - 0.01 * s, y + 0.055 * s), z + 2.05),
                   "sea_aqua", bev=0.045)
    group(a, n0, "Leaf")
    a.parts[-1]["collide"] = True
    n0 = len(a.parts)
    for s, y in ((-1, y0), (1, y1)):
        ya, yb = sorted((y - 0.01 * s, y + 0.06 * s))
        for t, lo, hi in (("L", (0.68, ya, 1.43), (0.8, yb, 8.67)), ("R", (1.4, ya, 1.43), (1.52, yb, 8.67)),
                          ("B", (0.8, ya, 1.43), (1.4, yb, 1.55)), ("T", (0.8, ya, 8.55), (1.4, yb, 8.67))):
            a.rbox(f"Lt{t}{s}", lo, hi, "steel", bev=0.02)
    # outside: long pull bar; inside: lever; smart lock both sides
    a.tube("Pull", (2.05, y0 - 0.4, 2.6), (2.05, y0 - 0.4, 7.0), 0.08, 0.08, "steel", seg=16, cap_round=0.4)
    for z in (3.1, 6.5):
        a.tube(f"Post{z}", (2.05, y0 + 0.03, z), (2.05, y0 - 0.4, z), 0.055, 0.055, "steel", seg=12)
    group(a, n0, "LeafMetal")
    n0 = len(a.parts)
    lever(a, 2.1, y1, 1, -1, "In")
    for s, y in ((-1, y0), (1, y1)):
        ya, yb = sorted((y - 0.02 * s, y + 0.15 * s))
        a.rbox(f"Lock{s}", (1.86, ya, 7.35 if s < 0 else 4.7), (2.34, yb, 8.35 if s < 0 else 5.6), "sea_iron", bev=0.06, seg=2)
    for i, z in enumerate((1.0, 5.0, 9.0)):
        a.tube(f"Hinge{i}", (-2.6, y1 + 0.03, z - 0.3), (-2.6, y1 + 0.03, z + 0.3), 0.065, 0.065, "sea_iron", seg=10)
    group(a, n0, "LeafHardware")
    boxes(a, "CleanGlass", "frosted", [((0.74, -0.03, 1.48), (1.46, 0.05, 8.62))])


# ------------------------------------------------------------------ windows (front = outside, origin = sill level)
def window(name, w, h, lites, glass="condo_glass"):
    x = w / 2
    with lib.asset(name, CAT, notes=f"Fills a {w} x {h} hole; the sill level is {0.45} above the pivot.") as a:
        for t, lo, hi in (("L", (-x, -0.52, 0), (-x + 0.14, 0.52, h)), ("R", (x - 0.14, -0.52, 0), (x, 0.52, h)),
                          ("T", (-x, -0.52, h - 0.14), (x, 0.52, h)), ("B", (-x, -0.52, 0), (x, 0.52, 0.14))):
            a.rbox("Lin" + t, lo, hi, "trim", bev=0.015)
        # inside casing, stool and apron; thin outside surround with a sloped sill
        for t, lo, hi in (("L", (-x - 0.42, 0.47, -0.02), (-x + 0.04, 0.64, h + 0.02)), ("R", (x - 0.04, 0.47, -0.02), (x + 0.42, 0.64, h + 0.02)),
                          ("T", (-x - 0.5, 0.47, h - 0.04), (x + 0.5, 0.68, h + 0.45)), ("Ap", (-x - 0.36, 0.47, -0.45), (x + 0.36, 0.61, -0.08)),
                          ("Stool", (-x - 0.55, 0.3, -0.1), (x + 0.55, 0.88, 0.08))):
            a.rbox("In" + t, lo, hi, "trim", bev=0.03)
        for t, lo, hi in (("L", (-x - 0.3, -0.6, 0), (-x + 0.04, -0.46, h)), ("R", (x - 0.04, -0.6, 0), (x + 0.3, -0.46, h)),
                          ("T", (-x - 0.3, -0.6, h - 0.04), (x + 0.3, -0.46, h + 0.3)), ("S", (-x - 0.4, -0.75, -0.25), (x + 0.4, -0.4, 0.04))):
            a.rbox("Out" + t, lo, hi, "trim", bev=0.03)
        a0, a1, z0, z1 = -x + 0.13, x - 0.13, 0.13, h - 0.13
        lw = (a1 - a0) / lites
        for i in range(lites):
            p, q = a0 + i * lw, a0 + (i + 1) * lw
            for t, lo, hi in (("L", (p, -0.2, z0), (p + 0.24, 0.08, z1)), ("R", (q - 0.24, -0.2, z0), (q, 0.08, z1)),
                              ("B", (p + 0.2, -0.198, z0), (q - 0.2, 0.078, z0 + 0.26)), ("T", (p + 0.2, -0.198, z1 - 0.24), (q - 0.2, 0.078, z1))):
                a.rbox(f"Sa{t}{i}", lo, hi, "sea_iron", bev=0.03)
            boxes(a, f"CleanGlass{i + 1}", glass, [((p + 0.2, -0.08, z0 + 0.2), (q - 0.2, -0.03, z1 - 0.2))])
            m = (p + q) / 2                 # casement crank on the bottom rail
            a.rbox(f"Crank{i}", (m - 0.2, 0.05, z0 + 0.05), (m + 0.2, 0.17, z0 + 0.2), "sea_iron", bev=0.03)
            a.tube(f"CrankArm{i}", (m, 0.13, z0 + 0.13), (m + 0.33, 0.25, z0 + 0.2), 0.035, 0.03, "sea_iron", seg=8, cap_round=0.6)


window("CondoWindow6", 6.0, WH, 2)
window("CondoWindow5", 5.25, WH, 2)
window("CondoWindow4", 4.5, WH, 2)
window("CondoWindowFrosted4", 3.75, WH, 1, "frosted")
window("CondoWindowHigh4", 3.75, WT - 7.9, 1)


# ------------------------------------------------------------------ glass walls (front = outside)
def glass_wall(name, w, n, slide):
    """Dark aluminium frame. slide: lapped sliding panels with pulls; otherwise fixed lights between mullions."""
    x, h = w / 2, GH
    with lib.asset(name, CAT, collision=PCD, notes=f"Fills a {w} x {GH} hole. One CleanGlass per pane.") as a:
        fr = [("L", (-x, -0.54, 0), (-x + 0.28, 0.54, h)), ("R", (x - 0.28, -0.54, 0), (x, 0.54, h)),
              ("T", (-x + 0.26, -0.54, h - 0.3), (x - 0.26, 0.54, h)), ("B", (-x + 0.26, -0.54, 0), (x - 0.26, 0.54, 0.12))]
        for t, lo, hi in fr:
            a.rbox("Fr" + t, lo, hi, "sea_iron", bev=0.03)
        for s in (-1, 1):       # thin flange lapping the wall face
            y0, y1 = sorted((0.48 * s, 0.57 * s))
            for t, lo, hi in (("L", (-x - 0.12, y0, 0), (-x + 0.1, y1, h + 0.12)), ("R", (x - 0.1, y0, 0), (x + 0.12, y1, h + 0.12)),
                              ("T", (-x + 0.08, y0, h - 0.1), (x - 0.08, y1, h + 0.12))):
                a.rbox(f"Fl{t}{s}", lo, hi, "sea_iron", bev=0.02)
        a0, a1 = -x + 0.26, x - 0.26
        if slide:
            for y in (-0.2, 0.2):
                a.rbox(f"Track{y}", (a0, y - 0.04, 0.1), (a1, y + 0.04, 0.2), "steel_dk", bev=0.015)
        lap = 0.3 if slide else 0.0
        pw = (a1 - a0 + lap * (n - 1)) / n
        for i in range(n):
            p = a0 + i * (pw - lap)
            q = p + pw
            y = (0.2 if i % 2 else -0.2) if slide else 0.0
            st = 0.3 if slide else 0.14
            d = 0.13
            z0, z1 = 0.17 if slide else 0.1, h - 0.27
            for t, lo, hi in (("L", (p, y - d, z0), (p + st, y + d, z1)), ("R", (q - st, y - d, z0), (q, y + d, z1)),
                              ("B", (p + st - 0.03, y - d + 0.003, z0), (q - st + 0.03, y + d - 0.003, z0 + 0.42)),
                              ("T", (p + st - 0.03, y - d + 0.003, z1 - 0.3), (q - st + 0.03, y + d - 0.003, z1))):
                a.rbox(f"P{t}{i}", lo, hi, "sea_iron", bev=0.03)
            boxes(a, f"CleanGlass{i + 1}", "condo_glass", [((p + st - 0.03, y - 0.03, z0 + 0.38), (q - st + 0.03, y + 0.03, z1 - 0.27))])
            if slide and i % 2:         # recessed-style pull on the inside track panels
                a.rbox(f"PullPlate{i}", (p + 0.05, y + d - 0.01, 3.4), (p + 0.25, y + d + 0.04, 5.2), "steel_dk", bev=0.02)
                a.sweep(f"Pull{i}", [(p + 0.15, y + d + 0.02, 3.65), (p + 0.15, y + d + 0.24, 3.85),
                                     (p + 0.15, y + d + 0.24, 4.75), (p + 0.15, y + d + 0.02, 4.95)], 0.045, "steel_dk", res=4)


glass_wall("CondoGlassSlider16", 15.75, 3, True)
glass_wall("CondoGlassFixed17", 16.5, 3, False)
glass_wall("CondoGlassCorner12", 12.0, 2, False)
glass_wall("CondoGlassPrimary18", 18.0, 4, True)


# ------------------------------------------------------------------ floors: 1.0 thick, top = finish
def tile_floor(name, X0, X1, Z0, Z1, tw, td, pick, grout="grout", bond=False):
    """pick(i, j) -> swatch. Map rectangle; local x = map x, local y = -map z."""
    w, d = X1 - X0, Z1 - Z0
    nx, ny = round(w / tw), round(d / td)
    sx, sy, g = w / nx, d / ny, 0.03
    with lib.asset(name, CAT, notes="1.0 thick: the top is the finish, put it at floor level.") as a:
        boxes(a, "Bed", grout, [((-w / 2, -d / 2, 0), (w / 2, d / 2, 0.96))])
        by = {}
        for j in range(ny):
            off = sx / 2 if bond and j % 2 else 0
            for i in range(-1 if off else 0, nx):
                p, q = max(-w / 2, -w / 2 + i * sx + off), min(w / 2, -w / 2 + (i + 1) * sx + off)
                by.setdefault(pick(i, j), []).append(((p + g, -d / 2 + j * sy + g, 0.94), (q - g, -d / 2 + (j + 1) * sy - g, 1.0)))
        for k, (sw, items) in enumerate(sorted(by.items(), key=lambda e: -len(e[1]))):
            shells(a, "CleanFloor" + ("" if k == 0 else "ABCD"[k]), sw, items, "z-", keep=True, collide=True)
    put(name, (X0 + X1) / 2, -1.0, (Z0 + Z1) / 2, 180)


def plank_floor(name, X0, X1, Z0, Z1, board=0.9):
    w, d = X1 - X0, Z1 - Z0
    n = round(w / board)
    cw = w / n
    with lib.asset(name, CAT, notes="1.0 thick: the top is the finish, put it at floor level.") as a:
        boxes(a, "Bed", "wood_dk", [((-w / 2, -d / 2, 0), (w / 2, d / 2, 0.96))])
        A, B = [], []
        for c in range(n):
            y, k = -d / 2, 0
            while y < d / 2 - 0.01:
                e = y + (1.5 + 6 * h01(c, 7, 2) if k == 0 else 5 + 5 * h01(c, k, 1))
                e = d / 2 if e > d / 2 - 1.2 else e
                (B if h01(c, k, 4) < 0.38 else A).append(((-w / 2 + c * cw + 0.012, y + 0.012, 0.94), (-w / 2 + (c + 1) * cw - 0.012, e - 0.012, 1.0)))
                y, k = e, k + 1
        shells(a, "CleanFloor", "condo_oak", A, "z-", keep=True, collide=True)
        shells(a, "CleanFloorB", "condo_oak_b", B, "z-", keep=True, collide=True)
    put(name, (X0 + X1) / 2, -1.0, (Z0 + Z1) / 2, 180)


trav = lambda s: lambda i, j: "condo_trav_b" if h01(i + 40, j + 7, s) < 0.3 else "condo_trav"
tile_floor("CondoFloorGreat", -37.5, 16.5, -12, 31.5, 3, 3, trav(1))
tile_floor("CondoFloorHall", -16.5, -4.5, -18.75, -12, 3, 3, trav(2))
tile_floor("CondoFloorEntry", -4.5, 6, -31.5, -12, 3, 3, trav(3))
plank_floor("CondoFloorBedroom2", -37.5, -16.5, -31.5, -12)
plank_floor("CondoFloorPrimary", 16.5, 37.5, -12, 16.5)
plank_floor("CondoFloorCloset", 16.5, 24.75, -31.5, -12)
tile_floor("CondoFloorBath2", -16.5, -4.5, -31.5, -18.75, 1.5, 1.5, lambda i, j: "sea_aqua" if (i + j) % 2 else "tile_bath")
tile_floor("CondoFloorEnsuite", 24.75, 37.5, -31.5, -12, 3, 1.5, lambda i, j: "tile", bond=True)
tile_floor("CondoFloorLaundry", 6, 16.5, -31.5, -22.5, 1.5, 1.5, lambda i, j: "tile")
tile_floor("CondoFloorGear", 6, 16.5, -22.5, -12, 1.5, 1.5, lambda i, j: "tile")


# ------------------------------------------------------------------ ceilings
def sheet(bm, outer, hole, z0, z1):
    """Flat sheet between z0 and z1 with one hole, sides included. outer CCW, hole any order."""
    loops = [outer, hole] if hole else [outer]
    flat = [p for l in loops for p in l]
    tris = tessellate_polygon([[Vector((x, y, 0)) for x, y in l] for l in loops])
    lo = [bm.verts.new((x, y, z0)) for x, y in flat]
    hi = [bm.verts.new((x, y, z1)) for x, y in flat]
    for t in tris:
        bm.faces.new([hi[i] for i in t])
        bm.faces.new([lo[i] for i in reversed(t)])
    k = 0
    for l in loops:
        for i in range(len(l)):
            j = (i + 1) % len(l)
            bm.faces.new((lo[k + i], lo[k + j], hi[k + j], hi[k + i]))
        k += len(l)


def rect(X0, X1, Z0, Z1, cx=0, cz=0):
    return [(X0 - cx, -(Z1 - cz)), (X1 - cx, -(Z1 - cz)), (X1 - cx, -(Z0 - cz)), (X0 - cx, -(Z0 - cz))]


def ceiling(name, X0, X1, Z0, Z1):
    cx, cz = (X0 + X1) / 2, (Z0 + Z1) / 2
    with lib.asset(name, CAT, notes="Drywall with the roof deck over it. Bottom at 15.") as a:
        mesh(a, "Drywall", "ceiling", lambda bm: sheet(bm, rect(X0, X1, Z0, Z1, cx, cz), None, 0, 0.18))
        boxes(a, "Deck", "condo_joist", [((X0 - cx, -(Z1 - cz), 0.18), (X1 - cx, -(Z0 - cz), 2.2))], collide=False)
        boxes(a, "Roof", "shingle", [((X0 - cx, -(Z1 - cz), 2.2), (X1 - cx, -(Z0 - cz), 2.4))], collide=False)
    put(name, cx, H, cz, 180)


ceiling("CondoCeilingBack", -37.5, 37.5, -31.5, -12)
ceiling("CondoCeilingPrimary", 16.5, 37.5, -12, 16.5)

GX, GZ = -10.5, 9.75       # great room centre
PLAN = [(11.3, 22.2), (14, 20.6), (17, 21.4), (21, 19.6), (25.5, 21), (30, 19.9), (33.8, 22), (33.2, 25), (34.2, 28.5),
        (33, 32.4), (28, 31.8), (24, 33), (19, 31.9), (14.5, 32.8), (11.4, 31.2), (12, 27)]     # plan feet
HOLE = [(x * 1.5 - 37.5 - GX, -(y * 1.5 - 31.5 - GZ)) for x, y in PLAN]     # local x, y (runs clockwise seen from +z?)
HC = (sum(p[0] for p in HOLE) / 16, sum(p[1] for p in HOLE) / 16)


def torn(off, amp, sub, seed):
    """The plan's hole pushed out by off, each edge broken into sub bits that jump in and out by amp."""
    out = []
    n = len(HOLE)
    for i in range(n):
        (x0, y0), (x1, y1) = HOLE[i], HOLE[(i + 1) % n]
        for k in range(sub):
            t = (k + (0.35 * (h01(i, k, seed) - 0.5) if k else 0)) / sub
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            dx, dy = x - HC[0], y - HC[1]
            m = math.hypot(dx, dy)
            o = off + amp * (h01(i, k, seed + 5) - 0.5) * 2
            out.append((x + dx / m * o, y + dy / m * o))
    return out


def crossings(poly, x):
    ys = []
    for i in range(len(poly)):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % len(poly)]
        if (x0 <= x) != (x1 <= x):
            ys.append(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
    return sorted(ys)


def strip(a, role, sw, base, ang, path, widths, thick, seed=0, keep=False):
    """A bent slab: path = [(distance along ang from base, z), ...], one width per path point."""
    d, n = (math.cos(ang), math.sin(ang)), (-math.sin(ang), math.cos(ang))

    def build(bm):
        rows = []
        for i, ((s, z), w) in enumerate(zip(path, widths)):
            i0, i1 = max(0, i - 1), min(len(path) - 1, i + 1)
            ts, tz = path[i1][0] - path[i0][0], path[i1][1] - path[i0][1]
            m = math.hypot(ts, tz) or 1
            ns, nz = -tz / m, ts / m
            row = []
            for side, o in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                e = w / 2 * side * (1 + 0.16 * (h01(i, side + 3, seed) - 0.5))
                s2, z2 = s + ns * o * thick / 2, z + nz * o * thick / 2
                row.append(bm.verts.new((base[0] + d[0] * s2 + n[0] * e, base[1] + d[1] * s2 + n[1] * e, z2)))
            rows.append(row)
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(4):
                bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
        bm.faces.new(rows[0])
        bm.faces.new(list(reversed(rows[-1])))
    return mesh(a, role, sw, build, collide=False, keep=keep)


def joist(bm, x, y0, y1, rag0, rag1, seed, z0=0.18, z1=1.95, t=0.17):
    """Framing lumber along y; a snapped end is a comb of splinters."""
    def end(y, s, rag):
        if not rag:
            return [(y, z0), (y, z1)]
        m, lean, pts = 6 + int(4 * h01(seed, 71)), 1.1 * (h01(seed, 72) - 0.5), []
        for i in range(m + 1):       # long splinters and short breaks at uneven heights, sloping with the snap
            f = (i + (0.7 * (h01(i, seed, 73) - 0.5) if 0 < i < m else 0)) / m
            tooth = h01(i, seed, 74) ** 1.6 * 1.3 if i % 2 else 0.12 * h01(i, seed, 75)
            pts.append((y + s * rag * (tooth - 0.4 + lean * (f - 0.5)), z0 + (z1 - z0) * f))
        return pts
    prof = end(y0, -1, rag0)[::-1] + end(y1, 1, rag1)
    A = [bm.verts.new((x - t, y, z)) for y, z in prof]
    B = [bm.verts.new((x + t, y, z)) for y, z in prof]
    tris = tessellate_polygon([[Vector((y, z, 0)) for y, z in prof]])
    for tr in tris:
        bm.faces.new([A[i] for i in tr])
        bm.faces.new([B[i] for i in reversed(tr)])
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        bm.faces.new((A[i], A[j], B[j], B[i]))


with lib.asset("CondoCeilingBroken", CAT, collision=PCD,
               notes="Great room ceiling and roof with the hole the van fell through. Bottom of the drywall at 15.") as a:
    room = rect(-37.5, 16.5, -12, 31.5, GX, GZ)
    dry = torn(0.75, 0.42, 5, 1)
    mesh(a, "Drywall", "ceiling", lambda bm: sheet(bm, room, dry, 0, 0.18))
    # the torn edge shows paper and gypsum
    lip = [(x + (HC[0] - x) * 0.018, y + (HC[1] - y) * 0.018) for x, y in dry]

    def ring(bm, inner, outer, z0, z1):
        n = len(inner)
        V = [[bm.verts.new((x, y, z)) for x, y in l] for l, z in ((inner, z0), (outer, z0), (outer, z1), (inner, z1))]
        for i in range(n):
            j = (i + 1) % n
            for k in range(4):
                bm.faces.new((V[k][i], V[k][j], V[(k + 1) % 4][j], V[(k + 1) % 4][i]))
    mesh(a, "Gypsum", "condo_gyp", lambda bm: ring(bm, lip, [(x - (HC[0] - x) * 0.006, y - (HC[1] - y) * 0.006) for x, y in dry], 0.045, 0.15), collide=False)
    # rain stain, a hair under the drywall, wide and narrow in turns
    far = []
    for i, (x, y) in enumerate(dry):
        dx, dy = x - HC[0], y - HC[1]
        m = math.hypot(dx, dy)
        o = 1.0 + 0.55 * math.sin(i * 0.42) + 0.4 * math.sin(i * 0.95 + 1)
        far.append((x + dx / m * o, y + dy / m * o))
    mesh(a, "Stain", "condo_stain", lambda bm: ring(bm, [(x - (HC[0] - x) * 0.002, y - (HC[1] - y) * 0.002) for x, y in dry], far, -0.012, 0.02), collide=False)

    # cracks running out from the hole
    def cracks(bm):
        for c, i in enumerate(range(4, 80, 9)):
            x, y = dry[i]
            dx, dy = x - HC[0], y - HC[1]
            m = math.hypot(dx, dy)
            ang = math.atan2(dy, dx) + 0.5 * (h01(c, 2) - 0.5)
            pts = [(x - dx / m * 0.1, y - dy / m * 0.1)]
            for k in range(5):
                ang += 1.1 * (h01(c, k, 8) - 0.5)
                pts.append((pts[-1][0] + 0.6 * math.cos(ang), pts[-1][1] + 0.6 * math.sin(ang)))
            hx, hy = 21.0 + 5.5, 21.2     # stay inside the room
            pts = [(max(-hx, min(hx, px)), max(-hy, min(hy, py))) for px, py in pts]
            for k, ((ax, ay), (bx, by)) in enumerate(zip(pts, pts[1:])):
                l = math.hypot(bx - ax, by - ay)
                if l < 0.05:
                    continue
                ux, uy = -(by - ay) / l, (bx - ax) / l
                w0, w1 = 0.028 * (1 - k / 5), 0.028 * (1 - (k + 1) / 5) + 0.002
                q = [(ax + ux * w0, ay + uy * w0), (ax - ux * w0, ay - uy * w0), (bx - ux * w1, by - uy * w1), (bx + ux * w1, by + uy * w1)]
                lo = [bm.verts.new((*p, -0.022)) for p in q]
                hi = [bm.verts.new((*p, 0.01)) for p in q]
                bm.faces.new(lo)
                bm.faces.new(list(reversed(hi)))
                for e in range(4):
                    f = (e + 1) % 4
                    bm.faces.new((lo[e], lo[f], hi[f], hi[e]))
    mesh(a, "Cracks", "canvas_dk", cracks, collide=False)

    # joists on a 2.25 grid, snapped where the van came through
    def joists(bm):
        Y0, Y1 = -21.75, 21.75
        for k in range(25):
            x = -27 + 0.3 + k * 2.225
            ys = crossings(HOLE, x)
            if len(ys) < 2:
                joist(bm, x, Y0, Y1, 0, 0, k)
                continue
            lo, hi = ys[0], ys[-1]
            in0, in1 = 0.3 + 1.7 * h01(k, 21) ** 2, 0.3 + 1.7 * h01(k, 33) ** 2
            joist(bm, x, Y0, lo + in0, 0, 0.8 + 0.7 * h01(k, 3), k)
            joist(bm, x, hi - in1, Y1, 0.8 + 0.7 * h01(k, 4), 0, k + 50)
        # rim boards close the cavity on the rooms' sides
        from cafe_geo import add_box
        for lo, hi in (((-27, 21.45, 0.18), (27, 21.75, 1.95)), ((-27, -21.75, 0.18), (27, -21.45, 1.95)),
                       ((-27, -21.45, 0.18), (-26.86, 21.45, 1.95)), ((26.86, -21.45, 0.18), (27, 21.45, 1.95))):
            add_box(bm, lo, hi)
    mesh(a, "Joists", "condo_joist", joists, collide=False)
    mesh(a, "Sheathing", "condo_osb", lambda bm: sheet(bm, room, torn(-0.1, 0.55, 4, 2), 1.95, 2.2), collide=False)
    mesh(a, "Shingles", "shingle", lambda bm: sheet(bm, room, torn(0.25, 0.35, 6, 3), 2.2, 2.4), collide=False)

    def edge(i):
        """Hole edge point i of the drywall and the direction into the hole."""
        x, y = dry[i % len(dry)]
        return (x, y), math.atan2(HC[1] - y, HC[0] - x)

    # drywall flaps hanging by their paper
    for c, (i, w, l) in enumerate(((8, 2.6, 2.4), (27, 3.2, 1.7), (44, 2.2, 2.8), (58, 3.0, 2.0), (71, 2.4, 2.5))):
        b, ang = edge(i)
        drop = 0.75 + 0.35 * h01(c, 9)
        strip(a, f"Flap{c}", "drywall", b, ang, [(-0.25, 0.08), (0.12, 0.04), (0.12 + l * math.cos(drop) * 0.5, -l * math.sin(drop) * 0.5),
                                                  (0.12 + l * math.cos(drop + 0.1), -l * math.sin(drop + 0.1))],
              [w, w, w * 0.8, w * (0.25 + 0.3 * h01(c, 6))], 0.16, seed=c)
    # insulation batts sagging out of the cavity between joists
    for c, (k, top, l) in enumerate(((8, True, 1.5), (11, False, 2.1), (14, True, 0.9), (18, False, 1.3), (21, True, 2.3))):
        x = -27 + 0.3 + (k + 0.5) * 2.225
        ys = crossings(HOLE, x)
        y, ang = (ys[-1], -math.pi / 2) if top else (ys[0], math.pi / 2)
        ctrl = [(-4.5, 1.0), (-2.2, 1.0), (-0.9, 0.95), (-0.1, 0.62), (0.4, 0.0), (0.62, -0.35 * l), (0.6, -0.7 * l), (0.45, -l)]
        path = smooth_profile(ctrl, per_seg=2)
        wid = [(1.93 if q < 7 else 1.8 - 0.045 * (q - 7) ** 1.5) * (0.93 + 0.14 * h01(q, c, 6)) for q in range(len(path))]
        for lay, (sw, dz, th, cut) in enumerate((("condo_insul", 0.0, 0.42, 0), ("condo_kraft", -0.24, 0.05, 3))):
            pts = path[:len(path) - cut]          # fluffy batt with its kraft paper, torn off shorter
            strip(a, f"Batt{c}{lay}", sw, (x, y), ang, [(p - 0.9 * max(0, -dz) * (q > 7), z + dz * (q <= 7)) for q, (p, z) in enumerate(pts)],
                  wid[:len(pts)], th, seed=c + 11 + lay)
    # shingle strips and a bent flashing edge folding down over the sheathing
    for c, i in enumerate((3, 18, 33, 50, 64, 76)):
        b, ang = edge(i)
        s0 = 0.75
        strip(a, f"Peel{c}", "shingle", b, ang, [(s0 - 1.6, 2.34), (s0 + 0.1, 2.3), (s0 + 0.55, 2.05), (s0 + 0.75, 1.45 - 0.4 * h01(c, 4))],
              [1.5, 1.5, 1.45, 1.2], 0.1, seed=c + 30)
    # loose cables, with the junction box the fan hung from
    (bx, by), ang = edge(20)
    a.sweep("Cable0", [(bx - math.cos(ang) * 1.6, by - math.sin(ang) * 1.6, 2.0), (bx, by, 0.7), (bx + 0.7 * math.cos(ang), by + 0.7 * math.sin(ang), -0.9),
                       (bx + 0.5 * math.cos(ang) + 0.3, by + 0.5 * math.sin(ang), -2.6)], 0.045, "canvas_dk", res=6)
    a.rbox("JBox", (bx + 0.5 * math.cos(ang) + 0.05, by + 0.5 * math.sin(ang) - 0.25, -3.05),
           (bx + 0.5 * math.cos(ang) + 0.55, by + 0.5 * math.sin(ang) + 0.25, -2.55), "steel_dk", bev=0.05)
    (bx, by), ang = edge(52)
    a.sweep("Cable1", [(bx - math.cos(ang) * 1.6, by - math.sin(ang) * 1.6, 2.0), (bx, by, 0.75), (bx + 0.9 * math.cos(ang), by + 0.9 * math.sin(ang), -0.6),
                       (bx + 0.6 * math.cos(ang), by + 0.6 * math.sin(ang) + 0.4, -1.9)], 0.045, "canvas_dk", res=6)
    for ob in a.parts:
        if ob["swatch"] in ("canvas_dk", "steel_dk"):
            ob["collide"] = False
put("CondoCeilingBroken", GX, H, GZ, 180)

with lib.asset("CondoDownlight", CAT, notes="Recessed light. Its flange sits against the ceiling: top at 15.05.") as a:
    a.lathe("Trim", [(0.3, 0.16), (0.3, 0.03), (0.36, 0), (0.48, 0), (0.52, 0.04), (0.52, 0.16)], "trim", seg=28, closed=True)
    a.lathe("Bulb", [(0, 0.07), (0.31, 0.07), (0.31, 0.14), (0, 0.14)], "bulb", seg=24)
    a.light("Bulb", brightness=0.28, range_=16, color="FFE9CC")


# ------------------------------------------------------------------ outside: parapet and slab edge
# outer wall faces, going round the L (map coordinates)
def band(name, z0, z1, inner, outer, sw, coping, notes):
    """A band standing between `inner` and `outer` studs from the outer wall face, round the whole L."""
    xs = dict(w=-38, e=38, n=-32, s=32, sp=17, xg=17)
    i, o = inner, outer
    segs = [((xs["w"] - o, xs["n"] - o), (xs["e"] + o, xs["n"] - i)), ((xs["w"] - o, xs["n"] - i), (xs["w"] - i, xs["s"] + i)),
            ((xs["e"] + i, xs["n"] - i), (xs["e"] + o, xs["sp"] + i)), ((xs["w"] - o, xs["s"] + i), (xs["xg"] + o, xs["s"] + o)),
            ((xs["xg"] + i, xs["sp"] + i), (xs["xg"] + o, xs["s"] + i)), ((xs["xg"] + o, xs["sp"] + i), (xs["e"] + o, xs["sp"] + o))]
    with lib.asset(name, CAT, collision=PCD, notes=notes) as a:
        boxes(a, "Band", sw, [((x0, -Z1, z0), (x1, -Z0, z1)) for (x0, Z0), (x1, Z1) in segs])
        if coping:
            boxes(a, "Coping", "trim", [((x0 - 0.12, -Z1 - 0.12, z1 - 0.02), (x1 + 0.12, -Z0 + 0.12, z1 + 0.22)) for (x0, Z0), (x1, Z1) in segs], collide=False)
    put(name, 0, 0, 0, 180)


band("CondoParapet", H, 18.6, -1.0, 0.0, ST, True, "Roof parapet on top of the outside walls (15 to 18.8).")
band("CondoSlabEdge", -1.7, -0.02, -0.5, 1.1, "concrete", False, "Floor slab edge and ledge outside the walls.")

# ------------------------------------------------------------------ where the openings and lights go
put("CondoFrontDoor", 0.375, 0, -31.5, 0)
for nm, X, Z, yaw, room_ in (("L", -8.25, -18.75, 0, "Bath2"), ("L", 6, -26.25, -90, "Laundry"), ("L", 16.5, -7.125, -90, "Primary"),
                             ("R", -16.5, -15.375, 90, "Bedroom2"), ("R", 9.75, -12, 0, "Gear"), ("R", 20.25, -12, 0, "Closet"),
                             ("R", 29.25, -12, 0, "Ensuite")):
    put("CondoDoorInterior" + nm, X, 0, Z, yaw, room_)
for nm, X, Y, Z, yaw in (("CondoWindow6", -27, WS, -31.5, 0), ("CondoWindowHigh4", 10.125, 7.9, -31.5, 0),
                         ("CondoWindow5", -37.5, WS, -24.375, 90), ("CondoWindow6", -37.5, WS, -3, 90),
                         ("CondoWindowFrosted4", 37.5, WS, -23.625, -90), ("CondoWindow4", 37.5, WS, -6.75, -90),
                         ("CondoGlassSlider16", -28.125, 0, 31.5, 180), ("CondoGlassFixed17", -10.5, 0, 31.5, 180),
                         ("CondoGlassSlider16", 7.125, 0, 31.5, 180), ("CondoGlassPrimary18", 27, 0, 16.5, 180),
                         ("CondoGlassCorner12", 16.5, 0, 24, -90)):
    put(nm, X, Y, Z, yaw)
for X, Z in ((-31, -6), (-25, -6), (-30, 24), (-24, 24), (-9, 26), (4, 26), (0.75, -8), (12, -8),       # great room
             (-27, -21), (-10.5, -23), (-10.5, -15.4), (0.75, -26), (0.75, -18), (9.5, -26), (11, -17), (20, -21),
             (30, -20), (34, -28), (22, -6), (32, -6), (22, 10), (32, 10)):
    put("CondoDownlight", X, H - 0.12, Z, 180)

with open(os.path.join(lib.out, "placement.luau"), "w", encoding="utf-8") as fh:
    fh.write("-- asset|x|y|z|yaw|tag, pivots relative to the map centre (floor top = 0)\nreturn [[\n" +
             "\n".join(f"{n}|{x:.3f}|{y:.3f}|{z:.3f}|{w}|{t}" for n, x, y, z, w, t in PLACE) + "\n]]\n")
lib.finish()
