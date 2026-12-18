class_name RoomWorld
extends Node3D
## Majid's room at the addendum-1 scale (1 unit = 4 cm = the hero's height), built from data/room_layout.json:
## walls/floor shell, every furniture model in its layout box with matching collision, and the bed with its
## phase-A tasks (addendum 2 م٢-٣): under the bed (amber edge light, dense shadow, lost things),
## the bed climb (knitted throw = climbable, pom-poms = hang points, mattress = trampoline ×1.8),
## Lazzouq at home on the pillow, and the constellation secret (quilt stars → moon turns → drawer → golden paper).

signal golden_paper_taken

const LAYOUT_PATH := "res://data/room_layout.json"
const BED_PATH := "res://data/bed_layout.json"

var layout: Dictionary
var bed_l: Dictionary
var bed_origin := Vector3.ZERO
var props := {}                  # item id -> Node3D (model root)
var fan_blades: Node3D
var puzzle := Constellation.new()
var stars_mat: ShaderMaterial
var lines_mat: ShaderMaterial
var moon: Node3D
var drawer: Node3D
var golden: Area3D
var lazzouq: Node3D
var hang_points: Array[Node3D] = []
var star_areas: Array[Area3D] = []
var talk_spots := {}             # Area3D -> dialogue key
var _moon_turn := 0.0
var _drawer_open := 0.0
var _pulse := 0.0
var _t := 0.0

func _ready() -> void:
	add_to_group("room_world")
	layout = _json(LAYOUT_PATH)
	bed_l = _json(BED_PATH)
	var bo: Array = bed_l.get("bed_origin", [15.5, 0, 26.5])
	bed_origin = Vector3(bo[0], bo[1], bo[2])
	_build_shell()
	for id in layout.items:
		if id == "bed": continue
		_place_item(id, layout.items[id])
	_build_bed()
	_build_lights()
	puzzle.progressed.connect(_on_star_progress)
	puzzle.solved.connect(_on_solved)
	puzzle.reset.connect(func(): Game.sfx("warn", 1.2))

static func _json(p: String) -> Dictionary:
	var f := FileAccess.open(p, FileAccess.READ)
	if f == null: return {}
	var d = JSON.parse_string(f.get_as_text())
	return d if typeof(d) == TYPE_DICTIONARY else {}

static func v3(a: Array) -> Vector3: return Vector3(a[0], a[1], a[2])

# ───────────────────────── walls, floor, ceiling ─────────────────────────
func _tex_mat(path: String, uv_scale: Vector3, tint := Color.WHITE, rough := 0.85) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = load(path); m.albedo_color = tint
	m.uv1_scale = uv_scale; m.uv1_triplanar = true; m.uv1_world_triplanar = true
	m.roughness = rough; m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

func _slab(size: Vector3, center: Vector3, m: Material, collide := true) -> MeshInstance3D:
	var mi := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = size; mi.mesh = bm
	mi.material_override = m; mi.position = center; add_child(mi)
	if collide:
		var sb := StaticBody3D.new(); sb.collision_layer = Build.L_WORLD; sb.position = center
		var cs := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = size; cs.shape = sh; sb.add_child(cs)
		add_child(sb)
	return mi

func _build_shell() -> void:
	var r: Dictionary = layout.room
	var mx := v3(r.max); var t: float = r.wall_t
	var floor_m := _tex_mat("res://assets/sughayyir/room_floor.png", Vector3(1, 1, 1) / 24.0, Color.WHITE, 0.6)
	var wall_m := _tex_mat("res://assets/sughayyir/room_wall.png", Vector3(1, 1, 1) / 18.0, Color(1.0, 1.0, 1.0), 0.9)
	var ceil_m := StandardMaterial3D.new(); ceil_m.albedo_color = Color("f1e9dc"); ceil_m.roughness = 0.95
	_slab(Vector3(mx.x + 2 * t, t, mx.z + 2 * t), Vector3(mx.x / 2, -t / 2, mx.z / 2), floor_m)
	_slab(Vector3(mx.x + 2 * t, t, mx.z + 2 * t), Vector3(mx.x / 2, mx.y + t / 2, mx.z / 2), ceil_m)
	_slab(Vector3(mx.x + 2 * t, mx.y, t), Vector3(mx.x / 2, mx.y / 2, -t / 2), wall_m)            # north
	_slab(Vector3(mx.x + 2 * t, mx.y, t), Vector3(mx.x / 2, mx.y / 2, mx.z + t / 2), wall_m)      # south
	_slab(Vector3(t, mx.y, mx.z), Vector3(-t / 2, mx.y / 2, mx.z / 2), wall_m)                    # west
	_slab(Vector3(t, mx.y, mx.z), Vector3(mx.x + t / 2, mx.y / 2, mx.z / 2), wall_m)              # east
	# baseboards (white skirting), thin so nothing in the layout overlaps them
	var base_m := StandardMaterial3D.new(); base_m.albedo_color = Color("f3ece0"); base_m.roughness = 0.5
	_slab(Vector3(mx.x, 1.6, 0.3), Vector3(mx.x / 2, 0.8, 0.15), base_m, false)
	_slab(Vector3(mx.x, 1.6, 0.3), Vector3(mx.x / 2, 0.8, mx.z - 0.15), base_m, false)
	_slab(Vector3(0.3, 1.6, mx.z), Vector3(0.15, 0.8, mx.z / 2), base_m, false)
	_slab(Vector3(0.3, 1.6, mx.z), Vector3(mx.x - 0.15, 0.8, mx.z / 2), base_m, false)

