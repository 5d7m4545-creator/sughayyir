class_name Chapter1
extends Node3D
## The room + chapter 1 («تحت السرير»). Streams zones in the background from hidden load points,
## turns zone markers into gameplay objects, and runs the intro, events, chase and the Dust Lord fight.

signal chapter_finished
signal paused

const ZONES := {
	"room": "res://zones/room.tscn", "u1": "res://zones/u1.tscn", "u2": "res://zones/u2.tscn",
	"u3": "res://zones/u3.tscn", "u4": "res://zones/u4.tscn",
}
const CP_ZONE := {"hub": "room", "u1": "u1", "u2": "u2", "u3_climb": "u3", "u3_beam": "u3", "u4": "u4"}
const SECRET_TOTAL := 4

var zones := {}        # name -> Node3D (instanced)
var loading := {}      # name -> true while a threaded request is pending
var player: Slime
var rig: CamRig
var hud: Hud
var env: WorldEnvironment
var sun: DirectionalLight3D
var mode := "title"    # title / intro / play / cutscene / done
var boss: DustLord
var ball: Node3D
var _ball_v := 0.0
var bag_pos := Vector3(-8, 0, 2)
var _intro_t := 0.0
var _intro_nodes := {}
var _fx_pool: Array[CPUParticles3D] = []
var _fx_i := 0
var _blocker: StaticBody3D
var _boss_cam := false
var _vac_switch := Vector3.ZERO
var _vac_cd := 0.0
var _dark := 0.0
var _lights_on := true
var _hint_t := 0.0
var _near_bag := false

func _ready() -> void:
	add_to_group("chapter"); add_to_group("fx")
	_make_env()
	_make_fx()
	rig = CamRig.new(); rig.add_to_group("cam"); add_child(rig)
	hud = Hud.new(); add_child(hud)
	hud.pause_requested.connect(func(): paused.emit())
	hud.visible = false
	player = Slime.new(); player.shot_parent = self; add_child(player)
	player.size_changed.connect(hud.set_size)
	player.died.connect(_on_died)
	rig.target = player
	hud.set_secrets(_secret_count(), SECRET_TOTAL)
	ensure_zones("room", true)

# ───────────────────────── environment ─────────────────────────
func _make_env() -> void:
	env = WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR; e.background_color = Color("1b1024")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color("8a7bc8"); e.ambient_light_energy = 0.55
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC; e.tonemap_white = 1.2
	e.glow_enabled = true; e.glow_intensity = 0.7; e.glow_bloom = 0.08; e.glow_hdr_threshold = 0.9
	e.fog_enabled = true; e.fog_light_color = Color("3a2448"); e.fog_density = 0.012; e.fog_sky_affect = 0.0
	e.adjustment_enabled = true; e.adjustment_saturation = 1.18; e.adjustment_contrast = 1.05
	env.environment = e; add_child(env)
	sun = DirectionalLight3D.new(); sun.light_color = Color("ffcf9a"); sun.light_energy = 0.9
	sun.rotation = Vector3(deg_to_rad(-52), deg_to_rad(-35), 0); sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 40.0; sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	add_child(sun)
	# glowing dust motes that drift around the camera
	var motes := CPUParticles3D.new(); motes.name = "Motes"; motes.amount = 70; motes.lifetime = 8.0; motes.preprocess = 8.0
	motes.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX; motes.emission_box_extents = Vector3(12, 6, 12)
	motes.direction = Vector3(0.2, 1, 0); motes.spread = 60; motes.initial_velocity_min = 0.05; motes.initial_velocity_max = 0.25; motes.gravity = Vector3.ZERO
	var q := QuadMesh.new(); q.size = Vector2(0.07, 0.07)
	var mm := StandardMaterial3D.new(); mm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; mm.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mm.albedo_color = Color(1.0, 0.85, 0.6, 0.8); mm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; mm.albedo_texture = Slime._radial_tex()
	mm.emission_enabled = true; mm.emission = Color(1, 0.8, 0.5); mm.emission_energy_multiplier = 1.5
	q.material = mm; motes.mesh = q; motes.local_coords = false
	add_child(motes)

