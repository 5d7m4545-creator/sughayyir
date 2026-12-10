extends SceneTree
## Bakes the procedural zones into scenes: merges static meshes per material (few draw calls),
## gives detail meshes a fading visibility range, and saves res://zones/<name>.tscn.
## Run: godot --headless -s tools/bake.gd

func _init() -> void:
	var names := ["room", "u1", "u2", "u3", "u4"]
	var ok := true
	for n in names:
		var z: Node3D
		match n:
			"room": z = Ch1Zones.room()
			"u1": z = Ch1Zones.u1()
			"u2": z = Ch1Zones.u2()
			"u3": z = Ch1Zones.u3()
			_: z = Ch1Zones.u4()
		var st: Node3D = z.get_node("Static")
		var merged := Node3D.new(); merged.name = "Merged"; z.add_child(merged)
		Build.merge_static(st, merged)
		var chunks := Build.merge_chunks(z.get_node("Details"))
		print("  %s: %d detail chunks" % [n, chunks])
		for mi in z.get_node("Details").find_children("*", "GeometryInstance3D", true, false):
			if mi is GeometryInstance3D and mi.visibility_range_end == 0.0:
				Build.fade(mi, 60.0, 12.0)
		_own(z, z)
		var ps := PackedScene.new()
		var err := ps.pack(z)
		if err != OK:
			push_error("pack failed for %s: %s" % [n, err]); ok = false; continue
		err = ResourceSaver.save(ps, "res://zones/%s.tscn" % n)
		var meshes := z.find_children("*", "MeshInstance3D", true, false).size()
		print("baked %s: %d mesh instances, err=%s" % [n, meshes, err])
		if err != OK: ok = false
		z.free()
	quit(0 if ok else 1)

func _own(n: Node, root: Node) -> void:
	for c in n.get_children():
		c.owner = root
		_own(c, root)
