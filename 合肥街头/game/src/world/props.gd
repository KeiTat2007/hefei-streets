class_name Props
## 街道小物件：下载的写实模型(已减面)加上程序搭的本地特色物件。
## 约定：局部 +Z 朝外(背墙、朝路)，原点在落地点。

const DK := Color(0.05, 0.05, 0.055)
const STEEL := Color(0.60, 0.61, 0.62)

static func _fin(k: MeshKit, a: float, b: float) -> ArrayMesh:
	var names := {}
	for q: String in k.bins:
		names[q.get_slice("|", 1)] = 1
	return k.single(WorldMats.lods(names.keys(), a, b))

## 写实模型：x 为摆正用的变换
static func baked(key: String, lod: int, x: Transform3D, a: float, b: float) -> ArrayMesh:
	var src: ArrayMesh = load("res://assets/props/%s_%d.res" % [key, lod])
	var out := ArrayMesh.new()
	for s in src.get_surface_count():
		var ar := src.surface_get_arrays(s)
		var v: PackedVector3Array = ar[Mesh.ARRAY_VERTEX]
		var n: PackedVector3Array = ar[Mesh.ARRAY_NORMAL]
		var t: PackedFloat32Array = ar[Mesh.ARRAY_TANGENT]
		var r := x.basis.orthonormalized()
		for i in v.size():
			v[i] = x * v[i]
			n[i] = r * n[i]
			var q := r * Vector3(t[i * 4], t[i * 4 + 1], t[i * 4 + 2])
			t[i * 4] = q.x; t[i * 4 + 1] = q.y; t[i * 4 + 2] = q.z
		ar[Mesh.ARRAY_VERTEX] = v
		ar[Mesh.ARRAY_NORMAL] = n
		ar[Mesh.ARRAY_TANGENT] = t
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ar)
		var nm := "p_" + key + (str(s) if src.get_surface_count() > 1 else "")
		out.surface_set_material(s, WorldMats.lod(nm, a, b))
	return out

static func sh(x := 0.0, y := 0.0, z := 0.0, s := 1.0, yaw := 0.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3.ONE * s), Vector3(x, y, z))

static func ac_far() -> MeshKit:
	var k := MeshKit.new()
	var w := Color(0.72, 0.72, 0.68)
	k.box("flat", Vector3(-0.40, 0, 0.06), Vector3(0.40, 0.52, 0.34), w, Vector2(0.6, 0.1), "sewtb")
	k.tube("flat", Vector3(-0.1, 0.27, 0.34), Vector3(-0.1, 0.27, 0.345), 0.21, 0.21, 8, Color(0.16, 0.17, 0.18), Vector2(0.7, 0.2), true)
	return k

## 防盗窗：1 米见方，摆放时拉伸
static func cage() -> MeshKit:
	var k := MeshKit.new()
	var c := Color(0.9, 0.9, 0.9)
	var u := Vector2(0.45, 0.1)
	var d := 0.46
	for i in 9:
		var x := -0.5 + i / 8.0
		k.box("flat", Vector3(x - 0.007, 0, d - 0.012), Vector3(x + 0.007, 1, d), c, u, "sew")
	for y: float in [0.0, 0.33, 0.66, 0.985]:
		k.box("flat", Vector3(-0.5, y, d - 0.016), Vector3(0.5, y + 0.016, d + 0.004), c, u, "stb")
		for x: float in [-0.5, 0.49]:
			k.box("flat", Vector3(x, y, 0), Vector3(x + 0.010, y + 0.016, d), c, u, "ewtb")
	for x: float in [-0.5, 0.493]:
		for z: float in [0.12, 0.24, 0.36]:
			k.box("flat", Vector3(x, 0, z), Vector3(x + 0.007, 1, z + 0.012), c, u, "ew")
	# 顶上的铁皮、底板和堆着的杂物
	k.box("flat", Vector3(-0.54, 1.0, 0), Vector3(0.54, 1.02, d + 0.12), Color(0.55, 0.62, 0.70), Vector2(0.5, 0), "nsewtb")
	k.box("flat", Vector3(-0.5, -0.01, 0), Vector3(0.5, 0.01, d), Color(0.42, 0.42, 0.42), u, "stb")
	k.box("flat", Vector3(-0.40, 0.01, 0.12), Vector3(-0.22, 0.17, 0.34), Color(0.52, 0.26, 0.16), Vector2(0.9, 0), "nsewt")
	k.box("flat", Vector3(-0.38, 0.17, 0.14), Vector3(-0.24, 0.34, 0.30), Color(0.12, 0.26, 0.08), Vector2(0.9, 0), "nsewt")
	k.box("flat", Vector3(0.10, 0.01, 0.10), Vector3(0.34, 0.14, 0.36), Color(0.60, 0.54, 0.42), Vector2(0.9, 0), "nsewt")
	return k

## 伸缩晾衣架和衣服
static func rack() -> MeshKit:
	var k := MeshKit.new()
	for x: float in [-0.8, 0.8]:
		k.box("flat", Vector3(x - 0.012, 0, 0), Vector3(x + 0.012, 0.024, 0.95), STEEL, Vector2(0.35, 0.8), "ewtb")
	for z: float in [0.42, 0.90]:
		k.box("flat", Vector3(-0.85, 0, z), Vector3(0.85, 0.022, z + 0.022), STEEL, Vector2(0.35, 0.8), "nstb")
	for q: Array in [[-0.62, 0.90, 0.40, 0.74, 1.0], [-0.08, 0.90, 0.46, 0.92, 0.72], [0.46, 0.90, 0.36, 0.62, 1.15], [-0.36, 0.42, 0.42, 0.80, 0.5], [0.30, 0.42, 0.5, 0.98, 0.86]]:
		var c := Color(q[4], q[4], q[4])
		k.box("flat", Vector3(q[0] - q[2] * 0.5, 0.0 - q[3], q[1]), Vector3(q[0] + q[2] * 0.5, 0.01, q[1] + 0.03), c, Vector2(0.95, 0), "nsew")
	return k

static func tank() -> MeshKit:
	var k := MeshKit.new()
	for x: float in [-0.5, 0.5]:
		for z: float in [-0.5, 0.5]:
			k.box("flat", Vector3(x - 0.04, 0, z - 0.04), Vector3(x + 0.04, 0.6, z + 0.04), Color(0.3, 0.3, 0.3))
	k.tube("flat", Vector3(0, 0.6, 0), Vector3(0, 2.3, 0), 0.78, 0.78, 14, Color(0.95, 0.95, 0.95), Vector2(0.38, 0.8))
	k.tube("flat", Vector3(0, 2.3, 0), Vector3(0, 2.62, 0), 0.78, 0.22, 14, Color(0.88, 0.88, 0.88), Vector2(0.38, 0.8), true)
	for y: float in [0.9, 1.45, 2.0]:
		k.tube("flat", Vector3(0, y, 0), Vector3(0, y + 0.06, 0), 0.80, 0.80, 14, Color(0.8, 0.8, 0.8), Vector2(0.4, 0.8))
	return k

