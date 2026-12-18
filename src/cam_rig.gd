class_name CamRig
extends Node3D
## Free third-person camera: drag on the right half to orbit, avoids walls (pulls in fast, eases back out),
## and blends to cinematic framings (boss, chase, side-view sections).

var target: Node3D
var yaw := 0.0
var pitch := -0.35
var dist := 5.0
var base_dist := 4.2      # paper hero sets this lower so he fills ~1/6 of the screen
var cam: Camera3D
var _len := 5.0
var _focus := Vector3.ZERO
var _manual_t := 0.0
var _trauma := 0.0
# cinematic override
var cine := ""            # "" / "fixed" / "side" / "chase" / "watch"
var cine_pos := Vector3.ZERO
var cine_look := Vector3.ZERO
var _watch := Vector3.ZERO
var _clen := 99.0
var side_n := Vector3.RIGHT
var side_dist := 9.0
var _blend := 0.0
var _probe := SphereShape3D.new()
var _q := PhysicsShapeQueryParameters3D.new()

func _ready() -> void:
	top_level = true
	cam = Camera3D.new(); cam.fov = 70.0; cam.near = 0.05; cam.far = 220.0
	add_child(cam); cam.current = true
	_probe.radius = 0.22
	_q.shape = _probe; _q.collision_mask = Build.L_WORLD

func snap() -> void:
	if target:
		_focus = target.global_position
	_len = dist
	_place(1.0)

func shake(amount: float) -> void:
	_trauma = clamp(_trauma + amount, 0.0, 1.0)

func set_cine(mode: String, pos := Vector3.ZERO, look := Vector3.ZERO) -> void:
	if mode != cine: _clen = 99.0
	cine = mode; cine_pos = pos; cine_look = look

func _unhandled_input(e: InputEvent) -> void:
	# desktop testing: drag with the mouse (right button) to orbit
	if e is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
		_look(e.relative)

func _look(rel: Vector2) -> void:
	var s: float = 0.0045 * float(Game.settings.cam_sens)
	yaw -= rel.x * s
	pitch = clamp(pitch - rel.y * s, -1.25, 0.35)
	_manual_t = 2.0

func _process(dt: float) -> void:
	if not target: return
	if Game.touch_look != Vector2.ZERO:
		_look(Game.touch_look); Game.touch_look = Vector2.ZERO
	var kb := Input.get_axis("cam_left", "cam_right")
	if kb != 0.0:
		yaw -= kb * 2.2 * dt; _manual_t = 2.0
	_manual_t -= dt
	var tp := target.global_position
	var s: float = target.get("size") if target.get("size") != null else 1.0
	_focus = _focus.lerp(tp + Vector3.UP * (0.6 + 0.4 * s), 1.0 - exp(-10.0 * dt))
	# gentle auto-recenter behind the movement after the player stops steering the camera
	var v: Vector3 = target.get("velocity") if target.get("velocity") != null else Vector3.ZERO
	var hv := Vector3(v.x, 0, v.z)
	if _manual_t < 0.0 and hv.length() > 2.5 and cine == "":
		var want := atan2(-hv.x, -hv.z)
		yaw = lerp_angle(yaw, want, (1.0 - exp(-0.6 * dt)))
	# climbing: swing round to the open side of the wall so the hero is never behind it
	if _manual_t < 0.0 and cine == "" and target.get("mode") == "climb":
		var wn = target.get("wall_n")
		if wn is Vector3 and wn.length() > 0.5: yaw = lerp_angle(yaw, atan2(wn.x, wn.z), 1.0 - exp(-2.5 * dt))
	dist = lerp(dist, base_dist + s * 1.6, 1.0 - exp(-3.0 * dt))
	_blend = move_toward(_blend, 1.0 if cine != "" else 0.0, dt * 1.4)
	_place(dt)
	var f := -global_transform.basis.z
	target.set("cam_yaw", atan2(-f.x, -f.z))

