class_name Knock
extends Node3D
## 能撞倒、推开、骑走的街道物件：隔离桩、标志杆、路灯、护栏、长椅、道闸、锥桶、垃圾桶、店口的杂物、单车和电动车。
## 平时只是批量渲染的一个实例加一块静止碰撞；被碰到才换成真正的刚体，人走远以后悄悄放回原处。
## 倒没倒、停在哪由房主说了算；开车的人本机先算，免得撞上去要等一拍。

enum { HOME, DOWN, RIDDEN, LEFT }
## 半尺寸、中心高、质量、车速到多少才撞得动、额外掉多少车速、声音、人跑过去能不能碰倒
const KIN := {
	"cone": [Vector3(0.17, 0.33, 0.17), 0.33, 3.0, 0.3, 0.0, "plastic", true],
	"bollard": [Vector3(0.07, 0.39, 0.07), 0.39, 22.0, 1.2, 0.8, "metal", false],
	"signp": [Vector3(0.05, 1.20, 0.05), 1.20, 14.0, 1.2, 0.4, "metal", false],
	"signr": [Vector3(0.05, 1.20, 0.05), 1.20, 14.0, 1.2, 0.4, "metal", false],
	"bin": [Vector3(0.42, 0.48, 0.20), 0.48, 32.0, 2.0, 0.2, "plastic", false],
	"ybar": [Vector3(0.75, 0.50, 0.20), 0.50, 12.0, 0.8, 0.1, "metal", false],
	"aboard": [Vector3(0.28, 0.46, 0.22), 0.46, 7.0, 0.3, 0.0, "plastic", true],
	"crate": [Vector3(0.28, 0.15, 0.20), 0.15, 3.0, 0.3, 0.0, "plastic", true],
	"carton": [Vector3(0.24, 0.17, 0.20), 0.17, 2.5, 0.3, 0.0, "plastic", true],
	"monobloc": [Vector3(0.26, 0.40, 0.26), 0.40, 3.0, 0.3, 0.0, "plastic", true],
	"plantpot": [Vector3(0.20, 0.30, 0.20), 0.30, 12.0, 1.0, 0.1, "plastic", false],
	"bike": [Vector3(0.20, 0.50, 0.84), 0.50, 16.0, 1.0, 0.1, "metal", false],
	"scooter": [Vector3(0.24, 0.52, 0.82), 0.52, 70.0, 1.5, 0.2, "metal", false],
	# 下面这些以前是固定碰撞，车一碰就被钉住；现在慢慢顶会歪、再顶就倒，快了撞飞，车掉一截速度
	"lampl": [Vector3(0.09, 1.70, 0.09), 1.70, 45.0, 1.2, 0.8, "metal", false],
	"lampb": [Vector3(0.09, 2.40, 0.09), 2.40, 55.0, 1.2, 0.9, "metal", false],
	"lampg": [Vector3(0.09, 2.10, 0.09), 2.10, 60.0, 1.2, 0.9, "metal", false],
	"lampw": [Vector3(0.10, 3.40, 0.10), 3.40, 95.0, 1.6, 1.5, "metal", false],
	"lamp": [Vector3(0.12, 4.20, 0.12), 4.20, 140.0, 2.0, 2.2, "metal", false],
	"pedsig": [Vector3(0.06, 1.45, 0.06), 1.45, 35.0, 1.2, 0.7, "metal", false],
	"blue": [Vector3(0.50, 0.50, 0.06), 0.50, 24.0, 1.0, 0.5, "metal", false],
	"benchk": [Vector3(0.80, 0.42, 0.24), 0.42, 45.0, 1.2, 0.7, "metal", false],
	"rsign": [Vector3(0.06, 1.30, 0.06), 1.30, 28.0, 1.2, 0.6, "metal", false],
	"boom": [Vector3(0.18, 0.55, 0.16), 0.55, 60.0, 1.2, 0.9, "metal", false],
	"rail": [Vector3(1.20, 0.50, 0.08), 0.50, 40.0, 1.2, 0.7, "metal", false],
	"mirror": [Vector3(0.06, 1.25, 0.06), 1.25, 16.0, 1.0, 0.4, "metal", false],
	"para": [Vector3(0.06, 1.25, 0.06), 1.25, 14.0, 0.8, 0.2, "metal", false],
	# 路边、停车场停着的车。不走 sweep_car，由 Car.sim 碰上以后按动量算，见 hit_parked
	"parked": [Vector3(0.90, 0.70, 2.25), 0.75, 1350.0, 0.0, 0.0, "metal", false],
	# 小树：矮桂花、没长大的银杏香樟。断不断看撞上来的动能，见 NEED；够不上就只晃、掉叶子，车照样被挡住
	"treelet": [Vector3(0.12, 1.20, 0.12), 1.20, 60.0, 0.0, 0.7, "wood", false],
	"sapling": [Vector3(0.14, 1.30, 0.14), 1.30, 240.0, 0.0, 1.8, "wood", false],
}
## 原尺寸的树要多少焦耳才断，粗细按个头的平方算。轿车撞断矮桂花大约要 17 公里/小时，撞断小银杏大约 40；电动车全速只撞得断最小的
const NEED := {"treelet": 16000.0, "sapling": 125000.0}
const MASS := {"bus": 11000.0, "van": 1500.0, "suv": 1700.0, "hatch": 1150.0}
const TREE_BACK := 60.0                ## 断了的树没人看见多少秒以后恢复
## 细高的：低速顶上去先歪，松开以后就歪着
const POLES := ["bollard", "signp", "signr", "lampl", "lampb", "lampg", "lampw", "lamp", "pedsig", "rsign", "mirror", "para", "blue", "rail", "boom"]
const CELL := 4.0
const CAR_I := 2640.0                  ## 停着的车绕竖轴的转动惯量
const PARKS := ["pcar0", "pcar1", "pcar2"]
const LAYER := 8                       ## 立着的
const LOOSE := 16                      ## 倒了的，不挡人也不挡车，只被它们带动
const EYE := 64                        ## 竞速：只给冲线后的环绕镜头看的一层。撞得断的树、撞开了的车，镜头要绕开，别的都不受影响
const MAX_DOWN := 90

