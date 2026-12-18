class_name UnderBed
extends Node3D
## Chapter 1 «تحت السرير» in the real space under Majid's bed (addendum 2 م٢-٣ ١, addendum 1 م١-٤ ١ / م١-٦):
## the lost things with Lazzouq's lines, dust mites, Majid's old pencil on the shoebox (Lazzouq's line), and the
## Dust Lord in the north end. Beating him: he shrinks into «غبّور», gives the red bottle-cap shield, chapter done.
## Also the "chapter" for the boss (lights, phase lines, minions) and the "fx" provider (dust bursts/streams).

const LAYOUT_PATH := "res://data/underbed_layout.json"

signal chapter_done

var hub: Node                      # Hub (player, rig, hud, dlg, room, content)
var L: Dictionary
var boss: DustLordPaper
var pencil: Area3D
var pools: Array[Vector3] = []
var pool_lights: Array[OmniLight3D] = []
var mode := "explore"              # explore / boss_intro / boss / done
var _fx: Array[CPUParticles3D] = []
var _fx_i := 0
var _mite_n := 0
var _saved_light := {}

func setup(h: Node) -> void:
	hub = h
	add_to_group("chapter"); add_to_group("fx")
	L = RoomWorld._json(LAYOUT_PATH)
	_make_fx()
	for p in L.get("props", []): _prop(p)
	var done: bool = int(Game.data.get("chapters_done", 0)) >= 1
	if not done:
		for m in L.get("mites", []): spawn_minion("mite", RoomWorld.v3(m))
	if not Game.data.get("gear", {}).get("pencil", false): _make_pencil(RoomWorld.v3(L.pencil))
	_make_checkpoint(RoomWorld.v3(L.checkpoint))
	for p in L.get("light_pools", []): _make_pool(RoomWorld.v3(p))
	var ar: Dictionary = L.arena
	if not done:
		boss = DustLordPaper.new(); add_child(boss)
		boss.global_position = RoomWorld.v3(L.boss_start)
		boss.rotation.y = PI * 0.25
		boss.setup(RoomWorld.v3(ar.center), self, pools)
		boss.arena_r = float(ar.radius)
		boss.defeated.connect(_on_boss_defeated)
		var a := Area3D.new(); a.collision_layer = 0; a.collision_mask = Build.L_PLAYER
		var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = float(ar.trigger_r); cs.shape = sh; a.add_child(cs)
		a.position = RoomWorld.v3(ar.trigger); add_child(a)
		a.body_entered.connect(_on_arena)
	else:
		_place_ghubbour_home()
	hub.player.died.connect(_on_hero_died)

# ───────────────────────── props ─────────────────────────
func _prop(p: Dictionary) -> void:
	# "src" = a ready-made CC0 model (CREDITS.md), scaled so its longest side is "fit" units
	var path: String = p.get("src", "res://assets/sughayyir/%s.glb" % p.get("model", ""))
	var n: Node3D = (load(path) as PackedScene).instantiate()
	n.position = RoomWorld.v3(p.pos); n.rotation.y = deg_to_rad(float(p.get("yaw", 0.0)))
	add_child(n)
	if p.has("fit"):
		var a := _aabb(n); var long := maxf(a.size.x, a.size.z)
		if long > 0.001: n.scale = Vector3.ONE * float(p.fit) / long
	hub.room._rim(n)
	if p.get("solid", true): hub.room._trimesh(n)
	if p.has("line"):
		var aabb := _aabb(n)
		hub.room._talk_area(n.position + Vector3.UP, maxf(aabb.size.x, aabb.size.z) * 0.5 + 1.4, p.line, true)

func _aabb(n: Node3D) -> AABB:
	var out := AABB(); var first := true
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = mi.get_aabb()
		b = (mi.global_transform if mi.is_inside_tree() else mi.transform) * b
		if first: out = b; first = false
		else: out = out.merge(b)
	return out

