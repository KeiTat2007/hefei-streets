class_name Traffic
extends RefCounted
## 街上的交通车。只在房主上思考，动力学和玩家的车用同一份 Car.sim。

const STEP := 2.0
const FLEET := 26                     ## 黄山路、金寨路、槽郢路、肥西路围成的四条圈
const EAST := [7, 7, 5, 6, 6]         ## 黄山路东段—宿松路—太湖路大圈的两条车道、肥西路南段、西校区外面一圈的两个方向，各几辆
const CAMPUS := 5                     ## 会进校园的车一共几辆。想多想少改这一个数：5 辆分在三个校区
const KINDS := ["taxi", "suv", "hatch", "bus", "bus", "sedan", "suv", "taxi", "van", "taxi", "hatch", "suv", "sedan", "sedan", "taxi", "hatch", "suv", "taxi"]
const DWELL := 7.0                    ## 公交到站停几秒
const NEAR := 220.0                   ## 离所有人都比这远的车会换到附近来，街上才一直有车

class Lane:
	var pts: PackedVector2Array
	var vmax: PackedFloat32Array
	var stops: Array = []             ## [下标, 路口, 相位]
	var cap: PackedFloat32Array       ## 限速，0 表示不另外限
	var campus := false
	var n := 0
	func at(s: float) -> Vector2:
		var i := floori(s)
		return pts[posmod(i, n)].lerp(pts[posmod(i + 1, n)], s - i)

class Driver:
	var car: Car
	var lane: Lane
	var s := 0.0                      ## 路线位置，单位为采样点
	var cruise := 9.0
	var gap := 99.0                   ## 前方障碍净距
	var gap_v := 0.0
	var dead := false                 ## 前方是一辆停着没人的车，等它没有用
	var wait := 0.0                   ## 被堵多久
	var off := 0.0                    ## 绕行横移，左为正
	var off_t := 0.0
	var wall_t := 0.0
	var wall := false                                            # 绕行的这条线前面有墙、杆子
	var red := false
	var honk := 0.0
	var back := 0.0                   ## 绕行前先倒车的剩余时间
	var room := 0.0                   ## 倒车还差多少米
	var stay := 0.0                   ## 给前面的车让出地方后，先别又跟上去
	var tight := false                ## 堵久了：打满方向贴着绕
	var lat := 0.0                    ## 现在实际偏离路线多少
	var ease := 6.0                   ## 用多长一段路完成横移
	var think := 0.0                  ## 隔多久再算一次怎么绕
	var halts: Array[Vector2] = []    ## 公交站：路线上的位置、要靠边多少
	var berth := 0.0                  ## 进站靠边的横移
	var served := -1                  ## 刚停过的站
	var dwell := 0.0
	var far := false                  ## 附近没有玩家，用简化的走法
	var gliding := false             ## 上一次决策后在沿路线滑行
	var hold := false                ## 要并过去的那边正有车并排，先直走
	var jam := 0.0                   ## 竞速：横在路上多久了

var w: World
var lanes: Array[Lane] = []
var rides: Array[Lane] = []           ## 骑车的人贴路缘走的线
var drivers: Array[Driver] = []
var level := 2                        ## 竞速规则：0 关 1 少 2 正常
var rerouted := 0                     ## 改道的次数
var moved := 0                        ## 因为堵死而换位置的次数

func setup(world: World) -> void:
	w = world
	for raw: Dictionary in MapData.logic.lanes:
		lanes.append(_prepare(raw))
	load_rides()
	var rs := RandomNumberGenerator.new()
	rs.seed = 41
	var who := []                                                    # 每辆车跑哪条线、从哪儿出发
	for i in FLEET:
		who.append([i % 4, (float(i / 4) + 0.25 + 0.5 * rs.randf()) / ceilf(FLEET / 4.0)])
	for q in EAST.size():
		for i: int in EAST[q]:
			who.append([4 + q, (i + 0.25 + 0.5 * rs.randf()) / EAST[q]])
	var cl := range(lanes.size()).filter(func(q: int) -> bool: return lanes[q].campus)
	for i in CAMPUS:
		who.append([cl[i * 3 % cl.size()], -1.0])
	for i in who.size():
		var l := lanes[who[i][0]]
		var d := Driver.new()
		d.lane = l
		d.s = who[i][1] * l.n if who[i][1] >= 0.0 else _public(l, rs.randf())
		d.cruise = rs.randf_range(9.0, 12.5)
		var c := Car.new()
		var p := l.at(d.s)
		var q := l.at(d.s + 1.0)
		w.add_child(c)
		var kd: String = KINDS[i % KINDS.size()] if i < FLEET else ["sedan", "suv", "hatch", "taxi", "sedan", "van", "suv", "hatch"][i % 8 if not l.campus else i % 3]
		var hue: int = [6, 1, 3, 1, 6, 0, 5, 1, 3, 6, 4, 2][rs.randi() % 12]
		if kd == "bus":
			hue = [0, 5][i % 2]                                    # 车身上的字是白的，得配深色
		elif kd == "taxi":
			hue = [2, 4][i % 3 % 2]
		c.setup(w.cars.size(), kd, Vector3(p.x, MapData.H(p.x, p.y) + 0.02, p.y), atan2(-(q.x - p.x), -(q.y - p.y)), hue, "plate%d" % (rs.randi() % 4), true)
		c.remote = not w.host
		if c.remote:
			c.track = Track.new()
		w.cars.append(c)
		d.car = c
		if c.kind == "bus":
			for q2: Array in MapData.logic.bus:
				var best := 0
				for m in l.n:
					if l.pts[m].distance_squared_to(Vector2(q2[0], q2[1])) < l.pts[best].distance_squared_to(Vector2(q2[0], q2[1])):
						best = m
				var gap := l.pts[best].distance_to(Vector2(q2[0], q2[1]))
				if gap < 8.6:
					d.halts.append(Vector2(best, minf(0.0, 4.7 - gap)))
		drivers.append(d)

