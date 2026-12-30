extends Node3D
## 开发用：摆人物截图。-- --out=前缀 --rows="名字:动作:时间:朝向;…|第二张…" [--dist=米 --h=高 --fov=度]
func _ready() -> void:
	add_child(SkyLight.new())
	var g := MeshInstance3D.new()
	g.mesh = PlaneMesh.new()
	g.mesh.size = Vector2(60, 60)
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color(0.42, 0.42, 0.42)
	g.material_override = gm
	add_child(g)
	var c := Camera3D.new()
	add_child(c)
	c.far = 80.0
	var n := 0
	for sheet: String in String(Settings.args.rows).split("|"):
		var hold: Array[Node] = []
		var items := sheet.split(";")
		var gap := float(Settings.args.get("gap", 0.95))
		for i in items.size():
			var q := items[i].split(":")
			var a := Avatar.new()
			add_child(a)
			hold.append(a)
			var o: Array = [q[0], Avatar.NO, 0, 0.97]
			if q[0].is_valid_int():
				o = Avatar.OUTFITS[int(q[0])]
			if q.size() > 4 and q[4] != "":
				o = [o[0], Color.html(q[4]), 0, 0.97]
			a.setup(o)
			a.position = Vector3((i - (items.size() - 1) * 0.5) * gap, 0, 0)
			a.rotation.y = PI + deg_to_rad(float(q[3]) if q.size() > 3 else 15.0)
			if q.size() > 1 and q[1] != "":
				a.play(q[1], 1.0, 0.0)
			a.anim.seek(float(q[2]) if q.size() > 2 else 0.5, true)
			a.smile = float(Settings.args.get("smile", 0))
			if Settings.args.has("carry"):
				a.carry(true)
			if Settings.args.has("ride"):
				var col := Color(0.90, 0.55, 0.03) if i % 2 == 0 else Color(0.03, 0.12, 0.26)
				var b := Npcs.ride_mesh(col, i % 2 == 0)
				b.transform = a.transform * Transform3D(Basis(Vector3.UP, PI), Vector3.ZERO)
				add_child(b)
				hold.append(b)
				a.transform = a.transform * Avatar.SADDLE
				a.helmet(col)
			if Settings.args.has("bike"):
				var mi := MeshInstance3D.new()
				mi.mesh = Props.bike(true).single({"flat": WorldMats.get_mat("flat")})
				mi.transform = a.transform * Transform3D(Basis(Vector3.UP, PI), Vector3.ZERO)
				add_child(mi)
				hold.append(mi)
			for k in 12:
				a.tick(0.02, 3.0)
			if Settings.args.has("blink"):
				a._blink = -0.08
				a._live_face(0.001)
		c.position = Vector3(float(Settings.args.get("x", 0)), float(Settings.args.get("h", 1.25)), float(Settings.args.get("dist", 5.0)))
		c.rotation_degrees.x = float(Settings.args.get("pitch", -4))
		c.fov = float(Settings.args.get("fov", 36))
		for k in 8:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s_%d.png" % [Settings.args.get("out", "user://viewer"), n])
		n += 1
		for a in hold:
			a.queue_free()
	get_tree().quit()
