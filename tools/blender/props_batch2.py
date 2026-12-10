"""Batch 2 of project-made models (CLAUDE.md: assets in one batch, one preview board):
hub characters  — Abu Hibr (empty clear ballpoint pen, bitten blue cap), Asira (orange-juice box with a bendy straw),
                  Waraqan the crane (old yellowed origami crane);
the bag's inside — crumpled idea balls ×3;
under the bed   — lost socks ×2, tennis ball, shoebox, old toy box, upside-down maths book, dust bunnies ×2, toy car
                  (addendum 2 م٢-٣ ١, GDD list);
pickups         — sticky-note checkpoint, tape piece (heals a heart), sewing buttons (1 / 5 / 25).
Units = game units (1 = 4 cm = the hero's height). Origin = bottom centre. Blender (x, y, z) = game (x, -z, y).

Run: /home/user/bpyenv/bin/python tools/blender/props_batch2.py [--render]
Out: assets/sughayyir/{npc_*,paper_ball_*,ub_*,pickup_*}.glb, docs/art/props_batch2.png, docs/art/props_batch2_checks.json"""
import bpy, bmesh, math, random, os, sys, json
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.dirname(__file__))
from hero_lib import C, link, obj_from_bm, mod, rbox, lathe, pipe
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = os.path.join(ROOT, "assets", "sughayyir"); ART = os.path.join(ROOT, "docs", "art")
RENDER = "--render" in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
R = random.Random(11)
_mats = {}
def M(hexs, rough=0.55, metal=0.0, emit=0.0, alpha=1.0, tex=None, name=None):
    key = (hexs, rough, metal, emit, alpha, tex)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(name or ("p2_" + hexs.lstrip("#")))
    m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = C(hexs); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = C(hexs); b.inputs["Emission Strength"].default_value = emit
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    if tex:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(tex)
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    _mats[key] = m; return m

def gv(x, y, z): return Vector((x, -z, y))
def bx(name, size, center, mat, r=0.05, segs=2, rot=(0, 0, 0)):
    sx, sy, sz = size; cx, cy, cz = center
    return rbox(name, (sx, sz, sy), (cx, -cz, cy), mat, r=r, segs=segs, rot=rot)
def sph(name, r, center, mat, scale=(1, 1, 1), seg=24, ring=14, disp=0.0, seed=0, freq=2.0):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=r)
    for v in bm.verts:
        if disp:
            n = noise.noise(v.co * freq / r + Vector((seed, seed * 0.7, 0)))
            v.co *= 1 + disp * n
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[2], v.co.z * scale[1]))
    ob = obj_from_bm(name, bm, mat, sharp_angle=60); ob.location = gv(*center); return ob

CHECKS = {}; OUT = {}; LABEL = {}
def finish(name, parts, label, bottom=True):
    for p in parts:
        if p.type == 'CURVE':
            bpy.ops.object.select_all(action='DESELECT'); p.select_set(True); bpy.context.view_layer.objects.active = p
            bpy.ops.object.convert(target='MESH')
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    zs = [v.co.z for v in ob.data.vertices]
    if bottom:   # put the lowest point exactly on y=0 (nothing floats, nothing sinks)
        for v in ob.data.vertices: v.co.z -= min(zs)
    lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)]); hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
    CHECKS[name] = {"size_xyz_game": [round(hi.x - lo.x, 3), round(hi.z - lo.z, 3), round(hi.y - lo.y, 3)], "min_y": round(lo.z, 4),
                    "tris": sum(len(p.vertices) - 2 for p in ob.data.polygons)}
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(ASSETS, name + ".glb"), export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True, export_materials='EXPORT', export_animations=False)
    OUT[name] = ob; LABEL[name] = label
    return ob

def eyes(parts, cx, cy, cz, sep, r, look=(0, 0, 1)):
    """cartoon eyes on a front face at game z=cz (white, dark pupil, glint), facing +z"""
    W = M("#fbf8f2", 0.25); K = M("#1b1622", 0.2); G = M("#ffffff", 0.1, emit=0.4)
    for s in (-1, 1):
        parts.append(sph("eye", r, (cx + s * sep, cy, cz), W, scale=(1, 1.15, 0.55), seg=16, ring=10))
        parts.append(sph("pupil", r * 0.55, (cx + s * sep + look[0] * r * 0.2, cy - r * 0.1, cz + r * 0.45), K, scale=(1, 1.1, 0.5), seg=12, ring=8))
        parts.append(sph("glint", r * 0.18, (cx + s * sep + r * 0.22, cy + r * 0.25, cz + r * 0.7), G, seg=8, ring=6))

