class_name Ragdoll
extends RefCounted
## 被撞飞时的身体：14 个质点加距离约束，每帧驱动骨骼。落点跟着房主算的位置走，只有手脚怎么甩是本机算的。

enum { HL, HR, SL, SR, HD, EL, ER, WL, WR, KL, KR, FL, FR, CH }
const BONES := ["L_Thigh", "R_Thigh", "L_UpperArm", "R_UpperArm", "Head", "L_Forearm", "R_Forearm", "L_Hand", "R_Hand", "L_Calf", "R_Calf", "L_Foot", "R_Foot", "Neck"]
const RAD := [0.11, 0.11, 0.11, 0.11, 0.12, 0.06, 0.06, 0.045, 0.045, 0.075, 0.075, 0.06, 0.06, 0.11]
## 两点之间保持原距离：[甲, 乙, 硬度]
const STICKS := [[HL, HR, 1.0], [SL, SR, 1.0], [HL, SL, 0.9], [HR, SR, 0.9], [HL, SR, 0.7], [HR, SL, 0.7], [CH, SL, 1.0], [CH, SR, 1.0], [CH, HL, 0.6], [CH, HR, 0.6], [CH, HD, 1.0], [HD, SL, 0.5], [HD, SR, 0.5],
	[SL, EL, 1.0], [EL, WL, 1.0], [SR, ER, 1.0], [ER, WR, 1.0], [HL, KL, 1.0], [KL, FL, 1.0], [HR, KR, 1.0], [KR, FR, 1.0]]
## 不许靠得太近（关节不能折过头）：[甲, 乙, 最近米]
const APART := [[HL, FL, 0.34], [HR, FR, 0.34], [SL, WL, 0.20], [SR, WR, 0.20], [KL, KR, 0.15], [FL, FR, 0.12], [KL, SL, 0.46], [KR, SR, 0.46], [HD, HL, 0.52], [HD, HR, 0.52], [WL, CH, 0.18], [WR, CH, 0.18]]

var p := PackedVector3Array()
var q := PackedVector3Array()             ## 上一步的位置
var len := PackedFloat32Array()
var skel: Skeleton3D
var ids := {}
var par := {}
var b0 := {}                              ## 开始时各骨头的朝向（世界）
var f_hip := Basis()
var f_chest := Basis()
var f_head := Basis()
var dirs := {}
var t := 0.0
var gy := 0.0
var still := 0.0
static var live := 0                      ## 同时有几个在算
static var ray := PhysicsRayQueryParameters3D.new()

func start(sk: Skeleton3D, v: Vector3, spin: Vector3) -> void:
	skel = sk
	live += 1
	for n: String in ["Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head", "L_Clavicle", "R_Clavicle", "L_UpperArm", "R_UpperArm", "L_Forearm", "R_Forearm", "L_Thigh", "R_Thigh", "L_Calf", "R_Calf"]:
		ids[n] = skel.find_bone(n)
		b0[n] = (skel.global_transform.basis * skel.get_bone_global_pose(ids[n]).basis).orthonormalized()
	for b: String in BONES:
		p.append(skel.global_transform * skel.get_bone_global_pose(skel.find_bone(b)).origin)
	p[HD] += Vector3(0, 0.10, 0)
	var c := _mid(HL, HR)
	for i in p.size():
		var u := v + spin.cross(p[i] - c) + Vector3(randf() - 0.5, randf() - 0.5, randf() - 0.5) * 1.1
		q.append(p[i] - u / 60.0)
	for s: Array in STICKS:
		len.append(p[s[0]].distance_to(p[s[1]]))
	f_hip = _frame(p[HR] - p[HL], _mid(SL, SR) - _mid(HL, HR))
	f_chest = _frame(p[SR] - p[SL], _mid(SL, SR) - _mid(HL, HR))
	f_head = _frame(p[SR] - p[SL], p[HD] - p[CH])
	for k: Array in LIMBS:
		dirs[k[0]] = (p[k[2]] - p[k[1]]).normalized()
	gy = c.y - 1.0

const LIMBS := [["L_UpperArm", SL, EL], ["R_UpperArm", SR, ER], ["L_Forearm", EL, WL], ["R_Forearm", ER, WR], ["L_Thigh", HL, KL], ["R_Thigh", HR, KR], ["L_Calf", KL, FL], ["R_Calf", KR, FR]]

