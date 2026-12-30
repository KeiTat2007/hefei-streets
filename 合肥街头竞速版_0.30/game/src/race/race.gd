class_name Race
extends Node
## 裁判：规则、发车、检查点、圈数、名次、成绩、重置。房主说了算，客户端照着事件显示。
## 三种玩法共用：race 比赛（单人或联机，可加电脑）、trial 计时赛、free 自由试车。

enum { LOBBY, GRID, RUN, DONE }
const MAX := 4                             ## 全场赛车最多几辆，真人加电脑合计。想改只改这一个数
const WAIT := 6.5                          ## 摆好车到发车之间多久，最后三秒倒数
const LATE := 45.0                         ## 头一个人完成以后最多再等多久（至少），另按头名用时的四成算
const TRAFFIC := ["关", "少", "正常"]
const DEFAULT := {"track": "tour", "laps": 0, "ai": 3, "level": 1, "traffic": 2, "people": true, "nos": true, "mix": 0}

signal changed                             ## 规则、选车、状态变了，大厅重画
signal note(text: String, kind: int)       ## 屏幕中间的短提示。0 普通 1 好 2 坏
signal passed(c: int, n: int, split: float)
signal lapped(c: int, lap: int, t: float, best: bool)
signal finished(c: int, place: int)
signal staged                              ## 车摆好了

class Row extends RefCounted:
	var c := 0                             ## 第几辆赛车，从 0 数
	var pid := 0                           ## 0 是电脑
	var name := ""
	var kind := "swift"
	var color := 0
	var level := -1
	var style := -1
	# 裁判
	var lap := 1
	var next := 0                          ## 下一道门
	var passed_s := 0.0                    ## 已经确认的路程
	var prog := 0.0                        ## 总路程，排名用
	var lap_t := 0.0                       ## 这一圈几时开始
	var laps: Array = []
	var best := 0.0
	var fin := -1.0                        ## 完成用时，-1 没完成
	var place := 0
	var out := ""                          ## 没完成的原因
	var last := Vector3.ZERO
	var hint := 0
	var bad_t := 0.0
	var wrong_t := 0.0
	var wrong := false
	var slow_t := 0.0
	var resets := 0
	var missed := 0
	var early := 0
	var gap := 0.0                         ## 离前一名多少秒
	var back := 0.0                        ## 后一名离我多少秒
	var marks := PackedFloat32Array()      ## 每 20 米经过的时刻
	var reset_cd := 0.0
	var miss_cd := 0.0
	var top := 0.0
	var falls := 0
	var hits := 0
	var ai: RaceAI

var w: World
var mode := "race"
var rules := DEFAULT.duplicate()
var state := LOBBY
var picks := {}                            ## 玩家 -> [车型, 颜色, 准备好没有]
var racers: Array[Racer] = []
var rows: Array[Row] = []                  ## 按发车顺序
var order: Array[Row] = []                 ## 按名次
var track: RaceTrack
var go_t := 0.0
var end_t := 0.0                           ## 头名完成后的截止时刻
var laps := 3
var said_three := 9
var shown: TrackShow
var seat_wait := {}
var ghost: RaceGhost                       ## 影子车，只在本机
var rs := RandomNumberGenerator.new()
var _warm := []                            ## 冲线后要用的车速表，还没算的
var watch := 0                             ## 旁观第几名
var best_store := {}
var stage_at := Vector3.ZERO
var reset_req := {}
var auto_drive := false                    ## 测试：玩家的车也交给电脑开
var test_ai := {}
var pilot: RaceAI                          ## 冲线以后替我开车的
var log_on := false                        ## 测试：记下电脑在哪儿、因为什么卡住
var log_lines: Array[String] = []

func setup(world: World) -> void:
	w = world
	mode = Net.game
	rs.randomize()
	for i in MAX:
		var r := Racer.new()
		w.add_child(r)
		r.setup(w.cars.size(), "", Vector3.ZERO, 0.0, i, "plate%d" % (i % 4))
		r.remote = not w.host
		if r.remote:
			r.track = Track.new()
		w.cars.append(r)
		racers.append(r)
	if w.host:
		for k: String in Settings.race:
			if rules.has(k) and typeof(rules[k]) == typeof(Settings.race[k]):
				rules[k] = Settings.race[k]
		rules.level = clampi(rules.level, 0, RaceAI.ULTRA)
		if mode != "race":
			rules.ai = 0
	track = RaceTrack.by_id(rules.track)
	ghost = RaceGhost.new()
	ghost.race = self
	ghost.w = w
	add_child(ghost)
	if DisplayServer.get_name() != "headless":
		shown = TrackShow.new()
		shown.race = self
		add_child(shown)

