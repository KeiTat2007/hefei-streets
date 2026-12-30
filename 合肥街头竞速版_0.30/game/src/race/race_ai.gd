class_name RaceAI
extends RefCounted
## 电脑车手。只给出油门、方向、手刹、氮气，和玩家走同一份 Racer.drive()，没有额外的动力，也不会穿墙或瞬移。
## 难度控制用到多少抓地、反应和预判，风格控制在相近的方案之间偏向哪一个。
const NAMES := ["简单", "普通", "困难", "大师", "Ultra"]
const ULTRA := 4
const LV := [
	{"pace": 0.71, "slide": 0.08, "thr": 0.94, "brk": 0.76, "top": 0.90, "lag": 0.090, "wob": 0.14, "nos": 0.60, "alt": 0.32},
	{"pace": 0.79, "slide": 0.10, "thr": 0.96, "brk": 0.83, "top": 0.97, "lag": 0.071, "wob": 0.10, "nos": 0.72, "alt": 0.48},
	{"pace": 0.91, "slide": 0.14, "thr": 0.98, "brk": 0.89, "top": 1.04, "lag": 0.055, "wob": 0.07, "nos": 0.83, "alt": 0.66},
	{"pace": 1.01, "slide": 0.19, "thr": 1.0, "brk": 0.945, "top": 1.10, "lag": 0.040, "wob": 0.015, "nos": 0.93, "alt": 0.87},
	{"pace": 1.09, "slide": 0.22, "thr": 1.0, "brk": 1.01, "top": 1.14, "lag": 0.025, "wob": 0.0, "nos": 1.0, "alt": 1.0},
]
const STYLES := ["激进", "稳健", "策略", "防守", "均衡"]
# 风险偏好、弯心距离、氮气储备、护线意愿、近路偏好
const TRAITS := [
	{"risk": 0.95, "apex": 0.80, "reserve": 0.03, "guard": 0.60, "cut": 0.18},
	{"risk": -0.90, "apex": 0.23, "reserve": 0.14, "guard": 0.25, "cut": -0.25},
	{"risk": -0.10, "apex": 0.49, "reserve": 0.30, "guard": 0.38, "cut": 0.40},
	{"risk": 0.10, "apex": 0.62, "reserve": 0.19, "guard": 1.0, "cut": -0.14},
	{"risk": 0.0, "apex": 0.45, "reserve": 0.11, "guard": 0.50, "cut": 0.0},
]

## 全部机器从同一份发车名单推导。后加入、重连不重抽，也不改变选车随机序列。
static func style_at(slot: int, first: String) -> int:
	var idx := maxi(0, HANDLES.find(first))
	return posmod(idx + slot * (2 if idx < 5 else 3), STYLES.size())

## 比完以后接着开的样子：不抢，稳，比比赛慢一点
const CRUISE := {"pace": 0.70, "thr": 0.80, "brk": 0.55, "top": 0.72, "lag": 0.06, "wob": 0.12, "err": 1e9, "nos": 0.0, "alt": 0.0}
const HANDLES := ["阿黄", "小庐", "铁四局", "老城隍", "逍遥津", "杏花", "大蜀山", "包河", "南淝", "三孝口", "四牌楼", "淮河路"]

var c: Racer
var race: Race
var row: Race.Row
var q: Dictionary
var rs := RandomNumberGenerator.new()
var line: RaceTrack.Line
var alt := -1
var i := 0                              ## 在 line 上的位置
var prof: PackedFloat32Array
var off := 0.0                          ## 现在横移多少，右为正
var want_off := 0.0
var cap_v := 999.0                      ## 前面有车跟着走时的限速
var wob_t := 0.0
var wob := 0.0
var skill := 0
var style := 4
var traits: Dictionary = TRAITS[4]
var pass_side := 0.0
var hold_pass := 0.0
var guard_cd := 0.0
var guard_t := 0.0
var guard_line := 0.0
var attack := false
var finish_push := false
var close_race := false
var corner_load := 0.0
var edge := false
var pass_count := 0
var guards := 0
var shortcuts := 0
var trouble := -1                       ## 自己曾经在主线上卡过的位置
var last_miss := 0
var stuck_t := 0.0
var back_t := 0.0
var tries := 0
var turn := 0.0
var f := InputFrame.new()
var thr_o := 0.0
var st_o := 0.0
var stucks := 0
var skipped := {}
var force := -1                           ## 测试：只走第几条近路；-2 一条也不走
var next_alt := -1                       ## 决定了要走、还没到岔口的近路
var alt_v := 20.0                        ## 拐进去的速度
var side_pref := 0.0
var calm := 0.0
var wall := Vector3.ZERO                 ## 刚才卡在什么东西上
var wall_t := 0.0
var lat_now := 0.0
var blk := []                            ## 测试用：现在是谁挡着
var cruise := false                      ## 比完了，接着兜风
var hard: PackedFloat32Array             ## 兜风时：真要刹车才会撞上弯的速度线，没到它就只松油门
var tk := 0
var devi := 0.0                          ## 测试用：离走线最远偏过多少

const Pace = preload("res://src/race/pace.gd")
static var guide: RaceTrack.Line
static var inside: RaceTrack.Line
var bypass := false
var flying := false
var attack_prof := PackedFloat32Array()
var room_t := 0.0
var conflict_t := 0.0
var open_pace := PackedFloat32Array()
var hot := false
var compromised := false
var settle_t := 0.0
var open_route := false
var detour := false
var duel := false                       ## 竞速车辆共用铺装线，窄门处需要判断是否可以同时通过
# 可以在车阵散开后立即使用单车制动点的路段。其余赛道沿用实测更快或更稳定的比赛曲线。
const OPEN_COURSES := ["grand", "cross", "wouter", "north", "lakes", "wring"]
static var gates := PackedInt32Array()
var express := false
var slow_turns := false
var wall_turns := false
var course: Dictionary = {}
var sectors := PackedFloat32Array()
var contest := false
var single_file := false
var confined := false
var local_line := false
var queue_t := 0.0
var filter_side := 0.0
var traffic_line := 0.0
var pass_factor := 1.0
var nos_factor := 1.0
var tow_factor := 0.58
var evade_side := 0.0
var evade_t := 0.0
var dash := false
var dense := false
var open_junctions := false
var traffic_zones := PackedFloat32Array()
var exit_gain := 0.0
const EXIT_SHARE := {
	"grand":0.95, "outer":0.95, "jinzhai":0.95, "north":0.95, "alley":0.95, "wsouth":0.95,
	"landmark":0.58, "wtour":0.58, "cross":0.58, "sprint":0.58, "wouter":0.58, "ring":0.58, "lakes":0.58
}

func _guide() -> RaceTrack.Line:
	if guide == null:
		var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/pace_tour.json"))
		guide = RaceTrack.Line.new()
		guide.fill(d.p, d.w, d.k, false)
		gates = PackedInt32Array(d.g)
	if bypass:
		if inside == null:
			var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/attack_field.json"))
			assert(PackedInt32Array(d.g) == gates)
			inside = RaceTrack.Line.new()
			inside.fill(d.p, d.w, d.k, false)
		return inside
	return guide

func setup(r: Race, rw: Race.Row, seed_: int) -> void:
	race = r
	row = rw
	c = r.racers[rw.c]
	skill = clampi(rw.level, 0, ULTRA)
	style = rw.style if rw.style >= 0 else 4
	traits = TRAITS[style]
	q = LV[skill].duplicate()
	# 把风格差控制在档内，Ultra 的弯速和制动力只取决于车和路。
	if skill < ULTRA:
		q.brk = float(q.brk) + 0.022 * float(traits.risk)
		q.pace = float(q.pace) + 0.009 * float(traits.risk)
	rs.seed = seed_
	express = r.track.id == "tour"
	hot = express and skill == ULTRA and c.key == "swift"
	# 车阵密集时，各车在第九道门前分流。没有并行车道需求时轻锋优先留在抓地更好的铺装路。
	var traffic := int(r.rules.traffic)
	open_route = express and traffic > 0 and (traffic == 1 or r.rows.size() <= 1)
	bypass = express and traffic > 0 and not (hot and open_route)
	flying = hot and not bypass
	duel = express and traffic == 0 and r.rows.size() > 1
	slow_turns = r.track.id in ["wring", "wtour"]
	# 西区几条路线从墙边连续转向。宽路把车身主动移到外侧反而会错过入弯点。
	wall_turns = slow_turns or r.track.id in ["grand", "cross"]
	q["tight"] = slow_turns
	q["walls"] = wall_turns
	dash = r.track.id == "dash"
	if dash:
		# 直线冲刺没有刹车点。低档更早停止连续加速，区分各档的冲刺策略。
		q.top = [0.84, 0.90, 0.96, 1.02, 1.14][skill]
	if express and c.key == "swift" and skill < ULTRA:
		# 各档都尽早回油，保留本档的制动和抓地余量。
		q.pace += [0.060, 0.079, 0.046, 0.040][skill]
		q.brk += [0.040, 0.040, 0.030, 0.025][skill]
		q.thr = minf(1.0, float(q.thr) + 0.025)
	contest = r.rows.size() > 1 or int(r.rules.traffic) > 0
	dense = int(r.rules.traffic) >= 2
	# 高速路横穿车辆的相对速度大，在开阔的十字路口才长距离外推。
	open_junctions = dense and r.track.id in ["dash","wouter","cross","north","lakes","wtour","wsouth","wring","ring","alley"]
	if (not contest or dense and r.track.id in ["cross","wtour","lakes"]) and not express and not c.bike:
		exit_gain = float(EXIT_SHARE.get(r.track.id, 0.0)) * [0.26, 0.38, 0.55, 0.76, 1.0][skill]
	# 街巷门洞只能容一车。大路的收线区仍允许绕行社会车辆。
	confined = r.track.id in ["wsouth", "alley", "cross", "sprint", "wtour"]
	if not express:
		course = Pace.course(r.track.id)
		local_line = bool(course.get("local", false))
		sectors = Pace.prepare(r.track.id, r.track.line.n, skill)
		pass_factor = float(course.get("pass", 1.0))
		tow_factor = float(course.get("tow", 0.58))
		nos_factor = float(course.get("nos", 1.0))
	line = _guide() if express else race.track.line
	_profile()
	if dense:
		traffic_zones = Pace.traffic_plan(r.track.id, line, c)
	i = line.project(c.global_position, line.ix(r.track.start_i - 8), 14, 10)[0]
	off = line.project(c.global_position, i, 2, 2)[2]
	want_off = off
	side_pref = off
	calm = 2.6

