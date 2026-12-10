class_name DustLord
extends Node3D
## «سيد الغبار» — chapter 1 boss under the middle of the bed. 3 phases, 3 hits each:
##  1) Paw slams: a red ring telegraphs the slam; the paw gets stuck and the eyes open → shoot the eyes.
##  2) He climbs the junk pile and inhales: shoot drops into the open mouth to make him choke; dodge spat dust balls.
##  3) Lights out: he chases you in the dark. Lure him into the toy vacuum's cone and press its switch (needs a big slime).

signal defeated
signal phase_changed(p: int)

const HP_PER_PHASE := 3
var center := Vector3.ZERO
var phase := 0          # 0 = sleeping (before the fight)
var hits := 0
var state := "sleep"
var st := 0.0
var player: Player
var chapter: Node
var body: Node3D
var eyes: Array[MeshInstance3D] = []
var eye_mat: StandardMaterial3D
var mouth: MeshInstance3D
var paws: Array[Node3D] = []
var fur_mat: StandardMaterial3D
var ring: MeshInstance3D
var col: AnimatableBody3D
var _target := Vector3.ZERO
var _paw_i := 0
var _balls: Array[Node3D] = []
var _flash := 0.0
var vacuum: Node3D
var vac_cone_center := Vector3.ZERO
var vac_switch := Vector3.ZERO
var _vac_t := 0.0
var _move_to := Vector3.ZERO
var _spit_n := 0
var _stream_t := 0.0
var _dark_done := false

func setup(c: Vector3, ch: Node) -> void:
	center = c; chapter = ch

func _ready() -> void:
	add_to_group("boss")
	fur_mat = StandardMaterial3D.new(); fur_mat.albedo_color = Color("8f879f"); fur_mat.roughness = 1.0
	fur_mat.emission_enabled = true; fur_mat.emission = Color(0, 0, 0)
	body = Node3D.new(); add_child(body)
	Build.sphere(body, 2.6, Vector3(0, 2.6, 0), fur_mat, Vector3(1.1, 0.95, 1))
	var rng := RandomNumberGenerator.new(); rng.seed = 7
	for i in 26:  # fluffy lumps all around (reads as a giant dust bunny)
		var dir := Vector3(rng.randf_range(-1, 1), rng.randf_range(-0.2, 1), rng.randf_range(-1, 1)).normalized()
		Build.sphere(body, rng.randf_range(0.6, 1.1), Vector3(0, 2.6, 0) + dir * 2.4, fur_mat)
	for i in 14:  # hairs/threads sticking out
		var d2 := Vector3(rng.randf_range(-1, 1), rng.randf_range(0, 1), rng.randf_range(-1, 1)).normalized()
		Build.cable(body, PackedVector3Array([Vector3(0, 2.6, 0) + d2 * 2.5, Vector3(0, 2.6, 0) + d2 * 3.6 + Vector3(rng.randf_range(-0.4, 0.4), 0.3, 0)]), 0.04, Color("e8e0d0"))
	eye_mat = StandardMaterial3D.new(); eye_mat.albedo_color = Color("ff2a2a"); eye_mat.emission_enabled = true; eye_mat.emission = Color("ff2020"); eye_mat.emission_energy_multiplier = 2.0
	for s in [-1, 1]:
		var e := Build.sphere(body, 0.42, Vector3(0.85 * s, 3.4, -2.25), eye_mat, Vector3(1.2, 0.5, 0.5))
		eyes.append(e)
	var mm := StandardMaterial3D.new(); mm.albedo_color = Color("1a0a12"); mm.emission_enabled = true; mm.emission = Color("400010")
	mouth = Build.sphere(body, 0.8, Vector3(0, 2.2, -2.35), mm, Vector3(1.4, 0.25, 0.5))
	for s in [-1, 1]:
		var paw := Node3D.new(); paw.position = Vector3(2.4 * s, 0.6, -1.8); add_child(paw); paws.append(paw)
		Build.sphere(paw, 0.9, Vector3.ZERO, fur_mat, Vector3(1.1, 0.7, 1.2))
		for k in 3:
			Build.cyl(paw, 0.12, 0.5, Vector3(-0.35 + k * 0.35, -0.1, -1.0), Build.mat(Color("f2ead8"), 0.4), Vector3(-1.2, 0, 0), false, 6, 0.0)
	var tm := TorusMesh.new(); tm.inner_radius = 1.9; tm.outer_radius = 2.3; tm.rings = 32; tm.ring_segments = 4
	ring = MeshInstance3D.new(); ring.mesh = tm; ring.top_level = true; ring.visible = false
	var rm := StandardMaterial3D.new(); rm.albedo_color = Color(1, 0.15, 0.2, 0.8); rm.emission_enabled = true; rm.emission = Color(1, 0.1, 0.15); rm.emission_energy_multiplier = 2.5
	rm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ring.material_override = rm; add_child(ring)
	col = AnimatableBody3D.new(); col.collision_layer = Build.L_WORLD | Build.L_ENEMY; col.sync_to_physics = false
	var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = 2.7; cs.shape = sh; cs.position.y = 2.6; col.add_child(cs)
	body.add_child(col)
	body.scale = Vector3.ONE * 0.85

