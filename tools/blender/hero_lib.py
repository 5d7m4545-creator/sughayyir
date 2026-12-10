"""Shared helpers for the «صُغير» hero models (Blender 5.x as the bpy module).
Geometry generators (rounded boxes, plush pillows with seams, lathe/turned parts, draped cloth, piping)
and a small library of procedural materials tuned for a warm, saturated, soft low-poly toy look."""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix, noise

# ───────────────────────── palette (sRGB hex → linear) ─────────────────────────
def C(hexs, mul=1.0):
    h = hexs.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in srgb]
    return (lin[0] * mul, lin[1] * mul, lin[2] * mul, 1.0)

PAL = {
    "coral": "#ff6b57", "mustard": "#f2a22a", "teal": "#12b5a6", "berry": "#e4417b", "blue": "#3d74f5",
    "mint": "#43d39e", "lilac": "#9a6bff", "cream": "#fff0d4", "honey": "#d08a45", "walnut": "#7d4a28",
    "red": "#f0463c", "sky": "#58c4ff", "white": "#fbf6ee", "terracotta": "#d0643c", "green": "#4cc23e",
    "brass": "#e0a640", "pink": "#ff8fb8", "navy": "#2b3f8f", "orange": "#ff8a2a",
}
def P(name, mul=1.0): return C(PAL.get(name, name), mul)

def link(ob):
    bpy.context.scene.collection.objects.link(ob); return ob

def obj_from_bm(name, bm, mat=None, smooth=True, sharp_angle=40):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me))
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
        try: me.set_sharp_from_angle(angle=math.radians(sharp_angle))
        except Exception: pass
    return ob

def mod(ob, kind, **kw):
    m = ob.modifiers.new(kind.lower(), kind)
    for k, v in kw.items(): setattr(m, k, v)
    return m

