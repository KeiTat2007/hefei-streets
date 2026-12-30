class_name MapBuilder
extends RefCounted
## 把烘焙好的中校区装进场景：网格、碰撞、街道物件、红绿灯、灯光。

const CH := 96.0
var root: Node3D
var bodies := {}
var keep: Array = []                 ## 形状资源要有人引用，否则会被释放
var shapes := {}
var pedface := {}                    ## 行人灯位置（取整到米）-> 两片灯面，杆子倒了要跟着藏起来
var lamps := {}                      ## 路口*2+相位 -> [[红], [黄], [绿]] 灯面
var peds := {}                       ## 同上 -> [[红], [绿]] 人行灯
var via: Array = []                  ## 高架上的车 [MultiMesh, 序号, 起点, 速度, 横向]
var via_pts := PackedVector3Array()

func build(parent: Node3D, progress: Callable) -> void:
	root = parent
	var show := DisplayServer.get_name() != "headless"
	var steps := [["铺设碰撞", _collide]]
	if show:
		steps = [["铺路盖楼", _meshes], ["铺设碰撞", _collide], ["种树、摆街道设施", _props], ["装红绿灯和路灯", _signals], ["开通高架", _viaduct], ["请路人就位", Avatar.warm]]
	for s: Array in steps:
		progress.call(s[0])
		await root.get_tree().process_frame
		s[1].call()

# ---------- 静态网格 ----------
const NO_SHADOW := ["ground", "mark", "sign", "glass", "wire", "shop", "shopin", "glow_warm", "glow_white", "glow_green", "glow_amber", "inner", "signlit", "water", "pond"]
const RANGE := {"mark": 260.0, "sign": 420.0, "wire": 190.0, "glass": 260.0, "flat": 420.0, "shop": 420.0, "inner": 110.0, "signlit": 160.0, "glow_warm": 220.0, "glow_white": 220.0, "glow_green": 60.0, "water": 90.0, "pond": 520.0}

func _meshes() -> void:
	var c := Chunks.new()
	c.name = "Chunks"
	root.add_child(c)
	c.start(root)

static func hang(to: Node3D, mat: String, m: ArrayMesh) -> MeshInstance3D:
	m.surface_set_material(0, WorldMats.get_mat(mat))
	var mi := MeshInstance3D.new()
	mi.mesh = m
	if mat == "shade":                       # 地下的顶板：看不见，只挡太阳
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	elif mat in NO_SHADOW:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if RANGE.has(mat):
		mi.visibility_range_end = RANGE[mat] + CH * 0.7
	to.add_child(mi)
	return mi

# ---------- 碰撞 ----------
func _body(x: float, z: float) -> StaticBody3D:
	var k := Vector2i(floori(x / CH), floori(z / CH))
	if not bodies.has(k):
		var b := StaticBody3D.new()
		b.collision_layer = 1
		b.collision_mask = 0
		bodies[k] = b
	return bodies[k]

func _shape(key: Vector3, cyl: bool) -> Shape3D:
	var k := [key.snappedf(0.05), cyl]
	if not shapes.has(k):
		if cyl:
			var s := CylinderShape3D.new()
			s.radius = maxf(0.05, k[0].x)
			s.height = k[0].y
			shapes[k] = s
		else:
			var s := BoxShape3D.new()
			s.size = k[0].max(Vector3.ONE * 0.05)
			shapes[k] = s
	return shapes[k]

func _collide() -> void:
	for q: Array in [[MapData.idx.ground_col, false], [MapData.idx.wall_col, true]]:
		var s := ConcavePolygonShape3D.new()
		s.backface_collision = q[1]
		s.set_faces(MapData.part(q[0]).to_vector3_array())
		var b := StaticBody3D.new()
		b.collision_layer = 1
		b.collision_mask = 0
		var c := CollisionShape3D.new()
		c.shape = s
		b.add_child(c)
		root.add_child(b)
	var f := MapData.part(MapData.idx.boxes).to_float32_array()
	for i in range(0, f.size(), 7):
		if absf(f[i + 3] - 1.8) < 0.01 and absf(f[i + 4] - 1.4) < 0.01 and absf(f[i + 5] - 4.5) < 0.01:
			continue                                                 # 停着的车：撞得动，碰撞归 Knock 管
		var s := _shape(Vector3(f[i + 3], f[i + 4], f[i + 5]), false)
		PhysicsServer3D.body_add_shape(_body(f[i], f[i + 2]).get_rid(), s.get_rid(), Transform3D(Basis(Vector3.UP, -f[i + 6]), Vector3(f[i], f[i + 1], f[i + 2])))
	f = MapData.part(MapData.idx.posts).to_float32_array()
	for i in range(0, f.size(), 5):
		var s := _shape(Vector3(f[i + 3], f[i + 4], 0), true)
		PhysicsServer3D.body_add_shape(_body(f[i], f[i + 2]).get_rid(), s.get_rid(), Transform3D(Basis(), Vector3(f[i], f[i + 1] + f[i + 4] * 0.5, f[i + 2])))
	for k: Vector2i in bodies:
		root.add_child(bodies[k])

