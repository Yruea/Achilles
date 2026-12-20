# Footprints and sourcing · Achilles control board rev B

Every footprint comes from the official KiCad 7 libraries, loaded by name by
`pcb/build_board.py`; the board carries no private copies. The full line list
with designators is [bom.csv](bom.csv); the pick-and-place file is
[fab/cpl.csv](fab/cpl.csv). LCSC numbers are search snapshots: re-check
stock and price on the part page at order time.

| Ref | Part | Footprint (KiCad) | Sourcing |
| --- | --- | --- | --- |
| U1 | ESP32-S3-WROOM-1-N8 | RF_Module:ESP32-S3-WROOM-1 | LCSC C2913198 |
| U2 | DRV8262DDWR | Package_SO:HTSSOP-44-1EP_6.1x14mm_P0.635mm_EP5.2x14mm_Mask4.31x8.26mm_ThermalVias | LCSC C22427252, extended part |
| U3 | TPS5430DDAR | Package_SO:Texas_HSOP-8-1EP_3.9x4.9mm_P1.27mm_ThermalVias | LCSC C9864 |
| U4 | AP2112K-3.3TRG1 | Package_TO_SOT_SMD:SOT-23-5 | pick in-stock AP2112K-3.3 |
| U5 | SN74LVC1G08DBVR | Package_TO_SOT_SMD:SOT-23-5 | basic-class logic |
| D1 | SMBJ18CA | Diode_SMD:D_SMB | any in-stock SMB TVS, 18 V standoff |
| D2 | B340A | Diode_SMD:D_SMA | 40 V 3 A schottky |
| L1 | Bourns SRN6045TA-150M (15 µH) | Inductor_SMD:L_Bourns_SRN6045TA | |
| C3 | 220 µF 10 V polymer, ESR ≤ 40 mΩ | Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D | polymer only: an MnO2 tantalum's ESR is too high |
| C1, C2, C4 | 10 µF 50 V X7R | Capacitor_SMD:C_1210_3225Metric | |
| C5 / C18 | 10 µF / 22 µF | C_0805 / C_1206 | basic |
| other C, all R | 0603 | C_0603_1608Metric / R_0603_1608Metric | basic |
| J1 | battery leads, 16 AWG | Connector_Wire:SolderWire-1sqmm_1x02_P5.4mm_D1.4mm_OD2.7mm | hand-solder |
| M1, M2 | motor leads, 18 AWG | Connector_Wire:SolderWire-0.75sqmm_1x02_P4.8mm_D1.25mm_OD2.3mm | hand-solder |
| J2 | RX, JST-GH 4 side entry | Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal | JST SM04B-GHS-TB |
| J3, J4 | weapon signal / arm toggle, GH 2 | ..._SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal | JST SM02B-GHS-TB |
| J5 | flash, GH 6 | ..._SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal | JST SM06B-GHS-TB |
| H1-H4 | M2.5 mounting, non-plated | MountingHole:MountingHole_2.7mm_M2.5 | |

## Notes

- The DRV8262 and the ESP32 module are the extended / expensive lines. On
  JLC's economy assembly, an extended part adds a setup fee.
- The JST-GH headers are side-entry because the Ti lid sits 5 mm above the
  board. Check the header's mated height on the JST GH drawing before
  ordering. If it is over 5 mm, raise the standoffs and the lid together in
  `cad/achilles_model.py`.
- Thermal-via footprints: U2's and U3's exposed pads stitch to the In1 GND
  plane through 0.2 mm vias, within JLC's 4-layer standard process.