## 冲线以后从真人手里接过来：位置、方向盘、油门都从现在的样子接着走
func take_over(r: Race, rw: Race.Row) -> void:
	race = r
	row = rw
	c = r.racers[rw.c]
	rs.seed = rw.c + 11
	line = r.track.line
	st_o = c.sn
	thr_o = clampf(c.throttle_in, 0.0, 1.0)
	_set_cruise()

func go_cruise() -> void:
	if not cruise:
		_set_cruise()

func _set_cruise() -> void:
	cruise = true
	contest = false
	single_file = false
	traffic_line = 0.0
	sectors.clear()
	express = false
	bypass = false
	flying = false
	hot = false
	open_route = false
	duel = false
	detour = false
	q = CRUISE
	force = -2
	next_alt = -1
	alt = -1
	_clear_duel()
	calm = 0.0
	stuck_t = 0.0
	back_t = 0.0
	tries = 0
	wob = 0.0
	tk = 0
	place()
	off = clampf(line.project(c.global_position, i, 2, 2)[2], -6.0, 6.0)

## 比完以后跑哪条线：环形赛道就是它自己；点到点的跑到头以后，换到最近、方向最顺的一条环形赛道上
static func route_near(t: RaceTrack, p: Vector3, dir: Vector2) -> Array:
	var a := _near(t.line, p, dir)
	if t.closed or a[1] < t.line.n - 6 and a[2] < 40.0:
		return [t.line, a[1]]
	var best := a
	best[2] = 1e18
	for o in RaceTrack.all():
		if o.closed:
			var b := _near(o.line, p, dir)
			if b[2] < best[2]:
				best = b
	return [best[0], best[1]]

static func _near(l: RaceTrack.Line, p: Vector3, dir: Vector2) -> Array:
	var best := 0
	var bd := 1e18
	for j in l.n:
		var g := l.p[j]
		var dy := absf(p.y - g.y)
		var d := Vector2(p.x - g.x, p.z - g.z).length() + (dy * 6.0 if dy > 2.5 else 0.0)
		if d < bd:
			d += 14.0 * (1.0 - l.t[j].dot(dir))
			if d < bd:
				bd = d
				best = j
	return [l, best, bd]

## 沿着要走的线往前 d 米是哪儿、朝哪儿。给环绕镜头提前看路用
func ahead(d: float) -> Array:
	var u := d / RaceTrack.STEP
	var j := i + int(u)
	return [line.side(j, off).lerp(line.side(j + 1, off), u - int(u)), line.yaw_at(j)]

## 照现在的打算，往后每隔 sec 秒会开到哪儿：相对现在的位移和朝向。弯前会收油，不能拿现在的车速一直往前推
func path(sec: float, n: int, v: float, mv: PackedVector3Array, yw: PackedFloat32Array) -> void:
	var base := line.side(i, off)
	var u := 0.0
	var br := float(c.m.brake) * 0.6
	for k in n:
		var j := i + int(u)
		mv[k] = line.side(j, off).lerp(line.side(j + 1, off), u - int(u)) - base
		yw[k] = line.yaw_at(j)
		v = move_toward(v, prof[line.ix(j + 2)], (br if v > prof[line.ix(j + 2)] else 4.0) * sec)
		u += v * sec / RaceTrack.STEP

func _profile() -> void:
	if cruise:
		hard = _speeds({"pace": 0.92, "brk": 0.85, "top": 1.2})
		prof = _speeds(q)
		return
	var exit_limit := INF
	if alt >= 0:
		var main := race.track.line
		var join := int(race.track.alts[alt].i1)
		var mp := main.speeds(c.key, q.pace, q.brk)
		for o in 3:
			exit_limit = minf(exit_limit, mp[main.ix(join + o)])
	prof = Pace.plan(line, c, q, skill, express, exit_limit, sectors if alt < 0 else PackedFloat32Array(), contest)
	if alt < 0 and race.track.id == "grand":
		Pace.grand_entry(line, c, prof)
	if flying:
		if contest:
			attack_prof = prof.duplicate()
			Pace.swift_attack(line, c, attack_prof)
		Pace.swift_attack(line, c, prof, contest)
	elif express and bypass and skill == ULTRA and c.key == "swift":
		attack_prof = prof.duplicate()
		Pace.swift_attack(line, c, attack_prof)
	open_pace.clear()
	# 绕湖东口的外墙紧贴线路。仅在有对应入弯约束时使用较激进的回油规划。
	var can_open := race.track.id != "lakes" or dense
	if contest and not express and alt < 0 and not sectors.is_empty() and race.track.id in OPEN_COURSES and can_open:
		# 同一辆车单跑能走的制动曲线也可用于比赛。部分宽路的车阵曲线更快，继续保留。
		open_pace = Pace.plan(line, c, q, skill, false, exit_limit, sectors, false)
		if race.track.id == "grand":
			Pace.grand_entry(line, c, open_pace)
		for j in line.n:
			open_pace[j] = maxf(open_pace[j], prof[j])
	if alt < 0 and trouble >= 0:
		for k in range(-12, 6):
			var j := line.ix(trouble+k)
			prof[j] *= 0.78
			if not open_pace.is_empty():
				open_pace[j] = prof[j]

## 冲线那一刻才算各条路的车速会卡一下，倒数的时候先算好，一次只算一条路
static func warm_list(r: Race) -> Array:
	var o := []
	for q in r.rows:
		if r.w.host or q.pid == r.w.my_pid:
			for t in [r.track] if r.track.closed else [r.track] + RaceTrack.all().filter(func(e: RaceTrack) -> bool: return e.closed):
				o.append([q, t])
	return o

func warm(r: Race, rw: Race.Row, t: RaceTrack) -> void:
	race = r
	row = rw
	c = r.racers[rw.c]
	cruise = true
	q = CRUISE
	alt = -1
	line = t.line
	_profile()

func _speeds(q: Dictionary) -> PackedFloat32Array:
	var id := "%s/%.2f/%.2f/%.2f/自己开" % [c.key, q.pace, q.brk, q.top]
	if not line.prof.has(id):
		line.prof[id] = _speeds_of(q)
	return (line.prof[id] as PackedFloat32Array).duplicate()

func _speeds_of(q: Dictionary) -> PackedFloat32Array:
	var prof := line.speeds(c.key, q.pace, q.brk).duplicate()
	var cap := float(c.m.top) * float(q.top)
	var hw := float(c.m.w) * 0.5
	var n := prof.size()
	for j in n:                                                   # 两边只剩一掌宽的地方别全速钻
		var room := minf(line.w[j * 4 + 2], line.w[j * 4 + 3]) - hw
		prof[j] = minf(prof[j], minf(cap, 13.0 + maxf(0.0, room - 0.35) * 26.0))
	var br := float(c.m.brake) * float(q.brk) * 0.85
	for rep in 2:
		for j in range(n - 1, -1, -1):
			if j < n - 1 or line.closed:
				var nx := prof[line.ix(j + 1)]
				prof[j] = minf(prof[j], sqrt(nx * nx + 2.0 * br * RaceTrack.STEP))
	return prof

func _clear_duel() -> void:
	pass_side = 0.0
	hold_pass = 0.0
	guard_t = 0.0
	guard_cd = 0.0
	evade_t = 0.0
	queue_t = 0.0
	conflict_t = 0.0
	compromised = false
	settle_t = 0.0
	filter_side = 0.0
	attack = false
	finish_push = false
	blk = []
	cap_v = 999.0

func place() -> void:
	_clear_duel()
	## 重置以后重新认路
	alt = -1
	next_alt = -1
	line = _guide() if express else race.track.line
	if cruise:
		_hop()
	else:
		_profile()
		i = _regain()
	off = 0.0
	want_off = 0.0
	stuck_t = 0.0
	back_t = 0.0
	tries = 0

func _hop() -> void:
	var fw := c.forward()
	var a := route_near(race.track, c.global_position, Vector2(fw.x, fw.z).normalized())
	line = a[0]
	i = a[1]
	_profile()