func _make_fx() -> void:
	var sm := SphereMesh.new(); sm.radius = 0.09; sm.height = 0.18; sm.radial_segments = 6; sm.rings = 3
	var m := StandardMaterial3D.new(); m.vertex_color_use_as_albedo = true; m.emission_enabled = true; m.emission_energy_multiplier = 0.6; m.roughness = 0.6
	sm.material = m
	for i in 10:
		var p := CPUParticles3D.new(); p.one_shot = true; p.emitting = false; p.amount = 24; p.lifetime = 0.8; p.explosiveness = 0.95
		p.mesh = sm; p.direction = Vector3.UP; p.spread = 180; p.initial_velocity_min = 2.5; p.initial_velocity_max = 6.5
		p.gravity = Vector3(0, -9, 0); p.scale_amount_min = 0.6; p.scale_amount_max = 1.6
		var curve := Curve.new(); curve.add_point(Vector2(0, 1)); curve.add_point(Vector2(1, 0)); p.scale_amount_curve = curve
		add_child(p); _fx_pool.append(p)

func spawn_burst(pos: Vector3, col: Color, n := 16) -> void:
	var p := _fx_pool[_fx_i]; _fx_i = (_fx_i + 1) % _fx_pool.size()
	p.global_position = pos; p.color = col; p.amount = clamp(n, 4, 32)
	p.restart(); p.emitting = true

func spawn_stream(from: Vector3, to: Vector3) -> void:
	var p := _fx_pool[_fx_i]; _fx_i = (_fx_i + 1) % _fx_pool.size()
	p.global_position = from; p.color = Color("c9c2d6"); p.amount = 4
	p.direction = (to - from).normalized(); p.spread = 8; p.gravity = Vector3.ZERO
	p.restart(); p.emitting = true
	await get_tree().create_timer(0.9).timeout
	p.direction = Vector3.UP; p.spread = 180; p.gravity = Vector3(0, -9, 0)

# ───────────────────────── zone streaming ─────────────────────────
## spec: "u2,-room" → make sure u2 is loaded (in the background), free room.
func ensure_zones(spec: String, sync := false) -> void:
	for raw in spec.split(",", false):
		var n := raw.strip_edges()
		if n.begins_with("-"):
			_free_zone(n.substr(1))
		elif not zones.has(n) and not loading.has(n):
			if sync:
				_instance_zone(n, load(ZONES[n]))
			else:
				ResourceLoader.load_threaded_request(ZONES[n], "PackedScene", true)
				loading[n] = true

func _free_zone(n: String) -> void:
	if zones.has(n):
		zones[n].queue_free(); zones.erase(n)

func zone_ready(n: String) -> bool: return zones.has(n)

func _poll_loading() -> void:
	for n in loading.keys():
		var stt := ResourceLoader.load_threaded_get_status(ZONES[n])
		if stt == ResourceLoader.THREAD_LOAD_LOADED:
			loading.erase(n)
			_instance_zone(n, ResourceLoader.load_threaded_get(ZONES[n]))
		elif stt == ResourceLoader.THREAD_LOAD_FAILED or stt == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
			loading.erase(n); push_error("zone failed to load: " + n)

func _instance_zone(n: String, ps: PackedScene) -> void:
	var z := ps.instantiate() as Node3D
	add_child(z); zones[n] = z
	var mk := z.get_node_or_null("Markers")
	if mk == null: return
	for m in mk.get_children():
		var kind: String = m.get_meta("kind", "")
		var obj: Node3D = Props.make(kind, m, self)
		if obj == null:
			obj = _special(kind, m, z)
		if obj:
			obj.position = m.position  # zone roots sit at the origin; position before _ready()
			z.add_child(obj)
	if n == "room" and Game.data.current == -1 and not _blocker:
		_make_blocker()

