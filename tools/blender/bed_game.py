"""«صُغير» — the bed as a mobile game asset, matching docs/art/ref_bed_night.png (Addendum 2 م٢-٢).
Run:  python tools/blender/bed_game.py [--render] [--fast]
Modelled at 1/20 scale in metres (so the cloth simulation behaves like real cloth), exported ×20 in game units:
x 3..28, z 1..52, mattress top y 12.5, headboard ≤ 25 (finials ≤ 28), footboard ≤ 18 (finials ≤ 21), clear 0..8 below.
One 1024 atlas of 16 tileable 256² regions: UV0 = tiling coords, UV2 = region origin (shader: UV2 + fract(UV0)·¼).
Writes assets/sughayyir/bed.glb, bed_atlas.png, lazzouq.glb, underbed_props.glb, room_wall.png, room_floor.png,
docs/art/bed_checks.json, data/bed_layout.json and (with --render) docs/art/bed_compare.png."""
import bpy, bmesh, sys, os, math, random, json
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from hero_lib import C, link, mod
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(HERE)); ASSETS = os.path.join(ROOT, "assets", "sughayyir"); ART = os.path.join(ROOT, "docs", "art"); DATA = os.path.join(ROOT, "data")
RENDER = "--render" in sys.argv; FAST = "--fast" in sys.argv
BED_CAM = ((-2.5, -2.25, 1.5), (0.0, 0.0, 0.5), 30); BED_EXPOSURE = -1.25
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
R = random.Random(8); S20 = 20.0

# ═══════════════════════ layout (metres, Blender Z-up, headboard at +Y) ═══════════════════════
HALF_W, HALF_L = 0.625, 1.275          # posts' outer box → game x 3..28, z 1..52
POST = 0.11; PX = HALF_W - POST / 2; PY = HALF_L - POST / 2
TOP = 0.625                            # mattress top → 12.5
CLEAR = 0.40                           # under-bed clearance → 8
HB_TOP, HB_FIN = 1.25, 1.40            # → 25 / 28
FB_TOP, FB_FIN = 0.90, 1.05            # → 18 / 21
IN_X = PX - POST / 2; IN_Y = PY - POST / 2
MAT_T = 0.16

# ═══════════════════════ atlas (4×4 tiles of 256²) ═══════════════════════
TILE = {"wood": 0, "wood_dark": 1, "quilt": 2, "border": 3, "ticking": 4, "knit": 5, "pillow": 6, "ruffle": 7, "gold": 8, "brass": 9,
        "print_star": 10, "yellow": 11, "line": 12, "yarn": 13, "goldpaper": 14, "felt": 15}