func now() -> float:
	return w.clock

func active() -> bool:
	return state != LOBBY

func my_row() -> Row:
	for r in rows:
		if r.pid == w.my_pid:
			return r
	return null

func row_of(c: int) -> Row:
	for r in rows:
		if r.c == c:
			return r
	return null

func racer(r: Row) -> Racer:
	return racers[r.c]

## 我的操作到房主那儿大概是几时。发车前踩油门车不动，两边都按这个算
func locked(car_id: int) -> bool:
	if state == RUN or mode == "free":
		return false
	if w.host:
		return state == GRID and w.clock < go_t
	var lead := minf(0.25, Net.rtt() / 1000.0) + 0.02
	return state == GRID and w.clock + lead < go_t

func laps_of(t: RaceTrack) -> int:
	return 1 if not t.closed else (int(rules.laps) if int(rules.laps) > 0 else t.laps)

# ================= 房主：规则和大厅 =================
func host_act(p: Player, a: Array) -> void:
	if a.is_empty() or not a[0] is String:
		return
	match a[0]:
		"rule":
			if p.pid != 1 or state != LOBBY or a.size() < 2 or not a[1] is Dictionary:
				return
			for k: String in a[1]:
				if rules.has(k) and typeof(a[1][k]) == typeof(rules[k]):
					rules[k] = a[1][k]
			rules.ai = clampi(rules.ai, 0, MAX - 1)
			rules.level = clampi(rules.level, 0, RaceAI.ULTRA)
			rules.traffic = clampi(rules.traffic, 0, 2)
			rules.laps = clampi(rules.laps, 0, 20)
			rules.track = RaceTrack.by_id(rules.track).id
			Settings.race = rules.duplicate()
			Settings.save_cfg()
			for k: int in picks:
				if k != 1:
					picks[k][2] = false                 # 规则变了，重新点准备
			_ev(["rules", rules, picks])
		"pick":
			if a.size() < 3 or not a[1] is String or not RaceCars.LIST.has(a[1]) or not a[2] is int:
				return
			var was: Array = picks.get(p.pid, ["", 0, false])
			picks[p.pid] = [a[1], clampi(a[2], 0, RaceCars.PAINTS.size() - 1), was[2]]
			_ev(["rules", rules, picks])
			if mode == "free" and state != LOBBY:
				_free_spawn(p)
		"ready":
			if picks.has(p.pid) and a.size() > 1:
				picks[p.pid][2] = a[1] == true
				_ev(["rules", rules, picks])
		"start":
			if p.pid == 1 and state == LOBBY and (waiting().is_empty() or a.size() > 1 and a[1] == true):
				host_start()
		"again":
			if p.pid == 1 and state != LOBBY:
				host_start()
		"lobby":
			if p.pid == 1 and state != LOBBY:
				host_lobby()
		"reset":
			var r := row_by_pid(p.pid)
			if r and r.reset_cd <= 0.0 and (state == RUN or state == DONE):      # 比完以后只有自动驾驶卡住时才会发过来
				reset_racer(r, "按键")
		"giveup":
			var r := row_by_pid(p.pid)
			if r and state == RUN and r.fin < 0.0 and r.out == "":
				r.out = "放弃"
				_ev(["out", r.c, r.out])

func row_by_pid(pid: int) -> Row:
	for r in rows:
		if r.pid == pid:
			return r
	return null

## 还没点准备的人
func waiting() -> Array:
	var out := []
	for pid: int in w.players:
		if pid != 1 and (not picks.has(pid) or not picks[pid][2]):
			out.append(w.players[pid].nick)
	return out

func _ev(a: Array, only := 0) -> void:
	Net.event("race", a, only)

func dump() -> Dictionary:
	return {"rules": rules, "picks": picks, "state": state, "grid": _grid_data() if state != LOBBY else {}, "go": go_t, "live": _live() if state != LOBBY else [], "mode": mode}

func load_dump(d: Dictionary) -> void:
	mode = d.mode
	rules = d.rules
	picks = d.picks
	track = RaceTrack.by_id(rules.track)
	if int(d.state) != LOBBY:
		_stage(d.grid)
		state = int(d.state)
		_take_live(d.live)
	_apply_street()
	changed.emit()

