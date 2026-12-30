class_name Player
extends CharacterBody3D
## 玩家角色。房主和本人跑同一份 sim()，别人看到的是插值结果。

const JOG := 3.6
const RUN := 6.3
const SNEAK := 1.5
const JUMP := 4.7
## 两种车：巡航、冲刺、起步加速、刹车、侧向加速度上限、连车带人的质量
const RIDES := {"bike": [5.6, 8.3, 2.4, 6.5, 4.6, 88.0], "scooter": [9.0, 12.5, 3.6, 7.5, 5.6, 142.0]}
const DOWN := 2.6                  ## 摔倒多久爬起来
const GETUP := 1.0                 ## 其中最后这一段在起身

var pid := 0
var slot := 0
var nick := ""
var outfit := 0
var money := 0

# 状态
var yaw := 0.0
var vel := Vector3.ZERO
var kick := Vector3.ZERO           ## 被车带到时的附加速度，自己衰减
var grounded := true
var jump_held := false
var crouching := false
var dancing := false
var carrying := false
var safe := true
var car := -1
var seat := -1
var hurt_t := 0.0
var act := 0                       ## Explore 里的动作；不为 0 时人固定在原处
var act_id := 0xFFFF
var act_arm := false               ## 松开过方向键才认“走开”
var act_from := Vector3.ZERO       ## 起身后站回哪里
var act_t := 0.0                   ## 房主：还剩多久自动结束，0 为不限
var meal := false                  ## 端着饭
var found := 0
var ride := -1                     ## 骑着的那辆车在 Knock 里的编号
var steer := 0.0
var down_t := 0.0                  ## 大于 0 时倒在地上
var hp := 100.0

# 房主：受伤
var heal_t := 0.0
var hit_cd := 0.0
var swing_t := -1.0
var swing_k := 0
var impact := 0.0                  ## 这一步落地或撞墙有多重
var impact_ride := false

# 房主侧
var queue: Array[InputFrame] = []
var last_seq := 0
var ack := 0
var starve := 0
var last_input_ms := 0
var last_ok := Vector3.ZERO         ## 最近一次安全站立的位置
var last_inp: InputFrame

# 显示
var vis: Node3D
var ava: Avatar
var prev_p := Vector3.ZERO
var cur_p := Vector3.ZERO
var offset := Vector3.ZERO
var vis_yaw := 0.0
var track := Track.new()
var remote := false
var shown_speed := 0.0
var bubble := ""
var bubble_t := 0.0
var last_step := 0
var throw_t := 0.0
var lean := Vector2.ZERO
var last_yaw := 0.0
var last_speed := 0.0
var ball: MeshInstance3D
var tray: MeshInstance3D
var hit_t := 0.0
var shape: CollisionShape3D
var nose: CollisionShape3D         ## 骑车时的前轮
var ride_vis: Node3D
var ride_shown := -1
var wheel_a := 0.0
var swing_v := 0.0                 ## 正在挥拳、推人的画面还剩多久
var swing_n := ""
var was_down := false
var seen_y := 0.0                  ## 上一帧画出来的高度，算竖直速度用
var pain := 0.0

func setup(id: int, sl: int, n: String, of: int, pos: Vector3, y: float) -> void:
	pid = id
	slot = sl
	nick = n
	outfit = of
	yaw = y
	vis_yaw = y
	collision_layer = 2
	collision_mask = 1 | 4 | Knock.LAYER | Npcs.RIDER_LAYER
	floor_snap_length = 0.28
	floor_max_angle = deg_to_rad(50)
	safe_margin = 0.02
	shape = CollisionShape3D.new()
	var c := CapsuleShape3D.new()
	c.radius = 0.28
	c.height = 1.7
	shape.shape = c
	shape.position.y = 0.85
	add_child(shape)
	nose = CollisionShape3D.new()
	var sp := SphereShape3D.new()
	sp.radius = 0.2
	nose.shape = sp
	nose.disabled = true
	add_child(nose)
	position = pos
	prev_p = pos
	cur_p = pos
	last_ok = pos
	if DisplayServer.get_name() != "headless":
		vis = Node3D.new()
		vis.top_level = true
		add_child(vis)
		dress(of)

func dress(of: int) -> void:
	outfit = of
	if vis == null:
		return
	if ava:
		ava.queue_free()
	ava = Avatar.new()
	vis.add_child(ava)
	ava.setup(Avatar.OUTFITS[of % Avatar.OUTFITS.size()])

