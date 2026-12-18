class_name DustLordPaper
extends Node3D
## «سيد الغبار» for the paper hero (addendum 1 م١-٤ ١, CLAUDE.md). Project model boss_dust_lord.glb (Body, Tufts,
## Eye_L/R, Mouth, Paw_L/R), dust swirling round him, swaying hair tufts, glowing red eyes. 3 phases × 3 hits,
## all reachable with the pencil (melee, decision 33):
##  1) paw slam (red ring telegraph) → the paw sticks, he slumps forward and his eyes open wide → hit an eye.
##  2) «أنا في كل كرة غبار!»: he spits dust balls → bat one back into his mouth, or jab the mouth while he inhales.
##  3) «أطفئ النور…»: lights out, he hunts you in the dark → lure him into a pool of amber light leaking in from
##     the bed's edge: the light stuns him (he is a fear of the dark) → hit him.

signal defeated
signal phase_changed(p: int)

const HP_PER_PHASE := 3
const S := 1.05                 # model scale (≈ 8 units with the tufts: fills a third of the screen, just under the slats at 9.3)
const BODY_R := 2.7 * S
const BODY_Y := 3.38 * S        # body centre height in the model (pivot 2.7 + floor lift 0.68)

var center := Vector3.ZERO      # arena centre on the floor
var arena_r := 7.5
var light_pools: Array[Vector3] = []
var pool_r := 2.4
var phase := 0
var hits := 0
var state := "sleep"
var st := 0.0
var player: Player
var chapter: Node
var radius := 1.0               # PaperHero.attack() reach padding
var model: Node3D
var upper: Node3D               # body + tufts + eyes + mouth: squashes toward the floor when he slumps
var tufts: Node3D
var eyes: Array[Node3D] = []
var mouth: Node3D
var paws: Array[Node3D] = []
var _paw_home: Array[Vector3] = []
var _fur: Array[StandardMaterial3D] = []
var _eye_mats: Array[StandardMaterial3D] = []
var ring: MeshInstance3D
var col: AnimatableBody3D
var col_shape: SphereShape3D
var col_cs: CollisionShape3D
var swirl: CPUParticles3D
var _target := Vector3.ZERO
var _paw_i := 0
var _balls: Array[Node3D] = []
var _flash := 0.0
var _spit_n := 0
var _stream_t := 0.0
var _dark_done := false
var _squash := 1.0
var _flee := Vector3.ZERO
var _t := 0.0

class DustBall extends Node3D:
	## a spat dust ball: flies in an arc; batting it (melee) sends it back at his mouth
	var lord: Node
	var v := Vector3.ZERO
	var tgt := Vector3.ZERO
	var back := false
	var radius := 0.6
	func aim_point() -> Vector3: return global_position
	func on_melee(_h: Node, _dmg: float, _at: Vector3) -> void:
		if back: return
		back = true; Game.sfx("hit", 1.4); Game.hitstop(0.05)
		get_tree().call_group("hud", "toast", "رديتها!")

func setup(c: Vector3, ch: Node, pools: Array[Vector3]) -> void:
	center = c; chapter = ch; light_pools = pools

