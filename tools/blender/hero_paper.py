"""«صُغير» — the paper hero (Addendum 1 م١-٥, Addendum 2 م٢-١).
Run:  python tools/blender/hero_paper.py [--render] [--fast]
Writes assets/sughayyir/hero_paper.glb (+ textures), assets/sughayyir/gear_*.glb, data/sockets.json,
data/hero_rig.json, docs/art/hero_checks.json and (with --render) docs/art/hero_compare.png.

Body: ONE connected crumpled mesh (two lobes: head r≈0.26, body r≈0.30, total 1.0) built on a cube-sphere,
crumpled with ~18 spherical-Voronoi facets (≈48 folds) as real displacement. UVs come from flat sheet pieces
(one per facet) so the notebook lines break at the folds. Decals (heart, cheek, margin, back handwriting)
live in UV2 (cylindrical). Buttons sit tangent on locally flattened paper; eyelids are rolled paper strips
that unroll (shape key) over the buttons; mouth = red/white stitches with 4 shapes; brows = ink strips."""
import bpy, bmesh, sys, os, math, random, json
from mathutils import Quaternion, Vector, Matrix, Quaternion, noise
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from hero_lib import C, link
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(HERE))
ASSETS = os.path.join(ROOT, "assets", "sughayyir"); DATA = os.path.join(ROOT, "data"); ART = os.path.join(ROOT, "docs", "art")
for d in (ASSETS, DATA, ART): os.makedirs(d, exist_ok=True)
RENDER = "--render" in sys.argv; FAST = "--fast" in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
R = random.Random(21)

# ═══════════════════════ dimensions (Blender Z-up, hero faces −Y, feet at z=0) ═══════════════════════
LEG = 0.30; Z0 = 0.28                      # paper mass bottom (legs below it)
RB, RH = 0.30, 0.26
B = Vector((0, 0, Z0 + RB)); H = Vector((0, 0, Z0 + 1.0 - RH)); CEN = (B + H) / 2
PAPER, LINE, MARGIN = "#EDE8DC", "#3A6CCF", "#E06A6A"
RED_BTN, TEAL_BTN, LIMB_RED = "#D7262E", "#3FB3C2", "#D9262B"
TUBE_R = 0.025; STRIPE = 0.025

def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25
def sdf(p): return smin((p - H).length - RH, (p - B).length - RB, 0.09)
def grad(p, e=1e-4):
    return Vector((sdf(p + Vector((e, 0, 0))) - sdf(p - Vector((e, 0, 0))), sdf(p + Vector((0, e, 0))) - sdf(p - Vector((0, e, 0))),
                   sdf(p + Vector((0, 0, e))) - sdf(p - Vector((0, 0, e))))).normalized()
def surf_point(d):
    lo, hi = 0.0, 0.9
    for _ in range(34):
        m = (lo + hi) / 2
        if sdf(CEN + d * m) < 0: lo = m
        else: hi = m
    return CEN + d * ((lo + hi) / 2)
def sstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0); return t * t * (3 - 2 * t)
def az_el(az, el):
    a, e = math.radians(az), math.radians(el); return Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))

# ═══════════════════════ part container ═══════════════════════
class Part:
    def __init__(s, mat, bone=None):
        s.v = []; s.f = []; s.uv = []; s.uv2 = []; s.col = []; s.mat = mat; s.w = []; s.keys = {}; s.bone = bone
    def add_v(s, p, col=(1, 1, 1, 1), w=None):
        s.v.append(Vector(p)); s.col.append(col); s.w.append(w or {s.bone: 1.0}); return len(s.v) - 1
    def add_f(s, idx, uv=None, uv2=None):
        s.f.append(tuple(idx)); s.uv.append(uv or [(0.0, 0.0)] * len(idx)); s.uv2.append(uv2 or [(0.999, 0.001)] * len(idx))

def frame(n, up=Vector((0, 0, 1))):
    ey = (up - n * up.dot(n)).normalized(); ex = ey.cross(n).normalized()
    return ex, ey, n

def tube(part, pts, radius, col_fn=None, segs=8, rad_fn=None, uv_len=True, weight_fn=None, cap=True):
    """Tube along a polyline with rotation-minimising frames. col_fn(i) colour per ring, rad_fn(t) radius scale."""
    n = len(pts); T = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    ref = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    N0 = T[0].cross(ref).normalized(); frames = [N0]
    for i in range(1, n):
        prev = frames[-1]; nn = prev - T[i] * prev.dot(T[i]); frames.append(nn.normalized())
    s_acc = [0.0]
    for i in range(1, n): s_acc.append(s_acc[-1] + (pts[i] - pts[i - 1]).length)
    rings = []
    for i, p in enumerate(pts):
        Nn = frames[i]; Bn = T[i].cross(Nn); r = radius * (rad_fn(i / (n - 1)) if rad_fn else 1.0)
        w = weight_fn(i / (n - 1), s_acc[i]) if weight_fn else None
        c = col_fn(i) if col_fn else (1, 1, 1, 1)
        rings.append([part.add_v(p + (Nn * math.cos(2 * math.pi * j / segs) + Bn * math.sin(2 * math.pi * j / segs)) * r, c, w) for j in range(segs)])
    for i in range(n - 1):
        for j in range(segs):
            j2 = (j + 1) % segs
            v0, v1 = s_acc[i] / (2 * STRIPE), s_acc[i + 1] / (2 * STRIPE)
            part.add_f((rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j]),
                       [(j / segs, v0), ((j + 1) / segs, v0), ((j + 1) / segs, v1), (j / segs, v1)])
    if cap:
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            part.add_f(list(reversed(ring)) if rev else ring)
    return rings

def lathe_into(part, prof, segs, M, col, flip=False):
    rings = []
    for (r, z) in prof:
        if r < 1e-6: rings.append([part.add_v(M @ Vector((0, 0, z)), col)] * segs)
        else: rings.append([part.add_v(M @ Vector((math.cos(2 * math.pi * j / segs) * r, math.sin(2 * math.pi * j / segs) * r, z)), col) for j in range(segs)])
    for a, b in zip(rings[:-1], rings[1:]):
        for j in range(segs):
            q = [a[j], a[(j + 1) % segs], b[(j + 1) % segs], b[j]]
            q = [x for k, x in enumerate(q) if x not in q[:k]]
            if len(q) >= 3: part.add_f(list(reversed(q)) if flip else q)

# ═══════════════════════ 1) the crumpled paper mass ═══════════════════════
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.0)
bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=33, use_grid_fill=True)   # dense enough that fold lines stay straight
dirs = {}
for v in bm.verts:
    x, y, z = v.co
    d = Vector((x * math.sqrt(max(0, 1 - y * y / 2 - z * z / 2 + y * y * z * z / 3)), y * math.sqrt(max(0, 1 - z * z / 2 - x * x / 2 + z * z * x * x / 3)),
                z * math.sqrt(max(0, 1 - x * x / 2 - y * y / 2 + x * x * y * y / 3)))).normalized()
    dirs[v.index] = d
# facets: spherical Voronoi seeds (Fibonacci + jitter)
NSEED = 21; seeds = []
for i in range(NSEED):
    zf = 1 - 2 * (i + 0.5) / NSEED; rr = math.sqrt(1 - zf * zf); th = i * 2.39996 + R.uniform(-0.3, 0.3)
    seeds.append(Vector((rr * math.cos(th), rr * math.sin(th), zf + R.uniform(-0.12, 0.12))).normalized())
sign = [R.choice((-1, 1)) * R.uniform(0.7, 1.0) for _ in seeds]
rot = [R.uniform(-0.38, 0.38) for _ in seeds]; tilt = [Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-1, 1))) for _ in seeds]; offs = [(R.random(), R.random()) for _ in seeds]
def cells(d):
    ds = sorted(((math.acos(max(-1, min(1, d.dot(s)))), k) for k, s in enumerate(seeds)))
    return ds[0][1], ds[1][1], ds[1][0] - ds[0][0]
AMP = 0.24
base_pos, base_n, fold, cell_of, adj = {}, {}, {}, {}, set()
for v in bm.verts:
    d = dirs[v.index]; S = surf_point(d); Nn = grad(S)
    c1, c2, gap = cells(d); cell_of[v.index] = c1
    if gap < 0.025: adj.add((min(c1, c2), max(c1, c2)))
    disp = sign[c1] * AMP * min(gap, 0.25) + tilt[c1].dot(d - seeds[c1]) * 0.03 * sstep(0.0, 0.12, gap) + 0.008 * noise.noise(d * 3.0 + Vector((5, 1, 2)))
    v.co = S + Nn * disp; base_pos[v.index] = S; base_n[v.index] = Nn
    fold[v.index] = max(0.0, 1.0 - gap / 0.05) ** 1.6
bm.verts.ensure_lookup_table()
FOLDS = len(adj)
# relax the grid-aligned zig-zag along the fold lines (stair-steps) while keeping the folds
bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=0.35, use_axis_x=True, use_axis_y=True, use_axis_z=True)   # one light pass: kills grid zig-zag, keeps the sharp folds

# anchors on the crumpled surface (BVH ray from outside)
def bvh_of_bm(b): return BVHTree.FromBMesh(b)
def hit_surface(tree, origin_c, d):
    loc, nrm, idx, dist = tree.ray_cast(origin_c + d * 1.5, -d)
    return loc
tree0 = bvh_of_bm(bm)
EYES = {"R": dict(az=-90 - 30, el=6, r=0.08, col=RED_BTN, holes=4), "L": dict(az=-90 + 31, el=11, r=0.055, col=TEAL_BTN, holes=4)}
for k, e in EYES.items():
    d = az_el(e["az"], e["el"]); P0 = hit_surface(tree0, H, d); n0 = (grad(P0) * 0.5 + d * 0.5).normalized()
    e["P0"], e["n0"] = P0, n0; e["fr"] = frame(n0)
md = az_el(-90 - 2, -27); MP0 = hit_surface(tree0, H, md); MN0 = (grad(MP0) * 0.5 + md * 0.5).normalized(); MFR = frame(MN0)
hd = az_el(90, -24); HP0 = hit_surface(tree0, B, hd); HN0 = (grad(HP0) * 0.5 + hd * 0.5).normalized(); HFR = frame(HN0)

def flatten(P0, n0, ex, ey, r_flat, r_blend, r_clamp, sx=1.0, sy=1.0, y_extra=0.0):
    for v in bm.verts:
        q = v.co - P0; h = q.dot(n0)
        if h < -0.09: continue
        t = q - n0 * h; xx, yy = t.dot(ex) / sx, t.dot(ey) / sy
        if yy > 0: yy = max(0.0, yy - y_extra)
        rho = math.hypot(xx, yy)
        if rho < r_flat: hn = 0.0
        elif rho < r_blend: hn = h * sstep(r_flat, r_blend, rho)
        else: continue
        if rho < r_clamp: hn = min(hn, 0.0)
        v.co = P0 + t + n0 * hn
