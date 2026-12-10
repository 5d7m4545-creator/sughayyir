class_name Slime
extends CharacterBody3D
## The hero. Size is both health and ammo: throwing shrinks it, drops grow it back.

signal size_changed(s: float)
signal died
signal expression_changed(e: String)

const MIN_SIZE := 0.4
const MAX_SIZE := 1.6
const BIG := 1.25
const SMALL := 0.7
const BASE_R := 0.42
const GRAV := 24.0
const THROW_COST := 0.06
const STICK_TIME := 1.8

var size := 1.0
var pending_grow := 0.0
var mode := "normal"         # normal / wall / ceiling / rail / locked
var cam_yaw := 0.0           # set by the camera rig
var yaw_override := NAN      # chase sections: fixed control direction
var plane_lock := Vector3.ZERO  # non-zero normal = side-view section (movement locked to a plane)
var plane_origin := Vector3.ZERO
var invuln := 0.0
var stick_left := STICK_TIME
var wall_n := Vector3.ZERO
var face := Vector3.FORWARD
var expression := "happy"
var can_throw := true
var enabled_powers := {"throw": true}
var checkpoint_pos := Vector3.ZERO
var external_force := Vector3.ZERO   # wind, boss inhale...
var dark := 0.0                       # 0..1 lights-off glow
var rail: Path3D
var rail_off := 0.0
var rail_speed := 0.0

var _coyote := 0.0
var _buf := 0.0
var _land_v := 0.0
var _was_floor := true
var _expr_t := 0.0
var _blink := 2.0
var _trail_t := 0.0
var _trail_i := 0
var _squash := Vector3.ONE
var _squash_v := Vector3.ZERO
var _wob := 0.0
var _hurt := 0.0
var _throw_cd := 0.0
var _vis_q := Quaternion.IDENTITY

var shape: SphereShape3D
var vis: Node3D
var body_mesh: MeshInstance3D
var body_mat: ShaderMaterial
var eyes: Array[Node3D] = []
var lids: Array[MeshInstance3D] = []
var pupils: Array[MeshInstance3D] = []
var mouth: MeshInstance3D
var light: OmniLight3D
var trail: Array[MeshInstance3D] = []
var shot_parent: Node

func _ready() -> void:
	collision_layer = Build.L_PLAYER
	collision_mask = Build.L_WORLD
	floor_snap_length = 0.3
	floor_max_angle = deg_to_rad(50)
	add_to_group("player")
	shape = SphereShape3D.new(); shape.radius = BASE_R
	var cs := CollisionShape3D.new(); cs.shape = shape; add_child(cs)
	_build_visual()
	_build_trail()
	set_size(size, true)
	checkpoint_pos = global_position

# ───────────────────────── visuals ─────────────────────────
func _build_visual() -> void:
	vis = Node3D.new(); vis.name = "Vis"; add_child(vis)
	var sm := SphereMesh.new(); sm.radius = BASE_R; sm.height = BASE_R * 1.7; sm.radial_segments = 28; sm.rings = 14
	body_mesh = MeshInstance3D.new(); body_mesh.mesh = sm
	body_mat = ShaderMaterial.new(); body_mat.shader = load("res://src/slime/slime.gdshader")
	var ol := ShaderMaterial.new(); ol.shader = load("res://src/slime/outline.gdshader")
	body_mat.next_pass = ol
	body_mesh.material_override = body_mat
	body_mesh.position.y = -BASE_R * 0.15
	body_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	vis.add_child(body_mesh)
	var white := Build.mat(Color("fbfffd"), 0.2)
	var dark_m := Build.mat(Color("0d1b22"), 0.1)
	var lid_m := Build.mat(Color("1fc9a6"), 0.3)
	for side in [-1, 1]:
		var e := Node3D.new(); e.position = Vector3(0.15 * side, 0.08, -0.33); vis.add_child(e); eyes.append(e)
		Build.sphere(e, 0.105, Vector3.ZERO, white, Vector3(1, 1.15, 0.6))
		var p := Build.sphere(e, 0.055, Vector3(0, -0.01, -0.05), dark_m, Vector3(1, 1.1, 0.6)); pupils.append(p)
		Build.sphere(p, 0.02, Vector3(0.02, 0.03, -0.03), white)
		var lid := Build.sphere(e, 0.115, Vector3(0, 0.13, -0.01), lid_m, Vector3(1.05, 0.45, 0.7)); lids.append(lid)
	var tm := TorusMesh.new(); tm.inner_radius = 0.035; tm.outer_radius = 0.055; tm.rings = 12; tm.ring_segments = 6
	mouth = MeshInstance3D.new(); mouth.mesh = tm; mouth.material_override = dark_m
	mouth.position = Vector3(0, -0.08, -0.37); mouth.rotation.x = PI / 2; vis.add_child(mouth)
	light = OmniLight3D.new(); light.light_color = Color("5effd8"); light.omni_range = 3.0; light.light_energy = 0.4
	light.shadow_enabled = false; light.position.y = 0.2; vis.add_child(light)
	# soft blob shadow (cheap, always readable)
	var blob := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2(1, 1); q.orientation = PlaneMesh.FACE_Y
	blob.mesh = q; var bm := StandardMaterial3D.new(); bm.albedo_color = Color(0, 0.05, 0.05, 0.45); bm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	bm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; bm.albedo_texture = _radial_tex(); blob.material_override = bm
	blob.name = "Blob"; blob.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(blob)

