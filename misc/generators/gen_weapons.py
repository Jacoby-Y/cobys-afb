"""Hunting weapons: three bolt-action rifles, a pump shotgun, a compound bow and a crossbow.

Built in metres at real size, then scaled to studs (1 stud = 0.28 m) at the end of each asset.
Front (muzzle / arrow direction) = -Y, up = +Z. A right-handed weapon's right side is -X
(facing -Y, the shooter's right hand is on -X): bolt handles, ejection ports and windage turrets sit there.
Each asset stands as if held level; pivot = bottom centre (finish() recentres). The manifest notes give
the hand grip position relative to the pivot, for placing a Tool Handle.

Shapes are lofted through rounded cross-sections (loft / sweep_sec), not extruded side outlines: stocks are
oval through the forend, swell at the grip and narrow at the comb; limbs, guards and frames are swept
sections. Held items are seen close up, so they carry more detail (and triangles, 6-8k) than room props.

- HuntingRifleA      22" sporter, walnut stock, blued steel, open ejection port with the bolt inside,
                     iron sights (hooded ramp front with bead, notch rear)
- HuntingRifleScoped stainless barrelled action, dark walnut with black forend tip and grip cap, muzzle brake,
                     4-16x50 scope in rings on bases
- ThermalRifleA      olive synthetic stock (flat beavertail forend), blued, muzzle brake, thermal riflescope
                     (germanium objective, control pad, battery cap), folded bipod
- PumpShotgunA       12 ga, 26" vent-rib barrel, walnut stock and pump; the pump is a separate part (slides back)
- CompoundBowA       31" axle-to-axle, truss riser with sight window, split limbs, machined cams, pin sight,
                     drop-away rest, stabilizer, cable guard
- CrossbowA          forward-draw compound crossbow, uncocked, skeleton stock, split limbs, foot stirrup,
                     finger guards, picatinny rail, 4x32 scope

Run: blender --background --factory-startup --python misc/generators/gen_weapons.py
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
MISC = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(MISC, "..", "_core"))
from lib_common import Library, R, bbox  # noqa: E402

S = 1 / 0.28  # metres -> studs
RT = -1       # sign of the shooter's right side on X


# ------------------------------------------------------------------ curves and sections
def cr(P, n, closed=False):
    """Catmull-Rom through tuples P (any dimension), n samples per span."""
    P = [tuple(p) for p in P]
    m = len(P)
    if m < 3 and not closed:
        return [tuple(P[0][j] + (P[-1][j] - P[0][j]) * k / n for j in range(len(P[0]))) for k in range(n)] + [P[-1]]
    ext = (P[-1:] + P + P[:2]) if closed else ([P[0]] + P + [P[-1]])
    spans = m if closed else m - 1
    out = []
    for i in range(spans):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(len(p1))))
    if not closed:
        out.append(P[-1])
    return out


def se_ring(M, hw, hh, p=2.6, wt=None, wb=None, c=(0.0, 0.0)):
    """Rounded section (superellipse), M points. hw = half width at mid height, hh = half height;
    wt / wb = half width at the top / bottom (taper), p = squareness (2 = ellipse, 4+ = rounded box)."""
    wt = hw if wt is None else wt
    wb = hw if wb is None else wb
    pts = []
    for k in range(M):
        th = math.tau * k / M - math.pi / 2
        cth, sth = math.cos(th), math.sin(th)
        u = math.copysign(abs(sth) ** (2 / p), sth)
        cx = math.copysign(abs(cth) ** (2 / p), cth)
        w = hw + ((wt if u > 0 else wb) - hw) * u * u
        pts.append((c[0] + cx * w, c[1] + u * hh))
    return pts


def build(a, role, rings, swatch, closed=False, caps=(True, True), keep=False, sharp=55):
    """Skin a list of 3D rings (same point count) into one mesh; caps close the open ends."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    M = len(rings[0])
    n = len(vs) if closed else len(vs) - 1
    for i in range(n):
        r0, r1 = vs[i], vs[(i + 1) % len(vs)]
        for k in range(M):
            k2 = (k + 1) % M
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    if not closed:
        new = []
        if caps[0]:
            new.append(bm.faces.new(vs[0]))
        if caps[1]:
            new.append(bm.faces.new(list(reversed(vs[-1]))))
        bmesh.ops.triangulate(bm, faces=new, quad_method="BEAUTY", ngon_method="BEAUTY")
    return a._finish(role, bm, swatch, keep=keep, sharp=sharp)


def map3(axis, u, v, s):
    """2D section (u, v) at station s along an axis -> 3D. y: (x, z); z: (x, y); x: (y, z)."""
    if axis == "y":
        return (u, s, v)
    if axis == "z":
        return (u, v, s)
    return (s, u, v)


def loft(a, role, stations, swatch, axis="y", n=2, M=20, scale=1.0, keep=False, caps=(True, True), sharp=55):
    """Loft through stations (s, top, bottom, half-width top, mid, bottom, squareness[, centre-u]).
    Parameters are interpolated smoothly between stations (n samples per span)."""
    st = [tuple(s) + ((0.0,) if len(s) == 7 else ()) for s in stations]
    rings = []
    for s, zt, zb, wt, wm, wb, p, cu in cr(st, n):
        h = max((zt - zb) / 2, 1e-4) * scale
        zc = (zt + zb) / 2
        ring = se_ring(M, wm * scale, h, max(p, 1.5), wt * scale, wb * scale, (cu, zc))
        rings.append([map3(axis, u, v, s) for u, v in ring])
    return build(a, role, rings, swatch, keep=keep, caps=caps, sharp=sharp)


def sweep_sec(a, role, pts, swatch, sec, n=3, M=12, up=(1, 0, 0), closed=False, keep=False, sharp=55):
    """Sweep a rounded section along a smooth curve through pts. sec(t) -> (half size along up, half size
    across, squareness), t = 0..1 along the path."""
    P = [Vector(p) for p in cr(pts, n, closed)]
    U = Vector(up)
    rings = []
    L = len(P)
    for i, p in enumerate(P):
        if closed:
            T = P[(i + 1) % L] - P[i - 1]
        else:
            T = P[min(i + 1, L - 1)] - P[max(i - 1, 0)]
        T.normalize()
        B = U - T * T.dot(U)
        B.normalize()
        N = T.cross(B)
        hw, hh, sq = sec(i / (L - (0 if closed else 1)))
        rings.append([p + B * u + N * v for u, v in se_ring(M, hw, hh, sq)])
    return build(a, role, rings, swatch, closed=closed, keep=keep, sharp=sharp)


AXIS_ROT = {"z": (0, 0, 0), "-z": (R(180), 0, 0), "x": (0, R(90), 0), "-x": (0, R(-90), 0),
            "-y": (R(90), 0, 0), "y": (R(-90), 0, 0)}


def lathe(a, role, prof, c, swatch, axis="-y", seg=18, closed=False, keep=False):
    """Revolve (r, t) with t running from c along axis ('-y' = toward the muzzle)."""
    return a.lathe(role, prof, swatch, seg=seg, loc=c, rot=AXIS_ROT[axis], closed=closed, keep=keep)


def torus(a, role, c, rr, r, swatch, axis="z", seg=12, rseg=6):
    prof = [(rr + r * math.cos(math.tau * k / rseg), r * math.sin(math.tau * k / rseg)) for k in range(rseg)]
    return a.lathe(role, prof, swatch, seg=seg, loc=c, rot=AXIS_ROT[axis], closed=True)


