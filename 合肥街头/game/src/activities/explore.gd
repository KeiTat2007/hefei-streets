class_name Explore
extends Node3D
## 自由探索：没有主线任务。认地方、坐下躺下、吃饭喝水、坐电梯、投篮、取快递、洗衣服。
## 能不能做、做成什么样由房主裁决；坐下、起身这类状态跟着本人的预测走。

enum { NONE, SIT, LIE, EAT, DRINK, WASH, RUN, SHOOT, PLAY }
const NAMES := ["", "坐着", "躺着", "吃饭", "喝东西", "洗衣服", "跑步机", "投篮", "打球"]
const CELL := 4.0
## 走近时提示什么、多近算够得着
const VERB := {"sit": "坐下", "bed": "上床躺会儿", "vend": "买瓶饮料  ¥3", "food": "打一份饭  ¥12", "food2": "二楼小炒  ¥16", "washer": "洗衣服，换一身  ¥3", "gym": "上跑步机", "pingpong": "打乒乓球", "ball": "拿球投篮", "volley": "发球", "express": "取快递", "board": "看公告栏", "lift": "乘电梯"}
const REACH := {"sit": 1.15, "bed": 1.7, "lift": 1.9, "ball": 2.4, "volley": 1.8, "pingpong": 2.4, "food": 2.2, "food2": 2.4, "express": 2.2, "board": 2.6}
const DRINKS := ["冰红茶", "酸梅汤", "柠檬茶", "矿泉水", "可乐"]
const DISHES := ["红烧肉盖饭", "番茄炒蛋", "鸡腿饭", "青椒肉丝", "臭鳜鱼", "板面"]
const DISHES2 := ["小炒黄牛肉", "麻辣香锅", "毛豆腐", "牛肉面", "水果捞"]
const PARCELS := ["一双新跑鞋", "三本专业书", "妈妈寄来的腊肉", "一盆多肉", "一把雨伞", "机械键盘", "两盒方便面", "一件校名文化衫"]
const NOTES := ["下穿通道从学习园地下面走，出去就是东校区的郭沫若路，走路开车都行。", "2 号楼、4 号楼的电梯能直接到地下车库，车库里停着能开的车。", "桃李苑在二楼，一楼是夜餐部。院子里的大台阶直接上二楼，屋里东头也有楼梯。", "宿舍楼顶能坐电梯上去，傍晚看得到整个校区。", "综合馆、训练馆和门口三片篮球场都有篮筐，按 E 拿球，再按一次出手。", "1 号楼架空层西头是青年之家，5 号楼南侧是悦动空间，都从南边进。", "综合馆的看台能上去，楼梯在场地四个角上。", "地图按 M 打开，鼠标点一下就能标一个目的地。", "6 号楼架空层东头是快递服务中心。", "游泳馆从北门进，浅水区那头有台阶。"]

