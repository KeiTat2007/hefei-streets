class_name Racer
extends Car
## 赛车和摩托车的物理。房主、驾驶者本机预测、电脑车手都跑同一份 drive()。
## 抓地时车头按方向盘转、轮胎把侧滑拉回来。
## 拉手刹加方向进入漂移：车头一直往弯里转（按得越久角度越大，没有固定上限），行进方向跟着车头走，同时明显减速；
## 松开手刹，行进方向追上车头，半秒左右恢复抓地。
## 状态全部在 save_state 里，联机回滚重算结果一致。

const FALL := 1.9                    ## 摩托车摔倒到重新骑上要多久
const GHOST := 2.5                   ## 重置以后多久不碰车

var key := "swift"
var m: Dictionary = RaceCars.LIST.swift
var active := false
var bike := false
var driver := ""                      ## 车手名字
var level := -1                       ## 电脑难度，-1 是人
var nos_on := true                    ## 规则：有没有氮气
var cd := 0.001

# 进存档的状态
var sn := 0.0                         ## 方向盘 -1..1
var wz := 0.0                         ## 车头转动角速度，右为正
var dr := 0.0                         ## 漂移方向，0 没在漂
var bw := 0.0                         ## 漂移角每秒变大多少，往弯里为正
var nitro := 0.35
var draft := 0.0                      ## 尾流 0..1
var gy0 := 0.0
var gv := 0.0                         ## 脚下路面的起伏速度
var fall_t := 0.0
var after_resets := 0
var solid := false                         ## 客户端看别人的车：房主说它已经冲线。冲线的消息可能比位置晚到一点，那一会儿也不能闪
var after := false                         ## 比完了，自己接着开：和别的赛车互不碰撞，也不闪
var ghost_t := 0.0
var lean_a := 0.0                     ## 摩托车压车角，右为正
var shift_t := 0.0
var gear := 1

# 这一步的结果，给显示和声音
var boost := false
var hand_on := false
var off_road := 0.0                   ## 压着草地的比例
var air_t := 0.0
var slip := 0.0                       ## 车头和行进方向的夹角，右转为正
var a_long := 0.0
var hit_rel := 0.0                    ## 和别的车撞得多重
var hit_kind := 0                     ## 1 墙 2 车
var hit_at := Vector3.ZERO
var land_v := 0.0
var falls := 0
var boost_in := false
var locked := false
var draft_in := 0.0                   ## 裁判每步写进来：现在能吃到多少尾流
var view: RacerView
var show_only := false                ## 选车页里转着看的那一辆
var is_mine := false                  ## 本机玩家在开，声音放大、画胎痕
var box: BoxShape3D
var box_n: CollisionShape3D

func setup(i: int, _k: String, pos: Vector3, y: float, col: int, pl: String, _is_ai := false) -> void:
	id = i
	kind = "sedan"
	color_i = col
	plate = pl
	yaw = y
	motion_mode = CharacterBody3D.MOTION_MODE_FLOATING
	safe_margin = 0.03
	max_slides = 4
	box = BoxShape3D.new()
	box_n = CollisionShape3D.new()
	box_n.shape = box
	add_child(box_n)
	position = pos
	rotation.y = y
	rays.collision_mask = 1
	rays.hit_back_faces = true
	home = Transform3D(Basis(Vector3.UP, y), pos)
	fit("swift", col)
	park()

## 换成某一款车
func fit(k: String, col: int) -> void:
	var same := k == key and col == color_i and view != null
	key = k
	m = RaceCars.LIST[k]
	spec = m
	bike = m.bike
	cd = RaceCars.cd(k)
	color_i = col
	broke = 0
	damage = 0.0
	box.size = Vector3(m.w - 0.04, m.roof - (0.42 if not bike else 0.50), m.len - 0.1)
	box_n.position.y = (0.40 if not bike else 0.48) + box.size.y * 0.5
	if DisplayServer.get_name() != "headless" and not same:
		if view:
			view.queue_free()
		view = RacerView.new()
		view.r = self
		view.quiet = show_only
		add_child(view)
		vis = view
		body_mi = view.body

func repaint(c: int) -> void:
	color_i = c

func dent(_side: float, _v: float) -> void:
	pass

