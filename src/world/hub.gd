class_name Hub
extends Node3D
## The hub: Majid's room with the paper hero. Title screen = live shot of the trash bin beside the desk; the intro
## starts inside the bin among crumpled paper balls (addendum 1 ١.٦ ب/ج, decision 39); play = free roam of the room.

signal paused

const BIN := Vector3(92.0, 0.0, 8.0)            # bottom centre of the bin (room_layout.json trash_bin)
const BIN_FRONT := Vector3(90.5, 0.02, 16.0)     # on the floor in front of it (spawn after the intro)
var bin_info: Dictionary = RoomWorld._json("res://data/trash_bin.json")

var room: RoomWorld
var content: HubContent
var under_bed: UnderBed
var player: PaperHero
var rig: CamRig
var hud: Hud
var dlg: DialoguePlayer
var env: WorldEnvironment
var mode := "title"          # title / intro / play / cutscene
var _intro_step := 0

func _ready() -> void:
	room = RoomWorld.new(); add_child(room)
	env = room.make_environment(); add_child(env)
	rig = CamRig.new(); rig.add_to_group("cam"); add_child(rig)
	rig.cam.fov = 62.0; rig.cam.far = 400.0; rig.base_dist = 3.2
	hud = Hud.new(); add_child(hud); hud.visible = false
	hud.pause_requested.connect(func(): paused.emit())
	dlg = DialoguePlayer.new(); add_child(dlg)
	player = PaperHero.new(); player.shot_parent = self; add_child(player)
	player.global_position = BIN_FRONT
	content = HubContent.new(); add_child(content); content.setup(room, player)
	under_bed = UnderBed.new(); add_child(under_bed); under_bed.setup(self)
	player.hearts_changed.connect(hud.set_hearts)
	content.buttons_changed.connect(hud.set_buttons); hud.set_buttons(int(Game.data.get("buttons", 0)))
	player.died.connect(func(): hud.toast("انكرمشت! ترجع من آخر ورقة لاصقة"))
	rig.target = player
	for id in Game.data.get("gear", {}): player.give_gear(id)
	player.gear_gained.connect(func(_id): hud.touch.sync_gear(player.gear)); hud.touch.sync_gear(player.gear)
	room.golden_paper_taken.connect(func(): hud.set_secrets(Game.data.secrets.size(), 1))

# ───────────────────────── title: the live trash-bin scene ─────────────────────────
func setup_title() -> void:
	mode = "title"; hud.visible = false
	player.mode = "locked"; player.global_position = BIN_FRONT + Vector3(-0.5, 0, 1.5); player.face = Vector3(0.2, 0, 1).normalized()
	rig.set_cine("fixed", BIN + Vector3(-6.0, 4.6, 17.0), BIN + Vector3(0.0, 4.4, 0.0))
	rig._blend = 1.0
	rig.snap()

var _emerge := Vector3.INF

## where the hero pushes out of the pile: the highest spot of the front half of the paper pile (the side the
## camera looks from), so he ends up on top of the balls and in clear view, not in a hollow between them
func emerge_point() -> Vector3:
	if _emerge != Vector3.INF: return _emerge
	var best := BIN + RoomWorld.v3(bin_info.emerge)
	var r_max := float(bin_info.inner_r_bottom) - 0.6
	for i in 7:
		for j in 5:
			var off := Vector3(-1.2 + i * 0.4, 0, 0.1 + j * 0.4)
			if Vector2(off.x, off.z).length() > r_max: continue
			var p := BIN + off; p.y = pile_y(p.x, p.z)
			if p.y < float(bin_info.rim_y) - 1.35 and p.y > best.y: best = p
	_emerge = best
	return best

## top of the paper pile under (x, z) inside the bin (raycast on the balls' collision)
func pile_y(x: float, z: float) -> float:
	var q := PhysicsRayQueryParameters3D.create(Vector3(x, 12.0, z), Vector3(x, 0.5, z), Build.L_WORLD)
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	return hit.position.y if not hit.is_empty() else float(bin_info.pile_median_y)