## 会进校园的车只从校外的路段上开始，进校出校都走校门
func _public(l: Lane, f: float) -> float:
	var ok := []
	for i in l.n:
		if l.cap[i] == 0.0 and l.cap[(i + 12) % l.n] == 0.0:
			ok.append(i)
	return float(ok[int(f * ok.size()) % ok.size()])

func load_rides() -> void:
	if rides.is_empty():
		for raw: Dictionary in MapData.logic.ride:
			rides.append(_prepare(raw))

func _prepare(src: Dictionary) -> Lane:
	var l := Lane.new()
	var raw := PackedVector2Array()
	for q: Array in src.p:
		raw.append(Vector2(q[0], q[1]))
	var carry := 0.0
	l.campus = int(src.get("cam", 0)) == 1
	var cv: Array = src.get("v", [])
	for i in raw.size():
		var a := raw[i]
		var b := raw[(i + 1) % raw.size()]
		var L := a.distance_to(b)
		var t := carry
		while t < L:
			l.pts.append(a.lerp(b, t / L))
			l.cap.append(float(cv[i]) if i < cv.size() else 0.0)
			t += STEP
		carry = t - L
	l.n = l.pts.size()
	l.vmax.resize(l.n)
	for i in l.n:
		var u := l.pts[i] - l.pts[posmod(i - 2, l.n)]
		var v := l.pts[(i + 2) % l.n] - l.pts[i]
		var k := absf(u.angle_to(v)) / (STEP * 2.0)
		l.vmax[i] = minf(30.0 if l.cap[i] == 0.0 else l.cap[i], sqrt(3.4 / maxf(k, 0.0001)))
	for pass_i in 2:
		for i in range(l.n - 1, -1, -1):
			l.vmax[i] = minf(l.vmax[i], sqrt(pow(l.vmax[(i + 1) % l.n], 2) + 2.0 * 2.6 * STEP))
	for st: Array in src.stop:
		var at := raw[int(st[0])]
		var b := 0
		for i in l.n:
			if l.pts[i].distance_squared_to(at) < l.pts[b].distance_squared_to(at):
				b = i
		l.stops.append([float(b), int(st[1]), int(st[2])])
	return l

func on(i: int) -> bool:
	return level >= 2 or level == 1 and i % 2 == 0

## 竞速：车流多少。关掉的车收到地图外面
func set_level(n: int) -> void:
	if n == level:
		return
	level = n
	for i in drivers.size():
		var c := drivers[i].car
		if on(i) == c.visible:
			continue
		c.visible = on(i)
		c.collision_layer = 4 if on(i) else 0
		if not w.host:
			if not on(i):
				c.track.clear()
				c.global_position = Vector3(-3000, -400, 3000 + i * 20)
			continue
		if on(i):
			drivers[i].s = _public(drivers[i].lane, randf()) if drivers[i].lane.campus else randf() * drivers[i].lane.n
			_put(drivers[i])
		else:
			c.place(Vector3(-3000, -400, 3000 + i * 20), 0.0)

func _put(d: Driver) -> void:
	var p := d.lane.at(d.s)
	var t := d.lane.at(d.s + 1.0) - p
	d.wait = 0.0
	d.off = 0.0
	d.off_t = 0.0
	d.back = 0.0
	d.jam = 0.0
	d.stay = 0.0
	d.think = 0.0
	d.tight = false
	d.wall = false
	d.car.stun = 0.0
	d.car.place(Vector3(p.x, MapData.H(p.x, p.y) + 0.02, p.y), atan2(-t.x, -t.y))

