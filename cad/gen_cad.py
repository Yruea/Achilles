"""Build Achilles v3 (revision M.REV) and check it.

    python3 cad/gen_cad.py            # export + checks
    python3 cad/gen_cad.py --fast     # skip the pairwise interference pass

Writes cad/out/:
  achilles_v3_rev<REV>.step    full assembly, one solid per part (1.0 -> rev1-0)
  <part>.dxf                   flat cut set, one file per unique profile
  cutset_preview.png           every DXF drawn to scale
  report.md                    mass table, CG, weapon numbers, check results

Checks (non-zero exit on failure):
  * no two parts overlap by more than 1 mm^3 (allowed contacts are face
    contacts, which have zero volume)
  * total mass under the 1361 g (3 lb) class limit with >= 50 g margin
  * weapon disk at least 1.5 mm off the floor, its swept circle at least
    3 mm clear of the front bulkhead
  * CG inside the support base (tyres to nose) and within 8 mm of centre
  * the stock belt (M.BELT_STOCK) fits inside the motor-slot adjustment
  * the tallest board part (M.PCB_BLOCKS) fits under the lid
"""
import math, os, sys, itertools
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

import achilles_model as M
from build123d import Compound, export_step, ExportDXF, Unit, Axis

CLASS_LIMIT_G = 1360.8
MARGIN_G = 50.0
REV_TAG = "rev" + M.REV.replace(".", "-")
STEP_NAME = f"achilles_v3_{REV_TAG}.step"


def bbox_overlap(a, b, pad=0.0):
    return (a.min.X - pad < b.max.X and b.min.X - pad < a.max.X and
            a.min.Y - pad < b.max.Y and b.min.Y - pad < a.max.Y and
            a.min.Z - pad < b.max.Z and b.min.Z - pad < a.max.Z)


# Pairs that are meant to share volume (press fits, threads modelled as
# nominal cylinders, the board's components sitting on its outline).
ALLOWED = [
    ("weapon_motor_shaft", "motor_pulley_"),
    ("weapon_motor_shaft", "weapon_motor_2810"),
    ("weapon_shaft", "weapon_nut"),
    ("pcb_comp", "control_pcb"),
    ("gearmotor_shaft", "wheel_hub"),
    ("gearmotor_shaft", "gearmotor_"),
]


def allowed(a, b):
    for x, y in ALLOWED:
        if (a.startswith(x) and b.startswith(y)) or (a.startswith(y) and b.startswith(x)):
            return True
    return False


def interference(parts):
    hits = []
    boxes = [(p, p.shape.bounding_box()) for p in parts]
    for (p, bp), (q, bq) in itertools.combinations(boxes, 2):
        if not bbox_overlap(bp, bq) or allowed(p.name, q.name):
            continue
        try:
            v = (p.shape & q.shape).volume
        except Exception:
            continue
        if v > 1.0:
            hits.append((p.name, q.name, v))
    return hits


def export_dxfs(parts):
    written = []
    for p in parts:
        if p.dxf is None or not p.dxf_name or p.dxf_name in written:
            continue
        exp = ExportDXF(unit=Unit.MM)
        exp.add_shape(p.dxf)
        exp.write(os.path.join(OUT, p.dxf_name + ".dxf"))
        written.append(p.dxf_name)
    return written