# ---------- 单件的牌子和杆子 ----------
func _pieces(q: float) -> Dictionary:
	var out := {}
	for key: String in MapData.idx.pieces:
		var m := ArrayMesh.new()
		for e: Dictionary in MapData.idx.pieces[key].parts:
			var a := []
			a.resize(Mesh.ARRAY_MAX)
			a[Mesh.ARRAY_VERTEX] = MapData.part(e.p).to_vector3_array()
			a[Mesh.ARRAY_NORMAL] = MapData.part(e.nr).to_vector3_array()
			a[Mesh.ARRAY_TEX_UV] = MapData.part(e.uv).to_vector2_array()
			a[Mesh.ARRAY_COLOR] = MapData.part(e.col).to_color_array()
			a[Mesh.ARRAY_INDEX] = MapData.part(e.i).to_int32_array()
			m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
			m.surface_set_material(m.get_surface_count() - 1, WorldMats.get_mat(e.m))
		out[key] = [[m, 0.0, 240.0 * q, true]]
	return out

# ---------- 树和物件 ----------
func _trees() -> Dictionary:
	var out := {}
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/trees.json"))
	var raw := FileAccess.get_file_as_bytes("res://data/trees.bin").decompress(int(j.raw), FileAccess.COMPRESSION_DEFLATE)
	var cut := func(r: Array) -> PackedByteArray: return raw.slice(int(r[0]), int(r[0]) + int(r[1]))
	var near: float = [34.0, 40.0, 48.0][Settings.quality]
	var mid: float = [80.0, 105.0, 130.0][Settings.quality]
	var rng := {"0": [0.0, near], "1": [near, mid], "2": [mid, 720.0]}
	for k: String in j.idx:
		var lod := k.right(1)
		var key := k.left(-2)
		var r: Array = rng[lod]
		if key == "hedge" or key == "bush" or key == "ivy":
			r = [0.0, 45.0] if lod == "0" else [45.0, 240.0]
		elif key == "t_osm0":
			r = [[0.0, 26.0], [26.0, 70.0], [70.0, 420.0]][int(lod)]
		var m := ArrayMesh.new()
		for s: Dictionary in j.idx[k]:
			var a := []
			a.resize(Mesh.ARRAY_MAX)
			a[Mesh.ARRAY_VERTEX] = cut.call(s.p).to_vector3_array()
			a[Mesh.ARRAY_NORMAL] = cut.call(s.n).to_vector3_array()
			a[Mesh.ARRAY_TEX_UV] = cut.call(s.uv).to_vector2_array()
			a[Mesh.ARRAY_TEX_UV2] = cut.call(s.uv2).to_vector2_array()
			a[Mesh.ARRAY_COLOR] = cut.call(s.c).to_color_array()
			a[Mesh.ARRAY_INDEX] = cut.call(s.i).to_int32_array()
			m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
			m.surface_set_material(m.get_surface_count() - 1, WorldMats.lod(s.m, r[0], r[1]))
		if not out.has(key):
			out[key] = []
		out[key].append([m, r[0], r[1], lod != "2"])
	return out

