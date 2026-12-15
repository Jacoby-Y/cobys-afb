"""Office phone booth pod + pod stool (ASSET_LIB.md section 11, Office Tower floor 60).

Front = -Y, 1 unit = 1 stud, pivot bottom centre.

- PhoneBoothA 6 x 6 x 8: single-person phone booth. Aluminium corner posts and rails, low plinth, solid oak back
  panel lined with acoustic felt slats, glass side walls, a fixed front glass and a hinged glass door (hinges on the
  front-right post, slim bar handle inside and out), oak roof with a fan vent on top, felt ceiling with a soft LED
  panel (light 0.25), wall-mounted oak desk 5.4 x 1.2 at 3.4 high with a power module and a coat hook.
  Cleaning: CleanGlassLeft / CleanGlassRight / CleanGlassFront / CleanGlassDoor = window tool.
  Moving: Door (aluminium frame + handles) and CleanGlassDoor rotate together about the hinge line (see notes).
- PodStoolA: stool for inside the pod: round upholstered seat (CleanSeat, steam, top 2.4), chrome post, round
  chrome base. Collision Hull.
"""

import os
import sys

import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, bbox, smooth_profile  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402
from gen_bath import join_parts, no_collide  # noqa: E402

PALETTE.update({
    "alu": ("B9BEC4", 0.3, 0.8, "SmoothPlastic", 0),
    "pod_glass": ("BFD2DE", 0.05, 0.0, "Glass", 0.45),
    "pod_felt": ("5F7775", 0.92, 0.0, "SmoothPlastic", 0),
    "pod_felt_dk": ("4A5E5C", 0.92, 0.0, "SmoothPlastic", 0),
    "led_panel": ("FFF3E0", 0.3, 0.0, "Neon", 0),
})
REFLECTANCE.update({"alu": 0.08})


