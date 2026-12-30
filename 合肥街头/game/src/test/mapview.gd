extends Node3D
## 开发用：--views=x,y,z,yaw,pitch;...  --out=前缀
func _ready() -> void:
	var t0 := Time.get_ticks_msec()
	add_child(SkyLight.new())
	var b := MapBuilder.new()
	var h := Node3D.new()
	add_child(h)
	await b.build(h, func(_s: String) -> void: pass)
	print("建图 ms ", Time.get_ticks_msec() - t0)
	b.update_signals(5.0)
	Settings.apply_video(get_viewport())
	var c := Camera3D.new()
	c.fov = 62
	c.far = 1100
	add_child(c)
	var rid := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	var i := 0
	for v: String in String(Settings.args.views).split(";"):
		var q := v.split_floats(",")
		c.position = Vector3(q[0], q[1] + (0.0 if q.size() > 5 else MapData.ground(q[0], q[2])), q[2])   # 末尾多写一个数就是绝对高度，拍地下用
		c.rotation_degrees = Vector3(q[4], -q[3], 0)
		for k in 14:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		print("视角 %d GPU %.1f ms 绘制 %d 面 %dk" % [i, RenderingServer.viewport_get_measured_render_time_gpu(rid), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000])
		get_viewport().get_texture().get_image().save_png("%s_%d.png" % [Settings.args.out, i])
		i += 1
	print("视角外 内存 MB：程序 %d 显存 %d 其中贴图 %d 缓冲 %d" % [Performance.get_monitor(Performance.MEMORY_STATIC) / 1e6, Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1e6, Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1e6, Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED) / 1e6])
	get_tree().quit()