# ───────────────────────── furniture ─────────────────────────
func _place_item(id: String, it: Dictionary) -> void:
	var path := "res://assets/sughayyir/%s.glb" % it.model
	if not ResourceLoader.exists(path): push_warning("missing model " + path); return
	var mn := v3(it.min); var mx := v3(it.max)
	var n: Node3D = (load(path) as PackedScene).instantiate()
	n.name = id
	n.position = Vector3((mn.x + mx.x) / 2, mn.y, (mn.z + mx.z) / 2)
	add_child(n)
	props[id] = n
	_rim(n)
	if id == "fan":
		fan_blades = (load("res://assets/sughayyir/room_fan_blades.glb") as PackedScene).instantiate()
		fan_blades.position = n.position; add_child(fan_blades); _rim(fan_blades)
	if id in ["rug", "fan", "ac", "window"]: return     # nothing to stand on / out of reach
	var bodies := _trimesh(n)
	if id == "trash_bin":
		# the hero starts inside the bin, among crumpled paper balls: the inner wall is climbable (push into it)
		for sb in bodies:
			sb.add_to_group("climbable")
			for cs in sb.get_children(): if cs is CollisionShape3D: cs.shape.backface_collision = true
		var papers: Node3D = (load("res://assets/sughayyir/room_trash_bin_papers.glb") as PackedScene).instantiate()
		papers.name = "trash_bin_papers"; papers.position = n.position; add_child(papers); _rim(papers)
		props["trash_bin_papers"] = papers
		_trimesh(papers)
		# hidden safety floor under the balls, so nothing can slip between them to the bin's bottom
		var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/trash_bin.json"))
		var sf := StaticBody3D.new(); sf.collision_layer = Build.L_WORLD; sf.name = "trash_bin_safety"
		var cs := CollisionShape3D.new(); var cyl := CylinderShape3D.new()
		cyl.radius = lerpf(info.inner_r_bottom, info.inner_r_top, float(info.safety_floor_y) / float(info.rim_inner_y)) - 0.03; cyl.height = 0.3; cs.shape = cyl; sf.add_child(cs)
		sf.position = n.position + Vector3(0, float(info.safety_floor_y) - 0.15, 0); add_child(sf)
		var glow := OmniLight3D.new(); glow.light_color = Color("ffc98a"); glow.light_energy = 0.7; glow.omni_range = 6.0
		glow.position = n.position + Vector3(0, float(info.rim_y) + 1.5, 1.0); add_child(glow)   # warm night-light pool on the paper

func _rim(n: Node) -> void:
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var m: MeshInstance3D = mi
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		for s in m.mesh.get_surface_count():
			var mat = m.get_active_material(s)
			if mat is StandardMaterial3D:
				var d: StandardMaterial3D = mat.duplicate()
				d.rim_enabled = true; d.rim = 0.3; d.rim_tint = 0.5
				m.set_surface_override_material(s, d)

## Static collision that matches the visible mesh exactly (no invisible walls, no floating).
func _trimesh(n: Node, meta := {}, group := "") -> Array[StaticBody3D]:
	var out: Array[StaticBody3D] = []
	var meshes: Array = n.find_children("*", "MeshInstance3D", true, false)
	if n is MeshInstance3D: meshes.push_front(n)
	for mi in meshes:
		var m: MeshInstance3D = mi
		var sb := StaticBody3D.new(); sb.collision_layer = Build.L_WORLD
		var cs := CollisionShape3D.new(); cs.shape = m.mesh.create_trimesh_shape(); sb.add_child(cs)
		m.add_child(sb)
		for k in meta: sb.set_meta(k, meta[k])
		if group != "": sb.add_to_group(group)
		out.append(sb)
	return out

