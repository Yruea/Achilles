# Architecture

## Thesis

v1 and v2 died the same way: a spinner found the rear and tore
through armor into structure. v2 hardened the rear and still died, so the
problem was never one weak spot. The bot carried structure it could not
afford to lose. v3 inverts that:

- **The structure is a box frame, not a shell.** 1/4 in 6061 side rails and
  bulkheads, bolted (M3 tapped into the plate edges), with 0.040 in Ti-6Al-4V
  top and bottom skins. A hit loads plates, not a printed part.
- **Armor is bolt-on and cheap.** Ti wedges, UHMW rear corner bumpers, and
  the skins themselves can all be replaced between matches.
- **The battery never sits at an edge again.** It sits mid-frame in a TPU
  cradle, behind the weapon uprights and ahead of the drive. Plate is on all
  sides of it.
- **The weapon is the armor up front.** A 100 mm AR500 vertical disk on a
  dead 8 mm shaft between two 1/4 in uprights. The belt drive keeps the
  motor out of the impact path.

## Layout

Envelope 204.5 × 164.7 × 102.4 mm (rear bumper to disk tip, over the tyres,
floor to disk top). The chassis lid is at 45 mm and the tyres are 50.8 mm,
so it drives inverted.

```mermaid
flowchart LR
    subgraph front
      W[Ti wedges 40 deg, 0.063 in] --> D[100 mm AR500 disk, 8 mm dead shaft]
      D --> UP[6061 uprights 1/4 in, 698 bearings in the hub]
      UP --> BELT[HTD 3M belt 24T:30T]
      BELT --> WM[Avenger 2810 1180 KV]
    end
    subgraph middle
      BAT[4S 650 mAh in TPU cradle]
      SW[power switch + arm toggle through the lid]
    end
    subgraph rear
      PCB[control PCB on standoffs under the lid]
      GM[2x 22 mm gearmotors, 50.8 mm tyres]
      BUMP[UHMW rear corner bumpers]
    end
    WM --> ESC[45 A AM32 ESC] --> BAT
    GM --> PCB --> BAT
```

The CAD model is [cad/achilles_model.py](../../cad/achilles_model.py). The
STEP file, DXF cut set and the checks (interference, mass, CG, clearances)
come from [cad/gen_cad.py](../../cad/gen_cad.py). The current result is in
[cad/out/report.md](../../cad/out/report.md).

## Mass budget (class limit 1361 g)

Computed from the solids (6061 2.70, Ti-6Al-4V 4.43, AR500/steel 7.85,
7075 2.81, UHMW 0.94, TPU 1.21, nylon 1.14 g/cm³). Bought parts use their
catalogue mass.

| Group | g |
| --- | --- |
| weapon (disk, motor, uprights, hub, shaft, bearings, belt) | 477 |
| chassis (rails, bulkheads, Ti skins, wedges) | 390 |
| drive (gearmotors 2× 82 g, tyres, hubs) | 213 |
| power (battery, cradle) | 96 |
| electronics (PCB, ESC, RX, switches) | 40 |
| armor (UHMW rear bumpers) | 27 |
| hardware (40 M3 Ti button heads) | 20 |
| wiring, connectors, nylocs, tape (allowance) | 45 |
| **total** | **1309** |

Margin is **52 g**. The build target is under 1340 g at weigh-in, so up to
30 g can go to fasteners and wire that the model does not see. If weigh-in
runs over, trim the lid and floor lightening first.

## Failure-mode table

| How v1/v2 died | What v3 does |
| --- | --- |
| Rival drum spinner hit the rear and tore through | 1/4 in 6061 rear bulkhead and rails behind 3/8 in UHMW corner bumpers; nothing soft at the back edge |
| One-piece printed chassis: one crack ended the match | Bolted plate frame: rails, bulkheads, skins and wedges each unbolt and are re-cut from DXF |
| Battery at the edge | Battery mid-frame in a TPU cradle with plate on all sides |
| Scorched control PCB, exposed wiring | PCB under the Ti lid on standoffs, 4-layer with inner ground and battery planes. Hardware pull-downs and an AND-gated weapon signal mean a dead MCU cannot drive or spin up |
| Budget gone by the rebuild | Priced BOM in [bom.csv](bom.csv); armor parts re-cut cheaply from the DXF set |

## Open items

- Quote the DXF set at SendCutSend (Ti and AR500 prices move).
- Confirm the Avenger 2810 shaft diameter against the 24T pulley bore before
  ordering pulleys.
- Bench-set the weapon ESC current limit and check the spin-up time.
