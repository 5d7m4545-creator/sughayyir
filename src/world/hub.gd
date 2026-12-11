class_name Hub
extends Node3D
## The hub: Majid's room with the paper hero. Title screen = live shot of the trash bag; the intro starts
## inside the bag (addendum 1 ١.٦ ب/ج); play = free roam of the room with the bed tasks.

signal paused

const BAG_FRONT := Vector3(87.0, 0.02, 21.0)
const INSIDE_BAG := Vector3(92.5, 0.6, 8.5)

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
	player.global_position = BAG_FRONT
	content = HubContent.new(); add_child(content); content.setup(room, player)
	under_bed = UnderBed.new(); add_child(under_bed); under_bed.setup(self)
	player.hearts_changed.connect(hud.set_hearts)
	content.buttons_changed.connect(hud.set_buttons); hud.set_buttons(int(Game.data.get("buttons", 0)))
	player.died.connect(func(): hud.toast("انكرمشت! ترجع من آخر ورقة لاصقة"))
	rig.target = player
	for id in Game.data.get("gear", {}): player.give_gear(id)
	player.gear_gained.connect(func(_id): hud.touch.sync_gear(player.gear)); hud.touch.sync_gear(player.gear)
	room.golden_paper_taken.connect(func(): hud.set_secrets(Game.data.secrets.size(), 1))

# ───────────────────────── title: the live trash-bag scene ─────────────────────────
func setup_title() -> void:
	mode = "title"; hud.visible = false
	player.mode = "locked"; player.global_position = Vector3(88.0, 0.02, 20.5); player.face = Vector3(0.2, 0, 1).normalized()
	rig.set_cine("fixed", Vector3(87.0, 3.2, 28.5), Vector3(95.0, 4.2, 12.0))
	rig._blend = 1.0
	rig.snap()

# ───────────────────────── intro: inside the bag ─────────────────────────
func play_intro() -> void:
	mode = "intro"; hud.visible = true; hud.touch.visible = false
	hud.fade_to(1.0, 0.01)
	player.mode = "locked"
	player.global_position = INSIDE_BAG; player.visible = false
	content.place_for_intro(INSIDE_BAG)
	# 1) darkness, rustling, voices only
	Game.sfx("paper", 0.7)
	dlg.play("bag_dark")
	await get_tree().create_timer(dlg.duration("bag_dark") + 0.3).timeout
	# 2) one eye opens (half picture), then the second (double vision wobble, then steady)
	# (his own view: the camera is his new button-eyes, looking up at the two residents)
	rig.set_cine("fixed", INSIDE_BAG + Vector3(0, 0.55, 0.2), INSIDE_BAG + Vector3(0, 2.4, -2.2)); rig._blend = 1.0; rig.snap()
	hud.eye_open(1)
	await get_tree().create_timer(1.2).timeout
	hud.eye_open(2)
	rig.shake(0.5)
	dlg.play("bag_eyes")
	await get_tree().create_timer(dlg.duration("bag_eyes") + 0.2).timeout
	# 3) learn to walk: stands up, falls, stands up (now we see him: buttons for eyes, pipe-cleaner limbs)
	player.visible = true; hud.eye_open(0)
	player.mode = "normal"; hud.touch.visible = true
	rig.set_cine(""); rig.yaw = PI; rig.pitch = -0.25; rig.snap()
	hud.hint("حرّك صُغير بالعصا اليسار")
	dlg.play("bag_name")
	await get_tree().create_timer(dlg.duration("bag_name") + 0.2).timeout
	hud.hint("ادفع نحو جدار الكيس عشان تتسلّق")
	dlg.play("bag_climb")
	mode = "intro_climb"
	# 4) the reveal: when he reaches the rim, the camera rises behind him over Majid's giant room
	while player.global_position.y < 11.0 and _inside_bag(player.global_position):
		await get_tree().process_frame
	content.place_home()
	player.mode = "locked"; hud.touch.visible = false
	# he pulls himself up onto the rim (the neck of the bag curves inward) and peeks over: the reveal
	var c := Vector3(92.5, 0, 8.5)
	var out := player.global_position - c; out.y = 0
	out = out.normalized() if out.length() > 0.1 else Vector3.BACK
	player.face = out
	var rim := c + out * 3.4 + Vector3.UP * 15.4
	var tw := create_tween()
	tw.tween_property(player, "global_position", rim, 0.5).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	Game.sfx("paper", 1.2)
	await tw.finished
	await _room_reveal()
	# hop down and float to the floor in front of the bag (paper falls softly: no fall damage)
	var land := Vector3(87.5, 15.4, 15.8)
	player.face = (land - rim).normalized()
	var tw2 := create_tween()
	tw2.tween_property(player, "global_position", land, 0.6).set_trans(Tween.TRANS_SINE)
	await tw2.finished
	player.mode = "normal"; player.velocity = Vector3.ZERO
	hud.touch.visible = true
	mode = "play"
	Game.data.intro_seen = true; Game.save_game()

func _inside_bag(p: Vector3) -> bool:
	return p.x > 88.0 and p.x < 97.0 and p.z > 4.0 and p.z < 13.0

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
	var cp := BAG_FRONT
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
