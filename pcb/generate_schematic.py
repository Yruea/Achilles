"""Draw the Achilles v3 control-board schematic from the netlist.

Style: labels-on-pins. Every pin carries its net name as a local label at the
pin's connection point, so connectivity matches pcb/control-board.net exactly
with no wires to route on paper. Open in KiCad, run ERC, tidy placement, then
assign footprints. Pin numbers are scaffold placeholders until checked against
the datasheets.
"""
import importlib.util, os, uuid, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("gennet", os.path.join(HERE, "generate_netlist.py"))
gennet = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gennet)
COMPONENTS, NETS = gennet.COMPONENTS, gennet.NETS
u = lambda: str(uuid.uuid4())

POWER = {"GND", "3V3", "5V", "VBAT+"}

def layout(part, pins):
    """Return [(num, name, ex, ey, ang)] symbol-local pin geometry."""
    n = len(pins)
    if n <= 2 and part[0] in "CLDR" or part in ("D_TVS", "LED", "L", "R", "C", "CP"):
        h2 = 3.81
        return [(pins[0][0], pins[0][1], 0, h2, 270), (pins[1][0], pins[1][1], 0, -h2, 90)], 2.54, h2
    if n <= 6:  # connector: all pins on the left
        h2 = (n - 1) * 1.27 + 1.27
        w2 = 5.08
        out = []
        for i, (num, name) in enumerate(pins):
            y = h2 - i * 2.54
            out.append((num, name, -(w2 + 2.54), y, 0))
        return out, w2, h2
    w2 = 12.7 if part.startswith(("ESP32", "DRV8262")) else 10.16
    nL = (n + 1) // 2
    h2 = max(nL, n - nL) * 1.27 + 1.27
    out = []
    for i, (num, name) in enumerate(pins):
        if i < nL:
            y = (nL - 1) * 1.27 - i * 2.54
            out.append((num, name, -(w2 + 2.54), y, 0))
        else:
            j = i - nL
            y = (n - nL - 1) * 1.27 - j * 2.54
            out.append((num, name, w2 + 2.54, y, 180))
    return out, w2, h2