static var inst: Knock

var w: World
var names: Array = KIN.keys()          ## 哪一类
var keys: Array = KIN.keys()           ## 网格叫什么；单件做的牌子同一类有好几种
var push := {}                         ## 正被慢慢顶着的：编号 -> 顶了多久
var bent := {}                         ## 顶歪了、还没倒的：编号 -> [现在的姿态, 没人看见多久]
var extra := {}                        ## 跟着一起藏的：编号 -> [[节点或 [种类, 组, 号]], ...]
var groups: Array = []                 ## [种类, 组号, 原点, 缓冲]
var kind := PackedByteArray()
var gref := PackedInt32Array()
var iref := PackedInt32Array()
var pos := PackedVector3Array()        ## 现在立在哪
var st := PackedByteArray()
var stand: Array[RID] = []
var shapes := {}
var grid := {}
var live := {}                         ## 编号 -> {xf, body, node, away, t, slept, by, guess}
var park_of := {}                      ## 碰撞体的 RID -> 停着的车的编号
var parks := {}                        ## 正被撞动、离了原位的停着的车
var replaying := false                 ## 联机校正时重算以前的操作，不能再推一遍
var downs := 0                         ## 累计撞倒多少，给测试看
var backs := 0
var stumps := {}                       ## 编号 -> 树桩
var tree_id := {}                      ## 编号 -> Trees 里的编号
var tree_of := {}                      ## 反过来
var saved := 0                         ## 掉穿地面又捞回来的次数，给测试看

func setup(world: World) -> void:
	w = world
	inst = self
	for k: String in MapData.idx.pieces:
		keys.append(k)
		names.append(MapData.idx.pieces[k].fam)
	for k: String in PARKS:
		keys.append(k)
		names.append("parked")
	var brk: Dictionary = MapData.idx.get("brk", {})
	for k: String in brk:
		keys.append(k)
		names.append("treelet" if k == "t_osm0" else "sapling")
	var space := get_world_3d().space
	for ki in names.size():
		var k: String = keys[ki]
		var gs: Array = MapData.idx.inst.get(k, [])
		for gi in gs.size():
			var g: Array = gs[gi]
			groups.append([k, gi, Vector3(g[1], g[2], g[3]), MapData.part([g[4], g[5]]).to_float32_array()])
			for j: int in (brk[k][gi] if brk.has(k) else range(int(g[0]))):
				var i := kind.size()
				kind.append(ki)
				gref.append(groups.size() - 1)
				iref.append(j)
				st.append(HOME)
				var x := home(i)
				pos.append(x.origin)
				var b := PhysicsServer3D.body_create()
				PhysicsServer3D.body_set_mode(b, PhysicsServer3D.BODY_MODE_STATIC)
				PhysicsServer3D.body_add_shape(b, _shape(i).get_rid(), Transform3D(Basis(), Vector3(0, float(kin(i)[1]) * x.basis.y.length(), 0)))
				PhysicsServer3D.body_set_collision_layer(b, layer_of(i))
				PhysicsServer3D.body_set_collision_mask(b, 0)
				PhysicsServer3D.body_set_state(b, PhysicsServer3D.BODY_STATE_TRANSFORM, x.orthonormalized())
				PhysicsServer3D.body_set_space(b, space)
				stand.append(b)
				if ki < names.size() and names[ki] == "parked":
					park_of[b] = i
				_grid(i, true)
				if brk.has(k):
					var id := Trees.inst.near(x.origin, 0.1)
					tree_id[i] = id
					tree_of[id] = i
	_flags()

## 半尺寸，算上这一件自己的缩放（护栏每片长短不一）
func half(i: int) -> Vector3:
	return kin(i)[0] * home(i).basis.get_scale() if name_of(i) in ["blue", "lamp"] else kin(i)[0]

func _shape(i: int) -> BoxShape3D:
	var h := half(i).snappedf(0.02)
	if not shapes.has(h):
		shapes[h] = BoxShape3D.new()
		shapes[h].size = h * 2.0
	return shapes[h]

## 路灯杆上挂的旗子：杆倒了旗子一起收走
func _flags() -> void:
	var gs: Array = MapData.idx.inst.get("flag", [])
	for gi in gs.size():
		var g: Array = gs[gi]
		var b := MapData.part([g[4], g[5]]).to_float32_array()
		for j in int(g[0]):
			var p := Vector3(b[j * 16 + 3] + g[1], b[j * 16 + 7] + g[2], b[j * 16 + 11] + g[3])
			for i: int in around(p, 0.6):
				if name_of(i) == "lamp" and Vector2(pos[i].x - p.x, pos[i].z - p.z).length() < 0.5:
					extra[i] = [["flag", gi, j, Transform3D(Basis(Vector3(b[j * 16], b[j * 16 + 4], b[j * 16 + 8]), Vector3(b[j * 16 + 1], b[j * 16 + 5], b[j * 16 + 9]), Vector3(b[j * 16 + 2], b[j * 16 + 6], b[j * 16 + 10])), p - Vector3(g[1], g[2], g[3]))]]

func _exit_tree() -> void:
	for b in stand:
		PhysicsServer3D.free_rid(b)
	stand.clear()
	if inst == self:
		inst = null

func kin(i: int) -> Array:
	return KIN[names[kind[i]]]

func name_of(i: int) -> String:
	return names[kind[i]]