## 竞速：把这一带的车请走，发车用
func clear_zone(pts: Array[Vector3], rad: float, first: bool) -> void:
	for i in drivers.size():
		var d := drivers[i]
		if not on(i):
			continue
		var hit := false
		for p in pts:
			hit = hit or d.car.global_position.distance_to(p) < rad + (12.0 if first else 0.0)
		if not hit:
			continue
		for tries in 30:
			d.s = _public(d.lane, randf()) if d.lane.campus else randf() * d.lane.n
			var q := d.lane.at(d.s)
			var ok := true
			for p in pts:
				ok = ok and Vector2(p.x, p.z).distance_to(q) > rad + 40.0
			for c in w.cars:
				ok = ok and Vector2(c.global_position.x, c.global_position.z).distance_to(q) > 12.0
			if ok:
				break
		_put(d)

func tick(dt: float) -> void:
	for i in drivers.size():
		var d := drivers[i]
		if not on(i):
			continue
		if d.car.stun > 0.0:                                         # 刚被赛车撞了：踩住刹车
			d.car.stun -= dt
			d.gliding = false
			d.car.sim(-1.0 if d.car.speed() > 0.8 else 0.0, 0.0, true, dt)
			d.jam += dt
			continue
		if (w.tick + i) % (10 if d.far else 5) == 0:
			_look(d)
		if (w.tick + i) % 15 == 0:
			d.far = _nearest(d.car.global_position) > 95.0
			if w.race and d.far:
				for r in w.race.racers:
					d.far = d.far and (not r.active or r.global_position.distance_to(d.car.global_position) > 45.0)
			if w.race and _unblock(d, dt * 15.0):
				continue
		if not d.gliding:
			_drive(d, dt)
		elif (w.tick + i) % 3 == 0:
			_drive(d, dt * 3.0)                                      # 远处的车每 3 步想一次
		else:
			var c := d.car                                           # 其余时候顺着现在的方向挪
			c.global_position += c.vel * dt + Vector3(0, c.speed() * tan(c.pitch) * dt, 0)
	if w.tick % 12 == 0:
		var d := drivers[(w.tick / 12) % drivers.size()]
		if not on((w.tick / 12) % drivers.size()):
			return
		if not d.lane.campus and _nearest(d.car.global_position) > (NEAR if w.race == null else 430.0):      # 赛车快，街上的车留在更大的范围里
			_relocate(d, NEAR - 15.0 if w.race == null else 400.0)

func pl_speed(p: Player) -> float:
	return w.cars[p.car].vel.length() if p.car >= 0 else 0.0

## 有赛车停在它跟前走不了：多半是互相等着，谁也不动
func _pinned(c: Car) -> bool:
	for r in w.race.racers:
		if r.active and r.vel.length_squared() < 2.0 and r.global_position.distance_squared_to(c.global_position) < 200.0:
			return w.race.state == Race.RUN
	return false

## 竞速：撞歪了、横在路上开不动的车，过一会儿挪走，不让它一直堵着路。
## 没人看见、或者有赛车被它堵住时 6 秒就挪，在人眼前等到 16 秒
func _unblock(d: Driver, dt: float) -> bool:
	var c := d.car
	var moving := c.speed() > 1.5 and absf(d.lat) < 2.5
	if moving or d.red and absf(d.lat) < 1.5 or d.dwell > 0.0:
		d.jam = maxf(0.0, d.jam - dt * 2.0)
		return false
	d.jam += dt
	if d.jam > 16.0 or d.jam > 6.0 and (_pinned(c) or w.props.unseen(c.global_position)):
		var keep := d.jam
		d.jam = 1e7
		var was := c.global_position
		_relocate(d, 400.0)
		d.jam = 0.0 if c.global_position != was else keep - 3.0
		return true
	return false

func _nearest(p: Vector3) -> float:
	var b := 1e9
	for pl: Player in w.players.values():
		b = minf(b, pl.global_position.distance_to(p))
	return b

## 周围多远以内有哪些会挡路的：[位置, 半宽, 半长, 沿我方向的速度, 是不是停着没人的车]
func _near(c: Car, reach: float) -> Array:
	var me := Vector2(c.global_position.x, c.global_position.z)
	var near: Array = []                                          # [位置, 半宽, 半长, 沿我方向的速度]
	var f := c.forward()
	for o in w.cars:
		if o != c:
			var p := Vector2(o.global_position.x, o.global_position.z)
			var ol: float = o.spec.len * 0.5
			var ow: float = o.spec.w * 0.5 + 0.04
			if p.distance_squared_to(me) < (reach + 2.7 + ol) * (reach + 2.7 + ol):
				var along := absf(f.dot(o.forward()))
				var skew := sqrt(maxf(0.0, 1.0 - along * along))      # 斜着的车，车角会伸到旁边车道
				near.append([p, ol * skew + ow * along, ol * along + ow * skew, o.vel.dot(f), not o.ai and not o.seats.any(func(x: int) -> bool: return x != 0) and o.vel.length_squared() < 0.1])
	for q: Array in w.props.loose_cars():                         # 被撞离车位的车，当成一辆停着没人的车绕开
		var x: Transform3D = q[1]
		var p := Vector2(x.origin.x, x.origin.z)
		if p.distance_squared_to(me) < (reach + 5.0) * (reach + 5.0) and absf(x.origin.y - c.global_position.y) < 3.0:
			var along := absf(f.dot(x.basis.z.normalized()))
			var skew := sqrt(maxf(0.0, 1.0 - along * along))
			near.append([p, 2.25 * skew + 0.94 * along, 2.25 * along + 0.94 * skew, (q[2] as Vector3).dot(f), (q[2] as Vector3).length_squared() < 0.1])
	for pl: Player in w.players.values():
		if pl.car < 0:
			var p := Vector2(pl.global_position.x, pl.global_position.z)
			if p.distance_squared_to(me) < reach * reach:
				near.append([p, 0.55, 0.4, 0.0])
	for q in w.npcs.list:
		var p := Vector2(q.pos.x, q.pos.z)
		if p.distance_squared_to(me) < reach * reach:
			if q.lane:
				near.append([p, 0.45 if q.lat > 0.6 else 0.25, 1.0, q.speed_now])           # 骑车的人贴着路边，不用跟在后面
			else:
				near.append([p, 0.5, 0.4, 0.0])
	return near