# ───────────────────────── the bed ─────────────────────────
func _build_bed() -> void:
	var bed: Node3D = (load("res://assets/sughayyir/bed.glb") as PackedScene).instantiate()
	bed.name = "Bed"; bed.position = bed_origin; add_child(bed)
	props["bed"] = bed
	var atlas: Texture2D = load("res://assets/sughayyir/bed_atlas.png")
	for mi in bed.find_children("*", "MeshInstance3D", true, false):
		var m: MeshInstance3D = mi
		var sm := ShaderMaterial.new(); sm.shader = load("res://src/world/bed_atlas.gdshader")
		sm.set_shader_parameter("atlas", atlas)
		var nm := String(m.name)
		if nm.begins_with("QuiltStars"): sm.set_shader_parameter("puzzle", 1); stars_mat = sm; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		elif nm.begins_with("ConstellationLines"): sm.set_shader_parameter("puzzle", 2); lines_mat = sm; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.material_override = sm
		if nm.begins_with("Moon"): moon = m
		elif nm.begins_with("Drawer"): drawer = m
		# collisions: the quilt top is the trampoline (only over the mattress, see PaperHero._on_bouncy normals),
		# the knitted throw is climbable, the pillow is soft but not bouncy.
		if nm.begins_with("Quilt_") or nm == "Quilt": _trimesh(m, {"bounce": PaperHero.BOUNCE_MUL, "soft": true})
		elif nm.begins_with("Throw"): _trimesh(m, {"soft": true}, "climbable")
		elif nm.begins_with("Mattress"): _trimesh(m, {"bounce": PaperHero.BOUNCE_MUL})
		elif nm.begins_with("Frame") or nm.begins_with("Pillow") or nm.begins_with("Drawer"): _trimesh(m)
	# pom-poms on the draped corners: hang points
	for p in bed_l.get("pompoms", []):
		var h := Node3D.new(); h.name = "Pompom"; h.position = bed_origin + v3(p) + Vector3.DOWN * 0.2
		h.add_to_group("hang_point"); add_child(h); hang_points.append(h)
	# Lazzouq at home on the pillow
	lazzouq = (load("res://assets/sughayyir/lazzouq.glb") as PackedScene).instantiate()
	lazzouq.position = bed_origin + v3(bed_l.get("lazzouq", [-4, 14.5, -17.9]))
	lazzouq.scale = Vector3.ONE * 20.0
	add_child(lazzouq)
	_talk_area(lazzouq.position, 2.6, "lazzouq_home")
	# quilt stars (puzzle buttons)
	var radii: Array = bed_l.get("quilt_star_radius", [])
	var qs: Array = bed_l.get("quilt_stars", [])
	for i in qs.size():
		var a := Area3D.new(); a.collision_layer = 0; a.collision_mask = Build.L_PLAYER
		var cs := CollisionShape3D.new(); var sh := CylinderShape3D.new()
		sh.radius = float(radii[i]) if i < radii.size() else 1.3; sh.height = 1.2
		cs.shape = sh; a.add_child(cs)
		a.position = bed_origin + v3(qs[i]) + Vector3.UP * 0.5
		var idx := i
		a.body_entered.connect(func(b): if b is Player: _press_star(idx))
		add_child(a); star_areas.append(a)
	# golden paper inside the secret drawer (hidden until the drawer opens)
	golden = Area3D.new(); golden.collision_layer = 0; golden.collision_mask = Build.L_PLAYER; golden.monitoring = false
	var gcs := CollisionShape3D.new(); var gs := SphereShape3D.new(); gs.radius = 1.4; gcs.shape = gs; golden.add_child(gcs)
	golden.position = bed_origin + v3(bed_l.get("drawer_closed", [0, 15.44, -24.1])) + Vector3(0, 0.6, float(bed_l.get("drawer_open_dz", 1.6)))
	golden.body_entered.connect(_take_golden)
	add_child(golden)
	# the moment you step under the bed, Lazzouq warns you once
	_talk_area(Vector3(bed_origin.x, 3.0, bed_origin.z), 9.0, "underbed_enter", true)

func _talk_area(pos: Vector3, r: float, key: String, once := false) -> Area3D:
	var a := Area3D.new(); a.collision_layer = 0; a.collision_mask = Build.L_PLAYER
	var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = r; cs.shape = sh; a.add_child(cs)
	a.position = pos; add_child(a)
	talk_spots[a] = key
	a.body_entered.connect(func(b):
		if not (b is Player): return
		if once and a.get_meta("used", false): return
		a.set_meta("used", true)
		get_tree().call_group("dialogue", "play", key))
	return a