# ═══════════════════════ Abu Hibr: an empty clear ballpoint pen, bitten blue cap ═══════════════════════
L = 3.6   # pen length ≈ 14 cm
p = []
p.append(lathe("barrel", [(0.0, 0.0), (0.12, 0.02), (0.2, 0.25), (0.24, 0.5), (0.24, L - 0.9), (0.22, L - 0.85), (0.0, L - 0.85)],
               M("#dfe9f2", 0.08, alpha=0.45), segs=6, center=gv(0, 0, 0)))          # hexagonal clear barrel
p.append(lathe("tip", [(0.0, -0.05), (0.03, -0.03), (0.08, 0.08), (0.12, 0.25)], M("#c9ced6", 0.2, 0.9), segs=12, center=gv(0, 0.0, 0)))
p.append(lathe("refill", [(0.05, 0.3), (0.05, L - 1.0)], M("#cfd9ff", 0.2, alpha=0.6), segs=8, cap=False))   # empty ink tube
p.append(lathe("ink_trace", [(0.055, 0.3), (0.055, 0.42)], M("#1f3fb8", 0.3), segs=8, cap=True))           # last drop of ink
cap = lathe("cap", [(0.0, L - 1.1), (0.27, L - 1.1), (0.29, L - 0.3), (0.25, L - 0.05), (0.0, L)], M("#1d4fd1", 0.35), segs=16,
            radial=lambda t, z: 1.0 - (0.18 if (z > L - 0.4 and (int(t * 5) % 2 == 0)) else 0.0))   # bite dents near the top
p.append(cap)
p.append(bx("clip", (0.1, 1.3, 0.12), (0, L - 0.75, -0.33), M("#1d4fd1", 0.35), r=0.04))
p.append(bx("button", (0.12, 0.18, 0.12), (0, L + 0.06, 0), M("#e8eef6", 0.2), r=0.05))
eyes(p, 0, L - 0.62, 0.27, 0.12, 0.11)
p.append(pipe("mustache", [gv(-0.17, L - 0.85, 0.27), gv(0, L - 0.8, 0.29), gv(0.17, L - 0.85, 0.27)], 0.03, M("#f3efe6", 0.9)))
finish("npc_abu_hibr", p, "أبو حبر")

# ═══════════════════════ Asira: orange-juice box with a bendy straw ═══════════════════════
BW, BH, BD = 1.6, 2.6, 1.0
art = os.path.join(ASSETS, "npc_asira_print.png")
im = Image.new("RGB", (256, 256), (255, 156, 32)); d = ImageDraw.Draw(im)
d.rectangle([0, 0, 256, 40], fill=(255, 255, 255)); d.rectangle([0, 216, 256, 256], fill=(60, 170, 70))
for i in range(3): d.ellipse([30 + i * 70, 150, 90 + i * 70, 210], fill=(255, 120, 0), outline=(200, 80, 0), width=4)
d.ellipse([168, 48, 236, 116], fill=(90, 190, 80))
im.save(art)
p = [bx("box", (BW, BH, BD), (0, BH / 2, 0), M("#ff9424", 0.45), r=0.12)]
p.append(bx("band", (BW + 0.02, 0.35, BD + 0.02), (0, BH - 0.45, 0), M("#ffffff", 0.5), r=0.05))
p.append(bx("leaf_band", (BW + 0.02, 0.25, BD + 0.02), (0, 0.2, 0), M("#3caa46", 0.5), r=0.05))
for i in range(2): p.append(sph("slice", 0.22, ((i - 0.5) * 0.7, 0.7, BD / 2 + 0.01), M("#ffb33a", 0.4), scale=(1, 1, 0.15), seg=14, ring=6))
p.append(bx("top_seam", (BW * 0.98, 0.25, BD * 0.3), (0, BH + 0.1, 0), M("#ffffff", 0.5), r=0.05))
for s in (-1, 1): p.append(bx("ear", (0.3, 0.18, BD * 0.9), (s * (BW / 2 + 0.05), BH - 0.1, 0), M("#ffffff", 0.5), r=0.05, rot=(0, 0, s * 0.4)))
straw = [gv(0.4, BH - 0.2, 0.1), gv(0.4, BH + 0.9, 0.1), gv(0.42, BH + 1.15, 0.15), gv(0.55, BH + 1.25, 0.25), gv(0.85, BH + 1.25, 0.3)]
p.append(pipe("straw", straw, 0.07, M("#ff5a8c", 0.35)))
eyes(p, 0, BH * 0.68, BD / 2 + 0.02, 0.32, 0.2)
p.append(pipe("smile", [gv(-0.28, BH * 0.46, BD / 2 + 0.03), gv(0, BH * 0.38, BD / 2 + 0.05), gv(0.28, BH * 0.46, BD / 2 + 0.03)], 0.04, M("#5a1a12", 0.4)))
for s in (-1, 1): p.append(sph("cheek", 0.12, (s * 0.55, BH * 0.5, BD / 2 + 0.01), M("#ff6f8a", 0.6), scale=(1, 0.7, 0.3), seg=10, ring=6))
finish("npc_asira", p, "عصيرة")