## 屋顶太阳能热水器
static func solar(near: bool) -> MeshKit:
	var k := MeshKit.new()
	var b := Basis(Vector3.RIGHT, -0.86)
	k.obox("flat", Transform3D(b, Vector3(0, 0.72, 0.12)), Vector3(1.7, 0.05, 1.7), Color(0.55, 0.57, 0.60), Vector2(0.4, 0.6))
	if near:
		for i in 14:
			var x := -0.78 + i * 0.12
			k.tube("flat", b * Vector3(x, 0.06, 0.82) + Vector3(0, 0.72, 0.12), b * Vector3(x, 0.06, -0.80) + Vector3(0, 0.72, 0.12), 0.034, 0.034, 5, Color(0.025, 0.03, 0.06), Vector2(0.44, 0.0))
	else:
		k.obox("flat", Transform3D(b, Vector3(0, 0.75, 0.12)), Vector3(1.6, 0.05, 1.6), Color(0.03, 0.035, 0.07), Vector2(0.45, 0))
	k.tube("flat", Vector3(-0.95, 1.42, -0.52), Vector3(0.95, 1.42, -0.52), 0.23, 0.23, 12 if near else 7, Color(0.80, 0.82, 0.84), Vector2(0.35, 0.8), true)
	k.tube("flat", Vector3(0.95, 1.42, -0.52), Vector3(-0.95, 1.42, -0.52), 0.23, 0.23, 3, Color(0.80, 0.82, 0.84), Vector2(0.35, 0.8), true)
	for x: float in [-0.75, 0.75]:
		k.box("flat", Vector3(x - 0.025, 0, -0.60), Vector3(x + 0.025, 1.3, -0.55), STEEL, Vector2(0.4, 0.7))
	return k

static func chiller() -> MeshKit:
	var k := MeshKit.new()
	var c := Color(0.86, 0.86, 0.84)
	k.box("flat", Vector3(-1.1, 0.16, -0.6), Vector3(1.1, 1.5, 0.6), c, Vector2(0.6, 0.1))
	k.box("flat", Vector3(-1.0, 0.0, -0.55), Vector3(1.0, 0.16, 0.55), Color(0.3, 0.3, 0.3))
	for z: float in [-0.602, 0.602]:
		k.box("flat", Vector3(-1.02, 0.3, minf(z, z * 0.99)), Vector3(1.02, 1.2, maxf(z, z * 0.99)), Color(0.22, 0.23, 0.24), Vector2(0.8, 0), "ns")
	for x: float in [-0.52, 0.52]:
		k.tube("flat", Vector3(x, 1.5, 0), Vector3(x, 1.66, 0), 0.44, 0.44, 12, Color(0.35, 0.36, 0.37), Vector2(0.6, 0.2))
		k.tube("flat", Vector3(x, 1.6, 0), Vector3(x, 1.61, 0), 0.43, 0.43, 12, Color(0.07, 0.07, 0.07), Vector2(0.8, 0), true)
	return k

static func antenna() -> MeshKit:
	var k := MeshKit.new()
	for i in 3:
		var a := TAU * i / 3
		k.tube("flat", Vector3(cos(a) * 0.5, 0, sin(a) * 0.5), Vector3(0, 7, 0), 0.035, 0.03, 4, Color(0.75, 0.30, 0.24), Vector2(0.5, 0.2))
	for y in range(1, 6):
		k.box("flat", Vector3(-0.3, y, -0.02), Vector3(0.3, y + 0.03, 0.02), Color(0.8, 0.8, 0.8))
	for i in 3:
		var a := TAU * i / 3
		k.obox("flat", Transform3D(Basis(Vector3.UP, a), Vector3(sin(a) * 0.4, 6.2, cos(a) * 0.4)), Vector3(0.28, 1.6, 0.10), Color(0.88, 0.88, 0.88), Vector2(0.5, 0))
	return k

## 遮阳棚：1 米宽，摆放时拉伸；原点在挑出中点的上沿
static func awning() -> MeshKit:
	var k := MeshKit.new()
	var a := Vector3(0, 0.0, -0.75)
	var b := Vector3(0, -0.42, 0.75)
	for i in 8:
		var x0 := -0.5 + i / 8.0
		var x1 := x0 + 0.125
		var c := Color.WHITE if i % 2 else Color(0.62, 0.60, 0.58)
		k.face("flat", Vector3(x0, b.y, b.z), Vector3(0.125, 0, 0), Vector3(0, a.y - b.y, a.z - b.z), Vector2.ZERO, Vector2.ONE, c, Vector2(0.9, 0))
		k.face("flat", Vector3(x0, a.y - 0.01, a.z), Vector3(0.125, 0, 0), Vector3(0, b.y - a.y, b.z - a.z), Vector2.ZERO, Vector2.ONE, c * 0.55, Vector2(0.9, 0))
		k.face("flat", Vector3(x0, b.y - 0.20, b.z), Vector3(0.125, 0, 0), Vector3(0, 0.20, 0), Vector2.ZERO, Vector2.ONE, c, Vector2(0.9, 0))
	for x: float in [-0.49, 0.48]:
		k.tube("flat", Vector3(x, -0.55, -0.72), b + Vector3(x, -0.02, 0), 0.014, 0.014, 4, STEEL, Vector2(0.4, 0.7))
	return k

static func aboard() -> MeshKit:
	var k := MeshKit.new()
	for s: float in [-1.0, 1.0]:
		var b := Basis(Vector3.RIGHT, -0.20 * s)
		k.obox("flat", Transform3D(b, Vector3(0, 0.45, s * 0.12)), Vector3(0.56, 0.92, 0.03), Color(0.30, 0.20, 0.12), Vector2(0.7, 0))
		k.obox("flat", Transform3D(b, Vector3(0, 0.50, s * 0.139)), Vector3(0.48, 0.70, 0.012), Color.WHITE, Vector2(0.6, 0))
		for i in 4:
			k.obox("flat", Transform3D(b, b * Vector3(-0.02, 0.22 - i * 0.13, s * 0.012) + Vector3(0, 0.50, s * 0.139)), Vector3(0.36 - (i % 2) * 0.10, 0.045, 0.006), Color(1.6, 1.5, 1.3), Vector2(0.6, 0))
	return k

static func plantpot(a: float, b: float) -> ArrayMesh:
	var k := MeshKit.new()
	k.tube("flat", Vector3.ZERO, Vector3(0, 0.38, 0), 0.16, 0.23, 12, Color(0.40, 0.20, 0.13), Vector2(0.7, 0))
	k.tube("flat", Vector3(0, 0.33, 0), Vector3(0, 0.34, 0), 0.21, 0.21, 12, Color(0.05, 0.035, 0.025), Vector2(0.95, 0), true)
	var rs := RandomNumberGenerator.new()
	rs.seed = 3
	for i in 16:
		var d := Vector3(rs.randfn(), absf(rs.randfn()) + 0.2, rs.randfn()).normalized()
		leaf_card(k, Vector3(0, 0.55, 0) + d * Vector3(0.26, 0.42, 0.26), 0.46, d, rs.randf() * TAU, 2 + i % 4, 0.65 + d.y * 0.45, Vector3(0, 0.45, 0))
	return _fin(k, a, b)

