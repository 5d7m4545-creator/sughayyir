class_name Menus
extends CanvasLayer
## Title, chapters, settings and pause screens (Arabic, RTL, landscape).

signal start_new
signal continue_game
signal open_chapter(i: int)
signal resume
signal restart_checkpoint
signal to_title
signal edit_layout

var root: Control
var panel: Control
var _back: Callable

func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	root = Control.new(); root.set_anchors_preset(Control.PRESET_FULL_RECT); root.theme = UiTheme.make()
	root.layout_direction = Control.LAYOUT_DIRECTION_RTL
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)

func clear() -> void:
	if panel: panel.queue_free(); panel = null

func _btn(parent: Node, text: String, cb: Callable, enabled := true) -> Button:
	var b := Button.new(); b.text = text; b.custom_minimum_size = Vector2(360, 76); b.disabled = not enabled
	b.pressed.connect(func(): Game.sfx("click"); cb.call())
	parent.add_child(b)
	return b

func _lbl(parent: Node, text: String, fs := 28, col := Color("fff3e0")) -> Label:
	var l := Label.new(); l.text = text; l.add_theme_font_size_override("font_size", fs); l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_outline_color", Color(0.15, 0.05, 0.12)); l.add_theme_constant_override("outline_size", 10)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	parent.add_child(l)
	return l

# ───────────────────────── title ─────────────────────────
func show_title() -> void:
	clear()
	panel = Control.new(); panel.set_anchors_preset(Control.PRESET_FULL_RECT); panel.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(panel)
	var name_l := _lbl(panel, "صُغير", 150, Color("7cf5d9"))
	name_l.set_anchors_preset(Control.PRESET_CENTER_LEFT); name_l.anchor_left = 0.06; name_l.anchor_right = 0.46
	name_l.anchor_top = 0.04; name_l.anchor_bottom = 0.42; name_l.offset_left = 0; name_l.offset_right = 0
	name_l.offset_top = 0; name_l.offset_bottom = 0
	name_l.add_theme_constant_override("outline_size", 26)
	var tag := _lbl(panel, "ورقة صغيرة… في غرفة كبيرة", 30)
	tag.anchor_left = 0.06; tag.anchor_right = 0.46; tag.anchor_top = 0.42; tag.anchor_bottom = 0.5
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 16)
	v.anchor_left = 0.08; v.anchor_right = 0.44; v.anchor_top = 0.52; v.anchor_bottom = 0.95
	panel.add_child(v)
	var has_save: bool = Game.data.intro_seen
	if has_save:
		_btn(v, "متابعة ▶", func(): continue_game.emit())
		_btn(v, "بداية جديدة", func(): _confirm("تبي تبدأ من جديد؟ بينمسح تقدمك.", func(): start_new.emit()))
	else:
		_btn(v, "ابدأ ▶", func(): start_new.emit())
	_btn(v, "الفصول 📜", show_chapters)
	_btn(v, "الإعدادات ⚙", func(): show_settings(show_title))

func _confirm(q: String, yes: Callable) -> void:
	clear()
	panel = CenterContainer.new(); panel.set_anchors_preset(Control.PRESET_FULL_RECT); root.add_child(panel)
	var pc := PanelContainer.new(); panel.add_child(pc)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 18); pc.add_child(v)
	_lbl(v, q, 32)
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 18); v.add_child(h)
	_btn(h, "إيه", yes).custom_minimum_size = Vector2(220, 70)
	_btn(h, "لا", show_title).custom_minimum_size = Vector2(220, 70)

