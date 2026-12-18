"""Generate the Achilles v3 CAD: rev 0.2 cut set (DXF) and assembly (STEP).

Units: millimeters. Flat panels are cut at SendCutSend.
Hole positions are placeholder until confirmed against the BotKits
RP-GM-22-12V780 drawing (4x M2 gearbox mount, spec sheet in BOM links)
and the EMAX 2306 drawing (16x16 M3 pattern) before ordering.
"""
import math, os
os.makedirs("cad/out", exist_ok=True)
import ezdxf

CORNER_BULGE = math.tan(math.pi / 8)  # 90-degree arc

def _lwpoly(msp, pts, closed=True):
    msp.add_lwpolyline(pts, format="xyb", close=closed)

def rounded_rect(msp, w, h, r):
    pts = [
        (r, 0, 0, 0, 0), (w - r, 0, 0, 0, CORNER_BULGE),
        (w, r, 0, 0, 0), (w, h - r, 0, 0, CORNER_BULGE),
        (w - r, h, 0, 0, 0), (r, h, 0, 0, CORNER_BULGE),
        (0, h - r, 0, 0, 0), (0, r, 0, 0, CORNER_BULGE),
    ]
    _lwpoly(msp, pts)

def stadium(msp, x0, x1, cy, r=2.0):
    pts = [(x0, cy - r, 0, 0, 0), (x1, cy - r, 0, 0, 1),
           (x1, cy + r, 0, 0, 0), (x0, cy + r, 0, 0, 1)]
    _lwpoly(msp, pts)

def new_doc():
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.MM
    return doc, doc.modelspace()

def save(doc, name):
    path = f"cad/out/{name}"
    doc.saveas(path)
    print("wrote", path)

def holes(msp, pts, d=3.2):
    for (x, y) in pts:
        msp.add_circle((x, y), d / 2)

# deck 150 x 130, UHMW 3/8 in; PCB mounts under deck at the 54 x 39 grid
doc, msp = new_doc()
rounded_rect(msp, 150, 130, 6)
holes(msp, [(6, 6), (144, 6), (6, 124), (144, 124),
            (75, 6), (75, 124), (6, 65), (144, 65)])
holes(msp, [(45, 78), (99, 78), (45, 117), (99, 117)], d=2.7)  # PCB M2.5
stadium(msp, 55, 95, 45)   # battery strap slot
stadium(msp, 55, 95, 85)   # battery strap slot
save(doc, "deck_uhmw_375in.dxf")

# rear wall 150 x 40, UHMW 3/8 in
doc, msp = new_doc()
rounded_rect(msp, 150, 40, 4)
holes(msp, [(6, 6), (144, 6), (6, 34), (144, 34), (75, 6), (75, 34)])
save(doc, "rear_wall_uhmw_375in.dxf")

# side rail 130 x 40, UHMW 3/8 in, qty 2
doc, msp = new_doc()
rounded_rect(msp, 130, 40, 4)
holes(msp, [(6, 6), (124, 6), (6, 34), (124, 34), (65, 6), (65, 34)])
save(doc, "side_rail_uhmw_375in.dxf")

# front wedge, AR500 0.048 in, 150 x 84 flat plate mounted at 32 deg,
# blade notch cut through the center, bolted to both side rails
doc, msp = new_doc()
_lwpoly(msp, [(0, 0, 0, 0, 0), (150, 0, 0, 0, 0), (150, 84, 0, 0, 0), (0, 84, 0, 0, 0)])
_lwpoly(msp, [(37, 26.2, 0, 0, 0), (113, 26.2, 0, 0, 0), (113, 54.6, 0, 0, 0), (37, 54.6, 0, 0, 0)])
holes(msp, [(15, 74), (15, 82), (135, 74), (135, 82)])
save(doc, "front_wedge_ar500_0048in.dxf")

