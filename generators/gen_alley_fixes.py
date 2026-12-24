"""Follow-up pieces for the Alleyway map (Cleaning Contracts), after the 2026-12-24 map audit: rainwater downpipes that
reach the coping, the service wires for UtilityPoleA, a grubby thrown-out mattress.

Brief
- Same alley, same distance and style as gen_alley_props (Style A clean realistic, worn metal). 1 unit = 1 stud.
- AlleyDownpipe42 / 60: black iron pipe against the wall, hopper head right under the coping with its outlet through
  the wall, collars and wall brackets every ~7 studs, a shoe kicking out over a splash block. Back plane y = 0.
- AlleyWireSpan: three wires from UtilityPoleA's insulators, sagging across the alley to three insulators on a wall
  bracket. Built in the pole's own frame (pole base at 0, front -Y, wall 28.2 in front).
- MattressGrubbyA: same size as MattressQueenA, lying flat with the stained face up; piped edges, buttons, soft slump.
- Joins: pipes run through their collars, brackets sink into the wall plane, wires end inside their tie rings.
- Budgets: downpipes <= 2,500, wires <= 2,500, mattress <= 4,000 tris.
"""

import math
import os
import random
import sys

import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "_core"))
sys.path.insert(0, HERE)
from lib_common import Library, R  # noqa: E402
from palette import PALETTE  # noqa: E402
import gen_alley_props  # noqa: E402,F401  (its alp_* swatches)

PALETTE.update({
    "alf_pipe": ("3D4144", 0.55, 0.3, "SmoothPlastic", 0),       # old black-grey paint on iron
    "alf_pipe_lt": ("565B5E", 0.55, 0.3, "SmoothPlastic", 0),    # collars and brackets, more worn
    "alf_wire": ("1E1F21", 0.7, 0.0, "SmoothPlastic", 0),        # rubber-covered wire
    "alf_tick": ("B3A88F", 0.9, 0.0, "SmoothPlastic", 0),        # dingy ticking
    "alf_piping": ("6F7480", 0.9, 0.0, "SmoothPlastic", 0),      # faded blue-grey piping
    "alf_stain": ("93805C", 0.9, 0.0, "SmoothPlastic", 0),       # old water stain
    "alf_stain_dk": ("75603F", 0.9, 0.0, "SmoothPlastic", 0),    # its darker heart
})
TAU = math.tau


def downpipe(lib, H):
    with lib.asset(f"AlleyDownpipe{H}", category="Alley", collision="Box") as a:
        y, r = -0.5, 0.27
        top = H - 0.75   # hopper rim, just under the coping
        # one swept run: shoe at the bottom kicks out to the front
        a.sweep("Shoe", [(0, y, 1.6), (0, y, 1.05), (0, y - 0.25, 0.6), (0, y - 0.75, 0.34)], r, "alf_pipe", res=4)
        a.tube("Pipe", (0, y, 1.5), (0, y, top - 1.1), r, r, "alf_pipe", seg=12)
        n = round((H - 4) / 7)
        for i in range(n + 1):
            z = 1.9 + (top - 4.4) * i / n
            a.tube(f"Collar{i}", (0, y, z - 0.17), (0, y, z + 0.17), r + 0.065, r + 0.065, "alf_pipe_lt", seg=12)
            a.rbox(f"Ear{i}", (-0.52, -0.2, z - 0.1), (0.52, 0.06, z + 0.1), "alf_pipe_lt", bev=0.02)
            a.rbox(f"Strut{i}", (-0.2, y, z - 0.08), (0.2, -0.1, z + 0.08), "alf_pipe_lt")
        # hopper head: tapered box, thick rim, outlet from the roof through the wall
        a.rbox("Hopper", (-0.8, -1.08, top - 1.35), (0.8, 0.04, top), "alf_pipe", bev=0.05)
        a.rbox("HopperNeck", (-0.45, y - 0.42, top - 1.75), (0.45, y + 0.42, top - 1.3), "alf_pipe", bev=0.12)
        a.rbox("HopperRim", (-0.9, -1.18, top - 0.22), (0.9, 0.05, top + 0.03), "alf_pipe_lt", bev=0.04)
        a.rbox("HopperBand", (-0.84, -1.12, top - 1.36), (0.84, 0.05, top - 1.2), "alf_pipe_lt", bev=0.03)
        # splash block: a shallow trough
        a.rbox("Splash", (-0.6, -2.7, 0), (0.6, -0.7, 0.14), "alp_pad", bev=0.03)
        for s in (-1, 1):
            a.rbox(f"SplashSide{s}", (s * 0.5 - 0.1, -2.7, 0.08), (s * 0.5 + 0.1, -0.7, 0.27), "alp_pad", bev=0.03)
        a.rec["notes"] = f"Downpipe for a {H}-stud alley wall: hopper head under the coping, pivot at the wall foot."


