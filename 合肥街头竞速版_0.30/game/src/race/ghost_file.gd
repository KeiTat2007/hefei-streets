class_name GhostFile
extends RefCounted
## 影子的存盘：一条赛道、一种圈数、一款车只有一份，跑得更快才换掉。
## 文件：头 4 字节标记、2 字节格式版本、一段 JSON 说明、压缩过的轨迹。坏了、版本不认识、赛道改过，都当作没有，不影响游戏。

const MAGIC := 0x53474648                  ## “HFGS”
const VER := 1
const ROW := 32                            ## 每一点多少字节：时刻 x y z 路程（4 字节一个）；朝向 俯仰 侧倾 压车 前轮（2 字节一个）；标记 空
const ANG := 10000.0
const MOST := 200000                       ## 一条最多多少点，防止读进来的是乱数据

static var _heads := {}                    ## “赛道/圈数” -> {车型: 说明}
static var _task := -1
static var _done := []                     ## 后台写完的结果，主线程来取
static var _mx := Mutex.new()

static func dir() -> String:
	return Settings.dir() + "ghosts/"

static func path(track: String, laps: int, kind: String) -> String:
	return "%s%s_%d_%s.ghost" % [dir(), track, laps, kind]

## 某条赛道、某种圈数下每款车的影子。{t, date, ok, why}
static func list(t: RaceTrack, laps: int) -> Dictionary:
	var k := "%s/%d" % [t.id, laps]
	if not _heads.has(k):
		var d := {}
		for kind: String in RaceCars.ORDER:
			var p := path(t.id, laps, kind)
			if not FileAccess.file_exists(p) and FileAccess.file_exists(p + ".tmp"):      # 上次正好在换文件时断了
				DirAccess.rename_absolute(p + ".tmp", p)
			if FileAccess.file_exists(p):
				var f := FileAccess.open(p, FileAccess.READ)
				d[kind] = _head(f, t, laps, kind) if f else {"ok": false, "why": "影子文件打不开", "t": 0.0}
		_heads[k] = d
	return _heads[k]

static func forget() -> void:
	_heads.clear()

static func _bad(s: String) -> Dictionary:
	return {"ok": false, "why": s, "t": 0.0}

static func _head(f: FileAccess, t: RaceTrack, laps: int, kind: String) -> Dictionary:
	if f.get_length() < 16 or f.get_32() != MAGIC:
		return _bad("影子文件坏了")
	var v := f.get_16()
	if v != VER:
		return _bad("是别的版本存的，这一版读不了")
	var n := f.get_32()
	if n > 4096 or n + 10 > f.get_length():
		return _bad("影子文件坏了")
	var js := JSON.new()
	if js.parse(f.get_buffer(n).get_string_from_utf8()) != OK or not js.data is Dictionary:
		return _bad("影子文件坏了")
	var h: Dictionary = js.data
	for k: String in ["t", "n", "size", "laps"]:
		if not (h.get(k) is float or h.get(k) is int):
			return _bad("影子文件坏了")
	for k: String in ["track", "tv", "kind", "md5", "date"]:
		if not h.get(k) is String:
			return _bad("影子文件坏了")
	if h.track != t.id or h.kind != kind or int(h.laps) != laps or float(h.t) <= 0.0 or int(h.n) < 2 or int(h.n) > MOST:
		return _bad("影子文件坏了")
	if h.tv != t.ver():
		return _bad("赛道改过，旧影子不能用了")
	return {"ok": true, "why": "", "t": float(h.t), "date": h.date, "n": int(h.n), "size": int(h.size), "md5": h.md5}

