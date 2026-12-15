"""Y4 fences: privacy fence runs (8 / 12 / 16), posts, gate; white picket run, post, gate (ASSET_LIB.md 4, Y4).

Sources: old Suburban House HouseYard.py fence_run() / build_fence(): privacy fence 6 high, boards 0.95 wide with a
0.07 gap, 0.15 thick on the street side, two rails (z 1.2 and 4.9, 0.45 high) behind them, 0.5 square posts to 6.3
with a cap, a top cap board, gate 4.8 wide with two rails, a Z brace, strap hinges and a latch. Colours fence
A8774C / fence2 9A6C44 / post 8A6140. The old house has only the privacy style; the white picket style is added for
a front yard.

Brief
- Seen from the yard at standing height (avatar ~5): the board face is the street side (-Y), posts + rails on the back.
- Modular: a run is a row of boards BETWEEN post centres. Snap length = post centre to post centre = the run length
  (8 / 12 / 16 privacy, 8 / 16 picket). Chain runs by placing the next run's pivot exactly L further along X. The two
  coincident end posts are identical, so the overlap is invisible (delete one if you care).
- Pivot: bottom centre of the asset bounding box. Runs along X, boards on -Y. The post centreline is NOT at y = 0
  (boards stick out the front); each run's notes give the offset, use it to line runs up with a Y position.
- Privacy: height 6 (top cap board), posts 6.3 + cap 6.5. Picket: height 3.2, posts 3.5.
- Budget: <= 2,500 tris per 8-stud section.
"""

import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R, bbox  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "fence_a": ("A8774C", 0.55, 0.0, "SmoothPlastic", 0),     # old fence
    "fence_b": ("9A6C44", 0.55, 0.0, "SmoothPlastic", 0),     # old fence2 (every 3rd board, rails)
    "fence_post": ("8A6140", 0.55, 0.0, "SmoothPlastic", 0),  # old post
})

G = 0.07                       # privacy board gap
BW = 0.95                      # privacy board target width
H = 6.0                        # privacy top
PH = 6.3                       # privacy post top (cap sits on it)


def no_collide(a, *roles):
    for ob in a.parts:
        if any(ob.name.endswith("_" + r) for r in roles):
            ob["collide"] = False


def post(a, cx, cy, sx, sy, top, sw="fence_post", tag="P", cap=True):
    """Square post with a capped frustum top."""
    a.rbox(f"Post{tag}", (cx - sx / 2, cy - sy / 2, 0), (cx + sx / 2, cy + sy / 2, top), sw, bev=0.04, seg=1)
    if cap:
        a.rbox(f"PostCap{tag}", (cx - sx / 2 - 0.08, cy - sy / 2 - 0.08, top - 0.02),
               (cx + sx / 2 + 0.08, cy + sy / 2 + 0.08, top + 0.2), sw, bev=0.03, seg=1, taper=(0.62, 0.62))


