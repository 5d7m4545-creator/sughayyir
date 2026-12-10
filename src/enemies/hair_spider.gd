class_name HairSpider
extends Enemy
## «عنكبوت الشعر»: a hairball spider hanging from the bed slats. A red ring on the floor shows where it will drop.

var thread: MeshInstance3D
var ring: MeshInstance3D
var hang_y := 6.0
var _drop_to := Vector3.ZERO
var legs: Array[Node3D] = []

func build() -> void:
	hp = 2; radius = 0.5; drops = 2; poof_col = Color("5a4a3a")
	var hair := m(Color("3b2c24"), 1.0)
	Build.sphere(vis, 0.5, Vector3(0, 0.5, 0), hair, Vector3(1, 0.8, 1))
	for s in [-1, 1]:
		Build.sphere(vis, 0.1, Vector3(0.15 * s, 0.62, -0.4), m(Color("ff4040"), 0.3, 1.5))
	for i in 8:
		var leg := Node3D.new(); leg.rotation.y = i * TAU / 8.0 + 0.2; vis.add_child(leg); legs.append(leg)
		Build.cyl(leg, 0.04, 0.9, Vector3(0, 0.45, -0.55), hair, Vector3(0.9, 0, 0), false, 4)
	thread = Build.cyl(self, 0.02, 1.0, Vector3.ZERO, m(Color("e8e0d0")), Vector3.ZERO, false, 4)
	var tm := TorusMesh.new(); tm.inner_radius = 0.75; tm.outer_radius = 0.95; tm.rings = 24; tm.ring_segments = 4
	ring = MeshInstance3D.new(); ring.mesh = tm; ring.material_override = m(Color(1, 0.2, 0.25), 0.5, 2.0); ring.top_level = true; ring.visible = false
	add_child(ring)
	set_state("hang")

func _ready() -> void:
	super._ready()
	hang_y = global_position.y

func think(dt: float, d: float) -> void:
	match state:
		"hang":
			velocity = Vector3.ZERO
			vis.rotation.y += dt * 0.6
			thread.scale.y = 0.3; thread.position.y = 1.0
			var flat := Vector2(player.global_position.x - global_position.x, player.global_position.z - global_position.z).length()
			if flat < 4.5 and player.global_position.y < global_position.y:
				_drop_to = player.global_position
				set_state("shake"); Game.sfx("warn", 1.6)
		"shake":  # telegraph
			velocity = Vector3.ZERO
			vis.position.x = sin(st * 50.0) * 0.06
			ring.visible = true; ring.global_position = Vector3(_drop_to.x, _drop_to.y - Slime.BASE_R * player.size + 0.05, _drop_to.z)
			ring.scale = Vector3.ONE * (1.2 - st * 0.4)
			global_position.x = lerp(global_position.x, _drop_to.x, 1.0 - exp(-4 * dt))
			global_position.z = lerp(global_position.z, _drop_to.z, 1.0 - exp(-4 * dt))
			if st > 0.85: set_state("drop")
		"drop":
			vis.position.x = 0
			velocity = Vector3(0, -16.0, 0)
			move_and_slide()
			thread.scale.y = max(0.3, hang_y - global_position.y); thread.position.y = thread.scale.y * 0.5
			if is_on_floor() or st > 1.5:
				ring.visible = false; Game.sfx("land", 0.5); set_state("dazed"); get_tree().call_group("cam", "shake", 0.15)
			return
		"dazed":  # counter window
			velocity = Vector3.ZERO
			thread.visible = false
			vis.rotation.z = sin(st * 14.0) * 0.2
			if st > 1.2: vis.rotation.z = 0; set_state("walk")
		"walk":
			face_to(player.global_position, dt, 6.0)
			var dir := (player.global_position - global_position); dir.y = 0; dir = dir.normalized()
			velocity.x = dir.x * 3.2; velocity.z = dir.z * 3.2
			for i in legs.size(): legs[i].rotation.x = sin(st * 16.0 + i) * 0.25
			if st > 2.5 and d < 3.0:
				velocity = dir * 7.0 + Vector3.UP * 6.0; set_state("pounce"); Game.sfx("jump", 0.6)
		"pounce":
			if st > 0.2 and is_on_floor(): set_state("dazed")
	if state != "drop" and state != "hang" and state != "shake":
		gravity_move(dt)

func on_hurt() -> void:
	if state == "hang" or state == "shake": set_state("drop")
