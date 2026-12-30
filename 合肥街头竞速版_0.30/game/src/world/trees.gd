class_name Trees
extends Node3D
## 树被撞时的画面：树冠晃、掉叶子、断枝乱飞、留个树桩。断不断由 Knock 说了算，这里只管显示。
## 大树撞不倒，但照样晃、照样掉叶子和细枝。

const CELL := 8.0
## 原尺寸的高、冠幅半径、树干半径、叶簇贴图第几格、散叶颜色
const KIND := {
	"t_plane": [11.5, 4.7, 0.21, 0, Color(0.23, 0.30, 0.08)],
	"t_camphor": [8.8, 3.9, 0.17, 2, Color(0.13, 0.25, 0.06)],
	"t_osm": [3.5, 1.6, 0.06, 4, Color(0.10, 0.20, 0.06)],
	"t_ginkgo": [9.2, 2.6, 0.12, 6, Color(0.28, 0.38, 0.09)],
	"t_cherry": [5.2, 3.0, 0.13, 8, Color(0.80, 0.55, 0.62)],
	"t_meta": [14.5, 2.4, 0.15, 10, Color(0.17, 0.27, 0.07)],
	"t_cedar": [9.8, 3.4, 0.15, 11, Color(0.10, 0.17, 0.10)],
}
const MAX_LEAF := 6                    ## 同时最多几团叶子
const MAX_TWIG := 4
const SWAY := 1.6

static var inst: Trees

var w: World
var ref := []                          ## [网格键, 组号, 第几个]
var pos := PackedVector3Array()
var grid := {}
var _bufs := {}
var _cd := {}                          ## 编号 -> 什么时候撞的，半秒内不重复
var _sway := {}                        ## 编号 -> [轴, 幅度, 过了多久]
var _leaf: Array[CPUParticles3D] = []
var _twig: Array[CPUParticles3D] = []
var _ln := 0
var _tn := 0
var shakes := 0                        ## 累计晃了多少次、撞断多少棵，给测试看
var breaks := 0

func setup(world: World) -> void:
	w = world
	inst = self
	for k: String in MapData.idx.inst:
		if not KIND.has(k.left(-1)):
			continue
		var gs: Array = MapData.idx.inst[k]
		for gi in gs.size():
			var g: Array = gs[gi]
			var b := MapData.part([g[4], g[5]]).to_float32_array()
			_bufs[[k, gi]] = b
			for j in int(g[0]):
				var p := Vector3(b[j * 16 + 3] + g[1], b[j * 16 + 7] + g[2], b[j * 16 + 11] + g[3])
				var c := Vector2i(floori(p.x / CELL), floori(p.z / CELL))
				if not grid.has(c):
					grid[c] = PackedInt32Array()
				grid[c].append(pos.size())
				pos.append(p)
				ref.append([k, gi, j])

func _exit_tree() -> void:
	if inst == self:
		inst = null

func near(p: Vector3, r := 0.9) -> int:
	var best := -1
	for x in range(floori((p.x - r) / CELL), floori((p.x + r) / CELL) + 1):
		for z in range(floori((p.z - r) / CELL), floori((p.z + r) / CELL) + 1):
			for i: int in grid.get(Vector2i(x, z), PackedInt32Array()):
				var d := Vector2(pos[i].x - p.x, pos[i].z - p.z).length()
				if d < r and absf(pos[i].y - p.y) < 3.0:
					r = d
					best = i
	return best

func size_of(i: int) -> float:
	var b: PackedFloat32Array = _bufs[[ref[i][0], ref[i][1]]]
	return b[int(ref[i][2]) * 16 + 5]

## 车或骑车的人撞在 at。撞的要是棵树，就晃一下。房主告诉大家，开车的人本机先晃
func struck(at: Vector3, v: Vector3, m: float) -> void:
	var i := near(at)
	if i < 0 or w.now() - float(_cd.get(i, -9.0)) < 0.5:
		return
	if w.host:
		Net.event("ks", [i, v, m])
	else:
		on_shake(i, v, m)

