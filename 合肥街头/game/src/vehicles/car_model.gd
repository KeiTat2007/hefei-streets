class_name CarModel
## 车辆模型：网格和展开贴图由 tools/make_cars.py 生成。车头朝 -Z，原点在地面中心。

const KINDS := {
	"sedan": {"len": 4.62, "w": 1.82, "base": 2.70, "r": 0.33, "belt": 0.93, "roof": 1.45, "wheel": "y_33", "plate": [0.44, 0.70], "name": "四座轿车"},
	"hatch": {"len": 4.12, "w": 1.78, "base": 2.58, "r": 0.32, "belt": 0.95, "roof": 1.52, "wheel": "five_32", "plate": [0.40, 0.62], "name": "两厢小车"},
	"suv": {"len": 4.66, "w": 1.90, "base": 2.74, "r": 0.37, "belt": 1.08, "roof": 1.72, "wheel": "y_37", "plate": [0.47, 0.78], "name": "SUV"},
	"van": {"len": 4.40, "w": 1.68, "base": 2.70, "r": 0.30, "belt": 1.06, "roof": 1.90, "wheel": "steel_30", "plate": [0.42, 0.66], "name": "面包车"},
	"bus": {"len": 10.5, "w": 2.50, "base": 5.60, "r": 0.48, "belt": 1.20, "roof": 3.05, "wheel": "steel_48", "plate": [0.50, 0.60], "name": "公交车"},
	"taxi": {"len": 4.62, "w": 1.82, "base": 2.70, "r": 0.33, "belt": 0.93, "roof": 1.45, "wheel": "y_33", "plate": [0.44, 0.70], "name": "出租车", "model": "sedan"},
}
## 座位：主驾在左。0 主驾 1 副驾 2 后左 3 后右
const SEATS := [Vector3(-0.37, 0.0, -0.12), Vector3(0.37, 0.0, -0.12), Vector3(-0.37, 0.0, 0.78), Vector3(0.37, 0.0, 0.78)]
static var _m := {}

static func _shader(n: String, kind := "", tinted := false) -> ShaderMaterial:
	var k := n + kind + str(tinted)
	if not _m.has(k):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/%s.gdshader" % n)
		if kind != "":
			for t: String in (["a", "n", "m"] if n == "car" else ["m"]):
				m.set_shader_parameter("t" + t, load("res://assets/cars/%s_%s.png" % [kind, t]))
		if n == "car":
			m.set_shader_parameter("tinted", tinted)
		_m[k] = m
	return _m[k]

static func part(file: String, node: String) -> Mesh:
	return _mesh(file, node)

static func _mesh(file: String, node: String) -> Mesh:
	var k := file + "/" + node
	if not _m.has(k):
		var r: Node = load("res://assets/cars/%s.glb" % file).instantiate()
		for mi: MeshInstance3D in r.find_children("*", "MeshInstance3D", true, false):
			_m[file + "/" + String(mi.name)] = mi.mesh
		r.free()
	return _m[k]

## 开的车：表面依次是车身、内饰底盘、玻璃
static func body_mesh(kind: String) -> Mesh:
	kind = KINDS[kind].get("model", kind)
	var m := _mesh(kind, "car")
	m.surface_set_material(0, _shader("car", kind))
	m.surface_set_material(1, _shader("car_trim"))
	if m.get_surface_count() > 2:
		m.surface_set_material(2, _shader("car_glass", kind))
	return m

## 出租车顶灯
static func taxi_lamp() -> Node3D:
	if not _m.has("lamp"):
		var k := MeshKit.new()
		k.loft("glow", [MeshKit.rr(Vector3(0, 0.0, 0), Vector3.RIGHT, Vector3.BACK, 0.24, 0.075, 16), MeshKit.rr(Vector3(0, 0.10, 0), Vector3.RIGHT, Vector3.BACK, 0.22, 0.06, 16), MeshKit.rr(Vector3(0, 0.13, 0), Vector3.RIGHT, Vector3.BACK, 0.17, 0.035, 16)])
		_m["lamp"] = k.single({"glow": WorldMats.emissive(Color(0.95, 0.93, 0.80), 0.55)})
	var mi := MeshInstance3D.new()
	mi.mesh = _m["lamp"]
	mi.visibility_range_end = 160.0
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for s: float in [-1.0, 1.0]:
		var l := Label3D.new()
		l.text = "出 租"
		l.font_size = 48
		l.pixel_size = 0.0017
		l.outline_size = 0
		l.modulate = Color(0.62, 0.05, 0.03)
		l.position = Vector3(0, 0.055, s * 0.074)
		l.rotation = Vector3(-0.12 * s, 0.0 if s > 0.0 else PI, 0)
		l.visibility_range_end = 45.0
		mi.add_child(l)
	return mi

## 停着的车：带轮子，颜色来自实例色
static func parked_mesh(kind: String) -> Mesh:
	var m := _mesh(kind, "parked")
	m.surface_set_material(0, _shader("car", kind, true))
	m.surface_set_material(1, _shader("car_trim"))
	m.surface_set_material(2, _shader("car_glass", kind))
	return m

static func wheel_mesh(kind: String) -> Mesh:
	var m := _mesh("wheel_" + String(KINDS[kind].wheel), "wheel")
	m.surface_set_material(0, _shader("car_trim"))
	return m

static func paint(mi: MeshInstance3D, c: Color) -> void:
	var l := c.srgb_to_linear()
	mi.set_instance_shader_parameter("paint", Vector4(l.r, l.g, l.b, 1.0))
