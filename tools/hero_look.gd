extends Node
## Close-up of the paper hero in the room's real lighting (for look reviews of the hero's shading).
## Run: xvfb-run -s "-screen 0 1560x720x24" godot --path . --resolution 1560x720 res://tools/hero_look.tscn -- --out=DIR
var out := "user://hero_look"

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
	DirAccess.make_dir_recursive_absolute(out)
	Game.wipe_progress(); Game.data.intro_seen = true
	var hub := Hub.new(); add_child(hub)
	await get_tree().process_frame
	hub.resume_from_save()
	var p := Vector3(84.0, 0.02, 22.0)
	hub.player.global_position = p; hub.player.face = Vector3(0.3, 0, 1).normalized()
	for i in 40: await get_tree().physics_frame
	hub.rig.set_cine("fixed", p + Vector3(0.6, 1.0, 2.6), p + Vector3(0, 0.65, 0)); hub.rig._blend = 1.0; hub.rig.snap()
	await _shot("h1_close")
	hub.rig.set_cine("fixed", p + Vector3(1.5, 2.2, 5.5), p + Vector3(0, 0.6, 0)); hub.rig.snap()
	await _shot("h2_play_dist")
	hub.rig.set_cine("fixed", p + Vector3(-2.0, 1.2, -1.5), p + Vector3(0, 0.65, 0)); hub.rig.snap()
	await _shot("h3_back")
	# under the bed, next to the ready-made toy car (Kenney, CC0)
	var q := Vector3(21.5, 0.02, 30.5)
	hub.player.global_position = q
	for i in 20: await get_tree().physics_frame
	hub.rig.set_cine("fixed", q + Vector3(2.5, 2.2, 4.0), Vector3(18.5, 0.8, 28.0)); hub.rig.snap()
	await _shot("h4_toy_car")
	get_tree().quit()

func _shot(n: String) -> void:
	for i in 8: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(out.path_join(n + ".png"))