func _special(kind: String, m: Marker3D, z: Node3D) -> Node3D:
	match kind:
		"mite": return DustMite.new()
		"snake": return SockSnake.new()
		"spider": return HairSpider.new()
		"bag": bag_pos = m.global_position
		"vac_cone": _vac_cone_pos = m.global_position
		"vac_switch":
			_vac_switch = m.global_position
			var pad := Node3D.new()
			Build.cyl(pad, 1.4, 0.35, Vector3(0, 0.17, 0), Build.mat(Color("ffbe0b"), 0.4), Vector3.ZERO, true, 20)
			Build.cyl(pad, 0.9, 0.2, Vector3(0, 0.45, 0), Build.mat(Color("ff006e"), 0.3, 0.6), Vector3.ZERO, false, 20)
			var lb := Label3D.new(); lb.text = "تشغيل"; lb.font = load("res://assets/fonts/NotoKufiArabic-Bold.ttf"); lb.font_size = 72
			lb.billboard = BaseMaterial3D.BILLBOARD_ENABLED; lb.position.y = 1.6; lb.pixel_size = 0.008; pad.add_child(lb)
			return pad
		"boss":
			boss = DustLord.new(); boss.setup(m.global_position, self)
			boss.defeated.connect(_on_boss_defeated)
			return boss
	return null

var _vac_cone_pos := Vector3.ZERO

func _make_blocker() -> void:
	_blocker = StaticBody3D.new(); _blocker.collision_layer = Build.L_WORLD
	var cs := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = Vector3(40, 2, 1); cs.shape = sh; _blocker.add_child(cs)
	_blocker.position = Vector3(0, 0.5, Ch1Zones.BED_Z0 + 1.6)
	add_child(_blocker)

# ───────────────────────── flow: title / intro / resume ─────────────────────────
func setup_title() -> void:
	mode = "title"
	player.mode = "locked"
	player.global_position = Vector3(-3.0, 0.45, 8.0)
	player.face = Vector3(0.3, 0, 1).normalized()
	hud.visible = false
	rig.set_cine("fixed", Vector3(0.6, 2.4, 14.5), Vector3(-4.5, 1.6, 5.2))
	rig.snap()
	Game.play_music(196.0, 84.0)

func play_intro() -> void:
	mode = "intro"; _intro_t = 0.0
	player.visible = false; player.mode = "locked"
	player.global_position = Vector3(-3.0, 0.45, 8.0)
	player.set_size(1.0, true)
	# the crumpled paper and the flat drawing
	var cr := Build.sphere(self, 0.7, bag_pos + Vector3(0, 9, 0), Build.surf("paper", Color("fffdf5"), Color("d8d0c0"), 3.0), Vector3(1, 0.85, 1.1))
	var pq := QuadMesh.new(); pq.size = Vector2(2.2, 2.8); pq.orientation = PlaneMesh.FACE_Y
	var pm := StandardMaterial3D.new(); pm.albedo_texture = _drawing_tex(); pm.roughness = 0.9; pm.cull_mode = BaseMaterial3D.CULL_DISABLED
	var page := MeshInstance3D.new(); page.mesh = pq; page.material_override = pm; page.scale = Vector3.ONE * 0.01
	page.position = Vector3(-3.0, 0.04, 8.0); add_child(page)
	_intro_nodes = {"crumple": cr, "page": page}
	hud.visible = false
	Game.sfx("paper")

func _drawing_tex() -> ImageTexture:
	var w := 220; var h := 280
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8); img.fill(Color("fbf6e9"))
	for y in range(20, h, 22): img.fill_rect(Rect2i(8, y, w - 16, 2), Color("b9d4f1"))
	var ink := Color("1d8f7a")
	for a in 400:  # the slime doodle: a blob outline, two eyes, a smile
		var t := a / 400.0 * TAU
		var r := 70.0 + 6.0 * sin(t * 5.0)
		var x := int(110 + cos(t) * r * 1.05); var yy := int(160 + sin(t) * r * 0.8)
		if sin(t) > 0.55: yy = 160 + int(r * 0.62)
		img.fill_rect(Rect2i(x - 2, yy - 2, 5, 5), ink)
	for s in [-1, 1]:
		for yy in range(-14, 15):
			for xx in range(-11, 12):
				if xx * xx / 121.0 + yy * yy / 196.0 < 1.0:
					img.set_pixel(110 + s * 28 + xx, 145 + yy, Color.WHITE if xx * xx + yy * yy > 40 else ink)
	for a in 40:
		var t2 := PI * 0.2 + a / 40.0 * PI * 0.6
		img.fill_rect(Rect2i(110 + int(cos(t2) * 22) - 2, 178 + int(sin(t2) * 12) - 2, 4, 4), ink)
	return ImageTexture.create_from_image(img)