func sim(inp: InputFrame, dt := Car.TICK) -> void:
	var d := inp.dir()
	if down_t > 0.0:
		_sim_down(dt)
		return
	if ride >= 0:
		_sim_ride(inp, dt)
		return
	if act != 0:
		var go := d.length_squared() > 0.1 or inp.btn & InputFrame.JUMP != 0
		if not go:
			act_arm = true
		if not go or not act_arm:
			vel = Vector3.ZERO
			grounded = true
			jump_held = inp.btn & InputFrame.JUMP != 0
			return
		finish()
		jump_held = true
	crouching = inp.btn & InputFrame.CROUCH != 0
	var top := SNEAK if crouching else (RUN if inp.btn & InputFrame.SPRINT and not hurt_t > 0.0 else JOG)
	if hurt_t > 0.0:
		hurt_t -= dt
		top *= 0.35
	if MapData.in_pool(global_position):
		top = 2.2 if inp.btn & InputFrame.SPRINT else 1.5
	if Plants.inst and grounded and Plants.inst.drag_man(global_position):      # 钻树篱：走得动，慢一半
		top *= 0.5
	# 起步、刹停、急转各用各的加速度：不会一帧就窜出去，也不拖泥带水
	var now := Vector3(vel.x, 0, vel.z)
	var want_v := d * top
	var a := 9.0 if not grounded else (13.0 if want_v.length() > now.length() else 17.0)
	if grounded and now.dot(want_v) < 0.0:
		a = 26.0
	if grounded and MapData.on_ice(global_position):                             # 冰面：起步慢、收不住、拐弯往外漂
		a = 3.4 if want_v.length() > 0.1 else 1.1
	var h := now.move_toward(want_v, a * dt)
	vel.x = h.x
	vel.z = h.z
	var jump := inp.btn & InputFrame.JUMP != 0
	if grounded and jump and not jump_held and hurt_t <= 0.0:
		vel.y = JUMP
		grounded = false
	var wet := MapData.in_pool(global_position)
	if wet and jump and not jump_held and is_on_wall():          # 贴着池边，撑上岸
		vel.y = 6.2
		grounded = false
	jump_held = jump
	if wet and vel.y < 1.6:                                       # 浮着：游的时候身子平，停下来踩水就沉一点，水浅就站着
		var to := MapData.POOL_Y - 0.22 - (1.02 if want_v.length() > 0.3 else 1.32)
		vel.y = move_toward(vel.y, clampf((to - global_position.y) * 4.0, -1.4, 1.2), 14.0 * dt)
	else:
		vel.y = maxf(vel.y - 13.5 * dt, -30.0)
	if Knock.inst and grounded:
		var lost := Knock.inst.sweep_man(global_position, vel, 72.0, 0.28, dt)
		if lost > 0.0:
			vel -= Vector3(vel.x, 0, vel.z).normalized() * lost
	velocity = vel + kick
	var fall_v := -vel.y if not grounded else 0.0
	move_and_slide()
	grounded = is_on_floor()
	_land(fall_v)
	vel.y = 0.0 if grounded else velocity.y
	# 顶着墙走时速度跟着掉，避免原地跑步
	var real := get_real_velocity()
	var want := Vector2(vel.x, vel.z)
	if is_on_wall() and want.length() > 0.5:
		var got := Vector2(real.x - kick.x, real.z - kick.z)
		if got.length() < want.length() * 0.5:
			want = want.move_toward(got, 40.0 * dt)
			vel.x = want.x
			vel.z = want.y
	kick = kick.move_toward(Vector3.ZERO, 13.0 * dt)
	if d.length_squared() > 0.01:
		yaw = rotate_toward(yaw, atan2(-d.x, -d.z), 11.0 * dt)
	if inp.btn & InputFrame.FACE:
		yaw = rotate_toward(yaw, inp.yaw / 65536.0 * TAU, 24.0 * dt)
	dancing = inp.btn & InputFrame.DANCE != 0 and d.length_squared() < 0.01 and grounded

## 从高处掉下来，摔重了要躺一会儿
func _land(v: float) -> void:
	if not grounded or v < 10.5 or MapData.in_pool(global_position):
		return
	impact = maxf(impact, v)
	if v > 12.5:
		down_t = DOWN

