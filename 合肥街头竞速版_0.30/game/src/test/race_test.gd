class_name RaceTest
extends Node
## 竞速版的自动测试。直接跑真正的裁判和物理，配合 --fixed-fps 60 比实时快。
## --racetest=drive            每款车：极速、0-100、100-0、弯道、撞墙、路缘
## --racetest=ai --track= --level= --kind= --n= --laps= --traffic= --people=   电脑车手跑完一场
## --racetest=wall            最高速乱撞
## --racetest=hills           每条赛道单车按线跑，看坡和通道口
## --racetest=rules            检查点、抢跑、倒着过……

var main: Main
var w: World
var race: Race
var fails := 0
var passes := 0
var a := {}

func _ready() -> void:
	a = Settings.args
	Net.game = a.get("game", "race")
	_go.call_deferred()

func out(s: String) -> void:
	print("[%s] %s" % [a.racetest, s])

func ok(c: bool, what: String) -> void:
	if c:
		passes += 1
		out("PASS " + what)
	else:
		fails += 1
		out("FAIL " + what)

func quit() -> void:
	out("DONE 通过 %d 失败 %d" % [passes, fails])
	get_tree().quit(1 if fails else 0)

func ticks(n: int) -> void:
	for i in n:
		await get_tree().physics_frame

## 单车测试不用等一帧：Racer.drive 当场就算完。隔一阵让引擎喘口气
var _bn := 0
func brk() -> void:
	_bn += 1
	if _bn % 400 == 0:
		await get_tree().physics_frame

func _go() -> void:
	await get_tree().process_frame
	seed(int(a.get("seed", "7")))
	if a.racetest == "look":
		await t_look()
		quit()
		return
	if a.racetest == "net":
		await t_net()
		quit()
		return
	Net.solo()
	w = main.world
	race = w.race
	race.rs.seed = int(a.get("seed", "7"))
	race.picks[1] = [a.get("me", "swift"), 0, true]
	var r := race.rules
	r.track = a.get("track", "ring")
	r.traffic = int(a.get("traffic", "2"))
	r.people = a.get("people", "1") == "1"
	r.level = int(a.get("level", "1"))
	r.nos = a.get("nos", "1") != "0"
	r.laps = int(a.get("laps", "0"))
	r.ai = int(a.get("n", "3"))
	race.on_event(["rules", r, race.picks])
	await call("t_" + String(a.racetest))
	quit()

# ---------------- 开窗口截图 ----------------
## --racetest=look --out=前缀 --plan="步骤;步骤"。步骤：menu 主菜单  solo/trial/free/host 进赛前页  rule=键:值  pick=车:颜色
##   go 开始  t=秒 等到发车后几秒  wait=秒  shot=名字  cam=号  map 开关大地图  esc 暂停  set 设置页  back 看后面  done 等结束
##   at=米 等我的车跑到这么远  end 立刻判结束
func shot(n: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_jpg("%s_%s.jpg" % [a.out, n], 0.92)
	out("截图 " + n)

func t_look() -> void:
	for st in String(a.plan).split(";", false):
		var kv := st.split("=", true, 1)
		var v := kv[1] if kv.size() > 1 else ""
		match kv[0]:
			"menu":
				main.show_menu("")
				await ticks(50)
			"solo", "trial", "free", "host":
				if kv[0] == "host":
					main.play_host()
				else:
					main.play("race" if kv[0] == "solo" else kv[0])
				w = main.world
				race = w.race
				race.auto_drive = not a.has("still")
				await ticks(40)
			"rule":
				var q := v.split(":")
				var d: Variant = q[1]
				if race.rules[q[0]] is int:
					d = int(q[1])
				elif race.rules[q[0]] is bool:
					d = q[1] == "1"
				Net.act("race", ["rule", {q[0]: d}])
				await ticks(8)
			"drivers":
				var lobby: RaceLobby = main.hud.lobby
				for k in 4:
					lobby.steps[2][0].pressed.emit()
				for k in 5:
					if k > 0:
						lobby.steps[2][1].pressed.emit()
					await ticks(3)
					ok(lobby.steps[2][2].text == RaceAI.NAMES[k] and race.rules.level == k, "难度 " + RaceAI.NAMES[k])
				ok(lobby.steps.size() == 8 and not race.rules.has("pack"), "赛前无风格开关")
			"pick":
				var q := v.split(":")
				main.hud.lobby.kind = q[0]
				main.hud.lobby.color = int(q[1])
				main.hud.lobby._send()
				main.hud.lobby.sync()
				await ticks(20)
			"go":
				race.host_start()
			"t":
				while race.state != Race.DONE and w.clock < race.go_t + float(v):
					await ticks(1)
			"at":
				while race.state != Race.DONE and race.my_row().prog < float(v):
					await ticks(1)
			"wait":
				await get_tree().create_timer(float(v), true, false, true).timeout
			"shot":
				await shot(v)
			"corner":                                            # 第几个急弯:车速，放到弯前 40 米
				var q := v.split(":")
				var b: Array = _bends(8)[int(q[0]) - 1]
				var ln: RaceTrack.Line = b[1].line
				var at := ln.ix(int(b[2]) - 16)
				_put(race.racers[0], ln.p[at], ln.yaw_at(at))
				race.racers[0].vel = race.racers[0].forward() * float(q[1]) / 3.6
				w.cam.snap = true
				out("弯%s 方向 %s" % [q[0], "右" if b[3] > 0.0 else "左"])
			"press", "rel":                                      # 真的发键盘事件：press=fwd,jump,right
				for act in v.split(","):
					for e in InputMap.action_get_events(act):
						if e is InputEventKey:
							var e2: InputEventKey = e.duplicate()
							e2.pressed = kv[0] == "press"
							Input.parse_input_event(e2)
							break
			"say":
				var c := race.racers[0]
				var d := _dirs(c)
				out("%s 车速%.0f 侧滑%.0f° 撞%.1f" % [v, c.vel.length() * 3.6, rad_to_deg(angle_difference(d[1], d[0])), c.last_hit])
			"cam":
				w.cam.mode = int(v)
				w.cam.snap = true
				await ticks(20)
			"map":
				main.hud.big.visible = not main.hud.big.visible
				await ticks(3)
			"esc":
				main.hud.toggle_pause()
				await get_tree().create_timer(0.3, true, false, true).timeout
			"set":
				main.hud._settings()
				await get_tree().create_timer(0.3, true, false, true).timeout
			"done":
				while race.state != Race.DONE:
					await ticks(1)
				await ticks(20)
			"ram":                                                        # 放到 x,z 朝 yaw（度），踩住油门 n 秒，看卡住提示
				var q := v.split(",")
				race.auto_drive = false
				_put(race.racer(race.my_row()), Vector3(float(q[0]), MapData.H(float(q[0]), float(q[1])), float(q[1])), deg_to_rad(float(q[2])))
				Input.action_press("fwd")
				await get_tree().create_timer(float(q[3])).timeout
				await shot("ram")
				Input.action_release("fwd")
				race.auto_drive = true
			"click":                                                      # 用真的鼠标事件点写着这几个字的按钮
				var hit: Button = null
				for b: Node in get_tree().root.find_children("*", "Button", true, false):
					if (b as Button).is_visible_in_tree() and (b as Button).text == v:
						hit = b
				if hit == null:
					ok(false, "点到按钮 " + v)
					continue
				var at := hit.get_global_transform_with_canvas() * (hit.size * 0.5)
				at = get_tree().root.get_final_transform() * at
				main.auto = v != "返回主菜单"                                 # 测试时平常不弹主菜单；点返回这一下走玩家的那条路
				for down in [true, false]:
					var e := InputEventMouseButton.new()
					e.button_index = MOUSE_BUTTON_LEFT
					e.pressed = down
					e.position = at
					e.global_position = at
					Input.parse_input_event(e)
					await get_tree().create_timer(0.1, true, false, true).timeout
				await get_tree().create_timer(1.0, true, false, true).timeout
				out("点了 " + v)
				main.auto = true
				if main.world and is_instance_valid(main.world):
					w = main.world
					race = w.race
					race.auto_drive = true
			"rec":                                                # 名字：从现在起逐帧记镜头，直到 recend；存成表格
				_rec_on(v)
			"recend":
				_rec_off()
			"rate":                                               # 换个帧率上限
				Engine.max_fps = int(v)
			"vs":                                                 # 显示方式 1 垂直同步 3 不排队；后面跟 :抖动修正
				DisplayServer.window_set_vsync_mode(int(v.get_slice(":", 0)) as DisplayServer.VSyncMode)
				if v.contains(":"):
					Engine.physics_jitter_fix = float(v.get_slice(":", 1))
				_mark = v
			"uneven":                                             # 每帧随机多卡 0..n 毫秒，装作帧间隔不匀
				_uneven = float(v)
			"near":                                               # 大家都放到终点前这么远
				while race.state != Race.RUN:
					await ticks(1)
				_near_end(float(v))
				w.cam.snap = true
			"fin":                                                # 等我冲线，再等几秒
				while race.pilot == null:
					await ticks(1)
				await get_tree().create_timer(maxf(0.02, float(v)), true, false, true).timeout
			"ghost":                                              # 影子选哪条：off mine any 或车型
				var ga := RaceGhost.pick(race.mode)
				ga.on = v != "off"
				if v != "off":
					ga.who = v
				race.ghost.load_pick()
				out("影子 %s %s" % [race.ghost.kind, race.ghost.pick_why])
			"gcam":                                               # 镜头盯着影子：远近,方位,高
				_gcam = Vector3(float(v.get_slice(",", 0)), deg_to_rad(float(v.get_slice(",", 1))), float(v.get_slice(",", 2))) if v != "" else Vector3.ZERO
				w.cam.free = v != ""
				w.cam.snap = true
				await ticks(12)
			"lag":                                                # 影子比我早或晚几秒（只为截图时叠在一起或离开）
				_glag = float(v)
				await ticks(30)
			"flick":                                              # 名字,帧数,谁（ghost 影子 / me 我的车 / 0..3 第几辆）：连着抓帧，量那块画面的亮度跳不跳
				var q := v.split(",")
				await _flick(q[0], int(q[1]), q[2])
			"warm":                                               # 摆车时预先算车速表要多久
				for t: RaceTrack in RaceTrack.all():
					t.line.prof.clear()
				var most := 0.0
				var all := RaceAI.warm_list(race)
				for e in all:
					var t1 := Time.get_ticks_usec()
					RaceAI.new().warm(race, e[0], e[1])
					most = maxf(most, (Time.get_ticks_usec() - t1) / 1000.0)
				out("预算车速表 %s 分 %d 次，最久一次 %.1f 毫秒，还剩 %d 次没算" % [race.track.id, all.size(), most, race._warm.size()])
			"blink":                                              # 装回以前冲线后一闪一闪的写法，只为量“改前”的数字
				RacerView.old_blink = v == "1"
			"gsay":
				out("%s 影子浓度 %.2f 离我 %.1f 米 时间差 %.2f 位置 (%.0f,%.0f)" % [v, race.ghost.seen, race.ghost.pos.distance_to(race.racer(race.my_row()).global_position), race.ghost.gap, race.ghost.pos.x, race.ghost.pos.z])
			"turn":                                               # 等镜头绕到相对车尾多少度
				var d0 := deg_to_rad(float(v))
				while absf(angle_difference(w.cam.orb.ang, d0)) > 0.03:
					await get_tree().process_frame
			"music":
				if main.hud is RaceHud:
					main.hud.open_music()
				else:
					main.menu._open_music()
				await ticks(20)
			"credits":
				main.menu._open_credits()
				await ticks(20)
			"tune":
				Radio.tune(int(v))
				await get_tree().create_timer(0.8, true, false, true).timeout
			"mouse":                                              # 相对移动：选台轮盘用
				var q := v.split(",")
				var e := InputEventMouseMotion.new()
				e.relative = Vector2(float(q[0]), float(q[1]))
				e.screen_relative = e.relative
				Input.parse_input_event(e)
				await ticks(4)
			"to":                                                 # 把我的车放到 赛道:第几点:车速，自动驾驶接着开
				var q := v.split(":")
				var tr := RaceTrack.by_id(q[0])
				var ln: RaceTrack.Line = tr.line
				var at := int(q[1])
				if q[1] == "low":                                     # 有顶的地方前面 40 米
					while not tr.low_at(at):
						at += 1
					at = ln.ix(at - 14)
				_put(race.racers[0], ln.p[at], ln.yaw_at(at))
				race.racers[0].vel = race.racers[0].forward() * float(q[2]) / 3.6
				if race.pilot:
					race.pilot.place()
				w.cam.snap = true
				await ticks(20)
			"mix":                                                # 秒:名字。录下音乐、音效、总输出，算有效值和峰值
				var q := v.split(":")
				await _mix(float(q[0]), q[1])
			"end":
				race.end_t = w.clock
				await ticks(30)
			_:
				out("不认识的步骤 " + st)

# ---------------- 车辆数据 ----------------
func _put(c: Racer, p: Vector3, y: float) -> void:
	p.y = race._floor(p) + 0.02
	c.place(p, y)
	c.wake()
	c.nitro = 0.0
	c.nos_on = false

func _in(thr: float, st: float, hand := false, nos := false) -> InputFrame:
	var f := InputFrame.new()
	f.mx = roundi(st * 127.0)
	f.my = roundi(thr * 127.0)
	f.btn = (InputFrame.JUMP if hand else 0) | (InputFrame.SPRINT if nos else 0)
	return f

## 沿赛道推荐线全油门开，记录速度。返回 [最高, 0-100, 0-200, 100-0 距离]
func t_drive() -> void:
	w.traffic.set_level(0)
	w.npcs.set_off(true)
	var c := race.racers[0]
	var only: String = a.get("kind", "")
	# 黄山路最长的直道：从西往东
	var s0 := Vector3(-290, 2, -289)
	for k: String in RaceCars.ORDER:
		if only != "" and k != only:
			continue
		c.fit(k, 0)
		var m: Dictionary = RaceCars.LIST[k]
		# 直线：把车放在平地公式里太理想，这里真的在路上跑，方向由简单的对线控制
		var tr := RaceTrack.by_id("jinzhai")
		var res := await _straight(c, tr, false)
		var nos := await _straight(c, tr, true)
		var cor := await _corner(c)
		out("%s 极速设定 %.0f km/h | 路上实测最高 %.0f km/h（带氮气 %.0f）| 0-100 %.2f 秒 | 0-200 %s | 100-0 %.1f 米 | 200-0 %s | 半径 %s 米弯 %s km/h" % [m.name, float(m.top) * 3.6, res.top * 3.6, nos.top * 3.6, res.t100, "%.2f 秒" % res.t200 if res.t200 > 0.0 else "没到", res.b100, "%.0f 米" % res.b200 if res.b200 > 0.0 else "没测", cor[0], cor[1]])

func _straight(c: Racer, tr: RaceTrack, nos: bool) -> Dictionary:
	# 直道上最长的一段：曲率小
	var l := tr.line
	var bi := 0
	var bn := 0
	var i := 0
	while i < l.n:
		var j := i
		while j < i + l.n and absf(l.k[l.ix(j)]) < 0.004:
			j += 1
		if j - i > bn:
			bn = j - i
			bi = i
		i = maxi(j, i + 1)
	_put(c, l.p[l.ix(bi)], l.yaw_at(bi + 2))
	c.nos_on = nos
	await brk()
	var o := {"top": 0.0, "t100": -1.0, "t200": -1.0, "b100": 0.0, "b200": -1.0}
	var h := bi
	var t := 0.0
	while t < 40.0:
		if nos:
			c.nitro = 1.0
		h = l.project(c.global_position, h, 2, 4)[0]
		if h >= bi + bn - 6:
			break
		_steer(c, l, h, 1.0, nos)
		await brk()
		t += Car.TICK
		var v := c.speed()
		o.top = maxf(o.top, v)
		if o.t100 < 0.0 and v >= 27.78:
			o.t100 = t
		if o.t200 < 0.0 and v >= 55.56:
			o.t200 = t
	if nos:
		return o
	for v0: float in [27.78, 55.56]:
		_put(c, l.p[l.ix(bi + 10)], l.yaw_at(bi + 12))
		c.vel = c.forward() * v0
		h = bi + 10
		var from := c.global_position
		var n := 0
		while c.speed() > 0.3 and n < 1200:
			h = l.project(c.global_position, h, 2, 4)[0]
			_steer(c, l, h, -1.0, false)
			await brk()
			n += 1
		o["b100" if v0 < 30.0 else "b200"] = from.distance_to(c.global_position)
	return o

func _steer(c: Racer, l: RaceTrack.Line, h: int, thr: float, nos: bool) -> void:
	var g := l.p[l.ix(h + 3 + int(c.speed() * 0.12))]
	var ang := Vector2(c.forward().x, c.forward().z).angle_to(Vector2(g.x - c.global_position.x, g.z - c.global_position.z))
	c.drive(_in(thr, clampf(ang * 6.0, -1, 1), false, nos))

## 在一块 600 米见方的平板上打满方向转圈，找出半径 12/25/50 米的弯实际能开多快
func _corner(c: Racer) -> Array:
	if not has_node("flat"):
		var b := StaticBody3D.new()
		b.name = "flat"
		var sh := CollisionShape3D.new()
		var bx := BoxShape3D.new()
		bx.size = Vector3(900, 2, 900)
		sh.shape = bx
		b.add_child(sh)
		b.collision_layer = 1
		add_child(b)
		b.global_position = Vector3(4000, 59, 4000)
		await ticks(2)
	var res := []
	for r: float in [12.0, 25.0, 50.0]:
		var lo := 5.0
		var hi := 45.0
		for it in 6:
			var v := (lo + hi) * 0.5
			c.place(Vector3(4000, 60.02, 4000), 0.0)
			c.vel = c.forward() * v
			var a0 := 0.0
			var d := 0.0
			for n in 100:
				c.drive(_in(clampf((v - c.speed()) * 0.8, -1, 1), 1.0))
				await brk()
				if n >= 50:
					a0 += absf(c.wz) * Car.TICK
					d += c.vel.length() * Car.TICK
			if d / maxf(0.001, a0) <= r:
				lo = v
			else:
				hi = v
		res.append("%.0f" % (lo * 3.6))
	return ["12/25/50", "/".join(res)]

## 乱撞：从赛道上随便一点，朝墙、花坛、路缘以极速冲出去。不许穿墙、沉到地下、飞太高，撞完要能倒出来
func t_wall() -> void:
	w.traffic.set_level(0)
	w.npcs.set_off(true)
	var rs := RandomNumberGenerator.new()
	rs.seed = int(a.get("seed", "7"))
	var space := w.get_world_3d().direct_space_state
	var tot := {}
	for k: String in RaceCars.ORDER:
		tot[k] = {"n": 0, "through": 0, "sunk": 0, "high": 0.0, "stuck": 0, "out": 0, "hitmax": 0.0, "air": 0.0}
	var cs := race.racers
	var bad := 0
	for rep in int(a.get("reps", "36")):
		var ks := []
		for i in cs.size():
			var k: String = RaceCars.ORDER[(rep + i * 2 + i / 3) % 6]
			ks.append(k)
			cs[i].fit(k, i)
			var tr: RaceTrack = RaceTrack.all()[rs.randi() % RaceTrack.all().size()]
			var li := rs.randi() % tr.line.n
			_put(cs[i], tr.line.p[li], tr.line.yaw_at(li) + rs.randf_range(-1.6, 1.6))
			cs[i].vel = cs[i].forward() * float(cs[i].m.top) * rs.randf_range(0.6, 1.05)
		var was := []
		var from := []
		for c in cs:
			was.append(c.global_position)
			from.append([c.global_position, c.yaw, c.vel.length()])
		var flag := [false, false, false, false]
		for n in 150:
			for c in cs:
				c.drive(_in(1.0, rs.randf_range(-1, 1) if n % 20 == 0 else c.sn))
			await brk()
			for i in cs.size():
				var c := cs[i]
				var t: Dictionary = tot[ks[i]]
				var p := c.global_position
				var up := Vector3(0, 0.75, 0)
				if p.distance_to(was[i]) > 0.02 and not flag[i]:
					var q := PhysicsRayQueryParameters3D.create(was[i] + up, p + up, 1)
					q.hit_from_inside = false
					var h := space.intersect_ray(q)
					if not h.is_empty() and absf(h.normal.y) < 0.6:
						t.through += 1
						flag[i] = true
						bad += 1
						out("穿墙 %s 从 %s 朝 %.2f 速度 %.0f 在 %s → %s 碰到 %s" % [ks[i], from[i][0], from[i][1], from[i][2] * 3.6, was[i], p, h.collider.name])
				if c.air_t <= 0.0 and p.y < c.gy0 - 0.3:
					t.sunk += 1
				t.high = maxf(t.high, p.y - maxf(MapData.H(p.x, p.z), c.gy0))
				t.air = maxf(t.air, c.air_t)
				t.hitmax = maxf(t.hitmax, c.last_hit)
				was[i] = p
		# 倒车脱困
		var at := []
		for c in cs:
			at.append(c.global_position)
			c.fall_t = 0.0
		var far := [0.0, 0.0, 0.0, 0.0]
		for n in 200:
			for i in cs.size():
				cs[i].drive(_in(-1.0 if n < 100 else 1.0, 0.8 if n < 100 else -0.8))
			await brk()
			for i in cs.size():
				far[i] = maxf(far[i], cs[i].global_position.distance_to(at[i]))
		for i in cs.size():
			var t: Dictionary = tot[ks[i]]
			t.n += 1
			if not MapData.in_bounds(cs[i].global_position):
				t.out += 1
			elif far[i] < 1.5:
				t.stuck += 1
				out("倒不出来 %s 在 %s 朝 %.2f 从 %s 冲来，挪了 %.1f 米" % [ks[i], at[i], cs[i].yaw, from[i][0], far[i]])
	for k: String in tot:
		var t: Dictionary = tot[k]
		out("%s 冲 %d 次：穿墙 %d，沉地 %d，出界 %d，倒不出来 %d，最高离地 %.2f 米，最长腾空 %.2f 秒，最重一撞 %.0f km/h" % [RaceCars.LIST[k].name, t.n, t.through, t.sunk, t.out, t.stuck, t.high, t.air, t.hitmax * 3.6])
	ok(bad == 0, "最高速乱撞没有穿墙")

## 沿每条赛道的推荐线不减速冲过坡和通道口：看腾空和落地
func t_hills() -> void:
	w.traffic.set_level(0)
	w.npcs.set_off(true)
	var c := race.racers[0]
	for k: String in ["gale", "hawk"]:
		c.fit(k, 0)
		for tr in RaceTrack.all():
			var l := tr.line
			var rough := 0.0
			var ra := 0.0
			var at := Vector3.ZERO
			var worst := 0.0
			var lost := 0
			var i := 0
			_put(c, l.p[0], l.yaw_at(0))
			var h := 0
			var n := 0
			var v0 := 0.0
			var prof := l.speeds(k, 1.0, 1.0)
			while n < 9000:
				n += 1
				var pr := l.project(c.global_position, h, 3, 8)
				h = pr[0]
				if h >= l.n - 6:
					break
				if float(pr[3]) > 9.0 or c.speed() < 2.0 and n > 60:                       # 跑偏或撞停：放回线上接着来
					lost += 1
					_put(c, l.p[l.ix(h + 4)], l.yaw_at(h + 4))
					c.vel = c.forward() * minf(20.0, prof[l.ix(h + 4)])
				var py := c.vel.y
				var vt := prof[l.ix(h + 1 + int(c.speed() * 0.1))]
				_steer(c, l, h, clampf((vt - c.speed()) * 0.6, -1, 1), false)
				await brk()
				var jy := absf(c.vel.y - py) / Car.TICK
				if c.air_t > worst:
					worst = c.air_t
					at = c.global_position
				ra += jy
				rough = maxf(rough, c.land_v)
			out("%s %s：单车按线跑 %.1f 秒，最长腾空 %.2f 秒（%s），最重落地 %.1f 米/秒，平均颠簸 %.1f，跑偏 %d 次" % [RaceCars.LIST[k].name, tr.name, n * Car.TICK, worst, at.snapped(Vector3.ONE), rough, ra / n, lost])

func _touch(c: Racer) -> String:
	var o := ""
	for i in c.get_slide_collision_count():
		var h := c.get_slide_collision(i)
		var q: Object = h.get_collider()
		var r := h.get_position() - c.global_position
		o += " 碰%s法%s(前%.1f右%.1f高%.1f)" % ["车" if q is Car else ("没了" if q == null else str(q.get("name"))), h.get_normal().snapped(Vector3.ONE * 0.1), r.dot(c.forward()), r.dot(Vector3(-c.forward().z, 0, c.forward().x)), r.y]
	return o

# ---------------- 查某个点附近有什么 ----------------
## --racetest=around --at="x,z;x,z"
func t_around() -> void:
	await ticks(5)
	for q: String in String(a.at).split(";"):
		var p := Vector3(float(q.get_slice(",", 0)), 0, float(q.get_slice(",", 1)))
		p.y = MapData.H(p.x, p.z)
		out("== %s" % p.snapped(Vector3.ONE * 0.1))
		for i: int in Knock.inst.around(p, 6.0):
			out("  物件 %s %s 状态%d 离 %.1f" % [Knock.inst.name_of(i), Knock.inst.pos[i].snapped(Vector3.ONE * 0.1), Knock.inst.st[i], Knock.inst.pos[i].distance_to(p)])
		var sp := w.get_world_3d().direct_space_state
		for k in 16:
			var d := Vector3(cos(TAU * k / 16.0), 0, sin(TAU * k / 16.0))
			var h := sp.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.6, 0), p + Vector3(0, 0.6, 0) + d * 6.0, 0xffffffff))
			if not h.is_empty():
				out("  射线 %s 碰到 %s 在 %s 层%d" % [d.snapped(Vector3.ONE * 0.1), h.collider, h.position.snapped(Vector3.ONE * 0.1), PhysicsServer3D.body_get_collision_layer(h.rid)])