## 立着时在哪几层。停着的车和墙同一层：镜头、行人、下车找位置都当它是实的
func layer_of(i: int) -> int:
	return LAYER | 1 if names[kind[i]] == "parked" else LAYER | EYE if names[kind[i]] in ["treelet", "sapling"] else LAYER

func home(i: int) -> Transform3D:
	var g: Array = groups[gref[i]]
	var b: PackedFloat32Array = g[3]
	var o := iref[i] * 16
	return Transform3D(Basis(Vector3(b[o], b[o + 4], b[o + 8]), Vector3(b[o + 1], b[o + 5], b[o + 9]), Vector3(b[o + 2], b[o + 6], b[o + 10])), g[2] + Vector3(b[o + 3], b[o + 7], b[o + 11]))

## 这棵树（Trees 里的编号）是不是已经断了
func gone_tree(id: int) -> bool:
	return tree_of.has(id) and st[tree_of[id]] != HOME

## 这样重、这样快撞上去，断不断
static func mass_of(c: Car) -> float:
	return (c as Racer).weight() if c is Racer else float(MASS.get(c.kind, 1350.0))

func breaks(i: int, m: float, sp: float) -> bool:
	var s := home(i).basis.y.length()
	return 0.5 * m * sp * sp >= float(NEED[name_of(i)]) * s * s

func color(i: int) -> Color:
	var b: PackedFloat32Array = groups[gref[i]][3]
	var o := iref[i] * 16 + 12
	return Color(b[o], b[o + 1], b[o + 2])

func _cell(p: Vector3) -> Vector2i:
	return Vector2i(floori(p.x / CELL), floori(p.z / CELL))

func _grid(i: int, on: bool) -> void:
	var c := _cell(pos[i])
	if on:
		if not grid.has(c):
			grid[c] = []
		grid[c].append(i)
	elif grid.has(c):
		grid[c].erase(i)

func around(p: Vector3, r: float) -> Array:
	var out := []
	var a := _cell(p - Vector3(r, 0, r))
	var b := _cell(p + Vector3(r, 0, r))
	for x in range(a.x, b.x + 1):
		for z in range(a.y, b.y + 1):
			out.append_array(grid.get(Vector2i(x, z), []))
	return out

## 最近的一辆能骑的车
func near_ride(p: Vector3, r := 1.5) -> int:
	var best := -1
	var bd := r
	for i: int in around(p, r):
		if name_of(i) in ["bike", "scooter"] and absf(pos[i].y - p.y) < 1.2:
			var x := where(i)
			var q := x.affine_inverse() * p                            # 按车身长条算距离，站在车头车尾也够得着
			var d := Vector2(q.x, maxf(0.0, absf(q.z) - 0.6)).length()
			if d < bd:
				bd = d
				best = i
	return best

func where(i: int) -> Transform3D:
	return live[i].xf if live.has(i) else bent[i][0] if bent.has(i) else home(i)

# ---------- 撞 ----------
## 车这一步会扫到什么。返回后车速已经扣掉。在挪动之前调用，撞得动的先让开，不会先卡住再弹开
func sweep_car(c: Car, dt: float) -> void:
	var v := Vector3(c.vel.x, 0, c.vel.z)
	var sp := v.length()
	var f := c.forward()
	if sp < 0.4:                                                     # 顶住了还在踩油门，也算在推
		if absf(c.throttle_in) < 0.05:
			return
		sp = 0.4
		v = f * signf(c.throttle_in) * sp
	var r := Vector3(-f.z, 0, f.x)
	var hl: float = c.spec.len * 0.5
	var hw: float = c.spec.w * 0.5
	var at := c.global_position + v * dt
	for i: int in around(at, hl + 2.2):      # 护栏一片三米长，中心离得远，端头也要算到
		var d := pos[i] - at
		if d.y < -0.6 or d.y > 1.6 or v.dot(d) <= 0.0:
			continue
		if name_of(i) == "parked":
			continue
		var k := kin(i)
		var pad := _reach(i, f, r)
		if absf(d.dot(f)) > hl + pad.x + 0.06 or absf(d.dot(r)) > hw + pad.y + 0.03:
			continue
		var m: float = mass_of(c)
		if tree_id.has(i):
			if not breaks(i, m, sp):
				continue
			c.damage = minf(1.0, c.damage + (0.012 if name_of(i) == "treelet" else 0.05))
		elif sp < float(k[3]) and not _press(i, v / sp, dt):
			continue
		var side := d.dot(r) / hw
		_hit(i, v * 0.92 + r * side * sp * 0.22, sp)
		var loss := sp * float(k[2]) / (m + float(k[2])) + float(k[4]) * minf(1.0, 1350.0 / m)
		c.vel -= v / sp * minf(Vector2(c.vel.x, c.vel.z).length() * 0.4, loss)
		v = Vector3(c.vel.x, 0, c.vel.z)
		sp = maxf(0.4, v.length())
		if sp > 6.0 and k[5] == "metal":
			c.damage = minf(1.0, c.damage + 0.004)

