class_name MapData
## 中校区一带的静态数据：由 tools/map/bake.py 按公开地图数据烘焙到 res://data/world.*。
## 原点约在 31.8411N 117.2579E，1 单位 1 米，X 向东，-Z 向北，y = 海拔 - 25 米。

const VERSION := "m250-1"
const KERB := 0.15
const PLAY := Rect2(-1186, -334, 2162, 1114)         ## 可活动范围的外包框
const PLAYS: Array[Rect2] = [Rect2(-366, -334, 1126, 602), Rect2(256, 200, 504, 506), Rect2(740, -334, 226, 754), Rect2(740, 400, 236, 380), Rect2(330, 688, 430, 80), Rect2(190, 520, 82, 186), Rect2(-1186, -334, 846, 834)]   ## 北片、东校区南片、家属区到宿松路、东南角、太湖路、科大医院
const FULL := Rect2(-1296, -432, 2304, 1304)        ## 有建筑和地面的范围
const CYCLE := 64.0

enum { ROAD = 1, HARD, GRASS, COURT, INDOOR }

const SPAWN_YAW := PI                              ## 出生时面朝体育中心大台阶

const PAINTS := [
	Color(0.48, 0.045, 0.04), Color(0.78, 0.79, 0.80), Color(0.10, 0.35, 0.42), Color(0.06, 0.07, 0.09),
	Color(0.85, 0.52, 0.08), Color(0.12, 0.20, 0.48), Color(0.45, 0.48, 0.50), Color(0.20, 0.36, 0.20),
]

static var logic := {}
static var idx := {}
static var blob := PackedByteArray()
static var _h := PackedFloat32Array()
static var _names := PackedByteArray()
static var _kinds := PackedByteArray()
static var _nx := 0
static var _nz := 0
static var _w := 0

static var SPAWNS: Array[Vector3] = []
static var BOARD := Vector3.ZERO                   ## 广场上的公告栏
static var COUNTER := Vector3.ZERO                 ## 取餐窗口前
static var RESPRAY := Vector3.ZERO                 ## 老吴修车行的喷漆位
static var CANTEEN := Rect2()
static var POOL_Y := 0.0                           ## 游泳池池岸的高度
static var CARS := []                              ## [车型, 位置, 朝向, 颜色号, 车牌]
static var FOLK := []                              ## 街上几个固定的人 [位置, 朝向, 称呼, 说的话, 外貌]

static func _static_init() -> void:
	load_all()

static func load_all() -> void:
	if not logic.is_empty():
		return
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/world.json"))
	logic = j.logic
	idx = j.idx
	blob = FileAccess.get_file_as_bytes("res://data/world.bin").decompress(int(idx.raw), FileAccess.COMPRESSION_DEFLATE)
	var g: Dictionary = idx.grid
	_nx = int(g.nx)
	_nz = int(g.nz)
	_w = int(g.w)
	_h = part(idx.h).to_float32_array()
	_names = part(idx.names)
	_kinds = part(idx.kinds)
	for q: Array in logic.poi.spawn:
		SPAWNS.append(Vector3(q[0], q[2] + 0.05, q[1]))
	BOARD = at(logic.poi.board[0], logic.poi.board[1] - 1.5)
	RESPRAY = at(logic.poi.garage[0], logic.poi.garage[1])
	for q: Array in logic.spots:
		if q[0] == "swim":
			POOL_Y = q[2]
	var c: Dictionary = logic.canteen
	CANTEEN = Rect2(c.x0, c.z0, c.x1 - c.x0, c.z1 - c.z0)
	COUNTER = Vector3((c.x0 + c.x1) * 0.5, c.y + 0.05, c.zk - 1.5)
	# 两辆停在广场北面路边，其余在学生公寓地下车库
	var kinds := [["sedan", 0], ["sedan", 1], ["hatch", 2], ["suv", 3], ["sedan", 5], ["hatch", 4]]
	for i in kinds.size():
		var pos: Vector3
		var y := 0.0
		if i < 2:
			var q: Array = logic.poi.cars[i]
			pos = Vector3(q[0], ground(q[0], q[1]), q[1])
		else:
			var q: Array = logic.slots[[3, 6, 11, 13][i - 2]]
			pos = Vector3(q[0], under_y(q[0], q[1]) + 0.02, q[1])
			y = q[2]
		CARS.append([kinds[i][0], pos, y, kinds[i][1], "plate%d" % (i % 4)])
	for d: Array in [
		[Vector2(-60, -46), "赶论文的小周", ["论文改到第七版了，出来透口气。", "创新基地晚上灯都亮着，去看看有人在折腾什么。"], "m"],
		[Vector2(-131, -25.5), "值班的陈医生", ["医学楼一层开着门，进去看看吧，实验台别乱碰。", "跑步记得先热身。"], "f"],
		[Vector2(420, -254), "修手机的老钱", ["赛博这边修屏幕最便宜。", "从下穿通道过来的？那条路省得等红灯。"], "m"],
		[Vector2(-60, 189.8), "小卖部方叔", ["晚上这条街最热闹。", "你们学校的水塔还在呢，我小时候就有。"], "m"],
		[Vector2(316, 128), "跑滴滴的老吴", ["高架底下掉头，看好了再走。", "校里面的车都停地下了，路上清净。"], "m"],
	]:
		var n := near_walk(d[0])
		FOLK.append([at(n.x, n.y), _face_road(n), d[1], d[2], d[3]])

