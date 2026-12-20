"""Achilles v3 control board, rev B: the single source of truth.

COMPONENTS and NETS below define the circuit; FOOTPRINTS maps each ref to an
official KiCad footprint. Everything else (schematic, netlist, board, BOM)
is generated from this file:

    python3 pcb/generate_netlist.py     # netlist + net table + BOM
    python3 pcb/generate_schematic.py   # schematic + preview
    /usr/bin/python3 pcb/build_board.py # place, autoroute, DRC, gerbers

Rev B changes against rev A (see pcb/README.md for the reasoning):
  * battery current for the weapon ESC no longer crosses the board: the
    harness feeds the ESC directly, the board only carries drive + logic
  * VBAT sense moved from IO21 (no ADC on the ESP32-S3) to IO8 = ADC1_CH7
  * the physical arm switch now gates the weapon signal in hardware
    (74LVC1G08 AND gate) instead of through the MCU
  * AMS1117 replaced by AP2112K-3.3 (stable with ceramic output caps)
  * TPS5430 output uses a low-ESR polymer cap as in the datasheet 5 V
    design; an all-ceramic output needs extra compensation
  * DRV8262 OCPM tied high (auto-retry), VREF from a divider to stay at or
    below the 3.3 V VREF maximum, IPROPI resistors 2.2k (6.4 A limit)
  * motor and battery leads are solder pads (2.54 mm headers are rated
    about 3 A; the motors stall at 4.9 A at 12 V)
  * every connector is side-entry JST-GH at a board edge: the lid sits 5 mm
    above the board, too low for a vertical header with its plug mated
  * power LED straight off 5 V, independent of the MCU; nFAULT to IO13;
    flash header carries EN and IO0
"""
import json, uuid, time, os, csv

HERE = os.path.dirname(os.path.abspath(__file__))


def P(n, name):
    return (str(n), name)


# DRV8262 DDW (HTSSOP-44) pins, dual H-bridge mode: TI SLVSFV5C Table 4-1 and
# Figure 4-3. Pins 32 and 36 are RSVD ("leave unconnected"). check_pins.py
# compares this table with its own transcription of the datasheet.
DRV8262_PINS = [
    P(1, "VCP"), P(2, "VM"), P(3, "PGND12"), P(4, "OUT1"), P(5, "OUT1"), P(6, "OUT1"),
    P(7, "OUT2"), P(8, "OUT2"), P(9, "OUT2"), P(10, "PGND12"), P(11, "VM"), P(12, "VM"),
    P(13, "PGND34"), P(14, "OUT4"), P(15, "OUT4"), P(16, "OUT4"), P(17, "OUT3"),
    P(18, "OUT3"), P(19, "OUT3"), P(20, "PGND34"), P(21, "VM"), P(22, "GND"), P(23, "GND"),
    P(24, "DVDD"), P(25, "VCC"), P(26, "nFAULT"), P(27, "OCPM"), P(28, "MODE1"),
    P(29, "MODE2"), P(30, "IPROPI2"), P(31, "IPROPI1"), P(32, "RSVD"),
    P(33, "VREF2"), P(34, "VREF1"),
    P(35, "TOFF"), P(36, "RSVD"), P(37, "DECAY"), P(38, "IN4"), P(39, "IN3"), P(40, "IN2"), P(41, "IN1"),
    P(42, "nSLEEP"), P(43, "CPL"), P(44, "CPH"), P(45, "PAD"),
]

