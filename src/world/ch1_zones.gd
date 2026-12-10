class_name Ch1Zones
## Builds the room (hub) and the four under-bed zones of chapter 1. Run by tools/bake.gd, which merges the
## static meshes per material and saves each zone as its own scene (res://zones/*.tscn) for threaded loading.
## Layout (meters, floor y=0): bag/hub around the origin, bed from z=-28 to z=-114 (x −20..20), slats at y≈11.

const BED_Z0 := -28.0
const BED_Z1 := -114.0
const BED_X := 20.0
const SLAT_Y := 11.2
const BEAM_Y := 9.0
const ARENA := Vector3(0, 0, -104)

static var R := RandomNumberGenerator.new()

static func _root(name: String) -> Node3D:
	var r := Node3D.new(); r.name = name
	var st := Node3D.new(); st.name = "Static"; r.add_child(st)
	var dt := Node3D.new(); dt.name = "Details"; r.add_child(dt)
	var mk := Node3D.new(); mk.name = "Markers"; r.add_child(mk)
	var lt := Node3D.new(); lt.name = "Lights"; r.add_child(lt)
	return r

static func marker(r: Node3D, kind: String, pos: Vector3, meta := {}) -> Marker3D:
	var m := Marker3D.new(); m.position = pos; m.set_meta("kind", kind)
	for k in meta: m.set_meta(k, meta[k])
	m.name = "%s_%d" % [kind, r.get_node("Markers").get_child_count()]
	r.get_node("Markers").add_child(m)
	return m

static func omni(r: Node3D, pos: Vector3, col: Color, energy: float, rng: float) -> void:
	var l := OmniLight3D.new(); l.position = pos; l.light_color = col; l.light_energy = energy; l.omni_range = rng
	l.omni_attenuation = 1.2; l.shadow_enabled = false
	l.distance_fade_enabled = true; l.distance_fade_begin = 45.0; l.distance_fade_length = 12.0
	r.get_node("Lights").add_child(l)

static func drops(r: Node3D, center: Vector3, n: int, spread := 2.0) -> void:
	for i in n:
		var a := i * TAU / n
		marker(r, "drop", center + Vector3(cos(a) * spread * R.randf_range(0.4, 1.0), 0.0, sin(a) * spread * R.randf_range(0.4, 1.0)))

static func drop_line(r: Node3D, a: Vector3, b: Vector3, n: int) -> void:
	for i in n:
		marker(r, "drop", a.lerp(b, float(i) / max(1, n - 1)))

static func wood() -> Material: return Build.surf("wood", Color("c98a55"), Color("8a5532"), 0.5)
static func dark_wood() -> Material: return Build.surf("wood", Color("7a4a2e"), Color("4e2c1a"), 0.6)

static func crumple(parent: Node, pos: Vector3, r: float, col := Color("f4efe2")) -> MeshInstance3D:
	var sm := SphereMesh.new(); sm.radius = r; sm.height = r * 2.0; sm.radial_segments = 10; sm.rings = 6
	var mi := Build.sphere(parent, r, pos, Build.surf("paper", col, col.darkened(0.15), 3.0), Vector3(1.0, 0.8, 1.1))
	mi.rotation = Vector3(R.randf() * 3, R.randf() * 3, R.randf() * 3)
	return mi

