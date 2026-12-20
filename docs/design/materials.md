# Materials

All cut parts are SendCutSend stock in the thicknesses below. One DXF per
profile is in [cad/out/](../../cad/out/), and quantities are in
[cad/README.md](../../cad/README.md).

## Frame, armor, weapon

| Part | Material | Thickness | Why |
| --- | --- | --- | --- |
| Side rails, uprights, bulkheads, wedge tabs | 6061-T6 | 1/4 in (6.35 mm) | Stiff, light, tappable: the skins and wedges bolt into M3 holes in the plate edges |
| Lid and floor skins | Ti-6Al-4V | 0.040 in (1.02 mm) | Closes the box in shear for 50 g each; dents instead of cracking |
| Wedges (×2, either side of the disk) | Ti-6Al-4V | 0.063 in (1.60 mm) | Ground-scraping 40° front; Ti gives the stiffness of thicker steel at about half the mass |
| Weapon disk | AR500 | 3/16 in (4.76 mm) | Through-hardened, keeps its teeth; heat treat comes with the plate |
| Rear corner bumpers | UHMW | 3/8 in (9.53 mm) | Sacrificial and slick, takes the first hit at the corners |
| Weapon hub + 30T pulley, clamp ring, spacer | 7075-T6 | machined | Clamps the disk with 4× M4 on a 33 mm bolt circle; 698-2RS bearings inside |
| Weapon shaft | ISO 7379 8 mm shoulder bolt, M6 thread | 50 mm shoulder | Dead shaft between the uprights, so the bearings carry the impact and not the motor |

SendCutSend notes, from their material pages: 7075 comes only in 0.125,
0.190 and 0.250 in, so the frame uses 6061. Ti-6Al-4V is stocked from 0.040
to 0.250 in. AR500 is stocked at 0.119, 0.187, 0.250 in and up.

## Wheels

TPU tyres (95A) on nylon hubs, 50.8 mm OD and 12 mm wide, pressed on the
4 mm D-shaft of the gearmotors. They are consumables; print spares.

## Hardware

- **Frame:** M3 × 10 titanium button heads into M3 taps in the 6061 plate
  edges, with threadlocker.
- **Weapon:** 4× M4 steel socket heads plus nylocs on the hub bolt circle, and an
  M6 nyloc on the shaft.
- **Battery:** XT30. The harness feeds the weapon ESC directly and the
  control board through its solder pads.
- **Wire:** silicone-jacket 16 AWG for the battery, 18 AWG for the motors,
  26 AWG for signal.
