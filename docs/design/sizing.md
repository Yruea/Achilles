# Sizing

Computed with [tools/spinner_sizing.py](../../tools/spinner_sizing.py). A saw
blade sits near the solid-disc bound; real stored energy lands in the range
below, closer to the high end because the rim and teeth carry most of the
mass.

## Weapon candidates

| Blade | RPM | Tip speed | Stored energy |
| --- | --- | --- | --- |
| 80 mm / 30 g | 25,000 | 105 m/s (234 mph) | 82 to 164 J |
| 80 mm / 30 g | 20,000 | 84 m/s (187 mph) | 53 to 105 J |
| 100 mm / 45 g | 18,000 | 94 m/s (211 mph) | 100 to 200 J |
| 100 mm / 45 g | 15,000 | 79 m/s (176 mph) | 69 to 139 J |

**Pick: 85 mm blade, ECO II 2306 2400KV on 4S, throttle capped near 25,000
RPM.** That is 82 to 164 J and a 234 mph tip, strong beetleweight territory
with margin under the 45 A ESC. Spin-up from rest takes roughly 137 W average
(about 10 A at 13.5 V); impact spikes are what the ESC and the 4S 70C pack
must eat, and the cap is set on the bench, not on paper.

The 100 mm option trades speed for reach and is the first upgrade if the
80/85 mm bite feels weak at testing.

## Drive

40 mm wheels on a 1000 RPM-class 22mm gearmotor: 2.09 m/s, 4.7 mph. Fast
enough to recover angles against spinners; the exact variant is set once the
BotKits data sheet is in hand (see open items in architecture.md).

Push target: at least 25 N total, which needs grip (TPU tires) and a rear
weight bias near 55/45, not more motor.

## Weapon actuation decision

v3 runs a **fixed-shaft vertical spinner**. The actuated hammer arm
(SawBlaze-style hammer-saw) is the v4 upgrade path: it adds a second actuation
system, roughly 80 to 120 g, and a new failure surface, and the first two
losses were not caused by lacking it. Solve survivability first, add the arm
to a proven chassis.