func step(dt: float) -> InputFrame:
	f.btn = 0
	tk += 1
	if not cruise and row.missed > last_miss and row.reset_cd <= 0.0:
		last_miss = row.missed
		race.ask_reset(row)
		return f
	var v := c.speed()
	if c.dr != 0.0:
		v = Vector2(c.vel.x, c.vel.z).length()
	var pr := line.project(c.global_position, i, 3, 8)
	i = pr[0]
	var lat: float = pr[2]
	if alt >= 0 and (i >= line.n - 3 or absf(lat) > 6.0):            # 近路走完了，或者冲过头了，回到正路
		var a: Dictionary = race.track.alts[alt]
		var over := i < line.n - 3
		alt = -1
		line = race.track.line
		_profile()
		if over:
			i = _regain()
		else:
			i = line.project(c.global_position, a.i1, 6, 10)[0]
		pr = line.project(c.global_position, i, 1, 1)
		lat = pr[2]
		off = clampf(lat, -4.0, 4.0)
		want_off = 0.0
	elif cruise:
		if absf(lat) > 14.0 or not line.closed and i >= line.n - 6:
			_hop()
			pr = line.project(c.global_position, i, 1, 1)
			lat = pr[2]
			off = clampf(lat, -6.0, 6.0)
	elif alt < 0:
		if absf(lat) > 14.0:                                      # 被撞飞了，重新认路
			i = _regain()
			pr = line.project(c.global_position, i, 1, 1)
			lat = pr[2]
		if not express:
			_maybe_alt()
	if detour and (i > 827 or i < 679):
		# 两条走线在同一检查点前重新合流，此后重新使用普通铺装线的预瞄。
		detour = false
		bypass = false
		flying = hot
		line = _guide()
		_profile()
	conflict_t = maxf(0.0, conflict_t - dt)
	evade_t = maxf(0.0, evade_t - dt)
	var interval := 6 if cruise else 8 - skill
	hold_pass = maxf(0.0, hold_pass - dt)
	guard_t = maxf(0.0, guard_t - dt)
	guard_cd = maxf(0.0, guard_cd - dt)
	if ((tk if cruise else race.w.tick) + row.c * 2) % interval == 0:
		_think(v, lat)
	# 一段路线只生成一个目标偏差，方向盘逐渐移过去，不注入强制失误。
	wob_t -= dt
	if wob_t <= 0.0:
		wob_t = rs.randf_range(1.0, 2.6)
		wob = rs.randf_range(-1.0, 1.0) * float(q.wob)
	calm = maxf(0.0, calm - dt)
	if not cruise and contest and race.track.id == "wtour" and race.state == Race.GRID:
		# 西区发车道左后方紧靠围墙，贴边车在出发前就朝可用路面修正。
		side_pref = maxf(side_pref, -2.35)
	if not cruise and race.state == Race.GRID and (race.rows.size() > 1 or dash):
		calm = 1.15
		off = side_pref
		want_off = side_pref
	wall_t = maxf(0.0, wall_t - dt)
	var rate := (1.6 + absf(v) * 0.085) * dt * (1.0 if cruise else 0.97 + 0.06 * skill)
	off = move_toward(off, want_off, rate)
	# 只在交会窗口内或者车身确实偏离走线时让出抓地。身后的车和已错开的车均不参与限速。
	compromised = contest and not cruise and (conflict_t > 0.0 or cap_v < v + 1.5 or absf(lat - off) > 0.90 or absf(lat) > 1.20 or corner_load > 0.30 and absf(lat) > 0.50)
	if duel:
		compromised = close_race or c.draft > 0.04 or absf(lat - off) > 1.6
	elif open_route:
		compromised = conflict_t > 0.0 or cap_v < v + 0.8 or absf(lat-off) > 1.24 or (corner_load > 0.42 and absf(lat) > 0.75)
	elif express and contest:
		# 窄门和连续反向弯中，只有车身压线或尾流加速妨碍转向才提前收油。
		# 横向速度按本车实际运动方向估计，不因为附近有别的车就让速。
		var start_corner := (i>=110 and i<=169) or (i>=243 and i<=295) or (i>=327 and i<=431)
		var pinched := start_corner or (i>=704 and i<=813) or (i>=956 and i<=996) or (i>=1538 and i<=1588)
		var vy := line.t[i].cross(Vector2(c.vel.x,c.vel.z))
		var excursion := absf(lat + 0.24 * vy)
		if compromised or pinched and (excursion > 0.76 or absf(off)>0.58 or c.draft>0.06):
			settle_t = 0.65 if pinched else 0.24
		else:
			settle_t = maxf(0.0,settle_t-dt)
		compromised = compromised or settle_t > 0.0
	var path_speed := open_pace if not compromised and not open_pace.is_empty() and not cruise else prof
	# 目标速度：按反应时间往前看
	var ahead := i + maxi(1, roundi(v * (float(q.lag) + 0.10) / RaceTrack.STEP))
	var vt := 999.0
	for o in 3:
		vt = minf(vt, path_speed[line.ix(ahead - o)])
	if not cruise and skill == ULTRA:
		# 克服速度环的稳态阻力误差，实际输入仍受同一油门上限约束。
		vt += clampf(v * v * 0.00045, 0.08, 1.1)
	# 在抓地和方向已经稳定的出弯段补回采样造成的油门延迟。下一个减速点仍由原制动曲线约束。
	if exit_gain > 0.0 and not cruise and (not contest or not close_race and not single_file) and alt < 0 and next_alt < 0 and absf(lat-off) < 1.12 and cap_v > v + 1.0:
		var u := clampf((float(pr[1]) - line.s[i] + v * 0.105) / RaceTrack.STEP, -0.5, 2.5)
		var j := floori(u)
		var opening := lerpf(path_speed[line.ix(i+j)], path_speed[line.ix(i+j+1)], u-j)
		if opening > vt and prof[line.ix(i+j+1)] >= prof[line.ix(i+j)]:
			var gap := minf(5.8, opening - vt)
			vt += gap * exit_gain * (1.0 - smoothstep(0.042,0.078,absf(line.k[i])))
	if contest and not confined and not local_line and not express and not cruise and skill == ULTRA and not single_file and absf(lat - off) < 1.15:
		# 宽弯按实际经过的距离插值，出弯不再等车尾越过整个刹车采样段。
		var u := clampf((float(pr[1]) - line.s[i] + v*0.09) / RaceTrack.STEP,-0.5,2.5)
		var j := floori(u)
		var opening := lerpf(path_speed[line.ix(i+j)], path_speed[line.ix(i+j+1)], u-j)
		vt = lerpf(vt, opening + clampf(v*v*0.00045,0.08,1.1), 0.38 if close_race else 0.75)
	if express and skill < ULTRA and not cruise:
		var u := clampf((float(pr[1]) - line.s[i] + v * 0.075) / RaceTrack.STEP, -0.5, 2.5)
		var j := floori(u)
		var p0 := prof[line.ix(i+j)]
		var p1 := prof[line.ix(i+j+1)]
		vt = lerpf(p0,p1,u-j) + clampf(v * v * 0.00045,0.08,1.1)
	# 正常线路按单车速度进攻。穿过内侧空地时使用该段独立曲率和路宽。
	var on_field := bypass and i >= 701 and i <= 816
	var push := hot and not compromised and not on_field
	if duel:
		# 多车共用铺装线时，医院入口前的连续弯采用多人实跑更快的刹车点。
		push = flying and i>435 and not close_race and c.draft<0.05 and absf(lat-off)<1.20
	if flying or push:
		var ref := attack_prof if push and contest else prof
		var u := clampf((float(pr[1]) - line.s[i] + v * (0.097 if push else 0.115)) / RaceTrack.STEP, -0.5, 2.5)
		var j := floori(u)
		var p0 := ref[line.ix(i+j)]
		var p1 := ref[line.ix(i+j+1)]
		vt = lerpf(p0,p1,u-j) + clampf(v*v*0.00050,0.12,1.1)
	# 等前方通道真正打开再加速。车身没回正、尾流过强或刚变线时立刻恢复普通制动曲线。
	if express and contest and skill == ULTRA and not flying and not push:
		# 西侧发卡弯过后视野打开，地下通道出口和高速回头弯提前结束加速。
		var wide_run := (i > 1001 and i < 1240) or (i >= 1335 and i < 1455) or (i > 1485 and i < 1541) or (i > 1593 and i < 1672) or (i >= 1793 and i < 1930)
		var clear := wide_run and not close_race and absf(lat-off) < 0.90 and cap_v > v + 2.5 and c.draft < 0.1
		room_t = move_toward(room_t, 1.0 if clear else 0.0, dt * (1.8 if clear else 7.0))
		if room_t > 0.0:
			var u := clampf((float(pr[1]) - line.s[i] + v * 0.106) / RaceTrack.STEP, -0.5, 2.5)
			var j := floori(u)
			var ref := prof if attack_prof.is_empty() else attack_prof
			var goal := lerpf(ref[line.ix(i+j)], ref[line.ix(i+j+1)], u-j) + clampf(v*v*0.00046,0.10,1.1)
			var share := 0.65 if c.bike else (0.76 if c.key == "swift" else 0.93)
			vt = lerpf(vt, goal, share * room_t)
	if express and skill == ULTRA and contest:
		# 交通间隙按本车实际横向负荷决定能否继续加速，靠近硬边、贴车和大角度变线时保留制动距离。
		if not flying and not push and room_t > 0.7 and not close_race and absf(lat - off) < 0.85 and cap_v > v + 2.0:
			var curve := absf(line.k[line.ix(i + 2)])
			if curve < 0.026:
				vt *= 1.0 + (0.018 if c.bike else 0.0 if c.key == "swift" else 0.043) * (1.0 - smoothstep(0.009, 0.026, curve))
		# 临近长直道末的外墙时，对刚借到尾流的车提前收油。
		if bypass and i >= 1542 and i <= 1584 and (c.draft > 0.02 or absf(lat) > 1.0):
			vt = minf(vt, sqrt(505.0 + 58.0 * maxf(0.0, 1565.0 - i)))
	if not cruise and corner_load > 0.0:
		# 并排时用不到推荐线的全部弯道半径，给两车让出的空间留出抓地。
		var reserve := 0.096 if c.bike else 0.088
		if skill == ULTRA:
			reserve *= 0.36 + 0.64 * smoothstep(1.1, 2.7, absf(lat))
		vt *= 1.0 - corner_load * reserve
	# 快速变线、借尾流时，同一入弯点的实际车速会更高。按剩余距离给窄门留横移时间。
	if not cruise and express and (compromised or not open_route and c.draft > 0.04):
		if i >= 122 and i <= 167:
			vt = minf(vt, sqrt(1100.0 + 60.0 * maxf(0.0, 155.0 - i)))
		elif i >= 395 and i <= 424:
			vt = minf(vt, sqrt(290.0 + 55.0 * maxf(0.0, 411.0 - i)))
		elif (i >= 890 and i <= 921) or (i >= 1020 and i <= 1058) or (i >= 1760 and i <= 1787):
			vt *= 0.935
	if express and not push and not (open_route and flying) and dense and not cruise and skill >= 3 and not close_race and absf(lat-off) < 0.78 and cap_v > v + 1.4:
		if (i > 12 and i < 242) or (i > 320 and i < 380) or (i > 432 and i < 642) or (i > 805 and i < 883):
			var goal := prof[line.ix(i+1)] if attack_prof.is_empty() else attack_prof[line.ix(i+1)]
			vt = lerpf(vt,goal,0.50 if c.bike else 0.67)
	var angled := maxf(absf(lat), absf(off)) > 0.30 or c.draft > 0.015
	if express and i >= 119 and i <= 167 and not duel and contest and (compromised or not open_route and angled):
		# 有车流时需要提前离开车道，错过草地入口会被路边的围墙隔断。
		vt = minf(vt, sqrt(729.0 + 56.0 * maxf(0.0, 152.0 - i)))
	# 东区北片的支路出口正对墙角。车阵先减到纯转向能转过去的速度，避免漂移扫墙。
	var side_exit := contest and alt < 0 and race.track.id == "north" and i >= 298 and i <= 322
	if side_exit:
		vt = minf(vt, sqrt(73.0 + 47.0 * maxf(0.0, 317.0 - i)))
	if single_file and confined and close_race and absf(lat - traffic_line) > 0.80:
		vt *= 1.0 - 0.13 * smoothstep(0.80, 2.25, absf(lat - traffic_line))
	if not cruise and close_race and (not express or compromised):
		if express:
			# 医院出口的两排树之间只能稳妥地通过一辆车。
			if i >= 390 and i < 427:
				vt = minf(vt, sqrt(400.0 + 60.0 * maxf(0.0,409.0-i)))
			if absf(lat) > 0.55 or absf(off) > 0.55:
				vt *= 1.0 - 0.085 * smoothstep(0.008,0.030,absf(line.k[line.ix(i+3)]))
		# 双车进入单车宽的路口之前，给收线留出距离。保护内侧空间，避免后车在窄门前并排。
		var converge := absf(lat) + maxf(0.0, signf(lat) * (lat - off))
		var gap_steps := 3 + roundi(v * 1.45 / RaceTrack.STEP)
		for o in range(1, gap_steps, 2):
			var j := line.ix(i + o)
			var room := line.w[j*4 + (2 if lat < 0.0 else 3)] - float(c.m.w) * 0.5
			if room < 1.6 and converge > maxf(0.85, room - 0.12):
				vt = minf(vt, sqrt(260.0 + 2.0 * float(c.m.brake) * 0.86 * o * RaceTrack.STEP))
				break
	var tight_entry := on_field or compromised or (absf(lat-off) > 1.4 and contest)
	if open_route or duel:
		tight_entry = bypass or race.rows.size()>1 and (not flying or close_race or absf(lat-off)>1.4)
	if express and tight_entry:
		# 车队中的紧弯切换到稳态转向，避免滑进路边停车带。
		if i >= 249 and i <= 291:
			var near := 263 if i < 264 else (274 if i <= 275 else 287)
			vt = minf(vt, sqrt((148.0 if near == 263 else 95.0) + 47.0 * maxf(0.0, near-i-1.5)))
		elif bypass and i>=704 and i<=757:
			vt = minf(vt, sqrt(207.0 + 56.0 * maxf(0.0, 742.0-i)))
		elif not bypass and i >= 770 and i <= 794:
			vt = minf(vt, sqrt(270.0 + 56.0 * maxf(0.0, 791.0-i)))
		elif i>=965 and i<=986:
			vt = minf(vt,sqrt(111.0+49.0*maxf(0.0,982.0-i)))
		elif i>=1756 and i<=1782:
			vt = minf(vt,sqrt(159.0 + 55.0*maxf(0.0,1778.0-i)))
		elif i>=655 and i<=681:
			vt *= 0.935
		# 急弯区只有实际存在并排风险才限制回油，直道不压制头车。
		if skill == ULTRA and not close_race and not flying and not c.bike and absf(lat-off) < 0.72 and i >= 1780 and i <= 1782:
			vt = minf(cap_v, maxf(vt, minf(prof[i], 15.0)))
	# 提速后，在两个窄口提前结束加速，留出入弯时横向修正所需的抓地。
	if express and not bypass and c.key == "swift":
		if skill == 3 and i >= 244 and i <= 265:
			vt = minf(vt, sqrt(158.0 + 48.0 * maxf(0.0, 262.0 - i)))
		elif skill == 1 and i >= 965 and i <= 988:
			vt = minf(vt, sqrt(111.0 + 49.0 * maxf(0.0, 982.0 - i)))
	if next_alt >= 0:                                             # 前面要拐进近路，提前减速
		var d: Dictionary = race.track.alts[next_alt]
		var dist := maxf(0.0, posmod(int(d.i0) - i, line.n) * RaceTrack.STEP - 4.0)
		vt = minf(vt, sqrt(alt_v * alt_v + 2.0 * float(c.m.brake) * float(q.brk) * 0.8 * dist))
	if absf(lat - off) > 3.0:
		vt = minf(vt, maxf(9.0, v * 0.95))
	if (compromised or not express and open_pace.is_empty() and not cruise) and alt < 0 and not traffic_zones.is_empty():
		var limit := traffic_zones[3*i+1]
		if limit > 0.0:
			vt = minf(vt,limit)
	vt = minf(vt, cap_v)
	# 方向：弯道本身的曲率 + 对偏差和朝向的修正，不会切到弯内侧的杆子上
	var h := c.vel if c.vel.length() > 6.0 and v > 0.0 else c.forward()      # 按行进方向算，漂起来也稳
	var ld := (5.0 if not c.bike else 5.6) + absf(v) * 0.33
	var preview := 0.19 if c.bike and not cruise else 0.13
	if express and skill < ULTRA and not cruise:
		preview += 0.025
	if express and not flying and not push and skill == ULTRA and not c.bike:
		preview -= 0.014 * room_t
		ld *= 1.0 - 0.062 * room_t
	if flying or push:
		preview = 0.09961 if push else 0.107
		ld *= 0.91
	var pre := i + roundi((1.0 + absf(v) * preview) / RaceTrack.STEP)
	var kr := (line.k[line.ix(pre - 1)] + line.k[line.ix(pre)] + line.k[line.ix(pre + 1)]) / 3.0
	var fr := clampf((float(pr[1]) - line.s[line.ix(i)]) / RaceTrack.STEP, -1.0, 1.0)
	var tj := line.t[line.ix(i)].lerp(line.t[line.ix(i + (1 if fr > 0.0 else -1))], absf(fr))
	var eh := tj.angle_to(Vector2(h.x, h.z))
	var es := clampf(lat - off - (0.0 if edge and not cruise else wob) * clampf(v / 25.0, 0.0, 1.0), -ld * 0.8, ld * 0.8)
	var kc := kr + 2.0 * (-es - ld * sin(clampf(eh, -1.4, 1.4))) / (ld * ld)
	if not cruise and close_race and not c.bike and v > 8.0 and c.dr == 0.0 and absf(kr)<0.035:
		# 急变线时消除横摆惯性，避免车头越过想走的线后再猛打回来。
		kc -= 0.44 * (c.wz / v - line.k[line.ix(i)])
	if c.bike and not cruise and v > 5.0:
		# 摩托回正较慢，依据当前横摆速度提前收把，阻尼随车速上升，避免出弯后左右追线。
		var yaw_error := c.wz / v - (line.k[line.ix(i)] + line.k[line.ix(i + 1)]) * 0.5
		kc -= yaw_error * lerpf(0.18, 0.82, smoothstep(10.0, 36.0, v))
	var st := clampf(atan(kc * float(c.m.base)) / c.smax_at(absf(v), float(c.m.lat)), -1.0, 1.0)
	if absf(eh) > 1.4:                                            # 车头反了，先掉过来
		st = -signf(eh)
	lat_now = lat
	devi = maxf(devi, absf(lat - off))
	var e := vt - v
	var thr := clampf(e * 0.55, -1.0, float(q.thr)) if v > -0.5 else 1.0
	if cruise and thr < 0.0 and back_t <= 0.0:                    # 只是比兜风快了点：松油门滑过去，别一脚刹住
		var vh := 999.0
		for o in 3:
			vh = minf(vh, hard[line.ix(ahead - o)])
		var ease := -0.10 - 0.45 * maxf(0.0, v - cap_v) - 0.45 * maxf(0.0, absf(lat - off) - 0.9)      # 被挤到外面、弯又到了：真的要刹
		if v >= vh:
			ease = minf(ease, -0.35 - 0.5 * (v - vh))
		thr = maxf(thr, ease)
	if absf(st) > 0.92 and v > 12.0 and thr > 0.45:
		thr = 0.65 if not cruise and skill == ULTRA and absf(es) < 0.65 else 0.45
	if not cruise and back_t <= 0.0:
		if e > 0.3 and cap_v > v + 1.0 and absf(es) < 1.4:
			thr = float(q.thr)
		if e < -0.1:
			thr = maxf(-1.0, 1.4 * e)
		var load := kc * v * v / float(c.m.lat)
		var side := signf(load)
		if express and skill < ULTRA:
			load *= (1.0 / lerpf(1.0, c.m.grass, c.off_road))
		if side_exit and i >= 310:
			load = 0.0
		if single_file and confined and (absf(lat-off) > 1.0 or close_race):
			load *= 0.82
		# 手刹只用于超出普通抓地能力的急弯。按行进方向闭环，出弯回正。
		if (slow_turns and (edge or absf(kr) > 0.074)) or (wall_turns and edge and absf(es) < 0.65 and absf(kr) > 0.075):
			load = 0.0
		if express and not flying and not push and skill == ULTRA and room_t > 0.75 and e > -0.38 and cap_v > v + 1.0:
			thr = 1.0
		if flying or push:
			load *= 0.88481 if push else 0.96
			if e > -0.65 and cap_v > v:
				thr = 1.0
		var grip_turn := on_field or compromised or absf(lat)>0.55 and contest
		if open_route or duel:
			grip_turn = bypass or race.rows.size()>1 and (not flying or close_race)
		if express and grip_turn and (i>=254 and i<=290 or (i>=782 and i<=795 and not bypass) or (bypass and i>=733 and i<=763)):
			load = 0.0
		if v > 11.5 and v < (37.3394 if push else 36.0 if flying else 35.0) and absf(load) > 1.15 and st * c.sn > 0.14 and (c.dr == 0.0 or c.dr * side > 0.0 and absf(c.slip) < (0.34657 if push else 0.37 if flying else 0.38)) and cap_v >= v - 1.0:
			st = side
			f.btn |= InputFrame.JUMP
			thr = 1.0 if e > (-1.95 if flying else -1.30) else -1.0
		elif c.dr != 0.0:
			st = clampf(st - 0.30 * c.dr, -1.0, 1.0)
	if contest and not cruise and race.state == Race.RUN:
		var waiting := v < 5.0 and cap_v < 6.5 and back_t <= 0.0 and not c.locked and (not blk.is_empty() or single_file and close_race)
		queue_t = clampf(queue_t + (dt if waiting else -0.5 * dt), 0.0, 1.8)
		if queue_t <= 0.0:
			filter_side = 0.0
		elif queue_t > 1.0 and v < 2.0 and absf(lat - want_off) > 0.60:
			# 缓慢探入已经选好的缺口，若仍不动则按原规则倒车。
			thr = maxf(0.38, thr)
	# 卡住了：倒车，换个方向再来
	if back_t > 0.0:
		back_t -= dt
		thr = -1.0
		st = -turn
		if back_t <= 0.0:
			stuck_t = 0.0
	elif c.fall_t <= 0.0 and not c.locked and v < 1.6 and (vt > 2.0 or cruise or cap_v <= 2.0 and not blk.is_empty()):
		var wait_scale := 1.0 if vt > 2.0 or cruise else float(blk[7])
		if not cruise and queue_t > 0.95:
			wait_scale = maxf(wait_scale, 1.45)
		stuck_t += dt * wait_scale
		if stuck_t > (0.9 if cap_v > 6.0 else (3.0 if cruise else 2.6)):
			if not cruise and alt < 0 and (trouble < 0 or abs(trouble - i) > 5):
				trouble = i
				_profile()
			stucks += 1
			tries += 1
			turn = signf(st) if absf(st) > 0.15 else (1.0 if rs.randf() < 0.5 else -1.0)
			for n in c.get_slide_collision_count():                 # 记住撞的是哪儿，出来以后绕开
				var hit := c.get_slide_collision(n)
				if not hit.get_collider() is Car and absf(hit.get_normal().y) < 0.6:
					wall = hit.get_position()
					wall_t = 6.0
					var nn := hit.get_normal()
					var rt := Vector3(-c.forward().z, 0, c.forward().x)
					if absf(nn.dot(rt)) > 0.15:
						turn = signf(nn.dot(rt))
			if race.log_on:
				var who := ""
				for n in c.get_slide_collision_count():
					var o := c.get_slide_collision(n).get_collider()
					who += " %s%s" % ["车流" if o is Car and (o as Car).ai else ("赛车" if o is Racer else ("停着的车" if o is Car else ("没了" if o == null else str(o.get("name"))))), c.get_slide_collision(n).get_normal().snapped(Vector3.ONE * 0.1)]
				race.log_lines.append("%s %s L%d 圈%d门%d (%.0f, %.0f) 线%d点%d 偏%.1f想%.1f 限速%.0f 第%d次%s 挡%s" % [race.track.id, c.key, row.level, row.lap, row.next, c.global_position.x, c.global_position.z, alt, i, lat, want_off, minf(cap_v, 99.0) * 3.6, tries, who, blk])
			back_t = 0.8 + 0.35 * tries
			if not cruise and contest:
				# 偏线不远时先短倒，减少占用后车的空间。
				if tries == 1 and absf(lat) < 3.5:
					back_t = 0.82
				if filter_side != 0.0 and wall_t <= 0.0:
					turn = filter_side
				queue_t = 0.0
				filter_side = 0.0
			want_off = clampf(want_off + turn * 1.5, -line.w[line.ix(i) * 4 + 2], line.w[line.ix(i) * 4 + 3])
			if tries >= 3 and row.reset_cd <= 0.0:
				tries = 0
				back_t = 0.0
				race.ask_reset(row)
				return f
	else:
		stuck_t = maxf(0.0, stuck_t - dt)
		if v > 9.0:
			tries = 0
	# 反应慢的人手上也慢
	var g := minf(1.0, dt / maxf(dt, float(q.lag) * 0.45))
	thr_o = lerpf(thr_o, thr, g) if thr > thr_o or back_t > 0.0 else thr
	st_o = lerpf(st_o, st, minf(1.0, g * 1.6)) if not cruise else move_toward(st_o, lerpf(st_o, st, minf(1.0, g * 1.6)), (4.0 + 6.0 * minf(tk * dt, 4.0)) * dt)      # 刚接手时手上轻一点
	f.mx = clampi(roundi(st_o * 127.0), -127, 127)
	f.my = clampi(roundi(thr_o * 127.0), -127, 127)
	if not cruise and c.nos_on and thr > 0.1 and back_t <= 0.0 and _boost(v, e, st):
		f.btn |= InputFrame.SPRINT
	return f

