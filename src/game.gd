extends Node
## Global services: settings, save data, input map, synthesized audio, haptics, hit-stop and automatic quality.

signal settings_changed

const SAVE_PATH := "user://save.json"
const CHAPTER_COUNT := 6
const CHAPTER_NAMES := ["تحت السرير", "الدرج", "الدولاب", "رف الكتب", "الحوض", "النافذة"]

var settings := {
	"quality": "auto",      # low / mid / high / auto
	"music": 0.7, "sfx": 0.9,
	"button_scale": 1.0, "left_hand": false,
	"vibration": true, "cam_sens": 1.0, "hints": true,
	"fps": 60,              # frame cap: 30 / 60 / 90 / 120 (addendum 1, Android)
	"layout": {},           # touch-button positions edited in Settings (id -> [x, y] in screen fractions)
}
## Progress: chapters_done counts finished chapters; current = the paper that is open (-1 = none).
var data := fresh_data()

static func fresh_data() -> Dictionary:
	return {"chapters_done": 0, "current": -1, "checkpoint": "", "secrets": [], "size": 1.0, "intro_seen": false,
		"seen": [], "gear": {}, "buttons": 0, "hearts": 3, "picked": [], "hub_checkpoint": null}

var _sfx_cache := {}
var _audio_baked := false
var _pending_music := ""
var _bake_task := -1
var _players: Array[AudioStreamPlayer] = []
var _music: AudioStreamPlayer
var _hitstop_t := 0.0
var _fps_acc := 0.0
var _fps_n := 0
var fps := 60.0
var render_scale := 1.0
var touch_move := Vector2.ZERO   # written by the on-screen joystick
var touch_look := Vector2.ZERO   # camera drag delta (consumed by the camera rig)

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().set_auto_accept_quit(false)   # save first, then quit
	_setup_input()
	load_game()
	_check_last_run()
	for i in 8:
		var p := AudioStreamPlayer.new(); p.bus = "Master"; add_child(p); _players.append(p)
	_music = AudioStreamPlayer.new(); add_child(_music)
	apply_settings()
	_bake_task = WorkerThreadPool.add_task(_bake_audio, true, "bake audio")

# ───────────────────────── input ─────────────────────────
func _setup_input() -> void:
	var keys := {
		"move_left": [KEY_A, KEY_LEFT], "move_right": [KEY_D, KEY_RIGHT], "move_fwd": [KEY_W, KEY_UP], "move_back": [KEY_S, KEY_DOWN],
		"jump": [KEY_SPACE], "throw": [KEY_J], "attack": [KEY_J], "shield": [KEY_L], "power": [KEY_K], "interact": [KEY_E], "pause": [KEY_ESCAPE],
		"cam_left": [KEY_Q], "cam_right": [KEY_R],
	}
	for a in keys:
		if not InputMap.has_action(a):
			InputMap.add_action(a, 0.2)
		for k in keys[a]:
			var e := InputEventKey.new(); e.physical_keycode = k; InputMap.action_add_event(a, e)

# ───────────────────────── save ─────────────────────────
func load_game() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		return
	var f := FileAccess.open(SAVE_PATH, FileAccess.READ)
	if f == null:
		return
	var parsed = JSON.parse_string(f.get_as_text())
	if typeof(parsed) != TYPE_DICTIONARY:
		push_warning("save file unreadable, starting fresh")
		return
	if parsed.has("settings") and typeof(parsed.settings) == TYPE_DICTIONARY:
		for k in parsed.settings:
			if settings.has(k): settings[k] = parsed.settings[k]
	if parsed.has("data") and typeof(parsed.data) == TYPE_DICTIONARY:
		for k in parsed.data:
			if data.has(k): data[k] = parsed.data[k]

## atomic: write a temp file, then rename it over the save, so a kill mid-write never leaves a broken save
func save_game() -> bool:
	var tmp := SAVE_PATH + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		push_warning("could not write save: %s" % FileAccess.get_open_error())
		return false
	f.store_string(JSON.stringify({"settings": settings, "data": data}))
	f.close()
	var err := DirAccess.rename_absolute(tmp, SAVE_PATH)
	if err != OK:   # some platforms refuse to rename over an existing file
		DirAccess.remove_absolute(SAVE_PATH); err = DirAccess.rename_absolute(tmp, SAVE_PATH)
	return err == OK

func checkpoint(id: String, slime_size: float) -> void:
	data.checkpoint = id
	data.size = slime_size
	save_game()

func wipe_progress() -> void:
	data = fresh_data()
	save_game()