## --racetest=knocks --out=文件：把所有撞得动的物件（护栏、灯杆……）的位置写出来，给选赛道用
func t_knocks() -> void:
	await ticks(5)
	var k := Knock.inst
	var o := []
	for i in k.pos.size():
		var x := k.home(i)
		var h := k.half(i)
		o.append([k.name_of(i), snappedf(x.origin.x, 0.01), snappedf(k.pos[i].y, 0.01), snappedf(x.origin.z, 0.01), snappedf(h.x, 0.01), snappedf(h.z, 0.01), snappedf(x.basis.x.x, 0.001), snappedf(x.basis.x.z, 0.001)])
	var f := FileAccess.open(a.out, FileAccess.WRITE)
	f.store_string(JSON.stringify(o))
	f.close()
	out("写出 %d 件" % o.size())

# ---------------- 裁判 ----------------
## 把车一步步挪过去（每步不到 8 米，和高速开过去一样会被裁判看见），核对检查点怎么算
var _car: Racer
var _row: Race.Row
func slide(pts: Array, step := 3.5) -> void:
	for p: Vector3 in pts:
		var tries := 0
		while true:
			var d := p - _car.global_position
			d.y = 0.0
			if d.length() < 0.2:
				break
			tries += 1
			if tries > 240:                                            # 被什么东西顶着，永远到不了
				out("推不过去 要到 %s 现在 %s 倒地 %s 状态 %s" % [p, _car.global_position, _car.get("down"), race.state])
				break
			var q := _car.global_position + d.limit_length(step)
			q.y = p.y + 0.1
			_car.global_position = q
			_car.vel = Vector3.ZERO
			await ticks(1)

func along(i0: int, i1: int, side := 0.0) -> Array:
	var l := race.track.line
	var out_ := []
	var st := 1 if i1 >= i0 else -1
	for i in range(i0, i1 + st, st):
		out_.append(l.side(l.ix(i), side))
	return out_

func t_rules() -> void:
	w.traffic.set_level(0)
	race.rules.traffic = 0
	race.rules.people = false
	race.rules.ai = 0
	for tr in RaceTrack.all():
		if a.has("track") and tr.id != a.track:
			continue
		race.rules.track = tr.id
		race.rules.laps = 2 if tr.closed else 1
		race.host_start()
		var r := race.my_row()
		var c := race.racer(r)
		_row = r
		_car = c
		var n := tr.name
		var l := tr.line
		# 抢跑
		await ticks(20)
		var p0 := c.global_position
		Input.action_press("fwd")
		while race.state == Race.GRID:
			await ticks(1)
		ok(c.global_position.distance_to(p0) < 0.15 and c.speed() < 0.3, "%s 倒数里踩死油门不动（挪了 %.2f 米）" % [n, c.global_position.distance_to(p0)])
		ok(r.early == 1, "%s 记下抢跑" % n)
		await ticks(30)
		ok(c.global_position.distance_to(p0) > 0.3, "%s 出发后能走" % n)
		Input.action_release("fwd")
		var g := tr.gates()
		var gi := []
		for k in g:
			gi.append(int(tr.gate(k).i) + (l.n if tr.closed and k == g - 1 else 0))
		c.global_position = l.p[l.ix(tr.start_i - 3)] + Vector3(0, 0.1, 0)
		r.last = c.global_position
		await slide(along(tr.start_i - 3, tr.start_i + 5))
		ok(r.lap == 1 and r.next == 0 and r.laps.is_empty(), "%s 起步过线不算圈" % n)
		await slide(along(tr.start_i + 5, gi[0] - 3))
		ok(r.next == 0, "%s 没到第一道门不算" % n)
		# 从门外面绕过去
		var gd := tr.gate(0)
		var wide: float = float(gd.r) + 7.0
		var miss0 := r.missed
		await slide([l.side(l.ix(gi[0] - 2), wide), l.side(l.ix(gi[0] + 2), wide), l.p[l.ix(gi[0] + 3)]])
		ok(r.next == 0, "%s 从门外绕过去不算" % n)
		ok(r.missed > miss0, "%s 绕过去有漏点提示" % n)
		# 漏着往前开到第二道门
		await slide(along(gi[0] + 3, gi[1] + 4) if g > 1 else [])
		ok(r.next == 0, "%s 漏了一道，后面的门不算" % n)
		# 倒着过
		await slide(along(gi[1] + 4, gi[0] - 4))
		ok(r.next == 0, "%s 倒着过不算" % n)
		# 一下子跳过去
		c.global_position = l.p[l.ix(gi[0] + 4)] + Vector3(0, 0.1, 0)
		await ticks(3)
		ok(r.next == 0, "%s 瞬移过门不算" % n)
		await slide(along(gi[0] + 4, gi[0] - 4))
		await slide(along(gi[0] - 4, gi[0] + 4))
		ok(r.next == 1, "%s 正着过才算" % n)
		await slide(along(gi[0] + 4, gi[0] - 4))
		await slide(along(gi[0] - 4, gi[0] + 4))
		ok(r.next == 1 and r.lap == 1, "%s 重复过不多算" % n)
		# 重置：回到上一道门附近，进度不变
		await ticks(100)
		race.host_act(w.me, ["reset"])
		await ticks(4)
		ok(r.next == 1 and c.global_position.distance_to(l.p[l.ix(gi[0])]) < 45.0 and r.resets == 1, "%s 重置回上一道门（离门 %.0f 米）" % [n, c.global_position.distance_to(l.p[l.ix(gi[0])])])
		r.last = c.global_position
		await slide([l.p[l.ix(gi[0] + 14)]] if false else along(l.project(c.global_position, l.ix(gi[0]), 10, 16)[0], gi[0] + 16))
		var laps := race.laps
		var base := 0
		var fast := 7.5
		for lp in laps:
			await slide(along(base + (gi[0] + 16 if lp == 0 else tr.start_i + 4), base + gi[g - 1] - 3), fast)
			ok(r.next == g - 1 and r.lap == lp + 1, "%s 第 %d 圈的门都按顺序过了" % [n, lp + 1])
			if tr.closed and lp == 0:
				ok(r.laps.is_empty(), "%s 没过线不算圈" % n)
			await slide(along(base + gi[g - 1] - 3, base + gi[g - 1] + 4))
			base += l.n
			if lp < laps - 1:
				ok(r.lap == lp + 2 and r.next == 0 and r.laps.size() == lp + 1, "%s 过线算一圈" % n)
				await slide(along(base + tr.start_i + 4, base + tr.start_i - 4))
				await slide(along(base + tr.start_i - 4, base + tr.start_i + 4))
				ok(r.lap == lp + 2 and r.laps.size() == lp + 1, "%s 来回过起点线不多算圈" % n)
		ok(r.fin > 0.0 and r.laps.size() == laps, "%s 完赛（%.1f 秒，%d 圈）" % [n, r.fin, r.laps.size()])
		if tr.closed:
			var sum := 0.0
			for q: float in r.laps:
				sum += q
			ok(absf(sum - r.fin) < 0.02, "%s 各圈加起来等于总时间（差 %.3f）" % [n, sum - r.fin])
		race.host_lobby()
		await ticks(3)

# ---------------- 别的走法逐条开一遍 ----------------
## 每条近路：从岔口前 90 米开到汇合后 40 米，和同一段正路比用时。大师档的开法，关掉车流和路人
func t_alts() -> void:
	w.traffic.set_level(0)
	w.npcs.set_off(true)
	race.rules.ai = 0
	race.rules.traffic = 0
	race.rules.people = false
	race.rules.nos = false
	race.rules.level = 3
	race.auto_drive = true
	race.log_on = true
	for tr in RaceTrack.all():
		if a.has("track") and tr.id != a.track:
			continue
		race.rules.track = tr.id
		for kind: String in ["swift", "hare"]:
			race.picks[1][0] = kind
			race.host_start()
			race.go_t = w.clock
			await ticks(3)
			var r := race.my_row()
			var c := race.racer(r)
			var base := {}
			for ai: int in tr.alts.size():
				var d: Dictionary = tr.alts[ai]
				var res := []
				for f: int in [-2, ai]:
					res.append(await _seg(tr, r, c, d, f))
				var ok_: bool = res[1][0] > 0.0 and res[1][3] == ai
				out("近路 %s|%s|%s|正路 %.1f 秒 卡%d|近路 %.1f 秒 卡%d 撞%d|%s" % [tr.id, d.name, RaceCars.LIST[kind].name, res[0][0], res[0][1], res[1][0], res[1][1], res[1][2], "走通" if ok_ else "没走通"])
				ok(ok_, "%s %s %s" % [tr.name, d.name, kind])
			race.host_lobby()
			await ticks(3)
	for s in race.log_lines:
		out("卡住 " + s)

func _seg(tr: RaceTrack, r: Race.Row, c: Racer, d: Dictionary, f: int) -> Array:
	# 本测试单独比较原始岔路，所有索引来自赛道主线。
	r.ai.express = false
	var l := tr.line
	var i0 := int(d.i0) - 36
	if not l.closed:
		i0 = maxi(i0, 1)
	var i1 := int(d.i1) + 12
	if i1 < i0:
		i1 += l.n
	c.place(l.p[l.ix(i0)], l.yaw_at(i0))
	c.wake()
	r.ai.place()
	r.ai.force = f
	r.ai.skipped.clear()
	r.ai.stucks = 0
	r.next = 0
	while r.next < tr.gates() - 1 and int(tr.gate(r.next).i) <= l.ix(i0):
		r.next += 1
	r.lap = 1
	r.fin = -1.0
	r.last = c.global_position
	r.ai.i = l.ix(i0)
	c.vel = c.forward() * minf(14.0, r.ai.prof[l.ix(i0)])
	race.laps = 99
	var h0 := r.hits
	var rs0 := r.resets
	var used := -1
	var t := 0.0
	while t < 70.0:
		await ticks(1)
		t += Car.TICK
		if r.ai.alt >= 0:
			used = r.ai.alt
		if r.resets > rs0:
			return [-1.0, r.ai.stucks, r.hits - h0, used]
		if r.ai.alt < 0 and (f < 0 or used >= 0):
			var g := posmod(r.ai.i - l.ix(i0), l.n) if l.closed else r.ai.i - i0
			if g >= i1 - i0 and g < i1 - i0 + 40:
				return [t, r.ai.stucks, r.hits - h0, used]
	return [-1.0, r.ai.stucks, r.hits - h0, used]

