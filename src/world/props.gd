class_name Props
## Factory for interactive objects. Zones contain Marker3D nodes with meta "kind"; the chapter turns them into these.

static func make(kind: String, m: Marker3D, chapter: Node) -> Node3D:
	match kind:
		"drop": return Drop.new()
		"secret": var s := SecretPage.new(); s.id = m.get_meta("id", m.name); return s
		"checkpoint": var c := Checkpoint.new(); c.id = m.get_meta("id", m.name); return c
		"kill": var k := Trigger.new(); k.kind = "kill"; k.box = m.get_meta("box", Vector3(10, 1, 10)); return k
		"event": var e := Trigger.new(); e.kind = "event"; e.event = m.get_meta("event", ""); e.box = m.get_meta("box", Vector3(4, 4, 4)); return e
		"load": var l := Trigger.new(); l.kind = "load"; l.event = m.get_meta("zones", ""); l.box = m.get_meta("box", Vector3(6, 6, 6)); return l
		"side": var sd := Trigger.new(); sd.kind = "side"; sd.box = m.get_meta("box", Vector3(4, 10, 10)); sd.normal = m.get_meta("normal", Vector3.RIGHT); return sd
		"cardboard": var b := Breakable.new(); b.size = m.get_meta("size", Vector3(3, 2.5, 0.5)); return b
		"catapult": return Catapult.new()
		"rail": var r := RailStart.new(); r.points = m.get_meta("points", PackedVector3Array()); return r
	return null

# ───────────────────────── drop pickup ─────────────────────────
class Drop extends Area3D:
	static var _mesh: SphereMesh
	static var _mat: StandardMaterial3D
	var amount := 0.06
	var _t := randf() * TAU
	var _mi: MeshInstance3D
	var _base := Vector3.ZERO
	func _ready() -> void:
		collision_layer = Build.L_TRIGGER; collision_mask = Build.L_PLAYER; monitorable = false
		var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = 0.6; cs.shape = sh; add_child(cs)
		if _mesh == null:
			_mesh = SphereMesh.new(); _mesh.radius = 0.2; _mesh.height = 0.34; _mesh.radial_segments = 10; _mesh.rings = 6
			_mat = StandardMaterial3D.new(); _mat.albedo_color = Color(0.25, 1.0, 0.85, 0.85); _mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			_mat.emission_enabled = true; _mat.emission = Color(0.1, 0.8, 0.65); _mat.emission_energy_multiplier = 1.4; _mat.roughness = 0.05
		_mi = MeshInstance3D.new(); _mi.mesh = _mesh; _mi.material_override = _mat; _mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		Build.fade(_mi, 45.0, 8.0)
		add_child(_mi)
		_base = position
		body_entered.connect(_on_body)
	func _process(dt: float) -> void:
		_t += dt * 2.5
		_mi.position.y = sin(_t) * 0.12 + 0.3
		_mi.rotation.y = _t * 0.5
		var p := get_tree().get_first_node_in_group("player") as Node3D
		if p and p.global_position.distance_to(global_position) < 2.4:
			global_position = global_position.lerp(p.global_position, 1.0 - exp(-6.0 * dt))  # gentle magnet
	func _on_body(b: Node) -> void:
		if b is Player:
			b.grow(amount)
			get_tree().call_group("fx", "spawn_burst", global_position + Vector3.UP * 0.3, Color(0.4, 1.0, 0.9), 6)
			queue_free()

# ───────────────────────── secret page ─────────────────────────
class SecretPage extends Area3D:
	var id := ""
	var _mi: MeshInstance3D
	func _ready() -> void:
		if id in Game.data.secrets:
			queue_free(); return
		collision_layer = Build.L_TRIGGER; collision_mask = Build.L_PLAYER; monitorable = false
		var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = 0.9; cs.shape = sh; add_child(cs)
		var q := QuadMesh.new(); q.size = Vector2(0.7, 0.9)
		var m := StandardMaterial3D.new(); m.albedo_color = Color("fff3c4"); m.emission_enabled = true; m.emission = Color("ffd36b"); m.emission_energy_multiplier = 1.2
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		_mi = MeshInstance3D.new(); _mi.mesh = q; _mi.material_override = m; add_child(_mi); _mi.position.y = 0.8
		var l := OmniLight3D.new(); l.light_color = Color("ffd36b"); l.omni_range = 2.5; l.light_energy = 1.2; l.position.y = 0.8; add_child(l)
		body_entered.connect(func(b):
			if b is Player and Game.add_secret(id):
				Game.sfx("secret"); Game.vibrate(40)
				get_tree().call_group("hud", "toast", "ورقة سرية! 📜")
				get_tree().call_group("chapter", "secrets_changed")
				get_tree().call_group("fx", "spawn_burst", global_position + Vector3.UP, Color("ffd36b"), 16)
				queue_free())
	func _process(dt: float) -> void:
		_mi.rotation.y += dt * 1.8
		_mi.position.y = 0.8 + sin(Time.get_ticks_msec() * 0.003) * 0.12