## Papers: only one can be open at a time, and only the next unfinished one.
func can_open_paper(i: int) -> bool:
	return data.current == -1 and i == int(data.chapters_done) and i < CHAPTER_COUNT

func open_paper(i: int) -> bool:
	if not can_open_paper(i):
		return false
	data.current = i
	data.checkpoint = ""
	save_game()
	return true

func finish_chapter(i: int) -> void:
	if data.current != i:
		return
	data.chapters_done = max(int(data.chapters_done), i + 1)
	data.current = -1
	data.checkpoint = ""
	save_game()

func add_secret(id: String) -> bool:
	if id in data.secrets:
		return false
	data.secrets.append(id)
	save_game()
	return true

# ───────────────────────── settings ─────────────────────────
func set_setting(k: String, v) -> void:
	settings[k] = v
	apply_settings()
	save_game()

func apply_settings() -> void:
	var q: String = settings.quality
	if q != "auto":
		render_scale = {"low": 0.6, "mid": 0.8, "high": 1.0}.get(q, 0.8)
		_apply_scale()
	_music.volume_db = linear_to_db(max(0.001, float(settings.music) * 0.5))
	Engine.max_fps = clampi(int(settings.fps), 30, 120)
	settings_changed.emit()

func _apply_scale() -> void:
	var vp := get_viewport()
	if vp:
		vp.scaling_3d_scale = render_scale

func quality_tier() -> int:  # 0 low, 1 mid, 2 high
	if render_scale < 0.7: return 0
	if render_scale < 0.95: return 1
	return 2

# ───────────────────────── frame services ─────────────────────────
func _process(delta: float) -> void:
	var real := delta / maxf(Engine.time_scale, 0.0001)
	if _hitstop_t > 0.0:
		_hitstop_t -= real
		if _hitstop_t <= 0.0:
			Engine.time_scale = 1.0
	# automatic quality: lower render scale before the frame rate drops
	_fps_acc += real; _fps_n += 1
	if _fps_acc >= 1.0:
		fps = _fps_n / _fps_acc; _fps_acc = 0.0; _fps_n = 0
		if settings.quality == "auto":
			if fps < 50.0 and render_scale > 0.55:
				render_scale = max(0.55, render_scale - 0.1); _apply_scale()
			elif fps > 58.5 and render_scale < 1.0:
				render_scale = min(1.0, render_scale + 0.05); _apply_scale()

func hitstop(t := 0.07) -> void:
	Engine.time_scale = 0.05
	_hitstop_t = t

func vibrate(ms := 30) -> void:
	if settings.vibration and OS.has_feature("mobile"):
		Input.vibrate_handheld(ms)

# ───────────────────────── synthesized audio ─────────────────────────
const RATE := 22050
## name: [wave, f0, f1, dur, vol, noise]
## every music bed the game plays: [root_hz, tempo] (baked at start)
const MUSIC := [[146.8, 112.0], [196.0, 96.0], [220.0, 92.0], [196.0, 84.0], [174.6, 78.0]]
const SFX := {
	"jump": ["sine", 260.0, 620.0, 0.16, 0.45, 0.0], "land": ["sine", 180.0, 70.0, 0.12, 0.5, 0.15],
	"squish": ["sine", 140.0, 90.0, 0.2, 0.5, 0.25], "throw": ["tri", 500.0, 900.0, 0.12, 0.4, 0.1],
	"splat": ["noise", 300.0, 100.0, 0.18, 0.4, 1.0], "pickup": ["sine", 700.0, 1200.0, 0.12, 0.35, 0.0],
	"hit": ["square", 220.0, 80.0, 0.16, 0.4, 0.4], "hurt": ["saw", 400.0, 120.0, 0.3, 0.4, 0.2],
	"poof": ["noise", 800.0, 200.0, 0.35, 0.45, 1.0], "stick": ["sine", 90.0, 140.0, 0.1, 0.5, 0.3],
	"break": ["noise", 200.0, 60.0, 0.4, 0.6, 1.0], "click": ["square", 900.0, 900.0, 0.04, 0.25, 0.0],
	"secret": ["sine", 784.0, 1568.0, 0.5, 0.35, 0.0], "roar": ["saw", 120.0, 50.0, 1.0, 0.55, 0.6],
	"slam": ["noise", 120.0, 40.0, 0.6, 0.7, 1.0], "inhale": ["noise", 200.0, 900.0, 1.2, 0.35, 1.0],
	"warn": ["square", 520.0, 520.0, 0.12, 0.25, 0.0], "win": ["tri", 523.0, 1046.0, 0.7, 0.4, 0.0],
	"rumble": ["noise", 60.0, 40.0, 1.4, 0.6, 1.0], "paper": ["noise", 2000.0, 800.0, 0.5, 0.3, 1.0],
	"blip": ["square", 440.0, 520.0, 0.05, 0.18, 0.0],
	"switch": ["square", 300.0, 600.0, 0.08, 0.3, 0.0], "rail": ["noise", 1500.0, 1500.0, 0.3, 0.12, 1.0],
}

