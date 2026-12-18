extends Node
## Headless logic tests. Run: godot --headless --path . res://tests/test_runner.tscn
## Prints one line per check and exits with code 1 if any failed.

var passed := 0
var failed: Array[String] = []

func check(cond: bool, name: String) -> void:
	if cond: passed += 1; print("  ✓ ", name)
	else: failed.append(name); print("  ✗ ", name)

func _ready() -> void:
	await get_tree().process_frame
	await _test_papers()
	await _test_save()
	await _test_audio_and_log()
	await _test_size_and_throw()
	await _test_boss()
	await _test_zones()
	var th = load("res://tests/test_hero.gd").new(); th.t = self; await th.run()
	var tr = load("res://tests/test_room.gd").new(); tr.t = self; await tr.run()
	var tc = load("res://tests/test_ch1.gd").new(); tc.t = self; await tc.run()
	var td = load("res://tests/test_boss_death.gd").new(); td.t = self; await td.run()
	var ti = load("res://tests/test_intro.gd").new(); ti.t = self; await ti.run()
	print("RESULT passed=%d failed=%d %s" % [passed, failed.size(), failed])
	get_tree().quit(1 if failed.size() > 0 else 0)

func _test_papers() -> void:
	print("papers (one at a time, in order):")
	Game.wipe_progress()
	check(Game.can_open_paper(0), "first paper can open")
	check(not Game.can_open_paper(1), "second paper locked at start")
	check(Game.open_paper(0), "open paper 1")
	check(not Game.open_paper(0), "cannot open again while open")
	check(not Game.can_open_paper(1), "cannot open paper 2 before finishing paper 1")
	Game.finish_chapter(0)
	check(int(Game.data.chapters_done) == 1 and int(Game.data.current) == -1, "finishing closes the paper")
	check(Game.can_open_paper(1), "paper 2 opens after paper 1 is done")
	check(not Game.can_open_paper(0), "a finished paper is not re-opened as a new mission")

func _test_save() -> void:
	print("save:")
	Game.wipe_progress()
	Game.open_paper(0)
	Game.checkpoint("u2", 1.3)
	Game.add_secret("c1_test")
	var copy: Dictionary = Game.data.duplicate(true)
	Game.data = {"chapters_done": 0, "current": -1, "checkpoint": "", "secrets": [], "size": 1.0, "intro_seen": false}
	Game.load_game()
	check(Game.data.checkpoint == "u2" and is_equal_approx(float(Game.data.size), 1.3), "checkpoint + size restored")
	check("c1_test" in Game.data.secrets and int(Game.data.current) == 0, "secrets + open paper restored")
	check(not Game.add_secret("c1_test"), "a secret counts once")
	# corrupted file must not crash and keeps defaults
	var f := FileAccess.open(Game.SAVE_PATH, FileAccess.WRITE); f.store_string("{not json"); f = null
	Game.data.checkpoint = "x"
	Game.load_game()
	check(Game.data.checkpoint == "x", "corrupted save ignored safely")
	Game.data = copy; Game.save_game()
	Game.set_setting("button_scale", 1.2)
	Game.settings.button_scale = 1.0; Game.load_game()
	check(is_equal_approx(float(Game.settings.button_scale), 1.2), "settings persist")
	Game.set_setting("button_scale", 1.0)
	Game.wipe_progress()

func _test_size_and_throw() -> void:
	print("size = health = ammo:")
	var floor_b := StaticBody3D.new(); var cs := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = Vector3(40, 1, 40); cs.shape = sh; floor_b.add_child(cs)
	add_child(floor_b); floor_b.position.y = -0.5
	var s := Slime.new(); add_child(s); s.global_position = Vector3(0, 0.5, 0)
	await get_tree().physics_frame
	check(is_equal_approx(s.size, 1.0), "starts at size 1")
	s.throw_drop()
	check(is_equal_approx(s.size, 1.0 - Slime.THROW_COST), "a throw costs size")
	var shots := get_tree().get_nodes_in_group("x").size()
	var n := 0
	for i in 40:
		s._throw_cd = 0.0
		var before := s.size
		s.throw_drop()
		if s.size < before: n += 1
	check(s.size >= Slime.MIN_SIZE, "throwing never goes below the minimum (%.2f)" % s.size)
	check(n < 40, "throwing stops when too small (%d throws)" % n)
	var small_speed := s._speed()
	s.grow(5.0)
	check(is_equal_approx(s.size, Slime.MAX_SIZE), "growth is capped")
	check(s._speed() < small_speed, "big is slower than small")
	check(s.is_big() and s.weight() > 3.0, "big is heavy")
	var died := [false]
	s.died.connect(func(): died[0] = true)
	s.set_size(0.45, true); s.invuln = 0.0
	s.take_hit(0.2, Vector3(1, 0, 0))
	check(died[0], "a hit below the minimum size defeats the slime")
	s.queue_free(); floor_b.queue_free()
	await get_tree().process_frame

