"""Scaffold the Achilles v3 control-board layout in KiCad pcbnew format.

Board: 60 x 45 mm, 2 layer, 2 oz. Mounting pattern follows the deck CAD:
M2.5 holes on a 54 x 39 mm grid, so hole centers sit at (3, 3), (57, 3),
(3, 42), (57, 42) with the board origin at the top-left corner.

Placement intent (rev A, to iterate): power section on the left (XT30, TVS,
bulk, buck, LDO), ESP32 module center, DRV8262 along the bottom edge with its
sense network, connectors along the right edge. No copper yet: this emits the
outline, holes, and footprints with pads mapped to netlist nets, i.e. a
placement that can be opened in KiCad and routed from there.
"""
import importlib.util, os, re, uuid, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("gennet", os.path.join(HERE, "generate_netlist.py"))
gennet = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gennet)
COMPONENTS, NETS, FOOTPRINTS = gennet.COMPONENTS, gennet.NETS, gennet.FOOTPRINTS
FOOTPRINT_DIR = os.path.join(HERE, "kicad_footprints")

# DRV8262 pins that tie on the PCB (see pcb/README.md). Each group takes the
# net of its primary (netlisted) pin.
PARALLEL_GROUPS = [(2, (2, 11, 12, 21)), (22, (22, 23)), (3, (3, 10)),
                   (13, (13, 20)), (4, (4, 5, 6)), (7, (7, 8, 9)),
                   (17, (17, 18, 19)), (14, (14, 15, 16))]

W, H = 60.0, 45.0
HOLES = [(3, 3), (57, 3), (3, 42), (57, 42)]

# ref: (x, y, rotation)
# Layout bands: buck cluster across the top, ESP32 module mid-board (its
# antenna keepout is NOT honored in rev A: WiFi/BLE unused, control comes from
# the external ELRS RX), DRV8262 along the bottom edge, connectors right,
# battery input left. U2 is rotated 90 deg: its pads run 14 mm along Y native.
PLACE = {
    "J1": (10, 5, 180), "D1": (17, 25, 0), "C1": (8, 23.5, 0),
    "U3": (24, 4.5, 0), "C2": (28.5, 3, 0), "C7": (28.5, 6.5, 0),
    "L1": (33, 4.5, 0), "D2": (40.5, 4.5, 0), "C3": (45.5, 4.5, 0), "C4": (48, 4.5, 0),
    "R2": (45.5, 8, 0), "R3": (48, 8, 0), "R11": (42, 8.5, 0),
    "U1": (31, 21, 0),
    "U4": (10, 31, 0), "C5": (17, 30, 0), "C6": (17, 33, 0),
    "C8": (19, 35.5, 0), "R7": (3.5, 16, 0), "R8": (3.5, 19, 0),
    "LED1": (8, 39, 0), "R10": (12, 39, 0),
    "U2": (33, 39.7, 90), "C9": (42.6, 36.5, 0), "C10": (41.5, 33.5, 0), "C11": (19, 44, 0),
    "R12": (22.5, 36, 0), "R13": (21.75, 37.5, 0), "R14": (21.75, 39.5, 0), "R15": (21.75, 41.5, 0),
    "R16": (21.75, 43.5, 0), "R17": (48.75, 20.5, 0),
    "R18": (19.5, 34.5, 0), "R19": (19.5, 40, 0), "R20": (19.5, 42, 0),
    "R9": (52, 30, 0), "R18": (50, 24, 0), "U5": (46, 20, 0),
    "J2": (53, 8, 0), "J3": (55, 15, 90), "J4": (55, 20, 90),
    "J5": (55, 27, 90), "SW1": (55, 34, 90),
    "M1": (44, 42, 0), "M2": (50, 42, 0),
}

# ---- minimal s-expression tools (quoted strings kept as Q) ---------------
class Q(str):
    pass

