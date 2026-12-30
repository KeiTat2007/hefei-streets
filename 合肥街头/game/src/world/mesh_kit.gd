class_name MeshKit
extends RefCounted
## 把大量小面片按"区块 + 材质"合并成少量网格。

const CHUNK := 96.0

## flat 材质把粗糙度放在顶点色的 a 里，小于 0.42 当金属
static func fc(col: Color, uv2: Vector2) -> Color:
	return Color(col.r, col.g, col.b, minf(uv2.x, 0.40) if uv2.y > 0.45 else maxf(uv2.x, 0.43))

class Bin:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var t := PackedFloat32Array()
	var c := PackedColorArray()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var i := PackedInt32Array()

var bins := {}
var layer := ""                ## 不同图层可以有不同的可见距离

func bin(mat: String, p: Vector3) -> Bin:
	var k := "%s|%s|%d|%d" % [layer, mat, floori(p.x / CHUNK), floori(p.z / CHUNK)]
	var b: Bin = bins.get(k)
	if b == null:
		b = Bin.new()
		bins[k] = b
	return b

## o 左下角，u 向右，v 向上（从正面看）。法线 = u × v
func face(mat: String, o: Vector3, u: Vector3, v: Vector3, uv0: Vector2, uv1: Vector2, col := Color.WHITE, uv2 := Vector2(0.8, 0.0)) -> void:
	var b := bin(mat, o + (u + v) * 0.5)
	var s := b.v.size()
	var nn := u.cross(v).normalized()
	var tt := u.normalized()
	b.v.append(o); b.v.append(o + v); b.v.append(o + u + v); b.v.append(o + u)
	b.uv.append(uv0); b.uv.append(Vector2(uv0.x, uv1.y)); b.uv.append(uv1); b.uv.append(Vector2(uv1.x, uv0.y))
	for k in 4:
		b.n.append(nn)
		b.c.append(fc(col, uv2))
		b.uv2.append(uv2)
		b.t.append(tt.x); b.t.append(tt.y); b.t.append(tt.z); b.t.append(1.0)
	b.i.append(s); b.i.append(s + 1); b.i.append(s + 2)
	b.i.append(s); b.i.append(s + 2); b.i.append(s + 3)

## 水平面，UV 用世界坐标，单位米
func floor_rect(mat: String, r: Rect2, y: float, col := Color.WHITE, uv2 := Vector2(0.8, 0.0)) -> void:
	face(mat, Vector3(r.position.x, y, r.end.y), Vector3(r.size.x, 0, 0), Vector3(0, 0, -r.size.y),
		Vector2(r.position.x, r.end.y), Vector2(r.end.x, r.position.y), col, uv2)

func ceil_rect(mat: String, r: Rect2, y: float, col := Color.WHITE, uv2 := Vector2(0.8, 0.0)) -> void:
	face(mat, Vector3(r.position.x, y, r.position.y), Vector3(r.size.x, 0, 0), Vector3(0, 0, r.size.y), r.position, r.end, col, uv2)

## 竖墙，从正面看 a 在左 b 在右
func wall(mat: String, a: Vector2, b: Vector2, y0: float, y1: float, col := Color.WHITE, uv2 := Vector2(0.8, 0.0), up := false) -> void:
	var l := a.distance_to(b)
	var v0 := y0 if up else -y0
	var v1 := y1 if up else -y1
	face(mat, Vector3(a.x, y0, a.y), Vector3(b.x - a.x, 0, b.y - a.y), Vector3(0, y1 - y0, 0), Vector2(0, v0), Vector2(l, v1), col, uv2)

## 轴对齐盒子。faces 可去掉看不见的面：n s e w t b
func box(mat: String, lo: Vector3, hi: Vector3, col := Color.WHITE, uv2 := Vector2(0.8, 0.0), faces := "nsewt", up := false) -> void:
	if faces.contains("n"): wall(mat, Vector2(hi.x, lo.z), Vector2(lo.x, lo.z), lo.y, hi.y, col, uv2, up)
	if faces.contains("s"): wall(mat, Vector2(lo.x, hi.z), Vector2(hi.x, hi.z), lo.y, hi.y, col, uv2, up)
	if faces.contains("e"): wall(mat, Vector2(hi.x, hi.z), Vector2(hi.x, lo.z), lo.y, hi.y, col, uv2, up)
	if faces.contains("w"): wall(mat, Vector2(lo.x, lo.z), Vector2(lo.x, hi.z), lo.y, hi.y, col, uv2, up)
	var r := Rect2(lo.x, lo.z, hi.x - lo.x, hi.z - lo.z)
	if faces.contains("t"): floor_rect(mat, r, hi.y, col, uv2)
	if faces.contains("b"): ceil_rect(mat, r, lo.y, col, uv2)