func _update_intro(dt: float) -> void:
	_intro_t += dt
	var t := _intro_t
	var cr: MeshInstance3D = _intro_nodes.crumple
	var page: MeshInstance3D = _intro_nodes.page
	var land := Vector3(-3.0, 0.5, 8.0)
	# camera: wide on the bag → close on the paper → behind the slime
	if t < 2.2:
		rig.set_cine("fixed", bag_pos + Vector3(10, 6, 14), bag_pos + Vector3(2, 4, 3))
		var k: float = clamp(t / 1.8, 0.0, 1.0)
		var top := bag_pos + Vector3(0, 9.4, 0)
		cr.position = top.lerp(land, k) + Vector3.UP * sin(k * PI) * 5.0
		cr.rotation = Vector3(t * 6.0, t * 4.0, 0)
		if t > 1.8 and not _intro_nodes.has("landed"):
			_intro_nodes.landed = true; Game.sfx("land", 0.8); spawn_burst(land, Color("fbf6e9"), 10)
	elif t < 3.6:
		rig.set_cine("fixed", land + Vector3(0.0, 3.4, 3.0), land)
		var k2: float = clamp((t - 2.2) / 1.0, 0.0, 1.0)
		cr.scale = Vector3.ONE * (1.0 - k2) * 0.9 + Vector3.ONE * 0.01
		page.scale = Vector3.ONE * (0.1 + 0.9 * k2); page.rotation.y = (1.0 - k2) * 2.5
		if t > 2.3 and not _intro_nodes.has("unfold"): _intro_nodes.unfold = true; Game.sfx("paper")
	elif t < 5.2:
		# the drawing swells up out of the page into 3D
		cr.visible = false
		var k3: float = clamp((t - 3.6) / 1.0, 0.0, 1.0)
		if not player.visible:
			player.visible = true; Game.sfx("squish", 0.8); spawn_burst(land, Color(0.3, 1, 0.85), 18)
		player.global_position = land + Vector3.UP * 0.0
		player.face = Vector3(0, 0, 1)
		player.vis.scale = Vector3(1.0, max(0.02, k3), 1.0) * player.size
		player._squash = Vector3(1.0 + (1.0 - k3) * 0.4, max(0.05, k3), 1.0 + (1.0 - k3) * 0.4)
		(page.material_override as StandardMaterial3D).albedo_color.a = 1.0
		rig.set_cine("fixed", land + Vector3(0.3, 1.6, 3.2), land + Vector3(0, 0.4, 0))
	elif t < 8.0:
		# looks around, curious → happy
		var k4 := t - 5.2
		player.face = Vector3(sin(k4 * 2.2) * 0.9, 0, 1).normalized()
		player.set_expression("scared" if k4 < 1.0 else ("happy" if k4 < 2.0 else "joy"))
		if k4 > 0.2 and not _intro_nodes.has("blink"): _intro_nodes.blink = true; hud.visible = true; hud.say("…وين أنا؟ 👀", 2.4)
		rig.set_cine("fixed", land + Vector3(0.6, 1.3, 2.8), land + Vector3(0, 0.45, 0))
		page.scale = page.scale.lerp(Vector3.ONE * 0.01, dt * 0.6)
	else:
		page.queue_free(); cr.queue_free(); _intro_nodes.clear()
		Game.data.intro_seen = true; Game.save_game()
		_begin_play(land)
		hud.say("كيس زبالة… مليان أوراق رماها الولد. كل ورقة فكرة! ✨", 4.0)
		hud.hint("اسحب يسار عشان تمشي، ويمين عشان تلف الكاميرا. قفز = نط", 6.0)

func _begin_play(at: Vector3) -> void:
	mode = "play"
	player.visible = true
	player.global_position = at
	player.mode = "normal"
	player.checkpoint_pos = at
	rig.set_cine("")
	rig.yaw = 0.0; rig.pitch = -0.35
	rig.snap()
	hud.visible = true
	hud.set_size(player.size)
	hud.touch.locked_ids = {"power": true}
	hud.touch.set_button("power", true)
	Game.play_music(196.0, 84.0)

