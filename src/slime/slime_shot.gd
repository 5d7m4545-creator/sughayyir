class_name SlimeShot
extends Node3D
## A thrown drop of slime. Hits enemies/targets; on the ground it splats, slides to the edge and is lost for good.

const GRAV := 22.0
var vel := Vector3.ZERO
var owner_slime: Node
var state := "fly"   # fly / slide
var life := 3.0
var power := 1.0
var mesh: MeshInstance3D
static var _mesh: SphereMesh
static var _mat: StandardMaterial3D

func launch(from: Vector3, v: Vector3, who: Node, pwr := 1.0) -> void:
	global_position = from; vel = v; owner_slime = who; power = pwr
	if _mesh == null:
		_mesh = SphereMesh.new(); _mesh.radius = 0.16; _mesh.height = 0.3; _mesh.radial_segments = 12; _mesh.rings = 6
		_mat = StandardMaterial3D.new(); _mat.albedo_color = Color(0.2, 0.95, 0.8, 0.85); _mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_mat.emission_enabled = true; _mat.emission = Color(0.1, 0.7, 0.6); _mat.roughness = 0.1
	mesh = MeshInstance3D.new(); mesh.mesh = _mesh; mesh.material_override = _mat
	mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mesh.scale = Vector3.ONE * pwr
	add_child(mesh)

func _physics_process(dt: float) -> void:
	life -= dt
	if life <= 0.0:
		queue_free(); return
	if state == "fly":
		vel.y -= GRAV * dt
		var to := global_position + vel * dt
		var q := PhysicsRayQueryParameters3D.create(global_position, to, Build.L_WORLD | Build.L_ENEMY | Build.L_TRIGGER)
		q.collide_with_areas = true
		var hit := get_world_3d().direct_space_state.intersect_ray(q)
		if hit:
			var c: Object = hit.collider
			var tgt: Node = c as Node
			while tgt and not tgt.has_method("on_shot") and tgt.get_parent() is Node3D:
				tgt = tgt.get_parent()
			if tgt and tgt.has_method("on_shot"):
				tgt.on_shot(self, hit.position)
				_burst(hit.position); queue_free(); return
			global_position = hit.position + hit.normal * 0.12
			Game.sfx("splat", 1.2)
			if hit.normal.y > 0.6:
				state = "slide"; life = 1.4
				vel = Vector3(vel.x, 0, vel.z).normalized() * 3.5
				mesh.scale = Vector3(1.6, 0.35, 1.6) * power
			else:
				_burst(hit.position); queue_free()
			return
		global_position = to
		mesh.scale = Vector3(1.0, 1.0 + vel.length() * 0.02, 1.0) * power
		if vel.length() > 0.1: mesh.look_at(global_position + vel, Vector3.UP if abs(vel.normalized().y) < 0.98 else Vector3.RIGHT)
	else:
		# the lost piece slides away and shrinks into the floor seams
		global_position += vel * dt
		vel = vel.move_toward(Vector3.ZERO, 2.0 * dt)
		mesh.scale = mesh.scale.lerp(Vector3.ZERO, 1.0 - exp(-1.6 * dt))

func _burst(p: Vector3) -> void:
	var parent := get_parent()
	if parent and parent.has_method("spawn_burst"):
		parent.spawn_burst(p, Color(0.3, 1.0, 0.85), 10)
	else:
		get_tree().call_group("fx", "spawn_burst", p, Color(0.3, 1.0, 0.85), 10)
