class_name Indoor
## 室内陈设，全部由程序搭。约定同 Props：原点在落地点，+Z 是正面。

const W := Color(0.84, 0.84, 0.82)
const DK := Color(0.05, 0.05, 0.055)
const ST := Color(0.60, 0.61, 0.62)
const WD := Color(0.56, 0.40, 0.25)

static func _b(k: MeshKit, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, c: Color, r := 0.6, m := 0.0, f := "nsewt", mat := "flat") -> void:
	k.box(mat, Vector3(x0, y0, z0), Vector3(x1, y1, z1), c, Vector2(r, m), f)

static func _chair(k: MeshKit, x: float, z: float, back: float, c: Color) -> void:
	k.loft("flat", [MeshKit.rr(Vector3(x, 0.44, z), Vector3.RIGHT, Vector3.BACK, 0.20, 0.20, 10), MeshKit.rr(Vector3(x, 0.47, z), Vector3.RIGHT, Vector3.BACK, 0.21, 0.21, 10)], c, Vector2(0.6, 0))
	k.loft("flat", [MeshKit.rr(Vector3(x, 0.56, z + back * 0.20), Vector3.RIGHT, Vector3.BACK, 0.18, 0.016, 8), MeshKit.rr(Vector3(x, 0.86, z + back * 0.24), Vector3.RIGHT, Vector3.BACK, 0.19, 0.016, 8)], c, Vector2(0.6, 0))
	for a: float in [-0.16, 0.16]:
		for b: float in [-0.16, 0.16]:
			_b(k, x + a - 0.012, 0, z + b - 0.012, x + a + 0.012, 0.44, z + b + 0.012, ST, 0.3, 0.6, "nsew")
	for a: float in [-0.13, 0.13]:
		_b(k, x + a - 0.01, 0.44, z + back * 0.19 - 0.01, x + a + 0.01, 0.80, z + back * 0.19 + 0.01, ST, 0.3, 0.6, "nsew")

## 上床下桌：床头沿 x，正面朝 +Z
static func bed() -> MeshKit:
	var k := MeshKit.new()
	var fr := Color(0.70, 0.74, 0.78)
	var bl := Color(0.06, 0.26, 0.56)      # 照住校生 2024 年的照片：灰床架、蓝色护角和柜门、浅木桌
	for x: float in [-0.98, 0.94]:
		for z: float in [-0.46, 0.42]:
			_b(k, x, 0, z, x + 0.04, 2.1, z + 0.04, fr, 0.5, 0.2)
			_b(k, x - 0.004, 1.50, z - 0.004, x + 0.044, 1.72, z + 0.044, bl, 0.5)
			_b(k, x - 0.004, 2.02, z - 0.004, x + 0.044, 2.105, z + 0.044, bl, 0.5)
	_b(k, -0.98, 1.58, -0.46, 0.98, 1.66, 0.46, fr, 0.5, 0.2, "nsewtb")
	_b(k, -0.94, 1.66, -0.42, 0.94, 1.78, 0.42, Color(0.85, 0.86, 0.88), 0.95)
	# 被子（实例颜色会整体染色，这里用浅色）、枕头
	k.loft("flat", [MeshKit.rr(Vector3(0.22, 1.78, 0), Vector3.RIGHT, Vector3.BACK, 0.68, 0.40, 14), MeshKit.rr(Vector3(0.22, 1.90, 0), Vector3.RIGHT, Vector3.BACK, 0.62, 0.35, 14)], Color(0.80, 0.80, 0.80), Vector2(0.95, 0))
	k.loft("flat", [MeshKit.rr(Vector3(-0.72, 1.78, 0), Vector3.RIGHT, Vector3.BACK, 0.17, 0.27, 12), MeshKit.rr(Vector3(-0.72, 1.89, 0), Vector3.RIGHT, Vector3.BACK, 0.12, 0.22, 12)], W, Vector2(0.95, 0))
	for y: float in [1.88, 2.06]:
		_b(k, -0.98, y, 0.43, 0.60, y + 0.03, 0.455, fr, 0.4, 0.3)
		_b(k, -0.98, y, -0.455, 0.98, y + 0.03, -0.43, fr, 0.4, 0.3)
	for i in 5:           # 爬梯
		_b(k, 0.66, 0.30 + i * 0.30, 0.44, 0.96, 0.33 + i * 0.30, 0.50, ST, 0.4, 0.3)
	_b(k, 0.63, 0, 0.44, 0.66, 1.9, 0.47, ST, 0.4, 0.3)
	# 书桌、书架、衣柜
	_b(k, -0.92, 0.72, -0.44, 0.36, 0.75, 0.16, Color(0.78, 0.66, 0.48), 0.5, 0, "nsewtb")
	_b(k, -0.92, 0, -0.44, -0.88, 0.72, 0.14, Color(0.78, 0.66, 0.48), 0.6)
	_b(k, 0.36, 0, -0.44, 0.94, 1.56, 0.12, Color(0.80, 0.70, 0.54), 0.6)
	_b(k, 0.375, 0.05, 0.12, 0.64, 1.51, 0.128, bl, 0.45)
	_b(k, 0.66, 0.05, 0.12, 0.925, 1.51, 0.128, bl, 0.45)
	_b(k, -0.90, 1.34, -0.44, 0.36, 1.56, -0.18, bl, 0.45, 0, "nsewtb")
	_b(k, 0.60, 0.8, 0.12, 0.62, 0.95, 0.145, ST, 0.3, 0.6)
	_b(k, -0.92, 1.12, -0.44, 0.36, 1.14, -0.22, Color(0.78, 0.66, 0.48), 0.5, 0, "nsewtb")
	for i in 12:
		var h := 0.18 + fmod(i * 0.37, 0.11)
		_b(k, -0.88 + i * 0.05, 1.14, -0.42, -0.84 + i * 0.05, 1.14 + h, -0.27, Color.from_hsv(fmod(i * 0.61, 1.0), 0.45, 0.55), 0.7)
	_b(k, -0.62, 0.75, -0.36, -0.12, 1.08, -0.34, DK, 0.3)
	_b(k, -0.40, 0.75, -0.38, -0.34, 0.86, -0.36, DK, 0.4)
	_b(k, -0.58, 0.75, -0.12, -0.16, 0.77, 0.04, Color(0.12, 0.12, 0.13), 0.5)
	_chair(k, -0.36, 0.34, 1.0, Color(0.12, 0.30, 0.58))
	return k

