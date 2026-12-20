"""Achilles v3 rev 1.0: parametric model of the whole robot.

Units: mm. Axes: +X right, +Y forward (weapon end), +Z up, origin on the
floor under the chassis centre line.

Layout (top view, rear at the bottom):

        disk (AR500, vertical, belt driven, dead shaft)
     wedge |  uprights  | wedge
  +--------+----||----+--------+
  | weapon |    ||    | ESC,RX |   left bay: weapon motor, shaft through
  | motor  |    ||    | switch |   the left upright to the 24T pulley
  +--------+--front bulkhead---+
  |        battery (centred)   |
  |   L gearmotor  R gearmotor |   control PCB above, hung from the lid
  +---------rear bulkhead------+
  wheel        UHMW bumper     wheel

Every structural part is a flat profile, so each one exports as a DXF for
SendCutSend. Purchased parts are modelled from their drawings with their
catalogue mass, so the mass and CG report is honest.

build_parts() returns a list of Part records; gen_cad.py exports them and
runs the checks, tools/render_model.py renders them.
"""
import math
from dataclasses import dataclass, field
from build123d import (Box, Cylinder, Circle, Rectangle, RectangleRounded, Polygon, Pos, Rot,
                       Plane, Location, extrude, Sketch, Compound, Part as BPart,
                       Axis, Align, make_face, Polyline, fillet, Vector)

# ------------------------------------------------------------ parameters
# Change a number here, then run `python3 cad/gen_cad.py`: it rebuilds every
# part, the STEP and the DXFs, and fails if the change breaks a check.
# cad/README.md ("Changing the model") says what each group of numbers moves.
REV = "1.0"                # bump for a new cut set; names the STEP and renders
IN = 25.4
T_RAIL = 0.250 * IN        # 6061-T6 side rails, uprights, bulkheads
T_LID = 0.040 * IN         # Ti-6Al-4V lid and floor
T_WEDGE = 0.063 * IN       # Ti-6Al-4V wedge plates
T_DISK = 0.1875 * IN      # AR500 weapon disk, 3/16 in
T_BUMPER = 0.375 * IN      # UHMW rear corner bumpers

Z_FLOOR_BOT = 3.0                      # ground clearance under the floor
Z_FLOOR_TOP = Z_FLOOR_BOT + T_LID
Z_RAIL_TOP = 44.0
Z_LID_TOP = Z_RAIL_TOP + T_LID
RAIL_H = Z_RAIL_TOP - Z_FLOOR_TOP

RAIL_X_IN = 60.0                       # inner face of the side rails
RAIL_X_OUT = RAIL_X_IN + T_RAIL
UP_X_IN = 18.0                         # inner face of the weapon uprights
UP_X_OUT = UP_X_IN + T_RAIL

Y_REAR = -83.0                         # rear end of the side rails
Y_RAIL_TOP_END = 30.0                  # rail top edge ends, wedge slope starts
WEDGE_DEG = 40.0
Y_NOSE = Y_RAIL_TOP_END + (Z_RAIL_TOP - Z_FLOOR_TOP) / math.tan(math.radians(WEDGE_DEG))

# weapon
SHAFT_Y, SHAFT_Z = 62.0, 52.0
DISK_R = 50.0
SHAFT_D = 8.0                          # ISO 7379 shoulder bolt, 8 mm shoulder, M6
BOSS_R = 13.0
BRG_OD = 19.0                          # 698-2RS, 8 x 19 x 6
DISK_BORE = 22.0                       # disk pilots on the hub
HUB_BCD = 33.0                         # 4x M4 disk bolts
HUB_FLANGE_D = 44.0
LOCK_Y, LOCK_Z = 36.0, 56.0            # weapon lock pin through both uprights
UP_TOWER_Y = 21.0                      # upright rises above the lid from here
WEDGE_TAB_BOLTS = ((46.0, 10.0), (62.0, 9.0))

# weapon motor (BrotherHobby Avenger 2810 class)
WM_KV = 1180                           # rpm per volt, unloaded
V_PACK = 14.8                          # 4S nominal; the weapon numbers use this
WM_Y, WM_Z = 22.0, 24.0
WM_R = 17.75                           # bell
WM_LEN = 37.0
WM_POCKET = 4.0                        # base sits in a pocket in the upright
PULLEY_SM_T, PULLEY_LG_T = 24, 30      # HTD 3M teeth
PITCH = 3.0
BELT_STOCK = 180.0                     # pitch length of the belt you buy (180-3M-9)
MOTOR_SLOT = 0.75                      # motor holes slotted +- this along the belt line

# drive
WHEEL_D = 2.0 * IN
WHEEL_W = 12.0
WHEEL_Y = -55.0
WHEEL_Z = WHEEL_D / 2
GM_BODY = 47.5                         # BotKits RP-GM-22: gearbox 18 + motor 29.5
GM_TERM = 3.9
GM_SHAFT = 14.0

# battery (CNHL MiniStar 650 mAh 4S 70C: 58 x 30 x 27, 87 g)
BATT = (58.0, 30.0, 27.0)
BATT_Y = -24.0

# PCB
PCB_W, PCB_H, PCB_T = 60.0, 45.0, 1.6
PCB_Y = -49.5
PCB_TOP_Z = Z_RAIL_TOP - 5.0           # hung from the lid on 5 mm standoffs

DENS = {  # g/cm^3
    "6061": 2.70, "7075": 2.81, "ti64": 4.43, "ar500": 7.85, "uhmw": 0.94,
    "steel": 7.85, "tpu": 1.21, "nylon": 1.14, "fr4": 1.85, "copper": 8.9,
}


@dataclass
class Part:
    name: str
    material: str          # render material key
    shape: object
    density: str = None    # key into DENS, or None if mass is given
    mass_g: float = None   # catalogue mass for purchased parts
    group: str = "chassis"
    dxf: object = None     # 2D face for the cut set
    dxf_name: str = None
    qty: int = 1
    note: str = ""
    stock: str = ""

    def mass(self):
        if self.mass_g is not None:
            return self.mass_g
        return self.shape.volume / 1000.0 * DENS[self.density]


