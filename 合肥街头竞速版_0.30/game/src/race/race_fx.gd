class_name RaceFx
extends Node3D
## 轮胎烟、扬尘、火花、氮气火焰和胎痕。胎痕全场共用一个环形缓冲，旧的自动被新的盖掉。

const MARKS := 1400
static var marks: MultiMeshInstance3D
static var mark_i := 0
static var _smoke_mat: StandardMaterial3D
static var _spark_mat: StandardMaterial3D
static var _flame_mat: StandardMaterial3D

var v: RacerView
var smoke: Array[CPUParticles3D] = []
var sparks: CPUParticles3D
var flames: Array[MeshInstance3D] = []
var last: Array[Vector3] = [Vector3.INF, Vector3.INF]
var t := 0.0
var spark_cd := 0.0

static func soft() -> GradientTexture2D:
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.set_color(1, Color(1, 1, 1, 0))
	g.add_point(0.45, Color(1, 1, 1, 0.45))
	var x := GradientTexture2D.new()
	x.gradient = g
	x.width = 64
	x.height = 64
	x.fill = GradientTexture2D.FILL_RADIAL
	x.fill_from = Vector2(0.5, 0.5)
	x.fill_to = Vector2(0.5, 0.0)
	return x

func _ready() -> void:
	if _smoke_mat == null:
		_smoke_mat = StandardMaterial3D.new()
		_smoke_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_smoke_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_smoke_mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		_smoke_mat.billboard_keep_scale = true                 # 不加的话，还没轮到的粒子会以原尺寸、黑色停在轮子上
		_smoke_mat.vertex_color_use_as_albedo = true
		_smoke_mat.albedo_texture = soft()
		_smoke_mat.disable_receive_shadows = true
		_spark_mat = StandardMaterial3D.new()
		_spark_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_spark_mat.albedo_color = Color(3.2, 1.9, 0.7)
		_flame_mat = StandardMaterial3D.new()
		_flame_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_flame_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_flame_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		_flame_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		_flame_mat.vertex_color_use_as_albedo = true
	for i in 2:
		var p := CPUParticles3D.new()
		p.amount = 22
		p.lifetime = 0.95
		p.local_coords = false
		p.emitting = false
		p.direction = Vector3(0, 1, 0)
		p.spread = 35.0
		p.initial_velocity_min = 0.4
		p.initial_velocity_max = 1.3
		p.gravity = Vector3(0, 0.7, 0)
		p.damping_min = 0.6
		p.damping_max = 1.2
		p.scale_amount_min = 0.8
		p.scale_amount_max = 1.5
		var c := Curve.new()
		c.max_value = 3.0
		c.add_point(Vector2(0, 0.45))
		c.add_point(Vector2(1, 2.0))
		p.scale_amount_curve = c
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 0.0))
		g.set_color(1, Color(1, 1, 1, 0.0))
		g.add_point(0.12, Color(1, 1, 1, 0.42))
		p.color_ramp = g
		var q := QuadMesh.new()
		q.size = Vector2(0.75, 0.75)
		q.material = _smoke_mat
		p.mesh = q
		p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		p.position = Vector3((-1.0 if i == 0 else 1.0) * (float(v.r.m.w) * 0.5 - 0.15) if not v.r.bike else 0.0, 0.12, float(v.r.m.base) * 0.5)
		add_child(p)
		smoke.append(p)
	sparks = CPUParticles3D.new()
	sparks.amount = 26
	sparks.lifetime = 0.45
	sparks.one_shot = true
	sparks.explosiveness = 0.85
	sparks.emitting = false
	sparks.local_coords = false
	sparks.direction = Vector3(0, 0.7, 0)
	sparks.spread = 75.0
	sparks.initial_velocity_min = 3.0
	sparks.initial_velocity_max = 8.0
	sparks.gravity = Vector3(0, -14, 0)
	sparks.particle_flag_align_y = true
	sparks.scale_amount_min = 0.5
	sparks.scale_amount_max = 1.2
	var b := BoxMesh.new()
	b.size = Vector3(0.018, 0.16, 0.018)
	b.material = _spark_mat
	sparks.mesh = b
	sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sparks)
	var ends: Array = {"swift": [Vector3(0.355, 0.30, 2.24), Vector3(-0.355, 0.30, 2.24)], "gale": [Vector3(0.12, 0.47, 2.30), Vector3(-0.12, 0.47, 2.30)], "cloud": [Vector3(0.52, 0.29, 2.22), Vector3(-0.52, 0.29, 2.22)], "lynx": [Vector3(0.50, 0.32, 2.06), Vector3(-0.50, 0.32, 2.06)], "hawk": [Vector3(-0.184, 0.47, 0.65)], "hare": [Vector3(-0.146, 0.842, 0.75)]}[v.r.key]
	for e: Vector3 in ends:
		var f := MeshInstance3D.new()
		f.mesh = _flame_mesh()
		f.position = e
		f.visible = false
		f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		v.tilt.add_child(f)
		flames.append(f)