func _test_boss() -> void:
	print("boss health/phases:")
	var p := Slime.new(); add_child(p); p.global_position = Vector3(0, 0.5, 30)
	var stub := Node3D.new(); stub.set_script(load("res://tests/chapter_stub.gd")); add_child(stub)
	var b := DustLord.new(); b.setup(Vector3.ZERO, stub); add_child(b)
	await get_tree().process_frame
	check(is_equal_approx(b.hp_frac(), 1.0), "full health before the fight")
	b.start_fight()
	check(b.phase == 1, "fight starts in phase 1")
	var eye_hit := Vector3(0, 3.4, -2)
	b.set_s("aim"); b.on_shot(null, eye_hit)
	check(b.hits == 0, "shots outside the counter window do nothing")
	for i in 3:
		b.set_s("stuck"); b.on_shot(null, eye_hit); b.hits = b.hits  # counted
	check(b.hits == 3, "3 eye hits in phase 1")
	b._to_phase(2)
	check(b.phase == 2 and b.hits == 0, "phase 2 after 3 hits")
	for i in 3:
		b.set_s("inhale"); b.on_shot(null, Vector3.ZERO)
	check(b.hits == 3, "3 mouth hits during inhale")
	b._to_phase(3)
	check(b.phase == 3, "phase 3 (lights out)")
	var frac := b.hp_frac()
	check(frac > 0.3 and frac < 0.4, "health bar at 1/3 entering phase 3 (%.2f)" % frac)
	var won := [false]
	b.defeated.connect(func(): won[0] = true)
	b.vac_cone_center = b.global_position
	for i in 3:
		b.set_s("chase"); b.vacuum_fired()
		check(b.state == "sucked", "vacuum hit %d" % (i + 1))
		b.st = 2.0; b._phase3(0.016)
	check(won[0], "boss defeated after 9 hits")
	# free the boss too: its big world-layer collider at the origin outlived the test, and on a slow CI box (before
	# its death tween switched collision off) the hero test spawned inside it and was pushed into the floor
	p.queue_free(); stub.queue_free(); b.queue_free()
	await get_tree().process_frame

func _test_zones() -> void:
	print("zones (baked scenes load in the background):")
	for n in ["room", "u1", "u2", "u3", "u4"]:
		var path := "res://zones/%s.tscn" % n
		check(ResourceLoader.exists(path), "zone %s exists" % n)
		var err := ResourceLoader.load_threaded_request(path)
		var t0 := Time.get_ticks_msec()
		while ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS and Time.get_ticks_msec() - t0 < 20000:
			await get_tree().process_frame
		check(err == OK and ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_LOADED, "zone %s loads threaded (%d ms)" % [n, Time.get_ticks_msec() - t0])
		var ps: PackedScene = ResourceLoader.load_threaded_get(path)
		var z := ps.instantiate()
		var merged := z.get_node("Merged").get_child_count()
		check(merged > 0 and merged < 40, "zone %s merged into %d draw groups" % [n, merged])
		z.free()

func _test_audio_and_log() -> void:
	print("audio baked off the main thread + crash log:")
	Game.wait_audio_baked()
	for i in 3: await get_tree().process_frame   # the merge is deferred to the main thread
	var all := true
	for k in Game.SFX: all = all and Game._sfx_cache.has(k)
	for m in Game.MUSIC: all = all and Game._sfx_cache.has(Game._music_key(m[0], m[1]))
	check(all, "every sound and music bed is baked at start")
	var t0 := Time.get_ticks_usec()
	Game.play_music(146.8, 112.0)
	var ms := (Time.get_ticks_usec() - t0) / 1000.0
	check(ms < 5.0, "starting the boss music costs no frame time (%.2f ms)" % ms)
	Game.stop_music(); Game.play_music(146.8, 112.0)
	check(Game._music.playing, "the same music starts again after a stop (second boss try is not silent)")
	Game.stop_music()
	# crash marker: a flag left from a run that never went to the background = closed unexpectedly
	Game._set_running(true); Game._check_last_run()
	check(Game.last_run_crashed, "a leftover run flag is reported as an unexpected close")
	Game._set_running(false); Game._check_last_run()
	check(not Game.last_run_crashed, "a clean previous run is not reported")
	# the copied log carries the previous run (where a crash's lines are)
	DirAccess.make_dir_recursive_absolute("user://logs")
	var f := FileAccess.open("user://logs/godot2099-01-01T00.00.00.log", FileAccess.WRITE)
	f.store_string("line before the crash\nTEST_PREVIOUS_RUN_MARKER"); f = null
	var log := Game.error_log()
	check(log.contains("TEST_PREVIOUS_RUN_MARKER") and log.contains("previous run"), "the copied log includes the previous run")
	DirAccess.remove_absolute("user://logs/godot2099-01-01T00.00.00.log")