## 从现在的位置挪到横移 off 再往前走，多远会碰到东西。返回 [净距, 碰到的那个]，没有就是 [99, []]
func _scan(d: Driver, near: Array, off: float, reach: float, pad: float, ease := 6.0) -> Array:
	var half: float = d.car.spec.len * 0.5
	var wide: float = d.car.spec.w * 0.5 + pad
	var k := half + 0.4
	while k < reach:
		var s := d.s + k / STEP
		var p := d.lane.at(s)
		var t := (d.lane.at(s + 1.0) - p).normalized()
		# 横移不是瞬间完成的：从现在的位置过渡过去
		var side := lerpf(d.lat, off, clampf((k - half) / ease, 0.0, 1.0))
		p += Vector2(t.y, -t.x) * side
		for o: Array in near:
			var r: Vector2 = o[0] - p
			if absf(r.dot(t)) < 1.0 + float(o[2]) and absf(r.cross(t)) < float(o[1]) + wide:
				return [k - half + r.dot(t) - float(o[2]), o]
		k += 1.6
	return [99.0, []]

## 往旁边挪 shift 米的话，那一侧有没有车正和自己并排
func _beside(d: Driver, near: Array, shift: float) -> bool:
	if absf(shift) <= 0.5:
		return false
	var c := d.car
	var me := Vector2(c.global_position.x, c.global_position.z)
	var half: float = c.spec.len * 0.5
	var wide: float = c.spec.w * 0.5 + 0.21
	var lt := (d.lane.at(d.s + 1.0) - d.lane.at(d.s)).normalized()
	var ln := Vector2(lt.y, -lt.x) * signf(shift)
	for o: Array in near:
		var r: Vector2 = o[0] - me
		var u := r.dot(ln)
		if o.size() > 4 and absf(r.dot(lt)) < half + float(o[2]) + 0.6 and u > 0.8 and u < wide + float(o[1]) + absf(shift):
			return true
	return false

## 打满方向横移这么多米，大约要往前走多远
func _tight_ease(shift: float) -> float:
	return maxf(3.0, absf(shift) * 1.2)

## 绕开前面的东西要横移多少：两侧都试，挑挪得最少、真走得通、不撞墙的。都不行返回 INF
func _plan(d: Driver, tight := false) -> float:
	var near := _near(d.car, 30.0).filter(func(o: Array) -> bool: return float(o[3]) < 2.5)      # 和我同向、正开走的不算挡路
	var far := 24.0 if d.wait < 7.0 else 15.0                        # 等久了就不要求前面空那么远，过了这一辆再说
	var pad := 0.36 if d.wait < 7.0 else 0.26
	var best := INF
	var cost := INF
	for i in range(-10, 11):
		var off := i * 0.6
		var c := absf(off - d.lat) + absf(off) * 0.5 + (2.6 if off < 0.0 else 0.0)
		if c >= cost or _beside(d, near, off - d.lat) or off < -0.7 and not _on_road(d, off):
			continue
		if float(_scan(d, near, off, far, pad, _tight_ease(off - d.lat) if tight else maxf(5.0, absf(off - d.lat) * 1.7))[0]) > 90.0 and _no_wall(d, off, far - 4.0):
			best = off
			cost = c
	return best

