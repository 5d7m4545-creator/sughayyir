"""«صُغير» — hero character concept render: the turquoise jelly slime.
Run:  python tools/blender/hero_slime.py <out.png> [--fast]
Glossy translucent jelly (transmission + coloured volume), air bubbles inside, a leaning droplet tip, big glossy eyes
with white glints, blush, a small open smile, and a red polka-dot adventurer scarf with fluttering knot tails."""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero_lib import C, link, obj_from_bm, mod, lathe, pipe

OUT = sys.argv[1]; FAST = "--fast" in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; R = random.Random(7)

def newmat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]

def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n

def simple(name, col, rough=0.5, coat=0.0, emit=None, emit_s=0.0, sheen=0.0, alpha=1.0):
    m, nt, b = newmat(name)
    b.inputs["Base Color"].default_value = C(col); b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Alpha"].default_value = alpha
    if emit: b.inputs["Emission Color"].default_value = C(emit); b.inputs["Emission Strength"].default_value = emit_s
    return m

# ───────── jelly ─────────
jelly, nt, b = newmat("jelly"); L = nt.links.new
b.inputs["Base Color"].default_value = C("#7ff5e6"); b.inputs["Transmission Weight"].default_value = 1.0
b.inputs["Roughness"].default_value = 0.06; b.inputs["IOR"].default_value = 1.34
b.inputs["Coat Weight"].default_value = 0.6; b.inputs["Coat Roughness"].default_value = 0.03
vol_a = N(nt, "ShaderNodeVolumeAbsorption", Density=1.3); vol_a.inputs["Color"].default_value = C("#30e3d2")
vol_s = N(nt, "ShaderNodeVolumeScatter", Density=1.6, Anisotropy=0.35); vol_s.inputs["Color"].default_value = C("#b8fff4")
add = N(nt, "ShaderNodeAddShader"); L(vol_a.outputs[0], add.inputs[0]); L(vol_s.outputs[0], add.inputs[1])
L(add.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
# a gentle wobbly surface ripple
tc = N(nt, "ShaderNodeTexCoord"); ns = N(nt, "ShaderNodeTexNoise", Scale=3.0, Detail=2.0); L(tc.outputs["Object"], ns.inputs["Vector"])
bp = N(nt, "ShaderNodeBump", Strength=0.08, Distance=0.02); L(ns.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])

bubble, nt2, b2 = newmat("bubble")
b2.inputs["Base Color"].default_value = (1, 1, 1, 1); b2.inputs["Transmission Weight"].default_value = 1.0
b2.inputs["Roughness"].default_value = 0.0; b2.inputs["IOR"].default_value = 0.75

# ───────── body: droplet with a leaning tip ─────────
PROF = [(0.0, 0.0), (0.5, 0.0), (0.6, 0.02), (0.645, 0.07), (0.655, 0.15), (0.63, 0.28), (0.58, 0.42), (0.5, 0.56),
        (0.4, 0.68), (0.29, 0.77), (0.18, 0.84), (0.1, 0.9), (0.05, 0.95), (0.02, 0.99), (0.0, 1.01)]
def r_at(z):
    for (r0, z0), (r1, z1) in zip(PROF[1:], PROF[2:]):
        if z0 <= z <= z1: return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return 0.0
body = lathe("slime", PROF, jelly, segs=96, radial=lambda t, z: 1.0 + 0.018 * math.sin(3 * t + z * 6))
for v in body.data.vertices:
    z = v.co.z; v.co.x += 1.7 * max(0.0, z - 0.72) ** 2     # the tip leans like a soft drop
mod(body, 'SUBSURF', levels=2, render_levels=3)
SX, SY = 1.04, 0.94
body.scale = (SX, SY, 1.0)

def surf(theta, z, out=0.0):
    """Point + normal on the body surface (front is theta = -90°)."""
    r = r_at(z); dz = 0.01; drdz = (r_at(z + dz) - r_at(z - dz)) / (2 * dz)
    p = Vector((math.cos(theta) * r * SX, math.sin(theta) * r * SY, z))
    n = Vector((math.cos(theta) / SX, math.sin(theta) / SY, -drdz)).normalized()
    return p + n * out, n

def stick(ob, theta, z, out=0.0, scale=(1, 1, 1)):
    p, n = surf(theta, z, out); ob.location = p
    ob.rotation_euler = n.to_track_quat('Z', 'Y').to_euler(); ob.scale = scale
    return ob

FRONT = -math.pi / 2 - 0.22      # face turned slightly toward the camera

