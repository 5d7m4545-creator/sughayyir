class_name TouchPad
extends Control
## On-screen controls as real stationery (addendum 1 (ج)): jump = blue pen cap, attack = red sewing button
## with a pencil, shield = red bottle cap with a star (a swoosh = dodge until the shield is earned),
## transform = ruled paper with a crane, interact = yellow sticky note, joystick = paper disc + button knob.
## Multi-touch: floating joystick on the left half, camera drag on the right half. A press shrinks the
## button, buzzes and rustles paper. Stays inside the notch-safe area. `editing` = the layout editor
## (drag any button, saved to Game.settings.layout as screen fractions).

signal edit_done

const TEX := {
	"jump": "res://assets/ui/btn_jump.png", "attack": "res://assets/ui/btn_attack.png",
	"shield": "res://assets/ui/btn_shield.png", "dodge": "res://assets/ui/btn_dodge.png",
	"power": "res://assets/ui/btn_transform.png", "interact": "res://assets/ui/btn_interact.png",
	"joy": "res://assets/ui/joy_base.png", "knob": "res://assets/ui/joy_knob.png",
}
const JOY_R := 100.0
## at = default centre as a fraction of the safe area, measured from its bottom-right corner
var buttons := [
	{"id": "jump", "action": "jump", "label": "قفز", "at": Vector2(-0.085, -0.17), "r": 84.0},
	{"id": "attack", "action": "attack", "label": "هجوم", "at": Vector2(-0.2, -0.12), "r": 70.0},
	{"id": "shield", "action": "shield", "label": "درع", "at": Vector2(-0.07, -0.42), "r": 60.0},
	{"id": "power", "action": "power", "label": "تحوّل", "at": Vector2(-0.18, -0.36), "r": 56.0},
	{"id": "interact", "action": "interact", "label": "تفاعل", "at": Vector2(-0.3, -0.27), "r": 54.0},
]
var visible_ids := {"jump": true, "attack": true, "shield": true, "power": false, "interact": false}
var locked_ids := {}
var has_shield := false            # false → the shield button shows the dodge swoosh
var editing := false
var _tex := {}
var _joy_id := -1
var _joy_origin := Vector2.ZERO
var _joy_pos := Vector2.ZERO
var _look_id := -1
var _look_last := Vector2.ZERO
var _btn_touch := {}   # touch index -> button id
var _pressed := {}
var _squash := {}      # id -> current scale (springs back to 1 after a press)
var _drag_id := ""     # editor: the button being moved
var _drag_touch := -2
var font: Font

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	font = load("res://assets/fonts/Lalezar-Regular.ttf")
	for k in TEX: _tex[k] = load(TEX[k])
	Game.settings_changed.connect(queue_redraw)
	get_viewport().size_changed.connect(queue_redraw)

# ───────────────────────── geometry ─────────────────────────
## the notch-safe rectangle in viewport pixels (whole viewport on desktop)
func safe_rect() -> Rect2:
	var vp := get_viewport_rect()
	if not OS.has_feature("mobile"): return vp
	var win := Vector2(DisplayServer.window_get_size())
	var sa := Rect2(DisplayServer.get_display_safe_area())
	if win.x <= 0 or sa.size.x <= 0: return vp
	var k := vp.size / win
	var r := Rect2(sa.position * k, sa.size * k).intersection(vp)
	return r if r.size.x > vp.size.x * 0.5 else vp

func _btn_center(b: Dictionary) -> Vector2:
	var sr := safe_rect()
	var lay: Dictionary = Game.settings.get("layout", {})
	if lay.has(b.id) and lay[b.id] is Array and lay[b.id].size() == 2:
		var f := Vector2(float(lay[b.id][0]), float(lay[b.id][1]))
		if Game.settings.left_hand: f.x = 1.0 - f.x
		return sr.position + f * sr.size
	var at: Vector2 = b.at
	var x := sr.end.x + at.x * sr.size.y * 2.1667   # x offsets are authored for 2.1667:1 (1560×720)
	if Game.settings.left_hand: x = sr.position.x - at.x * sr.size.y * 2.1667
	return Vector2(x, sr.end.y + at.y * sr.size.y)

func _btn_r(b: Dictionary) -> float:
	return float(b.r) * float(Game.settings.button_scale) * get_viewport_rect().size.y / 720.0

func _shown(id: String) -> bool:
	return editing or visible_ids.get(id, false)