## 实在绕不过去就改道：附近有别的路线、方向差不多、前面走得通，就换过去
func _reroute(d: Driver) -> bool:
	if d.lane.campus or d.car.kind == "bus":
		return false
	var p := Vector2(d.car.global_position.x, d.car.global_position.z)
	var f := d.car.forward()
	var was := [d.lane, d.s, d.lat]
	for l in lanes:
		if l == was[0] or l.campus:
			continue
		var b := 0
		for i in l.n:
			if l.pts[i].distance_squared_to(p) < l.pts[b].distance_squared_to(p):
				b = i
		var t := (l.at(b + 1.0) - l.at(b)).normalized()
		if l.pts[b].distance_to(p) > 5.0 or t.dot(Vector2(f.x, f.z)) < 0.6:
			continue
		d.lane = l
		d.s = float(b)
		d.lat = (p - l.pts[b]).dot(Vector2(t.y, -t.x))
		var go := _plan(d)
		if go < INF:
			d.off = go
			d.ease = maxf(5.0, absf(go - d.lat) * 1.7)
			d.off_t = 11.0 if go != 0.0 else 0.0
			d.wait = 2.5
			rerouted += 1
			return true
	d.lane = was[0]
	d.s = was[1]
	d.lat = was[2]
	return false

## 往右绕时那边得是另一条车道，不能上人行道
func _on_road(d: Driver, off: float) -> bool:
	var p := d.lane.at(d.s + 4.0)
	var t := (d.lane.at(d.s + 5.0) - p).normalized()
	p += Vector2(t.y, -t.x) * off
	for l in lanes:
		if l != d.lane:
			for q in l.pts:
				if q.distance_squared_to(p) < 1.0:                      # 以前放宽到 1.8 米，车身会探到人行道的树上
					return true
	return false

var _ball: SphereShape3D
func _no_wall(d: Driver, off: float, far := 20.0) -> bool:
	if _ball == null:
		_ball = SphereShape3D.new()
		_ball.radius = 1.15
	var q := PhysicsShapeQueryParameters3D.new()
	_ball.radius = maxf(1.15, float(d.car.spec.w) * 0.5 + 0.12)      # 公交车、货车比小车宽
	q.shape = _ball
	q.collision_mask = 1 | Knock.LAYER
	var sp := w.get_world_3d().direct_space_state
	var ease := maxf(5.0, absf(off - d.lat) * 1.7)
	var k := 1.5
	while k < far:
		var p := d.lane.at(d.s + k / STEP)
		var t := (d.lane.at(d.s + k / STEP + 1.0) - p).normalized()
		p += Vector2(t.y, -t.x) * lerpf(d.lat, off, clampf(k / ease, 0.0, 1.0))
		q.transform = Transform3D(Basis(), Vector3(p.x, MapData.H(p.x, p.y) + 1.6, p.y))
		if not sp.intersect_shape(q, 1).is_empty():
			return false
		k += 1.6
	return true

## 沿自己的路线往前看，找最近的障碍
func _look(d: Driver) -> void:
	var c := d.car
	var v := maxf(0.0, c.speed())
	var reach := 9.0 + v * 1.7
	var near := _near(c, reach)
	d.gap = 99.0
	d.gap_v = 0.0
	d.dead = false
	d.hold = false
	if near.is_empty():
		return
	# 想横移的那一侧有车和自己并排：先保持现在的位置往前走。两辆车都要往对方那边并时，不这样就会互相当成障碍，一起停死
	d.hold = _beside(d, near, d.off + d.berth - d.lat)
	var h := _scan(d, near, d.lat if d.hold else d.off + d.berth, reach, 0.21, _tight_ease(d.off - d.lat) if d.tight else d.ease if d.off != 0.0 else 6.0)
	if not h[1].is_empty():
		var o: Array = h[1]
		d.gap = h[0]
		d.gap_v = o[3]
		d.dead = o.size() > 4 and o[4]

