"""Connectivity check for the generated schematic (stands in for ERC on
KiCad 7, whose CLI has no ERC): parse control-board.kicad_sch, rebuild every
net from the labels sitting on pin ends, and compare with NETS in
generate_netlist.py. Also checks that every unlabelled pin carries a
no-connect flag."""
import importlib.util, os, re, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("gennet", os.path.join(HERE, "generate_netlist.py"))
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
txt = open(os.path.join(HERE, "control-board.kicad_sch")).read()

# library symbol pin geometry
lib = {}
for m in re.finditer(r'\(symbol "Achilles:([^"]+)"(.*?)\n    \)\n', txt, re.S):
    pins = re.findall(r'\(pin \w+ line \(at ([-\d.]+) ([-\d.]+) \d+\).*?\(number "([^"]+)"', m.group(2), re.S)
    lib[m.group(1)] = {num: (float(x), float(y)) for x, y, num in pins}
inst = re.findall(r'\(symbol \(lib_id "Achilles:([^"]+)"\) \(at ([-\d.]+) ([-\d.]+) 0\).*?\(reference "([^"]+)"\)', txt, re.S)
labels = {}
for name, x, y in re.findall(r'\(label "([^"]+)" \(at ([-\d.]+) ([-\d.]+) 0\)', txt):
    labels.setdefault((round(float(x), 2), round(float(y), 2)), []).append(name)
ncs = {(round(float(x), 2), round(float(y), 2)) for x, y in re.findall(r'\(no_connect \(at ([-\d.]+) ([-\d.]+)\)', txt)}

nets, errors = {}, []
for part, X, Y, ref in inst:
    X, Y = float(X), float(Y)
    for num, (ex, ey) in lib[part].items():
        pt = (round(X + ex, 2), round(Y - ey, 2))
        names = labels.get(pt, [])
        if len(names) > 1:
            errors.append(f"{ref}.{num}: two labels {names}")
        elif names:
            nets.setdefault(names[0], set()).add((ref, num))
        elif pt not in ncs:
            errors.append(f"{ref}.{num}: dangling (no label, no no-connect)")
want = {n: {(r, str(p)) for r, p in nodes} for n, nodes in g.NETS.items()}
for n in set(want) | set(nets):
    if want.get(n) != nets.get(n):
        errors.append(f"net {n}: schematic {sorted(nets.get(n, []))} != netlist {sorted(want.get(n, []))}")
if errors:
    print("\n".join(errors)); sys.exit(1)
print(f"schematic check ok: {len(inst)} symbols, {len(nets)} nets match generate_netlist.py, "
      f"{len(ncs)} no-connects, no dangling pins")
