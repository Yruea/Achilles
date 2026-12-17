# CAD · Achilles v3, rev 0.3

Regenerate everything with `python3 cad/gen_cad.py` (needs `ezdxf` and
`build123d`). Units are millimeters.

## Cut set (upload each DXF to SendCutSend)

| File | Material | Thickness | Qty |
| --- | --- | --- | --- |
| deck_uhmw_375in.dxf | UHMW | 3/8 in | 1 |
| rear_wall_uhmw_375in.dxf | UHMW | 3/8 in | 1 |
| side_rail_uhmw_375in.dxf | UHMW | 3/8 in | 2 |
| front_wedge_ar500_0048in.dxf | AR500 | 0.048 in | 1 |
| motor_mount_6061_0187in.dxf | 6061 | 3/16 in | 1 |
| blade_shroud_uhmw_375in.dxf | UHMW | 3/8 in | 1 |

The wedge is cut flat and mounted at the wedge angle, not bent.

## Rev 0.2 status

- Deck, rear wall, side rails, AR500 wedge, plus rev 0.2's weapon motor mount and rev 0.3's shroud posts
  plate (EMAX 2306 base-mount pattern, bell clearance bore, standoff holes,
  wire pass slot), blade shroud cap, and the four M2.5 PCB mounting holes on
  the deck (54 x 39 mm grid).
- Assembly STEP `achilles_v3_rev0-3.step` (opens in Fusion) includes motor and
  blade placeholders: 85 mm blade, shaft 46 mm up, blade bottom 3.5 mm off the
  ground, top at 88.5 mm. The shroud floats at that height until rev 0.3 adds
  its standoff posts.
- Hole positions are placeholder until checked against the BotKits
  RP-GM-22-12V780 drawing (docs/design/datasheets/) and the EMAX 2306 drawing;
  do not order cuts before that check.
- Rev 0.3: shroud posts, mount position vs the real 2306 drawing, PCB cavity
  details.