# ───────────────────────── intro: out of the bin ─────────────────────────
func play_intro() -> void:
	mode = "intro"; hud.visible = true; hud.touch.visible = false
	hud.fade_to(1.0, 0.01)
	player.mode = "locked"; player.visible = true
	await get_tree().physics_frame
	var e := emerge_point()
	content.place_for_intro(self)
	# 1) first shot: the camera stands outside the bin, above its rim, looking down at the paper balls;
	#    the voices of the residents, then the new paper pushes up out of the pile
	player.face = Vector3(0, 0, 1)
	var mask := player.collision_mask; player.collision_mask = 0
	player.global_position = e - Vector3(0, 1.15, 0)
	rig.set_cine("fixed", e + Vector3(-0.5, 2.5, 2.9), e + Vector3(0.05, 0.55, -0.2)); rig._blend = 1.0; rig.snap()
	hud.fade_to(0.0, 0.8)
	Game.sfx("paper", 0.7)
	dlg.play("bag_dark")
	await get_tree().create_timer(minf(dlg.duration("bag_dark"), 4.0) + 0.2).timeout
	Game.sfx("paper", 1.1); rig.shake(0.25)
	under_bed.spawn_burst(e + Vector3(0, 0.2, 0), Color("f3efe2"), 14)
	var tw := create_tween()
	tw.tween_property(player, "global_position", e + Vector3(0, 0.25, 0), 0.55).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(player, "global_position", e, 0.2)
	await tw.finished
	player.collision_mask = mask
	await get_tree().create_timer(maxf(0.0, dlg.duration("bag_dark") - 4.0)).timeout
	# 2) he looks around (button eyes wide), then at the two residents behind him
	player.set_expression("joy", 1.2)
	dlg.play("bag_eyes")
	var tw_look := create_tween()
	tw_look.tween_property(player, "face", Vector3(0.6, 0, -0.8).normalized(), 1.2).set_delay(1.0)
	await get_tree().create_timer(dlg.duration("bag_eyes") + 0.2).timeout
	# 3) he can move: the camera keeps watching from outside the bin (it rises over the rim when needed)
	player.mode = "normal"; player.velocity = Vector3.ZERO; hud.touch.visible = true
	rig.set_cine("watch", Vector3(-0.4, 2.5, 3.0), Vector3.ZERO)
	hud.hint("حرّك صُغير بالعصا اليسار")
	dlg.play("bag_name")
	await get_tree().create_timer(dlg.duration("bag_name") + 0.2).timeout
	hud.hint("اقفز وادفع نحو جدار الحاوية عشان تتسلّق وتطلع")
	dlg.play("bag_climb")
	mode = "intro_climb"
	# 4) the reveal: when he reaches the rim, the camera rises behind him over Majid's giant room
	var rim_y := float(bin_info.rim_y)
	while player.global_position.y < rim_y - 0.55 and _inside_bin(player.global_position):
		await get_tree().process_frame
	content.place_home()
	player.mode = "locked"; hud.touch.visible = false
	var out := player.global_position - BIN; out.y = 0
	out = out.normalized() if out.length() > 0.1 else Vector3.BACK
	player.face = out
	var r_mid := (float(bin_info.inner_r_top) + float(bin_info.outer_r_top)) * 0.5
	var rim := BIN + out * r_mid + Vector3.UP * rim_y
	var tw2 := create_tween()
	tw2.tween_property(player, "global_position", rim, 0.5).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	Game.sfx("paper", 1.2)
	await tw2.finished
	await _room_reveal()
	# hop down and float to the floor beside the bin (paper falls softly: no fall damage)
	var land := BIN + out * 5.4; land.y = 0.02
	land.x = clampf(land.x, 87.2, 98.5); land.z = clampf(land.z, 1.2, 30.0)
	player.face = Vector3(land.x - rim.x, 0, land.z - rim.z).normalized()
	var tw3 := create_tween()
	tw3.tween_method(func(k: float):
		player.global_position = rim.lerp(land, k) + Vector3.UP * sin(k * PI) * 1.2, 0.0, 1.0, 0.9).set_trans(Tween.TRANS_SINE)
	await tw3.finished
	player.mode = "normal"; player.velocity = Vector3.ZERO
	hud.touch.visible = true
	mode = "play"
	Game.data.intro_seen = true; Game.save_game()

func _inside_bin(p: Vector3) -> bool:
	var d := Vector2(p.x - BIN.x, p.z - BIN.z).length()
	return d < float(bin_info.outer_r_top) + 0.2 and p.y > 0.6

func _room_reveal() -> void:
	var p := player.global_position
	var look := Vector3(45.0, 8.0, 55.0)
	var back := (p - look); back.y = 0; back = back.normalized()
	rig.set_cine("fixed", p + back * 2.5 + Vector3.UP * 1.5, p + Vector3.UP * 0.8); rig._blend = 1.0; rig.snap()
	Game.sfx("win", 0.7)
	dlg.play("room_reveal"); hud.title_card("غرفة ماجد", "", 3.5)
	var tw := create_tween()
	tw.tween_method(func(k: float):
		rig.set_cine("fixed", p + back * (2.5 + k * 7.0) + Vector3.UP * (1.0 + k * 4.5), p.lerp(look, k * 0.25) + Vector3.UP * 0.6), 0.0, 1.0, 4.0).set_trans(Tween.TRANS_SINE)
	await tw.finished
	await get_tree().create_timer(0.6).timeout
	rig.set_cine("")

# ───────────────────────── play ─────────────────────────
func resume_from_save() -> void:
	mode = "play"; hud.visible = true; hud.touch.visible = true
	player.mode = "normal"; player.visible = true
	var cp := BIN_FRONT
	var saved = Game.data.get("hub_checkpoint")
	if saved is Array and saved.size() == 3: cp = Vector3(saved[0], saved[1], saved[2])
	player.global_position = cp; player.checkpoint_pos = cp
	rig.set_cine(""); rig.yaw = 0.6; rig.pitch = -0.3; rig.snap()
	hud.fade_to(0.0, 0.5)
	hud.set_hearts(player.hp_q, player.hearts * 4)

func restart_checkpoint() -> void:
	player.global_position = player.checkpoint_pos; player.velocity = Vector3.ZERO

func _process(_dt: float) -> void:
	if mode == "play" and player.global_position.y < -20.0:
		restart_checkpoint()
