# Achilles: 3 lb Combat Robot

My first combat robot. I designed, wired and built it for the 3 lb class at the **Texas Combat Cup 2024**. It was split open in its first match. I rebuilt it with everything the loss taught me, and the rebuild went down the same way.

I kept its scorched control board on my planning table. This repo is the post-mortem: what I built, how it failed, and what I design differently now.

<!-- TODO: photo of Achilles before the match -->
<!-- ![Achilles](media/achilles.jpg) -->

---

## The build

| | |
|---|---|
| Weight class | 3 lb beetleweight |
| Weapon | Hammer-saw <!-- TODO: blade diameter, material, motor, RPM --> |
| Drive | <!-- TODO: motors, wheels --> |
| Electronics | Custom control PCB, brushed ESCs, hobby radio <!-- TODO: receiver, ESC, battery --> |
| Frame / armor | One-piece 3D printed chassis, armor from scrapyard metal <!-- TODO: print material, armor alloy --> |
| Budget | Scrapyard metal and spare wood when the money ran out |

<!-- TODO: wiring diagram or a photo of the open chassis -->

## The match

It went one round. A rival drum spinner caught Achilles' rear and tore through it: the battery sat at the back edge, and the chassis was a single printed piece, so when it cracked, everything went with it. Through the scuffed polycarbonate wall of the arena I watched it lie in two pieces, smoke coming off where the battery used to be.

<!-- TODO: match video if one exists; confirm the details above -->

## What broke, and why

- **The battery had no armor behind it.** It rode at the back edge of the chassis, so one clean rear hit reached it directly.
- **The chassis was one piece.** A monolithic printed shell means one crack anywhere is the whole structure gone.
- <!-- TODO: what failed first on the board, and what else did the hit take out? -->

## The rebuild (v2)

I rebuilt it with every lesson from the first loss: a tougher printing material, a wooden frame shielding the electronics, the battery centered in a low island-shaped chassis, and the same hammer-saw. I also strengthened the rear specifically, swapped parts for better ones, and beefed up the control software so the drive answered me faster. Part orders were double-checked, because the budget was already gone.

Then it lost the same way.

<!-- TODO: how did v2 go down? What did the fixes actually buy, and what got through anyway? -->

## What I do differently now

- I start a design by asking **where it will break**, then design around that point first.
- Battery in the center, where there is structure all around it.
- Island-shaped chassis: sections that fail on their own instead of taking the whole robot with them.
- Protect the internals; the weapon still has to do damage.
- Tougher printing material for the chassis, and a wooden frame shielding the electronics.
- A hammer-saw weapon, so the redesign could still hit back.
- Checked every part order twice: the budget was already gone by the rebuild.
- When the fixes don't hold, find out why before redesigning again. <!-- TODO: what v2's second loss taught -->

This habit carried directly into my [VEX drivetrain work](https://github.com/Yruea/VEXRobotics) and the [Angosta One](https://github.com/Yruea/AngostaOne).

The CAD and paper plans are gone, so I am reconstructing both versions from memory and physics, and designing what comes next. That work lives in [docs/reconstruction.md](docs/reconstruction.md).

The v3 redesign, built from scratch, is designed in [docs/design/](docs/design/).

<!-- TODO: photo of the scorched control board -->