def picket(a, role, x0, x1, y0, y1, z0, z1, tip, sw, bev=0.025):
    """Flat picket with a pointed (gabled) top, tip = height of the point above the shoulders."""
    xm = (x0 + x1) / 2
    zs = z1 - tip
    pts = [(x0, z0), (x1, z0), (x1, zs), (xm, z1), (x0, zs)]
    bm = bmesh.new()
    f = [bm.verts.new((x, y0, z)) for x, z in pts]
    b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(list(reversed(f)))
    bm.faces.new(b)
    for i in range(5):
        j = (i + 1) % 5
        bm.faces.new((f[j], f[i], b[i], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    return a._finish(role, bm, sw)


def layout(L, pitch_w, gap):
    """Board count N and width w so N boards + (N-1) gaps + one gap at the joints fill length L."""
    n = max(1, round(L / (pitch_w + gap)))
    w = (L - n * gap) / n
    return n, w


# ------------------------------------------------------------------ privacy fence
Y_BF, Y_BB = -0.30, -0.14           # board front / back
Y_RF, Y_RB = -0.16, 0.08            # rail front / back
PW = 0.5                            # post width


def privacy_panel(a, x0, x1, keep=False, prefix="", z1=H):
    """Boards, rails, cap board between x0 and x1 (post centres)."""
    L = x1 - x0
    n, w = layout(L, BW, G)
    for k in range(n):
        bx = x0 + G / 2 + k * (w + G)
        sw = "fence_b" if k % 3 == 0 else "fence_a"
        a.rbox(f"{prefix}Board{k}", (bx, Y_BF, 0.3), (bx + w, Y_BB, z1), sw, bev=0.02, seg=1, keep=keep)
    for z in (1.2, 4.9):
        a.rbox(f"{prefix}Rail{z}", (x0, Y_RF, z), (x1, Y_RB, z + 0.45), "fence_b", bev=0.025, seg=1, keep=keep)
    return n


def privacy_run(lib, name, L):
    with lib.asset(name, category="Fence", collision="Box") as a:
        bays = max(1, math.ceil(L / 8.001))
        xs = [-L / 2 + i * L / bays for i in range(bays + 1)]
        n = privacy_panel(a, -L / 2, L / 2)
        a.rbox("CapBoard", (-L / 2, -0.34, H), (L / 2, 0.0, H + 0.2), "fence_post", bev=0.03, seg=1)
        for x in xs:
            post(a, x, 0.0, PW, PW, PH)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        cy = (lo.y + hi.y) / 2
        a.rec["notes"] = (f"Privacy fence run, {n} boards, posts at both ends and every {L / bays:g}. SNAP LENGTH = {L:g} "
                          f"(post centre to post centre): chain runs by placing the next pivot {L:g} further along X "
                          f"(end posts coincide, identical). Post centreline is {-cy:+.3f} from the pivot in Y (pivot "
                          f"is the bbox centre; boards stick out the -Y/street side). Height 6 (cap board), posts 6.3 + cap. "
                          f"Old house: Fence_Back/Left/Right/ReturnLeft/ReturnRight (boards 0.95, gap 0.07, 0.15 thick).")


def end_post(lib, name="FenceEndPost"):
    with lib.asset(name, category="Fence", collision="Box") as a:
        post(a, 0, 0, PW, PW, PH)
        a.rec["notes"] = ("Single privacy post 0.5 x 0.5, 6.3 + cap (6.5). Use at the end of a run that stops without a "
                          "gate, or alone as a free-standing end. Centre of the post = pivot.")


def corner_post(lib, name="FenceCornerPost"):
    with lib.asset(name, category="Fence", collision="Box") as a:
        post(a, 0, 0, 0.72, 0.72, PH, tag="C")
        a.rbox("Collar", (-0.4, -0.4, 0.0), (0.4, 0.4, 0.28), "fence_post", bev=0.04, seg=1)
        a.rec["notes"] = ("Corner post for two privacy runs meeting at 90 degrees: 0.72 square so it stands proud of the "
                          "0.3 board faces on both sides and hides the board junction. Put the pivot on the corner, "
                          "run ends (post centre) on the pivot, one run along X and one along Y (rotate the run -90/90).")


def privacy_gate(lib, name="FenceGate", W=5.0):
    """Gate between two heavy posts at +-W/2. Leaf parts (Leaf, LeafRails, LeafHw) are kept separate for animating."""
    with lib.asset(name, category="Fence", collision="Box") as a:
        gp = 0.7
        hx = W / 2
        inner = hx - gp / 2
        lx0, lx1 = -inner + 0.03, inner - 0.07
        for sx in (-hx, hx):
            post(a, sx, 0, gp, gp, 6.4, tag="G" + ("L" if sx < 0 else "R"))
        # latch / hinge hardware on the posts: pintles on the hinge post (-X), keeper on the latch post (+X)
        ax, ay = lx0 - 0.0, -0.21        # hinge axis x, y
        for z in (1.4, 5.1):
            a.tube(f"Pintle{z}", (ax, ay, z - 0.22), (ax, ay, z + 0.22), 0.045, 0.045, "black", seg=8)
            a.rbox(f"PintlePlate{z}", (-hx + gp / 2 - 0.03, ay - 0.05, z - 0.07), (ax + 0.02, ay + 0.05, z + 0.07),
                   "black", bev=0.015)
        a.rbox("Keeper", (hx - gp / 2 - 0.2, Y_BF - 0.06, 3.1), (hx - gp / 2 + 0.14, Y_BF + 0.02, 3.5), "black", bev=0.02)
        # leaf (moving group)
        n, w = layout(lx1 - lx0, BW, G)
        # one mesh per swatch for the leaf: wood boards (fence_a) and rails/brace (fence_b), hardware (black)
        leaf_boards = []
        for k in range(n):
            bx = lx0 + G / 2 + k * (w + G)
            leaf_boards.append((bx, bx + w))
        _leaf_boards(a, leaf_boards, lx0, lx1, ay)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        cy = (lo.y + hi.y) / 2
        a.rec["notes"] = (f"Privacy gate between two gate posts, SNAP LENGTH = {W:g} post centre to post centre, joins "
                          f"FenceRun posts. Leaf = parts {name}_Leaf + {name}_LeafRails + {name}_LeafHw (animate them "
                          f"together). HINGE LINE: vertical axis at x = {ax:+.2f}, y = {ay - cy:+.2f} from the pivot "
                          f"(hinge on the -X post, pintles on the post), leaf swings open toward +Y (backyard), about 100 "
                          f"degrees. Latch (thumb latch + keeper) on the +X side. Leaf is 6 high, bottom 0.3 off the ground, "
                          f"width {lx1 - lx0:.2f}. Old house: Fence_Gate (4.8 wide).")


def _leaf_boards(a, spans, lx0, lx1, ay):
    # boards merged into a single kept mesh: build them as bmeshes joined by rbox then join -> done by lib merge? no: kept parts are
    # separate, so build the single mesh by joining rbox objects here.
    objs = [a.rbox(f"LeafB{k}", (x0, Y_BF, 0.3), (x1, Y_BB, H), "fence_a", bev=0.02, seg=1, keep=True)
            for k, (x0, x1) in enumerate(spans)]
    # rails + brace
    objs_r = [a.rbox(f"LeafR{z}", (lx0, Y_RF, z), (lx1, Y_RB, z + 0.45), "fence_b", bev=0.025, seg=1, keep=True)
              for z in (1.2, 4.9)]
    p0, p1 = (lx0 + 0.45, 1.45), (lx1 - 0.45, 5.1)
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dz)
    cx, cz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    objs_r.append(a.rbox("LeafBrace", (cx - ln / 2, 0.05, cz - 0.2), (cx + ln / 2, 0.19, cz + 0.2), "fence_b", bev=0.02,
                         rot=(0, -math.atan2(dz, dx), 0), keep=True))
    hw = []
    for z in (1.4, 5.1):
        hw.append(a.rbox(f"LeafStrap{z}", (lx0 - 0.0, Y_BF - 0.035, z - 0.1), (lx0 + 1.0, Y_BF + 0.01, z + 0.1), "black", bev=0.015,
                         keep=True))
        hw.append(a.tube(f"LeafKnuckle{z}", (ax_of(lx0), ay, z - 0.1), (ax_of(lx0), ay, z + 0.1), 0.065, 0.065, "black", seg=8,
                         keep=True))
    hw.append(a.rbox("LeafLatch", (lx1 - 0.75, Y_BF - 0.04, 3.2), (lx1 - 0.1, Y_BF + 0.01, 3.4), "black", bev=0.015, keep=True))
    hw.append(a.rbox("LeafThumb", (lx1 - 0.2, Y_BF - 0.12, 3.0), (lx1 - 0.08, Y_BF + 0.02, 3.55), "black", bev=0.02, keep=True))
    for grp, nm, sw in ((objs, "Leaf", "fence_a"), (objs_r, "LeafRails", "fence_b"), (hw, "LeafHw", "black")):
        _join(a, grp, nm)


def ax_of(lx0):
    return lx0


def _join(a, obs, role):
    for ob in obs:
        if ob in a.parts:
            a.parts.remove(ob)
    if len(obs) > 1:
        with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs):
            bpy.ops.object.join()
    ob = obs[0]
    ob.name = ob.data.name = f"{a.name}_{role}"
    a.parts.append(ob)


