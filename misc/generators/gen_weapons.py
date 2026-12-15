"""Hunting weapons: three bolt-action rifles, a pump shotgun, a compound bow and a crossbow.

Built in metres at real size, then scaled to studs (1 stud = 0.28 m) at the end of each asset.
Front (muzzle / arrow direction) = -Y, up = +Z. A right-handed weapon's right side is -X
(facing -Y, the shooter's right hand is on -X): bolt handles, ejection port and windage turrets sit there.
Each asset stands as if held level; pivot = bottom centre (finish() recentres). The manifest notes give
the hand grip position relative to the pivot, for placing a Tool Handle.

- HuntingRifleA      22" sporter, walnut stock, blued steel, iron sights (ramp front with bead, notch rear)
- HuntingRifleScoped stainless barrelled action, dark walnut with black forend tip and grip cap, muzzle brake,
                     4-16x50 scope in rings
- ThermalRifleA      olive synthetic stock, blued, threaded brake, thermal riflescope (germanium objective,
                     control pad, battery cap), folded bipod
- PumpShotgunA       12 ga, 26" vent-rib barrel, walnut stock and pump; the pump is a separate part (slides back)
- CompoundBowA       31" axle-to-axle, truss riser with sight window, split limbs, eccentric cams, pin sight,
                     drop-away rest, stabilizer, cable guard
- CrossbowA          forward-draw compound crossbow, uncocked, split limbs, foot stirrup, finger guards, 4x32 scope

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
from lib_common import Library, R, bbox, smooth_profile  # noqa: E402

S = 1 / 0.28  # metres -> studs
RT = -1       # sign of the shooter's right side on X


# ------------------------------------------------------------------ helpers (metres)
def outline(pts, per=3):
    """Closed outline through (u, v) points; a third item ('c') marks a sharp corner. per=1: no smoothing."""
    P = [tuple(p[:2]) for p in pts]
    if per == 1:
        return P
    n = len(P)
    corners = [i for i, p in enumerate(pts) if len(p) > 2]
    out = []
    if not corners:
        for i in range(n):
            p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
            for k in range(per):
                t = k / per
                t2, t3 = t * t, t * t * t
                out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                        + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
        return out
    c0 = corners[0]
    P = P[c0:] + P[:c0]
    cs = sorted((c - c0) % n for c in corners) + [n]
    for a, b in zip(cs, cs[1:]):
        seg = P[a:b + 1] if b < n else P[a:] + [P[0]]
        out += (seg if len(seg) == 2 else smooth_profile(seg, per))[:-1]
    return out


def slab(a, role, pts, swatch, xr=(-0.01, 0.01), bev=0.003, seg=2, xfn=None, plane="yz", per=3, keep=False):
    """Extrude a closed (u, v) outline across w. plane 'yz': u=y, v=z, w=x. plane 'xy': u=x, v=y, w=z.
    xr = (w0, w1); xfn(u, v) -> (w0, w1) varies the thickness over the outline."""
    P = outline(pts, per)
    P = [p for i, p in enumerate(P) if (Vector(p) - Vector(P[i - 1])).length > 1e-6]
    bm = bmesh.new()
    lo = [bm.verts.new((0, u, v)) for u, v in P]
    hi = [bm.verts.new((1, u, v)) for u, v in P]
    bm.faces.new(lo)
    bm.faces.new(list(reversed(hi)))
    n = len(P)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    w = xr[1] - xr[0]
    for v in bm.verts:
        v.co.x *= w
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev > 0:
        edges = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=edges, offset=min(bev, w * 0.45), offset_type="OFFSET", segments=seg, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method="BEAUTY",
                          ngon_method="BEAUTY")
    for v in bm.verts:
        t = v.co.x / w
        w0, w1 = xfn(v.co.y, v.co.z) if xfn else xr
        v.co.x = w0 + (w1 - w0) * t
    if plane == "xy":
        for v in bm.verts:
            v.co = Vector((v.co.y, v.co.z, v.co.x))
    return a._finish(role, bm, swatch, keep=keep)


AXIS_ROT = {"z": (0, 0, 0), "-z": (R(180), 0, 0), "x": (0, R(90), 0), "-x": (0, R(-90), 0),
            "-y": (R(90), 0, 0), "y": (R(-90), 0, 0)}


def lathe(a, role, prof, c, swatch, axis="-y", seg=18, closed=False, keep=False):
    """Revolve (r, t) with t running from c along axis ('-y' = toward the muzzle)."""
    return a.lathe(role, prof, swatch, seg=seg, loc=c, rot=AXIS_ROT[axis], closed=closed, keep=keep)


def torus(a, role, c, rr, r, swatch, axis="z", seg=10, rseg=5):
    prof = [(rr + r * math.cos(math.tau * k / rseg), r * math.sin(math.tau * k / rseg)) for k in range(rseg)]
    return a.lathe(role, prof, swatch, seg=seg, loc=c, rot=AXIS_ROT[axis], closed=True)


def sphere(a, role, c, r, swatch, seg=12):
    prof = [(r * math.sin(math.pi * k / 6), -r * math.cos(math.pi * k / 6)) for k in range(7)]
    return a.lathe(role, prof, swatch, seg=seg, loc=c)


def held(a, grip, extra=""):
    """Scale the asset from metres to studs and write the grip position into the notes."""
    for ob in a.parts:
        ob.location = ob.location * S
        ob.scale = Vector(ob.scale) * S
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    g = Vector(grip) * S
    back = g.y - (lo.y + hi.y) / 2
    up = g.z - lo.z
    side = (g.x - (lo.x + hi.x) / 2) * RT
    a.rec["notes"] = (f"Held item. Hand grip {back:.2f} studs behind, {up:.2f} above and {side:+.2f} right of the pivot "
                      f"(front = LookVector). {extra}").strip()


# ------------------------------------------------------------------ scopes
def scope(a, y_rear, zs, L=0.36, tb=0.015, o=0.030, e=0.0215, body="gun_blued", rings=(), ring_z0=0.012):
    """Riflescope along -Y from y_rear, axis height zs. tb = main tube radius, o = objective, e = eyepiece."""
    k = L / 0.36
    prof = [(0, 0.006), (e - 0.005, 0.006), (e - 0.005, 0.001), (e - 0.003, 0), (e, 0.003), (e, 0.045 * k),
            (e - 0.001, 0.055 * k), (tb + 0.004, 0.075 * k), (tb + 0.0008, 0.095 * k), (tb + 0.0012, 0.097 * k),
            (tb + 0.0012, 0.118 * k), (tb, 0.122 * k), (tb, 0.245 * k), (o - 0.0015, 0.30 * k), (o, 0.305 * k),
            (o, L - 0.002), (o - 0.0015, L), (o - 0.0035, L), (o - 0.0035, L - 0.006), (0, L - 0.006)]
    lathe(a, "ScopeBody", prof, (0, y_rear, zs), body, seg=16)
    lathe(a, "ScopeLensRear", [(0, 0.0048), (e - 0.0048, 0.0048), (e - 0.0048, 0.0062), (0, 0.0062)],
          (0, y_rear, zs), "lens", seg=14)
    lathe(a, "ScopeLensFront", [(0, L - 0.0065), (o - 0.0033, L - 0.0065), (o - 0.0033, L - 0.0045),
                                (0, L - 0.0045)], (0, y_rear, zs), "lens", seg=14)
    # turret saddle with elevation (top), windage (right) and parallax (left) knobs
    yc = y_rear - 0.165 * k
    a.rbox("ScopeSaddle", (-tb - 0.0006, yc - 0.02 * k, zs - 0.010), (tb + 0.0006, yc + 0.02 * k, zs + 0.012),
           body, bev=0.004, seg=2)
    knob = [(0, 0), (0.0085 * k, 0), (0.0085 * k, 0.011 * k), (0.0102 * k, 0.012 * k), (0.0102 * k, 0.022 * k),
            (0.0092 * k, 0.0235 * k), (0, 0.0235 * k)]
    lathe(a, "TurretElev", knob, (0, yc, zs + 0.008), body, axis="z", seg=12)
    lathe(a, "TurretWind", knob, (0.008 * RT, yc, zs), body, axis="-x" if RT < 0 else "x", seg=12)
    lathe(a, "TurretPlx", [(0, 0), (0.0075 * k, 0), (0.0075 * k, 0.016 * k), (0.0065 * k, 0.0175 * k), (0, 0.0175 * k)],
          (-0.008 * RT, yc, zs), body, axis="x" if RT < 0 else "-x", seg=12)
    # power-ring throw lever
    a.rbox("ScopeThrow", (-0.002, y_rear - 0.108 * k, zs + tb), (0.002, y_rear - 0.100 * k, zs + tb + 0.008),
           body, bev=0.001)
    for i, yr in enumerate(rings):
        lathe(a, f"Ring{i}", [(tb - 0.0003, 0), (tb + 0.0045, 0), (tb + 0.0045, 0.012), (tb - 0.0003, 0.012)],
              (0, yr + 0.006, zs), "gun_blued", seg=16, closed=True)
        a.rbox(f"RingBase{i}", (-0.009, yr - 0.0055, ring_z0), (0.009, yr + 0.0055, zs - tb - 0.002), "gun_blued",
               bev=0.002, seg=1)
        a.rbox(f"RingCap{i}", (-tb - 0.006, yr - 0.004, zs - 0.0025), (tb + 0.006, yr + 0.004, zs + 0.0025),
               "gun_blued", bev=0.0015, seg=1)


def thermal_scope(a, y_rear, zs, rings=()):
    """Thermal riflescope: rubber eyecup, electronics housing with control pad, 30 mm tube, germanium objective."""
    lathe(a, "ThermEyecup", [(0, 0.008), (0.015, 0.008), (0.015, 0.0), (0.0215, 0.0), (0.0235, 0.004),
                             (0.0235, 0.024), (0.021, 0.03), (0, 0.03)], (0, y_rear, zs), "rubber", seg=14)
    lathe(a, "ThermLens", [(0, 0.0068), (0.0153, 0.0068), (0.0153, 0.0085), (0, 0.0085)], (0, y_rear, zs),
          "lens", seg=14)
    body = [(0, 0.028), (0.0225, 0.028), (0.0235, 0.032), (0.0235, 0.098), (0.0215, 0.104), (0.0165, 0.112),
            (0.015, 0.118), (0.015, 0.235), (0.0175, 0.245), (0.029, 0.262), (0.0305, 0.268), (0.0305, 0.33),
            (0.0285, 0.336), (0.0255, 0.336), (0.0255, 0.330), (0, 0.330)]
    lathe(a, "ThermBody", body, (0, y_rear, zs), "gun_blued", seg=16)
    # knurled focus ring on the objective
    for i in range(3):
        t = 0.280 + i * 0.016
        lathe(a, f"ThermRib{i}", [(0.0302, t), (0.0318, t + 0.002), (0.0318, t + 0.005), (0.0302, t + 0.007)],
              (0, y_rear, zs), "rubber", seg=14, closed=True)
    lathe(a, "ThermGe", [(0, 0.3285), (0.0258, 0.3285), (0.0258, 0.3305), (0, 0.3305)], (0, y_rear, zs),
          "germanium", seg=16)
    # control pad on top of the housing, three buttons
    a.rbox("ThermPad", (-0.016, y_rear - 0.092, zs + 0.012), (0.016, y_rear - 0.040, zs + 0.029), "gun_blued",
           bev=0.004, seg=2)
    for i, dy in enumerate((-0.054, -0.066, -0.078)):
        lathe(a, f"ThermBtn{i}", [(0, 0), (0.0045, 0), (0.0045, 0.0035), (0.0035, 0.0045), (0, 0.0045)],
              (0, y_rear + dy, zs + 0.0285), "rubber", axis="z", seg=12)
    # battery cap on the right side
    lathe(a, "ThermBatt", [(0, 0), (0.0115, 0), (0.0115, 0.018), (0.0125, 0.019), (0.0125, 0.03), (0.011, 0.032),
                           (0, 0.032)], (0.012 * RT, y_rear - 0.07, zs - 0.002), "gun_blued",
          axis="-x" if RT < 0 else "x", seg=12)
    for i, yr in enumerate(rings):
        lathe(a, f"Ring{i}", [(0.0147, 0), (0.0195, 0), (0.0195, 0.012), (0.0147, 0.012)],
              (0, yr + 0.006, zs), "gun_blued", seg=16, closed=True)
        a.rbox(f"RingBase{i}", (-0.009, yr - 0.0055, 0.012), (0.009, yr + 0.0055, zs - 0.017), "gun_blued",
               bev=0.002, seg=1)
        a.rbox(f"RingCap{i}", (-0.021, yr - 0.004, zs - 0.0025), (0.021, yr + 0.004, zs + 0.0025), "gun_blued",
               bev=0.0015, seg=1)


# ------------------------------------------------------------------ bolt-action rifle
def lerp_table(tab, x):
    if x <= tab[0][0]:
        return tab[0][1]
    for (x0, y0), (x1, y1) in zip(tab, tab[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return tab[-1][1]


def bolt_rifle(a, stock, metal, barrel=0.56, sights="iron", tip=None, brake=False, bipod=False):
    """Sporter bolt action. Bore on z = 0, receiver from y = -0.02 to 0.20, butt at y = 0.49."""
    fore = -0.252 if tip is None else -0.226
    pts = [(fore + 0.007, -0.004, "c"), (fore, -0.022), (fore + 0.009, -0.043),
           (-0.20, -0.048), (-0.10, -0.053), (0.0, -0.056), (0.10, -0.057),
           (0.19, -0.060), (0.205, -0.09), (0.215, -0.115),
           (0.226, -0.126, "c"), (0.258, -0.124, "c"),
           (0.262, -0.105), (0.28, -0.082), (0.34, -0.088), (0.42, -0.108),
           (0.488, -0.128, "c"), (0.493, 0.038, "c"),
           (0.44, 0.034), (0.36, 0.026), (0.29, 0.022), (0.265, 0.018), (0.245, 0.006), (0.215, -0.004, "c")]
    hw = [(-0.25, 0.017), (-0.15, 0.0195), (0.10, 0.0205), (0.19, 0.0205), (0.24, 0.016), (0.30, 0.0165),
          (0.49, 0.021)]

    def sx(y, z):
        h = lerp_table(hw, y) * (0.80 + 0.20 * min(1.0, max(0.0, (z + 0.13) / 0.13)))
        return (-h, h)

    slab(a, "Stock", pts, stock, xfn=sx, bev=0.006, seg=2, per=2)
    a.rbox("ButtPad", (-0.0205, 0.4865, -0.1295), (0.0205, 0.511, 0.0395), "rubber", bev=0.005, seg=2)
    if tip:
        slab(a, "ForendTip", [(fore + 0.012, -0.004, "c"), (fore - 0.020, -0.004), (fore - 0.028, -0.021),
                              (fore - 0.020, -0.041), (fore + 0.012, -0.0465, "c")], tip, xfn=sx, bev=0.005, seg=1, per=2)
        slab(a, "GripCap", [(0.222, -0.117, "c"), (0.261, -0.115, "c"), (0.260, -0.126), (0.243, -0.1305),
                            (0.226, -0.128)], tip, xfn=sx, bev=0.003, seg=1, per=2)

    ym = -0.02 - barrel
    lathe(a, "Receiver", [(0, 0), (0.0165, 0), (0.0172, 0.004), (0.0172, 0.2), (0.0165, 0.22), (0, 0.22)],
          (0, 0.20, 0), metal, seg=24)
    lathe(a, "Shroud", [(0, 0), (0.0128, 0), (0.0128, -0.022), (0.011, -0.032), (0.0085, -0.037), (0, -0.038)],
          (0, 0.20, 0), metal, seg=20)
    lathe(a, "BoltBody", [(0, 0), (0.0095, 0), (0.0095, 0.05), (0, 0.05)], (0, 0.215, 0.0),
          "steel" if metal != "steel_dk" else "steel_dk", seg=16)
    a.tube("Barrel", (0, -0.01, 0), (0, ym, 0), 0.0145, 0.0085, metal, seg=20)
    lathe(a, "Collar", [(0, 0), (0.0172, 0), (0.0172, 0.004), (0.0150, 0.010), (0, 0.010)], (0, -0.02, 0), metal,
          seg=24)
    # bolt handle on the right, swept down and back, round knob
    a.sweep("BoltHandle", [(0.008 * RT, 0.170, 0.004), (0.030 * RT, 0.173, -0.006), (0.046 * RT, 0.179, -0.026)],
            0.0042, metal, res=4)
    sphere(a, "BoltKnob", (0.048 * RT, 0.180, -0.031), 0.0095 if not tip else 0.0105, metal)
    # bottom metal: floorplate, trigger guard, trigger
    a.rbox("Floorplate", (-0.0125, -0.015, -0.0615), (0.0125, 0.095, -0.0525), "gun_blued", bev=0.003, seg=2)
    a.sweep("TriggerGuard", [(0, 0.095, -0.054), (0, 0.105, -0.079), (0, 0.140, -0.089), (0, 0.176, -0.080),
                             (0, 0.189, -0.056)], 0.0042, "gun_blued", res=4)
    a.sweep("Trigger", [(0, 0.134, -0.052), (0, 0.138, -0.068), (0, 0.132, -0.079)], 0.0034, "gun_blued", res=3)
    # sling swivel studs and loops
    for i, (y, z) in enumerate(((-0.19, -0.049), (0.42, -0.107))):
        a.tube(f"SwivelStud{i}", (0, y, z + 0.004), (0, y, z - 0.008), 0.0035, 0.0035, "gun_blued", seg=8)
        torus(a, f"Swivel{i}", (0, y, z - 0.008 - 0.009), 0.0095, 0.0018, "gun_blued", axis="x")

    def r_at(y):
        return 0.0145 + (0.0085 - 0.0145) * (-0.01 - y) / (-0.01 - ym)

    if sights == "iron":
        a.rbox("FrontRamp", (-0.0055, ym + 0.006, r_at(ym) - 0.003), (0.0055, ym + 0.038, r_at(ym) + 0.004), metal,
               bev=0.002, seg=1, taper=(0.85, 0.7))
        a.rbox("FrontBlade", (-0.0013, ym + 0.012, r_at(ym) + 0.003), (0.0013, ym + 0.021, r_at(ym) + 0.014), metal,
               bev=0.0005, seg=1)
        sphere(a, "FrontBead", (0, ym + 0.0125, r_at(ym) + 0.0135), 0.0021, "orange", seg=8)
        yr = -0.33
        a.rbox("RearBase", (-0.0055, yr - 0.008, r_at(yr) - 0.003), (0.0055, yr + 0.008, r_at(yr) + 0.004), metal,
               bev=0.002, seg=1)
        for sgn in (-1, 1):
            a.rbox(f"RearLeaf{sgn}", (min(sgn * 0.0016, sgn * 0.0075), yr - 0.0015, r_at(yr) + 0.003),
                   (max(sgn * 0.0016, sgn * 0.0075), yr + 0.0015, r_at(yr) + 0.016), metal, bev=0.0006, seg=1)
    if brake:
        prof = [(0, 0), (0.0105, 0), (0.0112, 0.002), (0.0112, 0.012)]
        for t in (0.014, 0.026):
            prof += [(0.0092, t + 0.001), (0.0092, t + 0.006), (0.0112, t + 0.007)]
        prof += [(0.0112, 0.050), (0.0102, 0.052), (0.004, 0.052), (0.004, 0.047), (0, 0.047)]
        lathe(a, "Brake", prof, (0, ym + 0.004, 0), metal, seg=12)
    if bipod:
        a.rbox("BipodBody", (-0.016, -0.215, -0.066), (0.016, -0.185, -0.044), "gun_blued", bev=0.004, seg=2)
        for sgn in (-1, 1):
            a.tube(f"BipodLeg{sgn}", (sgn * 0.010, -0.19, -0.060), (sgn * 0.010, -0.40, -0.060), 0.0055, 0.0055,
                   "gun_blued", seg=10)
            a.tube(f"BipodLower{sgn}", (sgn * 0.010, -0.33, -0.060), (sgn * 0.010, -0.43, -0.060), 0.0042, 0.0042,
                   "steel_dk", seg=10)
            sphere(a, f"BipodFoot{sgn}", (sgn * 0.010, -0.432, -0.060), 0.0075, "rubber", seg=10)


# ------------------------------------------------------------------ pump shotgun
def pump_shotgun(a):
    def rx(y, z):
        h = 0.0165 * (1 - 0.45 * max(0.0, (z - 0.004) / 0.018) ** 2)
        return (-h, h)

    slab(a, "Receiver", [(0.0, 0.022, "c"), (0.0, -0.040, "c"), (0.205, -0.040, "c"), (0.214, -0.034, "c"),
                         (0.214, 0.010, "c"), (0.192, 0.022, "c")], "gun_blued", xfn=rx, bev=0.004, seg=2)
    a.rbox("EjectPort", (min(0.0150 * RT, 0.0169 * RT), 0.055, -0.010), (max(0.0150 * RT, 0.0169 * RT), 0.135, 0.008), "black", bev=0.0004, seg=1)
    a.rbox("Safety", (-0.004, 0.196, 0.019), (0.004, 0.212, 0.0255), "black", bev=0.0015, seg=1)
    a.tube("Barrel", (0, 0.004, 0), (0, -0.70, 0), 0.0108, 0.0105, "gun_blued", seg=20)
    lathe(a, "BarrelShank", [(0, 0), (0.0142, 0), (0.0142, 0.034), (0.0118, 0.042), (0, 0.042)], (0, 0.002, 0),
          "gun_blued", seg=20)
    a.rbox("Rib", (-0.0042, -0.695, 0.0122), (0.0042, -0.030, 0.0148), "gun_blued", bev=0.0012, seg=1)
    for i in range(12):
        y = -0.06 - i * 0.055
        a.rbox(f"RibPost{i}", (-0.0018, y - 0.004, 0.009), (0.0018, y + 0.004, 0.0128), "gun_blued", bev=0.0006)
    sphere(a, "Bead", (0, -0.688, 0.0168), 0.0022, "brass", seg=8)
    zm = -0.025
    a.tube("MagTube", (0, 0.004, zm), (0, -0.52, zm), 0.0112, 0.0112, "gun_blued", seg=18)
    lathe(a, "MagCap", [(0, 0), (0.0125, 0), (0.0128, 0.003), (0.0128, 0.026), (0.010, 0.034), (0, 0.035)],
          (0, -0.522, zm), "gun_blued", seg=18)
    a.rbox("BarrelLug", (-0.0085, -0.528, zm), (0.0085, -0.508, 0.002), "gun_blued", bev=0.003, seg=1)
    lathe(a, "LugRing", [(0.0105, 0), (0.0138, 0), (0.0138, 0.020), (0.0105, 0.020)], (0, -0.508, zm),
          "gun_blued", seg=18, closed=True)
    # pump: grooved walnut forend riding the magazine tube, oval section (separate: it slides)
    prof = [(0.0112, 0), (0.0175, 0), (0.0205, 0.008), (0.0215, 0.025)]
    for i in range(7):
        t = 0.045 + i * 0.019
        prof += [(0.0215, t), (0.0195, t + 0.004), (0.0195, t + 0.009), (0.0215, t + 0.013)]
    prof += [(0.0215, 0.19), (0.0205, 0.205), (0.0175, 0.215), (0.0112, 0.215)]
    p = lathe(a, "Pump", prof, (0, -0.095, zm), "walnut", seg=16, closed=True, keep=True)
    p.scale = (1.0, 0.86, 1.0)
    for sgn in (-1, 1):
        a.rbox(f"ActionBar{sgn}", (sgn * 0.0098 - 0.0012, -0.11, zm + 0.004), (sgn * 0.0098 + 0.0012, 0.02, zm + 0.010),
               "steel_dk", bev=0.0005)
    # trigger group
    a.rbox("TriggerPlate", (-0.0125, 0.098, -0.047), (0.0125, 0.205, -0.036), "black", bev=0.003, seg=2)
    a.sweep("TriggerGuard", [(0, 0.103, -0.045), (0, 0.112, -0.072), (0, 0.145, -0.082), (0, 0.180, -0.073),
                             (0, 0.195, -0.045)], 0.0044, "black", res=4)
    a.sweep("Trigger", [(0, 0.140, -0.044), (0, 0.144, -0.060), (0, 0.138, -0.071)], 0.0034, "black", res=3)
    # walnut stock
    pts = [(0.209, 0.019, "c"), (0.209, -0.038, "c"), (0.222, -0.060), (0.236, -0.095), (0.246, -0.118, "c"),
           (0.278, -0.118, "c"), (0.282, -0.098), (0.300, -0.075), (0.37, -0.085), (0.45, -0.110),
           (0.497, -0.126, "c"), (0.502, 0.029, "c"), (0.42, 0.028), (0.33, 0.025), (0.26, 0.022)]
    hw = [(0.21, 0.0165), (0.24, 0.0155), (0.30, 0.016), (0.50, 0.0205)]

    def sx(y, z):
        h = lerp_table(hw, y) * (0.82 + 0.18 * min(1.0, max(0.0, (z + 0.13) / 0.13)))
        return (-h, h)

    slab(a, "Stock", pts, "walnut", xfn=sx, bev=0.006, seg=2, per=2)
    a.rbox("ButtPad", (-0.0205, 0.4945, -0.1275), (0.0205, 0.520, 0.0305), "rubber", bev=0.005, seg=2)
    a.tube("SwivelStud", (0, 0.43, -0.098), (0, 0.43, -0.114), 0.0035, 0.0035, "gun_blued", seg=8)
    torus(a, "Swivel", (0, 0.43, -0.1225), 0.0095, 0.0018, "gun_blued", axis="x")


# ------------------------------------------------------------------ compound bow
def bow(a):
    yf = lambda z: -0.045 + 0.022 * (z / 0.30) ** 2  # riser front edge  # noqa: E731
    D = 0.036
    full, win = (-0.011, 0.011), (-0.011, -0.005)

    def block(role, z0, z1, f0=0.0, f1=D, xr=full, n=6):
        zs = [z0 + (z1 - z0) * i / (n - 1) for i in range(n)]
        pts = [(yf(z) + f0, z) for z in zs] + [(yf(z) + f1, z) for z in reversed(zs)]
        slab(a, role, pts, "blk_metal", xr=xr, bev=0.0025, seg=1, per=1)

    block("RiserLow", -0.13, 0.022)
    block("RiserWindow", 0.02, 0.132, xr=win)
    block("RiserEndTop", 0.265, 0.31, n=3)
    block("RiserEndBot", -0.31, -0.265, n=3)
    for s, (z0, z1) in (("Top", (0.128, 0.27)), ("Bot", (-0.27, -0.128))):
        block(f"Front{s}", z0, z1, 0.0, 0.010)
        block(f"Rear{s}", z0, z1, D - 0.010, D)
        za, zb = (z0 + 0.008, z1 - 0.008)
        for i, (p, q) in enumerate(((za, zb), (zb, za))):
            pts = [(yf(p) + 0.006, p - 0.009, "c"), (yf(p) + 0.006, p + 0.009, "c"),
                   (yf(q) + D - 0.006, q + 0.009, "c"), (yf(q) + D - 0.006, q - 0.009, "c")]
            slab(a, f"Brace{s}{i}", pts, "blk_metal", xr=(-0.008, 0.008), bev=0.002, seg=1)
    # rubber grip on the back of the riser
    def gx(y, z):
        h = 0.0135 * (1 - 0.4 * max(0.0, y / 0.026) ** 2)
        return (-h, h)

    slab(a, "Grip", [(-0.016, -0.112, "c"), (0.010, -0.099), (0.024, -0.070), (0.024, -0.034), (0.017, -0.005),
                     (0.006, 0.015), (-0.006, 0.027, "c")], "black", xfn=gx, bev=0.004, seg=2, per=3)
    # limbs, pockets, cams, axles (top and bottom mirrored)
    yc, zc = 0.135, 0.40
    for s, sg in (("Top", 1), ("Bot", -1)):
        root, tip = Vector((-0.012, 0.29)), Vector((yc + 0.012, zc + 0.006))
        d = (tip - root).normalized()
        nrm = Vector((-d.y, d.x))
        L = (tip - root).length
        top, bot = [], []
        for i in range(7):
            t = i / 6
            c = root + d * (L * t) + nrm * (0.008 * math.sin(math.pi * t))
            h = 0.0095 - 0.0045 * t
            top.append(c + nrm * h)
            bot.append(c - nrm * h)
        lp = [(p.x, p.y * sg) for p in top] + [(p.x, p.y * sg) for p in reversed(bot)]
        lp = [p + ("c",) if i in (0, 6, 7, 13) else p for i, p in enumerate(lp)]
        for side in (-1, 1):
            slab(a, f"Limb{s}{side}", lp, "poly_olive", xr=(side * 0.0055, side * 0.0155) if side > 0
                 else (-0.0155, -0.0055), bev=0.0025, seg=1, per=1)
        q0, q1 = root - d * 0.012, root + d * 0.045
        pk = [q0 + nrm * 0.0145, q1 + nrm * 0.0135, q1 - nrm * 0.0135, q0 - nrm * 0.0145]
        slab(a, f"Pocket{s}", [(p.x, p.y * sg, "c") for p in pk], "blk_metal", xr=(-0.0185, 0.0185),
             bev=0.003, seg=2)
        cam = [(yc + (0.033 + 0.0055 * math.cos(th)) * math.cos(th),
                sg * zc + (0.033 + 0.0055 * math.cos(th)) * math.sin(th)) for th in
               [math.tau * i / 20 for i in range(20)]]
        slab(a, f"Cam{s}", cam, "steel_dk", xr=(-0.006, 0.006), bev=0.0015, seg=1, per=1)
        lathe(a, f"CamHub{s}", [(0, 0), (0.012, 0), (0.012, 0.016), (0, 0.016)], (-0.008, yc, sg * zc),
              "blk_metal", axis="x", seg=16)
        a.tube(f"Axle{s}", (-0.019, yc, sg * zc), (0.019, yc, sg * zc), 0.004, 0.004, "steel", seg=10)
    ys = yc + 0.0375
    a.tube("String", (0, ys, zc), (0, ys, -zc), 0.0017, 0.0017, "black", seg=8)
    torus(a, "Peep", (0, ys, 0.13), 0.0055, 0.0022, "black", axis="-y", seg=8, rseg=4)
    torus(a, "DLoop", (0, ys + 0.008, 0.028), 0.008, 0.0018, "orange", axis="x", seg=8, rseg=4)
    # cable guard (right side) and cables running through its slide
    a.tube("CableRod", (-0.008, yf(0.08) + D - 0.006, 0.08), (-0.028, 0.10, 0.08), 0.0042, 0.0042, "blk_metal",
           seg=10)
    a.rbox("CableSlide", (-0.036, 0.090, 0.072), (-0.022, 0.110, 0.090), "black", bev=0.002)
    for i, (x, z) in enumerate(((-0.027, 0.084), (-0.031, 0.078))):
        a.sweep(f"Cable{i}", [(-0.002, yc - 0.022, zc - 0.004), (x, 0.10, z), (-0.002, yc - 0.022, -zc + 0.004)],
                0.0018, "black", res=5)
    # drop-away rest on the shelf
    a.rbox("RestBody", (-0.006, -0.042, 0.021), (0.013, -0.020, 0.034), "black", bev=0.002)
    a.rbox("RestArm", (-0.0018, -0.034, 0.033), (0.0018, -0.026, 0.045), "steel_dk", bev=0.0006)
    # pin sight on the left of the upper riser
    ysg = -0.105
    a.rbox("SightBar", (0.009, ysg - 0.004, 0.140), (0.017, yf(0.146) + 0.008, 0.153), "blk_metal", bev=0.002)
    a.rbox("SightPost", (0.012, ysg - 0.007, 0.104), (0.030, ysg + 0.007, 0.153), "blk_metal", bev=0.002)
    torus(a, "SightRing", (0, ysg, 0.11), 0.024, 0.0042, "blk_metal", axis="-y", seg=16, rseg=6)
    for i, z in enumerate((0.118, 0.110, 0.102)):
        a.tube(f"Pin{i}", (0.023, ysg, z), (0.002, ysg, z), 0.0011, 0.0011, "steel", seg=6)
        sphere(a, f"PinTip{i}", (0.0015, ysg, z), 0.0019, "orange", seg=8)
    # stabilizer
    a.tube("Stab", (0, yf(-0.10) + 0.005, -0.10), (0, -0.30, -0.10), 0.0095, 0.0095, "blk_metal", seg=14)
    lathe(a, "StabDamp", [(0, 0), (0.012, 0), (0.0145, 0.006), (0.0145, 0.026), (0.012, 0.032), (0, 0.032)],
          (0, -0.298, -0.10), "rubber", seg=16)


# ------------------------------------------------------------------ crossbow
def crossbow(a):
    zc = 0.018
    a.rbox("Rail", (-0.016, -0.372, -0.014), (0.016, 0.040, 0.010), "blk_metal", bev=0.003, seg=2)
    for sgn in (-1, 1):
        a.rbox(f"Ridge{sgn}", (min(sgn * 0.0055, sgn * 0.016), -0.372, 0.008), (max(sgn * 0.0055, sgn * 0.016),
               0.0, 0.0138), "blk_metal", bev=0.0015)
    pts = [(-0.025, 0.030, "c"), (-0.025, -0.030, "c"), (0.12, -0.032), (0.135, -0.06), (0.15, -0.10),
           (0.158, -0.122, "c"), (0.195, -0.122, "c"), (0.198, -0.10), (0.206, -0.075), (0.238, -0.064, "c"),
           (0.246, 0.040, "c"), (0.22, 0.035), (0.18, 0.030, "c")]

    def sx(y, z):
        h = (0.022 if y < 0.21 else 0.020) * (0.85 + 0.15 * min(1.0, max(0.0, (z + 0.12) / 0.12)))
        return (-h, h)

    slab(a, "Stock", pts, "poly_olive", xfn=sx, bev=0.005, seg=2, per=2)
    slab(a, "Comb", [(0.225, 0.012, "c"), (0.225, 0.037, "c"), (0.29, 0.047), (0.37, 0.049), (0.455, 0.046, "c"),
                     (0.455, 0.014, "c"), (0.37, 0.016)], "poly_olive", xfn=sx, bev=0.005, seg=2, per=2)
    slab(a, "ButtBar", [(0.226, -0.064, "c"), (0.228, -0.042, "c"), (0.452, -0.058, "c"), (0.452, -0.088, "c")],
         "poly_olive", xfn=sx, bev=0.005, seg=2)
    slab(a, "ButtPost", [(0.405, -0.083, "c"), (0.408, 0.040, "c"), (0.455, 0.046, "c"), (0.455, -0.089, "c")],
         "poly_olive", xfn=sx, bev=0.005, seg=2)
    a.rbox("ButtPad", (-0.020, 0.452, -0.087), (0.020, 0.468, 0.044), "rubber", bev=0.004, seg=2)
    slab(a, "Foregrip", [(-0.30, -0.012, "c"), (-0.30, -0.030), (-0.27, -0.048), (-0.12, -0.051), (-0.05, -0.046),
                         (-0.024, -0.031, "c"), (-0.024, -0.012, "c")], "poly_olive", xr=(-0.020, 0.020),
         bev=0.005, seg=2, per=2)
    a.rbox("FingerGuard", (-0.046, -0.137, -0.034), (0.046, -0.117, -0.002), "poly_olive", bev=0.005, seg=2)
    a.sweep("TriggerGuard", [(0, 0.085, -0.028), (0, 0.095, -0.060), (0, 0.125, -0.070), (0, 0.150, -0.057),
                             (0, 0.150, -0.035)], 0.0045, "black", res=4)
    a.sweep("Trigger", [(0, 0.110, -0.028), (0, 0.114, -0.046), (0, 0.108, -0.057)], 0.0035, "black", res=3)
    a.rbox("Safety", (-0.005, 0.150, 0.029), (0.005, 0.168, 0.036), "black", bev=0.0015)
    # riser, stirrup, limbs, cams
    slab(a, "Riser", [(-0.085, -0.383, "c"), (-0.058, -0.410, "c"), (0.058, -0.410, "c"), (0.085, -0.383, "c"),
                      (0.060, -0.353, "c"), (-0.060, -0.353, "c")], "blk_metal", xr=(zc - 0.03, zc + 0.03),
         bev=0.004, seg=2, plane="xy")
    a.sweep("Stirrup", [(-0.040, -0.398, zc - 0.01), (-0.058, -0.455, zc - 0.014), (0, -0.505, zc - 0.016),
                        (0.058, -0.455, zc - 0.014), (0.040, -0.398, zc - 0.01)], 0.0065, "black", res=4)
    yc = -0.335
    for sgn in (-1, 1):
        root, tip = Vector((sgn * 0.062, -0.383)), Vector((sgn * 0.226, yc - 0.004))
        d = (tip - root).normalized()
        nrm = Vector((-d.y, d.x))
        L = (tip - root).length
        top, bot = [], []
        for i in range(6):
            t = i / 5
            c = root + d * (L * t) - nrm * (sgn * 0.007 * math.sin(math.pi * t))
            h = 0.011 - 0.005 * t
            top.append(c + nrm * h)
            bot.append(c - nrm * h)
        lp = [tuple(p) for p in top] + [tuple(p) for p in reversed(bot)]
        lp = [p + ("c",) if i in (0, 5, 6, 11) else p for i, p in enumerate(lp)]
        for k, wr in enumerate(((zc + 0.0062, zc + 0.0152), (zc - 0.0152, zc - 0.0062))):
            slab(a, f"Limb{sgn}{k}", lp, "black", xr=wr, bev=0.0022, seg=1, plane="xy", per=1)
        cx = sgn * 0.215
        cam = [(cx + (0.026 + 0.005 * math.sin(th)) * math.cos(th), yc + (0.026 + 0.005 * math.sin(th)) * math.sin(th))
               for th in [math.tau * i / 18 for i in range(18)]]
        slab(a, f"Cam{sgn}", cam, "steel_dk", xr=(zc - 0.0058, zc + 0.0058), bev=0.0015, seg=1, plane="xy", per=1)
        a.tube(f"Axle{sgn}", (cx, yc, zc - 0.019), (cx, yc, zc + 0.019), 0.0038, 0.0038, "steel", seg=10)
    ys = yc + 0.0302
    a.tube("String", (-0.215, ys, zc), (0.215, ys, zc), 0.0018, 0.0018, "black", seg=8)
    for k, dz in enumerate((-0.0035, 0.0035)):
        a.tube(f"Cable{k}", (-0.212, yc - 0.012, zc + dz), (0.212, -0.372, zc - dz), 0.0016, 0.0016, "black", seg=8)
    scope(a, 0.20, 0.068, L=0.27, tb=0.0127, o=0.020, e=0.019, rings=(0.100, 0.028), ring_z0=0.026)


# ------------------------------------------------------------------ build
lib = Library("gen_weapons", root=MISC)

with lib.asset("HuntingRifleA", category="Weapons", collision="Box") as a:
    bolt_rifle(a, "walnut", "gun_blued", barrel=0.56, sights="iron")
    held(a, (0, 0.24, -0.09), "Iron sights, no scope.")

with lib.asset("HuntingRifleScoped", category="Weapons", collision="Box") as a:
    bolt_rifle(a, "wood_dk", "steel_dk", barrel=0.61, sights=None, tip="black", brake=True)
    scope(a, 0.215, 0.052, rings=(0.080, -0.024))
    held(a, (0, 0.24, -0.09), "4-16x50 scope; stainless barrelled action with muzzle brake.")

with lib.asset("ThermalRifleA", category="Weapons", collision="Box") as a:
    bolt_rifle(a, "poly_olive", "gun_blued", barrel=0.51, sights=None, brake=True, bipod=True)
    thermal_scope(a, 0.225, 0.050, rings=(0.075, -0.025))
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
