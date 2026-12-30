extends Node3D
## 看赛车模型用：--kinds=swift,gale… --views="x,y,z,yaw,pitch;…" --out=前缀 --pose=lean,steer,brake,boost
func _ready() -> void:
	add_child(SkyLight.new())
	var g := MeshInstance3D.new()
	g.mesh = PlaneMesh.new()
	g.mesh.size = Vector2(60, 60)
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color(0.2, 0.2, 0.21)
	g.material_override = gm
	add_child(g)
	var c := Camera3D.new()
	c.fov = 40
	add_child(c)
	c.make_current()
	var ps := String(Settings.args.get("pose", "0,0,0,0")).split_floats(",")
	var rs: Array[Racer] = []
	var ks := String(Settings.args.get("kinds", "swift,gale,cloud,lynx")).split(",")
	var gap := float(Settings.args.get("gap", "3.4"))
	for i in ks.size():
		var r := Racer.new()
		add_child(r)
		r.setup(i, "", Vector3.ZERO, 0.0, i, "")
		r.fit(ks[i], int(Settings.args.get("col", str(i))))
		r.wake()
		r.place(Vector3((i - (ks.size() - 1) * 0.5) * gap, 0, 0), 0.0)
		r.view.global_transform = Transform3D(Basis(), r.position)
		r.view.seat(Avatar.OUTFITS[int(Settings.args.get("outfit", str(i)))], i)
		r.lean_a = ps[0]
		r.steer = ps[1]
		r.brake_on = ps[2] > 0.0
		r.boost = ps[3] > 0.0
		rs.append(r)
	var n := 0
	for v: String in String(Settings.args.views).split(";"):
		var q := v.split_floats(",")
		c.position = Vector3(q[0], q[1], q[2])
		c.rotation_degrees = Vector3(q[4], -q[3], 0)
		for kk in 14:
			for r in rs:
				r.view.show_state(0.05)
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s_%d.png" % [Settings.args.out, n])
		n += 1
	get_tree().quit()
