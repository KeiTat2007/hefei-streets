class_name TrackShow
extends Node3D
## 赛道上的叠加物：检查点光门、起终点、地面引导箭头。只是叠上去的，不改地图，也没有碰撞。

const AHEAD := 44                      ## 引导箭头最多画多少个，每个隔 6 米一格半
const TEAL := Color(0.16, 0.78, 0.88)
const NEXT := Color(1.0, 0.62, 0.12)
const FIN := Color(0.92, 0.94, 1.0)

var race: Race
var track: RaceTrack
var gates: Array[MeshInstance3D] = []          ## 下一道、再下一道
var sign_: Array[Label3D] = []
var mats: Array[ShaderMaterial] = []
var shown := [-9, -9]
var line_n: Node3D                             ## 起终点的格子带和龙门
var guide: MultiMeshInstance3D
var hint := 0
var prof: PackedFloat32Array
var pulse := 0.0
var ghost: Node3D

func _ready() -> void:
	for i in 2:
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/gate.gdshader")
		mats.append(m)
		var g := MeshInstance3D.new()
		g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		g.visible = false
		add_child(g)
		gates.append(g)
		var l := Label3D.new()
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		l.font = UiKit.bold()
		l.font_size = 96
		l.pixel_size = 0.016
		l.outline_size = 22
		l.outline_modulate = Color(0, 0, 0, 0.7)
		l.shaded = false
		l.visible = false
		add_child(l)
		sign_.append(l)
	guide = MultiMeshInstance3D.new()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.instance_count = AHEAD
	mm.mesh = _chevron()
	guide.multimesh = mm
	guide.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	guide.custom_aabb = AABB(Vector3(-1500, -50, -1500), Vector3(3000, 100, 3000))
	guide.visible = false
	add_child(guide)

static func _chevron() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var w := 0.85
	for s: float in [-1.0, 1.0]:
		var q := [Vector3(0, 0, -0.75), Vector3(s * w, 0, 0.15), Vector3(s * w, 0, 0.72), Vector3(0, 0, -0.18)]
		for k: int in [0, 1, 2, 0, 2, 3]:
			st.set_normal(Vector3.UP)
			st.add_vertex(q[k])
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/guide.gdshader")
	m.render_priority = 2
	st.set_material(m)
	return st.commit()

func build(t: RaceTrack) -> void:
	track = t
	shown = [-9, -9]
	hint = t.start_i
	prof = PackedFloat32Array()
	RaceFx.clear_marks()
	if line_n:
		line_n.queue_free()
	line_n = Node3D.new()
	add_child(line_n)
	_checker(t.start_i, t._start_w(0), t._start_w(1), "起点" if not t.closed else "起点 / 终点", t.closed)
	if not t.closed:
		var g := t.gate(t.gates() - 1)
		_checker(g.i, g.l, g.r, "终点", true)
	for i in 2:
		gates[i].visible = false
		sign_[i].visible = false

func _y(p: Vector3) -> float:
	var y := race._floor(p)
	return y if absf(y - p.y) < 2.5 else p.y

