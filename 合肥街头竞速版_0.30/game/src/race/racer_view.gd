class_name RacerView
extends Node3D
## 赛车和摩托车的样子：车身、轮子、骑手、灯、烟、火花、声音。只管显示，不影响物理。

var r: Racer
var tilt: Node3D                       ## 绕地面接触线压车、俯仰
var body: MeshInstance3D
var fork: Node3D                       ## 摩托车会转的前半截
var fork_rest := Transform3D()
var fork_axis := Vector3.UP
var pivots: Array[Node3D] = []         ## 汽车：左前 右前 左后 右后；摩托：前 后
var spin := 0.0
var ava: Avatar
var pose: RiderPose
var driver_id := -99
var flash := 0.0
var squat := 0.0
var sway := 0.0
var steer_v := 0.0
var tag: Label3D
var fx: RaceFx
static var old_blink := false             ## 测试用：试玩1、2 冲线后一闪一闪的写法
static var no_tags := false                ## 隐藏界面时连车顶的名字也不要
var eng: AudioStreamPlayer3D
var eng2: AudioStreamPlayer3D
var skid: AudioStreamPlayer3D
var roll_s: AudioStreamPlayer3D
var nos_s: AudioStreamPlayer3D
var head_l: SpotLight3D
var rev := 0.0
var was_fall := false
var lay := 0.0
var lay_side := 1.0
var quiet := false                     ## 展示用，不出声
var shown_boost := false

func _ready() -> void:
	top_level = true
	tilt = Node3D.new()
	add_child(tilt)
	if r.bike:
		_build_bike()
	else:
		_build_car()
	repaint(r.color_i)
	if quiet:
		return
	fx = RaceFx.new()
	fx.v = self
	add_child(fx)
	eng = Sfx.loop3d("race_moto" if r.bike else "race_eng", self, -80.0, 7.0)
	eng2 = Sfx.loop3d("race_moto_hi" if r.bike else "race_eng_hi", self, -80.0, 7.0)
	skid = Sfx.loop3d("skid", self, -80.0, 7.0)
	roll_s = Sfx.loop3d("tire_roll", self, -80.0, 4.0)
	nos_s = Sfx.loop3d("race_nos", self, -80.0, 7.0)
	for p: AudioStreamPlayer3D in [eng, eng2, skid, roll_s, nos_s]:
		p.max_distance = 140.0
	head_l = SpotLight3D.new()
	head_l.position = Vector3(0, 0.72, -float(r.m.len) * 0.5)
	head_l.rotation.x = -0.10
	head_l.spot_range = 30.0
	head_l.spot_angle = 38.0
	head_l.light_energy = 5.0
	head_l.light_color = Color(1.0, 0.95, 0.85)
	head_l.visible = false
	head_l.distance_fade_enabled = true
	head_l.distance_fade_begin = 50.0
	tilt.add_child(head_l)

func _build_car() -> void:
	body = MeshInstance3D.new()
	body.mesh = CarModel.body_mesh(r.key)
	tilt.add_child(body)
	var w: Mesh = CarModel.wheel_file(r.m.wheel)
	for q: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
		var piv := Node3D.new()
		piv.position = Vector3(q.x * (float(r.m.w) * 0.5 - 0.135), r.m.r, q.y * float(r.m.base) * 0.5)
		var mi := MeshInstance3D.new()
		mi.mesh = w
		if q.x < 0.0:
			mi.rotation.y = PI
		piv.add_child(mi)
		add_child(piv)
		pivots.append(piv)

func _build_bike() -> void:
	var f := "moto_" + r.key
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/moto.gdshader")
	var mk := func(n: String) -> MeshInstance3D:
		var mi := MeshInstance3D.new()
		mi.mesh = CarModel.part(f, n)
		mi.material_override = mat
		return mi
	body = mk.call("body")
	tilt.add_child(body)
	var hb: float = float(r.m.base) * 0.5
	# 转向轴：从前轴到车头管，和 make_moto.py 里的前叉一致
	var top := Vector3(0, 0.875, -0.405) if r.key == "hawk" else Vector3(0, 0.965, -0.345)
	var axle := Vector3(0, 0.315, -0.710) if r.key == "hawk" else Vector3(0, 0.335, -0.730)
	fork_axis = (top - axle).normalized()
	fork_rest = Transform3D(Basis(), top)
	fork = Node3D.new()
	fork.transform = fork_rest
	tilt.add_child(fork)
	fork.add_child(mk.call("fork"))
	var wf: MeshInstance3D = mk.call("wheel_f")
	var piv := Node3D.new()
	piv.position = axle - top
	piv.add_child(wf)
	fork.add_child(piv)
	pivots.append(piv)
	piv = Node3D.new()
	piv.position = Vector3(0, r.m.r, hb)
	piv.add_child(mk.call("wheel_r"))
	tilt.add_child(piv)
	pivots.append(piv)

