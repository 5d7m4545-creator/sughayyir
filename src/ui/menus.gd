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
	# the logo: «صُغير» in blue ink, its dots are sewing buttons (addendum 1 (ج))
	var logo := TextureRect.new(); logo.texture = load("res://assets/ui/logo.png")
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	logo.anchor_left = 0.08; logo.anchor_right = 0.44; logo.anchor_top = 0.03; logo.anchor_bottom = 0.41
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE; panel.add_child(logo)
	logo.pivot_offset = Vector2(280, 130)
	var tw := logo.create_tween().set_loops(); tw.tween_property(logo, "rotation", 0.025, 1.6).set_trans(Tween.TRANS_SINE); tw.tween_property(logo, "rotation", -0.025, 1.6).set_trans(Tween.TRANS_SINE)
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
	# one row for the three small doors: with a save there are 4 rows otherwise, and the last one fell off a 720p screen
	var row := HBoxContainer.new(); row.add_theme_constant_override("separation", 10); v.add_child(row)
	for d in [["الفصول 📜", show_chapters], ["الشخصيات 🃏", show_characters], ["الإعدادات ⚙", func(): show_settings(show_title)]]:
		var b := _btn(row, d[0], d[1]); b.custom_minimum_size = Vector2(0, 70); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_theme_font_size_override("font_size", 24)
	if Game.last_run_crashed:   # the last run closed unexpectedly: ask for the log (it holds the reason)
		var box := PanelContainer.new(); panel.add_child(box)
		var sb := StyleBoxFlat.new(); sb.bg_color = Color(0.1, 0.05, 0.14, 0.82); sb.set_corner_radius_all(18)
		sb.content_margin_left = 18; sb.content_margin_right = 18; sb.content_margin_top = 10; sb.content_margin_bottom = 10
		box.add_theme_stylebox_override("panel", sb)
		box.anchor_left = 0.5; box.anchor_right = 0.97; box.anchor_top = 0.03; box.anchor_bottom = 0.03
		var note := _lbl(box, "اللعبة انقفلت فجأة آخر مرة 😔\nمن الإعدادات اضغط «نسخ سجل الأخطاء» وأرسله لنا", 22)
		note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		note.add_theme_color_override("font_color", Color("ffd27a"))

func _confirm(q: String, yes: Callable) -> void:
	clear()
	panel = CenterContainer.new(); panel.set_anchors_preset(Control.PRESET_FULL_RECT); root.add_child(panel)
	var pc := PanelContainer.new(); panel.add_child(pc)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 18); pc.add_child(v)
	_lbl(v, q, 32)
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 18); v.add_child(h)
	_btn(h, "إيه", yes).custom_minimum_size = Vector2(220, 70)
	_btn(h, "لا", show_title).custom_minimum_size = Vector2(220, 70)

# ───────────────────────── characters: one picture card each ─────────────────────────
const CARDS := [
	["hero", "صُغير", "ورقة دفتر انرمت بالغلط…\nوقررت ترجع لمكتب ماجد."],
	["lazzouq", "لزّوق", "سلايم لزج يحب السوالف.\nصديقك من أول يوم."],
	["abu_hibr", "أبو حبر", "قلم أزرق كبير وحكيم.\nيعرف كل زاوية بالغرفة."],
	["asira", "عصيرة", "علبة عصير نشيطة\nما توقف عن النط."],
	["crane", "الكركي", "طائر ورقي يعلّمك الطيّات."],
	["ghubbour", "غبّور", "كان سيد الغبار…\nصار أرنب لطيف يعطيك أزرار."],
	["dust_lord", "سيد الغبار", "يحكم تحت السرير من زمان.\nيكره الضوء."],
]
func show_characters() -> void:
	clear()
	panel = CenterContainer.new(); panel.set_anchors_preset(Control.PRESET_FULL_RECT); root.add_child(panel)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 12); panel.add_child(v)
	_lbl(v, "الشخصيات", 40, Color("ffb347"))
	var g := HBoxContainer.new(); g.add_theme_constant_override("separation", 12); v.add_child(g)
	var met := int(Game.data.chapters_done) >= 1
	for c in CARDS:
		var locked: bool = c[0] in ["ghubbour", "dust_lord"] and not met
		var pc := PanelContainer.new(); pc.custom_minimum_size = Vector2(196, 0)
		var sb := StyleBoxFlat.new(); sb.bg_color = Color("fbf4e2"); sb.set_corner_radius_all(14); sb.set_content_margin_all(8)
		sb.border_color = Color("8fb3e8"); sb.set_border_width_all(3); sb.shadow_color = Color(0, 0, 0, 0.35); sb.shadow_size = 6
		pc.add_theme_stylebox_override("panel", sb); g.add_child(pc)
		var cv := VBoxContainer.new(); cv.add_theme_constant_override("separation", 4); pc.add_child(cv)
		var pic := TextureRect.new(); pic.texture = load("res://assets/ui/cards/%s.png" % c[0]); pic.custom_minimum_size = Vector2(180, 225)
		pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		if locked: pic.modulate = Color(0.1, 0.08, 0.16)   # a silhouette until you meet them
		cv.add_child(pic)
		var n := _lbl(cv, "؟؟؟" if locked else c[1], 28, Color("1f4fb8")); n.add_theme_constant_override("outline_size", 0)
		var d := _lbl(cv, "تقابله تحت السرير…" if locked else c[2], 15, Color("4a3a50")); d.add_theme_constant_override("outline_size", 0)
		# hard line breaks + wrap + shrink: the text must stay inside the card on any phone (it spilled out on a RedMagic)
		d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; d.custom_minimum_size = Vector2(176, 96)
		d.size_flags_horizontal = Control.SIZE_FILL
	_btn(v, "رجوع", show_title).size_flags_horizontal = Control.SIZE_SHRINK_CENTER

# ───────────────────────── chapters (papers) ─────────────────────────
func show_chapters() -> void:
	clear()
	panel = CenterContainer.new(); panel.set_anchors_preset(Control.PRESET_FULL_RECT); root.add_child(panel)
	var pc := PanelContainer.new(); panel.add_child(pc)
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 12); pc.add_child(v)
	_lbl(v, "أوراق الحاوية", 40, Color("ffb347"))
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
	get_tree().call_group("hud", "hide_touch", true)
	pad.edit_done.connect(func(): get_tree().call_group("hud", "hide_touch", false))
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
