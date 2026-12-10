class_name UiTheme
## Shared UI theme: Noto Kufi Arabic, rounded warm panels, big touch-friendly controls.

static var _theme: Theme

static func make() -> Theme:
	if _theme: return _theme
	var t := Theme.new()
	var f: Font = load("res://assets/fonts/NotoKufiArabic-Bold.ttf")
	t.default_font = f
	t.default_font_size = 28
	var panel := StyleBoxFlat.new(); panel.bg_color = Color(0.13, 0.07, 0.16, 0.86); panel.set_corner_radius_all(22)
	panel.set_content_margin_all(18); panel.border_color = Color("ffb347"); panel.set_border_width_all(3)
	t.set_stylebox("panel", "PanelContainer", panel)
	t.set_stylebox("panel", "Panel", panel)
	for st in ["normal", "hover", "pressed", "focus", "disabled"]:
		var b := StyleBoxFlat.new(); b.set_corner_radius_all(18); b.set_content_margin_all(14)
		b.bg_color = {"normal": Color("ff8a3d"), "hover": Color("ffa25e"), "pressed": Color("e0692a"), "focus": Color("ff8a3d"), "disabled": Color(0.4, 0.4, 0.45)}[st]
		b.shadow_color = Color(0, 0, 0, 0.3); b.shadow_size = 6; b.shadow_offset = Vector2(0, 4)
		if st == "focus": b.border_color = Color.WHITE; b.set_border_width_all(3)
		t.set_stylebox(st, "Button", b)
	t.set_color("font_color", "Button", Color.WHITE)
	t.set_color("font_color", "Label", Color("fff3e0"))
	t.set_font_size("font_size", "Button", 30)
	t.set_constant("outline_size", "Button", 6)
	t.set_color("font_outline_color", "Button", Color(0, 0, 0, 0.35))
	var grab := StyleBoxFlat.new(); grab.bg_color = Color("ffb347"); grab.set_corner_radius_all(14)
	var sl := StyleBoxFlat.new(); sl.bg_color = Color(1, 1, 1, 0.18); sl.set_corner_radius_all(8); sl.content_margin_top = 8; sl.content_margin_bottom = 8
	t.set_stylebox("slider", "HSlider", sl)
	t.set_stylebox("grabber_area", "HSlider", grab)
	t.set_stylebox("grabber_area_highlight", "HSlider", grab)
	return t
