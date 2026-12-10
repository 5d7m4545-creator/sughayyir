class_name TouchPad
extends Control
## Floating joystick (left half), camera drag (right half) and action buttons, all multi-touch.
## Sizes follow the "button size" setting; "left hand" mirrors the layout.

var buttons := [
	{"id": "jump", "action": "jump", "label": "قفز", "at": Vector2(-0.085, -0.16), "r": 78.0, "col": Color("2fe0b8")},
	{"id": "throw", "action": "throw", "label": "رمي", "at": Vector2(-0.21, -0.12), "r": 60.0, "col": Color("ffb347")},
	{"id": "power", "action": "power", "label": "قوة", "at": Vector2(-0.075, -0.38), "r": 52.0, "col": Color("b388ff")},
	{"id": "interact", "action": "interact", "label": "تفاعل", "at": Vector2(-0.2, -0.33), "r": 50.0, "col": Color("ff7eb6")},
]
var visible_ids := {"jump": true, "throw": true, "power": false, "interact": false}
var locked_ids := {}
var _joy_id := -1
var _joy_origin := Vector2.ZERO
var _joy_pos := Vector2.ZERO
var _look_id := -1
var _look_last := Vector2.ZERO
var _btn_touch := {}   # touch index -> button id
var _pressed := {}
var font: Font

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	font = load("res://assets/fonts/NotoKufiArabic-Bold.ttf")
	Game.settings_changed.connect(queue_redraw)

func _btn_center(b: Dictionary) -> Vector2:
	var sz := get_viewport_rect().size
	var at: Vector2 = b.at
	var x := sz.x + at.x * sz.x
	if Game.settings.left_hand: x = -at.x * sz.x
	return Vector2(x, sz.y + at.y * sz.y)

func _btn_r(b: Dictionary) -> float:
	return float(b.r) * float(Game.settings.button_scale) * get_viewport_rect().size.y / 720.0

func _hit_button(p: Vector2) -> String:
	for b in buttons:
		if visible_ids.get(b.id, false) and p.distance_to(_btn_center(b)) < _btn_r(b) * 1.15:
			return b.id
	return ""

func _on_joy_side(p: Vector2) -> bool:
	var half := get_viewport_rect().size.x * 0.5
	return p.x > half if Game.settings.left_hand else p.x < half

func _input(e: InputEvent) -> void:
	if not is_visible_in_tree(): return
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
			var r := 90.0 * get_viewport_rect().size.y / 720.0
			var d: Vector2 = (_joy_pos - _joy_origin)
			if d.length() > r:
				_joy_origin = _joy_pos - d.normalized() * r  # the stick follows the thumb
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
	if down: Game.vibrate(10)
	queue_redraw()

func set_button(id: String, show: bool, label := "") -> void:
	visible_ids[id] = show
	if label != "":
		for b in buttons:
			if b.id == id: b.label = label
	queue_redraw()

func release_all() -> void:
	for id in _pressed.keys():
		if _pressed[id]: _press(id, false)
	_btn_touch.clear(); _joy_id = -1; _look_id = -1; Game.touch_move = Vector2.ZERO

func _draw() -> void:
	if _joy_id != -1:
		var r := 90.0 * get_viewport_rect().size.y / 720.0
		draw_circle(_joy_origin, r, Color(1, 1, 1, 0.12))
		draw_arc(_joy_origin, r, 0, TAU, 48, Color(1, 1, 1, 0.35), 3.0)
		draw_circle(_joy_origin + (_joy_pos - _joy_origin).limit_length(r), r * 0.42, Color(0.2, 0.9, 0.75, 0.75))
	for b in buttons:
		if not visible_ids.get(b.id, false): continue
		var c := _btn_center(b); var r := _btn_r(b)
		var col: Color = b.col
		var down: bool = _pressed.get(b.id, false)
		if locked_ids.get(b.id, false): col = Color(0.45, 0.45, 0.5)
		draw_circle(c + Vector2(0, 5), r, Color(0, 0, 0, 0.25))
		draw_circle(c, r * (0.92 if down else 1.0), Color(col, 0.82 if down else 0.62))
		draw_arc(c, r, 0, TAU, 40, Color(1, 1, 1, 0.7), 3.0)
		var fs := int(r * 0.42)
		var txt: String = b.label if not locked_ids.get(b.id, false) else "🔒"
		var w := font.get_string_size(txt, HORIZONTAL_ALIGNMENT_CENTER, -1, fs).x
		draw_string(font, c + Vector2(-w / 2, fs * 0.35), txt, HORIZONTAL_ALIGNMENT_CENTER, -1, fs, Color.WHITE)
