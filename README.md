# Achilles: 3 lb Combat Robot

![Achilles v3, isometric](media/cad/v3_rev10_iso.png)

![status](https://img.shields.io/badge/status-v3%20in%20design-orange) ![class](https://img.shields.io/badge/class-3%20lb%20beetleweight-red) ![first built](https://img.shields.io/badge/first%20built-Texas%20Combat%20Cup%202024-blue)

My first combat robot. I designed, wired and built it for the 3 lb class at the **Texas Combat Cup 2024**. It was split open in its first match. I rebuilt it with everything the loss taught me, and the rebuild went down the same way.

I kept its scorched control board on my planning table. This repo is the post-mortem: what I built, how it failed, and what I design differently now.

<!-- TODO: photo of Achilles before the match -->
<!-- ![Achilles](media/achilles.jpg) -->

---

## The build

| | |
|---|---|
| Weight class | 3 lb beetleweight |
| Weapon | Hammer-saw <!-- TODO: blade diameter, material, motor, RPM --> |
| Drive | <!-- TODO: motors, wheels --> |
| Electronics | Custom control PCB, brushed ESCs, hobby radio <!-- TODO: receiver, ESC, battery --> |
| Frame / armor | One-piece 3D printed chassis, armor from scrapyard metal <!-- TODO: print material, armor alloy --> |
| Budget | Scrapyard metal and spare wood when the money ran out |

<!-- TODO: wiring diagram or a photo of the open chassis -->

## The match

It went one round. A rival drum spinner caught Achilles' rear and tore through it: the battery sat at the back edge, and the chassis was a single printed piece, so when it cracked, everything went with it. Through the scuffed polycarbonate wall of the arena I watched it lie in two pieces, smoke coming off where the battery used to be.

<!-- TODO: match video if one exists; confirm the details above -->

## What broke, and why

- **The battery had no armor behind it.** It rode at the back edge of the chassis, so one clean rear hit reached it directly.
- **The chassis was one piece.** A monolithic printed shell means one crack anywhere is the whole structure gone.
- <!-- TODO: what failed first on the board, and what else did the hit take out? -->

## The rebuild (v2)

I rebuilt it with every lesson from the first loss: a tougher printing material, a wooden frame shielding the electronics, the battery centered in a low island-shaped chassis, and the same hammer-saw. I also strengthened the rear specifically, swapped parts for better ones, and beefed up the control software so the drive answered me faster. Part orders were double-checked, because the budget was already gone.

Then it lost the same way.

<!-- TODO: how did v2 go down? What did the fixes actually buy, and what got through anyway? -->

## What I do differently now

- I start a design by asking **where it will break**, then design around that point first.
- Battery in the center, where there is structure all around it.
- Island-shaped chassis: sections that fail on their own instead of taking the whole robot with them.
- Protect the internals; the weapon still has to do damage.
- Tougher printing material for the chassis, and a wooden frame shielding the electronics.
- A hammer-saw weapon, so the redesign could still hit back.
- Checked every part order twice: the budget was already gone by the rebuild.
- When the fixes don't hold, find out why before redesigning again. <!-- TODO: what v2's second loss taught -->

This habit carried directly into my [VEX drivetrain work](https://github.com/Yruea/VEXRobotics) and the [Angosta One](https://github.com/Yruea/AngostaOne).

The CAD and paper plans are gone, so I am reconstructing both versions from memory and physics, and designing what comes next. That work lives in [docs/reconstruction.md](docs/reconstruction.md).

---

## v3: designed from scratch

v1 and v2 died the same way: a spinner found the rear and tore through armor into structure. v2 hardened the rear and still died, so the problem was never one weak spot. The bot carried structure it could not afford to lose. **v3 is built the way NHRL beetles are built:**

- **A bolted plate box, not a shell.** 1/4 in 6061 rails, uprights and bulkheads, with 0.040 in Ti skins bolted into tapped plate edges. A hit loads metal, and any plate unbolts and is re-cut from its DXF.
- **The weapon is the front armor.** A 100 mm AR500 vertical disk on a dead 8 mm shaft between two 1/4 in uprights, belt-driven, so the motor sits out of the impact path.
- **The battery never sits at an edge again.** It sits mid-frame in a TPU cradle with plate on every side.
- **It drives upside down.** The tyres stand proud of both skins, and the firmware flips the drive with a switch.

### The model

| | |
|---|---|
| Envelope | 205 x 165 x 102 mm (bumper to disk tip, over the tyres, floor to disk top) |
| Weapon | 100 mm AR500 disk, 3/16 in, 2 teeth; BrotherHobby Avenger 2810 1180 KV, HTD 3M belt 1.25:1 |
| Weapon energy | 11,200 to 11,900 rpm, 59 to 62 m/s tip, **202 to 228 J** stored (inertia from the CAD solids) |
| Drive | 2x BotKits 22 mm gearmotors, 50.8 mm TPU tyres, 2.0 m/s with the 12.6 V firmware cap |
| Frame | 6061-T6 1/4 in plate, Ti-6Al-4V 0.040 in lid and floor, Ti 0.063 in 40 deg wedges, UHMW rear bumpers |
| Power | CNHL 4S 650 mAh 70C on XT30, FingerTech switch, physical weapon arm toggle |
| Mass | **1309 g** against the 1361 g limit (52 g margin, wiring allowance included) |
| Budget | about $490 estimated ([bom.csv](docs/design/bom.csv)); the Ti and machined hub drive the cost (see below) |

| Isometric | Lid off |
|---|---|
| ![iso](media/cad/v3_rev10_iso.png) | ![open](media/cad/v3_rev10_iso_open.png) |
| **Side** | **Top, lid off** |
| ![side](media/cad/v3_rev10_side.png) | ![top](media/cad/v3_rev10_top_open.png) |

![turntable](media/cad/turntable.gif)

The model is parametric build123d code: [cad/achilles_model.py](cad/achilles_model.py) holds every dimension and part. [cad/gen_cad.py](cad/gen_cad.py) rebuilds it in about 15 seconds. It writes the STEP ([cad/out/achilles_v3_rev1-0.step](cad/out/achilles_v3_rev1-0.step)) and one DXF per plate, then checks the design and fails on any problem:
- interference between every pair of the 100 parts
- mass: at least 50 g under the limit
- CG inside the support base
- disk clearance to the floor and the front bulkhead
- the stock belt fits the motor-slot adjustment
- the tallest board part fits under the lid

Results are in [cad/out/report.md](cad/out/report.md).

### Changing the CAD

You change the robot by changing numbers, not by editing a CAD file:

1. Install the tools once.

   ```bash
   pip install build123d ezdxf matplotlib numpy pillow
   ```

2. Edit a parameter at the top of [cad/achilles_model.py](cad/achilles_model.py), for example `DISK_R`, `T_RAIL`, `WHEEL_D` or `BATT_Y`.
3. Rebuild and check. A failure names the broken check in [cad/out/report.md](cad/out/report.md).

   ```bash
   python3 cad/gen_cad.py
   ```

4. Re-render the pictures in [media/cad/](media/cad/).

   ```bash
   python3 tools/render_model.py all
   ```

5. Open the STEP in Fusion, Onshape, SolidWorks or FreeCAD to look around.

[cad/README.md](cad/README.md) has the details:
- a table of every parameter: what it moves and what to watch
- how to add a part
- how to start a new revision
- which docs quote numbers from the report
- which numbers have to move together with the control board layout

### How every death mode is answered

| How v1/v2 died | What v3 does |
| --- | --- |
| Rival drum spinner hit the rear and tore through | 1/4 in 6061 rear bulkhead and rails behind 3/8 in UHMW corner bumpers; the disk faces the threat |
| One-piece printed chassis: one crack ended the match | Bolted plate frame: rails, bulkheads, skins and wedges each unbolt and are re-cut from DXF |
| Battery at the edge | Mid-frame in a TPU cradle, plate on all sides |
| Scorched control PCB, exposed wiring | Board under the Ti lid on standoffs. Weapon current never crosses it. Pull-downs, a watchdog and a hardware AND gate mean a dead MCU cannot drive or spin up |

### Cost

[bom.csv](docs/design/bom.csv) totals **$486.97** for one robot, against the $300 target of the earlier plan. Prices are Dec 17, 2026 snapshots or estimates, as each row's `price_status` column says. The largest lines:

| Line | USD | Source |
| --- | --- | --- |
| Ti-6Al-4V lid and floor, 0.040 in | 60.00 | estimate, quoted at DXF upload |
| Control board rev B, 5 boards, JLCPCB with assembly | 45.00 | estimate; the DRV8262 and the ESP32 module are extended parts |
| Weapon hub, 30T pulley, clamp ring, spacer (7075, machined) | 40.00 | estimate, quoted with the STEP |
| Ti-6Al-4V wedges, 0.063 in | 30.00 | estimate, quoted at DXF upload |

### The cut set

| Part | Material | Qty |
| --- | --- | --- |
| Side rails, uprights L/R, bulkheads front/rear, wedge tabs | 6061-T6 0.250 in | 2 + 2 + 2 + 2 |
| Lid, floor | Ti-6Al-4V 0.040 in | 1 + 1 |
| Wedges | Ti-6Al-4V 0.063 in | 2 |
| Rear corner bumpers | UHMW 0.375 in | 2 |
| Weapon disk | AR500 0.187 in | 1 + spare |

DXFs and tapping notes: [cad/README.md](cad/README.md). Weapon and drive math: [docs/design/sizing.md](docs/design/sizing.md).

---

## Electronics

![Control board rev B, all copper layers](pcb/layers.png)

The control board is designed as code: nothing is drawn by hand in an editor. Placement and power copper are coded, and the rest is autorouted. One Python file, [pcb/generate_netlist.py](pcb/generate_netlist.py), defines every part, pin and net. Every other file is generated from it and checked against it: the KiCad schematic, the routed 4-layer board, the gerbers and the assembly files. The firmware's pin map is checked against it too. Every number in this section comes from those files, from the formula shown beside it, or from the TI datasheet section cited beside it.

### Verification

| What | How | Result |
| --- | --- | --- |
| Netlist | [generate_netlist.py](pcb/generate_netlist.py) validates every pin reference and net | 57 parts, 38 nets, 190 pin connections |
| Schematic against the netlist | [check_schematic.py](pcb/check_schematic.py) reads the generated `.kicad_sch` back | 57 symbols, 38 nets match, 5 intended no-connects, no dangling pins |
| IC pin tables | [check_pins.py](pcb/check_pins.py) against KiCad's official symbol library | ESP32-S3-WROOM-1 24/24, TPS5430 7/7, AP2112K-3.3 4/4, 74LVC1G08 5/5 pins match |
| DRV8262 pins and straps | [check_pins.py](pcb/check_pins.py) against TI datasheet SLVSFV5C (rev C, July 2025), Figure 4-3 and Table 4-1 (KiCad has no DRV8262 symbol) | 45/45 pins match. MODE1, MODE2, DECAY, OCPM and VCC levels as specified; RSVD pins 32 and 36 unconnected |
| TPS5430 stage | values compared with TI datasheet SLVS632L, Figure 7-1 (12 V to 5 V application circuit) | same values: 15 µH, 220 µF ≤ 40 mΩ, B340A, 10.0k / 3.24k, 0.01 µF BOOT, 1.221 V reference |
| Footprints | [check_pins.py](pcb/check_pins.py) against the footprint library | every pin number of all 57 parts has a pad |
| Firmware pin map | [check_pins.py](pcb/check_pins.py) reads the GPIO constants in [main.cpp](firmware/src/main.cpp) | 14/14 GPIOs land on the intended nets |
| Layout | KiCad 7 DRC through `pcbnew` ([drc_report.txt](pcb/drc_report.txt)) | **0 errors, 0 unconnected items.** 1 expected warning: the ESP32 footprint's silkscreen is trimmed at the board edge |
| Firmware logic | host unit tests, ASan + UBSan | 1240 checks, 0 failures |
| Firmware on the target | [build_esp32.sh](firmware/build_esp32.sh), Espressif GCC, `-Wall -Wextra` | builds with 0 warnings on arduino-esp32 3.3.13 and 2.0.17 |

The firmware's drive scheme follows SLVSFV5C Table 6-4 (dual H-bridge, PWM interface): IN 1/0 forward, 0/1 reverse, 1/1 brake (high-side slow decay), 0/0 coast.

### System

```mermaid
flowchart LR
    BAT["4S LiPo<br/>CNHL 650 mAh 70C"] --> SW["FingerTech<br/>power switch"]
    SW --> ESC["AM32 45 A ESC"] --> WM["Avenger 2810<br/>weapon motor"]
    SW -->|"VBAT, 16 AWG"| J1
    subgraph PCB["Control board rev B, 60 x 45 mm, 4 layers"]
        J1["J1 battery pads<br/>D1 SMBJ18CA TVS"] --> DRV["U2 DRV8262<br/>dual H-bridge"]
        J1 --> BUCK["U3 TPS5430<br/>buck, 4.99 V"]
        BUCK --> LDO["U4 AP2112K<br/>LDO, 3.3 V"]
        LDO --> MCU["U1 ESP32-S3<br/>WROOM-1-N8"]
        MCU -->|"IN1-IN4, nSLEEP"| DRV
        DRV -->|"IPROPI1/2, nFAULT"| MCU
        MCU -->|IO16| AND["U5 74LVC1G08<br/>AND gate"]
    end
    DRV -->|M1| GL["left gearmotor"]
    DRV -->|M2| GR["right gearmotor"]
    RX["RadioMaster RP2<br/>ELRS receiver"] <-->|"CRSF 420 kbaud, J2"| MCU
    BUCK -->|"5 V, J2"| RX
    ARM["physical arm<br/>toggle, J4"] --> AND
    ARM --> MCU
    AND -->|"J3, 100 R series"| ESC
```

Weapon current never crosses the board: the harness runs from the switch to the ESC directly, and the board only drives the ESC's signal line.

### Power and drive

| Function | Part | Design value | From |
| --- | --- | --- | --- |
| Input protection | SMBJ18CA bidirectional TVS (D1) | 18 V standoff over a 16.8 V full pack | part rating |
| Bulk and bypass | 2 × 10 µF 50 V X7R 1210 bulk, plus 2 × 0.01 µF 50 V X7R at the VM pins | | SLVSFV5C Table 4-1: two 0.01 µF plus bulk |
| H-bridge | DRV8262DDWR, dual H-bridge, PWM interface | MODE1 = GND, MODE2 = DVDD, DECAY = GND (slow decay), TOFF = DVDD (16 µs off-time) | SLVSFV5C Tables 6-2, 6-7, 6-8 |
| Continuous rating | DDW package, dual H-bridge mode | 5 A RMS per bridge, against the 4.9 A motor stall | SLVSFV5C 5.3 |
| Current regulation reference | VREF from 3V3 via 10k / 100k (R24/R25) | 3.3 × 100 / 110 = **3.00 V** | VREF range 0.05 to 3.3 V (SLVSFV5C 5.3) |
| Current sense | IPROPI1/2, 2.2 kΩ 1 % to GND (R19/R20) | 212 µA/A × 2.2 kΩ = **0.466 V/A** | A_IPROPI = 212 µA/A (SLVSFV5C 5.5) |
| Current regulation (ITRIP) per bridge | VREF / (212 µA/A × 2.2 kΩ) | **6.43 A**: above the 4.9 A stall, so it does not chop a stalled motor | SLVSFV5C equation 3 |
| Over-current protection | fixed in the DRV8262 | 8 A minimum per FET; that bridge shuts off, then auto-retries after 4.1 ms (OCPM high) | SLVSFV5C 5.5, 6.10.4 |
| Stall at the ADC | 4.9 A × 0.466 V/A | **2.29 V** on IO9/IO10 (ADC1); regulation sets in at VREF = 3.0 V | |
| 5 V rail | TPS5430 buck, 15 µH (SRN6045TA), 220 µF ≤ 40 mΩ polymer, B340A catch diode, 0.01 µF BOOT | 1.221 V × (1 + 10.0k / 3.24k) = **4.99 V**; input range 5.5 to 36 V covers the 13.2 to 16.8 V pack | SLVS632L Figure 7-1, equation 12 |
| 3.3 V rail | AP2112K-3.3, 600 mA LDO from 5 V | (5 − 3.3) V × 0.25 A = 0.43 W at a 250 mA load | |
| Battery sense | 56k / 10k 1 % divider (R7/R8), 0.1 µF filter | 16.8 V reads **2.55 V**, 14.0 V reads 2.12 V on IO8 (ADC1) | 10 / 66 ratio |
| Motor voltage cap | firmware duty limit 12.6 V / V_bat | duty ≤ 0.75 at 16.8 V, ≤ 0.85 at 14.8 V | 12 V gearmotors |

Copper sizing, from IPC-2221 for external 1 oz (35 µm) copper:

| Copper | Width | Carries | IPC-2221 rating |
| --- | --- | --- | --- |
| Motor pours, F.Cu | 1.77 mm at the pin row (three paralleled pins), 3.0 mm at the pads | up to 4.9 A at stall | 1.77 mm: 3.62 A at 10 °C rise, 4.91 A at 20 °C. 3.0 mm: 5.30 A at 10 °C |
| Power class (SW, VBAT, GND) | 0.6 mm | buck switch node, local feeds | 1.65 A at 10 °C rise |
| Supply class (5V, 3V3) | 0.4 mm | under 0.5 A each | 1.23 A at 10 °C rise |
| VM and GND | In1 / In2 planes | every VM, PGND and GND pin has its own via into a solid plane | |

Driver thermals, from SLVSFV5C Table 5-1. TI simulated a 114 × 76 mm 4-layer board with 2 oz outer copper at 85 °C ambient, and these are the currents that hold the junction under 150 °C with 20 kHz PWM and both bridges loaded:

| Duration | Current per bridge, both bridges loaded |
| --- | --- |
| 10 s | 4.0 A |
| Continuous | 2.2 A |

The 4.9 A stall of both motors is above the 10 s figure, and this 60 × 45 mm, 1 oz board is smaller than TI's reference board. The DRV8262's thermal shutdown is at 165 °C typical, and with OCPM high it recovers automatically once the die cools by the 20 °C hysteresis (SLVSFV5C 5.5, 6.10.5). The firmware reports drive current from IPROPI to the radio every 500 ms. IPROPI stays valid during the 1/1 brake phase of each PWM cycle, because that is high-side slow decay (SLVSFV5C 6.5.1).

The battery and motor leads solder straight to plated pads (J1 for 16 AWG, M1 and M2 for 18 AWG). Connectors only carry signals.

### Safety chain

No single failure in the MCU or the radio link can drive the wheels or spin the weapon:

| Layer | Mechanism | Where |
| --- | --- | --- |
| 1 | 10k pull-downs on nSLEEP, IN1 to IN4 and the weapon signal at both ends of the gate. A reset, unflashed or crashed MCU leaves the bridge asleep and the ESC line low | R12 to R17, R22 |
| 2 | Task watchdog, 250 ms: a hung loop resets the MCU, and layer 1 holds the outputs off | [main.cpp](firmware/src/main.cpp) |
| 3 | 100 ms link-loss failsafe: nSLEEP goes low and the weapon pulses stop entirely | `ctl::Controller` |
| 4 | Weapon arming needs the link, the radio arm switch, the weapon stick under 5 %, and the physical toggle. After any link loss the arm switch must be cycled before it re-arms | `ctl::Controller` |
| 5 | The physical arm toggle is a hardware AND with the weapon signal (74LVC1G08). Toggle off means no pulse reaches the ESC, whatever the firmware does | U5 |
| 6 | The power LED runs straight off 5 V, independent of the MCU | LED2, R23 |

### Pin map (ESP32-S3-WROOM-1-N8)

| GPIO | Module pin | Net | Use |
| --- | --- | --- | --- |
| IO4 / IO5 | 4 / 5 | CRSF_TO_ESP / CRSF_FROM_ESP | UART1, receiver in and telemetry out |
| IO6 / IO7 | 6 / 7 | DRV_IN1 / DRV_IN2 | left motor, 20 kHz PWM |
| IO17 / IO18 | 10 / 11 | DRV_IN3 / DRV_IN4 | right motor, 20 kHz PWM |
| IO15 | 8 | NSLEEP | bridge enable |
| IO16 | 9 | WEAPON_PWM | 50 Hz servo pulse into the AND gate |
| IO12 | 20 | ARM_SW | physical toggle sense |
| IO13 | 21 | NFAULT | DRV8262 fault, open drain, 10k pull-up |
| IO14 | 22 | LED_DRV | status LED |
| IO8 | 12 | VBAT_DIV | ADC1_CH7, battery voltage |
| IO9 / IO10 | 17 / 18 | IPROPI1 / IPROPI2 | ADC1_CH8/CH9, motor current |
| TXD0, RXD0, EN, IO0 | 37, 36, 3, 27 | J5 | flash and debug header |

Every analog input is on ADC1; ADC2 is shared with the Wi-Fi driver on the ESP32-S3.

### PCB layout

![Board layout with parts](pcb/layout_preview.png)

| | |
| --- | --- |
| Size | 60 × 45 mm, 1.6 mm FR-4, 4 × M2.5 holes on a 54 × 39 mm grid (matches `PCB_HOLES` in the CAD) |
| Stack | F.Cu signals, motor pours and GND pour · In1 solid GND · In2 solid VBAT · B.Cu signals and GND pour |
| Parts | 57, all SMD except the solder pads for the battery and motor leads |
| Copper | 429 track segments (373 on F.Cu, 56 on B.Cu), 91 vias (55 of them plane fan-outs), 0.85 m of routed track |
| Net classes | Default 0.2 mm / 0.15 mm clearance · Supply 0.4 mm · Power 0.6 mm · Motor pours 1.77 to 3.0 mm, 0.2 mm clearance |
| Fab rules | JLCPCB 4-layer standard: 0.15 mm track and space, 0.2 mm minimum drill, 0.3 mm copper to edge |
| Outputs | [gerbers, drill files and the JLCPCB CPL](pcb/fab/), plus [the zip](pcb/fab/achilles-ctrl-revB-gerbers.zip) |

Layout decisions:
- **The DRV8262 sits in the rear half of the board,** 10 mm from the motor pads. Each group of three paralleled OUT pins runs straight into its own F.Cu pour that ends at M1 or M2. The exposed pad and its 65 thermal vias (0.2 mm drill) tie solid (no thermal relief) into the In1 GND plane and both GND pours, which are the driver's heat path.
- **The ESP32 module is on the right edge** with its antenna hanging 6.3 mm past the board, so the antenna keep-out has no copper under it at all.
- **The buck converter sits on the left edge** beside the battery pads, on the opposite side of the board from the ESP32 antenna. Its hot loop (input cap C4, TPS5430, catch diode D2) fits in an 11 × 10 mm area.
- **The connectors are on the board edges:** J2, J3 and J4 along the front, J5 along the rear. They are side-entry JST-GH, because the lid is 5 mm above the board and a vertical header with its plug stands taller than that.

How the board is built, from netlist to fab files:

```mermaid
flowchart LR
    N["generate_netlist.py<br/>parts, pins, nets"] --> S["generate_schematic.py<br/>.kicad_sch"]
    S --> CS["check_schematic.py"]
    N --> CP["check_pins.py<br/>KiCad library, footprints, firmware"]
    N --> P
    subgraph BB["build_board.py, pcbnew + Freerouting"]
        P["place from PLACE table"] --> PW["hand-laid power copper<br/>motor pours, VM vias"]
        PW --> PL["In1 GND / In2 VBAT planes<br/>55 fan-out vias"]
        PL --> R["Freerouting in rounds<br/>rip-up on a stall"]
        R --> PR["prune router leftovers<br/>each removal checked against connectivity"]
        PR --> F["GND pours, zone fill"]
        F --> D["KiCad DRC"] --> G["gerbers, drill, CPL"]
    end
```

Details, the board rules and the parts to check before ordering: [pcb/README.md](pcb/README.md). Circuit write-up: [docs/design/electronics.md](docs/design/electronics.md).

---

## Firmware

[firmware/](firmware/) runs on the ESP32-S3. The core in `lib/achilles_core` is plain C++ with no Arduino dependency. It holds the CRSF parser, the arming state machine, mixing, the failsafe and the battery logic, and it runs unchanged in the host tests and on the robot. `src/main.cpp` is the hardware glue: UART, LEDC PWM, ADC, watchdog.

```mermaid
stateDiagram-v2
    [*] --> NoLink
    NoLink --> Disarmed: first RC frame
    Disarmed --> Armed: radio arm, physical toggle, weapon stick under 5 %, arm switch cycled since the last link loss
    Armed --> Disarmed: radio arm off or toggle off
    Armed --> Failsafe: no RC frame for 100 ms
    Disarmed --> Failsafe: no RC frame for 100 ms
    Failsafe --> Disarmed: link back (re-arm needs an arm-switch cycle)
```

| Item | Value |
| --- | --- |
| Control loop | 100 Hz, task watchdog 250 ms |
| Radio | CRSF from an ExpressLRS receiver at 420 kbaud, CRC-8 (DVB-S2) checked on every frame |
| Drive | arcade mix, 30 % expo, 70 % steering rate, 3 % deadband, AUX2 inverts for driving upside down. The right motor is reversed because the motors face each other |
| Drive PWM | 20 kHz, 10-bit on IN1 to IN4. Drive/brake: one input of the bridge is held high and the other is PWMed, so each cycle alternates drive (1/0) and high-side slow-decay brake (1/1), and speed tracks duty |
| Weapon | 50 Hz servo pulse, 1000 to 2000 µs. Disarmed with the link up sends 1000 µs; with no link, no pulses at all |
| Failsafe | 100 ms without an RC frame: nSLEEP low, weapon line low |
| Battery | 1 s low-pass on the divider reading; low-battery below 3.5 V/cell with 0.2 V hysteresis |
| Telemetry | CRSF battery frame every 500 ms: pack voltage, drive current from IPROPI1 + IPROPI2, percentage |
| Status LED | slow blink disarmed, solid armed, fast blink no link, double blink low battery, triple blink DRV8262 fault |

| Build | Flash | RAM |
| --- | --- | --- |
| arduino-esp32 3.3.13 (GCC 14.4) | 333,109 B (25 %) | 23,280 B (7 %) |
| arduino-esp32 2.0.17 (GCC 8.4) | 291,317 B (22 %) | 19,696 B (6 %) |

The host suite (`make -C firmware/test/host test`, 1240 checks under ASan and UBSan) covers:
- CRSF framing, CRC, channel unpacking and scaling, and the telemetry frames
- mixing, expo and deadband
- every arming and failsafe transition
- the voltage cap, the battery filter and hysteresis
- the LED patterns

Build and flash steps: [firmware/README.md](firmware/README.md).

---

## Repo map

| Path | What it is |
| --- | --- |
| [cad/](cad/) | Parametric 3D model: [achilles_model.py](cad/achilles_model.py) (parameters and parts) and [gen_cad.py](cad/gen_cad.py) (build and checks). Exports the STEP assembly, the DXF cut set and the report in [cad/out/](cad/out/). How to change it: [cad/README.md](cad/README.md) |
| [pcb/](pcb/) | Control board: netlist source, schematic, pin checks, board builder, KiCad files, DRC report, fab outputs, sourcing |
| [firmware/](firmware/) | ESP32-S3 firmware: host-tested control core, Arduino glue, target build script |
| [docs/design/](docs/design/) | The v3 design: [architecture.md](docs/design/architecture.md), [electronics.md](docs/design/electronics.md), [sizing.md](docs/design/sizing.md), [bom.csv](docs/design/bom.csv), component datasheets |
| [docs/reconstruction.md](docs/reconstruction.md) | v1 and v2 rebuilt from memory and physics |
| [tools/](tools/) | [spinner_sizing.py](tools/spinner_sizing.py) (weapon energy and tip speed) and [render_model.py](tools/render_model.py) (renders media/cad from the model) |
| [media/cad/](media/cad/) | Rendered views of the v3 assembly |

## What's next

1. Order the board from [pcb/fab/](pcb/fab/): gerbers, drill files and the JLCPCB CPL.
2. Quote the DXF cut set at SendCutSend and the hub at a CNC shop.
3. Bench bring-up, in order:
   - the 5 V and 3.3 V rails with no load
   - the drive with the wheels off the ground, and failsafe timing with the transmitter switched off
   - the weapon, with the ESC current limit set on the bench
4. Build v3 and take it back to the next Texas Combat Cup.

---

<!-- TODO: photo of the scorched control board -->
