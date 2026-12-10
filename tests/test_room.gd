extends RefCounted
## Room (addendum 1 (ب)) + bed zone (addendum 2 م٢-٣) tests.

var t: Node   # the runner

func run() -> void:
	print("room layout + bed zone:")
	_test_room_layout()
	_test_constellation_reset_and_solve()
	await _test_bed_zone_walkable()
	_test_hub_layout_clear()
	await _test_hub_pickups_and_crane()

## nothing floats, nothing overlaps (except the 'on' pairs), everything inside the room
func _test_room_layout() -> void:
	var L := RoomWorld._json(RoomWorld.LAYOUT_PATH)
	var rmin := RoomWorld.v3(L.room.min); var rmax := RoomWorld.v3(L.room.max)
	var items: Dictionary = L.items
	var on_pairs := {}
	for p in L.get("on", []): on_pairs[p[0] + "|" + p[1]] = true; on_pairs[p[1] + "|" + p[0]] = true
	var tucked := {}
	var tuck_ok := true
	for p in L.get("tucked", []):
		tucked[p[0] + "|" + p[1]] = true
		var low: Dictionary = items[p[0]]; var high: Dictionary = items[p[1]]
		# seat (+ cushion 1 unit) under the drawer, backrest (last 2 units of depth) behind the drawer front
		tuck_ok = tuck_ok and float(low.seat_y) + 1.0 < float(high.min[1]) and float(low.max[2]) - 2.0 > float(high.max[2])
	t.check(tuck_ok, "test_room_layout: tucked chair clears the pulled-out drawer")
	var boxes := {}
	for id in items:
		var a := RoomWorld.v3(items[id].min); var b := RoomWorld.v3(items[id].max)
		boxes[id] = AABB(a, b - a)
	var inside := true; var bad_in := []
	for id in boxes:
		var bx: AABB = boxes[id]
		if bx.position.x < rmin.x - 0.01 or bx.position.y < rmin.y - 0.01 or bx.position.z < rmin.z - 0.01 \
			or bx.end.x > rmax.x + 0.01 or bx.end.y > rmax.y + 0.01 or bx.end.z > rmax.z + 0.01:
			inside = false; bad_in.append(id)
	t.check(inside, "test_room_layout: every item inside the room %s" % [bad_in])
	# supported: floor items touch y=0, wall items touch their wall, desk items sit on the desk top, ceiling items touch y=70
	var floating := []
	for id in items:
		var bx: AABB = boxes[id]; var mount: String = items[id].get("mount", "floor")
		var ok := true
		match mount:
			"floor": ok = absf(bx.position.y - rmin.y) < 0.01
			"ceiling": ok = absf(bx.end.y - rmax.y) < 0.01
			"wall_N": ok = absf(bx.position.z - rmin.z) < 0.01
			"wall_S": ok = absf(bx.end.z - rmax.z) < 0.01
			"wall_W": ok = absf(bx.position.x - rmin.x) < 0.01
			"wall_E": ok = absf(bx.end.x - rmax.x) < 0.01
			"desk": ok = boxes.has("desk") and absf(bx.position.y - (boxes["desk"] as AABB).end.y) < 0.01
			"desk_runner":   # hangs under the desk top with its back still inside the desk
				var dk: AABB = boxes["desk"]
				ok = bx.end.y <= dk.end.y + 0.01 and bx.position.y > 0.0 and bx.position.z < dk.end.z - 1.0
		if not ok: floating.append(id)
	t.check(floating.is_empty(), "test_room_layout: nothing floats %s" % [floating])
	var overlaps := []
	var ids := boxes.keys()
	for i in ids.size():
		for j in range(i + 1, ids.size()):
			var a: AABB = boxes[ids[i]]; var b: AABB = boxes[ids[j]]
			if on_pairs.has(ids[i] + "|" + ids[j]): continue
			if tucked.has(ids[i] + "|" + ids[j]) or tucked.has(ids[j] + "|" + ids[i]): continue
			if ids[i] == "rug" or ids[j] == "rug": continue    # the rug lies under things on purpose (0.5 thick)
			var c := a.intersection(b)
			if c.size.x > 0.01 and c.size.y > 0.01 and c.size.z > 0.01: overlaps.append("%s×%s" % [ids[i], ids[j]])
	t.check(overlaps.is_empty(), "test_room_layout: nothing overlaps %s" % [overlaps])

func _test_constellation_reset_and_solve() -> void:
	var c := Constellation.new()
	var solved := [false]; c.solved.connect(func(): solved[0] = true)
	c.step(0); c.step(1); c.step(1)
	t.check(c.progress == 2, "test_constellation: re-standing on the last correct star keeps progress (%d)" % c.progress)
	c.step(4)
	t.check(c.progress == 0, "test_constellation: a wrong star resets (%d)" % c.progress)
	c.step(1); c.step(0)
	t.check(c.progress == 1, "test_constellation: wrong then first star restarts at 1 (%d)" % c.progress)
	for i in range(1, 6): c.step(i)
	t.check(solved[0] and c.done, "test_constellation: the right order solves it")