static func part(r: Array) -> PackedByteArray:
	var o := int(r[0]) - int(idx.cut)          # 网格拆到 mesh.bin 去了，编号还是按拆之前算的
	return blob.slice(o, o + int(r[1]))

## 离给定位置最近的人行道节点，保证 NPC 站得住、走得到
static func near_walk(p: Vector2) -> Vector2:
	var b := p
	var bd := 1e9
	for q: Array in logic.nodes:
		var d := p.distance_squared_to(Vector2(q[0], q[1]))
		if d < bd:
			bd = d
			b = Vector2(q[0], q[1])
	return b

## 面朝最近的马路
static func _face_road(p: Vector2) -> float:
	for r in range(2, 16):
		for k in 24:
			var a := TAU * k / 24.0
			if kind_at(p.x - sin(a) * r, p.y - cos(a) * r) == ROAD:
				return a
	return 0.0

## 地形高度，和烘焙时用同一套三角剖分
static func H(x: float, z: float) -> float:
	var u := clampf((x - FULL.position.x) / 4.0, 0.0, _nx - 1.001)
	var v := clampf((z - FULL.position.y) / 4.0, 0.0, _nz - 1.001)
	var i := int(u)
	var j := int(v)
	u -= i
	v -= j
	var k := j * _nx + i
	var a := _h[k]
	var b := _h[k + 1]
	var c := _h[k + _nx + 1]
	var d := _h[k + _nx]
	return a + u * (b - a) + v * (c - b) if u > v else a + v * (d - a) + u * (c - d)

static func _cell(x: float, z: float) -> int:
	var i := int(x - FULL.position.x)
	var j := int(z - FULL.position.y)
	return j * _w + i if i >= 0 and j >= 0 and i < _w and j * _w + i < _kinds.size() else -1

static func kind_at(x: float, z: float) -> int:
	var c := _cell(x, z)
	return (_kinds[c] & 15) if c >= 0 else GRASS

## 走路踩的面：车道在下，人行道和草地高一个路缘
static func ground(x: float, z: float) -> float:
	return H(x, z) + (0.0 if kind_at(x, z) == ROAD else KERB)

## 地下和架在上面的行走面：下穿通道、车库坡道、地下车库、学习园地。没有就返回 INF
static func _line_y(l: Array, hw: float, x: float, z: float) -> float:
	for i in l.size() - 1:
		var a := Vector2(l[i][0], l[i][1])
		var d := Vector2(l[i + 1][0], l[i + 1][1]) - a
		var q := Vector2(x, z) - a
		var t := q.dot(d) / maxf(d.length_squared(), 0.001)
		if t > -0.02 and t < 1.02 and absf(q.cross(d)) / maxf(d.length(), 0.001) < hw + 0.6:
			return lerpf(l[i][2], l[i + 1][2], clampf(t, 0.0, 1.0))
	return INF

static func under_y(x: float, z: float, roofed := false) -> float:
	for u: Dictionary in logic.under:
		if roofed and u.has("open"):
			continue
		match String(u.k):
			"pass":
				var y := _line_y(u.line, u.hw, x, z)
				if y < INF:
					return y
			"ramp":
				if x > u.x0 - 0.3 and x < u.x1 + 0.3 and z >= u.z[0] and z <= u.z[-1]:
					for i in (u.z as Array).size() - 1:
						if z <= u.z[i + 1]:
							return remap(z, u.z[i], u.z[i + 1], u.y[i], u.y[i + 1])
			"room":
				if x > u.r[0] - 0.3 and x < u.r[2] + 0.3 and z > u.r[1] - 0.3 and z < u.r[3] + 0.3:
					return u.y
	return INF

## 按高度分层的脚下地面：人在地下就给地下那层
static func floor_y(p: Vector3) -> float:
	var g := ground(p.x, p.z)
	if p.y > g - 0.8:
		return g
	var u := under_y(p.x, p.z)
	return u if u < INF else g

static func is_under(p: Vector3) -> bool:
	return p.y < H(p.x, p.z) - 1.6 and under_y(p.x, p.z, true) < INF

## 楼里、地下、架空层
static func indoors(p: Vector3) -> bool:
	return kind_at(p.x, p.z) == INDOOR or is_under(p) or p.y > ground(p.x, p.z) + 1.2

