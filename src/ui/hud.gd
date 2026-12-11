class_name Hud
extends CanvasLayer
## In-game HUD: size meter, secrets, boss bar, toasts, story subtitles, hints, title cards, pause menu.

signal pause_requested

var root: Control
var size_bar: ProgressBar
var size_lbl: Label
var secret_lbl: Label
var boss_box: VBoxContainer
var boss_bar: ProgressBar
var boss_name: Label
var toast_lbl: Label
var sub_lbl: Label
var hint_lbl: Label
var card: Label
var card_sub: Label
var fade_rect: ColorRect
var touch: TouchPad
var hearts: HeartsBar
var size_box: Control
var eye_rect: ColorRect
var buttons_lbl: Label
var _toast_t := 0.0
var _sub_t := 0.0
var _card_t := 0.0
var _hint_t := 0.0

func _ready() -> void:
	layer = 10
	add_to_group("hud")
	# the touch layer works in viewport pixels, so it sits at the origin; everything else lives in the notch-safe root
	touch = TouchPad.new(); add_child(touch)
	root = Control.new(); root.set_anchors_preset(Control.PRESET_FULL_RECT); root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = UiTheme.make()
	add_child(root)
	get_viewport().size_changed.connect(_apply_safe_area); _apply_safe_area.call_deferred()
	# size meter (top right, RTL)
	var box := PanelContainer.new(); box.position = Vector2(-330, 18); box.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	box.offset_left = -340; box.offset_right = -20; box.offset_top = 16; box.offset_bottom = 84
	root.add_child(box); size_box = box; box.visible = false
	hearts = HeartsBar.new(); hearts.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	hearts.offset_left = -360; hearts.offset_right = -24; hearts.offset_top = 16; hearts.offset_bottom = 70
	hearts.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(hearts); hearts.set_value(12, 12)
	# buttons (currency) under the hearts: a drawn sewing button + the count
	var bb := HBoxContainer.new(); bb.set_anchors_preset(Control.PRESET_TOP_RIGHT); bb.alignment = BoxContainer.ALIGNMENT_END   # (an RTL box would mirror its anchors to the left)
	bb.offset_left = -220; bb.offset_right = -28; bb.offset_top = 72; bb.offset_bottom = 112; bb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(bb)
	var icon := Control.new(); icon.custom_minimum_size = Vector2(34, 34); icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	icon.draw.connect(func():
		var c := Vector2(17, 17)
		icon.draw_circle(c, 16, Color("1b1424")); icon.draw_circle(c, 14, Color("e8b830")); icon.draw_circle(c, 10, Color("f6c945"))
		for o in [Vector2(-4, -4), Vector2(4, -4), Vector2(-4, 4), Vector2(4, 4)]: icon.draw_circle(c + o, 2.2, Color("6b4a10")))
	buttons_lbl = _label("0", 26); bb.add_child(buttons_lbl)
	bb.add_child(icon)    # icon at the right edge, count to its left (reads right-to-left)
	var hb := HBoxContainer.new(); hb.layout_direction = Control.LAYOUT_DIRECTION_RTL; box.add_child(hb)
	size_lbl = _label("حجم", 22); hb.add_child(size_lbl)
	size_bar = ProgressBar.new(); size_bar.min_value = 0.4; size_bar.max_value = 1.6; size_bar.show_percentage = false
	size_bar.custom_minimum_size = Vector2(200, 26); size_bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var fill := StyleBoxFlat.new(); fill.bg_color = Color("2fe0b8"); fill.set_corner_radius_all(12)
	var bg := StyleBoxFlat.new(); bg.bg_color = Color(0, 0, 0, 0.35); bg.set_corner_radius_all(12)
	size_bar.add_theme_stylebox_override("fill", fill); size_bar.add_theme_stylebox_override("background", bg)
	size_bar.fill_mode = ProgressBar.FILL_END_TO_BEGIN
	hb.add_child(size_bar)
	secret_lbl = _label("", 22); secret_lbl.position = Vector2(24, 20); root.add_child(secret_lbl)
	# pause button (top-left)
	var pb := Button.new(); pb.text = "⏸"; pb.custom_minimum_size = Vector2(64, 64)
	pb.set_anchors_preset(Control.PRESET_TOP_LEFT); pb.position = Vector2(20, 70)
	pb.pressed.connect(func(): pause_requested.emit())
	root.add_child(pb)
	# boss bar
	boss_box = VBoxContainer.new(); boss_box.set_anchors_preset(Control.PRESET_CENTER_TOP)
	boss_box.offset_left = -300; boss_box.offset_right = 300; boss_box.offset_top = 14; boss_box.visible = false
	root.add_child(boss_box)
	boss_name = _label("", 26); boss_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; boss_box.add_child(boss_name)
	boss_bar = ProgressBar.new(); boss_bar.show_percentage = false; boss_bar.custom_minimum_size = Vector2(600, 20)
	var bf := StyleBoxFlat.new(); bf.bg_color = Color("ff4d6d"); bf.set_corner_radius_all(10)
	boss_bar.add_theme_stylebox_override("fill", bf); boss_bar.add_theme_stylebox_override("background", bg)
	boss_box.add_child(boss_bar)
	# texts
	# texts stay in bands at the top/bottom edges so they never cover the play area (CLAUDE.md)
	toast_lbl = _center_label(28, 0.2); sub_lbl = _center_label(23, 0.915); hint_lbl = _center_label(21, 0.075)
	hint_lbl.add_theme_color_override("font_color", Color("ffe08a"))
	hint_lbl.offset_left = 380; hint_lbl.offset_right = -380; hint_lbl.offset_top = -30; hint_lbl.offset_bottom = 30
	sub_lbl.offset_left = 330; sub_lbl.offset_right = -400; sub_lbl.offset_top = -34; sub_lbl.offset_bottom = 34
	toast_lbl.offset_left = 330; toast_lbl.offset_right = -330
	card = _center_label(64, 0.36); card_sub = _center_label(30, 0.47)
	# first-person eyes opening in the intro (one button-eye, then the other)
	eye_rect = ColorRect.new(); eye_rect.set_anchors_preset(Control.PRESET_FULL_RECT); eye_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var em := ShaderMaterial.new(); em.shader = load("res://src/ui/eyes.gdshader"); eye_rect.material = em; eye_rect.visible = false
	add_child(eye_rect)
	fade_rect = ColorRect.new(); fade_rect.color = Color(0, 0, 0, 0); fade_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(fade_rect)