static func leaf_card(k: MeshKit, c: Vector3, size: float, dir: Vector3, roll: float, cell: int, shade: float, center: Vector3) -> void:
	var z := dir.normalized()
	var x := z.cross(Vector3.UP if absf(z.y) < 0.9 else Vector3.RIGHT).normalized().rotated(z, roll)
	var y := z.cross(x)
	var uv := Vector2((cell % 4) * 0.25, (cell / 4) * 0.5)
	var b := k.bin("leafh", Vector3.ZERO)
	var s := b.v.size()
	for q: Vector2 in [Vector2(-1, -1), Vector2(-1, 1), Vector2(1, 1), Vector2(1, -1)]:
		var p := c + (x * q.x + y * q.y) * size * 0.5
		b.v.append(p)
		b.n.append(((p - center).normalized() + Vector3.UP * 0.35).normalized())
		b.t.append_array(PackedFloat32Array([1, 0, 0, 1]))
		b.c.append(Color.WHITE)
		b.uv.append(uv + Vector2((q.x * 0.48 + 0.5) * 0.25, (0.5 - q.y * 0.48) * 0.5))
		b.uv2.append(Vector2(shade, 0.0))
	b.i.append_array(PackedInt32Array([s, s + 1, s + 2, s, s + 2, s + 3]))

## 老小区单元门：铁门、门禁、水泥雨棚、小广告
static func unitdoor() -> MeshKit:
	var k := MeshKit.new()
	k.box("flat", Vector3(-1.05, 0, 0), Vector3(1.05, 2.5, 0.10), Color(0.42, 0.42, 0.40), Vector2(0.95, 0), "sewt")
	for x: float in [-0.76, 0.02]:
		k.box("flat", Vector3(x, 0.04, 0.10), Vector3(x + 0.74, 2.14, 0.14), Color.WHITE * 1.0, Vector2(0.5, 0.1), "sewt")
		k.box("flat", Vector3(x + 0.12, 1.2, 0.14), Vector3(x + 0.62, 1.95, 0.142), Color(0.05, 0.06, 0.07), Vector2(0.45, 0), "s")
		for i in 5:
			k.box("flat", Vector3(x + 0.18 + i * 0.09, 1.2, 0.142), Vector3(x + 0.195 + i * 0.09, 1.95, 0.155), Color(0.8, 0.8, 0.8), Vector2(0.5, 0.2), "sew")
	k.box("flat", Vector3(-0.06, 1.0, 0.14), Vector3(-0.02, 1.16, 0.19), STEEL, Vector2(0.3, 0.8))
	k.box("flat", Vector3(0.84, 1.25, 0.10), Vector3(1.0, 1.55, 0.13), Color(0.55, 0.56, 0.58), Vector2(0.4, 0.6))
	k.box("flat", Vector3(-1.3, 2.62, 0), Vector3(1.3, 2.78, 1.25), Color(0.50, 0.49, 0.47), Vector2(0.95, 0), "sewtb")
	k.box("flat", Vector3(-1.1, 0, 0.0), Vector3(1.1, 0.02, 0.9), Color(0.5, 0.49, 0.47), Vector2(0.95, 0), "sewt")
	for q: Array in [[-0.98, 1.5, 0.13], [-0.95, 1.15, 0.10], [0.86, 0.95, 0.12]]:
		k.box("flat", Vector3(q[0], q[1], 0.10), Vector3(q[0] + q[2], q[1] + 0.19, 0.103), Color(1.9, 1.8, 1.3), Vector2(0.9, 0), "s")
	return k

## 市政路灯：灯臂伸向车道
static func lamp() -> MeshKit:
	var k := MeshKit.new()
	var c := Color(0.62, 0.65, 0.68)
	k.tube("flat", Vector3.ZERO, Vector3(0, 0.55, 0), 0.15, 0.13, 10, c * 0.8, Vector2(0.5, 0.2))
	k.tube("flat", Vector3(0, 0.55, 0), Vector3(0, 8.4, 0), 0.10, 0.06, 8, c, Vector2(0.5, 0.2))
	var p := Vector3(0, 8.2, 0)
	for i in 5:
		var t := (i + 1) / 5.0
		var q := Vector3(0, 8.2 + sin(t * PI * 0.5) * 1.0, t * t * 2.1 + t * 0.3)
		k.tube("flat", p, q, 0.05, 0.045, 6, c, Vector2(0.5, 0.2))
		p = q
	k.loft("flat", [MeshKit.rr(p + Vector3(0, 0, -0.05), Vector3.RIGHT, Vector3.UP, 0.06, 0.05, 8), MeshKit.rr(p + Vector3(0, 0.01, 0.2), Vector3.RIGHT, Vector3.UP, 0.15, 0.065, 8), MeshKit.rr(p + Vector3(0, 0.0, 0.75), Vector3.RIGHT, Vector3.UP, 0.13, 0.04, 8)], c, Vector2(0.45, 0.2))
	k.ceil_rect("glow_warm", Rect2(-0.10, p.z + 0.15, 0.20, 0.5), p.y - 0.056)
	return k

## 校园里弯头的蓝色灯杆
static func lampb() -> MeshKit:
	var k := MeshKit.new()
	var c := Color(0.10, 0.22, 0.42)
	k.tube("flat", Vector3.ZERO, Vector3(0, 0.4, 0), 0.11, 0.09, 8, c, Vector2(0.5, 0.1))
	k.tube("flat", Vector3(0, 0.4, 0), Vector3(0, 4.4, 0), 0.06, 0.05, 8, c, Vector2(0.5, 0.1))
	var p := Vector3(0, 4.4, 0)
	for i in 7:
		var a := (i + 1) / 7.0 * PI * 0.86
		var q := Vector3(0, 4.4 + sin(a) * 0.75, (1.0 - cos(a)) * 0.55)
		k.tube("flat", p, q, 0.045, 0.04, 6, c, Vector2(0.5, 0.1))
		p = q
	k.tube("flat", p + Vector3(0, 0.03, 0), p - Vector3(0, 0.14, 0), 0.07, 0.24, 12, c, Vector2(0.5, 0.1))
	k.tube("glow_warm", p - Vector3(0, 0.13, 0), p - Vector3(0, 0.17, 0), 0.20, 0.16, 12, Color.WHITE, Vector2(0.5, 0), true)
	k.tube("glow_warm", p - Vector3(0, 0.139, 0), p - Vector3(0, 0.14, 0), 0.21, 0.0, 12)
	return k