static var places := [
	["square", "体育中心广场", -32.0, 62.0, 20.0], ["tunnel", "下穿通道", 270.0, 48.0, 16.0], ["lc", "中校区学习园地", 258.8, 41.6, 13.0], ["tower", "老水塔", 186.0, 30.0, 12.0],
	["garage", "学生公寓地下车库", 20.0, -44.0, 40.0], ["canteen", "夜餐部", -228.0, 79.5, 15.0], ["canteen2", "桃李苑", -228.0, 79.5, 19.0], ["arena", "综合体育馆", 15.0, 131.0, 34.0],
	["drum", "训练馆", -65.5, 133.0, 19.0], ["pool", "游泳馆", 23.0, 65.0, 30.0], ["dorm2", "中区2号楼架空层", 9.0, -3.3, 28.0], ["youth", "青年之家", 84.6, 0.5, 13.0], ["yuedong", "悦动空间", 98.0, -56.0, 12.0], ["express", "快递服务中心", 110.0, -103.0, 14.0],
	["roof", "宿舍天台", 0.0, 0.0, 0.0], ["maker", "创新实践基地", -57.0, -25.0, 10.0], ["chem", "理化科学实验中心", -185.0, -19.0, 26.0], ["med", "医学楼", -131.0, -63.0, 26.0],
	["art", "艺术教学中心", -246.0, 51.7, 9.0], ["office", "本科生院", 115.0, 70.0, 22.0], ["north", "北门", 57.0, -250.0, 14.0], ["west", "西门", -295.0, 38.3, 13.0],
	["cy", "槽郢路小吃街", -60.0, 192.0, 16.0], ["wu", "老吴修车行", 178.0, 208.0, 12.0], ["east", "东校区口", 455.0, 58.0, 20.0],
	["e_gate", "东区中门", 350.0, 107.0, 14.0], ["e_guo", "郭沫若广场", 546.0, 78.0, 22.0], ["e_t1", "第一教学楼", 546.0, 28.0, 26.0], ["e_lake", "眼镜湖", 546.0, -84.0, 24.0], ["e_old", "老北门", 529.0, -176.0, 16.0],
	["e_ngate", "东区北门", 636.0, -264.0, 14.0], ["e_lib", "东区图书馆", 566.0, 252.0, 14.0], ["e_field", "东区操场", 338.0, 290.0, 50.0], ["e_niu", "孺子牛", 530.0, 352.0, 14.0], ["e_adm", "行政楼", 619.0, 284.0, 18.0],
	["e_t2", "第二教学楼", 662.9, 114.9, 12.0], ["e_t5", "第五教学楼", 745.9, -206.7, 16.0], ["e_st", "东区学生食堂", 690.5, 229.5, 11.0], ["e_xz", "星座餐厅", 668.6, 217.0, 9.0], ["e_hd", "东区学生活动中心", 692.2, 298.4, 12.0], ["e_lh", "理化大楼", 593.5, 632.0, 14.0],
	["w_e", "西区东门", -339.0, 34.0, 14.0], ["w_n", "西区北门", -627.0, -224.0, 16.0], ["w_s", "西区南门", -735.0, 440.0, 14.0], ["w_lib", "西区图书馆", -604.0, 4.0, 18.0], ["w_t3", "第三教学楼", -742.0, 104.0, 14.0],
	["w_yan", "严济慈广场", -757.0, 140.0, 13.0], ["w_act", "西区学生活动中心", -908.0, -31.0, 16.0], ["w_ice", "冰场", -558.0, -200.0, 10.0], ["w_lake", "也西湖", -742.0, -4.0, 24.0], ["w_st", "西区学生食堂", -878.0, -158.0, 14.0],
	["w_field", "西区操场", -1033.0, -24.0, 46.0], ["w_he", "核院大门", -725.0, 380.0, 13.0], ["w_ring", "国家同步辐射实验室", -970.0, 418.0, 24.0],
]

var w: World
var pts: Array = []                    ## {k, p, yaw, id, at 点位要紧的高度}
var grid := {}
var beam: MeshInstance3D
var mark := Vector3.INF                ## 自己在地图上标的目的地，只有自己看得见
var balls: Array = []                  ## 飞着的球 [节点, 时间, 起点, 篮筐, 进没进]
var t := 0.0

func setup(world: World) -> void:
	w = world
	for s: Array in MapData.logic.spots:
		if not s[0] in ["swim", "bed", "gym"]:
			_add(s[0], Vector3(s[1], s[2], s[3]), s[4])
	_add("food", MapData.COUNTER, PI)
	_add("board", MapData.BOARD, 0.0)
	for i in MapData.logic.lifts.size():
		var l: Dictionary = MapData.logic.lifts[i]
		for q: Array in l.s:
			_add("lift", Vector3(q[2], q[1], q[3]), q[4])
			pts[-1].lift = i
	for s: Array in MapData.logic.sits:
		_add({"bed": "bed", "tread": "gym"}.get(s[0], "sit"), Vector3(s[1], s[2], s[3]), s[4])
		pts[-1].table = s[0] in ["wtable", "desk2", "office"]
	for s: Array in MapData.logic.seats:                         # 桃李苑一楼的餐桌，二楼的已经在 sits 里
		for q: Vector2 in [Vector2(-0.36, 0.68), Vector2(0.36, 0.68), Vector2(-0.36, -0.68), Vector2(0.36, -0.68)]:
			_add("sit", Vector3(s[0] + q.x, MapData.logic.canteen.y, s[1] + q.y), 0.0 if q.y > 0.0 else PI)
			pts[-1].table = true
	if DisplayServer.get_name() == "headless":
		return
	beam = MeshInstance3D.new()
	var c := CylinderMesh.new()
	c.top_radius = 0.9
	c.bottom_radius = 0.9
	c.height = 9.0
	c.cap_top = false
	c.cap_bottom = false
	c.radial_segments = 24
	beam.mesh = c
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/beam.gdshader")
	beam.material_override = m
	beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	beam.visible = false
	add_child(beam)

