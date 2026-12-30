class_name Bot
extends Node
## 自动化测试用的“玩家”。走和真人完全相同的输入与请求接口。
## --bot="步骤;步骤;..."，每步是 命令=参数。表达式里可用 w(World) me(Player) o(探索 w.fun) net bot。
## 命令：solo host join=ip  wait=秒  until=表达式|超时秒|说明  check=表达式|说明  go=x,z[,run]  face=x,z
##       drive=油门,转向,秒[,手刹]  lane=路线号,秒,限速  use=种类[,编号]  car=编号  exit  seat=号  say=文字
##       tp=x,z（仅 --cheat 的房主接受） look=朝向度,俯仰度  cam=号  snap=文件  spam=秒（随机乱按） leave  call=表达式

var main: Main
var steps: PackedStringArray
var fails := 0
var passes := 0
var ended_msg := ""
var toasts: Array[String] = []
var said: Array[String] = []
var marks := {}
var goal := Vector2.INF
var run := false
var held := {"thr": 0.0, "st": 0.0, "hand": false, "horn": false}
var lane := -1
var way: Array[Vector2] = []
var lane_v := 12.0
var spam := false
var jump := false
var face_yaw := PI
var paid := 0
var tag := ""
var t0 := 0
var hits: Array[String] = []            ## 最近的碰撞
var _hit_ms := {}
var _down := false

## 限时按游戏时间算：机器忙的时候物理步数跟不上，游戏里的一秒会比真实的一秒长，按墙上的钟掐会冤枉。
## 另有真实时间上限（4 倍），真卡死了照样判失败
class Limit:
	var f := 0
	var ms := 0
	func _init(sec: float) -> void:
		f = Engine.get_physics_frames() + int(sec * 60.0)
		ms = Time.get_ticks_msec() + int(sec * 4000.0)
	func left() -> bool:
		return Engine.get_physics_frames() < f and Time.get_ticks_msec() < ms

func _ready() -> void:
	tag = Settings.player_name
	t0 = Time.get_ticks_msec()
	Net.ended.connect(func(m: String) -> void:
		ended_msg = m if m != "" else "自己离开")
	Net.entered.connect(func() -> void: _hook.call_deferred())
	if Settings.args.has("cases"):                                # --bot=组.角色 --cases=用例文件
		var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Settings.args.cases))
		var k := String(Settings.args.bot).split(".")
		steps = PackedStringArray(j[k[0]].roles[k[1]].steps)
	else:
		steps = String(Settings.args.bot).split(";", false)
	if Settings.args.has("menu"):
		main.show_menu("")
	_run.call_deferred()

func _hook() -> void:
	var w := main.world
	if w == null:
		return
	w.toast.connect(func(t: String, _k: int) -> void: toasts.append(t))
	w.chat.connect(func(_who: String, sl: int, t: String) -> void:
		said.append(t)
		if t == "递回来" and w.host:
			Net.act("use", ["hand", w.by_slot(sl)]))
	w.money_changed.connect(func(d: int) -> void:
		if d > 0:
			paid += 1)
	if not Settings.args.has("manual"):
		w.input_override = _input_for

func has_toast(s: String) -> bool:
	for t in toasts:
		if t.contains(s):
			return true
	return false

func heard(s: String) -> bool:
	return s in said

func mark(k: String, v: Variant) -> bool:
	marks[k] = v
	return true

# ---- 只在测试里用的小工具 ----
func crash_if(c: bool) -> bool:
	## 模拟游戏崩溃：不打招呼直接结束进程
	if c:
		out("DONE 通过 %d 失败 %d（按用例强制结束）" % [passes, fails])
		OS.kill(OS.get_process_id())
	return c

func tp_to(p: Vector3) -> void:
	Net.act("tp", [p.x + 0.7, p.z, p.y + 0.1])

func near_id(k: String) -> int:
	var w := main.world
	var b := -1
	var bd := 1e9
	for e: Dictionary in w.fun.pts:
		var d: float = e.p.distance_to(w.me.global_position)
		if e.k == k and d < bd:
			bd = d
			b = e.id
	return b

func reset_dbg() -> void:
	main.world.dbg.fix = 0
	main.world.dbg.fix_err = 0.0
	main.world.dbg.fix_max = 0.0

func near_host() -> bool:
	return true

func host_back() -> void:
	Net.act("chat", ["递回来"])

func give(n: int) -> void:
	main.world.add_money(main.world.me, n, "测试")

## 把车放到第 l 条行车路线的 s 处（0..1），车头顺着路
func to_lane(i: int, l: int, s: float) -> void:
	var ln := main.world.traffic.lanes[l]
	var p := ln.at(s * ln.n)
	var t := ln.at(s * ln.n + 1.0) - p
	main.world.cars[i].place(Vector3(p.x, MapData.H(p.x, p.y) + 0.05, p.y), atan2(-t.x, -t.y))

func aim_car(i: int, y: float) -> void:
	main.world.cars[i].place(main.world.cars[i].global_position, y)

## 行人路网和站着的人有没有穿进墙里
func paths_clear() -> bool:
	var w := main.world
	var sp := w.get_world_3d().direct_space_state
	var qp := PhysicsShapeQueryParameters3D.new()
	var sh := SphereShape3D.new()
	sh.radius = 0.32
	qp.shape = sh
	qp.collision_mask = 1
	var bad := {}
	var nodes := MapData.walk_nodes()
	for e: Array in MapData.walk_edges():
		var a := nodes[e[0]]
		var b := nodes[e[1]]
		var n := int(a.distance_to(b) / 0.4)
		for i in n + 1:
			var p := a.lerp(b, float(i) / n)
			for sd: float in [0.0, -1.0, 1.0]:
				var u := (b - a).normalized() * sd * float(e[3])
				qp.transform = Transform3D(Basis(), MapData.at(p.x - u.y, p.y + u.x) + Vector3(0, 1.0, 0))
				if not sp.intersect_shape(qp, 1).is_empty():
					bad["路段 %d-%d 偏 %.1f" % [e[0], e[1], sd]] = Vector2(p.x - u.y, p.y + u.x).snapped(Vector2.ONE * 0.1)
	for q in w.npcs.list:
		if not q.moves and q.rest != Npcs.SIT and q.rest != Npcs.SIT_TALK:
			qp.transform = Transform3D(Basis(), Vector3(q.pos.x, q.pos.y + 1.0, q.pos.z))
			if not sp.intersect_shape(qp, 1).is_empty():
				bad["人物 %d" % q.id] = q.pos.snapped(Vector3.ONE * 0.1)
	for k: String in bad:
		var at: Variant = bad[k]
		qp.transform.origin = MapData.at(at.x, at.y) + Vector3.UP if at is Vector2 else at + Vector3.UP
		var h := sp.intersect_shape(qp, 1)
		var what := ""
		if not h.is_empty():
			var o: CollisionObject3D = h[0].collider
			var sn: Node3D = o.shape_owner_get_owner(o.shape_find_owner(h[0].shape)) as Node3D if h[0].shape < o.get_child_count() else null
			if sn is CollisionShape3D and sn.shape is BoxShape3D:
				what = "盒 %s 大小 %s" % [sn.global_position.snapped(Vector3.ONE * 0.1), sn.shape.size.snapped(Vector3.ONE * 0.1)]
			else:
				what = "%s %s" % [o.name, sn.global_position.snapped(Vector3.ONE * 0.1) if sn else ""]
		out("挡住 %s %s ← %s" % [k, at, what])
	return bad.is_empty()

func ports_quiet() -> bool:
	return udp_free(int(Settings.args.port)) and Net._answer == null and Net.multiplayer.multiplayer_peer is OfflineMultiplayerPeer

func fake_version(v: String) -> void:
	ProjectSettings.set_setting("application/config/version", v)

func udp_free(p: int) -> bool:
	var u := PacketPeerUDP.new()
	var r := u.bind(p, "127.0.0.1" if Net.local_only() else "*") == OK
	u.close()
	return r

func wipe_save() -> void:
	for f in ["world_main.json", "world_main.json.bak"]:
		if FileAccess.file_exists(Settings.dir() + f) and Settings.args.has("profile"):
			DirAccess.remove_absolute(Settings.dir() + f)

## 仿 0.2.0 的存档：有送餐字段、没有“认识的地方”，只有四辆车
func old_save() -> void:
	var c := {}
	for i in 4:
		c[str(i)] = 7 - i
	SaveStore.write(SaveStore.path("main"), {"map": "m2-3", "players": {Settings.token: {"name": "老玩家", "money": 88, "orders": 3, "paid": [1, 2, 3]}}, "cars": c, "stats": {"orders": 3}, "next_order": 4})

## 人站的地方低于脚下任何一层地面，就是掉下去了
func count_act(k: int) -> int:
	var n := 0
	for p: Player in main.world.players.values():
		n += 1 if p.act == k else 0
	return n

func by_nick(s: String) -> Player:
	for p: Player in main.world.players.values():
		if p.nick == s:
			return p
	return null

func near_nick(s: String, r: float) -> bool:
	return by_nick(s) != null and by_nick(s).global_position.distance_to(main.world.me.global_position) < r

func tp_nick(s: String) -> void:
	tp_to(by_nick(s).global_position)

func hand_to(s: String) -> void:
	Net.act("use", ["hand", by_nick(s).pid])

func sat_id(s: String) -> int:
	return by_nick(s).act_id

func park(i: int, x: float, z: float, y: float) -> void:
	main.world.cars[i].place(MapData.at(x, z) + Vector3(0, 0.1, 0), y)

## 每部电梯每层都到一遍，看站不站得住
func lifts_ok() -> void:
	var bad := ""
	var w := main.world
	for i in MapData.logic.lifts.size():
		var l: Dictionary = MapData.logic.lifts[i]
		Net.act("tp", [l.x, l.z, float(l.s[-2][1]) + 0.1])
		await get_tree().create_timer(0.35).timeout
		for k in l.s.size():
			w.fun.lift(w.me, i, k)
			await get_tree().create_timer(0.45).timeout
			if absf(w.me.global_position.y - float(l.s[k][1])) > 0.3 or not on_floor():
				bad += "%s %s %s; " % [l.n, l.s[k][0], w.me.global_position]
	marks.lifts = bad

