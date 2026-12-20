# v3 design package

Designed from scratch on Dec 17, 2026. Nothing here reuses v1 or v2 parts; both
prior builds died the same way, so v3 changes the philosophy, not just the parts.

| Doc | What it holds |
| --- | --- |
| [architecture.md](architecture.md) | Design thesis, layout, mass budget, failure-mode table |
| [materials.md](materials.md) | Chassis, armor, blade, wheels: materials and sourcing |
| [electronics.md](electronics.md) | Power architecture, control board rev B, pin map, failsafes |
| [sizing.md](sizing.md) | Weapon and drive math, run through tools/spinner_sizing.py |
| [bom.csv](bom.csv) | Parts list, prices, links, masses |

The build files live next to the docs: mechanical model in [cad/](../../cad/),
control board in [pcb/](../../pcb/), firmware in [firmware/](../../firmware/).

Open decisions live at the bottom of each doc. Prices in bom.csv came from
search snapshots and must be re-checked at order time.
