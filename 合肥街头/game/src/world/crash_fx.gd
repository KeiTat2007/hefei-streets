class_name CrashFx
extends Node3D
## 撞人之后的画面和声音：掉在地上的东西、碎灯片、刹车声。结果由房主定，这里只管显示。

const MAX := 40
const LIFE := 45.0
const G := 9.8

class Bit extends RefCounted:
	var node: Node3D
	var v := Vector3.ZERO
	var spin := Vector3.ZERO
	var t := 0.0
	var life := LIFE
	var floor_y := 0.0
	var rest := false
	var size := 0.04

var w: World
var bits: Array[Bit] = []
var ray := PhysicsRayQueryParameters3D.new()
static var _mesh := {}

func setup(world: World) -> void:
	w = world
	ray.collision_mask = 1

func struck(id: int, car: int, v: float, how: String, at: Vector3) -> void:
	var c := w.cars[car]
	var n := w.npcs.list[id]
	var loud := clampf(v / 14.0, 0.0, 1.0)
	Sfx.at("bump", at, -11.0 + loud * 9.0, 1.12 - loud * 0.25)
	if v > 5.0:
		Sfx.at("skid", c.global_position, -13.0 + loud * 7.0, randf_range(0.94, 1.08))
	if how == "hood" or how == "over":
		Sfx.at("knock_metal%d" % (randi() % 3), at, -6.0, 0.7)
	if w.me and w.me.car == car:
		w.cam.shake = maxf(w.cam.shake, clampf(v * 0.035, 0.05, 0.45))
	if DisplayServer.get_name() == "headless" or w.cam.global_position.distance_to(at) > 90.0:
		return
	if how != "stagger" or n.id % 2 == 0:
		_spill(n, c.vel, at)
	if v > 11.0 and c.broke & 3:
		_shards(c)

func _spill(n: Npcs.Npc, v: Vector3, at: Vector3) -> void:
	var what: Array = [["phone", "bag"], ["books", "bag"], ["cup", "phone"], ["takeout", "phone"], ["umbrella"]][n.id % 5]
	if n.lane:
		what = ["takeout", "phone"]
	for k: String in what:
		var b := Bit.new()
		b.node = _item(k)
		b.size = {"phone": 0.008, "bag": 0.10, "books": 0.03, "cup": 0.04, "takeout": 0.09, "umbrella": 0.03}[k]
		b.v = v * randf_range(0.35, 0.65) + Vector3(randf_range(-1.6, 1.6), randf_range(1.6, 3.4), randf_range(-1.6, 1.6))
		b.spin = Vector3(randf_range(-9, 9), randf_range(-7, 7), randf_range(-9, 9))
		_add(b, at + Vector3(randf_range(-0.2, 0.2), 1.0, randf_range(-0.2, 0.2)))

func _shards(c: Car) -> void:
	var f := c.forward()
	var r := Vector3(-f.z, 0, f.x)
	for i in 8:
		var b := Bit.new()
		b.node = _item("shard")
		b.size = 0.006
		b.life = 25.0
		b.v = c.vel * 0.5 + f * randf_range(0.5, 2.5) + Vector3(randf_range(-1, 1), randf_range(0.4, 2.2), randf_range(-1, 1))
		b.spin = Vector3(randf_range(-14, 14), randf_range(-9, 9), randf_range(-14, 14))
		_add(b, c.global_position + f * (float(c.spec.len) * 0.5 + 0.05) + r * (0.62 if c.broke & 2 else -0.62) + Vector3(0, 0.68, 0))

## 一根带叶子的断枝，cell 是叶簇贴图第几格
func branch(cell: int, v: Vector3, at: Vector3, s: float) -> void:
	var b := Bit.new()
	b.node = _twig(cell)
	b.node.scale = Vector3.ONE * s
	b.size = 0.10 * s
	b.v = v * randf_range(0.25, 0.8) + Vector3(randf_range(-3.0, 3.0), randf_range(1.0, 4.5), randf_range(-3.0, 3.0))
	b.spin = Vector3(randf_range(-7, 7), randf_range(-7, 7), randf_range(-7, 7))
	_add(b, at)

static func _twig(cell: int) -> MeshInstance3D:
	var k := "twig%d" % cell
	if not _mesh.has(k):
		var q := MeshKit.new()
		q.tube("flat", Vector3(0, 0, -0.55), Vector3(0.05, 0.03, 0.35), 0.022, 0.008, 5, Color(0.22, 0.16, 0.11), Vector2(0.9, 0))
		q.tube("flat", Vector3(0.02, 0.01, -0.15), Vector3(-0.22, 0.05, 0.22), 0.012, 0.005, 4, Color(0.22, 0.16, 0.11), Vector2(0.9, 0))
		var m := q.single({"flat": WorldMats.get_mat("flat")})
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		st.set_normal(Vector3.UP)
		var u := Vector2(cell % 4, cell / 4) / Vector2(4, 3)
		for c: Array in [[Vector3(0.03, 0.04, 0.22), 0.0, 0.25], [Vector3(-0.18, 0.07, 0.12), 1.1, -0.35]]:
			var bs := Basis(Vector3.UP, c[1]) * Basis(Vector3.RIGHT, c[2])
			for f: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
				st.set_uv(u + f / Vector2(4, 3))
				st.add_vertex(c[0] + bs * Vector3(f.x - 0.5, 0, f.y - 0.5) * 0.85)
		var mat := StandardMaterial3D.new()
		mat.albedo_texture = load("res://assets/tex/leafs.png")
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		mat.alpha_scissor_threshold = 0.36
		mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		mat.albedo_color = Color(0.72, 0.76, 0.66)
		mat.roughness = 0.75
		st.set_material(mat)
		_mesh[k] = st.commit(m)
	var n := MeshInstance3D.new()
	n.mesh = _mesh[k]
	n.visibility_range_end = 70.0
	return n