func _sim_down(dt: float) -> void:
	down_t = maxf(0.0, down_t - dt)
	var h := Vector3(vel.x, 0, vel.z).move_toward(Vector3.ZERO, (7.0 if grounded else 0.5) * dt)
	vel = Vector3(h.x, maxf(vel.y - 13.5 * dt, -30.0), h.z)
	velocity = vel + kick
	var fall_v := -vel.y if not grounded else 0.0
	move_and_slide()
	grounded = is_on_floor()
	if grounded and fall_v > 10.5:
		impact = maxf(impact, fall_v)
	vel = Vector3(velocity.x - kick.x, 0.0 if grounded else velocity.y, velocity.z - kick.z)
	kick = kick.move_toward(Vector3.ZERO, 13.0 * dt)
	crouching = false
	dancing = false
	jump_held = true

func fwd() -> Vector3:
	return Vector3(-sin(yaw), 0, -cos(yaw))

func ride_kind() -> String:
	return Knock.inst.name_of(ride) if ride >= 0 and Knock.inst else "bike"

func ride_speed() -> float:
	return vel.dot(fwd())

## 骑车：前后是油门和刹车，左右打把。车头朝向就是 yaw，转弯快慢受侧向加速度限制
func _sim_ride(inp: InputFrame, dt: float) -> void:
	var k: Array = RIDES[ride_kind()]
	var thr := inp.my / 127.0
	var v := ride_speed()
	hurt_t = maxf(0.0, hurt_t - dt)
	var top: float = k[1] if inp.btn & InputFrame.SPRINT else k[0]
	if grounded:
		if inp.btn & InputFrame.JUMP:
			v = move_toward(v, 0.0, float(k[3]) * 1.25 * dt)
		elif thr > 0.05:
			if v < 0.0:
				v = move_toward(v, 0.0, float(k[3]) * dt)
			elif v < top * thr:
				v = minf(top * thr, v + float(k[2]) * (1.0 - 0.55 * v / top) * dt)
			else:
				v = move_toward(v, top * thr, 1.2 * dt)
		elif thr < -0.05:
			v = move_toward(v, -1.3, (float(k[3]) if v > 0.1 else 2.0) * dt)      # 停住以后再按是用脚往后蹬
		else:
			v = move_toward(v, 0.0, 0.7 * dt)
		var n := get_floor_normal()
		if n.y > 0.5 and absf(v) > 0.6:
			v += n.dot(fwd()) * 9.8 * 0.45 * dt                                  # 上坡慢、下坡快
	v = clampf(v, -1.6, float(k[1]) * 1.25)
	steer = move_toward(steer, inp.mx / 127.0, (3.2 if inp.mx != 0 else 5.0) * dt)
	var rate := minf(absf(v) * 0.62, float(k[4]) / maxf(absf(v), 0.5))
	yaw = wrapf(yaw - steer * rate * signf(v) * dt, -PI, PI)
	var f := fwd()
	if Knock.inst and grounded and v > 1.0:
		v -= Knock.inst.sweep_man(global_position, f * v, k[5], 0.80, dt, 0.24)
	if Plants.inst and grounded and absf(v) > 1.5 and Plants.inst.drag_man(global_position):
		v = move_toward(v, 1.5 * signf(v), 6.0 * dt)
	nose.position = f * 0.62 + Vector3(0, 0.52, 0)
	vel = f * v + Vector3(0, maxf(vel.y - 13.5 * dt, -30.0), 0)
	var before := vel
	velocity = vel + kick
	move_and_slide()
	var fall_v := -before.y if not grounded else 0.0
	grounded = is_on_floor()
	_land(fall_v)
	var into := 0.0
	for i in get_slide_collision_count():
		var c := get_slide_collision(i)
		if absf(c.get_normal().y) < 0.6:
			into = maxf(into, -Vector3(before.x, 0, before.z).dot(c.get_normal()))
			if into > 2.0 and Trees.inst:
				Trees.inst.struck(c.get_position(), before, k[5])
	if into > 0.6:
		v *= clampf(1.0 - into / maxf(1.0, absf(v)), 0.0, 1.0)
		if into > 5.0:                                                          # 一头撞上去，连人带车翻倒
			impact = maxf(impact, into + 6.0)
			impact_ride = true
			down_t = DOWN
			v *= 0.3
	vel = f * v + Vector3(0, 0.0 if grounded else velocity.y, 0)
	kick = kick.move_toward(Vector3.ZERO, 13.0 * dt)
	jump_held = inp.btn & InputFrame.JUMP != 0
	crouching = false
	dancing = false

