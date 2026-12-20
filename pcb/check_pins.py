"""Cross-check the netlist's IC pin tables, and the firmware pin map, against
independent sources.

    python3 pcb/check_pins.py

1. Every IC that has a symbol in KiCad's official library: each pin number
   used in generate_netlist.py must carry the same function there (name, or
   for unnamed gate pins, direction).
2. Every pin number must exist as a pad on the footprint the board uses.
3. Every GPIO constant in firmware/src/main.cpp must land, through the
   module pin table, on the net the firmware means.

The DRV8262 has no KiCad library symbol, so it is checked against
DRV8262_SLVSFV5C below: the DDW, dual H-bridge pinout transcribed from TI's
datasheet SLVSFV5C (rev C, July 2025), Figure 4-3 and Table 4-1.

Exits non-zero on any mismatch.
"""
import importlib.util, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SYM_DIR = os.environ.get("KICAD7_SYMBOL_DIR", "/usr/share/kicad/symbols")
FP_DIR = os.environ.get("KICAD7_FOOTPRINT_DIR", "/usr/share/kicad/footprints")

spec = importlib.util.spec_from_file_location("gennet", os.path.join(HERE, "generate_netlist.py"))
gennet = importlib.util.module_from_spec(spec)
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(gennet)

# ref -> (library, symbol). Names in the netlist may add a suffix after "_"
# (IO4_CRSF_RX is the library's IO4).
LIB_SYMBOLS = {
    "U1": ("RF_Module", "ESP32-S3-WROOM-1"),
    "U3": ("Regulator_Switching", "TPS5430DDA"),
    "U4": ("Regulator_Linear", "AP2112K-3.3"),
    "U5": ("74xGxx", "74LVC1G08"),
}
# TI SLVSFV5C Figure 4-3: DRV8262 DDW package, dual H-bridge mode, top view.
# Pin 45 is the footprint's number for the thermal pad.
DRV8262_SLVSFV5C = {
    1: "VCP", 2: "VM", 3: "PGND12", 4: "OUT1", 5: "OUT1", 6: "OUT1", 7: "OUT2",
    8: "OUT2", 9: "OUT2", 10: "PGND12", 11: "VM", 12: "VM", 13: "PGND34", 14: "OUT4",
    15: "OUT4", 16: "OUT4", 17: "OUT3", 18: "OUT3", 19: "OUT3", 20: "PGND34", 21: "VM",
    22: "GND", 23: "GND", 24: "DVDD", 25: "VCC", 26: "nFAULT", 27: "OCPM", 28: "MODE1",
    29: "MODE2", 30: "IPROPI2", 31: "IPROPI1", 32: "RSVD", 33: "VREF2", 34: "VREF1",
    35: "TOFF", 36: "RSVD", 37: "DECAY", 38: "IN4", 39: "IN3", 40: "IN2", 41: "IN1",
    42: "nSLEEP", 43: "CPL", 44: "CPH", 45: "PAD",
}
# library pin names that differ only in spelling
ALIASES = {("U3", "ENA"): "EN", ("U3", "PAD"): "GNDPAD", ("U1", "GND_PAD"): "GND"}
# unnamed gate pins: compare the electrical direction instead
GATE_DIR = {("U5", "A"): "input", ("U5", "B"): "input", ("U5", "Y"): "output"}


def symbol_pins(lib, name):
    text = open(os.path.join(SYM_DIR, lib + ".kicad_sym")).read()
    i = text.index(f'(symbol "{name}"')
    j = text.find('\n  (symbol "', i + 10)
    body = text[i:j if j > 0 else None]
    ext = re.search(r'\(extends "([^"]+)"', body[:400])
    if ext:
        return symbol_pins(lib, ext.group(1))
    pins = {}
    for m in re.finditer(r'\(pin (\w+) \w+.*?\(name "([^"]*)".*?\(number "([^"]*)"', body, re.S):
        pins[m.group(3)] = (m.group(2), m.group(1))
    return pins


def footprint_pads(fpid):
    lib, name = fpid.split(":")
    path = os.path.join(FP_DIR, lib + ".pretty", name + ".kicad_mod")
    return set(re.findall(r'\(pad "?([^"\s)]+)', open(path).read()))


