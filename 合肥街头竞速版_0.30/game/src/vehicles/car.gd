class_name Car
extends CharacterBody3D
## 街机手感的四轮车。房主和正在驾驶的客户端跑同一份 sim()，其余客户端只做插值显示。

const TICK := 1.0 / 60.0
var id := 0
var kind := "sedan"
var color_i := 0
var plate := "plate0"
var spec: Dictionary
var ai := false                          ## 交通车，不能上
var seats: Array[int] = [0, 0, 0, 0]      ## 每个座位上的玩家 peer id，0 为空
var home: Transform3D

# 物理状态
var yaw := 0.0
var vel := Vector3.ZERO                  ## 世界速度，y 单独处理
var steer := 0.0
var spin := 0.0
var drift := 0.0
var grounded := true
var throttle_in := 0.0
var twist := 0.0                          ## 撞歪以后车身还在转的角速度
var brake_on := false
var lights := false
var horn := false
var damage := 0.0
var broke := 0                           ## 车头：1 左灯碎 2 右灯碎 4 左边瘪 8 右边瘪 16 中间瘪
var broke_shown := 0
var bump_cd := 0.0
var last_hit := 0.0                      ## 本步撞击力度，供音效和司机反应
var hit_info: KinematicCollision3D
var idle_t := 0.0
var stun := 0.0                          ## 交通车被赛车撞了，先刹住这么久

# 显示
var vis: Node3D
var body_mi: MeshInstance3D
var wheels: Array[Node3D] = []
var glow := Vector2(-1, -1)
var head_l: SpotLight3D
var prev_x: Transform3D
var cur_x: Transform3D
var offset := Vector3.ZERO
var yaw_off := 0.0
var lean := Vector2.ZERO
var lean_v := Vector2.ZERO
var last_fwd := 0.0
var track: Track
var remote := false                      ## 由快照驱动
var led := false                         ## 客户端：离我近，显示它“现在”的位置
var lead := 0.0                          ## 外推程度 0..1
var pitch := 0.0
var roll := 0.0
var snd_engine: AudioStreamPlayer3D
var snd_tire: AudioStreamPlayer3D
var snd_skid: AudioStreamPlayer3D
var snd_horn: AudioStreamPlayer3D
var snd_radio: AudioStreamPlayer3D
var rays := PhysicsRayQueryParameters3D.new()

func setup(i: int, k: String, pos: Vector3, y: float, col: int, pl: String, is_ai := false) -> void:
	id = i
	kind = k
	color_i = col
	plate = pl
	ai = is_ai
	spec = CarModel.KINDS[k]
	yaw = y
	motion_mode = CharacterBody3D.MOTION_MODE_FLOATING
	collision_layer = 4
	collision_mask = 1 | 4 | Knock.LAYER
	safe_margin = 0.03
	max_slides = 4
	var cs := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = Vector3(spec.w - 0.04, spec.roof - 0.42, spec.len - 0.1)
	cs.shape = b
	cs.position.y = 0.40 + b.size.y * 0.5
	add_child(cs)
	position = pos
	rotation.y = y
	rays.collision_mask = 1
	rays.hit_back_faces = true
	home = Transform3D(Basis(Vector3.UP, y), pos)
	prev_x = transform
	cur_x = transform
	if DisplayServer.get_name() != "headless":
		_build_visual()