# ------------------------------------------------------------ helpers
def poly(pts):
    return make_face(Polyline(*pts, close=True))


def profile_x(face2d, x0, t):
    """Extrude a (y, z) profile along +X from x0, thickness t."""
    solid = extrude(Plane.YZ * face2d, amount=t)
    return Pos(x0, 0, 0) * solid


def profile_z(face2d, z0, t):
    return Pos(0, 0, z0) * extrude(face2d, amount=t)


def kidney(r0, r1, centre, span, n=24):
    """Annular-sector window with full-round ends."""
    rm, w = (r0 + r1) / 2, (r1 - r0) / 2
    a0, a1 = centre - span / 2, centre + span / 2
    outer = [(r1 * math.cos(a0 + (a1 - a0) * i / n), r1 * math.sin(a0 + (a1 - a0) * i / n))
             for i in range(n + 1)]
    inner = [(r0 * math.cos(a1 - (a1 - a0) * i / n), r0 * math.sin(a1 - (a1 - a0) * i / n))
             for i in range(n + 1)]
    f = poly(outer + inner)
    for a in (a0, a1):
        f += Pos(rm * math.cos(a), rm * math.sin(a)) * Circle(w)
    return f


def slot_pts(y0, z0, y1, z1, r, n=10):
    a = math.atan2(z1 - z0, y1 - y0)
    pts = []
    for i in range(n + 1):
        t = a - math.pi / 2 + math.pi * i / n
        pts.append((y1 + r * math.cos(t), z1 + r * math.sin(t)))
    for i in range(n + 1):
        t = a + math.pi / 2 + math.pi * i / n
        pts.append((y0 + r * math.cos(t), z0 + r * math.sin(t)))
    return pts


def win(w, h, r=2.0):
    """Window / pocket with corner radii: no sharp internal corners to start
    cracks under impact, and the laser cuts the radius for free."""
    return RectangleRounded(w, h, min(r, w / 2 - 0.01, h / 2 - 0.01))


def circ(x, y, d):
    return Pos(x, y) * Circle(d / 2)


def cyl_x(x0, x1, y, z, d):
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(d / 2, abs(x1 - x0))


def cyl_y(y0, y1, x, z, d):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(d / 2, abs(y1 - y0))


def cyl_z(z0, z1, x, y, d):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, abs(z1 - z0))


def mirror_x(face_pts):
    return [(-x, y) for x, y in face_pts]


# hole sizes
M2_CLR, M3_CLR, M4_CLR = 2.4, 3.4, 4.5
BUMPER_BOLTS_X = (-48.0, 48.0)
M3_TAP = 2.5                           # tap drill, modelled 10 mm deep

# ------------------------------------------------------------ fastener map
# Screws through the lid/floor into the top/bottom edges of the rails,
# uprights and bulkheads (edge-tapped M3 x 10).
def lid_screws():
    pts = []
    for sx in (-1, 1):
        xr = sx * (RAIL_X_IN + T_RAIL / 2)
        for y in (-77, -44, -12, 24):
            pts.append((xr, y))
        xu = sx * (UP_X_IN + T_RAIL / 2)
        for y in (6, 16):
            pts.append((xu, y))
    for x in (-42, 42):
        pts.append((x, -3.175))                      # front bulkhead
        pts.append((x, Y_REAR + 3.175))               # rear bulkhead
    return pts


def floor_screws():
    pts = lid_screws()
    for sx in (-1, 1):
        xr = sx * (RAIL_X_IN + T_RAIL / 2)
        pts += [(xr, 40.0), (xr, 58.0)]
        xu = sx * (UP_X_IN + T_RAIL / 2)
        pts += [(xu, 40.0), (xu, 58.0)]
    return pts


GM_PCD = 18.0


def gm_holes(y, z):
    out = []
    for k in range(4):
        a = math.radians(45 + 90 * k)
        out.append((y + GM_PCD / 2 * math.cos(a), z + GM_PCD / 2 * math.sin(a)))
    return out


WM_PAT = 19.0


def wm_holes():
    h = WM_PAT / 2
    return [(WM_Y + dy, WM_Z + dz) for dy in (-h, h) for dz in (-h, h)]


# ------------------------------------------------------------ parts
def side_rail(sx):
    """6061 side rail: drive motor bulkhead, wedge slope edge, pockets."""
    zb, zt = Z_FLOOR_TOP, Z_RAIL_TOP
    pts = [(Y_REAR, zb), (Y_NOSE, zb), (Y_RAIL_TOP_END, zt), (Y_REAR, zt)]
    face = poly(pts)
    # drive motor: 14.2 pilot for the gearbox boss, 4x M2 on PCD 18
    face -= Pos(WHEEL_Y, WHEEL_Z) * Circle(14.2 / 2)
    for (y, z) in gm_holes(WHEEL_Y, WHEEL_Z):
        face -= Pos(y, z) * Circle(M2_CLR / 2)
    # side armour through-bolts
    for y in (-14, 22):
        for z in (14, 36):
            face -= Pos(y, z) * Circle(M3_CLR / 2)
    # bulkhead bolts (into the bulkhead ends, edge-tapped)
    for z in (14, 36):
        face -= Pos(Y_REAR + 3.175, z) * Circle(M3_CLR / 2)
        face -= Pos(-3.175, z) * Circle(M3_CLR / 2)
    # lightening pockets, through (keeps a 6 mm web around every hole)
    face -= Pos(-31, 25) * win(20, 22)
    face -= Pos(-8.5, 25) * win(9, 22)
    face -= Pos(11, 25) * win(16, 22)
    face -= Pos(-71, 25) * win(12, 22)
    face -= poly([(36, 15), (55, 15), (36, 31)])
    x0 = RAIL_X_IN if sx > 0 else -RAIL_X_OUT
    solid = profile_x(face, x0, T_RAIL)
    return solid, face


