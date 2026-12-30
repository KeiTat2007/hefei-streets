extends Node3D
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
	var i := 0
	for k: String in String(Settings.args.get("kinds", "sedan,hatch,suv,van")).split(","):
		var car := Car.new()
		add_child(car)
		car.setup(i, k, Vector3(i * 3.4 - 5.1, 0, 0), 0.0, [0, 2, 1, 4][i], "plate%d" % i)
		car.prev_x = car.global_transform
		car.cur_x = car.global_transform
		car.steer = 0.3
		car.update_visual(0.01, 1.0, 0, false)
		if i == 0:
			for s in 4:
				var a := Avatar.new()
				car.vis.add_child(a)
				a.setup(Avatar.OUTFITS[s])
				a.transform = car.seat_xform(s)
				a.play("Driving" if s == 0 else "Sit", 1.0, 0.0)
				a.anim.advance(0.5)
		i += 1
	var n := 0
	for v: String in String(Settings.args.views).split(";"):
		var q := v.split_floats(",")
		c.position = Vector3(q[0], q[1], q[2])
		c.rotation_degrees = Vector3(q[4], -q[3], 0)
		for kk in 8:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s_%d.png" % [Settings.args.out, n])
		n += 1
	get_tree().quit()