func stop() -> void:
	live -= 1

func _mid(a: int, b: int) -> Vector3:
	return (p[a] + p[b]) * 0.5

static func _frame(x: Vector3, y: Vector3) -> Basis:
	x = x.normalized()
	y = (y - x * y.dot(x)).normalized()
	return Basis(x, y, x.cross(y))

## goal 是房主给的脚底位置；cars 是附近的车，身子不许陷进去
func step(dt: float, goal: Vector3, cars: Array) -> void:
	var w := skel.get_world_3d()
	var mid := _mid(HL, HR)
	ray.collision_mask = 1
	ray.from = Vector3(mid.x, maxf(mid.y, goal.y) + 0.6, mid.z)
	ray.to = ray.from - Vector3(0, 6, 0)
	var h := w.direct_space_state.intersect_ray(ray)
	if h:
		gy = h.position.y
	var n := clampi(ceili(dt * 60.0), 1, 4)
	var s := dt / n
	for k in n:
		t += s
		var down := goal.y - gy < 0.25
		var want := Vector3(goal.x, maxf(goal.y + lerpf(0.9, 0.16, clampf(t / 0.55, 0.0, 1.0)), gy + 0.12), goal.z)
		mid = _mid(HL, HR)
		var vm := (mid - (q[HL] + q[HR]) * 0.5) / maxf(s, 0.001)
		var pull := (want - mid) * (30.0 if not down else 46.0) - vm * (4.0 if not down else 9.0)
		if down:
			pull.y = 0.0
		pull = pull.limit_length(60.0)
		if down and t > 0.3 and mid.y - gy > 0.30:                         # 脚撑着地、身子对折着不倒：膝盖一软往侧后塌下去
			pull += _frame(p[HR] - p[HL], Vector3.UP).x * (7.0 if fall_side else -7.0) + Vector3(0, -16.0, 0)
			if slide != Vector3.ZERO:                                          # 挂在车顶边、靠着车门：往外滑下来
				pull += slide * 26.0
		slide = Vector3.ZERO
		for i in p.size():
			var on := p[i].y < gy + float(RAD[i]) + 0.012
			var v := (p[i] - q[i]) * (0.995 if not on else 0.90)
			q[i] = p[i]
			p[i] += v + (Vector3(0, -9.8, 0) + pull * (1.0 if i < 4 or i == CH else 0.45)) * s * s
		for it in 5:
			for j in STICKS.size():
				var c: Array = STICKS[j]
				var d := p[c[1]] - p[c[0]]
				var l := maxf(d.length(), 0.0001)
				d *= (l - len[j]) / l * 0.5 * float(c[2])
				p[c[0]] += d
				p[c[1]] -= d
			for c: Array in APART:
				var d := p[c[1]] - p[c[0]]
				var l := maxf(d.length(), 0.0001)
				if l < c[2]:
					d *= (l - float(c[2])) / l * 0.5
					p[c[0]] += d
					p[c[1]] -= d
			_joints()
			for i in p.size():
				var y := gy + float(RAD[i])
				if p[i].y < y:
					p[i].y = y
					q[i] = q[i].lerp(p[i], 0.35)                     # 擦地
			for c: Car in cars:
				_car(c)
	still += dt

## 膝盖只能往前弯，手肘只能往后弯
func _joints() -> void:
	var f := _frame(p[SR] - p[SL], _mid(SL, SR) - _mid(HL, HR)).z            # 前方由 f_sign 定
	f *= f_sign
	for k: Array in [[HL, KL, FL, 1.0], [HR, KR, FR, 1.0], [SL, EL, WL, -1.0], [SR, ER, WR, -1.0]]:
		var a := p[k[0]]
		var b := p[k[2]]
		var m := (a + b) * 0.5
		var u := (b - a).normalized()
		var g := (f * float(k[3]) - u * u.dot(f * float(k[3])))
		var bad := (p[k[1]] - m).dot(g)
		if bad < 0.0:
			p[k[1]] -= g * bad * 0.7

var f_sign := 1.0
var fall_side := randf() < 0.5
var slide := Vector3.ZERO                 ## 碰着车时，往车外最近一侧的方向

