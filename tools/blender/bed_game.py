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
                g = v * 7 + 0.18 * math.sin(2 * math.pi * (u * 2) + ph[0]) + 0.08 * math.sin(2 * math.pi * (u * 5 + v) + ph[1])
                t = 0.5 + 0.5 * math.sin(2 * math.pi * g); t2 = 0.5 + 0.5 * math.sin(2 * math.pi * (g * 3.0 + 0.2 * math.sin(2 * math.pi * u * 3 + ph[2])))
                k = 0.55 * t + 0.25 * t2 + 0.2 * (0.5 + 0.5 * math.sin(2 * math.pi * (u * 1 + v * 2) + ph[3]))
                c = [int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3)]
                if t2 > 0.93: c = [int(a * 0.82 + b * 0.18) for a, b in zip(c, c2)]
                px[x, y] = tuple(c)
        return im.filter(ImageFilter.GaussianBlur(0.5))
    put("wood", wood((184, 98, 44), (226, 142, 72), (120, 58, 24), 1))
    put("wood_dark", wood((120, 62, 30), (160, 90, 46), (80, 40, 18), 2))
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
def mk(name, bm, region, tile_m=0.25, mode="box", grain="Z", smooth=True, angle=40):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(MAT)
    ob = link(bpy.data.objects.new(name, me))
    for p in me.polygons: p.use_smooth = smooth
    if smooth: me.set_sharp_from_angle(angle=math.radians(angle))
    set_uv(ob, region, tile_m, mode, grain); return ob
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

# ═══════════════════════ frame ═══════════════════════
frame = []
def post(x, y, h, fin_top):
    o = box("post", (POST, POST, h), (x, y, h / 2), "wood", 0.008, "Z", 2); frame.append(o)
    # turned collar + onion finial ("بصلة")
    hf = fin_top - h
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
# headboard: two top rails, lower rail, carved panel
for z0, z1 in ((1.105, 1.16), (1.19, 1.25)):
    frame.append(box("hb_rail", (2 * IN_X + 0.02, 0.07, z1 - z0), (0, PY, (z0 + z1) / 2), "wood", 0.008, "X", 2))
frame.append(box("hb_low", (2 * IN_X + 0.02, 0.07, 0.075), (0, PY, 0.66), "wood", 0.008, "X", 2))
PANEL_Y = PY - 0.012
frame.append(box("hb_panel", (2 * IN_X, 0.03, 1.105 - 0.697), (0, PY, (1.105 + 0.697) / 2), "wood", 0.006, "X"))
# footboard: two rails + 7 turned spindles
for z0, z1 in ((0.52, 0.58), (0.84, 0.90)):
    frame.append(box("fb_rail", (2 * IN_X + 0.02, 0.06, z1 - z0), (0, -PY, (z0 + z1) / 2), "wood", 0.008, "X", 2))
for i in range(7):
    x = -IN_X + 2 * IN_X * (i + 1) / 8
    frame.append(lathe("spindle", [(0.02, 0.58), (0.026, 0.595), (0.016, 0.615), (0.019, 0.66), (0.027, 0.71), (0.019, 0.77), (0.015, 0.8), (0.026, 0.825), (0.02, 0.84)], "wood", 8, (x, -PY, 0)))
# side rails + slats
for sx in (-1, 1):
    frame.append(box("side", (0.045, 2 * IN_Y + 0.02, 0.12), (sx * (IN_X - 0.0225 + 0.0), 0, CLEAR + 0.06), "wood", 0.008, "Y", 2))
for i in range(9):
    frame.append(box("slat", (2 * IN_X - 0.09, 0.08, 0.016), (0, -IN_Y + 0.12 + i * (2 * IN_Y - 0.24) / 8, 0.452), "wood_dark", 0.003, "X"))