## 东校区的黑杆方灯笼（全景 east_0064、east_0066、east_0086）
static func lampl() -> MeshKit:
	var k := MeshKit.new()
	var c := Color(0.035, 0.037, 0.04)
	k.tube("flat", Vector3.ZERO, Vector3(0, 0.32, 0), 0.12, 0.085, 10, c, Vector2(0.45, 0.4))
	k.tube("flat", Vector3(0, 0.32, 0), Vector3(0, 2.85, 0), 0.048, 0.038, 8, c, Vector2(0.45, 0.4))
	k.tube("flat", Vector3(0, 2.85, 0), Vector3(0, 2.93, 0), 0.05, 0.11, 6, c, Vector2(0.45, 0.4))
	k.tube("glow_warm", Vector3(0, 2.93, 0), Vector3(0, 3.24, 0), 0.10, 0.16, 6, Color.WHITE, Vector2(0.5, 0))
	for i in 6:
		var d := Vector3(cos(i * TAU / 6.0), 0, sin(i * TAU / 6.0))
		k.tube("flat", d * 0.105 + Vector3(0, 2.92, 0), d * 0.165 + Vector3(0, 3.25, 0), 0.010, 0.010, 4, c, Vector2(0.45, 0.4))
	k.tube("flat", Vector3(0, 3.24, 0), Vector3(0, 3.40, 0), 0.20, 0.04, 6, c, Vector2(0.45, 0.4))
	k.tube("flat", Vector3(0, 3.40, 0), Vector3(0, 3.48, 0), 0.02, 0.008, 6, c, Vector2(0.45, 0.4), true)
	return k

## 办公楼前的多头圆球灯（east_004）
static func lampg() -> MeshKit:
	var k := MeshKit.new()
	var c := Color(0.62, 0.60, 0.52)
	k.tube("flat", Vector3.ZERO, Vector3(0, 0.5, 0), 0.13, 0.08, 10, c, Vector2(0.5, 0.1))
	k.tube("flat", Vector3(0, 0.5, 0), Vector3(0, 4.1, 0), 0.055, 0.045, 8, c, Vector2(0.5, 0.1))
	for i in 5:
		var d := Vector3(cos(i * TAU / 4.0), 0, sin(i * TAU / 4.0)) * (0.46 if i < 4 else 0.0)
		var p := Vector3(0, 3.7 if i < 4 else 4.15, 0)
		if i < 4:
			k.tube("flat", p, p + d + Vector3(0, 0.12, 0), 0.022, 0.018, 6, c, Vector2(0.5, 0.1))
		p += d + Vector3(0, 0.12, 0)
		for q: Array in [[0.0, 0.05, 0.06, 0.13], [0.05, 0.14, 0.13, 0.155], [0.14, 0.23, 0.155, 0.12], [0.23, 0.29, 0.12, 0.02]]:
			k.tube("glow_warm", p + Vector3(0, q[0], 0), p + Vector3(0, q[1], 0), q[2], q[3], 10, Color.WHITE, Vector2(0.5, 0))
	return k

## 中校区马路边的白杆蓝座路灯，一高一低两条细弯臂（mid_001、mid_0017）
static func lampw() -> MeshKit:
	var k := MeshKit.new()
	var c := Color(0.80, 0.81, 0.82)
	k.tube("flat", Vector3.ZERO, Vector3(0, 1.25, 0), 0.105, 0.10, 10, Color(0.03, 0.14, 0.42), Vector2(0.4, 0.2))
	k.tube("flat", Vector3(0, 1.25, 0), Vector3(0, 6.6, 0), 0.085, 0.055, 8, c, Vector2(0.4, 0.2))
	for s: Array in [[1.0, 5.0, 2.1, 2.3], [-1.0, 5.0, 1.0, 1.1]]:
		var p := Vector3(0, s[1], 0)
		for i in 7:
			var t := (i + 1) / 7.0
			var q := Vector3(0, s[1] + sin(t * PI * 0.5) * s[3], s[0] * t * t * s[2])
			k.tube("flat", p, q, 0.036, 0.032, 6, c, Vector2(0.4, 0.2))
			p = q
		var z0 := minf(p.z, p.z + s[0] * 0.5)
		k.box("flat", Vector3(-0.09, p.y - 0.03, z0), Vector3(0.09, p.y + 0.04, z0 + 0.5), c, Vector2(0.4, 0.2))
		k.ceil_rect("glow_warm", Rect2(-0.07, z0 + 0.05, 0.14, 0.4), p.y - 0.035)
	return k

## 黄黑铁护栏，中间一条字牌（到处都有，east_0017、east_0076、mid_001）
static func ybar() -> MeshKit:
	var k := MeshKit.new()
	var y := Color(0.86, 0.50, 0.03)
	var b := Color(0.04, 0.04, 0.045)
	for x: float in [-0.72, 0.72]:
		k.tube("flat", Vector3(x, 0.05, 0), Vector3(x, 0.98, 0), 0.022, 0.022, 6, b, Vector2(0.5, 0.2))
		k.box("flat", Vector3(x - 0.02, 0.0, -0.22), Vector3(x + 0.02, 0.05, 0.22), b, Vector2(0.5, 0.2))
	for h: float in [0.22, 0.95]:
		for i in 6:
			k.tube("flat", Vector3(-0.72 + i * 0.24, h, 0), Vector3(-0.48 + i * 0.24, h, 0), 0.018, 0.018, 6, y if i % 2 == 0 else b, Vector2(0.5, 0.2))
	for i in 11:
		k.box("flat", Vector3(-0.63 + i * 0.12, 0.22, -0.008), Vector3(-0.605 + i * 0.12, 0.95, 0.008), y, Vector2(0.5, 0.2), "nsew")
	k.box("flat", Vector3(-0.62, 0.50, -0.014), Vector3(0.62, 0.70, 0.014), y, Vector2(0.5, 0.1))
	for i in 8:
		for s: float in [-1.0, 1.0]:
			k.box("flat", Vector3(-0.50 + i * 0.13, 0.55, s * 0.0155 - 0.001), Vector3(-0.41 + i * 0.13, 0.65, s * 0.0155 + 0.001), b, Vector2(0.6, 0.0), "ns")
	return k