## 事件：撞得晃了，没断
func on_shake(i: int, v: Vector3, m: float) -> void:
	if i < 0 or i >= pos.size() or w.now() - float(_cd.get(i, -9.0)) < 0.5:
		return
	_cd[i] = w.now()
	shakes += 1
	var k: Array = KIND[String(ref[i][0]).left(-1)]
	var push := v.length() * m / 1350.0                       # 同样的车速，车越重晃得越厉害
	var stiff := pow(float(k[2]) * size_of(i) / 0.06, 1.5)
	var a := clampf(push * 0.05 / stiff, 0.004, 0.10)
	var ax := Vector3.UP.cross(Vector3(v.x, 0, v.z))
	if ax.length() > 0.01:
		_sway[i] = [ax.normalized(), a, 0.0]
	Sfx.at("step_grass%d" % (i % 4), pos[i] + Vector3(0, 2, 0), clampf(-10.0 + push, -10.0, 2.0), 0.75)
	burst(i, v * 0.25, clampf(push / 14.0, 0.15, 0.7), push > 7.0)

func _physics_process(dt: float) -> void:
	for i: int in _sway.keys():
		var s: Array = _sway[i]
		s[2] += dt
		if Knock.inst and Knock.inst.gone_tree(i):
			_sway.erase(i)
			continue
		var t: float = s[2]
		_pose(i, Basis(s[0], sin(t * 11.0) * s[1] * maxf(0.0, 1.0 - t / SWAY)))
		if t >= SWAY:
			_sway.erase(i)

func _pose(i: int, r: Basis) -> void:
	var q: Array = ref[i]
	var b: PackedFloat32Array = _bufs[[q[0], q[1]]]
	var o: int = int(q[2]) * 16
	var x := Transform3D(r * Basis(Vector3(b[o], b[o + 4], b[o + 8]), Vector3(b[o + 1], b[o + 5], b[o + 9]), Vector3(b[o + 2], b[o + 6], b[o + 10])), Vector3(b[o + 3], b[o + 7], b[o + 11]))
	for mm: MultiMesh in Scatter.mms.get([q[0], q[1]], []):
		mm.set_instance_transform(q[2], x)

## 断了：叶子炸开、细枝乱飞、几根带叶子的断枝落在地上
func snap(i: int, v: Vector3) -> void:
	breaks += 1
	_cd[i] = w.now()
	_sway.erase(i)
	burst(i, v, 1.0, true)
	if DisplayServer.get_name() == "headless" or w.cam.global_position.distance_to(pos[i]) > 90.0:
		return
	var k: Array = KIND[String(ref[i][0]).left(-1)]
	var s := size_of(i)
	for n in 5 if s * float(k[0]) < 5.0 else 8:
		w.fx.branch(int(k[3]), v, pos[i] + Vector3(randf_range(-0.6, 0.6), float(k[0]) * s * randf_range(0.25, 0.6), randf_range(-0.6, 0.6)), randf_range(0.6, 1.2))

func burst(i: int, v: Vector3, much: float, twigs: bool) -> void:
	if DisplayServer.get_name() == "headless" or w.cam == null or w.cam.global_position.distance_to(pos[i]) > 110.0:
		return
	var k: Array = KIND[String(ref[i][0]).left(-1)]
	var s := size_of(i)
	var h := float(k[0]) * s
	var r := float(k[1]) * s
	if _leaf.size() < MAX_LEAF:
		_leaf.append(_make(true))
	var p := _leaf[_ln % _leaf.size()]
	_ln += 1
	var mt: StandardMaterial3D = p.mesh.surface_get_material(0)
	mt.albedo_color = Color(k[4]) * 1.35
	mt.backlight = Color(k[4]) * 0.4
	p.amount = maxi(8, int([150, 260, 360][Settings.quality] * much))
	p.global_position = pos[i] + Vector3(0, h * 0.62, 0)
	p.emission_box_extents = Vector3(r * 0.7, h * 0.24, r * 0.7)
	p.direction = (Vector3(v.x, 0, v.z).normalized() + Vector3(0, 0.12, 0)).normalized()
	p.initial_velocity_min = 0.3 + v.length() * 0.10
	p.initial_velocity_max = 1.4 + v.length() * 0.30
	p.restart()
	if not twigs:
		return
	if _twig.size() < MAX_TWIG:
		_twig.append(_make(false))
	p = _twig[_tn % _twig.size()]
	_tn += 1
	p.amount = maxi(4, int(14 * much))
	p.global_position = pos[i] + Vector3(0, h * 0.45, 0)
	p.emission_box_extents = Vector3(r * 0.4, h * 0.2, r * 0.4)
	p.direction = (Vector3(v.x, 0, v.z).normalized() + Vector3(0, 0.7, 0)).normalized()
	p.initial_velocity_min = 1.0 + v.length() * 0.2
	p.initial_velocity_max = 2.5 + v.length() * 0.6
	p.restart()

