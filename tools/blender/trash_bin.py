"""The hero's home: a real bedroom bin beside Majid's desk, full of crumpled paper balls (his rejected ideas).
Placeholder for the artist's Blender model: same file name, origin and size contract, so a new room_trash_bin.glb
drops in without code changes (the paper balls are a separate file and stay).

Run:  /home/user/bpyenv/bin/python tools/blender/trash_bin.py [--render]
Out:  assets/sughayyir/room_trash_bin.glb          the bin (origin = bottom centre, fills its data/room_layout.json box)
      assets/sughayyir/room_trash_bin_papers.glb   the paper balls, settled by rigid-body physics (same origin)
      data/trash_bin.json                          rim height, inner radii, pile surface (heightmap), emerge spot
      docs/art/trash_bin.png (with --render)       review renders
Inside Blender: Blender (x, y, z) = game (x, -z, y)."""
import bpy, bmesh, math, random, os, sys, json
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(__file__))
from hero_lib import C, link, obj_from_bm, lathe

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = os.path.join(ROOT, "assets", "sughayyir")
ART = os.path.join(ROOT, "docs", "art")
ITEM = json.load(open(os.path.join(ROOT, "data", "room_layout.json")))["items"]["trash_bin"]
RENDER = "--render" in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
R = random.Random(11)

# ───────────────── sizes (game units: 1 = 4 cm = the hero's height) ─────────────────
W = ITEM["max"][0] - ITEM["min"][0]          # 7.0 = 28 cm across the rolled rim
H = ITEM["max"][1] - ITEM["min"][1]          # 7.6 = 30 cm tall
R_TOP = W / 2 - 0.16                         # outer wall radius under the rim
R_BOT = R_TOP - 0.62                         # tapered: narrower at the bottom
T = 0.12                                     # wall thickness (5 mm)
RIM_Y = H - 0.16

def wall_r(z):           # outer radius at height z
    return R_BOT + (R_TOP - R_BOT) * (z / RIM_Y)

def inner_r(z):
    return wall_r(z) - T