func _props() -> void:
	var q: float = [0.7, 1.0, 1.25][Settings.quality]
	var P := Props
	var fin := func(k: MeshKit, a: float, b: float, shadow := false) -> Array: return [Props._fin(k, a * q, b * q), a * q, b * q, shadow]
	var bk := func(key: String, lod: int, x: Transform3D, a: float, b: float, shadow := false) -> Array: return [Props.baked(key, lod, x, a * q, b * q), a * q, b * q, shadow]
	var defs := _trees()
	defs.merge(_pieces(q))
	defs.merge({
		"ac": [bk.call("ac", 0, P.sh(0.55, -0.13, 0.16, 1.1), 0, 38), fin.call(P.ac_far(), 38, 130)],
		"cage": [fin.call(P.cage(), 0, 80)],
		"rack": [fin.call(P.rack(), 0, 90)],
		"tank": [fin.call(P.tank(), 0, 330)],
		"solar": [fin.call(P.solar(true), 0, 90), fin.call(P.solar(false), 90, 330)],
		"chiller": [fin.call(P.chiller(), 0, 330)],
		"antenna": [fin.call(P.antenna(), 0, 330)],
		"awning": [fin.call(P.awning(), 0, 180, true)],
		"aboard": [fin.call(P.aboard(), 0, 70, true)],
		"crate": [bk.call("crate", 0, P.sh(), 0, 34)],
		"monobloc": [bk.call("monobloc", 0, P.sh(), 0, 45, true)],
		"carton": [bk.call("carton", 0, P.sh(), 0, 55)],
		"plantpot": [[P.plantpot(0, 60), 0.0, 60.0, true]],
		"unitdoor": [fin.call(P.unitdoor(), 0, 130)],
		"lamp": [fin.call(P.lamp(), 0, 260, true)],
		"lampb": [fin.call(P.lampb(), 0, 190, true)],
		"lampl": [fin.call(P.lampl(), 0, 190, true)],
		"lampg": [fin.call(P.lampg(), 0, 190, true)],
		"lampw": [fin.call(P.lampw(), 0, 230, true)],
		"ybar": [fin.call(P.ybar(), 0, 110, true)],
		"t_palm": [fin.call(P.palm(20, 6), 0, 45, true), fin.call(P.palm(14, 3), 45, 230)],
		"flag": [fin.call(P.flag(), 0, 150)],
		"pit": [fin.call(P.pit(), 0, 90)],
		"iron": [fin.call(P.iron(true), 0, 45, true), fin.call(P.iron(false), 45, 190)],
		"ironcy": [fin.call(P.iron(true, true), 0, 45, true), fin.call(P.iron(false, true), 45, 190)],
		"blue": [fin.call(P.guard(true), 0, 45, true), fin.call(P.guard(false), 45, 210)],
		"net": [fin.call(P.net(), 0, 220)],
		"scooter": [[P.ebike("near", 0, 13 * q), 0, 13 * q, true], [P.ebike("mid", 13 * q, 38 * q), 13 * q, 38 * q, true], [P.ebike("far", 38 * q, 130 * q), 38 * q, 130 * q, false]],
		"bike": [fin.call(P.bike(true), 0, 26, true), fin.call(P.bike(false), 26, 95)],
		"bin": [fin.call(P.bin(), 0, 110, true)],
		"ubox1": [bk.call("ubox1", 0, P.sh(), 0, 110, true)],
		"ubox2": [bk.call("ubox2", 0, P.sh(), 0, 110, true)],
		"pbox": [bk.call("pbox", 0, P.sh(0, 1.25, 0.05), 0, 60)],
		"manhole": [bk.call("manhole", 0, P.sh(0, -0.028), 0, 60)],
		"bench": [fin.call(P.bench(), 0, 90, true)],
		"benchk": [fin.call(P.bench(), 0, 90, true)],
		"pedsig": [fin.call(P.pedsig(), 0, 230, true)],
		"litter": [fin.call(P.litter(), 0, 34)],
		"cone": [fin.call(P.cone(), 0, 100, true)],
		"bollard": [fin.call(P.bollard(), 0, 120, true)],
		"signp": [fin.call(P.signp(), 0, 170, true)],
		"signr": [fin.call(P.signp(true), 0, 170, true)],
		"table": [fin.call(P.table_set(), 0, 70)],
		"bed": [fin.call(Indoor.bed(), 0, 42)],
		"desk2": [fin.call(Indoor.desk2(), 0, 42)],
		"labbench": [fin.call(Indoor.labbench(), 0, 45)],
		"shelfb": [fin.call(Indoor.shelfb(), 0, 48)],
		"locker": [fin.call(Indoor.locker(), 0, 60)],
		"washer": [fin.call(Indoor.washer(), 0, 50)],
		"vend": [fin.call(Indoor.vend(), 0, 80)],
		"sofa": [fin.call(Indoor.sofa(), 0, 60)],
		"pingpong": [fin.call(Indoor.pingpong(), 0, 70)],
		"tread": [fin.call(Indoor.tread(), 0, 55)],
		"wrack": [fin.call(Indoor.wrack(), 0, 55)],
		"lectern": [fin.call(Indoor.lectern(), 0, 40)],
		"wtable": [fin.call(Indoor.wtable(), 0, 55)],
		"office": [fin.call(Indoor.office(), 0, 42)],
		"piano": [fin.call(Indoor.piano(), 0, 40)],
		"easel": [fin.call(Indoor.easel(), 0, 40)],
		"printer3d": [fin.call(Indoor.printer3d(), 0, 40)],
		"xshelf": [fin.call(Indoor.xshelf(), 0, 60)],
		"seat": [fin.call(Indoor.seat(), 0, 75)],
		"msofa": [fin.call(Indoor.msofa(), 0, 60)],
		"pouf": [fin.call(Indoor.pouf(), 0, 45)],
		"barstool": [fin.call(Indoor.barstool(), 0, 45)],
		"rtable": [fin.call(Indoor.rtable(), 0, 50)],
		"spin": [fin.call(Indoor.spin(), 0, 50)],
		"rower": [fin.call(Indoor.rower(), 0, 50)],
		"hoop": [fin.call(Indoor.hoop(), 0, 110)],
		"col": [fin.call(Indoor.col(), 0, 240, true)],
		"tyre": [fin.call(P.tyre(), 0, 60)],
		"epole": [fin.call(P.epole(), 0, 260, true)],
		"wbar": [fin.call(P.wbar(), 0, 260, true)],
	})
	for i in 3:
		var kd: String = ["sedan", "suv", "hatch"][i]
		defs["pcar%d" % i] = [[CarModel.parked_mesh(kd), 0.0, 60.0, true], [CarModel.parked_mesh(kd), 60.0, 330.0, false]]
	Scatter.commit(root, defs)

