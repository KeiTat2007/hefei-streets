class_name RaceGhost
extends Node3D
## 影子车：记下自己这一趟怎么开的，比这款车的旧影子快就存下来；比赛时放出来一起跑。
## 只有自己看得见，不碰撞，不挡尾流，电脑、车流、行人和名次都不知道有它。

const EVERY := 3                           ## 每几步记一点，一秒 20 点
const CUT := 0.35                          ## 重置前后淡出淡入多久
const TINT := Color(0.50, 0.86, 1.0)

var race: Race
var w: World
# 记
var rec := PackedByteArray()
var rec_n := 0
var rec_t := 0.0
var rec_k := 0
var last_p := Vector3.ZERO
var last_v := Vector3.ZERO
var rec_on := false
var tail := 0
var lag := 0.0                             ## 测试用：放的时候挪几秒
var trim_k := 1.0                          ## 测试用：记的时刻和成绩差多少，按比例
var said := ""                             ## 冲线后界面上写的那一句
# 放
var g := {}                                ## 正在放的影子
var kind := ""
var pick_why := ""                         ## 选的影子为什么没有
var cuts: Array[Vector2] = []              ## 看不见的时间段：重置、摔倒
var best_s := PackedFloat32Array()         ## 到每一点为止最远开到哪儿
var at_i := 0
var gap_i := 0
var gap := 0.0
var gap_ok := false
var gap_t := 0.0
var fade := 0.0
var seen := 0.0                            ## 这一帧画多浓
var car: Racer
var mats: Array[ShaderMaterial] = []
var pos := Vector3.ZERO
var yaw := 0.0

func _ready() -> void:
	process_physics_priority = 100                                 # 等车都动完再记
	race.staged.connect(_on_stage)
	race.finished.connect(_on_fin)

func _exit_tree() -> void:
	GhostFile.flush()

# ---------- 选哪条 ----------
## 计时赛和比赛各记各的：{on 开没开, who 哪一条}。who：mine 当前车型 any 最快的一条 或者车型
static func pick(mode: String) -> Dictionary:
	var a: Dictionary = Settings.race_ui.get("ghost", {})
	if not a.get(mode) is Dictionary:
		a[mode] = {"on": mode == "trial", "who": "mine"}
		Settings.race_ui["ghost"] = a
	return a[mode]

## 按选的找出是哪款车的影子；没有就写明为什么
static func find(t: RaceTrack, laps: int, who: String, mine: String) -> Array:
	var l := GhostFile.list(t, laps)
	if who == "any":
		var best := ""
		for k: String in l:
			if l[k].ok and (best == "" or l[k].t < l[best].t):
				best = k
		return [best, "" if best != "" else "这条赛道还没有影子，跑完一次就有"]
	var k := mine if who == "mine" or not RaceCars.LIST.has(who) else who
	if l.has(k):
		return [k if l[k].ok else "", l[k].why]
	return ["", "%s在这里还没有影子，跑完一次就有" % RaceCars.LIST[k].name]

func shown() -> bool:
	return bool(pick(race.mode).on)

## 比赛中随时开关。返回要显示的一句话
func toggle() -> String:
	var a := pick(race.mode)
	a.on = not a.on
	Settings.save_soon()
	if not a.on:
		return "影子：关"
	if g.is_empty():
		load_pick()
	if g.is_empty():
		return "影子：开。" + pick_why
	return "影子：%s %s" % [RaceCars.LIST[kind].name, RaceHud.tm(g.t_fin)]

func load_pick() -> void:
	g = {}
	kind = ""
	pick_why = ""
	var r := race.my_row()
	if r == null or race.mode == "free":
		return
	var a := find(race.track, race.laps, pick(race.mode).who, r.kind)
	pick_why = a[1]
	if a[0] == "":
		return
	g = GhostFile.read(race.track, race.laps, a[0])
	if g.is_empty():
		pick_why = "影子文件坏了，再跑完一次会重新存"
		return
	kind = a[0]
	at_i = 0
	gap_i = 0
	_study()
	_dress()

## 先把整条看一遍：哪里是重置、摔倒，到每一点最远开到哪儿
func _study() -> void:
	cuts.clear()
	var t: PackedFloat32Array = g.t
	var p: PackedVector3Array = g.p
	var f: PackedByteArray = g.f
	best_s = (g.s as PackedFloat32Array).duplicate()
	var down := -1.0
	for i in range(1, t.size()):
		best_s[i] = maxf(best_s[i], best_s[i - 1])
		if f[i] & 1:                                                 # 这一点是刚被放回路上的
			cuts.append(Vector2(t[i - 1], t[i]))
		if f[i] & 2 and down < 0.0:
			down = t[i]
		elif not f[i] & 2 and down >= 0.0:
			cuts.append(Vector2(down, t[i]))
			down = -1.0

