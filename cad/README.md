# CAD · Achilles v3, rev 1.0

A 3 lb vertical spinner built like an NHRL beetle: bolted 6061 box frame,
Ti skins and wedges, a 100 mm AR500 disk on a dead shaft, belt drive.

The whole robot is code. There is no hand-edited CAD file: you change a number
in [achilles_model.py](achilles_model.py), run [gen_cad.py](gen_cad.py), and it
rebuilds every part, the STEP, the cut set, the report and the checks.

## Run it

```bash
pip install build123d ezdxf matplotlib numpy pillow
```

```bash
python3 cad/gen_cad.py
```

```bash
python3 tools/render_model.py all
```

| Command | What it does | Time |
| --- | --- | --- |
| `gen_cad.py` | STEP, DXFs, report and every check, including pairwise interference | about 15 s |
| `gen_cad.py --fast` | the same without the interference pass | about 12 s |
| `render_model.py all` | renders `media/cad/` stills and `turntable.gif` from the model (`stills`, `turntable` or `preview` for one set) | about 4 min |

It was built with build123d 0.15 on Python 3.13. `gen_cad.py` exits non-zero
on any failed check, and [out/report.md](out/report.md) says which one.

Outputs in `cad/out/`:
- `achilles_v3_rev1-0.step`: the full assembly, one named solid per part. It
  opens in Fusion, Onshape, SolidWorks or FreeCAD.
- one DXF per cut plate, named `<part>_<material>_<thickness in mils>in.dxf`
- `cutset_preview.png`: every DXF drawn to scale
- `report.md`: envelope, mass table, CG, weapon energy, clearances, checks

## Checks

All of them must pass. The current result is in [out/report.md](out/report.md).

| Check | Rule | Rev 1.0 |
| --- | --- | --- |
| Interference | no part pair shares more than 1 mm³, except the intended press fits in `ALLOWED` (gen_cad.py) | none across 100 parts |
| Mass | at least 50 g under the 1360.8 g limit, including a 45 g wiring allowance | 1309 g, 52 g margin |
| CG | between the tyre contact and the nose, within 8 mm of the centre line | x -1.7, y +1.7, z 30.6 mm |
| Disk | at least 1.5 mm off the floor, swept circle at least 3 mm clear of the front bulkhead | 2.0 mm, 12.0 mm |
| Belt | the stock belt (`BELT_STOCK`) fits inside the motor-slot adjustment (`MOTOR_SLOT`) | 178.8 mm modelled, slots reach 177.3 to 180.3, 180-3M-9 fits |
| Lid over the PCB | tallest part in `PCB_BLOCKS` under the lid gap | L1 4.5 mm under 5.0 mm |

## Changing the model

### How the file is laid out

[achilles_model.py](achilles_model.py) reads top to bottom:

1. **Parameters:** every dimension that matters, in mm.
2. **Helpers:** profile extrusion, rounded windows, slots, cylinders.
3. **One function per part:** `side_rail()`, `upright()`, `weapon_disk()`, `gearmotor()` and so on.
4. **`build_parts()`:** puts them all in one list with material, mass source, group and DXF name.

Axes: +X right, +Y forward (the weapon end), +Z up. The origin is on the floor
under the centre line. Plates are drawn as flat 2D profiles and extruded, so
each cut plate is exactly its DXF.

### The parameters

