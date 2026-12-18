class_name PaperHero
extends Player
## «صُغير»: the crumpled-notebook-paper hero (addendum 1 م١-٥).
## Origin at the feet. 1 unit = the hero's full height (4 cm in the room).
## Movement values are the addendum's starting values; hearts replace the old size system.

signal hearts_changed(q: int, max_q: int)
signal buttons_changed(n: int)
signal gear_gained(id: String)

# ── م١-٥.٤ movement (units/s, units) ──
const WALK := 4.0
const RUN := 6.0
const ACCEL := 30.0
const DECEL := 40.0
const JUMP_H := 2.0
const FLUTTER_H := 1.0
const GRAV_MUL := 0.85
const COYOTE := 0.12
const BUFFER := 0.12
const AIR_CTRL := 0.75
const CLIMB := 2.0
const BALL_SPEED := 8.0
const BALL_JUMP_H := 0.8
const FLAT_H := 0.15
const BOUNCE_MUL := 1.8          # mattress trampoline: jump height ×1.8 (decision 9)
# ── body ──
const HEIGHT := 1.0
const RADIUS := 0.26
const MODEL_H := 1.30            # hero_paper.glb height (feet → top of the paper)
const VIS_SCALE := HEIGHT / MODEL_H
# ── م١-٥.٣ health ──
const START_HEARTS := 3
const MAX_HEARTS := 6

var GRAV: float = float(ProjectSettings.get_setting("physics/3d/default_gravity", 9.8)) * GRAV_MUL

var hearts := START_HEARTS
var hp_q := START_HEARTS * 4     # quarters
var gear := {}                   # pencil / shield / thimble / caps -> true
var pencil_state := "broken"     # broken / sharp
var expression := "happy"

# scripted input (tests, cutscenes); when `scripted` is true the real Input is ignored
var scripted := false
var s_move := Vector2.ZERO
var s_jump := false
var s_run := false
var _s_jump_prev := false

var _coyote := 0.0
var _buf := 0.0
var _air_jumps := 1
var _fluttering := 0.0
var _was_floor := true
var _land_v := 0.0
var _jump_from_bounce := false
var apex_y := 0.0                # highest point of the current jump (used by tests and the camera)
var wall_n := Vector3.ZERO
var hang_node: Node3D
var _ledge_top := Vector3.ZERO
var _mode_t := 0.0
var _attack_t := 0.0
var _combo := 0
var _combo_t := 0.0
var _dodge_t := 0.0
var _hurt_t := 0.0
var _blink_t := 2.0
var _expr_t := 0.0
var _walk_ph := 0.0
var _squash := Vector3.ONE
var _squash_v := Vector3.ZERO
var _vis_q := Quaternion.IDENTITY
var _hand_gear_t := 0.0

var shape: CapsuleShape3D
var col: CollisionShape3D
var vis: Node3D
var model: Node3D
var skel: Skeleton3D
var face_mesh: MeshInstance3D
var lids_mesh: MeshInstance3D
var paper_mesh: MeshInstance3D
var shadow: Decal
var _bones := {}
var _rest := {}
var _sockets := {}
var _gear_nodes := {}
var _mats: Array[ShaderMaterial] = []
var _jig := {}                   # bone -> [angle, velocity] spring for pipe-cleaner wobble

func _ready() -> void:
	collision_layer = Build.L_PLAYER
	collision_mask = Build.L_WORLD
	floor_snap_length = 0.25
	floor_max_angle = deg_to_rad(50)
	floor_stop_on_slope = true
	add_to_group("player")
	shape = CapsuleShape3D.new(); shape.radius = RADIUS; shape.height = HEIGHT
	col = CollisionShape3D.new(); col.shape = shape; col.position.y = HEIGHT * 0.5; add_child(col)
	_build_visual()
	checkpoint_pos = global_position
	hearts_changed.emit(hp_q, hearts * 4)