def upright(sx):
    """6061 weapon upright: dead-shaft boss, lock pin, wedge-tab bolts.
    The left one also carries the weapon motor in a pocket."""
    zb, zt = Z_FLOOR_TOP, Z_RAIL_TOP
    # low nose = fork flanking the disk; tower carries the dead shaft
    base = poly([(0.0, zb), (80.0, zb), (80.0, zb + 2.5),
                 (SHAFT_Y + 6, 26.0), (SHAFT_Y + BOSS_R, SHAFT_Z),
                 (SHAFT_Y, SHAFT_Z + BOSS_R), (LOCK_Y - 8, LOCK_Z + 8),
                 (UP_TOWER_Y, zt), (0.0, zt)])
    face = base + Pos(SHAFT_Y, SHAFT_Z) * Circle(BOSS_R) \
        + Pos(LOCK_Y, LOCK_Z) * Circle(8.0)
    face -= Pos(SHAFT_Y, SHAFT_Z) * Circle(SHAFT_D / 2 + 0.05)
    face -= Pos(LOCK_Y, LOCK_Z) * Circle(6.4 / 2)
    for (y, z) in WEDGE_TAB_BOLTS:            # wedge tab bolts
        face -= Pos(y, z) * Circle(M3_CLR / 2)
    face -= Pos(51, 24) * win(14, 12)   # lightening under the tower
    face -= Pos(10, 25) * win(10, 14)
    if sx < 0:
        face -= Pos(WM_Y, WM_Z) * Circle(9.0 / 2)       # shaft + circlip
        # motor holes slotted along the belt line for tension
        ub = (SHAFT_Y - WM_Y, SHAFT_Z - WM_Z)
        n = math.hypot(*ub)
        ub = (ub[0] / n * MOTOR_SLOT, ub[1] / n * MOTOR_SLOT)
        for (y, z) in wm_holes():
            face -= poly(slot_pts(y - ub[0], z - ub[1], y + ub[0], z + ub[1], M3_CLR / 2))
    else:
        face -= Pos(WM_Y, WM_Z) * Circle(22.0 / 2)       # lightening only
    x0 = UP_X_IN if sx > 0 else -UP_X_OUT
    solid = profile_x(face, x0, T_RAIL)
    if sx < 0:   # motor base pocket on the outer face, 4 mm deep
        solid -= cyl_x(-UP_X_OUT - 0.01, -UP_X_OUT + WM_POCKET, WM_Y, WM_Z, 30.0)
    return solid, face


def bulkhead(y0, name):
    """6061 cross bulkhead between the rails, profile in XZ."""
    zb, zt = Z_FLOOR_TOP, Z_RAIL_TOP
    w = RAIL_X_IN
    pts = [(-w, zb), (w, zb), (w, zt), (-w, zt)]
    face = poly(pts)
    # frame: 9 mm top and bottom bands carry the edge taps, one big window
    face -= Pos(0, 25) * win(2 * w - 16, zt - zb - 18)
    for sx in (-1, 1):
        face += Pos(sx * (UP_X_IN + T_RAIL / 2), 25) * Rectangle(10, zt - zb - 17) \
            if name == "front" else Pos(sx * 30, 25) * Rectangle(8, zt - zb - 17)
    if name == "front":
        for x in (-UP_X_IN - T_RAIL / 2, UP_X_IN + T_RAIL / 2):
            for z in (9, 41):
                face -= Pos(x, z) * Circle(M3_CLR / 2)
    else:
        for x in BUMPER_BOLTS_X:                         # bumper bolts
            for z in (9, 41):
                face -= Pos(x, z) * Circle(M3_CLR / 2)
    solid = extrude(Plane.XZ * face, amount=-T_RAIL)    # Plane.XZ normal is -Y
    solid = Pos(0, y0, 0) * solid
    return solid, face


def lid_outline(floor=False):
    w = RAIL_X_OUT
    if not floor:
        xo = UP_X_OUT + 0.5
        yt = UP_TOWER_Y - 1.0
        pts = [(-w, Y_REAR), (w, Y_REAR), (w, Y_RAIL_TOP_END),
               (xo, Y_RAIL_TOP_END), (xo, yt), (UP_X_IN, yt), (UP_X_IN, 0.0),
               (-UP_X_IN, 0.0), (-UP_X_IN, yt), (-xo, yt),
               (-xo, Y_RAIL_TOP_END), (-w, Y_RAIL_TOP_END)]
    else:
        yf = Y_NOSE - 14
        pts = [(-w, Y_REAR), (w, Y_REAR), (w, yf), (UP_X_IN, yf),
               (UP_X_IN, 0.0), (-UP_X_IN, 0.0), (-UP_X_IN, yf), (-w, yf)]
    return poly(pts)


def lid():
    face = lid_outline()
    for (x, y) in lid_screws():
        face -= circ(x, y, M3_CLR)
    for (x, y) in PCB_HOLES:                           # PCB standoffs
        face -= circ(x, y, 2.7)
    face -= circ(PCB_LED_X, PCB_LED_Y, 3.0)             # power LED (LED2)
    face -= circ(PCB_LED_X + 4, PCB_LED_Y, 3.0)         # status LED (LED1)
    face -= Pos(SWITCH_X, SWITCH_Y) * win(9.0, 5.0)   # power switch key
    face -= circ(ARM_X, ARM_Y, 6.5)                     # weapon arm toggle
    face -= Pos(-42, 10) * win(24, 22)            # motor vent / lightening
    face -= Pos(42, -2) * win(20, 10)
    face -= Pos(34, 14) * win(10, 20)
    face -= Pos(0, -24) * win(30, 16)
    for sx in (-1, 1):
        face -= Pos(sx * 46, -60) * win(16, 28)
    solid = profile_z(face, Z_RAIL_TOP, T_LID)
    return solid, face


