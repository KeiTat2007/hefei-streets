class_name RaceOrbit
extends RefCounted
## 冲线以后的环绕镜头：绕着自己那辆还在跑的车慢慢转圈，高低远近一直在变。
## 转的速度只看时间；沿着车接下来要走的路往前看两秒多，前面有墙、树、桥洞就提前慢慢收近，不会到跟前才跳。

const LOOP := 15.0                         ## 转一圈多少秒
const N := 14                              ## 往前看几个时刻
const STEP := 0.2                          ## 隔多久看一个，合起来 2.6 秒
const PULL := 2.0                          ## 收近按每秒几米来打算
const SIZE := [1.0, 0.88, 0.76, 0.65, 0.56]   ## 躲杆子最多收到多小；再小就不躲了，一闪而过看不出来

var on := false
var fresh := true
var t := 0.0
var a := 0.0                               ## 镜头在车的哪个方位（按地图的方向算）。只跟时间走，车拐弯不影响，背景才会匀速转过去
var ang := 0.0                             ## 相对车尾转过多少
var yaw := 0.0                             ## 慢慢跟着车头，用来估正面还是侧面
var lim := 6.0                             ## 现在离多远
var lim_v := 0.0
var goal := 6.0                            ## 打算离多远；收近马上听，放远要等障碍过去一会儿
var hold := 0.0
var in_n := 0                              ## 镜头连着几帧碰在东西里
var up := 1.4
var lift := 0.0                            ## 旁边有车流、有别的赛车时抬高多少，从它头上过去
var lift_v := 0.0
var roof := 4.6                            ## 头顶上多高有东西
var roof_v := 0.0
var r0 := 6.0                              ## 刚接手时的距离，慢慢过渡
var h0 := 1.4
var aim := Vector3.ZERO
var base_y := 0.0
var shift := 0.0                           ## 界面在右边时把车往左挪
var ui := false
var fi := 0
var ok := PackedFloat32Array()             ## 每个时刻最多能离多远
var hid := PackedByteArray()               ## 那个时刻车和镜头之间隔着东西
var mv := PackedVector3Array()
var yw := PackedFloat32Array()
var ball := SphereShape3D.new()
var pq := PhysicsShapeQueryParameters3D.new()
# 测试用
var test := false
var turns := 0.0
var bad := 0                               ## 镜头在东西里面的帧数
var cut_n := 0                             ## 没料到、临时躲开的帧数
var hide_n := 0                            ## 车和镜头之间隔着东西的帧数
var hit_car := 0                           ## 镜头钻进别的车里的帧数
var who := {}
var sum := [0, 0.0, 99.0]                  ## 帧数、距离合计、最近

func _init() -> void:
	ball.radius = 0.16
	pq.shape = ball
	pq.collision_mask = 1 | Knock.EYE
	ok.resize(N)
	hid.resize(N)
	mv.resize(N)
	yw.resize(N)

func start() -> void:
	on = true
	fresh = true
	t = 0.0
	turns = 0.0

func stop(cam: FollowCam) -> void:
	on = false
	shift = 0.0
	cam.h_offset = 0.0

func want_r(c: Racer, rel: float, at: float) -> float:
	var side := absf(sin(rel))
	return (4.5 if c.bike else 5.9) * (1.0 + 0.16 * sin(at * TAU / 23.0)) * (1.0 + (0.24 * shift - 0.10) * side)       # 成绩表占着右边时，侧面离远一点，车头车尾才放得下

## 贴得越近抬得越高，从斜上方看车；上面有顶就不抬过顶
func _high(r: float) -> Vector3:
	return Vector3(0, minf(up + lift + 1.25 * (1.0 - smoothstep(1.8, 4.8, r)), roof), 0)

func want_h(at: float) -> float:
	return 1.45 - 0.80 * cos(at * TAU / 37.0) * smoothstep(0.0, 6.0, at)

## 平顺地靠过去，不会冲过头，和帧率无关。返回新的位置和速度
static func damp(x: float, v: float, to: float, om: float, dt: float) -> Vector2:
	var d := x - to
	var k := (v + om * d) * dt
	var e := exp(-om * dt)
	return Vector2(to + (d + k) * e, (v - om * k) * e)