func set_ride(i: int) -> void:
	ride = i
	steer = 0.0
	nose.disabled = i < 0
	if i >= 0:
		act = 0
		crouching = false
		dancing = false

func save_state() -> Array:
	return [global_position, yaw, vel, kick, grounded, jump_held, hurt_t, act, act_arm, act_from, down_t, steer]

func load_state(s: Array) -> void:
	global_position = s[0]
	yaw = s[1]
	vel = s[2]
	kick = s[3]
	grounded = s[4]
	jump_held = s[5]
	hurt_t = s[6]
	act = s[7]
	act_arm = s[8]
	act_from = s[9]
	down_t = s[10]
	steer = s[11]

## 房主：开始一个动作，人挪到 at 并固定
func begin(k: int, id: int, at: Vector3, y: float, sec := 0.0) -> void:
	act_from = global_position
	act = k
	act_id = id
	act_t = sec
	act_arm = false
	dancing = false
	vel = Vector3.ZERO
	kick = Vector3.ZERO
	global_position = at
	yaw = y

func finish() -> void:
	if act == 0:
		return
	act = 0
	act_t = 0.0
	global_position = act_from
	grounded = true
	vel = Vector3.ZERO

func place(p: Vector3, y: float) -> void:
	act = 0
	global_position = p
	yaw = y
	vis_yaw = y
	vel = Vector3.ZERO
	kick = Vector3.ZERO
	prev_p = p
	cur_p = p
	offset = Vector3.ZERO
	track.clear()

func commit_tick() -> void:
	prev_p = cur_p
	cur_p = global_position

## 上下车时切换碰撞
func set_seat(c: int, s: int) -> void:
	car = c
	seat = s
	shape.disabled = c >= 0
	if c >= 0:
		vel = Vector3.ZERO
		kick = Vector3.ZERO
		dancing = false
		crouching = false

func eye() -> Vector3:
	return vis.global_position if vis else global_position

func say(t: String) -> void:
	bubble = t
	bubble_t = 3.0 + t.length() * 0.12

