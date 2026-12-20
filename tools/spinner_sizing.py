"""Spinner sizing math for a beetleweight weapon: a drum, a saw blade, a
flywheel. For a saw blade the solid-cylinder bound is the closer model.

Turns weapon mass, radius and RPM into stored energy, tip speed and
energy density, shown as a range between the two honest bounds for a
drum's shape: a thin ring (I = m r^2) and a solid cylinder
(I = 0.5 m r^2). Real drums land between them.

No event rules are hardcoded: check the event's own rules for any
tip-speed or energy limits before relying on a design.
"""
import argparse

MPH_PER_MPS = 2.23694

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mass-g", type=float, default=300, help="drum mass in grams")
    ap.add_argument("--radius-mm", type=float, default=40, help="outer radius in mm")
    ap.add_argument("--rpm", type=float, default=12000, help="weapon speed in RPM")
    ap.add_argument("--inertia-kgmm2", type=float, default=None,
                    help="exact moment of inertia (e.g. from the CAD report); replaces the bounds")
    args = ap.parse_args()

    m = args.mass_g / 1000.0
    r = args.radius_mm / 1000.0
    w = args.rpm * 2 * 3.141592653589793 / 60.0

    i_ring = m * r * r
    i_solid = 0.5 * m * r * r
    e_ring = 0.5 * i_ring * w * w
    e_solid = 0.5 * i_solid * w * w
    tip = w * r
    tip_mph = tip * MPH_PER_MPS

    print(f"Weapon mass         {args.mass_g:8.0f} g")
    print(f"Outer radius        {args.radius_mm:8.1f} mm")
    print(f"Speed               {args.rpm:8.0f} RPM  ({w:8.1f} rad/s)")
    print(f"Tip speed           {tip:8.1f} m/s  ({tip_mph:6.1f} mph)")
    print(f"Stored energy       {e_solid:8.0f} to {e_ring:.0f} J  (solid cylinder to thin ring)")
    print(f"Energy density      {e_solid / args.mass_g * 1000:8.2f} to {e_ring / args.mass_g * 1000:.2f} J per kg of weapon")
    if args.inertia_kgmm2 is not None:
        e = 0.5 * args.inertia_kgmm2 * 1e-6 * w * w
        print(f"Stored energy (I)   {e:8.0f} J  (I = {args.inertia_kgmm2:.0f} kg mm^2)")

if __name__ == "__main__":
    main()
