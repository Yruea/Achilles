"""Build the Achilles control board (rev B) with KiCad's pcbnew API.

Run with the Python that ships pcbnew (KiCad 7: /usr/bin/python3):

    /usr/bin/python3 pcb/build_board.py            # place + zones + route + DRC + fab
    /usr/bin/python3 pcb/build_board.py --place    # placement only (no routing)

Pipeline:
  1. footprints from the official KiCad libraries, nets from generate_netlist.py
  2. placement from PLACE below (board coordinates, origin top-left, y down,
     top edge = forward = battery side, matching cad/achilles_model.py)
  3. 4-layer stack: F.Cu signals + motor pours, In1.Cu GND plane,
     In2.Cu VBAT plane, B.Cu signals + GND pour
  4. Specctra DSN export, Freerouting (headless), SES import
  5. zone fill, kicad-cli DRC (must be clean), gerbers + drill + CPL

Freerouting: set FREEROUTING_JAR or put freerouting-2.1.0.jar next to this file.
"""
import importlib.util, io, contextlib, os, sys, subprocess, re, json, math, csv

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("gennet", os.path.join(HERE, "generate_netlist.py"))
gennet = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(gennet)

FPLIB = os.environ.get("KICAD_FOOTPRINTS", "/usr/share/kicad/footprints")
OUT_PCB = os.path.join(HERE, "control-board.kicad_pcb")
W, H = 60.0, 45.0
OX, OY = 100.0, 100.0              # board origin on the KiCad page
HOLES = [(3, 3), (57, 3), (3, 42), (57, 42)]

# ref: (x, y, rotation deg). Board coordinates in mm.
# Bands: power input and buck down the left; DRV8262 bottom-centre with its
# motor pads on the rear edge; ESP32 module on the right with the antenna
# hanging 6 mm past the right edge (Espressif's preferred placement, keeps
# the keep-out zone off the board); harness connectors on the forward edge.
PLACE = {
    # power in + buck (left column)
    "J1": (4.6, 8.6, -90),
    "D1": (9.6, 11.4, 90),
    "C4": (3.6, 24.2, 90),
    "U3": (10.2, 24.0, 180),
    "C7": (11.4, 27.9, 0),
    "D2": (6.2, 29.6, 180),
    "L1": (9.9, 35.5, 0),
    "C3": (11.2, 41.4, 0),
    "R2": (15.4, 22.6, 90),
    "R3": (17.0, 22.6, 90),
    "U4": (20.4, 18.2, 0),
    "C15": (17.5, 18.2, 90),
    "C5": (23.6, 18.2, 90),
    "LED2": (13.0, 4.2, 0),
    "R23": (13.0, 6.4, 0),
    "LED1": (17.0, 4.2, 0),
    "R10": (17.0, 6.4, 0),
    # motor driver (bottom centre)
    "U2": (26.0, 33.0, 90),
    "C1": (38.4, 37.0, 90),
    "C2": (35.0, 37.0, 90),
    "C13": (26.0, 40.4, -90),
    "C14": (34.6, 31.0, 90),
    "C9": (17.0, 36.8, 180),
    "C10": (19.6, 26.6, 90),
    "C11": (32.6, 27.1, 0),
    "C17": (29.4, 24.0, 0),
    "R24": (29.4, 22.4, 0),
    "R25": (29.4, 25.6, 0),
    "R19": (25.4, 24.4, 90),
    "R20": (27.0, 24.4, 90),
    "R12": (22.0, 22.0, 90),
    "R13": (23.6, 22.0, 90),
    "R14": (25.4, 20.0, 90),
    "R15": (27.0, 20.0, 90),
    "R16": (28.6, 20.0, 90),
    "R18": (33.6, 24.0, 90),
    "M1": (18.5, 43.0, 0),
    "M2": (33.8, 43.0, 180),
    # MCU (right) + support
    "U1": (53.25, 22.5, -90),
    "C8": (57.6, 9.4, 90),
    "C18": (55.2, 9.4, 90),
    "R11": (53.0, 10.2, 90),
    "C6": (51.4, 10.2, 90),
    "R26": (42.4, 34.6, 0),
    "R7": (41.0, 9.6, 90),
    "R8": (39.4, 9.6, 90),
    "C12": (42.6, 9.6, 90),
    # weapon gate + harness connectors (forward edge)
    "U5": (31.0, 11.0, 0),
    "C16": (31.0, 13.6, 0),
    "R22": (27.6, 11.0, 90),
    "R9": (34.4, 11.0, 90),
    "R21": (31.0, 8.4, 0),
    "R17": (27.6, 8.0, 90),
    "J3": (23.2, 3.3, 180),
    "J4": (35.0, 3.3, 180),
    "J2": (47.0, 3.3, 180),
    "J5": (47.5, 41.7, 0),
}
assert set(PLACE) == set(gennet.COMPONENTS), set(PLACE) ^ set(gennet.COMPONENTS)

# DRV8262 pins tied by the board copper: the netlist names each pin once, the
# footprint repeats some functions (e.g. OUT1 on 4, 5, 6); generate_netlist
# already lists every pin, so nothing extra is needed here.

NETCLASSES = {
    # name: (track width, clearance, via dia, via drill, nets)
    "Power": (0.6, 0.15, 0.8, 0.4, ["VBAT", "SW", "GND"]),
    "Supply": (0.4, 0.15, 0.6, 0.3, ["5V", "3V3"]),        # < 0.5 A each
    "Motor": (1.0, 0.2, 0.8, 0.4, ["MOTOR_L1", "MOTOR_L2", "MOTOR_R1", "MOTOR_R2"]),
}
DEFAULT_CLASS = (0.2, 0.15, 0.6, 0.3)


def set_rules(ds):
    """JLCPCB 4-layer standard process limits."""
    ds.m_MinThroughDrill = mm(0.2)
    ds.m_ViasMinSize = mm(0.45)
    ds.m_ViasMinAnnularWidth = mm(0.1)
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_MinClearance = mm(0.15)
    ds.m_HoleToHoleMin = mm(0.25)
    ds.m_CopperEdgeClearance = mm(0.3)


