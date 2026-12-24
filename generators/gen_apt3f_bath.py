"""Apt 3F bathroom extras: a household toilet paper holder (the library's ToiletPaperHolderA is a public-restroom
jumbo dispenser).

Scale: 1 ft = 1.5 studs. Front = -Y, 1 unit = 1 stud, pivot "wall" (centre of the back face, back face on y = 0).

Brief
- ToiletPaperRollA (0.9 x 0.62 x 0.45): seen from 2-6 studs. Silhouette: one fat roll held between two short wall
  posts. Round wall plates (chrome) -> posts swept out and down a touch -> end cups, roller bar through the cups and
  the cardboard core, roll with a small wound edge, a loose sheet coming off the front. <= 600 tris.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library, R  # noqa: E402

RR_, W = 0.28, 0.28          # roll radius, half width
Y = -0.36                    # roll axis out from the wall


def tp_roll(lib, name="ToiletPaperRollA"):
    side = (0, R(90), 0)     # lathe z -> +X
    out = (R(90), 0, 0)      # lathe z -> -Y
    with lib.asset(name, category="Bath", collision="Box", pivot="wall") as a:
        for s, sx in (("L", -1), ("R", 1)):
            x = sx * (W + 0.1)
            a.lathe(f"Plate{s}", [(0, 0), (0.11, 0), (0.11, 0.025), (0.085, 0.045), (0, 0.045)], "chrome", seg=10,
                    loc=(x, 0, 0), rot=out)
            a.tube(f"Post{s}", (x, -0.03, 0), (x, Y, 0), 0.045, 0.038, "chrome", seg=6)
            a.lathe(f"Cup{s}", [(0, -0.045), (0.055, -0.045), (0.07, -0.03), (0.07, 0.03), (0.055, 0.045), (0, 0.045)],
                    "chrome", seg=8, loc=(x, Y, 0), rot=side)
        a.tube("Bar", (-W - 0.1, Y, 0), (W + 0.1, Y, 0), 0.035, 0.035, "chrome", seg=6)
        a.lathe("Roll", [(0.085, -W), (RR_ - 0.015, -W), (RR_, -W + 0.015), (RR_, W - 0.015), (RR_ - 0.015, W),
                         (0.085, W)], "paper_w", seg=20, closed=True, loc=(0, Y, 0), rot=side)
        # the core rests on the bar (0.035): its bore is snug so nothing hovers
        a.lathe("Core", [(0.03, -W - 0.006), (0.092, -W - 0.006), (0.092, W + 0.006), (0.03, W + 0.006)], "cardboard",
                seg=8, closed=True, loc=(0, Y, 0), rot=side)
        # loose sheet: tangent to the front of the roll, hanging a little proud of it
        a.rbox("Sheet", (-W + 0.012, Y - RR_ - 0.008, -0.46), (W - 0.012, Y - RR_ + 0.006, 0.03), "paper_w",
               bev=0.003, seg=1)
        a.rec["notes"] = ("Household toilet paper holder: chrome plates, posts and roller, one roll, loose sheet. Wall "
                          "pivot (back centre). Mount the roll about 3.3 above the floor, beside the toilet.")


if __name__ == "__main__":
    lib = Library("gen_apt3f_bath")
    tp_roll(lib)
    lib.finish()