static func desk2() -> MeshKit:
	var k := MeshKit.new()
	_b(k, -0.60, 0.73, -0.46, 0.60, 0.76, -0.04, Color(0.76, 0.62, 0.42), 0.45, 0, "nsewtb")
	_b(k, -0.58, 0.45, -0.46, 0.58, 0.73, -0.44, Color(0.70, 0.56, 0.38), 0.6)
	for x: float in [-0.56, 0.53]:
		_b(k, x, 0, -0.42, x + 0.03, 0.73, -0.08, Color(0.30, 0.32, 0.34), 0.4, 0.5)
	for x: float in [-0.30, 0.30]:
		_chair(k, x, 0.24, 1.0, Color(0.16, 0.34, 0.56))
	return k

static func labbench() -> MeshKit:
	var k := MeshKit.new()
	_b(k, -1.5, 0.86, -0.42, 1.5, 0.90, 0.42, Color(0.10, 0.11, 0.12), 0.35, 0, "nsewtb")
	for i in 5:
		_b(k, -1.44 + i * 0.58, 0.08, -0.36, -0.90 + i * 0.58, 0.86, 0.36, W if i % 2 else Color(0.62, 0.70, 0.76), 0.5)
		for s: float in [-0.375, 0.36]:
			_b(k, -1.26 + i * 0.58, 0.72, s, -1.08 + i * 0.58, 0.74, s + 0.015, ST, 0.3, 0.6)
	for y: float in [1.22, 1.55]:
		_b(k, -1.4, y, -0.14, 1.4, y + 0.02, 0.14, Color(0.70, 0.76, 0.80), 0.3, 0, "nsewtb")
	for x: float in [-1.42, 0.0, 1.38]:
		_b(k, x, 0.90, -0.02, x + 0.04, 1.75, 0.02, ST, 0.3, 0.6)
	for i in 16:
		var x := -1.3 + i * 0.17
		var c: Color = [Color(0.20, 0.36, 0.62), Color(0.50, 0.24, 0.06), Color(0.80, 0.82, 0.84), Color(0.16, 0.42, 0.24)][i % 4]
		var y := 1.24 if i % 3 else 1.57
		k.tube("flat", Vector3(x, y, 0), Vector3(x, y + 0.15, 0), 0.04, 0.03, 8, c, Vector2(0.45, 0), true)
	k.tube("flat", Vector3(-0.9, 0.90, 0.26), Vector3(-0.9, 1.05, 0.26), 0.08, 0.02, 10, Color(0.60, 0.72, 0.78), Vector2(0.45, 0), true)
	# 显微镜、示波器
	_b(k, 0.52, 0.90, 0.12, 0.72, 0.93, 0.34, DK, 0.4)
	k.tube("flat", Vector3(0.62, 0.93, 0.16), Vector3(0.62, 1.22, 0.14), 0.025, 0.02, 8, W, Vector2(0.4, 0))
	k.tube("flat", Vector3(0.62, 1.02, 0.25), Vector3(0.62, 1.24, 0.17), 0.03, 0.025, 8, DK, Vector2(0.4, 0), true)
	_b(k, 1.0, 0.90, 0.10, 1.34, 1.12, 0.32, Color(0.72, 0.74, 0.74), 0.6)
	_b(k, 1.02, 0.94, 0.32, 1.20, 1.09, 0.325, Color(0.05, 0.24, 0.16), 0.3)
	for x: float in [-0.9, 0.0, 0.9]:
		for z: float in [-0.66, 0.66]:
			k.tube("flat", Vector3(x, 0.56, z), Vector3(x, 0.60, z), 0.16, 0.16, 12, Color(0.12, 0.24, 0.42), Vector2(0.6, 0), true)
			k.tube("flat", Vector3(x, 0, z), Vector3(x, 0.56, z), 0.03, 0.03, 8, ST, Vector2(0.3, 0.6))
			k.tube("flat", Vector3(x, 0, z), Vector3(x, 0.03, z), 0.18, 0.05, 10, DK, Vector2(0.5, 0), true)
	return k