# ---------- 红绿灯、灯光 ----------
func _disc(r: float) -> CylinderMesh:
	var q := CylinderMesh.new()
	q.top_radius = r
	q.bottom_radius = r
	q.height = 0.03
	q.radial_segments = 14
	q.rings = 0
	return q

func _lamp(m: Mesh, x: Transform3D) -> MeshInstance3D:
	var l := MeshInstance3D.new()
	l.mesh = m
	l.transform = x * Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3.ZERO)
	l.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	l.visibility_range_end = 230.0
	root.add_child(l)
	return l

func _signals() -> void:
	var k := MeshKit.new()
	var big := _disc(0.17)
	var small := _disc(0.09)
	var c := Color(0.62, 0.64, 0.66)
	var blk := Color(0.02, 0.02, 0.022)
	for s: Dictionary in MapData.logic.signals:
		var key := int(s.j) * 2 + int(s.ph)
		if not lamps.has(key):
			lamps[key] = [[], [], []]
		var p := Vector3(s.p[0], s.y, s.p[1])
		var n := Vector3(s.n[0], 0, s.n[1])
		var f := Vector3(s.f[0], 0, s.f[1]).normalized()
		k.tube("flat", p, p + Vector3(0, 0.4, 0), 0.20, 0.18, 10, c, Vector2(0.5, 0.2))
		k.tube("flat", p, p + Vector3(0, 6.6, 0), 0.14, 0.10, 10, c, Vector2(0.5, 0.2))
		k.tube("flat", p + Vector3(0, 6.3, 0), p + n * s.arm + Vector3(0, 6.5, 0), 0.085, 0.055, 8, c, Vector2(0.5, 0.2))
		var b := Basis(Vector3.UP.cross(f), Vector3.UP, f)
		for q: Array in [[1.0, 6.45], [0.5, 6.4], [0.0, 3.3]]:
			var o: Vector3 = p + n * float(s.arm) * float(q[0]) + Vector3(0, q[1], 0) + f * (0.16 if q[0] > 0.0 else 0.24)
			var hz: bool = q[0] > 0.0
			k.obox("flat", Transform3D(b, o), Vector3(1.42, 0.50, 0.22) if hz else Vector3(0.42, 1.2, 0.2), blk, Vector2(0.6, 0))
			if hz:
				k.obox("flat", Transform3D(b, o - f * 0.12), Vector3(1.66, 0.72, 0.02), blk, Vector2(0.7, 0))
			for i in 3:
				var at: Vector3 = o + b * (Vector3(-0.44 + i * 0.44, 0, 0.12) if hz else Vector3(0, 0.38 - i * 0.38, 0.11))
				lamps[key][i].append(_lamp(big if hz else _disc(0.14), Transform3D(b, at)))
				if hz:
					k.tube("flat", at + Vector3(0, 0, 0), at + f * 0.16, 0.20, 0.20, 10, blk, Vector2(0.7, 0))
	for q: Dictionary in MapData.logic.cross:
		if int(q.j) < 0:
			continue
		var key := int(q.j) * 2 + int(q.ph)
		if not peds.has(key):
			peds[key] = [[], []]
		var a := Vector2(q.a[0], q.a[1])
		var z := Vector2(q.b[0], q.b[1])
		var d := (z - a).normalized()
		for e: Array in [[q.p[0], d], [q.p[1], -d]]:
			if e[0].is_empty():                                  # 两段斑马线中间，没有地方立杆
				continue
			var g := Vector2(e[0][0], e[0][1])
			var p := MapData.at(g.x, g.y)
			var f := Vector3(e[1].x, 0, e[1].y)
			var b := Basis(Vector3.UP.cross(f), Vector3.UP, f)
			var o := p + Vector3(0, 2.62, 0) + f * 0.12
			var two := []
			for i in 2:
				two.append(_lamp(small, Transform3D(b, o + b * Vector3(0, 0.14 - i * 0.28, 0.085))))
				peds[key][i].append(two[i])
			pedface[Vector2i(roundi(g.x), roundi(g.y))] = two
	k.commit(root, WorldMats.all(["flat"]), {"": 260.0})
	for l: Array in MapData.logic.lights:
		var o := OmniLight3D.new()
		o.position = Vector3(l[0], l[1], l[2])
		o.omni_range = l[3] + 2.0
		o.light_energy = l[4] * 1.5
		o.light_color = Color(1.0, 0.86, 0.68) if l[5] < 0.5 else Color(0.95, 0.97, 1.0)
		o.light_specular = 0.3
		o.omni_attenuation = 1.1
		o.distance_fade_enabled = true
		o.distance_fade_begin = 70.0
		o.distance_fade_length = 20.0
		root.add_child(o)

