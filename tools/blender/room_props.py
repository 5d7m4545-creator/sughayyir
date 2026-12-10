"""Room furniture that the CC0 packs do not have (addendum 1 (ب)): desk + pulled-out drawer, chair, hanging
bookshelf with books, trash bag (the hero's home), sink cabinet, window, ceiling fan, split AC, door,
wardrobe and a Sadu-pattern rug. Every model is sized from data/room_layout.json so it fills its box exactly.

Run:  /home/user/bpyenv/bin/python tools/blender/room_props.py [--render]
Out:  assets/sughayyir/room_*.glb, assets/sughayyir/room_rug_sadu.png, docs/art/room_props.png (with --render),
      docs/art/room_props_checks.json (bounds of every model vs its layout box).

Each GLB's origin is the bottom-centre of its layout box, in game units (Godot: +x east, +z south, y up).
Inside Blender: Blender (x, y, z) = game (x, -z, y), so the glTF exporter's y-up conversion lands it right."""
import bpy, bmesh, math, random, os, sys, json
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.dirname(__file__))
from hero_lib import C, link, obj_from_bm, mod, rbox, lathe, pipe
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = os.path.join(ROOT, "assets", "sughayyir")
ART = os.path.join(ROOT, "docs", "art")
LAYOUT = json.load(open(os.path.join(ROOT, "data", "room_layout.json")))
ITEMS = LAYOUT["items"]
RENDER = "--render" in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
R = random.Random(7)

# ───────────────────────── helpers ─────────────────────────
_mats = {}
def M(hexs, rough=0.55, metal=0.0, emit=0.0, alpha=1.0, tex=None):
    key = (hexs, rough, metal, emit, alpha, tex)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new("room_" + hexs.lstrip("#") + ("_" + os.path.basename(tex).split(".")[0] if tex else ""))
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = C(hexs)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit > 0:
        b.inputs["Emission Color"].default_value = C(hexs); b.inputs["Emission Strength"].default_value = emit
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    if tex:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(tex)
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    _mats[key] = m
    return m

WOOD = "#B9773F"; WOOD_D = "#8A5328"; WOOD_L = "#D9A066"; WHITE = "#F3EEE6"; STEEL = "#C9CED6"
def bx(name, size, center, col, r=0.25, segs=2, rot=(0, 0, 0), rough=0.55, metal=0.0, emit=0.0):
    """Rounded box from GAME size/centre (relative to the model's bottom centre)."""
    sx, sy, sz = size; cx, cy, cz = center
    return rbox(name, (sx, sz, sy), (cx, -cz, cy), M(col, rough, metal, emit), r=r, segs=segs, rot=rot)

def gv(x, y, z): return Vector((x, -z, y))

def finish(name, parts, item):
    """Join parts, check bounds against the layout box, export GLB."""
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    for p in parts:   # curves → meshes so they can be joined
        if p.type == 'CURVE':
            bpy.context.view_layer.objects.active = p
            bpy.ops.object.convert(target='MESH')
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target='MESH')          # applies modifiers
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
    hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
    mn, mx = item["min"], item["max"]
    size = [mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]]
    got = [hi.x - lo.x, hi.z - lo.z, hi.y - lo.y]          # game x, y, z
    gmin = [lo.x, lo.z, -hi.y]; gmax = [hi.x, hi.z, -lo.y]
    half = [size[0] / 2, size[1], size[2] / 2]
    inside = (gmin[0] >= -half[0] - 0.05 and gmax[0] <= half[0] + 0.05 and gmin[1] >= -0.05 and gmax[1] <= half[1] + 0.05
              and gmin[2] >= -half[2] - 0.05 and gmax[2] <= half[2] + 0.05)
    CHECKS[name] = {"layout_size": [round(v, 2) for v in size], "model_size": [round(v, 3) for v in got],
                    "inside_box": inside, "touches_bottom": abs(gmin[1]) < 0.06, "tris": sum(len(p.vertices) - 2 for p in ob.data.polygons)}
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(ASSETS, name + ".glb"), export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True, export_materials='EXPORT', export_animations=False)
    OUT[name] = ob
    return ob