static func _books(k: MeshKit, x0: float, x1: float, y: float, z: float, n: int, s: int) -> void:
	for i in n:
		var x := x0 + (x1 - x0) * i / n
		var h := 0.20 + fmod((i + s) * 0.37, 0.09)
		if (i * 7 + s) % 11 == 0:
			continue
		_b(k, x, y, z - 0.10, x + (x1 - x0) / n * 0.9, y + h, z + 0.09, Color.from_hsv(fmod((i + s) * 0.618, 1.0), 0.40, 0.30 + fmod(i * 0.23, 0.4)), 0.75, 0, "nst")

static func shelfb() -> MeshKit:
	var k := MeshKit.new()
	for x: float in [-0.80, 0.77]:
		_b(k, x, 0, -0.18, x + 0.03, 1.88, 0.18, WD, 0.6)
	_b(k, -0.8, 0, -0.18, 0.8, 1.88, -0.165, WD * 0.8, 0.7)
	for i in 6:
		_b(k, -0.78, 0.06 + i * 0.36, -0.17, 0.78, 0.085 + i * 0.36, 0.17, WD, 0.55, 0, "nsewtb")
		if i < 5:
			_books(k, -0.76, 0.74, 0.085 + i * 0.36, 0.02, 24, i * 5)
	return k

static func locker() -> MeshKit:
	var k := MeshKit.new()
	_b(k, -0.9, 0, -0.24, 0.9, 1.88, 0.22, Color(0.80, 0.82, 0.84), 0.5)
	for i in 6:
		for j in 6:
			if i == 2 and j in [2, 3, 4]:
				continue
			_b(k, -0.88 + i * 0.295, 0.08 + j * 0.295, 0.22, -0.60 + i * 0.295, 0.36 + j * 0.295, 0.232, Color(0.14, 0.36, 0.62) if (i + j) % 3 else Color(0.86, 0.87, 0.88), 0.45)
	_b(k, -0.28, 0.98, 0.22, -0.02, 1.40, 0.24, DK, 0.25)
	_b(k, -0.25, 1.18, 0.24, -0.05, 1.36, 0.243, Color(0.9, 0.95, 1.0), 0.4, 0, "s", "glow_white")
	return k

static func washer() -> MeshKit:
	var k := MeshKit.new()
	_b(k, -0.30, 0.02, -0.30, 0.30, 0.86, 0.29, W, 0.4)
	_b(k, -0.29, 0.74, 0.29, 0.29, 0.85, 0.30, Color(0.24, 0.28, 0.32), 0.35)
	k.tube("flat", Vector3(0, 0.42, 0.29), Vector3(0, 0.42, 0.33), 0.21, 0.19, 18, Color(0.66, 0.68, 0.70), Vector2(0.3, 0.6), true)
	k.tube("flat", Vector3(0, 0.42, 0.33), Vector3(0, 0.42, 0.335), 0.15, 0.15, 18, Color(0.06, 0.09, 0.12), Vector2(0.43, 0), true)
	_b(k, 0.10, 0.77, 0.30, 0.24, 0.82, 0.303, Color(0.1, 1, 0.5), 0.4, 0, "s", "glow_green")
	return k

static func vend() -> MeshKit:
	var k := MeshKit.new()
	_b(k, -0.55, 0, -0.40, 0.55, 1.85, 0.36, Color(0.85, 0.85, 0.85), 0.4)
	_b(k, -0.50, 0.50, 0.36, 0.22, 1.72, 0.365, Color(0.03, 0.04, 0.05), 0.3)
	for r in 5:
		_b(k, -0.48, 0.60 + r * 0.22, 0.366, 0.20, 0.615 + r * 0.22, 0.42, ST, 0.4, 0.4)
		for i in 7:
			var c := Color.from_hsv(fmod((i / 2 + r * 3) * 0.27, 1.0), 0.75, 0.65)
			k.tube("flat", Vector3(-0.43 + i * 0.097, 0.615 + r * 0.22, 0.395), Vector3(-0.43 + i * 0.097, 0.76 + r * 0.22, 0.395), 0.034, 0.028, 7, c, Vector2(0.45, 0), true)
	_b(k, -0.50, 1.70, 0.366, 0.22, 1.72, 0.40, W, 0.4, 0, "nsewtb", "glow_white")
	_b(k, 0.28, 1.10, 0.36, 0.48, 1.44, 0.375, DK, 0.3)
	_b(k, 0.30, 1.16, 0.375, 0.46, 1.40, 0.378, W, 0.4, 0, "s", "glow_white")
	_b(k, -0.46, 0.20, 0.36, 0.18, 0.42, 0.375, DK, 0.5)
	return k