func _hit_button(p: Vector2) -> String:
	var best := ""; var bd := INF
	for b in buttons:
		if not _shown(b.id): continue
		var d := p.distance_to(_btn_center(b))
		if d < _btn_r(b) * 1.15 and d < bd: best = b.id; bd = d
	return best

func _on_joy_side(p: Vector2) -> bool:
	var half := get_viewport_rect().size.x * 0.5
	return p.x > half if Game.settings.left_hand else p.x < half

func _joy_r() -> float:
	return JOY_R * get_viewport_rect().size.y / 720.0

func _joy_home() -> Vector2:
	var sr := safe_rect(); var r := _joy_r()
	var x := sr.position.x + r * 1.7
	if Game.settings.left_hand: x = sr.end.x - r * 1.7
	return Vector2(x, sr.end.y - r * 1.6)

# ───────────────────────── input ─────────────────────────
func _input(e: InputEvent) -> void:
	if not is_visible_in_tree(): return
	if editing: _edit_input(e); return
	if e is InputEventScreenTouch:
		if e.pressed:
			var b := _hit_button(e.position)
			if b != "":
				_btn_touch[e.index] = b; _press(b, true); accept_event(); return
			if _on_joy_side(e.position) and _joy_id == -1:
				_joy_id = e.index; _joy_origin = e.position; _joy_pos = e.position; queue_redraw(); return
			if _look_id == -1:
				_look_id = e.index; _look_last = e.position; return
		else:
			if _btn_touch.has(e.index):
				_press(_btn_touch[e.index], false); _btn_touch.erase(e.index)
			if e.index == _joy_id:
				_joy_id = -1; Game.touch_move = Vector2.ZERO; queue_redraw()
			if e.index == _look_id:
				_look_id = -1
	elif e is InputEventScreenDrag:
		if e.index == _joy_id:
			_joy_pos = e.position
			var r := _joy_r()
			var d: Vector2 = (_joy_pos - _joy_origin)
			if d.length() > r:
				_joy_origin = _joy_pos - d.normalized() * r  # the disc follows the thumb
			Game.touch_move = (_joy_pos - _joy_origin) / r
			queue_redraw()
		elif e.index == _look_id:
			Game.touch_look += (e.position - _look_last) * 1.2
			_look_last = e.position

func _press(id: String, down: bool) -> void:
	if locked_ids.get(id, false):
		if down:
			Game.sfx("warn")
			get_tree().call_group("hud", "toast", "هذي القوة تنفتح في فصل جاي 🔒")
		return
	for b in buttons:
		if b.id == id:
			if down: Input.action_press(b.action)
			else: Input.action_release(b.action)
	_pressed[id] = down
	if down:
		_squash[id] = 0.82
		Game.vibrate(12)
		Game.sfx("paper", 1.6 + randf() * 0.4)
	queue_redraw()

func set_button(id: String, show: bool, label := "") -> void:
	visible_ids[id] = show
	if label != "":
		for b in buttons:
			if b.id == id: b.label = label
	queue_redraw()

## gear decides which stationery is on screen: transform needs a fold (ball/flat), the cap is a shield only once earned
func sync_gear(gear: Dictionary) -> void:
	has_shield = gear.get("shield", false)
	visible_ids["power"] = gear.get("ball", false) or gear.get("flat", false)
	queue_redraw()

func release_all() -> void:
	for id in _pressed.keys():
		if _pressed[id]: _press(id, false)
	_btn_touch.clear(); _joy_id = -1; _look_id = -1; Game.touch_move = Vector2.ZERO

func _process(dt: float) -> void:
	var busy := false
	for id in _squash.keys():
		var target := 0.9 if _pressed.get(id, false) else 1.0
		_squash[id] = move_toward(_squash[id], target, dt * 2.2)
		if absf(_squash[id] - 1.0) > 0.001: busy = true
	if busy: queue_redraw()

# ───────────────────────── layout editor ─────────────────────────
func _edit_input(e: InputEvent) -> void:
	var pos := Vector2.ZERO; var idx := -2; var down := false; var up := false; var drag := false
	if e is InputEventScreenTouch:
		pos = e.position; idx = e.index; down = e.pressed; up = not e.pressed
	elif e is InputEventScreenDrag:
		pos = e.position; idx = e.index; drag = true
	elif e is InputEventMouseButton and e.device != InputEvent.DEVICE_ID_EMULATION and e.button_index == MOUSE_BUTTON_LEFT:
		pos = e.position; idx = -1; down = e.pressed; up = not e.pressed
	elif e is InputEventMouseMotion and e.device != InputEvent.DEVICE_ID_EMULATION:
		pos = e.position; idx = -1; drag = true
	else: return
	if down and _drag_id == "":
		_drag_id = _hit_button(pos); _drag_touch = idx
		if _drag_id != "": _squash[_drag_id] = 0.85; Game.sfx("paper", 1.8); accept_event()
	elif drag and idx == _drag_touch and _drag_id != "":
		_place(_drag_id, pos); accept_event()
	elif up and idx == _drag_touch and _drag_id != "":
		_drag_id = ""; Game.vibrate(8); accept_event()