## 任意朝向的盒子
func obox(mat: String, x: Transform3D, size: Vector3, col := Color.WHITE, uv2 := Vector2(0.8, 0.0)) -> void:
	var h := size * 0.5
	var b := x.basis
	for d: Array in [[b.x, b.y, b.z, h.x, h.y, h.z], [-b.x, b.y, -b.z, h.x, h.y, h.z], [-b.z, b.y, b.x, h.z, h.y, h.x], [b.z, b.y, -b.x, h.z, h.y, h.x], [b.x, -b.z, b.y, h.x, h.z, h.y], [b.x, b.z, -b.y, h.x, h.z, h.y]]:
		var u: Vector3 = d[0]
		var v: Vector3 = d[1]
		var n: Vector3 = d[2]
		face(mat, x.origin + n * d[5] - u * d[3] - v * d[4], u * d[3] * 2.0, v * d[4] * 2.0, Vector2.ZERO, Vector2(d[3], -d[4]) * 2.0, col, uv2)

## 圆柱或圆台
func tube(mat: String, a: Vector3, b: Vector3, ra: float, rb: float, sides := 8, col := Color.WHITE, uv2 := Vector2(0.8, 0.0), cap := false) -> void:
	var d := (b - a).normalized()
	var x := d.cross(Vector3.FORWARD if absf(d.z) < 0.9 else Vector3.RIGHT).normalized()
	var z := x.cross(d).normalized()
	var q := bin(mat, (a + b) * 0.5)
	var s := q.v.size()
	var l := a.distance_to(b)
	for k in sides + 1:
		var an := TAU * k / sides
		var n := x * cos(an) + z * sin(an)
		var tg := (z * cos(an) - x * sin(an))
		for e in 2:
			q.v.append((b + n * rb) if e == 1 else (a + n * ra))
			q.n.append(n)
			q.c.append(fc(col, uv2))
			q.uv.append(Vector2(TAU * ra * k / sides, -l * e))
			q.uv2.append(uv2)
			q.t.append(tg.x); q.t.append(tg.y); q.t.append(tg.z); q.t.append(1.0)
	for k in sides:
		var i := s + k * 2
		q.i.append_array(PackedInt32Array([i, i + 2, i + 1, i + 1, i + 2, i + 3]))
	if cap:
		var c0 := q.v.size()
		q.v.append(b); q.n.append(d); q.c.append(fc(col, uv2)); q.uv.append(Vector2.ZERO); q.uv2.append(uv2)
		q.t.append_array(PackedFloat32Array([1, 0, 0, 1]))
		for k in sides + 1:
			var an := TAU * k / sides
			q.v.append(b + (x * cos(an) + z * sin(an)) * rb); q.n.append(d); q.c.append(fc(col, uv2)); q.uv.append(Vector2(cos(an), sin(an)) * rb); q.uv2.append(uv2)
			q.t.append_array(PackedFloat32Array([1, 0, 0, 1]))
		for k in sides:
			q.i.append_array(PackedInt32Array([c0, c0 + 1 + k, c0 + 2 + k]))