# ═══════════════════════ Waraqan: an old origami crane (yellowed paper) ═══════════════════════
CR = M("#efe0b8", 0.8)
bm = bmesh.new()
def tri(a, b, c):
    va, vb, vc = (bm.verts.new(gv(*a)), bm.verts.new(gv(*b)), bm.verts.new(gv(*c))); bm.faces.new((va, vb, vc))
S = 1.6
body = [(0, 0.55 * S, 0.45 * S), (0, 0.55 * S, -0.45 * S), (0, 1.05 * S, 0), (0, 0.25 * S, 0)]
# body: a folded diamond (two halves with a valley)
for side in (-1, 1):
    ex = 0.28 * S * side
    tri(body[0], body[2], (ex, 0.6 * S, 0)); tri(body[2], body[1], (ex, 0.6 * S, 0))
    tri(body[1], body[3], (ex, 0.6 * S, 0)); tri(body[3], body[0], (ex, 0.6 * S, 0))
    # wings: long triangles raised in a gentle V
    tri((0, 0.95 * S, 0.3 * S), (0, 0.95 * S, -0.35 * S), (side * 1.45 * S, 1.45 * S, -0.1 * S))
    tri((0, 0.95 * S, 0.3 * S), (side * 1.45 * S, 1.45 * S, -0.1 * S), (side * 0.6 * S, 1.12 * S, 0.25 * S))
# neck (forward, +z) with the folded head, tail (back) — thin double-sided spikes
for side in (-1, 1):
    tri((0, 0.6 * S, 0.4 * S), (side * 0.05 * S, 0.7 * S, 0.35 * S), (0, 1.55 * S, 0.95 * S))
    tri((0, 0.6 * S, -0.4 * S), (side * 0.05 * S, 0.7 * S, -0.35 * S), (0, 1.45 * S, -1.0 * S))
    tri((0, 1.55 * S, 0.95 * S), (side * 0.04 * S, 1.5 * S, 0.9 * S), (0, 1.38 * S, 1.22 * S))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
crane = obj_from_bm("crane", bm, CR, smooth=False)
mod(crane, 'SOLIDIFY', thickness=0.02, offset=0.0)
p = [crane]
p.append(sph("eye", 0.035 * S, (0.03 * S, 1.48 * S, 1.0 * S), M("#2a2016", 0.3), seg=8, ring=6))
p.append(sph("eye", 0.035 * S, (-0.03 * S, 1.48 * S, 1.0 * S), M("#2a2016", 0.3), seg=8, ring=6))
finish("npc_crane", p, "الكركي ورقان")

# ═══════════════════════ crumpled idea balls (inside the bag) ═══════════════════════
paper_tex = os.path.join(ASSETS, "paper_ball_lines.png")
im = Image.new("RGB", (256, 256), (237, 232, 220)); d = ImageDraw.Draw(im)
for y in range(12, 256, 22): d.line([0, y, 256, y], fill=(110, 150, 216), width=2)
d.line([40, 0, 40, 256], fill=(224, 106, 106), width=2)
im.save(paper_tex)
for k in range(3):
    r = [1.1, 0.8, 1.4][k]
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
    uv = bm.loops.layers.uv.new("UVMap")
    for v in bm.verts:
        n1 = noise.noise(v.co * 1.6 / r + Vector((k * 3, 0, 0)))
        crease = abs(noise.noise(v.co * 3.5 / r + Vector((0, k * 5, 1))))
        v.co *= 1 + 0.22 * n1 - 0.18 * crease
    for f in bm.faces:
        for l in f.loops:
            c = l.vert.co; l[uv].uv = (c.x / r * 0.5 + 0.5 + c.z * 0.1, c.y / r * 0.5 + 0.5)
    ob = obj_from_bm("ball", bm, M("#ffffff", 0.85, tex=paper_tex, name="paper_ball"), smooth=False)
    finish("paper_ball_%d" % k, [ob], "كرة فكرة %d" % (k + 1))