func resume_from_save() -> void:
	var cp: String = Game.data.checkpoint
	var zone: String = CP_ZONE.get(cp, "room")
	if Game.data.current == -1: zone = "room"; cp = "hub"
	ensure_zones(zone, true)
	if zone == "u1": ensure_zones("room", true)
	var pos := Vector3(-3, 0.5, 8)
	var z: Node3D = zones[zone]
	for m in z.get_node("Markers").get_children():
		if m.get_meta("kind", "") == "checkpoint" and m.get_meta("id", "") == cp:
			pos = m.global_position + Vector3.UP * 0.6
	player.set_size(float(Game.data.size), true)
	_begin_play(pos)
	if Game.data.current == 0 and _blocker: _blocker.queue_free(); _blocker = null
	hud.title_card("تحت السرير" if Game.data.current == 0 else "الغرفة", "", 2.0)

# ───────────────────────── per frame ─────────────────────────
func _process(dt: float) -> void:
	_poll_loading()
	var motes := get_node("Motes") as CPUParticles3D
	motes.global_position = rig.global_position + (-rig.global_transform.basis.z) * 6.0
	match mode:
		"intro": _update_intro(dt)
		"play": _update_play(dt)
	_dark = move_toward(_dark, 0.0 if _lights_on else 1.0, dt * 1.5)
	player.dark = _dark

func _update_play(dt: float) -> void:
	# the room's bed model has a solid base: hide it while the slime is under the bed (the shell zones draw the underside)
	if zones.has("room"):
		var bv := zones.room.get_node_or_null("BedVisual") as Node3D
		if bv: bv.visible = not (player.global_position.z < Ch1Zones.BED_Z0 - 0.5 and player.global_position.y < Ch1Zones.SLAT_Y)
	# the bag: open a paper (interact)
	var near := player.global_position.distance_to(bag_pos) < 8.5 and zones.has("room")
	if near != _near_bag:
		_near_bag = near
		hud.touch.set_button("interact", near, "الكيس")
		if near and Game.data.current == -1: hud.hint("اضغط «تفاعل» عشان تفتح ورقة من الكيس 📜", 4.0)
	if near and Input.is_action_just_pressed("interact"):
		_open_paper_ui()
	# boss camera framing + vacuum switch
	if _boss_cam and is_instance_valid(boss) and boss.phase > 0:
		var bp := boss.global_position
		var away := player.global_position - bp; away.y = 0
		away = away.normalized() if away.length() > 0.1 else Vector3.BACK
		rig.set_cine("chase", player.global_position + away * 3.4 + Vector3.UP * 3.6, player.global_position.lerp(bp + Vector3.UP * 1.8, 0.28) + Vector3.UP * 0.4)
		hud.boss(true, "", boss.hp_frac())
		_vac_cd = max(0.0, _vac_cd - dt)
		if boss.phase == 3 and _vac_cd <= 0.0 and player.global_position.distance_to(_vac_switch) < 1.6 and player.is_on_floor():
			if player.size >= 1.1:
				_vac_cd = 2.5; Game.sfx("switch"); Game.sfx("inhale", 0.7)
				spawn_stream(_vac_cone_pos + Vector3(0, 1, 0), _vac_cone_pos.lerp(_vac_switch, 0.3) + Vector3.UP)
				boss.vac_cone_center = _vac_cone_pos
				boss.vacuum_fired()
			else:
				_vac_cd = 1.5; Game.sfx("warn")
				hud.toast("الزر قاسي… لازم تكون أكبر (اجمع قطرات) 💧")
	# the rolling dust ball (chase)
	if ball:
		_ball_v = min(_ball_v + dt * 1.5, 7.2)
		ball.position.z -= _ball_v * dt
		ball.rotation.x -= _ball_v * dt / 2.0
		rig.set_cine("chase", player.global_position + Vector3(2.2, 3.2, -5.5), player.global_position.lerp(ball.global_position, 0.25) + Vector3.UP * 0.6)
		if ball.global_position.distance_to(player.global_position) < 2.3 + Slime.BASE_R * player.size:
			player.take_hit(0.2, ball.global_position, 9.0)
			_end_chase(); _respawn("كرة الغبار لحقتك! جرب مرة ثانية 💨")
		elif ball.position.z < -94.5:
			spawn_burst(ball.global_position, Color("c9c2d6"), 30); Game.sfx("poof")
			_end_chase()
	_hint_t += dt

