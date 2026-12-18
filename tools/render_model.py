"""Photoreal-ish renders of the Achilles v3 assembly from its STEP file.

Custom z-buffer rasterizer: per-pixel Phong shading, three-light studio setup,
soft projected ground shadow, 2x supersampling. No OpenGL needed.
Usage: python3 tools/render_model.py still|turntable|all
"""
import math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEP = os.path.join(HERE, "cad", "out", "achilles_v3_rev0-4.step")
OUT = os.path.join(HERE, "media", "cad")

# ---------------------------------------------------------------- materials
MATS = {
    # name: (r,g,b, spec_strength, shininess, is_mirror)
    "uhmw":      (0.95, 0.94, 0.92, 0.35, 40),
    "ar500":     (0.27, 0.29, 0.33, 0.60, 80),
    "alu":       (0.68, 0.70, 0.73, 0.75, 90),
    "steel":     (0.55, 0.57, 0.61, 0.85, 130),
    "mot_dark":  (0.13, 0.13, 0.14, 0.40, 50),
    "mot_body":  (0.45, 0.46, 0.48, 0.65, 80),
    "rubber":    (0.09, 0.09, 0.10, 0.10, 14),
    "graphite":  (0.16, 0.17, 0.18, 0.35, 40),
    "pcb":       (0.05, 0.24, 0.13, 0.25, 30),
    "brass":     (0.65, 0.50, 0.22, 0.70, 90),
}

def classify(c, size):
    """Map a solid (centroid, bbox size) to a material name. Order matters."""
    x, y, z = c
    sx, sy, sz = size
    if max(sx, sy, sz) < 7 and min(sx, sy, sz) < 2:    # blade teeth
        return "steel"
    if sz < 2.5 and sx < 8 and sy < 8:                 # shaft collars
        return "steel"
    if sy < 2.5 and abs(y - (-92)) < 1:                # blade disc / teeth plane
        return "steel" if sx > 20 else "steel"
    if sx > 80 and sy < 3 and abs(y + 92) < 2:         # blade disc
        return "steel"
    if abs(y + 92) < 0.5 and sx < 20 and sz < 5:       # hub/shaft bits
        return "steel"
    if abs(y + 92) < 2 and z > 60 and sx > 80:          # blade shroud (UHMW)
        return "uhmw"
    if abs(y + 90) < 3 and sx > 100 and sz < 50:        # AR500 wedge
        return "ar500"
    if sx > 140:                                       # deck / rear wall
        return "uhmw"
    if abs(sx - 9.5) < 0.5 and abs(sy - 130) < 1:      # side rails
        return "uhmw"
    if abs(y + 96) < 3 and sx > 100:                   # wedge
        return "ar500"
    if abs(y + 92) < 2 and sy < 20 and sx < 120:       # shroud + posts
        return "uhmw" if sz > 30 and sx < 12 else "uhmw"
    if abs(y + 92) < 1 and sz < 12 and sx > 90:        # shroud
        return "uhmw"
    if abs(y + 89) < 2 and sx < 40:                    # weapon motor stack
        return "mot_dark" if sz > 3 else "steel"
    if abs(y + 74) < 1.5 and sz > 40:                  # motor mount plate
        return "alu"
    if abs(y - 52) < 2 and sx < 70 and sz < 30:        # gearmotor bodies
        return "mot_body" if sy < 23 else "mot_dark"
    if abs(y - 88) < 2 and sx > 11:                    # wheels
        return "rubber"
    if abs(y - 18) < 2 and sx > 60:                    # battery
        return "graphite"
    if abs(y + 12) < 2 and sz < 3:                     # PCB
        return "pcb"
    if sz > 30 and sx < 12:                            # standoffs/posts
        return "alu"
    return "alu"

# ---------------------------------------------------------------- meshes
def load_meshes(path, tol=0.15):
    from build123d import import_step
    shape = import_step(path)
    meshes = []
    for s in shape.solids():
        verts, tris = s.tessellate(tol)
        v = np.array([(p.X, p.Y, p.Z) for p in verts], dtype=np.float64)
        t = np.array(tris, dtype=np.int64)
        meshes.append((v, t))
    return meshes

def solid_meta(v, t):
    c = v.mean(axis=0)
    size = v.max(axis=0) - v.min(axis=0)
    return c, size

# ---------------------------------------------------------------- rasterizer
def unit(a):
    n = np.linalg.norm(a)
    return a / n

