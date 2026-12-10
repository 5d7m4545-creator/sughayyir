# Executed inside hero_paper.py (shares its globals): rebuilds the reference image's scene — her crayon drawing on
# the wooden floor, a giant crayon and button behind, teal wall, warm window light — with the same camera.
def _crayon_line(d, pts, col, w=7, rr=None):
    rr = rr or random.Random(1)
    for k in range(4):
        jit = [(x + rr.uniform(-2.5, 2.5), y + rr.uniform(-2.5, 2.5)) for x, y in pts]
        for a, b in zip(jit[:-1], jit[1:]):
            if rr.random() < 0.9: d.line([a, b], fill=col, width=max(2, int(w * rr.uniform(0.4, 0.8))))
def _star(cx, cy, r1, r2, rot=-math.pi / 2):
    return [(cx + math.cos(rot + k * math.pi / 5) * (r1 if k % 2 == 0 else r2), cy + math.sin(rot + k * math.pi / 5) * (r1 if k % 2 == 0 else r2)) for k in range(11)]
def _kid_drawing(path, S=2048):
    rr = random.Random(4); im = Image.new("RGB", (S, int(S * 0.75)), (250, 246, 236)); d = ImageDraw.Draw(im); Hh = im.size[1]
    for x in range(0, S, 5): _crayon_line(d, [(x, Hh - 160 + rr.uniform(-20, 20)), (x + rr.uniform(-6, 6), Hh)], (70, 175, 70), 4, rr)
    _crayon_line(d, [(1500 + math.cos(t) * 120, 230 + math.sin(t) * 120) for t in [i * 2 * math.pi / 40 for i in range(41)]], (255, 190, 20), 12, rr)
    for i in range(12):
        t = i * 2 * math.pi / 12; _crayon_line(d, [(1500 + math.cos(t) * 150, 230 + math.sin(t) * 150), (1500 + math.cos(t) * 230, 230 + math.sin(t) * 230)], (255, 170, 20), 10, rr)
    for y in range(700, Hh - 150, 8): _crayon_line(d, [(300, y), (800, y)], (235, 90, 80), 5, rr)
    _crayon_line(d, [(250, 700), (550, 420), (850, 700), (250, 700)], (150, 80, 50), 14, rr)
    for _ in range(9):
        x, y = rr.uniform(100, S - 100), rr.uniform(60, 400); _crayon_line(d, _star(x, y, 30, 13), (250, 200, 40), 6, rr)
    im.save(path)
