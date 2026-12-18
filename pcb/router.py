"""Route the Achilles rev A board: A* on a 0.125 mm grid, F.Cu preferred,
B.Cu fallback (via cost), GND left to the B.Cu pour plus stitching vias."""
import math, heapq, os
import numpy as np

GRID = 0.125
CLEAR = 0.15
VIA_SIZE, VIA_DRILL = 0.45, 0.2

DEBUG_NETS = set(os.environ.get('ROUTE_DEBUG', '').split(',')) - {''}

def route(PLACE, FOOTPRINTS, COMPONENTS, pad_net, NET_ID, nets, W, H, HOLES,
          load_mod, child, escapes=None):
    stats = []
    NX, NY = int(round(W / GRID)) + 1, int(round(H / GRID)) + 1
    tm = [{}, {}]   # layer -> {net: mask}; a net's own traces never block it
    via_cells = {}   # net -> [(gx, gy)] for every via placed, any layer

    def mark(mask, xm, ym, rm, val=True):
        r = rm / GRID
        cx, cy = xm / GRID, ym / GRID
        x0, x1 = max(0, int(cx - r - 1)), min(NX, int(cx + r + 2))
        y0, y1 = max(0, int(cy - r - 1)), min(NY, int(cy + r + 2))
        if x1 <= x0 or y1 <= y0:
            return
        xs = np.arange(x0, x1) * GRID
        ys = np.arange(y0, y1) * GRID
        d2 = (xs[:, None] - xm) ** 2 + (ys[None, :] - ym) ** 2
        sub = (d2 <= r * r).T   # broadcast shape was (nx, ny); mask is (ny, nx)
        if val:
            mask[y0:y1, x0:x1] |= sub
        else:
            mask[y0:y1, x0:x1] &= ~sub

    def mark_rect(mask, xm, ym, wm, hm, m, val=True):
        """Rectangle (pad footprint) grown by m in every direction."""
        hw, hh = wm / 2 + m, hm / 2 + m
        x0 = max(0, int((xm - hw) / GRID) - 1)
        x1 = min(NX - 1, int((xm + hw) / GRID) + 2)
        y0 = max(0, int((ym - hh) / GRID) - 1)
        y1 = min(NY - 1, int((ym + hh) / GRID) + 2)
        if x1 < x0 or y1 < y0:
            return
        xs = np.arange(x0, x1 + 1) * GRID
        ys = np.arange(y0, y1 + 1) * GRID
        sub = ((np.abs(xs[:, None] - xm) <= hw) &
               (np.abs(ys[None, :] - ym) <= hh)).T
        if val:
            mask[y0:y1 + 1, x0:x1 + 1] |= sub
        else:
            mask[y0:y1 + 1, x0:x1 + 1] &= ~sub

    def dilate(mask, r_mm):
        r = int(math.ceil(r_mm / GRID - 1e-9))
        if r <= 0:
            return mask
        out = mask.copy()
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy > (r + 0.4) ** 2:
                    continue
                out |= np.roll(np.roll(mask, dy, 0), dx, 1)
        return out

    # collect pads
    PADS = []
    for ref in COMPONENTS:
        fpl, fpn = FOOTPRINTS[ref].split(":")
        fp = load_mod(fpl, fpn)
        x, y, rot = PLACE[ref]
        r = math.radians(rot or 0)
        pth = fpl.startswith(("Connector", "MountingHole"))
        for item in fp[1:]:
            if not (isinstance(item, list) and item and item[0] == "pad"):
                continue
            at = child(item, "at")
            size = child(item, "size")
            ax, ay = float(at[1]), float(at[2])
            wx = x + ax * math.cos(r) - ay * math.sin(r)
            wy = y + ax * math.sin(r) + ay * math.cos(r)
            pw, ph = float(size[1]), float(size[2])
            net = pad_net(ref, item[1]) if item[1] else (
                "GND" if ref in ("U1", "U2", "U3") else None)
            if net is None and ref == "U2" and item[1] == "45":
                net = "GND"          # HTSSOP exposed pad (PowerPAD) -> GND
            if net is None and ref == "U3" and item[1] == "9":
                net = "GND"          # DDA exposed pad -> GND
            if rot in (90, 270):
                pw, ph = ph, pw        # store pad dims in the world frame
            PADS.append(dict(ref=ref, num=item[1], x=wx, y=wy, w=pw, h=ph,
                             net=net, pth=pth, rot=rot or 0))

    for p in PADS:
        if not (-0.01 <= p["x"] <= W + 0.01 and -0.01 <= p["y"] <= H + 0.01):
            raise SystemExit(f"pad off board: {p['ref']}.{p['num']} at "
                             f"({p['x']:.2f}, {p['y']:.2f}) size {p['w']}x{p['h']}")

    # collect pads
    PADS = []
    for ref in COMPONENTS:
        fpl, fpn = FOOTPRINTS[ref].split(":")
        fp = load_mod(fpl, fpn)
        x, y, rot = PLACE[ref]
        r = math.radians(rot or 0)
        pth = fpl.startswith(("Connector", "MountingHole"))
        for item in fp[1:]:
            if not (isinstance(item, list) and item and item[0] == "pad"):
                continue
            at = child(item, "at")
            size = child(item, "size")
            ax, ay = float(at[1]), float(at[2])
            wx = x + ax * math.cos(r) - ay * math.sin(r)
            wy = y + ax * math.sin(r) + ay * math.cos(r)
            pw, ph = float(size[1]), float(size[2])
            net = pad_net(ref, item[1]) if item[1] else (
                "GND" if ref in ("U1", "U2", "U3") else None)
            if net is None and ref == "U2" and item[1] == "45":
                net = "GND"          # HTSSOP exposed pad (PowerPAD) -> GND
            if net is None and ref == "U3" and item[1] == "9":
                net = "GND"          # DDA exposed pad -> GND
            if rot in (90, 270):
                pw, ph = ph, pw        # store pad dims in the world frame
            PADS.append(dict(ref=ref, num=item[1], x=wx, y=wy, w=pw, h=ph,
                             net=net, pth=pth, rot=rot or 0))

    for p in PADS:
        if not (-0.01 <= p["x"] <= W + 0.01 and -0.01 <= p["y"] <= H + 0.01):
            raise SystemExit(f"pad off board: {p['ref']}.{p['num']} at "
                             f"({p['x']:.2f}, {p['y']:.2f}) size {p['w']}x{p['h']}")

    def half(p):
        return max(p["w"], p["h"]) / 2

    def traces_ex(net, li):
        m = None
        for n_, mask in tm[li].items():
            if n_ == net:
                continue
            m = mask.copy() if m is None else (m | mask)
        return m

    def build_occ(net, width):
        padF = np.zeros((NY, NX), bool)
        padB = np.zeros((NY, NX), bool)
        for p in PADS:
            if p["net"] == net:
                continue
            m = CLEAR + width / 2 - 1e-4
            mark_rect(padF, p["x"], p["y"], p["w"], p["h"], m)
            if p["pth"]:
                mark_rect(padB, p["x"], p["y"], p["w"], p["h"], m)
        holes = np.zeros((NY, NX), bool)
        for hx, hy in HOLES:
            mark(holes, hx, hy, 1.35 + 0.5 + width / 2)
        def edg(m):
            c = int(math.ceil((0.5 + width / 2) / GRID))
            m[:c, :] = True; m[NY - c:, :] = True
            m[:, :c] = True; m[:, NX - c:] = True
        oF = padF | holes
        oB = padB | holes
        # traces already carry w/2+CLEAR from mark_seg; dilate adds only the
        # routing width so two parallel traces keep their designed clearance
        tF = traces_ex(net, 0)
        tB = traces_ex(net, 1)
        if tF is not None:
            oF |= dilate(tF, width / 2)
        if tB is not None:
            oB |= dilate(tB, width / 2)
        for (kx, ky, knet) in EXITK:
            if knet != net:
                oF[ky, kx] = True
                oB[ky, kx] = True
        vrad = VIA_SIZE / 2 + CLEAR + width / 2
        for vnet, cells in via_cells.items():
            for (gx, gy) in cells:
                if vnet == net:      # own vias: free copper on both layers
                    mark(oF, gx * GRID, gy * GRID, 0.36, val=False)
                    mark(oB, gx * GRID, gy * GRID, 0.36, val=False)
                else:
                    mark(oF, gx * GRID, gy * GRID, vrad)
                    mark(oB, gx * GRID, gy * GRID, vrad)
        edg(oF); edg(oB)
        for p in PADS:                       # own pads are free, edges last
            if p["net"] != net:
                continue
            mark_rect(oF, p["x"], p["y"], p["w"], p["h"], -0.05, val=False)
            if p["pth"]:
                mark_rect(oB, p["x"], p["y"], p["w"], p["h"], -0.05, val=False)
        return np.stack([oF, oB])

    DIRS = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
            (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]

    def astar(occ, sx, sy, tx, ty, via_cost=60.0):
        start = (0, int(round(sx / GRID)), int(round(sy / GRID)))
        goal = (0, int(round(tx / GRID)), int(round(ty / GRID)))
        if occ[start[0], start[2], start[1]] or occ[goal[0], goal[2], goal[1]]:
            return None
        N2 = 2 * NY * NX
        dist = np.full(N2, float("inf"))
        prev = np.full(N2, -1, np.int32)
        def idx(l, x, y):
            return (l * NY + y) * NX + x
        si, gi = idx(*start), idx(*goal)
        dist[si] = 0.0
        done = np.zeros(N2, bool)
        pq = [(abs(start[1] - goal[1]) + abs(start[2] - goal[2]), si)]
        while pq:
            f, i = heapq.heappop(pq)
            if done[i]:
                continue
            done[i] = True
            if i == gi:
                break
            d = dist[i]
            l, rem = divmod(i, NY * NX)
            y, x = divmod(rem, NX)
            for dx, dy, c in DIRS:
                nx_, ny_ = x + dx, y + dy
                if 0 <= nx_ < NX and 0 <= ny_ < NY:
                    j = idx(l, nx_, ny_)
                    if not occ[l, ny_, nx_] and d + c < dist[j]:
                        dist[j] = d + c
                        prev[j] = i
                        heapq.heappush(pq, (d + c + abs(nx_ - goal[1]) +
                                            abs(ny_ - goal[2]), j))
            j = idx(1 - l, x, y)
            if not occ[1 - l, y, x] and d + via_cost < dist[j]:
                dist[j] = d + via_cost
                prev[j] = i
                heapq.heappush(pq, (d + via_cost + abs(x - goal[1]) +
                                    abs(y - goal[2]), j))
        if dist[gi] == float("inf"):
            return None
        path = []
        i = gi
        while i != si:
            path.append(i)
            i = prev[i]
            if i == -1:
                return None
        path.append(si)
        path.reverse()
        out = []
        for i in path:
            l, rem = divmod(i, NY * NX)
            y, x = divmod(rem, NX)
            out.append((l, x, y))
        return out

    def reach(occ, sx, sy, tx, ty):
        """Pure 2-layer connectivity check: layer switch allowed anywhere both
        cells are free (ignores via cost and via spacing). True means some
        geometric channel exists; False means the board is walled for this net."""
        start = (int(round(sx / GRID)), int(round(sy / GRID)))
        goal = (int(round(tx / GRID)), int(round(ty / GRID)))
        if occ[0][start[1], start[0]] or occ[0][goal[1], goal[0]]:
            return False
        from collections import deque
        seen = np.zeros((2, NY, NX), bool)
        dq = deque()
        for l in (0, 1):
            if not occ[l][start[1], start[0]]:
                seen[l][start[1], start[0]] = True
                dq.append((l, start[0], start[1]))
        while dq:
            l, x, y = dq.popleft()
            if (x, y) == goal:
                return True
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx_, ny_ = x + dx, y + dy
                if 0 <= nx_ < NX and 0 <= ny_ < NY and \
                        not seen[l][ny_, nx_] and not occ[l][ny_, nx_]:
                    seen[l][ny_, nx_] = True
                    dq.append((l, nx_, ny_))
            ol = 1 - l
            if not seen[ol][y, x] and not occ[ol][y, x]:
                seen[ol][y, x] = True
                dq.append((ol, x, y))
        return False

    def path_to_segs(path, width):
        pts = [(l, x * GRID, y * GRID) for (l, x, y) in path]
        segs, vias = [], []
        i = 0
        while i < len(pts) - 1:
            l0, x0, y0 = pts[i]
            j = i + 1
            d = None
            while j < len(pts) and pts[j][0] == l0:
                dd = (round(pts[j][1] - pts[j - 1][1], 6),
                      round(pts[j][2] - pts[j - 1][2], 6))
                if d is None:
                    d = dd
                elif dd != d:
                    break
                j += 1
            if j - 1 > i:
                segs.append((x0, y0, pts[j - 1][1], pts[j - 1][2],
                             "F.Cu" if l0 == 0 else "B.Cu"))
            if j < len(pts) and pts[j][0] != l0:
                vias.append((pts[j - 1][1], pts[j - 1][2]))
                i = j
            else:
                i = j - 1
        return segs, vias

    def mark_seg(x1, y1, x2, y2, w, li, net):
        if net not in tm[li]:
            tm[li][net] = np.zeros((NY, NX), bool)
        L = math.hypot(x2 - x1, y2 - y1)
        n = max(2, int(L / (GRID / 2)) + 1)
        for k in range(n + 1):
            t = k / n
            mark(tm[li][net], x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2 + CLEAR)

    def net_width(n):
        return {"VBAT": 2.0, "SW": 1.5, "5V": 1.2,
                "MOTOR_L1": 1.5, "MOTOR_L2": 1.5,
                "MOTOR_R1": 1.5, "MOTOR_R2": 1.5,
                "3V3": 0.6, "DVDD": 0.5}.get(n, 0.4)

    TRK, VIAS, unrouted = [], [], []
    legs_done = legs_total = 0
    total_len = 0.0
    obs = np.zeros((NY, NX), bool)
    vblock = np.zeros((NY, NX), bool)
    def rect_gap(x, y, q):
        dx = max(abs(x - q["x"]) - q["w"] / 2, 0.0)
        dy = max(abs(y - q["y"]) - q["h"] / 2, 0.0)
        return math.hypot(dx, dy)

    u2thin = [p for p in PADS if p["ref"] == "U2" and not p["pth"]
              and min(p["w"], p["h"]) <= 0.6 and p["net"] and p["net"] != "GND"]

    # ---- in-pad fanout vias: U2's 0.635 mm row pads cannot escape sideways, so
    # every thin signal row pad gets a via to B.Cu first (0.45 mm via, 0.2 drill;
    # adjacent vias at 0.635 pitch leave a 0.185 mm edge gap)
    for p in u2thin:
        need = VIA_SIZE / 2 + CLEAR
        ok = all(rect_gap(p["x"], p["y"], q) >= need - 1e-4
                 for q in PADS if q["net"] != p["net"])
        if ok:
            gx0, gy0 = int(round(p["x"] / GRID)), int(round(p["y"] / GRID))
            for cells in via_cells.values():
                for (ox, oy) in cells:
                    if (ox - gx0) ** 2 + (oy - gy0) ** 2 < 24.0:
                        ok = False
                        break
        if ok:
            VIAS.append((gx0 * GRID, gy0 * GRID, p["net"]))
            via_cells.setdefault(p["net"], []).append((gx0, gy0))

    # ---- targeted escape vias: second pass only, for IC pads the first pass
    # could not reach; vias on a few scattered pads keep the fanout ring open
    if escapes:
        for p in PADS:
            if p["pth"] or not p["net"] or p["net"] == "GND":
                continue
            if (p["ref"], p["num"]) not in escapes:
                continue
            need = VIA_SIZE / 2 + CLEAR
            ok = all(rect_gap(p["x"], p["y"], q) >= need - 1e-4
                     for q in PADS if q["net"] != p["net"])
            if ok:
                gx0, gy0 = int(round(p["x"] / GRID)), int(round(p["y"] / GRID))
                for cells in via_cells.values():
                    for (ox, oy) in cells:
                        if (ox - gx0) ** 2 + (oy - gy0) ** 2 < 24.0:
                            ok = False
                            break
            if ok:
                VIAS.append((gx0 * GRID, gy0 * GRID, p["net"]))
                via_cells.setdefault(p["net"], []).append((gx0, gy0))

    # ---- row-bus lanes: U2's 0.635 mm rows cannot escape sideways, so every
    # same-net run of row pads gets a dedicated B.Cu lane plus an exit via, and
    # the pads in by_net are replaced by that exit point. Lanes are ordered so
    # that no lane crosses another net's stub.
    u2thin_all = [p for p in PADS if p["ref"] == "U2" and not p["pth"]
                  and min(p["w"], p["h"]) <= 0.6]
    row_max_x = {}
    row_min_x = {}
    rowy = {}
    for p in u2thin:
        r = 0 if p["y"] < 39.0 else 1
        rowy.setdefault(r, []).append(p)
    for p in u2thin_all:
        r = 0 if p["y"] < 39.0 else 1
        row_max_x[r] = max(row_max_x.get(r, 0), p["x"])
        row_min_x[r] = min(row_min_x.get(r, 999), p["x"])

    def runs_of(row_pads):
        pads = sorted(row_pads, key=lambda q: q["x"])
        out, cur = [], [pads[0]]
        for q in pads[1:]:
            if q["net"] != cur[-1]["net"] or q["x"] - cur[-1]["x"] > 0.7:
                out.append(cur); cur = [q]
            else:
                cur.append(q)
        out.append(cur)
        return out

    rowset = {(p["ref"], round(p["x"], 3), round(p["y"], 3)) for p in u2thin}
    other = {}
    for p in PADS:
        if p["net"] and p["net"] != "GND":
            k = (p["ref"], round(p["x"], 3), round(p["y"], 3))
            if k not in rowset:
                other.setdefault(p["net"], []).append(p["x"])

    def side(net):
        xs = other.get(net)
        if not xs:
            return "east"
        return "west" if sum(xs) / len(xs) < 33.0 else "east"

    EXITK = []   # (gx, gy, net) keepout ring around every bus exit

    def exit_via(net, side_, r, y):
        base = row_max_x[r] + 0.75 if side_ == "east" else row_min_x[r] - 0.75
        step = 0.5 if side_ == "east" else -0.5
        xs = [base + step * d for d in range(0, 13)]
        for cx in xs:
            ok = all(rect_gap(cx, y, q) >= VIA_SIZE / 2 + CLEAR - 1e-4
                     for q in PADS if q["net"] != net)
            if not ok:
                continue
            gx, gy = int(round(cx / GRID)), int(round(y / GRID))
            if all((ox - gx) ** 2 + (oy - gy) ** 2 >= 52.0
                   for cells in via_cells.values() for (ox, oy) in cells):
                VIAS.append((gx * GRID, gy * GRID, net))
                via_cells.setdefault(net, []).append((gx, gy))
                for dy2 in range(-6, 7):
                    for dx2 in range(-6, 7):
                        if dx2 * dx2 + dy2 * dy2 <= 36:
                            EXITK.append((gx + dx2, gy + dy2, net))
                return gx * GRID, gy * GRID
        return None

    pseudo = []       # (net, x, y) exit points replacing the row pads
    bus_done = set()
    direct_pads = set()
    n_lanes = 0

    def emit_lane(net, pads, lane_y, w, side_, r):
        ex, ex_dy = None, 0.0
        for dy in (0.0, -0.45, 0.45, -0.9, 0.9, -1.35, 1.35, -1.8, 1.8):
            ex = exit_via(net, side_, r, lane_y + dy)
            if ex is not None:
                ex_dy = dy
                break
        if ex is None:
            stats.append(f"no exit via for {net} row lane at y {lane_y}")
            return None
        ex_x, ex_y = ex
        if abs(ex_dy) > 1e-6:
            TRK.append((ex_x, lane_y, ex_x, ex_y, 0.3, "B.Cu", net))
            mark_seg(ex_x, lane_y, ex_x, ex_y, 0.3, 1, net)
        xs = [p["x"] for p in pads]
        far = max(xs) if side_ == "east" else min(xs)
        x0, x1 = min(far, ex_x) - 0.2, max(far, ex_x) + 0.2
        TRK.append((x0, lane_y, x1, lane_y, w, "B.Cu", net))
        mark_seg(x0, lane_y, x1, lane_y, w, 1, net)
        for p in pads:
            TRK.append((p["x"], p["y"], p["x"], lane_y, 0.3, "B.Cu", net))
            mark_seg(p["x"], p["y"], p["x"], lane_y, 0.3, 1, net)
            bus_done.add((net, round(p["x"], 3), round(p["y"], 3)))
        pseudo.append((net, ex_x, ex_y))
        return ex

    for r in (0, 1):
        pads_r = rowy.get(r, [])
        runs = runs_of(pads_r)
        kept = []
        for run in runs:
            net = run[0]["net"]
            if side(net) == "east" and abs(run[-1]["x"] - row_max_x[r]) < 0.05:
                for p_ in run:
                    pseudo.append((p_["net"], p_["x"], p_["y"]))
                    direct_pads.add((p_["net"], round(p_["x"], 3), round(p_["y"], 3)))
                continue
            if side(net) == "west" and abs(run[0]["x"] - row_min_x[r]) < 0.05:
                for p_ in run:
                    pseudo.append((p_["net"], p_["x"], p_["y"]))
                    direct_pads.add((p_["net"], round(p_["x"], 3), round(p_["y"], 3)))
                continue
            kept.append(run)
        if r == 0:                      # top row: motors wide, VBAT split
            motor = [run for run in kept if run[0]["net"].startswith("MOTOR")]
            motor.sort(key=lambda run: -max(p["x"] for p in run))
            for i, run in enumerate(motor):
                if emit_lane(run[0]["net"], run, 34.7 - 1.0 * i, 0.8, "east", 0):
                    n_lanes += 1
            other0 = [run for run in kept if run not in motor
                      and run[0]["net"] != "VBAT"]
            other0.sort(key=lambda run: -max(q["x"] for q in run))
            y0s = [33.2, 32.7, 32.2, 31.7, 31.2, 30.7, 30.2]
            for i, run in enumerate(other0):
                ly = y0s[i] if i < len(y0s) else 30.2
                if emit_lane(run[0]["net"], run, ly, 0.3, side(run[0]["net"]), 0):
                    n_lanes += 1
            for run in kept:
                if run in motor:
                    continue
                net = run[0]["net"]
                if net == "VBAT":
                    if max(p["x"] for p in run) > 38.5:
                        ly, w, sd = 35.45, 0.3, "east"
                    elif min(p["x"] for p in run) < 27.5:
                        ly, w, sd = 34.55, 0.3, "west"
                    else:
                        ly, w, sd = 36.4, 0.25, "east"
                    if emit_lane(net, run, ly, w, sd, 1):
                        n_lanes += 1
        else:                           # bottom row: all west except CPL
            west = [run for run in kept if side(run[0]["net"]) == "west"]
            west.sort(key=lambda run: -max(p["x"] for p in run))
            ys = [37.3, 37.75, 38.2, 39.45, 39.9, 40.35, 40.8, 41.25,
                  41.7, 42.15, 42.6, 43.95]
            for i, run in enumerate(west):
                ly = ys[i] if i < len(ys) else 43.95
                if emit_lane(run[0]["net"], run, ly, 0.3, "west", 1):
                    n_lanes += 1
            for run in kept:
                if run in west:
                    continue
                if run[0]["net"] == "CPL":
                    if emit_lane("CPL", run, 36.8, 0.25, "east", 1):
                        n_lanes += 1

    # rewrite targets: bus-ed row pads are replaced by their lane exits
    stats.append(f"row-bus: {n_lanes} lanes, {len(pseudo)} exit points, "
                 f"{len(bus_done)} row pads bus-ed")

    # ---- GND via fan-out, pass 1 BEFORE routing: EP thermal grids + IC in-pad vias
    OBS = [np.zeros((NY, NX), bool)]   # mutable: pass 2 adds the routed traces
    for p in PADS:
        if p["net"] == "GND" and p["pth"]:
            continue
        if p["net"] != "GND":
            mark_rect(OBS[0], p["x"], p["y"], p["w"], p["h"], 0.02)
    for hx, hy in HOLES:
        mark(OBS[0], hx, hy, 1.35)
    c = int(math.ceil(1.0 / GRID))
    OBS[0][:c, :] = True; OBS[0][NY - c:, :] = True
    OBS[0][:, :c] = True; OBS[0][:, NX - c:] = True
    allB = None
    for mask in tm[1].values():
        allB = mask.copy() if allB is None else (allB | mask)
    if allB is not None:
        OBS[0] = OBS[0] | dilate(allB, VIA_SIZE / 2 + CLEAR)
    vblock = np.zeros((NY, NX), bool)
    r1 = int(math.ceil((VIA_SIZE / 2 + CLEAR) / GRID))

    def via_ok(x, y):
        obs = OBS[0]
        gx, gy = int(round(x / GRID)), int(round(y / GRID))
        if gx < 1 or gy < 1 or gx > NX - 2 or gy > NY - 2:
            return False
        if obs[max(0, gy - r1):gy + r1 + 1, max(0, gx - r1):gx + r1 + 1].any():
            return False
        r2 = int(math.ceil(0.75 / GRID))
        if vblock[max(0, gy - r2):gy + r2 + 1, max(0, gx - r2):gx + r2 + 1].any():
            return False
        for cells in via_cells.values():
            for (ox, oy) in cells:
                if (ox - gx) ** 2 + (oy - gy) ** 2 < 24.0:   # keep >= ~0.61 mm apart
                    return False
        return True

    def add_via(x, y, net="GND"):
        gx, gy = int(round(x / GRID)), int(round(y / GRID))
        VIAS.append((gx * GRID, gy * GRID, net))
        mark(vblock, gx * GRID, gy * GRID, 0.75)
        via_cells.setdefault(net, []).append((gx, gy))
        return True


    gnd_smd = [p for p in PADS if p["net"] == "GND" and not p["pth"]]
    pad_count = {}
    for p in PADS:
        pad_count[p["ref"]] = pad_count.get(p["ref"], 0) + 1
    ep_of = {}
    for p in gnd_smd:
        a = p["w"] * p["h"]
        if p["ref"] not in ep_of or a > ep_of[p["ref"]][0]:
            ep_of[p["ref"]] = (a, p)
    n_thermal = n_pad = n_off = n_miss = 0
    deferred = []
    seen = set()
    for p in gnd_smd:
        key = (round(p["x"], 2), round(p["y"], 2), round(p["w"], 2), round(p["h"], 2))
        if key in seen:
            continue
        seen.add(key)
        pw_, ph_ = p["w"], p["h"]
        big_a, big = ep_of[p["ref"]]
        if p is not big:
            bw, bh = big["w"], big["h"]
            if abs(p["x"] - big["x"]) <= bw / 2 + 0.05 and abs(p["y"] - big["y"]) <= bh / 2 + 0.05:
                continue     # sits inside the exposed pad; the EP via grid ties it down
        if pw_ * ph_ >= 25.0:            # exposed pad: thermal via grid
            if max(pw_, ph_) >= 10:      # big EP: adaptive scan, dodging bus copper
                y0, y1 = p["y"] - ph_ / 2 + 0.9, p["y"] + ph_ / 2 - 0.9
                yy = y0
                while yy <= y1 + 1e-9 and n_thermal < 16:
                    xx = p["x"] - pw_ / 2 + 1.0
                    while xx <= p["x"] + pw_ / 2 - 1.0 + 1e-9 and n_thermal < 16:
                        if via_ok(round(xx, 3), round(yy, 3)):
                            add_via(round(xx, 3), round(yy, 3)); n_thermal += 1
                        xx += 1.0
                    yy += 0.8
                continue
            ins_x = min(1.2, pw_ / 5)
            ins_y = min(1.0, ph_ / 5)
            step = 2.5
            xs = []
            x = p["x"] - pw_ / 2 + ins_x
            while x <= p["x"] + pw_ / 2 - ins_x + 1e-9:
                xs.append(round(x, 3)); x += step
            ys = []
            y = p["y"] - ph_ / 2 + ins_y
            while y <= p["y"] + ph_ / 2 - ins_y + 1e-9:
                ys.append(round(y, 3)); y += step
            for vx in xs:
                for vy in ys:
                    if via_ok(vx, vy):
                        add_via(vx, vy); n_thermal += 1
            continue
        if (min(p["w"], p["h"]) >= 0.85 and pad_count.get(p["ref"], 0) >= 8
                and via_ok(p["x"], p["y"])):
            add_via(p["x"], p["y"]); n_pad += 1
            continue
        deferred.append(p)   # small-pad tie-downs wait for pass 2, after routing

    by_net = {}
    for p in PADS:
        if p["net"] and p["net"] != "GND":
            key = (p["net"], round(p["x"], 3), round(p["y"], 3))
            if key in bus_done:
                continue
            by_net.setdefault(p["net"], []).append(p)
    for i, (bnet, bx, by) in enumerate(pseudo):
        if (bnet, round(bx, 3), round(by, 3)) in direct_pads:
            continue
        by_net.setdefault(bnet, []).append(dict(
            ref=bnet + "-bus", num=f"exit{i + 1}", x=bx, y=by, w=0.45, h=0.45,
            net=bnet, pth=False, rot=0))
    order = list(dict.fromkeys(n for n in nets if n in by_net))
    prio = {"MOTOR_L1": 0, "MOTOR_L2": 1, "MOTOR_R1": 2, "MOTOR_R2": 3,
            "VBAT": 4, "5V": 5, "3V3": 6}
    order.sort(key=lambda n: (prio.get(n, 10), -net_width(n), NET_ID[n]))

    for net in order:
        pads = by_net[net]
        if len(pads) < 2:
            continue
        w = net_width(net)
        occ = build_occ(net, w)
        seen, uniq = set(), []
        for q in pads:
            k = (q["ref"], q["num"], round(q["x"], 3), round(q["y"], 3))
            if k not in seen:
                seen.add(k); uniq.append(q)
        pads = uniq
        chain = [pads[0]]
        rest = pads[1:]
        conn = [pads[0]]
        legs = []
        while rest:
            best = None
            for c in conn:
                for q in rest:
                    d = (q["x"] - c["x"]) ** 2 + (q["y"] - c["y"]) ** 2
                    if best is None or d < best[0]:
                        best = (d, c, q)
            legs.append((best[2], best[1]))
            conn.append(best[2])
            rest.remove(best[2])
        legs.sort(key=lambda ab: (ab[0]["x"] - ab[1]["x"]) ** 2 +
                  (ab[0]["y"] - ab[1]["y"]) ** 2)
        for a, b in legs:
            legs_total += 1
            is_lane = "bus.exit" in a["ref"] + b["ref"]
            west_leg = (net == "VBAT" and not is_lane
                        and max(a["x"], b["x"]) < 28.5
                        and max(a["y"], b["y"]) <= 36.6)
            w_used = w
            path = None
            if west_leg:
                # keep the west B.Cu clear for the row-lane escape highway:
                # west VBAT legs route on F.Cu first, B.Cu only as fallback
                occF = build_occ(net, w)
                occF[1][:] = 1
                path = astar(occF, a["x"], a["y"], b["x"], b["y"])
                if path is None and w > 0.4:
                    occF2 = build_occ(net, 0.3)
                    occF2[1][:] = 1
                    w_used = 0.3
                    path = astar(occF2, a["x"], a["y"], b["x"], b["y"])
                if path is None:
                    w_used = 0.25
                    occF3 = build_occ(net, 0.25)
                    occF3[1][:] = 1
                    path = astar(occF3, a["x"], a["y"], b["x"], b["y"])
            if path is None:
                path = astar(occ, a["x"], a["y"], b["x"], b["y"])
            if path is None and w >= 1.0:
                w_used = max(0.8, w * 0.5)
                occ2 = build_occ(net, w_used)
                path = astar(occ2, a["x"], a["y"], b["x"], b["y"])
            if path is None and w > 0.4:
                w_used = 0.3
                occ2 = build_occ(net, w_used)
                path = astar(occ2, a["x"], a["y"], b["x"], b["y"])
            if path is None and w > 0.3:
                w_used = 0.25
                occ2 = build_occ(net, 0.25)
                path = astar(occ2, a["x"], a["y"], b["x"], b["y"])
            if path is None and w > 0.25:
                w_used = 0.2
                occ2 = build_occ(net, 0.2)
                path = astar(occ2, a["x"], a["y"], b["x"], b["y"])
            if path is None:
                occ0 = build_occ(net, w)
                ax_, ay_ = int(round(a["x"] / GRID)), int(round(a["y"] / GRID))
                bx_, by_ = int(round(b["x"] / GRID)), int(round(b["y"] / GRID))
                sb = bool(occ0[0][ay_, ax_])
                gb = bool(occ0[0][by_, bx_])
                rk = reach(occ0, a["x"], a["y"], b["x"], b["y"])
                def blockers(xmm, ymm, occd):
                    out = []
                    gx0, gy0 = int(round(xmm / GRID)), int(round(ymm / GRID))
                    R = int(1.2 / GRID)
                    for gy in range(max(0, gy0 - R), min(NY, gy0 + R + 1)):
                        for gx in range(max(0, gx0 - R), min(NX, gx0 + R + 1)):
                            for li in (0, 1):
                                if not occd[li][gy, gx]:
                                    continue
                                x_, y_ = gx * GRID, gy * GRID
                                tag = None
                                for q in PADS:
                                    if q["net"] == net:
                                        continue
                                    if rect_gap(x_, y_, q) <= 1e-6:
                                        tag = f"pad {q['ref']}.{q['num']}({q['net']})"
                                        break
                                if tag is None:
                                    for vnet, cells in via_cells.items():
                                        if vnet == net:
                                            continue
                                        for (ox, oy) in cells:
                                            d = math.hypot((ox - gx) * GRID,
                                                           (oy - gy) * GRID)
                                            if d <= 0.58:
                                                tag = f"via({vnet})@({ox*GRID:.2f},{oy*GRID:.2f})"
                                                break
                                        if tag:
                                            break
                                if tag is None:
                                    for n_, mask in tm[0].items():
                                        if n_ != net and mask[gy, gx]:
                                            tag = f"traceF({n_})"
                                            break
                                if tag is None:
                                    for n_, mask in tm[1].items():
                                        if n_ != net and mask[gy, gx]:
                                            tag = f"traceB({n_})"
                                            break
                                if tag is None:
                                    for hx, hy in HOLES:
                                        if math.hypot(x_ - hx, y_ - hy) < 1.9:
                                            tag = "mounting hole"
                                            break
                                if tag is None:
                                    tag = "edge"
                                k = (tag, round(x_, 1), round(y_, 1))
                                if k not in out:
                                    out.append(k)
                    return out[:14]
                if True:
                    sb2, gb2 = sb, gb
                    sb = gb = True
                    if sb2 or gb2 or True:
                        print(f"BLOCKERS start {net} {a['ref']}.{a['num']}({a['x']:.2f},{a['y']:.2f}): "
                              + "; ".join(t[0] for t in blockers(a["x"], a["y"], occ0)))
                    if gb:
                        print(f"BLOCKERS goal {net} {b['ref']}.{b['num']}({b['x']:.2f},{b['y']:.2f}): "
                              + "; ".join(t[0] for t in blockers(b["x"], b["y"], occ0)))
                    if net in DEBUG_NETS:
                        x0d = max(0, int(min(a["x"], b["x"]) / GRID) - 64)
                        x1d = min(NX, int(max(a["x"], b["x"]) / GRID) + 65)
                        y0d = max(0, int(min(a["y"], b["y"]) / GRID) - 48)
                        y1d = min(NY, int(max(a["y"], b["y"]) / GRID) + 49)
                        for li, ln in ((0, "F"), (1, "B")):
                            print(f"--- {net} {a['ref']}.{a['num']}({a['x']:.2f},{a['y']:.2f})"
                                  f" -> {b['ref']}.{b['num']}({b['x']:.2f},{b['y']:.2f}) layer {ln}"
                                  f" x[{x0d*GRID:.1f},{x1d*GRID:.1f}] y[{y0d*GRID:.1f},{y1d*GRID:.1f}]")
                            for gy in range(y0d, y1d, 2):
                                row = ""
                                for gx in range(x0d, x1d, 2):
                                    c = "#" if occ0[li][gy, gx] else "."
                                    if (gx, gy) == (int(round(a["x"]/GRID)), int(round(a["y"]/GRID))):
                                        c = "S"
                                    if (gx, gy) == (int(round(b["x"]/GRID)), int(round(b["y"]/GRID))):
                                        c = "G"
                                    row += c
                                print(f"{gy*GRID:5.2f} {row}")
                unrouted.append(f"{net}: {a['ref']}.{a['num']} - {b['ref']}.{b['num']}"
                                f" | start_blocked={sb} goal_blocked={gb} reachable={rk}")
                continue
            legs_done += 1
            segs, vs = path_to_segs(path, w_used)
            for (x1, y1, x2, y2, layer) in segs:
                TRK.append((x1, y1, x2, y2, w_used, layer, net))
                mark_seg(x1, y1, x2, y2, w_used, 0 if layer == "F.Cu" else 1, net)
                total_len += math.hypot(x2 - x1, y2 - y1)
            for (vx, vy) in vs:
                VIAS.append((vx, vy, net))
                via_cells.setdefault(net, []).append(
                    (int(round(vx / GRID)), int(round(vy / GRID))))

    # ---- diagnostic: where does each net's B copper sit in the west?
    for nm in ("VBAT", "3V3", "SW", "5V"):
        xs = [(x1, y1, x2, y2) for (x1, y1, x2, y2, w_, layer, nn) in TRK
              if nn == nm and layer == "B.Cu"]
        west = [t for t in xs if min(t[0], t[2]) < 28 and max(t[1], t[3]) > 33]
        print(f"BSEG {nm}: total {len(xs)} B segs, west-south {len(west)}")
        for t in west[:20]:
            print(f"   ({min(t[0], t[2]):.2f},{min(t[1], t[3]):.2f})-({max(t[0], t[2]):.2f},{max(t[1], t[3]):.2f})")

    # ---- pass 2: tie down the deferred pads and stitch the pour, around the traces
    allT = None
    for mask in tm[0].values():
        allT = mask.copy() if allT is None else (allT | mask)
    for mask in tm[1].values():
        allT = mask.copy() if allT is None else (allT | mask)
    if allT is not None:
        OBS[0] = OBS[0] | dilate(allT, VIA_SIZE / 2 + CLEAR)
    n_stitch = 0
    for p in deferred:
        if min(p["w"], p["h"]) >= 0.85 and via_ok(p["x"], p["y"]):
            add_via(p["x"], p["y"]); n_pad += 1
            continue
        done = False
        for dx, dy in ((p["w"] / 2 + 1.0, 0), (-(p["w"] / 2 + 1.0), 0),
                       (0, p["h"] / 2 + 1.0), (0, -(p["h"] / 2 + 1.0)),
                       (1.3, 1.3), (-1.3, 1.3), (1.3, -1.3), (-1.3, -1.3)):
            if via_ok(p["x"] + dx, p["y"] + dy):
                add_via(p["x"] + dx, p["y"] + dy); n_off += 1
                done = True
                break
        if not done:
            n_miss += 1
            stats.append(f"GND via could not be placed for {p['ref']}.{p['num'] or 'pad'}")
    for gy in range(4, NY - 4, 14):
        for gx in range(4, NX - 4, 14):
            if via_ok(gx * GRID, gy * GRID):
                add_via(gx * GRID, gy * GRID); n_stitch += 1

    stats.append(f"routing: {legs_done}/{legs_total} legs routed, "
                 f"{len(TRK)} track segments, {len(VIAS)} vias "
                 f"(GND: {n_thermal} thermal + {n_pad} in-pad + {n_off} offset, "
                 f"{n_miss} missed), total trace {total_len:.0f} mm")
    for u_ in unrouted:
        stats.append(f"UNROUTED {u_}")
    zone = [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)]
    return TRK, VIAS, [zone, zone], stats