def vertex_normals(v, t):
    fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    ln = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = fn / np.maximum(ln, 1e-12)
    vn = np.zeros_like(v)
    for k in range(3):
        np.add.at(vn, t[:, k], fn)
    ln = np.linalg.norm(vn, axis=1, keepdims=True)
    return fn, vn / np.maximum(ln, 1e-12)

def render(meshes, yaw, pitch, dist, W, H, ss=2, fov=35.0,
           bg_top=(0.055, 0.055, 0.065), bg_bot=(0.12, 0.12, 0.135)):
    Ws, Hs = W * ss, H * ss
    all_v = np.vstack([v for v, t in meshes])
    lo, hi = all_v.min(axis=0), all_v.max(axis=0)
    target = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2,
                       lo[2] + (hi[2] - lo[2]) * 0.42])
    yr, pr = math.radians(yaw), math.radians(pitch)
    eye = target + dist * np.array([math.cos(pr) * math.cos(yr),
                                    math.cos(pr) * math.sin(yr), math.sin(pr)])
    fwd = unit(target - eye)
    right = unit(np.cross(fwd, np.array([0.0, 0.0, 1.0])))
    up = np.cross(right, fwd)
    fl = 0.5 * max(Ws, Hs) / math.tan(math.radians(fov) / 2)

    def project(p):
        d = p - eye
        xc, yc, zc = d @ right, d @ up, d @ fwd
        sx = Ws / 2 + fl * xc / zc
        sy = Hs / 2 - fl * yc / zc
        return sx, sy, zc

    l1 = unit(np.array([-0.35, -0.55, 0.85]))      # key: front-high
    l2 = unit(np.array([0.75, 0.30, 0.25]))        # fill: right
    l3 = unit(np.array([0.10, 0.90, 0.35]))        # rim: behind
    amb = 0.22

    img = np.zeros((Hs, Ws, 3))
    zbuf = np.full((Hs, Ws), np.inf)
    for v, t in meshes:
        c, size = solid_meta(v, t)
        mat = MATS[classify(c, size)]
        alb = np.array(mat[:3]); ks, shin = mat[3], mat[4]
        fn, vn = vertex_normals(v, t)
        P = project(v)
        sx, sy, zc = P
        for fi, tri in enumerate(t):
            x0, x1 = int(max(0, np.floor(sx[tri].min()))), int(min(Ws - 1, np.ceil(sx[tri].max())))
            y0, y1 = int(max(0, np.floor(sy[tri].min()))), int(min(Hs - 1, np.ceil(sy[tri].max())))
            if x1 < x0 or y1 < y0:
                continue
            ax, ay, az = sx[tri[0]], sy[tri[0]], zc[tri[0]]
            bx, by, bz = sx[tri[1]], sy[tri[1]], zc[tri[1]]
            cx, cy, cz = sx[tri[2]], sy[tri[2]], zc[tri[2]]
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9:
                continue
            nrm = fn[fi]
            if nrm @ (eye - v[tri[0]]) < 0:            # backface
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
            w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
            w2 = 1.0 - w0 - w1
            m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not m.any():
                continue
            z = w0 * az + w1 * bz + w2 * cz
            sub_z = zbuf[y0:y1 + 1, x0:x1 + 1]
            upd = m & (z < sub_z)
            if not upd.any():
                continue
            # interpolated world normal (Gouraud verts, Phong pixels)
            nw = (w0[:, :, None] * vn[tri[0]] + w1[:, :, None] * vn[tri[1]]
                  + w2[:, :, None] * vn[tri[2]])
            ln = np.linalg.norm(nw, axis=2, keepdims=True)
            nw = nw / np.maximum(ln, 1e-12)
            ndl1 = np.clip(nw @ l1, 0, None)[:, :, None]
            ndl2 = np.clip(nw @ l2, 0, None)[:, :, None]
            ndl3 = np.clip(nw @ l3, 0, None)[:, :, None]
            # view dir per pixel ~ eye - surface point; approximate with face
            # center view for the specular term (stable, cheap)
            p0 = v[tri].mean(axis=0)
            vdir = unit(eye - p0)
            h1 = unit(l1 + vdir)
            sp = np.clip(nw @ h1, 0, None) ** shin
            shade = alb * (amb + 0.95 * ndl1 + 0.32 * ndl2 + 0.22 * ndl3)
            shade += ks * sp[:, :, None] * np.array([1.0, 1.0, 1.02])
            rim = (1 - np.clip(nw @ vdir, 0, None)) ** 3.0
            shade += 0.10 * rim[:, :, None] * alb + 0.05 * rim[:, :, None]
            sub_i = upd
            sub_z[sub_i] = z[sub_i]
            img[y0:y1 + 1, x0:x1 + 1][sub_i] = np.clip(shade[sub_i], 0, 1)

    # background gradient + soft shadow from projected silhouette
    gy = np.linspace(0, 1, Hs)[:, None]
    grad = np.array(bg_top) + (np.array(bg_bot) - np.array(bg_top)) * gy
    mask = zbuf < np.inf
    # project along key light to z = lo.z + 0.05 plane
    ground = lo[2] + 0.05
    dirv = -l1
    sh_mask = np.zeros((Hs // 2, Ws // 2), bool)
    for v, t in meshes:
        if v[:, 2].min() > ground + 15:                # contact shadow only
            continue
        hh = v[:, 2] - ground
        gp = v - dirv * (hh[:, None] / dirv[2])
        d = gp - eye
        xc, yc, zc = d @ right, d @ up, d @ fwd
        ok = zc > 0.1
        sxg_all = (Ws / 2 + fl * xc / np.where(ok, zc, 1)) / (2 * ss)
        syg_all = (Hs / 2 - fl * yc / np.where(ok, zc, 1)) / (2 * ss)
        H2, W2 = sh_mask.shape
        for tx in t[ok[t].all(axis=1)]:
            if len(set(tx)) < 3:
                continue
            x0, x1 = int(max(0, np.floor(sxg_all[tx].min()))), int(min(W2 - 1, np.ceil(sxg_all[tx].max())))
            y0, y1 = int(max(0, np.floor(syg_all[tx].min()))), int(min(H2 - 1, np.ceil(syg_all[tx].max())))
            if x1 < x0 or y1 < y0:
                continue
            ax, ay = sxg_all[tx[0]], syg_all[tx[0]]
            bx, by = sxg_all[tx[1]], syg_all[tx[1]]
            cx, cy = sxg_all[tx[2]], syg_all[tx[2]]
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9:
                continue
            gx, gyy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gyy - cy)) / den
            w1 = ((cy - ay) * (gx - cx) + (ax - cy) * (gyy - cy)) / den
            sh_mask[y0:y1 + 1, x0:x1 + 1] |= (w0 >= 0) & (w1 >= 0) & (1 - w0 - w1 >= 0)
    from PIL import Image, ImageFilter
    simg = Image.fromarray((sh_mask * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(radius=2.5))
    soft_small = np.asarray(simg, dtype=np.float64)[:, :, None] / 255.0
    soft = np.asarray(Image.fromarray(
        (soft_small[:, :, 0] * 255).astype(np.uint8)).resize((Ws, Hs),
        Image.BILINEAR), dtype=np.float64)[:, :, None] / 255.0
    # composite: where the model drew, use img; else background darkened by shadow
    model_px = mask[:, :, None]
    bg = grad[:, None, :] * (1 - 0.40 * soft)
    out_full = np.where(model_px, img, bg)
    # downsample
    out = out_full.reshape(H, ss, W, ss, 3).mean(axis=(1, 3))
    out = np.clip(out, 0, 1) ** (1.0 / 1.25)
    return (out * 255).astype(np.uint8)

VIEWS = {
    "iso": (35, -125, 430),
    "front_wedge": (12, -165, 400),
    "side_blade": (10, -75, 400),
    "top": (86, -90, 430),
}

def stills(tol=0.12, W=1400, H=1050):
    meshes = load_meshes(STEP, tol)
    for name, (pitch, yaw, dist) in VIEWS.items():
        a = render(meshes, yaw, pitch, dist, W, H, ss=2)
        path = os.path.join(OUT, f"v3_rev04_{name}.png")
        from PIL import Image
        Image.fromarray(a).save(path)
        print("wrote", path)

def turntable(frames=44, W=560, H=420, tol=0.25):
    from PIL import Image
    meshes = load_meshes(STEP, tol)
    imgs = []
    for i in range(frames):
        yaw = -125 + 360.0 * i / frames
        a = render(meshes, yaw, 22, 430, W, H, ss=1)
        imgs.append(Image.fromarray(a))
        if i % 8 == 0:
            print("frame", i)
    imgs[0].save(os.path.join(OUT, "turntable.gif"), save_all=True,
                 append_images=imgs[1:], duration=90, loop=0)
    print("wrote turntable.gif")

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode in ("stills", "all"):
        stills()
    if mode in ("turntable", "all"):
        turntable()
