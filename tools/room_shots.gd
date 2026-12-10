extends Node
## Landscape phone screenshots of the new room/hub with the paper hero.
## Run: xvfb-run -s "-screen 0 1560x720x24" godot --path . --resolution 1560x720 res://tools/room_shots.tscn -- --out=DIR
var out := "user://room_shots"
var main: Node
var log := []

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
	DirAccess.make_dir_recursive_absolute(out)
	main = load("res://scenes/main.tscn").instantiate(); add_child(main)
	await _wait(2.5); await shot("01_title_bag")
	main.menus.clear()
	var w: Hub = main.world
	w.resume_from_save()
	await _cam(w, Vector3(87.5, 0.05, 25), 0.1, -0.18); await shot("02_hub_residents")
	await _cam(w, Vector3(40, 0.05, 40), 0.9, -0.2); await shot("03_room_wide")
	await _cam(w, Vector3(30.5, 0.05, 40), 1.4, -0.15); await shot("04_bed_side_throw")
	await _cam(w, Vector3(15.5, 0.05, 30), -1.2, -0.05); await shot("05_under_bed")
	await _cam(w, Vector3(14, 12.8, 30), 0.0, -0.45); await shot("06_on_quilt_stars")
	await _cam(w, Vector3(18, 14.8, 8.5), 0.4, -0.25); await shot("07_pillow_lazzouq")
	for i in 6: w.room._press_star(i)
	await _wait(5.0)
	await _cam(w, Vector3(15.5, 14.5, 14), 0.0, -0.2); await shot("08_constellation_solved")
	var f := FileAccess.open(out.path_join("perf.json"), FileAccess.WRITE); f.store_string(JSON.stringify(log, " "))
	print("SHOTS_DONE ", out)
	get_tree().quit(0)

func _cam(w: Hub, pos: Vector3, yaw: float, pitch: float) -> void:
	w.player.mode = "normal"; w.player.global_position = pos; w.player.velocity = Vector3.ZERO
	w.rig.set_cine(""); w.rig._blend = 0.0; w.rig.yaw = yaw; w.rig.pitch = pitch; w.rig.snap()
	await _wait(1.2)

func _wait(t: float) -> void:
	await get_tree().create_timer(t, true, false, true).timeout

func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))
	var row := {"shot": name, "fps": snappedf(Game.fps, 0.1), "draw_calls": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
		"prims": Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)}
	log.append(row); print("SHOT ", JSON.stringify(row))
