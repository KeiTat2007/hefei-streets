class_name Avatar
extends Node3D
## 人物外观和动画。朝向 -Z，脚底在原点。
## 模型和站姿、走姿来自微软 Rocketbox（MIT），跑跳、开车、跳舞来自 Quaternius UAL（CC0）重定向。
## 眨眼、眼神、微笑、说话张嘴、转头看人都在这里实时算。

## 玩家可选的外观：[人物, 上衣换色(透明=原色), 肤色, 身高比例]
const NO := Color(0, 0, 0, 0)
const OUTFITS := [
	["Male_Adult_10", NO, 0, 0.965],
	["Female_Adult_03", NO, 0, 0.95],
	["Male_Adult_09", NO, 0, 0.975],
	["Female_Adult_12", NO, 0, 0.945],
	["Male_Adult_01", NO, 0, 0.97],
	["Female_Adult_05", NO, 0, 0.955],
	["Male_Adult_08", NO, 0, 0.98],
	["Business_Male_02", NO, 0, 0.975],
	["Female_Adult_02", NO, 0, 0.94],
	["Male_Adult_07", NO, 0, 0.97],
]
const TONES := [Vector3(1.0, 1.0, 1.0), Vector3(1.05, 1.05, 1.04), Vector3(0.93, 0.91, 0.88), Vector3(0.98, 0.99, 0.95)]
const MEN := ["Male_Adult_01", "Male_Adult_02", "Male_Adult_06", "Male_Adult_07", "Male_Adult_08", "Male_Adult_09", "Male_Adult_10", "Male_Adult_13", "Male_Adult_14", "Male_Adult_20", "Business_Male_02", "Business_Male_06", "Male_Adult_09", "Male_Adult_10", "Sports_Male_04"]
const WOMEN := ["Female_Adult_02", "Female_Adult_03", "Female_Adult_05", "Female_Adult_08", "Female_Adult_09", "Female_Adult_12", "Female_Adult_14", "Business_Female_04", "Female_Adult_03", "Female_Adult_12"]
const AUNTS := ["Business_Female_03", "Female_Adult_14", "Female_Adult_09", "Female_Adult_08"]
const LOOPS := ["Idle", "Idle2", "Look", "Yawn", "Walk", "Stroll", "Stride", "WalkPhone", "WalkCall", "Sit", "SitTable", "SitPhone", "Ride", "SitTalk", "Talk", "Listen", "PhoneTalk", "PhoneText", "Drink", "Work",
	"Jog", "Sprint", "Crouch_Idle", "Crouch", "Jump", "Driving", "Dance", "Push", "Swim", "Swim_Idle", "Cycle", "JogLand", "SprintLand", "SitHurt", "Help", "Scold", "Photo"]
## 每段走跑动画里第一只脚着地在周期的哪里 [男, 女]，另一只脚晚半拍
const STRIKE := {"Walk": [0.22, 0.28], "Stride": [0.23, 0.29], "Stroll": [0.22, 0.30], "WalkPhone": [0.22, 0.28], "WalkCall": [0.22, 0.28], "Jog": [0.0, 0.0], "Sprint": [0.0, 0.0], "JogLand": [0.0, 0.0], "SprintLand": [0.0, 0.0], "Crouch": [0.02, 0.10]}
const PHONE := ["Photo", "WalkPhone", "WalkCall", "SitPhone", "PhoneTalk", "PhoneText"]
const TALKY := ["Scold", "Talk", "SitTalk", "PhoneTalk", "WalkCall"]

static var info := {}
static var _scene := {}
static var _mats := {}
static var _libs := {}
static var _bag := {}