## 加速区持续按住氮气，弯前、车前或明显偏线时松开。何时生效和消耗多少完全由车决定。
func _boost(v: float, gain: float, steer: float) -> bool:
	var reserve := (1.0 - float(q.nos)) * (1.0 if attack or finish_push else 1.6 + float(traits.reserve))
	return v > 2.0 and cap_v > v + 1.0 and gain > 0.65 * nos_factor + reserve and absf(steer) < 0.92 - 0.3 * reserve and absf(lat_now - off) < 3.0

## 选线只读车辆位置、朝向和速度。先选出可能争位的前后车，再把目标交给全体障碍物检查。
func _tactics(ob: Array, v: float, lat: float, hw: float, hl: float, lo: float, hi: float) -> float:
	attack = false
	corner_load = 0.0
	finish_push = race.track.total(race.laps) - row.prog < maxf(55.0, v * 3.5)
	if calm > 0.0 or v < 4.0 or back_t > 0.0:
		return clampf(side_pref if calm > 0.0 else 0.0, lo, hi)
	# 先摆到弯外，临近弯心再收线。推荐线本身已考虑建筑和护栏，只在可用的路宽内微调。
	var turn_in := 0.0
	var bend := 0.0
	var lead := 0.0
	for k in range(0, 4 + int(v * 0.48), 2):
		var curve := line.k[line.ix(i + k)]
		var weight := absf(curve) / (1.0 + 0.095 * k)
		if weight > bend:
			bend = weight
			turn_in = signf(curve)
			lead = k * RaceTrack.STEP
	var reach := 5.0 + 0.58 * v
	var apex := float(traits.apex)
	if skill == ULTRA:
		apex = lerpf(0.53, apex, 0.33)
		# 窄门采用相同的入弯基准，仍可根据对手占线切换策略。
		if express and ((i > 340 and i < 436) or (i > 850 and i < 1150) or (i > 1450 and i < 1495) or i >= 1950):
			apex = lerpf(0.53, 0.45, 0.33)
	if express and skill < ULTRA:
		apex *= 0.26
	var target := turn_in * smoothstep(0.004, 0.030, bend) * lerpf(apex, -0.75 * apex, smoothstep(reach * 0.65, reach + 8.0, lead))
	if contest and not sectors.is_empty() and alt < 0:
		target = (0.28 if single_file else 1.0) * target + traffic_line
	var front: Array = []
	var rear: Array = []
	var alongside := false
	for b: Array in ob:
		if not b[6] or b[2] < 0.0:
			continue
		var d: float = b[0]
		var sep: float = hl + b[4]
		if absf(d) < sep + 0.6 and absf(lat - float(b[1])) < hw + b[3] + 1.2:
			alongside = true
		if d > 0.4 and d < 30.0 and (front.is_empty() or d < front[0]):
			front = b
		elif d < -sep - 1.0 and d > -21.0 and b[2] + 0.5 > v and (rear.is_empty() or d > rear[0]):
			rear = b
	if alongside or not front.is_empty() and front[0] < hl + front[4] + 9.0:
		corner_load = smoothstep(0.004, 0.017, bend)
	if alongside:
		guard_t = 0.0
		attack = true
		return clampf(off, lo, hi)
	if not front.is_empty():
		var gap: float = front[0] - hl - front[4]
		var gain: float = v - front[2]
		var risk := float(traits.risk)
		var space: float = hw + front[3] + (0.39 if skill == ULTRA else 0.54) - risk * 0.11
		var aim := float(front[1]) + clampf(front[5], -1.0, 1.0) * 0.34
		var left := aim - space
		var right := aim + space
		var can_pass := (left >= lo or right <= hi) and not single_file
		if bend > 0.011 and (left < lo or left < lat - 2.8) and (right > hi or right > lat + 2.8):
			can_pass = false
		var go := gap < maxf(5.5 + risk * 1.2, gain * (1.8 + 0.1 * skill) + 3.0) * pass_factor
		if skill == ULTRA and bend < 0.012 and gain > -0.4:
			go = go or gap < 9.0 * pass_factor + maxf(0.0, gain)
		if can_pass and (go or hold_pass > 0.0 or (finish_push and gap < 12.0)):
			var side := pass_side
			if hold_pass <= 0.0 or (side < 0.0 and left < lo) or (side > 0.0 and right > hi):
				# 走得通的两侧之间，优先少变线、顺着下个弯，避免一会儿左一会儿右。
				var bias := clampf(turn_in * bend * 17.0, -0.55, 0.55)
				side = 1.0 if lat + bias >= aim else -1.0
				if right > hi:
					side = -1.0
				elif left < lo:
					side = 1.0
				pass_count += 1
				pass_side = side
				hold_pass = 0.95
			attack = true
			guard_t = 0.0
			return clampf(right if side > 0.0 else left, lo, hi)
		# 先借尾流回收氮气，接近到变线距离后由上面的抢位逻辑接管。
		if not single_file and gap > 6.0 and gap < 19.0 and gain < 4.0 and v > 18.0 and bend < 0.014:
			var tow := minf(0.94, tow_factor + 0.32) if style == 2 else tow_factor
			return clampf(lerpf(target, aim, tow), lo, hi)
	if single_file:
		guard_t = 0.0
		return clampf(target, lo, hi)
	# 一次攻防只做一次提前护线，后车已接近车尾或并排时让出空间，不刹车封堵。
	if not rear.is_empty() and guard_cd <= 0.0 and hold_pass <= 0.0 and bend > 0.005:
		var behind: float = -rear[0] - hl - rear[4]
		var guard := float(traits.guard)
		if behind > 2.8 and behind < 5.0 + guard * 10.0 and behind > (float(rear[2]) - v) * 0.95:
			guard_line = clampf(turn_in * (0.45 + 0.80 * guard), lo, hi)
			guard_t = 0.4 + 0.45 * guard
			guard_cd = 3.3
			guards += 1
	if guard_t > 0.0:
		return clampf(guard_line, lo, hi)
	return clampf(target, lo, hi)

