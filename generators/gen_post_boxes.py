"""Post office PO boxes and lockers: PO box banks, single boxes, end trim / top cap, parcel lockers, key, sign.

Generic town post office (no real postal service names, logos or official colours). Front = -Y, 1 unit = 1 stud.

Brief
- Banks (every PostBoxBank* / PostParcelLocker*): 4.0 wide (X) x 1.6 deep (Y) x 8.0 tall (Z), 0.8 plinth, pivot
  bottom centre, front face at y = -0.8. They butt side by side every 4.0 studs into the kit_post wall cut-out.
  Silhouette: a tall flat cabinet face tiled with a grid of small doors, frame stiles each side, kick base.
  Construction: full-depth side stiles + top panel + plinth (frame swatch) wrap a black back box; doors are thin
  chamfered plates recessed 0.055 behind the frame face with 0.035 shadow gaps, hardware stands proud to y = -0.8.
  Door field: x -1.86..1.86, z 0.86..7.82 (6.96 tall).
  * Modern (brushed aluminium): steel doors in a steel_dk frame, black kick, chrome keyed lock + black number label.
  * Vintage (brass): brass doors in a walnut frame on a dark wood plinth; each door has a combination dial, a
    small dark-glass window and a black number plate.
  Door sizes: small 0.93 x 0.87 (8 rows) or 0.93 x 0.58 (12 rows), medium 1.86 x 1.16, large 1.86 x 2.32, mixed
  = 4 small rows + 2 medium rows + 1 large row. Non-moving bank doors are merged per swatch (tris budget).
- Single boxes (PostBoxSingle / PostBoxSingleOpen / PostBoxDoorBrass / PostBoxDoorBrassOpen): one compartment
  0.93 wide x 0.87 tall x 1.6 deep (the PostBoxBankSmall8 cell) with an openable door: kept parts named
  <Asset>_Door* hinge together on the left edge; notes give the hinge line.
- PostBoxEndTrim(Wood) 0.3 x 1.66 x 8.0 pilaster for the bank ends; PostBoxTopCap(Wood) 4.0 long cornice that sits
  on a bank top (pivot = bank top, z = 8.0).
- PostParcelLocker: 7 big aluminium doors (key locks, pulls) over divided compartments; PostParcelLockerSmart:
  7 doors with status LEDs, a touchscreen module and a plain blue header. Doors are kept, openable parts.
- PostBoxKey: small brass PO box key lying flat, held item (grip at the bow).
- PostBoxLobbySign: wall sign "BOX LOBBY / OPEN 24 HOURS", white letters on plain blue.
Budget: banks <= 4,000 tris, key <= 600, sign <= 2,500.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R, bbox  # noqa: E402


class _NS:
    pass


# Text + part helpers copied from gen_cinema_signs / gen_bath (importing those modules pulls in their palettes).
cs = _NS()


def no_collide(a, *roles):
    for ob in a.parts:
        if not roles or any(ob.name.endswith("_" + r) for r in roles):
            ob["collide"] = False


def join_parts(a, obs):
    gone = {id(o) for o in obs[1:]}
    a.parts = [p for p in a.parts if id(p) not in gone]
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs):
        bpy.ops.object.join()


def area2(poly):
    return sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly))) / 2


def offset_closed(poly, c):
    """Mitred inward offset of a CCW polygon by c."""
    out = []
    n = len(poly)
    for i in range(n):
        a, p, b = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
        e1, e2 = (p - a).normalized(), (b - p).normalized()
        n1, n2 = Vector((-e1.y, e1.x)), Vector((-e2.y, e2.x))
        m = n1 + n2
        m = m.normalized() if m.length > 1e-6 else n1
        k = max(m.dot(n1), 0.35)
        out.append(tuple(p + m * (c / k)))
    return out


def prism(a, role, poly, d, c, swatch, M, both=False, keep=False):
    """Polygon (x, z) extruded from local y = 0 to y = -d, chamfered by c on the front edge (and the back edge
    when both=True, which also caps the back). Without both the back stays open (it sits on a surface)."""
    if area2(poly) < 0:
        poly = poly[::-1]
    inner = offset_closed(poly, c)
    if both:
        rings = [(inner, 0.0), (poly, -c), (poly, -(d - c)), (inner, -d)]
    else:
        rings = [(poly, 0.0), (poly, -(d - c)), (inner, -d)]
    bm = bmesh.new()
    loops = [[bm.verts.new(M @ Vector((x, y, z))) for x, z in pts] for pts, y in rings]
    n = len(poly)
    for j in range(len(loops) - 1):
        A, B = loops[j], loops[j + 1]
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((A[i], A[i2], B[i2], B[i]))
    bm.faces.new(loops[-1])
    if both:
        bm.faces.new(list(reversed(loops[0])))
    return a._finish(role, bm, swatch, keep=keep, recalc=False)


# stroke centrelines in a unit box (0..1 across the centreline span, 0..1 up); width factor per glyph
GLYPHS = {
    "B": (1.0, [[(0, 0), (0, 1), (0.72, 1), (0.95, 0.84), (0.95, 0.68), (0.74, 0.52), (0, 0.52)],
                [(0.5, 0.52), (0.78, 0.52), (1, 0.36), (1, 0.16), (0.78, 0), (0, 0)]]),
    "C": (0.95, [[(1, 1), (0.25, 1), (0, 0.78), (0, 0.22), (0.25, 0), (1, 0)]]),
    "E": (0.85, [[(1, 1), (0, 1), (0, 0), (1, 0)], [(0, 0.52), (0.78, 0.52)]]),
    "G": (1.0, [[(1, 0.84), (1, 1), (0.25, 1), (0, 0.78), (0, 0.22), (0.25, 0), (1, 0), (1, 0.48), (0.55, 0.48)]]),
    "I": (0.0, [[(0.5, 0), (0.5, 1)]]),
    "K": (1.0, [[(0, 0), (0, 1)], [(1, 1), (0.02, 0.36)], [(0.36, 0.6), (1, 0)]]),
    "M": (1.25, [[(0, 0), (0, 1), (0.5, 0.42), (1, 1), (1, 0)]]),
    "N": (1.0, [[(0, 0), (0, 1), (1, 0), (1, 1)]]),
    "O": (1.0, [[(0.5, 0), (0.25, 0), (0, 0.22), (0, 0.78), (0.25, 1), (0.5, 1)],
                [(0.5, 1), (0.75, 1), (1, 0.78), (1, 0.22), (0.75, 0), (0.5, 0)]]),
    "R": (1.0, [[(0, 0), (0, 1), (0.74, 1), (1, 0.82), (1, 0.68), (0.76, 0.5), (0, 0.5)], [(0.5, 0.5), (1, 0)]]),
    "S": (0.95, [[(1, 1), (0.22, 1), (0, 0.82), (0, 0.66), (0.22, 0.5), (0.78, 0.5), (1, 0.34), (1, 0.18),
                  (0.78, 0), (0, 0)]]),
    "T": (0.95, [[(0, 1), (1, 1)], [(0.5, 1), (0.5, 0)]]),
    "V": (1.05, [[(0, 1), (0.5, 0), (1, 1)]]),
    "Y": (1.05, [[(0, 1), (0.5, 0.46), (1, 1)], [(0.5, 0.52), (0.5, 0)]]),
    "1": (0.55, [[(0, 0.76), (0.62, 1), (0.62, 0)]]),
    " ": (0.55, []),
}


def glyph_width(ch, W, s):
    f = GLYPHS[ch][0]
    return s if f == 0 else W * f


def stroke_outline(pts, h, box):
    """Mitred outline polygon (CCW) of a polyline of half width h, clipped to box (x0, z0, x1, z1)."""
    P = [Vector(p) for p in pts]
    n = len(P)
    # square caps: open ends run on by h (then the box clip squares them off at the letter edge)
    P[0] = P[0] - (P[1] - P[0]).normalized() * h
    P[-1] = P[-1] + (P[-1] - P[-2]).normalized() * h
    left, right = [], []
    for i in range(n):
        if i == 0:
            e = (P[1] - P[0]).normalized()
            m, k = Vector((-e.y, e.x)), 1.0
        elif i == n - 1:
            e = (P[-1] - P[-2]).normalized()
            m, k = Vector((-e.y, e.x)), 1.0
        else:
            e1, e2 = (P[i] - P[i - 1]).normalized(), (P[i + 1] - P[i]).normalized()
            n1, n2 = Vector((-e1.y, e1.x)), Vector((-e2.y, e2.x))
            m = (n1 + n2)
            m = m.normalized() if m.length > 1e-6 else n1
            k = max(m.dot(n1), 0.3)
        left.append(P[i] + m * (h / k))
        right.append(P[i] - m * (h / k))
    poly = right + left[::-1]
    x0, z0, x1, z1 = box
    out = []
    for p in poly:
        q = (min(max(p.x, x0), x1), min(max(p.y, z0), z1))
        if not out or (abs(q[0] - out[-1][0]) > 1e-4 or abs(q[1] - out[-1][1]) > 1e-4):
            out.append(q)
    if len(out) > 2 and abs(out[0][0] - out[-1][0]) < 1e-4 and abs(out[0][1] - out[-1][1]) < 1e-4:
        out.pop()
    if area2(out) < 0:
        out = out[::-1]
    return out


def deco_letter(a, role, ch, x0, H, W, s, d, c, swatch, M):
    """One raised letter with its left edge at local x0, baseline at local z = 0."""
    w = glyph_width(ch, W, s)
    h = s / 2
    span_x, span_z = max(w - s, 0.0), H - s
    for k, pl in enumerate(GLYPHS[ch][1]):
        pts = [(x0 + h + u * span_x, h + v * span_z) for u, v in pl]
        poly = stroke_outline(pts, h, (x0, 0.0, x0 + w, H))
        prism(a, role, poly, d, c, swatch, M)
    return w


def text_width(txt, H, W, s, gap):
    return sum(glyph_width(ch, W, s) for ch in txt) + gap * (len(txt) - 1)


def deco_text(a, role, txt, H, swatch, M, W=None, s=None, gap=None, d=0.1, c=0.03, fit=None):
    """Centred line of raised deco letters: local x centred on 0, baseline at local z = 0. fit = max width
    (scales the letter widths and gaps down if the line is too long)."""
    W = W if W is not None else 0.62 * H
    s = s if s is not None else 0.17 * H
    gap = gap if gap is not None else 0.16 * H
    tw = text_width(txt, H, W, s, gap)
    if fit and tw > fit:
        f = fit / tw
        W, gap = W * f, gap * f
        tw = text_width(txt, H, W, s, gap)
    x = -tw / 2
    for ch in txt:
        x += deco_letter(a, role, ch, x, H, W, s, d, c, swatch, M) + gap
    return tw


cs.GLYPHS, cs.deco_text = GLYPHS, deco_text

CAT = "PostBoxes"

# extra glyphs for the sign and door numbers (unit-box stroke centrelines, same format as gen_cinema_signs)
cs.GLYPHS.update({
    "X": (1.0, [[(0, 1), (1, 0)], [(0, 0), (1, 1)]]),
    "L": (0.8, [[(0, 1), (0, 0), (1, 0)]]),
    "P": (0.95, [[(0, 0), (0, 1), (0.74, 1), (1, 0.82), (1, 0.66), (0.74, 0.48), (0, 0.48)]]),
    "H": (1.0, [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, 0.52), (1, 0.52)]]),
    "U": (1.0, [[(0, 1), (0, 0.22), (0.25, 0), (0.75, 0), (1, 0.22), (1, 1)]]),
    "2": (0.9, [[(0, 0.8), (0.2, 1), (0.8, 1), (1, 0.8), (1, 0.62), (0, 0), (1, 0)]]),
    "4": (0.95, [[(0.72, 0), (0.72, 1), (0, 0.3), (1, 0.3)]]),
    "0": (0.85, [[(0.5, 0), (0.25, 0), (0, 0.22), (0, 0.78), (0.25, 1), (0.5, 1)],
                 [(0.5, 1), (0.75, 1), (1, 0.78), (1, 0.22), (0.75, 0), (0.5, 0)]]),
})

# bank constants
HW, HD, TOP = 2.0, 0.8, 8.0
FX0, FX1, FZ0, FZ1 = -1.86, 1.86, 0.86, 7.82
DOOR_BACK, DOOR_FRONT, GAP = -0.70, -0.745, 0.035
FRONT = -0.8

STYLES = {
    "alu": dict(frame="steel_dk", door="steel", plinth="black", back="black", label="black", lock="chrome"),
    "brass": dict(frame="walnut", door="brass", plinth="wood_dk", back="black", label="black", glass="screen"),
}


# ------------------------------------------------------------------ geometry helpers
def rect(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def plate(a, role, x0, z0, x1, z1, yb, yf, c, sw, hole=None, back=False, keep=False):
    """Flat plate in the XZ plane from y = yb (back) to y = yf (front, more negative), front edges chamfered by c,
    optional rectangular hole (hx0, hz0, hx1, hz1). back=True closes the back (door seen from behind when open)."""
    bm = bmesh.new()

    def loop(pts, y):
        return [bm.verts.new((x, y, z)) for x, z in pts]

    def bridge(A, B):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((A[i], A[j], B[j], B[i]))

    outer = rect(x0, z0, x1, z1)
    L0 = loop(outer, yb)
    if c > 0:
        L1 = loop(outer, yf + c)
        L2 = loop(rect(x0 + c, z0 + c, x1 - c, z1 - c), yf)
        bridge(L0, L1)
        bridge(L1, L2)
    else:
        L2 = loop(outer, yf)
        bridge(L0, L2)
    if hole is None:
        bm.faces.new(L2)
        if back:
            bm.faces.new(list(reversed(L0)))
    else:
        hx0, hz0, hx1, hz1 = hole
        H2 = loop(rect(hx0 - c, hz0 - c, hx1 + c, hz1 + c), yf)
        bridge(L2, H2)
        if c > 0:
            H1 = loop(rect(hx0, hz0, hx1, hz1), yf + c)
            bridge(H2, H1)
        else:
            H1 = H2
        H0 = loop(rect(hx0, hz0, hx1, hz1), yb)
        bridge(H1, H0)
        if back:
            bridge(H0, L0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # open meshes: make sure the front points to -Y
    bm.faces.ensure_lookup_table()
    fr = [f for f in bm.faces if all(abs(v.co.y - yf) < 1e-6 for v in f.verts)]
    if fr and fr[0].normal.y > 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return a._finish(role, bm, sw, recalc=False, keep=keep)


def extrude_x(a, role, prof, x0, x1, sw, keep=False):
    """Profile [(y, z), ...] (closed polygon) extruded along X from x0 to x1 (mouldings, caps)."""
    bm = bmesh.new()
    A = [bm.verts.new((x0, y, z)) for y, z in prof]
    B = [bm.verts.new((x1, y, z)) for y, z in prof]
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bm.faces.new(A)
    bm.faces.new(list(reversed(B)))
    return a._finish(role, bm, sw, recalc=True, keep=keep)


def extrude_z(a, role, pts, z0, z1, sw, keep=False):
    """Outline [(x, y), ...] extruded up from z0 to z1 (trim profiles, key outline)."""
    bm = bmesh.new()
    A = [bm.verts.new((x, y, z0)) for x, y in pts]
    B = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bm.faces.new(A)
    bm.faces.new(list(reversed(B)))
    return a._finish(role, bm, sw, recalc=True, keep=keep)


def knob(a, role, x, y, z, prof, sw, seg=10, keep=False):
    """Lathe profile [(r, h)] standing out of a door face at (x, y, z) toward -Y."""
    return a.lathe(role, prof, sw, seg=seg, loc=(x, y, z), rot=(R(90), 0, 0), keep=keep)


def label_text(a, role, txt, x, y, z, H, sw, d=0.012, fit=None):
    """Centred raised text on a face at y (front = -Y), baseline at z."""
    M = Matrix.Translation((x, y + 0.002, z))
    return cs.deco_text(a, role, txt, H, sw, M, d=d, c=min(0.004, d * 0.4), fit=fit)


def group_by_swatch(a, prefix):
    """Join kept parts whose role starts with <prefix> per swatch (one moving mesh per colour)."""
    groups = {}
    for ob in list(a.parts):
        if ob.name.split("_", 1)[1].startswith(prefix) and ob.get("keep"):
            groups.setdefault(ob["swatch"], []).append(ob)
    for obs in groups.values():
        if len(obs) > 1:
            join_parts(a, obs)
    return [obs[0] for obs in groups.values()]


def swing(obs, hx, hy, ang):
    """Rotate parts about the vertical hinge line (hx, hy) by ang degrees (negative = free edge to the front
    for a left-hinged door)."""
    M = Matrix.Translation((hx, hy, 0)) @ Matrix.Rotation(R(ang), 4, "Z") @ Matrix.Translation((-hx, -hy, 0))
    for ob in obs:
        ob.matrix_world = M @ ob.matrix_world


def rel(a, x, y, z):
    """Point relative to the asset pivot (bottom centre of the bbox)."""
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    return x - (lo.x + hi.x) / 2, y - (lo.y + hi.y) / 2, z - lo.z


# ------------------------------------------------------------------ door hardware
def brass_hardware(a, cx, cz, w, h, st, tag):
    """Dial + dark glass window + number plate on a bank brass door centred (cx, cz)."""
    yf = DOOR_FRONT
    top = cz + h / 2
    small = w < 1.2
    # number plate across the top
    pw = min(0.24, w * 0.3)
    plate(a, f"Num{tag}", cx - pw / 2, top - 0.13, cx + pw / 2, top - 0.06, yf + 0.004, yf - 0.012, 0.0, st["label"])
    zone0, zone1 = cz - h / 2 + 0.08, top - 0.18
    zc = (zone0 + zone1) / 2
    # window: left half
    ww = min(0.28 * w, 0.5)
    wh = min((zone1 - zone0) * 0.8, 0.32)
    wx = cx - w / 4
    plate(a, f"Win{tag}", wx - ww / 2, zc - wh / 2, wx + ww / 2, zc + wh / 2, yf + 0.004, yf - 0.008, 0.0,
          st["glass"])
    if not small:   # brass bezel round the window on the bigger doors
        b = 0.035
        plate(a, f"Bez{tag}", wx - ww / 2 - b, zc - wh / 2 - b, wx + ww / 2 + b, zc + wh / 2 + b, yf + 0.004,
              yf - 0.016, 0.008, "brass", hole=(wx - ww / 2, zc - wh / 2, wx + ww / 2, zc + wh / 2))
    # dial: right half
    r = min(0.12, (zone1 - zone0) / 2 - 0.01, w / 4 - 0.04)
    dx = cx + w / 4
    if small:
        prof = [(r, 0.0), (r * 0.85, 0.022), (0.0, 0.042)]
        knob(a, f"Dial{tag}", dx, yf + 0.003, zc, prof, "brass", seg=12)
    else:
        prof = [(r, 0.0), (r * 0.95, 0.02), (r * 0.45, 0.028), (r * 0.4, 0.05), (0.0, 0.052)]
        knob(a, f"Dial{tag}", dx, yf + 0.003, zc, prof, "brass", seg=12)
        # pull knob under the dial on big doors
        knob(a, f"Pull{tag}", dx, yf + 0.003, zc - r - 0.14, [(0.035, 0.0), (0.03, 0.04), (0.0, 0.045)], "brass",
             seg=8)
    return r


def alu_hardware(a, cx, cz, w, h, st, tag):
    """Keyed lock + number label on an aluminium bank door."""
    yf = DOOR_FRONT
    top = cz + h / 2
    lx = cx - w / 2 + 0.08
    plate(a, f"Num{tag}", lx, top - 0.13, lx + 0.2, top - 0.065, yf + 0.004, yf - 0.01, 0.0, st["label"])
    kx = cx + w / 2 - 0.13
    kz = cz if h < 1.0 else cz + 0.1
    knob(a, f"Lock{tag}", kx, yf + 0.003, kz, [(0.058, 0.0), (0.05, 0.026), (0.0, 0.03)], "chrome", seg=10)
    plate(a, f"Key{tag}", kx - 0.008, kz - 0.028, kx + 0.008, kz + 0.028, yf - 0.025, yf - 0.034, 0.0, "black")


# ------------------------------------------------------------------ bank shell
def shell(a, st, field_top=FZ1, open_inside=False):
    f = st["frame"]
    for s in (-1, 1):   # full-depth side stiles = side panels
        x0, x1 = (FX1 - 0.01, HW) if s > 0 else (-HW, FX0 + 0.01)
        a.rbox(f"Stile{s}", (x0, FRONT, 0.84), (x1, HD, TOP - 0.16), f, bev=0.04, seg=1)
    a.rbox("TopPanel", (-HW, FRONT, FZ1 - 0.01), (HW, HD, TOP), f, bev=0.04, seg=1)
    if st is STYLES["brass"]:
        a.rbox("Plinth", (-HW + 0.02, -0.76, 0.0), (HW - 0.02, HD, 0.86), st["plinth"], bev=0.04)
        a.tube("PlinthBead", (-HW + 0.04, -0.765, 0.8), (HW - 0.04, -0.765, 0.8), 0.035, 0.035, "walnut", seg=8)
        a.rbox("PlinthPanel", (-HW + 0.2, -0.8, 0.12), (HW - 0.2, -0.74, 0.62), "walnut", bev=0.04)
    else:
        a.rbox("Plinth", (-HW + 0.02, -0.74, 0.0), (HW - 0.02, HD, 0.82), st["plinth"], bev=0.03)
        a.rbox("BaseRail", (-HW, FRONT, 0.7), (HW, HD, FZ0 + 0.01), f, bev=0.03)
    if open_inside:
        a.rbox("Back", (FX0, 0.7, FZ0 - 0.02), (FX1, 0.77, field_top + 0.02), st["back"], bev=0.0)
    else:
        a.rbox("Back", (FX0, DOOR_BACK - 0.005, FZ0 - 0.02), (FX1, 0.77, field_top + 0.02), st["back"], bev=0.0)
    # rear skin in the frame finish (the back is seen when a bank stands free)
    a.rbox("RearSkin", (FX0 - 0.01, 0.765, FZ0 - 0.03), (FX1 + 0.01, HD - 0.005, FZ1 + 0.005), f, bev=0.0)


def bank(lib, name, style, bands, notes):
    """bands: top to bottom list of (rows_units, cols); unit = field height / total units."""
    st = STYLES[style]
    with lib.asset(name, category=CAT, collision="Box", notes="") as a:
        shell(a, st)
        units = sum(u for u, _c in bands)
        uz = (FZ1 - FZ0) / units
        z = FZ1
        n = 0
        for u, cols in bands:
            ch = u * uz
            cw = (FX1 - FX0) / cols
            for c in range(cols):
                x0 = FX0 + c * cw
                dx0, dx1 = x0 + GAP / 2, x0 + cw - GAP / 2
                dz0, dz1 = z - ch + GAP / 2, z - GAP / 2
                n += 1
                plate(a, f"Door{n}", dx0, dz0, dx1, dz1, DOOR_BACK, DOOR_FRONT, 0.02, st["door"])
                hw = brass_hardware if style == "brass" else alu_hardware
                hw(a, (dx0 + dx1) / 2, (dz0 + dz1) / 2, dx1 - dx0, dz1 - dz0, st, n)
            z -= ch
        fin = ("brass doors with a combination dial, a small dark-glass window and a black number plate, in a walnut "
               "frame on a dark wood plinth" if style == "brass" else
               "brushed aluminium doors with a chrome keyed lock and a black number label, in a dark aluminium "
               "frame on a black kick base")
        a.rec["notes"] = (f"PO box bank 4.0 x 1.6 x 8.0, {n} doors: {notes}; {fin}. Pivot bottom centre, front face "
                          "y = -0.8 (door faces recessed 0.055, hardware flush with the frame face). Banks butt side by "
                          "side every 4.0 studs; add PostBoxEndTrim at the ends and PostBoxTopCap on top. Doors are "
                          "fixed (merged); use PostBoxSingle* for an openable box.")


# ------------------------------------------------------------------ single box
SW, SH = 0.93, 0.87


def single(lib, name, style, opened):
    st = STYLES[style]
    with lib.asset(name, category=CAT, collision="Box", notes="") as a:
        t = 0.04
        hx = SW / 2
        sleeve = "steel_dk"
        # compartment sleeve: sides, top, bottom, back
        a.rbox("SleeveL", (-hx, FRONT, 0.0), (-hx + t, HD, SH), sleeve, bev=0.012)
        a.rbox("SleeveR", (hx - t, FRONT, 0.0), (hx, HD, SH), sleeve, bev=0.012)
        a.rbox("SleeveB", (-hx + t - 0.005, FRONT, 0.0), (hx - t + 0.005, HD, t), sleeve, bev=0.012)
        a.rbox("SleeveT", (-hx + t - 0.005, FRONT, SH - t), (hx - t + 0.005, HD, SH), sleeve, bev=0.012)
        a.rbox("SleeveBack", (-hx + t - 0.005, HD - 0.04, t - 0.005), (hx - t + 0.005, HD, SH - t + 0.005), "black")
        # face frame
        f = 0.06
        ff = "brass" if style == "brass" else "steel_dk"
        plate(a, "Face", -hx, 0.0, hx, SH, -0.76, FRONT, 0.015, ff,
              hole=(-hx + f, f, hx - f, SH - f))
        # mail inside (a letter + a postcard lying in the box)
        a.rbox("Letter", (-0.3, -0.3, t), (0.22, 0.2, t + 0.012), "paper_w", bev=0.004)
        a.rbox("Envelope", (-0.18, -0.1, t + 0.011), (0.3, 0.34, t + 0.03), "manila", bev=0.006)
        # door
        gx0, gx1, gz0, gz1 = -hx + f + 0.012, hx - f - 0.012, f + 0.012, SH - f - 0.012
        yb, yf = -0.715, -0.76
        w, h = gx1 - gx0, gz1 - gz0
        cx, cz = (gx0 + gx1) / 2, (gz0 + gz1) / 2
        dsw = st["door"]
        if style == "brass":
            ww, wh = 0.3, 0.26
            wx, wz = cx - 0.17, cz - 0.04
            win = (wx - ww / 2, wz - wh / 2, wx + ww / 2, wz + wh / 2)
            plate(a, "Door", gx0, gz0, gx1, gz1, yb, yf, 0.015, dsw, hole=win, back=True, keep=True)
            plate(a, "DoorGlass", win[0] - 0.01, win[1] - 0.01, win[2] + 0.01, win[3] + 0.01, yb + 0.012,
                  yb + 0.002, 0.0, "glass", back=True, keep=True)
            b = 0.03   # bezel with a little raised border round the door
            plate(a, "DoorBezel", win[0] - b, win[1] - b, win[2] + b, win[3] + b, yf + 0.003, yf - 0.014, 0.006,
                  dsw, hole=win, keep=True)
            plate(a, "DoorBorder", gx0 + 0.035, gz0 + 0.035, gx1 - 0.035, gz1 - 0.035, yf + 0.003, yf - 0.008,
                  0.004, dsw, hole=(gx0 + 0.06, gz0 + 0.06, gx1 - 0.06, gz1 - 0.06), keep=True)
            dx, dz = cx + 0.19, wz
            r = 0.115
            knob(a, "DoorDial", dx, yf + 0.003, dz, [(r, 0.0), (r * 0.97, 0.014), (r * 0.82, 0.018),
                                                     (r * 0.42, 0.02), (r * 0.4, 0.034), (r * 0.34, 0.039),
                                                     (0.0, 0.04)], dsw, seg=16, keep=True)
            for k in range(12):   # dial graduations: small raised ticks round the dial ring
                ang = R(30 * k)
                px, pz = dx + math.sin(ang) * r * 0.66, dz + math.cos(ang) * r * 0.66
                M = Matrix.Translation((px, yf - 0.015, pz)) @ Matrix.Rotation(ang, 4, "Y")
                a.rbox(f"DoorTick{k}", (-0.006, -0.008, -0.022), (0.006, 0.008, 0.022), dsw, keep=True).matrix_world \
                    = M
            # index pointer above the dial (fixed to the door)
            a.rbox("DoorIndex", (dx - 0.012, yf - 0.012, dz + r + 0.012), (dx + 0.012, yf + 0.003, dz + r + 0.04),
                   dsw, keep=True)
            label_text(a, "DoorNum", "1024", cx, yf - 0.004, gz1 - 0.13, 0.075, "black", d=0.008)
            plate(a, "DoorNumPlate", cx - 0.17, gz1 - 0.15, cx + 0.17, gz1 - 0.04, yf + 0.003, yf - 0.006, 0.0,
                  dsw, keep=True)
            hinge_parts = ["Door"]
        else:
            plate(a, "Door", gx0, gz0, gx1, gz1, yb, yf, 0.015, dsw, back=True, keep=True)
            # pull lip along the free (right) edge
            a.rbox("DoorPull", (gx1 - 0.05, yf - 0.03, cz - 0.16), (gx1 - 0.015, yf + 0.004, cz + 0.16), dsw,
                   bev=0.008, keep=True)
            plate(a, "DoorLabel", gx0 + 0.06, gz1 - 0.15, gx0 + 0.32, gz1 - 0.06, yf + 0.003, yf - 0.008, 0.0,
                  "black", keep=True)
            label_text(a, "DoorLabelNum", "214", gx0 + 0.19, yf - 0.008, gz1 - 0.135, 0.06, "paper_w", d=0.006)
            kx, kz = gx1 - 0.16, cz
            knob(a, "DoorLock", kx, yf + 0.003, kz, [(0.055, 0.0), (0.055, 0.02), (0.046, 0.032), (0.0, 0.032)],
                 "chrome", seg=12, keep=True)
            plate(a, "DoorKeyway", kx - 0.008, kz - 0.03, kx + 0.008, kz + 0.03, yf - 0.028, yf - 0.037, 0.0,
                  "black", keep=True)
            # lock bolt / cam on the inside (seen when open)
            a.rbox("DoorCam", (kx - 0.03, yb - 0.005, kz - 0.025), (kx + 0.11, yb + 0.03, kz + 0.025), "steel_dk",
                   bev=0.006, keep=True)
        for ob in a.parts:   # digits are kept parts too: they move with the door
            if ob.name.split("_", 1)[1].startswith("DoorLabelNum") or ob.name.split("_", 1)[1].startswith("DoorNum"):
                ob["keep"] = True
        # hinge barrel on the left edge (fixed, on the face frame)
        hxl, hyl = gx0 - 0.002, yf + 0.006
        a.tube("Hinge", (hxl, hyl, gz0 + 0.06), (hxl, hyl, gz1 - 0.06), 0.02, 0.02, "steel_dk" if style != "brass"
               else "brass", seg=8)
        door_obs = group_by_swatch(a, "Door")
        if opened:
            swing(door_obs, hxl, hyl, -105)
        no_collide(a, *[ob.name.split("_", 1)[1] for ob in door_obs])
        hx_, hy_, hz0 = rel(a, hxl, hyl, gz0)
        parts = ", ".join(sorted(ob.name for ob in door_obs))
        kind = ("vintage brass door with a working-look combination dial (12 ticks, index pointer), a glass window "
                "showing the mail inside and the number 1024" if style == "brass" else
                "brushed aluminium door with a chrome keyed lock, a pull lip and number label 214")
        a.rec["notes"] = (
            f"Single PO box {SW} x {SH} x 1.6 (one PostBoxBankSmall8 cell; stack singles on a {SW} x {SH} grid), "
            f"{kind}. Door is {'open 105 deg' if opened else 'closed'}; a letter and an envelope lie inside. Door "
            f"parts (move together, non-colliding): {parts}. Hinge: vertical line at x = {hx_:+.3f}, "
            f"y = {hy_:+.3f} from the pivot, z {hz0:.2f}..{hz0 + h:.2f}. "
            + ("To close, rotate them 105 deg about that line so the free edge swings back to the frame."
               if opened else "To open, rotate them about that line so the free (right) edge swings out toward "
               "the front, up to ~105 deg.") + " Pivot bottom centre, front face y = -0.8.")


# ------------------------------------------------------------------ end trim / top cap
def end_trim(lib, name, wood):
    with lib.asset(name, category=CAT, collision="Box", notes="") as a:
        w = 0.3
        if wood:
            # pilaster: walnut shaft, dark plinth block, walnut capital, brass fillet
            a.rbox("Shaft", (-w / 2, -0.84, 0.84), (w / 2, HD, TOP - 0.3), "walnut", bev=0.04)
            for k in (-1, 0, 1):   # three flutes = slim dark inlays
                a.rbox(f"Flute{k}", (k * 0.08 - 0.018, -0.85, 1.3), (k * 0.08 + 0.018, -0.83, TOP - 0.8), "wood_dk",
                       bev=0.008)
            a.rbox("Base", (-w / 2 - 0.02, -0.86, 0.0), (w / 2 + 0.02, HD, 0.86), "wood_dk", bev=0.04)
            a.rbox("BaseBand", (-w / 2 - 0.005, -0.87, 0.78), (w / 2 + 0.005, HD, 0.88), "brass", bev=0.02)
            a.rbox("Cap", (-w / 2 - 0.02, -0.86, TOP - 0.32), (w / 2 + 0.02, HD, TOP), "walnut", bev=0.04)
            a.rbox("CapBand", (-w / 2 - 0.005, -0.87, TOP - 0.36), (w / 2 + 0.005, HD, TOP - 0.28), "brass",
                   bev=0.02)
            fin = "walnut pilaster with fluting, dark wood base, brass bands"
        else:
            # aluminium channel: front face + returns, black kick at the base
            prof = [(-w / 2, HD), (-w / 2, -0.8), (-w / 2 + 0.03, -0.86), (w / 2 - 0.03, -0.86), (w / 2, -0.8),
                    (w / 2, HD)]
            extrude_z(a, "Channel", prof, 0.82, TOP, "steel_dk")
            a.rbox("Kick", (-w / 2 + 0.01, -0.82, 0.0), (w / 2 - 0.01, HD, 0.84), "black", bev=0.03)
            a.rbox("Groove", (-0.025, -0.87, 0.9), (0.025, -0.85, TOP - 0.08), "steel", bev=0.01)
            fin = "dark aluminium channel with a bright reveal line and black kick"
        a.rec["notes"] = (f"End trim 0.3 wide x 8.0 tall for the open end of a PO box / parcel locker run ({fin}). "
                          "Pivot bottom centre: place it at x = +/-2.15 from the end bank's pivot (it runs y -0.86..0.8, "
                          "front 0.06 proud of the bank face). Symmetric, works on either end.")


def top_cap(lib, name, wood):
    with lib.asset(name, category=CAT, collision="Box", notes="") as a:
        L = 4.0
        if wood:
            prof = [(HD, 0.0), (-0.78, 0.0), (-0.78, 0.06), (-0.84, 0.1), (-0.86, 0.26), (-0.92, 0.32),
                    (-0.95, 0.42), (-0.95, 0.5), (HD, 0.5)]
            extrude_x(a, "Cornice", prof, -L / 2, L / 2, "walnut")
            a.rbox("Fillet", (-L / 2, -0.875, 0.18), (L / 2, -0.8, 0.23), "brass", bev=0.015)
            fin = "walnut crown cornice with a brass fillet"
        else:
            prof = [(HD, 0.0), (-0.8, 0.0), (-0.8, 0.04), (-0.84, 0.08), (-0.84, 0.26), (-0.8, 0.3), (HD, 0.3)]
            extrude_x(a, "Cap", prof, -L / 2, L / 2, "steel_dk")
            a.rbox("Reveal", (-L / 2, -0.85, 0.13), (L / 2, -0.82, 0.17), "steel", bev=0.01)
            fin = "dark aluminium cap with a bright reveal line"
        a.rec["notes"] = (f"Top cap 4.0 long for one PO box / parcel locker bank ({fin}). Pivot bottom centre = the "
                          "bank's top centre (bank pivot + 8.0 up); its back is flush with the bank back (y = 0.8), the "
                          "front overhangs the bank face. Caps butt every 4.0 like the banks.")


# ------------------------------------------------------------------ parcel lockers
def locker_door(a, tag, x0, z0, x1, z1, smart):
    yb, yf = DOOR_BACK, DOOR_FRONT
    pre = f"Door{tag:02d}"
    plate(a, pre, x0, z0, x1, z1, yb, yf, 0.02, "steel", back=True, keep=True)
    cz = (z0 + z1) / 2
    h = z1 - z0
    lz = min(z1 - 0.3, max(cz, 3.6))   # hardware near hand height, inside the door
    plate(a, f"{pre}Trim", x0 + 0.1, z1 - 0.22, x0 + 0.42, z1 - 0.1, yf + 0.003, yf - 0.01, 0.0, "black", keep=True)
    if smart:
        knob(a, f"{pre}Led", x1 - 0.14, yf + 0.003, z1 - 0.16, [(0.03, 0.0), (0.03, 0.012), (0.0, 0.02)], "display",
             seg=8, keep=True)
        a.rbox(f"{pre}Grip", (x0 + 0.1, yf - 0.035, lz - 0.2), (x0 + 0.14, yf + 0.004, lz + 0.2), "steel",
               bev=0.01, keep=True)
    else:
        kx = x1 - 0.18
        knob(a, f"{pre}Lock", kx, yf + 0.003, lz + 0.22, [(0.06, 0.0), (0.06, 0.022), (0.05, 0.035), (0.0, 0.035)],
             "chrome", seg=12, keep=True)
        plate(a, f"{pre}Trim", kx - 0.009, lz + 0.185, kx + 0.009, lz + 0.255, yf - 0.03, yf - 0.04, 0.0, "black",
              keep=True)
        a.rbox(f"{pre}Pull", (kx - 0.03, yf - 0.05, lz - 0.32), (kx + 0.03, yf + 0.004, lz + 0.02), "steel",
               bev=0.015, keep=True)
    group_by_swatch(a, pre)
    return pre, x0, yf, z0, h


def parcel_locker(lib, name, smart):
    st = STYLES["alu"]
    with lib.asset(name, category=CAT, collision="Box", notes="") as a:
        ftop = 7.3 if smart else FZ1
        shell(a, st, field_top=ftop, open_inside=True)
        if smart:   # plain blue header band above the doors
            a.rbox("Header", (FX0 - 0.01, -0.77, ftop), (FX1 + 0.01, -0.6, FZ1 + 0.005), "post_blue", bev=0.03)
            a.rbox("HeaderBack", (FX0, -0.62, ftop), (FX1, 0.77, FZ1), "black")
            a.rbox("HeaderLine", (FX0, -0.775, ftop + 0.08), (FX1, -0.765, ftop + 0.12), "post_white", bev=0.004)
            a.rbox("HeaderShelf", (FX0, -0.7, ftop - 0.03), (FX1, 0.72, ftop + 0.01), "steel_dk")
        cw = (FX1 - FX0) / 2
        # compartment layout (bottom, top) per column
        if smart:
            hgt = (ftop - FZ0) / 4
            left = [(FZ0 + k * hgt, FZ0 + (k + 1) * hgt) for k in range(4)]
            right = [(5.8, ftop), (FZ0 + 1.22, 3.3), (FZ0, FZ0 + 1.22)]
        else:
            left = [(FZ0, FZ0 + 3.06), (FZ0 + 3.06, FZ0 + 5.36), (FZ0 + 5.36, FZ1)]
            right = [(FZ0, FZ0 + 2.32), (FZ0 + 2.32, FZ0 + 4.64), (FZ0 + 4.64, FZ0 + 5.8), (FZ0 + 5.8, FZ1)]
        # dividers: centre wall, shelves, side liners
        a.rbox("Divider", (-0.02, -0.71, FZ0 - 0.01), (0.02, 0.72, ftop + 0.01), "steel_dk")
        for col, x0, x1 in ((left, FX0, -0.02), (right, 0.02, FX1)):
            zs = sorted({round(z, 4) for pair in col for z in pair})
            for z in zs[1:-1]:
                a.rbox(f"Shelf{x0:.0f}{z:.2f}", (x0 - 0.005, -0.71, z - 0.02), (x1 + 0.005, 0.72, z + 0.02),
                       "steel_dk")
        doors = []
        n = 0
        for col, x0 in ((left, FX0), (right, 0.0)):
            for b, t in sorted(col, key=lambda p: -p[1]):
                n += 1
                doors.append(locker_door(a, n, x0 + GAP / 2, b + GAP / 2, x0 + cw - GAP / 2, t - GAP / 2, smart))
        if smart:   # touchscreen module in the right column, 3.3 .. 5.8
            m0, m1 = 3.3 + GAP / 2, 5.8 - GAP / 2
            mx0, mx1 = GAP / 2, FX1 - GAP / 2
            plate(a, "Module", mx0, m0, mx1, m1, DOOR_BACK, DOOR_FRONT, 0.02, "steel_dk")
            sx = (mx0 + mx1) / 2
            a.rbox("Bezel", (sx - 0.68, -0.775, 4.25), (sx + 0.68, DOOR_FRONT + 0.005, 5.55), "black", bev=0.03)
            a.rbox("Screen", (sx - 0.6, -0.785, 4.33), (sx + 0.6, -0.765, 5.47), "display", bev=0.006)
            # card reader / scanner window + keypad slot
            a.rbox("Reader", (sx - 0.45, -0.795, 3.55), (sx + 0.05, DOOR_FRONT + 0.005, 3.98), "black", bev=0.03)
            a.rbox("ScanGlass", (sx - 0.38, -0.8, 3.65), (sx - 0.02, -0.785, 3.88), "screen", bev=0.008)
            a.rbox("CardSlot", (sx + 0.18, -0.79, 3.62), (sx + 0.58, DOOR_FRONT + 0.005, 3.9), "black", bev=0.03)
            a.rbox("CardSlotLip", (sx + 0.22, -0.8, 3.74), (sx + 0.54, -0.785, 3.78), "steel", bev=0.005)
            a.rbox("Speaker", (sx - 0.3, -0.77, 4.08), (sx + 0.3, DOOR_FRONT + 0.005, 4.14), "black", bev=0.012)
        hn = []
        door_parts = []
        for pre, x0, yf, z0, h in doors:
            obs = [ob for ob in a.parts if ob.name.split("_", 1)[1].startswith(pre)]
            door_parts += obs
            hx, hy, hz = rel(a, x0, yf + 0.0225, z0)
            hn.append(f"{pre} x {hx:+.2f} y {hy:+.2f} z {hz:.2f}..{hz + h:.2f}")
        no_collide(a, *[ob.name.split("_", 1)[1] for ob in door_parts])
        what = ("Smart parcel locker: 7 doors with light-blue status LEDs, grip bars and number labels, a "
                "touchscreen (lit), card reader, scanner window and speaker in the right column, plain blue header "
                "for a custom sign" if smart else
                "Parcel locker: 7 large aluminium doors with chrome key locks, pull bars and number labels")
        a.rec["notes"] = (
            f"{what}; 4.0 x 1.6 x 8.0 bank (pivot bottom centre, front y = -0.8, butts other banks every 4.0). "
            "Each door is separate and openable over a real divided compartment: parts DoorNN* (DoorNN, DoorNNTrim, "
            f"DoorNN{'Led/Grip' if smart else 'Lock/Pull'}) move together, non-colliding. Hinges are vertical lines on "
            "each door's left edge, positions from the pivot: " + "; ".join(hn) +
            ". To open, rotate the door parts about the hinge so the right edge swings out toward the front, up to "
            "~105 deg.")


# ------------------------------------------------------------------ key
def po_key(lib, name="PostBoxKey"):
    with lib.asset(name, category=CAT, collision="Box", notes="") as a:
        T = 0.022
        # bow: flat brass ring with a round hole (lying flat, axis Z)
        a.lathe("Bow", [(0.028, 0.0), (0.075, 0.0), (0.08, T / 2), (0.075, T), (0.028, T)], "brass", seg=20,
                loc=(-0.12, 0, 0), closed=True)
        # shoulder + blade outline with bitting along the -Y edge, tip at +X
        pts = [(-0.06, 0.03), (-0.02, 0.03), (0.0, 0.022), (0.2, 0.022), (0.215, 0.012), (0.215, -0.008),
               (0.2, -0.022), (0.185, -0.022), (0.17, -0.008), (0.15, -0.022), (0.125, -0.022), (0.11, -0.006),
               (0.09, -0.022), (0.06, -0.022), (0.045, -0.01), (0.025, -0.022), (0.0, -0.022), (-0.02, -0.03),
               (-0.06, -0.03)]
        extrude_z(a, "Blade", pts, 0.0, T, "brass")
        # milled groove along the blade top
        a.rbox("Ridge", (0.0, -0.004, T - 0.004), (0.19, 0.008, T + 0.006), "brass", bev=0.003)
        a.grip((-0.12, 0.0, T / 2))
        a.rec["notes"] = ("Brass PO box key 0.30 long, lying flat (pivot = bottom centre of the key). Held item: Grip "
                          "at the bow. Non-colliding.")
        no_collide(a)


# ------------------------------------------------------------------ sign
def lobby_sign(lib, name="PostBoxLobbySign"):
    with lib.asset(name, category=CAT, collision="Box", pivot="wall", notes="") as a:
        W, H = 4.0, 1.5
        hx = W / 2
        a.rbox("Panel", (-hx, -0.1, 0.0), (hx, 0.0, H), "post_blue", bev=0.04, seg=2)
        b, t = 0.08, 0.04
        plate(a, "Rule", -hx + b, b, hx - b, H - b, -0.099, -0.108, 0.0, "post_white",
              hole=(-hx + b + t, b + t, hx - b - t, H - b - t))
        label_text(a, "Letters", "BOX LOBBY", 0.0, -0.1, 0.78, 0.46, "post_white", d=0.03, fit=W - 0.6)
        label_text(a, "Letters", "OPEN 24 HOURS", 0.0, -0.1, 0.26, 0.3, "post_white", d=0.03, fit=W - 0.6)
        a.rbox("Divider", (-1.5, -0.112, 0.66), (1.5, -0.099, 0.69), "post_white", bev=0.006)
        for sx in (-1, 1):
            for sz in (0.17, H - 0.17):
                knob(a, f"Screw{sx}{sz:.1f}", sx * (hx - 0.17), -0.098, sz, [(0.04, 0.0), (0.035, 0.014),
                                                                         (0.0, 0.02)], "chrome", seg=8)
        no_collide(a)
        a.rec["notes"] = ("Wall sign 4.0 x 1.5 'BOX LOBBY / OPEN 24 HOURS': raised white letters and a white rule on "
                          "a plain blue panel, four chrome screw caps. Studio pivot = centre of the back face (0.75 "
                          "above the bottom edge). Non-colliding.")


if __name__ == "__main__":
    lib = Library("gen_post_boxes")
    S8, S12 = [(1, 4)] * 8, [(1, 4)] * 12
    MED, LRG = [(1, 2)] * 6, [(1, 2)] * 3
    MIX = [(1, 4)] * 4 + [(2, 2)] * 2 + [(4, 2)]
    for style, tag in (("alu", ""), ("brass", "Brass")):
        bank(lib, f"PostBoxBank{tag}Small8", style, S8, "small doors 0.93 x 0.87, 4 across x 8 high")
        bank(lib, f"PostBoxBank{tag}Small12", style, S12, "small doors 0.93 x 0.58, 4 across x 12 high")
        bank(lib, f"PostBoxBank{tag}Medium", style, MED, "medium doors 1.86 x 1.16, 2 across x 6 high")
        bank(lib, f"PostBoxBank{tag}Large", style, LRG, "large doors 1.86 x 2.32, 2 across x 3 high")
        bank(lib, f"PostBoxBank{tag}Mixed", style, MIX, "mixed sizes: 4 rows of small doors (0.93 x 0.58) over 2 "
             "rows of medium (1.86 x 1.16) over 1 row of large (1.86 x 2.32)")
    single(lib, "PostBoxSingle", "alu", False)
    single(lib, "PostBoxSingleOpen", "alu", True)
    single(lib, "PostBoxDoorBrass", "brass", False)
    single(lib, "PostBoxDoorBrassOpen", "brass", True)
    end_trim(lib, "PostBoxEndTrim", False)
    end_trim(lib, "PostBoxEndTrimWood", True)
    top_cap(lib, "PostBoxTopCap", False)
    top_cap(lib, "PostBoxTopCapWood", True)
    parcel_locker(lib, "PostParcelLocker", False)
    parcel_locker(lib, "PostParcelLockerSmart", True)
    po_key(lib)
    lobby_sign(lib)
    lib.finish()