var anim: AnimationPlayer
var skel: Skeleton3D
var who := ""
var male := true
var cur := ""
var acc_dt := 0.0
var skip := 0
var hold: Node3D
var phone: Node3D
var step_n := 0                        ## 落脚次数，跟动画里脚着地的时刻走
var _beat := 0
var vy := 0.0                          ## 竖直速度：腾空时动作按它走，不按时间
var land_t := 0.0                      ## 刚落地，还在缓冲
var gait := ""                         ## "" 或 "Phone"/"Call"：边走边看手机
var speaking := 0.0                    ## 大于 0 时嘴在动
var smile := 0.0
var look_to := Vector3.INF             ## 要看着的位置（世界坐标）
var meshes: Array[MeshInstance3D] = []
var _lod := -1
var _t := 0.0
var _blink := 1.5
var _gaze := Vector2.ZERO
var _gaze_to := Vector2.ZERO
var _gaze_t := 0.0
var _head := Vector2.ZERO
var _smile := 0.0
var _jaw := 0.0
var _face := {}                        ## 骨头号 -> [静止位移, 静止旋转, {表情: [位移, 旋转]}]
var _eyes: Array = []
var _neck := -1
var _headb := -1

static func _load() -> void:
	if info.is_empty():
		info = JSON.parse_string(FileAccess.get_file_as_string("res://data/people.json"))

static func _draw(key: String, from: Array, rs: RandomNumberGenerator) -> String:
	var b: Array = _bag.get(key, [])
	if b.is_empty():
		b = from.duplicate()
		for i in range(b.size() - 1, 0, -1):
			var j := rs.randi() % (i + 1)
			var t: String = b[i]
			b[i] = b[j]
			b[j] = t
		_bag[key] = b
	return b.pop_back()

static func rand_outfit(rs: RandomNumberGenerator, kind := "") -> Array:
	_load()
	var man := rs.randf() < 0.54
	var n := ""
	match kind:
		"guard": n = "Security_Male_01"
		"cook": n = "Chef_Female_01"
		"aunt": n = _draw("aunt", AUNTS, rs)
		"worker": n = "Construction_Male_02"
		"elder": n = "Male_Adult_03"
		"boss": n = "Male_Adult_13"
		"jog": n = _draw("jog", ["Sports_Male_04", "Male_Adult_10", "Female_Adult_12", "Male_Adult_01"], rs)
		"m": n = _draw("m", MEN, rs)
		"courier": n = ["Male_Adult_06", "Male_Adult_09", "Male_Adult_20", "Male_Adult_10"][rs.randi() % 4]
		"f": n = _draw("f", WOMEN, rs)
		_: n = _draw("m", MEN, rs) if man else _draw("f", WOMEN, rs)
	var top := NO
	if kind == "aunt":
		top = Color([0x9c2a34, 0xb04a68, 0x6d2f63, 0x2f6a72, 0xa8552a, 0x7a3040][rs.randi() % 6] * 256 + 255)
	elif kind == "courier":
		top = Color(0.86, 0.52, 0.03)
	elif not kind in ["guard", "cook", "worker"] and rs.randf() < 0.66:
		# 校园里常见的颜色；太深的衣服不往浅色改，不然全是噪点
		var cs := [0xc9c4b8, 0x2c3a52, 0x74302c, 0x3f5a4a, 0xb49462, 0x5d7590, 0xd8d5cd, 0x3a3838, 0x8d6478, 0x66707a, 0x9fb0a4, 0x31464f, 0xc58f7a, 0x4a5632]
		var m: Array = info[n].top
		var lum: float = m[0] * 0.3 + m[1] * 0.6 + m[2] * 0.1
		for k in 8:
			var c := Color(int(cs[rs.randi() % cs.size()]) * 256 + 255)
			if c.get_luminance() < lum * 2.2:
				top = c
				break
	var h := rs.randf_range(0.935, 0.985) if info[n].sex == "m" else rs.randf_range(0.92, 0.965)
	return [n, top, rs.randi() % TONES.size(), h]

static func _get_scene(p: String) -> PackedScene:
	if not _scene.has(p):
		_scene[p] = load("res://assets/people/%s.glb" % p)
	return _scene[p]

## 竞速：人物的模型、贴图、动作在载入画面里先读好，进场时就不用现读
static func warm() -> void:
	_load()
	for p: String in info:
		var r: Node = _get_scene(p).instantiate()
		for mi: MeshInstance3D in r.find_children("*", "MeshInstance3D", true, false):
			_mat(p, String(mi.name))
		r.free()
		_lib(info[p].sex)