def sphere(a, role, c, r, swatch, seg=12):
    prof = [(r * math.sin(math.pi * k / 6), -r * math.cos(math.pi * k / 6)) for k in range(7)]
    return a.lathe(role, prof, swatch, seg=seg, loc=c)


def screw(a, role, c, r, axis, swatch="steel_dk"):
    """Small domed screw head standing out along axis from c."""
    lathe(a, role, [(0, -0.002), (r, -0.002), (r, 0.0004), (r * 0.7, 0.0011), (0, 0.0013)], c, swatch, axis=axis,
          seg=10)


def held(a, grip, extra=""):
    """Scale the asset from metres to studs and write the grip position into the notes."""
    for ob in a.parts:
        ob.location = ob.location * S
        ob.scale = Vector(ob.scale) * S
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    g = Vector(grip) * S
    a.grip(g)
    back = g.y - (lo.y + hi.y) / 2
    up = g.z - lo.z
    side = (g.x - (lo.x + hi.x) / 2) * RT
    a.rec["notes"] = (f"Held item. Hand grip {back:.2f} studs behind, {up:.2f} above and {side:+.2f} right of the pivot "
                      f"(front = LookVector). {extra}").strip()


def rx(x0, x1):
    """Box x-range on the shooter's right, given as distances from the centre line."""
    return min(RT * x0, RT * x1), max(RT * x0, RT * x1)


def box(a, role, xr, yr, zr, swatch, **kw):
    return a.rbox(role, (xr[0], yr[0], zr[0]), (xr[1], yr[1], zr[1]), swatch, **kw)


def rib_prof(r0, r1, t0, t1, ribs):
    """Knurled band: alternating radius r1 (ribs) and r0 (grooves) between t0 and t1."""
    prof = [(0, t0), (r0, t0)]
    dt = (t1 - t0) / (2 * ribs)
    for i in range(ribs):
        ta = t0 + 2 * i * dt
        prof += [(r1, ta + dt * 0.3), (r1, ta + dt * 1.2), (r0, ta + dt * 1.6), (r0, ta + dt * 2.0)]
    return prof + [(0, t1)]


# ------------------------------------------------------------------ optics
def scope(a, y_rear, zs, k=1.0, tb=0.015, o=0.030, e=0.0215, rings=(), base_z=0.017, bases=True):
    """Riflescope along -Y from y_rear, axis height zs. Eyepiece, power ring, main tube (tb), turret saddle,
    objective bell (o). rings = y of the two rings; bases sit on the receiver top at base_z."""
    L = 0.37 * k
    prof = [(0, 0.006), (e - 0.005, 0.006), (e - 0.005, 0.001), (e - 0.003, 0), (e, 0.003), (e, 0.040 * k),
            (e - 0.0012, 0.050 * k), (tb + 0.0045, 0.068 * k), (tb + 0.0045, 0.096 * k), (tb + 0.001, 0.099 * k),
            (tb, 0.102 * k), (tb, 0.290 * k), (o - 0.0015, 0.335 * k), (o, 0.340 * k), (o, L - 0.002),
            (o - 0.0015, L), (o - 0.0035, L), (o - 0.0035, L - 0.006), (0, L - 0.006)]
    lathe(a, "ScopeBody", prof, (0, y_rear, zs), "gun_blued", seg=20)
    lathe(a, "PowerRing", rib_prof(tb + 0.0043, tb + 0.0058, 0.071 * k, 0.093 * k, 3), (0, y_rear, zs), "rubber",
          seg=18)
    lathe(a, "ScopeLensRear", [(0, 0.0048), (e - 0.0048, 0.0048), (e - 0.0048, 0.0062), (0, 0.0062)],
          (0, y_rear, zs), "lens", seg=20)
    lathe(a, "ScopeLensFront", [(0, L - 0.0065), (o - 0.0033, L - 0.0065), (o - 0.0033, L - 0.0045),
                                (0, L - 0.0045)], (0, y_rear, zs), "lens", seg=24)
    yc = y_rear - 0.195 * k
    loft(a, "ScopeSaddle", [(yc + 0.024 * k, zs + 0.006, zs - 0.006, tb * 0.5, tb * 0.9, tb * 0.5, 2.2),
                            (yc + 0.016 * k, zs + 0.013, zs - 0.011, tb + 0.002, tb + 0.002, tb, 3.0),
                            (yc - 0.016 * k, zs + 0.013, zs - 0.011, tb + 0.002, tb + 0.002, tb, 3.0),
                            (yc - 0.024 * k, zs + 0.006, zs - 0.006, tb * 0.5, tb * 0.9, tb * 0.5, 2.2)],
         "gun_blued", axis="y", n=2, M=16)
    knob = [(0, 0), (0.0082 * k, 0), (0.0082 * k, 0.010 * k)] + rib_prof(0.0096 * k, 0.0106 * k, 0.010 * k,
                                                                         0.0235 * k, 3)[2:-1] + \
           [(0.0096 * k, 0.0235 * k), (0.0088 * k, 0.025 * k), (0, 0.025 * k)]
    lathe(a, "TurretElev", knob, (0, yc, zs + 0.009), "gun_blued", axis="z", seg=12)
    lathe(a, "TurretWind", knob, (0.009 * RT, yc, zs), "gun_blued", axis="-x" if RT < 0 else "x", seg=12)
    lathe(a, "TurretPlx", [(0, 0), (0.0078 * k, 0)] + rib_prof(0.0078 * k, 0.0086 * k, 0.004 * k, 0.017 * k, 2)[1:-1]
          + [(0.0078 * k, 0.018 * k), (0, 0.018 * k)], (-0.009 * RT, yc, zs), "gun_blued",
          axis="x" if RT < 0 else "-x", seg=12)
    a.rbox("ScopeThrow", (-0.0022, y_rear - 0.090 * k, zs + tb + 0.003), (0.0022, y_rear - 0.081 * k,
           zs + tb + 0.0115), "gun_blued", bev=0.0012)
    for i, yr in enumerate(rings):
        w = 0.0065
        lathe(a, f"Ring{i}", [(tb - 0.0003, 0), (tb + 0.0042, 0), (tb + 0.0048, 0.0015), (tb + 0.0048, 2 * w - 0.0015),
                              (tb + 0.0042, 2 * w), (tb - 0.0003, 2 * w)], (0, yr - w, zs), "gun_blued", axis="y",
              seg=18, closed=True)
        loft(a, f"RingFoot{i}", [(yr - w, zs - tb - 0.002, base_z + 0.004, 0.006, 0.0085, 0.010, 4),
                                 (yr + w, zs - tb - 0.002, base_z + 0.004, 0.006, 0.0085, 0.010, 4)],
             "gun_blued", axis="y", n=1, M=16)
        for sx in (-1, 1):
            screw(a, f"RingScrew{i}{sx}", (sx * (tb + 0.0046), yr, zs + 0.0035), 0.0022, "x" if sx > 0 else "-x")
        if bases:
            a.rbox(f"Base{i}", (-0.0085, yr - 0.012, base_z - 0.004), (0.0085, yr + 0.012, base_z + 0.0045),
                   "gun_blued", bev=0.0025, seg=2)
            screw(a, f"BaseScrew{i}", (0, yr + 0.0085, base_z + 0.0045), 0.0024, "z")