func _add(b: Bit, at: Vector3) -> void:
	while bits.size() >= MAX:
		bits[0].node.queue_free()
		bits.pop_front()
	add_child(b.node)
	b.node.global_position = at
	b.node.rotation = Vector3(randf() * TAU, randf() * TAU, 0)
	ray.from = at + b.v * 0.4 * Vector3(1, 0, 1) + Vector3(0, 0.4, 0)
	ray.to = ray.from - Vector3(0, 5, 0)
	var h := get_world_3d().direct_space_state.intersect_ray(ray)
	b.floor_y = h.position.y if h else MapData.H(at.x, at.z)
	bits.append(b)

func _process(dt: float) -> void:
	for i in range(bits.size() - 1, -1, -1):
		var b := bits[i]
		b.t += dt
		if b.t > b.life:
			b.node.queue_free()
			bits.remove_at(i)
			continue
		if b.rest:
			continue
		b.v.y -= G * dt
		var m := b.v * dt
		ray.from = b.node.global_position
		ray.to = ray.from + Vector3(m.x, 0, m.z) * 1.5
		if m.length() > 0.02 and get_world_3d().direct_space_state.intersect_ray(ray):
			b.v.x *= -0.2
			b.v.z *= -0.2
			m = Vector3(0, m.y, 0)
		b.node.global_position += m
		b.node.rotation += b.spin * dt
		if b.node.global_position.y < b.floor_y + b.size:
			b.node.global_position.y = b.floor_y + b.size
			b.v = Vector3(b.v.x * 0.55, -b.v.y * 0.28, b.v.z * 0.55)
			b.spin *= 0.4
			if absf(b.v.y) < 0.5 and Vector2(b.v.x, b.v.z).length() < 0.35:
				b.rest = true
				b.node.rotation = Vector3(0, b.node.rotation.y, 0)

static func _item(k: String) -> MeshInstance3D:
	if not _mesh.has(k):
		var q := MeshKit.new()
		match k:
			"phone":
				q.box("flat", Vector3(-0.037, -0.005, -0.077), Vector3(0.037, 0.005, 0.077), Color(0.05, 0.05, 0.06), Vector2(0.25, 0), "nsewtb")
				q.box("flat", Vector3(-0.033, 0.005, -0.071), Vector3(0.033, 0.0056, 0.071), Color(0.35, 0.46, 0.58), Vector2(0.2, 0), "t")
			"bag":
				q.box("flat", Vector3(-0.17, -0.10, -0.22), Vector3(0.17, 0.08, 0.22), Color(0.10, 0.14, 0.22), Vector2(0.9, 0), "nsewtb")
				q.box("flat", Vector3(-0.12, 0.08, -0.12), Vector3(0.12, 0.12, 0.16), Color(0.13, 0.18, 0.28), Vector2(0.9, 0), "nsewt")
				for x: float in [-0.10, 0.10]:
					q.tube("flat", Vector3(x, -0.10, -0.18), Vector3(x, -0.12, 0.18), 0.014, 0.014, 6, Color(0.06, 0.08, 0.12), Vector2(0.9, 0))
			"books":
				q.box("flat", Vector3(-0.10, -0.03, -0.14), Vector3(0.10, 0.0, 0.14), Color(0.55, 0.13, 0.10), Vector2(0.7, 0), "nsewtb")
				q.box("flat", Vector3(-0.07, 0.0, -0.15), Vector3(0.12, 0.022, 0.12), Color(0.86, 0.84, 0.78), Vector2(0.8, 0), "nsewt")
				q.box("flat", Vector3(-0.11, 0.022, -0.12), Vector3(0.08, 0.04, 0.14), Color(0.12, 0.30, 0.50), Vector2(0.7, 0), "nsewt")
			"cup":
				q.tube("flat", Vector3(0, 0, -0.08), Vector3(0, 0, 0.06), 0.032, 0.042, 12, Color(0.88, 0.84, 0.76), Vector2(0.6, 0), true)
				q.tube("flat", Vector3(0, 0, 0.06), Vector3(0, 0, 0.075), 0.045, 0.045, 12, Color(0.20, 0.12, 0.08), Vector2(0.5, 0), true)
			"takeout":
				q.box("flat", Vector3(-0.11, -0.09, -0.08), Vector3(0.11, 0.09, 0.08), Color(0.86, 0.80, 0.66), Vector2(0.9, 0), "nsewtb")
				q.box("flat", Vector3(-0.113, -0.02, -0.083), Vector3(0.113, 0.04, 0.083), Color(0.82, 0.40, 0.06), Vector2(0.9, 0), "nsew")
			"umbrella":
				q.tube("flat", Vector3(0, 0, -0.30), Vector3(0, 0, 0.22), 0.012, 0.035, 8, Color(0.10, 0.20, 0.30), Vector2(0.8, 0), true)
				q.tube("flat", Vector3(0, 0, 0.22), Vector3(0, 0, 0.34), 0.012, 0.012, 6, Color(0.10, 0.07, 0.05), Vector2(0.5, 0), true)
			"shard":
				q.box("flat", Vector3(-0.022, -0.003, -0.014), Vector3(0.022, 0.003, 0.014), Color(0.82, 0.86, 0.88), Vector2(0.1, 0), "nsewtb")
		_mesh[k] = q.single({"flat": WorldMats.get_mat("flat")})
	var m := MeshInstance3D.new()
	m.mesh = _mesh[k]
	m.visibility_range_end = 60.0
	return m
