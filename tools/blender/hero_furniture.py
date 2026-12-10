"""«صُغير» — hero-quality upgrade of the KayKit furniture (CC0) for review renders.
Run with the bpy module:  python tools/blender/hero_furniture.py <kaykit_gltf_dir> <out_dir> [name ...]
Per model:
  • splits faces into material zones from the KayKit palette (wood, fabric, linen, pages, book cover, ceramic, plant, metal, lamp shade, artwork)
  • rebuilds geometry softer: bevelled edges (3 segments), smooth-by-angle normals, plush subdivision for fabric parts
  • gives every zone a real procedural material: wood grain + lacquer, woven fabric with sheen, paper edges, glazed ceramic, waxy plant…
  • renders a studio shot (Cycles, warm key / cool fill / rim light, curved backdrop, AgX) and saves a .blend for later baking to the game."""
import bpy, bmesh, sys, os, glob, colorsys, math
import numpy as np
from mathutils import Vector

SRC, OUT = sys.argv[1], sys.argv[2]
ONLY = set(sys.argv[3:])
os.makedirs(OUT, exist_ok=True)

# ───────────────────────── palette → zones ─────────────────────────
def face_colors(ob):
    img = None
    for m in ob.data.materials:
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image: img = n.image
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    uv = ob.data.uv_layers.active.data
    out = []
    for p in ob.data.polygons:
        u = sum(uv[i].uv.x for i in p.loop_indices) / p.loop_total
        v = sum(uv[i].uv.y for i in p.loop_indices) / p.loop_total
        out.append(tuple(px[min(h - 1, int((v % 1) * h)), min(w - 1, int((u % 1) * w)), :3]))
    return out

def zone(c, name):
    h, s, v = colorsys.rgb_to_hsv(*c)
    if s < 0.14:
        if v > 0.55:
            if name.startswith("lamp"): return "shade"
            if name.startswith("picture"): return "art"
            if name.startswith("book") or name.startswith("shelf") or name.startswith("cabinet"): return "pages"
            return "linen"
        return "metal"
    if 0.2 < h < 0.48: return "plant"
    if name.startswith("book"): return "cover"
    if name.startswith("cactus") and (h < 0.12 or h > 0.95): return "ceramic"
    if name.startswith("rug"): return "rug"
    if (h < 0.105 or h > 0.95) and v < 0.85: return "wood"
    return "fabric"

def styled(c, z):
    h, s, v = colorsys.rgb_to_hsv(*c)
    if z == "wood":   h, s, v = 0.065 + (h - 0.06) * 0.3, min(1, s * 1.15), min(1, v * 1.05)
    elif z in ("fabric", "rug", "cover"): s, v = min(1, s * 1.45 + 0.06), min(1, v * 1.1)
    elif z == "plant": h, s, v = 0.30, min(1, s * 1.3), min(1, v * 1.1)
    elif z == "ceramic": h, s, v = 0.045, 0.62, 0.78
    elif z == "linen": h, s, v = 0.1, 0.06, 0.93
    elif z == "pages": h, s, v = 0.11, 0.16, 0.95
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return (r ** 2.2, g ** 2.2, b ** 2.2, 1.0)   # palette is sRGB, Blender works in linear

# ───────────────────────── materials ─────────────────────────
def node(nt, t, loc=(0, 0), **kw):
    n = nt.nodes.new(t); n.location = loc
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n

def bump(nt, height_socket, strength, dist=0.02):
    b = node(nt, "ShaderNodeBump", (-200, -300), Strength=strength, Distance=dist)
    nt.links.new(height_socket, b.inputs["Height"])
    return b.outputs["Normal"]