# ───────────────────────── visual ─────────────────────────
func _build_visual() -> void:
	vis = Node3D.new(); vis.name = "Vis"; add_child(vis)
	model = (load("res://assets/sughayyir/hero_paper.glb") as PackedScene).instantiate()
	model.scale = Vector3.ONE * VIS_SCALE
	vis.add_child(model)
	skel = model.find_child("Skeleton3D", true, false)
	face_mesh = skel.get_node_or_null("Face")
	lids_mesh = skel.get_node_or_null("Lids")
	paper_mesh = skel.get_node_or_null("Paper")
	if lids_mesh: lids_mesh.visible = false            # eyelids only show while blinking
	for i in skel.get_bone_count():
		var n := skel.get_bone_name(i)
		_bones[n] = i; _rest[n] = skel.get_bone_rest(i).basis.get_rotation_quaternion()
	# materials: Godot versions of the Blender node materials (glTF keeps only flat colours)
	var tile: Texture2D = load("res://assets/sughayyir/hero_paper.png")
	var dec: Texture2D = load("res://assets/sughayyir/hero_decal.png")
	var nrm: Texture2D = load("res://assets/sughayyir/hero_paper_normal.png")
	for mi in [face_mesh, lids_mesh, paper_mesh, skel.get_node_or_null("Limbs")]:
		if mi == null: continue
		mi.layers = 1 << 19        # the contact-shadow decal skips the hero itself
		for s in mi.mesh.get_surface_count():
			var src = mi.mesh.surface_get_material(s)
			var nm: String = src.resource_name if src else ""
			var sm := ShaderMaterial.new()
			if nm == "hero_paper":
				sm.shader = load("res://src/hero/hero_paper.gdshader")
				sm.set_shader_parameter("tile", tile); sm.set_shader_parameter("decal", dec); sm.set_shader_parameter("nmap", nrm)
				sm.set_shader_parameter("use_vcol", mi != lids_mesh)
			elif nm == "hero_limb":
				sm.shader = load("res://src/hero/hero_limb.gdshader")
			else:
				sm.shader = load("res://src/hero/hero_vcol.gdshader")
				sm.set_shader_parameter("rough", 0.28 if nm == "hero_button" else 0.9)
			if mi != lids_mesh and nm in ["hero_paper", "hero_limb"]: sm.next_pass = _outline_mat()
			mi.set_surface_override_material(s, sm); _mats.append(sm)
	# contact shadow that lands on whatever is below (quilt, floor, books…)
	shadow = Decal.new(); shadow.size = Vector3(0.9, 3.0, 0.9); shadow.position.y = 0.2
	shadow.texture_albedo = _radial_tex(); shadow.modulate = Color(0.08, 0.04, 0.1, 0.75)
	shadow.albedo_mix = 1.0; shadow.upper_fade = 0.05; shadow.lower_fade = 0.6
	shadow.cull_mask = 0xFFFFF & ~(1 << 19)
	add_child(shadow)
	_load_sockets()

static var _outline: ShaderMaterial
static func _outline_mat() -> ShaderMaterial:
	if _outline == null:
		_outline = ShaderMaterial.new(); _outline.shader = load("res://src/hero/hero_outline.gdshader")
	return _outline

static var _rtex: ImageTexture
static func _radial_tex() -> ImageTexture:
	if _rtex: return _rtex
	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var d := Vector2(x - 31.5, y - 31.5).length() / 32.0
			img.set_pixel(x, y, Color(1, 1, 1, clampf(1.0 - d, 0.0, 1.0) ** 1.6))
	_rtex = ImageTexture.create_from_image(img)
	return _rtex

func _load_sockets() -> void:
	var f := FileAccess.open("res://data/sockets.json", FileAccess.READ)
	if f == null: return
	var d = JSON.parse_string(f.get_as_text())
	if typeof(d) == TYPE_DICTIONARY and d.has("sockets"): _sockets = d.sockets

## Attach a gear GLB at a socket (BoneAttachment3D on the socket's bone, offset from data/sockets.json).
func _socket_node(socket: String, glb: String) -> Node3D:
	var key := socket + "|" + glb
	if _gear_nodes.has(key): return _gear_nodes[key]
	if not _sockets.has(socket) or not _bones.has(_sockets[socket].bone): return null
	var s: Dictionary = _sockets[socket]
	var ba := BoneAttachment3D.new(); ba.bone_name = s.bone; skel.add_child(ba)
	var q: Array = s.quaternion_xyzw; var p: Array = s.position
	var sock := Transform3D(Basis(Quaternion(q[0], q[1], q[2], q[3])), Vector3(p[0], p[1], p[2]))
	var g: Node3D = (load("res://assets/sughayyir/%s.glb" % glb) as PackedScene).instantiate()
	g.transform = skel.get_bone_global_rest(_bones[s.bone]).affine_inverse() * sock
	ba.add_child(g)
	_gear_nodes[key] = g
	return g

func give_gear(id: String) -> void:
	if gear.get(id, false): return
	gear[id] = true
	gear_gained.emit(id)
	_refresh_gear()

func _refresh_gear() -> void:
	var in_hand := _hand_gear_t > 0.0
	var blocking := mode == "block"
	var pencil := "gear_pencil_sharp" if pencil_state == "sharp" else "gear_pencil"
	_show("hand_R_grip", pencil, gear.get("pencil", false) and in_hand)
	_show("back_slot_A", pencil, gear.get("pencil", false) and not in_hand)
	_show("hand_L_block", "gear_shield", gear.get("shield", false) and blocking)
	_show("back_slot_B", "gear_shield", gear.get("shield", false) and not blocking)
	_show("head_top", "gear_thimble", gear.get("thimble", false))
	_show("foot_L", "gear_cap_blue", gear.get("caps", false))
	_show("foot_R", "gear_cap_blue", gear.get("caps", false))

