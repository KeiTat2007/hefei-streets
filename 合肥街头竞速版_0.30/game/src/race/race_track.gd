class_name RaceTrack
extends RefCounted
## 一条赛道：推荐线、路宽、检查点、别的走法。数据由 tools/race/route.py 量地图生成到 res://data/tracks.json。

const STEP := 3.0

## 一条能跟着开的线（推荐线，或者某个近路）
class Line:
	var p := PackedVector3Array()
	var t := PackedVector2Array()          ## 单位切线 (x, z)
	var s := PackedFloat32Array()          ## 累计路程
	var w := PackedFloat32Array()          ## 每点 4 个：路面左、右，能开的左、右（离线多少米）
	var k := PackedFloat32Array()          ## 曲率，右转为正
	var n := 0
	var len := 0.0
	var closed := false
	var prof := {}
	var turf := PackedByteArray()          ## 这一点是不是草地（草地上抓地差，要慢一点）

	func fill(src: Array, ws: Array, ks: Array, loop: bool) -> void:
		closed = loop
		n = src.size()
		for q: Array in src:
			p.append(Vector3(q[0], q[2], q[1]))
		for q: Array in ws:
			for v: float in q:
				w.append(v)
		for v: float in ks:
			k.append(v)
		var d := 0.0
		for i in n:
			s.append(d)
			var a := p[ix(i - 1)]
			var b := p[ix(i + 1)]
			t.append(Vector2(b.x - a.x, b.z - a.z).normalized())
			if i + 1 < n or loop:
				d += Vector2(p[ix(i + 1)].x - p[i].x, p[ix(i + 1)].z - p[i].z).length()
		len = d

	func ix(i: int) -> int:
		return posmod(i, n) if closed else clampi(i, 0, n - 1)

	## 从 hint 附近找最近的一点：[下标, 路程, 偏右多少, 离多远]
	func project(q: Vector3, hint: int, back := 12, fwd := 24) -> Array:
		var best := hint
		var bd := 1e18
		for o in range(-back, fwd + 1):
			var i := ix(hint + o)
			var a := p[i]
			var dy := q.y - a.y
			var d := (q.x - a.x) * (q.x - a.x) + (q.z - a.z) * (q.z - a.z) + dy * dy * (4.0 if absf(dy) > 2.5 else 0.0)
			if d < bd:
				bd = d
				best = i
		var c := p[best]
		var r := Vector2(q.x - c.x, q.z - c.z)
		return [best, s[best] + r.dot(t[best]), t[best].cross(r), sqrt(bd)]

	func find(q: Vector3) -> int:
		var best := 0
		var bd := 1e18
		for i in n:
			var d := q.distance_squared_to(p[i])
			if d < bd:
				bd = d
				best = i
		return best

	func yaw_at(i: int) -> float:
		return atan2(-t[ix(i)].x, -t[ix(i)].y)

	func side(i: int, off: float) -> Vector3:
		var j := ix(i)
		return p[j] + Vector3(-t[j].y, 0, t[j].x) * off

	## 某款车在这条线上每一点最快能开多少。pace 是用掉几成抓地
	func speeds(key: String, pace: float, brake: float) -> PackedFloat32Array:
		var id := "%s/%.2f/%.2f" % [key, pace, brake]
		if prof.has(id):
			return prof[id]
		var m: Dictionary = RaceCars.LIST[key]
		if turf.is_empty():
			for q in p:
				turf.append(1 if absf(q.y - MapData.ground(q.x, q.z)) < 1.2 and MapData.kind_at(q.x, q.z) == MapData.GRASS else 0)
		var v := PackedFloat32Array()
		var top: float = float(m.top) * 1.08
		for i in n:
			var kk := 0.0
			for o in [-1, 0, 1]:
				kk += absf(k[ix(i + o)]) / 3.0
			var soft := float(m.grass) if turf[i] == 1 or turf[ix(i + 1)] == 1 else 1.0
			var lat: float = float(m.lat) * pace * 0.94 * soft
			var a := lat / maxf(kk, 0.0002)
			var g := float(m.down) * lat / 3600.0 / maxf(kk, 0.0002)
			v.append(minf(top, sqrt(a / maxf(0.15, 1.0 - g))))
		for rep in 2:
			for i in range(n - 1, -1, -1):
				if i == n - 1 and not closed:
					continue
				var nx := v[ix(i + 1)]
				var soft := float(m.grass) if turf[i] == 1 else 1.0
				var use := clampf(nx * nx * absf(k[i]) / (float(m.lat) * pace * soft), 0.0, 0.9)
				var dn := clampf((p[i].y - p[ix(i + 1)].y) / STEP, -0.15, 0.15) * 6.0          # 下坡刹得慢
				v[i] = minf(v[i], sqrt(nx * nx + 2.0 * maxf(2.0, float(m.brake) * brake * soft * sqrt(1.0 - use * use) - dn) * STEP))
		prof[id] = v
		return v

static var _all: Array[RaceTrack] = []
## 赛前页分组：键和 tools/race/tracks.py 里的 grp 一致
const GROUPS := {"mid": "中校区", "east": "东校区", "west": "西校区", "cross": "跨校区", "high": "校外高速"}