# 身份不应影响决策。保留对手的物理状态和车号，只切换车手身份标志。
func _identity_result(r: Race.Row, o: Race.Row, j: int, delta: int, pid: int) -> Array:
	var l := race.track.line
	var me := race.racer(r)
	var other := race.racer(o)
	o.pid = pid
	o.level = 2 if pid == 0 else -1
	other.level = o.level
	other.seats[0] = pid
	var k := l.ix(j + delta)
	_put(me, l.p[j], l.yaw_at(j))
	_put(other, l.p[k], l.yaw_at(k))
	me.ghost_t = 0.0
	other.ghost_t = 0.0
	me.vel = me.forward() * 24.0
	other.vel = other.forward() * (18.0 if delta > 0 else 26.0)
	var brain := RaceAI.new()
	brain.setup(race, r, 64)
	brain.i = brain.line.find(me.global_position) if brain.express else j
	brain.calm = 0.0
	brain.side_pref = 0.0
	brain.off = 0.0
	brain.want_off = 0.0
	brain._think(24.0, 0.0)
	var f := brain.step(Car.TICK)
	return [brain.want_off, brain.cap_v, brain.attack, brain.guards, brain.pass_side, f.mx, f.my, f.btn]

# 模拟客户端本地车辆再次推动已经确认停稳的树。切换角色只包住物件回调，不推进世界。
func t_rest() -> void:
	for kind in ["treelet", "sapling"]:
		var pick := _spot(kind, 0)
		ok(not pick.is_empty(), kind + " 有可用位置")
		if pick.is_empty():
			continue
		var i: int = pick[2]
		var pos := w.props.home(i).orthonormalized()
		pos.origin.y += 4.0
		pos.basis = Basis(Vector3.RIGHT, PI / 2)
		var p := w.props
		p.on_down(i, pos, Vector3.ZERO, Vector3.ZERO, 0.0)
		var b: RigidBody3D = p.live[i].body
		b.gravity_scale = 0.0
		b.collision_mask = 0
		b.sleeping = true
		w.host = false
		p.on_rest(i, pos)
		b.global_position += Vector3(8.0, 0.0, 0.0)
		b.sleeping = false
		p.tick(Car.TICK)
		ok(not b.freeze, kind + " 运动中不干预")
		b.sleeping = true
		p.tick(Car.TICK)
		out("%s 确认 %s 冻结 %s 睡眠 %s" % [kind, p.live[i].get("rest_confirmed", false), b.freeze, b.sleeping])
		w.host = true
		await ticks(32)
		out("%s 偏差 %.3f" % [kind, b.global_position.distance_to(pos.origin)])
		ok(b.global_position.distance_to(pos.origin) < 0.05, kind + " 再停稳回到房主确认的位置")
		p.on_home(i)

func t_drivers() -> void:
	for name in RaceAI.HANDLES:
		var a1 := RaceAI.style_at(0, name)
		var a2 := RaceAI.style_at(1, name)
		var a3 := RaceAI.style_at(2, name)
		ok(a1 != a2 and a1 != a3 and a2 != a3, "默认组合不重复 " + name)
	Net.act("race", ["rule", {"level": 98, "pack": 88, "catchup": true}])
	ok(race.rules.level == 4 and not race.rules.has("pack") and not race.rules.has("catchup"), "难度边界与废弃的规则")
	Net.act("race", ["rule", {"level": 4, "ai": 1, "traffic": 0, "people": false}])
	race.test_ai = {"kind": "swift"}
	race.host_start()
	var r := race.rows[0]
	var o := race.rows[1]
	var attacks := 0
	var defenses := 0
	var same := 0
	var cases := 0
	for lv in 5:
		r.level = lv
		for j in range(10, race.track.line.n - 10, 25):
			for delta in [-4, 3, 6]:
				var bot := _identity_result(r, o, j, delta, 0)
				var person := _identity_result(r, o, j, delta, 1)
				cases += 1
				if bot == person:
					same += 1
				if bot[2]:
					attacks += 1
				defenses += bot[3]
	ok(same == cases and cases > 0, "互换对手身份决策一致 %d/%d" % [same, cases])
	ok(attacks > 0 and defenses > 0, "含主动超车 %d、护线 %d" % [attacks, defenses])
	race.host_lobby()
	for mode in ["trial", "free"]:
		race.mode = mode
		race.rules.ai = 3
		race.host_start()
		ok(race.rows.size() == 1 and race.my_row().ai == null, mode + " 无电脑")
		race.host_lobby()

# ---------------- 电脑跑完一场 ----------------
# 只在自动化测试中使用，按发车位指定试跑驾驶员。玩家席保留身份，仍由原比赛裁判计时。
func _configure_test_drivers() -> void:
	var skills := String(a.get("skills", "")).split(",", false)
	var styles := String(a.get("styles", "")).split(",", false)
	for r in race.rows:
		if not r.ai or (skills.is_empty() and styles.is_empty()):
			continue
		var old := r.level
		r.level = int(skills[r.c]) if r.c < skills.size() else r.ai.skill
		if r.c < styles.size():
			r.style = int(styles[r.c])
		r.ai = RaceAI.new()
		r.ai.setup(race, r, int(a.get("seed", "7")) * 100 + 5 * r.level + r.style)
		if old < 0:
			r.level = old

var measures := {}
var duels := {}

func _measure(t: float) -> void:
	for r in race.rows:
		if not r.ai or r.fin >= 0.0 or not r.out.is_empty():
			continue
		if not measures.has(r.c):
			measures[r.c] = {"slot": r.c, "style": r.ai.style, "skill": r.ai.skill, "brake": [], "boost": [], "drift_sec": 0.0, "line": {}, "pass": [], "cut": []}
		var m: Dictionary = measures[r.c]
		var b := r.ai
		var car := race.racer(r)
		var now := snappedf(t, 0.01)
		if car.brake_on and m.brake.is_empty() and car.speed() > 12.0:
			m.brake = [now, b.i, snappedf(car.speed(), 0.1)]
		if car.hand_on and car.dr != 0.0:
			m.drift_sec = snappedf(m.drift_sec + 3.0 * Car.TICK, 0.01)
		if car.boost and m.boost.is_empty():
			m.boost = [now, b.i]
		if b.alt >= 0:
			if not m.cut.has(b.alt):
				m.cut.append(b.alt)
		elif b.i % 10 == 0 and not m.line.has(b.i):
			m.line[b.i] = snappedf(b.lat_now, 0.01)
		for o in race.rows:
			if o.c >= r.c or o.fin >= 0.0 or not o.out.is_empty() or not measures.has(o.c):
				continue
			var delta := r.prog - o.prog
			if absf(delta) < 4.5:
				continue
			var key := 10 * r.c + o.c
			var leader := r.c if delta > 0 else o.c
			if duels.has(key) and duels[key] != leader and t > 1.0:
				measures[leader]["pass"].append([now, duels[key]])
			duels[key] = leader

func t_ai() -> void:
	if a.has("kind"):
		race.test_ai = {"kind": a.kind}
	race.auto_drive = a.has("auto")
	race.log_on = true
	race.picks[1][0] = a.get("kind", "swift")
	race.host_start()
	_configure_test_drivers()
	var probe := a.has("probe")
	var last_gate := 0
	var contacts := {}
	if not race.auto_drive:                               # 只看电脑：把玩家的车收走
		var mine := race.my_row()
		mine.out = "不参加"
		race.racer(mine).park()
	var lim := race.track.ideal * race.laps * 3.2 + 60.0
	var t := 0.0
	var log_t := 0.0
	var trace := a.has("trace")
	var real := Time.get_ticks_msec()
	w.prof = {"on": 0}
	w.dbg.frame_us = 0
	var tk := w.tick
	while t < lim and race.state != Race.DONE:
		await ticks(1)
		t += Car.TICK
		if probe and race.state == Race.RUN:
			for rw in race.rows:
				if rw.ai and rw.hits > int(contacts.get(rw.c, 0)):
					contacts[rw.c] = rw.hits
					out("HIT %d %d %d %.2f" % [rw.c, rw.ai.i, rw.ai.alt, w.clock-race.go_t])
		if probe and race.state == Race.RUN and w.tick % 3 == 0:
			_measure(w.clock - race.go_t)
			var lead: Race.Row = race.rows[0]
			if lead.next != last_gate:
				last_gate = lead.next
				var car0 := race.racer(lead)
				out("SEG %d %.3f %.1f %.3f" % [last_gate, w.clock - race.go_t, car0.vel.length(), car0.nitro])
		if trace:
			log_t += Car.TICK
			if log_t >= float(a.get("trace_dt", "1")):
				log_t = 0.0
				for r in race.rows:
					if r.ai:
						var c := race.racer(r)
						if c.vel.length() < 1.0 and race.state == Race.RUN:      # 停着不动：前面是什么
							var near_ := []
							for o in w.cars:
								if o != c and o.global_position.distance_to(c.global_position) < 9.0:
									near_.append("%s%s%s 速%.0f 朝差%.0f" % ["赛车" if o is Racer else "车流" if o.ai else "车", (c.global_transform.affine_inverse() * o.global_position).snapped(Vector3.ONE * 0.1), o.kind, o.vel.length() * 3.6, rad_to_deg(angle_difference(c.yaw, o.yaw))])
							for o in w.npcs.list:
								if o.pos.distance_to(c.global_position) < 5.0:
									near_.append("人%s 态%s" % [(c.global_transform.affine_inverse() * o.pos).snapped(Vector3.ONE * 0.1), o.anim])
							for o: Array in w.props.loose_cars():
								if (o[1] as Transform3D).origin.distance_to(c.global_position) < 9.0:
									near_.append("撞开的车%s" % [(c.global_transform.affine_inverse() * (o[1] as Transform3D).origin).snapped(Vector3.ONE * 0.1)])
							out("停 %.0f %s 挡 %s 附近 %s" % [t, r.name, r.ai.blk, near_])
						out("%.0f %s 圈%d 门%d 位置 %s 速度 %.0f 目标 %.0f 限 %.0f 线%d点%d 偏 %.1f/%.1f→%.1f 油 %.2f 向 %.2f 卡 %.1f 倒 %.1f 路外 %.1f 撞 %.0f%s" % [t, r.name, r.lap, r.next, c.global_position.snapped(Vector3.ONE * 0.1), c.speed() * 3.6, r.ai.prof[r.ai.line.ix(r.ai.i)] * 3.6, r.ai.cap_v * 3.6, r.ai.alt, r.ai.i, r.ai.lat_now, r.ai.off, r.ai.want_off, r.ai.thr_o, r.ai.st_o, r.ai.stuck_t, r.ai.back_t, c.off_road, c.last_hit, (" 摔" if c.fall_t > 0.0 else "") + _touch(c)])
	var ps := ""
	for k: String in w.prof:
		if k != "on":
			ps += "%s %.2f  " % [k, w.prof[k] / 1000.0 / maxi(1, w.tick - tk)]
	out("比赛 %.0f 秒，实际花了 %.0f 秒；每步毫秒：%s画面逻辑 %.2f" % [t, (Time.get_ticks_msec() - real) / 1000.0, ps, w.dbg.frame_us / 1000.0 / maxi(1, w.tick - tk)])
	for s in race.log_lines:
		out("卡住 " + s)
	for r in race.order:
		if r.ai == null:
			continue
		if measures.has(r.c):
			var m: Dictionary = measures[r.c]
			m.merge({"place": r.place, "time": snappedf(r.fin, 0.01), "guard": r.ai.guards, "attack": r.ai.pass_count, "model": r.kind, "hits": r.hits, "missed": r.missed, "reset": r.resets})
			out("DRIVER " + JSON.stringify(m))
		out("结果 %s|%s|%s|难度%d|%s|用时 %.2f|最好圈 %.2f|卡住 %d|重置 %d|撞 %d|摔 %d|漏点 %d|最快 %.0f|偏线 %.1f" % [race.track.id, r.name, r.kind, r.ai.skill, "完成" if r.fin >= 0.0 else "没完成 " + r.out, r.fin, r.best, r.ai.stucks, r.resets, r.hits, r.falls, r.missed, r.top * 3.6, r.ai.devi])
		ok(r.fin >= 0.0, "%s %s 跑完" % [race.track.name, r.kind])

# ---------------- 手刹漂移 ----------------
func _flat() -> void:
	if has_node("flat"):
		return
	var b := StaticBody3D.new()
	b.name = "flat"
	var sh := CollisionShape3D.new()
	var bx := BoxShape3D.new()
	bx.size = Vector3(900, 2, 900)
	sh.shape = bx
	b.add_child(sh)
	b.collision_layer = 1
	add_child(b)
	b.global_position = Vector3(4000, 59, 4000)
	await ticks(2)

func _off() -> void:
	w.traffic.set_level(0)
	w.npcs.set_off(true)

func _dirs(c: Racer) -> Array:                       # [车头朝向, 行进朝向]，右转为正，弧度
	var f := c.forward()
	return [atan2(f.x, -f.z), atan2(c.vel.x, -c.vel.z)]

## 平地：每款车 60/100/150 入弯，拉手刹加满舵（按键是突然按下的，和键盘一样）
func t_hand() -> void:
	_off()
	await _flat()
	var c := race.racers[0]
	for k: String in RaceCars.ORDER:
		if a.has("kind") and not k in String(a.kind).split(","):
			continue
		c.fit(k, 0)
		c.wake()
		c.nos_on = false
		for kmh: float in [60.0, 100.0, 150.0]:
			for gas: float in [1.0, 0.0]:
				c.place(Vector3(4000, 60.02, 4300), 0.0)
				c.vel = c.forward() * kmh / 3.6
				for n in 6:
					c.drive(_in(0.3, 0.0))
				c.vel = c.forward() * kmh / 3.6
				var p0 := c.global_position
				var d0 := _dirs(c)
				var nose := 0.0
				var path := 0.0
				var row := ""
				var len_ := 0.0
				var fwd := 0.0
				var done := ""
				var prev := 0.0
				var flat_t := 0
				for n in range(1, 480):
					c.drive(_in(gas, 1.0, true))
					await brk()
					var d := _dirs(c)
					var sp := Vector2(c.vel.x, c.vel.z).length()
					nose += angle_difference(d0[0], d[0])
					if sp > 1.0:
						path += angle_difference(d0[1], d[1])
						d0[1] = d[1]
					d0[0] = d[0]
					len_ += sp * Car.TICK
					fwd = maxf(fwd, p0.z - c.global_position.z)
					if n <= 120 and n > 6 and rad_to_deg(nose) - prev < 0.05:
						flat_t += 1
					prev = rad_to_deg(nose)
					if n == 30 or n == 60 or n == 120:
						row += " | %.1f秒 车速%3.0f 车头%4.0f° 侧滑%4.0f° 行进%4.0f°" % [n / 60.0, sp * 3.6, rad_to_deg(nose), rad_to_deg(nose - path), rad_to_deg(path)]
					if done == "" and path >= PI * 0.5:
						done = "拐过90°用%.1f秒 半径%.0f米 外甩%.0f米 那时%.0f km/h" % [n / 60.0, len_ / (PI * 0.5), fwd, sp * 3.6]
					if sp < 0.8 or done != "" and n >= 120:
						if done == "":
							done = "停下时才拐了%.0f°（%.1f秒，冲出去%.0f米）" % [rad_to_deg(path), n / 60.0, fwd]
						break
				out("%s %3.0f %s%s | %s%s" % [c.m.name, kmh, "踩油门" if gas > 0.0 else "松油门", row, done, " 车头停转%d步" % flat_t if flat_t > 0 else ""])
		# 松开手刹以后多久对齐、会不会反甩
		for hold: float in [0.15, 0.4, 0.8, 1.3]:
			c.place(Vector3(4000, 60.02, 4300), 0.0)
			c.vel = c.forward() * 100.0 / 3.6
			var d0 := _dirs(c)
			var nose := 0.0
			var path := 0.0
			var h := roundi(hold * 60.0)
			var at := 0.0
			var t_ok := -1.0
			var over := 0.0
			var jerk := 0.0
			var lw := 0.0
			var peak := 0.0
			var spd := [0.0, 0.0, 0.0]
			for n in 240:
				c.drive(_in(1.0, 1.0 if n < h else 0.0, n < h))
				await brk()
				var d := _dirs(c)
				var dn := angle_difference(d0[0], d[0])
				nose += dn
				path += angle_difference(d0[1], d[1])
				d0 = d
				var sl := rad_to_deg(nose - path)
				peak = maxf(peak, sl)
				jerk = maxf(jerk, absf(dn - lw) * 3600.0)
				lw = dn
				if n == h:
					at = sl
					spd[0] = c.vel.length() * 3.6
				if n == h + 60:
					spd[2] = c.vel.length() * 3.6
				if n > h:
					over = minf(over, sl)
					if t_ok < 0.0 and absf(sl) < 4.0:
						t_ok = (n - h) / 60.0
						spd[1] = c.vel.length() * 3.6
			out("%s 100 入弯拉%.2f秒：松手时侧滑%.0f° 最大%.0f°，%.2f 秒后对齐，反甩%.0f°，车头共转%.0f°，最大角加速度%.0f，车速 松手%.0f→对齐%.0f→1秒后%.0f" % [c.m.name, hold, at, peak, t_ok, -over, rad_to_deg(nose), jerk, spd[0], spd[1], spd[2]])

## 真实赛道上最急的弯。像键盘玩家那样开：一直按着 W，到了时机按下空格加方向，按一段时间松开，再点着方向顺着路出去
func _bends(n: int) -> Array:
	var all := []
	for tr in RaceTrack.all():
		var l := tr.line
		for i in l.n:
			var s := 0.0
			for o in 9:
				s += l.k[l.ix(i + o)] * RaceTrack.STEP
			if not l.closed and (i < 40 or i > l.n - 40) or absf(s) < 0.95:
				continue
			var pre := 0.0                                      # 进弯前 42 米、出弯后 24 米要基本是直的
			var post := 0.0
			for o in range(1, 15):
				pre += absf(l.k[l.ix(i - o)]) * RaceTrack.STEP
			for o in 8:
				post += absf(l.k[l.ix(i + 9 + o)]) * RaceTrack.STEP
			if pre > 0.55 or post > 0.45:
				continue
			all.append([absf(s), tr, i, signf(s)])
	all.sort_custom(func(x: Array, y: Array) -> bool: return x[0] > y[0])
	var got := []
	for x: Array in all:
		var p: Vector3 = x[1].line.p[x[2]]
		if x[1].low_at(x[2]) or got.any(func(g: Array) -> bool: return g[1].line.p[g[2]].distance_to(p) < 40.0):
			continue
		got.append(x)
		if got.size() >= n:
			break
	return got