def wire_span(lib):
    with lib.asset("AlleyWireSpan", category="Alley", collision="Box") as a:
        wall = -28.2
        ends = [(-1.58, 17.03), (-0.88, 17.03), (1.58, 17.03)]
        zw = 15.5
        for k, (x, z) in enumerate(ends):
            p0, p1 = Vector((x, -0.59 - 0.13, z)), Vector((x, wall + 0.62, zw))
            n, sag = 14, 1.25
            pts = [p0.lerp(p1, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
            bm = bmesh.new()   # hexagonal wire
            rings = [[bm.verts.new(p + Vector((0.045 * math.cos(TAU * j / 6), 0, 0.045 * math.sin(TAU * j / 6))))
                      for j in range(6)] for p in pts]
            for A, B in zip(rings, rings[1:]):
                for j in range(6):
                    bm.faces.new((A[j], A[(j + 1) % 6], B[(j + 1) % 6], B[j]))
            bm.faces.new(rings[0])
            bm.faces.new(rings[-1][::-1])
            a._finish(f"Wire{k}", bm, "alf_wire")
            # tie round the pole insulator's groove, and the wall insulator on its pin
            for nm, c, rr in ((f"Tie{k}", Vector((x, -0.59, z)), 0.15), (f"TieW{k}", Vector((x, wall + 0.5, zw)), 0.15)):
                a.lathe(nm, [(rr - 0.05, -0.05), (rr + 0.04, -0.05), (rr + 0.04, 0.05), (rr - 0.05, 0.05)], "alf_wire",
                        seg=12, loc=c, closed=True)
            a.lathe(f"Knob{k}", [(0, -0.3), (0.2, -0.3), (0.21, -0.2), (0.12, -0.07), (0.12, 0.07), (0.19, 0.16),
                                 (0.17, 0.28), (0, 0.32)], "alp_insul", seg=12, loc=(x, wall + 0.5, zw))
        # wall bracket: back plate, two arms, a shelf the insulators stand on
        a.rbox("Shelf", (-1.95, wall + 0.24, zw - 0.42), (1.95, wall + 0.76, zw - 0.27), "alp_galv_dk", bev=0.02)
        a.rbox("Plate", (-1.95, wall - 0.06, zw - 0.62), (1.95, wall + 0.1, zw - 0.2), "alp_galv_dk", bev=0.02)
        for s in (-1.2, 0.35, 1.2):
            a.rbox(f"Arm{s}", (s - 0.08, wall, zw - 0.55), (s + 0.08, wall + 0.6, zw - 0.36), "alp_galv_dk", bev=0.015)
        # weatherhead and conduit taking the supply down into the building
        a.tube("Riser", (-0.05, wall + 0.2, zw - 2.6), (-0.05, wall + 0.2, zw - 0.3), 0.13, 0.13, "alp_galv", seg=10)
        a.rbox("Entry", (-0.42, wall - 0.06, zw - 3.3), (0.32, wall + 0.42, zw - 2.5), "alp_galv", bev=0.04)
        a.rec["notes"] = ("Three wires from UtilityPoleA to a wall bracket 28.2 in front of it. Built in the pole's "
                          "frame; the bracket back is the front (-Y) end.")


def mattress(lib):
    with lib.asset("MattressGrubbyA", category="Beds", collision="Box") as a:
        hw, hl, T = 3.62, 3.82, 1.1
        rng = random.Random(8)
        btn = [(x, y) for x in (-2.4, -0.8, 0.8, 2.4) for y in (-2.7, -0.9, 0.9, 2.7)]

        def slump(p):   # soft sag plus a dimple at each button
            x, y, z = p
            d = 0.1 * sum(math.exp(-((x - bx) ** 2 + (y - by) ** 2) / 0.4) for bx, by in btn)
            top = max(0.0, z / T)
            edge = max(0.0, 1 - max(abs(x) / hw, abs(y) / hl) ** 4)
            z += (0.13 * edge - d) * (top > 0.9) - 0.0
            z += 0.14 * math.sin(y * 0.8 + 0.6) * math.cos(x * 0.45)
            return Vector((x + 0.05 * math.sin(y * 1.3), y, z))

        def grid_top(nx=18, ny=20):
            bm = bmesh.new()
            rc = 0.55

            def rr(u, v, inset):   # square grid squeezed onto a rounded rectangle
                x, y = u * (hw - inset), v * (hl - inset)
                cx, cy = hw - rc, hl - rc
                if abs(x) > cx and abs(y) > cy:
                    dx, dy = abs(x) - cx, abs(y) - cy
                    m, L = max(dx, dy), math.hypot(dx, dy)
                    if L > 1e-6:
                        x = math.copysign(cx + dx * m / L, x)
                        y = math.copysign(cy + dy * m / L, y)
                return x, y
            layers = {}
            for name, z, ins in (("t", T, 0.1),):
                layers[name] = [[bm.verts.new(slump((*rr(2 * i / nx - 1, 2 * j / ny - 1, ins), z))) for i in range(nx + 1)]
                                for j in range(ny + 1)]
                g = layers[name]
                for j in range(ny):
                    for i in range(nx):
                        bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
            rim = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + \
                  [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
            mids = []
            for z in (0.16, T / 2, T - 0.16):
                mids.append([bm.verts.new(slump((*rr(2 * i / nx - 1, 2 * j / ny - 1, 0.0 if z != T / 2 else 0.05), z)))
                             for i, j in rim])
            under = [bm.verts.new(slump((*rr(2 * i / nx - 1, 2 * j / ny - 1, 0.1), 0.0))) for i, j in rim]
            bm.faces.new(under[::-1])   # the back, against the wall
            loops = [under] + mids + [[layers["t"][j][i] for i, j in rim]]
            for A, B in zip(loops, loops[1:]):
                for k in range(len(rim)):
                    m = (k + 1) % len(rim)
                    bm.faces.new((A[k], A[m], B[m], B[k]))
            path = {z: [v.co.copy() for v in L] for z, L in (("lo", mids[0]), ("hi", mids[2]))}
            a._finish("Body", bm, "alf_tick", sharp=70)
            return path

        path = grid_top()
        for nm, pts in path.items():   # piping round both edges
            bm = bmesh.new()
            n = len(pts)
            rings = []
            for i in range(0, n, 2):
                p = pts[i]
                t = (pts[(i + 2) % n] - pts[i - 2]).normalized()
                o = Vector((t.y, -t.x, 0)).normalized()
                up = Vector((0, 0, 1))
                rings.append([bm.verts.new(p + o * 0.075 * math.cos(TAU * j / 5) + up * 0.075 * math.sin(TAU * j / 5))
                              for j in range(5)])
            for A, B in zip(rings, rings[1:] + rings[:1]):
                for j in range(5):
                    bm.faces.new((A[j], A[(j + 1) % 5], B[(j + 1) % 5], B[j]))
            a._finish(f"Piping_{nm}", bm, "alf_piping")
        for k, (x, y) in enumerate(btn):
            p = slump((x, y, T))
            a.lathe(f"Button{k}", [(0, -0.05), (0.13, -0.05), (0.13, 0.02), (0.07, 0.05), (0, 0.055)], "alf_piping", seg=8,
                    loc=p)
        # stains: rings of points on the slumped face, darker heart on top
        for k, (cx, cy, r, sw, lift) in enumerate(((-1.5, 1.7, 1.35, "alf_stain", 0.035), (-1.65, 1.6, 0.8, "alf_stain_dk", 0.055),
                                                   (1.7, -1.9, 1.15, "alf_stain", 0.035), (0.7, -0.7, 0.55, "alf_stain", 0.035),
                                                   (1.55, -2.1, 0.55, "alf_stain_dk", 0.055), (2.3, 2.3, 0.6, "alf_stain", 0.035))):
            ph = [rng.uniform(0, TAU) for _ in range(3)]
            bm = bmesh.new()
            seg, nr = 20, max(3, int(r / 0.19))
            wob = [1 + 0.13 * math.sin(2 * t + ph[0]) + 0.1 * math.sin(3 * t + ph[1]) + 0.05 * math.sin(7 * t + ph[2])
                   for t in (TAU * i / seg for i in range(seg))]

            def at(q, i, out):
                t = TAU * i / seg
                return slump((cx + q * r * wob[i] * math.cos(t), cy + q * r * wob[i] * math.sin(t), T)) + Vector((0, 0, out))
            c = bm.verts.new(slump((cx, cy, T)) + Vector((0, 0, lift)))
            prev = None
            for j in range(1, nr + 2):
                ring = [bm.verts.new(at(min(j, nr) / nr, i, lift if j <= nr else -0.03)) for i in range(seg)]
                for i in range(seg):
                    m = (i + 1) % seg
                    bm.faces.new((c, ring[i], ring[m]) if prev is None else (prev[i], ring[i], ring[m], prev[m]))
                prev = ring
            a._finish(f"Stain{k}", bm, sw, recalc=False, sharp=60)
        a.rec["notes"] = "Thrown-out queen mattress, lying flat with the stained face up; lean it on a wall in Studio."


if __name__ == "__main__":
    lib = Library("gen_alley_fixes")
    downpipe(lib, 42)
    downpipe(lib, 60)
    wire_span(lib)
    mattress(lib)
    lib.finish()