## 天使路上让 i 号车以 v 米/秒撞一个路人，off 是偏离车头中线多少米，luck 指定随机数。旁边放几个人
func crash(i: int, v: float, off: float, luck: float, riding := false) -> void:
	var w := main.world
	var ns := w.npcs
	ns.luck = luck
	var a := Vector3(622.0, 0, 126.0)
	var f := Vector3(4.5, 0, 77.9).normalized()
	var r := Vector3(-f.z, 0, f.x)
	var n: Npcs.Npc = null
	var extra := 0
	for q in ns.list:
		if riding and q.lane and n == null or not riding and n == null and q.kind == "walker" and q.id % 9 == int(marks.get("who", 2)):
			n = q
	for q in ns.list:
		q.job = ""
		if q != n and q.kind == "walker" and extra < 5:
			extra += 1
			q.pos = MapData.at(a.x + (5.5 if extra % 2 else -5.0), a.z + 4.0 + extra * 2.2)
			q.path = PackedInt64Array()
			q.wait = 3.0
			q.sore = 0.0
			q.down_t = 0.0
	marks.npc = n.id
	n.air = false
	n.near = true
	n.sore = 0.0
	n.hp = 100.0
	n.push_t = 0.0
	n.down_t = 0.0
	n.dodge_cd = 9.0
	n.wait = 1.3 if riding else 30.0                             # 骑车的人等得再久就算是摔在地上，不会再被撞一次
	n.how = ""
	n.pos = MapData.at(a.x + r.x * off, a.z + r.z * off)
	n.off = Vector3.ZERO
	n.lat = 0.0
	n.lat_t = 0.0
	n.by_t = -99
	n.anim = Npcs.RIDE if riding else n.anim
	n.yaw = atan2(r.x, r.z)
	n.track.clear()
	if riding:
		var p0 := n.lane.at(n.s)
		n.off = n.pos - Vector3(p0.x, MapData.H(p0.x, p0.y), p0.y)
	var gap := 5.0 if v > 8.0 else 3.1
	w.cars[i].place(MapData.at(a.x - f.x * gap, a.z - f.z * gap) + Vector3(0, 0.05, 0), atan2(-f.x, -f.z))
	w.cars[i].vel = f * v
	marks.car = i
	face_yaw = NAN

## 连拍：n 张，隔 gap 秒，侧面跟拍
func film(name_: String, n: int, gap: float, dist_: float, side: float) -> void:
	var c := Camera3D.new()
	main.world.add_child(c)
	c.fov = 45
	c.current = true
	var q := npc()
	var at := q.pos
	for k in n:
		var t := 0.0
		while t < gap:
			await get_tree().process_frame
			t += get_process_delta_time()
			at = at.lerp(q.pos, 0.2)
			c.global_position = at + Vector3(side * dist_, 1.7, -dist_ * 0.35)
			c.look_at(at + Vector3(0, 0.7, 0))
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s%s_%d.png" % [Settings.args.get("out", ""), name_, k])
	main.world.cam.make_current()
	c.queue_free()

## 撞一棵树，侧面连拍 n 张
func tree_film(name_: String, k: String, sp: float, n: int, gap: float) -> void:
	var w := main.world
	var at := _ram_spot(k, 1)
	var car := w.cars[1]
	car.place(at[0], at[1])
	car.vel = car.forward() * sp
	held = {"thr": 0.1, "st": 0.0, "hand": false, "horn": false}
	var f := car.forward()
	var hit: Vector3 = at[0] + f * (float(at[2]) + float(car.spec.len) * 0.5)
	var c := Camera3D.new()
	w.add_child(c)
	c.fov = 55
	c.current = true
	c.global_position = hit + Vector3(-f.z, 0, f.x) * 7.5 - f * 4.0 + Vector3(0, 2.2, 0)
	c.look_at(hit + Vector3(0, 1.6, 0))
	while w.trees.breaks + w.trees.shakes == 0:
		await get_tree().process_frame
	for i in n:
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s%s_%d.png" % [Settings.args.get("out", ""), name_, i])
		await get_tree().create_timer(gap).timeout
	w.cam.make_current()
	held = {"thr": 0.0, "st": 0.0, "hand": true, "horn": false}
	marks.film = true

## 起跳到落地连拍 12 张，侧面看。moving 是跑着跳
func jump_film(name_: String, moving: bool) -> void:
	var me := main.world.me
	me.place(MapData.at(627.2, 132.0) + Vector3(0, 0.05, 0), PI)
	face_yaw = PI
	if moving:
		goal = Vector2(629.2, 165.0)
		run = true
		await get_tree().create_timer(1.2).timeout
	await get_tree().create_timer(0.4).timeout
	var c := Camera3D.new()
	main.world.add_child(c)
	c.fov = 40
	c.current = true
	c.global_position = me.global_position + Vector3(-5.0, 1.2, 0.4)
	jump = true
	var t := 0.0
	for k in 12:
		while t < k * 0.085:
			await get_tree().process_frame
			t += get_process_delta_time()
			if t > 0.15:
				jump = false
			var at := me.global_position
			at.y = 4.65
			c.global_position = at + Vector3(-5.0, 1.2, 0.4)
			c.look_at(at + Vector3(0, 1.1, 0))
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s%s_%d.png" % [Settings.args.get("out", ""), name_, k])
	goal = Vector2.INF
	run = false
	jump = false
	main.world.cam.make_current()
	c.queue_free()
	await get_tree().create_timer(1.0).timeout

## 房主把被撞的人最后停在哪儿报出去，客户端拿自己画面里的位置来比
func fall_say() -> void:
	var n := npc()
	Net.act("chat", ["落 %d %.2f %.2f %s" % [n.id, n.pos.x, n.pos.z, n.how]])

func fall_same() -> bool:
	for s in said:
		if s.begins_with("落 "):
			var q := s.split(" ")
			var n := main.world.npcs.list[int(q[1])]
			out("房主说停在 %s %s，本机画在 %s，本机收到 %s" % [q[2], q[3], n.track.pos, main.world.npcs.seen.get(n.id, "")])
			return Vector2(n.track.pos.x - float(q[2]), n.track.pos.z - float(q[3])).length() < 0.5 and main.world.npcs.seen.get(n.id, "") == q[4]
	return false

## 有几个人在围观、帮忙、拍照
func busy() -> int:
	var k := 0
	for n in main.world.npcs.list:
		k += 1 if n.job != "" else 0
	return k

func on_floor() -> bool:
	var p := main.world.me.global_position
	var q := PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.5, 0), p - Vector3(0, 0.6, 0), 1)
	return not main.world.get_world_3d().direct_space_state.intersect_ray(q).is_empty()

## 离某点最近的一件某类物件
func prop(k: String, x: float, z: float) -> int:
	var pr := main.world.props
	var b := -1
	var bd := 1e9
	for i in pr.kind.size():
		var d := Vector2(pr.pos[i].x - x, pr.pos[i].z - z).length_squared()
		if pr.name_of(i) == k and d < bd and pr.st[i] == Knock.HOME and MapData.in_bounds(pr.pos[i]):
			bd = d
			b = i
	return b

## 找一件四周有空地的，把车（或人）摆在 gap 米外正对着它。返回编号
## 先找 3 米宽的空道，没有再退到 2.3 米：道太窄时车稍微一偏就会蹭到旁边的墙
func ram(car: int, k: String, gap: float, seed_ := 0) -> int:
	var i := _ram(car, k, gap, seed_, 3.0)
	return i if i >= 0 else _ram(car, k, gap, seed_, 2.3)

func _ram(car: int, k: String, gap: float, seed_: int, wide: float) -> int:
	var pr := main.world.props
	var sp := main.world.get_world_3d().direct_space_state
	var ids := []
	for i in pr.kind.size():
		if pr.name_of(i) == k and pr.st[i] == Knock.HOME and MapData.inside(Vector2(pr.pos[i].x, pr.pos[i].z), -20.0):
			ids.append(i)
	var row: Array[RID] = []                                     # 雪糕筒都是成排摆的，连着撞倒几个也行
	if k == "cone":
		for i: int in ids:
			row.append(pr.stand[i])
	for n in ids.size():
		var i: int = ids[(n * 7 + seed_) % ids.size()]
		var p := pr.pos[i]
		for a in 24:
			var d := Vector3(sin(a * TAU / 24.0), 0, cos(a * TAU / 24.0))
			var from := p + d * (gap + 3.0)
			if absf(MapData.H(from.x, from.z) - MapData.H(p.x, p.z)) > 0.5:
				continue
			var good := true
			var r := Vector3(d.z, 0, -d.x)
			var sh := PhysicsShapeQueryParameters3D.new()
			var bx := BoxShape3D.new()
			var ends := 1.3 if k in ["scooter", "bike"] else 3.4 if k == "parked" else -7.0
			bx.size = Vector3(wide, 1.2, gap + 3.0 - ends)
			sh.shape = bx
			sh.transform = Transform3D(Basis(Vector3.UP, atan2(d.x, d.z)), p + d * (gap + 3.0 + ends) * 0.5 + Vector3(0, 0.95, 0))
			sh.collision_mask = 1 | 4 | Knock.LAYER
			sh.exclude = [main.world.cars[maxi(0, car)].get_rid(), pr.stand[i], main.world.me.get_rid()] + row
			if not sp.intersect_shape(sh, 1).is_empty():
				continue
			for uu in 15:
				var u := (uu % 5 - 2) * 0.58
				var hy := Vector3(0, [0.7, 0.35, 1.25][uu / 5], 0)
				var q := PhysicsRayQueryParameters3D.create(from + r * u + hy, p + d * (1.3 if k in ["scooter", "bike"] else 3.4 if k == "parked" else -7.0) + r * u + hy, 1 | 4 | Knock.LAYER)
				q.exclude = [main.world.cars[maxi(0, car)].get_rid(), pr.stand[i]] + row
				if not sp.intersect_ray(q).is_empty():
					good = false
					break
			if good:
				var at := p + d * gap
				at.y = maxf(MapData.H(at.x, at.z), p.y - 0.05) + 0.08
				if car >= 0:
					main.world.cars[car].place(at, atan2(d.x, d.z))
				else:
					main.world.me.place(at, atan2(d.x, d.z))
					face_yaw = atan2(d.x, d.z)
				return i
	return -1