# weapon motor mount plate, 6061 aluminum 3/16 in (4.76 mm)
# holds the EMAX 2306 base-on; 16 x 16 M3 motor pattern, center bore for the
# bell, corner holes for the standoffs down to the deck, wire pass slot
doc, msp = new_doc()
rounded_rect(msp, 60, 55, 4)
msp.add_circle((30, 27.5), 15.2)                       # bell clearance bore
holes(msp, [(22, 19.5), (38, 19.5), (22, 35.5), (38, 35.5)])   # 16x16 M3
holes(msp, [(6, 6), (54, 6), (6, 49), (54, 49)])               # standoffs M3
stadium(msp, 36, 46, 46, r=2.0)                        # motor wire pass
save(doc, "motor_mount_6061_0187in.dxf")

# blade shroud cap, UHMW 3/8 in, sits above the blade plane
doc, msp = new_doc()
rounded_rect(msp, 110, 20, 4)
holes(msp, [(6, 6), (104, 6), (6, 14), (104, 14)])
save(doc, "blade_shroud_uhmw_375in.dxf")

# ---- preview render ----
def flatten(p1, p2, bulge, n=16):
    if abs(bulge) < 1e-9:
        return [p1, p2]
    theta = 4 * math.atan(bulge)
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    L = math.hypot(dx, dy)
    R = L / (2 * math.sin(abs(theta) / 2))
    mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
    nx, ny = -dy / L, dx / L
    sign = 1 if bulge > 0 else -1
    h = sign * R * math.cos(theta / 2)
    c = (mid[0] + nx * h, mid[1] + ny * h)
    a0 = math.atan2(p1[1] - c[1], p1[0] - c[0])
    a1 = math.atan2(p2[1] - c[1], p2[0] - c[0])
    if bulge > 0 and a1 < a0: a1 += 2 * math.pi
    if bulge < 0 and a1 > a0: a1 -= 2 * math.pi
    return [(c[0] + R * math.cos(a0 + (a1 - a0) * i / n),
             c[1] + R * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

panels = ["deck_uhmw_375in", "rear_wall_uhmw_375in", "side_rail_uhmw_375in",
          "front_wedge_ar500_0048in", "motor_mount_6061_0187in",
          "blade_shroud_uhmw_375in"]
fig, axes = plt.subplots(2, 3, figsize=(14, 8))
for ax, name in zip(axes.flat, panels):
    d = ezdxf.readfile(f"cad/out/{name}.dxf")
    for e in d.modelspace():
        t = e.dxftype()
        if t == "LINE":
            s, en = e.dxf.start, e.dxf.end
            ax.plot([s[0], en[0]], [s[1], en[1]], "k-", lw=1)
        elif t == "LWPOLYLINE":
            pts = list(e.get_points("xyb"))
            rng = len(pts) if e.closed else len(pts) - 1
            for i in range(rng):
                p1, p2 = pts[i], pts[(i + 1) % len(pts)]
                seg = flatten(p1[:2], p2[:2], p1[2])
                ax.plot([p[0] for p in seg], [p[1] for p in seg], "k-", lw=1)
        elif t == "CIRCLE":
            ax.add_patch(plt.Circle(e.dxf.center, e.dxf.radius, fill=False, ec="r", lw=1))
    ax.set_aspect("equal"); ax.set_title(name, fontsize=8)
    ax.grid(True, alpha=.3)
plt.tight_layout()
plt.savefig("cad/out/panels_preview.png", dpi=110)
print("wrote cad/out/panels_preview.png")

# ---- 3D assembly (rev 0.4) ----
# Detail parts use the documented dimensions only: 85 mm blade, ECO II 2306
# can-class motor, 22 mm gearmotors, 40 mm wheels, 4S 650 mAh pack, 60x45 PCB.
from build123d import *

UHMW_T = 9.53

deck = Pos(0, 0, UHMW_T / 2) * Box(150, 130, UHMW_T)
rear = Pos(0, 65 + UHMW_T / 2, UHMW_T + 20) * Box(150, UHMW_T, 40)
sideL = Pos(-(75 + UHMW_T / 2), 0, UHMW_T + 20) * Box(UHMW_T, 130, 40)
sideR = Pos(75 + UHMW_T / 2, 0, UHMW_T + 20) * Box(UHMW_T, 130, 40)
# full-width AR500 scoop: leading edge on the floor, top edge laps the
# side rails; a notch lets the blade sweep through the plate
wedge = Pos(0, -90.6, 22.76) * Rot(X=32) * Box(150, 84, 1.22)
blade_slot = Pos(0, -92, 17.5) * Box(76, 24, 33)
wedge = wedge - blade_slot
standoffs = [Pos(x, y, UHMW_T + 20) * Cylinder(radius=4, height=40)
             for x, y in [(-63, 53), (63, 53), (-63, -53), (63, -53)]]
mplate = Pos(0, -74, 32.5) * Box(60, 4.76, 55)            # motor mount, vertical

# EMAX ECO II 2306 placeholder: stator base, bell, top cap, shaft
mot_base = Pos(0, -89, 40) * Rot(X=90) * Cylinder(radius=14, height=6)
mot_bell = Pos(0, -89, 52) * Rot(X=90) * Cylinder(radius=17, height=17)
mot_cap = Pos(0, -89, 62) * Rot(X=90) * Cylinder(radius=15, height=3)
mot_shaft = Pos(0, -89, 65) * Rot(X=90) * Cylinder(radius=2.5, height=6)

# 85 mm saw blade: disc with a polar array of teeth, hub and shaft
tooth_n = 28
teeth = [Pos(42.5 * math.cos(2 * math.pi * i / tooth_n),
             -92 + 42.5 * math.sin(2 * math.pi * i / tooth_n), 46)
         * Rot(X=90) * Rot(Z=2 * math.pi * i / tooth_n)
         * Box(6, 4.5, 1.5) for i in range(tooth_n)]
blade_disc = Pos(0, -92, 46) * Rot(X=90) * Cylinder(radius=42.5, height=1.5)
blade_hub = Pos(0, -92, 46) * Rot(X=90) * Cylinder(radius=9, height=4)
blade_shaft = Pos(0, -92, 55) * Rot(X=90) * Cylinder(radius=3, height=20)
shroud = Pos(0, -92, 93.3) * Box(110, 16, UHMW_T)         # above the blade plane
post_h = 88.535 - UHMW_T
posts = [Pos(x, -92, UHMW_T + post_h / 2) * Box(8, 8, post_h) for x in (-50, 50)]

# drivetrain: 22 mm planetary gearmotors at the rear, 40 mm wheels
gear_motor_L = Pos(-58, 52, UHMW_T + 11) * Rot(Y=90) * Cylinder(radius=11, height=60)
gear_motor_R = Pos(58, 52, UHMW_T + 11) * Rot(Y=90) * Cylinder(radius=11, height=60)
gbx_L = Pos(-58, 52, UHMW_T + 11 + 34) * Rot(Y=90) * Cylinder(radius=11.5, height=8)
gbx_R = Pos(58, 52, UHMW_T + 11 + 34) * Rot(Y=90) * Cylinder(radius=11.5, height=8)
wheel_L = Pos(-58, 88, UHMW_T + 11) * Rot(Y=90) * Cylinder(radius=20, height=12)
wheel_R = Pos(58, 88, UHMW_T + 11) * Rot(Y=90) * Cylinder(radius=20, height=12)

# battery: 4S 650 mAh hardcase pack, centered, strapped
batt = Pos(0, 18, UHMW_T + 19) * Box(72, 36, 34)

# control PCB under the deck center, 60 x 45 x 1.6
pcb = Pos(0, -12, UHMW_T / 2 - 0.8) * Box(60, 45, 1.6)

asm = Compound(children=[deck, rear, sideL, sideR, wedge] + standoffs +
               [mplate, mot_base, mot_bell, mot_cap, mot_shaft] +
               [blade_disc, blade_hub, blade_shaft] + teeth +
               [shroud] + posts +
               [gear_motor_L, gear_motor_R, gbx_L, gbx_R, wheel_L, wheel_R] +
               [batt, pcb])
export_step(asm, "cad/out/achilles_v3_rev0-4.step")
bb = asm.bounding_box()
print("STEP bbox mm:", bb.size)
print("wrote cad/out/achilles_v3_rev0-4.step")