def mm(v):
    return pcbnew.FromMM(v)


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def load_fp(libname):
    lib, name = libname.split(":")
    fp = pcbnew.FootprintLoad(os.path.join(FPLIB, lib + ".pretty"), name)
    assert fp is not None, libname
    return fp


def build(place_only=False):
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    set_rules(ds)
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
    board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
    board.SetLayerName(pcbnew.In1_Cu, "In1.Cu")
    board.SetLayerName(pcbnew.In2_Cu, "In2.Cu")

    # nets
    nets = {}
    for name in gennet.NETS:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni
    pin_net = {}
    for name, nodes in gennet.NETS.items():
        for ref, pin in nodes:
            pin_net[(ref, str(pin))] = name

    # net classes
    ns = ds.m_NetSettings
    dflt = ns.m_DefaultNetClass
    dflt.SetTrackWidth(mm(DEFAULT_CLASS[0])); dflt.SetClearance(mm(DEFAULT_CLASS[1]))
    dflt.SetViaDiameter(mm(DEFAULT_CLASS[2])); dflt.SetViaDrill(mm(DEFAULT_CLASS[3]))
    for cname, (tw, cl, vd, vdr, members) in NETCLASSES.items():
        nc = pcbnew.NETCLASS(cname)
        nc.SetTrackWidth(mm(tw)); nc.SetClearance(mm(cl))
        nc.SetViaDiameter(mm(vd)); nc.SetViaDrill(mm(vdr))
        ns.m_NetClasses[cname] = nc
        for n in members:
            ns.m_NetClassPatternAssignments.push_back(
                pcbnew.NETCLASS_PATTERN_ASSIGNMENT(n, cname)) if hasattr(pcbnew, "NETCLASS_PATTERN_ASSIGNMENT") else None
            nets[n].SetNetClass(nc)

    # outline
    pts = [(0, 0), (W, 0), (W, H), (0, H)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(x0, y0)); s.SetEnd(P(x1, y1))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
        board.Add(s)

    # mounting holes (non-plated: the frame stays isolated from GND)
    for i, (x, y) in enumerate(HOLES, start=1):
        fp = load_fp("MountingHole:MountingHole_2.7mm_M2.5")
        fp.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_2.7mm_M2.5"))
        fp.Reference().SetVisible(False)
        fp.SetReference(f"H{i}")
        fp.SetPosition(P(x, y))
        board.Add(fp)

    # footprints
    for ref, (value, *_rest) in gennet.COMPONENTS.items():
        fp = load_fp(gennet.FOOTPRINTS[ref])
        lib, name = gennet.FOOTPRINTS[ref].split(":")
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(value.split(",")[0][:40])
        x, y, rot = PLACE[ref]
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num in ("", "MP"):
                continue
            n = pin_net.get((ref, num))
            if n:
                pad.SetNet(nets[n])
            else:
                listed = {n for n, _ in gennet.COMPONENTS[ref][3]}
                # unused module GPIOs are not in the symbol; listed pins must be wired or NC
                assert num not in listed or (ref, num) in gennet.NC, f"{ref}.{num} has no net"
        # references on the fab layer (assembly drawing): at this density silk
        # references would sit on pads; the silkscreen keeps part outlines,
        # pin-1 marks and the connector labels added in labels()
        fp.Reference().SetLayer(pcbnew.F_Fab)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.6), mm(0.6)))
        fp.Reference().SetTextThickness(mm(0.1))
        board.Add(fp)
    # battery ground pad keeps thermal spokes to the pours so 16 AWG can be
    # hand-soldered
    for pad in board.FindFootprintByReference("J1").Pads():
        pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    # exposed pads and their thermal vias tie solid into every GND zone: the
    # planes are the heat path out of the DRV8262, TPS5430 and the module
    for ref, num in (("U2", "45"), ("U3", "9"), ("U1", "41")):
        for pad in board.FindFootprintByReference(ref).Pads():
            if pad.GetNumber() == num:
                pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    labels(board)
    # JST-GH mounting pads to GND for strain relief solder
    for fp in board.GetFootprints():
        if fp.GetReference().startswith("J") and fp.GetReference() != "J1":
            for pad in fp.Pads():
                if pad.GetNumber() == "MP":
                    pad.SetNet(nets["GND"])
    return board, nets


SILK_LABELS = [
    # text, x, y, layer. Connector labels go on the empty bottom silkscreen
    # (mirrored, read from below); the LED labels stay on top next to the lid holes.
    ("BAT+", 9.0, 8.6, "B"), ("GND", 9.0, 14.0, "B"),
    ("L MOTOR", 20.9, 39.4, "B"), ("R MOTOR", 31.4, 39.4, "B"),
    ("WPN SIG", 23.2, 7.6, "B"), ("ARM SW", 35.0, 7.6, "B"), ("RX CRSF", 47.0, 7.6, "B"),
    ("PROG", 47.5, 37.4, "B"), ("PWR", 13.0, 2.6, "F"), ("STAT", 17.0, 2.6, "F"),
    ("ACHILLES CTRL rev B", 30.0, 15.0, "B"),
]


def labels(board):
    for text, x, y, side in SILK_LABELS:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(text)
        t.SetPosition(P(x, y))
        t.SetLayer(pcbnew.F_SilkS if side == "F" else pcbnew.B_SilkS)
        t.SetMirrored(side == "B")
        t.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        t.SetTextThickness(mm(0.13))
        board.Add(t)
    # the ESP32 antenna end hangs past the right edge: drop its silk out there
    u1 = board.FindFootprintByReference("U1")
    for g in list(u1.GraphicalItems()):
        if g.GetLayer() == pcbnew.F_SilkS and pcbnew.ToMM(g.GetBoundingBox().GetRight()) - OX > W - 0.2:
            u1.Remove(g)