| To change | Edit | What follows it | Watch |
| --- | --- | --- | --- |
| Plate thickness | `T_RAIL`, `T_LID`, `T_WEDGE`, `T_DISK`, `T_BUMPER` | every plate, the screw lengths in the stack, DXF names and stock labels | mass margin. `T_LID` is the lid and the floor |
| Frame width | `RAIL_X_IN` (inner face of the rails) | lid, floor, bulkheads, wheel position, track width | CG lateral check; the battery and gearmotors must still fit between the rails |
| Frame length | `Y_REAR` (rear end of the rails) | rails, lid, floor, rear bulkhead, bumpers | `WHEEL_Y` and the tyre-to-bumper gap (in the report) |
| Frame height | `Z_RAIL_TOP` | rails, uprights, bulkheads, lid height, PCB height | lid gap over the board; tyres must stay taller than the lid to drive inverted |
| Wedge | `WEDGE_DEG`, `Y_RAIL_TOP_END` | nose position `Y_NOSE`, wedge plates, CG support base | interference with the disk forks |
| Disk size | `DISK_R`, `T_DISK` | disk, energy, clearances | disk-to-floor and bulkhead checks; `SHAFT_Z` may need to rise with `DISK_R` |
| Disk shape | `weapon_disk()`: tooth count, scallops, kidney windows | inertia and energy in the report | keep at least 3 mm of web around each `HUB_BCD` hole |
| Weapon shaft | `SHAFT_Y`, `SHAFT_Z`, `SHAFT_D`, `BRG_OD` | uprights, hub, bearings, belt centre distance | belt check |
| Weapon motor | `WM_KV`, `V_PACK`, `WM_Y`, `WM_Z`, `WM_R`, `WM_LEN`, `WM_PAT` | motor body, upright holes and slots, belt, rpm and energy | belt check; interference with the battery and side rail |
| Belt ratio | `PULLEY_SM_T`, `PULLEY_LG_T`, `BELT_STOCK`, `MOTOR_SLOT` | pulleys, belt length, disk rpm | pick a stock belt length inside the slot range the report prints |
| Wheels | `WHEEL_D`, `WHEEL_W`, `WHEEL_Y` | tyres, hubs, gearmotor position, CG support base | tyre top above lid (invertible), tyre-to-bumper gap |
| Gearmotor | `GM_BODY`, `GM_TERM`, `GM_SHAFT`, `GM_PCD` | motor bodies and the rail holes | interference with the battery cradle |
| Battery | `BATT` (size), `BATT_Y`, and `mass_g=87.0` in `build_parts()` | battery, cradle | CG |
| Board | `PCB_W`, `PCB_H`, `PCB_Y`, `PCB_TOP_Z`, `PCB_HOLES`, `PCB_BLOCKS`, `PCB_LED_X/Y` | board, standoffs, lid holes for the LEDs | see "The board and the model" below |
| Bought-part mass | the `mass_g=` values in `build_parts()` | mass and CG | use the catalogue mass of what you will actually buy |
| Class or margin | `CLASS_LIMIT_G`, `MARGIN_G`, the `misc` allowance in gen_cad.py | mass check | |

Run `gen_cad.py` after each change; it takes seconds. If the report fails,
it names the check. Fix the geometry, not the check. Re-render once
you're happy.

### What a change does (tried on rev 1.0)

Each line is one parameter changed from rev 1.0, then a full `gen_cad.py` run.

| Change | Result |
| --- | --- |
| `T_RAIL = 0.1875 * IN` (3/16 in frame plate) | PASS, 1213 g (148 g margin). The DXFs are renamed `*_0187in.dxf` |
| `T_LID = 0.032 * IN` (thinner Ti skins) | PASS, 1289 g (71 g margin) |
| `DISK_R = 54.0` (108 mm disk) | 279 to 315 J, but FAIL: the disk hits the floor and the margin drops to 10 g. Raise `SHAFT_Z` and find 40 g elsewhere |
| `WHEEL_D = 2.25 * IN` | FAIL: the tyres hit the rear bumpers, the raised gearmotors hit the control board, and the margin drops to 37 g. Move `WHEEL_Y` forward and lower `PCB_TOP_Z`, or keep 2 in wheels |
| `RAIL_X_IN = 64.0` (8 mm wider) | FAIL: margin 31 g |
| `Y_REAR = -90.0` (7 mm longer) | FAIL: margin 34 g |
| `BATT_Y = -10.0` (battery 14 mm forward) | FAIL: the battery hits the front bulkhead, both uprights and the weapon motor |
| `BELT_STOCK = 186.0` | FAIL: outside the 177.3 to 180.3 mm slot range |
| `REV = "1.1"` | PASS, writes `achilles_v3_rev1-1.step` |

### Adding or replacing a part

1. **Write a function that returns the solid.** For a flat cut part, also return its 2D face. Use the helpers: `profile_x`/`profile_z` extrude a profile, `win()` cuts a window with rounded corners (no sharp internal corners to start cracks), `circ()` cuts a hole.
2. **Add it to `build_parts()` as a `Part`:**
   - `name`: unique, and used in the STEP
   - `material`: a render key from `MATS` in [tools/render_model.py](../tools/render_model.py)
   - either `density` (a `DENS` key, computed from volume) or `mass_g` (catalogue)
   - `group`: weapon, chassis, drive, power, electronics, armor or hardware
   - for a cut plate: `dxf=face`, `dxf_name`, `stock` and `qty`. Set `qty=0` on the mirrored copy so the cut list doesn't count it twice.