static func _lib(sex: String) -> AnimationLibrary:
	if not _libs.has(sex):
		var r: Node = _get_scene("anim_" + sex).instantiate()
		var ap: AnimationPlayer = r.find_child("AnimationPlayer", true, false)
		var l := ap.get_animation_library("")
		for n: String in LOOPS:
			l.get_animation(n).loop_mode = Animation.LOOP_LINEAR
		_libs[sex] = l
		r.free()
	return _libs[sex]

static func _mat(p: String, part: String) -> ShaderMaterial:
	var k := p + part
	if _mats.has(k):
		return _mats[k]
	var m := ShaderMaterial.new()
	var d := "res://assets/people/%s_" % p
	if part == "hair":
		m.shader = load("res://shaders/person_hair.gdshader")
		m.set_shader_parameter("tc", load(d + "oc.png"))
	else:
		m.shader = load("res://shaders/person.gdshader")
		m.set_shader_parameter("tc", load(d + part[0] + "c.png"))
		m.set_shader_parameter("tn", load(d + part[0] + "n.png"))
		m.set_shader_parameter("head", part == "head")
		var c: Array = info[p].top
		var v := Color(c[0], c[1], c[2]).srgb_to_linear()
		m.set_shader_parameter("mean_top", Vector3(v.r, v.g, v.b))
	_mats[k] = m
	return m

func setup(o: Array) -> void:
	_load()
	who = o[0]
	male = info[who].sex == "m"
	var root: Node3D = _get_scene(who).instantiate()
	root.rotation.y = PI
	root.scale = Vector3.ONE * float(o[3])
	add_child(root)
	skel = root.find_child("Skeleton3D", true, false)
	skel.motion_scale = float(info[who].hip) / (0.8952 if male else 0.9233)
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var part := String(mi.name)
		mi.material_override = _mat(who, part)
		if part != "hair":
			var c: Color = o[1]
			var l := c.srgb_to_linear()
			mi.set_instance_shader_parameter("top", Vector4(l.r, l.g, l.b, c.a))
			mi.set_instance_shader_parameter("tone", TONES[o[2]])
		else:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mi.visibility_range_end = 45.0
		meshes.append(mi)
	anim = AnimationPlayer.new()
	root.add_child(anim)
	anim.root_node = NodePath("..")
	anim.add_animation_library("", _lib(info[who].sex))
	anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	_setup_face()
	_t = randf() * 20.0
	_blink = randf() * 3.0
	play("Idle2")
	anim.advance(randf() * 8.0)

func _setup_face() -> void:
	var ex: Dictionary = info[who].expr
	for e: String in ex:
		for b: String in ex[e]:
			var i := skel.find_bone(b)
			if i < 0:
				continue
			if not _face.has(i):
				var r := skel.get_bone_rest(i)
				_face[i] = [r.origin, r.basis.get_rotation_quaternion(), {}]
			var v: Array = ex[e][b]
			_face[i][2][e] = [Vector3(v[0], v[1], v[2]), Quaternion(v[3], v[4], v[5], v[6]).normalized()]
	for b in ["LEye", "REye"]:
		var i := skel.find_bone(b)
		if i >= 0:
			var g := skel.get_bone_global_rest(i).basis.orthonormalized()
			_eyes.append([i, skel.get_bone_rest(i).basis.get_rotation_quaternion(), g])
	_neck = skel.find_bone("Neck")
	_headb = skel.find_bone("Head")

func play(n: String, speed := 1.0, blend := 0.25) -> void:
	anim.speed_scale = speed
	if cur == n:
		return
	# 走、跑之间切换时接着原来的脚步往下迈，不重新起步
	var ph := -1.0
	if STRIKE.has(n) and STRIKE.has(cur) and anim.current_animation == cur:
		ph = _phase()
	cur = n
	anim.play(n, blend)
	if ph >= 0.0:
		var c := _cycle(n)
		anim.seek(fposmod(ph + STRIKE[n][0 if male else 1] + _left(n), 1.0) * c, false)
	_beat = floori(_phase() * 2.0) if STRIKE.has(n) else 0
	_show_phone(n in PHONE)