func hp_frac() -> float:
	if phase == 0: return 1.0
	return 1.0 - float((phase - 1) * HP_PER_PHASE + hits) / float(HP_PER_PHASE * 3)

func start_fight() -> void:
	player = get_tree().get_first_node_in_group("player") as Player
	_set_phase(1)

func _set_phase(p: int) -> void:
	phase = p; hits = 0; st = 0.0
	phase_changed.emit(p)
	state = "intro"

func set_s(s: String) -> void:
	state = s; st = 0.0

func _flat_dir_to(p: Vector3) -> Vector3:
	var d := p - global_position; d.y = 0
	return d.normalized() if d.length() > 0.01 else Vector3.FORWARD

func _face(p: Vector3, dt: float, k := 4.0) -> void:
	var d := _flat_dir_to(p)
	rotation.y = lerp_angle(rotation.y, atan2(-d.x, -d.z), 1.0 - exp(-k * dt))

func _physics_process(dt: float) -> void:
	if player == null or phase == 0: return
	st += dt
	_flash = max(0.0, _flash - dt * 3.0)
	fur_mat.emission = Color(1, 1, 1) * _flash * 0.6
	# breathing / idle wobble
	body.position.y = sin(Time.get_ticks_msec() * 0.002) * 0.08
	match phase:
		1: _phase1(dt)
		2: _phase2(dt)
		3: _phase3(dt)
	_update_balls(dt)
	# touching the body hurts
	if state != "dead" and player.global_position.distance_to(global_position + Vector3.UP * 2.2) < 2.9 * body.scale.x + 0.3:
		player.take_hit(0.15, global_position)

# ───────────────────────── phase 1: paw slams ─────────────────────────
func _phase1(dt: float) -> void:
	match state:
		"intro":
			_face(player.global_position, dt)
			if st > 1.0: set_s("aim")
		"aim":
			_face(player.global_position, dt)
			_target = player.global_position; _target.y = center.y
			ring.visible = true; ring.global_position = _target + Vector3.UP * 0.06
			ring.scale = Vector3.ONE * (1.4 - min(st, 1.0) * 0.4)
			var paw := paws[_paw_i]
			paw.global_position = paw.global_position.lerp(Vector3(_target.x, center.y + 5.0, _target.z), 1.0 - exp(-3.0 * dt))
			if st > 1.1:
				set_s("slam")
		"slam":
			var paw2 := paws[_paw_i]
			paw2.global_position = paw2.global_position.lerp(_target + Vector3.UP * 0.5, 1.0 - exp(-30.0 * dt))
			if st > 0.12:
				ring.visible = false
				Game.sfx("slam"); Game.vibrate(70)
				get_tree().call_group("cam", "shake", 0.7)
				get_tree().call_group("fx", "spawn_burst", _target + Vector3.UP * 0.4, Color("b9b2c8"), 26)
				if player.global_position.distance_to(_target) < 2.4:
					player.take_hit(0.2, _target, 10.0)
				set_s("stuck")
				if randf() < 0.6: chapter.spawn_minion("mite", global_position + _flat_dir_to(player.global_position) * 4.0 + Vector3(randf_range(-3, 3), 0, 0))
		"stuck":  # counter window: eyes wide open
			_eyes_open(1.0, dt)
			paws[_paw_i].position.x += sin(st * 40.0) * 0.01
			if st > 2.0:
				_paw_i = 1 - _paw_i; set_s("recover")
		"recover":
			_eyes_open(0.0, dt)
			for i in 2:
				var s := -1.0 if i == 0 else 1.0
				paws[i].position = paws[i].position.lerp(Vector3(2.4 * s, 0.6, -1.8), 1.0 - exp(-5.0 * dt))
			if st > 0.8: set_s("aim")
		"hurt":
			_eyes_open(0.0, dt)
			body.rotation.z = sin(st * 20.0) * 0.1 * (1.0 - st)
			if st > 1.0:
				body.rotation.z = 0
				if hits >= HP_PER_PHASE: _to_phase(2)
				else: set_s("recover")