def main():
    fails = []
    print("IC pin tables against the KiCad symbol library")
    for ref, (lib, sym) in LIB_SYMBOLS.items():
        lib_pins = symbol_pins(lib, sym)
        ok = 0
        for num, name in gennet.COMPONENTS[ref][3]:
            if num not in lib_pins:
                fails.append(f"{ref}.{num} {name}: no pin {num} on {lib}:{sym}")
                continue
            lname, ltype = lib_pins[num]
            want = ALIASES.get((ref, name), name)
            if (ref, name) in GATE_DIR:
                good = ltype == GATE_DIR[(ref, name)]
            else:
                good = want == lname or want.startswith(lname + "_")
            if good:
                ok += 1
            else:
                fails.append(f"{ref}.{num}: netlist '{name}', library '{lname}' ({ltype})")
        print(f"  {ref} {lib}:{sym}: {ok}/{len(gennet.COMPONENTS[ref][3])} pins match")
    used = dict((int(n), name) for n, name in gennet.COMPONENTS["U2"][3])
    bad = [f"U2.{n}: netlist '{used.get(n)}', SLVSFV5C '{ref}'"
           for n, ref in DRV8262_SLVSFV5C.items() if used.get(n) != ref]
    bad += [f"U2.{n}: not in SLVSFV5C" for n in used if n not in DRV8262_SLVSFV5C]
    fails += bad
    print(f"  U2 DRV8262 (TI SLVSFV5C Fig. 4-3, no KiCad symbol): "
          f"{len(DRV8262_SLVSFV5C) - len(bad)}/{len(DRV8262_SLVSFV5C)} pins match")
    # strap levels the netlist must give the DRV8262 (SLVSFV5C 6.4, 6.5, 6.10)
    straps = {28: ("GND", "MODE1 low: dual H-bridge"), 29: ("DVDD", "MODE2 DVDD: PWM interface"),
              37: ("GND", "DECAY low: slow decay for brushed DC"),
              27: ("DVDD", "OCPM high: auto-retry after OCP"),
              25: ("DVDD", "VCC tied to DVDD (no separate logic supply)")}
    net_of = {pin: net for net, nodes in gennet.NETS.items() for ref, pin in nodes if ref == "U2"}
    for pin, (net, why) in straps.items():
        if net_of.get(pin) != net:
            fails.append(f"U2.{pin} on {net_of.get(pin)}, expected {net} ({why})")
    for pin in (32, 36):
        if pin in net_of:
            fails.append(f"U2.{pin} is RSVD and must stay unconnected, but is on {net_of[pin]}")
    print(f"  U2 straps: MODE1, MODE2, DECAY, OCPM, VCC levels and RSVD pins checked")

    print("Pin numbers against the footprint pads")
    fp_of = {}
    for ref in gennet.COMPONENTS:
        fpid = gennet.FOOTPRINTS[ref] if hasattr(gennet, "FOOTPRINTS") else None
        if fpid:
            fp_of[ref] = fpid
    if not fp_of:
        fp_of = footprints_from_netfile()
    bad = 0
    for ref, fpid in sorted(fp_of.items()):
        try:
            pads = footprint_pads(fpid)
        except FileNotFoundError:
            fails.append(f"{ref}: footprint {fpid} not in {FP_DIR}")
            bad += 1
            continue
        for num, name in gennet.COMPONENTS[ref][3]:
            if num not in pads:
                fails.append(f"{ref}.{num} {name}: no pad {num} on {fpid}")
                bad += 1
    print(f"  {len(fp_of)} parts, {'all pin numbers have a pad' if not bad else f'{bad} problems'}")

    print("Firmware GPIOs against the netlist")
    src = open(os.path.join(ROOT, "firmware", "src", "main.cpp")).read()
    consts = {}
    for m in re.finditer(r"constexpr int ([^;]+);", src):
        for part in m.group(1).split(","):
            k, v = [s.strip() for s in part.split("=")]
            consts[k] = int(v)
    # firmware constant -> the net it must drive or read
    want = {"CRSF_RX": "CRSF_TO_ESP", "CRSF_TX": "CRSF_FROM_ESP", "IN1": "DRV_IN1",
            "IN2": "DRV_IN2", "IN3": "DRV_IN3", "IN4": "DRV_IN4", "NSLEEP": "NSLEEP",
            "WEAPON": "WEAPON_PWM", "VBAT": "VBAT_DIV", "ARM_SENSE": "ARM_SW",
            "NFAULT": "NFAULT", "LED": "LED_DRV", "IPROPI1": "IPROPI1", "IPROPI2": "IPROPI2"}
    u1 = symbol_pins(*LIB_SYMBOLS["U1"])
    gpio_net = {}
    for net, nodes in gennet.NETS.items():
        for ref, pin in nodes:
            if ref == "U1":
                m = re.fullmatch(r"IO(\d+)", u1[str(pin)][0])
                if m:
                    gpio_net[int(m.group(1))] = net
    for k, net in want.items():
        g = consts.get(k)
        if g is None:
            fails.append(f"firmware has no pin constant {k}")
        elif gpio_net.get(g) != net:
            fails.append(f"firmware {k} = GPIO{g} is on net {gpio_net.get(g)}, expected {net}")
    print(f"  {len(want)} firmware pins checked")

    if fails:
        print("FAIL")
        for f in fails:
            print("  " + f)
        sys.exit(1)
    print("PASS")


def footprints_from_netfile():
    text = open(os.path.join(HERE, "control-board.net")).read()
    out = {}
    for m in re.finditer(r'\(comp \(ref "([^"]+)"\).*?\(footprint "([^"]+)"\)', text, re.S):
        out[m.group(1)] = m.group(2)
    return {r: f for r, f in out.items() if r in gennet.COMPONENTS}


if __name__ == "__main__":
    main()
