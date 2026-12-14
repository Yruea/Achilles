# Achilles: 3 lb Combat Robot

My first combat robot: a 3 lb beetleweight with a drum weapon that I designed, wired and built for the **Texas Combat Cup 2024**. A drum spinner split it open in its first match.

I kept its scorched control board on my planning table. This repo is the post-mortem: what I built, how it failed, and what I design differently now.

**Time:** about 6 hrs/week for 14 weeks, a personal project I took to competition

<!-- TODO: photo of Achilles before the match -->
<!-- ![Achilles](media/achilles.jpg) -->

---

## The build

| | |
|---|---|
| Weight class | 3 lb (beetleweight) |
| Weapon | Front drum |
| Chassis | Single 3D-printed piece |
| Battery | Mounted at the back edge |

<!-- TODO: add a row for drive and electronics: motors, wheels, receiver, ESCs -->

## The match

A drum spinner caught Achilles and tore through its back. It ended the match in two pieces.

<!-- TODO: link the match video if one exists -->

## What broke, and why

- **Weight went to the weapon, not the armor.** In the 3 lb class, every gram I gave the drum came out of the protection.
- **The battery sat at the exposed back edge**, the least protected part of the robot.
- **The chassis was one printed piece**, so a single crack took the whole robot apart at once.

## What I do differently now

I salvaged the control board and rebuilt around what failed:

- Switched to a tougher printing material
- Added a wooden frame to shield the electronics
- Moved the battery to the center of a low, island-shaped chassis
- Kept a hammer-saw weapon so the robot could still hit back
- Checked every part order twice, because the budget had run out

I now start every design by asking **where it will break**. That habit carried into my [VEX drivetrain work](https://github.com/Yruea/VEXRobotics), the [Angosta One](https://github.com/Yruea/AngostaOne), and how I teach newer members of my school's robotics team.

<!-- TODO: photo of the scorched control board -->