func update(cam: FollowCam, dt: float, c: Racer, guide: RaceAI) -> void:
	var x: Transform3D = c.view.global_transform if c.view else Transform3D(Basis(Vector3.UP, c.yaw), c.global_position)
	var cy := x.basis.get_euler().y
	var pv := x.origin + Vector3(0, float(c.m.roof) * 0.62, 0)
	if fresh:
		var d := cam.global_position - pv
		a = atan2(d.x, d.z)
		r0 = clampf(Vector2(d.x, d.z).length(), 3.0, 12.0)
		h0 = clampf(d.y, 0.4, 4.0)
		up = h0
		lim = r0
		lift = 0.0
		lift_v = 0.0
		roof = 4.6
		roof_v = 0.0
		aim = -cam.global_basis.z
		cut_n = 0
		bad = 0
		hide_n = 0
		hit_car = 0
		sum = [0, 0.0, 99.0]
	if fresh or cam.snap:                                          # 被放回路上了：直接切过去，角度接着转
		yaw = cy
		base_y = pv.y
		lim = lim if fresh else minf(lim, 5.0)
		lim_v = 0.0
		goal = lim
		hold = 0.0
		in_n = 0
		ok.fill(99.0)
		hid.fill(0)
		fresh = false
		cam.snap = false
	t += dt
	fi += 1
	yaw = lerp_angle(yaw, cy, 1.0 - exp(-1.7 * dt))
	var w := TAU / LOOP * smoothstep(0.0, 2.5, t)
	a = wrapf(a + w * dt, -PI, PI)
	ang = wrapf(a - cy, -PI, PI)
	turns += w * dt / TAU
	base_y = lerpf(base_y, pv.y, 1.0 - exp(-9.0 * dt)) if absf(base_y - pv.y) < 2.5 else pv.y
	pv.y = base_y
	var k0 := smoothstep(0.0, 3.0, t)
	var rr := lerpf(r0, want_r(c, a - yaw, t), k0)
	up = lerpf(h0, want_h(t), k0)
	# 往前看两秒多：照车要走的路和镜头要转的角度，哪个时刻会撞上东西、哪个时刻和车之间会隔着墙。每帧轮流看其中几个时刻
	var space := cam.get_world_3d().direct_space_state
	var v := c.vel.length()
	if guide:
		guide.path(STEP, N, v, mv, yw)
	else:
		for k in N:
			mv[k] = c.vel * (STEP * k)
			yw[k] = cy
	ball.radius = 0.26
	for k in N:
		if k > 1 and (k + fi) % 3 != 0:
			continue
		var ft := STEP * k
		var p := pv + mv[k]
		var at := a + w * ft
		var dir := Vector3(sin(at), 0, cos(at))
		var r := lerpf(r0, want_r(c, at - yw[k], t + ft), smoothstep(0.0, 3.0, t + ft))
		var free := _clear(space, p, dir * r + _high(r))
		hid[k] = 1 if free < 1.0 else 0
		if hid[k] and (k > 0 and hid[k - 1] or k < N - 1 and hid[k + 1]):      # 连着两个时刻都隔着东西：是墙，不是一根杆子
			r = maxf(1.0, free * r - 0.2)
		if k > 0 and k < 8:                                          # 镜头自己走的这一段上有没有杆子、树干：有就换个小点的圈
			var was := a + w * (ft - STEP)
			var q := minf(r, ok[k - 1])
			var from := pv + mv[k - 1] + Vector3(sin(was), 0, cos(was)) * q + _high(q)
			for m: float in SIZE:
				var s := r * m
				if _clear(space, from, p + dir * s + _high(s) - from) >= 1.0:
					r = s
					break
		ok[k] = maxf(r, 1.0)
	var most := rr
	for k in N:
		most = minf(most, ok[k] + PULL * maxf(0.0, STEP * k - 0.45))
	var low := lerpf(2.4 if c.bike else 3.1, 1.6 if c.bike else 2.0, absf(sin(a - yaw)))      # 正侧面可以贴得更近，正前正后要让出车头车尾
	# 路线预测看不到车身侧滑，也假定镜头已收到了目标距离。
	# 从镜头的实际半径沿当前速度多扫一小段，提前避开细杆和墙角。
	var ahead := 0.32
	var now_off := Vector3(sin(a), 0, cos(a)) * lim + _high(lim)
	var soon := a + w * ahead
	var next_r := maxf(lim + lim_v * 0.12, 1.2)
	var next_off := Vector3(sin(soon), 0, cos(soon)) * next_r + _high(next_r)
	var blocked := _clear(space, pv + now_off, c.vel * ahead + next_off - now_off) < 1.0
	if blocked:
		most = minf(most, lim - 1.25)
	most = clampf(most, minf(low, rr), rr)
	if most <= goal:
		goal = most
		hold = 0.6
	elif hold > 0.0:                                               # 障碍刚过去先不急着放远，免得一收一放
		hold -= dt
	else:
		goal = move_toward(goal, most, 1.6 * dt)
	var pull_rate := 8.0 if blocked else 5.5
	var q := damp(lim, lim_v, goal, pull_rate if goal < lim else 2.6, dt)
	if in_n > 1:                                                   # 没料到、已经碰上了：很快地收，但不是一帧跳过去
		q = damp(lim, minf(lim_v, 0.0), 1.2, 9.0, dt)
	lim = q.x
	lim_v = q.y
	# 头上有没有顶：桥洞提前半秒多看见
	ball.radius = 0.30
	var sky := _clear(space, pv, Vector3(0, 5.0, 0))
	sky = minf(sky, _clear(space, pv + mv[3], Vector3(0, 5.0, 0)))
	sky = maxf(0.3, sky * 5.0 - 0.35)
	q = damp(roof, roof_v, sky, 9.0 if sky < roof else 2.5, dt)
	roof = q.x
	roof_v = q.y
	ball.radius = 0.16
	# 会碰上的车：抬高，从它头上过去
	var need := 0.0
	if guide:
		for o: Car in guide.race.w.cars:
			if o == c or absf(o.global_position.x - pv.x) > 45.0 or absf(o.global_position.z - pv.z) > 45.0:
				continue
			var inv := o.global_transform.affine_inverse()
			var ov := inv.basis * o.vel
			var hx := float(o.spec.w) * 0.5
			var hz := float(o.spec.len) * 0.5
			for k in 7:
				var ft := STEP * k
				var r := minf(ok[k], lim)
				var at := a + w * ft
				var s := inv * (pv + mv[k] + Vector3(sin(at), 0, cos(at)) * r + _high(r) - Vector3(0, lift, 0)) - ov * ft
				var m := 0.45 + 0.5 * ft
				if absf(s.x) < hx + m and absf(s.z) < hz + m and s.y > -1.0 and s.y < float(o.spec.roof) + 0.6:
					need = maxf(need, float(o.spec.roof) + 0.65 - s.y)
	q = damp(lift, lift_v, need, 4.5 if need > lift else 1.6, dt)
	lift = q.x
	lift_v = q.y
	var here := lim
	var dir := Vector3(sin(a), 0, cos(a))
	var at := dir * lim + _high(lim)
	if not _inside(space, pv + at):
		in_n = 0
	else:                                                          # 只碰上一帧的是杆子，一闪就过去了；连着两帧才是墙
		in_n += 1
		cut_n += 1
		if test:
			pq.transform = Transform3D(Basis(), pv + dir * lim + _high(lim))
			for h in space.intersect_shape(pq, 1):
				# 物理服务器直接生成的碰撞体没有关联节点。
				var node := h.collider as Node
				var n := str(h.rid)
				if is_instance_valid(node):
					n = str(node.get_path())
				who[n] = int(who.get(n, 0)) + 1
		if in_n > 1:
			goal = minf(goal, maxf(1.2, lim * 0.7))
			hold = 0.6
	var pos := pv + at
	var look := pv + x.basis * Vector3(0, 0.05, -0.25)
	aim = aim.slerp((look - pos).normalized(), 1.0 - exp(-14.0 * dt) if t < 1.0 else 1.0).normalized()
	cam.global_transform = Transform3D(Basis.looking_at(aim, Vector3.UP), pos)
	var want := clampf(74.0 - 5.2 * here, 42.0, 62.0) + (4.0 if not c.bike else 0.0)
	cam.fov = lerpf(cam.fov, want, 1.0 - exp(-2.5 * dt))
	shift = lerpf(shift, 1.0 if ui else 0.0, 1.0 - exp(-2.2 * dt))
	var vp := cam.get_viewport().get_visible_rect().size
	cam.h_offset = shift * here * tan(deg_to_rad(cam.fov) * 0.5) * vp.x / vp.y * 0.32
	cam.inside = false
	cam.yaw = a
	cam.pivot = pv
	cam.dist = 1.0
	sum[0] += 1
	sum[1] += here
	sum[2] = minf(sum[2], here)
	if test:
		if _inside(space, pos):
			bad += 1
		if _clear(space, pv, pos - pv) < 1.0:
			hide_n += 1
		for o: Car in guide.race.w.cars if guide else []:
			if o != c and o.visible:
				var s := o.global_transform.affine_inverse() * pos
				if absf(s.x) < float(o.spec.w) * 0.5 + 0.1 and absf(s.z) < float(o.spec.len) * 0.5 + 0.1 and s.y > 0.0 and s.y < float(o.spec.roof) + 0.1:
					hit_car += 1

func _inside(space: PhysicsDirectSpaceState3D, p: Vector3) -> bool:
	pq.transform = Transform3D(Basis(), p)
	pq.motion = Vector3.ZERO
	return not space.intersect_shape(pq, 1).is_empty()

func _clear(space: PhysicsDirectSpaceState3D, from: Vector3, motion: Vector3) -> float:
	pq.transform = Transform3D(Basis(), from)
	pq.motion = motion
	var r := space.cast_motion(pq)
	return r[0] if r.size() > 0 else 1.0