def thermal_scope(a, y_rear, zs, rings=(), base_z=0.017):
    """Thermal riflescope: rubber eyecup, electronics housing with control pad, 30 mm tube, germanium objective."""
    lathe(a, "ThermEyecup", [(0, 0.008), (0.015, 0.008), (0.015, 0.0), (0.0215, 0.0), (0.0235, 0.004),
                             (0.0235, 0.026), (0.021, 0.032), (0, 0.032)], (0, y_rear, zs), "rubber", seg=24)
    lathe(a, "ThermLens", [(0, 0.0068), (0.0153, 0.0068), (0.0153, 0.0085), (0, 0.0085)], (0, y_rear, zs),
          "lens", seg=20)
    body = [(0, 0.030), (0.0225, 0.030), (0.0240, 0.034), (0.0240, 0.104), (0.0220, 0.110), (0.0165, 0.118),
            (0.015, 0.124), (0.015, 0.262), (0.0175, 0.272), (0.029, 0.288), (0.0305, 0.294), (0.0305, 0.356),
            (0.0285, 0.362), (0.0255, 0.362), (0.0255, 0.356), (0, 0.356)]
    lathe(a, "ThermBody", body, (0, y_rear, zs), "gun_blued", seg=24)
    lathe(a, "ThermFocus", rib_prof(0.0303, 0.0322, 0.300, 0.346, 4), (0, y_rear, zs), "rubber", seg=18)
    lathe(a, "ThermGe", [(0, 0.3545), (0.0258, 0.3545), (0.0258, 0.3565), (0, 0.3565)], (0, y_rear, zs),
          "germanium", seg=24)
    loft(a, "ThermPad", [(y_rear - 0.038, zs + 0.030, zs + 0.010, 0.010, 0.016, 0.018, 3.5),
                         (y_rear - 0.094, zs + 0.030, zs + 0.010, 0.010, 0.016, 0.018, 3.5)],
         "gun_blued", axis="y", n=1, M=20)
    for i, dy in enumerate((-0.052, -0.066, -0.080)):
        lathe(a, f"ThermBtn{i}", [(0, 0), (0.0045, 0), (0.0045, 0.0032), (0.0036, 0.0042), (0, 0.0044)],
              (0, y_rear + dy, zs + 0.0295), "rubber", axis="z", seg=14)
    lathe(a, "ThermBatt", [(0, 0), (0.0118, 0)] + rib_prof(0.0118, 0.0128, 0.016, 0.030, 2)[1:-1] +
          [(0.0118, 0.031), (0.0105, 0.033), (0, 0.033)], (0.014 * RT, y_rear - 0.072, zs - 0.002), "gun_blued",
          axis="-x" if RT < 0 else "x", seg=16)
    for i, yr in enumerate(rings):
        w = 0.0065
        lathe(a, f"Ring{i}", [(0.0147, 0), (0.0192, 0), (0.0198, 0.0015), (0.0198, 2 * w - 0.0015), (0.0192, 2 * w),
                              (0.0147, 2 * w)], (0, yr - w, zs), "gun_blued", axis="y", seg=18, closed=True)
        loft(a, f"RingFoot{i}", [(yr - w, zs - 0.017, base_z + 0.004, 0.006, 0.0085, 0.010, 4),
                                 (yr + w, zs - 0.017, base_z + 0.004, 0.006, 0.0085, 0.010, 4)],
             "gun_blued", axis="y", n=1, M=16)
        a.rbox(f"Base{i}", (-0.0085, yr - 0.012, base_z - 0.004), (0.0085, yr + 0.012, base_z + 0.0045),
               "gun_blued", bev=0.0025, seg=2)
        for sx in (-1, 1):
            screw(a, f"RingScrew{i}{sx}", (sx * 0.0196, yr, zs + 0.0035), 0.0022, "x" if sx > 0 else "-x")


# ------------------------------------------------------------------ bolt-action rifle
SPORTER = [  # y, top, bottom, half-width top / mid / bottom, squareness
    (-0.260, -0.012, -0.030, 0.004, 0.006, 0.004, 2.2),
    (-0.255, -0.005, -0.040, 0.011, 0.0135, 0.010, 2.4),
    (-0.242, -0.003, -0.045, 0.0150, 0.0175, 0.0130, 2.6),
    (-0.200, -0.003, -0.048, 0.0162, 0.0188, 0.0138, 2.6),
    (-0.100, -0.002, -0.053, 0.0172, 0.0196, 0.0144, 2.6),
    (-0.020, 0.001, -0.057, 0.0186, 0.0204, 0.0150, 2.8),
    (0.100, 0.001, -0.058, 0.0188, 0.0205, 0.0150, 2.8),
    (0.178, 0.001, -0.060, 0.0184, 0.0200, 0.0150, 2.8),
    (0.196, 0.000, -0.074, 0.0172, 0.0184, 0.0144, 2.6),
    (0.210, -0.001, -0.103, 0.0160, 0.0166, 0.0150, 2.4),
    (0.225, 0.002, -0.121, 0.0150, 0.0162, 0.0152, 2.4),
    (0.241, 0.006, -0.127, 0.0146, 0.0164, 0.0152, 2.4),
    (0.256, 0.012, -0.124, 0.0146, 0.0166, 0.0148, 2.4),
    (0.268, 0.016, -0.099, 0.0150, 0.0170, 0.0145, 2.5),
    (0.285, 0.019, -0.084, 0.0152, 0.0176, 0.0146, 2.6),
    (0.330, 0.021, -0.086, 0.0140, 0.0186, 0.0150, 2.7),
    (0.400, 0.025, -0.096, 0.0145, 0.0200, 0.0160, 2.8),
    (0.460, 0.029, -0.108, 0.0152, 0.0210, 0.0165, 3.0),
    (0.489, 0.031, -0.114, 0.0155, 0.0212, 0.0168, 3.2),
]
# synthetic: flat-bottomed beavertail forend, otherwise the same lines
SYNTHETIC = [(y, zt, zb - (0.004 if y < 0.18 else 0), wt, wm, (wm * 0.92 if y < 0.18 else wb),
              (3.4 if y < 0.18 else p)) for y, zt, zb, wt, wm, wb, p in SPORTER]


