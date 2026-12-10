class_name DustMite
extends Enemy
## «عثّة الغبار»: a fuzzy grey hopper. Crouches with glowing eyes (telegraph), charges, then gets dizzy (counter window).

var eyes_mat: StandardMaterial3D
var body: MeshInstance3D
var dir := Vector3.ZERO
var _wander := Vector3.ZERO

func build() -> void:
	hp = 2; radius = 0.55; drops = 2; poof_col = Color("c9c2d6")
	# project model (tools/blender/dust_batch.py); it faces +z, the enemy logic faces -z
	var model: Node3D = (load("res://assets/sughayyir/enemy_dust_mite.glb") as PackedScene).instantiate()
	model.rotation.y = PI; vis.add_child(model)
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		for si in mi.mesh.get_surface_count():
			var src = mi.get_active_material(si)
			if not (src is StandardMaterial3D): continue
			var d: StandardMaterial3D = src.duplicate(); d.rim_enabled = true; d.rim = 0.3; d.rim_tint = 0.5
			if not String(mi.name).begins_with("Eyes"): d.albedo_color = d.albedo_color * Color(0.72, 0.68, 0.86)
			if String(mi.name).begins_with("Eyes") and d.emission_enabled and d.albedo_color.r > 0.9:
				eyes_mat = d    # the glowing yellow eye whites (telegraph colour changes)
			mi.set_surface_override_material(si, d); _mats.append(d)
	if eyes_mat == null: eyes_mat = m(Color("ffe9a8"), 0.2, 0.6)

func think(dt: float, d: float) -> void:
	match state:
		"idle":
			if st > 1.5:
				_wander = Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)).normalized(); st = 0.0
			var to_home := home - global_position; to_home.y = 0
			var w := _wander if to_home.length() < 5.0 else to_home.normalized()
			velocity.x = w.x * 1.5; velocity.z = w.z * 1.5
			face_to(global_position + w, dt, 4.0)
			vis.position.y = abs(sin(st * 9.0)) * 0.12
			if d < 8.0: set_state("warn"); Game.sfx("warn", 1.3)
		"warn":
			velocity.x = 0; velocity.z = 0
			face_to(player.global_position, dt, 12.0)
			vis.scale = Vector3(1.15, 0.75, 1.15).lerp(Vector3.ONE, 0.0)  # crouch
			eyes_mat.emission = Color(1, 0.2, 0.15); eyes_mat.emission_energy_multiplier = 1.0 + st * 4.0
			vis.position.x = sin(st * 60.0) * 0.03
			if st > 0.7:
				dir = player.global_position - global_position; dir.y = 0; dir = dir.normalized()
				velocity = dir * 7.5 + Vector3.UP * 4.0
				set_state("charge")
		"charge":
			vis.scale = Vector3(0.9, 1.15, 0.9)
			velocity.x = dir.x * 7.5; velocity.z = dir.z * 7.5
			if st > 0.15 and is_on_floor() or is_on_wall():
				set_state("dizzy"); Game.sfx("land", 0.7)
		"dizzy":
			velocity.x = move_toward(velocity.x, 0, 30 * dt); velocity.z = move_toward(velocity.z, 0, 30 * dt)
			vis.scale = Vector3.ONE
			vis.rotation.z = sin(st * 12.0) * 0.25
			eyes_mat.emission = Color("ffe9a8"); eyes_mat.emission_energy_multiplier = 0.4
			if st > 1.3: vis.rotation.z = 0; set_state("idle" if d > 8.0 else "warn")
	if state != "warn": vis.scale = vis.scale.lerp(Vector3.ONE, 1.0 - exp(-8.0 * dt))
	else: vis.scale = vis.scale.lerp(Vector3(1.2, 0.72, 1.2), 1.0 - exp(-10.0 * dt))
	gravity_move(dt)

func on_hurt() -> void:
	velocity = (global_position - player.global_position).normalized() * 5.0 + Vector3.UP * 3.0
	set_state("dizzy")
