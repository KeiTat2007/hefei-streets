class_name World
extends Node3D
## 一局游戏里会动的一切。房主按 60 Hz 推进并以 20 Hz 广播快照；
## 客户端预测自己的走路和驾驶，用房主状态校正，其余全部插值显示。

const SNAP_EVERY := 3
const DELAY := 0.10
const COLORS := [Color(1.0, 0.62, 0.22), Color(0.35, 0.80, 0.86), Color(0.62, 0.84, 0.36), Color(0.94, 0.48, 0.60)]

signal toast(text: String, kind: int)
signal chat(who: String, slot: int, text: String)
signal found(name: String, n: int, all: int)
signal lifted(name: String)
signal money_changed(delta: int)
signal zone_changed(safe: bool)
signal players_changed

var host := false
var my_pid := 1
var tick := 0
var clock := 0.0
var players := {}                     ## peer id -> Player
var cars: Array[Car] = []
var me: Player
var map: MapBuilder
var traffic := Traffic.new()
var far_cars := FarCars.new()
var npcs := Npcs.new()
var fx := CrashFx.new()
var fun := Explore.new()
var props := Knock.new()
var plants := Plants.new()
var trees := Trees.new()
var race: Race                       ## 竞速模式；原来的自由探索里是 null
var cam := FollowCam.new()
var ui_lock := false                  ## 打字或开着菜单时不响应操作
var input_override := Callable()      ## 测试机器人接管输入
var lights_on := false
var dance_on := false
var face_t := 0.0                    ## 刚出手，人转向镜头朝的方向
var known: Array = []                  ## 自己认识了哪些地方

# 房主
var save := {}
var save_note := ""
var save_t := 0.0
var save_ok := true
var save_task := -1                  ## 后台写盘任务
var save_again := false

# 客户端
var seq := 0
var hist: Array = []                  ## [[InputFrame, 状态, 是否驾驶], ...]
var own: Array = []                   ## 最新一份房主给的本人状态 [ack, 模式, 状态]
var snap_tick := 0
var offset := 0.0                     ## 房主时钟 - 本机时钟
var have_offset := false
var sent: Array[InputFrame] = []
var prof: Dictionary = {}        ## 测试用：host_tick 各段花的微秒，prof.on 为真才记
var _prof_t := 0
func _fk(k: String, t0: int) -> void:
	if prof.has("on"):
		prof[k] = prof.get(k, 0) + Time.get_ticks_usec() - t0

func _mk(k: String) -> void:
	if prof.has("on"):
		var t := Time.get_ticks_usec()
		prof[k] = prof.get(k, 0) + t - _prof_t
		_prof_t = t

var dbg := {"fix": 0, "fix_err": 0.0, "fix_max": 0.0, "snaps": 0, "late": 0, "snap_bytes": 0, "sim_ms": 0.0, "tick_us": 0, "ticks": 0, "replay": 0, "frame_us": 0}

func now() -> float:
	return Time.get_ticks_usec() / 1000000.0

func start(m: MapBuilder) -> void:
	map = m
	_mark("")
	host = Net.is_host()
	my_pid = Net.my_id()
	add_child(cam)
	for i in MapData.CARS.size():
		var c: Array = MapData.CARS[i]
		var k := Car.new()
		add_child(k)
		k.setup(i, c[0], c[1], c[2], c[3], c[4])
		k.remote = not host
		if k.remote:
			k.track = Track.new()
		cars.append(k)
	_mark("停着能开的车")
	add_child(npcs)
	fun.w = self
	npcs.setup(self)
	_mark("路人")
	traffic.setup(self)
	_mark("车流")
	if Net.game != "":
		race = Race.new()
		add_child(race)
		race.setup(self)
	_mark("比赛")
	add_child(far_cars)
	far_cars.setup(self)
	_mark("远处的车")
	add_child(fun)
	fun.setup(self)
	_mark("玩的东西")
	add_child(trees)
	trees.setup(self)
	_mark("树")
	add_child(props)
	props.setup(self)
	_mark("能撞的东西")
	add_child(plants)
	plants.setup(self)
	_mark("花草")
	add_child(fx)
	fx.setup(self)
	_mark("特效")
	if host:
		var r := SaveStore.read("main")
		save = r.data
		save_note = r.note
		for k: String in save.cars:
			var i := int(k)
			if i >= 0 and i < MapData.CARS.size():
				cars[i].repaint(int(save.cars[k]))
	_mark("存档")
	Net.world = self
	cam.make_current()
	if host:
		host_add_player(1)
	else:
		Net.world_ready()
	_mark("玩家")

var _mt := 0
## 测试用（--startprof）：进场每一步花了多少毫秒
func _mark(n: String) -> void:
	if not Settings.args.has("startprof"):
		return
	var t := Time.get_ticks_usec()
	if n != "":
		print("[进场] %s %.0f 毫秒" % [n, (t - _mt) / 1000.0])
	_mt = t

func stop() -> void:
	if host:
		save_now(true)
	if Net.world == self:
		Net.world = null

# ================= 名单 =================
func _make_player(pid: int) -> Player:
	var r: Dictionary = Net.roster[pid]
	var p := Player.new()
	add_child(p)
	p.setup(pid, r.slot, r.name, r.outfit, MapData.SPAWNS[r.slot], MapData.SPAWN_YAW)
	players[pid] = p
	if pid == my_pid:
		me = p
		cam.yaw = MapData.SPAWN_YAW
		cam.pivot = p.position + Vector3(0, 1.5, 0)
	p.last_input_ms = Time.get_ticks_msec()
	players_changed.emit()
	return p

func host_add_player(pid: int) -> void:
	var p := _make_player(pid)
	var r := record(pid)
	r.name = p.nick
	p.money = int(r.money)
	p.found = r.get("found", []).size()
	var paints := []
	for c in cars:
		paints.append(c.color_i)
	Net.event("base", [{"found": r.get("found", []), "money": p.money, "paints": paints, "clock": clock, "loose": props.dump() if pid != 1 else [], "race": race.dump() if race else {}}], pid)
	if race:
		race.host_joined(p)
	if pid != 1:
		Net.event("toast", ["%s 来了" % p.nick, 1])
	elif save_note != "":
		toast.emit.call_deferred(save_note, 0)

func host_remove_player(pid: int) -> void:
	var p: Player = players.get(pid)
	if p == null:
		return
	if p.car >= 0:
		var c := cars[p.car]
		c.seats[p.seat] = 0
		c.horn = false
		p.set_seat(-1, -1)
	if p.ride >= 0:
		_dismount(p, false)
	if race:
		race.host_left(p)
	Net.event("toast", ["%s 离开了" % p.nick, 0])
	players.erase(pid)
	p.queue_free()
	players_changed.emit()
	save_now()