## 起点和终点：地上一条黑白格，上面一道龙门
func _checker(i: int, l: float, r: float, text: String, arch: bool) -> void:
	var li := track.line
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 12
	var t := Vector3(li.t[i].x, 0, li.t[i].y)
	var ps := []
	for k in n + 1:
		var a := li.side(i, lerpf(-l, r, float(k) / n))
		var row := []
		for z: float in [-0.9, 0.9]:
			var q := a + t * z
			q.y = _y(q) + 0.035
			row.append(q)
		ps.append(row)
	for k in n:
		var u0 := lerpf(0.0, (l + r) / 0.6, float(k) / n)
		var u1 := lerpf(0.0, (l + r) / 0.6, float(k + 1) / n)
		for v: Array in [[ps[k][0], Vector2(u0, 0)], [ps[k + 1][0], Vector2(u1, 0)], [ps[k + 1][1], Vector2(u1, 3)], [ps[k][0], Vector2(u0, 0)], [ps[k + 1][1], Vector2(u1, 3)], [ps[k][1], Vector2(u0, 3)]]:
			st.set_normal(Vector3.UP)
			st.set_uv(v[1])
			st.add_vertex(v[0])
	var h := 3.0 if track.low_at(i) else 5.6
	if arch:
		var a := li.side(i, -l)
		var b := li.side(i, r)
		var top := maxf(_y(a), _y(b)) + h
		for z: float in [-0.12, 0.12]:
			var o := t * z
			var c: Array = [Vector3(a.x, top - 0.95, a.z) + o, Vector3(b.x, top - 0.95, b.z) + o, Vector3(b.x, top, b.z) + o, Vector3(a.x, top, a.z) + o]
			var ul := (l + r) / 0.48
			for k: int in [0, 1, 2, 0, 2, 3]:
				st.set_normal(t * signf(z))
				st.set_uv([Vector2(0, 0), Vector2(ul, 0), Vector2(ul, 2), Vector2(0, 2)][k])
				st.add_vertex(c[k])
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/finish.gdshader")
	mi.material_override = m
	line_n.add_child(mi)
	if arch:
		var post := MeshKit.new()
		for s: float in [-l, r]:
			var p := li.side(i, s)
			var y := _y(p)
			post.box("flat", Vector3(p.x - 0.11, y - 0.2, p.z - 0.11), Vector3(p.x + 0.11, y + h, p.z + 0.11), Color(0.10, 0.11, 0.13), Vector2(0.5, 0.3), "nsewt")
		var pm := MeshInstance3D.new()
		pm.mesh = post.single({"flat": WorldMats.get_mat("flat")})
		line_n.add_child(pm)
	var lb := Label3D.new()
	lb.text = text
	lb.font = UiKit.bold()
	lb.font_size = 90
	lb.pixel_size = 0.0085
	lb.outline_size = 18
	lb.modulate = UiKit.AMBER
	lb.position = li.p[i] + Vector3(0, h + 0.55, 0)
	lb.rotation.y = li.yaw_at(i)
	line_n.add_child(lb)

## 一道光门：两根光柱、中间淡淡的光幕、顶上一道横梁
func _gate_mesh(i: int) -> ArrayMesh:
	var g := track.gate(i)
	var li := track.line
	var h := 3.0 if track.low_at(g.i) else 6.5
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ends := []
	for s: float in [-float(g.l), float(g.r), (float(g.r) - float(g.l)) * 0.5]:
		var p := li.side(g.i, s)
		p.y = _y(p)
		var beam := ends.size() == 2                           # 中间那根高光柱：离远了、被树挡住时也找得到
		if beam and track.low_at(g.i):
			break
		ends.append(p)
		var rad := 0.30 if not beam else 1.1
		var tall := h * 1.35 if not beam else 60.0
		for k in 10:
			var a := TAU * k / 10.0
			var b := TAU * (k + 1) / 10.0
			for v: Array in [[a, 0], [b, 0], [b, 1], [a, 0], [b, 1], [a, 1]]:
				var d := Vector3(cos(v[0]), 0, sin(v[0]))
				st.set_normal(d)
				st.set_uv(Vector2(0, v[1]))
				st.set_uv2(Vector2(3 if beam else 0, 0))
				st.add_vertex(p + d * rad + Vector3(0, -0.2 + (tall + 0.2) * float(v[1]), 0))
	var n := 10
	var t := Vector3(li.t[g.i].x, 0, li.t[g.i].y)
	for part: int in [1, 2]:
		for k in n:
			var c := []
			for q: float in [float(k) / n, float(k + 1) / n]:
				var p := li.side(g.i, lerpf(-float(g.l), float(g.r), q))
				var y := _y(p) if part == 1 else 0.0
				var top := lerpf(ends[0].y, ends[1].y, q) + h
				c.append(Vector3(p.x, y if part == 1 else top - 0.28, p.z))
				c.append(Vector3(p.x, top if part == 1 else top, p.z))
			for v: Array in [[c[0], 0], [c[2], 0], [c[3], 1], [c[0], 0], [c[3], 1], [c[1], 1]]:
				st.set_normal(t)
				st.set_uv(Vector2(0, v[1]))
				st.set_uv2(Vector2(part, 0))
				st.add_vertex(v[0])
	return st.commit()

