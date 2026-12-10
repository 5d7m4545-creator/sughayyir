class_name HeartsBar
extends Control
## Hearts drawn like ink doodles on notebook paper; each heart has 4 quarters (addendum 1 م١-٥.٣).
## RTL: the first heart sits on the right.

var q := 12
var max_q := 12
var _beat := 0.0

func set_value(nq: int, nmax: int) -> void:
	if nq < q: _beat = 1.0
	q = nq; max_q = nmax
	custom_minimum_size = Vector2(maxi(1, max_q / 4) * 52 + 10, 52)
	queue_redraw()

static func heart_pts(c: Vector2, s: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in 48:
		var t := TAU * i / 48.0
		var x := 16.0 * pow(sin(t), 3)
		var y := -(13.0 * cos(t) - 5.0 * cos(2 * t) - 2.0 * cos(3 * t) - cos(4 * t))
		pts.append(c + Vector2(x, y) * s / 17.0)
	return pts

func _process(dt: float) -> void:
	if _beat > 0.0 or q <= 4:
		_beat = maxf(0.0, _beat - dt * 2.0); queue_redraw()

func _draw() -> void:
	var n := maxi(1, max_q / 4)
	var low := q <= 4
	var pulse := 1.0 + (0.08 * sin(Time.get_ticks_msec() / 120.0) if low else 0.0) + _beat * 0.15
	for i in n:
		var c := Vector2(size.x - 30 - i * 52, 26)
		var s := 21.0 * pulse
		var pts := heart_pts(c, s)
		draw_colored_polygon(heart_pts(c + Vector2(2, 3), s), Color(0, 0, 0, 0.35))
		draw_colored_polygon(pts, Color("f4efe3"))
		var fill := clampi(q - i * 4, 0, 4)
		if fill > 0:
			# quarters fill like pie slices from the top, clockwise
			var poly := PackedVector2Array([c])
			var a1 := -PI / 2 + TAU * fill / 4.0
			for k in 33:
				var a := -PI / 2 + (a1 + PI / 2) * k / 32.0
				poly.append(c + Vector2(cos(a), sin(a)) * s * 1.4)
			var clipped := Geometry2D.intersect_polygons(pts, poly)
			for cp in clipped: draw_colored_polygon(cp, Color("e0393e") if not low else Color("ff2d3a"))
		pts.append(pts[0])
		draw_polyline(pts, Color("1f4fb8"), 3.0, true)
