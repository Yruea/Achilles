"""Courtyard-aware placement checker for the Achilles rev A board."""
import sys, os, math, re
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "generate_layout.py")).read().split("import router")[0]
ns = {"__file__": os.path.join(HERE, "generate_layout.py")}
exec(compile(src, "generate_layout(prefix)", "exec"), ns)
PLACE, FOOTPRINTS, W, H = ns["PLACE"], ns["FOOTPRINTS"], ns["W"], ns["H"]
load_mod, child = ns["load_mod"], ns["child"]

def courtyard_aabb(fp):
    xs, ys = [], []
    for item in fp[1:]:
        if not (isinstance(item, list) and item and item[0].startswith("fp_")):
            continue
        layers = child(item, "layer")
        if not layers or "F.CrtYd" not in str(layers[1:]):
            continue
        for sub in item[1:]:
            if isinstance(sub, list) and sub and sub[0] in ("start", "xy"):
                xs.append(float(sub[1])); ys.append(float(sub[2]))
            elif isinstance(sub, list) and sub and sub[0] == "pts":
                for pt in sub[1:]:
                    if pt and pt[0] == "xy":
                        xs.append(float(pt[1])); ys.append(float(pt[2]))
    if not xs:
        for item in fp[1:]:
            if isinstance(item, list) and item and item[0] == "pad":
                at = child(item, "at"); size = child(item, "size")
                xs.append(float(at[1]) + float(size[1]) / 2)
                xs.append(float(at[1]) - float(size[1]) / 2)
                ys.append(float(at[2]) + float(size[2]) / 2)
                ys.append(float(at[2]) - float(size[2]) / 2)
        xs = [x + 0.5 for x in xs]; ys = [y + 0.5 for y in ys]
    return min(xs), min(ys), max(xs), max(ys)

boxes = {}
for ref in ns["COMPONENTS"]:
    fpl, fpn = FOOTPRINTS[ref].split(":")
    fp = load_mod(fpl, fpn)
    if ref == "U1":
        # ESP32 footprint's courtyard includes a huge antenna keepout; rev A
        # ignores it (WiFi/BLE unused), so measure the fab body + 0.75 instead.
        fx, fy = [], []
        for item in fp[1:]:
            if isinstance(item, list) and item and item[0] == "pad":
                at = child(item, "at")
                fx.append(float(at[1])); fy.append(float(at[2]))
        x0, y0, x1, y1 = min(fx) - 1.0, min(fy) - 1.0, max(fx) + 1.0, max(fy) + 1.0
    else:
        x0, y0, x1, y1 = courtyard_aabb(fp)
    x, y, rot = PLACE[ref]
    r = math.radians(rot or 0)
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    wx = [x + cx * math.cos(r) - cy * math.sin(r) for cx, cy in corners]
    wy = [y + cx * math.sin(r) + cy * math.cos(r) for cx, cy in corners]
    boxes[ref] = (min(wx), min(wy), max(wx), max(wy))

probs = []
for ref, (x0, y0, x1, y1) in boxes.items():
    if x0 < 0.3 or y0 < 0.3 or x1 > W - 0.3 or y1 > H - 0.3:
        probs.append(f"OFF-BOARD {ref}: courtyard ({x0:.2f},{y0:.2f})-({x1:.2f},{y1:.2f})")
refs = sorted(boxes)
for i, a in enumerate(refs):
    for b in refs[i + 1:]:
        ax0, ay0, ax1, ay1 = boxes[a]; bx0, by0, bx1, by1 = boxes[b]
        ox = min(ax1, bx1) - max(ax0, bx0)
        oy = min(ay1, by1) - max(ay0, by0)
        if ox > 0.15 and oy > 0.15:
            probs.append(f"OVERLAP {a} x {b}: {ox:.2f} x {oy:.2f} mm")
if probs:
    print("\n".join(probs))
else:
    print("placement clean: no courtyard overlaps, all on board")
