"""Office decor: whiteboards, wall clock, room name plate, corkboard, desk name block (office brief).

Wall pieces use pivot="wall": origin = centre of the back face, back flat on the wall, the piece stands out toward -Y.
Front = -Y. Placement height is decided later (pivot is the back centre, board centre at z = 0).
DeskNameBlockA uses pivot bottom centre. Everything is small decor, <= 600 tris, collision Box.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "wb_white": ("F6F7F8", 0.18, 0.0, "SmoothPlastic", 0),
    "wb_alu": ("B9BEC4", 0.38, 0.8, "SmoothPlastic", 0),
    "cork": ("B98B55", 0.95, 0.0, "SmoothPlastic", 0),
    "clock_face": ("F4F2EC", 0.4, 0.0, "SmoothPlastic", 0),
    "brushed_steel": ("A7ABB0", 0.45, 0.85, "SmoothPlastic", 0),
    "mk_red": ("C23B32", 0.5, 0.0, "SmoothPlastic", 0),
    "mk_blue": ("2F5FA8", 0.5, 0.0, "SmoothPlastic", 0),
    "mk_black": ("1D1E21", 0.5, 0.0, "SmoothPlastic", 0),
    "eraser_felt": ("5A6C8C", 0.9, 0.0, "SmoothPlastic", 0),
    "paper_y": ("F2E3A0", 0.9, 0.0, "SmoothPlastic", 0),
    "paper_b": ("BFD6EA", 0.9, 0.0, "SmoothPlastic", 0),
    "pin_red": ("C8352B", 0.4, 0.0, "SmoothPlastic", 0),
    "pin_blue": ("2D63B5", 0.4, 0.0, "SmoothPlastic", 0),
    "pin_green": ("3E8A4B", 0.4, 0.0, "SmoothPlastic", 0),
    "pin_yel": ("E6B820", 0.4, 0.0, "SmoothPlastic", 0),
})


def no_collide(a):
    for ob in a.parts:
        ob["collide"] = False


def frame_bars(a, hx, hz, fw, depth, swatch, bev=0.03, role="Frame"):
    """Four bars: top/bottom full width, sides between them (outer hx, hz; wall at y = 0)."""
    a.rbox(f"{role}Top", (-hx, -depth, hz - fw), (hx, 0, hz), swatch, bev=bev)
    a.rbox(f"{role}Bottom", (-hx, -depth, -hz), (hx, 0, -hz + fw), swatch, bev=bev)
    a.rbox(f"{role}Left", (-hx, -depth, -hz + fw - 0.02), (-hx + fw, 0, hz - fw + 0.02), swatch, bev=bev)
    a.rbox(f"{role}Right", (hx - fw, -depth, -hz + fw - 0.02), (hx, 0, hz - fw + 0.02), swatch, bev=bev)


def whiteboard(lib, name, w, h):
    hx, hz = w / 2, h / 2
    fw = 0.2 if w > 6 else 0.16
    with lib.asset(name, category="OfficeDecor", collision="Box", pivot="wall",
                   notes=f"Whiteboard {w} x {h}, aluminium frame, glossy white board (CleanBoard, wipe), pen tray with "
                         f"markers and an eraser. Wall pivot (back centre); board centre is at z = 0. Non-colliding.") as a:
        frame_bars(a, hx, hz, fw, 0.2, "wb_alu", bev=0.035)
        a.rbox("CleanBoard", (-hx + fw - 0.02, -0.12, -hz + fw - 0.02), (hx - fw + 0.02, -0.02, hz - fw + 0.02),
               "wb_white", bev=0.01)
        # pen tray along the bottom edge
        tz0 = -hz + fw - 0.02
        tw = hx * 0.6
        a.rbox("Tray", (-tw, -0.42, tz0 - 0.02), (tw, -0.08, tz0 + 0.08), "wb_alu", bev=0.03)
        a.rbox("TrayLip", (-tw, -0.42, tz0 + 0.04), (tw, -0.38, tz0 + 0.2), "wb_alu")
        top = tz0 + 0.08
        # markers lie on the tray
        mk = (("mk_red", -0.55, 0.55), ("mk_blue", -0.6, 0.5), ("mk_black", -0.5, 0.6))
        xs = (-0.40 * tw, -0.28 * tw + 0.3, -0.05 * tw)
        for i, (sw, a0, a1) in enumerate(mk):
            x0 = xs[i]
            y = -0.17 - 0.1 * i
            a.tube(f"Marker{i}", (x0, y, top + 0.07), (x0 + 0.9, y, top + 0.07), 0.07, 0.07, "wb_white", seg=6)
            a.tube(f"MarkerCap{i}", (x0 + 0.55, y, top + 0.07), (x0 + 0.95, y, top + 0.07), 0.078, 0.078, sw, seg=8)
        # eraser at the right of the tray
        a.rbox("Eraser", (tw * 0.45, -0.34, top - 0.005), (tw * 0.45 + 0.7, -0.15, top + 0.14), "eraser_felt", bev=0.02)
        a.rbox("EraserTop", (tw * 0.45 + 0.04, -0.32, top + 0.13), (tw * 0.45 + 0.66, -0.17, top + 0.18), "mk_black")
        # tray brackets into frame
        for sx in (-1, 1):
            a.rbox(f"TrayBracket{'L' if sx < 0 else 'R'}", (sx * tw - 0.04, -0.42, tz0 - 0.1),
                   (sx * tw + 0.04, -0.2, tz0 + 0.0), "wb_alu")
        no_collide(a)


def wall_clock(lib, name="WallClockA", dia=1.4):
    r = dia / 2
    with lib.asset(name, category="OfficeDecor", collision="Box", pivot="wall",
                   notes="Round office wall clock dia 1.4: black rim, white face, 12 hour bars, hour / minute / second "
                         "hands. Wall pivot, face toward -Y. Non-colliding.") as a:
        rot = (math.pi / 2, 0, 0)   # lathe local Z -> world -Y
        a.lathe("Rim", [(r - 0.1, 0), (r, 0), (r, 0.18), (r - 0.04, 0.22), (r - 0.1, 0.19)], "black", seg=24,
                rot=rot, closed=True)
        a.lathe("Face", [(0, 0), (r - 0.08, 0), (r - 0.08, 0.1), (0, 0.1)], "clock_face", seg=24, rot=rot)
        # hour marks (rbox is in world axes: x, y(-front), z)
        fr = 0.1
        for i in range(12):
            th = math.tau * i / 12
            big = i % 3 == 0
            L, Wd = (0.13, 0.05) if big else (0.08, 0.03)
            rr = r - 0.1 - 0.02 - L / 2
            c = Vector((rr * math.sin(th), 0, rr * math.cos(th)))
            a.rbox(f"Mark{i}", (c.x - Wd / 2, -fr - 0.02, c.z - L / 2), (c.x + Wd / 2, -fr + 0.01, c.z + L / 2),
                   "black", rot=(0, th, 0))
        # hands pointing at 10:10:30
        def hand(role, ang, length, wd, tail, y0, y1, sw):
            th = math.radians(ang)
            mid = (length - tail) / 2
            c = Vector((mid * math.sin(th), 0, mid * math.cos(th)))
            a.rbox(role, (c.x - wd / 2, y0, c.z - (length + tail) / 2), (c.x + wd / 2, y1, c.z + (length + tail) / 2),
                   sw, rot=(0, th, 0))
        hand("HandHour", -60, 0.36, 0.06, 0.06, -fr - 0.03, -fr + 0.01, "black")
        hand("HandMinute", 60, 0.52, 0.045, 0.07, -fr - 0.05, -fr - 0.02, "black")
        hand("HandSecond", 200, 0.5, 0.015, 0.14, -fr - 0.065, -fr - 0.04, "mk_red")
        a.lathe("Hub", [(0, 0), (0.06, 0), (0.06, 0.02), (0.035, 0.05), (0, 0.05)], "black", seg=8,
                loc=(0, -fr - 0.02, 0), rot=rot)
        no_collide(a)


def name_plate(lib, name="NamePlateA", w=1.4, h=0.5):
    hx, hz = w / 2, h / 2
    with lib.asset(name, category="OfficeDecor", collision="Box", pivot="wall",
                   notes="Room name plate 1.4 x 0.5, brushed steel with a dark inset (NamePlateA_Inset = SurfaceGui "
                         "target for the room text). Wall pivot. Non-colliding.") as a:
        a.rbox("Plate", (-hx, -0.08, -hz), (hx, 0, hz), "brushed_steel", bev=0.03)
        a.rbox("Inset", (-hx + 0.1, -0.095, -hz + 0.09), (hx - 0.1, -0.06, hz - 0.09), "panel_dk", bev=0.012)
        for sx in (-1, 1):
            a.lathe(f"Screw{'L' if sx < 0 else 'R'}", [(0, 0), (0.035, 0), (0.035, 0.025), (0.02, 0.03), (0, 0.03)],
                    "steel_dk", seg=8, loc=(sx * (hx - 0.05), -0.07, 0), rot=(math.pi / 2, 0, 0))
        no_collide(a)


def corkboard(lib, name="CorkboardA", w=4.0, h=3.0):
    hx, hz = w / 2, h / 2
    fw = 0.18
    with lib.asset(name, category="OfficeDecor", collision="Box", pivot="wall",
                   notes="Corkboard 4 x 3 with a wood frame and pinned paper sheets. Wall pivot. Non-colliding.") as a:
        frame_bars(a, hx, hz, fw, 0.22, "wood_dk", bev=0.035)
        a.rbox("Cork", (-hx + fw - 0.02, -0.14, -hz + fw - 0.02), (hx - fw + 0.02, 0.0, hz - fw + 0.02), "cork",
               bev=0.008)
        # papers: (cx, cz, w, h, swatch, angle deg, pin)
        papers = [(-1.1, 0.5, 1.0, 1.35, "paint_w", 4, "pin_red"),
                  (0.1, 0.65, 1.15, 0.85, "paper_y", -5, "pin_blue"),
                  (1.1, 0.25, 0.9, 1.2, "paint_w", 3, "pin_green"),
                  (-0.35, -0.65, 1.3, 0.95, "paper_b", -3, "pin_yel"),
                  (1.0, -0.8, 0.8, 0.7, "paper_y", 6, "pin_red")]
        for i, (cx, cz, pw, ph, sw, ang, pin) in enumerate(papers):
            th = math.radians(ang)
            a.rbox(f"Paper{i}", (cx - pw / 2, -0.165 - 0.0 - 0.012 * (i % 2), cz - ph / 2),
                   (cx + pw / 2, -0.14 + 0.005, cz + ph / 2), sw, rot=(0, th, 0))
            py = -0.165 - 0.012 * (i % 2)
            pz = cz + ph / 2 - 0.14
            a.tube(f"Pin{i}", (cx, py + 0.005, pz), (cx, py - 0.07, pz), 0.04, 0.04, pin, seg=6)
        no_collide(a)


def desk_name_block(lib, name="DeskNameBlockA", w=0.8, d=0.25, h=0.3):
    hw, hd = w / 2, d / 2
    with lib.asset(name, category="OfficeDecor", collision="Box", pivot="bottom",
                   notes="Triangular desk name block 0.8 x 0.25 x 0.3: wood wedge, vertical back, sloped front with a "
                         "brass plate (DeskNameBlockA_Plate = text target). Bottom centre pivot.") as a:
        def wedge(role, inset, swatch, y_off=0.0, bev=0.0):
            # side profile (y, z): back-bottom, front-bottom, back-top
            bm = bmesh.new()
            prof = [(hd, 0.0), (-hd, 0.0), (hd, h)]
            if inset:
                # plate sits on the slope: a thin slab parallel to the slope
                pass
            xs = (-hw, hw)
            vs = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in xs]
            bm.faces.new(vs[0][::-1])
            bm.faces.new(vs[1])
            for i in range(3):
                j = (i + 1) % 3
                bm.faces.new((vs[0][i], vs[0][j], vs[1][j], vs[1][i]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            if bev:
                sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.3]
                bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                                affect="EDGES", clamp_overlap=True)
            return a._finish(role, bm, swatch)
        wedge("Body", False, "walnut", bev=0.025)
        # brass plate on the sloped face: slope runs from (-hd, 0) up to (hd, h)
        ln = math.hypot(d, h)
        cen = Vector((0, 0, h * 0.5))
        plate = a.rbox("Plate", (-hw + 0.07, -0.012, -ln * 0.5 + 0.06), (hw - 0.07, 0.01, ln * 0.5 - 0.06),
                       "brass", bev=0.008)
        plate.location = cen
        plate.rotation_euler = (-math.atan2(d, h), 0, 0)
        a.rbox("Foot", (-hw + 0.03, -hd + 0.03, -0.0), (hw - 0.03, hd - 0.03, 0.01), "black")
        no_collide(a)


if __name__ == "__main__":
    lib = Library("gen_office_decor")
    whiteboard(lib, "WhiteboardA", 8.0, 4.0)
    whiteboard(lib, "WhiteboardB", 5.0, 3.5)
    wall_clock(lib)
    name_plate(lib)
    corkboard(lib)
    desk_name_block(lib)
    lib.finish()