# ═════════════════════════ ROOM (hub) ═════════════════════════
static func room() -> Node3D:
	R.seed = 11
	var r := _root("room")
	var st := r.get_node("Static"); var dt := r.get_node("Details")
	# floor, walls, baseboards
	Build.box(st, Vector3(90, 1, 170), Vector3(0, -0.5, -45), wood())
	var wall := Build.surf("fabric", Color("4b6cb7"), Color("3a539b"), 0.25)
	Build.box(st, Vector3(90, 70, 2), Vector3(0, 35, -131), wall)          # back wall (headboard side)
	Build.box(st, Vector3(2, 70, 170), Vector3(-45, 35, -45), wall)
	Build.box(st, Vector3(2, 70, 170), Vector3(45, 35, -45), wall)
	Build.box(st, Vector3(90, 70, 2), Vector3(0, 35, 40), wall)
	for z in [-130.0, 39.0]:
		Build.box(st, Vector3(90, 2.5, 0.6), Vector3(0, 1.25, z + (0.9 if z < 0 else -0.9)), Build.mat(Color("f1e6d0"), 0.6), Vector3.ZERO, false)
	for x in [-44.0, 44.0]:
		Build.box(st, Vector3(0.6, 2.5, 170), Vector3(x + (0.9 if x < 0 else -0.9), 1.25, -45), Build.mat(Color("f1e6d0"), 0.6), Vector3.ZERO, false)
	# rug around the bag
	Build.fit(st, "rug_rectangle_stripes_A", Vector3(30, 0.3, 26), Vector3(-4, 0.15, 4), Vector3.ZERO, Vector3.ZERO, Color("ff5d73", 0.9))
	Build.fit(st, "rug_oval_B", Vector3(22, 0.3, 16), Vector3(30, 0.15, 26), Vector3(0, 0.3, 0), Vector3.ZERO, Color("ffb703", 0.9))
	# ── the trash bag (spawn) ──
	var bag := Build.sphere(st, 5.0, Vector3(-8, 4.0, 2), Build.surf("plastic", Color("4a6272"), Color("34475a"), 1.5), Vector3(1.0, 0.9, 0.95), true)
	bag.name = "Bag"
	Build.cyl(st, 3.2, 1.2, Vector3(-8, 8.8, 2), Build.surf("plastic", Color("3a4458"), Color("2b3340"), 2.0), Vector3.ZERO, false, 18, 2.4)
	for i in 7:  # crumpled papers spilling out of the bag
		crumple(dt, Vector3(-9 + R.randf_range(-5, 3), 0.6, 2 + R.randf_range(4, 8)), R.randf_range(0.6, 1.0))
	for i in 3:
		crumple(st, Vector3(-8 + R.randf_range(-2, 2), 9.0, 2 + R.randf_range(-1.5, 1.5)), 0.9)
	marker(r, "spawn", Vector3(-3.0, 0.6, 8.0))
	marker(r, "bag", Vector3(-8, 0, 2))
	marker(r, "checkpoint", Vector3(-2, 0, 10), {"id": "hub"})
	# tutorial: drops, book stairs (jump), toy box wall (wall stick) with a ledge on top
	drop_line(r, Vector3(0, 0.0, 6), Vector3(8, 0.0, 0), 6)
	var cols := [Color("e63946"), Color("457b9d"), Color("2a9d8f"), Color("f4a261"), Color("8338ec")]
	for i in 5:
		Build.book(st, Vector3(10 + i * 2.4, 0, -2), Vector3(4.5, 1.0 * (i + 1), 3.2), cols[i % 5], R.randf_range(-0.1, 0.1))
	marker(r, "drop", Vector3(19, 6.0, -2))
	Build.fit(st, "cabinet_small", Vector3(8, 7, 7), Vector3(24, 3.5, 8), Vector3(0, -PI / 2, 0), Vector3.ZERO, Color("ffbe0b", 0.9)).name = "ToyBox"
	Build.solid(st, Vector3(8, 7, 7), Vector3(24, 3.5, 8))
	marker(r, "secret", Vector3(24, 7.2, 8), {"id": "c1_toybox"})
	# desk (huge legs) and a chair
	for p in [Vector3(30, 0, -10), Vector3(42, 0, -10), Vector3(30, 0, 14), Vector3(42, 0, 14)]:
		Build.solid(st, Vector3(2, 34, 2), p + Vector3(0, 17, 0))
	Build.solid(st, Vector3(16, 1.6, 30), Vector3(36, 34.8, 2))
	Build.fit(st, "table_medium_long", Vector3(16, 35.6, 30), Vector3(36, 17.8, 2), Vector3(0, PI / 2, 0))
	Build.place(dt, "book_set", Vector3(38, 35.6, -6), 9.0, -PI / 2)
	Build.place(dt, "lamp_table", Vector3(38, 35.6, 9), 6.0, 0.0, Color(0, 0, 0, 0), false, Color("ffd6a5", 0.6))
	Build.place(dt, "cactus_small_A", Vector3(33, 35.6, 12), 6.0)
	Build.place(st, "chair_B", Vector3(26, 0, 4), 16.0, PI / 2, Color("ff7b54", 0.85), true)
	# letter blocks, a ball, crayons, a toy car
	var letters := ["ص", "غ", "ي", "ر"]
	for i in 4:
		var bp := Vector3(4 + i * 3.4, 0, 18 + (i % 2))
		Build.box(st, Vector3(2.6, 2.6, 2.6), bp + Vector3(0, 1.3, 0), Build.surf("plastic", cols[i], cols[i].lightened(0.3), 1.0), Vector3(0, R.randf_range(-0.3, 0.3), 0))
		var lb := Label3D.new(); lb.text = letters[i]; lb.font = load("res://assets/fonts/NotoKufiArabic-Bold.ttf"); lb.font_size = 180; lb.pixel_size = 0.008
		lb.position = bp + Vector3(0, 1.4, 1.32); lb.modulate = Color.WHITE; lb.outline_size = 24; lb.outline_modulate = Color(0, 0, 0, 0.4); dt.add_child(lb)
	Build.sphere(st, 3.0, Vector3(-24, 3.0, -8), Build.surf("plastic", Color("06d6a0"), Color("ffffff"), 0.7), Vector3.ONE, true)
	for i in 6:
		Build.pencil(dt, Vector3(-16 + i * 1.3, 0.3, 16 + R.randf_range(-1, 1)), Vector3(0, R.randf_range(-0.5, 0.5), 0), Color.from_hsv(i / 6.0, 0.75, 0.95), 4.0, 0.3, false)
	_car(st, Vector3(-22, 0, 16), Color("ef476f"))
	# posters / stickers on the walls
	for i in 5:
		var q := QuadMesh.new(); q.size = Vector2(10, 7)
		var mt := StandardMaterial3D.new(); mt.albedo_texture = Build.label_tex("poster%d" % i); mt.roughness = 0.9
		var pp := Vector3(-30 + i * 15, 20 + (i % 2) * 6, 38.9)
		Build.fit(dt, "pictureframe_large_B", Vector3(12.2, 9.0, 1.0), pp + Vector3(0, 0, -0.4), Vector3(0, PI, 0))
		var mi := MeshInstance3D.new(); mi.mesh = q; mi.material_override = mt; mi.position = pp + Vector3(0, 0, -1.0); mi.rotation.y = PI
		dt.add_child(mi)
	# more of the boy's room: shelf, dresser, armchair, floor lamp, pillows
	Build.fit(dt, "shelf_B_large_decorated", Vector3(6, 9.8, 26), Vector3(-41.5, 24, -2), Vector3(0, PI / 2, 0))
	Build.place(st, "cabinet_medium_decorated", Vector3(38, 0, -42), 10.0, -PI / 2, Color(0, 0, 0, 0), true)
	Build.place(st, "armchair_pillows", Vector3(-31, 0, 26), 10.0, PI * 0.8, Color("8338ec", 0.8), true)
	Build.place(dt, "lamp_standing", Vector3(-38, 0, -16), 9.0, 0.0, Color(0, 0, 0, 0), false, Color("ffd6a5", 0.7))
	Build.place(dt, "pillow_A", Vector3(-18, 0, 27), 9.0, 0.4, Color("06d6a0", 0.8))
	Build.place(dt, "pillow_B", Vector3(-12, 0, 30), 8.0, -0.3, Color("ff006e", 0.8))
	# charger cable from the wall to the desk
	Build.cable(dt, PackedVector3Array([Vector3(44, 3, -30), Vector3(40, 0.25, -28), Vector3(30, 0.25, -24), Vector3(31, 0.25, -12), Vector3(31, 20, -10.6)]), 0.22, Color("f8f9fa"))
	Build.box(st, Vector3(0.4, 3, 2.4), Vector3(44.2, 3, -30), Build.mat(Color("f8f9fa"), 0.4))
	# night lamp on the wall: warm glow
	Build.sphere(dt, 1.6, Vector3(-43.5, 14, -10), Build.mat(Color("ffd6a5"), 0.4, 3.0))
	omni(r, Vector3(-38, 14, -10), Color("ffb870"), 3.0, 60.0)
	omni(r, Vector3(-6, 12, 6), Color("ffd29a"), 1.6, 26.0)
	# ── the bed (outside): legs, frame, mattress, blanket, skirt with a crawl gap in front ──
	_bed_outside(r)
	marker(r, "bed_hint", Vector3(0, 0.6, BED_Z0 + 3))
	marker(r, "load", Vector3(0, 2, BED_Z0 + 8), {"zones": "u1", "box": Vector3(40, 10, 10)})
	marker(r, "event", Vector3(0, 1, BED_Z0 - 1.5), {"event": "enter_bed", "box": Vector3(36, 3, 2)})
	return r