func _show(socket: String, glb: String, on: bool) -> void:
	var key := socket + "|" + glb
	if not on and not _gear_nodes.has(key): return
	var n := _socket_node(socket, glb)
	if n: n.visible = on

# ───────────────────────── health (hearts) ─────────────────────────
func body_radius() -> float: return RADIUS

## Enemies pass the old size-based amounts (0.15 touch, 0.2 strong, 0.25+ boss).
## Map: ≤0.15 → ¼ heart, ≤0.2 → ½, more → ¾ (م١-٥.٣).
static func quarters_for(amount: float) -> int:
	if amount <= 0.15: return 1
	if amount <= 0.2: return 2
	return 3

func take_hit(amount: float, from: Vector3, knock := 7.0) -> void:
	if invuln > 0.0 or mode == "locked" or _dodge_t > 0.0: return
	var q := quarters_for(amount)
	if mode == "block":
		var to := (from - global_position); to.y = 0
		var front := to.normalized().dot(face) > 0.5
		if front: q = 0
		else: q = int(ceil(q * 0.5))
		Game.sfx("land", 1.6)
	invuln = 1.0; _hurt_t = 1.0
	var d := global_position - from; d.y = 0
	velocity = d.normalized() * knock * 0.6 + Vector3.UP * 4.0
	if mode in ["climb", "hang", "ledge"]: mode = "normal"
	Game.sfx("hurt"); Game.vibrate(15); Game.hitstop(0.06)
	get_tree().call_group("cam", "shake", 0.25)
	set_expression("scared", 1.0)
	if q <= 0: return
	hp_q = max(0, hp_q - q)
	hearts_changed.emit(hp_q, hearts * 4)
	if hp_q <= 0: _lose()

func heal_quarters(q: int) -> void:
	hp_q = mini(hearts * 4, hp_q + q)
	hearts_changed.emit(hp_q, hearts * 4)
	set_expression("joy", 0.6)

func add_heart() -> void:
	hearts = mini(MAX_HEARTS, hearts + 1); hp_q = hearts * 4
	hearts_changed.emit(hp_q, hearts * 4)

