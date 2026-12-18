class_name HubContent
extends Node3D
## The hub's residents and pickups around the trash bin (addendum 1 م١-٢, ١.٦ ب/ج, م١-٩):
## Abu Hibr and Asira in front of the bin, the crane Waraqan who teaches the first fold (rolling, م١-٩),
## «idea» paper balls inside the bin, sticky-note checkpoints, tape (heals) and buttons (currency 1/5/25).
## All placement data lives in data/hub_layout.json; picked-up items are remembered in Game.data.picked.

const LAYOUT_PATH := "res://data/hub_layout.json"
const BUTTON_VALUE := {"pickup_button_1": 1, "pickup_button_5": 5, "pickup_button_25": 25}

signal buttons_changed(n: int)

var room: RoomWorld
var npcs := {}                     # id -> Node3D
var pickups: Array[Area3D] = []
var checkpoints: Array[Area3D] = []
var _t := 0.0
var _player: Player

func setup(r: RoomWorld, player: Player) -> void:
	room = r; _player = player
	var L := RoomWorld._json(LAYOUT_PATH)
	for id in L.get("npcs", {}):
		var it: Dictionary = L.npcs[id]
		var n := _model(it.model, RoomWorld.v3(it.pos), float(it.get("yaw", 0.0)))
		n.set_meta("base_y", n.position.y); n.set_meta("yaw0", n.rotation.y); n.set_meta("home", n.position)
		npcs[id] = n
		if it.has("talk"): _npc_talk(id, n.position, float(it.get("talk_r", 3.0)), it.talk)
		if it.get("solid", true): _solid(n)
	for b in L.get("bag_balls", []):
		var n := _model(b.model, RoomWorld.v3(b.pos), float(b.get("yaw", 0.0))); _solid(n)
	for p in L.get("pickups", []): _pickup(p)
	for c in L.get("checkpoints", []): _checkpoint(RoomWorld.v3(c))
	for o in L.get("objects", []): room._talk_area(RoomWorld.v3(o.pos), float(o.r), o.key, true)

## intro: Abu Hibr and Asira stand on the paper pile inside the bin, behind the new paper; the crane is thrown later
func place_for_intro(hub: Node) -> void:
	var c: Vector3 = hub.BIN
	for it in [["abu_hibr", Vector3(-1.55, 0, -0.55), 35.0], ["asira", Vector3(0.95, 0, -1.25), -15.0]]:
		var p: Vector3 = c + it[1]
		p.y = hub.pile_y(p.x, p.z) - 0.08          # feet settle a little into the crumpled paper
		_set_npc(it[0], p)
		if npcs.has(it[0]): npcs[it[0]].rotation.y = deg_to_rad(it[2])
	if npcs.has("crane"): npcs.crane.visible = false

func place_home() -> void:
	for id in npcs:
		_set_npc(id, npcs[id].get_meta("home")); npcs[id].visible = true
		if npcs[id].has_meta("yaw0"): npcs[id].rotation.y = npcs[id].get_meta("yaw0")

func _set_npc(id: String, pos: Vector3) -> void:
	if not npcs.has(id): return
	var n: Node3D = npcs[id]; n.position = pos; n.set_meta("base_y", pos.y)

func _model(model: String, pos: Vector3, yaw_deg: float) -> Node3D:
	var n: Node3D = (load("res://assets/sughayyir/%s.glb" % model) as PackedScene).instantiate()
	n.position = pos; n.rotation.y = deg_to_rad(yaw_deg)
	add_child(n); room._rim(n)
	return n

func _solid(n: Node3D) -> void:
	room._trimesh(n)

func _npc_talk(id: String, pos: Vector3, r: float, key: String) -> void:
	var a := Area3D.new(); a.collision_layer = 0; a.collision_mask = Build.L_PLAYER
	var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = r; cs.shape = sh; a.add_child(cs)
	a.position = pos + Vector3.UP; add_child(a)
	a.body_entered.connect(func(b):
		if not (b is Player): return
		_talk_to(id, key))

func _talk_to(id: String, key: String) -> void:
	Game.sfx("blip", 0.8 if id == "abu_hibr" else (1.4 if id == "asira" else 0.6))
	if id == "crane":
		var gear: Dictionary = Game.data.get("gear", {})
		if gear.get("ball", false):
			get_tree().call_group("dialogue", "play", "hub_crane_again"); return
		get_tree().call_group("dialogue", "play", key)
		gear["ball"] = true; Game.data["gear"] = gear; Game.save_game()
		if _player and _player.has_method("give_gear"): _player.give_gear("ball")
		return
	get_tree().call_group("dialogue", "play", key)

# ───────────────────────── pickups ─────────────────────────
func _pickup(p: Dictionary) -> void:
	var uid: String = p.get("id", "%s@%s" % [p.model, p.pos])
	var temp := uid == ""
	if not temp and uid in Game.data.get("picked", []): return
	var a := Area3D.new(); a.collision_layer = 0; a.collision_mask = Build.L_PLAYER
	var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = 0.7; cs.shape = sh; a.add_child(cs)
	a.position = RoomWorld.v3(p.pos); add_child(a)
	var vis: Node3D = (load("res://assets/sughayyir/%s.glb" % p.model) as PackedScene).instantiate()
	# buttons stand on edge and spin like coins; tape lies flat and bobs
	if String(p.model).begins_with("pickup_button"): vis.rotation.x = PI / 2; vis.position.y = 0.45; vis.scale = Vector3.ONE * 1.6
	else: vis.position.y = 0.15
	a.add_child(vis); room._rim(vis)
	a.set_meta("vis", vis); a.set_meta("uid", uid); a.set_meta("model", p.model); a.set_meta("temp", temp)
	a.body_entered.connect(func(b): if b is Player: _take(a, b))
	pickups.append(a)

