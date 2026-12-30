extends SceneTree
## 开发用：量走跑动画的真实步速和触地时刻。godot --headless --script res://src/test/gait.gd
func _init() -> void:
	await process_frame
	for who: String in ["Male_Adult_10", "Female_Adult_03"]:
		var root: Node3D = load("res://assets/people/%s.glb" % who).instantiate()
		get_root().add_child(root)
		var sk: Skeleton3D = root.find_child("Skeleton3D", true, false)
		var inf: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/people.json"))[who]
		var male: bool = inf.sex == "m"
		sk.motion_scale = float(inf.hip) / (0.8952 if male else 0.9233)
		var src: Node = load("res://assets/people/anim_%s.glb" % ("m" if male else "f")).instantiate()
		var lib: AnimationLibrary = src.find_child("AnimationPlayer", true, false).get_animation_library("")
		var ap := AnimationPlayer.new()
		root.add_child(ap)
		ap.root_node = NodePath("..")
		ap.add_animation_library("", lib)
		if who == "Male_Adult_10":
			var names := []
			for i in sk.get_bone_count():
				names.append(sk.get_bone_name(i))
			print(names)
		for n: String in ["Walk", "Stroll", "Stride", "Jog", "Sprint", "Crouch"]:
			var L := lib.get_animation(n).length
			ap.play(n)
			var N := 120
			var P := {"L_Toe0": [], "R_Toe0": [], "L_Foot": [], "R_Foot": [], "Pelvis": []}
			for b: String in P.keys():
				if sk.find_bone(b) < 0:
					P.erase(b)
			for i in N:
				ap.seek(L * i / N, true)
				for b: String in P:
					P[b].append(sk.get_bone_global_pose(sk.find_bone(b)).origin)
			var line := "%s %-7s 长 %.3f " % [who.left(4), n, L]
			for s: String in ["L", "R"]:
				var t: Array = P.get(s + "_Toe0", P.get(s + "_Foot", []))
				if t.is_empty():
					continue
				var lo := 9.0
				for v: Vector3 in t:
					lo = minf(lo, v.y)
				var sp := []
				var first := -1.0
				var cnt := 0
				for i in N:
					var a: Vector3 = t[i]
					var b: Vector3 = t[(i + 1) % N]
					var on: bool = a.y < lo + 0.025
					if on:
						cnt += 1
						sp.append(-(b.z - a.z) * N / L)
						if (t[(i - 1 + N) % N] as Vector3).y >= lo + 0.025:
							first = float(i) / N
				sp.sort()
				line += " %s 触地 %.2f 占 %.2f 步速 %.2f" % [s, first, float(cnt) / N, sp[sp.size() / 2] if sp.size() > 0 else 0.0]
			print(line)
		root.queue_free()
	quit()