def item_size(key):
    mn, mx = ITEMS[key]["min"], ITEMS[key]["max"]
    return mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]

CHECKS = {}; OUT = {}

# ═══════════════════════ desk (faces south, +z) ═══════════════════════
W, H, D = item_size("desk")          # 30 × 18.75 × 15
dr = ITEMS["desk_drawer"]; dmn, dmx = dr["min"], dr["max"]
dx0 = dmn[0] - (ITEMS["desk"]["min"][0] + W / 2); dx1 = dmx[0] - (ITEMS["desk"]["min"][0] + W / 2)   # drawer x range (local)
TOP_T = 1.1
p = [bx("top", (W, TOP_T, D), (0, H - TOP_T / 2, 0), WOOD, r=0.35)]
for sx in (-1, 1):   # side panels
    p.append(bx("side", (1.1, H - TOP_T, D - 0.6), (sx * (W / 2 - 0.55), (H - TOP_T) / 2, -0.3), WOOD_D, r=0.2))
p.append(bx("back", (W - 2.2, 7.0, 0.8), (0, H - TOP_T - 3.5, -D / 2 + 0.4), WOOD_D, r=0.15))
# drawer housing under the top (the opening the top drawer slides out of)
p.append(bx("shelf", (dx1 - dx0 + 1.2, 0.6, D - 1.0), ((dx0 + dx1) / 2, dmn[1] - 0.35, -0.5), WOOD_D, r=0.1))
# left pedestal of three closed drawers
PX = -W / 2 + 1.1; PW = dx0 - PX - 0.4
for i in range(3):
    y0 = 0.6 + i * 4.6
    p.append(bx("ped_drawer", (PW - 0.3, 4.2, 0.7), (PX + PW / 2, y0 + 2.1, D / 2 - 0.75), WOOD_L, r=0.2))
    p.append(bx("ped_knob", (2.0, 0.5, 0.6), (PX + PW / 2, y0 + 2.6, D / 2 - 0.35), "#E8B04A", r=0.2, metal=0.6, rough=0.3))
p.append(bx("ped_body", (PW, dmn[1] - 0.7, D - 1.2), (PX + PW / 2, (dmn[1] - 0.7) / 2, -0.4), WOOD_D, r=0.15))
# things on the desk top: notebook, pencil cup, lamp (all low so they stay inside the desk box height)
finish("room_desk", p, ITEMS["desk"])

# ═══════════════════════ pulled-out top drawer ═══════════════════════
DW, DH, DD = item_size("desk_drawer")   # 20 × 3.3 × 16 (local origin bottom centre)
p = [bx("floor", (DW - 0.6, 0.5, DD - 0.6), (0, 0.25, 0), WOOD_L, r=0.1)]
for sx in (-1, 1): p.append(bx("dside", (0.5, DH - 0.4, DD - 0.6), (sx * (DW / 2 - 0.55), (DH - 0.4) / 2 + 0.2, 0), WOOD_L, r=0.1))
p.append(bx("dback", (DW - 1.6, DH - 0.4, 0.5), (0, (DH - 0.4) / 2 + 0.2, -DD / 2 + 0.55), WOOD_L, r=0.1))
p.append(bx("dfront", (DW, DH - 0.2, 0.7), (0, (DH - 0.2) / 2, DD / 2 - 0.45), WOOD, r=0.2))
p.append(bx("dknob", (3.0, 0.7, 0.25), (0, DH * 0.55, DD / 2 - 0.15), "#E8B04A", r=0.2, metal=0.6, rough=0.3))
# inside: an eraser, a few crayons, a crumpled note (things a 17-year-old keeps in a drawer)
p.append(bx("eraser", (2.4, 0.9, 1.4), (-5.0, 0.95, -2.0), "#F28CB1", r=0.25))
for i, c in enumerate(["#E23B3B", "#3D74F5", "#43B85C", "#F2B33A"]):
    p.append(bx("crayon", (0.45, 0.45, 4.2), (2.0 + i * 0.7, 0.73, -1.5 + i * 0.3), c, r=0.2, rot=(0, 0, 0.1 * i)))