# ───────────────────────── chapters (papers) ─────────────────────────
func show_chapters() -> void:
	clear()
	panel = CenterContainer.new(); panel.set_anchors_preset(Control.PRESET_FULL_RECT); root.add_child(panel)
	var pc := PanelContainer.new(); panel.add_child(pc)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 12); pc.add_child(v)
	_lbl(v, "أوراق الكيس", 40, Color("ffb347"))
	_lbl(v, "تفتح ورقة وحدة بس، ولازم تخلص مهمتها قبل اللي بعدها.", 22)
	var g := GridContainer.new(); g.columns = 3; g.add_theme_constant_override("h_separation", 14); g.add_theme_constant_override("v_separation", 14); v.add_child(g)
	var done := int(Game.data.chapters_done)
	for i in Game.CHAPTER_COUNT:
		var state := "✅" if i < done else ("📜" if i == done else "🔒")
		var avail := i == done and i < 1  # stage 1: only the first paper is built
		var b := Button.new(); b.text = "%s %d. %s" % [state, i + 1, Game.CHAPTER_NAMES[i]]; b.custom_minimum_size = Vector2(300, 80)
		b.disabled = not (avail or i < done)
		if i >= 1: b.tooltip_text = "قريباً"
		var idx := i
		b.pressed.connect(func(): Game.sfx("paper"); open_chapter.emit(idx))
		g.add_child(b)
	_btn(v, "رجوع", show_title)

# ───────────────────────── settings ─────────────────────────
func show_settings(back: Callable) -> void:
	clear(); _back = back
	panel = CenterContainer.new(); panel.set_anchors_preset(Control.PRESET_FULL_RECT); root.add_child(panel)
	var pc := PanelContainer.new(); pc.custom_minimum_size = Vector2(900, 0); panel.add_child(pc)
	var sc := ScrollContainer.new(); sc.custom_minimum_size = Vector2(880, 560); sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; pc.add_child(sc)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 10); v.size_flags_horizontal = Control.SIZE_EXPAND_FILL; sc.add_child(v)
	_lbl(v, "الإعدادات", 40, Color("ffb347"))
	var s: Dictionary = Game.settings
	_choice(v, "الجودة", ["خفيفة", "وسط", "عالية", "تلقائي"], ["low", "mid", "high", "auto"], s.quality, "quality")
	_choice(v, "الإطارات", ["30", "60", "90", "120"], [30, 60, 90, 120], int(s.fps), "fps")
	_slider(v, "الموسيقى", "music", 0.0, 1.0)
	_slider(v, "المؤثرات", "sfx", 0.0, 1.0)
	_slider(v, "حجم الأزرار", "button_scale", 0.7, 1.4)
	_slider(v, "حساسية الكاميرا", "cam_sens", 0.4, 2.0)
	_toggle(v, "وضع اليد اليسرى", "left_hand")
	_toggle(v, "الاهتزاز", "vibration")
	_toggle(v, "التلميحات", "hints")
	var tools := HBoxContainer.new(); tools.add_theme_constant_override("separation", 16); tools.alignment = BoxContainer.ALIGNMENT_CENTER; v.add_child(tools)
	var prev := _back
	_btn(tools, "ترتيب الأزرار ✋", func(): edit_layout.emit(); show_layout_editor(func(): show_settings(prev))).custom_minimum_size = Vector2(300, 70)
	var cp := _btn(tools, "نسخ سجل الأخطاء 📋", func(): pass)
	cp.custom_minimum_size = Vector2(300, 70)
	cp.pressed.connect(func(): Game.copy_error_log(); cp.text = "انْسخ ✓ الصقه لنا")
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 16); h.alignment = BoxContainer.ALIGNMENT_CENTER; v.add_child(h)
	_btn(h, "رجوع", func(): _back.call()).custom_minimum_size = Vector2(260, 70)
	var wipe := _btn(h, "مسح التقدم", func(): pass)
	wipe.custom_minimum_size = Vector2(260, 70)
	wipe.add_theme_stylebox_override("normal", _red())
	var armed := [false]
	wipe.pressed.connect(func():
		if armed[0]:
			Game.wipe_progress(); wipe.text = "انمسح ✓"; wipe.disabled = true
		else:
			armed[0] = true; wipe.text = "متأكد؟ اضغط مرة ثانية")