func _drive(d: Driver, dt: float) -> void:
	d.gliding = false
	var c := d.car
	var l := d.lane
	var p := Vector2(c.global_position.x, c.global_position.z)
	# 投影到路线
	var best := 1e9
	var bs := d.s
	for k in range(-2, 5):
		var i := floori(d.s) + k
		var a := l.pts[posmod(i, l.n)]
		var b := l.pts[posmod(i + 1, l.n)]
		var t := clampf((p - a).dot(b - a) / (b - a).length_squared(), 0, 1)
		var q := a.lerp(b, t).distance_squared_to(p)
		if q < best - 1e-7:                                         # 阈值再大，慢车每步挪的那点距离会被吃掉，永远停在原地
			best = q
			bs = i + t
	d.s = bs
	if d.s >= l.n:
		d.s -= l.n
	var v := c.speed()
	var half: float = c.spec.len * 0.5
	var vt := minf(d.cruise, l.vmax[posmod(floori(d.s) + 1, l.n)])
	d.red = false
	for st: Array in l.stops:
		var ahead := fposmod(float(st[0]) - d.s, l.n) * STEP - half - 0.5
		if ahead > -1.5 and ahead < 45.0:
			var light := MapData.signal_state(w.clock, st[1], st[2])
			if light == 2 or (light == 1 and ahead > v * v / 9.0):
				vt = minf(vt, sqrt(2.0 * 2.8 * maxf(0.0, ahead)))
				d.red = true
	var berth := 0.0
	if c.kind == "bus" and d.off == 0.0:
		for i in d.halts.size():
			var ahead := fposmod(d.halts[i].x - d.s, l.n) * STEP
			if i != d.served and ahead < 34.0 and not d.far:
				berth = d.halts[i].y
			if i == d.served or ahead > 42.0:
				continue
			vt = minf(vt, sqrt(2.0 * 1.5 * maxf(0.0, ahead - 0.8)))
			d.red = true
			if ahead < 2.4 and v < 0.6:
				d.dwell += dt
				vt = 0.0
				if d.dwell > DWELL:
					d.served = i
					d.dwell = 0.0
	d.berth = move_toward(d.berth, berth, 1.1 * dt * clampf(v * 0.3, 0.0, 1.0))
	var free := vt
	if d.gap < 90.0:
		var room := maxf(0.0, d.gap - (5.8 if d.dead and not d.tight and (d.off == 0.0 or absf(d.lat - d.off) > 1.6) else 1.2 if d.tight else 1.8) - maxf(0.0, v) * 0.15)      # 前面是没人的车：停远一点，才转得出来
		vt = minf(vt, sqrt(pow(maxf(0.0, d.gap_v), 2) * 0.85 + 2.0 * 3.4 * room))
		if d.gap < (0.7 if d.tight else 1.2) or d.gap_v < -0.3 and d.gap < 6.0:      # 前车正往后退：停下等它
			vt = 0.0
	if d.stay > 0.0:
		d.stay -= dt
		vt = 0.0
	# 横移还没到位时慢慢来，免得车角蹭到旁边那辆
	var on := l.at(d.s)
	var tg := (l.at(d.s + 1.0) - on).normalized()
	d.lat = (p - on).dot(Vector2(tg.y, -tg.x))
	var aim := d.lat if d.hold else d.off + d.berth
	if absf(d.lat - aim) > 0.7:
		vt = minf(vt, maxf(2.4, v - 1.0))                                # 开得快时慢慢收油，不急刹急转
	if absf(d.off) > 0.5:
		vt = minf(vt, 7.0)
	# 堵住了：按喇叭，再试着绕开，最后在没人看见的时候换个地方
	if absf(v) < 0.5 and free > 1.0 and not d.red:
		d.wait += dt
	else:
		d.wait = maxf(0.0, d.wait - dt * 2.0)
	d.honk = maxf(0.0, d.honk - dt)
	var slowly := l.cap[posmod(floori(d.s), l.n)] > 0.0              # 校内：等人先走，不按喇叭、不硬绕
	if d.wait > 3.0 and d.honk <= 0.0 and not slowly:
		d.honk = randf_range(4.0, 7.0)
	c.horn = d.honk > 0.0 and d.wait > 3.0 and fmod(d.honk, 7.0) > 3.4
	if d.off_t > 0.0:
		d.off_t -= dt
		if d.off_t <= 0.0 or d.off != 0.0 and d.off_t < 8.0 and v > 1.5 and absf(d.lat - d.off) < 0.8 and _lane_free(c, on, tg, 2.0, 16.0):      # 已经绕过去、前面空着，就早点并回
			if _lane_free(c, on, tg):
				d.off = 0.0
				d.off_t = 0.0
			else:
				d.off_t = 0.8                                        # 旁边还有车，晚点再并回去
	# 绕行只在开始时看过前面二十来米；路一弯、旁边多出杆子就会蹭上，所以边走边看：挡住了就并回，并不回去就先停
	d.wall_t -= dt
	if absf(d.off) < 0.5:
		d.wall = false
	elif d.wall_t <= 0.0:
		d.wall_t = 0.35
		d.wall = not _no_wall(d, d.off, 5.0 + half + maxf(0.0, v) * 1.6)
		if d.wall and _lane_free(c, on, tg, 2.0, 7.0):
			d.off = 0.0
			d.off_t = 0.0
			d.wall = false
	if d.wall:
		vt = minf(vt, 1.2)
	if d.tight and (d.off == 0.0 or absf(d.lat - d.off) < 0.6):
		d.tight = false
	d.think -= dt
	if d.off != 0.0 and c.last_hit > 1.2 and d.back <= 0.0:              # 绕行时蹭到路边的东西：退出来，回自己车道重新想
		d.off = 0.0
		d.off_t = 0.0
		d.think = 2.0
		_back_up(d, 4.0, 2)
	if d.think <= 0.0 and not d.red and d.gap < 26.0 and (d.dead and d.off == 0.0 or d.wait > (4.0 if d.dead or d.off != 0.0 else 9.0 + d.car.id % 5)):
		d.think = 0.7                                                # 前面是停着没人的车就绕；跟在别人后面的先排队，等久了再自己找路
		var go := _plan(d)
		d.tight = false
		if go == INF and d.wait > 9.0:
			go = _plan(d, true)
			d.tight = go < INF and go != 0.0
		if go < INF:
			d.off = go
			d.ease = maxf(5.0, absf(go - d.lat) * 1.7)
			d.off_t = 11.0 if go != 0.0 else 0.0
			d.wait = minf(d.wait, 2.5)
		elif d.wait > 9.0 and _reroute(d):
			pass
		elif d.wait > 6.0 and d.gap < 7.0:                           # 太近了转不出来：退几米再看
			_back_up(d, 7.5 - d.gap, 9)
	if slowly and d.wait > 20.0:
		_relocate(d)
	if d.wait > 24.0 or best > 64.0 or not MapData.in_bounds(c.global_position):
		_relocate(d)
	if d.back > 0.0:
		d.back -= dt
		d.room += v * dt
		if d.room <= 0.0 or _free_behind(c) < 1.4:
			d.back = minf(d.back, 0.4)
		c.sim(-0.45 if d.back > 0.4 and v > -1.6 else 0.0, 0.0, d.back <= 0.4, dt)
		return
	if d.far and d.off == 0.0 and absf(d.lat) < 1.2:
		d.gliding = true
		_glide(d, vt, dt)
		return
	# 纯跟踪转向
	var look := 4.2 + maxf(0.0, v) * 0.42
	if absf(d.lat - aim) > 0.7:
		look = maxf(3.2, v * 1.2)
	var g := l.at(d.s + look / STEP)
	var tn := (l.at(d.s + look / STEP + 1.0) - g).normalized()
	g += Vector2(tn.y, -tn.x) * aim
	var to := g - p
	var f := c.forward()
	var ang := Vector2(f.x, f.z).angle_to(to)
	var want := atan(2.0 * float(c.spec.base) * sin(ang) / maxf(2.0, to.length()))
	var smax := lerpf(0.60, 0.115, pow(clampf(absf(v) / 25.0, 0, 1), 0.62))
	var e := vt - v
	var thr := clampf(e * 0.55, -1.0, 0.85)
	if vt < 0.2 and v < 0.6:
		c.sim(0.0, clampf(want / smax, -1, 1), true, dt)
	else:
		c.sim(thr if e > 0.0 or v > 0.6 else 0.0, clampf(want / smax, -1, 1), false, dt)

