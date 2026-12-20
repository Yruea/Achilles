# Sizing

Weapon numbers come from the CAD model ([cad/out/report.md](../../cad/out/report.md)):
mass and inertia are computed from the solids, not estimated. Check them with
[tools/spinner_sizing.py](../../tools/spinner_sizing.py):

```bash
python3 tools/spinner_sizing.py --mass-g 203 --radius-mm 50 --rpm 11177 --inertia-kgmm2 295
```

## Weapon

Vertical disk: AR500, 3/16 in (4.76 mm), 100 mm OD, two teeth, kidney windows
inside the bolt circle. Belt drive from a BrotherHobby Avenger 2810 1180 KV
outrunner. HTD 3M, 9 mm wide, 24T on the motor and 30T on the hub, a 1.25:1
reduction. The motor sits behind the disk, away from the impact face.

| Quantity | Value |
| --- | --- |
| Disk mass | 203 g |
| Spinning inertia (disk + hub + pulley) | 295 kg mm² |
| Motor speed, loaded (1180 KV × 14.8 V × 0.80 to 0.85) | 13,970 to 14,840 rpm |
| Disk speed | 11,180 to 11,880 rpm |
| Tip speed | 59 to 62 m/s (131 to 139 mph) |
| Stored energy | **202 to 228 J** |

That is above the old 85 mm saw blade's 82 to 164 J estimate, and it is in
a solid steel disk that cannot shed carbide teeth. The disk dropped from
1/4 in to 3/16 in to keep the mass margin. If the teeth bend in testing,
the first fix is the 1/4 in disk (+67 g), and that weight has to come out
somewhere else first.

Spin-up, rough: the motor's torque constant is 60 / (2π × 1180) =
8.1 mN·m/A. At a 40 A ESC current limit that is 0.32 N·m, or 0.41 N·m at the
disk. Full speed then takes about 1 s at constant torque. Allow 1.5 to 2.5 s
once back-EMF tapers the current. Set the current limit on the bench.

## Drive

2× BotKits RP-GM-22-12V780 (730 rpm no-load, 0.265 N·m stall, 4.9 A stall
at 12 V). They drive 50.8 mm TPU tyres directly. The firmware caps the average
motor voltage at 12.6 V on the 4S pack (duty = 12.6 / V_bat).

| Quantity | Value |
| --- | --- |
| No-load speed at 12.6 V | 2.0 m/s (4.5 mph) |
| Stall force at the tyres, both motors | 22 N |
| Normal force on the tyres (57 % of 1.31 kg) | 7.3 N |
| Traction limit at μ ≈ 1 | about 7 N |

Pushing is **traction-limited, not torque-limited**: the motors can spin
the tyres under load. So the drive is tuned for speed and control, not for
pushing matches. More torque would not help, and more weight on the tyres
costs margin. The DRV8262 regulates current at 6.43 A per bridge and
its over-current protection sits at 8 A minimum, both above the 4.9 A stall
current, so a stalled motor keeps full torque (TI SLVSFV5C).

## Weapon actuation decision

v3 runs a fixed-shaft vertical spinner. The actuated hammer arm
(hammer-saw style) stays on the v4 list. It adds a second actuation system,
roughly 80 to 120 g, and a new failure surface, and the 52 g margin has no
room for it.
