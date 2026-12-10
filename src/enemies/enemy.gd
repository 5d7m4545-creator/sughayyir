class_name Enemy
extends CharacterBody3D
## Shared enemy logic: HP, contact damage, readable telegraphs, poof into colored dust (no gore), drop slime droplets.

var hp := 2.0
var radius := 0.6
var touch_dmg := 0.15
var drops := 2
var state := "idle"
var st := 0.0
var player: Player
var vis: Node3D
var home := Vector3.ZERO
var poof_col := Color("b9b2c8")
var _flash := 0.0
var _mats: Array[StandardMaterial3D] = []
var _orig := {}
var _active := true

func _ready() -> void:
	add_to_group("enemy"); add_to_group("aim_target")
	collision_layer = Build.L_ENEMY; collision_mask = Build.L_WORLD
	var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = radius; cs.shape = sh; cs.position.y = radius; add_child(cs)
	vis = Node3D.new(); add_child(vis)
	home = global_position
	build()

func build() -> void: pass

func m(col: Color, rough := 0.8, emit := 0.0) -> StandardMaterial3D:
	var mt := StandardMaterial3D.new(); mt.albedo_color = col; mt.roughness = rough
	if emit > 0.0: mt.emission_enabled = true; mt.emission = col; mt.emission_energy_multiplier = emit
	_mats.append(mt)
	return mt

func aim_point() -> Vector3: return global_position + Vector3.UP * radius

func set_state(s: String) -> void:
	state = s; st = 0.0

func _physics_process(dt: float) -> void:
	if player == null:
		player = get_tree().get_first_node_in_group("player") as Player
		if player == null: return
	# sleep when far from the player (cheap): no AI, no physics
	var d := global_position.distance_to(player.global_position)
	_active = d < 40.0
	if not _active: return
	st += dt
	think(dt, d)
	if d < radius + player.body_radius() + 0.05 and state != "dizzy" and state != "dead":
		player.take_hit(touch_dmg, global_position)
	if _flash > 0.0:
		_flash = maxf(0.0, _flash - dt * 4.0)
		for mt in _mats:
			if not _orig.has(mt): _orig[mt] = [mt.emission_enabled, mt.emission, mt.emission_energy_multiplier]
			mt.emission_enabled = true
			if _flash > 0.0:
				mt.emission = Color(1, 1, 1); mt.emission_energy_multiplier = _flash * 2.0
			else:
				mt.emission_enabled = _orig[mt][0]; mt.emission = _orig[mt][1]; mt.emission_energy_multiplier = _orig[mt][2]

func think(_dt: float, _d: float) -> void: pass

func face_to(p: Vector3, dt: float, k := 8.0) -> void:
	var d := p - global_position; d.y = 0
	if d.length() < 0.01: return
	var want := atan2(-d.x, -d.z)
	rotation.y = lerp_angle(rotation.y, want, 1.0 - exp(-k * dt))

func on_shot(shot: Node, _p: Vector3) -> void:
	hurt(float(shot.power) if shot.get("power") != null else 1.0)

func hurt(n: float = 1.0) -> void:
	if state == "dead": return
	hp -= n; _flash = 1.0
	Game.sfx("hit"); Game.vibrate(20)
	if hp <= 0:
		die()
	else:
		on_hurt()

func on_hurt() -> void: pass

func die() -> void:
	set_state("dead")
	remove_from_group("aim_target")
	Game.sfx("poof"); Game.hitstop(0.05)
	get_tree().call_group("fx", "spawn_burst", global_position + Vector3.UP * radius, poof_col, 22)
	get_tree().call_group("fx", "spawn_burst", global_position + Vector3.UP * radius, Color.from_hsv(randf(), 0.6, 1.0), 10)
	for i in drops:
		var dp := Props.Drop.new()
		get_parent().add_child(dp)
		dp.global_position = global_position + Vector3(randf_range(-1, 1), 0.2, randf_range(-1, 1))
	get_tree().call_group("chapter", "enemy_died", self)
	queue_free()

func gravity_move(dt: float) -> void:
	velocity.y -= 22.0 * dt
	move_and_slide()