func _add(k: String, p: Vector3, yaw: float) -> void:
	var e := {"k": k, "p": p, "yaw": yaw, "id": pts.size(), "table": false, "lift": -1}
	pts.append(e)
	var c := Vector2i(floori(p.x / CELL), floori(p.z / CELL))
	if not grid.has(c):
		grid[c] = []
	grid[c].append(e.id)

## 手边最近的一处
func near(at: Vector3, slack := 0.0) -> Dictionary:
	var best := {}
	var bd := 1e9
	var c := Vector2i(floori(at.x / CELL), floori(at.z / CELL))
	for i in range(-1, 2):
		for j in range(-1, 2):
			for id: int in grid.get(c + Vector2i(i, j), []):
				var e: Dictionary = pts[id]
				var d := Vector2(at.x - e.p.x, at.z - e.p.z).length()
				var r: float = float(REACH.get(e.k, 1.7)) + slack
				if d < r and absf(at.y - e.p.y) < 1.3:
					d *= 1.0 if e.k != "sit" else 1.35                    # 椅子到处都是，让着别的
					if d < bd and not taken(id):
						bd = d
						best = e
	return best

func taken(id: int) -> bool:
	if not pts[id].k in ["sit", "bed", "gym"]:
		return false
	for p: Player in w.players.values():
		if p.act != NONE and p.act_id == id:
			return true
	if pts[id].k == "sit":
		for n in w.npcs.list:
			if (n.rest == Npcs.SIT or n.rest == Npcs.SIT_TALK) and n.pos.distance_squared_to(pts[id].p) < 0.2:
				return true
	return false

func can(p: Player, id: int, slack := 0.0) -> bool:
	if p.car >= 0 or id < 0 or id >= pts.size() or p.act != NONE:
		return false
	var e: Dictionary = pts[id]
	return Vector2(p.global_position.x - e.p.x, p.global_position.z - e.p.z).length() < float(REACH.get(e.k, 1.7)) + slack and absf(p.global_position.y - e.p.y) < 1.3 + slack * 0.3 and not taken(id)

func label(e: Dictionary) -> String:
	return String(VERB[e.k])

# ---------- 房主 ----------
func _pay(p: Player, cost: int, what: String) -> bool:
	if p.money < cost:
		Net.event("toast", ["%s要 %d 元，还差 %d 元。去认几个新地方，或者去投篮" % [what, cost, cost - p.money], 0], p.pid)
		return false
	w.add_money(p, -cost, what)
	return true

func _tell(p: Player, s: String, kind := 0) -> void:
	Net.event("toast", [s, kind], p.pid)

