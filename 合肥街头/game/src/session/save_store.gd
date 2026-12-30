class_name SaveStore
## 房主的世界存档。先写临时文件并读回校验，再替换正式档，保留上一份备份。

const VERSION := 1

static func path(kind: String) -> String:
	return Settings.dir() + "world_%s.json" % kind

static func blank() -> Dictionary:
	return {"version": VERSION, "map": MapData.VERSION, "players": {}, "cars": {}, "stats": {}}

## 可以在后台线程里跑，所以路径由调用方先算好
static func write(p: String, data: Dictionary) -> bool:
	data.version = VERSION
	data.saved_at = Time.get_datetime_string_from_system()
	var body := JSON.stringify(data)
	var f := FileAccess.open(p + ".tmp", FileAccess.WRITE)
	if f == null:
		return false
	f.store_string(JSON.stringify({"sum": body.sha256_text(), "body": body}))
	f.close()
	if _read_one(p + ".tmp").is_empty():
		return false
	if FileAccess.file_exists(p) and not _read_one(p).is_empty():
		DirAccess.copy_absolute(p, p + ".bak")
	return DirAccess.rename_absolute(p + ".tmp", p) == OK

static func _read_one(p: String) -> Dictionary:
	if not FileAccess.file_exists(p):
		return {}
	var j := JSON.new()
	if j.parse(FileAccess.get_file_as_string(p)) != OK or not (j.data is Dictionary):
		return {}
	var w: Dictionary = j.data
	if not (w.get("body") is String) or String(w.body).sha256_text() != w.get("sum", ""):
		return {}
	if j.parse(w.body) != OK or not (j.data is Dictionary):
		return {}
	return j.data

## 返回 {data, note}。note 非空时要显示给玩家。
static func read(kind: String) -> Dictionary:
	var p := path(kind)
	var d := _read_one(p)
	if not d.is_empty():
		if int(d.version) > VERSION:
			DirAccess.copy_absolute(p, p + ".newer")
			return {"data": blank(), "note": "存档来自更新的版本，已另存一份，本次从新存档开始"}
		return {"data": d.merged(blank()), "note": ""}
	if not FileAccess.file_exists(p):
		return {"data": blank(), "note": ""}
	DirAccess.copy_absolute(p, p + ".damaged")
	d = _read_one(p + ".bak")
	if not d.is_empty():
		return {"data": d.merged(blank()), "note": "存档损坏，已恢复上一次的备份"}
	return {"data": blank(), "note": "存档损坏且没有可用备份，已从新存档开始，坏档另存为 .damaged"}