PLACE = {}
cols = [25.4, 50.8, 76.2, 101.6]
smalls = [r for r in COMPONENTS if r[0] in "CLDR" or r in ("LED1", "D1")]
for i, ref in enumerate(sorted(smalls)):
    PLACE[ref] = (cols[i // 10], 30.48 + (i % 10) * 10.16)
ics = [r for r in COMPONENTS if r[0] == "U"]
for i, ref in enumerate(ics):
    PLACE[ref] = (127.0, [48.26, 85.09, 116.84, 137.16, 157.48][i])
conns = [r for r in COMPONENTS if r[0] in "JMS" or r == "SW1"]
for i, ref in enumerate(conns):
    PLACE[ref] = (182.88, 30.48 + i * 17.78)

symbols, instances, labels, ncs = [], [], [], []
used = {}
for net, nodes in NETS.items():
    for ref, pin in nodes:
        used.setdefault((ref, str(pin)), []).append(net)
assert all(len(v) == 1 for v in used.values()), "pin on two nets"

for ref, (value, lib, part, pins) in COMPONENTS.items():
    fp = gennet.FOOTPRINTS.get(ref, "")
    geo, w2, h2 = layout(part, pins)
    X, Y = PLACE[ref]
    top = h2 + 5.08
    symbols.append(
        f'    (symbol "Achilles:{part}" (pin_names (offset 0.508)) (in_bom yes) (on_board yes)\n'
        f'      (property "Reference" "{ref[0]}" (at 0 {top + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))\n'
        f'      (property "Value" "{part}" (at 0 {-top - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))\n'
        f'      (property "Footprint" "{fp}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'      (symbol "{part}_0_1"\n'
        f'        (rectangle (start {-w2:.2f} {h2:.2f}) (end {w2:.2f} {-h2:.2f})'
        ' (stroke (width 0.254) (type default)) (fill (type background)))\n'
        f'      )\n'
        f'      (symbol "{part}_1_1"\n' +
        "\n".join(
            f'        (pin {"power_in" if name in POWER else "passive"} line '
            f'(at {ex:.2f} {ey:.2f} {ang}) (length 2.54)\n'
            f'          (name "{name}" (effects (font (size 1.27 1.27))))\n'
            f'          (number "{num}" (effects (font (size 1.27 1.27)))))'
            for num, name, ex, ey, ang in geo) +
        "\n      )\n    )")
    pin_lines = []
    for num, name, ex, ey, ang in geo:
        pin_lines.append(f'    (pin "{num}" (uuid "{u()}"))')
        # sheet position: sheet y is inverted vs symbol coords
        sx, sy = X + ex, Y - ey
        net = used.get((ref, num))
        if net:
            just = "left bottom" if ang == 180 else "right bottom"
            if ang in (90, 270):
                just = "center bottom" if ang == 270 else "center top"
            labels.append(f'  (label "{net[0]}" (at {sx:.2f} {sy:.2f} 0)'
                          f' (effects (font (size 1.27 1.27)) (justify {just})))')
        else:
            ncs.append(f'  (no_connect (at {sx:.2f} {sy:.2f}) (uuid "{u()}"))')
    instances.append(
        f'  (symbol (lib_id "Achilles:{part}") (at {X:.2f} {Y:.2f} 0) (unit 1)\n'
        f'    (in_bom yes) (on_board yes) (dnp no)\n'
        f'    (uuid "{u()}")\n'
        f'    (property "Reference" "{ref}" (at {X:.2f} {Y - h2 - 3.81:.2f} 0)'
        ' (effects (font (size 1.27 1.27))))\n'
        f'    (property "Value" "{value}" (at {X:.2f} {Y + h2 + 3.81:.2f} 0)'
        ' (effects (font (size 1.27 1.27))))\n'
        f'    (property "Footprint" "" (at {X:.2f} {Y:.2f} 0)'
        ' (effects (font (size 1.27 1.27)) hide))\n'
        f'    (property "Datasheet" "~" (at {X:.2f} {Y:.2f} 0)'
        ' (effects (font (size 1.27 1.27)) hide))\n' +
        "\n".join(pin_lines) + '\n'
        f'    (instances (project "control-board" (path "/" (reference "{ref}") (unit 1))))\n'
        '  )')

doc = [
    '(kicad_sch (version 20231120) (generator "fo") (generator_version "8.0")',
    f'  (uuid "{u()}")',
    '  (paper "A4")',
    '  (title_block (title "Achilles v3 control board") (date "2026-12-17"))',
    '  (lib_symbols',
    "\n".join(symbols),
    '  )',
    "\n".join(instances),
    "\n".join(labels),
    "\n".join(ncs),
    '  (sheet_instances (path "/" (page "1")))',
    ')',
]
text = "\n".join(doc) + "\n"
depth = 0
for ch in text:
    if ch == "(":
        depth += 1
    elif ch == ")":
        depth -= 1
    assert depth >= 0
assert depth == 0, depth
n_labels = sum(1 for ln in text.splitlines() if ln.startswith("  (label "))
n_nc = sum(1 for ln in text.splitlines() if ln.startswith("  (no_connect "))
assert n_labels == len(used), (n_labels, len(used))
assert n_nc == 6, n_nc  # 5 listed NCs + TPS5430 ENA (floats high internally)
open(os.path.join(HERE, "control-board.kicad_sch"), "w").write(text)
print(f"wrote control-board.kicad_sch: {len(COMPONENTS)} symbols, {n_labels} net labels, {n_nc} no-connects, sexp balanced")

# ---- my own visual check: render symbols, pins, labels ----
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(16, 20))
for ref, (value, lib, part, pins) in COMPONENTS.items():
    fp = gennet.FOOTPRINTS.get(ref, "")
    geo, w2, h2 = layout(part, pins)
    X, Y = PLACE[ref]
    ax.add_patch(plt.Rectangle((X - w2, -(Y + h2)), 2 * w2, 2 * h2,
                               fill=True, fc="#eef3ff", ec="k", lw=1))
    ax.text(X, -(Y - h2 - 2.5), ref, ha="center", fontsize=7, weight="bold")
    ax.text(X, -(Y + h2 + 2.5), part[:22], ha="center", fontsize=5.5)
    for num, name, ex, ey, ang in geo:
        sx, sy = X + ex, Y - ey
        bx = X + (0 if ang in (90, 270) else (w2 if ang == 180 else -w2))
        by = Y + (0 if ang in (0, 180) else (h2 if ang == 90 else -h2))
        ax.plot([bx, sx], [-by, -sy], "k-", lw=0.8)
        net = used.get((ref, num))
        color = "red" if net and net[0] in POWER else "#0055aa"
        dx = -1.0 if ang == 0 else (1.0 if ang == 180 else 0)
        dy = 0
        if ang == 270: dy, dx = 1.0, 0
        if ang == 90: dy, dx = -1.0, 0
        ax.text(sx + dx * 1.2, -sy + dy * 1.2, net[0] if net else "NC",
                fontsize=4.2, color=color, rotation=0,
                ha="right" if dx < 0 else ("left" if dx > 0 else "center"),
                va="bottom" if dy > 0 else ("top" if dy < 0 else "center"))
ax.set_xlim(0, 210); ax.set_ylim(-290, -10); ax.set_aspect("equal"); ax.axis("off")
plt.tight_layout()
plt.savefig(os.path.join(HERE, "schematic_preview.png"), dpi=110)
print("wrote schematic_preview.png")