## 车碰上停着的车：两边按重量分动量，被撞的那辆滑开、打转。at 碰撞点，nn 朝着撞人的车，before 碰之前的速度
## 返回撞人的车这一下之后还剩的法向速度，由 Car.sim 加回去
func hit_parked(i: int, c: Car, at: Vector3, nn: Vector3, before: Vector3, dt: float) -> float:
	var x: Transform3D = live[i].body.global_transform if live.has(i) and live[i].body else home(i).orthonormalized()
	var b: RigidBody3D = live[i].body if live.has(i) else null
	var arm := at - x.origin
	arm.y = 0.0
	var vt := Vector3.ZERO
	if b:
		vt = b.linear_velocity + Vector3(0, b.angular_velocity.y, 0).cross(arm)
		vt.y = 0.0
	var into := -(before - vt).dot(nn)
	if into <= 0.0:
		return before.dot(nn)
	if b == null and into < 0.7:                                     # 轻轻挨上不动；顶着给油，过一会儿才推得动
		push[i] = float(push.get(i, 0.0)) + (dt if absf(c.throttle_in) > 0.1 else 0.0)
		if push[i] < 0.3:
			return 0.0
		push.erase(i)
	var m1: float = mass_of(c)
	var m2 := 1350.0
	var rn := arm.cross(nn).y
	var j := 1.12 * into / (1.0 / m1 + 1.0 / m2 + rn * rn / CAR_I)
	if not replaying:
		var lin := (b.linear_velocity if b else Vector3.ZERO) - nn * j / m2
		var ang := Vector3(0, clampf((b.angular_velocity.y if b else 0.0) - rn * j / CAR_I, -4.0, 4.0), 0)
		if b:
			b.sleeping = false
			b.linear_velocity = lin
			b.angular_velocity = Vector3(b.angular_velocity.x, ang.y, b.angular_velocity.z)
			live[i].t = minf(live[i].t, 1.0)
		elif w.host:
			Net.event("kn", [i, x, lin, ang, into])
		else:
			_down(i, x, lin, ang, into)
			live[i].guess = w.now()
	return before.dot(nn) + j / m1

## 被撞动的车有哪些：[编号, 位置, 速度]。车流、骑车的人和行人拿去躲
func loose_cars() -> Array:
	var out := []
	for i: int in parks:
		if live.has(i) and live[i].body:
			var b: RigidBody3D = live[i].body
			out.append([i, b.global_transform, Vector3.ZERO if b.sleeping else b.linear_velocity])
	return out

## 滑着的车挨上旁边停着的：把那辆也叫醒，接着撞由物理引擎算
func _chain(i: int, b: RigidBody3D) -> void:
	var v := b.linear_velocity
	v.y = 0.0
	if v.length() < 0.5:
		return
	var x := b.global_transform
	x.origin += v * 0.06
	for o: int in around(x.origin, 5.2):
		if o != i and st[o] == HOME and name_of(o) == "parked" and absf(pos[o].y - x.origin.y) < 1.2 and boxes_meet(x, home(o), 0.10) and (pos[o] - x.origin).dot(v) > 0.0:
			Net.event("kn", [o, home(o).orthonormalized(), Vector3.ZERO, Vector3.ZERO, 0.0])

## 两辆停着的车的底面是不是挨上了（各放宽 pad 的一半）
static func boxes_meet(a: Transform3D, b: Transform3D, pad: float) -> bool:
	var d := Vector2(b.origin.x - a.origin.x, b.origin.z - a.origin.z)
	var ax := [Vector2(a.basis.x.x, a.basis.x.z).normalized(), Vector2(a.basis.z.x, a.basis.z.z).normalized(), Vector2(b.basis.x.x, b.basis.x.z).normalized(), Vector2(b.basis.z.x, b.basis.z.z).normalized()]
	for u: Vector2 in ax:
		var ra := 0.9 * absf(u.dot(ax[0])) + 2.25 * absf(u.dot(ax[1]))
		var rb := 0.9 * absf(u.dot(ax[2])) + 2.25 * absf(u.dot(ax[3]))
		if absf(d.dot(u)) > ra + rb + pad:
			return false
	return true

## 事件：房主那边滑到哪了，几台机器慢慢对齐
func on_move(i: int, x: Transform3D, lin: Vector3, ang: Vector3) -> void:
	if w.host or not parks.has(i) or not live.has(i) or live[i].body == null:
		return
	var b: RigidBody3D = live[i].body
	live[i].guess = 0.0
	if b.global_position.distance_to(x.origin) > 0.25 or absf(angle_difference(b.global_rotation.y, x.basis.get_euler().y)) > 0.1:
		b.global_transform = b.global_transform.interpolate_with(x, 0.4)
	b.sleeping = false
	b.linear_velocity = b.linear_velocity.lerp(lin, 0.6)
	b.angular_velocity = b.angular_velocity.lerp(ang, 0.6)

## 慢慢顶：杆子越来越歪，顶够半秒就倒。返回这一下倒不倒
func _press(i: int, u: Vector3, dt: float) -> bool:
	var t := float(push.get(i, 0.0)) + dt
	push[i] = t
	if t >= 0.5:
		push.erase(i)
		return true
	if name_of(i) in POLES and floori(t * 10.0) != floori((t - dt) * 10.0):
		if w.host:
			Net.event("kb", [i, u, t * 0.7])
		else:
			on_bend(i, u, t * 0.7)
	return false

## 事件：顶歪
func on_bend(i: int, u: Vector3, a: float) -> void:
	if i < 0 or i >= st.size() or st[i] != HOME:
		return
	var x := home(i)
	var ax := Vector3.UP.cross(u)
	if ax.length() > 0.1:
		x.basis = Basis(ax.normalized(), a) * x.basis
	bent[i] = [x, 0.0]
	_show_inst(i, true)

## 物件在车的前后、左右方向各伸出多少
func _reach(i: int, f: Vector3, r: Vector3) -> Vector2:
	var h := half(i)
	var b := where(i).basis.orthonormalized()
	return Vector2(absf(b.x.dot(f)) * h.x + absf(b.z.dot(f)) * h.z, absf(b.x.dot(r)) * h.x + absf(b.z.dot(r)) * h.z)

