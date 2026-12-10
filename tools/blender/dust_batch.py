"""Chapter 1 dust creatures (CLAUDE.md: the Dust Lord is a big, scary-cute grey-purple dust monster with glowing red
eyes, hair tufts and dust swirling around him; addendum 1 م١-٤ ١: after reconciliation he shrinks into «غبّور»).
Ultimate Monsters is not reachable from this environment (CREDITS.md), so these are project models (decision 32).

boss_dust_lord  — separate nodes the game animates: Body, Tufts, Eye_L, Eye_R, Mouth, Paw_L, Paw_R (pivots at their centres)
enemy_dust_mite — Body + Eyes (a fuzzy hopper the size of the hero)
npc_ghubbour    — the reconciled Dust Lord: a small dust bunny with ears
Units = game units (1 = 4 cm = the hero's height). Front faces game +z. Blender (x, y, z) = game (x, -z, y).

Run: /home/user/bpyenv/bin/python tools/blender/dust_batch.py [--render]
Out: assets/sughayyir/{boss_dust_lord,enemy_dust_mite,npc_ghubbour}.glb, docs/art/dust_batch.png, docs/art/dust_batch_checks.json"""
import bpy, bmesh, math, random, os, sys, json
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(__file__))
from hero_lib import C, link, obj_from_bm, pipe
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = os.path.join(ROOT, "assets", "sughayyir"); ART = os.path.join(ROOT, "docs", "art")
RENDER = "--render" in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
R = random.Random(23)
_mats = {}
def M(hexs, rough=0.9, emit=0.0, name=None):
    key = (hexs, rough, emit)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(name or ("d_" + hexs.lstrip("#")))
    m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = C(hexs); b.inputs["Roughness"].default_value = rough
    if emit: b.inputs["Emission Color"].default_value = C(hexs); b.inputs["Emission Strength"].default_value = emit
    _mats[key] = m; return m

def gv(x, y, z): return Vector((x, -z, y))