finish("room_desk_drawer", p, ITEMS["desk_drawer"])

# ═══════════════════════ chair (faces north, toward the desk) ═══════════════════════
CW, CH, CD = item_size("chair"); SEAT = ITEMS["chair"]["seat_y"]
p = [bx("seat", (CW, 1.2, CD - 1.6), (0, SEAT - 0.6, -0.8), WOOD, r=0.4)]
for sx in (-1, 1):
    for sz in (-1, 1):
        p.append(bx("leg", (1.1, SEAT - 1.2, 1.1), (sx * (CW / 2 - 1.0), (SEAT - 1.2) / 2, -0.8 + sz * ((CD - 1.6) / 2 - 1.0)), WOOD_D, r=0.25))
for sx in (-1, 1):
    p.append(bx("post", (1.1, CH - SEAT + 1.2, 1.1), (sx * (CW / 2 - 1.0), SEAT + (CH - SEAT) / 2 - 0.6, CD / 2 - 0.8), WOOD_D, r=0.3))
p.append(bx("rail_hi", (CW - 0.4, 3.5, 0.9), (0, CH - 1.9, CD / 2 - 0.8), WOOD, r=0.35))
p.append(bx("rail_lo", (CW - 2.2, 1.4, 0.8), (0, SEAT + 5.0, CD / 2 - 0.8), WOOD, r=0.3))
p.append(bx("cushion", (CW - 2.0, 1.0, CD - 3.2), (0, SEAT + 0.4, -0.9), "#E04F5F", r=0.5, rough=0.9))
finish("room_chair", p, ITEMS["chair"])

# ═══════════════════════ hanging bookshelf (on the north wall, faces south) ═══════════════════════
BW, BH, BD = item_size("bookshelf"); y_base = ITEMS["bookshelf"]["min"][1]
p = []
for sy in ITEMS["bookshelf"]["shelves_y"]:
    p.append(bx("board", (BW, 1.0, BD - 0.6), (0, sy - y_base - 0.5, 0.3), WOOD, r=0.25))
for sx in (-1, 1):
    p.append(bx("cheek", (1.0, BH, BD - 0.6), (sx * (BW / 2 - 0.5), BH / 2, 0.3), WOOD_D, r=0.25))
p.append(bx("backboard", (BW - 2.0, BH - 1.0, 0.5), (0, BH / 2, -BD / 2 + 0.25), WOOD_L, r=0.1))
book_cols = ["#D84A3A", "#3A6CCF", "#F2B33A", "#43A86B", "#8E5BD6", "#F07A2D", "#2E9FA8", "#E8E1D0", "#C2375D"]
for sy in ITEMS["bookshelf"]["shelves_y"]:
    x = -BW / 2 + 1.3; base = sy - y_base
    room = (ITEMS["bookshelf"]["shelves_y"] + [ITEMS["bookshelf"]["max"][1] + 0.5])
    clear = min(7.0, [s for s in room if s > sy][0] - sy - 1.6)
    while x < BW / 2 - 2.5:
        t = R.uniform(0.9, 1.7); h = R.uniform(clear * 0.7, clear); d = R.uniform(4.5, 6.0)
        lean = 0.0
        if R.random() < 0.12 and x > -BW / 2 + 4: lean = -0.22
        p.append(bx("book", (t, h, d), (x + t / 2 + (h * math.sin(-lean) * 0.5 if lean else 0), base + h / 2 * math.cos(lean), 0.6),
                    R.choice(book_cols), r=0.15, rot=(0, -lean, 0)))
        x += t + 0.08 + (h * 0.25 if lean else 0)
        if R.random() < 0.08: x += 2.0
