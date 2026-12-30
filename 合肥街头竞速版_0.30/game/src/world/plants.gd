class_name Plants
extends Node3D
## 树篱和灌木：不当墙。车压过去会倒伏、掉叶子、略微减速；人和自行车能钻过去，只是慢一点。
## 减速只看植物原来的位置，和倒没倒无关，这样房主和各台机器算出来一样。倒伏和掉叶只是画面，各台机器自己按车的位置算。

const CELL := 4.0
const BACK := 20.0                     ## 没人看见多少秒以后扶起来

static var inst: Plants

var w: World
var ref := []                          ## [种类, 组号, 第几个]
var pos := PackedVector3Array()
var ext := PackedVector3Array()        ## 半长、高、半宽
var ax := PackedVector2Array()         ## 长边方向
var grid := {}
var flat := {}                         ## 编号 -> 没人看见多久
var crushed := 0                       ## 累计压倒多少，给测试看
var _bufs := {}
var _t := 0.0
var _puffs: Array[CPUParticles3D] = []
var _pn := 0

func setup(world: World) -> void:
	w = world
	inst = self
	for k: String in ["hedge", "bush"]:
		var gs: Array = MapData.idx.inst.get(k, [])
		for gi in gs.size():
			var g: Array = gs[gi]
			var b := MapData.part([g[4], g[5]]).to_float32_array()
			_bufs[[k, gi]] = b
			for j in int(g[0]):
				var o := j * 16
				var x := Vector3(b[o], b[o + 4], b[o + 8])
				var i := pos.size()
				ref.append([k, gi, j])
				pos.append(Vector3(b[o + 3] + g[1], b[o + 7] + g[2], b[o + 11] + g[3]))
				ext.append(Vector3(x.length() * 0.5, b[o + 5], Vector3(b[o + 2], b[o + 6], b[o + 10]).length() * 0.5) * (Vector3.ONE if k == "hedge" else Vector3(0.8, 1.0, 0.8)))
				ax.append(Vector2(x.x, x.z).normalized())
				var r := ext[i].x
				for u in range(-ceili(r / CELL), ceili(r / CELL) + 1):          # 长的一段跨好几格
					var c := _cell(pos[i].x + ax[i].x * clampf(u * CELL, -r, r), pos[i].z + ax[i].y * clampf(u * CELL, -r, r))
					if not grid.has(c):
						grid[c] = PackedInt32Array()
					if not i in grid[c]:
						grid[c].append(i)

func _exit_tree() -> void:
	if inst == self:
		inst = null

func _cell(x: float, z: float) -> Vector2i:
	return Vector2i(floori(x / CELL), floori(z / CELL))

## 一个朝 f、半长 hl、半宽 hw 的方块压着哪些植物。脚底高度 p.y
func under(p: Vector3, f: Vector2, hl: float, hw: float) -> PackedInt32Array:
	var out := PackedInt32Array()
	var a := _cell(p.x - hl - 1.0, p.z - hl - 1.0)
	var b := _cell(p.x + hl + 1.0, p.z + hl + 1.0)
	var r := Vector2(-f.y, f.x)
	for x in range(a.x, b.x + 1):
		for z in range(a.y, b.y + 1):
			for i: int in grid.get(Vector2i(x, z), PackedInt32Array()):
				if i in out or p.y < pos[i].y - 0.7 or p.y > pos[i].y + ext[i].y * 0.7 or ext[i].y < 0.3:
					continue
				var d := Vector2(pos[i].x - p.x, pos[i].z - p.z)
				var e := ext[i]
				var n := Vector2(-ax[i].y, ax[i].x)
				if absf(d.dot(f)) > hl + absf(ax[i].dot(f)) * e.x + absf(n.dot(f)) * e.z or absf(d.dot(r)) > hw + absf(ax[i].dot(r)) * e.x + absf(n.dot(r)) * e.z:
					continue
				if absf(d.dot(ax[i])) > e.x + absf(ax[i].dot(f)) * hl + absf(ax[i].dot(r)) * hw or absf(d.dot(n)) > e.z + absf(n.dot(f)) * hl + absf(n.dot(r)) * hw:
					continue
				out.append(i)
	return out

