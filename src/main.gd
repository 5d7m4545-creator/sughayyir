extends Node
## Entry point: title screen over the live room, menus, pause, and handing control to the chapter.
## Command-line test hooks (used by tools/shots.gd and CI): --shot=<name> --at=<checkpoint>

var world: Hub
var menus: Menus
var _paused := false

const SPLASH := "res://assets/brand/splash.png"

func _ready() -> void:
	# the same picture as the boot splash covers the room while it is built and its first frames render,
	# then fades into the title: OS splash → boot splash → cover → title, one colour, no flash
	var cover := CanvasLayer.new(); cover.layer = 128; add_child(cover)
	var bg := ColorRect.new(); bg.color = ProjectSettings.get_setting("application/boot_splash/bg_color")
	bg.set_anchors_preset(Control.PRESET_FULL_RECT); cover.add_child(bg)
	var pic := TextureRect.new(); pic.texture = load(SPLASH); pic.set_anchors_preset(Control.PRESET_FULL_RECT)
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	bg.add_child(pic)
	world = Hub.new(); add_child(world)
	world.paused.connect(_pause)
	menus = Menus.new(); add_child(menus)
	menus.start_new.connect(_start_new)
	menus.continue_game.connect(_continue)
	menus.open_chapter.connect(_open_chapter)
	menus.resume.connect(_resume)
	menus.restart_checkpoint.connect(func(): _resume(); world.restart_checkpoint())
	menus.to_title.connect(_to_title)
	await get_tree().process_frame
	world.setup_title()
	menus.show_title()
	for i in 4: await get_tree().process_frame   # first frames (shader/pipeline warm-up) stay hidden
	var tw := create_tween(); tw.tween_property(bg, "modulate:a", 0.0, 0.45).set_trans(Tween.TRANS_SINE)
	tw.tween_callback(cover.queue_free)

func _start_new() -> void:
	Game.wipe_progress()
	menus.clear()
	# the live Hub caches gear, buttons and under-bed state in _ready(), so a new game needs a fresh world
	_rebuild_world()
	await get_tree().process_frame
	world.play_intro()

func _rebuild_world() -> void:
	_resume()
	world.queue_free()
	world = Hub.new(); add_child(world)
	world.paused.connect(_pause)

func _continue() -> void:
	menus.clear()
	world.resume_from_save()

func _open_chapter(i: int) -> void:
	menus.clear()
	if i == 0:
		if Game.data.intro_seen: world.resume_from_save()
		else: world.play_intro()

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("pause") and world.mode == "play":
		_resume() if _paused else _pause()

func _pause() -> void:
	if world.mode != "play": return
	_paused = true; get_tree().paused = true
	world.hud.touch.release_all()
	menus.show_pause()

func _resume() -> void:
	_paused = false; get_tree().paused = false
	menus.clear()

func _to_title() -> void:
	_resume()
	world.queue_free()
	world = Hub.new(); add_child(world)
	world.paused.connect(_pause)
	await get_tree().process_frame
	world.setup_title()
	menus.show_title()

func _notification(what: int) -> void:
	# pause automatically when the app goes to the background
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and world and world.mode == "play" and not _paused:
		_pause()
	# Android back button: opens the pause menu, or closes it (never quits mid-game)
	if what == NOTIFICATION_WM_GO_BACK_REQUEST and world and world.mode == "play":
		_resume() if _paused else _pause()