## 每样都开车撞一遍
func ram_all(car: int) -> void:
	var bad := ""
	var w := main.world
	for k: String in ["cone", "bollard", "signp", "bin", "bike", "scooter", "aboard", "crate"]:
		var i := ram(car, k, 16.0)
		if i < 0:
			out("%s 四周都不空，换近一点" % k)
			i = ram(car, k, 9.0)
		if i < 0:
			i = _ram(car, k, 7.0, 0, 2.1)
		if i < 0:                                             # 靠墙摆的，后面不够七米：只要车前面开得过去就行
			var at := _ram_spot(k, 0)
			if not at.is_empty():
				w.cars[car].place(at[0], at[1])
				var best := 99.0
				for j in w.props.kind.size():
					var aim: Vector3 = at[0] - Vector3(sin(at[1]), 0, cos(at[1])) * (at[2] + w.cars[car].spec.len * 0.5)
					if w.props.name_of(j) == k and w.props.st[j] == Knock.HOME and w.props.pos[j].distance_to(aim) < best:
						best = w.props.pos[j].distance_to(aim)
						i = j
		if i < 0:
			bad += k + " 找不到空地; "
			continue
		var home := w.props.pos[i]
		held.thr = 1.0
		var v0 := 0.0
		var end := Time.get_ticks_msec() + 5000
		while w.props.st[i] == Knock.HOME and Time.get_ticks_msec() < end:
			v0 = w.cars[car].speed()
			await get_tree().physics_frame
		await get_tree().physics_frame
		var v1 := w.cars[car].speed()
		held = {"thr": -1.0, "st": 0.0, "hand": true, "horn": false}
		await get_tree().create_timer(3.2).timeout
		held = {"thr": 0.0, "st": 0.0, "hand": false, "horn": false}
		var x := w.props.where(i)
		if w.props.live.has(i) and w.props.live[i].body:
			x = w.props.live[i].body.global_transform
		var up := x.basis.y.normalized().y
		var g := MapData.H(x.origin.x, x.origin.z)
		out("撞 %s #%d 速度 %.1f→%.1f 飞出 %.1f 米 直立 %.2f 离地 %.2f" % [k, i, v0, v1, dist(x.origin, home), up, x.origin.y - g])
		if w.props.st[i] == Knock.HOME:
			out("没撞到：车在 %s 物件在 %s 碰到 %s" % [w.cars[car].global_position, home, (_who(w.cars[car]) + str(w.cars[car].hit_info.get_collider())) if w.cars[car].hit_info else "无"])
		if w.props.st[i] != Knock.DOWN or dist(x.origin, home) < 0.4 or dist(x.origin, home) > 35.0 or absf(x.origin.y - g) > 1.3 or v1 < v0 * 0.55:
			bad += "%s 状态%d; " % [k, w.props.st[i]]
	marks.ram = bad

## 走到一辆车旁边骑上去。返回编号
func hop(k: String, x: float, z: float) -> int:
	var i := prop(k, x, z)
	var p := main.world.props.pos[i]
	Net.act("tp", [p.x + 0.7, p.z, p.y + 0.1])
	marks.hop = i
	return i

func hop_on() -> void:
	Net.act("ride", [marks.hop])

## 把骑着的车摆到第 l 条行车路线 s 处，车头顺着路
func ride_lane(l: int, s: float) -> void:
	var ln := main.world.traffic.lanes[l]
	var p := ln.at(s * ln.n)
	var t := ln.at(s * ln.n + 1.0) - p
	main.world.me.place(MapData.at(p.x, p.y) + Vector3(0, 0.05, 0), atan2(-t.x, -t.y))

## 离某点最近、站着的某类路人，把自己摆到面前 d 米，面朝对方
func face_npc(kind: String, d: float) -> int:
	var w := main.world
	var best := -1
	var bd := 1e9
	for n in w.npcs.list:
		var r := n.pos.distance_to(w.me.global_position)
		if n.kind == kind and n.down_t <= 0.0 and r < bd:
			bd = r
			best = n.id
	var n := w.npcs.list[best]
	var u := Vector3(sin(n.yaw), 0, cos(n.yaw)) * -1.0
	w.me.place(n.pos + u * d + Vector3(0, 0.05, 0), atan2(u.x, u.z))
	face_yaw = atan2(u.x, u.z)
	marks.npc = best
	return best

## 让一辆车从 12 米外以 v 米/秒 冲过来
func _car_to(i: int, at: Vector3, v: float) -> void:
	var w := main.world
	var sp := w.get_world_3d().direct_space_state
	for a in 24:
		var d := Vector3(sin(a * TAU / 24.0), 0, cos(a * TAU / 24.0))
		var sh := PhysicsShapeQueryParameters3D.new()
		var bx := BoxShape3D.new()
		bx.size = Vector3(2.2, 1.0, 18.0)
		sh.shape = bx
		sh.transform = Transform3D(Basis(Vector3.UP, atan2(d.x, d.z)), at + d * 6.0 + Vector3(0, 1.0, 0))
		sh.collision_mask = 1 | 4
		sh.exclude = [w.cars[i].get_rid(), w.me.get_rid()]
		if absf(MapData.H(at.x + d.x * 12.0, at.z + d.z * 12.0) - at.y) < 0.4 and sp.intersect_shape(sh, 1).is_empty():
			var p := at + d * 12.0
			w.cars[i].place(MapData.at(p.x, p.z) + Vector3(0, 0.05, 0), atan2(d.x, d.z))
			w.cars[i].vel = -d * v
			out("车从 %s 冲过来" % (d * 12.0))
			return
	out("找不到能冲过来的方向")

func car_at_me(i: int, v: float) -> void:
	_car_to(i, main.world.me.global_position, v)

func car_at_npc(i: int, v: float) -> void:
	face_npc("walker", 4.0)
	_car_to(i, npc().pos, v)

## 骑着车摆到一面墙前 d 米
func wall(d: float) -> void:
	var w := main.world
	var sp := w.get_world_3d().direct_space_state
	for a in 48:
		var c := Vector3(-32, MapData.H(-32, 62) + 0.55, 62)
		var u := Vector3(sin(a * TAU / 48.0), 0, cos(a * TAU / 48.0))
		var h := sp.intersect_ray(PhysicsRayQueryParameters3D.create(c, c + u * 90.0, 1))
		if h and absf(h.normal.y) < 0.1 and h.normal.dot(-u) > 0.95 and c.distance_to(h.position) > d + 2.0:
			var p: Vector3 = h.position - u * d
			if absf(MapData.H(p.x, p.z) - c.y + 0.55) < 0.5:
				w.me.place(MapData.at(p.x, p.z) + Vector3(0, 0.05, 0), atan2(-u.x, -u.z))
				return
	out("找不到墙")

## 哪些东西不在原位、各在哪：位置取到半米，用来比对几台机器是不是一样
func sig() -> String:
	var pr := main.world.props
	var ids := pr.live.keys()
	ids.sort()
	var s := ""
	for i: int in ids:
		s += "%d:%d " % [i, pr.st[i]]
	return "状态%d件%d" % [ids.size(), s.hash() % 1000000]

func rest_at(i: int) -> Vector3:
	var pr := main.world.props
	return pr.live[i].body.global_position if pr.live.has(i) and pr.live[i].body else pr.where(i).origin

## 房主把某件东西的位置说出来，客户端拿来比
func tell_at(i: int) -> void:
	var p := rest_at(i)
	Net.act("chat", ["位%d,%.2f,%.2f,%.2f" % [i, p.x, p.y, p.z]])

func same_at() -> bool:
	for s in said:
		if s.begins_with("位"):
			var q := s.substr(1).split(",")
			var d := rest_at(int(q[0])).distance_to(Vector3(float(q[1]), float(q[2]), float(q[3])))
			out("第 %s 件和房主差 %.3f 米" % [q[0], d])
			if d > 0.12:
				return false
	return true

func pvp(on: bool) -> void:
	Settings.pvp = on

func left_count() -> int:
	var n := 0
	for i: int in main.world.props.live:
		n += 1 if main.world.props.st[i] == Knock.LEFT else 0
	return n

func tell_downs() -> void:
	for i: int in main.world.props.live:
		if main.world.props.st[i] == Knock.DOWN:
			tell_at(i)
			await get_tree().create_timer(0.45).timeout

## 客户端：用测试传送把车摆到一件东西正前方
func ask_ram(k: String) -> void:
	var w := main.world
	var c := w.cars[w.me.car]
	var at := c.global_position
	var y := c.yaw
	for n in 80:                                                                 # 先找宽道，再找窄道
		var i := _ram(w.me.car, k, 14.0, n % 40, 3.0 if n < 40 else 2.3)
		var u := c.forward()
		var p := c.global_position
		c.place(at, y)
		if i >= 0 and absf(angle_difference(atan2(-u.x, -u.z), y)) < 0.14:      # 传送不改朝向，要挑一个正好顺着的
			Net.act("tp", [p.x, p.z, p.y])
			return
	out("没找到顺着车头方向的")

func npc() -> Npcs.Npc:
	return main.world.npcs.list[marks.npc]

func punch(k := 0) -> void:
	main.world.press_hit(k)

func punch_n(n: int, k := 0) -> void:
	for i in n:
		if marks.has("npc") and main.world.host:
			var q := npc().pos - main.world.me.global_position
			face_yaw = atan2(-q.x, -q.z)
			main.world.me.yaw = face_yaw
			main.world.cam.yaw = face_yaw
		main.world.press_hit(k)
		await get_tree().create_timer(0.72).timeout

func face_nick(s: String, d: float) -> void:
	var q := by_nick(s)
	var u := q.fwd()
	Net.act("tp", [q.global_position.x + u.x * d, q.global_position.z + u.z * d, q.global_position.y + 0.05])
	await get_tree().create_timer(0.4).timeout
	var r := q.global_position - main.world.me.global_position
	face_yaw = atan2(-r.x, -r.z)
	main.world.cam.yaw = face_yaw

func break_save() -> void:
	var f := FileAccess.open(Settings.dir() + "world_main.json", FileAccess.READ_WRITE)
	f.seek(60)
	f.store_string("坏掉了")
	f.close()

func out(s: String) -> void:
	print("[%s %5.1fs] %s" % [tag, (Time.get_ticks_msec() - t0) / 1000.0, s])

func ev(x: String) -> Variant:
	var e := Expression.new()
	if e.parse(x, ["w", "me", "o", "net", "bot", "main", "MapData"]) != OK:
		out("表达式错误 " + x + " " + e.get_error_text())
		return null
	var w := main.world
	return e.execute([w, w.me if w else null, w.fun if w else null, Net, self, main, MapData], self, false)

func ok(c: bool, what: String, extra := "") -> void:
	if c:
		passes += 1
		out("PASS " + what)
	else:
		fails += 1
		out("FAIL " + what + ("  " + extra if extra != "" else ""))
		_scene()