## the layout editor draws its own copy of the buttons; hide ours meanwhile (keeps `visible` logic untouched)
func hide_touch(on: bool) -> void:
	touch.modulate.a = 0.0 if on else 1.0

## keep hearts, hints and the pause button out of the notch / rounded corners (addendum 1 (ج))
func _apply_safe_area() -> void:
	var vp := get_viewport().get_visible_rect().size
	var sr := touch.safe_rect()
	root.offset_left = sr.position.x; root.offset_top = sr.position.y
	root.offset_right = sr.end.x - vp.x; root.offset_bottom = sr.end.y - vp.y

func _label(t: String, fs: int) -> Label:
	var l := Label.new(); l.text = t; l.add_theme_font_size_override("font_size", fs)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8)); l.add_theme_constant_override("outline_size", 8)
	return l

func _center_label(fs: int, y: float) -> Label:
	var l := _label("", fs)
	l.set_anchors_preset(Control.PRESET_FULL_RECT); l.anchor_top = y; l.anchor_bottom = y; l.offset_top = -50; l.offset_bottom = 50
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.offset_left = 140; l.offset_right = -140
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE; l.modulate.a = 0.0
	root.add_child(l)
	return l

func set_size(s: float) -> void:
	size_bar.value = s
	var st := size_bar.get_theme_stylebox("fill") as StyleBoxFlat
	st.bg_color = Color("ff6b6b") if s < 0.6 else (Color("7cf5d9") if s >= 1.25 else Color("2fe0b8"))
	size_lbl.text = "كبير" if s >= 1.25 else ("صغير" if s <= 0.7 else "حجم")

func set_buttons(n: int) -> void:
	buttons_lbl.text = str(n)

func set_secrets(n: int, total: int) -> void:
	secret_lbl.text = "📜 %d / %d" % [n, total]

func toast(t: String, time := 2.2) -> void:
	toast_lbl.text = t; _toast_t = time

func say(t: String, time := 3.2) -> void:
	sub_lbl.text = t; _sub_t = time

func hint(t: String, time := 5.0) -> void:
	if not Game.settings.hints: return
	hint_lbl.text = "💡 " + t; _hint_t = time

func title_card(t: String, sub := "", time := 3.0) -> void:
	card.text = t; card_sub.text = sub; _card_t = time

func boss(show: bool, name := "", frac := 1.0) -> void:
	boss_box.visible = show
	var hy := 0.185 if show else 0.075   # keep the hint clear of the boss name/bar
	hint_lbl.anchor_top = hy; hint_lbl.anchor_bottom = hy
	var ty := 0.26 if show else 0.2      # and the toast clear of the hint
	toast_lbl.anchor_top = ty; toast_lbl.anchor_bottom = ty
	if name != "": boss_name.text = name
	boss_bar.value = frac * 100.0

func fade_to(a: float, t := 0.6) -> void:
	var tw := create_tween(); tw.tween_property(fade_rect, "color:a", a, t)

func _process(dt: float) -> void:
	for pair in [[toast_lbl, "_toast_t"], [sub_lbl, "_sub_t"], [hint_lbl, "_hint_t"], [card, "_card_t"]]:
		var l: Label = pair[0]; var key: String = pair[1]
		var v: float = get(key) - dt
		set(key, v)
		l.modulate.a = clamp(v * 3.0, 0.0, 1.0)
	card_sub.modulate.a = card.modulate.a

func set_hearts(q: int, max_q: int) -> void:
	hearts.set_value(q, max_q)

## 1 = the red button eye opens (half the picture), 2 = the teal one too (wobble, then steady), 0 = done
func eye_open(stage: int) -> void:
	var m: ShaderMaterial = eye_rect.material
	eye_rect.visible = stage > 0
	fade_rect.color.a = 0.0
	var tw := create_tween()
	if stage == 1:
		m.set_shader_parameter("left", 0.0); m.set_shader_parameter("right", 0.0); m.set_shader_parameter("wobble", 0.0)
		tw.tween_method(func(v): m.set_shader_parameter("left", v), 0.0, 1.0, 0.8)
	elif stage == 2:
		tw.tween_method(func(v): m.set_shader_parameter("right", v), 0.0, 1.0, 0.6)
		tw.tween_method(func(v): m.set_shader_parameter("wobble", v), 1.0, 0.0, 1.6)
		tw.tween_callback(func(): eye_rect.visible = false)