## the bed is solid: a hero dropped above the quilt lands on it, a hero under the bed walks on the floor
func _test_bed_zone_walkable() -> void:
	var room := RoomWorld.new(); t.add_child(room)
	await t.get_tree().physics_frame; await t.get_tree().physics_frame
	var space := room.get_world_3d().direct_space_state
	var o := room.bed_origin
	var q := PhysicsRayQueryParameters3D.create(o + Vector3(0, 30, -6), o + Vector3(0, -1, -6))
	var r := space.intersect_ray(q)
	t.check(not r.is_empty() and r.position.y > 12.0, "test_bed_zone_walkable: the quilt is solid (top y=%.2f)" % (r.position.y if not r.is_empty() else -1.0))
	var h := PaperHero.new(); h.scripted = true; t.add_child(h); h.global_position = o + Vector3(0, 16, -6)
	for i in 120: await t.get_tree().physics_frame
	t.check(h.global_position.y > 12.0, "test_bed_zone_walkable: hero lands on the bed, not through it (y=%.2f)" % h.global_position.y)
	h.global_position = o + Vector3(0, 0.3, 0); h.velocity = Vector3.ZERO
	h.s_move = Vector2(0, 1)
	var z0 := h.global_position.z
	for i in 60: await t.get_tree().physics_frame
	h.s_move = Vector2.ZERO
	t.check(h.global_position.y < 1.0 and absf(h.global_position.z - z0) > 2.0, "test_bed_zone_walkable: hero walks under the bed (moved %.1f)" % absf(h.global_position.z - z0))
	h.queue_free(); room.queue_free()

## hub residents / pickups never sit inside furniture (the bed only from under it or on the quilt)
func _test_hub_layout_clear() -> void:
	var L := RoomWorld._json(RoomWorld.LAYOUT_PATH); var H := RoomWorld._json(HubContent.LAYOUT_PATH)
	var bad := []
	var pts := []
	for id in H.npcs: pts.append([id, RoomWorld.v3(H.npcs[id].pos)])
	for p in H.pickups: pts.append([p.id, RoomWorld.v3(p.pos)])
	for c in H.checkpoints: pts.append(["checkpoint", RoomWorld.v3(c)])
	for pt in pts:
		var q: Vector3 = pt[1] + Vector3.UP * 0.3
		for id in L.items:
			if id == "rug": continue
			var a := RoomWorld.v3(L.items[id].min); var b := RoomWorld.v3(L.items[id].max)
			if AABB(a, b - a).has_point(q):
				if id == "bed" and (q.y < 8.0 or q.y > 12.5): continue   # under the bed / on the quilt
				bad.append("%s in %s" % [pt[0], id])
	t.check(bad.is_empty(), "test_hub_layout: residents and pickups are clear of furniture %s" % [bad])

func _test_hub_pickups_and_crane() -> void:
	Game.wipe_progress()
	var room := RoomWorld.new(); t.add_child(room)
	var h := PaperHero.new(); h.scripted = true; t.add_child(h); h.global_position = Vector3(87, 0.05, 21)
	var hc := HubContent.new(); t.add_child(hc); hc.setup(room, h)
	t.check(hc.npcs.size() == 3, "test_hub: Abu Hibr, Asira and the crane are placed (%d)" % hc.npcs.size())
	await t.get_tree().physics_frame
	h.global_position = Vector3(80, 0.05, 34)        # first button of the trail
	for i in 10: await t.get_tree().physics_frame
	t.check(int(Game.data.buttons) == 1, "test_hub: a small button adds 1 (%d)" % int(Game.data.buttons))
	t.check("b1" in Game.data.picked, "test_hub: picked buttons are remembered")
	h.hp_q = 6; h.global_position = Vector3(36, 0.05, 30)   # tape
	for i in 10: await t.get_tree().physics_frame
	t.check(h.hp_q == 8, "test_hub: tape heals half a heart (%d/12)" % h.hp_q)
	h.global_position = Vector3(95.5, 0.05, 20.5)     # the crane
	for i in 10: await t.get_tree().physics_frame
	t.check(Game.data.gear.get("ball", false) and h.gear.get("ball", false), "test_hub: the crane teaches the rolling fold")
	h.global_position = Vector3(85.5, 0.05, 23.5)     # sticky note
	for i in 10: await t.get_tree().physics_frame
	t.check(h.checkpoint_pos.distance_to(Vector3(85.5, 0.05, 23.5)) < 0.2, "test_hub: a sticky note sets the checkpoint")
	hc.queue_free(); h.queue_free(); room.queue_free()
	Game.wipe_progress()
