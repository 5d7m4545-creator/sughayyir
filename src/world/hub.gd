class_name Hub
extends Node3D
## The hub: Majid's room with the paper hero. Title screen = live shot of the trash bag; the intro starts
## inside the bag (addendum 1 ١.٦ ب/ج); play = free roam of the room with the bed tasks.

signal paused

const BAG_FRONT := Vector3(86.0, 0.02, 18.0)
const INSIDE_BAG := Vector3(92.5, 0.6, 8.5)

var room: RoomWorld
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
	player.hearts_changed.connect(hud.set_hearts)
	player.died.connect(func(): hud.toast("انكرمشت! ترجع من آخر ورقة لاصقة"))
	rig.target = player
	for id in Game.data.get("gear", {}): player.give_gear(id)
	room.golden_paper_taken.connect(func(): hud.set_secrets(Game.data.secrets.size(), 1))

# ───────────────────────── title: the live trash-bag scene ─────────────────────────
func setup_title() -> void:
	mode = "title"; hud.visible = false
	player.mode = "locked"; player.global_position = BAG_FRONT + Vector3(1.5, 0, 0.5); player.face = Vector3(-0.3, 0, 1).normalized()
	rig.set_cine("fixed", Vector3(90.0, 2.4, 24.0), Vector3(97.0, 4.0, 10.0))
	rig._blend = 1.0
	rig.snap()

# ───────────────────────── intro: inside the bag ─────────────────────────
func play_intro() -> void:
	mode = "intro"; hud.visible = true; hud.touch.visible = false
	hud.fade_to(1.0, 0.01)
	player.mode = "locked"
	player.global_position = INSIDE_BAG; player.visible = false
	# 1) darkness, rustling, voices only
	Game.sfx("paper", 0.7)
	dlg.play("bag_dark")
	await get_tree().create_timer(dlg.duration("bag_dark") + 0.3).timeout
	# 2) one eye opens (half picture), then the second (double vision wobble, then steady)
	player.visible = true
	rig.set_cine("fixed", INSIDE_BAG + Vector3(0.2, 1.0, 2.6), INSIDE_BAG + Vector3(0, 0.6, 0)); rig._blend = 1.0; rig.snap()
	hud.eye_open(1)
	await get_tree().create_timer(1.2).timeout
	hud.eye_open(2)
	rig.shake(0.5)
	dlg.play("bag_eyes")
	await get_tree().create_timer(dlg.duration("bag_eyes") + 0.2).timeout
	# 3) learn to walk: stands up, falls, stands up
	player.mode = "normal"; hud.touch.visible = true
	rig.set_cine("")
	hud.hint("حرّك صُغير بالعصا اليسار")
	dlg.play("bag_name")
	await get_tree().create_timer(dlg.duration("bag_name") + 0.2).timeout
	hud.hint("ادفع نحو جدار الكيس عشان تتسلّق")
	dlg.play("bag_climb")
	mode = "play"
	Game.data.intro_seen = true; Game.save_game()

# ───────────────────────── play ─────────────────────────
func resume_from_save() -> void:
	mode = "play"; hud.visible = true; hud.touch.visible = true
	player.mode = "normal"; player.visible = true
	player.global_position = BAG_FRONT; player.checkpoint_pos = BAG_FRONT
	rig.set_cine(""); rig.yaw = 0.6; rig.pitch = -0.3; rig.snap()
	hud.fade_to(0.0, 0.5)
	hud.set_hearts(player.hp_q, player.hearts * 4)

func restart_checkpoint() -> void:
	player.global_position = player.checkpoint_pos; player.velocity = Vector3.ZERO

func _process(_dt: float) -> void:
	if mode == "play" and player.global_position.y < -20.0:
		restart_checkpoint()
