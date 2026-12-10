"""«صُغير» — hero concept: the crumpled paper doll (a drawing the girl crumpled up, come to life).
Run:  python tools/blender/hero_paperdoll.py <out.png> [--fast]
Crumpled ruled paper with crayon doodles, mismatched button eyes, a stitched yarn smile, crayon-scribble cheeks,
twisted baker's-twine limbs held on with masking tape, bottle-cap feet, a thimble helmet, a crown-cap shield and a
pencil-stub sword — standing on her drawing, on her bedroom floor, next to a giant crayon."""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero_lib import C, link, obj_from_bm, mod, lathe, pipe
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1]; FAST = "--fast" in sys.argv
TEX = os.path.join(os.path.dirname(OUT), "tex"); os.makedirs(TEX, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; R = random.Random(11)

def newmat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def simple(name, col, rough=0.5, metal=0.0, coat=0.0, sheen=0.0, sss=0.0, emit=None, emit_s=0.0):
    m, nt, b = newmat(name)
    b.inputs["Base Color"].default_value = C(col); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Subsurface Weight"].default_value = sss
    if emit: b.inputs["Emission Color"].default_value = C(emit); b.inputs["Emission Strength"].default_value = emit_s
    return m

# ═════════════ textures ═════════════
def crayon_line(d, pts, col, w=7, rr=R):
    """Waxy crayon stroke: several jittered thin passes with gaps."""
    for k in range(4):
        jit = [(x + rr.uniform(-2.5, 2.5), y + rr.uniform(-2.5, 2.5)) for x, y in pts]
        for a, b in zip(jit[:-1], jit[1:]):
            if rr.random() < 0.9: d.line([a, b], fill=col, width=max(2, int(w * rr.uniform(0.4, 0.8))))
def star(cx, cy, r1, r2, rot=-math.pi / 2):
    return [(cx + math.cos(rot + k * math.pi / 5) * (r1 if k % 2 == 0 else r2), cy + math.sin(rot + k * math.pi / 5) * (r1 if k % 2 == 0 else r2)) for k in range(11)]

def notebook_paper(name, seed, doodles=True, S=2048):
    rr = random.Random(seed)
    im = Image.new("RGB", (S, S), (247, 241, 226)); d = ImageDraw.Draw(im)
    for y in range(40, S, 58): d.line([(0, y), (S, y)], fill=(140, 178, 226), width=3)
    d.line([(S * 0.13, 0), (S * 0.13, S)], fill=(232, 110, 120), width=4)
    if doodles:
        cols = [(250, 170, 20), (235, 70, 90), (60, 150, 235), (140, 80, 210), (40, 170, 90), (255, 120, 40)]
        for k in range(16):
            x, y = rr.uniform(150, S - 150), rr.uniform(150, S - 150); c = rr.choice(cols); kind = rr.choice(["star", "heart", "sun", "swirl", "flower", "zig"])
            if kind == "star": crayon_line(d, star(x, y, 60, 26, rr.uniform(0, 6)), c, 8, rr)
            elif kind == "heart":
                pts = [(x + 40 * 16 * math.sin(t) ** 3 / 16, y - 40 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16) for t in [i * 2 * math.pi / 40 for i in range(41)]]
                crayon_line(d, pts, c, 8, rr)
            elif kind == "sun":
                crayon_line(d, [(x + math.cos(t) * 40, y + math.sin(t) * 40) for t in [i * 2 * math.pi / 30 for i in range(31)]], c, 8, rr)
                for i in range(9):
                    t = i * 2 * math.pi / 9; crayon_line(d, [(x + math.cos(t) * 55, y + math.sin(t) * 55), (x + math.cos(t) * 85, y + math.sin(t) * 85)], c, 7, rr)
            elif kind == "swirl":
                crayon_line(d, [(x + math.cos(t) * t * 7, y + math.sin(t) * t * 7) for t in [i * 0.25 for i in range(50)]], c, 6, rr)
            elif kind == "flower":
                for i in range(6):
                    t = i * math.pi / 3; cx, cy = x + math.cos(t) * 32, y + math.sin(t) * 32
                    crayon_line(d, [(cx + math.cos(u) * 22, cy + math.sin(u) * 22) for u in [j * 2 * math.pi / 16 for j in range(17)]], c, 6, rr)
            else:
                crayon_line(d, [(x - 90 + i * 30, y + (25 if i % 2 else -25)) for i in range(7)], c, 7, rr)
    im = im.filter(ImageFilter.GaussianBlur(0.7))
    p = os.path.join(TEX, name + ".png"); im.save(p); return p

def kid_drawing(name, S=2048):
    """The girl's big drawing the doll stands on: house, sun, family, grass — in crayon."""
    rr = random.Random(4)
    im = Image.new("RGB", (S, int(S * 0.75)), (250, 246, 236)); d = ImageDraw.Draw(im); H = im.size[1]
    for x in range(0, S, 5): crayon_line(d, [(x, H - 160 + rr.uniform(-20, 20)), (x + rr.uniform(-6, 6), H)], (70, 175, 70), 4, rr)
    crayon_line(d, [(1500 + math.cos(t) * 120, 230 + math.sin(t) * 120) for t in [i * 2 * math.pi / 40 for i in range(41)]], (255, 190, 20), 12, rr)
    for i in range(12):
        t = i * 2 * math.pi / 12; crayon_line(d, [(1500 + math.cos(t) * 150, 230 + math.sin(t) * 150), (1500 + math.cos(t) * 230, 230 + math.sin(t) * 230)], (255, 170, 20), 10, rr)
    for y in range(700, H - 150, 8): crayon_line(d, [(300, y), (800, y)], (235, 90, 80), 5, rr)   # house wall (scribble-filled)
    crayon_line(d, [(250, 700), (550, 420), (850, 700), (250, 700)], (150, 80, 50), 14, rr)
    crayon_line(d, [(480, H - 150), (480, 900), (600, 900), (600, H - 150)], (120, 70, 40), 12, rr)
    crayon_line(d, [(340, 760), (440, 760), (440, 850), (340, 850), (340, 760)], (60, 150, 235), 10, rr)
    for k, (x, h, c) in enumerate(((1050, 420, (60, 120, 230)), (1250, 400, (230, 80, 150)), (1420, 260, (150, 90, 220)))):   # the family
        top = H - 150 - h
        crayon_line(d, [(x + math.cos(t) * 55, top + math.sin(t) * 55) for t in [i * 2 * math.pi / 30 for i in range(31)]], (40, 40, 40), 8, rr)
        crayon_line(d, [(x, top + 55), (x, top + h * 0.65)], c, 12, rr)
        crayon_line(d, [(x - 80, top + h * 0.35), (x, top + h * 0.25), (x + 80, top + h * 0.35)], c, 9, rr)
        crayon_line(d, [(x - 50, H - 150), (x, top + h * 0.65), (x + 50, H - 150)], c, 9, rr)
    for _ in range(9):
        x, y = rr.uniform(100, S - 100), rr.uniform(60, 400); crayon_line(d, star(x, y, 30, 13), (250, 200, 40), 6, rr)
    im = im.filter(ImageFilter.GaussianBlur(0.8)); p = os.path.join(TEX, name + ".png"); im.save(p); return p

def paper_mat(name, img, proj='SPHERE', coords="Object"):
    m, nt, b = newmat(name); L = nt.links.new
    tc = N(nt, "ShaderNodeTexCoord"); t = N(nt, "ShaderNodeTexImage"); t.image = bpy.data.images.load(img); t.projection = proj
    L(tc.outputs[coords], t.inputs["Vector"]); L(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.78; b.inputs["Subsurface Weight"].default_value = 0.15
    b.inputs["Subsurface Radius"].default_value = (0.02, 0.02, 0.015)
    fib = N(nt, "ShaderNodeTexNoise", Scale=240.0, Detail=6.0); L(tc.outputs["Object"], fib.inputs["Vector"])
    bp = N(nt, "ShaderNodeBump", Strength=0.12, Distance=0.002); L(fib.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m

# ═════════════ crumpled paper geometry ═════════════
def crumple(name, radii, center, mat, seed, amp=0.075, subdiv=5, facets=520):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    raw = []
    for v in bm.verts:
        p = v.co.normalized(); q = p * 1.7 + Vector((seed * 3.1, seed * 1.7, seed * 0.9))
        d, _ = noise.voronoi(p * 2.6 + Vector((seed, 0, 0)), distance_metric='DISTANCE', exponent=2.5)
        r1 = noise.ridged_multi_fractal(q, 1.0, 2.0, 3, 1.0, 2.0)
        r2 = noise.ridged_multi_fractal(q * 2.3, 1.0, 2.0, 2, 1.0, 2.0)
        raw.append(0.6 * r1 + 0.1 * r2 - 0.7 * (d[1] - d[0]))
    mu = sum(raw) / len(raw); sd = (sum((x - mu) ** 2 for x in raw) / len(raw)) ** 0.5
    for v, x in zip(bm.verts, raw):
        p = v.co.normalized(); k = 1.0 + amp * (x - mu) / sd
        v.co = Vector((p.x * radii[0] * k, p.y * radii[1] * k, p.z * radii[2] * k))
    ob = obj_from_bm(name, bm, mat, smooth=False); ob.location = center
    mod(ob, 'DECIMATE', ratio=facets / len(ob.data.polygons))   # flat facets + sharp folds = real crumpled paper
    return ob

def hit(ob, origin, direction):
    """World-space ray cast against one object → (point, normal) or None."""
    mw = ob.matrix_world; inv = mw.inverted()
    ok, loc, nrm, _ = ob.ray_cast(inv @ origin, (inv.to_3x3() @ direction).normalized())
    if not ok: return None
    return mw @ loc, (mw.to_3x3().inverted().transposed() @ nrm).normalized()

FACE_YAW = -0.3   # the face looks a little toward the camera
def on_surface(ob, center, dirn, out=0.0):
    dirn = Vector(dirn).normalized()
    if ob.name == "head":
        c, s_ = math.cos(FACE_YAW), math.sin(FACE_YAW); dirn = Vector((dirn.x * c - dirn.y * s_, dirn.x * s_ + dirn.y * c, dirn.z))
    h = hit(ob, center + dirn * 3, -dirn)
    p, n = h; return p + n * out, n

def place_on(child, ob, center, dirn, out=0.0, spin=0.0):
    p, n = on_surface(ob, center, dirn, out); child.location = p
    q = n.to_track_quat('Z', 'Y'); child.rotation_euler = q.to_euler()
    if spin: child.rotation_euler.rotate_axis('Z', spin)
    return child

# ═════════════ the doll ═════════════
HEAD_C = Vector((0, 0, 1.06)); BODY_C = Vector((0, 0, 0.53))
head = crumple("head", (0.34, 0.31, 0.31), HEAD_C, paper_mat("paper_head", notebook_paper("paper_a", 1)), seed=2)
body = crumple("body", (0.27, 0.235, 0.29), BODY_C, paper_mat("paper_body", notebook_paper("paper_b", 2)), seed=5, amp=0.085, facets=360)
head.rotation_euler = (0.05, -0.14, 0.12)   # a curious little head tilt
bpy.context.view_layer.update()

# masking tape: belt + neck band (follows the crumpled surface)
tape_m, ntt, bt = newmat("tape"); bt.inputs["Base Color"].default_value = C("#ead7a4"); bt.inputs["Roughness"].default_value = 0.55
bt.inputs["Subsurface Weight"].default_value = 0.3; bt.inputs["Subsurface Radius"].default_value = (0.03, 0.025, 0.015)
tn = N(ntt, "ShaderNodeTexNoise", Scale=60.0, Detail=4.0); tco = N(ntt, "ShaderNodeTexCoord"); ntt.links.new(tco.outputs["Object"], tn.inputs["Vector"])
tbp = N(ntt, "ShaderNodeBump", Strength=0.15, Distance=0.002); ntt.links.new(tn.outputs["Fac"], tbp.inputs["Height"]); ntt.links.new(tbp.outputs["Normal"], bt.inputs["Normal"])
def tape_band(z, hgt, obs, seed):
    bm = bmesh.new(); n = 96; rows = []
    for zz in (z - hgt / 2, z + hgt / 2):
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n; dirn = Vector((math.cos(a), math.sin(a), 0))
            best = 0.0
            for ob in obs:
                h = hit(ob, Vector((0, 0, zz)) + dirn * 3, -dirn)
                if h: best = max(best, h[0].xy.length)
            jag = 0.006 * math.sin(i * 7.3 + seed) * (1 if zz > z else -1)
            row.append(bm.verts.new((math.cos(a) * (best + 0.006), math.sin(a) * (best + 0.006), zz + jag)))
        rows.append(row)
    for i in range(n): bm.faces.new((rows[0][i], rows[0][(i + 1) % n], rows[1][(i + 1) % n], rows[1][i]))
    ob = obj_from_bm("tape", bm, tape_m, sharp_angle=60); mod(ob, 'SOLIDIFY', thickness=0.006)
    return ob
tape_band(0.5, 0.085, [body], 1.0)
tape_band(0.8, 0.07, [body, head], 2.0)

# eyes: mismatched buttons sewn on with thread
thread_m = simple("thread", "#2a2340", 0.8, sheen=0.5)
def button(col, r, holes, name):
    m = simple(name, col, 0.32, coat=0.5)
    b = lathe(name, [(0, 0), (r, 0), (r * 1.02, r * 0.12), (r * 0.95, r * 0.22), (r * 0.82, r * 0.2), (r * 0.7, r * 0.14), (0, r * 0.13)], m, segs=48)
    hp = [(math.cos(a) * r * 0.27, math.sin(a) * r * 0.27) for a in ([math.pi / 4 + k * math.pi / 2 for k in range(4)] if holes == 4 else [0, math.pi])]
    for (x, y) in hp:
        h = lathe("hole", [(0, 0), (r * 0.09, 0), (0, 0.001)], simple("hole", "#1a1010", 0.9), segs=16, center=(x, y, r * 0.135)); h.parent = b
    pairs = [(hp[0], hp[2]), (hp[1], hp[3])] if holes == 4 else [(hp[0], hp[1])]
    for (a, c) in pairs:
        t = pipe("x", [Vector((a[0], a[1], r * 0.14)), Vector(((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, r * 0.17)), Vector((c[0], c[1], r * 0.14))], r * 0.045, thread_m); t.parent = b
    return b
eL = button("#e8343c", 0.125, 4, "btn_red"); place_on(eL, head, HEAD_C, (-0.42, -1, 0.14), 0.012, 0.3)
eR = button("#1fa9c9", 0.105, 2, "btn_teal"); place_on(eR, head, HEAD_C, (0.4, -1, 0.18), 0.012, 1.1)
for e in (eL, eR):   # little white catch-light painted on each button
    g = lathe("shine", [(0, 0), (0.016, 0), (0, 0.002)], simple("shine", "#ffffff", 0.2), segs=16, center=(-0.04, 0.04, 0.014)); g.parent = e; g.scale = (1, 0.6, 1)

# stitched smile (running stitch)
yarn_red = simple("yarn_red", "#c8202e", 0.9, sheen=0.7)
arc = []
for i in range(25):
    t = -0.5 + i / 24; arc.append(on_surface(head, HEAD_C, (t * 0.5, -1, -0.36 - 0.24 * (0.25 - t * t)), 0.006)[0])
for k in range(0, 24, 4):
    pipe("stitch", arc[k:k + 3], 0.014, yarn_red)
for end in (arc[0], arc[-1]):   # little cross stitches at the corners
    lathe("knot", [(0, -0.012), (0.014, 0), (0, 0.012)], yarn_red, segs=10, center=tuple(end))
# crayon scribble cheeks
pink = simple("crayon_pink", "#ff6f9a", 0.7)
for sx in (-1, 1):
    pts = []
    for i in range(70):
        t = i / 69 * 6 * math.pi
        pts.append(on_surface(head, HEAD_C, (sx * 0.55 + math.cos(t) * 0.1, -1, -0.17 + math.sin(t) * 0.05 + (i / 69 - 0.5) * 0.03), 0.003)[0])
    pipe("cheek", pts, 0.0045, pink)

# thimble helmet
steel, nts, bs = newmat("thimble"); bs.inputs["Base Color"].default_value = C("#c9ccd6"); bs.inputs["Metallic"].default_value = 1.0
bs.inputs["Roughness"].default_value = 0.28
vt = N(nts, "ShaderNodeTexVoronoi", Scale=34.0); vco = N(nts, "ShaderNodeTexCoord"); nts.links.new(vco.outputs["Object"], vt.inputs["Vector"])
mrv = N(nts, "ShaderNodeMapRange"); mrv.inputs["From Min"].default_value = 0.0; mrv.inputs["From Max"].default_value = 0.35; nts.links.new(vt.outputs["Distance"], mrv.inputs["Value"])
sep = N(nts, "ShaderNodeSeparateXYZ"); nts.links.new(vco.outputs["Object"], sep.inputs[0])
band_mask = N(nts, "ShaderNodeMath", operation='GREATER_THAN'); band_mask.inputs[1].default_value = 0.06; nts.links.new(sep.outputs["Z"], band_mask.inputs[0])
mm = N(nts, "ShaderNodeMath", operation='MULTIPLY'); nts.links.new(mrv.outputs["Result"], mm.inputs[0]); nts.links.new(band_mask.outputs[0], mm.inputs[1])
tb = N(nts, "ShaderNodeBump", Strength=0.6, Distance=0.01); nts.links.new(mm.outputs[0], tb.inputs["Height"]); nts.links.new(tb.outputs["Normal"], bs.inputs["Normal"])
thim = lathe("thimble", [(0.14, 0.0), (0.153, 0.004), (0.155, 0.035), (0.145, 0.05), (0.14, 0.18), (0.125, 0.23), (0.095, 0.26), (0.05, 0.275), (0, 0.28)], steel, segs=64)
mod(thim, 'SOLIDIFY', thickness=0.01); mod(thim, 'SUBSURF', levels=1, render_levels=2)
top = on_surface(head, HEAD_C, (0.15, 0.05, 1))[0]
thim.location = top - Vector((0, 0, 0.07)); thim.rotation_euler = (0.12, 0.26, 0)

# twisted baker's-twine limbs
tw_r = simple("twine_red", "#d42e36", 0.9, sheen=0.6); tw_w = simple("twine_white", "#f6ecd8", 0.9, sheen=0.6)
def twine(a, b, c, rad=0.016):
    pts = [(1 - t) ** 2 * a + 2 * (1 - t) * t * b + t * t * c for t in [i / 80 for i in range(81)]]
    length = sum((q - p).length for p, q in zip(pts[:-1], pts[1:]))
    for k, m in enumerate((tw_r, tw_w)):
        out = []; acc = 0.0
        for i, p in enumerate(pts):
            tan = (pts[min(i + 1, 80)] - pts[max(i - 1, 0)]).normalized()
            n1 = tan.cross(Vector((0.3, 0.2, 1))).normalized(); n2 = tan.cross(n1)
            if i: acc += (p - pts[i - 1]).length
            ph = acc / length * 26 + k * math.pi
            out.append(p + (n1 * math.cos(ph) + n2 * math.sin(ph)) * rad * 0.95)
        pipe("twine", out, rad, m)
    return pts
def frayed_hand(p, dirn):
    lathe("fist", [(0, -0.04), (0.03, -0.035), (0.042, 0), (0.03, 0.035), (0, 0.04)], tw_r, segs=20, center=tuple(p))
    for k in range(5):
        d = (dirn + Vector((R.uniform(-0.7, 0.7), R.uniform(-0.7, 0.7), R.uniform(-0.5, 0.5)))).normalized()
        pipe("fray", [p, p + d * 0.04, p + d * 0.075 + Vector((0, 0, -0.01))], 0.004, R.choice([tw_r, tw_w]))

shL = on_surface(body, BODY_C, (-1, -0.1, 0.55))[0]; shR = on_surface(body, BODY_C, (1, -0.1, 0.55))[0]
handL = Vector((-0.47, -0.2, 0.52)); handR = Vector((0.44, -0.16, 0.5))
twine(shL, shL + Vector((-0.18, -0.02, -0.02)), handL); frayed_hand(handL, Vector((-0.3, -0.5, -0.3)))
twine(shR, shR + Vector((0.16, 0.0, -0.08)), handR); frayed_hand(handR, Vector((0.3, -0.5, -0.3)))
for p, s in ((shL, -1), (shR, 1)):   # tape X over each shoulder joint
    for ang in (0.6, -0.6):
        bm = bmesh.new(); w, l = 0.032, 0.13
        vs = [bm.verts.new((x, y, 0)) for x, y in ((-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2))]; bm.faces.new(vs)
        strip = obj_from_bm("tape_strip", bm, tape_m, smooth=False); mod(strip, 'SOLIDIFY', thickness=0.004)
        place_on(strip, body, BODY_C, (s, -0.1, 0.55), 0.004, ang)
hipL = on_surface(body, BODY_C, (-0.35, -0.1, -1))[0]; hipR = on_surface(body, BODY_C, (0.35, -0.1, -1))[0]
footL = Vector((-0.15, -0.05, 0.075)); footR = Vector((0.15, 0.02, 0.075))
twine(hipL, hipL + Vector((-0.04, 0, -0.08)), footL); twine(hipR, hipR + Vector((0.04, 0, -0.08)), footR)

# bottle-cap feet (open side down) and the crown-cap shield
def crown_cap(name, col, r=0.13, h=0.075):
    m = simple(name, col, 0.3, metal=0.6, coat=0.6)
    prof = [(0, h), (r * 0.9, h), (r * 0.98, h * 0.93), (r, h * 0.78), (r * 1.06, h * 0.25), (r * 1.13, 0.0), (r * 1.08, 0.0)]
    cap = lathe(name, prof, m, segs=126, cap=False,
                radial=lambda t, z: 1.0 + (0.06 * max(0.0, math.sin(21 * t)) * (1 - z / (h * 0.8)) if z < h * 0.8 else 0.0))
    mod(cap, 'SOLIDIFY', thickness=0.008); mod(cap, 'SUBSURF', levels=1, render_levels=2)
    top = lathe(name + "_top", [(0, h), (r * 0.9, h), (0, h + 0.0001)], m, segs=64); top.parent = cap
    return cap
for p, a in ((footL, -0.3), (footR, 0.25)):
    f = crown_cap("cap_blue", "#2f6fe0"); f.location = (p.x, p.y - 0.02, 0.0); f.rotation_euler = (0, 0, a)
shield = crown_cap("cap_red", "#e8402f", 0.2, 0.1)
bm = bmesh.new(); vs = [bm.verts.new((x, y, 0.1015)) for x, y in star(0, 0, 0.11, 0.045)[:-1]]; bm.faces.new(vs)
st = obj_from_bm("cap_star", bm, simple("cap_star", "#fff4d8", 0.4), smooth=False); st.parent = shield
face = Vector((-0.55, -1.0, 0.15)).normalized()
shield.location = handL + face * 0.02 - face * 0.1; shield.rotation_euler = face.to_track_quat('Z', 'Y').to_euler()

# pencil-stub sword
axis = Vector((0.45, -0.3, 1.0)).normalized(); Lp = 1.15
pen = link(bpy.data.objects.new("pencil", None)); pen.location = handR - axis * Lp * 0.18; pen.rotation_euler = axis.to_track_quat('Z', 'Y').to_euler()
for nm, prof, segs, mat in (
    ("eraser", [(0, -0.02), (0.05, -0.02), (0.056, 0.0), (0.056, 0.1)], 32, simple("eraser", "#ff8fa3", 0.85)),
    ("ferrule", [(0.058, 0.1)] + [(0.062 if k % 2 else 0.058, 0.1 + k * 0.012) for k in range(1, 8)], 32, simple("ferrule", "#d8b44a", 0.25, metal=1.0)),
    ("body", [(0.058, 0.184), (0.06, 0.19), (0.06, 0.86), (0.058, 0.865)], 6, simple("pencil_paint", "#ffbf1f", 0.35, coat=0.6)),
    ("wood", [(0.057, 0.865), (0.018, 1.03)], 6, simple("pencil_wood", "#e9b98a", 0.8)),
    ("lead", [(0.018, 1.03), (0.0, 1.08)], 24, simple("graphite", "#3a3a44", 0.35, metal=0.6))):
    o = lathe(nm, prof, mat, segs=segs, cap=(nm != "ferrule")); o.parent = pen
    if nm == "body": o.rotation_euler = (0, 0, math.pi / 6)

# ═════════════ the girl's room at giant scale ═════════════
floor_m, ntf, bf = newmat("floor"); Lf = ntf.links.new
fco = N(ntf, "ShaderNodeTexCoord"); fmp = N(ntf, "ShaderNodeMapping"); fmp.inputs["Scale"].default_value = (0.08, 0.6, 1); Lf(fco.outputs["Object"], fmp.inputs["Vector"])
fw = N(ntf, "ShaderNodeTexWave", Scale=6.0, Distortion=3.0, Detail=3.0, bands_direction='X'); Lf(fmp.outputs["Vector"], fw.inputs["Vector"])
fr = N(ntf, "ShaderNodeValToRGB"); fr.color_ramp.elements[0].color = C("#8a4b22"); fr.color_ramp.elements[1].color = C("#c48448"); Lf(fw.outputs["Fac"], fr.inputs["Fac"])
fb = N(ntf, "ShaderNodeTexBrick", Scale=0.12, **{"Mortar Size": 0.012}); fbm = N(ntf, "ShaderNodeMapping"); fbm.inputs["Scale"].default_value = (0.25, 1.0, 1)
Lf(fco.outputs["Object"], fbm.inputs["Vector"]); Lf(fbm.outputs["Vector"], fb.inputs["Vector"])
fmix = N(ntf, "ShaderNodeMix", data_type='RGBA', blend_type='MULTIPLY'); Lf(fb.outputs["Fac"], fmix.inputs[0]); Lf(fr.outputs["Color"], fmix.inputs[6]); fmix.inputs[7].default_value = C("#3a1e0e")
mixf = N(ntf, "ShaderNodeMix", data_type='RGBA'); Lf(fb.outputs["Fac"], mixf.inputs[0]); Lf(fr.outputs["Color"], mixf.inputs[6]); mixf.inputs[7].default_value = C("#2a160a")
Lf(mixf.outputs[2], bf.inputs["Base Color"]); bf.inputs["Roughness"].default_value = 0.55; bf.inputs["Coat Weight"].default_value = 0.2
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40); obj_from_bm("floor", bm, floor_m, smooth=False)

# her drawing on the floor, corners curling up
dm, ntd, bd = newmat("drawing"); td = N(ntd, "ShaderNodeTexImage"); td.image = bpy.data.images.load(kid_drawing("kid_drawing"))
dco = N(ntd, "ShaderNodeTexCoord"); ntd.links.new(dco.outputs["UV"], td.inputs["Vector"]); ntd.links.new(td.outputs["Color"], bd.inputs["Base Color"])
bd.inputs["Roughness"].default_value = 0.8
bm = bmesh.new(); uv = bm.loops.layers.uv.new(); nx, ny = 40, 30; W, H = 4.4, 3.3; g = []
for j in range(ny + 1):
    row = []
    for i in range(nx + 1):
        u, v = i / nx, j / ny; x, y = (u - 0.5) * W, (v - 0.5) * H
        cu = max(0.0, abs(u - 0.5) * 2 - 0.75) ** 2 + max(0.0, abs(v - 0.5) * 2 - 0.7) ** 2
        row.append(bm.verts.new((x, y, 0.004 + 0.3 * cu)))
    g.append(row)
for j in range(ny):
    for i in range(nx):
        f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
        for l, (a, c) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = ((i + a) / nx, (j + c) / ny)
sheet = obj_from_bm("drawing", bm, dm, sharp_angle=89); sheet.location = (0.6, 0.6, 0); sheet.rotation_euler = (0, 0, 0.12)
mod(sheet, 'SOLIDIFY', thickness=0.006)

# giant crayon lying behind
wax = simple("wax", "#ff5a2a", 0.45, sss=0.15)
wrap_m, ntw, bw = newmat("wrapper"); wco = N(ntw, "ShaderNodeTexCoord"); wsx = N(ntw, "ShaderNodeSeparateXYZ"); ntw.links.new(wco.outputs["Object"], wsx.inputs[0])
wst = N(ntw, "ShaderNodeMath", operation='PINGPONG'); wst.inputs[1].default_value = 0.35; ntw.links.new(wsx.outputs["Z"], wst.inputs[0])
wsm = N(ntw, "ShaderNodeMath", operation='GREATER_THAN'); wsm.inputs[1].default_value = 0.3; ntw.links.new(wst.outputs[0], wsm.inputs[0])
wmx = N(ntw, "ShaderNodeMix", data_type='RGBA'); ntw.links.new(wsm.outputs[0], wmx.inputs[0]); wmx.inputs[6].default_value = C("#ff6a35"); wmx.inputs[7].default_value = C("#1c1c28")
ntw.links.new(wmx.outputs[2], bw.inputs["Base Color"]); bw.inputs["Roughness"].default_value = 0.7
cray = link(bpy.data.objects.new("crayon", None)); cray.location = (-1.2, 3.6, 0.55); cray.rotation_euler = (0, math.pi / 2, 0.35)
for nm, prof, mat in (("c_wax", [(0, -3.4), (0.5, -3.4), (0.55, -3.3), (0.55, 2.9)], wax),
                      ("c_wrap", [(0.565, -2.6), (0.565, 2.4)], wrap_m),
                      ("c_tip", [(0.55, 2.9), (0.5, 3.0), (0.2, 3.9), (0.12, 3.98), (0, 4.0)], wax)):
    o = lathe(nm, prof, mat, segs=48, cap=(nm != "c_wrap"), radial=(lambda t, z: 1.0 + 0.04 * max(0.0, math.sin(16 * t)) if z < 2.95 else 1.0)); o.parent = cray
# a giant button and a crumpled paper ball in the background
gb = button("#ffb020", 0.9, 4, "big_btn"); gb.location = (2.9, 3.4, 0.0); gb.rotation_euler = (0.08, 0, 0.4)
crumple("trash_ball", (0.55, 0.52, 0.5), Vector((2.0, 6.0, 0.5)), paper_mat("paper_c", notebook_paper("paper_c", 3, doodles=False)), seed=9, subdiv=4)
wall = simple("wall", "#6fb7c9", 0.9)
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30); wl = obj_from_bm("wall", bm, wall, smooth=False)
wl.location = (0, 12, 0); wl.rotation_euler = (math.pi / 2, 0, 0)

# ═════════════ light & camera ═════════════
def area(name, loc, size, energy, col, tgt=(0, 0, 0.6), shape='RECTANGLE'):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = shape; l.size = size; l.energy = energy; l.color = col
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area("sun_window", (-5.0, -2.5, 5.5), 4.0, 1300, (1.0, 0.82, 0.6))
area("sky_fill", (4.0, -4.0, 2.0), 5.0, 300, (0.65, 0.78, 1.0))
area("rim", (2.2, 2.6, 2.4), 1.5, 900, (1.0, 0.85, 0.7))
area("kick", (-2.5, 2.0, 1.2), 1.5, 350, (0.7, 0.9, 1.0))
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = C("#ffe6c8"); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35

cam = link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))); sc.camera = cam
cam.location = (-1.25, -3.5, 1.05); cam.data.lens = 52
tgt = Vector((0.0, 0, 0.66)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
cam.data.dof.focus_distance = (HEAD_C + Vector((0, -0.3, 0)) - cam.location).length

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48 if FAST else 360
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 10
sc.render.resolution_x, sc.render.resolution_y = ((700, 700) if FAST else (1500, 1500))
sc.view_settings.view_transform = 'Standard'
try: sc.view_settings.look = 'Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = -0.7
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True); print("RENDERED", OUT, flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(OUT)[0] + ".blend", compress=True)