## 每次够重的碰撞都记下来（谁、撞到什么、在哪、多快），失败时一起打印，不用靠重跑去碰运气
func _physics_process(_dt: float) -> void:
	var w := main.world
	if w == null or not w.is_node_ready():
		return
	for c: Car in w.cars:
		if c.last_hit > 1.0 and c.hit_info != null and is_instance_valid(c.hit_info.get_collider()):
			var k := "%5.1fs 车%d 在 %s 速度 %.1f 力度 %.1f 撞 %s" % [(Time.get_ticks_msec() - t0) / 1000.0, c.id, c.global_position.snapped(Vector3.ONE * 0.1), c.speed(), c.last_hit, _who(c)]
			if hits.is_empty() or Time.get_ticks_msec() - _hit_ms.get(c.id, -9999) > 300:
				hits.append(k)
				if hits.size() > 40:
					hits.pop_front()
			_hit_ms[c.id] = Time.get_ticks_msec()
	if w.me != null and (w.me.down_t > 0.0) != _down:
		_down = not _down
		if _down:
			hits.append("%5.1fs 我倒了，在 %s 速度 %.1f" % [(Time.get_ticks_msec() - t0) / 1000.0, w.me.global_position.snapped(Vector3.ONE * 0.1), w.me.vel.length()])

## 失败那一刻的现场：我、我的车、附近的车、最近的碰撞
func _scene() -> void:
	var w := main.world
	if w == null or w.me == null:
		return
	var at := w.me.global_position
	out("  现场：我在 %s 动作 %d 倒地 %.1f 车 %d" % [at.snapped(Vector3.ONE * 0.1), w.me.act, w.me.down_t, w.me.car])
	for c: Car in w.cars:
		if dist(c.global_position, at) < 15.0 or c.id == w.me.car:
			out("  现场：车%d 在 %s 速度 %.1f 损坏 %.2f 座位 %s 距我 %.1f" % [c.id, c.global_position.snapped(Vector3.ONE * 0.1), c.speed(), c.damage, c.seats, dist(c.global_position, at)])
	for h: String in hits.slice(-10):
		out("  碰撞：" + h)

func dist(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x - b.x, a.z - b.z).length()

func _run() -> void:
	var i := -1
	while i + 1 < steps.size():
		i += 1
		var s := steps[i].strip_edges()
		var c := s.get_slice("=", 0)
		var a := s.substr(c.length() + 1) if s.contains("=") else ""
		var q := a.split(",")
		match c:
			"solo": Net.solo()
			"host":
				var e := Net.host(int(Settings.args.get("port", Net.GAME_PORT)))
				out("建房 " + ("成功" if e == "" else e))
				if e != "":
					ended_msg = e
			"join":
				ended_msg = ""
				var e := Net.join(a, int(Settings.args.get("port", Net.GAME_PORT)))
				if e != "":
					ended_msg = e
			"rejoin":                                       # 地址,秒数：被拒绝就隔两秒再试
				var rj := a.split(",")
				var rj_end := Time.get_ticks_msec() + int(float(rj[1]) * 1000.0)
				while Time.get_ticks_msec() < rj_end and (main.world == null or main.world.me == null):
					ended_msg = ""
					var rj_e := Net.join(rj[0], int(Settings.args.get("port", Net.GAME_PORT)))
					var rj_t := Time.get_ticks_msec() + 9000
					while rj_e == "" and ended_msg == "" and Time.get_ticks_msec() < rj_t and (main.world == null or main.world.me == null):
						await get_tree().process_frame
					if main.world == null or main.world.me == null:
						await get_tree().create_timer(2.0).timeout
			"leave": Net.leave()
			"wait": await get_tree().create_timer(float(a)).timeout
			"until":
				var p := a.split("|")
				var end := Limit.new(float(p[1]))
				var r := false
				while end.left() and not r:
					r = ev(p[0]) == true
					await get_tree().process_frame
				if p.size() > 2 or not r:
					ok(r, p[2] if p.size() > 2 else "等待 " + p[0], str(ended_msg))
			"check":
				var p := a.split("|")
				var v: Variant = ev(p[0])
				ok(v == true, p[1] if p.size() > 1 else p[0], "得到 %s" % v)
			"phase":
				if main.bench:
					main.bench.phase(a)
			"again":                                              # 采样时间没到就跳回第几步
				if main.bench and main.bench.more():
					i = int(a) - 1
			"finish":
				if main.bench:
					main.bench.finish()
			"print": out(a + " = " + str(ev(a)))
			"call": ev(a)
			"jumpfilm": await jump_film(q[0], q[1] == "1")
			"film": await film(q[0], int(q[1]), float(q[2]), float(q[3]), float(q[4]))
			"push":                                               # 朝一个方向硬走 3 秒，用来试边界挡不挡得住
				goal = Vector2(float(q[0]), float(q[1]))
				run = true
				await get_tree().create_timer(3.0).timeout
				goal = Vector2.INF
				run = false
			"go": await _go(Vector2(float(q[0]), float(q[1])), q.size() > 2)
			"face":
				var m := main.world.me.global_position
				face_yaw = atan2(-(float(q[0]) - m.x), -(float(q[1]) - m.z))
				main.world.cam.yaw = face_yaw
			"drive":
				held = {"thr": float(q[0]), "st": float(q[1]), "hand": q.size() > 3, "horn": false}
				await get_tree().create_timer(float(q[2])).timeout
				held = {"thr": 0.0, "st": 0.0, "hand": false, "horn": false}
			"lane":
				lane = int(q[0])
				lane_v = float(q[2])
				await get_tree().create_timer(float(q[1])).timeout
				lane = -1
			"route":                                              # 开车沿点走：限速,x,z,x,z…  最快时速记在 marks.top
				marks.top = 0.0
				way.clear()
				for wi in range(1, q.size(), 2):
					way.append(Vector2(float(q[wi]), float(q[wi + 1])))
				lane_v = float(q[0])
				var wt := Limit.new(45.0)
				while not way.is_empty() and wt.left() and main.world:
					await get_tree().process_frame
				ok(way.is_empty(), "开完这段路", "停在 %s" % main.world.me.global_position)
				way.clear()
				held = {"thr": 0.0, "st": 0.0, "hand": true, "horn": false}
				await get_tree().create_timer(1.5).timeout
				held.hand = false
			"use": Net.act("use", [q[0], int(q[1]) if q.size() > 1 else 0])
			"car": Net.act("car", [int(a)])
			"exit": Net.act("car")
			"seat": Net.act("seat", [int(a)])
			"say": Net.act("chat", [a])
			"tp": Net.act("tp", [float(q[0]), float(q[1])] if q.size() < 3 else [float(q[0]), float(q[1]), float(q[2])])
			"spot": Net.act("use", ["spot", near_id(a)])                    # 就近的某类互动点
			"lift": Net.act("lift", [int(q[0]), int(q[1])])
			"throw": Net.act("throw", [float(a)])
			"hudkey":
				var ke := InputEventKey.new()
				ke.physical_keycode = OS.find_keycode_from_string(a)
				ke.keycode = ke.physical_keycode
				ke.pressed = true
				Input.parse_input_event(ke)
			"look":
				main.world.cam.yaw = -deg_to_rad(float(q[0]))
				main.world.cam.pitch = deg_to_rad(float(q[1]))
				main.world.cam.idle = -99.0
			"cam": main.world.cam.mode = int(a)
			"spam":
				spam = true
				await get_tree().create_timer(float(a)).timeout
				spam = false
			"soak": await _soak(float(a))
			"flow":                                               # 数车流：x,z,半径,秒,每分钟至少,至多
				await count_pass(float(q[0]), float(q[1]), float(q[2]), float(q[3]))
				ok(marks.flow >= float(q[4]) and marks.flow <= float(q[5]), "车流 " + str(q[6]), "每分钟 %.1f 辆" % marks.flow)
			"snap":
				await RenderingServer.frame_post_draw
				get_viewport().get_texture().get_image().save_png("%s%s.png" % [Settings.args.get("out", ""), a])
			_: out("未知命令 " + s)
	out("时间比 %.2f（游戏里走的秒数 ÷ 真实秒数，1 表示跑得动）" % (Engine.get_physics_frames() / 60.0 / maxf(0.1, Time.get_ticks_msec() / 1000.0)))
	out("DONE 通过 %d 失败 %d" % [passes, fails])
	Net.leave()
	await get_tree().process_frame
	await get_tree().process_frame
	get_tree().quit(1 if fails > 0 else 0)

func _who(c: Car) -> String:
	var o := c.hit_info.get_collider()
	var at := c.hit_info.get_position().snapped(Vector3.ONE * 0.1)
	if o is Car:
		return "车%d(%s 速 %.1f) 于 %s" % [o.id, o.global_position.snapped(Vector3.ONE * 0.1), o.speed(), at]
	return "静物 于 %s" % at