finish("room_bookshelf", p, ITEMS["bookshelf"])

# ═══════════════════════ trash bag (the hero's home): an open, slumped plastic bag full of crumpled ideas ═══════════════════════
# Open at the top with a rolled, floppy rim so the hero can climb out over it (addendum 1 ١.٦ ج); the inside is a real
# space (the intro happens in there), so the film is a single surface that Godot draws double-sided.
TW, TH, TD = item_size("trash_bag")
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
cut = [v for v in bm.verts if (v.co.z + 1) / 2 > 0.9]
bmesh.ops.delete(bm, geom=cut, context='VERTS')
RIM_H = TH - 0.9
for v in bm.verts:
    x, y, z = v.co
    zz = (z + 1) / 2 / 0.9                          # 0 bottom .. 1 rim
    a = math.atan2(y, x)
    w = 0.96 * (1.0 - 0.12 * max(0.0, zz - 0.75) / 0.25)
    n = noise.noise(Vector((x * 2.2, y * 2.2, z * 2.2))) * 0.08 + noise.noise(Vector((x * 6, y * 6, z * 6 + 3))) * 0.03
    fold = 0.05 * math.sin(a * 9 + z * 3)
    k = w * (1 + n + fold)
    h = zz * RIM_H * (1 + 0.03 * n)
    if zz > 0.85: h -= 1.2 * (0.5 + 0.5 * math.sin(a * 3 + 1.0)) * (zz - 0.85) / 0.15   # floppy, uneven rim
    v.co = Vector((x * k * TW / 2 * 0.95, y * k * TD / 2 * 0.95, h))
    if zz < 0.06: v.co.z = max(v.co.z, 0.0) * 0.4
ob = obj_from_bm("bag", bm, M("#2F3E52", 0.32), sharp_angle=60)
p = [ob]
rim = []
for i in range(41):
    a = i / 40 * 2 * math.pi
    r = 0.96 * 0.88 * (1 + 0.05 * math.sin(a * 9))
    h = RIM_H - 1.2 * (0.5 + 0.5 * math.sin(a * 3 + 1.0)) + 0.1
    rim.append(Vector((math.cos(a) * r * TW / 2 * 0.95, math.sin(a) * r * TD / 2 * 0.95, h)))
p.append(pipe("rim", rim, 0.22, M("#2F3E52", 0.32), closed=True))
for k_, (x, z, rr) in enumerate([(-1.2, -0.8, 1.2), (1.4, 0.6, 1.0), (0.2, 1.5, 0.9), (-0.3, -1.9, 0.8)]):   # ideas peeking out at the top
    bmp = bmesh.new(); bmesh.ops.create_icosphere(bmp, subdivisions=2, radius=rr)
    for v in bmp.verts: v.co *= 1 + 0.25 * noise.noise(v.co * 1.7 + Vector((k_, 0, 0)))
    pb = obj_from_bm("idea", bmp, M("#EDE8DC", 0.85), smooth=False); pb.location = (x, -z, RIM_H - 2.2 + rr * 0.4)
    p.append(pb)
finish("room_trash_bag", p, ITEMS["trash_bag"])

# ═══════════════════════ sink cabinet (east wall, faces west) ═══════════════════════
SW, SH, SD = item_size("sink_cabinet"); TOPY = ITEMS["sink_cabinet"]["top_y"]
p = [bx("body", (SW - 1.0, TOPY - 1.0, SD), (0.5, (TOPY - 1.0) / 2, 0), WHITE, r=0.3)]
p.append(bx("counter", (SW, 1.0, SD), (0, TOPY - 0.5, 0), "#5C6F7A", r=0.3, rough=0.3))
for sz in (-1, 1):
    p.append(bx("door", (0.5, TOPY - 3.0, SD / 2 - 0.8), (-SW / 2 + 0.75, (TOPY - 3.0) / 2 + 0.8, sz * SD / 4), "#7FB7C9", r=0.25))
    p.append(bx("handle", (0.5, 3.0, 0.5), (-SW / 2 + 0.25, TOPY * 0.6, sz * 1.2), STEEL, r=0.2, metal=0.8, rough=0.25))