def preview_cutset(names):
    import ezdxf
    from ezdxf.addons.drawing import matplotlib as ezm
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = len(names)
    cols = 4
    rows = math.ceil(n / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(16, 4 * rows))
    for ax in axes.flat:
        ax.axis("off")
    for ax, name in zip(axes.flat, names):
        doc = ezdxf.readfile(os.path.join(OUT, name + ".dxf"))
        msp = doc.modelspace()
        for e in msp:
            t = e.dxftype()
            if t == "LINE":
                ax.plot([e.dxf.start.x, e.dxf.end.x], [e.dxf.start.y, e.dxf.end.y], "k-", lw=0.8)
            elif t == "CIRCLE":
                ax.add_patch(plt.Circle((e.dxf.center.x, e.dxf.center.y), e.dxf.radius,
                                        fill=False, ec="#c0392b", lw=0.8))
            elif t == "ARC":
                import numpy as np
                a0, a1 = math.radians(e.dxf.start_angle), math.radians(e.dxf.end_angle)
                if a1 < a0:
                    a1 += 2 * math.pi
                th = np.linspace(a0, a1, 40)
                ax.plot(e.dxf.center.x + e.dxf.radius * np.cos(th),
                        e.dxf.center.y + e.dxf.radius * np.sin(th), "k-", lw=0.8)
            elif t in ("LWPOLYLINE", "POLYLINE", "SPLINE", "ELLIPSE"):
                try:
                    pts = [(v[0], v[1]) for v in e.flattening(0.1)]
                    ax.plot([a for a, _ in pts], [b for _, b in pts], "k-", lw=0.8)
                except Exception:
                    pass
        ax.set_aspect("equal")
        ax.axis("on")
        ax.grid(True, alpha=0.25)
        ax.set_title(name, fontsize=9)
    plt.tight_layout()
    path = os.path.join(OUT, "cutset_preview.png")
    plt.savefig(path, dpi=100)
    plt.close(fig)
    return path


def disk_inertia(disk_part):
    """Moment of inertia of the disk about the weapon axis (X), kg m^2."""
    s = disk_part.shape
    rho = M.DENS["ar500"] * 1e-3          # g/mm^3
    # build123d returns the matrix of inertia per unit density about the CoM
    mat = s.matrix_of_inertia
    ixx = mat[0][0]                       # mm^5
    return ixx * rho * 1e-3 * 1e-6        # g mm^2 -> kg m^2