func _make_pencil(pos: Vector3) -> void:
	pencil = Area3D.new(); pencil.collision_layer = 0; pencil.collision_mask = Build.L_PLAYER
	var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = 1.0; cs.shape = sh; pencil.add_child(cs)
	pencil.position = pos; add_child(pencil)
	var vis: Node3D = (load("res://assets/sughayyir/gear_pencil.glb") as PackedScene).instantiate()
	vis.rotation.z = PI / 2; vis.position.y = 0.35; pencil.add_child(vis); hub.room._rim(vis)
	pencil.set_meta("vis", vis)
	var glow := OmniLight3D.new(); glow.light_color = Color("ffe08a"); glow.light_energy = 1.2; glow.omni_range = 3.0; glow.position.y = 0.8
	pencil.add_child(glow)
	pencil.body_entered.connect(func(b):
		if not (b is PaperHero): return
		var g: Dictionary = Game.data.get("gear", {}); g["pencil"] = true; Game.data["gear"] = g; Game.save_game()
		b.give_gear("pencil"); b.set_expression("joy", 2.0)
		Game.sfx("win", 1.2); Game.vibrate(40)
		hub.dlg.play("ch1_pencil_found")
		hub.hud.hint("اضرب بالقلم: زر الهجوم ✏️ (ثلاث ضربات ورا بعض = ضربة قوية)", 6.0)
		pencil.queue_free(); pencil = null)

func _make_checkpoint(pos: Vector3) -> void:
	var n: Node3D = (load("res://assets/sughayyir/pickup_sticky_note.glb") as PackedScene).instantiate()
	n.position = pos; n.rotation.y = 0.3; add_child(n); hub.room._rim(n)
	var a := Area3D.new(); a.collision_layer = 0; a.collision_mask = Build.L_PLAYER
	var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = 1.2; cs.shape = sh; a.add_child(cs)
	a.position = pos; add_child(a)
	a.body_entered.connect(func(b):
		if not (b is Player) or b.checkpoint_pos.distance_to(pos) < 0.2: return
		b.checkpoint_pos = pos + Vector3.UP * 0.05
		Game.data["hub_checkpoint"] = [pos.x, pos.y + 0.05, pos.z]; Game.save_game()
		Game.sfx("paper", 1.2); hub.dlg.play("checkpoint"))

func _make_pool(p: Vector3) -> void:
	pools.append(p)
	var l := OmniLight3D.new(); l.light_color = Color("ffb04a"); l.light_energy = 1.6; l.omni_range = 4.0; l.omni_attenuation = 1.3
	l.position = p + Vector3.UP * 1.6; add_child(l); pool_lights.append(l)
	# a soft glowing patch on the floor (effect, not a model) so the player can read where the light is
	var d := MeshInstance3D.new(); var qm := QuadMesh.new(); qm.size = Vector2(4.6, 4.6); qm.orientation = PlaneMesh.FACE_Y
	var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var r := Vector2(x - 31.5, y - 31.5).length() / 32.0
			img.set_pixel(x, y, Color(1.0, 0.72, 0.32, clampf(1.0 - r, 0.0, 1.0) ** 2 * 0.45))
	m.albedo_texture = ImageTexture.create_from_image(img)
	d.mesh = qm; d.material_override = m; d.position = p + Vector3.UP * 0.03; d.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(d)

# ───────────────────────── fx (group "fx") ─────────────────────────
func _make_fx() -> void:
	var sm := SphereMesh.new(); sm.radius = 0.07; sm.height = 0.14; sm.radial_segments = 6; sm.rings = 3
	var m := StandardMaterial3D.new(); m.vertex_color_use_as_albedo = true; m.emission_enabled = true; m.emission_energy_multiplier = 0.6
	sm.material = m
	for i in 10:
		var p := CPUParticles3D.new(); p.one_shot = true; p.emitting = false; p.amount = 24; p.lifetime = 0.8; p.explosiveness = 0.95
		p.mesh = sm; p.direction = Vector3.UP; p.spread = 180; p.initial_velocity_min = 2.0; p.initial_velocity_max = 5.0
		p.gravity = Vector3(0, -9, 0); p.scale_amount_min = 0.6; p.scale_amount_max = 1.6
		var c := Curve.new(); c.add_point(Vector2(0, 1)); c.add_point(Vector2(1, 0)); p.scale_amount_curve = c
		add_child(p); _fx.append(p)

