class_name Hud
extends Control
## 游戏内界面：探索进度、名单、提示、小地图、聊天、座位、地图、暂停和诊断。

var main: Main
var w: World
var view: Control                ## 每帧重画的一层
var mini: Control
var big: Control
var toasts: VBoxContainer
var log_box: VBoxContainer
var chat_edit: LineEdit
var diag: Label
var pause: Control
var pause_info: Label
var settings: SettingsPanel
var card: PanelContainer
var act: Array = []
var car_near: Car
var ride_near := -1
var seat_open := false
var lift_open := -1             ## 正在选楼层的电梯
var shot_t := 0.0               ## 投篮力度条的摆动
var photo := false
var zone_t := 0.0
var money_t := 0.0
var money_d := 0
var hint_t := 45.0
var act_cd := 0.0
var frames := PackedFloat32Array()
var fi := 0
var last_us := 0
var B := UiKit.bold()
var R := UiKit.reg()

func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	theme = UiKit.theme()
	mouse_filter = MOUSE_FILTER_IGNORE
	view = _layer(_draw_view)
	mini = Control.new()
	mini.clip_contents = true
	mini.set_anchors_and_offsets_preset(PRESET_BOTTOM_LEFT)
	mini.offset_left = 24
	mini.offset_right = 224
	mini.offset_top = -224
	mini.offset_bottom = -24
	mini.mouse_filter = MOUSE_FILTER_IGNORE
	mini.draw.connect(_draw_mini)
	add_child(mini)
	toasts = UiKit.vbox(4)
	toasts.set_anchors_and_offsets_preset(PRESET_CENTER_TOP)
	toasts.grow_horizontal = GROW_DIRECTION_BOTH
	toasts.offset_top = 92
	toasts.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(toasts)
	log_box = UiKit.vbox(2)
	log_box.set_anchors_and_offsets_preset(PRESET_BOTTOM_LEFT)
	log_box.grow_vertical = GROW_DIRECTION_BEGIN
	log_box.offset_left = 26
	log_box.offset_bottom = -282
	log_box.offset_top = -282
	log_box.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(log_box)
	chat_edit = LineEdit.new()
	chat_edit.max_length = 60
	chat_edit.placeholder_text = "说点什么，回车发送"
	chat_edit.set_anchors_and_offsets_preset(PRESET_BOTTOM_LEFT)
	chat_edit.offset_left = 24
	chat_edit.offset_right = 404
	chat_edit.offset_top = -274
	chat_edit.offset_bottom = -234
	chat_edit.visible = false
	chat_edit.text_submitted.connect(func(t: String) -> void:
		if t.strip_edges() != "":
			Net.act("chat", [t])
		_chat(false))
	add_child(chat_edit)
	big = _layer(_draw_big)
	big.visible = false
	diag = UiKit.shadow(UiKit.label("", 14))
	diag.position = Vector2(26, 210)
	diag.visible = false
	add_child(diag)
	frames.resize(600)
	w.toast.connect(_toast)
	w.chat.connect(_on_chat)
	w.zone_changed.connect(func(_s: bool) -> void: zone_t = 4.0)
	w.money_changed.connect(func(d: int) -> void:
		money_d = d
		money_t = 3.0)
	w.found.connect(_found)
	w.lifted.connect(func(n: String) -> void: _toast(n, 0))
	if DisplayServer.get_name() != "headless":
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)

func _layer(f: Callable) -> Control:
	var c := Control.new()
	c.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	c.mouse_filter = MOUSE_FILTER_IGNORE
	c.draw.connect(f)
	add_child(c)
	return c

# ---------- 输入 ----------
func _capture() -> void:
	w.ui_lock = pause != null or settings != null or chat_edit.visible
	var free := w.ui_lock or big.visible
	if not main.auto:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if free else Input.MOUSE_MODE_CAPTURED

func _chat(on: bool) -> void:
	chat_edit.visible = on
	chat_edit.text = ""
	if on:
		chat_edit.grab_focus()
	else:
		chat_edit.release_focus()
	_capture()

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		w.cam.look(e.screen_relative)
	if e is InputEventMouseButton and e.pressed and pause == null and settings == null and not chat_edit.visible and not big.visible and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		_capture()
	elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and not w.ui_lock:
		w.press_hit(0)

## 大地图上左键标目的地，右键取消
func _map_click(e: InputEventMouseButton) -> void:
	if e.button_index == MOUSE_BUTTON_LEFT:
		var q := _big_xf().affine_inverse() * big.get_local_mouse_position()
		if MapData.inside(q):
			w.fun.mark = Vector3(q.x, MapData.ground(q.x, q.y), q.y)
			Sfx.click()
	elif e.button_index == MOUSE_BUTTON_RIGHT:
		w.fun.mark = Vector3.INF

func _show_map(on: bool) -> void:
	big.visible = on
	big.queue_redraw()
	_capture()