static func in_pool(p: Vector3) -> bool:
	return p.x > -4.0 and p.x < 46.0 and p.z > 54.0 and p.z < 75.0 and p.y < POOL_Y - 0.35

## 西区气膜馆的冰面（tools/map/west_26.py 的 RINK）
static func on_ice(p: Vector3) -> bool:
	return p.x > -566.4 and p.x < -553.6 and p.z > -213.0 and p.z < -188.0

## 脚下是什么，决定脚步声：hard 水泥沥青 / brick 铺装 / tile 地砖 / rubber 环氧和塑胶 / wood 木地板 / grass 草 / water 水
static func surface(p: Vector3) -> String:
	if in_pool(p):
		return "water"
	var k := kind_at(p.x, p.z)
	var up := p.y - ground(p.x, p.z)
	if is_under(p):
		return "hard" if p.x > 100.0 else "rubber"
	if Vector2(p.x + 70.0, p.z - 137.0).length() < 23.6 or (absf(p.x - 15.0) < 24.0 and absf(p.z - 131.0) < 17.5 and up < 1.2):
		return "wood"
	if k == INDOOR or up > 1.2:
		for l: Dictionary in logic.lifts:
			if absf(p.x - l.x) < 36.0 and absf(p.z - l.z) < 24.0:
				return "rubber" if p.y < float(l.s[-2][1]) + 2.0 else "hard"
		return "tile"
	match k:
		ROAD: return "hard"
		GRASS: return "grass"
		COURT: return "rubber"
	return "brick"

static func at(x: float, z: float) -> Vector3:
	return Vector3(x, ground(x, z), z)

static func is_safe(p: Vector3) -> bool:
	var c := _cell(p.x, p.z)
	return c >= 0 and _kinds[c] & 16 != 0

static func inside(q: Vector2, m := 0.0) -> bool:
	for r in PLAYS:
		if r.grow(m).has_point(q):
			return true
	return false

static func in_bounds(p: Vector3) -> bool:
	return inside(Vector2(p.x, p.z), 0.5) and p.y > minf(H(p.x, p.z), under_y(p.x, p.z)) - 3.0 and p.y < 70.0

static func road_at(p: Vector3) -> String:
	if p.y < 3.4 and Rect2(-101.5, 118, 10.5, 34).has_point(Vector2(p.x, p.z)):
		return "下沉场地"
	if in_canteen(p):
		return "桃李苑" if p.y > float(logic.canteen.y) + 3.5 else "夜餐部"
	if is_under(p):
		return "下穿通道" if p.x > 100.0 else "学生公寓地下车库"
	if p.x > -12.0 and p.x < 59.0 and p.z > 51.0 and p.z < 82.0 and indoors(p):
		return "游泳馆"
	if Vector2(p.x + 70.0, p.z - 137.0).length() < 27.0 and indoors(p):
		return "训练馆"
	if absf(p.x - 15.0) < 38.0 and p.z > 98.0 and p.z < 166.0 and indoors(p):
		return "综合体育馆"
	for l: Dictionary in logic.lifts:
		if absf(p.x - l.x) < 36.0 and absf(p.z - l.z) < 14.0 and indoors(p):
			return l.n
	var c := _cell(p.x, p.z)
	return logic.names[_names[c]] if c >= 0 else "街区"

static func in_canteen(p: Vector3) -> bool:
	return CANTEEN.has_point(Vector2(p.x, p.z)) and p.y < float(logic.canteen.y) + 8.5

## 世界时钟 t 下某路口某相位的灯：0 绿 1 黄 2 红。相位 0 东西向主路，1 另一条路
static func signal_state(t: float, junc: int, ph: int) -> int:
	var p := fposmod(t + junc * 11.0, CYCLE)
	if ph == 0:
		return 0 if p < 29.0 else (1 if p < 32.0 else 2)
	return 0 if p >= 34.0 and p < 59.0 else (1 if p >= 59.0 and p < 62.0 else 2)

## 行人能不能过。kind = 路口*2 + 所跨道路的相位；剩余时间够走完才放行
static func walk_ok(t: float, kind: int) -> bool:
	var p := fposmod(t + (kind >> 1) * 11.0, CYCLE)
	return (p >= 34.5 and p < 47.0) if kind & 1 == 0 else (p >= 0.5 and p < 16.0)

static func walk_nodes() -> PackedVector2Array:
	var out := PackedVector2Array()
	for q: Array in logic.nodes:
		out.append(Vector2(q[0], q[1]))
	return out

## 边：[点, 点, 类型, 能左右偏几米]。-1 普通，-2 无灯过街，>=0 路口*2+相位
static func walk_edges() -> Array:
	var out := []
	for e: Array in logic.edges:
		out.append([int(e[0]), int(e[1]), int(e[2]), e[3] / 100.0])
	return out