# ------------------------------------------------------------------ picket fence
PK_H = 3.2
PK_POST = 3.5
PPW = 0.4
PY_F, PY_B = -0.22, -0.08
PR_F, PR_B = -0.10, 0.06
PK_W, PK_G = 0.46, 0.26


def picket_panel(a, x0, x1, keep=False, ztop=PK_H):
    n, w = layout(x1 - x0, PK_W, PK_G)
    objs = []
    for k in range(n):
        px = x0 + PK_G / 2 + k * (w + PK_G)
        objs.append(picket(a, f"Picket{k}", px, px + w, PY_F, PY_B, 0.25, ztop, 0.38, "paint_w"))
    rails = []
    for z in (0.65, 2.15):
        rails.append(a.rbox(f"Rail{z}", (x0, PR_F, z), (x1, PR_B, z + 0.38), "paint_w", bev=0.025, seg=1))
    return n, objs, rails


def picket_run(lib, name, L):
    with lib.asset(name, category="Fence", collision="Box") as a:
        bays = max(1, math.ceil(L / 8.001))
        xs = [-L / 2 + i * L / bays for i in range(bays + 1)]
        n, _, _ = picket_panel(a, -L / 2, L / 2)
        for x in xs:
            post(a, x, 0, PPW, PPW, PK_POST, sw="paint_w", tag="K")
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        cy = (lo.y + hi.y) / 2
        a.rec["notes"] = (f"White picket fence run, {n} pointed pickets, posts at both ends and every {L / bays:g}. "
                          f"SNAP LENGTH = {L:g} (post centre to post centre): chain by placing the next pivot {L:g} further "
                          f"along X. Post centreline is {-cy:+.3f} from the pivot in Y (pickets stick out the -Y side). "
                          f"Height 3.2 (pickets), posts 3.5 + cap. Front-yard style; the old house has no picket fence.")