# ------------------------------------------------------------------ PhoneBoothA
def phone_booth(lib, name="PhoneBoothA"):
    X = 3.0                  # half width (outer)
    YF, YB = -2.8, 3.0       # front face of the front posts / back face of the back panel
    P = 0.22                 # post size
    ZB = 0.4                 # plinth top / inside floor
    ZT = 7.55                # underside of the roof
    gy = YF + P / 2          # front glass plane (centre)
    with lib.asset(name, category="Office", collision="Box", notes="") as a:
        # plinth: dark base with a recessed toe kick, felt floor mat inside
        a.rbox("Toe", (-X + 0.14, YF + 0.14, 0.0), (X - 0.14, YB - 0.14, 0.1), "panel_dk", bev=0.03, seg=1)
        a.rbox("Plinth", (-X + 0.03, YF + 0.03, 0.08), (X - 0.03, YB - 0.03, ZB + 0.01), "panel_dk", bev=0.05, seg=1)
        a.rbox("FloorMat", (-X + P, YF + P, ZB - 0.02), (X - P, YB - 0.36, ZB + 0.03), "pod_felt_dk", bev=0.02,
               seg=1)
        # corner posts (into the plinth and the roof)
        for nm, x0, y0 in (("PostFL", -X, YF), ("PostFR", X - P, YF), ("PostBL", -X, YB - P), ("PostBR", X - P, YB - P)):
            a.rbox(nm, (x0, y0, 0.2), (x0 + P, y0 + P, ZT - 0.03), "alu", bev=0.04, seg=1)
        # bottom / top rails: front and both sides
        rz = ((ZB - 0.02, ZB + 0.1), (ZT - 0.1, ZT + 0.02))
        for k, (z0, z1) in enumerate(rz):
            a.rbox(f"RailF{k}", (-X + P - 0.02, YF + 0.03, z0), (X - P + 0.02, YF + P - 0.03, z1), "alu", bev=0.03)
            for s in (-1, 1):
                xa, xb = sorted((s * (X - 0.03), s * (X - P + 0.03)))
                a.rbox(f"RailS{k}{'LR'[s > 0]}", (xa, YF + P - 0.02, z0), (xb, YB - P + 0.02, z1), "alu", bev=0.03)
        # back panel (oak outside) and acoustic felt slat lining inside
        a.rbox("BackPanel", (-X + P - 0.02, YB - 0.2, 0.2), (X - P + 0.02, YB - 0.01, ZT + 0.05), "oak", bev=0.04, seg=1)
        n, gap = 7, 0.05
        w = (2 * (X - P) - gap * (n - 1)) / n
        for i in range(n):
            x0 = -X + P + i * (w + gap)
            a.rbox(f"Lining{i}", (x0, YB - 0.36, ZB + 0.08), (x0 + w, YB - 0.18, ZT - 0.08), "pod_felt", bev=0.05, seg=1)
        # roof: oak shell, felt ceiling under it, LED panel, ceiling grille, fan vent on top
        a.rbox("Roof", (-X + 0.02, YF + 0.02, ZT), (X - 0.02, YB - 0.02, 7.88), "oak", bev=0.07, seg=1)
        a.rbox("RoofTrim", (-X, YF, ZT - 0.04), (X, YB, ZT + 0.08), "alu", bev=0.03)
        a.rbox("Ceiling", (-X + P, YF + P, ZT - 0.12), (X - P, YB - 0.2, ZT + 0.01), "pod_felt_dk", bev=0.03)
        a.rbox("Light", (-1.1, -0.95, ZT - 0.2), (1.1, 0.75, ZT - 0.1), "led_panel", bev=0.04, seg=1)
        a.rbox("LightBezel", (-1.18, -1.03, ZT - 0.16), (1.18, 0.83, ZT - 0.1), "alu", bev=0.03)
        a.rbox("GrilleFrame", (1.5, 1.2, ZT - 0.18), (2.3, 2.0, ZT - 0.1), "alu", bev=0.03)
        for i in range(5):
            y = 1.3 + i * 0.15
            a.rbox(f"GrilleSlat{i}", (1.56, y, ZT - 0.2), (2.24, y + 0.07, ZT - 0.16), "panel_dk", bev=0.02)
        a.rbox("VentBase", (-0.75, 0.9, 7.86), (0.75, 2.3, 7.95), "alu", bev=0.03)
        for i in range(6):
            y = 1.0 + i * 0.22
            a.rbox(f"VentSlat{i}", (-0.65, y, 7.93), (0.65, y + 0.12, 8.0), "panel_dk", bev=0.03)
        # glass: sides, fixed front panel, mullion stile between it and the door
        for s, nm in ((-1, "CleanGlassLeft"), (1, "CleanGlassRight")):
            xc = s * (X - P / 2)
            a.rbox(nm, (xc - 0.025, YF + P - 0.04, ZB + 0.04), (xc + 0.025, YB - 0.18, ZT - 0.04), "pod_glass",
                   bev=0.015)
        a.rbox("Stile", (-0.16, YF + 0.03, ZB + 0.06), (-0.02, YF + P - 0.03, ZT - 0.06), "alu", bev=0.03)
        a.rbox("CleanGlassFront", (-X + P - 0.04, gy - 0.025, ZB + 0.04), (-0.12, gy + 0.025, ZT - 0.04),
               "pod_glass", bev=0.015)
        # door: aluminium frame + bar handles (one moving Door mesh) holding a glass leaf
        dx0, dx1 = -0.02, X - P + 0.01
        dz0, dz1 = ZB + 0.1, ZT - 0.1
        fy0, fy1 = gy - 0.07, gy + 0.07
        door = [a.rbox("Door", (dx0, fy0, dz0), (dx0 + 0.13, fy1, dz1), "alu", bev=0.03, keep=True),
                a.rbox("DoorR", (dx1 - 0.13, fy0, dz0), (dx1, fy1, dz1), "alu", bev=0.03, keep=True),
                a.rbox("DoorB", (dx0 + 0.1, fy0, dz0), (dx1 - 0.1, fy1, dz0 + 0.18), "alu", bev=0.03, keep=True),
                a.rbox("DoorT", (dx0 + 0.1, fy0, dz1 - 0.14), (dx1 - 0.1, fy1, dz1), "alu", bev=0.03, keep=True)]
        hx = dx0 + 0.32
        for side, yb in ((-1, fy0 - 0.2), (1, fy1 + 0.2)):
            door.append(a.tube(f"Handle{side}", (hx, yb, 3.15), (hx, yb, 4.85), 0.035, 0.035, "alu", seg=12,
                               cap_round=0.8, keep=True))
            for z in (3.35, 4.65):
                door.append(a.tube(f"HandlePost{side}{int(z * 100)}", (hx, gy, z), (hx, yb - side * 0.02, z), 0.028,
                                   0.028, "alu", seg=10, keep=True))
        join_parts(a, door)
        a.rbox("CleanGlassDoor", (dx0 + 0.09, gy - 0.025, dz0 + 0.14), (dx1 - 0.09, gy + 0.025, dz1 - 0.1),
               "pod_glass", bev=0.015)
        # hinge knuckles clamp the door's right stile to the front-right post
        hxh = X - P
        for z in (1.3, 6.4):
            a.tube(f"Hinge{int(z * 10)}", (hxh, gy - 0.1, z), (hxh, gy - 0.1, z + 0.5), 0.065, 0.065, "alu", seg=12,
                   cap_round=0.5)
            a.rbox(f"HingeLeaf{int(z * 10)}", (hxh - 0.16, gy - 0.11, z + 0.05), (hxh + 0.08, gy - 0.06, z + 0.45),
                   "alu", bev=0.02)
        # desk: oak top on the felt lining, two aluminium brackets, power module, coat hook
        dy0, dy1 = YB - 0.36 - 1.2 + 0.02, YB - 0.34
        a.rbox("Desk", (-2.7, dy0, 3.27), (2.7, dy1, 3.4), "oak", bev=0.05, seg=2)
        for x in (-1.8, 1.8):
            a.rbox(f"BracketArm{int(x * 10)}", (x - 0.05, dy0 + 0.25, 3.17), (x + 0.05, dy1 + 0.05, 3.28), "alu",
                   bev=0.03)
            a.tube(f"BracketStrut{int(x * 10)}", (x, dy1 + 0.02, 2.5), (x, dy0 + 0.35, 3.22), 0.04, 0.04, "alu", seg=10)
            a.rbox(f"BracketPlate{int(x * 10)}", (x - 0.09, dy1 - 0.04, 2.4), (x + 0.09, dy1 + 0.04, 3.27), "alu",
                   bev=0.02)
        a.rbox("PowerModule", (1.4, dy1 - 0.42, 3.38), (2.2, dy1 - 0.12, 3.46), "panel_dk", bev=0.025, seg=2)
        for i, x in enumerate((1.6, 1.85, 2.05)):
            a.rbox(f"Socket{i}", (x - 0.06, dy1 - 0.33, 3.45), (x + 0.06, dy1 - 0.21, 3.475), "alu", bev=0.01)
        a.rbox("HookPlate", (-2.35, YB - 0.4, 5.9), (-2.15, YB - 0.33, 6.1), "alu", bev=0.02)
        a.sweep("Hook", [(-2.25, YB - 0.36, 6.0), (-2.25, YB - 0.6, 5.98), (-2.25, YB - 0.72, 6.12)], 0.03, "alu",
                res=6)
        a.light("Light", brightness=0.25, range_=9, color="FFE8CC")
        no_collide(a, "Light", "LightBezel", "GrilleFrame", "HookPlate", "Hook", "PowerModule", "Socket0", "Socket1",
                   "Socket2", "FloorMat", "Ceiling")
        bpy.context.view_layer.update()
        lo, hi = bbox(a.parts)
        cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
        a.rec["notes"] = (
            "Single-person phone booth (decorative, door closed). Window tool: CleanGlassLeft, CleanGlassRight, "
            "CleanGlassFront, CleanGlassDoor (non-merged, both faces). Moving: Door (aluminium frame + inner and outer "
            "bar handles) and CleanGlassDoor turn together about a vertical hinge line at "
            f"x = {hxh - cx:+.2f}, y = {gy - 0.1 - cy:+.2f} from the pivot (front-right post), opening outwards "
            "(the free left edge swings out to -Y), up to ~95 deg. Soft LED light (0.25) on the led_panel part. Put a PodStoolA "
            "inside in front of the desk.")