func _input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and big.visible and not w.ui_lock:
		_map_click(e)
		get_viewport().set_input_as_handled()
		return
	if not (e is InputEventKey) or not e.pressed or e.echo:
		return
	if e.keycode == KEY_ESCAPE:
		if settings:
			return
		if chat_edit.visible:
			_chat(false)
		elif big.visible:
			_show_map(false)
		elif seat_open or lift_open >= 0:
			seat_open = false
			lift_open = -1
		else:
			toggle_pause()
		get_viewport().set_input_as_handled()
		return
	if w.ui_lock or w.me == null:
		return
	if seat_open and e.physical_keycode >= KEY_1 and e.physical_keycode <= KEY_4:
		Net.act("seat", [e.physical_keycode - KEY_1])
		seat_open = false
	elif lift_open >= 0 and e.physical_keycode >= KEY_1 and e.physical_keycode <= KEY_4:
		Net.act("lift", [lift_open, e.physical_keycode - KEY_1])
		lift_open = -1
	elif e.is_action("chat"):
		_chat(true)
	elif e.is_action("interact"):
		if act.size() > 0:
			if act[0] == "throw":
				if w.me.throw_t <= 0.0:
					Net.act("throw", [power()])
			elif act[0] == "lift":
				Sfx.click()
				lift_open = -1 if lift_open >= 0 else int(act[1])
			else:
				Sfx.click()
				Net.act("use", [act[0], act[1]])
	elif e.is_action("vehicle"):
		if w.me.car >= 0:
			Net.act("car")
		elif w.me.ride >= 0:
			Net.act("ride")
		elif ride_near >= 0:
			Net.act("ride", [ride_near])
		elif car_near:
			Net.act("car", [car_near.id])
	elif e.is_action("punch"):
		w.press_hit(0)
	elif e.is_action("shove"):
		w.press_hit(1)
	elif e.is_action("drop"):
		if w.me.carrying:
			Net.act("put")
	elif e.is_action("camera"):
		w.cam.mode = (w.cam.mode + 1) % (3 if w.me.car >= 0 else 2)
	elif e.is_action("seats"):
		seat_open = w.me.car >= 0 and not seat_open
	elif e.is_action("map"):
		_show_map(not big.visible)
	elif e.is_action("lights"):
		w.lights_on = not w.lights_on
		Sfx.click()
	elif e.is_action("dance"):
		w.dance_on = not w.dance_on and w.me.car < 0 and w.me.ride < 0
	elif e.is_action("photo"):
		photo = not photo
	elif e.is_action("radio"):
		Settings.radio = not Settings.radio
		Settings.save_cfg()
		_toast("车载电台已%s" % ("打开" if Settings.radio else "关闭"), 0)
	elif e.is_action("diag"):
		diag.visible = not diag.visible
	elif e.is_action("unstuck"):
		Net.act("unstuck")
	else:
		return
	get_viewport().set_input_as_handled()

func toggle_pause() -> void:
	if pause:
		pause.queue_free()
		pause = null
		_capture()
		return
	pause = Control.new()
	pause.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	add_child(pause)
	var dim := ColorRect.new()
	dim.color = Color(0.02, 0.03, 0.035, 0.55)
	dim.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	pause.add_child(dim)
	var p := UiKit.panel(Vector2(30, 26))
	p.set_anchors_and_offsets_preset(PRESET_CENTER)
	p.grow_horizontal = GROW_DIRECTION_BOTH
	p.grow_vertical = GROW_DIRECTION_BOTH
	pause.add_child(p)
	var v := UiKit.vbox(10)
	v.custom_minimum_size.x = 400
	p.add_child(v)
	v.add_child(UiKit.label("合肥街头", 26, UiKit.TEXT, true))
	pause_info = UiKit.label("", 16, UiKit.DIM)
	v.add_child(pause_info)
	_fill_pause()
	v.add_child(UiKit.button("继续", toggle_pause))
	v.add_child(UiKit.button("卡住了，回到安全点", func() -> void:
		Net.act("unstuck")
		toggle_pause()))
	v.add_child(UiKit.button("设置", _settings))
	if Net.is_host() and Net.mode == Net.Mode.HOST:
		var pv := UiKit.button("", func() -> void: pass)
		var lab := func() -> void: pv.text = "玩家之间会受伤：%s" % ("开" if Settings.pvp else "关")
		lab.call()
		pv.pressed.connect(func() -> void:
			Settings.pvp = not Settings.pvp
			Settings.save_cfg()
			lab.call()
			Net.event("toast", ["房主%s了玩家之间的伤害" % ("打开" if Settings.pvp else "关掉"), 0]))
		v.add_child(pv)
	v.add_child(UiKit.button("解散房间，返回主菜单" if Net.mode == Net.Mode.HOST else "返回主菜单", Net.leave))
	_capture()
	(v.get_child(2) as Button).grab_focus.call_deferred()