func _build_visual() -> void:
	vis = Node3D.new()
	vis.top_level = true
	add_child(vis)
	body_mi = MeshInstance3D.new()
	body_mi.mesh = CarModel.body_mesh(kind)
	vis.add_child(body_mi)
	repaint(color_i)
	var r: float = spec.r
	for q: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
		var piv := Node3D.new()
		piv.position = Vector3(q.x * (spec.w * 0.5 - 0.135), r, q.y * spec.base * 0.5)
		var w := MeshInstance3D.new()
		w.mesh = CarModel.wheel_mesh(kind)
		if q.x < 0.0:
			w.rotation.y = PI
		piv.add_child(w)
		body_mi.get_parent().add_child(piv)
		wheels.append(piv)
	for e: float in [-1.0, 1.0]:
		var p := MeshInstance3D.new()
		var k := MeshKit.new()
		var uv: Rect2 = SignAtlas.UV[plate]
		k.face("sign", Vector3(-0.24, -0.06, 0), Vector3(0.48, 0, 0), Vector3(0, 0.12, 0), Vector2(uv.position.x, uv.end.y), Vector2(uv.end.x, uv.position.y))
		p.mesh = k.single({"sign": WorldMats.get_mat("sign")})
		p.position = Vector3(0, spec.plate[0 if e < 0 else 1], e * (spec.len * 0.5 + 0.045))
		p.rotation.y = PI if e < 0 else 0.0
		p.visibility_range_end = 40.0
		body_mi.add_child(p)
	if kind == "taxi":
		var lamp := CarModel.taxi_lamp()
		lamp.position = Vector3(0, spec.roof - 0.015, 0.12)
		body_mi.add_child(lamp)
	head_l = SpotLight3D.new()
	head_l.position = Vector3(0, 0.75, -spec.len * 0.5 - 0.1)
	head_l.rotation.x = -0.10
	head_l.spot_range = 26.0
	head_l.spot_angle = 38.0
	head_l.light_energy = 5.0
	head_l.light_color = Color(1.0, 0.95, 0.85)
	head_l.visible = false
	head_l.distance_fade_enabled = true
	head_l.distance_fade_begin = 50.0
	body_mi.add_child(head_l)
	snd_engine = Sfx.loop3d("engine", vis, -80.0, 5.0)
	snd_tire = Sfx.loop3d("tire_roll", vis, -80.0, 4.0)
	snd_skid = Sfx.loop3d("skid", vis, -80.0, 6.0)
	snd_horn = Sfx.loop3d("horn", vis, 2.0, 9.0)
	if not ai:
		snd_radio = Sfx.loop3d("radio", vis, -80.0, 3.0)

## 车头撞到人：side -1 左 1 右。不影响开，只是看得出来
func dent(side: float, v: float) -> void:
	if kind == "bus":
		return
	broke |= 16 if absf(side) < 0.4 else (4 if side < 0.0 else 8)
	if v > 11.0 and absf(side) > 0.4:
		broke |= 1 if side < 0.0 else 2

func _show_dent() -> void:
	broke_shown = broke
	var x := 0.0
	if broke & 12 == 4: x = -0.55
	elif broke & 12 == 8: x = 0.55
	body_mi.set_instance_shader_parameter("dent", Vector4(x, float(spec.len) * -0.5, 0.0 if broke & 28 == 0 else (0.075 if broke & 12 != 12 else 0.05), float(broke & 3)))

func repaint(c: int) -> void:
	broke = 0
	color_i = c
	if body_mi == null:
		return
	CarModel.paint(body_mi, MapData.PAINTS[c % MapData.PAINTS.size()])

func forward() -> Vector3:
	return Vector3(-sin(yaw), 0, -cos(yaw))

func speed() -> float:
	return vel.dot(forward())

func seat_of(pid: int) -> int:
	return seats.find(pid)

func occupied() -> bool:
	return seats[0] != 0 or seats[1] != 0 or seats[2] != 0 or seats[3] != 0

func ground_y(space: PhysicsDirectSpaceState3D, p: Vector3) -> float:
	rays.from = Vector3(p.x, p.y + 0.9, p.z)
	rays.to = Vector3(p.x, p.y - 1.6, p.z)
	var h := space.intersect_ray(rays)
	return h.position.y if h else -99.0