def bolt_rifle(a, stock, metal, barrel=0.56, sights="iron", tip=None, brake=False, bipod=False, synthetic=False):
    """Sporter bolt action. Bore on z = 0, receiver from y = -0.02 to 0.205, butt at y = 0.49."""
    st = SYNTHETIC if synthetic else SPORTER
    if tip:
        cut = -0.224
        body = [s for s in st if s[0] > cut + 0.02]
        front = [s for s in st if s[0] <= cut + 0.025]
        loft(a, "ForendTip", front, tip, n=2, M=18, scale=1.006)
        loft(a, "Stock", [(cut,) + tuple(front[-1][1:])] + body, stock, n=2, M=18)
        lathe(a, "GripCap", [(0, 0), (1, 0), (1, 0.6), (0.85, 1), (0, 1)], (0, 0.2405, -0.1315), tip, axis="z", seg=20)
        a.parts[-1].scale = (0.0150, 0.0165, 0.0052)
    else:
        loft(a, "Stock", st, stock, n=2, M=18)
    last = st[-1]
    loft(a, "ButtPad", [(0.486,) + tuple(last[1:]),
                        (0.505, last[1] + 0.001, last[2] - 0.001) + tuple(last[3:]),
                        (0.512, last[1] - 0.003, last[2] + 0.003, last[3] * 0.85, last[4] * 0.88, last[5] * 0.85,
                         last[6])], "rubber", n=1)
    # receiver: front ring, open ejection port (bolt visible), bridge; bolt and shroud behind
    lathe(a, "RecvFront", [(0, 0), (0.0165, 0), (0.0172, 0.001), (0.0172, 0.066), (0, 0.066)], (0, -0.02, 0),
          metal, axis="y", seg=24)
    port = [math.radians(d) for d in (200 + 260 * i / 13 for i in range(14))]
    c_ring = [(0.0172 * math.cos(t) * -RT, 0.0172 * math.sin(t)) for t in port] + \
             [(0.0124 * math.cos(t) * -RT, 0.0124 * math.sin(t)) for t in reversed(port)]
    build(a, "RecvPort", [[(u, y, v) for u, v in c_ring] for y in (0.045, 0.126)], metal)
    lathe(a, "RecvBridge", [(0, 0), (0.0172, 0), (0.0172, 0.079), (0.0165, 0.081), (0, 0.081)], (0, 0.125, 0),
          metal, axis="y", seg=24)
    bolt_sw = "steel" if metal != "steel_dk" else "chrome"
    lathe(a, "Bolt", [(0, 0), (0.0098, 0), (0.0105, 0.002), (0.0105, 0.188), (0, 0.188)], (0, 0.03, 0), bolt_sw,
          axis="y", seg=18)
    box(a, "Extractor", rx(0.0094, 0.0110), (0.050, 0.090), (-0.002, 0.004), bolt_sw, bev=0.0006)
    lathe(a, "Shroud", [(0, 0), (0.0128, 0), (0.0128, 0.016), (0.0118, 0.026), (0.0088, 0.034), (0.004, 0.037),
                        (0, 0.0372)], (0, 0.203, 0.001), metal, axis="y", seg=18)
    a.rbox("Tang", (-0.0085, 0.198, -0.004), (0.0085, 0.238, 0.0075), metal, bev=0.003, seg=2, taper=(0.75, 0.8))
    box(a, "Safety", rx(0.0105, 0.0175), (0.205, 0.214), (0.003, 0.009), metal, bev=0.0015)
    # bolt handle swept down and back from the bolt, pear knob
    sweep_sec(a, "BoltHandle", [(0.006 * RT, 0.180, 0.002), (0.022 * RT, 0.181, -0.002), (0.036 * RT, 0.184, -0.012),
                                (0.044 * RT, 0.189, -0.025)], metal, lambda t: (0.0048 - 0.0012 * t,) * 2 + (2.0,),
              n=3, M=10, up=(0, 1, 0))
    knob_r = 0.0105 if tip else 0.0092
    lathe(a, "BoltKnob", [(0, 0), (knob_r * 0.45, 0.0005), (knob_r * 0.85, 0.004), (knob_r, 0.009),
                          (knob_r * 0.9, 0.0145), (knob_r * 0.5, 0.0185), (0, 0.0195)],
          (0.043 * RT, 0.188, -0.022), metal, axis="-z", seg=16)
    # barrel: shank, taper, recessed crown with the bore
    ym = -0.02 - barrel
    L = 0.02 - ym + 0.004
    rm = 0.0088 if not brake else 0.0098
    lathe(a, "Barrel", [(0, 0), (0.0160, 0), (0.0160, 0.030), (0.0148, 0.036), (rm, L - 0.001), (rm - 0.0012, L),
                        (0.0045, L), (0.0045, L - 0.008), (0, L - 0.008)], (0, 0.004, 0), metal, seg=20)
    lathe(a, "Bore", [(0, L - 0.0072), (0.0046, L - 0.0072), (0.0046, L - 0.0068), (0, L - 0.0068)],
          (0, 0.004, 0), "black", seg=10)
    # bottom metal: floorplate, flat trigger-guard strap, curved trigger, guard screws
    a.rbox("Floorplate", (-0.0118, -0.014, -0.0625), (0.0118, 0.097, -0.0535), "gun_blued", bev=0.0035, seg=2)
    sweep_sec(a, "TriggerGuard", [(0, 0.090, -0.057), (0, 0.097, -0.077), (0, 0.118, -0.088), (0, 0.150, -0.089),
                                  (0, 0.178, -0.079), (0, 0.193, -0.059)], "gun_blued",
              lambda t: (0.0050, 0.0019, 3.0), n=3, M=12)
    sweep_sec(a, "Trigger", [(0, 0.134, -0.056), (0, 0.137, -0.068), (0, 0.134, -0.077), (0, 0.128, -0.081)],
              "gun_blued", lambda t: (0.0032, 0.0018 - 0.0006 * t, 2.6), n=2, M=10)
    for i, y in enumerate((-0.006, 0.188)):
        screw(a, f"GuardScrew{i}", (0, y, -0.0625 if i == 0 else -0.0605), 0.0032, "-z")
    # sling swivel studs and loops
    for i, (y, z) in enumerate(((-0.19, -0.047), (0.42, -0.096))):
        a.tube(f"SwivelStud{i}", (0, y, z + 0.004), (0, y, z - 0.010), 0.0035, 0.0035, "gun_blued", seg=8)
        torus(a, f"Swivel{i}", (0, y, z - 0.010 - 0.0085), 0.0095, 0.0019, "gun_blued", axis="x")

    def r_at(y):
        return 0.0148 + (rm - 0.0148) * (-0.016 - y) / (-0.016 - (ym + 0.004))

    if sights == "iron":
        yf = ym + 0.018
        loft(a, "FrontRamp", [(yf - 0.012, r_at(yf) + 0.001, r_at(yf) - 0.004, 0.003, 0.0055, 0.0058, 3),
                              (yf + 0.002, r_at(yf) + 0.0045, r_at(yf) - 0.004, 0.003, 0.0055, 0.0058, 3),
                              (yf + 0.030, r_at(yf) + 0.0005, r_at(yf) - 0.004, 0.002, 0.005, 0.0058, 3)],
             metal, n=2, M=14)
        a.rbox("FrontBlade", (-0.0012, yf - 0.006, r_at(yf) + 0.003), (0.0012, yf + 0.002, r_at(yf) + 0.0135),
               metal, bev=0.0005)
        sphere(a, "FrontBead", (0, yf - 0.0055, r_at(yf) + 0.0128), 0.0021, "orange", seg=10)
        lathe(a, "SightHood", [(0.0068, 0), (0.0080, 0), (0.0080, 0.016), (0.0068, 0.016)],
              (0, yf + 0.006, r_at(yf) + 0.009), metal, closed=True, seg=16)
        yr = -0.33
        a.rbox("RearBase", (-0.0055, yr - 0.009, r_at(yr) - 0.003), (0.0055, yr + 0.009, r_at(yr) + 0.0035), metal,
               bev=0.002, seg=2)
        slab_pts = [(-0.0075, 0.0), (0.0075, 0.0), (0.0075, 0.012), (0.0022, 0.012), (0.0010, 0.0085),
                    (-0.0010, 0.0085), (-0.0022, 0.012), (-0.0075, 0.012)]
        build(a, "RearLeaf", [[(u, yr + dy, r_at(yr) + 0.003 + v) for u, v in slab_pts] for dy in (-0.0014, 0.0014)],
              metal)
    if brake:
        prof = [(0, 0), (0.0108, 0), (0.0114, 0.002), (0.0114, 0.010)]
        for t in (0.012, 0.024):
            prof += [(0.0094, t + 0.001), (0.0094, t + 0.008), (0.0114, t + 0.009)]
        prof += [(0.0114, 0.050), (0.0104, 0.052), (0.0045, 0.052), (0.0045, 0.046), (0, 0.046)]
        lathe(a, "Brake", prof, (0, ym + 0.004, 0), metal, seg=14)
    if bipod:
        loft(a, "BipodBody", [(-0.222, -0.046, -0.066, 0.010, 0.016, 0.016, 3.5),
                              (-0.186, -0.046, -0.066, 0.010, 0.016, 0.016, 3.5)], "gun_blued", n=1, M=16)
        box(a, "BipodKnob", rx(0.016, 0.024), (-0.208, -0.200), (-0.060, -0.052), "gun_blued", bev=0.002)
        for sgn in (-1, 1):
            a.tube(f"BipodLeg{sgn}", (sgn * 0.010, -0.19, -0.061), (sgn * 0.010, -0.40, -0.061), 0.0058, 0.0058,
                   "gun_blued", seg=12)
            a.tube(f"BipodLower{sgn}", (sgn * 0.010, -0.34, -0.061), (sgn * 0.010, -0.43, -0.061), 0.0044, 0.0044,
                   "steel_dk", seg=12)
            lathe(a, f"BipodFoot{sgn}", [(0, 0), (0.0055, 0), (0.0078, 0.006), (0.0078, 0.012), (0.0060, 0.016),
                                         (0, 0.017)], (sgn * 0.010, -0.426, -0.061), "rubber", seg=12)