## 加速运行一段游戏时间，统计交通和行人的异常
func _soak(sec: float) -> void:
	var w := main.world
	Engine.max_fps = 0
	Engine.time_scale = 6.0
	Engine.physics_ticks_per_second = 360                       # 每步仍是 1/60 秒，只是跑得更密
	Engine.max_physics_steps_per_frame = 12
	var end := w.clock + sec
	var wall := Time.get_ticks_msec() + 55000
	var last := w.clock
	var n := 0
	var slow := 0
	var off := 0                       # 偏离自己打算走的位置：真的跑偏
	var pass_n := 0                    # 主动变道绕开挡路的车
	var dist_sum := 0.0
	var crash := {}
	var hits := [0]
	var jay := 0
	var idle := {}
	var was := {}
	while w.clock < end and Time.get_ticks_msec() < wall:
		await get_tree().physics_frame
		for d in w.traffic.drivers:
			if d.car.last_hit > 1.5 and w.clock - float(crash.get(d.car.id, -9.0)) > 1.0:
				crash[d.car.id] = w.clock
				hits[0] += 1
				if hits[0] < 14:
					out("撞击 %s %.1f 车%d 位置 %s 速度 %.1f 净距 %.1f 路线 %d" % [_who(d.car), d.car.last_hit, d.car.id, d.car.global_position.snapped(Vector3.ONE * 0.1), d.car.speed(), d.gap, w.traffic.lanes.find(d.lane)])
		if w.clock - last < 1.0:
			continue
		last += 1.0
		for d in w.traffic.drivers:
			n += 1
			var v := absf(d.car.speed())
			dist_sum += v
			if v < 0.5 and not d.red:
				slow += 1
				idle[d.car.id] = int(idle.get(d.car.id, 0)) + 1
				if idle[d.car.id] == 12:
					out("久停 车%d %s 净距 %.1f 等 %.1f 路线 %d" % [d.car.id, d.car.global_position.snapped(Vector3.ONE * 0.1), d.gap, d.wait, w.traffic.lanes.find(d.lane)])
			else:
				idle[d.car.id] = 0
			var p := Vector2(d.car.global_position.x, d.car.global_position.z)
			var on: Vector2 = d.lane.at(d.s)
			var tg: Vector2 = (d.lane.at(d.s + 1.0) - on).normalized()
			if d.off != 0.0:
				pass_n += 1
			# 变道途中在原车道和目标车道之间都算正常，出了这个范围再多 2 米就是跑偏
			var lat: float = (p - on).dot(Vector2(tg.y, -tg.x))
			var aim: float = d.off + d.berth
			if lat < minf(0.0, aim) - 2.0 or lat > maxf(0.0, aim) + 2.0 or absf((p - on).dot(tg)) > 3.0:
				off += 1
		for q in w.npcs.list:
			if q.moves and q.push_t <= 0.0 and q.crossing and q.leg < q.path.size() - 1:
				var k: int = w.npcs.edge_kind.get(w.npcs._ek(q.path[q.leg], q.path[q.leg + 1]), -1)
				if k >= 0 and MapData.signal_state(w.clock, k >> 1, k & 1) == 0:
					jay += 1
			var key := q.id
			if q.moves:
				if was.has(key) and (was[key][0] as Vector3).distance_to(q.pos) < 0.3:
					was[key][1] += 1
					if was[key][1] == 60:
						out("行人久停 %d %s 腿 %d/%d 动作 %d" % [q.id, q.pos.snapped(Vector3.ONE * 0.1), q.leg, q.path.size(), q.anim])
				else:
					was[key] = [q.pos, 0]
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 60
	out("浸泡 %d 秒：交通车平均 %.1f m/s，非红灯停车占 %.1f%%，跑偏 %.1f%%，绕行 %.1f%%，撞击 %d 次，换位置 %d 次，行人躲车 %d 次，绿灯车流中有行人 %d 人秒，物理步 %.2f ms" % [int(w.clock - end + sec), dist_sum / n, 100.0 * slow / n, 100.0 * off / n, 100.0 * pass_n / n, hits[0], w.traffic.moved, w.npcs.dodged, jay, w.dbg.sim_ms])
	ok(100.0 * slow / n < 12.0 and 100.0 * off / n < 2.0 and 100.0 * pass_n / n < 12.0 and hits[0] < 3, "交通长时间运行正常")

## 沿行人路网走过去，和真人一样逐步输入
func _go(to: Vector2, r: bool) -> void:
	var w := main.world
	if w == null or w.me == null:
		ok(false, "走路时世界不存在")
		return
	run = r
	var me := w.me
	var here := Vector2(me.global_position.x, me.global_position.z)
	var pts: Array[Vector2] = []
	if here.distance_to(to) > 24.0:
		var g := w.npcs.graph
		for id in g.get_id_path(g.get_closest_point(here), g.get_closest_point(to)):
			pts.append(w.npcs.nodes[id])
		while pts.size() > 1 and here.distance_to(pts[1]) < pts[0].distance_to(pts[1]):
			pts.pop_front()
	pts.append(to)
	for p in pts:
		goal = p
		var best := 1e9
		var stuck := 0.0
		while is_instance_valid(me) and main.world:
			var d := Vector2(me.global_position.x, me.global_position.z).distance_to(p)
			if d < (0.5 if p == to else 1.2):
				break
			if d < best - 0.15:
				best = d
				stuck = 0.0
			stuck += get_process_delta_time()
			jump = stuck > 1.2 and stuck < 1.4
			if stuck > 6.0:
				goal = Vector2.INF
				ok(false, "走到 %s" % p, "停在 %s" % me.global_position)
				return
			await get_tree().process_frame
	goal = Vector2.INF

func _input_for(f: InputFrame) -> void:
	var w := main.world
	if w == null or w.me == null:
		return
	var me := w.me
	if spam:
		var t := Time.get_ticks_msec() / 1000.0
		var b: int = [1, 2, 4, 8, 1, 0][int(t * 1.3 + tag.hash() % 7) % 6]
		f.set_move(Vector2(sin(t * 1.7 + tag.hash() % 5), cos(t * 0.9)), t * 0.6)
		f.btn = b
		return
	if me.car >= 0 and me.seat == 0:
		var c := w.cars[me.car]
		if not way.is_empty():
			var at := Vector2(c.global_position.x, c.global_position.z)
			if at.distance_to(way[0]) < 3.5:
				way.pop_front()
			if way.is_empty():
				return
			var fw2 := c.forward()
			var an := Vector2(fw2.x, fw2.z).angle_to(way[0] - at)
			var far := way[0].distance_to(at)
			var tv := lane_v * (0.35 if absf(an) > 0.5 else 1.0)
			if way.size() > 1 and far < 14.0 and absf((way[0] - at).angle_to(way[1] - way[0])) > 0.5:
				tv = minf(tv, 4.5)
			marks.top = maxf(float(marks.top), c.speed() * 3.6)
			f.set_move(Vector2(clampf(an * 2.6, -1, 1), clampf((tv - c.speed()) * 0.6, -1, 1)), 0.0)
			return
		if lane >= 0:
			var l := w.traffic.lanes[lane]
			var p := Vector2(c.global_position.x, c.global_position.z)
			var bi := 0
			var bd := 1e9
			for i in l.n:
				var d := l.pts[i].distance_squared_to(p)
				if d < bd:
					bd = d
					bi = i
			var v := c.speed()
			var g := l.at(bi + (5.0 + maxf(0, v) * 0.45) / Traffic.STEP)
			var fw := c.forward()
			var ang := Vector2(fw.x, fw.z).angle_to(g - p)
			var want := atan(2.0 * float(c.spec.base) * sin(ang) / maxf(2.0, g.distance_to(p)))
			var smax := lerpf(0.60, 0.115, pow(clampf(absf(v) / 25.0, 0, 1), 0.62))
			var vt := minf(lane_v, l.vmax[(bi + 2) % l.n] * 1.1)
			f.set_move(Vector2(clampf(want / smax, -1, 1), clampf((vt - v) * 0.6, -1, 1)), 0.0)
		else:
			f.set_move(Vector2(held.st, held.thr), 0.0)
			f.btn = InputFrame.JUMP if held.hand else 0
		return
	if me.ride >= 0:
		f.set_move(Vector2(held.st, held.thr), 0.0)
		f.btn = (InputFrame.JUMP if held.hand else 0) | (InputFrame.SPRINT if held.thr > 0.9 else 0)
		return
	if goal != Vector2.INF and me.car < 0:
		var d := goal - Vector2(me.global_position.x, me.global_position.z)
		face_yaw = atan2(-d.x, -d.y)
		if not Settings.args.has("freecam"):
			w.cam.yaw = lerp_angle(w.cam.yaw, face_yaw, 0.08)
		f.set_move(Vector2(0, clampf(d.length() * 1.5, 0.25, 1.0)), face_yaw)
		f.btn = (InputFrame.SPRINT if run and d.length() > 1.5 else 0) | (InputFrame.JUMP if jump else 0)
	elif me.car < 0:
		f.set_move(Vector2.ZERO, face_yaw)
		f.btn = InputFrame.JUMP if jump else 0
		if w.face_t > 0.0:
			w.face_t -= Car.TICK
			f.btn |= InputFrame.FACE
	if w.dance_on:
		f.btn |= InputFrame.DANCE

## 地面有没有洞：全图每 1.5 米往下打一条射线，打不到东西就是洞（通往地下的开口除外）。返回洞的个数
func holes() -> int:
	var sp := main.world.get_world_3d().direct_space_state
	var ponds := []
	for a: Array in JSON.parse_string(FileAccess.get_file_as_string(String(Settings.args.cases).get_base_dir().path_join("roads.json"))).ponds:
		ponds.append(PackedVector2Array(a.map(func(q: Array) -> Vector2: return Vector2(q[0], q[1]))))
	var bad := 0
	var n := 0
	for r: Array in [[-364, -332, 758, 266], [258, 200, 758, 688], [742, -232, 828, -22]]:
		var x := float(r[0])
		while x < r[2]:
			var z := float(r[1])
			while z < r[3]:
				var y := MapData.H(x, z)
				n += 1
				if MapData.is_safe(Vector3(x, 0, z)) and MapData.under_y(x, z) == INF and not MapData.in_pool(Vector3(x, -99, z)):      # 走得到的地方；湖面有石栏围着，不算
					var h := sp.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(x, y + 0.6, z), Vector3(x, y - 4.0, z), 1))
					if h.is_empty():                              # 正好打在两块网格的接缝上会漏，挪 7 厘米再打
						h = sp.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(x + 0.07, y + 0.6, z + 0.03), Vector3(x + 0.07, y - 4.0, z + 0.03), 1))
					if h.is_empty() and not ponds.any(func(a: PackedVector2Array) -> bool: return Geometry2D.is_point_in_polygon(Vector2(x, z), a)):
						bad += 1
						if bad <= 40:
							out("地面有洞 (%.1f, %.1f)" % [x, z])
				z += 1.5
			x += 1.5
	out("地面查了 %d 个点，洞 %d 个" % [n, bad])
	return bad

## 一辆车大小的盒子沿每条路走一遍，两个方向各靠右走，查引擎里真实的碰撞。路线由 tools/map/sweep.py 写在用例文件旁边。
## 看得见的围墙、大门、水马、石墩（stop 里列着）可以挡；别的都算毛病。返回挡住的处数
## 墙、树、停着的车：旁边绕得过去就不算挡路。停着的车从 0.30.1 起碰撞归 Knock 管，没有节点，单独认
func _fixed_thing(h: Dictionary) -> bool:
	return h.collider is Node or main.world.props.park_of.has(h.rid)