## 一个物理步。thr -1..1（负为刹车/倒车），st -1..1（右为正）
func sim(thr: float, st: float, hand: bool, dt := TICK) -> void:
	last_hit = 0.0
	bump_cd = maxf(0.0, bump_cd - dt)
	if Knock.inst:
		Knock.inst.sweep_car(self, dt)
	if Plants.inst:
		var hv := Vector3(vel.x, 0, vel.z)
		var sl := Plants.inst.drag_car(self, hv.length(), dt)
		if sl > 0.0:
			vel -= hv.normalized() * sl
	var f := forward()
	var right := Vector3(-f.z, 0, f.x)
	var vf := vel.dot(f)
	var vl := vel.dot(right)
	var heavy: bool = kind in ["suv", "van", "bus"]
	var top := 27.0 if not heavy else 24.5
	var acc := (8.2 if not heavy else (6.6 if kind != "bus" else 3.6)) * (1.0 - 0.45 * minf(1.0, damage))
	throttle_in = thr
	brake_on = false
	if grounded:
		if thr > 0.02:
			if vf < -0.5:
				vf = move_toward(vf, 0.0, 15.0 * dt)
				brake_on = true
			elif vf < top:
				vf += acc * thr * (1.0 - pow(clampf(vf / top, 0, 1), 2.2) * 0.86) * dt
		elif thr < -0.02:
			if vf > 0.6:
				vf = move_toward(vf, 0.0, (17.0 if not heavy else 13.5) * -thr * dt)
				brake_on = true
			elif vf > -7.5:
				vf += acc * 0.62 * thr * dt
		else:
			vf = move_toward(vf, 0.0, (1.1 + absf(vf) * 0.07) * dt)
		if vf > top:
			vf = move_toward(vf, top, 2.5 * dt)
		if hand:
			vf = move_toward(vf, 0.0, 6.5 * dt)
			brake_on = true
	# 转向：低速灵活，高速收窄；回正快一些
	var smax := lerpf(0.60, 0.115, pow(clampf(absf(vf) / 25.0, 0, 1), 0.62))
	var target := st * smax
	var rate := 2.6 if absf(target) > absf(steer) and signf(target) == signf(steer) or absf(steer) < 0.02 else 4.6
	steer = move_toward(steer, target, rate * dt)
	if grounded:
		var yr := vf * tan(steer) / float(spec.base)
		var grip := 11.5 if not hand else 15.0
		yr = clampf(yr, -grip / maxf(2.0, absf(vf)), grip / maxf(2.0, absf(vf)))
		if hand and absf(vf) > 6.0:
			yr *= 1.38
		yaw -= yr * dt
		# 侧滑：速度方向慢慢跟上车头
		var hold := (7.5 if not heavy else 6.2) * (1.0 - 0.3 * clampf(absf(vf) / 27.0, 0, 1))
		if hand:
			hold = 1.5
		elif drift > 0.25:
			hold *= 0.55
		vl *= exp(-hold * dt)
	drift = lerpf(drift, clampf(absf(vl) / 5.0, 0, 1), minf(1.0, 10.0 * dt))
	f = forward()
	# 车头转了而速度方向没变，这一步自然产生侧向速度
	var old_f := Vector3(-right.z, 0, right.x) * -1.0
	var world_v := old_f * vf + right * vl
	var nr := Vector3(-f.z, 0, f.x)
	vf = world_v.dot(f)
	vl = world_v.dot(nr)
	# 悬挂：四个轮位取地面高度
	var space := get_world_3d().direct_space_state
	var hb: float = spec.base * 0.5
	var ht: float = spec.w * 0.5 - 0.14
	var p := global_position
	var hs: Array[float] = []
	for q: Vector2 in [Vector2(-1, 1), Vector2(1, 1), Vector2(-1, -1), Vector2(1, -1)]:
		hs.append(ground_y(space, p + nr * q.x * ht + f * q.y * hb))
	var n := 0
	var sum := 0.0
	for h in hs:
		if h > -50.0:
			sum += h
			n += 1
	var gy := sum / n if n > 0 else -99.0
	grounded = n > 0 and p.y - gy < 0.22
	if grounded:
		var climb := vf * tan(pitch)                                    # 顺坡走时阻尼只管相对坡面的上下
		vel.y += ((gy - p.y) * 190.0 - (vel.y - climb) * 19.0) * dt
		if absf(vf) > 0.8 and not brake_on:
			vf -= 9.8 * sin(pitch) * 0.55 * dt                         # 上坡费劲，下坡溜得快
		if n == 4:
			pitch = lerpf(pitch, atan2((hs[0] + hs[1] - hs[2] - hs[3]) * 0.5, spec.base), minf(1.0, 14.0 * dt))
			roll = lerpf(roll, atan2((hs[0] + hs[2] - hs[1] - hs[3]) * 0.5, ht * 2.0), minf(1.0, 14.0 * dt))
	else:
		vel.y -= 14.0 * dt
	var vy := vel.y
	velocity = f * vf + nr * vl + Vector3(0, vy, 0)
	yaw += twist * dt
	twist = move_toward(twist * exp(-3.0 * dt), 0.0, 0.05 * dt)
	rotation = Vector3(0, yaw, 0)
	var before := velocity
	var kickv := Vector3.ZERO
	move_and_slide()
	var parked := {}
	for i in get_slide_collision_count():
		var c := get_slide_collision(i)
		if Knock.inst and Knock.inst.park_of.has(c.get_collider_rid()):      # 停着的车：撞得动，按两车的重量分速度
			var pi: int = Knock.inst.park_of[c.get_collider_rid()]
			var pn := Vector3(c.get_normal().x, 0, c.get_normal().z)
			if parked.has(pi) or pn.length() < 0.5:
				continue
			parked[pi] = true
			pn = pn.normalized()
			var hit := -before.dot(pn)
			if hit <= 0.0:
				continue
			if hit > 1.0:
				last_hit = maxf(last_hit, hit * 0.6)                  # 对面让得开，没有撞墙那么重
				hit_info = c
			var keep := Knock.inst.hit_parked(pi, self, c.get_position(), pn, before, dt)
			velocity += pn * (keep - velocity.dot(pn))
			var pa := c.get_position() - global_position
			twist = clampf(twist + (pa.z * pn.x - pa.x * pn.z) * (hit + keep) * 0.05, -1.4, 1.4)
			continue
		var nn := c.get_normal()
		if absf(nn.y) > 0.6:
			continue
		var into := -before.dot(nn)
		if into > 1.0:
			last_hit = maxf(last_hit, into)
			hit_info = c
			var o := c.get_collider() as Car
			if o != null:
				o.shove(-nn * into * 0.55)
			elif Trees.inst and into > 1.2:
				Trees.inst.struck(c.get_position(), before, Knock.MASS.get(kind, 1350.0))
			if o == null and into > 2.0:                                               # 树、墙、石墩：弹开一点，撞偏了车身会转，不是一下钉死
				kickv += nn * minf(into * 0.24, 4.0)
				velocity -= nn * minf(0.0, velocity.dot(nn))              # 正面顶住时引擎不会把速度清掉，车会一直顶着，看着像被焊住
				var arm := c.get_position() - global_position
				twist = clampf(twist + (arm.z * nn.x - arm.x * nn.z) * into * 0.085, -2.2, 2.2)
			# 擦碰时车头会被带偏
			var side := nn.cross(Vector3.UP).dot(f)
			yaw += clampf(side * into * 0.006, -0.05, 0.05)
	if last_hit > 0.0:
		var out := velocity
		if last_hit > 4.0:
			out *= 0.82
			damage = minf(1.0, damage + (last_hit - 4.0) * 0.006)
		out += kickv
		vel = Vector3(out.x, vy, out.z)
	else:
		vel = Vector3(velocity.x, velocity.y, velocity.z)
	idle_t = 0.0 if absf(vf) > 0.05 or absf(vl) > 0.05 or absf(gy - p.y) > 0.01 or absf(thr) > 0.01 else idle_t + dt

