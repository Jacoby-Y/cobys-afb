"""Office cubicle partition kit: straight fabric panels (3.5 / 3.25 wide), glass-topped panel, end cap, connector post.

Modular, pivot bottom centre, front -Y, 1 unit = 1 stud. Panels are 4 tall x 0.25 thick and run along X; the two
posts are 4 tall. Snap panels end to end (edge to edge) or into the posts; panels butt the post sides.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library  # noqa: E402
from palette import PALETTE  # noqa: E402

PALETTE.update({
    "cube_fabric": ("7C8A99", 0.95, 0.0, "SmoothPlastic", 0),
    "cube_frame": ("4A4F55", 0.45, 0.4, "SmoothPlastic", 0),
})

T = 0.25   # panel thickness
H = 4.0


def panel(lib, name, w, glass=False):
    with lib.asset(name, category="Office", collision="Box",
                   notes="Modular cubicle partition, runs along X, snap edge to edge or into CubicleEndCapA / "
                         "CubicleConnectorA posts. Fabric faces both sides.") as a:
        hw = w / 2
        rail = 0.08
        ftop = 3.0 if glass else 3.88
        # fabric core (overlaps rails, top cap and raceway so everything is joined)
        a.rbox("Fabric", (-hw + 0.04, -0.085, 0.38), (hw - 0.04, 0.085, ftop + 0.04), "cube_fabric", bev=0.03, seg=2)
        for s in (-1, 1):   # side rails of the aluminium frame
            a.rbox(f"Rail{s}", (s * (hw - rail / 2) - rail / 2, -T / 2, 0.15), (s * (hw - rail / 2) + rail / 2, T / 2, H - 0.1),
                   "cube_frame", bev=0.025, seg=2)
        a.rbox("TopCap", (-hw, -T / 2, H - 0.16), (hw, T / 2, H), "cube_frame", bev=0.07, seg=3)
        # power raceway along the bottom + feet
        a.rbox("Raceway", (-hw + 0.02, -T / 2, 0.16), (hw - 0.02, T / 2, 0.46), "black", bev=0.04, seg=2)
        a.rbox("RacewayLid", (-hw + 0.3, -T / 2, 0.22), (hw - 0.3, -0.1, 0.4), "cube_frame", bev=0.015, seg=1)
        for s in (-1, 1):
            a.rbox(f"Foot{s}", (s * (hw - 0.45) - 0.18, -0.12, 0.0), (s * (hw - 0.45) + 0.18, 0.12, 0.2), "black",
                   bev=0.04, seg=1)
        if glass:
            a.rbox("Crossbar", (-hw + 0.04, -T / 2, ftop - 0.02), (hw - 0.04, T / 2, ftop + 0.12), "cube_frame",
                   bev=0.03, seg=2)
            a.rbox("CleanGlass", (-hw + 0.06, -0.04, ftop + 0.08), (hw - 0.06, 0.04, H - 0.1), "frosted", bev=0.015,
                   keep=True)
        else:
            a.rbox("Trim", (-hw + 0.06, -0.1, ftop - 0.12), (hw - 0.06, 0.1, ftop - 0.04), "cube_frame", bev=0.02)


def post(lib, name, size, connector=False):
    with lib.asset(name, category="Office", collision="Box",
                   notes="Cubicle post with vertical connection channels on each side; panels butt its sides.") as a:
        h = size / 2
        a.rbox("Foot", (-h, -h, 0.0), (h, h, 0.14), "black", bev=0.04, seg=1)
        a.rbox("Post", (-h, -h, 0.1), (h, h, H - 0.12), "cube_frame", bev=0.05 if not connector else 0.04, seg=2)
        a.rbox("Cap", (-h, -h, H - 0.2), (h, h, H), "cube_frame", bev=0.1 if not connector else 0.06, seg=3)
        d = 0.025
        for s in (-1, 1):   # channels on the +/-X and +/-Y faces
            a.rbox(f"SlotX{s}", (min(s * h - 0.05 * s, s * h), -0.04, 0.3), (max(s * h - 0.05 * s, s * h), 0.04, H - 0.4), "black", bev=0.01)
            if connector:
                a.rbox(f"SlotY{s}", (-0.04, min(s * h - 0.05 * s, s * h), 0.3), (0.04, max(s * h - 0.05 * s, s * h), H - 0.4), "black", bev=0.01)
        if not connector:
            a.rbox("Band", (-h, -h, 3.4), (h, h, 3.5), "steel_dk", bev=0.02)


if __name__ == "__main__":
    lib = Library("gen_office_partitions")
    panel(lib, "CubiclePanelA", 3.5)
    panel(lib, "CubiclePanelB", 3.25)
    panel(lib, "CubiclePanelGlassA", 3.5, glass=True)
    post(lib, "CubicleEndCapA", 0.35)
    post(lib, "CubicleConnectorA", 0.3, connector=True)
    lib.finish()