func _ready() -> void:
	add_to_group("boss"); add_to_group("enemy"); add_to_group("cam_block")
	model = (load("res://assets/sughayyir/boss_dust_lord.glb") as PackedScene).instantiate()
	model.scale = Vector3.ONE * S; add_child(model)
	var root: Node3D = model.get_child(0) if model.get_child_count() == 1 and not (model.get_child(0) is MeshInstance3D) else model
	upper = Node3D.new(); upper.name = "Upper"; root.add_child(upper)
	for n in root.get_children():
		if not (n is MeshInstance3D): continue
		var nm := String(n.name)
		if nm.begins_with("Paw"):
			paws.append(n); _paw_home.append(n.position)
		else:
			n.reparent(upper, true)
			if nm.begins_with("Eye"): eyes.append(n)
			elif nm.begins_with("Mouth"): mouth = n
			elif nm.begins_with("Tufts"): tufts = n
		for si in n.mesh.get_surface_count():
			var src = n.get_active_material(si)
			if not (src is StandardMaterial3D): continue
			var d: StandardMaterial3D = src.duplicate(); d.rim_enabled = true; d.rim = 0.4; d.rim_tint = 0.6
			if not nm.begins_with("Eye") and not nm.begins_with("Mouth"):
				d.albedo_color = d.albedo_color * Color(0.72, 0.68, 0.86)   # stays grey-purple under the warm amber light
			n.set_surface_override_material(si, d)
			if nm.begins_with("Eye") and d.emission_enabled: _eye_mats.append(d)
			elif not nm.begins_with("Eye"): _fur.append(d)
	for m in _fur: m.emission_enabled = true; m.emission = Color.BLACK
	# red telegraph ring (an effect, not a model)
	var tm := TorusMesh.new(); tm.inner_radius = 1.6; tm.outer_radius = 1.95; tm.rings = 32; tm.ring_segments = 4
	ring = MeshInstance3D.new(); ring.mesh = tm; ring.top_level = true; ring.visible = false
	var rm := StandardMaterial3D.new(); rm.albedo_color = Color(1, 0.15, 0.2, 0.8); rm.emission_enabled = true; rm.emission = Color(1, 0.1, 0.15)
	rm.emission_energy_multiplier = 2.5; rm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ring.material_override = rm; add_child(ring)
	# solid body
	col = AnimatableBody3D.new(); col.collision_layer = Build.L_WORLD | Build.L_ENEMY; col.sync_to_physics = false
	col_cs = CollisionShape3D.new(); col_shape = SphereShape3D.new(); col_shape.radius = BODY_R; col_cs.shape = col_shape
	col_cs.position.y = BODY_Y; col.add_child(col_cs); add_child(col)
	# dust that keeps swirling round him
	swirl = CPUParticles3D.new(); swirl.amount = 70; swirl.lifetime = 3.0; swirl.local_coords = true
	var qm := QuadMesh.new(); qm.size = Vector2(0.14, 0.14)
	var pm := StandardMaterial3D.new(); pm.albedo_color = Color("c9c2d6"); pm.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	pm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; pm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	qm.material = pm; swirl.mesh = qm
	swirl.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING; swirl.emission_ring_axis = Vector3.UP
	swirl.emission_ring_radius = BODY_R + 0.9; swirl.emission_ring_inner_radius = BODY_R + 0.3; swirl.emission_ring_height = 3.0
	swirl.position.y = BODY_Y; swirl.gravity = Vector3(0, 0.15, 0); swirl.direction = Vector3.UP; swirl.spread = 30
	swirl.initial_velocity_min = 0.1; swirl.initial_velocity_max = 0.4
	swirl.tangential_accel_min = 2.5; swirl.tangential_accel_max = 4.0
	swirl.radial_accel_min = -1.2; swirl.radial_accel_max = -0.6
	var c := Curve.new(); c.add_point(Vector2(0, 0)); c.add_point(Vector2(0.2, 1)); c.add_point(Vector2(1, 0)); swirl.scale_amount_curve = c
	add_child(swirl)

func hp_frac() -> float:
	if phase == 0: return 1.0
	return 1.0 - float((phase - 1) * HP_PER_PHASE + hits) / float(HP_PER_PHASE * 3)

func start_fight() -> void:
	player = get_tree().get_first_node_in_group("player") as Player
	_set_phase(1)

func _set_phase(p: int) -> void:
	phase = p; hits = 0; st = 0.0; state = "intro"; ring.visible = false
	phase_changed.emit(p)

func set_s(s: String) -> void:
	state = s; st = 0.0
	if s != "aim": ring.visible = false    # the telegraph only shows while he aims

func _dir_to(p: Vector3) -> Vector3:
	var d := p - global_position; d.y = 0
	return d.normalized() if d.length() > 0.01 else Vector3.BACK

func _face(p: Vector3, dt: float, k := 4.0) -> void:
	var d := _dir_to(p)
	rotation.y = lerp_angle(rotation.y, atan2(d.x, d.z), 1.0 - exp(-k * dt))   # the model faces +z