## 人跑过去，或者骑着车撞过去。m 是连车带人的质量。返回要扣掉的速度
func sweep_man(p: Vector3, v: Vector3, m: float, rad: float, dt: float, wide := 0.0) -> float:
	var sp := Vector2(v.x, v.z).length()
	if sp < 2.0:
		return 0.0
	var at := p + Vector3(v.x, 0, v.z) * dt
	var lost := 0.0
	for i: int in around(at, rad + 1.9):
		var d := pos[i] - at
		var k := kin(i)
		if absf(d.y) > 1.0 or d.dot(v) <= 0.0 or name_of(i) == "parked":
			continue
		var f := Vector3(v.x, 0, v.z) / sp
		var pad := _reach(i, f, Vector3(-f.z, 0, f.x))
		if absf(d.dot(f)) > rad + pad.x + 0.05 or absf(d.dot(Vector3(-f.z, 0, f.x))) > (wide if wide > 0.0 else rad) + pad.y:
			continue
		if tree_id.has(i):
			if m < 85.0 or not breaks(i, m, sp):
				continue
		elif not (k[6] or (m > 85.0 and sp * m > float(k[2]) * 22.0 and k[4] == 0.0) or (name_of(i) == "bike" and sp > 5.0)):
			continue
		_hit(i, f * sp * 0.75, sp)
		lost += sp * float(k[2]) / (m + float(k[2]))
	return minf(lost, sp * 0.6)

## 拳脚推倒
func shove(i: int, v: Vector3) -> void:
	_hit(i, v, v.length())

func _hit(i: int, v: Vector3, sp: float) -> void:
	var h: float = kin(i)[1]
	var lin := (v + Vector3(0, 0.5 + sp * 0.10, 0)).limit_length(17.0)
	var ang := Vector3.UP.cross(v) * 0.42 / maxf(0.35, h)
	ang = ang.limit_length(9.0) + Vector3(0, fmod(i * 0.37, 1.0) * 3.0 - 1.5, 0)
	if tree_id.has(i):                                               # 树沉，往前倒，不会整棵飞出去
		lin = v * 0.45 + Vector3(0, 0.8 + sp * 0.05, 0)
		ang = Vector3.UP.cross(v.normalized()) * (1.0 + sp * 0.07) + Vector3(0, fmod(i * 0.37, 1.0) - 0.5, 0)
	var x := where(i)
	if w.host:
		Net.event("kn", [i, x.orthonormalized(), lin, ang, sp])
	else:
		_down(i, x.orthonormalized(), lin, ang, sp)
		live[i].guess = w.now()

## 事件：撞倒
func on_down(i: int, x: Transform3D, lin: Vector3, ang: Vector3, sp: float) -> void:
	if i < 0 or i >= st.size():
		return
	if live.has(i) and st[i] == DOWN:
		live[i].guess = 0.0                                      # 本机已经先算过，继续用本机的
		return
	_down(i, x, lin, ang, sp)

func _down(i: int, x: Transform3D, lin: Vector3, ang: Vector3, sp: float) -> void:
	_grid(i, false)
	_clear(i)
	push.erase(i)
	bent.erase(i)
	st[i] = DOWN
	downs += 1
	var k := kin(i)
	var b := RigidBody3D.new()
	var c := CollisionShape3D.new()
	c.shape = _shape(i)
	c.position.y = k[1]
	b.add_child(c)
	b.mass = k[2]
	b.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	b.center_of_mass = Vector3(0, float(k[1]) * 0.8, 0)
	b.collision_layer = LOOSE
	b.collision_mask = 1 | 2 | 4 | LOOSE
	b.linear_damp = 0.25
	b.angular_damp = 0.9
	b.continuous_cd = lin.length() > 8.0
	if tree_id.has(i):                                               # 树冠也算一块，倒下去是搁在枝叶上的；先不和车碰，免得树冠把车顶飞
		var t: Array = Trees.KIND[keys[kind[i]].left(-1)]
		var s := home(i).basis.y.length()
		var cr := CollisionShape3D.new()
		cr.shape = BoxShape3D.new()
		cr.shape.size = Vector3(float(t[1]) * 0.6, float(t[0]) * 0.45, float(t[1]) * 0.6) * s
		cr.position.y = float(t[0]) * 0.62 * s
		b.add_child(cr)
		b.center_of_mass = Vector3(0, float(t[0]) * 0.40 * s, 0)
		b.collision_mask = 1 | LOOSE
		b.angular_damp = 1.6
		var sm := Trees.stump(float(t[2]) * s)
		add_child(sm)
		sm.global_position = home(i).origin
		stumps[i] = sm
		if sp > 0.0:
			Trees.inst.snap(tree_id[i], lin / 0.45)
	var pm := PhysicsMaterial.new()
	pm.friction = 0.7
	pm.bounce = 0.22
	b.physics_material_override = pm
	if k[0].z == 2.25:                                                # 停着的车：车身一块，四个轮子各一个球，过得了路缘；别的车和人碰得到它
		parks[i] = true
		park_of[b.get_rid()] = i
		c.shape = BoxShape3D.new()
		c.shape.size = Vector3(1.78, 1.10, 4.46)
		c.position.y = 0.90
		for q: Vector2 in [Vector2(-0.6, -1.35), Vector2(0.6, -1.35), Vector2(-0.6, 1.35), Vector2(0.6, 1.35)]:
			var o := CollisionShape3D.new()
			o.shape = SphereShape3D.new()
			o.shape.radius = 0.30
			o.position = Vector3(q.x, 0.30, q.y)
			b.add_child(o)
		b.center_of_mass = Vector3(0, 0.38, 0)
		b.collision_layer = 4 | LAYER | EYE
		b.collision_mask = 1 | 4 | LOOSE
		b.linear_damp = 0.5
		b.angular_damp = 1.6
		pm.friction = 0.42
		pm.bounce = 0.05
	add_child(b)
	b.global_transform = x
	b.linear_velocity = lin
	b.angular_velocity = ang
	var n := visual(i)
	if n:
		b.add_child(n)
	live[i] = {"xf": x, "body": b, "node": n, "away": 0.0, "t": 0.0, "slept": false, "by": 0, "guess": 0.0}
	if tree_id.has(i):
		Sfx.at("step_wood%d" % (i % 4), x.origin, clampf(-4.0 + sp * 0.6, -4.0, 5.0), 0.55 if name_of(i) == "sapling" else 0.75)
		Sfx.at("step_grass%d" % (i % 4), x.origin + Vector3(0, 1.5, 0), 2.0, 0.6)
		return
	Sfx.at("knock_" + String(k[5]) + str(i % 3), x.origin, clampf(-16.0 + sp * 1.3, -14.0, 1.0), randf_range(0.9, 1.1) * (1.25 if float(k[2]) < 5.0 else 0.8 if float(k[2]) > 80.0 else 1.0))