# ------------------------------------------------------------------ pump shotgun
def pump_shotgun(a):
    loft(a, "Receiver", [(-0.002, 0.018, -0.038, 0.010, 0.0155, 0.0150, 3.4),
                         (0.004, 0.021, -0.041, 0.0115, 0.0165, 0.0160, 3.6),
                         (0.180, 0.021, -0.041, 0.0115, 0.0165, 0.0160, 3.6),
                         (0.198, 0.020, -0.041, 0.0110, 0.0165, 0.0160, 3.6),
                         (0.210, 0.013, -0.039, 0.0100, 0.0162, 0.0158, 3.6),
                         (0.216, 0.008, -0.037, 0.0095, 0.0158, 0.0154, 3.6)], "gun_blued", n=2, M=24)
    box(a, "EjectPort", rx(0.0150, 0.0167), (0.050, 0.138), (-0.012, 0.010), "black", bev=0.0005)
    box(a, "BoltFace", rx(0.0146, 0.0163), (0.118, 0.136), (-0.009, 0.007), "steel", bev=0.0006)
    a.rbox("LoadPort", (-0.0105, 0.030, -0.0418), (0.0105, 0.128, -0.0395), "black", bev=0.0005)
    a.rbox("Elevator", (-0.0085, 0.040, -0.0408), (0.0085, 0.118, -0.0385), "gun_blued", bev=0.0006)
    screw(a, "PinA", (0.0166, 0.150, -0.030), 0.0026, "x")
    screw(a, "PinB", (0.0166, 0.190, -0.030), 0.0026, "x")
    screw(a, "PinC", (-0.0166, 0.150, -0.030), 0.0026, "-x")
    screw(a, "PinD", (-0.0166, 0.190, -0.030), 0.0026, "-x")
    a.rbox("Safety", (-0.0045, 0.195, 0.0185), (0.0045, 0.212, 0.0245), "black", bev=0.0018)
    lathe(a, "Barrel", [(0, 0), (0.0106, 0), (0.0104, 0.700), (0.0098, 0.702), (0.0090, 0.702), (0.0090, 0.694),
                        (0, 0.694)], (0, 0.002, 0), "gun_blued", seg=20)
    lathe(a, "Bore", [(0, 0.6945), (0.0091, 0.6945), (0.0091, 0.6955), (0, 0.6955)], (0, 0.002, 0), "black", seg=12)
    lathe(a, "BarrelShank", [(0, 0), (0.0145, 0), (0.0145, 0.032), (0.0115, 0.042), (0, 0.042)], (0, 0.002, 0),
          "gun_blued", seg=20)
    a.rbox("Rib", (-0.0042, -0.696, 0.0128), (0.0042, -0.035, 0.0152), "gun_blued", bev=0.0012)
    for i in range(12):
        y = -0.065 - i * 0.054
        a.rbox(f"RibPost{i}", (-0.0018, y - 0.004, 0.0092), (0.0018, y + 0.004, 0.0133), "gun_blued", bev=0.0006)
    sphere(a, "Bead", (0, -0.689, 0.0172), 0.0023, "brass", seg=10)
    zm = -0.025
    a.tube("MagTube", (0, 0.004, zm), (0, -0.52, zm), 0.0112, 0.0112, "gun_blued", seg=18)
    lathe(a, "MagCap", [(0, 0), (0.0125, 0)] + rib_prof(0.0125, 0.0133, 0.003, 0.022, 3)[1:-1] +
          [(0.0128, 0.026), (0.010, 0.034), (0, 0.035)], (0, -0.522, zm), "gun_blued", seg=14)
    loft(a, "BarrelLug", [(-0.530, 0.0, zm, 0.006, 0.0085, 0.0115, 3), (-0.508, 0.0, zm, 0.006, 0.0085, 0.0115, 3)],
         "gun_blued", n=1, M=16)
    lathe(a, "LugRing", [(0.0105, 0), (0.0138, 0), (0.0142, 0.002), (0.0142, 0.020), (0.0138, 0.022), (0.0105, 0.022)],
          (0, -0.508, zm), "gun_blued", seg=20, closed=True)
    # pump: grooved walnut forend riding the magazine tube, oval section (separate: it slides)
    prof = [(0.0112, 0), (0.0175, 0), (0.0205, 0.008), (0.0215, 0.025)]
    for i in range(8):
        t = 0.042 + i * 0.0175
        prof += [(0.0215, t), (0.0196, t + 0.004), (0.0196, t + 0.009), (0.0215, t + 0.013)]
    prof += [(0.0215, 0.19), (0.0205, 0.205), (0.0175, 0.215), (0.0112, 0.215)]
    p = lathe(a, "Pump", prof, (0, -0.095, zm), "walnut", seg=16, closed=True, keep=True)
    p.scale = (1.0, 0.86, 1.0)
    for sgn in (-1, 1):
        a.rbox(f"ActionBar{sgn}", (sgn * 0.0098 - 0.0012, -0.11, zm + 0.004), (sgn * 0.0098 + 0.0012, 0.02, zm + 0.010),
               "steel_dk", bev=0.0005)
    # trigger group: plate, flat guard strap, trigger, cross-bolt
    a.rbox("TriggerPlate", (-0.0125, 0.096, -0.048), (0.0125, 0.207, -0.036), "black", bev=0.003, seg=2)
    sweep_sec(a, "TriggerGuard", [(0, 0.101, -0.046), (0, 0.108, -0.068), (0, 0.128, -0.080), (0, 0.160, -0.080),
                                  (0, 0.184, -0.070), (0, 0.196, -0.046)], "black",
              lambda t: (0.0055, 0.0022, 3.0), n=3, M=12)
    sweep_sec(a, "Trigger", [(0, 0.141, -0.046), (0, 0.144, -0.059), (0, 0.141, -0.068), (0, 0.135, -0.072)],
              "black", lambda t: (0.0033, 0.0019 - 0.0006 * t, 2.6), n=2, M=10)
    # walnut stock
    st = [(0.211, 0.0085, -0.0365, 0.0095, 0.0158, 0.0154, 3.4),
          (0.222, 0.014, -0.045, 0.0120, 0.0165, 0.0152, 3.0),
          (0.236, 0.016, -0.088, 0.0140, 0.0164, 0.0150, 2.5),
          (0.250, 0.018, -0.115, 0.0142, 0.0162, 0.0152, 2.4),
          (0.266, 0.020, -0.120, 0.0144, 0.0164, 0.0150, 2.4),
          (0.280, 0.021, -0.098, 0.0148, 0.0170, 0.0146, 2.5),
          (0.298, 0.022, -0.078, 0.0150, 0.0176, 0.0146, 2.6),
          (0.360, 0.025, -0.084, 0.0142, 0.0190, 0.0152, 2.7),
          (0.430, 0.028, -0.104, 0.0148, 0.0204, 0.0160, 2.9),
          (0.495, 0.030, -0.123, 0.0155, 0.0212, 0.0168, 3.2)]
    loft(a, "Stock", st, "walnut", n=2, M=18)
    last = st[-1]
    loft(a, "ButtPad", [(0.492,) + tuple(last[1:]),
                        (0.511, last[1] + 0.001, last[2] - 0.001) + tuple(last[3:]),
                        (0.518, last[1] - 0.003, last[2] + 0.003, last[3] * 0.85, last[4] * 0.88, last[5] * 0.85,
                         last[6])], "rubber", n=1)
    a.tube("SwivelStud", (0, 0.43, -0.098), (0, 0.43, -0.113), 0.0035, 0.0035, "gun_blued", seg=8)
    torus(a, "Swivel", (0, 0.43, -0.1215), 0.0095, 0.0019, "gun_blued", axis="x")