def floor_plate():
    face = lid_outline(floor=True)
    for (x, y) in floor_screws():
        face -= circ(x, y, M3_CLR)
    for x in (-15, 15):                                # battery strap slots
        face -= Pos(x, BATT_Y) * win(3.0, 20.0)
    for sx in (-1, 1):
        face -= Pos(sx * 42, -62) * win(20, 22)     # under the gearmotors
        face -= Pos(sx * 42, -24) * win(20, 22)
        face -= Pos(sx * 42, 24) * win(22, 34)     # bays
        face -= Pos(sx * 42, 52) * win(18, 14)
    face -= Pos(0, -62) * win(20, 18)
    solid = profile_z(face, Z_FLOOR_BOT, T_LID)
    return solid, face


def wedge_tab(sx):
    """6061 tab bolted flat to the upright's outer face; its sloped top edge
    takes the inner edge of the AR500 wedge."""
    def zs(y):
        return Z_RAIL_TOP - (y - Y_RAIL_TOP_END) * math.tan(math.radians(WEDGE_DEG))
    pts = [(42, Z_FLOOR_TOP), (72, Z_FLOOR_TOP), (72, zs(72)), (42, zs(42))]
    face = poly(pts)
    for (y, z) in WEDGE_TAB_BOLTS:
        face -= Pos(y, z) * Circle(M3_CLR / 2)
    x0 = UP_X_OUT if sx > 0 else -UP_X_OUT - T_RAIL
    return profile_x(face, x0, T_RAIL), face


def rear_bumper(sx):
    """UHMW corner bumper behind each tyre; the rear bulkhead covers the
    middle. Profile in XZ, drawn for the right side and mirrored."""
    w = WHEEL_X_OUT + 2.5
    x0 = 38.0
    pts = [(x0, Z_FLOOR_BOT), (w, Z_FLOOR_BOT), (w, Z_LID_TOP - 6),
           (w - 6, Z_LID_TOP), (x0, Z_LID_TOP)]
    face = poly(pts)
    for z in (9, 41):
        face -= Pos(48.0, z) * Circle(M3_CLR / 2)
    face -= Pos(70, 25) * win(16, 20)
    solid = extrude(Plane.XZ * face, amount=-T_BUMPER)
    solid = Pos(0, Y_REAR - T_BUMPER, 0) * solid
    if sx < 0:
        solid = solid.mirror(Plane.YZ)
    return solid, face


def weapon_disk():
    """AR500 two-tooth disk. Mass sits at the rim; the two scallops behind
    the teeth give the teeth a positive rake and the bite depth."""
    face = Circle(DISK_R)
    for k in (0, 1):
        a = math.radians(180 * k)
        # scallop behind each tooth
        ca = a - math.radians(32)
        face -= Pos(54 * math.cos(ca), 54 * math.sin(ca)) * Circle(13.0)
    # hub: pilot bore, 4x M4 on the hub BCD (3 mm web each side of a hole)
    face -= Circle(DISK_BORE / 2)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        face -= circ(HUB_BCD / 2 * math.cos(a), HUB_BCD / 2 * math.sin(a), M4_CLR)
    # disk local x -> world +Y, local y -> world +Z
    lr = math.hypot(LOCK_Y - SHAFT_Y, LOCK_Z - SHAFT_Z)
    la = math.atan2(LOCK_Z - SHAFT_Z, LOCK_Y - SHAFT_Y)
    for k in (0, 1):
        a = la + math.pi * k
        face -= circ(lr * math.cos(a), lr * math.sin(a), 6.6)
    # two kidney windows in the web, centred 90 deg from the lock holes;
    # the 17 mm rim band keeps the mass (and the inertia) at the edge
    for k in (0, 1):
        c = la + math.pi / 2 + math.pi * k
        face -= kidney(HUB_FLANGE_D / 2 + 1.5, 35.0, c, math.radians(120))
    solid = extrude(face, amount=T_DISK)               # along +Z
    # into the YZ plane: local X->Y, local Y->Z, thickness along X
    solid = Pos(-T_DISK / 2, SHAFT_Y, SHAFT_Z) * Rot(0, 90, 0) * Rot(0, 0, 90) * solid
    return solid, face


# lateral stack between the uprights (x), see docs/design/architecture.md
X_PULLEY = (-17.0, -6.0)
X_FLANGE = (-6.0, -T_DISK / 2)
X_CLAMP = (T_DISK / 2, T_DISK / 2 + 4.0)
X_SPACER_R = (T_DISK / 2 + 4.0, UP_X_IN)
X_WASHER_L = (-UP_X_IN, -17.0)


def pitch_d(teeth):
    return teeth * PITCH / math.pi


