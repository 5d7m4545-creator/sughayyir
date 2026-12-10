extends Node
## Landscape shots of chapter 1 under the bed (paper hero vs the Dust Lord). Scripted, no input needed.
## Run: xvfb-run -s "-screen 0 1560x720x24" godot --path . --resolution 1560x720 res://tools/ch1_shots.tscn -- --out=DIR
var out := "user://ch1_shots"
var main: Node

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
	DirAccess.make_dir_recursive_absolute(out)
	Game.wipe_progress(); Game.data.intro_seen = true
	main = load("res://scenes/main.tscn").instantiate(); add_child(main)
	await _wait(2.0)
	main.menus.clear()
	var w: Hub = main.world
	w.resume_from_save()
	var h: PaperHero = w.player
	h.invuln = 9999.0
	var ub: UnderBed = w.under_bed
	await _cam(w, Vector3(29.5, 0.02, 30.0), PI / 2, -0.12); await shot("c1_underbed_entrance")
	await _cam(w, Vector3(21.0, 0.02, 33.0), PI, -0.3); await shot("c1_shoebox_pencil")
	h.global_position = RoomWorld.v3(ub.L.pencil) + Vector3(0, 0.05, 0); await _wait(1.5)
	await shot("c1_pencil_found")
	h.global_position = RoomWorld.v3(ub.L.arena.trigger) + Vector3(2.0, -0.95, 1.5)
	await _wait(1.6); await shot("c1_boss_intro")
	while ub.mode != "boss": await _wait(0.2)
	var b := ub.boss
	await _wait(1.8); await shot("c1_phase1_slam_ring")
	b.set_s("stuck"); await _wait(1.0); await shot("c1_phase1_stuck_eyes")
	b.hits = 3; b.set_s("hurt"); await _wait(1.4)
	await _wait(2.0); b.set_s("spit"); await _wait(1.2); await shot("c1_phase2_spit")
	b.hits = 3; b.set_s("choke"); await _wait(1.8)
	await _wait(3.0); await shot("c1_phase3_dark")
	b.global_position = Vector3(b.light_pools[1].x, 0, b.light_pools[1].z); await _wait(0.8); await shot("c1_phase3_stunned_in_light")
	b.hits = 2; b.set_s("stunned"); b.on_melee(h, 1.0, b.aim_point())
	await _wait(2.6); await shot("c1_defeat_ghubbour")
	while ub.mode == "done" and h.mode == "locked": await _wait(0.3)
	await _wait(0.5)
	await _cam(w, h.global_position, 0.6, -0.2); await shot("c1_shield_gift")
	w.player.global_position = Vector3(90.0, 0.02, 25.0); await _cam(w, Vector3(90.0, 0.02, 25.5), 0.0, -0.15); await shot("c1_ghubbour_hub")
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
	printerr("SHOT ", name)
