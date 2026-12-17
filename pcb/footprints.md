# Footprints and JLCPCB assembly availability · Achilles control board

Footprint names verified in the official KiCad footprint libraries
(kicad/libraries/kicad-footprints, probed Dec 17). JLCPCB part numbers came
from web search on Dec 17; prices and stock are index snapshots, so re-check
both on the JLCPCB part page when ordering.

| Ref | Part | Footprint (KiCad) | JLCPCB |
| --- | --- | --- | --- |
| U1 | ESP32-S3-WROOM-1-N8 | RF_Module:ESP32-S3-WROOM-1 | C2913198, ~$4.37, assembly supported |
| U2 | DRV8262DDWR | Package_SO:HTSSOP-44-1EP_6.1x14mm_P0.635mm_EP5.2x14mm_Mask4.31x8.26mm | C22427252, ~$7, extended part, JLC notes an assembly fixture is needed |
| U3 | TPS5430DDAR | Package_SO:Texas_HSOP-8-1EP_3.9x4.9mm_P1.27mm | C9864, ~$0.36-0.85 |
| U4 | AMS1117-3.3 | Package_TO_SOT_SMD:SOT-223-3_TabPin2 | C6186, basic part, ~$0.13 |
| U5 | TS5A3160DBVR | Package_TO_SOT_SMD:SOT-23-6 | LCSC C185770 (~$0.29); confirm the JLC assembly-library flag at order time |
| D1 | SMBJ18CA TVS | Diode_SMD:D_SMB | basic-class; pick an in-stock SMB TVS at order time |
| D2 | B340A-class schottky catch diode | Diode_SMD:D_SMB | pick an in-stock 40 V 3 A SMB schottky at order time |
| L1 | 6.8 uH >= 3 A | Inductor_SMD:L_Bourns_SRN6045TA | pick an in-stock 6x6 mm shielded inductor at order time |
| C1 | 100 uF 25 V | Capacitor_SMD:CP_Elec_6.3x7.7 | pick an in-stock electrolytic at order time |
| C2, C3 | 10/22 uF | C_1206_3216Metric | basic |
| C4, C5 | 10 uF | C_0805_2012Metric | basic |
| C6-C11 | 0.1-1 uF | C_0603_1608Metric | basic |
| R2-R20 | various | R_0603_1608Metric | basic |
| J1 | XT30PW-M battery | Connector_AMASS:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal | hand-solder or THT; not an assembly part |
| J2 | JST-GH 6-pin | Connector_JST:JST_GH_BM06B-GHS-TBT_1x06-1MP_P1.25mm_Vertical | SMD, assembly-capable |
| J3, J4, M1, M2, SW1 | 2-pin 2.54 mm | Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical | THT, hand-solder after reflow |
| J5 | UART header 4-pin | Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical | THT, hand-solder |

## Cost notes

- The DRV8262 is the only extended-library IC on the board; on the economy
  assembly option an extended part carries an extra setup fee (a few dollars),
  and JLC flags that this 44-pin part needs an assembly fixture. If that fee
  stings, self-sourcing the DRV8262 (TI direct was ~$5.22) and soldering it
  with hot air is the fallback, but 0.635 mm pitch is hand-solderable only with
  flux and patience.
- Everything else lands on basic parts, so the per-part assembly cost stays
  pennies.
- The ESP32-S3 module is the expensive line item (~$4.4); the N8 variant
  (8 MB flash, no PSRAM) is plenty for a motor controller.
