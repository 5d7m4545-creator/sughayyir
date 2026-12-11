extends Node3D
## Renders one portrait per character for the «الشخصيات» cards (transparent PNGs → assets/ui/cards/).
## Run: xvfb-run -s "-screen 0 512x640x24" godot --path . --resolution 512x640 res://tools/card_shots.tscn
const OUT := "res://assets/ui/cards"
## id: [model ("" = the paper hero), yaw (deg) so the face looks at the camera]
const CHARS := {
	"hero": ["", 180.0], "lazzouq": ["lazzouq", 0.0], "abu_hibr": ["npc_abu_hibr", 0.0], "asira": ["npc_asira", 0.0],
	"crane": ["npc_crane", 0.0], "ghubbour": ["npc_ghubbour", 0.0], "dust_lord": ["boss_dust_lord", 0.0],
}
var cam: Camera3D

func _ready() -> void:
	get_viewport().transparent_bg = true
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var env := WorldEnvironment.new(); var e := Environment.new()
	e.background_mode = Environment.BG_COLOR; e.background_color = Color(0, 0, 0, 0)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color("b8a8d8"); e.ambient_light_energy = 0.9
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.environment = e; add_child(env)
	var key := DirectionalLight3D.new(); key.light_color = Color("ffd9a8"); key.light_energy = 1.6; key.rotation_degrees = Vector3(-35, 30, 0); add_child(key)
	var rim := DirectionalLight3D.new(); rim.light_color = Color("9fd8ff"); rim.light_energy = 1.4; rim.rotation_degrees = Vector3(-10, 200, 0); add_child(rim)
	cam = Camera3D.new(); cam.fov = 30; add_child(cam)
	var args := OS.get_cmdline_user_args()
	var only := ""
	for a in args: if a.begins_with("--only="): only = a.substr(7)
	for id in CHARS:
		if only != "" and id != only: continue
		var n := _make(CHARS[id][0])
		n.rotation.y = deg_to_rad(CHARS[id][1])
		await get_tree().process_frame; await get_tree().process_frame
		var bb := _aabb(n)
		var c := bb.get_center(); var h := maxf(bb.size.y, bb.size.x * 0.8)
		var dist := h * 0.5 / tan(deg_to_rad(cam.fov * 0.5)) * 1.12
		cam.global_position = c + Vector3(0.35, 0.18, 1.0).normalized() * dist
		cam.look_at(c)
		await get_tree().create_timer(0.4).timeout
		# measure what actually rendered (skinned/scaled meshes report loose AABBs) and re-frame: 82% of the height, centred
		for it in 3:
			await RenderingServer.frame_post_draw
			var img := get_viewport().get_texture().get_image()
			var used := img.get_used_rect()
			if used.size.x < 4: break
			var vs := Vector2(img.get_size())
			var fill := maxf(used.size.y / vs.y, used.size.x / vs.x / 0.92)
			var off := (Vector2(used.get_center()) - vs * 0.5) / vs.y   # in units of screen height
			var dist2 := cam.global_position.distance_to(c)
			var span := 2.0 * dist2 * tan(deg_to_rad(cam.fov * 0.5))
			c += cam.global_transform.basis.x * off.x * span - cam.global_transform.basis.y * off.y * span
			dist2 *= fill / 0.82
			cam.global_position = c + Vector3(0.35, 0.18, 1.0).normalized() * dist2
			cam.look_at(c)
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(ProjectSettings.globalize_path(OUT.path_join(id + ".png")))
		print("CARD ", id, " ", bb.size)
		n.queue_free(); await get_tree().process_frame
	print("SHOTS_DONE")
	get_tree().quit(0)

func _make(model: String) -> Node3D:
	if model == "":
		var h := PaperHero.new(); h.scripted = true; h.mode = "locked"; add_child(h)
		h.set_physics_process(false)
		return h
	var n: Node3D = (load("res://assets/sughayyir/%s.glb" % model) as PackedScene).instantiate()
	add_child(n)
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var m: MeshInstance3D = mi
		for s in m.mesh.get_surface_count():
			var mat = m.get_active_material(s)
			if mat is StandardMaterial3D:
				var d: StandardMaterial3D = mat.duplicate(); d.rim_enabled = true; d.rim = 0.3; d.rim_tint = 0.5
				m.set_surface_override_material(s, d)
	return n

func _aabb(n: Node3D) -> AABB:
	var out := AABB(); var first := true
	for mi in n.find_children("*", "VisualInstance3D", true, false):
		if not (mi is MeshInstance3D) or not mi.visible or not mi.is_visible_in_tree(): continue
		var b: AABB = mi.global_transform * mi.get_aabb()
		out = b if first else out.merge(b); first = false
	return out
