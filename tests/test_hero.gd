extends RefCounted
## Paper hero «صُغير» movement + health tests (addendum 1 م١-٥.٣/٥.٤, addendum 2 م٢-٣).

var t: Node   # the runner (check(), add_child, get_tree)

func _floor(size: Vector3, pos: Vector3, meta := {}) -> StaticBody3D:
	var b := StaticBody3D.new(); b.collision_layer = Build.L_WORLD
	var cs := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = size; cs.shape = sh; b.add_child(cs)
	for k in meta: b.set_meta(k, meta[k])
	t.add_child(b); b.global_position = pos
	return b

func _hero(pos: Vector3) -> PaperHero:
	var h := PaperHero.new(); h.scripted = true; t.add_child(h); h.global_position = pos
	return h

func _settle(h: PaperHero, frames := 20) -> void:
	for i in frames: await t.get_tree().physics_frame

## hold jump until the hero lands again; returns the apex height above the start
func _jump_apex(h: PaperHero) -> float:
	var y0 := h.global_position.y
	h.s_jump = true
	var top := y0
	for i in 240:
		await t.get_tree().physics_frame
		top = maxf(top, h.global_position.y)
		if i > 10 and h.is_on_floor(): break
	h.s_jump = false
	await t.get_tree().physics_frame
	return top - y0