func shove(v: Vector3) -> void:
	vel += Vector3(v.x, 0, v.z)
	idle_t = 0.0

func place(p: Vector3, y: float) -> void:
	global_position = p
	yaw = y
	rotation = Vector3(0, y, 0)
	vel = Vector3.ZERO
	twist = 0.0
	steer = 0.0
	idle_t = 0.0
	prev_x = global_transform
	cur_x = global_transform

func commit_tick() -> void:
	prev_x = cur_x
	cur_x = global_transform

func save_state() -> Array:
	return [global_position, yaw, vel, steer, drift, pitch, roll, grounded, twist]

func load_state(s: Array) -> void:
	global_position = s[0]
	yaw = s[1]
	vel = s[2]
	steer = s[3]
	drift = s[4]
	pitch = s[5]
	roll = s[6]
	grounded = s[7]
	twist = s[8]
	rotation = Vector3(0, yaw, 0)

func seat_xform(i: int) -> Transform3D:
	var s: Vector3 = CarModel.SEATS[i]
	return Transform3D(Basis().scaled(Vector3.ONE * 0.88), s + Vector3(0, float(spec.belt) - 0.93 + 0.11, -0.14 if i == 0 else -0.09))      # 坐姿的背比原点靠后，往前挪免得穿出靠背