static func _car(st: Node, p: Vector3, col: Color) -> void:
	Build.box(st, Vector3(5, 1.6, 2.6), p + Vector3(0, 1.4, 0), Build.surf("plastic", col, col.lightened(0.2), 1.0))
	Build.box(st, Vector3(2.6, 1.2, 2.4), p + Vector3(-0.4, 2.8, 0), Build.mat(Color("a8dadc"), 0.1), Vector3.ZERO, false)
	for w in [Vector3(-1.6, 0.6, 1.3), Vector3(1.6, 0.6, 1.3), Vector3(-1.6, 0.6, -1.3), Vector3(1.6, 0.6, -1.3)]:
		Build.cyl(st, 0.65, 0.5, p + w, Build.mat(Color("222222"), 0.8), Vector3(PI / 2, 0, 0), false, 14)

static func _bed_outside(r: Node3D) -> void:
	var st := r.get_node("Static"); var dt := r.get_node("Details")
	var zc := (BED_Z0 + BED_Z1) / 2.0; var zl := BED_Z0 - BED_Z1
	for p in [Vector3(-BED_X, 0, BED_Z0), Vector3(BED_X, 0, BED_Z0)]:
		var cs := CylinderShape3D.new(); cs.radius = 1.3; cs.height = SLAT_Y + 1.0
		Build.body(st, cs, p + Vector3(0, (SLAT_Y + 1.0) / 2, 0))
	Build.solid(st, Vector3(BED_X * 2 + 2, 2.2, 1.2), Vector3(0, SLAT_Y - 1.0, BED_Z0))   # front rail
	Build.solid(st, Vector3(BED_X * 2 + 3, 6, zl + 2), Vector3(0, SLAT_Y + 3.2, zc))       # mattress
	var bv := Node3D.new(); bv.name = "BedVisual"; r.add_child(bv)   # not merged: hidden while the slime is under the bed
	Build.fit(bv, "bed_single_B", Vector3(BED_X * 2 + 6, SLAT_Y + 9.0, zl + 18), Vector3(0, (SLAT_Y + 9.0) / 2, zc - 6.0), Vector3.ZERO, Vector3.ZERO, Color("ff7b54", 0.9))
	# skirt: fabric hanging to 1.0 m above the floor in front (crawl gap), to the floor on the sides
	var skirt := Build.surf("fabric", Color("ffd6e0"), Color("f4acb7"), 1.2)
	Build.box(st, Vector3(BED_X * 2, SLAT_Y - 2.0, 0.3), Vector3(0, 1.0 + (SLAT_Y - 2.0) / 2, BED_Z0 + 0.7), skirt)
	for x in [-BED_X - 0.6, BED_X + 0.6]:
		Build.box(st, Vector3(0.3, SLAT_Y - 0.5, zl), Vector3(x, (SLAT_Y - 0.5) / 2, zc), skirt)
	for i in 20:  # pleats
		Build.box(dt, Vector3(0.5, SLAT_Y - 2.2, 0.4), Vector3(-BED_X + 1 + i * 2.0, 1.1 + (SLAT_Y - 2.2) / 2, BED_Z0 + 0.95), Build.mat(Color("f4acb7"), 0.95), Vector3.ZERO, false)
	# the sleeping boy's giant hand dangling over the edge (moves when he turns)
	var hand := Node3D.new(); hand.name = "Hand"; hand.position = Vector3(10, SLAT_Y + 7.0, BED_Z0 + 1.0); r.get_node("Details").add_child(hand)
	var skin := Build.mat(Color("f1c27d"), 0.7)
	Build.box(hand, Vector3(3.4, 7.0, 1.6), Vector3(0, -3.0, 0.4), Build.mat(Color("5e60ce"), 0.9), Vector3.ZERO, false)  # pajama sleeve
	Build.sphere(hand, 1.9, Vector3(0, -7.4, 0.9), skin, Vector3(1.0, 0.7, 0.6))
	for f in 4:
		Build.cyl(hand, 0.38, 2.2, Vector3(-1.2 + f * 0.8, -8.6, 1.0), skin, Vector3(0.2, 0, 0), false, 8)

