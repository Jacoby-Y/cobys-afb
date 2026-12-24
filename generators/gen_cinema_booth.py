"""Big Boy Movies projection booth. Front = -Y, 1 unit = 1 stud, pivot bottom centre. Studio category: CinemaProps.

- ProjectorPlatformA 6.0 x 6.4 x 12.8: welded steel equipment tower that lifts the projector to its port. Four box
  posts on foot plates, cross-braced sides, two equipment shelves, a plywood deck with a yellow edge, a rack of amps
  and film cans, a ladder up the front and a cable run down one post. Replaces the plain black box pedestal.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library  # noqa: E402


def platform(lib):
    with lib.asset("ProjectorPlatformA", category="CinemaProps", collision="Box") as a:
        W, D, H = 6.0, 6.4, 12.8
        px, py, t = W / 2 - 0.22, D / 2 - 0.22, 0.16
        steel, dark = "blk_metal", "panel_dk"
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * px, sy * py
                a.rbox(f"Post{sx}{sy}", (x - t, y - t, 0.05), (x + t, y + t, H - 0.3), steel, bev=0.03)
                a.rbox(f"Foot{sx}{sy}", (x - 0.22, y - 0.22, 0), (x + 0.22, y + 0.22, 0.09), "steel_dk", bev=0.0)
        # beams: shelf levels and the deck frame
        for k, z in enumerate((1.1, 6.2, H - 0.5)):
            for s in (-1, 1):
                a.rbox(f"BeamX{k}{s}", (-px, s * py - 0.1, z - 0.16), (px, s * py + 0.1, z + 0.16), steel, bev=0.03)
                a.rbox(f"BeamY{k}{s}", (s * px - 0.1, -py, z - 0.16), (s * px + 0.1, py, z + 0.16), steel, bev=0.03)
        for k, z in enumerate((1.2, 6.3)):
            a.rbox(f"Shelf{k}", (-px, -py, z), (px, py, z + 0.12), "steel_dk", bev=0.03)
        # flat-bar X bracing on the two sides and the back
        for k, (z0, z1) in enumerate(((1.25, 6.1), (6.45, 12.2))):
            for s in (-1, 1):
                a.tube(f"BrS{k}{s}a", (s * px, -py, z0), (s * px, py, z1), 0.06, 0.06, "steel_dk", seg=5)
                a.tube(f"BrS{k}{s}b", (s * px, py, z0), (s * px, -py, z1), 0.06, 0.06, "steel_dk", seg=5)
            a.tube(f"BrB{k}a", (-px, py, z0), (px, py, z1), 0.06, 0.06, "steel_dk", seg=5)
            a.tube(f"BrB{k}b", (px, py, z0), (-px, py, z1), 0.06, 0.06, "steel_dk", seg=5)
        # deck: plywood on the frame, yellow safety edge
        a.rbox("Deck", (-W / 2 + 0.06, -D / 2 + 0.06, H - 0.36), (W / 2 - 0.06, D / 2 - 0.06, H), "wood_dk", bev=0.03)
        for s in (-1, 1):
            a.rbox(f"EdgeX{s}", (-W / 2, s * (D / 2 - 0.05) - 0.05, H - 0.3), (W / 2, s * (D / 2 - 0.05) + 0.05, H - 0.02),
                   "c_yellow", bev=0.0)
            a.rbox(f"EdgeY{s}", (s * (W / 2 - 0.05) - 0.05, -D / 2, H - 0.3), (s * (W / 2 - 0.05) + 0.05, D / 2, H - 0.02),
                   "c_yellow", bev=0.0)
        # ladder on the front (-Y)
        for s in (-1, 1):
            a.tube(f"Rail{s}", (0.95 + s * 0.7, -py - 0.1, 0.0), (0.95 + s * 0.7, -py - 0.1, H - 0.35), 0.07, 0.07,
                   "c_yellow", seg=6)
        for r in range(10):
            z = 0.9 + r * 1.17
            a.tube(f"Rung{r}", (0.25, -py - 0.1, z), (1.65, -py - 0.1, z), 0.05, 0.05, "steel_dk", seg=6)
        # lower shelf: amp rack; every unit sits in the cabinet with a face plate, vents and knobs
        z = 1.32
        a.rbox("Rack", (-2.45, -1.9, z), (-0.25, 0.9, z + 3.9), dark, bev=0.05)
        for u in range(5):
            u0 = z + 0.2 + u * 0.72
            a.rbox(f"Unit{u}", (-2.28, -1.98, u0), (-0.42, -1.7, u0 + 0.62), steel, bev=0.03)
            for v in range(3):
                a.rbox(f"Vent{u}{v}", (-2.1, -2.0, u0 + 0.13 + v * 0.1), (-1.25, -1.95, u0 + 0.17 + v * 0.1), "rubber")
            for n in range(2):
                a.lathe(f"Knob{u}{n}", [(0, -0.05), (0.08, -0.05), (0.08, 0.04), (0.05, 0.07), (0, 0.07)], "steel_dk",
                        seg=8, loc=(-1.0 + n * 0.32, -1.98, u0 + 0.3), rot=(90, 0, 0))
        a.rbox("Case", (0.5, -1.2, z), (2.3, 1.6, z + 1.5), "steel_dk", bev=0.08)
        a.rbox("CaseLid", (0.46, -1.24, z + 1.12), (2.34, 1.64, z + 1.24), steel, bev=0.03)
        a.rbox("CaseGrip", (1.1, -1.32, z + 0.62), (1.7, -1.16, z + 0.76), "rubber", bev=0.03)
        # upper shelf: stacked film cans
        for c, (cx, cy, n) in enumerate(((-1.4, -0.9, 3), (-1.3, 1.5, 2), (1.5, 1.3, 3))):
            for i in range(n):
                z0 = 6.41 + i * 0.29
                a.lathe(f"Can{c}{i}", [(0, 0), (1.05, 0), (1.05, 0.2), (1.1, 0.2), (1.1, 0.3), (0, 0.3)],
                        "steel_dk" if i != 1 else "brass", seg=16, loc=(cx + 0.05 * (i % 2), cy - 0.04 * (i % 3), z0))
        # cable run down the back left post, tied to it
        a.sweep("Cable", [(-px + 0.05, py - 0.2, H - 0.3), (-px + 0.2, py - 0.2, 9.0), (-px + 0.17, py - 0.2, 5.0),
                          (-px + 0.3, py - 0.6, 1.4), (-1.6, 0.8, 1.9)], 0.07, "rubber", res=5)
        a.rec["notes"] = ("Steel tower 12.8 tall for the projector (its pivot stands on the deck). Ladder on the "
                          "front (-Y), 0.06 in front of the deck. Equipment and film cans are part of the model.")


if __name__ == "__main__":
    lib = Library("gen_cinema_booth")
    platform(lib)
    lib.finish()