static var _rtex: ImageTexture
static func _radial_tex() -> ImageTexture:
	if _rtex: return _rtex
	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var d := Vector2(x - 31.5, y - 31.5).length() / 32.0
			img.set_pixel(x, y, Color(1, 1, 1, clamp(1.0 - d, 0.0, 1.0) ** 1.5))
	_rtex = ImageTexture.create_from_image(img)
	return _rtex

func _build_trail() -> void:
	var q := QuadMesh.new(); q.size = Vector2(0.6, 0.6); q.orientation = PlaneMesh.FACE_Y
	var m := StandardMaterial3D.new(); m.albedo_color = Color(0.2, 0.95, 0.8, 0.55); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_texture = _radial_tex(); m.emission_enabled = true; m.emission = Color(0.1, 0.6, 0.5); m.roughness = 0.1
	for i in 18:
		var t := MeshInstance3D.new(); t.mesh = q; t.material_override = m.duplicate(); t.top_level = true; t.visible = false
		t.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; t.set_meta("life", 0.0); add_child(t); trail.append(t)

func set_expression(e: String, hold := 0.0) -> void:
	if e == expression and hold <= 0.0: return
	expression = e; _expr_t = hold
	expression_changed.emit(e)

func _update_face(dt: float) -> void:
	_blink -= dt
	var blink := 1.0
	if _blink < 0.0:
		blink = 0.1
		if _blink < -0.12: _blink = randf_range(1.8, 4.0)
	if _expr_t > 0.0:
		_expr_t -= dt
		if _expr_t <= 0.0: expression = "happy"
	if expression == "happy" and size < 0.6: expression = "tired"
	var lid_y := 0.13; var eye_s := 1.0; var pup := 1.0; var mouth_s := Vector3(1, 1, 0.6); var lid_rot := 0.0
	match expression:
		"happy": lid_y = 0.12; mouth_s = Vector3(1.0, 1, 0.5)
		"joy": lid_y = 0.16; eye_s = 1.1; mouth_s = Vector3(1.4, 1, 1.4)
		"scared": lid_y = 0.18; eye_s = 1.2; pup = 0.55; mouth_s = Vector3(0.7, 1, 1.4)
		"angry": lid_y = 0.07; lid_rot = 0.45; mouth_s = Vector3(1.2, 1, 0.35)
		"tired": lid_y = 0.04; eye_s = 0.95; mouth_s = Vector3(0.8, 1, 0.3)
	for i in 2:
		var side := -1.0 if i == 0 else 1.0
		lids[i].position.y = lerp(lids[i].position.y, lid_y * blink if blink < 1.0 else lid_y, 1.0 - exp(-18.0 * dt))
		if blink < 1.0: lids[i].position.y = 0.0
		lids[i].rotation.z = lerp(lids[i].rotation.z, -lid_rot * side, 1.0 - exp(-12.0 * dt))
		eyes[i].scale = eyes[i].scale.lerp(Vector3.ONE * eye_s, 1.0 - exp(-12.0 * dt))
		pupils[i].scale = pupils[i].scale.lerp(Vector3(pup, pup * 1.1, 0.6), 1.0 - exp(-12.0 * dt))
	mouth.scale = mouth.scale.lerp(mouth_s, 1.0 - exp(-12.0 * dt))

# ───────────────────────── size ─────────────────────────
func set_size(s: float, force := false) -> void:
	s = clamp(s, 0.0, MAX_SIZE)
	if s > size and not force and not _room_for(s):
		pending_grow += s - size
		return
	size = s
	shape.radius = BASE_R * max(size, 0.3)
	vis.scale = Vector3.ONE * size
	var blob := get_node_or_null("Blob")
	if blob: blob.scale = Vector3.ONE * size * 1.1
	size_changed.emit(size)