func _fill_pause() -> void:
	var t := ""
	if Net.mode == Net.Mode.HOST:
		var a := Net.lan_addresses()
		var tail := "" if Net.port == Net.GAME_PORT else ":%d" % Net.port
		t = "朋友可以在“加入房间”里直接看到你，或者输入地址：\n"
		for x in a.slice(0, 3):
			t += "    %s%s\n" % [x, tail]
		if a.is_empty():
			t += "    没找到局域网地址，请先连上同一个 Wi-Fi 或热点\n"
		if Net.status != "":
			t += Net.status + "\n"
	elif Net.mode == Net.Mode.SOLO:
		t = "单机游戏，进度自动保存在本机\n"
	else:
		t = "已加入房间，进度由房主保存\n"
	for pid: int in Net.roster:
		var r: Dictionary = Net.roster[pid]
		var ping := ""
		if Net.mode == Net.Mode.HOST and pid != 1:
			ping = "   %d ms" % Net.rtt(pid)
		elif Net.mode == Net.Mode.CLIENT and pid == w.my_pid:
			ping = "   %d ms" % Net.rtt()
		t += "%s%s%s\n" % [r.name, "（房主）" if pid == 1 and Net.mode != Net.Mode.SOLO else "", ping]
	t += "认识了 %d / %d 个地方\n" % [w.known.size(), Explore.places.size()]
	pause_info.text = t.strip_edges(false, true)

func _settings() -> void:
	pause.visible = false
	settings = SettingsPanel.new()
	settings.set_anchors_and_offsets_preset(PRESET_CENTER)
	settings.grow_horizontal = GROW_DIRECTION_BOTH
	settings.grow_vertical = GROW_DIRECTION_BOTH
	add_child(settings)
	settings.closed.connect(func() -> void:
		settings.queue_free()
		settings = null
		pause.visible = true)

# ---------- 消息 ----------
func _toast(t: String, kind: int) -> void:
	var l := UiKit.shadow(UiKit.label(t, 18, UiKit.AMBER if kind == 1 else UiKit.TEXT, kind == 1))
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toasts.add_child(l)
	while toasts.get_child_count() > 4:
		var c := toasts.get_child(0)
		toasts.remove_child(c)
		c.queue_free()
	var tw := l.create_tween()
	tw.tween_interval(3.2 + t.length() * 0.05)
	tw.tween_property(l, "modulate:a", 0.0, 0.6)
	tw.tween_callback(l.queue_free)

func _on_chat(who: String, slot: int, t: String) -> void:
	var l := UiKit.shadow(UiKit.label("%s：%s" % [who, t], 16, World.COLORS[slot].lerp(UiKit.TEXT, 0.35)))
	log_box.add_child(l)
	while log_box.get_child_count() > 6:
		var c := log_box.get_child(0)
		log_box.remove_child(c)
		c.queue_free()
	var tw := l.create_tween()
	tw.tween_interval(14.0)
	tw.tween_property(l, "modulate:a", 0.0, 1.0)
	tw.tween_callback(l.queue_free)

func _found(n: String, k: int, all: int) -> void:
	if card:
		card.queue_free()
	card = PanelContainer.new()
	card.add_theme_stylebox_override("panel", UiKit.box(Color(0.07, 0.085, 0.095, 0.88), 8, Vector2(26, 16)))
	card.set_anchors_and_offsets_preset(PRESET_TOP_LEFT)
	card.offset_left = 24
	card.offset_top = 84
	add_child(card)
	var v := UiKit.vbox(2)
	card.add_child(v)
	v.add_child(UiKit.label("新地点  %d / %d" % [k, all], 15, UiKit.DIM))
	v.add_child(UiKit.label(n, 26, UiKit.AMBER, true))
	v.add_child(UiKit.label("+¥10" if k < all else "+¥10　全部认识了，这一带你最熟", 16))
	var c := card
	var tw := c.create_tween()
	c.modulate.a = 0.0
	tw.tween_property(c, "modulate:a", 1.0, 0.2)
	tw.tween_interval(4.0)
	tw.tween_property(c, "modulate:a", 0.0, 0.5)
	tw.tween_callback(c.queue_free)

# ---------- 每帧 ----------
func _process(dt: float) -> void:
	var us := Time.get_ticks_usec()
	if last_us > 0:
		frames[fi % 600] = (us - last_us) / 1000.0
		fi += 1
	last_us = us
	if w.me == null:
		return
	zone_t = maxf(0.0, zone_t - dt)
	money_t = maxf(0.0, money_t - dt)
	hint_t -= dt
	shot_t = shot_t + dt if w.me.act == Explore.SHOOT else 0.0
	act_cd -= dt
	if act_cd <= 0.0:
		act_cd = 0.1
		act = w.interaction(w.me)
		var foot := w.me.car < 0 and w.me.ride < 0 and w.me.down_t <= 0.0
		car_near = w.near_car(w.me) if foot else null
		ride_near = w.props.near_ride(w.me.global_position) if foot and w.me.act == 0 else -1
		if car_near and ride_near >= 0:                         # 都够得着时选近的
			var q := car_near.global_transform.affine_inverse() * w.me.global_position
			var dc := Vector2(maxf(0, absf(q.x) - car_near.spec.w * 0.5), maxf(0, absf(q.z) - car_near.spec.len * 0.5)).length()
			if not car_near.ai and dc < 0.8:
				ride_near = -1
			else:
				car_near = null
		if pause:
			_fill_pause()
		if diag.visible:
			_diag()
	if w.me.car < 0:
		seat_open = false
	if lift_open >= 0 and (act.is_empty() or act[0] != "lift"):
		lift_open = -1
	view.visible = not photo
	mini.visible = not photo and not big.visible
	toasts.visible = not photo
	if is_instance_valid(card):
		card.visible = not photo and not big.visible
	log_box.visible = not photo
	view.queue_redraw()
	mini.queue_redraw()
	if big.visible:
		big.queue_redraw()