def parse(text):
    toks = re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+', text)
    stack, out = [], []
    for t in toks:
        if t == "(":
            stack.append([])
        elif t == ")":
            node = stack.pop()
            if stack:
                stack[-1].append(node)
            else:
                out.append(node)
        elif t.startswith('"'):
            stack[-1].append(Q(t[1:-1].replace('\\"', '"').replace("\\\\", "\\")))
        else:
            stack[-1].append(t)
    return out[0]

def esc(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

def dump(node):
    if isinstance(node, list):
        return "(" + " ".join(dump(x) for x in node) + ")"
    if isinstance(node, Q):
        return esc(node)
    return node

def u():
    return str(uuid.uuid4())

def child(node, head):
    for x in node[1:]:
        if isinstance(x, list) and x and x[0] == head:
            return x
    return None

def load_mod(lib, name):
    path = os.path.join(FOOTPRINT_DIR, f"{lib}__{name}.kicad_mod")
    return parse(open(path).read())

# ---- net assignment ------------------------------------------------------
nets = list(NETS.keys())
NET_ID = {n: i + 1 for i, n in enumerate(nets)}
used = {}
for n, nodes in NETS.items():
    for ref, pin in nodes:
        used[(ref, str(pin))] = n
# extra U2 parallel-pin pads take the primary pin's net
for primary, group in PARALLEL_GROUPS:
    net = used.get(("U2", str(primary)))
    for pin in group:
        used.setdefault(("U2", str(pin)), net)

def pad_net(ref, num):
    return used.get((ref, num))

def footprint_node(ref, value, lib, part, x, y, rot):
    fp = load_mod(lib, part)
    name = Q(f"{lib}:{part}")
    node = ["footprint", name, ["layer", Q("F.Cu")], ["uuid", u()],
            ["at", f"{x:.3f}", f"{y:.3f}", str(rot)] if rot else
            ["at", f"{x:.3f}", f"{y:.3f}"]]
    for item in fp[1:]:
        if isinstance(item, list) and item and item[0] in ("at", "attr", "layer", "uuid"):
            if item[0] == "attr":
                node.append(item)
            continue
        node.append(item)
    node.append(["attr", Q("exclude_from_pos_files")] if False else
                (child(fp, "attr") or ["attr", Q("smd") if not lib.startswith(("Connector", "Mounting")) else Q("through_hole")]))
    # reference / value properties
    node.append(["property", Q("Reference"), Q(ref), ["at", "0", "-6", "90" if rot else "0"],
                 ["layer", Q("F.SilkS")], ["effects", ["font", ["size", "1", "1"], ["thickness", "0.15"]]]])
    node.append(["property", Q("Value"), Q(value), ["at", "0", "6", "90" if rot else "0"],
                 ["layer", Q("F.Fab")], ["effects", ["font", ["size", "1", "1"], ["thickness", "0.15"]]]])
    pad_count = 0
    for item in node:
        if isinstance(item, list) and item and item[0] == "pad":
            pad_count += 1
            num = item[1]
            old_net = child(item, "net")
            if old_net:
                item.remove(old_net)
            net = pad_net(ref, num) if num else ("GND" if ref in ("U1", "U2", "U3") else None)
            if net is None and ref == "U2" and num == "45":
                net = "GND"          # HTSSOP exposed pad (PowerPAD) -> GND
            if net is None and ref == "U3" and num == "9":
                net = "GND"          # DDA exposed pad -> GND
            if net:
                item.append(["net", str(NET_ID[net]), Q(net)])
    return node, pad_count

# ---- assemble ------------------------------------------------------------
out = ["kicad_pcb", ["version", "20241229"], ["generator", Q("achilles_layout_gen")],
       ["general", ["thickness", "1.6"], ["legacy_teardrops", Q("no")]],
       ["paper", Q("A4")],
       ["layers",
        ["0", Q("F.Cu"), Q("signal")], ["31", Q("B.Cu"), Q("signal")],
        ["34", Q("B.Paste"), Q("user")], ["35", Q("F.Paste"), Q("user")],
        ["36", Q("B.SilkS"), Q("user"), Q("B.Silkscreen")],
        ["37", Q("F.SilkS"), Q("user"), Q("F.Silkscreen")],
        ["38", Q("B.Mask"), Q("user")], ["39", Q("F.Mask"), Q("user")],
        ["40", Q("Dwgs.User"), Q("user"), Q("User.Drawings")],
        ["41", Q("Cmts.User"), Q("user"), Q("User.Comments")],
        ["44", Q("Edge.Cuts"), Q("user")],
        ["45", Q("Margin"), Q("user")],
        ["46", Q("B.CrtYd"), Q("user"), Q("B.Courtyard")],
        ["47", Q("F.CrtYd"), Q("user"), Q("F.Courtyard")],
        ["48", Q("B.Fab"), Q("user"), Q("B.Fabrication")],
        ["49", Q("F.Fab"), Q("user"), Q("F.Fabrication")]],
       ["setup",
        ["stackup", ["layer", Q("F.Cu"), ["type", Q("copper")], ["thickness", "0.0709"]],
         ["layer", Q("dielectric 1"), ["type", Q("prepreg")], ["thickness", "1.3969"], ["color", Q("0.13 0.18 0.20")]],
         ["layer", Q("B.Cu"), ["type", Q("copper")], ["thickness", "0.0709"]],
         ["layer", Q("B.Mask"), ["type", Q("soldermask")], ["thickness", "0.032"], ["color", Q("0.13 0.18 0.20")]],
         ["layer", Q("B.SilkS"), ["type", Q("silkscreen")], ["color", Q("0.9490 0.9098 0.0588")]]],
        ["pad_to_plane_clearance", "0.2"], ["min_clearance", "0.2"]],
       ["net", "0", Q("")]]
out += [["net", str(NET_ID[n]), Q(n)] for n in nets]

for a, b in [((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))]:
    out.append(["gr_line", ["start", str(a[0]), str(a[1])], ["end", str(b[0]), str(b[1])],
                ["stroke", ["width", "0.1"], ["type", Q("default")]],
                ["layer", Q("Edge.Cuts")], ["uuid", u()]])

for x, y in HOLES:
    lib, name = "MountingHole", "MountingHole_2.7mm_M2.5"
    node, _ = footprint_node(f"H{x:g}_{y:g}", "MountingHole", lib, name, x, y, 0)
    out.append(node)

pads_total = pads_netted = 0
for ref, (value, lib, part, pins) in sorted(COMPONENTS.items()):
    x, y, rot = PLACE[ref]
    fp_lib, fp_name = FOOTPRINTS[ref].split(":")
    node, pad_count = footprint_node(ref, value, fp_lib, fp_name, x, y, rot)
    out.append(node)
    for item in node:
        if isinstance(item, list) and item and item[0] == "pad":
            pads_total += 1
            if child(item, "net"):
                pads_netted += 1

import router, re
args = (PLACE, FOOTPRINTS, COMPONENTS, pad_net,
        NET_ID, nets, W, H, HOLES, load_mod, child)
TRK, VIAS, ZONE, rstats = router.route(*args)
for line in rstats:
    print(line)
# second pass: IC pads the first pass could not reach get escape vias
escapes = set()
for line in rstats:
    if line.startswith("UNROUTED"):
        for ref, num in re.findall(r"\b(U1|U3|U5)\.(\d+)", line):
            escapes.add((ref, int(num)))
if escapes:
    print(f"pass 2: escape vias for {sorted(escapes)}")
    TRK, VIAS, ZONE, rstats = router.route(*args, escapes=escapes)
    for line in rstats:
        print(line)
for (x1, y1, x2, y2, w_, layer, net) in TRK:
    out.append(["segment", ["start", f"{x1:.3f}", f"{y1:.3f}"],
                ["end", f"{x2:.3f}", f"{y2:.3f}"], ["width", f"{w_:.3f}"],
                ["layer", Q(layer)], ["net", str(NET_ID[net])], ["uuid", u()]])
for (vx, vy, net) in VIAS:
    out.append(["via", ["at", f"{vx:.3f}", f"{vy:.3f}"], ["size", "0.6"],
                ["drill", "0.3"], ["layers", Q("F.Cu"), Q("B.Cu")],
                ["net", str(NET_ID[net])], ["uuid", u()]])
for zi, zl in enumerate(("B.Cu", "F.Cu")):
    out.append(["zone", ["net", str(NET_ID["GND"])], ["net_name", Q("GND")],
                ["layers", Q(zl)], ["hatch", Q("edge"), "0.5"],
                ["min_thickness", "0.25"],
                ["polygon", ["pts"] + [["xy", f"{x:.2f}", f"{y:.2f}"] for x, y in ZONE[zi]]],
                ["fill", "yes", ["thermal_gap", "0.4"], ["thermal_bridge_width", "0.4"]],
                ["uuid", u()]])

open(os.path.join(HERE, "control-board.kicad_pcb"), "w").write(dump(out))
print(f"wrote control-board.kicad_pcb: {pads_total} pads, {pads_netted} netted, "
      f"{pads_total - pads_netted} unnetted (no-connects and spare pads)")

# ---- render a top view for eyeballing ------------------------------------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mp

fig, ax = plt.subplots(figsize=(9, 7.2))
ax.add_patch(mp.Rectangle((0, 0), W, H, fill=False, lw=2, ec="k"))
ax.add_patch(mp.Rectangle((0.3, 0.3), W - 0.6, H - 0.6, facecolor="#7fd97f",
                          alpha=0.15, lw=0))
COLORS = {"GND": "k", "VBAT": "r", "5V": "darkorange", "3V3": "b",
          "DVDD": "purple", "SW": "green", "PH": "green"}
for (x1, y1, x2, y2, w_, layer, net) in TRK:
    col = COLORS.get(net, "slategray")
    ax.plot([x1, x2], [H - y1, H - y2], "-", color=col,
            lw=max(0.8, w_ * 2.2), alpha=0.95 if layer == "F.Cu" else 0.45,
            solid_capstyle="round")
for (vx, vy, net) in VIAS:
    ax.add_patch(mp.Circle((vx, H - vy), 0.3, fc="k", ec="none", alpha=0.85))
for ref, (value, lib, part, pins) in COMPONENTS.items():
    x, y, rot = PLACE[ref]
    fpl, fpn = FOOTPRINTS[ref].split(":")
    fp = load_mod(fpl, fpn)
    # footprint courtyard approx: use pads bbox
    xs, ys = [], []
    for item in fp[1:]:
        if isinstance(item, list) and item and item[0] == "pad":
            at = child(item, "at")
            xs.append(float(at[1])); ys.append(float(at[2]))
    import math
    r = math.radians(rot)
    def wpos(ax_, ay_):
        wx = x + ax_ * math.cos(r) - ay_ * math.sin(r)
        wy = y + ax_ * math.sin(r) + ay_ * math.cos(r)
        return wx, H - wy
    if xs:
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        w = max(xs) - min(xs) + 3; h = max(ys) - min(ys) + 3
        bx, by = wpos(cx, cy)
        ax.add_patch(mp.Rectangle((bx - w / 2, by - h / 2), w, h,
                                  fill=False, lw=1, ec="gray"))
        ax.text(bx, by, ref, fontsize=7, ha="center", va="center")
    for item in fp[1:]:
        if isinstance(item, list) and item and item[0] == "pad":
            at = child(item, "at")
            px, py = wpos(float(at[1]), float(at[2]))
            net = pad_net(ref, item[1]) if item[1] else ("GND" if ref in ("U2", "U3") else None)
            c = COLORS.get(net, "lightgray")
            ax.plot(px, py, "s", color=c, ms=2.5)
for hx, hy in HOLES:
    ax.add_patch(mp.Circle((hx, H - hy), 1.35, fill=False, ec="k"))
    ax.plot(hx, H - hy, "+", color="k")
ax.set_xlim(-2, W + 2); ax.set_ylim(-2, H + 2); ax.set_aspect("equal")
ax.set_title("Achilles control board rev A: placement + first routing pass")
fig.tight_layout()
fig.savefig(os.path.join(HERE, "layout_preview.png"), dpi=150)
print("wrote layout_preview.png")