def zone(board, net, layer, poly, priority=0, solid=False, min_w=0.25, clearance=0.25):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetAssignedPriority(priority) if hasattr(z, "SetAssignedPriority") else z.SetPriority(priority)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in poly:
        ol.Append(mm(OX + x), mm(OY + y))
    z.SetMinThickness(mm(min_w))
    z.SetLocalClearance(mm(clearance))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    if solid:
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    else:
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.4))
    board.Add(z)
    return z


def pad_xy(board, ref, num):
    fp = board.FindFootprintByReference(ref)
    for pad in fp.Pads():
        if pad.GetNumber() == str(num):
            c = pad.GetPosition()
            return pcbnew.ToMM(c.x) - OX, pcbnew.ToMM(c.y) - OY
    raise KeyError(f"{ref}.{num}")


def track(board, net, pts, width, layer=pcbnew.F_Cu):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(x0, y0)); t.SetEnd(P(x1, y1))
        t.SetWidth(mm(width)); t.SetLayer(layer); t.SetNet(net)
        t.SetLocked(True)
        board.Add(t)


def via(board, net, x, y, dia=0.8, drill=0.4):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(P(x, y))
    v.SetWidth(mm(dia)); v.SetDrill(mm(drill))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(net); v.SetLocked(True)
    board.Add(v)


def power_copper(board, nets):
    """Hand-laid copper around the DRV8262 power pins, before autorouting.

    The four motor outputs are F.Cu pours from the three paralleled driver
    pins straight to the solder pads (about 2 mm wide). VM pins get short
    stubs to vias into the In2 VBAT plane; the PGND/GND pins tie into the
    exposed pad, which is stitched to the In1 GND plane by its thermal vias.
    """
    GND, VBAT = nets["GND"], nets["VBAT"]
    ys = 37.46                                   # outer end of the U2 bottom-row pads
    x = {n: pad_xy(board, "U2", n)[0] for n in range(1, 23)}
    # VM
    track(board, VBAT, [(x[2], ys - 0.3), (x[2], 38.3), (19.4, 38.9)], 0.35)
    via(board, VBAT, 19.4, 38.9)
    track(board, VBAT, [(x[11], ys - 0.3), (x[11], 37.7), (x[12], 37.7), (x[12], ys - 0.3)], 0.35)
    track(board, VBAT, [((x[11] + x[12]) / 2, 37.7), ((x[11] + x[12]) / 2, 39.6)], 0.5)
    via(board, VBAT, (x[11] + x[12]) / 2, 38.6)
    track(board, VBAT, [(x[21], ys - 0.3), (x[21], 38.3), (32.6, 38.9)], 0.35)
    via(board, VBAT, 32.6, 38.9)
    # PGND / GND pins into the exposed pad
    yi = 35.9
    for n in (3, 10, 13, 20, 22):
        track(board, GND, [(x[n], yi + 0.3), (x[n], 35.2)], 0.3)
    for n in (23, 28, 37):                        # top-row GND pins
        xt, yt = pad_xy(board, "U2", n)
        track(board, GND, [(xt, yt + 0.3), (xt, 30.8)], 0.3)
    # IPROPI escapes: these two sit between DVDD-strapped pins and are the
    # last thing the autorouter reaches otherwise
    for n, net in ((30, "IPROPI2"), (31, "IPROPI1")):
        xt, yt = pad_xy(board, "U2", n)
        track(board, nets[net], [(xt, yt - 0.5), (xt, 27.9)], 0.2)
    # C13 ground return straight down to the plane
    gx, gy = pad_xy(board, "C13", 2)
    track(board, GND, [(gx, gy), (gx, 42.4)], 0.5)
    via(board, GND, gx, 42.4)
    # VCP to C9
    cx, cy = pad_xy(board, "C9", 1)
    track(board, nets["VCP"], [(x[1], ys - 0.3), (x[1], 37.6), (cx, 37.6), (cx, cy)], 0.3)

    # motor pours (polygons in board mm)
    def m(ref, num):
        return pad_xy(board, ref, num)
    L1x, L2x = m("M1", 1)[0], m("M1", 2)[0]
    R1x, R2x = m("M2", 1)[0], m("M2", 2)[0]
    pours = {
        "MOTOR_L1": [(x[4] - 0.25, 36.0), (x[6] + 0.25, 36.0), (x[6] + 0.25, 39.6),
                     (L1x + 1.5, 41.6), (L1x + 1.5, 44.4), (L1x - 1.5, 44.4),
                     (L1x - 1.5, 41.4), (x[4] - 0.25, 39.3)],
        "MOTOR_L2": [(x[7] - 0.25, 36.0), (x[9] + 0.25, 36.0), (x[9] + 0.25, 41.6),
                     (L2x + 1.5, 41.6), (L2x + 1.5, 44.4), (L2x - 1.5, 44.4), (L2x - 1.5, 41.6),
                     (x[7] - 0.25, 40.6)],
        "MOTOR_R2": [(x[14] - 0.25, 36.0), (x[16] + 0.25, 36.0), (x[16] + 0.25, 40.6),
                     (R2x + 1.5, 41.6), (R2x + 1.5, 44.4), (R2x - 1.5, 44.4), (R2x - 1.5, 41.6),
                     (x[14] - 0.25, 41.6)],
        "MOTOR_R1": [(x[17] - 0.25, 36.0), (x[19] + 0.25, 36.0), (x[19] + 0.25, 39.3),
                     (R1x + 1.5, 41.4), (R1x + 1.5, 44.4), (R1x - 1.5, 44.4),
                     (R1x - 1.5, 41.6), (x[17] - 0.25, 39.6)],
    }
    for name, poly in pours.items():
        zone(board, nets[name], pcbnew.F_Cu, poly, priority=10, solid=True, min_w=0.3,
             clearance=0.25)


def planes(board, nets):
    full = [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)]
    zone(board, nets["GND"], pcbnew.In1_Cu, full, priority=0, clearance=0.25)
    zone(board, nets["VBAT"], pcbnew.In2_Cu, full, priority=0, clearance=0.25)