static func sofa() -> MeshKit:
	var k := MeshKit.new()
	var c := Color(0.52, 0.10, 0.08)
	k.loft("flat", [MeshKit.rr(Vector3(0, 0.12, 0), Vector3.RIGHT, Vector3.BACK, 0.92, 0.40, 20, 0.35), MeshKit.rr(Vector3(0, 0.42, 0), Vector3.RIGHT, Vector3.BACK, 0.93, 0.41, 20, 0.35), MeshKit.rr(Vector3(0, 0.46, 0.02), Vector3.RIGHT, Vector3.BACK, 0.88, 0.36, 20, 0.35)], c, Vector2(0.55, 0))
	k.loft("flat", [MeshKit.rr(Vector3(0, 0.40, -0.30), Vector3.RIGHT, Vector3.BACK, 0.92, 0.12, 18, 0.4), MeshKit.rr(Vector3(0, 0.80, -0.36), Vector3.RIGHT, Vector3.BACK, 0.90, 0.09, 18, 0.4)], c, Vector2(0.55, 0))
	for s: float in [-0.84, 0.84]:
		k.loft("flat", [MeshKit.rr(Vector3(s, 0.12, 0), Vector3.RIGHT, Vector3.BACK, 0.10, 0.40, 14, 0.4), MeshKit.rr(Vector3(s, 0.60, 0), Vector3.RIGHT, Vector3.BACK, 0.10, 0.38, 14, 0.4)], W, Vector2(0.55, 0))
	for x: float in [-0.8, 0.76]:
		for z: float in [-0.3, 0.3]:
			_b(k, x, 0, z, x + 0.04, 0.12, z + 0.04, DK)
	return k

static func pingpong() -> MeshKit:
	var k := MeshKit.new()
	var c := Color(0.03, 0.20, 0.38)
	_b(k, -1.37, 0.73, -0.7625, 1.37, 0.76, 0.7625, c, 0.45, 0, "nsewtb")
	for q: Array in [[-1.37, -0.7625, 1.37, -0.742], [-1.37, 0.742, 1.37, 0.7625], [-1.37, -0.76, -1.35, 0.76], [1.35, -0.76, 1.37, 0.76], [-1.37, -0.003, 1.37, 0.003]]:
		_b(k, q[0], 0.76, q[1], q[2], 0.762, q[3], W, 0.5, 0, "t")
	_b(k, -0.004, 0.76, -0.90, 0.004, 0.91, 0.90, Color(0.12, 0.13, 0.14), 0.8)
	_b(k, -0.006, 0.90, -0.90, 0.006, 0.915, 0.90, W, 0.7)
	for x: float in [-1.05, -0.3, 0.27, 1.02]:
		for z: float in [-0.6, 0.57]:
			_b(k, x, 0, z, x + 0.03, 0.73, z + 0.03, DK, 0.4, 0.5)
	k.tube("flat", Vector3(0.8, 0.765, 0.3), Vector3(0.8, 0.775, 0.3), 0.08, 0.08, 12, Color(0.55, 0.06, 0.05), Vector2(0.6, 0), true)
	k.tube("flat", Vector3(-0.8, 0.765, -0.3), Vector3(-0.8, 0.775, -0.3), 0.08, 0.08, 12, DK, Vector2(0.6, 0), true)
	return k

static func tread() -> MeshKit:
	var k := MeshKit.new()
	_b(k, -0.40, 0.04, -0.86, 0.40, 0.16, 0.86, Color(0.16, 0.17, 0.18), 0.5)
	_b(k, -0.27, 0.16, -0.84, 0.27, 0.168, 0.60, Color(0.03, 0.03, 0.03), 0.8)
	for x: float in [-0.38, 0.33]:
		k.tube("flat", Vector3(x + 0.02, 0.16, 0.66), Vector3(x + 0.02, 1.22, 0.72), 0.03, 0.03, 8, Color(0.62, 0.63, 0.65), Vector2(0.3, 0.6))
		k.tube("flat", Vector3(x + 0.02, 0.98, 0.72), Vector3(x + 0.02, 0.94, 0.12), 0.022, 0.022, 8, DK, Vector2(0.6, 0), true)
	k.obox("flat", Transform3D(Basis(Vector3.RIGHT, 0.5), Vector3(0, 1.24, 0.70)), Vector3(0.72, 0.36, 0.05), DK, Vector2(0.4, 0))
	k.obox("glow_white", Transform3D(Basis(Vector3.RIGHT, 0.5), Vector3(0, 1.255, 0.672)), Vector3(0.34, 0.16, 0.01), W)
	return k

static func wrack() -> MeshKit:
	var k := MeshKit.new()
	for x: float in [-0.88, 0.82]:
		_b(k, x, 0, -0.34, x + 0.06, 1.05, 0.30, Color(0.20, 0.21, 0.22), 0.5)
	for r in 3:
		_b(k, -0.86, 0.28 + r * 0.34, -0.24 - r * 0.02, 0.86, 0.31 + r * 0.34, 0.24 - r * 0.10, Color(0.24, 0.25, 0.27), 0.5, 0, "nsewtb")
		for i in 7:
			var x := -0.72 + i * 0.24
			var s := 0.05 + i * 0.006
			for e: float in [-0.09, 0.09]:
				k.tube("flat", Vector3(x, 0.31 + r * 0.34 + s, e - r * 0.05 - 0.05), Vector3(x, 0.31 + r * 0.34 + s, e - r * 0.05 + 0.05), s, s, 8, DK, Vector2(0.6, 0), true)
	return k

