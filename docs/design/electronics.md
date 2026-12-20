# Electronics

## Power architecture

```mermaid
flowchart LR
    BAT[4S LiPo 650 mAh, XT30] --> SW[FingerTech power switch]
    SW --> WESC[45 A AM32 weapon ESC] --> WM[Avenger 2810 weapon motor]
    SW --> PCB[control board VBAT pads, TVS]
    PCB --> HB[DRV8262 dual H-bridge] --> M1[gearmotor L]
    HB --> M2[gearmotor R]
    PCB --> BUCK[TPS5430 5 V buck] --> RX[RP2 ELRS receiver]
    BUCK --> LDO[AP2112K 3.3 V LDO] --> ESP[ESP32-S3]
    BUCK --> PLED[power LED]
```

- **Battery:** CNHL MiniStar 4S 650 mAh 70C, XT30. 45 A continuous covers
  the weapon ESC plus 2 × 4.9 A drive stall.
- **Weapon current never crosses the board.** The harness runs from the
  switch to the ESC directly. The board only gets the ESC's signal, through
  a hardware AND gate.
- **Drive:** DRV8262 in dual H-bridge mode with the PWM interface. Each
  4.9 A stall motor gets a bridge rated 5 A RMS, with current regulation at
  6.43 A (VREF 3.0 V, IPROPI 2.2 kΩ, 212 µA/A). Over-current protection
  trips at 8 A minimum and auto-retries after 4.1 ms (OCPM high), so a
  fault does not latch the drive off. All values are from TI SLVSFV5C. The gearmotors are 12 V parts; the firmware caps
  their average voltage at 12.6 V.
- **Logic:** TPS5430 buck to 5 V for the receiver, with 15 µH and a
  220 µF / 40 mΩ polymer output cap: the values of TI's 5 V application
  circuit (SLVS632L Figure 7-1). Then an AP2112K-3.3
  LDO, stable with ceramic caps, for the ESP32-S3.
- **Board:** 60 × 45 mm, 4 layers. In1 is a solid GND plane and In2 a solid
  VBAT plane, so every VM and GND pin has its own via to its plane. The
  motor outputs are copper pours on top, 1.77 mm wide at the pin row and 3.0 mm
  at the pads. Battery and motor leads solder
  to pads, not headers (2.54 mm headers are rated about 3 A).

## Control

RadioMaster RP2 (ExpressLRS, CRSF at 420 kbaud) into the ESP32-S3 on UART1.
The firmware is in [firmware/](../../firmware/): mixing, expo, the voltage
cap, battery telemetry back to the radio, and the arming logic. That logic
is unit-tested on the host.

Safety is layered, so neither a crashed MCU nor a lost link can move the bot:

1. 10k pull-downs on nSLEEP, all four H-bridge inputs and the weapon signal.
   A reset or hung MCU leaves everything off. The task watchdog resets a
   hung loop within 250 ms.
2. CRSF link loss over 100 ms puts the DRV8262 to sleep and stops the weapon
   pulses. The weapon only re-arms after the arm switch is cycled.
3. The weapon arms only with the link up, the radio arm switch on, the
   weapon stick at rest, and the physical arm toggle on.
4. The physical arm toggle also feeds a 74LVC1G08 AND gate in series with
   the weapon signal. With the toggle off, no firmware state can send the
   ESC a pulse.
5. The power LED runs straight off 5 V, independent of the MCU (SPARC asks
   for a visible power indicator).

Status LED: slow blink = disarmed, solid = armed, fast blink = no link,
double blink = battery below 3.5 V/cell, triple blink = DRV8262 fault.

## Pin map (ESP32-S3-WROOM-1)

| GPIO | Function |
| --- | --- |
| IO4 / IO5 | CRSF from / to the receiver |
| IO6, IO7 | DRV8262 IN1, IN2 (left motor) |
| IO17, IO18 | DRV8262 IN3, IN4 (right motor) |
| IO15 | nSLEEP |
| IO16 | weapon PWM (into the AND gate) |
| IO12 | arm toggle sense |
| IO13 | nFAULT |
| IO14 | status LED |
| IO8 (ADC1_CH7) | battery divider 56k / 10k |
| IO9, IO10 (ADC1_CH8/9) | IPROPI current mirrors |
| TXD0, RXD0, EN, IO0 | flash header J5 |

The full net list is [pcb/net_table.md](../../pcb/net_table.md) and the
board build is in [pcb/README.md](../../pcb/README.md).

## Open items

- Bench bring-up: 5 V and 3.3 V rails first with no load, then the drive
  with the wheels off the ground, then the weapon with the disk off.