func _eyes_open(k: float, dt: float) -> void:
	for e in eyes:
		e.scale = e.scale.lerp(Vector3(1.2, 0.5 + k * 0.9, 0.5), 1.0 - exp(-10.0 * dt))
	eye_mat.emission_energy_multiplier = 2.0 + k * 4.0

# ───────────────────────── phase 2: inhale + spit ─────────────────────────
func _phase2(dt: float) -> void:
	match state:
		"intro":
			# leap onto the junk pile on the other side of the arena
			var to := center + Vector3(0, 2.2, -6.5)
			global_position = global_position.lerp(to, 1.0 - exp(-2.5 * dt))
			_face(player.global_position, dt)
			if st > 1.6: set_s("spit")
		"spit":
			_face(player.global_position, dt)
			if _spit_n < 3 and st > 0.4 + _spit_n * 0.7:
				_spit_ball(); _spit_n += 1
			if st > 2.8:
				_spit_n = 0; set_s("inhale"); Game.sfx("inhale")
		"inhale":  # telegraph: mouth opens and air rushes in
			_face(player.global_position, dt, 6.0)
			mouth.scale = mouth.scale.lerp(Vector3(1.4, 1.2, 0.6), 1.0 - exp(-6.0 * dt))
			var pull := (mouth.global_position - player.global_position); pull.y = 0
			var k: float = clamp((st - 0.6) / 0.6, 0.0, 1.0)
			player.external_force = pull.normalized() * 26.0 * k
			_stream_t -= dt
			if _stream_t <= 0.0:
				_stream_t = 0.2
				get_tree().call_group("fx", "spawn_stream", player.global_position + Vector3(randf_range(-3, 3), randf_range(0, 2), randf_range(-3, 3)), mouth.global_position)
			if player.global_position.distance_to(mouth.global_position) < 2.2:
				player.external_force = Vector3.ZERO
				player.take_hit(0.25, mouth.global_position, 12.0)
				set_s("spit")
			if st > 3.6:
				player.external_force = Vector3.ZERO; set_s("spit")
		"choke":  # counter success
			player.external_force = Vector3.ZERO
			mouth.scale = mouth.scale.lerp(Vector3(1.4, 0.25, 0.5), 1.0 - exp(-6.0 * dt))
			body.rotation.x = sin(st * 18.0) * 0.08
			_eyes_open(1.0, dt)
			if st > 1.4:
				body.rotation.x = 0
				if hits >= HP_PER_PHASE: _to_phase(3)
				else: set_s("spit")
	if state != "inhale" and state != "choke":
		mouth.scale = mouth.scale.lerp(Vector3(1.4, 0.25, 0.5), 1.0 - exp(-6.0 * dt))
		_eyes_open(0.0, dt)

func _spit_ball() -> void:
	var b := Node3D.new(); get_parent().add_child(b)
	Build.sphere(b, 0.55, Vector3.ZERO, fur_mat)
	b.global_position = mouth.global_position
	var tgt := player.global_position + Vector3(randf_range(-1.5, 1.5), 0, randf_range(-1.5, 1.5)); tgt.y = center.y
	var t := 1.1
	b.set_meta("v", (tgt - b.global_position) / t + Vector3.UP * 11.0 * t)
	b.set_meta("tgt", tgt)
	var mk := MeshInstance3D.new(); mk.mesh = ring.mesh; mk.material_override = ring.material_override; mk.top_level = true; mk.scale = Vector3.ONE * 0.5
	b.add_child(mk); mk.global_position = tgt + Vector3.UP * 0.06
	_balls.append(b); Game.sfx("throw", 0.5)