## 远处的车直接沿路线滑行，不做轮胎和碰撞计算
func _glide(d: Driver, vt: float, dt: float) -> void:
	var c := d.car
	var v := maxf(0.0, c.speed())
	v = move_toward(v, vt, (3.2 if vt > v else 7.0) * dt)
	d.s = fposmod(d.s + v * Car.TICK / STEP, float(d.lane.n))        # 位置每步都在走，这里只补这一步
	var p := d.lane.at(d.s)
	var t := (d.lane.at(d.s + 1.2) - d.lane.at(d.s - 1.2)).normalized()
	var y := atan2(-t.x, -t.y)
	c.steer = clampf(-angle_difference(c.yaw, y) / maxf(0.01, v * dt) * float(c.spec.base), -0.5, 0.5) if v > 0.5 else 0.0
	c.brake_on = vt < v - 0.5
	c.last_hit = 0.0
	c.yaw = y
	c.vel = Vector3(t.x, 0, t.y) * v
	var h := MapData.H(p.x, p.y)
	c.pitch = lerpf(c.pitch, atan2(MapData.H(p.x + t.x * 2.0, p.y + t.y * 2.0) - MapData.H(p.x - t.x * 2.0, p.y - t.y * 2.0), 4.0), 0.2)
	c.roll = lerpf(c.roll, 0.0, 0.2)
	c.global_position = Vector3(p.x, h, p.y)
	c.rotation = Vector3(0, y, 0)

## 并回原车道之前看一眼：路线上和自己并排、前后几米内有没有车
func _lane_free(c: Car, on: Vector2, tg: Vector2, behind := 2.0, ahead := 4.5) -> bool:
	for o in w.cars:
		if o == c:
			continue
		var r := Vector2(o.global_position.x, o.global_position.z) - on
		if absf(r.cross(tg)) < 2.3 and r.dot(tg) > -(float(c.spec.len) + float(o.spec.len)) * 0.5 - behind - maxf(0.0, Vector2(o.vel.x, o.vel.z).dot(tg)) * 0.8 and r.dot(tg) < (float(c.spec.len) + float(o.spec.len)) * 0.5 + ahead:
			return false
	return true

## 倒车；后面跟着车就让后面的先退，退完等几秒再跟上来，不然刚让出来的地方又被占了
func _back_up(d: Driver, m: float, deep: int, asked := false) -> void:
	if d.back > 0.0:
		return
	var free := _free_behind(d.car)
	if free > 2.0:
		d.room = minf(m, free - 1.3)
		d.back = 5.0
	if asked:
		d.stay = 7.0
	if free > m + 0.9 or deep <= 0:
		return
	for o in drivers:
		if o != d and _behind(d.car, o.car) < 12.0 and o.car.forward().dot(d.car.forward()) > 0.5:
			_back_up(o, m + 1.0, deep - 1, true)