func _room_for(s: float) -> bool:
	if not is_inside_tree(): return true
	var q := PhysicsShapeQueryParameters3D.new()
	var sh := SphereShape3D.new(); sh.radius = BASE_R * s * 0.98
	q.shape = sh; q.transform = Transform3D(Basis(), global_position + Vector3.UP * (BASE_R * (s - size)))
	q.collision_mask = Build.L_WORLD
	return get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()

func grow(amount: float) -> void:
	set_size(min(MAX_SIZE, size + amount))
	_poke(0.6); Game.sfx("pickup", 0.9 + size * 0.2)
	set_expression("joy", 0.5)

func take_hit(amount: float, from: Vector3, knock := 7.0) -> void:
	if invuln > 0.0 or mode == "locked": return
	invuln = 1.0; _hurt = 1.0
	var d := (global_position - from); d.y = 0
	velocity = d.normalized() * knock + Vector3.UP * 5.0
	if mode != "normal": mode = "normal"
	Game.sfx("hurt"); Game.vibrate(60); Game.hitstop(0.06)
	set_expression("scared", 1.0)
	_poke(1.0)
	if size - amount < MIN_SIZE:
		set_size(MIN_SIZE, true)
		died.emit()
	else:
		set_size(size - amount, true)

func is_big() -> bool: return size >= BIG
func is_small() -> bool: return size <= SMALL
func weight() -> float: return size * size * size

func _poke(e: float) -> void:
	_wob = max(_wob, e)

# ───────────────────────── input helpers ─────────────────────────
func _move_input() -> Vector2:
	var v := Input.get_vector("move_left", "move_right", "move_fwd", "move_back") + Game.touch_move
	return v.limit_length(1.0)

func _wish_dir(v: Vector2) -> Vector3:
	var b := Basis(Vector3.UP, cam_yaw if is_nan(yaw_override) else yaw_override)
	var d := b * Vector3(v.x, 0, v.y)
	if plane_lock != Vector3.ZERO:
		d -= plane_lock * d.dot(plane_lock)
	return d

# ───────────────────────── physics ─────────────────────────
func _physics_process(dt: float) -> void:
	invuln = max(0.0, invuln - dt)
	_throw_cd = max(0.0, _throw_cd - dt)
	if pending_grow > 0.0 and _room_for(size + pending_grow):
		var g := pending_grow; pending_grow = 0.0; set_size(size + g)
	match mode:
		"locked": velocity = Vector3.ZERO
		"rail": _rail_step(dt)
		"wall", "ceiling": _stick_step(dt)
		_: _walk_step(dt)
	if plane_lock != Vector3.ZERO and mode != "rail":
		var off := (global_position - plane_origin).dot(plane_lock)
		global_position -= plane_lock * off
		velocity -= plane_lock * velocity.dot(plane_lock)
	if Input.is_action_just_pressed("throw") and enabled_powers.get("throw", false):
		throw_drop()

func _speed() -> float:
	return lerp(7.2, 4.4, inverse_lerp(MIN_SIZE, MAX_SIZE, size))

func _walk_step(dt: float) -> void:
	var inp := _move_input()
	var wish := _wish_dir(inp)
	var on_floor := is_on_floor()
	var hv := Vector3(velocity.x, 0, velocity.z)
	var accel := 40.0 if on_floor else 14.0
	hv = hv.move_toward(wish * _speed(), accel * dt)
	velocity.x = hv.x; velocity.z = hv.z
	if wish.length() > 0.1:
		face = face.slerp(wish.normalized(), 1.0 - exp(-12.0 * dt)).normalized()
	_coyote = 0.12 if on_floor else max(0.0, _coyote - dt)
	_buf = 0.14 if Input.is_action_just_pressed("jump") else max(0.0, _buf - dt)
	if on_floor:
		stick_left = min(STICK_TIME, stick_left + dt * 2.0)
	velocity.y -= GRAV * dt
	if _buf > 0.0 and _coyote > 0.0:
		velocity.y = lerp(9.6, 8.2, inverse_lerp(MIN_SIZE, MAX_SIZE, size))
		_buf = 0.0; _coyote = 0.0
		_squash_v += Vector3(-2.5, 5.0, -2.5)
		Game.sfx("jump", 1.3 - size * 0.3)
	if not Input.is_action_pressed("jump") and velocity.y > 3.0:
		velocity.y = move_toward(velocity.y, 3.0, 60.0 * dt)
	velocity += external_force * dt
	_land_v = velocity.y
	move_and_slide()
	# landing squash
	if is_on_floor() and not _was_floor and _land_v < -4.0:
		var k: float = clamp(-_land_v / 18.0, 0.0, 1.0)
		_squash_v += Vector3(4.0, -7.0, 4.0) * k
		_poke(k); Game.sfx("land", 1.2 - size * 0.3)
		if k > 0.5: Game.vibrate(15)
	_was_floor = is_on_floor()
	# break things when big
	for i in get_slide_collision_count():
		var c := get_slide_collision(i)
		var col := c.get_collider()
		if col and col.is_in_group("breakable") and is_big() and col.has_method("smash"):
			col.smash(self)
	# stick to walls/ceiling while airborne
	if not is_on_floor() and stick_left > 0.3:
		if is_on_ceiling() and Input.is_action_pressed("jump"):
			mode = "ceiling"; velocity = Vector3.ZERO; Game.sfx("stick"); _poke(0.5)
		elif is_on_wall() and wish.length() > 0.3:
			var n := get_wall_normal()
			if n.dot(wish) < -0.5:
				mode = "wall"; wall_n = n; velocity = Vector3.ZERO; Game.sfx("stick"); _poke(0.5)
	_trail(dt)