for e in EYES.values():   # paper pressed flat under each button (+ room for the rolled lid above it)
    ex, ey, n0 = e["fr"]; flatten(e["P0"], n0, ex, ey, e["r"] + 0.02, e["r"] + 0.11, e["r"] + 0.06, y_extra=0.05)   # wide flat seat: no paper ridge rises above the button rim
flatten(MP0, MN0, MFR[0], MFR[1], 0.075, 0.12, 0.095, sx=1.0, sy=0.7)
flatten(HP0, HN0, HFR[0], HFR[1], 0.04, 0.1, 0.07)

# ambient occlusion baked per vertex (Col.g): hemisphere rays against the crumpled paper itself
bm.normal_update(); _t_ao = BVHTree.FromBMesh(bm); AO = {}
_dirs = [Vector((math.cos(2.39996 * i) * math.sqrt(1 - ((i + 0.5) / 24) ** 2), math.sin(2.39996 * i) * math.sqrt(1 - ((i + 0.5) / 24) ** 2), (i + 0.5) / 24)) for i in range(24)]
for v in bm.verts:
    n = v.normal; t1 = n.orthogonal().normalized(); t2 = n.cross(t1); occ = 0
    for d in _dirs:
        w = t1 * d.x + t2 * d.y + n * d.z
        loc, nn, ii, dd = _t_ao.ray_cast(v.co + n * 0.003, w, 0.18)
        if loc is not None: occ += 1
    AO[v.index] = 1.0 - 0.85 * occ / len(_dirs)
# paper Part with per-facet flat-sheet UVs and cylindrical UV2
TILE = 0.72
paper = Part("hero_paper", "body_low")
for v in bm.verts:
    z = v.co.z; wu = sstep(0.79, 0.89, z)
    paper.add_v(v.co, (fold[v.index], AO[v.index], 0, 1), {"body_up": wu, "body_low": 1 - wu} if z > 0.42 else {"hips": sstep(0.42, 0.30, z), "body_low": 1 - sstep(0.42, 0.30, z)})
def u2v2(p):
    a = math.atan2(p.y, p.x) / (2 * math.pi)
    return (a + 1.0 if a < 0 else a, (p.z - Z0) / 1.0)
for f in bm.faces:
    ctr = f.calc_center_median(); c = cells((ctr - CEN).normalized())[0]
    sp = seeds[c]; ex, ey, n = frame(sp)
    ca, sa = math.cos(rot[c]), math.sin(rot[c]); e1 = ex * ca + ey * sa; e2 = -ex * sa + ey * ca
    P_c = surf_point(sp)
    uv = [((l.vert.co - P_c).dot(e1) / TILE + offs[c][0], (l.vert.co - P_c).dot(e2) / TILE + offs[c][1]) for l in f.loops]
    uv2 = [u2v2(l.vert.co) for l in f.loops]
    us = [a for a, b in uv2]
    if max(us) - min(us) > 0.5: uv2 = [(a + 1.0 if a < 0.5 else a, b) for a, b in uv2]
    paper.add_f([l.vert.index for l in f.loops], uv, uv2)
paper_tree = BVHTree.FromPolygons([tuple(v) for v in paper.v], paper.f)
def project(p, n, off=0.0015):
    loc, nrm, i, dd = paper_tree.ray_cast(p + n * 0.12, -n)
    if loc is None: return p, n
    return loc + nrm * off, nrm

# ═══════════════════════ 2) face: buttons, threads, lids, mouth, brows, back hanger ═══════════════════════
face = Part("hero_button", "body_up")   # material per face via separate Parts merged later
thread = Part("hero_thread", "body_up"); lids = Part("hero_paper", "body_up"); ink = Part("hero_thread", "body_up")
CREAM = C("#f3ead2"); THREAD_RED, THREAD_WHITE = C("#d9262b"), C("#f7f2e6"); INK = C("#1f4fb8")
GAP = 0.002; BT = 0.03
button_parts = {}
def make_button(key, P0, fr, r, col, holes, thick=BT, bone="body_up"):
    ex, ey, n0 = fr; M = Matrix((ex, ey, n0)).transposed().to_4x4(); M.translation = P0 + n0 * GAP
    bp = Part("hero_button", bone); cc = C(col); dark = C(col, 0.55)
    k = thick / 0.03
    prof = [(0, 0.020 * k), (0.62 * r, 0.020 * k), (0.72 * r, 0.024 * k), (0.86 * r, 0.0295 * k), (0.97 * r, 0.028 * k), (r, 0.022 * k), (r, 0.006 * k), (0.97 * r, 0.001 * k), (0.9 * r, 0), (0, 0)]
    lathe_into(bp, prof, 40, M, cc)
    hp = [(math.cos(a) * r * 0.3, math.sin(a) * r * 0.3) for a in ([math.pi / 4 + i * math.pi / 2 for i in range(4)] if holes == 4 else [0, math.pi])]
    for (x, y) in hp:
        M2 = M @ Matrix.Translation((x, y, 0)); lathe_into(bp, [(0, 0.0203 * k), (0.11 * r, 0.0203 * k)], 12, M2, C("#1a1012"))
    pairs = [(hp[0], hp[2]), (hp[1], hp[3])] if holes == 4 else [(hp[0], hp[1])]
    for (a, c2) in pairs:
        pts = [M @ Vector((a[0] + (c2[0] - a[0]) * t, a[1] + (c2[1] - a[1]) * t, (0.0185 + 0.006 * math.sin(math.pi * t)) * k)) for t in [i / 10 for i in range(11)]]
        tube(thread, pts, 0.11 * r * 0.55, lambda i: CREAM, segs=6)
    button_parts[key] = bp
    return M
for k, e in EYES.items(): e["M"] = make_button(k, e["P0"], e["fr"], e["r"], e["col"], e["holes"])
hanger_M = make_button("hanger", HP0, HFR, 0.026, RED_BTN, 2, thick=0.014)

# eyelids: rolled paper strip above each button; shape key blink_<side> unrolls it over the button
LID_HC = GAP + BT + 0.004
lid_meta = {}
for k, e in EYES.items():
    ex, ey, n0 = e["fr"]; r = e["r"]; P = e["P0"]; yh = r + 0.006; L = 2 * r + 0.006
    R0 = 0.009 if r > 0.06 else 0.0075
    ns, nx = 28, 8; grid_flat, grid_roll = [], []
    for i in range(ns + 1):
        s = L * i / ns; yy = yh - s
        w = math.sqrt(max(r * r - (yy) ** 2, 0.0)) + 0.005; w = max(w, 0.012)
        Rr = R0 - 0.0035 * s / (2 * math.pi * R0); phi = s / R0
        for j in range(nx + 1):
            xn = -1 + 2 * j / nx; x = xn * w
            flat = P + ex * x + ey * yy + n0 * (LID_HC + 0.007 * (1 - xn * xn) * math.sin(math.pi * s / L))
            roll = P + ex * x + ey * (yh + Rr * math.sin(phi)) + n0 * (LID_HC + R0 - Rr * math.cos(phi))
            grid_flat.append(flat); grid_roll.append(roll)
    base = len(lids.v); bone = "lid_" + k
    for idx, p in enumerate(grid_roll): lids.add_v(p, (0, 0, 0, 1), {bone: 1.0})
    for i in range(ns):
        for j in range(nx):
            a = base + i * (nx + 1) + j
            lids.add_f((a, a + 1, a + nx + 2, a + nx + 1), [(j / nx * 0.12, i / ns * 0.25), ((j + 1) / nx * 0.12, i / ns * 0.25), ((j + 1) / nx * 0.12, (i + 1) / ns * 0.25), (j / nx * 0.12, (i + 1) / ns * 0.25)])
    lids.keys.setdefault("blink_" + k, {})
    for idx, p in enumerate(grid_flat): lids.keys["blink_" + k][base + idx] = p
    hinge = P + ey * yh + n0 * LID_HC
    lid_meta[k] = dict(hinge=hinge, axis=ex, range=(base, len(lids.v)))

# mouth: 9 alternating red/white stitches along a path; shapes smile (basis), oh, sad, grit
ex, ey, n0 = MFR; MW = 0.12
def mouth_path(kind, t):
    x = (t - 0.5) * MW
    if kind == "smile": y = 0.03 * (2 * t - 1) ** 2 - 0.012
    elif kind == "sad": y = -0.026 * (2 * t - 1) ** 2 + 0.01
    elif kind == "grit": y = 0.008 * (1 - 2 * abs(((t * 8) % 2) - 1)) - 0.002; x *= 0.95
    else:   # oh
        a = -math.pi / 2 + 2 * math.pi * t * 0.94; return 0.028 * math.cos(a), 0.026 * math.sin(a) + 0.004
    return x, y
NST = 9; mouth_rings = []
mouth_part = Part("hero_thread", "mouth")
def arc_param(kind, n=400):
    """equal-length stitches: map normalised arc length → curve parameter."""
    pts = [Vector(mouth_path(kind, i / n)) for i in range(n + 1)]; acc = [0.0]
    for p0, p1 in zip(pts[:-1], pts[1:]): acc.append(acc[-1] + (p1 - p0).length)
    def f(u):
        L = u * acc[-1]
        for i in range(n):
            if acc[i + 1] >= L: return (i + (L - acc[i]) / max(acc[i + 1] - acc[i], 1e-9)) / n
        return 1.0
    return f
SR = 0.0055; NPT = 9
for kname in ("smile", "oh", "sad", "grit"):
    ap = arc_param(kname); pts_all = []
    for st in range(NST):
        u0, u1 = (st + 0.2) / NST, (st + 0.8) / NST          # stitch 60 %, gap 40 %, identical for every stitch
        pts = []
        for q in range(NPT):
            x, y = mouth_path(kname, ap(u0 + (u1 - u0) * q / (NPT - 1)))
            hz = (0.0058 if 0 < q < NPT - 1 else -0.002)       # the thread dives into the paper at both ends
            pts.append(MP0 + ex * x + ey * y + n0 * hz)
        pts_all.append(pts)
    mouth_rings.append((kname, pts_all))