# carved relief: crescent moon (separate: it rotates) + six stars of distinct sizes (puzzle order = size order)
MOON_C = (0.0, 0.905); MOON_R = 0.105
cres = []
for a in [i * 2 * math.pi / 40 for i in range(40)]:
    p = (math.cos(a) * MOON_R, math.sin(a) * MOON_R)
    if (p[0] - 0.045) ** 2 + (p[1] - 0.03) ** 2 > (MOON_R * 0.84) ** 2: cres.append(p)
inner = []
for a in [i * 2 * math.pi / 40 for i in range(40)][::-1]:
    p = (0.045 + math.cos(a) * MOON_R * 0.84, 0.03 + math.sin(a) * MOON_R * 0.84)
    if p[0] ** 2 + p[1] ** 2 < MOON_R ** 2: inner.append(p)
moon = prism("Moon", cres + inner, PANEL_Y - 0.015, 0.016, "gold", 0.003)
# moon pivot at its centre (so Godot can spin it); geometry shifted to local space
moon.data.transform(Matrix.Translation((0, 0, MOON_C[1]))); moon.data.transform(Matrix.Translation((0, -(PANEL_Y - 0.015), -MOON_C[1])))
moon.location = (0, PANEL_Y - 0.015, MOON_C[1])
STARS = [(0.22, 1.0, 0.052), (-0.24, 1.01, 0.044), (0.33, 0.83, 0.037), (-0.31, 0.79, 0.031), (-0.12, 1.06, 0.025), (0.16, 0.76, 0.02)]
star_obs = []
for i, (sx_, sz_, r_) in enumerate(STARS):
    st = prism(f"Star_{i + 1}", [(x, z) for x, z in star_pts(sx_, sz_, r_, r_ * 0.45, rot=math.pi / 2)], PANEL_Y - 0.015, 0.012, "gold", 0.002)
    frame.append(st); star_obs.append(st)
# secret drawer behind the moon (closed: hidden inside the headboard) + the golden paper inside
drawer = box("Drawer", (0.16, 0.10, 0.05), (0, PANEL_Y + 0.04, MOON_C[1] - MOON_R - 0.005), "wood", 0.004, "X")
dr_in = box("DrawerFelt", (0.14, 0.085, 0.004), (0, PANEL_Y + 0.04, MOON_C[1] - MOON_R + 0.019), "felt", 0.0)
dr_in.parent = drawer
gp = box("GoldenPaper", (0.06, 0.045, 0.003), (0.0, PANEL_Y + 0.04, MOON_C[1] - MOON_R + 0.0225), "goldpaper", 0.0); gp.rotation_euler = (0, 0, 0.0); gp.parent = drawer

# ═══════════════════════ mattress, pillow, لزّوق ═══════════════════════
mat_ob = box("Mattress", (2 * IN_X - 0.012, 2 * IN_Y - 0.012, MAT_T), (0, 0, TOP - MAT_T / 2), "ticking", 0.03, "Y", 3, tile_m=0.3)
def pillow_mesh(name, sx, sy, h, res=18, dent=0.018):
    bm = bmesh.new(); grids = []
    for side in (1, -1):
        g = []
        for j in range(res + 1):
            row = []
            for i in range(res + 1):
                u = -1 + 2 * i / res; v = -1 + 2 * j / res
                f = max(0.0, (1 - abs(u) ** 2.6) * (1 - abs(v) ** 2.6)) ** 0.4
                z = side * (h / 2) * f
                if side > 0: z -= dent * math.exp(-(u * u + v * v) / 0.25)                   # the soft dip where لزّوق sits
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
bm = pillow_mesh("Pillow", PIL_SX, PIL_SY, PIL_H)
low = min(v.co.z for v in bm.verts)
for v in bm.verts:   # sits on the mattress: bottom pressed flat (real contact patch, no sinking)
    v.co.z = max(v.co.z, low * 0.72)