func _press_star(i: int) -> void:
	var before := puzzle.progress
	var now := puzzle.step(i)
	if now > before: Game.sfx("pickup", 1.0 + now * 0.12)
	if lines_mat: lines_mat.set_shader_parameter("lit", now)
	if stars_mat: stars_mat.set_shader_parameter("lit", now)

func _on_star_progress(n: int) -> void:
	if stars_mat: stars_mat.set_shader_parameter("lit", n)
	if lines_mat: lines_mat.set_shader_parameter("lit", n)

func _on_solved() -> void:
	Game.sfx("win"); Game.vibrate(60)
	get_tree().call_group("dialogue", "play", "constellation_solved")
	var tw := create_tween()
	tw.tween_interval(0.6)
	tw.tween_property(self, "_moon_turn", 1.0, 1.6).set_trans(Tween.TRANS_SINE)
	tw.tween_property(self, "_drawer_open", 1.0, 1.0).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_callback(func(): golden.monitoring = true)

func _take_golden(b: Node) -> void:
	if not (b is Player) or not golden.monitoring: return
	golden.set_deferred("monitoring", false)
	Game.add_secret("bed_golden_paper")
	Game.sfx("win", 1.2)
	get_tree().call_group("dialogue", "play", "golden_paper")
	golden_paper_taken.emit()

# ───────────────────────── light ─────────────────────────
func _build_lights() -> void:
	# warm desk-lamp key + cool moonlight from the window + amber light leaking under the bed edges
	var key := DirectionalLight3D.new(); key.light_color = Color("ffd6a0"); key.light_energy = 1.7
	key.rotation = Vector3(deg_to_rad(-58), deg_to_rad(-140), 0); key.shadow_enabled = true
	key.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	key.directional_shadow_max_distance = 60.0; key.shadow_blur = 1.5
	add_child(key)
	var moon_l := OmniLight3D.new(); moon_l.light_color = Color("9fb8ff"); moon_l.light_energy = 1.6; moon_l.omni_range = 60
	moon_l.position = Vector3(90, 45, 40); add_child(moon_l)
	var lamp := OmniLight3D.new(); lamp.light_color = Color("ffb35c"); lamp.light_energy = 3.2; lamp.omni_range = 55
	lamp.position = Vector3(72, 30, 10); add_child(lamp)
	var mx: Vector3 = Vector3(bed_l.get("side_rail_outer_x", 10.3), 0, 24.4)
	for i in 4:     # amber edge light under the bed (م٢-٣ ١)
		var l := OmniLight3D.new(); l.light_color = Color("ffa040"); l.light_energy = 1.4; l.omni_range = 9.0
		l.omni_attenuation = 1.6; l.shadow_enabled = false
		var side := 1.0 if i % 2 == 0 else -1.0
		l.position = bed_origin + Vector3(side * (mx.x + 1.0), 1.2, (-12.0 if i < 2 else 12.0))
		add_child(l)

func make_environment() -> WorldEnvironment:
	var we := WorldEnvironment.new(); var e := Environment.new()
	e.background_mode = Environment.BG_COLOR; e.background_color = Color("1b1424")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color("a49cc8"); e.ambient_light_energy = 0.85
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC; e.tonemap_white = 1.3
	e.glow_enabled = true; e.glow_intensity = 0.6; e.glow_hdr_threshold = 1.0
	e.adjustment_enabled = true; e.adjustment_saturation = 1.15; e.adjustment_contrast = 1.05
	we.environment = e
	return we

func _process(dt: float) -> void:
	_t += dt
	if fan_blades: fan_blades.rotate_y(dt * 2.6)
	_pulse = 0.5 + 0.5 * sin(_t * 2.2)
	if stars_mat: stars_mat.set_shader_parameter("pulse", _pulse * 0.6)
	if lines_mat: lines_mat.set_shader_parameter("pulse", _pulse)
	if moon:
		moon.rotation.z = PI * _moon_turn
	if drawer:
		var dc: Array = bed_l.get("drawer_closed", [0, 15.44, -24.1])
		drawer.position = v3(dc) + Vector3(0, 0, float(bed_l.get("drawer_open_dz", 1.6)) * _drawer_open)
	if lazzouq:
		var s := 20.0 * (1.0 + 0.04 * sin(_t * 3.0))
		lazzouq.scale = Vector3(s, 20.0 * (1.0 - 0.04 * sin(_t * 3.0)), s)