func repaint(c: int) -> void:
	var col: Color = RaceCars.PAINTS[c % RaceCars.PAINTS.size()]
	for mi: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		if ava == null or not ava.is_ancestor_of(mi):
			CarModel.paint(mi, col)

## 坐上车手：摩托车全身都看得见，汽车只看得到上半身
func seat(outfit: Array, who: int) -> void:
	if who == driver_id:
		return
	driver_id = who
	if ava:
		ava.queue_free()
		ava = null
		pose = null
	ava = Avatar.new()
	tilt.add_child(ava)
	ava.setup(outfit)
	if r.bike:
		ava.helmet(RaceCars.PAINTS[(r.color_i + 1) % 6], true)
		pose = RiderPose.new()
		pose.start(ava, r.key)
		pose.pose(0.0, Transform3D(), 0.0)
	else:
		var s: Array = r.m.seat
		ava.position = Vector3(s[0], s[1], float(s[2]) - 0.15)
		ava.scale = Vector3.ONE * 0.94
		ava.play("Driving", 1.0, 0.0)
		ava.anim.advance(0.2)
		pose = RiderPose.new()
		pose.start_car(ava)

## 摆上发车格：谁开、穿什么、头顶写不写名字
func dress(row: Race.Row, w: World) -> void:
	r.is_mine = row.pid == w.my_pid
	var o: int = Net.roster[row.pid].outfit if Net.roster.has(row.pid) else (row.c * 3 + 1 + row.name.length()) % Avatar.OUTFITS.size()
	seat(Avatar.OUTFITS[o], row.c * 100 + o)
	if r.is_mine:
		if tag:
			tag.queue_free()
			tag = null
	else:
		label(row.name, UiKit.TEXT if row.pid > 0 else Color(0.80, 0.86, 0.92))
	was_fall = false
	lay = 0.0

func label(t: String, c: Color) -> void:
	if tag == null:
		tag = Label3D.new()
		tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		tag.fixed_size = true
		tag.pixel_size = 0.0011
		tag.font_size = 30
		tag.outline_size = 10
		tag.no_depth_test = true
		tag.position.y = float(r.m.roof) + 0.55
		add_child(tag)
	tag.text = t
	tag.modulate = c

func sleep() -> void:
	for p: AudioStreamPlayer3D in [eng, eng2, skid, roll_s, nos_s]:
		if p and p.playing:
			p.stop()
	if fx:
		fx.stop()

func show_state(dt: float) -> void:
	var v := r.speed()
	var hb: float = float(r.m.base) * 0.5
	flash += dt
	# 轮子：抱死时不转，烧胎时转得更快
	var lock_w := r.hand_on and r.dr != 0.0
	spin = fposmod(spin - v * dt / float(r.m.r), TAU)
	steer_v = lerpf(steer_v, r.steer, 1.0 - exp(-14.0 * dt))
	if r.bike:
		_show_bike(dt, v)
	else:
		# 车身姿态：刹车点头、加速抬头、转弯外倾
		squat = lerpf(squat, clampf(r.a_long / 13.0, -1.0, 1.0) * 0.022, 1.0 - exp(-7.0 * dt))
		sway = lerpf(sway, clampf((r.wz * v) / 13.0, -1.0, 1.0) * 0.032, 1.0 - exp(-7.0 * dt))
		var hop := sin(flash * 47.0) * 0.0025 * clampf(absf(v) / 40.0, 0.0, 1.0)
		tilt.transform = Transform3D(Basis(Vector3.RIGHT, r.pitch + squat) * Basis(Vector3.BACK, r.roll + sway), Vector3(0, hop, 0))
		for i in 4:
			var q := pivots[i]
			var sx := -1.0 if i % 2 == 0 else 1.0
			var sz := -1.0 if i < 2 else 1.0
			q.position.y = float(r.m.r) - sin(r.pitch) * sz * hb - sin(r.roll) * -sx * (float(r.m.w) * 0.5 - 0.135)
			q.rotation.y = -steer_v if i < 2 else 0.0
			(q.get_child(0) as Node3D).rotation = Vector3((0.0 if lock_w and i > 1 else spin) * (1.0 if sx > 0.0 else -1.0), 0.0 if sx > 0.0 else PI, 0.0)
	if tag:                                                        # 名字离远了、贴太近都不写，免得叠成一团
		var tc := get_viewport().get_camera_3d()
		var td := tc.global_position.distance_to(global_position) if tc else 0.0
		tag.visible = td < 70.0 and td > 4.0 and not no_tags
		tag.modulate.a = clampf((70.0 - td) / 20.0, 0.0, 1.0)
		tag.outline_modulate.a = tag.modulate.a
	var night := 1.0 if r.active and head_l and head_l.visible else 0.45
	for mi: MeshInstance3D in ([body] as Array[MeshInstance3D]):
		mi.set_instance_shader_parameter("brake", 1.0 if r.brake_on else 0.0)
		mi.set_instance_shader_parameter("head", night)
	if fork:
		(fork.get_child(0) as MeshInstance3D).set_instance_shader_parameter("head", night)
	# 重置后不碰撞的那几秒：闪。冲线以后（ghost_t 是 999）一直是实车，不闪
	tilt.visible = (r.after or r.solid or r.ghost_t > 100.0) and not old_blink or not (r.ghost_t > 0.0 and r.fall_t <= 0.0 and r.active and fmod(flash, 0.24) < 0.07)
	if ava and not r.bike:
		var cam := get_viewport().get_camera_3d()
		ava.visible = cam != null and cam.global_position.distance_to(global_position) < 40.0
		if ava.visible:
			var far := cam.global_position.distance_to(global_position)
			ava.tick(dt, far)
			if far < 16.0:
				var s: Array = r.m.seat
				pose.wheel(Vector3(s[0], float(r.m.belt) - 0.01, float(s[2]) - 0.43), steer_v * 2.2)
	if not quiet:
		_sounds(dt, v)
		fx.tick(dt)

