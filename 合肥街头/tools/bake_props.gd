extends SceneTree
## 把下载的写实道具减面后存成网格资源。用法：
## Godot_console --headless --path game --script <本文件绝对路径>

const JOBS := {
	# 键: [模型目录, 只取名字含, 目标面数..., 贴图边长]
	"ac": ["exterior_aircon_unit", "exterior_aircon_unit", [520, 90], 512],
	"crate": ["plastic_crate_02", "", [420], 512],
	"monobloc": ["plastic_monobloc_chair_01", "", [560], 512],
	"carton": ["cardboard_box_01", "", [120], 512],
	"ubox1": ["utility_box_01", "", [420], 512],
	"ubox2": ["utility_box_02", "", [420], 512],
	"pbox": ["power_box_01", "", [320], 512],
	"manhole": ["water_manhole_cover", "", [160], 512],
	"trash": ["trashbag", "", [260], 512],
	"covercar": ["covered_car", "", [1500, 260], 1024],
	"tableset": ["outdoor_table_chair_set_01", "", [1500], 512],
	"plant": ["shrub_03", "", [1500, 420], 512],
}

func _init() -> void:
	var src := ProjectSettings.globalize_path("res://").path_join("../art_src/models").simplify_path()
	for k: String in JOBS:
		var j: Array = JOBS[k]
		var dir := src.path_join(j[0])
		var doc := GLTFDocument.new()
		var st := GLTFState.new()
		var file := ""
		for f in DirAccess.get_files_at(dir):
			if f.ends_with(".gltf"):
				file = dir.path_join(f)
		if doc.append_from_file(file, st) != OK:
			print("读不了 ", file)
			continue
		var root := doc.generate_scene(st)
		var parts := {}
		_walk(root, Transform3D.IDENTITY, j[1], parts)
		for lod in (j[2] as Array).size():
			var out := ArrayMesh.new()
			var total := 0
			var sum := 0
			for m: int in parts:
				sum += (parts[m][Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
			for m: int in parts:
				var a: Array = parts[m]
				var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
				var want := int(float(j[2][lod]) * (idx.size() / 3) / sum)
				var im := ImporterMesh.new()
				im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a)
				im.generate_lods(60.0, 60.0, [])
				var best := idx
				for l in im.get_surface_lod_count(0):
					var li := im.get_surface_lod_indices(0, l)
					best = li
					if li.size() / 3 <= want:
						break
				var c := _compact(a, best)
				total += best.size() / 3
				out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, c)
			ResourceSaver.save(out, "res://assets/props/%s_%d.res" % [k, lod], ResourceSaver.FLAG_COMPRESS)
			print(k, " LOD", lod, " ", sum, " -> ", total, " 面  表面", out.get_surface_count(), " 盒 ", out.get_aabb())
		# 贴图
		var seen := {}
		for m: int in parts:
			for t in ["diff", "nor_gl", "arm"]:
				for f in DirAccess.get_files_at(dir.path_join("textures")):
					if f.contains("_" + t + "_") and not f.contains("rust") and not f.contains("graffiti") and not (j[0] == "exterior_aircon_unit" and f.contains("_02_" + t)) and not seen.has(t + str(m)):
						if j[0] == "outdoor_table_chair_set_01" and (("chair" if m == 0 else "table") + "_" + t) not in f:
							continue
						seen[t + str(m)] = 1
						var img := Image.load_from_file(dir.path_join("textures").path_join(f))
						img.resize(j[3], j[3], Image.INTERPOLATE_LANCZOS)
						var suf: String = {"diff": "c", "nor_gl": "n", "arm": "r"}[t]
						var p := "res://assets/props/%s%s_%s" % [k, "" if parts.size() < 2 or k == "covercar" else str(m), suf]
						if img.detect_alpha() != Image.ALPHA_NONE:
							img.save_png(p + ".png")
						else:
							img.save_jpg(p + ".jpg", 0.9)
		root.free()
	quit()

func _walk(n: Node, x: Transform3D, filt: String, parts: Dictionary) -> void:
	var t := x
	if n is Node3D:
		t = x * (n as Node3D).transform
	if n is MeshInstance3D:
		var mi := n as MeshInstance3D
		var nm := String(n.name)
		if (filt == "" or nm.begins_with(filt.replace(".", "_"))) and not nm.contains("rust"):
			for s in mi.mesh.get_surface_count():
				if filt.begins_with("exterior") and s > 0:
					continue
				var a := mi.mesh.surface_get_arrays(s)
				var key := 0
				if filt == "" and String(n.name).contains("Table"):
					key = 1
				_merge(parts, key, a, t)
	for c in n.get_children():
		_walk(c, t, filt, parts)

func _merge(parts: Dictionary, key: int, a: Array, t: Transform3D) -> void:
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var nn: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	var b := t.basis.inverse().transposed()
	for i in v.size():
		v[i] = t * v[i]
		nn[i] = (b * nn[i]).normalized()
	if not parts.has(key):
		var r := []
		r.resize(Mesh.ARRAY_MAX)
		r[Mesh.ARRAY_VERTEX] = v
		r[Mesh.ARRAY_NORMAL] = nn
		r[Mesh.ARRAY_TEX_UV] = a[Mesh.ARRAY_TEX_UV]
		r[Mesh.ARRAY_INDEX] = a[Mesh.ARRAY_INDEX]
		parts[key] = r
		return
	var q: Array = parts[key]
	var off := (q[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var vv: PackedVector3Array = q[Mesh.ARRAY_VERTEX]
	vv.append_array(v)
	q[Mesh.ARRAY_VERTEX] = vv
	var n2: PackedVector3Array = q[Mesh.ARRAY_NORMAL]
	n2.append_array(nn)
	q[Mesh.ARRAY_NORMAL] = n2
	var u2: PackedVector2Array = q[Mesh.ARRAY_TEX_UV]
	u2.append_array(a[Mesh.ARRAY_TEX_UV])
	q[Mesh.ARRAY_TEX_UV] = u2
	var i2: PackedInt32Array = q[Mesh.ARRAY_INDEX]
	for i: int in a[Mesh.ARRAY_INDEX]:
		i2.append(i + off)
	q[Mesh.ARRAY_INDEX] = i2

func _compact(a: Array, idx: PackedInt32Array) -> Array:
	var mp := {}
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in idx:
		if not mp.has(i):
			mp[i] = mp.size()
			st.set_uv(a[Mesh.ARRAY_TEX_UV][i])
			st.set_normal(a[Mesh.ARRAY_NORMAL][i])
			st.add_vertex(a[Mesh.ARRAY_VERTEX][i])
	for i in idx:
		st.add_index(mp[i])
	st.generate_tangents()
	return st.commit_to_arrays()