## 下车时找一个不会卡住的位置
func exit_spot(seat: int) -> Vector3:
	var f := forward()
	var r := Vector3(-f.z, 0, f.x)
	var s: Vector3 = CarModel.SEATS[seat]
	var sg := signf(s.x)
	var space := get_world_3d().direct_space_state
	var q := PhysicsShapeQueryParameters3D.new()
	var c := CapsuleShape3D.new()
	c.radius = 0.28
	c.height = 1.6
	q.shape = c
	q.collision_mask = 1 | 4
	for d: Vector2 in [Vector2(sg, -s.z), Vector2(-sg, -s.z), Vector2(sg * 0.9, -s.z - 1.8), Vector2(-sg * 0.9, -s.z - 1.8), Vector2(0, -spec.len * 0.5 - 0.9), Vector2(0, spec.len * 0.5 + 0.9)]:
		var off: Vector3 = r * d.x * (spec.w * 0.5 + 0.62) if absf(d.y) < spec.len * 0.5 else Vector3.ZERO
		var p: Vector3 = global_position + off + f * d.y
		var gy := ground_y(space, p)
		if gy < -50.0:
			continue
		p.y = gy + 0.06
		q.transform = Transform3D(Basis(), p + Vector3(0, 0.86, 0))
		if space.intersect_shape(q, 1).is_empty():
			return p
	return global_position + Vector3(0, spec.roof + 0.1, 0)

