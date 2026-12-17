"""Generate the KiCad scaffold for the Achilles v3 control board.

Single source of truth: COMPONENTS and NETS below. Emits:
  pcb/control-board.net        KiCad netlist (import via Pcbnew > File > Import Netlist)
  pcb/control-board.kicad_pro  minimal KiCad 8 project
  pcb/control-board.kicad_sch  valid empty schematic (draw symbols into it)
Pin numbers are scaffold placeholders; finalize against datasheets when drawing.
"""
import json, uuid, time

def P(n, name):
    return (str(n), name)

COMPONENTS = {
    "J1":  ("XT30 battery input", "Connector", "Conn_01x02",
            [P(1, "VBAT+"), P(2, "GND")]),
    "J2":  ("JST-GH 6-pin, ExpressLRS RX (CRSF)", "Connector", "Conn_01x06",
            [P(1, "5V"), P(2, "GND"), P(3, "RX_TX_out"), P(4, "RX_RX_in"), P(5, "NC"), P(6, "NC")]),
    "J3":  ("Weapon ESC signal, Conn_02", "Connector", "Conn_01x02",
            [P(1, "WEAPON_SIG"), P(2, "GND")]),
    "J4":  ("Weapon ESC power pads, Conn_02 (8mm pours)", "Connector", "Conn_01x02",
            [P(1, "VBAT+"), P(2, "GND")]),
    "SW1": ("Arm switch, external toggle", "Connector", "Conn_01x02",
            [P(1, "ARM_SW"), P(2, "GND")]),
    "M1":  ("Drive motor left, Conn_02", "Connector", "Conn_01x02",
            [P(1, "MOTOR_L1"), P(2, "MOTOR_L2")]),
    "M2":  ("Drive motor right, Conn_02", "Connector", "Conn_01x02",
            [P(1, "MOTOR_R1"), P(2, "MOTOR_R2")]),
    "U1":  ("ESP32-S3-WROOM-1", "RF_Module", "ESP32-S3-WROOM-1",
            [P(1, "3V3"), P(2, "GND"), P(3, "EN"), P(4, "IO0"),
             P(5, "IO4_CRSF_RX"), P(6, "IO5_CRSF_TX"), P(7, "IO6_IN1A"),
             P(8, "IO7_IN2A"), P(9, "IO13_ARM_EN"), P(10, "IO15_NSLEEP"),
             P(11, "IO16_WEAPON_RAW"), P(12, "IO17_IN1B"), P(13, "IO18_IN2B"),
             P(14, "IO19_ARM_SW"), P(15, "IO20_LED"), P(16, "IO21_VBAT_ADC")]),
    "U2":  ("DRV8262 dual H-bridge (5A+ class)", "Driver_Motor", "DRV8262",
            [P(1, "VM"), P(2, "GND"), P(3, "VCC"), P(4, "nSLEEP"),
             P(5, "IN1A"), P(6, "IN2A"), P(7, "ENA"), P(8, "OUT1A"),
             P(9, "OUT2A"), P(10, "IN1B"), P(11, "IN2B"), P(12, "ENB"),
             P(13, "OUT1B"), P(14, "OUT2B"), P(15, "IPROPI")]),
    "U3":  ("TPS5430 3A buck, set for 5V", "Regulator_Switching", "TPS5430",
            [P(1, "BOOT"), P(2, "VIN"), P(3, "EN"), P(4, "GND"), P(5, "SW"), P(6, "VSENSE")]),
    "U4":  ("AMS1117-3.3 LDO for ESP32", "Regulator_Linear", "AMS1117-3.3",
            [P(1, "VIN"), P(2, "GND"), P(3, "VOUT")]),
    "U5":  ("TS5A3160 analog switch, weapon signal gate", "Analog_Switch", "TS5A3160",
            [P(1, "IN"), P(2, "COM"), P(3, "NO")]),
    "D1":  ("SMBJ18CA TVS at battery input", "Device", "D_TVS",
            [P(1, "K"), P(2, "A")]),
    "LED1": ("Status LED", "Device", "LED",
            [P(1, "K"), P(2, "A")]),
    "L1":  ("6.8uH buck inductor", "Device", "L",
            [P(1, "1"), P(2, "2")]),
    "C1":  ("100uF 25V", "Device", "CP", [P(1, "+"), P(2, "-")]),
    "C2":  ("10uF", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C3":  ("22uF", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C4":  ("10uF", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C5":  ("10uF", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C6":  ("1uF", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C7":  ("0.1uF boot cap", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C8":  ("0.1uF ESP32 decoupling", "Device", "C", [P(1, "1"), P(2, "2")]),
    "R2":  ("30k FB top (approx, finalize per datasheet)", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R3":  ("10k FB bottom (approx, finalize per datasheet)", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R7":  ("47k VBAT divider top", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R8":  ("10k VBAT divider bottom", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R9":  ("10k arm-switch pull-down", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R10": ("330R LED", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R11": ("10k EN pull-up", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R12": ("10k pull-down, safety layer", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R13": ("10k pull-down, safety layer", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R14": ("10k pull-down, safety layer", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R15": ("10k pull-down, safety layer", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R16": ("10k pull-down, safety layer", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R17": ("10k pull-down, safety layer", "Device", "R", [P(1, "1"), P(2, "2")]),
}

NETS = {
    "VBAT":        [("J1", 1), ("D1", 1), ("C1", 1), ("C2", 1), ("U2", 1), ("U3", 2), ("U3", 3), ("J4", 1), ("R7", 1)],
    "GND":         [("J1", 2), ("D1", 2), ("C1", 2), ("C2", 2), ("U2", 2), ("U3", 4), ("U4", 2),
                    ("C3", 2), ("C4", 2), ("C5", 2), ("C6", 2), ("C8", 2), ("U1", 2), ("J2", 2),
                    ("J3", 2), ("J4", 2), ("SW1", 2), ("R3", 2), ("R8", 2), ("R9", 2), ("LED1", 1), ("R12", 2), ("R13", 2), ("R14", 2), ("R15", 2), ("R16", 2), ("R17", 2)],
    "3V3":         [("U4", 3), ("C5", 1), ("C8", 1), ("U1", 1), ("R11", 1), ("U2", 7), ("U2", 12), ("U2", 3)],
    "5V":          [("L1", 2), ("C3", 1), ("C4", 1), ("U4", 1), ("J2", 1), ("R2", 2)],
    "SW":          [("U3", 5), ("L1", 1), ("C7", 2)],
    "BOOT":        [("U3", 1), ("C7", 1)],
    "FB":          [("U3", 6), ("R2", 1), ("R3", 1)],
    "EN":          [("U1", 3), ("R11", 2), ("C6", 1)],
    "CRSF_TO_ESP": [("J2", 3), ("U1", 6)],
    "CRSF_FROM_ESP": [("J2", 4), ("U1", 5)],
    "DRVA1":       [("U1", 7), ("U2", 5), ("R13", 1)],
    "DRVA2":       [("U1", 8), ("U2", 6), ("R14", 1)],
    "DRVB1":       [("U1", 12), ("U2", 10), ("R15", 1)],
    "DRVB2":       [("U1", 13), ("U2", 11), ("R16", 1)],
    "NSLEEP":      [("U1", 10), ("U2", 4), ("R12", 1)],
    "WEAPON_RAW":  [("U1", 11), ("U5", 3)],
    "WEAPON_SIG":  [("U5", 2), ("J3", 1), ("R17", 1)],
    "ARM_EN":      [("U1", 9), ("U5", 1)],
    "ARM_SW":      [("SW1", 1), ("R9", 1), ("U1", 14)],
    "LED_DRV":     [("U1", 15), ("R10", 1)],
    "LED_A":       [("R10", 2), ("LED1", 2)],
    "VBAT_DIV":    [("R7", 2), ("R8", 1), ("U1", 16)],
    "MOTOR_L1":    [("U2", 8), ("M1", 1)],
    "MOTOR_L2":    [("U2", 9), ("M1", 2)],
    "MOTOR_R1":    [("U2", 13), ("M2", 1)],
    "MOTOR_R2":    [("U2", 14), ("M2", 2)],
}

# ---- validation: every non-NC pin in exactly one net ----
used = {}
for net, nodes in NETS.items():
    for ref, pin in nodes:
        key = (ref, str(pin))
        assert key not in used, f"{key} in {net} and {used.get(key)}"
        used[key] = net
NC = {("J2", "5"), ("J2", "6"), ("U2", 15)}
for ref, (_, _, _, pins) in COMPONENTS.items():
    for num, name in pins:
        if (ref, num) not in used and (ref, num) not in NC:
            print(f"WARN: {ref} pin {num} ({name}) unused")
print(f"validation ok: {len(used)} pin connections, {len(NETS)} nets")

# ---- emit KiCad netlist ----
if __name__ == "__main__":

    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    out = []
    out.append('(export (version "E")')
    out.append('  (design')
    out.append(f'    (source "control-board.kicad_sch")')
    out.append(f'    (date "{stamp}")')
    out.append('    (tool "Fo scaffold generator for Achilles v3"))')
    out.append('  (components')
    for ref, (value, lib, part, pins) in COMPONENTS.items():
        out.append(f'    (comp (ref "{ref}")')
        out.append(f'      (value "{value}")')
        out.append(f'      (libsource (lib "{lib}") (part "{part}") (description "{value}"))')
        out.append(f'      (sheetpath (names "/") (tstamps "/"))')
        out.append(f'      (tstamps "{uuid.uuid4().hex[:8]}-{uuid.uuid4().hex[:4]}-{uuid.uuid4().hex[:4]}-{uuid.uuid4().hex[:4]}-{uuid.uuid4().hex[:12]}"))')
    out.append('  )')
    out.append('  (libparts')
    seen = set()
    for ref, (value, lib, part, pins) in COMPONENTS.items():
        if (lib, part) in seen:
            continue
        seen.add((lib, part))
        out.append(f'    (libpart (lib "{lib}") (part "{part}") (description "{value}")')
        out.append('      (pins')
        for num, name in pins:
            ptype = "power_in" if name in ("GND", "VBAT+", "3V3") else "passive"
            out.append(f'        (pin (num "{num}") (name "{name}") (type "{ptype}"))')
        out.append('      ))')
    out.append('  )')
    out.append('  (nets')
    for i, (net, nodes) in enumerate(NETS.items(), start=1):
        out.append(f'    (net (code "{i}") (name "{net}")')
        for ref, pin in nodes:
            pname = dict(COMPONENTS[ref][3]).get(str(pin), "")
            out.append(f'      (node (ref "{ref}") (pin "{pin}") (pinfunction "{pname}"))')
        out.append('    )')
    out.append('  )')
    out.append(')')
    open("pcb/control-board.net", "w").write("\n".join(out) + "\n")
    print("wrote pcb/control-board.net")

    # ---- minimal KiCad 8 project + empty schematic ----
    sch_uuid = str(uuid.uuid4())
    pro = {
        "meta": {"filename": "control-board.kicad_pro", "version": 1},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "boards": [], "cvpcb": {"equivalence_files": []},
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "sheets": [], "text_variables": {},
    }
    json.dump(pro, open("pcb/control-board.kicad_pro", "w"), indent=2)
    open("pcb/control-board.kicad_sch", "w").write(
        f'(kicad_sch (version 20231120) (generator "eeschema") (generator_version "8.0")\n'
        f'  (uuid "{sch_uuid}")\n  (paper "A4")\n  (lib_symbols)\n'
        f'  (sheet_instances (path "/" (page "1")))\n)\n')
    print("wrote pcb/control-board.kicad_pro, pcb/control-board.kicad_sch")

    # ---- human-readable net table for the README ----
    lines = ["| Net | Nodes |", "| --- | --- |"]
    for net, nodes in NETS.items():
        parts = []
        for ref, pin in nodes:
            pname = dict(COMPONENTS[ref][3]).get(str(pin), "")
            parts.append(f"{ref}.{pname}" if pname else f"{ref}.{pin}")
        lines.append(f"| {net} | {', '.join(parts)} |")
    open("pcb/net_table.md", "w").write("\n".join(lines) + "\n")
    print("wrote pcb/net_table.md")