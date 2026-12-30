class_name RiderPose
extends RefCounted
## 摩托车骑手的姿势：身子前倾，手用两段反解握住车把，脚踩脚踏，膝盖夹油箱；压弯时身子往里探。
## 坐标都在车身坐标里（车头朝 -Z，原点在地面中心）。

const SETUP := {
	"hawk": {"hip": Vector3(0, 0.905, 0.245), "lean": 0.86, "grip": Vector3(0.285, 0.886, -0.355), "peg": Vector3(0.200, 0.500, 0.300), "toe": 0.35, "knee": Vector3(0.55, 0.30, -1.0), "elbow": Vector3(0.75, -0.55, 0.35)},
	"hare": {"hip": Vector3(0, 1.060, 0.170), "lean": 0.42, "grip": Vector3(0.315, 1.135, -0.258), "peg": Vector3(0.200, 0.480, 0.165), "toe": 0.12, "knee": Vector3(0.62, 0.35, -1.0), "elbow": Vector3(1.0, 0.10, 0.35)},
}
var ava: Avatar
var sk: Skeleton3D
var id := {}
var base := {}                    ## Ride 动作里各骨头的朝向（车身坐标）
var set_: Dictionary

func start(a: Avatar, key: String) -> void:
	ava = a
	sk = a.skel
	set_ = SETUP[key]
	a.play("Ride", 1.0, 0.0)
	a.anim.advance(0.1)
	for n: String in ["Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head", "L_Clavicle", "R_Clavicle", "L_UpperArm", "R_UpperArm", "L_Forearm", "R_Forearm", "L_Hand", "R_Hand", "L_Thigh", "R_Thigh", "L_Calf", "R_Calf", "L_Foot", "R_Foot"]:
		id[n] = sk.find_bone(n)
	for n: String in ["L_Hand", "R_Hand", "L_Foot", "R_Foot"]:
		base[n] = (to_view() * sk.get_bone_global_pose(id[n])).basis.orthonormalized()

## 汽车：身子用“开车”那段动作，只把两只手反解到方向盘圈上，跟着打方向转
func start_car(a: Avatar) -> void:
	ava = a
	sk = a.skel
	for n: String in ["Spine", "Spine1", "Head", "L_UpperArm", "R_UpperArm", "L_Forearm", "R_Forearm", "L_Hand", "R_Hand"]:
		id[n] = sk.find_bone(n)

func wheel(center: Vector3, turn: float) -> void:
	var v := to_view()
	for n: String in ["Spine", "Spine1"]:                          # 坐直一点，别躺着
		_turn(v, n, Quaternion(Vector3.RIGHT, -0.11))
	_turn(v, "Head", Quaternion(Vector3.RIGHT, 0.14))
	var b := Basis(Vector3.RIGHT, -0.42)                          # 方向盘面朝车手，略往上仰
	for s: float in [-1.0, 1.0]:
		var k := "L_" if s < 0.0 else "R_"
		var a := (0.18 if s > 0.0 else PI - 0.18) - turn
		var at := center + b * (Vector3(cos(a), sin(a), 0.0) * 0.178)
		_reach(v, k + "UpperArm", k + "Forearm", k + "Hand", at + b * Vector3(0, -0.01, 0.055), Vector3(s * 0.55, -1.0, 0.1))

## 骨架坐标到车身坐标（avatar 是倾斜节点的孩子）
func to_view() -> Transform3D:
	var t := Transform3D()
	var n: Node3D = sk
	while n != ava:
		t = n.transform * t
		n = n.get_parent()
	return ava.transform * t

func _p(v: Transform3D, n: String) -> Vector3:
	return v * sk.get_bone_global_pose(id[n]).origin

func _turn(v: Transform3D, n: String, q: Quaternion) -> void:
	var g := sk.get_bone_global_pose(id[n])
	var ib := v.basis.orthonormalized()
	g.basis = Basis(ib.inverse() * Basis(q) * ib) * g.basis
	var par := sk.get_bone_parent(id[n])
	var pg := sk.get_bone_global_pose(par) if par >= 0 else Transform3D()
	sk.set_bone_pose_rotation(id[n], (pg.basis.orthonormalized().inverse() * g.basis.orthonormalized()).get_rotation_quaternion())