# ------------------------------------------------------------------ compound bow
def bow(a):
    yf = lambda z: -0.045 + 0.022 * (z / 0.30) ** 2  # riser front edge  # noqa: E731
    D = 0.036

    def xr_at(z):  # riser x-range: the sight window is cut from the left (+X) side above the shelf
        if 0.024 <= abs(z) <= 0.120 and z > 0:
            return (-0.011, -0.004)
        return (-0.011, 0.011)

    zs = [-0.140, -0.110, -0.070, -0.030, 0.000, 0.012, 0.024, 0.050, 0.090, 0.120, 0.132, 0.140]
    stations = []
    for z in zs:
        x0, x1 = xr_at(z)
        hw = (x1 - x0) / 2
        stations.append((z, yf(z) + D, yf(z), hw * 0.9, hw, hw * 0.9, 4.0, (x0 + x1) / 2))
    loft(a, "RiserMid", stations, "blk_metal", axis="z", n=1, M=20)
    for s, sg in (("Top", 1), ("Bot", -1)):
        z0, z1 = 0.128, 0.285
        zz = [z0 + (z1 - z0) * i / 4 for i in range(5)]
        sweep_sec(a, f"Front{s}", [(0, yf(z) + 0.006, sg * z) for z in zz], "blk_metal",
                  lambda t: (0.0105, 0.0062, 3.2), n=2, M=14)
        sweep_sec(a, f"Rear{s}", [(0, yf(z) + D - 0.006, sg * z) for z in zz], "blk_metal",
                  lambda t: (0.0105, 0.0062, 3.2), n=2, M=14)
        for i, (p, q) in enumerate(((0.140, 0.205), (0.205, 0.272))):
            sweep_sec(a, f"Brace{s}{i}", [(0, yf(p) + 0.008, sg * p), (0, yf(q) + D - 0.008, sg * q)], "blk_metal",
                      lambda t: (0.0072, 0.0042, 3.0), n=1, M=12)
        e = [(0.272, 0.315), (-0.315, -0.272)][0 if sg > 0 else 1]
        loft(a, f"RiserEnd{s}", [(e[0], yf(e[0]) + D, yf(e[0]), 0.0095, 0.011, 0.0095, 3.5),
                                 (e[1], yf(e[1]) + D, yf(e[1]), 0.0095, 0.011, 0.0095, 3.5)],
             "blk_metal", axis="z", n=1, M=20)
    # grip: rounded, swelling out of the back of the riser
    gz = [-0.122, -0.108, -0.088, -0.062, -0.034, -0.008, 0.010, 0.022, 0.030]
    gb = [0.0, 0.010, 0.018, 0.022, 0.022, 0.018, 0.011, 0.005, 0.0005]
    loft(a, "Grip", [(z, yf(z) + D + b, yf(z) + D - 0.014, 0.0125, 0.0138, 0.0125, 2.4) for z, b in zip(gz, gb)],
         "black", axis="z", n=2, M=18)
    # limbs, pockets, cams, axles (top and bottom mirrored)
    yc, zc = 0.135, 0.40
    for s, sg in (("Top", 1), ("Bot", -1)):
        root, tip = Vector((-0.012, 0.29)), Vector((yc + 0.010, zc + 0.006))
        d = (tip - root).normalized()
        nrm = Vector((-d.y, d.x))
        Ln = (tip - root).length
        path = [root + d * (Ln * i / 5) + nrm * (0.008 * math.sin(math.pi * i / 5)) for i in range(6)]
        for side in (-1, 1):
            sweep_sec(a, f"Limb{s}{side}", [(side * 0.0105, p.x, sg * p.y) for p in path], "poly_olive",
                      lambda t: (0.0052, 0.0098 - 0.0050 * t, 4.0), n=2, M=14)
        q0, q1 = root - d * 0.014, root + d * 0.046
        sweep_sec(a, f"Pocket{s}", [(0, q0.x, sg * q0.y), (0, q1.x, sg * q1.y)], "blk_metal",
                  lambda t: (0.0185, 0.0145 - 0.002 * t, 3.5), n=1, M=18)
        loop = [(0, yc + (0.032 + 0.0055 * math.cos(th)) * math.cos(th),
                 sg * zc + (0.032 + 0.0055 * math.cos(th)) * math.sin(th)) for th in
                [math.tau * i / 12 for i in range(12)]]
        sweep_sec(a, f"CamTrack{s}", loop, "steel_dk", lambda t: (0.0056, 0.0036, 3.0), n=2, M=8, closed=True)
        web = [(0, yc + (0.028 + 0.0045 * math.cos(th)) * math.cos(th),
                sg * zc + (0.028 + 0.0045 * math.cos(th)) * math.sin(th)) for th in
               [math.tau * i / 20 for i in range(20)]]
        build(a, f"CamWeb{s}", [[(x, p[1], p[2]) for p in web] for x in (-0.0022, 0.0022)], "blk_metal")
        a.rbox(f"CamModule{s}", (-0.0035, yc - 0.034, sg * zc - 0.014), (0.0035, yc - 0.012, sg * zc + 0.014),
               "steel_dk", bev=0.002)
        lathe(a, f"CamHub{s}", [(0, 0), (0.0105, 0), (0.0115, 0.0015), (0.0115, 0.0145), (0.0105, 0.016), (0, 0.016)],
              (-0.008, yc, sg * zc), "blk_metal", axis="x", seg=18)
        a.tube(f"Axle{s}", (-0.0195, yc, sg * zc), (0.0195, yc, sg * zc), 0.0042, 0.0042, "steel", seg=12)
        for sx in (-1, 1):
            screw(a, f"AxleClip{s}{sx}", (sx * 0.0195, yc, sg * zc), 0.0050, "x" if sx > 0 else "-x", "black")
    ys = yc + 0.0372
    a.tube("String", (0, ys, zc), (0, ys, -zc), 0.0017, 0.0017, "black", seg=8)
    for z0 in (0.004, -0.030):
        a.tube(f"Serving{z0}", (0, ys, z0 + 0.03), (0, ys, z0), 0.0021, 0.0021, "black", seg=8)
    torus(a, "Peep", (0, ys, 0.13), 0.0055, 0.0022, "black", axis="-y", seg=12, rseg=6)
    torus(a, "DLoop", (0, ys + 0.008, 0.028), 0.008, 0.0019, "orange", axis="x", seg=12, rseg=6)
    # cable guard (right side) and cables running through its slide
    a.tube("CableRod", (-0.008, yf(0.08) + D - 0.006, 0.08), (-0.028, 0.10, 0.08), 0.0042, 0.0042, "blk_metal",
           seg=12)
    loft(a, "CableSlide", [(0.088, 0.091, 0.072, 0.006, 0.007, 0.006, 3.5, -0.029),
                           (0.112, 0.091, 0.072, 0.006, 0.007, 0.006, 3.5, -0.029)], "black", n=1, M=14)
    for i, (x, z) in enumerate(((-0.026, 0.085), (-0.032, 0.078))):
        a.sweep(f"Cable{i}", [(-0.002, yc - 0.022, zc - 0.004), (x, 0.10, z), (-0.002, yc - 0.022, -zc + 0.004)],
                0.0018, "black", res=8)
    # drop-away rest on the shelf
    loft(a, "RestBody", [(-0.044, 0.036, 0.020, 0.008, 0.009, 0.008, 3.5, 0.004),
                         (-0.018, 0.036, 0.020, 0.008, 0.009, 0.008, 3.5, 0.004)], "black", n=1, M=14)
    sweep_sec(a, "RestArm", [(0, -0.026, 0.034), (0, -0.031, 0.040), (0, -0.040, 0.046)], "steel_dk",
              lambda t: (0.0018, 0.0012, 2.5), n=2, M=8)
    # pin sight on the left of the upper riser
    ysg = -0.105
    loft(a, "SightBar", [(yf(0.146) + 0.010, 0.153, 0.140, 0.004, 0.0042, 0.004, 3.5, 0.013),
                         (ysg - 0.004, 0.153, 0.140, 0.004, 0.0042, 0.004, 3.5, 0.013)], "blk_metal", n=1, M=14)
    a.rbox("SightPost", (0.012, ysg - 0.007, 0.104), (0.030, ysg + 0.007, 0.153), "blk_metal", bev=0.003, seg=2)
    torus(a, "SightRing", (0, ysg, 0.11), 0.024, 0.0045, "blk_metal", axis="-y", seg=24, rseg=8)
    for i, z in enumerate((0.118, 0.110, 0.102)):
        a.tube(f"Pin{i}", (0.023, ysg, z), (0.002, ysg, z), 0.0011, 0.0011, "steel", seg=6)
        sphere(a, f"PinTip{i}", (0.0015, ysg, z), 0.0019, "orange", seg=8)
    # stabilizer: rod with a rubber damper
    a.tube("Stab", (0, yf(-0.10) + 0.005, -0.10), (0, -0.30, -0.10), 0.0095, 0.0095, "blk_metal", seg=16)
    lathe(a, "StabDamp", [(0, 0), (0.0115, 0)] + rib_prof(0.0135, 0.0148, 0.004, 0.026, 3)[1:-1] +
          [(0.012, 0.032), (0, 0.033)], (0, -0.298, -0.10), "rubber", seg=16)