## 客户端按名单增删人物
func sync_roster() -> void:
	for pid: int in Net.roster:
		if Net.roster[pid].ready and not players.has(pid):
			var p := _make_player(pid)
			p.remote = pid != my_pid
	for pid: int in players.keys():
		if not Net.roster.has(pid):
			var p: Player = players[pid]
			if p.car >= 0:
				cars[p.car].seats[p.seat] = 0
			players.erase(pid)
			p.queue_free()
	players_changed.emit()

func by_slot(s: int) -> int:
	for pid: int in Net.roster:
		if Net.roster[pid].slot == s:
			return pid
	return 0

# ================= 存档与钱 =================
func record(pid: int) -> Dictionary:
	var tk: String = Net.tokens.get(pid, "?")
	if not save.players.has(tk):
		save.players[tk] = {"name": "", "money": 50, "found": []}
	var r: Dictionary = save.players[tk]
	return r

func add_money(p: Player, d: int, why: String) -> void:
	p.money = maxi(0, p.money + d)
	record(p.pid).money = p.money
	Net.event("money", [p.money, d, why], p.pid)

## 平时在后台线程写盘，免得每分钟卡一下。离开世界时 wait 为真，等写完再走
func save_now(wait := false) -> bool:
	if not host:
		return true
	save_t = 0.0
	if save_task >= 0:
		if not wait and not WorkerThreadPool.is_task_completed(save_task):
			save_again = true
			return save_ok
		WorkerThreadPool.wait_for_task_completion(save_task)
		save_task = -1
	save_again = false
	for p: Player in players.values():
		var r := record(p.pid)
		r.money = p.money
		r.name = p.nick
	save.cars = {}
	for i in MapData.CARS.size():
		save.cars[str(i)] = cars[i].color_i
	var p := SaveStore.path("main")
	if wait:
		save_ok = SaveStore.write(p, save)
		return save_ok
	var copy := save.duplicate(true)
	save_task = WorkerThreadPool.add_task(func() -> void: save_ok = SaveStore.write(p, copy))
	return save_ok

func _save_poll() -> void:
	if save_task < 0 or not WorkerThreadPool.is_task_completed(save_task):
		return
	WorkerThreadPool.wait_for_task_completion(save_task)
	save_task = -1
	if not save_ok:
		toast.emit("存档写入失败，请检查磁盘空间", 0)
	if save_again:
		save_now()

# ================= 物理步 =================
func _physics_process(dt: float) -> void:
	var t0 := Time.get_ticks_usec()
	if host:
		_host_tick()
	else:
		_client_tick()
	var used := Time.get_ticks_usec() - t0
	dbg.sim_ms = lerpf(dbg.sim_ms, used / 1000.0, 0.05)
	dbg.tick_us += used
	dbg.ticks += 1

func _sample() -> InputFrame:
	var f := InputFrame.new()
	seq += 1
	f.seq = seq
	if input_override.is_valid():
		input_override.call(f)
		return f
	if race:
		race.sample(f, ui_lock)
		return f
	if ui_lock:
		f.set_move(Vector2.ZERO, cam.yaw)
	else:
		var v := Vector2(Input.get_axis("left", "right"), Input.get_axis("back", "fwd"))
		f.set_move(v, cam.yaw)
		f.btn = (InputFrame.SPRINT if Input.is_action_pressed("sprint") else 0) | (InputFrame.CROUCH if Input.is_action_pressed("crouch") else 0) | (InputFrame.JUMP if Input.is_action_pressed("jump") else 0) | (InputFrame.HORN if Input.is_action_pressed("horn") else 0)
		if v != Vector2.ZERO or f.btn & InputFrame.JUMP:
			dance_on = false
	if dance_on:
		f.btn |= InputFrame.DANCE
	if lights_on:
		f.btn |= InputFrame.LIGHTS
	if face_t > 0.0:
		face_t -= Car.TICK
		f.btn |= InputFrame.FACE
	return f

func _step(p: Player, f: InputFrame) -> void:
	if p.car < 0:
		p.sim(f)
	elif p.seat == 0:
		var c := cars[p.car]
		c.horn = f.btn & InputFrame.HORN != 0
		c.lights = f.btn & InputFrame.LIGHTS != 0
		if c is Racer:
			if race and race.locked(c.id):
				f.btn |= InputFrame.LOCK
			if not (race and race.auto_drive and race.pilot == null):                   # 测试时玩家的车也交给电脑开，别开两遍
				(c as Racer).drive(f)
		else:
			c.sim(f.my / 127.0, f.mx / 127.0, f.btn & InputFrame.JUMP != 0)
	p.last_inp = f

func _host_tick() -> void:
	tick += 1
	clock = tick * Car.TICK
	_mk("别的")
	for p: Player in players.values():
		if p.pid == my_pid:
			_step(p, _sample())
			continue
		if p.queue.is_empty():
			p.starve += 1
			if p.starve > 20:                                  # 三分之一秒没收到输入，当作松手
				var f := InputFrame.new()
				if p.last_inp:
					f.yaw = p.last_inp.yaw
					f.btn = p.last_inp.btn & InputFrame.LIGHTS
				if p.car >= 0 or p.ride >= 0:
					f.btn |= InputFrame.JUMP                       # 司机断线，车自己刹住
				_step(p, f)
			continue
		if p.starve > 0 and p.queue.size() < 2 and p.starve < 6:
			p.starve += 1                                      # 断过一次就先攒一步，免得一顿一顿
			continue
		p.starve = 0
		var n := 1 if p.queue.size() < 5 else (2 if p.queue.size() < 10 else 3)
		for i in n:
			var f: InputFrame = p.queue.pop_front()
			p.ack = f.seq
			_step(p, f)
	_mk("玩家")
	for c in cars:
		if not c.ai and c.seats[0] == 0 and not c is Racer:
			c.horn = false
			if c.idle_t < 1.0:
				c.sim(0.0, 0.0, true)
	if race:
		race.host_tick()
	_mk("赛车裁判")
	traffic.tick(Car.TICK)
	_mk("车流")
	npcs.tick(Car.TICK)
	_mk("行人")
	fun.tick(Car.TICK)
	props.tick(Car.TICK)
	_mk("小物件")
	_contacts()
	for p: Player in players.values():
		_body(p)
	if tick % 15 == 0:
		_zones()
	for c in cars:
		c.commit_tick()
	for p: Player in players.values():
		p.commit_tick()
	_mk("收尾")
	if tick % SNAP_EVERY == 0 and Net.mode == Net.Mode.HOST:
		_broadcast()
	save_t += Car.TICK
	if save_t > 60.0:
		save_now()
	_save_poll()