# ───────── eyes ─────────
eye_m = simple("eye", "#0b0d1a", 0.05, coat=1.0)
glint_m = simple("glint", "#ffffff", 0.1, emit="#ffffff", emit_s=3.0)
iris_m = simple("iris", "#1f6a8a", 0.2, emit="#2ad1c0", emit_s=0.6)
for sx in (-1, 1):
    th = FRONT + sx * 0.33
    e = lathe("eye", [(0, 0), (0.08, 0), (0.079, 0.012), (0.068, 0.03), (0.045, 0.043), (0, 0.048)], eye_m, segs=40)
    stick(e, th, 0.47, -0.012, (1.0, 1.32, 1.0))
    ir = lathe("iris", [(0, 0), (0.05, 0), (0, 0.004)], iris_m, segs=32, center=(0.0, -0.035, 0.041), rot=(-0.55, 0, 0)); ir.parent = e
    ir.scale = (1.0, 0.45, 1.0)
    g1 = lathe("glint", [(0, 0), (0.026, 0), (0.02, 0.006), (0, 0.008)], glint_m, segs=24, center=(-0.024, 0.026, 0.044), rot=(0.4, -0.3, 0)); g1.parent = e
    g2 = lathe("glint2", [(0, 0), (0.011, 0), (0, 0.005)], glint_m, segs=16, center=(0.028, -0.012, 0.045), rot=(-0.2, 0.4, 0)); g2.parent = e

# ───────── blush ─────────
blush_m = simple("blush", "#ff6f9a", 0.6, alpha=0.8)
for sx in (-1, 1):
    bl = lathe("blush", [(0, 0), (0.05, 0), (0.04, 0.003), (0, 0.004)], blush_m, segs=32)
    stick(bl, FRONT + sx * 0.6, 0.37, 0.002, (1.0, 0.55, 1.0))

# ───────── mouth: small open smile with a tongue ─────────
bm = bmesh.new(); n = 28; pts = []
for i in range(n + 1):
    a = math.pi * i / n; pts.append((math.cos(a) * 0.05, -math.sin(a) * 0.038))
vs = [bm.verts.new((x, y, 0)) for x, y in pts]; bm.faces.new(vs)
mouth = obj_from_bm("mouth", bm, simple("mouth", "#5a1030", 0.4), smooth=False); mod(mouth, 'SOLIDIFY', thickness=0.008)
stick(mouth, FRONT, 0.37, -0.002)
tongue = lathe("tongue", [(0, 0), (0.022, 0), (0, 0.004)], simple("tongue", "#ff7c95", 0.4), segs=24, center=(0, -0.024, 0.002)); tongue.parent = mouth
tongue.scale = (1.0, 0.6, 1.0)

# ───────── bubbles inside the jelly ─────────
for _ in range(40):
    for _try in range(40):
        rad = R.choice([0.012, 0.016, 0.022, 0.03, 0.045]) if _try < 30 else 0.012
        z = R.uniform(0.08, 0.78); a = R.uniform(0, 2 * math.pi); rr = R.uniform(0, 1) ** 0.5 * (r_at(z) - rad - 0.05)
        if rr <= 0: continue
        p = Vector((math.cos(a) * rr * SX + 1.7 * max(0.0, z - 0.72) ** 2, math.sin(a) * rr * SY, z))
        if p.y < -0.2 and 0.28 < z < 0.62: continue   # keep the face clear
        prof = [(math.sin(t) * rad, -math.cos(t) * rad) for t in [k * math.pi / 12 for k in range(13)]]
        lathe("bubble", prof, bubble, segs=20, center=tuple(p)); break

# ───────── scarf: red bandana with white dots, knot and tails ─────────
sc_m, nt3, b3 = newmat("scarf"); L3 = nt3.links.new
tc3 = N(nt3, "ShaderNodeTexCoord"); vo = N(nt3, "ShaderNodeTexVoronoi", Scale=26.0, Randomness=0.0)
L3(tc3.outputs["Object"], vo.inputs["Vector"])
dot = N(nt3, "ShaderNodeMath", operation='LESS_THAN'); dot.inputs[1].default_value = 0.22; L3(vo.outputs["Distance"], dot.inputs[0])
mx = N(nt3, "ShaderNodeMix", data_type='RGBA'); L3(dot.outputs[0], mx.inputs[0])
mx.inputs[6].default_value = C("#e2322f"); mx.inputs[7].default_value = C("#fff3e0"); L3(mx.outputs[2], b3.inputs["Base Color"])
b3.inputs["Roughness"].default_value = 0.8; b3.inputs["Sheen Weight"].default_value = 0.6
wv = N(nt3, "ShaderNodeTexBrick", Scale=900.0); L3(tc3.outputs["Object"], wv.inputs["Vector"])
bp3 = N(nt3, "ShaderNodeBump", Strength=0.2, Distance=0.002); L3(wv.outputs["Fac"], bp3.inputs["Height"]); L3(bp3.outputs["Normal"], b3.inputs["Normal"])