# 横穿车辆会在前后保险杠通过路口的整段时间内占用一段横向空间。
# 把这段空间投影到同一个采样点，供所有候选路线共用。弯道不外推远处的横向运动。
func _crossing(b: Array, v: float, hl: float, hw: float, lat: float) -> void:
	var cross_v := float(b[5])
	var closing := maxf(v, 4.0) - float(b[2])
	var sep := hl + float(b[4])
	var gap := float(b[0]) - sep
	if gap <= 0.5 or closing < 2.0 or absf(cross_v) < maxf(3.4, absf(b[2])*0.80):
		return
	var first := gap / closing
	if first > 1.75:
		return
	var ix := line.ix(i + roundi(float(b[0]) / RaceTrack.STEP))
	if absf(line.k[ix]) > 0.035 and first > 0.48:
		return
	var last := first + minf(0.82, 2.0*sep/closing)
	var start := float(b[1]) + cross_v * maxf(0.0, first - 0.09)
	var end := float(b[1]) + cross_v * (last + 0.08)
	var clear := (lat - float(b[1]) + signf(cross_v)*(hw + float(b[3]) + 0.65))/cross_v
	b[1] = (start + end) * 0.5
	b[3] += absf(end - start) * 0.5
	b[5] = 0.0
	b.append(clear)