static func _flame_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for layer: Array in [[0.060, 0.85, Color(0.10, 0.25, 1.0, 0.75)], [0.034, 0.48, Color(0.9, 0.95, 1.0, 0.9)]]:
		var r: float = layer[0]
		for i in 10:
			var a := TAU * i / 10.0
			var b := TAU * (i + 1) / 10.0
			var col: Color = layer[2]
			var mid := col
			st.set_color(mid)
			st.add_vertex(Vector3(cos(a) * r, sin(a) * r, 0.0))
			st.set_color(mid)
			st.add_vertex(Vector3(cos(b) * r, sin(b) * r, 0.0))
			st.set_color(Color(col.r, col.g, col.b, 0.0))
			st.add_vertex(Vector3(0, 0, layer[1]))
	st.set_material(_flame_mat)
	return st.commit()

func stop() -> void:
	for p in smoke:
		p.emitting = false
	for f in flames:
		f.visible = false
	last = [Vector3.INF, Vector3.INF]

static func _marks(at: Node) -> void:
	if is_instance_valid(marks):
		return
	marks = MultiMeshInstance3D.new()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.instance_count = MARKS
	var q := PlaneMesh.new()
	q.size = Vector2(1, 1)
	var m := StandardMaterial3D.new()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
	m.roughness = 0.75
	m.vertex_color_use_as_albedo = true
	m.albedo_color = Color(0.012, 0.012, 0.013)
	m.render_priority = 1
	q.material = m
	mm.mesh = q
	for i in MARKS:
		mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ZERO), Vector3(0, -500, 0)))
		mm.set_instance_color(i, Color(1, 1, 1, 0))
	marks.multimesh = mm
	marks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	marks.custom_aabb = AABB(Vector3(-1200, -20, -1200), Vector3(2600, 60, 2600))
	mark_i = 0
	at.add_child(marks)

static func clear_marks() -> void:
	if is_instance_valid(marks):
		for i in MARKS:
			marks.multimesh.set_instance_color(i, Color(1, 1, 1, 0))

func tick(dt: float) -> void:
	var r := v.r
	t += dt
	spark_cd -= dt
	var hv := Vector2(r.vel.x, r.vel.z).length()
	var slide := clampf(absf(r.slip) * 2.4 - 0.22, 0.0, 1.0) * clampf(hv / 9.0, 0.0, 1.0)
	if r.brake_on and hv > 12.0 or r.hand_on and hv > 4.0:
		slide = maxf(slide, 0.55)
	if r.locked and r.throttle_in > 0.4:                       # 起步前烧胎
		slide = 0.8
	var on_grass := r.off_road > 0.4
	var dust := on_grass and hv > 7.0
	var go := r.grounded and (slide > 0.35 or dust) and r.fall_t <= 0.0
	for i in smoke.size():
		var p := smoke[i]
		if go != p.emitting:
			p.emitting = go
		if go:
			p.color = Color(0.46, 0.40, 0.28, 0.75) if on_grass else Color(0.86, 0.87, 0.90, 0.25 + 0.75 * slide)
	_mark(r, slide if not on_grass else slide * 0.6, hv)
	if r.boost != flames[0].visible:
		for f in flames:
			f.visible = r.boost
	if r.boost:
		for f in flames:
			f.scale = Vector3(1, 1, 1) * (0.85 + 0.35 * randf())
	if r.last_hit > 4.0 and spark_cd <= 0.0 and r.hit_at != Vector3.ZERO:
		spark(r.hit_at)

func spark(p: Vector3) -> void:
	spark_cd = 0.22
	sparks.global_position = p
	sparks.restart()
	sparks.emitting = true

func _mark(r: Racer, k: float, hv: float) -> void:
	if not r.grounded or k < 0.22 or hv < 2.5 and not r.locked or r.fall_t > 0.0:
		last[0] = Vector3.INF
		last[1] = Vector3.INF
		return
	_marks(v.get_parent().get_parent() if v.get_parent() else v)
	var b := v.global_transform
	for i in 2:
		if r.bike and i == 1:
			return
		var p: Vector3 = b * Vector3(0.0 if r.bike else (-1.0 if i == 0 else 1.0) * (float(r.m.w) * 0.5 - 0.15), 0.0, float(r.m.base) * 0.5)
		if last[i] == Vector3.INF:
			last[i] = p
			continue
		var d := p - last[i]
		var l := d.length()
		if l < 0.45:
			continue
		if l < 4.0:
			var z := d / l
			var x := Vector3.UP.cross(z).normalized()
			var y := z.cross(x)
			var c := (p + last[i]) * 0.5 + Vector3(0, 0.022, 0)
			marks.multimesh.set_instance_transform(mark_i, Transform3D(Basis(x * (0.10 if r.bike else 0.19), y, z * l), c))
			marks.multimesh.set_instance_color(mark_i, Color(1, 1, 1, 0.30 + 0.40 * k))
			mark_i = (mark_i + 1) % MARKS
		last[i] = p
