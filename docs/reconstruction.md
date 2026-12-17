# Rebuilding Achilles

The original CAD lived on a family computer and is gone. The paper plans are lost too. This file is the plan to reconstruct the design from memory and physics, then carry the post-mortem fixes into a v2.

## What we know

- 3 lb beetleweight, Texas Combat Cup 2024, knocked out in its first match.
- Inspired by BattleBots' Minotaur; the weapon itself is a hammer-saw.
- A rival drum spinner hit the rear and tore through it; the robot split in two and the battery burned.
- Achilles itself carried a hammer-saw weapon.
- The v2 redesign, per my project notes: tougher printing material, a wooden frame shielding the electronics, the battery centered in a low island-shaped chassis, and a hammer-saw weapon. Part orders were double-checked because the budget was spent.
- The battery was mounted at the rear edge of the chassis.
- The chassis was a single printed piece; one crack was the whole structure.
- Armor came from scrapyard metal, spare wood covered the rest when the budget ran out.
- A custom control PCB drove it. The scorched board survived and is on the planning table.
- A v2 rebuild carried the post-mortem fixes into a second match, and lost the same way.
- v2 specifically strengthened the rear, swapped parts for better ones, and carried much stronger control software.

## What is lost

- CAD files (built on a family computer).
- The paper plans.
- The exact electronics list and wiring diagram.

## Reference: Minotaur

Minotaur is the heavyweight drum spinner from Brazil's Team RioBotz, built around their earlier Touro Maximus: a boxy, two-wheeled bot with a heavy drum and small feeder forks ("scoops") at the front to feed opponents into the weapon. The drum is the design: as large a fraction of the robot as possible, with everything else wrapped around it. At 3 lb that scales down to a compact drum bot, same shape of idea, beetle-sized numbers.

Sources: [Minotaur on BattleBots.com](https://battlebots.com/robot/minotaur-s2/), [Minotaur on the BattleBots Wiki](https://battlebots.fandom.com/wiki/Minotaur).

## Plan

1. **Pin the v1 spec from memory.** Work through the open questions below with what is remembered; reconstruct what is missing with design math instead of guesses.
2. **Rebuild the v1 drawing.** Weapon sizing first: the saw blade's mass, radius and RPM give stored energy and tip speed (`tools/spinner_sizing.py` does the math), then drivetrain and battery layout, then CAD.
3. **Design v2 with the post-mortem fixes.** Battery centered with structure all around it, an island-shaped chassis so one crack is not fatal, internals protected, weapon still doing damage.
4. **Design v3 from scratch.** The full design package lives in [docs/design/](design/).
5. **Build.**

## Open questions (v1 memory)

- The hammer-saw: blade diameter and material, motor, RPM, and what drove the hammer swing.
- Drive: motors, wheels, and how the drivetrain was arranged.
- Electronics: receiver, ESC(s), battery chemistry and capacity.
- Chassis: what the print was made in, and what the armor plates actually were.
- What failed first on the control board in the hit.
- Photos of the bot (before or after), the scorched board, or a match video.
- What the whole build cost, roughly.
- How v2 actually went down: the same rear weak point, or a new one? Did the wooden frame and the centered battery hold?
- When the v2 redesign was actually built, and whether it fought more than once.