# ═══════════════════════ under the bed ═══════════════════════
def sock(name, col, stripe, label):
    # an L-shaped tube: leg + foot, lying flat on its side, with stripes and a heel patch
    pts = [gv(-3.0, 0.5, 0), gv(-1.0, 0.5, 0.05), gv(0.4, 0.55, 0.25), gv(1.4, 0.55, 1.2), gv(1.9, 0.5, 2.3)]
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.62; cu.bevel_resolution = 4
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1)
    for pt, q in zip(sp.points, pts): pt.co = (q.x, q.y, q.z, 1)
    sp.use_endpoint_u = True; sp.order_u = 3
    ob = link(bpy.data.objects.new(name, cu)); cu.materials.append(M(col, 0.95))
    ob.scale = (1, 1, 0.55)
    p = [ob]
    for i in range(3):
        p.append(lathe("stripe", [(0.66, 0.0), (0.66, 0.35)], M(stripe, 0.95), segs=16, cap=False, center=gv(-2.7 + i * 0.6, 0.5, 0), rot=(0, math.pi / 2, 0)))
        p[-1].scale = (0.55, 1, 1)
    p.append(sph("toe", 0.5, (1.9, 0.42, 2.35), M(stripe, 0.95), scale=(1.15, 0.6, 1.0), seg=14, ring=8))
    return finish(name, p, label)
sock("ub_sock_red", "#e2453f", "#f5efe4", "جورب ضائع أحمر")
sock("ub_sock_blue", "#3f6fe2", "#f2c94c", "جورب ضائع أزرق")

p = [sph("ball", 0.85, (0, 0.85, 0), M("#d6e83a", 0.95), seg=28, ring=16, disp=0.03, freq=6.0)]
seam = []
for i in range(65):
    t = i / 64 * 2 * math.pi
    x = 0.865 * (0.7 * math.cos(t) + 0.3 * math.cos(3 * t)); z = 0.865 * (0.7 * math.sin(t) - 0.3 * math.sin(3 * t))
    y = 0.865 * 2 * math.sqrt(0.21) * math.sin(2 * t) * 0.9
    v = Vector((x, y, z)).normalized() * 0.87
    seam.append(gv(v.x, 0.85 + v.y, v.z))
p.append(pipe("seam", seam, 0.04, M("#f4f4ee", 0.8)))
for j in range(10):   # grey dust stuck on the felt
    a = R.uniform(0, 6.28); e = R.uniform(-0.6, 0.9)
    p.append(sph("dust", 0.12, (math.cos(a) * 0.82 * math.cos(e), 0.85 + 0.82 * math.sin(e), math.sin(a) * 0.82 * math.cos(e)), M("#9b97a6", 1.0), seg=8, ring=5, disp=0.4))
finish("ub_tennis_ball", p, "كرة تنس")

p = [bx("box", (8.0, 2.6, 5.0), (0, 1.3, 0), M("#e9d9bf", 0.8), r=0.08)]
p.append(bx("lid", (8.2, 0.7, 5.2), (0.0, 2.75, 0.0), M("#d85b3a", 0.7), r=0.08, rot=(0, 0, 0.04)))
p.append(bx("logo", (2.6, 0.06, 1.4), (1.8, 3.12, 1.0), M("#ffffff", 0.6), r=0.03))
for i in range(3): p.append(bx("letter", (1.8, 0.08, 1.2), (-2.2 + i * 0.4, 3.0 + i * 0.05, -0.8 + i * 0.3), M("#fff7e8", 0.9), r=0.02, rot=(0, 0.3 * i, 0.05 * i)))
finish("ub_shoebox", p, "علبة أحذية")

W = M("#c27a3c", 0.6); WD = M("#8a4f24", 0.6)
p = [bx("chest", (10.0, 4.6, 6.0), (0, 2.3, 0), W, r=0.25)]
for x in (-4.6, 4.6): p.append(bx("band", (0.5, 4.7, 6.1), (x, 2.35, 0), WD, r=0.12))
lid = bx("lid", (10.2, 0.8, 6.2), (0.9, 5.0, 0.4), W, r=0.25, rot=(0.0, 0.06, 0.25)); p.append(lid)   # lid pushed askew
for i, (c, s) in enumerate([("#e23b3b", 0.8), ("#3d74f5", 0.6), ("#43b85c", 0.7)]):
    p.append(sph("toy", s, (-3.0 + i * 2.4, s, 4.0 + 0.3 * i), M(c, 0.5), seg=12, ring=8))