func _key_steer(c: Racer, l: RaceTrack.Line, h: int) -> float:
	var g := l.p[l.ix(h + 2 + int(c.vel.length() * 0.16))]
	var d := _dirs(c)
	var ref: float = d[0] if c.vel.length() < 5.0 else lerp_angle(d[0], d[1], 0.5)
	var ang := angle_difference(ref, atan2(g.x - c.global_position.x, -(g.z - c.global_position.z)))
	ang -= c.wz * 0.16                                              # 车头已经在转，就早点松
	return 0.0 if absf(ang) < 0.07 else signf(ang)

func t_bend() -> void:
	_off()
	var c := race.racers[0]
	var nb := int(a.get("bends", "8"))
	var all := {}
	for k: String in String(a.get("kind", "swift,cloud,hawk")).split(","):
		c.fit(k, 0)
		c.wake()
		var bi := 0
		for b: Array in _bends(nb):
			bi += 1
			if a.has("only") and bi != int(a.only):
				continue
			var tr: RaceTrack = b[1]
			var l := tr.line
			var i0: int = b[2]
			var side: float = b[3]
			var out_y := atan2(l.t[l.ix(i0 + 11)].x, -l.t[l.ix(i0 + 11)].y)       # 出弯朝向
			var road := l.w[l.ix(i0) * 4] + l.w[l.ix(i0) * 4 + 1]
			if a.has("trace"):
				var z := String(a.trace).split(",")
				out(str(await _bend_run(c, l, i0, side, float(z[0]) / 3.6, float(z[1]), float(z[2]), z[3] if z.size() > 3 else "看车头", out_y)))
				continue
			for kmh: float in [70.0, 100.0]:
				var res := {}
				var reach := await _reach(c, kmh / 3.6)
				for mode: String in ["会修正", "先直拉", "看车头", "定时", "不拉手刹"]:
					var good := 0
					var runs := 0
					var hits := 0
					var tsum := 0.0
					var win := {}
					for off: float in [-7.0, -5.0, -3.0, -1.0, 1.0, 3.0, 5.0]:                # 摸熟了这台车的甩尾距离，再早几米晚几米
						_swing = reach / pow(kmh / 3.6, 2.0)
						_off_m = off
						var lead := clampf(reach + off, 3.0, 42.0)
						if mode == "先直拉" and kmh > 72.0:                    # 快的时候先直着拉一段，降到 70 左右再打方向
							lead = clampf(_swing * 378.0 + (pow(kmh / 3.6, 2.0) - 378.0) / 19.0 + off, 3.0, 42.0)
						for hold: float in ([-0.2, 0.1] if mode == "看车头" else ([0.35, 0.6, 0.9] if mode == "定时" else [0.0])):
							var r := await _bend_run(c, l, i0, side, kmh / 3.6, lead, hold, mode, out_y)
							runs += 1
							hits += r[1]
							if r[0]:
								win[off] = true
								good += 1
								tsum += r[2]
					res[mode] = [good, runs, hits, tsum / maxi(1, good)]
					if mode == "先直拉":
						res["时机"] = win.keys()
						var t2: Array = all.get("%s %.0f 弯" % [k, kmh], [0, 0, 0, 0.0])
						all["%s %.0f 弯" % [k, kmh]] = [t2[0] + (1 if win.size() > 0 else 0), t2[1] + 1, 0, 0.0]
					var key := "%s %.0f %s" % [k, kmh, mode]
					var t: Array = all.get(key, [0, 0, 0, 0.0])
					all[key] = [t[0] + good, t[1] + runs, t[2] + hits, t[3] + tsum]
				var tx := ""
				for mode: String in ["会修正", "先直拉", "看车头", "定时", "不拉手刹"]:
					tx += " | %s %d/%d 撞%d" % [mode, res[mode][0], res[mode][1], res[mode][2]]
				out("%s 弯%d %s(%.0f,%.0f) 拐%.0f° 路宽%.0f 入弯%.0f 甩尾%.0f米%s | 能过的时机 %s" % [c.m.name, bi, tr.name, l.p[i0].x, l.p[i0].z, rad_to_deg(b[0]), road, kmh, reach, tx, str(res["时机"])])
	for key: String in all:
		var t: Array = all[key]
		out("合计 %s：过弯 %d/%d（%.0f%%），撞墙 %d 次，过弯平均 %.1f 秒" % [key, t[0], t[1], 100.0 * t[0] / maxi(1, t[1]), t[2], t[3] / maxi(1, t[0])])

## 平地上拉着手刹打满，行进方向转过 90 度时往前冲了多远
func _reach(c: Racer, v0: float) -> float:
	await _flat()
	c.place(Vector3(4000, 60.02, 4300), 0.0)
	c.vel = c.forward() * v0
	var far := 0.0
	for n in 480:
		c.drive(_in(1.0, 1.0, true))
		await brk()
		far = maxf(far, 4300.0 - c.global_position.z)
		if c.vel.z >= 0.0:
			break
	return far

## 返回 [过了没有, 撞了几次, 用时]
var _st := 0.0
var _swing := 0.0
var _off_m := 0.0
var _turned := false
func _bend_run(c: Racer, l: RaceTrack.Line, i0: int, side: float, v0: float, lead: float, hold: float, mode: String, out_y: float) -> Array:
	var s := l.ix(i0 - 16)
	_put(c, l.p[s], l.yaw_at(s))
	c.vel = c.forward() * v0
	c.falls = 0
	var h := s
	var st := 0.0
	var next := 0.0
	var t := 0.0
	var t_on := -1.0
	var pulled := false
	var hits := 0
	var cd_ := 0.0
	var cm := 0
	var falls := 0
	while t < 11.0:
		h = l.project(c.global_position, h, 3, 6)[0]
		var gap := i0 - h
		if l.closed:
			gap = posmod(gap + l.n / 2, l.n) - l.n / 2
		cm = maxi(cm, -gap)
		var m := (gap + 4.5) * RaceTrack.STEP - (Vector2(c.global_position.x - l.p[h].x, c.global_position.z - l.p[h].z)).dot(l.t[h])
		var gas := 1.0
		if t_on < 0.0 and not pulled and mode != "不拉手刹" and m <= lead:
			t_on = t
			pulled = true
			_turned = false
			next = 0.0
		var hand := false
		if t_on >= 0.0:
			hand = true
			st = side
			var left := angle_difference(_dirs(c)[0], out_y) * side                  # 车头离出弯方向还差多少
			if mode == "先直拉" and not _turned:
				_turned = m <= maxf(3.0, _swing * c.vel.length_squared() + _off_m)
				if not _turned:
					st = 0.0
			if mode == "先直拉" and not _turned:
				pass
			elif mode == "会修正" or mode == "先直拉":
				# 像会开的人：车头快对准出弯方向就松方向，手刹先不放；等车也往那边走了、或者够慢了再放手刹
				var go := angle_difference(_dirs(c)[1], out_y) * side
				next -= Car.TICK
				if next <= 0.0:
					next = 0.1
					st = side if left > 0.15 else (0.0 if left > -0.45 else -side)
					if (go < 0.55 or c.vel.length() < 8.0) and left < 0.35 and t - t_on > 0.1:
						t_on = -1.0
						hand = false
						next = 0.0
				else:
					st = _st
				_st = st
			elif mode == "看车头" and (left < -hold and t - t_on > 0.08 or t - t_on > 2.5) or mode == "定时" and t - t_on >= hold:
				t_on = -1.0
				hand = false
				next = 0.0
		if not hand:
			next -= Car.TICK
			if next <= 0.0:                                     # 人的手没那么快，0.1 秒才改一次主意
				next = 0.1
				st = _key_steer(c, l, h)
			if not pulled:
				gas = 1.0 if c.speed() < v0 else 0.0
		if pulled and not hand:
			gas = 1.0 if c.speed() < 15.5 else 0.0                  # 出弯先稳住 55 左右
		c.drive(_in(gas, st, hand))
		await brk()
		t += Car.TICK
		cd_ -= Car.TICK
		if a.has("trace") and roundi(t * 60.0) % 9 == 0:
			var q := l.p[h]
			out("  t%.2f 离弯%.0f 线偏%.1f 速%.0f 车头差%.0f° 侧滑%.0f° 舵%.0f 手%d 油%.0f 撞%.1f (%.0f,%.0f)" % [t, m, l.t[h].cross(Vector2(c.global_position.x - q.x, c.global_position.z - q.z)), c.vel.length() * 3.6, rad_to_deg(angle_difference(_dirs(c)[0], out_y) * side), rad_to_deg(c.slip), st, int(hand), gas, c.last_hit, c.global_position.x, c.global_position.z])
		if c.last_hit > 2.5 and cd_ <= 0.0:
			if a.has("trace"):
				var hc: KinematicCollision3D = c.hit_info
				out("  撞 %.1f 类%d %s 法向%s" % [c.last_hit, c.hit_kind, str((hc.get_collider() as Node).name) if hc and hc.get_collider() else "?", hc.get_normal() if hc else Vector3.ZERO])
			hits += 1
			cd_ = 0.5
			if hits == 1:
				var hp: Vector3 = c.hit_at if c.hit_at != Vector3.ZERO else c.global_position
				var ln := l.p[h]
				var hs := l.t[h].cross(Vector2(hp.x - ln.x, hp.z - ln.z)) * side
				out("首撞 %s %.0f %s 时机%.0f 离弯心%.0f %s偏%.1f 速%.0f %s 侧滑%.0f 撞%.1f" % [c.key, v0 * 3.6, mode, lead, m, "内侧" if hs > 0.0 else "外侧", absf(hs), c.vel.length() * 3.6, "没拉" if not pulled else ("拉着" if hand else "松了"), rad_to_deg(c.slip) * side, c.last_hit])
		if c.falls > falls:
			falls = c.falls
		if cm >= 14:                                             # 弯心往后约 30 米
			break
	return [cm >= 14 and hits == 0 and falls == 0, hits, t]

## 标准直角弯：平地上画两条互相垂直的路，路宽 7 / 8.5 / 10 米，车身四角都不出路才算过。
## 开法和真实急弯一样，时机围绕这台车自己的甩尾距离前后错开
func t_square() -> void:
	_off()
	await _flat()
	var c := race.racers[0]
	for k: String in String(a.get("kind", "swift,gale,cloud,lynx,hawk,hare")).split(","):
		c.fit(k, 0)
		c.wake()
		c.nos_on = false
		for kmh: float in [60.0, 80.0, 100.0, 120.0]:
			var reach := await _reach(c, kmh / 3.6)
			var row := ""
			for wide: float in [7.0, 8.5, 10.0]:
				for how: String in ["直接甩", "先直拉"]:
					var good := []
					for off: float in [-9.0, -7.0, -5.0, -3.0, -1.0, 1.0, 3.0, 5.0, 7.0]:
						if await _square_run(c, kmh / 3.6, reach, off, wide, how):
							good.append(off)
					row += " | 宽%.1f%s %d/9%s" % [wide, how, good.size(), "（%.0f~%.0f米）" % [good[0], good[-1]] if good.size() > 0 else ""]
			out("%s %.0f 甩尾%.0f米%s" % [c.m.name, kmh, reach, row])

func _square_run(c: Racer, v0: float, reach: float, off: float, wide: float, how: String) -> bool:
	# 沿 -z 开，路中心 x=4000；到 z=3900 右转进往 +x 的路。起点靠左（外侧）
	var hw := float(c.m.w) * 0.5
	var hl := float(c.m.len) * 0.5
	c.place(Vector3(4000 - wide * 0.5 + hw + 0.7, 60.02, 3900 + 75.0), 0.0)
	c.vel = c.forward() * v0
	c.falls = 0
	var sw := reach / (v0 * v0)
	var vt := minf(v0, 18.0)
	var lead := reach + off if how == "直接甩" else sw * vt * vt + (v0 * v0 - vt * vt) / 19.0 + off
	var hand := false
	var pulled := false
	var turned := false
	var st := 0.0
	var next := 0.0
	var t_on := 0.0
	var t := 0.0
	while t < 9.0:
		var m := c.global_position.z - 3900.0
		var d := _dirs(c)
		if not pulled and m <= lead:
			pulled = true
			hand = true
			t_on = t
		if hand:
			if not turned:
				turned = how == "直接甩" or m <= sw * c.vel.length_squared() + off
			if turned:
				next -= Car.TICK
				if next <= 0.0:
					next = 0.1
					var left := angle_difference(d[0], PI * 0.5)
					var go := angle_difference(d[1], PI * 0.5)
					st = 1.0 if left > 0.15 else (0.0 if left > -0.45 else -1.0)
					if (go < 0.55 or c.vel.length() < 8.0) and left < 0.35 and t - t_on > 0.1:
						hand = false
						next = 0.0
		if pulled and not hand:
			next -= Car.TICK
			if next <= 0.0:
				next = 0.1
				var aim := atan2(12.0, c.global_position.z - 3900.0)            # 看着出弯那条路中间十几米远
				var ang := angle_difference(lerp_angle(d[0], d[1], 0.5), aim) - c.wz * 0.16
				st = 0.0 if absf(ang) < 0.07 else signf(ang)
		c.drive(_in(1.0 if not pulled and c.speed() < v0 or pulled and (hand or c.speed() < 15.5) else 0.0, st, hand))
		await brk()
		t += Car.TICK
		var f := c.forward()
		var rt := Vector3(-f.z, 0, f.x)
		for q: Vector2 in [Vector2(-1, 1), Vector2(1, 1), Vector2(-1, -1), Vector2(1, -1)]:
			var p := c.global_position + rt * q.x * hw + f * q.y * hl - Vector3(4000, 0, 3900)
			if not (absf(p.x) <= wide * 0.5 and p.z >= -wide * 0.5 or p.x >= -wide * 0.5 and absf(p.z) <= wide * 0.5):
				return false
		if c.falls > 0:
			return false
		if c.global_position.x > 4030.0:
			return true
	return false

## 缓弯：同一段 90 度圆弧，正常刹车走线和拉手刹各自扫一遍参数，比最快用时。偏出线 4 米算没过
func t_gentle() -> void:
	_off()
	await _flat()
	var c := race.racers[0]
	for k: String in String(a.get("kind", "swift,cloud")).split(","):
		c.fit(k, 0)
		c.wake()
		c.nos_on = false
		for r: float in ([float(a.r)] if a.has("r") else [40.0, 70.0, 110.0]):
			var best := [99.0, 99.0]
			var what := ["", ""]
			for f: float in [0.90, 0.95, 1.0, 1.05]:
				for deep: float in [0.0, 8.0, 16.0, 24.0]:
					for out_: float in [6.0, 14.0, 22.0, 32.0]:
						var t := await _arc_run(c, r, f, 0.0, 0.0, false, deep, out_)
						if t < best[0]:
							best[0] = t
							what[0] = "弯速%.2f 晚刹%.0f米 早给油%.0f米" % [f, deep, out_]
			for f: float in [0.95, 1.0, 1.1, 1.2, 1.35]:
				for at: float in [-22.0, -12.0, -3.0, 6.0, 15.0]:
					for hold: float in [0.15, 0.25, 0.4, 0.6]:
						for again: bool in [false, true]:
							var t := await _arc_run(c, r, f, at, hold, again)
							if t < best[1]:
								best[1] = t
								what[1] = "入弯%.2f 位置%.0f 拉%.2f%s" % [f, at, hold, " 连拉" if again else ""]
			out("%s 半径%.0f 正常最快 %.2f 秒（%s）  手刹最快 %.2f 秒（%s）  手刹%s%.2f 秒" % [c.m.name, r, best[0], what[0], best[1], what[1], "慢" if best[1] > best[0] else "快", absf(best[1] - best[0])])

func _arc_run(c: Racer, r: float, f: float, at: float, hold: float, again: bool, deep := 0.0, out_ := 6.0) -> float:
	var mu := float(c.m.lat)
	var vn := sqrt(mu * r / maxf(0.2, 1.0 - float(c.m.down) * mu * r / 3600.0))
	var v0 := minf(vn * 1.25, float(c.m.top) * 0.95)              # 每次都从同样的车速开始
	var vt := vn * f
	c.place(Vector3(4000, 60.02, 4000 + 70.0), 0.0)
	c.vel = c.forward() * v0
	var t := 0.0
	var arc := r * PI * 0.5
	var pull := -1.0
	var n := 0
	while t < 14.0:
		var x := c.global_position.x - 4000.0
		var z := c.global_position.z - 4000.0
		var s := 0.0
		var dev := 0.0
		if z > 0.0:
			s = -z
			dev = x
		else:
			var ang := atan2(-z, r - x)
			if ang < PI * 0.5 and x < r:
				s = ang * r
				dev = r - Vector2(r - x, z).length()
			else:
				s = arc + x - r
				dev = z + r
		if absf(dev) > 4.0:
			return 99.0
		if s > arc + 80.0:
			return t
		var look := s + 3.0 + c.vel.length() * 0.30
		var g := Vector2(0, -look)
		if look > arc:
			g = Vector2(r + look - arc, -r)
		elif look > 0.0:
			g = Vector2(r - cos(look / r) * r, -sin(look / r) * r)
		var d := _dirs(c)
		var ref: float = lerp_angle(d[0], d[1], 0.5)
		var st := clampf(angle_difference(ref, atan2(g.x - x, -(g.y - z))) * 5.0, -1.0, 1.0)
		var lim := 999.0 if s > arc - out_ else (vt if s > deep else sqrt(vt * vt + 2.0 * float(c.m.brake) * 0.92 * (deep - s)))
		var v := c.vel.length()
		var hand := false
		if hold > 0.0:
			if pull < 0.0 and s >= at + n * 28.0 and (n == 0 or again and s < arc):
				pull = t
				n += 1
			if pull >= 0.0:
				hand = t - pull < hold
				if not hand:
					pull = -1.0
		c.drive(_in(clampf((lim - v) * 0.8, -1.0, 1.0), 1.0 if hand else st, hand))
		await brk()
		t += Car.TICK
	return 99.0

