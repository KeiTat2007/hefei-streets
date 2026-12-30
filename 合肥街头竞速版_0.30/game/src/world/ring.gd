class_name Ring
extends RefCounted
## 地图外一圈的远景：地面、路、楼和树团。走不到、没有碰撞、不投影子，只为路口和高处望出去不是一片白。
## 数据 res://data/ring.json 由 tools/map/ring_fit.py 从卫星图量出来（楼高是估的）。

const OUT := Rect2(-1850, -990, 3420, 2430)
const SECT := 420.0
var sect := {}
var near: Array = []
var rs := RandomNumberGenerator.new()

static func build(root: Node3D) -> void:
	var f := FileAccess.open("res://data/ring.json", FileAccess.READ)
	if f == null:
		return
	var d: Dictionary = JSON.parse_string(f.get_as_text())
	var r := Ring.new()
	r.rs.seed = 11
	r._ground()
	r._roads(d.road)
	r._houses(d.b)
	r._hang(root)
	if Scatter.defs.has("t_camphor0"):
		r._near(root)

## 地面高度：贴着地图边，往外慢慢变平
static func gy(x: float, z: float) -> float:
	var q := MapData.FULL
	var cx := clampf(x, q.position.x + 1.0, q.end.x - 1.0)
	var cz := clampf(z, q.position.y + 1.0, q.end.y - 1.0)
	var y := MapData.H(cx, cz)
	return lerpf(y, 6.0, smoothstep(60.0, 420.0, Vector2(x - cx, z - cz).length())) if not q.has_point(Vector2(x, z)) else y

func _st(x: float, z: float) -> SurfaceTool:
	var k := Vector2i(floori(x / SECT), floori(z / SECT))
	if not sect.has(k):
		var s := SurfaceTool.new()
		s.begin(Mesh.PRIMITIVE_TRIANGLES)
		sect[k] = s
	return sect[k]

func _quad(s: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, n: Vector3, col: Color, wall := 0.0, seed_ := 0.0, w := 0.0, h := 0.0) -> void:
	var p := [a, b, c, a, c, d]
	var u := [Vector2(0, 0), Vector2(w, 0), Vector2(w, h), Vector2(0, 0), Vector2(w, h), Vector2(0, h)]
	for i in 6:
		s.set_normal(n)
		s.set_color(col)
		s.set_uv(u[i])
		s.set_uv2(Vector2(wall, seed_))
		s.add_vertex(p[i])

func _ground() -> void:
	var q := MapData.FULL
	var xs := _cuts(OUT.position.x, OUT.end.x, q.position.x, q.end.x)
	var zs := _cuts(OUT.position.y, OUT.end.y, q.position.y, q.end.y)
	for i in xs.size() - 1:
		for j in zs.size() - 1:
			var m := Vector2(xs[i] + xs[i + 1], zs[j] + zs[j + 1]) * 0.5
			if q.has_point(m):
				continue
			var v := []
			for o: Array in [[0, 0], [1, 0], [1, 1], [0, 1]]:
				var x: float = xs[i + o[0]]
				var z: float = zs[j + o[1]]
				v.append(Vector3(x, gy(x, z) - 0.3, z))
			_quad(_st(m.x, m.y), v[0], v[1], v[2], v[3], Vector3.UP, Color(0.31, 0.35, 0.22).lerp(Color(0.40, 0.39, 0.35), rs.randf()).srgb_to_linear())

func _cuts(a: float, b: float, lo: float, hi: float) -> PackedFloat32Array:
	var o := PackedFloat32Array()
	for s: Array in [[a, lo], [lo, hi], [hi, b]]:
		var n := maxi(1, ceili((s[1] - s[0]) / 48.0))
		for i in n:
			o.append(lerpf(s[0], s[1], float(i) / n))
	o.append(b)
	return o

func _out(p: Vector2, m: float) -> bool:
	return OUT.has_point(p) and not MapData.FULL.grow(m).has_point(p)

func _roads(roads: Array) -> void:
	for r: Array in roads:
		var w: float = r[0]
		var acc := 0.0
		for i in (r[1] as Array).size() - 1:
			var a := Vector2(r[1][i][0], r[1][i][1])
			var b := Vector2(r[1][i + 1][0], r[1][i + 1][1])
			var l := a.distance_to(b)
			var n := maxi(1, ceili(l / 24.0))
			var t := (b - a) / maxf(l, 0.01)
			var e := Vector2(-t.y, t.x) * w * 0.5
			for j in n:
				var p := a.lerp(b, float(j) / n)
				var q := a.lerp(b, float(j + 1) / n)
				if not _out((p + q) * 0.5, 2.0):
					continue
				var v := []
				for c: Vector2 in [p - e, q - e, q + e, p + e]:
					v.append(Vector3(c.x, gy(c.x, c.y) - 0.05, c.y))
				_quad(_st(p.x, p.y), v[0], v[1], v[2], v[3], Vector3.UP, Color(0.27, 0.27, 0.28).srgb_to_linear())
			acc += l
			while acc > 11.0:
				acc -= 11.0
				var c := b - t * acc
				for sd: float in [-1.0, 1.0]:
					var o := c + e * sd * 1.0 + e.normalized() * sd * 3.5
					if _out(o, 6.0):
						_tree(o, rs.randf_range(6.5, 9.0))