p.append(bx("block", (1.0, 1.0, 1.0), (3.6, 0.5, 3.9), M("#f2b33a", 0.5), r=0.12, rot=(0.0, 0.0, 0.5)))
finish("ub_toy_box", p, "صندوق ألعاب قديم")

bm = bmesh.new()   # upside-down open book: a tent (two covers + page block)
cov = M("#3a6ccf", 0.6); pg = M("#f5efe1", 0.9)
p = []
for s in (-1, 1):
    b = bx("cover", (3.1, 0.12, 4.4), (s * 1.45, 0.75, 0), cov, r=0.04)
    b.rotation_euler = (0, s * 0.42, 0); p.append(b)
    pb = bx("pages", (2.9, 0.35, 4.2), (s * 1.38, 0.58, 0), pg, r=0.04)
    pb.rotation_euler = (0, s * 0.42, 0); p.append(pb)
p.append(bx("spine", (0.5, 0.25, 4.4), (0, 1.33, 0), cov, r=0.08))
p.append(bx("title", (1.2, 0.05, 1.6), (1.3, 0.86, 0.6), M("#f2c94c", 0.5), r=0.02, rot=(0, 0.42, 0)))
finish("ub_book", p, "كتاب مقلوب")

for k in range(2):
    p = []
    for j in range(7):
        a = j / 7 * 6.28; rr = R.uniform(0.3, 0.7)
        p.append(sph("fluff", R.uniform(0.45, 0.8), (math.cos(a) * rr, 0.55 + R.uniform(-0.1, 0.25), math.sin(a) * rr),
                     M("#a9a3b8", 1.0), seg=12, ring=8, disp=0.35, seed=j + k * 10, freq=3.0))
    for j in range(6):   # stray hairs
        a = R.uniform(0, 6.28)
        p.append(pipe("hair", [gv(0, 0.7, 0), gv(math.cos(a) * 0.9, 0.9, math.sin(a) * 0.9), gv(math.cos(a + 0.4) * 1.4, 0.5, math.sin(a + 0.4) * 1.4)], 0.02, M("#6e6878", 0.9)))
    finish("ub_dust_bunny_%d" % k, p, "كرة غبار %d" % (k + 1))

p = [bx("body", (2.4, 0.8, 1.2), (0, 0.6, 0), M("#e2312b", 0.3), r=0.25)]
p.append(bx("cabin", (1.2, 0.6, 1.05), (-0.15, 1.2, 0), M("#e2312b", 0.3), r=0.25))
p.append(bx("window", (1.0, 0.45, 1.08), (-0.15, 1.22, 0), M("#9fd4ff", 0.05), r=0.18))
for x in (-0.8, 0.8):
    for z in (-0.6, 0.6):
        p.append(lathe("wheel", [(0.0, -0.15), (0.32, -0.15), (0.34, 0.0), (0.32, 0.15), (0.0, 0.15)], M("#222026", 0.6), segs=16,
                       center=gv(x, 0.34, z), rot=(math.pi / 2, 0, 0)))
        p.append(lathe("hub", [(0.0, 0.14), (0.14, 0.16), (0.0, 0.18)], M("#d9dde3", 0.2, 0.9), segs=10, center=gv(x, 0.34, z + (0.02 if z > 0 else -0.02)), rot=(math.pi / 2 if z < 0 else -math.pi / 2, 0, 0)))
p.append(bx("stripe", (2.42, 0.15, 1.22), (0, 0.75, 0), M("#ffffff", 0.3), r=0.06))
finish("ub_toy_car", p, "سيارة لعبة")

# ═══════════════════════ pickups ═══════════════════════
bm = bmesh.new(); n = 10
grid = [[bm.verts.new(gv(-0.95 + 1.9 * i / n, 0.02 + (0.25 * (j / n) ** 2 if j > n * 0.6 else 0.0) * (0.3 + i / n), -0.95 + 1.9 * j / n)) for i in range(n + 1)] for j in range(n + 1)]
for j in range(n):
    for i in range(n): bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