## 倒着放，用来从地上爬起来
func play_back(n: String, speed: float) -> void:
	if cur == "~" + n:
		return
	cur = "~" + n
	anim.speed_scale = 1.0
	anim.play(n, 0.1, -speed, true)
	_show_phone(false)

## 一个左右脚周期多长：看手机那两段是好几个周期拼的
func _cycle(n: String) -> float:
	var l := anim.get_animation(n).length
	return l / 9.0 if n in ["WalkPhone", "WalkCall"] else l

## 男走路动画先落右脚，跑步都先落左脚，换动作时对上左右
func _left(n: String) -> float:
	return 0.5 if male and n in ["Walk", "Stride", "Stroll", "WalkPhone", "WalkCall"] else 0.0

func _phase() -> float:
	var c := _cycle(cur)
	return fposmod(anim.current_animation_position / c - STRIKE[cur][0 if male else 1] - _left(cur), 1.0)

var rag: Ragdoll
var _snap := {}                        ## 从瘫倒的姿势过渡到动作：骨头号 -> 旋转
var _snap_at := Vector3.ZERO
var _snap_t := 0.0
const SNAP := 0.55

## 被撞飞：身体交给质点算。v 速度，spin 翻滚
func fly(v: Vector3, spin: Vector3) -> bool:
	if rag != null:
		return true
	if Ragdoll.live >= 5:
		return false
	rag = Ragdoll.new()
	rag.start(skel, v, spin)
	rag.f_sign = signf(Ragdoll._frame(rag.p[Ragdoll.SR] - rag.p[Ragdoll.SL], Vector3.UP).z.dot(-global_transform.basis.z))
	_show_phone(false)
	return true

## 瘫倒结束，接下来的动作从现在的姿势慢慢接过去
func unfly() -> void:
	if rag == null:
		return
	rag.stop()
	rag = null
	_snap.clear()
	for i in skel.get_bone_count():
		_snap[i] = skel.get_bone_pose_rotation(i)
	_snap_at = skel.global_transform * skel.get_bone_pose_position(skel.find_bone("Pelvis"))
	_snap_t = SNAP
	cur = ""

func _exit_tree() -> void:
	if rag:
		rag.stop()
		rag = null

func tick_rag(dt: float, goal: Vector3, cars: Array) -> void:
	rag.step(dt, goal, cars)
	rag.apply()

func _unsnap(dt: float) -> void:
	_snap_t -= dt
	if _snap_t <= 0.0:
		_snap.clear()
		return
	var k := smoothstep(0.0, 1.0, _snap_t / SNAP)
	for i: int in _snap:
		skel.set_bone_pose_rotation(i, skel.get_bone_pose_rotation(i).slerp(_snap[i], k))
	var pv := skel.find_bone("Pelvis")
	skel.set_bone_pose_position(pv, skel.get_bone_pose_position(pv).lerp(skel.global_transform.affine_inverse() * _snap_at, k))

## 每帧推进。离镜头越远刷新越稀
func tick(dt: float, cam_dist: float) -> void:
	acc_dt += dt
	skip += 1
	var every := 1 if cam_dist < 22.0 else (2 if cam_dist < 45.0 else (4 if cam_dist < 90.0 else 10))
	if skip < every and _snap.is_empty():
		return
	skip = 0
	anim.advance(acc_dt)
	if not _snap.is_empty():
		_unsnap(acc_dt)
	if STRIKE.has(cur):
		var b := floori(_phase() * 2.0)
		if b != _beat:
			_beat = b
			step_n += 1
	if cam_dist < 26.0 and _headb >= 0:
		_turn_head(acc_dt)
		if cam_dist < 14.0 and not _face.is_empty():
			_live_face(acc_dt)
	if hold:
		_hold_bag()
	acc_dt = 0.0
	var l := 0 if cam_dist < 32.0 else (1 if cam_dist < 60.0 else 2)
	if l != _lod:
		_lod = l
		for m in meshes:
			if m.name != "hair":
				m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if l == 0 or (l == 1 and m.name == "body") else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