func _end_chase() -> void:
	if ball: ball.queue_free(); ball = null
	player.set("yaw_override", NAN)
	rig.set_cine("")

# ───────────────────────── papers ─────────────────────────
func _open_paper_ui() -> void:
	if Game.data.current == 0:
		hud.toast("الورقة مفتوحة: «تحت السرير». خلّص مهمتها أول! 🛏️"); return
	if Game.data.chapters_done >= 1:
		hud.toast("باقي الأوراق تنفتح في التحديث الجاي 📜"); return
	if Game.open_paper(0):
		Game.sfx("paper"); Game.vibrate(30)
		hud.title_card("الورقة الأولى", "تحت السرير", 3.2)
		hud.say("في الورقة: «شي يتحرك تحت السرير… ويخلي الولد يعطس» 🤧", 4.5)
		if _blocker: _blocker.queue_free(); _blocker = null
		_boy_turns(0.4)
		await get_tree().create_timer(3.4).timeout
		hud.hint("السرير هناك! ازحف تحت الستارة الوردية 🛏️", 5.0)

# ───────────────────────── events ─────────────────────────
func on_event(name: String, _src: Node) -> void:
	match name:
		"enter_bed":
			hud.title_card("تحت السرير", "الفصل الأول", 3.0)
			Game.play_music(174.6, 78.0)
		"gate_hint":
			hud.hint("الجدار مسكّر: فتحة صغيرة تحت علبة الجزمة، أو كرتون تكسره لو صرت كبير 💪", 6.0)
			player.enabled_powers["throw"] = true
			hud.say("القوة الأولى: الرمي! ترمي قطرة… بس تصغر شوي 💧", 4.0)
		"chase":
			_boy_turns(1.0)
			hud.say("الولد يتقلب! كرة غبار ضخمة طاحت… اهرب! 😱", 3.0)
			ball = Node3D.new(); add_child(ball)
			var fm := Build.mat(Color("a49cb8"), 1.0)
			Build.sphere(ball, 2.2, Vector3.ZERO, fm)
			for i in 14:
				var d := Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)).normalized()
				Build.sphere(ball, randf_range(0.5, 0.9), d * 2.0, fm)
			ball.position = Vector3(0, Ch1Zones.BEAM_Y + 2.2, -66.0)
			_ball_v = 3.0
			player.set("yaw_override", 0.0)
		"boss_intro":
			_start_boss()

func _boy_turns(strength: float) -> void:
	Game.sfx("rumble"); Game.vibrate(int(150 * strength))
	rig.shake(0.6 * strength)
	for i in 4:
		spawn_burst(player.global_position + Vector3(randf_range(-6, 6), 7, randf_range(-6, 6)), Color("c9c2d6"), 10)
	var hand := get_node_or_null("room/Details/Hand") as Node3D
	if zones.has("room"):
		hand = zones.room.get_node_or_null("Details/Hand")
	if hand:
		var tw := create_tween(); tw.tween_property(hand, "rotation:x", 0.35, 0.8).set_trans(Tween.TRANS_SINE)
		tw.tween_property(hand, "rotation:x", 0.0, 1.4).set_trans(Tween.TRANS_SINE)

func _start_boss() -> void:
	if not is_instance_valid(boss): return
	mode = "cutscene"; player.mode = "locked"
	Game.stop_music()
	rig.set_cine("fixed", boss.global_position + Vector3(0, 7.5, 7.5), boss.global_position + Vector3.UP * 2.0)
	hud.title_card("سيد الغبار", "يحكم تحت السرير من زمان…", 3.0)
	Game.sfx("roar"); rig.shake(0.8)
	await get_tree().create_timer(3.0).timeout
	mode = "play"; player.mode = "normal"
	_boss_cam = true
	hud.boss(true, "سيد الغبار", 1.0)
	hud.hint("لما يضرب بمخلبه يعلق… وقتها ارمِ على عيونه 👀", 6.0)
	Game.play_music(146.8, 112.0)
	boss.start_fight()

func boss_phase(p: int) -> void:
	_boy_turns(0.8)
	match p:
		2: hud.say("طار فوق الكومة! انتبه للشفط… وارمِ في فمه 😮", 4.0)
		3: hud.say("انطفى النور! 🌑 المكنسة اللعبة هناك… استدرجه لفوهتها واضغط زرها", 5.0)

