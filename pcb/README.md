# Control board · Achilles v3

The schematic is drawn, footprints are assigned (JLCPCB-checked), and the
board is placed and autorouted: 53 of 71 route legs closed, 18 left for a
manual pass in KiCad before fab. `pcb/layout_preview.png` renders the
committed board.

## Files

- control-board.kicad_sch - the schematic, machine-drawn from the netlist
  (labels-on-pins style: every pin carries its net name as a label, so the
  connectivity matches control-board.net exactly with no wires to draw).
  Footprints are assigned; run ERC before any edit.
- control-board.net - the same connectivity as a netlist, for File > Import
  Netlist in Pcbnew. net_table.md is the human-readable version.
- control-board.kicad_pro - project file (KiCad fills defaults).
- control-board.kicad_pcb - the placed and routed board, written by
  generate_layout.py.
- generate_schematic.py - writes the schematic and schematic_preview.png from
  the netlist.
- generate_netlist.py - the generator; the NETS table is the single source of
  truth. Edit it and rerun `python3 pcb/generate_netlist.py` to change
  connectivity.
- check_placement.py - verifies clearances, mounting holes and keepouts.
- generate_layout.py + router.py - place and autoroute the board.
- render_preview.py - renders layout_preview.png from the committed
  control-board.kicad_pcb without rerouting.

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

Footprint assignment and JLCPCB availability pass: see pcb/footprints.md.

Pin numbers were checked against the source datasheets: Espressif
ESP32-S3-WROOM-1, TI DRV8262 (SLVSFV5C), TI TPS5430 (SLVS632L), TI TS5A3160
(SCDS216E). AMS1117-3.3 is the standard SOT-223 pinout; its tab (pin 4) is
VOUT and ties to pin 2 on the board.

- DRV8262, DDW package, dual-H-bridge mode. Parallel pins tie on the PCB:
  VM 2+11+12+21, GND 22+23, PGND12 3+10, PGND34 13+20, OUT1 4+5+6,
  OUT2 7+8+9, OUT3 17+18+19, OUT4 14+15+16. Only the primary pin of each is
  in the netlist.
- DRV8262 config pins, settled against section 6.4 and the figure 7-2
  single-H-bridge reference: MODE2 to DVDD selects the PWM (IN/IN)
  interface, OCPM to GND selects auto-retry, DECAY to GND selects slow
  decay, and TOFF to DVDD selects the 16 us off-time. VREF ties to 3V3.
- TPS5430 ENA floats high internally; leave unconnected, never pull it down
  with a resistor.
- ESP32-S3-WROOM-1 does not break out IO19/IO20 as GPIO (pins 13/14 are USB
  D-/D+, left NC for a possible USB connector). The arm switch moved to IO12
  (pin 20) and the status LED to IO14 (pin 22). IO0 (pin 27) is a spare and a
  boot strap. nFAULT has a 10k pull-up (R18); wire it to an MCU input if
  wanted. J5 is the UART/flash header.
- IPROPI current sense: 2.4k sense resistors with VREF at 3V3 put the
  regulation threshold at about 6.5 A per bridge, safely above the 4.9 A
  gearbox stall, so current regulation never chops. R19/R20 sense voltages
  also feed the IO1/IO2 ADC.

## Open items

- The autorouter leaves 18 of 71 route legs open (blocked pads on the ICs and
  unreachable goals). Run `python3 pcb/generate_layout.py` to print each leg
  with its reason, and close them by hand in KiCad before sending the board
  to fab.

## Settled (Dec 17)

- Catch diode D2 (B340A-class, 40 V 3 A SMB) is in the netlist: anode to GND,
  cathode to the PH/SW node. Non-negotiable for a non-synchronous buck.
- FB divider solved with the datasheet 5 V example: R2 = 10.0k top, R3 =
  3.24k bottom, VOUT = 4.99 V.
- U2 IPROPI current sense runs through 2.4k R19/R20 into IO1/IO2 ADC (see
  Pinout notes above).

Regenerate the schematic with `python3 pcb/generate_schematic.py` after any
change to the nets in generate_netlist.py; it renders schematic_preview.png.