func stats() -> Dictionary:
	var n := 600 if fi > 600 else fi
	var a := frames.slice(0, n)
	a.sort()
	var sum := 0.0
	for x in a:
		sum += x
	return {"avg": sum / maxi(1, n), "p95": a[int(n * 0.95)] if n > 0 else 0.0, "p99": a[int(n * 0.99)] if n > 0 else 0.0}

func _diag() -> void:
	var s := stats()
	var vp := get_viewport().get_viewport_rid()
	var d := w.dbg
	var role: String = ["", "单机", "房主", "客户端"][Net.mode]
	diag.text = "帧率 %d   平均 %.1f ms   P95 %.1f   P99 %.1f\nGPU %.1f ms   绘制 %d   三角面 %d k   显存 %d MB\n%s   延迟 %d ms   收 %.1f KB/s   发 %.1f KB/s   快照 %d B\n校正 %d 次   平均 %.3f m   最大 %.2f m   丢弃快照 %d\n物理步 %.2f ms   车 %d   行人 %d   躲车 %d 次   坐标 %.1f, %.1f" % [
		Engine.get_frames_per_second(), s.avg, s.p95, s.p99,
		RenderingServer.viewport_get_measured_render_time_gpu(vp), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576,
		role, Net.rtt(), Net.stat.in_s / 1024.0, Net.stat.out_s / 1024.0, d.snap_bytes,
		d.fix, d.fix_err, d.fix_max, d.late, d.sim_ms, w.cars.size(), w.npcs.list.size(), w.npcs.dodged, w.me.global_position.x, w.me.global_position.z]

func _panel(r: Rect2, a := 0.80) -> void:
	view.draw_style_box(UiKit.box(Color(0.07, 0.085, 0.095, a), 8), r)

func _text(ci: CanvasItem, p: Vector2, t: String, s: int, c := UiKit.TEXT, f: Font = null, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0) -> void:
	var fo := f if f else R
	ci.draw_string_outline(fo, p, t, align, width, s, 5, Color(0, 0, 0, 0.45 * c.a))
	ci.draw_string(fo, p, t, align, width, s, c)

func _draw_view() -> void:
	if w.me == null:
		return
	var S := view.size
	_tags(S)
	_walk_card()
	_roster(S)
	_place(S)
	_prompts(S)
	if w.me.car >= 0:
		_dash(S)
	elif w.me.ride >= 0:
		_text(view, Vector2(S.x - 214, S.y - 46), str(absi(roundi(w.me.ride_speed() * 3.6))), 58, UiKit.TEXT, B, HORIZONTAL_ALIGNMENT_RIGHT, 130)
		_text(view, Vector2(S.x - 78, S.y - 48), "km/h", 16, UiKit.DIM)
	_health(S)
	if seat_open:
		_seats(S)
	if lift_open >= 0:
		_lift(S)
	if w.me.act == Explore.SHOOT:
		_power(S)

## 体力条平时不显示，受伤才出来；画面边上的红晕随疼痛淡掉
func _health(S: Vector2) -> void:
	var p := w.me
	if p.pain > 0.0:
		var a := minf(0.42, p.pain * 0.45)
		for i in 10:
			var g := i * 11.0
			view.draw_rect(Rect2(g, g, S.x - g * 2.0, S.y - g * 2.0), Color(0.62, 0.05, 0.03, a * (1.0 - i / 10.0)), false, 12.0)
	if p.hp < 99.5:
		var r := Rect2(24, S.y - 246, 200, 10)
		view.draw_style_box(UiKit.box(Color(0.07, 0.085, 0.095, 0.85), 5), r.grow(3))
		view.draw_style_box(UiKit.box(UiKit.RED if p.hp < 30.0 else (UiKit.AMBER if p.hp < 60.0 else Color(0.50, 0.80, 0.45)), 4), Rect2(r.position, Vector2(maxf(4.0, r.size.x * p.hp / 100.0), r.size.y)))
	if p.down_t > 0.0 and p.hp <= 0.0:
		view.draw_rect(Rect2(Vector2.ZERO, S), Color(0, 0, 0, clampf(p.down_t * 0.5, 0.0, 0.55)))
		_text(view, Vector2(0, S.y * 0.42), "你晕过去了", 34, UiKit.TEXT, B, HORIZONTAL_ALIGNMENT_CENTER, S.x)
		_text(view, Vector2(0, S.y * 0.42 + 36), "缓一缓，%d 秒后醒来" % ceili(p.down_t), 18, UiKit.DIM, null, HORIZONTAL_ALIGNMENT_CENTER, S.x)

