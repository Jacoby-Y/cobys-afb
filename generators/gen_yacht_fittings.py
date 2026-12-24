"""Mini Yacht fittings: deck gear, outdoor seating, helms, radar arch and engine room machinery.

Brief
- Seen from standing height on deck, up close at the helms and seats; walked past in the engine room.
- Style A (clean realistic), marine: white gelcoat moulded bases, cream canvas cushions with navy piping, laid teak,
  stainless tube. Sizes follow the MiniYacht blockout (1 ft = 1.5 studs).
- Silhouettes: windlass = waisted drum on a round base; anchor = plough hanging off a roller; arch = raked goalpost
  with a dome on top; helm = wedge dash with a wheel; engine = long inline block with a row of rocker covers.
- Joins: cushions sink into their bases, tubes run into flanges, everything else overlaps by 0.02-0.1.
- Budget: upholstery <= 6000, hero machinery <= 4500, furniture <= 2500, small deck gear <= 1500.
- Cushions and hatch glass are Clean meshes. Collision "Default" where a box would block walkable space.
"""
import math
import os
import sys
from contextlib import contextmanager

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
sys.path.insert(0, HERE)
from cafe_geo import origins, text  # noqa: E402
from gen_upholstery import put, soft_box  # noqa: E402
from lib_common import Library, R, smooth_profile  # noqa: E402

CAT = "YachtExterior"
WHITE, NAVY, CANVAS, TEAK = "sea_hull_w", "sea_navy", "sea_canvas", "sea_teak_deck"
LATHE_X, LATHE_Y = (0, R(90), 0), (R(90), 0, 0)   # local +Z -> +X ; local +Z -> -Y


# ------------------------------------------------------------------ helpers
@contextmanager
def xform(a, m):
    """Parts made inside the block are moved by matrix m."""
    n = len(a.parts)
    yield
    for ob in a.parts[n:]:
        ob.matrix_basis = m @ ob.matrix_basis


def at(x=0, y=0, z=0, rz=0, rx=0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(R(rz), 4, "Z") @ Matrix.Rotation(R(rx), 4, "X")


def bevel(bm, off, seg=1, ang=25):
    es = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > R(ang)]
    bmesh.ops.bevel(bm, geom=es, offset=off, offset_type="OFFSET", segments=seg, profile=0.5, affect="EDGES",
                    clamp_overlap=True)