func update_visual(dt: float, frac: float, render_t: float, cam: Vector3, w: World) -> void:
	bubble_t = maxf(0.0, bubble_t - dt)
	hit_t = maxf(0.0, hit_t - dt)
	swing_v = maxf(0.0, swing_v - dt)
	pain = maxf(0.0, pain - dt)
	throw_t = maxf(0.0, throw_t - dt)
	_ride_node()
	if car >= 0:
		var c: Car = w.cars[car]
		global_position = c.global_position
		cur_p = global_position
		prev_p = cur_p
		track.clear()
		if c is Racer:
			if vis:
				vis.visible = false
			vis_yaw = c.yaw
			yaw = c.yaw
			return
		if vis:
			vis.global_transform = c.body_mi.global_transform * c.seat_xform(seat)
			vis.visible = not (pid == w.my_pid and w.cam.inside)
			ava.play("Driving" if seat == 0 else "Sit")
			ava.tick(dt, cam.distance_to(vis.global_position))
			ava.carry(carrying)
		vis_yaw = c.yaw
		yaw = c.yaw
		return
	var p: Vector3
	if remote:
		if not track.sample(render_t):
			return
		p = track.pos
		global_position = p
		yaw = track.yaw
		vis_yaw = yaw
		shown_speed = track.data[0]
		steer = track.data[1]
	else:
		p = prev_p.lerp(cur_p, frac) + offset
		offset *= exp(-12.0 * dt)
		vis_yaw = lerp_angle(vis_yaw, yaw, minf(1.0, dt * 18.0))
		shown_speed = Vector2(vel.x, vel.z).length()
	if vis == null:
		return
	vis.visible = true
	ava.vy = lerpf(ava.vy, clampf((p.y - seen_y) / maxf(dt, 0.001), -12.0, JUMP), 1.0 - exp(-40.0 * dt)) if remote else vel.y
	seen_y = p.y
	# 跑动时往弯里倾、加速前俯、刹车后仰
	var turn := angle_difference(last_yaw, vis_yaw) / maxf(dt, 0.001)
	var acc := (shown_speed - last_speed) / maxf(dt, 0.001)
	last_yaw = vis_yaw
	last_speed = shown_speed
	var k := clampf(shown_speed / Player.RUN, 0.0, 1.0)
	lean = lean.lerp(Vector2(clampf(-acc * 0.010, -0.12, 0.10), clampf(turn * 0.045, -0.20, 0.20) * k) if act == 0 and grounded else Vector2.ZERO, 1.0 - exp(-7.0 * dt))
	vis.global_transform = Transform3D(Basis(Vector3.UP, vis_yaw) * Basis(Vector3.RIGHT, lean.x) * Basis(Vector3.BACK, lean.y), p)
	if ride >= 0 and down_t <= 0.0:
		_show_ride(dt, p, w, cam)
		return
	var dist0 := cam.distance_to(p)
	if act == Explore.LIE:
		vis.global_transform = Transform3D(Basis(Vector3.UP, vis_yaw) * Basis(Vector3(0, 0, 1), Vector3(-1, 0, 0), Vector3(0, -1, 0)), p + Basis(Vector3.UP, vis_yaw) * Vector3(0.80, 0.14, 0))
	if act != 0 or down_t > 0.0 or swing_v > 0.0 or hit_t > 0.0:
		vis.global_transform.basis = Basis(Vector3.UP, vis_yaw) if act != Explore.LIE else vis.global_transform.basis
	if down_t > GETUP and (ava.rag or not was_down and dist0 < 45.0 and (vel.length() > 2.5 or remote and shown_speed > 2.0)):
		if ava.rag == null:
			var v := vel + kick if not remote else (track.ps[-1] - track.ps[maxi(0, track.ps.size() - 3)]) / maxf(0.02, track.ts[-1] - track.ts[maxi(0, track.ts.size() - 3)])
			v = v.limit_length(14.0)
			if not ava.fly(v, Vector3.UP.cross(Vector3(v.x, 0, v.z)) * -0.10):
				was_down = true
		if ava.rag:
			was_down = true
			ava.carry(false)
			ava.tick_rag(dt, p, w.npcs._cars_by(p))
			return
	if ava.rag:
		ava.unfly()
	if down_t > 0.0:
		if down_t > GETUP:
			ava.play("Fall", 1.35, 0.08)
		else:
			ava.play_back("Fall", 1.9)
		was_down = true
	elif was_down:
		was_down = false
		ava.play("Idle2", 1.0, 0.25)
	elif act != 0:
		_show_act(w)
	elif swing_v > 0.0:
		ava.play(swing_n, 1.35 if swing_n != "Push" else 1.6, 0.06)
	elif hit_t > 0.0:
		ava.play("Hit_Chest", 1.0, 0.08)
	elif dancing:
		ava.play("Dance")
	elif MapData.in_pool(p):
		if shown_speed > 0.35:
			ava.play("Swim", clampf(shown_speed / 1.5, 0.6, 1.5), 0.35)
		else:
			ava.play("Idle2" if grounded else "Swim_Idle", 1.0, 0.4)
	else:
		ava.locomotion(shown_speed, crouching, not grounded, dt)
	ava.carry(carrying)
	_hold(w)
	var dist := cam.distance_to(p)
	ava.tick(dt, dist)
	if act == Explore.RUN and ava.step_n != last_step:
		Sfx.at("step_rubber%d" % (randi() % 4), p, -13.0, randf_range(0.95, 1.05))
	elif act == 0 and ava.step_n != last_step and grounded and shown_speed > 0.6 and dist < 28.0:
		var sf := MapData.surface(p)
		var run_ := shown_speed > 2.2
		# 跑起来落脚更重更脆，走路轻；蹲着几乎没声
		Sfx.at("step_%s%d" % [sf, randi() % 4], p, (-15.0 + clampf(shown_speed - 2.2, 0.0, 4.2) * 1.7 if run_ else -20.0 + shown_speed * 1.6) - (9.0 if crouching else 0.0), randf_range(0.95, 1.06) * (1.04 if run_ else 0.97))
	last_step = ava.step_n

## 挥一下。kind 0 出拳 1 推
func swing(kind: int) -> void:
	swing_n = "Push" if kind == 1 else ("Jab" if swing_n == "Punch" else "Punch")
	swing_v = 0.55
	if ava:
		ava.cur = ""

func _ride_node() -> void:
	if ride == ride_shown or vis == null:
		return
	ride_shown = ride
	if ride_vis:
		ride_vis.queue_free()
		ride_vis = null
	if ride >= 0 and Knock.inst:
		ride_vis = Knock.inst.visual(ride)
		ride_vis.top_level = true
		add_child(ride_vis)