func _stick_step(dt: float) -> void:
	stick_left -= dt
	var inp := _move_input()
	if mode == "wall":
		# up/down on the wall from forward/back input, sideways along the wall
		var side := wall_n.cross(Vector3.UP).normalized()
		var wish := _wish_dir(inp)
		velocity = Vector3.UP * (-wish.dot(wall_n)) * 3.2 + side * wish.dot(side) * 3.2 - wall_n * 1.0
		if stick_left < 0.5: velocity.y -= 1.5
	else:
		var wish2 := _wish_dir(inp)
		velocity = wish2 * 3.4 + Vector3.UP * 1.0
	move_and_slide()
	var jump := Input.is_action_just_pressed("jump")
	var lost := (mode == "wall" and not is_on_wall()) or (mode == "ceiling" and not is_on_ceiling())
	if jump or stick_left <= 0.0 or lost or is_on_floor():
		if jump and mode == "wall":
			velocity = wall_n * 6.0 + Vector3.UP * 8.5
			Game.sfx("jump", 1.1)
			_squash_v += Vector3(-2.0, 4.0, -2.0)
		elif mode == "ceiling":
			velocity = Vector3.DOWN * 2.0
		if stick_left <= 0.0: set_expression("tired", 0.8)
		mode = "normal"
	_trail(dt)

# ───────────────────────── rail (pencil grind) ─────────────────────────
func ride_rail(p: Path3D, speed := 11.0) -> void:
	if mode == "rail": return
	rail = p; rail_speed = speed
	rail_off = p.curve.get_closest_offset(p.to_local(global_position))
	mode = "rail"; Game.sfx("rail"); set_expression("joy", 1.0)

func _rail_step(dt: float) -> void:
	var c := rail.curve
	rail_off += rail_speed * dt
	var L := c.get_baked_length()
	var p := rail.to_global(c.sample_baked(minf(rail_off, L)) + Vector3.UP * (0.3 + BASE_R * size))
	var ahead := rail.to_global(c.sample_baked(minf(rail_off + 0.5, L)))
	face = (ahead - global_position).normalized() if ahead.distance_to(global_position) > 0.01 else face
	velocity = (p - global_position) / max(dt, 0.001)
	global_position = p
	if Input.is_action_just_pressed("jump") or rail_off >= L:
		mode = "normal"
		velocity = Vector3(face.x, 0, face.z).normalized() * rail_speed * 0.6 + Vector3.UP * 8.0
		rail = null
	_squash_v += Vector3(0.0, -0.3, 0.0) * dt

# ───────────────────────── throwing ─────────────────────────
func throw_drop() -> void:
	if _throw_cd > 0.0 or mode == "locked" or not can_throw: return
	if size - THROW_COST < MIN_SIZE + 0.02:
		Game.sfx("warn"); set_expression("tired", 0.6)
		get_tree().call_group("hud", "toast", "صغرت مرة! اجمع قطرات 💧")
		return
	_throw_cd = 0.28
	set_size(size - THROW_COST, true)
	var target := _auto_aim()
	var from := global_position + Vector3.UP * BASE_R * size * 0.6 + face * BASE_R * size
	var v: Vector3
	if target != Vector3.INF:
		var d := target - from
		var t: float = clamp(d.length() / 16.0, 0.2, 0.9)
		v = d / t + Vector3.UP * 0.5 * SlimeShot.GRAV * t
	else:
		var fwd := Basis(Vector3.UP, cam_yaw) * Vector3.FORWARD
		if plane_lock != Vector3.ZERO: fwd = face
		v = fwd * 15.0 + Vector3.UP * 4.0
		face = Vector3(fwd.x, 0, fwd.z).normalized()
	var s := SlimeShot.new()
	(shot_parent if shot_parent else get_parent()).add_child(s)
	s.launch(from, v, self)
	_squash_v += Vector3(2.0, -2.5, 2.0)
	set_expression("angry", 0.35)
	Game.sfx("throw")

