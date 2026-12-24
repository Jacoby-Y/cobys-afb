"""Mini Yacht shell (MiniYacht map): hull, decks, deckhouse, bulkheads, ceilings, stairs, railings, flybridge
and the van floaty. One boat cut into big pieces, not a snap kit.

Everything is written in BOAT coordinates, the same as the Studio map model: X = forward (bow +X),
Y = up, Z = starboard (port = -Z), studs, origin = the map model's centre. bl() turns that into Blender.
Heights: waterline -1.25, lower sole 0, swim platform 4.5, main deck 10, flybridge 20.

out/kit_yacht/kit_yacht.placement.json lists where every piece goes (boat coordinates of the pivot + yaw).

Collision: every solid part is convex (walls are cut round their openings, the hull is cut into short
lengths), so the whole family uses Hull collision. Decoration is collide=False.

AFB_ASSEMBLED=1 also renders the assembled boat to review/kit_yacht/assembled/.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from lib_common import R, Library, bbox, write_atomic  # noqa: E402
from palette import PALETTE  # noqa: E402

# Window panes: Roblox's Glass material hides transparent water behind it, so these are see-through SmoothPlastic
PALETTE.update({"yacht_pane": ("5E7C8C", 0.05, 0.2, "SmoothPlastic", 0.6)})

CAT = "ShellYacht"
WATER, SOLE, PLAT, DECK, FLY = -1.25, 0.0, 4.5, 10.0, 20.0
WHITE, NAVY, TEAK, CAULK = "sea_hull_w", "sea_navy", "sea_teak_deck", "sea_caulk"
LINER, WOOD, WOOD_DK = "paint_cr", "oak", "walnut"

lib = Library("kit_yacht")
PLACES = []   # (asset, boat pos of pivot, yaw)
ORIGIN = {}   # asset -> boat pos of its pivot, for pieces modelled in place


def bl(p):
    return Vector((p[0], -p[2], p[1]))


# =============================================================== mesh helpers (boat coordinates)
def mesh(a, role, verts, faces, sw, keep=False, collide=None, sharp=35, recalc=True):
    bm = bmesh.new()
    vs = [bm.verts.new(bl(v)) for v in verts]
    for f in faces:
        ids = []
        for i in f:
            if i not in ids:
                ids.append(i)
        if len(ids) >= 3:
            try:
                bm.faces.new([vs[i] for i in ids])
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    keep = keep or role.startswith("Clean")
    return a._finish(role, bm, sw, keep=keep, sharp=sharp, recalc=False,
                     collide=keep if collide is None else collide)


def box(a, role, x0, x1, y0, y1, z0, z1, sw, bev=0.05, keep=False, collide=None, seg=1):
    x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
    ob = a.rbox(role, (x0, -z1, y0), (x1, -z0, y1), sw, bev=bev, seg=seg, keep=keep)
    ob["collide"] = bool(ob["keep"] if collide is None else collide)
    return ob


def prism(a, role, pts, frm, to, sw, keep=False, collide=None, sharp=35, bev=0.0):
    """Extrude the outline pts (2D) between two mappings frm(p) and to(p) -> boat position."""
    n = len(pts)
    V = [frm(p) for p in pts] + [to(p) for p in pts]
    F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = mesh(a, role, V, F, sw, keep, collide, sharp)
    if bev:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        es = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > R(40)]
        bmesh.ops.bevel(bm, geom=es, offset=bev, segments=1, affect="EDGES", clamp_overlap=True)
        bm.to_mesh(ob.data)
        bm.free()
        for p in ob.data.polygons:
            p.use_smooth = True
        ob.data.set_sharp_from_angle(angle=R(sharp))
    return ob


def slab(a, role, pts, y0, y1, sw, **kw):
    """Flat plate with plan outline pts (x, z)."""
    return prism(a, role, pts, lambda p: (p[0], y0, p[1]), lambda p: (p[0], y1, p[1]), sw, **kw)


def side(a, role, pts, z0, z1, sw, **kw):
    """Upright plate in the X-Y plane between z0 and z1."""
    return prism(a, role, pts, lambda p: (p[0], p[1], z0), lambda p: (p[0], p[1], z1), sw, **kw)


def ring(a, role, outer, inner, frm, to, sw, keep=False, collide=None):
    """Frame between two outlines with the same number of points."""
    n = len(outer)
    V = [frm(p) for p in outer] + [frm(p) for p in inner] + [to(p) for p in outer] + [to(p) for p in inner]
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(i, j, n + j, n + i), (2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j),
              (i, 2 * n + i, 2 * n + j, j), (n + i, n + j, 3 * n + j, 3 * n + i)]
    return mesh(a, role, V, F, sw, keep, collide)


def rpoly(corners, r, n=4):
    """Round the corners of a convex 2D outline."""
    out = []
    m = len(corners)
    for i in range(m):
        p, a, b = Vector(corners[i]), Vector(corners[i - 1]), Vector(corners[(i + 1) % m])
        rr = r[i] if isinstance(r, (list, tuple)) else r
        da, db = (a - p), (b - p)
        q0, q1 = p + da.normalized() * min(rr, da.length * .49), p + db.normalized() * min(rr, db.length * .49)
        for k in range(n + 1):
            t = k / n
            out.append(tuple(q0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + q1 * t * t))
    return out


def inset(pts, d):
    """Offset a convex outline inward by d (outward if negative), keeping the point count."""
    m = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % m][1] - pts[(i + 1) % m][0] * pts[i][1] for i in range(m))
    s = 1 if area > 0 else -1
    out = []
    for i in range(m):
        p = Vector(pts[i])
        e0, e1 = p - Vector(pts[i - 1]), Vector(pts[(i + 1) % m]) - p
        if e0.length < 1e-6:
            e0 = e1
        if e1.length < 1e-6:
            e1 = e0
        n0, n1 = Vector((-e0.y, e0.x)).normalized() * s, Vector((-e1.y, e1.x)).normalized() * s
        n = (n0 + n1)
        n = n / max(n.dot(n0), 0.35) if n.length > 1e-6 else n0
        out.append(tuple(p + n * d))
    return out


def pipe(a, role, pts, r, sw, seg=8, keep=False, collide=None, closed=False):
    """Round tube along a polyline (boat coordinates), mitred, capped."""
    P = [Vector(p) for p in pts]
    n = len(P)
    V, F = [], []
    ref = None
    for i in range(n):
        if closed:
            t = (P[(i + 1) % n] - P[i]).normalized() + (P[i] - P[i - 1]).normalized()
        elif i == 0:
            t = P[1] - P[0]
        elif i == n - 1:
            t = P[-1] - P[-2]
        else:
            t = (P[i + 1] - P[i]).normalized() + (P[i] - P[i - 1]).normalized()
        t.normalize()
        if ref is None:
            ref = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
        u = (ref - t * ref.dot(t)).normalized()
        ref = u
        w = t.cross(u)
        seg_t = (P[i] - P[i - 1]).normalized() if (i or closed) else t
        k = 1 / max(0.5, t.dot(seg_t))
        for s in range(seg):
            an = math.tau * s / seg
            V.append(P[i] + (u * math.cos(an) + w * math.sin(an)) * r * (1 + (k - 1) * .5))
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for s in range(seg):
            F.append((i * seg + s, i * seg + (s + 1) % seg, j * seg + (s + 1) % seg, j * seg + s))
    if not closed:
        F += [tuple(range(seg)), tuple(range((n - 1) * seg, n * seg))]
    return mesh(a, role, V, F, sw, keep, collide)


def sweep(a, role, frames, section, sw, keep=False, collide=None, closed=False):
    """Sweep a closed 2D section (out, up) along frames [(pos, outward normal)] (boat coordinates)."""
    m, n = len(section), len(frames)
    V = []
    for p, nn in frames:
        p, nn = Vector(p), Vector(nn)
        V += [p + nn * o + Vector((0, u, 0)) for o, u in section]
    F = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        F += [(i * m + k, i * m + (k + 1) % m, j * m + (k + 1) % m, j * m + k) for k in range(m)]
    if not closed:
        F += [tuple(range(m)), tuple(range((n - 1) * m, n * m))]
    return mesh(a, role, V, F, sw, keep, collide)


def chunk(a, ob, key):
    """Cut one finished object into kept parts by key(face centre in boat coordinates), keeping its smooth
    normals so the cuts do not show. key returns a role, or (role, collide)."""
    me = ob.data
    M = ob.matrix_world.copy()
    normals = [c.vector.copy() for c in me.corner_normals]
    groups = {}
    for p in me.polygons:
        c = M @ p.center
        k = key(Vector((c.x, c.z, -c.y)))
        role, col = k if isinstance(k, tuple) else (k, True)
        groups.setdefault((role, col), []).append(p.index)
    for (role, col), ids in sorted(groups.items()):
        vmap, V, F, N = {}, [], [], []
        for i in ids:
            p = me.polygons[i]
            f = []
            for li in p.loop_indices:
                v = me.loops[li].vertex_index
                if v not in vmap:
                    vmap[v] = len(V)
                    V.append(me.vertices[v].co[:])
                f.append(vmap[v])
                N.append(normals[li])
            F.append(f)
        m2 = bpy.data.meshes.new(f"{a.name}_{role}")
        m2.from_pydata(V, [], F)
        m2.materials.append(me.materials[0])
        for p in m2.polygons:
            p.use_smooth = True
        m2.normals_split_custom_set(N)
        o2 = bpy.data.objects.new(f"{a.name}_{role}", m2)
        o2.matrix_world = M
        o2["swatch"], o2["collide"], o2["double_sided"], o2["keep"] = ob["swatch"], col, False, True
        a.col.objects.link(o2)
        a.parts.append(o2)
    a.parts.remove(ob)
    bpy.data.objects.remove(ob)


def cut(ob, cutters):
    """Boolean-subtract cutter objects (then delete them)."""
    bpy.context.view_layer.update()
    for c in cutters:
        md = ob.modifiers.new("cut", "BOOLEAN")
        md.operation, md.object, md.solver = "DIFFERENCE", c, "EXACT"
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
        ob.modifiers.clear()
        ob.data = me
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.data.set_sharp_from_angle(angle=R(35))


class piece:
    """An asset modelled in place on the boat: its pivot position goes to the placement list."""

    def __init__(self, name, notes="", collision="Hull"):
        self.cm = lib.asset(name, CAT, collision=collision, notes=notes)

    def __enter__(self):
        return self.cm.__enter__()

    def __exit__(self, *e):
        r = self.cm.__exit__(*e)
        if not e[0]:
            lo, hi = bbox(self.cm.rec["objects"])
            pos = ((lo.x + hi.x) / 2, lo.z, -(lo.y + hi.y) / 2)
            ORIGIN[self.cm.name] = pos
            PLACES.append((self.cm.name, pos, 180))
        return r


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# =============================================================== hull form
BOWX = 48.0
HT = 0.5    # shell thickness


def half_beam(y):
    """Hull half width on the straight body at height y."""
    if y >= 9.2:
        return 18.0 + (y - 9.2) * 0.02
    if y >= -0.9:
        return lerp(17.45, 18.0, (y + 0.9) / 10.1)
    return lerp(16.6, 17.45, smooth((y + 2.6) / 1.7))


def stem_x(y):
    return 72.0 + 0.42 * (y + 1.25) if y > -1.25 else 72.0 - 1.6 * (WATER - y)


def outline(t, y, off=0.0):
    """Bow outline at height y, t 0 (shoulder) .. 1 (stem); off = inset. Returns (x, z, nx, nz) starboard."""
    s = max(-0.35, min(1.3, (DECK - y) / 12))
    w = half_beam(y)
    # cubic: leaves the body dead straight, fine at the waterline, full and flared at the rail
    B = (BOWX, 58.5 - 2.5 * s, 68.5 - 3 * s, stem_x(y))
    Z = (w, w, 10.5 - 4 * s, 0.0)
    c = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
    x, z = sum(a * b for a, b in zip(B, c)), sum(a * b for a, b in zip(Z, c))
    e = 1e-3
    if off is None:
        return x, z
    (xa, za), (xb, zb) = outline(max(0, t - e), y, None), outline(min(1, t + e), y, None)
    d = Vector((xb - xa, zb - za)).normalized()
    nx, nz = -d.y, d.x
    if nz < 0:
        nx, nz = -nx, -nz
    if t == 0:
        nx, nz = 0.0, 1.0
    return x - nx * off, max(0.0, z - nz * off), nx, nz


def z_at(x, y, off=0.0):
    """Half width of the hull (minus inset off) at x, y."""
    if x <= BOWX:
        return half_beam(y) - off
    lo, hi = 0.0, 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        if outline(m, y, off)[0] < x:
            lo = m
        else:
            hi = m
    return outline(lo, y, off)[1]


def sheer(x):
    """Top of the bulwark: sweeps down to the swim platform at the stern, rises to the bow."""
    if x < -23.5:
        return lerp(5.3, 12.3, smooth((x + 32.0) / 8.5))
    return 12.3 + 2.1 * smooth((x - 30) / 48) if x > 30 else 12.3


def rub_y(x):
    return 9.0 + 2.0 * smooth((x - 34) / 44)


def boot(x):
    return -0.25 + 0.75 * smooth((x - 42) / 36)


STERN = -32.0
AFT_COLS = [-32, -31, -30, -29, -28, -27, -26, -25, -24, -23.5, -20.5, -14, -4.5, -1.5, 0, 1.5, 4.5, 16.5, 30, 33, 35.2, 37.5, 40, 42.5, 45, 48]
TS = [0.03, .06, .1, .15, .2, .25, .3, .35, .4, .45, .5, .55, .6, .65, .7, .75, .8, .85, .9, .95, 1.0]
# porthole centres: (x0, x1, sides)
PY0, PY1 = 4.3, 6.1
PORTS = [(0.0, 4.5, -1, "P1"), (-1.5, 1.5, 1, "S1"), (33.0, 37.5, -1, "P2")]
BOW_PORT_T = (0.15, 0.35)


def hull_pt(k, y, off, sgn):
    """k = ('x', x) on the straight body or ('t', t) in the bow."""
    if k[0] == "x":
        return (k[1], y, sgn * (half_beam(y) - off))
    x, z, _, _ = outline(k[1], y, off)
    return (x, y, sgn * z)


def hull_shell(a, role, keys, rows, sgn, sw, th=HT, capr=0.0):
    """Closed shell over the columns keys and the row heights rows(x_nominal) (list of y, bottom to top)."""
    V, F = [], []
    nr = None
    for k in keys:
        xn = k[1] if k[0] == "x" else outline(k[1], DECK, None)[0]
        ys = rows(xn)
        nr = len(ys)
        for off in (0.0, th):
            for i, y in enumerate(ys):
                o = off
                if capr and i == nr - 1:
                    o = off + (capr if off == 0 else -capr)
                V.append(hull_pt(k, y, o, sgn))
    S = 2 * nr
    for c in range(len(keys) - 1):
        b, d = c * S, (c + 1) * S
        for i in range(nr - 1):
            F.append((b + i, d + i, d + i + 1, b + i + 1))
            F.append((b + nr + i, b + nr + i + 1, d + nr + i + 1, d + nr + i))
        F.append((b, b + nr, d + nr, d))
        F.append((b + nr - 1, d + nr - 1, d + S - 1, b + S - 1))
    for b in (0, (len(keys) - 1) * S):
        F.append(tuple(b + i for i in range(nr)) + tuple(b + nr + i for i in range(nr - 1, -1, -1)))
    return mesh(a, role, V, F, sw, keep=False)


def white_rows(x):
    b, t = boot(x), sheer(x)
    if x < -26:   # the wing: rows squeeze under the falling sheer
        return [b] + [lerp(b, t - .12, k / 6) for k in range(1, 7)] + [t]
    return [b, 2.0, PY0, PY1, 7.7, 9.2] + [t - .12, t]


def low_rows(top, bot, n):
    return lambda x: [lerp(bot(x), top(x), i / n) for i in range(n + 1)]


def porthole(a, tag, frame, w, depth_out, depth_in, h=PY1 - PY0):
    """Rounded porthole on a local frame: frame(u, v, d) -> boat position (d + = outboard).
    Chrome outer ring, white tunnel, inner oak ring, flat glass pane."""
    ow = rpoly([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], h * .48, 6)
    f = lambda d: (lambda p: frame(p[0], p[1], d))
    ring(a, "Ring" + tag, inset(ow, -.2), inset(ow, .1), f(depth_out - .12), f(depth_out + .1), "chrome")
    ring(a, "Tunnel" + tag, inset(ow, -.04), inset(ow, .06), f(-depth_in), f(depth_out - .05), "trim")
    ring(a, "InRing" + tag, inset(ow, -.24), inset(ow, .05), f(-depth_in - .1), f(-depth_in + .12), WOOD)
    prism(a, "CleanGlass" + tag, inset(ow, .03), f(depth_out - .28), f(depth_out - .14), "yacht_pane", keep=True)
    return ow


def port_cutter(a, frame, w, h=PY1 - PY0, d=3.0):
    ow = rpoly([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], h * .48, 6)
    ob = prism(a, "cutter", ow, lambda p: frame(p[0], p[1], -d), lambda p: frame(p[0], p[1], d), "black")
    a.parts.remove(ob)
    return ob


def drop(ob):
    bpy.data.objects.remove(ob)


def dado(a, tag, x0, x1, z, face, y0=0.0, wood=WOOD, h=3.2):
    """Skirting + wood dado + cap rail on a wall face at z (face = +1/-1: the side the room is on)."""
    if h:
        box(a, "Dado" + tag, x0, x1, y0, y0 + h, z - .02 * face, z + .07 * face, wood, bev=.01)
        box(a, "Cap" + tag, x0, x1, y0 + h - .02, y0 + h + .16, z - .02 * face, z + .16 * face, WOOD_DK, bev=.03)
    box(a, "Skirt" + tag, x0, x1, y0, y0 + .42, z - .02 * face, z + .13 * face, WOOD_DK, bev=.03)
    n = max(1, round((x1 - x0) / 2.2)) if h else 1
    for k in range(1, n):
        x = lerp(x0, x1, k / n)
        box(a, f"Joint{tag}{k}", x - .03, x + .03, y0 + .4, y0 + h, z, z + .085 * face, WOOD_DK, bev=0)


# ---------------------------------------------------------------- hull sides
LZ = 17.0   # inside face of the hull lining


def straight_frame(x, sgn, y=(PY0 + PY1) / 2):
    zc = half_beam(y)
    return lambda u, v, d: (x + u, y + v, sgn * (zc + v * 0.054 + d))


def hull_side(name, sgn):
    tagside = "port" if sgn < 0 else "starboard"
    with piece(name, f"Hull side, {tagside}: topsides, boot stripe, bottom paint, lining, portholes") as a:
        keys = [("x", float(x)) for x in AFT_COLS]
        ob = hull_shell(a, "Topside", keys, white_rows, sgn, WHITE, capr=.1)
        mine = [p for p in PORTS if p[2] == sgn]
        cuts = [port_cutter(a, straight_frame((p[0] + p[1]) / 2, sgn), p[1] - p[0]) for p in mine]
        cut(ob, cuts)
        for c in cuts:
            drop(c)

        def key(c):
            for x0, x1, _s, tag in mine:
                if x0 < c.x < x1:
                    # around a porthole: under, over, and the rim itself (not solid, the glass is)
                    if c.y > PY1 - .001:
                        return f"Over{tag}"
                    if c.y < PY0 + .001:
                        return f"Under{tag}"
                    return f"Rim{tag}", False
            for i, (lo, hi) in enumerate(((-40, -28), (-28, -24), (-24, -4.5), (-4.5, -1.5), (-1.5, 0), (0, 1.5), (1.5, 4.5), (4.5, 33), (33, 37.5), (37.5, 50))):
                if lo <= c.x < hi:
                    return f"Topside{i}"
        chunk(a, ob, key)
        # boot stripe and antifoul
        hull_shell(a, "Boot", keys[::1], low_rows(boot, lambda x: -0.95, 1), sgn, NAVY)
        hull_shell(a, "Bottom", keys, low_rows(lambda x: -0.95, lambda x: -2.6, 3), sgn, "sea_bottom")
        # rub rail: navy fender with a stainless strip
        fr = [((x, rub_y(x), sgn * half_beam(rub_y(x))), (0, 0, sgn)) for x in [-24.6] + [q for q in AFT_COLS if q >= 0]]
        sweep(a, "Rub", fr, [(-.1, -.22), (.12, -.22), (.24, -.1), (.24, .1), (.12, .22), (-.1, .22)], NAVY)
        sweep(a, "RubSS", fr, [(.2, -.07), (.3, -.045), (.3, .045), (.2, .07)], "steel")
        box(a, "RubEnd", -24.85, -24.45, 8.74, 9.26, sgn * 17.9, sgn * 18.3, "steel", bev=.08)
        # stepped moulding line low on the topsides
        fr = [((x, 2.6, sgn * half_beam(2.6)), (0, 0, sgn)) for x in (-31.9, 0, BOWX)]
        sweep(a, "Spray", fr, [(-.1, -.1), (.1, -.1), (.1, .0), (-.1, .16)], WHITE)
        # engine room air vents
        for i in range(5):
            x = -20.2 + i * 1.5
            pts = rpoly([(x, 6.0), (x + .95, 6.0), (x + 1.45, 7.5), (x + .5, 7.5)], .18, 3)
            zz = half_beam(6.75)
            ring(a, f"Vent{i}", inset(pts, -.12), inset(pts, .04), lambda p: (p[0], p[1], sgn * (zz - .1)),
                 lambda p: (p[0], p[1], sgn * (zz + .1)), "chrome")
            side(a, f"VentIn{i}", inset(pts, .02), sgn * (zz - .1), sgn * (zz + .05), "black")
        # caprail along the bulwark
        xs = [x for x in AFT_COLS if x >= -29] + []
        fr = [((x, sheer(x), sgn * (half_beam(sheer(x)) - HT / 2)), (0, 0, sgn)) for x in xs]
        sweep(a, "Cap", fr, [(-.42, -.02), (-.42, .1), (-.34, .16), (.34, .16), (.42, .1), (.42, -.02)], "teak")
        # hawse pipe / fairleads
        for x in (-18.0, 30.0):
            pts = rpoly([(x - .55, 11.0), (x + .55, 11.0), (x + .55, 11.5), (x - .55, 11.5)], .22, 4)
            for d0, d1 in ((17.42, 17.56), (17.98, 18.12)):
                ring(a, f"Fair{x}{d0}", inset(pts, -.14), inset(pts, .02), lambda p: (p[0], p[1], sgn * d0),
                     lambda p: (p[0], p[1], sgn * d1), "chrome")
                side(a, f"FairIn{x}{d0}", inset(pts, -.02), sgn * (d0 + .02), sgn * (d1 - .04), "black")

        # ---- lining (inside face at z = 17), split round the portholes
        z0, z1 = sgn * LZ, sgn * (LZ + .2)
        holes = sorted((p[0], p[1], p[3]) for p in mine)
        x = -4.0
        n = 0
        for h0, h1, tag in holes + [(47.5, 47.5, None)]:
            if h0 > x:
                box(a, f"Lining{n}", x, h0, 0, 9, z0, z1, LINER, bev=0, keep=True)
                n += 1
            if tag:
                box(a, f"LiningU{tag}", h0, h1, 0, PY0, z0, z1, LINER, bev=0, keep=True)
                box(a, f"LiningO{tag}", h0, h1, PY1, 9, z0, z1, LINER, bev=0, keep=True)
                porthole(a, tag, straight_frame((h0 + h1) / 2, sgn), h1 - h0, 0.0, half_beam(5.2) - LZ)
                # corner fillets between the round hole and the square cut in the lining
                ow = rpoly([(h0, PY0), (h1, PY0), (h1, PY1), (h0, PY1)], (PY1 - PY0) * .48, 6)
                sq = []
                for i in range(4):
                    cx, cy = [(h0, PY0), (h1, PY0), (h1, PY1), (h0, PY1)][i]
                    sq += [(cx, cy)] * 7
                ring(a, f"LiningF{tag}", sq, ow, lambda p: (p[0], p[1], z0), lambda p: (p[0], p[1], z1), LINER)
            x = h1
        # wood dado in the cabins, tile in the two bathrooms
        for x0, x1, wet in (((-4.0, 16.0, 0), (17.0, 25.75, 1), (26.75, 47.5, 0)) if sgn < 0 else ((-4.0, 4.0, 0), (5.0, 16.0, 1))):
            if wet:
                box(a, f"WetTile{x0}", x0, x1, 0, 4.6, sgn * (LZ - .05), sgn * (LZ + .02), "tile_bath", bev=.01)
                box(a, f"WetCap{x0}", x0, x1, 4.58, 4.72, sgn * (LZ - .1), sgn * (LZ + .02), "chrome", bev=.02)
                box(a, f"WetSk{x0}", x0, x1, 0, .42, sgn * (LZ - .13), sgn * (LZ + .02), "tile", bev=.03)
                for k in range(1, 4):
                    box(a, f"WetJ{x0}{k}", x0, x1, k * 1.15 - .015, k * 1.15 + .015, sgn * (LZ - .06), sgn * LZ, "grout", bev=0)
            else:
                dado(a, f"L{x0}", x0, x1, sgn * LZ, -sgn)
        # engine room side: painted, with frames
        box(a, "EngineLining", -26.4, -5.0, 0, 9, z0, z1, "paint_w", bev=0, keep=True)
        for i in range(6):
            fx = -25.2 + i * 3.75
            box(a, f"Rib{i}", fx - .16, fx + .16, 0, 9, sgn * (LZ - .28), sgn * (LZ + .05), "paint_w", bev=.03)
        for yy in (3.1, 6.6):
            box(a, f"Stringer{yy}", -26.4, -5.0, yy - .14, yy + .14, sgn * (LZ - .2), sgn * (LZ + .05), "paint_w", bev=.03)


hull_side("YachtHullPort", -1)
hull_side("YachtHullStarboard", 1)


# ---------------------------------------------------------------- bow
def bow_frame(sgn):
    t0, t1 = BOW_PORT_T
    y = (PY0 + PY1) / 2
    ax, az = outline(t0, y, None)
    bx, bz = outline(t1, y, None)
    mx, mz = outline((t0 + t1) / 2, y, None)
    d = Vector((bx - ax, 0, bz - az))
    w = d.length * .86
    d.normalize()
    n = Vector((-d.z, 0, d.x))
    if n.z < 0:
        n = -n
    # lean of the topside here
    lean = (outline((t0 + t1) / 2, PY1, None)[1] - outline((t0 + t1) / 2, PY0, None)[1]) / (PY1 - PY0)
    c = Vector((mx, y, mz))

    def f(u, v, dd):
        p = c + d * u + Vector((0, 1, 0)) * v + n * (dd + v * lean)
        return (p.x, p.y, sgn * p.z)
    return f, w


def lin_pt(t):
    """Vertical bow cabin lining: the hull outline at the sole, inset."""
    x, z, _, _ = outline(t, 0.0, .5)
    return x, z


with piece("YachtHullBow", "Flared bow, both sides: topsides, boot stripe, bottom, cabin lining, 2 portholes") as a:
    tk = [0.0] + TS
    for sgn, S in ((-1, "P"), (1, "S")):
        keys = [("t", t) for t in tk]
        ob = hull_shell(a, "Topside" + S, keys, white_rows, sgn, WHITE, capr=.1)
        frame, w = bow_frame(sgn)
        c = port_cutter(a, frame, w)
        cut(ob, [c])
        drop(c)

        def key(c, sgn=sgn, S=S):
            # which t band is this face in (outline x at its own height)
            band = 0
            for i, tt in enumerate((.15, .35, .5, .65, .8)):
                if c.x > outline(tt, c.y, .25)[0] - .02:
                    band = i + 1
            lvl = "Lo" if c.y < PY0 else "Mid" if c.y < PY1 else "Up" if c.y < 9.2 else "Blw"
            if band == 1 and lvl == "Mid":
                return f"Rim{S}", False
            return f"Top{S}{band}{lvl}"
        chunk(a, ob, key)
        hull_shell(a, "Boot" + S, keys, low_rows(boot, lambda x: -0.95, 1), sgn, NAVY)
        hull_shell(a, "Bottom" + S, keys, low_rows(lambda x: -0.95, lambda x: -2.6, 3), sgn, "sea_bottom")
        yr = rub_y
        fr, frs = [], []
        for t in tk:
            xn = outline(t, DECK, None)[0]
            x, z, nx, nz = outline(t, yr(xn), 0)
            fr.append(((x, yr(xn), sgn * z), (nx, 0, sgn * nz)))
            x, z, nx, nz = outline(t, 2.6 + .9 * smooth((xn - 48) / 28), 0)
            frs.append(((x, 2.6 + .9 * smooth((xn - 48) / 28), sgn * z), (nx, 0, sgn * nz)))
        sweep(a, "Rub" + S, fr, [(-.1, -.22), (.12, -.22), (.24, -.1), (.24, .1), (.12, .22), (-.1, .22)], NAVY)
        sweep(a, "RubSS" + S, fr, [(.2, -.07), (.3, -.045), (.3, .045), (.2, .07)], "steel")
        sweep(a, "Spray" + S, frs, [(-.1, -.1), (.1, -.1), (.1, .0), (-.1, .16)], WHITE)
        fr = []
        for t in tk:
            y = sheer(outline(t, DECK, None)[0])
            x, z, nx, nz = outline(t, y, HT / 2)
            fr.append(((x, y, sgn * z), (nx, 0, sgn * nz)))
        sweep(a, "Cap" + S, fr, [(-.42, -.02), (-.42, .1), (-.34, .16), (.34, .16), (.42, .1), (.42, -.02)], "teak")

        # lining: flat-ish strips, one per t band, split round the porthole
        def lin(role, t0, t1, y0, y1, sw, th=.16, keep=True, off=0.0):
            m = max(1, round((t1 - t0) / .05))
            pts = []
            for i in range(m + 1):
                x, z, nx, nz = outline(lerp(t0, t1, i / m), 0.0, .5 + off)
                pts.append((x, z, nx, nz))
            poly = [(p[0], sgn * p[1]) for p in pts] + [(p[0] + p[2] * th, sgn * (p[1] + p[3] * th)) for p in reversed(pts)]
            return slab(a, role, poly, y0, y1, sw, keep=keep)
        lin("Lining0" + S, 0.03, .15, 0, 9, LINER)
        lin("LiningU" + S, .15, .35, 0, PY0, LINER)
        lin("LiningO" + S, .15, .35, PY1, 9, LINER)
        for i, (t0, t1) in enumerate(((.35, .45), (.45, .55), (.55, .65), (.65, .75), (.75, .85))):
            lin(f"Lining{i + 1}{S}", t0, t1, 0, 9, LINER)
        lin("Dado" + S, 0.03, .85, 0, 3.2, WOOD, th=.07, keep=False, off=.05)
        lin("Skirt" + S, 0.03, .85, 0, .42, WOOD_DK, th=.13, keep=False, off=.11)
        lin("DCap" + S, 0.03, .85, 3.18, 3.36, WOOD_DK, th=.16, keep=False, off=.14)
        # porthole surround: a flat panel between the lining's cut and the round hole
        t0, t1 = BOW_PORT_T
        # depth from hull face to lining along the porthole axis
        mx, mz = outline((t0 + t1) / 2, (PY0 + PY1) / 2, None)
        lx, lz = outline((t0 + t1) / 2, 0.0, .5)[:2]
        depth = (Vector((mx, mz)) - Vector((lx, lz))).length
        depth_in = min(1.6, max(.4, depth))
        ow = porthole(a, "B" + S, frame, w, 0.05, depth_in)
        hw = w / .86 / 2 + .25
        sq = []
        for cx, cy in ((-hw, -.95), (hw, -.95), (hw, .95), (-hw, .95)):
            sq += [(cx, cy)] * 7
        ring(a, "LiningF" + S, sq, ow, lambda p: frame(p[0], p[1], -depth_in + .02),
             lambda p: frame(p[0], p[1], -depth_in + .16), LINER)
    # stainless stem band
    ys = [-.9 + i * (sheer(77) + .9) / 10 for i in range(11)]
    pipe(a, "Stem", [(stem_x(y) + .02, y, 0) for y in ys], .16, "steel", seg=8)

with piece("YachtHullBottom", "Closed bottom below the waterline (only seen under water)") as a:
    V, F = [], []
    cols = [("x", -27.0), ("x", 20.0), ("x", 48.0)] + [("t", t) for t in TS[1::2]]
    for k in cols:
        p = hull_pt(k, -2.6, .1, 1)
        V += [(p[0], -2.6, -p[2]), (p[0], -4.0 if p[0] < 60 else lerp(-4.0, -2.6, (p[0] - 60) / 12), 0), (p[0], -2.6, p[2])]
    for i in range(len(cols) - 1):
        b, c = i * 3, i * 3 + 3
        F += [(b, b + 1, c + 1, c), (b + 1, b + 2, c + 2, c + 1), (b, c, c + 2, b + 2)]
    F.append((0, 1, 2))
    mesh(a, "Bottom", V, F, "sea_bottom", keep=True, sharp=60)


# =============================================================== stern
with piece("YachtTransom", "Stern: transom bulwark with garage door, and the engine room's aft wall") as a:
    box(a, "Stern", -27, -26.4, -2.6, 9, -17.35, 17.35, WHITE, bev=.03, keep=True)
    for i in range(8):
        box(a, f"Rib{i}", -26.0, -25.7, 0, 9, -14.2 + i * 4.06 - .16, -14.2 + i * 4.06 + .16, "paint_w", bev=.03)
    box(a, "SternIn", -26.42, -25.95, 0, 8.6, -17.0, 17.0, "paint_w", bev=0, keep=True)
    # lower face above the platform, between the two flights of steps
    pr = [(-27.35, 4.45), (-26.05, 4.45), (-26.05, 12.2), (-26.35, 12.35), (-26.75, 12.35), (-26.95, 12.2)]
    prism(a, "Bulwark", pr, lambda p: (p[0], p[1], -10.95), lambda p: (p[0], p[1], 10.95), WHITE, keep=True, bev=.06)
    box(a, "Cap", -27.0, -26.1, 12.3, 12.48, -11.0, 11.0, "teak", bev=.06)
    lean = lambda y: -27.35 + (y - 4.45) * .4 / 7.75
    # tender garage door: seam, raised panel, two latches, gas-strut hinge covers
    gd = rpoly([(-8.2, 5.1), (8.2, 5.1), (8.2, 9.9), (-8.2, 9.9)], .7, 5)
    prism(a, "Seam", inset(gd, -.12), lambda p: (lean(p[1]) - .015, p[1], p[0]), lambda p: (lean(p[1]) + .3, p[1], p[0]), CAULK)
    prism(a, "Garage", gd, lambda p: (lean(p[1]) - .09, p[1], p[0]), lambda p: (lean(p[1]) + .3, p[1], p[0]), WHITE, bev=.04)
    for z in (-5.6, 5.6):
        x = lean(5.9)
        pipe(a, f"Latch{z}", [(x, 5.8, z - .6), (x - .3, 5.8, z - .45), (x - .3, 5.8, z + .45), (x, 5.8, z + .6)], .07, "chrome")
        box(a, f"Hinge{z}", lean(9.9) - .2, lean(9.9) + .1, 9.7, 10.15, z - .45, z + .45, "steel", bev=.05)
    box(a, "Stripe", lean(10.9) - .04, lean(10.9) + .2, 10.75, 11.05, -10.7, 10.7, NAVY, bev=.02)
    # stainless rail on top
    pipe(a, "Rail", [(-26.55, 14.4, -10.8), (-26.55, 14.4, 10.8)], .1, "chrome", keep=True)
    for i in range(6):
        z = -10.6 + i * 4.24
        pipe(a, f"Post{i}", [(-26.55, 12.4, z), (-26.55, 14.4, z)], .07, "chrome")
        a.lathe(f"PostB{i}", [(0, 0), (.17, 0), (.17, .06), (.08, .12), (0, .12)], "chrome", seg=12, loc=bl((-26.55, 12.46, z)))


def tread_pad(a, role, x0, x1, y, z0, z1, sw=TEAK, ln=CAULK, t=.07):
    """Tread covering: planks on a dark underlay, top exactly at y."""
    box(a, role + "U", x0 + .1, x1 - .1, y - t - .02, y - .03, z0 + .1, z1 - .1, ln, bev=0)
    n = 2 if x1 - x0 > 1 else 1
    w = (x1 - x0 - .2) / n
    for i in range(n):
        box(a, f"{role}P{i}", x0 + .1 + i * w + (.03 if i else 0), x0 + .1 + (i + 1) * w - (.03 if i < n - 1 else 0),
            y - t, y, z0 + .1, z1 - .1, sw, bev=.015)


for sgn, nm in ((-1, "Port"), (1, "Starboard")):
    with piece(f"YachtTransomSteps{nm}", "Six steps, swim platform to the aft deck") as a:
        z0, z1 = sgn * 10.95, sgn * 17.45
        for i in range(6):
            y = PLAT + 5.5 / 6 * (i + 1)
            x0 = -31.5 + i * 1.125
            yb = PLAT if i < 4 else 8.0 if i == 4 else 8.5
            box(a, f"Step{i + 1}", x0, x0 + 1.125 + (.05 if i < 5 else 0), yb, y - .05, z0, z1, WHITE, bev=.04, keep=True)
            tread_pad(a, f"T{i}", x0 + .02, x0 + 1.125, y, min(z0, z1) + .1, max(z0, z1) - .1)
            box(a, f"Nose{i}", x0 - .03, x0 + .12, y - .16, y, z0 + .1 * sgn, z1 - .1 * sgn, "steel", bev=.03)
        zz = sgn * 11.15
        pts = [(-31.2, 8.2, zz), (-30.8, 8.6, zz), (-26.9, 11.9, zz), (-26.3, 12.0, zz)]
        pipe(a, "Rail", pts, .09, "chrome")
        pipe(a, "RailPost", [(-31.2, 5.35, zz), (-31.2, 8.2, zz)], .08, "chrome")
        pipe(a, "RailPost2", [(-29.0, 7.1, zz), (-29.0, 10.15, zz)], .07, "chrome")


# =============================================================== decks
def planks(a, tag, rects_or_fn, y=DECK, pitch=.75, seam=.07, t=.25, sw=TEAK, butt=11.0, base=0.0, keep=True):
    """Fore-and-aft planks. rects_or_fn(z0, z1) -> list of (x at z0 start, x at z1 start, x at z0 end, x at z1 end)."""
    V, F = [], []

    def plank(xa0, xa1, xb0, xb1, z0, z1):
        b = len(V)
        V.extend([(xa0, y - t, z0), (xb0, y - t, z0), (xb1, y - t, z1), (xa1, y - t, z1),
                  (xa0, y, z0), (xb0, y, z0), (xb1, y, z1), (xa1, y, z1)])
        F.extend([(b + 4, b + 7, b + 6, b + 5), (b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5),
                  (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)])
    lo, hi = rects_or_fn[0], rects_or_fn[1]
    fn = rects_or_fn[2]
    k0 = math.floor((lo - base) / pitch)
    k1 = math.ceil((hi - base) / pitch)
    for k in range(k0, k1):
        z0, z1 = max(lo, base + k * pitch + seam / 2), min(hi, base + (k + 1) * pitch - seam / 2)
        if z1 - z0 < .05:
            continue
        for xa0, xa1, xb0, xb1 in fn(z0, z1):
            if min(xb0, xb1) - max(xa0, xa1) < .1:
                continue
            # butt joints, staggered
            cuts = [c for c in (butt * n + (k % 4) * butt / 4 for n in range(-6, 12)) if max(xa0, xa1) + 1.2 < c < min(xb0, xb1) - 1.2]
            s0, s1 = xa0, xa1
            for c in cuts:
                plank(s0, s1, c - seam / 2, c - seam / 2, z0, z1)
                s0 = s1 = c + seam / 2
            plank(s0, s1, xb0, xb1, z0, z1)
    bm = bmesh.new()
    vs = [bm.verts.new(bl(v)) for v in V]
    for f in F:
        bm.faces.new([vs[i] for i in f])
    # wind every face outward: tops up, sides away from their plank (recalc is unreliable on open boxes)
    bm.normal_update()
    for i, f in enumerate(bm.faces):
        c = sum((v.co for v in vs[i // 5 * 8:i // 5 * 8 + 8]), Vector()) / 8
        if f.normal.dot(f.calc_center_median() - c) < 0:
            f.normal_flip()
    return a._finish(tag, bm, sw, keep=keep, recalc=False)


def deck_rect(a, tag, x0, x1, z0, z1, y=DECK, bot=9.35, **kw):
    under = kw.pop("under", CAULK)
    box(a, "Under" + tag, x0, x1, bot, y - .035, z0, z1, under, bev=0, keep=True)
    planks(a, "CleanDeck" + tag, (z0, z1, lambda a0, a1: [(x0, x0, x1, x1)]), y=y, **kw)


ENG = (-21.75, -9.75, -10.5, -4.5)       # engine room hatch
CAB = (31.8, 45.0, 4.2, 10.2)            # cabin stairs opening

with piece("YachtDeckAft", "Aft deck with the engine room hatch; teak on a white margin") as a:
    e = ENG
    deck_rect(a, "A", -26.0, -24.75, -10.95, 10.95)
    deck_rect(a, "B", -24.75, e[0], -17, 17)
    deck_rect(a, "C", e[0], e[1], -17, e[2])
    deck_rect(a, "D", e[0], e[1], e[3], 17)
    deck_rect(a, "E", e[1], -5.0, -17, 17)
    for s in (-1, 1):
        box(a, f"Margin{s}", -24.75, -5.0, 9.35, 9.94, s * 17, s * 17.5, WHITE, bev=0, keep=True)
        box(a, f"Drain{s}", -24.0, -5.0, 9.9, 9.95, s * 17.05, s * 17.15, "black", bev=0)
    # hatch: white liner, low coaming, stainless rail on three sides
    y0, y1 = 9.0, 10.32
    box(a, "Lin1", e[0], e[1], y0, y1, e[2] - .02, e[2] + .14, WHITE, bev=.04)
    box(a, "Lin2", e[0], e[1], y0, y1, e[3] - .14, e[3] + .02, WHITE, bev=.04)
    box(a, "Lin3", e[0] - .02, e[0] + .14, y0, y1, e[2], e[3], WHITE, bev=.04)
    box(a, "Lin4", e[1] - .1, e[1] + .02, y0, 9.98, e[2], e[3], "steel", bev=.03)
    for tag, pts in (("P", [(e[1] - .2, e[2] + .07), (e[0] + .07, e[2] + .07)]),
                     ("S", [(e[1] - .2, e[3] - .07), (e[0] + .07, e[3] - .07)]),
                     ("A", [(e[0] + .07, e[2] + .07), (e[0] + .07, e[3] - .07)])):
        for h, r in ((3.6, .1), (1.9, .06)):
            pipe(a, f"HRail{tag}{h}", [(p[0], DECK + h, p[1]) for p in pts], r, "chrome", keep=True)
        n = 3 if tag == "A" else 5
        for i in range(n):
            x, z = lerp(pts[0][0], pts[1][0], i / (n - 1)), lerp(pts[0][1], pts[1][1], i / (n - 1))
            pipe(a, f"HPost{tag}{i}", [(x, 10.25, z), (x, DECK + 3.6, z)], .08, "chrome")

for sgn, nm in ((-1, "Port"), (1, "Starboard")):
    with piece(f"YachtDeckSide{nm}", "Side deck beside the deckhouse") as a:
        z0, z1 = sorted((sgn * 11.25, sgn * 17))
        deck_rect(a, "A", -5.0, 49.5, z0, z1)
        box(a, "Margin", -5.0, 49.5, 9.35, 9.94, sgn * 17, sgn * 17.45, WHITE, bev=0, keep=True)
        box(a, "Drain", -5.0, 48.0, 9.9, 9.95, sgn * 17.05, sgn * 17.15, "black", bev=0)


def bow_poly(x0, y, off, n=18):
    """Plan outline (x, z) of the bow forward of x0, inset off from the hull at height y."""
    pts = []
    for i in range(n + 1):
        t = i / n
        x, z = outline(t, y, off)[:2]
        if x > x0 + .05 and z > 0.02:
            pts.append((x, z))
    z0 = z_at(x0, y, off)
    tip = max(outline(t / 200, y, off)[0] for t in range(150, 201) if outline(t / 200, y, off)[1] > .001)
    half = [(x0, z0)] + pts
    return half + [(tip, 0.0)] + [(x, -z) for x, z in reversed(half)]


def fore_start(z):
    """Where the foredeck teak starts: under the deckhouse front (its floor carries on inside)."""
    z = abs(z)
    if z > 11.0:
        return 49.5
    return front_x(DECK) - .3 + (1.5 if z < 4.9 else 1.5 * (11.3 - z) / 6.4)


def front_x(y):
    """Raked front corner line of the deckhouse."""
    return 49.9 - .1 * (y - DECK) if y <= 13.6 else 49.54 - RAKE * (y - 13.6)


RAKE = 0.5
with piece("YachtDeckFore", "Foredeck: teak laid to a white covering board, no fittings") as a:
    slab(a, "Under", bow_poly(49.5, DECK, .45), 9.35, 9.9, WHITE, keep=True)
    slab(a, "Caulk", bow_poly(49.5, DECK, 1.3), 9.5, 9.965, CAULK, keep=True)
    lim = z_at(49.5, DECK, 1.02)

    def ends(z0, z1):
        def xe(z):
            lo, hi = 49.5, 76.0
            for _ in range(30):
                m = (lo + hi) / 2
                if z_at(m, DECK, 1.02) > abs(z):
                    lo = m
                else:
                    hi = m
            return lo
        return [(fore_start(z0), fore_start(z1), xe(z0), xe(z1))]
    planks(a, "CleanDeck", (-lim, lim, ends))
    box(a, "KingPlank", 51.2, 74.6, 9.7, 10.02, -.32, .32, "teak", bev=.01)


with piece("YachtSoleSalon", "Salon and galley floor, wide oak planks") as a:
    kw = dict(pitch=1.5, seam=.05, sw="floor_wood", under="floor_wood_dk", butt=9.0)
    deck_rect(a, "A", -5.0, 30.0, -10.4, 10.4, **kw)
with piece("YachtSoleWheelhouse", "Wheelhouse floor with the cabin stairs opening") as a:
    c = CAB
    deck_rect(a, "A", 30.0, c[0], -10.4, 10.4, **kw)
    deck_rect(a, "B", c[0], c[1], -10.4, c[2], **kw)
    deck_rect(a, "C", c[1], 49.5, -10.4, 10.4, **kw)
    planks(a, "CleanDeckD", (-10.35, 10.35, lambda z0, z1: [(49.5, 49.5, fore_start(z0) - .03, fore_start(z1) - .03)]),
           pitch=1.5, seam=.05, sw="floor_wood")
    box(a, "Edge", c[0], c[1], 9.35, 9.965, c[3], 10.4, "floor_wood_dk", bev=0, keep=True)
    for tag, q in (("1", (c[0], c[1], c[2] - .02, c[2] + .12)), ("2", (c[0], c[1], c[3] - .12, c[3] + .02)),
                   ("3", (c[0] - .02, c[0] + .12, c[2], c[3])), ("4", (c[1] - .06, c[1] + .02, c[2], c[3]))):
        box(a, "Lin" + tag, q[0], q[1], 9.0, 10.03, q[2], q[3], WOOD_DK, bev=.02)


# ---------------------------------------------------------------- lower deck soles
def tiles(a, tag, x0, x1, z0, z1, y, sw, grout, p=1.0):
    box(a, "Grout" + tag, x0, x1, y - .5, y - .03, z0, z1, grout, bev=0, keep=True)
    nx, nz = max(1, round((x1 - x0) / p)), max(1, round((z1 - z0) / p))
    V, F = [], []
    for i in range(nx):
        for j in range(nz):
            xa, xb = x0 + (x1 - x0) * i / nx + .025, x0 + (x1 - x0) * (i + 1) / nx - .025
            za, zb = z0 + (z1 - z0) * j / nz + .025, z0 + (z1 - z0) * (j + 1) / nz - .025
            b = len(V)
            V += [(xa, y, za), (xb, y, za), (xb, y, zb), (xa, y, zb), (xa, y - .1, za), (xb, y - .1, za), (xb, y - .1, zb), (xa, y - .1, zb)]
            F += [(b, b + 3, b + 2, b + 1), (b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)]
    mesh(a, "CleanFloor" + tag, V, F, sw, keep=True)


with piece("YachtSoleEngine", "Engine room sole: painted steel plates with an anti-slip tread") as a:
    box(a, "Under", -26.4, -5, -.5, -.04, -17.1, 17.1, "sea_iron", bev=0, keep=True)
    V, F = [], []
    for i in range(6):
        for j in range(8):
            x0, z0 = -26.3 + i * 3.55, -17 + j * 4.25
            box(a, f"Plate{i}_{j}", x0 + .03, x0 + 3.52, -.1, 0, z0 + .03, z0 + 4.22, "steel_dk", bev=.02)
            for u in range(4):
                for v in range(5):
                    cx, cz = x0 + .5 + u * .85, z0 + .45 + v * .84
                    s = 1 if (u + v) % 2 else -1
                    b = len(V)
                    V += [(cx - .2, 0.0, cz - .2 * s), (cx + .05, 0.0, cz - .05 * s + .05), (cx + .2, 0.0, cz + .2 * s), (cx - .05, 0.0, cz + .05 * s - .05), (cx, .035, cz)]
                    F += [(b, b + 1, b + 4), (b + 1, b + 2, b + 4), (b + 2, b + 3, b + 4), (b + 3, b, b + 4)]
    mesh(a, "Tread", V, F, "steel", collide=False)
for ob in lib.assets[-1]["objects"]:
    if ob["swatch"] == "steel_dk":   # the plates are the floor
        ob["collide"] = True

with piece("YachtSoleMaster", "Master cabin carpet (L shaped round the ensuite)") as a:
    box(a, "CleanCarpetA", -4.0, 16.0, -.5, 0, -17.1, 5.0, "carpet", bev=.02)
    box(a, "CleanCarpetB", -4.0, 4.5, -.5, 0, 5.0, 17.1, "carpet", bev=.02)
with piece("YachtSoleEnsuite", "Master ensuite tile") as a:
    tiles(a, "", 4.5, 16.5, 5.0, 17.1, 0, "tile_bath", "grout")
with piece("YachtSoleDayHead", "Day head tile") as a:
    tiles(a, "", 16.5, 26.25, -17.1, -5.0, 0, "tile_bath", "grout")
with piece("YachtSoleLobby", "Lobby, passage and stair foot, oak planks") as a:
    kw2 = dict(y=0, bot=-.5, pitch=1.5, seam=.05, sw="floor_wood", under="floor_wood_dk", butt=9.0)
    deck_rect(a, "A", 16.0, 31.8, -5.0, 10.4, **kw2)
    deck_rect(a, "B", 31.8, 48.0, -5.0, 3.4, **kw2)
    deck_rect(a, "C", 31.8, 48.0, 3.4, 10.4, **kw2)
with piece("YachtSoleTwin", "Twin cabin carpet") as a:
    box(a, "CleanCarpet", 26.25, 48.0, -.5, 0, -17.1, -5.0, "carpet", bev=.02)
with piece("YachtSoleBow", "Bow cabin carpet, to the hull lining") as a:
    slab(a, "CleanCarpet", bow_poly(48.0, 0.0, .42), -.5, 0, "carpet", keep=True)
with piece("YachtSoleStorage", "Closed-off storage void floor") as a:
    box(a, "Floor", 17, 47.5, -.5, 0, 11.3, 17.1, "floor_wood_dk", bev=0, keep=True)

# ---------------------------------------------------------------- swim platform
with piece("YachtSwimPlatform", "Swim platform with teak, stainless edge and hull-coloured skirt") as a:
    pl = rpoly([(-42.0, -17.0), (-31.9, -17.0), (-31.9, 17.0), (-42.0, 17.0)], [1.7, .02, .02, 1.7], 6)
    slab(a, "Plate", pl, 3.45, 4.42, WHITE, keep=True, bev=.08)
    slab(a, "PlateIn", [(-32.0, -17.45), (-26.9, -17.45), (-26.9, 17.45), (-32.0, 17.45)], 3.45, 4.42, WHITE, keep=True)
    ex = lambda z: (lambda w: -42 + .55 + (w * w * .35 if w > 0 else 0))(max(0, abs(z) - 15.2))
    box(a, "Caulk", -41.3, -27.3, 4.2, 4.465, -16.3, 16.3, CAULK, bev=0, keep=True)
    planks(a, "CleanDeck", (-16.4, 16.4, lambda z0, z1: [(ex(z0), ex(z1), -31.5, -31.5) if abs(z0 + z1) > 21.9 else (ex(z0), ex(z1), -27.35, -27.35)]), y=4.5)
    # stainless rub edge round the outside
    port = [(q[0], 3.95, q[1]) for q in pl if q[1] < 0 and q[0] < -31.95]
    star = [(q[0], 3.95, q[1]) for q in pl if q[1] > 0 and q[0] < -31.95]
    path = [(-32.0, 3.95, -17.0)] + sorted(port, key=lambda q: (-q[0], q[2])) + sorted(star, key=lambda q: (q[0], q[2])) + [(-32.0, 3.95, 17.0)]
    clean = [path[0]]
    for q in path[1:]:
        if (Vector(q) - Vector(clean[-1])).length > .05:
            clean.append(q)
    pipe(a, "Edge", clean, .16, "steel", seg=8)
    # skirt: hull carried aft under the platform
    sk = lambda d: rpoly([(-40.6 + d, -15.9 + d), (-26.8, -15.9 + d), (-26.8, 15.9 - d), (-40.6 + d, 15.9 - d)], [2.6, .02, .02, 2.6], 6)

    def loft(role, y0, d0, y1, d1, sw, keep=False):
        A, B = sk(d0), sk(d1)
        n = len(A)
        V = [(p[0], y0, p[1]) for p in A] + [(p[0], y1, p[1]) for p in B]
        mesh(a, role, V, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], sw, keep)
    loft("Skirt", -.25, .5, 3.5, 0, WHITE, keep=True)
    loft("Boot", -.95, .56, -.22, .47, NAVY)
    loft("Bottom", -2.6, 1.8, -.93, .57, "sea_bottom")
    # courtesy lights in the skirt edge and two rod-style grab recesses
    for z in (-9, 9):
        a.tube(f"Lt{z}", bl((-41.95, 3.95, z)), bl((-42.2, 3.95, z)), .2, .18, "chrome", seg=16)


# =============================================================== lower deck bulkheads
def wall(a, tag, axis, c, a0, a1, y0, y1, gaps=(), th=1.0, sw=LINER, faces=(None, None), casing=WOOD_DK):
    """Straight wall on axis 'x' or 'z' at constant c. gaps: (g0, g1, top). faces: finish for the
    negative / positive side: 'wood', 'tile', 'plain' or None."""
    def bx(role, u0, u1, v0, v1, w0, w1, s, **k):
        if axis == "x":
            return box(a, role, u0, u1, v0, v1, w0, w1, s, **k)
        return box(a, role, w0, w1, v0, v1, u0, u1, s, **k)
    runs = []
    p = a0
    for g0, g1, top in sorted(gaps):
        runs.append((p, g0))
        bx(f"Head{tag}{g0:.0f}", g0, g1, top, y1, c - th / 2, c + th / 2, sw, bev=0, keep=True)
        # cased opening
        for s in (-1, 1):
            f = c + s * th / 2
            for u0, u1 in ((g0 - .32, g0 + .06), (g1 - .06, g1 + .32)):
                bx(f"Case{tag}{g0:.0f}{s}{u0:.1f}", u0, u1, y0, top + .3, f - .05, f + .12 * s, casing, bev=.03)
            bx(f"CaseT{tag}{g0:.0f}{s}", g0 - .32, g1 + .32, top - .06, top + .3, f - .05, f + .14 * s, casing, bev=.03)
        for u0, u1 in ((g0 - .02, g0 + .07), (g1 - .07, g1 + .02)):
            bx(f"Jamb{tag}{g0:.0f}{u0:.1f}", u0, u1, y0, top, c - th / 2, c + th / 2, casing, bev=0)
        bx(f"JambT{tag}{g0:.0f}", g0, g1, top - .07, top + .02, c - th / 2, c + th / 2, casing, bev=0)
        p = g1
    runs.append((p, a1))
    for i, (u0, u1) in enumerate(runs):
        if u1 - u0 < .05:
            continue
        bx(f"Wall{tag}{i}", u0, u1, y0, y1, c - th / 2, c + th / 2, sw, bev=0, keep=True)
        for s, fin in zip((-1, 1), faces):
            if not fin:
                continue
            f = c + s * th / 2
            g = .32 if gaps else 0
            q0, q1 = u0 + (g if i else 0), u1 - (g if i < len(runs) - 1 else 0)
            if q1 - q0 < .1:
                continue
            if fin == "wood":
                bx(f"Dado{tag}{i}{s}", q0, q1, y0, y0 + 3.2, f - .02 * s, f + .07 * s, WOOD, bev=.01)
                bx(f"DCap{tag}{i}{s}", q0, q1, y0 + 3.18, y0 + 3.36, f - .02 * s, f + .16 * s, WOOD_DK, bev=.03)
                n = max(1, round((q1 - q0) / 2.2))
                for k in range(1, n):   # board joints
                    u = lerp(q0, q1, k / n)
                    bx(f"Joint{tag}{i}{s}{k}", u - .03, u + .03, y0 + .4, y0 + 3.2, f, f + .085 * s, WOOD_DK, bev=0)
            if fin == "tile":
                bx(f"Tile{tag}{i}{s}", q0, q1, y0, y0 + 4.6, f - .02 * s, f + .05 * s, "tile_bath", bev=.01)
                bx(f"TCap{tag}{i}{s}", q0, q1, y0 + 4.58, y0 + 4.72, f - .02 * s, f + .1 * s, "chrome", bev=.02)
                for k in range(1, 4):
                    bx(f"TJ{tag}{i}{s}{k}", q0, q1, y0 + k * 1.15 - .015, y0 + k * 1.15 + .015, f, f + .06 * s, "grout", bev=0)
            if fin != "plain":
                bx(f"Skirt{tag}{i}{s}", q0, q1, y0, y0 + .42, f - .02 * s, f + .13 * s, WOOD_DK if fin == "wood" else "tile", bev=.03)


H = 9.05   # lower walls run up into the ceiling
DT = 8.1   # lower door openings
with piece("YachtBulkheadEngine", "Watertight bulkhead, engine room / master cabin") as a:
    wall(a, "", "z", -4.5, -17.15, 17.15, 0, H, faces=("plain", "wood"))
    for z in (-13.5, -9, -4.5, 0, 4.5, 9, 13.5):   # stiffeners on the engine side
        box(a, f"Stiff{z}", -5.3, -4.95, 0, 9, z - .12, z + .12, "paint_w", bev=.03)
    box(a, "EngineFace", -5.06, -4.98, 0, 9, -17.0, 17.0, "paint_w", bev=0)
with piece("YachtWallMaster", "Master cabin / lobby wall with door opening") as a:
    wall(a, "A", "z", 16.5, -17.15, 5.25, 0, H, gaps=[(-3.3, 2.7, DT)], faces=("wood", "wood"))
with piece("YachtWallEnsuite", "Ensuite walls: sliding door opening, tiled inside") as a:
    wall(a, "A", "x", 5.25, 4.0, 16.0, 0, H, gaps=[(10.2, 15.6, DT)], faces=("wood", "tile"))
    wall(a, "B", "z", 4.5, 5.75, 17.15, 0, H, faces=("wood", "tile"))
    wall(a, "C", "z", 16.5, 5.25, 17.15, 0, H, faces=("tile", None))
    box(a, "SkirtLobby", 16.98, 17.13, 0, .42, 5.25, 10.3, WOOD_DK, bev=.03)
    box(a, "DadoLobby", 16.98, 17.07, 0, 3.2, 5.25, 10.3, WOOD, bev=.01)
    box(a, "CapLobby", 16.98, 17.16, 3.18, 3.36, 5.25, 10.3, WOOD_DK, bev=.03)
with piece("YachtWallHeadTwin", "Day head and twin cabin walls, two door openings") as a:
    wall(a, "A", "x", -4.95, 17.0, 47.5, 0, H, gaps=[(18.3, 24.3, DT), (34.2, 39.9, DT)], faces=(None, "wood"))
    wall(a, "B", "z", 26.25, -17.15, -5.45, 0, H, faces=("tile", "wood"))
    # room-side finishes of the passage wall differ per room
    box(a, "TileA", 24.58, 25.75, 0, 4.6, -5.5, -5.43, "tile_bath", bev=.01)
    for x0, x1 in ((26.75, 33.88), (40.22, 47.5)):
        box(a, f"DadoT{x0}", x0, x1, 0, 3.2, -5.52, -5.43, WOOD, bev=.01)
        box(a, f"CapT{x0}", x0, x1, 3.18, 3.36, -5.61, -5.43, WOOD_DK, bev=.03)
        box(a, f"SkT{x0}", x0, x1, 0, .42, -5.58, -5.43, WOOD_DK, bev=.03)
with piece("YachtWallStair", "Stair enclosure wall with the laundry niche opening") as a:
    wall(a, "A", "x", 3.67, 31.3, 47.5, 0, H, gaps=[(45.25, 47.45, 7.4)], faces=("wood", "plain"))
    box(a, "EndCap", 31.24, 31.36, 0, 9, 3.12, 4.22, WOOD_DK, bev=.03)
    box(a, "NicheBack", 45.06, 45.22, 0, 9, 4.17, 10.3, LINER, bev=0, keep=True)
with piece("YachtWallLobbySide", "Lobby and stairwell side wall (closes off the storage void)") as a:
    wall(a, "A", "x", 10.8, 17.0, 47.5, 0, H, faces=("wood", None))
with piece("YachtBulkheadBow", "Bow cabin bulkhead with door opening") as a:
    wall(a, "A", "z", 48.0, -17.15, 17.15, 0, H, gaps=[(-3.3, 2.7, DT)], faces=("wood", "wood"))
with piece("YachtBulkheadChain", "Chain locker bulkhead at the head of the bow cabin") as a:
    zc = z_at(68.25, 0.0, .55)
    wall(a, "A", "z", 68.25, -zc, zc, 0, H, th=.6, faces=("wood", None))
    # padded headboard panel
    for i in range(3):
        box(a, f"Pad{i}", 67.7, 67.95, 3.5, 6.6, -3.75 + i * 2.5 + .04, -1.25 + i * 2.5 - .04, "fab_oat", bev=.1, seg=2)


# =============================================================== ceilings
def downlight(a, k, x, y, z):
    a.lathe(f"Trim{k}", [(.0, 0), (.42, 0), (.5, .04), (.46, .1), (0, .1)], "chrome", seg=20, loc=bl((x, y - .07, z)))
    a.lathe(f"Bulb{k}", [(0, 0), (.3, 0), (.3, .06), (0, .06)], "bulb", seg=16, loc=bl((x, y - .1, z)))


def ceiling(name, rects, y, lights, sw="ceiling", strips=3.6, bright=.3, rng=16, th=.35, note="", poly=None, trim=WOOD):
    with piece(name, note or "Ceiling panel with flush downlights") as a:
        if poly:
            slab(a, "Panel", poly, y, y + th, sw, keep=True)
        for i, (x0, x1, z0, z1) in enumerate(rects):
            if not poly:
                box(a, f"Panel{i}", x0, x1, y, y + th, z0, z1, sw, bev=0, keep=True)
            n = max(1, round((x1 - x0) / strips))
            for k in range(1, n):
                x = lerp(x0, x1, k / n)
                box(a, f"Strip{i}_{k}", x - .08, x + .08, y - .06, y + .02, z0, z1, trim, bev=.02)
        for k, (x, z) in enumerate(lights):
            downlight(a, k, x, y, z)
        if lights:
            a.light("Bulb0", brightness=bright, range_=rng)


e = ENG
ceiling("YachtCeilingEngine", [(-26.0, e[0], -17.4, 17.4), (e[0], e[1], -17.4, e[2]), (e[0], e[1], e[3], 17.4), (e[1], -5.0, -17.4, 17.4)],
        9.0, [(-15.7, 4.2), (-23.6, -8), (-23.6, 8), (-7.4, -8), (-7.4, 8)], sw="plastic_g", trim="paint_w", rng=22, bright=.32,
        note="Engine room deckhead: insulation panels, frames, lights")
ceiling("YachtCeilingMaster", [(-4.0, 16.0, -17.4, 4.75), (-4.0, 4.0, 4.75, 17.4)], 9.0, [(10.5, -3.0), (-1.8, -9.5), (10.5, -9.5), (0, 11)], rng=20)
ceiling("YachtCeilingEnsuite", [(5.0, 16.0, 5.75, 17.4)], 9.0, [(10.5, 11.4), (7.5, 14.5)], rng=14)
ceiling("YachtCeilingDayHead", [(17.0, 25.75, -17.4, -5.45)], 9.0, [(21.4, -11.2)], rng=13)
ceiling("YachtCeilingTwin", [(26.75, 47.5, -17.4, -5.45)], 9.0, [(37.0, -10.5), (30, -8), (44, -8)], rng=16)
ceiling("YachtCeilingLobby", [(17.0, 31.8, -4.45, 10.3), (31.8, 47.5, -4.45, 3.17), (45.22, 47.5, 4.17, 10.3)], 9.0,
        [(24.4, 2.9), (35, -.6), (43, -.6)], rng=18)
ceiling("YachtCeilingBow", [(48.5, 60.0, -13.3, 13.3)], 9.0, [(57, 0), (53, -8), (53, 8), (64, 0)], rng=20,
        poly=[p for p in bow_poly(48.5, 0.0, .42) if p[0] < 68.5] and [(x, z) for x, z in bow_poly(48.5, 0.0, .3)])


# =============================================================== deckhouse
HZ, HZI = 11.3, 10.3               # outer / inner faces of the side walls
HTOP = 19.0
SILL, HEAD = 14.0, 17.7            # window opening


def rake_box(a, role, x0, y0, y1, z0, z1, sw, back=0.0, keep=True, fwd=0.0):
    """Side wall piece from x0 to the raked front corner."""
    pts = [(x0, y0), (front_x(y0) - back + fwd, y0)]
    if y0 < 13.6 < y1:
        pts.append((front_x(13.6) - back + fwd, 13.6))
    pts += [(front_x(y1) - back + fwd, y1), (x0, y1)]
    side(a, role, pts, z0, z1, sw, keep=keep)


def win_side(a, tag, x0, x1, sgn, raked=False, y0=SILL, y1=HEAD):
    """Window in a side wall: glass, black outer frame, oak inner frame."""
    k = RAKE if raked else 0
    P = rpoly([(x0, y0), (x1, y0), (x1 - k * (y1 - y0), y1), (x0, y1)], .5, 5)
    s = sgn
    ring(a, "FrOut" + tag, inset(P, -.3), inset(P, .16), lambda p: (p[0], p[1], s * (HZ - .15)), lambda p: (p[0], p[1], s * (HZ + .1)), "panel_dk")
    ring(a, "Reveal" + tag, inset(P, -.02), inset(P, .1), lambda p: (p[0], p[1], s * (HZI + .02)), lambda p: (p[0], p[1], s * (HZ - .1)), "panel_dk")
    ring(a, "FrIn" + tag, inset(P, -.32), inset(P, .14), lambda p: (p[0], p[1], s * (HZI - .1)), lambda p: (p[0], p[1], s * (HZI + .06)), WOOD_DK)
    side(a, "CleanGlass" + tag, inset(P, .06), s * (HZ - .55), s * (HZ - .4), "yacht_pane", keep=True)


def house_side(name, sgn, wins, door=None):
    """wins: (tag, x0, x1, raked). Wall cut into convex pieces: sill band, head band, piers."""
    with piece(name, "Deckhouse side wall: gelcoat outside, cream and oak inside, dark window band") as a:
        s = sgn
        mid = s * 10.75
        for part, z0, z1, sw in (("O", mid, s * HZ, WHITE), ("I", s * HZI, mid, LINER)):
            bk = 0 if part == "O" else .05
            if door:
                box(a, part + "SillA", -5.0, door[0], DECK - .6, SILL, z0, z1, sw, bev=0, keep=True)
                rake_box(a, part + "SillB", door[1], DECK - .6, SILL, z0, z1, sw, back=bk)
            else:
                rake_box(a, part + "Sill", -5.0, DECK - .6, SILL, z0, z1, sw, back=bk)
            rake_box(a, part + "Head", -5.0, HEAD, HTOP, z0, z1, sw, back=bk)
            x = -5.0
            ends_ = sorted([(w[1], w[2], w[3]) for w in wins] + ([(door[0], door[1], False)] if door else []))
            for i, (x0, x1, rk) in enumerate(ends_):
                if x0 - x > .02:
                    box(a, f"{part}Pier{i}", x, x0, SILL, HEAD, z0, z1, sw, bev=0, keep=True)
                x = x1
                if rk:   # raked pier up to the corner
                    side(a, f"{part}PierF", [(x1, SILL), (front_x(SILL) - bk, SILL), (front_x(HEAD) - bk, HEAD), (x1 - RAKE * (HEAD - SILL), HEAD)],
                         z0, z1, sw, keep=True)
        for tag, x0, x1, rk in wins:
            win_side(a, tag, x0, x1, s, rk)
        # dark band joining the windows
        g = [(w[1], w[2]) for w in wins]
        fill = []
        for (p0, p1), (q0, _q1) in zip(g, g[1:]):
            if door and p1 < door[0] < q0:
                fill += [(p1 + .2, door[0] - .3), (door[1] + .3, q0 - .2)]
            else:
                fill.append((p1 + .2, q0 - .2))
        for i, (x0, x1) in enumerate(fill):
            box(a, f"Band{i}", x0, x1, SILL - .3, HEAD + .3, s * (HZ - .05), s * (HZ + .06), "panel_dk", bev=.02)
        # aft end of the band sweeps to a point
        side(a, "BandTip", [(-4.7, SILL + .9), (g[0][0] - .2, SILL - .3), (g[0][0] - .2, HEAD + .3), (-4.1, HEAD + .3)],
             s * (HZ - .05), s * (HZ + .06), "panel_dk")
        # navy accent + stainless grab rail along the side deck
        x1 = door[0] - .5 if door else 46.5
        box(a, "Accent", -4.8, x1, 11.35, 11.6, s * (HZ - .05), s * (HZ + .05), NAVY, bev=.02)
        yr, zr = 13.0, s * (HZ + .32)
        pipe(a, "Grab", [(-3.6, yr, zr), (x1 - .8, yr, zr)], .08, "chrome")
        n = max(2, round((x1 + 2.8) / 6))
        for i in range(n + 1):
            x = lerp(-3.6, x1 - .8, i / n)
            pipe(a, f"GrabP{i}", [(x, yr, s * (HZ - .05)), (x, yr, zr)], .07, "chrome", seg=6)
        # base moulding outside, dado inside
        box(a, "Base", -5.0, door[0] - .3 if door else 49.6, DECK, DECK + .3, s * (HZ - .05), s * (HZ + .1), WHITE, bev=.06)
        if door:
            box(a, "Base2", door[1] + .3, 49.6, DECK, DECK + .3, s * (HZ - .05), s * (HZ + .1), WHITE, bev=.06)
        for i, (x0, x1) in enumerate(((-4.0, 29.5), (30.5, door[0] - .32), (door[1] + .32, 49.4)) if door else ((-4.0, 29.5), (30.5, 49.4))):
            dado(a, f"I{i}", x0, x1, s * HZI, -s, y0=DECK)
        if door:
            d0, d1 = door[:2]
            for x0, x1 in ((d0 - .3, d0 + .06), (d1 - .06, d1 + .3)):
                box(a, f"DCo{x0:.1f}", x0, x1, DECK, HEAD + .3, s * (HZI - .08), s * (HZ + .1), "panel_dk", bev=.03)
            box(a, "DCoT", d0 - .3, d1 + .3, HEAD - .06, HEAD + .3, s * (HZI - .08), s * (HZ + .1), "panel_dk", bev=.03)
            box(a, "Thresh", d0, d1, DECK - .3, DECK + .05, s * (HZI - .05), s * (HZ + .15), "steel", bev=.03)
            box(a, "ThreshSolid", d0, d1, DECK - .6, DECK - .02, s * HZI, s * HZ, WHITE, bev=0, keep=True)
            box(a, "Track", d0 - 5.9, d1 + .3, HEAD + .32, HEAD + .55, s * (HZ - .05), s * (HZ + .32), "steel", bev=.04)
        # raked wing at the aft end, down to the deck
        W = [(-5.0, 9.9), (-7.9, 9.9), (-7.7, 10.6), (-7.0, 12.4), (-6.3, 14.8), (-5.9, 17.0), (-5.8, 19.0), (-5.0, 19.0)]
        side(a, "Wing", W, s * 10.72, s * 11.28, WHITE, keep=True, bev=.08)


house_side("YachtHousePort", -1, [("1", -2.7, 13.2, False), ("2", 16.8, 28.2, False), ("3", 43.5, 48.25, True)], door=(36.0, 41.7))
house_side("YachtHouseStarboard", 1, [("1", -2.7, 13.2, False), ("2", 16.8, 28.2, False), ("3", 32.25, 48.25, True)])

# ---- raked faceted front
CZ, CX = 4.9, 1.5       # half width and forward reach of the centre facet


def front_facets(y, z_edge=HZ):
    """Outer corners of the front at height y, port to starboard."""
    x = front_x(y)
    return [(x, -z_edge), (x + CX, -CZ), (x + CX, CZ), (x, z_edge)]


with piece("YachtHouseFront", "Wheelhouse front: three flat windscreen panes, raked, with wipers") as a:
    th = .55

    def cell(role, f, u0, u1, y0, y1, sw, d0=0.0, d1=th, keep=True, bev=0.0):
        """Slab piece on facet f between fractions u0..u1 and heights y0..y1; d0/d1 = depth inward."""
        V = []
        for d in (d0, d1):
            for u, y in ((u0, y0), (u1, y0), (u1, y1), (u0, y1)):
                P = front_facets(y)
                p, q = Vector(P[f]), Vector(P[f + 1])
                n = Vector(((q - p).y, -(q - p).x)).normalized()
                if n.x < 0:
                    n = -n
                r = p.lerp(q, u) - n * d
                V.append((r.x, y, r.y))
        mesh(a, role, V, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], sw, keep)

    def fpt(f, u, y, d):
        P = front_facets(y)
        p, q = Vector(P[f]), Vector(P[f + 1])
        n = Vector(((q - p).y, -(q - p).x)).normalized()
        if n.x < 0:
            n = -n
        r = p.lerp(q, u) - n * d
        return (r.x, y, r.y)
    s0, s1 = 14.0, 18.0
    for f in range(3):
        L = (Vector(front_facets(DECK)[f + 1]) - Vector(front_facets(DECK)[f])).length
        for part, d0, d1, sw in (("O", 0, th / 2, WHITE), ("I", th / 2, th, LINER)):
            cell(f"{part}Low{f}", f, 0, 1, DECK - .6, 13.6, sw, d0, d1)
            cell(f"{part}Sill{f}", f, 0, 1, 13.6, s0, sw, d0, d1)
            cell(f"{part}Head{f}", f, 0, 1, s1, HTOP, sw, d0, d1)
            m0, m1 = (.95 / L, .4 / L) if f == 0 else (.4 / L, .95 / L) if f == 2 else (.4 / L, .4 / L)
            cell(f"{part}PierA{f}", f, 0, m0 + .02, s0, s1, sw, d0, d1)
            cell(f"{part}PierB{f}", f, 1 - m1 - .02, 1, s0, s1, sw, d0, d1)
        m0, m1 = m0 + .02, m1 + .02
        P = rpoly([(m0 * L, s0), (L - m1 * L, s0), (L - m1 * L, s1), (m0 * L, s1)], .45, 5)
        g = lambda d: (lambda p: fpt(f, p[0] / L, p[1], d))
        ring(a, f"FrOut{f}", inset(P, -.28), inset(P, .14), g(.1), g(-.09), "panel_dk")
        ring(a, f"Rev{f}", inset(P, -.02), inset(P, .1), g(th - .02), g(.08), "panel_dk")
        ring(a, f"FrIn{f}", inset(P, -.2), inset(P, .12), g(th + .08), g(th - .05), WOOD_DK)
        prism(a, f"CleanGlass{f}", inset(P, .06), g(.32), g(.2), "yacht_pane", keep=True)
        # wiper
        w0, w1 = fpt(f, .5, s0 - .12, -.16), fpt(f, .5 + .9 / L, s0 + 2.6, -.2)
        a.lathe(f"WPivot{f}", [(0, 0), (.16, 0), (.13, .22), (0, .24)], "black", seg=12, loc=bl(fpt(f, .5, s0 - .12, 0)), rot=(0, R(70), 0))
        pipe(a, f"WArm{f}", [w0, w1], .05, "black", seg=6)
        b0, b1 = fpt(f, .5 + .75 / L, s0 + .55, -.12), fpt(f, .5 + 1.0 / L, s0 + 3.3, -.12)
        pipe(a, f"WBlade{f}", [b0, b1], .07, "rubber", seg=6)
    # corner posts hide the facet joints, black through the glass zone
    for i in range(4):
        for y0, y1, sw, rr in ((DECK - .3, 13.62, WHITE, .16), (13.58, HTOP, "panel_dk" , .15)):
            q0, q1 = front_facets(y0)[i], front_facets(y1)[i]
            sh = .1
            nx = -sh
            nz = 0 if abs(q0[1]) < 6 else -math.copysign(sh, q0[1])
            pipe(a, f"Corner{i}{sw}", [(q0[0] + nx, y0, q0[1] + nz), (q1[0] + nx, y1, q1[1] + nz)], rr, sw, seg=12)
    # navy accent, dash shelf inside
    for f in range(3):
        cell(f"Accent{f}", f, -.01, 1.01, 11.35, 11.6, NAVY, -.05, .1, keep=False)
        cell(f"Base{f}", f, 0, 1, DECK, DECK + .3, WHITE, -.1, .1, keep=False)
    # dado
    for f in range(3):
        cell(f"Skirt{f}", f, 0, 1, DECK, DECK + .42, WOOD_DK, th - .02, th + .13, keep=False)
        cell(f"Dado{f}", f, 0, 1, DECK, DECK + 3.2, WOOD, th - .02, th + .07, keep=False)
        cell(f"DCap{f}", f, 0, 1, DECK + 3.18, DECK + 3.36, WOOD_DK, th - .02, th + .16, keep=False)

# ---- aft bulkhead and doors
with piece("YachtHouseAft", "Salon aft bulkhead with the sliding door opening") as a:
    for part, c, sw in (("O", -4.75, WHITE), ("I", -4.25, LINER)):
        wall(a, part, "z", c, -10.72, 10.72, DECK - .6, HTOP, gaps=[(-3.3, 3.3, 18.0)], th=.5, sw=sw, casing="panel_dk")
    for z0, z1 in ((-10.3, -3.62), (3.62, 10.3)):
        t = f"{z0:.0f}"
        box(a, "Dado" + t, -4.02, -3.93, DECK, DECK + 3.2, z0, z1, WOOD, bev=.01)
        box(a, "Cap" + t, -4.02, -3.84, DECK + 3.18, DECK + 3.36, z0, z1, WOOD_DK, bev=.03)
        box(a, "Sk" + t, -4.02, -3.87, DECK, DECK + .42, z0, z1, WOOD_DK, bev=.03)
    box(a, "Track", -4.02, -3.6, 18.05, 18.35, -6.9, 6.9, "steel", bev=.04)
    box(a, "Thresh", -5.05, -3.95, DECK - .3, DECK + .05, -3.3, 3.3, "steel", bev=.03)
    box(a, "ThreshSolid", -5.0, -4.0, DECK - .6, DECK - .02, -3.3, 3.3, WHITE, bev=0, keep=True)
    for z in (-7.2, 7.2):     # cockpit courtesy lights
        box(a, f"LampB{z}", -5.2, -4.95, 16.6, 17.3, z - .25, z + .25, "chrome", bev=.05)
        box(a, f"Lamp{z}", -5.26, -5.1, 16.7, 17.2, z - .17, z + .17, "bulb", bev=.03)

with piece("YachtBulkheadGalley", "Galley / wheelhouse bulkhead with a wide opening") as a:
    wall(a, "A", "z", 30.0, -10.3, 10.3, DECK, 18.6, gaps=[(-3.3, 3.3, 17.9)], faces=("wood", "wood"))


def wh_poly():
    """Main ceiling / roof outline to the inside of the windscreen top."""
    P = front_facets(18.4)
    return [(30.5, -10.75)] + [(p[0] - .3, math.copysign(min(abs(p[1]), 10.75), p[1])) for p in P] + [(30.5, 10.75)]


ceiling("YachtCeilingSalon", [(-4.0, 15.0, -10.75, 10.75), (15.0, 29.5, -10.75, 10.75)], 18.5,
        [(7.0, 0), (0.5, -5), (0.5, 5), (13, -5), (13, 5), (22, -5), (22, 5)], rng=22, bright=.32, th=.5)
ceiling("YachtCeilingWheelhouse", [(30.5, 45.0, -10.3, 10.3)], 18.5, [(37.5, 0), (34, -6), (42, -6), (42, 6)], rng=18, th=.5, poly=wh_poly())


# ---- door leaves (own pieces, reused)
def leaf(name, w, h, note, build):
    with lib.asset(name, CAT, collision="Hull", notes=note) as a:
        build(a, w, h)


def cabin_door(a, w, h):
    """Modelled along X, hinge at -X, front (-Z in boat space = Blender +Y) both sides alike."""
    box(a, "Leaf", -w / 2, w / 2, 0.08, h, -.12, .12, "oak", bev=.03, keep=True)
    for s in (-1, 1):
        for y0, y1 in ((.7, 3.2), (3.7, h - .6)):
            P = rpoly([(-w / 2 + .7, y0), (w / 2 - .7, y0), (w / 2 - .7, y1), (-w / 2 + .7, y1)], .25, 4)
            ring(a, f"Mould{s}{y0}", inset(P, -.1), inset(P, .06), lambda p: (p[0], p[1], s * .1), lambda p: (p[0], p[1], s * .19), WOOD_DK)
        box(a, f"Plate{s}", w / 2 - .5, w / 2 - .22, 3.25, 4.1, s * .1, s * .16, "brass", bev=.02)
        pipe(a, f"Lever{s}", [(w / 2 - .36, 3.8, s * .12), (w / 2 - .36, 3.8, s * .36), (w / 2 - 1.05, 3.8, s * .38)], .055, "brass")
    for y in (1.0, h - 1.2):
        a.tube(f"Hinge{y}", bl((-w / 2, y, 0)), bl((-w / 2, y + .5, 0)), .15, .15, "brass", seg=10)


def pocket_door(a, w, h):
    box(a, "Leaf", -w / 2, w / 2, .06, h, -.1, .1, "oak", bev=.03, keep=True)
    for s in (-1, 1):
        for x0, x1 in ((-w / 2 + .5, -.2), (.2, w / 2 - .5)):
            box(a, f"Field{s}{x0:.1f}", x0, x1, .7, h - .6, s * .08, s * .115, WOOD_DK, bev=.01)
            n = 14
            for i in range(n):   # louvres
                y = lerp(.9, h - .85, i / (n - 1))
                box(a, f"Lv{s}{x0:.1f}{i}", x0 + .06, x1 - .06, y - .17, y + .17, s * .09, s * .16, "oak", bev=.03)
        box(a, f"Pull{s}", w / 2 - .4, w / 2 - .12, 3.4, 4.5, s * .08, s * .13, "brass", bev=.03)
        box(a, f"PullIn{s}", w / 2 - .33, w / 2 - .19, 3.55, 4.35, s * .1, s * .14, "blk_metal", bev=.02)
    box(a, "TopRail", -w / 2 - .05, w / 2 + .05, h - .04, h + .22, -.16, .16, "steel", bev=.03)


def glass_door(a, w, h, fr="steel", stile=.3):
    P = [(-w / 2, .1), (w / 2, .1), (w / 2, h), (-w / 2, h)]
    Q = [(-w / 2 + stile, .75), (w / 2 - stile, .75), (w / 2 - stile, h - stile), (-w / 2 + stile, h - stile)]
    ring(a, "Frame", P, Q, lambda p: (p[0], p[1], -.1), lambda p: (p[0], p[1], .1), fr)
    side(a, "CleanGlass", inset(Q, -.08), -.045, .045, "yacht_pane", keep=True)
    for s in (-1, 1):
        x = w / 2 - stile / 2
        pipe(a, f"Pull{s}", [(x, 3.0, s * .08), (x, 3.0, s * .24), (x, 5.2, s * .24), (x, 5.2, s * .08)], .06, "chrome")
    for x in (-w / 2 + .5, w / 2 - .5):
        box(a, f"Hanger{x:.1f}", x - .18, x + .18, h - .02, h + .3, -.07, .07, "steel_dk", bev=.03)


leaf("YachtDoorCabin", 5.6, 8.0, "Hinged cabin door, hinge at one end; place it in its swing position", cabin_door)
leaf("YachtDoorSlide", 5.7, 8.0, "Louvred sliding door for the ensuite and day head", pocket_door)
leaf("YachtDoorSalon", 3.45, 7.9, "Glass sliding leaf, two per salon door", glass_door)
leaf("YachtDoorHelm", 5.9, 7.7, "Dark framed glass sliding door for the wheelhouse side", lambda a, w, h: glass_door(a, w, h, "panel_dk", .35))
PLACES += [
    ("YachtDoorCabin", (13.65, 0, -3.42), 0),       # master, open into the cabin
    ("YachtDoorCabin", (50.85, 0, -3.42), 180),     # bow cabin
    ("YachtDoorCabin", (39.62, 0, -7.85), 90),      # twin cabin
    ("YachtDoorSlide", (7.35, 0, 4.56), 0),         # ensuite, slid open along the cabin side
    ("YachtDoorSlide", (27.2, 0, -4.24), 0),        # day head, slid open along the passage
    ("YachtDoorSalon", (-3.76, DECK, -5.1), 90),
    ("YachtDoorSalon", (-3.76, DECK, 5.1), -90),
    ("YachtDoorHelm", (33.0, DECK, -11.5), 0),
]


# =============================================================== flybridge
def fly_curve(n=18):
    """Front half outline of the flybridge (starboard), from (37.5, 13.5) to (49.5, 0)."""
    out = []
    for i in range(n + 1):
        t = i / n
        P0, P1, P2 = Vector((37.5, 13.5)), Vector((49.0, 12.6)), Vector((49.5, 0.0))
        p = P0 * (1 - t) ** 2 + P1 * 2 * t * (1 - t) + P2 * t * t
        d = (P1 - P0) * 2 * (1 - t) + (P2 - P1) * 2 * t
        nn = Vector((-d.y, d.x)).normalized()
        nn = nn if nn.x + nn.y > 0 else -nn
        if t == 0:
            nn = Vector((0, 1))
        if t == 1:
            nn = Vector((1, 0))
        out.append((p, nn))
    return out


FC = fly_curve()
FLYSEC = [(-1.0, 19.0), (-.25, 19.0), (.25, 19.35), (.3, 19.7), (.05, 20.6), (-.12, 21.6), (-.3, 22.2), (-.45, 22.36),
          (-.85, 22.36), (-1.0, 22.2)]


def fly_poly(off, x0=-5.0):
    half = [(x0, 13.5 - off)] + [tuple(p - n * off) for p, n in FC]
    return half + [(x, -z) for x, z in reversed(half[:-1])]


with piece("YachtFlyDeck", "Flybridge deck: teak, white soffit under the overhang") as a:
    slab(a, "Under", fly_poly(.9), 19.0, 19.965, CAULK, keep=True)
    slab(a, "Soffit", fly_poly(.95, -5.06), 18.93, 19.02, WHITE)
    box(a, "AftFace", -5.14, -4.95, 18.93, 20.03, -12.6, 12.6, WHITE, bev=.04)
    lim = 12.45

    def fend(z0, z1):
        P = [tuple(p - n * 1.05) for p, n in FC]

        def xe(z):
            z = abs(z)
            for (xa, za), (xb, zb) in zip(P, P[1:]):
                if zb <= z <= za:
                    return lerp(xa, xb, (za - z) / max(1e-6, za - zb))
            return P[0][0]
        return [(-4.95, -4.95, xe(z0), xe(z1))]
    planks(a, "CleanDeck", (-lim, lim, fend), y=FLY)
    # soffit lights over the side decks
    for x in (4, 18, 32):
        for s in (-1, 1):
            a.lathe(f"SL{x}{s}", [(0, 0), (.3, 0), (.34, .05), (.3, .1), (0, .1)], "chrome", seg=16, loc=bl((x, 18.86, s * 12.1)))

with piece("YachtRoofBrow", "Roof brow over the windscreen and wheelhouse corners") as a:
    P = front_facets(19.0)
    out = [(34.0, -11.55), (P[0][0] + 1.5, -11.75), (P[1][0] + 2.4, -CZ - .3), (P[1][0] + 2.4, CZ + .3), (P[0][0] + 1.5, 11.75), (34.0, 11.55)]
    out = rpoly(out, [.05, .9, 1.0, 1.0, .9, .05], 4)
    n = len(out)
    lv = [(18.62, .35), (18.8, 0), (19.15, .02), (19.42, .5)]
    V = []
    for y, d in lv:
        V += [(p[0], y, p[1]) for p in inset(out, d)]
    F = [tuple(range(n)), tuple(range((len(lv) - 1) * n, len(lv) * n))]
    for k in range(len(lv) - 1):
        F += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    mesh(a, "Brow", V, F, WHITE, keep=True)

with piece("YachtFlyCoaming", "Flybridge coaming, stainless side rails, six tinted windscreen panes") as a:
    for s, S in ((-1, "P"), (1, "S")):
        fr = [((x, 0, s * 13.5), (0, 0, s)) for x in (-5.0, 16.0, 37.5)] + [((p.x, 0, s * p.y), (n.x, 0, s * n.y)) for p, n in FC[1:]]
        ob = sweep(a, "Coam" + S, fr, FLYSEC, WHITE)

        def key(c, S=S):
            if c.x < 37.5:
                return f"Side{S}"
            z = abs(c.z)
            # three chunks per side, cut at the same curve points as the glass
            for i, k in enumerate((8, 12, 18)):
                p, n = FC[k]
                q, m = FC[(0, 8, 12)[i]]
                d = Vector((n.y, -n.x))
                if (Vector((c.x, z)) - p).dot(d) < 0:
                    return f"Front{S}{i}"
            return f"Front{S}2"
        chunk(a, ob, key)
        # navy sweep line
        fr2 = [((x, 0, s * 13.5), (0, 0, s)) for x in (-4.9, 16.0, 37.5)] + [((p.x, 0, s * p.y), (n.x, 0, s * n.y)) for p, n in FC[1:]]
        sweep(a, "Line" + S, fr2, [(-.1, 20.7), (.07, 20.7), (.02, 20.98), (-.1, 20.98)], NAVY)
        # side rail
        z = s * 12.85
        for h, r in ((24.3, .1), (23.35, .06)):
            pipe(a, f"Rail{S}{h}", [(-4.6, h, z), (35.2, h, z)], r, "chrome", keep=True)
        for i in range(9):
            x = lerp(-4.6, 35.2, i / 8)
            pipe(a, f"Post{S}{i}", [(x, 22.3, z), (x, 24.3, z)], .08, "chrome")
            a.lathe(f"PB{S}{i}", [(0, 0), (.18, 0), (.18, .06), (.09, .12), (0, .12)], "chrome", seg=10, loc=bl((x, 22.35, z)))
        # windscreen panes: flat, raked aft
        cuts = [0, 8, 12, 18]
        for i in range(3):
            (p, n), (q, m) = FC[cuts[i]], FC[cuts[i + 1]]
            if i == 0:
                p = Vector((36.2, 13.5))
                n = Vector((0, 1))

            def gp(u, y, d, p=p, q=q, n=n, m=m, s=s):
                rk = .62 + (y - 22.3) * .42 + d
                r = (p - n * rk).lerp(q - m * rk, u)
                return (r.x, y, s * r.y)
            L = (q - p).length
            y0, y1 = 22.25, 24.5
            u0, u1 = .1 / L, 1 - (.1 / L if i < 2 else .06 / L)
            if i == 0:
                P = rpoly([(u0 * L, y0), (u1 * L, y0), (u1 * L, y1), (u0 * L + 1.4, y1)], [.05, .05, .15, .6], 5)
            else:
                P = rpoly([(u0 * L, y0), (u1 * L, y0), (u1 * L, y1), (u0 * L, y1)], .12, 5)
            prism(a, f"CleanGlass{S}{i}", P, lambda p: gp(p[0] / L, p[1], 0), lambda p: gp(p[0] / L, p[1], .12), "yacht_pane", keep=True)
            ring(a, f"WFr{S}{i}", inset(P, -.07), inset(P, .07), lambda p: gp(p[0] / L, p[1], -.05), lambda p: gp(p[0] / L, p[1], .17), "steel")

with piece("YachtFlyRailAft", "Aft flybridge rail with the gap at the stairs") as a:
    x = -4.55
    for tag, z0, z1 in (("A", -12.75, 4.0), ("B", 9.5, 12.75)):
        for h, r in ((3.9, .1), (2.7, .06), (1.5, .06)):
            pipe(a, f"Rail{tag}{h}", [(x, FLY + h, z0), (x, FLY + h, z1)], r, "chrome", keep=True)
        n = max(1, round((z1 - z0) / 3.4))
        for i in range(n + 1):
            z = lerp(z0, z1, i / n)
            pipe(a, f"Post{tag}{i}", [(x, FLY - .05, z), (x, FLY + 3.9, z)], .085, "chrome")
            a.lathe(f"PB{tag}{i}", [(0, 0), (.2, 0), (.2, .06), (.1, .13), (0, .13)], "chrome", seg=12, loc=bl((x, FLY - .01, z)))


# =============================================================== main deck rails
def rail_run(a, tag, pts, y_base, y_top, posts, keep=True, mid=True):
    """pts: [(x, z)], y_base/y_top functions of x."""
    pipe(a, "Top" + tag, [(x, y_top(x), z) for x, z in pts], .1, "chrome", keep=keep)
    if mid:
        pipe(a, "Mid" + tag, [(x, (y_top(x) + y_base(x)) / 2, z) for x, z in pts], .06, "chrome", keep=keep)
    for i, (x, z) in enumerate(posts):
        pipe(a, f"Post{tag}{i}", [(x, y_base(x), z), (x, y_top(x), z)], .08, "chrome")
        a.lathe(f"PB{tag}{i}", [(0, 0), (.18, 0), (.18, .05), (.09, .11), (0, .11)], "chrome", seg=10, loc=bl((x, y_base(x) - .01, z)))


with piece("YachtRailBow", "Stainless pulpit rail round the bow and along both side decks") as a:
    base = lambda x: sheer(x) + .15
    top = lambda x: 14.5 + 1.6 * smooth((x - 34) / 40)
    for s, S in ((-1, "P"), (1, "S")):
        zz = lambda x: s * (z_at(x, sheer(x)) - .25)
        xs = [-23.4, 10, 30, 36, 42, 48]
        # the after end turns down onto the bulwark
        pipe(a, "End" + S, [(-23.4, 14.5, zz(-20)), (-24.0, 14.3, zz(-20)), (-24.3, 13.7, zz(-20)), (-24.35, base(-24.35) - .1, zz(-20))], .1, "chrome")
        rail_run(a, "Side" + S, [(x, zz(x)) for x in xs], base, top, [(x, zz(x)) for x in [-20 + 5.6 * i for i in range(13)]])
        tt = [0, .1, .2, .3, .4, .5, .6, .7, .8, .88, .95]
        P = []
        for t in tt:
            x0 = outline(t, DECK, None)[0]
            x, z = outline(t, sheer(x0), .25)[:2]
            P.append((x, s * z))
        for i, (j, k) in enumerate(((0, 3), (3, 5), (5, 7), (7, 10))):
            rail_run(a, f"Bow{S}{i}", P[j:k + 1], base, top, [P[m] for m in range(j + 1, k + 1) if m % 2 == 0 or m == 10])
    # the two sides join ahead of the stem
    x, z = P[-1]
    pipe(a, "Nose", [(x, top(x), -z), (x + .9, top(x) + .04, -z * .55), (x + 1.15, top(x) + .05, 0), (x + .9, top(x) + .04, z * .55), (x, top(x), z)], .1, "chrome", keep=True)

with piece("YachtRailStairwell", "Balustrade round the cabin stairs in the wheelhouse") as a:
    y0, y1 = DECK, DECK + 3.5
    for tag, p, q in (("A", (31.5, 4.0), (45.2, 4.0)), ("B", (31.5, 4.0), (31.5, 10.25))):
        L = (Vector(q) - Vector(p)).length
        n = round(L / 2.3)
        for h, r, sw in ((y1 - 1.1, .05, "chrome"), (y1 - 2.2, .05, "chrome")):
            pipe(a, f"Bar{tag}{h}", [(p[0], h, p[1]), (q[0], h, q[1])], r, sw, seg=6)
        if tag == "A":
            box(a, "HandA", p[0] - .15, q[0] + .1, y1 - .1, y1 + .12, p[1] - .16, p[1] + .16, "teak", bev=.07, seg=2, keep=True)
            box(a, "ToeA", p[0], q[0], y0, y0 + .3, p[1] - .08, p[1] + .08, WOOD_DK, bev=.03, keep=True)
        else:
            box(a, "HandB", p[0] - .16, p[0] + .16, y1 - .1, y1 + .12, p[1] - .15, q[1], "teak", bev=.07, seg=2, keep=True)
            box(a, "ToeB", p[0] - .08, p[0] + .08, y0, y0 + .3, p[1], q[1], WOOD_DK, bev=.03, keep=True)
        for i in range(n + 1):
            x, z = lerp(p[0], q[0], i / n), lerp(p[1], q[1], i / n)
            if tag == "B" and i == 0:
                continue
            pipe(a, f"Post{tag}{i}", [(x, y0, z), (x, y1 - .05, z)], .08, "chrome")


# =============================================================== stairs
def flight(a, x0, run, y0, rise, n, z0, z1, body, pad, line, nose, top_bare=False):
    """Closed-riser flight climbing +X; one convex part per step."""
    for i in range(n):
        y = y0 + rise * (i + 1)
        xa = x0 + run * i
        box(a, f"Step{i + 1}", xa, xa + run + (.12 if i < n - 1 else 0), y - rise - .12, y - .05, z0, z1, body, bev=.03, keep=True)
        tread_pad(a, f"T{i}", xa + .02, xa + run, y, z0, z1, pad, line)
        box(a, f"Nose{i}", xa - .04, xa + .12, y - .16, y, z0 + .08, z1 - .08, nose, bev=.03)


def stringers(a, x0, x1, y0, y1, z0, z1, sw, d=.95, t=.16, up=.35):
    for i, z in enumerate((z0 - t, z1)):
        k = (y1 - y0) / (x1 - x0)
        P = [(x0, y0), (x0, y0 + 1.0 + up), (x1, y1 + up), (x1, y1 - d), (x0 + (d) / k, y0)]
        side(a, f"Stringer{i}", P, z, z + t, sw, bev=.03)


with piece("YachtStairsEngine", "Engine room steps: steel treads, handrails") as a:
    flight(a, -21.75, 1.2, 0, 1.0, 10, -10.3, -4.7, "sea_iron", "steel_dk", "sea_iron", "line_y")
    stringers(a, -21.75, -9.8, 0, 10, -10.3, -4.7, "sea_iron", up=-.12)
    for z in (-10.2, -4.8):
        pipe(a, f"Hand{z}", [(-21.3, 1.2, z), (-21.3, 3.9, z), (-20.9, 4.4, z), (-17.0, 7.6, z)], .08, "chrome")
        pipe(a, f"HP{z}", [(-17.0, 4.8, z), (-17.0, 7.65, z)], .08, "chrome")
with piece("YachtStairsCabin", "Cabin stairs: oak treads, white risers, wall rail") as a:
    flight(a, 31.8, 1.32, 0, 1.0, 10, 4.22, 10.25, LINER, "oak", WOOD_DK, "brass")
    k = 1 / 1.32
    pts = [(32.2, 3.6, 10.0), (33.0, 4.15, 10.0), (44.2, 4.15 + 11.2 * k, 10.0), (44.9, 13.0, 10.0)]
    pipe(a, "Hand", pts, .1, "teak", seg=10)
    for x in (33.4, 37.2, 41.0):
        y = 4.15 + (x - 33.0) * k
        pipe(a, f"Br{x}", [(x, y - .05, 10.0), (x, y - .3, 10.05), (x, y - .3, 10.33)], .05, "brass", seg=6)
with piece("YachtStairsFly", "Flybridge stairs: teak treads between white stringers, stainless rails") as a:
    flight(a, -20.25, 1.52, DECK, 1.0, 10, 3.95, 9.55, WHITE, TEAK, CAULK, "steel")
    stringers(a, -20.25, -5.1, DECK, FLY, 3.95, 9.55, WHITE, d=1.3, t=.2, up=-.1)
    k = 10 / 15.25
    for z in (3.85, 9.65):
        f = lambda x: 11.0 + (x + 20.25) * k + 3.0
        pipe(a, f"Hand{z}", [(-20.05, 11.0, z), (-20.05, f(-20.05) - .25, z), (-19.7, f(-19.7), z), (-5.6, f(-5.6) - .1, z), (-4.7, FLY + 3.9, z)], .1, "chrome", keep=False)
        pipe(a, f"Mid{z}", [(-20.05, f(-20.05) - 1.6, z), (-5.2, f(-5.2) - 1.6, z)], .06, "chrome")
        for x in (-16.4, -12.6, -8.8):
            pipe(a, f"HP{z}{x}", [(x, f(x) - 3.4, z), (x, f(x), z)], .08, "chrome")


# =============================================================== floaty
RX0, RX1, RZ = -74.95, -42.3, 7.45


def raft_path(ins, r, y, n=6):
    P = rpoly([(RX0 + ins, -RZ + ins), (RX1 - ins, -RZ + ins), (RX1 - ins, RZ - ins), (RX0 + ins, RZ - ins)], r, n)
    return [(p[0], y, p[1]) for p in P]


with piece("YachtVanFloaty", "Inflatable raft that just fits the work van (30 x 12): deck pad top at 3.5") as a:
    # the big buoyancy tube, a slimmer one on top, a slatted air deck
    lowp = raft_path(1.75, 1.6, .75)
    pipe(a, "LowTube", lowp, 1.75, "sea_float", seg=16, closed=True)
    upr = raft_path(.78, 2.2, 3.35, n=8)
    ob = pipe(a, "UpTube", upr, .78, "orange", seg=14, closed=True)

    def key(c):
        ex, ez = min(c.x - RX0, RX1 - c.x) < 2.2, RZ - abs(c.z) < 2.2
        q = ("A" if c.x < -58 else "F") + ("P" if c.z < 0 else "S")
        if ex and ez:
            return "TubeC" + q
        return "TubeEnd" + q[0] if ex else "TubeSide" + q[1]
    chunk(a, ob, key)
    # welded seam tape between the two tubes and wear strip outboard
    pipe(a, "Seam", raft_path(.62, 2.0, 2.45, n=8), .24, NAVY, seg=8, closed=True)
    pipe(a, "Wear", [(p[0], .75, p[1]) for p in inset([(q[0], q[2]) for q in lowp], -1.72)], .14, NAVY, seg=6, closed=True)
    dk = rpoly([(RX0 + 1.2, -6.2), (RX1 - 1.2, -6.2), (RX1 - 1.2, 6.2), (RX0 + 1.2, 6.2)], 1.0, 4)
    slab(a, "CleanDeck", dk, .4, 3.4, "sea_float", keep=True)
    n = 8
    for i in range(n):    # EVA foam pads: top at 3.5
        z0 = -5.85 + i * 11.7 / n
        box(a, f"Pad{i}", RX0 + 1.75, RX1 - 1.75, 3.3, 3.5, z0 + .05, z0 + 11.7 / n - .05, "plastic_g", bev=.05)
    for z in (-3.9, 3.9):   # painted wheel tracks
        box(a, f"Track{z}", RX0 + 2.2, RX1 - 2.2, 3.46, 3.515, z - .12, z + .12, "line_y", bev=0)
    # bands round the top tube with D-rings, grab line looped between them
    for s in (-1, 1):
        zt = s * (RZ - .78)
        xs = [-71.5 + 5.2 * i for i in range(6)]
        for x in xs:
            arc = [(x, 3.35 + .82 * math.sin(t), zt + s * .82 * math.cos(t)) for t in [R(d) for d in range(-50, 171, 20)]]
            V, F = [], []
            for (px, py, pz) in arc:
                ny, nz = (py - 3.35) / .82, (pz - zt) / .82
                V += [(x - .3, py, pz), (x + .3, py, pz), (x - .3, py - ny * .1, pz - nz * .1), (x + .3, py - ny * .1, pz - nz * .1)]
            for i in range(len(arc) - 1):
                b, c = i * 4, i * 4 + 4
                F += [(b, b + 1, c + 1, c), (b, c, c + 2, b + 2), (b + 1, b + 3, c + 3, c + 1), (b + 2, c + 2, c + 3, b + 3)]
            F += [(0, 2, 3, 1), (len(V) - 4, len(V) - 3, len(V) - 1, len(V) - 2)]
            mesh(a, f"Band{s}{x:.0f}", V, F, NAVY)
        for x0, x1 in zip(xs, xs[1:]):
            zz = zt + s * .84
            pipe(a, f"Rope{s}{x0:.0f}", [(lerp(x0, x1, k / 10), 3.25 - .55 * (1 - (k / 5 - 1) ** 2), zz) for k in range(11)], .07, "line_w", seg=6)
        # inflation valve
        a.lathe(f"Valve{s}", [(0, 0), (.3, 0), (.3, .08), (.2, .14), (.2, .22), (0, .22)], "black", seg=14,
                loc=bl((RX0 + .78, 4.08, s * 4.0)))
        # tow eyes at the boat end
        z = s * 6.0
        box(a, f"TowPatch{s}", -44.4, -43.2, 4.06, 4.2, z - .55, z + .55, NAVY, bev=.05)
        pts = [(-43.75, 4.32 + .28 * math.sin(math.tau * k / 14), z + .3 * math.cos(math.tau * k / 14)) for k in range(14)]
        pipe(a, f"TowEye{s}", pts, .07, "chrome", seg=6, closed=True)

with piece("YachtTowStrap", "Webbing tow strap with a ratchet: swim platform cleat to the raft's tow eye") as a:
    z0 = 6.35
    P = [(-43.75, 4.55), (-43.2, 4.64), (-42.5, 4.7), (-41.9, 4.72), (-41.3, 4.72), (-40.6, 4.72)]
    n = len(P)
    V = [(x, y + .035, z0 - .22) for x, y in P] + [(x, y + .035, z0 + .22) for x, y in P] + [(x, y - .035, z0 - .22) for x, y in P] + [(x, y - .035, z0 + .22) for x, y in P]
    F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [(2 * n + i, 3 * n + i, 3 * n + i + 1, 2 * n + i + 1) for i in range(n - 1)]
    F += [(i, 2 * n + i, 2 * n + i + 1, i + 1) for i in range(n - 1)] + [(n + i, n + i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)]
    F += [(0, n, 3 * n, 2 * n), (n - 1, 3 * n - 1, 4 * n - 1, 2 * n - 1)]
    mesh(a, "Web", V, F, "orange")
    box(a, "Buckle", -42.45, -41.55, 4.66, 4.86, z0 - .32, z0 + .32, "steel", bev=.05)
    box(a, "Handle", -42.3, -41.6, 4.84, 4.98, z0 - .22, z0 + .22, "black", bev=.05)
    a.tube("Spool", bl((-42.0, 4.8, z0 - .4)), bl((-42.0, 4.8, z0 + .4)), .12, .12, "steel_dk", seg=12)
    pts = [(-43.72 + .2 * math.sin(math.tau * k / 12), 4.5 + .2 * math.cos(math.tau * k / 12), z0) for k in range(12)]
    pipe(a, "Hook", pts, .06, "chrome", seg=6, closed=True)
# second strap on the port side, same asset
p0 = ORIGIN["YachtTowStrap"]
PLACES.append(("YachtTowStrap", (p0[0], p0[1], -p0[2]), 180))


# =============================================================== output
def assembled():
    """Put every piece at its place on the boat (Blender coordinates)."""
    recs = {a["name"]: a for a in lib.assets}
    seen = set()
    extra = []
    for name, pos, yaw in PLACES:
        objs = recs[name]["objects"]
        lo, hi = bbox([o for o in objs])
        c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
        m = Matrix.Translation(bl(pos)) @ Matrix.Rotation(R(yaw - 180), 4, "Z") @ Matrix.Translation(-c)
        if name in seen:
            for o in objs:
                d = o.copy()
                lib.scene.collection.objects.link(d)
                extra.append((d, m, o))
        else:
            extra += [(o, m, None) for o in objs]
            seen.add(name)
    mats = [(o, m @ (src or o).matrix_world.copy()) for o, m, src in extra]
    for o, m in mats:
        o.matrix_world = m
    bpy.context.view_layer.update()
    return [o for o, _ in mats]


def render_assembled():
    objs = assembled()
    out = os.path.join(lib.review, "assembled")
    os.makedirs(out, exist_ok=True)
    fl = bpy.data.objects.get("ReviewFloor")
    if fl:
        fl.location = (0, 0, WATER)
        m = fl.data.materials[0].node_tree.nodes.get("Principled BSDF")
        m.inputs["Base Color"].default_value = (.03, .12, .17, 1)
        m.inputs["Roughness"].default_value = .25
        fl.scale = (3, 3, 1)
    cam = lib.scene.camera
    cam.data.shift_x = cam.data.shift_y = 0
    cam.data.clip_end = 2000
    views = {
        "ext_bow_port": ((125, 26, -75), (15, 7, 0), 35), "ext_stern_stbd": ((-115, 32, 70), (-10, 7, 0), 35),
        "ext_side": ((8, 14, -170), (0, 8, 0), 45), "ext_top": ((0, 190, .1), (0, 0, 0), 45),
        "ext_bowlow": ((112, 4, 30), (50, 8, 0), 35), "aft_deck": ((-34, 20, -13), (-8, 12, 1), 22),
        "side_deck": ((-12, 15.5, -15), (20, 13, -13), 24), "fly": ((-3, 28, -9), (30, 20, 2), 22),
        "foredeck": ((73, 19, 6), (45, 13, 0), 24), "floaty": ((-60, 16, 26), (-56, 2, 0), 28),
        "salon": ((-3, 15.6, 3), (24, 13, -3), 20), "wheelhouse": ((31.5, 15.8, -2), (48, 13.5, 1), 20),
        "engine": ((-6, 6.5, 14), (-24, 3, -8), 18), "master": ((14, 6.5, -5), (-3, 3, -8), 18),
        "lobby": ((18, 6, 4), (40, 3.5, 1), 18), "passage": ((46.5, 6, -1), (18, 4, 0), 20), "bow": ((49.5, 6.5, 6), (64, 4, -5), 18),
        "twin": ((27.5, 6.5, -7), (46, 3, -13), 18), "dayhead": ((17.6, 6.5, -15.5), (25, 3, -6), 18), "bowtop": ((92, 40, -32), (55, 9, 0), 35),
        "ensuite": ((15, 6.5, 16), (6, 3, 7), 18),
    }
    only = os.environ.get("AFB_VIEWS")
    lib.scene.render.resolution_x, lib.scene.render.resolution_y = 1400, 800
    # interior fill
    for i, p in enumerate(((5, 17, 0), (22, 17, 0), (39, 17, 0), (-15, 8, 4), (6, 8, -5), (24, 8, 2), (40, 8, -1), (56, 8, 0), (10.5, 8, 11), (36, 8, -10))):
        L = bpy.data.objects.new(f"fill{i}", bpy.data.lights.new(f"fill{i}", "POINT"))
        L.data.energy, L.data.shadow_soft_size = 700, 1
        L.location = bl(p)
        lib.scene.collection.objects.link(L)
    for nm, (p, t, lens) in views.items():
        if only and nm not in only.split(","):
            continue
        cam.location = bl(p)
        cam.rotation_euler = (bl(t) - bl(p)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        lib.scene.render.filepath = os.path.join(out, nm + ".png")
        bpy.ops.render.render(write_still=True)


lib.finish(render=not os.environ.get("AFB_NORENDER"))
write_atomic(os.path.join(lib.out, "kit_yacht.placement.json"),
             json.dumps([{"asset": n, "pos": [round(v, 4) for v in p], "yaw": y} for n, p, y in PLACES], indent=0))
if os.environ.get("AFB_ASSEMBLED"):
    if not lib.scene.camera:
        lo, hi = bbox([o for a in lib.assets for o in a["objects"]])
        lib._floor_and_light(lo, hi)
        cam = bpy.data.objects.new("ReviewCam", bpy.data.cameras.new("ReviewCam"))
        lib.scene.collection.objects.link(cam)
        lib.scene.camera = cam
        lib.scene.render.engine = "BLENDER_EEVEE"
    render_assembled()