func _show_bike(dt: float, v: float) -> void:
	var down := r.fall_t > 0.0
	if down and not was_fall:
		lay_side = 1.0 if r.lean_a >= 0.0 else -1.0
		if ava:
			var vel := r.vel * 0.75 + Vector3(0, 2.2 + minf(3.0, r.vel.length() * 0.06), 0)
			ava.fly(vel, Vector3.UP.cross(Vector3(r.vel.x, 0, r.vel.z)) * -0.08)
	elif was_fall and not down and ava:
		ava.unfly()
		ava._snap.clear()
	was_fall = down
	lay = move_toward(lay, 1.0 if down else 0.0, dt * (4.0 if down else 2.6))
	var a := lerpf(r.lean_a, lay_side * 1.38, lay)
	var stand := 0.0
	if absf(v) < 0.6 and not down:
		stand = 0.05
	squat = lerpf(squat, clampf(r.a_long / 11.0, -1.0, 1.0) * (0.045 if r.a_long > 0.0 else 0.030), 1.0 - exp(-7.0 * dt))
	var b := Basis(Vector3.RIGHT, r.pitch + squat) * Basis(Vector3.BACK, -(a + stand))
	var lift := sin(absf(a)) * 0.05 + lay * 0.10
	tilt.transform = Transform3D(b, Vector3(0, lift, 0))
	fork.transform = Transform3D(Basis(fork_axis, -steer_v * (0.8 if absf(v) < 8.0 else 1.0)), fork_rest.origin)
	(pivots[0].get_child(0) as Node3D).rotation.x = spin
	(pivots[1].get_child(0) as Node3D).rotation.x = 0.0 if r.hand_on and r.dr != 0.0 else spin
	if ava == null:
		return
	if down:
		if ava.rag:
			var goal := r.global_position
			ava.tick_rag(dt, goal, [])
		return
	var cam := get_viewport().get_camera_3d()
	if cam and cam.global_position.distance_to(global_position) > 160.0:
		return
	var f := fork.transform * fork_rest.affine_inverse()
	pose.pose(r.lean_a, f, clampf(absf(v) / float(r.m.top) * 1.2 - 0.35, 0.0, 1.0) * (1.0 if r.throttle_in > 0.2 else 0.3))

func _sounds(dt: float, v: float) -> void:
	if Sfx.muted:
		return
	rev = lerpf(rev, r.revs(), 1.0 - exp(-(16.0 if r.shift_t > 0.0 else 9.0) * dt))
	var on := clampf(absf(r.throttle_in), 0.0, 1.0)
	var me := r.is_mine
	var up := 2.0 if me else 0.0
	for p: AudioStreamPlayer3D in [eng, eng2, skid, roll_s, nos_s]:
		if not p.playing:
			p.play()
	eng.pitch_scale = lerpf(0.55, 1.75, rev)
	eng2.pitch_scale = lerpf(0.50, 1.55, rev)
	eng.volume_db = -11.0 + 4.0 * on + up - 7.0 * rev
	eng2.volume_db = lerpf(-46.0, -9.0 + 4.0 * on + up, smoothstep(0.15, 0.75, rev))
	var sl := clampf(absf(r.slip) * 2.6 - 0.18, 0.0, 1.0) * clampf(absf(v) / 12.0, 0.0, 1.0)
	if r.brake_on and absf(v) > 9.0:
		sl = maxf(sl, 0.42)
	if r.off_road > 0.6 or not r.grounded:
		sl *= 0.2
	skid.volume_db = linear_to_db(maxf(0.0001, sl)) - 7.0
	skid.pitch_scale = 0.82 + 0.35 * clampf(absf(v) / 45.0, 0.0, 1.0)
	roll_s.volume_db = -34.0 + minf(24.0, absf(v) * 0.55) + (5.0 if r.off_road > 0.4 else 0.0)
	roll_s.pitch_scale = 0.7 + absf(v) * 0.014
	nos_s.volume_db = move_toward(nos_s.volume_db, -6.0 if r.boost else -60.0, dt * 160.0)