def make_mat(z, col, scale):
    m = bpy.data.materials.new(f"{z}_{col[0]:.2f}{col[1]:.2f}{col[2]:.2f}")
    m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]; L = nt.links.new
    tc = node(nt, "ShaderNodeTexCoord", (-1100, 0))
    mp = node(nt, "ShaderNodeMapping", (-900, 0)); mp.inputs["Scale"].default_value = (scale,) * 3
    L(tc.outputs["Object"], mp.inputs["Vector"])
    base = Vector(col[:3])
    def ramp(fac, a, b, loc=(-300, 100)):
        r = node(nt, "ShaderNodeMix", loc, data_type='RGBA'); r.inputs[6].default_value = (*a, 1); r.inputs[7].default_value = (*b, 1)
        L(fac, r.inputs[0]); return r.outputs[2]
    bsdf.inputs["Roughness"].default_value = 0.6
    if z == "wood":
        wv = node(nt, "ShaderNodeTexWave", (-700, 100), wave_type='RINGS', rings_direction='Z')
        wv.inputs["Scale"].default_value = 5.5; wv.inputs["Distortion"].default_value = 2.2; wv.inputs["Detail"].default_value = 4.0
        wv.inputs["Detail Scale"].default_value = 1.6
        L(mp.outputs["Vector"], wv.inputs["Vector"])
        ns = node(nt, "ShaderNodeTexNoise", (-700, -150)); ns.inputs["Scale"].default_value = 40.0
        L(mp.outputs["Vector"], ns.inputs["Vector"])
        g1 = ramp(wv.outputs["Fac"], base * 0.7, base * 1.12)
        mx = node(nt, "ShaderNodeMix", (-120, 100), data_type='RGBA', blend_type='MULTIPLY'); mx.inputs[0].default_value = 0.35
        L(g1, mx.inputs[6]); L(ns.outputs["Color"], mx.inputs[7]); L(mx.outputs[2], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.38
        bsdf.inputs["Coat Weight"].default_value = 0.35; bsdf.inputs["Coat Roughness"].default_value = 0.12
        L(bump(nt, wv.outputs["Fac"], 0.06), bsdf.inputs["Normal"])
    elif z in ("fabric", "rug", "linen"):
        br = node(nt, "ShaderNodeTexBrick", (-700, -150)); br.inputs["Scale"].default_value = 34.0 if z != "rug" else 22.0
        br.inputs["Mortar Size"].default_value = 0.02
        L(mp.outputs["Vector"], br.inputs["Vector"])
        ns = node(nt, "ShaderNodeTexNoise", (-700, 150)); ns.inputs["Scale"].default_value = 6.0; ns.inputs["Detail"].default_value = 6
        L(mp.outputs["Vector"], ns.inputs["Vector"])
        L(ramp(ns.outputs["Fac"], base * 0.86, base * 1.08), bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.92
        bsdf.inputs["Sheen Weight"].default_value = 0.8; bsdf.inputs["Sheen Roughness"].default_value = 0.35
        bsdf.inputs["Sheen Tint"].default_value = (*(base * 0.5 + Vector((0.5, 0.5, 0.5))), 1)
        L(bump(nt, br.outputs["Fac"], 0.25 if z == "rug" else 0.12), bsdf.inputs["Normal"])
    elif z == "pages":
        wv = node(nt, "ShaderNodeTexWave", (-700, 100), wave_type='BANDS', bands_direction='Z')
        wv.inputs["Scale"].default_value = 60.0; L(mp.outputs["Vector"], wv.inputs["Vector"])
        L(ramp(wv.outputs["Fac"], base * 0.9, base), bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.8
        L(bump(nt, wv.outputs["Fac"], 0.2), bsdf.inputs["Normal"])
    elif z == "cover":
        ns = node(nt, "ShaderNodeTexNoise", (-700, 100)); ns.inputs["Scale"].default_value = 70.0; ns.inputs["Detail"].default_value = 8
        L(mp.outputs["Vector"], ns.inputs["Vector"])
        L(ramp(ns.outputs["Fac"], base * 0.85, base * 1.05), bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.5; bsdf.inputs["Coat Weight"].default_value = 0.25
        L(bump(nt, ns.outputs["Fac"], 0.08), bsdf.inputs["Normal"])
    elif z == "ceramic":
        ns = node(nt, "ShaderNodeTexNoise", (-700, 100)); ns.inputs["Scale"].default_value = 18.0
        L(mp.outputs["Vector"], ns.inputs["Vector"])
        L(ramp(ns.outputs["Fac"], base * 0.85, base * 1.08), bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.35; bsdf.inputs["Coat Weight"].default_value = 0.5
    elif z == "plant":
        vo = node(nt, "ShaderNodeTexVoronoi", (-700, 100)); vo.inputs["Scale"].default_value = 30.0
        L(mp.outputs["Vector"], vo.inputs["Vector"])
        L(ramp(vo.outputs["Distance"], base * 1.15, base * 0.7), bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.38
        bsdf.inputs["Subsurface Weight"].default_value = 0.25; bsdf.inputs["Subsurface Radius"].default_value = (0.2, 0.4, 0.1)
        L(bump(nt, vo.outputs["Distance"], 0.2), bsdf.inputs["Normal"])
    elif z == "metal":
        bsdf.inputs["Base Color"].default_value = (0.85, 0.62, 0.32, 1)   # warm brass
        bsdf.inputs["Metallic"].default_value = 1.0; bsdf.inputs["Roughness"].default_value = 0.28
    elif z == "shade":
        bsdf.inputs["Base Color"].default_value = (1.0, 0.86, 0.62, 1)
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.7, 0.38, 1); bsdf.inputs["Emission Strength"].default_value = 3.0
        bsdf.inputs["Roughness"].default_value = 0.9
    elif z == "art":   # a kid's crayon drawing behind the glass
        vo = node(nt, "ShaderNodeTexVoronoi", (-700, 100)); vo.inputs["Scale"].default_value = 3.5
        L(mp.outputs["Vector"], vo.inputs["Vector"])
        cr = node(nt, "ShaderNodeValToRGB", (-450, 100))
        els = cr.color_ramp.elements; els[0].color = (1.0, 0.35, 0.3, 1); els[1].color = (0.25, 0.6, 1.0, 1)
        e = els.new(0.5); e.color = (1.0, 0.82, 0.2, 1); e2 = els.new(0.75); e2.color = (0.3, 0.85, 0.5, 1)
        L(vo.outputs["Color"], cr.inputs["Fac"]); L(cr.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.1; bsdf.inputs["Coat Weight"].default_value = 1.0
    if z not in ("wood", "fabric", "rug", "linen", "pages", "cover", "ceramic", "plant", "art"):
        pass
    elif bsdf.inputs["Base Color"].is_linked is False:
        bsdf.inputs["Base Color"].default_value = col
    return m

# ───────────────────────── studio ─────────────────────────
def studio():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 160
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
    sc.render.resolution_x = sc.render.resolution_y = 720
    try:
        sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
    except Exception:
        try: sc.view_settings.look = 'Punchy'
        except Exception: pass
    print("VIEW", sc.view_settings.view_transform, sc.view_settings.look, flush=True)
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.35, 0.4, 0.6, 1); bg.inputs["Strength"].default_value = 0.25
    # curved backdrop (cyclorama)
    bm = bmesh.new(); prof = []
    for i in range(14):
        t = i / 13.0; a = t * math.pi / 2
        prof.append((-8 + 8 * (1 - math.cos(a)) if False else 0, 0))
    pts = [(y, 0.0) for y in np.linspace(-8, 0, 6)] + [(2.5 * math.sin(a), 2.5 * (1 - math.cos(a))) for a in np.linspace(0.15, math.pi / 2, 10)] + [(2.5, z) for z in np.linspace(3, 10, 4)]
    rows = []
    for x in (-12, 12):
        rows.append([bm.verts.new((x, y, z)) for (y, z) in pts])
    for j in range(len(pts) - 1):
        bm.faces.new((rows[0][j], rows[1][j], rows[1][j + 1], rows[0][j + 1]))
    me = bpy.data.meshes.new("cyc"); bm.to_mesh(me); bm.free()
    cyc = bpy.data.objects.new("cyc", me); sc.collection.objects.link(cyc)
    for p in me.polygons: p.use_smooth = True
    cm = bpy.data.materials.new("cyc"); cm.use_nodes = True
    cb = cm.node_tree.nodes["Principled BSDF"]; cb.inputs["Base Color"].default_value = (0.055, 0.06, 0.11, 1); cb.inputs["Roughness"].default_value = 0.7
    me.materials.append(cm)
    def area(name, loc, size, energy, col):
        l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = col
        o = bpy.data.objects.new(name, l); o.location = loc; sc.collection.objects.link(o)
        o.rotation_euler = (Vector((0, 0, 0.6)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area("key", (-3.0, -3.4, 4.4), 1.6, 1100, (1.0, 0.84, 0.66))
    area("fill", (4.2, -2.6, 1.4), 5.0, 220, (0.55, 0.7, 1.0))
    area("rim", (1.2, 3.6, 3.4), 1.2, 1400, (1.0, 0.7, 0.42))
    area("top", (0, 0, 6), 6.0, 150, (1.0, 0.95, 0.9))

def frame_camera(obs):
    sc = bpy.context.scene
    lo = Vector((1e9,) * 3); hi = -lo
    for ob in obs:
        for c in ob.bound_box:
            w = ob.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    ctr = (lo + hi) / 2; rad = (hi - lo).length / 2
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 70
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0
    d = Vector((-0.62, -1.0, 0.55)).normalized()
    cam.location = ctr + d * rad * 3.4
    cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.dof.focus_distance = (ctr - cam.location).length

# ───────────────────────── geometry upgrade ─────────────────────────
def upgrade(ob, name, zones_per_face):
    # normalise size: largest side = 2 m, sitting on the floor
    dims = max(ob.dimensions); s = 2.0 / dims
    ob.scale = (s, s, s); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    me = ob.data
    zs = sorted(set(zones_per_face))
    # separate loose parts; fabric-dominant parts get plush subdivision
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.0005)
    bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
    parts = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name != "cyc"]
    biggest = max(max(p.dimensions) for p in parts)
    for p in parts:
        small = max(p.dimensions) < 0.75 * biggest and len(p.data.polygons) < 400
        fab = sum(1 for poly in p.data.polygons if p.data.materials[poly.material_index].name.split("_")[0] in ("fabric", "linen", "plant")) / max(1, len(p.data.polygons))
        plush = fab >= 0.6 and small
        b = p.modifiers.new("bevel", 'BEVEL'); b.width = 0.05 if plush else (0.03 if fab >= 0.6 else 0.016); b.segments = 3
        b.limit_method = 'ANGLE'; b.angle_limit = math.radians(30); b.harden_normals = not plush; b.profile = 0.6
        mats = {p.data.materials[poly.material_index].name for poly in p.data.polygons}
        soft = fab >= 0.9 and len(mats) == 1
        if soft:   # plush rebuild: rounded volume, soft folds
            b.width = 0.06 if plush else 0.045
            bpy.context.view_layer.objects.active = p
            bpy.ops.object.modifier_apply(modifier="bevel")
            p.data.remesh_voxel_size = 0.012
            bpy.ops.object.voxel_remesh()
            cs = p.modifiers.new("smooth", 'CORRECTIVE_SMOOTH'); cs.factor = 0.8; cs.iterations = 8; cs.use_only_smooth = True
            tx = bpy.data.textures.new("wrinkle", 'CLOUDS'); tx.noise_scale = 0.18; tx.noise_depth = 2
            dp = p.modifiers.new("wrinkles", 'DISPLACE'); dp.texture = tx; dp.strength = 0.012; dp.mid_level = 0.5
            if len(p.data.materials) == 0 or p.data.materials[0] is None:
                pass
        elif plush:
            sd = p.modifiers.new("plush", 'SUBSURF'); sd.levels = sd.render_levels = 2
        for poly in p.data.polygons: poly.use_smooth = True
    for p in parts:
        bpy.context.view_layer.objects.active = p
        try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35), keep_sharp_edges=True)
        except Exception: pass
    # sit on the floor
    lo = min((p.matrix_world @ Vector(c)).z for p in parts for c in p.bound_box)
    for p in parts: p.location.z -= lo
    return parts

def run(path):
    name = os.path.splitext(os.path.basename(path))[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
    cols = face_colors(ob)
    zs = [zone(c, name) for c in cols]
    # one material per (zone, palette colour)
    keys = {}
    ob.data.materials.clear()
    for i, (c, z) in enumerate(zip(cols, zs)):
        k = (z, tuple(round(x, 2) for x in c))
        if k not in keys:
            keys[k] = len(keys); ob.data.materials.append(make_mat(z, styled(c, z), 3.0))
        ob.data.polygons[i].material_index = keys[k]
    parts = upgrade(ob, name, zs)
    studio(); frame_camera(parts)
    sc = bpy.context.scene
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, name + ".blend"), compress=True)
    print("RENDERED", name, flush=True)

for f in sorted(glob.glob(os.path.join(SRC, "*.gltf"))):
    n = os.path.splitext(os.path.basename(f))[0]
    if ONLY and n not in ONLY: continue
    run(f)
