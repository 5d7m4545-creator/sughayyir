extends RefCounted
## Chapter 1 under the bed with the paper hero (addendum 1 م١-٤ ١ / م١-٦, decision 33): pencil, 3 melee phases, gift.

var t: Node

func _frames(n: int) -> void:
	for i in n: await t.get_tree().physics_frame

func _secs(s: float) -> void:
	await t.get_tree().create_timer(s).timeout

func run() -> void:
	print("chapter 1 under the bed (paper hero vs the Dust Lord):")
	Game.wipe_progress(); Game.data.intro_seen = true
	var hub := Hub.new(); t.add_child(hub)
	await _frames(3)
	hub.resume_from_save()
	var hero: PaperHero = hub.player
	var ub: UnderBed = hub.under_bed
	t.check(ub.boss != null and ub.boss.model != null, "test_ch1: the Dust Lord is placed (project model)")
	t.check(ub.boss.eyes.size() == 2 and ub.boss.mouth != null and ub.boss.paws.size() == 2, "test_ch1: boss nodes found (2 eyes, mouth, 2 paws)")
	var mites := t.get_tree().get_nodes_in_group("enemy").filter(func(e): return e is DustMite).size()
	t.check(mites == 3, "test_ch1: three dust mites under the bed (%d)" % mites)
	# without the pencil the fight does not start
	hero.global_position = RoomWorld.v3(ub.L.arena.trigger) + Vector3(0, -0.95, 0)
	await _frames(8)
	t.check(ub.mode == "explore", "test_ch1: no fight without the pencil")
	# the pencil on the shoebox
	hero.global_position = RoomWorld.v3(ub.L.pencil) + Vector3(0, 0.05, 0)
	await _frames(10)
	t.check(hero.gear.get("pencil", false) and Game.data.gear.get("pencil", false), "test_ch1: the pencil is found on the shoebox")
	# start the fight
	hero.global_position = RoomWorld.v3(ub.L.arena.trigger) + Vector3(2.0, -0.95, 1.0)
	await _frames(6)
	t.check(ub.mode == "boss_intro", "test_ch1: entering the arena starts the boss intro")
	while ub.mode != "boss": await _secs(0.2)
	var b := ub.boss
	t.check(b.phase == 1, "test_ch1: phase 1 starts")
	hero.invuln = 999.0
	# phase 1: hit an eye while he is slumped (stuck)
	var tries := 0
	while b.phase == 1 and tries < 30:
		tries += 1
		b.set_s("stuck"); await _frames(20)
		var eye := b.eyes[0].global_position
		var front := b.global_transform.basis.z.normalized(); front.y = 0; front = front.normalized()
		hero.global_position = Vector3(eye.x, 0.02, eye.z) + front * 0.9
		hero.face = -front; hero.velocity = Vector3.ZERO
		await _frames(2)
		hero._attack_t = 0.0; hero.attack()
		await _secs(1.2)
	t.check(b.phase == 2, "test_ch1: three eye hits end phase 1 (%d tries)" % tries)
	# phase 2: bat a dust ball back into his mouth
	var p2 := false
	b.set_s("spit"); b._spit_ball(); await _frames(2)
	var ball: Node3D = b._balls[0] if b._balls.size() > 0 else null
	if ball: ball.on_melee(hero, 1.0, ball.global_position)
	for i in 120:
		await t.get_tree().physics_frame
		if b.hits >= 1: p2 = true; break
	t.check(p2, "test_ch1: a batted dust ball makes him choke")
	tries = 0
	while b.phase == 2 and tries < 20:
		tries += 1
		b.set_s("inhale"); await _secs(0.5)
		var mp := b.mouth.global_position
		var fr := b.global_transform.basis.z; fr.y = 0; fr = fr.normalized()
		hero.global_position = Vector3(mp.x, 0.02, mp.z) + fr * 1.7; hero.face = -fr; hero.velocity = Vector3.ZERO
		hero._attack_t = 0.0; hero.attack()
		await _secs(1.6)
	t.check(b.phase == 3, "test_ch1: jabbing the mouth while he inhales ends phase 2")
	# phase 3: in the dark only light pools stun him
	await _secs(2.6)
	t.check(b.state == "chase", "test_ch1: phase 3 hunts in the dark (%s)" % b.state)
	hero.global_position = b.global_position + Vector3(0, 0, 3.0); hero._attack_t = 0.0; hero.attack()
	t.check(b.hits == 0, "test_ch1: hits in the dark do nothing")
	tries = 0
	while b.state != "dead" and tries < 12:
		tries += 1
		for i in 40:   # after a hit he flees for a moment, then hunts again
			if b.state == "chase": break
			await _secs(0.1)
		b.global_position = Vector3(b.light_pools[0].x, b.center.y, b.light_pools[0].z)
		await _frames(4)
		if b.state != "stunned": continue
		await _secs(0.4)
		var fr := b.global_transform.basis.z; fr.y = 0; fr = fr.normalized()
		hero.global_position = b.global_position + fr * (b.col_shape.radius + 0.5) + Vector3.UP * 0.02; hero.face = -fr; hero.velocity = Vector3.ZERO
		await _frames(1)
		hero._attack_t = 0.0; hero.attack()
		await _secs(0.5)
	t.check(b.state == "dead", "test_ch1: three hits in the light defeat him")
	for i in 60:
		await _secs(0.25)
		if ub.mode == "done" and hero.gear.get("shield", false) and hero.mode == "normal": break
	t.check(hero.gear.get("shield", false) and Game.data.gear.get("shield", false), "test_ch1: the bottle-cap shield is his gift")
	t.check(int(Game.data.chapters_done) >= 1, "test_ch1: chapter 1 is done")
	t.check(hub.content.npcs.has("ghubbour"), "test_ch1: Ghubbour moves to the hub")
	hub.queue_free()
	Game.wipe_progress()