def weapon_hub():
    """7075 turned hub: HTD 3M 30T pulley section + flange the disk bolts to,
    two 6900-2RS bearings inside. One part, one clamp ring."""
    od_p = pitch_d(PULLEY_LG_T) - 0.76     # HTD 3M tip diameter = PD - 0.76
    hub = cyl_x(*X_PULLEY, SHAFT_Y, SHAFT_Z, od_p)
    # flanges of the pulley
    hub += cyl_x(X_PULLEY[0], X_PULLEY[0] + 1.0, SHAFT_Y, SHAFT_Z, od_p + 3)
    hub += cyl_x(*X_FLANGE, SHAFT_Y, SHAFT_Z, HUB_FLANGE_D)
    hub += cyl_x(X_FLANGE[1], X_CLAMP[0], SHAFT_Y, SHAFT_Z, DISK_BORE)  # pilot
    # teeth grooves on the pulley (cosmetic but real count)
    for i in range(PULLEY_LG_T):
        a = 2 * math.pi * i / PULLEY_LG_T
        r = od_p / 2
        hub -= Pos((X_PULLEY[0] + 1.0 + X_PULLEY[1]) / 2, SHAFT_Y + r * math.cos(a),
                   SHAFT_Z + r * math.sin(a)) * Rot(0, 90, 0) * \
            Cylinder(0.9, X_PULLEY[1] - X_PULLEY[0] - 1.0)
    hub -= cyl_x(X_PULLEY[0] - 1, X_CLAMP[0] + 1, SHAFT_Y, SHAFT_Z, 12.0)
    hub -= cyl_x(X_PULLEY[0] - 1, X_PULLEY[0] + 6, SHAFT_Y, SHAFT_Z, BRG_OD)
    hub -= cyl_x(X_CLAMP[1] - 6, X_CLAMP[0] + 1, SHAFT_Y, SHAFT_Z, BRG_OD)
    clamp = cyl_x(*X_CLAMP, SHAFT_Y, SHAFT_Z, HUB_FLANGE_D)
    clamp -= cyl_x(X_CLAMP[0] - 1, X_CLAMP[1] + 1, SHAFT_Y, SHAFT_Z, BRG_OD)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        y, z = SHAFT_Y + HUB_BCD / 2 * math.cos(a), SHAFT_Z + HUB_BCD / 2 * math.sin(a)
        hub -= cyl_x(X_FLANGE[0] - 1, X_FLANGE[1] + 0.1, y, z, 3.3)
        clamp -= cyl_x(X_CLAMP[0] - 1, X_CLAMP[1] + 1, y, z, M4_CLR)
    return hub, clamp


def bearings():
    out = []
    for (x0, x1) in ((X_PULLEY[0], X_PULLEY[0] + 6), (X_CLAMP[1] - 6, X_CLAMP[1])):
        b = cyl_x(x0, x1, SHAFT_Y, SHAFT_Z, BRG_OD) - \
            cyl_x(x0 - 1, x1 + 1, SHAFT_Y, SHAFT_Z, SHAFT_D)
        out.append(b)
    return out


def weapon_shaft():
    x0 = -UP_X_OUT - 6.0                     # socket head
    sh = cyl_x(-UP_X_OUT, UP_X_OUT, SHAFT_Y, SHAFT_Z, SHAFT_D)
    sh += cyl_x(x0, -UP_X_OUT, SHAFT_Y, SHAFT_Z, 13.0)
    sh += cyl_x(UP_X_OUT, UP_X_OUT + 8.0, SHAFT_Y, SHAFT_Z, 6.0)      # M6 thread
    nut = cyl_x(UP_X_OUT, UP_X_OUT + 6.0, SHAFT_Y, SHAFT_Z, 11.0) - \
        cyl_x(UP_X_OUT - 1, UP_X_OUT + 8, SHAFT_Y, SHAFT_Z, 6.0)
    spacer = cyl_x(*X_SPACER_R, SHAFT_Y, SHAFT_Z, 14.0) - \
        cyl_x(X_SPACER_R[0] - 1, X_SPACER_R[1] + 1, SHAFT_Y, SHAFT_Z, SHAFT_D + 0.2)
    washer = cyl_x(*X_WASHER_L, SHAFT_Y, SHAFT_Z, 14.0) - \
        cyl_x(X_WASHER_L[0] - 1, X_WASHER_L[1] + 1, SHAFT_Y, SHAFT_Z, SHAFT_D + 0.2)
    return sh, nut, spacer, washer


def weapon_motor():
    """Avenger 2810 class outrunner, base in the upright pocket, shaft
    reversed through the upright to the 24T pulley."""
    xb = -UP_X_OUT + WM_POCKET             # base face (pocket floor)
    base = cyl_x(xb - 6.0, xb, WM_Y, WM_Z, 30.0)
    bell = cyl_x(xb - WM_LEN, xb - 6.5, WM_Y, WM_Z, 2 * WM_R)
    cap = cyl_x(xb - WM_LEN - 1.5, xb - WM_LEN, WM_Y, WM_Z, 14.0)
    shaft = cyl_x(xb, X_PULLEY[1], WM_Y, WM_Z, 5.0)
    pulley = cyl_x(X_PULLEY[0] + 1.0, X_PULLEY[1], WM_Y, WM_Z, pitch_d(PULLEY_SM_T) - 0.76)
    pulley += cyl_x(X_PULLEY[0] + 1.0, X_PULLEY[0] + 2.0, WM_Y, WM_Z, pitch_d(PULLEY_SM_T) + 2.5)
    pulley -= cyl_x(X_PULLEY[0], X_PULLEY[1] + 1, WM_Y, WM_Z, 5.0)
    stator = base + bell + cap
    return stator, shaft, pulley


def belt():
    """HTD 3M, 9 mm. Modelled on the pulley tips: the straight runs and the
    wraps sit just outside each pulley OD. Returns the pitch length too."""
    r1, r2 = pitch_d(PULLEY_SM_T) / 2, pitch_d(PULLEY_LG_T) / 2
    o1, o2 = r1 - 0.38, r2 - 0.38          # pulley tip radius
    t = 1.6
    d = math.hypot(SHAFT_Y - WM_Y, SHAFT_Z - WM_Z)
    ang = math.atan2(SHAFT_Z - WM_Z, SHAFT_Y - WM_Y)
    x0, x1 = X_PULLEY[0] + 2.0, X_PULLEY[0] + 2.0 + 9.0
    runs = []
    for s in (1, -1):
        # external tangent of circles with radii (o + t/2), offset outward
        q1, q2 = o1 + t / 2 + 0.05, o2 + t / 2 + 0.05
        phi = math.asin((q2 - q1) / d)
        n = ang + s * (math.pi / 2 + phi)
        a1 = (WM_Y + q1 * math.cos(n), WM_Z + q1 * math.sin(n))
        a2 = (SHAFT_Y + q2 * math.cos(n), SHAFT_Z + q2 * math.sin(n))
        L = math.hypot(a2[0] - a1[0], a2[1] - a1[1])
        mid = ((a1[0] + a2[0]) / 2, (a1[1] + a2[1]) / 2)
        th = math.degrees(math.atan2(a2[1] - a1[1], a2[0] - a1[0]))
        runs.append(Pos((x0 + x1) / 2, mid[0], mid[1]) * Rot(th, 0, 0) * Box(x1 - x0, L, t))
    wrap1 = cyl_x(x0, x1, WM_Y, WM_Z, 2 * (o1 + t + 0.05)) - cyl_x(x0 - 1, x1 + 1, WM_Y, WM_Z, 2 * (o1 + 0.05))
    wrap2 = cyl_x(x0, x1, SHAFT_Y, SHAFT_Z, 2 * (o2 + t + 0.05)) - cyl_x(x0 - 1, x1 + 1, SHAFT_Y, SHAFT_Z, 2 * (o2 + 0.05))
    phi = math.asin((r2 - r1) / d)
    L_belt = 2 * d * math.cos(phi) + math.pi * (r1 + r2) + 2 * phi * (r2 - r1)
    return runs[0] + runs[1] + wrap1 + wrap2, L_belt, d