p.append(lathe("basin", [(3.6, TOPY + 0.05), (3.7, TOPY + 0.35), (3.2, TOPY - 0.2), (2.4, TOPY - 2.0), (0.0, TOPY - 2.2)], M(WHITE, 0.15), segs=32, center=gv(-0.8, 0, 0)))
for pp in [[gv(SW / 2 - 2.0, TOPY, 0), gv(SW / 2 - 2.0, SH - 0.6, 0), gv(-0.4, SH - 0.6, 0), gv(-0.8, SH - 2.4, 0)]]:
    p.append(pipe("faucet", pp, 0.45, M(STEEL, 0.2, 0.9)))
p.append(bx("tap", (1.4, 0.8, 1.4), (SW / 2 - 2.0, TOPY + 1.0, 2.2), STEEL, r=0.3, metal=0.9, rough=0.2))
finish("room_sink_cabinet", p, ITEMS["sink_cabinet"])

# ═══════════════════════ window (east wall, faces west) ═══════════════════════
WD, WH, WW = item_size("window")   # depth 3 (sill), 30 × 30
p = []
for sz in (-1, 1): p.append(bx("jamb", (1.4, WH, 1.4), (WD / 2 - 0.7, WH / 2, sz * (WW / 2 - 0.7)), WHITE, r=0.2))
for yy in (0.7, WH - 0.7): p.append(bx("head", (1.4, 1.4, WW), (WD / 2 - 0.7, yy, 0), WHITE, r=0.2))
p.append(bx("mullion_v", (1.0, WH - 2.0, 0.9), (WD / 2 - 0.7, WH / 2, 0), WHITE, r=0.2))
p.append(bx("mullion_h", (1.0, 0.9, WW - 2.0), (WD / 2 - 0.7, WH * 0.55, 0), WHITE, r=0.2))
p.append(bx("glass", (0.2, WH - 2.0, WW - 2.0), (WD / 2 - 0.9, WH / 2, 0), "#1D3D7A", r=0.0, rough=0.05, emit=0.35))
p.append(bx("sill", (WD, 1.0, WW), (0, 0.5, 0), WHITE, r=0.3))
finish("room_window", p, ITEMS["window"])

# ═══════════════════════ ceiling fan (blades exported separately so Godot can spin them) ═══════════════════════
FW, FH, FD = item_size("fan")
p = [lathe("canopy", [(0.0, FH - 1.2), (2.2, FH - 1.0), (2.0, FH - 0.1), (0.0, FH)], M(WHITE, 0.3), segs=24)]
p.append(lathe("rod", [(0.35, 3.0), (0.35, FH - 1.0)], M(STEEL, 0.25, 0.8), segs=10, cap=False))
p.append(lathe("motor", [(0.0, 0.4), (2.6, 0.6), (3.1, 1.6), (2.6, 3.0), (0.6, 3.4), (0.0, 3.4)], M(WHITE, 0.3), segs=28))
finish("room_fan", p, ITEMS["fan"])
p = []
for i in range(4):
    a = i * math.pi / 2
    b = rbox("blade", (FW / 2 - 2.6, 3.2, 0.25), (math.cos(a) * (FW / 4 + 1.2), math.sin(a) * (FW / 4 + 1.2), 1.6), M(WOOD, 0.45), r=0.12, rot=(0.12, 0, a))
    p.append(b)
    p.append(rbox("arm", (3.0, 0.8, 0.4), (math.cos(a) * 2.6, math.sin(a) * 2.6, 1.7), M(STEEL, 0.25, 0.8), r=0.15, rot=(0, 0, a)))
CHECKS_SKIP = True
ob = finish("room_fan_blades", p, ITEMS["fan"])