func tick(dt: float) -> void:
	if track == null or race.state == Race.LOBBY:
		visible = false
		return
	visible = true
	pulse += dt
	var r := race.my_row()
	if r == null or r.fin >= 0.0 or r.out != "":
		r = null
		var c := race.cam_car()
		for o in race.rows:
			if c and race.racer(o) == c:
				r = o
	_gates(r)
	_guide(r)

func _gates(r: Race.Row) -> void:
	var over := r == null or race.mode == "free" or r.fin >= 0.0 or race.state == Race.DONE
	for k in 2:
		var g := -1
		if not over:
			g = r.next + k
			if g >= track.gates():
				g = g - track.gates() if r.lap < race.laps else -1
		if g != shown[k]:
			shown[k] = g
			gates[k].visible = g >= 0
			sign_[k].visible = g >= 0
			if g >= 0:
				gates[k].mesh = _gate_mesh(g)
				gates[k].material_override = mats[k]
				var last: bool = g == track.gates() - 1 and r.lap >= race.laps - (0 if k == 0 or r.next <= g else 1)
				var col := FIN if last else (NEXT if k == 0 else TEAL)
				mats[k].set_shader_parameter("tint", Color(col.r, col.g, col.b))
				var q := track.gate(g)
				var h := 3.0 if track.low_at(q.i) else 6.5
				sign_[k].text = ("终点" if last else (String(q.n) if String(q.n) != "" else "检查点")) + ("" if last else "  %d/%d" % [g + 1, track.gates()])
				sign_[k].position = track.line.side(q.i, (float(q.r) - float(q.l)) * 0.5) + Vector3(0, h + 1.0, 0)
				sign_[k].modulate = col.lerp(Color.WHITE, 0.35)
	mats[0].set_shader_parameter("power", 1.0 + 0.18 * sin(pulse * 5.0))
	mats[1].set_shader_parameter("power", 0.42)
	sign_[1].modulate.a = 0.55

## 沿推荐线画箭头：青色照开，橙色该收油，红色该刹车
func _guide(r: Race.Row) -> void:
	var on: int = Settings.race_ui.guide
	guide.visible = on >= 2 and r != null and race.pilot == null and race.state != Race.DONE
	if not guide.visible:
		return
	var c := race.racer(r)
	var li := track.line
	if prof.is_empty() or guide.get_meta("k", "") != c.key:
		guide.set_meta("k", c.key)
		prof = li.speeds(c.key, 0.90, 0.72)
	var pr := li.project(c.global_position, hint, 12, 30)
	if float(pr[3]) > 30.0:
		pr = li.project(c.global_position, li.find(c.global_position), 2, 2)
	hint = pr[0]
	var v := c.vel.length()
	var br := float(c.m.brake) * 0.75
	var mm := guide.multimesh
	var first := hint - hint % 2 + 2
	for k in AHEAD:
		var i := first + k * 2
		if not li.closed and i >= li.n - 1:
			mm.set_instance_transform(k, Transform3D(Basis().scaled(Vector3.ZERO), Vector3.ZERO))
			continue
		var j := li.ix(i)
		var p := li.p[j]
		var q := li.p[li.ix(j + 1)]
		var z := (p - q).normalized()
		var x := Vector3.UP.cross(z).normalized()
		mm.set_instance_transform(k, Transform3D(Basis(x, z.cross(x), z), p + Vector3(0, 0.07, 0)))
		var dist := maxf(0.0, (i - hint) * RaceTrack.STEP - 3.0)
		var need := sqrt(prof[j] * prof[j] + 2.0 * br * dist)
		var col := Color(0.20, 0.85, 0.80, 0.52)
		if v > need * 0.99:
			col = Color(1.0, 0.16, 0.08, 0.80)
		elif v > need * 0.88 or v > prof[j] * 1.06:
			col = Color(1.0, 0.66, 0.10, 0.70)
		mm.set_instance_color(k, col)
