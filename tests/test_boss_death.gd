extends RefCounted
## Dying in the middle of the Dust Lord fight must not break the game: the fight restarts cleanly (regression).

var t: Node

func _frames(n: int) -> void:
	for i in n: await t.get_tree().physics_frame

func _secs(s: float) -> void:
	await t.get_tree().create_timer(s).timeout

func run() -> void:
	print("dying mid-fight (the Dust Lord restarts, no crash):")
	Game.wipe_progress(); Game.data.intro_seen = true
	var hub := Hub.new(); t.add_child(hub)
	await _frames(3)
	hub.resume_from_save()
	var hero: PaperHero = hub.player
	var ub: UnderBed = hub.under_bed
	hero.global_position = RoomWorld.v3(ub.L.pencil) + Vector3(0, 0.05, 0)
	await _frames(10)
	hero.global_position = RoomWorld.v3(ub.L.arena.trigger) + Vector3(2.0, -0.95, 1.0)
	await _frames(6)
	while ub.mode != "boss": await _secs(0.2)
	hero.invuln = 0.0
	await _secs(0.5)
	hero._lose()                       # the hero is crumpled mid-fight
	await _secs(2.5)
	t.check(ub.mode == "explore", "death mid-fight: the fight resets to explore")
	t.check(is_instance_valid(ub.boss) and ub.boss.is_inside_tree(), "death mid-fight: a fresh Dust Lord is placed")
	t.check(hero.mode == "normal", "death mid-fight: the hero is back to normal after the unfold")
	# and the arena can be entered again
	hero.global_position = RoomWorld.v3(ub.L.arena.trigger) + Vector3(2.0, -0.95, 1.0)
	await _frames(6)
	t.check(ub.mode == "boss_intro", "death mid-fight: the arena starts a new intro")
	var n := 0
	while ub.mode != "boss" and n < 60:
		await _secs(0.2); n += 1
	t.check(ub.mode == "boss", "death mid-fight: the second fight starts (%d s)" % int(n * 0.2))
	# regression (phone video): standing against him in the slumped window, then he grows back → never inside him
	while ub.boss.state != "stuck" and n < 200:
		await _secs(0.1); n += 1
	var b = ub.boss
	var c: Vector3 = b.col.global_position + b.col_cs.position
	var side: Vector3 = Vector3(c.x, hero.global_position.y, c.z) + (hero.global_position - Vector3(c.x, hero.global_position.y, c.z)).normalized() * (b.col_shape.radius + 0.4)
	hero.global_position = Vector3(side.x, 0.02 + ub.boss.center.y, side.z)
	hero.invuln = 99.0
	var worst := 99.0; var low := 99.0; var cam_in := 0
	for i in 240:
		await _frames(1)
		var cc: Vector3 = b.col.global_position + b.col_cs.position
		var hp := hero.global_position
		worst = minf(worst, Vector2(hp.x - cc.x, hp.z - cc.z).length() - b.col_shape.radius)
		low = minf(low, hp.y - ub.boss.center.y)
		var cb: Array = b.cam_block()
		if hub.rig.global_position.distance_to(cb[0]) < cb[1] - 0.05: cam_in += 1
	hero.invuln = 0.0
	t.check(worst > -0.05, "boss: the hero never ends up inside the Dust Lord (closest %.2f)" % worst)
	t.check(low > -0.1, "boss: the hero is never pushed into the floor next to him (lowest %.2f)" % low)
	t.check(cam_in == 0, "boss: the camera never goes inside the Dust Lord (%d frames)" % cam_in)
	hub.queue_free()