COMPONENTS = {
    # ref: (value / description, lib, part, pins)
    "J1":  ("Battery in, XT30 pigtail solder pads, 16 AWG", "Connector", "Conn_01x02",
            [P(1, "VBAT+"), P(2, "GND")]),
    "J2":  ("RX: RadioMaster RP2 (CRSF), JST-GH 4", "Connector", "Conn_01x04",
            [P(1, "5V"), P(2, "GND"), P(3, "RX_TX_out"), P(4, "RX_RX_in")]),
    "J3":  ("Weapon ESC signal, JST-GH 2", "Connector", "Conn_01x02",
            [P(1, "WEAPON_SIG"), P(2, "GND")]),
    "J4":  ("Arm switch (SPST to 3V3), JST-GH 2", "Connector", "Conn_01x02",
            [P(1, "3V3"), P(2, "ARM_SW")]),
    "J5":  ("Flash / debug, JST-GH 6", "Connector", "Conn_01x06",
            [P(1, "3V3"), P(2, "GND"), P(3, "TXD0"), P(4, "RXD0"), P(5, "EN"), P(6, "IO0")]),
    "M1":  ("Drive motor left, solder pads 18 AWG", "Connector", "Conn_01x02",
            [P(1, "MOTOR_L1"), P(2, "MOTOR_L2")]),
    "M2":  ("Drive motor right, solder pads 18 AWG", "Connector", "Conn_01x02",
            [P(1, "MOTOR_R1"), P(2, "MOTOR_R2")]),
    "U1":  ("ESP32-S3-WROOM-1-N8", "RF_Module", "ESP32-S3-WROOM-1",
            [P(1, "GND"), P(2, "3V3"), P(3, "EN"), P(4, "IO4_CRSF_RX"),
             P(5, "IO5_CRSF_TX"), P(6, "IO6_IN1"), P(7, "IO7_IN2"),
             P(8, "IO15_NSLEEP"), P(9, "IO16_WEAPON"), P(10, "IO17_IN3"),
             P(11, "IO18_IN4"), P(12, "IO8_VBAT_ADC"), P(13, "IO19_USB_D-"),
             P(14, "IO20_USB_D+"), P(20, "IO12_ARM_SENSE"), P(21, "IO13_NFAULT"),
             P(22, "IO14_LED"), P(27, "IO0_BOOT"), P(36, "RXD0"), P(37, "TXD0"),
             P(17, "IO9_IPROPI1"), P(18, "IO10_IPROPI2"), P(40, "GND"), P(41, "GND_PAD")]),
    "U2":  ("DRV8262DDWR dual H-bridge, dual-bridge PWM mode", "Driver_Motor", "DRV8262",
            DRV8262_PINS),
    "U3":  ("TPS5430DDAR 3 A buck, 5.0 V", "Regulator_Switching", "TPS5430",
            [P(1, "BOOT"), P(4, "VSENSE"), P(5, "ENA"), P(6, "GND"), P(7, "VIN"),
             P(8, "PH"), P(9, "PAD")]),
    "U4":  ("AP2112K-3.3 600 mA LDO", "Regulator_Linear", "AP2112K-3.3",
            [P(1, "VIN"), P(2, "GND"), P(3, "EN"), P(5, "VOUT")]),
    "U5":  ("74LVC1G08 AND: weapon PWM AND arm switch", "74xGxx", "74LVC1G08",
            [P(1, "A"), P(2, "B"), P(3, "GND"), P(4, "Y"), P(5, "VCC")]),
    "D1":  ("SMBJ18CA TVS, battery input", "Device", "D_TVS", [P(1, "A1"), P(2, "A2")]),
    "D2":  ("B340A 40 V 3 A schottky, buck catch diode", "Device", "D", [P(1, "K"), P(2, "A")]),
    "LED1": ("Status LED (green), IO14", "Device", "LED", [P(1, "K"), P(2, "A")]),
    "LED2": ("Power LED (red), on whenever 5 V is up", "Device", "LED", [P(1, "K"), P(2, "A")]),
    "L1":  ("15 uH, >= 1.5 A, 6x6 shielded (TPS5430 5 V design)", "Device", "L",
            [P(1, "1"), P(2, "2")]),
    "C1":  ("10 uF 50 V X7R 1210, VM bulk", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C2":  ("10 uF 50 V X7R 1210, VM bulk", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C3":  ("220 uF 10 V polymer, ESR <= 40 mOhm, 7343 (buck output)", "Device", "CP",
            [P(1, "+"), P(2, "-")]),
    "C4":  ("10 uF 50 V X7R 1210, buck input", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C5":  ("10 uF 10 V, 3V3 out", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C6":  ("1 uF, EN RC delay", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C7":  ("0.01 uF boot cap (datasheet value)", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C8":  ("0.1 uF, ESP32 3V3 decoupling", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C9":  ("1 uF 25 V, VCP to VM", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C10": ("0.1 uF 50 V, CPH to CPL", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C11": ("1 uF, DVDD", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C12": ("0.1 uF, VBAT ADC filter", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C13": ("0.01 uF 50 V X7R, VM bypass (SLVSFV5C)", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C14": ("0.01 uF 50 V X7R, VM bypass (SLVSFV5C)", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C15": ("1 uF, LDO in", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C16": ("0.1 uF, 74LVC1G08 decoupling", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C17": ("0.1 uF, VREF", "Device", "C", [P(1, "1"), P(2, "2")]),
    "C18": ("22 uF 10 V 1206, ESP32 bulk", "Device", "C", [P(1, "1"), P(2, "2")]),
    "R2":  ("10.0k 1 %, FB top", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R3":  ("3.24k 1 %, FB bottom (Vout 4.99 V)", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R7":  ("56k 1 %, VBAT divider top", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R8":  ("10k 1 %, VBAT divider bottom", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R9":  ("10k, arm switch pull-down", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R10": ("330R, status LED", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R11": ("10k, EN pull-up", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R12": ("10k, nSLEEP pull-down (safety)", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R13": ("10k, IN1 pull-down (safety)", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R14": ("10k, IN2 pull-down (safety)", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R15": ("10k, IN3 pull-down (safety)", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R16": ("10k, IN4 pull-down (safety)", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R17": ("10k, weapon signal pull-down (safety)", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R18": ("10k, nFAULT pull-up", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R19": ("2.2k 1 %, IPROPI1", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R20": ("2.2k 1 %, IPROPI2", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R21": ("100R, weapon signal series", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R22": ("10k, weapon PWM pull-down at the gate input", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R23": ("1k, power LED", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R24": ("10k 1 %, VREF top", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R25": ("100k 1 %, VREF bottom (VREF 3.0 V)", "Device", "R", [P(1, "1"), P(2, "2")]),
    "R26": ("10k, IO0 pull-up", "Device", "R", [P(1, "1"), P(2, "2")]),
}

NETS = {
    "VBAT":   [("J1", 1), ("D1", 1), ("C1", 1), ("C2", 1), ("C13", 1), ("C14", 1), ("C4", 1),
               ("U2", 2), ("U2", 11), ("U2", 12), ("U2", 21), ("U3", 7), ("R7", 1), ("C9", 2)],
    "GND":    [("J1", 2), ("D1", 2), ("C1", 2), ("C2", 2), ("C13", 2), ("C14", 2), ("C4", 2),
               ("U2", 3), ("U2", 10), ("U2", 13), ("U2", 20), ("U2", 22), ("U2", 23), ("U2", 45),
               ("U2", 28), ("U2", 37),
               ("U3", 6), ("U3", 9), ("D2", 2), ("R3", 2), ("C3", 2),
               ("U4", 2), ("C5", 2), ("C15", 2), ("C18", 2),
               ("U1", 1), ("U1", 40), ("U1", 41), ("C6", 2), ("C8", 2),
               ("U5", 3), ("C16", 2), ("C11", 2), ("C12", 2), ("C17", 2),
               ("J2", 2), ("J3", 2), ("J5", 2),
               ("R8", 2), ("R9", 2), ("R12", 2), ("R13", 2), ("R14", 2), ("R15", 2),
               ("R16", 2), ("R17", 2), ("R19", 2), ("R20", 2), ("R22", 2), ("R25", 2),
               ("LED1", 1), ("LED2", 1)],
    "5V":     [("L1", 2), ("C3", 1), ("R2", 2), ("U4", 1), ("U4", 3), ("C15", 1),
               ("J2", 1), ("R23", 1)],
    "3V3":    [("U4", 5), ("C5", 1), ("C18", 1), ("C8", 1), ("U1", 2), ("J5", 1), ("J4", 1),
               ("R11", 1), ("R18", 2), ("R24", 1), ("R26", 1), ("U5", 5), ("C16", 1)],
    "SW":     [("U3", 8), ("L1", 1), ("C7", 2), ("D2", 1)],
    "BOOT":   [("U3", 1), ("C7", 1)],
    "FB":     [("U3", 4), ("R2", 1), ("R3", 1)],
    "EN":     [("U1", 3), ("R11", 2), ("C6", 1), ("J5", 5)],
    "IO0":    [("U1", 27), ("R26", 2), ("J5", 6)],
    "UART_TX": [("U1", 37), ("J5", 3)],
    "UART_RX": [("U1", 36), ("J5", 4)],
    "CRSF_TO_ESP":   [("J2", 3), ("U1", 4)],
    "CRSF_FROM_ESP": [("J2", 4), ("U1", 5)],
    "DRV_IN1": [("U1", 6), ("U2", 41), ("R13", 1)],
    "DRV_IN2": [("U1", 7), ("U2", 40), ("R14", 1)],
    "DRV_IN3": [("U1", 10), ("U2", 39), ("R15", 1)],
    "DRV_IN4": [("U1", 11), ("U2", 38), ("R16", 1)],
    "NSLEEP":  [("U1", 8), ("U2", 42), ("R12", 1)],
    "NFAULT":  [("U2", 26), ("R18", 1), ("U1", 21)],
    "WEAPON_PWM": [("U1", 9), ("U5", 1), ("R22", 1)],
    "ARM_SW":  [("J4", 2), ("R9", 1), ("U5", 2), ("U1", 20)],
    "WEAPON_GATED": [("U5", 4), ("R21", 1)],
    "WEAPON_SIG": [("R21", 2), ("J3", 1), ("R17", 1)],
    "LED_DRV": [("U1", 22), ("R10", 1)],
    "LED_A":   [("R10", 2), ("LED1", 2)],
    "PWR_LED_A": [("R23", 2), ("LED2", 2)],
    "VBAT_DIV": [("U1", 12), ("R7", 2), ("R8", 1), ("C12", 1)],
    "MOTOR_L1": [("U2", 4), ("U2", 5), ("U2", 6), ("M1", 1)],
    "MOTOR_L2": [("U2", 7), ("U2", 8), ("U2", 9), ("M1", 2)],
    "MOTOR_R1": [("U2", 17), ("U2", 18), ("U2", 19), ("M2", 1)],
    "MOTOR_R2": [("U2", 14), ("U2", 15), ("U2", 16), ("M2", 2)],
    "DVDD":    [("U2", 24), ("U2", 25), ("U2", 29), ("U2", 35), ("U2", 27), ("C11", 1)],
    "VREF":    [("U2", 33), ("U2", 34), ("R24", 2), ("R25", 1), ("C17", 1)],
    "VCP":     [("U2", 1), ("C9", 1)],
    "CPH":     [("U2", 44), ("C10", 1)],
    "CPL":     [("U2", 43), ("C10", 2)],
    "IPROPI1": [("U2", 31), ("U1", 17), ("R19", 1)],
    "IPROPI2": [("U2", 30), ("U1", 18), ("R20", 1)],
}

# pins intentionally left open
NC = {("U1", "13"), ("U1", "14"), ("U2", "32"), ("U2", "36"), ("U3", "5")}

# ---- validation: every pin in exactly one net or in NC ----
used = {}
for net, nodes in NETS.items():
    for ref, pin in nodes:
        key = (ref, str(pin))
        assert ref in COMPONENTS, f"{ref} not a component"
        assert key not in used, f"{key} in {net} and {used.get(key)}"
        used[key] = net
for ref, (_, _, _, pins) in COMPONENTS.items():
    nums = [n for n, _ in pins]
    for k in used:
        if k[0] == ref:
            assert k[1] in nums, f"{k} not a pin of {ref}"
missing = []
for ref, (_, _, _, pins) in COMPONENTS.items():
    for num, name in pins:
        if (ref, num) not in used and (ref, num) not in NC:
            missing.append(f"{ref}.{num} ({name})")
assert not missing, "unconnected pins: " + ", ".join(missing)
for net, nodes in NETS.items():
    assert len(nodes) >= 2, f"net {net} has one node"

WIRE_IN = "Connector_Wire:SolderWire-1sqmm_1x02_P5.4mm_D1.4mm_OD2.7mm"
WIRE_MOT = "Connector_Wire:SolderWire-0.75sqmm_1x02_P4.8mm_D1.25mm_OD2.3mm"
GH = "Connector_JST:JST_GH_SM0{n}B-GHS-TB_1x0{n}-1MP_P1.25mm_Horizontal"
FOOTPRINTS = {
    "U1": "RF_Module:ESP32-S3-WROOM-1",
    "U2": "Package_SO:HTSSOP-44-1EP_6.1x14mm_P0.635mm_EP5.2x14mm_Mask4.31x8.26mm_ThermalVias",
    "U3": "Package_SO:Texas_HSOP-8-1EP_3.9x4.9mm_P1.27mm_ThermalVias",
    "U4": "Package_TO_SOT_SMD:SOT-23-5",
    "U5": "Package_TO_SOT_SMD:SOT-23-5",
    "J1": WIRE_IN, "M1": WIRE_MOT, "M2": WIRE_MOT,
    "J2": GH.format(n=4), "J3": GH.format(n=2), "J4": GH.format(n=2), "J5": GH.format(n=6),
    "D1": "Diode_SMD:D_SMB", "D2": "Diode_SMD:D_SMA",
    "LED1": "LED_SMD:LED_0603_1608Metric", "LED2": "LED_SMD:LED_0603_1608Metric",
    "L1": "Inductor_SMD:L_Bourns_SRN6045TA",
    "C1": "Capacitor_SMD:C_1210_3225Metric", "C2": "Capacitor_SMD:C_1210_3225Metric",
    "C4": "Capacitor_SMD:C_1210_3225Metric",
    "C3": "Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D",
    "C5": "Capacitor_SMD:C_0805_2012Metric", "C18": "Capacitor_SMD:C_1206_3216Metric",
}
for _ref in COMPONENTS:
    if _ref.startswith("R"):
        FOOTPRINTS.setdefault(_ref, "Resistor_SMD:R_0603_1608Metric")
    if _ref.startswith("C"):
        FOOTPRINTS.setdefault(_ref, "Capacitor_SMD:C_0603_1608Metric")
assert set(FOOTPRINTS) == set(COMPONENTS), set(COMPONENTS) ^ set(FOOTPRINTS)

# JLCPCB / LCSC sourcing. Basic-library passives are generic; anything with a
# part number below was checked as a real orderable part, but stock and price
# move: confirm on the LCSC page when ordering.
MPN = {
    "U1": "ESP32-S3-WROOM-1-N8 (LCSC C2913198)",
    "U2": "DRV8262DDWR (LCSC C22427252, extended)",
    "U3": "TPS5430DDAR (LCSC C9864)",
    "U4": "AP2112K-3.3TRG1",
    "U5": "SN74LVC1G08DBVR",
    "D1": "SMBJ18CA",
    "D2": "B340A (SMA)",
    "L1": "Bourns SRN6045TA-150M",
    "C3": "220 uF 10 V polymer tantalum, D case 7343-31, ESR <= 40 mOhm",
    "J2": "JST SM04B-GHS-TB", "J3": "JST SM02B-GHS-TB", "J4": "JST SM02B-GHS-TB",
    "J5": "JST SM06B-GHS-TB",
}
print(f"validation ok: {len(used)} pin connections, {len(NETS)} nets, "
      f"{len(COMPONENTS)} parts, every pin connected or marked NC")


def pin_type(ref, name):
    if name in ("GND", "GND_PAD", "PAD", "PGND12", "PGND34"):
        return "power_in"
    if ref.startswith("U") and name in ("3V3", "VM", "VIN", "VCC", "V+"):
        return "power_in"
    return "passive"


if __name__ == "__main__":
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    out = ['(export (version "E")', '  (design', '    (source "control-board.kicad_sch")',
           f'    (date "{stamp}")', '    (tool "pcb/generate_netlist.py"))', '  (components']
    for ref, (value, lib, part, pins) in COMPONENTS.items():
        out.append(f'    (comp (ref "{ref}")')
        out.append(f'      (value "{value}")')
        out.append(f'      (footprint "{FOOTPRINTS[ref]}")')
        out.append(f'      (libsource (lib "{lib}") (part "{part}") (description "{value}"))')
        out.append('      (sheetpath (names "/") (tstamps "/"))')
        out.append(f'      (tstamps "{uuid.uuid5(uuid.NAMESPACE_URL, "achilles/" + ref)}"))')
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
    open(os.path.join(HERE, "control-board.net"), "w").write("\n".join(out) + "\n")
    print("wrote pcb/control-board.net")

    lines = ["# Net table · Achilles control board rev B", "",
             "Generated by pcb/generate_netlist.py. Do not edit by hand.", "",
             "| Net | Nodes |", "| --- | --- |"]
    for net, nodes in NETS.items():
        parts = []
        for ref, pin in nodes:
            pname = dict(COMPONENTS[ref][3]).get(str(pin), "")
            parts.append(f"{ref}.{pin}" + (f" {pname}" if pname and pname != str(pin) else ""))
        lines.append(f"| {net} | {', '.join(parts)} |")
    lines += ["", "Not connected: " + ", ".join(f"{r}.{p}" for r, p in sorted(NC)), ""]
    open(os.path.join(HERE, "net_table.md"), "w").write("\n".join(lines))
    print("wrote pcb/net_table.md")

    # BOM grouped by value + footprint
    groups = {}
    for ref, (value, _, _, _) in COMPONENTS.items():
        key = (value.split(",")[0] if ref[0] in "RC" else value, FOOTPRINTS[ref], MPN.get(ref, ""))
        groups.setdefault(key, []).append(ref)
    with open(os.path.join(HERE, "bom.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "Qty", "Part / LCSC"])
        for (val, fp, mpn), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(refs), fp.split(":")[1], len(refs), mpn])
    print("wrote pcb/bom.csv")