func _place(id: String, pos: Vector2) -> void:
	var sr := safe_rect()
	var b: Dictionary = {}
	for x in buttons: if x.id == id: b = x
	var r := _btn_r(b)
	pos = pos.clamp(sr.position + Vector2(r, r), sr.end - Vector2(r, r))
	var f := (pos - sr.position) / sr.size
	if Game.settings.left_hand: f.x = 1.0 - f.x
	var lay: Dictionary = Game.settings.get("layout", {}).duplicate()
	lay[id] = [snappedf(f.x, 0.001), snappedf(f.y, 0.001)]
	Game.settings["layout"] = lay
	queue_redraw()

func finish_edit(save := true) -> void:
	editing = false; _drag_id = ""
	if save: Game.set_setting("layout", Game.settings.get("layout", {}))
	edit_done.emit(); queue_redraw()

func reset_layout() -> void:
	Game.settings["layout"] = {}; queue_redraw()

# ───────────────────────── drawing ─────────────────────────
func _draw() -> void:
	var r := _joy_r()
	if _joy_id != -1:
		draw_texture_rect(_tex.joy, Rect2(_joy_origin - Vector2(r, r) * 1.25, Vector2(r, r) * 2.5), false)
		var kp := _joy_origin + (_joy_pos - _joy_origin).limit_length(r)
		draw_texture_rect(_tex.knob, Rect2(kp - Vector2(r, r) * 0.8, Vector2(r, r) * 1.6), false)
	elif not editing:
		var h := _joy_home()   # resting hint: a faint disc where the thumb usually lands
		draw_texture_rect(_tex.joy, Rect2(h - Vector2(r, r) * 1.25, Vector2(r, r) * 2.5), false, Color(1, 1, 1, 0.35))
		draw_texture_rect(_tex.knob, Rect2(h - Vector2(r, r) * 0.8, Vector2(r, r) * 1.6), false, Color(1, 1, 1, 0.45))
	for b in buttons:
		if not _shown(b.id): continue
		var c := _btn_center(b); var br := _btn_r(b) * float(_squash.get(b.id, 1.0))
		var key: String = b.id
		if key == "shield" and not has_shield and not editing: key = "dodge"
		var col := Color(1, 1, 1, 0.92 if _pressed.get(b.id, false) else 0.8)
		if locked_ids.get(b.id, false): col = Color(0.5, 0.5, 0.55, 0.7)
		var half := br * 1.28   # textures carry a soft shadow margin around the object
		draw_texture_rect(_tex[key], Rect2(c - Vector2(half, half), Vector2(half, half) * 2.0), false, col)
		if editing:
			draw_arc(c, br * 1.12, 0, TAU, 48, Color(1, 0.85, 0.3, 0.9 if b.id == _drag_id else 0.5), 4.0)
			var fs := int(26 * get_viewport_rect().size.y / 720.0)
			var w := font.get_string_size(b.label, HORIZONTAL_ALIGNMENT_CENTER, -1, fs).x
			draw_string_outline(font, c + Vector2(-w / 2, br + fs * 1.1), b.label, HORIZONTAL_ALIGNMENT_CENTER, -1, fs, 8, Color(0.12, 0.05, 0.12))
			draw_string(font, c + Vector2(-w / 2, br + fs * 1.1), b.label, HORIZONTAL_ALIGNMENT_CENTER, -1, fs, Color("fff3e0"))
		elif locked_ids.get(b.id, false):
			var fs2 := int(br * 0.6)
			draw_string(font, c + Vector2(-fs2 * 0.5, fs2 * 0.35), "🔒", HORIZONTAL_ALIGNMENT_CENTER, -1, fs2, Color.WHITE)
	if editing:
		var h2 := _joy_home()
		draw_texture_rect(_tex.joy, Rect2(h2 - Vector2(r, r) * 1.25, Vector2(r, r) * 2.5), false, Color(1, 1, 1, 0.5))
