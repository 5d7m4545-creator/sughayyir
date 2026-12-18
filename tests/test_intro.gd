extends RefCounted
## The intro starts inside the trash bin beside the desk (decision 39): the camera stands outside the bin with a clear
## view of the hero, nobody intersects the bin wall, and the scripted climb ends on the floor outside in "play".

var t: Node

func _frames(n: int) -> void:
	for i in n: await t.get_tree().physics_frame

func _secs(s: float) -> void:
	await t.get_tree().create_timer(s).timeout

func _clear_view(hub: Hub, from: Vector3, to: Vector3) -> bool:
	var q := PhysicsRayQueryParameters3D.create(from, to, Build.L_WORLD)
	q.hit_back_faces = true
	return hub.get_world_3d().direct_space_state.intersect_ray(q).is_empty()

func run() -> void:
	print("intro in the trash bin:")
	Game.wipe_progress()
	var hub := Hub.new(); t.add_child(hub)
	await _frames(3)
	var info: Dictionary = hub.bin_info
	var e := hub.emerge_point()
	var de := Vector2(e.x - hub.BIN.x, e.z - hub.BIN.z).length()
	t.check(de < float(info.inner_r_bottom) and e.y > 4.0 and e.y < float(info.rim_y) - 1.0,
		"intro: the hero comes out of the paper pile inside the bin (r %.2f, y %.2f)" % [de, e.y])
	Engine.time_scale = 4.0
	hub.play_intro()
	var n := 0
	while hub.player.global_position.y < e.y - 0.05 and n < 400:
		await _frames(1); n += 1
	await _frames(4)
	var cam := hub.rig.cam.global_position
	var dc := Vector2(cam.x - hub.BIN.x, cam.z - hub.BIN.z).length()
	t.check(dc > float(info.outer_r_top) or cam.y > float(info.rim_y) + 0.3, "intro: first shot camera is outside the bin (r %.2f, y %.2f)" % [dc, cam.y])
	var hp := hub.player.global_position
	t.check(_clear_view(hub, cam, hp + Vector3.UP * 0.6), "intro: first shot sees the hero (nothing between)")
	# the hero fills at least a tenth of the screen height (CLAUDE.md)
	var top := hub.rig.cam.unproject_position(hp + Vector3.UP * 1.0)
	var bot := hub.rig.cam.unproject_position(hp)
	var h := absf(top.y - bot.y) / float(hub.get_viewport().get_visible_rect().size.y)
	t.check(h >= 0.1, "intro: the hero is at least 1/10 of the screen (%.2f)" % h)
	# residents stand on the pile inside the bin, clear of its wall
	for id in ["abu_hibr", "asira"]:
		var npc: Node3D = hub.content.npcs[id]
		var aabb := AABB()
		var first := true
		for mi in npc.find_children("*", "MeshInstance3D", true, false):
			var b: AABB = mi.global_transform * mi.get_aabb()
			aabb = b if first else aabb.merge(b); first = false
		var worst := 0.0
		for k in 8:
			var c := aabb.get_endpoint(k)
			var d := Vector2(c.x - hub.BIN.x, c.z - hub.BIN.z).length()
			if c.y < float(info.rim_y): worst = maxf(worst, d - lerpf(info.inner_r_bottom, info.inner_r_top, clampf(c.y / float(info.rim_inner_y), 0, 1)))
		t.check(worst < 0.15, "intro: %s stands inside the bin, clear of its wall (%.2f)" % [id, worst])
		t.check(aabb.position.y > 3.0, "intro: %s stands on the paper pile, not the bin floor (y %.2f)" % [id, aabb.position.y])
	# camera keeps the hero in view while he walks inside
	while hub.mode != "intro_climb" and n < 4000:
		await _frames(2); n += 1
	t.check(hub.mode == "intro_climb", "intro: the player gets control inside the bin")
	await _frames(30)
	t.check(_clear_view(hub, hub.rig.cam.global_position, hub.player.global_position + Vector3.UP * 0.6), "intro: the watch camera sees the hero inside the bin")
	# climb out: walk south, jump, push into the wall
	var hero: PaperHero = hub.player
	hero.scripted = true; hero.cam_yaw = 0.0; hero.yaw_override = 0.0; hero.s_move = Vector2(0, 1)
	n = 0
	while hub.mode != "play" and n < 2400:
		hero.s_jump = (n % 20) < 3
		await _frames(1); n += 1
	hero.s_move = Vector2.ZERO; hero.s_jump = false; hero.yaw_override = NAN; hero.scripted = false
	Engine.time_scale = 1.0
	t.check(hub.mode == "play", "intro: climbing out of the bin ends the intro (%d frames)" % n)
	var p := hero.global_position
	t.check(p.y < 0.3 and Vector2(p.x - hub.BIN.x, p.z - hub.BIN.z).length() > float(info.outer_r_top), "intro: he lands on the floor outside the bin %s" % p)
	t.check(bool(Game.data.intro_seen), "intro: intro_seen saved")
	hub.queue_free()
	await _frames(2)
