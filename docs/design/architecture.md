# Architecture

## Thesis

v1 and v2 died the same way: a horizontal spinner found the rear and tore
through armor into structure. v2 hardened the rear and still died, so the
problem was never one weak spot. The bot carried structure it could not afford
to lose. v3 inverts that:

- **Armor is cheap and replaceable.** Bolted UHMW panels and an AR500 wedge,
  re-cut for $10 to $20 between matches.
- **Structure is minimal.** A 6061 skeleton that holds drivetrain, weapon and
  battery; it is the only part that must survive.
- **The battery never sits at an edge again.** Centered, strapped, enclosed on
  all sides.
- **Agility over armor thickness.** A low, narrow 2WD bot that keeps the blade
  facing the opponent beats a heavy bot that cannot turn fast enough.

## Layout

Footprint about 150 x 130 mm, height about 70 mm.

```mermaid
flowchart LR
    subgraph front
      W[AR500 wedge 1.22mm] --> B[85mm carbide blade, vertical]
      B --> M[ECO II 2306 2400KV under deck]
    end
    subgraph center
      BAT[CENTER: 4S 650mAh, strapped] 
      PCB[Control PCB: ESP32-S3, drive H-bridges, 5V buck]
    end
    subgraph rear
      D1[22mm gearmotor L] 
      D2[22mm gearmotor R]
      RW[UHMW rear wall 9.5mm]
    end
    M --> ESC[45A AM32 weapon ESC]
    ESC --> BAT
    D1 --> PCB
    D2 --> PCB
    PCB --> BAT
```

## Mass budget (class limit 1361 g)

| Subsystem | Item | g |
| --- | --- | --- |
| weapon | blade (85 mm carbide) | 30 |
| weapon | shaft, hub, bearings | 40 |
| weapon | motor (ECO II 2306) | 33 |
| weapon | mount + shroud | 70 |
| weapon | ESC + wires | 12 |
| drive | 2x BotKits 22mm (alu gearbox) | 146 |
| drive | wheels, skids | 45 |
| power | CNHL 4S 650 mAh | 87 |
| power | strap, padding | 12 |
| chassis | UHMW deck 150 x 130 x 9.5 | 181 |
| chassis | UHMW rear wall | 55 |
| armor | AR500 wedge 150 x 84 x 1.22, blade notch | 99 |
| armor | UHMW side rails | 60 |
| skeleton | 6061 standoffs / rails | 60 |
| electronics | PCB, RX, wiring, connectors | 45 |
| misc | fasteners, velcro, hardware | 50 |
| **total** | | **992** |

369 g of margin. Expected to absorb blade growth, a heavier battery, and
hardware surprises; the build target is under 1250 g at weigh-in.

## Failure-mode table

| How v1/v2 died | What v3 does |
| --- | --- |
| Rival drum spinner hit the rear and tore through | 9.5 mm UHMW rear wall plus side rails, no cavity behind the rear wall, battery centered |
| One-piece printed chassis: one crack ended the match | Bolted modular panels on a 6061 skeleton; any panel unbolts |
| Scorched control PCB, exposed wiring | PCB in a foam-lined cavity, conformal coated, strain relief on every wire, hardware pull-downs so a dead MCU cannot drive |
| Budget gone by the rebuild | BOM $264.96 all-in against a $300 cap; spare armor ordered with the first cut |

## Open items

- BotKits 22mm data: confirm the RPM variant, stall torque and stall current
  before finalizing the drive H-bridge and wheel size.
- SendCutSend quotes on the DXF set (deck, walls, wedge).
- Blade RPM cap set on the bench against the ESC current limit, not on paper.