# ---------- 显示 ----------
func update_visual(dt: float, frac: float, render_t: float, local_inside: bool, lead_t := 0.0) -> void:
	if vis == null:
		if remote and track != null and track.sample(render_t):
			_apply_track(dt, lead_t)
		return
	var x: Transform3D
	var vf := speed()
	if remote and track != null:
		if track.sample(render_t):
			_apply_track(dt, lead_t)
		x = Transform3D(Basis(Vector3.UP, yaw), global_position)
	else:
		x = prev_x.interpolate_with(cur_x, frac)
		if offset.length_squared() > 1e-8 or absf(yaw_off) > 1e-5:
			x.origin += offset
			x.basis = x.basis.rotated(Vector3.UP, yaw_off)
			offset *= exp(-11.0 * dt)
			yaw_off *= exp(-11.0 * dt)
	vis.global_transform = x
	vf = speed()
	# 车身俯仰侧倾：弹簧跟随加速度
	var a := clampf((vf - last_fwd) / maxf(dt, 0.001), -16, 16)
	last_fwd = vf
	var want := Vector2(a * 0.0026, vf * vf * tan(steer) / float(spec.base) * 0.0042).clamp(Vector2(-0.055, -0.06), Vector2(0.045, 0.06))
	lean_v += ((want - lean) * 130.0 - lean_v * 13.0) * minf(dt, 0.033)
	lean += lean_v * minf(dt, 0.033)
	body_mi.rotation = Vector3(pitch + lean.x, 0, -roll + lean.y)
	spin = fposmod(spin + vf * dt / float(spec.r), TAU)
	for i in 4:
		wheels[i].rotation = Vector3(0, -steer if i < 2 else 0.0, 0)
		(wheels[i].get_child(0) as Node3D).rotation.x = -spin
	var g := Vector2(1.0 if lights else 0.12, 1.0 if brake_on else (0.3 if lights else 0.0))
	if g != glow:
		glow = g
		body_mi.set_instance_shader_parameter("head", g.x)
		body_mi.set_instance_shader_parameter("brake", g.y)
	head_l.visible = lights and broke & 3 != 3
	if broke != broke_shown:
		_show_dent()
	if Sfx.muted:
		return
	var run := occupied() or ai
	_vol(snd_engine, run, -15.0 + minf(9.0, absf(vf) * 0.35) + absf(throttle_in) * 3.0 - (4.0 if ai else 0.0))
	var gear := fmod(absf(vf), 9.0) / 9.0 if absf(vf) > 9.0 else absf(vf) / 9.0
	snd_engine.pitch_scale = lerpf(snd_engine.pitch_scale, 0.75 + gear * 0.85 + absf(vf) * 0.012 + absf(throttle_in) * 0.12, minf(1.0, dt * 7.0))
	_vol(snd_tire, absf(vf) > 1.5, -26.0 + minf(16.0, absf(vf) * 0.8))
	_vol(snd_skid, drift > 0.42 and grounded, -16.0 + drift * 10.0)
	_vol(snd_horn, horn, 0.0)
	if snd_radio:
		_vol(snd_radio, occupied() and Settings.radio, -9.0 if local_inside else -20.0)

func _vol(p: AudioStreamPlayer3D, on: bool, db: float) -> void:
	if on:
		p.volume_db = db
		if not p.playing:
			p.play(randf() * 0.5)
	elif p.playing:
		p.volume_db -= 2.5
		if p.volume_db < -45.0:
			p.stop()

## lead_t 大于 0 表示本人正在附近开车：把这辆车推到“现在”，否则会撞上它 0.1 秒前的位置
func _apply_track(dt: float, lead_t: float) -> void:
	var p := track.pos
	var y := track.yaw
	var d: Array = track.data
	steer = d[0]
	drift = clampf(absf(float(d[2])) / 5.0, 0, 1)
	pitch = d[3]
	roll = d[4]
	lead = move_toward(lead, 1.0 if led and lead_t > 0.0 else 0.0, dt * 2.5)
	if lead > 0.0 and lead_t > 0.0:
		var l: Array = track.ds[-1]
		var ly: float = track.ys[-1]
		var f := Vector3(-sin(ly), 0, -cos(ly))
		track.ahead(lead_t, f * float(l[1]) + Vector3(-f.z, 0, f.x) * float(l[2]))
		p = p.lerp(track.pos, lead)
		y = lerp_angle(y, track.yaw, lead)
	if lead > 0.0:
		# 每份快照都会带来一点修正，低通一下免得抖
		var k := 1.0 - exp(-16.0 * dt)
		var g := global_position + vel * dt
		if g.distance_squared_to(p) < 9.0:
			p = g.lerp(p, k)
			y = lerp_angle(yaw, y, k)
	global_position = p
	yaw = y
	rotation = Vector3(0, y, 0)
	vel = forward() * float(d[1]) + Vector3(-forward().z, 0, forward().x) * float(d[2])