func host_joined(p: Player) -> void:
	if not picks.has(p.pid):
		picks[p.pid] = ["swift", posmod(p.slot, RaceCars.PAINTS.size()), false]
	_ev(["rules", rules, picks])

func host_left(p: Player) -> void:
	picks.erase(p.pid)
	var r := row_by_pid(p.pid)
	if r and r.fin < 0.0:
		r.out = "离开了"
		r.pid = -1
		racer(r).park()
		_ev(["out", r.c, r.out])
	elif r:
		r.pid = -1
	_ev(["rules", rules, picks])

## 摆车：人按成绩倒过来不好说，简单点：电脑在前、人在后，联机时人之间随机
func host_start() -> void:
	track = RaceTrack.by_id(rules.track)
	laps = laps_of(track)
	var ps := w.players.keys()
	if mode != "race":
		ps = [1]
	for i in range(ps.size() - 1, 0, -1):
		var j := rs.randi() % (i + 1)
		var t: int = ps[i]
		ps[i] = ps[j]
		ps[j] = t
	var bots: int = mini(int(rules.ai), MAX - ps.size()) if mode == "race" else 0
	var list := []
	var names := RaceAI.HANDLES.duplicate()
	var used := []
	for pid: int in ps:
		if not picks.has(pid):
			picks[pid] = ["swift", 0, true]
		used.append(picks[pid][1])
	for i in bots:
		var k: String = names[rs.randi() % names.size()]
		names.erase(k)
		var mix: Array = [RaceCars.ORDER, ["swift", "gale", "cloud", "lynx"], ["hawk", "hare"]][clampi(int(rules.mix), 0, 2)]
		var kind: String = test_ai.get("kind", mix[(i + rs.randi() % 2) % mix.size()] if int(rules.mix) else mix[(i * 5 + 1) % mix.size()])
		var col := i % RaceCars.PAINTS.size()
		for t in RaceCars.PAINTS.size():
			if not col in used:
				break
			col = (col + 1) % RaceCars.PAINTS.size()
		used.append(col)
		list.append({"pid": 0, "name": k, "kind": kind, "color": col, "level": rules.level})
	for pid: int in ps:
		list.append({"pid": pid, "name": w.players[pid].nick, "kind": picks[pid][0], "color": picks[pid][1], "level": -1})
	for i in list.size():
		list[i].c = i
		var g := track.grid(i)
		var at: Vector3 = g[0]
		at.y = _floor(at) + 0.02
		list[i].at = at
		list[i].yaw = g[1]
	_ev(["grid", {"track": track.id, "laps": laps, "rows": list, "go": w.clock + (WAIT if mode != "free" else 0.0), "rules": rules}])
	for p: Player in w.players.values():
		if p.car >= 0:
			w.cars[p.car].seats[p.seat] = 0
			p.set_seat(-1, -1)
	for r in rows:
		racers[r.c].seats.fill(0)
		if r.pid > 0:
			w._sit(w.players[r.pid], racer(r), 0)
	_clear_street(true)
	for r in rows:
		if r.level >= 0:
			r.ai = RaceAI.new()
			r.ai.setup(self, r, rs.randi())
		elif auto_drive:
			r.ai = RaceAI.new()
			r.level = int(rules.level)
			r.ai.setup(self, r, rs.randi())
			r.level = -1

func host_lobby() -> void:
	for p: Player in w.players.values():
		if p.car >= 0:
			w.cars[p.car].seats[p.seat] = 0
			p.set_seat(-1, -1)
		p.place(MapData.SPAWNS[p.slot], MapData.SPAWN_YAW)
		if p.pid != 1 and picks.has(p.pid):
			picks[p.pid][2] = false
	_ev(["lobby", picks])

func _free_spawn(p: Player) -> void:
	var r := row_by_pid(p.pid)
	if r == null:
		return
	var c := racer(r)
	r.kind = picks[p.pid][0]
	r.color = picks[p.pid][1]
	c.fit(r.kind, r.color)

func _floor(p: Vector3) -> float:
	var y := racers[0].ground_y(w.get_world_3d().direct_space_state, p + Vector3(0, 0.4, 0))
	return y if y > -50.0 else p.y

func _grid_data() -> Dictionary:
	var list := []
	for r in rows:
		list.append({"pid": r.pid, "name": r.name, "kind": r.kind, "color": r.color, "level": r.level, "c": r.c, "at": racer(r).global_position, "yaw": racer(r).yaw, "gone": r.pid < 0})
	return {"track": track.id, "laps": laps, "rows": list, "go": go_t, "rules": rules}