# ═════════════════════════ shared under-bed shell ═════════════════════════
static func _under_shell(r: Node3D, z0: float, z1: float) -> void:
	var st := r.get_node("Static"); var dt := r.get_node("Details")
	var zl := z0 - z1; var zc := (z0 + z1) / 2.0
	Build.box(st, Vector3(BED_X * 2, 0.6, zl), Vector3(0, SLAT_Y + 0.3, zc), dark_wood())  # underside of the bed (ceiling)
	var n := int(zl / 3.0)
	for i in n:  # slats with gaps (walkable ceiling for sticking)
		Build.box(dt, Vector3(BED_X * 2, 0.4, 1.6), Vector3(0, SLAT_Y - 0.2, z0 - 1.5 - i * 3.0), wood(), Vector3.ZERO, false)
	# dust patches + fluff on the floor
	for i in int(zl / 2.5):
		var p := Vector3(R.randf_range(-BED_X + 1, BED_X - 1), 0.03, R.randf_range(z1 + 1, z0 - 1))
		Build.box(dt, Vector3(R.randf_range(1.5, 4.0), 0.04, R.randf_range(1.5, 4.0)), p, Build.mat(Color("8d86a0"), 1.0), Vector3(0, R.randf() * 3, 0), false)
		if i % 2 == 0:
			Build.sphere(dt, R.randf_range(0.25, 0.6), p + Vector3(0, 0.2, 0), Build.mat(Color("b9b2c8"), 1.0), Vector3(1, 0.6, 1))
	# warm light leaking under the skirt + glowing strips
	omni(r, Vector3(0, 6, z0 - 2), Color("ffb36b"), 1.3, 22.0)
	omni(r, Vector3(-12, 3, zc), Color("8f7bff"), 0.9, 20.0)
	omni(r, Vector3(12, 3, zc), Color("ff7ab8"), 0.8, 20.0)
	for x in [-BED_X + 0.3, BED_X - 0.3]:
		Build.box(dt, Vector3(0.1, 0.25, zl), Vector3(x, 0.15, zc), Build.mat(Color("ffcf8a"), 0.5, 2.0), Vector3.ZERO, false)

