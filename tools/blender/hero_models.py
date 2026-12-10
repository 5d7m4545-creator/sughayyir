"""«صُغير» — hero furniture & props, rebuilt in detail from the KayKit Furniture Bits / Kenney shapes.
Run:  python tools/blender/hero_models.py <out_dir> [name ...]
Every model: built in Blender from code (no primitives left raw: bevelled, plush, turned, draped), real procedural
materials, studio render <out_dir>/<name>.png and a .blend for baking to the game later.
Front of every model faces −Y, up is +Z, sizes in metres (then normalised for the render)."""
import bpy, sys, os, math, random
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero_lib import *  # noqa

OUT = sys.argv[1]; ONLY = set(sys.argv[2:])
os.makedirs(OUT, exist_ok=True)
TEX = os.path.join(OUT, "tex"); os.makedirs(TEX, exist_ok=True)

# ═════════════════════════ textures drawn with PIL (kid drawings, rug patterns) ═════════════════════════
def kid_drawing(kind, seed):
    from PIL import Image, ImageDraw, ImageFilter
    R = random.Random(seed); W, H = 600, 800 if kind != "wide" else 500
    if kind == "wide": W, H = 900, 520
    im = Image.new("RGB", (W, H), (252, 246, 230)); d = ImageDraw.Draw(im)
    def scribble(pts, col, w=7):
        for _ in range(2):
            jit = [(x + R.uniform(-3, 3), y + R.uniform(-3, 3)) for x, y in pts]
            d.line(jit, fill=col, width=w, joint="curve")
    # sky + sun
    d.rectangle([0, 0, W, H * 0.12], fill=(170, 215, 255))
    sx, sy = W * R.uniform(0.7, 0.85), H * R.uniform(0.13, 0.2)
    d.ellipse([sx - 55, sy - 55, sx + 55, sy + 55], fill=(255, 200, 40))
    for k in range(12):
        a = k * math.pi / 6; scribble([(sx + math.cos(a) * 70, sy + math.sin(a) * 70), (sx + math.cos(a) * 110, sy + math.sin(a) * 110)], (255, 170, 20), 8)
    # grass
    gy = H * 0.82
    for x in range(0, W, 14): scribble([(x, H), (x + R.uniform(-6, 6), gy + R.uniform(-30, 10))], (70, 190, 60), 6)
    # house
    hx = W * 0.12; hw = W * 0.38
    d.rectangle([hx, gy - hw * 0.8, hx + hw, gy], fill=(255, 120, 90), outline=(170, 50, 40), width=6)
    d.polygon([(hx - 20, gy - hw * 0.8), (hx + hw / 2, gy - hw * 1.35), (hx + hw + 20, gy - hw * 0.8)], fill=(200, 60, 70), outline=(120, 30, 40))
    d.rectangle([hx + hw * 0.4, gy - hw * 0.4, hx + hw * 0.62, gy], fill=(120, 70, 40))
    d.rectangle([hx + hw * 0.1, gy - hw * 0.65, hx + hw * 0.3, gy - hw * 0.45], fill=(150, 220, 255), outline=(40, 80, 160), width=4)
    # the slime! (teal blob with big eyes)
    bx, by, br = W * 0.7, gy - 60, 85
    d.ellipse([bx - br, by - br * 0.85, bx + br, by + br * 0.75], fill=(40, 215, 190), outline=(10, 120, 110), width=7)
    d.ellipse([bx - 50, by - 40, bx - 10, by + 5], fill="white"); d.ellipse([bx + 10, by - 40, bx + 50, by + 5], fill="white")
    d.ellipse([bx - 38, by - 25, bx - 18, by - 2], fill="black"); d.ellipse([bx + 22, by - 25, bx + 42, by - 2], fill="black")
    d.arc([bx - 25, by + 5, bx + 25, by + 35], 10, 170, fill=(20, 60, 60), width=6)
    # heart + stars
    for k in range(4):
        x, y = R.uniform(W * 0.1, W * 0.9), R.uniform(H * 0.25, H * 0.45)
        scribble([(x - 20, y), (x + 20, y)], (255, 90, 150), 6); scribble([(x, y - 20), (x, y + 20)], (255, 90, 150), 6)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    p = os.path.join(TEX, f"drawing_{kind}_{seed}.png"); im.save(p); return p

def rug_pattern(kind, cols, seed):
    from PIL import Image, ImageDraw
    W, H = 512, 768; im = Image.new("RGB", (W, H), cols[0]); d = ImageDraw.Draw(im)
    if kind == "stripes":
        for i, y in enumerate(range(0, H, 64)):
            d.rectangle([0, y, W, y + 40], fill=cols[1 + i % (len(cols) - 1)])
    else:
        d.rectangle([24, 24, W - 24, H - 24], outline=cols[1], width=28)
        d.rectangle([70, 70, W - 70, H - 70], outline=cols[2], width=12)
        for k in range(4):
            cx, cy = W / 2, 150 + k * 155
            d.polygon([(cx, cy - 60), (cx + 80, cy), (cx, cy + 60), (cx - 80, cy)], fill=cols[1 + k % 2], outline=cols[3 % len(cols)])
    p = os.path.join(TEX, f"rug_{kind}_{seed}.png"); im.save(p); return p