# ================= 所有机器：事件 =================
func on_event(a: Array) -> void:
	match a[0]:
		"rules":
			rules = a[1]
			picks = a[2]
			if state == LOBBY:
				track = RaceTrack.by_id(rules.track)
				_apply_street()
			changed.emit()
		"grid":
			_stage(a[1])
			_apply_street()
			staged.emit()
			changed.emit()
		"lobby":
			picks = a[1]
			_hand_back()
			state = LOBBY
			rows.clear()
			order.clear()
			for c in racers:
				c.park()
			changed.emit()
		"cp":
			var r := row_of(a[1])
			if r:
				if not w.host:
					r.next = a[2]
					r.lap = a[3]
				passed.emit(r.c, a[2], a[4])
		"lap":
			var r := row_of(a[1])
			if r:
				if not w.host:
					r.laps.append(a[3])
					r.best = a[3] if r.best <= 0.0 else minf(r.best, a[3])
				lapped.emit(r.c, a[2], a[3], a[4])
		"fin":
			var r := row_of(a[1])
			if r:
				r.fin = a[3]
				r.place = a[2]
				if a[4] > 0.0:
					r.best = a[4]
				if not w.host:
					end_t = a[5]
				racer(r).after = true
				if r.pid == w.my_pid:
					_take_over()
				elif r.ai:
					r.ai.go_cruise()
				finished.emit(r.c, a[2])
				changed.emit()
		"out":
			var r := row_of(a[1])
			if r:
				r.out = a[2]
				if a[2] == "离开了":
					r.pid = -1
					racer(r).park()
				changed.emit()
		"note":
			note.emit(a[1], a[2])
			if a[2] == 2:
				Sfx.click("ui_no", -8.0)
		"reset":
			var r := row_of(a[1])
			if r:
				var c := racer(r)
				if not w.host:
					c.place(a[2], a[3])
					c.vel = c.forward() * 8.0
					c.ghost_t = Racer.GHOST
				if r.pid == w.my_pid:
					w.hist.clear()
					w.cam.snap = true
					if pilot:
						pilot.place()
		"rs":
			if not w.host:
				_take_live(a[1])
		"done":
			state = DONE
			for r in rows:
				racer(r).after = true
				if r.ai and r.pid != w.my_pid:
					r.ai.go_cruise()
			_take_over()
			changed.emit()

## 冲线（或者时间到了）以后，我的车交给电脑接着开，镜头绕着它转。成绩已经定了，不再动
func _take_over() -> void:
	var r := my_row()
	if pilot or r == null or mode == "free" or not racer(r).active:
		return
	pilot = RaceAI.new()
	pilot.take_over(self, r)
	w.cam.guide = pilot
	w.cam.orb.start()

# Row 和 RaceAI 都是引用计数对象。换场或关闭游戏时主动断开相互引用。
func _release_drivers() -> void:
	for r in rows:
		r.ai = null

func _exit_tree() -> void:
	_release_drivers()

func _hand_back() -> void:
	_release_drivers()
	pilot = null
	w.cam.guide = null
	w.cam.orb.stop(w.cam)
	for c in racers:
		c.after = false

## 这个位置在不在赛道能开的宽度里（车身探进来一点也算）
func on_line(p: Vector3) -> bool:
	if track == null:
		return false
	var l := track.line
	var best := 900.0
	var at := -1
	for i in l.n:
		var d := Vector2(l.p[i].x - p.x, l.p[i].z - p.z).length_squared()
		if d < best and absf(l.p[i].y - p.y) < 3.0:
			best = d
			at = i
	if at < 0:
		return false
	var lat := l.t[at].cross(Vector2(p.x - l.p[at].x, p.z - l.p[at].z))
	return lat > -l.w[at * 4 + 2] - 1.0 and lat < l.w[at * 4 + 3] + 1.0

func ask_reset(r: Row) -> void:
	if w.host:
		reset_racer(r, "卡住")
	else:
		Net.act("race", ["reset"])