## 没用到的赛车停在地图外面，不参加任何计算
func park() -> void:
	active = false
	visible = false
	collision_layer = 0
	collision_mask = 0
	ghost_t = 0.0
	if view:
		view.sleep()
	place(Vector3(-3000 - id * 20, -400, -3000), 0.0)

func wake() -> void:
	active = true
	visible = true
	_layers()

func _layers() -> void:
	var g := ghost_t > 0.0
	var a := 0 if g or not active else 4
	if collision_layer != a:
		collision_layer = a
		collision_mask = 0 if not active else (1 | Knock.LAYER if g else 1 | 4 | Knock.LAYER)

func place(p: Vector3, y: float) -> void:
	super(p, y)
	sn = 0.0
	wz = 0.0
	dr = 0.0
	bw = 0.0
	drift = 0.0
	fall_t = 0.0
	lean_a = 0.0
	gy0 = p.y
	gv = 0.0
	pitch = 0.0
	roll = 0.0
	air_t = 0.0
	slip = 0.0
	gear = 1
	shift_t = 0.0
	grounded = true
	if track:
		track.clear()

func save_state() -> Array:
	return [global_position, yaw, vel, steer, drift, pitch, roll, grounded, twist, sn, wz, dr, nitro, draft, gy0, gv, fall_t, ghost_t, lean_a, shift_t, float(gear), bw]

func load_state(s: Array) -> void:
	super(s)
	sn = s[9]; wz = s[10]; dr = s[11]; nitro = s[12]; draft = s[13]; gy0 = s[14]; gv = s[15]
	fall_t = s[16]; ghost_t = s[17]; lean_a = s[18]; shift_t = s[19]; gear = int(s[20]); bw = s[21]
	_layers()

func pack_own(h: StreamPeerBuffer) -> void:
	var s := save_state()
	for i in s.size():
		if s[i] is Vector3:
			h.put_float(s[i].x); h.put_float(s[i].y); h.put_float(s[i].z)
		else:
			h.put_float(float(s[i]))

static func unpack_own(b: StreamPeerBuffer) -> Array:
	var s := []
	for i in 22:
		if i == 0 or i == 2:
			s.append(Vector3(b.get_float(), b.get_float(), b.get_float()))
		elif i == 7:
			s.append(b.get_float() > 0.5)
		else:
			s.append(b.get_float())
	return s

func weight() -> float:
	return m.mass

func drive(f: InputFrame) -> void:
	boost_in = f.btn & InputFrame.SPRINT != 0
	locked = f.btn & InputFrame.LOCK != 0
	horn = f.btn & InputFrame.HORN != 0
	sim(f.my / 127.0, f.mx / 127.0, f.btn & InputFrame.JUMP != 0)

## 能打到多大的方向：低速灵活，高速正好够用到抓地极限
func smax_at(v: float, mu: float) -> float:
	return minf(0.56 if not bike else 0.62, atan(1.12 * mu * float(m.base) / maxf(v * v, 6.0)) + 0.010)

func surface_at(p: Vector3) -> float:
	var g := MapData.ground(p.x, p.z)
	if p.y < g - 1.2 or p.y > g + 1.2:                   # 通道里、架空层
		return 1.0
	match MapData.kind_at(p.x, p.z):
		MapData.GRASS: return m.grass
		MapData.COURT, MapData.HARD: return 0.97
		MapData.INDOOR: return 0.92
	return 1.0