## 头和脖子转向要看的人，转不过去就算了
func _turn_head(dt: float) -> void:
	var to := Vector2.ZERO
	if look_to != Vector3.INF:
		var h := skel.global_transform * skel.get_bone_global_pose(_headb).origin
		var d := skel.global_transform.basis.orthonormalized().inverse() * (look_to - h)
		var yaw := atan2(d.x, d.z)
		if absf(yaw) < 1.9:
			to = Vector2(clampf(yaw, -1.15, 1.15), clampf(-atan2(d.y, Vector2(d.x, d.z).length()), -0.4, 0.45))
	_head = _head.lerp(to, 1.0 - exp(-5.0 * dt))
	if _head.length_squared() < 0.0001:
		return
	for q: Array in [[_neck, 0.42], [_headb, 0.58]]:
		var i: int = q[0]
		var par := skel.get_bone_global_pose(skel.get_bone_parent(i)).basis.orthonormalized()
		var r := Basis(Vector3.UP, _head.x * float(q[1])) * Basis(Vector3.RIGHT, _head.y * float(q[1]))
		skel.set_bone_pose_rotation(i, (par.inverse() * r * par * Basis(skel.get_bone_pose_rotation(i))).get_rotation_quaternion())

func _live_face(dt: float) -> void:
	_t += dt
	_blink -= dt
	var bl := 0.0
	if _blink < 0.0:
		var k := -_blink / 0.17
		bl = sin(clampf(k, 0.0, 1.0) * PI)
		if k >= 1.0:
			_blink = randf_range(0.15, 0.3) if randf() < 0.12 else randf_range(1.8, 5.5)
	_gaze_t -= dt
	if _gaze_t <= 0.0:
		_gaze_t = randf_range(0.5, 2.6)
		_gaze_to = Vector2(randf_range(-0.22, 0.22), randf_range(-0.07, 0.09)) if randf() < 0.6 else Vector2.ZERO
	_gaze = _gaze.lerp(_gaze_to, 1.0 - exp(-28.0 * dt))
	speaking = maxf(0.0, speaking - dt)
	var talk := 1.0 if speaking > 0.0 or cur in TALKY else 0.0
	var env := maxf(0.0, sin(_t * 1.7) + sin(_t * 2.9 + 1.0) * 0.6 + 0.35)            # 说几句停一停
	_jaw = lerpf(_jaw, talk * clampf(env, 0.0, 1.0) * (0.18 + 0.5 * absf(sin(_t * 9.1) * sin(_t * 5.3 + 0.7))), 1.0 - exp(-22.0 * dt))
	_smile = lerpf(_smile, clampf(smile + talk * 0.25 * sin(_t * 0.6), 0.0, 1.0), 1.0 - exp(-4.0 * dt))
	var w := {"blink": maxf(bl, _smile * 0.12), "smile": _smile, "jaw": _jaw}
	for i: int in _face:
		var f: Array = _face[i]
		var p := Vector3.ZERO
		var q := Quaternion.IDENTITY
		for e: String in f[2]:
			var k: float = w[e]
			if k > 0.002:
				p += (f[2][e][0] as Vector3) * k
				q = q * Quaternion.IDENTITY.slerp(f[2][e][1], k)
		skel.set_bone_pose_position(i, (f[0] as Vector3) + Basis(f[1] as Quaternion) * p)
		skel.set_bone_pose_rotation(i, (f[1] as Quaternion) * q)
	var r := Basis(Vector3.UP, _gaze.x) * Basis(Vector3.RIGHT, _gaze.y)
	for e: Array in _eyes:
		var g: Basis = e[2]
		skel.set_bone_pose_rotation(e[0], (e[1] as Quaternion) * (g.inverse() * r * g).get_rotation_quaternion())

const JUMP_V := 4.7