def pours(board, nets):
    """Outer-layer GND pours, added after routing so they do not steer it."""
    full = [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)]
    zone(board, nets["GND"], pcbnew.B_Cu, full, priority=0, solid=True, clearance=0.3)
    zone(board, nets["GND"], pcbnew.F_Cu, full, priority=0, solid=True, clearance=0.3)


PLANE_NETS = ("GND", "VBAT")
FAN_VIA = (0.6, 0.3)
FAN_CLEAR = 0.2


def _rect_dist(px, py, r):
    x0, y0, x1, y1 = r
    dx = max(x0 - px, 0, px - x1)
    dy = max(y0 - py, 0, py - y1)
    return math.hypot(dx, dy)


def _seg_dist(px, py, a, b):
    (ax, ay), (bx, by) = a, b
    vx, vy = bx - ax, by - ay
    L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * vx + (py - ay) * vy) / L))
    return math.hypot(px - ax - t * vx, py - ay - t * vy)


def _poly_dist(px, py, poly):
    inside = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > py) != (by > py) and px < ax + (py - ay) * (bx - ax) / (by - ay):
            inside = not inside
    if inside:
        return 0.0
    return min(_seg_dist(px, py, a, b) for a, b in zip(poly, poly[1:] + poly[:1]))


def _bb(item):
    b = item.GetBoundingBox()
    return (pcbnew.ToMM(b.GetLeft()) - OX, pcbnew.ToMM(b.GetTop()) - OY,
            pcbnew.ToMM(b.GetRight()) - OX, pcbnew.ToMM(b.GetBottom()) - OY)


def fanout(board, nets, keepouts):
    """Give every SMD pad on a plane net (GND, VBAT) its own via + stub.

    Freerouting 2.1 cannot connect pads to KiCad plane zones, so plane nets
    are taken out of the autorouter entirely: each pad gets a short stub to a
    via that lands in the In1 (GND) or In2 (VBAT) plane. Candidates are tried
    outward from the footprint first and must clear every other-net pad,
    track, via, motor pour and the board edge.
    """
    obst = []          # (kind, net, geom, half_width)
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            obst.append(("rect", pad.GetNetname(), _bb(pad), 0.0))
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            c = t.GetPosition()
            obst.append(("circ", t.GetNetname(), (pcbnew.ToMM(c.x) - OX, pcbnew.ToMM(c.y) - OY),
                         pcbnew.ToMM(t.GetWidth()) / 2))
        else:
            a, b = t.GetStart(), t.GetEnd()
            obst.append(("seg", t.GetNetname(), ((pcbnew.ToMM(a.x) - OX, pcbnew.ToMM(a.y) - OY),
                                                  (pcbnew.ToMM(b.x) - OX, pcbnew.ToMM(b.y) - OY)),
                         pcbnew.ToMM(t.GetWidth()) / 2))
    for net, poly in keepouts:
        obst.append(("poly", net, poly, 0.0))
    for x, y in HOLES:
        obst.append(("circ", "", (x, y), 3.0))

    def clear_point(px, py, rad, net, skip):
        if not (rad + 0.5 <= px <= W - rad - 0.5 and rad + 0.5 <= py <= H - rad - 0.5):
            return False
        for i, (kind, n, g, hw) in enumerate(obst):
            if n == net and n != "" or i in skip:
                continue
            if kind == "rect":
                d = _rect_dist(px, py, g)
            elif kind == "circ":
                d = math.hypot(px - g[0], py - g[1])
            elif kind == "poly":
                d = _poly_dist(px, py, g)
            else:
                d = _seg_dist(px, py, *g)
            if d < rad + hw + FAN_CLEAR:
                return False
        return True

    def clear_seg(a, b, hw, net, skip):
        n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.05))
        return all(clear_point(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, hw, net, skip)
                   for k in range(n + 1))

    added, failed = 0, []
    pad_index = {}
    for i, o in enumerate(obst):
        if o[0] == "rect":
            pad_index.setdefault((o[0], o[2]), i)
    done_tracks = {(round(pcbnew.ToMM(q.x), 2), round(pcbnew.ToMM(q.y), 2))
                   for t in board.GetTracks() for q in (t.GetStart(), t.GetEnd())}
    for fp in board.GetFootprints():
        fc = fp.GetPosition()
        fcx, fcy = pcbnew.ToMM(fc.x) - OX, pcbnew.ToMM(fc.y) - OY
        tht_nums = {p.GetNumber() for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH}
        for pad in fp.Pads():
            net = pad.GetNetname()
            if net not in PLANE_NETS or pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                continue
            if pad.GetNumber() in tht_nums:            # exposed pad with its own thermal vias
                continue
            r = _bb(pad)
            cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
            # already has hand-laid copper starting inside it?
            if any(r[0] - 0.01 <= x - OX <= r[2] + 0.01 and r[1] - 0.01 <= y - OY <= r[3] + 0.01
                   for x, y in done_tracks):
                continue
            me = pad_index[("rect", r)]
            dx, dy = cx - fcx, cy - fcy
            if abs(dx) < 1e-3 and abs(dy) < 1e-3:
                dx, dy = 0, -1
            base = math.atan2(dy, dx)
            angles = [base]
            for k in (1, 2, 3, 4):
                angles += [base + k * math.pi / 4, base - k * math.pi / 4]
            # snap to 45 degrees
            angles = [round(a / (math.pi / 4)) * (math.pi / 4) for a in angles]
            seen, cand = set(), []
            for a in angles:
                key = round(a % (2 * math.pi), 3)
                if key not in seen:
                    seen.add(key); cand.append(a)
            hw = 0.15 if net == "GND" else 0.2
            ok = False
            for d in [0.55 + 0.2 * k for k in range(12)]:
                for a in cand:
                    ex = max(r[2] - cx, 0) * abs(math.cos(a)) + max(r[3] - cy, 0) * abs(math.sin(a))
                    vx, vy = cx + math.cos(a) * (ex + d), cy + math.sin(a) * (ex + d)
                    if clear_point(vx, vy, FAN_VIA[0] / 2, net, {me}) and \
                            clear_seg((cx, cy), (vx, vy), hw, net, {me}):
                        tr = pcbnew.PCB_TRACK(board)
                        tr.SetStart(P(cx, cy)); tr.SetEnd(P(vx, vy))
                        tr.SetWidth(mm(2 * hw)); tr.SetLayer(pcbnew.F_Cu)
                        tr.SetNet(nets[net]); tr.SetLocked(True); board.Add(tr)
                        v = pcbnew.PCB_VIA(board)
                        v.SetPosition(P(vx, vy)); v.SetWidth(mm(FAN_VIA[0])); v.SetDrill(mm(FAN_VIA[1]))
                        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(nets[net]); v.SetLocked(True)
                        board.Add(v)
                        obst.append(("circ", net, (vx, vy), FAN_VIA[0] / 2))
                        obst.append(("seg", net, ((cx, cy), (vx, vy)), hw))
                        added += 1; ok = True
                        break
                if ok:
                    break
            if not ok:
                failed.append(f"{fp.GetReference()}.{pad.GetNumber()}")
    return added, failed