func run() -> void:
	print("paper hero (movement, trampoline, climb, hearts):")
	# the hero spawns at the origin: nothing from earlier tests may still be standing there
	var left := t.get_tree().root.find_children("*", "CollisionObject3D", true, false).filter(
		func(n): return n.is_inside_tree() and not n.is_queued_for_deletion() and n.global_position.length() < 40.0)
	t.check(left.is_empty(), "no bodies left at the origin by earlier tests %s" % str(left.map(func(n): return String(n.get_path()))))
	t.check(PaperHero.WALK == 4.0 and PaperHero.RUN == 6.0 and PaperHero.ACCEL == 30.0 and PaperHero.DECEL == 40.0, "test_hero_constants: walk 4 / run 6 / accel 30 / decel 40")
	t.check(PaperHero.JUMP_H == 2.0 and PaperHero.FLUTTER_H == 1.0 and PaperHero.GRAV_MUL == 0.85 and PaperHero.CLIMB == 2.0, "test_hero_constants: jump 2 / flutter 1 / gravity ×0.85 / climb 2")
	t.check(PaperHero.COYOTE == 0.12 and PaperHero.BUFFER == 0.12 and PaperHero.AIR_CTRL == 0.75, "test_hero_constants: coyote 0.12 / buffer 0.12 / air 75%")
	# plain floor
	# thick slab (top at y=0) so a late first physics tick on a slow CI box can never leave the hero inside it
	var fl := _floor(Vector3(60, 4, 60), Vector3(0, -2.0, 0))
	var h := _hero(Vector3(0, 0.3, 0))
	await _settle(h)
	# wait for a stable landing (slow CI machines run the first physics ticks late)
	var still := 0
	for i in 240:
		await t.get_tree().physics_frame
		still = still + 1 if h.is_on_floor() and absf(h.velocity.y) < 0.01 else 0
		if still >= 5: break
	t.check(h.is_on_floor() and absf(h.global_position.y) < 0.05, "hero stands on the floor (y=%.3f)" % h.global_position.y)
	var state := "mode=%s floor=%s vy=%.2f y=%.3f" % [h.mode, h.is_on_floor(), h.velocity.y, h.global_position.y]
	var a := await _jump_apex(h)
	t.check(absf(a - 2.0) < 0.1, "test_jump_height: apex %.2f ≈ 2.0 (before: %s)" % [a, state])
	# flutter: second press in the air adds about 1.0
	var y0 := h.global_position.y
	h.s_jump = true
	var top := y0
	var pressed2 := false
	for i in 300:
		await t.get_tree().physics_frame
		top = maxf(top, h.global_position.y)
		if not pressed2 and h.velocity.y < 0.0 and i > 5:
			h.s_jump = false; await t.get_tree().physics_frame; h.s_jump = true; pressed2 = true
			var ya := h.global_position.y
			var top2 := ya
			for j in 120:
				await t.get_tree().physics_frame
				top2 = maxf(top2, h.global_position.y)
			t.check(absf((top2 - ya) - 1.0) < 0.12, "flutter (second jump) adds %.2f ≈ 1.0" % (top2 - ya))
			break
	h.s_jump = false
	await _settle(h, 120)
	# walking speed
	h.s_move = Vector2(0, -1)
	await _settle(h, 60)
	var v := Vector3(h.velocity.x, 0, h.velocity.z).length()
	t.check(absf(v - 4.0) < 0.05, "walk speed %.2f = 4.0" % v)
	h.s_run = true
	await _settle(h, 40)
	v = Vector3(h.velocity.x, 0, h.velocity.z).length()
	t.check(absf(v - 6.0) < 0.05, "run speed %.2f = 6.0" % v)
	h.s_move = Vector2.ZERO; h.s_run = false
	await _settle(h, 20)
	t.check(Vector3(h.velocity.x, 0, h.velocity.z).length() < 0.01, "decelerates to a stop")
	h.queue_free(); fl.queue_free()
	await t.get_tree().physics_frame
	# trampoline: only the mattress (meta "bounce") gives ×1.8, the pillow does not
	var mat := _floor(Vector3(10, 1, 10), Vector3(100, -0.5, 0), {"bounce": 1.8})
	var pil := _floor(Vector3(10, 1, 10), Vector3(130, -0.5, 0))
	h = _hero(Vector3(100, 0.05, 0)); await _settle(h)
	a = await _jump_apex(h)
	t.check(absf(a - 3.6) < 0.15, "test_trampoline_only_mattress: mattress apex %.2f ≈ 3.6" % a)
	h.global_position = Vector3(130, 0.05, 0); h.velocity = Vector3.ZERO; await _settle(h)
	a = await _jump_apex(h)
	t.check(absf(a - 2.0) < 0.1, "test_trampoline_only_mattress: pillow apex %.2f ≈ 2.0" % a)
	h.queue_free(); mat.queue_free(); pil.queue_free()
	await t.get_tree().physics_frame
	# climbing the knitted throw (group "climbable")
	var g := _floor(Vector3(20, 1, 20), Vector3(200, -0.5, 0))
	var wall := _floor(Vector3(6, 12, 0.4), Vector3(200, 6, -3))
	wall.add_to_group("climbable")
	h = _hero(Vector3(200, 0.05, 0)); await _settle(h)
	h.s_move = Vector2(0, -1)     # camera yaw 0: forward = -Z, into the wall
	var climbed := false
	var vy := 0.0
	for i in 120:
		await t.get_tree().physics_frame
		if h.mode == "climb":
			climbed = true
			if i > 0: vy = h.velocity.y
	t.check(climbed, "test_climb_throw: pushing into the throw starts climbing")
	t.check(absf(vy - 2.0) < 0.05, "test_climb_throw: climbs up at %.2f = 2.0" % vy)
	h.s_jump = true; await t.get_tree().physics_frame; await t.get_tree().physics_frame; h.s_jump = false
	t.check(h.mode == "normal" and h.velocity.z > 0.5, "jumping off the wall pushes away from it")
	h.queue_free(); wall.queue_free(); g.queue_free()
	await t.get_tree().physics_frame
	# hearts: 3 hearts × 4 quarters; touch = ¼, strong = ½; zero → crumple + respawn
	h = _hero(Vector3(300, 5, 0))
	await t.get_tree().physics_frame
	t.check(h.hp_q == 12 and h.hearts == 3, "starts with 3 hearts (12 quarters)")
	h.take_hit(0.15, h.global_position + Vector3.RIGHT)
	t.check(h.hp_q == 11, "an ordinary hit costs a quarter")
	h.invuln = 0.0; h.take_hit(0.2, h.global_position + Vector3.RIGHT)
	t.check(h.hp_q == 9, "a strong hit costs half a heart")
	h.take_hit(0.15, h.global_position + Vector3.RIGHT)
	t.check(h.hp_q == 9, "a hit right after a hit is ignored (invulnerable)")
	var died := [false]
	h.died.connect(func(): died[0] = true)
	for i in 12:
		h.invuln = 0.0; h._dodge_t = 0.0
		if h.mode == "locked": break
		h.take_hit(0.3, h.global_position + Vector3.RIGHT)
	t.check(died[0], "losing all quarters crumples the hero")
	h.heal_quarters(4)
	t.check(h.hp_q <= h.hearts * 4, "healing never exceeds max")
	h.queue_free()
	await t.get_tree().physics_frame