def gearmotor(sx):
    xf = sx * RAIL_X_IN                      # mounting face on the rail
    body_dir = -sx
    gb = cyl_x(xf, xf + body_dir * 18.0, WHEEL_Y, WHEEL_Z, 22.0)
    can = cyl_x(xf + body_dir * 18.0, xf + body_dir * GM_BODY, WHEEL_Y, WHEEL_Z, 21.6)
    term = cyl_x(xf + body_dir * GM_BODY, xf + body_dir * (GM_BODY + GM_TERM),
                 WHEEL_Y, WHEEL_Z, 8.0)
    boss = cyl_x(xf, xf + sx * 2.0, WHEEL_Y, WHEEL_Z, 14.0)
    shaft = cyl_x(xf, xf + sx * GM_SHAFT, WHEEL_Y, WHEEL_Z, 4.0)
    return gb + can + term + boss, shaft


WHEEL_X_IN = RAIL_X_OUT + 1.5
WHEEL_X_OUT = WHEEL_X_IN + WHEEL_W


def wheel(sx):
    x0, x1 = (WHEEL_X_IN, WHEEL_X_OUT) if sx > 0 else (-WHEEL_X_OUT, -WHEEL_X_IN)
    tire = cyl_x(x0, x1, WHEEL_Y, WHEEL_Z, WHEEL_D) - \
        cyl_x(x0 - 1, x1 + 1, WHEEL_Y, WHEEL_Z, WHEEL_D - 16.0)
    # tread grooves
    for i in range(18):
        a = 2 * math.pi * i / 18
        tire -= Pos((x0 + x1) / 2, WHEEL_Y + WHEEL_D / 2 * math.cos(a),
                    WHEEL_Z + WHEEL_D / 2 * math.sin(a)) * Rot(a * 180 / math.pi, 0, 0) * \
            Box(x1 - x0 + 2, 1.2, 2.4)
    hub = cyl_x(x0, x1, WHEEL_Y, WHEEL_Z, WHEEL_D - 16.0)
    for k in range(5):
        a = 2 * math.pi * k / 5
        hub -= cyl_x(x0 - 1, x1 + 1, WHEEL_Y + 11 * math.cos(a), WHEEL_Z + 11 * math.sin(a), 8.0)
    hub -= cyl_x(x0 - 1, x1 + 1, WHEEL_Y, WHEEL_Z, 4.1)
    return tire, hub


def battery():
    bx, by, bz = BATT
    z0 = Z_FLOOR_TOP + 1.5                    # on 1.5 mm foam
    return Pos(0, BATT_Y, z0 + bz / 2) * Box(bx, by, bz)


def battery_cradle():
    """TPU cradle: walls around the pack, foam floor; printed."""
    bx, by, bz = BATT
    z0 = Z_FLOOR_TOP
    outer = Pos(0, BATT_Y, z0 + 9) * Box(bx + 3.6, by + 3.6, 18)
    inner = Pos(0, BATT_Y, z0 + 1.5 + 13) * Box(bx + 0.6, by + 0.6, 26)
    return outer - inner


# PCB, 60 x 45, mounting holes on a 54 x 39 grid
PCB_HOLES = [(sx * 27.0, PCB_Y + sy * 19.5) for sx in (-1, 1) for sy in (-1, 1)]
# LED2 / LED1 sit at board (13, 4.2) / (17, 4.2) in pcb/build_board.py PLACE
PCB_LED_X, PCB_LED_Y = 13.0 - 30.0, PCB_Y + 22.5 - 4.2
SWITCH_X, SWITCH_Y = 44.0, 23.0
ARM_X, ARM_Y = 44.0, 8.0


def pcb_assembly():
    z0 = PCB_TOP_Z - PCB_T
    board = Pos(0, PCB_Y, z0 + PCB_T / 2) * Box(PCB_W, PCB_H, PCB_T)
    for (x, y) in PCB_HOLES:
        board -= cyl_z(z0 - 1, z0 + 3, x, y, 2.7)
    comps = []
    zt = PCB_TOP_Z
    # KiCad board coords: origin at the forward-left corner seen from above,
    # x to the right (+x here), y toward the rear (-y here)
    def kc(xk, yk):
        return (xk - 30.0, PCB_Y + (yk - 22.5) * -1)
    for (xk, yk, w, h, t) in PCB_BLOCKS:
        x, y = kc(xk, yk)
        comps.append(Pos(x, y, zt + t / 2) * Box(w, h, t))
    standoffs = [cyl_z(zt, Z_RAIL_TOP, x, y, 4.5) - cyl_z(zt - 1, Z_RAIL_TOP + 1, x, y, 2.5)
                 for (x, y) in PCB_HOLES]
    return board, comps, standoffs