def picket_end_post(lib, name="FencePicketEndPost"):
    with lib.asset(name, category="Fence", collision="Box") as a:
        post(a, 0, 0, PPW, PPW, PK_POST, sw="paint_w", tag="K")
        a.rec["notes"] = "Single white picket-fence post 0.4 x 0.4, 3.5 + cap. Pivot at the post centre."


def picket_gate(lib, name="FencePicketGate", W=4.0):
    with lib.asset(name, category="Fence", collision="Box") as a:
        hx = W / 2
        gp = 0.5
        for sx in (-hx, hx):
            post(a, sx, 0, gp, gp, 3.6, sw="paint_w", tag="G" + ("L" if sx < 0 else "R"))
        inner = hx - gp / 2
        lx0, lx1 = -inner + 0.03, inner - 0.05
        ay = -0.15
        for z in (0.9, 2.4):
            a.tube(f"Pintle{z}", (lx0, ay, z - 0.17), (lx0, ay, z + 0.17), 0.04, 0.04, "black", seg=8)
            a.rbox(f"PintlePlate{z}", (-hx + gp / 2 - 0.03, ay - 0.04, z - 0.06), (lx0 + 0.02, ay + 0.04, z + 0.06),
                   "black", bev=0.012)
        a.rbox("Keeper", (hx - gp / 2 - 0.08, PY_F - 0.06, 1.6), (hx - gp / 2 + 0.12, PY_F + 0.02, 1.95), "black", bev=0.015)
        n, w = layout(lx1 - lx0, PK_W, PK_G)
        pk = []
        for k in range(n):
            px = lx0 + PK_G / 2 + k * (w + PK_G)
            pk.append(picket(a, f"LeafP{k}", px, px + w, PY_F, PY_B, 0.25, PK_H, 0.38, "paint_w"))
        rails = []
        for z in (0.65, 2.15):
            rails.append(a.rbox(f"LeafR{z}", (lx0, PR_F, z), (lx1, PR_B, z + 0.38), "paint_w", bev=0.025, seg=1))
        p0, p1 = (lx0 + 0.3, 0.85), (lx1 - 0.3, 2.35)
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        ln = math.hypot(dx, dz)
        cx, cz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        rails.append(a.rbox("LeafBrace", (cx - ln / 2, 0.05, cz - 0.15), (cx + ln / 2, 0.17, cz + 0.15), "paint_w",
                            bev=0.02, rot=(0, -math.atan2(dz, dx), 0)))
        hw = []
        for z in (0.9, 2.4):
            hw.append(a.rbox(f"LeafStrap{z}", (lx0, PY_F - 0.035, z - 0.08), (lx0 + 0.8, PY_F + 0.04, z + 0.08), "black",
                             bev=0.012))
        for z in (0.9, 2.4):
            hw.append(a.tube(f"LeafKnuckle{z}", (lx0, ay, z - 0.09), (lx0, ay, z + 0.09), 0.06, 0.06, "black", seg=8))
        hw.append(a.rbox("LeafLatch", (lx1 - 0.55, PY_F - 0.04, 1.65), (lx1 - 0.1, PY_F + 0.01, 1.8), "black", bev=0.012))
        hw.append(a.rbox("LeafThumb", (lx1 - 0.18, PY_F - 0.1, 1.5), (lx1 - 0.08, PY_F + 0.02, 1.95), "black", bev=0.015))
        for grp, nm in ((pk + rails[:2], "Leaf"), (rails[2:], "LeafBrace"), (hw, "LeafHw")):
            for ob in grp:
                ob["keep"] = True
            _join(a, grp, nm)
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        cy = (lo.y + hi.y) / 2
        a.rec["notes"] = (f"White picket gate between two posts, SNAP LENGTH = {W:g} post centre to post centre. Leaf = "
                          f"{name}_Leaf (white pickets + rails) + {name}_LeafBrace + {name}_LeafHw (animate together). "
                          f"HINGE LINE: vertical axis at x = {lx0:+.2f}, y = {ay - cy:+.2f} from the pivot (-X post), swings "
                          f"open toward +Y. Latch on the +X side.")


if __name__ == "__main__":
    lib = Library("gen_fence")
    for L in (8, 12, 16):
        privacy_run(lib, f"FenceRun{L}", L)
    end_post(lib)
    corner_post(lib)
    privacy_gate(lib)
    for L in (8, 16):
        picket_run(lib, f"FencePicketRun{L}", L)
    picket_end_post(lib)
    picket_gate(lib)
    lib.finish()
