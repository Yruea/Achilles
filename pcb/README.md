# Control board · Achilles v3

Scaffold: net connectivity is set, schematic drawing and layout are open.

## Files

- control-board.net - KiCad netlist. Open the board and use File > Import
  Netlist, or use net_table.md as the reference while drawing symbols in
  eeschema.
- control-board.kicad_sch - valid empty KiCad 8 schematic.
- control-board.kicad_pro - project file (KiCad fills defaults).
- generate_netlist.py - the generator; the NETS table is the single source of
  truth. Edit it and rerun `python3 pcb/generate_netlist.py` to change
  connectivity.

## Board rules (set these in Pcbnew)

- Outline 60 x 45 mm, 2-layer, 2 oz copper.
- Mounting: 4x M2.5 on a 54 x 39 mm corner grid, matching the deck holes in
  cad/.
- Power: VBAT and GND as pours, 8 mm minimum where the weapon ESC branch runs;
  motor nets at least 4 mm; signals 0.25 mm trace, 0.3 mm clearance.
- Star ground: one logic GND pour tied to the power GND pour at a single point
  near the buck regulator.
- The XT30-to-J4 weapon ESC path stays as wide as the board allows.

## Safety wiring already in the net

10k pull-downs on every H-bridge input, nSLEEP, and the weapon signal line
(R12 to R17): a crashed or browning-out MCU leaves everything off.

## Open items

- Pin numbers are scaffold placeholders; finalize against the ESP32-S3-WROOM-1,
  DRV8262, and TPS5430 datasheets while drawing symbols.
- FB divider R2/R3 is approximate; solve for 5.0 V with the 1.221 V reference.
- U2 IPROPI current sense is unconnected; wire it to an ADC for drive-current
  telemetry if wanted. U1 IO0 is a spare.