## 车碰到人：把人带开，不扣血
func _contacts() -> void:
	for c in cars:
		if c.last_hit > 3.0 and c.bump_cd <= 0.0:
			c.bump_cd = 0.35
			Net.event("crash", [c.global_position, c.last_hit])
			if c.last_hit > 7.5:
				for pid: int in c.seats:
					if players.has(pid):
						hurt(players[pid], (c.last_hit - 7.5) * 4.0, 0)
		var v := c.vel
		if v.length_squared() < 2.6:
			continue
		var f := c.forward()
		var r := Vector3(-f.z, 0, f.x)
		for p: Player in players.values():
			if p.car >= 0 or p.hurt_t > 0.0 or p.down_t > Player.GETUP or p.act != 0:
				continue
			var d := p.global_position - c.global_position
			var al := d.dot(f)
			var la := d.dot(r)
			if absf(al) < c.spec.len * 0.5 + 0.36 and absf(la) < c.spec.w * 0.5 + 0.33 and absf(d.y) < 1.2:
				var out := r * signf(la) if absf(la) / float(c.spec.w) > absf(al) / float(c.spec.len) else f * signf(al)
				p.kick = (v * 0.75 + out * 2.5).limit_length(10.0)
				p.vel.y = 2.4
				p.grounded = false
				p.hurt_t = 0.7
				var sp := v.length()
				var by: int = c.seats[0]
				if sp > 5.0:                                       # 撞得重就飞出去摔倒
					p.kick = (v * 0.55 + out * 1.5).limit_length(9.0)
					p.vel = v * 0.45 + Vector3(0, 2.4 + minf(2.6, sp * 0.16), 0)
					p.down_t = Player.DOWN + 0.4
				if p.ride >= 0:
					_dismount(p, true, v * 0.6 + out * 2.0)
				hurt(p, (sp - 2.5) * 4.5, by if by != p.pid else 0)
				c.shove(-f * signf(c.speed()) * sp * 0.08)
				Net.event("bump", [p.global_position, sp, p.slot])

# ---------- 受伤、恢复 ----------
## 扣体力。by 是动手的玩家，房主关掉玩家互伤时不扣；只有击退
func hurt(p: Player, dmg: float, by := 0) -> void:
	if race or by != 0 and by != p.pid and not Settings.pvp:
		return
	if dmg < 1.0 or p.hp <= 0.0:
		return
	p.hp = maxf(0.0 if p.car < 0 else 10.0, p.hp - dmg)             # 坐在车里最多伤到只剩一口气，不会晕
	p.heal_t = 6.0
	Net.event("ouch", [p.slot, dmg])
	if p.hp <= 0.0:
		p.down_t = 6.5
		if p.act != 0:
			p.finish()
		if p.ride >= 0:
			_dismount(p, true)
		Net.event("toast", ["%s 晕倒了，过几秒会醒" % p.nick, 0])

## 每步一次：摔伤、回血、出手到点
func _body(p: Player) -> void:
	p.hit_cd = maxf(0.0, p.hit_cd - Car.TICK)
	if p.impact > 0.0:
		var v := p.impact
		p.impact = 0.0
		if p.impact_ride:
			p.impact_ride = false
			hurt(p, (v - 9.0) * 4.0)
			Net.event("fell", [p.global_position, p.slot])
		else:
			hurt(p, (v - 9.5) * 6.0)
			Net.event("fell", [p.global_position, p.slot])
	if p.ride >= 0 and p.down_t > 0.0 and p.down_t < Player.DOWN - 0.05:
		_dismount(p, true, p.vel)
	if p.down_t <= 0.0 and p.hp <= 0.0:
		p.hp = 35.0
		p.heal_t = 2.0
	if p.hp > 0.0:
		p.heal_t -= Car.TICK
	if p.hp > 0.0 and p.heal_t <= 0.0 and p.hp < 100.0:
		p.hp = minf(100.0, p.hp + 7.0 * Car.TICK)
	if p.swing_t >= 0.0:
		p.swing_t -= Car.TICK
		if p.swing_t < 0.0 and p.down_t <= 0.0 and p.car < 0:
			_strike(p, p.swing_k)
	if p.ride >= 0 and p.last_inp and p.last_inp.btn & InputFrame.HORN and p.hit_cd <= 0.0:
		p.hit_cd = 0.8
		Net.event("sfx", ["bell", p.global_position])

func can_swing(p: Player) -> bool:
	return p.car < 0 and p.ride < 0 and p.act == 0 and p.down_t <= 0.0 and p.hurt_t <= 0.0 and not p.meal

## 出拳或推，打中面前最近的一个
func _strike(p: Player, k: int) -> void:
	var f := p.fwd()
	var reach := 1.45
	var who: Variant = null
	var bd := reach
	for q: Player in players.values():
		if q == p or q.car >= 0 or q.down_t > 0.5:
			continue
		var r := q.global_position - p.global_position
		if absf(r.y) < 1.0 and Vector2(r.x, r.z).length() < bd and r.normalized().dot(f) > 0.45:
			bd = Vector2(r.x, r.z).length()
			who = q
	for n in npcs.list:
		var r := n.pos - p.global_position
		if n.down_t <= 0.0 and absf(r.y) < 1.0 and Vector2(r.x, r.z).length() < bd and r.normalized().dot(f) > 0.45:
			bd = Vector2(r.x, r.z).length()
			who = n
	if who is Player:
		var q: Player = who
		if q.act != 0:
			q.finish()
		q.kick = f * (5.2 if k == 1 else 2.6)
		q.hurt_t = 0.5
		Net.event("bump", [q.global_position, 2.0, q.slot, "punch%d" % (tick % 3)])
		if k == 1 and q.ride >= 0 or q.ride >= 0 and q.vel.length() > 3.0:
			q.down_t = Player.DOWN
		hurt(q, 3.0 if k == 1 else 11.0, p.pid)
		return
	if who != null:
		npcs.strike(who, p.global_position, 4.0 if k == 1 else 26.0, k, p)
		Net.event("bump", [who.pos, 2.0, -1, "punch%d" % (tick % 3)])
		return
	var hit := -1
	bd = 1.5
	for i: int in props.around(p.global_position + f * 0.8, 1.2):
		var r := props.pos[i] - p.global_position
		var kn := props.kin(i)
		if absf(r.y) < 1.0 and r.length() < bd and Vector3(r.x, 0, r.z).normalized().dot(f) > 0.5 and (kn[6] or k == 1 and float(kn[2]) < 40.0 and float(kn[4]) < 0.3):
			bd = r.length()
			hit = i
	if hit >= 0:
		props.shove(hit, f * (3.4 if float(props.kin(hit)[2]) < 10.0 else 1.7))