## 棕榈：黑褐色带棕丝的树干，顶上一圈扇叶（east_0042、east_0086、east_0091）。全部现算，没有外部素材
static func palm(leaves: int, blades: int) -> MeshKit:
	var k := MeshKit.new()
	var rng := RandomNumberGenerator.new()
	rng.seed = 41
	var p := Vector3.ZERO
	for i in 5:
		var q := Vector3(sin(i * 0.7) * 0.05, (i + 1) * 0.62, cos(i * 1.1) * 0.05)
		k.tube("flat", p, q, 0.12 + (i % 2) * 0.015, 0.13 - (i % 2) * 0.01, 7, Color(0.085, 0.062, 0.042), Vector2(0.95, 0.0))
		p = q
	for i in leaves:
		var a := i * 2.39996
		var up := 0.95 - 1.75 * i / leaves
		var d := Vector3(cos(a) * cos(up), sin(up), sin(a) * cos(up))
		var c := p + d * 0.62
		k.tube("flat", p, c, 0.012, 0.009, 3, Color(0.13, 0.20, 0.05), Vector2(0.7, 0.0))
		var side := d.cross(Vector3.UP).normalized()
		var g := Color(0.075, 0.155, 0.035) * rng.randf_range(0.75, 1.25)
		if i > leaves - 4:
			g = Color(0.20, 0.15, 0.06)
		for j in blades:
			var t := (j / float(blades - 1) - 0.5) * 2.7
			var v := (d * cos(t) + side * sin(t)) * (0.62 - 0.10 * absf(t)) + Vector3(0, -0.16 - 0.05 * absf(t), 0)
			var w := side.rotated(d, 0.25 * (1 if j % 2 == 0 else -1)) * cos(t) - d * sin(t)
			w = w.normalized() * (0.30 if blades > 3 else 0.42) * 0.55
			k.face("flat", c - w * 0.5, w, v, Vector2.ZERO, Vector2.ONE, g, Vector2(0.62, 0.0))
			k.face("flat", c + w * 0.5, -w, v, Vector2.ZERO, Vector2.ONE, g, Vector2(0.62, 0.0))
	return k

## 灯杆上的一对国旗
static func flag() -> MeshKit:
	var k := MeshKit.new()
	var red := Color(0.72, 0.03, 0.025)
	var ye := Color(0.95, 0.72, 0.04)
	k.box("flat", Vector3(-0.14, -0.05, -0.10), Vector3(0.14, 0.05, 0.10), STEEL, Vector2(0.4, 0.6))
	for s: float in [-1.0, 1.0]:
		var d := Vector3(s * 0.62, 0.78, 0).normalized()
		var tip := Vector3(s * 0.1, 0, 0) + d * 1.25
		k.tube("flat", Vector3(s * 0.1, 0, 0), tip, 0.014, 0.012, 5, Color(0.85, 0.85, 0.85), Vector2(0.4, 0.5))
		# 旗面自然垂下一点，做两道褶
		var rows := []
		for i in 7:
			var u := i / 6.0
			var row := []
			for j in 2:
				var base := tip - d * (0.04 + j * 0.62)
				row.append(base + Vector3(s * u * 0.86, -u * 0.34 - u * u * 0.10, sin(u * 7.0) * 0.045))
			rows.append(row)
		for i in 6:
			for f: float in [0.0, 1.0]:
				var a: Vector3 = rows[i][1]
				var b: Vector3 = rows[i + 1][1]
				var c: Vector3 = rows[i][0]
				if (f == 0.0) == (s > 0):
					k.face("flat", a, b - a, c - a, Vector2.ZERO, Vector2.ONE, red, Vector2(0.9, 0))
				else:
					k.face("flat", b, a - b, rows[i + 1][0] - b, Vector2.ZERO, Vector2.ONE, red, Vector2(0.9, 0))
		var at := func(u: float, v: float, z: float) -> Vector3:
			var q: Vector3 = tip - d * (0.04 + v * 0.62)
			return q + Vector3(s * u * 0.86, -u * 0.34 - u * u * 0.10, sin(u * 7.0) * 0.045 + z)
		for st: Array in [[0.17, 0.25, 0.10], [0.34, 0.10, 0.034], [0.40, 0.21, 0.034], [0.40, 0.36, 0.034], [0.34, 0.47, 0.034]]:
			for z: float in [-0.006, 0.006]:
				var b := k.bin("flat", Vector3.ZERO)
				var c0 := b.v.size()
				var c: Vector3 = at.call(st[0], st[1], z)
				b.v.append(c)
				for i in 10:
					var r: float = st[2] * (1.0 if i % 2 == 0 else 0.40)
					b.v.append(c + Vector3(sin(TAU * i / 10.0) * r, cos(TAU * i / 10.0) * r, 0))
				for i in 11:
					b.n.append(Vector3(0, 0, signf(z))); b.c.append(Color(ye.r, ye.g, ye.b, 0.9)); b.uv.append(Vector2.ZERO); b.uv2.append(Vector2.ZERO)
					b.t.append_array(PackedFloat32Array([1, 0, 0, 1]))
				for i in 10:
					b.i.append_array(PackedInt32Array([c0, c0 + 1 + i, c0 + 1 + (i + 1) % 10] if z > 0 else [c0, c0 + 1 + (i + 1) % 10, c0 + 1 + i]))
	return k

## 树池：土、碎石边框
static func pit() -> MeshKit:
	var k := MeshKit.new()
	var c := Color(0.46, 0.45, 0.43)
	k.floor_rect("flat", Rect2(-0.56, -0.56, 1.12, 1.12), 0.012, Color(0.085, 0.062, 0.042), Vector2(0.97, 0))
	for q: Array in [[-0.66, -0.66, 1.32, 0.10], [-0.66, 0.56, 1.32, 0.10], [-0.66, -0.56, 0.10, 1.12], [0.56, -0.56, 0.10, 1.12]]:
		k.box("flat", Vector3(q[0], -0.02, q[1]), Vector3(q[0] + q[2], 0.035, q[1] + q[3]), c, Vector2(0.9, 0))
	return k

## 铁艺围栏：1 米长，摆放时拉到约 3 米
static func iron(near: bool, cy := false) -> MeshKit:
	var k := MeshKit.new()
	var c := Color(0.055, 0.065, 0.07)
	var u := Vector2(0.55, 0.1)
	var n := 21 if near else 9
	k.box("flat", Vector3(-0.5, 0, -0.13), Vector3(0.5, 0.42, 0.13), Color(0.62, 0.43, 0.17) if cy else Color(0.52, 0.50, 0.47), Vector2(0.9, 0), "nst")
	for i in n:
		var x := -0.5 + (i + 0.5) / n
		var w := 0.0032 if near else 0.006
		k.box("flat", Vector3(x - w, 0.42, -0.010), Vector3(x + w, 2.0, 0.010), c, u, "nsew" if near else "ns")
		if near:
			k.box("flat", Vector3(x - 0.006, 1.93, -0.016), Vector3(x + 0.006, 2.02, 0.016), c, u, "nsewt")
	for y: float in [0.55, 1.75]:
		k.box("flat", Vector3(-0.5, y, -0.018), Vector3(0.5, y + 0.04, 0.018), c, u, "nstb")
	k.box("flat", Vector3(-0.532, 0, -0.17), Vector3(-0.468, 2.15, 0.17), Color(0.66, 0.46, 0.18) if cy else Color(0.60, 0.57, 0.52), Vector2(0.9, 0), "nsewt")
	k.box("flat", Vector3(-0.54, 2.15, -0.20), Vector3(-0.46, 2.23, 0.20), Color(0.70, 0.52, 0.24) if cy else Color(0.50, 0.48, 0.45), Vector2(0.9, 0), "nsewtb")
	return k

