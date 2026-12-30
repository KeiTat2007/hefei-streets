extends SceneTree
## 把人物模型摆成一个姿势，烤成静态网格给雕像用（素材同路人：Microsoft Rocketbox，MIT）。
## godot --headless --path game --script ../tools/make_statue.gd -- 模型 动作 时间 输出.json [骨骼@x,y,z 或 骨骼=x,y,z 度 ...]
func _init() -> void:
	var a := OS.get_cmdline_user_args()
	var r: Node3D = load("res://assets/people/%s.glb" % a[0]).instantiate()
	root.add_child(r)
	var lib: Node = load("res://assets/people/anim_%s.glb" % ("f" if "Female" in a[0] else "m")).instantiate()
	var src: AnimationPlayer = lib.find_child("AnimationPlayer", true, false)
	var sk: Skeleton3D = r.find_child("Skeleton3D", true, false)
	if a.size() < 4:
		print(src.get_animation_list())
		for i in sk.get_bone_count(): printraw(sk.get_bone_name(i), " ")
		quit(); return
	var an := src.get_animation(a[1])
	for t in an.get_track_count():
		var b := sk.find_bone(String(an.track_get_path(t).get_concatenated_subnames()))
		if b < 0: continue
		match an.track_get_type(t):
			Animation.TYPE_ROTATION_3D: sk.set_bone_pose_rotation(b, an.rotation_track_interpolate(t, float(a[2])))
	for q in a.slice(4):
		if "@" in q:                       # 骨骼@x,y,z：让这根骨头指向这个方向（指到第一个子骨骼）
			var aim := q.split("@")
			var t := aim[1].split_floats(",")
			var i := sk.find_bone(aim[0])
			var gp := gpose(sk, i)
			var kid := gpose(sk, sk.get_bone_children(i)[0] if not aim[0].ends_with("_Hand") else sk.find_bone(aim[0].left(2) + "Finger2")).origin
			var turn := Basis(Quaternion((kid - gp.origin).normalized(), Vector3(t[0], t[1], t[2]).normalized()))
			var up := sk.get_bone_parent(i)
			sk.set_bone_pose_rotation(i, (gpose(sk, up).basis.inverse() * (turn * gp.basis)).get_rotation_quaternion())
			continue
		var kv := q.split("=")
		var e := kv[1].split_floats(",")
		var b := sk.find_bone(kv[0])
		# 在模型坐标里转（x 右、y 上、z 前）
		var g := gpose(sk, b)
		var n := Basis.from_euler(Vector3(deg_to_rad(e[0]), deg_to_rad(e[1]), deg_to_rad(e[2]))) * g.basis
		var p := sk.get_bone_parent(b)
		sk.set_bone_pose_rotation(b, ((gpose(sk, p).basis.inverse() if p >= 0 else Basis()) * n).get_rotation_quaternion())
	var P := []; var N := []; var I := []
	for mi: MeshInstance3D in r.find_children("*", "MeshInstance3D", true, false):
		var bind: Array[Transform3D] = []
		for i in mi.skin.get_bind_count():
			var b := mi.skin.get_bind_bone(i)
			if b < 0: b = sk.find_bone(mi.skin.get_bind_name(i))
			bind.append(gpose(sk, b) * mi.skin.get_bind_pose(i))
		for s in mi.mesh.get_surface_count():
			var A := mi.mesh.surface_get_arrays(s)
			var v: PackedVector3Array = A[Mesh.ARRAY_VERTEX]; var nn: PackedVector3Array = A[Mesh.ARRAY_NORMAL]
			var bo = A[Mesh.ARRAY_BONES]; var w = A[Mesh.ARRAY_WEIGHTS]
			var k: int = bo.size() / v.size(); var o := P.size() / 3
			for i in v.size():
				var p := Vector3(); var n := Vector3()
				for j in k:
					var ww: float = w[i * k + j]
					if ww > 0.0:
						p += bind[bo[i * k + j]] * v[i] * ww; n += bind[bo[i * k + j]].basis * nn[i] * ww
				n = n.normalized()
				for c in 3: P.append(snappedf(p[c], .0001)); N.append(snappedf(n[c], .001))
			for i in A[Mesh.ARRAY_INDEX]: I.append(i + o)
			print(mi.name, " ", v.size(), " ", A[Mesh.ARRAY_INDEX].size() / 3)
	var f := FileAccess.open(a[3], FileAccess.WRITE)
	f.store_string(JSON.stringify({p = P, n = N, i = I})); f.close()
	quit()

func gpose(sk: Skeleton3D, i: int) -> Transform3D:      # 还没进场景树，自己沿父骨骼乘上去
	var t := Transform3D()
	while i >= 0:
		t = sk.get_bone_pose(i) * t
		i = sk.get_bone_parent(i)
	return t