# ═════════════════════════ U1: entrance — size gate (small gap or smash the cardboard when big) ═════════════════════════
static func u1() -> Node3D:
	R.seed = 21
	var r := _root("u1")
	var st := r.get_node("Static"); var dt := r.get_node("Details")
	var z0 := BED_Z0; var z1 := -46.0
	_under_shell(r, z0, z1)
	Build.box(st, Vector3(BED_X * 2, 0.6, z0 - z1 + 2), Vector3(0, -0.3, (z0 + z1) / 2), Build.surf("wood", Color("a8754a"), Color("6e4429"), 0.5), Vector3.ZERO, true)
	marker(r, "checkpoint", Vector3(0, 0, z0 - 3), {"id": "u1"})
	# junk wall across the room at z=-40: shoebox (left), cardboard panel (middle), book pile (right)
	var shoe := Build.surf("cardboard", Color("e76f51"), Color("c0533a"), 1.5)
	Build.box(st, Vector3(16, 6, 6), Vector3(-12, 3 + 0.66, -40), shoe)               # shoebox raised on erasers → gap 0.66 high
	for x in [-19.0, -5.0]:
		Build.box(st, Vector3(1.2, 0.66, 5.5), Vector3(x, 0.33, -40), Build.surf("plastic", Color("ff8fb1"), Color("ffffff"), 4.0))
	Build.box(st, Vector3(16, 0.4, 6.2), Vector3(-12, 6.86, -40), Build.mat(Color("264653"), 0.7), Vector3.ZERO, false)  # lid
	var tag := Label3D.new(); tag.text = "👟"; tag.font_size = 200; tag.pixel_size = 0.01; tag.position = Vector3(-12, 4, -36.9); dt.add_child(tag)
	marker(r, "cardboard", Vector3(-1.5, 0, -40), {"size": Vector3(5, 5, 0.6)})
	for i in 5:  # book pile (right side) — too high to climb
		Build.book(st, Vector3(10, i * 1.6, -40), Vector3(14, 1.6, 6), [Color("6a4c93"), Color("1982c4"), Color("8ac926"), Color("ffca3a"), Color("ff595e")][i], 0.0)
	Build.box(st, Vector3(1, 12, 6), Vector3(17.6, 6, -40), Build.mat(Color("6a4c93")), Vector3.ZERO, true)
	Build.box(st, Vector3(1, 12, 6), Vector3(-20.4, 6, -40), Build.mat(Color("e76f51")), Vector3.ZERO, true)
	# drops before the wall (enough to grow big) and dust mites guarding them
	drops(r, Vector3(6, 0, -34), 7, 3.0)
	drops(r, Vector3(-8, 0, -32), 4, 2.0)
	marker(r, "mite", Vector3(5, 0.1, -33))
	marker(r, "mite", Vector3(-6, 0.1, -35))
	marker(r, "mite", Vector3(12, 0.1, -31))
	# lost toys for detail
	Build.brick(st, Vector3(-14, 0, -31), Color("ff595e"), 0.4, 1.0)
	Build.brick(st, Vector3(14, 0, -44), Color("1982c4"), -0.3, 1.0)
	for i in 4:
		Build.pencil(dt, Vector3(R.randf_range(-16, 16), 0.3, R.randf_range(-45, -30)), Vector3(0, R.randf() * 3, 0), Color.from_hsv(R.randf(), 0.7, 0.95), 5.0, 0.3, false)
	Build.fit(dt, "coin", Vector3(1.8, 0.25, 1.8), Vector3(-11, 0.125, -45), Vector3.ZERO, Vector3(PI / 2, 0, 0))  # a coin
	crumple(dt, Vector3(-3, 0.6, -44), 0.8, Color("ffffff"))
	# secret: on top of the shoebox (stick to its wall and climb)
	marker(r, "secret", Vector3(-15, 7.3, -40), {"id": "c1_shoebox"})
	marker(r, "load", Vector3(0, 2, -38), {"zones": "u2", "box": Vector3(40, 8, 8)})
	marker(r, "event", Vector3(0, 1, -36), {"event": "gate_hint", "box": Vector3(40, 4, 2)})
	return r