## 撤掉立着的碰撞和画面
func _clear(i: int) -> void:
	PhysicsServer3D.body_set_collision_layer(stand[i], 0)
	if live.has(i):
		var l: Dictionary = live[i]
		if l.body:
			park_of.erase(l.body.get_rid())
			l.body.queue_free()
		elif l.node:
			l.node.queue_free()
		live.erase(i)
		parks.erase(i)
	else:
		_show_inst(i, false)

func _show_inst(i: int, on: bool) -> void:
	var g: Array = groups[gref[i]]
	for mm: MultiMesh in Scatter.mms.get([g[0], g[1]], []):
		var x: Transform3D = bent[i][0] if on and bent.has(i) else home(i)
		x.origin -= g[2]
		mm.set_instance_transform(iref[i], x if on else Transform3D(Basis().scaled(Vector3.ONE * 0.0001), x.origin - Vector3(0, 40, 0)))
	for e: Array in extra.get(i, []):
		for mm: MultiMesh in Scatter.mms.get([e[0], e[1]], []):
			mm.set_instance_transform(e[2], e[3] if on else Transform3D(Basis().scaled(Vector3.ONE * 0.0001), e[3].origin - Vector3(0, 40, 0)))
	if name_of(i) == "pedsig":
		for m: Node3D in w.map.pedface.get(Vector2i(roundi(home(i).origin.x), roundi(home(i).origin.z)), []):
			m.visible = on and not bent.has(i)

## 单独拿出来的一件，车头朝 +Z
func visual(i: int) -> Node3D:
	if DisplayServer.get_name() == "headless":
		return null
	var k := name_of(i)
	var c := color(i)
	if k == "scooter":
		return Npcs.ride_mesh(c, false)
	var root := Node3D.new()
	var parts := []
	if k == "bike":
		parts = [[_bike("body"), Vector3.ZERO], [_bike("wheel"), Vector3(0, 0.33, -0.52)], [_bike("wheel"), Vector3(0, 0.33, 0.52)]]
	else:
		parts = [[_tree_mesh(keys[kind[i]]) if tree_id.has(i) else Scatter.defs[keys[kind[i]]][0][0], Vector3.ZERO]]
		root.scale = home(i).basis.get_scale()
	for q: Array in parts:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = q[0]
		mm.instance_count = 1
		mm.set_instance_transform(0, Transform3D())
		mm.set_instance_color(0, c)
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.position = q[1]
		root.add_child(mi)
	return root

## 倒下的树远近都用这一份，不分级，不然隔几十米就看不见了
static var _tm := {}
static func _tree_mesh(k: String) -> Mesh:
	if not _tm.has(k):
		var m: ArrayMesh = Scatter.defs[k][0][0].duplicate()
		for s in m.get_surface_count():
			m.surface_set_material(s, WorldMats.lod("leaf" if s == m.get_surface_count() - 1 else "bark", 0.0, 220.0))
		_tm[k] = m
	return _tm[k]

static var _bk := {}
static func _bike(part: String) -> Mesh:
	if not _bk.has(part):
		_bk[part] = Props._fin(Props.bike(true, part), 0.0, 1e6)
	return _bk[part]

# ---------- 停下、恢复 ----------
## 事件：停稳了，各台机器摆到同一个位置
func on_rest(i: int, x: Transform3D) -> void:
	if not live.has(i) or live[i].body == null:
		return
	var b: RigidBody3D = live[i].body
	live[i].xf = x
	live[i].guess = 0.0
	if w.host:
		return
	if tree_id.has(i):
		live[i].rest_confirmed = true
	b.linear_velocity = Vector3.ZERO
	b.angular_velocity = Vector3.ZERO
	if b.global_position.distance_to(x.origin) > 0.03 or b.global_basis.get_rotation_quaternion().angle_to(x.basis.get_rotation_quaternion()) > 0.05:
		b.freeze = true
		var tw := b.create_tween()
		tw.tween_property(b, "global_transform", x, 0.25)
		tw.tween_callback(func() -> void: b.freeze = false; b.sleeping = true)

## 事件：放回原处
func on_home(i: int) -> void:
	if i < 0 or i >= st.size():
		return
	if st[i] == HOME:
		if bent.erase(i):
			_show_inst(i, true)
		return
	if st[i] == LEFT:
		_grid(i, false)
	_clear(i)
	if stumps.has(i):
		stumps[i].queue_free()
		stumps.erase(i)
	st[i] = HOME
	backs += 1
	var x := home(i)
	pos[i] = x.origin
	_show_inst(i, true)
	PhysicsServer3D.body_set_state(stand[i], PhysicsServer3D.BODY_STATE_TRANSFORM, x.orthonormalized())
	PhysicsServer3D.body_set_collision_layer(stand[i], layer_of(i))
	_grid(i, true)

## 事件：有人骑走
func on_ride(i: int, pid: int) -> void:
	if st[i] != DOWN and st[i] != RIDDEN:
		_grid(i, false)
	var x := where(i)
	_clear(i)
	st[i] = RIDDEN
	live[i] = {"xf": x, "body": null, "node": null, "away": 0.0, "t": 0.0, "slept": true, "by": pid, "guess": 0.0}

