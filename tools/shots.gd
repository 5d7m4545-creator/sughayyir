extends Node
## Visual check: drives the real game through every important area and saves screenshots + perf numbers.
## Run (needs a display, e.g. xvfb-run): godot --path . --resolution 1560x720 res://tools/shots.tscn -- --out=/tmp/shots

var out := "user://shots"
var main: Node
var log := []

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
	DirAccess.make_dir_recursive_absolute(out)
	main = load("res://scenes/main.tscn").instantiate(); add_child(main)
	await _wait(2.0); await shot("01_title")
	main._start_new()
	await _wait(1.3); await shot("02_intro_bag")
	await _wait(2.4); await shot("03_intro_emerge")
	await _wait(1.8); await shot("04_intro_look")
	await _wait(3.5); await shot("05_hub")
	var w: Chapter1 = main.world
	w._open_paper_ui()
	await _wait(1.0); await shot("06_paper_opened")
	await _go(w, "u1", Vector3(2, 0.5, -31), 0.0); await shot("07_u1_gate")
	await _go(w, "u1", Vector3(-12, 0.4, -36.5), 0.0); w.player.set_size(0.6, true); await _wait(0.6); await shot("08_u1_small_gap")
	await _go(w, "u2", Vector3(0, 1.9, -48), 0.3); await shot("09_u2_dust_sea")
	await _go(w, "u2", Vector3(3.5, 2.0, -61.5), -0.6); await shot("10_u2_catapult")
	await _go(w, "u3", Vector3(0, 5.2, -69), 0.0); w.side_view(true, Vector3.RIGHT, Vector3(0, 5, -69)); await _wait(1.2); await shot("11_u3_side_climb")
	w.side_view(false, Vector3.RIGHT, Vector3.ZERO)
	await _go(w, "u3", Vector3(0, 9.6, -72), 0.0); w.on_event("chase", null); await _wait(1.6); await shot("12_chase")
	w._end_chase()
	await _go(w, "u4", Ch1Zones.ARENA + Vector3(0, 0.5, 8), 0.0)
	w.on_event("boss_intro", null); await _wait(1.5); await shot("13_boss_intro")
	await _wait(3.0); await shot("14_boss_phase1")
	if is_instance_valid(w.boss):
		w.boss._to_phase(2); await _wait(3.2); await shot("15_boss_phase2")
		w.boss._to_phase(3); await _wait(3.0); await shot("16_boss_phase3_dark")
	main._pause(); await _wait(0.4); await shot("17_pause")
	main.menus.show_settings(main.menus.show_pause); await _wait(0.4); await shot("18_settings")
	var f := FileAccess.open(out.path_join("perf.json"), FileAccess.WRITE); f.store_string(JSON.stringify(log, " "))
	print("SHOTS_DONE ", out)
	get_tree().quit(0)

func _go(w: Chapter1, zone: String, pos: Vector3, yaw: float) -> void:
	w.ensure_zones(zone, true)
	w.mode = "play"; w.player.mode = "normal"
	w.player.global_position = pos; w.player.velocity = Vector3.ZERO
	w.rig.set_cine(""); w.rig.yaw = yaw; w.rig.pitch = -0.32; w.rig.snap()
	await _wait(1.0)

func _wait(t: float) -> void:
	await get_tree().create_timer(t, true, false, true).timeout

func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png(out.path_join(name + ".png"))
	var row := {"shot": name, "fps": snappedf(Game.fps, 0.1), "draw_calls": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
		"objects": Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME), "prims": Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
		"render_scale": Game.render_scale}
	log.append(row); print("SHOT ", JSON.stringify(row))
