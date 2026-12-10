class_name Build
## Procedural prop/material helpers used by the zone baker (tools/bake.gd) and at runtime.

const L_WORLD := 1
const L_PLAYER := 2
const L_ENEMY := 4
const L_TRIGGER := 8
const L_SHOT := 16

static var _mats := {}
static var _shaders := {}

static func shader(path: String) -> Shader:
	if not _shaders.has(path):
		_shaders[path] = load(path)
	return _shaders[path]

static func mat(col: Color, rough := 0.8, emit := 0.0, metal := 0.0) -> StandardMaterial3D:
	var key := "%s|%.2f|%.2f|%.2f" % [col.to_html(), rough, emit, metal]
	if _mats.has(key):
		return _mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = col; m.roughness = rough; m.metallic = metal
	if emit > 0.0:
		m.emission_enabled = true; m.emission = col; m.emission_energy_multiplier = emit
	m.vertex_color_use_as_albedo = true
	_mats[key] = m
	return m

## Procedural surface (wood planks, fabric, paper, carpet...) — one shader, parameters per look.
static func surf(kind: String, a: Color, b: Color, scale := 1.0) -> ShaderMaterial:
	var key := "surf|%s|%s|%s|%.2f" % [kind, a.to_html(), b.to_html(), scale]
	if _mats.has(key):
		return _mats[key]
	var m := ShaderMaterial.new()
	m.shader = shader("res://src/world/surface.gdshader")
	m.set_shader_parameter("col_a", a); m.set_shader_parameter("col_b", b)
	m.set_shader_parameter("kind", {"wood": 0, "fabric": 1, "paper": 2, "carpet": 3, "plastic": 4, "cardboard": 5}.get(kind, 0))
	m.set_shader_parameter("uv_scale", scale)
	_mats[key] = m
	return m