# ═════════════════════════ part builders ═════════════════════════
def turned_leg(name, h, r, mat, center, style="taper"):
    if style == "taper":
        prof = [(0, 0), (r * 0.6, 0), (r * 0.75, h * 0.06), (r, h * 0.7), (r * 1.05, h * 0.92), (r * 1.15, h), (0, h)]
    else:   # spindle with beads
        prof = [(0, 0), (r * 0.7, 0), (r * 0.9, h * 0.08), (r * 0.7, h * 0.2), (r * 1.1, h * 0.32), (r * 0.75, h * 0.45),
                (r * 0.8, h * 0.75), (r * 1.15, h * 0.86), (r * 0.9, h * 0.94), (r * 1.2, h), (0, h)]
    return lathe(name, prof, mat, segs=24, center=center)

def finial(name, r, mat, center):
    return lathe(name, [(0, 0), (r * 0.5, 0), (r * 0.45, r * 0.5), (r, r * 1.3), (r * 0.8, r * 2.0), (r * 0.3, r * 2.3), (0, r * 2.35)], mat, segs=24, center=center)

def knob(name, r, mat, center, axis="Y"):
    rot = (math.pi / 2, 0, 0) if axis == "Y" else (0, 0, 0)
    return lathe(name, [(0, 0), (r * 0.45, 0), (r * 0.4, r * 0.6), (r, r * 1.2), (r * 0.9, r * 1.6), (0, r * 1.7)], mat, segs=20, center=center, rot=rot)

def book(name, w, h, d, col, center=(0, 0, 0), rz=0.0, ry=0.0, band="brass"):
    """Hardcover book standing up: thickness w (X), height h (Z), depth d (Y), spine facing −Y."""
    parts = []
    cov = painted(col, rough=0.45, coat=0.25)
    t = max(0.012, w * 0.08); ov = 0.012 + h * 0.012
    for sx in (-1, 1):
        parts.append(rbox(name + "_board", (t, d, h), (sx * (w / 2 - t / 2), 0, h / 2), cov, r=t * 0.45))
    parts.append(rbox(name + "_spine", (w, t * 2.2, h), (0, -d / 2 + t * 0.6, h / 2), cov, r=min(w * 0.45, t * 1.05)))
    parts.append(rbox(name + "_pages", (w - 2 * t + 0.002, d - t * 1.6, h - 2 * ov), (0, t * 0.35, h / 2), paper("cream", "X", 260 / max(w, 0.05)), r=0.004))
    for zz in (0.14, 0.86):
        parts.append(rbox(name + "_band", (w * 1.02, t * 0.5, h * 0.035), (0, -d / 2 - t * 0.48, h * zz), metal(band, 0.3), r=0.003))
    parts.append(rbox(name + "_label", (w * 0.7, t * 0.3, h * 0.2), (0, -d / 2 - t * 0.48, h * 0.55), paper("cream", "Z", 3), r=0.004))
    root = join(parts, name); root.location = center; root.rotation_euler = (0, ry, rz)
    return [root] + parts

def cactus_body(name, r, h, ribs, mat, center, tilt=(0, 0, 0)):
    prof = [(r * 0.75, 0), (r, h * 0.12)] + [(r * (1.0 - 0.05 * k), h * (0.2 + 0.1 * k)) for k in range(7)] + [(r * 0.7, h * 0.93), (r * 0.35, h * 0.99), (0, h)]
    body = lathe(name, prof, mat, segs=ribs * 4, center=center, radial=lambda t, z: 1.0 + 0.09 * math.cos(ribs * t), rot=tilt)
    # spines: tiny cones on the rib crests
    import bmesh
    bm = bmesh.new(); R = random.Random(len(name))
    for k in range(ribs):
        t = 2 * math.pi * k / ribs
        for zz in [h * (0.18 + 0.1 * j) for j in range(8)]:
            rr = r * (1.0 - 0.05 * max(0, (zz / h - 0.2) / 0.1)) * 1.09
            if zz > h * 0.9: rr *= 0.7
            base = Vector((math.cos(t) * rr, math.sin(t) * rr, zz))
            out = Vector((math.cos(t), math.sin(t), 0.35)).normalized()
            for s in range(3):
                dvec = (out + Vector((R.uniform(-.4, .4), R.uniform(-.4, .4), R.uniform(-.2, .5)))).normalized()
                tip = base + dvec * r * 0.22
                side = dvec.cross(Vector((0, 0, 1))).normalized() * r * 0.012
                up = dvec.cross(side).normalized() * r * 0.012
                v0 = bm.verts.new(base + side); v1 = bm.verts.new(base + up); v2 = bm.verts.new(base - side); v3 = bm.verts.new(tip)
                for f in ((v0, v1, v3), (v1, v2, v3), (v2, v0, v3)): bm.faces.new(f)
    sp = obj_from_bm(name + "_spines", bm, painted("cream", 0.4, 0.0), smooth=False)
    sp.parent = body
    return body

# ═════════════════════════ models ═════════════════════════
def m_pillow(name, col, pipe, sx=1.0, sy=1.0, h=0.5):
    return [pillow(name, sx, sy, h, fabric(col, 46), (0, 0, h / 2), p=2.4, wrinkle=0.03, seed=len(name), pipe_mat=fabric(pipe, 80),
                   rot=(math.radians(-62), 0, math.radians(18)))]

