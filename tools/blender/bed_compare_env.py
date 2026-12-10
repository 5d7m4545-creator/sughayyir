# Executed inside bed_game.py (shares its globals) with --render: the reference photo's room — teal wall with
# small yellow stars (#2E7F86), white baseboard, plank floor — and the photo's camera; renders bed_render.png and
# the board docs/art/bed_compare.png (reference | model).
from PIL import ImageFont
def _img_mat(name, path, scale, rough=0.6, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"]); tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path)
    nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat; return m
def _plane(name, w, h, mat, loc, rot):
    bm_ = bmesh.new(); uv_ = bm_.loops.layers.uv.new()
    vs = [bm_.verts.new((-w / 2, -h / 2, 0)), bm_.verts.new((w / 2, -h / 2, 0)), bm_.verts.new((w / 2, h / 2, 0)), bm_.verts.new((-w / 2, h / 2, 0))]
    f_ = bm_.faces.new(vs)
    for l_, uv in zip(f_.loops, ((0, 0), (w, 0), (w, h), (0, h))): l_[uv_].uv = uv
    me_ = bpy.data.meshes.new(name); bm_.to_mesh(me_); bm_.free(); me_.materials.append(mat); o_ = link(bpy.data.objects.new(name, me_)); o_.location = loc; o_.rotation_euler = rot; return o_
WALL_Y = HALF_L + 0.05
_plane("env_floor", 12, 12, _img_mat("env_floor", os.path.join(ASSETS, "room_floor.png"), (0.9, 0.9, 1), 0.35, 0.5), (0, 0, 0), (0, 0, 0))
_plane("env_wall", 12, 4, _img_mat("env_wall", os.path.join(ASSETS, "room_wall.png"), (1.6, 1.6, 1), 0.9), (0, WALL_Y, 2.0), (math.pi / 2, 0, math.pi))
_bb = bmesh.new(); bmesh.ops.create_cube(_bb, size=1.0)
for v in _bb.verts: v.co = Vector((v.co.x * 12, v.co.y * 0.02, v.co.z * 0.09 + 0.045))
_me = bpy.data.meshes.new("baseboard"); _bb.to_mesh(_me); _bb.free(); _me.materials.append(simple_mat("baseboard", C("#f4f1ea"), 0.5)); _o = link(bpy.data.objects.new("baseboard", _me)); _o.location = (0, WALL_Y - 0.01, 0)
def _area(name, loc, size, energy, col, tgt=(0, 0, 0.6)):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = col
    o = link(bpy.data.objects.new(name, l)); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
_area("key", (-3.0, -2.0, 3.6), 3.0, 700, (1.0, 0.9, 0.78)); _area("fill", (1.5, -3.5, 2.0), 4.0, 260, (0.8, 0.88, 1.0)); _area("rim", (2.0, 1.0, 2.6), 2.0, 300, (1.0, 0.85, 0.7))
_w = bpy.data.worlds.new("W"); sc.world = _w; _w.use_nodes = True
_w.node_tree.nodes["Background"].inputs["Color"].default_value = C("#cfe6ea"); _w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
_cam = link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))); sc.camera = _cam
_cam.location = BED_CAM[0]; _cam.data.lens = BED_CAM[2]; _cam.rotation_euler = (Vector(BED_CAM[1]) - _cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 32 if FAST else 192; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = ((640, 400) if FAST else (1280, 800))
sc.view_settings.view_transform = 'Standard'
try: sc.view_settings.look = 'Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = BED_EXPOSURE
_rp = os.path.join(ART, "bed_render.png"); sc.render.filepath = _rp; bpy.ops.render.render(write_still=True)
_ref = Image.open(os.path.join(ART, "ref_bed_night.png")).convert("RGB").resize((800, 500)); _ren = Image.open(_rp).convert("RGB").resize((800, 500))
_bd = Image.new("RGB", (1640, 580), (24, 26, 40)); _bd.paste(_ref, (20, 60)); _bd.paste(_ren, (820, 60))
_fk = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "NotoKufiArabic-Bold.ttf"), 28); _dd = ImageDraw.Draw(_bd)
for _x, _t in ((20, "المرجع"), (820, "مجسم اللعبة، نفس الزاوية")): _dd.text((_x + 790, 14), _t, font=_fk, fill=(240, 240, 250), direction="rtl", language="ar", anchor="ra")
_bd.save(os.path.join(ART, "bed_compare.png")); print("RENDERED bed board", flush=True)
for _o in [o for o in bpy.data.objects if o.name.startswith(("env_", "baseboard", "key", "fill", "rim", "Cam"))]: bpy.data.objects.remove(_o)