static func lectern() -> MeshKit:
	var k := MeshKit.new()
	_b(k, -0.38, 0, -0.24, 0.38, 1.0, 0.24, WD, 0.5)
	k.obox("flat", Transform3D(Basis(Vector3.RIGHT, -0.22), Vector3(0, 1.04, 0)), Vector3(0.84, 0.04, 0.56), WD * 0.8, Vector2(0.5, 0))
	k.tube("flat", Vector3(0.26, 1.04, 0.1), Vector3(0.20, 1.34, 0.0), 0.008, 0.008, 6, DK)
	_b(k, -0.24, 1.07, 0.02, 0.10, 1.30, 0.035, DK, 0.3)
	return k

static func wtable() -> MeshKit:
	var k := MeshKit.new()
	_b(k, -1.05, 0.71, -0.50, 1.05, 0.75, 0.50, Color(0.80, 0.70, 0.54), 0.42, 0, "nsewtb")
	for x: float in [-0.95, 0.90]:
		_b(k, x, 0, -0.42, x + 0.05, 0.71, 0.42, Color(0.86, 0.86, 0.85), 0.4)
	for x: float in [-0.52, 0.52]:
		_chair(k, x, 0.74, 1.0, Color(0.80, 0.82, 0.82))
		_chair(k, x, -0.74, -1.0, Color(0.14, 0.34, 0.44))
	_b(k, 0.30, 0.75, 0.10, 0.62, 0.765, 0.34, Color(0.60, 0.62, 0.64), 0.3, 0.6)
	k.obox("flat", Transform3D(Basis(Vector3.RIGHT, -0.3), Vector3(0.46, 0.87, 0.07)), Vector3(0.32, 0.22, 0.01), DK, Vector2(0.3, 0))
	_b(k, -0.66, 0.75, -0.30, -0.44, 0.78, -0.10, Color(0.60, 0.16, 0.12), 0.8)
	_b(k, -0.64, 0.78, -0.29, -0.46, 0.80, -0.12, Color(0.14, 0.24, 0.44), 0.8)
	k.tube("flat", Vector3(-0.1, 0.75, 0.2), Vector3(-0.1, 0.92, 0.2), 0.03, 0.03, 8, Color(0.20, 0.46, 0.60), Vector2(0.45, 0), true)
	return k

static func office() -> MeshKit:
	var k := MeshKit.new()
	_b(k, -0.72, 0.71, -0.62, 0.72, 0.75, 0.06, Color(0.76, 0.66, 0.50), 0.45, 0, "nsewtb")
	_b(k, -0.70, 0, -0.60, -0.66, 0.71, 0.04, W, 0.6)
	_b(k, 0.28, 0, -0.60, 0.70, 0.70, 0.02, W, 0.6)
	_b(k, -0.72, 0.75, -0.64, 0.72, 1.18, -0.61, Color(0.44, 0.54, 0.60), 0.9)
	_b(k, -0.30, 0.86, -0.42, 0.26, 1.20, -0.40, DK, 0.25)
	_b(k, -0.06, 0.75, -0.42, 0.02, 0.88, -0.40, DK, 0.4)
	_b(k, -0.24, 0.75, -0.18, 0.18, 0.77, -0.04, Color(0.14, 0.14, 0.15), 0.6)
	_b(k, 0.36, 0.75, -0.50, 0.62, 0.86, -0.20, Color(0.80, 0.78, 0.72), 0.9)
	_chair(k, -0.05, 0.38, 1.0, Color(0.06, 0.07, 0.08))
	return k

static func piano() -> MeshKit:
	var k := MeshKit.new()
	var c := Color(0.02, 0.02, 0.022)
	_b(k, -0.75, 0, -0.60, 0.75, 1.20, -0.26, c, 0.43)
	_b(k, -0.75, 0.62, -0.26, 0.75, 0.70, 0.02, c, 0.43, 0, "nsewtb")
	_b(k, -0.66, 0.70, -0.20, 0.66, 0.715, -0.02, W, 0.45)
	for i in 36:
		if i % 7 != 2 and i % 7 != 6:
			_b(k, -0.64 + i * 0.0362, 0.715, -0.20, -0.62 + i * 0.0362, 0.727, -0.09, c, 0.5)
	for x: float in [-0.73, 0.66]:
		_b(k, x, 0, -0.04, x + 0.07, 0.62, 0.02, c, 0.43)
	_b(k, -0.40, 0.44, 0.34, 0.40, 0.50, 0.68, Color(0.05, 0.04, 0.04), 0.6)
	for x: float in [-0.36, 0.32]:
		_b(k, x, 0, 0.38, x + 0.04, 0.44, 0.64, c, 0.43)
	_b(k, -0.22, 0.98, -0.26, 0.22, 1.24, -0.23, W, 0.8)
	return k