## 漂移里的控制：拉 0.6 秒以后，松方向 / 反打 / 换边，角度怎么变；存档再读回来重算结果一致
func t_ctl() -> void:
	_off()
	await _flat()
	var c := race.racers[0]
	for k: String in RaceCars.ORDER:
		c.fit(k, 0)
		c.wake()
		c.nos_on = false
		for what: Array in [["按住方向", 1.0, true], ["松方向", 0.0, true], ["反打", -1.0, true], ["松手刹反打", -1.0, false], ["松手刹松油门", 0.0, false]]:
			c.place(Vector3(4000, 60.02, 4300), 0.0)
			c.vel = c.forward() * 100.0 / 3.6
			var row := ""
			var worst := 0.0
			for n in 120:
				var late := n >= 36
				c.drive(_in(0.0 if what[0] == "松手刹松油门" and late else 1.0, what[1] if late else 1.0, what[2] if late else true))
				await brk()
				var d := _dirs(c)
				var sl := rad_to_deg(angle_difference(d[1], d[0]))
				if late:
					worst = minf(worst, sl)
				if n in [35, 50, 65, 80, 95, 119]:
					row += " %4.0f°" % sl
			out("%s %s：侧滑 0.6→2.0 秒%s，反向最大 %.0f°，摔车 %d" % [c.m.name, what[0], row, -worst, c.falls])
		c.falls = 0
		# 一半的时候存档，再从存档重算后一半
		var rs := RandomNumberGenerator.new()
		var bad := 0.0
		for rep in 6:
			rs.seed = rep
			c.place(Vector3(4000, 60.02, 4300), 0.0)
			c.vel = c.forward() * rs.randf_range(15.0, 50.0)
			var ins: Array[InputFrame] = []
			var st := 0.0
			var hand := false
			for n in 160:
				if n % 12 == 0:
					st = float(rs.randi_range(-1, 1))
					hand = rs.randf() < 0.55
				ins.append(_in(1.0, st, hand))
			for n in 70:
				c.drive(ins[n])
			var s := c.save_state()
			var b := StreamPeerBuffer.new()
			c.pack_own(b)
			for n in range(70, 160):
				c.drive(ins[n])
			var p1 := c.global_position
			var y1 := c.yaw
			c.load_state(s)
			for n in range(70, 160):
				c.drive(ins[n])
			bad = maxf(bad, p1.distance_to(c.global_position) + absf(angle_difference(y1, c.yaw)))
			b.seek(0)
			c.load_state(Racer.unpack_own(b))
			for n in range(70, 160):
				c.drive(ins[n])
			bad = maxf(bad, p1.distance_to(c.global_position) + absf(angle_difference(y1, c.yaw)))
		ok(bad < 0.01, "%s 存档重算一致（最大差 %.4f）" % [c.m.name, bad])

# ---------------- 冲线以后 ----------------
## 把所有车放到终点前 from 米，跑完最后一段，再看自动驾驶 secs 秒
func _near_end(from: float, only := -1) -> void:
	var ln := race.track.line
	var g: Dictionary = race.track.gate(race.track.gates() - 1)
	from = minf(from, (race.track.gate_s(race.track.gates() - 1) - race.track.gate_s(race.track.gates() - 2)) - 50.0)
	var k := 0
	for r in race.rows:
		if only >= 0 and r.c != only:
			continue
		var at := ln.ix(int(g.i) - roundi((from + k * 14.0) / RaceTrack.STEP))
		var c := race.racer(r)
		var q := ln.side(at, 0.0)
		q.y = race._floor(q) + 0.02
		c.place(q, ln.yaw_at(at))
		c.vel = c.forward() * 18.0
		r.last = c.global_position
		r.lap = race.laps
		r.next = race.track.gates() - 1
		r.hint = at
		if r.ai:
			r.ai.place()
		k += 1

func _snap_result() -> String:
	var s := ""
	for r in race.order:
		if r.fin >= 0.0 or r.out != "":
			s += "%s:%d:%.4f:%s:%d:%d:%d:%.4f;" % [r.name, r.place, r.fin, r.out, r.resets, r.hits, r.falls, r.best]
	return s

func t_after() -> void:
	var secs := float(a.get("secs", "95"))
	var from := float(a.get("from", "260"))
	race.auto_drive = true
	race.log_on = true
	race.picks[1][0] = a.get("me", "swift")
	if a.has("kind"):
		race.test_ai = {"kind": a.kind}
	race.host_start()
	while race.state != Race.RUN:
		await ticks(1)
	if from > 0.0:
		_near_end(from)
	var me := race.my_row()
	var c := race.racer(me)
	var t := 0.0
	while me.fin < 0.0 and t < 600.0:
		await ticks(1)
		t += Car.TICK
	ok(me.fin >= 0.0 and race.pilot != null, "冲线后自动驾驶接手")
	if race.pilot == null:
		return
	var orb := w.cam.orb
	orb.test = true
	var big := 0.0
	w.cam.global_position = c.global_position - c.forward() * 6.0 + Vector3(0, 2, 0)
	w.cam.look_at(c.global_position)
	var v0 := c.vel.length()
	var yaw0 := c.yaw
	var worst := 0.0
	var slow := 0.0
	var slow_max := 0.0
	var dist := 0.0
	var top := 0.0
	var lost := 0
	var over := 0
	var over_npc := 0
	var jump := 0.0
	var steer_j := 0.0
	var was_p := c.global_position
	var was_c := Vector3.INF
	var was_s := c.sn
	var kept := ""
	var all_t := -1.0
	var lines := {}
	var secs_done := 0.0
	var res0 := {}
	var turn_to := 0.0
	var turn_d := 1.0
	var turn_n := 0
	var lims := []
	var bot_slow := {}
	for r in race.rows:
		res0[r.c] = 0
		bot_slow[r.c] = 0.0
	while secs_done < secs:
		await ticks(1)
		secs_done += Car.TICK
		var v := c.vel.length()
		var a_ := (v - v0) / Car.TICK
		if v0 - v > 2.5:
			out("撞 %.1f 秒 (%.0f,%.0f) %.0f→%.0f km/h 偏 %.1f 想 %.1f" % [secs_done, c.global_position.x, c.global_position.z, v0 * 3.6, v * 3.6, race.pilot.lat_now, race.pilot.want_off])
		if secs_done < 4.0:
			worst = minf(worst, a_)
			steer_j = maxf(steer_j, absf(c.sn - was_s) / Car.TICK)
		was_s = c.sn
		v0 = v
		var step := c.global_position.distance_to(was_p)
		dist += step
		jump = maxf(jump, step - v * Car.TICK)
		was_p = c.global_position
		top = maxf(top, v)
		slow = slow + Car.TICK if v < 1.0 else 0.0
		slow_max = maxf(slow_max, slow)
		if a.has("trace") and ((secs_done < 5.0 and not a.has("t0") or a.has("t0") and secs_done > float(a.t0) and secs_done < float(a.t0) + 5.0) and fmod(secs_done, 0.25) < Car.TICK or slow > 2.0 and fmod(slow, 2.0) < Car.TICK):
			var nb := ""
			for o in w.cars:
				if o != c and o.global_position.distance_to(c.global_position) < 14.0:
					var q := c.to_local(o.global_position)
					nb += " %s(前%.1f 右%.1f %.0fkm/h%s)" % ["赛车" if o is Racer else "车流", -q.z, q.x, o.speed() * 3.6, " 限%.1f" % race.row_of((o as Racer).id - race.racers[0].id).ai.cap_v if o is Racer and race.row_of((o as Racer).id - race.racers[0].id).ai else ""]
			for n in w.npcs.list:
				if n.pos.distance_to(c.global_position) < 9.0:
					var q := c.to_local(n.pos)
					nb += " 人(前%.1f 右%.1f)" % [-q.z, q.x]
			var pl := race.pilot
			out("%.2f秒 (%.0f,%.0f) 速 %.0f 线速 %.0f 硬 %.0f 限 %.1f 油 %.2f 向 %.2f 偏 %.1f 想 %.1f 点%d%s" % [secs_done, c.global_position.x, c.global_position.z, v * 3.6, pl.prof[pl.i] * 3.6, pl.hard[pl.i] * 3.6, minf(pl.cap_v, 99.0), pl.thr_o, pl.st_o, pl.lat_now, pl.want_off, pl.i, nb])
		lines[race.pilot.line.n] = true
		for o in w.cars:                                            # 和车流叠在一起的步数
			if o != c and not o is Racer and absf(o.global_position.y - c.global_position.y) < 1.5:
				var d := o.global_transform.affine_inverse() * c.global_position
				if absf(d.x) < float(o.spec.w) * 0.5 + float(c.m.w) * 0.3 and absf(d.z) < float(o.spec.len) * 0.5 + float(c.m.len) * 0.3:
					over += 1
		for r in race.rows:
			if r.fin >= 0.0 and r != me and race.racer(r).active:
				bot_slow[r.c] = bot_slow[r.c] + Car.TICK if race.racer(r).vel.length() < 1.0 else maxf(0.0, float(bot_slow[r.c]) - Car.TICK * 4.0)
				res0[r.c] = maxf(res0[r.c], bot_slow[r.c])
		w.cam.update(Car.TICK, w.me, c)
		var cp := w.cam.global_position
		if was_c != Vector3.INF:
			var rel := (cp - c.global_position)
			big = maxf(big, (rel - was_c).length())
			if (rel - was_c).length() > 0.25:
				lost += 1
				if a.has("trace"):
					out("镜头跳 %.2f 米 在 %.1f 秒 车(%.0f,%.0f) 限 %.2f 角 %.0f°" % [(rel - was_c).length(), secs_done, c.global_position.x, c.global_position.z, orb.lim, rad_to_deg(orb.ang)])
		was_c = cp - c.global_position
		if turn_to == 0.0 or (orb.lim - turn_to) * turn_d > 0.0:       # 远近来回：反过来走超过 30 厘米算一次
			turn_to = orb.lim
		elif absf(orb.lim - turn_to) > 0.3:
			turn_to = orb.lim
			turn_d = -turn_d
			turn_n += 1
		if fmod(secs_done, 1.0) < Car.TICK:
			lims.append(roundf(orb.lim * 10.0) / 10.0)
		if race.state == Race.DONE and all_t < 0.0:
			all_t = secs_done
			kept = _snap_result()
	var mine := "%s 名次%d 用时%.3f" % [me.name, me.place, me.fin]
	for s in race.log_lines:
		out("卡住 " + s)
	out("结果 %s|%s|自动驾驶 %.0f 秒 %.2f 公里 平均 %.0f 最快 %.0f|卡住 %d 重置 %d 最久停 %.1f 秒|头 4 秒最大减速 %.1f 方向最快 %.1f/秒 瞬移 %.2f 米|和车流重叠 %d 步|换线 %d|%s" % [race.track.name, me.kind, secs, dist / 1000.0, dist / secs * 3.6, top * 3.6, race.pilot.stucks, c.after_resets, slow_max, -worst, steer_j, jump, over, lines.size() - 1, mine])
	out("镜头碰到 %s" % orb.who)
	out("镜头 转 %.1f 圈 平均 %.1f 米 最近 %.1f|在东西里 %d 帧|隔着东西 %d 帧|临时躲开 %d 帧|钻进别的车 %d 帧|远近来回 %d 次|一帧动 25 厘米以上 %d 次 最多 %.2f 米 / 共 %d 帧|每秒距离 %s" % [orb.turns, orb.sum[1] / orb.sum[0], orb.sum[2], orb.bad, orb.hide_n, orb.cut_n, orb.hit_car, turn_n, lost, big, orb.sum[0], lims])
	var bs := ""
	for r in race.rows:
		if r != me:
			bs += "%s(%s) %s 重置%d 停%.0f秒  " % [r.name, r.kind, "%.1f" % r.fin if r.fin >= 0.0 else r.out, race.racer(r).after_resets, res0[r.c]]
	out("电脑 " + bs)
	ok(kept != "" and kept == _snap_result(), "全部结束以后成绩没再变（%.0f 秒时结束）" % all_t)
	ok(slow_max < 6.0 and c.after_resets <= 1, "没有停住")
	ok(dist > secs * 6.0, "一直在往前开")

# ---------------- 电台 ----------------
## 要加 --radio，不要加 --fixed-fps（曲子按真实时间放）。没有人耳：只看播放进度、音量数值、总线电平
func secs(t: float) -> void:
	await get_tree().create_timer(t, true, false, true).timeout

func _level() -> float:
	var b := AudioServer.get_bus_index("Music")
	return maxf(AudioServer.get_bus_peak_volume_left_db(b, 0), AudioServer.get_bus_peak_volume_right_db(b, 0))

## t 秒里的最高电平，和两帧之间电平最长的空档
func _hear(t: float) -> Array:
	var top := -200.0
	var gap := 0.0
	var gmax := 0.0
	var t0 := Time.get_ticks_usec()
	var was := t0
	while Time.get_ticks_usec() - t0 < t * 1e6:
		await get_tree().process_frame
		var n := Time.get_ticks_usec()
		var l := _level()
		top = maxf(top, l)
		gap = gap + (n - was) / 1e6 if l < -50.0 else 0.0
		gmax = maxf(gmax, gap)
		was = n
	return [top, gmax]

func t_radio() -> void:
	var R := Radio
	R.log_on = true
	Settings.music = {"vol": 0.7, "station": 0, "last": 0, "shuffle": false, "one": false, "menu": true}
	R.apply_volume()
	R.tune(0)
	await secs(1.6)
	ok(R.position() > 0.5 and _level() > -50.0, "赛前页里在放：%s 第 %.1f 秒 电平 %.1f dB" % [R.title, R.position(), _level()])
	race.host_start()
	var low := 0.0
	var lows := []
	while race.state != Race.RUN:
		await get_tree().process_frame
		race.show(0.0, 0.0, 0.0)                                 # 没有窗口时世界不画，这里替它走一步
		low = minf(low, R.duck_now)
	await secs(0.3)
	low = minf(low, R.duck_now)
	ok(R.racing, "进了比赛")
	out("倒数时压低 %.1f dB" % low)
	await secs(3.0)
	ok(absf(R.duck_now) < 0.1, "发车以后音量回来了")
	# 逐台换
	var seen := []
	for k in R.stations.size() + 1:
		R.step(1)
		var h: Array = await _hear(1.8)
		seen.append("%s/%s 电平 %.1f 空档 %.2f" % [R.st().get("name", "关闭"), R.title, h[0], h[1]])
		if R.cur == R.OFF:
			await secs(0.4)
			ok(_level() < -60.0, "关闭以后没声音 %.0f" % _level())
		else:
			ok(h[0] > -45.0 and h[1] < 0.75, "换到 %s" % seen[-1])
	# 上一首下一首
	R.tune(1)
	await secs(1.0)
	var a0 := R.title
	R.skip(1)
	await secs(1.2)
	var a1 := R.title
	R.skip(-1)
	await secs(1.2)
	ok(a1 != a0 and R.title == a0, "下一首 %s，上一首回到 %s" % [a1, a0])
	# 连着猛按
	for k in 30:
		if k % 3 == 0:
			R.step(1)
		else:
			R.skip(1 if k % 2 else -1)
		await get_tree().process_frame
	R.tune(2)
	await secs(1.8)
	ok(R._loaded() and R.players.filter(func(p: AudioStreamPlayer) -> bool: return p.playing).size() == 1, "猛按 30 下以后只有一首在放：%s" % R.title)
	# 换走再回来，曲子往前走了
	var p0 := R.position()
	R.tune(3)
	await secs(3.0)
	R.tune(2)
	await secs(1.2)
	ok(R.position() > p0 + 3.0, "换走 3 秒再回来：%.1f → %.1f 秒" % [p0, R.position()])
	# 一首放完自动接下一首
	var was := R.title
	R.players[R.act].seek(R.players[R.act].stream.get_length() - 3.5)
	var h: Array = await _hear(5.5)
	ok(R.title != was and h[1] < 0.35, "放完接下一首 %s → %s，中间最长空档 %.2f 秒" % [was, R.title, h[1]])
	R.set_one(true)
	was = R.title
	R.players[R.act].seek(R.players[R.act].stream.get_length() - 2.5)
	await secs(4.0)
	ok(R.title == was and R.position() < 6.0, "单曲循环又从头放 %s %.1f 秒" % [R.title, R.position()])
	R.set_one(false)
	# 随机：一轮里每首都放到，不重复
	R.set_shuffle(true)
	var got := {}
	for k in R.stations[2].tracks.size():
		got[R.title] = true
		R.skip(1)
		await secs(0.15)
	ok(got.size() == R.stations[2].tracks.size(), "随机一轮 %d 首都不重复" % got.size())
	R.set_shuffle(false)
	# 音量分开
	Settings.volume = 0.2
	Sfx.apply_volume()
	var m0 := AudioServer.get_bus_volume_db(R.bus)
	Settings.music.vol = 0.3
	R.apply_volume()
	ok(AudioServer.get_bus_volume_db(R.bus) < m0 - 6.0 and AudioServer.get_bus_volume_db(0) > -0.1, "音乐 %.1f dB，音效 %.1f dB，互不影响" % [AudioServer.get_bus_volume_db(R.bus), AudioServer.get_bus_volume_db(AudioServer.get_bus_index("Sfx"))])
	Settings.volume = 0.8
	Settings.music.vol = 0.7
	Sfx.apply_volume()
	R.apply_volume()
	# 存下来
	R.tune(3)
	Settings.music = {}
	Settings.load_cfg()
	ok(int(Settings.music.station) == 3 and absf(float(Settings.music.vol) - 0.7) < 0.01, "电台和音量记住了：%s" % Settings.music)
	# 菜单里不放
	Settings.music.menu = false
	R.set_racing(false)
	R.preview = false
	await secs(1.2)
	ok(_level() < -60.0 and R.players[R.act].stream_paused, "设成菜单里不放：停在原处")
	R.set_racing(true)
	await secs(1.2)
	ok(_level() > -45.0, "进比赛又接着放")
	for l in R.logs.slice(0, 12):
		out(l)

