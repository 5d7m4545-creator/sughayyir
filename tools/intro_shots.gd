extends Node
## Landscape shots of the intro inside the trash bin, driven by scripted input (no touch needed).
## Run: xvfb-run -s "-screen 0 1560x720x24" godot --path . --resolution 1560x720 res://tools/intro_shots.tscn -- --out=DIR
var out := "user://intro_shots"
var main: Node

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
	DirAccess.make_dir_recursive_absolute(out)
	main = load("res://scenes/main.tscn").instantiate(); add_child(main)
	await _wait(4.0)
	Game.wipe_progress(); main.menus.clear()
	var w: Hub = main.world
	w.player.scripted = true
	w.play_intro()
	await _wait(1.6); await shot("i1_bin_first_shot")
	while w.player.global_position.y < w.emerge_point().y - 0.05: await _wait(0.1)
	await _wait(0.3); await shot("i2_emerged")
	await _wait(2.5); await shot("i3_residents")
	while w.mode != "intro_climb": await _wait(0.3)
	await _wait(0.8); await shot("i4_free_watch_cam")
	# walk to the south wall of the bin, jump and push into it (camera yaw 0: +z = forward input)
	w.player.cam_yaw = 0.0; w.player.yaw_override = 0.0
	w.player.s_move = Vector2(0, 1)
	var t0 := Time.get_ticks_msec()
	var shot_climb := false
	while w.player.mode != "locked" and Time.get_ticks_msec() - t0 < 40000:
		w.player.s_jump = not w.player.s_jump if w.player.is_on_floor() else false
		await _wait(0.2)
		if not shot_climb and w.player.mode == "climb":
			shot_climb = true; await shot("i5_climbing_bin")
		printerr("CLIMB t=%.1f pos=%s mode=%s" % [(Time.get_ticks_msec() - t0) / 1000.0, w.player.global_position.snapped(Vector3.ONE * 0.01), w.player.mode])
	w.player.s_jump = false
	w.player.s_move = Vector2.ZERO; w.player.yaw_override = NAN
	await _wait(2.2); await shot("i6_room_reveal")
	while w.mode != "play" and Time.get_ticks_msec() - t0 < 80000: await _wait(0.3)
	await _wait(2.5); await shot("i7_landed_outside")
	printerr("FINAL pos=%s mode=%s hub=%s intro_seen=%s" % [w.player.global_position, w.player.mode, w.mode, Game.data.intro_seen])
	print("SHOTS_DONE ", out)
	get_tree().quit(0)

func _wait(t: float) -> void:
	await get_tree().create_timer(t, true, false, true).timeout

func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))
	printerr("SHOT ", name)
