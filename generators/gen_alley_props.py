"""Back-alley clutter for the Alleyway map (Cleaning Contracts): grease bin, trash can, AC condenser on a pad, pallet
stack, beer keg, milk crate, trash bag pile, utility pole, manhole cover.

Brief
- A working downtown service alley, seen from walking distance (3-30 studs). Style A clean realistic: painted and
  galvanised steel, grey weathered wood, all of it worn. 1 stud = 0.28 m, 1 ft = 1.5 studs, avatar ~5 studs.
- Every asset fills an exact blockout footprint: fit() scales the finished parts by the last few per cent.
- Silhouettes: GreaseBinA = squat black tub on skids under a sloped two-leaf lid; TrashCan32A = fluted drum under a
  wide domed lid with a strap handle; CondenserPadA = louvred cube with a round fan guard on a slab; PalletStackA =
  six notched pallets, a little skewed; BeerKegA = fat drum between two pierced chimes; MilkCrateA = open lattice
  cube; TrashBagPileA = slumped black sacks with pinched necks; UtilityPoleA = tall tapered pole, crossarm with
  insulators, transformer can on one side; ManholeCoverA = studded iron disc in a ring frame.
- Joins: every part sinks 0.01-0.05 into what carries it. Drips, streaks and cracks are shaped strips bedded in the
  surface.
- Kept (moving) parts: GreaseBinA_LidL / _LidR, TrashCan32A_Lid.
- Budgets: up to 4,000 tris for the condenser, pole, grease bin and bag pile; the rest <= 2,500.
Front = -Y, 1 unit = 1 stud, pivot bottom centre.
"""

import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
sys.path.insert(0, HERE)
from lib_common import Library, R, bbox, smooth_profile  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402
from gen_bath import join_parts  # noqa: E402
from gen_chairs import pipe  # noqa: E402
from gen_park_furniture import bolt, lathe_f, text  # noqa: E402
from gen_play_patio import hull, rot_to, strut, torus  # noqa: E402

PALETTE.update({
    "alp_binblk": ("333537", 0.55, 0.3, "SmoothPlastic", 0),      # worn black paint on steel
    "alp_binlid": ("464849", 0.5, 0.35, "SmoothPlastic", 0),      # sun-faded black lids
    "alp_grease": ("5C3F1D", 0.22, 0.0, "SmoothPlastic", 0),      # old fryer grease
    "alp_rust": ("5F3D2B", 0.85, 0.0, "SmoothPlastic", 0),        # rust streaks and patches
    "alp_sign_y": ("D2AE3C", 0.55, 0.0, "SmoothPlastic", 0),      # faded yellow notice plate
    "alp_ink": ("1C1C1C", 0.6, 0.0, "SmoothPlastic", 0),          # lettering
    "alp_galv": ("969C9F", 0.45, 0.7, "SmoothPlastic", 0),        # dull galvanised steel
    "alp_galv_dk": ("6B7073", 0.55, 0.6, "SmoothPlastic", 0),     # grimy galvanised steel
    "alp_acbody": ("B4B2A6", 0.55, 0.2, "SmoothPlastic", 0),      # weathered beige-grey cabinet paint
    "alp_aclouv": ("9C9B91", 0.55, 0.2, "SmoothPlastic", 0),      # louvres, a step darker
    "alp_accoil": ("26282A", 0.8, 0.0, "SmoothPlastic", 0),       # coil and fan well in shadow
    "alp_pad": ("9B978E", 0.9, 0.0, "SmoothPlastic", 0),          # old concrete pad
    "alp_copper": ("9A6040", 0.4, 0.8, "SmoothPlastic", 0),       # refrigerant line
    "alp_wood_a": ("A48C6C", 0.8, 0.0, "SmoothPlastic", 0),       # pallet boards
    "alp_wood_b": ("8C7860", 0.85, 0.0, "SmoothPlastic", 0),      # greyer boards
    "alp_wood_c": ("6E5D4A", 0.85, 0.0, "SmoothPlastic", 0),      # stringers, damp boards
    "alp_keg": ("AEB3B6", 0.35, 0.8, "SmoothPlastic", 0),         # brushed stainless
    "alp_kegband": ("35597A", 0.6, 0.0, "SmoothPlastic", 0),      # worn paint band
    "alp_crate": ("A8322B", 0.55, 0.0, "SmoothPlastic", 0),       # red milk crate
    "alp_bag": ("222326", 0.38, 0.0, "SmoothPlastic", 0),         # black trash bag
    "alp_bag_b": ("303237", 0.38, 0.0, "SmoothPlastic", 0),       # thinner, greyer bag
    "alp_tie": ("B5402F", 0.55, 0.0, "SmoothPlastic", 0),         # drawstring
    "alp_pole": ("6E6152", 0.9, 0.0, "SmoothPlastic", 0),         # weathered pole
    "alp_pole_dk": ("49392C", 0.9, 0.0, "SmoothPlastic", 0),      # creosote butt, drying cracks
    "alp_xfmr": ("8B9396", 0.5, 0.3, "SmoothPlastic", 0),         # transformer paint
    "alp_insul": ("6A3B2B", 0.25, 0.0, "SmoothPlastic", 0),       # brown glazed porcelain
    "alp_iron": ("4B4948", 0.6, 0.5, "SmoothPlastic", 0),         # cast iron cover
    "alp_iron_lt": ("6A6764", 0.5, 0.6, "SmoothPlastic", 0),      # traffic-polished high spots
    "alp_iron_dk": ("232222", 0.9, 0.0, "SmoothPlastic", 0),      # dirt in the joint
})
REFLECTANCE.update({"alp_galv": 0.06, "alp_keg": 0.14, "alp_copper": 0.06})

TAU = math.tau


# ------------------------------------------------------------------ helpers
def fit(a, w, d, h):
    """Scale the finished parts to exactly w x d x h (also stands them on z = 0). Fails if that would distort."""
    bpy.context.view_layer.update()
    lo, hi = bbox(a.parts)
    s = [t / (hi[i] - lo[i]) for i, t in enumerate((w, d, h))]
    print(f"FIT {a.name}: x{s[0]:.3f} y{s[1]:.3f} z{s[2]:.3f}")
    if any(abs(k - 1) > 0.09 for k in s):
        raise ValueError(f"{a.name}: built {tuple(round(v, 2) for v in hi - lo)}, wanted {(w, d, h)}")
    c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    m = Matrix.Diagonal((*s, 1)) @ Matrix.Translation(-c)
    for ob in a.parts:
        ob.data.transform(m @ ob.matrix_world)
        ob.matrix_world = Matrix.Identity(4)