func _tree(p: Vector2, h: float) -> void:
	if not _out(p, 170.0):                     # 靠近地图边的用游戏里树的最远一级，只要树冠
		near.append([p, h])
		return
	var y := gy(p.x, p.y)
	var r := h * rs.randf_range(0.40, 0.50)
	var col := Color(0.12, 0.19, 0.07).lerp(Color(0.20, 0.27, 0.10), rs.randf())
	var s := _st(p.x, p.y)
	var a0 := rs.randf() * TAU
	var v := [[], [], []]                      # 五边、两圈，一棵 20 个面：这么远只看得出一团
	for i in 5:
		for j in 3:
			var a := a0 + TAU * (i + 0.5 * (j % 2)) / 5.0
			var q: float = r * [0.45, 1.0, 0.35][j] * rs.randf_range(0.85, 1.12)
			v[j].append(Vector3(p.x + cos(a) * q, y + h * [0.24, 0.55, 0.98][j], p.y + sin(a) * q))
	var mid := Vector3(p.x, y + h * 0.55, p.y)
	for j in 2:
		for i in 5:
			var n := (i + 1) % 5
			for k: Vector3 in [v[j][i], v[j + 1][i], v[j][n], v[j][n], v[j + 1][i], v[j + 1][n]]:
				s.set_normal((k - mid).normalized())
				s.set_color(col * [0.68, 1.05][j])
				s.set_uv(Vector2.ZERO)
				s.set_uv2(Vector2.ZERO)
				s.add_vertex(k)

func _near(root: Node3D) -> void:
	var by := {}
	for q: Array in near:
		var k := Vector2i(floori(q[0].x / SECT), floori(q[0].y / SECT))
		if not by.has(k):
			by[k] = []
		by[k].append(q)
	var src: Mesh = Scatter.defs["t_camphor0"][-1][0]
	var crown := ArrayMesh.new()
	var i := src.get_surface_count() - 1
	crown.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, src.surface_get_arrays(i))
	crown.surface_set_material(0, WorldMats.get_mat("leaf"))
	for k: Vector2i in by:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = crown
		mm.instance_count = by[k].size()
		for j in by[k].size():
			var p: Vector2 = by[k][j][0]
			var z: float = by[k][j][1] / 8.8
			mm.set_instance_transform(j, Transform3D(Basis(Vector3.UP, rs.randf() * TAU).scaled(Vector3.ONE * z), Vector3(p.x, gy(p.x, p.y) - 0.3, p.y)))
			mm.set_instance_color(j, Color(1, 1, 1) * rs.randf_range(0.8, 1.05))
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mi)

func _houses(bl: Array) -> void:
	var tone := [Color(0.72, 0.68, 0.60), Color(0.62, 0.60, 0.57), Color(0.70, 0.60, 0.50), Color(0.78, 0.76, 0.72), Color(0.58, 0.48, 0.42)]
	for b: Array in bl:
		var c := Vector2(b[0], b[1])
		var h: float = maxf(6.0, roundf(b[5] / 3.0) * 3.0)
		var u := Vector2.from_angle(deg_to_rad(b[4]))
		var v := Vector2(-u.y, u.x)
		var y := gy(c.x, c.y) - 1.0
		var s := _st(c.x, c.y)
		var sd := rs.randf()
		var col: Color = tone[rs.randi() % 5].srgb_to_linear() * rs.randf_range(0.95, 1.25)
		var p := []
		for o: Array in [[-1, -1], [1, -1], [1, 1], [-1, 1]]:
			var q: Vector2 = c + u * o[0] * b[2] * 0.5 + v * o[1] * b[3] * 0.5
			p.append(Vector3(q.x, y, q.y))
		var up := Vector3(0, h + 1.0, 0)
		for i in 4:
			var a: Vector3 = p[i]
			var e: Vector3 = p[(i + 1) % 4]
			var n2 := [-v, u, v, -u][i] as Vector2
			_quad(s, a, e, e + up, a + up, Vector3(n2.x, 0, n2.y), col, 1.0, sd, a.distance_to(e), h)
		var rc := Color(b[6][0] / 255.0, b[6][1] / 255.0, b[6][2] / 255.0).srgb_to_linear()
		_quad(s, p[0] + up, p[1] + up, p[2] + up, p[3] + up, Vector3.UP, rc)
		if b[2] * b[3] < 2600.0 and rs.randf() < 0.8:
			var o: Vector2 = c + v * (float(b[3]) * 0.5 + rs.randf_range(5.0, 9.0)) + u * rs.randf_range(-0.4, 0.4) * float(b[2])
			if _out(o, 6.0):
				_tree(o, rs.randf_range(6.0, 10.0))

func _hang(root: Node3D) -> void:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/ring.gdshader")
	for k: Vector2i in sect:
		var mi := MeshInstance3D.new()
		mi.mesh = (sect[k] as SurfaceTool).commit()
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mi)