func drive_all() -> int:
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(String(Settings.args.cases).get_base_dir().path_join("roads.json")))
	var sp := main.world.get_world_3d().direct_space_state
	var bx := BoxShape3D.new()
	bx.size = Vector3(1.85, 0.95, 4.4)
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = bx
	q.collision_mask = 1 | Knock.LAYER
	var bad := 0
	var stops := {}
	var km := 0.0
	for r: Dictionary in j.roads:
		var last := Vector3.INF
		for way_ in [1, -1]:
			var n: int = r.p.size()
			for i0 in range(2, n - 2):
				var i: int = i0 if way_ == 1 else n - 1 - i0
				var a := Vector3(r.p[i - 2 * way_][0], r.p[i - 2 * way_][1], r.p[i - 2 * way_][2])
				var b := Vector3(r.p[i + 2 * way_][0], r.p[i + 2 * way_][1], r.p[i + 2 * way_][2])
				var f := (b - a).normalized()
				var side := f.cross(Vector3.UP).normalized()
				var off := float(r.w) / 4.0 if float(r.w) >= 5.5 else 0.0
				var c := Vector3(r.p[i][0], r.p[i][1], r.p[i][2])
				km += 0.001
				# 靠右走；右边停着车就往中间让，让到对面车道还过不去才算挡住。路上有能撞倒的摆件一律算
				var h: Array[Dictionary] = []
				var free := false
				for sh in ([0.0, -0.8, -1.6, -2.4, -3.2, -4.0, -4.8] if off > 0.0 else [0.0, 0.5, -0.5, 1.0, -1.0]):
					var o_: float = off + sh
					if o_ < -maxf(off, 1.05):
						break
					q.transform = Transform3D(Basis.looking_at(f, Vector3.UP), c + side * o_ + Vector3(0, 0.38 + 0.475, 0))
					var h1 := sp.intersect_shape(q, 1)
					if h1.is_empty():
						free = true
						break
					if h.is_empty() or not _fixed_thing(h1[0]):
						h = h1
				c += side * off
				if h.is_empty() or (free and _fixed_thing(h[0])) or c.distance_to(last) < 6.0:
					continue
				# 天使路西侧路边停的一排单车是照学校全景 east_0086 摆的，绕得过去就不算；红专路东头正对着这排车
				if (free and r.k == "tsl" or r.k == "hzl" and c.x > 622.0) and String(main.world.props.names[main.world.props.kind[main.world.props.stand.find(h[0].rid)]]) in ["bike", "scooter"]:
					continue
				last = c
				var see := ""
				for s: Array in j.stop:
					if Vector2(c.x - float(s[0]), c.z - float(s[1])).length() < 7.0:
						see = "%s %s" % [s[2], s[3]]
				if see != "":
					stops[see + str(roundi(c.x)) + "," + str(roundi(c.z))] = 1
				else:
					bad += 1
					out("路上被挡 %s %s 方向%d (%.1f, %.1f, %.1f) %s" % [r.k, r.name, way_, c.x, c.y, c.z, h[0].collider.get_parent().name if h[0].collider is Node else "摆件 " + String(main.world.props.names[main.world.props.kind[main.world.props.stand.find(h[0].rid)]])])
	out("两个方向一共过了 %.1f 千米，%d 段路；看得见的边界 %d 处，别的 %d 处" % [km, j.roads.size(), stops.size(), bad])
	return bad

## 从 a 到 b 打一条射线，说出碰到了什么，查“看不见的墙”用
func probe(a: Vector3, b: Vector3) -> String:
	var h := main.world.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, b))
	return "没碰到" if h.is_empty() else "%s %s 层%d 于 %s 法线 %s" % [h.collider, h.collider.get_parent().name, h.collider.collision_layer, h.position, h.normal]

## 每一类能撞的东西，用低、中、高三档速度各撞一次，记下撞前撞后的速度。
## 小物件（花丛、杆子、护栏、杂物）撞完车还得在走；大树、灯架、墙可以拦住，但要弹开一点，不能钉死
const RAM_SP := [2.8, 8.5, 16.5]                      ## 约 10、30、60 公里/小时
func ram_table(kinds: Array) -> void:
	var w := main.world
	var bad := ""
	for k: String in kinds:
		var line := "%-9s" % k
		var none := 0
		for q in 3:
			var sp: float = RAM_SP[q]
			var at := _ram_spot(k, q)
			if at.is_empty():
				line += "  没有开得过去的空地"
				none += 1
				continue
			var c := w.cars[1]
			c.damage = 0.0
			c.place(at[0], at[1])
			out("撞点 %s %d %.2f %.2f %.2f %.4f %.2f" % [k, q, at[0].x, at[0].y, at[0].z, at[1], at[2]])
			c.vel = c.forward() * sp
			held = {"thr": 0.3 if q == 0 else 0.12, "st": 0.0, "hand": false, "horn": false}
			var downs: int = w.props.downs + w.plants.crushed
			var t := 0.0
			var from := c.global_position
			var need: float = at[2]
			var pre := sp                                        # 碰到之前、之后的车速
			var low := 99.0
			var hit := false
			while t < (need + 3.0) / sp + 1.4 and from.distance_to(c.global_position) < need + 2.5:
				await get_tree().physics_frame
				t += Car.TICK
				var v := c.vel.dot(c.forward())
				if not hit and (w.props.downs + w.plants.crushed > downs or c.last_hit > 0.8 or v < pre - 0.3):
					hit = true
				if hit:
					low = minf(low, v)
				else:
					pre = v
			var passed := from.distance_to(c.global_position) >= need + 2.4
			var fell: bool = w.props.downs + w.plants.crushed > downs
			line += "  %2d→%2d%s" % [roundi(pre * 3.6), roundi(low * 3.6) if hit else -99, "" if passed else (" 弹回" if low < -0.2 else " 拦住")]
			if not k in ["树", "灯架", "墙"]:
				if not passed or not fell or low < pre * 0.5:
					bad += "%s 第%d档 %.1f→%.1f %s%s; " % [k, q + 1, pre, low, "" if fell else "没碰到 ", _who(c) if c.last_hit > 0.8 else ""]
			elif not hit or q > 0 and low > -0.2 and not passed:
				bad += "%s 第%d档钉死 %.2f %s; " % [k, q + 1, low, _who(c)]
		if none == 3 and not k in ["carton", "plantpot", "ybar"]:    # 前两样只摆在店里和墙根；ybar 全在人行道的树和单车之间（0.25.0 起一处直着开过去的空位都没有）
			bad += k + " 找不到空地; "
		out("撞击表(公里/小时) " + line)
	held = {"thr": 0.0, "st": 0.0, "hand": true, "horn": false}
	marks.ramt = bad

## 小树：低、中、高三档各撞一次。want 里每档写该不该断；没断的要晃一下、把车挡住，断了的车要冲得过去、掉一截速度
func tree_table(k: String, sps: Array, want: Array, car := 1) -> void:
	var w := main.world
	var bad := ""
	var line := ""
	for q in sps.size():
		var sp: float = sps[q]
		var at := _ram_spot(k, q)
		if at.is_empty():
			bad += "第%d档找不到空地; " % (q + 1)
			continue
		var c := w.cars[car]
		c.damage = 0.0
		c.place(at[0], at[1])
		c.vel = c.forward() * sp
		held = {"thr": 0.1, "st": 0.0, "hand": false, "horn": false}
		var downs: int = w.trees.breaks
		var shook: int = w.trees.shakes
		var from := c.global_position
		var need: float = at[2]
		var pre := sp
		var low := 99.0
		var t := 0.0
		while t < (need + 3.0) / sp + 1.2 and from.distance_to(c.global_position) < need + 2.5:
			await get_tree().physics_frame
			t += Car.TICK
			var v := c.vel.dot(c.forward())
			if w.trees.breaks > downs or w.trees.shakes > shook:
				low = minf(low, v)
			else:
				pre = v
		var fell := w.trees.breaks > downs
		var past := from.distance_to(c.global_position) >= need + 2.4
		line += "  %d→%d%s 损伤%.3f" % [roundi(pre * 3.6), roundi(low * 3.6), " 断" if fell else " 晃" if w.trees.shakes > shook else " 没反应", c.damage]
		if fell != want[q] or fell and (not past or low < pre * 0.4 or low > pre - 0.3 or c.damage <= 0.0) or not fell and (past or w.trees.shakes == shook):
			bad += "第%d档 断=%s 过去=%s %.1f→%.1f; " % [q + 1, fell, past, pre, low]
	out("撞树表(公里/小时) %s%s" % [k, line])
	held = {"thr": 0.0, "st": 0.0, "hand": true, "horn": false}
	marks["tree_" + k] = bad

func _ram_spot(k: String, skip: int) -> Array:
	for g: Vector3 in [Vector3(14, 5, 2.3), Vector3(9.5, 4.5, 2.1), Vector3(8.0, 3.0, 2.0), Vector3(7.0, 2.4, 1.95), Vector3(6.4, 1.6, 1.9)]:
		var r := _ram_try(k, skip, g)
		if not r.is_empty():
			return r
	return []

## 找一件前面 g.x 米、后面 g.y 米都空的，道宽 g.z。返回 [车的位置, 朝向, 车头到它的距离]
func _ram_try(k: String, skip: int, g: Vector3) -> Array:
	var w := main.world
	var sp := w.get_world_3d().direct_space_state
	var at: Array[Vector3] = []
	var own: Array[RID] = []
	if k in ["hedge", "bush"]:
		for i in w.plants.pos.size():
			if w.plants.ref[i][0] == k and w.plants.ext[i].y > 0.3:
				at.append(w.plants.pos[i])
	elif k in ["树", "大树"]:
		for t: Array in MapData.idx.inst.get("t_camphor0", []) + MapData.idx.inst.get("t_plane0", []):
			var b := MapData.part([t[4], t[5]]).to_float32_array()
			for j in int(t[0]):
				var q := Vector3(b[j * 16 + 3] + t[1], b[j * 16 + 7] + t[2], b[j * 16 + 11] + t[3])
				if not w.props.tree_of.has(w.trees.near(q, 0.1)):              # 小的撞得断，另有一项测
					at.append(q)
	elif k == "灯架":
		for s: Dictionary in MapData.logic.signals:
			at.append(Vector3(s.p[0], s.y, s.p[1]))
	else:
		for i in w.props.kind.size():
			if w.props.name_of(i) == k and w.props.st[i] == Knock.HOME:
				if k == "treelet" and absf(w.props.home(i).basis.y.length() - 1.0) > 0.1:      # 断不断跟个头有关，按原尺寸的测
					continue
				if k == "sapling" and w.props.home(i).basis.y.length() < 0.7:                   # 半大的小树 30 公里/小时本来就撞得断，挑接近长成的测
					continue
				at.append(w.props.pos[i])
	var half: float = w.cars[1].spec.len * 0.5
	for n in at.size():
		var p := at[(n * 7 + skip * 31) % at.size()]
		if not MapData.in_bounds(p) or absf(p.y - MapData.H(p.x, p.z)) > 0.6:
			continue
		var ids: Array = w.props.around(p, 4.5)
		var ex: Array[RID] = [w.cars[1].get_rid(), w.me.get_rid()]
		for i: int in ids:
			if w.props.name_of(i) == k or (k in ["blue", "rail"] and w.props.pos[i].distance_to(p) < 4.5):
				ex.append(w.props.stand[i])
		for a in 16:
			var d := Vector3(sin(a * TAU / 16.0), 0, cos(a * TAU / 16.0))
			var far := p + d * g.x
			if absf(MapData.H(far.x, far.z) - MapData.H(p.x, p.z)) > 0.45 or absf(MapData.H(p.x - d.x * g.y, p.z - d.z * g.y) - MapData.H(p.x, p.z)) > 0.3 or w.cars.any(func(c: Car) -> bool: return c.id != 1 and c.global_position.distance_to(p) < 22.0):
				continue
			var bx := BoxShape3D.new()
			var tail := g.y if not k in ["树", "大树", "灯架"] else -1.0
			bx.size = Vector3(g.z, 1.1, g.x + tail)
			var sh := PhysicsShapeQueryParameters3D.new()
			sh.shape = bx
			sh.transform = Transform3D(Basis(Vector3.UP, atan2(d.x, d.z)), p + d * (g.x - tail) * 0.5 + Vector3(0, 0.95, 0))
			sh.collision_mask = 1 | 4 | Knock.LAYER
			sh.exclude = ex
			if sp.intersect_shape(sh, 1).is_empty() and (k in ["hedge", "bush"] or w.plants.under(p + d * 5.0, Vector2(d.x, d.z), g.x - 5.0, 1.1).is_empty()):
				var run := g.x - (3.0 if skip or g.x < 14.0 else 7.0)
				var s := p + d * run
				if ids.any(func(i: int) -> bool: return w.props.name_of(i) == k and w.props.pos[i].distance_to(s) < half + 0.9):
					continue                                          # 成排停的车：别把车放在旁边那辆身上
				return [Vector3(s.x, maxf(MapData.H(s.x, s.z), p.y - 0.1) + 0.05, s.z), atan2(d.x, d.z), run - half]
	return []