## 整条读出来；有任何不对就返回空的，并把原因记在列表里
static func read(t: RaceTrack, laps: int, kind: String) -> Dictionary:
	flush()
	var l := list(t, laps)
	if not l.has(kind) or not l[kind].ok:
		return {}
	var f := FileAccess.open(path(t.id, laps, kind), FileAccess.READ)
	if f == null:
		return {}
	var h := _head(f, t, laps, kind)
	if h.ok:
		var z := f.get_buffer(int(h.size))
		if z.size() == int(h.size) and _md5(z) == h.md5:
			var raw := z.decompress(int(h.n) * ROW, FileAccess.COMPRESSION_ZSTD)
			if raw.size() == int(h.n) * ROW:
				var g := _unpack(raw, int(h.n))
				if not g.is_empty():
					g.t_fin = float(h.t)
					g.kind = kind
					return g
		h = _bad("影子文件坏了")
	l[kind] = h
	return {}

static func _md5(b: PackedByteArray) -> String:
	var c := HashingContext.new()
	c.start(HashingContext.HASH_MD5)
	c.update(b)
	return c.finish().hex_encode()

static func _unpack(raw: PackedByteArray, n: int) -> Dictionary:
	var t := PackedFloat32Array()
	var p := PackedVector3Array()
	var s := PackedFloat32Array()
	var a := PackedFloat32Array()              # 朝向（连续的，不绕圈） 俯仰 侧倾 压车 前轮
	var fl := PackedByteArray()
	t.resize(n)
	p.resize(n)
	s.resize(n)
	a.resize(n * 5)
	fl.resize(n)
	var yw := 0.0
	for i in n:
		var o := i * ROW
		t[i] = raw.decode_float(o)
		p[i] = Vector3(raw.decode_float(o + 4), raw.decode_float(o + 8), raw.decode_float(o + 12))
		s[i] = raw.decode_float(o + 16)
		if not is_finite(t[i]) or not p[i].is_finite() or not is_finite(s[i]) or i > 0 and t[i] <= t[i - 1]:
			return {}
		var y := raw.decode_s16(o + 20) / ANG
		yw = y if i == 0 else yw + wrapf(y - yw, -PI, PI)
		a[i * 5] = yw
		for k in range(1, 5):
			a[i * 5 + k] = raw.decode_s16(o + 20 + k * 2) / ANG
		fl[i] = raw[o + 30]
	return {"t": t, "p": p, "s": s, "a": a, "f": fl}

## 后台压缩、写盘。raw 是 n 个点；done 在主线程里调用
static func save(t: RaceTrack, laps: int, kind: String, fin: float, raw: PackedByteArray) -> void:
	flush()
	var p := path(t.id, laps, kind)
	var h := {"track": t.id, "tv": t.ver(), "laps": laps, "kind": kind, "t": snappedf(fin, 0.0001), "n": raw.size() / ROW, "date": Time.get_datetime_string_from_system(false, true).left(16)}
	var key := "%s/%d" % [t.id, laps]
	_task = WorkerThreadPool.add_task(func() -> void:
		var ok := _write(p, h, raw)
		_mx.lock()
		_done.append([key, kind, ok, h])
		_mx.unlock())

static func _write(p: String, h: Dictionary, raw: PackedByteArray) -> bool:
	DirAccess.make_dir_recursive_absolute(p.get_base_dir())
	var z := raw.compress(FileAccess.COMPRESSION_ZSTD)
	h.size = z.size()
	h.md5 = _md5(z)
	var js := JSON.stringify(h).to_utf8_buffer()
	var f := FileAccess.open(p + ".tmp", FileAccess.WRITE)
	if f == null:
		return false
	f.store_32(MAGIC)
	f.store_16(VER)
	f.store_32(js.size())
	f.store_buffer(js)
	f.store_buffer(z)
	var ok := f.get_error() == OK
	f.close()
	return ok and DirAccess.rename_absolute(p + ".tmp", p) == OK

## 后台写完了没有；写完就把列表更新掉。返回刚写完的 [赛道/圈数, 车型, 成没成]
static func poll() -> Array:
	if _task < 0 or not WorkerThreadPool.is_task_completed(_task):
		return []
	return flush()

static func flush() -> Array:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
	var out := []
	_mx.lock()
	for d: Array in _done:
		_heads.erase(d[0])
		out = [d[0], d[1], d[2]]
	_done.clear()
	_mx.unlock()
	return out