# ---------- 记 ----------
func _on_stage() -> void:
	rec = PackedByteArray()
	rec_n = 0
	rec_k = 0
	rec_t = 0.0
	said = ""
	fade = 0.0
	gap_ok = false
	rec_on = race.mode != "free" and race.my_row() != null
	g = {}
	if shown():
		load_pick()

func _physics_process(_dt: float) -> void:
	var d := GhostFile.poll()
	if not d.is_empty() and not d[2]:
		said = "影子没存上，磁盘可能满了或者不让写"
	if not rec_on or race.state < Race.RUN:
		return
	var r := race.my_row()
	if r == null or r.out != "":
		if r == null or r.out != "":
			rec_on = false
		return
	var c := race.racer(r)
	var t := w.clock - race.go_t
	if t < 0.0:
		return
	rec_t = t if rec_n == 0 or absf(t - rec_t) > 0.25 else rec_t + Car.TICK + (t - rec_t - Car.TICK) * 0.05
	var p := c.global_position
	var jump := rec_n > 0 and p.distance_to(last_p) > 3.0 + last_v.length() * Car.TICK * 2.0      # 一步走这么远只能是被放回去了
	if jump or rec_k % EVERY == 0 or c.vel.distance_to(last_v) > 1.2:         # 撞了一下的那一步也记，不然放出来会被抹圆
		_add(c, r, rec_t, jump)
		rec_k = 0
	rec_k += 1
	last_p = p
	last_v = c.vel
	if r.fin >= 0.0:                                               # 冲线那一下和之后两步也记上，终点线才夹得住
		rec_k = 0
		tail += 1
		if tail > 2:
			rec_on = false
			_keep(r)

func _add(c: Racer, r: Race.Row, t: float, jump: bool) -> void:
	if rec_n >= GhostFile.MOST or rec_n > 0 and t <= rec.decode_float((rec_n - 1) * GhostFile.ROW) + 0.001:
		return
	var o := rec_n * GhostFile.ROW
	if rec.size() < o + GhostFile.ROW:
		rec.resize(rec.size() + GhostFile.ROW * 1200)                 # 一次多要一分钟的，免得每次都搬
	var p := c.global_position
	rec.encode_float(o, t)
	rec.encode_float(o + 4, p.x)
	rec.encode_float(o + 8, p.y)
	rec.encode_float(o + 12, p.z)
	rec.encode_float(o + 16, r.prog)
	var k := 0
	for v: float in [wrapf(c.yaw, -PI, PI), c.pitch, c.roll, c.lean_a, c.steer]:
		rec.encode_s16(o + 20 + k * 2, clampi(roundi(v * GhostFile.ANG), -32767, 32767))
		k += 1
	rec[o + 30] = (1 if jump else 0) | (2 if c.fall_t > 0.0 else 0) | (4 if c.hand_on and c.dr != 0.0 else 0)
	rec_n += 1

func _on_fin(ci: int, _place: int) -> void:
	var r := race.my_row()
	if r == null or r.c != ci or not rec_on or r.fin < 0.0:
		return
	rec_k = 0
	tail = 0

## 冲线了：比这款车的旧影子快，或者还没有影子，就存
func _keep(r: Race.Row) -> void:
	if rec_n < 20:
		return
	var l := GhostFile.list(race.track, race.laps)
	var old: Dictionary = l.get(r.kind, {})
	if old.get("ok", false) and float(old.t) <= r.fin:
		return
	var raw := _trim(r.fin)
	if raw.is_empty():
		return
	said = "影子已更新" if old.get("ok", false) else "已经存下这趟的影子"
	GhostFile.save(race.track, race.laps, r.kind, r.fin, raw)

## 把多记的尾巴剪掉，并让影子过终点线的时刻正好是成绩
func _trim(fin: float) -> PackedByteArray:
	var R := GhostFile.ROW
	var gt := race.track.gates() - 1
	var at := func(i: int) -> Vector3: return Vector3(rec.decode_float(i * R + 4), rec.decode_float(i * R + 8), rec.decode_float(i * R + 12))
	for i in range(rec_n - 1, maxi(0, rec_n - 60), -1):
		var u := race.track.cross(gt, at.call(i - 1), at.call(i))
		if u >= 0.0:
			var tc := lerpf(rec.decode_float((i - 1) * R), rec.decode_float(i * R), u)
			if absf(tc - fin) > 0.5:
				break
			trim_k = fin / tc
			var out := rec.slice(0, (i + 1) * R)
			for q in i + 1:
				out.encode_float(q * R, out.decode_float(q * R) * fin / tc)
			return out
	push_warning("影子：没找到过终点线的那一点，成绩 %.3f，最后一点 %.3f" % [fin, rec.decode_float((rec_n - 1) * R)])
	return PackedByteArray()