func _lose() -> void:
	# crumple into a tight ball, roll a little, then unfold at the last sticky-note checkpoint
	mode = "locked"; velocity = Vector3.ZERO
	died.emit()
	var tw := create_tween()
	tw.tween_property(vis, "scale", Vector3(0.5, 0.4, 0.5), 0.25)
	tw.tween_interval(0.6)
	tw.tween_callback(func():
		global_position = checkpoint_pos; velocity = Vector3.ZERO
		hp_q = hearts * 4; hearts_changed.emit(hp_q, hearts * 4))
	tw.tween_property(vis, "scale", Vector3.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_callback(func(): mode = "normal"; invuln = 1.5)

# ───────────────────────── input ─────────────────────────
func _move_input() -> Vector2:
	if scripted: return s_move.limit_length(1.0)
	var v := Input.get_vector("move_left", "move_right", "move_fwd", "move_back") + Game.touch_move
	return v.limit_length(1.0)

func _jump_pressed() -> bool:
	if scripted:
		var p := s_jump and not _s_jump_prev
		return p
	return Input.is_action_just_pressed("jump")

func _jump_held() -> bool:
	return s_jump if scripted else Input.is_action_pressed("jump")

func _running(inp: Vector2) -> bool:
	if scripted: return s_run
	return Input.is_key_pressed(KEY_SHIFT) or inp.length() > 0.92

func _act(a: String) -> bool:
	return not scripted and InputMap.has_action(a) and Input.is_action_just_pressed(a)

func _held(a: String) -> bool:
	return not scripted and InputMap.has_action(a) and Input.is_action_pressed(a)

func _wish_dir(v: Vector2) -> Vector3:
	var b := Basis(Vector3.UP, cam_yaw if is_nan(yaw_override) else yaw_override)
	var d := b * Vector3(v.x, 0, v.y)
	if plane_lock != Vector3.ZERO: d -= plane_lock * d.dot(plane_lock)
	return d

func jump_velocity(h: float) -> float: return sqrt(2.0 * GRAV * h)

# ───────────────────────── physics ─────────────────────────
func _physics_process(dt: float) -> void:
	invuln = maxf(0.0, invuln - dt)
	_mode_t += dt
	_combo_t = maxf(0.0, _combo_t - dt)
	_attack_t = maxf(0.0, _attack_t - dt)
	_dodge_t = maxf(0.0, _dodge_t - dt)
	var hand_before := _hand_gear_t > 0.0
	_hand_gear_t = maxf(0.0, _hand_gear_t - dt)
	match mode:
		"locked": velocity = Vector3.ZERO
		"climb": _climb_step(dt)
		"hang": _hang_step(dt)
		"ledge": _ledge_step(dt)
		_: _walk_step(dt)
	if plane_lock != Vector3.ZERO:
		var off := (global_position - plane_origin).dot(plane_lock)
		global_position -= plane_lock * off
		velocity -= plane_lock * velocity.dot(plane_lock)
	_s_jump_prev = s_jump
	if hand_before != (_hand_gear_t > 0.0): _refresh_gear()

func _walk_step(dt: float) -> void:
	var inp := _move_input()
	var wish := _wish_dir(inp)
	var on_floor := is_on_floor()
	var ball := mode == "ball"
	var flat := mode == "flat"
	var top := RUN if _running(inp) else WALK
	if ball: top = BALL_SPEED
	elif flat: top = 2.0
	elif mode == "block": top = WALK * 0.4
	var hv := Vector3(velocity.x, 0, velocity.z)
	var want := wish * top
	var rate := ACCEL if want.length() > hv.length() * 0.9 else DECEL
	if not on_floor: rate *= AIR_CTRL
	if ball and wish.length() < 0.1: rate = 4.0            # the ball keeps rolling
	if _dodge_t > 0.0: want = face * 9.0; rate = 200.0
	hv = hv.move_toward(want, rate * dt)
	velocity.x = hv.x; velocity.z = hv.z
	if wish.length() > 0.1 and _dodge_t <= 0.0:
		face = face.slerp(wish.normalized(), 1.0 - exp(-14.0 * dt)).normalized()
	# timers
	if on_floor:
		_coyote = COYOTE; _air_jumps = 1; _fluttering = 0.0
	else:
		_coyote = maxf(0.0, _coyote - dt)
	_buf = BUFFER if _jump_pressed() else maxf(0.0, _buf - dt)
	# gravity (slower while fluttering: the arms open like wings)
	var g := GRAV
	if _fluttering > 0.0 and velocity.y < 0.0: g *= 0.45
	velocity.y -= g * dt
	_fluttering = maxf(0.0, _fluttering - dt)
	# jump / flutter
	if _buf > 0.0 and _coyote > 0.0:
		var h := BALL_JUMP_H if ball else JUMP_H
		if flat: h = 0.4
		var mul := 1.0
		if _on_bouncy(): mul = BOUNCE_MUL; Game.sfx("jump", 0.7)
		velocity.y = jump_velocity(h * mul)
		_jump_from_bounce = mul > 1.0
		_buf = 0.0; _coyote = 0.0; apex_y = global_position.y
		_squash_v += Vector3(-2.5, 5.0, -2.5)
		Game.sfx("jump", 1.2); Game.sfx("paper", 1.3)
	elif _buf > 0.0 and not on_floor and _air_jumps > 0 and not ball and not flat:
		_air_jumps -= 1; _buf = 0.0
		velocity.y = jump_velocity(FLUTTER_H)
		_fluttering = 0.6; apex_y = global_position.y
		Game.sfx("paper", 1.6)
	velocity += external_force * dt
	_land_v = velocity.y
	move_and_slide()
	apex_y = maxf(apex_y, global_position.y)
	if is_on_floor() and not _was_floor:
		var k: float = clampf(-_land_v / 12.0, 0.0, 1.0)
		_squash_v += Vector3(3.0, -6.0, 3.0) * k
		if k > 0.25: Game.sfx("land", 1.2)
		if k > 0.6: Game.vibrate(15)
	_was_floor = is_on_floor()
	_collisions(wish)
	if not ball and not flat: _try_grabs(wish)
	_actions(on_floor)

func _on_bouncy() -> bool:
	for i in get_slide_collision_count():
		var c := get_slide_collision(i)
		if c.get_normal().y > 0.7:
			var o := c.get_collider()
			if o and o.has_meta("bounce"): return true
	return false

func _collisions(wish: Vector3) -> void:
	for i in get_slide_collision_count():
		var c := get_slide_collision(i)
		var o := c.get_collider()
		if o == null: continue
		var n := c.get_normal()
		# start climbing fabric / rugs / cardboard / cork (surfaces tagged "climbable")
		if mode == "normal" and absf(n.y) < 0.5 and o.is_in_group("climbable") and wish.dot(-n) > 0.4:
			mode = "climb"; wall_n = Vector3(n.x, 0, n.z).normalized(); _mode_t = 0.0
			velocity = Vector3.ZERO; Game.sfx("stick", 1.4)
			return
		if mode == "ball" and absf(n.y) < 0.4 and Vector3(velocity.x, 0, velocity.z).length() > 2.0:
			velocity = velocity.bounce(n) * 0.8; Game.sfx("land", 1.5)
		if mode == "ball" and o.is_in_group("enemy") and o.has_method("hurt"):
			o.hurt(1.0)

## ledge grab (hands catch an edge automatically) and hang points (pom-poms, threads)
func _try_grabs(wish: Vector3) -> void:
	if is_on_floor() or velocity.y > 1.0: return
	var hands := global_position + Vector3.UP * (HEIGHT + 0.15)
	for h in get_tree().get_nodes_in_group("hang_point"):
		if h is Node3D and h.global_position.distance_to(hands) < 0.7:
			mode = "hang"; hang_node = h; _mode_t = 0.0; velocity = Vector3.ZERO
			Game.sfx("stick", 1.2); set_expression("joy", 0.5)
			return
	if wish.length() < 0.3: return
	var space := get_world_3d().direct_space_state
	var dir := Vector3(face.x, 0, face.z).normalized()
	var q := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * 0.8, global_position + Vector3.UP * 0.8 + dir * 0.55, Build.L_WORLD)
	var wall := space.intersect_ray(q)
	if wall.is_empty() or absf(wall.normal.y) > 0.4: return
	var down_from: Vector3 = wall.position - wall.normal * 0.25 + Vector3.UP * 0.75
	var q2 := PhysicsRayQueryParameters3D.create(down_from, down_from + Vector3.DOWN * 0.7, Build.L_WORLD)
	var top := space.intersect_ray(q2)
	if top.is_empty() or top.normal.y < 0.8: return
	# room for the hero up there?
	var q3 := PhysicsRayQueryParameters3D.create(top.position + Vector3.UP * 0.05, top.position + Vector3.UP * (HEIGHT * 0.9), Build.L_WORLD)
	if not space.intersect_ray(q3).is_empty(): return
	mode = "ledge"; _mode_t = 0.0; velocity = Vector3.ZERO
	wall_n = Vector3(wall.normal.x, 0, wall.normal.z).normalized()
	_ledge_top = top.position
	face = -wall_n
	global_position = Vector3(wall.position.x, top.position.y - HEIGHT - 0.1, wall.position.z) + wall_n * (RADIUS + 0.02)
	Game.sfx("stick", 1.0)