def _mat(name, col, rough=0.5, metal=0.0, coat=0.0, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = C(col); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Subsurface Weight"].default_value = sss; return m
# floor
fm = bpy.data.materials.new("env_floor"); fm.use_nodes = True; nt = fm.node_tree; bf = nt.nodes["Principled BSDF"]; Lk = nt.links.new
fco = N(nt, "ShaderNodeTexCoord"); fmp = N(nt, "ShaderNodeMapping"); fmp.inputs["Scale"].default_value = (0.08, 0.6, 1); Lk(fco.outputs["Object"], fmp.inputs["Vector"])
fw = N(nt, "ShaderNodeTexWave", Scale=6.0, Distortion=3.0, Detail=3.0, bands_direction='X'); Lk(fmp.outputs["Vector"], fw.inputs["Vector"])
fr = N(nt, "ShaderNodeValToRGB"); fr.color_ramp.elements[0].color = C("#8a4b22"); fr.color_ramp.elements[1].color = C("#c48448"); Lk(fw.outputs["Fac"], fr.inputs["Fac"])
Lk(fr.outputs["Color"], bf.inputs["Base Color"]); bf.inputs["Roughness"].default_value = 0.55; bf.inputs["Coat Weight"].default_value = 0.2
_bm = bmesh.new(); bmesh.ops.create_grid(_bm, x_segments=1, y_segments=1, size=40); _me = bpy.data.meshes.new("floor"); _bm.to_mesh(_me); _bm.free(); _me.materials.append(fm); link(bpy.data.objects.new("floor", _me))
# drawing sheet
_dp = os.path.join(ROOT, "tools", "blender", "_kid_drawing.png"); _kid_drawing(_dp)
dm = bpy.data.materials.new("env_drawing"); dm.use_nodes = True; td = dm.node_tree.nodes.new("ShaderNodeTexImage"); td.image = bpy.data.images.load(_dp)
dm.node_tree.links.new(td.outputs["Color"], dm.node_tree.nodes["Principled BSDF"].inputs["Base Color"]); dm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
_bm = bmesh.new(); _uv = _bm.loops.layers.uv.new(); nx_, ny_ = 40, 30; W_, H_ = 4.4, 3.3; g_ = []
for j in range(ny_ + 1):
    g_.append([_bm.verts.new(((i / nx_ - 0.5) * W_, (j / ny_ - 0.5) * H_, 0.004 + 0.3 * (max(0.0, abs(i / nx_ - 0.5) * 2 - 0.75) ** 2 + max(0.0, abs(j / ny_ - 0.5) * 2 - 0.7) ** 2))) for i in range(nx_ + 1)])
for j in range(ny_):
    for i in range(nx_):
        f_ = _bm.faces.new((g_[j][i], g_[j][i + 1], g_[j + 1][i + 1], g_[j + 1][i]))
        for l_, (a_, c_) in zip(f_.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l_[_uv].uv = ((i + a_) / nx_, (j + c_) / ny_)
_me = bpy.data.meshes.new("drawing"); _bm.to_mesh(_me); _bm.free(); _me.materials.append(dm); _sh = link(bpy.data.objects.new("drawing", _me)); _sh.location = (0.6, 0.6, 0); _sh.rotation_euler = (0, 0, 0.12)
# giant crayon
_cr = link(bpy.data.objects.new("crayon", None)); _cr.location = (-1.2, 3.6, 0.55); _cr.rotation_euler = (0, math.pi / 2, 0.35)
for nm_, prof_, mt_ in (("c_wax", [(0.5, -3.4), (0.55, -3.3), (0.55, 2.9)], _mat("wax", "#ff5a2a", 0.45, sss=0.15)),
                        ("c_wrap", [(0.565, -2.6), (0.565, 2.4)], _mat("wrap", "#ff6a35", 0.7)),
                        ("c_tip", [(0.55, 2.9), (0.5, 3.0), (0.2, 3.9), (0.12, 3.98), (0.001, 4.0)], _mat("wax2", "#ff5a2a", 0.45, sss=0.15))):
    _o = lathe_obj(nm_, prof_, mt_, 48, cap=True); _o.parent = _cr
for k_ in range(4):
    _o = lathe_obj("c_band", [(0.567, -1.9 + k_ * 1.2), (0.567, -1.75 + k_ * 1.2)], _mat("band", "#1c1c28", 0.7), 48, cap=False); _o.parent = _cr
# giant yellow button
_gb = lathe_obj("big_btn", [(0, 0.12), (0.6, 0.12), (0.75, 0.16), (0.9, 0.17), (0.95, 0.12), (0.95, 0.02), (0.9, 0)], _mat("big_btn", "#ffb020", 0.3, coat=0.5), 64, cap=True)
_gb.location = (2.9, 3.4, 0.0); _gb.rotation_euler = (0.08, 0, 0.4)
# wall
_bm = bmesh.new(); bmesh.ops.create_grid(_bm, x_segments=1, y_segments=1, size=30); _me = bpy.data.meshes.new("wall"); _bm.to_mesh(_me); _bm.free()
_me.materials.append(_mat("wall", "#6fb7c9", 0.9)); _wl = link(bpy.data.objects.new("wall", _me)); _wl.location = (0, 12, 0); _wl.rotation_euler = (math.pi / 2, 0, 0)
# lights + world
def _area(name, loc, size, energy, col, tgt=(0, 0, 0.6)):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = col
    o = link(bpy.data.objects.new(name, l)); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
_area("sun_window", (-5.0, -2.5, 5.5), 4.0, 1300, (1.0, 0.82, 0.6)); _area("sky_fill", (4.0, -4.0, 2.0), 5.0, 300, (0.65, 0.78, 1.0))
_area("rim", (2.2, 2.6, 2.4), 1.5, 900, (1.0, 0.85, 0.7)); _area("kick", (-2.5, 2.0, 1.2), 1.5, 350, (0.7, 0.9, 1.0))
_w = bpy.data.worlds.new("W"); sc.world = _w; _w.use_nodes = True
_w.node_tree.nodes["Background"].inputs["Color"].default_value = C("#ffe6c8"); _w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
_cam = link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))); sc.camera = _cam
_cam.location = (-1.25, -3.5, 1.05); _cam.data.lens = 52; _t = Vector((0.0, 0, 0.66)); _cam.rotation_euler = (_t - _cam.location).to_track_quat('-Z', 'Y').to_euler()
_cam.data.dof.use_dof = True; _cam.data.dof.aperture_fstop = 2.8; _cam.data.dof.focus_distance = (H + Vector((0, -0.3, 0)) - _cam.location).length
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48 if FAST else 256; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = ((700, 700) if FAST else (1400, 1400))
sc.view_settings.view_transform = 'Standard'
try: sc.view_settings.look = 'Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = -1.25