func sim(thr: float, st: float, hand: bool, dt := TICK) -> void:
	last_hit = 0.0
	hit_rel = 0.0
	hit_kind = 0
	land_v = 0.0
	bump_cd = maxf(0.0, bump_cd - dt)
	ghost_t = maxf(0.0, ghost_t - dt)
	shift_t = maxf(0.0, shift_t - dt)
	_layers()
	if fall_t > 0.0:
		thr = 0.0
		st = 0.0
		hand = false
		boost_in = false
	if locked:
		thr = maxf(0.0, thr)
	throttle_in = thr
	hand_on = hand
	if Knock.inst and not locked:
		var was := Vector2(vel.x, vel.z).length()
		Knock.inst.sweep_car(self, dt)
		var lost := was - Vector2(vel.x, vel.z).length()          # 撞断小树、撞飞重东西才算撞了一下
		if lost > 3.0:
			last_hit = maxf(last_hit, lost)
			hit_kind = 1
			hit_at = global_position + forward() * float(m.len) * 0.5
			if bike and lost > float(m.tough):
				tumble()
	var f := forward()
	var right := Vector3(-f.z, 0, f.x)
	var vf := vel.dot(f)
	var vl := vel.dot(right)
	var v := absf(vf)
	var hv := Vector2(vf, vl).length()
	if Plants.inst and hv > 1.0:
		var sl := Plants.inst.drag_car(self, hv, dt) * (0.45 if float(m.gdrag) < 0.5 else 0.8)
		if sl > 0.0:
			vf -= vf / hv * sl
			vl -= vl / hv * sl
	var hb: float = float(m.base) * 0.5
	var p := global_position
	var s0 := surface_at(p + f * hb)
	var s1 := surface_at(p - f * hb)
	var surf := (s0 + s1) * 0.5
	off_road = 0.5 * ((1.0 if s0 == float(m.grass) else 0.0) + (1.0 if s1 == float(m.grass) else 0.0))
	var aero := 1.0 + float(m.down) * v * v / 3600.0
	var mu: float = float(m.lat) * surf * aero
	brake_on = false
	boost = false
	# ---------- 前后 ----------
	var a := 0.0
	var tire := 0.0                                        # 前后方向用掉的抓地
	_shift(v)
	if grounded and fall_t <= 0.0:
		if thr > 0.02:
			if vf < -0.5:
				tire = float(m.brake) * surf
				brake_on = true
			else:
				tire = minf(minf(float(m.a0), float(m.pw) / maxf(v, 1.0)) * thr * (0.35 if shift_t > 0.0 else 1.0), mu * 0.98)
				if hand and v > 3.0:                             # 后轮抱死，油门使不上劲
					tire *= HAND_GAS
			a += tire
		elif thr < -0.02:
			if vf > 0.6:
				tire = -float(m.brake) * surf * minf(1.12, aero) * -thr
				brake_on = true
			elif vf > -9.0:
				tire = 5.2 * thr
			a += tire
		elif v > 0.05:
			a -= signf(vf) * (0.9 + v * 0.022)
		if nos_on and boost_in and thr > 0.1 and vf > 2.0 and nitro > 0.0:
			boost = true
			nitro = maxf(0.0, nitro - dt / 2.7)
			a += float(m.nos) * clampf(1.45 * (1.0 - v / (float(m.top) * 1.13)) + 0.15, 0.0, 1.0)
		if hand and dr == 0.0 and v > 0.3:
			a -= signf(vf) * minf(float(m.brake) * HAND_BRAKE * surf, maxf(0.0, float(m.brake) * surf - absf(minf(0.0, a * signf(vf)))))
			brake_on = true
	if v > 0.3:
		a -= signf(vf) * (cd * v * v * (1.0 - 0.42 * draft) + 0.25)
		if grounded and off_road > 0.0:
			a -= signf(vf) * off_road * float(m.gdrag) * (0.9 + v * 0.075)
	draft = move_toward(draft, draft_in, 2.2 * dt)
	a_long = a
	# ---------- 转向 ----------
	var rate := lerpf(7.5, 3.9, clampf(v / 60.0, 0, 1)) * (1.0 if absf(st) > absf(sn) and st * sn >= 0.0 else 1.7)
	sn = move_toward(sn, st, rate * dt)
	steer = sn * smax_at(v, mu)
	slip = atan2(-vl, maxf(v, 0.5)) * (1.0 if vf >= 0.0 else -1.0) if dr == 0.0 else atan2(-vl, vf)      # 漂移时算整圈，横过 90 度也接着转
	var slid := false
	if fall_t > 0.0:
		_slide_down(dt, vf, vl, f, right)
		vf = vel.dot(f)
		vl = vel.dot(right)
	elif grounded:
		var ell := sqrt(maxf(0.25, 1.0 - pow(0.72 * tire / maxf(1.0, mu), 2)))
		var cap := mu * ell
		if dr == 0.0 and hand and absf(sn) > 0.12 and sn * st > 0.0 and vf > 6.0:
			dr = signf(sn)
			bw = 0.0
		if dr != 0.0:
			slid = true
			_drift(dt, thr, hand, vf, vl, a, mu, surf, f, right)
			var nf := forward()
			var nr := Vector3(-nf.z, 0, nf.x)
			vf = vel.dot(nf)
			vl = vel.dot(nr)
			f = nf
			right = nr
			a = 0.0
		else:
			var want := vf * tan(steer) / float(m.base)
			var lim := cap * 1.03 / maxf(4.0, v)
			want = clampf(want, -lim, lim)
			wz = lerpf(wz, want, 1.0 - exp(-float(m.resp) * (1.0 - 0.25 * clampf(v / 60.0, 0, 1)) * dt))
			var kill := clampf(vl * 13.0, -cap * 1.25, cap * 1.25) * dt
			vl -= kill if absf(kill) < absf(vl) else vl
	else:
		wz = move_toward(wz, 0.0, 1.2 * dt)
	vf = vf + a * dt if not (absf(vf) < absf(a * dt) and signf(a) != signf(vf) and absf(thr) < 0.02) else 0.0
	if locked:
		vf = 0.0
		vl = 0.0
		wz = 0.0
		dr = 0.0
	var world_v := f * vf + right * vl
	if fall_t <= 0.0 and not slid and dr == 0.0:
		yaw = wrapf(yaw - wz * dt, -PI, PI)
	drift = lerpf(drift, clampf(absf(vl) / 5.5, 0, 1), minf(1.0, 10.0 * dt))
	if nos_on and fall_t <= 0.0:
		var gain := 0.012 + 0.09 * draft
		if dr != 0.0:
			gain += 0.20 * float(m.nosg) * clampf(absf(slip) / 0.35, 0.0, 1.3) * clampf(v / 22.0, 0.3, 1.3)
		if not boost:
			nitro = minf(1.0, nitro + gain * dt)
	# 压车：摩托车按实际转弯的力倾斜
	if bike:
		var g_lat := wz * vf if dr == 0.0 else (wz - bw * dr) * Vector2(vf, vl).length() * cos(clampf(slip, -1.2, 1.2)) * 0.8
		lean_a = lerpf(lean_a, clampf(atan(g_lat / 9.8), -0.93, 0.93), 1.0 - exp(-9.0 * dt)) if grounded else lerpf(lean_a, 0.0, 1.0 - exp(-2.0 * dt))
	# ---------- 上下 ----------
	f = forward()
	var nr2 := Vector3(-f.z, 0, f.x)
	var space := get_world_3d().direct_space_state
	var ht: float = maxf(0.10, float(m.w) * 0.5 - 0.14) if not bike else 0.10
	var hs: Array[float] = []
	var n := 0
	var sum := 0.0
	for q: Vector2 in [Vector2(-1, 1), Vector2(1, 1), Vector2(-1, -1), Vector2(1, -1)]:
		var h := ground_y(space, p + nr2 * q.x * ht + f * q.y * hb)
		hs.append(h)
		if h > -50.0:
			sum += h
			n += 1
	var gy := sum / n if n > 0 else -99.0
	var was := grounded
	grounded = n > 1 and p.y - gy < 0.27
	if grounded:
		if not was:
			land_v = maxf(0.0, -vel.y)
			gv = 0.0
			gy0 = gy
		gv = lerpf(gv, clampf((gy - gy0) / dt, -absf(vf) * 0.22 - 0.5, absf(vf) * 0.22 + 0.5), 1.0 - exp(-20.0 * dt))
		gy0 = gy
		air_t = 0.0
		var pull := ((gy - p.y) * 190.0 - (vel.y - gv) * 21.0)
		vel.y += maxf(pull, -34.0) * dt
		if v > 0.8:
			world_v -= f * (9.8 * sin(pitch) * 0.6 * dt)
		if n == 4:
			pitch = lerpf(pitch, atan2((hs[0] + hs[1] - hs[2] - hs[3]) * 0.5, float(m.base)), minf(1.0, 14.0 * dt))
			roll = lerpf(roll, atan2((hs[0] + hs[2] - hs[1] - hs[3]) * 0.5, ht * 2.0), minf(1.0, 14.0 * dt)) if not bike else 0.0
		if p.y < gy - 0.12:                                 # 落得太重，不许沉进路面
			global_position.y = gy - 0.12
			vel.y = maxf(vel.y, gv)
	else:
		air_t += dt
		vel.y -= 17.0 * dt
		pitch = lerpf(pitch, clampf(atan2(vel.y, maxf(8.0, v)), -0.25, 0.25), 1.0 - exp(-1.6 * dt))
		if n > 0:
			gy0 = gy
	if bike and land_v > 12.0:
		tumble()
	yaw = wrapf(yaw + twist * dt, -PI, PI)
	twist = move_toward(twist * exp(-4.0 * dt), 0.0, 0.05 * dt)
	rotation = Vector3(0, yaw, 0)
	velocity = Vector3(world_v.x, vel.y, world_v.z)
	var before := velocity
	move_and_slide()
	_crash(before, dt)
	idle_t = 0.0