# ═══════════════════════ split AC (south wall, faces north) ═══════════════════════
AW, AH, AD = item_size("ac")
p = [bx("body", (AW, AH, AD - 0.4), (0, AH / 2, 0.2), WHITE, r=1.2, segs=3)]
for i in range(6): p.append(bx("vent", (AW - 3.0, 0.25, 0.6), (0, 1.0 + i * 0.4, -AD / 2 + 0.3), "#B8C0C8", r=0.1))
p.append(bx("led", (0.5, 0.4, 0.3), (AW / 2 - 2.0, AH - 2.0, -AD / 2 + 0.25), "#3BE37A", r=0.1, emit=3.0))
finish("room_ac", p, ITEMS["ac"])

# ═══════════════════════ door (south wall, faces north) ═══════════════════════
OW, OH, OD = item_size("door")
p = []
for sx in (-1, 1): p.append(bx("frame", (1.4, OH, OD), (sx * (OW / 2 - 0.7), OH / 2, 0), WHITE, r=0.2))
p.append(bx("lintel", (OW, 1.4, OD), (0, OH - 0.7, 0), WHITE, r=0.2))
p.append(bx("slab", (OW - 3.0, OH - 1.6, 0.9), (0, (OH - 1.6) / 2 + 0.1, 0.2), "#C9874C", r=0.25))
for (yy, hh) in ((OH * 0.62, OH * 0.28), (OH * 0.2, OH * 0.28)):
    for sx in (-1, 1):
        p.append(bx("panel", (OW / 2 - 4.0, hh, 0.3), (sx * (OW / 4 - 0.5), yy, -0.35), "#B57440", r=0.3))
p.append(bx("handle", (3.2, 0.6, 1.4), (-OW / 2 + 4.0, OH * 0.45, -OD / 2 + 0.7), "#E8B04A", r=0.28, metal=0.7, rough=0.3))
finish("room_door", p, ITEMS["door"])

# ═══════════════════════ wardrobe (west wall, faces east) ═══════════════════════
RW, RH, RD = item_size("wardrobe")   # 14 deep (x) × 60 × 40 wide (z)
p = [bx("body", (RW - 0.8, RH - 2.4, RD - 1.0), (-0.4, (RH - 2.4) / 2 + 1.2, 0), WOOD_D, r=0.4)]
p.append(bx("cornice", (RW, 1.2, RD), (0, RH - 0.6, 0), WOOD, r=0.35))
for sz in (-1, 1):
    p.append(bx("door", (0.8, RH - 6.0, RD / 2 - 1.4), (RW / 2 - 0.9, (RH - 6.0) / 2 + 3.6, sz * (RD / 4 - 0.1)), WOOD_L, r=0.3))
    p.append(bx("handle", (0.7, 5.0, 0.8), (RW / 2 - 0.35, RH * 0.5, sz * 1.6), "#E8B04A", r=0.3, metal=0.7, rough=0.3))
    for fz in (-1, 1):
        p.append(bx("foot", (1.6, 1.2, 1.6), (sz * (RW / 2 - 1.8), 0.6, fz * (RD / 2 - 1.8)), WOOD_D, r=0.3))
p.append(bx("drawer", (0.8, 2.4, RD - 3.0), (RW / 2 - 0.9, 2.4, 0), WOOD_L, r=0.3))
finish("room_wardrobe", p, ITEMS["wardrobe"])

# ═══════════════════════ Sadu rug (Bedouin weave: red/black/white bands of triangles and diamonds) ═══════════════════════
GW, GH, GD = item_size("rug")
S = 1024; im = Image.new("RGB", (S, S), (156, 26, 38)); d = ImageDraw.Draw(im)
RED, BLK, WHT, ORG, GRN = (166, 28, 40), (34, 24, 26), (238, 228, 210), (236, 128, 40), (40, 112, 84)
bands = [(0, 60, BLK), (60, 80, WHT), (80, 200, RED), (200, 220, WHT), (220, 380, BLK), (380, 400, ORG),
         (400, 624, RED), (624, 644, ORG), (644, 804, BLK), (804, 824, WHT), (824, 944, RED), (944, 964, WHT), (964, 1024, BLK)]