## 按移动状态选动作，速度对应步幅
func locomotion(speed: float, crouch: bool, air: bool, moving_dt: float) -> void:
	var s := speed / (0.97 if male else 0.95)
	if air and not crouch:
		var a := "JumpRun" if (cur == "JumpRun" or cur != "JumpStand" and speed > 2.6) else "JumpStand"
		play(a, 1.0, 0.07 if vy > 3.0 else 0.16)                    # 速度不能是 0：0 的话新旧动作之间的过渡也停住，会定格
		anim.seek(clampf((JUMP_V - vy) / (JUMP_V * 2.0), 0.0, 1.0), false)
		land_t = 0.46
		return
	if land_t > 0.0:
		land_t -= moving_dt
		if speed > 2.2:                                    # 助跑落地：接着跑，头一步沉一下
			var l := "SprintLand" if speed >= 4.9 else "JogLand"
			if not cur in ["JogLand", "SprintLand"]:
				play(l, clampf(s / (6.5 if speed >= 4.9 else 3.71), 0.72, 1.32), 0.07)
			return
		if speed < 0.6 or land_t > 0.3:
			play("LandStand", 1.0, 0.05)
			return
		land_t = 0.0
	if air:
		play("Crouch_Idle")
	elif crouch:
		if speed > 0.3:
			play("Crouch", clampf(s / 1.3, 0.6, 1.6))
		else:
			play("Crouch_Idle")
	elif speed < 0.25:
		play("Idle2")
	elif speed < 2.2:
		if gait != "":
			play("Walk" + gait, clampf(s / (1.01 if male else 1.21), 0.6, 1.5))
		elif s < (1.12 if male else 1.32):
			play("Walk", clampf(s / (1.01 if male else 1.21), 0.6, 1.5), 0.35)
		else:
			play("Stride", clampf(s / (1.18 if male else 1.42), 0.8, 1.7), 0.35)
	elif speed < (4.9 if cur != "Sprint" else 4.5):
		play("Jog", clampf(s / 3.71, 0.72, 1.32), 0.18)
	else:
		play("Sprint", clampf(s / 6.5, 0.74, 1.2), 0.22)

## 手里拿着快递
func carry(on: bool) -> void:
	if on == (hold != null):
		return
	if not on:
		hold.queue_free()
		hold = null
		return
	hold = package_mesh()
	add_child(hold)
	_hold_bag()

## 袋子总是竖直挂在右手下面
func _hold_bag() -> void:
	var i := skel.find_bone("R_Hand")
	var h := global_transform.affine_inverse() * skel.global_transform * skel.get_bone_global_pose(i)
	hold.position = h * Vector3(0.09, 0, 0) + Vector3(0.0, -0.20, 0.0)
	hold.rotation = Vector3(sin(_t * 5.0) * 0.05, 0.3, 0)

func _show_phone(on: bool) -> void:
	if not on:
		if phone:
			phone.visible = false
		return
	if phone == null:
		var at := BoneAttachment3D.new()
		at.bone_name = "R_Hand"
		skel.add_child(at)
		var k := MeshKit.new()
		k.box("flat", Vector3(-0.037, -0.077, -0.0045), Vector3(0.037, 0.077, 0.0045), Color(0.05, 0.05, 0.06), Vector2(0.25, 0))
		k.box("flat", Vector3(-0.033, -0.071, 0.0045), Vector3(0.033, 0.071, 0.0052), Color(0.55, 0.68, 0.80), Vector2(0.2, 0), "s")
		var m := MeshInstance3D.new()
		m.mesh = k.single({"flat": WorldMats.get_mat("flat")})
		m.visibility_range_end = 40.0
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.transform = PHONE_AT
		at.add_child(m)
		phone = m
	phone.visible = true

## 坐在电动车上：相对车（车头朝 -Z）的位置
const SADDLE := Transform3D(Basis(), Vector3(0, 0.33, 0.03))