# ---------- 骑车 ----------
func _ride_key(p: Player, id: int) -> void:
	if p.ride >= 0:
		if absf(p.ride_speed()) > 4.0:
			_tell(p, "骑得太快，先刹住再下车")
			return
		_dismount(p, false)
		return
	if p.car >= 0 or p.act != 0 or p.down_t > 0.0 or id < 0 or id >= props.st.size() or not props.name_of(id) in ["bike", "scooter"]:
		return
	if props.st[id] == Knock.RIDDEN:
		_tell(p, "这辆已经有人骑了")
		return
	var x: Transform3D = props.live[id].body.global_transform if props.live.has(id) and props.live[id].body else props.where(id)
	if x.origin.distance_to(p.global_position) > 3.4:
		return
	var f := x.basis.z                                              # 车模型车头朝 +Z
	if absf(f.y) > 0.8:
		f = Vector3(sin(p.yaw), 0, cos(p.yaw)) * -1.0
	Net.event("kd", [id, p.pid])
	var at := x.origin
	at.y = maxf(p.global_position.y, MapData.H(at.x, at.z) if absf(MapData.H(at.x, at.z) - p.global_position.y) < 0.6 else p.global_position.y) + 0.03
	p.place(at, atan2(-f.x, -f.z))
	p.set_ride(id)
	Net.event("sfx", ["bell" if props.name_of(id) == "bike" else "ui_ok", at])

## 下车；fall 为真时车倒在一边
func _dismount(p: Player, fall: bool, v := Vector3.ZERO) -> void:
	var id := p.ride
	var x := Transform3D(Basis(Vector3.UP, p.yaw + PI), p.global_position)
	p.set_ride(-1)
	if fall:
		Net.event("kl", [id, x])
		props.shove(id, v + Vector3(0.4, 0, 0.3))
		return
	var r := Vector3(cos(p.yaw), 0, -sin(p.yaw))
	var q := PhysicsShapeQueryParameters3D.new()
	var c := CapsuleShape3D.new()
	c.radius = 0.27
	c.height = 1.5
	q.shape = c
	q.collision_mask = 1 | 4
	var at := p.global_position
	for sd: Vector3 in [-r * 0.62, r * 0.62, p.fwd() * -1.3, p.fwd() * 1.3]:
		q.transform = Transform3D(Basis(), p.global_position + sd + Vector3(0, 1.05, 0))
		if get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty():
			at = p.global_position + sd
			break
	Net.event("kl", [id, x])
	p.place(at + Vector3(0, 0.03, 0), p.yaw)

func _zones() -> void:
	for p: Player in players.values():
		if p.car < 0:
			if p.act != 0:
				pass
			elif not MapData.in_bounds(p.global_position):
				p.place(p.last_ok if MapData.in_bounds(p.last_ok) else MapData.SPAWNS[p.slot], p.yaw)
				Net.event("toast", ["走出可活动范围，已送回刚才的位置", 0], p.pid)
			elif p.grounded:
				p.last_ok = p.global_position
		var s := MapData.is_safe(p.global_position)
		if s != p.safe:
			p.safe = s
			if p.pid == my_pid:
				zone_changed.emit(s)
	for i in MapData.CARS.size():
		var c := cars[i]
		if not MapData.in_bounds(c.global_position):
			c.place(c.home.origin, c.home.basis.get_euler().y)
			Net.event("toast", ["有辆车开出了范围，已拖回停车位", 0])

# ================= 快照 =================
## 量化中心和每米多少格：按可活动范围算，四周留 12 米。以前写死成 ±496 米，联机时东校区东半边的人和车会被压到边线上
static var QC: Vector3 = _range()[0]
static var QS: Vector3 = _range()[1]

static func _range() -> Array:
	var r: Rect2 = MapData.PLAYS[0]
	for q in MapData.PLAYS:
		r = r.merge(q)
	r = r.grow(12.0)
	var c := r.get_center()
	return [Vector3(c.x, 0, c.y), Vector3(65000.0 / r.size.x, 400, 65000.0 / r.size.y)]

static func _q3(b: StreamPeerBuffer, p: Vector3) -> void:
	var q := ((p - QC) * QS).round().clamp(Vector3.ONE * -32767, Vector3.ONE * 32767)
	b.put_16(int(q.x)); b.put_16(int(q.y)); b.put_16(int(q.z))

static func _uq3(b: StreamPeerBuffer) -> Vector3:
	return Vector3(b.get_16(), b.get_16(), b.get_16()) / QS + QC

func _broadcast() -> void:
	var b := StreamPeerBuffer.new()
	var half := (tick / SNAP_EVERY) % 2                          # 路人分单双号轮流发，一个包就装得下
	b.put_u8(players.size())
	for p: Player in players.values():
		b.put_u8(p.slot)
		b.put_u8((1 if p.crouching else 0) | (2 if not p.grounded else 0) | (4 if p.carrying else 0) | (8 if p.dancing else 0) | (16 if p.safe else 0) | (32 if p.meal else 0))
		b.put_u8(p.act)
		b.put_u16(p.act_id & 0xFFFF)
		b.put_u8(p.car & 0xFF)
		b.put_u8(p.seat & 0xFF)
		_q3(b, p.global_position)
		b.put_u16(int(fposmod(p.yaw, TAU) / TAU * 65535.0))
		b.put_u8(clampi(roundi(Vector2(p.vel.x, p.vel.z).length() * 18.0), 0, 255))
		b.put_u8(ceili(p.hp))
		b.put_u8(clampi(ceili(p.down_t * 20.0), 0, 255))
		b.put_u16(p.ride & 0xFFFF)
		b.put_8(roundi(p.steer * 120.0))
	for i in cars.size():                                         # 离谁都远的交通车隔一次发一回，省流量
		var c := cars[i]
		if c is Racer and not (c as Racer).active or c.ai and not c.visible:
			continue
		if c.ai and (i + half) % 2 and players.values().all(func(p: Player) -> bool: return p.global_position.distance_squared_to(c.global_position) > 14400.0):
			continue
		b.put_u8(i)
		b.put_u8((1 if c.brake_on else 0) | (2 if c.horn else 0) | (4 if c.lights else 0) | ((c as Racer).bits() if c is Racer else c.broke) << 3)
		if c is Racer:
			b.put_u8(1 if (c as Racer).after or (c as Racer).ghost_t > 100.0 else 0)      # 已经冲线：别人看它是实车，不闪
		_q3(b, c.global_position)
		b.put_u16(int(fposmod(c.yaw, TAU) / TAU * 65535.0))
		b.put_8(clampi(roundi(c.steer * 200.0), -127, 127))
		var f := c.forward()
		b.put_16(clampi(roundi(c.vel.dot(f) * 100.0), -32767, 32767))
		b.put_8(clampi(roundi(c.vel.dot(Vector3(-f.z, 0, f.x)) * (4.0 if c is Racer else 12.0)), -127, 127))
		b.put_8(clampi(roundi(c.pitch * 300.0), -127, 127))
		b.put_8(clampi(roundi((c as Racer).lean_a * 125.0 if c is Racer and (c as Racer).bike else c.roll * (125.0 if c is Racer else 300.0)), -127, 127))
	b.put_u8(255)
	b.put_u8(0 if npcs.off else npcs.list.size())
	for i in range(half, 0 if npcs.off else npcs.list.size(), 2):
		var n := npcs.list[i]
		b.put_u8(n.anim)
		_q3(b, n.pos)
		b.put_u8(int(fposmod(n.yaw, TAU) / TAU * 255.0))
	var common := b.data_array
	for p: Player in players.values():
		if p.pid == my_pid:
			continue
		var h := StreamPeerBuffer.new()
		h.put_u32(tick)
		h.put_u8(half)
		h.put_u32(p.ack)
		var mode := 0 if p.car < 0 else (2 if p.seat != 0 else 3 if cars[p.car] is Racer else 1)
		h.put_u8(mode)
		if mode == 0:
			for v: Vector3 in [p.global_position, p.vel, p.kick, p.act_from]:
				h.put_float(v.x); h.put_float(v.y); h.put_float(v.z)
			h.put_float(p.yaw); h.put_float(p.hurt_t); h.put_float(p.down_t); h.put_float(p.steer)
			h.put_u8((1 if p.grounded else 0) | (2 if p.jump_held else 0) | (4 if p.act_arm else 0))
			h.put_u8(p.act)
		elif mode == 1:
			var c := cars[p.car]
			for v: Vector3 in [c.global_position, c.vel]:
				h.put_float(v.x); h.put_float(v.y); h.put_float(v.z)
			for v: float in [c.yaw, c.steer, c.drift, c.pitch, c.roll, c.twist]:
				h.put_float(v)
			h.put_u8(1 if c.grounded else 0)
		elif mode == 3:
			(cars[p.car] as Racer).pack_own(h)
		var out := h.data_array
		out.append_array(common)
		dbg.snap_bytes = out.size()
		Net.send_snap(p.pid, out)

