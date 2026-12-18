# Electronics

## Power architecture

```mermaid
flowchart LR
    BAT[4S LiPo 650mAh XT30] --> FUSE[30A blade fuse] --> PCB[PCB power bus, 2oz copper]
    PCB --> WESC[45A AM32 weapon ESC] --> WM[weapon motor]
    PCB --> HB[Dual H-bridge, 5A+ per channel] --> M1[motor L]
    HB --> M2[motor R]
    PCB --> BUCK[5V 3A buck] --> RX[RP2 ELRS RX]
    BUCK --> LDO[3.3V LDO] --> ESP[ESP32-S3]
    BAT --> DIV[voltage divider] --> ESP
```

- **Battery:** CNHL 4S 650 mAh 70C, XT30. 65 A continuous covers a 45 A weapon
  spike plus drive.
- **Weapon:** Organized Chaos 45A AM32 ESC, combat-tuned out of the box (stall
  protection, coast-down). Powered from the PCB bus through 8 mm-wide, 2 oz
  pours.
- **Drive:** two BotKits RP-GM-22-12V780 22 mm planetary gearmotors
  (730 rpm no-load at 12 V, 0.265 N-m stall torque, 73 g each; spec sheet in
  docs/design/datasheets/). Max stall current is 4.9 A per motor, which rules
  out the 3.6 A DRV8871 fallback: the board uses the DRV8262 (6 A class dual
  H-bridge). 4S sits above the motor's 6 to 12 V rating, so drive duty is
  capped near 75 percent in firmware; BotKits reports 4S in common use.
- **Logic:** 5 V/3 A buck (TPS5430 class) for the RX, and a 3.3 V LDO
  (AMS1117 class) for the ESP32-S3 module, which wants 3.3 V on its supply
  pin. Weapon and drive stay on raw 4S.
  Weapon and drive stay on raw 4S.

## Control

RadioMaster RP2 V2 (2.4 GHz ExpressLRS, CRSF out) into the ESP32-S3 on UART.
The MCU is in the drive path on purpose; it buys mixing, expo, telemetry and
one firmware to tune. Safety is layered so a crashed MCU cannot move the bot:

1. 10k pull-downs on every H-bridge input and the weapon ESC signal line.
2. CRSF link loss longer than 100 ms zeroes all outputs.
3. Weapon ESC signal is gated: the weapon will not spin unless the arm switch
   is on and the throttle channel is at rest. Arm switch is a physical toggle
   wired to a GPIO with a pull-down.

Battery telemetry: divider into an ADC pin, low-voltage LED pattern below
3.5 V/cell at rest. Status LED states: disarmed (slow blink), armed (solid),
link loss (rapid blink), low battery (double blink).

## PCB plan

Two-layer, 2 oz copper, about 60 x 45 mm. XT30 input, SMBJ18CA TVS at the
input, star ground, motors soldered directly. Conformal-coated after bring-up,
mounted in the foam-lined cavity. Connector map: XT30 in, 2-pin weapon ESC out,
4-pin H-bridge out (solder), 6-pin JST-GH to the RX, 2-pin arm switch, 2-pin
status LED.

Fab at JLCPCB, budget $35 with parts. The project scaffold is committed in
pcb/: netlist, machine-drawn schematic, full net table, and a rev A placement
and autoroute (control-board.kicad_pcb; pcb/render_preview.py renders
layout_preview.png from the committed board; pcb/README.md holds the board
rules and footprint/JLCPCB notes). The autorouter closes 53 of 71 route legs;
the remaining 18 are closed by hand in KiCad, then DRC and gerbers.

## Open items

- Transmitter: an ExpressLRS-capable TX is confirmed on hand (Dec 17); nothing extra to buy.
- BotKits aluminum-gearbox gearmotor read sold out on Dec 17; check stock or
  the steel-gearbox variant at order time.
- Hand-route the 18 open legs in KiCad (see pcb/README.md), then DRC and gerbers.

## Settled (Dec 17)

- DRV8262 config pins: MODE2 to DVDD (PWM interface), OCPM to GND
  (auto-retry), DECAY to GND (slow decay), TOFF to DVDD (16 us off-time);
  VREF ties to 3V3 with 2.4k IPROPI sense resistors (~6.5 A limit per bridge).
- Footprints are assigned and the JLCPCB availability pass is done; see
  pcb/footprints.md.