## 车这一步该掉多少速度（米/秒）
func drag_car(c: Car, sp: float, dt: float) -> float:
	var f := c.forward()
	var n := under(c.global_position, Vector2(f.x, f.z).normalized(), float(c.spec.len) * 0.5, float(c.spec.w) * 0.5).size()
	return minf(sp * 0.2, minf(3.0, n * 0.8) * (0.4 + sp * 0.09) * dt) if n else 0.0

func drag_man(p: Vector3) -> bool:
	return not under(p, Vector2(0, 1), 0.2, 0.2).is_empty()

# ---------- 画面 ----------
func _physics_process(dt: float) -> void:
	if w == null or w.cam == null:
		return
	for c in w.cars:
		if c.vel.length_squared() < 0.5 or w.me == null or c.global_position.distance_squared_to(w.me.global_position) > 14400.0:
			continue
		var f := c.forward()
		for i in under(c.global_position, Vector2(f.x, f.z).normalized(), float(c.spec.len) * 0.5, float(c.spec.w) * 0.5):
			if flat.has(i):
				flat[i] = 0.0
				continue
			flat[i] = 0.0
			crushed += 1
			_show(i, true)
			var v := c.vel.length()
			Sfx.at("step_grass%d" % (i % 4), pos[i], clampf(-8.0 + v * 0.6, -8.0, 2.0), 0.7)
			_puff(i, c.vel)
	_t += dt
	if _t >= 1.0:
		_t = 0.0
		for i: int in flat.keys():
			flat[i] = float(flat[i]) + 1.0 if w.props.unseen(pos[i]) else 0.0
			if flat[i] >= BACK:
				flat.erase(i)
				_show(i, false)

func _show(i: int, down: bool) -> void:
	var q: Array = ref[i]
	var b: PackedFloat32Array = _bufs[[q[0], q[1]]]
	var o: int = int(q[2]) * 16
	var x := Transform3D(Basis(Vector3(b[o], b[o + 4], b[o + 8]), Vector3(b[o + 1], b[o + 5], b[o + 9]), Vector3(b[o + 2], b[o + 6], b[o + 10])), Vector3(b[o + 3], b[o + 7], b[o + 11]))
	if down:
		x.basis.y *= 0.24
		x.basis.z *= 1.25
	for mm: MultiMesh in Scatter.mms.get([q[0], q[1]], []):
		mm.set_instance_transform(q[2], x)

func _puff(i: int, v: Vector3) -> void:
	if DisplayServer.get_name() == "headless" or w.cam.global_position.distance_to(pos[i]) > 70.0:
		return
	if _puffs.size() < 8:
		var n := CPUParticles3D.new()
		var m := QuadMesh.new()
		m.size = Vector2(0.075, 0.045)
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(0.13, 0.24, 0.06)
		mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		mat.roughness = 0.8
		m.material = mat
		n.mesh = m
		n.one_shot = true
		n.explosiveness = 0.95
		n.amount = 34
		n.lifetime = 1.5
		n.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
		n.gravity = Vector3(0, -5.0, 0)
		n.damping_min = 1.0
		n.damping_max = 2.5
		n.spread = 55.0
		n.angular_velocity_min = -400.0
		n.angular_velocity_max = 400.0
		n.particle_flag_rotate_y = true
		n.angle_max = 360.0
		n.scale_amount_min = 0.6
		n.scale_amount_max = 1.4
		add_child(n)
		_puffs.append(n)
	var p := _puffs[_pn % _puffs.size()]
	_pn += 1
	p.global_position = pos[i] + Vector3(0, ext[i].y * 0.5, 0)
	p.emission_box_extents = Vector3(minf(ext[i].x, 0.9), ext[i].y * 0.4, minf(ext[i].x, 0.9))
	p.direction = (Vector3(v.x, 0, v.z).normalized() + Vector3(0, 0.9, 0)).normalized()
	p.initial_velocity_min = 0.8 + v.length() * 0.1
	p.initial_velocity_max = 2.0 + v.length() * 0.35
	p.restart()