func client_snapshot(raw: PackedByteArray) -> void:
	var b := StreamPeerBuffer.new()
	b.data_array = raw
	var tk := b.get_u32()
	if tk <= snap_tick:
		dbg.late += 1
		return
	snap_tick = tk
	dbg.snaps += 1
	dbg.snap_bytes = raw.size()
	var t := tk * Car.TICK
	var o := t - now()
	if not have_offset or absf(o - offset) > 0.5:
		offset = o
		have_offset = true
	elif o > offset:
		offset = lerpf(offset, o, 0.2)                          # 取延迟最小的样本当基准
	else:
		offset -= 0.0002
	var half := b.get_u8()
	var ack := b.get_u32()
	var mode := b.get_u8()
	var st := []
	var rv := func() -> Vector3: return Vector3(b.get_float(), b.get_float(), b.get_float())
	if mode == 0:
		var p: Vector3 = rv.call()
		var v: Vector3 = rv.call()
		var k: Vector3 = rv.call()
		var from: Vector3 = rv.call()
		var y := b.get_float()
		var hurt_ := b.get_float()
		var dn := b.get_float()
		var ste := b.get_float()
		var g := b.get_u8()
		st = [p, y, v, k, g & 1 != 0, g & 2 != 0, hurt_, b.get_u8(), g & 4 != 0, from, dn, ste]
	elif mode == 1:
		var p: Vector3 = rv.call()
		var v: Vector3 = rv.call()
		var q := [b.get_float(), b.get_float(), b.get_float(), b.get_float(), b.get_float(), b.get_float()]
		st = [p, q[0], v, q[1], q[2], q[3], q[4], b.get_u8() == 1, q[5]]
	elif mode == 3:
		st = Racer.unpack_own(b)
	own = [ack, mode, st]
	var seats := {}
	for i in b.get_u8():
		var slot := b.get_u8()
		var fl := b.get_u8()
		var act := b.get_u8()
		var act_id := b.get_u16()
		var car := b.get_u8()
		var seat := b.get_u8()
		var pos := _uq3(b)
		var yaw := b.get_u16() / 65535.0 * TAU
		var sp := b.get_u8() / 18.0
		var hp := b.get_u8()
		var dn := b.get_u8() / 20.0
		var rd := b.get_u16()
		var ste := b.get_8() / 120.0
		var p: Player = players.get(by_slot(slot))
		if p == null:
			continue
		if car == 255:
			car = -1
			seat = -1
		if p.car != car or p.seat != seat:
			var was := p.car
			p.set_seat(car, seat)
			Sfx.at("door", pos, -4.0)
			if car < 0:
				p.place(pos, yaw)
			if p == me:
				hist.clear()
				if car >= 0:
					lights_on = cars[car].lights
				_own_car(was)
				_own_car(car)
		if rd == 0xFFFF:
			rd = -1
		if p.ride != rd:
			p.set_ride(rd)
			p.place(pos, yaw)
			if p == me:
				hist.clear()
		p.hp = hp
		if p != me:
			p.down_t = dn
		if car >= 0:
			seats[Vector2i(car, seat)] = p.pid
		p.carrying = fl & 4 != 0
		p.meal = fl & 32 != 0
		p.act_id = act_id
		var safe := fl & 16 != 0
		if safe != p.safe:
			p.safe = safe
			if p == me:
				zone_changed.emit(safe)
		if p != me:
			p.act = act
			p.crouching = fl & 1 != 0
			p.grounded = fl & 2 == 0
			p.dancing = fl & 8 != 0
			if car < 0:
				p.track.push(t, pos, yaw, [sp, ste])
	while true:
		var i := b.get_u8()
		if i == 255:
			break
		var fl := b.get_u8()
		if i < cars.size() and cars[i] is Racer:
			(cars[i] as Racer).solid = b.get_u8() == 1
		var pos := _uq3(b)
		var yaw := b.get_u16() / 65535.0 * TAU
		var d := [b.get_8() / 200.0, b.get_16() / 100.0, b.get_8() / 12.0, b.get_8() / 300.0, b.get_8() / 300.0]
		if i >= cars.size():
			continue
		var c := cars[i]
		if c is Racer:                                          # 赛车侧滑快、压车角大，用另一套量程
			d[2] *= 3.0
			d[4] *= 2.4
		for s in 4:
			c.seats[s] = seats.get(Vector2i(i, s), 0)
		if c.remote:
			c.brake_on = fl & 1 != 0
			c.horn = fl & 2 != 0
			c.lights = fl & 4 != 0
			if c is Racer:
				(c as Racer).set_bits(fl >> 3)
		if not c is Racer:
			c.broke = fl >> 3
		c.track.push(t, pos, yaw, d)
	for i in range(half, b.get_u8(), 2):
		var an := b.get_u8()
		var pos := _uq3(b)
		var yaw := b.get_u8() / 255.0 * TAU
		if i < npcs.list.size():
			npcs.list[i].track.push(t, pos, yaw, [an])