def m_bed(name, width=1.05, posts=True, blanket="teal", pillows=1, frame="honey"):
    L = 2.0; W = width; wood_m = wood(frame, "X"); parts = []
    top = 0.5
    # frame: side rails, head & foot boards
    for sx in (-1, 1):
        parts.append(rbox("rail", (0.07, L, 0.16), (sx * (W / 2 + 0.035), 0, 0.3), wood(frame, "Y"), r=0.02))
    hb_h, fb_h = (1.05, 0.72) if posts else (0.85, 0.5)
    for yy, hh in ((L / 2 + 0.04, hb_h), (-L / 2 - 0.04, fb_h)):
        parts.append(rbox("board", (W + 0.02, 0.06, hh * 0.55), (0, yy, hh * 0.5), wood_m, r=0.025))
        parts.append(rbox("board_top", (W + 0.08, 0.09, 0.07), (0, yy, hh * 0.78), wood_m, r=0.03))
        for k in range(1, 5 if W < 1.3 else 7):   # spindles between the top rail and the panel
            x = -W / 2 + W * k / (5 if W < 1.3 else 7)
            parts.append(turned_leg("spindle", hh * 0.16, 0.018, wood_m, (x, yy, hh * 0.62), "spindle"))
        for sx in (-1, 1):
            if posts:
                parts.append(turned_leg("post", hh, 0.055, wood_m, (sx * (W / 2 + 0.05), yy, 0), "spindle"))
                parts.append(finial("finial", 0.05, wood_m, (sx * (W / 2 + 0.05), yy, hh)))
            else:
                parts.append(rbox("post", (0.09, 0.09, hh), (sx * (W / 2 + 0.05), yy, hh / 2), wood_m, r=0.03))
    # mattress + sheet + blanket + pillows
    parts.append(pillow("mattress", W, L, 0.24, fabric("white", 60), (0, 0, top - 0.12), p=9, wrinkle=0.004, bulge=0.02, pipe_mat=fabric("sky", 90)))
    parts.append(drape("blanket", W + 0.34, L * 0.8 + 0.2, top + 0.035, fabric(blanket, 30, quilt=True), (W / 2, L * 0.4), 0.2,
                       center=(0, -L * 0.1, 0), folds=0.025, seed=3))
    parts.append(pillow("fold", W + 0.04, 0.22, 0.07, fabric("white", 60), (0, L * 0.3 - 0.02, top + 0.06), p=4, wrinkle=0.01, bulge=0.0))
    for k in range(pillows):
        x = 0 if pillows == 1 else (-W / 4 + k * W / 2)
        pw = W * 0.78 if pillows == 1 else W * 0.44
        parts.append(pillow("pillow", pw, 0.42, 0.16, fabric("cream", 50), (x, L / 2 - 0.3, top + 0.1), p=2.6, wrinkle=0.015, seed=k,
                            rot=(math.radians(-12), 0, 0), pipe_mat=fabric(blanket, 80)))
    return parts

def m_books(name, single=False):
    R = random.Random(7); parts = []
    if single:
        return book("book", 0.32, 1.6, 1.15, "mustard")
    cols = ["coral", "teal", "mustard", "berry", "blue", "mint", "lilac"]
    x = -0.9
    for i, c in enumerate(cols):
        w = R.uniform(0.18, 0.3); h = R.uniform(1.25, 1.7); d = R.uniform(0.9, 1.1)
        lean = math.radians(14) if i == len(cols) - 1 else 0.0
        parts += book(f"b{i}", w, h, d, c, center=(x + w / 2 + (h * math.sin(lean) / 2 if lean else 0), 0, 0), ry=lean)
        x += w + 0.01
    return parts

def m_lamp_table(name):
    parts = []
    base = ceramic("teal", 0.8)
    parts.append(lathe("base", [(0, 0), (0.22, 0), (0.24, 0.03), (0.2, 0.06), (0.3, 0.22), (0.32, 0.34), (0.26, 0.48), (0.12, 0.6), (0.09, 0.66), (0.0, 0.66)], base, segs=48))
    parts.append(lathe("neck", [(0, 0.64), (0.03, 0.64), (0.03, 0.9), (0.045, 0.92), (0.0, 0.93)], metal("brass"), segs=24))
    sh = lathe("shade", [(0.52, 0.78), (0.5, 0.8), (0.27, 1.32), (0.25, 1.34)], glow_shade(), segs=96, cap=False,
               radial=lambda t, z: 1.0 + 0.035 * abs(math.sin(24 * t)))
    mod(sh, 'SOLIDIFY', thickness=0.012); parts.append(sh)
    for z, r in ((0.79, 0.515), (1.33, 0.26)):
        parts.append(lathe("trim", [(r - 0.012, z - 0.012), (r + 0.012, z - 0.012), (r + 0.012, z + 0.012), (r - 0.012, z + 0.012), (r - 0.012, z - 0.012)], fabric("coral", 80), segs=96, cap=False))
    l = bpy.data.lights.new("bulb", 'POINT'); l.energy = 60; l.color = (1.0, 0.72, 0.4); l.shadow_soft_size = 0.08
    lo = link(bpy.data.objects.new("bulb", l)); lo.location = (0, 0, 1.0)
    return parts

def m_lamp_standing(name):
    parts = []
    parts.append(lathe("foot", [(0, 0), (0.36, 0), (0.37, 0.03), (0.3, 0.07), (0.08, 0.1), (0, 0.1)], metal("brass", 0.3), segs=48))
    parts.append(lathe("pole", [(0, 0.08), (0.03, 0.08), (0.028, 1.9), (0.04, 1.92), (0, 1.94)], metal("brass", 0.25), segs=24))
    for z in (0.6, 1.2): parts.append(lathe("ring", [(0, z - 0.02), (0.045, z - 0.02), (0.05, z), (0.045, z + 0.02), (0, z + 0.02)], metal("brass"), segs=24))
    sh = lathe("shade", [(0.48, 1.6), (0.46, 1.62), (0.28, 2.15), (0.26, 2.17)], glow_shade("cream", "#ffb35c", 6), segs=96, cap=False,
               radial=lambda t, z: 1.0 + 0.04 * abs(math.sin(22 * t)))
    mod(sh, 'SOLIDIFY', thickness=0.012); parts.append(sh)
    l = bpy.data.lights.new("bulb", 'POINT'); l.energy = 70; l.color = (1.0, 0.72, 0.4)
    link(bpy.data.objects.new("bulb", l)).location = (0, 0, 1.85)
    return parts