func spawn_burst(pos: Vector3, col: Color, n := 16) -> void:
	var p := _fx[_fx_i]; _fx_i = (_fx_i + 1) % _fx.size()
	p.global_position = pos; p.color = col; p.amount = clampi(n, 4, 32)
	p.direction = Vector3.UP; p.spread = 180; p.gravity = Vector3(0, -9, 0)
	p.restart(); p.emitting = true

func spawn_stream(from: Vector3, to: Vector3) -> void:
	var p := _fx[_fx_i]; _fx_i = (_fx_i + 1) % _fx.size()
	p.global_position = from; p.color = Color("c9c2d6"); p.amount = 4
	p.direction = (to - from).normalized(); p.spread = 8; p.gravity = Vector3.ZERO
	p.restart(); p.emitting = true

# ───────────────────────── chapter API for the boss / enemies ─────────────────────────
func spawn_minion(_kind: String, at: Vector3) -> void:
	if get_tree().get_nodes_in_group("enemy").filter(func(e): return e is Enemy).size() >= 4: return
	var e := DustMite.new(); e.position = at + Vector3.UP * 0.3
	add_child(e); e.drops = 0
	_mite_n += 1
	spawn_burst(at + Vector3.UP, Color("c9c2d6"), 12)

func enemy_died(e: Node) -> void:
	# a beaten mite leaves a lost button behind
	if e is DustMite and hub.content:
		hub.content.spawn_pickup("pickup_button_1", Vector3(e.global_position.x, 0.0, e.global_position.z), "")

func lights(on: bool) -> void:
	var tw := create_tween().set_parallel(true)
	var e: Environment = hub.env.environment
	if not _saved_light.has("ambient"): _saved_light["ambient"] = e.ambient_light_energy
	tw.tween_property(e, "ambient_light_energy", _saved_light.ambient if on else 0.06, 1.0)
	for l in hub.room.find_children("*", "Light3D", true, false):
		if not _saved_light.has(l): _saved_light[l] = l.light_energy
		tw.tween_property(l, "light_energy", _saved_light[l] if on else 0.0, 1.0)
	for l in pool_lights: tw.tween_property(l, "light_energy", 1.6 if on else 3.2, 1.0)
	Game.sfx("switch", 0.5)

func boss_phase(p: int) -> void:
	match p:
		2:
			hub.dlg.play("boss_phase2")
			hub.hud.hint("اضرب كرة الغبار وهي جاية عليك ترجع لفمه… أو اضرب فمه وهو يشفط", 6.0)
		3:
			hub.dlg.play("boss_phase3")
			hub.hud.hint("في الظلام ما تأثر فيه الضربات… استدرجه لبقعة الضوء 🟠", 6.0)

# ───────────────────────── boss fight ─────────────────────────
func _on_arena(b: Node) -> void:
	if not (b is PaperHero) or mode != "explore" or boss == null: return
	if not b.gear.get("pencil", false):
		hub.dlg.play("ch1_need_pencil"); return
	mode = "boss_intro"
	var hero: PaperHero = b
	hero.mode = "locked"; hub.hud.touch.visible = false
	Game.stop_music()
	var bp := boss.global_position
	hub.rig.set_cine("fixed", hero.global_position + (hero.global_position - bp).normalized() * 3.0 + Vector3.UP * 2.6, bp + Vector3.UP * 3.0)
	hub.hud.title_card("سيد الغبار", "يحكم تحت السرير من زمان…", 3.0)
	Game.sfx("roar"); hub.rig.shake(0.8)
	hub.dlg.play("boss_enter")
	await get_tree().create_timer(maxf(3.2, hub.dlg.duration("boss_enter"))).timeout
	hero.mode = "normal"; hub.hud.touch.visible = true
	mode = "boss"
	hub.hud.boss(true, "سيد الغبار", 1.0)
	hub.hud.hint("لما يضرب بمخلبه يعلق… وقتها اضرب عيونه 👀", 6.0)
	Game.play_music(146.8, 112.0)
	boss.start_fight()