## 自己开的车改为本地预测，别的车一律插值
func _own_car(i: int) -> void:
	if i < 0:
		return
	var c := cars[i]
	var mine := me.car == i and me.seat == 0
	if c.remote == not mine:
		return
	c.remote = not mine
	c.offset = Vector3.ZERO
	c.yaw_off = 0.0
	c.prev_x = c.global_transform
	c.cur_x = c.global_transform

func _client_tick() -> void:
	clock = now() + offset
	if me == null or not have_offset:
		return
	if race:
		race.client_tick()
	_reconcile()
	var f := _sample()
	_step(me, f)
	props.tick(Car.TICK)
	var driving := me.car >= 0 and me.seat == 0
	hist.append([f, cars[me.car].save_state() if driving else (me.save_state() if me.car < 0 else [])])
	if hist.size() > 90:
		hist.pop_front()
	if driving:
		var c := cars[me.car]
		c.commit_tick()
		if c.last_hit > 3.0 and c.bump_cd <= 0.0:
			c.bump_cd = 0.35
			cam.shake = minf(1.0, c.last_hit * 0.1)
	me.impact = 0.0
	me.commit_tick()
	sent.append(f)
	if sent.size() > 3:
		sent.pop_front()
	Net.send_input(InputFrame.pack(sent))

func _reconcile() -> void:
	if own.is_empty():
		return
	var o := own
	own = []
	while hist.size() > 0 and hist[0][0].seq < o[0]:
		hist.pop_front()
	var mode := 0 if me.car < 0 else (2 if me.seat != 0 else 3 if cars[me.car] is Racer else 1)
	if mode != o[1] or mode == 2:
		return
	var s: Array = o[2]
	var c: Car = cars[me.car] if mode == 1 or mode == 3 else null
	if hist.size() > 0 and hist[0][0].seq == o[0]:
		var h: Array = hist[0][1]
		if h.size() == s.size():
			var e: float = (h[0] as Vector3).distance_to(s[0])
			var ok: bool = e < 0.02 and (h[2] as Vector3).distance_to(s[2]) < 0.25 and absf(angle_difference(h[1], s[1])) < 0.02
			if mode == 0:
				ok = ok and (h[3] as Vector3).distance_to(s[3]) < 0.2 and h[7] == s[7] and absf(h[10] - s[10]) < 0.1 and absf(h[11] - s[11]) < 0.05
			if ok:
				return
			dbg.fix += 1
			if Settings.args.has("fixlog"):
				print("校正 模式%d 误差%.3f 速差%.3f 角差%.4f 本地%s 房主%s 重算%d步" % [mode, e, (h[2] as Vector3).distance_to(s[2]), angle_difference(h[1], s[1]), h, s, hist.size() - 1])
			dbg.fix_err = lerpf(dbg.fix_err, e, 0.1)
			dbg.fix_max = maxf(dbg.fix_max, e)
	# 回到房主认定的状态，把之后的操作重算一遍，画面上的差值慢慢抹平
	dbg.replay += hist.size()
	if mode == 0:
		var old := me.global_position
		me.load_state(s)
		for i in range(1, hist.size()):
			me.sim(hist[i][0])
			hist[i][1] = me.save_state()
		var d := me.global_position - old
		me.prev_p += d
		me.cur_p += d
		me.offset = me.offset - d if d.length() < 3.0 else Vector3.ZERO
	else:
		var old := c.global_position
		var oy := c.yaw
		c.load_state(s)
		props.replaying = true
		for i in range(1, hist.size()):
			var f: InputFrame = hist[i][0]
			if c is Racer:
				(c as Racer).drive(f)
			else:
				c.sim(f.my / 127.0, f.mx / 127.0, f.btn & InputFrame.JUMP != 0)
			hist[i][1] = c.save_state()
		props.replaying = false
		var d := c.global_position - old
		var dy := angle_difference(oy, c.yaw)
		c.prev_x = Transform3D(c.prev_x.basis.rotated(Vector3.UP, dy), c.prev_x.origin + d)
		c.cur_x = Transform3D(c.cur_x.basis.rotated(Vector3.UP, dy), c.cur_x.origin + d)
		if d.length() < 5.0:
			c.offset -= d
			c.yaw_off -= dy
		else:
			c.offset = Vector3.ZERO
			c.yaw_off = 0.0

func host_input(pid: int, raw: PackedByteArray) -> void:
	var p: Player = players.get(pid)
	if p == null:
		return
	p.last_input_ms = Time.get_ticks_msec()
	for f in InputFrame.unpack(raw):
		if f.seq > p.last_seq:
			if p.last_seq > 0 and f.seq - p.last_seq > 600:
				return
			p.last_seq = f.seq
			p.queue.append(f)
	while p.queue.size() > 24:
		p.queue.pop_front()

# ================= 交互 =================
## 能不能做某件事。提示和房主裁决共用，房主多给一点距离余量抵消延迟
func can(p: Player, kind: String, id: int, slack := 0.0) -> bool:
	var at := p.global_position
	if p.ride >= 0 or p.down_t > 0.0:
		return false
	if kind == "paint":
		return p.car >= 0 and p.seat == 0 and not cars[p.car].ai and at.distance_to(MapData.RESPRAY) < 4.5 + slack and absf(cars[p.car].speed()) < 1.0
	if p.car >= 0:
		return false
	match kind:
		"spot":
			return fun.can(p, id, slack)
		"up":
			return p.act != 0
		"open":
			return p.carrying and p.act == 0
		"hand":
			var q: Player = players.get(id)
			return p.carrying and p.act == 0 and q != null and q != p and not q.carrying and q.car < 0 and at.distance_to(q.global_position) < 2.0 + slack
		"talk":
			return p.act == 0 and id >= 0 and id < npcs.list.size() and npcs.list[id].lane == null and npcs.list[id].down_t <= 0.0 and at.distance_to(npcs.list[id].pos) < 2.4 + slack
	return false

## 当前按 E 会做什么：[kind, id, 提示文字]
func interaction(p: Player) -> Array:
	if can(p, "paint", 0):
		return ["paint", 0, "喷漆换色  ¥30"]
	if p.car >= 0:
		return []
	if p.act == Explore.SHOOT:
		return ["throw", 0, "出手"]
	if p.act != 0:
		return ["up", 0, "起来" if p.act in [Explore.SIT, Explore.LIE] else "停下"]
	for q: int in players:
		if can(p, "hand", q):
			return ["hand", q, "把快递递给 " + String(players[q].nick)]
	var best := -1
	var bd := 1e9
	for n in npcs.list:
		if can(p, "talk", n.id):
			var d := n.pos.distance_to(p.global_position)
			if d < bd:
				bd = d
				best = n.id
	var e := fun.near(p.global_position)
	if p.carrying and (e.is_empty() or e.k != "lift"):
		return ["open", 0, "拆快递"]
	if not e.is_empty() and (best < 0 or e.k != "sit" and e.p.distance_to(p.global_position) < bd + 0.6):
		return ["lift", e.lift, fun.label(e)] if e.k == "lift" else ["spot", e.id, "坐下吃饭" if e.k == "sit" and p.meal else fun.label(e)]
	return ["talk", best, "和%s说话" % npcs.list[best].title] if best >= 0 else []

