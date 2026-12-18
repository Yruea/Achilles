# Achilles: 3 lb Combat Robot

![Achilles v3, isometric](media/cad/v3_rev04_iso.png)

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

v1 and v2 died the same way: a horizontal spinner found the rear and tore through armor into structure. v2 hardened the rear and still died, so the problem was never one weak spot. The bot carried structure it could not afford to lose. **v3 inverts that:**

- **Armor is cheap and replaceable.** Bolted UHMW panels and an AR500 wedge, re-cut for $10 to $20 between matches.
- **Structure is minimal.** A 6061 skeleton that holds drivetrain, weapon and battery; it is the only part that must survive.
- **The battery never sits at an edge again.** Centered, strapped, enclosed on all sides.
- **Agility over armor thickness.** A low, narrow 2WD bot that keeps the blade facing the opponent beats a heavy bot that cannot turn fast enough.

### The model

| | |
|---|---|
| Footprint | about 150 x 130 mm, height about 70 mm |
| Weapon | 85 mm carbide saw blade, vertical spinner, ECO II 2306 2400KV on 4S, throttle capped near 25,000 RPM |
| Weapon energy | 82 to 164 J stored, 234 mph tip speed at the cap |
| Drive | 2x BotKits 22 mm planetary gearmotors, 40 mm wheels, about 1.6 m/s on 4S with the firmware duty cap |
| Power | CNHL 4S 650 mAh 70C on XT30, 30 A blade fuse |
| Mass | 1025 g built against the 1361 g class limit, 336 g of margin, weigh-in target under 1250 g |
| Budget | $268.96 all-in against a $300 cap, spare armor ordered with the first cut |

| Isometric | Top |
|---|---|
| ![isometric](media/cad/v3_rev04_iso.png) | ![top](media/cad/v3_rev04_top.png) |
| **Side, blade** | **Front wedge** |
| ![side](media/cad/v3_rev04_side_blade.png) | ![front](media/cad/v3_rev04_front_wedge.png) |

The full 3D model is [cad/out/achilles_v3_rev0-4.step](cad/out/achilles_v3_rev0-4.step), modeled in build123d by [cad/gen_cad.py](cad/gen_cad.py) and regenerable with one command.

### How every death mode is answered

| How v1/v2 died | What v3 does |
| --- | --- |
| Rival drum spinner hit the rear and tore through | 9.5 mm UHMW rear wall plus side rails, no cavity behind the rear wall, battery centered |
| One-piece printed chassis: one crack ended the match | Bolted modular panels on a 6061 skeleton; any panel unbolts |
| Scorched control PCB, exposed wiring | PCB in a foam-lined cavity, conformal coated, strain relief on every wire, hardware pull-downs so a dead MCU cannot drive |
| Budget gone by the rebuild | BOM $264.96 all-in against a $300 cap; spare armor ordered with the first cut |

### The cut set

Laser- and waterjet-ready DXFs, one file per panel, in [cad/out/](cad/out/):

| Part | Material | File |
| --- | --- | --- |
| Deck | UHMW, 3/8 in | [deck_uhmw_375in.dxf](cad/out/deck_uhmw_375in.dxf) |
| Rear wall | UHMW, 3/8 in | [rear_wall_uhmw_375in.dxf](cad/out/rear_wall_uhmw_375in.dxf) |
| Side rails | UHMW, 3/8 in | [side_rail_uhmw_375in.dxf](cad/out/side_rail_uhmw_375in.dxf) |
| Blade shroud | UHMW, 3/8 in | [blade_shroud_uhmw_375in.dxf](cad/out/blade_shroud_uhmw_375in.dxf) |
| Front wedge | AR500, 0.048 in | [front_wedge_ar500_0048in.dxf](cad/out/front_wedge_ar500_0048in.dxf) |
| Motor mount | 6061, 0.187 in | [motor_mount_6061_0187in.dxf](cad/out/motor_mount_6061_0187in.dxf) |

### The numbers behind the weapon

[sizing.md](docs/design/sizing.md) computes stored energy and tip speed with [tools/spinner_sizing.py](tools/spinner_sizing.py). The blade pick, motor, RPM cap, ESC headroom and the drive speed and push numbers all come out of that file, and the 100 mm blade is the first upgrade if the bite feels weak at testing.

---

## Control board

The robot's brain is a custom PCB, designed as code: a Python pipeline generates the schematic, checks the placement, autoroutes the board and writes a KiCad file.

![Control board layout](pcb/layout_preview.png)

- **Stack:** ESP32-S3 module driving a DRV8262 dual H-bridge (6 A class, sized for the 4.9 A stall of the BotKits motors) with a TPS5430-class 5 V buck and 3.3 V LDO for logic. 60 x 45 mm, 2-layer, 2 oz copper, one board does drive and weapon control.
- **Safety in hardware:** 10k pull-downs on every H-bridge input and the weapon ESC signal, so a crashed MCU cannot move the bot. CRSF link loss over 100 ms zeroes all outputs. The weapon signal is gated behind an arm switch. Full write-up in [docs/design/electronics.md](docs/design/electronics.md).
- **Pipeline:** [generate_schematic.py](pcb/generate_schematic.py) writes the KiCad schematic, [generate_netlist.py](pcb/generate_netlist.py) derives the netlist, [check_placement.py](pcb/check_placement.py) verifies clearances and mounting holes, [generate_layout.py](pcb/generate_layout.py) + [router.py](pcb/router.py) place and route, and [render_preview.py](pcb/render_preview.py) renders the board above from the committed KiCad file.
- **Sourcing:** every part has a JLCPCB part number checked against stock and price, in [pcb/footprints.md](pcb/footprints.md) and [pcb/net_table.md](pcb/net_table.md).

**Routing status:** the autorouter closes 53 of 71 route legs. The 18 still open print with their reasons (blocked pads, unreachable goals) when you run the layout generator; the next step is a manual routing pass in KiCad on those legs before sending the board to fab.

---

## Repo map

| Path | What it is |
| --- | --- |
| [cad/](cad/) | Parametric 3D model ([gen_cad.py](cad/gen_cad.py), build123d) and exports: STEP assembly plus the DXF cut set in [cad/out/](cad/out/) |
| [pcb/](pcb/) | Control board: schematic, netlist, placement checker, autorouter, KiCad files, part sourcing |
| [docs/design/](docs/design/) | The v3 design: [architecture.md](docs/design/architecture.md), [electronics.md](docs/design/electronics.md), [sizing.md](docs/design/sizing.md), [bom.csv](docs/design/bom.csv), component datasheets |
| [docs/reconstruction.md](docs/reconstruction.md) | v1 and v2 rebuilt from memory and physics |
| [tools/](tools/) | [spinner_sizing.py](tools/spinner_sizing.py), the weapon energy and tip speed calculator |
| [media/cad/](media/cad/) | Rendered views of the v3 assembly |

## What's next

- Close the 18 open route legs by hand in KiCad, then send the control board to fab.
- Quote the DXF cut set (deck, walls, wedge) and order spares with the first cut.
- Bench-test the weapon: set the RPM cap against the ESC current limit, not on paper.
- Firmware: ExpressLRS receiver on the ESP32-S3, drive mixing, expo, telemetry, weapon gating.
- Build v3 and take it back to the next Texas Combat Cup.

---

<!-- TODO: photo of the scorched control board -->