## --files=目录：把里面的文件当成玩家放进来的
func t_mine() -> void:
	var R := Radio
	R.log_on = true
	while R.scanning():
		await get_tree().process_frame
	ok(R.stations[R.mine()].tracks.is_empty() and R.msg.contains("还没有歌"), "空文件夹：%s" % R.msg)
	R.tune(R.mine())
	await secs(0.5)
	ok(R.title.contains("还没有歌"), "空文件夹时选它，提示：%s" % R.title)
	R.step(1)
	ok(R.cur != R.mine(), "换台键跳过空的“我的音乐”")
	var src: String = a.files
	DirAccess.make_dir_recursive_absolute(R.folder() + "/子文件夹")
	for f in DirAccess.get_files_at(src):
		DirAccess.copy_absolute(src + "/" + f, R.folder() + ("/子文件夹/" if f.begins_with("子_") else "/") + f)
	var worst := 0.0
	R.scan()
	var t0 := Time.get_ticks_usec()
	while R.scanning():
		await get_tree().process_frame
		var n := Time.get_ticks_usec()
		worst = maxf(worst, (n - t0) / 1000.0)
		t0 = n
	var tr: Array = R.stations[R.mine()].tracks
	ok(tr.size() == int(a.get("want", "0")), "%s，读的时候最慢一帧 %.1f 毫秒" % [R.msg, worst])
	for t: Dictionary in tr.slice(0, 14):
		out("  %s | %s | %s" % [t.title, t.author, String(t.f).get_file()])
	R.set_racing(true)
	for i in tr.size() if tr.size() < 30 else 3:
		R.pick(R.mine(), i)
		worst = 0.0
		t0 = Time.get_ticks_usec()
		var s0 := t0
		var top := -200.0
		while Time.get_ticks_usec() - s0 < 1.7e6:
			await get_tree().process_frame
			var n := Time.get_ticks_usec()
			worst = maxf(worst, (n - t0) / 1000.0)
			top = maxf(top, _level())
			t0 = n
		out("  点 %s → 放的是 %s，标坏 %s，补偿 %.1f dB，电平 %.1f，最慢一帧 %.0f 毫秒" % [String(tr[i].f).get_file(), R.title, tr[i].get("bad", false), R.gain[R.act], top, worst])
	var good := tr.filter(func(t: Dictionary) -> bool: return not t.get("bad", false)).size()
	ok(tr.size() > 30 or good == int(a.get("good", "0")), "能放的 %d 首，坏的 %d 首" % [good, tr.size() - good])
	ok(_level() > -45.0, "最后还在放 %s" % R.title)

# ---------------- 联机 ----------------
var pilot: RaceAI
var _pr: Race.Row
func _pilot(f: InputFrame) -> void:
	f.set_move(Vector2.ZERO, 0.0)
	var r := race.my_row() if race else null
	if r == null or race.state == Race.LOBBY or not race.racer(r).active:
		return
	var st := fposmod(w.clock - race.go_t - SMASH0, SMASH1) if a.has("smash") and race.state == Race.RUN and w.clock - race.go_t > SMASH0 else 9.0
	if st < 1.8:                                                  # 刚被摆好：直着踩到底
		f.set_move(Vector2(0, 1) if st < 1.2 else Vector2.ZERO, 0.0)
		return
	if race.pilot:                                                # 冲线以后走玩家的那条路：游戏自己的自动驾驶
		race.sample(f, false)
		return
	if r != _pr:
		_pr = r
		r.level = int(a.get("level", "3"))
		pilot = RaceAI.new()
		pilot.setup(race, r, int(a.get("seed", "7")))
		r.level = -1
	if race.state == Race.GRID:
		f.my = 127 if a.has("early") else 0
		f.btn = InputFrame.LOCK if race.locked(w.me.car) else 0
		return
	var g := pilot.step(Car.TICK)
	f.mx = g.mx
	f.my = g.my if r.fin < 0.0 else -60
	f.btn = g.btn

func _until(c: Callable, sec: float, what: String) -> bool:
	var end := Time.get_ticks_msec() + int(sec * 1000.0)
	while Time.get_ticks_msec() < end:
		if c.call():
			return true
		await get_tree().physics_frame
	ok(false, "等到 " + what)
	return false

func t_net() -> void:
	Net.game = "race"
	var gone := [""]
	var began := Time.get_ticks_msec()
	Net.ended.connect(func(m: String) -> void:
		gone[0] = "断开：" + m
		out("%.1f 秒 断开：%s" % [(Time.get_ticks_msec() - began) / 1000.0, m]))
	Net.entered.connect(func() -> void:
		if a.has("stall"):
			OS.delay_msec(int(a.stall))                          # 装作电脑慢，载入地图时卡这么久
		out("%.1f 秒 地图载入完（开始加入算起）" % ((Time.get_ticks_msec() - began) / 1000.0)))
	var host: bool = a.role == "host"
	Settings.player_name = a.get("name", "玩家")
	if host:
		var e := Net.host(int(a.port))
		ok(e == "", "建房 " + e)
	else:
		await get_tree().create_timer(float(a.get("late", "0.5"))).timeout
		if a.has("via"):
			if not await _join_ui(a.via):
				return
		else:
			var e := Net.join("127.0.0.1", int(a.port))
			ok(e == "", "加入 " + e)
	if not await _until(func() -> bool: return main.world != null and main.world.me != null and main.world.race != null, 40.0, "进入房间"):
		return
	out("%.1f 秒 进了房间" % ((Time.get_ticks_msec() - began) / 1000.0))
	if a.has("enter"):                                             # 只看进不进得去，再待几秒看会不会掉
		if a.has("die"):                                               # 客人：待几秒后进程直接没了，不打招呼
			await get_tree().create_timer(float(a.die)).timeout
			OS.kill(OS.get_process_id())
		if a.has("lost"):                                              # 房主看着：客户端突然没了，多久从名单里去掉
			await _until(func() -> bool: return Net.roster.size() == 2, 30.0, "客人进来")
			var came := Time.get_ticks_msec()
			if await _until(func() -> bool: return Net.roster.size() == 1, 40.0, "客人没了"):
				out("客人进来 %.1f 秒后从名单里去掉了" % ((Time.get_ticks_msec() - came) / 1000.0))
			await get_tree().create_timer(float(a.get("stay", "0"))).timeout
			ok(main.world != null and Net.mode == Net.Mode.HOST, "客人没了以后房间还开着")
			Net.leave()                                                 # 像玩家那样先回主菜单再退出
			await get_tree().create_timer(1.0).timeout
			return
		await get_tree().create_timer(float(a.enter)).timeout
		ok(main.world != null and gone[0] == "" and Net.roster.size() == int(a.want), "进房后没有掉线，房里 %d 人" % Net.roster.size())
		return
	w = main.world
	race = w.race
	w.input_override = _pilot
	Net.act("race", ["pick", a.get("kind", "swift"), int(a.get("color", "0"))])
	if host:
		race.rs.seed = int(a.get("seed", "7"))
		Net.act("race", ["rule", {"track": a.get("track", "ring"), "laps": int(a.get("laps", "1")), "ai": int(a.get("n", "2")), "level": int(a.get("level", "3")), "traffic": int(a.get("traffic", "2")), "people": true}])
	else:
		await _until(func() -> bool: return not race.picks.is_empty(), 10.0, "收到规则")
	var rounds := int(a.get("rounds", "1"))
	for n in rounds:
		if host:
			if n == 0:
				if not await _until(func() -> bool: return w.players.size() >= int(a.want) and race.waiting().is_empty(), 60.0, "所有人准备好"):
					return
				Net.act("race", ["start"])
			else:
				await get_tree().create_timer(3.0).timeout
				Net.act("race", ["again"])
		elif n == 0 and race.state == Race.LOBBY:
			await get_tree().create_timer(1.0).timeout
			Net.act("race", ["ready", true])
		if not await _until(func() -> bool: return race == null or gone[0] != "" or race.state == Race.GRID or race.state == Race.RUN, 90.0, "发车"):
			return
		if a.has("drivercheck"):
			var grid := []
			for bot in race.rows:
				if bot.level >= 0:
					grid.append([bot.c, bot.level, bot.style, bot.kind])
			out("GRID " + JSON.stringify(grid))
			ok(race.rules.level == 4 and grid.size() == 2 and grid[0][1] == 4 and grid[1][1] == 4 and grid[0][2] != grid[1][2] and grid[0][2] >= 0 and grid[1][2] >= 0, "Ultra 与两位电脑车手风格一致")
		if host and a.has("near"):                                   # 房主的车放到终点前：先冲线，看会不会碍着还在比的人
			while race.state != Race.RUN:
				await get_tree().physics_frame
			_near_end(float(a.near), race.my_row().c)
		if a.has("ghost"):
			var ga := RaceGhost.pick("race")
			ga.on = true
			ga.who = "mine"
			race.ghost.load_pick()
			out("第 %d 局开始：影子 %s %s" % [n + 1, race.ghost.kind, race.ghost.pick_why])
		w.dbg.fix = 0
		w.dbg.fix_max = 0.0
		var moved := 0.0
		var from := race.racer(race.my_row()).global_position if race.my_row() else Vector3.ZERO
		var far := 0.0
		var t0 := Time.get_ticks_msec()
		var did := false
		var early := 0.0
		var near_ := 999.0
		var seen_ := -1
		if a.has("smash"):
			_smash(host)
		while gone[0] == "" and is_instance_valid(race) and race.state != Race.DONE and Time.get_ticks_msec() - t0 < 1000 * int(a.get("lim", "400")):
			await get_tree().physics_frame
			if a.has("smash") and is_instance_valid(race) and race.state == Race.RUN:   # 每 4 秒记一次哪些东西不在原位，各端拿来对
				var k := floori((w.clock - race.go_t - SMASH0 + 0.3) / SMASH1)
				if k > seen_:
					seen_ = k
					var d := {}
					for q: Array in w.props.dump():
						var x: Transform3D = q[1 + 1]
						d[str(q[0])] = [w.props.name_of(q[0]), q[1], snappedf(x.origin.x, 0.01), snappedf(x.origin.z, 0.01), snappedf(rad_to_deg(x.basis.get_euler().y), 0.1), 1 if w.props.live.has(q[0]) and (w.props.live[q[0]].body == null or w.props.live[q[0]].body.sleeping) else 0]
					out("SAME %d %s" % [k, JSON.stringify(d)])
					if k >= SMASHN + 5:
						break
			if gone[0] != "" or not is_instance_valid(race):
				break
			var r := race.my_row()
			if r and race.state == Race.GRID:
				moved = maxf(moved, race.racer(r).global_position.distance_to(from))
			var mine := race.my_row()
			if mine and mine.fin >= 0.0 and race.pilot:               # 我先冲线了：有没有碰着还在比的
				early += Car.TICK
				if a.has("out") and int(early / Car.TICK) == 360:
					await shot("early%d" % n)
				var me := race.racer(mine)
				for q in race.rows:
					if q.fin < 0.0 and q.out == "" and race.racer(q).active:
						var d := me.global_position.distance_to(race.racer(q).global_position)
						near_ = minf(near_, d)
			for q in race.rows:                               # 别人的车有没有瞬移
				var c := race.racer(q)
				if c.active and c.has_meta("was"):
					var d := (c.global_position - (c.get_meta("was") as Vector3)).length()
					if d > 6.0:
						far += 1.0
						if far < 12.0 or int(far) % 60 == 0:
							out("跳 %.2f 秒 %s 我的%s %.1f 米 (%.0f,%.0f,%.0f)→(%.0f,%.0f,%.0f) 比完%s" % [w.clock - race.go_t, q.name, q == race.my_row(), d, (c.get_meta("was") as Vector3).x, (c.get_meta("was") as Vector3).y, (c.get_meta("was") as Vector3).z, c.global_position.x, c.global_position.y, c.global_position.z, c.after])
				c.set_meta("was", c.global_position)
			var since := w.clock - race.go_t
			if a.has("leave") and since > float(a.leave) and n == 0:
				out("我退出 %.1f" % since)
				Net.leave()
				await get_tree().create_timer(1.0).timeout
				return
			if a.has("reset") and since > float(a.reset) and not did:
				did = true
				Net.act("race", ["reset"])
		if a.has("smash") and gone[0] == "":
			out("STAT %d %s" % [n, JSON.stringify({"纠正次数": w.dbg.fix, "最大纠正": snappedf(w.dbg.fix_max, 0.01)})])
			ok(seen_ >= SMASHN + 5, "撞完 %d 次，对账到最后" % SMASHN)
			await get_tree().create_timer(4.0 if host else 1.0).timeout
			Net.leave()
			return
		if gone[0] != "":
			out("RESULT %d 房间没了 %s" % [n, gone[0]])
			ok(a.has("hostleaves"), "房间关闭 " + gone[0])
			return
		await get_tree().create_timer(1.0).timeout                  # 等最后一份成绩
		var res := []
		for q in race.order:
			res.append([q.name, q.kind, q.place, snappedf(q.fin, 0.01), snappedf(q.best, 0.01), q.lap, q.next, q.out, q.resets])
		out("RESULT %d %s" % [n, JSON.stringify(res)])
		out("STAT %d %s" % [n, JSON.stringify({"倒数时挪了": snappedf(moved, 0.01), "纠正次数": w.dbg.fix, "最大纠正": snappedf(w.dbg.fix_max, 0.01), "瞬移": far, "先冲线后自己开了": snappedf(early, 0.1), "离还在比的最近": snappedf(near_, 0.1), "rtt": Net.rtt(), "迟到快照": w.dbg.late, "快照字节": w.dbg.snap_bytes, "车流": w.cars.filter(func(c: Car) -> bool: return c.ai and c.visible).size()})])
		ok(race.state == Race.DONE, "第 %d 局结束" % (n + 1))
		if a.has("ghost"):
			GhostFile.flush()
			var mine := race.my_row()
			var gl := GhostFile.list(race.track, race.laps)
			for q in race.rows:
				var hs: Array = _hid.get(q.name, [])
				var late := hs.filter(func(x: float) -> bool: return q.fin >= 0.0 and x >= q.fin - 0.2)
				out("%s 比赛中有 %d 帧没画（重置闪烁），冲线前 0.2 秒起 %d 帧 %s" % [q.name, hs.size(), late.size(), late.slice(0, 6)])
				ok(late.is_empty(), "%s 冲线以后一帧也没闪" % q.name)
			_hid.clear()
			out("影子：%s｜本机有 %s｜文件 %s｜时刻挪了 %.0f 毫秒｜记了 %d 点" % [race.ghost.said, gl, DirAccess.get_files_at(GhostFile.dir()), (1.0 - race.ghost.trim_k) * mine.fin * 1000.0, race.ghost.rec_n])
			ok(gl.keys() == [mine.kind] and gl[mine.kind].ok and float(gl[mine.kind].t) <= mine.fin + 0.01, "只有自己这辆车的影子，用时对得上")
			if a.has("out"):
				await _flick("自己%d" % n, 60, "me")
				for q in race.rows:
					if q != mine and race.racer(q).active and w.cam.global_position.distance_to(race.racer(q).view.global_position) < 120.0:
						var hid := 0
						for z in 120:
							await get_tree().process_frame
							if not race.racer(q).view.tilt.is_visible_in_tree():
								hid += 1
						out("%s（%s）冲线后 120 帧里不见了 %d 帧" % [q.name, "电脑" if q.level >= 0 else "玩家", hid])
		if a.has("after"):
			await _after_net(n, float(a.after))
	if host:
		await get_tree().create_timer(4.0).timeout
	Net.leave()

const SMASH0 := 5.0                    ## 出发后多久开始撞、隔多久撞一次、撞几次
const SMASH1 := 4.0
const SMASHN := 15

## 联机对账：房主轮流把每个人的车摆到树、停着的车、杆子前面三十来米，直着撞过去
func _smash(host: bool) -> void:
	for n in SMASHN:
		while is_instance_valid(race) and race != null and (race.state != Race.RUN or w.clock - race.go_t < SMASH0 + n * SMASH1):
			await get_tree().physics_frame
		if not is_instance_valid(race) or race == null:
			return
		if not host:
			continue
		var k: String = ["sapling", "parked", "treelet", "大树", "signp"][n % 5]
		var r: Race.Row = race.rows[(n + n / 5) % race.rows.size()]
		var q := _spot(k, n * 3 + 1, 30.0)
		if q.is_empty():
			out("SMASH %d 找不到能撞的 %s" % [n, k])
			continue
		var c := race.racer(r)
		_put(c, q[0], q[1])
		c.ghost_t = 0.0
		c.vel = c.forward() * [32.0, 50.0, 24.0, 40.0][n % 4]
		out("SMASH %d %s 的%s %.0f km/h 撞 %s #%s" % [n, r.name, RaceCars.LIST[r.kind].name, c.vel.length() * 3.6, k, q[2]])

## 全部比完以后接着看 t 秒：自己的车在不在开、和房主差多少、成绩变没变
func _after_net(n: int, t: float) -> void:
	var r := race.my_row()
	var c := race.racer(r)
	var kept := _snap_result()
	var was := c.global_position
	var run := 0.0
	var slow := 0.0
	var worst := 0.0
	w.dbg.fix = 0
	w.dbg.fix_max = 0.0
	var end := Time.get_ticks_msec() + int(t * 1000.0)
	if a.has("out"):
		await get_tree().create_timer(6.0).timeout
		await shot("lan%d" % n)
	while Time.get_ticks_msec() < end and race and race.state == Race.DONE:
		await get_tree().physics_frame
		run += c.global_position.distance_to(was)
		was = c.global_position
		slow = slow + Car.TICK if c.vel.length() < 1.0 else 0.0
		worst = maxf(worst, slow)
	out("STAT %d %s" % [n, JSON.stringify({"冲线后开了米": roundi(run), "最久停": snappedf(worst, 0.1), "放回": c.after_resets, "纠正次数": w.dbg.fix, "最大纠正": snappedf(w.dbg.fix_max, 0.01)})])
	ok(race.pilot != null and w.cam.orb.on, "自动驾驶和环绕镜头都开着")
	ok(run > t * 6.0 and worst < 6.0, "第 %d 局后一直在开 %.0f 米" % [n + 1, run])
	ok(kept == _snap_result(), "成绩没再变")