## the point the hero's pencil aims at: an eye while he slumps, the mouth while he inhales, else the body
func aim_point() -> Vector3:
	if player and state == "stunned":   # any blow on the fur counts: the side of him facing the hero, low down
		return global_position + _dir_to(player.global_position) * col_shape.radius * 0.9 + Vector3.UP * 1.0
	if player and state == "stuck":
		var best := eyes[0].global_position if eyes.size() > 0 else global_position
		for e in eyes:
			if e.global_position.distance_to(player.global_position) < best.distance_to(player.global_position): best = e.global_position
		return best
	if state == "inhale" and mouth: return mouth.global_position
	return global_position + Vector3.UP * BODY_Y * _squash

func _process(dt: float) -> void:
	_t += dt
	if tufts:   # hair tufts sway
		tufts.rotation = Vector3(sin(_t * 1.7) * 0.05, sin(_t * 0.9) * 0.04, sin(_t * 2.3) * 0.05)
	if upper:
		upper.scale = upper.scale.lerp(Vector3(1.0 + (1.0 - _squash) * 0.3, _squash, 1.0 + (1.0 - _squash) * 0.3), 1.0 - exp(-8.0 * dt))
		upper.position.y = sin(_t * 2.0) * 0.06    # breathing
	col_shape.radius = BODY_R * clampf(upper.scale.y if upper else 1.0, 0.5, 1.0)
	col_cs.position.y = maxf(col_shape.radius, BODY_Y * (upper.scale.y if upper else 1.0))
	_flash = maxf(0.0, _flash - dt * 3.0)
	for m in _fur: m.emission = Color(1, 1, 1) * _flash * 0.7

func _physics_process(dt: float) -> void:
	if player == null or phase == 0 or state == "dead": return
	st += dt
	match phase:
		1: _phase1(dt)
		2: _phase2(dt)
		3: _phase3(dt)
	_update_balls(dt)
	_keep_hero_out()
	if not (phase == 1 and state in ["aim", "slam", "stuck", "hurt"]):
		for i in paws.size(): paws[i].position = paws[i].position.lerp(_paw_home[i], 1.0 - exp(-5.0 * dt))
	# touching the fur hurts (except while he is slumped / stunned: that is your window)
	if state not in ["stuck", "hurt", "stunned", "choke"]:
		var c := global_position + Vector3.UP * BODY_Y * _squash
		if player.global_position.distance_to(c) < col_shape.radius + 0.55:
			player.take_hit(0.15, global_position)

## The body sphere grows back after the slumped counter window (and the boss moves by setting his position), so the
## hero standing next to him could end up inside it: the physics then shoved him into the floor and the camera ended
## up inside the boss (seen on a phone right before the game closed). Never let that happen: slide him out to the edge.
func _keep_hero_out() -> void:
	var c := col.global_position + col_cs.position
	var hp := player.global_position
	var d := Vector2(hp.x - c.x, hp.z - c.z)
	var r := col_shape.radius + player.body_radius() + 0.05
	if hp.y > c.y + col_shape.radius * 0.8 or d.length() >= r: return
	var dir := d.normalized() if d.length() > 0.05 else Vector2(center.x - c.x, center.z - c.z).normalized()
	if dir == Vector2.ZERO: dir = Vector2(0, 1)
	var out := Vector2(c.x, c.z) + dir * r
	player.global_position = Vector3(out.x, maxf(hp.y, center.y), out.y)
	var v := player.velocity; var inward := Vector2(v.x, v.z).dot(-dir)
	if inward > 0.0: player.velocity -= Vector3(-dir.x, 0, -dir.y) * inward

## a keep-out sphere for the camera (the fur and the tufts reach well past the collision sphere)
func cam_block() -> Array:
	return [global_position + Vector3.UP * BODY_Y * _squash, BODY_R * 1.45 * maxf(_squash, 0.6)]