# ───────────────────────── checkpoint ─────────────────────────
class Checkpoint extends Area3D:
	var id := ""
	var _on := false
	var _flag: MeshInstance3D
	func _ready() -> void:
		collision_layer = Build.L_TRIGGER; collision_mask = Build.L_PLAYER; monitorable = false
		var cs := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = Vector3(3, 3, 3); cs.shape = sh; add_child(cs)
		Build.cyl(self, 0.05, 1.6, Vector3(0, 0.8, 0), Build.mat(Color("d0d0d8"), 0.3, 0.0, 0.8), Vector3.ZERO, false, 6)
		Build.sphere(self, 0.14, Vector3(0, 1.65, 0), Build.mat(Color("ff4d6d"), 0.3))
		_flag = Build.box(self, Vector3(0.05, 0.5, 0.7), Vector3(0, 1.25, 0.37), Build.mat(Color("aaaaaa"), 0.8), Vector3.ZERO, false)
		_on = Game.data.checkpoint == id
		_flag.material_override = Build.mat(Color("2fe0b8"), 0.6, 0.6) if _on else Build.mat(Color("bbbbbb"), 0.8)
		body_entered.connect(func(b):
			if b is Player and not _on:
				_on = true
				_flag.material_override = Build.mat(Color("2fe0b8"), 0.6, 0.6)
				b.checkpoint_pos = global_position + Vector3.UP * 0.6
				Game.checkpoint(id, b.size)
				Game.sfx("pickup", 0.7)
				get_tree().call_group("hud", "toast", "انحفظ التقدم ✓", 1.4))

# ───────────────────────── generic box trigger ─────────────────────────
class Trigger extends Area3D:
	var kind := ""
	var event := ""
	var box := Vector3(4, 4, 4)
	var normal := Vector3.RIGHT
	var _fired := false
	func _ready() -> void:
		collision_layer = Build.L_TRIGGER; collision_mask = Build.L_PLAYER; monitorable = false
		var cs := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = box; cs.shape = sh; add_child(cs)
		body_entered.connect(_enter); body_exited.connect(_exit)
	func _enter(b: Node) -> void:
		if not b is Player: return
		match kind:
			"kill": get_tree().call_group("chapter", "fell", b)
			"event":
				if not _fired:
					_fired = true; get_tree().call_group("chapter", "on_event", event, self)
			"load": get_tree().call_group("chapter", "ensure_zones", event)
			"side": get_tree().call_group("chapter", "side_view", true, normal, global_position)
	func _exit(b: Node) -> void:
		if b is Player and kind == "side":
			get_tree().call_group("chapter", "side_view", false, normal, global_position)

# ───────────────────────── cardboard wall (big slime smashes it) ─────────────────────────
class Breakable extends StaticBody3D:
	var size := Vector3(3, 2.5, 0.5)
	func _ready() -> void:
		add_to_group("breakable")
		collision_layer = Build.L_WORLD
		var cs := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = size; cs.shape = sh; cs.position.y = size.y / 2; add_child(cs)
		var m := Build.surf("cardboard", Color("c89a5e"), Color("a87a42"), 2.0)
		Build.box(self, size, Vector3(0, size.y / 2, 0), m, Vector3.ZERO, false)
		Build.box(self, Vector3(size.x * 0.9, 0.12, size.z + 0.02), Vector3(0, size.y * 0.55, 0), Build.mat(Color("d9c08a"), 0.9), Vector3.ZERO, false)
		var crack := Label3D.new(); crack.text = "كرتون"; crack.font = load("res://assets/fonts/NotoKufiArabic-Bold.ttf"); crack.font_size = 64
		crack.modulate = Color(0.35, 0.2, 0.1); crack.position = Vector3(0, size.y * 0.75, size.z / 2 + 0.03); crack.pixel_size = 0.006
		add_child(crack)
	func smash(by: Node) -> void:
		Game.sfx("break"); Game.vibrate(50); Game.hitstop(0.08)
		get_tree().call_group("cam", "shake", 0.45)
		get_tree().call_group("fx", "spawn_burst", global_position + Vector3.UP * size.y * 0.5, Color("c89a5e"), 24)
		if by is Player: by.set_expression("joy", 0.8)
		queue_free()
	func on_shot(_s: Node, _p: Vector3) -> void:
		get_tree().call_group("hud", "hint", "الكرتون قوي… لازم تكون كبير وتصدمه بجسمك")

