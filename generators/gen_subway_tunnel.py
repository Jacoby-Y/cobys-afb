"""Subway tunnel kit: bored running tunnel that leaves a station and fades into darkness.

Made for Market Street Station (Cleaning Contracts, BBC_Station_FullMap), reusable for any underground line.
1 unit = 1 stud. Pivot bottom centre. Tunnel pieces run along Y; front (-Y) faces back toward the station.

Bore cross-section (shared by every piece): horseshoe, inner half-width HW = 8 (16 wide), vertical walls up to
ZS = 6.6, then a half-circle of radius 8, so the inner crown is at z 14.6. Invert (tunnel floor) top at z 0.6,
so place the pivot 0.6 below the track-bed top. Lining 1.0 thick (outer 18 wide, outer crown z 15.6).

- TunnelBore12      straight bored segment, 12 long, tiles along Y. Two segment rings (at y 3 and 9), walkway
                    ledge + 4 cable runs on cable brackets along the -X wall, drip / soot streaks on the +X wall.
                    Turn it 180 deg to put the cables on the other side.
- TunnelPortal20    station headwall with the tunnel mouth, 18 wide x 20.45 tall (platform hall 19.8 + 0.65 under
                    the track bed). Concrete surround ring, coping and a white tunnel-number plate.
- TunnelPortal16    same, 16.25 tall for low (undercroft) ceilings.
- TunnelEndCap      black plug that closes the far end of a bore (sits inside the lining).
- TunnelDarkCard    see-through black card filling the bore: stack a few towards the end cap so the tunnel fades
                    out instead of ending at a wall. Non-colliding.
- TunnelSignalRed / TunnelSignalGreen   wall-mounted 2-aspect colour-light signal, red or green lit. Pivot = wall.
- TunnelLamp        caged bulkhead wall lamp, warm, PointLight 0.3. Pivot = wall.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_core"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_common import Library, R  # noqa: E402
from palette import PALETTE, REFLECTANCE  # noqa: E402

PALETTE.update({
    "tun_lining": ("4E4A45", 0.85, 0.0, "SmoothPlastic", 0),     # sooty precast concrete
    "tun_rib": ("3D3A36", 0.85, 0.0, "SmoothPlastic", 0),        # segment ring flanges, darker
    "tun_invert": ("3B3936", 0.9, 0.0, "SmoothPlastic", 0),      # wet tunnel floor
    "tun_ledge": ("66635C", 0.85, 0.0, "SmoothPlastic", 0),      # walkway ledge
    "tun_edge": ("B9B39E", 0.6, 0.0, "SmoothPlastic", 0),        # dirty white edge line
    "tun_grime": ("3A3631", 0.9, 0.0, "SmoothPlastic", 0),       # drip and soot streaks
    "tun_cable": ("141416", 0.7, 0.0, "SmoothPlastic", 0),
    "tun_headwall": ("8F908C", 0.8, 0.0, "SmoothPlastic", 0),    # matches the station structure grey
    "tun_surround": ("4E5154", 0.8, 0.0, "SmoothPlastic", 0),
    "tun_void": ("050506", 1.0, 0.0, "SmoothPlastic", 0),
    "tun_dark_card": ("050506", 1.0, 0.0, "SmoothPlastic", 0.45),
    "tun_plate": ("E6E3D8", 0.5, 0.0, "SmoothPlastic", 0),
    "tun_sig_red": ("FF3524", 0.3, 0.0, "Neon", 0),
    "tun_sig_green": ("33F07A", 0.3, 0.0, "Neon", 0),
    "tun_lens_red_off": ("4A1512", 0.15, 0.0, "SmoothPlastic", 0),
    "tun_lens_green_off": ("103A22", 0.15, 0.0, "SmoothPlastic", 0),
    "tun_lamp_glow": ("E9C88E", 0.3, 0.0, "Neon", 0),
})
REFLECTANCE.update({"tun_lens_red_off": 0.15, "tun_lens_green_off": 0.15})

HW = 8.0          # inner half width
ZS = 6.6          # spring line (top of the vertical walls)
INV = 0.6         # invert (floor) top
T = 1.0           # lining thickness
SEG = 12.0        # segment length
ARC = 24          # arc steps over the crown


# ------------------------------------------------------------------ profiles and helpers
def horseshoe(hw, z_lo, zs=ZS, n=ARC):
    """Inner/outer line of the bore, left floor -> over the crown -> right floor, as (x, z)."""
    pts = [(-hw, z_lo)]
    for i in range(n + 1):
        t = math.pi - math.pi * i / n
        pts.append((hw * math.cos(t), zs + hw * math.sin(t)))
    pts.append((hw, z_lo))
    return pts


def shell(a, role, inner, outer, y0, y1, swatch):
    """Extrude the band between two matching profile lines along Y (lining, rings)."""
    bm = bmesh.new()
    I0 = [bm.verts.new((x, y0, z)) for x, z in inner]
    I1 = [bm.verts.new((x, y1, z)) for x, z in inner]
    O0 = [bm.verts.new((x, y0, z)) for x, z in outer]
    O1 = [bm.verts.new((x, y1, z)) for x, z in outer]
    n = len(inner)
    for i in range(n - 1):
        bm.faces.new((I0[i], I0[i + 1], I1[i + 1], I1[i]))
        bm.faces.new((O0[i], O1[i], O1[i + 1], O0[i + 1]))
        bm.faces.new((I0[i], O0[i], O0[i + 1], I0[i + 1]))
        bm.faces.new((I1[i], I1[i + 1], O1[i + 1], O1[i]))
    for i in (0, n - 1):
        bm.faces.new((I0[i], I1[i], O1[i], O0[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return a._finish(role, bm, swatch)


def prism_xz(a, role, outline, y0, y1, swatch, bev=0.0):
    """Extrude a simple (may be concave) XZ outline along Y."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y0, z)) for x, z in outline]
    f = bm.faces.new(vs)
    res = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, y1 - y0, 0), verts=[g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev > 0:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > 0.5]
        bmesh.ops.bevel(bm, geom=sharp, offset=bev, offset_type="OFFSET", segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return a._finish(role, bm, swatch)


def rod(a, role, pts, r, swatch, sides=6):
    """Low-poly round rod through points that run mostly along Y (cables). Capped ends."""
    bm = bmesh.new()
    rings = []
    for k, p in enumerate(pts):
        p = Vector(p)
        nxt = Vector(pts[min(k + 1, len(pts) - 1)])
        prv = Vector(pts[max(k - 1, 0)])
        tng = (nxt - prv).normalized()
        u = Vector((1, 0, 0))
        v = tng.cross(u).normalized()
        u = v.cross(tng).normalized()
        rings.append([bm.verts.new(p + r * (math.cos(t) * u + math.sin(t) * v))
                      for t in (math.tau * j / sides for j in range(sides))])
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        for j in range(sides):
            bm.faces.new((A[j], A[(j + 1) % sides], B[(j + 1) % sides], B[j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return a._finish(role, bm, swatch)


def no_collide(a, *roles):
    for ob in a.parts:
        if not roles or any(ob.name.endswith("_" + r) for r in roles):
            ob["collide"] = False


# ------------------------------------------------------------------ TunnelBore12
def bore(lib):
    with lib.asset("TunnelBore12", category="Subway", collision="Default",
                   notes="Straight bored running-tunnel segment, 12 long along Y, tiles end to end (segment rings at "
                         "y 3 and 9, so joints fall on plain lining). Inner 16 wide, crown z 14.6; invert (floor) top "
                         "z 0.6 = track-bed level. Walkway ledge (top z 2.4) and 4 cable runs on brackets along the "
                         "-X wall, drip/soot streaks on the +X wall. Turn 180 to swap sides. Cables and brackets are "
                         "non-colliding. Tracks are not included: lay the station's track models inside.") as a:
        inner = horseshoe(HW, 0.0)
        outer = horseshoe(HW + T, 0.0)
        shell(a, "Lining", inner, outer, 0.0, SEG, "tun_lining")
        a.rbox("Invert", (-HW - 0.05, 0.0, 0.0), (HW + 0.05, SEG, INV), "tun_invert")
        # segment rings: flange 0.5 wide, 0.14 proud, embedded 0.05 into the lining
        for yc in (3.0, 9.0):
            shell(a, f"Ring{int(yc)}", horseshoe(HW - 0.14, INV - 0.05), horseshoe(HW + 0.05, INV - 0.05),
                  yc - 0.25, yc + 0.25, "tun_rib")
        # walkway ledge along the -X wall
        a.rbox("Ledge", (-HW - 0.05, 0.0, 0.0), (-HW + 1.6, SEG, 2.4), "tun_ledge", bev=0.05)
        a.rbox("LedgeEdge", (-HW + 1.38, 0.0, 2.36), (-HW + 1.62, SEG, 2.43), "tun_edge")
        # cable brackets every 3 studs (y 1.5, 4.5, 7.5, 10.5), 4 arms each
        arms = (3.4, 4.05, 4.7, 5.35)
        for yb in (1.5, 4.5, 7.5, 10.5):
            a.rbox(f"Strut{yb}", (-HW - 0.1, yb - 0.1, 3.05), (-HW + 0.12, yb + 0.1, 5.75), "steel_dk", bev=0.02)
            for k, za in enumerate(arms):
                a.rbox(f"Arm{yb}_{k}", (-HW + 0.1, yb - 0.07, za - 0.07), (-HW + 0.85, yb + 0.07, za),
                       "steel_dk", bev=0.015)
                a.rbox(f"Lip{yb}_{k}", (-HW + 0.79, yb - 0.07, za - 0.02), (-HW + 0.86, yb + 0.07, za + 0.14),
                       "steel_dk")
        # 4 cable runs sagging between brackets (horizontal tangent at y 0 and 12, so segments join smoothly)
        radii = (0.13, 0.11, 0.12, 0.09)
        for k, za in enumerate(arms):
            r = radii[k]
            x = -HW + 0.5 - 0.04 * k
            pts = []
            for i in range(33):
                y = SEG * i / 32
                f = ((y - 1.5) % 3.0) / 3.0          # 0 at a bracket, 0.5 mid-span
                sag = 0.16 * 4 * f * (1 - f)
                pts.append((x, y, za + r - 0.06 - sag))
            rod(a, f"Cable{k}", pts, r, "tun_cable")
        no_collide(a, "Cable0", "Cable1", "Cable2", "Cable3")
        for ob in a.parts:
            if ob["swatch"] == "steel_dk":
                ob["collide"] = False
        # drip and soot streaks on the +X wall (0.06 proud, wider at the top)
        for yc, w, z0, z1 in ((2.3, 0.9, 1.0, 6.3), (7.6, 0.5, 2.8, 6.4)):
            a.rbox(f"Streak{yc}", (HW - 0.06, yc - w / 4, z0), (HW + 0.03, yc + w / 4, z1), "tun_grime",
                   taper=(1.0, 2.0))
        # soot band along the floor line on both walls (brake dust)
        a.rbox("SootR", (HW - 0.05, 0.0, INV - 0.05), (HW + 0.03, SEG, INV + 0.9), "tun_grime")
        no_collide(a, "Streak2.3")


# ------------------------------------------------------------------ portals
def portal(lib, name, H):
    with lib.asset(name, category="Subway", collision="Default",
                   notes=f"Station headwall with the tunnel mouth, 18 wide x {H} tall x 1.6 deep (+0.35 surround in "
                         f"front). Opening = the TunnelBore12 inner line inset 0.15 (15.7 wide, crown z 14.45), floor "
                         f"strip at z 0.6. Front (-Y) faces the platform. Put the first TunnelBore12 so it starts "
                         f"0.3 inside the back face (y +0.5 from the pivot's y). Pivot = bottom centre of the bbox.") as a:
        ho = HW - 0.15
        opening = horseshoe(ho, 0.0)
        wall = [(-9.0, 0.0), (-9.0, H), (9.0, H), (9.0, 0.0)] + opening[::-1]
        prism_xz(a, "Headwall", wall, -0.8, 0.8, "tun_headwall", bev=0.04)
        band = horseshoe(ho + 1.0, 0.0) + opening[::-1]
        prism_xz(a, "Surround", band, -1.05, -0.7, "tun_surround", bev=0.04)
        a.rbox("Floor", (-ho - 0.05, -1.05, 0.0), (ho + 0.05, 0.85, INV), "tun_invert")
        # plinth along the bottom (track-bed level up to just above the rail) and coping on top
        a.rbox("Plinth", (-9.05, -0.95, 0.0), (-ho - 1.0, 0.0, 2.6), "tun_surround", bev=0.04)
        a.rbox("PlinthR", (ho + 1.0, -0.95, 0.0), (9.05, 0.0, 2.6), "tun_surround", bev=0.04)
        a.rbox("Coping", (-9.05, -1.0, H - 0.7), (9.05, 0.0, H - 0.05), "tun_surround", bev=0.04)
        if H > 18:
            # string course above the arch + tunnel number plate
            a.rbox("Course", (-9.05, -0.95, 16.3), (9.05, 0.0, 16.8), "tun_surround", bev=0.04)
            a.rbox("Plate", (-1.0, -0.86, 17.3), (1.0, -0.6, 18.4), "tun_plate", bev=0.05)
            a.rbox("PlateRim", (-1.1, -0.84, 17.2), (1.1, -0.7, 18.5), "black", bev=0.04)
        else:
            a.rbox("Plate", (-0.7, -1.17, 14.6), (0.7, -0.95, 15.3), "tun_plate", bev=0.04)
            a.rbox("PlateRim", (-0.78, -1.12, 14.52), (0.78, -1.0, 15.38), "black", bev=0.03)


# ------------------------------------------------------------------ end cap and dark card
def end_cap(lib):
    with lib.asset("TunnelEndCap", category="Subway", collision="Box",
                   notes="Black plug that closes the far end of a bore: fills the TunnelBore12 inner line (+0.1 into "
                         "the lining), 0.4 thick, from z 0 (put it on the bore pivot height). Front -Y faces the "
                         "station. With a few TunnelDarkCard in front it reads as a tunnel going on into the dark.") as a:
        prism_xz(a, "Plug", [(-HW - 0.1, 0.0)] + horseshoe(HW + 0.1, 0.0)[1:-1] + [(HW + 0.1, 0.0)],
                 -0.2, 0.2, "tun_void")


def dark_card(lib):
    with lib.asset("TunnelDarkCard", category="Subway", collision="Box",
                   notes="See-through black card (Transparency 0.45) that fills the bore inner line, 0.05 thick, "
                         "non-colliding. Stack 3-5 of them every 8-12 studs before the TunnelEndCap so the tunnel "
                         "fades to black.") as a:
        prism_xz(a, "Card", [(-HW + 0.02, INV)] + horseshoe(HW - 0.02, INV)[1:-1] + [(HW - 0.02, INV)],
                 -0.025, 0.025, "tun_dark_card")
        no_collide(a)


# ------------------------------------------------------------------ signal
def signal(lib, name, lit):
    with lib.asset(name, category="Subway", collision="Box", pivot="wall",
                   notes=f"Tunnel colour-light signal, 2 aspects (red over green), {lit} lit. Wall-mounted: pivot = "
                         "centre of the back face, back +Y on the wall. Head 0.9 wide x 2.0 tall; lenses face -Y "
                         "(towards the oncoming train). Mount with the bottom ~4.5 above the track bed. "
                         "PointLight 0.3 on the lit lens.") as a:
        # wall bracket
        a.rbox("BackPlate", (-0.35, -0.12, -0.15), (0.35, 0.0, 2.05), "steel_dk", bev=0.02)
        a.rbox("Arm", (-0.12, -0.3, 0.6), (0.12, -0.1, 1.4), "steel_dk", bev=0.02)
        # housing with rounded top
        a.rbox("Housing", (-0.45, -0.85, 0.0), (0.45, -0.28, 1.9), "black", bev=0.1, seg=2)
        for zc, colour in ((1.38, "red"), (0.55, "green")):
            sw = f"tun_sig_{colour}" if lit == colour else f"tun_lens_{colour}_off"
            a.tube(f"Lens{colour}", (0, -0.84, zc), (0, -0.9, zc), 0.25, 0.24, sw, seg=20)
            a.tube(f"LensRing{colour}", (0, -0.83, zc), (0, -0.89, zc), 0.31, 0.31, "blk_metal", seg=20)
            # hood: half tube over the top of the lens
            bm = bmesh.new()
            ri, ro = 0.32, 0.37
            steps = 10
            vi0 = [bm.verts.new((ri * math.cos(math.pi * i / steps), -0.8, zc + ri * math.sin(math.pi * i / steps)))
                   for i in range(steps + 1)]
            vo0 = [bm.verts.new((ro * math.cos(math.pi * i / steps), -0.8, zc + ro * math.sin(math.pi * i / steps)))
                   for i in range(steps + 1)]
            vi1 = [bm.verts.new((v.co.x, -1.25, v.co.z - 0.04)) for v in vi0]
            vo1 = [bm.verts.new((v.co.x, -1.25, v.co.z - 0.04)) for v in vo0]
            for i in range(steps):
                bm.faces.new((vi0[i], vi0[i + 1], vi1[i + 1], vi1[i]))
                bm.faces.new((vo0[i], vo1[i], vo1[i + 1], vo0[i + 1]))
                bm.faces.new((vi1[i], vi1[i + 1], vo1[i + 1], vo1[i]))
                bm.faces.new((vi0[i], vo0[i], vo0[i + 1], vi0[i + 1]))
            for i in (0, steps):
                bm.faces.new((vi0[i], vi1[i], vo1[i], vo0[i]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            a._finish(f"Hood{colour}", bm, "black")
        # identification plate under the head
        a.rbox("IdPlate", (-0.3, -0.62, -0.55), (0.3, -0.5, -0.12), "tun_plate", bev=0.02)
        a.rbox("IdPost", (-0.05, -0.5, -0.4), (0.05, -0.28, 0.05), "steel_dk")
        role = "Lensred" if lit == "red" else "Lensgreen"
        a.light(role, kind="PointLight", brightness=0.3, range_=8,
                color="FF3A2A" if lit == "red" else "3CFF84")


# ------------------------------------------------------------------ lamp
def lamp(lib):
    with lib.asset("TunnelLamp", category="Subway", collision="Box", pivot="wall",
                   notes="Caged bulkhead wall lamp for tunnels, warm and dim (PointLight 0.3, range 14). Pivot = back "
                         "centre on the wall, glass faces -Y. 1.3 wide x 0.85 tall x 0.5 deep.") as a:
        a.rbox("Base", (-0.65, -0.18, -0.42), (0.65, 0.0, 0.42), "blk_metal", bev=0.08, seg=2)
        a.rbox("Glow", (-0.5, -0.42, -0.28), (0.5, -0.12, 0.28), "tun_lamp_glow", bev=0.12, seg=3)
        # cage: 3 wire staples over the glass, legs back into the base
        for k, zc in enumerate((-0.15, 0.0, 0.15)):
            a.rbox(f"Bar{k}", (-0.58, -0.47, zc - 0.025), (0.58, -0.4, zc + 0.025), "blk_metal")
            for sx in (-1, 1):
                a.rbox(f"Leg{k}{sx}", (sx * 0.58 - 0.025, -0.47, zc - 0.025), (sx * 0.58 + 0.025, -0.15, zc + 0.025),
                       "blk_metal")
        a.light("Glow", kind="PointLight", brightness=0.3, range_=14, color="FFD9A0")


if __name__ == "__main__":
    lib = Library("gen_subway_tunnel")
    bore(lib)
    portal(lib, "TunnelPortal20", 20.45)
    portal(lib, "TunnelPortal16", 16.25)
    end_cap(lib)
    dark_card(lib)
    signal(lib, "TunnelSignalRed", "red")
    signal(lib, "TunnelSignalGreen", "green")
    lamp(lib)
    lib.finish()