## 按照与车辆相遇时的预计距离选线，赛后兜风另计行人和骑手。
func _think(v: float, lat: float) -> void:
	var me := c.global_position
	var hw: float = float(c.m.w) * 0.5
	var hl: float = float(c.m.len) * 0.5
	var reach := 16.0 + maxf(v, 0.0) * 2.6
	close_race = false
	single_file = false
	traffic_line = 0.0
	if contest and alt < 0 and not sectors.is_empty():
		traffic_line = sectors[i*4+2]
		# 预留插回车列的时间，提前结束超车，出窄门即恢复争位。
		for o in range(0, 2 + roundi(maxf(v, 0.0) * 0.72 / RaceTrack.STEP)):
			if sectors[line.ix(i+o)*4+3] > 0.5:
				single_file = true
				break
	var zone_bias := 0.0
	if not cruise and alt < 0 and not traffic_zones.is_empty() and (not express or compromised or not open_route and close_race):
		zone_bias = traffic_zones[3*i]
		for o in range(0, 2 + roundi(maxf(v,0.0)*0.48/RaceTrack.STEP)):
			if traffic_zones[3*line.ix(i+o)+2] > 0.5:
				single_file = true
				break
	var ob := []                                       # [前方多远, 偏右, 沿线速度, 半宽, 半长, 横向速度]
	var win := ceili(reach / RaceTrack.STEP) + 1
	for o in race.w.cars:
		if o == c or absf(o.global_position.x - me.x) > reach or absf(o.global_position.z - me.z) > reach or absf(o.global_position.y - me.y) > 6.0:
			continue
		if o is Racer and (not (o as Racer).active or (not cruise and (o as Racer).after) or (o as Racer).ghost_t > 0.0 and (not cruise or stuck_t > 0.8)):      # 比完的车互相碰不着，真堵住了就不用让
			continue
		var r := _where(o.global_position, win, 7 if o is Racer and not cruise else 3)
		if r.is_empty():
			continue
		var t := line.t[r[0]]
		if o is Racer and not cruise and r[1] > (-hl - float(o.spec.len)*0.5 if open_route else -6.0) and r[1] < 32.0:
			close_race = true
		var of := o.forward()
		var along := absf(of.x * t.x + of.z * t.y)
		var skew := sqrt(maxf(0.0, 1.0 - along * along))
		var wl: float = float(o.spec.len) * 0.5
		var ww: float = float(o.spec.w) * 0.5
		ob.append([r[1], r[2], o.vel.x * t.x + o.vel.z * t.y, ww * along + wl * skew, wl * along + ww * skew, t.cross(Vector2(o.vel.x, o.vel.z)), o is Racer, 0.33])
	# 比赛只为影响行车的重车或硬障碍调整走线。冲线后接管才避让行人和骑手。
	if cruise and not race.w.npcs.off:
		for n in race.w.npcs.list:
			if absf(n.pos.x - me.x) > reach or absf(n.pos.z - me.z) > reach or absf(n.pos.y - me.y) > 5.0:
				continue
			var r := _where(n.pos, win)
			if r.is_empty():
				continue
			var j: int = r[0] * 4
			if r[2] < -line.w[j] - 1.2 or r[2] > line.w[j + 1] + 1.2:
				continue                                  # 在人行道上，不用管
			ob.append([r[1], r[2], 0.0, 0.55, 0.5, 0.0, false, 0.6])
	for u: Array in race.w.props.loose_cars():
		var x: Transform3D = u[1]
		var p := x.origin
		if absf(p.x - me.x) > reach or absf(p.z - me.z) > reach or absf(p.y - me.y) > 6.0:
			continue
		var r := _where(p, win)
		if r.is_empty():
			continue
		var t := line.t[r[0]]
		var along := absf(x.basis.z.x * t.x + x.basis.z.z * t.y)
		var skew := sqrt(maxf(0.0, 1.0 - along * along))
		ob.append([r[1], r[2], u[2].x * t.x + u[2].z * t.y, 0.94 * along + 2.25 * skew, 2.25 * along + 0.94 * skew, t.cross(Vector2(u[2].x, u[2].z)), false, 1.0])
	if wall_t > 0.0:
		var r := _where(wall, win)
		if not r.is_empty() and r[1] > 0.5:
			ob.append([r[1], r[2], 0.0, 0.45, 0.45, 0.0, false, 0.0])
	cap_v = 999.0
	var lo := -99.0
	var hi := 99.0
	var flo := -99.0
	var fhi := 99.0
	for o in range(0, maxi(2, mini(win, 3 + roundi(v * (2.2 if cruise else 1.0) / RaceTrack.STEP))), 2):          # 接下来一秒里最窄处
		var j := line.ix(i + o) * 4
		lo = maxf(lo, -line.w[j] + hw + 0.25)
		hi = minf(hi, line.w[j + 1] - hw - 0.25)
		flo = maxf(flo, -line.w[j + 2] + hw + 0.35)
		fhi = minf(fhi, line.w[j + 3] - hw - 0.35)
	if not cruise:
		# 远处弯道旁边的静止车不能投影成面前的路障。剔除栏杆外或者偏在路外的车。
		for j in range(ob.size()-1,-1,-1):
			var item: Array = ob[j]
			var side: float = item[1]
			var at := line.ix(i + roundi(float(item[0])/RaceTrack.STEP))
			var reach_side := line.w[at*4+(2 if side<0 else 3)]
			if absf(side) > reach_side + float(item[3]) + 0.8 and absf(lat) < 1.8 and absf(item[5]) < 1.0:
				ob.remove_at(j)
			elif open_junctions and not item[6] and absf(item[5]) > 3.4:
				_crossing(item, v, hl, hw, lat)
		if contest and not duel and (express or not open_pace.is_empty()):
			# 按预计追上慢车的时间检查车身是否重叠。并排进入窄道时也保留横移余量。
			for b: Array in ob:
				var sep := hl + float(b[4])
				var gap := float(b[0]) - hl - float(b[4]) if open_route else float(b[0]) - sep
				var closing := v - float(b[2])
				if open_route:
					if b[0] <= 0.0 or closing <= 0.4 or gap > closing*1.05:
						continue
				elif b[0] < -sep or gap > maxf(0.0, closing * 1.75):
					continue
				var eta := maxf(gap,0.0) / maxf(closing,0.4)
				var lane := move_toward(lat, off if open_route else want_off, eta * (1.8 + v*0.085))
				var side := float(b[1]) + clampf(float(b[5]),-2.5,2.5)*eta
				if absf(side-lane) < hw + float(b[3]) + (0.24 if open_route else 0.55 if gap > 0.0 else 0.30):
					conflict_t = 0.14 if open_route else 0.38
					break
	# 第八道门之后，两条路线在入口处共用相同的采样点。判断是否会与前车挤入外侧路口。
	# 每辆车根据自己追到前车的时间决定，只在岔口前承诺一次，不改变检查点或车的位置。
	if open_route and flying and race.rows.size()>1 and i>=697 and i<=729 and back_t<=0.0:
		for b: Array in ob:
			if not b[6] or float(b[0]) < 0.0 or float(b[0]) > 54.0 or absf(b[1]) > 4.2:
				continue
			var headway := float(b[0]) / maxf(8.0,v)
			if headway > 1.40 + 0.30 * float(traits.cut) and float(b[2]) > v - 4.0:
				continue
			detour = true
			bypass = true
			flying = false
			line = _guide()
			_profile()
			break
	if close_race:
		# 抢位看出弯处还有多少路，不能只看当前两车并排能否放得下。
		var near_hi := 2.95 if skill == ULTRA else 2.65
		var near_lo := -near_hi
		for o in range(1, 3 + roundi(maxf(v, 6.0) * 0.97 / RaceTrack.STEP)):
			var j := line.ix(i + o) * 4
			near_lo = maxf(near_lo, -line.w[j + 2] + hw + 0.48)
			near_hi = minf(near_hi, line.w[j + 3] - hw - 0.48)
		if express and ((i >= 388 and i <= 425) or (i >= 125 and i <= 168)):
			near_lo = -0.22
			near_hi = 0.22
		lo = maxf(lo, minf(near_lo, 0.0))
		hi = minf(hi, maxf(near_hi, 0.0))
		flo = lo
		fhi = hi
	if lo > hi:
		lo = minf(0.0, lo)
		hi = maxf(0.0, hi)
	flo = minf(minf(flo, lo), 0.0)
	fhi = maxf(maxf(fhi, hi), 0.0)
	# 以物理净宽约束变道，路面越宽也不能突破树和墙的轮廓。
	var narrow := single_file and confined
	if not cruise and not ob.is_empty() and v > 4.0:
		var nlo := -4.8
		var nhi := 4.8
		var ahead_k := 0.0
		for o in range(0, 4 + roundi(v * 0.84 / RaceTrack.STEP)):
			var j := line.ix(i+o)
			var turn := absf(line.k[j])
			var need := hw+0.21+minf(0.55,turn*hl*hl)
			nlo = maxf(nlo, -line.w[j*4+2]+need)
			nhi = minf(nhi, line.w[j*4+3]-need)
			ahead_k = maxf(ahead_k, turn)
		narrow = (single_file and confined) or ((nhi-nlo < 2.2 or ahead_k > 0.048) and v > 6.0)
		if express and ((i>=250 and i<=295) or (i>=381 and i<=428) or (i>=769 and i<=805)):
			narrow = true
		if narrow:
			nlo = maxf(nlo,-0.5)
			nhi = minf(nhi,0.5)
		flo = maxf(flo,minf(nlo,0.0))
		fhi = minf(fhi,maxf(nhi,0.0))
		lo = maxf(flo,minf(lo,0.0))
		hi = minf(fhi,maxf(hi,0.0))
	var target := 0.0
	if not cruise:
		target = _tactics(ob, v, lat, hw, hl, minf(0.0, lo), maxf(0.0, hi))
		# 推荐线在有些急弯会贴着花坛或灯杆。按车宽提前挪开半个车身，免得车角扫到。
		edge = false
		var safe_lo := -99.0
		var safe_hi := 99.0
		for o in range(0, 4 + roundi(v * 0.23 / RaceTrack.STEP)):
			var j := line.ix(i + o)
			if absf(line.k[j]) < 0.055:
				continue
			var width := hw + minf(0.86, 0.19 + hl * hl * absf(line.k[j]) * 1.3)
			safe_lo = maxf(safe_lo, width - line.w[j * 4 + 2])
			safe_hi = minf(safe_hi, line.w[j * 4 + 3] - width)
		if safe_lo <= safe_hi:
			edge = safe_lo > 0.0 or safe_hi < 0.0
			target = clampf(target, safe_lo, safe_hi)
			if maxf(safe_lo, flo) <= minf(safe_hi, fhi):
				flo = maxf(safe_lo, flo)
				fhi = minf(safe_hi, fhi)
		if wall_turns:
			var bias := 0.0
			var weight := 0.0
			for k in range(-1,7):
				var j := line.ix(i+k)
				var sign_k := signf(line.k[j])
				var room := line.w[j*4+(2 if sign_k<0 else 3)]
				var risk := smoothstep(0.040,0.085,absf(line.k[j])) * (1.0-smoothstep(0.90,2.10,room)) / (1.0 + absf(k-2)*0.20)
				if risk > weight:
					bias = -sign_k
					weight = risk
			if weight > 0.05:
				edge = true
				target = clampf(lerpf(target, bias * 0.81, weight),flo,fhi)
		if race.track.id == "grand" and alt < 0:
			# 连续左右弯要先收完第一个弯的横摆。右侧树列进入视野之前向左留半个车身。
			if i >= 653 and i <= 663:
				target = clampf(0.55, flo, fhi)
			elif (i >= 1678 and i <= 1699) or (i >= 1580 and i <= 1595):
				target = clampf(-0.54, flo, fhi)
			elif i >= 1994 and i <= 2001:
				target = clampf(-0.46, flo, fhi)
		if close_race and corner_load > 0.35 and absf(lat) > 0.95:
			# 已经交叠就留在自己一侧，不从另一辆车身上横穿。
			if lat < 0.0:
				fhi = minf(fhi, maxf(flo, 0.45))
			else:
				flo = maxf(flo, minf(fhi, -0.45))
	# 过场边停车位时只跟前方确实压住出口的车。停车位的车角不应封死整个通道。
	var tight_gap := compromised or bypass and i>=731 and i<=769 or absf(lat)>0.52 and contest
	if open_route or duel:
		tight_gap = bypass or race.rows.size()>1 and (not flying or close_race)
	var squeeze := express and tight_gap and ((i >= 261 and i <= 289) or (bypass and i>=731 and i<=769) or (not bypass and i>=777 and i<=793) or (i>=966 and i<=988))
	if squeeze:
		narrow = true
		for j in range(ob.size()-1,-1,-1):
			var b: Array = ob[j]
			if not b[6] and absf(b[2]) < 0.4 and absf(b[1]) > 1.98 and absf(b[5]) < 0.75:
				ob.remove_at(j)
	if narrow:
		# 计算能否抢先进入单车宽路段。已经排在前面的车保持出口速度。
		for b: Array in ob:
			var sep := hl + float(b[4])
			if not b[6] or b[0] < 0.35 or b[0] > 8.0 + 1.25*v or b[2] < 1.0:
				continue
			if absf(b[1]) > 3.2:
				continue
			var space := maxf(0.0,b[0]-sep-1.2)
			var follow := sqrt(float(b[2])*float(b[2]) + 2.0*space*float(c.m.brake)*0.62)
			if space < 2.0:
				follow = maxf(4.0,follow - 1.8)
			cap_v = minf(cap_v, follow)
		if express:
			target = clampf(target,-0.26,0.26)
		elif single_file:
			target = clampf(target, traffic_line-0.18, traffic_line+0.18)
	if zone_bias != 0.0:
		target = clampf(target + zone_bias, flo, fhi)
	if squeeze and back_t <= 0.0:
		if i>=266 and i<=282:
			target = 0.65 if i<=273 else (0.15 if i<280 else -0.1)
		elif bypass and i >= 731 and i <= 769:
			target = 0.0
		elif i>=777 and i<=800:
			target = -0.28
		elif i>=966 and i<=998:
			target = 0.0
		target += zone_bias
		flo = target-0.12
		fhi = target+0.12
		lo = flo
		hi = fhi
		edge = true
	# 慢车或对向车挡在前方时，抢位限制只约束与对手的争位，继续检查两边能否绕行。
	if contest and queue_t > 0.36 and back_t <= 0.0:
		var left := -4.2
		var right := 4.2
		for o in range(0, 4):
			var k := line.ix(i + o) * 4
			left = maxf(left, -line.w[k+2] + hw + 0.30)
			right = minf(right, line.w[k+3] - hw - 0.30)
		if left < right and right - left > 1.35:
			flo = left
			fhi = right
			lo = left
			hi = right
			narrow = false
			# 双向宽路若刚开始减速，优先向空路较宽的一侧试探。
			if (not dense or race.track.id == "outer") and queue_t < 1.2:
				if filter_side == 0.0:
					filter_side = -1.0 if absf(left-lat) > absf(right-lat) else 1.0
				target = clampf(filter_side*2.5, left, right)
			else:
				# 堵车时比较两侧真实空隙。并排的车会封住一侧，不能只看空路的宽度。
				var free_l := lat - left
				var free_r := right - lat
				for b: Array in ob:
					if b[0] < -hl - b[4] or b[0] > 10.0 or b[2] > 5.5:
						continue
					var width := hw + float(b[3]) + 0.22
					if absf(float(b[1]) - lat) < width:
						free_l = minf(free_l, float(b[1])-width-left)
						free_r = minf(free_r, right-float(b[1])-width)
					elif b[1] < lat:
						free_l = minf(free_l, lat - float(b[1]) - width)
					else:
						free_r = minf(free_r, float(b[1]) - lat - width)
				if filter_side == 0.0 or (free_l-free_r)*filter_side > 0.8:
					filter_side = -1.0 if free_l > free_r else 1.0
				target = clampf(lat + filter_side*2.5, left, right)
	if ob.is_empty():
		# 黄山路发车位偏离推荐线近四米。先沿自己的车道直线加速，再缓慢并回，车流挡路时交还动态选线。
		if dash and not cruise and i < 64:
			target = lerpf(clampf(side_pref, flo, fhi), target, smoothstep(22.0,64.0,i))
		blk = []
		want_off = lerpf(want_off, side_pref if calm > 0.0 else target, 0.25 if cruise else 0.64)
		return
	var best := 1e9
	var bo := off
	var block: Array = []
	var x := flo
	var tries_ := []
	while x <= fhi:
		tries_.append(x)
		x += 0.8
	tries_.append(clampf(0.0, flo, fhi))
	tries_.append(clampf(off, flo, fhi))
	if not cruise:
		tries_.append(clampf(target, flo, fhi))
	# 给每一辆即将交会的车生成左右两条恰好能通过的候选线。均匀采样容易漏掉窄缝。
	var avoid: Array = []
	if contest and not narrow and back_t <= 0.0 and v > 3.0 and (open_junctions or not express and not local_line):
		for b: Array in ob:
			if b[0] < hl or b[0] > minf(reach, 58.0) or b[2] > v - 0.8:
				continue
			var eta := maxf(0.0, (float(b[0]) - hl - float(b[4])) / maxf(1.0, v-float(b[2])))
			if eta > 2.3:
				continue
			if (express or local_line) and (b[6] or eta > 1.65 or b[2] > 2.5):
				continue
			var at := float(b[1]) + clampf(b[5], -2.5, 2.5) * minf(eta,1.5)
			var space := hw + float(b[3]) + (0.46 if b[2] < -1.0 else 0.34)
			if at-space >= flo and at-space <= fhi:
				tries_.append(at-space)
			if at+space >= flo and at+space <= fhi:
				tries_.append(at+space)
			if not b[6] and absf(at - lat) < space and (avoid.is_empty() or b[0] < avoid[0]):
				avoid = [b[0], at, space, eta]
	var margin := 0.35 if cruise else (0.26 if skill == ULTRA else 0.40) - 0.10 * float(traits.risk)
	for o: float in tries_:
		var cost := absf(o) * 0.25 + absf(o - off) * 0.55
		if not cruise:
			cost = absf(o - target) * (1.00 if attack else 0.74) + absf(o - off) * 0.42 + absf(o - want_off) * 0.12
			# 正在过弯就少横穿车道。遇到真障碍的碰撞代价仍高于变线代价。
			cost += corner_load * maxf(0.0, absf(o - lat) - 1.25) * 3.5
			if hold_pass > 0.0 and pass_side * (o - lat) < -0.7:
				cost += 1.4
			if o < flo or o > fhi:
				cost += 30.0
		if not avoid.is_empty():
			# 即将会车时优先保持选好的通过侧，避免来回摆动。若安全空间消失，碰撞代价会压过此项。
			if evade_t > 0.0 and (o - float(avoid[1])) * evade_side < 0.0:
				cost += 2.4
			if absf(o - float(avoid[1])) < float(avoid[2]):
				cost += 1.65 * (2.4 - float(avoid[3]))
		if o < lo:
			cost += 2.0 + (lo - o) * 2.0
		elif o > hi:
			cost += 2.0 + (o - hi) * 2.0
		var bl: Array = []
		for b: Array in ob:
			var gap: float = b[0] - hl - b[4]
			var close: float = maxf(v, 4.0) - b[2]                       # 停着的时候也按要起步算，不然看不见顶在车头前的车
			if b[0] < -hl - b[4] - 1.0:
				continue
			var t: float = 0.0 if gap <= 0.5 else (gap / close if close > 0.3 else 99.0)
			if t > 4.0:
				continue
			var bl_at: float = b[1] + clampf(b[5], -2.5, 2.5) * minf(t, 1.5)
			var room := absf(o - bl_at) - hw - float(b[3])
			# 到时候能不能移得过去
			var reach_o := move_toward(lat, o, (1.8 + v * 0.085) * t)
			var room2 := absf(reach_o - bl_at) - hw - float(b[3])
			var r := minf(room, room2)
			if gap <= 0.5 and b[0] > hl * 0.6 and absf(lat - bl_at) < hw + float(b[3]) - 0.15:      # 正顶在它屁股上
				var clear := absf(o - bl_at) - hw - float(b[3])
				if clear < 0.35:
					cost += 30.0
					if bl.is_empty() or b[0] < bl[0]:
						bl = b
				continue
			if gap <= 0.5:                                  # 已经并排：别往它那边挤
				if signf(bl_at - lat) == signf(o - lat) and absf(o - lat) > absf(bl_at - lat) - hw - float(b[3]) - 0.3:
					cost += 14.0
				continue
			if r < margin:
				cost += (30.0 if not b[6] else 18.0) * (1.25 - t / 4.0) + (margin - r) * 2.0
				if bl.is_empty() or b[0] < bl[0]:
					bl = b
			elif r < 1.0:
				cost += (1.0 - r) * (3.0 if cruise or not b[6] else 1.4 - 0.35 * float(traits.risk))
		if cost < best:
			best = cost
			bo = o
			block = bl
	if not avoid.is_empty() and absf(bo - float(avoid[1])) >= float(avoid[2]) - 0.02:
		evade_side = signf(bo - float(avoid[1]))
		evade_t = 0.48
	want_off = bo
	blk = block
	if not block.is_empty():                                # 怎么都躲不开：跟在后面
		var gap: float = maxf(0.0, block[0] - hl - block[4] - 2.0)
		if cruise:                                          # 跟车留出能绕过去的距离；车头前还有空就慢慢往外打
			var real := gap + 2.0
			gap = maxf(0.0, gap - (3.5 if not block[6] else 5.0 + v * 0.25))              # 前面是一起兜风的赛车：多留点，别贴着
			if real > 1.6 or block[4] == 0.45 or block[6]:
				cap_v = maxf(3.2, (0.88 if block[6] and gap <= 0.0 else 1.0) * sqrt(maxf(0.0, pow(maxf(0.0, block[2]), 2) + 2.0 * float(c.m.brake) * 0.40 * gap)))
				return
		if block.size() > 8:
			# 路口横车让开的时刻能预见时，按到达时间调整速度，不跟着横车沿本车方向的零速度刹停。
			var clear_in := float(block[8]) + 0.12
			var dist := maxf(0.0, float(block[0]) - hl - float(block[4]) - 0.60)
			if clear_in > 0.12 and dist > 0.0:
				var rolling := dist / clear_in
				var brake := float(c.m.brake) * 0.77
				var stop := sqrt(2.0 * brake * dist)
				cap_v = minf(cap_v, maxf(rolling, stop - 0.12*brake))
				return
		if not cruise and block[6]:
			# 出口太窄就跟车，直道重新尝试超越。把刹车距离留给前车的减速。
			gap = maxf(0.0, gap - maxf(0.0, v * (0.09 - 0.02 * float(traits.risk)) - 0.9))
		cap_v = minf(cap_v, maxf(2.4 if block[6] else 0.0 if gap < 0.5 else 3.0, sqrt(maxf(0.0, pow(maxf(0.0, block[2]), 2) * signf(block[2] + 0.001) + 2.0 * float(c.m.brake) * 0.55 * gap))))
		if open_junctions and not cruise and block[2] < -2.0 and not block[6] and gap > 0.4:
			# 迎面来车也在缩短间距。留给变线的时间只按实际相对速度计算。
			var decel := float(c.m.brake) * 0.72
			var oncoming := -float(block[2])
			var brake_v := sqrt(oncoming*oncoming + 2.0 * decel * gap) - oncoming
			cap_v = minf(cap_v, maxf(3.0, brake_v))
		if not cruise and not block[6] and back_t <= 0.0 and absf(block[2]) < 1.3:
			# 静止车封路时，让车低速靠近缺口，不在远处因预测重叠而停死。
			cap_v = maxf(cap_v, minf(4.4, maxf(2.3, gap)))
		if not cruise and block[6] and block[0] > hl+block[4] and v<4.5:
			cap_v = maxf(cap_v, 3.0)