def plastic(hexs, rough=0.45):
    m = bpy.data.materials.new("bin_plastic"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = C(hexs); b.inputs["Roughness"].default_value = rough
    return m

# ───────────────── the bin: one lathed shell (outside up, rolled rim, inside down) with vertical ribs ─────────────────
BIN_MAT = plastic("#D99A2B")
prof = [(0.0, 0.0), (R_BOT - 0.1, 0.0), (R_BOT, 0.08)]
for i in range(1, 15): prof.append((wall_r(RIM_Y * i / 15), RIM_Y * i / 15))
prof += [(R_TOP + 0.1, RIM_Y + 0.04), (R_TOP + 0.16, RIM_Y + 0.1), (R_TOP + 0.12, H), (R_TOP - 0.02, H), (R_TOP - T, RIM_Y)]
for i in range(14, 0, -1): prof.append((inner_r(RIM_Y * i / 15), RIM_Y * i / 15))
prof += [(inner_r(T + 0.02), T + 0.02), (0.0, T)]

def ribs(t, z):          # moulded vertical ribs on the body, smooth band under the rim and at the foot
    if 0.5 < z < RIM_Y - 0.7: return 1.0 + 0.014 * max(0.0, math.cos(t * 36))
    return 1.0
bin_ob = lathe("room_trash_bin", prof, BIN_MAT, segs=72, radial=ribs, cap=False)
bpy.context.view_layer.update()

# ───────────────── crumpled paper balls ─────────────────
paper_tex = os.path.join(ASSETS, "paper_ball_lines.png")
PAPER = bpy.data.materials.new("paper_ball"); PAPER.use_nodes = True
pb = PAPER.node_tree.nodes["Principled BSDF"]; pb.inputs["Roughness"].default_value = 0.9
tx = PAPER.node_tree.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(paper_tex)
PAPER.node_tree.links.new(tx.outputs["Color"], pb.inputs["Base Color"])

def crumple(seed, r, subdiv):
    """crumpled sheet: lumpy sphere with sharp creases (flat shaded = facets read as folds)"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
    uv = bm.loops.layers.uv.new("UVMap")
    off = Vector((seed * 3.1, seed * 1.7, seed * 0.9))
    for v in bm.verts:
        d = v.co.normalized()
        lump = noise.noise(d * 1.4 + off)
        crease = abs(noise.noise(d * 3.2 + off * 2.0)) + 0.5 * abs(noise.noise(d * 6.5 - off))
        v.co = d * r * (1.0 + 0.2 * lump - 0.2 * crease)
    for f in bm.faces:
        for l in f.loops:
            c = l.vert.co; l[uv].uv = (c.x / r * 0.5 + 0.5 + c.z * 0.13, c.y / r * 0.5 + 0.5)
    return bm

balls = []
N_BALLS = 30                                          # fills the bin to about two thirds: a 2–3 unit climb to the rim
for k in range(N_BALLS):
    r = R.uniform(0.78, 1.05)                         # 6–8.5 cm across: a crumpled A4 / notebook sheet
    ob = obj_from_bm("ball%d" % k, crumple(k, r, 3), PAPER, smooth=False)
    a = k * 2.094 + (k // 3) * 0.7                    # 3 per layer, 120° apart, no overlap at the start
    ob.location = (1.25 * math.cos(a), 1.25 * math.sin(a), 1.4 + (k // 3) * 2.25)
    ob.rotation_euler = (R.uniform(0, 6.3), R.uniform(0, 6.3), R.uniform(0, 6.3))
    ob["seed"] = k; ob["r"] = r
    balls.append(ob)

# ───────────────── settle them with rigid-body physics ─────────────────
sc = bpy.context.scene
bpy.ops.rigidbody.world_add()
sc.rigidbody_world.substeps_per_frame = 40; sc.rigidbody_world.solver_iterations = 20
sc.frame_start = 1; sc.frame_end = 420; sc.rigidbody_world.point_cache.frame_end = 420
# simulation-only collider: the bin's exact inner surface, but a thick floor and walls that rise above the rim
# (a 5 mm shell lets fast balls tunnel through; this proxy is deleted after the drop)
pprof = [(0.0, -0.6), (R_BOT + 0.5, -0.6), (R_TOP + 0.5, H + 4.0), (inner_r(RIM_Y) + 0.01 * 0, H + 4.0), (inner_r(RIM_Y), RIM_Y)]
for i in range(14, 0, -1): pprof.append((inner_r(RIM_Y * i / 15), RIM_Y * i / 15))
pprof += [(inner_r(T + 0.02), T + 0.02), (0.0, T)]
proxy = lathe("proxy", pprof, BIN_MAT, segs=72, cap=False)
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active = proxy; proxy.select_set(True)
bpy.ops.rigidbody.object_add(type='PASSIVE'); proxy.rigid_body.collision_shape = 'MESH'
proxy.rigid_body.friction = 0.7; proxy.rigid_body.collision_margin = 0.02
for b in balls:
    bpy.ops.object.select_all(action='DESELECT'); b.select_set(True); bpy.context.view_layer.objects.active = b
    bpy.ops.rigidbody.object_add(type='ACTIVE')
    b.rigid_body.collision_shape = 'CONVEX_HULL'; b.rigid_body.mass = 0.05
    b.rigid_body.friction = 0.95; b.rigid_body.restitution = 0.05
    b.rigid_body.linear_damping = 0.4; b.rigid_body.angular_damping = 0.6; b.rigid_body.collision_margin = 0.02
for f in range(1, 421): sc.frame_set(f)
final = {b.name: b.matrix_world.copy() for b in balls}
bpy.ops.object.select_all(action='DESELECT')
for b in balls + [proxy]: b.select_set(True)
bpy.context.view_layer.objects.active = proxy
bpy.ops.rigidbody.objects_remove()
bpy.ops.rigidbody.world_remove()
sc.frame_set(1)
for b in balls: b.matrix_world = final[b.name]
bpy.data.objects.remove(proxy)
bpy.context.view_layer.update()

# ───────────────── checks: inside the wall, below the rim, resting on something ─────────────────
def verts_world(o):
    return [o.matrix_world @ v.co for v in o.data.vertices]
kept, dropped = [], []
worst_wall = 0.0
for b in balls:
    vs = verts_world(b)
    top = max(v.z for v in vs); low = min(v.z for v in vs)
    # how far any vertex pokes past the inner wall (positive = through the wall)
    poke = max(math.hypot(v.x, v.y) - inner_r(max(0.0, min(RIM_Y, v.z))) for v in vs)
    if top > RIM_Y - 0.5 or low < T - 0.05 or poke > 0.06:
        dropped.append((b.name, round(top, 2), round(poke, 3))); continue
    worst_wall = max(worst_wall, poke); kept.append(b)
for name, *_ in dropped: bpy.data.objects.remove(bpy.data.objects[name])
print("BALLS kept %d dropped %s" % (len(kept), dropped))

# ───────────────── the pile surface: heightmap by rays straight down ─────────────────
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
grid = []; step = 0.35
n = int(R_TOP / step) + 1
for i in range(-n, n + 1):
    for j in range(-n, n + 1):
        x, y = i * step, j * step
        if math.hypot(x, y) > inner_r(RIM_Y) - 0.35: continue
        hit, loc, nor, idx, ob, mtx = sc.ray_cast(dg, Vector((x, y, H + 5)), Vector((0, 0, -1)))
        if hit and ob is not None and ob.name.startswith("ball"):
            grid.append((x, y, loc.z))
heights = sorted(g[2] for g in grid)
fill_min = heights[0]; fill_med = heights[len(heights) // 2]; fill_max = heights[-1]
# emerge spot: towards the camera side (game +z = Blender -y), a bit off-centre, on a hollow between balls
cands = [g for g in grid if -1.4 < g[1] < -0.5 and abs(g[0]) < 1.0]
cands.sort(key=lambda g: (abs(g[2] - fill_med), abs(g[0])))
ex, ey, ez = cands[0]

# hidden safety floor under the visible top layer (gaps between balls never swallow the hero)
safety_y = fill_min - 0.25
for b in kept:   # buried balls: nobody sees them through the opaque bin, keep them cheap
    top = max(v.z for v in verts_world(b))
    if top < fill_min - 0.4:
        mw = b.matrix_world.copy(); me = bpy.data.meshes.new(b.name + "_lo")
        crumple(b["seed"], b["r"], 1).to_mesh(me); me.materials.append(PAPER)
        b.data = me; b.matrix_world = mw

# ───────────────── export ─────────────────
def export(name, obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(ASSETS, name + ".glb"), export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True, export_materials='EXPORT', export_animations=False)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    lo = [min(v.co[i] for v in ob.data.vertices) for i in range(3)]; hi = [max(v.co[i] for v in ob.data.vertices) for i in range(3)]
    return ob, tris, lo, hi

bin_final, bin_tris, blo, bhi = export("room_trash_bin", [bin_ob])
pap_final, pap_tris, plo, phi = export("room_trash_bin_papers", kept)
size = [bhi[0] - blo[0], bhi[2] - blo[2], bhi[1] - blo[1]]
info = {
    "_doc": "tools/blender/trash_bin.py. Game units, relative to the bin's bottom centre (game x, y up, z south).",
    "rim_y": round(H, 3), "rim_inner_y": round(RIM_Y, 3), "inner_r_top": round(inner_r(RIM_Y), 3), "inner_r_bottom": round(inner_r(0), 3),
    "outer_r_top": round(R_TOP + 0.16, 3), "wall_t": T,
    "pile_min_y": round(fill_min, 3), "pile_median_y": round(fill_med, 3), "pile_max_y": round(fill_max, 3),
    "safety_floor_y": round(safety_y, 3),
    "emerge": [round(ex, 3), round(ez, 3), round(-ey, 3)],
    "balls": len(kept), "worst_wall_poke": round(worst_wall, 3),
    "tris": {"bin": bin_tris, "papers": pap_tris}, "model_size": [round(v, 3) for v in size],
}
json.dump(info, open(os.path.join(ROOT, "data", "trash_bin.json"), "w"), indent=1)
print("BIN", json.dumps(info))

if RENDER:
    from hero_lib import studio
    studio(res=760, samples=48)
    # the studio is built for ~2-unit models: shrink the bin to fit it (render only; the GLBs are already written)
    K = 2.0 / H
    root = link(bpy.data.objects.new("ROOT", None))
    for o in (bin_final, pap_final): o.parent = root
    root.scale = (K, K, K)
    cam = link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))); sc.camera = cam
    shots = []
    for tag, loc, tgt, lens in (("out", (-6.5, -12.5, 9.0), (0, 0, 3.6), 42), ("in", (0.6, -3.2, 13.5), (0, -0.2, fill_med), 30)):
        loc = tuple(v * K for v in loc); tgt = tuple(v * K for v in tgt)
        cam.location = loc; cam.data.lens = lens
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        fp = "/tmp/trash_bin_%s.png" % tag; sc.render.filepath = fp
        bpy.ops.render.render(write_still=True); shots.append(fp)
    from PIL import Image
    ims = [Image.open(p).convert("RGB") for p in shots]
    board = Image.new("RGB", (sum(i.width for i in ims) + 30, ims[0].height + 20), (24, 26, 38))
    x = 10
    for i in ims: board.paste(i, (x, 10)); x += i.width + 10
    board.save(os.path.join(ART, "trash_bin.png")); print("RENDERED")
