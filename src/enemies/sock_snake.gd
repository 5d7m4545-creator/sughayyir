class_name SockSnake
extends Enemy
## «الجورب الثعبان»: hides as a crumpled sock, rises when you come close, sways, rears back (telegraph) and lunges.
## After a lunge its head rests on the floor: hit it then.

var segs: Array[MeshInstance3D] = []
var head: Node3D
var eye_mat: StandardMaterial3D
var rise := 0.0
var _lunge_dir := Vector3.FORWARD

func build() -> void:
	hp = 3; radius = 0.7; drops = 3; touch_dmg = 0.18; poof_col = Color("ff6f91")
	var a := Color.from_hsv(randf_range(0.85, 1.05), 0.55, 0.95)
	var stripe := m(a, 0.95); var stripe2 := m(Color.WHITE, 0.95)
	for i in 7:
		var s := Build.sphere(vis, 0.42 - i * 0.02, Vector3.ZERO, stripe if i % 2 == 0 else stripe2)
		segs.append(s)
	head = Node3D.new(); vis.add_child(head)
	Build.sphere(head, 0.45, Vector3.ZERO, stripe, Vector3(1, 0.85, 1.3))
	eye_mat = m(Color("fff8e0"), 0.2, 0.3)
	for s in [-1, 1]:
		Build.sphere(head, 0.13, Vector3(0.2 * s, 0.18, -0.4), eye_mat)
		Build.sphere(head, 0.06, Vector3(0.2 * s, 0.18, -0.5), m(Color("1a1020")))
	Build.box(head, Vector3(0.3, 0.05, 0.12), Vector3(0, -0.05, -0.56), m(Color("7a1030")), Vector3.ZERO, false)

func aim_point() -> Vector3: return head.global_position

func _pose(dt: float) -> void:
	# body is a chain from the base up to the head
	var base := Vector3.ZERO
	for i in segs.size():
		var t := float(i + 1) / (segs.size() + 1)
		segs[i].position = base.lerp(head.position, t) + Vector3(sin(st * 3.0 + t * 4.0) * 0.15 * (1.0 - t), sin(t * PI) * 0.4 * rise, 0)

func think(dt: float, d: float) -> void:
	velocity = Vector3.ZERO
	match state:
		"idle":
			rise = move_toward(rise, 0.0, dt * 2.0)
			head.position = head.position.lerp(Vector3(0.9, 0.35, 0), 1.0 - exp(-6 * dt))
			if d < 7.5: set_state("sway"); Game.sfx("warn", 0.8)
		"sway":
			rise = move_toward(rise, 1.0, dt * 3.0)
			face_to(player.global_position, dt, 6.0)
			head.position = head.position.lerp(Vector3(sin(st * 2.4) * 0.6, 2.2, 0.2), 1.0 - exp(-6 * dt))
			if d > 10.0: set_state("idle")
			elif st > 1.6 and d < 5.5: set_state("rear")
		"rear":  # telegraph: pull back and flash the eyes
			face_to(player.global_position, dt, 10.0)
			head.position = head.position.lerp(Vector3(0, 2.6, 1.4), 1.0 - exp(-8 * dt))
			eye_mat.emission = Color(1, 0.2, 0.2); eye_mat.emission_energy_multiplier = 1.0 + st * 4.0
			if st > 0.7:
				_lunge_dir = to_local(player.global_position).normalized()
				set_state("lunge"); Game.sfx("throw", 0.6)
		"lunge":
			var tgt := Vector3(0, 0.35, -3.6)
			head.position = head.position.lerp(tgt, 1.0 - exp(-18 * dt))
			if st > 0.25:
				set_state("rest"); Game.sfx("land", 0.6); get_tree().call_group("cam", "shake", 0.15)
		"rest":  # vulnerable window
			eye_mat.emission = Color("fff8e0"); eye_mat.emission_energy_multiplier = 0.3
			head.rotation.z = sin(st * 10.0) * 0.2
			if st > 1.4: head.rotation.z = 0; set_state("sway")
	_pose(dt)
	# the head itself is the dangerous part during a lunge
	if state == "lunge" and head.global_position.distance_to(player.global_position) < 0.9 + Slime.BASE_R * player.size:
		player.take_hit(touch_dmg, head.global_position)

func on_hurt() -> void:
	if state != "rest": set_state("rest")