func helmet(c: Color, full := false) -> void:
	if full:
		_full_helmet(c)
		return
	var at := BoneAttachment3D.new()
	at.bone_name = "Head"
	skel.add_child(at)
	var m := MeshInstance3D.new()
	var k := MeshKit.new()
	var rings: Array = []
	for i in 7:
		var a := PI * 0.5 * i / 6.0
		var ring := PackedVector3Array()
		for j in 17:
			var b := TAU * j / 16.0
			ring.append(Vector3(cos(b) * 0.114 * cos(a * 0.97), sin(a) * 0.130 + (0.0 if i else -0.035 - 0.03 * maxf(0.0, -sin(b))), sin(b) * 0.148 * cos(a * 0.97)))
		rings.append(ring)
	k.loft("flat", rings, c, Vector2(0.44, 0.1))
	k.box("flat", Vector3(-0.07, -0.012, 0.125), Vector3(0.07, 0.002, 0.185), Color(0.03, 0.03, 0.035), Vector2(0.45, 0), "nsewtb")
	m.mesh = k.single({"flat": WorldMats.get_mat("flat")})
	m.visibility_range_end = 70.0
	# 头骨的轴向各模型一样：先摆正再抬到头顶
	var g := skel.get_bone_global_rest(_headb)
	m.transform = g.affine_inverse() * Transform3D(Basis(), g.origin + Vector3(0, 0.125, 0.004))
	at.add_child(m)
	for q in meshes:
		if q.name == "hair":
			q.visible = q.name != "hair" or not male

## 赛车用的全盔：盔壳、深色镜片、下巴护条
func _full_helmet(c: Color) -> void:
	var at := BoneAttachment3D.new()
	at.bone_name = "Head"
	skel.add_child(at)
	var k := MeshKit.new()
	var shell: Array = []
	var visor: Array = []
	for i in 13:
		var a := lerpf(-0.95, PI * 0.5, i / 12.0)
		var ring := PackedVector3Array()
		var vr := PackedVector3Array()
		for j in 25:
			var b := TAU * j / 24.0
			var fr := maxf(0.0, sin(b))
			var chin := 0.030 * fr * fr * clampf(-a / 0.6, 0.0, 1.0)
			var e := Vector3(cos(b) * 0.128 * cos(a * 0.97), sin(a) * 0.150, sin(b) * (0.150 * cos(a * 0.97) + chin))
			ring.append(e)
		for j in 13:
			var b := PI * (0.12 + 0.76 * j / 12.0)
			var a2 := lerpf(-0.22, 0.52, i / 12.0)
			vr.append(Vector3(cos(b) * 0.1345 * cos(a2 * 0.97), sin(a2) * 0.154, sin(b) * (0.1565 * cos(a2 * 0.97) + 0.012 * sin(b))))
		shell.append(ring)
		visor.append(vr)
	k.loft("flat", shell, c, Vector2(0.28, 0.15))
	k.loft("flat", visor, Color(0.02, 0.022, 0.028), Vector2(0.08, 0.3))
	var m := MeshInstance3D.new()
	m.mesh = k.single({"flat": WorldMats.get_mat("flat")})
	var g := skel.get_bone_global_rest(_headb)
	m.transform = g.affine_inverse() * Transform3D(Basis().scaled(Vector3(1.07, 1.06, 1.10)), g.origin + Vector3(0, 0.098, 0.012))
	at.add_child(m)
	for q in meshes:
		if q.name == "hair":
			q.visible = false

const PHONE_AT := Transform3D(Basis(Vector3(0, 0, 1), Vector3(1, 0, 0), Vector3(0, 1, 0)), Vector3(0.10, -0.035, 0.0))

static func package_mesh() -> MeshInstance3D:
	var k := MeshKit.new()
	k.box("flat", Vector3(-0.13, -0.14, -0.09), Vector3(0.13, 0.12, 0.09), Color(0.80, 0.62, 0.36), Vector2(0.9, 0), "nsewtb")
	k.box("flat", Vector3(-0.134, -0.03, -0.094), Vector3(0.134, 0.05, 0.094), Color(0.72, 0.16, 0.10), Vector2(0.9, 0), "nsew")
	k.box("flat", Vector3(-0.05, 0.12, -0.008), Vector3(0.05, 0.19, 0.008), Color(0.70, 0.54, 0.30), Vector2(0.9, 0))
	var m := MeshInstance3D.new()
	m.mesh = k.single({"flat": WorldMats.get_mat("flat")})
	return m