## 站在原地数一段时间里有几辆交通车从身边 r 米内经过，返回每分钟几辆
func count_pass(x: float, z: float, r: float, sec: float) -> void:
	var w := main.world
	var seen := {}
	var end := w.clock + sec
	Engine.time_scale = 6.0
	Engine.physics_ticks_per_second = 360
	Engine.max_physics_steps_per_frame = 12
	while w.clock < end:
		await get_tree().physics_frame
		for d in w.traffic.drivers:
			if Vector2(d.car.global_position.x - x, d.car.global_position.z - z).length() < r:
				if w.clock - float(seen.get(d.car.id, [-99.0, 0])[0]) > 8.0:
					seen[d.car.id] = [w.clock, int(seen.get(d.car.id, [0.0, 0])[1]) + 1]
				else:
					seen[d.car.id][0] = w.clock
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 60
	var n := 0
	for k: int in seen:
		n += seen[k][1]
	marks.flow = n * 60.0 / sec
	out("车流 (%d, %d) 每分钟 %.1f 辆" % [x, z, marks.flow])

## 人或骑车穿过一段绿篱：不能像撞墙一样停住，只是慢下来
func push_hedge(riding: bool) -> void:
	var w := main.world
	var at := _ram_spot("hedge", 1)
	marks.hedge = "找不到绿篱"
	if at.is_empty():
		return
	var f := Vector3(-sin(at[1]), 0, -cos(at[1]))
	var half: float = w.cars[1].spec.len * 0.5
	var p: Vector3 = at[0] + f * (at[2] + half - (5.0 if riding else 2.0))
	w.me.place(p + Vector3(0, 0.1, 0), at[1])
	await get_tree().create_timer(0.3).timeout
	var t := 0.0
	var low := 99.0
	var from := w.me.global_position
	var need := 9.0 if riding else 4.0
	if riding:
		held = {"thr": 1.0, "st": 0.0, "hand": false, "horn": false}
	else:
		_go(Vector2(p.x + f.x * 4.6, p.z + f.z * 4.6), false)
	while t < 7.0 and Vector2(w.me.global_position.x - from.x, w.me.global_position.z - from.z).length() < need:
		await get_tree().physics_frame
		t += 1.0 / 60.0
		if t > 0.8:
			low = minf(low, Vector2(w.me.velocity.x, w.me.velocity.z).length())
	held = {"thr": 0.0, "st": 0.0, "hand": true, "horn": false}
	out("穿绿篱 %s 用时 %.1f 秒 最慢 %.1f 米/秒" % ["骑车" if riding else "走路", t, low])
	marks.hedge = "" if t < 6.5 else "过不去，停在 %s" % w.me.global_position

## 把 0 号车横在一处路中间，人站在旁边看着，数后面的车最长停多久（等红灯不算）
func jam(x: float, z: float, yaw: float, sec: float) -> void:
	var w := main.world
	var best := Vector2(x + 30.0, z)                                # 站到离车道最远的人行道上，别自己挡路
	var far := 0.0
	for q: Vector2 in MapData.walk_nodes():
		var r := q.distance_to(Vector2(x, z))
		if r > 16.0 and r < 36.0:
			var near := 99.0
			for l: Traffic.Lane in w.traffic.lanes:
				for o in l.pts:
					near = minf(near, o.distance_to(q))
			if near > far:
				far = near
				best = q
	Net.act("tp", [best.x, best.y])
	await get_tree().create_timer(0.3).timeout
	park(0, x, z, yaw)
	Engine.time_scale = 4.0
	Engine.physics_ticks_per_second = 240
	Engine.max_physics_steps_per_frame = 12
	var end := w.clock + sec
	var still := {}
	var worst := 0.0
	var told := {}
	var seen := {}
	while w.clock < end:
		await get_tree().physics_frame
		for d: Traffic.Driver in w.traffic.drivers:
			var c := d.car
			var r := Vector2(c.global_position.x - x, c.global_position.z - z).length()
			if r < 12.0:
				seen[c.id] = true
			if r > 45.0 or absf(c.speed()) > 0.4 or d.red or (d.gap < 12.0 and _red_ahead(d)):
				still.erase(c.id)
				continue
			if not still.has(c.id):
				still[c.id] = w.clock
			var t: float = w.clock - float(still[c.id])
			worst = maxf(worst, t)
			if t > 12.0 and w.clock - float(told.get(c.id, -99.0)) > 12.0:
				told[c.id] = w.clock
				out("堵 车%d %s 线 %d 停 %.0f 秒 距 %.0f gap %.1f off %.1f lat %.1f off_t %.1f wait %.1f hold %s dead %s back %.1f hit %.1f" % [c.id, c.global_position.snappedf(0.1), w.traffic.lanes.find(d.lane), t, r, d.gap, d.off, d.lat, d.off_t, d.wait, d.hold, d.dead, d.back, c.last_hit])
				if t > 18.0:
					out("  试过的路 " + w.traffic.why(d))
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 60
	marks.jam = worst
	marks.jamn = seen.size()
	out("堵路 (%.0f, %.0f) %.0f 秒里最长停 %.1f 秒，经过 %d 辆" % [x, z, sec, worst, seen.size()])

## 前面隔着车排到红灯
func _red_ahead(d: Traffic.Driver) -> bool:
	for o: Traffic.Driver in main.world.traffic.drivers:
		if o != d and o.red and o.car.global_position.distance_to(d.car.global_position) < 40.0 and (o.car.global_position - d.car.global_position).dot(d.car.forward()) > 0.0:
			return true
	return false

# ---------- 0.30.1：撞得动的停着的车、不穿模的电动车 ----------
func _fast(k: float) -> void:
	Engine.time_scale = k
	Engine.physics_ticks_per_second = int(60 * k)
	Engine.max_physics_steps_per_frame = int(6 * k)

## 在 (x,z) 附近找一辆前头有空地的停着的车，把 car 号车摆到 gap 米外对着它。返回编号
func _park_spot(car: int, x: float, z: float, gap: float, used: Dictionary, under := false) -> int:
	var pr := main.world.props
	var sp := main.world.get_world_3d().direct_space_state
	var ids := []
	for i in pr.kind.size():
		if pr.name_of(i) == "parked" and pr.st[i] == Knock.HOME and not used.has(i) and (MapData.H(pr.pos[i].x, pr.pos[i].z) - pr.pos[i].y > 2.0) == under:
			ids.append(i)
	ids.sort_custom(func(a: int, b: int) -> bool: return Vector2(pr.pos[a].x - x, pr.pos[a].z - z).length_squared() < Vector2(pr.pos[b].x - x, pr.pos[b].z - z).length_squared())
	for i: int in ids.slice(0, 160):
		var b := pr.home(i).basis.orthonormalized()
		for d: Vector3 in [b.z, -b.z, b.x, -b.x]:
			d = Vector3(d.x, 0, d.z).normalized()
			var half := 2.25 if absf(d.dot(b.z)) > 0.7 else 0.9
			var L := gap + 5.2
			var sh := PhysicsShapeQueryParameters3D.new()
			var bx := BoxShape3D.new()
			bx.size = Vector3(2.3, 0.9, L)
			sh.shape = bx
			sh.transform = Transform3D(Basis(Vector3.UP, atan2(d.x, d.z)), pr.pos[i] + d * (half + 0.1 + L * 0.5) + Vector3(0, 1.0, 0))
			sh.collision_mask = 1 | 4 | Knock.LAYER
			sh.exclude = [main.world.cars[car].get_rid(), pr.stand[i], main.world.me.get_rid()]
			if not sp.intersect_shape(sh, 1).is_empty():
				continue
			var at := pr.pos[i] + d * (half + gap + 2.4)
			at.y = MapData.H(at.x, at.z) if not under else pr.pos[i].y
			if absf(at.y - pr.pos[i].y) > 0.6:
				continue
			main.world.cars[car].place(at + Vector3(0, 0.06, 0), atan2(d.x, d.z))
			return i
	return -1

func _px(i: int) -> Transform3D:
	var l: Dictionary = main.world.props.live.get(i, {})
	return l.body.global_transform if not l.is_empty() and l.body else main.world.props.where(i)