note = obj_from_bm("note", bm, M("#ffd93b", 0.7)); mod(note, 'SOLIDIFY', thickness=0.03, offset=1.0)
finish("pickup_sticky_note", [note, pipe("ink", [gv(-0.5, 0.06, -0.2), gv(-0.1, 0.06, 0.25), gv(0.55, 0.06, -0.45)], 0.04, M("#1f4fb8", 0.4))], "ورقة لاصقة (نقطة تفتيش)")

tape = bx("tape", (1.2, 0.04, 0.5), (0, 0.02, 0), M("#e8f4ff", 0.15, alpha=0.55), r=0.015, segs=1)
finish("pickup_tape", [tape, bx("edge", (0.08, 0.05, 0.5), (0.6, 0.025, 0), M("#cfe2f2", 0.3, alpha=0.7), r=0.01, segs=1)], "قطعة شريط لاصق")

for name, r, col, label, metal in (("pickup_button_1", 0.18, "#e23b3b", "زر صغير", 0.0), ("pickup_button_5", 0.28, "#3d74f5", "زر متوسط", 0.0), ("pickup_button_25", 0.38, "#f2c230", "زر ذهبي", 0.9)):
    b = lathe("btn", [(0.0, 0.0), (r, 0.0), (r * 1.02, r * 0.18), (r * 0.8, r * 0.26), (r * 0.7, r * 0.2), (0.0, r * 0.2)], M(col, 0.3, metal), segs=28)
    p = [b]
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        p.append(lathe("hole", [(0.0, r * 0.19), (r * 0.12, r * 0.19), (r * 0.12, r * 0.215), (0.0, r * 0.215)], M("#1b1622", 0.5), segs=8, center=gv(math.cos(a) * r * 0.3, 0, math.sin(a) * r * 0.3)))
    finish(name, p, label)

json.dump(CHECKS, open(os.path.join(ART, "props_batch2_checks.json"), "w"), indent=1, ensure_ascii=False)
print("BATCH2", json.dumps({k: [v["size_xyz_game"], v["min_y"], v["tris"]] for k, v in CHECKS.items()}, ensure_ascii=False))

if RENDER:
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 480, 400
    sc.view_settings.view_transform = 'Standard'
    try: sc.view_settings.look = 'Medium High Contrast'
    except Exception: pass
    w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.1, 0.09, 0.13, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.7; sc.world = w
    gplane = rbox("ground", (200, 200, 1), (0, 0, -0.5), M("#8a5a33", 0.8), r=0)
    key = bpy.data.lights.new("key", 'AREA'); key.energy = 600; key.size = 8; kl = link(bpy.data.objects.new("key", key))
    rim = bpy.data.lights.new("rim", 'AREA'); rim.energy = 350; rim.size = 6; rim.color = (1.0, 0.85, 0.6); rl = link(bpy.data.objects.new("rim", rim))
    cam = link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))); sc.camera = cam; cam.data.lens = 45
    tiles = []
    for n_, ob in OUT.items():
        for o in OUT.values(): o.hide_render = True
        ob.hide_render = False
        lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)]); hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
        c = (lo + hi) / 2; r = max((hi - lo).length / 2, 0.3)
        dirv = Vector((0.7, -1.5, 0.75)).normalized()
        cam.location = c + dirv * r * 2.7; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
        k_scale = r / 2.0
        key.energy = 600 * k_scale * k_scale + 30; rim.energy = 350 * k_scale * k_scale + 20
        kl.location = c + Vector((r * 2, -r * 2, r * 3)); kl.rotation_euler = (c - kl.location).to_track_quat('-Z', 'Y').to_euler()
        rl.location = c + Vector((-r * 2.5, r * 2, r)); rl.rotation_euler = (c - rl.location).to_track_quat('-Z', 'Y').to_euler()
        fp = "/tmp/p2_" + n_ + ".png"; sc.render.filepath = fp; bpy.ops.render.render(write_still=True); tiles.append((n_, fp))
    font = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Lalezar-Regular.ttf"), 26)
    cols = 5; rows = (len(tiles) + cols - 1) // cols
    board = Image.new("RGB", (cols * 500 + 20, rows * 450 + 20), (24, 26, 38)); bd = ImageDraw.Draw(board)
    for k, (n_, fp) in enumerate(tiles):
        x = 20 + (k % cols) * 500; y = 20 + (k // cols) * 450
        board.paste(Image.open(fp).convert("RGB"), (x, y + 40))
        bd.text((x + 478, y + 2), LABEL[n_], font=font, fill=(255, 240, 220), anchor="ra", direction="rtl", language="ar")
    board.save(os.path.join(ART, "props_batch2.png")); print("RENDERED board")