func _where(p: Vector3, win: int, rear := 3) -> Array:
	var best := -1
	var bd := 26.0 * 26.0
	for o in range(-rear, win, 2):
		if not line.closed and (i + o < 0 or i + o >= line.n):
			continue
		var j := line.ix(i + o)
		var a := line.p[j]
		var d := (p.x - a.x) * (p.x - a.x) + (p.z - a.z) * (p.z - a.z)
		if d < bd:
			bd = d
			best = o
	if best == -1 and bd >= 26.0 * 26.0:
		return []
	var k := line.ix(i + best)
	var r := Vector2(p.x - line.p[k].x, p.z - line.p[k].z)
	if absf(p.y - line.p[k].y) > 3.5:
		return []
	return [k, best * RaceTrack.STEP + r.dot(line.t[k]) - Vector2(c.global_position.x - line.p[i].x, c.global_position.z - line.p[i].z).dot(line.t[i]), line.t[k].cross(r)]

## 赛道 du 是近路比常规走线多用的秒数。把进出弯、车宽、草地抓地和正路拥堵算进去。
func _worth_cut(d: Dictionary, turn_in: float) -> bool:
	if int(d.lv) > skill or float(d.hw) <= float(c.m.w) * 0.5 + 0.35:
		return false
	var saving := -float(d.du)
	var room := float(d.hw) - float(c.m.w) * 0.5
	var risk := 0.12 * turn_in + maxf(0.0, 1.0 - room) * 0.65
	var turf := 0.0
	var l: RaceTrack.Line = d.line
	for k in range(0, l.n, 4):
		if c.surface_at(l.p[k]) < 0.94:
			turf += 1.0
	# 地图的估算不含拐进支路再并回的完整代价。草地车和公路车分开估计。
	if turf > 0.0:
		risk += 0.28 + 0.74 * (1.0 - float(c.m.grass))
	risk += 0.28 * turn_in + 0.14 * absf(l.t[l.n - 1].angle_to(line.t[line.ix(d.i1)]))
	saving += (float(c.m.grass) - 0.62) * turf * 0.24
	# 入口的连续转向会使正在超车的车辆更难切入。仅在真有慢车挡路时增加绕行收益。
	var sharp := 0.0
	for k in mini(8, l.n):
		sharp = maxf(sharp, absf(l.k[k]))
	risk += smoothstep(0.012, 0.035, sharp) * (0.98 if attack else 0.46)
	if cap_v < c.speed() + 1.0:
		saving += minf(1.2, 0.16 + maxf(0.0, c.speed() - cap_v) * 0.10)
	elif attack:
		saving += 0.15
	if hold_pass > 0.0 and absf(lat_now) > 1.8:
		risk += 0.35
	var bias := float(traits.cut) * (0.15 if skill == ULTRA else 1.0)
	return saving + bias > risk + 0.45 * (1.0 - float(q.alt))