## 道路中间的白色护栏
static func guard(near: bool) -> MeshKit:
	var k := MeshKit.new()
	var w := Color(0.80, 0.81, 0.81)
	var u := Vector2(0.5, 0.1)
	k.box("flat", Vector3(-0.5, 0.90, -0.025), Vector3(0.5, 0.96, 0.025), w, u, "nstb")
	k.box("flat", Vector3(-0.5, 0.20, -0.02), Vector3(0.5, 0.25, 0.02), w, u, "nstb")
	k.box("flat", Vector3(-0.5, 0.74, -0.015), Vector3(0.5, 0.78, 0.015), Color(0.10, 0.25, 0.55), u, "nstb")
	var n := 13 if near else 6
	for i in n:
		var x := -0.5 + (i + 0.5) / n
		k.box("flat", Vector3(x - 0.004, 0.25, -0.012), Vector3(x + 0.004, 0.90, 0.012), w, u, "nsew" if near else "ns")
	k.box("flat", Vector3(-0.513, 0, -0.04), Vector3(-0.487, 1.05, 0.04), w, u, "nsewt")
	k.box("flat", Vector3(-0.512, 0.62, -0.042), Vector3(-0.488, 0.72, 0.042), Color(0.85, 0.40, 0.04), u, "nsew")
	k.box("flat", Vector3(-0.55, 0, -0.16), Vector3(-0.45, 0.09, 0.16), Color(0.25, 0.25, 0.25), Vector2(0.9, 0), "nsewt")
	return k

static func net() -> MeshKit:
	var k := MeshKit.new()
	k.face("net", Vector3(-0.5, 0.05, 0), Vector3(1, 0, 0), Vector3(0, 3.9, 0), Vector2(0, 0), Vector2(18, 24))
	for y: float in [0.05, 2.0, 3.95]:
		k.box("flat", Vector3(-0.5, y - 0.02, -0.02), Vector3(0.5, y + 0.02, 0.02), Color(0.10, 0.26, 0.18), Vector2(0.5, 0.1), "nstb")
	k.box("flat", Vector3(-0.512, 0, -0.035), Vector3(-0.488, 4.0, 0.035), Color(0.10, 0.26, 0.18), Vector2(0.5, 0.1), "nsewt")
	return k

static func _wheel(k: MeshKit, z: float, r: float, w: float, n: int, hub: Color) -> void:
	var rub := Color(0.03, 0.03, 0.032)
	for s: float in [-1.0, 1.0]:
		k.tube("flat", Vector3(0, r, z), Vector3(s * w, r, z), r, r * 0.86, n, rub, Vector2(0.9, 0))
		k.tube("flat", Vector3(s * w, r, z), Vector3(s * w * 0.7, r, z), r * 0.86, r * 0.60, n, rub, Vector2(0.9, 0))
		k.tube("flat", Vector3(s * w * 0.68, r, z), Vector3(s * w * 0.72, r, z), r * 0.62, r * 0.60, n, hub, Vector2(0.35, 0.7), true)

## 电动车，由 tools/make_scooter.py 生成。车头朝 +Z，漆色由实例颜色给
static func ebike(node: String, a := 0.0, b := 1e6) -> Mesh:
	var m: Mesh = CarModel.part("scooter", node).duplicate()
	m.surface_set_material(0, WorldMats.lod("scooter", a, b))
	return m

## part：all 整辆，body 不带车轮，wheel 一个圆心在原点的车轮
static func bike(near: bool, part := "all") -> MeshKit:
	var k := MeshKit.new()
	var n := 14 if near else 8
	var white := Color.WHITE
	var cy := 0.0 if part == "wheel" else 0.33
	for z: float in ([] if part == "body" else ([0.0] if part == "wheel" else [-0.52, 0.52])):
		for i in n:
			var a0 := TAU * i / n
			var a1 := TAU * (i + 1) / n
			k.tube("flat", Vector3(0, cy + sin(a0) * 0.31, z + cos(a0) * 0.31), Vector3(0, cy + sin(a1) * 0.31, z + cos(a1) * 0.31), 0.02, 0.02, 4 if near else 3, DK, Vector2(0.9, 0))
		if near:
			for i in 5:
				var a := PI * i / 5.0
				k.tube("flat", Vector3(0, cy + sin(a) * 0.3, z + cos(a) * 0.3), Vector3(0, cy - sin(a) * 0.3, z - cos(a) * 0.3), 0.004, 0.004, 3, STEEL, Vector2(0.4, 0.7))
	if part == "wheel":
		return k
	for z: float in [-0.52, 0.52]:
		if near:
			for i in 5:
				var a := PI * (0.12 + i * 0.16)
				var b := a + PI * 0.16
				k.obox("flat", Transform3D(Basis(Vector3.RIGHT, -(a + b) * 0.5 + PI * 0.5), Vector3(0, 0.33 + sin((a + b) * 0.5) * 0.36, z + cos((a + b) * 0.5) * 0.36)), Vector3(0.05, 0.008, 0.19), white, Vector2(0.5, 0.1))
	for s: Array in [[Vector3(0, 0.33, -0.52), Vector3(0, 0.36, -0.05)], [Vector3(0, 0.36, -0.05), Vector3(0, 0.78, 0.40)], [Vector3(0, 0.36, -0.05), Vector3(0, 0.86, -0.22)], [Vector3(0, 0.33, -0.52), Vector3(0, 0.76, -0.19)], [Vector3(0, 0.33, 0.52), Vector3(0, 1.0, 0.36)], [Vector3(0, 0.62, -0.12), Vector3(0, 0.70, 0.40)]]:
		k.tube("flat", s[0], s[1], 0.024, 0.024, 6 if near else 3, white, Vector2(0.45, 0.1))
	k.tube("flat", Vector3(-0.27, 1.02, 0.30), Vector3(0.27, 1.02, 0.30), 0.014, 0.014, 5, DK)
	k.box("flat", Vector3(-0.07, 0.86, -0.36), Vector3(0.07, 0.93, -0.12), DK, Vector2(0.8, 0))
	k.box("flat", Vector3(-0.17, 0.74, 0.50), Vector3(0.17, 0.94, 0.80), Color(0.12, 0.12, 0.125), Vector2(0.7, 0), "nsewb")
	if near:
		k.tube("flat", Vector3(-0.06, 0.36, -0.05), Vector3(0.06, 0.36, -0.05), 0.09, 0.09, 10, Color(0.2, 0.2, 0.2), Vector2(0.5, 0.4), true)
		k.box("flat", Vector3(-0.04, 0.62, -0.56), Vector3(0.04, 0.72, -0.44), Color(0.15, 0.15, 0.15))
	return k

