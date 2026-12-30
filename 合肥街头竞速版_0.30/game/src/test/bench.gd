class_name Bench
extends Node
## 帧时间记录。由 tools/benchmark.ps1 启动，和机器人配合走固定路线。
## --bench=场景名 --out=文件前缀 --sec=采样秒数 --cap=0（0 为不限帧） --quality=0..2
## 计时方式：每次主循环回调之间的墙钟间隔，属于近似的呈现间隔。

var main: Main
var phase_name := ""
var names: PackedStringArray = []
var ms := PackedFloat32Array()
var gpu := PackedFloat32Array()
var cpu := PackedFloat32Array()
var ph := PackedInt32Array()
var at := PackedVector2Array()
var draws := 0
var tris := 0
var last := 0
var t_begin := 0
var boot_ms := 0
var done := false
var focused := 0

func _ready() -> void:
	process_priority = -1000
	boot_ms = Time.get_ticks_msec()
	var a := Settings.args
	if a.has("quality"):
		Settings.quality = int(a.quality)
	if DisplayServer.get_name() != "headless":
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
		DisplayServer.window_set_size(Vector2i(1280, 800))
		var scr := DisplayServer.screen_get_usable_rect()
		DisplayServer.window_set_position(scr.position + (scr.size - Vector2i(1280, 800)) / 2)
		DisplayServer.window_move_to_foreground()
		# 不限帧时关垂直同步，量余量；锁帧时用玩家日常的设置
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if int(Settings.args.get("cap", 0)) > 0 else DisplayServer.VSYNC_DISABLED)
		Settings.apply_video(get_viewport())
	Engine.max_fps = int(a.get("cap", 0))
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)

func phase(n: String) -> void:
	if not n in names:
		names.append(n)
	phase_name = n
	if t_begin == 0:
		t_begin = Time.get_ticks_msec()

func elapsed() -> float:
	return (Time.get_ticks_msec() - t_begin) / 1000.0 if t_begin > 0 else 0.0

func more() -> bool:
	return elapsed() < float(Settings.args.get("sec", 60))

func _process(_dt: float) -> void:
	var now := Time.get_ticks_usec()
	if phase_name != "" and last > 0 and not done:
		var vp := get_viewport().get_viewport_rid()
		ms.append((now - last) / 1000.0)
		focused += 1 if DisplayServer.window_is_focused() else 0
		gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
		cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(vp) + RenderingServer.get_frame_setup_time_cpu())
		ph.append(names.find(phase_name))
		var p := main.world.me.global_position if main.world and main.world.me else Vector3.ZERO
		at.append(Vector2(p.x, p.z))
		draws = maxi(draws, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
		tris = maxi(tris, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	last = now
	if main.world:
		var d := main.world.dbg
		if ms.size() > 0 and ms[-1] > 45.0 and not done and phase_name != "":
			print("慢帧 t=%.2f %.0f ms：物理 %d 步共 %.1f ms，重算 %d 步，世界画面 %.1f ms，渲染提交 %.1f ms，GPU %.1f ms，前台 %s" % [elapsed(), ms[-1], d.ticks, d.tick_us / 1000.0, d.replay, d.frame_us / 1000.0, cpu[-1], gpu[-1], DisplayServer.window_is_focused()])
		d.ticks = 0
		d.tick_us = 0
		d.replay = 0
		d.frame_us = 0

func _pct(v: PackedFloat32Array, q: float) -> float:
	if v.is_empty():
		return 0.0
	var s := v.duplicate()
	s.sort()
	return s[mini(s.size() - 1, int(s.size() * q))]

func _row(label: String, idx: int) -> String:
	var a := PackedFloat32Array()
	var g := PackedFloat32Array()
	var c := PackedFloat32Array()
	var sum := 0.0
	var gs := 0.0
	var n50 := 0
	var n100 := 0
	for i in ms.size():
		if idx < 0 or ph[i] == idx:
			a.append(ms[i])
			g.append(gpu[i])
			c.append(cpu[i])
			sum += ms[i]
			gs += gpu[i]
			n50 += 1 if ms[i] > 50.0 else 0
			n100 += 1 if ms[i] > 100.0 else 0
	return "%s,%d,%.1f,%.1f,%.2f,%.2f,%.2f,%.2f,%d,%d,%.2f,%.2f,%.2f" % [label, a.size(), sum / 1000.0, a.size() * 1000.0 / maxf(1.0, sum), _pct(a, 0.5), _pct(a, 0.95), _pct(a, 0.99), _pct(a, 1.0), n50, n100, gs / maxi(1, a.size()), _pct(g, 0.95), _pct(c, 0.95)]

func finish() -> void:
	if done:
		return
	done = true
	var pre := str(Settings.args.get("out", "user://bench"))
	var f := FileAccess.open(pre + "_summary.csv", FileAccess.WRITE)
	f.store_string(String.chr(0xFEFF))
	f.store_line("路段,帧数,秒,平均FPS,P50毫秒,P95毫秒,P99毫秒,最长毫秒,超过50毫秒次数,超过100毫秒次数,GPU平均毫秒,GPU_P95毫秒,渲染CPU_P95毫秒")
	f.store_line(_row("全程", -1))
	for i in names.size():
		f.store_line(_row(names[i], i))
	f.close()
	f = FileAccess.open(pre + "_frames.csv", FileAccess.WRITE)
	f.store_line("t_s,phase,ms,gpu_ms,x,z")
	var t := 0.0
	for i in ms.size():
		t += ms[i] / 1000.0
		f.store_line("%.3f,%d,%.2f,%.2f,%.1f,%.1f" % [t, ph[i], ms[i], gpu[i], at[i].x, at[i].y])
	f.close()
	var w := main.world
	var vp := get_viewport()
	var info := {
		"时间": Time.get_datetime_string_from_system(), "版本": ProjectSettings.get_setting("application/config/version"), "正式导出版": not OS.is_debug_build(),
		"系统": OS.get_name() + " " + OS.get_version(), "处理器": OS.get_processor_name(), "显卡": RenderingServer.get_video_adapter_name(), "显卡接口": RenderingServer.get_video_adapter_api_version(),
		"渲染器": RenderingServer.get_current_rendering_method(), "窗口": str(DisplayServer.window_get_size()), "三维渲染比例": vp.scaling_3d_scale, "画质档": ["流畅", "平衡", "精细"][Settings.quality],
		"帧率上限": Engine.max_fps, "垂直同步": DisplayServer.window_get_vsync_mode(), "前台帧占比": snappedf(float(focused) / maxi(1, ms.size()), 0.001),
		"角色": ["", "单机", "房主", "访客"][Net.mode], "进入世界用时毫秒": boot_ms, "玩家数": w.players.size() if w else 0, "车辆数": w.cars.size() if w else 0, "行人数": w.npcs.list.size() if w else 0,
		"绘制调用最大": draws, "三角面最大": tris, "显存MB": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576,
		"收KB每秒": snappedf(Net.stat.in_s / 1024.0, 0.1), "发KB每秒": snappedf(Net.stat.out_s / 1024.0, 0.1), "物理步毫秒": snappedf(w.dbg.sim_ms, 0.01) if w else 0.0,
		"计时方式": "主循环回调间隔（近似）"}
	f = FileAccess.open(pre + "_info.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(info, "  "))
	f.close()
	print("BENCH ", _row("全程", -1))
