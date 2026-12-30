class_name Scatter
## 重复小物件：烘焙好的分块缓冲直接喂给 MultiMesh。
## LOD 在着色器里逐实例判断（材质的 lod 参数），节点范围只做粗剔除。

static var mms := {}                   ## [种类, 组号] -> [MultiMesh, ...]，撞倒一件时要把它从批量里藏起来
static var defs := {}

## defs: 键 -> [[网格, 近, 远, 投影], ...]
static func commit(parent: Node3D, dd: Dictionary) -> void:
	defs = dd
	mms = {}
	for k: String in MapData.idx.inst:
		if not defs.has(k):
			push_warning("没有实例网格 " + k)
			continue
		for gi in MapData.idx.inst[k].size():
			var g: Array = MapData.idx.inst[k][gi]
			mms[[k, gi]] = []
			var n := int(g[0])
			var buf := MapData.part([g[4], g[5]]).to_float32_array()
			var r := 0.0
			for i in n:
				r = maxf(r, Vector2(buf[i * 16 + 3], buf[i * 16 + 11]).length())
			for d: Array in defs[k]:
				var mm := MultiMesh.new()
				mm.transform_format = MultiMesh.TRANSFORM_3D
				mm.use_colors = true
				mm.mesh = d[0]
				mm.instance_count = n
				mm.buffer = buf
				mms[[k, gi]].append(mm)
				var mi := MultiMeshInstance3D.new()
				mi.multimesh = mm
				mi.position = Vector3(g[1], g[2], g[3])
				mi.visibility_range_begin = maxf(0.0, d[1] - r - 4.0)
				mi.visibility_range_end = d[2] + r + 4.0
				if not d[3]:
					mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				parent.add_child(mi)