func lights(on: bool) -> void:
	_lights_on = on
	var e := env.environment
	var tw := create_tween().set_parallel(true)
	tw.tween_property(e, "ambient_light_energy", 0.55 if on else 0.08, 1.0)
	tw.tween_property(sun, "light_energy", 0.9 if on else 0.0, 1.0)
	for z in zones.values():
		for l in z.get_node("Lights").get_children():
			tw.tween_property(l, "light_energy", l.get_meta("e0", l.light_energy) if on else 0.05, 1.0)
			if not l.has_meta("e0"): l.set_meta("e0", l.light_energy)
	Game.sfx("switch", 0.5)

func spawn_minion(kind: String, at: Vector3) -> void:
	if get_tree().get_nodes_in_group("enemy").size() >= 4: return
	var e: Enemy = DustMite.new() if kind == "mite" else HairSpider.new()
	e.position = at + Vector3.UP * 0.3
	add_child(e)
	spawn_burst(at + Vector3.UP, Color("c9c2d6"), 12)

func enemy_died(_e: Node) -> void: pass

func _on_boss_defeated() -> void:
	_boss_cam = false
	hud.boss(false)
	lights(true)
	mode = "cutscene"; player.mode = "locked"
	rig.set_cine("fixed", player.global_position + Vector3(0, 2.0, 4.5), player.global_position + Vector3.UP * 0.5)
	player.set_expression("joy", 6.0)
	hud.title_card("انتصار! 🎉", "سيد الغبار صار غبار ملوّن", 3.5)
	Game.play_music(196.0, 96.0)
	await get_tree().create_timer(3.6).timeout
	hud.say("الولد ما عاد يعطس… والورقة رجعت للكيس 📜✨", 4.0)
	Game.finish_chapter(0)
	await get_tree().create_timer(3.0).timeout
	hud.fade_to(1.0, 0.8)
	await get_tree().create_timer(0.9).timeout
	for n in ["u2", "u3", "u4"]: _free_zone(n)
	ensure_zones("room", true)
	_begin_play(Vector3(-3, 0.5, 8))
	mode = "done"; player.mode = "normal"; mode = "play"
	hud.fade_to(0.0, 0.8)
	hud.title_card("نهاية الفصل الأول", "الأوراق %d/%d · الورقة الثانية «الدرج» جاية في التحديث القادم" % [_secret_count(), SECRET_TOTAL], 5.0)
	chapter_finished.emit()

# ───────────────────────── side view, falls, death ─────────────────────────
func side_view(on: bool, normal: Vector3, at: Vector3) -> void:
	if on:
		player.plane_lock = normal.normalized(); player.plane_origin = at
		rig.side_n = normal.normalized(); rig.set_cine("side")
		hud.hint("التصق بالجدار (اتجه له وأنت بالهوا)، واقفز من جدار لجدار ⬆️", 5.0)
	else:
		player.plane_lock = Vector3.ZERO
		if rig.cine == "side": rig.set_cine("")

func fell(p: Slime) -> void:
	p.set_size(max(Slime.MIN_SIZE + 0.05, p.size - 0.1), true)
	_respawn("طحت في بحر الغبار! 🌫️")

func _on_died() -> void:
	_respawn("صغرت لين ما عاد فيك… رجعت لآخر نقطة 💧")
	player.set_size(1.0, true)

func _respawn(msg: String) -> void:
	if ball: _end_chase()
	player.external_force = Vector3.ZERO
	player.mode = "normal"; player.velocity = Vector3.ZERO
	player.global_position = player.checkpoint_pos
	if player.plane_lock != Vector3.ZERO: side_view(false, Vector3.ZERO, Vector3.ZERO)
	rig.snap()
	hud.toast(msg, 2.4)
	Game.sfx("squish")

func restart_checkpoint() -> void:
	_respawn("رجعت لنقطة التفتيش ↺")

func secrets_changed() -> void:
	hud.set_secrets(_secret_count(), SECRET_TOTAL)

func _secret_count() -> int:
	var n := 0
	for s in Game.data.secrets:
		if str(s).begins_with("c1_"): n += 1
	return n