static func easel() -> MeshKit:
	var k := MeshKit.new()
	for x: float in [-0.24, 0.24]:
		k.tube("flat", Vector3(x, 0, 0.18), Vector3(x * 0.3, 1.5, -0.04), 0.016, 0.016, 6, WD)
	k.tube("flat", Vector3(0, 0, -0.42), Vector3(0, 1.4, -0.04), 0.016, 0.016, 6, WD)
	var b := Basis(Vector3.RIGHT, -0.15)
	k.obox("flat", Transform3D(b, Vector3(0, 0.98, 0.07)), Vector3(0.52, 0.68, 0.025), W, Vector2(0.9, 0))
	for q: Array in [[-0.08, 1.10, 0.30, 0.22, Color(0.36, 0.56, 0.74)], [0.05, 0.86, 0.36, 0.20, Color(0.42, 0.52, 0.22)], [0.10, 1.0, 0.12, 0.22, Color(0.66, 0.30, 0.18)]]:
		k.obox("flat", Transform3D(b, Vector3(q[0], q[1], 0.09 - (q[1] - 0.98) * 0.15)), Vector3(q[2], q[3], 0.01), q[4], Vector2(0.9, 0))
	k.tube("flat", Vector3(0, 0.42, 0.62), Vector3(0, 0.46, 0.62), 0.16, 0.16, 10, WD, Vector2(0.6, 0), true)
	k.tube("flat", Vector3(0, 0, 0.62), Vector3(0, 0.42, 0.62), 0.10, 0.05, 8, WD)
	return k

static func printer3d() -> MeshKit:
	var k := MeshKit.new()
	_b(k, -0.7, 0.72, -0.34, 0.7, 0.76, 0.34, W, 0.5, 0, "nsewtb")
	for x: float in [-0.66, 0.62]:
		_b(k, x, 0, -0.30, x + 0.04, 0.72, 0.30, ST, 0.4, 0.5)
	for s: float in [-0.36, 0.34]:
		for x: float in [-0.24, 0.21]:
			for z: float in [-0.22, 0.19]:
				_b(k, s + x, 0.76, z, s + x + 0.03, 1.30, z + 0.03, DK, 0.4, 0.5)
		_b(k, s - 0.25, 1.28, -0.23, s + 0.25, 1.33, 0.23, DK, 0.5, 0, "nsewtb")
		_b(k, s - 0.25, 0.76, -0.23, s + 0.25, 0.82, 0.23, DK, 0.5)
		k.tube("flat", Vector3(s, 0.83, 0), Vector3(s, 0.98, 0), 0.08, 0.04, 9, Color(0.86, 0.42, 0.05) if s < 0 else Color(0.10, 0.50, 0.60), Vector2(0.5, 0), true)
		_b(k, s - 0.05, 1.02, -0.05, s + 0.05, 1.10, 0.05, ST, 0.4, 0.5, "nsewtb")
	return k

static func xshelf() -> MeshKit:
	var k := MeshKit.new()
	for x: float in [-0.98, 0.94]:
		for z: float in [-0.28, 0.24]:
			_b(k, x, 0, z, x + 0.04, 2.0, z + 0.04, Color(0.14, 0.30, 0.56), 0.5)
	for i in 4:
		var y := 0.12 + i * 0.52
		_b(k, -0.98, y, -0.28, 0.98, y + 0.03, 0.28, Color(0.80, 0.60, 0.14) if i % 2 else ST, 0.5, 0, "nsewtb")
		var x := -0.92
		var j := i * 3
		while x < 0.62:
			var w := 0.16 + fmod(j * 0.37, 0.24)
			var h := 0.12 + fmod(j * 0.53, 0.24)
			_b(k, x, y + 0.03, -0.20, x + w, y + 0.03 + h, 0.16 + fmod(j * 0.21, 0.08), [Color(0.58, 0.42, 0.26), Color(0.66, 0.50, 0.32), Color(0.82, 0.82, 0.80), Color(0.10, 0.11, 0.12)][j % 4], 0.9)
			x += w + 0.03
			j += 1
	return k

static func seat() -> MeshKit:
	var k := MeshKit.new()
	_b(k, -0.22, 0.14, -0.20, 0.22, 0.19, 0.20, Color(0.9, 0.9, 0.9), 0.5, 0, "nsewtb")
	_b(k, -0.22, 0.19, -0.23, 0.22, 0.52, -0.19, Color(0.9, 0.9, 0.9), 0.5)
	return k