# ---------- 放 ----------
## 影子在 t 秒时：位置和朝向按前后四点连成平滑的线
func sample(t: float) -> void:
	var T: PackedFloat32Array = g.t
	var P: PackedVector3Array = g.p
	var n := T.size()
	if t <= T[0]:
		at_i = 0
		pos = P[0]
		yaw = g.a[0]
		return
	if t >= T[n - 1]:                                              # 过了终点：照最后的速度再滑一小段，同时淡掉
		at_i = n - 2
		pos = P[n - 1] + (P[n - 1] - P[n - 2]) / (T[n - 1] - T[n - 2]) * minf(t - T[n - 1], 2.0)
		yaw = g.a[(n - 1) * 5]
		return
	if at_i > n - 2 or T[at_i] > t:
		at_i = maxi(0, T.bsearch(t) - 1)
	while T[at_i + 1] <= t:
		at_i += 1
	var i := at_i
	var h := T[i + 1] - T[i]
	var u := (t - T[i]) / h
	var F: PackedByteArray = g.f
	if F[i + 1] & 1:                                               # 中间被放回去过，两头不能连
		pos = P[i] if u < 0.5 else P[i + 1]
		yaw = g.a[i * 5] if u < 0.5 else g.a[i * 5 + 5]
		return
	var m0 := (P[i + 1] - P[i]) / h
	var m1 := m0
	var y0: float = g.a[i * 5]
	var y1: float = g.a[i * 5 + 5]
	var k0 := (y1 - y0) / h
	var k1 := k0
	if i > 0 and not F[i] & 1:
		m0 = (P[i + 1] - P[i - 1]) / (T[i + 1] - T[i - 1])
		k0 = (y1 - g.a[i * 5 - 5]) / (T[i + 1] - T[i - 1])
	if i < n - 2 and not F[i + 2] & 1:
		m1 = (P[i + 2] - P[i]) / (T[i + 2] - T[i])
		k1 = (g.a[i * 5 + 10] - y0) / (T[i + 2] - T[i])
	var u2 := u * u
	var u3 := u2 * u
	pos = P[i] * (2 * u3 - 3 * u2 + 1) + m0 * h * (u3 - 2 * u2 + u) + P[i + 1] * (3 * u2 - 2 * u3) + m1 * h * (u3 - u2)
	yaw = y0 * (2 * u3 - 3 * u2 + 1) + k0 * h * (u3 - 2 * u2 + u) + y1 * (3 * u2 - 2 * u3) + k1 * h * (u3 - u2)

## 影子开到我现在这么远时是第几秒
func _when(s: float) -> float:
	var n := best_s.size()
	if gap_i > 0 and best_s[gap_i] > s:
		gap_i = maxi(0, best_s.bsearch(s) - 1)
	while gap_i < n - 2 and best_s[gap_i + 1] < s:
		gap_i += 1
	var a := best_s[gap_i]
	var b := best_s[gap_i + 1]
	return lerpf(g.t[gap_i], g.t[gap_i + 1], clampf((s - a) / maxf(0.01, b - a), 0.0, 1.0))