# ───────────────────────── seesaw catapult (dice on a hair thread) ─────────────────────────
class Catapult extends Node3D:
	## Shoot the thread: the dice falls on the high end and launches whatever sits on the low end.
	## Lighter (smaller) slime flies higher.
	var board: Node3D
	var dice: Node3D
	var thread: MeshInstance3D
	var state := "armed"
	var _t := 0.0
	var _area: Area3D
	const LEN := 6.0
	func _ready() -> void:
		add_to_group("aim_target")
		Build.box(self, Vector3(1.4, 1.2, 1.4), Vector3(0, 0, 0), Build.surf("plastic", Color("ff8fb1"), Color("ffffff"), 4.0))  # eraser fulcrum
		board = Node3D.new(); board.position = Vector3(0, 1.3, 0); add_child(board)
		Build.box(board, Vector3(LEN, 0.18, 1.3), Vector3.ZERO, Build.surf("plastic", Color("ffe066"), Color("f4c430"), 2.0), Vector3.ZERO, false)
		for i in 12:
			Build.box(board, Vector3(0.04, 0.02, 0.4 if i % 2 else 0.25), Vector3(-LEN / 2 + 0.25 + i * 0.5, 0.1, -0.4), Build.mat(Color("3a2a1a")), Vector3.ZERO, false)
		var sb := StaticBody3D.new(); sb.collision_layer = Build.L_WORLD; board.add_child(sb)
		var cs := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = Vector3(LEN, 0.2, 1.3); cs.shape = sh; sb.add_child(cs)
		board.rotation.z = -0.32  # left (low) end down... the high end is +x
		dice = Node3D.new(); dice.position = Vector3(LEN / 2 - 0.5, 6.0, 0); add_child(dice)
		Build.box(dice, Vector3(1.1, 1.1, 1.1), Vector3(0, 0, 0), Build.mat(Color("fdfdfd"), 0.3), Vector3.ZERO, false)
		for p in [Vector3(0, 0.56, 0), Vector3(0.56, 0.2, 0.2), Vector3(0.56, -0.2, -0.2), Vector3(0, -0.2, 0.56), Vector3(0.2, 0.2, 0.56)]:
			Build.sphere(dice, 0.1, p, Build.mat(Color("d62839"), 0.3), Vector3(1, 0.4, 1) if abs(p.y) > 0.5 else Vector3.ONE)
		thread = Build.cyl(self, 0.03, 4.0, Vector3(LEN / 2 - 0.5, 8.6, 0), Build.mat(Color("2b1d14"), 0.9), Vector3.ZERO, false, 5)
		_area = Area3D.new(); _area.collision_layer = Build.L_TRIGGER; _area.collision_mask = 0; _area.monitorable = true
		var acs := CollisionShape3D.new(); var ash := BoxShape3D.new(); ash.size = Vector3(0.8, 4.0, 0.8); acs.shape = ash; _area.add_child(acs)
		_area.position = Vector3(LEN / 2 - 0.5, 8.6, 0); add_child(_area)
	func aim_point() -> Vector3: return thread.global_position + Vector3.DOWN * 1.0
	func on_shot(_s: Node, _p: Vector3) -> void:
		if state != "armed": return
		state = "fall"; _t = 0.0; thread.visible = false
		remove_from_group("aim_target")
		Game.sfx("click")
	func _physics_process(dt: float) -> void:
		if state == "fall":
			_t += dt
			dice.position.y -= (2.0 + 22.0 * _t) * dt
			if dice.position.y <= 2.2:
				dice.position.y = 2.2; state = "done"
				Game.sfx("slam"); get_tree().call_group("cam", "shake", 0.5)
				var tw := create_tween(); tw.tween_property(board, "rotation:z", 0.32, 0.12)
				_launch()
	func _launch() -> void:
		var p := get_tree().get_first_node_in_group("player") as Player
		if p == null: return
		var low_end := to_global(Vector3(-LEN / 2 + 0.6, 0.6, 0))
		if p.global_position.distance_to(low_end) < 1.8 and p.is_on_floor():
			var ratio: float = 3.0 / (3.0 + p.weight())   # dice weight 3
			p.velocity = to_global(Vector3(1, 0, 0)) - global_position
			p.velocity = p.velocity.normalized() * 4.0 + Vector3.UP * (10.0 + 13.0 * ratio)
			p.set_expression("joy", 1.2); Game.sfx("jump", 0.7)
			get_tree().call_group("hud", "toast", "طييير! 🚀" if ratio > 0.62 else "ثقيل شوي… جرّب تكون أصغر")
		# re-arm after a while so the puzzle can be retried
		await get_tree().create_timer(2.5).timeout
		if not is_inside_tree(): return
		var tw := create_tween(); tw.tween_property(board, "rotation:z", -0.32, 0.6)
		dice.position.y = 6.0; thread.visible = true; state = "armed"; add_to_group("aim_target")

# ───────────────────────── pencil rail ─────────────────────────
class RailStart extends Area3D:
	var points := PackedVector3Array()
	var path: Path3D
	func _ready() -> void:
		collision_layer = Build.L_TRIGGER; collision_mask = Build.L_PLAYER; monitorable = false
		path = Path3D.new(); path.curve = Curve3D.new()
		for p in points: path.curve.add_point(p)
		add_child(path)
		var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = 1.3; cs.shape = sh; add_child(cs)
		cs.position = points[0] + Vector3.UP * 0.6
		body_entered.connect(func(b):
			if b is Player and b.mode == "normal": b.ride_rail(path, 12.0))