func near_car(p: Player, slack := 0.0) -> Car:
	var best: Car = null
	var bd := 2.4 + slack
	for c in cars:
		if c is Racer:
			continue
		var d := c.global_transform.affine_inverse() * p.global_position
		var q := Vector2(maxf(0, absf(d.x) - c.spec.w * 0.5), maxf(0, absf(d.z) - c.spec.len * 0.5)).length()
		if q < bd and absf(d.y) < 1.6 and (not c.ai or absf(c.speed()) < 1.0):
			bd = q
			best = c
	return best

func host_act(pid: int, what: String, a: Array) -> void:
	var p: Player = players.get(pid)
	if what == "race":
		if p and race:
			race.host_act(p, a)
		return
	if race:
		if not what in ["chat", "outfit", "tp"]:                    # 比赛里不下车、不和路人互动
			return
	if p == null or (p.ride >= 0 or p.down_t > 0.0) and not what in ["ride", "chat", "unstuck", "tp", "outfit"]:
		return
	match what:
		"use":
			if a.size() != 2 or not a[0] is String or not a[1] is int or not can(p, a[0], a[1], 1.0):
				return
			match a[0]:
				"spot": fun.use(p, a[1])
				"up": p.finish()
				"open": fun.open_parcel(p)
				"hand": fun.hand(p, players[a[1]])
				"talk": npcs.talk(p, a[1])
				"paint": _paint(p)
		"put":
			if p.carrying:
				p.carrying = false
				p.set_meta("parcel", -999.0)
				Net.event("toast", ["快递先放回驿站了，随时能再取", 0], p.pid)
		"throw":
			if a.size() == 1 and a[0] is float:
				fun.throw(p, a[0])
		"lift":
			if a.size() == 2 and a[0] is int and a[1] is int:
				fun.lift(p, a[0], a[1])
		"ride":
			_ride_key(p, int(a[0]) if a.size() > 0 else -1)
		"hit":
			if a.size() == 1 and p.hit_cd <= 0.0 and can_swing(p):
				p.hit_cd = 0.55
				p.swing_k = clampi(int(a[0]), 0, 1)
				p.swing_t = 0.2
				Net.event("swing", [p.slot, p.swing_k])
		"car":
			_car_key(p, int(a[0]) if a.size() > 0 else -1)
		"seat":
			if a.size() > 0:
				_swap(p, int(a[0]))
		"chat":
			var t := str(a[0]).strip_edges().left(60) if a.size() > 0 else ""
			if t != "" and Time.get_ticks_msec() - int(p.get_meta("chat_ms", -9999)) > 400:
				p.set_meta("chat_ms", Time.get_ticks_msec())
				Net.event("chat", [p.slot, t])
		"unstuck":
			_unstuck(p)
		"tp":                                                  # 只供自动化测试，正式游戏不接受
			if Settings.args.has("cheat") and a.size() >= 2:
				var at := MapData.at(a[0], a[1]) + Vector3(0, 0.15, 0)
				if a.size() > 2:
					at.y = a[2]
				p.act = 0
				if p.car >= 0:
					cars[p.car].place(at, cars[p.car].yaw)
				else:
					p.place(at, p.yaw)
		"outfit":
			if a.size() > 0:
				Net.roster[pid].outfit = clampi(int(a[0]), 0, Avatar.OUTFITS.size() - 1)
				Net.event("outfit", [p.slot, Net.roster[pid].outfit])

func _tell(p: Player, t: String) -> void:
	Net.event("toast", [t, 0], p.pid)

func _car_key(p: Player, id: int) -> void:
	if p.act != 0:
		return
	if p.car >= 0:
		var c := cars[p.car]
		if c.vel.length() > 4.0:
			_tell(p, "车速太快，先停下来再下车")
			return
		var at := c.exit_spot(p.seat)
		c.seats[p.seat] = 0
		if p.seat == 0:
			c.idle_t = 0.0
		p.set_seat(-1, -1)
		p.place(at, c.yaw)
		p.last_ok = at
		Net.event("door", [at])
		return
	if id < 0 or id >= cars.size():
		return
	var c := cars[id]
	if near_car(p, 1.2) == null or p.global_position.distance_to(c.global_position) > 5.5:
		return
	if c.ai:
		_tell(p, "车里有人，换一辆吧")
		return
	if c.vel.length() > 3.0:
		_tell(p, "车还在动，等它停下")
		return
	var s := c.seats.find(0)
	if s < 0:
		_tell(p, "这辆车坐满了")
		return
	_sit(p, c, s)

func _sit(p: Player, c: Car, s: int) -> void:
	c.seats[s] = p.pid
	c.idle_t = 0.0
	p.set_seat(c.id, s)
	if p.pid == my_pid:
		lights_on = c.lights
	Net.event("door", [c.global_position])

func _swap(p: Player, s: int) -> void:
	if p.car < 0 or s < 0 or s > 3 or s == p.seat:
		return
	var c := cars[p.car]
	if c.seats[s] != 0:
		_tell(p, "这个座位有人")
		return
	if (s == 0 or p.seat == 0) and c.vel.length() > 2.0:
		_tell(p, "停车后才能换驾驶座")
		return
	c.seats[p.seat] = 0
	_sit(p, c, s)

func _paint(p: Player) -> void:
	if p.money < 30:
		_tell(p, "喷漆要 30 元，还差 %d 元。去认几个新地方，或者去投篮" % (30 - p.money))
		return
	var c := cars[p.car]
	add_money(p, -30, "喷漆")
	c.damage = 0.0
	Net.event("paint", [c.id, (c.color_i + 1) % MapData.PAINTS.size()])
	save_now()

func _unstuck(p: Player) -> void:
	if Time.get_ticks_msec() - int(p.get_meta("un_ms", -9999)) < 3000:
		return
	p.set_meta("un_ms", Time.get_ticks_msec())
	if p.car >= 0:
		if p.seat != 0:
			_tell(p, "让司机来按")
			return
		var c := cars[p.car]
		var best := Vector3.ZERO
		var by := 0.0
		var bd := 1e9
		for l in traffic.lanes:
			for i in range(0, l.n, 3):
				var q := Vector3(l.pts[i].x, MapData.H(l.pts[i].x, l.pts[i].y) + 0.02, l.pts[i].y)
				var d := q.distance_squared_to(c.global_position)
				if d < bd:
					var free := true
					for o in cars:
						free = free and (o == c or o.global_position.distance_to(q) > 6.0)
					if free:
						bd = d
						best = q
						var t := l.pts[(i + 1) % l.n] - l.pts[i]
						by = atan2(-t.x, -t.y)
		c.place(best, by)
		_tell(p, "车已回到最近的路上")
		return
	p.act = 0
	var g := npcs.graph.get_closest_point(Vector2(p.global_position.x, p.global_position.z))
	p.place(MapData.at(npcs.nodes[g].x, npcs.nodes[g].y) + Vector3(0, 0.05, 0), p.yaw)
	_tell(p, "已回到最近的人行道")