func _stage(d: Dictionary) -> void:
	_hand_back()
	rules = d.rules
	track = RaceTrack.by_id(d.track)
	laps = d.laps
	go_t = d.go
	end_t = 0.0
	said_three = 9
	rows.clear()
	order.clear()
	state = GRID
	for c in racers:
		c.park()
	for q: Dictionary in d.rows:
		var r := Row.new()
		r.c = q.c
		r.pid = q.pid
		r.name = q.name
		r.kind = q.kind
		r.color = q.color
		r.level = q.level
		if r.level >= 0:
			r.style = RaceAI.style_at(r.c, d.rows[0].name)
		var c := racers[r.c]
		c.fit(r.kind, r.color)
		c.nos_on = rules.nos
		c.nitro = 0.35 if rules.nos else 0.0
		c.level = r.level
		c.driver = r.name
		c.falls = 0
		if not q.get("gone", false):
			c.place(q.at, q.yaw)
			c.wake()
			c.home = Transform3D(Basis(Vector3.UP, q.yaw), q.at)
		r.last = c.global_position
		r.lap_t = go_t
		r.hint = track.line.ix(track.start_i - 6)
		r.place = r.c + 1
		if c.view:
			c.view.dress(r, w)
		rows.append(r)
		order.append(r)
	if shown:
		shown.build(track)
	_warm = RaceAI.warm_list(self)
	w.cam.snap = true
	watch = 0

## 车流和行人的开关
func _apply_street() -> void:
	w.traffic.set_level(int(rules.traffic))
	w.npcs.set_off(not bool(rules.people))

# ================= 房主：每步 =================
func host_tick() -> void:
	if state == LOBBY:
		return
	if state == GRID:
		if w.tick % 20 == 0:
			_clear_street(false)
		for r in rows:                                      # 倒数里踩油门不动，记下来
			if r.pid > 0 and r.early == 0 and racers[r.c].throttle_in > 0.2:
				r.early = 1
		if w.clock >= go_t:
			state = RUN
			for r in rows:
				r.last = racer(r).global_position
	for r in rows:
		var c := racer(r)
		if not c.active:
			continue
		if c.after:                                             # 比完的车和还在比的互不碰撞
			c.ghost_t = 999.0
		if r.ai and (r.pid <= 0 or auto_drive and not (pilot and r.pid == w.my_pid)):
			var f := r.ai.step(Car.TICK)
			if state == GRID:
				f.btn |= InputFrame.LOCK
				f.my = 90 if go_t - w.clock < 1.2 else 0
				f.mx = 0
			c.drive(f)
	if w.tick % 3 == 0:
		for r in rows:
			racer(r).draft_in = draft_for(racer(r))
	if state == DONE:
		for r in rows:
			_judge(r)
	if state == RUN:
		for r in rows:
			_judge(r)
		if w.tick % 6 == 0:
			_rank()
		if w.tick % 12 == 0 and Net.mode == Net.Mode.HOST:
			_ev(["rs", _live()])
		if mode != "free":
			_maybe_end()

## 跟在别的赛车正后方有尾流
func draft_for(c: Racer) -> float:
	if not c.active or c.speed() < 18.0 or c.ghost_t > 0.0:
		return 0.0
	var f := c.forward()
	var best := 0.0
	for o in racers:
		if o == c or not o.active or o.speed() < 15.0 or o.after:
			continue
		var r := o.global_position - c.global_position
		var al := r.dot(f)
		if al < 3.0 or al > 26.0 or absf(r.y) > 2.5:
			continue
		if absf(r.dot(Vector3(-f.z, 0, f.x))) < 1.5 + al * 0.03 and o.forward().dot(f) > 0.92:
			best = maxf(best, clampf(1.15 - al / 26.0, 0.0, 1.0) * (0.7 if o.bike else 1.0))
	return best

func _judge(r: Row) -> void:
	var c := racer(r)
	if not c.active:
		return
	r.reset_cd = maxf(0.0, r.reset_cd - Car.TICK)
	r.miss_cd = maxf(0.0, r.miss_cd - Car.TICK)
	if r.fin < 0.0 and r.out == "":                              # 冲线以后成绩单就不再动了
		r.top = maxf(r.top, c.vel.length())
		r.falls = c.falls
		if c.last_hit > 3.0 and c.bump_cd <= 0.0:
			r.hits += 1
	var at := c.global_position
	var was := r.last
	r.last = at
	# 掉下去、出界、撞散架：自己送回来
	var bad := not MapData.in_bounds(at) or c.air_t > 4.0 or at.y < MapData.H(at.x, at.z) - 14.0
	r.bad_t = r.bad_t + Car.TICK if bad else 0.0
	if r.bad_t > 0.35:
		reset_racer(r, "出界")
		return
	if mode == "free" or state != RUN or r.fin >= 0.0 or r.out != "" or at.distance_squared_to(was) > 100.0:
		return
	var f := track.cross(r.next, was, at)
	if f >= 0.0:
		_pass(r, f)
	elif f == -2.0 and r.miss_cd <= 0.0:
		_miss(r, r.next)
	elif track.gates() > 1:
		var g := (r.next + 1) % track.gates()
		var f2 := track.cross(g, was, at)
		if f2 >= 0.0 and r.miss_cd <= 0.0 and not (r.next == 0 and g != 1):
			_miss(r, r.next)