func use(p: Player, id: int) -> void:
	var e: Dictionary = pts[id]
	match String(e.k):
		"sit":
			if p.meal:
				p.meal = false
				p.begin(EAT, id, e.p, e.yaw, 7.0)
			else:
				p.begin(SIT, id, e.p, e.yaw)
		"bed":
			p.begin(LIE, id, e.p + Vector3(0, 1.80, 0), e.yaw)
		"vend":
			if _pay(p, 3, "饮料"):
				Net.event("sfx", ["vend", e.p])
				_tell(p, "掉下来一瓶" + DRINKS[randi() % DRINKS.size()])
				p.begin(DRINK, id, p.global_position, p.yaw, 5.0)
		"food", "food2":
			if p.meal:
				_tell(p, "手里已经有一份了，找个位子坐下吃")
			elif _pay(p, 12 if e.k == "food" else 16, "打饭"):
				p.meal = true
				var l: Array = DISHES if e.k == "food" else DISHES2
				Net.event("sfx", ["pickup", e.p])
				_tell(p, "打了一份%s，找个位子坐下吃" % l[randi() % l.size()])
		"washer":
			if _pay(p, 3, "洗衣服"):
				Net.event("sfx", ["washer", e.p])
				p.begin(WASH, id, p.global_position, p.yaw, 4.0)
		"gym":
			p.begin(RUN, id, e.p + Basis(Vector3.UP, e.yaw) * Vector3(0, 0.17, -0.1), e.yaw + PI)
		"pingpong":
			p.begin(PLAY, id, p.global_position, atan2(-(e.p.x - p.global_position.x), -(e.p.z - 1.5 - p.global_position.z)), 6.0)
		"ball":
			p.begin(SHOOT, id, e.p, e.yaw)
		"volley":                                                 # 站到底线外发一个球，落点在对面半场
			p.begin(PLAY, id, e.p, e.yaw, 1.8)
			var to: Vector3 = e.p + Vector3(-sin(e.yaw), 0, -cos(e.yaw)) * randf_range(12.5, 17.0)
			to.x += randf_range(-2.8, 2.8) - (e.p.x - _court_x(e.p.x))
			Net.event("volley", [p.slot, to])
		"express":
			if p.carrying:
				_tell(p, "手里已经有一件快递了，先拆开")
			elif w.clock - float(p.get_meta("parcel", -999.0)) < 90.0:
				_tell(p, "没有你的新快递，过一会儿再来")
			else:
				p.set_meta("parcel", w.clock)
				p.carrying = true
				Net.event("sfx", ["pickup", e.p])
				_tell(p, "取到一件快递，按 %s 拆开，也可以递给朋友" % Settings.key_name("interact"), 1)
		"board":
			var k := int(p.get_meta("note", randi() % NOTES.size()))
			p.set_meta("note", (k + 1) % NOTES.size())
			_tell(p, NOTES[k], 1)

func open_parcel(p: Player) -> void:
	if not p.carrying:
		return
	p.carrying = false
	Net.event("sfx", ["parcel", p.global_position])
	Net.event("toast", ["%s拆开快递：%s" % [p.nick, PARCELS[randi() % PARCELS.size()]], 1])

func hand(p: Player, to: Player) -> void:
	if not p.carrying or to.carrying:
		return
	p.carrying = false
	to.carrying = true
	Net.event("sfx", ["pickup", to.global_position])
	Net.event("toast", ["%s 把快递递给了 %s" % [p.nick, to.nick], 1])

func lift(p: Player, i: int, stop: int) -> void:
	if p.car >= 0 or p.act != NONE or i < 0 or i >= MapData.logic.lifts.size():
		return
	var l: Dictionary = MapData.logic.lifts[i]
	if stop < 0 or stop >= l.s.size():
		return
	if absf(p.global_position.y - float(l.s[stop][1])) < 1.0:
		_tell(p, "已经在这一层了")
		return
	var ok := false
	for q: Array in l.s:
		ok = ok or absf(p.global_position.y - float(q[1])) < 1.5 and Vector2(p.global_position.x - q[2], p.global_position.z - q[3]).length() < 3.0
	if not ok:
		return
	var to: Array = l.s[stop]
	p.place(Vector3(to[2], float(to[1]) + 0.06, to[3]), float(to[4]) + PI)
	p.last_ok = p.global_position
	Net.event("lift", [i, stop], p.pid)
	Net.event("sfx", ["lift", p.global_position])

