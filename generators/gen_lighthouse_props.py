"""Lighthouse props (Ocean pack): the working gear and living furniture of an old keeper's tower.

Scale 1 ft = 1.5 studs (tower map). Front = -Y, 1 unit = 1 stud, pivot bottom centre (coats: wall).
Storeys are 15.0 floor to floor with a 14.55 ceiling (kit_lighthouse): flues end at 14.62, the weight tube is 15.0.

Brief: a lighthouse still run the old way. Oiled oak and teak, dark green paint, cast iron, polished brass, no
modern kit except the keeper's valve radio. Seen from 3 to 15 studs in first person.
- FresnelLens6ft (hero, 9 across x 11.6): octagonal first-order beehive. Eight brass-framed flash panels, each a
  bullseye with concentric prism rings, leaning prism courses above and below, brass lamp with a glowing mantle
  inside, all on a cast-iron pedestal with a roller race and a toothed brass turning ring. <= 14,000 (one per map).
- LensClockworkDrive (4.2 x 4.2 x 4.5): glazed iron case, brass gear train, cable drum, governor, crank.
- The rest is furniture and stores: <= 2,500 typical, stoves / radio / drive <= 4,500.
Joints: everything overlaps by 0.02-0.1; doors, drawers and lids are separate parts.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, smooth_profile  # noqa: E402
from cafe_geo import FONT, h01, mesh, prism, text  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "lighthouse_copper": ("A5623C", 0.35, 0.8, "SmoothPlastic", 0),    # oil can, kettle
    "lighthouse_oilskin": ("CC9F2E", 0.55, 0.0, "SmoothPlastic", 0),   # oilskin coats and hat
    "lighthouse_oilskin_dk": ("8F6C1F", 0.6, 0.0, "SmoothPlastic", 0), # coat plackets, cuffs, hat lining
    "lighthouse_mantle": ("FFD890", 0.3, 0.0, "Neon", 0),              # glowing lamp mantle
    "lighthouse_ember": ("D9662B", 0.4, 0.0, "Neon", 0),               # stove grate glow
})

lib = Library("gen_lighthouse_props")
CAT = "Lighthouse"


# ------------------------------------------------------------------ helpers
def A(name, collision="Box", notes="", pivot="bottom"):
    return lib.asset("Lighthouse" + name, category=CAT, collision=collision, notes=notes, pivot=pivot)


def mbox(a, role, sw, items, bev=0.03, seg=1, keep=False, M=None):
    """Many bevelled boxes [(lo, hi)] in one part."""
    def build(bm):
        for lo, hi in items:
            lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi))
            c, d = (lo + hi) / 2, hi - lo
            tmp = bmesh.new()
            bmesh.ops.create_cube(tmp, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*d, 1)))
            if bev:
                bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=min(bev, min(d) * 0.4), segments=seg, profile=0.5,
                                affect="EDGES", clamp_overlap=True)
            me = bpy.data.meshes.new("t")
            tmp.to_mesh(me)
            tmp.free()
            bm.from_mesh(me)
            bpy.data.meshes.remove(me)
        if M:
            bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return mesh(a, role, sw, build, keep=keep)


def aim(p, d):
    return Matrix.Translation(Vector(p)) @ Vector((0, 0, 1)).rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()


def rev(a, role, sw, prof, p=(0, 0, 0), d=(0, 0, 1), seg=16, keep=False):
    """Lathe with its local Z aimed along d."""
    return a.lathe(role, prof, sw, seg=seg, loc=p, rot=aim((0, 0, 0), d).to_euler(), keep=keep)


def cyl(a, role, sw, p, r, h, d=(0, 0, 1), seg=16, bev=0.03, keep=False):
    return rev(a, role, sw, [(0, 0), (r - bev, 0), (r, bev), (r, h - bev), (r - bev, h), (0, h)], p, d, seg, keep)


def ptube(a, role, sw, path, r, seg=8, keep=False, flat=1.0, rfun=None, closed=False):
    """Tube along a polyline; r a number or a list; rfun(i, k) scales the radius (rope strands)."""
    path = [Vector(p) for p in path]
    n = len(path)
    rr = r if isinstance(r, (list, tuple)) else [r] * n

    def build(bm):
        tans = [(path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized() for i in range(n)]
        up = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((0, 1, 0))
        nrm = tans[0].cross(up).normalized()
        rings = []
        for i, p in enumerate(path):
            nrm = (nrm - tans[i] * nrm.dot(tans[i])).normalized()
            bi = tans[i].cross(nrm)
            rings.append([bm.verts.new(p + rr[i] * (rfun(i, k) if rfun else 1) *
                                       (math.cos(math.tau * k / seg) * nrm * flat + math.sin(math.tau * k / seg) * bi))
                          for k in range(seg)])
        for j in range(n - 1):
            for k in range(seg):
                k2 = (k + 1) % seg
                bm.faces.new((rings[j][k], rings[j][k2], rings[j + 1][k2], rings[j + 1][k]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    return mesh(a, role, sw, build, keep=keep)


def circ(c, r, n=16, a0=0, a1=360, axis="z"):
    out = []
    for i in range(n + 1):
        t = R(a0 + (a1 - a0) * i / n)
        u, v = r * math.cos(t), r * math.sin(t)
        out.append((c[0] + u, c[1] + v, c[2]) if axis == "z" else (c[0] + u, c[1], c[2] + v) if axis == "y"
                   else (c[0], c[1] + u, c[2] + v))
    return out


def ring(a, role, sw, p, ri, ro, h, d=(0, 0, 1), seg=20, keep=False):
    """Flat ring (band, bezel) with softened outer edges."""
    b = min(0.03, h * 0.3, (ro - ri) * 0.4)
    return a.lathe(role, [(ri, 0), (ro - b, 0), (ro, b), (ro, h - b), (ro - b, h), (ri, h)], sw, seg=seg, loc=p,
                   rot=aim((0, 0, 0), d).to_euler(), closed=True, keep=keep)


def gear(a, role, sw, c, r, teeth, t, d=(1, 0, 0), spokes=5, bore=0.06, rim=0.16, depth=0.07):
    """Toothed wheel: tooth ring, spokes and hub, thickness t along d, centred on c."""
    M = aim(c, d)

    def build(bm):
        out = []
        for i in range(teeth):
            for f, rr in ((-.28, r - depth), (-.16, r), (.16, r), (.28, r - depth)):
                g = math.tau * (i + f) / teeth
                out.append((rr * math.cos(g), rr * math.sin(g)))
        ri = r - depth - rim
        inn = [(ri * math.cos(math.atan2(y, x)), ri * math.sin(math.atan2(y, x))) for x, y in out]
        vs = [[bm.verts.new(M @ Vector((x, y, z))) for x, y in lp] for lp, z in
              ((out, -t / 2), (out, t / 2), (inn, t / 2), (inn, -t / 2))]
        n = len(out)
        for j in range(4):
            for i in range(n):
                k = (i + 1) % n
                bm.faces.new((vs[j][i], vs[j][k], vs[(j + 1) % 4][k], vs[(j + 1) % 4][i]))
    mesh(a, role, sw, build)
    hub = max(bore * 2.2, r * 0.17)
    cyl(a, role + "Hub", sw, M @ Vector((0, 0, -t * 0.75)), hub, t * 1.5, d, seg=12, bev=0.015)
    for i in range(spokes):
        w, L = r * 0.06, r - depth - rim * 0.5
        mbox(a, f"{role}Sp{i}", sw, [((0, -w, -t * .35), (L, w, t * .35))], bev=0,
             M=M @ Matrix.Rotation(math.tau * i / spokes, 4, "Z"))


def knob(a, role, sw, x, y, z, r=0.09):
    """Round pull on a -Y face."""
    rev(a, role, sw, [(0, -.03), (r * .45, -.03), (r * .4, r * .7), (r, r * 1.1), (r * .9, r * 1.7), (0, r * 1.9)],
        (x, y, z), (0, -1, 0), seg=10)


def pull(a, role, sw, x, y, z, w=0.5):
    """Bar pull on a -Y face."""
    y2 = y - 0.13
    ptube(a, role, sw, [(x - w / 2, y + .03, z), (x - w / 2, y2 + .03, z), (x - w / 2 + .04, y2, z), (x + w / 2 - .04, y2, z),
                        (x + w / 2, y2 + .03, z), (x + w / 2, y + .03, z)], 0.032, seg=6)


def cup(a, role, sw, x, y, z, w=0.42, h=0.17):
    """Half-round cup pull with a card slot frame above it."""
    prof = [(y + .02, z + h / 2), (y - .06, z + h / 2), (y - .13, z + h * .2), (y - .15, z - h / 2), (y - .11, z - h / 2),
            (y - .09, z + h * .1), (y - .04, z + h * .3), (y + .02, z + h * .3)]

    def build(bm):
        s = [[bm.verts.new((xx, yy, zz)) for yy, zz in prof] for xx in (x - w / 2, x + w / 2)]
        for i in range(len(prof)):
            j = (i + 1) % len(prof)
            bm.faces.new((s[0][i], s[0][j], s[1][j], s[1][i]))
        bm.faces.new(s[0])
        bm.faces.new(s[1][::-1])
    mesh(a, role, sw, build)


def drawer(a, i, x0, x1, z0, z1, yf, sw, handle="cup", metal="brass", proud=0.07, deep=0.12):
    """Separate drawer front, its back sunk in the carcass (whose front is yf)."""
    mbox(a, f"Drawer{i}", sw, [((x0, yf - proud, z0), (x1, yf + deep, z1))], bev=0.03, seg=2, keep=True)
    x, z, y = (x0 + x1) / 2, (z0 + z1) / 2, yf - proud
    {"cup": cup, "bar": pull, "knob": knob}[handle](a, f"Pull{i}", metal, x, y, z)


def panel_door(a, role, x0, x1, z0, z1, yf, sw, stile=0.24, t=0.14, hinge="L", metal="brass", glass=None):
    """Frame and panel door proud of yf, knob opposite the hinge, two butt hinges."""
    y0, y1 = yf - t, yf + 0.03
    it = [((x0, y0, z0), (x0 + stile, y1, z1)), ((x1 - stile, y0, z0), (x1, y1, z1)),
          ((x0 + stile - .03, y0 + .012, z0 + .004), (x1 - stile + .03, y1, z0 + stile)),
          ((x0 + stile - .03, y0 + .012, z1 - stile), (x1 - stile + .03, y1, z1 - .004))]
    if not glass:
        it.append(((x0 + stile - .04, y0 + .06, z0 + stile - .04), (x1 - stile + .04, y1 - .02, z1 - stile + .04)))
    mbox(a, role, sw, it, bev=0.022, keep=True)
    if glass:
        mbox(a, "Clean" + role + "Glass", glass, [((x0 + stile - .04, y0 + .07, z0 + stile - .04),
                                                   (x1 - stile + .04, y0 + .1, z1 - stile + .04))], bev=0, keep=True)
    s = 1 if hinge == "L" else -1
    xk, xh = (x1 - stile / 2, x0) if s == 1 else (x0 + stile / 2, x1)
    knob(a, role + "Knob", metal, xk, y0, (z0 + z1) / 2, 0.075)
    for k, z in enumerate((z0 + (z1 - z0) * .16, z1 - (z1 - z0) * .16)):
        a.tube(f"{role}Hinge{k}", (xh, y0 + .02, z - .13), (xh, y0 + .02, z + .13), .04, .04, metal, seg=8)


def leg(a, role, sw, x, y, z0, z1, r=0.16, sq=0.17, block=0.55):
    """Turned leg: square block at the top, ring turnings, slim foot."""
    mbox(a, role + "B", sw, [((x - sq, y - sq, z1 - block), (x + sq, y + sq, z1))], bev=0.025)
    h = z1 - block - z0
    p = [(0, 0), (r * .62, 0), (r * .72, h * .05), (r * .55, h * .1), (r * .95, h * .16), (r * .62, h * .2), (r * .8, h * .4),
         (r * 1.02, h * .74), (r * .68, h * .84), (r * 1.05, h * .89), (r * .7, h * .94), (r * .9, h + .02), (0, h + .02)]
    a.lathe(role + "T", p, sw, seg=12, loc=(x, y, z0))


def dial(a, role, c, r, d=(0, -1, 0), hands=(40, 300), face="caf_cream", bezel="brass", ticks=12, glass=False):
    """Instrument face: brass bezel, cream dial, tick marks, hands."""
    M = aim(c, d)
    f = lambda x, y, z: M @ Vector((x, y, z))  # noqa: E731
    cyl(a, role + "Face", face, f(0, 0, -.02), r * .92, .06, d, seg=24, bev=.01)
    ring(a, role + "Bez", bezel, f(0, 0, -.03), r * .86, r, .13, d, seg=24)
    its = []

    def build(bm):
        for i in range(ticks):
            t = math.tau * i / ticks
            m = M @ Matrix.Rotation(t, 4, "Z") @ Matrix.Translation((r * .72, 0, .045)) @ Matrix.Diagonal((r * .16, r * .045, .02, 1))
            bmesh.ops.create_cube(bm, size=1, matrix=m)
        for deg, L in zip(hands, (.62, .45)):
            m = M @ Matrix.Rotation(R(deg), 4, "Z") @ Matrix.Translation((r * L * .42, 0, .055)) @ Matrix.Diagonal((r * L, r * .06, .02, 1))
            bmesh.ops.create_cube(bm, size=1, matrix=m)
        bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r * .08, radius2=r * .06, depth=.05,
                              matrix=M @ Matrix.Translation((0, 0, .06)))
    mesh(a, role + "Marks", "black", build)
    return its


def tin(a, i, x, y, z, r, h, sw, lid="steel_dk", band=None):
    cyl(a, f"Tin{i}", sw, (x, y, z - .01), r, h, seg=14, bev=.02)
    cyl(a, f"TinLid{i}", lid, (x, y, z + h - .1), r + .02, .12, seg=14, bev=.02)
    if band:
        ring(a, f"TinBand{i}", band, (x, y, z + h * .28), r - .02, r + .012, h * .36, seg=14)


def book_open(a, x, y, z, w=1.5, d=1.05):
    """Open logbook lying on a desk: leather boards, two arched page blocks, ruled lines, ribbon."""
    mbox(a, "LogCover", "leather", [((x - w / 2, y - d / 2, z - .01), (x + w / 2, y + d / 2, z + .05))], bev=.015)
    for s in (-1, 1):
        pts = [(x + s * .0, z + .04), (x + s * (w / 2 - .06), z + .04), (x + s * (w / 2 - .07), z + .1), (x + s * w * .3, z + .16),
               (x + s * w * .1, z + .17), (x, z + .1)]
        prism(a, f"Page{s}", pts, y - d / 2 + .05, y + d / 2 - .05, "paper_w")
    M = [((x + s * w * .2 - w * .1, y + yy - .007, z + .14), (x + s * w * .2 + w * .1 * (1 if yy > -.2 else .2), y + yy + .007, z + .174))
         for s in (-1, 1) for yy in (.3, .18, .06, -.06, -.18, -.3)]
    mbox(a, "LogLines", "panel_dk", M[:9], bev=0)
    mbox(a, "Ribbon", "sea_red", [((x - .03, y - d / 2 - .22, z + .02), (x + .03, y - d / 2 + .1, z + .125))], bev=0)


def oil_lamp(a, x, y, z, s=1.0, lit=True):
    """Brass table lamp with a glass chimney."""
    P = [(0, 0), (.34, 0), (.36, .05), (.2, .12), (.12, .2), (.14, .28), (.33, .4), (.36, .52), (.28, .64), (.14, .7), (.16, .8),
         (.12, .86), (0, .86)]
    a.lathe("LampBase", [(r * s, h * s) for r, h in P], "brass", seg=16, loc=(x, y, z - .01))
    a.lathe("LampChimney", [(r * s, h * s) for r, h in [(.12, .82), (.21, 1.0), (.2, 1.15), (.12, 1.4), (.11, 1.65), (.09, 1.65),
                                                         (.1, 1.4), (.17, 1.14), (.18, 1.0), (.1, .82)]], "glass", seg=14,
            loc=(x, y, z), closed=True)
    a.lathe("LampFlame", [(0, .84 * s), (.05 * s, .92 * s), (.06 * s, 1.0 * s), (.03 * s, 1.12 * s), (0, 1.2 * s)],
            "lighthouse_mantle" if lit else "caf_cream", seg=8, loc=(x, y, z))
    rev(a, "LampKnob", "brass", [(0, 0), (.02, 0), (.02, .1), (.06, .1), (.06, .13), (0, .13)], (x + .1 * s, y, z + .76 * s), (1, 0, 0), 8)


def mug(a, i, x, y, z, sw="sea_navy", r=0.14):
    a.lathe(f"Mug{i}", [(0, 0), (r * .92, 0), (r, .03), (r, .32), (r - .025, .32), (r - .03, .06), (0, .06)], sw, seg=14, loc=(x, y, z - .005))
    ptube(a, f"MugH{i}", sw, circ((x + r - .01, y, z + .17), .09, 8, -80, 80, "y"), .02, seg=6)


def wrap_text(a, role, s, size, radius, z, sw, depth=0.03, ang=0.0):
    """Lettering wrapped round a drum, centred on -Y (turned by ang)."""
    cu = bpy.data.curves.new(role, "FONT")
    cu.body, cu.size, cu.extrude, cu.resolution_u, cu.align_x, cu.align_y = s, size, depth, 1, "CENTER", "CENTER"
    if os.path.exists(FONT):
        cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    tmp = bpy.data.objects.new(role, cu)
    lib.scene.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    for v in bm.verts:
        t, rr = v.co.x / radius + ang, radius + v.co.z
        v.co = Vector((rr * math.sin(t), -rr * math.cos(t), z + v.co.y))
    a._finish(role, bm, sw, collide=False, recalc=False)


def flue(a, x, y, z0, z1, r=0.42, elbow=None):
    """Riveted stove pipe up to the ceiling with seams, a damper and a ceiling collar."""
    a.lathe("Flue", [(0, z0), (r, z0), (r, z1), (0, z1)], "sea_iron", seg=16, loc=(x, y, 0))
    n = 3
    for k in range(1, n + 1):
        ring(a, f"FlueSeam{k}", "blk_metal", (x, y, z0 + (z1 - z0) * k / (n + .6)), r - .03, r + .05, .16, seg=16)
    a.lathe("FlueCollar", [(r - .02, z1), (r - .02, z1 - .4), (r + .1, z1 - .36), (r + .42, z1 - .1), (r + .42, z1)], "blk_metal",
            seg=16, loc=(x, y, 0), closed=True)
    zd = z0 + 1.3
    a.tube("Damper", (x - r - .28, y, zd), (x + r + .05, y, zd), .03, .03, "steel_dk", seg=6)
    ring(a, "DamperRing", "steel_dk", (x - r - .36, y - .025, zd), .06, .12, .05, (0, 1, 0), seg=10)


# ================================================================== ground: entry and stores
with A("ParaffinDrum", "Hull", "Steel drum, 2 bungs") as a:
    r = 1.45
    pr = [(0, .1), (r - .1, .1), (r - .1, 0), (r, 0), (r + .02, .06), (r - .03, .16)]
    for z in (1.45, 2.85):
        pr += [(r - .03, z - .13), (r + .03, z - .06), (r + .03, z + .06), (r - .03, z + .13)]
    pr += [(r - .03, 4.24), (r + .02, 4.34), (r, 4.4), (r - .1, 4.4), (r - .1, 4.26), (0, 4.26)]
    a.lathe("Body", pr, "sea_iron", seg=28)
    ring(a, "Band", "sea_red", (0, 0, 1.75), r - .05, r - .008, .8, seg=28)
    wrap_text(a, "Label", "PARAFFIN", .42, r - .012, 2.15, "caf_cream", depth=.02)
    cyl(a, "BungL", "brass", (.85, .3, 4.24), .2, .14, seg=8, bev=.02)
    cyl(a, "BungS", "steel_dk", (-.8, -.4, 4.24), .13, .12, seg=8, bev=.02)
    mbox(a, "BungBar", "brass", [((.7, .26, 4.36), (1.0, .34, 4.45))], bev=.01)

with A("StoresShelving", "Box", "Open plank shelving with keeper's stores") as a:
    W, D, H = 7.4, 2.2, 8.4
    yb = D / 2
    posts = [((x - .14, y - .14, 0), (x + .14, y + .14, H)) for x in (-W / 2 + .14, 0, W / 2 - .14) for y in (-yb + .14, yb - .14)]
    mbox(a, "Posts", "board_dk", posts, bev=.03)
    sh = [.55, 2.45, 4.35, 6.25, 8.0]
    pl = []
    for z in sh:
        for k in range(3):
            y0 = -yb - .03 + k * (D + .06) / 3
            pl.append(((-W / 2 - .06, y0 + .015, z), (W / 2 + .06, y0 + (D + .06) / 3 - .015, z + .14)))
    mbox(a, "Planks", "board", pl, bev=.02)
    mbox(a, "Cleats", "board_dk", [((x - .1, -yb + .1, z - .2), (x + .1, yb - .1, z + .01)) for x in (-W / 2 + .14, 0, W / 2 - .14) for z in sh], bev=.02)
    ptube(a, "Brace1", "steel_dk", [(-W / 2 + .1, yb - .02, .6), (W / 2 - .1, yb - .02, 7.9)], .04, seg=6)
    ptube(a, "Brace2", "steel_dk", [(W / 2 - .1, yb - .06, .6), (-W / 2 + .1, yb - .06, 7.9)], .04, seg=6)
    S = [z + .14 for z in sh]
    # bottom: two boxes and a jerry of lamp oil
    mbox(a, "BoxA", "oak", [((-3.2, -.75, S[0] - .01), (-1.5, .75, S[0] + 1.05))], bev=.03)
    mbox(a, "BoxABat", "board_dk", [((x, -.8, S[0]), (x + .22, -.72, S[0] + 1.04)) for x in (-3.1, -1.82)] +
         [((-3.22, -.77, S[0] + 1.04), (-1.48, .77, S[0] + 1.14))], bev=.02)
    mbox(a, "BoxB", "cardboard", [((.4, -.7, S[0] - .01), (1.9, .6, S[0] + .95))], bev=.03)
    mbox(a, "BoxBTape", "cardboard_dk", [((1.05, -.712, S[0] + .3), (1.25, .612, S[0] + .957))], bev=0)
    tin(a, 0, 2.75, -.1, S[0], .55, 1.2, "sea_red", "brass", "caf_cream")
    # second: paint tins and jars
    cols = [("sea_white_tower", "sea_red"), ("sea_red", "caf_cream"), ("caf_green", "caf_cream"), ("sea_white_tower", "sea_navy"),
            ("sea_navy", "caf_cream")]
    for k, (c, b) in enumerate(cols):
        x = -3.1 + k * .72 + (.35 if k > 3 else 0)
        tin(a, k + 1, x if k < 4 else 1.0, -.25 + .3 * h01(k, 3), S[1], .33, .72, c, "steel_dk", b)
    tin(a, 6, -2.75, -.2, S[1] + .73, .33, .7, "sea_red", "steel_dk", "caf_cream")
    ptube(a, "Rope", "twine", [(2.45 + (.52 - .02 * (i % 3)) * math.cos(i * math.pi / 7), -.1 + .52 * math.sin(i * math.pi / 7),
                                 S[1] + .085 + i * .0125) for i in range(57)], .1, seg=6)
    # third: glass chimneys, folded rags, box of wicks
    for k in range(4):
        x = -3.05 + k * .55
        a.lathe(f"Chim{k}", [(.17, 0), (.23, .3), (.2, .5), (.13, .9), (.13, 1.25), (.1, 1.25), (.1, .9), (.17, .5), (.2, .3), (.14, 0)],
                "glass", seg=12, loc=(x, -.3, S[2] - .005), closed=True)
        a.lathe(f"ChimFoot{k}", [(0, 0), (.19, 0), (.19, .08), (0, .08)], "brass", seg=12, loc=(x, -.3, S[2] - .01))
    mbox(a, "Rags", "canvas", [((.45, -.6, S[2] - .01), (1.55, .4, S[2] + .16)), ((.5, -.56, S[2] + .15), (1.5, .36, S[2] + .32)),
                               ((.44, -.62, S[2] + .31), (1.5, .4, S[2] + .47))], bev=.07, seg=2)
    mbox(a, "WickBoxes", "manila", [((2.0, -.6, S[2] - .01), (3.2, .3, S[2] + .4)), ((2.1, -.55, S[2] + .39), (3.15, .28, S[2] + .78))], bev=.02)
    mbox(a, "WickLabel", "sea_navy", [((2.25, -.612, S[2] + .1), (2.95, -.55, S[2] + .3)), ((2.3, -.562, S[2] + .48), (2.95, -.5, S[2] + .68))], bev=0)
    # fourth: hurricane lanterns, crate
    for k, x in enumerate((-2.9, -1.95)):
        cyl(a, f"HL{k}a", "sea_red", (x, -.2, S[3] - .01), .32, .32, seg=14, bev=.06)
        a.lathe(f"HL{k}g", smooth_profile([(.14, .28), (.26, .5), (.24, .7), (.14, .92)], 3) + [(0, .92), (0, .28)], "glass", seg=14, loc=(x, -.2, S[3]))
        a.lathe(f"HL{k}t", [(0, .88), (.24, .88), (.26, .94), (.12, 1.06), (.14, 1.2), (.06, 1.26), (0, 1.26)], "sea_red", seg=14, loc=(x, -.2, S[3]))
        for s in (-1, 1):
            ptube(a, f"HL{k}w{s}", "sea_red", [(x + s * .28, -.2, S[3] + .25), (x + s * .36, -.2, S[3] + .55), (x + s * .2, -.2, S[3] + 1.0)], .035, seg=6)
    mbox(a, "BoxC", "oak", [((.6, -.7, S[3] - .01), (2.9, .6, S[3] + .75))], bev=.03)
    mbox(a, "BoxCBat", "board_dk", [((x, -.75, S[3]), (x + .2, -.67, S[3] + .76)) for x in (.75, 2.55)], bev=.02)
    text(a, "BoxCT", "WICKS", .42, (1.75, -.7, S[3] + .38), "black", depth=.03)

with A("CoatHooksOilskins", "Box", "Wall pivot. Rail 0.75 below the top; hang with the rail about 6.3 up", pivot="wall") as a:
    # y = 0 is the wall; rail centre z = 5.2, coat hems z = 0
    mbox(a, "Rail", "teak", [((-2.25, -.16, 5.0), (2.25, 0, 5.5))], bev=.04, seg=2)
    mbox(a, "Blocks", "teak", [((x - .2, -.02, 5.05), (x + .2, .16, 5.45)) for x in (-1.8, 1.8)], bev=.02)

    def hook(i, x):
        cyl(a, f"HookPl{i}", "brass", (x, -.14, 5.25), .13, .06, (0, -1, 0), seg=12, bev=.015)
        ptube(a, f"Hook{i}", "brass", [(x, -.15, 5.28), (x, -.34, 5.22), (x, -.46, 5.3), (x, -.5, 5.45)], [.05, .045, .045, .055], seg=8)
        ptube(a, f"HookLo{i}", "brass", [(x, -.16, 5.18), (x, -.28, 5.02), (x, -.4, 5.02), (x, -.43, 5.14)], [.045, .04, .04, .05], seg=8)

    for i, x in enumerate((-1.45, 0.05, 1.5)):
        hook(i, x)

    def coat(i, cx, hem, ph):
        n = 40
        rows = []
        top = 4.98
        sec = [(0.0, .15, .11), (.08, .24, .16), (.2, .5, .23), (.38, .68, .27), (.75, .69, .29), (1.4, .7, .3), (2.2, .74, .33),
               (3.0, .8, .37), (3.7, .86, .4), (top - hem, .9, .42)]
        for dz, hw, hd in sec:
            z = top - dz
            f = max(0.0, (dz - .35) / (top - hem))
            row = []
            for k in range(n):
                t = math.tau * k / n
                w = 1 + .1 * f * math.cos(9 * t + ph) + .06 * f * math.cos(5 * t + ph * 2)
                c, s = math.cos(t), math.sin(t)
                x = cx + hw * w * math.copysign(abs(c) ** .8, c)
                y = -.42 + hd * w * math.copysign(abs(s) ** .8, s)
                row.append((x, min(y, -.04), z + .05 * f * math.sin(3 * t + ph) * (dz > 3.8)))
            rows.append(row)

        def build(bm):
            vs = [[bm.verts.new(p) for p in rw] for rw in rows]
            for j in range(len(vs) - 1):
                for k in range(n):
                    k2 = (k + 1) % n
                    bm.faces.new((vs[j][k], vs[j][k2], vs[j + 1][k2], vs[j + 1][k]))
            bm.faces.new(vs[0])
            bm.faces.new(vs[-1])
        mesh(a, f"Coat{i}", "lighthouse_oilskin", build)
        for s in (-1, 1):   # sleeves hang in front of the side seams
            p = [(cx + s * .5, -.42, top - .3), (cx + s * .72, -.46, top - .6), (cx + s * .83, -.52, top - 1.3), (cx + s * .86, -.6, top - 2.1),
                 (cx + s * .85, -.66, top - 2.75)]
            ptube(a, f"Sleeve{i}{s}", "lighthouse_oilskin", p, [.17, .23, .22, .2, .21], seg=12, flat=.8)
            ptube(a, f"Cuff{i}{s}", "lighthouse_oilskin_dk", [Vector(p[-1]) + Vector((0, .01, .2)), Vector(p[-1]) + Vector((0, -.01, -.03))], .225, seg=12, flat=.8)
        # storm flap following the front of the coat
        fl = []
        for dz, hw, hd in sec[2:]:
            f = max(0.0, (dz - .35) / (top - hem))
            fl.append((-.42 - hd * (1 + .1 * f * math.cos(9 * 1.5 * math.pi + ph) + .06 * f * math.cos(7.5 * math.pi + ph * 2)) - .025, top - dz))

        def flap(bm):
            L = [[bm.verts.new((cx + dx, y + dy, z)) for y, z in fl] for dx, dy in ((-.1, 0), (.1, 0), (.1, .1), (-.1, .1))]
            for q in range(4):
                for j in range(len(fl) - 1):
                    bm.faces.new((L[q][j], L[(q + 1) % 4][j], L[(q + 1) % 4][j + 1], L[q][j + 1]))
            bm.faces.new([l[0] for l in L])
            bm.faces.new([l[-1] for l in L])
        mesh(a, f"Flap{i}", "lighthouse_oilskin_dk", flap)
        for q in range(1, 6):
            y, z = fl[q]
            cyl(a, f"Btn{i}{q}", "brass", (cx, y + .01, z + .06), .05, .04, (0, -1, 0), seg=8, bev=.01)
        ptube(a, f"Collar{i}", "lighthouse_oilskin_dk", [(cx + .2 * math.cos(t), -.42 + .14 * math.sin(t), top - .04 + .05 * math.sin(t)) for t in
                                              [R(-70 + 320 * k / 12) for k in range(13)]], .075, seg=8)
        ptube(a, f"Loop{i}", "lighthouse_oilskin_dk", [(cx - .1, -.35, top), (cx - .04, -.36, 5.12), (cx + .04, -.36, 5.12), (cx + .1, -.35, top)], .02, seg=6)
        mbox(a, f"Pocket{i}", "lighthouse_oilskin_dk", [((cx + s * .42 - .2, -.8, 2.5), (cx + s * .42 + .2, -.64, 2.68)) for s in (-1, 1)], bev=.02)

    coat(0, -1.45, .1, .4)
    coat(1, 1.5, .0, 2.1)
    # sou'wester on the middle hook, crown out, long back brim hanging down

    def hat(bm):
        n = 24
        prof = [(0, .62), (.22, .6), (.4, .48), (.47, .28), (.5, .06), (.86, -.1), (.85, -.14), (.46, 0), (.4, .28), (.2, .5), (0, .52)]
        M = Matrix.Translation((.05, -.42, 5.18)) @ Matrix.Rotation(R(62), 4, "X")
        vs = []
        for r, z in prof:
            row = []
            for k in range(n):
                t = math.tau * k / n
                e = 1 + (.32 * max(0, -math.sin(t)) if r > .6 else 0)
                row.append(bm.verts.new(M @ Vector((r * e * math.cos(t), r * e * math.sin(t), z - (.12 * abs(math.cos(t)) if r > .6 else 0)))))
            vs.append(row)
        for j in range(len(vs) - 1):
            for k in range(n):
                k2 = (k + 1) % n
                bm.faces.new((vs[j][k], vs[j][k2], vs[j + 1][k2], vs[j + 1][k]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    mesh(a, "Hat", "lighthouse_oilskin", hat)

for nm, s, stencil in (("CrateLarge", 3.3, "STORES"), ("CrateSmall", 2.7, "LAMP")):
    with A(nm, "Box", "Slatted wooden stores crate" + (" with bottles in straw" if s < 3 else "")) as a:
        h, t = s / 2, .11
        op = s < 3
        nsl = 4
        sl = []
        g = .05
        for k in range(nsl):
            z0 = .06 + k * (s - .12) / nsl
            z1 = z0 + (s - .12) / nsl - g
            j = .012 * (h01(k, 7) - .5) * 2
            sl += [((-h + .12, -h + .1 + j, z0), (h - .12, -h + .1 + t + j, z1)), ((-h + .12, h - .1 - t, z0), (h - .12, h - .1, z1)),
                   ((-h + .1 + j, -h + .12, z0), (-h + .1 + t + j, h - .12, z1)), ((h - .1 - t, -h + .12, z0), (h - .1, h - .12, z1))]
        mbox(a, "Slats", "oak", sl, bev=.018)
        mbox(a, "Liner", "board_dk", [((-h + .2, -h + .2, .08), (h - .2, h - .2, (s - .75) if op else s - .1))] +
             ([((sx * (h - .215), -h + .2, .1), (sx * (h - .17), h - .2, s - .06)) for sx in (-1, 1)] +
              [((-h + .2, sy * (h - .215), .1), (h - .2, sy * (h - .17), s - .06)) for sy in (-1, 1)] if op else []), bev=0)
        fr = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                fr += [((sx * h, sy * h, 0), (sx * (h - .34), sy * (h - .1), s)), ((sx * h, sy * (h - .02), .002), (sx * (h - .1), sy * (h - .34), s - .002))]
        for z in (.0, s - .3):
            for sy in (-1, 1):
                fr.append(((-h + .32, sy * (h - .008), z + .006), (h - .32, sy * (h - .1), z + .3 - .006)))
                fr.append(((sy * (h - .008), -h + .32, z + .008), (sy * (h - .1), h - .32, z + .3 - .008)))
        mbox(a, "Frame", "board", fr, bev=.02)
        if not op:
            w = (s - .1) / 5
            mbox(a, "Lid", "oak", [((-h + .05 + k * w + .02, -h + .05, s - .11), (-h + .05 + (k + 1) * w - .02, h - .05, s)) for k in range(5)], bev=.02, keep=True)
            mbox(a, "LidBat", "board", [((-h + .1, y - .16, s - .01), (h - .1, y + .16, s + .1)) for y in (-.95, .95)], bev=.02)
        else:
            def straw(bm):
                for k in range(80):
                    x, y = (h01(k, 1) - .5) * (s - 1.25), (h01(k, 2) - .5) * (s - 1.25)
                    m = Matrix.Translation((x, y, s - .72 + .1 * h01(k, 5))) @ Matrix.Rotation(h01(k, 3) * 6.28, 4, "Z") @ Matrix.Rotation((h01(k, 4) - .5) * .7, 4, "Y") @ Matrix.Diagonal((.75, .035, .03, 1))
                    bmesh.ops.create_cube(bm, size=1, matrix=m)
            mesh(a, "Straw", "wicker", straw)
            for k, (x, y) in enumerate(((-.6, -.5), (.05, -.6), (.65, -.45), (-.35, .3), (.4, .35))):
                a.lathe(f"Bot{k}", [(0, 0), (.21, 0), (.22, .6), (.18, .78), (.08, .92), (.08, 1.14), (0, 1.14)], ("caf_green", "leather", "caf_green")[k % 3], seg=12,
                        loc=(x, y, s - 1.05))
                cyl(a, f"Cork{k}", "wicker", (x, y, s + .07), .07, .1, seg=8, bev=.015)
        ztext = (s - .12) / 2 + .06
        mbox(a, "StenPlate", "oak", [((-s * .33, -h + .06, ztext - .28), (s * .33, -h + .16, ztext + .28))], bev=.015)
        text(a, "Sten", stencil, .42 if s > 3 else .4, (0, -h + .055, ztext), "black", depth=.03)
        mbox(a, "Nails", "steel_dk", [((sx * (h - .17) - .03, -h - .012, z - .03), (sx * (h - .17) + .03, -h + .02, z + .03)) for sx in (-1, 1) for z in (.15, .75, s - .75, s - .15)], bev=0)

with A("WorkbenchVice", "Box", "Plank bench, iron vice front right, drawer") as a:
    W, D, H = 6.9, 2.6, 4.05
    mbox(a, "Top", "board", [((-W / 2, -D / 2 + k * D / 4 + .012, H - .32), (W / 2, -D / 2 + (k + 1) * D / 4 - .012, H - .01 * (k % 2))) for k in range(4)], bev=.03)
    LX, LY = W / 2 - .5, D / 2 - .35
    mbox(a, "Legs", "board_dk", [((sx * LX - .22, sy * LY - .22, 0), (sx * LX + .22, sy * LY + .22, H - .3)) for sx in (-1, 1) for sy in (-1, 1)], bev=.04)
    mbox(a, "Aprons", "board_dk", [((-LX, sy * LY - .1, H - .95), (LX, sy * LY + .1, H - .3)) for sy in (-1, 1)] +
         [((sx * LX - .1, -LY, z), (sx * LX + .1, LY, z + .4)) for sx in (-1, 1) for z in (.55, H - .72)], bev=.02)
    mbox(a, "Shelf", "board", [((-LX - .15, -LY + .1 + k * .62, .93), (LX + .15, -LY + .1 + (k + 1) * .62 - .03, 1.06)) for k in range(3)], bev=.02)
    drawer(a, 1, -2.0, -.1, H - .87, H - .38, -LY - .1, "board", "bar", "steel_dk")
    # vice: fixed jaw bolted to the bench edge, sliding jaw, screw, tommy bar
    vx, z = 2.2, H - .02
    mbox(a, "ViceBase", "sea_iron", [((vx - .42, -.95, z), (vx + .42, .1, z + .2)), ((vx - .3, -.75, z + .15), (vx + .3, -.15, z + .62)),
                                     ((vx - .5, -.8, z + .55), (vx + .5, -.42, z + 1.0)), ((vx - .17, -1.7, z + .28), (vx + .17, .2, z + .54)),
                                     ((vx - .48, -1.5, z + .5), (vx + .48, -1.15, z + 1.0)), ((vx - .28, -1.62, z + .2), (vx + .28, -1.2, z + .6))], bev=.045)
    mbox(a, "ViceJaws", "steel", [((vx - .47, -.86, z + .78), (vx + .47, -.79, z + .99)), ((vx - .47, -1.16, z + .78), (vx + .47, -1.09, z + .99))], bev=.01)
    a.tube("ViceScrew", (vx, -1.55, z + .4), (vx, -2.0, z + .4), .09, .09, "steel_dk", seg=10)
    cyl(a, "ViceHead", "steel_dk", (vx, -1.95, z + .4), .14, .16, (0, -1, 0), seg=10)
    a.tube("ViceBar", (vx - .5, -2.03, z + .2), (vx + .5, -2.03, z + .6), .035, .035, "steel", seg=8, cap_round=1)
    cyl(a, "Bolt1", "steel_dk", (vx - .3, .0, z + .18), .07, .07, seg=6, bev=.01)
    cyl(a, "Bolt2", "steel_dk", (vx + .3, .0, z + .18), .07, .07, seg=6, bev=.01)
    # tools on the bench
    ptube(a, "HammerH", "oak", [(-2.6, -.6, H + .1), (-1.9, -.35, H + .08), (-1.25, -.1, H + .1)], [.075, .055, .06], seg=8)
    M = Matrix.Translation((-1.22, -.09, H + .11)) @ Matrix.Rotation(R(21 + 90), 4, "Z")
    mbox(a, "HammerHead", "steel_dk", [((-.38, -.11, -.12), (.2, .11, .12)), ((.16, -.14, -.13), (.32, .14, .13))], bev=.03, M=M)
    mbox(a, "ToolBox", "caf_green", [((-3.2, .2, H - .03), (-1.5, .95, H + .65)), ((-3.24, .16, H + .5), (-1.46, .99, H + .68))], bev=.04)
    ptube(a, "ToolBoxH", "steel_dk", [(-2.7, .57, H + .66), (-2.7, .57, H + .85), (-2.0, .57, H + .85), (-2.0, .57, H + .66)], .045, seg=6)
    tin(a, 1, .3, .6, H - .01, .3, .6, "sea_red", "steel_dk", "caf_cream")
    tin(a, 2, .95, .75, H - .01, .22, .45, "brass", "steel_dk")
    mbox(a, "Planks2", "teak", [((-2.9, -.6, 1.05), (1.6, -.1, 1.25)), ((-2.6, -.2, 1.24), (1.9, .4, 1.44))], bev=.02)

with A("CoiledRope", "Hull", "Laid hemp hawser, coiled") as a:
    path, per = [], 32
    levels = [(1.32, .16), (1.31, .46), (1.33, .76), (1.01, .8), (1.0, .5)]
    tot = len(levels) * per
    for i in range(tot + 1):
        f = i / per
        j = min(int(f), len(levels) - 1)
        k = min(j + 1, len(levels) - 1)
        u = max(0, (f - j) - .75) / .25
        u = u * u * (3 - 2 * u)
        rr = levels[j][0] * (1 - u) + levels[k][0] * u
        z = levels[j][1] * (1 - u) + levels[k][1] * u
        t = math.tau * f
        path.append((rr * math.cos(t), rr * math.sin(t), z))
    tail = [(1.06, .4, .19), (1.3, .85, .55), (1.05, 1.05, .98), (.6, 1.2, .99), (.1, .95, .97), (-.3, .55, .98)]

    def laid(role, pts, pitch=1.1, r=.092, off=.082):
        """Three strands wound round the path: real laid rope."""
        pts = [Vector(p) for p in pts]
        step, res, acc = pitch / 5, [pts[0]], 0.0
        for p, q in zip(pts, pts[1:]):
            L = (q - p).length
            while acc + step <= L:
                acc += step
                res.append(p.lerp(q, acc / L))
            acc -= L
        res.append(pts[-1])
        for m in range(3):
            st = []
            for i, p in enumerate(res):
                t = (res[min(i + 1, len(res) - 1)] - res[max(i - 1, 0)]).normalized()
                u = t.cross(Vector((0, 0, 1))).normalized()
                v = u.cross(t)
                g = math.tau * (i / 5 + m / 3)
                st.append(p + (u * math.cos(g) + v * math.sin(g)) * off)
            ptube(a, f"{role}{m}", "twine", st, r, seg=5)
    laid("Coil", path)
    tp = smooth_profile([(x, y) for x, y, _ in tail], 7)
    tz = smooth_profile([(z, 0) for *_, z in tail], 7)
    pts = [(p[0], p[1], q[0]) for p, q in zip(tp, tz)]
    laid("Tail", pts)
    e, e2 = Vector(pts[-1]), Vector(pts[-2])
    ptube(a, "Whip", "canvas", [e2 + (e2 - e) * .3, e + (e - e2) * .1], .185, seg=9)

with A("WaterBarrel", "Hull", "Oak barrel, separate lid, brass tap") as a:
    H, n = 4.1, 18

    def rad(z):
        return 1.2 + .26 * (1 - ((z - H / 2) / (H / 2)) ** 2)

    def staves(bm):
        zs = [0, .5, 1.1, 1.75, 2.35, 3.0, 3.6, H]
        rows = []
        for z in zs:
            row = []
            for i in range(n):
                for f, k in ((0, .972), (.09, 1.0), (.5, 1.004), (.91, 1.0)):
                    t = math.tau * (i + f) / n
                    row.append(bm.verts.new((rad(z) * k * math.cos(t), rad(z) * k * math.sin(t), z)))
            rows.append(row)
        inner = [bm.verts.new((v.co.x * .9, v.co.y * .9, H)) for v in rows[-1]]
        deep = [bm.verts.new((v.co.x * .9, v.co.y * .9, H - .3)) for v in rows[-1]]
        rows += [inner, deep]
        m = len(rows[0])
        for j in range(len(rows) - 1):
            for i in range(m):
                i2 = (i + 1) % m
                bm.faces.new((rows[j][i], rows[j][i2], rows[j + 1][i2], rows[j + 1][i]))
        bm.faces.new(rows[0][::-1])
        bm.faces.new(deep)
    mesh(a, "Staves", "oak", staves)
    for k, (z, h) in enumerate(((.12, .3), (.95, .24), (2.9, .24), (H - .42, .3))):
        r0, r1 = rad(z), rad(z + h)
        a.lathe(f"Hoop{k}", [(r0 - .06, z), (r0 + .035, z), (r1 + .035, z + h), (r1 - .06, z + h)], "sea_iron", seg=36, closed=True)
        t = R(-60 + k * 9)
        rm = (r0 + r1) / 2 + .015
        cyl(a, f"Rivet{k}", "steel_dk", (rm * math.cos(t), rm * math.sin(t), z + h / 2), .05, .035, (math.cos(t), math.sin(t), 0), seg=8, bev=.01)
    a.lathe("Lid", [(0, 0), (1.27, 0), (1.3, .03), (1.3, .12), (1.27, .15), (0, .15)], "board", seg=32, loc=(0, 0, H - .02), keep=True)
    mbox(a, "LidBat", "board_dk", [((-1.05, y - .13, H + .12), (1.05, y + .13, H + .24)) for y in (-.55, .55)], bev=.02)
    ptube(a, "LidH", "twine", [(-.25, 0, H + .1), (-.22, 0, H + .28), (0, 0, H + .36), (.22, 0, H + .28), (.25, 0, H + .1)], .05, seg=8)
    y = -rad(.72)
    rev(a, "Tap", "brass", [(0, -.1), (.09, -.1), (.12, 0), (.12, .05), (.07, .08), (.07, .3), (.1, .32), (.1, .44), (0, .46)], (0, y, .72), (0, -1, 0), 12)
    a.tube("TapSpout", (0, y - .37, .76), (0, y - .37, .45), .075, .055, "brass", seg=10)
    a.tube("TapStem", (0, y - .37, .78), (0, y - .37, 1.0), .035, .035, "brass", seg=8)
    a.tube("TapBar", (-.16, y - .37, 1.0), (.16, y - .37, 1.0), .035, .035, "brass", seg=8, cap_round=1)

with A("WeightTube", "Hull", "Cast-iron clockwork weight tube, one 15.0 storey, stacks floor to floor through the 14.55 ceiling") as a:
    H, r = 15.0, .92
    a.lathe("Tube", [(0, 0), (r, 0), (r, H), (0, H)], "sea_iron", seg=24)
    for k, z in enumerate((0, 4.7, 9.4, H - .8)):
        dbl = 0 < k < 3
        a.lathe(f"Fl{k}", [(r - .04, z), (1.1, z), (1.125, z + .04), (1.125, z + (.13 if dbl else .3)), (1.1, z + (.15 if dbl else .34)), (r - .04, z + (.15 if dbl else .34))], "sea_iron",
                seg=24, closed=True)
        if dbl:
            a.lathe(f"Fm{k}", [(r - .04, z + .18), (1.1, z + .18), (1.125, z + .22), (1.125, z + .31), (1.1, z + .35), (r - .04, z + .35)], "sea_iron", seg=24, closed=True)
            a.lathe(f"Gk{k}", [(r - .04, z + .13), (1.06, z + .13), (1.06, z + .2), (r - .04, z + .2)], "sea_red", seg=24, closed=True)
            for i in range(8):
                t = math.tau * (i + .5) / 8
                cyl(a, f"Bt{k}{i}", "steel_dk", (1.02 * math.cos(t), 1.02 * math.sin(t), z - .07), .055, .5, seg=6, bev=.012)
    # inspection door on the front, brass frame with a slot window onto the weight cable
    M = Matrix.Translation((0, 0, 0))
    mbox(a, "DoorFrame", "sea_iron", [((-.46, -1.0, 2.3), (.46, -.6, 4.0))], bev=.04, M=M)
    mbox(a, "Door", "caf_green", [((-.37, -1.07, 2.4), (.37, -.95, 3.9))], bev=.03, keep=True)
    mbox(a, "DoorHinge", "brass", [((-.44, -1.09, z), (-.3, -.98, z + .22)) for z in (2.55, 3.5)], bev=.02)
    knob(a, "DoorKnob", "brass", .24, -1.07, 3.15, .07)
    mbox(a, "Plate", "brass", [((-.42, -1.0, 5.55), (.42, -.8, 6.1))], bev=.03)
    text(a, "PlateT", "WEIGHT", .19, (0, -1.0, 5.83), "black", depth=.02)

# ================================================================== keeper's office
with A("KeeperDesk", "Box", "Pedestal desk; logbook, lamp, inkwell built in") as a:
    W, D, H = 6.6, 3.2, 3.75
    y0 = -D / 2 + .12
    for s in (-1, 1):
        x0, x1 = sorted((s * (W / 2 - .15), s * (W / 2 - 1.95)))
        mbox(a, f"Ped{s}", "teak", [((x0, y0, .3), (x1, D / 2 - .12, H - .2))], bev=.03)
        mbox(a, f"Plinth{s}", "wood_dk", [((x0 - .04, y0 - .04, 0), (x1 + .04, D / 2 - .08, .34))], bev=.03)
        zz = [.45, 1.42, 2.39, 3.0]
        for k in range(3):
            drawer(a, f"{'L' if s < 0 else 'R'}{k + 1}", x0 + .1, x1 - .1, zz[k], zz[k + 1] - .07 if k < 2 else H - .3, y0, "teak")
    drawer(a, "C", -1.25, 1.25, H - .78, H - .28, y0 + .1, "teak", "bar")
    mbox(a, "Kneehole", "teak", [((-1.4, y0 + .1, H - .85), (1.4, D / 2 - .2, H - .2)), ((-1.4, D / 2 - .35, .5), (1.4, D / 2 - .2, H - .5))], bev=.02)
    mbox(a, "Top", "teak", [((-W / 2, -D / 2, H - .24), (W / 2, D / 2, H))], bev=.05, seg=2)
    mbox(a, "Leather", "caf_green", [((-1.75, -1.42, H - .02), (1.75, .75, H + .018))], bev=.01)
    mbox(a, "Gallery", "teak", [((-W / 2 + .1, D / 2 - .14, H - .02), (W / 2 - .1, D / 2 - .04, H + .28))], bev=.03)
    book_open(a, 0, -.45, H + .015, 1.8, 1.25)
    oil_lamp(a, -2.55, .75, H, 1.1)
    # inkwell, pen, stacked books, papers
    mbox(a, "InkTray", "wood_dk", [((1.2, .95, H - .01), (2.3, 1.35, H + .1))], bev=.03)
    a.lathe("Ink", [(0, 0), (.14, 0), (.15, .05), (.13, .16), (.07, .2), (.08, .26), (0, .26)], "sea_navy", seg=12, loc=(1.5, 1.15, H + .09))
    ptube(a, "Pen", "brass", [(1.75, 1.1, H + .13), (2.25, 1.2, H + .13)], [.02, .035], seg=6)
    bk = [("sea_red", 0), ("sea_navy", .06), ("caf_green", -.05)]
    for k, (c, dx) in enumerate(bk):
        z = H - .01 + k * .2
        mbox(a, f"Bk{k}", c, [((2.0 + dx, -.55 + dx, z), (3.0 + dx, .2 + dx, z + .03)), ((2.0 + dx, -.55 + dx, z + .17), (3.0 + dx, .2 + dx, z + .2)),
                              ((2.0 + dx, .16 + dx, z + .01), (3.0 + dx, .2 + dx, z + .19))], bev=.008)
        mbox(a, f"BkP{k}", "paper_w", [((2.05 + dx, -.51 + dx, z + .02), (2.95 + dx, .17 + dx, z + .18))], bev=0)

with A("WoodChair", "Hull", "Spindle-back keeper's chair, seat 2.2 up") as a:
    SZ = 2.2
    s = smooth_profile

    def seat(bm):
        # D-shaped seat outline, saddle dished
        out = []
        for k in range(28):
            t = math.tau * k / 28
            c, sn = math.cos(t), math.sin(t)
            x = 1.06 * math.copysign(abs(c) ** .72, c) * (1.0 - .07 * (sn > 0) * sn)
            y = 1.02 * math.copysign(abs(sn) ** .72, sn)
            out.append((x, y))
        secs = [(.9, SZ - .2), (1.0, SZ - .12), (1.0, SZ - .03), (.95, SZ + .0)]
        vs = [[bm.verts.new((x * f, y * f, z)) for x, y in out] for f, z in secs]
        vs.append([bm.verts.new((x * .55, y * .55 + .03, SZ - .07)) for x, y in out])
        for j in range(len(vs) - 1):
            for k in range(28):
                k2 = (k + 1) % 28
                bm.faces.new((vs[j][k], vs[j][k2], vs[j + 1][k2], vs[j + 1][k]))
        bm.faces.new(vs[0][::-1])
        bm.faces.new(vs[-1])
    mesh(a, "Seat", "oak", seat)

    def turned(role, p0, p1, r):
        L = (Vector(p1) - Vector(p0)).length
        rev(a, role, "oak", [(0, 0), (r * .62, 0), (r * .7, L * .06), (r * .55, L * .2), (r * .95, L * .26), (r * .62, L * .3), (r, L * .55), (r * .95, L * .72),
                             (r * .6, L * .78), (r * .95, L * .82), (r * .6, L * .88), (r * .62, L), (0, L)], p0, Vector(p1) - Vector(p0), 10)
    feet = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            feet[sx, sy] = (Vector((sx * 1.0, sy * .98, 0)), Vector((sx * .68, sy * .66, SZ - .1)))
            turned(f"Leg{sx}{sy}", *feet[sx, sy], .135)
    lerp = lambda k, f: feet[k][0].lerp(feet[k][1], f)  # noqa: E731
    for sx in (-1, 1):
        a.tube(f"Str{sx}", lerp((sx, -1), .32), lerp((sx, 1), .32), .06, .06, "oak", seg=8)
    a.tube("StrM", lerp((-1, -1), .32).lerp(lerp((-1, 1), .32), .5), lerp((1, -1), .32).lerp(lerp((1, 1), .32), .5), .065, .065, "oak", seg=8)
    # back: two posts, five spindles, shaped crest rail
    crest = lambda x: (x, 1.16 - .12 * (x / .95) ** 2, 4.12)  # noqa: E731
    for sx in (-1, 1):
        ptube(a, f"Post{sx}", "oak", [(sx * .8, .78, SZ - .12), (sx * .84, .88, SZ + .8), (sx * .88, 1.05, 4.2)], [.095, .085, .07], seg=8)
    for k in range(5):
        x = -.52 + k * .26
        ptube(a, f"Sp{k}", "oak", [(x * .95, .8, SZ - .12), (x * .97, .9, SZ + .8), crest(x)], [.045, .062, .045], seg=6)

    def rail(bm):
        n = 12
        rows = []
        for i in range(n + 1):
            x = -1.06 + 2.12 * i / n
            y = 1.17 - .12 * (x / .95) ** 2
            top = 4.42 + .1 * math.cos(x / 1.06 * math.pi / 2) - (.1 if i in (0, n) else 0)
            bot = 3.98 + (.1 if i in (0, n) else 0)
            rows.append([bm.verts.new(p) for p in ((x, y - .07, bot), (x, y - .05, top - .03), (x, y, top), (x, y + .06, top - .03), (x, y + .05, bot))])
        for i in range(n):
            for k in range(5):
                k2 = (k + 1) % 5
                bm.faces.new((rows[i][k], rows[i][k2], rows[i + 1][k2], rows[i + 1][k]))
        bm.faces.new(rows[0])
        bm.faces.new(rows[-1][::-1])
    mesh(a, "Crest", "oak", rail)

with A("RadioTable", "Box", "Table with the valve radio set, headphones, mic and morse key") as a:
    W, D, H = 5.4, 2.7, 3.75
    mbox(a, "Top", "teak", [((-W / 2, -D / 2, H - .18), (W / 2, D / 2, H))], bev=.04, seg=2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg(a, f"Leg{sx}{sy}", "teak", sx * (W / 2 - .32), sy * (D / 2 - .3), 0, H - .16)
    mbox(a, "Apron", "teak", [((-W / 2 + .3, sy * (D / 2 - .3) - .05, H - .65), (W / 2 - .3, sy * (D / 2 - .3) + .05, H - .15)) for sy in (-1, 1)] +
         [((sx * (W / 2 - .32) - .05, -D / 2 + .3, H - .65), (sx * (W / 2 - .32) + .05, D / 2 - .3, H - .15)) for sx in (-1, 1)], bev=.015)
    # radio set: crackle grey case, sloped feet, big tuning dial, meters, speaker, toggles
    x0, x1, yf, yb, z0, z1 = -2.35, .75, -.35, 1.1, H + .1, H + 2.0
    mbox(a, "Case", "panel_dk", [((x0, yf, z0), (x1, yb, z1))], bev=.07, seg=2)
    mbox(a, "Face", "steel_dk", [((x0 + .1, yf - .05, z0 + .1), (x1 - .1, yf + .05, z1 - .1))], bev=.02)
    mbox(a, "Feet", "rubber", [((x - .12, y - .12, H - .01), (x + .12, y + .12, z0 + .03)) for x in (x0 + .3, x1 - .3) for y in (yf + .25, yb - .25)], bev=.02)
    dial(a, "Tune", (-.55, yf - .05, z0 + 1.2), .42, hands=(125,), ticks=16)
    for k, x in enumerate((-1.95, -1.3)):
        mbox(a, f"MeterF{k}", "black", [((x - .27, yf - .1, z0 + 1.15), (x + .27, yf - .02, z0 + 1.68))], bev=.03)
        mbox(a, f"Meter{k}", "caf_cream", [((x - .21, yf - .115, z0 + 1.3), (x + .21, yf - .08, z0 + 1.62))], bev=.01)
        mbox(a, f"Needle{k}", "sea_red", [((-.012, -.01, 0), (.012, .01, .27))], bev=0, M=Matrix.Translation((x, yf - .117, z0 + 1.31)) @ Matrix.Rotation(R(25 - 50 * k), 4, "Y"))
    cyl(a, "SpkR", "black", (.3, yf - .03, z0 + 1.25), .3, .05, (0, -1, 0), seg=20, bev=.015)
    mbox(a, "SpkBars", "steel_dk", [((.3 - .26, yf - .1, z0 + 1.25 + dz - .02), (.3 + .26, yf - .06, z0 + 1.25 + dz + .02)) for dz in (-.15, -.05, .05, .15)], bev=0)
    for k in range(5):
        x = -2.0 + k * .55
        rev(a, f"Kn{k}", "black", [(0, -.02), (.13, -.02), (.13, .05), (.1, .07), (.09, .17), (0, .18)], (x, yf - .05, z0 + .62), (0, -1, 0), 12)
        mbox(a, f"KnM{k}", "caf_cream", [((-.012, -.192, 0), (.012, -.17, .08))], bev=0, M=Matrix.Translation((x, yf - .05, z0 + .62)) @ Matrix.Rotation(R(k * 37 - 60), 4, "Y"))
    for k in range(4):
        a.tube(f"Tg{k}", (-1.85 + k * .32, yf - .03, z0 + .28), (-1.85 + k * .32, yf - .18, z0 + (.34 if k % 2 else .22)), .025, .035, "chrome", seg=6)
    cyl(a, "Lamp", "bulb", (.3, yf - .03, z0 + .28), .06, .07, (0, -1, 0), seg=10, bev=.02)
    ptube(a, "CaseH", "blk_metal", [(-1.4, .4, z1 - .03), (-1.4, .4, z1 + .16), (-.2, .4, z1 + .16), (-.2, .4, z1 - .03)], .05, seg=6)
    # headphones lying on top of the table, mic, morse key, message pad
    hc = Vector((1.75, .55, H + .13))
    ptube(a, "HpBand", "blk_metal", circ((hc.x, hc.y - .05, hc.z), .46, 14, 0, 180), .045, seg=6)
    for s in (-1, 1):
        cyl(a, f"HpCup{s}", "black", (hc.x + s * .54, hc.y - .1, hc.z + .06), .21, .19, (-s, 0, 0), seg=14, bev=.05)
    ptube(a, "HpCord", "black", [(1.21, .3, H + .05), (1.15, .0, H + .035), (1.0, -.25, H + .035), (.85, -.38, H + .15), (.6, -.4, z0 + .3)], .025, seg=6)
    mbox(a, "KeyBase", "wood_dk", [((1.2, -.95, H - .01), (1.75, -.25, H + .08))], bev=.02)
    a.tube("KeyArm", (1.47, -.35, H + .2), (1.47, -.85, H + .2), .035, .035, "brass", seg=8)
    mbox(a, "KeyPost", "brass", [((1.35, -.62, H + .06), (1.6, -.5, H + .25)), ((1.43, -.4, H + .06), (1.52, -.33, H + .2))], bev=.01)
    rev(a, "KeyKnob", "black", [(0, 0), (.04, 0), (.05, .06), (.12, .08), (.11, .13), (0, .14)], (1.47, -.83, H + .2), seg=12)
    cyl(a, "MicBase", "sea_iron", (2.25, -.55, H - .01), .24, .1, seg=16, bev=.04)
    a.tube("MicPole", (2.25, -.55, H + .05), (2.25, -.55, H + .75), .035, .035, "chrome", seg=8)
    a.lathe("MicHead", [(0, -.2), (.12, -.17), (.15, -.05), (.15, .08), (.11, .18), (0, .21)], "steel", seg=14, loc=(2.25, -.55, H + .85), rot=(R(-15), 0, 0))
    mbox(a, "Pad", "paper_w", [((-.7, -1.2, H - .01), (.35, -.5, H + .06))], bev=.01)
    mbox(a, "PadHead", "sea_navy", [((-.7, -.6, H + .01), (.35, -.49, H + .075))], bev=.01)
    mbox(a, "PadLines", "panel_dk", [((-.6, y, H + .05), (.2 - .3 * h01(k), y + .015, H + .064)) for k, y in enumerate((-.75, -.86, -.97))], bev=0)

with A("ChartCabinet", "Box", "Eight-drawer flat file; rolled charts on top") as a:
    W, D, H = 6.0, 2.4, 4.4
    mbox(a, "Plinth", "wood_dk", [((-W / 2 + .06, -D / 2 + .16, 0), (W / 2 - .06, D / 2 - .02, .42))], bev=.03)
    mbox(a, "Carcass", "oak", [((-W / 2 + .05, -D / 2 + .1, .38), (W / 2 - .05, D / 2, H - .15))], bev=.03)
    mbox(a, "Top", "oak", [((-W / 2, -D / 2, H - .18), (W / 2, D / 2 + .0, H))], bev=.05, seg=2)
    dh = (H - .2 - .48) / 8
    for k in range(8):
        z = .5 + k * dh
        mbox(a, f"Drawer{k + 1}", "oak", [((-W / 2 + .2, -D / 2 + .04, z), (W / 2 - .2, -D / 2 + .22, z + dh - .05))], bev=.02, keep=True)
        for x in (-1.7, 1.7):
            cup(a, f"Cup{k}{x}", "brass", x, -D / 2 + .04, z + dh / 2 - .03, .46, .15)
        mbox(a, f"Card{k}", "brass", [((-.36, -D / 2 + .015, z + .1), (.36, -D / 2 + .06, z + dh - .14))], bev=.01)
        mbox(a, f"CardP{k}", "paper_w", [((-.3, -D / 2 + .005, z + .135), (.3, -D / 2 + .05, z + dh - .175))], bev=0)
    for k, (y, z, r, w) in enumerate(((.75, .2, .2, 4.6), (.33, .17, .17, 4.0), (.55, .47, .16, 3.6))):
        x = (-.3, .1, -.1)[k]
        rev(a, f"Roll{k}", "paper_w", [(r * .55, .12), (r * .55, 0), (r, 0), (r, w), (r * .55, w), (r * .55, w - .12), (0, w - .12)][:0] or
            [(0, .1), (r * .6, .1), (r * .7, 0), (r, 0), (r, w), (r * .7, w), (r * .6, w - .1), (0, w - .1)], (x - w / 2, y, H + z - .012), (1, 0, 0), 14)
        ring(a, f"Tie{k}", "sea_red", (x - .05, y, H + z - .012), r - .02, r + .015, .12, (1, 0, 0), 14)
    # open chart, dividers, brass parallel rule
    mbox(a, "Chart", "caf_cream", [((-1.9, -1.05, H - .01), (.9, .1, H + .018))], bev=0)

    def coast(bm):
        pts = [(-1.8, -.2), (-1.3, -.35), (-1.0, -.15), (-.5, -.3), (-.3, .0), (-.9, .05), (-1.8, .05)]
        v = [bm.verts.new((x, y, H + .026)) for x, y in pts]
        b = [bm.verts.new((x, y, H + .01)) for x, y in pts]
        bm.faces.new(v)
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((v[i], b[i], b[j], v[j]))
    mesh(a, "ChartLand", "manila", coast)
    mbox(a, "ChartLines", "sea_navy", [((-1.8, y, H + .01), (.8, y + .012, H + .023)) for y in (-.9, -.6)] + [((x, -1.0, H + .01), (x + .012, .05, H + .0235)) for x in (-1.2, -.3, .5)], bev=0)
    for s in (-1, 1):
        a.tube(f"Div{s}", (1.75, -.2, H + .06), (1.75 + s * .22, -1.0, H + .03), .04, .012, "brass", seg=6)
    cyl(a, "DivK", "brass", (1.75, -.18, H - .01), .08, .12, seg=10, bev=.02)

with A("PotBellyStove", "Hull", "Flue runs to 14.62 (ceiling 14.55). Front door and ash door separate") as a:
    P = [(0, .55), (1.0, .55), (1.12, .62), (1.1, .78), (.96, .85), (.98, 1.15), (1.18, 1.6), (1.32, 2.1), (1.3, 2.55), (1.08, 3.05), (.86, 3.4), (.84, 3.5), (1.12, 3.56),
         (1.16, 3.62), (1.14, 3.72), (.9, 3.76), (.6, 3.86), (0, 3.9)]
    a.lathe("Body", P, "sea_iron", seg=28)
    for k, z in enumerate((1.32, 2.98)):
        rr = 1.06 if k == 0 else 1.13
        a.lathe(f"Rib{k}", [(rr - .1, z - .07), (rr + .03, z - .07), (rr + .06, z), (rr + .03, z + .07), (rr - .1, z + .07)], "blk_metal", seg=28, closed=True)
    ring(a, "FootRail", "chrome", (0, 0, 2.28), 1.45, 1.55, .1, seg=28)
    for k in range(4):
        t = R(45 + 90 * k)
        c, s_ = math.cos(t), math.sin(t)
        a.tube(f"RailB{k}", (1.25 * c, 1.25 * s_, 2.33), (1.5 * c, 1.5 * s_, 2.33), .04, .04, "chrome", seg=6)
        ptube(a, f"Leg{k}", "sea_iron", [(.82 * c, .82 * s_, .75), (1.12 * c, 1.12 * s_, .55), (1.18 * c, 1.18 * s_, .28), (1.3 * c, 1.3 * s_, .07), (1.42 * c, 1.42 * s_, .06)],
              [.16, .14, .1, .09, .11], seg=8)
    mbox(a, "HearthPad", "sea_stone", [((-1.6, -1.65, 0), (1.6, 1.6, .06))], bev=.02)
    # fire door with a mica window and glow, ash door
    mbox(a, "DoorFr", "blk_metal", [((-.52, -1.36, 1.72), (.52, -.9, 2.62))], bev=.05)
    mbox(a, "FireDoor", "sea_iron", [((-.44, -1.44, 1.78), (.44, -1.3, 2.56))], bev=.05, seg=2, keep=True)
    mbox(a, "Glow", "lighthouse_ember", [((-.28 + k * .2, -1.452, 1.98), (-.16 + k * .2, -1.4, 2.36)) for k in range(3)], bev=.01)
    mbox(a, "AshDoor", "sea_iron", [((-.5, -1.16, .95), (.5, -.8, 1.25))], bev=.03, keep=True)
    knob(a, "AshK", "brass", 0, -1.16, 1.1, .06)
    a.tube("DoorLatch", (.42, -1.42, 2.17), (.42, -1.68, 2.17), .035, .035, "steel_dk", seg=8)
    rev(a, "LatchCoil", "brass", [(0, 0), (.08, 0), (.09, .06), (.09, .2), (.06, .26), (0, .26)], (.42, -1.62, 2.17), (0, -1, 0), 10)
    for z in (1.95, 2.4):
        a.tube(f"DHinge{z}", (-.48, -1.4, z - .1), (-.48, -1.4, z + .1), .05, .05, "steel_dk", seg=8)
    ring(a, "LidRing", "blk_metal", (0, -.35, 3.83), .3, .42, .06, seg=18)
    a.lathe("LidLift", [(0, 0), (.05, 0), (.05, .1), (.1, .13), (.09, .2), (0, .22)], "brass", seg=10, loc=(0, -.35, 3.86))
    flue(a, 0, .3, 3.7, 14.62, .4)

with A("CoalBin", "Box", "Iron-bound coal box with a shovel") as a:
    W, H = 2.4, 1.75
    h = W / 2
    pl = []
    for k in range(3):
        z0, z1 = .08 + k * .56, .08 + (k + 1) * .56 - .03
        pl += [((-h, -h, z0), (h, -h + .14, z1)), ((-h, h - .14, z0), (h, h, z1)), ((-h + .01, -h + .1, z0), (-h + .15, h - .1, z1)), ((h - .15, -h + .1, z0), (h - .01, h - .1, z1))]
    mbox(a, "Boards", "board_dk", pl, bev=.02)
    mbox(a, "Base", "board_dk", [((-h + .05, -h + .05, .1), (h - .05, h - .05, .3))], bev=0)
    ang = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            ang += [((sx * (h + .03), sy * (h + .03), 0), (sx * (h - .28), sy * (h - .02), H + .06)), ((sx * (h + .025), sy * (h + .025), .003), (sx * (h - .02), sy * (h - .28), H + .055))]
    mbox(a, "Angles", "sea_iron", ang, bev=.012)

    def coal(bm):
        n = 9
        g = [[None] * (n + 1) for _ in range(n + 1)]
        for i in range(n + 1):
            for j in range(n + 1):
                x, y = -1.08 + 2.16 * i / n, -1.08 + 2.16 * j / n
                z = 1.35 + .35 * math.cos(x * 1.1) * math.cos(y * 1.1) * (1 - .1 * y) + .1 * (h01(i, j, 3) - .5)
                g[i][j] = bm.verts.new((x, y, z))
        for i in range(n):
            for j in range(n):
                bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
    mesh(a, "CoalBed", "black", coal)

    def lumps(bm):
        for k in range(46):
            x, y = (h01(k, 11) - .5) * 1.85, (h01(k, 12) - .5) * 1.85
            z = 1.38 + .37 * math.cos(x * 1.1) * math.cos(y * 1.1)
            r = .16 + .13 * h01(k, 13)
            m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(h01(k, 14) * 6, 4, Vector((h01(k, 15) - .5, h01(k, 16) - .5, .3)).normalized())
            vs = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)["verts"]
            for i, v in enumerate(vs):
                v.co = m @ (v.co * (.72 + .5 * h01(k, i)))
    mesh(a, "Lumps", "panel_dk", lumps)
    # shovel stuck in the coal
    d = Vector((.45, .35, 1.6)).normalized()
    p = Vector((.15, .1, 1.55))
    a.tube("ShH", p, p + d * 1.5, .055, .055, "oak", seg=8)
    a.tube("ShGrip", p + d * 1.5 + Vector((-.2, .15, 0)), p + d * 1.5 + Vector((.2, -.15, 0)), .06, .06, "oak", seg=8, cap_round=1)
    a.tube("ShSock", p - d * .25, p + d * .25, .1, .075, "steel_dk", seg=8)

with A("FilingCabinet", "Box", "Four-drawer steel cabinet, olive enamel. Place two side by side") as a:
    W, D, H = 2.36, 2.4, 6.0
    mbox(a, "Body", "caf_green", [((-W / 2, -D / 2 + .06, .12), (W / 2, D / 2, H))], bev=.04, seg=2)
    mbox(a, "Kick", "black", [((-W / 2 + .06, -D / 2 + .14, 0), (W / 2 - .06, D / 2 - .05, .16))], bev=.02)
    dh = (H - .3) / 4
    for k in range(4):
        z = .22 + k * dh
        mbox(a, f"Drawer{k + 1}", "caf_green", [((-W / 2 + .1, -D / 2 - .02, z), (W / 2 - .1, -D / 2 + .2, z + dh - .07))], bev=.035, seg=2, keep=True)
        pull(a, f"P{k}", "brass", 0, -D / 2 - .02, z + dh * .42, .62)
        mbox(a, f"Cd{k}", "brass", [((-.34, -D / 2 - .05, z + dh * .62), (.34, -D / 2, z + dh * .62 + .27))], bev=.012)
        mbox(a, f"CdP{k}", "paper_w", [((-.28, -D / 2 - .062, z + dh * .62 + .05), (.28, -D / 2 - .02, z + dh * .62 + .22))], bev=0)
    cyl(a, "Lock", "brass", (W / 2 - .3, -D / 2 + .08, H - .1), .05, .1, (0, -1, 0), seg=10, bev=.01)

# ================================================================== bunk room and galley
with A("KeeperBunkTwin", "Box", "Built-in berth, head at +Y, drawers on -X and +X sides. CleanMattress / Blanket / Pillow separate") as a:
    W, L = 4.88, 9.38
    hw, hl = W / 2, L / 2
    mbox(a, "Base", "teak", [((-hw + .12, -hl + .15, .3), (hw - .12, hl - .15, 1.5))], bev=.02)
    mbox(a, "Plinth", "wood_dk", [((-hw + .3, -hl + .3, 0), (hw - .3, hl - .3, .34))], bev=.02)
    mbox(a, "Rails", "teak", [((sx * (hw - .16), -hl + .1, 1.32), (sx * hw, hl - .1, 1.85)) for sx in (-1, 1)], bev=.04, seg=2)
    mbox(a, "Posts", "teak", [((sx * hw, sy * hl, 0), (sx * (hw - .32), sy * (hl - .32), 3.7 if sy > 0 else 2.75)) for sx in (-1, 1) for sy in (-1, 1)], bev=.04, seg=2)
    for sx in (-1, 1):
        for sy, z in ((-1, 2.75), (1, 3.7)):
            a.lathe(f"Fin{sx}{sy}", [(0, -.02), (.12, -.02), (.08, .04), (.15, .14), (.12, .25), (0, .3)], "teak", seg=12, loc=(sx * (hw - .16), sy * (hl - .16), z))
    # panelled head and foot boards
    for sy, top in ((-1, 2.5), (1, 3.45)):
        y0, y1 = sy * (hl - .22), sy * (hl - .1)
        n = 6
        w = (W - .6) / n
        mbox(a, f"End{sy}", "teak", [((-hw + .3 + k * w - .001, y0, .9), (-hw + .3 + (k + 1) * w + .001, y1, top - .05)) for k in range(n)] +
             [((-hw + .28, sy * (hl - .27), top - .14), (hw - .28, sy * (hl - .05), top + .06))], bev=.02)
    for s, side in ((-1, "L"), (1, "R")):
        M = Matrix.Rotation(R(90 * s), 4, "Z")   # local -Y faces -X / +X
        for k in range(3):
            xc = -2.85 + k * 2.85
            y = -(hw - .12)
            mbox(a, f"Drawer{side}{k + 1}", "teak", [((xc - 1.28, y - .07, .45), (xc + 1.28, y + .1, 1.22))], bev=.03, seg=2, keep=True, M=M)
            for dx in (-.6, .6):
                p = M @ Vector((xc + dx, y - .07, .85))
                rev(a, f"K{side}{k}{dx}", "brass", [(0, -.03), (.04, -.03), (.04, .06), (.09, .09), (.08, .15), (0, .17)], p, M.to_3x3() @ Vector((0, -1, 0)), 10)
    a.rbox("CleanMattress", (-hw + .17, -hl + .24, 1.45), (hw - .17, hl - .24, 2.2), "bed_w", bev=.16, seg=3, cuts=3, bulge=(0, 0, .06))
    a.rbox("CleanPillow", (-1.55, hl - 2.0, 2.12), (1.55, hl - .42, 2.72), "bed_w", bev=.22, seg=3, cuts=5, bulge=(.04, .06, .45), rot=(R(7), 0, 0))

    def blanket(bm):
        half = hw - .1
        prof = [(-half - .0, 1.72), (-half - .02, 1.95), (-half + .03, 2.18), (-half + .22, 2.31), (-half * .5, 2.335), (0, 2.345), (half * .5, 2.335), (half - .22, 2.31), (half - .03, 2.18),
                (half + .02, 1.95), (half, 1.72)]
        ny = 16
        y0, y1 = -hl + .25, hl - 2.55
        outer, inner = [], []
        for j in range(ny + 1):
            y = y0 + (y1 - y0) * j / ny
            ro, ri = [], []
            for i, (x, z) in enumerate(prof):
                side = i in (0, 1, 9, 10)
                rip = (.035 * math.sin(y * 3.1 + i) + .02 * math.sin(y * 7 + i * 2)) if side else .014 * math.sin(y * 1.9 + x * 1.3) + .009 * math.sin(y * 4.7 - x * 2.2)
                dx = math.copysign(rip, x) if side else 0
                dz = 0 if side else rip
                f = -.45 if j == 0 and not side else 0
                ro.append(bm.verts.new((x + dx, y, z + dz + (f if False else 0))))
                ri.append(bm.verts.new((x * .965 + dx, y, z - .1)))
            outer.append(ro)
            inner.append(ri)
        m = len(prof)
        for S, flip in ((outer, 0), (inner, 1)):
            for j in range(ny):
                for i in range(m - 1):
                    q = (S[j][i], S[j][i + 1], S[j + 1][i + 1], S[j + 1][i])
                    bm.faces.new(q if not flip else q[::-1])
        for j in range(ny):
            for i in (0, m - 1):
                bm.faces.new((outer[j][i], outer[j + 1][i], inner[j + 1][i], inner[j][i]))
        for j in (0, ny):
            for i in range(m - 1):
                bm.faces.new((outer[j][i], outer[j][i + 1], inner[j][i + 1], inner[j][i]))
    mesh(a, "CleanBlanket", "cab_navy", blanket, keep=True)
    # turned-down sheet and two red stripes near the foot

    def strip(role, sw, ya, yb_, lift):
        half = hw - .1

        def b(bm):
            prof = [(-half - .02 - lift, 1.8), (-half - .03 - lift, 2.0), (-half + .02 - lift, 2.2), (-half + .22, 2.33 + lift), (0, 2.37 + lift), (half - .22, 2.33 + lift), (half - .02 + lift, 2.2),
                    (half + .03 + lift, 2.0), (half + .02 + lift, 1.8)]
            rows = [[bm.verts.new((x, y, z)) for x, z in prof] for y in (ya, yb_)] + [[bm.verts.new((x * .96, y, z - .09)) for x, z in prof] for y in (yb_, ya)]
            m = len(prof)
            for j in range(4):
                for i in range(m - 1):
                    A_, B_ = rows[j], rows[(j + 1) % 4]
                    bm.faces.new((A_[i], A_[i + 1], B_[i + 1], B_[i]))
            for i in (0, m - 1):
                bm.faces.new([rows[j][i] for j in range(4)])
        mesh(a, role, sw, b)
    strip("Turn", "bed_w", hl - 3.15, hl - 2.45, .04)
    strip("Str1", "sea_red", -hl + 1.1, -hl + 1.4, .03)
    strip("Str2", "sea_red", -hl + 1.65, -hl + 1.8, .03)

with A("SeaChest", "Box", "Lid separate (hinge at the back)") as a:
    W, D = 4.0, 2.0
    hw, hd = W / 2, D / 2
    it = []
    for k in range(3):
        z0 = .16 + k * .45
        it += [((-hw, -hd, z0 + .008), (hw, hd, z0 + .45 - .008))]
    mbox(a, "Body", "teak", it, bev=.03)
    mbox(a, "Skirt", "wood_dk", [((-hw - .07, -hd - .07, 0), (hw + .07, hd + .07, .24))], bev=.04, seg=2)
    prof = [(-hd - .04, 1.5), (-hd - .04, 1.66), (-hd * .8, 1.92), (-hd * .42, 2.08), (0, 2.14), (hd * .42, 2.08), (hd * .8, 1.92), (hd + .04, 1.66), (hd + .04, 1.5)]

    def lid(x0, x1, pr):
        def b(bm):
            s = [[bm.verts.new((x, y, z)) for y, z in pr] for x in (x0, x1)]
            n = len(pr)
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((s[0][i], s[0][j], s[1][j], s[1][i]))
            bm.faces.new(s[0])
            bm.faces.new(s[1][::-1])
            bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > .9], offset=.03, segments=1, affect="EDGES")
        return b
    mesh(a, "Lid", "teak", lid(-hw - .04, hw + .04, prof), keep=True)
    big = [(y * 1.02, z + (.04 if i not in (0, len(prof) - 1) else 0)) for i, (y, z) in enumerate(prof)]
    for k, x in enumerate((-1.35, 1.35)):
        mesh(a, f"Strap{k}", "sea_iron", lid(x - .14, x + .14, big))
        mbox(a, f"StrapB{k}", "sea_iron", [((x - .14, -hd - .035, .2), (x + .14, hd + .035, 1.5))], bev=.015)
    mbox(a, "Corners", "brass", [((sx * (hw + .03), sy * (hd + .03), z), (sx * (hw - .3), sy * (hd - .3), z + .28)) for sx in (-1, 1) for sy in (-1, 1) for z in (.2, 1.2)], bev=.02)
    mbox(a, "Lock", "brass", [((-.24, -hd - .06, 1.0), (.24, -hd + .02, 1.46)), ((-.12, -hd - .1, 1.24), (.12, -hd - .02, 1.75))], bev=.025)
    mbox(a, "Keyhole", "black", [((-.03, -hd - .07, 1.06), (.03, -hd - .04, 1.2))], bev=0)
    for s in (-1, 1):   # rope beckets
        mbox(a, f"Cleat{s}", "wood_dk", [((s * (hw - .02), y - .14, .95), (s * (hw + .16), y + .14, 1.2)) for y in (-.5, .5)], bev=.03)
        ptube(a, f"Becket{s}", "twine", [(s * (hw + .08), -.5, 1.05), (s * (hw + .2), -.42, .8), (s * (hw + .24), 0, .62), (s * (hw + .2), .42, .8), (s * (hw + .08), .5, 1.05)], .07, seg=8)

with A("GalleyCounterSink", "Box", "Painted cupboard, enamel sink, brass hand pump, plate rack") as a:
    W, D, H = 5.4, 2.7, 4.1
    hw, yf = W / 2, -D / 2 + .15
    sx0, sx1 = -.1, 2.3       # sink bay
    mbox(a, "Carcass", "caf_green", [((-hw + .05, yf, .35), (hw - .05, D / 2, H - 1.02)), ((-hw + .05, yf, H - 1.1), (sx0, D / 2, H - .15)), ((sx1, yf, H - 1.1), (hw - .05, D / 2, H - .15)),
                                     ((sx0 - .05, D / 2 - .35, H - 1.1), (sx1 + .05, D / 2, H - .15))], bev=.02)
    mbox(a, "Kick", "wood_dk", [((-hw + .12, yf + .22, 0), (hw - .12, D / 2 - .05, .4))], bev=.02)
    mbox(a, "Worktop", "oak", [((-hw, -D / 2, H - .18), (sx0 + .02, D / 2, H)), ((sx1 - .02, -D / 2, H - .18), (hw, D / 2, H)), ((sx0 - .02, D / 2 - .42, H - .176), (sx1 + .02, D / 2, H - .004))], bev=.03)
    mbox(a, "Splash", "sea_white_tower", [((-hw + .02, D / 2 - .1, H - .02), (hw - .02, D / 2, H + .75))], bev=.03)
    mbox(a, "SplashCap", "oak", [((-hw, D / 2 - .2, H + .72), (hw, D / 2, H + .82))], bev=.025)
    # belfast sink, open topped

    def sink(bm):
        x0, x1, y0, y1, z0, z1 = sx0 + .02, sx1 - .02, -D / 2 - .06, D / 2 - .42, H - 1.05, H + .03
        t = .14
        o = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        n = [(x0 + t, y0 + t), (x1 - t, y0 + t), (x1 - t, y1 - t), (x0 + t, y1 - t)]
        f = [(x + (.08 if x < 1 else -.08), y + (.08 if y < 0 else -.08)) for x, y in n]
        L = [[bm.verts.new((x, y, z)) for x, y in lp] for lp, z in ((o, z0), (o, z1), (n, z1), (f, z0 + .16))]
        for j in range(3):
            for i in range(4):
                k = (i + 1) % 4
                bm.faces.new((L[j][i], L[j][k], L[j + 1][k], L[j + 1][i]))
        bm.faces.new(L[0][::-1])
        bm.faces.new(L[3])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > .7], offset=.045, segments=2, profile=.5, affect="EDGES", clamp_overlap=True)
    mesh(a, "CleanSink", "porcelain", sink, keep=True)
    cyl(a, "Drain", "brass", (1.1, -.2, H - .92), .14, .06, seg=14, bev=.015)
    # hand pump behind the sink
    px, py = 1.1, D / 2 - .24
    a.lathe("Pump", [(0, 0), (.22, 0), (.22, .08), (.14, .12), (.12, .5), (.16, .55), (.16, 1.0), (.2, 1.05), (.18, 1.14), (.05, 1.2), (.05, 1.35), (0, 1.36)], "brass", seg=14, loc=(px, py, H - .02))
    ptube(a, "PumpSpout", "brass", [(px, py - .08, H + .75), (px, py - .35, H + .82), (px, py - .62, H + .78), (px, py - .7, H + .58)], [.09, .075, .07, .065], seg=8)
    ptube(a, "PumpLever", "sea_iron", [(px, py, H + 1.3), (px + .3, py, H + 1.34), (px + .75, py, H + 1.2), (px + 1.05, py, H + .85)], [.045, .045, .04, .06], seg=8)
    # doors and drawers
    drawer(a, 1, -hw + .15, -1.35, H - .82, H - .26, yf, "caf_green", "cup")
    drawer(a, 2, -1.25, sx0 - .1, H - .82, H - .26, yf, "caf_green", "cup")
    panel_door(a, "DoorA", -hw + .15, -1.35, .48, H - .92, yf, "caf_green", hinge="L")
    panel_door(a, "DoorB", -1.25, sx0 - .1, .48, H - .92, yf, "caf_green", hinge="R")
    panel_door(a, "DoorC", sx0 + .05, 1.07, .48, H - 1.15, yf, "caf_green", hinge="L")
    panel_door(a, "DoorD", 1.15, sx1 + .05, .48, H - 1.15, yf, "caf_green", hinge="R")
    # crockery: stacked plates, jug, bread board
    for k in range(4):
        a.lathe(f"Plate{k}", [(0, 0), (.24, 0), (.42, .05), (.42, .075), (.24, .03), (0, .03)], "caf_cream" if k % 2 else "porcelain", seg=20, loc=(-1.9, .55, H - .005 + k * .028))
    a.lathe("Jug", smooth_profile([(.2, 0), (.3, .2), (.3, .45), (.18, .72), (.2, .88)], 3) + [(.16, .88), (.14, .72), (0, .6), (0, 0)], "sea_navy", seg=16, loc=(-1.0, .75, H - .01))
    ptube(a, "JugH", "sea_navy", circ((-1.0 + .24, .75, H + .48), .22, 10, -75, 75, "y"), .035, seg=6)
    mbox(a, "Board", "birch", [((-2.45, -.95, H - .01), (-1.2, -.15, H + .09))], bev=.03, seg=2)
    a.lathe("Loaf", smooth_profile([(0, 0), (.2, .06), (.27, .3), (.26, .55), (.18, .78), (0, .85)], 3), "caf_pastry", seg=12, loc=(-2.25, -.55, H + .3), rot=(0, R(90), 0))

with A("CookStove", "Box", "Coal range; flue runs to 14.62 (ceiling 14.55). Oven and fire doors separate") as a:
    W, D, H = 3.0, 2.6, 3.95
    hw, yf = W / 2, -D / 2 + .12
    mbox(a, "Body", "sea_iron", [((-hw + .08, yf, .55), (hw - .08, D / 2, H - .16))], bev=.04, seg=2)
    mbox(a, "Hob", "blk_metal", [((-hw, -D / 2, H - .2), (hw, D / 2, H))], bev=.045, seg=2)
    mbox(a, "Skirt", "sea_iron", [((-hw + .12, yf + .05, .4), (hw - .12, D / 2 - .05, .6))], bev=.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ptube(a, f"Leg{sx}{sy}", "sea_iron", [(sx * (hw - .3), sy * (D / 2 - .35), .6), (sx * (hw - .22), sy * (D / 2 - .28), .32), (sx * (hw - .2), sy * (D / 2 - .26), .08), (sx * (hw - .1), sy * (D / 2 - .18), .06)],
                  [.17, .12, .08, .1], seg=8)
    # doors: enamel fronts
    mbox(a, "OvenDoor", "caf_cream", [((-.35, yf - .12, .95), (hw - .2, yf + .04, 2.75))], bev=.05, seg=2, keep=True)
    mbox(a, "FireDoor", "caf_cream", [((-hw + .2, yf - .12, 2.0), (-.48, yf + .04, 2.75))], bev=.045, seg=2, keep=True)
    mbox(a, "AshDoor", "caf_cream", [((-hw + .2, yf - .12, .95), (-.48, yf + .04, 1.88))], bev=.045, seg=2, keep=True)
    mbox(a, "TopPanel", "caf_cream", [((-hw + .2, yf - .07, 2.88), (hw - .2, yf + .04, H - .3))], bev=.03)
    mbox(a, "Vents", "black", [((-1.12 + k * .16, yf - .13, 1.15), (-1.05 + k * .16, yf - .08, 1.5)) for k in range(4)], bev=0)
    mbox(a, "Glow", "lighthouse_ember", [((-1.12 + k * .16, yf - .13, 2.2), (-1.05 + k * .16, yf - .08, 2.45)) for k in range(4)], bev=0)
    dial(a, "Thermo", (.47, yf - .12, 2.3), .2, hands=(110,), ticks=8)
    pull(a, "OvenH", "brass", .47, yf - .12, 1.75, 1.0)
    for z in (2.62, 1.75):
        knob(a, f"Kf{z}", "brass", -.6, yf - .12, z, .06)
    for k in range(3):
        rev(a, f"Dk{k}", "brass", [(0, -.03), (.1, -.03), (.1, .06), (.07, .1), (0, .11)], (-.9 + .9 * k, yf - .07, 3.27), (0, -1, 0), 12)
    # towel rail
    a.tube("Rail", (-hw + .1, -D / 2 - .16, H - .35), (hw - .1, -D / 2 - .16, H - .35), .05, .05, "brass", seg=10, cap_round=.8)
    for sx in (-1, 1):
        a.tube(f"RailB{sx}", (sx * (hw - .35), yf + .02, H - .35), (sx * (hw - .35), -D / 2 - .16, H - .35), .04, .04, "brass", seg=8)
    mbox(a, "Towel", "sea_red", [((.35, -D / 2 - .25, H - 1.25), (.95, -D / 2 - .205, H - .3)), ((.35, -D / 2 - .115, H - 1.05), (.95, -D / 2 - .07, H - .3)), ((.35, -D / 2 - .25, H - .315), (.95, -D / 2 - .07, H - .275))], bev=.015)
    # hotplates
    for k, (x, y, r) in enumerate(((-.72, -.45, .46), (.72, -.45, .46), (.72, .55, .32))):
        ring(a, f"Plate{k}", "sea_iron", (x, y, H - .02), r * .62, r, .07, seg=20)
        cyl(a, f"PlateC{k}", "sea_iron", (x, y, H - .02), r * .56, .06, seg=16, bev=.015)
    # back shelf + kettle
    mbox(a, "Back", "blk_metal", [((-hw + .05, D / 2 - .1, H - .05), (hw - .05, D / 2, H + 1.1)), ((-hw + .02, D / 2 - .62, H + 1.05), (hw - .02, D / 2, H + 1.17))], bev=.025)
    for sx in (-1, 1):
        prism(a, f"Brk{sx}", [(sx * (hw - .3) - .03, H + 1.08), (sx * (hw - .3) + .03, H + 1.08), (sx * (hw - .3) + .03, H + .6), (sx * (hw - .3) - .03, H + .6)], D / 2 - .2, D / 2 - .05, "blk_metal")
    kx, ky = .72, -.45
    a.lathe("Kettle", smooth_profile([(.36, 0), (.45, .08), (.45, .3), (.32, .52), (.17, .6)], 3) + [(.17, .64), (.05, .68), (.05, .72), (.08, .76), (.06, .82), (0, .83), (0, 0)], "lighthouse_copper", seg=18, loc=(kx, ky, H + .04))
    ptube(a, "KSpout", "lighthouse_copper", [(kx - .35, ky - .05, H + .24), (kx - .55, ky - .08, H + .36), (kx - .65, ky - .1, H + .58), (kx - .75, ky - .11, H + .62)], [.1, .075, .055, .05], seg=8)
    ptube(a, "KHandle", "wood_dk", circ((kx, ky, H + .55), .37, 10, 15, 165, "y"), .04, seg=6)
    ptube(a, "KHandleB", "lighthouse_copper", [(kx + .36, ky, H + .66), (kx + .33, ky, H + .5)], .035, seg=6)
    ptube(a, "KHandleC", "lighthouse_copper", [(kx - .36, ky, H + .66), (kx - .33, ky, H + .5)], .035, seg=6)
    tin(a, 1, -1.0, D / 2 - .33, H + 1.165, .2, .45, "sea_navy", "brass", "caf_cream")
    tin(a, 2, .95, D / 2 - .33, H + 1.165, .17, .36, "sea_red", "brass", "caf_cream")
    flue(a, -.45, D / 2 - .62 + .15, H - .05, 14.62, .4)

with A("SmallTable", "Box", "Supper table: oil lamp, mug, enamel plate, chart cards") as a:
    W, H = 3.9, 3.75
    h = W / 2
    mbox(a, "Top", "oak", [((-h, -h + k * W / 5 + .008, H - .18), (h, -h + (k + 1) * W / 5 - .008, H)) for k in range(5)], bev=.025)
    q = h - .35
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg(a, f"Leg{sx}{sy}", "oak", sx * q, sy * q, 0, H - .16, r=.19, sq=.19)
    mbox(a, "Apron", "oak", [((-q, sy * q - .05, H - .68), (q, sy * q + .05, H - .15)) for sy in (-1, 1)] + [((sx * q - .05, -q, H - .68), (sx * q + .05, q, H - .15)) for sx in (-1, 1)], bev=.015)
    oil_lamp(a, .1, .9, H, 1.15)
    a.lathe("Plate", [(0, 0), (.32, 0), (.52, .07), (.52, .1), (.32, .04), (0, .04)], "porcelain", seg=22, loc=(-.7, -.75, H - .005))
    a.lathe("PlateRim", [(.505, .066), (.53, .07), (.53, .105), (.505, .105)], "sea_navy", seg=22, loc=(-.7, -.75, H - .005), closed=True)
    mug(a, 1, .3, -.95, H, "sea_navy")
    ptube(a, "Fork", "steel", [(-1.45, -1.05, H + .02), (-1.42, -.6, H + .02), (-1.4, -.35, H + .035)], [.03, .018, .035], seg=6)
    for k in range(4):   # playing cards
        M = Matrix.Translation((1.0 + .15 * k, .05 + .2 * (k % 2), H + .008 + k * .006)) @ Matrix.Rotation(R(25 * k - 30), 4, "Z")
        mbox(a, f"Card{k}", "paper_w", [((-.13, -.18, -.012), (.13, .18, .008))], bev=0, M=M)
        mbox(a, f"Pip{k}", "sea_red" if k % 2 else "black", [((-.04, -.04, 0), (.04, .04, .014))], bev=0, M=M @ Matrix.Rotation(R(45), 4, "Z"))

# ================================================================== watch room
with A("LensClockworkDrive", "Box", "Brass clockwork in a glazed iron case, 4.5 tall. DriveShaft stands on top") as a:
    h, H = 2.05, 4.5
    mbox(a, "Base", "sea_iron", [((-h - .05, -h - .05, 0), (h + .05, h + .05, .34)), ((-h + .08, -h + .08, .3), (h - .08, h - .08, .52))], bev=.05, seg=2)
    mbox(a, "Head", "sea_iron", [((-h - .05, -h - .05, H - .28), (h + .05, h + .05, H)), ((-h + .06, -h + .06, H - .4), (h - .06, h - .06, H - .25))], bev=.05, seg=2)
    q = h - .2
    for sx in (-1, 1):
        for sy in (-1, 1):
            a.lathe(f"Col{sx}{sy}", [(0, .5), (.17, .5), (.17, .62), (.11, .7), (.1, 2.2), (.13, 2.25), (.13, 2.35), (.1, 2.4), (.11, H - .6), (.17, H - .5), (.17, H - .38), (0, H - .38)], "brass", seg=14,
                    loc=(sx * q, sy * q, 0))
    g = .02
    mbox(a, "CleanGlass", "glass", [((-q + .08, sy * q - g, .5), (q - .08, sy * q + g, H - .38)) for sy in (-1, 1)] + [((sx * q - g, -q + .08, .5), (sx * q + g, q - .08, H - .38)) for sx in (-1, 1)], bev=0, keep=True)
    # frame plates
    for k, x in enumerate((-1.15, 1.15)):
        def fr(bm, x=x):
            for pts in ([(-1.35, .48), (-1.05, .48), (-.42, 3.5), (-.7, 3.5)], [(1.05, .48), (1.35, .48), (.7, 3.5), (.42, 3.5)], [(-.72, 3.3), (.72, 3.3), (.72, 3.62), (-.72, 3.62)], [(-1.2, 1.45), (1.2, 1.45), (1.12, 1.75), (-1.12, 1.75)]):
                lo = [bm.verts.new((x - .07, y, z)) for y, z in pts]
                hi = [bm.verts.new((x + .07, y, z)) for y, z in pts]
                for i in range(4):
                    j = (i + 1) % 4
                    bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
                bm.faces.new(lo)
                bm.faces.new(hi[::-1])
        mesh(a, f"Frame{k}", "caf_green", fr)
    # drum with cable
    zc = 1.6
    a.tube("Axle1", (-1.35, 0, zc), (1.4, 0, zc), .09, .09, "steel_dk", seg=10)
    pr = [(0, 0), (.72, 0), (.72, .08), (.5, .1)]
    n = 11
    for i in range(n):
        x = .1 + i * .098
        pr += [(.5, x + .01), (.56, x + .049), (.5, x + .088)]
    pr += [(.5, 1.18), (.72, 1.2), (.72, 1.28), (0, 1.28)]
    rev(a, "Drum", "steel", pr, (-.95, 0, zc), (1, 0, 0), 20)
    a.tube("Cable", (-.2, -.53, zc), (-.2, -.05, .45), .035, .035, "steel_dk", seg=6)
    gear(a, "GearA", "brass", (.72, 0, zc), 1.02, 48, .13, spokes=6, rim=.14, depth=.06)
    # second arbor
    y2, z2 = -.1, 2.86
    a.tube("Axle2", (-1.3, y2, z2), (1.3, y2, z2), .07, .07, "steel_dk", seg=10)
    cyl(a, "PinA", "brass", (.62, y2, z2), .24, .2, (1, 0, 0), seg=12, bev=.02)
    gear(a, "GearB", "brass", (-.62, y2, z2), .6, 32, .11, spokes=5, rim=.1, depth=.05)
    gear(a, "GearC", "brass", (.2, y2, z2), .42, 24, .1, spokes=4, rim=.08, depth=.045)
    # bevel to the vertical shaft
    a.tube("VShaft", (0, 0, 3.05), (0, 0, H - .2), .13, .13, "steel", seg=12)
    rev(a, "Bevel", "brass", [(0, 0), (.2, 0), (.34, .16), (.34, .22), (0, .22)], (0, 0, 3.18), seg=16)
    cyl(a, "VBear", "sea_iron", (0, 0, 3.62), .26, .2, seg=14)
    mbox(a, "VBridge", "sea_iron", [((-1.2, -.16, 3.6), (1.2, .16, 3.78))], bev=.03)
    # fly-ball governor on the left arbor side
    gx, gy = -.55, .95
    a.tube("GovS", (gx, gy, .48), (gx, gy, 2.6), .05, .05, "steel", seg=8)
    cyl(a, "GovB", "sea_iron", (gx, gy, .46), .2, .16, seg=12)
    cyl(a, "GovT", "brass", (gx, gy, 2.5), .1, .16, seg=10)
    for s in (-1, 1):
        a.tube(f"GovA{s}", (gx, gy, 2.55), (gx + s * .48, gy, 2.0), .03, .03, "brass", seg=6)
        a.tube(f"GovL{s}", (gx + s * .4, gy, 2.08), (gx, gy, 1.75), .022, .022, "brass", seg=6)
        a.lathe(f"GovBall{s}", smooth_profile([(0, -.16), (.115, -.115), (.16, 0), (.115, .115), (0, .16)], 2), "brass", seg=12, loc=(gx + s * .5, gy, 1.96))
    cyl(a, "GovCol", "brass", (gx, gy, 1.68), .1, .12, seg=10)
    mbox(a, "GovFoot", "caf_green", [((gx - .5, gy - .05, 1.0), (1.15 - .0, gy + .05, 1.1))][:0] or [((gx - .35, gy - .3, .46), (gx + .35, gy + .3, .56))], bev=.02)
    # winding crank through the right-hand glass
    a.tube("CrA", (1.3, 0, zc), (h + .18, 0, zc), .07, .07, "steel_dk", seg=10)
    cyl(a, "CrHub", "brass", (h + .05, 0, zc), .15, .16, (1, 0, 0), seg=12)
    ptube(a, "CrArm", "sea_iron", [(h + .14, 0, zc), (h + .14, -.45, zc - .42), (h + .14, -.68, zc - .64)], [.07, .06, .07], seg=8)
    rev(a, "CrGrip", "oak", [(0, 0), (.07, 0), (.1, .1), (.1, .32), (.07, .42), (0, .42)], (h + .12, -.67, zc - .63), (1, 0, 0), 10)
    mbox(a, "Plate", "brass", [((-.75, -h - .07, .08), (.75, -h, .27))], bev=.015)

with A("LensDriveShaft", "Hull", "Stands on the drive (4.5) and ceiling collar at 8.6 (lantern slab underside 8.55), shaft on to 9.4 inside the lens pedestal") as a:
    H = 8.6
    a.lathe("Shoe", [(0, 0), (.95, 0), (.98, .05), (.98, .16), (.7, .26), (.5, .5), (.42, .8), (0, .8)], "sea_iron", seg=20)
    a.tube("Shaft", (0, 0, .7), (0, 0, 9.4), .17, .17, "steel", seg=14)
    for k, z in enumerate((2.6, 5.4)):
        cyl(a, f"Cpl{k}", "brass", (0, 0, z), .32, .55, seg=16, bev=.05)
        for i in range(4):
            t = math.tau * i / 4
            cyl(a, f"CB{k}{i}", "steel_dk", (.3 * math.cos(t), .3 * math.sin(t), z + .27), .05, .06, (math.cos(t), math.sin(t), 0), seg=6, bev=.01)
    for i in range(4):
        t = math.tau * (i + .5) / 4
        c, s_ = math.cos(t), math.sin(t)
        a.tube(f"Rod{i}", (.74 * c, .74 * s_, .12), (.74 * c, .74 * s_, H - .1), .06, .06, "sea_iron", seg=8)
    for z in (1.9, 6.6):
        ring(a, f"Spider{z}", "sea_iron", (0, 0, z), .66, .84, .12, seg=20)
        mbox(a, f"SpB{z}", "sea_iron", [((-.7, -.05, z + .02), (.7, .05, z + .1)), ((-.05, -.7, z + .021), (.05, .7, z + .099))], bev=0)
    a.lathe("Cap", [(0, H - .7), (.42, H - .7), (.5, H - .5), (.9, H - .32), (1.12, H - .26), (1.12, H), (0, H)], "sea_iron", seg=20)

with A("WatchDesk", "Box", "Sloped log desk with a drawer; telescope and watch log") as a:
    W, D = 5.1, 2.85
    hw, hd = W / 2, D / 2
    mbox(a, "Legs", "walnut", [((sx * hw, sy * (hd - .1), 0), (sx * (hw - .26), sy * (hd - .36), 3.0)) for sx in (-1, 1) for sy in (-1, 1)], bev=.03)
    mbox(a, "Stretch", "walnut", [((-hw + .1, hd - .3, .7), (hw - .1, hd - .18, 1.05))] + [((sx * (hw - .08), -hd + .2, .7), (sx * (hw - .2), hd - .2, 1.0)) for sx in (-1, 1)], bev=.02)
    s0, s1 = 3.35, 3.95     # front and back edge heights of the slope

    def box(bm):
        pr = [(-hd + .1, 2.55), (-hd + .1, s0 - .08), (hd - .55, s1 - .08), (hd - .1, s1 - .08), (hd - .1, 2.55)]
        s = [[bm.verts.new((x, y, z)) for y, z in pr] for x in (-hw + .04, hw - .04)]
        for i in range(5):
            j = (i + 1) % 5
            bm.faces.new((s[0][i], s[0][j], s[1][j], s[1][i]))
        bm.faces.new(s[0])
        bm.faces.new(s[1][::-1])
    mesh(a, "Case", "walnut", box)
    ang = math.atan2(s1 - s0, 2 * hd - .55 - .1 + .0)
    L = (2 * hd - .65) / math.cos(ang)
    M = Matrix.Translation((0, -hd, s0 - .1)) @ Matrix.Rotation(ang, 4, "X")
    mbox(a, "SlopeTop", "walnut", [((-hw, -.02, 0), (hw, L + .08, .14))], bev=.035, seg=2, keep=True, M=M)
    mbox(a, "Ledge", "walnut", [((-hw + .3, .06, .12), (hw - .3, .16, .24))], bev=.02, M=M)
    mbox(a, "BackFlat", "walnut", [((-hw, hd - .62, s1 - .1), (hw, hd, s1 + .05))], bev=.035, seg=2)
    drawer(a, 1, -1.3, 1.3, 2.65, s0 - .25, -hd + .1, "walnut", "bar")
    # log on the slope
    n0 = len(a.parts)
    book_open(a, .3, 1.02, .14, 1.9, 1.2)
    bpy.context.view_layer.update()
    for ob in a.parts[n0:]:
        ob.matrix_world = M @ ob.matrix_world
    # telescope on the flat, two stands
    z = s1 + .27
    y = hd - .3
    rev(a, "Scope", "brass", [(0, 0), (.13, 0), (.15, .04), (.15, .1), (.1, .14), (.1, .75), (.125, .77), (.125, 1.45), (.155, 1.47), (.155, 2.35), (.18, 2.37), (.18, 2.5), (.14, 2.5), (0, 2.46)], (-1.95, y, z), (1, 0, 0), 16)
    ring(a, "ScopeWrap", "leather", (-.42, y, z), .15, .168, .75, (1, 0, 0), 16)
    mbox(a, "ScopeSt", "wood_dk", [((x - .08, y - .22, s1 + .03), (x + .08, y + .22, z - .08)) for x in (-1.4, .1)], bev=.03)
    a.lathe("InkW", [(0, 0), (.15, 0), (.16, .16), (.08, .22), (.09, .28), (0, .28)], "sea_navy", seg=12, loc=(1.35, y, s1 + .04))
    ptube(a, "Quill", "paper_w", [(1.35, y, s1 + .2), (1.45, y + .03, s1 + .55), (1.65, y + .05, s1 + .95)], [.015, .05, .012], seg=6, flat=.25)
    mbox(a, "Bell", "brass", [((1.85, y - .2, s1 + .04), (2.25, y + .2, s1 + .09))], bev=.015)
    a.lathe("BellD", [(0, 0), (.19, 0), (.17, .1), (.1, .2), (.03, .23), (.03, .28), (0, .29)], "brass", seg=14, loc=(2.05, y, s1 + .08))

with A("LampPartsCabinet", "Box", "Glazed cabinet of mantles, burners and chimneys over drawers") as a:
    W, D, H = 6.7, 2.2, 6.0
    hw, hd = W / 2, D / 2
    zb = 2.2
    mbox(a, "Plinth", "wood_dk", [((-hw + .08, -hd + .15, 0), (hw - .08, hd - .02, .32))], bev=.03)
    mbox(a, "Lower", "teak", [((-hw + .05, -hd + .08, .3), (hw - .05, hd, zb))], bev=.03)
    mbox(a, "Shelfs", "teak", [((-hw, -hd, zb - .02), (hw, hd, zb + .14)), ((-hw, -hd + .02, H - .22), (hw, hd, H - .04)), ((-hw - .06, -hd - .05, H - .1), (hw + .06, hd, H)),
                              ((-hw + .1, -hd + .28, 3.45), (hw - .1, hd - .05, 3.55)), ((-hw + .1, -hd + .28, 4.6), (hw - .1, hd - .05, 4.7))], bev=.03)
    mbox(a, "Upper", "teak", [((sx * (hw - .05), -hd + .14, zb + .1), (sx * (hw - .2), hd, H - .2)) for sx in (-1, 1)] + [((-hw + .1, hd - .1, zb + .1), (hw - .1, hd - .01, H - .2)), ((-.09, -hd + .16, zb + .1), (.09, hd - .05, H - .2))], bev=.02)
    for k in range(3):
        w = (W - .3) / 3
        x0 = -hw + .15 + k * w
        drawer(a, f"T{k + 1}", x0 + .05, x0 + w - .05, 1.3, zb - .12, -hd + .08, "teak", "cup")
        drawer(a, f"B{k + 1}", x0 + .05, x0 + w - .05, .42, 1.22, -hd + .08, "teak", "cup")
    panel_door(a, "DoorL", -hw + .08, -.02, zb + .16, H - .24, -hd + .16, "teak", stile=.22, hinge="L", glass="glass")
    panel_door(a, "DoorR", .02, hw - .08, zb + .16, H - .24, -hd + .16, "teak", stile=.22, hinge="R", glass="glass")
    for lvl, z in enumerate((zb + .13, 3.54, 4.69)):
        for k in range(7):
            x = -2.85 + k * .95
            if abs(x) < .15:
                x += .3
            kind = (lvl * 2 + k) % 3
            if kind == 0:
                a.lathe(f"Ch{lvl}{k}", [(.13, 0), (.2, .22), (.18, .4), (.11, .62), (.11, .85), (0, .85), (0, 0)], "frosted", seg=10, loc=(x, .25, z - .01))
            elif kind == 1:
                a.lathe(f"Bu{lvl}{k}", [(0, 0), (.22, 0), (.24, .06), (.12, .14), (.1, .32), (.2, .4), (.2, .5), (.07, .56), (.07, .7), (0, .7)], "brass", seg=12, loc=(x, .2, z - .01))
            else:
                mbox(a, f"Bx{lvl}{k}", ("manila", "sea_red", "sea_navy")[(k + lvl) % 3], [((x - .28, -.15, z - .01), (x + .28, .5, z + .42))], bev=.015)
                mbox(a, f"BxL{lvl}{k}", "paper_w", [((x - .18, -.162, z + .12), (x + .18, -.1, z + .3))], bev=0)

with A("BarometerClockStand", "Hull", "Clock over an aneroid barometer on a turned teak stand") as a:
    a.lathe("Base", [(0, 0), (.86, 0), (.9, .06), (.88, .16), (.7, .24), (.62, .36), (.34, .5), (.22, .62), (0, .62)], "walnut", seg=24)
    a.lathe("Col", [(0, .55), (.2, .55), (.24, .7), (.16, .85), (.2, 1.5), (.21, 2.1), (.15, 2.55), (.24, 2.65), (.24, 2.8), (.2, 3.05), (0, 3.05)], "walnut", seg=16)
    right = [(.76 * math.cos(R(t)), 5.02 + .8 * math.sin(R(t))) for t in range(90, -46, -12)] + [(.42, 4.27)] + \
            [(.65 * math.cos(R(t)), 3.55 + .67 * math.sin(R(t))) for t in range(48, -73, -12)]
    pts = right + [(-x, z) for x, z in reversed(right[1:])]
    prism(a, "Board", pts, -.12, .16, "walnut")
    prism(a, "BoardBack", [(x * .88, 4.35 + (z - 4.35) * .92) for x, z in pts], .14, .3, "wood_dk")
    cyl(a, "ClkCase", "brass", (0, -.08, 5.02), .64, .24, (0, -1, 0), seg=28, bev=.05)
    dial(a, "Clock", (0, -.3, 5.02), .6, hands=(70, 200))
    cyl(a, "BarCase", "brass", (0, -.08, 3.55), .52, .2, (0, -1, 0), seg=28, bev=.05)
    dial(a, "Baro", (0, -.26, 3.55), .49, hands=(130, 60), ticks=20)
    mbox(a, "ThermP", "brass", [((-.14, -.17, 4.18), (.14, -.1, 4.32))], bev=.02)
    a.lathe("Finial", [(0, 0), (.1, 0), (.06, .06), (.12, .16), (.09, .27), (0, .33)], "brass", seg=12, loc=(0, .02, 5.78))

with A("ToolBench", "Box", "Lens-fitter's bench: brass polishing gear, tool rack at the back") as a:
    W, D, H = 6.6, 2.7, 3.9
    hw, hd = W / 2, D / 2
    mbox(a, "Top", "oak", [((-hw, -hd, H - .24), (hw, hd, H))], bev=.045, seg=2)
    mbox(a, "Mat", "caf_green", [((-1.7, -hd + .15, H - .02), (1.3, .35, H + .02))], bev=.01)
    for s in (-1, 1):
        x0, x1 = sorted((s * (hw - .15), s * (hw - 1.75)))
        mbox(a, f"Ped{s}", "caf_green", [((x0, -hd + .2, .2), (x1, hd - .1, H - .2))], bev=.03)
        mbox(a, f"Foot{s}", "wood_dk", [((x0 + .08, -hd + .3, 0), (x1 - .08, hd - .15, .24))], bev=.02)
    for k in range(4):
        z0 = .32 + k * .82
        drawer(a, f"L{k + 1}", -hw + .24, -hw + 1.66, z0, z0 + .76, -hd + .2, "oak", "cup")
    panel_door(a, "Door", hw - 1.66, hw - .24, .32, H - .34, -hd + .2, "oak", hinge="R")
    mbox(a, "Modesty", "caf_green", [((-hw + 1.7, hd - .4, .9), (hw - 1.7, hd - .28, H - .2))], bev=.02)
    # rack
    mbox(a, "Rack", "oak", [((-hw + .1, hd - .16, H - .02), (hw - .1, hd - .04, H + 1.5)), ((-hw + .3, hd - .34, H + 1.05), (hw - .3, hd - .12, H + 1.15))], bev=.025)
    for k in range(9):
        x = -2.7 + k * .5
        c = ("sea_red", "wood_dk", "oak")[k % 3]
        rev(a, f"TlH{k}", c, [(0, 0), (.05, 0), (.085, .06), (.075, .28), (.05, .34), (0, .34)], (x, hd - .25, H + 1.13), seg=8)
        L = .45 + .3 * h01(k, 21)
        mbox(a, f"TlB{k}", "steel", [((x - .025, hd - .27, H + 1.16 - L), (x + .025, hd - .23, H + 1.18))] if k % 2 else [((x - .055, hd - .265, H + 1.16 - L), (x + .055, hd - .235, H + 1.18))], bev=.008)
    ptube(a, "Cal", "brass", circ((2.3, hd - .22, H + .75), .24, 14, -50, 230, "y"), .035, seg=6)
    a.tube("CalPeg", (2.3, hd - .1, H + .96), (2.3, hd - .32, H + 1.0), .035, .035, "steel_dk", seg=6)
    # on the bench: burner under repair, polish tins, cloth, oil stone, magnifier
    a.lathe("Burner", [(0, 0), (.3, 0), (.32, .06), (.18, .16), (.13, .4), (.28, .52), (.3, .7), (.2, .76), (.1, .8), (.1, .98), (0, .98)], "brass", seg=16, loc=(-.4, -.35, H + .01))
    tin(a, 1, -2.4, .3, H, .24, .4, "sea_red", "brass", "caf_cream")
    tin(a, 2, -1.95, .55, H, .2, .52, "sea_navy", "brass", "caf_cream")
    mbox(a, "Cloth", "canvas", [((-2.9, -.95, H - .01), (-2.0, -.3, H + .1)), ((-2.8, -.9, H + .08), (-2.05, -.4, H + .17))], bev=.045, seg=2)
    mbox(a, "Stone", "stone_grey", [((1.55, -.9, H + .08), (2.6, -.55, H + .22))], bev=.02)
    mbox(a, "StoneBx", "wood_dk", [((1.45, -.98, H - .01), (2.7, -.47, H + .12))], bev=.02)
    ring(a, "MagR", "brass", (.65, -.3, H + .035), .23, .28, .07, seg=20)
    cyl(a, "MagG", "glass", (.65, -.3, H + .045), .24, .04, seg=18, bev=.005)
    ptube(a, "MagH", "wood_dk", [(.9, -.42, H + .07), (1.1, -.52, H + .07), (1.35, -.65, H + .07)], [.03, .05, .055], seg=8)

with A("LampOilCan", "Hull", "Copper filling can with a long spout") as a:
    a.lathe("Body", [(0, 0), (.66, 0), (.7, .04), (.7, .12), (.66, .16), (.66, 1.0), (.7, 1.04), (.7, 1.12), (.62, 1.2), (.38, 1.42), (.3, 1.48), (.3, 1.62), (0, 1.62)], "lighthouse_copper", seg=24)
    a.lathe("Lid", [(0, 1.58), (.33, 1.58), (.35, 1.62), (.33, 1.72), (.12, 1.8), (.06, 1.84), (.1, 1.9), (.07, 1.97), (0, 1.98)], "brass", seg=16)
    ring(a, "Band", "brass", (0, 0, .52), .64, .685, .16, seg=24)
    ptube(a, "Spout", "lighthouse_copper", [(0, -.55, .3), (0, -.88, .5), (0, -1.0, 1.0), (0, -1.12, 1.6), (0, -1.35, 1.82)], [.14, .12, .085, .065, .06], seg=10)
    ring(a, "Lip", "brass", (0, -1.33, 1.805), .035, .085, .06, (0, -.72, .69), 10)
    a.tube("Stay", (0, -.55, 1.15), (0, -1.03, 1.2), .03, .03, "brass", seg=6)
    ptube(a, "Handle", "brass", [(0, .62, .35), (0, .95, .42), (0, 1.02, .8), (0, .92, 1.2), (0, .55, 1.27)], [.05, .06, .065, .06, .05], seg=8, flat=.7)
    ptube(a, "Bail", "steel_dk", [(-.63, 0, 1.12), (-.72, 0, 1.4), (-.6, 0, 2.0), (0, 0, 2.25), (.6, 0, 2.0), (.72, 0, 1.4), (.63, 0, 1.12)], .035, seg=6)
    rev(a, "BailGrip", "oak", [(0, 0), (.06, 0), (.085, .1), (.085, .4), (.06, .5), (0, .5)], (-.25, 0, 2.24), (1, 0, 0), 10)

# ================================================================== lantern room
with A("FresnelLens6ft", "Hull", "First-order revolving lens, 9 across. CleanLens = the glass prisms (separate)") as a:
    TOP = 2.95                       # turntable top
    # pedestal
    a.lathe("Ped", [(0, 0), (3.0, 0), (3.05, .06), (3.05, .22), (2.9, .32), (2.5, .4), (1.95, .62), (1.7, .95), (1.65, 1.6), (1.85, 1.95), (2.5, 2.15), (3.1, 2.22), (3.15, 2.28), (3.15, 2.44), (3.1, 2.5), (0, 2.5)],
            "sea_iron", seg=40)
    for i in range(8):
        t = math.tau * (i + .5) / 8
        M = Matrix.Rotation(t, 4, "Z")

        def gus(bm, M=M):
            pts = [(1.55, .55), (2.75, .32), (2.75, .42), (1.95, 1.0), (1.85, 1.6), (2.75, 2.12), (2.75, 2.2), (1.55, 2.0)]
            s = [[bm.verts.new(M @ Vector((x, y, z))) for x, z in pts] for y in (-.07, .07)]
            for k in range(8):
                j = (k + 1) % 8
                bm.faces.new((s[0][k], s[0][j], s[1][j], s[1][k]))
            bm.faces.new(s[0])
            bm.faces.new(s[1][::-1])
        mesh(a, f"Gus{i}", "sea_iron", gus)
        t2 = math.tau * i / 8
        cyl(a, f"Bolt{i}", "steel_dk", (2.72 * math.cos(t2), 2.72 * math.sin(t2), .3), .1, .12, seg=6, bev=.02)
        # rollers between the fixed table and the turning ring
        c, s_ = math.cos(t), math.sin(t)
        cyl(a, f"Roll{i}", "brass", (2.6 * c, 2.6 * s_, 2.63), .15, .36, (c, s_, 0), seg=12, bev=.03)
    ring(a, "Race", "steel", (0, 0, 2.48), 2.5, 3.02, .05, seg=40)
    cyl(a, "Hub", "sea_iron", (0, 0, 2.45), .8, .5, seg=24)
    ring(a, "Turn", "sea_iron", (0, 0, 2.76), .7, 3.5, .2, seg=40)
    gear(a, "TurnGear", "brass", (0, 0, 2.84), 3.72, 64, .13, d=(0, 0, 1), spokes=0, rim=.3, depth=.09)
    mbox(a, "Maker", "brass", [((-.62, -1.88, 1.05), (.62, -1.5, 1.6))], bev=.04)
    text(a, "MakerT", "1ST ORDER", .17, (0, -1.885, 1.41), "black", depth=.02)
    text(a, "MakerT2", "1887", .2, (0, -1.885, 1.19), "black", depth=.02)

    K = math.cos(R(22.5))
    AP = 3.98
    ZC = TOP + 3.35                  # focal plane
    HH = 1.9
    segs = []                        # glass bars: lists of closed triangle sections

    def P3(k, u, o, z):
        """Panel k: u along the panel, o outward from the axis."""
        t = math.tau * k / 8
        return Vector((u * math.cos(t) + o * math.sin(t), u * math.sin(t) - o * math.cos(t), z))

    side = AP * math.tan(R(22.5))
    HW = side - .03
    # course outline (apothem, z above the focal plane)
    up = [(3.98, 2.0), (3.9, 2.32), (3.78, 2.64), (3.62, 2.95), (3.42, 3.25), (3.18, 3.53), (2.9, 3.79), (2.58, 4.02), (2.22, 4.22)]
    dn = [(3.98, -2.0), (3.9, -2.32), (3.77, -2.64), (3.6, -2.95), (3.4, -3.25)]

    def glass(bm):
        def bar(secs):
            vs = [[bm.verts.new(p) for p in s] for s in secs]
            for i in range(len(vs) - 1):
                for j in range(3):
                    j2 = (j + 1) % 3
                    bm.faces.new((vs[i][j], vs[i][j2], vs[i + 1][j2], vs[i + 1][j]))
            bm.faces.new(vs[0][::-1])
            bm.faces.new(vs[-1])
        for k in range(8):
            # bullseye
            prof = [(.5, .0), (.44, .13), (.27, .24), (.0, .29)]
            n = 16
            rows = [[bm.verts.new(P3(k, r * math.cos(math.tau * i / n), AP + d, ZC + r * math.sin(math.tau * i / n))) for i in range(n)] for r, d in prof[:-1]]
            tip = bm.verts.new(P3(k, 0, AP + prof[-1][1], ZC))
            for j in range(2):
                for i in range(n):
                    i2 = (i + 1) % n
                    bm.faces.new((rows[j][i], rows[j][i2], rows[j + 1][i2], rows[j + 1][i]))
            for i in range(n):
                bm.faces.new((rows[2][i], rows[2][(i + 1) % n], tip))
            bm.faces.new(rows[0][::-1])
            # concentric prisms, clipped to the panel
            ed = [.48, .75, 1.02, 1.29, 1.56, 1.84, 2.12, 2.5]
            for r0, r1 in zip(ed, ed[1:]):
                if r1 <= HW:
                    spans = [(0, math.tau)]
                else:            # inner edge inside the panel; vertices outside are clamped onto the frame
                    a0 = math.acos(min(1, HW / r0))
                    a1 = math.asin(min(1, HH / r0))
                    if r0 <= HH:
                        spans = [(a0, math.pi - a0), (math.pi + a0, math.tau - a0)] if r0 > HW else [(0, math.tau)]
                    else:
                        spans = [(a0, a1), (math.pi - a1, math.pi - a0), (math.pi + a0, math.pi + a1), (math.tau - a1, math.tau - a0)]
                for s0_, s1_ in spans:
                    m = max(2, round((s1_ - s0_) / math.tau * 22))
                    sec = []
                    for i in range(m + 1):
                        t = s0_ + (s1_ - s0_) * i / m
                        c, s_ = math.cos(t), math.sin(t)
                        sec.append([P3(k, max(-HW, min(HW, r * c)), AP + d, ZC + max(-HH, min(HH, r * s_)))
                                    for r, d in ((r0 - .012, -.03), (r1 + .012, -.03), (r0 + .05, .2))])
                    bar(sec)
            # reflecting courses above and below
            for crs, sgn in ((up, 1), (dn, -1)):
                for (a0, z0), (a1, z1) in zip(crs, crs[1:]):
                    d = Vector((a1 - a0, z1 - z0)).normalized()
                    nrm = Vector((d.y, -d.x)) * sgn
                    p0 = Vector((a0, z0)) - d * .012
                    p1 = Vector((a1, z1)) + d * .012
                    ap = p0.lerp(p1, .3) + nrm * .19
                    sec = []
                    for s in (-1, 1):
                        sec.append([P3(k, s * (q.x * math.tan(R(22.5)) - .02), q.x, ZC + q.y) for q in (p0, p1, ap)])
                    bar(sec)
    mesh(a, "CleanLens", "sea_lens", glass, keep=True)

    # brass frame: corner ribs following the beehive, hoops top and bottom of the belt, panel rails
    for k in range(8):
        t = math.tau * (k + .5) / 8
        c, s_ = math.sin(t), -math.cos(t)
        pts = [(ap / K, z) for ap, z in list(reversed(dn)) + up]
        pts = [(3.4 / K, TOP - ZC)] + pts
        ptube(a, f"Rib{k}", "brass", [(r * c, r * s_, ZC + z) for r, z in pts], .085, seg=6)

    def hoop(role, ap, z, w, h_):
        def b(bm):
            rs = [[bm.verts.new((r / K * math.sin(math.tau * (i + .5) / 8), -r / K * math.cos(math.tau * (i + .5) / 8), zz)) for i in range(8)]
                  for r, zz in ((ap - w, z - h_), (ap + w, z - h_), (ap + w, z + h_), (ap - w, z + h_))]
            for j in range(4):
                for i in range(8):
                    i2 = (i + 1) % 8
                    bm.faces.new((rs[j][i], rs[j][i2], rs[(j + 1) % 4][i2], rs[(j + 1) % 4][i]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 1.2], offset=.025, segments=1, affect="EDGES")
        mesh(a, role, "brass", b)
    hoop("HoopU", AP, ZC + 1.93, .1, .075)
    hoop("HoopD", AP, ZC - 1.93, .1, .075)
    hoop("HoopB", 3.38, ZC - 3.31, .14, .1)
    hoop("HoopT", 2.18, ZC + 4.26, .12, .08)
    hoop("HoopM", 3.3, ZC + 3.39, .05, .03)
    # crown: spider, ventilator ball and finial
    zt = ZC + 4.3
    for k in range(8):
        t = math.tau * (k + .5) / 8
        ptube(a, f"Crown{k}", "brass", [(2.3 * math.sin(t), -2.3 * math.cos(t), zt), (1.4 * math.sin(t), -1.4 * math.cos(t), zt + .3), (.3 * math.sin(t), -.3 * math.cos(t), zt + .42)], .06, seg=6)
    a.lathe("Vent", [(0, .3), (.55, .3), (.6, .36), (.45, .46), (.35, .5), (.38, .58), (.55, .7), (.5, .86), (.25, .98), (.1, 1.02), (.1, 1.1), (0, 1.14)], "brass", seg=20, loc=(0, 0, zt))
    # the lamp inside
    a.lathe("LampPil", [(0, 0), (.75, 0), (.75, .1), (.35, .25), (.28, 1.2), (.4, 1.35), (.62, 1.5), (.7, 1.75), (.62, 2.0), (.35, 2.15), (.3, 2.45), (.45, 2.5), (.45, 2.6), (.2, 2.7), (0, 2.7)], "brass", seg=20, loc=(0, 0, TOP - .02))
    a.lathe("Mantle", smooth_profile([(0, 2.62), (.24, 2.75), (.34, 3.1), (.34, 3.6), (.22, 4.0), (0, 4.15)], 3), "lighthouse_mantle", seg=16, loc=(0, 0, TOP))
    ring(a, "Gallery", "brass", (0, 0, TOP + 2.55), .4, .6, .1, seg=20)
    for k in range(3):
        t = math.tau * k / 3
        ptube(a, f"Arm{k}", "brass", [(.52 * math.cos(t), .52 * math.sin(t), TOP + 2.6), (.55 * math.cos(t), .55 * math.sin(t), TOP + 3.4), (.4 * math.cos(t), .4 * math.sin(t), TOP + 4.3), (.1 * math.cos(t), .1 * math.sin(t), TOP + 4.55)], .035, seg=6)
    cyl(a, "Cap", "brass", (0, 0, TOP + 4.45), .3, .14, seg=16, bev=.04)
    a.tube("Chimney", (0, 0, TOP + 4.5), (0, 0, zt + .4), .16, .16, "brass", seg=12)
    a.light("Mantle", brightness=0.45, range_=26, color="FFDFA0")

with A("LampToolLocker", "Box", "Two-door tool locker; tins and cloth on top") as a:
    W, D, H = 3.6, 1.9, 4.9
    hw, hd = W / 2, D / 2
    mbox(a, "Body", "caf_green", [((-hw + .04, -hd + .12, .25), (hw - .04, hd, H - .12))], bev=.03)
    mbox(a, "Plinth", "wood_dk", [((-hw + .1, -hd + .22, 0), (hw - .1, hd - .03, .3))], bev=.02)
    mbox(a, "Top", "oak", [((-hw, -hd, H - .15), (hw, hd, H))], bev=.04, seg=2)
    panel_door(a, "DoorL", -hw + .12, -.02, .36, H - .24, -hd + .12, "caf_green", hinge="L")
    panel_door(a, "DoorR", .02, hw - .12, .36, H - .24, -hd + .12, "caf_green", hinge="R")
    mbox(a, "Louvres", "black", [((s * .85 - .35, -hd + .03, z), (s * .85 + .35, -hd + .06, z + .06)) for s in (-1, 1) for z in (3.7, 3.88, 4.06)], bev=0)
    mbox(a, "Label", "brass", [((-1.2, -hd + .015, 2.9), (-.5, -hd + .06, 3.2))], bev=.012)
    text(a, "LabelT", "LAMP", .19, (-.85, -hd + .012, 3.05), "black", depth=.02)
    tin(a, 1, -1.2, .3, H, .27, .5, "sea_red", "brass", "caf_cream")
    tin(a, 2, -.6, .45, H, .2, .36, "sea_navy", "brass", "caf_cream")
    mbox(a, "Cloth", "canvas", [((.2, -.55, H - .01), (1.35, .45, H + .13)), ((.28, -.5, H + .11), (1.3, .38, H + .24))], bev=.055, seg=2)
    oil_lamp(a, 1.35, .6, H, .7, lit=False)

lib.finish()