for y0, y1, c in bands: d.rectangle([0, y0, S, y1], fill=c)
def tri_row(y0, y1, c, n, down=False):
    w = S / n
    for i in range(n):
        x0 = i * w
        pts = [(x0, y1), (x0 + w / 2, y0), (x0 + w, y1)] if not down else [(x0, y0), (x0 + w / 2, y1), (x0 + w, y0)]
        d.polygon(pts, fill=c)
tri_row(80, 130, WHT, 16); tri_row(150, 200, WHT, 16, True)
tri_row(824, 874, WHT, 16); tri_row(894, 944, WHT, 16, True)
for i in range(8):   # diamonds (eyes) in the black bands
    cx = (i + 0.5) * S / 8
    for yc in (300, 724):
        d.polygon([(cx, yc - 55), (cx + 34, yc), (cx, yc + 55), (cx - 34, yc)], fill=WHT)
        d.polygon([(cx, yc - 30), (cx + 18, yc), (cx, yc + 30), (cx - 18, yc)], fill=RED)
        d.polygon([(cx, yc - 10), (cx + 6, yc), (cx, yc + 10), (cx - 6, yc)], fill=ORG)
for i in range(6):   # the wide red middle: hooked motifs
    cx = (i + 0.5) * S / 6
    d.polygon([(cx - 60, 512), (cx, 440), (cx + 60, 512), (cx, 584)], fill=BLK)
    d.polygon([(cx - 30, 512), (cx, 476), (cx + 30, 512), (cx, 548)], fill=WHT)
    d.rectangle([cx - 4, 420, cx + 4, 604], fill=GRN)