## 离岔口一百米左右决定一次，来得及提前刹车
func _maybe_alt() -> void:
	if force == -2 or force < 0 and float(q.alt) <= 0.0:
		return
	if next_alt >= 0:
		var d: Dictionary = race.track.alts[next_alt]
		var gap := int(d.i0) - i
		if line.closed:
			gap = posmod(gap + line.n / 2, line.n) - line.n / 2
		if gap <= 0:
			next_alt = -1
			if gap > -3 and c.speed() < alt_v + 3.0 and (force >= 0 or absf(lat_now) < minf(2.2, float(d.hw) - float(c.m.w) * 0.5)):
				alt = race.track.alts.find(d)
				shortcuts += 1
				line = d.line
				_profile()
				i = 0
				off = clampf(line.project(c.global_position, 0, 0, 3)[2], -1.5, 1.5)
				want_off = 0.0
		return
	for a in race.track.alts.size():
		var d: Dictionary = race.track.alts[a]
		var gap := posmod(int(d.i0) - i, line.n) if line.closed else int(d.i0) - i
		if gap > 34 or gap < 24 or skipped.get(a, -9) == row.lap or force >= 0 and a != force:
			continue
		skipped[a] = row.lap
		var l: RaceTrack.Line = d.line
		var turn_in := absf(line.t[line.ix(int(d.i0) - 1)].angle_to(l.t[mini(3, l.n - 1)]))
		if force >= 0 or _worth_cut(d, turn_in):
			next_alt = a
			var pf := l.speeds(c.key, q.pace, q.brk)
			alt_v = minf(pf[0], minf(pf[2], sqrt(float(c.m.lat) * float(q.pace) * 9.0 / maxf(0.08, turn_in))))
			return

## 离开了线：在上一道门和下一道门之间找最近的一点接着跑
func _regain() -> int:
	var tr := race.track
	var a: int = tr.start_i if row.next == 0 else int(tr.gate(row.next - 1).i)
	var b: int = int(tr.gate(row.next).i)
	if express:
		a = tr.start_i if row.next == 0 else gates[row.next - 1]
		b = gates[row.next]
	if tr.closed and b <= a:
		b += line.n
	var best := a
	var bd := 1e18
	for j in range(a, b + 1):
		var d := c.global_position.distance_squared_to(line.p[line.ix(j)])
		if d < bd:
			bd = d
			best = j
	return line.ix(best)