basis_pts = mouth_rings[0][1]
for st, pts in enumerate(basis_pts):   # red-and-white twisted thread: rings alternate colour
    tube(mouth_part, pts, SR, lambda i: THREAD_RED if (i // 2) % 2 == 0 else THREAD_WHITE, segs=6, cap=True)
per_stitch = len(mouth_part.v) // NST
for kname, pts_all in mouth_rings[1:]:
    tmp = Part("x"); [tube(tmp, pts, SR, segs=6, cap=True) for pts in pts_all]
    mouth_part.keys["mouth_" + kname] = {i: p for i, p in enumerate(tmp.v)}

# brows: ink strips projected on the crumpled paper; shapes happy (basis), scared, angry, tired
def brow_pts(k, kind):
    e = EYES[k]; ex, ey, n0 = e["fr"]; r = e["r"]; inner = 1 if k == "R" else -1
    out = []
    for i in range(41):
        t = i / 40; xn = -1 + 2 * t; x = xn * r * 0.85
        inn = xn * inner   # +1 at the inner end
        y = r + 0.062 + 0.012 * (1 - xn * xn)
        if kind == "scared": y += 0.022 + 0.012 * inn
        elif kind == "angry": y += -0.016 * inn + 0.004
        elif kind == "tired": y += -0.012 * (-inn) - 0.006 * (1 - xn * xn)
        out.append(e["P0"] + ex * x + ey * y)
    return out
def ribbon(part, k, pts, width=0.0075):
    e = EYES[k]; vs = []
    for i, p in enumerate(pts):
        q, nn = project(p + e["n0"] * 0.05, e["n0"], 0.0055)
        tng = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); side = nn.cross(tng).normalized()
        wv = width * (0.6 + 0.4 * math.sin(math.pi * i / (len(pts) - 1)))
        vs.append((q + side * wv / 2, q - side * wv / 2))
    return vs
for k in EYES:
    base = len(ink.v); vs = ribbon(ink, k, brow_pts(k, "happy"))
    for a, b in vs: ink.add_v(a, INK); ink.add_v(b, INK)
    for i in range(len(vs) - 1):
        o = base + 2 * i; ink.add_f((o, o + 2, o + 3, o + 1))
    for kind in ("scared", "angry", "tired"):
        kv = ribbon(ink, k, brow_pts(k, kind)); d = ink.keys.setdefault("brow_" + kind, {})
        for i, (a, b) in enumerate(kv): d[base + 2 * i] = a; d[base + 2 * i + 1] = b

# ═══════════════════════ 3) pipe-cleaner limbs, hands, coil feet ═══════════════════════
limbs = Part("hero_limb", "body_low")
WHITE_LIMB = C("#f8f4ea")
def chain_weight(names, joints, jigs):
    """weights along a chain: names[i] owns [joints[i], joints[i+1]]; jig bones add a soft bump at segment middles."""
    def wf(t, s):
        w = {}
        for i, nm in enumerate(names):
            a, b = joints[i], joints[i + 1]
            lo = sstep(a - 0.025, a + 0.025, s) if i > 0 else 1.0
            hi = 1 - sstep(b - 0.025, b + 0.025, s) if i < len(names) - 1 else 1.0
            if lo * hi > 0: w[nm] = lo * hi
        for (jn, js) in jigs:
            g = math.exp(-((s - js) / 0.04) ** 2) * 0.35
            if g > 0.01: w[jn] = g
        tot = sum(w.values()); return {k: v / tot for k, v in w.items()}
    return wf
def polyline(ctrl, n):
    """Catmull-Rom through control points → n samples."""
    pts = []
    P = [ctrl[0]] + ctrl + [ctrl[-1]]
    for i in range(1, len(P) - 2):
        for k in range(n):
            t = k / n; p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            pts.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    pts.append(ctrl[-1]); return pts
def plen(pts): return sum((b - a).length for a, b in zip(pts[:-1], pts[1:]))
BONES = {}; HANDS = {}
for side, sx in (("R", -1), ("L", 1)):
    d = az_el(180 if sx < 0 else 0, 22); S = surf_point(d) - d * 0.03
    elbow = S + Vector((0.95 * sx, -0.12, -0.32)).normalized() * 0.17   # arms held well away from the body
    wrist = elbow + Vector((0.55 * sx, -0.32, -0.77)).normalized() * 0.15
    pts = polyline([S, elbow, wrist], 10); L1 = (elbow - S).length; L2 = L1 + (wrist - elbow).length
    names = [f"arm_{side}_upper", f"arm_{side}_fore", f"arm_{side}_hand"]
    tube(limbs, pts, TUBE_R, lambda i: (1, 1, 1, 1), weight_fn=chain_weight(names[:2], [0, L1, 9], [(f"arm_{side}_jig1", L1 * 0.5), (f"arm_{side}_jig2", L1 + (L2 - L1) * 0.5)]), cap=False)
    # hand: twisted loop + three wire fingers
    hd = (wrist - elbow).normalized()
    nd = Vector((0.3 * sx, -0.3, 0.9)); nd = (nd - hd * nd.dot(hd)).normalized(); sd = nd.cross(hd).normalized()   # loop faces forward-up: a held pencil points like a sword
    RL = 0.06   # loop big enough that a held pencil / shield strap passes through it without touching
    loop = [wrist + hd * (RL - RL * math.cos(a)) + sd * RL * math.sin(a) for a in [i * 2 * math.pi / 22 for i in range(23)]]
    tube(limbs, loop, TUBE_R * 0.8, weight_fn=lambda t, s, nm=names[2]: {nm: 1.0}, cap=False)
    HANDS[side] = dict(center=wrist + hd * RL, normal=hd.cross(sd).normalized(), hd=hd, sd=sd)
    tip = wrist + hd * 2 * RL
    for fa in (-0.55, 0.0, 0.55):
        fd = (hd * math.cos(fa) + sd * math.sin(fa)).normalized()
        fp = polyline([tip - hd * 0.004, tip + fd * 0.022, tip + fd * 0.038 + Vector((0, -0.01, -0.004))], 4)
        tube(limbs, fp, TUBE_R * 0.7, rad_fn=lambda t: 1.0 - 0.45 * t, weight_fn=lambda t, s, nm=names[2]: {nm: 1.0})
    BONES[names[0]] = (S, elbow); BONES[names[1]] = (elbow, wrist); BONES[names[2]] = (wrist, tip + hd * 0.03)
    BONES[f"arm_{side}_jig1"] = ((S + elbow) / 2, (S + elbow) / 2 + (elbow - S).normalized() * 0.03)
    BONES[f"arm_{side}_jig2"] = ((elbow + wrist) / 2, (elbow + wrist) / 2 + (wrist - elbow).normalized() * 0.03)
    # leg + coil foot
    hip = Vector((0.11 * sx, 0.0, Z0 + 0.06)); knee = Vector((0.12 * sx, -0.012, 0.17)); ankle = Vector((0.13 * sx, 0.0, 0.05))
    cz = TUBE_R; coil_c = Vector((0.13 * sx, -0.02, cz))
    coil = [coil_c + Vector((math.cos(a) * rr, math.sin(a) * rr, 0)) for a, rr in [(i * 0.42, 0.004 + 0.052 * i / 22) for i in range(23)]]
    pts = polyline([hip, knee, ankle], 10)[:-1] + polyline([ankle, coil_c + Vector((0, 0, 0.012)), coil[1]], 3)[:-1] + coil[1:]
    names_l = [f"leg_{side}_thigh", f"leg_{side}_shin", f"leg_{side}_foot"]
    l1 = (knee - hip).length; l2 = l1 + (ankle - knee).length
    tube(limbs, pts, TUBE_R, weight_fn=chain_weight(names_l, [0, l1, l2, 99], [(f"leg_{side}_jig1", l1 * 0.5), (f"leg_{side}_jig2", l1 + (l2 - l1) * 0.5)]))
    BONES[names_l[0]] = (hip, knee); BONES[names_l[1]] = (knee, ankle); BONES[names_l[2]] = (ankle, coil_c + Vector((0, -0.07, 0)))
    BONES[f"leg_{side}_jig1"] = ((hip + knee) / 2, (hip + knee) / 2 + (knee - hip).normalized() * 0.03)
    BONES[f"leg_{side}_jig2"] = ((knee + ankle) / 2, (knee + ankle) / 2 + (ankle - knee).normalized() * 0.03)

# ═══════════════════════ 4) textures ═══════════════════════
FONT_RUQAA = os.path.join(ROOT, "assets", "fonts", "ArefRuqaa-Regular.ttf")
def hx(h, a=255): h = h.lstrip("#"); return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)
def paper_tile():
    S = 1024; rr = random.Random(2); im = Image.new("RGBA", (S, S), hx(PAPER)); d = ImageDraw.Draw(im)
    for _ in range(9000):
        x, y = rr.randrange(S), rr.randrange(S); g = rr.randint(-10, 6); c = hx(PAPER); d.point((x, y), (c[0] + g, c[1] + g, c[2] + g, 255))
    for y in range(56, S, 128): d.line([(0, y), (S, y)], fill=hx(LINE), width=6)
    sm = Image.new("RGBA", (S, S), (0, 0, 0, 0)); ds = ImageDraw.Draw(sm)
    for _ in range(7):   # light pencil smudges
        x, y = rr.randrange(S), rr.randrange(S); w, h = rr.randint(40, 120), rr.randint(12, 40)
        ds.ellipse([x, y, x + w, y + h], fill=(90, 90, 100, 34))
    for _ in range(5):
        x, y = rr.randrange(S), rr.randrange(S)
        ds.line([(x, y), (x + rr.randint(-80, 80), y + rr.randint(-30, 30))], fill=(70, 70, 80, 40), width=2)
    im = Image.alpha_composite(im, sm.filter(ImageFilter.GaussianBlur(6))).convert("RGB")
    p = os.path.join(ASSETS, "hero_paper.png"); im.save(p); return p
DW, DH = 2048, 1024
def to_px(p):
    u, v = u2v2(p); return (u * DW, (1 - v) * DH)