# ───────────────────────── primitives ─────────────────────────
def rbox(name, size, center, mat, r=0.04, segs=3, rot=(0, 0, 0)):
    """Rounded box: bevelled cube, smooth shaded."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    ob = obj_from_bm(name, bm, mat)
    r = min(r, min(size) * 0.49)
    if r > 0: mod(ob, 'BEVEL', width=r, segments=segs, limit_method='NONE', harden_normals=False, profile=0.5)
    ob.location = center; ob.rotation_euler = rot
    return ob

def lathe(name, prof, mat, segs=40, radial=None, center=(0, 0, 0), cap=True, rot=(0, 0, 0)):
    """Turned part from a profile [(r, z), ...] bottom→top. radial(theta, z) → radius multiplier (pleats, ribs)."""
    bm = bmesh.new(); rings = []
    for (r, z) in prof:
        ring = []
        for i in range(segs):
            t = 2 * math.pi * i / segs
            k = radial(t, z) if radial else 1.0
            ring.append(bm.verts.new((math.cos(t) * r * k, math.sin(t) * r * k, z)))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(segs):
            bm.faces.new((a[i], a[(i + 1) % segs], b[(i + 1) % segs], b[i]))
    if cap:
        for ring, z, flip in ((rings[0], prof[0][1], True), (rings[-1], prof[-1][1], False)):
            if prof[0 if flip else -1][0] > 1e-4:
                f = bm.faces.new(ring if not flip else list(reversed(ring)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = obj_from_bm(name, bm, mat, sharp_angle=50)
    ob.location = center; ob.rotation_euler = rot
    return ob

def pillow(name, sx, sy, h, mat, center=(0, 0, 0), p=3.0, res=44, wrinkle=0.012, seed=0, bulge=0.04, rot=(0, 0, 0), pipe_mat=None):
    """Plush pillow / cushion / mattress: two puffed sheets sewn at the edge (pinched corners), soft wrinkles near
    the seam; p controls the shape (3 = pillow, 8+ = mattress)."""
    bm = bmesh.new(); grids = []
    for side in (1, -1):
        g = []
        for j in range(res + 1):
            row = []
            for i in range(res + 1):
                u = -1 + 2 * i / res; v = -1 + 2 * j / res
                f = max(0.0, (1 - abs(u) ** p) * (1 - abs(v) ** p)) ** 0.38
                w = (1 - f)
                z = side * (h / 2) * f
                if 0 < f < 1:
                    z += side * wrinkle * w * noise.noise(Vector((u * 4.0, v * 4.0, seed + side * 3.1)))
                x = u * sx / 2 * (1 + bulge * f); y = v * sy / 2 * (1 + bulge * f)
                row.append(bm.verts.new((x, y, z)))
            g.append(row)
        grids.append(g)
    for s, g in enumerate(grids):
        for j in range(res):
            for i in range(res):
                q = (g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i])
                bm.faces.new(q if s == 0 else tuple(reversed(q)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = obj_from_bm(name, bm, mat, sharp_angle=89)
    ob.location = center; ob.rotation_euler = rot
    if pipe_mat is not None:
        pts = []
        n = 64
        for k in range(n):
            t = k / n * 4
            if t < 1: u, v = -1 + 2 * t, -1
            elif t < 2: u, v = 1, -1 + 2 * (t - 1)
            elif t < 3: u, v = 1 - 2 * (t - 2), 1
            else: u, v = -1, 1 - 2 * (t - 3)
            pts.append(Vector((u * sx / 2, v * sy / 2, 0)))
        pp = pipe(name + "_pipe", pts, min(sx, sy) * 0.012 + 0.006, pipe_mat, closed=True)
        pp.parent = ob
    return ob

def pipe(name, pts, radius, mat, closed=False):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = radius; cu.bevel_resolution = 3; cu.fill_mode = 'FULL'
    if closed: pts = list(pts) + [pts[0], pts[1]]   # overlap the ends so the ring is seamless
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (q.x, q.y, q.z, 1)
    sp.use_cyclic_u = False
    ob = link(bpy.data.objects.new(name, cu)); cu.materials.append(mat)
    return ob

def drape(name, sx, sy, top, mat, footprint, hang, center=(0, 0, 0), res=60, folds=0.035, thick=0.025, seed=1, quilt=False):
    """A blanket: flat on top of `footprint` (half sizes fx, fy) and hanging `hang` metres down over the sides with folds."""
    fx, fy = footprint
    bm = bmesh.new(); g = []
    for j in range(res + 1):
        row = []
        for i in range(res + 1):
            x = -sx / 2 + sx * i / res; y = -sy / 2 + sy * j / res
            ox = max(0.0, abs(x) - fx); oy = max(0.0, abs(y) - fy)
            o = math.hypot(ox, oy)
            px = math.copysign(min(abs(x), fx), x) + (math.copysign(ox, x) * 0.12)
            py = math.copysign(min(abs(y), fy), y) + (math.copysign(oy, y) * 0.12)
            edge = min(1.0, o / 0.08)
            z = top - min(o, hang) * edge
            # folds along the hanging part + soft bumps on top
            along = (y if ox > oy else x)
            px += folds * edge * math.sin(along * 9.0 + seed) * (1 if ox > 0 else 0) * math.copysign(1, x)
            py += folds * edge * math.sin(along * 9.0 + seed * 1.7) * (1 if oy > 0 else 0) * math.copysign(1, y)
            z += 0.012 * noise.noise(Vector((x * 2.5, y * 2.5, seed))) * (1 - edge)
            row.append(bm.verts.new((px, py, z)))
        g.append(row)
    for j in range(res):
        for i in range(res):
            bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    ob = obj_from_bm(name, bm, mat, sharp_angle=89)
    mod(ob, 'SOLIDIFY', thickness=thick, offset=1.0)
    mod(ob, 'SUBSURF', levels=1, render_levels=2)
    ob.location = center
    return ob

def join(obs, name):
    """Parent everything to an empty (keeps per-object texture space)."""
    e = link(bpy.data.objects.new(name, None))
    for o in obs: o.parent = e
    return e

# ───────────────────────── materials ─────────────────────────
_mats = {}
def _new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]

def _coords(nt, scale=(1, 1, 1), kind="Object"):
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs[kind], mp.inputs["Vector"]); return mp.outputs["Vector"]

def _mix(nt, fac, a, b):
    m = nt.nodes.new("ShaderNodeMix"); m.data_type = 'RGBA'
    m.inputs[6].default_value = a; m.inputs[7].default_value = b
    nt.links.new(fac, m.inputs[0]); return m.outputs[2]

def _bump(nt, h, strength, dist=0.01, normal=None):
    b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = strength; b.inputs["Distance"].default_value = dist
    nt.links.new(h, b.inputs["Height"])
    if normal is not None: nt.links.new(normal, b.inputs["Normal"])
    return b.outputs["Normal"]

def _scale(c, k): return (c[0] * k, c[1] * k, c[2] * k, 1)

def wood(col="honey", grain_axis="X", scale=6.0, lacquer=0.35):
    key = ("wood", col, grain_axis, scale)
    if key in _mats: return _mats[key]
    m, nt, b = _new(f"wood_{col}_{grain_axis}")
    st = {"X": (0.18, 1, 1), "Y": (1, 0.18, 1), "Z": (1, 1, 0.18)}[grain_axis]
    v = _coords(nt, tuple(s * scale for s in st))
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = 'BANDS'; wv.bands_direction = {"X": 'Z', "Y": 'X', "Z": 'X'}[grain_axis]
    wv.inputs["Scale"].default_value = 3.0; wv.inputs["Distortion"].default_value = 2.5
    wv.inputs["Detail"].default_value = 5; wv.inputs["Detail Scale"].default_value = 1.4
    nt.links.new(v, wv.inputs["Vector"])
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 9; ns.inputs["Detail"].default_value = 8
    nt.links.new(v, ns.inputs["Vector"])
    base = P(col)
    c1 = _mix(nt, wv.outputs["Fac"], _scale(base, 0.62), _scale(base, 1.15))
    mm = nt.nodes.new("ShaderNodeMix"); mm.data_type = 'RGBA'; mm.blend_type = 'OVERLAY'; mm.inputs[0].default_value = 0.35
    nt.links.new(c1, mm.inputs[6]); nt.links.new(ns.outputs["Color"], mm.inputs[7])
    nt.links.new(mm.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.42
    b.inputs["Coat Weight"].default_value = lacquer; b.inputs["Coat Roughness"].default_value = 0.1
    nt.links.new(_bump(nt, wv.outputs["Fac"], 0.05), b.inputs["Normal"])
    _mats[key] = m; return m

def painted(col, rough=0.35, coat=0.6):
    key = ("paint", col)
    if key in _mats: return _mats[key]
    m, nt, b = _new(f"paint_{col}")
    v = _coords(nt, (14, 14, 14))
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 3; ns.inputs["Detail"].default_value = 4
    nt.links.new(v, ns.inputs["Vector"])
    base = P(col)
    nt.links.new(_mix(nt, ns.outputs["Fac"], _scale(base, 0.9), _scale(base, 1.06)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.08
    _mats[key] = m; return m

def fabric(col, weave=38.0, fuzz=0.9, pile=False, quilt=False):
    key = ("fab", col, weave, pile, quilt)
    if key in _mats: return _mats[key]
    m, nt, b = _new(f"fabric_{col}{'_q' if quilt else ''}")
    v = _coords(nt, (weave, weave, weave))
    br = nt.nodes.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.08; br.inputs["Brick Width"].default_value = 0.5; br.inputs["Row Height"].default_value = 0.25
    nt.links.new(v, br.inputs["Vector"])
    v2 = _coords(nt, (2.5, 2.5, 2.5))
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 2.0; ns.inputs["Detail"].default_value = 6
    nt.links.new(v2, ns.inputs["Vector"])
    base = P(col)
    nt.links.new(_mix(nt, ns.outputs["Fac"], _scale(base, 0.82), _scale(base, 1.1)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    b.inputs["Sheen Weight"].default_value = fuzz; b.inputs["Sheen Roughness"].default_value = 0.3
    b.inputs["Sheen Tint"].default_value = (1, 0.95, 0.9, 1)
    n = _bump(nt, br.outputs["Fac"], 0.35 if pile else 0.18, 0.004)
    if quilt:   # diamond quilting stitches
        vq = _coords(nt, (5, 5, 5))
        w1 = nt.nodes.new("ShaderNodeTexWave"); w1.bands_direction = 'DIAGONAL'; w1.inputs["Scale"].default_value = 1.0
        nt.links.new(vq, w1.inputs["Vector"])
        sep = nt.nodes.new("ShaderNodeVectorRotate"); sep.rotation_type = 'Z_AXIS'; sep.inputs["Angle"].default_value = math.pi / 2
        nt.links.new(vq, sep.inputs["Vector"])
        w2 = nt.nodes.new("ShaderNodeTexWave"); w2.bands_direction = 'DIAGONAL'; w2.inputs["Scale"].default_value = 1.0
        nt.links.new(sep.outputs["Vector"], w2.inputs["Vector"])
        mn = nt.nodes.new("ShaderNodeMath"); mn.operation = 'MINIMUM'
        nt.links.new(w1.outputs["Fac"], mn.inputs[0]); nt.links.new(w2.outputs["Fac"], mn.inputs[1])
        n = _bump(nt, mn.outputs["Value"], 0.6, 0.02, normal=n)
    nt.links.new(n, b.inputs["Normal"])
    _mats[key] = m; return m

def plastic(col, rough=0.28, coat=0.3):
    key = ("plastic", col)
    if key in _mats: return _mats[key]
    m, nt, b = _new(f"plastic_{col}")
    b.inputs["Base Color"].default_value = P(col); b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Subsurface Weight"].default_value = 0.08
    _mats[key] = m; return m

def metal(col="brass", rough=0.25):
    key = ("metal", col)
    if key in _mats: return _mats[key]
    m, nt, b = _new(f"metal_{col}")
    b.inputs["Base Color"].default_value = P(col); b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = rough
    _mats[key] = m; return m

def ceramic(col="terracotta", glaze=0.5):
    key = ("cer", col)
    if key in _mats: return _mats[key]
    m, nt, b = _new(f"ceramic_{col}")
    v = _coords(nt, (6, 6, 6))
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 4; ns.inputs["Detail"].default_value = 6
    nt.links.new(v, ns.inputs["Vector"])
    base = P(col)
    nt.links.new(_mix(nt, ns.outputs["Fac"], _scale(base, 0.85), _scale(base, 1.08)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.45; b.inputs["Coat Weight"].default_value = glaze
    nt.links.new(_bump(nt, ns.outputs["Fac"], 0.05), b.inputs["Normal"])
    _mats[key] = m; return m

def plant(col="green"):
    key = ("plant", col)
    if key in _mats: return _mats[key]
    m, nt, b = _new(f"plant_{col}")
    v = _coords(nt, (10, 10, 3))
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 2.0
    nt.links.new(v, vo.inputs["Vector"])
    base = P(col)
    nt.links.new(_mix(nt, vo.outputs["Distance"], _scale(base, 1.15), _scale(base, 0.72)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.4; b.inputs["Coat Weight"].default_value = 0.3
    b.inputs["Subsurface Weight"].default_value = 0.3; b.inputs["Subsurface Radius"].default_value = (0.15, 0.4, 0.08)
    nt.links.new(_bump(nt, vo.outputs["Distance"], 0.15), b.inputs["Normal"])
    _mats[key] = m; return m

def soil():
    if "soil" in _mats: return _mats["soil"]
    m, nt, b = _new("soil")
    v = _coords(nt, (30, 30, 30))
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 3; ns.inputs["Detail"].default_value = 10
    nt.links.new(v, ns.inputs["Vector"])
    nt.links.new(_mix(nt, ns.outputs["Fac"], C("#3b2414"), C("#6b4426")), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 1.0
    nt.links.new(_bump(nt, ns.outputs["Fac"], 0.8), b.inputs["Normal"])
    _mats["soil"] = m; return m

def paper(col="cream", lines_axis="Z", lines=70.0):
    key = ("paper", col, lines_axis, lines)
    if key in _mats: return _mats[key]
    m, nt, b = _new(f"paper_{col}")
    v = _coords(nt, (1, 1, 1))
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.bands_direction = lines_axis; wv.inputs["Scale"].default_value = lines
    nt.links.new(v, wv.inputs["Vector"])
    base = P(col)
    nt.links.new(_mix(nt, wv.outputs["Fac"], _scale(base, 0.86), base), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.75
    nt.links.new(_bump(nt, wv.outputs["Fac"], 0.25, 0.003), b.inputs["Normal"])
    _mats[key] = m; return m

def glow_shade(col="cream", glow="#ffb35c", power=2.5):
    key = ("shade", col, glow)
    if key in _mats: return _mats[key]
    m, nt, b = _new("lampshade")
    v = _coords(nt, (60, 60, 60))
    br = nt.nodes.new("ShaderNodeTexBrick"); br.inputs["Mortar Size"].default_value = 0.06
    nt.links.new(v, br.inputs["Vector"])
    b.inputs["Base Color"].default_value = P(col); b.inputs["Roughness"].default_value = 0.9
    b.inputs["Emission Color"].default_value = C(glow); b.inputs["Emission Strength"].default_value = power
    b.inputs["Transmission Weight"].default_value = 0.3
    nt.links.new(_bump(nt, br.outputs["Fac"], 0.15, 0.003), b.inputs["Normal"])
    _mats[key] = m; return m

def glass():
    if "glass" in _mats: return _mats["glass"]
    m, nt, b = _new("glass")
    b.inputs["Base Color"].default_value = (1, 1, 1, 1); b.inputs["Roughness"].default_value = 0.02
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.45
    _mats["glass"] = m; return m

def image_mat(path, name, rough=0.6, coat=0.0, emit=0.0):
    key = ("img", path)
    if key in _mats: return _mats[key]
    m, nt, b = _new(name)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(path); tex.extension = 'CLIP'
    tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    if emit > 0:
        nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    _mats[key] = m; return m

def uv_plane(name, sx, sy, mat, center=(0, 0, 0), rot=(0, 0, 0)):
    bm = bmesh.new()
    vs = [bm.verts.new((x * sx / 2, y * sy / 2, 0)) for (x, y) in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = c
    ob = obj_from_bm(name, bm, mat, smooth=False)
    ob.location = center; ob.rotation_euler = rot
    return ob

# ───────────────────────── studio ─────────────────────────
def studio(res=800, samples=128):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 8
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.view_settings.view_transform = 'Standard'     # keeps the saturated toy colours (AgX turns them pastel)
    sc.view_settings.exposure = -0.35
    try: sc.view_settings.look = 'Medium High Contrast'
    except Exception: pass
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.32, 0.36, 0.55, 1); bg.inputs["Strength"].default_value = 0.22
    bm = bmesh.new()
    pts = [(y, 0.0) for y in [-10, -6, -3, -1, 0]] + [(3 * math.sin(a), 3 * (1 - math.cos(a))) for a in [i * math.pi / 2 / 10 for i in range(1, 11)]] + [(3, z) for z in (5, 8, 12)]
    rows = [[bm.verts.new((x, y, z)) for (y, z) in pts] for x in (-14, 14)]
    for j in range(len(pts) - 1):
        bm.faces.new((rows[0][j], rows[1][j], rows[1][j + 1], rows[0][j + 1]))
    m, nt, b = _new("backdrop")
    b.inputs["Base Color"].default_value = C("#1d1f3a"); b.inputs["Roughness"].default_value = 0.75
    cyc = obj_from_bm("cyc", bm, m, sharp_angle=89)
    def area(name, loc, size, energy, col, tgt=(0, 0, 0.7)):
        l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = col
        o = link(bpy.data.objects.new(name, l)); o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area("key", (-3.0, -3.5, 4.6), 1.8, 1200, (1.0, 0.83, 0.64))
    area("fill", (4.4, -2.8, 1.5), 5.0, 240, (0.55, 0.7, 1.0))
    area("rim", (1.4, 3.8, 3.6), 1.4, 1700, (1.0, 0.66, 0.4))
    area("kick", (-4.0, 2.5, 1.0), 2.0, 380, (0.85, 0.55, 1.0))

def bounds(obs):
    """World-space bounds from the evaluated vertices (curve bound boxes are unreliable)."""
    import numpy as np
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    lo = Vector((1e9,) * 3); hi = -lo
    for o in obs:
        if o.type not in ('MESH', 'CURVE'): continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        if me is not None and len(me.vertices):
            co = np.empty(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            mw = np.array(o.matrix_world)
            w = co @ mw[:3, :3].T + mw[:3, 3]
            lo = Vector(np.minimum(np.array(lo), w.min(0))); hi = Vector(np.maximum(np.array(hi), w.max(0)))
        ev.to_mesh_clear()
    return lo, hi

def frame_and_render(path, objs=None, lens=70, view=(-0.62, -1.0, 0.55), fill=3.2):
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    obs = objs or [o for o in sc.objects if o.type in ('MESH', 'CURVE') and o.name != "cyc"]
    lo, hi = bounds(obs)
    ctr = (lo + hi) / 2; rad = (hi - lo).length / 2
    cam = link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))); sc.camera = cam
    cam.data.lens = lens
    d = Vector(view).normalized()
    cam.location = ctr + d * rad * fill
    cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 5.6; cam.data.dof.focus_distance = (ctr - cam.location).length
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

def normalize(objs, target=2.0):
    """Scale the whole model (via a root empty) so its largest side is `target` and it sits on the floor."""
    allobs = [o for o in bpy.context.scene.objects if o.type in ('MESH', 'CURVE')]
    lo, hi = bounds(allobs)
    s = target / max(hi - lo)
    root = link(bpy.data.objects.new("ROOT", None))
    for o in objs:
        if o.parent is None: o.parent = root
    root.scale = (s, s, s)
    root.location = (-(lo.x + hi.x) / 2 * s, -(lo.y + hi.y) / 2 * s, -lo.z * s)
    bpy.context.view_layer.update()
    return root