def loft(a, role, loops, swatch, cap0=True, cap1=True, sharp=35, keep=False):
    """Closed loops with equal point counts, skinned in order."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in lp] for lp in loops]
    n = len(vs[0])
    for A, B in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], A[j], B[j], B[i]))
    if cap0:
        bm.faces.new(vs[0][::-1])
    if cap1:
        bm.faces.new(vs[-1])
    return a._finish(role, bm, swatch, sharp=sharp, keep=keep)


def streak(a, role, path, n, d, swatch, k=4):
    """Raised strip on a surface (drip, rust run, crack): path = [(point, width)], n = surface normal,
    d = how far it stands out. Half-round section, bedded 0.02 in the surface."""
    n = Vector(n).normalized()
    pts = [Vector(p) for p, _w in path]
    wmax = max(w for _p, w in path)
    loops = []
    for i, (p, (_q, w)) in enumerate(zip(pts, path)):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = t.cross(n).normalized()
        dd = d * (0.45 + 0.55 * w / wmax)
        loops.append([p - n * 0.02 + u * (w / 2) * math.cos(math.pi * j / k)
                      + n * (dd + 0.02) * math.sin(math.pi * j / k) for j in range(k + 1)])
    return loft(a, role, loops, swatch, sharp=60)


def drip(a, role, x, y, z, length, w, swatch="alp_grease", d=0.05):
    """A run down a front (-Y) face: wide where it leaves the rim, thin neck, fat bead at the end."""
    prof = [(0, 1.0), (0.1, 0.62), (0.3, 0.4), (0.7, 0.34), (0.86, 0.5), (0.95, 0.46), (1.0, 0.16)]
    return streak(a, role, [((x, y, z - t * length), w * f) for t, f in prof], (0, -1, 0), d, swatch)


def rust_patch(a, role, at, u0, u1, z0, height, seed, n=9, d=0.012):
    """Low, ragged rust edge creeping up from a seam: at(u, z, out) gives surface points; u0..u1 along the seam."""
    rng = random.Random(seed)
    bm = bmesh.new()
    cols = []
    for i in range(n + 1):
        f = i / n
        z = z0 + height * (0.12 + min(1, 4 * f * (1 - f)) * rng.uniform(0.25, 1.0))
        u = u0 + (u1 - u0) * f
        cols.append([bm.verts.new(at(u, zz, o)) for zz, o in ((z0, d), (z, d), (z + 0.01, -0.02))])
    for A, B in zip(cols, cols[1:]):
        for j in range(2):
            bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
    out = Vector(at((u0 + u1) / 2, z0, 1)) - Vector(at((u0 + u1) / 2, z0, 0))
    for f in bm.faces:   # open sheet: wind it outward by hand
        f.normal_update()
        if f.normal.dot(out) < 0 and abs(f.normal.dot(out)) > 1e-4:
            f.normal_flip()
    return a._finish(role, bm, "alp_rust", recalc=False)


def extrude_x(a, role, yz, x0, x1, swatch):
    return loft(a, role, [[(x, y, z) for y, z in yz] for x in (x0, x1)], swatch)


# ------------------------------------------------------------------ GreaseBinA
def grease_bin(lib, name="GreaseBinA"):
    with lib.asset(name, category="Bins", collision="Hull") as a:
        B, LD = "alp_binblk", "alp_binlid"
        hx, yf, yb, zf, zb = 2.72, -1.68, 1.7, 3.55, 4.65
        for s in (-1, 1):   # channel skids
            a.rbox(f"Skid{s}", (s * 1.95 - 0.2, -1.55, 0.0), (s * 1.95 + 0.2, 1.65, 0.5), B, bev=0.05)
        prof = [(-1.25, 0.45), (yf, 1.15), (yf, zf), (yb, zb), (yb, 0.45)]
        hull(a, "Tub", [(x, y, z) for x in (-hx, hx) for y, z in prof], B, bev=0.06, seg=2)
        ang = math.atan2(zb - zf, yb - yf)
        L = math.hypot(zb - zf, yb - yf)

        def sp(x, s, n):   # point in the sloped top plane: s up the slope, n off it
            return Vector((x, yf + s * math.cos(ang) - n * math.sin(ang), zf + s * math.sin(ang) + n * math.cos(ang)))

        def sbox(role, x0, x1, s0, s1, n0, n1, sw, bev=0.03, keep=False):
            c = sp((x0 + x1) / 2, (s0 + s1) / 2, (n0 + n1) / 2)
            h = Vector(((x1 - x0) / 2, (s1 - s0) / 2, (n1 - n0) / 2))
            return a.rbox(role, c - h, c + h, sw, bev=bev, rot=(ang, 0, 0), keep=keep)

        # angle-iron rim, old grease inside it (seen when a lid is lifted)
        sbox("RimF", -hx - 0.09, hx + 0.09, -0.1, 0.14, -0.14, 0.12, B)
        sbox("RimB", -hx - 0.09, hx + 0.09, L - 0.14, L + 0.06, -0.14, 0.12, B)
        for s in (-1, 1):
            xa, xb = sorted((s * (hx - 0.14), s * (hx + 0.09)))
            sbox(f"RimS{s}", xa, xb, -0.05, L, -0.14, 0.12, B)
        sbox("GreaseTop", -hx + 0.1, hx - 0.1, 0.1, L - 0.1, -0.05, 0.03, "alp_grease", bev=0)
        # two lid leaves, hinged at the back
        for s, tag in ((-1, "LidL"), (1, "LidR")):
            x0, x1 = sorted((s * 0.03, s * (hx + 0.13)))
            xc = (x0 + x1) / 2
            g = [sbox(tag, x0, x1, -0.2, L - 0.02, 0.1, 0.22, LD, bev=0.04, keep=True)]
            for k, dx in enumerate((-0.95, 0.0, 0.95)):   # pressed stiffening ribs
                g.append(sbox(f"{tag}Rib{k}", xc + dx - 0.12, xc + dx + 0.12, 0.45, L - 0.4, 0.2, 0.28, LD, bev=0.05,
                              keep=True))
            g.append(sbox(f"{tag}Lip", x0, x1, -0.24, -0.15, -0.06, 0.2, LD, keep=True))
            g.append(pipe(a, f"{tag}Pull", [sp(xc - 0.4, 0.12, 0.2), sp(xc - 0.4, 0.12, 0.42),
                                            sp(xc + 0.4, 0.12, 0.42), sp(xc + 0.4, 0.12, 0.2)], 0.045, LD,
                          fillet=0.12, seg=6, arc=2, keep=True))
            for k, dx in enumerate((-0.9, 0.9)):
                p = sp(xc + dx, L + 0.03, 0.2)
                g.append(a.tube(f"{tag}Knuckle{k}", p - Vector((0.22, 0, 0)), p + Vector((0.22, 0, 0)), 0.1, 0.1, LD,
                                seg=8, keep=True))
            join_parts(a, g)
        p = sp(0, L + 0.03, 0.2)
        a.tube("HingePin", (-2.35, p.y, p.z), (2.35, p.y, p.z), 0.05, 0.05, "alp_galv_dk", seg=6)
        for k, x in enumerate((-2.3, 0.0, 2.3)):   # hinge lugs / lid stops standing off the back rim
            hull(a, f"Lug{k}", [(x + dx, y, z) for dx in (-0.1, 0.1)
                                for y, z in ((1.62, 4.4), (1.86, 4.4), (1.88, 5.2), (1.74, 5.2), (1.62, 4.8))], B,
                 bev=0.02, seg=1)
        # pressed ribs on the front and sides
        for k, x in enumerate((-2.45, -1.45, 1.45, 2.45)):
            a.rbox(f"RibF{k}", (x - 0.1, yf - 0.09, 1.2), (x + 0.1, yf + 0.05, 3.5), B, bev=0.04)
        for s in (-1, 1):
            for k, y in enumerate((-1.05, 1.15)):
                x0, x1 = sorted((s * (hx - 0.05), s * (hx + 0.09)))
                a.rbox(f"RibS{s}{k}", (x0, y - 0.1, 0.6), (x1, y + 0.1, 3.6), B, bev=0.04)
            # fork pocket: a square tube the collection truck lifts by, dark mouth at each end
            x0, x1 = sorted((s * (hx - 0.05), s * 3.0))
            a.rbox(f"Pocket{s}", (x0, -1.35, 2.1), (x1, 1.45, 2.75), B, bev=0.04)
            xa, xb = sorted((s * (hx + 0.03), s * 2.94))
            for y in (-1.35, 1.45):
                a.rbox(f"Mouth{s}{y}", (xa, y - 0.012, 2.18), (xb, y + 0.012, 2.67), "black")
        # notice plate
        a.rbox("Plate", (-1.15, yf - 0.05, 2.0), (1.15, yf + 0.03, 2.95), "alp_sign_y", bev=0.02)
        text(a, "Txt1", "GREASE ONLY", (0, yf - 0.05, 2.65), 0.27, "alp_ink", depth=0.012, max_w=2.0)
        text(a, "Txt2", "NO TRASH", (0, yf - 0.05, 2.27), 0.22, "alp_ink", depth=0.012, max_w=2.0)
        # drain valve low on the front
        a.tube("Drain", (0, -1.35, 0.95), (0, -1.72, 0.85), 0.13, 0.13, "alp_galv_dk", seg=10)
        a.tube("DrainCap", (0, -1.68, 0.86), (0, -1.8, 0.83), 0.18, 0.18, "alp_galv_dk", seg=6)
        # grease runs from under the front rim
        for k, (x, ln, w) in enumerate(((-2.1, 1.5, 0.3), (-1.83, 0.75, 0.22), (-1.2, 0.5, 0.24), (0.55, 0.45, 0.2),
                                        (0.85, 0.36, 0.26), (1.75, 1.95, 0.32), (2.02, 1.05, 0.24), (2.25, 0.5, 0.16))):
            drip(a, f"Drip{k}", x, yf, 3.5, ln, w)
        # rust bleeding from the bottom seam and the skids
        for k, (x0, x1, ht) in enumerate(((-2.3, -1.6, 0.3), (-1.0, 0.1, 0.16), (0.9, 1.3, 0.22), (1.6, 2.6, 0.26))):
            rust_patch(a, f"Rust{k}", lambda u, z, o: (u, yf - o, z), x0, x1, 1.2, ht, k + 3)
        for k, x in enumerate((-1.5, 1.5)):   # back stiffeners
            a.rbox(f"RibB{k}", (x - 0.12, yb - 0.05, 0.6), (x + 0.12, yb + 0.07, 4.4), B, bev=0.04)
        fit(a, 6, 3.75, 5.25)
        a.rec["notes"] = (
            "Restaurant grease (rendering) bin 6 x 3.75 x 5.25: black steel tub on skids, fork pockets on both sides, "
            "GREASE ONLY plate, drain valve, grease runs down the front. Lids = GreaseBinA_LidL / _LidR (kept), hinged "
            "along X at the back (y +1.6, z 4.9 above the pivot); old grease shows underneath. Hull collision.")


# ------------------------------------------------------------------ TrashCan32A
def dent(ob, centre, radius, depth, direction):
    c, dv = Vector(centre), Vector(direction).normalized()
    for v in ob.data.vertices:
        q = (v.co - c).length / radius
        if q < 1:
            v.co += dv * depth * (1 - q * q) ** 2


def trash_can(lib, name="TrashCan32A"):
    with lib.asset(name, category="Bins", collision="Hull") as a:
        G = "alp_galv"
        body = lathe_f(a, "Body", [(0, 0.1, 0), (1.0, 0.1, 0), (1.03, 0.5, 0), (1.05, 0.62, 1), (1.1, 1.6, 1),
                                   (1.15, 2.6, 1), (1.18, 3.3, 1), (1.19, 3.44, 0), (1.21, 3.87, 0), (0, 3.87, 0)], G,
                       seg=56, flutes=14, depth=0.07)
        dent(body, (0.75, -0.95, 1.7), 0.75, 0.13, (-0.6, 0.8, 0))
        a.lathe("Foot", [(0.95, 0), (1.05, 0), (1.09, 0.05), (1.08, 0.2), (1.02, 0.26)], "alp_galv_dk",
                seg=22, closed=True)
        a.lathe("Bead", [(1.15, 3.43), (1.25, 3.47), (1.25, 3.53), (1.15, 3.57)], G, seg=22, closed=True)
        for s in (-1, 1):   # drop handles on riveted ears
            for y in (-0.34, 0.34):
                x0, x1 = sorted((s * 1.05, s * 1.25))
                a.rbox(f"Ear{s}{y}", (x0, y - 0.1, 2.98), (x1, y + 0.1, 3.3), "alp_galv_dk", bev=0.03)
            pipe(a, f"Handle{s}", [(s * 1.18, -0.34, 3.14), (s * 1.35, -0.34, 2.98), (s * 1.35, 0.34, 2.98),
                                   (s * 1.18, 0.34, 3.14)], 0.05, "alp_galv_dk", fillet=0.1, seg=5, arc=1)
        # lid: deep skirt over the rim, stepped dome, strap handle; sits a touch crooked
        tilt = (R(1.6), R(-1.2), 0)
        o = (0, 0, 3.795)
        ld = [a.lathe("Lid", [(1.36, -0.2), (1.425, -0.18), (1.425, -0.02), (1.4, 0.05), (1.26, 0.08), (1.2, 0.13)]
                      + smooth_profile([(1.14, 0.2), (0.85, 0.3), (0.45, 0.37), (0, 0.39)], 1)
                      + [(0, 0.3), (1.1, 0.04), (1.36, -0.04)], G, seg=26, loc=o, rot=tilt, keep=True)]
        ld.append(pipe(a, "LidPull", [(-0.42, 0, 4.2), (-0.32, 0, 4.45), (0.32, 0, 4.45), (0.42, 0, 4.2)], 0.055, G,
                       fillet=0.12, seg=6, arc=2, keep=True))
        for s in (-1, 1):
            ld.append(a.rbox(f"LidLug{s}", (s * 0.45 - 0.13, -0.13, 4.16), (s * 0.45 + 0.13, 0.13, 4.25), G, bev=0.03,
                             keep=True))
        join_parts(a, ld)
        for k, (t0, t1, ht) in enumerate(((-2.3, -1.4, 0.22), (0.2, 0.9, 0.28), (1.9, 2.8, 0.2))):
            rust_patch(a, f"Rust{k}", lambda t, z, o: ((1.031 + o) * math.cos(t), (1.031 + o) * math.sin(t), z), t0, t1,
                       0.24, ht, k + 9)
        fit(a, 2.85, 2.85, 4.5)
        a.rec["notes"] = (
            "Old 32-gallon galvanised trash can 2.85 across x 4.5 tall: fluted body with a dent on the front right, "
            "drop handles left and right, rust at the foot. Lid = TrashCan32A_Lid (kept; lift it straight off). "
            "The can is closed under the lid. Hull collision.")


# ------------------------------------------------------------------ CondenserPadA
def condenser(lib, name="CondenserPadA"):
    with lib.asset(name, category="Yard", collision="Box") as a:
        C, LV, DK = "alp_acbody", "alp_aclouv", "alp_accoil"
        a.rbox("Pad", (-2.55, -2.55, 0.0), (2.55, 2.55, 0.42), "alp_pad", bev=0.07, seg=2)
        h = 2.05
        for x in (-1.6, 1.6):
            for y in (-1.6, 1.6):
                a.rbox(f"Foot{x}{y}", (x - 0.25, y - 0.25, 0.4), (x + 0.25, y + 0.25, 0.56), "rubber")
        a.rbox("BasePan", (-h - 0.04, -h - 0.04, 0.54), (h + 0.04, h + 0.04, 0.82), C, bev=0.04)
        a.rbox("Coil", (-1.86, -1.86, 0.78), (1.86, 1.86, 3.3), DK)
        for s in (-1, 1):   # blanks behind the top louvres, round the fan well
            a.rbox(f"BlankY{s}", (-1.8, s * 1.82 - 0.03, 3.25), (1.8, s * 1.82 + 0.03, 3.74), DK)
            a.rbox(f"BlankX{s}", (s * 1.82 - 0.03, -1.8, 3.25), (s * 1.82 + 0.03, 1.8, 3.74), DK)
        for x in (-1, 1):
            for y in (-1, 1):
                a.rbox(f"Post{x}{y}", (x * 1.9 - 0.15, y * 1.9 - 0.15, 0.78), (x * 1.9 + 0.15, y * 1.9 + 0.15, 3.76), C,
                       bev=0.04)
        # louvres on four sides; the front right is a service panel
        n, z0, dz = 14, 0.95, 0.2
        for i in range(n):
            z = z0 + i * dz
            for s in (-1, 1):
                x1 = 0.95 if s < 0 else 1.8
                a.rbox(f"LvY{s}{i}", (-1.8, s * 1.94 - 0.105, z - 0.016), (x1, s * 1.94 + 0.105, z + 0.016), LV,
                       rot=(-s * R(42), 0, 0))
                a.rbox(f"LvX{s}{i}", (s * 1.94 - 0.105, -1.8, z - 0.016), (s * 1.94 + 0.105, 1.8, z + 0.016), LV,
                       rot=(0, s * R(42), 0))
        for s in (-1, 1):   # stiffener down the middle of each louvred side
            x0, x1 = sorted((s * 1.84, s * 2.05))
            a.rbox(f"MidX{s}", (x0, -0.05, 0.8), (x1, 0.05, 3.72), C, bev=0.02)
        a.rbox("MidB", (-0.05, 1.84, 0.8), (0.05, 2.05, 3.72), C, bev=0.02)
        a.rbox("MidF", (-0.48, -2.05, 0.8), (-0.38, -1.84, 3.72), C, bev=0.02)
        a.rbox("Service", (0.9, -2.09, 0.8), (1.96, -1.84, 3.72), C, bev=0.04)
        a.rbox("ServiceLid", (1.0, -2.13, 1.95), (1.86, -2.07, 3.6), C, bev=0.02)
        for x in (1.1, 1.76):
            for z in (2.05, 3.5):
                bolt(a, f"ScrewS{x}{z}", (x, -2.13, z), (0, -1, 0), sw="steel_dk", r=0.045, h=0.03)
        a.rbox("NamePlate", (1.18, -2.145, 2.9), (1.68, -2.12, 3.2), "steel", bev=0.008)
        # refrigerant lines and conduit from the service panel down into the pad
        for k, (x, r, sw) in enumerate(((1.15, 0.1, "rubber"), (1.42, 0.055, "alp_copper"), (1.7, 0.075, "alp_galv_dk"))):
            z = (1.3, 1.45, 1.65)[k]
            a.tube(f"Valve{k}", (x, -2.05, z), (x, -2.15, z), r + 0.06, r + 0.05, "steel_dk", seg=8)
            pipe(a, f"Line{k}", [(x, -2.08, z), (x, -2.33, z), (x, -2.33, 0.36)], r, sw, fillet=0.16, seg=7, arc=3)
        # top cap: square outside running into a round fan shroud
        seg = 32

        def sq(hh, z):
            out = []
            for i in range(seg):
                c, s = math.cos(TAU * i / seg), math.sin(TAU * i / seg)
                m = max(abs(c), abs(s))
                k = 1 / m if abs(abs(c) - abs(s)) > 1e-6 else 1 / m * 0.985
                out.append((hh * c * k, hh * s * k, z))
            return out

        def ci(r, z):
            return [(r * math.cos(TAU * i / seg), r * math.sin(TAU * i / seg), z) for i in range(seg)]

        loft(a, "Cap", [sq(1.9, 3.7), sq(2.09, 3.7), sq(2.12, 3.74), sq(2.12, 3.92), sq(2.07, 3.97), ci(1.78, 3.97),
                        ci(1.75, 4.03), ci(1.68, 4.03), ci(1.64, 3.98), ci(1.64, 3.26)], C, cap0=False, cap1=False)
        a.lathe("Well", [(0, 3.25), (1.66, 3.25), (1.66, 3.36), (0, 3.36)], DK, seg=24)
        # fan
        a.lathe("Motor", [(0, 3.3), (0.36, 3.3), (0.36, 3.62), (0.28, 3.72), (0, 3.74)], "steel_dk", seg=14)
        for k in range(4):
            t0 = TAU * k / 4 + 0.35
            loops = []
            for r, w, pitch in ((0.3, 0.34, 0.6), (0.8, 0.62, 0.45), (1.3, 0.8, 0.32), (1.54, 0.66, 0.28)):
                rd = Vector((math.cos(t0), math.sin(t0), 0))
                tn = Vector((-math.sin(t0), math.cos(t0), 0)) * math.cos(pitch) + Vector((0, 0, 1)) * math.sin(pitch)
                up = rd.cross(tn).normalized() * 0.018
                c = rd * r + Vector((0, 0, 3.56))
                loops.append([c - tn * w / 2 - up, c + tn * w / 2 - up, c + tn * w / 2 + up, c - tn * w / 2 + up])
            loft(a, f"Blade{k}", loops, "alp_galv_dk")

        # wire guard, slightly domed, resting on the shroud lip

        def gz(r):
            return 4.17 - 0.14 * (r / 1.7) ** 2

        for k, r in enumerate((0.42, 0.74, 1.06, 1.38, 1.7)):
            torus(a, f"Guard{k}", (0, 0, gz(r)), (0, 0, 1), r, 0.028, "alp_galv", seg=20, sides=4)
        for k in range(8):
            t = TAU * k / 8 + 0.2
            strut(a, f"Spoke{k}", [(r * math.cos(t), r * math.sin(t), gz(r) - 0.02) for r in (0.1, 0.9, 1.74)], 0.045,
                  0.045, "alp_galv")
        a.lathe("GuardHub", [(0, 4.1), (0.24, 4.1), (0.24, 4.17), (0.16, 4.2), (0, 4.2)], "alp_galv", seg=12)
        for k, (x0, x1, ht) in enumerate(((-2.0, -1.2, 0.17), (-0.3, 0.5, 0.1))):   # rust on the base pan
            rust_patch(a, f"Rust{k}", lambda u, z, o: (u, -h - 0.04 - o, z), x0, x1, 0.585, ht, k + 21, d=0.01)
        fit(a, 5.1, 5.1, 4.2)
        a.rec["notes"] = (
            "AC condenser on a concrete pad, 5.1 square x 4.2 tall: louvres on four sides over a dark coil, service "
            "panel with refrigerant lines on the front right, fan under a wire guard on top. Box collision.")


# ------------------------------------------------------------------ PalletStackA
def pallet(a, tag, m, rng, detailed, skip=(), broken=None):
    """48 x 40 in stringer pallet, 4.7 (X) x 5.75 (Y) x 0.74, placed by matrix m. The three notched stringers run along
    Y, the deck boards across X. detailed = chamfered boards."""
    w, d = 4.7, 5.75
    obs = []
    zs, ze = 0.09, 0.65
    for k, x in enumerate((-w / 2 + 0.1, 0.0, w / 2 - 0.1)):
        yz = [(-d / 2, zs), (-1.95, zs), (-1.8, 0.27), (-0.95, 0.27), (-0.8, zs), (0.8, zs), (0.95, 0.27), (1.8, 0.27),
              (1.95, zs), (d / 2, zs), (d / 2, ze), (-d / 2, ze)]
        obs.append(extrude_x(a, f"{tag}Str{k}", yz, x - 0.095, x + 0.095, "alp_wood_c"))
    n = 7
    for i in range(n):
        if i in skip:
            continue
        bw = 0.72 if i in (0, n - 1) else 0.58
        y = -d / 2 + 0.36 + i * (d - 0.72) / (n - 1)
        x0, x1 = -w / 2 + rng.uniform(0, 0.05), w / 2 - rng.uniform(0, 0.05)
        sw = rng.choice(("alp_wood_a", "alp_wood_a", "alp_wood_b"))
        lift = rng.uniform(-0.006, 0.006)
        if broken == i:   # snapped just past the middle stringer, splintered end
            pts = [(x0, y - bw / 2), (0.5, y - bw / 2), (0.86, y - 0.12), (0.62, y - 0.03), (1.05, y + 0.1),
                   (0.7, y + bw / 2), (x0, y + bw / 2)]
            obs.append(loft(a, f"{tag}Top{i}", [[(px, py, z) for px, py in pts] for z in (0.64, 0.74)], sw))
            continue
        obs.append(a.rbox(f"{tag}Top{i}", (x0, y - bw / 2, 0.64 + lift), (x1, y + bw / 2, 0.74 + lift), sw,
                          bev=0.025 if detailed else 0))
    for i, y in enumerate((-d / 2 + 0.36, 0.0, d / 2 - 0.36)):
        obs.append(a.rbox(f"{tag}Bot{i}", (-w / 2, y - 0.33, 0.0), (w / 2, y + 0.33, 0.1),
                          rng.choice(("alp_wood_a", "alp_wood_b")), bev=0))
    if detailed:   # nail heads
        for i in (0, 2, 4, 6):
            if i in skip or i == broken:
                continue
            y = -d / 2 + 0.36 + i * (d - 0.72) / (n - 1)
            for x in (-w / 2 + 0.12, w / 2 - 0.12):
                obs.append(a.lathe(f"{tag}Nail{i}{x:.1f}", [(0.035, 0.73), (0.03, 0.757), (0, 0.757)], "alp_galv_dk", seg=5,
                                   loc=(x, y + 0.12, 0)))
    bpy.context.view_layer.update()
    for ob in obs:
        ob.data.transform(m @ ob.matrix_world)
        ob.matrix_world = Matrix.Identity(4)


def pallet_stack(lib, name="PalletStackA"):
    with lib.asset(name, category="Clutter", collision="Box") as a:
        rng = random.Random(11)
        place = [(0.0, 0.0, 0.4), (0.05, -0.04, -1.2), (-0.06, 0.05, 1.0), (0.03, 0.06, -0.4), (-0.03, -0.05, 1.5),
                 (0.05, 0.02, -2.2)]
        for k, (x, y, r) in enumerate(place):
            m = Matrix.Translation((x, y, k * 0.732)) @ Matrix.Rotation(R(r), 4, "Z")
            top = k == len(place) - 1
            pallet(a, f"P{k}", m, rng, top, skip=(3,) if k == 2 else (), broken=4 if top else None)
        fit(a, 5, 6, 4.5)
        a.rec["notes"] = (
            "Stack of six weathered 48 x 40 in wooden pallets, 5 x 6 x 4.5, each a little skewed; notched stringers along "
            "Y (fork openings on the front and back), a snapped board on the top one. Box collision.")


# ------------------------------------------------------------------ BeerKegA
def pierced_ring(a, role, ro, ri, zs, holes, swatch, seg=24):
    """Cylinder wall (outer radius ro, inner ri) in height bands zs; holes = set of (segment, band) left open."""
    bm = bmesh.new()
    V = {}

    def v(i, j, inner):
        key = (i % seg, j, inner)
        if key not in V:
            t, r = TAU * i / seg, ri if inner else ro
            V[key] = bm.verts.new((r * math.cos(t), r * math.sin(t), zs[j]))
        return V[key]

    nb = len(zs) - 1

    def solid(i, j):
        return 0 <= j < nb and (i % seg, j) not in holes

    for i in range(seg):
        for j in range(nb):
            if not solid(i, j):
                continue
            bm.faces.new((v(i, j, 0), v(i + 1, j, 0), v(i + 1, j + 1, 0), v(i, j + 1, 0)))
            bm.faces.new((v(i, j, 1), v(i, j + 1, 1), v(i + 1, j + 1, 1), v(i + 1, j, 1)))
            if not solid(i, j - 1):
                bm.faces.new((v(i, j, 0), v(i, j, 1), v(i + 1, j, 1), v(i + 1, j, 0)))
            if not solid(i, j + 1):
                bm.faces.new((v(i, j + 1, 0), v(i + 1, j + 1, 0), v(i + 1, j + 1, 1), v(i, j + 1, 1)))
            if not solid(i - 1, j):
                bm.faces.new((v(i, j, 0), v(i, j + 1, 0), v(i, j + 1, 1), v(i, j, 1)))
            if not solid(i + 1, j):
                bm.faces.new((v(i + 1, j, 0), v(i + 1, j, 1), v(i + 1, j + 1, 1), v(i + 1, j + 1, 0)))
    return a._finish(role, bm, swatch)


def keg(lib, name="BeerKegA"):
    with lib.asset(name, category="Clutter", collision="Hull") as a:
        K = "alp_keg"
        prof = (smooth_profile([(0, 0.2), (0.55, 0.22), (0.9, 0.36), (1.03, 0.6)], 1)
                + [(1.05, 0.86), (1.12, 0.94), (1.12, 1.02), (1.05, 1.1), (1.05, 1.88), (1.12, 1.96),
                   (1.12, 2.04), (1.05, 2.12)]
                + smooth_profile([(1.03, 2.36), (0.9, 2.6), (0.55, 2.72), (0, 2.74)], 2))
        a.lathe("Body", prof, K, seg=24)
        # chimes: pierced for the hands at the top, drained at the bottom, rolled edges
        hand = {(i % 24, 1) for c in (0, 12) for i in range(c - 2, c + 2)}
        pierced_ring(a, "ChimeTop", 0.97, 0.92, [2.4, 2.64, 2.85, 2.95], hand, K)
        pierced_ring(a, "ChimeBot", 0.97, 0.92, [0.05, 0.14, 0.24, 0.5], {(i, 1) for i in (5, 6, 17, 18)}, K)
        torus(a, "RollTop", (0, 0, 2.945), (0, 0, 1), 0.955, 0.055, K, seg=24, sides=5)
        torus(a, "RollBot", (0, 0, 0.055), (0, 0, 1), 0.955, 0.055, K, seg=24, sides=5)
        a.lathe("Band", [(1.03, 1.3), (1.062, 1.3), (1.062, 1.68), (1.03, 1.68)], "alp_kegband", seg=24, closed=True)
        # coupler valve
        a.lathe("Neck", [(0, 2.7), (0.26, 2.7), (0.26, 2.78), (0.2, 2.8), (0.2, 2.88), (0.14, 2.88), (0.12, 2.82),
                         (0, 2.82)], "steel_dk", seg=14)
        a.lathe("Ball", [(0, 2.8), (0.07, 2.8), (0.06, 2.86), (0, 2.88)], "black", seg=8)
        fit(a, 2.25, 2.25, 3)
        a.rec["notes"] = ("Half-barrel stainless beer keg 2.25 across x 3 tall: rolling ribs, pierced top chime with "
                          "hand holes left and right, faded blue band. Hull collision.")


# ------------------------------------------------------------------ MilkCrateA
def rect_ring(a, role, prof, swatch, cr=0.1):
    """Rounded-square ring: prof = closed section [(half size, z)]."""
    loops = []
    for hh, z in prof:
        lp = []
        for q in range(4):
            cx, cy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[q]
            for j in range(3):
                t = math.pi / 2 * q + math.pi / 4 * j
                lp.append(((hh - cr) * cx + cr * math.cos(t), (hh - cr) * cy + cr * math.sin(t), z))
        loops.append(lp)
    loops.append(loops[0])
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in lp] for lp in loops[:-1]]
    vs.append(vs[0])
    for A, B in zip(vs, vs[1:]):
        for i in range(12):
            j = (i + 1) % 12
            bm.faces.new((A[i], A[j], B[j], B[i]))
    return a._finish(role, bm, swatch)


def milk_crate(lib, name="MilkCrateA"):
    with lib.asset(name, category="Clutter", collision="Box") as a:
        C, H = "alp_crate", 0.825
        rect_ring(a, "Rim", [(H - 0.09, 1.33), (H - 0.02, 1.33), (H, 1.36), (H, 1.47), (H - 0.03, 1.5), (H - 0.09, 1.5)],
                  C)
        rect_ring(a, "Base", [(H - 0.1, 0.0), (H - 0.05, 0.0), (H - 0.03, 0.03), (H - 0.03, 0.2), (H - 0.1, 0.2)], C)
        o, i = H - 0.03, H - 0.1
        for sx in (-1, 1):
            for sy in (-1, 1):   # corner posts, chamfered on the outside
                pts = [(o - 0.17, o), (o - 0.04, o), (o, o - 0.04), (o, o - 0.17), (o - 0.07, o - 0.17),
                       (o - 0.17, o - 0.07)]
                loft(a, f"Post{sx}{sy}", [[(sx * x, sy * y, z) for x, y in pts] for z in (0.15, 1.38)], C, cap0=False,
                     cap1=False)
        for q in range(4):   # lattice walls; two of them leave a hand hole under the rim
            m = Matrix.Rotation(TAU * q / 4, 4, "Z")
            obs = []
            hand = q % 2 == 1
            for k, z in enumerate((0.53, 0.98)):
                obs.append(a.rbox(f"H{q}{k}", (-0.68, -o + 0.005, z - 0.04), (0.68, -i, z + 0.04), C))
            for k, x in enumerate((-0.42, -0.14, 0.14, 0.42)):
                top = 1.0 if hand and k in (1, 2) else 1.36
                obs.append(a.rbox(f"V{q}{k}", (x - 0.035, -o + 0.012, 0.16), (x + 0.035, -i, top), C))
            bpy.context.view_layer.update()
            for ob in obs:
                ob.data.transform(m @ ob.matrix_world)
                ob.matrix_world = Matrix.Identity(4)
        for k, p in enumerate((-0.45, -0.15, 0.15, 0.45)):   # floor grid
            a.rbox(f"FX{k}", (-0.74, p - 0.04, 0.05), (0.74, p + 0.04, 0.11), C)
            a.rbox(f"FY{k}", (p - 0.04, -0.74, 0.062), (p + 0.04, 0.74, 0.122), C)
        fit(a, 1.65, 1.65, 1.5)
        a.rec["notes"] = ("Red plastic milk crate 1.65 square x 1.5: open lattice walls and floor, hand holes left and "
                          "right, open top. Box collision.")


# ------------------------------------------------------------------ TrashBagPileA
def bag(a, tag, loc, rad, h, rot, seed, swatch, squash=(1, 1)):
    """One tied bag: slumped sack with lumps from its contents, pleats gathering into a pinched neck, a drawstring and a
    ragged tuft above it. Anything that would go below the ground is flattened onto it."""
    rng = random.Random(seed)
    seg = 26
    m = Matrix.Translation(loc) @ Euler([R(v) for v in rot]).to_matrix().to_4x4()
    off = Vector((seed * 3.7, seed * 1.3, 0))
    pl = [rng.uniform(0.65, 1.25) for _ in range(seg)]
    # (radius, height, pleat depth, lump)
    prof = [(0.78, 0.0, 0.0, 0.5), (0.98, 0.05, 0.0, 0.8), (1.08, 0.17, 0.01, 1.0), (1.05, 0.32, 0.02, 1.15),
            (0.95, 0.48, 0.04, 1.2), (0.76, 0.64, 0.08, 1.0), (0.52, 0.78, 0.15, 0.6), (0.29, 0.89, 0.24, 0.2),
            (0.12, 0.97, 0.2, 0.0), (0.115, 1.02, 0.2, 0.0), (0.22, 1.1, 0.4, 0.0), (0.3, 1.21, 0.5, 0.0)]
    folds = [(rng.uniform(0, TAU), rng.uniform(0.16, 0.26), rng.uniform(0.09, 0.17), rng.uniform(-0.7, 0.7))
             for _ in range(6)]   # long creases: angle, half width, depth, sideways drift going up
    flop = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized()
    lean = Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 0)) * rad
    loops = []
    for j, (r, z, pd, lump) in enumerate(prof):
        lp = []
        for i in range(seg):
            t = TAU * i / seg
            d = Vector((math.cos(t), math.sin(t), z * 1.4))
            f = 1 + lump * (0.26 * noise.noise(d * 1.4 + off) + 0.2 * abs(noise.noise(d * 2.4 + off * 2)) - 0.05)
            for ft, fw, fd, drift in folds:
                q = abs((t - ft - drift * z + math.pi) % TAU - math.pi) / fw
                if q < 1:
                    f -= min(1, lump) * fd * (1 - q)
            f *= 1 + pd * (0.5 if i % 2 else -0.5) * pl[i]
            zz = z * h
            if j == len(prof) - 1:   # torn, uneven tuft edge
                zz += h * 0.07 * math.sin(3 * t + seed) + h * 0.05 * (pl[i] - 1)
            elif lump:
                zz += h * 0.05 * noise.noise(d * 1.9 - off) * lump
            p = Vector((r * rad * f * math.cos(t) * squash[0], r * rad * f * math.sin(t) * squash[1], zz))
            if z > 1.05:   # the loose top is a flattened rag that flops over, not a round flower
                p -= flop * p.dot(flop) * 0.55
                p += flop * rad * (z - 1.02) * 0.9
            lp.append(m @ (p + lean * z * z))
        loops.append(lp)
    # the tuft folds back in on itself, so its inside is not a flat lid
    c = m @ (Vector((0, 0, 1.07 * h)) + lean + flop * rad * 0.05)
    loops.append([p.lerp(c, 0.75) for p in loops[-1]])
    for lp in loops:
        for p in lp:
            if p.z < 0:
                p.z = 0.0
    ob = loft(a, f"{tag}Sack", loops, swatch, sharp=55)
    n = (m.to_3x3() @ Vector((0, 0, 1))).normalized()
    q = m @ (Vector((0, 0, 1.005 * h)) + lean)
    torus(a, f"{tag}Tie", q, n, 0.125 * rad, 0.04, "alp_tie", seg=10, sides=5)
    u = n.cross(Vector((0.3, 1, 0.1))).normalized()
    for s in (-1, 1):   # two loose drawstring ends
        p0 = q + u * s * 0.12 * rad
        strut(a, f"{tag}End{s}", [p0, p0 + u * s * 0.16 - n * 0.05, p0 + u * s * 0.2 - n * 0.24], 0.06, 0.03, "alp_tie")
    return ob


def bag_pile(lib, name="TrashBagPileA"):
    with lib.asset(name, category="Clutter", collision="Hull") as a:
        bag(a, "A", (-1.2, 0.25, 0), 1.0, 1.75, (0, -8, 20), 3, "alp_bag", (1.05, 1.0))
        bag(a, "B", (1.15, 0.3, 0), 1.02, 1.6, (4, 10, 70), 8, "alp_bag", (1.0, 1.05))
        bag(a, "C", (0.1, -0.35, 0.02), 0.85, 1.3, (22, 6, 0), 14, "alp_bag_b", (1.08, 0.95))
        bag(a, "D", (0.05, 0.42, 1.02), 0.84, 1.36, (-8, 12, 140), 21, "alp_bag", (1.1, 0.95))
        fit(a, 4.5, 3, 2.7)
        a.rec["notes"] = ("Pile of four tied black trash bags 4.5 x 3 x 2.7: three on the ground, one on top, pleated "
                          "necks with red drawstrings. Visual pile (one mesh per swatch). Hull collision.")


# ------------------------------------------------------------------ UtilityPoleA
def utility_pole(lib, name="UtilityPoleA"):
    with lib.asset(name, category="Street", collision="Default") as a:
        H = 18.0
        rng = random.Random(5)
        seg = 22
        wob = [1 - (0.05 if i % 5 == 0 else 0.0) - rng.uniform(0, 0.022) for i in range(seg)]

        def pr(z):   # pole radius
            return 0.88 - 0.34 * (z / H) ** 0.85

        def ring(z, k=1.0):
            return [(pr(z) * k * w * math.cos(TAU * i / seg), pr(z) * k * w * math.sin(TAU * i / seg), z)
                    for i, w in enumerate(wob)]

        loft(a, "Butt", [ring(0), ring(0.7), ring(1.5)], "alp_pole_dk", cap1=False)
        loft(a, "Shaft", [ring(1.5), ring(5), ring(10), ring(14), ring(17.86), ring(18.0, 0.86)], "alp_pole", cap0=False)

        def on(t, z, out=0.0):
            q = (t % TAU) / TAU * seg
            i = int(q)
            r = pr(z) * (wob[i % seg] * (1 - q + i) + wob[(i + 1) % seg] * (q - i)) * 0.995 + out
            return Vector((r * math.cos(t), r * math.sin(t), z))

        for k, (deg, z0, z1, w) in enumerate(((262, 2.2, 7.4, 0.09), (290, 4.6, 9.6, 0.07), (318, 1.8, 4.6, 0.07),
                                              (240, 8.2, 12.4, 0.07), (20, 2.4, 8.0, 0.09), (75, 3.4, 10.0, 0.08),
                                              (120, 1.9, 6.0, 0.08), (165, 6.0, 11.5, 0.08), (275, 11.0, 14.6, 0.06))):
            t = R(deg)   # drying cracks
            n = (math.cos(t), math.sin(t), 0)
            streak(a, f"Crack{k}", [(on(t + 0.03 * math.sin(4 * q + k), z0 + (z1 - z0) * q), w * f)
                                    for q, f in ((0, 0.15), (0.25, 0.8), (0.55, 1.0), (0.8, 0.6), (1, 0.1))], n, 0.012,
                   "alp_pole_dk", k=2)
        # ground-wire conduit up the front left, strapped to the pole
        tc = R(222)
        a.tube("Conduit", on(tc, 0.0, 0.06), on(tc, 9.0, 0.06), 0.09, 0.09, "alp_galv", seg=8)
        a.lathe("ConduitHead", [(0, -0.05), (0.13, -0.05), (0.14, 0.1), (0.09, 0.24), (0, 0.27)], "alp_galv", seg=8,
                loc=on(tc, 9.0, 0.06))
        for k, z in enumerate((1.2, 3.8, 6.4, 8.6)):
            p = on(tc, z, 0.05)
            a.rbox(f"Strap{k}", p - Vector((0.11, 0.24, 0.06)), p + Vector((0.11, 0.24, 0.06)), "alp_galv_dk", bev=0.02,
                   rot=(0, 0, tc))
        # number tag
        yt = -pr(6.6)
        a.rbox("Tag", (-0.24, yt - 0.045, 6.1), (0.24, yt + 0.09, 7.1), "alp_galv", bev=0.02)
        for k, ch in enumerate("417"):
            text(a, f"TagT{k}", ch, (0, yt - 0.045, 6.88 - 0.28 * k), 0.2, "alp_ink", depth=0.012)
        # crossarm on the front, through-bolted, two flat braces
        za, yp = 16.35, -pr(16.35)
        a.rbox("Arm", (-1.8, yp - 0.24, za - 0.22), (1.8, yp + 0.12, za + 0.22), "alp_pole", bev=0.05)
        a.rbox("ArmWasher", (-0.16, yp - 0.28, za - 0.16), (0.16, yp - 0.22, za + 0.16), "alp_galv_dk", bev=0.02)
        bolt(a, "ArmBolt", (0, yp - 0.28, za), (0, -1, 0), sw="alp_galv_dk", r=0.09, h=0.09)
        for s in (-1, 1):
            strut(a, f"Brace{s}", [(s * 1.2, yp - 0.25, za - 0.05), (s * 0.02, -pr(15.0) - 0.02, 14.95)], 0.14, 0.05,
                  "alp_galv_dk", hint=(0, 1, 0))
            bolt(a, f"BraceBolt{s}", (s * 1.18, yp - 0.27, za - 0.06), (0, -1, 0), sw="alp_galv_dk", r=0.06, h=0.05)
        bolt(a, "BraceBoltC", (0, -pr(15.0) - 0.04, 15.0), (0, -1, 0), sw="alp_galv_dk", r=0.08, h=0.07)
        ins = [(0, 0), (0.07, 0), (0.07, 0.14), (0.2, 0.16), (0.21, 0.22), (0.12, 0.3), (0.17, 0.33), (0.175, 0.39),
               (0.1, 0.46), (0.13, 0.5), (0.12, 0.6), (0, 0.64)]
        for k, x in enumerate((-1.58, -0.88, 1.58)):
            a.lathe(f"Insulator{k}", ins, "alp_insul", seg=12, loc=(x, yp - 0.06, za + 0.2))
        # transformer can hung on the right
        cx, r, z0, z1 = 1.24, 0.52, 11.3, 13.7
        a.lathe("Can", [(0, z0), (r - 0.08, z0), (r, z0 + 0.07), (r, z0 + 0.3), (r + 0.03, z0 + 0.33),
                        (r + 0.03, z0 + 0.4), (r, z0 + 0.43), (r, z1 - 0.12), (0, z1 - 0.12)], "alp_xfmr", seg=24,
                loc=(cx, 0, 0))
        a.lathe("CanLid", [(0, z1 - 0.15), (r + 0.04, z1 - 0.15), (r + 0.05, z1 - 0.04), (r - 0.02, z1 + 0.02),
                           (r * 0.55, z1 + 0.12), (0, z1 + 0.14)], "alp_xfmr", seg=24, loc=(cx, 0, 0))
        for k, z in enumerate((11.85, 13.1)):   # hanger brackets into the pole
            a.rbox(f"Hanger{k}", (pr(z) - 0.12, -0.2, z - 0.14), (cx - r + 0.1, 0.2, z + 0.14), "alp_galv_dk", bev=0.03)
        for k, y in enumerate((-0.22, 0.22)):   # high-voltage bushings on the lid
            a.lathe(f"Bushing{k}", [(0, 0), (0.09, 0), (0.09, 0.1), (0.15, 0.14), (0.09, 0.22), (0.14, 0.27),
                                    (0.08, 0.36), (0.12, 0.4), (0.06, 0.5), (0.04, 0.62), (0, 0.62)], "alp_insul",
                    seg=10, loc=(cx, y, z1 + 0.06))
        for k in range(3):   # low-voltage lugs on the front of the can
            t = R(270 + (k - 1) * 28)
            p = Vector((cx + (r - 0.03) * math.cos(t), (r - 0.03) * math.sin(t), 13.0))
            a.lathe(f"Lug{k}", [(0, 0), (0.075, 0), (0.07, 0.08), (0.04, 0.1), (0.04, 0.2), (0, 0.2)], "alp_insul",
                    seg=8, loc=p, rot=rot_to((math.cos(t), math.sin(t), 0)))
        fit(a, 3.6, 1.8, 18)
        a.rec["notes"] = (
            "Utility pole 18 tall: weathered wood pole (1.76 across at the ground, 1.1 at the top) with a dark creosote "
            "butt, crossarm on the front with three insulators (tops ~17.2), transformer can on the right (+X), conduit up "
            "the front left, number tag. No wires: hang them from the insulators. Default collision.")


# ------------------------------------------------------------------ ManholeCoverA
def manhole(lib, name="ManholeCoverA"):
    with lib.asset(name, category="Street", collision="Hull") as a:
        I, HI, DK = "alp_iron", "alp_iron_lt", "alp_iron_dk"
        a.lathe("Frame", [(1.62, 0), (1.875, 0), (1.875, 0.09), (1.835, 0.135), (1.66, 0.135), (1.62, 0.11)], I, seg=48,
                closed=True)
        a.lathe("Joint", [(1.5, 0.0), (1.7, 0.0), (1.7, 0.05), (1.5, 0.05)], DK, seg=32, closed=True)
        a.lathe("Cover", [(0, 0), (1.56, 0), (1.56, 0.09), (1.53, 0.118), (0, 0.118)], I, seg=48)

        def rib(role, r0, r1):
            a.lathe(role, [(r0, 0.1), (r0 + 0.015, 0.15), (r1 - 0.015, 0.15), (r1, 0.1)], HI, seg=40)

        rib("RibOut", 1.38, 1.48)
        rib("RibIn", 0.6, 0.68)
        # raised pads in rings between the two ribs, staggered
        bm = bmesh.new()
        for k, (r, n) in enumerate(((0.82, 12), (1.03, 16), (1.24, 20))):
            for i in range(n):
                t = TAU * (i + 0.5 * (k % 2)) / n
                if k == 1 and i in (0, 8):   # pick holes sit here
                    continue
                rd, tn = Vector((math.cos(t), math.sin(t), 0)), Vector((-math.sin(t), math.cos(t), 0))
                b = [bm.verts.new(rd * (r + u * 0.075) + tn * v * 0.115 + Vector((0, 0, 0.11)))
                     for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                tp = [bm.verts.new(rd * (r + u * 0.055) + tn * v * 0.095 + Vector((0, 0, 0.15)))
                      for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                for q in range(4):
                    bm.faces.new((b[q], b[(q + 1) % 4], tp[(q + 1) % 4], tp[q]))
                bm.faces.new(tp)
        a._finish("Pads", bm, HI, recalc=False)
        ob = text(a, "Letters", "SEWER", (0, 0, 0), 0.26, HI, depth=0.03, max_w=0.98)
        ob.rotation_euler = (R(-90), 0, 0)   # from the front face onto the top
        ob.location = (0, 0, 0.118)
        for s in (-1, 1):   # pick holes
            t = TAU * 0.5 / 16 + (math.pi if s < 0 else 0)
            a.rbox(f"Pick{s}", (1.03 * math.cos(t) - 0.12, 1.03 * math.sin(t) - 0.05, 0.1),
                   (1.03 * math.cos(t) + 0.12, 1.03 * math.sin(t) + 0.05, 0.126), DK, bev=0.012, rot=(0, 0, t))
        fit(a, 3.75, 3.75, 0.15)
        a.rec["notes"] = ("Cast-iron sewer cover in its ring frame, 3.75 across x 0.15 tall, flat on the ground: raised "
                          "pads, two ribs, SEWER lettering (reads from -Y), two pick holes. Hull collision.")


if __name__ == "__main__":
    lib = Library("gen_alley_props")
    grease_bin(lib)
    trash_can(lib)
    condenser(lib)
    pallet_stack(lib)
    keg(lib)
    milk_crate(lib)
    bag_pile(lib)
    utility_pole(lib)
    manhole(lib)
    lib.finish()
