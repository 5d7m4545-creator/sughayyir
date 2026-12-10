class_name DialoguePlayer
extends Node
## Plays dialogue scenes from res://dialogue/*.dialogue (format: "~ key" starts a scene; "name: text" lines;
## "[text]" = on-screen caption). Lines show in the HUD subtitle band (never over the play area).
## Object-dictionary scenes (obj_*) play once per save.

signal finished(key: String)

var scenes := {}          # key -> Array of [speaker, text]
var _queue: Array = []
var _cur_key := ""
var _t := 0.0
var busy := false

func _ready() -> void:
	add_to_group("dialogue")
	process_mode = Node.PROCESS_MODE_ALWAYS
	var d := DirAccess.open("res://dialogue")
	if d == null: return
	for f in d.get_files():
		if f.ends_with(".dialogue"): _parse("res://dialogue/" + f)

func _parse(path: String) -> void:
	var key := ""
	for raw in FileAccess.get_file_as_string(path).split("\n"):
		var l := raw.strip_edges()
		if l == "" or l.begins_with("#"): continue
		if l.begins_with("~"):
			key = l.substr(1).strip_edges(); scenes[key] = []
		elif key != "":
			if l.begins_with("[") and l.ends_with("]"):
				scenes[key].append(["", l.substr(1, l.length() - 2)])
			elif l.begins_with("- "):
				scenes[key].append(["", l.substr(2)])
			else:
				var i := l.find(":")
				if i > 0: scenes[key].append([l.substr(0, i).strip_edges(), l.substr(i + 1).strip_edges()])
				else: scenes[key].append(["", l])

func has(key: String) -> bool: return scenes.has(key)

func play(key: String) -> void:
	if not scenes.has(key): push_warning("no dialogue " + key); return
	if key.begins_with("obj_"):
		if Game.data.has("seen") and key in Game.data.seen: return
		if not Game.data.has("seen"): Game.data["seen"] = []
		Game.data.seen.append(key); Game.save_game()
	if busy and key == _cur_key: return
	_queue = scenes[key].duplicate(); _cur_key = key; busy = true; _t = 0.0
	_next()

func skip() -> void:
	_t = 0.0

func _next() -> void:
	if _queue.is_empty():
		busy = false; var k := _cur_key; _cur_key = ""; finished.emit(k); return
	var ln: Array = _queue.pop_front()
	var text: String = ln[1]
	var shown := ("%s: %s" % [ln[0], text]) if ln[0] != "" else text
	_t = clampf(1.6 + text.length() * 0.055, 2.2, 6.0)
	get_tree().call_group("hud", "say", shown, _t)
	Game.sfx("blip", 0.8 if ln[0] == "أبو حبر" else (1.4 if ln[0] == "عصيرة" else 1.1))

func _process(dt: float) -> void:
	if not busy: return
	_t -= dt
	if _t <= 0.0: _next()

## total seconds a scene needs (used by cutscenes)
func duration(key: String) -> float:
	var s := 0.0
	for ln in scenes.get(key, []): s += clampf(1.6 + String(ln[1]).length() * 0.055, 2.2, 6.0)
	return s