func _glow(m: MeshInstance3D, n: String) -> void:
	var mat := WorldMats.get_mat(n)
	if m.material_override != mat:
		m.material_override = mat

## 按世界时钟刷新灯色；人行灯快结束时绿灯闪
func update_signals(t: float) -> void:
	for k: int in lamps:
		var st := MapData.signal_state(t, k >> 1, k & 1)
		for i in 3:
			for m: MeshInstance3D in lamps[k][i]:
				_glow(m, ["glow_red", "glow_amber", "glow_green"][i] if [2, 1, 0][i] == st else "lamp_off")
	for k: int in peds:
		var go := MapData.walk_ok(t, k)
		var tail := not go and MapData.walk_ok(t - 8.0, k)
		for m: MeshInstance3D in peds[k][0]:
			_glow(m, "lamp_off" if go or tail else "glow_red")
		for m: MeshInstance3D in peds[k][1]:
			_glow(m, "glow_green" if go or (tail and fmod(t, 0.8) < 0.4) else "lamp_off")

# ---------- 高架上的车流，只有画面 ----------
func _viaduct() -> void:
	Ring.build(root)
	for q: Array in MapData.logic.viad:
		via_pts.append(Vector3(q[0], q[1], q[2]))
	var rs := RandomNumberGenerator.new()
	rs.seed = 5
	for i in 3:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = CarModel.parked_mesh(["sedan", "suv", "van"][i])
		mm.instance_count = 9
		for j in 9:
			var c: Color = [Color(0.86, 0.86, 0.85), Color(0.05, 0.05, 0.06), Color(0.45, 0.46, 0.48), Color(0.40, 0.05, 0.05), Color(0.10, 0.16, 0.32)][rs.randi() % 5]
			mm.set_instance_color(j, c)
			var fwd := (i + j) % 2 == 0
			via.append([mm, j, rs.randf() * (via_pts.size() - 2), rs.randf_range(1.9, 2.9) * (1.0 if fwd else -1.0), (3.6 + 3.6 * (j % 2)) * (1.0 if fwd else -1.0)])
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.custom_aabb = AABB(Vector3(60, 0, -432), Vector3(620, 40, 1304))
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mi)
	update_ambient(0.0)

func update_ambient(t: float) -> void:
	var n := via_pts.size() - 1
	for v: Array in via:
		var s := fposmod(float(v[2]) + float(v[3]) * t, float(n))
		var i := int(s)
		var a := via_pts[i]
		var b := via_pts[i + 1]
		var d := (b - a).normalized()
		var r := Vector3(-d.z, 0, d.x).normalized()
		var fd := d * signf(v[3])
		var z := -fd
		var x := Vector3.UP.cross(z).normalized()
		(v[0] as MultiMesh).set_instance_transform(v[1], Transform3D(Basis(x, z.cross(x), z), a.lerp(b, s - i) + r * v[4] + Vector3(0, 0.03, 0)))