const HAND_BRAKE := 0.78               ## 直着拉手刹有脚刹的几成
const HAND_GAS := 0.12                 ## 拉着手刹时油门还剩几成

## 漂移。漂移角 beta 是车头比行进方向多转的角度：
## 拉着手刹往弯里打，beta 一直变大，越大越慢但不会停；松方向慢慢收，反打很快收。
## 行进方向按轮胎的侧向力往车头那边拐，角度越大拐得越急、也越掉速度。
## 松开手刹：行进方向去追车头，剩下的由车头回正，追上了就恢复抓地
func _drift(dt: float, thr: float, hand: bool, vf: float, vl: float, a: float, mu: float, surf: float, f: Vector3, right: Vector3) -> void:
	var into := clampf(sn * dr, -1.0, 1.0)
	var sp := Vector2(vf, vl).length()
	var beta := slip * dr
	var wide := clampf(sin(clampf(beta, 0.0, PI * 0.5)), 0.0, 1.0)
	# 松开手刹后：漂移车踩着油门、压着方向能一直横着走 hold 这么大的角度，其余车直接收回来
	var hold := float(m.keep) * maxf(0.0, into) * clampf(thr, 0.0, 1.0)
	# 行进方向每秒转多少
	var grip := 0.0
	var dg := lerpf(float(m.dgrip), 1.1, smoothstep(24.0, 42.0, sp))      # 越快越借不到这股劲：手刹是拐急弯用的，缓弯占不到便宜
	if hand:
		grip = mu * lerpf(1.0, dg, smoothstep(0.0, 0.26, beta)) * (0.70 + 0.30 * maxf(0.0, into) + 0.30 * minf(0.0, into)) + 2.2 * wide * maxf(0.0, thr)
	else:                                                   # 角度大才追得快；小角度、一直横着走的时候，不比正常抓地拐得急
		grip = mu * lerpf(0.90, dg if into > -0.25 else 1.0, smoothstep(0.10, 0.60, beta - hold)) * clampf(beta / 0.20, 0.0, 1.0)
	var path := minf(grip / maxf(4.0, sp), 2.8)
	# 漂移角变化
	var goal := 0.0
	if hand:
		var stiff := 1.0 + pow(maxf(0.0, beta) / 0.75, 2.0)
		if into > 0.0:
			goal = float(m.spin) * into * (1.0 + 0.9 * clampf(1.0 - beta / 0.35, 0.0, 1.0)) / stiff - 0.10 * (1.0 - into) * beta      # 刚拉起来那一下甩得快
		else:
			goal = -0.7 * beta + 3.4 * into
	else:
		goal = clampf((hold - beta) * 4.2, -3.0, 1.2) - (0.55 if hold < 0.05 else 0.0) + 2.2 * minf(0.0, into)
	bw = lerpf(bw, goal, 1.0 - exp(-(11.0 if hand else 9.0) * dt))
	wz = dr * (path + bw)
	yaw = wrapf(yaw - wz * dt, -PI, PI)
	var dirv := (f * vf + right * vl) / maxf(sp, 0.01)
	dirv = dirv.rotated(Vector3.UP, -dr * path * dt)
	var over := maxf(0.0, path * sp - mu * 0.90)            # 比正常抓地拐得急的部分，拿速度换
	var slow := float(m.scrub) * wide + over * lerpf(0.4, 1.6, smoothstep(12.0, 24.0, sp))
	if hand:
		slow = minf(float(m.brake) * surf * lerpf(HAND_BRAKE, 0.95, wide), maxf(0.0, float(m.brake) * surf + minf(0.0, a)))
		brake_on = true
	sp = maxf(0.0, sp + (a * cos(slip) - slow) * dt)
	vel = Vector3(dirv.x * sp, vel.y, dirv.z * sp)
	var nb := beta + bw * dt
	if sp < 3.0 or nb > 2.7 or not hand and nb < 0.07:
		dr = 0.0
	elif hand and nb < 0.0:                                  # 收过头了：方向压到另一边就接着往那边甩
		dr = signf(sn) if absf(sn) > 0.12 and sn * dr < 0.0 else 0.0
		bw = 0.0