func _update_balls(dt: float) -> void:
	for b in _balls.duplicate():
		if not is_instance_valid(b): _balls.erase(b); continue
		var v: Vector3 = b.get_meta("v"); v.y -= 22.0 * dt; b.set_meta("v", v)
		b.global_position += v * dt
		if b.global_position.y <= center.y + 0.5 and v.y < 0:
			get_tree().call_group("fx", "spawn_burst", b.global_position, Color("b9b2c8"), 14)
			Game.sfx("poof", 0.8)
			if player.global_position.distance_to(b.global_position) < 1.8: player.take_hit(0.15, b.global_position)
			_balls.erase(b); b.queue_free()

# ───────────────────────── phase 3: lights out + vacuum ─────────────────────────
func _phase3(dt: float) -> void:
	match state:
		"intro":
			if not _dark_done:
				_dark_done = true; chapter.lights(false)
			global_position = global_position.lerp(center + Vector3(0, 0, 5.0), 1.0 - exp(-2.0 * dt))
			_eyes_open(1.0, dt)
			if st > 2.0: set_s("chase")
		"chase":
			_eyes_open(0.6, dt)
			_face(player.global_position, dt, 3.0)
			var d := _flat_dir_to(player.global_position)
			var sp := 3.6 + hits * 0.5
			var np := global_position + d * sp * dt
			np.y = center.y
			if (np - center).length() < 8.5: global_position = np
			body.rotation.z = sin(st * 6.0) * 0.06
		"sucked":
			# the vacuum pulls him in; he struggles free
			var to := vac_cone_center
			global_position = global_position.lerp(Vector3(to.x, center.y, to.z), 1.0 - exp(-3.0 * dt))
			body.scale = body.scale.lerp(Vector3.ONE * (0.85 - st * 0.1), 1.0 - exp(-4.0 * dt))
			body.rotation.y += dt * 8.0
			if st > 1.6:
				body.scale = Vector3.ONE * 0.85; body.rotation.y = 0
				if hits >= HP_PER_PHASE: _die()
				else:
					global_position = center + (global_position - center).normalized() * -5.0
					global_position.y = center.y
					set_s("chase")

func in_vacuum_cone() -> bool:
	var d := global_position - vac_cone_center; d.y = 0
	return d.length() < 3.4

## called by the chapter when the player presses the vacuum switch
func vacuum_fired() -> void:
	if phase != 3 or state != "chase": return
	if in_vacuum_cone():
		hits += 1; _flash = 1.0
		Game.sfx("roar"); Game.hitstop(0.1); Game.vibrate(90)
		get_tree().call_group("cam", "shake", 0.6)
		set_s("sucked")

func on_shot(_shot: Node, p: Vector3) -> void:
	if phase == 1 and state == "stuck" and p.y > global_position.y + 2.2:
		_take_hit(); set_s("hurt")
	elif phase == 2 and state == "inhale":
		_take_hit(); set_s("choke"); Game.sfx("squish", 0.6)
		get_tree().call_group("hud", "toast", "غصّ! 😵")
	else:
		Game.sfx("splat", 0.6)
		_flash = 0.3
		if phase == 1: get_tree().call_group("hud", "hint", "الغبار يبلع الطلقات… استنَّ لين يعلق مخلبه وتنفتح عيونه")
		elif phase == 2: get_tree().call_group("hud", "hint", "ارمِ في فمه وهو يشفط!")
		else: get_tree().call_group("hud", "hint", "ما يتأثر بالرمي في الظلام… استدرجه لفوهة المكنسة واضغط زرها")

func _take_hit() -> void:
	hits += 1; _flash = 1.0
	Game.sfx("roar", 1.3); Game.hitstop(0.09); Game.vibrate(80)
	get_tree().call_group("cam", "shake", 0.5)
	get_tree().call_group("fx", "spawn_burst", eyes[0].global_position, Color("ff4d6d"), 18)

func _to_phase(p: int) -> void:
	Game.sfx("roar")
	get_tree().call_group("cam", "shake", 1.0)
	chapter.boss_phase(p)
	_set_phase(p)

func _die() -> void:
	state = "dead"
	player.external_force = Vector3.ZERO
	Game.sfx("poof", 0.6); Game.sfx("win"); Game.hitstop(0.2); Game.vibrate(200)
	for i in 6:
		get_tree().call_group("fx", "spawn_burst", global_position + Vector3(randf_range(-2, 2), randf_range(1, 4), randf_range(-2, 2)), Color.from_hsv(i / 6.0, 0.7, 1.0), 26)
	defeated.emit()
	var tw := create_tween(); tw.tween_property(body, "scale", Vector3.ONE * 0.01, 0.8)
	tw.tween_callback(queue_free)