## 事件：停在这儿
func on_left(i: int, x: Transform3D) -> void:
	_clear(i)
	st[i] = LEFT
	pos[i] = x.origin
	var n := visual(i)
	if n:
		add_child(n)
		n.global_transform = x
	live[i] = {"xf": x, "body": null, "node": n, "away": 0.0, "t": 0.0, "slept": true, "by": 0, "guess": 0.0}
	PhysicsServer3D.body_set_state(stand[i], PhysicsServer3D.BODY_STATE_TRANSFORM, x)
	PhysicsServer3D.body_set_collision_layer(stand[i], LAYER)
	_grid(i, true)

## 新加入的人：现在哪些不在原位
func dump() -> Array:
	var out := []
	for i: int in live:
		out.append([i, st[i], live[i].body.global_transform if live[i].body else live[i].xf, live[i].by])
	for i: int in bent:
		out.append([i, HOME, bent[i][0], 0])
	return out

func load_dump(a: Array) -> void:
	for q: Array in a:
		match int(q[1]):
			HOME:
				bent[q[0]] = [q[2], 0.0]
				_show_inst(q[0], true)
			DOWN:
				_down(q[0], q[2], Vector3.ZERO, Vector3.ZERO, 0.0)
				live[q[0]].body.sleeping = true
			RIDDEN: on_ride(q[0], q[3])
			LEFT:
				_grid(q[0], false)
				on_left(q[0], q[2])

func tick(dt: float) -> void:
	for i: int in live.keys():
		var l: Dictionary = live[i]
		if l.body == null:
			continue
		l.t += dt
		var b: RigidBody3D = l.body
		if l.t > 0.35 and l.t < 8.0 and float(kin(i)[4]) > 0.0 and b.global_basis.y.y > 0.80 and b.linear_velocity.length() < 1.5:
			b.sleeping = false                                         # 杆子和两轮车不会自己立着，歪倒
			b.angular_velocity += b.global_basis.z * (0.9 if i % 2 else -0.9) * (2.0 if tree_id.has(i) else 1.0)
		if l.t > 8.0 and not b.sleeping and l.t - float(l.get("mt", 0.0)) >= 1.0:   # 侧倒的箱子会贴着地一点点蹭，永远不休眠；一秒挪不到 8 厘米就让它停住
			if l.has("mp") and b.global_position.distance_to(l.mp) < 0.08 and b.linear_velocity.length() < 0.2 and b.angular_velocity.length() < 0.2:
				b.sleeping = true
			l.mt = l.t
			l.mp = b.global_position
		if parks.has(i):
			_tick_parked(i, l, b)
			continue
		# 倒在车道上会被车流一直顶着走，推出上百米。顶了一秒多就不再和车碰，自己滑停；停稳、车也开走以后再恢复
		if l.t > 4.0 and b.linear_velocity.length() > 2.5:
			l.drag = float(l.get("drag", 0.0)) + dt
			if l.drag > 1.2:
				b.collision_mask = 1 | LOOSE
		elif b.collision_mask & 4 == 0 and b.sleeping and w.cars.all(func(c: Car) -> bool: return c.global_position.distance_to(b.global_position) > 7.0):
			b.collision_mask = 1 | 2 | 4 | LOOSE
			l.drag = 0.0
		var bp := b.global_position
		if bp.y < MapData.H(bp.x, bp.z) - 1.2 and MapData.under_y(bp.x, bp.z) == INF:      # 薄牌子被车压着会挤穿地面，捞回来
			b.global_transform = Transform3D(Basis(Vector3.UP, float(i)) * Basis(Vector3.RIGHT, PI / 2.0), Vector3(bp.x, MapData.H(bp.x, bp.z) + 0.5, bp.z))      # 放平，头朝下的话还会再插进去
			b.linear_velocity = Vector3.ZERO
			b.angular_velocity = Vector3.ZERO
			saved += 1
		if b.global_position.y < -40.0:
			b.global_transform = home(i).orthonormalized()
			b.linear_velocity = Vector3.ZERO
		if w.host:
			if b.sleeping and not l.slept:
				l.slept = true
				Net.event("kr", [i, b.global_transform])
			elif not b.sleeping:
				l.slept = false
		elif l.guess > 0.0 and w.now() - l.guess > 1.6:
			on_home(i)                                               # 房主那边没撞上，本机算错了，放回去
		elif b.sleeping and not b.freeze and l.get("rest_confirmed", false):
			# 本机碰撞可能再次推走已经停稳的树。房主一直没动时不会重发 kr，
			# 等本机也停稳后再按最近的房主落点校正。运动中仍按本机物理模拟。
			var rest: Transform3D = l.xf
			if b.global_position.distance_squared_to(rest.origin) > 0.01:
				on_rest(i, rest)
	if w.host and w.tick % 30 == 0:
		_restore()

func _tick_parked(i: int, l: Dictionary, b: RigidBody3D) -> void:
	var bp := b.global_position
	var up := MapData.under_y(bp.x, bp.z)
	if bp.y < -40.0 or up == INF and bp.y < MapData.H(bp.x, bp.z) - 1.2:
		b.global_transform = Transform3D(Basis(Vector3.UP, b.global_rotation.y), Vector3(bp.x, MapData.H(bp.x, bp.z) + 0.1, bp.z)) if up == INF else home(i).orthonormalized()
		b.linear_velocity = Vector3.ZERO
		b.angular_velocity = Vector3.ZERO
		saved += 1
	if not w.host:
		if l.guess > 0.0 and w.now() - l.guess > 1.6:
			on_home(i)
		return
	if b.sleeping:
		if not l.slept:
			l.slept = true
			Net.event("kr", [i, b.global_transform])
		return
	l.slept = false
	l.erase("road")
	_chain(i, b)
	if (w.tick + i) % 12 == 0:
		Net.event("km", [i, b.global_transform, b.linear_velocity, b.angular_velocity])

