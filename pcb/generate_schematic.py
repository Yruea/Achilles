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

POWER = {"GND", "3V3", "5V", "VBAT+", "VBAT"}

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

# placement on an A2 sheet: passives in a grid, ICs in a column sized to
# their symbol heights, connectors in the last column
PLACE = {}
smalls = sorted([r for r in COMPONENTS if r[0] in "CLDR" or r.startswith("LED")],
                key=lambda r: (r.rstrip("0123456789"), int("".join(c for c in r if c.isdigit()) or 0)))
for i, ref in enumerate(smalls):
    PLACE[ref] = (25.4 + (i // 12) * 25.4, 30.48 + (i % 12) * 15.24)
x_ic = 25.4 + (len(smalls) // 12 + 1) * 25.4 + 30.48
y = 25.4
for ref in [r for r in COMPONENTS if r[0] == "U"]:
    _, w2, h2 = layout(COMPONENTS[ref][2], COMPONENTS[ref][3])
    if y + 2 * h2 > 380:
        x_ic += 76.2
        y = 25.4
    PLACE[ref] = (x_ic, y + h2 + 5.08)
    y += 2 * h2 + 20.32
x_conn = x_ic + 81.28
for i, ref in enumerate([r for r in COMPONENTS if r[0] in "JM"]):
    PLACE[ref] = (x_conn, 30.48 + i * 22.86)
PLACE = {k: (round(v[0] / 2.54) * 2.54, round(v[1] / 2.54) * 2.54) for k, v in PLACE.items()}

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
        f'    (property "Footprint" "{gennet.FOOTPRINTS[ref]}" (at {X:.2f} {Y:.2f} 0)'
        ' (effects (font (size 1.27 1.27)) hide))\n'
        f'    (property "Datasheet" "~" (at {X:.2f} {Y:.2f} 0)'
        ' (effects (font (size 1.27 1.27)) hide))\n' +
        "\n".join(pin_lines) + '\n'
        f'    (instances (project "control-board" (path "/" (reference "{ref}") (unit 1))))\n'
        '  )')

doc = [
    '(kicad_sch (version 20231120) (generator "fo") (generator_version "8.0")',
    f'  (uuid "{u()}")',
    '  (paper "A2")',
    '  (title_block (title "Achilles v3 control board") (date "2026-12-19") (rev "B"))',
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
assert n_nc == len(gennet.NC), (n_nc, len(gennet.NC))  # TPS5430 ENA floats high internally
open(os.path.join(HERE, "control-board.kicad_sch"), "w").write(text)
print(f"wrote control-board.kicad_sch: {len(COMPONENTS)} symbols, {n_labels} net labels, {n_nc} no-connects, sexp balanced")

# ---- my own visual check: render symbols, pins, labels ----
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(20, 22))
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
        # the pin runs 2.54 mm from its connection point into the body
        bx = sx + {0: 2.54, 180: -2.54}.get(ang, 0.0)
        by = sy + {270: 2.54, 90: -2.54}.get(ang, 0.0)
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
xs = [v[0] for v in PLACE.values()]; ys = [v[1] for v in PLACE.values()]
ax.set_xlim(min(xs) - 40, max(xs) + 30); ax.set_ylim(-(max(ys) + 30), -(min(ys) - 20)); ax.set_aspect("equal"); ax.axis("off")
plt.tight_layout()
plt.savefig(os.path.join(HERE, "schematic_preview.png"), dpi=110)
print("wrote schematic_preview.png")