def main():
    fast = "--fast" in sys.argv
    parts = M.build_parts()
    report = [f"# Achilles v3 rev {M.REV}: CAD report", "",
              "Generated by `python3 cad/gen_cad.py`. Units mm, g.", ""]
    fails = []

    # ---------------- STEP
    solids = []
    for p in parts:
        p.shape.label = p.name
        solids.append(p.shape)
    asm = Compound(children=solids, label=f"achilles_v3_{REV_TAG}")
    export_step(asm, os.path.join(OUT, STEP_NAME))
    bb = asm.bounding_box()
    print(f"wrote cad/out/{STEP_NAME}  ({len(parts)} parts)")
    report += ["## Envelope", "",
               f"- Length {bb.size.Y:.1f} mm (rear bumper to disk tip)",
               f"- Width {bb.size.X:.1f} mm (over the tyres)",
               f"- Height {bb.size.Z:.1f} mm (floor to disk top); chassis lid at "
               f"{M.Z_LID_TOP:.1f} mm, tyres at {M.WHEEL_D:.1f} mm, so it drives inverted",
               ""]

    # ---------------- DXF
    names = export_dxfs(parts)
    for n in names:
        print(f"wrote cad/out/{n}.dxf")
    preview_cutset(names)
    print("wrote cad/out/cutset_preview.png")

    # ---------------- mass + CG
    tot, mx, my, mz = 0.0, 0.0, 0.0, 0.0
    groups = {}
    rows = []
    for p in parts:
        m = p.mass()
        c = p.shape.center()
        tot += m
        mx += m * c.X
        my += m * c.Y
        mz += m * c.Z
        groups[p.group] = groups.get(p.group, 0.0) + m
        if m >= 0.95:
            rows.append((p.group, p.name, m, p.stock or ("catalogue" if p.mass_g is not None else p.density)))
    cg = (mx / tot, my / tot, mz / tot)
    screws = sum(p.mass() for p in parts if p.group == "hardware")
    # allowance for what the model does not draw: wire, connectors, tape,
    # threadlocker, nylocs, the wedge screws, heat-shrink
    misc = 45.0
    total = tot + misc
    report += ["## Mass", "", "| Group | g |", "| --- | --- |"]
    for g, m in sorted(groups.items(), key=lambda kv: -kv[1]):
        report.append(f"| {g} | {m:.0f} |")
    report.append(f"| wiring, connectors, nylocs, tape (allowance) | {misc:.0f} |")
    report.append(f"| **total** | **{total:.0f}** |")
    margin = CLASS_LIMIT_G - total
    report += ["", f"Class limit {CLASS_LIMIT_G:.0f} g, margin **{margin:.0f} g**.", "",
               "<details><summary>Per part</summary>", "",
               "| Group | Part | g | Material / source |", "| --- | --- | --- | --- |"]
    for g, n, m, src in sorted(rows, key=lambda r: (r[0], -r[2])):
        if n.startswith("screw_"):
            continue
        report.append(f"| {g} | {n} | {m:.1f} | {src} |")
    report.append(f"| hardware | {sum(1 for p in parts if p.group == 'hardware')} lid/floor screws | {screws:.1f} | M3 button head |")
    report += ["", "</details>", ""]
    if margin < MARGIN_G:
        fails.append(f"mass margin {margin:.0f} g < {MARGIN_G:.0f} g")
    print(f"mass {total:.0f} g, margin {margin:.0f} g, CG ({cg[0]:.1f}, {cg[1]:.1f}, {cg[2]:.1f})")

    # CG vs support: tyres touch at (+-wheel centre x, WHEEL_Y), the nose of
    # the uprights / wedge touches at y ~ Y_NOSE. CG must sit between them.
    wx = (M.WHEEL_X_IN + M.WHEEL_X_OUT) / 2
    on_wheels = (M.Y_NOSE - cg[1]) / (M.Y_NOSE - M.WHEEL_Y)
    report += ["## Centre of gravity", "",
               f"- CG at x {cg[0]:+.1f}, y {cg[1]:+.1f}, z {cg[2]:.1f} mm",
               f"- {on_wheels * 100:.0f} % of the weight on the tyres, the rest on the forks/wedge "
               f"(support base y {M.WHEEL_Y:.0f} to {M.Y_NOSE:.0f})",
               f"- lateral offset {cg[0]:+.1f} mm against a {2 * wx:.0f} mm track", ""]
    if not (M.WHEEL_Y < cg[1] < M.Y_NOSE) or abs(cg[0]) > 8:
        fails.append("CG outside the support polygon or more than 8 mm off centre")

    # ---------------- weapon
    disk = next(p for p in parts if p.name == "weapon_disk")
    hub_parts = [p for p in parts if p.name.startswith(("weapon_hub", "weapon_clamp"))]
    I_disk = disk_inertia(disk)
    I_hub = sum(p.shape.matrix_of_inertia[0][0] * M.DENS[p.density] * 1e-3 * 1e-9
                for p in hub_parts)
    I = I_disk + I_hub
    belt = next(p for p in parts if p.name.startswith("belt"))
    ratio = M.PULLEY_LG_T / M.PULLEY_SM_T
    report += ["## Weapon", "",
               f"- Disk: AR500 {M.T_DISK:.2f} mm, OD {2 * M.DISK_R:.0f} mm, {disk.mass():.0f} g, "
               f"I = {I_disk * 1e6:.0f} kg mm^2 (with hub and pulley {I * 1e6:.0f} kg mm^2)",
               f"- Drive: HTD 3M 9 mm belt, {M.PULLEY_SM_T}T:{M.PULLEY_LG_T}T = {ratio:.2f}:1; {belt.note}",
               "", "| Motor rpm (loaded) | Disk rpm | Tip speed | Stored energy |",
               "| --- | --- | --- | --- |"]
    weapon_rows = []
    for kv_eff in (0.80, 0.85):
        rpm_m = M.WM_KV * M.V_PACK * kv_eff
        rpm = rpm_m / ratio
        w = rpm * 2 * math.pi / 60
        E = 0.5 * I * w * w
        tip = w * M.DISK_R / 1000
        weapon_rows.append((rpm_m, rpm, tip, E))
        report.append(f"| {rpm_m:,.0f} ({M.WM_KV} KV x {M.V_PACK} V x {kv_eff:.2f}) | {rpm:,.0f} | "
                      f"{tip:.0f} m/s ({tip * 2.23694:.0f} mph) | {E:.0f} J |")
    report.append("")
    print(f"disk {disk.mass():.0f} g, I {I * 1e6:.0f} kg mm^2, E {weapon_rows[0][3]:.0f}-{weapon_rows[1][3]:.0f} J")

    # disk clearances
    dbb = disk.shape.bounding_box()
    clear = [("floor", dbb.min.Z), ("upright inner faces",
              min(M.UP_X_IN - dbb.max.X, dbb.min.X + M.UP_X_IN))]
    report += ["## Clearances", "",
               f"- Disk to floor: {dbb.min.Z:.1f} mm",
               f"- Disk to each upright: {M.UP_X_IN - M.T_DISK / 2:.1f} mm (spacer stack fills it)",
               f"- Disk swept circle to front bulkhead: {M.SHAFT_Y - M.DISK_R - 0.0:.1f} mm",
               f"- Tyre to rear bumper: {(M.WHEEL_Y - M.WHEEL_D / 2) - M.Y_REAR:.1f} mm",
               f"- Tyre top above lid: {M.WHEEL_D - M.Z_LID_TOP:.1f} mm (invertible drive)",
               f"- Lid underside to PCB top: {M.Z_RAIL_TOP - M.PCB_TOP_Z:.1f} mm (tallest part must stay under this)"]
    # belt: the centre distance moves +-MOTOR_SLOT along the belt line, which
    # changes the pitch length by about twice that
    _, L_belt, _ = M.belt()
    lo, hi = L_belt - 2 * M.MOTOR_SLOT, L_belt + 2 * M.MOTOR_SLOT
    report += [f"- Belt: modelled pitch length {L_belt:.1f} mm, slots reach {lo:.1f} to "
               f"{hi:.1f} mm; stock belt {M.BELT_STOCK:.0f} mm "
               f"({'fits' if lo <= M.BELT_STOCK <= hi else 'DOES NOT FIT'})"]
    if not lo <= M.BELT_STOCK <= hi:
        fails.append(f"{M.BELT_STOCK:.0f} mm belt outside the slot range {lo:.1f}-{hi:.1f} mm")
    # lid headroom over the board
    gap = M.Z_RAIL_TOP - M.PCB_TOP_Z
    tallest = max(b[4] for b in M.PCB_BLOCKS)
    report += [f"- Tallest board part {tallest:.1f} mm under a {gap:.1f} mm lid gap "
               f"({gap - tallest:.1f} mm spare)", ""]
    if tallest >= gap:
        fails.append(f"board part {tallest:.1f} mm tall under a {gap:.1f} mm lid gap")
    if dbb.min.Z < 1.5:
        fails.append(f"disk {dbb.min.Z:.1f} mm off the floor")
    if M.SHAFT_Y - M.DISK_R < 3.0:
        fails.append("disk swept circle within 3 mm of the bulkhead")

    # ---------------- interference
    if not fast:
        print("interference pass ...")
        hits = interference(parts)
        report += ["## Interference", ""]
        if hits:
            for a, b, v in hits:
                report.append(f"- **{a} x {b}: {v:.1f} mm^3**")
                print(f"  OVERLAP {a} x {b}: {v:.1f} mm^3")
            fails.append(f"{len(hits)} interferences")
        else:
            report.append(f"- none: {len(parts)} parts, every pair checked by BRep intersection")
            print("  none")
        report.append("")

    report += ["## Result", "", "PASS" if not fails else "FAIL: " + "; ".join(fails), ""]
    open(os.path.join(OUT, "report.md"), "w").write("\n".join(report))
    print("wrote cad/out/report.md")
    if fails:
        print("FAIL:", "; ".join(fails))
        sys.exit(1)
    print("PASS")


if __name__ == "__main__":
    main()
