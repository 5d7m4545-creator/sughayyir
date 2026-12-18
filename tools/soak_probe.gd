extends Node
## Physics soak: a bot walks / runs / jumps the paper hero at random around the room and under the bed for many
## minutes of game time and logs every glitch: falling through the floor, leaving the room, NaN, being launched.
## Run fast: godot --headless --path . --fixed-fps 60 res://tools/soak_probe.tscn -- --minutes=10

const ROOM := AABB(Vector3(-1, -1, -1), Vector3(102, 75, 128))
var hub: Hub
var hero: PaperHero
var spots: Array[Vector3] = []
var glitches := {}          # kind -> [count, first position]
var _good := Vector3.ZERO
var _t := 0.0
var _next := 0.0
var _hop := 0.0
var _dist := 0.0
var _air := 0.0
var _top := 0.0
var _last := Vector3.ZERO
var _modes := {}
var _bstates := {}
var _phase := 1

func _ready() -> void:
	var minutes := 10.0
	var boss := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--minutes="): minutes = float(a.get_slice("=", 1))
		if a == "--boss": boss = true
		if a.begins_with("--phase="): _phase = int(a.get_slice("=", 1))
	await get_tree().process_frame
	Game.wipe_progress(); Game.data.intro_seen = true
	Engine.max_fps = 0
	hub = Hub.new(); add_child(hub)
	for i in 3: await get_tree().process_frame
	hub.resume_from_save()
	Engine.max_fps = 0
	hero = hub.player
	hero.scripted = true; hero.invuln = 1e9
	var L: Dictionary = hub.under_bed.L
	spots = [Hub.BIN_FRONT, RoomWorld.v3(L.pencil) + Vector3(0, 0.1, 0), RoomWorld.v3(L.arena.trigger) + Vector3(2, -0.9, 1)]
	if boss:   # fight the Dust Lord: get the pencil, walk into the arena, soak inside it while he attacks
		hero.global_position = spots[1]
		for i in 10: await get_tree().physics_frame
		hero.global_position = spots[2]
		while hub.under_bed.mode != "boss": await get_tree().physics_frame
		if _phase > 1: hub.under_bed.boss._to_phase(_phase)
		spots = [spots[2]]
	_good = hero.global_position
	var frames := int(minutes * 60.0 * 60.0)
	for f in frames:
		await get_tree().physics_frame
		_step(1.0 / 60.0)
	if boss: print("SOAK boss states (frames) %s" % _bstates)
	if boss: print("SOAK boss mode=%s phase=%d state=%s" % [hub.under_bed.mode, hub.under_bed.boss.phase if is_instance_valid(hub.under_bed.boss) else -1, hub.under_bed.boss.state if is_instance_valid(hub.under_bed.boss) else "-"])
	print("SOAK game-minutes=%.1f walked=%.0f units air=%.0f s highest=%.1f modes=%s" % [minutes, _dist, _air, _top, _modes])
	if glitches.is_empty(): print("SOAK no glitches")
	for k in glitches: print("SOAK %s x%d first at %s" % [k, glitches[k][0], glitches[k][1]])
	print("SOAK mem static=%.0f MB peak=%.0f MB video=%.0f MB tex=%.0f MB buf=%.0f MB objects=%d nodes=%d draw_calls=%d prims=%d" % [
		Performance.get_monitor(Performance.MEMORY_STATIC) / 1e6, Performance.get_monitor(Performance.MEMORY_STATIC_MAX) / 1e6,
		Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1e6, Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1e6,
		Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED) / 1e6, Performance.get_monitor(Performance.OBJECT_COUNT),
		Performance.get_monitor(Performance.OBJECT_NODE_COUNT), Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
		Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)])
	print("SOAK_DONE"); get_tree().quit()

func _glitch(kind: String, p: Vector3) -> void:
	if not glitches.has(kind): glitches[kind] = [0, p]
	glitches[kind][0] += 1

func _step(dt: float) -> void:
	_t += dt
	var p := hero.global_position
	if not p.is_finite() or not hero.velocity.is_finite():
		_glitch("NaN position/velocity", _good); _reset(); return
	if p.y < -1.0:
		_glitch("fell through the floor", _good); _reset(); return
	if not ROOM.has_point(p):
		_glitch("left the room", p); _reset(); return
	if p.y < -0.1:   # every floor in the room is at y=0: lower than that means pushed into the floor
		_glitch("sunk into the floor (y=%.2f)" % p.y, p)
	if hero.velocity.length() > 60.0:
		_glitch("launched (speed %.0f)" % hero.velocity.length(), p)
	if hero.is_on_floor(): _good = p
	else: _air += dt
	if _last != Vector3.ZERO and p.distance_to(_last) < 2.0: _dist += p.distance_to(_last)
	_last = p; _top = maxf(_top, p.y)
	_modes[hero.mode] = _modes.get(hero.mode, 0) + 1
	var b = hub.under_bed.boss
	if is_instance_valid(b) and hub.under_bed.mode == "boss":
		_bstates[b.state] = _bstates.get(b.state, 0) + 1
		if b.phase != _phase and _phase > 1: b._to_phase(_phase)   # the bot never wins: hold the phase under test
	if hero.mode == "locked" and _t > 3.0 and hub.under_bed.mode == "explore":
		hero.mode = "normal"          # a dialogue may lock him; keep the bot moving
	if _t > _next:                    # new random intent
		_next = _t + randf_range(0.4, 2.0)
		hero.s_move = Vector2.from_angle(randf() * TAU) * randf_range(0.3, 1.0)
		hero.s_run = randf() < 0.4
		if randf() < 0.08:            # sometimes jump to another part of the level
			hero.global_position = spots.pick_random(); hero.velocity = Vector3.ZERO
	_hop -= dt
	hero.s_jump = _hop > 0.0
	if _hop < -randf_range(0.3, 1.5): _hop = randf_range(0.05, 0.4)

func _reset() -> void:
	hero.global_position = _good + Vector3(0, 0.2, 0); hero.velocity = Vector3.ZERO