## 行人灯：细杆加灯箱，灯面朝 +Z，另外贴
static func pedsig() -> MeshKit:
	var k := MeshKit.new()
	k.tube("flat", Vector3.ZERO, Vector3(0, 2.9, 0), 0.05, 0.045, 7, Color(0.62, 0.64, 0.66), Vector2(0.5, 0.2))
	k.obox("flat", Transform3D(Basis(), Vector3(0, 2.62, 0.12)), Vector3(0.30, 0.58, 0.16), Color(0.02, 0.02, 0.022), Vector2(0.6, 0))
	return k

static func bench() -> MeshKit:
	var k := MeshKit.new()
	var wd := Color(0.36, 0.20, 0.11)
	for i in 5:
		k.box("flat", Vector3(-0.8, 0.42, -0.24 + i * 0.105), Vector3(0.8, 0.455, -0.155 + i * 0.105), wd, Vector2(0.65, 0))
	for i in 3:
		k.obox("flat", Transform3D(Basis(Vector3.RIGHT, 0.16), Vector3(0, 0.58 + i * 0.12, -0.27 - i * 0.02)), Vector3(1.6, 0.09, 0.03), wd, Vector2(0.65, 0))
	for x: float in [-0.68, 0.62]:
		k.box("flat", Vector3(x, 0, 0.16), Vector3(x + 0.06, 0.42, 0.22), DK, Vector2(0.5, 0.3))
		k.box("flat", Vector3(x, 0, -0.24), Vector3(x + 0.06, 0.90, -0.18), DK, Vector2(0.5, 0.3))
		k.box("flat", Vector3(x, 0.36, -0.2), Vector3(x + 0.06, 0.42, 0.2), DK, Vector2(0.5, 0.3))
		k.box("flat", Vector3(x, 0.62, -0.2), Vector3(x + 0.06, 0.66, 0.20), DK, Vector2(0.5, 0.3), "nsewtb")
	return k

static func cone() -> MeshKit:
	var k := MeshKit.new()
	var o := Color(0.80, 0.16, 0.03)
	k.box("flat", Vector3(-0.19, 0, -0.19), Vector3(0.19, 0.04, 0.19), Color(0.04, 0.04, 0.04))
	k.tube("flat", Vector3(0, 0.04, 0), Vector3(0, 0.26, 0), 0.14, 0.095, 12, o, Vector2(0.6, 0))
	k.tube("flat", Vector3(0, 0.26, 0), Vector3(0, 0.42, 0), 0.095, 0.06, 12, Color(0.85, 0.85, 0.85), Vector2(0.5, 0))
	k.tube("flat", Vector3(0, 0.42, 0), Vector3(0, 0.66, 0), 0.06, 0.025, 12, o, Vector2(0.6, 0), true)
	return k

## 斑马线口的不锈钢隔离桩
static func bollard() -> MeshKit:
	var k := MeshKit.new()
	k.tube("flat", Vector3(0, 0, 0), Vector3(0, 0.02, 0), 0.10, 0.10, 14, Color(0.40, 0.41, 0.42), Vector2(0.4, 0.7), true)
	k.tube("flat", Vector3(0, 0.02, 0), Vector3(0, 0.74, 0), 0.057, 0.057, 14, Color(0.62, 0.63, 0.65), Vector2(0.25, 0.9))
	k.tube("flat", Vector3(0, 0.50, 0), Vector3(0, 0.60, 0), 0.0585, 0.0585, 14, Color(0.85, 0.55, 0.02), Vector2(0.5, 0))
	k.tube("flat", Vector3(0, 0.74, 0), Vector3(0, 0.78, 0), 0.057, 0.030, 14, Color(0.62, 0.63, 0.65), Vector2(0.25, 0.9), true)
	return k

## 人行道上的小标志杆：蓝底直行，或者红底禁止驶入
static func signp(red := false) -> MeshKit:
	var k := MeshKit.new()
	var st := Color(0.55, 0.56, 0.58)
	k.tube("flat", Vector3(0, 0, 0), Vector3(0, 2.42, 0), 0.030, 0.030, 9, st, Vector2(0.4, 0.6), true)
	k.tube("flat", Vector3(0, 2.12, 0.030), Vector3(0, 2.12, 0.042), 0.27, 0.27, 24, Color(0.86, 0.86, 0.85), Vector2(0.5, 0.1), true)
	k.tube("flat", Vector3(0, 2.12, 0.040), Vector3(0, 2.12, 0.046), 0.235, 0.235, 24, Color(0.62, 0.03, 0.03) if red else Color(0.02, 0.14, 0.46), Vector2(0.5, 0.1), true)
	k.tube("flat", Vector3(0, 2.12, 0.026), Vector3(0, 2.12, 0.030), 0.27, 0.27, 24, st, Vector2(0.5, 0.4), true)
	var wh := Color(0.86, 0.86, 0.85)
	if red:
		k.box("flat", Vector3(-0.15, 2.085, 0.046), Vector3(0.15, 2.155, 0.049), wh, Vector2(0.5, 0))
	else:
		k.box("flat", Vector3(-0.024, 1.98, 0.046), Vector3(0.024, 2.20, 0.049), wh, Vector2(0.5, 0))
		for sd: float in [-1.0, 1.0]:
			k.obox("flat", Transform3D(Basis(Vector3.BACK, sd * 0.75), Vector3(sd * 0.045, 2.205, 0.0475)), Vector3(0.042, 0.15, 0.003), wh, Vector2(0.5, 0))
	return k

static func bin() -> MeshKit:
	var k := MeshKit.new()
	for d: Array in [[-0.40, Color(0.03, 0.18, 0.42)], [0.04, Color(0.20, 0.21, 0.22)]]:
		k.loft("flat", [MeshKit.rr(Vector3(d[0] + 0.18, 0.06, 0), Vector3.RIGHT, Vector3.BACK, 0.15, 0.17, 10), MeshKit.rr(Vector3(d[0] + 0.18, 0.80, 0), Vector3.RIGHT, Vector3.BACK, 0.18, 0.21, 10), MeshKit.rr(Vector3(d[0] + 0.18, 0.90, 0), Vector3.RIGHT, Vector3.BACK, 0.17, 0.20, 10), MeshKit.rr(Vector3(d[0] + 0.18, 0.95, 0), Vector3.RIGHT, Vector3.BACK, 0.12, 0.14, 10)], d[1], Vector2(0.55, 0))
		k.box("flat", Vector3(d[0] + 0.06, 0.68, 0.17), Vector3(d[0] + 0.30, 0.78, 0.212), Color(0.02, 0.02, 0.02), Vector2(0.9, 0), "sewtb")
		k.box("flat", Vector3(d[0] + 0.09, 0.40, 0.17), Vector3(d[0] + 0.27, 0.56, 0.198), Color(0.75, 0.76, 0.76), Vector2(0.7, 0), "sewtb")
	return k