# ═════════════════════════ U2: the dust sea — jumps, pencil rail, sock snakes, catapult ═════════════════════════
static func u2() -> Node3D:
	R.seed = 31
	var r := _root("u2")
	var st := r.get_node("Static"); var dt := r.get_node("Details")
	var z0 := -46.0; var z1 := -66.0
	_under_shell(r, z0, z1)
	# the floor here is a sea of dust: falling in sends you back (kill plane) — platforms rise above it
	var dust := StandardMaterial3D.new(); dust.albedo_color = Color("9c94b0"); dust.roughness = 1.0
	Build.box(st, Vector3(BED_X * 2, 0.6, z0 - z1), Vector3(0, -0.6, (z0 + z1) / 2), dust, Vector3.ZERO, true)
	for i in 60:
		Build.sphere(dt, R.randf_range(0.4, 1.0), Vector3(R.randf_range(-19, 19), -0.1, R.randf_range(z1 + 0.5, z0 - 0.5)), Build.mat(Color("b4acc8"), 1.0), Vector3(1.4, 0.5, 1.4))
	marker(r, "kill", Vector3(0, 0.2, (z0 + z1) / 2), {"box": Vector3(40, 0.6, z0 - z1)})
	# start platform
	Build.book(st, Vector3(0, 0, -48.5), Vector3(12, 1.4, 5), Color("2a9d8f"), 0.0)
	marker(r, "checkpoint", Vector3(0, 1.4, -48), {"id": "u2"})
	# hop path: bricks with growing gaps
	var hops := [Vector3(-3, 0, -53), Vector3(-6.5, 0, -55.5), Vector3(-3.5, 0, -58.5)]
	for i in hops.size():
		Build.brick(st, hops[i], [Color("ff595e"), Color("ffca3a"), Color("8ac926")][i], 0.0, 1.2)
		marker(r, "drop", hops[i] + Vector3(0, 1.9, 0))
	# middle island (sock pile) with a sock snake and the rail start
	Build.book(st, Vector3(4, 0, -55), Vector3(8, 1.6, 7), Color("f4a261"), 0.2)
	Build.sock(dt, Vector3(2.5, 1.6, -54), Color("ef476f"), 0.4, false)
	Build.sock(dt, Vector3(6, 1.6, -57), Color("118ab2"), -0.6, false)
	marker(r, "snake", Vector3(4.5, 1.6, -55.5))
	# pencil rail from the middle island across the dust to the far island
	var rail_pts := PackedVector3Array([Vector3(6.5, 1.7, -53), Vector3(12, 2.8, -56), Vector3(15, 2.4, -61), Vector3(10, 1.7, -64.5)])
	marker(r, "rail", Vector3.ZERO, {"points": rail_pts})
	for i in rail_pts.size() - 1:  # the rail itself: long pencils end to end
		var a := rail_pts[i]; var b := rail_pts[i + 1]
		var mid := (a + b) * 0.5; var d := b - a
		var pn := Build.pencil(dt, mid, Vector3.ZERO, [Color("ffca3a"), Color("8ac926"), Color("1982c4")][i], d.length() + 0.6, 0.32, false)
		pn.transform = Transform3D(Basis.looking_at(d, Vector3.UP), mid); pn.rotate_object_local(Vector3.UP, PI / 2)
	# far island with the catapult and a dust mite
	Build.book(st, Vector3(6, 0, -63), Vector3(12, 1.6, 5), Color("6a4c93"), 0.0)
	marker(r, "catapult", Vector3(4, 1.6, -63))
	marker(r, "mite", Vector3(9, 1.8, -63))
	drops(r, Vector3(9, 1.6, -63.5), 3, 1.2)
	# the high ledge the catapult reaches (box tower), leading into the climb (u3)
	Build.fit(st, "cabinet_small", Vector3(6, 4.6, 5), Vector3(-1, 2.3, -63.5), Vector3(0, PI / 2, 0), Vector3.ZERO, Color("219ebc", 0.9))
	Build.solid(st, Vector3(6, 4.6, 5), Vector3(-1, 2.3, -63.5))
	marker(r, "drop", Vector3(-1, 4.9, -63.5))
	marker(r, "hint_catapult", Vector3(4, 1.6, -63))
	# hair spiders hanging from the slats over the rail
	marker(r, "spider", Vector3(13, 8.5, -58))
	marker(r, "secret", Vector3(-14, 2.2, -60), {"id": "c1_dustsea"})
	Build.book(st, Vector3(-14, 0, -60), Vector3(5, 1.4, 4), Color("ff595e"), 0.5)   # far-off secret island (reach by stick+jump from the slats)
	marker(r, "load", Vector3(0, 3, -60), {"zones": "u3,-room", "box": Vector3(40, 8, 6)})
	return r