func _auto_aim() -> Vector3:
	var best := Vector3.INF; var bd := 14.0
	var fwd := Basis(Vector3.UP, cam_yaw) * Vector3.FORWARD
	for e in get_tree().get_nodes_in_group("aim_target"):
		if not e.is_visible_in_tree(): continue
		var p: Vector3 = e.aim_point() if e.has_method("aim_point") else e.global_position
		var d := p - global_position
		var dist := d.length()
		if dist > bd: continue
		var flat := Vector3(d.x, 0, d.z).normalized()
		if flat.dot(fwd) < 0.35 and flat.dot(face) < 0.5: continue
		bd = dist; best = p
	return best

# ───────────────────────── per-frame visuals ─────────────────────────
func _process(dt: float) -> void:
	# spring-driven squash & stretch, keeping the volume roughly constant
	var tgt := Vector3.ONE
	if mode == "rail": tgt = Vector3(0.9, 0.8, 1.25)
	elif mode == "wall" or mode == "ceiling": tgt = Vector3(1.15, 0.8, 1.15)
	elif not is_on_floor():
		var st: float = clamp(abs(velocity.y) / 14.0, 0.0, 0.25)
		tgt = Vector3(1.0 - st * 0.5, 1.0 + st, 1.0 - st * 0.5)
	var acc := (tgt - _squash) * 220.0 - _squash_v * 14.0
	_squash_v += acc * dt; _squash += _squash_v * dt
	_squash = _squash.clamp(Vector3.ONE * 0.5, Vector3.ONE * 1.6)
	vis.scale = _squash * size
	# orientation: face the move direction, lie flat on walls/ceiling
	var look := face; look.y = 0
	if mode == "wall":
		_vis_q = _vis_q.slerp(Basis.looking_at(-wall_n, Vector3.UP).get_rotation_quaternion(), 1.0 - exp(-14.0 * dt))
	elif look.length() > 0.01:
		_vis_q = _vis_q.slerp(Basis.looking_at(look.normalized(), Vector3.UP).get_rotation_quaternion(), 1.0 - exp(-14.0 * dt))
	var vb := Basis(_vis_q)
	if mode == "ceiling": vb = Basis(Vector3.FORWARD, PI) * vb
	vis.basis = vb.scaled(_squash * size)
	_wob = max(0.0, _wob - dt * 1.6)
	_hurt = max(0.0, _hurt - dt * 2.0)
	body_mat.set_shader_parameter("wobble", _wob)
	body_mat.set_shader_parameter("vel_local", vis.global_transform.basis.inverse() * velocity * 0.1)
	body_mat.set_shader_parameter("hurt", _hurt)
	body_mat.set_shader_parameter("glow", 0.25 + dark * 0.6)
	light.light_energy = 0.35 + dark * 2.2
	light.omni_range = 2.5 + dark * 4.0
	visible = invuln <= 0.0 or fmod(invuln, 0.16) > 0.05
	_update_face(dt)
	# blob shadow stays on the ground below
	var blob: Node3D = get_node("Blob")
	blob.visible = mode == "normal"
	blob.global_position = global_position + Vector3.DOWN * (BASE_R * size - 0.02)
	_fade_trail(dt)

func _trail(dt: float) -> void:
	_trail_t -= dt * Vector3(velocity.x, 0, velocity.z).length()
	if _trail_t > 0.0 or (not is_on_floor() and mode != "wall" and mode != "ceiling"): return
	_trail_t = 0.45
	var t := trail[_trail_i]; _trail_i = (_trail_i + 1) % trail.size()
	t.visible = true; t.set_meta("life", 1.0)
	var n := Vector3.UP
	if mode == "wall": n = wall_n
	elif mode == "ceiling": n = Vector3.DOWN
	var p := global_position - n * (BASE_R * size - 0.03)
	t.global_transform = Transform3D(Basis(Quaternion(Vector3.UP, n)), p)
	t.scale = Vector3.ONE * size * randf_range(0.8, 1.2)

func _fade_trail(dt: float) -> void:
	for t in trail:
		if not t.visible: continue
		var l: float = t.get_meta("life") - dt / 3.0
		t.set_meta("life", l)
		if l <= 0.0: t.visible = false
		else: (t.material_override as StandardMaterial3D).albedo_color.a = 0.55 * l