# ---------------- 连开几局 ----------------
func t_rounds() -> void:
	race.auto_drive = true
	var cars := ["swift", "hawk", "cloud", "hare", "gale"]
	var tr := ["ring", "tour", "lakes", "alley", "north"]
	for n in 5:
		race.picks[1][0] = cars[n]
		race.rules.track = tr[n]
		if n % 2 == 0:
			race.host_start()                                       # 再来一局
		else:
			race.host_lobby()                                       # 换赛道
			await ticks(20)
			ok(race.pilot == null and not w.cam.orb.on and w.cam.h_offset == 0.0 and race.racers.all(func(c: Racer) -> bool: return not c.after), "第 %d 局前：回赛前页，都交还了" % (n + 1))
			race.on_event(["rules", race.rules, race.picks])
			race.host_start()
		await ticks(5)
		var c := race.racer(race.my_row())
		ok(race.state == Race.GRID and race.pilot == null and not w.cam.orb.on and not c.after and c.ghost_t < 900.0 and c.after_resets == 0, "第 %d 局 %s %s：发车前控制权在玩家手里" % [n + 1, race.track.name, c.m.name])
		while race.state != Race.RUN:
			await ticks(1)
		ok(c.collision_layer == 4, "赛车之间会碰撞")
		_near_end(200.0)
		var t := 0.0
		while race.state != Race.DONE and t < 90.0:
			await ticks(1)
			t += Car.TICK
		ok(race.state == Race.DONE and race.pilot != null and w.cam.orb.on, "比完，自动驾驶接手")
		var p := c.global_position
		var d := 0.0
		for k in 600:
			await ticks(1)
			d += c.global_position.distance_to(p)
			p = c.global_position
			w.cam.update(Car.TICK, w.me, c)
		ok(d > 60.0 and w.cam.orb.turns > 0.3, "开了 %.0f 米，镜头转了 %.1f 圈" % [d, w.cam.orb.turns])
	# 手动控制回来了没有
	race.auto_drive = false
	race.host_start()
	while race.state != Race.RUN:
		await ticks(1)
	Input.action_press("fwd")
	await ticks(120)
	Input.action_release("fwd")
	ok(race.racer(race.my_row()).vel.length() > 8.0, "第 6 局：按油门车就走 %.0f km/h" % (race.racer(race.my_row()).vel.length() * 3.6))
	Net.leave()
	await ticks(30)
	ok(not RacerView.no_tags and not Radio.racing, "回主菜单以后状态复原")

func _mix(t: float, what: String) -> void:
	var caps := {}
	for n: String in ["Music", "Sfx", "Master"]:
		var e := AudioEffectCapture.new()
		e.buffer_length = t + 1.0
		AudioServer.add_bus_effect(AudioServer.get_bus_index(n), e)
		caps[n] = e
	var g := {"Music": 0.0, "Sfx": 0.0, "Master": 0.0}             # 效果器在推子前面，推子（含倒数时压低）另外按能量平均
	var k := 0
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < t * 1000.0:
		await get_tree().process_frame
		k += 1
		for n: String in g:
			g[n] += pow(db_to_linear(AudioServer.get_bus_volume_db(AudioServer.get_bus_index(n))), 2.0)
	var s := ""
	var rms := {}
	for n: String in caps:
		var e: AudioEffectCapture = caps[n]
		var b := e.get_buffer(e.get_frames_available())
		var sum := 0.0
		var top := 0.0
		var clip := 0
		for x in b:
			sum += x.length_squared() * 0.5
			top = maxf(top, maxf(absf(x.x), absf(x.y)))
			if maxf(absf(x.x), absf(x.y)) > 0.999:
				clip += 1
		var fd := linear_to_db(sqrt(float(g[n]) / maxi(1, k)))
		rms[n] = linear_to_db(sqrt(sum / maxi(1, b.size())) + 1e-6) + fd
		s += "%s 有效值 %.1f 峰值 %.1f dB%s  " % [{"Music": "音乐", "Sfx": "音效", "Master": "总输出"}[n], rms[n], linear_to_db(top + 1e-6) + fd, " 顶到头 %d 点" % clip if clip else ""]
		var bi := AudioServer.get_bus_index(n)
		AudioServer.remove_bus_effect(bi, AudioServer.get_bus_effect_count(bi) - 1)
	out("%s：%s音效比音乐%s %.1f dB" % [what, s, "高" if rms.Sfx > rms.Music else "低", absf(float(rms.Sfx) - float(rms.Music))])

## 像玩家那样加入：list 点房间列表里的按钮，type 把地址打进输入框点“加入”，see 只看列表不加入
func _join_ui(via: String) -> bool:
	if DisplayServer.get_name() == "headless":                       # 没有画面时正式菜单不会建，这里照样建一个，按钮是同一套
		main.menu = Menu.new()
		main.menu.main = main
		main.ui.add_child(main.menu)
		main.doll_cam = Camera3D.new()
		main.add_child(main.doll_cam)
		main._dress()
	else:
		main.show_menu("")
	var m: Menu = main.menu
	m._open_join()
	if via == "type":
		m.ip.text = "127.0.0.1:%d" % int(a.port)
		for b: Button in m.ip.get_parent().find_children("*", "Button", true, false):
			b.pressed.emit()
		ok(Net.mode == Net.Mode.CLIENT, "手输地址，点“加入”")
		return true
	if not await _until(func() -> bool: return not Net.rooms.is_empty(), 10.0, "列表里出现房间"):
		return false
	await get_tree().create_timer(0.5).timeout
	if a.has("out"):
		await shot("rooms")
	var r: Dictionary = Net.rooms.values()[0]
	for b: Button in m.list_box.find_children("*", "Button", true, false):
		out("按钮“%s” %s" % [b.text, "点不了" if b.disabled else "能点"])
		if via == "see":
			ok(b.disabled, "版本真的不同，点不了")
			return false
		ok(not b.disabled and r.ver == Net.version(), "版本相同（房主 %s，我 %s），按钮能点" % [r.ver, Net.version()])
		if b.disabled:
			return false
		b.pressed.emit()
		return true
	ok(false, "列表里没有按钮")
	return false

# ---------------- 逐帧记镜头 ----------------
var _rec: Array[PackedFloat64Array] = []
var _rec_name := ""
var _rec_k := 0
var _rec_t := 0
var _uneven := 0.0
var _mark := ""

func _flick(n: String, frames: int, who: String) -> void:
	var lum := []
	var t0 := Time.get_ticks_usec()
	var row := []
	var gone := 0
	var step := 0.0
	var was := 0.0
	for k in frames:
		await RenderingServer.frame_post_draw
		var at := race.ghost.pos if who == "ghost" else race.racer(race.my_row()).view.global_position if who == "me" else race.racers[int(who)].view.global_position
		var vw := race.ghost.car.view if who == "ghost" else race.racer(race.my_row()).view if who == "me" else race.racers[int(who)].view
		if not vw.tilt.is_visible_in_tree():
			gone += 1
		if k > 0 and who == "ghost":
			step = maxf(step, absf(race.ghost.seen - was))
		was = race.ghost.seen
		var img := get_viewport().get_texture().get_image()
		var vs := get_viewport().get_visible_rect().size
		var kx := img.get_width() / vs.x
		var d := w.cam.global_position.distance_to(at)
		var c := w.cam.unproject_position(at + Vector3(0, 0.6, 0)) * kx
		var hh := int(0.5 / d / tan(deg_to_rad(w.cam.fov) * 0.5) * img.get_height() * 0.5)      # 车身中间一块，上下一米
		var r := Rect2i(int(c.x) - hh, int(c.y) - hh, hh * 2, hh * 2).intersection(Rect2i(0, 0, img.get_width(), img.get_height()))
		if r.size.x < 8 or r.size.y < 8:
			continue
		var m := img.get_region(r)
		m.convert(Image.FORMAT_RGB8)
		while m.get_width() > 40 and m.get_height() > 40:
			m.shrink_x2()
		var s := 0.0
		for y in m.get_height():
			for x in m.get_width():
				s += m.get_pixel(x, y).get_luminance()
		lum.append(s / (m.get_width() * m.get_height()))
		if k % maxi(1, frames / 6) == 0:
			row.append(img.get_region(Rect2i(int(c.x) - hh * 2, int(c.y) - hh * 2, hh * 4, hh * 4).intersection(Rect2i(0, 0, img.get_width(), img.get_height()))))
	var worst := 0.0
	var sum := 0.0
	var big := 0
	for k in range(1, lum.size() - 1):                             # 只看“一下一下”的：这一帧和前后两帧平均的差
		var d: float = absf(lum[k] - (lum[k - 1] + lum[k + 1]) * 0.5)
		worst = maxf(worst, d)
		sum += d * d
		if d > 0.02:
			big += 1
	out("闪烁 %s %s：%d 帧 %.1f 秒，平均亮度 %.3f，一帧一跳 均方根 %.4f 最大 %.4f，超过 0.02 的 %d 帧｜车整个不见了的 %d 帧｜影子浓度一帧最多变 %.3f" % [n, who, lum.size(), (Time.get_ticks_usec() - t0) / 1e6, lum.reduce(func(x: float, y: float) -> float: return x + y, 0.0) / maxi(1, lum.size()), sqrt(sum / maxi(1, lum.size())), worst, big, gone, step])
	for i in row.size():
		row[i].save_jpg("%s_%s_%d.jpg" % [a.out, n, i], 0.9)

func _notification(what: int) -> void:                           # 窗口被人动过没有：点标题栏、关掉、切走都会让测量不准
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		out("有人点了关闭窗口")
	elif what == NOTIFICATION_WM_WINDOW_FOCUS_IN or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		out("%.1f 秒 窗口%s焦点" % [Time.get_ticks_msec() / 1000.0, "得到" if what == NOTIFICATION_WM_WINDOW_FOCUS_IN else "失去"])
var _wall := 0
func _stall() -> void:
	var n := Time.get_ticks_msec()
	if _wall > 0 and n - _wall > 700:
		out("%.1f 秒 卡住了 %.1f 秒 窗口在 %s 模式 %d" % [n / 1000.0, (n - _wall) / 1000.0, DisplayServer.window_get_position(), DisplayServer.window_get_mode()])
	_wall = n
	if a.has("freeze") and is_instance_valid(race) and race.state == Race.RUN and w.clock > race.go_t + 5.0:      # 比到一半整台电脑卡住这么久，看会不会掉线
		var ms := int(a.freeze)
		a.erase("freeze")
		OS.delay_msec(ms)

var _gcam := Vector3.ZERO
var _glag := 0.0
var _hid := {}                             ## 每辆车有哪些帧整个没画出来，按比赛时间记
func _watch_hid() -> void:
	if not a.has("ghost") or not is_instance_valid(race) or race.state == Race.LOBBY:
		return
	for q in race.rows:
		var c := race.racer(q)
		if c.active and c.view and not c.view.tilt.is_visible_in_tree():
			if not _hid.has(q.name):
				_hid[q.name] = []
			_hid[q.name].append(snappedf(w.clock - race.go_t, 0.01))

func _process(_dt: float) -> void:
	_stall()
	_watch_hid()
	if is_instance_valid(race) and is_instance_valid(race) and race.ghost and a.racetest == "look":
		race.ghost.lag = _glag
		if _gcam != Vector3.ZERO:
			var at := race.ghost.pos + Vector3(0, 0.6, 0)
			var ga := race.ghost.yaw + _gcam.y
			w.cam.global_position = at + Vector3(sin(ga) * _gcam.x, _gcam.z, cos(ga) * _gcam.x)
			w.cam.look_at(at)
			w.cam.fov = 50.0
	if _uneven > 0.0:
		OS.delay_usec(int(randf() * _uneven * 1000.0))

func _rec_on(n: String) -> void:
	_rec.clear()
	_rec_name = n
	w.prof = {"on": 0}
	_rec_k = 0
	RenderingServer.frame_pre_draw.connect(_rec_frame)
	if not _tl_on:
		_tl_on = true
		get_tree().physics_frame.connect(func() -> void: _tl("前"))              # 一帧拆成：前(等待和输入) 物理脚本 物理引擎 画面脚本 绘制
		get_tree().process_frame.connect(func() -> void: _tl("物理"))
		RenderingServer.frame_pre_draw.connect(func() -> void: _tl("画面脚本"))
		RenderingServer.frame_post_draw.connect(func() -> void: _tl("绘制"))

var _tl_on := false
var _tl_t := 0
var _tls := {}
var _sgx := {}
var _segs: Array[Dictionary] = []
var _was_prof := {}
func _tl(k: String) -> void:
	var n := Time.get_ticks_usec()
	_tls[k] = _tls.get(k, 0) + n - _tl_t
	_sgx[k] = _sgx.get(k, 0) + n - _tl_t
	_tl_t = n

func _rec_frame() -> void:
	if w == null or race == null or race.my_row() == null:
		return
	var c := race.racer(race.my_row())
	var cam := w.cam
	if c.view == null:
		return
	var at := c.view.global_position
	var mid := at + Vector3(0, float(c.m.roof) * 0.5, 0)
	var vp := get_viewport().get_visible_rect().size
	var px := cam.unproject_position(mid) / vp if not cam.is_position_behind(mid) else Vector2(-1, -1)
	var f := -cam.global_basis.z
	_rec.append(PackedFloat64Array([Time.get_ticks_usec() / 1e6, get_process_delta_time(), Engine.get_physics_interpolation_fraction(), Engine.get_physics_frames(), at.x, at.y, at.z, c.view.global_basis.get_euler().y, cam.global_position.x, cam.global_position.y, cam.global_position.z, atan2(f.x, f.z), asin(clampf(f.y, -1.0, 1.0)), cam.global_position.distance_to(mid), px.x * 1280.0, px.y * 1280.0 * vp.y / vp.x, cam.fov, 1.0 if cam.orb.on else 0.0, cam.orb.ang, cam.orb.lim, c.vel.length(), RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()), RenderingServer.viewport_get_measured_render_time_cpu(get_viewport().get_viewport_rid()), Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0, float(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_DRAW) + RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SPECIALIZATION) + RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SURFACE) + RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_MESH)), float(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))]))
	var sg := _sgx
	_sgx = {}
	for k: String in w.prof:
		if k != "on":
			sg[k] = w.prof[k] - _was_prof.get(k, 0)
	_was_prof = w.prof.duplicate()
	sg["标"] = _mark
	_segs.append(sg)
	_rec_k += 1
	if _rec_k % 300 == 0:
		var q := PackedStringArray()
		var n := Engine.get_physics_frames() - _rec_t
		_rec_t = Engine.get_physics_frames()
		for k: String in w.prof:
			if k != "on":
				q.append("%s %.2f" % [k, w.prof[k] / 1000.0 / (300.0 if k.begins_with("f") else float(n))])
		for k: String in _tls:
			q.append("[%s %.2f]" % [k, _tls[k] / 300000.0])
		_tls = {}
		q.append("焦点%s" % DisplayServer.window_is_focused())
		w.prof = {"on": 0}
		_was_prof = {}
		out("%s 每步(f 是每帧)毫秒：%s ｜整段 %.0f 步" % ["环绕" if cam.orb.on else "比赛", "  ".join(q), n])
	if _rec.size() == 1:
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)

func _rec_off() -> void:
	RenderingServer.frame_pre_draw.disconnect(_rec_frame)
	var f := FileAccess.open("%s_%s.csv" % [a.out, _rec_name], FileAccess.WRITE)
	f.store_line("t,dt,frac,pf,x,y,z,yaw,cx,cy,cz,cyaw,cpitch,dist,px,py,fov,orb,ang,lim,v,gpu,cpu,proc,phys,pipe,draws")
	for r in _rec:
		var q := PackedStringArray()
		for v in r:
			q.append("%.6f" % v)
		f.store_line(",".join(q))
	f.close()
	f = FileAccess.open("%s_%s_seg.json" % [a.out, _rec_name], FileAccess.WRITE)
	f.store_string(JSON.stringify(_segs))
	f.close()
	out("记了 %d 帧" % _rec.size())

## --racetest=ghost [--part=1..3]：影子的录、存、放。1 跑一整圈对轨迹  2 刷新、换车、换圈数、坏文件  3 重启以后还在不在
func t_ghost() -> void:
	race.auto_drive = true
	await call("_ghost%s" % a.get("part", "1"))

func _run(kind: String, laps: int, near: float, wait := 0.0) -> float:
	race.picks[1][0] = kind
	race.rules.laps = laps
	race.host_start()
	while race.state != Race.RUN:
		await ticks(1)
	if near > 0.0:
		_near_end(near, race.my_row().c)
	if wait > 0.0:
		race.auto_drive = false
		race.racer(race.my_row()).vel = Vector3.ZERO
		await ticks(int(wait / Car.TICK))
		race.auto_drive = true
	var me := race.my_row()
	var t := 0.0
	while me.fin < 0.0 and t < 60.0:
		await ticks(1)
		t += Car.TICK
	await ticks(12)
	return me.fin

