class_name FarCars
extends Node3D
## 地图尽头水马外面那一截路上的车：只有样子，没有碰撞，玩家走不到那里。
## 位置只由世界时钟决定，联机时各台机器看到的一样。

const KINDS: Array[String] = ["sedan", "suv", "hatch"]
const PAINT: Array[Color] = [Color(.86, .86, .85), Color(.08, .08, .09), Color(.45, .46, .48), Color(.40, .06, .06), Color(.10, .16, .30), Color(.75, .76, .78)]

var w: World
var loops: Array[Dictionary] = []        ## p 点，t 开到这里要多久，all 一圈多久
var mm: Array[MultiMesh] = []
var cars: Array[Vector3i] = []           ## 哪一圈、车型、在这种车型里排第几
var phase: Array[float] = []

func setup(world: World) -> void:
	w = world
	for raw: Array in MapData.logic.get("far", []):
		var p := PackedVector3Array()
		var t := PackedFloat32Array()
		var acc := 0.0
		for i in raw.size() + 1:
			var a: Array = raw[i % raw.size()]
			var q := MapData.at(a[0], a[1])
			if i > 0:
				acc += p[i - 1].distance_to(q) / float(a[2])
			p.append(q)
			t.append(acc)
		loops.append({"p": p, "t": t, "all": acc})
	var n := [0, 0, 0]
	for l in loops.size():
		var k := maxi(2, int(loops[l].all / 11.0))
		for i in k:
			var kd := (l + i) % 3
			cars.append(Vector3i(l, kd, n[kd]))
			phase.append((i + 0.35 * sin(i * 2.4 + l)) / k)
			n[kd] += 1
	for kd in 3:
		var m := MultiMesh.new()
		m.transform_format = MultiMesh.TRANSFORM_3D
		m.use_colors = true
		m.mesh = CarModel.parked_mesh(KINDS[kd])
		m.instance_count = n[kd]
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = m
		mi.custom_aabb = AABB(Vector3(-700, -20, -700), Vector3(2000, 60, 2000))
		add_child(mi)
		mm.append(m)
	for i in cars.size():
		mm[cars[i].y].set_instance_color(cars[i].z, PAINT[(i * 5 + cars[i].x) % PAINT.size()])

func _process(_dt: float) -> void:
	for i in cars.size():
		var l := loops[cars[i].x]
		mm[cars[i].y].set_instance_transform(cars[i].z, spot(l, fposmod(w.clock + phase[i] * l.all, l.all)))

static func spot(l: Dictionary, at: float) -> Transform3D:
	var t: PackedFloat32Array = l.t
	var p: PackedVector3Array = l.p
	var i := clampi(t.bsearch(at), 1, t.size() - 1)
	var a := p[i - 1].lerp(p[i], inverse_lerp(t[i - 1], t[i], at))
	var j := i % (p.size() - 1)
	var d := (p[i] - p[i - 1]).normalized().lerp((p[j + 1] - p[j]).normalized(), inverse_lerp(t[i - 1], t[i], at))
	return Transform3D(Basis.looking_at(d, Vector3.UP), a)