# ================= 事件（所有机器） =================
func on_event(what: String, a: Array) -> void:
	match what:
		"base":
			known = a[0].found.duplicate()
			if me == null and not host:
				set_meta("money", a[0].money)
			for i in mini(cars.size(), a[0].paints.size()):
				cars[i].repaint(a[0].paints[i])
			props.load_dump(a[0].loose)
			if race and a[0].has("race"):
				race.load_dump(a[0].race)
		"race":
			if race:
				race.on_event(a)
		"kn": props.on_down(a[0], a[1], a[2], a[3], a[4])
		"ks": trees.on_shake(a[0], a[1], a[2])
		"kb": props.on_bend(a[0], a[1], a[2])
		"kr": props.on_rest(a[0], a[1])
		"km": props.on_move(a[0], a[1], a[2], a[3])
		"kh": props.on_home(a[0])
		"kd": props.on_ride(a[0], a[1])
		"kl": props.on_left(a[0], a[1])
		"swing":
			var p: Player = players.get(by_slot(a[0]))
			if p:
				if not p.has_meta("sw"):                              # 自己按键时已经先挥过了
					p.swing(a[1])
					Sfx.at("whoosh", p.global_position, -8.0, randf_range(0.9, 1.1))
				p.remove_meta("sw")
		"ouch":
			var p: Player = players.get(by_slot(a[0]))
			if p:
				p.pain = clampf(float(a[1]) / 25.0, 0.35, 1.2)
				if p == me:
					cam.shake = maxf(cam.shake, clampf(float(a[1]) / 30.0, 0.15, 1.0))
		"fell":
			Sfx.at("body_fall", a[0], -3.0)
		"found":
			known = a[3]
			found.emit(a[0], a[1], a[2])
			Sfx.click("reward", -6.0)
		"lift":
			var l: Dictionary = MapData.logic.lifts[a[0]]
			if me:
				cam.pivot = me.global_position + Vector3(0, 1.5, 0)
				cam.yaw = float(l.s[a[1]][4]) + PI
			lifted.emit("%s %s" % [l.n, l.s[a[1]][0]])
		"ball":
			fun.show_ball(a[0], a[1], a[2], a[3])
		"volley":
			fun.show_volley(a[0], a[1])
		"money":
			if me:
				me.money = a[0]
			set_meta("money", a[0])
			money_changed.emit(a[1])
		"toast":
			toast.emit(a[0], a[1])
		"chat":
			var pid := by_slot(a[0])
			if players.has(pid):
				players[pid].say(a[1])
				chat.emit(players[pid].nick, a[0], a[1])
				Sfx.click("chat", -12.0)
		"say":
			var n := npcs.list[a[0]]
			n.bubble = a[1]
			n.bubble_t = 2.4 + String(a[1]).length() * 0.09
		"paint":
			cars[a[0]].repaint(a[1])
			Sfx.at("reward", cars[a[0]].global_position, -6.0, 1.3)
		"crash":
			Sfx.at("crash", a[0], clampf(-14.0 + a[1] * 1.6, -14.0, 3.0), randf_range(0.9, 1.1))
			if host and me and me.car >= 0 and a[0].distance_to(me.global_position) < 2.0:
				cam.shake = minf(1.0, a[1] * 0.1)
		"bump":
			Sfx.at(a[3] if a.size() > 3 else "bump", a[0], -4.0)
			if a.size() > 2 and int(a[2]) >= 0:
				var p: Player = players.get(by_slot(a[2]))
				if p:
					p.hit_t = 0.6
		"struck":
			fx.struck(a[0], a[1], a[2], a[3], a[4])
			npcs.struck_now(a[0], a[3], a[4], a[5])
		"door":
			if host:
				Sfx.at("door", a[0], -4.0)
		"sfx":
			Sfx.at(a[0], a[1], -2.0)
		"outfit":
			var p: Player = players.get(by_slot(a[0]))
			if p:
				p.dress(a[1])

func my_money() -> int:
	return me.money if host and me else int(get_meta("money", 0))

## 自己按下出拳或推：先在本机挥出去，算不算打中由房主定
func press_hit(k: int) -> void:
	if me == null or not can_swing(me) or me.swing_v > 0.05:
		return
	face_t = 0.3
	me.swing(k)
	me.set_meta("sw", true)
	Sfx.at("whoosh", me.global_position, -8.0, randf_range(0.9, 1.1))
	Net.act("hit", [k])

# ================= 显示 =================
var _lamp_t := 0.0

func _process(dt: float) -> void:
	var us := Time.get_ticks_usec()
	var frac := Engine.get_physics_interpolation_fraction()
	var rt := clock + frac * Car.TICK - DELAY if host else now() + offset - DELAY
	var eye := cam.global_position
	var lead := 0.0
	var mine: Car = null
	if not host and me and me.car >= 0 and me.seat == 0:
		mine = cars[me.car]
		lead = now() + offset + minf(0.2, Net.rtt() / 1000.0) + 0.03 + dt      # 我的操作到达房主时的房主时间
	for c in cars:
		# 进 40 米开始提前显示，出 56 米才收回，而且慢慢收：不然它在 40 米上下会前后来回跳
		c.led = mine != null and c != mine and c.global_position.distance_squared_to(mine.global_position) < (3136.0 if c.led else 1600.0)
		c.update_visual(dt, frac, rt, me != null and me.car == c.id, lead if mine != null and c != mine and (c.led or c.lead > 0.0) else 0.0)
	_fk("f车", us)
	for p: Player in players.values():
		if me != null and p != me:
			p.update_visual(dt, frac, rt, eye, self)
	if me:
		me.update_visual(dt, frac, rt, eye, self)
	if DisplayServer.get_name() == "headless":
		npcs.update_visual(dt, rt, eye)
		dbg.frame_us += Time.get_ticks_usec() - us
		return
	us = Time.get_ticks_usec()
	if race:
		race.show(dt, frac, rt)
	_fk("f赛道", us)
	us = Time.get_ticks_usec()
	cam.update(dt, me, race.cam_car() if race and race.active() else cars[me.car] if me and me.car >= 0 else null)
	_fk("f镜头", us)
	us = Time.get_ticks_usec()
	npcs.update_visual(dt, rt, eye)
	_fk("f行人", us)
	fun.update_visual(dt)
	_lamp_t -= dt
	if _lamp_t <= 0.0:
		_lamp_t = 0.2
		map.update_signals(rt)
	map.update_ambient(rt)
	dbg.frame_us += Time.get_ticks_usec() - us