## pure (no shared state) so it can run on a worker thread
static func _synth(spec: Array) -> AudioStreamWAV:
	var rng := RandomNumberGenerator.new()
	var wave: String = spec[0]; var f0: float = spec[1]; var f1: float = spec[2]
	var dur: float = spec[3]; var vol: float = spec[4]; var nz: float = spec[5]
	var n := int(dur * RATE)
	var bytes := PackedByteArray(); bytes.resize(n * 2)
	var ph := 0.0; var lp := 0.0
	for i in n:
		var t := float(i) / n
		var f := f0 * pow(f1 / f0, t)
		ph += f / RATE
		var x := 0.0
		match wave:
			"sine": x = sin(ph * TAU)
			"tri": x = 1.0 - 4.0 * abs(fposmod(ph, 1.0) - 0.5)
			"square": x = 1.0 if fposmod(ph, 1.0) < 0.5 else -1.0
			"saw": x = 2.0 * fposmod(ph, 1.0) - 1.0
			_: x = 0.0
		if nz > 0.0:
			var r := rng.randf() * 2.0 - 1.0
			lp += (r - lp) * clamp(f / RATE * 4.0, 0.02, 1.0)
			x = lerp(x, lp * 2.5, nz)
		var env: float = min(1.0, t * 40.0) * pow(1.0 - t, 2.0)
		bytes.encode_s16(i * 2, int(clamp(x * env * vol, -1.0, 1.0) * 32000.0))
	var s := AudioStreamWAV.new()
	s.format = AudioStreamWAV.FORMAT_16_BITS; s.mix_rate = RATE; s.data = bytes
	return s

func sfx(name: String, pitch := 1.0) -> void:
	if not SFX.has(name) or float(settings.sfx) <= 0.0:
		return
	if not _sfx_cache.has(name):   # normally baked at start; a short sound is cheap enough as a fallback
		_sfx_cache[name] = _synth(SFX[name])
	for p in _players:
		if not p.playing:
			p.stream = _sfx_cache[name]; p.pitch_scale = pitch * randf_range(0.95, 1.05)
			p.volume_db = linear_to_db(float(settings.sfx)); p.play(); return

## A soft looping music bed (generated once): pad chord + plucked arpeggio, in the given root.
func play_music(root_hz := 220.0, tempo := 92.0) -> void:
	var key := _music_key(root_hz, tempo)
	if not _sfx_cache.has(key):
		if not _audio_baked and MUSIC.has([root_hz, tempo]):
			_pending_music = key   # still baking on the worker thread: starts the moment it is ready
			return
		_sfx_cache[key] = _make_music(root_hz, tempo)   # unknown track: build it here (slow, avoid)
	_pending_music = ""
	if _music.stream != _sfx_cache[key] or not _music.playing:
		_music.stream = _sfx_cache[key]
		_music.play()

static func _music_key(root_hz: float, tempo: float) -> String:
	return "music_%d_%d" % [int(root_hz), int(tempo)]

## A soft looping music bed: pad chord + plucked arpeggio, in the given root. Pure, for the worker thread.
static func _make_music(root_hz: float, tempo: float) -> AudioStreamWAV:
	var beat := 60.0 / tempo
	var bars := 4
	var n := int(beat * 4 * bars * RATE)
	var bytes := PackedByteArray(); bytes.resize(n * 2)
	var prog := [[0, 4, 7], [-3, 0, 4], [-7, -3, 0], [-5, -1, 2]]  # I vi IV V
	var arp := [0, 1, 2, 1, 2, 1, 0, 2]
	for i in n:
		var t := float(i) / RATE
		var bar := int(t / (beat * 4)) % bars
		var chord: Array = prog[bar]
		var x := 0.0
		for semi in chord:
			var f: float = root_hz * 0.5 * pow(2.0, float(semi) / 12.0)
			x += sin(t * f * TAU) * 0.08 + sin(t * f * 2.003 * TAU) * 0.03
		var step := int(t / (beat * 0.5))
		var lt := fmod(t, beat * 0.5)
		var semi2: int = chord[arp[step % 8]]
		var f2: float = root_hz * pow(2.0, float(semi2) / 12.0)
		x += sin(lt * f2 * TAU) * exp(-lt * 7.0) * 0.22
		bytes.encode_s16(i * 2, int(clamp(x, -1.0, 1.0) * 30000.0))
	var s := AudioStreamWAV.new()
	s.format = AudioStreamWAV.FORMAT_16_BITS; s.mix_rate = RATE; s.data = bytes
	s.loop_mode = AudioStreamWAV.LOOP_FORWARD; s.loop_end = n
	return s