static func table_set() -> MeshKit:
	var k := MeshKit.new()
	k.loft("flat", [MeshKit.rr(Vector3(0, 0.735, 0), Vector3.RIGHT, Vector3.BACK, 0.70, 0.38, 16, 0.3), MeshKit.rr(Vector3(0, 0.765, 0), Vector3.RIGHT, Vector3.BACK, 0.71, 0.39, 16, 0.3)], Color(0.74, 0.66, 0.54), Vector2(0.45, 0))
	for x: float in [-0.5, 0.5]:
		k.box("flat", Vector3(x - 0.03, 0, -0.03), Vector3(x + 0.03, 0.735, 0.03), Color(0.35, 0.36, 0.37), Vector2(0.4, 0.6))
		k.box("flat", Vector3(x - 0.03, 0.0, -0.62), Vector3(x + 0.03, 0.05, 0.62), Color(0.30, 0.31, 0.32), Vector2(0.4, 0.6))
	for s: float in [-1, 1]:
		for x: float in [-0.36, 0.36]:
			var c := Color(0.78, 0.26, 0.06) if (x > 0) == (s > 0) else Color(0.86, 0.60, 0.10)
			k.loft("flat", [MeshKit.rr(Vector3(x, 0.435, s * 0.68), Vector3.RIGHT, Vector3.BACK, 0.19, 0.18, 12), MeshKit.rr(Vector3(x, 0.455, s * 0.68), Vector3.RIGHT, Vector3.BACK, 0.20, 0.19, 12)], c, Vector2(0.45, 0))
			k.loft("flat", [MeshKit.rr(Vector3(x, 0.58, s * 0.87), Vector3.RIGHT, Vector3.BACK, 0.17, 0.014, 10), MeshKit.rr(Vector3(x, 0.72, s * 0.885), Vector3.RIGHT, Vector3.BACK, 0.19, 0.014, 10), MeshKit.rr(Vector3(x, 0.82, s * 0.90), Vector3.RIGHT, Vector3.BACK, 0.15, 0.012, 10)], c, Vector2(0.45, 0))
			k.box("flat", Vector3(x - 0.025, 0, s * 0.68 - 0.025), Vector3(x + 0.025, 0.435, s * 0.68 + 0.025), Color(0.35, 0.36, 0.37), Vector2(0.4, 0.6))
	k.tube("flat", Vector3(0.05, 0.765, 0.02), Vector3(0.05, 0.90, 0.02), 0.035, 0.03, 8, Color(0.55, 0.12, 0.05), Vector2(0.45, 0), true)
	k.box("flat", Vector3(-0.12, 0.765, -0.06), Vector3(-0.01, 0.83, 0.06), Color(0.8, 0.8, 0.78), Vector2(0.5, 0))
	return k

static func tyre() -> MeshKit:
	var k := MeshKit.new()
	var c := Color(0.03, 0.03, 0.032)
	k.tube("flat", Vector3(0, -0.11, 0), Vector3(0, 0.11, 0), 0.32, 0.32, 18, c, Vector2(0.9, 0))
	k.tube("flat", Vector3(0, 0.11, 0), Vector3(0, 0.115, 0), 0.32, 0.19, 18, c, Vector2(0.9, 0))
	k.tube("flat", Vector3(0, 0.115, 0), Vector3(0, -0.11, 0), 0.19, 0.19, 14, c * 0.5, Vector2(0.95, 0))
	return k

## 水泥电线杆：横担、瓷瓶、变压器箱
static func epole() -> MeshKit:
	var k := MeshKit.new()
	k.tube("flat", Vector3.ZERO, Vector3(0, 10.2, 0), 0.19, 0.12, 12, Color(0.50, 0.49, 0.47), Vector2(0.95, 0), true)
	for i in 3:
		k.tube("flat", Vector3(0, 0.6 + i * 0.5, 0), Vector3(0, 0.85 + i * 0.5, 0), 0.195, 0.192, 12, Color(0.80, 0.62, 0.05) if i % 2 == 0 else Color(0.05, 0.05, 0.05), Vector2(0.8, 0))
	for y: float in [9.6, 8.7]:
		k.box("flat", Vector3(-1.1, y, 0.12), Vector3(1.1, y + 0.08, 0.20), Color(0.35, 0.36, 0.37), Vector2(0.5, 0.3), "nsewtb")
		for x: float in [-1.0, -0.45, 0.45, 1.0]:
			k.tube("flat", Vector3(x, y + 0.08, 0.16), Vector3(x, y + 0.30, 0.16), 0.05, 0.035, 7, Color(0.75, 0.75, 0.73), Vector2(0.45, 0), true)
	k.box("flat", Vector3(-0.28, 5.4, 0.14), Vector3(0.28, 6.1, 0.42), Color(0.55, 0.56, 0.57), Vector2(0.6, 0.2), "nsewtb")
	k.box("flat", Vector3(-0.18, 6.4, 0.14), Vector3(0.18, 6.8, 0.30), Color(0.06, 0.06, 0.06), Vector2(0.7, 0), "nsewtb")
	return k

## 水马围挡，2 米一节
static func wbar() -> MeshKit:
	var k := MeshKit.new()
	k.loft("flat", [MeshKit.rr(Vector3(0, 0.0, 0), Vector3.RIGHT, Vector3.BACK, 0.96, 0.24, 12, 0.25), MeshKit.rr(Vector3(0, 0.18, 0), Vector3.RIGHT, Vector3.BACK, 0.96, 0.23, 12, 0.25), MeshKit.rr(Vector3(0, 0.45, 0), Vector3.RIGHT, Vector3.BACK, 0.96, 0.13, 12, 0.25), MeshKit.rr(Vector3(0, 0.95, 0), Vector3.RIGHT, Vector3.BACK, 0.94, 0.09, 12, 0.25)], Color.WHITE, Vector2(0.55, 0))
	k.box("flat", Vector3(-0.6, 0.55, -0.125), Vector3(0.6, 0.72, 0.125), Color(1.2, 1.2, 1.2), Vector2(0.5, 0), "ns")
	return k

## 地上的落叶和废纸
static func litter() -> MeshKit:
	var k := MeshKit.new()
	var rs := RandomNumberGenerator.new()
	rs.seed = 9
	for i in 5:
		var a := rs.randf() * TAU
		var c := Vector3(rs.randf_range(-0.35, 0.35), 0.0, rs.randf_range(-0.35, 0.35))
		var u := Vector3(cos(a), 0.10, sin(a)) * 0.042
		var v := Vector3(sin(a), 0.06, -cos(a)) * 0.030
		var col: Color = [Color(0.22, 0.13, 0.05), Color(0.27, 0.19, 0.06), Color(0.15, 0.09, 0.05), Color(0.19, 0.16, 0.06), Color(0.40, 0.39, 0.37)][i]
		k.face("flat", c - u - v, u * 2.0, v * 2.0, Vector2.ZERO, Vector2.ONE, col, Vector2(0.95, 0))
	return k
