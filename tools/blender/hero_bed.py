"""«صُغير» — ONE hero model with every detail: the boy's bed.
Run:  python tools/blender/hero_bed.py <out_dir>
Wood frame (carved moon & stars headboard with a warm glow behind, moulded rails, turned posts, bolt covers, slats,
worn edges, grain, scratches), ticking mattress with tufts, cloth-simulated quilt with a kid's print and stitched
quilting, chunky knit throw with pom-poms, ruffled pillow, a plush slime toy, and a small room set for context."""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero_lib import C, P, link, obj_from_bm, mod, rbox, lathe, pillow, pipe, uv_plane

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
TEX = os.path.join(OUT, "tex"); os.makedirs(TEX, exist_ok=True)
FAST = "--fast" in sys.argv
R = random.Random(5)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ═════════════════════════ textures (PIL) ═════════════════════════
from PIL import Image, ImageDraw, ImageFilter

def star_pts(cx, cy, r1, r2, n=5, rot=-math.pi / 2):
    return [(cx + math.cos(rot + k * math.pi / n) * (r1 if k % 2 == 0 else r2), cy + math.sin(rot + k * math.pi / n) * (r1 if k % 2 == 0 else r2)) for k in range(2 * n)]

def quilt_textures():
    S = 2048; cell = 256
    col = Image.new("RGB", (S, S), (24, 52, 110)); d = ImageDraw.Draw(col)
    bump = Image.new("L", (S, S), 128); db = ImageDraw.Draw(bump)
    rr = random.Random(3)
    # puffy quilt cells (bump): bright centre, dark stitched edges
    for cy in range(0, S, cell):
        for cx in range(0, S, cell):
            for k in range(16, 0, -1):
                g = int(110 + 120 * (1 - k / 16) ** 0.6)
                m = cell / 2 * k / 16
                db.rounded_rectangle([cx + cell / 2 - m, cy + cell / 2 - m, cx + cell / 2 + m, cy + cell / 2 + m], radius=m * 0.6, fill=g)
    # print: stars, moons, dots, little slimes
    for _ in range(170):
        x, y = rr.uniform(0, S), rr.uniform(0, S); r = rr.uniform(10, 26)
        d.polygon(star_pts(x, y, r, r * 0.45, rot=rr.uniform(0, 6)), fill=(255, 205, 60))
    for _ in range(26):
        x, y = rr.uniform(0, S), rr.uniform(0, S); r = rr.uniform(26, 40)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 236, 170)); d.ellipse([x - r * 0.55, y - r * 1.05, x + r * 1.35, y + r * 0.8], fill=(24, 52, 110))
    for _ in range(600):
        x, y = rr.uniform(0, S), rr.uniform(0, S); d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(120, 170, 240))
    for _ in range(22):   # tiny slimes
        x, y = rr.uniform(0, S), rr.uniform(0, S); r = rr.uniform(26, 34)
        d.ellipse([x - r, y - r * 0.8, x + r, y + r * 0.7], fill=(40, 210, 185))
        d.ellipse([x - r * 0.55, y - r * 0.45, x - r * 0.12, y + r * 0.02], fill="white"); d.ellipse([x + r * 0.12, y - r * 0.45, x + r * 0.55, y + r * 0.02], fill="white")
        d.ellipse([x - r * 0.42, y - r * 0.3, x - r * 0.22, y - r * 0.05], fill="black"); d.ellipse([x + r * 0.22, y - r * 0.3, x + r * 0.42, y - r * 0.05], fill="black")
    # stitched quilting lines (thread colour on the print, grooves in the bump)
    for k in range(0, S + 1, cell):
        for t in range(0, S, 22):
            d.line([(k, t), (k, t + 12)], fill=(250, 225, 160), width=4); d.line([(t, k), (t + 12, k)], fill=(250, 225, 160), width=4)
            db.line([(k, t - 6), (k, t + 18)], fill=40, width=10); db.line([(t - 6, k), (t + 18, k)], fill=40, width=10)
    # satin border band
    bw = 120
    for (x0, y0, x1, y1) in ((0, 0, S, bw), (0, S - bw, S, S), (0, 0, bw, S), (S - bw, 0, S, S)):
        d.rectangle([x0, y0, x1, y1], fill=(242, 160, 50)); db.rectangle([x0, y0, x1, y1], fill=170)
    col = col.filter(ImageFilter.GaussianBlur(1.0)); bump = bump.filter(ImageFilter.GaussianBlur(3))
    a = os.path.join(TEX, "quilt_col.png"); b = os.path.join(TEX, "quilt_bump.png"); col.save(a); bump.save(b); return a, b

