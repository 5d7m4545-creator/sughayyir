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
	hub.queue_free()