## 篮球架，正面 +Z
static func hoop() -> MeshKit:
	var k := MeshKit.new()
	_b(k, -0.5, 0, -1.8, 0.5, 0.36, -0.6, Color(0.10, 0.22, 0.46), 0.6)
	k.tube("flat", Vector3(0, 0.3, -1.3), Vector3(0, 2.9, -0.7), 0.09, 0.07, 10, Color(0.10, 0.22, 0.46), Vector2(0.5, 0))
	k.tube("flat", Vector3(0, 2.85, -0.72), Vector3(0, 3.2, 0.0), 0.06, 0.05, 8, Color(0.10, 0.22, 0.46), Vector2(0.5, 0))
	_b(k, -0.9, 2.90, 0.0, 0.9, 3.95, 0.04, Color(0.84, 0.88, 0.90), 0.43, 0, "nsewtb")
	for q: Array in [[-0.30, 3.05, 0.30, 3.09], [-0.30, 3.48, 0.30, 3.52], [-0.30, 3.05, -0.26, 3.52], [0.26, 3.05, 0.30, 3.52], [-0.9, 2.90, 0.9, 2.94], [-0.9, 3.91, 0.9, 3.95]]:
		_b(k, q[0], q[1], 0.04, q[2], q[3], 0.045, Color(0.70, 0.10, 0.06), 0.6, 0, "s")
	var c := Vector3(0, 3.05, 0.30)
	for i in 16:
		var a := TAU * i / 16.0
		var b := TAU * (i + 1) / 16.0
		var p := c + Vector3(cos(a), 0, sin(a)) * 0.23
		var q := c + Vector3(cos(b), 0, sin(b)) * 0.23
		k.tube("flat", p, q, 0.011, 0.011, 5, Color(0.86, 0.26, 0.05), Vector2(0.45, 0))
		k.tube("flat", p, c + Vector3(cos(b), 0, sin(b)) * 0.14 + Vector3(0, -0.42, 0), 0.004, 0.004, 3, W)
		k.tube("flat", q, c + Vector3(cos(a), 0, sin(a)) * 0.14 + Vector3(0, -0.42, 0), 0.004, 0.004, 3, W)
	return k

## 单位高度的白圆柱，半径 0.2，摆放时拉伸
static func col() -> MeshKit:
	var k := MeshKit.new()
	k.tube("flat", Vector3.ZERO, Vector3.UP, 0.2, 0.2, 18, Color(0.88, 0.88, 0.87), Vector2(0.5, 0))
	return k

## 单座方沙发，颜色由实例定。+Z 是正面
static func msofa() -> MeshKit:
	var k := MeshKit.new()
	var c := Color(1, 1, 1)
	k.loft("flat", [MeshKit.rr(Vector3(0, 0.08, 0), Vector3.RIGHT, Vector3.BACK, 0.43, 0.43, 16, 0.3), MeshKit.rr(Vector3(0, 0.38, 0), Vector3.RIGHT, Vector3.BACK, 0.44, 0.44, 16, 0.3), MeshKit.rr(Vector3(0, 0.44, 0.03), Vector3.RIGHT, Vector3.BACK, 0.40, 0.38, 16, 0.3)], c, Vector2(0.6, 0))
	k.loft("flat", [MeshKit.rr(Vector3(0, 0.36, -0.31), Vector3.RIGHT, Vector3.BACK, 0.43, 0.12, 14, 0.4), MeshKit.rr(Vector3(0, 0.76, -0.36), Vector3.RIGHT, Vector3.BACK, 0.41, 0.08, 14, 0.4)], c, Vector2(0.6, 0))
	for x: float in [-0.36, 0.32]:
		for z: float in [-0.36, 0.32]:
			_b(k, x, 0, z, x + 0.04, 0.08, z + 0.04, DK)
	return k

static func pouf() -> MeshKit:
	var k := MeshKit.new()
	k.loft("flat", [MeshKit.rr(Vector3(0, 0.0, 0), Vector3.RIGHT, Vector3.BACK, 0.22, 0.22, 18), MeshKit.rr(Vector3(0, 0.06, 0), Vector3.RIGHT, Vector3.BACK, 0.25, 0.25, 18), MeshKit.rr(Vector3(0, 0.38, 0), Vector3.RIGHT, Vector3.BACK, 0.25, 0.25, 18), MeshKit.rr(Vector3(0, 0.44, 0), Vector3.RIGHT, Vector3.BACK, 0.20, 0.20, 18)], Color(1, 1, 1), Vector2(0.8, 0))
	return k

## 吧凳。坐面 0.47，和别的椅子一样高，坐姿才对得上
static func barstool() -> MeshKit:
	var k := MeshKit.new()
	k.loft("flat", [MeshKit.rr(Vector3(0, 0.43, 0), Vector3.RIGHT, Vector3.BACK, 0.18, 0.18, 16), MeshKit.rr(Vector3(0, 0.47, 0), Vector3.RIGHT, Vector3.BACK, 0.18, 0.18, 16)], Color(1, 1, 1), Vector2(0.5, 0))
	for a: float in [-1.0, 1.0]:
		for b: float in [-1.0, 1.0]:
			k.tube("flat", Vector3(a * 0.18, 0, b * 0.18), Vector3(a * 0.11, 0.44, b * 0.11), 0.012, 0.012, 6, DK, Vector2(0.4, 0.4))
	return k