## 把一圈圈轮廓点连成光滑外壳。rings[i] 为首尾不重复的闭合点列，方向从 +轴 看逆时针
func loft(mat: String, rings: Array, col := Color.WHITE, uv2 := Vector2(0.4, 0.0), caps := true) -> void:
	var q := bin(mat, rings[0][0])
	var s := q.v.size()
	var n := rings.size()
	var m: int = rings[0].size()
	var mid := []
	for r: PackedVector3Array in rings:
		var c := Vector3.ZERO
		for p in r:
			c += p
		mid.append(c / m)
	for i in n:
		for j in m + 1:
			var p: Vector3 = rings[i][j % m]
			var du: Vector3 = rings[mini(i + 1, n - 1)][j % m] - rings[maxi(i - 1, 0)][j % m]
			var dv: Vector3 = rings[i][(j + 1) % m] - rings[i][(j + m - 1) % m]
			var nn := du.cross(dv).normalized()
			if nn.dot(p - mid[i]) < 0.0:
				nn = -nn
			q.v.append(p); q.n.append(nn); q.c.append(fc(col, uv2)); q.uv.append(Vector2(j, i)); q.uv2.append(uv2)
			q.t.append_array(PackedFloat32Array([1, 0, 0, 1]))
	for i in n - 1:
		for j in m:
			var a := s + i * (m + 1) + j
			var b := a + m + 1
			for t: Array in [[a, a + 1, b], [a + 1, b + 1, b]]:
				var k: Vector3 = (q.v[t[2]] - q.v[t[0]]).cross(q.v[t[1]] - q.v[t[0]])
				if k.dot(q.n[t[0]] + q.n[t[1]] + q.n[t[2]]) < 0.0:
					t = [t[0], t[2], t[1]]
				q.i.append_array(PackedInt32Array(t))
	if caps:
		for e in [0, n - 1]:
			var d: Vector3 = (mid[0] - mid[1] if e == 0 else mid[n - 1] - mid[n - 2]).normalized()
			var c0 := q.v.size()
			q.v.append(mid[e]); q.n.append(d); q.c.append(fc(col, uv2)); q.uv.append(Vector2.ZERO); q.uv2.append(uv2); q.t.append_array(PackedFloat32Array([1, 0, 0, 1]))
			for j in m:
				q.v.append(rings[e][j]); q.n.append(d); q.c.append(fc(col, uv2)); q.uv.append(Vector2.ZERO); q.uv2.append(uv2); q.t.append_array(PackedFloat32Array([1, 0, 0, 1]))
			for j in m:
				var a := c0 + 1 + j
				var b := c0 + 1 + (j + 1) % m
				var k: Vector3 = (q.v[b] - q.v[c0]).cross(q.v[a] - q.v[c0])
				q.i.append_array(PackedInt32Array([c0, a, b] if k.dot(d) > 0.0 else [c0, b, a]))

## 圆角矩形截面：中心 c，横向 x 半宽 a，纵向 y 半高 b
static func rr(c: Vector3, x: Vector3, y: Vector3, a: float, b: float, n := 10, e := 0.55) -> PackedVector3Array:
	var out := PackedVector3Array()
	for i in n:
		var t := TAU * (i + 0.5) / n
		out.append(c + x * a * signf(cos(t)) * pow(absf(cos(t)), e) + y * b * signf(sin(t)) * pow(absf(sin(t)), e))
	return out

func to_mesh(b: Bin, mat: Material, mesh: ArrayMesh = null) -> ArrayMesh:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = b.v
	a[Mesh.ARRAY_NORMAL] = b.n
	a[Mesh.ARRAY_TANGENT] = b.t
	a[Mesh.ARRAY_COLOR] = b.c
	a[Mesh.ARRAY_TEX_UV] = b.uv
	a[Mesh.ARRAY_TEX_UV2] = b.uv2
	a[Mesh.ARRAY_INDEX] = b.i
	if mesh == null:
		mesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	mesh.surface_set_material(mesh.get_surface_count() - 1, mat)
	return mesh

## 整体合成一个多材质网格，用于车、树这类可复用物件
func single(mats: Dictionary) -> ArrayMesh:
	var by := {}
	for k: String in bins:
		var m := k.get_slice("|", 1)
		var b: Bin = bins[k]
		if not by.has(m):
			by[m] = b
			continue
		var d: Bin = by[m]
		var s := d.v.size()
		d.v.append_array(b.v); d.n.append_array(b.n); d.t.append_array(b.t); d.c.append_array(b.c)
		d.uv.append_array(b.uv); d.uv2.append_array(b.uv2)
		for i in b.i:
			d.i.append(i + s)
	var mesh: ArrayMesh = null
	for m: String in by:
		mesh = to_mesh(by[m], mats[m], mesh)
	return mesh

func commit(parent: Node3D, mats: Dictionary, ranges := {}, no_shadow := []) -> void:
	for k: String in bins:
		var b: Bin = bins[k]
		var mat := k.get_slice("|", 1)
		var mi := MeshInstance3D.new()
		mi.mesh = to_mesh(b, mats[mat])
		var lay := k.get_slice("|", 0)
		if ranges.has(lay):
			mi.visibility_range_end = ranges[lay] + CHUNK * 0.7
		if mat in no_shadow or lay == "far":
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(mi)
	bins.clear()