func _aim(v: Transform3D, a: String, b: String, to: Vector3) -> void:
	var o := _p(v, a)
	var d0 := (_p(v, b) - o).normalized()
	var d1 := (to - o).normalized()
	if d0.dot(d1) < 0.99999 and d0.dot(d1) > -0.9999:
		_turn(v, a, Quaternion(d0, d1))

## 两段反解：中间关节朝 hint 弯
func _reach(v: Transform3D, a: String, b: String, c: String, to: Vector3, hint: Vector3) -> void:
	var o := _p(v, a)
	var l1 := _p(v, b).distance_to(o)
	var l2 := _p(v, c).distance_to(_p(v, b))
	var d := to - o
	var l := clampf(d.length(), absf(l1 - l2) + 0.01, (l1 + l2) * 0.995)
	var u := d.normalized()
	var x := (l1 * l1 - l2 * l2 + l * l) / (2.0 * l)
	var h := sqrt(maxf(0.0, l1 * l1 - x * x))
	var side := (hint - u * hint.dot(u)).normalized()
	_aim(v, a, b, o + u * x + side * h)
	_aim(v, b, c, o + u * l)

func _face(v: Transform3D, n: String, b: Basis) -> void:
	var pg := (v.basis.orthonormalized() * sk.get_bone_global_pose(sk.get_bone_parent(id[n])).basis.orthonormalized())
	sk.set_bone_pose_rotation(id[n], (pg.inverse() * b).get_rotation_quaternion())

## tilt 压车角（右为正），turn 车把角度，fork 车把的变换（转了以后手跟着走），tuck 0..1 趴低
func pose(tilt: float, fork: Transform3D, tuck: float) -> void:
	var hang := clampf(tilt / 0.9, -1.0, 1.0)
	ava.transform = Transform3D(Basis(), Vector3.ZERO)
	ava.anim.seek(0.0, true)
	var v := to_view()
	var hip: Vector3 = set_.hip + Vector3(hang * 0.10, -absf(hang) * 0.015, tuck * 0.05)
	ava.position = hip - _p(v, "Pelvis")
	v = to_view()
	var lean: float = float(set_.lean) + tuck * 0.20
	_turn(v, "Pelvis", Quaternion(Vector3.RIGHT, -lean * 0.42))
	for n: String in ["Spine", "Spine1", "Spine2"]:
		_turn(v, n, Quaternion(Vector3.RIGHT, -lean * 0.20) * Quaternion(Vector3.BACK, -hang * 0.07) * Quaternion(Vector3.UP, -hang * 0.05))
	# 头抬起来看前方，压弯时头尽量摆正
	_turn(v, "Neck", Quaternion(Vector3.RIGHT, lean * 0.42))
	_turn(v, "Head", Quaternion(Vector3.UP, -hang * 0.25) * Quaternion(Vector3.BACK, hang * 0.28) * Quaternion(Vector3.RIGHT, lean * 0.46))
	for s: float in [-1.0, 1.0]:
		var k := "L_" if s < 0.0 else "R_"
		var m := Vector3(s, 1, 1)
		var grip: Vector3 = fork * ((set_.grip as Vector3) * m)
		_reach(v, k + "UpperArm", k + "Forearm", k + "Hand", grip + Vector3(-s * 0.015, 0.035, 0.085), (set_.elbow as Vector3) * m)
		_face(v, k + "Hand", Basis(Vector3.RIGHT, -0.30) * (base[k + "Hand"] as Basis))
		var peg: Vector3 = (set_.peg as Vector3) * m
		var open := maxf(0.0, hang * s)                             # 里侧膝盖打开
		_reach(v, k + "Thigh", k + "Calf", k + "Foot", peg + Vector3(0, 0.02, 0.05), (set_.knee as Vector3) * m + Vector3(s * open * 1.3, 0, 0))
		_face(v, k + "Foot", Basis(Vector3.UP, -s * (0.10 + open * 0.3)) * Basis(Vector3.RIGHT, -float(set_.toe)) * (base[k + "Foot"] as Basis))