## o 离 c 的车尾多远。只算 c 身后这一条，旁边车道排队的不算；不在身后返回 INF
func _behind(c: Car, o: Car) -> float:
	var f := c.forward()
	var r := o.global_position - c.global_position
	var skew := absf(o.forward().cross(f).y)
	if r.dot(f) > -0.9 or absf(r.y) > 2.5 or absf(r.x * f.z - r.z * f.x) > (float(c.spec.w) + float(o.spec.w)) * 0.5 + 0.2 + 1.6 * skew:
		return INF
	return maxf(0.0, -r.dot(f) - float(c.spec.len) * 0.5 - (float(o.spec.len) * sqrt(maxf(0.0, 1.0 - skew * skew)) + float(o.spec.w) * skew) * 0.5)      # 两车斜着时按车角算

func _free_behind(c: Car) -> float:
	var b := 30.0
	for o in w.cars:
		if o != c:
			b = minf(b, _behind(c, o))
	var f := c.forward()
	for pl: Player in w.players.values():
		var r := pl.global_position - c.global_position
		if pl.car < 0 and r.dot(f) < 0.0 and absf(r.x * f.z - r.z * f.x) < 1.8 and absf(r.y) < 2.5:
			b = minf(b, maxf(0.0, -r.dot(f) - float(c.spec.len) * 0.5 - 1.0))
	return minf(b, _wall_behind(c)) if b > 0.9 else b

## 车尾后面多远有树、杆子或墙。以前倒车只看车和人，斜着退会蹭上人行道的树
func _wall_behind(c: Car) -> float:
	if _ball == null:
		_ball = SphereShape3D.new()
	var rad := float(c.spec.w) * 0.5 + 0.12
	var half := float(c.spec.len) * 0.5
	_ball.radius = rad
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = _ball
	q.collision_mask = 1 | Knock.LAYER
	var sp := w.get_world_3d().direct_space_state
	var f := c.forward()
	var k := 0.3
	while k < 9.0:
		var p := c.global_position - f * (half - rad + k)
		q.transform = Transform3D(Basis(), Vector3(p.x, MapData.H(p.x, p.z) + rad + 0.45, p.z))
		if not sp.intersect_shape(q, 1).is_empty():
			return maxf(0.0, k - 0.6)
		k += 0.6
	return 30.0

## 有没有玩家可能正看着：45 米内，除非在背后 15 米以外
func _seen(at: Vector3) -> bool:
	for pl: Player in w.players.values():
		var r := at - pl.global_position
		if r.length() < 45.0 and not (r.length() > 15.0 and r.normalized().dot(Vector3(-sin(pl.yaw), 0, -cos(pl.yaw))) < -0.2):
			return true
	return false

## within：只换到离某个玩家这么近的地方
func _relocate(d: Driver, within := 1e9) -> void:
	if _seen(d.car.global_position) and d.jam < 1e6:
		return
	for tries in 12:
		var s := randf() * d.lane.n if not d.lane.campus else _public(d.lane, randf())
		var p := d.lane.at(s)
		var q := Vector3(p.x, MapData.H(p.x, p.y) + 0.02, p.y)
		var near := _nearest(q)
		var ok := near > 90.0 and near < within
		for c in w.cars:
			ok = ok and c.global_position.distance_to(q) > 14.0
		if w.race:                                                 # 也别落在电脑赛车跟前
			for r in w.race.racers:
				ok = ok and (not r.active or r.global_position.distance_to(q) > 60.0 + r.vel.length() * 1.5)
		for pl: Player in w.players.values():                      # 别在人眼前凭空出现
			var r := q - pl.global_position
			if r.length() < (170.0 if w.race == null else clampf(pl_speed(pl) * 5.0 + 60.0, 170.0, 360.0)) and r.normalized().dot(Vector3(-sin(pl.yaw), 0, -cos(pl.yaw))) > 0.35:
				ok = false
		if ok:
			var t := d.lane.at(s + 1.0) - p
			if within > 1e8:
				moved += 1
			d.s = s
			d.wait = 0.0
			d.off = 0.0
			d.off_t = 0.0
			d.car.place(q, atan2(-t.x, -t.y))
			return

## 为什么绕不开，给测试看：每个横移量被什么挡住
func why(d: Driver) -> String:
	var near := _near(d.car, 30.0).filter(func(o: Array) -> bool: return float(o[3]) < 2.5)
	var s := ""
	for i in range(-8, 9, 2):
		var h := _scan(d, near, i * 0.6, 15.0, 0.18, maxf(5.0, absf(i * 0.6 - d.lat) * 1.7))
		s += "%.1f:%s " % [i * 0.6, "并排" if _beside(d, near, i * 0.6 - d.lat) else "%.1f米处%s" % [h[0], h[1][0]] if float(h[0]) < 90.0 else "通" if _no_wall(d, i * 0.6, 11.0) else "墙"]
	return s + " 后面空 %.1f 米" % _free_behind(d.car)