## 摔倒：人车贴着地滑一段，停下来自己扶起
func tumble() -> void:
	if not bike or fall_t > 0.0 or ghost_t > 0.0 and ghost_t < 900.0:
		return
	fall_t = FALL
	falls += 1
	dr = 0.0
	boost = false

func _slide_down(dt: float, vf: float, vl: float, f: Vector3, right: Vector3) -> void:
	fall_t = maxf(0.0, fall_t - dt)
	var hv := (f * vf + right * vl).move_toward(Vector3.ZERO, (9.5 if grounded else 1.0) * dt)
	vel = Vector3(hv.x, vel.y, hv.z)
	wz = move_toward(wz, 0.0, 3.0 * dt)
	if fall_t <= 0.0:
		ghost_t = maxf(ghost_t, 1.6)
		vel.x *= 0.3
		vel.z *= 0.3
		twist = 0.0
		wz = 0.0
		sn = 0.0
		lean_a = 0.0

## 碰撞：墙挡掉法向速度，擦着走只损失一点；车和车按重量分动量
func _crash(before: Vector3, dt: float) -> void:
	var out := before
	var done := []
	var parked := []
	var f := forward()
	for i in get_slide_collision_count():
		var c := get_slide_collision(i)
		var nn := c.get_normal()
		if absf(nn.y) > 0.6:
			if nn.y > 0.0 and out.y < 0.0:
				out.y = 0.0
			continue
		nn.y = 0.0
		nn = nn.normalized()
		var o := c.get_collider() as Car
		if o != null:
			if o in done:
				continue
			done.append(o)
			out = _bump(o, nn, out, c.get_position())
			continue
		if Knock.inst and Knock.inst.park_of.has(c.get_collider_rid()):          # 停着的车：撞得动，按两车的重量分速度
			var pi: int = Knock.inst.park_of[c.get_collider_rid()]
			var hit := -out.dot(nn)
			if pi in parked or hit <= 0.0:
				continue
			parked.append(pi)
			var keep := Knock.inst.hit_parked(pi, self, c.get_position(), nn, out, dt)
			out += nn * (keep - out.dot(nn))
			if hit > 1.0:
				last_hit = maxf(last_hit, hit * 0.6)
				hit_info = c
				hit_kind = 2
				hit_rel = maxf(hit_rel, hit)
				hit_at = c.get_position()
			var pa := c.get_position() - global_position
			twist = clampf(twist + (pa.z * nn.x - pa.x * nn.z) * (hit + keep) * 0.05, -1.4, 1.4)
			if bike and hit > float(m.tough) + 1.0:
				tumble()
			continue
		var into := -out.dot(nn)
		if into <= 0.0:
			continue
		if into > 1.2 and Trees.inst:                             # 撞不断的树：晃一下、掉叶子
			Trees.inst.struck(c.get_position(), before, weight())
		out += nn * into
		if into < 0.8:
			continue
		if into > last_hit:
			last_hit = into
			hit_info = c
			hit_kind = 1
			hit_at = c.get_position()
		out -= Vector3(out.x, 0, out.z).limit_length(minf(5.0, into * 0.30))          # 蹭墙的摩擦
		if into > 2.0:
			out += nn * minf(into * 0.22, 3.6)
		var arm := c.get_position() - global_position
		twist = clampf(twist + (arm.z * nn.x - arm.x * nn.z) * into * 0.055, -1.5, 1.5)
		yaw = wrapf(yaw + clampf(nn.cross(Vector3.UP).dot(f) * into * 0.006, -0.04, 0.04), -PI, PI)
		dr = 0.0 if into > 5.0 else dr
		wz *= 0.6
		bw *= 0.4
		if bike and into > float(m.tough):
			tumble()
	vel = out