func _eyes(open: float, dt: float) -> void:
	for e in eyes: e.scale = e.scale.lerp(Vector3(1.0, 0.35 + open * 0.95, 1.0), 1.0 - exp(-10.0 * dt))
	for m in _eye_mats: m.emission_energy_multiplier = 2.0 + open * 5.0

# ───────────────────────── phase 1: paw slams ─────────────────────────
func _phase1(dt: float) -> void:
	match state:
		"intro":
			_face(player.global_position, dt); _eyes(0.6, dt)
			if st > 1.2: set_s("aim")
		"aim":
			_face(player.global_position, dt)
			_target = player.global_position; _target.y = center.y
			ring.visible = true; ring.global_position = _target + Vector3.UP * 0.06
			ring.scale = Vector3.ONE * (1.3 - minf(st, 1.0) * 0.35)
			var paw := paws[_paw_i]
			paw.global_position = paw.global_position.lerp(Vector3(_target.x, center.y + 3.3, _target.z), 1.0 - exp(-3.5 * dt))
			if st > 1.15: set_s("slam")
		"slam":
			var paw2 := paws[_paw_i]
			paw2.global_position = paw2.global_position.lerp(_target + Vector3.UP * 0.55, 1.0 - exp(-30.0 * dt))
			if st > 0.12:
				ring.visible = false
				Game.sfx("slam"); Game.vibrate(70)
				get_tree().call_group("cam", "shake", 0.7)
				get_tree().call_group("fx", "spawn_burst", _target + Vector3.UP * 0.4, Color("b9b2c8"), 26)
				if player.global_position.distance_to(_target) < 1.9: player.take_hit(0.2, _target, 8.0)
				set_s("stuck")
				get_tree().call_group("hud", "hint", "مخلبه علق! اضرب عينه 👁️")
				if randf() < 0.5 and chapter: chapter.spawn_minion("mite", global_position + _dir_to(player.global_position) * 4.5)
		"stuck":   # counter window: he slumps forward, eyes wide open, paw stuck in the floor
			_squash = 0.5; _eyes(1.0, dt)
			paws[_paw_i].position.x += sin(st * 40.0) * 0.004
			if st > 2.6:
				_paw_i = 1 - _paw_i; set_s("recover")
		"recover":
			_squash = 1.0; _eyes(0.4, dt)
			for i in paws.size(): paws[i].position = paws[i].position.lerp(_paw_home[i], 1.0 - exp(-5.0 * dt))
			if st > 0.9: set_s("aim")
		"hurt":
			_squash = 0.6; _eyes(0.2, dt)
			rotation.z = sin(st * 20.0) * 0.06 * (1.0 - st)
			if st > 1.0:
				rotation.z = 0
				if hits >= HP_PER_PHASE: _to_phase(2)
				else: set_s("recover")

# ───────────────────────── phase 2: «I am in every dust ball» ─────────────────────────
func _phase2(dt: float) -> void:
	match state:
		"intro":
			_squash = 1.0
			for i in paws.size(): paws[i].position = paws[i].position.lerp(_paw_home[i], 1.0 - exp(-5.0 * dt))
			var to := center + _dir_to(player.global_position) * -3.0
			global_position = global_position.lerp(Vector3(to.x, center.y, to.z), 1.0 - exp(-2.0 * dt))
			_face(player.global_position, dt)
			if st > 1.8: set_s("spit")
		"spit":
			_squash = 1.0
			_face(player.global_position, dt)
			if _spit_n < 3 and st > 0.5 + _spit_n * 0.8:
				_spit_ball(); _spit_n += 1
			if st > 3.4:
				_spit_n = 0; set_s("inhale"); Game.sfx("inhale")
		"inhale":   # he leans down toward you, mouth wide: that is where the pencil goes
			_squash = 0.72
			_face(player.global_position, dt, 6.0)
			mouth.scale = mouth.scale.lerp(Vector3(1.3, 2.4, 1.3), 1.0 - exp(-6.0 * dt))
			var pull := mouth.global_position - player.global_position; pull.y = 0
			var k := clampf((st - 0.6) / 0.6, 0.0, 1.0)
			player.external_force = pull.normalized() * 9.0 * k
			_stream_t -= dt
			if _stream_t <= 0.0:
				_stream_t = 0.2
				get_tree().call_group("fx", "spawn_stream", player.global_position + Vector3(randf_range(-3, 3), randf_range(0, 2), randf_range(-3, 3)), mouth.global_position)
			var flat := mouth.global_position - player.global_position; flat.y = 0
			if flat.length() < 1.2:
				player.external_force = Vector3.ZERO
				player.take_hit(0.25, mouth.global_position, 9.0)
				set_s("spit")
			if st > 3.8:
				player.external_force = Vector3.ZERO; set_s("spit")
		"choke":
			player.external_force = Vector3.ZERO
			mouth.scale = mouth.scale.lerp(Vector3.ONE, 1.0 - exp(-6.0 * dt))
			rotation.x = sin(st * 18.0) * 0.05
			_eyes(1.0, dt)
			if st > 1.4:
				rotation.x = 0
				if hits >= HP_PER_PHASE: _to_phase(3)
				else: set_s("spit")
	if state != "inhale" and state != "choke" and mouth:
		mouth.scale = mouth.scale.lerp(Vector3.ONE, 1.0 - exp(-6.0 * dt))
		_eyes(0.5, dt)

