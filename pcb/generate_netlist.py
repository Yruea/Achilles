"""Generate the KiCad scaffold for the Achilles v3 control board.

Single source of truth: COMPONENTS and NETS below. Emits:
  pcb/control-board.net        KiCad netlist (import via Pcbnew > File > Import Netlist)
  pcb/control-board.kicad_pro  minimal KiCad 8 project
  pcb/control-board.kicad_sch  valid empty schematic (draw symbols into it)
Pin numbers verified against the Espressif and TI datasheets (Dec 17);
remaining config-pin settings are noted in pcb/README.md.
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
            [P(1, "GND"), P(2, "3V3"), P(3, "EN"), P(4, "IO4_CRSF_RX"),
             P(5, "IO5_CRSF_TX"), P(6, "IO6_IN1A"), P(7, "IO7_IN2A"),
             P(8, "IO15_NSLEEP"), P(9, "IO16_WEAPON_RAW"), P(10, "IO17_IN1B"),
             P(11, "IO18_IN2B"), P(13, "USB_D-"), P(14, "USB_D+"),
             P(20, "IO12_ARM_SW"), P(21, "IO13_ARM_EN"), P(22, "IO14_LED"),
             P(23, "IO21_VBAT_ADC"), P(27, "IO0"), P(38, "IO2_IPROPI2"), P(39, "IO1_IPROPI1"),
             P(36, "RXD0"), P(37, "TXD0"),
             P(40, "GND"), P(41, "GND")]),
    "U2":  ("DRV8262 dual H-bridge, DDW HTSSOP-44, dual-H-bridge mode", "Driver_Motor", "DRV8262",
            [P(1, "VCP"), P(2, "VM"), P(3, "PGND12"), P(4, "OUT1"), P(7, "OUT2"),
             P(13, "PGND34"), P(14, "OUT4"), P(17, "OUT3"), P(22, "GND"),
             P(23, "GND"), P(24, "DVDD"), P(25, "VCC"), P(26, "nFAULT"),
             P(27, "OCPM"), P(28, "MODE1"), P(29, "MODE2"), P(30, "IPROPI2"), P(31, "IPROPI1"),
             P(33, "VREF2"), P(34, "VREF1"), P(35, "TOFF"), P(37, "DECAY"),
             P(38, "IN4"), P(39, "IN3"), P(40, "IN2"), P(41, "IN1"),
             P(42, "nSLEEP"), P(43, "CPL"), P(44, "CPH")]),
    "U3":  ("TPS5430 3A buck, DDA SOIC-8, set for 5V", "Regulator_Switching", "TPS5430",
            [P(1, "BOOT"), P(4, "VSENSE"), P(5, "ENA"), P(6, "GND"),
             P(7, "VIN"), P(8, "PH")]),
    "U4":  ("AMS1117-3.3 LDO for ESP32, SOT-223 (tab pin 4 = VOUT)", "Regulator_Linear", "AMS1117-3.3",
            [P(1, "GND"), P(2, "VOUT"), P(3, "VIN")]),
    "U5":  ("TS5A3160 analog switch, weapon signal gate, SOT-23-6", "Analog_Switch", "TS5A3160",
            [P(1, "NO"), P(2, "GND"), P(4, "COM"), P(5, "V+"), P(6, "IN")]),
    "D1":  ("SMBJ18CA TVS at battery input", "Device", "D_TVS",
            [P(1, "K"), P(2, "A")]),
    "D2":  ("B340A-class schottky catch diode, PH to GND", "Device", "D",
            [P(1, "A"), P(2, "K")]),
    "LED1": ("Status LED", "Device", "LED",
            [P(1, "K"), P(2, "A")]),
    "L1":  ("15uH buck inductor (datasheet 5V design, KIND 0.2)", "Device", "L",
            [P(1, "1"), P(2, "2")]),
    "C1":  ("100uF 25V", "Device", "CP", [P(1, "+"), P(2, "-")]),
    "C2":  ("10uF", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C3":  ("22uF", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C4":  ("10uF", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C5":  ("10uF", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C6":  ("1uF", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C7":  ("0.01uF boot cap (datasheet: must be 0.01uF)", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C8":  ("0.1uF ESP32 decoupling", "Device", "C", [P(1, "1"), P(2, "2")]),
    "R2":  ("10.0k FB top (datasheet 5V example)", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R3":  ("3.24k FB bottom (datasheet 5V example)", "Device", "R", [P(1, "1"), P(2, "2")]),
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
    "J5":  ("UART/flash header, Conn_04", "Connector", "Conn_01x04",
            [P(1, "3V3"), P(2, "GND"), P(3, "UART_TX"), P(4, "UART_RX")]),
    "C9":  ("1uF 16V, VCP to VM", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C10": ("0.1uF VM-rated, CPH to CPL", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C11": ("1uF, DVDD bypass", "Device", "C", [P(1, "1"), P(2, "2")]),
    "R18": ("10k nFAULT pull-up", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R19": ("2.4k IPROPI1 sense resistor", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R20": ("2.4k IPROPI2 sense resistor", "Device", "R", [P(1, "1"), P(2, "2")]),
}

NETS = {
    "VBAT":        [("J1", 1), ("D1", 1), ("C1", 1), ("C2", 1), ("U2", 2), ("U3", 7), ("J4", 1), ("R7", 1), ("C9", 2)],
    "GND":         [("J1", 2), ("D1", 2), ("C1", 2), ("C2", 2), ("U2", 22), ("U2", 23), ("U2", 3), ("U2", 13), ("U3", 6), ("U4", 1), ("C3", 2), ("C4", 2), ("C5", 2), ("C6", 2), ("C8", 2), ("C11", 2), ("U1", 1), ("U1", 40), ("U1", 41), ("J2", 2), ("J3", 2), ("J4", 2), ("J5", 2), ("SW1", 2), ("U5", 2), ("R3", 2), ("R8", 2), ("R9", 2), ("R12", 2), ("R13", 2), ("R14", 2), ("R15", 2), ("R16", 2), ("R17", 2), ("R20", 2), ("LED1", 1), ("U2", 28), ("U2", 27), ("U2", 37), ("R19", 2), ("D2", 1)],
    "3V3":         [("U4", 2), ("C5", 1), ("C8", 1), ("U1", 2), ("J5", 1), ("R11", 1), ("R18", 2), ("U2", 34), ("U2", 33)],
    "5V":          [("L1", 2), ("C3", 1), ("C4", 1), ("U4", 3), ("U5", 5), ("J2", 1), ("R2", 2)],
    "SW":          [("U3", 8), ("L1", 1), ("C7", 2), ("D2", 2)],
    "BOOT":        [("U3", 1), ("C7", 1)],
    "FB":          [("U3", 4), ("R2", 1), ("R3", 1)],
    "EN":          [("U1", 3), ("R11", 2), ("C6", 1)],
    "CRSF_TO_ESP": [("J2", 3), ("U1", 4)],
    "CRSF_FROM_ESP": [("J2", 4), ("U1", 5)],
    "DRVA1":       [("U1", 6), ("U2", 41), ("R13", 1)],
    "DRVA2":       [("U1", 7), ("U2", 40), ("R14", 1)],
    "DRVB1":       [("U1", 10), ("U2", 39), ("R15", 1)],
    "DRVB2":       [("U1", 11), ("U2", 38), ("R16", 1)],
    "NSLEEP":      [("U1", 8), ("U2", 42), ("R12", 1)],
    "WEAPON_RAW":  [("U1", 9), ("U5", 1)],
    "WEAPON_SIG":  [("U5", 4), ("J3", 1), ("R17", 1)],
    "ARM_EN":      [("U1", 21), ("U5", 6)],
    "ARM_SW":      [("U1", 20), ("SW1", 1), ("R9", 1)],
    "LED_DRV":     [("U1", 22), ("R10", 1)],
    "LED_A":       [("R10", 2), ("LED1", 2)],
    "VBAT_DIV":    [("U1", 23), ("R7", 2), ("R8", 1)],
    "MOTOR_L1":    [("U2", 4), ("M1", 1)],
    "MOTOR_L2":    [("U2", 7), ("M1", 2)],
    "MOTOR_R1":    [("U2", 17), ("M2", 1)],
    "MOTOR_R2":    [("U2", 14), ("M2", 2)],
    "DVDD":        [("U2", 24), ("U2", 25), ("U2", 29), ("U2", 35), ("C11", 1)],
    "VCP":         [("U2", 1), ("C9", 1)],
    "CPH":         [("U2", 44), ("C10", 1)],
    "CPL":         [("U2", 43), ("C10", 2)],
    "nFAULT":      [("U2", 26), ("R18", 1)],
    "IPROPI1":     [("U2", 31), ("U1", 39), ("R19", 1)],
    "IPROPI2":     [("U2", 30), ("U1", 38), ("R20", 1)],
    "UART_TX":     [("U1", 37), ("J5", 3)],
    "UART_RX":     [("U1", 36), ("J5", 4)],
}

# ---- validation: every non-NC pin in exactly one net ----
used = {}
for net, nodes in NETS.items():
    for ref, pin in nodes:
        key = (ref, str(pin))
        assert key not in used, f"{key} in {net} and {used.get(key)}"
        used[key] = net
NC = {("J2", "5"), ("J2", "6"), ("U1", "27"), ("U1", "13"), ("U1", "14")}

# KiCad footprint assignment (verified names in the official KiCad footprint
# libraries, probed from the KiCad GitLab repo, Dec 17).
HEADER2 = "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical"
FOOTPRINTS = {
    "U1": "RF_Module:ESP32-S3-WROOM-1",
    "U2": "Package_SO:HTSSOP-44-1EP_6.1x14mm_P0.635mm_EP5.2x14mm_Mask4.31x8.26mm",
    "U3": "Package_SO:Texas_HSOP-8-1EP_3.9x4.9mm_P1.27mm",
    "U4": "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
    "U5": "Package_TO_SOT_SMD:SOT-23-6",
    "J1": "Connector_AMASS:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal",
    "J2": "Connector_JST:JST_GH_BM06B-GHS-TBT_1x06-1MP_P1.25mm_Vertical",
    "J3": HEADER2, "J4": HEADER2, "SW1": HEADER2, "M1": HEADER2, "M2": HEADER2,
    "J5": "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
    "D1": "Diode_SMD:D_SMB",
    "D2": "Diode_SMD:D_SMB",
    "LED1": "LED_SMD:LED_0603_1608Metric",
    "L1": "Inductor_SMD:L_Bourns_SRN6045TA",
    "C1": "Capacitor_SMD:CP_Elec_6.3x7.7",
    "C2": "Capacitor_SMD:C_1206_3216Metric",
    "C3": "Capacitor_SMD:C_1206_3216Metric",
    "C4": "Capacitor_SMD:C_0805_2012Metric",
    "C5": "Capacitor_SMD:C_0805_2012Metric",
    "C6": "Capacitor_SMD:C_0603_1608Metric",
    "C7": "Capacitor_SMD:C_0603_1608Metric",
    "C8": "Capacitor_SMD:C_0603_1608Metric",
    "C9": "Capacitor_SMD:C_0603_1608Metric",
    "C10": "Capacitor_SMD:C_0603_1608Metric",
    "C11": "Capacitor_SMD:C_0603_1608Metric",
}
for _ref in COMPONENTS:
    if _ref.startswith("R"):
        FOOTPRINTS.setdefault(_ref, "Resistor_SMD:R_0603_1608Metric")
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