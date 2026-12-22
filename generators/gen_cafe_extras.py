"""Coffee shop extras (Big Boy Coffee): the broken ends of the window bar the van drove through, and the
pressed-tin ceiling over the cafe.

Brief
- Window bar: a 4.6 tall walnut counter for stools along the front window, 1.9 deep. Only the two ends are left,
  snapped off towards the gap (CafeBarStubL keeps its wall end at -X, R at +X).
- Ceiling: 45 x 39 pressed tin, seen only from below; underside at z = 0, square coffers with a raised boss.
- Budgets: stubs <= 600, ceiling <= 9,000.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
from lib_common import Library  # noqa: E402
from cafe_geo import boxes, origins, prism  # noqa: E402

lib = Library("gen_cafe_extras")

for name, s in (("CafeBarStubL", -1), ("CafeBarStubR", 1)):
    with lib.asset(name, category="CafeCounter") as a:
        def m(x):  # mirrored so x grows towards the wall end
            return s * x
        prism(a, "Top", [(m(0.8), 4.35), (m(0.8), 4.6), (m(-0.35), 4.6), (m(0.05), 4.5), (m(-0.75), 4.45), (m(-0.1), 4.35)],
              -0.95, 0.95, "teak")
        a.rbox("Leg", (min(m(0.3), m(0.65)), -0.7, 0), (max(m(0.3), m(0.65)), -0.35, 4.4), "walnut", bev=0.04)
        a.rbox("LegB", (min(m(0.3), m(0.65)), 0.35, 0), (max(m(0.3), m(0.65)), 0.7, 4.4), "walnut", bev=0.04)
        a.rbox("Rail", (min(m(0.35), m(0.6)), -0.4, 1.1), (max(m(0.35), m(0.6)), 0.4, 1.35), "walnut", bev=0.03)
        prism(a, "Splinter", [(m(0.35), 1.15), (m(0.35), 1.35), (m(-0.45), 1.5), (m(-0.05), 1.3), (m(-0.3), 1.15)],
              -0.62, -0.42, "walnut")

with lib.asset("CafeCeilingTin", category="ShellCafe") as a:
    W, D = 45.0, 39.0
    boxes(a, "Sheet", "caf_cream", [((-W / 2, -D / 2, 0.14), (W / 2, D / 2, 0.3))])
    nx, ny = 15, 13
    sx, sy = W / nx, D / ny
    ribs = [((-W / 2 + i * sx - 0.09, -D / 2, 0.0), (-W / 2 + i * sx + 0.09, D / 2, 0.16)) for i in range(1, nx)]
    ribs += [((-W / 2, -D / 2 + j * sy - 0.09, 0.02), (W / 2, -D / 2 + j * sy + 0.09, 0.16)) for j in range(1, ny)]
    boxes(a, "Ribs", "caf_cream", ribs)

    def bosses(bm):
        for i in range(nx):
            for j in range(ny):
                cx, cy = -W / 2 + (i + 0.5) * sx, -D / 2 + (j + 0.5) * sy
                for half, z in ((1.0, 0.09), (0.45, 0.04)):
                    top = [bm.verts.new((cx + dx * half, cy + dy * half, 0.15)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                    low = [bm.verts.new((cx + dx * half * 0.8, cy + dy * half * 0.8, z)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                    for k in range(4):
                        m_ = (k + 1) % 4
                        bm.faces.new((top[k], low[k], low[m_], top[m_]))
                    bm.faces.new((low[3], low[2], low[1], low[0]))
    from cafe_geo import mesh
    mesh(a, "Bosses", "caf_cream", bosses)

origins(lib, os.path.join(lib.out, "origins.luau"))
lib.finish()