# main component envelopes on the board: KiCad centre (x, y), size (w, h),
# height. Taken from pcb/build_board.py PLACE; the ESP32 antenna end hangs
# 6.3 mm past the right board edge. JST-GH side-entry headers include the
# mated plug body out to the board edge.
PCB_BLOCKS = [
    (53.25, 22.5, 25.5, 18.0, 3.1),   # U1 ESP32-S3-WROOM-1 (antenna overhangs)
    (26.0, 33.0, 14.0, 6.1, 1.2),     # U2 DRV8262 HTSSOP-44
    (10.2, 24.0, 4.9, 6.0, 1.7),      # U3 TPS5430 HSOP-8
    (9.9, 35.5, 6.0, 6.0, 4.5),       # L1 SRN6045TA
    (11.2, 41.4, 7.3, 4.3, 3.1),      # C3 220 uF polymer, 7343-31
    (9.6, 11.4, 3.6, 5.3, 2.4),       # D1 SMBJ18CA
    (36.7, 37.0, 5.0, 3.0, 2.7),      # C1 + C2 10 uF 1210
    (23.2, 2.6, 7.4, 5.2, 4.3),       # J3 GH-2 side entry + plug
    (35.0, 2.6, 7.4, 5.2, 4.3),       # J4 GH-2
    (47.0, 2.6, 9.9, 5.2, 4.3),       # J2 GH-4
    (47.5, 42.4, 12.4, 5.2, 4.3),     # J5 GH-6 (rear edge)
    (4.6, 11.3, 3.0, 8.0, 2.5),       # J1 battery leads, solder fillets
    (21.0, 43.0, 8.0, 3.0, 2.5),      # M1 motor leads
    (31.4, 43.0, 8.0, 3.0, 2.5),      # M2 motor leads
]


def power_switch():
    """FingerTech mini power switch, through-key from the lid."""
    return Pos(SWITCH_X, SWITCH_Y, Z_RAIL_TOP - 6.5) * Box(17.0, 11.0, 13.0)


def weapon_esc():
    return Pos(42.0, 30.0, Z_FLOOR_TOP + 4.0) * Box(14.0, 30.0, 7.0)


def receiver():
    return Pos(48.0, 8.0, Z_FLOOR_TOP + 3.0) * Box(10.0, 14.0, 4.0)


def arm_toggle():
    return Pos(ARM_X, ARM_Y, Z_RAIL_TOP - 7.0) * Box(8.0, 13.0, 14.0)


# ------------------------------------------------------------ assembly
def screw_heads():
    heads = []
    for (x, y) in lid_screws():
        heads.append(cyl_z(Z_LID_TOP, Z_LID_TOP + 1.65, x, y, 5.7))
    for (x, y) in floor_screws():
        heads.append(cyl_z(Z_FLOOR_BOT - 1.65, Z_FLOOR_BOT, x, y, 5.7))
    return heads


def edge_tap(solids_by_name, parts):
    """Drill the tapped edge holes for the lid/floor screws into whichever
    rail, upright or bulkhead sits under each screw."""
    for p in parts:
        if p.name not in solids_by_name:
            continue
        s = p.shape
        for (x, y) in lid_screws():
            s -= cyl_z(Z_RAIL_TOP - 10, Z_RAIL_TOP + 0.1, x, y, M3_TAP)
        for (x, y) in floor_screws():
            s -= cyl_z(Z_FLOOR_TOP - 0.1, Z_FLOOR_TOP + 10, x, y, M3_TAP)
        p.shape = s


def mils(t):
    """Plate thickness as the cut-file tag: 0.250 in -> '0250'."""
    return f"{int(t / IN * 1000 + 1e-6):04d}"


def stock(alloy, t):
    return f"{alloy} {int(t / IN * 1000 + 1e-6) / 1000:.3f} in"