def dsn_for_router(src, dst, motor_nets):
    """Prepare KiCad's DSN for Freerouting.

    * plane nets (GND, VBAT) and the motor nets are removed from the
      network: they are already complete in copper (fan-out vias into the
      planes, motor pours), and their pre-laid copper becomes keepouts
    * the motor pours become keepouts
    * the remaining power nets go to their classes: SW to Power, 5V and 3V3 to Supply
      so they route wide
    """
    text = open(src).read()
    drop = set(PLANE_NETS) | set(motor_nets)

    def plane_sub(m):
        return f'(keepout "" {m.group(2)})' if m.group(1) in motor_nets else ""
    text = re.sub(r'\(plane (\S+) (\(polygon [^()]*\))\)', plane_sub, text)
    text = re.sub(r'\(net "?([^\s"()]+)"?\s*\(pins[^()]*\)\s*\)',
                  lambda m: "" if m.group(1) in drop else m.group(0), text)

    wide = {c: [n for n in NETCLASSES[c][4] if n not in drop] for c in ("Power", "Supply")}

    def class_sub(m):
        names = [n for n in m.group(2).split() if n.strip('"') not in drop]
        allwide = wide["Power"] + wide["Supply"]
        for c in ("Power", "Supply"):
            if m.group(1).startswith(f"(class {c}"):
                names = [n for n in names if n and n not in allwide] + wide[c]
        if m.group(1).startswith("(class kicad_default"):
            names = [n for n in names if n not in allwide]
        return m.group(1) + " " + " ".join(names) + "\n      " + m.group(3)
    text = re.sub(r'(\(class \S+(?: "")?)([^()]*)(\(circuit)', class_sub, text)

    def wire_sub(m):
        layer, width, *xy = m.group(1).split()
        if m.group(2) not in drop:
            return m.group(0)
        w = float(width) / 2
        xy = [float(v) for v in xy]
        out = []
        for i in range(0, len(xy) - 2, 2):
            (ax, ay, bx, by) = xy[i:i + 4]
            L = math.hypot(bx - ax, by - ay) or 1.0
            nx, ny = -(by - ay) / L * w, (bx - ax) / L * w
            ex, ey = (bx - ax) / L * w, (by - ay) / L * w
            pts = [(ax - ex + nx, ay - ey + ny), (bx + ex + nx, by + ey + ny),
                   (bx + ex - nx, by + ey - ny), (ax - ex - nx, ay - ey - ny)]
            out.append(f'(keepout "" (polygon {layer} 0 ' +
                       " ".join(f"{x:.0f} {y:.0f}" for x, y in pts) + "))")
        return "\n    ".join(out)
    wires = []
    text = re.sub(r'\(wire \(path ([^()]*)\)\(net (\S+)\)\(type fix\)\)',
                  lambda m: (wires.append(wire_sub(m)) or "") if m.group(2) in drop else m.group(0),
                  text)

    def via_sub(m):
        pad, x, y, net = m.group(1), m.group(2), m.group(3), m.group(4)
        if net not in drop:
            return m.group(0)
        dia = int(re.search(r"_(\d+):", pad).group(1))
        wires.append(f'(keepout "" (circle F.Cu {dia} {x} {y}))')
        wires.append(f'(keepout "" (circle B.Cu {dia} {x} {y}))')
        return ""
    text = re.sub(r'\(via "([^"]+)"\s+(-?\d+) (-?\d+) \(net (\S+)\)\(type fix\)\)', via_sub, text)
    # keepouts go into the structure section
    k = text.index("\n    (via ", text.index("(structure"))
    text = text[:k] + "\n    " + "\n    ".join(wires) + text[k:]
    open(dst, "w").write(text)


def sexp(text):
    toks = re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+', text)
    stack, cur = [], []
    for t in toks:
        if t == "(":
            stack.append(cur); cur = []
        elif t == ")":
            done = cur; cur = stack.pop(); cur.append(done)
        else:
            cur.append(t.strip('"'))
    return cur[0]


def find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            yield c


