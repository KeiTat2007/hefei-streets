extends Node
## 逐个加载全部脚本和着色器，几秒内报出解析错误。godot --headless --path game res://src/test/check.tscn
func _ready() -> void:
	var bad := 0
	var n := 0
	var todo := ["res://src", "res://shaders"]
	while not todo.is_empty():
		var d: String = todo.pop_back()
		for s in DirAccess.get_directories_at(d):
			todo.append(d + "/" + s)
		for f in DirAccess.get_files_at(d):
			if f.ends_with(".gd") or f.ends_with(".gdshader"):
				n += 1
				var r := load(d + "/" + f)
				if r == null or (r is GDScript and not (r as GDScript).can_instantiate()):
					bad += 1
					print("坏脚本 ", d, "/", f)
	print("检查 %d 个文件，%d 个有错" % [n, bad])
	get_tree().quit(1 if bad else 0)