func _miss(r: Row, n: int) -> void:
	r.missed += 1
	r.miss_cd = 4.0
	if r.pid > 0:
		_ev(["note", "漏了%s，掉头补上才算" % gate_name(n), 2], r.pid)

func gate_name(n: int) -> String:
	return "起点线" if track.closed and n == track.gates() - 1 else ("终点" if not track.closed and n == track.gates() - 1 else "第 %d 个检查点" % (n + 1))

func _pass(r: Row, f: float) -> void:
	var t := w.clock - Car.TICK * (1.0 - f) - go_t
	var n := r.next
	r.next += 1
	r.passed_s = (r.lap - 1) * track.line.len + track.gate_s(n) - track.line.s[track.start_i]
	if r.next >= track.gates():
		r.next = 0
		var lt := t - (r.lap_t - go_t)
		r.lap_t = go_t + t
		r.laps.append(lt)
		var is_best := r.best <= 0.0 or lt < r.best
		if is_best:
			r.best = lt
		_ev(["lap", r.c, r.lap, lt, is_best])
		if r.lap >= laps:
			var pl := 1
			for o in rows:
				if o != r and o.fin >= 0.0:
					pl += 1
			r.fin = t
			r.place = pl
			if end_t <= 0.0:
				end_t = w.clock + maxf(LATE, t * 0.4)
			racer(r).ghost_t = 999.0
			_ev(["fin", r.c, pl, t, r.best, end_t])
			_rank()
			return
		r.lap += 1
	_ev(["cp", r.c, r.next, r.lap, t])

func _rank() -> void:
	for r in rows:
		if r.fin >= 0.0 or r.out == "离开了":
			continue
		var c := racer(r)
		var g0 := track.gate_s(r.next - 1) if r.next > 0 else track.line.s[track.start_i]
		var g1 := track.gate_s(r.next)
		var i0: int = track.gate(r.next - 1).i if r.next > 0 else track.start_i
		var span := ceili((g1 - g0) / RaceTrack.STEP) + 2
		# 只在上一道门和下一道门之间找最近的一点；抄近路也按它算
		var pr := track.line.project(c.global_position, r.hint, 10, 16)
		if float(pr[3]) > 25.0 or w.tick % 30 == 0:
			pr = track.line.project(c.global_position, i0, 14 if r.lap == 1 and r.next == 0 else 2, span)
		r.hint = pr[0]
		var s: float = pr[1] - g0
		if r.lap == 1 and r.next == 0 and track.closed and s > track.line.len * 0.5:
			s -= track.line.len
		elif s < -track.line.len * 0.5:
			s += track.line.len
		r.prog = (r.lap - 1) * track.line.len + (g0 - track.line.s[track.start_i]) + clampf(s, -60.0, g1 - g0 - 0.5)
		var m := int(maxf(0.0, r.prog) / 20.0)
		while r.marks.size() <= m:
			r.marks.append(w.clock)
		# 逆行：贴着推荐线、车头速度却朝回走
		var tt := track.line.t[r.hint]
		var back := c.vel.x * tt.x + c.vel.z * tt.y
		r.wrong_t = r.wrong_t + 0.1 if back < -4.0 and float(pr[3]) < 16.0 else 0.0
		r.wrong = r.wrong_t > 1.0
	order.sort_custom(func(a: Row, b: Row) -> bool:
		if (a.out == "") != (b.out == ""):
			return a.out == ""
		if a.fin >= 0.0 or b.fin >= 0.0:
			return b.fin < 0.0 or a.fin >= 0.0 and a.fin < b.fin
		return a.prog > b.prog)
	for i in order.size():
		var r := order[i]
		r.place = i + 1
		r.gap = 0.0
		if i > 0 and r.fin < 0.0:
			r.gap = _behind(order[i - 1], r)
			order[i - 1].back = r.gap
	if not order.is_empty():
		order[-1].back = 0.0