ZS = 0.2
band = [(r_at(0.11) + 0.012, 0.11), (r_at(0.14) + 0.05, 0.14), (r_at(0.2) + 0.065, 0.2), (r_at(0.26) + 0.05, 0.26), (r_at(0.29) + 0.012, 0.29)]
scarf = lathe("scarf", band, sc_m, segs=160, cap=False, radial=lambda t, z: 1.0 + 0.035 * math.sin(13 * t) * math.sin((z - 0.11) / 0.18 * math.pi))
scarf.scale = (SX, SY, 1.0); mod(scarf, 'SOLIDIFY', thickness=0.012); mod(scarf, 'SUBSURF', levels=1, render_levels=2)
KT = FRONT + 1.15
kp, kn = surf(KT, ZS, 0.09)
knot = lathe("knot", [(0, -0.05), (0.04, -0.045), (0.06, -0.015), (0.06, 0.015), (0.04, 0.045), (0, 0.05)], sc_m, segs=28, center=tuple(kp))
knot.scale = (1.0, 0.85, 1.15); knot.rotation_euler = kn.to_track_quat('Z', 'Y').to_euler()
for k, (spread, drop) in enumerate(((0.55, -0.15), (-0.25, -0.2))):
    bm = bmesh.new(); rows = []
    side = Vector((-math.sin(KT), math.cos(KT), 0))
    for j in range(13):
        t = j / 12
        c = kp + kn * (0.05 + 0.22 * t) + side * spread * 0.25 * t + Vector((0, 0, drop * t + 0.06 * math.sin(t * 5.5 + k)))
        w = 0.05 + 0.04 * t
        up = Vector((0, 0, 1)).cross(kn).normalized() if k == 0 else Vector((0, 0, 1))
        rows.append([bm.verts.new(c + up * w * (u - 0.5) * 2 + kn * 0.015 * math.sin(t * 9 + u * 3)) for u in (0, 0.5, 1)])
    for j in range(12):
        for u in range(2): bm.faces.new((rows[j][u], rows[j][u + 1], rows[j + 1][u + 1], rows[j + 1][u]))
    tail = obj_from_bm("tail", bm, sc_m, sharp_angle=89); mod(tail, 'SOLIDIFY', thickness=0.012); mod(tail, 'SUBSURF', levels=2, render_levels=2)

# ───────── studio: warm peach cyclorama ─────────
bm = bmesh.new(); prof = []
for i in range(10): prof.append((-6 + i * 0.75, 0.0))
for i in range(13):
    a = math.pi / 2 * i / 12; prof.append((1.0 + math.sin(a) * 2.2, 2.2 - math.cos(a) * 2.2))
prof.append((3.2, 7.0))
rows = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-9, 9)]
for i in range(len(prof) - 1): bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
cyc = obj_from_bm("cyc", bm, None, sharp_angle=89)
cm, nt4, b4 = newmat("cyc"); L4 = nt4.links.new
tc4 = N(nt4, "ShaderNodeTexCoord"); sx4 = N(nt4, "ShaderNodeSeparateXYZ"); L4(tc4.outputs["Object"], sx4.inputs[0])
mr4 = N(nt4, "ShaderNodeMapRange"); mr4.inputs["From Min"].default_value = 0.0; mr4.inputs["From Max"].default_value = 3.5; L4(sx4.outputs["Z"], mr4.inputs["Value"])
rp = N(nt4, "ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = C("#f0a070"); rp.color_ramp.elements[1].color = C("#ffcf9a")
L4(mr4.outputs["Result"], rp.inputs["Fac"]); L4(rp.outputs["Color"], b4.inputs["Base Color"]); b4.inputs["Roughness"].default_value = 0.55
cyc.data.materials.append(cm)

def area(name, loc, size, energy, col, tgt=(0, 0, 0.5)):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'DISK'; l.size = size; l.energy = energy; l.color = col
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area("key", (-2.2, -2.4, 2.6), 1.4, 170, (1.0, 0.9, 0.8))
area("fill", (2.6, -2.0, 1.0), 3.0, 55, (0.75, 0.85, 1.0))
area("rim", (1.4, 2.0, 2.2), 1.2, 420, (0.85, 1.0, 1.0))
area("back", (-0.6, 1.8, 0.4), 0.8, 180, (0.6, 1.0, 0.95), tgt=(0, 0, 0.35))
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = C("#ffe0c0"); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.15

cam = link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))); sc.camera = cam
cam.location = (-1.0, -3.0, 1.0); cam.data.lens = 58
tgt = Vector((0.06, 0, 0.47)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0; cam.data.dof.focus_distance = (Vector(surf(FRONT, 0.47)[0]) - cam.location).length

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48 if FAST else 320
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 16; sc.cycles.transmission_bounces = 16; sc.cycles.volume_bounces = 2
sc.cycles.caustics_refractive = True; sc.cycles.caustics_reflective = True; sc.cycles.blur_glossy = 0.6
sc.render.resolution_x, sc.render.resolution_y = ((700, 700) if FAST else (1500, 1500))
sc.view_settings.view_transform = 'Standard'
try: sc.view_settings.look = 'Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = -0.45
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True); print("RENDERED", OUT, flush=True)