func _ledge_step(_dt: float) -> void:
	velocity = Vector3.ZERO
	var inp := _move_input()
	var wish := _wish_dir(inp)
	if _mode_t > 0.25 and (_jump_pressed() or wish.dot(-wall_n) > 0.5 or _mode_t > 0.9):
		# pull up onto the top
		mode = "locked"
		var tw := create_tween()
		tw.tween_property(self, "global_position", Vector3(global_position.x, _ledge_top.y + 0.05, global_position.z), 0.18)
		tw.tween_property(self, "global_position", _ledge_top + Vector3.UP * 0.05 - wall_n * 0.45, 0.14)
		tw.tween_callback(func(): mode = "normal")
		Game.sfx("paper", 1.1)
	elif wish.dot(wall_n) > 0.6:
		mode = "normal"   # let go

func _climb_step(dt: float) -> void:
	var inp := _move_input()
	var side := wall_n.cross(Vector3.UP).normalized()
	var wish := _wish_dir(inp)
	var up := -wish.dot(wall_n)                  # pushing into the wall = climb up
	if absf(inp.y) > 0.2 and absf(wish.dot(wall_n)) < 0.2: up = -inp.y
	velocity = Vector3.UP * up * CLIMB + side * wish.dot(side) * CLIMB - wall_n * 0.6
	face = -wall_n
	move_and_slide()
	var touching := false
	for i in get_slide_collision_count():
		var c := get_slide_collision(i)
		if c.get_collider() and c.get_collider().is_in_group("climbable"): touching = true
	if _jump_pressed():
		mode = "normal"
		velocity = wall_n * 3.5 + Vector3.UP * jump_velocity(JUMP_H * 0.8)
		face = wall_n
		Game.sfx("jump", 1.1)
		return
	if is_on_floor() and up < -0.1:
		mode = "normal"; return
	if not touching and _mode_t > 0.15:
		# ran out of cloth: either we are at the top (step over) or we slid off the side
		mode = "normal"
		if up > 0.1:
			velocity = Vector3.UP * 3.2 - wall_n * 2.0
	_walk_ph += dt * 6.0 * absf(up)