## 出手。power 0..1，越接近 0.72 越准
func throw(p: Player, power: float) -> void:
	if p.act != SHOOT or w.clock - float(p.get_meta("throw", -9.0)) < 0.8:
		return
	p.set_meta("throw", w.clock)
	var e: Dictionary = pts[p.act_id]
	var err := absf(clampf(power, 0.0, 1.0) - 0.72)
	var hit := err < 0.075 or (err < 0.15 and randf() < 0.45)
	var f := Vector3(-sin(e.yaw), 0, -cos(e.yaw))
	var rim: Vector3 = e.p + f * 4.70 + Vector3(0, 3.05, 0)
	var run := int(p.get_meta("streak", 0)) + 1 if hit else 0
	p.set_meta("streak", run)
	Net.event("ball", [p.slot, rim, hit, signf(power - 0.72) * err])
	if hit:
		var n := int(p.get_meta("goals", 0)) + 1
		p.set_meta("goals", n)
		var r := w.record(p.pid)
		r.goals = int(r.get("goals", 0)) + 1
		if n <= 15:
			w.add_money(p, 2, "投篮")
		if run >= 3:
			Net.event("toast", ["%s 连进 %d 个" % [p.nick, run], 1])

func tick(dt: float) -> void:
	for p: Player in w.players.values():
		if p.act == NONE or p.act_t <= 0.0:
			continue
		p.act_t -= dt
		if p.act_t > 0.0:
			continue
		match p.act:
			EAT:
				_tell(p, "吃饱了")
				p.act = SIT
			WASH:
				p.finish()
				var o := (p.outfit + 1) % Avatar.OUTFITS.size()
				Net.roster[p.pid].outfit = o
				Net.event("outfit", [p.slot, o])
				_tell(p, "洗好了，换上一身干净的")
			_:
				p.finish()
	if w.tick % 20 == 0:
		for p: Player in w.players.values():
			_look(p)

## 走到没去过的地方就记下来，给点零花钱
func _look(p: Player) -> void:
	var at := p.global_position
	var r := w.record(p.pid)
	if not r.has("found"):
		r.found = []
	for q: Array in places:
		if q[0] in r.found or not _inside(q, at):
			continue
		r.found.append(q[0])
		p.found = r.found.size()
		w.add_money(p, 10, "")
		Net.event("found", [q[1], p.found, places.size(), r.found.duplicate()], p.pid)
		return

static func _inside(q: Array, at: Vector3) -> bool:
	if q[0] == "roof":
		for l: Dictionary in MapData.logic.lifts:
			if absf(at.y - float(l.s[-1][1])) < 3.0 and Vector2(at.x - l.x, at.z - l.z).length() < 40.0:
				return true
		return false
	if Vector2(at.x - q[2], at.z - q[3]).length() > q[4]:
		return false
	match String(q[0]):
		"tunnel", "garage": return MapData.is_under(at)
		"lc": return at.y > MapData.H(at.x, at.z) + 2.0
		"canteen2": return at.y > float(MapData.logic.canteen.y) + 3.5
		"canteen": return MapData.in_canteen(at)
		"dorm2", "youth", "yuedong", "arena", "drum", "pool", "express", "maker", "chem", "med", "art", "office": return MapData.indoors(at)
	return not MapData.is_under(at)

# ---------- 画面 ----------
static func ball_mesh() -> MeshInstance3D:
	var s := SphereMesh.new()
	s.radius = 0.121
	s.height = 0.242
	s.radial_segments = 20
	s.rings = 10
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.72, 0.28, 0.07)
	m.roughness = 0.75
	s.material = m
	var i := MeshInstance3D.new()
	i.mesh = s
	return i

## 三片排球场里离得最近那片的中线
static func _court_x(x: float) -> float:
	return -93.6 + clampf(roundf((x + 93.6) / 12.0), 0.0, 2.0) * 12.0