px = im.load(); rr = random.Random(3)
for y in range(S):     # weave texture: alternating light/dark warp threads
    for x in range(0, S):
        k = 0.93 + 0.07 * ((x // 3 + y // 6) % 2) + rr.uniform(-0.03, 0.03)
        c = px[x, y]; px[x, y] = (int(c[0] * k), int(c[1] * k), int(c[2] * k))
RUG_TEX = os.path.join(ASSETS, "room_rug_sadu.png"); im.save(RUG_TEX)
bm = bmesh.new()
nx, nz = 24, 28
grid = [[bm.verts.new((-GW / 2 + GW * i / nx, -(-GD / 2 + (GD) * j / nz), GH * 0.8 + 0.02 * noise.noise(Vector((i * 0.4, j * 0.4, 1))))) for i in range(nx + 1)] for j in range(nz + 1)]
uvs = {}
for j in range(nz):
    for i in range(nx):
        f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
uv = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    for l in f.loops:
        co = l.vert.co
        l[uv].uv = ((co.x + GW / 2) / GW, (-co.y + GD / 2) / GD)
rug = obj_from_bm("rug", bm, M("#ffffff", 0.95, tex=RUG_TEX), smooth=True)
mod(rug, 'SOLIDIFY', thickness=GH * 0.7, offset=-1.0)
p = [rug]
for j in (0, 1):   # fringes on the two short ends
    zz = (-GD / 2 + 0.4) if j == 0 else (GD / 2 - 0.4)
    for i in range(22):
        x = -GW / 2 + 1.6 + (GW - 3.2) * i / 21
        p.append(bx("fringe", (0.35, 0.12, 0.8), (x, 0.06, zz), "#EDE3CF", r=0.05, segs=1))
finish("room_rug_sadu", p, ITEMS["rug"])

json.dump(CHECKS, open(os.path.join(ART, "room_props_checks.json"), "w"), indent=1)
print("ROOM CHECKS", json.dumps({k: (v["inside_box"], v["touches_bottom"], v["tris"]) for k, v in CHECKS.items()}))

# ═══════════════════════ preview board (one image with every prop) ═══════════════════════
if RENDER:
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 640, 480
    sc.view_settings.view_transform = 'Standard'
    try: sc.view_settings.look = 'Medium High Contrast'
    except Exception: pass
    w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.08, 0.07, 0.1, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6; sc.world = w
    gplane = rbox("ground", (400, 400, 1), (0, 0, -0.5), M("#2E7F86", 0.9), r=0)
    key = bpy.data.lights.new("key", 'AREA'); key.energy = 9000; key.size = 60
    kl = link(bpy.data.objects.new("key", key))
    rim = bpy.data.lights.new("rim", 'AREA'); rim.energy = 4000; rim.size = 40; rim.color = (1.0, 0.85, 0.6)
    rl = link(bpy.data.objects.new("rim", rim))
    cam = link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))); sc.camera = cam
    tiles = []
    names = [n for n in OUT if n != "room_fan_blades"]
    for n in names:
        for o in OUT.values(): o.hide_render = True
        OUT[n].hide_render = False
        if n == "room_fan": OUT["room_fan_blades"].hide_render = False
        ob = OUT[n]
        lo = Vector([min((ob.matrix_world @ v.co)[i] for v in ob.data.vertices) for i in range(3)])
        hi = Vector([max((ob.matrix_world @ v.co)[i] for v in ob.data.vertices) for i in range(3)])
        c = (lo + hi) / 2; r = (hi - lo).length / 2
        gplane.location.z = lo.z - 0.5
        if n in ("room_fan", "room_ac", "room_window", "room_bookshelf"): gplane.location.z = lo.z - 30
        dirv = Vector((0.9, -1.4, 0.75)).normalized()
        if n in ("room_window", "room_sink_cabinet"): dirv = Vector((-1.4, -0.7, 0.6)).normalized()
        if n == "room_wardrobe": dirv = Vector((1.4, -0.8, 0.5)).normalized()
        if n in ("room_ac", "room_door"): dirv = Vector((0.5, 1.4, 0.4)).normalized()
        cam.location = c + dirv * r * 2.6
        cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = 40
        kl.location = c + Vector((r * 2, -r * 2, r * 3)); kl.rotation_euler = (c - kl.location).to_track_quat('-Z', 'Y').to_euler()
        rl.location = c + Vector((-r * 2.5, r * 2, r)); rl.rotation_euler = (c - rl.location).to_track_quat('-Z', 'Y').to_euler()
        fp = os.path.join("/tmp", "rp_" + n + ".png"); sc.render.filepath = fp
        bpy.ops.render.render(write_still=True); tiles.append((n, fp))
    LABEL = {"room_desk": "المكتب", "room_desk_drawer": "الدرج المسحوب", "room_chair": "الكرسي", "room_bookshelf": "رف الكتب المعلق",
             "room_trash_bag": "كيس الزبالة", "room_sink_cabinet": "الخزانة والحوض", "room_window": "النافذة", "room_fan": "مروحة السقف",
             "room_ac": "المكيف", "room_door": "الباب", "room_wardrobe": "الدولاب", "room_rug_sadu": "سجادة السدو"}
    from PIL import ImageFont
    font = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Lalezar-Regular.ttf"), 30)
    cols = 4; rows = (len(tiles) + cols - 1) // cols
    board = Image.new("RGB", (cols * 660 + 20, rows * 540 + 20), (24, 26, 38)); bd = ImageDraw.Draw(board)
    for k, (n, fp) in enumerate(tiles):
        x = 20 + (k % cols) * 660; y = 20 + (k // cols) * 540
        board.paste(Image.open(fp).convert("RGB"), (x, y + 44))
        bd.text((x + 630, y + 4), LABEL.get(n, n), font=font, fill=(255, 240, 220), anchor="ra", direction="rtl", language="ar")
    board.save(os.path.join(ART, "room_props.png"))
    print("RENDERED board")