func _hang_step(dt: float) -> void:
	if not is_instance_valid(hang_node): mode = "normal"; return
	var target := hang_node.global_position - Vector3.UP * (HEIGHT + 0.15)
	global_position = global_position.lerp(target, 1.0 - exp(-20.0 * dt))
	velocity = Vector3.ZERO
	var inp := _move_input()
	var wish := _wish_dir(inp)
	if wish.length() > 0.2: face = face.slerp(wish.normalized(), 1.0 - exp(-8.0 * dt)).normalized()
	if _jump_pressed() and _mode_t > 0.1:
		mode = "normal"
		velocity = Vector3(face.x, 0, face.z) * 3.5 + Vector3.UP * jump_velocity(JUMP_H)
		_air_jumps = 1; apex_y = global_position.y
		Game.sfx("jump", 1.2)
	elif wish.dot(Vector3.DOWN) > 0.5 or (inp.y > 0.8 and _mode_t > 0.3):
		mode = "normal"

# ───────────────────────── actions: attack, block/dodge, transform ─────────────────────────
func _actions(on_floor: bool) -> void:
	if _act("attack") or _act("throw"): attack()
	var shield_on := _held("shield")
	if gear.get("shield", false):
		if shield_on and mode == "normal" and on_floor: mode = "block"; _refresh_gear()
		elif not shield_on and mode == "block": mode = "normal"; _refresh_gear()
	elif _act("shield"): dodge()
	if _act("power"):
		if mode == "ball": mode = "normal"; _set_flat(false)
		elif Vector3(velocity.x, 0, velocity.z).length() > WALK * 0.8 and gear.get("ball", false): mode = "ball"; Game.sfx("paper", 0.8)
	if _held("power") and mode == "normal" and on_floor and Vector3(velocity.x, 0, velocity.z).length() < 0.5 and gear.get("flat", false):
		_mode_t += 0.0
		if _flat_hold() > 0.45: mode = "flat"; _set_flat(true)
	elif mode == "flat" and not _held("power"):
		if _room_to_stand(): mode = "normal"; _set_flat(false)

var _flat_t := 0.0
func _flat_hold() -> float:
	_flat_t += get_physics_process_delta_time()
	return _flat_t

func _set_flat(on: bool) -> void:
	_flat_t = 0.0
	shape.height = FLAT_H * 2.0 + 0.01 if on else HEIGHT
	shape.radius = FLAT_H if on else RADIUS
	col.position.y = shape.height * 0.5
	Game.sfx("paper", 1.4 if on else 0.9)

func _room_to_stand() -> bool:
	var q := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * 0.05, global_position + Vector3.UP * HEIGHT, Build.L_WORLD)
	return get_world_3d().direct_space_state.intersect_ray(q).is_empty()

func dodge() -> void:
	if _dodge_t > 0.0 or mode != "normal": return
	_dodge_t = 0.3; invuln = maxf(invuln, 0.2)
	Game.sfx("paper", 1.5)

## Unarmed: shoulder bump (0.5 + push). Pencil: 3-hit combo 1/1/2, broken pencil reach 0.5, sharp 0.75.
func attack() -> void:
	if _attack_t > 0.0 or mode in ["locked", "climb", "hang", "ledge", "ball", "flat"]: return
	var armed: bool = gear.get("pencil", false)
	var dmg := 0.5
	var reach := 0.7
	if armed:
		_combo = (_combo + 1) % 3 if _combo_t > 0.0 else 0
		dmg = [1.0, 1.0, 2.0][_combo]
		if pencil_state == "sharp": dmg *= 1.5
		reach = 0.9 + (0.75 if pencil_state == "sharp" else 0.5)
		_attack_t = [10, 12, 16][_combo] / 60.0
		_combo_t = 0.5
		_hand_gear_t = 1.4
		_refresh_gear()
	else:
		_attack_t = 0.3
		velocity += face * 3.0
	Game.sfx("throw", 1.2 + randf() * 0.2)
	set_expression("grit", 0.3)
	var hit_any := false
	var center := global_position + Vector3.UP * 0.5 + face * reach * 0.6
	for e in get_tree().get_nodes_in_group("enemy"):
		if not (e is Node3D) or not e.is_visible_in_tree(): continue
		var ep: Vector3 = e.aim_point() if e.has_method("aim_point") else e.global_position
		if ep.distance_to(center) < reach + float(e.get("radius") if e.get("radius") != null else 0.5):
			if e.has_method("on_melee"): e.on_melee(self, dmg, center)
			elif e.has_method("hurt"): e.hurt(dmg)
			if e is CharacterBody3D: e.velocity += face * (6.0 if armed else 4.0) + Vector3.UP * 2.0
			hit_any = true
	for b in get_tree().get_nodes_in_group("breakable"):
		if b is Node3D and b.global_position.distance_to(center) < reach + 1.0 and b.has_method("smash"):
			b.smash(self); hit_any = true
	if hit_any:
		Game.hitstop(0.06); Game.vibrate(15)
		get_tree().call_group("cam", "shake", 0.15)

# ───────────────────────── face ─────────────────────────
func set_expression(e: String, hold := 0.0) -> void:
	expression = e; _expr_t = hold

