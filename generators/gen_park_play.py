"""Linden Park play area and dog run: playground picket fence, chain-link fence, 4-seat swing set, play structure,
straight slide, two spring riders, dog water fountain, dog bag station.

Look: a municipal city playground (Central Park feel): dark green powder-coated steel, galvanised chain link, sturdy
commercial play equipment in muted colours (sand, olive, slate, terracotta; no bright toy plastic). Original designs.
1 unit = 1 stud, 1 ft = 1.5 studs. Front = -Y. Pivot = bottom centre of the bounding box.

Brief
- Fences: runs have NO end posts. A run spans exactly L along X (joint to joint), centred on the pivot, the fence line
  on y = 0 (the run is symmetric in Y, so the pivot is on the fence line). Put a post asset on every joint and corner:
  chain runs by placing the next run's pivot (L1 + L2) / 2 further along X. 16-ft runs have one built-in line post at
  their centre (two 8-ft bays). Rails and fabric run to the joint centre, inside the post.
  - ParkPlayFence1/2/4/8/16 (1.5/3/6/12/24 long), 4.5 tall: steel picket fence, top + bottom rail, round-top pickets
    on a 0.6 pitch (gaps < 3.5 in), pickets to the ground. ParkPlayFencePost (0.3 square, ball cap, 4.95 tall).
    ParkPlayGate6: 9 joint to joint (sits between two ParkPlayFencePost), self-closing spring hinges, gravity latch.
  - ParkChainLink1/2/4/8/16, 6 tall: galvanised fabric (open diamond lattice, two families of +-45 deg wires, diamonds
    about 0.6 x 0.6), top rail with wire ties, bottom tension wire. ParkChainLinkPost: round 0.3 post, loop collar, dome
    cap. ParkChainLinkGate5: 7.5 joint to joint, round-pipe framed leaf with fabric and a mid rail, fork latch.
  - Gates have no posts: the fixed hinge/keeper hardware clamps round the joint posts you place, a ground stop on the
    latch side carries the pivot. The leaf is one kept part <Asset>_Leaf (moves, swings open toward +Y).
- SwingSet4Bay 33 x 9 x 12.3: A-frame ends, 12-high top beam, four belt seats on coated chain, each seat + its chains one
  kept part SwingSet4Bay_Seat1..4 (non-colliding, swings about the X axis through its hanger bolts).
- PlayStructureA 30 x 18 x 15: low deck 3.75, high deck 6 at the Blender (-X, +Y) corner (the installer maps Blender +X
  to world west, so that is the south-east corner in the world), roof, climbing wall (-X end), ground stairs (+X end),
  arch climber (-Y side), transfer stairs low -> high, guard panels; slide opening on the high deck's +Y edge at
  x -12..-7.5 (slide centre x -9.75). Modelled with the high deck at +X, then mirrored in X. Collision PreciseConvexDecomposition (walkable decks and treads).
- SlideStraightA 4.5 x 12 x 7.6: 6-high entry, 30 deg run, flat run-out, side rails. Pivot bottom centre: the entry end
  (bed top 6.0) is the -Y face of the bbox, 6.0 from the pivot.
- SpringRiderA (horse) / SpringRiderB (frog): coil spring on a ground plate, seat ~2.7, handles, footrests.
- DogWaterFountain: pedestal with a people bowl at 4.5 and a dog bowl at the foot. DogBagStation: 6-high post with a
  bag dispenser, a dog sign plate and a small lidded bin (lid kept: DogBagStation_Lid).
- Budgets: fence runs <= 2,500 (chain link 16 <= 4,000), swing set / play structure <= 4,000, others <= 2,500.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
sys.path.insert(0, HERE)
from lib_common import Library, R, bbox, smooth_profile  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402
from gen_bath import C, RR, aim, flat2d, join_parts, loft, no_collide  # noqa: E402
from gen_chairs import bar, pipe  # noqa: E402
from gen_play_patio import hull, ring_loop, rot_to, strut, torus  # noqa: E402
from gen_bins import bucket, at, flipped  # noqa: E402

PALETTE.update({
    "pkp_green": ("27392E", 0.45, 0.3, "SmoothPlastic", 0),    # powder-coated park steel, dark green
    "pkp_galv": ("A6ABAE", 0.45, 0.75, "SmoothPlastic", 0),    # galvanised steel (chain link)
    "pkp_deck": ("4E4237", 0.7, 0.0, "SmoothPlastic", 0),      # plastisol-coated deck, brown
    "pkp_sand": ("BBA883", 0.5, 0.0, "SmoothPlastic", 0),      # play panels, slide bed
    "pkp_olive": ("5F6F4C", 0.55, 0.0, "SmoothPlastic", 0),    # roof, accent panels
    "pkp_stone": ("8B857A", 0.75, 0.0, "SmoothPlastic", 0),    # climbing wall
    "pkp_terra": ("9C5B44", 0.6, 0.0, "SmoothPlastic", 0),     # climbing holds, accents
    "pkp_slate": ("4D5F6B", 0.6, 0.0, "SmoothPlastic", 0),     # climbing holds, accents
    "pkp_chestnut": ("8A5A3B", 0.5, 0.0, "SmoothPlastic", 0),  # horse rider body
    "pkp_mane": ("3A2B22", 0.6, 0.0, "SmoothPlastic", 0),      # horse mane / tail / hooves
    "pkp_frog": ("6C8A4C", 0.5, 0.0, "SmoothPlastic", 0),      # frog rider body
    "pkp_frog_lt": ("C8BE8C", 0.5, 0.0, "SmoothPlastic", 0),   # frog belly
})
REFLECTANCE.update({"pkp_green": 0.03, "pkp_galv": 0.06})

FT = 1.5
CAT_FENCE, CAT_PLAY, CAT_DOG = "Fence", "Yard", "Street"
UP = Vector((0, 0, 1))


# ------------------------------------------------------------------ helpers
def tube_path(a, role, pts, r, sw, sides=6, keep=False, cap=True):
    """Round rod along a polyline (parallel-transport frames, no fillets): springs, chain-link frames."""
    P = [Vector(p) for p in pts]
    n = len(P)
    tans = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
    nv = tans[0].cross(UP if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))).normalized()
    bm = bmesh.new()
    loops, prev = [], tans[0]
    for i, p in enumerate(P):
        t = tans[i]
        nv = prev.rotation_difference(t) @ nv
        prev = t
        b = t.cross(nv)
        loops.append([bm.verts.new(p + (nv * math.cos(math.tau * k / sides) + b * math.sin(math.tau * k / sides)) * r)
                      for k in range(sides)])
    for l1, l2 in zip(loops, loops[1:]):
        for k in range(sides):
            bm.faces.new((l1[k], l1[(k + 1) % sides], l2[(k + 1) % sides], l2[k]))
    if cap:
        bm.faces.new(loops[0])
        bm.faces.new(loops[-1][::-1])
    return a._finish(role, bm, sw, keep=keep)


def prism_y(a, role, outline, y0, y1, ch, sw, keep=False):
    """Plate in the XZ plane from y0 to y1, front and back edges chamfered by ch: outline(e) -> [(x, z), ...] inset by
    e (same point count for every e)."""
    bm = bmesh.new()
    loops = [[bm.verts.new((x, y, z)) for x, z in outline(e)]
             for y, e in ((y0, ch), (y0 + ch, 0.0), (y1 - ch, 0.0), (y1, ch))]
    n = len(loops[0])
    for j in range(3):
        A, B = loops[j], loops[j + 1]
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((A[i], A[i2], B[i2], B[i]))
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    return a._finish(role, bm, sw, keep=keep, recalc=True, sharp=30)


def cap_dome(a, role, p, r, h, sw, seg=10, keep=False):
    """Dome post cap: short skirt then a rounded top."""
    prof = [(0, 0), (r, 0), (r, h * 0.35)] + [(r * math.cos(t), h * 0.35 + (h * 0.65) * math.sin(t))
                                               for t in (R(30), R(60))] + [(0, h)]
    return a.lathe(role, prof, sw, seg=seg, loc=p, keep=keep)


def bolt(a, role, p, n, r=0.05, sw="blk_metal"):
    """Low hex bolt head standing out along n."""
    a.lathe(role, [(0, -0.02), (r, -0.02), (r, 0.025), (r * 0.6, 0.04), (0, 0.04)], sw, seg=6, loc=p, rot=rot_to(n))


def keep_all(obs):
    for ob in obs:
        ob["keep"] = True
    return obs


def mirror_x(a):
    """Mirror every part of an asset in X (bakes transforms, keeps normals pointing out)."""
    bpy.context.view_layer.update()
    mx = Matrix.Scale(-1, 4, (1, 0, 0))
    for ob in a.parts:
        ob.data.transform(ob.matrix_world)
        ob.matrix_world = Matrix.Identity(4)
        ob.data.transform(mx)
        ob.data.flip_normals()
        ob.data.update()


def asset_box(a):
    bpy.context.view_layer.update()
    return bbox(a.parts)


# ------------------------------------------------------------------ playground picket fence
PF_H = 4.5           # top of the pickets
PF_PITCH = 0.6       # picket pitch (gaps ~0.46 < 3.5 in)
PF_PW, PF_PT = 0.14, 0.1          # picket width (x), thickness (y)
PF_RAILS = ((0.35, 0.53), (3.92, 4.1))   # bottom / top rail z ranges
PF_RT = 0.16                       # rail depth (y)
PF_POST = 0.3


def round_top(x0, x1, z0, ztop):
    xm, r = (x0 + x1) / 2, (x1 - x0) / 2
    zs = ztop - r

    def outline(e):
        rr = r - e
        c = math.cos(R(45))
        return [(x0 + e, z0), (x1 - e, z0), (x1 - e, zs), (xm + rr * c, zs + rr * c), (xm, zs + rr),
                (xm - rr * c, zs + rr * c), (x0 + e, zs)]
    return outline


def pickets(a, x0, x1, z0, tag="P", keep=False):
    n = max(1, math.ceil((x1 - x0) / PF_PITCH - 1e-6))
    p = (x1 - x0) / n
    obs = []
    for k in range(n):
        xc = x0 + (k + 0.5) * p
        obs.append(prism_y(a, f"{tag}{k}", round_top(xc - PF_PW / 2, xc + PF_PW / 2, z0, PF_H), -PF_PT / 2, PF_PT / 2,
                           0.025, "pkp_green", keep=keep))
    return obs


def pf_post(a, x, tag=""):
    h = PF_POST / 2
    a.rbox(f"Post{tag}", (x - h, -h, 0.0), (x + h, h, 4.62), "pkp_green", bev=0.04)
    a.rbox(f"PostCapPlate{tag}", (x - h - 0.03, -h - 0.03, 4.6), (x + h + 0.03, h + 0.03, 4.68), "pkp_green", bev=0.025)
    a.lathe(f"PostBall{tag}", smooth_profile([(0, 4.66), (0.09, 4.67), (0.13, 4.75), (0.15, 4.82), (0.12, 4.9),
                                              (0.0, 4.95)], 2), "pkp_green", seg=10)


def play_fence_run(lib, name, L):
    with lib.asset(name, category=CAT_FENCE, collision="Box") as a:
        mid = L > 16
        spans = [(-L / 2, 0.0), (0.0, L / 2)] if mid else [(-L / 2, L / 2)]
        for i, (x0, x1) in enumerate(spans):
            pickets(a, x0, x1, 0.0, tag=f"Picket{i}_")
        for z0, z1 in PF_RAILS:
            a.rbox(f"Rail{z0}", (-L / 2, -PF_RT / 2, z0), (L / 2, PF_RT / 2, z1), "pkp_green", bev=0.03)
        if mid:
            pf_post(a, 0.0, "Mid")
        n = sum(1 for p in a.parts if "_Picket" in p.name)
        a.rec["notes"] = (f"Playground steel picket fence run, {L:g} long ({L / FT:g} ft), {n} round-top pickets, rails at "
                          f"z {PF_RAILS[0][0]}-{PF_RAILS[0][1]} and {PF_RAILS[1][0]}-{PF_RAILS[1][1]}, 4.5 tall. NO end "
                          f"posts: put a ParkPlayFencePost on every joint and corner. Pivot = bottom centre of the run, "
                          f"on the fence line (y = 0), run along X; chain runs end to end (next pivot (L1 + L2) / 2 "
                          f"along X)." + (" Built-in line post at the centre (two 8-ft bays)." if mid else ""))


def play_fence_post(lib, name="ParkPlayFencePost"):
    with lib.asset(name, category=CAT_FENCE, collision="Box") as a:
        pf_post(a, 0.0)
        a.rec["notes"] = ("Playground fence post, 0.3 square steel, ball cap, 4.95 tall. Goes on every joint and corner of "
                          "ParkPlayFence runs and both sides of ParkPlayGate6. Pivot = post centre on the ground.")


def play_gate(lib, name="ParkPlayGate6", W=9.0):
    with lib.asset(name, category=CAT_FENCE, collision="Box") as a:
        hx, ph = W / 2, PF_POST / 2
        ax = -hx + ph + 0.1                 # hinge axis x (y = 0)
        lx0, lx1 = ax + 0.08, hx - ph - 0.14  # leaf ends
        lx1 = -lx0                          # symmetric leaf
        z0 = 0.25
        leaf = []
        # stiles + rails (square tube), pickets between
        for s, (x0, x1) in enumerate(((lx0, lx0 + 0.18), (lx1 - 0.18, lx1))):
            leaf.append(a.rbox(f"LeafStile{s}", (x0, -0.09, z0), (x1, 0.09, 4.3), "pkp_green", bev=0.035, keep=True))
            leaf.append(a.lathe(f"LeafStileCap{s}", [(0, 4.28), (0.12, 4.29), (0.12, 4.35), (0.08, 4.42),
                                                    (0, 4.45)], "pkp_green", seg=6,
                                loc=((x0 + x1) / 2, 0, 0), keep=True))
        for zr0, zr1 in ((z0 + 0.08, z0 + 0.26),) + PF_RAILS[1:]:
            leaf.append(a.rbox(f"LeafRail{zr0}", (lx0 + 0.1, -PF_RT / 2, zr0), (lx1 - 0.1, PF_RT / 2, zr1), "pkp_green",
                               bev=0.03, keep=True))
        leaf += pickets(a, lx0 + 0.18, lx1 - 0.18, z0 + 0.1, tag="LeafPicket", keep=True)
        # diagonal brace (hinge bottom -> latch top), behind the pickets
        p0, p1 = Vector((lx0 + 0.2, 0.07, z0 + 0.3)), Vector((lx1 - 0.2, 0.07, 3.9))
        leaf.append(bar(a, "LeafBrace", [p0, p1], (0.1, 0.06), "pkp_green", hint=(0, 1, 0), corner=0.02, cseg=1,
                        keep=True))
        # hinge knuckles (on the leaf, above / below each spring barrel) with straps to the stile
        hz = (0.8, 3.6)
        for z in hz:
            for dz, tag in ((0.32, "T"), (-0.32, "B")):
                leaf.append(a.tube(f"LeafKnuckle{z}{tag}", (ax, 0, z + dz - 0.07), (ax, 0, z + dz + 0.07), 0.075, 0.075,
                                   "pkp_green", seg=10, keep=True))
                leaf.append(a.rbox(f"LeafStrap{z}{tag}", (ax, -0.04, z + dz - 0.06), (lx0 + 0.1, 0.04, z + dz + 0.06),
                                   "pkp_green", bev=0.015, keep=True))
        # gravity latch on the latch stile: housing + tongue reaching into the keeper, pull handles on both faces
        leaf.append(a.rbox("LeafLatchBox", (lx1 - 0.3, -0.13, 3.3), (lx1 - 0.02, 0.13, 3.62), "pkp_green", bev=0.03,
                           keep=True))
        leaf.append(a.rbox("LeafLatchTongue", (lx1 - 0.1, -0.035, 3.42), (hx - ph + 0.06, 0.035, 3.5), "pkp_green",
                           bev=0.015, keep=True))
        for s in (-1, 1):
            leaf.append(bar(a, f"LeafPull{s}", [(lx1 - 0.6, s * 0.09, 2.85), (lx1 - 0.6, s * 0.26, 2.95),
                                                (lx1 - 0.6, s * 0.26, 3.55), (lx1 - 0.6, s * 0.09, 3.65)],
                            (0.07, 0.07), "pkp_green", hint=(1, 0, 0), corner=0.025, cseg=1, keep=True))
        lf = leaf[0]
        lf.name = f"{name}_Leaf"
        join_parts(a, leaf)
        lf.name = lf.data.name = f"{name}_Leaf"
        # fixed hardware (black): spring hinge barrels on clamp plates round the hinge post, keeper round the latch post
        for z in hz:
            a.tube(f"HingeBarrel{z}", (ax, 0, z - 0.24), (ax, 0, z + 0.24), 0.08, 0.08, "blk_metal", seg=10)
            a.lathe(f"HingeTension{z}", [(0, 0), (0.095, 0), (0.095, 0.08), (0.06, 0.1), (0, 0.1)], "blk_metal", seg=6,
                    loc=(ax, 0, z + 0.2))
            a.rbox(f"HingePlate{z}", (-hx + ph - 0.01, -0.03, z - 0.18), (ax, 0.03, z + 0.18), "blk_metal", bev=0.012)
            a.rbox(f"HingeClampF{z}", (-hx - ph - 0.05, -ph - 0.05, z - 0.18), (-hx + ph + 0.03, -ph, z + 0.18),
                   "blk_metal", bev=0.015)
            a.rbox(f"HingeClampB{z}", (-hx - ph - 0.05, ph, z - 0.18), (-hx + ph + 0.03, ph + 0.05, z + 0.18),
                   "blk_metal", bev=0.015)
            a.rbox(f"HingeClampI{z}", (-hx + ph - 0.01, -ph - 0.05, z - 0.18), (-hx + ph + 0.03, ph + 0.05, z + 0.18),
                   "blk_metal", bev=0.012)
        kz = 3.46
        a.rbox("KeeperF", (hx - ph - 0.03, -ph - 0.05, kz - 0.22), (hx + ph + 0.05, -ph, kz + 0.22), "blk_metal",
               bev=0.015)
        a.rbox("KeeperB", (hx - ph - 0.03, ph, kz - 0.22), (hx + ph + 0.05, ph + 0.05, kz + 0.22), "blk_metal", bev=0.015)
        a.rbox("KeeperS", (hx + ph, -ph - 0.05, kz - 0.22), (hx + ph + 0.05, ph + 0.05, kz + 0.22), "blk_metal",
               bev=0.015)
        a.rbox("KeeperI", (hx - ph - 0.03, -ph - 0.05, kz - 0.22), (hx - ph + 0.01, ph + 0.05, kz + 0.22), "blk_metal",
               bev=0.012)
        a.rbox("KeeperCatch", (hx - ph - 0.16, -0.1, kz - 0.14), (hx - ph, 0.1, kz - 0.04), "blk_metal", bev=0.02)
        # ground stop on the +Y side under the latch end (leaf closes against it from +Y; opens toward +Y only)
        a.rbox("GroundStop", (lx1 - 0.45, 0.1, 0.0), (lx1 - 0.15, 0.27, 0.42), "blk_metal", bev=0.03)
        a.rbox("GroundStopFoot", (lx1 - 0.55, 0.05, 0.0), (lx1 - 0.05, 0.29, 0.05), "blk_metal", bev=0.015)
        no_collide(a, "Leaf")
        lo, hi = asset_box(a)
        cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
        a.rec["notes"] = (f"Playground gate, {W:g} joint to joint ({W / FT:g} ft): place it between two ParkPlayFencePost "
                          f"at x = -{hx:g} and +{hx:g} from its pivot; it has no posts of its own (hinge clamps and the "
                          f"latch keeper wrap those posts). Pivot = bottom centre, on the fence line. Leaf = "
                          f"{name}_Leaf (one kept part, non-colliding, moves), {lx1 - lx0:.2f} wide, bottom 0.25 off the "
                          f"ground. HINGE: vertical axis at x = {ax - cx:+.2f}, y = {0 - cy:+.2f} from the pivot (just "
                          f"inside the -X post), self-closing spring hinges at z 0.8 and 3.6. Opens toward +Y (rotate the "
                          f"leaf about that axis, positive angle about Z, up to ~100 deg) and springs shut; the ground stop "
                          f"on the +Y side stops it at closed. Gravity latch on the +X end at z 3.46.")


# ------------------------------------------------------------------ chain-link fence
CL_H = 5.8           # fabric top (into the top rail)
CL_RAIL_Z, CL_RAIL_R = 5.85, 0.1
CL_POST_R = 0.15
CL_W = 0.62          # target diamond width / height
CL_WR = 0.032        # wire half-size


def fabric(a, role, x0, x1, z0, z1, sw="pkp_galv", keep=False):
    """Chain-link fabric: two families of straight diagonal wires (+-s slope) crossing in diamonds, clipped to the
    rectangle. Family A sits a hair in front, family B behind, so they touch at every crossing like woven wire."""
    nx = max(1, round((x1 - x0) / CL_W))
    w = (x1 - x0) / nx
    m = max(2, round((z1 - z0) / (CL_W / 2)))
    h = 2 * (z1 - z0) / m
    s = h / w
    H = z1 - z0
    obs = []
    k0 = -math.ceil(H / s / w) - 1
    k1 = nx + math.ceil(H / s / w) + 1
    i = 0
    for k in range(k0, k1 + 1):
        c = x0 + k * w
        for fam, yy in ((1, -0.022), (-1, 0.022)):
            if fam > 0:   # z - z0 = s (x - c)
                xa, xb = max(x0, c), min(x1, c + H / s)
            else:         # z - z0 = s (c - x)
                xa, xb = max(x0, c - H / s), min(x1, c)
            if xb - xa < 0.02:
                continue
            za = z0 + s * (xa - c) * fam
            zb = z0 + s * (xb - c) * fam
            obs.append(strut(a, f"{role}W{i}", [(xa, yy, za), (xb, yy, zb)], CL_WR * 2, CL_WR * 2, sw, hint=(0, 1, 0),
                             keep=keep))
            i += 1
    return obs, w, h


def cl_post(a, x, tag=""):
    a.tube(f"Post{tag}", (x, 0, 0), (x, 0, 5.98), CL_POST_R, CL_POST_R, "pkp_galv", seg=12)
    a.lathe(f"PostCollar{tag}", [(0.12, 5.72), (0.2, 5.72), (0.21, 5.76), (0.21, 5.94), (0.2, 5.98), (0.12, 5.98)],
            "pkp_galv", seg=12, closed=True, loc=(x, 0, 0))
    cap_dome(a, f"PostCap{tag}", (x, 0, 5.96), 0.18, 0.16, "pkp_galv", seg=12)


def chain_link_run(lib, name, L):
    with lib.asset(name, category=CAT_FENCE, collision="Box") as a:
        mid = L > 16
        _obs, w, h = fabric(a, "Wire", -L / 2, L / 2, 0.0, CL_H)
        a.tube("TopRail", (-L / 2, 0, CL_RAIL_Z), (L / 2, 0, CL_RAIL_Z), CL_RAIL_R, CL_RAIL_R, "pkp_galv", seg=10)
        a.tube("TensionWire", (-L / 2, 0, 0.14), (L / 2, 0, 0.14), 0.03, 0.03, "pkp_galv", seg=6)
        nt = max(1, round(L / 2.4))
        for k in range(nt):   # wire ties round the top rail
            x = -L / 2 + (k + 0.5) * L / nt
            torus(a, f"Tie{k}", (x, 0, CL_RAIL_Z - 0.01), (1, 0, 0), CL_RAIL_R + 0.012, 0.016, "pkp_galv", seg=6,
                  sides=3)
        if mid:
            cl_post(a, 0.0, "Mid")
        a.rec["notes"] = (f"Galvanised chain-link fence run, {L:g} long ({L / FT:g} ft), 6 tall: open diamond fabric "
                          f"({w:.2f} x {h:.2f} diamonds, two families of straight +-45 deg wires, 0.064 thick), top rail at "
                          f"z {CL_RAIL_Z} with wire ties, tension wire at z 0.14. NO end posts: put a ParkChainLinkPost on "
                          f"every joint and corner. Pivot = bottom centre of the run, on the fence line (y = 0), run along "
                          f"X; chain runs end to end (next pivot (L1 + L2) / 2 along X)."
                          + (" Built-in line post at the centre (two 8-ft bays)." if mid else ""))


def chain_link_post(lib, name="ParkChainLinkPost"):
    with lib.asset(name, category=CAT_FENCE, collision="Box") as a:
        cl_post(a, 0.0)
        a.rec["notes"] = ("Chain-link post: round 0.3 galvanised post, loop collar the top rail runs into, dome cap, 6.12 "
                          "tall. Goes on every joint and corner of ParkChainLink runs and both sides of ParkChainLinkGate5. "
                          "Pivot = post centre on the ground.")


def chain_link_gate(lib, name="ParkChainLinkGate5", W=7.5):
    with lib.asset(name, category=CAT_FENCE, collision="Box") as a:
        hx, pr = W / 2, CL_POST_R
        ax = -hx + pr + 0.13         # hinge pin axis
        fr = 0.08                    # frame pipe radius
        sx0 = ax + 0.15              # hinge stile centre
        sx1 = -sx0                   # latch stile centre
        z0, z1 = 0.3, 5.75
        leaf = [pipe(a, "LeafFrame", [(sx0, 0, z0), (sx1, 0, z0), (sx1, 0, z1), (sx0, 0, z1), (sx0, 0, z0 + 0.05)], fr,
                     "pkp_galv", fillet=0.25, seg=8, arc=3, keep=True)]
        leaf.append(a.tube("LeafMidRail", (sx0, 0, 3.0), (sx1, 0, 3.0), 0.065, 0.065, "pkp_galv", seg=8, keep=True))
        wires, _w, _h = fabric(a, "LeafWire", sx0 + 0.02, sx1 - 0.02, z0 + 0.02, z1 - 0.02, keep=True)
        leaf += wires
        for s, x in ((0, sx0), (1, sx1)):   # tension bars + bands holding the fabric to the stiles
            leaf.append(a.rbox(f"LeafTBar{s}", (x - 0.03 + (0.1 if s == 0 else -0.1), -0.02, z0 + 0.15),
                               (x + 0.03 + (0.1 if s == 0 else -0.1), 0.02, z1 - 0.15), "pkp_galv", bev=0.01, keep=True))
        # female hinges: collar on the stile + knuckle round the pin
        hz = (1.0, 4.9)
        for z in hz:
            leaf.append(a.tube(f"LeafCollar{z}", (sx0, 0, z - 0.12), (sx0, 0, z + 0.12), fr + 0.03, fr + 0.03,
                               "pkp_galv", seg=10, keep=True))
            leaf.append(a.rbox(f"LeafHStrap{z}", (ax, -0.035, z - 0.08), (sx0, 0.035, z + 0.08), "pkp_galv", bev=0.015,
                               keep=True))
            leaf.append(a.tube(f"LeafKnuckle{z}", (ax, 0, z - 0.1), (ax, 0, z + 0.1), 0.065, 0.065, "pkp_galv", seg=10,
                               keep=True))
        # fork latch: collar on the latch stile, two prongs either side of the +X post, drop bar
        lz = 3.6
        leaf.append(a.tube("LeafForkCollar", (sx1, 0, lz - 0.12), (sx1, 0, lz + 0.12), fr + 0.03, fr + 0.03, "pkp_galv",
                           seg=10, keep=True))
        for s in (-1, 1):
            leaf.append(bar(a, f"LeafProng{s}", [(sx1, s * 0.07, lz), (hx - 0.05, s * (pr + 0.05), lz),
                                                 (hx + pr + 0.06, s * (pr + 0.05), lz)], (0.05, 0.12), "pkp_galv",
                            hint=(0, 0, 1), corner=0.015, cseg=1, keep=True))
        leaf.append(a.rbox("LeafDropBar", (sx1 + 0.12, -0.03, lz - 0.55), (sx1 + 0.2, 0.03, lz + 0.18), "pkp_galv",
                           bev=0.015, keep=True))
        lf = leaf[0]
        join_parts(a, leaf)
        lf.name = lf.data.name = f"{name}_Leaf"
        # fixed hardware: male hinges (band round the -X post, plate, pin), latch-post collar, ground stop
        for z in hz:
            a.lathe(f"HingeBand{z}", [(pr - 0.005, z - 0.2), (pr + 0.05, z - 0.2), (pr + 0.06, z - 0.18),
                                      (pr + 0.06, z + 0.18), (pr + 0.05, z + 0.2), (pr - 0.005, z + 0.2)], "pkp_galv",
                    seg=12, closed=True, loc=(-hx, 0, 0))
            a.rbox(f"HingeEar{z}", (-hx + pr + 0.04, -0.03, z - 0.2), (ax, 0.03, z - 0.08), "pkp_galv", bev=0.012)
            a.tube(f"HingePin{z}", (ax, 0, z - 0.2), (ax, 0, z + 0.14), 0.033, 0.033, "pkp_galv", seg=8)
            bolt(a, f"HingeBolt{z}", (-hx, -(pr + 0.06), z), (0, -1, 0), sw="pkp_galv")
        a.rbox("GroundStop", (sx1 - 0.5, 0.1, 0.0), (sx1 - 0.2, 0.23, 0.45), "pkp_galv", bev=0.03)
        a.rbox("GroundStopFoot", (sx1 - 0.6, 0.06, 0.0), (sx1 - 0.1, 0.25, 0.05), "pkp_galv", bev=0.015)
        no_collide(a, "Leaf")
        lo, hi = asset_box(a)
        cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
        a.rec["notes"] = (f"Chain-link gate, {W:g} joint to joint ({W / FT:g} ft): place between two ParkChainLinkPost at "
                          f"x = -{hx:g} and +{hx:g} from its pivot; no posts of its own (hinge bands wrap the -X post, the "
                          f"fork latch wraps the +X post). Pivot = bottom centre on the fence line. Leaf = {name}_Leaf "
                          f"(one kept part, non-colliding, moves): round-pipe frame {sx1 - sx0 + 2 * fr:.2f} wide, z "
                          f"{z0 - fr:.2f}-{z1 + fr:.2f}, fabric, mid rail. HINGE: vertical pin axis at x = {ax - cx:+.2f}, "
                          f"y = {0 - cy:+.2f} from the pivot, hinges at z 1.0 and 4.9. Opens toward +Y (positive angle "
                          f"about Z, ~100 deg); ground stop on the +Y side at the latch end. Fork latch at z {lz}.")


# ------------------------------------------------------------------ swing set
def swing_set(lib, name="SwingSet4Bay"):
    TOP, BR = 12.0, 0.25
    XA = 15.9                # A-frame apex x
    YF = 4.35                # foot y
    LR = 0.17                # leg radius
    seats = (-12.0, -4.0, 4.0, 12.0)
    with lib.asset(name, category=CAT_PLAY, collision="Default") as a:
        a.tube("Beam", (-16.25, 0, TOP), (16.25, 0, TOP), BR, BR, "pkp_green", seg=12)
        for s in (-1, 1):
            a.lathe(f"BeamCap{s}", [(0, 0), (BR + 0.03, 0), (BR + 0.03, 0.08), (BR - 0.03, 0.2), (0, 0.24)],
                    "blk_metal", seg=10, loc=(s * 16.24, 0, TOP), rot=rot_to((s, 0, 0)))
            apex = Vector((s * XA, 0, TOP))
            for sy in (-1, 1):
                foot = Vector((s * XA, sy * YF, 0.0))
                top = foot.lerp(apex, 11.3 / TOP)
                a.tube(f"Leg{s}{sy}", foot + Vector((0, 0, 0.06)), top, LR, LR, "pkp_green", seg=10)
                a.rbox(f"FootPlate{s}{sy}", (foot.x - 0.32, foot.y - 0.32, 0.0), (foot.x + 0.32, foot.y + 0.32, 0.07),
                       "blk_metal", bev=0.025)
            # cast A-frame fitting: wraps the beam end, both legs run up into it
            pts = []
            for dx in (-0.32, 0.32):
                for y, z in ((-1.05, 10.85), (1.05, 10.85), (-0.42, TOP + 0.05), (0.42, TOP + 0.05), (-0.24, TOP + 0.34),
                             (0.24, TOP + 0.34)):
                    pts.append((s * XA + dx, y, z))
            hull(a, f"Fitting{s}", pts, "blk_metal", bev=0.05, seg=1)
        # hangers (fixed): clamp round the beam with an ear below; the swing pivots on the ear bolt
        PZ = TOP - 0.52          # hanger bolt (swing axis) height
        for i, xs in enumerate(seats):
            for d in (-1.0, 1.0):
                x = xs + d
                hull(a, f"Hanger{i}{d}", [(x + dx, y, z) for dx in (-0.12, 0.12) for y, z in
                                         ((-0.3, TOP - 0.1), (0.3, TOP - 0.1), (-0.3, TOP + 0.31), (0.3, TOP + 0.31),
                                          (-0.1, PZ - 0.12), (0.1, PZ - 0.12))], "steel_dk", bev=0.03, seg=1)
                a.tube(f"HangerBolt{i}{d}", (x - 0.15, 0, PZ), (x + 0.15, 0, PZ), 0.045, 0.045, "steel", seg=4)
        # seats: belt seat + coated chain (one kept part each)
        z_seat = 2.75
        for i, xs in enumerate(seats):
            n = i + 1
            parts = []
            sag = lambda u: z_seat + 0.42 * (abs(u) / 1.2) ** 2  # noqa: E731
            path = [(xs + u, 0, sag(u)) for u in [-1.2 + 2.4 * j / 6 for j in range(7)]]
            parts.append(bar(a, f"Seat{n}", path, (0.85, 0.12), "rubber", hint=(0, 0, 1), corner=0.05, cseg=1,
                             cap=0.025, keep=True))
            for d in (-1.0, 1.0):
                x = xs + d
                zc = sag(d)
                parts.append(a.rbox(f"Seat{n}Clip{d}", (x - 0.11, -0.3, zc - 0.05), (x + 0.11, 0.3, zc + 0.22),
                                    "rubber", bev=0.04, keep=True))
                # coated chain from the hanger bolt to the clip: links alternate between the XZ plane (rings) and
                # the YZ plane (seen edge-on from the front: a flat bar)
                bm = bmesh.new()
                pitch, LL, LW, wr = 0.5, 0.64, 0.26, 0.045
                z = PZ - 0.02
                k = 0
                ztop_clip = zc + 0.2
                z_sleeve = 6.2
                while z - LL > z_sleeve - 0.3:
                    c = Vector((x, 0, z - LL / 2))
                    if k % 2 == 0:
                        cl = [c + Vector((0, 0, LL / 2)), c + Vector((LW / 2, 0, 0)), c + Vector((0, 0, -LL / 2)),
                              c + Vector((-LW / 2, 0, 0))]
                        ring_loop(bm, cl, Vector((0, 1, 0)), wr, 3)
                    k += 1
                    z -= pitch
                parts.append(a._finish(f"Seat{n}Chain{d}", bm, "rubber", keep=True))
                z = PZ - 0.02
                for kk in range(k):
                    if kk % 2 == 1:
                        parts.append(strut(a, f"Seat{n}Link{d}_{kk}", [(x, 0, z - 0.02), (x, 0, z - LL + 0.02)],
                                           wr * 2.2, LW, "rubber", hint=(0, 1, 0), keep=True))
                    z -= pitch
                # pinch-proof grip sleeve over the lower chain, from the clip up into the last link
                parts.append(a.tube(f"Seat{n}Sleeve{d}", (x, 0, ztop_clip - 0.05), (x, 0, z + pitch - LL + 0.2),
                                    0.085, 0.075, "rubber", seg=6, keep=True))
            ob = parts[0]
            join_parts(a, parts)
            ob.name = ob.data.name = f"{name}_Seat{n}"
            ob["collide"] = False
        a.rec["notes"] = (f"Commercial 4-seat swing set, 33 long, top beam (r {BR}) at z {TOP}, A-frame ends with legs "
                          f"spreading {2 * YF:.1f} deep, cast fittings, bolted foot plates. Seats = {name}_Seat1..4 "
                          f"(kept, non-colliding, belt seat + plastisol-coated chain in one mesh, black) at x = "
                          f"{', '.join(f'{s:+g}' for s in seats)} from the pivot, seat top ~{z_seat + 0.06:.2f}. SWING AXIS: "
                          f"each seat rotates about the X axis through y = 0, z = {PZ:.2f} (the hanger bolts, 2.0 apart). "
                          f"Front/back are symmetric; swings travel along Y.")


# ------------------------------------------------------------------ play structure
def guard(a, tag, p0, p1, zdeck, panel_sw="pkp_sand"):
    """Guard between two points on a deck edge: plastic panel between steel top / bottom rails."""
    p0, p1 = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
    d = (p1 - p0)
    L = d.length
    t = d.normalized()
    c = (p0 + p1) / 2
    ang = math.atan2(t.y, t.x)
    a.rbox(f"Panel{tag}", (c.x - L / 2, c.y - 0.06, zdeck + 0.4), (c.x + L / 2, c.y + 0.06, zdeck + 3.7), panel_sw,
           bev=0.05, seg=1, rot=(0, 0, 0))
    ob = a.parts[-1]
    if abs(ang) > 1e-3:
        ob.rotation_euler = (0, 0, ang)
    a.tube(f"GuardTop{tag}", p0 + Vector((0, 0, zdeck + 3.75)), p1 + Vector((0, 0, zdeck + 3.75)), 0.1, 0.1, "pkp_green",
           seg=6)


def ps_post(a, tag, x, y, ztop, cap=True):
    a.tube(f"Post{tag}", (x, y, 0), (x, y, ztop), 0.25, 0.25, "pkp_green", seg=8 if not cap else 7)
    if cap:
        a.lathe(f"PostCap{tag}", [(0, 0), (0.29, 0), (0.29, 0.1), (0, 0.24)], "pkp_olive", seg=7,
                loc=(x, y, ztop - 0.02))


def play_structure(lib, name="PlayStructureA"):
    ZL, ZH = 3.75, 6.0
    GUARD = 4.0
    with lib.asset(name, category=CAT_PLAY, collision="PreciseConvexDecomposition") as a:
        # --- decks (perforated plastisol steel), edge channels in green
        decks = (("Low", (-10.5, -4.5), (2.85, 4.5), ZL), ("High", (5.25, 0.0), (14.25, 9.0), ZH))
        for tag, (x0, y0), (x1, y1), z in decks:
            a.rbox(f"Deck{tag}", (x0, y0, z - 0.2), (x1, y1, z), "pkp_deck", bev=0.05)
            a.rbox(f"DeckRim{tag}", (x0 + 0.05, y0 + 0.05, z - 0.42), (x1 - 0.05, y1 - 0.05, z - 0.18), "pkp_green",
                   bev=0.04)
        # transfer stairs low -> high (risers 0.75)
        for k, (x0, x1, z) in enumerate(((2.85, 4.05, 4.5), (4.05, 5.25, 5.25))):
            a.rbox(f"TransferTread{k}", (x0, 0.3, z - 0.18), (x1 + 0.02, 4.2, z), "pkp_deck", bev=0.04)
        for y in (0.22, 4.28):
            hull(a, f"TransferStringer{y}", [(x, y + dy, z) for dy in (-0.08, 0.08) for x, z in
                                             ((2.7, ZL - 0.45), (2.7, ZL + 0.05), (5.4, ZH - 0.45), (5.4, ZH + 0.05))],
                 "pkp_green", bev=0.03, seg=1)
        # ground stairs to the low deck (west), 4 treads of 1.125, risers 0.75
        for k in range(4):
            x0 = -15.0 + k * 1.125
            z = 0.75 * (k + 1)
            a.rbox(f"GroundTread{k}", (x0, -2.1, z - 0.18), (x0 + 1.145, 2.1, z), "pkp_deck", bev=0.04)
        for y in (-2.15, 2.15):
            hull(a, f"GroundStringer{y}", [(x, y + dy, z) for dy in (-0.09, 0.09) for x, z in
                                           ((-15.0, 0.0), (-14.4, 0.0), (-15.0, 0.95), (-10.5, ZL + 0.05),
                                            (-10.3, ZL - 0.45))], "pkp_green", bev=0.03, seg=1)
            # handrail: short post at the foot, rail up to the deck entrance posts
            a.tube(f"HandPost{y}", (-14.6, y * 1.12, 0.0), (-14.6, y * 1.12, 3.0), 0.13, 0.13, "pkp_green", seg=6)
            a.lathe(f"HandPostCap{y}", [(0, 0), (0.16, 0), (0.16, 0.06), (0.1, 0.12), (0, 0.14)], "pkp_olive", seg=6,
                    loc=(-14.6, y * 1.12, 2.98))
            pipe(a, f"HandRail{y}", [(-14.6, y * 1.12, 2.7), (-10.5, y * 1.12, ZL + 2.75), (-10.25, y * 1.12, ZL + 2.75)],
                 0.09, "pkp_green", fillet=0.3, seg=6, arc=1)
        # --- posts
        H_POSTS = ((5.5, 0.25), (14.0, 0.25), (5.5, 8.7), (14.0, 8.7))
        for i, (x, y) in enumerate(H_POSTS):
            ps_post(a, f"H{i}", x, y, 12.45, cap=False)
        GZ_L, GZ_H = ZL + GUARD + 0.2, ZH + GUARD + 0.2
        L_POSTS = [(x, y) for x in (-10.25, -7.0, -2.0, 2.6) for y in (-4.25, 4.25)] + [(-10.25, -2.35), (-10.25, 2.35),
                                                                                         (2.6, 0.0)]
        for i, (x, y) in enumerate(L_POSTS):
            ps_post(a, f"L{i}", x, y, GZ_L)
        for i, (x, y) in enumerate(((5.5, 4.5), (14.0, 1.6), (14.0, 7.4), (7.25, 8.7), (12.25, 8.7))):
            ps_post(a, f"G{i}", x, y, GZ_H)
        # --- guards: low deck
        guard(a, "LN1", (-10.25, -4.25), (-7.0, -4.25), ZL)
        guard(a, "LN2", (-2.0, -4.25), (2.6, -4.25), ZL)
        guard(a, "LS1", (-10.25, 4.25), (-7.0, 4.25), ZL)
        guard(a, "LS2", (-7.0, 4.25), (-2.0, 4.25), ZL, panel_sw="pkp_olive")
        guard(a, "LS3", (-2.0, 4.25), (2.6, 4.25), ZL)
        guard(a, "LW1", (-10.25, -4.25), (-10.25, -2.35), ZL)
        guard(a, "LW2", (-10.25, 2.35), (-10.25, 4.25), ZL)
        guard(a, "LE1", (2.6, -4.25), (2.6, 0.0), ZL)
        # high deck
        guard(a, "HN", (5.5, 0.25), (14.0, 0.25), ZH, panel_sw="pkp_olive")
        guard(a, "HW", (5.5, 4.5), (5.5, 8.7), ZH)
        guard(a, "HE1", (14.0, 0.25), (14.0, 1.6), ZH)
        guard(a, "HE2", (14.0, 7.4), (14.0, 8.7), ZH)
        guard(a, "HS1", (5.5, 8.7), (7.25, 8.7), ZH)
        guard(a, "HS2", (12.25, 8.7), (14.0, 8.7), ZH)
        # porthole rings on the two olive panels
        for tag, p, n in (("LS2", (-4.5, 4.25 - 0.07, ZL + 1.95), (0, -1, 0)), ("HN", (9.75, 0.25 - 0.07, ZH + 1.95),
                                                                              (0, -1, 0))):
            torus(a, f"Porthole{tag}", p, n, 0.7, 0.08, "pkp_sand", seg=12, sides=3)
        # slide entry: sit-down bar over the opening (slide bed x 7.5..12 at the +Y edge)
        a.tube("SlideBar", (7.25, 8.7, ZH + 3.3), (12.25, 8.7, ZH + 3.3), 0.1, 0.1, "pkp_green", seg=6)
        # --- roof over the high deck: four sloped panels to a finial, green fascia
        ez, rz = 12.4, 14.75
        x0, x1, y0, y1 = 4.9, 14.6, -0.35, 8.98
        hull(a, "Roof", [(x0, y0, ez), (x1, y0, ez), (x0, y1, ez), (x1, y1, ez), (x0, y0, ez + 0.2), (x1, y0, ez + 0.2),
                         (x0, y1, ez + 0.2), (x1, y1, ez + 0.2), (9.75, 4.3, rz)], "pkp_olive", bev=0.06, seg=1)
        a.rbox("RoofRing", (x0 + 0.25, y0 + 0.25, ez - 0.3), (x1 - 0.25, y1 - 0.25, ez + 0.05), "pkp_green", bev=0.05)
        a.lathe("Finial", [(0, rz - 0.3), (0.3, rz - 0.2), (0.2, rz + 0.05), (0, rz + 0.25)], "pkp_green", seg=8,
                loc=(9.75, 4.3, 0))
        # --- climbing wall up the east side of the high deck (ground x 15.0 -> deck edge)
        y0w, y1w = 1.9, 7.1
        WX0 = 14.9
        wall = [(WX0, y, 0.0) for y in (y0w, y1w)] + [(14.45, y, 0.0) for y in (y0w, y1w)] + \
               [(14.3, y, ZH + 0.02) for y in (y0w, y1w)] + [(14.0, y, ZH + 0.02) for y in (y0w, y1w)]
        hull(a, "ClimbWall", wall, "pkp_stone", bev=0.05, seg=1)
        nrm = Vector((1.0, 0, (WX0 - 14.3) / ZH)).normalized()
        holds = ((2.6, 0.7, "pkp_terra"), (5.6, 1.1, "pkp_slate"), (3.6, 1.8, "pkp_slate"), (4.9, 2.4, "pkp_terra"),
                 (2.7, 3.1, "pkp_terra"), (6.1, 3.3, "pkp_slate"), (5.6, 4.6, "pkp_terra"),
                 (3.6, 5.3, "pkp_terra"))
        for i, (y, z, sw) in enumerate(holds):
            x = WX0 - (WX0 - 14.3) * z / ZH
            r = 0.2 + 0.05 * (i % 3)
            ob = a.lathe(f"Hold{i}", [(0, -0.02), (r, -0.02), (r * 0.75, r * 0.55), (0, r * 0.8)], sw,
                         seg=5, loc=(x, y, z), rot=rot_to(nrm))
            ob.scale = (1.0, 0.75 + 0.1 * (i % 2), 1.0)
        for y in (y0w - 0.08, y1w + 0.08):   # side frame rails along the wall edges
            a.tube(f"WallRail{y}", (WX0 - 0.1, y, 0.0), (14.2, y, ZH + 0.1), 0.1, 0.1, "pkp_green", seg=6)
        # --- arch climber (north) from the ground at y -9 up to the low deck edge
        arch = smooth_profile([(-8.8, 0.0), (-8.15, 1.6), (-6.9, 2.9), (-5.45, 3.62), (-4.5, 3.86)], 2)
        for x in (-6.65, -2.35):
            tube_path(a, f"ArchRail{x}", [(x, y, z) for y, z in arch], 0.12, "pkp_green", sides=6)
            pipe(a, f"ArchGrab{x}", [(x, -4.6, ZL), (x, -4.6, ZL + 2.0), (x, -4.25, ZL + 2.3)], 0.1, "pkp_green",
                 fillet=0.3, seg=6, arc=1)
            a.rbox(f"ArchFoot{x}", (x - 0.25, -9.0, 0.0), (x + 0.25, -8.55, 0.06), "pkp_green", bev=0.02)
        for k, idx in enumerate((1, 3, 5, 7)):
            ys, zs = arch[idx]
            a.tube(f"Rung{k}", (-6.62, ys, zs), (-2.38, ys, zs), 0.075, 0.075, "pkp_green", seg=6)
        # porch: low deck needs a step-free edge at the arch top; lip plate on the deck edge
        a.rbox("ArchLip", (-6.75, -4.62, ZL - 0.25), (-2.25, -4.45, ZL + 0.03), "pkp_green", bev=0.03)
        mirror_x(a)   # built with the high deck at +X; the installer maps Blender +X to world west, so mirror it
        lo, hi = asset_box(a)
        cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
        a.rec["notes"] = (f"Commercial play structure, footprint {hi.x - lo.x:.2f} x {hi.y - lo.y:.2f}, roof finial "
                          f"{hi.z:.2f}, pivot offset from the 30 x 18 layout centre ({cx:+.2f}, {cy:+.2f}). Blender coords "
                          f"from the pivot (installer maps Blender +X to world west, +Y to south): high deck top {ZH} at the "
                          f"(-X, +Y) corner (x -14.25..-5.25, y 0..9, roof), low deck top {ZL} (x -2.85..10.5, y -4.5..4.5), "
                          f"ground stairs at the +X end (x 10.5..15, 4 treads, risers 0.75), transfer stairs low -> high "
                          f"(risers 0.75), arch climber on the -Y side (y -9 -> -4.5), climbing wall at the -X end "
                          f"(x -14.25 -> -14.8). SLIDE OPENING: high deck +Y edge (y 9), clear x -12..-7.5: place "
                          f"SlideStraightA at rotation 0 with its pivot at (-9.75, 15.0, 0) from this pivot (its entry "
                          f"face on y = 9). Collision PreciseConvexDecomposition so decks and treads are walkable.")


# ------------------------------------------------------------------ slide
def slide(lib, name="SlideStraightA"):
    with lib.asset(name, category=CAT_PLAY, collision="PreciseConvexDecomposition") as a:
        slide_parts(a, name)


def slide_parts(a, name):
        ctrl = [(0.0, 6.0), (1.0, 6.0), (2.3, 5.5), (8.6, 1.75), (9.95, 1.05), (12.0, 0.92)]
        path = smooth_profile(ctrl, 3)
        # U-channel section (x, h): h measured along the bed normal, 0 = sliding surface
        sec = [(-1.62, 0.0), (1.62, 0.0), (1.8, 0.06), (1.86, 0.22), (1.86, 0.84), (1.96, 0.95), (2.15, 0.95),
               (2.25, 0.84), (2.25, -0.1), (2.15, -0.2), (-2.15, -0.2), (-2.25, -0.1), (-2.25, 0.84), (-2.15, 0.95),
               (-1.96, 0.95), (-1.86, 0.84), (-1.86, 0.22), (-1.8, 0.06)]
        bm = bmesh.new()
        loops = []
        n = len(path)
        for i, (y, z) in enumerate(path):
            y0, z0 = path[max(i - 1, 0)]
            y1, z1 = path[min(i + 1, n - 1)]
            t = Vector((0, y1 - y0, z1 - z0)).normalized()
            nv = Vector((0, -t.z, t.y))
            p = Vector((0, y, z))
            if i == 0 or i == n - 1:   # flat end faces (entry on the deck edge, run-out end)
                nv = Vector((0, 0, 1))
            loops.append([bm.verts.new(p + Vector((x, 0, 0)) + nv * h) for x, h in sec])
        m = len(sec)
        for l1, l2 in zip(loops, loops[1:]):
            for k in range(m):
                bm.faces.new((l1[k], l1[(k + 1) % m], l2[(k + 1) % m], l2[k]))
        bm.faces.new(loops[0])
        bm.faces.new(loops[-1][::-1])
        a._finish("Bed", bm, "pkp_sand", sharp=40)

        def bed_z(y):
            for (ya, za), (yb, zb) in zip(path, path[1:]):
                if ya <= y <= yb:
                    return za + (zb - za) * (y - ya) / (yb - ya)
            return path[-1][1]
        # entry: bolt flange under the lip on the deck edge, side rails looping over the walls
        a.rbox("Flange", (-2.0, 0.0, 5.3), (2.0, 0.1, 5.82), "pkp_green", bev=0.03)
        for x in (-1.5, -0.5, 0.5, 1.5):
            bolt(a, f"FlangeBolt{x}", (x, 0.1, 5.55), (0, 1, 0), r=0.05, sw="steel_dk")
        for s in (-1, 1):
            x = s * 2.05
            pipe(a, f"EntryRail{s}", [(x, 2.1, bed_z(2.1) + 0.9), (x, 1.75, 7.75), (x, 0.35, 7.75),
                                      (x, 0.1, 6.9)], 0.09, "pkp_green", fillet=0.35, seg=8, arc=3)
        # supports: two legs under the slope, two under the run-out, cross bars, foot plates
        for yl in (7.4, 11.2):
            zt = bed_z(yl) - 0.3
            for s in (-1, 1):
                x = s * 1.7
                a.tube(f"Leg{yl}{s}", (x, yl, 0.05), (x, yl, zt + 0.18), 0.12, 0.12, "pkp_green", seg=8)
                a.rbox(f"LegFoot{yl}{s}", (x - 0.22, yl - 0.22, 0.0), (x + 0.22, yl + 0.22, 0.06), "pkp_green", bev=0.02)
            a.rbox(f"LegBar{yl}", (-1.75, yl - 0.08, zt - 0.2), (1.75, yl + 0.08, zt + 0.04), "pkp_green", bev=0.03)
        lo, hi = asset_box(a)
        cy = (lo.y + hi.y) / 2
        a.rec["notes"] = (f"Straight slide, {hi.x - lo.x:.2f} wide, {hi.y - lo.y:.2f} long. Entry bed top 6.0 (high deck "
                          f"height) on the -Y face of the bbox, {cy - lo.y:.2f} from the pivot; ~30 deg run down +Y, "
                          f"flat run-out at ~0.95. Pivot = bottom centre of the footprint: put the pivot {cy - lo.y:.2f} "
                          f"south (+Y) of the deck edge, centred on the opening (PlayStructureA: pivot at (-9.75, 15.0)). "
                          f"Collision PreciseConvexDecomposition (so the bed is slidable, not a box).")


# ------------------------------------------------------------------ spring riders
def coil(a, role, r, z0, z1, turns, wr, sw):
    pts = []
    n = int(turns * 8)
    for k in range(n + 1):
        t = k / n
        ang = math.tau * turns * t
        z = z0 + wr + (z1 - z0 - 2 * wr) * t
        pts.append((r * math.cos(ang), r * math.sin(ang), z))
    return tube_path(a, role, pts, wr, sw, sides=6)


def rider_base(a, ztop=1.5):
    a.rbox("Plate", (-1.15, -1.15, 0.0), (1.15, 1.15, 0.1), "steel_dk", bev=0.04, seg=1)
    for x, y in ((-0.95, -0.95), (0.95, 0.95)):
        bolt(a, f"PlateBolt{x}{y}", (x, y, 0.1), (0, 0, 1), r=0.06, sw="steel")
    a.lathe("SpringSeatLo", [(0, 0.08), (0.6, 0.08), (0.6, 0.18), (0.5, 0.24), (0, 0.24)], "blk_metal", seg=14)
    coil(a, "Spring", 0.45, 0.16, ztop - 0.12, 4.5, 0.09, "pkp_slate")
    a.lathe("SpringSeatHi", [(0, ztop - 0.2), (0.6, ztop - 0.2), (0.6, ztop - 0.04), (0.42, ztop + 0.08),
                             (0, ztop + 0.12)], "blk_metal", seg=14)


def horse(lib, name="SpringRiderA"):
    with lib.asset(name, category=CAT_PLAY, collision="Hull") as a:
        rider_base(a, 1.65)
        M = aim((0, 1.55, 2.32), (0, -1, 0))   # body spine: local z -> world -Y, local y -> up
        body = [RR(0.0, 0.0, 0.0, -0.05), RR(0.3, 0.28, 0.25, 0.0), RR(0.5, 0.48, 0.45, 0.35), RR(0.56, 0.55, 0.5, 0.9),
                RR(0.54, 0.58, 0.5, 1.6), RR(0.53, 0.6, 0.5, 2.3), RR(0.45, 0.52, 0.42, 2.8), RR(0.26, 0.32, 0.25, 3.12),
                RR(0.0, 0.0, 0.0, 3.2)]
        loft(a, "Body", [s[:5] + (s[5] + 0.03 * (s[3] - 1.6) / 1.6,) + s[6:] for s in body], "pkp_chestnut", k=4,
             M=M)
        # neck up and forward from the chest, head forward-down to the muzzle
        neck = [RR(0.34, 0.42, 0.32, 0.0), RR(0.3, 0.38, 0.28, 0.6), RR(0.26, 0.33, 0.24, 1.15),
                RR(0.25, 0.32, 0.24, 1.3)]
        loft(a, "Neck", neck, "pkp_chestnut", k=4, cap0=True, cap1=True, M=aim((0, -0.9, 2.55), (0, -0.55, 1.0)))
        head = [RR(0.26, 0.3, 0.25, 0.0), RR(0.27, 0.32, 0.26, 0.3), RR(0.22, 0.27, 0.2, 0.75), RR(0.2, 0.22, 0.17, 0.95),
                RR(0.14, 0.15, 0.12, 1.05), RR(0.0, 0.0, 0.0, 1.08)]
        loft(a, "Head", head, "pkp_chestnut", k=4, cap0=True, M=aim((0, -1.42, 3.55), (0, -0.85, -0.45)))
        for s in (-1, 1):
            a.lathe(f"Ear{s}", [(0, 0), (0.09, 0), (0.07, 0.15), (0.0, 0.3)], "pkp_chestnut", seg=6,
                    loc=(s * 0.14, -1.45, 3.72), rot=(R(-15), R(s * 15), 0))
            a.lathe(f"Eye{s}", [(0, 0), (0.065, 0), (0.06, 0.03), (0, 0.05)], "black", seg=8,
                    loc=(s * 0.21, -1.82, 3.46), rot=rot_to((s, -0.4, 0.15)))
            a.lathe(f"Nostril{s}", [(0, 0), (0.05, 0), (0.04, 0.02), (0, 0.025)], "pkp_mane", seg=6,
                    loc=(s * 0.09, -2.35, 3.08), rot=rot_to((s * 0.4, -1, -0.2)))
        # mane: a raised dark strip down the back of the neck
        mane = [(0, -0.72 - 0.55 * t * 1.3 * 0.75, 2.82 + 1.0 * t * 1.3 * 0.72) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
        bar(a, "Mane", mane, (0.12, 0.22), "pkp_mane", hint=(0, 0.9, 0.45), corner=0.05, cseg=1)
        # tail: curved tapering strip out of the rump
        bar(a, "Tail", [(0, 1.45, 2.55), (0, 1.75, 2.45), (0, 1.92, 2.15), (0, 1.98, 1.8)],
            [(0.18, 0.2), (0.16, 0.18), (0.12, 0.14), (0.06, 0.08)], "pkp_mane", hint=(1, 0, 0), corner=0.04, cseg=1)
        # stylised legs (fore + hind) as tapered lofts, hooves
        for s in (-1, 1):
            for tag, y0, y1 in (("F", -0.75, -1.05), ("H", 0.85, 1.15)):
                p0 = Vector((s * 0.33, y0, 2.0))
                p1 = Vector((s * 0.4, y1, 1.15))
                d = p1 - p0
                loft(a, f"Leg{tag}{s}", [RR(0.15, 0.17, 0.14, 0.0), RR(0.12, 0.13, 0.11, d.length * 0.6),
                                         RR(0.1, 0.11, 0.09, d.length)], "pkp_chestnut", k=2, cap0=True, cap1=True,
                     M=aim(p0, d))
                a.lathe(f"Hoof{tag}{s}", [(0, -0.02), (0.13, -0.02), (0.12, 0.14), (0, 0.16)], "pkp_mane", seg=8,
                        loc=p1 - d.normalized() * 0.03, rot=rot_to(-d))
        # saddle seat (seat top ~2.75), handle bar through the neck, footrests through the belly
        bar(a, "Saddle", [(0, 0.55, 2.9), (0, 0.15, 2.88), (0, -0.25, 2.92), (0, -0.48, 3.04)],
            [(0.95, 0.12), (1.0, 0.12), (0.95, 0.12), (0.6, 0.12)], "black", hint=(0, 0, 1), corner=0.06, cseg=2)
        a.tube("HandleBar", (-0.62, -1.15, 3.15), (0.62, -1.15, 3.15), 0.06, 0.06, "steel", seg=8)
        for s in (-1, 1):
            a.tube(f"Grip{s}", (s * 0.34, -1.15, 3.15), (s * 0.7, -1.15, 3.15), 0.085, 0.085, "rubber", seg=6,
                   cap_round=0.5)
            a.tube(f"FootPeg{s}", (s * 0.4, -0.25, 1.75), (s * 0.92, -0.25, 1.75), 0.07, 0.07, "steel", seg=8)
            a.tube(f"FootPad{s}", (s * 0.58, -0.25, 1.75), (s * 0.95, -0.25, 1.75), 0.1, 0.1, "rubber", seg=6,
                   cap_round=0.4)
        a.rec["notes"] = ("Spring rider, stylised horse (original design): chestnut body on a slate coil spring, bolted "
                          "ground plate, black saddle (top ~2.95), steel handle bar with rubber grips through the neck, "
                          "rubber footrests. Faces -Y. Static mesh (the spring can be faked by tilting the body in code).")


def frog(lib, name="SpringRiderB"):
    with lib.asset(name, category=CAT_PLAY, collision="Hull") as a:
        rider_base(a, 1.45)
        M = aim((0, 1.45, 2.05), (0, -1, 0))
        body = [RR(0.0, 0.0, 0.0, -0.05), RR(0.4, 0.25, 0.25, 0.0), RR(0.75, 0.45, 0.42, 0.4), RR(0.88, 0.55, 0.52, 1.1),
                RR(0.9, 0.6, 0.55, 1.8), RR(0.9, 0.62, 0.55, 2.3), RR(0.8, 0.55, 0.5, 2.7), RR(0.55, 0.38, 0.36, 2.95),
                RR(0.0, 0.0, 0.0, 3.0)]
        loft(a, "Body", [s[:5] + (s[5] + 0.18 * max(0.0, (s[3] - 1.4) / 1.6),) + s[6:] for s in body], "pkp_frog", k=4,
             M=M)
        # pale belly / jaw underneath the front
        loft(a, "Belly", [RR(0.0, 0.0, 0.0, 1.1), RR(0.6, 0.3, 0.3, 1.2), RR(0.75, 0.4, 0.38, 2.2),
                          RR(0.55, 0.3, 0.3, 2.85), RR(0.0, 0.0, 0.0, 2.95)], "pkp_frog_lt", k=4,
             M=aim((0, 1.45, 1.9), (0, -1, 0)))
        # big eyes on top of the head: green lids, pale eyeballs, black pupils
        for s in (-1, 1):
            p = Vector((s * 0.48, -1.05, 2.7))
            a.lathe(f"EyeLid{s}", [(0, -0.1), (0.3, -0.1), (0.34, 0.1), (0.28, 0.28), (0, 0.36)],
                    "pkp_frog", seg=9, loc=p)
            a.lathe(f"EyeBall{s}", [(0, 0), (0.2, 0), (0.22, 0.1), (0.16, 0.2), (0, 0.24)],
                    "paint_w", seg=8, loc=p + Vector((s * 0.03, -0.17, 0.1)), rot=rot_to((s * 0.3, -1, 0.35)))
            a.lathe(f"Pupil{s}", [(0, 0), (0.1, 0), (0.09, 0.04), (0, 0.06)], "black", seg=8,
                    loc=p + Vector((s * 0.06, -0.37, 0.18)), rot=rot_to((s * 0.3, -1, 0.35)))
        # wide mouth line round the front
        mouth = [(s * 0.78 * math.sin(t), -1.25 - 0.28 * math.cos(t), 2.08 + 0.05 * math.cos(t))
                 for s, t in [(1, R(a_)) for a_ in (-80, -40, 0, 40, 80)]]
        bar(a, "Mouth", mouth, (0.05, 0.05), "pkp_mane", hint=(0, 0, 1), corner=0.02, cseg=1)
        # folded back legs (big thighs at the rear sides) and front legs with webbed feet
        for s in (-1, 1):
            loft(a, f"Thigh{s}", [RR(0.0, 0.0, 0.0, -0.05), RR(0.2, 0.24, 0.2, 0.0), RR(0.3, 0.36, 0.3, 0.4),
                                  RR(0.3, 0.38, 0.3, 0.95), RR(0.2, 0.26, 0.2, 1.3), RR(0.0, 0.0, 0.0, 1.35)],
                 "pkp_frog", k=4, M=aim((s * 0.78, 1.25, 1.9), (0, -1, 0.15)))
            loft(a, f"Shin{s}", [RR(0.16, 0.1, 0.09, 0.0), RR(0.14, 0.09, 0.08, 0.8), RR(0.2, 0.05, 0.05, 1.05)],
                 "pkp_frog", k=2, cap0=True, cap1=True, M=aim((s * 0.95, 0.75, 1.68), (0, -1, -0.12)))
            p0, p1 = Vector((s * 0.6, -1.0, 1.85)), Vector((s * 0.82, -1.35, 1.25))
            d = p1 - p0
            loft(a, f"Arm{s}", [RR(0.14, 0.14, 0.13, 0.0), RR(0.11, 0.11, 0.1, d.length)], "pkp_frog", k=2, cap0=True,
                 cap1=True, M=aim(p0, d))
            a.rbox(f"Foot{s}", (s * 0.82 - 0.2, -1.62, 1.18), (s * 0.82 + 0.2, -1.22, 1.28), "pkp_frog", bev=0.04,
                   seg=1, taper=(0.8, 0.85))
        # seat on the back, handle bar out of the head sides, footrests
        bar(a, "Saddle", [(0, 0.75, 2.62), (0, 0.3, 2.6), (0, -0.15, 2.66), (0, -0.4, 2.8)],
            [(1.0, 0.12), (1.05, 0.12), (1.0, 0.12), (0.7, 0.12)], "black", hint=(0, 0, 1), corner=0.06, cseg=2)
        a.tube("HandleBar", (-0.95, -0.62, 2.75), (0.95, -0.62, 2.75), 0.06, 0.06, "steel", seg=8)
        for s in (-1, 1):
            a.tube(f"Grip{s}", (s * 0.75, -0.62, 2.75), (s * 1.12, -0.62, 2.75), 0.085, 0.085, "rubber", seg=6,
                   cap_round=0.5)
            a.tube(f"FootPeg{s}", (s * 0.75, 0.05, 1.7), (s * 1.12, 0.05, 1.7), 0.07, 0.07, "steel", seg=8)
            a.tube(f"FootPad{s}", (s * 0.88, 0.05, 1.7), (s * 1.18, 0.05, 1.7), 0.1, 0.1, "rubber", seg=6,
                   cap_round=0.4)
        a.rec["notes"] = ("Spring rider, stylised frog (original design): squat green body with a pale belly, big eyes, "
                          "folded back legs, on a slate coil spring and bolted ground plate; black seat (top ~2.65), handle "
                          "bar with rubber grips across the head, rubber footrests. Faces -Y.")


# ------------------------------------------------------------------ dog water fountain
def dog_fountain(lib, name="DogWaterFountain"):
    with lib.asset(name, category=CAT_DOG, collision="Hull") as a:
        py = 0.4                                     # pedestal centre y (dog bowl in front)
        a.rbox("Plinth", (-0.9, py - 0.9, 0.0), (0.9, py + 0.9, 0.22), "pkp_green", bev=0.05, seg=2)
        a.lathe("Column", [(0, 0.2), (0.62, 0.2), (0.58, 0.35), (0.46, 0.5), (0.42, 2.6), (0.4, 3.6),
                           (0.46, 3.85), (0.0, 3.9)], "pkp_green", seg=12, loc=(0, py, 0))
        for k in range(8):                           # cast flutes / ribs up the shaft
            ang = math.tau * k / 8 + math.pi / 8
            x, y = math.cos(ang), math.sin(ang)
            a.rbox(f"Rib{k}", (-0.05, -0.05, 0.6), (0.05, 0.05, 3.5), "pkp_green", bev=0.02, rot=(0, 0, ang))
            ob = a.parts[-1]
            ob.location = (x * 0.415, py + y * 0.415, 2.05)
        a.lathe("Bowl", [(0.0, 3.85), (0.45, 3.86), (0.72, 4.02), (0.84, 4.24), (0.88, 4.46),
                         (0.84, 4.5), (0.76, 4.42), (0.62, 4.28), (0.12, 4.2), (0.0, 4.2)], "steel",
                seg=16, loc=(0, py, 0))
        a.lathe("Drain", [(0, 4.19), (0.1, 4.19), (0.1, 4.22), (0, 4.22)], "steel_dk", seg=10, loc=(0, py, 0))
        a.lathe("Bubbler", [(0, 4.2), (0.1, 4.2), (0.09, 4.36), (0.06, 4.44), (0, 4.47)], "chrome",
                seg=8, loc=(0, py + 0.2, 0))
        a.lathe("Button", [(0, 0), (0.13, 0), (0.13, 0.08), (0.1, 0.11), (0, 0.11)], "chrome", seg=12,
                loc=(0, py - 0.8, 4.15), rot=rot_to((0, -1, 0)))
        a.rbox("ButtonBoss", (-0.18, py - 0.82, 4.0), (0.18, py - 0.55, 4.3), "steel", bev=0.04)
        # dog bowl at the foot (front), on a bracket out of the plinth, with its own spout and foot pedal
        dy = py - 1.25
        a.lathe("DogBowl", [(0.0, 0.0), (0.45, 0.0), (0.56, 0.18), (0.6, 0.42), (0.57, 0.46),
                            (0.5, 0.36), (0.12, 0.26), (0.0, 0.26)], "steel", seg=18, loc=(0, dy, 0))
        a.rbox("DogBowlArm", (-0.18, dy + 0.3, 0.02), (0.18, py - 0.45, 0.24), "pkp_green", bev=0.04)
        pipe(a, "DogSpout", [(0, py - 0.4, 1.35), (0, py - 0.9, 1.35), (0, py - 1.05, 1.05)], 0.06, "chrome",
             fillet=0.15, seg=8, arc=3)
        a.lathe("DogSpoutBoss", [(0, 0), (0.12, 0), (0.12, 0.1), (0, 0.1)], "chrome", seg=10,
                loc=(0, py - 0.38, 1.35), rot=rot_to((0, -1, 0)))
        a.rbox("Pedal", (0.45, py - 1.05, 0.0), (0.85, py - 0.45, 0.12), "blk_metal", bev=0.03)
        a.rbox("PedalArm", (0.55, py - 0.5, 0.02), (0.75, py - 0.25, 0.16), "blk_metal", bev=0.02)
        # access panel on the back of the column
        a.rbox("AccessPanel", (-0.22, py + 0.36, 1.0), (0.22, py + 0.46, 1.8), "pkp_green", bev=0.03)
        for z in (1.08, 1.72):
            bolt(a, f"PanelBolt{z}", (0, py + 0.46, z), (0, 1, 0), r=0.04, sw="steel_dk")
        lo, hi = asset_box(a)
        cy = (lo.y + hi.y) / 2
        a.rec["notes"] = (f"Pedestal drinking fountain for a dog run: green cast column, stainless people bowl (rim 4.5) "
                          f"with a bubbler and a front push button, stainless dog bowl at the foot (front, -Y) with its own "
                          f"spout and a foot pedal. Column centre at y {py - cy:+.2f} from the pivot.")


# ------------------------------------------------------------------ dog bag station
DOG = [(0.16, 0.48), (0.08, 0.62), (0.04, 0.64), (0.06, 0.58), (0.13, 0.42), (0.15, 0.28), (0.17, 0.02), (0.27, 0.02),
       (0.27, 0.24), (0.64, 0.24), (0.66, 0.02), (0.76, 0.02), (0.78, 0.32), (0.84, 0.5), (0.97, 0.53), (0.99, 0.6),
       (0.88, 0.7), (0.84, 0.8), (0.78, 0.68), (0.7, 0.5)]


def bag_station(lib, name="DogBagStation"):
    with lib.asset(name, category=CAT_DOG, collision="Box") as a:
        ph = 0.16
        a.rbox("Post", (-ph, -ph, 0.0), (ph, ph, 5.85), "pkp_green", bev=0.04)
        a.rbox("PostCap", (-ph - 0.04, -ph - 0.04, 5.83), (ph + 0.04, ph + 0.04, 6.0), "pkp_green", bev=0.03,
               taper=(0.7, 0.7))
        a.rbox("BaseFlange", (-0.38, -0.38, 0.0), (0.38, 0.38, 0.06), "pkp_green", bev=0.02)
        for x, y in ((-0.28, -0.28), (0.28, -0.28), (-0.28, 0.28), (0.28, 0.28)):
            bolt(a, f"BaseBolt{x}{y}", (x, y, 0.06), (0, 0, 1), r=0.04, sw="steel_dk")
        # sign plate at the top: white plate, green border, black dog symbol
        fy = -ph
        a.rbox("SignBack", (-0.55, fy - 0.06, 4.95), (0.55, fy + 0.01, 5.8), "pkp_green", bev=0.025)
        a.rbox("SignFace", (-0.49, fy - 0.08, 5.01), (0.49, fy - 0.05, 5.74), "paint_w", bev=0.01)
        sx, sz, x0, z0 = 0.78, 0.78, -0.39, 5.08
        flat2d(a, "DogSymbol", [(x0 + px * sx, z0 + pz * sz) for px, pz in DOG], fy - 0.07, fy - 0.1, "black",
               back=False)
        # bag dispenser box: sloped top, door seam, lock, bag slot with a bag tab
        bz0, bz1 = 3.55, 4.6
        hull(a, "Dispenser", [(x, y, z) for x in (-0.45, 0.45) for y, z in
                              ((fy - 0.5, bz0), (fy + 0.03, bz0), (fy - 0.5, bz1 - 0.1), (fy + 0.03, bz1 + 0.05))], "pkp_green",
             bev=0.04, seg=1)
        a.rbox("DoorSeam", (-0.38, fy - 0.52, bz0 + 0.25), (0.38, fy - 0.49, bz1 - 0.18), "blk_metal", bev=0.008)
        a.lathe("Lock", [(0, 0), (0.06, 0), (0.06, 0.04), (0, 0.05)], "chrome", seg=8,
                loc=(0.25, fy - 0.52, bz1 - 0.3), rot=rot_to((0, -1, 0)))
        a.rbox("Slot", (-0.3, fy - 0.45, bz0 - 0.03), (0.3, fy - 0.12, bz0 + 0.01), "black", bev=0.01)
        a.rbox("BagTab", (-0.12, fy - 0.33, bz0 - 0.28), (0.12, fy - 0.31, bz0 + 0.0), "black", bev=0.005)
        # small lidded waste bin on the post: bracket, open-top body, lid (kept, hinged at the back)
        wz0, wz1 = 1.6, 2.95
        bucket(a, "Bin", "blk_metal", 0.42, 0.33, 0.45, 0.36, 0.1, 0.12, wz1 - wz0, 0.04, 0.06, ease=0.05, bead=0.03,
               M=at(0, fy - 0.37, wz0), k=3)
        for z in (wz0 + 0.25, wz1 - 0.3):
            a.rbox(f"BinBracket{z}", (-0.25, fy - 0.05, z - 0.08), (0.25, fy + 0.02, z + 0.08), "pkp_green", bev=0.02)
            a.rbox(f"PostBand{z}", (-ph - 0.03, -ph - 0.03, z - 0.08), (ph + 0.03, ph + 0.03, z + 0.08), "pkp_green",
                   bev=0.02)
        lid = a.rbox("Lid", (-0.5, fy - 0.8, wz1 + 0.01), (0.5, fy + 0.0, wz1 + 0.1), "pkp_green", bev=0.03, seg=1,
                     keep=True)
        lip = a.rbox("LidLip", (-0.5, fy - 0.8, wz1 - 0.08), (0.5, fy - 0.74, wz1 + 0.08), "pkp_green", bev=0.02,
                     keep=True)
        knob = a.rbox("LidPull", (-0.15, fy - 0.86, wz1 - 0.02), (0.15, fy - 0.78, wz1 + 0.06), "pkp_green", bev=0.02,
                      keep=True)
        join_parts(a, [lid, lip, knob])
        a.tube("LidHinge", (-0.42, fy - 0.02, wz1 + 0.04), (0.42, fy - 0.02, wz1 + 0.04), 0.04, 0.04, "steel_dk", seg=8)
        no_collide(a, "Lid", "BagTab")
        lo, hi = asset_box(a)
        cy = (lo.y + hi.y) / 2
        a.rec["notes"] = (f"Dog-waste bag station: 6-high green post (centre at y {0 - cy:+.2f} from the pivot), dog sign "
                          f"plate (z 4.95-5.8), bag dispenser with a bag tab (z {bz0}-{bz1}), small lidded bin (z "
                          f"{wz0}-{wz1}) on the front (-Y). Lid = {name}_Lid (kept, non-colliding): hinge line along X at "
                          f"y = {fy - 0.02 - cy:+.2f}, z = {wz1 + 0.04:.2f}; rotate about X so the front lifts (~100 deg) "
                          f"to empty the bin.")


if __name__ == "__main__":
    if os.environ.get("PKP_DEBUG"):   # per-part triangle tally (review aid)
        import re
        import lib_common
        _merge = lib_common.merge_by_swatch

        def _tally(asset):
            tot = {}
            for ob in asset.parts:
                key = re.sub(r"[-0-9._]+", "", ob.name.split("_", 1)[1])
                tot[key] = tot.get(key, 0) + sum(len(p.vertices) - 2 for p in ob.data.polygons)
            print("TALLY", asset.name, sorted(tot.items(), key=lambda kv: -kv[1])[:14])
            return _merge(asset)
        lib_common.merge_by_swatch = _tally
    lib = Library("gen_park_play")
    for n_ft in (1, 2, 4, 8, 16):
        play_fence_run(lib, f"ParkPlayFence{n_ft}", n_ft * FT)
    play_fence_post(lib)
    play_gate(lib)
    for n_ft in (1, 2, 4, 8, 16):
        chain_link_run(lib, f"ParkChainLink{n_ft}", n_ft * FT)
    chain_link_post(lib)
    chain_link_gate(lib)
    swing_set(lib)
    play_structure(lib)
    slide(lib)
    horse(lib)
    frog(lib)
    dog_fountain(lib)
    bag_station(lib)
    lib.finish()