func _car(c: Car) -> void:
	var f := c.forward()
	var r := Vector3(-f.z, 0, f.x)
	var o := c.global_position
	var hl: float = c.spec.len * 0.5
	var hw: float = c.spec.w * 0.5
	var ms := _mid(HL, HR) - o
	var out_dir := r * signf(ms.dot(r))
	if ms.dot(f) > hl - 0.2:
		out_dir = f
	for i in p.size():
		var d := p[i] - o
		var al := d.dot(f)
		var la := d.dot(r)
		var rr: float = RAD[i]
		if absf(al) > hl + rr or absf(la) > hw + rr:
			continue
		var top: float = c.spec.roof
		if c.kind != "bus" and c.kind != "van":
			top = lerpf(c.spec.belt - 0.06, c.spec.roof, clampf((hl - 0.95 - al) / 0.85, 0.0, 1.0)) if al > 0.0 else c.spec.roof
		if d.y > top + rr or d.y < 0.0:
			continue
		var up := top + rr - d.y
		var out := hl + rr - al
		var sd := hw + rr - absf(la)
		slide = out_dir
		if up < 0.55 and up < out + 0.5:
			_out(i, Vector3(0, up, 0), Vector3.UP, 0.0)
			q[i] = q[i].lerp(p[i] - c.vel / 60.0, 0.12)                # 趴在车上，慢慢跟上车速
		elif sd < out:
			_out(i, r * signf(la) * sd, r * signf(la), 0.0)
		else:
			_out(i, f * out, f, c.vel.dot(f))

## 从车身里推出来：位置挪开，但只带上车的速度，不许因为挪了位置就弹飞
func _out(i: int, d: Vector3, nrm: Vector3, vn: float) -> void:
	var u := p[i] - q[i]
	p[i] += d
	u += nrm * maxf(0.0, vn / 60.0 - u.dot(nrm))
	q[i] = p[i] - u

func apply() -> void:
	var inv := skel.global_transform.affine_inverse()
	var hip := _frame(p[HR] - p[HL], _mid(SL, SR) - _mid(HL, HR)) * f_hip.inverse()
	var chest := _frame(p[SR] - p[SL], _mid(SL, SR) - _mid(HL, HR)) * f_chest.inverse()
	var head := _frame(p[SR] - p[SL], p[HD] - p[CH]) * f_head.inverse()
	var qh := hip.get_rotation_quaternion()
	var qc := chest.get_rotation_quaternion()
	var g := {"Pelvis": hip * (b0.Pelvis as Basis), "Spine": hip * (b0.Spine as Basis), "Spine1": Basis(qh.slerp(qc, 0.5)) * (b0.Spine1 as Basis), "Spine2": chest * (b0.Spine2 as Basis),
		"Neck": Basis(qc.slerp(head.get_rotation_quaternion(), 0.4)) * (b0.Neck as Basis), "Head": head * (b0.Head as Basis), "L_Clavicle": chest * (b0.L_Clavicle as Basis), "R_Clavicle": chest * (b0.R_Clavicle as Basis)}
	var swing := {}
	for k: Array in LIMBS:
		var nm: String = k[0]
		var root: Basis = (chest if "Arm" in nm else hip) if not ("Forearm" in nm or "Calf" in nm) else swing[nm.replace("Forearm", "UpperArm").replace("Calf", "Thigh")]
		var was := root * (dirs[nm] as Vector3)
		var now := (p[k[2]] - p[k[1]]).normalized()
		var sw := Basis(Quaternion(was, now)) * root if was.dot(now) > -0.999 else root
		swing[nm] = sw
		g[nm] = sw * (b0[nm] as Basis)
	var ib := inv.basis.orthonormalized()
	for nm: String in ["Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head", "L_Clavicle", "R_Clavicle", "L_UpperArm", "R_UpperArm", "L_Forearm", "R_Forearm", "L_Thigh", "R_Thigh", "L_Calf", "R_Calf"]:
		var i: int = ids[nm]
		var up := skel.get_bone_parent(i)
		var pb := Basis()
		if up >= 0:
			var pn := String(skel.get_bone_name(up))
			pb = ib * (g[pn] as Basis) if g.has(pn) else skel.get_bone_global_pose(up).basis.orthonormalized()
		var l := (pb.inverse() * (ib * (g[nm] as Basis))).orthonormalized()
		skel.set_bone_pose_rotation(i, l.get_rotation_quaternion())
	var pi_: int = ids.Pelvis
	skel.set_bone_pose_position(pi_, inv * _mid(HL, HR))