func _ghost1() -> void:
	race.rules.traffic = int(a.get("traffic", "0"))
	race.picks[1][0] = a.get("me", "swift")
	var gh := race.ghost
	race.host_start()
	ok(gh.g.is_empty() and GhostFile.list(race.track, race.laps).is_empty(), "一开始没有影子")
	while race.state != Race.RUN:
		await ticks(1)
	var me := race.my_row()
	var c := race.racer(me)
	var real := []
	var t := 0.0
	var asked := false
	while me.fin < 0.0 and t < 600.0:
		await ticks(1)
		t = w.clock - race.go_t
		real.append([t, c.global_position, c.yaw, me.prog])
		if t > 15.0 and not asked:
			asked = true
			Net.act("race", ["reset"])
	await ticks(6)
	out("跑完 %.3f 秒，重置 %d 次，记了 %d 点 %d 字节" % [me.fin, me.resets, gh.rec_n, gh.rec_n * GhostFile.ROW])
	var us := Time.get_ticks_usec()
	GhostFile.flush()
	var l := GhostFile.list(race.track, race.laps)
	ok(l.has(me.kind) and l[me.kind].ok, "存下来了：%s" % str(l))
	us = Time.get_ticks_usec()
	gh.pick(race.mode).on = true
	gh.load_pick()
	out("读盘和整理 %.1f 毫秒，文件 %d 字节，看不见的时段 %s" % [(Time.get_ticks_usec() - us) / 1000.0, FileAccess.get_file_as_bytes(GhostFile.path(race.track.id, race.laps, me.kind)).size(), gh.cuts])
	if gh.g.is_empty():
		ok(false, "读得出来 " + gh.pick_why)
		return
	ok(absf(float(gh.g.t_fin) - me.fin) < 0.001, "影子的用时 %.4f，成绩 %.4f" % [gh.g.t_fin, me.fin])
	var worst := 0.0
	var worst_y := 0.0
	var at := 0.0
	var gap_w := 0.0
	for q: Array in real:
		if q[0] > me.fin:
			break
		gh.sample(q[0] * gh.trim_k)
		var near_cut := gh.cuts.any(func(v: Vector2) -> bool: return q[0] > v.x - 0.01 and q[0] < v.y + 0.01)
		var d := gh.pos.distance_to(q[1])
		if d > worst and not near_cut:
			worst = d
			at = q[0]
		if not near_cut:
			worst_y = maxf(worst_y, absf(angle_difference(gh.yaw, q[2])))
			if q[0] > 1.0 and not me.resets > 0:
				gap_w = maxf(gap_w, absf(gh._when(q[3]) - q[0]))
	ok(worst < 0.15 and worst_y < 0.03, "影子和真的那趟对得上：最多差 %.3f 米（%.1f 秒处）、%.2f 度；时刻整体挪了 %.1f 毫秒" % [worst, at, rad_to_deg(worst_y), (1.0 - gh.trim_k) * me.fin * 1000.0])
	out("自己和自己比，时间差最多 %.2f 秒" % gap_w)
	for q: Array in real:
		if absf(q[0] - at) < 0.08:
			gh.sample(q[0] * gh.trim_k)
			out("  %.3f 真 (%.2f,%.2f,%.2f) 影 (%.2f,%.2f,%.2f)" % [q[0], q[1].x, q[1].y, q[1].z, gh.pos.x, gh.pos.y, gh.pos.z])
	# 影子过终点线是几秒
	var p0 := Vector3.ZERO
	var cross := -1.0
	var k := me.fin - 1.0
	gh.sample(k)
	p0 = gh.pos
	while k < me.fin + 1.0 and cross < 0.0:
		k += 0.01
		gh.sample(k)
		var u := race.track.cross(race.track.gates() - 1, p0, gh.pos)
		if u >= 0.0:
			cross = k - 0.01 + u * 0.01
		p0 = gh.pos
	ok(absf(cross - me.fin) <= 0.05, "影子过终点线 %.3f 秒，成绩 %.3f 秒，差 %.3f" % [cross, me.fin, cross - me.fin])
	# 每一帧走得匀不匀：按 144 帧放，看速度有没有突变
	var bad := 0
	var pv := Vector3.INF
	var pp := Vector3.INF
	var n := 0
	k = 1.0
	while k < me.fin:
		gh.sample(k)
		if pp != Vector3.INF:
			var v := (gh.pos - pp) * 144.0
			if pv != Vector3.INF and v.distance_to(pv) > 1.5 and not gh.cuts.any(func(q: Vector2) -> bool: return k > q.x - 0.05 and k < q.y + 0.05):
				bad += 1
			pv = v
		pp = gh.pos
		k += 1.0 / 144.0
		n += 1
	out("每秒 144 帧放一遍：%d 帧里速度突变（一帧变 1.5 米每秒以上）%d 次" % [n, bad])
	# 再来一局：影子和我同时起跑，盖住名次、碰撞、车流的都没有
	race.picks[1][0] = me.kind
	race.host_start()
	ok(not gh.g.is_empty() and gh.kind == me.kind, "再来一局，影子自动出来 %s %s 我开 %s" % [gh.kind, gh.pick_why, race.my_row().kind])
	if gh.g.is_empty():
		return
	ok(race.rows.size() == race.order.size() and race.rows.size() == int(race.rules.ai) + 1 and w.cars.size() == int(w.cars.size()), "名次表里没有影子")
	gh.sample(0.0)
	ok(gh.pos.distance_to(race.racer(race.my_row()).global_position) < 8.0, "影子在发车区，离我 %.1f 米" % gh.pos.distance_to(race.racer(race.my_row()).global_position))
	ok(w.cars.all(func(x: Car) -> bool: return x != gh.car), "影子不在车的名单里")

func _ghost2() -> void:
	var gh := race.ghost
	var tr := race.track
	var t1 := await _run("swift", 1, 200.0, 4.0)
	GhostFile.flush()
	var l := GhostFile.list(tr, 1)
	ok(l.has("swift") and absf(l.swift.t - t1) < 0.001 and gh.said == "已经存下这趟的影子", "头一趟 %.2f 存下了" % t1)
	var t2 := await _run("swift", 1, 200.0, 8.0)
	GhostFile.flush()
	l = GhostFile.list(tr, 1)
	ok(t2 > t1 and absf(l.swift.t - t1) < 0.001 and gh.said == "", "跑慢了 %.2f，影子没换" % t2)
	var t3 := await _run("swift", 1, 200.0)
	GhostFile.flush()
	l = GhostFile.list(tr, 1)
	ok(t3 < t1 and absf(l.swift.t - t3) < 0.001 and gh.said == "影子已更新", "跑快了 %.2f，影子换了" % t3)
	ok(DirAccess.get_files_at(GhostFile.dir()).size() == 1, "只留一条，文件：%s" % str(DirAccess.get_files_at(GhostFile.dir())))
	# 旧版本留下的成绩没有影子：比它慢也要存
	Settings.bests["%s/hawk/1" % tr.id] = {"t": 1.0, "splits": []}
	race.picks[1][0] = "hawk"
	race.host_start()
	gh.pick(race.mode).on = true
	gh.load_pick()
	ok(gh.g.is_empty() and gh.pick_why.contains("夜隼"), "换车以后没有影子，写明原因：" + gh.pick_why)
	var t4 := await _run("hawk", 1, 200.0)
	GhostFile.flush()
	ok(GhostFile.list(tr, 1).has("hawk") and float(Settings.bests["%s/hawk/1" % tr.id].t) == 1.0, "旧成绩 1.00 秒更快、但没影子：这趟 %.2f 也存了影子，旧成绩还在" % t4)
	# 选哪条
	gh.pick(race.mode).who = "mine"
	gh.load_pick()
	ok(gh.kind == "hawk", "当前车型 → 夜隼")
	gh.pick(race.mode).who = "any"
	gh.load_pick()
	ok(gh.kind == ("swift" if t3 <= t4 else "hawk"), "最快的一条 → " + gh.kind)
	gh.pick(race.mode).who = "swift"
	gh.load_pick()
	ok(gh.kind == "swift", "指定轻锋")
	gh.pick(race.mode).who = "gale"
	gh.load_pick()
	ok(gh.g.is_empty() and gh.pick_why.contains("长风"), "指定没有影子的车：" + gh.pick_why)
	gh.pick(race.mode).who = "mine"
	# 关、开
	gh.load_pick()
	ok(gh.toggle() == "影子：关", "按一下关")
	race.host_start()
	ok(gh.g.is_empty(), "关着的时候开局不放影子")
	var s := gh.toggle()
	ok(s.contains("夜隼") and not gh.g.is_empty(), "比赛中再按一下就出来：" + s)
	# 圈数
	var t5 := await _run("hawk", 2, 200.0)
	GhostFile.flush()
	ok(GhostFile.list(tr, 2).has("hawk") and absf(GhostFile.list(tr, 1).hawk.t - t4) < 0.001, "换成 2 圈单独存 %.2f，1 圈的没动" % t5)
	# 放弃、没跑完不存
	race.picks[1][0] = "hare"
	race.rules.laps = 1
	race.host_start()
	while race.state != Race.RUN:
		await ticks(1)
	await ticks(200)
	race.host_lobby()
	await ticks(10)
	GhostFile.flush()
	ok(not GhostFile.list(tr, 1).has("hare"), "中途退出不存")
	# 坏文件
	var p := GhostFile.path(tr.id, 1, "swift")
	var good := FileAccess.get_file_as_bytes(p)
	race.picks[1][0] = "swift"
	race.rules.laps = 1
	race.host_start()
	var bad := {"空文件": PackedByteArray(), "截掉一半": good.slice(0, good.size() / 2), "只剩 20 字节": good.slice(0, 20), "中间改了一个字节": good.duplicate(), "尾巴少 1 字节": good.slice(0, good.size() - 1), "全是乱数据": Crypto.new().generate_random_bytes(5000), "说明里长度是假的": good.duplicate(), "别的格式版本": good.duplicate(), "赛道改过": good.get_string_from_ascii().to_ascii_buffer()}
	bad["中间改了一个字节"][good.size() - 900] ^= 0x55
	bad["说明里长度是假的"].encode_u32(6, 4000000000)
	bad["别的格式版本"].encode_u16(4, 9)
	var b := good.duplicate()
	var tv := tr.ver().to_ascii_buffer()
	for i in range(10, 400):
		if b.slice(i, i + 8) == tv:
			b[i] = 122
			break
	bad["赛道改过"] = b
	for k: String in bad:
		var f := FileAccess.open(p, FileAccess.WRITE)
		f.store_buffer(bad[k])
		f.close()
		GhostFile.forget()
		gh.load_pick()
		ok(gh.g.is_empty() and gh.pick_why != "", "%s：不用它，写“%s”" % [k, gh.pick_why])
		race.host_start()
		await ticks(5)
	var t6 := await _run("swift", 1, 200.0, 6.0)
	GhostFile.flush()
	ok(GhostFile.list(tr, 1).swift.ok and absf(GhostFile.list(tr, 1).swift.t - t6) < 0.001, "坏文件会被下一次完赛换掉 %.2f" % t6)
	DirAccess.rename_absolute(p, p + ".tmp")
	GhostFile.forget()
	ok(GhostFile.list(tr, 1).has("swift") and GhostFile.list(tr, 1).swift.ok, "换文件时断电：用写好的那份")
	Settings.save_cfg()

func _ghost3() -> void:
	var l := GhostFile.list(race.track, 1)
	ok(l.has("swift") and l.has("hawk") and GhostFile.list(race.track, 2).has("hawk"), "重启以后影子还在 %s" % str(l))
	ok(RaceGhost.pick(race.mode).who == "mine" and RaceGhost.pick(race.mode).on, "选择还记得 %s" % str(Settings.race_ui.ghost))
	race.picks[1][0] = "hawk"
	race.rules.laps = 1
	race.host_start()
	ok(race.ghost.kind == "hawk", "开局影子出来了")
	ok(float(Settings.bests["%s/hawk/1" % race.track.id].t) == 1.0, "成绩还在")

# ---------------- 撞东西：赛车和最新版普通汽车对照 ----------------
## --racetest=mech [--kinds=sapling,…] [--reps=3]。每样东西挑几处前后有空地的，五档速度正面撞上去
func _spot(k: String, skip: int, run := 13.0, tail := 9.0) -> Array:
	var P := w.props
	var sp := w.get_world_3d().direct_space_state
	var at := []
	if k == "大树":
		for i in w.trees.pos.size():
			if not P.tree_of.has(i) and w.trees.size_of(i) > 0.8:
				at.append([w.trees.pos[i], -1])
	else:
		for i in P.kind.size():
			if P.name_of(i) == k and P.st[i] == Knock.HOME:
				if k == "treelet" and absf(P.home(i).basis.y.length() - 1.0) > 0.1 or k == "sapling" and P.home(i).basis.y.length() < 0.7:
					continue
				at.append([P.pos[i], i])
	var rs := RandomNumberGenerator.new()
	rs.seed = 100 + skip
	for n in 400:
		if at.is_empty():
			break
		var q: Array = at[rs.randi() % at.size()]
		var p: Vector3 = q[0]
		if not MapData.in_bounds(p) or absf(p.y - MapData.H(p.x, p.z)) > 0.6:
			continue
		var y0 := rs.randf() * TAU
		if k == "parked":
			y0 = P.home(q[1]).basis.get_euler().y
		for s in 8:
			var d := Vector3(sin(y0 + s * TAU / 8.0), 0, cos(y0 + s * TAU / 8.0))
			var far := p + d * run
			if absf(MapData.H(far.x, far.z) - MapData.H(p.x, p.z)) > 0.5:
				continue
			var tl := 0.0 if k == "大树" else tail
			var bx := BoxShape3D.new()
			bx.size = Vector3(2.6, 0.9, run + tl - (1.0 if k == "大树" else 0.0))
			var sh := PhysicsShapeQueryParameters3D.new()
			sh.shape = bx
			sh.transform = Transform3D(Basis(Vector3.UP, atan2(d.x, d.z)), p + d * (run - tl + (1.0 if k == "大树" else 0.0)) * 0.5 + Vector3(0, 1.0, 0))
			sh.collision_mask = 1 | 4 | Knock.LAYER
			var ex: Array[RID] = []
			for c in w.cars:
				ex.append(c.get_rid())
			if q[1] >= 0:
				ex.append(P.stand[q[1]])
			sh.exclude = ex
			if sp.intersect_shape(sh, 1).is_empty():
				return [far, atan2(d.x, d.z), q[1], p]
	return []

func t_mech() -> void:
	w.traffic.set_level(0)
	w.npcs.set_off(true)
	await ticks(5)
	var base: Car = null
	for c in w.cars:
		if not c.ai and not c is Racer:
			base = c
	out("对照用的普通汽车：%s" % ("没有" if base == null else base.kind))
	var worst := {}
	for k: String in String(a.get("kinds", "treelet,sapling,大树,parked,bollard,signp,rail")).split(","):
		for v: float in [30.0, 60.0, 100.0, 150.0, 200.0]:
			var line_ := []
			for who: String in ["base", "swift", "gale", "hawk"]:
				if who == "base" and base == null:
					continue
				var got := {"n": 0, "broke": 0, "aft": 0.0, "back": 0.0, "high": 0.0, "spin": 0.0, "fell": 0, "stuck": 0, "v2": 0.0}
				for rep in int(a.get("reps", "3")):
					var q := _spot(k, rep * 7)
					if q.is_empty():
						continue
					for e: int in w.props.live.keys():
						w.props.on_home(e)
					for e: int in w.props.bent.keys():
						w.props.on_home(e)
					var c: Car = base if who == "base" else race.racers[0]
					if c is Racer:
						(c as Racer).fit(who, 0)
						(c as Racer).ghost_t = 0.0
						(c as Racer).fall_t = 0.0
						_put(c, q[0], q[1])
						(c as Racer).ghost_t = 0.0
					else:
						race.racers[0].park()
						c.place(q[0] + Vector3(0, 0.05, 0), q[1])
					c.vel = c.forward() * v / 3.6
					var hit := -1
					var y0 := c.yaw
					var f0 := c.forward()
					var hi := 0.0
					var aft := 0.0
					var low := 1e9
					for n in 200:
						if c is Racer:
							(c as Racer).drive(_in(1.0, 0.0))
						else:
							c.sim(1.0, 0.0, false)
						await ticks(1)
						var dd := absf((c.global_position - (q[3] as Vector3)).dot(f0))
						if hit < 0 and (dd < float(c.spec.len) * 0.5 + 0.7):
							hit = n
						hi = maxf(hi, c.global_position.y - MapData.H(c.global_position.x, c.global_position.z))
						if hit >= 0 and n == hit + 12:
							aft = c.vel.dot(f0)
						if hit >= 0 and n >= hit and n < hit + 12:
							low = minf(low, c.vel.dot(f0))
						if hit >= 0 and n >= hit + 12 and k != "大树" and n == hit + 40:
							break
						if hit >= 0 and n == hit + 90:
							break
					got.n += 1
					got.broke += 1 if q[2] >= 0 and w.props.st[q[2]] != Knock.HOME else 0
					got.aft += aft * 3.6
					got.back = minf(got.back, low * 3.6)
					got.high = maxf(got.high, hi)
					got.spin = maxf(got.spin, rad_to_deg(absf(angle_difference(y0, c.yaw))))
					got.fell += 1 if c is Racer and (c as Racer).fall_t > 0.0 else 0
				if got.n > 0:
					line_.append("%s 断%d/%d 撞后%.0f%s 离地%.1f 转%.0f°%s" % [RaceCars.LIST[who].name if who != "base" else "普通车", got.broke, got.n, got.aft / got.n, " 弹回%.0f" % got.back if got.back < -1.0 else "", got.high, got.spin, " 摔%d" % got.fell if got.fell else ""])
					if got.high > 1.6 or got.back < -45.0:
						worst["%s %s %.0f" % [k, who, v]] = [got.high, got.back]
			out("%s %3.0f km/h | %s" % [k, v, " | ".join(line_)])
	ok(worst.is_empty(), "没有弹飞、没有大力弹回 %s" % [worst])

## --racetest=people：开着车从路人和骑电动车的人身上撞过去，看会不会卡死、弹飞
func t_people() -> void:
	w.traffic.set_level(0)
	await ticks(30)
	var rs := RandomNumberGenerator.new()
	rs.seed = int(a.get("seed", "7"))
	var sp := w.get_world_3d().direct_space_state
	for who: String in ["swift", "gale", "hawk"]:
		for v: float in [60.0, 120.0, 200.0]:
			var n := 0
			var down := 0
			var rid := 0
			var loss := 0.0
			var hi := 0.0
			var bad := 0
			for t in 4000:
				if n >= int(a.get("reps", "8")):
					break
				if t % 40 == 0:
					await ticks(1)
				var q: Npcs.Npc = w.npcs.list[rs.randi() % w.npcs.list.size()]
				if q.down_t > 0.0 or absf(q.pos.y - MapData.H(q.pos.x, q.pos.z)) > 0.4 or not MapData.in_bounds(q.pos):
					continue
				var y := rs.randf() * TAU
				var d := Vector3(sin(y), 0, cos(y))
				var from := q.pos + d * 9.0
				if absf(MapData.H(from.x, from.z) - MapData.H(q.pos.x, q.pos.z)) > 0.4:
					continue
				var bx := BoxShape3D.new()
				bx.size = Vector3(2.8, 0.9, 32.0)
				var sh := PhysicsShapeQueryParameters3D.new()
				sh.shape = bx
				sh.transform = Transform3D(Basis(Vector3.UP, y), q.pos - d * 6.0 + Vector3(0, 1.1, 0))
				sh.collision_mask = 1 | 4 | Knock.LAYER
				if not sp.intersect_shape(sh, 1).is_empty():
					continue
				var c := race.racers[0]
				c.fit(who, 0)
				c.fall_t = 0.0
				_put(c, from, y)
				c.ghost_t = 0.0
				c.vel = c.forward() * v / 3.6
				var v0 := v
				var hit := false
				var cyc := q.lane != null
				for i in 60:
					c.drive(_in(0.4, 0.0))
					await ticks(1)
					hit = hit or q.down_t > 0.0
					hi = maxf(hi, c.global_position.y - MapData.H(c.global_position.x, c.global_position.z))
					if c.global_position.distance_to(from) > 22.0:
						break
				n += 1
				down += 1 if hit else 0
				rid += 1 if cyc else 0
				loss += v0 - c.vel.length() * 3.6
				if c.vel.length() < 3.0:
					bad += 1
			out("%s %3.0f km/h：%d 次，撞倒 %d（骑车的 %d），过去以后平均少 %.0f km/h，离地最高 %.1f，停死 %d" % [RaceCars.LIST[who].name, v, n, down, rid, loss / maxi(1, n), hi, bad])
			ok(n > 0 and hi < 1.6 and bad == 0, "撞人没有卡死和弹飞")