# ------------------------------------------------------------------ crossbow
def crossbow(a):
    zc = 0.018
    # aluminium rail with a flight groove, ridges either side
    rail = [(-0.016, -0.014), (0.016, -0.014), (0.016, 0.0115), (0.0145, 0.0140), (0.0060, 0.0140),
            (0.0045, 0.0100), (-0.0045, 0.0100), (-0.0060, 0.0140), (-0.0145, 0.0140), (-0.016, 0.0115)]
    build(a, "Rail", [[(u, y, v) for u, v in rail] for y in (-0.372, 0.040)], "blk_metal", sharp=35)
    # main body: housing, trigger grip, front of the butt
    loft(a, "Stock", [(-0.032, 0.024, -0.026, 0.017, 0.020, 0.016, 3.2),
                      (-0.022, 0.030, -0.031, 0.019, 0.0225, 0.018, 3.4),
                      (0.100, 0.030, -0.032, 0.019, 0.0225, 0.018, 3.4),
                      (0.125, 0.030, -0.040, 0.019, 0.0215, 0.0175, 3.0),
                      (0.140, 0.030, -0.075, 0.0185, 0.0198, 0.0170, 2.7),
                      (0.155, 0.031, -0.111, 0.0178, 0.0186, 0.0168, 2.5),
                      (0.172, 0.032, -0.123, 0.0176, 0.0184, 0.0168, 2.5),
                      (0.192, 0.034, -0.120, 0.0176, 0.0184, 0.0166, 2.5),
                      (0.205, 0.036, -0.092, 0.0176, 0.0188, 0.0166, 2.6),
                      (0.222, 0.039, -0.066, 0.0172, 0.0193, 0.0166, 2.8),
                      (0.246, 0.042, -0.060, 0.0168, 0.0194, 0.0166, 3.0)], "poly_olive", n=2, M=18)
    # skeleton butt: comb bar, bottom bar, rear post, pad
    sweep_sec(a, "Comb", [(0, 0.232, 0.031), (0, 0.300, 0.040), (0, 0.380, 0.041), (0, 0.440, 0.039)], "poly_olive",
              lambda t: (0.0168, 0.0105, 3.0), n=3, M=16)
    sweep_sec(a, "ButtBar", [(0, 0.234, -0.050), (0, 0.330, -0.059), (0, 0.440, -0.072)], "poly_olive",
              lambda t: (0.0160, 0.0095, 3.0), n=3, M=16)
    loft(a, "ButtPost", [(0.408, 0.047, -0.084, 0.0150, 0.0175, 0.0155, 3.2),
                         (0.452, 0.050, -0.090, 0.0155, 0.0180, 0.0160, 3.4)], "poly_olive", n=1, M=18)
    loft(a, "ButtPad", [(0.449, 0.050, -0.090, 0.0155, 0.0180, 0.0160, 3.4),
                        (0.466, 0.051, -0.091, 0.0155, 0.0180, 0.0160, 3.4),
                        (0.471, 0.047, -0.087, 0.0130, 0.0155, 0.0135, 3.4)], "rubber", n=1, M=18)
    # foregrip and finger guards
    loft(a, "Foregrip", [(-0.302, -0.011, -0.022, 0.010, 0.012, 0.009, 2.5),
                         (-0.290, -0.010, -0.040, 0.0165, 0.0185, 0.014, 2.6),
                         (-0.250, -0.010, -0.048, 0.0175, 0.0195, 0.015, 2.6),
                         (-0.150, -0.010, -0.051, 0.0175, 0.0195, 0.015, 2.6),
                         (-0.060, -0.010, -0.046, 0.0175, 0.0195, 0.015, 2.6),
                         (-0.030, -0.010, -0.030, 0.0175, 0.0195, 0.016, 2.8)], "poly_olive", n=2, M=18)
    for sgn in (-1, 1):
        sweep_sec(a, f"FingerGuard{sgn}", [(sgn * 0.010, -0.126, -0.028), (sgn * 0.034, -0.126, -0.016),
                                          (sgn * 0.046, -0.126, 0.002)], "poly_olive",
                  lambda t: (0.009 - 0.002 * t, 0.0055 - 0.001 * t, 3.0), n=2, M=12, up=(0, 1, 0))
    # picatinny rail on top of the housing, trigger, guard, safety
    a.rbox("Picatinny", (-0.0105, -0.012, 0.028), (0.0105, 0.150, 0.0335), "blk_metal", bev=0.0015)
    for i in range(10):
        y = -0.004 + i * 0.0155
        a.rbox(f"PicRib{i}", (-0.0105, y - 0.003, 0.0333), (0.0105, y + 0.003, 0.0372), "blk_metal")
    sweep_sec(a, "TriggerGuard", [(0, 0.083, -0.029), (0, 0.090, -0.055), (0, 0.112, -0.069), (0, 0.140, -0.066),
                                  (0, 0.150, -0.050), (0, 0.150, -0.036)], "black",
              lambda t: (0.0055, 0.0023, 3.0), n=3, M=12)
    sweep_sec(a, "Trigger", [(0, 0.110, -0.028), (0, 0.113, -0.044), (0, 0.110, -0.054), (0, 0.104, -0.058)],
              "black", lambda t: (0.0034, 0.0019 - 0.0006 * t, 2.6), n=2, M=10)
    box(a, "Safety", rx(0.0150, 0.0215), (0.150, 0.170), (0.010, 0.020), "black", bev=0.0018)
    # riser block, stirrup, limbs, cams
    loft(a, "Riser", [(-0.090, zc + 0.019, zc - 0.019, 0.013, 0.015, 0.013, 5.0, -0.384),
                      (-0.064, zc + 0.026, zc - 0.026, 0.021, 0.024, 0.021, 5.0, -0.382),
                      (-0.024, zc + 0.030, zc - 0.028, 0.025, 0.028, 0.025, 5.0, -0.382),
                      (0.024, zc + 0.030, zc - 0.028, 0.025, 0.028, 0.025, 5.0, -0.382),
                      (0.064, zc + 0.026, zc - 0.026, 0.021, 0.024, 0.021, 5.0, -0.382),
                      (0.090, zc + 0.019, zc - 0.019, 0.013, 0.015, 0.013, 5.0, -0.384)], "blk_metal", axis="x", n=1,
         M=24, sharp=40)
    sweep_sec(a, "Stirrup", [(-0.038, -0.398, zc - 0.006), (-0.056, -0.455, zc - 0.010), (0, -0.506, zc - 0.014),
                             (0.056, -0.455, zc - 0.010), (0.038, -0.398, zc - 0.006)], "black",
              lambda t: (0.0045, 0.0070, 3.0), n=5, M=12, up=(0, 0, 1))
    yc = -0.335
    for sgn in (-1, 1):
        root, tip = Vector((sgn * 0.058, -0.384)), Vector((sgn * 0.224, yc - 0.004))
        d = (tip - root).normalized()
        nrm = Vector((-d.y, d.x))
        Ln = (tip - root).length
        path = [root + d * (Ln * i / 5) - nrm * (sgn * 0.007 * math.sin(math.pi * i / 5)) for i in range(6)]
        for k, dz in enumerate((0.0107, -0.0107)):
            sweep_sec(a, f"Limb{sgn}{k}", [(p.x, p.y, zc + dz) for p in path], "black",
                      lambda t: (0.0047, 0.0115 - 0.0055 * t, 4.0), n=2, M=14, up=(0, 0, 1))
        cx = sgn * 0.215
        loop = [(cx + (0.025 + 0.005 * math.sin(th)) * math.cos(th), yc + (0.025 + 0.005 * math.sin(th)) * math.sin(th),
                 zc) for th in [math.tau * i / 12 for i in range(12)]]
        sweep_sec(a, f"CamTrack{sgn}", loop, "steel_dk", lambda t: (0.0052, 0.0034, 3.0), n=2, M=8, up=(0, 0, 1),
                  closed=True)
        web = [(cx + (0.0215 + 0.004 * math.sin(th)) * math.cos(th), yc + (0.0215 + 0.004 * math.sin(th)) * math.sin(th))
               for th in [math.tau * i / 18 for i in range(18)]]
        build(a, f"CamWeb{sgn}", [[(u, v, zc + dz) for u, v in web] for dz in (-0.002, 0.002)], "blk_metal")
        lathe(a, f"CamHub{sgn}", [(0, 0), (0.009, 0), (0.0098, 0.0015), (0.0098, 0.0125), (0.009, 0.014), (0, 0.014)],
              (cx, yc, zc - 0.007), "blk_metal", axis="z", seg=16)
        a.tube(f"Axle{sgn}", (cx, yc, zc - 0.0195), (cx, yc, zc + 0.0195), 0.0038, 0.0038, "steel", seg=10)
    ys = yc + 0.0302
    a.tube("String", (-0.215, ys, zc), (0.215, ys, zc), 0.0018, 0.0018, "black", seg=8)
    a.tube("Serving", (-0.03, ys, zc), (0.03, ys, zc), 0.0022, 0.0022, "black", seg=8)
    for k, dz in enumerate((-0.0035, 0.0035)):
        a.tube(f"Cable{k}", (-0.212, yc - 0.012, zc + dz), (0.212, -0.372, zc - dz), 0.0016, 0.0016, "black", seg=8)
    scope(a, 0.205, 0.068, k=0.75, tb=0.0127, o=0.020, e=0.019, rings=(0.004, 0.112), base_z=0.034, bases=False)