## 停着的车能不能放回去：车位上没有人、没有别的车
func _slot_free(i: int) -> bool:
	var x := home(i)
	for q: Player in w.players.values():
		if q.global_position.distance_to(x.origin) < 5.0:
			return false
	for c in w.cars:
		if absf(c.global_position.y - x.origin.y) < 2.5 and c.global_position.distance_to(x.origin) < 3.4 + float(c.spec.len) * 0.5 + absf(c.speed()):
			var cx := c.global_transform
			var q := cx.affine_inverse() * x.origin
			if absf(q.x) < float(c.spec.w) * 0.5 + 2.4 and absf(q.z) < float(c.spec.len) * 0.5 + 2.4 + absf(c.speed()):
				return false
	for n in w.npcs.list:
		if n.pos.distance_to(x.origin) < 2.8:
			return false
	for o: int in parks:                                               # 占着这个车位的那辆也快回去了，就不管它
		if o != i and live.has(o) and live[o].body and float(live[o].away) < 20.0 and boxes_meet(x, live[o].body.global_transform, 0.1):
			return false
	return true

## 人走远、又没人看着，倒掉的 20 秒后扶起来，骑走的两分钟后送回去
func _restore() -> void:
	var n := 0
	for i: int in bent.keys():
		bent[i][1] = float(bent[i][1]) + 0.5 if unseen(pos[i]) else 0.0
		if bent[i][1] >= 20.0:
			Net.event("kh", [i])
	for i: int in live.keys():
		var l: Dictionary = live[i]
		if st[i] == RIDDEN:
			continue
		n += 1
		var now_at: Vector3 = l.body.global_position if l.body else l.xf.origin
		if parks.has(i) and l.body and l.body.sleeping and w.race and w.race.state == Race.RUN:      # 竞速：被撞到赛道上的车不能一直堵着。和横在路上的车流一个规矩：没人看见 6 秒，有人看着 16 秒，放回车位
			if not l.has("road"):
				l.road = w.race.on_line(now_at)
				l.wait = 0.0
			l.wait += 0.5
			if l.road and (l.wait >= 16.0 or l.wait >= 6.0 and unseen(now_at)) and _slot_free(i):
				Net.event("kh", [i])
				continue
		l.away = float(l.away) + 0.5 if unseen(now_at) and unseen(home(i).origin) else 0.0
		if l.away >= (TREE_BACK if tree_id.has(i) else 20.0 if st[i] == DOWN else 120.0) or (n > MAX_DOWN and l.away > 0.0):
			if _slot_free(i) if name_of(i) == "parked" else _spot_free(home(i).origin):
				Net.event("kh", [i])

## 竞速：开赛时把倒了的、断了的、撞开的都放回原处。位置上有车有人的先不放，等平时那套慢慢来
func tidy() -> void:
	for i: int in bent.keys():
		Net.event("kh", [i])
	for i: int in live.keys():
		if st[i] != RIDDEN and (_slot_free(i) if name_of(i) == "parked" else _spot_free(home(i).origin)):
			Net.event("kh", [i])

## 还没停稳的有哪些，给测试看
func moving() -> String:
	var s := ""
	for i: int in live:
		var b: RigidBody3D = live[i].body
		if b and not b.sleeping:
			s += "%s#%d 在 %s 倒了 %.1f 秒 速度 %.3f 转 %.3f 竖直 %.2f; " % [name_of(i), i, b.global_position.snapped(Vector3.ONE * 0.01), live[i].t, b.linear_velocity.length(), b.angular_velocity.length(), b.global_basis.y.y]
	return s

func why() -> String:
	var s := ""
	for i: int in live:
		s += "%s#%d 状态%d 在 %s 看不见 %s/%s 空 %s 车 %s 人 %s 等 %.1f; " % [name_of(i), i, st[i], (live[i].body.global_position if live[i].body else live[i].xf.origin).snapped(Vector3.ONE * 0.1), unseen(live[i].body.global_position if live[i].body else live[i].xf.origin), unseen(home(i).origin), _spot_free(home(i).origin), w.cars.map(func(c: Car) -> float: return snappedf(c.global_position.distance_to(home(i).origin), 0.1)).min(), w.npcs.list.map(func(n: Npcs.Npc) -> float: return snappedf(n.pos.distance_to(home(i).origin), 0.1)).min(), live[i].away]
	return s

func settled() -> bool:
	for i: int in live:
		if live[i].body and not live[i].body.sleeping:
			return false
	return true

func near_down(p: Vector3, r: float) -> int:
	var n := 0
	for i: int in live:
		if live[i].body and live[i].body.global_position.distance_to(p) < r:
			n += 1
	return n

func all_home() -> bool:
	if not bent.is_empty():
		return false
	for i in st.size():
		if st[i] != HOME or pos[i].distance_to(home(i).origin) > 0.001 or PhysicsServer3D.body_get_collision_layer(stand[i]) != layer_of(i):
			return false
	return true

func unseen(p: Vector3) -> bool:
	for q: Player in w.players.values():
		var r := p - q.global_position
		var d := Vector2(r.x, r.z).length()
		if d < 45.0:
			return false
		if d < 130.0:
			var y: float = q.last_inp.yaw / 65536.0 * TAU if q.last_inp else q.yaw
			if (r.x * -sin(y) + r.z * -cos(y)) / d > 0.15:
				return false
	return true

func _spot_free(p: Vector3) -> bool:
	for q: Player in w.players.values():
		if q.global_position.distance_to(p) < 4.0:
			return false
	for c in w.cars:
		var q := c.global_transform.affine_inverse() * p
		if absf(q.x) < c.spec.w * 0.5 + 0.7 and absf(q.z) < c.spec.len * 0.5 + 0.7 + absf(c.speed()) and absf(q.y) < 2.5:
			return false
	for n in w.npcs.list:
		if n.pos.distance_to(p) < 0.55:
			return false
	return true