static func _mi(parent: Node, mesh: Mesh, m: Material, pos: Vector3, rot := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh; mi.material_override = m
	mi.position = pos; mi.rotation = rot
	parent.add_child(mi)
	return mi

static func body(parent: Node, shape: Shape3D, pos: Vector3, rot := Vector3.ZERO, layer := L_WORLD) -> StaticBody3D:
	var sb := StaticBody3D.new(); sb.collision_layer = layer; sb.collision_mask = 0
	sb.position = pos; sb.rotation = rot
	var cs := CollisionShape3D.new(); cs.shape = shape; sb.add_child(cs)
	parent.add_child(sb)
	return sb

static func box(parent: Node, size: Vector3, pos: Vector3, m: Material, rot := Vector3.ZERO, collide := true) -> MeshInstance3D:
	var bm := BoxMesh.new(); bm.size = size
	var mi := _mi(parent, bm, m, pos, rot)
	if collide:
		var s := BoxShape3D.new(); s.size = size
		body(parent, s, pos, rot)
	return mi

static func cyl(parent: Node, r: float, h: float, pos: Vector3, m: Material, rot := Vector3.ZERO, collide := true, seg := 16, r_top := -1.0) -> MeshInstance3D:
	var cm := CylinderMesh.new(); cm.bottom_radius = r; cm.top_radius = r if r_top < 0.0 else r_top; cm.height = h; cm.radial_segments = seg; cm.rings = 1
	var mi := _mi(parent, cm, m, pos, rot)
	if collide:
		var s := CylinderShape3D.new(); s.radius = r; s.height = h
		body(parent, s, pos, rot)
	return mi

static func sphere(parent: Node, r: float, pos: Vector3, m: Material, scl := Vector3.ONE, collide := false) -> MeshInstance3D:
	var sm := SphereMesh.new(); sm.radius = r; sm.height = r * 2.0; sm.radial_segments = 16; sm.rings = 8
	var mi := _mi(parent, sm, m, pos)
	mi.scale = scl
	if collide:
		var s := SphereShape3D.new(); s.radius = r * max(scl.x, max(scl.y, scl.z))
		body(parent, s, pos)
	return mi

## Smoothly fade out details far from the camera (no popping): begin/end with margins + hysteresis.
static func fade(gi: GeometryInstance3D, end: float, margin := 6.0) -> void:
	gi.visibility_range_end = end
	gi.visibility_range_end_margin = margin
	gi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF

# ───────────────────────── props (room details) ─────────────────────────
static func pencil(parent: Node, pos: Vector3, rot: Vector3, col: Color, length := 6.0, r := 0.28, collide := true) -> Node3D:
	var n := Node3D.new(); n.position = pos; n.rotation = rot; parent.add_child(n)
	var body_len := length * 0.82
	cyl(n, r, body_len, Vector3(0, 0, 0), mat(col, 0.6), Vector3(0, 0, PI / 2), false, 6)
	cyl(n, r, length * 0.14, Vector3(body_len / 2 + length * 0.07, 0, 0), mat(Color("f1d29a"), 0.8), Vector3(0, 0, -PI / 2), false, 6, 0.05)
	cyl(n, r * 0.35, length * 0.05, Vector3(body_len / 2 + length * 0.135, 0, 0), mat(Color("3a3a44"), 0.4), Vector3(0, 0, -PI / 2), false, 6, 0.0)
	cyl(n, r * 1.02, length * 0.05, Vector3(-body_len / 2 - length * 0.02, 0, 0), mat(Color("c9c9d2"), 0.3, 0.0, 0.8), Vector3(0, 0, PI / 2), false, 10)
	cyl(n, r, length * 0.06, Vector3(-body_len / 2 - length * 0.07, 0, 0), mat(Color("ff8fa8"), 0.9), Vector3(0, 0, PI / 2), false, 10)
	if collide:
		var s := CylinderShape3D.new(); s.radius = r; s.height = length
		body(n, s, Vector3.ZERO, Vector3(0, 0, PI / 2))
	return n

static func book(parent: Node, pos: Vector3, size: Vector3, col: Color, rot_y := 0.0, collide := true) -> Node3D:
	var n := Node3D.new(); n.position = pos; n.rotation.y = rot_y; parent.add_child(n)
	fit(n, "book_single", size, Vector3(0, size.y / 2, 0), Vector3.ZERO, Vector3(0, 0, PI / 2), Color(col, 0.85))
	if collide: solid(n, size, Vector3(0, size.y / 2, 0))
	return n

static func brick(parent: Node, pos: Vector3, col: Color, rot_y := 0.0, s := 1.0, collide := true) -> Node3D:
	var n := Node3D.new(); n.position = pos; n.rotation.y = rot_y; parent.add_child(n)
	fit(n, "brick", Vector3(2.0, 1.45, 1.0) * s, Vector3(0, 0.725 * s, 0), Vector3.ZERO, Vector3.ZERO, Color(col, 0.9))
	if collide: solid(n, Vector3(2.0, 1.2, 1.0) * s, Vector3(0, 0.6 * s, 0))
	return n

static func sock(parent: Node, pos: Vector3, col: Color, rot_y := 0.0, collide := true) -> Node3D:
	var n := Node3D.new(); n.position = pos; n.rotation.y = rot_y; parent.add_child(n)
	var m := surf("fabric", col, col.darkened(0.25), 3.0)
	_mi(n, _capsule(0.7, 4.0), m, Vector3(0, 0.6, 0), Vector3(0, 0, PI / 2)).scale = Vector3(1, 1, 0.75)
	_mi(n, _capsule(0.7, 2.4), m, Vector3(2.0, 0.6, 1.0), Vector3(PI / 2, 0, 0)).scale = Vector3(1, 1, 0.75)
	box(n, Vector3(1.0, 1.0, 1.5), Vector3(-2.1, 0.6, 0), mat(Color.WHITE, 0.9), Vector3.ZERO, false)
	if collide:
		var s := BoxShape3D.new(); s.size = Vector3(4.6, 1.2, 1.2); body(n, s, Vector3(0, 0.6, 0))
	return n

static func _capsule(r: float, h: float) -> CapsuleMesh:
	var c := CapsuleMesh.new(); c.radius = r; c.height = h; c.radial_segments = 12; c.rings = 4
	return c

static func cable(parent: Node, pts: PackedVector3Array, r: float, col: Color) -> void:
	var m := mat(col, 0.5)
	for i in pts.size() - 1:
		var a := pts[i]; var b := pts[i + 1]
		var mi := _mi(parent, _capsule(r, a.distance_to(b) + r * 2.0), m, (a + b) * 0.5)
		var up := Vector3.UP if absf((b - a).normalized().y) < 0.95 else Vector3.RIGHT
		mi.transform = Transform3D(Basis.looking_at(b - a, up), (a + b) * 0.5)  # works outside the tree (baking)
		mi.rotate_object_local(Vector3.RIGHT, PI / 2)

static func label_tex(text: String, w := 256, h := 128, bg := Color("fff6dc"), fg := Color("2a1a2e")) -> ImageTexture:
	# a small poster/sticker image made from colored stripes and dots (no fonts needed at bake time)
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	img.fill(bg)
	var rng := RandomNumberGenerator.new(); rng.seed = hash(text)
	for i in 6:
		var c := Color.from_hsv(rng.randf(), 0.7, 0.95)
		var y0 := rng.randi_range(0, h - 20)
		img.fill_rect(Rect2i(rng.randi_range(0, w / 2), y0, rng.randi_range(40, w / 2), rng.randi_range(8, 20)), c)
	for i in 12:
		var cx := rng.randi_range(10, w - 10); var cy := rng.randi_range(10, h - 10); var r := rng.randi_range(3, 12)
		var c2 := Color.from_hsv(rng.randf(), 0.6, 1.0)
		for yy in range(-r, r):
			for xx in range(-r, r):
				if xx * xx + yy * yy < r * r and cx + xx >= 0 and cx + xx < w and cy + yy >= 0 and cy + yy < h:
					img.set_pixel(cx + xx, cy + yy, c2)
	img.fill_rect(Rect2i(0, 0, w, 4), fg); img.fill_rect(Rect2i(0, h - 4, w, 4), fg)
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

## Transform of `n` relative to `anc` (works outside the scene tree, e.g. while baking).
static func rel_xf(n: Node3D, anc: Node) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = n
	while cur and cur != anc:
		if cur is Node3D: xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf

## Merge every MeshInstance3D under `src` that shares a material into one mesh per material (fewer draw calls).
static func merge_static(src: Node3D, dst: Node3D) -> void:
	var groups := {}
	for mi in src.find_children("*", "MeshInstance3D", true, false):
		var m: Material = mi.material_override
		if not groups.has(m): groups[m] = []
		groups[m].append(mi)
	for m in groups:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for mi in groups[m]:
			var xf := rel_xf(mi, src)
			var mesh: Mesh = mi.mesh
			for s in mesh.get_surface_count():
				st.append_from(mesh, s, xf)
		var out := MeshInstance3D.new()
		out.mesh = st.commit(); out.material_override = m
		out.name = "Merged"
		dst.add_child(out)
	for mi in src.find_children("*", "MeshInstance3D", true, false):
		mi.get_parent().remove_child(mi); mi.free()

## Merges plain detail meshes (direct children of `src`, no children of their own) per material
## inside CELL-sized spatial chunks; each chunk keeps a fading visibility range so far chunks
## disappear smoothly instead of popping. Animated nodes (with children / names) are left alone.
static func merge_chunks(src: Node3D, cell := 14.0, vis_end := 60.0, margin := 12.0) -> int:
	var groups := {}
	for c in src.find_children("*", "MeshInstance3D", true, false):
		if c.get_child_count() > 0 or c.material_override == null or not _static_chain(c, src): continue
		var mi: MeshInstance3D = c
		var p := rel_xf(mi, src).origin
		var key := [mi.material_override, int(floor(p.x / cell)), int(floor(p.z / cell)), mi.cast_shadow]
		var k := str(key[0].get_instance_id()) + ":" + str(key[1]) + ":" + str(key[2]) + ":" + str(key[3])
		if not groups.has(k): groups[k] = []
		groups[k].append(mi)
	var made := 0
	for k in groups:
		var list: Array = groups[k]
		if list.size() < 2: continue
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for mi in list:
			for s in mi.mesh.get_surface_count():
				st.append_from(mi.mesh, s, rel_xf(mi, src))
		var out := MeshInstance3D.new()
		out.mesh = st.commit(); out.material_override = list[0].material_override
		out.cast_shadow = list[0].cast_shadow
		out.name = "Chunk%d" % made
		src.add_child(out)
		fade(out, vis_end, margin)
		for mi in list:
			mi.get_parent().remove_child(mi); mi.free()
		made += 1
	return made

static func _static_chain(n: Node, root: Node) -> bool:
	var p := n
	while p != root:
		if p.get_script() != null or p.has_meta("anim") or p.name == "Hand": return false
		p = p.get_parent()
	return true

# ───────────────────────── imported models (assets/) ─────────────────────────
const MODEL_DIRS := ["res://assets/kaykit_furniture/", "res://assets/kenney_starter/"]
static var _models := {}

## Mesh + its transform inside the imported GLB (cached).
static func model(name: String) -> Array:
	if _models.has(name): return _models[name]
	for d in MODEL_DIRS:
		var path: String = d + name + ".glb"
		if ResourceLoader.exists(path):
			var inst: Node = (load(path) as PackedScene).instantiate()
			var mi: MeshInstance3D = inst.find_children("*", "MeshInstance3D", true, false)[0]
			var res := [mi.mesh, rel_xf(mi, inst)]
			inst.free()
			_models[name] = res
			return res
	push_error("model not found: " + name)
	return [BoxMesh.new(), Transform3D()]

static func asset_mat(tint := Color(0, 0, 0, 0), glow := Color(0, 0, 0, 0)) -> ShaderMaterial:
	var key := "asset|%s|%s" % [tint.to_html(), glow.to_html()]
	if _mats.has(key): return _mats[key]
	var m := ShaderMaterial.new()
	m.shader = shader("res://src/world/asset.gdshader")
	m.set_shader_parameter("tint", tint); m.set_shader_parameter("glow", glow)
	_mats[key] = m
	return m

## Places model `name` so that its bounds fill the box (size, center, rot) — the same box the
## gameplay collision uses, so visuals and collision match. `pre` rotates the model first (e.g. lay a book flat).
static func fit(parent: Node, name: String, size: Vector3, center: Vector3, rot := Vector3.ZERO, pre := Vector3.ZERO, tint := Color(0, 0, 0, 0), glow := Color(0, 0, 0, 0)) -> MeshInstance3D:
	var md := model(name)
	var mesh: Mesh = md[0]; var mxf: Transform3D = md[1]
	var pre_b := Basis.from_euler(pre)
	var a := Transform3D(pre_b) * mxf * mesh.get_aabb()
	var s := Vector3(size.x / maxf(a.size.x, 0.001), size.y / maxf(a.size.y, 0.001), size.z / maxf(a.size.z, 0.001))
	var b := Basis.from_euler(rot) * Basis.from_scale(s) * pre_b
	var t0 := Transform3D(b, Vector3.ZERO) * mxf
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = asset_mat(tint, glow)
	mi.transform = Transform3D(t0.basis, center - t0 * mesh.get_aabb().get_center())
	parent.add_child(mi)
	return mi

## Places a model with a uniform scale, standing on `pos` (bottom center), rotated around Y.
static func place(parent: Node, name: String, pos: Vector3, scl: float, rot_y := 0.0, tint := Color(0, 0, 0, 0), collide := false, glow := Color(0, 0, 0, 0)) -> MeshInstance3D:
	var md := model(name)
	var a: AABB = (md[1] as Transform3D) * (md[0] as Mesh).get_aabb()
	var mi := fit(parent, name, Vector3(a.size.x, a.size.y, a.size.z) * scl, pos + Vector3(0, a.size.y * scl / 2.0, 0), Vector3(0, rot_y, 0), Vector3.ZERO, tint, glow)
	if collide:
		solid(parent, Vector3(a.size.x, a.size.y, a.size.z) * scl, pos + Vector3(0, a.size.y * scl / 2.0, 0), Vector3(0, rot_y, 0))
	return mi

## Invisible collision box (gameplay geometry whose visual is an imported model).
static func solid(parent: Node, size: Vector3, pos: Vector3, rot := Vector3.ZERO) -> StaticBody3D:
	var s := BoxShape3D.new(); s.size = size
	return body(parent, s, pos, rot)