def import_ses(board, nets, path):
    """Add Freerouting's wires and vias to the board (KiCad 7's
    ImportSpecctraSES only works inside the GUI)."""
    text = open(path).read()
    assert text.strip(), "empty session file"
    tree = sexp(text)
    routes = next(find(tree, "routes"))
    res = next(find(routes, "resolution"))
    scale = {"um": 1e-3, "mm": 1.0, "mil": 0.0254, "inch": 25.4}[res[1]] / float(res[2])
    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu, "In1.Cu": pcbnew.In1_Cu,
              "In2.Cu": pcbnew.In2_Cu}
    stacks = {}
    for lib in find(routes, "library_out"):
        for ps in find(lib, "padstack"):
            m = re.search(r"_(\d+):(\d+)_um", ps[1])
            stacks[ps[1]] = (int(m.group(1)) / 1000, int(m.group(2)) / 1000)
    n_w = n_v = 0
    # the session holds the whole routed board: drop the previous round's
    # (unlocked) router copper, keep the hand-laid (locked) copper
    for t in list(board.GetTracks()):
        if not t.IsLocked():
            board.Remove(t)
    have = set()
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            have.add(("v", t.GetNetname(), t.GetPosition().x // 1000, t.GetPosition().y // 1000))
        else:
            a, b = t.GetStart(), t.GetEnd()
            ends = tuple(sorted([(a.x // 1000, a.y // 1000), (b.x // 1000, b.y // 1000)]))
            have.add(("t", t.GetNetname(), t.GetLayer(), ends))
    for no in find(routes, "network_out"):
        for net in find(no, "net"):
            ni = nets[net[1]]
            for w in find(net, "wire"):
                path_ = next(find(w, "path"))
                layer, width = layers[path_[1]], float(path_[2]) * scale
                xy = [float(v) * scale for v in path_[3:]]
                pts = [(xy[i] - OX, -xy[i + 1] - OY) for i in range(0, len(xy), 2)]
                for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                    a, b = P(x0, y0), P(x1, y1)
                    key = ("t", net[1], layer,
                           tuple(sorted([(a.x // 1000, a.y // 1000), (b.x // 1000, b.y // 1000)])))
                    if key in have:          # fixed copper echoed back by the router
                        continue
                    have.add(key)
                    t = pcbnew.PCB_TRACK(board)
                    t.SetStart(P(x0, y0)); t.SetEnd(P(x1, y1))
                    t.SetWidth(mm(width)); t.SetLayer(layer); t.SetNet(ni)
                    board.Add(t); n_w += 1
            for v in find(net, "via"):
                dia, drill = stacks.get(v[1], (0.6, 0.3))
                x, y = float(v[2]) * scale - OX, -float(v[3]) * scale - OY
                q = P(x, y)
                if ("v", net[1], q.x // 1000, q.y // 1000) in have:
                    continue
                vv = pcbnew.PCB_VIA(board)
                vv.SetPosition(P(x, y)); vv.SetWidth(mm(dia)); vv.SetDrill(mm(drill))
                vv.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); vv.SetNet(ni)
                board.Add(vv); n_v += 1
    return n_w, n_v


def preview(board, path):
    """Placement preview: courtyards, pads, holes."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle
    fig, ax = plt.subplots(figsize=(9, 7))
    ax.add_patch(Rectangle((0, 0), W, H, fill=False, lw=1.5, color="k"))
    for fp in board.GetFootprints():
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False, False)
        x0, y0 = pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetTop()) - OY
        ax.add_patch(Rectangle((x0, y0), pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()),
                               fill=False, lw=0.6, color="tab:purple"))
        for pad in fp.Pads():
            pb = pad.GetBoundingBox()
            ax.add_patch(Rectangle((pcbnew.ToMM(pb.GetLeft()) - OX, pcbnew.ToMM(pb.GetTop()) - OY),
                                   pcbnew.ToMM(pb.GetWidth()), pcbnew.ToMM(pb.GetHeight()),
                                   color="tab:orange" if pad.GetNetname() else "0.6", lw=0))
        c = fp.GetPosition()
        ax.text(pcbnew.ToMM(c.x) - OX, pcbnew.ToMM(c.y) - OY, fp.GetReference(), fontsize=5,
                ha="center", va="center", color="navy")
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            c = t.GetPosition()
            ax.add_patch(Circle((pcbnew.ToMM(c.x) - OX, pcbnew.ToMM(c.y) - OY),
                                pcbnew.ToMM(t.GetWidth()) / 2, color="tab:green", lw=0))
        else:
            a, b = t.GetStart(), t.GetEnd()
            col = "tab:red" if t.GetLayer() == pcbnew.F_Cu else "tab:blue"
            ax.plot([pcbnew.ToMM(a.x) - OX, pcbnew.ToMM(b.x) - OX],
                    [pcbnew.ToMM(a.y) - OY, pcbnew.ToMM(b.y) - OY], color=col,
                    lw=pcbnew.ToMM(t.GetWidth()) * 3.2, alpha=0.7, solid_capstyle="round")
    for z in board.Zones():
        if z.GetLayer() == pcbnew.F_Cu and z.GetNetname() != "GND":
            ol = z.Outline()
            pts = [(pcbnew.ToMM(ol.CVertex(k).x) - OX, pcbnew.ToMM(ol.CVertex(k).y) - OY)
                   for k in range(ol.TotalVertices())]
            ax.add_patch(matplotlib.patches.Polygon(pts, closed=True, color="tab:red", alpha=0.35, lw=0))
    ax.set_xlim(-2, W + 9); ax.set_ylim(H + 2, -2); ax.set_aspect("equal")
    ax.grid(True, lw=0.2)
    fig.savefig(path, dpi=160, bbox_inches="tight")


MOTOR_NETS = ("MOTOR_L1", "MOTOR_L2", "MOTOR_R1", "MOTOR_R2")


def route(board, workdir, passes=40, timeout=900):
    jar = os.environ.get("FREEROUTING_JAR", os.path.join(HERE, "freerouting-2.1.0.jar"))
    os.makedirs(workdir, exist_ok=True)
    raw, dsn, ses = (os.path.join(workdir, n) for n in ("kicad.dsn", "route.dsn", "route.ses"))
    assert pcbnew.ExportSpecctraDSN(board, raw)
    dsn_for_router(raw, dsn, MOTOR_NETS)
    if os.path.exists(ses):
        os.remove(ses)
    # Freerouting 2.1 ignores -mp on the command line; the pass limit and the
    # job timeout live in its user settings file
    cfg_path = "/tmp/freerouting/freerouting.json"
    cfg = json.load(open(cfg_path)) if os.path.exists(cfg_path) else {}
    cfg.setdefault("router", {}).update({"max_passes": passes, "job_timeout": "00:10:00"})
    cfg.setdefault("usage_and_diagnostic_data", {})["disable_analytics"] = True
    os.makedirs(os.path.dirname(cfg_path), exist_ok=True)
    json.dump(cfg, open(cfg_path, "w"), indent=1)
    cmd = ["java", "-jar", jar, "-de", dsn, "-do", ses, "-mp", str(passes),
           "--gui.enabled=false", "--router.max_passes=%d" % passes]
    try:
        subprocess.run(cmd, cwd=workdir, timeout=timeout, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        print("freerouting timed out")
    assert os.path.exists(ses), "freerouting wrote no session file"
    return ses


def drc(path, report):
    subprocess.run(["kicad-cli", "pcb", "drc", "--schematic-parity" if False else "--severity-error",
                    "--format", "json", "-o", report, path], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return json.load(open(report))


def patch_project(path):
    """Net classes by pattern and fab-house limits (JLCPCB 4-layer standard)."""
    pro = path.replace(".kicad_pcb", ".kicad_pro")
    d = json.load(open(pro))
    pats = []
    for cname, (*_x, members) in NETCLASSES.items():
        pats += [{"netclass": cname, "pattern": n} for n in members]
    d["net_settings"]["netclass_patterns"] = pats
    spec = dict(NETCLASSES, Default=DEFAULT_CLASS + ([],))
    classes = d["net_settings"]["classes"]
    have = {c["name"] for c in classes}
    for name in spec:
        if name not in have:
            classes.append(dict(classes[0], name=name))
    for c in d["net_settings"]["classes"]:
        if c["name"] in spec:
            tw, cl, vd, vdr, _m = spec[c["name"]]
            c.update({"track_width": tw, "clearance": cl, "via_diameter": vd, "via_drill": vdr})
    r = d["board"]["design_settings"]["rules"]
    r.update({"min_through_hole_diameter": 0.2, "min_via_diameter": 0.45,
              "min_via_annular_width": 0.1, "min_track_width": 0.15, "min_clearance": 0.15,
              "min_hole_to_hole": 0.25, "min_copper_edge_clearance": 0.3})
    json.dump(d, open(pro, "w"), indent=2)


_REMOVED = []


def prune_stubs(board):
    """Delete router leftovers: track ends that touch nothing of their net."""
    removed = 0
    kept = set()
    anchors = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
                if pad.IsOnLayer(layer):
                    anchors.setdefault(pad.GetNetname(), []).append(
                        ("rect", layer, bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
    while True:
        segs = [t for t in board.GetTracks() if t.GetClass() != "PCB_VIA"]
        vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
        def touches(t, pt):
            n, L = t.GetNetname(), t.GetLayer()
            for a in anchors.get(n, []):
                if a[1] == L and a[2] - 1 <= pt.x <= a[4] + 1 and a[3] - 1 <= pt.y <= a[5] + 1:
                    return True
            for v in vias:
                if v.GetNetname() == n and (v.GetPosition() - pt).EuclideanNorm() <= v.GetWidth() // 2:
                    return True
            for o in segs:
                if o is t or o.GetNetname() != n or o.GetLayer() != L:
                    continue
                if o.HitTest(pt, 0):
                    return True
            return False
        # micro-segments (router rounding, < 10 um): snap the neighbours that end on
        # one end of it onto the other end, then drop it, so the chain stays joined
        micro = [t for t in segs if not t.IsLocked() and t.GetLength() < mm(0.01)]
        for t in micro:
            a, b = t.GetStart(), t.GetEnd()
            for o in segs:
                if o is t or o in micro or o.GetNetname() != t.GetNetname() or o.GetLayer() != t.GetLayer():
                    continue
                if o.GetStart() == a:
                    o.SetStart(b)
                if o.GetEnd() == a:
                    o.SetEnd(b)
        def on_line(o, p):  # p on o's centreline, within 1 um
            ax, ay, bx, by = o.GetStart().x, o.GetStart().y, o.GetEnd().x, o.GetEnd().y
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            u = max(0.0, min(1.0, ((p.x - ax) * dx + (p.y - ay) * dy) / L2)) if L2 else 0.0
            return math.hypot(p.x - ax - u * dx, p.y - ay - u * dy) <= 1000

        def covered(t):   # lies wholly on another segment of its net (router overlap)
            return any(o is not t and o not in micro and o.GetNetname() == t.GetNetname()
                       and o.GetLayer() == t.GetLayer() and o.GetWidth() >= t.GetWidth()
                       and o.GetLength() > t.GetLength()
                       and on_line(o, t.GetStart()) and on_line(o, t.GetEnd()) for o in segs)
        dead = [t for t in segs if not t.IsLocked() and (
                t in micro or covered(t) or not (touches(t, t.GetStart()) and touches(t, t.GetEnd())))]
        # a via with copper on one layer only is dangling too
        for v in vias:
            if v.IsLocked():
                continue
            layers = {o.GetLayer() for o in segs if o.GetNetname() == v.GetNetname()
                      and (o.GetStart() == v.GetPosition() or o.GetEnd() == v.GetPosition())}
            if v.GetNetname() not in PLANE_NETS and len(layers) < 2:
                dead.append(v)
        # only keep a removal that leaves KiCad's connectivity unchanged, so a
        # prune rule that misjudges a piece of copper can never open a net
        board.BuildConnectivity()
        base = board.GetConnectivity().GetUnconnectedCount(False)
        gone = 0
        for t in dead:
            if t.m_Uuid.AsString() in kept:
                continue
            board.Remove(t)
            board.BuildConnectivity()
            if board.GetConnectivity().GetUnconnectedCount(False) > base:
                board.Add(t)                 # it was carrying a connection
                kept.add(t.m_Uuid.AsString())
            else:
                _REMOVED.append(t)  # keep the wrapper alive: freeing it corrupts SWIG's type table
                gone += 1
        if not gone:
            return removed
        removed += gone


def finish(path):
    """Reload from disk (a clean board object), fill zones, save."""
    patch_project(path)
    b = pcbnew.LoadBoard(path)
    set_rules(b.GetDesignSettings())
    print(f"pruned {prune_stubs(b)} dangling router stubs")
    b.BuildConnectivity()
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(path, b)
    patch_project(path)
    return pcbnew.LoadBoard(path)


DRC_IGNORE = ("lib_footprint_issues",)   # library-table lookups: depends on the local install


def run_drc(path, report):
    """KiCad 7's kicad-cli has no DRC; pcbnew.WriteDRCReport runs the same engine."""
    b = pcbnew.LoadBoard(path)
    raw = report + ".raw"
    pcbnew.WriteDRCReport(b, raw, pcbnew.EDA_UNITS_MILLIMETRES, True)
    text = open(raw).read()
    os.remove(raw)
    blocks = re.split(r"\n(?=\[)", text)
    keep = [blk for blk in blocks[1:] if not blk.startswith(tuple(f"[{k}]" for k in DRC_IGNORE))]
    errors = [blk for blk in keep if "Severity: error" in blk]
    warnings = [blk for blk in keep if "Severity: warning" in blk]
    # strip the run-specific header so the committed report only changes with the board
    with open(report, "w") as f:
        f.write("DRC: pcb/control-board.kicad_pcb (pcbnew.WriteDRCReport, all track errors)\n")
        f.write(f"errors: {len(errors)}, warnings: {len(warnings)} "
                f"(ignored: {', '.join(DRC_IGNORE)})\n\n")
        f.write("Expected: U1 'does not match copy in library' - build_board.py trims the\n"
                "module's silkscreen where the antenna end hangs past the board edge.\n\n")
        for blk in errors + warnings:
            f.write(re.sub(r"\n\*\*.*", "", blk.strip(), flags=re.S) + "\n")
    return errors, warnings


def fab(path, outdir):
    """Gerbers, drill, pick-and-place (JLCPCB column names)."""
    g = os.path.join(outdir, "gerbers")
    os.makedirs(g, exist_ok=True)
    for f in os.listdir(g):
        os.remove(os.path.join(g, f))
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
    run = lambda *a: subprocess.run(["kicad-cli", "pcb", "export", *a], check=True,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    run("gerbers", "--layers", layers, "--subtract-soldermask", "-o", g + "/", path)
    run("drill", "--format", "excellon", "--excellon-separate-th", "-o", g + "/", path)
    pos = os.path.join(outdir, "pos_raw.csv")
    run("pos", "--format", "csv", "--units", "mm", "--side", "front", "--smd-only", "-o", pos, path)
    rows = list(csv.reader(open(pos)))
    os.remove(pos)
    with open(os.path.join(outdir, "cpl.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in rows[1:]:
            ref, _val, _pkg, x, y, rot, side = r
            w.writerow([ref, f"{float(x):.3f}mm", f"{float(y):.3f}mm",
                        "Top" if side == "top" else "Bottom", f"{float(rot) % 360:.1f}"])
    zp = os.path.join(outdir, "achilles-ctrl-revB-gerbers.zip")
    import zipfile
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(g)):
            z.write(os.path.join(g, f), f)
    return sorted(os.listdir(g))


if __name__ == "__main__":
    work = os.environ.get("ROUTE_DIR", os.path.join(HERE, "build"))
    board, nets = build()
    power_copper(board, nets)
    planes(board, nets)
    motor_polys = [(z.GetNetname(), None) for z in board.Zones()]
    keep = []
    for z in board.Zones():
        if z.GetNetname() in MOTOR_NETS:
            ol = z.Outline()
            pts = [(pcbnew.ToMM(ol.CVertex(k).x) - OX, pcbnew.ToMM(ol.CVertex(k).y) - OY)
                   for k in range(ol.TotalVertices())]
            keep.append((z.GetNetname(), pts))
    added, failed = fanout(board, nets, keep)
    print(f"fan-out: {added} plane vias, failed: {failed}")
    preview(board, os.path.join(os.environ.get("PREVIEW_DIR", HERE), "placement_check.png"))
    if "--place" in sys.argv:
        pcbnew.SaveBoard(OUT_PCB, board)
        sys.exit(0)
    # Freerouting 2.1 sometimes reports a complete route but leaves a few
    # connections out of the session file. Route in rounds: the previous
    # round's copper goes back in as normal (rip-up-able) wires, so later
    # rounds start from it and only have the missing connections to close.
    os.makedirs(work, exist_ok=True)
    history = []
    for rnd in range(1, 13):
        tmp = os.path.join(work, "round.kicad_pcb")
        pcbnew.SaveBoard(tmp, board)
        patch_project(tmp)
        board = pcbnew.LoadBoard(tmp)           # fresh object: zone fill is safe
        board.BuildConnectivity()
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        board.BuildConnectivity()
        left = board.GetConnectivity().GetUnconnectedCount(False)
        print(f"round {rnd}: {left} unconnected")
        if left == 0:
            break
        history.append(left)
        if len(history) >= 3 and history[-1] == history[-2] == history[-3]:
            # stuck on the same few connections: Freerouting is not deterministic,
            # so throw its copper away and route the board again from scratch
            for t in [t for t in board.GetTracks() if not t.IsLocked()]:
                board.Remove(t)
                _REMOVED.append(t)
            history.clear()
            print("  stalled: ripped up router copper, routing from scratch")
        nets = {n: board.FindNet(n) for n in gennet.NETS}
        ses = route(board, os.path.join(work, f"r{rnd}"))
        nw, nv = import_ses(board, nets, ses)
        print(f"  imported {nw} track segments, {nv} vias")
    else:
        raise SystemExit("routing incomplete after 12 rounds")
    pours(board, nets)
    pcbnew.SaveBoard(OUT_PCB, board)
    b = finish(OUT_PCB)
    preview(b, os.path.join(HERE, "layout_preview.png"))
    errors, warnings = run_drc(OUT_PCB, os.path.join(HERE, "drc_report.txt"))
    print(f"DRC: {len(errors)} errors, {len(warnings)} warnings (pcb/drc_report.txt)")
    files = fab(OUT_PCB, os.path.join(HERE, "fab"))
    print("fab:", ", ".join(files))
    if errors:
        sys.exit(1)
    print("saved", OUT_PCB)