def m_cactus(name, big=True, variant=0):
    parts = []
    pot = ceramic("terracotta" if variant == 0 else "sky", 0.5)
    parts.append(lathe("pot", [(0, 0), (0.34, 0), (0.42, 0.5), (0.47, 0.52), (0.5, 0.62), (0.47, 0.66), (0.4, 0.62), (0.36, 0.2), (0.0, 0.2)], pot, segs=48))
    parts.append(lathe("soil", [(0, 0.55), (0.41, 0.55), (0.41, 0.57), (0, 0.58)], soil(), segs=48))
    g = plant("green" if variant == 0 else "mint")
    if big:
        parts.append(cactus_body("main", 0.17, 1.1, 10, g, (0.02, 0.03, 0.52)))
        parts.append(cactus_body("arm1", 0.11, 0.6, 9, g, (-0.2, -0.05, 0.52), tilt=(0, math.radians(-12), 0)))
        parts.append(cactus_body("arm2", 0.12, 0.75, 9, g, (0.2, -0.08, 0.52), tilt=(math.radians(8), math.radians(10), 0)))
        top = (0.02, 0.03, 1.62)
    else:
        parts.append(cactus_body("main", 0.22, 0.6, 12, g, (0, 0, 0.52)))
        top = (0, 0, 1.12)
    # flower on top
    for k in range(7):
        a = k * 2 * math.pi / 7
        parts.append(pillow("petal", 0.09, 0.05, 0.025, plastic("pink", 0.45, 0.2), (top[0] + math.cos(a) * 0.05, top[1] + math.sin(a) * 0.05, top[2] + 0.01),
                            p=2.0, res=10, wrinkle=0, rot=(0, math.radians(-25), a)))
    parts.append(lathe("pistil", [(0, 0), (0.025, 0), (0.025, 0.03), (0, 0.04)], plastic("mustard"), segs=12, center=(top[0], top[1], top[2])))
    return parts