func _blend(mesh: MeshInstance3D, name: String, v: float, dt: float) -> void:
	if mesh == null: return
	var i := mesh.find_blend_shape_by_name(name)
	if i < 0: return
	var cur := mesh.get_blend_shape_value(i)
	mesh.set_blend_shape_value(i, lerpf(cur, v, 1.0 - exp(-14.0 * dt)))

func _update_face(dt: float) -> void:
	if _expr_t > 0.0:
		_expr_t -= dt
		if _expr_t <= 0.0: expression = "happy"
	var e := expression
	if e == "happy" and hp_q <= 4: e = "tired"
	var m := {"mouth_oh": 0.0, "mouth_sad": 0.0, "mouth_grit": 0.0, "brow_angry": 0.0, "brow_scared": 0.0, "brow_tired": 0.0}
	match e:
		"joy": m.mouth_oh = 0.4
		"scared": m.mouth_oh = 1.0; m.brow_scared = 1.0
		"grit", "angry": m.mouth_grit = 1.0; m.brow_angry = 1.0
		"sad": m.mouth_sad = 1.0; m.brow_scared = 0.5
		"tired": m.mouth_sad = 0.4; m.brow_tired = 1.0
	for k in m: _blend(face_mesh, k, m[k], dt)
	# blink: lids appear only while closing/opening
	_blink_t -= dt
	if lids_mesh:
		var b := 0.0
		if _blink_t < 0.0:
			b = sin(clampf(-_blink_t / 0.16, 0.0, 1.0) * PI)
			if _blink_t < -0.16: _blink_t = randf_range(2.0, 4.5)
		lids_mesh.visible = b > 0.02
		for side in ["blink_L", "blink_R"]:
			var i := lids_mesh.find_blend_shape_by_name(side)
			if i >= 0: lids_mesh.set_blend_shape_value(i, b)

# ───────────────────────── procedural animation ─────────────────────────
## rotate bone `n` by angle `a` around a MODEL-space axis, on top of its rest pose
func _pose(n: String, axis: Vector3, a: float, extra := Quaternion.IDENTITY) -> void:
	if not _bones.has(n): return
	var i: int = _bones[n]
	var par := skel.get_bone_parent(i)
	var pg := skel.get_bone_global_rest(par).basis.get_rotation_quaternion() if par >= 0 else Quaternion.IDENTITY
	var qm := Quaternion(axis.normalized(), a) * extra
	skel.set_bone_pose_rotation(i, pg.inverse() * qm * pg * _rest[n])