# ═════════════════════════ U3: side-view climb between two books, then the beam chase ═════════════════════════
static func u3() -> Node3D:
	R.seed = 41
	var r := _root("u3")
	var st := r.get_node("Static"); var dt := r.get_node("Details")
	var z0 := -66.0; var z1 := -94.0
	_under_shell(r, z0, z1)
	var dust := StandardMaterial3D.new(); dust.albedo_color = Color("9c94b0"); dust.roughness = 1.0
	Build.box(st, Vector3(BED_X * 2, 0.6, z0 - z1), Vector3(0, -0.6, (z0 + z1) / 2), dust, Vector3.ZERO, true)
	marker(r, "kill", Vector3(0, 0.2, (z0 + z1) / 2), {"box": Vector3(40, 0.6, z0 - z1)})
	# two giant upright books form a shaft: wall-stick + wall-jump up (side view, plane x=0)
	Build.fit(st, "book_single", Vector3(6, 10.5, 1.6), Vector3(0, 5.25, -66.8), Vector3.ZERO, Vector3(0, PI / 2, 0), Color("ffca3a", 0.9))
	Build.solid(st, Vector3(6, 10.5, 1.6), Vector3(0, 5.25, -66.8))
	Build.fit(st, "book_single", Vector3(6, 8.6, 1.6), Vector3(0, 4.3, -71.2), Vector3.ZERO, Vector3(0, PI / 2, 0), Color("1982c4", 0.9))
	Build.solid(st, Vector3(6, 8.6, 1.6), Vector3(0, 4.3, -71.2))
	Build.fit(st, "book_set", Vector3(6, 4.6, 3.2), Vector3(0, 2.3, -69.0), Vector3(0, PI / 2, 0))  # shaft floor
	Build.solid(st, Vector3(6, 4.6, 3.2), Vector3(0, 2.3, -69.0))
	Build.box(st, Vector3(3, 0.3, 1.2), Vector3(0, 7.0, -68.0), Build.mat(Color("ff595e"), 0.4))  # small ledge (eraser)
	marker(r, "side", Vector3(0, 7.5, -68.5), {"box": Vector3(6, 7, 6), "normal": Vector3.RIGHT})
	marker(r, "checkpoint", Vector3(0, 4.6, -69), {"id": "u3_climb"})
	marker(r, "drop", Vector3(0, 7.6, -68.0))
	# the beam (center support of the bed): a long narrow run at y=9
	Build.box(st, Vector3(1.9, 1.2, 26), Vector3(0, BEAM_Y - 0.6, -80.5), wood())
	Build.box(st, Vector3(2.1, 0.5, 0.5), Vector3(0, BEAM_Y - 1.4, -72), dark_wood(), Vector3.ZERO, false)
	for z in [-74.0, -82.0, -90.0]:  # support posts down to the floor
		Build.box(st, Vector3(1.2, BEAM_Y - 1.2, 1.2), Vector3(0, (BEAM_Y - 1.2) / 2, z), dark_wood())
	marker(r, "checkpoint", Vector3(0, BEAM_Y, -70.5), {"id": "u3_beam"})
	marker(r, "event", Vector3(0, BEAM_Y + 1, -73), {"event": "chase", "box": Vector3(3, 3, 1.5)})
	# obstacles along the beam: a sock to jump, gaps, drops
	for o in [[-78.0, Color("ef476f")], [-86.0, Color("06d6a0")]]:  # pillows lying on the beam
		Build.fit(st, "pillow_B", Vector3(1.9, 0.9, 1.0), Vector3(0, BEAM_Y + 0.45, o[0]), Vector3(0, PI / 2, 0), Vector3.ZERO, Color(o[1], 0.9))
		Build.solid(st, Vector3(1.9, 0.9, 1.0), Vector3(0, BEAM_Y + 0.45, o[0]))
	drop_line(r, Vector3(0, BEAM_Y, -75), Vector3(0, BEAM_Y, -92), 7)
	marker(r, "secret", Vector3(0, SLAT_Y - 1.2, -84), {"id": "c1_beam"})   # stick to the slats above the beam
	marker(r, "load", Vector3(0, BEAM_Y, -76), {"zones": "u4,-u1", "box": Vector3(6, 6, 4)})
	return r