## 黄铜圆桌配两把米白椅子
static func rtable() -> MeshKit:
	var k := MeshKit.new()
	var br := Color(0.62, 0.44, 0.18)
	k.tube("flat", Vector3(0, 0.71, 0), Vector3(0, 0.74, 0), 0.34, 0.34, 24, br, Vector2(0.3, 0.7), true)
	k.tube("flat", Vector3(0, 0.02, 0), Vector3(0, 0.71, 0), 0.03, 0.03, 10, br, Vector2(0.3, 0.7))
	k.tube("flat", Vector3(0, 0, 0), Vector3(0, 0.02, 0), 0.22, 0.22, 20, br, Vector2(0.3, 0.7), true)
	for s: float in [-1.0, 1.0]:
		var c := Color(0.82, 0.77, 0.68)
		k.loft("flat", [MeshKit.rr(Vector3(s * 0.62, 0.42, 0), Vector3.RIGHT, Vector3.BACK, 0.22, 0.22, 14), MeshKit.rr(Vector3(s * 0.62, 0.47, 0), Vector3.RIGHT, Vector3.BACK, 0.22, 0.22, 14)], c, Vector2(0.7, 0))
		k.loft("flat", [MeshKit.rr(Vector3(s * 0.83, 0.46, 0), Vector3.RIGHT, Vector3.BACK, 0.03, 0.22, 12), MeshKit.rr(Vector3(s * 0.87, 0.80, 0), Vector3.RIGHT, Vector3.BACK, 0.025, 0.19, 12)], c, Vector2(0.7, 0))
		for a: float in [-0.16, 0.16]:
			for b: float in [-0.16, 0.16]:
				_b(k, s * 0.62 + a - 0.012, 0, b - 0.012, s * 0.62 + a + 0.012, 0.42, b + 0.012, br, 0.3, 0.7, "nsew")
	return k

## 动感单车，黑架黄件
static func spin() -> MeshKit:
	var k := MeshKit.new()
	var ye := Color(0.90, 0.66, 0.04)
	for z: float in [-0.52, 0.52]:
		_b(k, -0.26, 0, z - 0.03, 0.26, 0.06, z + 0.03, DK)
	k.tube("flat", Vector3(0, 0.06, -0.50), Vector3(0, 0.40, 0.10), 0.035, 0.035, 8, DK, Vector2(0.4, 0.2))
	k.tube("flat", Vector3(0, 0.06, 0.50), Vector3(0, 1.08, 0.36), 0.035, 0.03, 8, DK, Vector2(0.4, 0.2))
	k.tube("flat", Vector3(0, 0.30, 0.0), Vector3(0, 0.98, -0.30), 0.035, 0.028, 8, DK, Vector2(0.4, 0.2))
	k.tube("flat", Vector3(-0.03, 0.34, 0.34), Vector3(0.03, 0.34, 0.34), 0.25, 0.25, 20, ye, Vector2(0.35, 0.2), true)
	k.tube("flat", Vector3(-0.05, 0.36, -0.02), Vector3(0.05, 0.36, -0.02), 0.11, 0.11, 14, ye, Vector2(0.4, 0), true)
	k.loft("flat", [MeshKit.rr(Vector3(0, 0.98, -0.32), Vector3.RIGHT, Vector3.BACK, 0.10, 0.14, 12), MeshKit.rr(Vector3(0, 1.03, -0.32), Vector3.RIGHT, Vector3.BACK, 0.08, 0.13, 12)], DK, Vector2(0.7, 0))
	for x: float in [-0.20, 0.20]:
		k.tube("flat", Vector3(x, 1.08, 0.36), Vector3(x, 1.12, 0.58), 0.018, 0.018, 8, DK, Vector2(0.7, 0), true)
	k.tube("flat", Vector3(-0.21, 1.08, 0.36), Vector3(0.21, 1.08, 0.36), 0.018, 0.018, 8, DK, Vector2(0.7, 0), true)
	_b(k, -0.06, 1.12, 0.38, 0.06, 1.20, 0.40, DK, 0.3)
	return k

## 划船机，橙黑
static func rower() -> MeshKit:
	var k := MeshKit.new()
	var og := Color(0.88, 0.32, 0.04)
	_b(k, -0.05, 0.28, -1.05, 0.05, 0.36, 0.70, Color(0.16, 0.16, 0.17), 0.4, 0.3, "nsewtb")
	_b(k, -0.28, 0, -1.05, 0.28, 0.06, -0.97, DK)
	_b(k, -0.03, 0.06, -1.04, 0.03, 0.28, -0.98, DK)
	_b(k, -0.28, 0, 0.92, 0.28, 0.06, 1.00, DK)
	k.tube("flat", Vector3(-0.09, 0.42, 0.86), Vector3(0.09, 0.42, 0.86), 0.32, 0.32, 20, og, Vector2(0.45, 0), true)
	_b(k, -0.17, 0.36, -0.55, 0.17, 0.42, -0.25, DK, 0.7)
	for x: float in [-0.20, 0.10]:
		k.obox("flat", Transform3D(Basis(Vector3.RIGHT, -0.7), Vector3(x + 0.05, 0.32, 0.42)), Vector3(0.11, 0.03, 0.30), DK, Vector2(0.7, 0))
	k.tube("flat", Vector3(0, 0.60, 0.80), Vector3(0, 0.98, 0.62), 0.02, 0.02, 8, DK, Vector2(0.4, 0.3))
	_b(k, -0.11, 0.94, 0.56, 0.11, 1.10, 0.60, DK, 0.3)
	k.tube("flat", Vector3(-0.22, 0.52, 0.50), Vector3(0.22, 0.52, 0.50), 0.015, 0.015, 8, og, Vector2(0.6, 0), true)
	return k