func _make(leaf: bool) -> CPUParticles3D:
	var n := CPUParticles3D.new()
	var mat := StandardMaterial3D.new()
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.roughness = 0.8
	if leaf:
		mat.backlight_enabled = true
		var st := SurfaceTool.new()                                # 三片朝向不同的叶子算一粒，省粒子数
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for q: Array in [[Vector3(0, 0, 0), Vector3(0.4, 0.3, 0.2)], [Vector3(0.22, 0.12, -0.10), Vector3(1.7, 1.2, 0.5)], [Vector3(-0.16, -0.14, 0.18), Vector3(-0.9, 2.4, 1.1)]]:
			var b := Basis.from_euler(q[1])
			st.set_normal((b.z + Vector3(0, 1.2, 0)).normalized())
			for f: Vector2 in [Vector2(-1, 0), Vector2(0, -0.55), Vector2(1, 0), Vector2(-1, 0), Vector2(1, 0), Vector2(0, 0.55)]:
				st.add_vertex(q[0] + b * Vector3(f.x * 0.07, f.y * 0.07, 0))
		st.set_material(mat)
		n.mesh = st.commit()
	else:
		mat.albedo_color = Color(0.24, 0.17, 0.11)
		var st := SurfaceTool.new()                                # 三根朝向不同的算一粒。粒子只会绕竖轴转，方向要做在网格里
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for q: Array in [[Vector3(0, 0, 0), Vector3(0.5, 0.3, 1.1), 0.17], [Vector3(0.3, 0.2, -0.2), Vector3(1.4, 1.9, 0.4), 0.11], [Vector3(-0.25, -0.2, 0.3), Vector3(-0.8, 2.7, 1.9), 0.22]]:
			var b := Basis.from_euler(q[1])
			for a in 3:
				var u := b * Vector3(cos(a * TAU / 3.0), 0, sin(a * TAU / 3.0)) * 0.012
				var v := b * Vector3(cos((a + 1) * TAU / 3.0), 0, sin((a + 1) * TAU / 3.0)) * 0.012
				var h := b * Vector3(0, float(q[2]), 0)
				st.set_normal((u + v).normalized())
				for w_: Vector3 in [u - h, v - h, v + h, u - h, v + h, u + h]:
					st.add_vertex(q[0] + w_)
		st.set_material(mat)
		n.mesh = st.commit()
		n.amount = 14
	n.emitting = false
	n.one_shot = true
	n.explosiveness = 0.92
	n.lifetime = 3.2 if leaf else 1.3
	n.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	n.gravity = Vector3(0, -2.6 if leaf else -9.8, 0)
	n.damping_min = 0.8 if leaf else 0.0
	n.damping_max = 2.2 if leaf else 0.4
	n.spread = 60.0 if leaf else 50.0
	n.angular_velocity_min = -420.0
	n.angular_velocity_max = 420.0
	n.particle_flag_rotate_y = true
	n.angle_max = 360.0
	n.scale_amount_min = 0.6
	n.scale_amount_max = 1.5
	add_child(n)
	return n

## 断口：一截树桩，顶上露出浅色木茬
static func stump(r: float) -> MeshInstance3D:
	var q := MeshKit.new()
	q.tube("flat", Vector3(0, -0.25, 0), Vector3(0, 0.20, 0), r * 1.3, r * 1.1, 9, Color(0.21, 0.16, 0.11), Vector2(0.95, 0))
	q.tube("flat", Vector3(0, 0.20, 0), Vector3(r * 0.5, 0.20 + r * 1.4, 0), r * 1.05, r * 0.15, 7, Color(0.66, 0.52, 0.34), Vector2(0.9, 0), true)
	q.tube("flat", Vector3(-r * 0.3, 0.18, r * 0.3), Vector3(-r * 0.7, 0.20 + r * 0.9, r * 0.5), r * 0.5, r * 0.08, 5, Color(0.60, 0.46, 0.29), Vector2(0.9, 0), true)
	var m := MeshInstance3D.new()
	m.mesh = q.single({"flat": WorldMats.get_mat("flat")})
	m.visibility_range_end = 90.0
	return m