func _walk_card() -> void:
	var t := "认识 %d / %d 个地方" % [w.known.size(), Explore.places.size()]
	var far := ""
	if w.fun.mark != Vector3.INF:
		far = "目的地 %d 米" % roundi(w.me.global_position.distance_to(w.fun.mark))
	var wd := maxf(R.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x, R.get_string_size(far, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x) + 34.0
	_panel(Rect2(24, 24, wd, 40 if far == "" else 64), 0.55)
	_text(view, Vector2(41, 50), t, 16)
	if far != "":
		_text(view, Vector2(41, 74), far, 16, UiKit.AMBER)

## 力度条来回摆，停在亮的那一段最准
func power() -> float:
	return 0.5 - 0.5 * cos(shot_t * 3.6)

func _power(S: Vector2) -> void:
	var r := Rect2(S.x * 0.5 - 130, S.y - 226, 260, 14)
	view.draw_style_box(UiKit.box(Color(0.07, 0.085, 0.095, 0.85), 7), r.grow(4))
	view.draw_rect(Rect2(r.position.x + r.size.x * 0.57, r.position.y, r.size.x * 0.30, r.size.y), Color(1, 1, 1, 0.16))
	view.draw_rect(Rect2(r.position.x + r.size.x * 0.645, r.position.y, r.size.x * 0.15, r.size.y), Color(0.45, 0.80, 0.42, 0.85))
	view.draw_rect(Rect2(r.position.x + r.size.x * power() - 2.5, r.position.y - 5, 5, r.size.y + 10), UiKit.TEXT)

func _lift(S: Vector2) -> void:
	var l: Dictionary = MapData.logic.lifts[lift_open]
	var n: int = l.s.size()
	var r := Rect2(S.x * 0.5 - 150, S.y * 0.5 - 40, 300, 56 + n * 42)
	_panel(r, 0.92)
	view.draw_string(B, r.position + Vector2(20, 32), "%s　按数字选楼层" % l.n, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, UiKit.TEXT)
	for i in n:
		var here := absf(w.me.global_position.y - float(l.s[i][1])) < 1.0
		var y := r.position.y + 48 + i * 42
		if here:
			view.draw_style_box(UiKit.box(Color(1.0, 0.7, 0.27, 0.22), 5), Rect2(r.position.x + 12, y, 276, 38))
		UiKit.key(view, Vector2(r.position.x + 20, y + 6), str(i + 1))
		view.draw_string(R, Vector2(r.position.x + 60, y + 26), String(l.s[i][0]) + ("（现在在这儿）" if here else ""), HORIZONTAL_ALIGNMENT_LEFT, -1, 17, UiKit.TEXT)

func _roster(S: Vector2) -> void:
	var y := 24.0
	var m := "¥ %d" % w.my_money()
	var mw := B.get_string_size(m, HORIZONTAL_ALIGNMENT_LEFT, -1, 24).x + 32.0
	_panel(Rect2(S.x - 24 - mw, y, mw, 42))
	view.draw_string(B, Vector2(S.x - 24 - mw + 16, y + 30), m, HORIZONTAL_ALIGNMENT_LEFT, -1, 24, UiKit.TEXT)
	if money_t > 0.0 and money_d != 0:
		_text(view, Vector2(S.x - 24 - mw - 90, y + 29), "%+d" % money_d, 22, (UiKit.AMBER if money_d > 0 else UiKit.RED) * Color(1, 1, 1, minf(1, money_t)), B, HORIZONTAL_ALIGNMENT_RIGHT, 78)
	if w.players.size() < 2:
		return
	y += 56.0
	for pid: int in w.players:
		var p: Player = w.players[pid]
		var t := p.nick
		if p.carrying:
			t += "  拿着快递"
		elif p.hp <= 0.0:
			t += "  晕倒了"
		elif p.ride >= 0:
			t += "  骑车"
		elif p.car >= 0:
			t += "  驾驶中" if p.seat == 0 else "  乘车"
		_text(view, Vector2(S.x - 330, y + 14), t, 16, UiKit.TEXT, null, HORIZONTAL_ALIGNMENT_RIGHT, 282)
		view.draw_circle(Vector2(S.x - 33, y + 8), 6.5, Color(0, 0, 0, 0.5))
		view.draw_circle(Vector2(S.x - 33, y + 8), 5.0, World.COLORS[p.slot])
		y += 26.0

func _place(S: Vector2) -> void:
	var p := w.me.global_position
	var n := MapData.road_at(p)
	var pw := maxf(B.get_string_size(n, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x, 250.0 if zone_t > 0.0 else 110.0) + 40.0
	_panel(Rect2((S.x - pw) * 0.5, 24, pw, 62), 0.55)
	_text(view, Vector2(0, 50), n, 22, UiKit.TEXT, B, HORIZONTAL_ALIGNMENT_CENTER, S.x)
	var a := 1.0 if zone_t > 0.0 else 0.72
	var t := ("进入校内" if zone_t > 0.0 else "校内") if w.me.safe else ("离开校内，过街当心来往车辆" if zone_t > 0.0 else "校外")
	var c := (Color(0.70, 0.93, 0.62) if w.me.safe else UiKit.AMBER) * Color(1, 1, 1, a)
	_text(view, Vector2(0, 75), t, 16, c, null, HORIZONTAL_ALIGNMENT_CENTER, S.x)

func _line_of_keys(S: Vector2, y: float, items: Array, big_text := 19) -> void:
	var total := 0.0
	for q: Array in items:
		total += maxf(26.0, B.get_string_size(q[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x + 14.0) + 9.0 + R.get_string_size(q[1], HORIZONTAL_ALIGNMENT_LEFT, -1, big_text).x + 26.0
	var x := (S.x - total + 26.0) * 0.5
	for q: Array in items:
		x += UiKit.key(view, Vector2(x, y), q[0]) + 9.0
		_text(view, Vector2(x, y + 20), q[1], big_text)
		x += R.get_string_size(q[1], HORIZONTAL_ALIGNMENT_LEFT, -1, big_text).x + 26.0

func _prompts(S: Vector2) -> void:
	var k := func(a: String) -> String: return Settings.key_name(a)
	var it := []
	if act.size() > 0:
		it.append([k.call("interact"), act[2]])
	if ride_near >= 0:
		it.append([k.call("vehicle"), "骑共享单车" if w.props.name_of(ride_near) == "bike" else "骑电动车"])
	if w.me.car < 0 and car_near:
		var free := car_near.seats.count(0)
		if car_near.ai:
			it.append([k.call("vehicle"), "车里有人"])
		else:
			it.append([k.call("vehicle"), "上车" if car_near.seats[0] == 0 else ("坐副驾或后排，空 %d 座" % free if free > 0 else "坐满了")])
	if w.me.carrying and w.me.car < 0:
		it.append([k.call("drop"), "放回驿站"])
	if w.me.act == Explore.SHOOT:
		it.append(["WASD", "放下球走开"])
	if it.size() > 0:
		_line_of_keys(S, S.y - 176, it)
	if w.me.down_t > 0.0:
		return
	if w.me.ride >= 0:
		_line_of_keys(S, S.y - 60, [[k.call("vehicle"), "下车"], [k.call("sprint"), "加速"], [k.call("back"), "刹车 / 后退"], [k.call("jump"), "急刹"], [k.call("horn"), "车铃"]], 16)
	elif hint_t > 0.0 or w.me.car >= 0 and hint_t > -30.0:
		var h := []
		if w.me.car >= 0:
			h = [[k.call("vehicle"), "下车"], [k.call("jump"), "手刹"], [k.call("seats"), "换座"], [k.call("horn"), "喇叭"], [k.call("lights"), "车灯"], [k.call("camera"), "视角"]] if w.me.seat == 0 else [[k.call("vehicle"), "下车"], [k.call("seats"), "换座"], [k.call("camera"), "视角"], [k.call("radio"), "电台"]]
		else:
			h = [["WASD", "走动"], [k.call("sprint"), "跑"], [k.call("punch"), "出拳"], [k.call("shove"), "推"], [k.call("dance"), "跳舞"], [k.call("chat"), "聊天"], [k.call("map"), "地图"], ["Esc", "菜单"]]
		_line_of_keys(S, S.y - 60, h, 16)

func _dash(S: Vector2) -> void:
	var c := w.cars[w.me.car]
	var v := absi(roundi(c.speed() * 3.6))
	_text(view, Vector2(S.x - 214, S.y - 46), str(v), 58, UiKit.TEXT, B, HORIZONTAL_ALIGNMENT_RIGHT, 130)
	_text(view, Vector2(S.x - 78, S.y - 48), "km/h", 16, UiKit.DIM)
	if c.speed() < -0.4:
		_text(view, Vector2(S.x - 78, S.y - 74), "倒车", 16, UiKit.AMBER)
	if c.lights:
		_text(view, Vector2(S.x - 78, S.y - 96), "车灯", 14, UiKit.TEAL)

func _seats(S: Vector2) -> void:
	var c := w.cars[w.me.car]
	var r := Rect2(S.x * 0.5 - 190, S.y * 0.5 + 20, 380, 176)
	_panel(r, 0.92)
	view.draw_string(B, r.position + Vector2(20, 32), "%s　按数字换座" % c.spec.name, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, UiKit.TEXT)
	var names := ["驾驶座", "副驾驶", "后排左", "后排右"]
	for i in 4:
		var q := Rect2(r.position + Vector2(18 + (i % 2) * 176, 48 + (i / 2) * 60), Vector2(168, 52))
		var who: Player = w.players.get(c.seats[i])
		view.draw_style_box(UiKit.box(Color(1.0, 0.7, 0.27, 0.22) if who == w.me else Color(1, 1, 1, 0.07), 5), q)
		UiKit.key(view, q.position + Vector2(9, 13), str(i + 1))
		view.draw_string(R, q.position + Vector2(46, 22), names[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, UiKit.DIM)
		view.draw_string(R, q.position + Vector2(46, 42), who.nick if who else "空", HORIZONTAL_ALIGNMENT_LEFT, 116, 16, UiKit.TEXT)

func _tags(S: Vector2) -> void:
	var cam := w.cam
	var eye := cam.global_position
	var fw := -cam.global_basis.z
	# 自己标的目的地
	if w.fun.mark != Vector3.INF:
		var g := w.fun.mark + Vector3(0, 2.3, 0)
		var d := eye.distance_to(g)
		var to := g - eye
		var p: Vector2
		var edge := false
		if to.dot(fw) > 0.1:
			p = cam.unproject_position(g)
		if to.dot(fw) <= 0.1 or not Rect2(60, 130, S.x - 120, S.y - 380).has_point(p):
			var l := cam.global_transform.basis.inverse() * to
			var v := Vector2(l.x, -l.y - (0.0 if l.z < 0 else signf(l.y) * 0.0)).normalized()
			if l.z > 0.0:
				v = Vector2(signf(l.x) if l.x != 0.0 else 1.0, 0.25).normalized()
			var c := Vector2(S.x * 0.5, S.y * 0.45)
			var k := minf((S.x * 0.5 - 60) / maxf(0.001, absf(v.x)), (S.y * 0.45 - 130) / maxf(0.001, absf(v.y)))
			p = c + v * k
			edge = true
		if d > 8.5:
			MapDraw.pin(view, p, 9.0, UiKit.AMBER)
			if edge:
				var u := (p - Vector2(S.x * 0.5, S.y * 0.45)).normalized()
				MapDraw.arrow(view, p + u * 20.0, u.angle() + PI * 0.5, 8.0, UiKit.AMBER)
			_text(view, p + Vector2(-60, 28), "%d 米" % roundi(w.me.global_position.distance_to(w.fun.mark)), 14, UiKit.TEXT, null, HORIZONTAL_ALIGNMENT_CENTER, 120)
	# 队友名字和说的话
	for p: Player in w.players.values():
		var a := p.eye() + Vector3(0, 1.98 if p.car < 0 else 1.35, 0)
		var d := eye.distance_to(a)
		if (a - eye).dot(fw) < 0.2 or d > 220.0:
			continue
		var q := cam.unproject_position(a)
		if p != w.me:
			_text(view, q + Vector2(-90, -4), p.nick + ("" if d < 30.0 else "  %d 米" % roundi(d)), 16, World.COLORS[p.slot].lerp(UiKit.TEXT, 0.25), B, HORIZONTAL_ALIGNMENT_CENTER, 180)
			q.y -= 24.0
		if p.bubble_t > 0.0 and d < 60.0:
			_bubble(q, p.bubble)
	for n in w.npcs.list:
		if n.bubble_t <= 0.0:
			continue
		var a := n.pos + Vector3(0, 1.92, 0)
		var d := eye.distance_to(a)
		if d < 26.0 and (a - eye).dot(fw) > 0.2:
			_bubble(cam.unproject_position(a), n.bubble)

func _bubble(q: Vector2, t: String) -> void:
	var wd := R.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 24.0
	var r := Rect2(q + Vector2(-wd * 0.5, -40), Vector2(wd, 32))
	view.draw_style_box(UiKit.box(Color(0.96, 0.95, 0.91, 0.94), 7), r)
	view.draw_colored_polygon(PackedVector2Array([q + Vector2(-6, -9), q + Vector2(6, -9), q + Vector2(0, -1)]), Color(0.96, 0.95, 0.91, 0.94))
	view.draw_string(R, r.position + Vector2(12, 22), t, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, UiKit.INK)

func _draw_mini() -> void:
	if w.me == null:
		return
	var s := mini.size
	var z := 1.25 if w.me.car < 0 else 0.92
	var rot := w.cam.yaw
	var me := Vector2(w.me.global_position.x, w.me.global_position.z)
	var xf := Transform2D(rot, Vector2(z, z), 0.0, s * 0.5 + Vector2(0, 18)) * Transform2D(0.0, -me)
	mini.draw_rect(Rect2(Vector2.ZERO, s), Color(0.10, 0.115, 0.125))
	MapDraw.base(mini, xf)
	MapDraw.dynamic(mini, w, xf, rot, 7.0)
	var c := s * 0.5
	if w.fun.mark != Vector3.INF:
		var v := xf * Vector2(w.fun.mark.x, w.fun.mark.z) - c
		var k := maxf(absf(v.x) / (c.x - 12), absf(v.y) / (c.y - 12))
		MapDraw.pin(mini, c + v / maxf(1.0, k), 7.0, UiKit.AMBER)
	var n := Vector2(0, -1).rotated(rot)
	var np := c + n * minf((c.x - 14) / maxf(0.01, absf(n.x)), (c.y - 14) / maxf(0.01, absf(n.y)))
	mini.draw_circle(np, 10, Color(0, 0, 0, 0.6))
	mini.draw_string(B, np + Vector2(-10, 5), "北", HORIZONTAL_ALIGNMENT_CENTER, 20, 12, UiKit.TEXT)
	mini.draw_rect(Rect2(Vector2.ZERO, s), Color(1, 1, 1, 0.16), false, 2.0)

func _big_xf() -> Transform2D:
	var S := big.size
	var b := MapData.PLAY.grow(3)
	var z := minf((S.x - 120) / b.size.x, (S.y - 130) / b.size.y)
	return Transform2D(0.0, Vector2(z, z), 0.0, (S - b.size * z) * 0.5 - b.position * z + Vector2(0, 16))

func _draw_big() -> void:
	var S := big.size
	big.draw_rect(Rect2(Vector2.ZERO, S), Color(0.02, 0.03, 0.035, 0.72))
	var xf := _big_xf()
	MapDraw.base(big, xf)
	for q: Array in [["黄山路", Vector2(-120, -277), false], ["黄山路", Vector2(330, -290), false], ["肥西路", Vector2(-322, -120), true], ["槽郢路", Vector2(20, 202), false], ["金寨路高架", Vector2(372, -40), true], ["东西路", Vector2(-140, 38), false], ["郭沫若路", Vector2(484, 330), true], ["玉泉南路", Vector2(573, 400), true], ["四牌楼路", Vector2(610, 482), false], ["天使路", Vector2(626, 110), true], ["中直路", Vector2(425, 116), false], ["济慈路", Vector2(-655, -170), true], ["励学路", Vector2(-440, 52), false], ["寰宇南路", Vector2(-560, 128), false], ["理实路", Vector2(-945, -165), true], ["寰宇西路", Vector2(-998, 160), true], ["同一路", Vector2(-745, 325), true], ["同三路", Vector2(-860, 462), false]]:
		var m: Vector2 = xf * (q[1] as Vector2)
		var nm: String = q[0]
		if q[2]:
			for i in nm.length():
				_text(big, m + Vector2(-10, (i - nm.length() * 0.5) * 17.0 + 14), nm[i], 14, UiKit.TEXT, null, HORIZONTAL_ALIGNMENT_CENTER, 20)
		else:
			_text(big, m + Vector2(-60, 5), nm, 14, UiKit.TEXT, null, HORIZONTAL_ALIGNMENT_CENTER, 120)
	for q: Array in [["1号楼", Vector2(97, 4)], ["3号楼", Vector2(-80, 4)], ["4号楼", Vector2(12, -57)], ["5号楼", Vector2(98, -57)], ["西校区", Vector2(-560, -95)], ["第二教学楼", Vector2(690, 130)], ["东区食堂", Vector2(697, 220)], ["东活", Vector2(405, 220)], ["家属区", Vector2(720, -100)], ["喷漆", Vector2(MapData.RESPRAY.x, MapData.RESPRAY.z + 13)]]:
		_text(big, xf * (q[1] as Vector2) + Vector2(-60, 6), q[0], 13, UiKit.DIM.lightened(0.3), null, HORIZONTAL_ALIGNMENT_CENTER, 120)
	# 去过的写名字，没去过的只给一个问号
	for q: Array in Explore.places:
		if q[0] in ["roof", "canteen2"]:
			continue
		var at := xf * Vector2(q[2], q[3])
		if q[0] in w.known:
			big.draw_circle(at, 4.0, Color(0, 0, 0, 0.6))
			big.draw_circle(at, 3.0, UiKit.AMBER)
			_text(big, at + Vector2(-80, -7), String(q[1]), 14, UiKit.AMBER, B, HORIZONTAL_ALIGNMENT_CENTER, 160)
		else:
			big.draw_circle(at, 9.0, Color(0.07, 0.085, 0.095, 0.85))
			big.draw_string(B, at + Vector2(-9, 5), "?", HORIZONTAL_ALIGNMENT_CENTER, 18, 14, UiKit.TEXT)
	MapDraw.dynamic(big, w, xf, 0.0, 9.0)
	if w.fun.mark != Vector3.INF:
		MapDraw.pin(big, xf * Vector2(w.fun.mark.x, w.fun.mark.z), 9.0, UiKit.AMBER)
	big.draw_string(B, Vector2(0, 44), "科大三个校区一带　认识 %d / %d" % [w.known.size(), Explore.places.size()], HORIZONTAL_ALIGNMENT_CENTER, S.x, 24, UiKit.TEXT)
	_text(big, Vector2(0, S.y - 18), "左键标目的地　右键取消　%s 关闭" % Settings.key_name("map"), 15, UiKit.DIM.lightened(0.3), null, HORIZONTAL_ALIGNMENT_CENTER, S.x)