## 排球：过网、落地、弹两下
func show_volley(slot: int, to: Vector3) -> void:
	var p: Player = w.players.get(w.by_slot(slot))
	if p == null or p.vis == null:
		return
	var b := ball_mesh()
	b.scale = Vector3.ONE * 0.87
	(b.mesh as SphereMesh).material.albedo_color = Color(0.88, 0.76, 0.30)
	b.visible = false
	add_child(b)
	var f := Vector3(-sin(p.vis_yaw), 0, -cos(p.vis_yaw))
	var from := p.eye() + Vector3(0, 0.55, 0) + f * 0.35
	to.y = MapData.H(to.x, to.z) + 0.105
	var fly := func(k: float, a: Vector3, c: Vector3, h: float) -> void: b.position = a.lerp(c, k) + Vector3(0, 4.0 * h * k * (1.0 - k), 0)
	var u := (to - from) * Vector3(1, 0, 1) / 14.0
	var tw := b.create_tween()
	tw.tween_interval(0.35)
	tw.tween_callback(func() -> void:
		b.visible = true
		Sfx.at("bounce", from, -2.0))
	tw.tween_method(fly.bind(from, to, 2.5), 0.0, 1.0, 1.4)
	var a := to
	for q: Array in [[3.0, 0.75, 0.78, -5.0], [1.6, 0.25, 0.45, -10.0]]:
		var c: Vector3 = a + u * float(q[0])
		tw.tween_callback(Sfx.at.bind("bounce", a, q[3]))
		tw.tween_method(fly.bind(a, c, q[1]), 0.0, 1.0, q[2])
		a = c
	tw.tween_interval(1.0)
	tw.tween_callback(b.queue_free)

func show_ball(slot: int, rim: Vector3, hit: bool, err: float) -> void:
	var p: Player = w.players.get(w.by_slot(slot))
	if p == null or p.vis == null:
		return
	p.throw_t = 0.7
	var b := ball_mesh()
	add_child(b)
	var from := p.eye() + Vector3(0, 2.05, 0) + Vector3(-sin(p.vis_yaw), 0, -cos(p.vis_yaw)) * 0.3
	var f := (rim - from) * Vector3(1, 0, 1)
	var to := rim if hit else rim + f.normalized() * (0.27 if err > 0.0 else -0.27)
	balls.append([b, -0.18, from, to, hit, false])

func update_visual(dt: float) -> void:
	t += dt
	for q: Array in balls.duplicate():
		q[1] += dt
		var b: MeshInstance3D = q[0]
		var u: float = q[1]
		const T := 1.05
		b.visible = u > 0.0
		if u < 0.0:
			continue
		if u < T:
			var k := u / T
			b.position = (q[2] as Vector3).lerp(q[3], k) + Vector3(0, 4.905 * T * T * k * (1.0 - k), 0)
		else:
			if not q[5]:
				q[5] = true
				Sfx.at("net" if q[4] else "rim", q[3], -2.0)
			var d: Vector3 = ((q[3] - q[2]) * Vector3(1, 0, 1)).normalized()
			var v := u - T
			var fl: float = float(q[3].y) - 3.05 + 0.12
			var h := 2.93                                        # 落地后弹几下，越弹越低
			var tt := v
			var fall := sqrt(2.0 * h / 9.81)
			var y := h - 4.905 * tt * tt
			var bounce := 0
			if tt > fall:
				tt -= fall
				h *= 0.52
				while bounce < 5 and tt > 2.0 * sqrt(2.0 * h / 9.81):
					tt -= 2.0 * sqrt(2.0 * h / 9.81)
					h *= 0.5
					bounce += 1
				y = maxf(0.0, sqrt(2.0 * h * 9.81) * tt - 4.905 * tt * tt)
				bounce += 1
			if bounce > int(q[0].get_meta("n", 0)):
				q[0].set_meta("n", bounce)
				Sfx.at("bounce", b.position, -4.0 - bounce * 3.0)
			b.position = Vector3(q[3].x, fl + y, q[3].z) + d * v * (0.25 if q[4] else -1.3)
			if v > 3.2:
				b.queue_free()
				balls.erase(q)
	if beam == null:
		return
	beam.visible = mark != Vector3.INF and w.me != null and w.me.global_position.distance_to(mark) > 4.0
	if mark != Vector3.INF:
		beam.position = mark + Vector3(0, 4.4, 0)
		if w.me and Vector2(w.me.global_position.x - mark.x, w.me.global_position.z - mark.z).length() < 4.0:
			mark = Vector3.INF
			w.toast.emit("到了", 1)