func _spit_ball() -> void:
	var b := DustBall.new(); b.lord = self; get_parent().add_child(b)
	b.add_to_group("enemy")
	var m: Node3D = (load("res://assets/sughayyir/ub_dust_bunny_1.glb") as PackedScene).instantiate()
	m.scale = Vector3.ONE * 0.45; m.position.y = -0.4; b.add_child(m)
	b.global_position = mouth.global_position
	var tgt := player.global_position + Vector3(randf_range(-1.2, 1.2), 0, randf_range(-1.2, 1.2)); tgt.y = center.y
	var t := 1.25
	b.v = (tgt - b.global_position) / t + Vector3.UP * 0.5 * 18.0 * t
	b.tgt = tgt
	var mk := MeshInstance3D.new(); mk.mesh = ring.mesh; mk.material_override = ring.material_override; mk.top_level = true; mk.scale = Vector3.ONE * 0.45
	b.add_child(mk); mk.global_position = tgt + Vector3.UP * 0.06
	_balls.append(b); Game.sfx("throw", 0.5)

func _update_balls(dt: float) -> void:
	for b in _balls.duplicate():
		if not is_instance_valid(b): _balls.erase(b); continue
		var db: DustBall = b
		if db.back:
			for c in db.get_children(): if c is MeshInstance3D and c.top_level: c.visible = false
			var to := mouth.global_position - db.global_position
			db.global_position += to.normalized() * minf(16.0 * dt, to.length())
			if to.length() < 1.0:
				_balls.erase(db); db.queue_free()
				if phase == 2 and state in ["spit", "inhale"]:
					_take_hit(); set_s("choke"); Game.sfx("squish", 0.6)
					get_tree().call_group("hud", "toast", "غصّ! 😵")
			continue
		db.v.y -= 18.0 * dt
		db.global_position += db.v * dt
		db.rotate_y(dt * 4.0)
		if db.global_position.y <= center.y + 0.45 and db.v.y < 0:
			get_tree().call_group("fx", "spawn_burst", db.global_position, Color("b9b2c8"), 14)
			Game.sfx("poof", 0.8)
			if player.global_position.distance_to(db.global_position) < 1.4: player.take_hit(0.15, db.global_position)
			_balls.erase(db); db.queue_free()

