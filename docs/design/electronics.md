# Electronics

## Power architecture

```mermaid
flowchart LR
    BAT[4S LiPo 650mAh XT30] --> FUSE[30A blade fuse] --> PCB[PCB power bus, 2oz copper]
    PCB --> WESC[45A AM32 weapon ESC] --> WM[weapon motor]
    PCB --> HB[Dual H-bridge, 5A+ per channel] --> M1[motor L]
    HB --> M2[motor R]
    PCB --> BUCK[5V 3A buck] --> ESP[ESP32-S3]
    BUCK --> RX[RP2 ELRS RX]
    BAT --> DIV[voltage divider] --> ESP
```

- **Battery:** CNHL 4S 650 mAh 70C, XT30. 65 A continuous covers a 45 A weapon
  spike plus drive.
- **Weapon:** Organized Chaos 45A AM32 ESC, combat-tuned out of the box (stall
  protection, coast-down). Powered from the PCB bus through 8 mm-wide, 2 oz
  pours.
- **Drive:** two brushed 22 mm gearmotors off one dual H-bridge on the PCB.
  Target part is a 5 A-plus-per-channel part (DRV8262 class); final choice
  after checking the BotKits stall spec, with one DRV8871 per motor (3.6 A) as
  the fallback if stall current fits.
- **Logic:** 5 V/3 A buck (TPS5430 class) for the ESP32-S3 and the RX only.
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

Fab at JLCPCB, budget $35 with parts. KiCad project scaffold lands in the
next commit; the schematic is the first milestone there.

## Open items

- Transmitter: this package assumes an existing ExpressLRS-capable TX. If none
  exists, a RadioMaster Pocket ELRS adds roughly $65 to $100 and is not in the
  BOM cap; decide separately.
- Confirm the BotKits motor's stall current against the H-bridge choice.
