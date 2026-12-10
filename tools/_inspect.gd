extends SceneTree
func _walk(n: Node, d: int) -> void:
	var s := "  ".repeat(d) + n.name + " <" + n.get_class() + ">"
	if n is MeshInstance3D:
		var m: Mesh = n.mesh
		s += " surf=%d" % m.get_surface_count()
		if m is ArrayMesh:
			var bs := []
			for i in m.get_blend_shape_count(): bs.append(m.get_blend_shape_name(i))
			s += " blend=" + str(bs)
		s += " aabb=" + str(n.get_aabb())
		for i in m.get_surface_count():
			var mat = m.surface_get_material(i)
			s += " mat%d=%s" % [i, mat.resource_name if mat else "-"]
	if n is Skeleton3D: s += " bones=%d" % n.get_bone_count()
	print(s)
	for c in n.get_children(): _walk(c, d + 1)
func _init() -> void:
	for p in OS.get_cmdline_user_args():
		print("== ", p)
		var sc: PackedScene = load(p)
		var n := sc.instantiate(); _walk(n, 0)
		if n.has_node("AnimationPlayer"): print(n.get_node("AnimationPlayer").get_animation_list())
	quit()