func _process(dt: float) -> void:
	if skel == null: return
	var hv := Vector3(velocity.x, 0, velocity.z)
	var spd := hv.length()
	var on_floor := is_on_floor()
	_walk_ph += dt * (spd * 2.4 if on_floor else 0.0)
	var sw := sin(_walk_ph)
	var amp := clampf(spd / RUN, 0.0, 1.0)
	var t := Time.get_ticks_msec() / 1000.0
	# body
	var lean := 0.12 * amp if on_floor else 0.0
	_pose("body_low", Vector3.RIGHT, lean + 0.03 * sin(t * 2.0))
	_pose("body_up", Vector3.FORWARD, 0.05 * sin(t * 1.3) + 0.06 * sw * amp)
	# legs (model space: hero faces +Z, so a forward swing is a rotation about -X)
	var leg := 0.75 * amp * sw
	var lt := 0.0
	if not on_floor and mode == "normal": lt = 0.6
	match mode:
		"climb", "ledge":
			_pose("leg_L_thigh", Vector3.RIGHT, -0.5 + 0.4 * sin(_walk_ph)); _pose("leg_R_thigh", Vector3.RIGHT, -0.5 - 0.4 * sin(_walk_ph))
		"hang":
			_pose("leg_L_thigh", Vector3.RIGHT, -0.2 * sin(t * 3.0)); _pose("leg_R_thigh", Vector3.RIGHT, 0.2 * sin(t * 3.0))
		_:
			_pose("leg_L_thigh", Vector3.RIGHT, -leg - lt); _pose("leg_R_thigh", Vector3.RIGHT, leg - lt * 0.6)
	_pose("leg_L_shin", Vector3.RIGHT, maxf(0.0, -sw) * 0.8 * amp + lt * 0.9)
	_pose("leg_R_shin", Vector3.RIGHT, maxf(0.0, sw) * 0.8 * amp + lt * 0.9)
	# arms
	var arm_l := 0.0; var arm_r := 0.0; var flap_l := 0.0; var flap_r := 0.0
	match mode:
		"climb", "ledge", "hang":
			arm_l = -2.6 + 0.5 * sin(_walk_ph); arm_r = -2.6 - 0.5 * sin(_walk_ph)
		_:
			arm_l = 0.7 * amp * sw; arm_r = -0.7 * amp * sw
			if _fluttering > 0.0 or (not on_floor and velocity.y < 0.0 and _air_jumps == 0):
				var f := sin(t * 22.0) * 0.5
				flap_l = 1.0 + f; flap_r = -1.0 - f
			elif not on_floor:
				arm_l = -0.9; arm_r = -0.9
	if _attack_t > 0.0:
		var k := _attack_t / 0.3
		arm_r = -1.5 * k - 0.3
	if mode == "block" and _sockets.has("hand_L_block") and _sockets.hand_L_block.has("arm_pose"):
		var ap: Dictionary = _sockets.hand_L_block.arm_pose
		var r: Array = ap.model_rotation_xyzw if ap.has("model_rotation_xyzw") else [0, 0, 0, 1]
		_pose("arm_L_upper", Vector3.UP, 0.0, Quaternion(r[0], r[1], r[2], r[3]))
	else:
		_pose("arm_L_upper", Vector3.RIGHT, arm_l, Quaternion(Vector3.FORWARD, flap_l))
	_pose("arm_R_upper", Vector3.RIGHT, arm_r, Quaternion(Vector3.FORWARD, flap_r))
	# pipe-cleaner wobble (jig bones): a spring driven by acceleration
	_jiggle(dt, spd)
	# squash & stretch spring
	var tgt := Vector3.ONE
	if not on_floor and mode == "normal":
		var st: float = clampf(absf(velocity.y) / 12.0, 0.0, 0.18)
		tgt = Vector3(1.0 - st * 0.5, 1.0 + st, 1.0 - st * 0.5)
	if mode == "ball": tgt = Vector3(0.55, 0.5, 0.55)
	if mode == "flat": tgt = Vector3(1.4, 0.15, 1.4)
	# fixed sub-steps: a stiff spring integrated with a big dt (slow phones) explodes
	var n_sub := ceili(dt / (1.0 / 120.0))
	var h := dt / n_sub
	for _i in n_sub:
		var acc := (tgt - _squash) * 200.0 - _squash_v * 13.0
		_squash_v += acc * h; _squash += _squash_v * h
	_squash = _squash.clamp(Vector3.ONE * 0.1, Vector3.ONE * 1.6)
	# orientation: model +Z looks along `face`
	var look := Vector3(face.x, 0, face.z)
	if look.length() > 0.01:
		_vis_q = _vis_q.slerp(Basis.looking_at(-look.normalized(), Vector3.UP).get_rotation_quaternion(), 1.0 - exp(-16.0 * dt))
	var vb := Basis(_vis_q)
	if mode == "ball": vb = Basis(Vector3.RIGHT.rotated(Vector3.UP, atan2(face.x, face.z)), _walk_ph * 0.6) * vb
	if _dodge_t > 0.0: vb = Basis(Vector3.RIGHT.rotated(Vector3.UP, atan2(face.x, face.z)), (1.0 - _dodge_t / 0.3) * TAU) * vb
	vis.basis = vb.scaled(_squash)
	if mode == "ball": vis.position.y = 0.25
	else: vis.position.y = 0.0
	# hurt flash + blink while invulnerable
	_hurt_t = maxf(0.0, _hurt_t - dt * 3.0)
	var low := 0.5 + 0.5 * sin(Time.get_ticks_msec() / 160.0) if hp_q <= 4 else 0.0
	for m in _mats:
		m.set_shader_parameter("hurt", _hurt_t)
		m.set_shader_parameter("low_pulse", low)
		m.set_shader_parameter("tear", clampf((hearts * 4 - hp_q) / 4.0, 0.0, 3.0))
	vis.visible = invuln <= 0.0 or mode == "locked" or fmod(invuln, 0.16) > 0.05
	_update_face(dt)
	shadow.visible = mode != "locked"

func _jiggle(dt: float, spd: float) -> void:
	for n in ["arm_L_jig1", "arm_R_jig1", "leg_L_jig1", "leg_R_jig1", "arm_L_jig2", "arm_R_jig2"]:
		if not _bones.has(n): continue
		var s: Array = _jig.get(n, [0.0, 0.0])
		var drive := (velocity.y * 0.02 + spd * 0.01) * (1.0 if n.ends_with("1") else 1.4)
		var n_sub := ceili(dt / (1.0 / 120.0)); var h := dt / n_sub
		for _i in n_sub:
			s[1] += (-s[0] * 160.0 - s[1] * 9.0) * h + drive * h * 30.0 * sin(_walk_ph * 2.0 + n.length())
			s[0] = clampf(s[0] + s[1] * h, -0.5, 0.5)
		_jig[n] = s
		_pose(n, Vector3.RIGHT, s[0])