## All sounds and music are generated once on a worker thread at start, so nothing freezes mid-game
## (building the boss music on the main thread took ~1-2 s on a phone, right as the fight started).
func _bake_audio() -> void:
	var out := {}
	for k in SFX: out[k] = _synth(SFX[k])
	for m in MUSIC: out[_music_key(m[0], m[1])] = _make_music(m[0], m[1])
	_merge_audio.call_deferred(out)

func _merge_audio(baked: Dictionary) -> void:
	for k in baked:
		if not _sfx_cache.has(k): _sfx_cache[k] = baked[k]
	_audio_baked = true
	if _pending_music != "" and _sfx_cache.has(_pending_music):
		_music.stream = _sfx_cache[_pending_music]; _music.play()
	_pending_music = ""

func wait_audio_baked() -> void:
	if _bake_task >= 0:
		WorkerThreadPool.wait_for_task_completion(_bake_task); _bake_task = -1

func _exit_tree() -> void:
	wait_audio_baked()   # never quit with the worker still running
	_set_running(false)  # a clean quit is not a crash

func stop_music() -> void:
	_pending_music = ""
	_music.stop()

# ───────────────────────── app lifecycle ─────────────────────────
func _notification(what: int) -> void:
	match what:
		NOTIFICATION_WM_CLOSE_REQUEST:
			save_game(); _set_running(false); get_tree().quit()
		NOTIFICATION_APPLICATION_PAUSED:
			save_game(); _set_running(false)   # sent to the background: Android may kill us now, that is not a crash
		NOTIFICATION_APPLICATION_RESUMED:
			_set_running(true)
		NOTIFICATION_APPLICATION_FOCUS_OUT:
			save_game()

# ───────────────────────── crash marker ─────────────────────────
## A flag file exists while the game runs in the foreground. If it is still there at launch, the last run
## ended without going to the background or quitting: it closed unexpectedly (crash / killed while playing).
const RUN_FLAG := "user://running.flag"
var last_run_crashed := false

func _check_last_run() -> void:
	last_run_crashed = FileAccess.file_exists(RUN_FLAG)
	_set_running(true)

func _set_running(on: bool) -> void:
	if on:
		var f := FileAccess.open(RUN_FLAG, FileAccess.WRITE)
		if f: f.store_string(Time.get_datetime_string_from_system()); f.close()
	elif FileAccess.file_exists(RUN_FLAG):
		DirAccess.remove_absolute(RUN_FLAG)

## The engine log for the «نسخ سجل الأخطاء» button. Godot starts a fresh user://logs/godot.log every launch and
## renames the old one, so after a crash the useful lines are in the PREVIOUS file: send both (previous first).
func error_log(max_lines := 300) -> String:
	var head := "صُغير %s | %s %s | %s | fps %.0f | last run closed unexpectedly: %s\n" % [
		ProjectSettings.get_setting("application/config/version", "?"), OS.get_name(), OS.get_version(),
		RenderingServer.get_video_adapter_name(), fps, "YES" if last_run_crashed else "no"]
	var out := head
	var prev := _previous_log()
	if prev != "":
		out += "\n===== previous run: %s =====\n" % prev.get_file() + _tail(prev, max_lines)
	out += "\n===== this run =====\n" + _tail("user://logs/godot.log", max_lines)
	return out

static func _tail(path: String, max_lines: int) -> String:
	if not FileAccess.file_exists(path):
		return "(no log file)"
	var lines := FileAccess.get_file_as_string(path).split("\n")
	return "\n".join(lines.slice(max(0, lines.size() - max_lines)))

## newest rotated log (godot<date>.log); names sort by date
static func _previous_log() -> String:
	var d := DirAccess.open("user://logs")
	if d == null: return ""
	var best := ""
	for f in d.get_files():
		if f.ends_with(".log") and f != "godot.log" and f > best: best = f
	return "user://logs/" + best if best != "" else ""

func copy_error_log() -> void:
	DisplayServer.clipboard_set(error_log())