## 各处的停车场，三档速度各撞一次；最后人走开，看是不是都回到原位
func park_ram(car: int, spots: Array) -> void:
	var w := main.world
	var bad := ""
	var used := {}
	_fast(3.0)
	for q: Array in spots:
		for v: float in [1.5, 7.0, 15.0]:
			var i := _park_spot(car, q[1], q[2], 2.0, used, q.size() > 3)
			if i < 0:
				bad += "%s 找不到能撞的车; " % q[0]
				break
			used[i] = true
			var c := w.cars[car]
			var h := w.props.home(i)
			for t in 20:
				await get_tree().physics_frame
			var f := c.forward()
			c.vel = f * v
			held = {"thr": 0.35 if v < 3.0 else 0.0, "st": 0.0, "hand": false, "horn": false}
			var before := 0.0
			var after := -1.0
			for t in 150:
				before = c.speed() if w.props.st[i] == Knock.HOME else before
				await get_tree().physics_frame
				if w.props.st[i] != Knock.HOME and after < 0.0:
					await get_tree().physics_frame
					after = c.speed()
			held = {"thr": 0.0, "st": 0.0, "hand": true, "horn": false}
			for t in 200:
				await get_tree().physics_frame
			var x := _px(i)
			var far := dist(x.origin, h.origin)
			var g := MapData.H(x.origin.x, x.origin.z) if q.size() <= 3 else h.origin.y
			var turned := rad_to_deg(absf(angle_difference(x.basis.get_euler().y, h.basis.orthonormalized().get_euler().y)))
			out("撞车 %s #%d %.1f 米/秒：碰前 %.1f 碰后 %.1f 挪了 %.2f 米 转 %.0f 度 直立 %.2f 离地 %.2f 连带 %d" % [q[0], i, v, before, after, far, turned, x.basis.y.normalized().y, x.origin.y - g, w.props.parks.size()])
			if w.props.st[i] != Knock.DOWN or far < [0.08, 0.4, 0.4 if q.size() > 3 else 1.2][[1.5, 7.0, 15.0].find(v)] or far > 14.0 or x.basis.y.normalized().y < 0.9 or absf(x.origin.y - g) > 0.6 or after > before * 0.8:
				bad += "%s %.0f; " % [q[0], v]
	held = {"thr": 0.0, "st": 0.0, "hand": false, "horn": false}
	_fast(1.0)
	marks.parks = used.size()
	marks.park = bad

## 骑车的人钻进别的东西里多深（负得越多越深）；没碰到返回 [1, ""]
func rider_deep(n: Npcs.Npc) -> Array:
	var ns := main.world.npcs
	var f := Vector2(-sin(n.yaw), -cos(n.yaw))
	var p := Vector2(n.pos.x, n.pos.z)
	var best := [1.0, ""]
	for o: Array in ns._ride_near(n, 5.0):
		if float(o[3]) == 1.4:                                       # 倒在地上的人和车，占的地方是往大了估的
			continue
		for k: float in [0.7, 0.0, -0.6]:
			var e := Npcs._edge(o, p + f * k)
			if e < float(best[0]):
				best = [e, "半长 %.1f 半宽 %.1f 速 %.1f" % [o[2], o[3], (o[4] as Vector2).length()]]
	return best

## 骑车的人正前方 14 米放一样东西。what：car 空车 / me 我自己 / parked 撞歪的停着的车 / wall 立着的物件
func rider_test(what: String, idx: int, sec: float) -> void:
	var w := main.world
	var n: Npcs.Npc = w.npcs.list.filter(func(q: Npcs.Npc) -> bool: return q.lane != null)[idx]
	var s := -1.0                                                    # 挑一段直的、前后没有红绿灯的
	for t in n.lane.n:
		var a := float((t + idx * 97) % n.lane.n)
		var u := (n.lane.at(a + 1.0) - n.lane.at(a)).normalized()
		var ok := u.dot((n.lane.at(a + 20.0) - n.lane.at(a + 18.0)).normalized()) > 0.995 and MapData.inside(n.lane.at(a), -40.0)
		for st: Array in n.lane.stops:
			ok = ok and fposmod(float(st[0]) - a, n.lane.n) > 26.0
		if ok:
			s = a
			break
	var u := (n.lane.at(s + 8.0) - n.lane.at(s + 7.0)).normalized()
	var at := n.lane.at(s + 8.0)
	var side := Vector2(u.y, -u.x)
	var me := at - side * 5.0 if what != "me" else at
	w.me.place(MapData.at(me.x, me.y) + Vector3(0, 0.05, 0), atan2(-u.x, -u.y))
	if what == "car":
		w.cars[1].place(MapData.at(at.x, at.y) + Vector3(0, 0.05, 0), atan2(-u.x, -u.y))
	elif what == "parked":
		var i: int = range(w.props.kind.size()).filter(func(q: int) -> bool: return w.props.name_of(q) == "parked")[idx]
		Net.event("kn", [i, Transform3D(Basis(Vector3.UP, atan2(-u.x, -u.y) + 0.6), MapData.at(at.x, at.y) + Vector3(0, 0.05, 0)), Vector3.ZERO, Vector3.ZERO, 0.0])
	for q in w.npcs.list:
		if q != n and q.pos.distance_to(MapData.at(at.x, at.y)) < 45.0 and q.lane:
			q.s = fposmod(q.s + 80.0, q.lane.n)
	n.s = s
	n.lat = 0.0
	n.lat_t = 0.0
	n.off = Vector3.ZERO
	n.wait = 0.0
	n.push_t = 0.0
	n.near = true
	n.speed_now = 6.0
	n.gap = 99.0
	n.by_t = -99
	w.npcs._on_lane(n)
	var worst := [1.0, ""]
	var slow := 99.0
	var end := w.clock + sec
	var start := MapData.at(n.lane.at(s).x, n.lane.at(s).y)
	var hp: float = w.me.hp
	while w.clock < end:
		await get_tree().physics_frame
		var d := rider_deep(n)
		if float(d[0]) < float(worst[0]) and w.clock > end - sec + 1.5:      # 刚摆上去那一下可能正好有车在那儿
			worst = d
		slow = minf(slow, n.speed_now)
	var gone := fposmod(n.s - s, n.lane.n) * Traffic.STEP
	out("电动车 前面放%s：最深 %.2f %s 最慢 %.1f 骑出 %.0f 米 横移 %.1f 摔 %s 掉血 %.0f" % [what, worst[0], worst[1], slow, gone, n.lat, n.how, hp - w.me.hp])
	marks["ride_" + what] = [worst[0], gone]
	w.cars[1].place(MapData.at(-1050, 300) + Vector3(0, 0.05, 0), 0.0)
	for i: int in w.props.live.keys():
		Net.event("kh", [i])
	n.how = ""

## 站在路边看一阵子车流：附近骑车的人每一步都查有没有钻进别的东西
func rider_watch(sec: float, k: float) -> void:
	var w := main.world
	_fast(k)
	var end := w.clock + sec
	var bad := {}
	var deep := 0.0
	var seen := {}
	var longest := 0.0
	var tips := 0
	var prev := {}
	var fell := {}                      # 编号 -> 最近一次摔着是什么时候
	var heap := {}                      # 摔车后五秒内叠着的，单独记
	var was := {}
	while w.clock < end:
		await get_tree().physics_frame
		for n in w.npcs.list:
			if n.lane == null or not n.near:
				continue
			seen[n.id] = true
			if n.wait > 0.0 and not was.get(n.id, false):
				tips += 1
				var by := ""
				for c in w.cars:
					if c.global_position.distance_to(n.pos) < 8.0:
						var r := n.pos - c.global_position
						by += "车%d %s 电脑%s 速 %.1f 前 %.1f 侧 %.1f; " % [c.id, c.kind, c.ai, c.speed(), r.dot(c.forward()), r.cross(c.forward()).y]
				out("摔 骑车%d %s %s 横 %.1f 偏 %.1f 旁边 %s" % [n.id, n.pos.snappedf(0.1), n.how, n.lat, n.off.length(), by])
			was[n.id] = n.wait > 0.0
			longest = maxf(longest, n.stuck)
			if n.push_t > 0.0 or n.wait > 0.0:
				fell[n.id] = w.clock
			if n.push_t > 0.0 or n.wait > 0.0:
				continue
			var d := rider_deep(n)
			if float(d[0]) < -0.12:
				var crash := false
				for q in w.npcs.list:
					if w.clock - float(fell.get(q.id, -99.0)) < 5.0 and q.pos.distance_to(n.pos) < 2.5:
						crash = true
				if crash:
					heap[n.id] = minf(heap.get(n.id, 0.0), d[0])
					continue
				deep = minf(deep, d[0])
				if not bad.has(n.id) or w.clock - float(bad[n.id]) > 5.0:
					bad[n.id] = w.clock
					out("钻进去 骑车%d %s 深 %.2f %s 速 %.1f 横 %.1f" % [n.id, n.pos.snappedf(0.1), d[0], d[1], n.speed_now, n.lat])
					# 旁边的人是谁、这一步各自挪了多少，好分清是谁碰的谁
					out("  骑车的这一步挪 %.3f" % n.pos.distance_to(prev.get(n.id, n.pos)))
					for q in w.npcs.list:
						if q != n and q.pos.distance_to(n.pos) < 1.8:
							out("  旁边 路人%d %s 骑车%s 动作%d 这一步挪 %.3f 推 %.2f 偏 %.2f" % [q.id, q.pos.snappedf(0.01), q.lane != null, q.anim, q.pos.distance_to(prev.get(q.id, q.pos)), q.push.length(), q.off.length()])
					for q: Player in w.players.values():
						if q.global_position.distance_to(n.pos) < 1.8:
							out("  旁边 玩家%d 速 %.2f" % [q.pid, q.vel.length()])
		for n in w.npcs.list:
			prev[n.id] = n.pos
	_fast(1.0)
	out("看车流 %.0f 秒：见到 %d 个骑车的，钻进去 %d 个 最深 %.2f，停最久 %.0f 秒，被撞倒 %d 次，最后一道拦 %d 次；摔车后没分开的 %s" % [sec, seen.size(), bad.size(), deep, longest, tips, w.npcs.held_back, heap])
	marks.watch = [seen.size(), bad.size(), longest, tips]

## 撞停着的车，侧面拍三张：撞之前、滑着、停下；再拍一张骑车的人绕开它
func park_film(car: int, x: float, z: float) -> void:
	var w := main.world
	var i := _park_spot(car, x, z, 2.0, {})
	var h := w.props.home(i)
	var c := Camera3D.new()
	w.add_child(c)
	c.fov = 60
	c.current = true
	var f := w.cars[car].forward()
	c.global_position = h.origin - f * 6.0 + Vector3(-f.z, 0, f.x) * 6.5 + Vector3(0, 3.6, 0)
	c.look_at(h.origin + f * 1.0 + Vector3(0, 0.5, 0))
	for k in 3:
		await get_tree().create_timer([0.5, 0.55, 2.5][k]).timeout
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s_%d.png" % [Settings.args.get("out", ""), k])
		if k == 0:
			w.cars[car].vel = f * 13.0
	w.cam.make_current()
	c.queue_free()
	marks.film = 1