def m_armchair(name, body="teal", pillows=False, wide=False):
    W = 2.1 if wide else 1.15; D = 1.0; parts = []
    fab = fabric(body, 42); pipe_m = fabric("cream", 80)
    parts.append(rbox("base", (W, D, 0.32), (0, 0, 0.28), fab, r=0.09, segs=5))
    for sx in (-1, 1):
        parts.append(rbox("arm", (0.24, D + 0.02, 0.62), (sx * (W / 2 - 0.12), 0, 0.5), fab, r=0.11, segs=6))
        parts.append(pillow("armtop", 0.28, D + 0.04, 0.12, fab, (sx * (W / 2 - 0.12), 0, 0.8), p=4, wrinkle=0.006, bulge=0.0, pipe_mat=pipe_m))
    parts.append(rbox("back", (W - 0.04, 0.26, 0.78), (0, D / 2 - 0.13, 0.66), fab, r=0.11, segs=6))
    n = 2 if wide else 1; cw = (W - 0.5) / n
    for k in range(n):
        x = -W / 2 + 0.25 + cw * (k + 0.5)
        parts.append(pillow("seat", cw - 0.02, D - 0.3, 0.2, fab, (x, -0.1, 0.53), p=6, wrinkle=0.01, seed=k, bulge=0.02, pipe_mat=pipe_m))
        parts.append(pillow("backcush", cw - 0.04, 0.6, 0.22, fab, (x, D / 2 - 0.32, 0.92), p=4, wrinkle=0.012, seed=k + 5, rot=(math.radians(-78), 0, 0), pipe_mat=pipe_m))
        for bx in (-0.15, 0.15):   # tufted buttons
            for bz in (0.82, 1.02):
                parts.append(lathe("button", [(0, 0), (0.025, 0), (0.028, 0.012), (0, 0.022)], fabric(body, 120), segs=16, center=(x + bx * cw / 0.65, D / 2 - 0.44, bz), rot=(math.pi / 2, 0, 0)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(turned_leg("foot", 0.13, 0.04, wood("walnut", "Z"), (sx * (W / 2 - 0.1), sy * (D / 2 - 0.1), 0)))
    if pillows:
        cols = [("coral", "mustard"), ("teal", "cream")] if body != "coral" else [("mustard", "teal")]
        for k, (c, pc) in enumerate(cols):
            x = (-W / 2 + 0.45) if k == 0 else (W / 2 - 0.45)
            parts.append(pillow("throw", 0.42, 0.42, 0.14, fabric(c, 46), (x, D / 2 - 0.5, 0.86), p=2.4, wrinkle=0.018, seed=k + 9,
                                rot=(math.radians(-70), math.radians(12 if k else -12), math.radians(-15 if k else 15)), pipe_mat=fabric(pc, 80)))
    return parts

def m_frame(name, w, h, art_kind, seed, stand=False, col="honey"):
    parts = []; t = 0.09; dep = 0.07
    fw = wood(col, "X")
    parts.append(rbox("top", (w, dep, t), (0, 0, h - t / 2), fw, r=0.025)); parts.append(rbox("bot", (w, dep, t), (0, 0, t / 2), fw, r=0.025))
    parts.append(rbox("l", (t, dep, h), (-w / 2 + t / 2, 0, h / 2), wood(col, "Z"), r=0.025)); parts.append(rbox("r", (t, dep, h), (w / 2 - t / 2, 0, h / 2), wood(col, "Z"), r=0.025))
    parts.append(rbox("lip", (w - 2 * t + 0.04, dep * 0.5, h - 2 * t + 0.04), (0, 0.01, h / 2), metal("brass", 0.35), r=0.01))
    img = kid_drawing(art_kind, seed)
    parts.append(uv_plane("art", w - 2 * t, h - 2 * t, image_mat(img, f"art{seed}", 0.7), (0, 0.0, h / 2), rot=(math.pi / 2, 0, 0)))
    parts.append(uv_plane("glass", w - 2 * t, h - 2 * t, glass(), (0, -0.018, h / 2), rot=(math.pi / 2, 0, 0)))
    if stand:
        parts.append(rbox("stand", (0.08, 0.04, h * 0.7), (0, 0.22, h * 0.33), fw, r=0.015, rot=(math.radians(-22), 0, 0)))
    return parts

def m_rug_oval(name, cols):
    """Braided oval rug: concentric braided coils in alternating colours."""
    parts = []
    for k in range(9):
        rx, ry = 0.3 + k * 0.1, 0.15 + k * 0.1
        pts = [Vector((math.cos(a) * rx * 1.6, math.sin(a) * ry * 1.6, 0.035)) for a in [i * 2 * math.pi / 96 for i in range(96)]]
        ob = pipe(f"coil{k}", pts, 0.05, fabric(cols[k % len(cols)], 140), closed=True)
        ob.data.bevel_resolution = 2
        tw = ob.modifiers.new("twist", 'DISPLACE')   # braided bumps
        tx = bpy.data.textures.new(f"braid{k}", 'WOOD'); tx.wood_type = 'RINGNOISE'; tx.noise_scale = 0.03
        tw.texture = tx; tw.strength = 0.012
        parts.append(ob)
    parts.append(lathe("centre", [(0, 0.0), (0.45, 0.0), (0.45, 0.045), (0, 0.05)], fabric(cols[0], 140), segs=48))
    parts[-1].scale = (1.0, 0.5, 1)
    return parts

def m_rug_rect(name, kind, cols, seed):
    parts = []; W, L = 1.4, 2.0
    img = rug_pattern(kind, cols, seed)
    top = uv_plane("rugtop", W, L, None, (0, 0, 0.032))
    m, nt, b = (lambda mm: (mm, mm.node_tree, mm.node_tree.nodes["Principled BSDF"]))(bpy.data.materials.new("rug" + str(seed)))
    m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(img)
    tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 1.0
    b.inputs["Sheen Weight"].default_value = 1.0; b.inputs["Sheen Roughness"].default_value = 0.3
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 400; nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; nt.links.new(ns.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    top.data.materials.append(m)
    mod(top, 'SOLIDIFY', thickness=0.03, offset=-1.0)
    parts.append(top)
    # fringe
    import bmesh
    bm = bmesh.new()
    for sy in (-1, 1):
        for i in range(48):
            x = -W / 2 + 0.03 + (W - 0.06) * i / 47
            base = Vector((x, sy * L / 2, 0.02)); tip = Vector((x + random.uniform(-0.02, 0.02), sy * (L / 2 + 0.11 + random.uniform(-0.01, 0.02)), 0.004))
            s = Vector((0.006, 0, 0))
            for f in ((base - s, base + s, tip + s * 0.6, tip - s * 0.6),): bm.faces.new([bm.verts.new(v) for v in f])
    fr = obj_from_bm("fringe", bm, fabric("cream", 200), smooth=False); mod(fr, 'SOLIDIFY', thickness=0.006)
    parts.append(fr)
    return parts


# ───────── more builders ─────────
def place(parts, loc, scale=1.0, rz=0.0):
    tops = [o for o in parts if o.parent is None]
    e = join(tops, "grp"); e.location = loc; e.scale = (scale,) * 3; e.rotation_euler = (0, 0, rz)
    return parts + [e]

def m_chair(name, style="A", cushion=None, frame="honey"):
    parts = []; W, D, sh, bh = 0.95, 0.9, 0.95, 2.0
    wz = wood(frame, "Z"); wx = wood(frame, "X")
    for sx in (-1, 1):
        parts.append(turned_leg("fleg", sh, 0.05, wz, (sx * (W / 2 - 0.07), -D / 2 + 0.07, 0), "spindle" if style == "B" else "taper"))
        parts.append(rbox("rpost", (0.09, 0.09, bh), (sx * (W / 2 - 0.07), D / 2 - 0.07, bh / 2), wz, r=0.03))
        parts.append(finial("fin", 0.05, wz, (sx * (W / 2 - 0.07), D / 2 - 0.07, bh)))
        parts.append(rbox("stretch", (0.04, D - 0.14, 0.04), (sx * (W / 2 - 0.07), 0, 0.28), wood(frame, "Y"), r=0.015))
    parts.append(rbox("stretchx", (W - 0.14, 0.04, 0.04), (0, -D / 2 + 0.07, 0.34), wx, r=0.015))
    parts.append(rbox("seat", (W, D, 0.1), (0, 0, sh), wx, r=0.035))
    if style == "A":
        for k in range(3):
            parts.append(rbox("slat", (W - 0.14, 0.05, 0.14), (0, D / 2 - 0.07, sh + 0.35 + k * 0.25), wx, r=0.03))
    elif style == "B":
        parts.append(rbox("crest", (W - 0.06, 0.08, 0.18), (0, D / 2 - 0.07, bh - 0.15), wx, r=0.04))
        for k in range(5):
            parts.append(turned_leg("spindle", bh - 0.3 - sh - 0.06, 0.025, wz, (-W / 2 + 0.2 + k * (W - 0.4) / 4, D / 2 - 0.07, sh + 0.05), "spindle"))
    else:   # C: upholstered back
        parts.append(pillow("backpad", W - 0.1, bh - sh - 0.2, 0.16, fabric(cushion or "lilac", 42), (0, D / 2 - 0.12, (bh + sh) / 2 + 0.05), p=5,
                            wrinkle=0.01, rot=(math.radians(-90), 0, 0), pipe_mat=fabric("cream", 80)))
    if cushion:
        parts.append(pillow("cush", W - 0.08, D - 0.1, 0.14, fabric(cushion, 42), (0, -0.02, sh + 0.12), p=5, wrinkle=0.012, pipe_mat=fabric("cream", 80)))
        for sx in (-1, 1):   # ties
            parts.append(pipe("tie", [Vector((sx * (W / 2 - 0.12), D / 2 - 0.1, sh + 0.1)), Vector((sx * (W / 2 - 0.05), D / 2 - 0.04, sh + 0.02)), Vector((sx * (W / 2 - 0.02), D / 2 - 0.02, sh - 0.12))], 0.012, fabric(cushion, 80)))
    return parts

def m_stool(name, padded=True):
    parts = []; h = 1.0
    parts.append(lathe("seat", [(0, h - 0.08), (0.48, h - 0.08), (0.52, h - 0.04), (0.52, h), (0.5, h + 0.02), (0, h + 0.02)], wood("honey", "X"), segs=48))
    if padded:
        parts.append(lathe("pad", [(0, h + 0.02), (0.46, h + 0.02), (0.47, h + 0.08), (0.4, h + 0.13), (0, h + 0.15)], fabric("berry", 42), segs=48))
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        lg = turned_leg("leg", h, 0.045, wood("honey", "Z"), (math.cos(a) * 0.3, math.sin(a) * 0.3, 0), "spindle")
        lg.rotation_euler = (math.sin(a) * -0.12, math.cos(a) * 0.12, 0); parts.append(lg)
    pts = [Vector((math.cos(t) * 0.36, math.sin(t) * 0.36, 0.38)) for t in [i * 2 * math.pi / 48 for i in range(48)]]
    parts.append(pipe("ring", pts, 0.022, wood("honey", "X"), closed=True))
    return parts

def m_table(name, w, d, h, low=False):
    parts = []
    parts.append(rbox("top", (w, d, 0.09), (0, 0, h - 0.045), wood("honey", "X"), r=0.035, segs=4))
    parts.append(rbox("apronx", (w - 0.2, d - 0.2, 0.14), (0, 0, h - 0.16), wood("walnut", "X"), r=0.02))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(turned_leg("leg", h - 0.09, 0.06 if not low else 0.07, wood("walnut", "Z"), (sx * (w / 2 - 0.14), sy * (d / 2 - 0.14), 0), "taper"))
    if low:
        parts.append(rbox("shelf", (w - 0.3, d - 0.3, 0.05), (0, 0, h * 0.3), wood("honey", "X"), r=0.02))
        parts += place(book("tb1", 0.1, 0.5, 0.36, "coral", ry=math.pi / 2), (0.15, 0, h * 0.3 + 0.03))
    return parts

def drawer(name, w, h, center, col, knob_col="brass"):
    x, y, z = center; ps = []
    ps.append(rbox(name, (w, 0.05, h), (x, y, z), painted(col, 0.35, 0.6), r=0.025))
    ps.append(rbox(name + "_in", (w - 0.12, 0.02, h - 0.12), (x, y - 0.03, z), painted(col, 0.3, 0.7), r=0.02))
    ps.append(knob(name + "_k", 0.035, metal(knob_col), (x, y - 0.04, z)))
    return ps

def m_cabinet(name, wide=False, decorated=False, col="mint"):
    parts = []; W = 2.0 if wide else 1.0; D = 0.85; H = 1.15
    parts.append(rbox("body", (W, D, H - 0.12), (0, 0, 0.12 + (H - 0.12) / 2), painted(col, 0.4, 0.5), r=0.03))
    parts.append(rbox("top", (W + 0.08, D + 0.06, 0.07), (0, 0.0, H + 0.03), wood("honey", "X"), r=0.03))
    cols, rows = (2, 3) if wide else (1, 2)
    dw = (W - 0.1) / cols; dh = (H - 0.24) / rows
    for c in range(cols):
        for r in range(rows):
            parts += drawer(f"dr{c}{r}", dw - 0.05, dh - 0.05, (-W / 2 + 0.05 + dw * (c + 0.5), -D / 2 - 0.02, 0.17 + dh * (r + 0.5)), col)
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(lathe("bun", [(0, 0), (0.05, 0), (0.07, 0.05), (0.06, 0.1), (0.05, 0.12), (0, 0.12)], wood("walnut", "Z"), segs=20, center=(sx * (W / 2 - 0.08), sy * (D / 2 - 0.08), 0)))
    if decorated:
        top = H + 0.065
        parts += place(m_cactus("dc", False, 1), (W / 2 - 0.3, 0.05, top), 0.35)
        parts += place(m_frame("df", 0.5, 0.62, "tall", 11, stand=True), (-W / 2 + 0.3, 0.1, top), 0.7, 0.25)
        if wide:
            parts += place(m_lamp_table("dl"), (0.05, 0.1, top), 0.45)
    return parts

def m_shelf(name, W, style="A", decorated=False):
    parts = []; D = 0.5; z = 0.6
    parts.append(rbox("plank", (W, D, 0.08), (0, 0, z), wood("honey", "X"), r=0.025))
    if style == "A":
        for sx in (-1, 1):
            br = lathe("bracket", [(0, 0), (0.05, 0), (0.05, 0.02), (0, 0.02)], metal("brass"), segs=4)
            parts.append(rbox("brk", (0.06, D * 0.8, 0.06), (sx * (W / 2 - 0.25), 0.02, z - 0.07), metal("brass", 0.3), r=0.02))
            parts.append(pipe("brace", [Vector((sx * (W / 2 - 0.25), D / 2 - 0.02, z - 0.35)), Vector((sx * (W / 2 - 0.25), -D / 2 + 0.1, z - 0.06))], 0.02, metal("brass", 0.3)))
            bpy.data.objects.remove(br)
        parts.append(rbox("wallplate", (W * 0.9, 0.03, 0.4), (0, D / 2 + 0.015, z - 0.2), wood("walnut", "X"), r=0.01))
    else:
        for sx in (-1, 1):
            parts.append(rbox("end", (0.09, D, 0.42), (sx * (W / 2 - 0.045), 0, z + 0.17), wood("walnut", "Z"), r=0.035))
    if decorated:
        x = -W / 2 + 0.25; R = random.Random(3)
        for i, c in enumerate(["coral", "teal", "mustard", "berry", "blue"][: 3 if W < 1.5 else 5]):
            bw = R.uniform(0.07, 0.1); bh = R.uniform(0.4, 0.55)
            parts += book(f"sb{i}", bw, bh, 0.34, c, center=(x, 0, z + 0.04))
            x += bw + 0.008
        parts += place(m_cactus("sc", False, 0), (W / 2 - 0.25, 0, z + 0.04), 0.3)
        if W >= 1.5:
            parts += place(m_frame("sf", 0.5, 0.62, "tall", 12, stand=True), (0.15, 0.05, z + 0.04), 0.55, 0.2)
    return parts

def m_brick(name):
    parts = [rbox("body", (1.6, 0.8, 0.58), (0, 0, 0.29), plastic("red", 0.25, 0.4), r=0.04)]
    for i in range(4):
        for j in range(2):
            parts.append(lathe("stud", [(0, 0.58), (0.13, 0.58), (0.13, 0.72), (0.115, 0.74), (0, 0.74)], plastic("red", 0.25, 0.4), segs=32, center=(-0.6 + i * 0.4, -0.2 + j * 0.4, 0)))
    return parts

def m_coin(name):
    import bmesh
    parts = [lathe("coin", [(0, 0), (0.95, 0), (1.0, 0.04), (1.0, 0.14), (0.95, 0.18), (0.88, 0.18), (0.86, 0.15), (0, 0.15)], metal("brass", 0.18), segs=96,
                   radial=lambda t, z: 1.0 + (0.012 * (math.cos(t * 60) > 0) if 0.03 < z < 0.16 else 0), rot=(math.pi / 2, 0, 0), center=(0, 0, 1.0))]
    bm = bmesh.new(); pts = []
    for k in range(10):
        r = 0.55 if k % 2 == 0 else 0.24; a = math.pi / 2 + k * math.pi / 5
        pts.append(bm.verts.new((math.cos(a) * r, 0, math.sin(a) * r)))
    f = bm.faces.new(pts); ex = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ex["geom"] if isinstance(e, bmesh.types.BMVert)]: v.co.y -= 0.06
    st = obj_from_bm("star", bm, metal("brass", 0.12), smooth=False); st.location = (0, -0.15, 1.0)
    mod(st, 'BEVEL', width=0.015, segments=2)
    parts.append(st)
    return parts

def m_flag(name):
    import bmesh
    parts = [lathe("pole", [(0, 0), (0.05, 0), (0.045, 2.0), (0, 2.0)], metal("brass", 0.3), segs=24),
             lathe("ball", [(0, 1.98), (0.05, 1.98), (0.09, 2.05), (0.05, 2.12), (0, 2.13)], metal("brass", 0.2), segs=24),
             lathe("base", [(0, 0), (0.3, 0), (0.32, 0.05), (0.25, 0.09), (0, 0.09)], wood("walnut", "X"), segs=40)]
    bm = bmesh.new(); res = 30; g = []
    uvl = bm.loops.layers.uv.new()
    for j in range(res + 1):
        row = []
        for i in range(res + 1):
            u, v = i / res, j / res
            x = 0.05 + u * 1.1; z = 1.25 + v * 0.7; y = 0.12 * u * math.sin(u * 7 + v * 1.5)
            row.append(bm.verts.new((x, y, z)))
        g.append(row)
    for j in range(res):
        for i in range(res):
            f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
            for l, (di, dj) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uvl].uv = ((i + di) / res, (j + dj) / res)
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (512, 320), (240, 70, 60)); d = ImageDraw.Draw(im)
    d.ellipse([180, 70, 330, 230], fill=(40, 215, 190), outline=(255, 255, 255), width=10)
    d.ellipse([215, 110, 245, 150], fill="white"); d.ellipse([265, 110, 295, 150], fill="white")
    d.ellipse([224, 122, 238, 142], fill="black"); d.ellipse([274, 122, 288, 142], fill="black")
    pth = os.path.join(TEX, "flag.png"); im.save(pth)
    cl = obj_from_bm("cloth", bm, image_mat(pth, "flag", 0.9)); mod(cl, 'SOLIDIFY', thickness=0.015)
    parts.append(cl)
    return parts

