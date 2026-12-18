extends Node
## Landscape shots of the stationery touch controls, the layout editor and the title.
## Run: xvfb-run -s "-screen 0 1560x720x24" godot --path . --resolution 1560x720 res://tools/ui_shots.tscn -- --out=DIR
var out := "user://ui_shots"
var main: Node

func _ready() -> void:
	var crashed := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
		if a == "--crashed": crashed = true   # only the title with the "closed unexpectedly" note
	DirAccess.make_dir_recursive_absolute(out)
	Game.settings["layout"] = {}
	Game.last_run_crashed = crashed
	main = load("res://scenes/main.tscn").instantiate(); add_child(main)
	await _wait(2.5); await shot("u1_title_crashed" if crashed else "u1_title")
	if crashed:
		Game.last_run_crashed = false; print("SHOTS_DONE"); get_tree().quit(); return
	if "--chars" in OS.get_cmdline_user_args():   # only the characters screen (card text must stay inside the cards)
		await _wait(5.0); main.menus.show_characters(); await _wait(1.0); await shot("u0_characters")
		print("SHOTS_DONE"); get_tree().quit(); return
	main.menus.clear()
	var w: Hub = main.world
	w.resume_from_save()
	_place(w, Vector3(87.5, 0.05, 25), 0.1)
	await _wait(1.5); await shot("u2_play_no_gear")
	w.player.give_gear("shield"); w.player.give_gear("ball")
	var t: TouchPad = w.hud.touch
	t._joy_id = 7; t._joy_origin = Vector2(230, 560); t._joy_pos = Vector2(290, 520)
	t._press("jump", true)
	await _wait(0.05); await shot("u3_play_all_gear_pressed")
	t._press("jump", false); t._joy_id = -1
	t.set_button("interact", true)
	await _wait(0.4); await shot("u4_interact_shown")
	main.menus.show_layout_editor(func(): main.menus.clear())
	await _wait(0.5); await shot("u5_layout_editor")
	var pad: TouchPad = null
	for c in main.menus.panel.get_children(): if c is TouchPad: pad = c
	pad._place("jump", Vector2(1300, 420)); pad._place("attack", Vector2(1150, 600))
	await _wait(0.3); await shot("u6_layout_moved")
	pad.finish_edit(); main.menus.clear()
	await _wait(0.5); await shot("u7_play_custom_layout")
	print("SHOTS_DONE ", out)
	Game.set_setting("layout", {})   # leave the saved layout as it was
	get_tree().quit(0)

func _place(w: Hub, pos: Vector3, yaw: float) -> void:
	w.player.mode = "normal"; w.player.global_position = pos; w.player.velocity = Vector3.ZERO
	w.rig.set_cine(""); w.rig._blend = 0.0; w.rig.yaw = yaw; w.rig.pitch = -0.18; w.rig.snap()

func _wait(t: float) -> void:
	await get_tree().create_timer(t, true, false, true).timeout

func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))
	print("SHOT ", name)