## a pickup that appears during play (a beaten mite's lost button); id "" = not remembered in the save
func spawn_pickup(model: String, pos: Vector3, id := "") -> void:
	_pickup({"id": id, "model": model, "pos": [pos.x, pos.y, pos.z]})

## «غبّور» (the reconciled Dust Lord) lives by the bin and hands you the lost buttons he found each time you come back
const GHUBBOUR_POS := Vector3(92.0, 0.0, 21.5)
var _ghub_ready := true

func add_ghubbour() -> void:
	if npcs.has("ghubbour"): return
	var n := _model("npc_ghubbour", GHUBBOUR_POS, 180.0)
	n.set_meta("base_y", 0.0); n.set_meta("yaw0", n.rotation.y); n.set_meta("home", n.position)
	npcs["ghubbour"] = n
	var a := Area3D.new(); a.collision_layer = 0; a.collision_mask = Build.L_PLAYER
	var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = 2.2; cs.shape = sh; a.add_child(cs)
	a.position = GHUBBOUR_POS + Vector3.UP; add_child(a)
	a.body_entered.connect(func(b):
		if not (b is Player): return
		Game.sfx("blip", 1.7)
		if _ghub_ready:
			_ghub_ready = false
			get_tree().call_group("dialogue", "play", "hub_ghubbour")
			Game.data["buttons"] = int(Game.data.get("buttons", 0)) + 3; Game.save_game()
			buttons_changed.emit(Game.data.buttons); Game.sfx("pickup", 1.3)
		else:
			get_tree().call_group("dialogue", "play", "hub_ghubbour_empty"))

func _take(a: Area3D, who: Player) -> void:
	if a.get_meta("taken", false): return
	a.set_meta("taken", true)
	var model: String = a.get_meta("model")
	if BUTTON_VALUE.has(model):
		Game.data["buttons"] = int(Game.data.get("buttons", 0)) + BUTTON_VALUE[model]
		Game.sfx("pickup", 1.0 + 0.2 * log(BUTTON_VALUE[model]))
		buttons_changed.emit(Game.data.buttons)
	elif model == "pickup_tape":
		who.heal_quarters(2); Game.sfx("pickup", 0.8)
	if not a.get_meta("temp", false):
		var picked: Array = Game.data.get("picked", []); picked.append(a.get_meta("uid")); Game.data["picked"] = picked
	Game.save_game()
	var vis: Node3D = a.get_meta("vis")
	var tw := create_tween(); tw.tween_property(vis, "position:y", vis.position.y + 1.2, 0.25)
	tw.parallel().tween_property(vis, "scale", Vector3.ONE * 0.05, 0.25)
	tw.tween_callback(a.queue_free)

func _checkpoint(pos: Vector3) -> void:
	var n := _model("pickup_sticky_note", pos, randf() * 40.0 - 20.0)
	var a := Area3D.new(); a.collision_layer = 0; a.collision_mask = Build.L_PLAYER
	var cs := CollisionShape3D.new(); var sh := SphereShape3D.new(); sh.radius = 1.2; cs.shape = sh; a.add_child(cs)
	a.position = pos; add_child(a)
	a.body_entered.connect(func(b):
		if not (b is Player): return
		var cp := pos + Vector3.UP * 0.05
		if b.checkpoint_pos.distance_to(cp) < 0.1: return
		b.checkpoint_pos = cp
		Game.data["hub_checkpoint"] = [cp.x, cp.y, cp.z]; Game.save_game()
		Game.sfx("paper", 1.2)
		get_tree().call_group("dialogue", "play", "checkpoint")
		var tw := create_tween(); tw.tween_property(n, "scale", Vector3.ONE * 1.25, 0.1); tw.tween_property(n, "scale", Vector3.ONE, 0.2))
	checkpoints.append(a)

# ───────────────────────── idle life ─────────────────────────
func _process(dt: float) -> void:
	_t += dt
	for a in pickups:
		if not is_instance_valid(a): continue
		var vis: Node3D = a.get_meta("vis")
		if String(a.get_meta("model")).begins_with("pickup_button"): vis.rotation.y += dt * 2.5
		else: vis.position.y = 0.15 + 0.08 * sin(_t * 2.0 + a.position.x)
	var pp := _player.global_position if _player else Vector3.ZERO
	for id in npcs:
		var n: Node3D = npcs[id]
		var by: float = n.get_meta("base_y")
		match id:
			"abu_hibr":    # slow sway; clicks his pen button ("tick") now and then
				n.rotation.z = 0.04 * sin(_t * 1.2)
				n.position.y = by + (0.12 if fmod(_t, 4.0) < 0.12 else 0.0)
			"asira":       # quick happy hop
				n.position.y = by + absf(sin(_t * 3.0)) * 0.15
			"crane":       # calm breathing
				n.scale = Vector3(1, 1.0 + 0.02 * sin(_t * 1.1), 1)
			"ghubbour":    # little bunny hops
				n.position.y = by + absf(sin(_t * 4.0)) * 0.25
		# turn toward the hero when he is close
		var to := pp - n.position; to.y = 0
		if to.length() < 9.0 and to.length() > 0.5:
			var want := atan2(to.x, to.z)
			n.rotation.y = lerp_angle(n.rotation.y, want, 1.0 - exp(-3.0 * dt))
		else:
			n.rotation.y = lerp_angle(n.rotation.y, n.get_meta("yaw0"), 1.0 - exp(-1.5 * dt))
	# a trip under the bed refills Ghubbour's pocket
	if not _ghub_ready and _player and _player.global_position.x < 28.0 and _player.global_position.z < 52.0:
		_ghub_ready = true