# ------------------------------------------------------------------ build
lib = Library("gen_weapons", root=MISC)

with lib.asset("HuntingRifleA", category="Weapons", collision="Box") as a:
    bolt_rifle(a, "walnut", "gun_blued", barrel=0.56, sights="iron")
    held(a, (0, 0.24, -0.09), "Iron sights, no scope.")

with lib.asset("HuntingRifleScoped", category="Weapons", collision="Box") as a:
    bolt_rifle(a, "wood_dk", "steel_dk", barrel=0.61, sights=None, tip="black", brake=True)
    scope(a, 0.272, 0.052, rings=(0.010, 0.158))
    held(a, (0, 0.24, -0.09), "4-16x50 scope; stainless barrelled action with muzzle brake.")

with lib.asset("ThermalRifleA", category="Weapons", collision="Box") as a:
    bolt_rifle(a, "poly_olive", "gun_blued", barrel=0.51, sights=None, brake=True, bipod=True, synthetic=True)
    thermal_scope(a, 0.282, 0.052, rings=(0.030, 0.150))
    held(a, (0, 0.24, -0.09), "Thermal riflescope; bipod folded forward under the forend.")

with lib.asset("PumpShotgunA", category="Weapons", collision="Box") as a:
    pump_shotgun(a)
    held(a, (0, 0.26, -0.085), "PumpShotgunA_Pump is separate: it slides 0.32 studs toward the back to cycle.")

with lib.asset("CompoundBowA", category="Weapons", collision="Box") as a:
    bow(a)
    held(a, (0, 0.02, -0.04), "Held upright by the riser grip, arrow shelf on the left; string at rest (not drawn).")

with lib.asset("CrossbowA", category="Weapons", collision="Box") as a:
    crossbow(a)
    held(a, (0, 0.17, -0.07), "Uncocked, no bolt loaded; foot stirrup at the front.")

lib.finish()