func _process(_dt: float) -> void:
	if mode != "boss" or not is_instance_valid(boss): return
	# frame both: camera behind the hero, looking past him at the boss (under the slats: y ≤ 5)
	var p: Vector3 = hub.player.global_position
	var bp := boss.global_position
	var away := p - bp; away.y = 0
	away = away.normalized() if away.length() > 0.1 else Vector3.BACK
	hub.rig.set_cine("chase", p + away * 3.2 + Vector3.UP * 2.6, p.lerp(bp + Vector3.UP * 3.0, 0.5) + Vector3.UP * 0.3)
	hub.hud.boss(true, "", boss.hp_frac())

func _on_hero_died() -> void:
	if mode != "boss": return
	# start the fight over: he goes back to sleep in his corner, the lights come back
	mode = "explore"
	hub.hud.boss(false); hub.rig.set_cine("")
	lights(true)
	Game.stop_music()
	var c := boss.center
	boss.queue_free()
	boss = DustLordPaper.new(); add_child(boss)
	boss.global_position = RoomWorld.v3(L.boss_start); boss.rotation.y = PI * 0.25
	boss.setup(c, self, pools); boss.arena_r = float(L.arena.radius)
	boss.defeated.connect(_on_boss_defeated)

func _on_boss_defeated() -> void:
	mode = "done"
	var hero: PaperHero = hub.player
	for e in get_tree().get_nodes_in_group("enemy"):   # his mites fall apart with him
		if e is DustMite and e.state != "dead": e.die()
	hub.hud.boss(false)
	hero.mode = "locked"; hub.hud.touch.visible = false
	lights(true)
	var bp := boss.global_position
	hub.rig.set_cine("fixed", hero.global_position + Vector3(0, 2.2, 4.0), bp.lerp(hero.global_position, 0.5) + Vector3.UP * 0.8)
	hero.set_expression("joy", 6.0)
	Game.play_music(196.0, 96.0)
	hub.dlg.play("boss_defeat")
	await get_tree().create_timer(1.2).timeout
	var g := _ghubbour(Vector3(bp.x, 0, bp.z))
	g.scale = Vector3.ONE * 0.05
	create_tween().tween_property(g, "scale", Vector3.ONE, 0.8).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	await get_tree().create_timer(maxf(2.0, hub.dlg.duration("boss_defeat") - 1.0)).timeout
	hub.dlg.play("ch1_shield_gift")
	var gear: Dictionary = Game.data.get("gear", {}); gear["shield"] = true; Game.data["gear"] = gear
	hero.give_gear("shield")
	hub.hud.title_card("نهاية الفصل الأول", "حصلت على درع غطاء القارورة 🔴", 4.0)
	Game.data["chapters_done"] = maxi(int(Game.data.get("chapters_done", 0)), 1)
	Game.save_game()
	await get_tree().create_timer(maxf(3.5, hub.dlg.duration("ch1_shield_gift"))).timeout
	hub.hud.hint("زر الدرع الحين يصد الضربات 🛡️", 5.0)
	hero.mode = "normal"; hub.hud.touch.visible = true
	hub.rig.set_cine("")
	g.queue_free()
	_place_ghubbour_home()
	chapter_done.emit()

func _ghubbour(at: Vector3) -> Node3D:
	var g: Node3D = (load("res://assets/sughayyir/npc_ghubbour.glb") as PackedScene).instantiate()
	g.position = at; add_child(g); hub.room._rim(g)
	return g

## after the chapter Ghubbour lives in the hub by the bag and collects lost buttons for you (م١-٤ ١)
func _place_ghubbour_home() -> void:
	if hub.content and hub.content.has_method("add_ghubbour"): hub.content.add_ghubbour()