def build_parts():
    P = []
    for sx, side in ((-1, "L"), (1, "R")):
        s, f = side_rail(sx)
        P.append(Part(f"side_rail_{side}", "alu", s, "6061", dxf=f,
                      dxf_name=f"side_rail_6061_{mils(T_RAIL)}in", qty=2 if side == "L" else 0,
                      stock=stock("6061-T6", T_RAIL), note="edge-tap M3x10 top and bottom"))
    for sx, side in ((-1, "L"), (1, "R")):
        s, f = upright(sx)
        P.append(Part(f"upright_{side}", "alu", s, "6061", group="weapon", dxf=f,
                      dxf_name=f"upright_{side}_6061_{mils(T_RAIL)}in", stock=stock("6061-T6", T_RAIL),
                      note="L: mill 30 mm x 4 mm motor pocket on the outer face"))
    s, f = bulkhead(-T_RAIL, "front")
    P.append(Part("bulkhead_front", "alu", s, "6061", dxf=f,
                  dxf_name=f"bulkhead_front_6061_{mils(T_RAIL)}in", stock=stock("6061-T6", T_RAIL)))
    s, f = bulkhead(Y_REAR, "rear")
    P.append(Part("bulkhead_rear", "alu", s, "6061", dxf=f,
                  dxf_name=f"bulkhead_rear_6061_{mils(T_RAIL)}in", stock=stock("6061-T6", T_RAIL)))
    s, f = lid()
    P.append(Part("lid", "ti", s, "ti64", dxf=f, dxf_name=f"lid_ti64_{mils(T_LID)}in",
                  stock=stock("Ti-6Al-4V", T_LID)))
    s, f = floor_plate()
    P.append(Part("floor", "ti", s, "ti64", dxf=f, dxf_name=f"floor_ti64_{mils(T_LID)}in",
                  stock=stock("Ti-6Al-4V", T_LID)))
    for sx, side in ((-1, "L"), (1, "R")):
        s, f = wedge_tab(sx)
        P.append(Part(f"wedge_tab_{side}", "alu", s, "6061", dxf=f,
                      dxf_name=f"wedge_tab_6061_{mils(T_RAIL)}in", qty=2 if side == "L" else 0,
                      stock=stock("6061-T6", T_RAIL)))
    for sx, side in ((-1, "L"), (1, "R")):
        s, f = wedge_plate_placed(sx)
        P.append(Part(f"wedge_{side}", "ti", s, "ti64", dxf=f,
                      dxf_name=f"wedge_ti64_{mils(T_WEDGE)}in", qty=2 if side == "L" else 0,
                      stock=stock("Ti-6Al-4V", T_WEDGE), note="cut flat, no bend"))
    for sx, side in ((-1, "L"), (1, "R")):
        s, f = rear_bumper(sx)
        P.append(Part(f"rear_bumper_{side}", "uhmw", s, "uhmw", group="armor", dxf=f,
                      dxf_name=f"rear_bumper_uhmw_{mils(T_BUMPER)}in", qty=2 if side == "L" else 0,
                      stock=stock("UHMW", T_BUMPER)))
    s, f = weapon_disk()
    P.append(Part("weapon_disk", "ar500_dark", s, "ar500", group="weapon", dxf=f,
                  dxf_name=f"weapon_disk_ar500_{mils(T_DISK)}in", stock=stock("AR500", T_DISK),
                  note="balance after cut; teeth may be hard-faced"))
    hub, clamp = weapon_hub()
    P.append(Part("weapon_hub_pulley_30T", "alu_dark", hub, "7075", group="weapon",
                  note="turned 7075, HTD 3M 30T"))
    P.append(Part("weapon_clamp_ring", "alu_dark", clamp, "7075", group="weapon"))
    for i, b in enumerate(bearings()):
        P.append(Part(f"bearing_698_{i}", "steel", b, mass_g=6.5, group="weapon"))
    sh, nut, spacer, washer = weapon_shaft()
    P.append(Part("weapon_shaft_ISO7379_8x50", "steel", sh, "steel", group="weapon"))
    P.append(Part("weapon_nut_M6_nyloc", "steel", nut, "steel", group="weapon"))
    P.append(Part("weapon_spacer", "alu_dark", spacer, "7075", group="weapon"))
    P.append(Part("weapon_thrust_washer", "brass", washer, "steel", group="weapon"))
    stator, mshaft, mpulley = weapon_motor()
    P.append(Part("weapon_motor_2810", "motor", stator, mass_g=65.0, group="weapon"))
    P.append(Part("weapon_motor_shaft", "steel", mshaft, mass_g=0.0, group="weapon"))
    P.append(Part("motor_pulley_24T", "alu_dark", mpulley, "7075", group="weapon"))
    b, L_belt, cdist = belt()
    P.append(Part("belt_HTD3M_9mm", "rubber", b, mass_g=4.0, group="weapon",
                  note=f"pitch length {L_belt:.1f} mm, centre distance {cdist:.1f} mm"))
    for sx, side in ((-1, "L"), (1, "R")):
        gm, gs = gearmotor(sx)
        P.append(Part(f"gearmotor_{side}", "motor_silver", gm, mass_g=82.0, group="drive"))
        P.append(Part(f"gearmotor_shaft_{side}", "steel", gs, mass_g=0.0, group="drive"))
        tire, hub = wheel(sx)
        P.append(Part(f"tire_{side}", "rubber", tire, "tpu", group="drive"))
        P.append(Part(f"wheel_hub_{side}", "nylon", hub, "nylon", group="drive"))
    P.append(Part("battery_4S_650", "battery", battery(), mass_g=87.0, group="power"))
    P.append(Part("battery_cradle", "tpu_print", battery_cradle(), "tpu", group="power"))
    board, comps, standoffs = pcb_assembly()
    P.append(Part("control_pcb", "pcb", board, mass_g=22.0, group="electronics"))
    for i, c in enumerate(comps):
        P.append(Part(f"pcb_comp_{i}", "chip", c, mass_g=0.0, group="electronics"))
    for i, s in enumerate(standoffs):
        P.append(Part(f"pcb_standoff_{i}", "alu", s, mass_g=0.5, group="electronics"))
    P.append(Part("power_switch", "chip", power_switch(), mass_g=4.0, group="electronics"))
    P.append(Part("weapon_esc_45A", "chip", weapon_esc(), mass_g=8.0, group="electronics"))
    P.append(Part("receiver_RP2", "chip", receiver(), mass_g=1.5, group="electronics"))
    P.append(Part("arm_toggle", "chip", arm_toggle(), mass_g=3.0, group="electronics"))
    for i, h in enumerate(screw_heads()):
        P.append(Part(f"screw_{i}", "ti", h, mass_g=0.5, group="hardware"))
    # tapped edge holes
    tapped = {p.name for p in P if p.name.startswith(("side_rail", "upright", "bulkhead"))}
    edge_tap(tapped, P)
    return P


def wedge_plate_placed(sx):
    """Build the wedge from its flat pattern and lay it on the slope."""
    a = math.radians(WEDGE_DEG)
    L = 66.0
    x_in = UP_X_OUT + 0.5
    x_out = RAIL_X_OUT
    w = x_out - x_in
    face = Rectangle(w, L)
    tab_c = UP_X_OUT + T_RAIL / 2 - (x_in + w / 2)     # over the wedge tab
    rail_c = RAIL_X_IN + T_RAIL / 2 - (x_in + w / 2)   # over the rail nose
    for u in (-L / 2 + 22, L / 2 - 30):
        for v in (tab_c, rail_c):
            face -= circ(v if sx > 0 else -v, u, M3_CLR)
    flat = extrude(face, amount=T_WEDGE)
    # local +Y is down-slope; rotate about X so it lies on the slope
    # (slope descends toward +Y at WEDGE_DEG); top surface offset by T_WEDGE
    s_top = 3.0                     # starts 3 mm down-slope from the rail top end
    yc = Y_RAIL_TOP_END + (s_top + L / 2) * math.cos(a)
    zc = Z_RAIL_TOP - (s_top + L / 2) * math.sin(a)
    xc = sx * (x_in + w / 2)
    placed = Pos(xc, yc, zc) * Rot(-WEDGE_DEG, 0, 0) * flat
    return placed, face