def blob(name, r, center, mat, scale=(1, 1, 1), sub=3, disp=0.0, freq=1.6, seed=0.0, spikes=0.0):
    """lumpy dust: an icosphere pushed by noise (+ optional little fluff spikes)"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts:
        d = v.co.normalized()
        n = noise.noise(d * freq + Vector((seed, seed * 0.37, seed * 0.71)))
        n2 = noise.noise(d * freq * 4.0 + Vector((seed * 2, 0, 0)))
        k = 1 + disp * n + spikes * max(0.0, n2) ** 2 * 3.0
        v.co = d * r * k
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[2], v.co.z * scale[1]))
    ob = obj_from_bm(name, bm, mat, sharp_angle=180); ob.location = gv(*center)
    return ob

def ell(name, r, center, mat, scale=(1, 1, 1), seg=20, ring=12):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=r)
    for v in bm.verts: v.co = Vector((v.co.x * scale[0], v.co.y * scale[2], v.co.z * scale[1]))
    ob = obj_from_bm(name, bm, mat, sharp_angle=180); ob.location = gv(*center); return ob

def cone(name, r, h, base, tip_dir, mat, seg=8):
    """a small curved claw/fang from `base` along `tip_dir` (game coords)"""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=0.0, depth=h)
    for v in bm.verts: v.co.z += h / 2
    ob = obj_from_bm(name, bm, mat, sharp_angle=180)
    d = gv(*tip_dir).normalized()
    ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    ob.location = gv(*base); return ob

def join(name, parts, pivot):
    """join parts into one object whose origin is `pivot` (game coords)"""
    for p in parts:
        if p.type == 'CURVE':
            bpy.ops.object.select_all(action='DESELECT'); p.select_set(True); bpy.context.view_layer.objects.active = p
            bpy.ops.object.convert(target='MESH')
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name; ob.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    pv = gv(*pivot)
    for v in ob.data.vertices: v.co -= pv
    ob.location = pv
    return ob

CHECKS = {}; OUT = {}; LABEL = {}
def export(name, nodes, label):
    root = link(bpy.data.objects.new(name, None))
    for n in nodes: n.parent = root
    vs = [n.matrix_world @ v.co for n in nodes for v in n.data.vertices]
    lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
    lift = -lo.z      # bottom exactly on the floor
    root.location.z += lift
    CHECKS[name] = {"size_xyz_game": [round(hi.x - lo.x, 3), round(hi.z - lo.z, 3), round(hi.y - lo.y, 3)], "lifted": round(lift, 3),
                    "nodes": [n.name for n in nodes], "tris": sum(len(p.vertices) - 2 for n in nodes for p in n.data.polygons)}
    bpy.ops.object.select_all(action='DESELECT'); root.select_set(True)
    for n in nodes: n.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(ASSETS, name + ".glb"), export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True, export_materials='EXPORT', export_animations=False)
    OUT[name] = (root, nodes); LABEL[name] = label

FUR = M("#8f879f", 1.0); FUR_D = M("#6f6782", 1.0); FUR_L = M("#b3aac4", 1.0)
HAIR = M("#ece4d4", 0.8); HAIR_D = M("#4d4658", 0.9); CLAW = M("#f2ead8", 0.45)
EYE = M("#ff2a2a", 0.3, emit=4.0); PUPIL = M("#3a0008", 0.3); GLINT = M("#fff2c0", 0.2, emit=3.0)
MOUTH = M("#1a0a12", 0.6); FANG = M("#f5eee0", 0.4)

# ═══════════════════════ the Dust Lord (≈ 6.4 wide, 5.9 tall: fits the 8-unit space under the bed) ═══════════════════════
BC = (0, 2.7, 0)
body = [blob("core", 2.7, BC, FUR, scale=(1.18, 0.95, 1.0), sub=4, disp=0.16, freq=1.4, seed=1.0, spikes=0.05)]
for i in range(22):                                   # fluffy lumps all over (a giant dust bunny)
    d = Vector((R.uniform(-1, 1), R.uniform(-0.15, 1), R.uniform(-1, 0.75))).normalized()
    c = Vector(BC) + Vector((d.x * 2.55 * 1.15, d.y * 2.4, d.z * 2.45))
    body.append(blob("lump", R.uniform(0.7, 1.15), tuple(c), [FUR, FUR_D, FUR_L][i % 3], sub=2, disp=0.3, freq=2.2, seed=i * 1.7, spikes=0.08))
for s in (-1, 1):                                     # heavy fuzzy brows: scary-cute
    body.append(blob("brow", 0.55, (s * 1.0, 4.15, 2.05), FUR_D, scale=(1.5, 0.5, 0.7), sub=2, disp=0.3, seed=s * 3))
body_ob = join("Body", body, BC)

tufts = []
for i in range(46):                                   # loose hair / thread tufts sticking out (they sway in game)
    d = Vector((R.uniform(-1, 1), R.uniform(0.0, 1), R.uniform(-1, 0.6))).normalized()
    b0 = Vector(BC) + Vector((d.x * 2.9, d.y * 2.6, d.z * 2.6))
    b1 = b0 + d * R.uniform(0.7, 1.4) + Vector((R.uniform(-0.3, 0.3), R.uniform(0.0, 0.4), R.uniform(-0.3, 0.3)))
    b2 = b1 + d * R.uniform(0.3, 0.7) + Vector((R.uniform(-0.4, 0.4), R.uniform(-0.3, 0.2), R.uniform(-0.4, 0.4)))
    tufts.append(pipe("hair", [gv(*b0), gv(*b1), gv(*b2)], R.uniform(0.025, 0.05), HAIR if i % 3 else HAIR_D))
tufts_ob = join("Tufts", tufts, BC)

eyes = []
for s, nm in ((-1, "Eye_L"), (1, "Eye_R")):
    ec = (s * 0.98, 3.45, 2.42)
    p = [ell("eye", 0.5, ec, EYE, scale=(1.25, 0.95, 0.45))]
    p.append(ell("pupil", 0.2, (ec[0] + s * 0.05, ec[1] - 0.05, ec[2] + 0.18), PUPIL, scale=(0.55, 1.5, 0.4)))   # slit
    p.append(ell("glint", 0.09, (ec[0] - 0.18, ec[1] + 0.2, ec[2] + 0.22), GLINT, seg=10, ring=6))
    eyes.append(join(nm, p, ec))

mc = (0, 2.05, 2.55)
mp = [ell("mouth", 0.85, mc, MOUTH, scale=(1.45, 0.42, 0.42))]
for k in range(5):                                    # little dusty fangs along the top lip
    x = -0.9 + k * 0.45
    mp.append(cone("fang", 0.09 if k % 2 else 0.12, 0.32 if k % 2 else 0.42, (x, mc[1] + 0.22, mc[2] + 0.28), (0, -1, 0.25), FANG))
mouth_ob = join("Mouth", mp, mc)

paws = []
for s, nm in ((-1, "Paw_L"), (1, "Paw_R")):
    pc = (s * 2.75, 0.7, 1.95)
    p = [blob("paw", 0.95, pc, FUR, scale=(1.1, 0.75, 1.25), sub=3, disp=0.22, freq=2.0, seed=s * 5, spikes=0.06)]
    for k in range(3):
        p.append(cone("claw", 0.13, 0.62, (pc[0] - 0.38 + k * 0.38, pc[1] - 0.25, pc[2] + 0.95), (0, -0.35, 1), CLAW))
    paws.append(join(nm, p, pc))
export("boss_dust_lord", [body_ob, tufts_ob] + eyes + [mouth_ob] + paws, "سيد الغبار")

# ═══════════════════════ dust mite (hero-sized fuzzy hopper; eyes glow before it charges) ═══════════════════════
for o in list(bpy.data.objects): o.hide_render = True
p = [blob("body", 0.5, (0, 0.6, 0), FUR, scale=(1.0, 0.85, 1.0), sub=3, disp=0.25, freq=2.5, seed=7, spikes=0.12)]
for i in range(8):
    a = i * math.tau / 8
    p.append(blob("tuft", 0.2, (math.cos(a) * 0.45, 0.62 + math.sin(i * 1.7) * 0.18, math.sin(a) * 0.45), [FUR_D, FUR_L][i % 2], sub=1, disp=0.3, seed=i))
for i in range(4):
    x = -0.3 + (i % 2) * 0.6; z = -0.2 + (i // 2) * 0.4
    p.append(pipe("leg", [gv(x * 0.8, 0.45, z), gv(x * 1.25, 0.2, z * 1.2), gv(x * 1.35, 0.02, z * 1.25)], 0.045, HAIR_D))
mb = join("Body", p, (0, 0.6, 0))
MEYE = M("#ffe9a8", 0.3, emit=1.5)
q = []
for s in (-1, 1):
    q.append(ell("eye", 0.13, (0.18 * s, 0.72, 0.44), MEYE, scale=(1, 1.2, 0.6), seg=12, ring=8))
    q.append(ell("pupil", 0.06, (0.18 * s, 0.7, 0.51), PUPIL, scale=(1, 1.2, 0.6), seg=10, ring=6))
me = join("Eyes", q, (0, 0.72, 0.45))
export("enemy_dust_mite", [mb, me], "عثّة الغبار")

# ═══════════════════════ «غبّور»: the reconciled Dust Lord, a small friendly dust bunny ═══════════════════════
p = [blob("body", 0.6, (0, 0.62, 0), FUR_L, scale=(1.05, 0.95, 1.0), sub=3, disp=0.1, freq=2.2, seed=12, spikes=0.04)]
for s in (-1, 1):
    p.append(blob("ear", 0.22, (s * 0.25, 1.35, -0.1), FUR, scale=(0.8, 2.2, 0.55), sub=2, disp=0.12, seed=s * 9))
    p.append(ell("cheek", 0.1, (s * 0.36, 0.55, 0.6), M("#ff8fa3", 0.8), scale=(1.2, 0.8, 0.4), seg=10, ring=6))
WE = M("#fbf8f2", 0.25); KE = M("#1b1622", 0.2)
for s in (-1, 1):
    p.append(ell("eye", 0.15, (s * 0.21, 0.8, 0.62), WE, scale=(1, 1.15, 0.5), seg=12, ring=8))
    p.append(ell("pupil", 0.085, (s * 0.21, 0.77, 0.69), M("#c8102e", 0.3, emit=0.6), scale=(1, 1.1, 0.5), seg=10, ring=6))  # still a bit red: it is him
    p.append(ell("glint", 0.03, (s * 0.21 + 0.04, 0.82, 0.73), M("#ffffff", 0.1, emit=0.5), seg=8, ring=5))
p.append(pipe("smile", [gv(-0.12, 0.55, 0.66), gv(0, 0.5, 0.68), gv(0.12, 0.55, 0.66)], 0.02, KE))
for i in range(10):   # stray hairs only on the sides/back, never across the face
    a = R.uniform(0.35, math.pi - 0.35) + (math.pi if i % 2 else 0.0)
    a = a if math.sin(a) < 0.3 else a + math.pi
    p.append(pipe("hair", [gv(math.cos(a) * 0.55, 0.7, math.sin(a) * 0.55), gv(math.cos(a) * 0.85, 0.85, math.sin(a) * 0.85)], 0.02, HAIR))
g = join("Body", p, (0, 0.62, 0))
export("npc_ghubbour", [g], "غبّور")

json.dump(CHECKS, open(os.path.join(ART, "dust_batch_checks.json"), "w"), indent=1, ensure_ascii=False)
print("DUST", json.dumps(CHECKS, ensure_ascii=False))

if RENDER:
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 640, 520
    sc.view_settings.view_transform = 'Standard'
    try: sc.view_settings.look = 'Medium High Contrast'
    except Exception: pass
    w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.08, 0.07, 0.11, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6; sc.world = w
    gb = bmesh.new(); bmesh.ops.create_grid(gb, x_segments=1, y_segments=1, size=100)
    ground = obj_from_bm("ground", gb, M("#8a5a33", 0.8))
    key = bpy.data.lights.new("key", 'AREA'); key.size = 8; kl = link(bpy.data.objects.new("key", key))
    rim = bpy.data.lights.new("rim", 'AREA'); rim.size = 6; rim.color = (1.0, 0.7, 0.4); rl = link(bpy.data.objects.new("rim", rim))
    cam = link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))); sc.camera = cam; cam.data.lens = 40
    tiles = []
    for n_, (root, nodes) in OUT.items():
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.name != "ground": o.hide_render = True
        for nd in nodes: nd.hide_render = False
        vs = [nd.matrix_world @ v.co for nd in nodes for v in nd.data.vertices]
        lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
        c = (lo + hi) / 2; r = max((hi - lo).length / 2, 0.3)
        cam.location = c + Vector((0.55, -1.6, 0.45)).normalized() * r * 2.6
        cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
        k_ = (r / 2.0) ** 2
        key.energy = 700 * k_ + 30; rim.energy = 500 * k_ + 20
        kl.location = c + Vector((r * 2, -r * 2.2, r * 3)); kl.rotation_euler = (c - kl.location).to_track_quat('-Z', 'Y').to_euler()
        rl.location = c + Vector((-r * 2.5, r * 2, r * 1.2)); rl.rotation_euler = (c - rl.location).to_track_quat('-Z', 'Y').to_euler()
        fp = "/tmp/dust_" + n_ + ".png"; sc.render.filepath = fp; bpy.ops.render.render(write_still=True); tiles.append((n_, fp))
    font = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Lalezar-Regular.ttf"), 30)
    board = Image.new("RGB", (len(tiles) * 660 + 20, 600), (24, 26, 38)); bd = ImageDraw.Draw(board)
    for k, (n_, fp) in enumerate(tiles):
        x = 20 + k * 660
        board.paste(Image.open(fp).convert("RGB"), (x, 60))
        bd.text((x + 630, 12), LABEL[n_], font=font, fill=(255, 240, 220), anchor="ra", direction="rtl", language="ar")
    board.save(os.path.join(ART, "dust_batch.png")); print("RENDERED board")