low = min(v.co.z for v in bm.verts)
for v in bm.verts: v.co += Vector((PIL_C.x, PIL_C.y, TOP + 0.0005 - low))
pil = mk("Pillow", bm, "pillow", 0.25, grain="X", angle=70)
# pink ruffle around the seam
bm = bmesh.new(); n = 96; ring_in, ring_out = [], []
seam_z = TOP + 0.0005 - low
for k in range(n):
    t = k / n * 4
    if t < 1: u, v = -1 + 2 * t, -1
    elif t < 2: u, v = 1, -1 + 2 * (t - 1)
    elif t < 3: u, v = 1 - 2 * (t - 2), 1
    else: u, v = -1, 1 - 2 * (t - 3)
    p = Vector((PIL_C.x + u * PIL_SX / 2 * 1.0, PIL_C.y + v * PIL_SY / 2 * 1.0, seam_z)); out = Vector((u, v * 1.6, 0)).normalized()
    ring_in.append(bm.verts.new(p)); ring_out.append(bm.verts.new(p + out * 0.045 + Vector((0, 0, 0.012 * math.sin(k * 1.7) + 0.004))))
for k in range(n): bm.faces.new((ring_in[k], ring_in[(k + 1) % n], ring_out[(k + 1) % n], ring_out[k]))
ruffle = mk("Ruffle", bm, "ruffle", 0.05, grain="X", angle=80)
# لزّوق on the pillow (own translucent material)
jelly = bpy.data.materials.new("lazzouq_jelly"); jelly.use_nodes = True; jb = jelly.node_tree.nodes["Principled BSDF"]
jb.inputs["Base Color"].default_value = C("#2fd6c3"); jb.inputs["Roughness"].default_value = 0.12; jb.inputs["Alpha"].default_value = 0.82
jb.inputs["Coat Weight"].default_value = 0.6; jb.inputs["Subsurface Weight"].default_value = 0.3
jelly.surface_render_method = 'BLENDED' if hasattr(jelly, "surface_render_method") else None
def laz_mesh():
    prof = [(0.0, 0.0), (0.05, 0.0), (0.06, 0.006), (0.064, 0.018), (0.06, 0.034), (0.05, 0.05), (0.034, 0.064), (0.016, 0.073), (0.0, 0.076)]
    bm = bmesh.new(); rings = []
    for (r, z) in prof:
        rings.append([bm.verts.new((math.cos(2 * math.pi * j / 20) * r, math.sin(2 * math.pi * j / 20) * r, z)) for j in range(20)])
    for a, b in zip(rings[:-1], rings[1:]):
        for j in range(20): bm.faces.new((a[j], a[(j + 1) % 20], b[(j + 1) % 20], b[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Lazzouq"); bm.to_mesh(me); bm.free(); me.materials.append(jelly)
    for p in me.polygons: p.use_smooth = True
    ob = link(bpy.data.objects.new("Lazzouq", me))
    eye = bpy.data.materials.new("lazzouq_eye"); eye.use_nodes = True; eb = eye.node_tree.nodes["Principled BSDF"]; eb.inputs["Base Color"].default_value = C("#0b0d1a"); eb.inputs["Roughness"].default_value = 0.08; eb.inputs["Coat Weight"].default_value = 1.0
    glint = bpy.data.materials.new("lazzouq_glint"); glint.use_nodes = True; gb = glint.node_tree.nodes["Principled BSDF"]; gb.inputs["Base Color"].default_value = (1, 1, 1, 1); gb.inputs["Emission Color"].default_value = (1, 1, 1, 1); gb.inputs["Emission Strength"].default_value = 2.0
    parts = []
    for sx in (-1, 1):
        for nm, prof2, mt, cz, cy, cx in (("eye", [(0, 0), (0.016, 0), (0.015, 0.004), (0.008, 0.007), (0, 0.0075)], eye, 0.04, -0.056, 0.022),
                                         ("glint", [(0, 0), (0.0055, 0), (0, 0.0025)], glint, 0.046, -0.063, 0.018)):
            b2 = bmesh.new(); rs = []
            for (r, z) in prof2: rs.append([b2.verts.new((math.cos(2 * math.pi * j / 12) * r, math.sin(2 * math.pi * j / 12) * r * 1.3, z)) for j in range(12)])
            for a, b in zip(rs[:-1], rs[1:]):
                for j in range(12): b2.faces.new((a[j], a[(j + 1) % 12], b[(j + 1) % 12], b[j]))
            bmesh.ops.remove_doubles(b2, verts=b2.verts, dist=1e-6); bmesh.ops.recalc_face_normals(b2, faces=b2.faces)
            m2 = bpy.data.meshes.new(nm); b2.to_mesh(m2); b2.free(); m2.materials.append(mt)
            o = link(bpy.data.objects.new(f"Lazzouq_{nm}", m2)); o.parent = ob; o.location = (sx * cx, cy, cz); o.rotation_euler = (math.pi / 2 + 0.25, 0, 0)
    return ob
laz = laz_mesh()
# rest it on the pillow dip: highest pillow point under its footprint
ptree = BVHTree.FromObject(pil, bpy.context.evaluated_depsgraph_get())
LZ = Vector((0.06, PIL_C.y - 0.02, 0)); top_h = -1
for a in range(24):
    for rr_ in (0.0, 0.025, 0.05):
        o = LZ + Vector((math.cos(a / 24 * 6.283) * rr_, math.sin(a / 24 * 6.283) * rr_, 2.0))
        loc, nrm, i, dd = ptree.ray_cast(o, Vector((0, 0, -1)))
        if loc: top_h = max(top_h, loc.z)
laz.location = (LZ.x, LZ.y, top_h + 0.0008); laz.rotation_euler = (0, 0, -0.35)

# ═══════════════════════ cloth: quilt (navy print, yellow border) + knit throw ═══════════════════════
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
colliders = [mat_ob, pil] + [o for o in frame if o.name.startswith(("post", "side", "fb_rail", "hb_low", "spindle", "finial", "collar"))]
for o in colliders:
    m = o.modifiers.new("collision", 'COLLISION'); o.collision.thickness_outer = 0.004; o.collision.cloth_friction = 6
def simulate(ob, frames, mass, bend, grow=0.0, quality=7):
    cm = ob.modifiers.new("cloth", 'CLOTH'); s = cm.settings
    s.quality = quality; s.mass = mass; s.tension_stiffness = 15; s.compression_stiffness = 15; s.bending_stiffness = bend; s.shear_stiffness = 8; s.air_damping = 2.0
    if grow: s.shrink_min = -grow
    cm.collision_settings.distance_min = 0.005; cm.collision_settings.use_self_collision = False
    cm.point_cache.frame_start = 1; cm.point_cache.frame_end = frames
    sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); ob.data = me; sc.frame_set(1)
    for p in me.polygons: p.use_smooth = True
QX0, QX1 = -IN_X - 0.42, IN_X + 0.02; QY0, QY1 = -0.50, IN_Y - 0.47
quilt = cloth_grid("Quilt", QX1 - QX0, QY1 - QY0, 30, 24, ((QX0 + QX1) / 2, (QY0 + QY1) / 2), TOP + 0.05, ("quilt", "border"), 0.25, border=0.07, jitter=0.02)
simulate(quilt, 60 if FAST else 90, 0.3, 0.4, grow=0.03); print("QUILT SIM", flush=True)
qc = quilt.modifiers.new("collision", 'COLLISION'); quilt.collision.thickness_outer = 0.012
TX0, TX1 = -IN_X - 0.50, IN_X + 0.05; TY0, TY1 = -IN_Y + 0.06, -0.60
throw = cloth_grid("Throw", TX1 - TX0, TY1 - TY0, 34, 12, ((TX0 + TX1) / 2, (TY0 + TY1) / 2), TOP + 0.08, ("knit", "knit"), 0.1, jitter=0.01)
simulate(throw, 60 if FAST else 90, 0.45, 1.2, grow=0.02); print("THROW SIM", flush=True)
quilt.modifiers.clear()
for o in colliders: o.modifiers.remove(o.modifiers["collision"])
# pom-poms on the throw's four corners (hanging ones become hang points for the climb)
pompoms = []; tv = throw.data.vertices; nx_, ny_ = 34, 12
for idx in (0, nx_, ny_ * (nx_ + 1), ny_ * (nx_ + 1) + nx_):
    c = tv[idx].co.copy()
    pp = lathe(f"Pompom_{len(pompoms) + 1}", [(0.0, -0.038), (0.024, -0.033), (0.037, -0.016), (0.04, 0.0), (0.037, 0.016), (0.024, 0.033), (0.0, 0.038)], "yarn", 12,
               (0, 0, 0), radial=lambda t, z: 1.0 + 0.14 * noise.noise(Vector((t * 9, z * 80, 1.0))), tile_m=0.05)
    pp.location = c + Vector((0, 0, -0.04)); pompoms.append(pp)

# ═══════════════════════ quilt puzzle stars (printed, glow when stepped on) + constellation lines ═══════════════════════
qtree = BVHTree.FromObject(quilt, bpy.context.evaluated_depsgraph_get())
Q_C = Vector((0.0, 0.08, 0)); QSCALE = 1.25
qstars = []; qpos = []
for i, (sx_, sz_, r_) in enumerate(STARS):
    # same arrangement as the carved stars: headboard x → quilt x, headboard height → towards the headboard (+Y)
    p = Q_C + Vector(((sx_ - MOON_C[0]) * QSCALE, (sz_ - MOON_C[1]) * QSCALE * 1.4, 0))
    loc, nrm, k, dd = qtree.ray_cast(p + Vector((0, 0, 1.0)), Vector((0, 0, -1)))
    bm = bmesh.new(); rr_ = r_ * 1.6
    vs = [bm.verts.new((x, y, 0)) for x, y in star_pts(0, 0, rr_, rr_ * 0.45)]; bm.faces.new(vs)
    ob = mk(f"QuiltStar_{i + 1}", bm, "print_star", 0.1, mode="fixed", fixed=(0.5, 0.5), smooth=False)
    ob.location = loc + nrm * 0.0025; ob.rotation_euler = nrm.to_track_quat('Z', 'Y').to_euler(); qstars.append(ob); qpos.append(loc + nrm * 0.0025)
bm = bmesh.new()
for a, b in zip(qpos[:-1], qpos[1:]):
    d = (b - a); side = d.cross(Vector((0, 0, 1))).normalized() * 0.004
    vs = [bm.verts.new(a + side + Vector((0, 0, 0.001))), bm.verts.new(b + side + Vector((0, 0, 0.001))), bm.verts.new(b - side + Vector((0, 0, 0.001))), bm.verts.new(a - side + Vector((0, 0, 0.001)))]
    bm.faces.new(vs)
lines = mk("ConstellationLines", bm, "line", 0.1, mode="fixed", fixed=(0.5, 0.5), smooth=False)

# ═══════════════════════ checks ═══════════════════════
dg = bpy.context.evaluated_depsgraph_get()
def tree(o): return BVHTree.FromObject(o, dg)
def overlaps(a, b): return len(tree(a).overlap(tree(b)))
def tris(o):
    e = o.evaluated_get(dg); me = e.to_mesh(); n = sum(len(p.vertices) - 2 for p in me.polygons); e.to_mesh_clear(); return n
wood = [o for o in frame]
checks = {}
checks["quilt_x_mattress"] = overlaps(quilt, mat_ob)
checks["quilt_x_wood"] = sum(overlaps(quilt, o) for o in wood)
checks["throw_x_wood"] = sum(overlaps(throw, o) for o in wood)
checks["throw_x_mattress"] = overlaps(throw, mat_ob)
checks["pompoms_x_each_other"] = sum(overlaps(a, b) for i, a in enumerate(pompoms) for b in pompoms[i + 1:])
checks["pompoms_x_wood"] = sum(overlaps(p, o) for p in pompoms for o in wood)
checks["pillow_x_mattress"] = overlaps(pil, mat_ob)
pv = [pil.matrix_world @ v.co for v in pil.data.vertices]; checks["pillow_contact_gap_game"] = round((min(v.z for v in pv) - TOP) * S20, 4)
checks["lazzouq_x_pillow"] = overlaps(laz, pil)
lv = [laz.matrix_world @ v.co for v in laz.data.vertices]
gaps = []
for v in lv:
    if v.z < laz.location.z + 0.002:
        loc, nrm, i, dd = tree(pil).ray_cast(v + Vector((0, 0, 0.01)), Vector((0, 0, -1)))
        if loc: gaps.append(v.z - loc.z)
checks["lazzouq_contact_gap_game"] = round(min(gaps) * S20, 4) if gaps else None
bed_obs = frame + [moon, drawer, dr_in, gp, mat_ob, pil, ruffle, quilt, throw, lines] + pompoms + qstars
checks["bed_tris_LOD0"] = sum(tris(o) for o in bed_obs)
checks["under_bed_clear_game"] = round(min(min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in [mat_ob] + [o for o in frame if o.name.startswith(("side", "slat"))]) * S20, 3)
checks["PASS"] = (all(checks[k] == 0 for k in checks if "_x_" in k) and checks["bed_tris_LOD0"] < 15000 and 0 <= checks["pillow_contact_gap_game"] <= 0.02
                  and checks["lazzouq_contact_gap_game"] is not None and 0 <= checks["lazzouq_contact_gap_game"] <= 0.05 and checks["under_bed_clear_game"] >= 8.0)
json.dump(checks, open(os.path.join(ART, "bed_checks.json"), "w"), indent=1); print("CHECKS", json.dumps(checks), flush=True)

# ═══════════════════════ export ×20 (game units) ═══════════════════════
def to_game(objs):
    for o in objs:
        if o.parent is None:
            o.location = o.location * S20; o.scale = (S20, S20, S20)
        bpy.context.view_layer.update()
def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_texcoords=True,
                              export_normals=True, export_materials='EXPORT', export_animations=False)
layout = {"_doc": "Godot coords (Y-up). Bed node origin at (15.5, 0, 26.5); glTF meshes already in game units.",
          "bed_origin": [15.5, 0, 26.5], "mattress_top": TOP * S20,
          "carved_stars": [{"id": i + 1, "size": r * S20} for i, (x, z, r) in enumerate(STARS)],
          "pompoms": [[round(c, 3) for c in (p.location.x * S20, p.location.z * S20, -p.location.y * S20)] for p in pompoms],
          "quilt_stars": [[round(c, 3) for c in (p.x * S20, p.z * S20, -p.y * S20)] for p in qpos],
          "moon_center": [0.0, MOON_C[1] * S20, -(PANEL_Y - 0.015) * S20],
          "drawer_closed": [0.0, (MOON_C[1] - MOON_R - 0.005) * S20, -(PANEL_Y + 0.04) * S20], "drawer_open_dz": 2.2,
          "throw_hang_x": TX0 * S20, "quilt_hang_x": QX0 * S20,
          "lazzouq": [laz.location.x * S20, laz.location.z * S20, -laz.location.y * S20],
          "pillow_top": (max(v.z for v in pv)) * S20, "pillow_center": [PIL_C.x * S20, -PIL_C.y * S20]}
json.dump(layout, open(os.path.join(DATA, "bed_layout.json"), "w"), indent=1)
if RENDER:
    exec(open(os.path.join(HERE, "bed_compare_env.py")).read())
all_bed = bed_obs
to_game([o for o in all_bed if o.parent is None])
export(os.path.join(ASSETS, "bed.glb"), all_bed)
to_game([laz]); export(os.path.join(ASSETS, "lazzouq.glb"), [laz] + list(laz.children))
print("EXPORTED", flush=True)

# ═══════════════════════ under-bed props (vertex-coloured, game units) ═══════════════════════
exec(open(os.path.join(HERE, "underbed_props.py")).read())
print("DONE", flush=True)