def knit_textures():
    S = 1024; col = Image.new("RGB", (S, S), (168, 62, 40)); bump = Image.new("L", (S, S), 40)
    d = ImageDraw.Draw(col); db = ImageDraw.Draw(bump); w, h = 32, 40
    for j in range(0, S // h + 1):
        for i in range(0, S // w + 1):
            x, y = i * w, j * h; sh = (i * 7 + j * 13) % 9
            base = (236 - sh, 108 - sh, 72 - sh // 2)
            for side in (-1, 1):   # a "V" of two plump loops
                pts = [(x + w / 2, y + h), (x + w / 2 + side * w * 0.5, y + h * 0.15), (x + w / 2 + side * w * 0.2, y), (x + w / 2, y + h * 0.75)]
                d.polygon(pts, fill=base); db.polygon(pts, fill=200)
                db.line([(x + w / 2 + side * w * 0.42, y + h * 0.2), (x + w / 2 + side * w * 0.08, y + h * 0.9)], fill=255, width=5)
    col = col.filter(ImageFilter.GaussianBlur(1.2)); bump = bump.filter(ImageFilter.GaussianBlur(2.5))
    a = os.path.join(TEX, "knit_col.png"); b = os.path.join(TEX, "knit_bump.png"); col.save(a); bump.save(b); return a, b

def small_print(bg, fg, name, kind="stars"):
    S = 1024; im = Image.new("RGB", (S, S), bg); d = ImageDraw.Draw(im); rr = random.Random(len(name))
    if kind == "stars":
        for j in range(0, S, 64):
            for i in range(0, S, 64):
                x = i + (32 if (j // 64) % 2 else 0); d.polygon(star_pts(x, j + 32, 13, 6), fill=fg)
    elif kind == "gingham":
        for k in range(0, S, 48):
            d.rectangle([k, 0, k + 24, S], fill=fg); d.rectangle([0, k, S, k + 24], fill=fg)
        for j in range(0, S, 48):
            for i in range(0, S, 48): d.rectangle([i, j, i + 24, j + 24], fill=tuple(int(c * 0.82) for c in fg))
    elif kind == "ticking":
        for k in range(0, S, 64):
            d.rectangle([k, 0, k + 14, S], fill=fg); d.rectangle([k + 24, 0, k + 28, S], fill=fg)
    elif kind == "wallpaper":
        for j in range(0, S, 128):
            for i in range(0, S, 128):
                x = i + (64 if (j // 128) % 2 else 0)
                d.polygon(star_pts(x, j + 64, 14, 6), fill=fg)
                d.ellipse([x + 40, j + 20, x + 48, j + 28], fill=fg)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    p = os.path.join(TEX, name + ".png"); im.save(p); return p

# ═════════════════════════ materials ═════════════════════════
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n

def newmat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]

def ramp(nt, fac, stops):
    r = N(nt, "ShaderNodeValToRGB"); el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], stops[0][1]; el[1].position, el[1].color = stops[-1][0], stops[-1][1]
    for pos, c in stops[1:-1]: e = el.new(pos); e.color = c
    nt.links.new(fac, r.inputs["Fac"]); return r.outputs["Color"]

_W = {}
def wood(axis="X", tint=1.0, name="oak"):
    key = (axis, tint, name)
    if key in _W: return _W[key]
    m, nt, b = newmat(f"wood_{name}_{axis}"); L = nt.links.new
    tc = N(nt, "ShaderNodeTexCoord"); mp = N(nt, "ShaderNodeMapping")
    stretch = {"X": (0.12, 1, 1), "Y": (1, 0.12, 1), "Z": (1, 1, 0.12)}[axis]
    mp.inputs["Scale"].default_value = tuple(s * 14 for s in stretch); L(tc.outputs["Object"], mp.inputs["Vector"])
    oi = N(nt, "ShaderNodeObjectInfo"); off = N(nt, "ShaderNodeVectorMath", operation='MULTIPLY'); off.inputs[1].default_value = (13.0, 7.0, 3.0)
    L(oi.outputs["Random"], off.inputs[0])
    mo = N(nt, "ShaderNodeVectorMath", operation='ADD'); L(mp.outputs["Vector"], mo.inputs[0]); L(off.outputs["Vector"], mo.inputs[1])
    dist = N(nt, "ShaderNodeTexNoise", Scale=0.5, Detail=3.0); L(mo.outputs["Vector"], dist.inputs["Vector"])
    vm = N(nt, "ShaderNodeVectorMath", operation='ADD'); L(mo.outputs["Vector"], vm.inputs[0]); L(dist.outputs["Color"], vm.inputs[1])
    grain = N(nt, "ShaderNodeTexWave", wave_type='BANDS', bands_direction={"X": 'Z', "Y": 'X', "Z": 'X'}[axis], Scale=1.0, Distortion=0.7, Detail=3.0)
    L(vm.outputs["Vector"], grain.inputs["Vector"])
    pores = N(nt, "ShaderNodeTexNoise", Scale=60.0, Detail=2.0); L(mp.outputs["Vector"], pores.inputs["Vector"])
    gcol = ramp(nt, grain.outputs["Fac"], [(0.0, C("#7a3f1c", tint)), (0.45, C("#a8632c", tint)), (0.75, C("#bf7c3e", tint)), (1.0, C("#8f5026", tint))])
    pm = N(nt, "ShaderNodeMix", data_type='RGBA', blend_type='MULTIPLY'); pm.inputs[0].default_value = 0.25
    pv = N(nt, "ShaderNodeMapRange"); pv.inputs["To Min"].default_value = 0.8; pv.inputs["To Max"].default_value = 1.12; L(oi.outputs["Random"], pv.inputs["Value"])
    vb = N(nt, "ShaderNodeVectorMath", operation='SCALE'); L(gcol, vb.inputs[0]); L(pv.outputs["Result"], vb.inputs["Scale"])
    L(vb.outputs["Vector"], pm.inputs[6]); L(pores.outputs["Color"], pm.inputs[7])
    # worn edges (bevel normal vs true normal) and dirt in cavities (AO)
    geo = N(nt, "ShaderNodeNewGeometry"); bev = N(nt, "ShaderNodeBevel", samples=6); bev.inputs["Radius"].default_value = 0.008
    dot = N(nt, "ShaderNodeVectorMath", operation='DOT_PRODUCT'); L(geo.outputs["Normal"], dot.inputs[0]); L(bev.outputs["Normal"], dot.inputs[1])
    edge = N(nt, "ShaderNodeMapRange"); edge.inputs["From Min"].default_value = 0.97; edge.inputs["From Max"].default_value = 0.999
    edge.inputs["To Min"].default_value = 1.0; edge.inputs["To Max"].default_value = 0.0; L(dot.outputs["Value"], edge.inputs["Value"])
    wear = N(nt, "ShaderNodeMix", data_type='RGBA'); L(edge.outputs["Result"], wear.inputs[0]); L(pm.outputs[2], wear.inputs[6]); wear.inputs[7].default_value = C("#d9a86a", tint)
    ao = N(nt, "ShaderNodeAmbientOcclusion", samples=8, only_local=True); ao.inputs["Distance"].default_value = 0.06
    dirt = N(nt, "ShaderNodeMix", data_type='RGBA', blend_type='MULTIPLY'); dirt.inputs[0].default_value = 0.65
    L(wear.outputs[2], dirt.inputs[6]); L(ao.outputs["Color"], dirt.inputs[7])
    L(dirt.outputs[2], b.inputs["Base Color"])
    # scratches
    smp = N(nt, "ShaderNodeMapping"); smp.inputs["Scale"].default_value = (3, 90, 3); smp.inputs["Rotation"].default_value = (0, 0, 0.5)
    L(tc.outputs["Object"], smp.inputs["Vector"])
    scr = N(nt, "ShaderNodeTexNoise", Scale=4.0, Detail=1.0); L(smp.outputs["Vector"], scr.inputs["Vector"])
    scm = N(nt, "ShaderNodeMapRange"); scm.inputs["From Min"].default_value = 0.7; scm.inputs["From Max"].default_value = 0.74; L(scr.outputs["Fac"], scm.inputs["Value"])
    rough = N(nt, "ShaderNodeMapRange"); rough.inputs["To Min"].default_value = 0.62; rough.inputs["To Max"].default_value = 0.9
    L(scm.outputs["Result"], rough.inputs["Value"]); L(rough.outputs["Result"], b.inputs["Roughness"])
    b.inputs["Coat Weight"].default_value = 0.04; b.inputs["Coat Roughness"].default_value = 0.5
    hsum = N(nt, "ShaderNodeMath", operation='SUBTRACT'); L(grain.outputs["Fac"], hsum.inputs[0]); L(scm.outputs["Result"], hsum.inputs[1])
    bp = N(nt, "ShaderNodeBump", Strength=0.12, Distance=0.002); L(hsum.outputs["Value"], bp.inputs["Height"])
    bp2 = N(nt, "ShaderNodeBump", Strength=0.15, Distance=0.001); L(pores.outputs["Fac"], bp2.inputs["Height"]); L(bp.outputs["Normal"], bp2.inputs["Normal"])
    L(bev.outputs["Normal"], bp.inputs["Normal"])
    L(bp2.outputs["Normal"], b.inputs["Normal"])
    _W[key] = m; return m

def printed(name, img, bump_img=None, uv_scale=1.0, sheen=0.6, rough=0.85, bump_str=0.6, weave=400.0, disp=0.0):
    m, nt, b = newmat(name); L = nt.links.new
    tc = N(nt, "ShaderNodeTexCoord"); mp = N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (uv_scale, uv_scale, 1) if not isinstance(uv_scale, tuple) else (*uv_scale, 1)
    L(tc.outputs["UV"], mp.inputs["Vector"])
    t = N(nt, "ShaderNodeTexImage"); t.image = bpy.data.images.load(img); L(mp.outputs["Vector"], t.inputs["Vector"])
    L(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Sheen Roughness"].default_value = 0.5
    L(t.outputs["Color"], b.inputs["Sheen Tint"])
    wv = N(nt, "ShaderNodeTexBrick", Scale=weave, **{"Mortar Size": 0.1}); L(tc.outputs["UV"], wv.inputs["Vector"])
    nrm = N(nt, "ShaderNodeBump", Strength=0.25, Distance=0.0015); L(wv.outputs["Fac"], nrm.inputs["Height"])
    if bump_img:
        tb = N(nt, "ShaderNodeTexImage"); tb.image = bpy.data.images.load(bump_img); tb.image.colorspace_settings.name = 'Non-Color'
        L(mp.outputs["Vector"], tb.inputs["Vector"])
        b2 = N(nt, "ShaderNodeBump", Strength=bump_str, Distance=0.02); L(tb.outputs["Color"], b2.inputs["Height"]); L(nrm.outputs["Normal"], b2.inputs["Normal"])
        L(b2.outputs["Normal"], b.inputs["Normal"])
        if disp > 0:
            dn = N(nt, "ShaderNodeDisplacement", Scale=disp, Midlevel=0.5); L(tb.outputs["Color"], dn.inputs["Height"])
            L(dn.outputs["Displacement"], nt.nodes["Material Output"].inputs["Displacement"])
            m.displacement_method = 'BOTH'
    else:
        L(nrm.outputs["Normal"], b.inputs["Normal"])
    return m

def simple(name, col, rough=0.6, metal=0.0, coat=0.0, emit=None, emit_s=0.0, sheen=0.0):
    m, nt, b = newmat(name)
    b.inputs["Base Color"].default_value = C(col); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Sheen Weight"].default_value = sheen
    if emit: b.inputs["Emission Color"].default_value = C(emit); b.inputs["Emission Strength"].default_value = emit_s
    return m

def grid_uv(name, sx, sy, nx, ny, z, mat, center=(0, 0), jitter=0.0):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); g = []
    for j in range(ny + 1):
        g.append([bm.verts.new((center[0] - sx / 2 + sx * i / nx, center[1] - sy / 2 + sy * j / ny,
                                z + jitter * noise.noise(Vector((i * 0.15, j * 0.15, 7.0))))) for i in range(nx + 1)])
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
            for l, (a, c) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = ((i + a) / nx, (j + c) / ny)
    ob = obj_from_bm(name, bm, mat, sharp_angle=89)
    return ob

# ═════════════════════════ the bed ═════════════════════════
W, Lb = 1.05, 2.05          # mattress footprint
TOP = 0.56                  # mattress top
parts = []
wz, wx, wy = wood("Z"), wood("X"), wood("Y")
brass = simple("brass", "#d9a441", 0.28, 1.0)

def post(x, y, h):
    ps = [rbox("post", (0.1, 0.1, h * 0.62), (x, y, h * 0.31), wz, r=0.012, segs=2)]
    # turned upper section + carved finial
    ps.append(lathe("turn", [(0.0, h * 0.62), (0.058, h * 0.62), (0.06, h * 0.635), (0.04, h * 0.66), (0.052, h * 0.72), (0.036, h * 0.8),
                              (0.04, h * 0.86), (0.058, h * 0.9), (0.04, h * 0.93), (0.062, h * 0.97), (0.05, h * 1.0), (0.0, h * 1.0)], wz, segs=32, center=(x, y, 0)))
    ps.append(lathe("finial", [(0, 0), (0.025, 0), (0.06, 0.05), (0.065, 0.08), (0.05, 0.12), (0.02, 0.15), (0.012, 0.17), (0.02, 0.185), (0, 0.2)], wz, segs=32, center=(x, y, h)))
    for zz in (0.18, h * 0.45):   # bolt covers
        ps.append(lathe("bolt", [(0, 0), (0.018, 0), (0.02, 0.006), (0.012, 0.014), (0, 0.016)], brass, segs=16, center=(x, y - 0.051, zz), rot=(math.pi / 2, 0, 0)))
    ps.append(lathe("felt", [(0, -0.012), (0.045, -0.012), (0.045, 0.0), (0, 0.0)], simple("felt", "#4a3b33", 1.0), segs=16, center=(x, y, 0.012)))
    return ps

def moulded_rail(name, w, z, y, depth=0.09, hgt=0.1):
    """Top rail with a classic moulding profile swept along X."""
    prof = [(-depth / 2, 0), (depth / 2, 0), (depth / 2, hgt * 0.55), (depth / 2 + 0.012, hgt * 0.62), (depth / 2 + 0.012, hgt * 0.75), (depth / 2 - 0.005, hgt * 0.82),
            (depth / 2 - 0.01, hgt), (-depth / 2 + 0.01, hgt), (-depth / 2 + 0.005, hgt * 0.82), (-depth / 2 - 0.012, hgt * 0.75), (-depth / 2 - 0.012, hgt * 0.62), (-depth / 2, hgt * 0.55)]
    bm = bmesh.new(); rings = []
    for x in (-w / 2, w / 2):
        rings.append([bm.verts.new((x, y + py, z + pz)) for (py, pz) in prof])
    n = len(prof)
    for i in range(n): bm.faces.new((rings[0][i], rings[0][(i + 1) % n], rings[1][(i + 1) % n], rings[1][i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = obj_from_bm(name, bm, wx, sharp_angle=30); mod(ob, 'BEVEL', width=0.004, segments=2, limit_method='ANGLE')
    return ob

# headboard: posts, moulded top rail, panel with moon & star cut-outs glowing from behind
HB = 1.3; yb = Lb / 2 + 0.06
for sx in (-1, 1): parts += post(sx * (W / 2 + 0.06), yb, HB)
parts.append(moulded_rail("hb_rail", W + 0.12, HB * 0.86, yb, 0.11, 0.11))
parts.append(rbox("hb_low", (W + 0.02, 0.07, 0.1), (0, yb, 0.42), wx, r=0.012))
panel = rbox("hb_panel", (W + 0.02, 0.035, HB * 0.86 - 0.47), (0, yb, (HB * 0.86 + 0.47) / 2), wood("X", 1.05, "panel"), r=0.01)
cut = []
bm = bmesh.new()
def prism(pts2d, y0, y1):
    vs0 = [bm.verts.new((x, y0, z)) for x, z in pts2d]; vs1 = [bm.verts.new((x, y1, z)) for x, z in pts2d]
    bm.faces.new(vs0); bm.faces.new(list(reversed(vs1)))
    for i in range(len(pts2d)): bm.faces.new((vs0[i], vs0[(i + 1) % len(pts2d)], vs1[(i + 1) % len(pts2d)], vs1[i]))
cz = HB * 0.86 - 0.2        # cut-outs sit high so the pillow never hides them
moon = [(math.cos(a) * 0.13, cz + math.sin(a) * 0.13) for a in [i * 2 * math.pi / 40 for i in range(40)]]
inner = [(0.06 + math.cos(a) * 0.11, cz + 0.04 + math.sin(a) * 0.11) for a in [i * 2 * math.pi / 40 for i in range(40)]]
# crescent = circle minus offset circle, approximated by sampling
cres = []
for a in [i * 2 * math.pi / 64 for i in range(64)]:
    p = (math.cos(a) * 0.13, math.sin(a) * 0.13)
    if (p[0] - 0.06) ** 2 + (p[1] - 0.04) ** 2 > 0.11 ** 2: cres.append((p[0], cz + p[1]))
for a in [i * 2 * math.pi / 64 for i in range(64)][::-1]:
    p = (0.06 + math.cos(a) * 0.11, 0.04 + math.sin(a) * 0.11)
    if p[0] ** 2 + p[1] ** 2 < 0.13 ** 2: cres.append((p[0], cz + p[1]))
prism(cres, yb - 0.05, yb + 0.05)
for (sx_, sz_, r_) in ((-0.32, 0.08, 0.06), (0.3, 0.1, 0.05), (-0.2, -0.1, 0.035), (0.38, -0.08, 0.04), (0.18, 0.14, 0.028), (-0.4, -0.02, 0.03)):
    prism([(x, z) for (x, z) in star_pts(sx_, cz + sz_, r_, r_ * 0.45, rot=math.pi / 2)], yb - 0.05, yb + 0.05)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
cutter = obj_from_bm("cutter", bm, None, smooth=False)
bo = panel.modifiers.new("cut", 'BOOLEAN'); bo.object = cutter; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
cutter.hide_render = True; cutter.hide_viewport = True
parts.append(panel)
glow = rbox("hb_glow", (W - 0.1, 0.01, HB * 0.86 - 0.5), (0, yb + 0.03, (HB * 0.86 + 0.47) / 2), simple("glow", "#ffcf6e", 0.9, emit="#ffb347", emit_s=6.0), r=0.003)
parts.append(glow)

# footboard: lower posts, moulded rail, round spindles
FB = 0.78; yf = -Lb / 2 - 0.06
for sx in (-1, 1): parts += post(sx * (W / 2 + 0.06), yf, FB)
parts.append(moulded_rail("fb_rail", W + 0.12, FB * 0.84, yf, 0.1, 0.1))
parts.append(rbox("fb_low", (W + 0.02, 0.07, 0.09), (0, yf, 0.4), wx, r=0.012))
for k in range(7):
    x = -W / 2 + W * (k + 1) / 8
    parts.append(lathe("spindle", [(0, 0.44), (0.02, 0.44), (0.024, 0.455), (0.016, 0.475), (0.019, 0.51), (0.027, 0.55), (0.019, 0.59), (0.015, 0.615), (0.024, 0.64), (0.02, FB * 0.84), (0, FB * 0.84)],
                       wz, segs=20, center=(x, yf, 0)))
# side rails + slats
for sx in (-1, 1):
    parts.append(rbox("side", (0.045, Lb + 0.06, 0.17), (sx * (W / 2 + 0.03), 0, 0.32), wy, r=0.01))
for k in range(12):
    parts.append(rbox("slat", (W - 0.02, 0.07, 0.02), (0, -Lb / 2 + 0.1 + k * (Lb - 0.2) / 11, 0.33), wood("X", 0.9, "pine"), r=0.005))

# mattress: ticking stripes, piping, tufted buttons
tick = printed("ticking", small_print((246, 242, 232), (70, 105, 170), "ticking", "ticking"), sheen=0.3, rough=0.8, weave=600)
mat = pillow("mattress", W, Lb, 0.2, tick, (0, 0, TOP - 0.1), p=10, wrinkle=0.003, bulge=0.015, res=60, pipe_mat=simple("piping", "#3f5fa8", 0.7, sheen=0.5))
# UVs for the ticking: project from top
me = mat.data; uvl = me.uv_layers.new(name="UV")
for poly in me.polygons:
    for li in poly.loop_indices:
        v = me.vertices[me.loops[li].vertex_index].co
        uvl.data[li].uv = (v.x * 2.0 + v.z * 1.5, v.y * 2.0)
for x in (-0.3, 0.0, 0.3):
    for y in [-0.8 + 0.32 * k for k in range(6)]:
        parts.append(lathe("tuft", [(0, 0), (0.018, 0), (0.016, 0.008), (0, 0.01)], simple("tuftb", "#3f5fa8", 0.6), segs=12, center=(x, y, TOP - 0.004)))
parts.append(mat)

# ═════════════════════════ cloth: quilt + knit throw ═════════════════════════
qa, qb = quilt_textures(); ka, kb = knit_textures()
quilt_m = printed("quilt", qa, qb, 1.0, sheen=0.5, rough=0.88, bump_str=0.9, weave=900)
knit_m = printed("knit", ka, kb, (5.5, 1.6), sheen=0.35, rough=0.95, bump_str=1.0, weave=1)
yarn = simple("yarn", "#f0603c", 0.95, sheen=0.6)

pillow_m = printed("pillowcase", small_print((250, 244, 228), (242, 165, 50), "pillow_stars", "stars"), sheen=0.5, rough=0.85, weave=700)
pil = pillow("pillow", 0.72, 0.42, 0.2, pillow_m, (0, Lb / 2 - 0.3, TOP + 0.1), p=2.4, wrinkle=0.025, seed=4, res=56, rot=(math.radians(14), 0, math.radians(3)))
me = pil.data; uvl = me.uv_layers.new(name="UV")
for poly in me.polygons:
    for li in poly.loop_indices:
        v = me.vertices[me.loops[li].vertex_index].co; uvl.data[li].uv = (v.x * 1.4, v.y * 1.4 + v.z)
# ruffle frill around the pillow seam
ging = printed("gingham", small_print((255, 255, 255), (238, 98, 82), "gingham", "gingham"), sheen=0.4, rough=0.85, weave=700)
bm = bmesh.new(); uv = bm.loops.layers.uv.new(); n = 220; ring_in, ring_out = [], []
for k in range(n):
    t = k / n * 4
    if t < 1: u, v = -1 + 2 * t, -1
    elif t < 2: u, v = 1, -1 + 2 * (t - 1)
    elif t < 3: u, v = 1 - 2 * (t - 2), 1
    else: u, v = -1, 1 - 2 * (t - 3)
    p = Vector((u * 0.36, v * 0.21, 0)); out = Vector((u, v * 1.7, 0)).normalized()
    wav = 0.018 * math.sin(k * 1.9)
    ring_in.append(bm.verts.new(p)); ring_out.append(bm.verts.new(p + out * 0.06 + Vector((0, 0, wav))))
for k in range(n):
    f = bm.faces.new((ring_in[k], ring_in[(k + 1) % n], ring_out[(k + 1) % n], ring_out[k]))
    for l, c in zip(f.loops, ((k / 30, 0), ((k + 1) / 30, 0), ((k + 1) / 30, 1), (k / 30, 1))): l[uv].uv = c
fr = obj_from_bm("ruffle", bm, ging, sharp_angle=89); mod(fr, 'SOLIDIFY', thickness=0.004); mod(fr, 'SUBSURF', levels=1, render_levels=2)
fr.parent = pil
parts.append(pil)

# collision bodies for the cloth
for o in (mat, pil):
    mod(o, 'COLLISION'); o.collision.thickness_outer = 0.006; o.collision.cloth_friction = 8
for o in bpy.context.scene.objects:
    if o.type == 'MESH' and o.name.startswith(("post", "fb_rail", "hb_rail", "side")):
        mod(o, 'COLLISION'); o.collision.thickness_outer = 0.006

def cloth(name, sx, sy, center, z, mat_, frames, res, mass=0.3, bend=0.6, pin_top=False, grow=0.0):
    ob = grid_uv(name, sx, sy, res[0], res[1], z, mat_, center)
    cm = ob.modifiers.new("cloth", 'CLOTH'); s = cm.settings
    s.quality = 6 if FAST else 10; s.mass = mass; s.tension_stiffness = 20; s.compression_stiffness = 20; s.bending_stiffness = bend
    s.shear_stiffness = 10; s.air_damping = 1.5
    if grow: s.shrink_min = -grow; s.shrink_max = -grow   # fabric "relaxes" a little → natural buckling folds
    cm.collision_settings.distance_min = 0.006; cm.collision_settings.use_self_collision = not FAST
    cm.collision_settings.self_distance_min = 0.006
    cm.point_cache.frame_start = 1; cm.point_cache.frame_end = frames
    return ob

def simulate(ob, frames):
    sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); ob.data = me
    for p in me.polygons: p.use_smooth = True
    sc.frame_set(1)

quilt = cloth("quilt", W + 0.9, 1.42, (0, -0.26), TOP + 0.12, quilt_m, 80, (78, 92), 0.35, 0.15, grow=0.05)
quilt.data.vertices.foreach_set("co", [c for v in quilt.data.vertices for c in (v.co.x, v.co.y, v.co.z + 0.05 * noise.noise(Vector((v.co.x * 2.2, v.co.y * 2.2, 2.0))))])
simulate(quilt, 80); print("QUILT SIM DONE", flush=True)
mod(quilt, 'COLLISION'); quilt.collision.thickness_outer = 0.035; quilt.collision.cloth_friction = 10
throw = cloth("throw", W + 0.8, 0.5, (0.02, -Lb / 2 + 0.38), TOP + 0.22, knit_m, 70, (60, 22), 0.5, 2.0, grow=0.04)
simulate(throw, 70); print("THROW SIM DONE", flush=True)
mod(quilt, 'SOLIDIFY', thickness=0.03, offset=1.0); mod(quilt, 'SUBSURF', levels=1, render_levels=2)
mod(throw, 'SOLIDIFY', thickness=0.025, offset=1.0); mod(throw, 'SUBSURF', levels=1, render_levels=2)
parts += [quilt, throw]
# pom-poms on the throw corners
me = throw.data; corners = [me.vertices[i].co.copy() for i in (0, 60, 22 * 61, 22 * 61 + 60)]
for c in corners:
    pp = lathe("pompom", [(0, -0.05), (0.03, -0.045), (0.05, -0.02), (0.052, 0.0), (0.05, 0.02), (0.03, 0.045), (0, 0.05)], yarn, segs=20,
               radial=lambda t, z: 1.0 + 0.18 * noise.noise(Vector((t * 9, z * 120, 1.0))), center=tuple(throw.matrix_world @ c))
    mod(pp, 'DISPLACE', strength=0.006)
    parts.append(pp)

# ═════════════════════════ the plush slime toy on the pillow ═════════════════════════
minky = simple("minky", "#29cdb5", 0.9, sheen=1.0)
toy = lathe("plush", [(0, 0), (0.07, 0.0), (0.11, 0.02), (0.125, 0.05), (0.12, 0.08), (0.1, 0.11), (0.06, 0.135), (0, 0.145)], minky, segs=40,
            center=(0.22, Lb / 2 - 0.36, TOP + 0.17), rot=(math.radians(-18), math.radians(8), math.radians(-20)))
for sx in (-1, 1):
    e = lathe("eye", [(0, 0), (0.026, 0), (0.024, 0.008), (0.012, 0.014), (0, 0.015)], simple("eyeb", "#111111", 0.15, coat=1.0), segs=20,
              center=(sx * 0.038, -0.108, 0.08), rot=(math.pi / 2 + 0.25, 0, 0)); e.parent = toy
    h = lathe("glint", [(0, 0), (0.007, 0), (0, 0.004)], simple("glint", "#ffffff", 0.1, emit="#ffffff", emit_s=1.0), segs=10,
              center=(sx * 0.031, -0.123, 0.09), rot=(math.pi / 2 + 0.25, 0, 0)); h.parent = toy
    bl = lathe("blush", [(0, 0), (0.016, 0), (0, 0.002)], simple("blush", "#ff7fa6", 0.9), segs=16, center=(sx * 0.07, -0.104, 0.05), rot=(math.pi / 2 + 0.35, 0, 0)); bl.parent = toy
sm = pipe("smile", [Vector((-0.02, -0.121, 0.056)), Vector((0, -0.126, 0.047)), Vector((0.02, -0.121, 0.056))], 0.003, simple("thread", "#0d3b36", 0.8)); sm.parent = toy
parts.append(toy)

# ═════════════════════════ room set ═════════════════════════
floor_w = wood("X", 0.62, "floor")
for k in range(-22, 8):
    rbox("plank", (12.0, 0.198, 0.03), (R.uniform(-0.4, 0.4), k * 0.2, -0.015), floor_w, r=0.004, rot=(0, 0, math.pi * R.randint(0, 1)))
wall_m = printed("wallpaper", small_print((58, 120, 140), (246, 196, 92), "wallpaper", "wallpaper"), sheen=0.0, rough=0.9, weave=1)
wl = grid_uv("wall", 16.0, 3.0, 1, 1, 0, wall_m); wl.rotation_euler = (math.pi / 2, 0, 0); wl.location = (0, Lb / 2 + 0.2, 1.5)
me = wl.data
for l in me.uv_layers[0].data: l.uv = (l.uv[0] * 16, l.uv[1] * 3)
rbox("baseboard", (16.0, 0.03, 0.12), (0, Lb / 2 + 0.185, 0.06), simple("skirting", "#fff4e2", 0.45), r=0.006)
# a sock and a book peeking from under the bed (life!)
sock_m = printed("sock", small_print((255, 255, 255), (238, 98, 82), "sock_stripes", "ticking"), sheen=0.6, rough=0.9, weave=500)
sk = pillow("sock", 0.24, 0.09, 0.04, sock_m, (W / 2 + 0.22, -0.55, 0.02), p=2.2, res=24, rot=(0, 0, 0.6))
me = sk.data; uvl = me.uv_layers.new(name="UV")
for poly in me.polygons:
    for li in poly.loop_indices:
        v = me.vertices[me.loops[li].vertex_index].co; uvl.data[li].uv = (v.x * 3, v.y * 3)

# braided rag rug: every ring is three twisted strands
strand_m = [simple("rag_coral", "#e8553f", 0.95, sheen=0.5), simple("rag_mustard", "#f0a22c", 0.95, sheen=0.5), simple("rag_teal", "#1f9e93", 0.95, sheen=0.5)]
for ring in range(9):
    rx, ry = 0.12 + ring * 0.05, 0.05 + ring * 0.05
    for st in range(3):
        pts = []; n = 260
        for i in range(n):
            a = 2 * math.pi * i / n
            base = Vector((math.cos(a) * rx, math.sin(a) * ry, 0.0))
            outn = Vector((math.cos(a) * ry, math.sin(a) * rx, 0)).normalized()
            ph = a * (14 + ring * 6) + st * 2 * math.pi / 3
            pts.append(base + outn * math.cos(ph) * 0.011 + Vector((0, 0, 0.014 + math.sin(ph) * 0.008)))
        ob = pipe(f"braid{ring}_{st}", pts, 0.011, strand_m[(st + ring) % 3], closed=True)
        ob.location = (-1.05, -0.25, 0); ob.rotation_euler = (0, 0, 1.35)
# fuzzy slippers on the rug
fuzz = simple("fuzz", "#ff8fb8", 1.0, sheen=1.0); sole = simple("sole", "#6b3b5a", 0.8)
for k, (x, y, a) in enumerate(((-0.95, -0.42, 1.2), (-1.12, -0.3, 1.45))):
    so = pillow("sole", 0.27, 0.1, 0.03, sole, (x, y, 0.045), p=2.6, res=20, rot=(0, 0, a))
    up = pillow("upper", 0.15, 0.1, 0.1, fuzz, (0.055, 0, 0.035), p=2.2, res=24, wrinkle=0.02, seed=k); up.parent = so
    mod(up, 'DISPLACE', strength=0.004)
    for sx_ in (-1, 1):
        e = lathe("slip_eye", [(0, 0), (0.012, 0), (0.011, 0.005), (0, 0.007)], simple("eyeb2", "#111111", 0.2, coat=1.0), segs=14,
                  center=(0.105, sx_ * 0.022, 0.075), rot=(0, math.radians(70), 0)); e.parent = so

# ═════════════════════════ light & render ═════════════════════════
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 64 if FAST else 300
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8
sc.view_settings.view_transform = 'Standard'
try: sc.view_settings.look = 'Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = -0.35
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.55, 0.62, 0.85, 1); bg.inputs["Strength"].default_value = 0.18
def area(name, loc, size, energy, col, tgt=(0, 0, 0.5)):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = col
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area("window", (-3.2, -1.2, 2.6), 2.2, 520, (1.0, 0.86, 0.68))       # warm low sun from a window
area("fill", (2.8, -3.0, 1.8), 3.5, 180, (0.62, 0.72, 1.0))
area("rim", (2.0, 2.0, 2.6), 1.0, 300, (1.0, 0.7, 0.45))
l = bpy.data.lights.new("nightlight", 'POINT'); l.energy = 25; l.color = (1.0, 0.7, 0.35); l.shadow_soft_size = 0.2
link(bpy.data.objects.new("nightlight", l)).location = (0, yb + 0.12, cz)

def shot(name, loc, tgt, lens, res, fstop=4.0):
    cam = bpy.data.objects.get("Cam") or link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")))
    sc.camera = cam; cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (Vector(tgt) - Vector(loc)).length
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True); print("RENDERED", name, flush=True)

shot("bed_main", (-2.45, -3.05, 1.75), (0.05, 0.05, 0.5), 38, (1600, 1000) if not FAST else (800, 500), 6.0)
if not FAST:
    shot("bed_detail_headboard", (-0.8, -0.1, 1.2), (0.0, Lb / 2, cz - 0.05), 50, (1000, 1000), 2.8)
    shot("bed_detail_foot", (-0.95, -1.75, 0.95), (0.05, -Lb / 2 + 0.25, 0.55), 50, (1000, 1000), 2.8)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "hero_bed.blend"), compress=True)
print("DONE", flush=True)