# ═════════════════════════ registry ═════════════════════════
MODELS = {
    "pillow_A": lambda n: m_pillow(n, "coral", "mustard"),
    "pillow_B": lambda n: m_pillow(n, "teal", "cream", 1.3, 0.85, 0.3),
    "bed_single_A": lambda n: m_bed(n, 1.05, posts=False, blanket="coral"),
    "bed_single_B": lambda n: m_bed(n, 1.05, posts=True, blanket="teal"),
    "bed_double_A": lambda n: m_bed(n, 1.6, posts=False, blanket="mustard", pillows=2),
    "bed_double_B": lambda n: m_bed(n, 1.6, posts=True, blanket="lilac", pillows=2, frame="walnut"),
    "book_set": lambda n: m_books(n),
    "book_single": lambda n: m_books(n, True),
    "lamp_table": m_lamp_table,
    "lamp_standing": m_lamp_standing,
    "cactus_medium_A": lambda n: m_cactus(n, True, 0),
    "cactus_medium_B": lambda n: m_cactus(n, True, 1),
    "cactus_small_A": lambda n: m_cactus(n, False, 0),
    "cactus_small_B": lambda n: m_cactus(n, False, 1),
    "armchair": lambda n: m_armchair(n, "teal"),
    "armchair_pillows": lambda n: m_armchair(n, "mustard", True),
    "couch": lambda n: m_armchair(n, "coral", False, True),
    "couch_pillows": lambda n: m_armchair(n, "teal", True, True),
    "pictureframe_large_A": lambda n: m_frame(n, 1.2, 1.5, "tall", 1),
    "pictureframe_large_B": lambda n: m_frame(n, 2.0, 1.2, "wide", 2),
    "pictureframe_medium": lambda n: m_frame(n, 0.9, 1.15, "tall", 3, col="walnut"),
    "pictureframe_standing_A": lambda n: m_frame(n, 0.7, 0.9, "tall", 4, stand=True),
    "pictureframe_standing_B": lambda n: m_frame(n, 0.95, 0.65, "wide", 5, stand=True, col="walnut"),
    "rug_oval_A": lambda n: m_rug_oval(n, ["coral", "mustard", "cream", "teal"]),
    "rug_oval_B": lambda n: m_rug_oval(n, ["teal", "sky", "cream", "berry"]),
    "rug_rectangle_A": lambda n: m_rug_rect(n, "diamond", [(240, 90, 70), (255, 200, 60), (255, 240, 210), (60, 160, 150)], 1),
    "rug_rectangle_B": lambda n: m_rug_rect(n, "diamond", [(40, 150, 160), (255, 240, 210), (240, 100, 120), (255, 190, 60)], 2),
    "rug_rectangle_stripes_A": lambda n: m_rug_rect(n, "stripes", [(255, 240, 210), (240, 90, 70), (255, 190, 50), (60, 170, 160)], 3),
    "rug_rectangle_stripes_B": lambda n: m_rug_rect(n, "stripes", [(40, 60, 140), (255, 190, 50), (255, 240, 210), (230, 80, 120)], 4),
    "chair_A": lambda n: m_chair(n, "A", "teal"),
    "chair_A_wood": lambda n: m_chair(n, "A", None, "walnut"),
    "chair_B": lambda n: m_chair(n, "B", "coral"),
    "chair_B_wood": lambda n: m_chair(n, "B", None),
    "chair_C": lambda n: m_chair(n, "C", "lilac"),
    "chair_stool": lambda n: m_stool(n, True),
    "chair_stool_wood": lambda n: m_stool(n, False),
    "table_low": lambda n: m_table(n, 2.2, 1.3, 0.5, True),
    "table_medium": lambda n: m_table(n, 1.8, 1.8, 0.95),
    "table_medium_long": lambda n: m_table(n, 2.6, 1.6, 0.95),
    "table_small": lambda n: m_table(n, 1.0, 1.0, 1.0),
    "cabinet_small": lambda n: m_cabinet(n, False, False, "mint"),
    "cabinet_small_decorated": lambda n: m_cabinet(n, False, True, "sky"),
    "cabinet_medium": lambda n: m_cabinet(n, True, False, "coral"),
    "cabinet_medium_decorated": lambda n: m_cabinet(n, True, True, "lilac"),
    "shelf_A_big": lambda n: m_shelf(n, 2.0, "A"),
    "shelf_A_small": lambda n: m_shelf(n, 1.0, "A"),
    "shelf_B_large": lambda n: m_shelf(n, 2.0, "B"),
    "shelf_B_large_decorated": lambda n: m_shelf(n, 2.0, "B", True),
    "shelf_B_small": lambda n: m_shelf(n, 1.0, "B"),
    "shelf_B_small_decorated": lambda n: m_shelf(n, 1.0, "B", True),
    "pictureframe_small_A": lambda n: m_frame(n, 0.6, 0.75, "tall", 6, col="walnut"),
    "pictureframe_small_B": lambda n: m_frame(n, 0.85, 0.55, "wide", 7),
    "pictureframe_small_C": lambda n: m_frame(n, 0.6, 0.6, "tall", 8, col="walnut"),
    "brick": m_brick,
    "coin": m_coin,
    "flag": m_flag,
}

def build(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for k in list(globals().get("_mats_cache", {})): pass
    import hero_lib; hero_lib._mats.clear()
    parts = MODELS[name](name)
    objs = [o for o in bpy.context.scene.objects if o.type in ('MESH', 'CURVE', 'EMPTY', 'LIGHT')]
    normalize([o for o in objs if o.parent is None], 2.0)
    studio()
    frame_and_render(os.path.join(OUT, name + ".png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, name + ".blend"), compress=True)
    print("RENDERED", name, flush=True)

for n in MODELS:
    if ONLY and n not in ONLY: continue
    try:
        build(n)
    except Exception as e:
        import traceback; traceback.print_exc(); print("FAILED", n, e, flush=True)