# ───────────────────────── touch-layout editor ─────────────────────────
## drag the stationery buttons where your thumbs like them; saved in settings.layout (screen fractions)
func show_layout_editor(back: Callable) -> void:
	clear()
	panel = Control.new(); panel.set_anchors_preset(Control.PRESET_FULL_RECT); panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.layout_direction = Control.LAYOUT_DIRECTION_LTR; root.add_child(panel)
	var dim := ColorRect.new(); dim.color = Color(0.08, 0.05, 0.14, 0.55); dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE; panel.add_child(dim)
	var pad := TouchPad.new(); pad.editing = true; panel.add_child(pad)
	pad.sync_gear({"shield": true, "ball": true})
	var top := VBoxContainer.new(); top.set_anchors_preset(Control.PRESET_CENTER_TOP); top.anchor_left = 0.3; top.anchor_right = 0.7
	top.offset_left = 0; top.offset_right = 0; top.offset_top = 20; top.add_theme_constant_override("separation", 10)
	top.layout_direction = Control.LAYOUT_DIRECTION_RTL; panel.add_child(top)
	_lbl(top, "اسحب أي زر لمكانه المريح", 30, Color("ffd93b"))
	var h := HBoxContainer.new(); h.alignment = BoxContainer.ALIGNMENT_CENTER; h.add_theme_constant_override("separation", 14); top.add_child(h)
	_btn(h, "تم ✓", func(): pad.finish_edit(); back.call()).custom_minimum_size = Vector2(200, 64)
	_btn(h, "الترتيب الأصلي", func(): pad.reset_layout()).custom_minimum_size = Vector2(240, 64)

func _red() -> StyleBoxFlat:
	var b := StyleBoxFlat.new(); b.bg_color = Color("c0392b"); b.set_corner_radius_all(18); b.set_content_margin_all(14)
	return b

func _row(v: Node, label: String) -> HBoxContainer:
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 14); v.add_child(h)
	var l := Label.new(); l.text = label; l.custom_minimum_size = Vector2(260, 0); h.add_child(l)
	return h

func _choice(v: Node, label: String, names: Array, keys: Array, cur, key: String) -> void:
	var h := _row(v, label)
	var group: Array[Button] = []
	for i in names.size():
		var b := Button.new(); b.text = names[i]; b.toggle_mode = true; b.button_pressed = keys[i] == cur; b.custom_minimum_size = Vector2(130, 60)
		b.add_theme_font_size_override("font_size", 24)
		var k = keys[i]
		b.pressed.connect(func():
			for o in group: o.button_pressed = o == b
			Game.set_setting(key, k))
		group.append(b); h.add_child(b)

func _slider(v: Node, label: String, key: String, lo: float, hi: float) -> void:
	var h := _row(v, label)
	var s := HSlider.new(); s.min_value = lo; s.max_value = hi; s.step = 0.05; s.value = float(Game.settings[key])
	s.custom_minimum_size = Vector2(480, 50); s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	s.value_changed.connect(func(x): Game.set_setting(key, x))
	h.add_child(s)

func _toggle(v: Node, label: String, key: String) -> void:
	var h := _row(v, label)
	var c := CheckButton.new(); c.button_pressed = bool(Game.settings[key]); c.text = ""
	c.toggled.connect(func(on): Game.set_setting(key, on))
	h.add_child(c)

# ───────────────────────── pause ─────────────────────────
func show_pause() -> void:
	clear()
	panel = ColorRect.new(); (panel as ColorRect).color = Color(0.05, 0.02, 0.08, 0.6); panel.set_anchors_preset(Control.PRESET_FULL_RECT); root.add_child(panel)
	var cc := CenterContainer.new(); cc.set_anchors_preset(Control.PRESET_FULL_RECT); panel.add_child(cc)
	var pc := PanelContainer.new(); cc.add_child(pc)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 14); pc.add_child(v)
	_lbl(v, "استراحة", 44, Color("ffb347"))
	_btn(v, "كمّل ▶", func(): resume.emit())
	_btn(v, "ارجع لنقطة التفتيش", func(): restart_checkpoint.emit())
	_btn(v, "الإعدادات ⚙", func(): show_settings(show_pause))
	_btn(v, "الشاشة الرئيسية", func(): to_title.emit())