static func car_weight(o: Car) -> float:
	if o is Racer:
		return (o as Racer).weight()
	return {"bus": 5200.0, "van": 1500.0, "suv": 1500.0}.get(o.kind, 1100.0)

func _bump(o: Car, nn: Vector3, out: Vector3, at: Vector3) -> Vector3:
	var rel := (out - o.vel).dot(-nn)
	if rel <= 0.0:
		return out
	var ma := weight()
	var mb := car_weight(o)
	var mate := o is Racer
	var j := (1.10 if mate else 1.18) * rel / (1.0 / ma + 1.0 / mb)
	out += nn * minf(j / ma, rel * 1.05)
	var push := -nn * j / mb
	if mate:
		o.shove(push.limit_length(14.0))
	else:
		# 街上的车让到一边，不会一直顶在车头前面
		var r := Vector3(-forward().z, 0, forward().x)
		var side := signf((o.global_position - global_position).dot(r))
		if side == 0.0:
			side = 1.0 if o.id % 2 else -1.0
		o.shove((push + r * side * minf(6.5, rel * 0.35)).limit_length(17.0))
		o.twist = clampf(o.twist + side * rel * -0.05, -1.6, 1.6)
		o.stun = clampf(rel * 0.10, 0.7, 2.6)
		out -= r * side * minf(1.6, rel * 0.08)
	if rel > 1.0:
		last_hit = maxf(last_hit, rel * 0.6)
		hit_rel = rel
		hit_kind = 2
		hit_at = at
	if bike and rel > float(m.tough) + 1.0:
		tumble()
	return out

