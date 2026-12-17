# Control board · Achilles v3

The schematic is drawn and net connectivity is set; board layout is open.

## Files

- control-board.kicad_sch - the schematic, machine-drawn from the netlist
  (labels-on-pins style: every pin carries its net name as a label, so the
  connectivity matches control-board.net exactly with no wires to draw).
  Open it, run ERC, tidy placement, assign footprints.
- control-board.net - the same connectivity as a netlist, for File > Import
  Netlist in Pcbnew. net_table.md is the human-readable version.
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

## Pinout notes (verified Dec 17)

Pin numbers were checked against the source datasheets: Espressif
ESP32-S3-WROOM-1, TI DRV8262 (SLVSFV5C), TI TPS5430 (SLVS632L), TI TS5A3160
(SCDS216E). AMS1117-3.3 is the standard SOT-223 pinout; its tab (pin 4) is
VOUT and ties to pin 2 on the board.

- DRV8262, DDW package, dual-H-bridge mode. Parallel pins tie on the PCB:
  VM 2+11+12+21, GND 22+23, PGND12 3+10, PGND34 13+20, OUT1 4+5+6,
  OUT2 7+8+9, OUT3 17+18+19, OUT4 14+15+16. Only the primary pin of each is
  in the netlist.
- DRV8262 MODE2 is tied to DVDD to select the PWM (IN/IN) interface; confirm
  in datasheet section 6.4. OCPM (latch-off vs auto-retry; auto-retry is the
  combat-friendly choice), DECAY, and TOFF are left open pending that section.
- TPS5430 ENA floats high internally; leave unconnected, never pull it down
  with a resistor.
- ESP32-S3-WROOM-1 does not break out IO19/IO20 as GPIO (pins 13/14 are USB
  D-/D+, left NC for a possible USB connector). The arm switch moved to IO12
  (pin 20) and the status LED to IO14 (pin 22). IO0 (pin 27) is a spare and a
  boot strap. nFAULT has a 10k pull-up (R18); wire it to an MCU input if
  wanted. J5 is the UART/flash header.
- VREF divider R19/R20 is approximate; solve for the intended drive current
  limit per the DRV8262 current-sense section.

## Open items

- DRV8262 config pins: OCPM, DECAY, TOFF need datasheet section 6.4 settings
  before layout.
- FB divider R2/R3 and VREF divider R19/R20 are approximate; solve both.
- U2 IPROPI current sense is unconnected; wire it to an ADC for drive-current
  telemetry if wanted.

Regenerate the schematic with `python3 pcb/generate_schematic.py` after any
change to the nets in generate_netlist.py; it renders schematic_preview.png.
