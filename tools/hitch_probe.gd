extends Node
## Frame-hitch probe: plays the whole chapter-1 test (pencil, arena, 3 phases, gift) and records the CPU cost of
## every frame (scripts + physics). Prints the worst frames with what was happening, so mid-game freezes show up.
## Run: godot --headless --path . res://tools/hitch_probe.tscn

var spikes: Array = []    # [ms, frame, label]
var label := "start"
var frame := 0
var ub: Node
var _last := 0

func check(ok: bool, what: String) -> void:
	print(("  ✓ " if ok else "  ✗ ") + what)
	label = what

func _process(_dt: float) -> void:
	frame += 1
	var now := Time.get_ticks_usec()
	var ms := (now - _last) / 1000.0 if _last > 0 else 0.0   # wall time of the whole frame (headless: CPU only)
	_last = now
	var sub := ""
	for c in get_children():
		if c is Hub and c.under_bed: sub = " | mode=%s" % c.under_bed.mode
	spikes.append([ms, frame, label + sub])

func _ready() -> void:
	await get_tree().process_frame
	var tc = load("res://tests/test_ch1.gd").new(); tc.t = self
	await tc.run()
	spikes.sort_custom(func(a, b): return a[0] > b[0])
	var total := 0.0
	for s in spikes: total += s[0]
	print("HITCH frames=%d avg=%.2f ms" % [spikes.size(), total / maxf(1, spikes.size())])
	for s in spikes.slice(0, 12):
		print("HITCH %.1f ms  frame %d  after: %s" % s)
	print("HITCH_DONE")
	get_tree().quit()
