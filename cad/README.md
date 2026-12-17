# CAD · Achilles v3, rev 0.1

Regenerate everything with `python3 cad/gen_cad.py` (needs `ezdxf` and
`build123d`). Units are millimeters.

## Cut set (upload each DXF to SendCutSend)

| File | Material | Thickness | Qty |
| --- | --- | --- | --- |
| deck_uhmw_375in.dxf | UHMW | 3/8 in | 1 |
| rear_wall_uhmw_375in.dxf | UHMW | 3/8 in | 1 |
| side_rail_uhmw_375in.dxf | UHMW | 3/8 in | 2 |
| front_wedge_ar500_0048in.dxf | AR500 | 0.048 in | 1 |

The wedge is cut flat and mounted at the wedge angle, not bent.

## Rev 0.1 status

- Envelope only: panels, hole grid, battery strap slots, and the assembly
  STEP (`achilles_v3_rev0-1.step`, opens in Fusion) sized from the design
  package in docs/design/.
- M3 hole positions are placeholder until they are checked against the
  BotKits 22mm gearmotor drawing; do not order cuts before that check.
- Next rev: motor mount plate for the EMAX 2306, blade shroud, PCB cavity,
  and the wedge positioned against the real blade plane.