def prof_x(a, role, pts, x0, x1, sw, bev=0.04, seg=2, keep=False):
    """Outline in (y, z) extruded along X, edges bevelled."""
    bm = bmesh.new()
    A, B = ([bm.verts.new((x, y, z)) for y, z in pts] for x in (x0, x1))
    n = len(pts)
    for i in range(n):
        bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bm.faces.new(A)
    bm.faces.new(B[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev:
        bevel(bm, bev, seg)
    return a._finish(role, bm, sw, keep=keep)


def loft(a, role, rings, sw, closed=False, keep=False, sharp=35):
    """Skin through equal-length rings of points; ends capped unless closed (a loop of rings)."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n, m = len(rings[0]), len(rings)
    for i in range(m if closed else m - 1):
        p, q = vs[i], vs[(i + 1) % m]
        for j in range(n):
            bm.faces.new((p[j], p[(j + 1) % n], q[(j + 1) % n], q[j]))
    if not closed:
        bm.faces.new(vs[0])
        bm.faces.new(vs[-1][::-1])
    return a._finish(role, bm, sw, keep=keep, sharp=sharp)


def rrect(hx, hy, r, n=4):
    """Rounded rectangle outline, counter-clockwise."""
    out = []
    for cx, cy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(n + 1):
            t = R(a0 + 90 * k / n)
            out.append((cx * (hx - r) + r * math.cos(t), cy * (hy - r) + r * math.sin(t)))
    return out


def slab(a, role, hx, hy, r, z0, z1, sw, bev=0.04, c=(0, 0), keep=False, n=4):
    """Rounded-corner plate with chamfered top and bottom rims."""
    rings = []
    for z, d in ((z0, bev), (z0 + bev, 0), (z1 - bev, 0), (z1, bev)):
        rings.append([(c[0] + x, c[1] + y, z) for x, y in rrect(hx - d, hy - d, max(r - d, 0.02), n)])
    return loft(a, role, rings, sw, keep=keep)


def frame(a, role, hx, hy, r, w, z0, z1, sw, bev=0.03, c=(0, 0)):
    """Rounded rectangular ring of width w."""
    rings = []
    for d, z in ((0, z0), (0, z1 - bev), (bev, z1), (w - bev, z1), (w, z1 - bev), (w, z0)):
        rings.append([(c[0] + x, c[1] + y, z) for x, y in rrect(hx - d, hy - d, max(r - d, 0.02))])
    return loft(a, role, rings, sw, closed=True)


def cushion(a, role, lo, hi, r=0.16, crown=0.09, rot=(0, 0, 0), n=(3, 3, 1), sw=CANVAS, pipe=NAVY, pr=0.035,
            pivot=None, sag=0.2):
    """Clean cushion plus a contrast welt (separate part, merged with the other navy bits).
    rot turns it about its own centre; local +Z is the show face."""
    lo, hi = Vector(lo), Vector(hi)
    size, c = hi - lo, (lo + hi) / 2
    kw = dict(n=n, crown=crown, sag=sag, bulge=0.02, pipe=pr, pipe_pts=(n[0], n[1]), pipe_sides=5)
    bm, nb = soft_box(size, r, **kw)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=bm.verts[nb:], context="VERTS")
    put(a, "Clean" + role, (bm, nb), sw, c, rot)
    bm, nb = soft_box(size, r, **kw)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=bm.verts[:nb], context="VERTS")
    put(a, role + "Welt", (bm, 0), pipe, c, rot)


def back_cushion(a, role, x0, x1, yfront, z0, h, t=0.6, tilt=10, n=(3, 2, 1), **kw):
    """Upright cushion: show face to -Y, foot of the show face at yfront, leaning back by tilt."""
    c = Vector(((x0 + x1) / 2, yfront + t / 2 + h / 2 * math.sin(R(tilt)), z0 + h / 2 * math.cos(R(tilt))))
    s = Vector(((x1 - x0) / 2, h / 2, t / 2))
    cushion(a, role, c - s, c + s, rot=(R(90 - tilt), 0, 0), n=n, **kw)


def sweep(a, role, pts, r, sw, res=3, sides=None):
    """Round tube along a Catmull-Rom curve; few sides on thin tubes (lib sweep always uses 12+)."""
    sides = sides or (6 if r < 0.07 else 8 if r < 0.15 else 12)
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    c = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1:i + 3]
        for k in range(res):
            t = k / res
            c.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    c.append(P[-2])
    rings, n = [], None
    for i, q in enumerate(c):
        t = (c[min(i + 1, len(c) - 1)] - c[max(i - 1, 0)]).normalized()
        if n is None:
            n = t.orthogonal()
        n = (n - t * n.dot(t)).normalized()
        b = t.cross(n)
        rings.append([tuple(q + (n * math.cos(math.tau * j / sides) + b * math.sin(math.tau * j / sides)) * r) for j in range(sides)])
    return loft(a, role, rings, sw, sharp=65)


def ring_tube(a, role, R0, r, sw, seg=28, sides=8, loc=(0, 0, 0), rot=(0, 0, 0), keep=False):
    prof = [(R0 + r * math.cos(math.tau * k / sides), r * math.sin(math.tau * k / sides)) for k in range(sides)]
    return a.lathe(role, prof, sw, seg=seg, loc=loc, rot=rot, closed=True, keep=keep)


def disc(a, role, r, h, sw, loc=(0, 0, 0), rot=(0, 0, 0), seg=16, bev=0.03, keep=False):
    if not bev:
        return a.lathe(role, [(0, 0), (r, 0), (r, h), (0, h)], sw, seg=seg, loc=loc, rot=rot, keep=keep)
    b = min(bev, h * 0.45, r * 0.45)
    return a.lathe(role, [(0, 0), (r - b, 0), (r, b), (r, h - b), (r - b, h), (0, h)], sw, seg=seg, loc=loc, rot=rot,
                   keep=keep)


def bolts(a, role, pts, sw="steel_dk", r=0.045, h=0.04, rot=(0, 0, 0)):
    for k, p in enumerate(pts):
        a.lathe(f"{role}{k}", [(0, -0.02), (r, -0.02), (r * 0.8, h), (0, h)], sw, seg=6, loc=p, rot=rot)


def link_mesh(bm, M, L, r, wide):
    """One stadium chain link in local XY plane, long axis X."""
    c = L / 2 - wide / 2
    path = []
    for cx, a0 in ((c, -90), (-c, 90)):
        for k in range(4):
            t = R(a0 + 60 * k)
            path.append((Vector((cx + (wide / 2) * math.cos(t), (wide / 2) * math.sin(t), 0)),
                         Vector((math.cos(t), math.sin(t), 0))))
    rings = [[bm.verts.new(M @ (p + n * (r * math.cos(R(45 + 90 * s))) + Vector((0, 0, r * math.sin(R(45 + 90 * s))))))
              for s in range(4)] for p, n in path]
    for i in range(8):
        for s in range(4):
            bm.faces.new((rings[i][s], rings[i][(s + 1) % 4], rings[(i + 1) % 8][(s + 1) % 4], rings[(i + 1) % 8][s]))


def chain(a, role, pts, sw="steel", L=0.34, r=0.045, wide=0.22, roll=0.0):
    """Interlocked links along a polyline: pitch = link length - 2 wire."""
    pts = [Vector(p) for p in pts]
    pitch = L - 1.35 * r
    seglen = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    total = sum(seglen)
    n = max(1, round(total / pitch))
    bm = bmesh.new()

    def pos(s):
        for i, l in enumerate(seglen):
            if s <= l or i == len(seglen) - 1:
                return pts[i].lerp(pts[i + 1], s / l)
            s -= l
    for k in range(n):
        p, q = pos(total * k / n), pos(total * (k + 1) / n)
        M = (Matrix.Translation((p + q) / 2) @ (q - p).to_track_quat("X", "Z").to_matrix().to_4x4()
             @ Matrix.Rotation(R(roll + 90 * (k % 2)), 4, "X"))
        link_mesh(bm, M, L, r, wide)
    a._finish(role, bm, sw)


def cut(a, ob, lo, hi):
    """Boolean a box out of a finished part (sink and grill openings)."""
    bm = bmesh.new()
    c, d = (Vector(lo) + Vector(hi)) / 2, Vector(hi) - Vector(lo)
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*d, 1)))
    me = bpy.data.meshes.new("cutter")
    bm.to_mesh(me)
    bm.free()
    co = bpy.data.objects.new("cutter", me)
    a.lib.scene.collection.objects.link(co)
    md = ob.modifiers.new("cut", "BOOLEAN")
    md.object, md.operation, md.solver = co, "DIFFERENCE", "EXACT"
    bpy.context.view_layer.update()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear()
    ob.data = new
    bpy.data.objects.remove(co)


def teak_top(a, hx, hy, r, z0, z1, planks, border=0.28, edge=TEAK):
    """Laid teak panel: rounded border frame, caulk bed, planks along X with even seams."""
    slab(a, "Bed", hx - border + 0.03, hy - border + 0.03, 0.05, z0 + 0.02, z1 - 0.035, "sea_caulk", bev=0.01)
    frame(a, "Border", hx, hy, r, border, z0, z1, edge)
    slab(a, "Under", hx - 0.06, hy - 0.06, r, z0 - 0.02, z0 + 0.05, edge, bev=0.02)
    w = 2 * (hy - border) / planks
    for k in range(planks):
        y = -(hy - border) + k * w
        a.rbox(f"Plank{k}", (-(hx - border) + 0.025, y + 0.02, z0 + 0.03), (hx - border - 0.025, y + w - 0.02, z1),
               TEAK, bev=0.012)


def handrail(a, role, x0, x1, y, z, out=0.18, r=0.05, sw="chrome"):
    """Low grab rail on a face pointing -Y."""
    sweep(a, role, [(x0, y + 0.05, z), (x0 + 0.02, y - out * 0.7, z), (x0 + 0.2, y - out, z), (x1 - 0.2, y - out, z),
                   (x1 - 0.02, y - out * 0.7, z), (x1, y + 0.05, z)], r, sw, res=3)
    for x in (x0, x1):
        disc(a, role + "Fl", 0.1, 0.05, sw, loc=(x, y + 0.02, z), rot=LATHE_Y, seg=10)


def latch(a, role, x, y, z):
    disc(a, role, 0.09, 0.05, "chrome", loc=(x, y + 0.02, z), rot=LATHE_Y, seg=12)
    a.rbox(role + "T", (x - 0.02, y - 0.06, z - 0.06), (x + 0.02, y - 0.01, z + 0.06), "steel_dk", bev=0.008)


def panel(a, role, x0, x1, z0, z1, y, sw, t=0.07, bev=0.03):
    return a.rbox(role, (x0, y - t, z0), (x1, y + 0.05, z1), sw, bev=bev, seg=2)


# ------------------------------------------------------------------ foredeck gear
def windlass(lib):
    with lib.asset("YachtWindlass", CAT, "Hull", "Vertical windlass; chain runs out to -Y (the bow).") as a:
        a.lathe("Base", [(0, 0), (0.88, 0), (0.9, 0.03), (0.9, 0.09), (0.84, 0.13), (0, 0.13)], "steel_dk", seg=32)
        a.lathe("Gear", [(0, 0.1), (0.7, 0.1), (0.68, 0.2), (0.56, 0.3), (0.5, 0.36), (0, 0.36)], WHITE, seg=28)
        # gypsy: two flanges with chain pockets between them
        a.lathe("Gypsy", [(0, 0.33), (0.6, 0.33), (0.64, 0.37), (0.6, 0.42), (0.42, 0.47), (0.42, 0.55), (0.6, 0.6),
                          (0.64, 0.65), (0.6, 0.69), (0, 0.69)], "steel", seg=28)
        for k in range(8):
            t = math.tau * k / 8
            a.rbox(f"Lug{k}", (0.36, -0.05, 0.4), (0.58, 0.05, 0.62), "steel_dk", bev=0.02)
            a.parts[-1].matrix_basis = Matrix.Rotation(t, 4, "Z") @ a.parts[-1].matrix_basis
        a.lathe("Drum", [(0, 0.66), (0.5, 0.66)] + smooth_profile([(0.5, 0.7), (0.37, 0.82), (0.33, 0.95), (0.38, 1.1),
                (0.52, 1.2)], 3) + [(0.53, 1.25), (0.48, 1.3), (0.2, 1.33), (0.18, 1.4), (0, 1.4)], "chrome", seg=28)
        for k in range(6):   # whelps on the drum waist
            t = math.tau * k / 6
            sweep(a, f"Whelp{k}", [(0.45 * math.cos(t), 0.45 * math.sin(t), 0.74),
                                  (0.335 * math.cos(t), 0.335 * math.sin(t), 0.95),
                                  (0.46 * math.cos(t), 0.46 * math.sin(t), 1.17)], 0.03, "steel", res=2)
        # chain: in from the bow, round the starboard half of the gypsy, down the deck pipe
        z = 0.51
        arc = [(0.52 * math.cos(R(t)), 0.52 * math.sin(R(t)), z) for t in range(0, 181, 20)]
        chain(a, "Chain", [(0.52, -1.0, z)] + arc + [(-0.52, -0.3, z), (-0.56, -0.5, 0.28), (-0.56, -0.56, 0.1)],
              roll=45)
        a.lathe("DeckPipe", [(0.12, 0.05), (0.26, 0.05), (0.27, 0.16), (0.2, 0.22), (0.14, 0.2)], "chrome", seg=16,
                loc=(-0.56, -0.56, 0), closed=True)
        disc(a, "PipeDark", 0.15, 0.03, "black", loc=(-0.56, -0.56, 0.12))
        bolts(a, "Bolt", [(0.78 * math.cos(R(t)), 0.78 * math.sin(R(t)), 0.12) for t in (20, 70, 110, 160, 300, 340)])


def chain_locker(lib):
    with lib.asset("YachtChainLocker", CAT, "Box") as a:
        hx, hy, H, t = 1.2, 0.82, 1.55, 0.1
        a.rbox("Floor", (-hx + 0.03, -hy + 0.03, 0.08), (hx - 0.03, hy - 0.03, 0.2), WHITE)
        for n, lo, hi in (("Front", (-hx, -hy, 0), (hx, -hy + t, H)), ("Back", (-hx, hy - t, 0), (hx, hy, H)),
                          ("SideL", (-hx, -hy + 0.05, 0), (-hx + t, hy - 0.05, H)),
                          ("SideR", (hx - t, -hy + 0.05, 0), (hx, hy - 0.05, H))):
            a.rbox(n, lo, hi, WHITE, bev=0.025, seg=2)
        frame(a, "Lip", hx + 0.04, hy + 0.04, 0.08, 0.2, H - 0.04, H + 0.05, TEAK)
        for k in range(3):   # drain holes, port light
            disc(a, f"Drain{k}", 0.07, 0.03, "black", loc=(-0.5 + 0.5 * k, -hy + 0.01, 0.25), rot=LATHE_Y, seg=10, bev=0)
        # heap: a mound with chain laid round it in a rising spiral
        prof = [(1.0, 0.15), (1.0, 0.95), (0.85, 1.2), (0.5, 1.42), (0.2, 1.52), (0, 1.54)]
        a.lathe("Heap", prof[::-1] + [(0, 0.15)], "steel_dk", seg=16)
        a.parts[-1].scale = (1.05, 0.68, 1)
        pts = []
        for k in range(0, 85):
            t = k / 84
            rr = 0.98 * (1 - t) ** 0.8 + 0.06
            ang = math.tau * 3.6 * t
            z = 1.0 + 0.6 * (1 - (rr / 1.05) ** 2) + 0.04 * math.sin(k * 1.7)
            pts.append((rr * 1.03 * math.cos(ang), rr * 0.66 * math.sin(ang), z))
        chain(a, "Chain", pts + [(0.1, 0.05, 1.8), (0.12, 0.08, 2.4)], roll=35, L=0.4, r=0.052, wide=0.26)


def bow_anchor(lib):
    """Plough anchor stowed on a stem-head roller outside the bulwark; the chain comes in through a hawse lip.
    Local origin: deck level under the roller axle, 1.15 ahead of the stem; -Y = ahead."""
    with lib.asset("YachtBowAnchor", CAT, "Hull", "Stowed on the bow roller; -Y faces ahead.") as a:
        # roller channel
        a.rbox("Channel", (-0.34, -0.15, 0), (0.34, 1.7, 0.07), "steel", bev=0.015)
        for s in (-1, 1):
            prof_x(a, f"Cheek{s}", [(-0.22, 0.0), (-0.3, 0.2), (-0.2, 0.5), (0.05, 0.58), (0.3, 0.45), (0.7, 0.24),
                                    (1.7, 0.2), (1.7, 0.0)], s * 0.32 - 0.03, s * 0.32 + 0.03, "steel", bev=0.012,
                   seg=1)
        a.lathe("Roller", [(0, -0.3), (0.2, -0.3), (0.2, -0.24), (0.17, -0.06), (0.17, 0.06), (0.2, 0.24), (0.2, 0.3), (0, 0.3)], "black",
                seg=16, loc=(0, -0.02, 0.24), rot=LATHE_X)
        a.tube("Axle", (-0.4, -0.02, 0.24), (0.4, -0.02, 0.24), 0.05, 0.05, "chrome", seg=10)
        a.tube("Keeper", (-0.4, 0.55, 0.62), (0.4, 0.55, 0.62), 0.03, 0.03, "chrome", seg=8)
        for s in (-1, 1):
            a.tube(f"KeepPost{s}", (s * 0.32, 0.55, 0.25), (s * 0.32, 0.55, 0.64), 0.03, 0.03, "chrome", seg=8)
        # shank: I-bar lying in the channel, curving down over the roller to the plough
        path = [(1.45, 0.42, .10), (0.7, 0.45, .12), (0.0, 0.50, .14), (-0.45, 0.44, .16), (-0.75, 0.24, .18),
                (-0.92, -0.02, .18)]
        rings = []
        for i, (y, z, h) in enumerate(path):
            p, q = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
            t = Vector((0, q[0] - p[0], q[1] - p[1])).normalized()
            nrm = Vector((0, -t.z, t.y))
            c = Vector((0, y, z))
            rings.append([tuple(c + Vector((sx * 0.055, 0, 0)) + nrm * (sz * h * 0.75))
                          for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        loft(a, "Shank", rings, "steel")
        # plough: two cupped wings meeting at a ridge, thick plates, tip tucked back under the roller
        tip, heel = Vector((0, 0.35, -1.25)), Vector((0, -1.2, -0.02))
        for s in (-1, 1):
            rows = []
            for u in (0, 0.25, 0.5, 0.75, 1.0):
                ridge = tip.lerp(heel, u) + Vector((0, -0.16 * math.sin(math.pi * u), 0))
                w = 0.05 + 0.62 * u ** 0.75
                wing = ridge + Vector((s * w, 0.30 * u + 0.05, 0.16 * u))
                mid = ridge.lerp(wing, 0.5) + Vector((0, 0.07 * u, -0.03))
                th = Vector((0, 0.06, 0.035))
                rows.append([tuple(p) for p in (ridge, mid, wing, wing + th * 0.6, mid + th, ridge + th * 1.3)])
            loft(a, f"Wing{s}", rows, "steel")
        a.rbox("Gusset", (-0.09, -1.1, -0.34), (0.09, -0.8, 0.1), "steel_dk", bev=0.03, rot=(R(-25), 0, 0))
        # stem casting: a steel nose over the V of the bow, and the hawse lip on the inside of the bulwark
        a.rbox("Casting", (-0.5, 0.72, -0.16), (0.5, 1.7, 0.72), "steel", bev=0.08, seg=2)
        a.rbox("Knee", (-0.1, 0.2, -0.3), (0.1, 1.4, 0.02), "steel", bev=0.03, rot=(R(-12), 0, 0))
        a.rbox("Hawse", (-0.56, 1.62, -0.03), (0.56, 2.16, 0.92), "steel_dk", bev=0.07, seg=2)
        disc(a, "HawseHole", 0.27, 0.03, "black", loc=(0, 2.145, 0.46), rot=(R(-90), 0, 0), seg=18, bev=0)
        ring_tube(a, "HawseRim", 0.29, 0.06, "chrome", loc=(0, 2.16, 0.46), rot=(R(-90), 0, 0), seg=18, sides=6)
        # chain back along the deck to the windlass gypsy
        chain(a, "Chain", [(0, 2.0, 0.46), (0.52, 7.55, 0.49)], roll=45)
        bolts(a, "Bolt", [(x, 1.3, 0.71) for x in (-0.3, 0.3)])


def cleat(lib):
    with lib.asset("YachtCleat", CAT, "Box", "Long axis = X.") as a:
        slab(a, "Base", 0.36, 0.19, 0.17, 0, 0.05, "chrome", bev=0.015)
        for s in (-1, 1):
            a.lathe(f"Leg{s}", [(0, 0.03), (0.12, 0.03), (0.085, 0.1), (0.07, 0.3), (0, 0.3)], "chrome", seg=12,
                    loc=(s * 0.17, 0, 0))
        rings = []
        for x in (-0.6, -0.57, -0.45, -0.25, 0, 0.25, 0.45, 0.57, 0.6):
            k = abs(x) / 0.6
            r = 0.03 if k == 1 else 0.055 + 0.05 * (1 - k)
            z = 0.32 + 0.07 * k ** 2.5
            rings.append([(x, 1.15 * r * math.cos(math.tau * j / 10), z + r * 0.85 * math.sin(math.tau * j / 10))
                          for j in range(10)])
        loft(a, "Horn", rings, "chrome", sharp=60)
        bolts(a, "Bolt", [(0, 0.1, 0.045), (0, -0.1, 0.045)], r=0.04, h=0.02)


def deck_hatch(lib):
    with lib.asset("YachtDeckHatch", CAT, "Box", "CleanGlass = the lens.") as a:
        hx, hy = 1.42, 1.35
        frame(a, "Coaming", hx, hy, 0.3, 0.28, 0, 0.16, WHITE)
        slab(a, "Dark", hx - 0.25, hy - 0.25, 0.1, 0.0, 0.03, "black", bev=0.005)
        frame(a, "Frame", hx - 0.1, hy - 0.1, 0.24, 0.2, 0.12, 0.3, "steel")
        slab(a, "CleanGlass", hx - 0.27, hy - 0.27, 0.1, 0.2, 0.33, "sea_tint", bev=0.03)
        for s in (-1, 1):
            a.rbox(f"HingeLeaf{s}", (s * 0.75 - 0.16, hy - 0.34, 0.27), (s * 0.75 + 0.16, hy - 0.04, 0.34), "steel_dk",
                   bev=0.02)
            a.tube(f"HingePin{s}", (s * 0.75 - 0.19, hy - 0.08, 0.3), (s * 0.75 + 0.19, hy - 0.08, 0.3), 0.05, 0.05,
                   "chrome", seg=10)
            disc(a, f"DogBoss{s}", 0.12, 0.08, "steel_dk", loc=(s * 0.8, -hy + 0.5, 0.3), seg=14)
            a.rbox(f"Dog{s}", (s * 0.8 - 0.05, -hy + 0.45, 0.36), (s * 0.8 + 0.05, -hy + 0.85, 0.41), "steel_dk",
                   bev=0.02, seg=2)
        bolts(a, "Bolt", [(x, y, 0.155) for x in (-1.37, 1.37) for y in (-0.7, 0.7)], r=0.03, h=0.02)


def swim_ladder(lib):
    """Origin: platform top at the edge line (y = 0 is the edge, -Y is out over the water)."""
    with lib.asset("YachtSwimLadder", CAT, "Default", "Hooks over the swim platform edge.") as a:
        bot = -7.0
        for s in (-1, 1):
            x = s * 1.3
            sweep(a, f"Rail{s}", [(x, 0.85, 0.02), (x, 0.85, 1.2), (x, 0.55, 1.85), (x, 0.1, 2.0), (x, -0.3, 1.75),
                                 (x, -0.5, 1.1), (x, -0.5, -0.6), (x, -0.5, -3.5), (x, -0.5, bot)], 0.085, "chrome",
                    res=3)
            a.lathe(f"Flange{s}", [(0, 0), (0.24, 0), (0.24, 0.04), (0.12, 0.12), (0, 0.12)], "chrome", seg=16,
                    loc=(x, 0.85, 0))
            for z in (-0.45, -3.2):   # stand-offs against the platform edge / hull skirt
                yo = 0.0 if z > -1 else 1.36   # the skirt sits back under the platform
                a.tube(f"Off{s}{z}", (x, -0.5, z), (x, yo - 0.06, z), 0.055, 0.055, "chrome", seg=8)
                disc(a, f"Pad{s}{z}", 0.15, 0.08, "rubber", loc=(x, yo + 0.02, z), rot=LATHE_Y, seg=12)
            a.lathe(f"Foot{s}", [(0, -0.1), (0.1, -0.06), (0.11, 0.1), (0, 0.1)], "rubber", seg=10, loc=(x, -0.5, bot))
        for k in range(6):
            z = -0.95 - 1.08 * k
            a.tube(f"Rung{k}", (-1.3, -0.5, z), (1.3, -0.5, z), 0.06, 0.06, "chrome", seg=8)
            for j, y in enumerate((-0.68, -0.44)):
                a.rbox(f"Tread{k}{j}", (-1.2, y, z + 0.03), (1.2, y + 0.2, z + 0.14), TEAK, bev=0.025)
            for s in (-1, 1):
                a.rbox(f"Clip{k}{s}", (s * 1.0 - 0.06, -0.66, z - 0.02), (s * 1.0 + 0.06, -0.26, z + 0.05), "steel_dk",
                       bev=0.01)


# ------------------------------------------------------------------ lounging
def sun_pad(lib, name, W, D, halves):
    """Foot at -Y, heads at +Y."""
    with lib.asset(name, CAT, "Box", "Foot end = front.") as a:
        hx, hy = W / 2, D / 2
        slab(a, "Toe", hx - 0.22, hy - 0.22, 0.5, 0, 0.3, "steel_dk", bev=0.02)
        slab(a, "Plinth", hx, hy, 0.6, 0.2, 0.82, WHITE, bev=0.09, n=5)
        slab(a, "Tray", hx - 0.12, hy - 0.12, 0.5, 0.78, 0.9, WHITE, bev=0.03, n=5)
        g = 0.2
        cw = (W - 2 * g) / halves
        y0, yh = -hy + g, hy - g - 1.5
        for i in range(halves):
            x0, x1 = -hx + g + cw * i + 0.02, -hx + g + cw * (i + 1) - 0.02
            ym = (y0 + yh) / 2
            cushion(a, f"PadFoot{i + 1}", (x0, y0, 0.84), (x1, ym - 0.015, 1.36), n=(3, 3, 1))
            cushion(a, f"PadSeat{i + 1}", (x0, ym + 0.015, 0.84), (x1, yh - 0.015, 1.36), n=(3, 3, 1))
            # raised headrest: a wedge under a tilted pad
            prof_x(a, f"Wedge{i}", [(yh + 0.05, 0.85), (hy - g - 0.02, 0.85), (hy - g - 0.02, 1.5), (yh + 0.05, 1.0)],
                   x0 + 0.05, x1 - 0.05, NAVY, bev=0.04)
            cushion(a, f"Head{i + 1}", (x0, yh + 0.0, 1.15), (x1, hy - g + 0.02, 1.62), rot=(R(19), 0, 0), n=(3, 2, 1))
        for s in (-1, 1):   # side grab rails, foot locker
            with xform(a, at(s * hx, 0, 0, 90 * s)):
                handrail(a, f"Grab{s}", -hy * 0.45, hy * 0.45, 0, 0.55, out=0.14, r=0.045)
        n = 2 if W > 7 else 1
        for i in range(n):
            x = (i - (n - 1) / 2) * W / 2
            panel(a, f"Door{i}", x - 1.3, x + 1.3, 0.32, 0.7, -hy, WHITE, t=0.03, bev=0.02)
            latch(a, f"Latch{i}", x, -hy - 0.03, 0.52)


def sun_lounger(lib):
    with lib.asset("YachtSunLounger", CAT, "Default", "Foot end = front, back raised.") as a:
        hx, hy, zt, yb = 1.2, 4.8, 0.78, 1.5
        for s in (-1, 1):
            a.rbox(f"Rail{s}", (s * hx - 0.09 - 0.05 * s, -hy, zt - 0.32), (s * hx + 0.09 - 0.05 * s, hy, zt), TEAK, bev=0.04,
                   seg=2)
            for y in (-hy + 0.55, hy - 0.75):
                a.rbox(f"Leg{s}{y}", (s * (hx - 0.2) - 0.1, y - 0.14, 0), (s * (hx - 0.2) + 0.1, y + 0.14, zt - 0.1), TEAK,
                       bev=0.03, taper=(1.1, 1.25))
        for y in (-hy + 0.1, hy - 0.1):
            a.rbox(f"End{y}", (-hx + 0.05, y - 0.09, zt - 0.3), (hx - 0.05, y + 0.09, zt - 0.02), TEAK, bev=0.04, seg=2)
        for y in (-hy + 0.55, hy - 0.75):
            a.tube(f"Str{y}", (-hx + 0.2, y, 0.3), (hx - 0.2, y, 0.3), 0.055, 0.055, "chrome", seg=8)
        for k in range(8):
            y = -hy + 0.4 + k * 0.72
            a.rbox(f"Slat{k}", (-hx + 0.08, y, zt - 0.14), (hx - 0.08, y + 0.5, zt - 0.03), TEAK, bev=0.02)
        ym = (-hy + 0.12 + yb) / 2
        cushion(a, "PadFoot", (-hx + 0.12, -hy + 0.1, zt - 0.06), (hx - 0.12, ym - 0.01, zt + 0.36), n=(2, 3, 1))
        cushion(a, "PadSeat", (-hx + 0.12, ym + 0.01, zt - 0.06), (hx - 0.12, yb, zt + 0.36), n=(2, 3, 1))
        with xform(a, at(0, yb + 0.02, zt - 0.06, rx=33)):   # reclining back, hinged at yb
            L = 3.3
            for s in (-1, 1):
                a.rbox(f"BackRail{s}", (s * 0.95 - 0.08, -0.05, -0.14), (s * 0.95 + 0.08, L, 0.02), TEAK, bev=0.03)
            for k in range(5):
                a.rbox(f"BackSlat{k}", (-1.05, 0.05 + 0.66 * k, -0.05), (1.05, 0.52 + 0.66 * k, 0.05), TEAK, bev=0.02)
            cushion(a, "Back", (-hx + 0.12, 0.05, 0.02), (hx - 0.12, L + 0.05, 0.44), n=(2, 3, 1))
            cushion(a, "Pillow", (-0.8, L - 1.0, 0.36), (0.8, L - 0.15, 0.72), n=(2, 1, 1), sw=NAVY, pipe=CANVAS, r=0.15)
        a.tube("HingeBar", (-hx, yb + 0.02, zt - 0.1), (hx, yb + 0.02, zt - 0.1), 0.06, 0.06, "chrome", seg=8)
        for s in (-1, 1):
            a.tube(f"Prop{s}", (s * 0.95, 4.0, zt - 0.08), (s * 0.95, yb + 2.3 * math.cos(R(33)), zt - 0.16 + 2.3 * math.sin(R(33))),
                   0.05, 0.05, "chrome", seg=8)
        a.tube("PropBar", (-1.1, 4.0, zt - 0.08), (1.1, 4.0, zt - 0.08), 0.05, 0.05, "chrome", seg=8)


# ------------------------------------------------------------------ settees and tables
SEAT0, SEAT1 = 1.08, 1.66


def cockpit_settee(lib):
    with lib.asset("YachtCockpitSettee", CAT, "Default", "Back to the transom.") as a:
        hx, yf, yb = 3.45, -1.35, 1.35
        prof_x(a, "Base", [(yf + 0.32, 0), (yf + 0.32, 0.28), (yf + 0.06, 0.42), (yf + 0.06, 1.14), (yb, 1.14), (yb, 0)],
               -hx + 0.1, hx - 0.1, WHITE, bev=0.05)
        prof_x(a, "BackShell", [(yb - 0.62, 1.0), (yb - 0.32, 2.72), (yb - 0.2, 2.8), (yb, 2.8), (yb, 1.0)],
               -hx + 0.1, hx - 0.1, WHITE, bev=0.06)
        for s in (-1, 1):
            prof_x(a, f"Arm{s}", [(yf, 0.3), (yf + 0.3, 0), (yb, 0), (yb, 2.8), (yb - 0.6, 2.8), (yb - 1.05, 2.12), (yf + 0.25, 1.98),
                                  (yf, 1.75)], s * (hx - 0.13) - 0.13, s * (hx - 0.13) + 0.13, WHITE, bev=0.05)
            a.rbox(f"ArmCap{s}", (s * (hx - 0.13) - 0.16, yf + 0.18, 1.96), (s * (hx - 0.13) + 0.16, yb - 1.0, 2.08), TEAK,
                   bev=0.03, seg=2, rot=(R(5), 0, 0))
        a.rbox("CapRail", (-hx + 0.05, yb - 0.4, 2.77), (hx - 0.05, yb + 0.0, 2.88), TEAK, bev=0.035, seg=2)
        n, x0 = 2, -hx + 0.27
        w = (2 * hx - 0.54) / n
        for i in range(n):
            l, r = x0 + w * i + 0.01, x0 + w * (i + 1) - 0.01
            cushion(a, f"Seat{i + 1}", (l, yf, SEAT0), (r, yb - 0.72, SEAT1), n=(3, 3, 1))
            back_cushion(a, f"Back{i + 1}", l, r, yb - 1.1, SEAT1 - 0.1, 1.35, t=0.55)
            panel(a, f"Door{i}", l + 0.25, r - 0.25, 0.52, 1.0, yf + 0.06, WHITE, t=0.03, bev=0.02)
            latch(a, f"Latch{i}", (l + r) / 2, yf + 0.03, 0.78)


def fly_settee(lib):
    with lib.asset("YachtFlySettee", CAT, "Default", "U shape, open to the front.") as a:
        hx, yf, yb, side = 7.5, -3.9, 3.9, 3.0
        yi = yb - 2.7   # front line of the back run
        prof_x(a, "BaseBack", [(yi + 0.32, 0), (yi + 0.32, 0.28), (yi + 0.06, 0.42), (yi + 0.06, 1.14), (yb, 1.14), (yb, 0)],
               -hx + 0.05, hx - 0.05, WHITE, bev=0.05)
        # side runs: same profile turned to face inwards; base outline mitred by overlap into the back run
        for s in (-1, 1):
            with xform(a, at(s * (hx - 1.5), 0, 0, 90 * -s)):
                # local: -Y faces inwards, local x runs along the arm
                a0, a1 = (-(yi + 0.6), -yf) if s > 0 else (yf, yi + 0.6)
                prof_x(a, f"BaseSide{s}", [(-1.18, 0), (-1.18, 0.28), (-1.44, 0.42), (-1.44, 1.14), (1.5, 1.14), (1.5, 0)],
                       a0, a1, WHITE, bev=0.05)
                b0, b1 = (-yb, -yf) if s > 0 else (yf, yb)
                prof_x(a, f"ShellSide{s}", [(0.88, 1.0), (1.18, 2.42), (1.3, 2.5), (1.5, 2.5), (1.5, 1.0)], b0, b1, WHITE,
                       bev=0.06)
                a.rbox(f"CapSide{s}", (b0 + 0.03, 1.12, 2.47), (b1 - 0.03, 1.5, 2.58), TEAK, bev=0.035, seg=2)
                # cushions: one long seat (up to the back run), two backs
                c0, c1 = (-yi, -yf - 0.03) if s > 0 else (yf + 0.03, yi)
                tag = "R" if s > 0 else "L"
                cushion(a, f"SeatSide{tag}", (c0 + 0.02, -1.5, SEAT0), (c1, 0.78, SEAT1), n=(3, 2, 1))
                b0c, b1c = (-(yb - 1.12), c1) if s > 0 else (c0, yb - 1.12)
                back_cushion(a, f"BackSide{tag}", b0c + 0.02, b1c, 0.4, SEAT1 - 0.1, 1.05, t=0.5, n=(3, 1, 1))
            # end panel on the open end of each arm
            a.rbox(f"EndCap{s}", (s * 6.0 - 1.42, yf - 0.02, 0.4), (s * 6.0 + 1.42, yf + 0.1, 1.12), WHITE, bev=0.04, seg=2)
        prof_x(a, "ShellBack", [(yb - 0.62, 1.0), (yb - 0.32, 2.42), (yb - 0.2, 2.5), (yb, 2.5), (yb, 1.0)], -hx + 0.02,
               hx - 0.02, WHITE, bev=0.06)
        a.rbox("CapBack", (-hx + 0.3, yb - 0.39, 2.465), (hx - 0.3, yb - 0.01, 2.575), TEAK, bev=0.035, seg=2)
        sx = hx - 0.72
        n = 3
        w = 2 * sx / n
        for i in range(n):
            l, r = -sx + w * i + 0.01, -sx + w * (i + 1) - 0.01
            cushion(a, f"SeatBack{i + 1}", (l, yi, SEAT0), (r, yb - 0.72, SEAT1), n=(3, 2, 1))
            back_cushion(a, f"Back{i + 1}", max(l, -5.95), min(r, 5.95), yb - 1.1, SEAT1 - 0.1, 1.05, t=0.5, n=(3, 1, 1))
        for x in (-2.2, 2.2):
            panel(a, f"Door{x}", x - 1.6, x + 1.6, 0.52, 1.0, yi + 0.06, WHITE, t=0.03, bev=0.02)
            latch(a, f"Latch{x}", x, yi + 0.03, 0.78)


def pedestal(a, tag, x, y, top, r=0.16, foot=0.55):
    a.lathe(f"Foot{tag}", [(0, 0), (foot, 0), (foot, 0.04), (foot * 0.8, 0.1), (r * 1.5, 0.2), (r * 1.15, 0.34), (0, 0.34)], "chrome",
            seg=24, loc=(x, y, 0))
    a.tube(f"Post{tag}", (x, y, 0.2), (x, y, top + 0.02), r, r, "chrome", seg=18)
    a.lathe(f"Head{tag}", [(0, top - 0.3), (r * 1.1, top - 0.3), (r * 1.6, top - 0.1), (foot * 0.9, top - 0.03), (foot * 0.9, top + 0.02),
                           (0, top + 0.02)], "steel_dk", seg=20, loc=(x, y, 0))
    bolts(a, f"FB{tag}", [(x + foot * 0.84 * math.cos(R(t)), y + foot * 0.84 * math.sin(R(t)), 0.065) for t in (45, 135, 225, 315)],
          r=0.04, h=0.03)


def tables(lib):
    with lib.asset("YachtCockpitTable", CAT, "Box", "Laid teak, twin pedestals.") as a:
        for x in (-1.25, 1.25):
            pedestal(a, x, x, 0, 2.3)
        teak_top(a, 2.4, 1.65, 0.3, 2.31, 2.5, 7)
    with lib.asset("YachtFlyTable", CAT, "Box", "White moulded top, teak inlay, single pedestal.") as a:
        pedestal(a, 0, 0, 0, 2.3, r=0.24, foot=0.95)
        slab(a, "Top", 2.55, 1.8, 0.55, 2.28, 2.46, WHITE, bev=0.05, n=6)
        frame(a, "Fiddle", 2.55, 1.8, 0.55, 0.14, 2.4, 2.53, WHITE)
        slab(a, "Bed", 1.62, 1.1, 0.1, 2.44, 2.475, "sea_caulk", bev=0.008)
        for k in range(5):
            y = -1.06 + k * 0.426
            a.rbox(f"Plank{k}", (-1.58, y, 2.45), (1.58, y + 0.39, 2.5), TEAK, bev=0.012)
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * 2.05, sy * 1.2
                ring_tube(a, f"Cup{sx}{sy}", 0.25, 0.035, "chrome", loc=(x, y, 2.47), seg=18, sides=6)
                disc(a, f"CupIn{sx}{sy}", 0.24, 0.02, "steel_dk", loc=(x, y, 2.45), seg=18, bev=0.005)


def bar_stool(lib):
    with lib.asset("YachtBarStool", CAT, "Hull") as a:
        a.lathe("Foot", [(0, 0), (0.78, 0), (0.8, 0.04), (0.72, 0.09), (0.24, 0.2), (0.13, 0.34), (0, 0.34)], "chrome", seg=28)
        a.tube("Post", (0, 0, 0.2), (0, 0, 2.2), 0.1, 0.1, "chrome", seg=14)
        a.tube("Sleeve", (0, 0, 1.5), (0, 0, 2.18), 0.15, 0.15, "steel_dk", seg=14)
        ring_tube(a, "FootRing", 0.62, 0.045, "chrome", loc=(0, 0, 0.95), seg=26, sides=7)
        for k in range(3):
            t = R(30 + 120 * k)
            a.tube(f"Spoke{k}", (0.06 * math.cos(t), 0.06 * math.sin(t), 0.95), (0.62 * math.cos(t), 0.62 * math.sin(t), 0.95), 0.035,
                   0.035, "chrome", seg=6)
        a.lathe("Pan", [(0, 2.12), (0.35, 2.12), (0.82, 2.24), (0.87, 2.32), (0, 2.32)], WHITE, seg=28)
        a.lathe("CleanSeat", [(0, 2.28), (0.84, 2.28)] + smooth_profile([(0.89, 2.36), (0.9, 2.44), (0.85, 2.53), (0.6, 2.59), (0, 2.6)], 3),
                CANVAS, seg=28)
        ring_tube(a, "Welt", 0.885, 0.035, NAVY, loc=(0, 0, 2.47), seg=28, sides=6)
        # low wrap-round back
        rings = []
        for k in range(13):
            t = R(20 + 140 * k / 12)
            e = 1 - abs(k - 6) / 6
            k2 = math.sqrt(max(0.0, 1 - (1 - min(1, e * 2.5 + 0.12)) ** 2))
            hz = 0.27 * max(k2, 0.3)
            c, d = Vector((0.9 * math.cos(t), 0.9 * math.sin(t), 3.1)), Vector((math.cos(t), math.sin(t), 0))
            rings.append([tuple(c + d * (0.1 * max(k2, 0.4) * p) + Vector((0, 0, hz * q))) for p, q in
                          ((-0.6, -1), (0.6, -1), (1, -0.6), (1, 0.6), (0.6, 1), (-0.6, 1), (-1, 0.6), (-1, -0.6))])
        loft(a, "CleanBack", rings, CANVAS, sharp=70)
        for t in (55, 125):
            c, s = math.cos(R(t)), math.sin(R(t))
            sweep(a, f"Stay{t}", [(0.45 * c, 0.45 * s, 2.24), (0.95 * c, 0.95 * s, 2.24), (1.04 * c, 1.04 * s, 2.45), (0.99 * c, 0.99 * s, 3.1)], 0.045,
                    "chrome", res=3)


def wet_bar(lib):
    with lib.asset("YachtWetBar", CAT, "Box", "Guest side = front. Sink on +X, grill on -X.") as a:
        hx, yf, yb, cf, H = 6.0, -1.35, 1.35, -0.72, 3.62
        prof_x(a, "Toe", [(cf + 0.2, 0), (cf + 0.2, 0.36), (yb - 0.02, 0.36), (yb - 0.02, 0)], -hx + 0.15, hx - 0.15, "steel_dk", bev=0.02)
        carc = a.rbox("Carcass", (-hx + 0.08, cf, 0.3), (hx - 0.08, yb, H + 0.02), WHITE, bev=0.05, seg=2)
        top = slab(a, "Top", hx, 1.35, 0.35, H, H + 0.18, "quartz", bev=0.045)
        sink = (2.35, -0.55, 4.25, 0.75)
        for ob in (carc, top):
            cut(a, ob, (sink[0], sink[1], H - 0.55), (sink[2], sink[3], 5))
        # basin: open box, walls just inside the opening
        for n, lo, hi in (("B", (sink[0] - .02, sink[1] - .02, H - 0.54), (sink[2] + .02, sink[3] + .02, H - 0.48)),
                          ("F", (sink[0] - .02, sink[1] - .02, H - 0.52), (sink[2] + .02, sink[1] + .05, H + 0.16)),
                          ("K", (sink[0] - .02, sink[3] - .05, H - 0.52), (sink[2] + .02, sink[3] + .02, H + 0.16)),
                          ("L", (sink[0] - .02, sink[1], H - 0.52), (sink[0] + .05, sink[3], H + 0.16)),
                          ("R", (sink[2] - .05, sink[1], H - 0.52), (sink[2] + .02, sink[3], H + 0.16))):
            a.rbox("Sink" + n, lo, hi, "steel", bev=0.01)
        frame(a, "SinkRim", 1.02, 0.72, 0.12, 0.11, H + 0.15, H + 0.205, "steel", bev=0.015, c=(3.3, 0.1))
        disc(a, "Drain", 0.13, 0.04, "steel_dk", loc=(3.3, 0.1, H - 0.49))
        disc(a, "TapBase", 0.13, 0.1, "chrome", loc=(3.3, 1.0, H + 0.16))
        sweep(a, "Tap", [(3.3, 1.0, H + 0.2), (3.3, 1.0, H + 1.0), (3.3, 0.75, H + 1.32), (3.3, 0.42, H + 1.2), (3.3, 0.36, H + 0.98)], 0.055,
                "chrome", res=4)
        a.tube("TapLever", (3.32, 1.0, H + 0.33), (3.75, 0.95, H + 0.48), 0.035, 0.03, "chrome", seg=8, cap_round=1)
        # drop-in grill with its hood shut
        gx0, gx1 = -4.2, -0.3
        a.rbox("GrillBody", (gx0, -0.85, H + 0.1), (gx1, 1.12, H + 0.5), "steel", bev=0.05, seg=2)
        hood = [(-0.72, H + 0.46)] + [(0.12 - 0.84 * math.cos(R(t)), H + 0.52 + 0.78 * math.sin(R(t))) for t in range(0, 91, 15)] + \
               [(0.95, H + 1.2), (1.05, H + 1.05), (1.05, H + 0.46)]
        prof_x(a, "Hood", hood, gx0 + 0.08, gx1 - 0.08, "steel", bev=0.04)
        for x in (gx0 + 0.04, gx1 - 0.14):
            prof_x(a, f"HoodEnd{x}", [(y * 1.02, z + 0.015) for y, z in hood], x, x + 0.1, "blk_metal", bev=0.02, seg=1)
        a.tube("HoodBar", (gx0 + 0.5, -0.98, H + 0.82), (gx1 - 0.5, -0.98, H + 0.82), 0.055, 0.055, "chrome", seg=10, cap_round=0.6)
        for x in (gx0 + 0.75, gx1 - 0.75):
            a.tube(f"HoodStay{x}", (x, -0.98, H + 0.82), (x, -0.6, H + 0.82), 0.04, 0.04, "chrome", seg=8)
        disc(a, "Gauge", 0.17, 0.07, "chrome", loc=(-2.25, -0.47, H + 1.02), rot=(R(56), 0, 0), seg=18)
        disc(a, "GaugeFace", 0.135, 0.02, "paint_w", loc=(-2.25, -0.525, H + 1.06), rot=(R(56), 0, 0), seg=18, bev=0.004)
        for k in range(4):
            x = gx0 + 0.6 + k * 0.9
            disc(a, f"Knob{k}", 0.13, 0.13, "blk_metal", loc=(x, -0.83, H + 0.3), rot=LATHE_Y, seg=14)
            a.rbox(f"KnobTick{k}", (x - 0.015, -0.98, H + 0.3), (x + 0.015, -0.95, H + 0.42), "paint_w")
        # front: fridge | drawers | doors with teak panels
        a.rbox("FridgeGap", (3.9, cf - 0.02, 0.5), (5.75, cf + 0.05, 3.4), "black")
        panel(a, "Fridge", 3.95, 5.7, 0.55, 3.35, cf, "steel")
        panel(a, "FridgeGlass", 4.12, 5.53, 0.75, 3.15, cf - 0.055, "screen", t=0.035, bev=0.015)
        a.tube("FridgePull", (4.03, cf - 0.2, 1.1), (4.03, cf - 0.2, 2.8), 0.04, 0.04, "chrome", seg=8, cap_round=1)
        for z in (1.25, 2.65):
            a.tube(f"FridgeStay{z}", (4.03, cf - 0.2, z), (4.03, cf - 0.03, z), 0.03, 0.03, "chrome", seg=6)
        for i, (x0, x1) in enumerate(((-5.75, -3.95), (-3.85, -2.05), (-1.95, -0.15), (1.95, 3.75))):
            panel(a, f"Door{i}", x0, x1, 0.55, 3.35, cf, TEAK)
            for k in range(4):   # louvres
                a.rbox(f"Lou{i}{k}", (x0 + 0.25, cf - 0.115, 0.85 + 0.34 * k), (x1 - 0.25, cf - 0.04, 1.07 + 0.34 * k), TEAK, bev=0.02,
                       rot=(R(-14), 0, 0))
            a.tube(f"Pull{i}", ((x0 + x1) / 2 - 0.35, cf - 0.18, 3.0), ((x0 + x1) / 2 + 0.35, cf - 0.18, 3.0), 0.035, 0.035, "chrome", seg=8,
                   cap_round=1)
            for s in (-1, 1):
                a.tube(f"PStay{i}{s}", ((x0 + x1) / 2 + s * 0.25, cf - 0.18, 3.0), ((x0 + x1) / 2 + s * 0.25, cf - 0.04, 3.0), 0.025, 0.025, "chrome",
                       seg=6)
        for k in range(3):
            z0 = 0.55 + k * 0.95
            panel(a, f"Drawer{k}", -0.05, 1.85, z0, z0 + 0.9, cf, TEAK)
            a.tube(f"DPull{k}", (0.5, cf - 0.18, z0 + 0.55), (1.3, cf - 0.18, z0 + 0.55), 0.035, 0.035, "chrome", seg=8, cap_round=1)
            for x in (0.62, 1.18):
                a.tube(f"DStay{k}{x}", (x, cf - 0.18, z0 + 0.55), (x, cf - 0.04, z0 + 0.55), 0.025, 0.025, "chrome", seg=6)
        # foot rail
        a.tube("FootRail", (-5.7, cf - 0.3, 0.55), (5.7, cf - 0.3, 0.55), 0.06, 0.06, "chrome", seg=10, cap_round=0.6)
        for x in (-5.2, -1.75, 1.9, 5.2):
            sweep(a, f"RailLeg{x}", [(x, cf - 0.3, 0.55), (x, cf - 0.25, 0.35), (x, cf + 0.25, 0.25)], 0.04, "chrome", res=3)


# ------------------------------------------------------------------ radar arch
def radar_arch(lib):
    """Origin at deck level on the centreline; -Y = ahead (bow); legs at x = +-11.85, raked aft."""
    with lib.asset("YachtRadarArch", CAT, "Default", "Spans the flybridge; walk under.") as a:
        r, top, X = 2.0, 8.3, 11.85
        path = [(X, 0.0, 0.0), (X, 0.1, 0.7), (X - 0.12, 0.65, 3.5), (X - 0.25, 1.1, top - r)]
        cx, cz = X - 0.25 - r, top - r
        for t in (18, 36, 54, 72, 90):
            path.append((cx + r * math.cos(R(t)), 1.1 + 0.3 * t / 90, cz + r * math.sin(R(t))))
        path += [(5.0, 1.45, top + 0.16), (0, 1.5, top + 0.25)]
        path += [(-x, y, z) for x, y, z in path[-2::-1]]
        rings, n = [], len(path)
        for i, p in enumerate(path):
            q0, q1 = Vector(path[max(0, i - 1)]), Vector(path[min(n - 1, i + 1)])
            t = (q1 - q0)
            t.y = 0
            t.normalize()
            if i in (0, n - 1):
                t = Vector((0, 0, 1 if i == 0 else -1))
            nrm = Vector((-t.z, 0, t.x))
            h = min(p[2] / top, 1)
            d, th = 1.45 - 0.45 * h, 0.5 - 0.16 * h
            # foil section: blunt leading edge ahead (-Y), thin trailing edge aft
            sec = [(-1, -0.35), (-1, 0.35), (-0.75, 0.85), (-0.2, 1), (0.5, 0.75), (1, 0.25), (1, -0.25), (0.5, -0.75), (-0.2, -1), (-0.75, -0.85)]
            rings.append([tuple(Vector(p) + Vector((0, u * d, 0)) + nrm * (v * th)) for u, v in sec])
        loft(a, "Arch", rings, WHITE, sharp=32)
        for s in (-1, 1):
            slab(a, f"Foot{s}", 0.62, 1.6, 0.3, 0, 0.12, "steel_dk", c=(s * X, 0.02), bev=0.03)
            bolts(a, f"FB{s}", [(s * X + x, y, 0.11) for x in (-0.5, 0.5) for y in (-1.3, 1.3)], r=0.06)
            # navy flash following the outer face of the leg, tapering upwards
            rg = []
            for q, w in ((1, 0.5), (2, 0.42), (3, 0.1)):
                x, y, z = path[q]
                f = z / top
                xo = s * (x + (0.5 - 0.16 * f) * 0.99)
                rg.append([(xo + s * 0.025, y - 0.3 - w, z), (xo + s * 0.025, y - 0.3 + w, z), (xo - s * 0.1, y - 0.3 + w, z), (xo - s * 0.1, y - 0.3 - w, z)])
            loft(a, f"Flash{s}", rg, NAVY)
        zt = top + 0.55
        # radome on a pedestal
        a.lathe("Pod", [(0, -0.2), (0.75, -0.2), (0.55, 0.0), (0.42, 0.3), (0.6, 0.45), (0, 0.45)], WHITE, seg=24, loc=(0, 1.45, zt))
        a.lathe("Radome", smooth_profile([(0, 0.4), (0.9, 0.42), (1.22, 0.55), (1.27, 0.78), (1.15, 1.0), (0.7, 1.13), (0, 1.17)], 3), "paint_w",
                seg=28, loc=(0, 1.45, zt))
        ring_tube(a, "DomeSeam", 1.265, 0.02, "plastic_g", loc=(0, 1.45, zt + 0.72), seg=28, sides=4)
        for s in (-1, 1):   # satellite dome (port) and GPS mushrooms, whips
            a.lathe(f"Gps{s}", smooth_profile([(0, 0.55), (0.3, 0.55), (0.36, 0.65), (0.26, 0.8), (0, 0.85)], 3), "paint_w", seg=18,
                    loc=(s * 3.2, 1.45, zt - 0.1))
            a.tube(f"GpsPost{s}", (s * 3.2, 1.45, zt - 0.3), (s * 3.2, 1.45, zt + 0.5), 0.07, 0.07, "chrome", seg=8)
            a.lathe(f"WhipBase{s}", [(0, -0.2), (0.16, -0.2), (0.14, 0.12), (0.09, 0.3), (0, 0.3)], "chrome", seg=12, loc=(s * 7.6, 1.45, zt - 0.1))
            a.tube(f"Whip{s}", (s * 7.6, 1.45, zt + 0.1), (s * 7.75, 2.6, zt + 5.2), 0.05, 0.018, "paint_w", seg=8, cap_round=1)
            # floodlight under the beam, aft side
            a.rbox(f"Flood{s}", (s * 5 - 0.4, 2.05, top - 0.55), (s * 5 + 0.4, 2.35, top - 0.1), "steel_dk", bev=0.05, seg=2, rot=(R(-18), 0, 0))
            a.rbox(f"FloodLens{s}", (s * 5 - 0.32, 2.3, top - 0.53), (s * 5 + 0.32, 2.4, top - 0.18), "frosted", bev=0.02, rot=(R(-18), 0, 0))
            a.tube(f"FloodStay{s}", (s * 5, 2.15, top - 0.35), (s * 5, 1.9, top + 0.1), 0.06, 0.06, "chrome", seg=8)
        a.lathe("SatDome", smooth_profile([(0, 0), (0.62, 0.0), (0.74, 0.2), (0.74, 0.55), (0.6, 0.98), (0.3, 1.2), (0, 1.25)], 3), "paint_w", seg=20,
                loc=(-5.2, 1.45, zt - 0.22))
        for s, L in ((-0.16, 1.1), (0.16, 0.85)):   # twin trumpets facing ahead
            a.lathe(f"Horn{s}", [(0, 0), (0.09, 0.0), (0.06, 0.2), (0.07, L - 0.3), (0.12, L - 0.12), (0.2, L), (0.17, L - 0.02), (0.05, L - 0.25), (0, L - 0.25)],
                    "chrome", seg=16, loc=(5.2 + s * 1.4, 1.75, zt + 0.12), rot=LATHE_Y)
        a.rbox("HornBase", (4.85, 1.3, zt - 0.25), (5.55, 1.6, zt + 0.1), "steel_dk", bev=0.04, seg=2)
        a.tube("MastPost", (0, 2.75, zt - 0.45), (0, 2.95, zt + 2.0), 0.08, 0.05, "chrome", seg=10)
        a.tube("MastFoot", (0, 2.1, zt - 0.5), (0, 2.78, zt - 0.4), 0.09, 0.08, "chrome", seg=10)
        a.lathe("MastLight", [(0, 0), (0.13, 0), (0.13, 0.3), (0, 0.3)], "frosted", seg=14, loc=(0, 2.95, zt + 2.0))
        a.lathe("MastCap", [(0, 0), (0.17, 0), (0.15, 0.08), (0, 0.12)], "black", seg=14, loc=(0, 2.95, zt + 2.28))


# ------------------------------------------------------------------ helms
def screen_unit(a, tag, cx, cy, w, h, kind):
    """Chartplotter in dash coordinates (x across, y up the slope, z out)."""
    a.rbox(f"Bez{tag}", (cx - w / 2, cy - h / 2, -0.05), (cx + w / 2, cy + h / 2, 0.09), "black", bev=0.035, seg=2)
    a.rbox(f"Scr{tag}", (cx - w / 2 + 0.07, cy - h / 2 + 0.07, 0.05), (cx + w / 2 - 0.07, cy + h / 2 - 0.07, 0.1), "screen", bev=0.008)
    x0, x1, y0, y1 = cx - w / 2 + 0.1, cx + w / 2 - 0.1, cy - h / 2 + 0.1, cy + h / 2 - 0.1
    z0, z1 = 0.09, 0.108
    if kind == "chart":   # sea with a coastline
        a.rbox(f"Sea{tag}", (x0, y0, z0), (x1, y1, z1), "tub_blue")
        bm = bmesh.new()
        pts = [(x0, y0), (x0 + 0.32 * (x1 - x0), y0), (x0 + 0.26 * (x1 - x0), y0 + 0.3 * (y1 - y0)), (x0 + 0.42 * (x1 - x0), y0 + 0.55 * (y1 - y0)),
               (x0 + 0.3 * (x1 - x0), y0 + 0.8 * (y1 - y0)), (x0 + 0.36 * (x1 - x0), y1), (x0, y1)]
        lo, hi = ([bm.verts.new((x, y, z)) for x, y in pts] for z in (z0, z1 + 0.006))
        bm.faces.new(hi)
        for i in range(7):
            bm.faces.new((lo[i], lo[(i + 1) % 7], hi[(i + 1) % 7], hi[i]))
        a._finish(f"Land{tag}", bm, "mailer_y")
        a.rbox(f"Course{tag}", (cx + 0.05, y0 + 0.06, z0), (cx + 0.08, y1 - 0.12, z1 + 0.006), "paper_w", rot=(0, 0, R(-24)))
    elif kind == "radar":
        rad = min(x1 - x0, y1 - y0) / 2 - 0.02
        for k in (1, 0.62):
            ring_tube(a, f"Rng{tag}{k}", rad * k, 0.012, "hose_green", loc=(cx, cy, z0 + 0.012), seg=24, sides=4)
        a.rbox(f"Sweep{tag}", (cx - 0.012, cy, z0), (cx + 0.012, cy + rad, z1 + 0.004), "hose_green", rot=(0, 0, 0))
        for dx, dy in ((0.35, 0.3), (-0.4, 0.1), (0.15, -0.5)):
            disc(a, f"Blip{tag}{dx}", 0.03, 0.025, "leaf_hl", loc=(cx + dx * rad, cy + dy * rad, z0), seg=8, bev=0.004)
    else:   # engine page: bars
        for k, f in enumerate((0.7, 0.72, 0.45, 0.5, 0.85)):
            xx = x0 + 0.08 + k * (x1 - x0 - 0.1) / 5
            a.rbox(f"Bar{tag}{k}", (xx, y0 + 0.06, z0), (xx + 0.09, y0 + 0.06 + f * (y1 - y0 - 0.12), z1), "c_yellow" if k == 4 else "swing_blue")


def gauge(a, tag, x, y, r=0.17, ang=40):
    ring_tube(a, f"GRim{tag}", r, 0.03, "chrome", loc=(x, y, 0.025), seg=16, sides=4)
    disc(a, f"GFace{tag}", r, 0.035, "black", loc=(x, y, 0), seg=16, bev=0)
    a.rbox(f"GNeedle{tag}", (x - 0.012, y - 0.03, 0.03), (x + 0.012, y + r * 0.8, 0.048), "orange")
    ob = a.parts[-1]
    ob.matrix_basis = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(R(ang), 4, "Z") @ Matrix.Translation((-x, -y, 0)) @ ob.matrix_basis


def throttles(a, x, y, base="blk_metal"):
    """Twin-lever binnacle on a level surface (x, y, 0)."""
    prof_x(a, f"Binn{x}", [(y - 0.36, -0.03), (y - 0.26, 0.24), (y, 0.36), (y + 0.26, 0.24), (y + 0.36, -0.03)], x - 0.2, x + 0.2, base, bev=0.04)
    for s, t in ((-1, 12), (1, 4)):
        e = Vector((x + s * 0.24, y - 0.68 * math.sin(R(t)), 0.16 + 0.68 * math.cos(R(t))))
        a.tube(f"Lev{x}{s}", (x + s * 0.17, y, 0.16), e, 0.035, 0.03, "chrome", seg=8)
        disc(a, f"Pivot{x}{s}", 0.1, 0.07, "chrome", loc=(x + s * 0.23 - 0.035, y, 0.16), rot=LATHE_X, seg=12)
        a.tube(f"Knob{x}{s}", e - Vector((0.07, 0, 0)), e + Vector((0.07, 0, 0)), 0.075, 0.075, "c_red" if s > 0 else "black", seg=10, cap_round=0.4)


def compass(a, x, y, z):
    a.lathe("CompBase", [(0, -0.05), (0.27, -0.05), (0.25, 0.08), (0.2, 0.14), (0, 0.14)], "black", seg=20, loc=(x, y, z))
    a.lathe("CompCard", [(0, 0.1), (0.17, 0.1), (0.15, 0.2), (0, 0.22)], "paper_w", seg=16, loc=(x, y, z))
    a.lathe("CompDome", smooth_profile([(0.2, 0.12), (0.2, 0.2), (0.14, 0.31), (0, 0.35)], 3) + [(0, 0.12)], "glass", seg=20, loc=(x, y, z))


def dash(a, y0, z0, y1, z1):
    """Matrix of a dash slope running up from (y0, z0) to (y1, z1); origin at the lower edge, z out."""
    return at(0, y0, z0, rx=math.degrees(math.atan2(z1 - z0, y1 - y0)))


def upper_helm(lib):
    with lib.asset("YachtUpperHelm", CAT, "Default", "Helmsman stands on the front (-Y) side; wheel included, at x = -2.1.") as a:
        hx, yf, yb = 4.2, -1.27, 1.27
        s0, s1 = (yf + 0.05, 2.75), (0.25, 3.62)
        prof_x(a, "Body", [(yf + 0.35, 0), (yf + 0.35, 0.3), (yf + 0.12, 0.45), (yf + 0.05, 2.55), s0, s1, (0.42, 3.9), (0.72, 3.92), (yb, 3.1),
                           (yb, 0)], -hx, hx, WHITE, bev=0.07, seg=2)
        prof_x(a, "Brow", [(0.12, 3.6), (0.02, 3.86), (0.3, 4.03), (0.8, 3.96), (yb - 0.02, 3.2), (yb - 0.12, 3.12), (0.5, 3.7)], -hx + 0.12, hx - 0.12, NAVY,
               bev=0.04)
        D = dash(a, *s0, *s1)
        L = math.hypot(s1[0] - s0[0], s1[1] - s0[1])
        with xform(a, D):
            a.rbox("Fascia", (-hx + 0.2, 0.08, -0.05), (hx - 0.2, L - 0.12, 0.03), "panel_dk", bev=0.02)
        with xform(a, D @ at(0, 0, 0.03)):
            screen_unit(a, "A", -2.1, 0.92, 1.7, 0.98, "chart")
            screen_unit(a, "B", 0.55, 0.85, 1.6, 1.1, "radar")
            for k, (x, y, g) in enumerate(((-3.4, 1.05, 40), (-3.4, 0.55, -30), (-0.75, 1.05, 60), (-0.75, 0.55, 10))):
                gauge(a, k, x, y, ang=g)
            for k in range(6):
                a.rbox(f"Sw{k}", (1.75 + 0.27 * k, 0.95, -0.01), (1.93 + 0.27 * k, 1.25, 0.07), "black" if k != 5 else "c_red", bev=0.02)
                disc(a, f"SwLed{k}", 0.025, 0.03, "leaf_hl", loc=(1.84 + 0.27 * k, 0.82, -0.005), seg=8, bev=0)
            a.rbox("Vhf", (1.8, 0.25, -0.02), (3.1, 0.68, 0.12), "black", bev=0.03, seg=2)
            a.rbox("VhfLcd", (2.2, 0.33, 0.1), (2.75, 0.6, 0.13), "ceramic_sage", bev=0.005)
            disc(a, "VhfKnob", 0.08, 0.1, "steel_dk", loc=(1.98, 0.46, 0.1), seg=12)
        # throttle shelf to the wheel's right
        a.rbox("Shelf", (-0.95, yf - 0.32, 2.42), (0.35, yf + 0.4, 2.62), WHITE, bev=0.07, seg=2)
        with xform(a, at(0, 0, 2.62)):
            throttles(a, -0.3, yf + 0.02)
        # wheel: tilted three-spoke destroyer wheel
        W = at(-2.1, yf + 0.06, 2.72, rx=62)
        with xform(a, W):
            a.tube("Column", (0, 0, -0.15), (0, 0, 0.42), 0.16, 0.12, "blk_metal", seg=14)
            ring_tube(a, "Rim", 0.78, 0.075, NAVY, loc=(0, 0, 0.42), seg=32, sides=8)
            a.lathe("Hub", [(0, 0.3), (0.2, 0.3), (0.22, 0.42), (0.12, 0.52), (0, 0.54)], "chrome", seg=18)
            for k in range(3):
                t = R(90 + 120 * k)
                d, p = Vector((math.cos(t), math.sin(t), 0)), Vector((-math.sin(t), math.cos(t), 0))
                loft(a, f"Spoke{k}", [[tuple(d * r + p * (w * sx) + Vector((0, 0, 0.42 + 0.02 * sz))) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                                      for r, w in ((0.1, 0.12), (0.42, 0.07), (0.8, 0.09))], "chrome")
        compass(a, -2.1, 0.55, 3.98)
        panel(a, "Locker", 0.75, 3.75, 0.6, 2.35, yf + 0.1, WHITE, t=0.04)
        latch(a, "LockerLatch", 1.0, yf + 0.06, 1.5)
        panel(a, "Kick", -3.6, -0.6, 0.6, 1.9, yf + 0.1, NAVY, t=0.03)
        a.rbox("FootTread", (-3.3, yf - 0.02, 0.5), (-0.9, yf + 0.3, 0.6), TEAK, bev=0.03)


def main_helm(lib):
    with lib.asset("YachtHelmConsole", CAT, "Box", "Lower helm. YachtShipsWheel mounts on the boss at x = -0.67.") as a:
        hx, yf, yb = 4.2, -0.97, 0.97
        s0, s1 = (yf, 3.1), (0.2, 3.86)
        prof_x(a, "Plinth", [(yf + 0.3, 0), (yf + 0.3, 0.4), (yb, 0.4), (yb, 0)], -hx + 0.05, hx - 0.05, "wood_dk", bev=0.02)
        prof_x(a, "Body", [(yf + 0.05, 0.34), (yf + 0.05, 2.95), (yb, 2.95), (yb, 0.34)], -hx, hx, "teak", bev=0.05)
        prof_x(a, "Dash", [(yf - 0.03, 2.86), (yf - 0.03, 3.04), s0, s1, (0.34, 4.12), (0.6, 4.2), (yb, 4.02), (yb, 2.86)], -hx - 0.02, hx + 0.02, "panel_dk",
               bev=0.06)
        a.rbox("Nosing", (-hx - 0.04, yf - 0.09, 2.84), (hx + 0.04, yf + 0.04, 3.02), "teak", bev=0.05, seg=3)
        L = math.hypot(s1[0] - s0[0], s1[1] - s0[1])
        with xform(a, dash(a, *s0, *s1)):
            screen_unit(a, "A", -1.75, 0.78, 1.55, 1.0, "chart")
            screen_unit(a, "B", 0.05, 0.78, 1.55, 1.0, "radar")
            screen_unit(a, "C", 1.62, 0.78, 1.2, 1.0, "bars")
            for k, (x, y, g) in enumerate(((-3.7, 1.02, 45), (-3.25, 1.02, 30), (-2.8, 1.02, -20), (-3.7, 0.55, 70), (-3.25, 0.55, -50), (-2.8, 0.55, 5))):
                gauge(a, k, x, y, ang=g)
            for r in range(2):
                for k in range(5):
                    a.rbox(f"Sw{r}{k}", (2.55 + 0.29 * k, 0.45 + 0.42 * r, -0.03), (2.74 + 0.29 * k, 0.75 + 0.42 * r, 0.07),
                           "c_red" if (r, k) == (1, 4) else "plastic_g", bev=0.02)
        # binnacle shelf and joystick, right of the wheel; compass on the brow
        a.rbox("Shelf", (0.85, yf - 0.22, 2.86), (2.55, yf + 0.3, 3.08), "panel_dk", bev=0.06, seg=2)
        with xform(a, at(0, 0, 3.08)):
            throttles(a, 1.3, yf + 0.1)
            disc(a, "JoyBase", 0.17, 0.08, "black", loc=(2.1, yf + 0.05, -0.02))
            a.tube("Joy", (2.1, yf + 0.05, 0.04), (2.1, yf + 0.0, 0.3), 0.045, 0.06, "black", seg=10, cap_round=0.9)
        compass(a, -0.67, 0.52, 4.18)
        a.lathe("WheelBoss", [(0, -0.05), (0.42, -0.05), (0.42, 0.04), (0.3, 0.1), (0, 0.1)], "brass", seg=24, loc=(-0.67, yf + 0.04, 2.3), rot=LATHE_Y)
        # vhf handset with curly cord on the port end
        for i, (x0, x1) in enumerate(((-3.95, -2.55), (-2.45, -1.15), (0.0, 1.9), (2.0, 3.95))):
            panel(a, f"Door{i}", x0, x1, 0.55, 2.7, yf + 0.05, "teak", t=0.05)
            z = 2.4
            disc(a, f"Ring{i}", 0.11, 0.04, "brass", loc=(x1 - 0.25, yf + 0.01, z), rot=LATHE_Y, seg=14)
            disc(a, f"RingIn{i}", 0.07, 0.05, "wood_dk", loc=(x1 - 0.25, yf + 0.005, z), rot=LATHE_Y, seg=12, bev=0)
        a.rbox("Vhf", (3.0, yf - 0.13, 2.5), (3.75, yf + 0.06, 2.8), "black", bev=0.03, seg=2)


def ships_wheel(lib):
    """Origin: centre of the rim plane; the shaft runs back (+Y) into the console boss."""
    with lib.asset("YachtShipsWheel", CAT, "Hull", "Mounts on YachtHelmConsole.") as a:
        Rr, n = 0.72, 8
        prof = [(Rr - 0.09, -0.06), (Rr - 0.06, -0.085), (Rr + 0.06, -0.085), (Rr + 0.09, -0.06), (Rr + 0.09, 0.06), (Rr + 0.06, 0.085), (Rr - 0.06, 0.085),
                (Rr - 0.09, 0.06)]
        a.lathe("Rim", prof, "teak", seg=40, rot=LATHE_Y, closed=True)
        for s in (-1, 1):
            ring_tube(a, f"Inlay{s}", Rr, 0.02, "brass", loc=(0, s * 0.085, 0), rot=LATHE_Y, seg=40, sides=4)
        spoke = [(0.055, 0.14), (0.075, 0.24), (0.045, 0.36), (0.07, 0.5), (0.055, 0.66)] + \
            smooth_profile([(0.045, 0.8), (0.05, 0.86), (0.075, 0.98), (0.06, 1.1), (0.0, 1.15)], 2)
        for k in range(n):
            a.lathe(f"Spoke{k}", [(0, 0.14)] + spoke, "teak", seg=8, rot=(0, R(360 * k / n), 0))
        a.lathe("KingSpoke", [(0.05, 0.86), (0.09, 0.87), (0.09, 0.93), (0.05, 0.94)], "brass", seg=12, closed=True)
        a.lathe("Hub", [(0, -0.12), (0.24, -0.12), (0.27, -0.08), (0.27, 0.08), (0.24, 0.12), (0.12, 0.17), (0, 0.18)], "wood_dk", seg=24, rot=LATHE_Y)
        a.lathe("Cap", [(0, 0.1), (0.15, 0.1), (0.15, 0.17), (0.09, 0.22), (0, 0.23)], "brass", seg=20, rot=LATHE_Y)
        a.tube("Shaft", (0, 0.05, 0), (0, 0.55, 0), 0.09, 0.09, "steel", seg=14)
        a.lathe("Collar", [(0, 0), (0.17, 0), (0.14, 0.12), (0, 0.12)], "brass", seg=18, loc=(0, 0.5, 0), rot=LATHE_Y)


def helm_chair(lib, name, sw, pipe, tall):
    with lib.asset(name, CAT, "Hull", "Pedestal helm chair.") as a:
        a.lathe("Foot", [(0, 0), (0.8, 0), (0.82, 0.05), (0.72, 0.12), (0.3, 0.2), (0.24, 0.34), (0, 0.34)], "chrome", seg=28)
        bolts(a, "FB", [(0.69 * math.cos(R(t)), 0.69 * math.sin(R(t)), 0.1) for t in range(30, 360, 60)], h=0.05)
        a.tube("Post", (0, 0, 0.2), (0, 0, 1.75), 0.18, 0.18, "chrome", seg=18)
        a.tube("Sleeve", (0, 0, 1.0), (0, 0, 1.72), 0.24, 0.24, "steel_dk", seg=18)
        a.rbox("Slide", (-0.6, -0.7, 1.68), (0.6, 0.7, 1.86), "blk_metal", bev=0.04)
        a.rbox("Pan", (-1.05, -1.0, 1.82), (1.05, 0.95, 2.02), WHITE, bev=0.08, seg=2)
        # foot rest: hoop from the post
        sweep(a, "RestHoop", [(-0.05, 0, 0.8), (-0.75, -0.6, 0.78), (-0.72, -1.1, 0.78), (0.0, -1.2, 0.78), (0.72, -1.1, 0.78), (0.75, -0.6, 0.78),
                             (0.05, 0, 0.8)], 0.05, "chrome", res=4)
        a.rbox("RestTread", (-0.6, -1.25, 0.8), (0.6, -0.98, 0.88), TEAK, bev=0.03, seg=2)
        cushion(a, "Seat", (-1.0, -0.85, 1.98), (1.0, 0.8, 2.42), sw=sw, pipe=pipe, n=(3, 3, 1), r=0.15)
        cushion(a, "Bolster", (-1.0, -1.2, 2.02), (1.0, -0.72, 2.5), sw=sw, pipe=pipe, n=(3, 1, 1), r=0.2, crown=0.04)
        # back: shell plus three channels
        H = 2.0 if tall else 1.45
        tilt = 9
        with xform(a, at(0, 0.62, 2.25, rx=-0) @ Matrix.Rotation(R(-tilt), 4, "X")):
            with xform(a, at(0, 0.5, 0, rx=90)):
                slab(a, "Shell", 0.99, H / 2 + 0.2, 0.3, 0.0, 0.2, WHITE, bev=0.07, c=(0, H / 2 - 0.16))
                slab(a, "ShellRib", 0.62, H / 2 - 0.12, 0.2, -0.07, 0.05, WHITE, bev=0.04, c=(0, H / 2 - 0.1))
            n = 3
            h = H / n
            for k in range(n):
                w = 0.92 - (0.04 if k == n - 1 else 0)
                cushion(a, f"Back{k + 1}", (-w, 0.12 - h / 2 + 0.01, h * (k + 0.5) - 0.24), (w, 0.12 + h / 2 - 0.01, h * (k + 0.5) + 0.24),
                        sw=sw, pipe=pipe, n=(3, 1, 1), rot=(R(90), 0, 0), r=0.16, crown=0.05)
            if tall:
                for s in (-1, 1):
                    a.tube(f"HeadPost{s}", (s * 0.3, 0.38, H - 0.2), (s * 0.3, 0.32, H + 0.35), 0.04, 0.04, "chrome", seg=8)
                cushion(a, "Head", (-0.6, 0.2 - 0.26, H + 0.36 - 0.17), (0.6, 0.2 + 0.26, H + 0.36 + 0.17), sw=sw, pipe=pipe, n=(3, 1, 1), rot=(R(90), 0, 0), r=0.14, crown=0.04)
        for s in (-1, 1):   # arm rests on bent brackets
            sweep(a, f"ArmTube{s}", [(s * 0.9, 0.55, 1.95), (s * 1.18, 0.55, 2.1), (s * 1.2, 0.5, 2.95), (s * 1.2, -0.1, 3.02)], 0.055, "chrome", res=4)
            slab(a, f"CleanArm{'R' if s > 0 else 'L'}", 0.17, 0.72, 0.15, 3.0, 3.17, sw, bev=0.05, c=(s * 1.2, -0.05))


def chart_table(lib):
    with lib.asset("YachtChartTable", CAT, "Box", "Stand-up chart table, chart laid out.") as a:
        hx, yf, yb = 1.69, -1.83, 1.83
        a.rbox("Toe", (-hx + 0.08, yf + 0.25, 0), (hx - 0.08, yb, 0.36), "wood_dk")
        prof_x(a, "Body", [(yf + 0.1, 0.32), (yf + 0.1, 2.92), (yb, 3.22), (yb, 0.32)], -hx + 0.05, hx - 0.05, "teak", bev=0.04)
        for k in range(4):
            z = 1.62 + 0.31 * k
            panel(a, f"Drawer{k}", -hx + 0.18, hx - 0.18, z, z + 0.27, yf + 0.1, "teak", t=0.06, bev=0.025)
            for s in (-1, 1):
                a.rbox(f"Pull{k}{s}", (s * 0.8 - 0.16, yf - 0.02, z + 0.09), (s * 0.8 + 0.16, yf + 0.06, z + 0.17), "brass", bev=0.025, seg=2)
        for s in (-1, 1):
            x0, x1 = (0.02, hx - 0.18) if s > 0 else (-hx + 0.18, -0.02)
            panel(a, f"Door{s}", x0, x1, 0.45, 1.54, yf + 0.1, "teak", t=0.06, bev=0.025)
            disc(a, f"Knob{s}", 0.07, 0.12, "brass", loc=(s * 0.2, yf + 0.05, 1.05), rot=LATHE_Y, seg=12)
        T = at(0, 0, 3.12, rx=math.degrees(math.atan2(0.3, 3.56)))
        with xform(a, T):
            a.rbox("Top", (-hx, yf, -0.06), (hx, yb, 0.08), "teak", bev=0.035, seg=2)
            for n, lo, hi in (("F", (-hx, yf, 0.05), (hx, yf + 0.13, 0.2)), ("B", (-hx, yb - 0.13, 0.05), (hx, yb, 0.2)),
                              ("L", (-hx, yf + 0.05, 0.05), (-hx + 0.13, yb - 0.05, 0.2)), ("R", (hx - 0.13, yf + 0.05, 0.05), (hx, yb - 0.05, 0.2))):
                a.rbox("Fid" + n, lo, hi, "wood_dk", bev=0.03, seg=2)
            a.rbox("Chart", (-1.4, -1.45, 0.07), (1.4, 1.15, 0.095), "paper_w", rot=(0, 0, R(2)))
            a.rbox("ChartSea", (-1.28, -1.33, 0.08), (1.28, 1.03, 0.1), "hyd_blue", rot=(0, 0, R(2)))
            bm = bmesh.new()
            pts = [(-1.25, -0.2), (-0.8, -0.1), (-0.55, 0.25), (-0.65, 0.5), (-0.2, 0.62), (0.1, 0.98), (-1.28, 1.0)]
            isl = [(0.45, -0.7), (0.75, -0.85), (0.95, -0.6), (0.8, -0.35), (0.55, -0.4)]
            for P in (pts, isl):
                lo, hi = ([bm.verts.new((x, y, z)) for x, y in P] for z in (0.08, 0.106))
                bm.faces.new(hi)
                for i in range(len(P)):
                    bm.faces.new((lo[i], lo[(i + 1) % len(P)], hi[(i + 1) % len(P)], hi[i]))
            a._finish("Land", bm, "mailer_y")
            for k, (x, y, ln, t) in enumerate(((0.05, -0.55, 1.3, 28), (0.62, 0.1, 0.9, -35))):
                a.rbox(f"Course{k}", (x - ln / 2, y - 0.012, 0.095), (x + ln / 2, y + 0.012, 0.108), "c_red", rot=(0, 0, R(t)))
            ring_tube(a, "Rose", 0.24, 0.014, "post_blue", loc=(0.85, 0.65, 0.1), seg=20, sides=4)
            for t in (0, 90):
                a.rbox(f"RoseBar{t}", (0.63, 0.638, 0.095), (1.07, 0.662, 0.112), "post_blue", rot=(0, 0, R(t)))
            # parallel rules and brass dividers
            for k in range(2):
                a.rbox(f"Rule{k}", (-1.0, -1.02 + 0.17 * k, 0.1), (0.2, -0.88 + 0.17 * k, 0.13), "wood_dk" if k else "wood_dk", bev=0.01, rot=(0, 0, R(9)))
            for x in (-0.8, 0.0):
                a.rbox(f"RuleLink{x}", (x - 0.03, -0.99, 0.125), (x + 0.03, -0.77, 0.145), "brass", rot=(0, 0, R(9)))
            for s in (-1, 1):
                a.tube(f"Div{s}", (0.35, 0.12, 0.14), (0.35 + s * 0.13, -0.3, 0.115), 0.025, 0.008, "brass", seg=6)
            disc(a, "DivPivot", 0.045, 0.06, "brass", loc=(0.35, 0.13, 0.1), seg=10)
        # gooseneck chart lamp at the back corner
        disc(a, "LampBase", 0.17, 0.07, "brass", loc=(1.35, 1.5, 3.3))
        sweep(a, "LampNeck", [(1.35, 1.5, 3.33), (1.35, 1.55, 4.0), (1.2, 1.35, 4.42), (0.9, 1.0, 4.36)], 0.035, "brass", res=4)
        a.lathe("LampShade", [(0.03, 0.2), (0.08, 0.2), (0.22, -0.1), (0.2, -0.1), (0.06, 0.16), (0.03, 0.16)], "brass", seg=18, loc=(0.86, 0.95, 4.3), rot=(R(-25), R(25), 0),
                closed=True)
        a.lathe("LampBulb", smooth_profile([(0, 0.16), (0.06, 0.12), (0.08, 0.02), (0, -0.05)], 2), "shade", seg=10, loc=(0.86, 0.95, 4.3), rot=(R(-25), R(25), 0))


# ------------------------------------------------------------------ engine room
def diesel(lib):
    """Long axis X; +X = gearbox and shaft (aft), -X = belts; service side = -Y."""
    with lib.asset("YachtDieselEngine", CAT, "Box", "Gearbox end = +X.") as a:
        BL, HD = "plastic_g", WHITE
        for s in (-1, 1):
            a.rbox(f"Bearer{s}", (-4.4, s * 1.45 - 0.2, 0), (4.4, s * 1.45 + 0.2, 0.62), WHITE, bev=0.05, seg=2)
            for x in (-2.7, 1.9):
                a.rbox(f"Mount{s}{x}", (x - 0.35, s * 1.45 - 0.19, 0.6), (x + 0.35, s * 1.45 + 0.19, 0.7), "steel_dk", bev=0.02)
                disc(a, f"Rubber{s}{x}", 0.18, 0.2, "rubber", loc=(x, s * 1.45, 0.68), seg=12, bev=0)
                a.rbox(f"Arm{s}{x}", (x - 0.22, min(s * 0.8, s * 1.65), 0.86), (x + 0.22, max(s * 0.8, s * 1.65), 1.0), "blk_metal", bev=0.03)
                a.tube(f"Stud{s}{x}", (x, s * 1.45, 0.9), (x, s * 1.45, 1.14), 0.06, 0.06, "chrome", seg=6)
        a.rbox("Cross", (-0.4, -1.5, 0.05), (0.2, 1.5, 0.3), WHITE, bev=0.03)
        prof_x(a, "Sump", [(-0.5, 0.36), (0.5, 0.36), (0.82, 0.95), (0.82, 1.12), (-0.82, 1.12), (-0.82, 0.95)], -2.9, 2.0, "blk_metal", bev=0.05)
        prof_x(a, "Block", [(-0.95, 1.08), (0.95, 1.08), (0.95, 1.5), (0.8, 1.62), (0.8, 2.42), (-0.8, 2.42), (-0.8, 1.62), (-0.95, 1.5)], -3.1, 2.25, BL, bev=0.05)
        for k in range(6):   # cylinder bays, head, rocker covers with bolts
            x = -2.62 + 0.86 * k
            for s in (-1, 1):
                a.rbox(f"Bay{k}{s}", (x - 0.3, s * 0.82 - 0.06, 1.68), (x + 0.3, s * 0.82 + 0.06, 2.3), BL, bev=0.05)
            a.rbox(f"Cover{k}", (x - 0.4, -0.55, 2.66), (x + 0.4, 0.55, 3.02), HD, bev=0.12, seg=2)
            bolts(a, f"CB{k}", [(x, 0, 3.01)], r=0.05, h=0.05)
        a.rbox("Head", (-3.08, -0.72, 2.38), (2.2, 0.72, 2.72), BL, bev=0.04)
        # inlet side (-Y): aftercooler, filters, ECU, loom
        a.lathe("Cooler", [(0, 0), (0.24, 0), (0.33, 0.12), (0.33, 0.2), (0.28, 0.26), (0.28, 2.84), (0.33, 2.9), (0.33, 2.98), (0.24, 3.1), (0, 3.1)], HD, seg=18,
                loc=(-2.6, -1.12, 2.4), rot=LATHE_X)
        for k in range(3):
            x = -2.05 + 1.1 * k
            a.tube(f"Inlet{k}", (x, -1.1, 2.42), (x, -0.6, 2.55), 0.13, 0.13, HD, seg=10)
        for k, (x, c) in enumerate(((-1.9, "c_yellow"), (-1.35, "c_yellow"), (-0.6, "sea_navy"))):
            a.lathe(f"Filter{k}", [(0, 0), (0.19, 0), (0.22, 0.05), (0.22, 0.62), (0.18, 0.68), (0, 0.68)], c, seg=16, loc=(x, -1.1, 1.18))
            a.rbox(f"FilterHead{k}", (x - 0.2, -1.3, 1.82), (x + 0.2, -0.75, 1.98), "blk_metal", bev=0.03)
        a.rbox("Ecu", (0.25, -1.05, 1.5), (1.45, -0.75, 2.05), "black", bev=0.04, seg=2)
        for k in range(4):
            a.rbox(f"EcuFin{k}", (0.35, -1.1, 1.57 + 0.12 * k), (1.1, -1.0, 1.61 + 0.12 * k), "black")
        sweep(a, "Loom", [(1.4, -0.95, 1.9), (1.75, -0.98, 2.15), (1.5, -0.85, 2.62), (0.2, -0.8, 2.72), (-2.4, -0.8, 2.72), (-3.0, -0.8, 2.3)], 0.05, "rubber", res=3)
        sweep(a, "Dipstick", [(-0.1, -0.92, 1.3), (-0.12, -1.05, 1.8), (-0.05, -1.45, 2.1), (-0.05, -1.5, 2.3)], 0.03, "steel", res=3)
        ring_tube(a, "DipRing", 0.08, 0.025, "c_yellow", loc=(-0.05, -1.5, 2.38), rot=LATHE_X, seg=8, sides=4)
        # exhaust side (+Y): manifold, turbo, riser
        a.tube("Manifold", (-2.8, 1.05, 2.45), (1.7, 1.05, 2.45), 0.2, 0.24, "blk_metal", seg=14, cap_round=0.5)
        for k in range(6):
            x = -2.62 + 0.86 * k
            a.tube(f"Run{k}", (x, 0.6, 2.55), (x, 1.05, 2.45), 0.13, 0.13, "blk_metal", seg=8)
        a.lathe("TurboT", smooth_profile([(0, 0), (0.25, 0.0), (0.46, 0.14), (0.48, 0.32), (0.3, 0.5), (0.18, 0.6), (0.18, 0.75)], 1) + [(0, 0.75)], "blk_metal", seg=20,
                loc=(1.5, 1.02, 3.0), rot=LATHE_X)
        a.lathe("TurboC", smooth_profile([(0, 0), (0.28, 0.0), (0.45, 0.12), (0.45, 0.28), (0.25, 0.42)], 1) + [(0.25, 0.55), (0, 0.55)], "steel", seg=20,
                loc=(1.45, 1.02, 3.0), rot=(0, R(-90), 0))
        a.tube("TurboUp", (1.7, 1.03, 2.5), (1.75, 1.02, 2.85), 0.18, 0.18, "blk_metal", seg=12)
        a.lathe("AirFilter", [(0, 0), (0.34, 0), (0.38, 0.05), (0.38, 0.75), (0.34, 0.8), (0, 0.8)], "sea_navy", seg=20, loc=(0.92, 1.02, 3.0), rot=(0, R(-90), 0))
        for k in range(3):
            ring_tube(a, f"AirRib{k}", 0.385, 0.025, "steel_dk", loc=(0.75 - 0.21 * k, 1.02, 3.0), rot=LATHE_X, seg=16, sides=4)
        sweep(a, "Riser", [(2.2, 1.02, 3.0), (2.75, 1.02, 3.1), (3.2, 1.05, 3.42), (3.65, 1.1, 3.2), (3.95, 1.15, 2.5), (4.05, 1.2, 0.95)], 0.24, "steel_dk", res=3, sides=10)
        for p, rt in (((3.9, 1.14, 2.62), (0, R(168), 0)), ((4.04, 1.19, 1.35), (0, R(177), 0))):
            ring_tube(a, f"Clamp{p[2]}", 0.25, 0.035, "chrome", loc=p, rot=rt, seg=14, sides=4)
        a.lathe("WaterLock", [(0, 0), (0.42, 0), (0.45, 0.05), (0.45, 0.9), (0.36, 1.02), (0, 1.02)], "black", seg=20, loc=(4.05, 1.2, 0))
        # belt end (-X): expansion tank, pulleys, belt, alternator
        a.lathe("Tank", [(0, 0), (0.3, 0), (0.42, 0.1), (0.42, 1.7), (0.3, 1.8), (0, 1.8)], HD, seg=16, loc=(-3.25, 0.9, 2.72), rot=LATHE_Y)
        a.rbox("TankFoot", (-3.5, -0.6, 2.1), (-2.95, 0.6, 2.5), BL, bev=0.04)
        disc(a, "TankCap", 0.16, 0.14, "chrome", loc=(-3.25, 0.35, 3.1), seg=14)
        a.rbox("TimingCase", (-3.35, -0.72, 0.9), (-3.05, 0.72, 2.35), HD, bev=0.1, seg=3)
        pul = [(0.0, 1.15, 0.46), (0.05, 1.95, 0.3), (-0.95, 1.75, 0.2)]
        for k, (y, z, r) in enumerate(pul):
            a.lathe(f"Pul{k}", [(0, 0), (r + 0.03, 0.02), (r - 0.03, 0.08), (r + 0.03, 0.14), (r * 0.6, 0.16), (r * 0.5, 0.1), (0, 0.1)], "steel_dk",
                    seg=16, loc=(-3.45, y, z), rot=(0, R(-90), 0))
            a.tube(f"PulS{k}", (-3.5, y, z), (-3.2, y, z), 0.12, 0.12, "steel", seg=10)
        # belt: hull of the pulley circles
        circ = [Vector((y + (r + 0.02) * math.cos(R(t)), z + (r + 0.02) * math.sin(R(t)))) for y, z, r in pul for t in range(0, 360, 30)]
        circ.sort(key=lambda v: (v.x, v.y))

        def half(pts):
            out = []
            for p in pts:
                while len(out) > 1 and (out[-1] - out[-2]).cross(p - out[-1]) <= 0:
                    out.pop()
                out.append(p)
            return out
        lo, up = half(circ), half(circ[::-1])
        belt = lo[:-1] + up[:-1]
        cen = sum(belt, Vector((0, 0))) / len(belt)
        rg = []
        for p in belt:
            d = (p - cen).normalized() * 0.045
            rg.append([(-3.58, p.x, p.y), (-3.58, p.x + d.x, p.y + d.y), (-3.47, p.x + d.x, p.y + d.y), (-3.47, p.x, p.y)])
        loft(a, "Belt", rg, "rubber", closed=True)
        a.lathe("Alternator", [(0, 0), (0.24, 0), (0.33, 0.06), (0.33, 0.48), (0.24, 0.56), (0, 0.56)], "steel", seg=18, loc=(-3.38, -0.95, 1.75), rot=LATHE_X)
        a.rbox("AltArm", (-3.3, -0.95, 1.55), (-3.0, -0.6, 1.7), "blk_metal", bev=0.02)
        sweep(a, "HoseA", [(-3.3, 0.6, 2.4), (-3.45, 0.85, 2.0), (-3.4, 0.95, 1.4), (-2.9, 0.85, 1.25)], 0.11, "rubber", res=4)
        # bell housing, gearbox, shaft
        a.lathe("Bell", [(0, 0), (1.0, 0), (1.0, 0.12), (0.92, 0.18), (0.72, 0.7), (0.72, 0.8), (0, 0.8)], BL, seg=28, loc=(2.2, 0, 1.62), rot=LATHE_X)
        bolts(a, "BB", [(2.36, 0.95 * math.cos(R(t)), 1.62 + 0.95 * math.sin(R(t))) for t in range(0, 360, 45)], rot=LATHE_X, r=0.05)
        a.rbox("Gearbox", (2.9, -0.68, 0.72), (4.0, 0.68, 2.22), HD, bev=0.12, seg=3)
        for k in range(4):
            a.rbox(f"GRib{k}", (3.1 + 0.2 * k, -0.73, 0.95), (3.17 + 0.2 * k, 0.73, 2.0), HD, bev=0.02)
        a.rbox("GTop", (3.1, -0.3, 2.18), (3.75, 0.3, 2.36), "steel_dk", bev=0.04)
        for r, x0, x1, sw in ((0.42, 3.95, 4.12, "steel_dk"), (0.42, 4.14, 4.3, "steel"), (0.15, 4.1, 6.0, "chrome")):
            a.tube(f"Out{x0}", (x0, 0, 1.0), (x1, 0, 1.0), r, r, sw, seg=20)
        bolts(a, "FlB", [(4.3, 0.31 * math.cos(R(t)), 1.0 + 0.31 * math.sin(R(t))) for t in range(0, 360, 60)], rot=LATHE_X, r=0.05)
        # shaft bearing block on the hull
        prof_x(a, "Bearing", [(-0.55, 0), (0.55, 0), (0.5, 0.15), (0.32, 0.5), (0.32, 1.2), (0.2, 1.36), (-0.2, 1.36), (-0.32, 1.2), (-0.32, 0.5), (-0.5, 0.15)], 5.35, 5.75, "blk_metal",
               bev=0.03)


def generator(lib):
    with lib.asset("YachtGenerator", CAT, "Box", "Marine genset in a sound shield; service side = front.") as a:
        hx, hy = 2.7, 1.65
        for sx in (-1, 1):
            for sy in (-1, 1):
                disc(a, f"Foot{sx}{sy}", 0.22, 0.24, "rubber", loc=(sx * 2.0, sy * 1.2, 0), seg=14)
        a.rbox("Tray", (-2.45, -1.55, 0.2), (2.45, 1.55, 0.5), "blk_metal", bev=0.05, seg=2)
        slab(a, "Shield", 2.4, 1.5, 0.28, 0.46, 3.0, WHITE, bev=0.12, n=4)
        for z, sw in ((2.42, "sea_navy"),):
            frame(a, "Stripe", 2.425, 1.525, 0.3, 0.1, z, z + 0.2, sw, bev=0.01)
        # front: two lift-off panels with quarter-turn latches, louvres, control panel
        for i, (x0, x1) in enumerate(((-2.1, 0.35), (0.45, 2.1))):
            panel(a, f"Panel{i}", x0, x1, 0.62, 2.3, -1.5, WHITE, t=0.05, bev=0.03)
            for x in (x0 + 0.18, x1 - 0.18):
                latch(a, f"PL{i}{x}", x, -1.55, 2.1)
        for k in range(7):
            z = 0.85 + 0.17 * k
            a.rbox(f"Lou{k}", (-1.75, -1.62, z), (0.0, -1.53, z + 0.09), "steel_dk", bev=0.015, rot=(R(-20), 0, 0))
        a.rbox("Ctl", (0.75, -1.6, 1.35), (1.8, -1.5, 2.0), "panel_dk", bev=0.03, seg=2)
        a.rbox("CtlLcd", (0.85, -1.62, 1.68), (1.35, -1.58, 1.9), "ceramic_sage", bev=0.006)
        for k in range(3):
            disc(a, f"Btn{k}", 0.05, 0.04, ("c_green", "c_yellow", "plastic_g")[k], loc=(0.93 + 0.17 * k, -1.59, 1.5), rot=LATHE_Y, seg=10, bev=0.01)
        disc(a, "EStopRing", 0.14, 0.03, "c_yellow", loc=(1.58, -1.59, 1.72), rot=LATHE_Y, seg=16, bev=0.005)
        disc(a, "EStop", 0.1, 0.1, "c_red", loc=(1.58, -1.61, 1.72), rot=LATHE_Y, seg=16)
        for s in (-1, 1):
            sweep(a, f"Lift{s}", [(s * 1.3 - 0.22, 0, 2.95), (s * 1.3 - 0.2, 0, 3.2), (s * 1.3, 0, 3.3), (s * 1.3 + 0.2, 0, 3.2), (s * 1.3 + 0.22, 0, 2.95)], 0.05, "chrome", res=4)
        disc(a, "FillCap", 0.24, 0.14, "black", loc=(0, 0.6, 2.97), seg=18)
        # hoses out of the +X end
        for k, (y, z, r, sw) in enumerate(((0.75, 1.9, 0.2, "steel_dk"), (-0.2, 1.4, 0.1, "rubber"), (-0.6, 1.1, 0.07, "c_red"))):
            disc(a, f"Port{k}", r + 0.08, 0.1, "chrome", loc=(2.37, y, z), rot=LATHE_X, seg=16)
            sweep(a, f"Hose{k}", [(2.4, y, z), (2.58, y, z - 0.03), (2.68 - r * 0.4, y, z - 0.3), (2.68 - r * 0.4, y, 0.7), (2.68 - r * 0.4, y, 0.02)], r, sw, res=4)


def fuel_tank(lib):
    with lib.asset("YachtFuelTank", CAT, "Box") as a:
        hx, hy = 4.8, 1.5
        for x in (-3.6, 0, 3.6):
            a.rbox(f"Cradle{x}", (x - 0.25, -hy + 0.02, 0), (x + 0.25, hy - 0.02, 0.3), WHITE, bev=0.04, seg=2)
        prof_x(a, "Tank", [(-1.1, 0.25), (1.1, 0.25), (1.42, 0.55), (1.42, 2.3), (1.1, 2.62), (-1.1, 2.62), (-1.42, 2.3), (-1.42, 0.55)], -hx + 0.05, hx - 0.05, "steel", bev=0.1, seg=3)

        def band(role, x, w, off, sw):
            pts = [(-1.1, 0.25), (1.1, 0.25), (1.42, 0.55), (1.42, 2.3), (1.1, 2.62), (-1.1, 2.62), (-1.42, 2.3), (-1.42, 0.55)]
            c = Vector((0, 1.435))
            o = [(y * (1 + off / 1.42), c.y + (z - c.y) * (1 + off / 1.19)) for y, z in pts]
            prof_x(a, role, o, x - w, x + w, sw, bev=0.02, seg=1)
        for k, x in enumerate((-1.8, 1.8)):
            band(f"Weld{k}", x, 0.05, 0.02, "steel_dk")
        for k, x in enumerate((-3.6, 0, 3.6)):
            band(f"Strap{k}", x, 0.13, 0.045, "blk_metal")
            a.rbox(f"Buckle{k}", (x - 0.18, -1.53, 1.25), (x + 0.18, -1.42, 1.6), "chrome", bev=0.03)
        for k, x in enumerate((-2.7, 0.95)):   # inspection plates
            disc(a, f"Plate{k}", 0.6, 0.09, "steel_dk", loc=(x, 0, 2.58), seg=24)
            bolts(a, f"PB{k}", [(x + 0.5 * math.cos(R(t)), 0.5 * math.sin(R(t)), 2.66) for t in range(0, 360, 60)], sw="chrome", r=0.05)
        a.lathe("FillNeck", [(0, 0), (0.3, 0), (0.3, 0.06), (0.2, 0.1), (0.2, 0.3), (0, 0.3)], "chrome", seg=18, loc=(2.8, 0.5, 2.58))
        sweep(a, "FillHose", [(2.8, 0.5, 2.8), (2.8, 0.52, 3.05), (2.85, 0.8, 3.25), (2.9, 1.2, 3.35), (2.9, 1.5, 3.4)], 0.18, "rubber", res=4)
        # sight gauge on the front, shut-off with a red lever, supply line
        for z in (0.75, 2.1):
            a.rbox(f"SightEnd{z}", (-2.85, -1.62, z - 0.09), (-2.55, -1.38, z + 0.09), "brass", bev=0.03)
        a.tube("Sight", (-2.7, -1.54, 0.8), (-2.7, -1.54, 2.05), 0.05, 0.05, "frosted", seg=10)
        a.tube("SightFuel", (-2.7, -1.54, 0.8), (-2.7, -1.54, 1.6), 0.053, 0.053, "c_red", seg=10)
        a.tube("Valve", (4.1, -1.35, 0.75), (4.1, -1.66, 0.75), 0.13, 0.13, "brass", seg=12)
        a.rbox("Lever", (4.04, -1.7, 0.7), (4.42, -1.62, 0.8), "c_red", bev=0.025, seg=2)
        sweep(a, "Supply", [(4.1, -1.6, 0.75), (4.1, -1.62, 0.45), (4.15, -1.6, 0.12), (4.6, -1.55, 0.08)], 0.06, "rubber", res=4)
        a.rbox("Label", (0.7, -1.45, 1.15), (2.9, -1.41, 1.8), "c_yellow", bev=0.01)
        text(a, "LabelText", "DIESEL", 0.5, (1.8, -1.455, 1.47), "black", depth=0.03)


def battery_bank(lib):
    with lib.asset("YachtBatteryBank", CAT, "Box") as a:
        hx, hy = 1.65, 1.5
        a.rbox("Tray", (-hx, -hy, 0), (hx, hy, 0.12), WHITE, bev=0.03)
        frame(a, "TrayLip", hx, hy, 0.12, 0.1, 0.05, 0.35, WHITE)
        term = {}
        for i in range(3):
            for j in range(2):
                x, y = -1.0 + i * 1.0, -0.68 + j * 1.18
                a.rbox(f"Case{i}{j}", (x - 0.45, y - 0.54, 0.1), (x + 0.45, y + 0.54, 1.16), "black", bev=0.04)
                a.rbox(f"Lid{i}{j}", (x - 0.47, y - 0.56, 1.12), (x + 0.47, y + 0.56, 1.34), "plastic_g", bev=0.05, seg=2)
                a.rbox(f"Vent{i}{j}", (x - 0.1, y - 0.42, 1.32), (x + 0.1, y + 0.42, 1.4), "black", bev=0.02)
                if j == 0:
                    a.rbox(f"Label{i}", (x - 0.34, y - 0.555, 0.5), (x + 0.34, y - 0.53, 0.95), "c_yellow", bev=0.005)
                    a.rbox(f"LabelB{i}", (x - 0.34, y - 0.562, 0.5), (x + 0.34, y - 0.54, 0.62), NAVY)
                for s, sw in ((-1, "c_red"), (1, "black")):
                    p = (x + s * 0.3, y - 0.2, 1.32)
                    disc(a, f"Post{i}{j}{s}", 0.09, 0.14, "steel", loc=p, seg=8, bev=0)
                    a.rbox(f"Boot{i}{j}{s}", (p[0] - 0.1, p[1] - 0.12, 1.4), (p[0] + 0.1, p[1] + 0.12, 1.54), sw, bev=0.035)
                    term[i, j, s] = Vector((p[0], p[1], 1.48))
        up = Vector((0, 0, 0.22))
        for j in range(2):   # parallel buses, per row
            for s, sw in ((-1, "c_red"), (1, "black")):
                for i in range(2):
                    p, q = term[i, j, s], term[i + 1, j, s]
                    o = Vector((0, -0.05 * s, 0))
                    sweep(a, f"Bus{i}{j}{s}", [p, p.lerp(q, 0.25) + up + o, p.lerp(q, 0.75) + up + o, q], 0.045, sw, res=3)
        # switch board standing at the back
        a.rbox("Board", (-1.45, hy - 0.16, 0.08), (1.45, hy, 2.35), WHITE, bev=0.04, seg=2)
        for k, x in enumerate((-0.9, 0.0, 0.9)):
            a.rbox(f"Sw{k}", (x - 0.3, hy - 0.28, 1.68), (x + 0.3, hy - 0.12, 2.22), "black", bev=0.04, seg=2)
            disc(a, f"SwKnob{k}", 0.17, 0.12, "c_red", loc=(x, hy - 0.26, 1.95), rot=LATHE_Y, seg=16)
            a.rbox(f"SwTick{k}", (x - 0.025, hy - 0.41, 1.83), (x + 0.025, hy - 0.36, 2.07), "paint_w", bev=0.008)
        for s, sw, k in ((-1, "c_red", -0.9), (1, "black", 0.9)):
            p = term[0 if s < 0 else 2, 1, s]
            sweep(a, f"Main{s}", [p, p + Vector((0, 0.3, 0.12)), Vector((k, hy - 0.3, 1.5)), Vector((k, hy - 0.2, 1.75))], 0.055, sw, res=4)


if __name__ == "__main__":
    lib = Library("gen_yacht_fittings")
    windlass(lib)
    chain_locker(lib)
    bow_anchor(lib)
    cleat(lib)
    deck_hatch(lib)
    swim_ladder(lib)
    sun_pad(lib, "YachtSunPad", 9.6, 9.0, 2)
    sun_pad(lib, "YachtSunPadFly", 5.7, 8.1, 1)
    sun_lounger(lib)
    cockpit_settee(lib)
    fly_settee(lib)
    tables(lib)
    bar_stool(lib)
    wet_bar(lib)
    radar_arch(lib)
    upper_helm(lib)
    main_helm(lib)
    ships_wheel(lib)
    helm_chair(lib, "YachtHelmChair", "leather", "fab_oat", True)
    helm_chair(lib, "YachtHelmChairFly", CANVAS, NAVY, False)
    chart_table(lib)
    diesel(lib)
    generator(lib)
    fuel_tank(lib)
    battery_bank(lib)
    os.makedirs(lib.review, exist_ok=True)
    origins(lib, os.path.join(lib.review, "origins.luau"))
    lib.finish()