## b 到现在的位置，比 a 晚几秒
func _behind(a: Row, b: Row) -> float:
	var m := int(maxf(0.0, b.prog) / 20.0)
	return maxf(0.0, w.clock - a.marks[m]) if m < a.marks.size() else 0.0

func _live() -> Array:
	var out := []
	for r in rows:
		out.append([r.c, r.lap, r.next, r.prog, r.place, r.gap, r.back, r.fin, r.out, r.wrong, r.lap_t, r.best, r.resets])
	return out

func _take_live(a: Array) -> void:
	for q: Array in a:
		var r := row_of(q[0])
		if r == null:
			continue
		r.lap = q[1]; r.next = q[2]; r.prog = q[3]; r.place = q[4]; r.gap = q[5]; r.back = q[6]
		if q[7] >= 0.0:
			racer(r).after = true
		r.fin = q[7]; r.out = q[8]; r.wrong = q[9]; r.lap_t = q[10]; r.best = q[11]; r.resets = q[12]
	order.sort_custom(func(x: Row, y: Row) -> bool: return x.place < y.place)
	if state == GRID and w.clock > go_t + 0.5:
		state = RUN

func _maybe_end() -> void:
	var left := 0
	for r in rows:
		if r.fin < 0.0 and r.out == "":
			left += 1
	if left > 0 and (end_t <= 0.0 or w.clock < end_t):
		return
	for r in rows:
		if r.fin < 0.0 and r.out == "":
			r.out = "超时"
			_ev(["out", r.c, r.out])
	_rank()
	if Net.mode == Net.Mode.HOST:
		_ev(["rs", _live()])
	_ev(["done"])

# ================= 重置 =================
## 放回上一个检查点（还没过第一个就回起跑线），挑一块没有车和人的地方，给一点初速度
func reset_racer(r: Row, why: String) -> void:
	var c := racer(r)
	var base: int = track.start_i if r.next == 0 and r.lap == 1 else (int(track.gate(r.next - 1).i) if r.next > 0 else track.start_i)
	var ln := track.line
	if c.after:                                                    # 比完以后：放回离得最近的路上
		var fw := c.forward()
		var a := RaceAI.route_near(track, c.global_position, Vector2(fw.x, fw.z).normalized())
		ln = a[0]
		base = a[1]
	elif mode == "free":
		base = track.line.find(c.global_position)
	var spot := Vector3.INF
	var yaw := 0.0
	for tight in [6.0, 4.0]:
		for back: int in [1, 3, 5, 7, 9, 12, -2, -4]:                 # 往前几个点（每点 3 米），实在不行往后
			var i := ln.ix(base + back)
			for side: float in [0.0, -2.2, 2.2, -3.8, 3.8]:
				if side < -ln.w[i * 4] + 1.1 or side > ln.w[i * 4 + 1] - 1.1:
					continue
				var q := ln.side(i, side)
				q.y = _floor(q)
				if absf(q.y - ln.p[i].y) < 1.2 and _free(q, c, tight):
					spot = q
					yaw = ln.yaw_at(i)
					break
			if spot != Vector3.INF:
				break
		if spot != Vector3.INF:
			break
	if spot == Vector3.INF:
		var i := ln.ix(base + 1)
		spot = ln.p[i]
		spot.y = _floor(spot)
		yaw = ln.yaw_at(i)
	c.place(spot + Vector3(0, 0.03, 0), yaw)
	c.vel = c.forward() * 8.0
	c.ghost_t = Racer.GHOST
	c._layers()
	r.last = c.global_position
	r.bad_t = 0.0
	if c.after:
		c.after_resets += 1
	else:
		r.resets += 1
		r.hint = track.line.ix(base + 1)
	r.reset_cd = 1.5
	if r.ai:
		r.ai.place()
	_ev(["reset", r.c, c.global_position, yaw, why])

func _free(q: Vector3, me: Car, rad: float) -> bool:
	for o in w.cars:
		if o == me or o is Racer and not (o as Racer).active:
			continue
		if o.global_position.distance_to(q) < rad + float(o.spec.len) * 0.35 or (o.global_position + o.vel * 0.8).distance_to(q) < rad:
			return false
	if not w.npcs.off:
		for n in w.npcs.list:
			if absf(n.pos.x - q.x) < 3.0 and absf(n.pos.z - q.z) < 3.0 and absf(n.pos.y - q.y) < 2.0:
				return false
	return true