func _show_ride(dt: float, p: Vector3, w: World, cam: Vector3) -> void:
	var bike := ride_kind() == "bike"
	var k: Array = RIDES[ride_kind()]
	var v := shown_speed
	var rate := minf(v * 0.62, float(k[4]) / maxf(v, 0.5))
	var want := atan(v * rate * steer / 9.8) + (0.07 if v < 0.4 else 0.0)       # 往弯里倾；停着时稍微歪着、脚撑地
	lean.y = lerpf(lean.y, want, 1.0 - exp(-8.0 * dt))
	var f := Vector3(-sin(vis_yaw), 0, -cos(vis_yaw))
	var g0 := MapData.H(p.x - f.x * 0.6, p.z - f.z * 0.6)
	var g1 := MapData.H(p.x + f.x * 0.6, p.z + f.z * 0.6)
	lean.x = lerpf(lean.x, clampf(atan2(g1 - g0, 1.2), -0.35, 0.35) if grounded and absf(MapData.H(p.x, p.z) - p.y) < 0.4 else 0.0, 1.0 - exp(-10.0 * dt))
	var b := Basis(Vector3.UP, vis_yaw) * Basis(Vector3.RIGHT, lean.x) * Basis(Vector3.BACK, -lean.y)
	if ride_vis:
		ride_vis.global_transform = Transform3D(b * Basis(Vector3.UP, PI), p)
		if bike:
			wheel_a += v * dt / 0.33
			for i in [1, 2]:
				(ride_vis.get_child(i) as Node3D).rotation.x = wheel_a
	vis.global_transform = Transform3D(b, p) if bike else Transform3D(b, p) * Avatar.SADDLE
	if bike:
		var pedal := remote or last_inp == null or last_inp.my > 0
		ava.play("Cycle", clampf(v / 4.6, 0.0, 1.9) if pedal and v > 0.3 else 0.0, 0.25)
	else:
		ava.play("Ride", 1.0, 0.25)
	ava.carry(carrying)
	_hold(w)
	ava.tick(dt, cam.distance_to(p))

func _show_act(w: World) -> void:
	match act:
		Explore.SIT: ava.play("SitTable" if act_id < w.fun.pts.size() and w.fun.pts[act_id].table else "Sit", 1.0, 0.35)
		Explore.LIE: ava.play("Idle", 0.6, 0.3)
		Explore.EAT: ava.play("SitTalk", 0.8, 0.35)
		Explore.DRINK: ava.play("Drink", 1.0, 0.3)
		Explore.WASH: ava.play("Work", 1.0, 0.3)
		Explore.RUN: ava.locomotion(3.1, false, false, 0.0)
		Explore.PLAY: ava.play("Interact", 1.5, 0.15)
		Explore.SHOOT: ava.play("Interact" if throw_t > 0.0 else "Idle2", 1.6, 0.12)

## 端着的饭盘、手里的球
func _hold(w: World) -> void:
	var want := act == Explore.SHOOT and throw_t <= 0.0
	if want and ball == null:
		ball = Explore.ball_mesh()
		vis.add_child(ball)
	if ball:
		ball.visible = want
		ball.position = Vector3(0.0, 1.12, -0.36)
	if meal and tray == null:
		var k := MeshKit.new()
		k.box("flat", Vector3(-0.19, 0, -0.13), Vector3(0.19, 0.02, 0.13), Color(0.70, 0.71, 0.72), Vector2(0.3, 0.6), "nsewtb")
		k.tube("flat", Vector3(-0.09, 0.02, 0), Vector3(-0.09, 0.07, 0), 0.055, 0.07, 14, Color(0.90, 0.89, 0.85), Vector2(0.4, 0), true)
		k.box("flat", Vector3(0.0, 0.02, -0.10), Vector3(0.16, 0.05, 0.0), Color(0.55, 0.20, 0.07), Vector2(0.7, 0))
		k.box("flat", Vector3(0.0, 0.02, 0.01), Vector3(0.16, 0.045, 0.10), Color(0.22, 0.42, 0.10), Vector2(0.7, 0))
		tray = MeshInstance3D.new()
		tray.mesh = k.single({"flat": WorldMats.get_mat("flat")})
		vis.add_child(tray)
	if tray:
		tray.visible = meal or act == Explore.EAT
		tray.position = Vector3(0, 0.77, -0.52) if act == Explore.EAT else Vector3(0, 1.02, -0.34)