# ═════════════════════════ U4: Dust Lord arena ═════════════════════════
static func u4() -> Node3D:
	R.seed = 51
	var r := _root("u4")
	var st := r.get_node("Static"); var dt := r.get_node("Details")
	var z0 := -94.0; var z1 := BED_Z1
	_under_shell(r, z0, z1)
	Build.box(st, Vector3(BED_X * 2, 0.6, z0 - z1 + 2), Vector3(0, -0.3, (z0 + z1) / 2), Build.surf("wood", Color("a8754a"), Color("6e4429"), 0.5), Vector3.ZERO, true)
	Build.box(st, Vector3(BED_X * 2 + 4, 26, 2), Vector3(0, 13, BED_Z1 - 1.0), dark_wood())  # headboard/back
	# ring of junk around the arena (keeps the fight readable, blocks the view out)
	for i in 16:
		var a := i * TAU / 16.0
		var p := ARENA + Vector3(cos(a), 0, sin(a)) * 11.5
		if p.z > -95.5 and abs(p.x) < 4: continue  # opening where you drop in from the beam
		var h := R.randf_range(3.5, 7.0)
		var c := Color.from_hsv(R.randf(), 0.6, 0.9)
		match i % 4:
			0: Build.book(st, p, Vector3(5, h * 0.5, 4), c, a)
			1:
				Build.fit(st, "cabinet_small", Vector3(4, h, 4), p + Vector3(0, h / 2, 0), Vector3(0, a, 0), Vector3.ZERO, Color(c, 0.85))
				Build.solid(st, Vector3(4, h, 4), p + Vector3(0, h / 2, 0), Vector3(0, a, 0))
			2:
				Build.fit(st, "book_set", Vector3(4.4, h, 4.4), p + Vector3(0, h / 2, 0), Vector3(0, a, 0), Vector3.ZERO, Color(c, 0.6))
				var cs := CylinderShape3D.new(); cs.radius = 2.2; cs.height = h
				Build.body(st, cs, p + Vector3(0, h / 2, 0))
			3: Build.brick(st, p, c, a, 1.6)
	# the junk pile (phase 2) at the back
	var junk := ["pillow_A", "book_set", "pillow_B", "pictureframe_standing_A", "chair_stool", "book_single", "pictureframe_small_C"]
	for i in 7:
		var jsz := Vector3(R.randf_range(2, 4), R.randf_range(0.8, 1.6), R.randf_range(2, 4))
		Build.fit(st, junk[i], jsz, ARENA + Vector3(R.randf_range(-3, 3), 0.4 + i * 0.25, -6.5 + R.randf_range(-1.5, 1.5)), Vector3(0, R.randf() * 3, 0), Vector3.ZERO, Color(Color.from_hsv(R.randf(), 0.7, 0.95), 0.8))
	# cover blocks (hide behind them during the inhale)
	for p in [Vector3(-4, 0, 1), Vector3(4.5, 0, 0), Vector3(0, 0, 4.5)]:
		var cr := Vector3(0, R.randf(), 0)
		Build.fit(st, "cabinet_small", Vector3(2.6, 2.6, 2.6), ARENA + p + Vector3(0, 1.3, 0), cr, Vector3.ZERO, Color("ffbe0b", 0.9))
		Build.solid(st, Vector3(2.6, 2.6, 2.6), ARENA + p + Vector3(0, 1.3, 0), cr)
	# the toy vacuum cleaner (phase 3)
	var vac := Node3D.new(); vac.name = "Vacuum"; vac.position = ARENA + Vector3(-8, 0, 4); vac.rotation.y = -0.9; st.add_child(vac)
	Build.box(vac, Vector3(3, 2.6, 4.5), Vector3(0, 1.3, 0), Build.surf("plastic", Color("ff006e"), Color("ffffff"), 1.0))
	Build.cyl(vac, 0.9, 4.0, Vector3(0, 1.0, -4.0), Build.mat(Color("3a86ff"), 0.3), Vector3(PI / 2, 0, 0), true, 14)
	Build.cyl(vac, 1.5, 0.8, Vector3(0, 1.0, -6.2), Build.mat(Color("222222"), 0.5), Vector3(PI / 2, 0, 0), false, 18, 1.0)
	marker(r, "vac_cone", ARENA + Vector3(-8, 0, 4) + Vector3(0, 0, -9.0).rotated(Vector3.UP, -0.9))
	marker(r, "vac_switch", ARENA + Vector3(-8, 0, 4) + Vector3(0, 0, 3.6).rotated(Vector3.UP, -0.9))
	marker(r, "boss", ARENA + Vector3(0, 0, -4))
	marker(r, "event", ARENA + Vector3(0, 1, 8.5), {"event": "boss_intro", "box": Vector3(10, 3, 3)})
	marker(r, "checkpoint", ARENA + Vector3(0, 0, 8.5), {"id": "u4"})
	drops(r, ARENA + Vector3(5, 0, 5), 4, 1.5)
	drops(r, ARENA + Vector3(-5, 0, -3), 4, 1.5)
	drops(r, ARENA + Vector3(6, 0, -4), 3, 1.5)
	return r
