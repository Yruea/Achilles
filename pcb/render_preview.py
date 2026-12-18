"""Render pcb/control-board.kicad_pcb to layout_preview.png without rerunning the router."""
import math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))

def parse(text):
    out, stack = [], []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == ";":
            while i < n and text[i] != "\n":
                i += 1
        elif c == "(":
            stack.append([])
            i += 1
        elif c == ")":
            done = stack.pop()
            if stack:
                stack[-1].append(done)
            else:
                out.append(done)
            i += 1
        elif c == '"':
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == '"':
                    break
                j += 1
            stack[-1].append(text[i + 1:j].replace('\\"', '"'))
            i = j + 1
        elif c.isspace():
            i += 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in '()";':
                j += 1
            t = text[i:j]
            try:
                stack[-1].append(float(t) if re.fullmatch(r"-?\d+\.\d+(e-?\d+)?", t) else int(t))
            except ValueError:
                stack[-1].append(t)
            i = j
    return out

def child(node, head):
    for item in node[1:]:
        if isinstance(item, list) and item and item[0] == head:
            return item
    return None

board = parse(open(os.path.join(HERE, "control-board.kicad_pcb")).read())
kicad = board[0]
nets = {}
for n in kicad[1:]:
    if isinstance(n, list) and n and n[0] == "net" and len(n) > 2:
        nets[n[1]] = n[2]
W = H = 60.0
xs, ys = [], []
segs, vias, fps = [], [], []
for node in kicad[1:]:
    if not isinstance(node, list) or not node:
        continue
    if node[0] == "segment":
        s, e = child(node, "start"), child(node, "end")
        lay = child(node, "layer")
        segs.append((float(s[1]), float(s[2]), float(e[1]), float(e[2]),
                     float(child(node, "width")[1]), lay[1], nets.get(child(node, "net")[1], "")))
        xs += [float(s[1]), float(e[1])]; ys += [float(s[2]), float(e[2])]
    elif node[0] == "via":
        at = child(node, "at")
        vias.append((float(at[1]), float(at[2])))
    elif node[0] == "footprint":
        at = child(node, "at")
        fx, fy = float(at[1]), float(at[2])
        rot = float(child(at, None) is None and 0 or 0)
        ref = None
        props = {}
        for item in node[1:]:
            if isinstance(item, list) and item and item[0] == "property":
                props[item[1]] = item[2]
        ref = props.get("Reference", "?")
        pads = []
        for item in node[1:]:
            if isinstance(item, list) and item and item[0] == "pad":
                pat = child(item, "at")
                size = child(item, "size")
                nid = child(item, "net")
                pads.append((float(pat[1]), float(pat[2]), float(pat[3]) if len(pat) > 3 else 0,
                             nets.get(nid[1], "") if nid else "",
                             float(size[1]) if size else 0.6))
        fps.append((ref, fx, fy, pads))
        xs.append(fx); ys.append(fy)
W = math.ceil(max(xs) + 2); H = math.ceil(max(ys) + 2)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mp

fig, ax = plt.subplots(figsize=(9, 7.2))
ax.add_patch(mp.Rectangle((0, 0), W, H, fill=False, lw=2, ec="k"))
ax.add_patch(mp.Rectangle((0.3, 0.3), W - 0.6, H - 0.6, facecolor="#7fd97f", alpha=0.15, lw=0))
COLORS = {"GND": "k", "VBAT": "r", "5V": "darkorange", "3V3": "b", "DVDD": "purple", "SW": "green", "PH": "green"}
for (x1, y1, x2, y2, w_, layer, net) in segs:
    ax.plot([x1, x2], [H - y1, H - y2], "-", color=COLORS.get(net, "slategray"),
            lw=max(0.8, w_ * 2.2), alpha=0.95 if layer == "F.Cu" else 0.45, solid_capstyle="round")
for (vx, vy) in vias:
    ax.add_patch(mp.Circle((vx, H - vy), 0.3, fc="k", ec="none", alpha=0.85))
for (ref, fx, fy, pads) in fps:
    xs_ = [p[0] for p in pads] or [0]; ys_ = [p[1] for p in pads] or [0]
    w = max(xs_) - min(xs_) + 3; h = max(ys_) - min(ys_) + 3
    ax.add_patch(mp.Rectangle((fx - w / 2, H - fy - h / 2), w, h, fill=False, lw=1, ec="gray"))
    ax.text(fx, H - fy, ref, fontsize=7, ha="center", va="center")
    for (px, py, prot, net, sz) in pads:
        rr = math.radians(prot)
        wx = fx + px * math.cos(rr) - py * math.sin(rr)
        wy = H - (fy + px * math.sin(rr) + py * math.cos(rr))
        ax.plot(wx, wy, "s", color=COLORS.get(net, "lightgray"), ms=2.5)
ax.set_xlim(-2, W + 2); ax.set_ylim(-2, H + 2); ax.set_aspect("equal")
ax.set_title("Achilles control board rev A: placed and routed (F.Cu solid, B.Cu faded)")
fig.tight_layout()
fig.savefig(os.path.join(HERE, "layout_preview.png"), dpi=150)
print(f"wrote layout_preview.png: {len(segs)} segments, {len(vias)} vias, {len(fps)} footprints, board {W}x{H} mm")
