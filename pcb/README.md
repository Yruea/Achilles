# Control board · Achilles v3, rev B

![layout](layout_preview.png)

![copper layers](layers.png)

60 × 45 mm, 4 layers, every footprint from the official KiCad libraries.
Autorouted, and the KiCad DRC shows **0 errors and 0 unconnected items**
([drc_report.txt](drc_report.txt)). Gerbers, drill and pick-and-place are in
[fab/](fab/).

## Pipeline

`generate_netlist.py` is the single source of truth: COMPONENTS, NETS,
FOOTPRINTS and part numbers. Everything else is generated from it.

```bash
python3 pcb/generate_netlist.py      # validate, write control-board.net, net_table.md, bom.csv
python3 pcb/generate_schematic.py    # control-board.kicad_sch + schematic_preview.png
python3 pcb/check_schematic.py       # re-derive nets from the schematic, compare with NETS
python3 pcb/check_pins.py            # IC pins vs KiCad library, pads vs footprints, firmware GPIOs vs nets
/usr/bin/python3 pcb/build_board.py  # place, pour, autoroute, DRC, fab outputs (KiCad 7 pcbnew)
/usr/bin/python3 pcb/build_board.py --place   # placement + fan-out only, no routing
```

`build_board.py` needs KiCad 7 (its `pcbnew` Python module), Java 17+, and
[Freerouting 2.1.0](https://github.com/freerouting/freerouting/releases/tag/v2.1.0).
Put the jar next to the script or set `FREEROUTING_JAR`. It runs these steps:

1. Loads the footprints by library name and places them from `PLACE`
   (board mm, origin at the forward-left corner, y toward the rear).
2. Lays the power copper by hand: motor pours on F.Cu (1.77 mm at the pin row, 3.0 mm at the pads) from the paralleled
   DRV8262 outputs to the solder pads, VM stubs to vias, and PGND/GND pins
   tied into the exposed pad.
3. Adds planes on In1.Cu (GND) and In2.Cu (VBAT). It then fans out every SMD
   pad on those nets with a short stub and a via to its plane, because
   Freerouting 2.1 cannot connect to KiCad planes itself.
4. Exports the DSN and removes the plane and motor nets from it, so
   Freerouting only routes signals and 5V/3V3/SW. Routes in rounds until
   KiCad counts zero unconnected items. One round sometimes drops a
   connection from its session file, so later rounds start from the earlier
   copper and close the rest. Freerouting is not deterministic: if three
   rounds end on the same count, the script rips up all router copper and
   routes from scratch. It gives up after 12 rounds.
5. Prunes router leftovers (dangling ends, sub-10 µm segments, segments lying
   on top of another of the same net). Each removal is kept only if KiCad's
   unconnected count stays the same, so pruning cannot open a net. Then it pours GND on both outer layers, fills zones and runs
   the DRC. Writes gerbers, drill files and a JLCPCB-format CPL. It exits
   non-zero on any DRC error.

kicad-cli 7 has no `pcb drc` command, so the DRC runs through
`pcbnew.WriteDRCReport`, the same engine. Library-lookup warnings are left
out of the report because they depend on the local install.

## Board rules

| | |
| --- | --- |
| Stack | 4 layers, 1.6 mm: F.Cu signals + motor pours + GND pour, In1 GND plane, In2 VBAT plane, B.Cu signals + GND pour |
| Classes | Default 0.2 mm / 0.15 mm clearance, via 0.6/0.3. Supply (5V, 3V3) 0.4 mm, via 0.6/0.3. Power (SW, VBAT, GND) 0.6 mm, via 0.8/0.4. Motor pours 1.77 to 3.0 mm, 0.2 mm clearance. Exposed pads of U1, U2 and U3 connect solid (no thermal relief) to every GND zone |
| Fab limits | JLCPCB 4-layer standard: 0.15 mm track and space, 0.2 mm drill (the footprints' thermal vias), 0.3 mm copper to edge |
| Mounting | 4× M2.5 non-plated on a 54 × 39 mm grid, matching `PCB_HOLES` in cad/achilles_model.py |
| ESP32 antenna | hangs 6.3 mm past the right edge, so the module's keep-out zone sits off the board |

## Circuit notes (rev B)

- **DRV8262** (DDW, dual H-bridge). MODE1 to GND and MODE2 to DVDD select
  dual-bridge PWM. DECAY goes to GND. OCPM to DVDD sets auto-retry, so a
  stall does not latch the drive off. VREF is 3.0 V from a 10k / 100k
  divider, under the 3.3 V maximum. IPROPI is 2.2 kΩ, which sets current
  regulation (ITRIP) at 6.43 A per bridge, above the 4.9 A stall. TOFF to
  DVDD gives a 16 µs off-time. VM has two 0.01 µF X7R bypass caps plus 2 ×
  10 µF bulk, as SLVSFV5C Table 4-1 asks. Pins 32 and 36 are RSVD and stay
  unconnected. The board ties the paralleled pins:
  VM 2+11+12+21, OUT 4-6 / 7-9 / 14-16 / 17-19, and PGND and GND into the
  exposed pad.
- **TPS5430**: 15 µH plus a 220 µF polymer output cap (datasheet 5 V
  design), B340A catch diode, 10.0k / 3.24k feedback for 4.99 V. ENA floats
  (internal pull-up).
- **AP2112K-3.3** LDO for the ESP32, enable tied to 5 V.
- **74LVC1G08**: weapon PWM AND the physical arm toggle. Pull-downs on both
  inputs and on the output side.
- **Pull-downs**: 10k on nSLEEP, IN1 to IN4 and the weapon signal.
- **Sense**: VBAT through 56k / 10k to IO8 (ADC1_CH7; IO21 has no ADC).
  IPROPI to IO9/IO10 (ADC1).
- **Connectors**: battery and motors solder straight to pads. RX, weapon
  signal, arm toggle and flash use side-entry JST-GH, because the lid is
  5 mm above the board.

## Before ordering

The DRV8262 pin table and straps were checked against TI datasheet
SLVSFV5C (rev C, July 2025). `check_pins.py` holds a transcription of its
Figure 4-3 (DDW, dual H-bridge) and fails on any difference:

- all 45 pins match, including pin 25 VCC (tied to DVDD, as specified when
  there is no separate logic supply), pin 27 OCPM, pin 35 TOFF, and RSVD
  pins 32 and 36 (unconnected)
- MODE1 low and MODE2 at DVDD select dual H-bridge, PWM interface (Table 6-2)
- DECAY low is slow decay, the setting for brushed DC motors (Table 6-7)
- OCPM high is auto-retry after over-current or thermal shutdown (6.10.4)
- the firmware's `bridge()` follows Table 6-4: 1/0 forward, 0/1 reverse,
  1/1 brake

The TPS5430 stage uses the values of TI's 5 V application circuit
(SLVS632L Figure 7-1).

Before ordering, confirm stock on the LCSC part pages ([footprints.md](footprints.md)),
and the GH header mated height against the 5 mm lid gap.