var id := ""
var grp := "cross"
var name := ""
var desc := ""
var closed := true
var laps := 3
var stars := 2
var ideal := 60.0
var line := Line.new()
var u := PackedByteArray()                ## 1 在下穿通道那一层
var cps: Array[Dictionary] = []           ## {i, s, l, r}，按顺序；环形赛道最后还要过起点线
var alts: Array[Dictionary] = []          ## {name, i0, i1, lv, line}
var start_i := 0                          ## 起跑线在线上的位置
var box := Rect2()

static func all() -> Array[RaceTrack]:
	if _all.is_empty():
		var j: Array = JSON.parse_string(FileAccess.get_file_as_string("res://data/tracks.json"))
		for d: Dictionary in j:
			var r := RaceTrack.new()
			r._read(d)
			_all.append(r)
	return _all

static func by_id(k: String) -> RaceTrack:
	for r in all():
		if r.id == k:
			return r
	return all()[0]

func _read(d: Dictionary) -> void:
	id = d.id
	grp = d.get("grp", "cross")
	name = d.name
	desc = d.desc
	closed = d.closed
	laps = int(d.laps)
	stars = int(d.stars)
	ideal = d.ideal
	line.fill(d.p, d.w, d.k, closed)
	start_i = int(d.get("start", 0))
	for v: float in d.u:
		u.append(int(v))
	for c: Dictionary in d.cps:
		cps.append({"i": int(c.i), "s": float(c.s), "l": float(c.l), "r": float(c.r), "n": String(c.get("n", ""))})
	for a: Dictionary in d.get("alts", []):
		var l := Line.new()
		l.fill(a.p, a.w, a.k, false)
		var ang := absf(l.t[maxi(0, l.n - 4)].angle_to(line.t[line.ix(int(a.i1) + 1)]))       # 并回正路要拐多大的弯，算进出口的曲率
		for q in range(maxi(0, l.n - 3), l.n):
			l.k[q] = maxf(absf(l.k[q]), ang / 10.0)
		alts.append({"name": a.name, "i0": int(a.i0), "i1": int(a.i1), "lv": int(a.lv), "line": l, "du": float(a.get("dt", 0.0)), "hw": float(a.get("hw", 1.0))})
	var lo := Vector2(1e9, 1e9)
	var hi := Vector2(-1e9, -1e9)
	for q in line.p:
		lo = lo.min(Vector2(q.x, q.z))
		hi = hi.max(Vector2(q.x, q.z))
	box = Rect2(lo, hi - lo)

var _ver := ""
## 赛道的指纹：线、检查点、起点改过就变，影子和它对不上就作废
func ver() -> String:
	if _ver == "":
		var s := "%s/%s/%d" % [id, closed, start_i]
		for c in cps:
			s += "/%d %.1f %.1f" % [c.i, c.l, c.r]
		for i in line.n:
			s += "/%.1f %.1f %.1f" % [line.p[i].x, line.p[i].y, line.p[i].z]
		_ver = s.md5_text().left(8)
	return _ver

func gates() -> int:
	return cps.size() + (1 if closed else 0)

## 第 i 道门：环形赛道的最后一道就是起点线
func gate(i: int) -> Dictionary:
	if i >= cps.size():
		return {"i": start_i, "s": line.len, "l": _start_w(0), "r": _start_w(1), "n": "起点线"}
	return cps[i]

func _start_w(q: int) -> float:
	return clampf(line.w[start_i * 4 + 2 + q] + 1.0, 4.0, 13.0)

## 这道门要不要画矮一点：下穿通道里净空只有三米多
func low_at(i: int) -> bool:
	return i < u.size() and u[i] == 1

func gate_at(i: int) -> Vector3:
	return line.p[gate(i).i]

## 从起点算起，第 i 道门在多少米处
func gate_s(i: int) -> float:
	if i < 0:
		return line.s[start_i]
	return float(gate(i).s)

func total(l: int) -> float:
	return line.len * l if closed else line.s[cps[-1].i] - line.s[start_i]

## 这一步有没有正着穿过第 i 道门。返回 -1 没有，0..1 是在这一步里的哪一刻，-2 从门外边绕过去了，-3 倒着穿
func cross(i: int, a: Vector3, b: Vector3) -> float:
	var g := gate(i)
	var j: int = g.i
	var c := line.p[j]
	if absf(b.x - c.x) > 60.0 or absf(b.z - c.z) > 60.0 or absf(b.y - c.y) > 4.0:
		return -1.0
	var t := line.t[j]
	var da := (a.x - c.x) * t.x + (a.z - c.z) * t.y
	var db := (b.x - c.x) * t.x + (b.z - c.z) * t.y
	if (da < 0.0) == (db < 0.0):
		return -1.0
	var f := da / (da - db)
	var q := a.lerp(b, f)
	var side := t.cross(Vector2(q.x - c.x, q.z - c.z))
	var inside: bool = side > -float(g.l) - 0.9 and side < float(g.r) + 0.9
	if db < 0.0:
		return -3.0 if inside else -1.0
	return f if inside else (-2.0 if absf(side) < 45.0 else -1.0)

## 发车格第 i 位：[位置, 朝向]
func grid(i: int) -> Array:
	var back := 7.0 + 5.2 * i
	var j := line.ix(start_i - roundi(back / STEP))
	var rl := line.w[j * 4]
	var rr := line.w[j * 4 + 1]
	var mid := (rr - rl) * 0.5
	var half := clampf((rl + rr) * 0.25, 1.35, 2.3)
	var q := line.side(j, mid + (half if i % 2 else -half))
	return [q, line.yaw_at(j)]