## 发车区和起跑后第一段路，把街上的车和过街的人请走
func _clear_street(first: bool) -> void:
	var l := track.line
	var pts: Array[Vector3] = []
	for o in range(-20, 32, 3):
		pts.append(l.p[l.ix(track.start_i + o)])
	w.traffic.clear_zone(pts, 14.0, first)
	w.npcs.clear_zone(pts, 9.0)
	if first:
		w.props.tidy()

func client_tick() -> void:
	if state == GRID and w.clock >= go_t:
		state = RUN
	if w.me and w.me.car >= 0 and w.cars[w.me.car] is Racer:
		var c := w.cars[w.me.car] as Racer
		if w.seq % 3 == 0:
			c.draft_in = draft_for(c)

## 每帧：倒数的声音、赛道标志、旁观
func show(dt: float, frac: float, _rt: float) -> void:
	ghost.tick(dt, (w.clock + (frac - 1.0) * Car.TICK if w.host else w.now() + w.offset - Car.TICK) - go_t, w.cam)
	if _warm:
		var e: Array = _warm.pop_back()
		RaceAI.new().warm(self, e[0], e[1])
	if state == GRID or state == RUN:
		var left := go_t - w.clock
		var n := ceili(left)
		if n < said_three and n <= 3 and n >= 0 and left > -0.5:
			said_three = n
			Sfx.click("race_go" if n == 0 else "race_tick", -4.0)
			Radio.duck(-9.0 if n > 0 else -6.0, 1.1)
	if shown:
		shown.tick(dt)

## 镜头跟谁：自己的车，否则跟旁观的那一位
func cam_car() -> Racer:
	if state == LOBBY:
		return null
	var r := my_row()
	if r and racer(r).active and not (r.out != "" and r.out != "放弃"):
		return racer(r)
	if order.is_empty():
		return null
	for k in order.size():
		var o := order[posmod(watch + k, order.size())]
		if racer(o).active:
			return racer(o)
	return null

# ================= 操作 =================
## 键盘和手柄都量化进同一份 InputFrame。大厅里、开着菜单时不响应
var pad_live := false                      ## 最近一次操作来自手柄
func sample(f: InputFrame, lock: bool) -> void:
	f.set_move(Vector2.ZERO, w.cam.yaw)
	if pilot and w.me and w.me.car >= 0:                            # 冲线以后：和键盘走同一条路，单机、房主、客户端都一样
		var g := pilot.step(Car.TICK)
		f.mx = g.mx
		f.my = g.my
		f.btn = InputFrame.LIGHTS if w.lights_on else 0
		return
	if lock or state == LOBBY or w.me == null or w.me.car < 0:
		return
	var st := Input.get_axis("left", "right")
	var thr := Input.get_axis("back", "fwd")
	if st != 0.0 or thr != 0.0:
		pad_live = false
	var b := 0
	if Input.is_action_pressed("jump"): b |= InputFrame.JUMP
	if Input.is_action_pressed("sprint"): b |= InputFrame.SPRINT
	if Input.is_action_pressed("horn"): b |= InputFrame.HORN
	for d: int in Input.get_connected_joypads():
		var x := Input.get_joy_axis(d, JOY_AXIS_LEFT_X)
		var gas := Input.get_joy_axis(d, JOY_AXIS_TRIGGER_RIGHT) - Input.get_joy_axis(d, JOY_AXIS_TRIGGER_LEFT)
		if Input.is_joy_button_pressed(d, JOY_BUTTON_DPAD_LEFT): x = -1.0
		if Input.is_joy_button_pressed(d, JOY_BUTTON_DPAD_RIGHT): x = 1.0
		var ax := maxf(0.0, absf(x) - 0.10) / 0.90
		if ax > 0.0 and st == 0.0:
			st = signf(x) * pow(ax, 1.5)
			pad_live = true
		if absf(gas) > 0.04 and thr == 0.0:
			thr = clampf(gas * 1.04, -1.0, 1.0)
			pad_live = true
		if Input.is_joy_button_pressed(d, JOY_BUTTON_A): b |= InputFrame.JUMP
		if Input.is_joy_button_pressed(d, JOY_BUTTON_X) or Input.is_joy_button_pressed(d, JOY_BUTTON_RIGHT_SHOULDER): b |= InputFrame.SPRINT
		if Input.is_joy_button_pressed(d, JOY_BUTTON_LEFT_STICK): b |= InputFrame.HORN
	f.set_move(Vector2(st, thr), w.cam.yaw)
	f.btn = b | (InputFrame.LIGHTS if w.lights_on else 0)
	if locked(w.me.car):
		f.btn |= InputFrame.LOCK