# ------------------------------------------------------------------ PodStoolA
def pod_stool(lib, name="PodStoolA"):
    with lib.asset(name, category="Office", collision="Hull",
                   notes="Pod stool: CleanSeat = upholstered seat (steam), top 2.4. Chrome post and round base.") as a:
        a.lathe("Base", [(0, 0.135), (0.16, 0.13), (0.4, 0.11), (0.6, 0.08), (0.71, 0.055), (0.745, 0.03),
                         (0.735, 0.012), (0.7, 0.008), (0, 0.008)], "chrome", seg=28)
        a.lathe("Glide", [(0, 0.0), (0.64, 0.0), (0.66, 0.012), (0.64, 0.02), (0, 0.02)], "rubber", seg=28)
        a.lathe("Collar", [(0, 0.12), (0.14, 0.12), (0.14, 0.15), (0.12, 0.19), (0.09, 0.22), (0, 0.22)], "chrome",
                seg=20)
        a.tube("Post", (0, 0, 0.18), (0, 0, 1.98), 0.065, 0.065, "chrome", seg=16)
        a.tube("Sleeve", (0, 0, 1.05), (0, 0, 1.72), 0.09, 0.085, "black", seg=16, cap_round=0.3)
        a.lathe("SeatPan", [(0, 1.9), (0.16, 1.9), (0.4, 1.96), (0.55, 2.0), (0.58, 2.04), (0.56, 2.06),
                            (0, 2.06)], "black", seg=28)
        a.lathe("CleanSeat", [(0, 2.02), (0.56, 2.02), (0.63, 2.05), (0.665, 2.11), (0.675, 2.2), (0.665, 2.28),
                              (0.635, 2.34), (0.58, 2.375), (0.46, 2.395), (0.24, 2.402), (0, 2.405)], "pod_felt",
                seg=32)
        a.lathe("Piping", [(0.668, 2.178), (0.69, 2.183), (0.697, 2.203), (0.684, 2.222), (0.668, 2.222)],
                "pod_felt_dk", seg=32, closed=True)


lib = Library("gen_office_pods")
phone_booth(lib)
pod_stool(lib)
lib.finish()