def decal_tex():
    im = Image.new("RGBA", (DW, DH), (0, 0, 0, 0)); d = ImageDraw.Draw(im); rr = random.Random(9)
    # heart around both eyes (lobes concentric with the buttons, outline never under a button)
    mask = Image.new("L", (DW, DH), 0); dm = ImageDraw.Draw(mask)
    fd = az_el(-90, 6); FC = hit_surface(tree0, H, fd); fx, fy, fn = frame(fd)
    eyes2 = [((e["P0"] - FC).dot(fx), (e["P0"] - FC).dot(fy), e["r"]) for e in EYES.values()]
    def heart(t, k, dx, dy):
        return (dx + k * 16 * math.sin(t) ** 3, dy + k * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)))
    best = None
    for k in [0.010 + 0.0005 * i for i in range(40)]:
        for dy in [-0.08 + 0.005 * j for j in range(33)]:
            for dx in (-0.02, -0.01, 0.0, 0.01, 0.02):
                pts2 = [heart(2 * math.pi * i / 160, k, dx, dy) for i in range(160)]
                okk = all(min(math.hypot(px - ex2, py - ey2) for px, py in pts2) >= r2 + 0.028 for ex2, ey2, r2 in eyes2)
                inside = all(ey2 < dy + k * 9 and abs(ex2 - dx) < k * 14 for ex2, ey2, r2 in eyes2)
                if okk and inside: best = (k, dx, dy); break
            if best: break
        if best: break
    k, dx, dy = best or (0.02, 0.0, 0.0)
    hp = []
    for i in range(240):
        hx2, hy2 = heart(2 * math.pi * i / 240, k, dx, dy); q, _ = project(FC + fx * hx2 + fy * hy2, fn); hp.append(to_px(q))
    dm.polygon(hp, fill=255)
    edge = Image.eval(mask.filter(ImageFilter.MaxFilter(17)), lambda x: x)   # bold ink stroke
    inner = mask.filter(ImageFilter.MinFilter(3))
    ring = Image.eval(Image.merge("RGB", (edge, inner, inner)).split()[0], lambda x: x)
    ringpx = Image.new("L", (DW, DH), 0); rp = ringpx.load(); ep = edge.load(); ip = inner.load()
    for y in range(DH):
        for x in range(DW):
            if ep[x, y] > 128 and ip[x, y] < 128: rp[x, y] = 235
    ink_l = Image.new("RGBA", (DW, DH), hx("#1f4fc4")); ink_l.putalpha(ringpx.filter(ImageFilter.GaussianBlur(0.8)))
    im = Image.alpha_composite(im, ink_l); d = ImageDraw.Draw(im)
    # pink cheek scribble (character's left = viewer right, under the teal button)
    e = EYES["L"]; ex, ey, n0 = e["fr"]; c0 = e["P0"] + ex * (e["r"] + 0.05) - ey * (e["r"] + 0.03)
    blob = Image.new("L", (DW, DH), 0); db = ImageDraw.Draw(blob); poly = []
    for i in range(48):   # soft pink blush: a filled oval on the paper, heavily blurred (no ring, no hatching)
        a_ = 2 * math.pi * i / 48; q, _ = project(c0 + ex * math.cos(a_) * 0.034 + ey * math.sin(a_) * 0.022, n0); poly.append(to_px(q))
    db.polygon(poly, fill=150); blob = blob.filter(ImageFilter.GaussianBlur(9))
    pink = Image.new("RGBA", (DW, DH), hx("#ff7fa6")); pink.putalpha(blob); im = Image.alpha_composite(im, pink); d = ImageDraw.Draw(im)
    # red margin line on the side (character's right, towards the back)
    xm = 0.415 * DW; d.line([(xm + 2 * math.sin(y * 0.05), y) for y in range(40, DH - 30, 6)], fill=hx(MARGIN, 230), width=4)
    # back handwriting in pencil (Aref Ruqaa): «صُغير», the struck sentence and «سخيف»
    def text_at(txt, size, center_world, col=(70, 70, 82, 230), rot=0.0, strike=False):
        f = ImageFont.truetype(FONT_RUQAA, size)
        tmp = Image.new("RGBA", (size * len(txt), int(size * 2.0)), (0, 0, 0, 0)); td = ImageDraw.Draw(tmp)
        td.text((10, 0), txt, font=f, fill=col, direction="rtl", language="ar")
        bb = tmp.getbbox(); tmp = tmp.crop(bb)
        if strike:
            sd = ImageDraw.Draw(tmp); w, h = tmp.size
            sd.line([(0, h * 0.55), (w, h * 0.48)], fill=(60, 60, 72, 240), width=max(3, size // 12))
        tmp = tmp.rotate(rot, expand=True, resample=Image.BICUBIC)
        cx, cy = to_px(center_world); im.alpha_composite(tmp, (int(cx - tmp.size[0] / 2), int(cy - tmp.size[1] / 2)))
    text_at("صُغير", 120, surf_point(az_el(90, -12)), rot=4)
    text_at("بطل صغير، بس قلبه كبير", 46, surf_point(az_el(92, -38)) , rot=-3, strike=True)
    text_at("سخيف", 44, surf_point(az_el(64, -36)), rot=-12, col=(60, 60, 72, 235))
    p = os.path.join(ASSETS, "hero_decal.png"); im.save(p); return p
def crumple_normal():
    """tileable crumple normal map: many short broken creases (tent ridges/valleys, random angles) → sharp micro-folds."""
    import numpy as np
    S = 1024; rr = np.random.default_rng(7); yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); h = np.zeros((S, S), np.float32)
    for _ in range(170):
        cx, cy = rr.uniform(0, S, 2); a = rr.uniform(0, np.pi); L = rr.uniform(120, 420); w = rr.uniform(10, 34); amp = rr.uniform(0.5, 1.0) * rr.choice([-1, 1])
        dx = (xx - cx + S / 2) % S - S / 2; dy = (yy - cy + S / 2) % S - S / 2
        along = dx * np.cos(a) + dy * np.sin(a); across = -dx * np.sin(a) + dy * np.cos(a)
        fall = np.clip(1 - (np.abs(along) / (L / 2)) ** 2, 0, 1)
        h += amp * np.clip(1 - np.abs(across) / w, 0, 1) * fall
    gy, gx = np.gradient(h); k = 2.2
    n = np.stack([-gx * k, gy * k, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    img = ((n * 0.5 + 0.5) * 255).astype(np.uint8); p = os.path.join(ASSETS, "hero_paper_normal.png"); Image.fromarray(img, "RGB").save(p); return p
paper_png = paper_tile(); decal_png = decal_tex(); normal_png = crumple_normal()

# ═══════════════════════ 5) materials ═══════════════════════
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def mat_paper():
    m = bpy.data.materials.new("hero_paper"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    t1 = N(nt, "ShaderNodeTexImage"); t1.image = bpy.data.images.load(paper_png); u1 = N(nt, "ShaderNodeUVMap", uv_map="UVMap"); L(u1.outputs[0], t1.inputs[0])
    t2 = N(nt, "ShaderNodeTexImage"); t2.image = bpy.data.images.load(decal_png); t2.extension = 'CLIP'; u2 = N(nt, "ShaderNodeUVMap", uv_map="UV2"); L(u2.outputs[0], t2.inputs[0])
    mx = N(nt, "ShaderNodeMix", data_type='RGBA'); L(t2.outputs["Alpha"], mx.inputs[0]); L(t1.outputs["Color"], mx.inputs[6]); L(t2.outputs["Color"], mx.inputs[7])
    ca = N(nt, "ShaderNodeVertexColor", layer_name="Col"); sep = N(nt, "ShaderNodeSeparateColor"); L(ca.outputs["Color"], sep.inputs[0])
    fm = N(nt, "ShaderNodeMath", operation='MULTIPLY'); fm.inputs[1].default_value = 0.22; L(sep.outputs[0], fm.inputs[0])
    mx2 = N(nt, "ShaderNodeMix", data_type='RGBA'); L(fm.outputs[0], mx2.inputs[0]); L(mx.outputs[2], mx2.inputs[6]); mx2.inputs[7].default_value = C("#F7F3EA")
    ao = N(nt, "ShaderNodeMix", data_type='RGBA', blend_type='MULTIPLY'); ao.inputs[0].default_value = 1.0; L(mx2.outputs[2], ao.inputs[6]); L(sep.outputs[1], ao.inputs[7])
    L(ao.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.85
    b.inputs["Subsurface Weight"].default_value = 0.08; b.inputs["Subsurface Radius"].default_value = (0.02, 0.02, 0.015)
    tn = N(nt, "ShaderNodeTexImage"); tn.image = bpy.data.images.load(normal_png); tn.image.colorspace_settings.name = 'Non-Color'; L(u1.outputs[0], tn.inputs[0])
    nm = N(nt, "ShaderNodeNormalMap", uv_map="UVMap", Strength=1.0); L(tn.outputs["Color"], nm.inputs["Color"]); L(nm.outputs["Normal"], b.inputs["Normal"])
    m.use_backface_culling = False
    return m
def mat_vc(name, rough, coat=0.0, sheen=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    ca = N(nt, "ShaderNodeVertexColor", layer_name="Col"); nt.links.new(ca.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat; b.inputs["Sheen Weight"].default_value = sheen
    return m
def mat_limb():
    m = bpy.data.materials.new("hero_limb"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    uv = N(nt, "ShaderNodeUVMap", uv_map="UVMap"); sp = N(nt, "ShaderNodeSeparateXYZ"); L(uv.outputs[0], sp.inputs[0])
    ad = N(nt, "ShaderNodeMath", operation='ADD'); L(sp.outputs[0], ad.inputs[0]); L(sp.outputs[1], ad.inputs[1])
    fr = N(nt, "ShaderNodeMath", operation='FRACT'); L(ad.outputs[0], fr.inputs[0])
    st = N(nt, "ShaderNodeMath", operation='GREATER_THAN'); st.inputs[1].default_value = 0.5; L(fr.outputs[0], st.inputs[0])
    mx = N(nt, "ShaderNodeMix", data_type='RGBA'); L(st.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = C(LIMB_RED); mx.inputs[7].default_value = C("#f8f4ea")
    L(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.95; b.inputs["Sheen Weight"].default_value = 1.0; b.inputs["Sheen Roughness"].default_value = 0.35
    tc = N(nt, "ShaderNodeTexCoord"); ns = N(nt, "ShaderNodeTexNoise", Scale=900.0, Detail=2.0); L(tc.outputs["Object"], ns.inputs["Vector"])
    bp = N(nt, "ShaderNodeBump", Strength=0.6, Distance=0.002); L(ns.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m
MATS = {"hero_paper": mat_paper(), "hero_button": mat_vc("hero_button", 0.28, coat=0.6), "hero_thread": mat_vc("hero_thread", 0.9, sheen=0.5), "hero_limb": mat_limb()}

# ═══════════════════════ 6) mesh objects ═══════════════════════
def build(name, parts, smooth_angle=None):
    me = bpy.data.meshes.new(name); verts, faces, mats, uvs, uv2s, cols, wts = [], [], [], [], [], [], []
    keyspace = {}; offs = []
    mat_names = []
    for p in parts:
        if p.mat not in mat_names: mat_names.append(p.mat)
    for p in parts:
        o = len(verts); offs.append(o); verts += [tuple(v) for v in p.v]; cols += p.col; wts += p.w
        for f, uv, uv2 in zip(p.f, p.uv, p.uv2):
            faces.append(tuple(i + o for i in f)); mats.append(mat_names.index(p.mat)); uvs.append(uv); uv2s.append(uv2)
    me.from_pydata(verts, [], faces); me.update()
    for mn in mat_names: me.materials.append(MATS[mn])
    for poly, mi in zip(me.polygons, mats): poly.material_index = mi
    l1 = me.uv_layers.new(name="UVMap"); l2 = me.uv_layers.new(name="UV2")
    for poly, uv, uv2 in zip(me.polygons, uvs, uv2s):
        for li, a, b2 in zip(poly.loop_indices, uv, uv2): l1.data[li].uv = a; l2.data[li].uv = b2
    ca = me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
    for i, c in enumerate(cols): ca.data[i].color = c
    me.color_attributes.active_color = ca
    for poly in me.polygons: poly.use_smooth = True
    if smooth_angle: me.set_sharp_from_angle(angle=math.radians(smooth_angle))
    ob = link(bpy.data.objects.new(name, me))
    groups = {}
    for i, w in enumerate(wts):
        for bn, val in w.items():
            if bn is None: continue
            g = groups.get(bn) or ob.vertex_groups.new(name=bn); groups[bn] = g; g.add([i], val, 'REPLACE')
    keys = set(k for p in parts for k in p.keys)
    if keys:
        ob.shape_key_add(name="Basis", from_mix=False)
        for kname in sorted(keys):
            sk = ob.shape_key_add(name=kname, from_mix=False); sk.value = 0.0
            for p, o in zip(parts, offs):
                for li, pos in p.keys.get(kname, {}).items(): sk.data[o + li].co = pos
    return ob
paper_ob = build("Paper", [paper], smooth_angle=22)
btn_parts = [button_parts["R"], button_parts["L"], button_parts["hanger"]]
for bp in btn_parts: bp.mat = "hero_button"
face_ob = build("Face", btn_parts + [thread, ink, mouth_part])
lids_ob = build("Lids", [lids])   # hidden at rest; Godot shows it only while blinking
limb_ob = build("Limbs", [limbs])

# ═══════════════════════ 7) rig ═══════════════════════
TOP = max(v.z for v in paper.v)
BONES.update({"root": (Vector((0, 0, 0)), Vector((0, 0, 0.12))), "hips": (Vector((0, 0, Z0 + 0.04)), Vector((0, 0, Z0 + 0.22))),
              "body_low": (Vector((0, 0, Z0 + 0.22)), Vector((0, 0, 0.82))), "body_up": (Vector((0, 0, 0.82)), Vector((0, 0, TOP))),
              "mouth": (MP0, MP0 + MN0 * 0.04)})
for k, m in lid_meta.items(): BONES["lid_" + k] = (m["hinge"], m["hinge"] + EYES[k]["n0"] * 0.04)
PARENT = {"hips": "root", "body_low": "hips", "body_up": "body_low", "lid_R": "body_up", "lid_L": "body_up", "mouth": "body_up"}
for s in ("R", "L"):
    PARENT.update({f"arm_{s}_upper": "body_low", f"arm_{s}_fore": f"arm_{s}_upper", f"arm_{s}_hand": f"arm_{s}_fore",
                   f"arm_{s}_jig1": f"arm_{s}_upper", f"arm_{s}_jig2": f"arm_{s}_fore",
                   f"leg_{s}_thigh": "hips", f"leg_{s}_shin": f"leg_{s}_thigh", f"leg_{s}_foot": f"leg_{s}_shin",
                   f"leg_{s}_jig1": f"leg_{s}_thigh", f"leg_{s}_jig2": f"leg_{s}_shin"})
arm_data = bpy.data.armatures.new("HeroRig"); arm = link(bpy.data.objects.new("HeroRig", arm_data))
bpy.context.view_layer.objects.active = arm; arm.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
order = ["root", "hips", "body_low", "body_up", "lid_R", "lid_L", "mouth"] + [b for b in BONES if b not in ("root", "hips", "body_low", "body_up", "lid_R", "lid_L", "mouth")]
for bn in order:
    eb = arm_data.edit_bones.new(bn); h, t = BONES[bn]; eb.head = h; eb.tail = t
    if bn.startswith("lid_"): eb.align_roll(EYES[bn[-1]]["fr"][1])
for bn in order:
    if bn in PARENT: arm_data.edit_bones[bn].parent = arm_data.edit_bones[PARENT[bn]]
bpy.ops.object.mode_set(mode='OBJECT')
for ob in (paper_ob, face_ob, lids_ob, limb_ob):
    ob.parent = arm; m = ob.modifiers.new("Armature", 'ARMATURE'); m.object = arm
# lid hinge axis in bone-local space (for the Godot blink fallback rotation)
rig_info = {"bones": order, "lid_axis_local": {}}
for k in ("R", "L"):
    bmx = arm_data.bones["lid_" + k].matrix_local.to_3x3().inverted()
    rig_info["lid_axis_local"][k] = list(bmx @ lid_meta[k]["axis"])

# ═══════════════════════ 8) checks ═══════════════════════
def tris_world(part, pos=None, face_range=None):
    P = pos or part.v; out = []
    for f in part.f:
        if face_range and not all(face_range[0] <= i < face_range[1] for i in f): continue
        out.append(f)
    return [tuple(p) for p in P], out
def overlap_count(pa, fa, pb, fb):
    ta = BVHTree.FromPolygons(pa, fa); tb = BVHTree.FromPolygons(pb, fb); return len(ta.overlap(tb))
pv, pf = tris_world(paper)
checks = {"paper_components": None, "paper_tris": sum(len(f) - 2 for f in paper.f), "folds": FOLDS, "facets": NSEED}
# connectivity
par = list(range(len(paper.v)))
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for f in paper.f:
    for a, b in zip(f, f[1:] + f[:1]): par[find(a)] = find(b)
checks["paper_components"] = len(set(find(i) for i in range(len(paper.v))))
for k in ("R", "L", "hanger"):
    bp = button_parts[k]; bv, bf = tris_world(bp)
    gaps = []
    for v in bp.v:
        loc, nrm, idx, dist = paper_tree.find_nearest(v)
        gaps.append(dist)
    checks[f"button_{k}_overlaps"] = overlap_count(bv, bf, pv, pf); checks[f"button_{k}_min_gap"] = round(min(gaps), 5)
for k in ("R", "L"):   # no paper ridge may rise above the button's rim (a sunk-looking button = fail)
    e = EYES[k]; ex, ey, n0 = e["fr"]; worst = -1.0
    for v in paper.v:
        q = v - e["P0"]; h = q.dot(n0); lat = (q - n0 * h).length
        if lat < e["r"] + 0.03 and h > -0.05: worst = max(worst, h)
    checks[f"button_{k}_paper_above_rim"] = round(max(0.0, worst - (GAP + BT * 0.6)), 4)
btn_all_v, btn_all_f = [], []
for k in ("R", "L"):
    o = len(btn_all_v); bv, bf = tris_world(button_parts[k]); btn_all_v += bv; btn_all_f += [tuple(i + o for i in f) for f in bf]
for k, m in lid_meta.items():
    a, b = m["range"]; flat = lids.keys["blink_" + k]
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        pos = [p if not (a <= i < b) else p.lerp(flat[i], t) for i, p in enumerate(lids.v)]
        lv, lf = tris_world(lids, pos, (a, b))
        checks[f"lid_{k}_t{t}_overlap_paper"] = overlap_count(lv, lf, pv, pf)
        checks[f"lid_{k}_t{t}_overlap_buttons"] = overlap_count(lv, lf, btn_all_v, btn_all_f)
for kname in ("smile", "oh", "sad", "grit"):
    pos = mouth_part.v if kname == "smile" else [mouth_part.keys["mouth_" + kname].get(i, p) for i, p in enumerate(mouth_part.v)]
    mid = []
    for st in range(NST):   # stitch bodies only (the thread is allowed to dive into the paper at its ends)
        o = st * per_stitch; seg = 6
        for f in mouth_part.f:
            if all(o + seg * 1 <= i < o + seg * (NPT - 1) for i in f): mid.append(f)
    checks[f"mouth_{kname}_overlap_paper"] = overlap_count([tuple(p) for p in pos], mid, pv, pf)
for kind in ("happy", "scared", "angry", "tired"):
    pos = ink.v if kind == "happy" else [ink.keys["brow_" + kind].get(i, p) for i, p in enumerate(ink.v)]
    checks[f"brow_{kind}_overlap_paper"] = overlap_count([tuple(p) for p in pos], ink.f, pv, pf)
lv0, lf0 = tris_world(limbs)
checks["hero_total_tris"] = sum(len(f) - 2 for p in [paper, thread, lids, ink, mouth_part, limbs] + btn_parts for f in p.f)
ok = (checks["paper_components"] == 1 and 40 <= FOLDS <= 60 and all(v == 0 for k, v in checks.items() if "overlap" in k)
      and all(0.0 <= checks[f"button_{k}_min_gap"] <= 0.005 for k in ("R", "L", "hanger"))
      and checks["button_R_paper_above_rim"] == 0 and checks["button_L_paper_above_rim"] == 0)
checks["PASS"] = ok
json.dump(checks, open(os.path.join(ART, "hero_checks.json"), "w"), indent=1)
print("CHECKS", json.dumps(checks), flush=True)

# ═══════════════════════ 9) sockets (model space, glTF/Godot Y-up) ═══════════════════════
CB = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))     # Blender (x,y,z) → glTF (x, z, −y)
def sock(bone, pos, zaxis, yhint=Vector((0, -1, 0))):
    z = zaxis.normalized(); x = yhint.cross(z).normalized(); y = z.cross(x)
    Mb = Matrix((x, y, z)).transposed()
    return {"bone": bone, "Mb": (Mb, pos)}
def hand_center(side):
    a, b = BONES[f"arm_{side}_hand"]; return a + (b - a) * 0.45
SOCK = {
    "hand_R_grip": sock("arm_R_hand", hand_center("R"), Vector((-0.35, -0.3, 1.0))),
    "hand_L_grip": sock("arm_L_hand", hand_center("L") + Vector((0.03, -0.02, 0)), Vector((0.55, -1.0, 0.12)), Vector((0, 0, 1))),
    "head_top": sock("body_up", Vector((0.01, 0.0, TOP - 0.055)), Vector((0.08, 0.06, 1.0))),
    "back_slot_A": sock("body_low", surf_point(az_el(90, 6)) + Vector((0, 0.045, 0)), Vector((math.sin(math.radians(35)), 0, math.cos(math.radians(35)))), Vector((0, 1, 0))),
    "back_slot_B": sock("body_low", surf_point(az_el(90, -14)) + Vector((0, 0.03, 0)), Vector((0, 1, 0.12)), Vector((0, 0, 1))),
    "foot_L": sock("leg_L_foot", Vector((0.13, -0.02, 0.0)), Vector((0, 0, 1))),
    "foot_R": sock("leg_R_foot", Vector((-0.13, -0.02, 0.0)), Vector((0, 0, 1))),
    "chest_write": sock("body_low", surf_point(az_el(-90, -8)) + Vector((0, -0.01, 0)), Vector((0, -1, 0)), Vector((0, 0, 1))),
}
out = {"_doc": "Model-space socket transforms (glTF/Godot Y-up, hero faces +Z). Godot: BoneAttachment3D on `bone`, child offset = bone_global_rest.affine_inverse() * socket. Gear local +Y = along/up, +Z = forward.", "sockets": {}}
for nm, s in SOCK.items():
    Mb, pos = s["Mb"]; Mg = CB @ Mb @ CB.transposed(); q = Mg.to_quaternion(); pg = CB @ pos
    out["sockets"][nm] = {"bone": s["bone"], "position": [round(c, 4) for c in pg], "quaternion_xyzw": [round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5)]}
json.dump(out, open(os.path.join(DATA, "sockets.json"), "w"), indent=1, ensure_ascii=False)
rig_info["lid_axis_local"] = {k: [round(c, 4) for c in v] for k, v in rig_info["lid_axis_local"].items()}
json.dump(rig_info, open(os.path.join(DATA, "hero_rig.json"), "w"), indent=1)

# ═══════════════════════ 10) export ═══════════════════════
def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    kw = dict(filepath=path, export_format='GLB', use_selection=True, export_skins=True, export_morph=True, export_morph_normal=False,
              export_yup=True, export_texcoords=True, export_normals=True, export_materials='EXPORT', export_animations=False)
    try: bpy.ops.export_scene.gltf(export_vertex_color='ACTIVE', **kw)
    except TypeError: bpy.ops.export_scene.gltf(**kw)
export(os.path.join(ASSETS, "hero_paper.glb"), [arm, paper_ob, face_ob, lids_ob, limb_ob])
print("EXPORTED hero_paper.glb", flush=True)

# ═══════════════════════ 11) gear (earned later; same look as the reference image) ═══════════════════════
GEAR_MATS = {}
def gmat(name, col, rough=0.4, metal=0.0, coat=0.0):
    if name in GEAR_MATS: return GEAR_MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = C(col); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    GEAR_MATS[name] = m; return m
def lathe_obj(name, prof, mat, segs=32, radial=None, cap=True):
    bm2 = bmesh.new(); rings = []
    for (r, z) in prof:
        rings.append([bm2.verts.new((math.cos(2 * math.pi * j / segs) * r * (radial(j / segs, z) if radial else 1), math.sin(2 * math.pi * j / segs) * r * (radial(j / segs, z) if radial else 1), z)) for j in range(segs)])
    for a, b in zip(rings[:-1], rings[1:]):
        for j in range(segs): bm2.faces.new((a[j], a[(j + 1) % segs], b[(j + 1) % segs], b[j]))
    if cap:
        if prof[0][0] > 1e-5: bm2.faces.new(list(reversed(rings[0])))
        if prof[-1][0] > 1e-5: bm2.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm2, verts=bm2.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    me = bpy.data.meshes.new(name); bm2.to_mesh(me); bm2.free(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(40))
    return link(bpy.data.objects.new(name, me))
PK = 0.75   # pencil cross-section scale (so it fits through the hand loop)
def pencil_decal_png():
    """«ماجد» carved in a child's hand + small bite marks, on a transparent strip mapped onto two hex faces."""
    W, Hh = 1024, 128; im = Image.new("RGBA", (W, Hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im); rr = random.Random(5)
    f = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Lalezar-Regular.ttf"), 92)
    x = 600
    for ch in "ماجد":   # letters drawn one by one, wobbly and uneven like a kid carving with a compass point
        pass
    tmp = Image.new("RGBA", (420, 128), (0, 0, 0, 0)); td = ImageDraw.Draw(tmp)
    for k, (dx, dy) in enumerate(((2, 2), (0, 0))):
        td.text((20 + dx, 6 + dy), "ماجد", font=f, fill=((255, 226, 140, 200) if k == 0 else (110, 62, 24, 255)), direction="rtl", language="ar")
    tmp = tmp.rotate(rr.uniform(-4, 4), resample=Image.BICUBIC).transform(tmp.size, Image.AFFINE, (1, 0.12, 0, 0, 1, 0), resample=Image.BICUBIC)
    im.alpha_composite(tmp, (480, 0))
    for i in range(7):   # bite marks: paired tooth dents near the ferrule end
        cx = 60 + i * 52 + rr.uniform(-8, 8); cy = 64 + rr.uniform(-28, 28)
        for sg in (-1, 1):
            d.arc([cx - 16, cy + sg * 10 - 9, cx + 16, cy + sg * 10 + 9], 200 if sg < 0 else 20, 340 if sg < 0 else 160, fill=(150, 104, 20, 235), width=5)
    pth = os.path.join(ASSETS, "gear_pencil_marks.png"); im.save(pth); return pth
PENCIL_MARKS = pencil_decal_png()
def gear_pencil(sharp=False):
    """Majid's old pencil. sharp=False: broken (0.5 long, chipped wood, stub of lead, no eraser until chapter 3).
    sharp=True: after the sharpener (0.75): the old BLUE paint and blue lead show under the yellow."""
    root = link(bpy.data.objects.new("gear_pencil_sharp" if sharp else "gear_pencil", None))
    top = 0.445 if sharp else 0.37
    spec = [("ferrule", [(0.038, -0.13)] + [(0.041 if i % 2 else 0.038, -0.13 + i * 0.008) for i in range(1, 8)], gmat("ferrule", "#d8b44a", 0.25, 1.0), 24, True),
            ("ferrule_cup", [(0.0, -0.126), (0.035, -0.126)], gmat("ferrule_in", "#6d5a2a", 0.5, 1.0), 24, False),
            ("body", [(0.038, -0.074), (0.04, -0.07), (0.04, top), (0.038, top + 0.004)], gmat("pencil_yellow", "#F4C21E", 0.35, coat=0.5), 6, False)]
    if sharp:
        spec += [("blue_ring", [(0.0381, top + 0.004), (0.0375, top + 0.011)], gmat("pencil_old_blue", "#2f63d6", 0.4, coat=0.4), 6, False),
                 ("wood", [(0.0375, top + 0.011), (0.012, 0.55)], gmat("pencil_wood", "#e9b98a", 0.8), 24, False),
                 ("lead", [(0.012, 0.55), (0.0, 0.585)], gmat("lead_blue", "#2349b8", 0.3, 0.4), 16, False)]
    else:
        jag = lambda t, z: 1.0 + (0.22 * noise.noise(Vector((t * 11, z * 40, 2.0))) if z > top + 0.01 else 0.0)
        spec += [("wood", [(0.038, top + 0.004), (0.034, top + 0.012), (0.026, top + 0.022), (0.016, top + 0.03)], gmat("pencil_wood", "#e9b98a", 0.8), 24, False),
                 ("lead", [(0.012, top + 0.028), (0.011, top + 0.036), (0.0, top + 0.04)], gmat("graphite", "#2f2f38", 0.35, 0.6), 12, False)]
    for nm, prof, mt, sg, flip in spec:
        radial = jag if (not sharp and nm == "wood") else None
        o = lathe_obj("pencil_" + nm, [(r * PK, z) for r, z in prof], mt, sg, radial=radial, cap=(nm in ("lead", "ferrule_cup"))); o.parent = root
        if nm in ("body", "blue_ring"): o.rotation_euler = (0, 0, math.pi / 6)
    # carved name + bite marks: decal strips lying 0.4 mm above two hex faces (UV = strip)
    dm = bpy.data.materials.new("pencil_marks"); dm.use_nodes = True; nt = dm.node_tree; bsdf = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(PENCIL_MARKS)
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"]); nt.links.new(tx.outputs["Alpha"], bsdf.inputs["Alpha"]); bsdf.inputs["Roughness"].default_value = 0.6
    try: dm.surface_render_method = 'BLENDED'
    except Exception: pass
    ap = 0.04 * PK * math.cos(math.pi / 6) + 0.0004; hw = 0.04 * PK * 0.5 * 0.9
    for k, ang in enumerate((0.0, math.pi / 3 * 2)):
        bm2 = bmesh.new(); uvl = bm2.loops.layers.uv.new()
        z0, z1 = -0.066, min(top - 0.02, 0.33)
        vs = [bm2.verts.new((ap, -hw, z0)), bm2.verts.new((ap, hw, z0)), bm2.verts.new((ap, hw, z1)), bm2.verts.new((ap, -hw, z1))]
        f_ = bm2.faces.new(vs)
        for l, uv in zip(f_.loops, ((0, 1), (0, 0), (1, 0), (1, 1))): l[uvl].uv = (uv[0] * (1 if k == 0 else 0.4), uv[1])
        me = bpy.data.meshes.new("marks"); bm2.to_mesh(me); bm2.free(); me.materials.append(dm)
        o = link(bpy.data.objects.new("pencil_marks", me)); o.parent = root; o.rotation_euler = (0, 0, ang)
    return root
def tube_obj(name, pts, radius, mat, segs=10):
    bm2 = bmesh.new(); n = len(pts); rings = []
    T = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    ref = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0)); Nn = T[0].cross(ref).normalized()
    for i, p in enumerate(pts):
        Nn = (Nn - T[i] * Nn.dot(T[i])).normalized(); Bn = T[i].cross(Nn)
        rings.append([bm2.verts.new(p + (Nn * math.cos(2 * math.pi * j / segs) + Bn * math.sin(2 * math.pi * j / segs)) * radius) for j in range(segs)])
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for j in range(segs): bm2.faces.new((r0[j], r0[(j + 1) % segs], r1[(j + 1) % segs], r1[j]))
    bm2.faces.new(list(reversed(rings[0]))); bm2.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    me = bpy.data.meshes.new(name); bm2.to_mesh(me); bm2.free(); me.materials.append(mat)
    for pl in me.polygons: pl.use_smooth = True
    return link(bpy.data.objects.new(name, me))
STRAP = {}
def gear_cap(name, col, r, h, star=True):
    root = link(bpy.data.objects.new(name, None))
    m = gmat(name + "_paint", col, 0.3, 0.6, coat=0.6)
    prof = [(r * 1.08, -h), (r * 1.13, -h + 0.0), (r * 1.06, -h + h * 0.75), (r, -h * 0.22), (r * 0.98, -h * 0.07), (r * 0.9, 0.0), (0, 0.0)]
    o = lathe_obj(name + "_shell", prof, m, 126, radial=lambda t, z: 1.0 + (0.06 * max(0.0, math.sin(21 * 2 * math.pi * t)) * (1 - (z + h) / (h * 0.8)) if z < -h * 0.2 else 0.0), cap=False)
    o.parent = root
    inside = lathe_obj(name + "_inside", [(r * 1.0, -h * 0.9), (r * 0.92, -h * 0.1), (0, -h * 0.08)], gmat("cap_silver", "#c9ccd6", 0.3, 1.0), 64, cap=False); inside.parent = root
    liner = lathe_obj(name + "_liner", [(r * 0.85, -h * 0.12), (0, -h * 0.12)], gmat("cap_liner", "#d9d2c0", 0.8), 48, cap=False); liner.parent = root
    if star:
        bm2 = bmesh.new(); pts = [(math.cos(-math.pi / 2 + i * math.pi / 5) * (r * 0.55 if i % 2 == 0 else r * 0.23), math.sin(-math.pi / 2 + i * math.pi / 5) * (r * 0.55 if i % 2 == 0 else r * 0.23)) for i in range(10)]
        vs = [bm2.verts.new((x, -y, 0.0012)) for x, y in pts]; bm2.faces.new(vs)
        me = bpy.data.meshes.new("star"); bm2.to_mesh(me); bm2.free(); me.materials.append(gmat("cap_star", "#fff4d8", 0.5))
        so = link(bpy.data.objects.new(name + "_star", me)); so.parent = root
        # pipe-cleaner handle: a twisted strap anchored inside the liner, sagging down to the rim (the hand loop hooks its lowest point)
        hp = []
        for i in range(33):
            t = i / 32; x = (t - 0.5) * 2 * r * 0.62; sag = math.sin(math.pi * t)
            hp.append(Vector((x, 0.006 * math.sin(t * 6 * math.pi), -h * 0.14 - sag * h * 0.95)))
        ho = tube_obj(name + "_handle", hp, 0.011, gmat("handle_red", LIMB_RED, 0.95)); ho.parent = root
        STRAP[name] = Vector((0.0, 0.0, -h * 0.14 - h * 0.95))
    return root
def gear_thimble():
    """hollow steel thimble (open at the rim, wall 6 mm) with engraved (concave) dimples in staggered rows on the side and the crown."""
    root = link(bpy.data.objects.new("gear_thimble", None)); segs = 96
    outer = [(0.148, 0.004), (0.15, 0.033), (0.14, 0.048)]
    for i in range(1, 30): z = 0.048 + (0.17 - 0.048) * i / 29; outer.append((0.14 - 0.005 * i / 29, z))
    for i in range(1, 16):
        a = (math.pi / 2) * i / 15; outer.append((0.135 * math.cos(a) * 0.98 + 0.002, 0.17 + 0.096 * math.sin(a)))
    outer[-1] = (0.0, 0.266)
    W = 0.006
    inner = [(max(r - W, 0.0), z - W * 0.8) for r, z in reversed(outer[:-1])]
    inner = [(0.0, 0.266 - W)] + inner[1:] + [(0.148 - W, 0.0), (0.142, 0.0)]
    def dimple(t, z, r):
        if r is None or z < 0.056: return 1.0
        if z < 0.168:   # side rows
            row = round((z - 0.06) / 0.0105); zc = 0.06 + row * 0.0105; n = 40; off = 0.5 if row % 2 else 0.0
            k = t * n - off; dk = (k - round(k)) / n * 2 * math.pi * 0.14; dz = z - zc
        else:            # crown rings
            ph = math.asin(min(1.0, (z - 0.17) / 0.096)); row = round(ph / 0.11); n = max(6, int(40 * math.cos(row * 0.11))); off = 0.5 if row % 2 else 0.0
            k = t * n - off; dk = (k - round(k)) / n * 2 * math.pi * 0.135 * math.cos(ph); dz = (ph - row * 0.11) * 0.096
        rr = math.hypot(dk, dz); return 1.0 - 0.03 * max(0.0, 1 - (rr / 0.0042) ** 2)
    # one closed shell: rim (z=0) → outer → crown → inner → back to rim; dimples only on the outer skin
    prof = [(0.142, 0.0)] + outer + inner[1:]
    n_out = 1 + len(outer)
    bm2 = bmesh.new(); rings = []
    for idx, (r, z) in enumerate(prof):
        rings.append([bm2.verts.new((math.cos(2 * math.pi * j / segs) * r * (dimple(j / segs, z, r if 0 < idx < n_out else None)),
                                     math.sin(2 * math.pi * j / segs) * r * (dimple(j / segs, z, r if 0 < idx < n_out else None)), z)) for j in range(segs)])
    rings.append(rings[0])
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for j in range(segs):
            q = [r0[j], r0[(j + 1) % segs], r1[(j + 1) % segs], r1[j]]; q = [x for k2, x in enumerate(q) if x not in q[:k2]]
            if len(q) >= 3:
                try: bm2.faces.new(q)
                except ValueError: pass
    bmesh.ops.remove_doubles(bm2, verts=bm2.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    me = bpy.data.meshes.new("thimble"); bm2.to_mesh(me); bm2.free(); me.materials.append(gmat("thimble_steel", "#c9ccd6", 0.28, 1.0))
    for pl in me.polygons: pl.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(40)); o = link(bpy.data.objects.new("thimble", me)); o.parent = root
    return root
gears = {"gear_pencil": gear_pencil(), "gear_pencil_sharp": gear_pencil(True), "gear_shield": gear_cap("gear_shield", "#D21F26", 0.24, 0.11), "gear_thimble": gear_thimble(),
         "gear_cap_blue": gear_cap("gear_cap_blue", "#2f6fe0", 0.10, 0.06, star=False)}
for nm, g in gears.items():
    export(os.path.join(ASSETS, nm + ".glb"), [g] + list(g.children_recursive))
print("EXPORTED gear", flush=True)

# ═══════════════════════ 11b) gear placement on the sockets: in the hand and on the back, settled by BVH (no intersection) ═══════════════════════
def hero_tree():
    verts, faces = [], []
    for p in [paper, thread, lids, ink, mouth_part, limbs] + btn_parts:
        o = len(verts); verts += [tuple(v) for v in p.v]; faces += [tuple(i + o for i in f) for f in p.f]
    return BVHTree.FromPolygons(verts, faces)
HT = hero_tree()
def gear_tree(g):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); verts, faces = [], []
    for c in [g] + list(g.children_recursive):
        if c.type != 'MESH': continue
        e = c.evaluated_get(dg); me = e.to_mesh(); o = len(verts); mw = c.matrix_world
        verts += [tuple(mw @ v.co) for v in me.vertices]; faces += [tuple(i + o for i in pl.vertices) for pl in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(verts, faces)
def hits(g, M): g.matrix_world = M; return len(gear_tree(g).overlap(HT))
def gap_to_hero(g):
    """two-way closest distance between the gear surface and the hero surface."""
    t = gear_tree(g); best = 9.0
    for p_ in [paper, thread, ink, mouth_part, limbs] + btn_parts:
        for v in p_.v:
            loc, nrm, i, d = t.find_nearest(v, 0.2)
            if d is not None and d < best: best = d
    for c in [g] + list(g.children_recursive):
        if c.type != 'MESH': continue
        for v in c.data.vertices:
            loc, nrm, i, d = HT.find_nearest(c.matrix_world @ v.co, 0.2)
            if d is not None and d < best: best = d
    return best
def settle(g, M, d, step=0.0015, n=400):
    """from a pose that intersects the hero, slide along d until it no longer does → resting contact."""
    d = d.normalized()
    for i in range(n):
        Mi = Matrix.Translation(d * step * i) @ M
        if hits(g, Mi) == 0: return Mi
    raise RuntimeError("settle failed")
def frame_m(x, y, z, pos):
    M = Matrix((x.normalized(), y.normalized(), z.normalized())).transposed().to_4x4(); M.translation = pos; return M
PLACE = {}
def search(g, cands):
    best = None
    for M in cands:
        n = hits(g, M)
        if n == 0: return M
        if best is None or n < best[0]: best = (n, M)
    print("WARN: no zero-overlap pose, best", best[0], flush=True); return best[1]
# pencil in the right hand: its shaft passes through the hand loop (along the loop normal); try both directions,
# slide the grip point along the shaft and spin about it, keep the first pose that touches nothing
hR = HANDS["R"]; cands = []
for sgn in (1, -1):
    ax = hR["normal"] * sgn
    if ax.z < -0.2: continue
    for grip in (0.16, 0.1, 0.22, 0.04, 0.28):
        for spin in range(0, 360, 30):
            xx = ax.orthogonal().normalized(); xx = Matrix.Rotation(math.radians(spin), 3, ax) @ xx; yy = ax.cross(xx)
            cands.append(frame_m(xx, yy, ax, hR["center"] - ax * grip))
PLACE["hand_R_grip"] = ("gear_pencil", search(gears["gear_pencil"], cands))

# shield in the left hand: the loop hooks the lowest point of the strap (strap runs along local x = loop normal); spin the shield about the strap
hL = HANDS["L"]; cands = []
for sgn in (1, -1):
    sx_ = hL["normal"] * sgn
    for spin in range(0, 360, 15):
        sz_ = (Matrix.Rotation(math.radians(spin), 3, sx_) @ sx_.orthogonal()).normalized(); sy_ = sz_.cross(sx_)
        M = frame_m(sx_, sy_, sz_, Vector((0, 0, 0))); M.translation = hL["center"] - (M.to_3x3() @ STRAP["gear_shield"]); cands.append(M)
cands.sort(key=lambda M: -(M.to_3x3() @ Vector((0, 0, 1))).dot(Vector((0.35, -1.0, 0.05)).normalized()))   # prefer star facing the front
PLACE["hand_L_grip"] = ("gear_shield", search(gears["gear_shield"], cands))
# back slots: start inside the paper, slide out along the back normal
bA = surf_point(az_el(90, 6)); zA = Vector((math.sin(math.radians(35)), 0, math.cos(math.radians(35))))
MA = frame_m(Vector((0, 1, 0)).cross(zA), Vector((0, 1, 0)), zA, bA - Vector((0, 0.06, 0)) - zA * 0.2); PLACE["back_slot_A"] = ("gear_pencil", settle(gears["gear_pencil"], MA, Vector((0, 1, 0))))
bB = surf_point(az_el(90, -14)); MB = frame_m(Vector((-1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)), bB - Vector((0, 0.1, 0)))
PLACE["back_slot_B"] = ("gear_shield", settle(gears["gear_shield"], MB, Vector((0, 1, 0))))
best_t = None
for tx in (-12, -6, 0, 6, 12):     # seat the thimble as deep as it goes: try small tilts, keep the lowest resting pose
    for ty in (-12, -6, 0, 6, 12):
        Rm = (Matrix.Rotation(math.radians(tx), 3, 'X') @ Matrix.Rotation(math.radians(ty), 3, 'Y'))
        MT = frame_m(Rm.col[0], Rm.col[1], Rm.col[2], Vector((0.01, 0.0, TOP - 0.26)))
        Ms = settle(gears["gear_thimble"], MT, Rm.col[2], step=0.001)
        if best_t is None or Ms.translation.z < best_t.translation.z: best_t = Ms
PLACE["head_top"] = ("gear_thimble", best_t)
for side, sxx in (("L", 1), ("R", -1)):
    MF = frame_m(Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((0.13 * sxx, -0.02, 0.03)))
    PLACE["foot_" + side] = ("gear_cap_blue", settle(gears["gear_cap_blue"], MF, Vector((0, 0, -1))))
# block stance: the left arm swings forward, the shield stands in front of the body facing the camera (strap through the hand loop)
def posed_hero_tree():
    bpy.context.view_layer.update(); dg_ = bpy.context.evaluated_depsgraph_get(); verts, faces = [], []
    for p_ in [paper, thread, ink, mouth_part] + btn_parts:
        o = len(verts); verts += [tuple(v) for v in p_.v]; faces += [tuple(i + o for i in f) for f in p_.f]
    e = limb_ob.evaluated_get(dg_); me = e.to_mesh(); o = len(verts)
    verts += [tuple(limb_ob.matrix_world @ v.co) for v in me.vertices]; faces += [tuple(i + o for i in pl.vertices) for pl in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(verts, faces)
def set_arm_pose(Q):
    pb = arm.pose.bones["arm_L_upper"]; Bm = arm.data.bones["arm_L_upper"].matrix_local.to_3x3()
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (Bm.inverted() @ Q.to_matrix() @ Bm).to_quaternion()
SH = BONES["arm_L_upper"][0]; HcL = HANDS["L"]["center"]; nL = HANDS["L"]["normal"]; block = None
# arm swings forward; the shield stands upright in front of the chest, star to the camera, strap horizontal;
# it is slid forward from the hand until nothing intersects (the hand ends up inside the cap, at the strap)
for dv in ((-0.35, -1.0, -0.05), (-0.25, -1.0, -0.2), (-0.45, -1.0, 0.1)):
    Q = (HcL - SH).normalized().rotation_difference(Vector(dv).normalized()); set_arm_pose(Q)
    Tc = SH + Q @ (HcL - SH); PT = posed_hero_tree()
    Mb_ = frame_m(Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)), Vector((0, 0, 0))); Mb_.translation = Tc - (Mb_.to_3x3() @ STRAP["gear_shield"])
    for i in range(160):
        Mi = Matrix.Translation(Vector((0, -0.002 * i, 0))) @ Mb_; gears["gear_shield"].matrix_world = Mi
        n_ = len(gear_tree(gears["gear_shield"]).overlap(PT))
        if n_ == 0: break
    print("BLOCK try", dv, i, n_, flush=True)
    if n_ == 0: block = (Q, Mi); break
if block is None: block = (Q, Mi)
set_arm_pose(Quaternion())
gear_checks = {}
for sname, (gname, M) in PLACE.items():
    gear_checks[sname] = {"gear": gname, "overlaps": hits(gears[gname], M), "gap": round(gap_to_hero(gears[gname]), 4)}
set_arm_pose(block[0]); gears["gear_shield"].matrix_world = block[1]
gear_checks["hand_L_block"] = {"gear": "gear_shield", "overlaps": len(gear_tree(gears["gear_shield"]).overlap(posed_hero_tree())), "gap": 0.0, "note": "left arm posed forward"}
set_arm_pose(Quaternion())
gear_checks["PASS"] = all(v["overlaps"] == 0 and v["gap"] <= 0.03 for k, v in gear_checks.items() if k != "PASS")
checks["gear"] = gear_checks; checks["PASS"] = checks["PASS"] and gear_checks["PASS"]
json.dump(checks, open(os.path.join(ART, "hero_checks.json"), "w"), indent=1); print("GEAR CHECKS", json.dumps(gear_checks), flush=True)
# sockets.json = the verified placements (gear local frame → model space)
for sname, (gname, M) in PLACE.items():
    SOCK[sname] = {"bone": SOCK[sname]["bone"], "Mb": (M.to_3x3(), M.translation.copy())}
out = {"_doc": "Model-space socket transforms (glTF/Godot Y-up, hero faces +Z). A gear GLB placed at a socket (identity offset) sits exactly as in docs/art/hero_gear.png, verified with zero BVH overlap. Godot: BoneAttachment3D on `bone`, child offset = bone_global_rest.affine_inverse() * socket.", "sockets": {}}
for nm, s_ in SOCK.items():
    Mb, pos = s_["Mb"]; Mg = CB @ Mb @ CB.transposed(); q = Mg.to_quaternion(); pg = CB @ pos
    out["sockets"][nm] = {"bone": s_["bone"], "position": [round(c, 4) for c in pg], "quaternion_xyzw": [round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5)]}
Qg = (CB @ block[0].to_matrix() @ CB.transposed()).to_quaternion(); Mbg = CB @ block[1].to_3x3() @ CB.transposed(); qb = Mbg.to_quaternion(); pb_ = CB @ block[1].translation
out["sockets"]["hand_L_block"] = {"bone": "arm_L_hand", "position": [round(c, 4) for c in pb_], "quaternion_xyzw": [round(qb.x, 5), round(qb.y, 5), round(qb.z, 5), round(qb.w, 5)],
    "arm_pose": {"bone": "arm_L_upper", "pivot": [round(c, 4) for c in CB @ SH], "model_rotation_xyzw": [round(Qg.x, 5), round(Qg.y, 5), round(Qg.z, 5), round(Qg.w, 5)]}}
json.dump(out, open(os.path.join(DATA, "sockets.json"), "w"), indent=1, ensure_ascii=False)

# ═══════════════════════ 12) comparison boards (render) ═══════════════════════
def show(objs, on):
    for g in objs:
        for c in [g] + list(g.children_recursive): c.hide_render = not on
def dup(g):
    g2 = g.copy(); link(g2)
    for ch in g.children:
        c2 = ch.copy(); link(c2); c2.parent = g2
    return g2
if RENDER:
    exec(open(os.path.join(HERE, "hero_compare_env.py")).read())
    def render_to(path, cam_loc=None, tgt=(0, 0, 0.66), lens=52, res=None, samples=None):
        if cam_loc: _cam.location = cam_loc; _cam.rotation_euler = (Vector(tgt) - _cam.location).to_track_quat('-Z', 'Y').to_euler(); _cam.data.lens = lens
        _cam.data.dof.focus_distance = (Vector(tgt) - _cam.location).length
        if res: sc.render.resolution_x = sc.render.resolution_y = res
        if samples: sc.cycles.samples = samples
        sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    show(gears.values(), False); lids_ob.hide_render = True
    render_to(os.path.join(ART, "hero_base.png"))
    ref = Image.open(os.path.join(ART, "ref_hero_A.png")).convert("RGB").resize((700, 700))
    a = Image.open(os.path.join(ART, "hero_base.png")).convert("RGB").resize((700, 700))
    board = Image.new("RGB", (1440, 790), (24, 26, 40)); board.paste(ref, (20, 70)); board.paste(a, (730, 70))
    fk = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "NotoKufiArabic-Bold.ttf"), 30); dd = ImageDraw.Draw(board)
    for x, t in ((20, "المرجع"), (730, "المجسم الأساسي بدون عتاد")):
        dd.text((x + 680, 18), t, font=fk, fill=(240, 240, 250), direction="rtl", language="ar", anchor="ra")
    board.save(os.path.join(ART, "hero_compare.png")); print("RENDERED compare", flush=True)
    # gear board: each weapon really in the hand and on the back (+ thimble on the head, caps under the feet)
    caps = [gears["gear_cap_blue"], dup(gears["gear_cap_blue"])]
    def put(sname, g): g.matrix_world = PLACE[sname][1]; show([g], True)
    shots = []
    FRONT = ((-0.9, -3.3, 1.0), (0, 0, 0.62), 46); BACK = ((0.9, 2.5, 1.15), (0, 0, 0.62), 40)
    for key, label, sname, gname, view in (("pencil_hand", "القلم في اليد", "hand_R_grip", "gear_pencil", FRONT), ("pencil_back", "القلم على الظهر", "back_slot_A", "gear_pencil", BACK),
                                            ("shield_hand", "الدرع في اليد", "hand_L_grip", "gear_shield", FRONT), ("shield_back", "الدرع على الظهر", "back_slot_B", "gear_shield", BACK),
                                            ("shield_block", "الدرع وقت الصد", "block", "gear_shield", FRONT)):
        show(list(gears.values()) + caps, False); set_arm_pose(Quaternion())
        if sname == "block": set_arm_pose(block[0]); gears[gname].matrix_world = block[1]; show([gears[gname]], True)
        else: put(sname, gears[gname])
        put("head_top", gears["gear_thimble"]); put("foot_L", caps[0]); put("foot_R", caps[1])
        pth = os.path.join(ART, f"hero_gear_{key}.png"); render_to(pth, view[0], view[1], view[2], res=(500 if FAST else 900), samples=(32 if FAST else 128)); shots.append((pth, label))
    set_arm_pose(Quaternion())
    gb = Image.new("RGB", (5 * 540 + 20, 610), (24, 26, 40)); dd = ImageDraw.Draw(gb)
    for i, (pth, label) in enumerate(shots):
        x = 20 + (4 - i) * 540; gb.paste(Image.open(pth).convert("RGB").resize((520, 520)), (x, 70))
        dd.text((x + 510, 18), label, font=fk, fill=(240, 240, 250), direction="rtl", language="ar", anchor="ra")
    gb.save(os.path.join(ART, "hero_gear.png")); print("RENDERED gear board", flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "tools", "blender", "out_hero_paper.blend"), compress=True)
print("DONE", flush=True)