# ───────────────────────── phase 3: lights out ─────────────────────────
func _phase3(dt: float) -> void:
	match state:
		"intro":
			if not _dark_done:
				_dark_done = true
				if chapter: chapter.lights(false)
			_squash = 1.0
			var to := center
			global_position = global_position.lerp(Vector3(to.x, center.y, to.z), 1.0 - exp(-2.0 * dt))
			_eyes(1.0, dt)
			if st > 2.2: set_s("chase")
		"chase":
			_eyes(0.8, dt)
			_face(player.global_position, dt, 3.0)
			var sp := 2.8 + hits * 0.4
			var np := global_position + _dir_to(player.global_position) * sp * dt
			np.y = center.y
			if Vector2(np.x - center.x, np.z - center.z).length() < arena_r + 2.5: global_position = np
			rotation.z = sin(st * 6.0) * 0.04
			if in_light(): set_s("stunned"); Game.sfx("roar", 1.6); get_tree().call_group("hud", "toast", "الضوء يحرقه! اضربه!")
		"stunned":   # the light hurts the fear of the dark: he shrinks and squints
			rotation.z = 0
			_squash = 0.5; _eyes(0.05, dt)
			if st > 2.8: _start_flee()
		"flee":
			global_position += _flee * 4.0 * dt; global_position.y = center.y
			_face(global_position + _flee, dt, 6.0); _squash = 1.0
			if st > 1.3: set_s("chase")

func in_light() -> bool:
	for p in light_pools:
		if Vector2(global_position.x - p.x, global_position.z - p.z).length() < pool_r: return true
	return false

func _start_flee() -> void:
	var away := Vector3.ZERO
	for p in light_pools:
		var d := global_position - p; d.y = 0
		if d.length() < pool_r + 1.0: away += d.normalized()
	if away.length() < 0.1: away = (center - global_position).normalized()
	_flee = Vector3(away.x, 0, away.z).normalized()
	set_s("flee")

# ───────────────────────── hits ─────────────────────────
func on_melee(_hero: Node, _dmg: float, at: Vector3) -> void:
	if phase == 1 and state == "stuck":
		for e in eyes:
			if e.global_position.distance_to(at) < 2.4:
				_take_hit(); set_s("hurt"); return
	elif phase == 2 and state == "inhale" and mouth.global_position.distance_to(at) < 2.6:
		_take_hit(); set_s("choke"); Game.sfx("squish", 0.6)
		get_tree().call_group("hud", "toast", "غصّ! 😵"); return
	elif phase == 3 and state == "stunned":
		_take_hit()
		if hits >= HP_PER_PHASE: _die()
		else: _start_flee()
		return
	# no effect: dust swallows the blow
	Game.sfx("splat", 0.6); _flash = 0.25
	match phase:
		1: get_tree().call_group("hud", "hint", "الغبار يبلع الضربة… استنَّ لين يعلق مخلبه وتنفتح عيونه")
		2: get_tree().call_group("hud", "hint", "رُد كرة الغبار لفمه، أو اضرب فمه وهو يشفط!")
		3: get_tree().call_group("hud", "hint", "في الظلام ما يتأثر… استدرجه لبقعة الضوء")

func _take_hit() -> void:
	hits += 1; _flash = 1.0
	Game.sfx("roar", 1.3); Game.hitstop(0.09); Game.vibrate(80)
	get_tree().call_group("cam", "shake", 0.5)
	get_tree().call_group("fx", "spawn_burst", aim_point(), Color("ff4d6d"), 18)

func _to_phase(p: int) -> void:
	Game.sfx("roar")
	get_tree().call_group("cam", "shake", 1.0)
	if chapter: chapter.boss_phase(p)
	_set_phase(p)

func _die() -> void:
	state = "dead"
	player.external_force = Vector3.ZERO
	Game.sfx("poof", 0.6); Game.sfx("win"); Game.hitstop(0.2); Game.vibrate(200)
	for i in 6:   # he comes apart into coloured dust (CLAUDE.md: monsters die into coloured dust)
		get_tree().call_group("fx", "spawn_burst", global_position + Vector3(randf_range(-2, 2), randf_range(1, 4), randf_range(-2, 2)), Color.from_hsv(i / 6.0, 0.7, 1.0), 26)
	col.collision_layer = 0
	swirl.emitting = false; ring.visible = false
	defeated.emit()
	var tw := create_tween(); tw.tween_property(model, "scale", Vector3.ONE * 0.02, 1.0)
	tw.tween_callback(func(): model.visible = false)