def tile_origin(name):
    i = TILE[name]; return ((i % 4) * 0.25, 1.0 - (i // 4 + 1) * 0.25)   # Blender UV origin (bottom-left)
def star_pts(cx, cy, r1, r2, rot=-math.pi / 2, n=5):
    return [(cx + math.cos(rot + k * math.pi / n) * (r1 if k % 2 == 0 else r2), cy + math.sin(rot + k * math.pi / n) * (r1 if k % 2 == 0 else r2)) for k in range(2 * n)]
def wrap_draw(fn, S=256):
    for ox in (-S, 0, S):
        for oy in (-S, 0, S): fn(ox, oy)
def make_atlas():
    A = Image.new("RGB", (1024, 1024)); rr = random.Random(3)
    def put(name, im):
        i = TILE[name]; A.paste(im, ((i % 4) * 256, (i // 4) * 256))
    S = 256
    def wood(c0, c1, c2, seed):
        im = Image.new("RGB", (S, S)); px = im.load(); r2 = random.Random(seed)
        ph = [r2.uniform(0, 6.28) for _ in range(4)]
        for y in range(S):
            for x in range(S):
                u, v = x / S, y / S
                g = u * 4 + 0.12 * math.sin(2 * math.pi * (v * 1) + ph[0]) + 0.05 * math.sin(2 * math.pi * (v * 3 + u) + ph[1])   # grain runs along v (the board's length)
                t = 0.5 + 0.5 * math.sin(2 * math.pi * g); t2 = 0.5 + 0.5 * math.sin(2 * math.pi * (g * 3.0 + 0.2 * math.sin(2 * math.pi * v * 2 + ph[2])))
                k = 0.55 * t + 0.25 * t2 + 0.2 * (0.5 + 0.5 * math.sin(2 * math.pi * (u * 1 + v * 2) + ph[3]))
                c = [int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3)]
                if t2 > 0.93: c = [int(a * 0.82 + b * 0.18) for a, b in zip(c, c2)]
                px[x, y] = tuple(c)
        return im.filter(ImageFilter.GaussianBlur(0.5))
    put("wood", wood((150, 76, 30), (206, 118, 56), (92, 42, 16), 1))
    put("wood_dark", wood((104, 52, 24), (140, 74, 36), (66, 32, 14), 2))
    q = Image.new("RGB", (S, S), (28, 48, 112)); d = ImageDraw.Draw(q)
    for _ in range(14):
        x, y, r = rr.uniform(0, S), rr.uniform(0, S), rr.uniform(4, 8)
        wrap_draw(lambda ox, oy: d.polygon(star_pts(x + ox, y + oy, r, r * 0.45), fill=(255, 206, 70)))
    for _ in range(3):   # ringed planets
        x, y, r = rr.uniform(0, S), rr.uniform(0, S), rr.uniform(6, 9); col = rr.choice([(240, 120, 90), (120, 200, 255), (250, 180, 80)])
        def pl(ox, oy): d.ellipse([x + ox - r, y + oy - r, x + ox + r, y + oy + r], fill=col); d.ellipse([x + ox - r * 1.9, y + oy - r * 0.45, x + ox + r * 1.9, y + oy + r * 0.45], outline=(255, 236, 190), width=2)
        wrap_draw(pl)
    for _ in range(4):   # little constellations: dots joined by thin lines
        pts = [(rr.uniform(0, S), rr.uniform(0, S))]
        for _k in range(3): pts.append((pts[-1][0] + rr.uniform(-30, 30), pts[-1][1] + rr.uniform(-30, 30)))
        def cl(ox, oy, pts=pts):
            d.line([(a + ox, b + oy) for a, b in pts], fill=(140, 180, 255), width=1)
            for a, b in pts: d.ellipse([a + ox - 2, b + oy - 2, a + ox + 2, b + oy + 2], fill=(255, 255, 255))
        wrap_draw(cl)
    for _ in range(60):
        x, y = rr.uniform(0, S), rr.uniform(0, S); wrap_draw(lambda ox, oy: d.point((x + ox, y + oy), fill=(200, 220, 255)))
    put("quilt", q)
    b = Image.new("RGB", (S, S), (244, 181, 58)); d = ImageDraw.Draw(b)
    for x in range(0, S, 16): d.line([(x, 0), (x + 8, 0)], fill=(255, 230, 160)); d.line([(x, S // 2), (x + 8, S // 2)], fill=(214, 140, 30), width=2)
    put("border", b)
    t = Image.new("RGB", (S, S), (246, 244, 236)); d = ImageDraw.Draw(t)
    for x in range(0, S, 32): d.rectangle([x, 0, x + 3, S], fill=(84, 122, 196)); d.rectangle([x + 10, 0, x + 11, S], fill=(150, 175, 220))
    put("ticking", t)
    k = Image.new("RGB", (S, S), (178, 58, 30)); d = ImageDraw.Draw(k); w, h = 16, 20
    for j in range(-1, S // h + 1):
        for i in range(-1, S // w + 1):
            x, y = i * w, j * h; sh = (i * 7 + j * 13) % 9
            for side in (-1, 1):
                d.polygon([(x + w / 2, y + h), (x + w / 2 + side * w * 0.5, y + h * 0.15), (x + w / 2 + side * w * 0.2, y), (x + w / 2, y + h * 0.75)], fill=(236 - sh, 98 - sh, 52))
                d.line([(x + w / 2 + side * w * 0.4, y + h * 0.2), (x + w / 2 + side * w * 0.1, y + h * 0.85)], fill=(255, 140, 90), width=2)
    put("knit", k.filter(ImageFilter.GaussianBlur(0.6)))
    p = Image.new("RGB", (S, S), (250, 248, 242)); d = ImageDraw.Draw(p)
    for y in range(0, S, 4): d.line([(0, y), (S, y)], fill=(240, 236, 228))
    put("pillow", p)
    r_ = Image.new("RGB", (S, S), (244, 150, 178)); d = ImageDraw.Draw(r_)
    for x in range(0, S, 32): d.rectangle([x, 0, x + 12, S], fill=(226, 118, 152))
    put("ruffle", r_.filter(ImageFilter.GaussianBlur(4)))
    def grad(c0, c1):
        im = Image.new("RGB", (S, S)); px = im.load()
        for y in range(S):
            for x in range(S):
                kk = 0.5 + 0.5 * math.sin((x + y) / S * 2 * math.pi); px[x, y] = tuple(int(c0[i] + (c1[i] - c0[i]) * kk) for i in range(3))
        return im
    put("gold", grad((236, 170, 40), (255, 222, 110))); put("brass", grad((180, 120, 40), (236, 186, 92)))
    put("print_star", Image.new("RGB", (S, S), (255, 214, 76))); put("yellow", Image.new("RGB", (S, S), (255, 200, 60)))
    put("line", Image.new("RGB", (S, S), (150, 230, 255)))
    y_ = Image.new("RGB", (S, S), (240, 112, 48)); d = ImageDraw.Draw(y_)
    for _ in range(500):
        x, y = rr.uniform(0, S), rr.uniform(0, S); d.line([(x, y), (x + rr.uniform(-6, 6), y + rr.uniform(-6, 6))], fill=rr.choice([(255, 150, 80), (200, 80, 30)]), width=1)
    put("yarn", y_)
    g = grad((250, 200, 60), (255, 236, 140)); d = ImageDraw.Draw(g)
    for yy in range(16, S, 24): d.line([(0, yy), (S, yy)], fill=(222, 170, 40), width=2)
    put("goldpaper", g); put("felt", Image.new("RGB", (S, S), (138, 34, 52)))
    path = os.path.join(ASSETS, "bed_atlas.png"); A.save(path); return path
ATLAS = make_atlas()

def room_textures():
    S = 512; w = Image.new("RGB", (S, S), (46, 127, 134)); d = ImageDraw.Draw(w); rr = random.Random(5)
    for j in range(0, S, 64):
        for i in range(0, S, 64):
            x = i + (32 if (j // 64) % 2 else 0) + rr.uniform(-4, 4); y = j + 32 + rr.uniform(-4, 4)
            d.polygon(star_pts(x % S, y, 7, 3, rr.uniform(0, 6)), fill=(252, 210, 80))
    w.save(os.path.join(ASSETS, "room_wall.png"))
    f = Image.new("RGB", (S, S)); px = f.load()
    for y in range(S):
        plank = y // 64; base = [(122, 62, 28), (140, 74, 34), (112, 56, 26), (132, 68, 30)][plank % 4]
        for x in range(S):
            g = 0.5 + 0.5 * math.sin((x / S * 3 + plank * 0.37 + 0.06 * math.sin(y / 9.0)) * 2 * math.pi * 2)
            c = [int(b * (0.86 + 0.22 * g)) for b in base]
            if y % 64 < 2 or (x + plank * 173) % 512 < 2: c = [int(v * 0.45) for v in c]
            px[x, y] = tuple(c)
    f.save(os.path.join(ASSETS, "room_floor.png"))
room_textures()

# ═══════════════════════ material (Blender preview of the Godot atlas shader) ═══════════════════════
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def atlas_mat():
    m = bpy.data.materials.new("bed_atlas"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    u0 = N(nt, "ShaderNodeUVMap", uv_map="UVMap"); u2 = N(nt, "ShaderNodeUVMap", uv_map="UV2")
    fr = N(nt, "ShaderNodeVectorMath", operation='FRACTION'); L(u0.outputs[0], fr.inputs[0])
    sc_ = N(nt, "ShaderNodeVectorMath", operation='MULTIPLY_ADD'); L(fr.outputs[0], sc_.inputs[0]); sc_.inputs[1].default_value = (0.25 - 2 / 1024, 0.25 - 2 / 1024, 0)
    L(u2.outputs[0], sc_.inputs[2])
    off = N(nt, "ShaderNodeVectorMath", operation='ADD'); L(sc_.outputs[0], off.inputs[0]); off.inputs[1].default_value = (1 / 1024, 1 / 1024, 0)
    t = N(nt, "ShaderNodeTexImage"); t.image = bpy.data.images.load(ATLAS); t.interpolation = 'Closest' if False else 'Linear'; L(off.outputs[0], t.inputs[0])
    L(t.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.55; b.inputs["Coat Weight"].default_value = 0.25; b.inputs["Coat Roughness"].default_value = 0.25
    b.inputs["Sheen Weight"].default_value = 0.25
    return m
MAT = atlas_mat()

# ═══════════════════════ geometry helpers (all real meshes, UV0 + UV2 written per face) ═══════════════════════
def set_uv(ob, region, tile_m, mode="box", grain="Z", fixed=None):
    me = ob.data
    if "UVMap" not in me.uv_layers: me.uv_layers.new(name="UVMap")
    if "UV2" not in me.uv_layers: me.uv_layers.new(name="UV2")
    l0, l2 = me.uv_layers["UVMap"], me.uv_layers["UV2"]; org = tile_origin(region)
    ax = {"X": 0, "Y": 1, "Z": 2}[grain]
    for poly in me.polygons:
        n = poly.normal; a = max(range(3), key=lambda i: abs(n[i]))
        others = [i for i in range(3) if i != a]
        if ax in others: uax = ax; vax = [i for i in others if i != ax][0]
        else: uax, vax = others
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if mode == "box": l0.data[li].uv = (co[vax] / tile_m, co[uax] / tile_m)
            elif mode == "fixed": l0.data[li].uv = fixed
            l2.data[li].uv = org
def mk(name, bm, region, tile_m=0.25, mode="box", grain="Z", smooth=True, angle=40, fixed=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(MAT)
    ob = link(bpy.data.objects.new(name, me))
    for p in me.polygons: p.use_smooth = smooth
    if smooth: me.set_sharp_from_angle(angle=math.radians(angle))
    set_uv(ob, region, tile_m, mode, grain, fixed); return ob
def box(name, size, center, region, bevel=0.006, grain="Z", segs=1, tile_m=0.25):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0] + center[0], v.co.y * size[1] + center[1], v.co.z * size[2] + center[2]))
    ob = mk(name, bm, region, tile_m, grain=grain, angle=30)
    if bevel: mod(ob, 'BEVEL', width=min(bevel, min(size) * 0.45), segments=segs, limit_method='ANGLE')
    return ob
def lathe(name, prof, region, segs=12, center=(0, 0, 0), radial=None, tile_m=0.25, cap=True):
    bm = bmesh.new(); rings = []
    for (r, z) in prof:
        ring = []
        for j in range(segs):
            t = 2 * math.pi * j / segs; k = radial(j / segs, z) if radial else 1.0
            ring.append(bm.verts.new((center[0] + math.cos(t) * r * k, center[1] + math.sin(t) * r * k, center[2] + z)))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for j in range(segs): bm.faces.new((a[j], a[(j + 1) % segs], b[(j + 1) % segs], b[j]))
    if cap:
        if prof[0][0] > 1e-5: bm.faces.new(list(reversed(rings[0])))
        if prof[-1][0] > 1e-5: bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mk(name, bm, region, tile_m, grain="Z", angle=50); return ob
def prism(name, pts2, y0, depth, region, bevel=0.003, z_off=0.0, x_off=0.0):
    """Extrude a polygon drawn in the headboard plane (x, z) towards −Y (raised relief)."""
    bm = bmesh.new(); f = [bm.verts.new((x + x_off, y0, z + z_off)) for x, z in pts2]; bk = [bm.verts.new((x + x_off, y0 - depth, z + z_off)) for x, z in pts2]
    bm.faces.new(list(reversed(f))); bm.faces.new(bk)
    n = len(pts2)
    for i in range(n): bm.faces.new((f[i], f[(i + 1) % n], bk[(i + 1) % n], bk[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mk(name, bm, region, 0.1, angle=30)
    if bevel: mod(ob, 'BEVEL', width=bevel, segments=1, limit_method='ANGLE')
    return ob

def box_into(bm, size, center):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r["verts"]: v.co = Vector((v.co.x * size[0] + center[0], v.co.y * size[1] + center[1], v.co.z * size[2] + center[2]))

# ═══════════════════════ frame ═══════════════════════
frame = []
def post(x, y, h, fin_top):
    o = box("post", (POST, POST, h), (x, y, h / 2), "wood", 0.008, "Z", 2); frame.append(o)
    hf = fin_top - h   # turned collar + onion finial («بصلة»)
    frame.append(lathe("collar", [(0.0, 0), (0.07, 0), (0.072, 0.012), (0.058, 0.022), (0.05, 0.03)], "wood", 12, (x, y, h)))
    fin = [(0.05, 0.03), (0.034, 0.045), (0.05, 0.065), (0.068, 0.09), (0.064, 0.11), (0.042, 0.128), (0.02, hf - 0.012), (0.012, hf - 0.005), (0.0, hf)]
    frame.append(lathe("finial", fin, "wood", 12, (x, y, h)))
    for zz in (0.18, h - 0.14):   # brass bolt covers on the outer faces
        for nx, ny in ((math.copysign(1, x), 0), (0, math.copysign(1, y))):
            c = (x + nx * POST / 2, y + ny * POST / 2, zz)
            b = lathe("bolt", [(0, 0), (0.014, 0), (0.013, 0.004), (0.007, 0.008), (0, 0.009)], "brass", 8, (0, 0, 0))
            b.data.transform(Matrix.Translation(c) @ (Vector((nx, ny, 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4())); frame.append(b)
for sx in (-1, 1):
    post(sx * PX, PY, HB_TOP, HB_FIN); post(sx * PX, -PY, FB_TOP, FB_FIN)
# headboard: two top rails, lower rail, vertical planks with grooves (as in the photo)
for z0, z1 in ((1.105, 1.16), (1.19, 1.25)):
    frame.append(box("hb_rail", (2 * IN_X + 0.02, 0.07, z1 - z0), (0, PY, (z0 + z1) / 2), "wood", 0.008, "X", 2))
frame.append(box("hb_low", (2 * IN_X + 0.02, 0.07, 0.075), (0, PY, 0.66), "wood", 0.008, "X", 2))
PZ0, PZ1 = 0.6975, 1.105; NPL = 7; PLW = 2 * IN_X / NPL
MOON_C = (0.0, 0.905); MOON_R = 0.105
DR_W, DR_H, DR_D = 0.116, 0.046, 0.09; DR_Z = 0.772; DR_FRONT = PY - 0.015       # secret drawer, under the moon, middle plank
for i in range(NPL):
    x0 = -IN_X + i * PLW + 0.002; x1 = x0 + PLW - 0.004; cx = (x0 + x1) / 2
    if i == NPL // 2:   # middle plank: cut around the drawer opening
        zlo, zhi = DR_Z - DR_H / 2 - 0.002, DR_Z + DR_H / 2 + 0.002
        frame.append(box("plank", (x1 - x0, 0.03, zlo - PZ0), (cx, PY, (PZ0 + zlo) / 2), "wood", 0.003, "Z"))
        frame.append(box("plank", (x1 - x0, 0.03, PZ1 - zhi), (cx, PY, (zhi + PZ1) / 2), "wood", 0.003, "Z"))
        sw = ((x1 - x0) - DR_W - 0.004) / 2
        for sgn in (-1, 1): frame.append(box("plank", (sw, 0.03, zhi - zlo), (cx + sgn * (DR_W / 2 + 0.002 + sw / 2), PY, DR_Z), "wood", 0.0, "Z"))
    else:
        frame.append(box("plank", (x1 - x0, 0.03, PZ1 - PZ0), (cx, PY, (PZ0 + PZ1) / 2), "wood", 0.003, "Z"))
# footboard: two rails + 8 turned spindles
for z0, z1 in ((0.52, 0.58), (0.84, 0.90)):
    frame.append(box("fb_rail", (2 * IN_X + 0.02, 0.06, z1 - z0), (0, -PY, (z0 + z1) / 2), "wood", 0.008, "X", 2))
for i in range(8):
    x = -IN_X + 2 * IN_X * (i + 1) / 9
    frame.append(lathe("spindle", [(0.02, 0.58), (0.026, 0.595), (0.016, 0.615), (0.019, 0.66), (0.027, 0.71), (0.019, 0.77), (0.015, 0.8), (0.026, 0.825), (0.02, 0.84)], "wood", 8, (x, -PY, 0)))
# side rails, slat cleats, slats
RAIL_IN = IN_X - 0.045
for sx in (-1, 1):
    frame.append(box("side", (0.045, 2 * IN_Y + 0.02, 0.12), (sx * (IN_X - 0.0225), 0, CLEAR + 0.06), "wood", 0.008, "Y", 2))
    frame.append(box("cleat", (0.02, 2 * IN_Y - 0.04, 0.02), (sx * (RAIL_IN - 0.01), 0, 0.439), "wood_dark", 0.0, "Y"))
SLAT_TOP = TOP - MAT_T
for i in range(9):
    frame.append(box("slat", (2 * RAIL_IN - 0.006, 0.08, 0.016), (0, -IN_Y + 0.12 + i * (2 * IN_Y - 0.24) / 8, SLAT_TOP - 0.008), "wood_dark", 0.003, "X"))
# carved relief on the panel front: crescent moon (separate: it rotates) + six gold stars of distinct sizes
RELIEF_Y = PY - 0.015 - 0.0004
cres = []
for a in [i * 2 * math.pi / 40 for i in range(40)]:
    p = (math.cos(a) * MOON_R, math.sin(a) * MOON_R)
    if (p[0] - 0.045) ** 2 + (p[1] - 0.03) ** 2 > (MOON_R * 0.84) ** 2: cres.append(p)
inner = []
for a in [i * 2 * math.pi / 40 for i in range(40)][::-1]:
    p = (0.045 + math.cos(a) * MOON_R * 0.84, 0.03 + math.sin(a) * MOON_R * 0.84)
    if p[0] ** 2 + p[1] ** 2 < MOON_R ** 2: inner.append(p)
moon = prism("Moon", cres + inner, 0.0, 0.016, "gold", 0.003); moon.location = (MOON_C[0], RELIEF_Y, MOON_C[1])
STARS = [(0.22, 1.0, 0.052), (-0.24, 1.01, 0.044), (0.33, 0.83, 0.037), (-0.31, 0.79, 0.031), (-0.12, 1.06, 0.025), (0.16, 0.76, 0.02)]
for i, (sx_, sz_, r_) in enumerate(STARS):
    frame.append(prism(f"Star_{i + 1}", star_pts(sx_, sz_, r_, r_ * 0.45, rot=math.pi / 2), RELIEF_Y, 0.012, "gold", 0.002))
# drawer: open-top tray whose front is flush with the plank (invisible until it slides out), golden paper inside
bm = bmesh.new(); t = 0.005; cy = DR_FRONT + DR_D / 2
box_into(bm, (DR_W, DR_D, t), (0, cy, DR_Z - DR_H / 2 + t / 2))
box_into(bm, (DR_W, 0.008, DR_H), (0, DR_FRONT + 0.004, DR_Z)); box_into(bm, (DR_W, t, DR_H), (0, DR_FRONT + DR_D - t / 2, DR_Z))
for sg in (-1, 1): box_into(bm, (t, DR_D - 0.013, DR_H), (sg * (DR_W / 2 - t / 2), cy + 0.0015, DR_Z))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
drawer = mk("Drawer", bm, "wood", 0.1, grain="X", angle=30)
bm = bmesh.new(); gx, gy = 7, 6
g_ = [[bm.verts.new(((i / gx - 0.5) * 0.07, cy + (j / gy - 0.5) * 0.05, DR_Z - DR_H / 2 + t + 0.0015 + 0.003 * abs(noise.noise(Vector((i * 0.7, j * 0.7, 1.0)))))) for i in range(gx + 1)] for j in range(gy + 1)]
for j in range(gy):
    for i in range(gx): bm.faces.new((g_[j][i], g_[j][i + 1], g_[j + 1][i + 1], g_[j + 1][i]))
gp = mk("GoldenPaper", bm, "goldpaper", 0.05, smooth=False)
for p_ in gp.data.polygons: p_.use_smooth = False

# ═══════════════════════ mattress, pillow, لزّوق ═══════════════════════
MW_ = 2 * (RAIL_IN - 0.002); ML_ = 2 * IN_Y - 0.012
mat_ob = box("Mattress", (MW_, ML_, MAT_T), (0, 0, TOP - MAT_T / 2), "ticking", 0.03, "Y", 3, tile_m=0.3)
def pillow_mesh(sx, sy, h, res=18, dent=0.018):
    bm = bmesh.new(); grids = []
    for side in (1, -1):
        g = []
        for j in range(res + 1):
            row = []
            for i in range(res + 1):
                u = -1 + 2 * i / res; v = -1 + 2 * j / res
                f = max(0.0, (1 - abs(u) ** 2.6) * (1 - abs(v) ** 2.6)) ** 0.4
                z = side * (h / 2) * f
                if side > 0: z -= dent * math.exp(-(u * u + v * v) / 0.25)      # soft dip in the middle
                z += 0.004 * noise.noise(Vector((u * 3, v * 3, side * 2.0))) * (1 - f)
                row.append(bm.verts.new((u * sx / 2 * (1 + 0.05 * f), v * sy / 2 * (1 + 0.05 * f), z)))
            g.append(row)
        grids.append(g)
    for s_, g in enumerate(grids):
        for j in range(res):
            for i in range(res):
                q = (g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]); bm.faces.new(q if s_ == 0 else tuple(reversed(q)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm
PIL_C = Vector((0, IN_Y - 0.25, 0)); PIL_SX, PIL_SY, PIL_H = 0.78, 0.40, 0.13
bm = pillow_mesh(PIL_SX, PIL_SY, PIL_H)
low = min(v.co.z for v in bm.verts)
for v in bm.verts: v.co.z = max(v.co.z, low * 0.72)     # bottom pressed flat on the mattress: a real contact patch
low = min(v.co.z for v in bm.verts)
for v in bm.verts: v.co += Vector((PIL_C.x, PIL_C.y, TOP + 0.0005 - low))
seam_z = TOP + 0.0005 - low
pil = mk("Pillow", bm, "pillow", 0.25, grain="X", angle=70)
bm = bmesh.new(); n = 96; ring_in, ring_out = [], []
for k in range(n):
    t_ = k / n * 4
    if t_ < 1: u, v = -1 + 2 * t_, -1
    elif t_ < 2: u, v = 1, -1 + 2 * (t_ - 1)
    elif t_ < 3: u, v = 1 - 2 * (t_ - 2), 1
    else: u, v = -1, 1 - 2 * (t_ - 3)
    p = Vector((PIL_C.x + u * PIL_SX / 2, PIL_C.y + v * PIL_SY / 2, seam_z)); out = Vector((u, v * 1.6, 0)).normalized()
    ring_in.append(bm.verts.new(p)); ring_out.append(bm.verts.new(p + out * 0.045 + Vector((0, 0, 0.012 * math.sin(k * 1.7) + 0.004))))
for k in range(n): bm.faces.new((ring_in[k], ring_in[(k + 1) % n], ring_out[(k + 1) % n], ring_out[k]))
ruffle = mk("Ruffle", bm, "ruffle", 0.05, grain="X", angle=80)
ruffle.data.polygons.foreach_set("use_smooth", [True] * len(ruffle.data.polygons))
# لزّوق (own translucent material), squashed onto the pillow's curve
jelly = bpy.data.materials.new("lazzouq_jelly"); jelly.use_nodes = True; jb = jelly.node_tree.nodes["Principled BSDF"]
jb.inputs["Base Color"].default_value = C("#2fd6c3"); jb.inputs["Roughness"].default_value = 0.12; jb.inputs["Alpha"].default_value = 0.82
jb.inputs["Coat Weight"].default_value = 0.6; jb.inputs["Subsurface Weight"].default_value = 0.3
try: jelly.surface_render_method = 'BLENDED'
except Exception: pass
def simple_mat(name, col, rough, coat=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = col
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    if emit: b.inputs["Emission Color"].default_value = col; b.inputs["Emission Strength"].default_value = emit
    return m
def rev_mesh(name, prof, segs, mat, sy=1.0):
    bm = bmesh.new(); rings = []
    for (r, z) in prof: rings.append([bm.verts.new((math.cos(2 * math.pi * j / segs) * r, math.sin(2 * math.pi * j / segs) * r * sy, z)) for j in range(segs)])
    for a, b in zip(rings[:-1], rings[1:]):
        for j in range(segs): bm.faces.new((a[j], a[(j + 1) % segs], b[(j + 1) % segs], b[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return link(bpy.data.objects.new(name, me))
laz = rev_mesh("Lazzouq", [(0.0, 0.0), (0.05, 0.0), (0.06, 0.006), (0.064, 0.018), (0.06, 0.034), (0.05, 0.05), (0.034, 0.064), (0.016, 0.073), (0.0, 0.076)], 24, jelly)
eye_m = simple_mat("lazzouq_eye", C("#0b0d1a"), 0.08, 1.0); glint_m = simple_mat("lazzouq_glint", (1, 1, 1, 1), 0.1, emit=2.0)
for sx in (-1, 1):
    for nm, prof2, mt, cz, cy_, cx in (("eye", [(0, 0), (0.016, 0), (0.015, 0.004), (0.008, 0.007), (0, 0.0075)], eye_m, 0.04, -0.0575, 0.022),
                                       ("glint", [(0, 0), (0.0055, 0), (0, 0.0025)], glint_m, 0.047, -0.0635, 0.017)):
        o = rev_mesh(f"Lazzouq_{nm}", prof2, 12, mt, 1.3); o.parent = laz; o.location = (sx * cx, cy_, cz); o.rotation_euler = (math.pi / 2 + 0.25, 0, 0)
ptree = BVHTree.FromObject(pil, bpy.context.evaluated_depsgraph_get())
LZ = Vector((0.2, PIL_C.y - 0.02, 0))
def pil_h(x, y):
    loc, nrm, i, dd = ptree.ray_cast(Vector((x, y, 2.0)), Vector((0, 0, -1))); return loc.z if loc else None
base = pil_h(LZ.x, LZ.y)
for v in laz.data.vertices:      # the jelly sags onto the pillow: bottom ring follows the pillow surface
    if v.co.z < 0.03:
        w_ = Matrix.Rotation(-0.6, 3, 'Z') @ Vector((v.co.x, v.co.y, 0)); hz = pil_h(LZ.x + w_.x, LZ.y + w_.y)
        if hz is not None: v.co.z += (hz - base + 0.0008) * (1 - v.co.z / 0.03)
laz.location = (LZ.x, LZ.y, base); laz.rotation_euler = (0, 0, -0.6)

# ═══════════════════════ cloth: quilt (navy print, yellow border) + knit throw ═══════════════════════
def T_(o):
    bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); mw = o.matrix_world
    t2 = BVHTree.FromPolygons([tuple(mw @ v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear(); return t2
def cloth_grid(name, sx, sy, nx, ny, center, z, regions, tile_m, border=0.0, jitter=0.0):
    bm = bmesh.new(); uv0 = bm.loops.layers.uv.new("UVMap"); uv2 = bm.loops.layers.uv.new("UV2"); g = []
    for j in range(ny + 1):
        g.append([bm.verts.new((center[0] - sx / 2 + sx * i / nx, center[1] - sy / 2 + sy * j / ny, z + jitter * noise.noise(Vector((i * 0.2, j * 0.2, 3.0))))) for i in range(nx + 1)])
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
            xm, ym = sx * (i + 0.5) / nx, sy * (j + 0.5) / ny
            edge = min(xm, sx - xm, ym, sy - ym) < border
            org = tile_origin(regions[1] if edge else regions[0])
            for l, (a, c) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                l[uv0].uv = (sx * (i + a) / nx / tile_m, sy * (j + c) / ny / tile_m); l[uv2].uv = org
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(MAT)
    for p in me.polygons: p.use_smooth = True
    return link(bpy.data.objects.new(name, me))
colliders = [mat_ob, pil] + [o for o in frame if o.name.startswith(("post", "side", "fb_rail", "hb_low", "spindle", "finial", "collar", "plank"))]
for o in colliders:
    o.modifiers.new("collision", 'COLLISION'); o.collision.thickness_outer = 0.004; o.collision.cloth_friction = 6
def simulate(ob, frames, mass, bend, grow=0.0, quality=7, pins=None):
    if pins:
        vg = ob.vertex_groups.new(name="pin"); vg.add(pins, 1.0, 'REPLACE')
    cm = ob.modifiers.new("cloth", 'CLOTH'); s = cm.settings
    s.quality = quality; s.mass = mass; s.tension_stiffness = 15; s.compression_stiffness = 15; s.bending_stiffness = bend; s.shear_stiffness = 8; s.air_damping = 2.0
    if pins: s.vertex_group_mass = "pin"
    if grow: s.shrink_min = -grow
    cm.collision_settings.distance_min = 0.005; cm.collision_settings.use_self_collision = False
    cm.point_cache.frame_start = 1; cm.point_cache.frame_end = frames
    sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); ob.data = me; sc.frame_set(1)
    for vg in list(ob.vertex_groups): ob.vertex_groups.remove(vg)
    for p in me.polygons: p.use_smooth = True
QX0, QX1 = -IN_X - 0.30, RAIL_IN + 0.03; QY0, QY1 = -IN_Y + 0.012, IN_Y - 0.47
quilt = cloth_grid("Quilt", QX1 - QX0, QY1 - QY0, 30, 38, ((QX0 + QX1) / 2, (QY0 + QY1) / 2), TOP + 0.05, ("quilt", "border"), 0.25, border=0.07, jitter=0.02)
def pin_top(ob, surf_z, margin, lift=0.006):
    """vertices lying over the mattress top are pinned flat on it (a quilt does not slide off a real bed): only the overhang drapes."""
    pins = []
    for v in ob.data.vertices:
        if -RAIL_IN + margin < v.co.x < RAIL_IN - 0.04:
            z = surf_z(v.co.x, v.co.y)
            if z is not None: v.co.z = z + lift + 0.004 * abs(noise.noise(Vector((v.co.x * 9, v.co.y * 9, 4.0)))); pins.append(v.index)
    return pins
mtree = BVHTree.FromObject(mat_ob, bpy.context.evaluated_depsgraph_get())
def mat_z(x, y):
    if abs(y - PIL_C.y) < PIL_SY / 2 + 0.06: return None
    loc, nrm, i, d = mtree.ray_cast(Vector((x, y, 2.0)), Vector((0, 0, -1))); return loc.z if loc else None
simulate(quilt, 60 if FAST else 90, 0.3, 0.4, grow=0.02, pins=pin_top(quilt, mat_z, 0.04)); print("QUILT SIM", min(v.co.z for v in quilt.data.vertices), flush=True)
def resolve(cloth, solids, push=0.003, iters=12):
    """nudge cloth vertices of any intersecting triangle outwards from the nearest solid surface until nothing intersects."""
    for it in range(iters):
        tc = T_(cloth); bad = set()
        for so in solids:
            ts = T_(so)
            for fi, _ in tc.overlap(ts): bad.update(cloth.data.polygons[fi].vertices)
        if not bad: return it
        tss = [T_(so) for so in solids]
        for vi in bad:
            v = cloth.data.vertices[vi]; best = None
            for ts in tss:
                loc, nrm, i, d = ts.find_nearest(v.co)
                if loc is not None and (best is None or d < best[0]): best = (d, loc, nrm)
            if best: v.co = best[1] + best[2] * (push * (it + 1))
        cloth.data.update()
    return iters
print("RESOLVE quilt", resolve(quilt, [mat_ob, pil]), flush=True)
quilt.modifiers.new("collision", 'COLLISION'); quilt.collision.thickness_outer = 0.012
TX0, TX1 = -IN_X - 0.47, RAIL_IN + 0.06; TY0, TY1 = -IN_Y + 0.03, -0.52
throw = cloth_grid("Throw", TX1 - TX0, TY1 - TY0, 34, 12, ((TX0 + TX1) / 2, (TY0 + TY1) / 2), TOP + 0.09, ("knit", "knit"), 0.1, jitter=0.01)
qtree0 = BVHTree.FromObject(quilt, bpy.context.evaluated_depsgraph_get())
def quilt_z(x, y):
    loc, nrm, i, d = qtree0.ray_cast(Vector((x, y, 2.0)), Vector((0, 0, -1))); return loc.z if loc else None
simulate(throw, 60 if FAST else 90, 0.45, 1.2, grow=0.02, pins=pin_top(throw, quilt_z, 0.06, 0.011)); print("THROW SIM", min(v.co.z for v in throw.data.vertices), flush=True)
quilt.modifiers.clear()
print("RESOLVE throw", resolve(throw, [mat_ob, quilt]), flush=True)
for o in colliders: o.modifiers.remove(o.modifiers["collision"])
# pom-poms hang under the two corners of the draped side (hang points for the climb)
pompoms = []; tv = throw.data.vertices; nx_, ny_ = 34, 12
for idx in (0, ny_ * (nx_ + 1)):
    c = tv[idx].co.copy()
    pp = lathe(f"Pompom_{len(pompoms) + 1}", [(0.0, -0.038), (0.024, -0.033), (0.037, -0.016), (0.04, 0.0), (0.037, 0.016), (0.024, 0.033), (0.0, 0.038)], "yarn", 12,
               (c.x, c.y, c.z - 0.041), radial=lambda t, z: 1.0 + 0.12 * noise.noise(Vector((t * 9, z * 80, 1.0))), tile_m=0.05)
    tw = [T_(o) for o in frame if o.name.startswith(("post", "side", "fb_rail", "spindle", "collar"))] + [T_(quilt)]
    for it in range(60):
        tp = T_(pp)
        if not any(tp.overlap(t2) for t2 in tw): break
        pp.location.x -= 0.003; pp.location.z -= 0.0015; bpy.context.view_layer.update()
    pompoms.append(pp)

# ═══════════════════════ quilt puzzle stars (printed; glow when stepped on) + constellation lines ═══════════════════════
qtree = BVHTree.FromObject(quilt, bpy.context.evaluated_depsgraph_get())
def on_quilt(x, y, lift=0.0022):
    loc, nrm, k, dd = qtree.ray_cast(Vector((x, y, 2.0)), Vector((0, 0, -1)))
    return Vector((x, y, (loc.z if loc else TOP) + lift))
Q_C = Vector((0.02, 0.10, 0)); qpos = []
bm = bmesh.new(); col = bm.verts.layers.float_color.new("Col")
for i, (sx_, sz_, r_) in enumerate(STARS):
    # same arrangement as the carved stars: headboard x → quilt x, carving height → towards the headboard (+Y)
    c = Q_C + Vector(((sx_ - MOON_C[0]) * 1.15, (sz_ - MOON_C[1]) * 1.15 * 1.5, 0)); rr_ = 0.05 + r_ * 0.55
    ring = [bm.verts.new(on_quilt(x, y)) for x, y in star_pts(c.x, c.y, rr_, rr_ * 0.45)]; cv = bm.verts.new(on_quilt(c.x, c.y))
    for v in ring + [cv]: v[col] = ((i + 1) / 8.0, 0.0, 0.0, 1.0)
    for k in range(10): bm.faces.new((cv, ring[k], ring[(k + 1) % 10]))
    qpos.append(on_quilt(c.x, c.y))
qstars = mk("QuiltStars", bm, "print_star", 0.1, mode="fixed", fixed=(0.5, 0.5), smooth=False)
bm = bmesh.new(); col = bm.verts.layers.float_color.new("Col")
for i, (a, b) in enumerate(zip(qpos[:-1], qpos[1:])):
    d = (b - a); side = d.cross(Vector((0, 0, 1))).normalized() * 0.005; prev = None
    for k in range(13):
        p = a.lerp(b, k / 12); q = on_quilt(p.x, p.y, 0.0016)
        pair = (bm.verts.new(q + side), bm.verts.new(q - side))
        for v in pair: v[col] = ((i + 2) / 8.0, 0.0, 0.0, 1.0)     # segment i lights up when star i+2 is stepped
        if prev: bm.faces.new((prev[0], pair[0], pair[1], prev[1]))
        prev = pair
lines = mk("ConstellationLines", bm, "line", 0.1, mode="fixed", fixed=(0.5, 0.5), smooth=False)

# ═══════════════════════ checks (metres here; reported in game units ×20) ═══════════════════════
dg = bpy.context.evaluated_depsgraph_get()
def world_tree(o):
    e = o.evaluated_get(dg); me = e.to_mesh(); mw = o.matrix_world
    t_ = BVHTree.FromPolygons([tuple(mw @ v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear(); return t_
TR = {}
def T(o):
    if o.name not in TR: TR[o.name] = world_tree(o)
    return TR[o.name]
def ov(a, b): return len(T(a).overlap(T(b)))
def tris(o):
    e = o.evaluated_get(dg); me = e.to_mesh(); n_ = sum(len(p.vertices) - 2 for p in me.polygons); e.to_mesh_clear(); return n_
wood = list(frame)
checks = {}
checks["quilt_x_mattress"] = ov(quilt, mat_ob); checks["quilt_x_wood"] = sum(ov(quilt, o) for o in wood); checks["quilt_x_pillow"] = ov(quilt, pil)
checks["throw_x_wood"] = sum(ov(throw, o) for o in wood); checks["throw_x_mattress"] = ov(throw, mat_ob); checks["throw_x_quilt"] = ov(throw, quilt)
checks["pompoms_x_each_other"] = sum(ov(a, b) for i, a in enumerate(pompoms) for b in pompoms[i + 1:])
checks["pompoms_x_wood"] = sum(ov(p, o) for p in pompoms for o in wood); checks["pompoms_x_quilt"] = sum(ov(p, quilt) for p in pompoms)
checks["pillow_x_mattress"] = ov(pil, mat_ob)
pv = [pil.matrix_world @ v.co for v in pil.data.vertices]; checks["pillow_contact_gap_game"] = round((min(v.z for v in pv) - TOP) * S20, 4)
checks["lazzouq_x_pillow"] = ov(laz, pil)
gaps = []
for v in laz.data.vertices:
    w = laz.matrix_world @ v.co
    if v.co.z < 0.003:
        hz = pil_h(w.x, w.y)
        if hz is not None: gaps.append(w.z - hz)
checks["lazzouq_contact_gap_game"] = round(min(gaps) * S20, 4) if gaps else None
checks["mattress_on_slats_gap_game"] = round(((TOP - MAT_T) - SLAT_TOP) * S20, 4)
checks["moon_x_panel"] = sum(ov(moon, o) for o in frame if o.name.startswith("plank"))
checks["drawer_x_frame"] = sum(ov(drawer, o) for o in frame)
checks["goldenpaper_x_drawer"] = ov(gp, drawer)
bed_obs = frame + [moon, drawer, gp, mat_ob, pil, ruffle, quilt, throw, lines, qstars] + pompoms
checks["bed_tris_LOD0"] = sum(tris(o) for o in bed_obs)
checks["under_bed_clear_game"] = round(min(min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in [mat_ob] + [o for o in frame if o.name.startswith(("side", "slat", "cleat"))]) * S20, 3)
checks["PASS"] = (all(checks[k] == 0 for k in checks if "_x_" in k) and checks["bed_tris_LOD0"] < 15000 and 0 <= checks["pillow_contact_gap_game"] <= 0.02
                  and checks["lazzouq_contact_gap_game"] is not None and 0 <= checks["lazzouq_contact_gap_game"] <= 0.05 and checks["under_bed_clear_game"] >= 8.0)
json.dump(checks, open(os.path.join(ART, "bed_checks.json"), "w"), indent=1); print("CHECKS", json.dumps(checks), flush=True)

# ═══════════════════════ comparison render (exact photo angle, unmirrored) ═══════════════════════
if RENDER:
    exec(open(os.path.join(HERE, "bed_compare_env.py")).read())

# ═══════════════════════ merge → mirror in x (draped side faces the room, decision 21) → ×20 → export ═══════════════════════
def merge(name, obs, origin=(0, 0, 0)):
    dg_ = bpy.context.evaluated_depsgraph_get(); news = []
    for o in obs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg_), preserve_all_data_layers=True, depsgraph=dg_)
        me.transform(o.matrix_world); me.transform(Matrix.Translation(-Vector(origin)))
        news.append(link(bpy.data.objects.new(o.name + "_m", me)))
    if len(news) > 1:
        with bpy.context.temp_override(active_object=news[0], selected_editable_objects=news, selected_objects=news, object=news[0]):
            bpy.ops.object.join()
    ob = news[0]; ob.name = name; ob.data.name = name
    ob.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); ob.data.flip_normals()      # mirror x
    ob.location = (-origin[0] * S20, origin[1] * S20, origin[2] * S20); ob.scale = (S20, S20, S20)
    return ob
OUT = {
    "Frame": merge("Frame", frame),
    "Moon": merge("Moon", [moon], tuple(moon.location)),
    "Drawer": merge("Drawer", [drawer, gp], (0, DR_FRONT, DR_Z)),
    "Mattress": merge("Mattress", [mat_ob]), "Pillow": merge("Pillow", [pil, ruffle]),
    "Quilt": merge("Quilt", [quilt]), "Throw": merge("Throw", [throw] + pompoms),
    "QuiltStars": merge("QuiltStars", [qstars]), "ConstellationLines": merge("ConstellationLines", [lines]),
}
LZ_OUT = merge("Lazzouq", [laz] + list(laz.children), tuple(laz.location))
def export(path, objs, vcol=False):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    kw = dict(filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_texcoords=True,
              export_normals=True, export_materials='EXPORT', export_animations=False)
    try: bpy.ops.export_scene.gltf(export_vertex_color=('ACTIVE' if vcol else 'NONE'), **kw)
    except TypeError: bpy.ops.export_scene.gltf(**kw)
export(os.path.join(ASSETS, "bed.glb"), list(OUT.values()), vcol=True)
export(os.path.join(ASSETS, "lazzouq.glb"), [LZ_OUT])
def g(v):   # Blender metres (unmirrored) → Godot bed-local game units (mirrored x, y-up, z = −y)
    return [round(-v[0] * S20, 3), round(v[2] * S20, 3), round(-v[1] * S20, 3)]
layout = {"_doc": "Bed-local Godot coords (game units, Y-up). Place bed.glb at bed_origin. Mirrored in x (draped side → +x, east).",
          "bed_origin": [15.5, 0.0, 26.5], "mattress_top": TOP * S20, "mattress_half": [MW_ / 2 * S20, ML_ / 2 * S20],
          "carved_star_sizes": [round(r * S20, 3) for (x, z, r) in STARS],
          "quilt_stars": [g(p) for p in qpos], "quilt_star_radius": [round((0.05 + r * 0.55) * S20, 3) for (x, z, r) in STARS],
          "pompoms": [g(p.matrix_world.translation if False else Vector(p.data.vertices[0].co) * 0 + Vector(tuple(sum((v.co for v in p.data.vertices), Vector()) / len(p.data.vertices)))) for p in pompoms],
          "moon_center": g(moon.location), "drawer_closed": g((0, DR_FRONT, DR_Z)), "drawer_open_dz": 1.6,
          "drawer_floor_y": round((DR_Z - DR_H / 2 + 0.005) * S20, 3),
          "throw_hang_x": round(-TX0 * S20, 3), "quilt_hang_x": round(-QX0 * S20, 3), "side_rail_outer_x": round(IN_X * S20, 3),
          "throw_z": [round(-TY1 * S20, 3), round(-TY0 * S20, 3)],
          "lazzouq": g(laz.location), "pillow_top": round(max(v.z for v in pv) * S20, 3), "pillow_center": g(PIL_C), "pillow_half": [PIL_SX / 2 * S20, PIL_SY / 2 * S20],
          "headboard_front_z": round(-(PY - 0.015) * S20, 3), "footboard_z": round(PY * S20, 3), "footboard_top": FB_TOP * S20, "headboard_top": HB_TOP * S20,
          "posts": [g((sx * PX, sy * PY, 0)) for sx in (-1, 1) for sy in (-1, 1)], "post_half": POST / 2 * S20, "slat_y": round(SLAT_TOP * S20, 3)}
json.dump(layout, open(os.path.join(DATA, "bed_layout.json"), "w"), indent=1)
print("EXPORTED", flush=True)