func _place(dt: float) -> void:
	var dir := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch) * Vector3.BACK
	# wall avoidance: sweep a small sphere from the focus toward the desired spot
	var want := dist
	var space := get_world_3d().direct_space_state
	var steps := 8
	for i in range(1, steps + 1):
		var d := dist * float(i) / steps
		_q.transform = Transform3D(Basis(), _focus + dir * d)
		if not space.intersect_shape(_q, 1).is_empty():
			want = max(0.6, dist * float(i - 1) / steps)
			break
	# thin walls (the bag's plastic, paper) can slip between the sphere samples: a ray catches them
	var rq := PhysicsRayQueryParameters3D.create(_focus, _focus + dir * dist, _q.collision_mask)
	rq.hit_back_faces = true
	var hit := space.intersect_ray(rq)
	if not hit.is_empty(): want = minf(want, maxf(0.6, _focus.distance_to(hit.position) - 0.3))
	_len = want if want < _len else lerp(_len, want, 1.0 - exp(-3.0 * dt))
	var free_pos := _focus + dir * _len
	var free_look := _focus
	var p := free_pos; var l := free_look
	if cine == "side":
		p = target.global_position + side_n * side_dist + Vector3.UP * 1.6
		l = target.global_position + Vector3.UP * 0.6
	elif cine == "fixed":
		p = cine_pos; l = cine_look
	elif cine == "watch":
		# a camera that stays outside (above) a container and keeps the hero in view: cine_pos is the offset
		# from the hero; if the rim hides him, the offset tilts toward the vertical until the view is clear
		var org := target.global_position + Vector3.UP * 0.5
		var off := cine_pos
		var horiz := Vector2(off.x, off.z).length(); var reach := off.length()
		var ang := atan2(off.y, horiz)
		for i in 8:
			var o := Vector3(off.x, 0, off.z).normalized() * cos(ang) * reach + Vector3.UP * sin(ang) * reach
			var rq2 := PhysicsRayQueryParameters3D.create(org, org + o, _q.collision_mask)
			rq2.hit_back_faces = true
			if space.intersect_ray(rq2).is_empty(): off = o; break
			ang = minf(ang + 0.12, 1.45); off = o
		_watch = off if _watch == Vector3.ZERO else _watch.lerp(off, 1.0 - exp(-4.0 * dt))
		p = org + _watch
		l = org + Vector3.UP * 0.1
	elif cine == "chase":
		# like fixed, but pulled in toward the look point if walls are in the way
		# sweep from the slime outward, so the slime always stays between camera and look point
		l = cine_look
		var org := target.global_position + Vector3.UP * 0.8
		var cdir := cine_pos - org
		var full := cdir.length()
		cdir = cdir / maxf(full, 0.001)
		var keep := full
		for i in range(1, 11):
			var d := full * float(i) / 10.0
			_q.transform = Transform3D(Basis(), org + cdir * d)
			if not space.intersect_shape(_q, 1).is_empty():
				keep = maxf(1.2, full * float(i - 1) / 10.0)
				break
		_clen = keep if keep < _clen else lerpf(_clen, keep, 1.0 - exp(-2.5 * dt))
		p = org + cdir * minf(_clen, full)
	var k := smoothstep(0.0, 1.0, _blend)
	var cp := free_pos.lerp(p, k)
	var cl := free_look.lerp(l, k)
	# never inside a big creature (the Dust Lord's fur reaches past his collision sphere)
	for b in get_tree().get_nodes_in_group("cam_block"):
		if not b.has_method("cam_block") or not b.is_visible_in_tree(): continue
		var cb: Array = b.cam_block()
		var off: Vector3 = cp - cb[0]
		if off.length() < cb[1]:
			var away := off.normalized() if off.length() > 0.01 else Vector3.UP
			cp = cb[0] + away * cb[1]
	global_position = cp
	if cp.distance_to(cl) > 0.01:
		look_at(cl, Vector3.UP)
	# shake
	_trauma = max(0.0, _trauma - dt * 1.5)
	var t := _trauma * _trauma
	cam.position = Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * t * 0.25
	cam.rotation.z = randf_range(-1, 1) * t * 0.04