3. **If it is meant to touch another part with volume** (a press fit, a shaft in a bore), add the pair to `ALLOWED` in gen_cad.py. Face-to-face contact has zero volume and needs nothing.
4. **Run the full `gen_cad.py`.**

### Starting a new revision

Set `REV` at the top of achilles_model.py (for example `"1.1"`). The STEP
name (`achilles_v3_rev1-1.step`) and the render names (`v3_rev11_*.png`)
follow it. Then:

- **Clean up:** delete the old STEP and renders, so the repo holds one
  revision.
- **Fix links:** update the file names in the [main README](../README.md) and
  the headings here.
- **Update the numbers the docs quote from the report:** the model table in
  the main README, the mass budget in
  [architecture.md](../docs/design/architecture.md), the weapon numbers in
  [sizing.md](../docs/design/sizing.md), and the masses in
  [bom.csv](../docs/design/bom.csv).
- **Re-check weapon energy:** after a disk change, run
  `python3 tools/spinner_sizing.py --inertia-kgmm2 <I from the report>`.

### The board and the model

The control board is laid out by [pcb/build_board.py](../pcb/build_board.py).
The model only carries what the frame needs to know about it:

- **Outline and standoffs:** `PCB_W` × `PCB_H` and `PCB_HOLES`, matching the
  board outline and the 54 × 39 mm M2.5 hole grid.
- **Part envelopes:** `PCB_BLOCKS`, the tall parts (KiCad x, y, size,
  height), copied from `PLACE`. They feed the lid-gap check.
- **LED holes:** `PCB_LED_X/Y`, the lid holes over LED2 and LED1.

Move a part in `PLACE` and the matching `PCB_BLOCKS` line (or the LED holes)
has to move with it. KiCad coordinates start at the board's forward-left
corner, with y running toward the rear; `kc()` in `pcb_assembly()` converts
them.

## Cut set (SendCutSend)

| File | Material | Thickness | Qty |
| --- | --- | --- | --- |
| side_rail_6061_0250in.dxf | 6061-T6 | 0.250 in | 2 |
| upright_L_6061_0250in.dxf | 6061-T6 | 0.250 in | 1 |
| upright_R_6061_0250in.dxf | 6061-T6 | 0.250 in | 1 |
| bulkhead_front_6061_0250in.dxf | 6061-T6 | 0.250 in | 1 |
| bulkhead_rear_6061_0250in.dxf | 6061-T6 | 0.250 in | 1 |
| wedge_tab_6061_0250in.dxf | 6061-T6 | 0.250 in | 2 |
| lid_ti64_0040in.dxf | Ti-6Al-4V | 0.040 in | 1 |
| floor_ti64_0040in.dxf | Ti-6Al-4V | 0.040 in | 1 |
| wedge_ti64_0063in.dxf | Ti-6Al-4V | 0.063 in | 2 |
| rear_bumper_uhmw_0375in.dxf | UHMW | 0.375 in | 2 (flip one) |
| weapon_disk_ar500_0187in.dxf | AR500 | 0.187 in | 1 (+1 spare) |

**Tapping and drilling:**
- **Face taps:** the M3 taps in the rails, uprights and bulkheads are 2.5 mm
  holes in the DXF. SendCutSend's tapping service or a hand tap finishes them.
- **Edge taps:** the skins bolt into the plate edges with M3 × 10 Ti button
  heads. These taps are drilled after cutting, at the positions in the STEP.
- **Motor pocket:** the left upright needs a 30 mm × 4 mm pocket milled on its
  outer face for the motor base.

The weapon hub (30T pulley, 698 bearing seats, 4× M4 on a 33 mm bolt circle),
clamp ring and spacer are turned or milled parts: send their STEP bodies to a
CNC shop.

## Before ordering

- Check the Avenger 2810 shaft against the 24T pulley bore, and the motor's
  M3 19 × 19 mount pattern against the slotted holes in the left upright.
- Measure the BotKits gearmotor (Ø22, 4 × M2 on an 18 mm PCD) against the rail
  holes. The model follows the PDF in docs/design/datasheets/.
- Weigh the bought parts and update their `mass_g`: the margin is 52 g, and
  real parts often come in heavier than their catalogue mass.