func shove(v: Vector3) -> void:
	vel += Vector3(v.x, 0, v.z)
	idle_t = 0.0
	if bike and v.length() > float(m.tough) * 0.9:
		tumble()

func _shift(v: float) -> void:
	var u := v / float(m.top)
	if gear < 6 and u > float(RaceCars.GEARS[gear]):
		gear += 1
		shift_t = 0.09 if bike else 0.13
	elif gear > 1 and u < float(RaceCars.GEARS[gear - 1]) - 0.045:
		gear -= 1

## 转速 0..1，给声音和仪表。别人的车没有档位状态，按车速算
func revs() -> float:
	var u := absf(speed()) / float(m.top)
	var g := gear
	if remote:
		g = 1
		while g < 6 and u > float(RaceCars.GEARS[g]):
			g += 1
	var lo: float = float(RaceCars.GEARS[g - 1]) * 0.62
	var hi: float = float(RaceCars.GEARS[g]) if g < 6 else 1.06
	var x := clampf((u - lo) / (hi - lo), 0.0, 1.0)
	return maxf(x, absf(throttle_in) * 0.55) if locked or absf(speed()) < 2.0 else lerpf(0.30, 1.0, x)

## 快照里的标志位，代替普通车的“车头撞坏了哪里”
func bits() -> int:
	return (1 if boost else 0) | (2 if ghost_t > 0.0 else 0) | (4 if fall_t > 0.0 else 0) | (8 if dr != 0.0 else 0) | (16 if throttle_in > 0.3 else 0)

func set_bits(b: int) -> void:
	boost = b & 1 != 0
	ghost_t = 0.3 if b & 2 else 0.0
	if b & 4 and fall_t <= 0.0:
		falls += 1
	fall_t = 0.3 if b & 4 else 0.0
	dr = 1.0 if b & 8 else 0.0
	throttle_in = 1.0 if b & 16 else 0.0
	_layers()

func update_visual(dt: float, frac: float, render_t: float, _inside: bool, lead_t := 0.0) -> void:
	if not active:
		return
	if remote and track != null:
		if track.sample(render_t):
			_apply_track(dt, lead_t)
			var f := forward()
			slip = atan2(-vel.dot(Vector3(-f.z, 0, f.x)), maxf(absf(vel.dot(f)), 0.5))
			if bike:
				lean_a = roll
	if view == null:
		return
	var x: Transform3D
	if remote:
		x = Transform3D(Basis(Vector3.UP, yaw), global_position)
	else:
		x = prev_x.interpolate_with(cur_x, frac)
		if offset.length_squared() > 1e-8 or absf(yaw_off) > 1e-5:
			x.origin += offset
			x.basis = x.basis.rotated(Vector3.UP, yaw_off)
			offset *= exp(-11.0 * dt)
			yaw_off *= exp(-11.0 * dt)
	view.global_transform = x
	view.show_state(dt)