## 每帧。t0 是画面上现在的时刻（倒数结束算 0），me_at 是自己的车画在哪儿
func tick(dt: float, t0: float, cam: Camera3D) -> void:
	var on := shown() and not g.is_empty() and race.state != Race.LOBBY and race.mode != "free"
	var r := race.my_row()
	if not on or r == null:
		gap_ok = false
		fade = move_toward(fade, 0.0, dt * 3.0)
		if g.is_empty() or fade <= 0.0 or race.state == Race.LOBBY:
			fade = 0.0
			seen = 0.0
			if car:
				car.view.visible = false
			return
	t0 += lag
	sample(t0)
	# 时间差：每五分之一秒算一次，免得数字乱跳
	gap_t -= dt
	if r != null and on and gap_t <= 0.0:
		gap_t = 0.2
		gap_ok = race.state == Race.RUN and r.fin < 0.0 and r.out == "" and t0 > 1.0 and r.prog > 0.0
		if gap_ok:
			gap = w.clock - race.go_t - _when(r.prog)
	# 该画多浓
	var fin: float = g.t_fin
	var want := 1.0 if on else 0.0
	if t0 > fin or r == null or r.fin >= 0.0 or r.out != "":
		want = 0.0
	fade = move_toward(fade, want, dt * (2.0 if want > fade else 1.6))
	var k := smoothstep(0.0, 1.0, fade)
	for q in cuts:                                                 # 重置那一下先淡掉再出来，不拉丝也不跳
		k *= smoothstep(0.0, CUT, maxf(q.x - t0, t0 - q.y))
	if cam and k > 0.0:
		var e := cam.global_position
		var c := pos + Vector3(0, 0.6, 0)
		k *= 1.0 - smoothstep(230.0, 300.0, e.distance_to(c))
		k *= smoothstep(1.2, 4.5, e.distance_to(c))
		if r != null:                                                # 挡在镜头和自己的车之间、和自己的车叠着的时候变淡
			var me := race.racer(r)
			var m := (me.view.global_position if me.view else me.global_position) + Vector3(0, 0.6, 0)
			var d := c.distance_to(Geometry3D.get_closest_point_to_segment(c, e, m))
			k *= smoothstep(0.6, 3.6, d)
			for o in race.rows:                                       # 和别的赛车叠着也变淡，不然两辆车的面会互相穿出来
				var oc := race.racer(o)
				if o != r and oc.active and oc.view:
					k *= smoothstep(0.8, 3.4, oc.view.global_position.distance_to(pos))
	seen = k
	if car == null:
		return
	car.view.visible = k > 0.004
	if not car.view.visible:
		return
	for m in mats:
		m.set_shader_parameter("fade", k)
	var i := at_i
	var u := clampf((t0 - g.t[i]) / (g.t[i + 1] - g.t[i]), 0.0, 1.0)
	var A: PackedFloat32Array = g.a
	car.yaw = yaw
	car.pitch = lerpf(A[i * 5 + 1], A[i * 5 + 6], u)
	car.roll = 0.0 if car.bike else lerpf(A[i * 5 + 2], A[i * 5 + 7], u)
	car.lean_a = lerpf(A[i * 5 + 3], A[i * 5 + 8], u) if car.bike else 0.0
	car.steer = lerpf(A[i * 5 + 4], A[i * 5 + 9], u)
	car.hand_on = g.f[i] & 4 != 0
	car.dr = 1.0 if car.hand_on else 0.0
	var v: Vector3 = (g.p[i + 1] - g.p[i]) / (g.t[i + 1] - g.t[i]) if t0 > 0.0 and not g.f[i + 1] & 1 else Vector3.ZERO
	car.wz = -(A[i * 5 + 5] - A[i * 5]) / (g.t[i + 1] - g.t[i])
	car.a_long = lerpf(car.a_long, clampf((v.length() - car.vel.length()) / maxf(dt, 0.001), -13.0, 13.0), 1.0 - exp(-4.0 * dt))
	car.vel = v
	car.view.global_transform = Transform3D(Basis(Vector3.UP, yaw), pos)
	car.view.show_state(dt)

# ---------- 样子 ----------
## 半透明的全息车：先只写深度，再画最外面一层，里面的座椅、发动机、背面的轮子不会叠出来
func _dress() -> void:
	if DisplayServer.get_name() == "headless":
		return
	if car and car.key == kind:
		return
	if car:
		car.queue_free()
	car = Racer.new()
	car.show_only = true
	add_child(car)
	car.setup(901, "", Vector3.ZERO, 0.0, 0, "plate0")
	car.fit(kind, 0)
	car.visible = true
	if car.bike:
		car.view.seat(Avatar.OUTFITS[Settings.outfit], 1)
	paint(car.view)
	car.view.visible = false

func paint(v: Node3D) -> void:
	mats.clear()
	var made := {}
	for mi: MeshInstance3D in v.find_children("*", "MeshInstance3D", true, false):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		if mi.material_override:
			mi.material_override = _mat(mi.material_override, made)
		elif mi.mesh:
			for i in mi.mesh.get_surface_count():
				mi.set_surface_override_material(i, _mat(mi.get_active_material(i), made))
	for l: Light3D in v.find_children("*", "Light3D", true, false):
		l.visible = false

func _mat(src: Material, made: Dictionary) -> Material:
	if made.has(src):
		return made[src]
	var sm := src as ShaderMaterial
	var f := sm.shader.resource_path.get_file().get_basename() if sm and sm.shader else ""
	var a := ShaderMaterial.new()
	a.shader = preload("res://shaders/ghost_depth.gdshader")
	a.render_priority = 100
	var b := ShaderMaterial.new()
	b.shader = preload("res://shaders/ghost.gdshader")
	b.render_priority = 101
	b.set_shader_parameter("tint", TINT)
	for m: ShaderMaterial in [a, b]:
		m.set_shader_parameter("part", {"car": 1, "car_glass": 2, "moto": 3, "car_trim": 4}.get(f, 0))
		for k: String in ["ta", "tm"]:
			if f.begins_with("car") and f != "car_trim" and sm.get_shader_parameter(k) != null:
				m.set_shader_parameter(k, sm.get_shader_parameter(k))
	a.next_pass = b
	mats.append(b)
	made[src] = a
	return a
