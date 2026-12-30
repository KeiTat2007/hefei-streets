class_name RaceHud
extends Control
## 比赛里的界面：名次、圈数、时间、速度、氮气、小地图、倒数、提示、成绩表、暂停、聊天。大厅在 race_lobby.gd。

var main: Main
var w: World
var race: Race
var view: Control
var mini: Control
var big: Control
var toasts: VBoxContainer
var log_box: VBoxContainer
var chat_edit: LineEdit
var diag: Label
var pause: Control
var pause_info: Label
var pause_first: Button
var settings: SettingsPanel
var lobby: RaceLobby
var result: RaceAfter
var spare: RaceAfter                      ## 倒数时先搭好的成绩表，冲线时直接用
var tuner: RadioHud                      ## 换台提示和轮盘
var music: MusicPanel
var photo := false
var frames := PackedFloat32Array()
var fi := 0
var last_us := 0
var B := UiKit.bold()
var R := UiKit.reg()
var note_t := 0.0
var note_s := ""
var note_c := UiKit.TEXT
var split_t := 0.0
var split_s := ""
var split_d := 0.0
var split_has := false
var place_s := ""
var lap_t := 0.0
var lap_s := ""
var my_splits: Array = []
var record := ""                         ## 这一场刷新了什么纪录
var rumble_t := 0.0
var wind: AudioStreamPlayer
var go_flash := 0.0
var was_state := -1
var nos_v := 0.0
var spd_v := 0.0

static func tm(t: float, dec := 2) -> String:
	if t < 0.0:
		return "--"
	var m := int(t / 60.0)
	if dec == 0:
		return "%d:%02d" % [m, int(t - m * 60.0)]
	return ("%d:%0" + str(3 + dec) + "." + str(dec) + "f") % [m, t - m * 60.0]

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	theme = UiKit.theme()
	mouse_filter = MOUSE_FILTER_IGNORE
	view = _layer(_draw_view)
	mini = Control.new()
	mini.clip_contents = true
	mini.set_anchors_and_offsets_preset(PRESET_BOTTOM_LEFT)
	mini.offset_left = 24
	mini.offset_right = 244
	mini.offset_top = -244
	mini.offset_bottom = -24
	mini.mouse_filter = MOUSE_FILTER_IGNORE
	mini.draw.connect(_draw_mini)
	add_child(mini)
	toasts = UiKit.vbox(4)
	toasts.set_anchors_and_offsets_preset(PRESET_CENTER_TOP)
	toasts.grow_horizontal = GROW_DIRECTION_BOTH
	toasts.offset_top = 176
	toasts.mouse_filter = MOUSE_FILTER_IGNORE
	log_box = UiKit.vbox(2)
	log_box.set_anchors_and_offsets_preset(PRESET_BOTTOM_LEFT)
	log_box.grow_vertical = GROW_DIRECTION_BEGIN
	log_box.offset_left = 26
	log_box.offset_bottom = -300
	log_box.offset_top = -300
	log_box.mouse_filter = MOUSE_FILTER_IGNORE
	chat_edit = LineEdit.new()
	chat_edit.max_length = 60
	chat_edit.placeholder_text = "说点什么，回车发送"
	chat_edit.set_anchors_and_offsets_preset(PRESET_BOTTOM_LEFT)
	chat_edit.offset_left = 24
	chat_edit.offset_right = 404
	chat_edit.offset_top = -292
	chat_edit.offset_bottom = -254
	chat_edit.visible = false
	chat_edit.text_submitted.connect(func(t: String) -> void:
		if t.strip_edges() != "":
			Net.act("chat", [t])
		_chat(false))
	tuner = RadioHud.new()
	big = _layer(_draw_big)
	big.visible = false
	diag = UiKit.shadow(UiKit.label("", 14))
	diag.position = Vector2(26, 210)
	diag.visible = false
	add_child(diag)
	frames.resize(600)
	w.toast.connect(_toast)
	w.chat.connect(_on_chat)
	if DisplayServer.get_name() != "headless":
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
		if not Sfx.muted:
			wind = AudioStreamPlayer.new()
			wind.stream = Sfx.bank["race_wind"]
			wind.bus = "Sfx"
			wind.volume_db = -60.0
			add_child(wind)
			wind.play()

func _layer(f: Callable) -> Control:
	var c := Control.new()
	c.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	c.mouse_filter = MOUSE_FILTER_IGNORE
	c.draw.connect(f)
	add_child(c)
	return c

## 裁判在世界搭好以后才有，头一帧接上
func _bind() -> void:
	race = w.race
	lobby = RaceLobby.new()
	lobby.hud = self
	lobby.race = race
	add_child(lobby)
	for c: Control in [toasts, log_box, chat_edit, tuner]:                  # 大厅里也要看得见
		add_child(c)
	race.changed.connect(_state)
	race.note.connect(func(t: String, k: int) -> void: _note(t, [UiKit.TEXT, UiKit.TEAL, UiKit.RED][k]))
	race.passed.connect(_on_pass)
	race.lapped.connect(_on_lap)
	race.finished.connect(_on_fin)
	race.staged.connect(func() -> void:
		my_splits = []
		record = ""
		if race.mode != "free":
			_make_spare()
		split_t = 0.0
		lap_t = 0.0
		note_t = 0.0)
	_state()

func _state() -> void:
	if race.state != was_state:
		was_state = race.state
		if race.state == Race.LOBBY or race.state == Race.GRID:
			_drop_result()
			big.visible = false
			photo = false
			RacerView.no_tags = false
			if race.state == Race.GRID and w.cam.mode > 2:
				w.cam.mode = 0
			if race.state == Race.GRID and pause:
				toggle_pause()
			if race.state == Race.GRID and music:
				music.close()
	lobby.sync()
	Radio.set_racing(race.state != Race.LOBBY)
	var me := race.my_row()
	var fin := race.state == Race.DONE or race.state == Race.RUN and me != null and me.fin >= 0.0 and race.pilot != null
	if fin and result == null and race.mode != "free":
		big.visible = false
		_show_result()
	elif result:
		result.fill()
	_capture()

# ---------- 裁判的消息 ----------
func _note(t: String, c: Color) -> void:
	note_s = t
	note_c = c
	note_t = 2.6

func _key() -> String:
	var r := race.my_row()
	return "%s/%s/%d" % [race.track.id, r.kind if r else "swift", race.laps]

func _on_pass(c: int, next: int, t: float) -> void:
	var r := race.my_row()
	if r == null or r.c != c:
		return
	var g := posmod(next - 1, race.track.gates())
	place_s = String(race.track.gate(g).n)
	my_splits.append(t)
	var old: Array = Settings.bests.get(_key(), {}).get("splits", [])
	split_has = old.size() >= my_splits.size()
	split_d = t - float(old[my_splits.size() - 1]) if split_has else 0.0
	split_s = tm(t)
	split_t = 2.8
	Sfx.click("race_cp", -8.0)
	_shake_pad(0.25, 0.0, 0.10)

func _on_lap(c: int, lap: int, t: float, best: bool) -> void:
	var r := race.my_row()
	if r == null or r.c != c or race.laps <= 1:
		return
	lap_s = "第 %d 圈  %s%s" % [lap, tm(t), "   最快圈" if best and lap > 1 else ""]
	lap_t = 4.0
	Sfx.click("race_lap", -7.0)
	var k := "%s/%s" % [race.track.id, r.kind]
	var b: Dictionary = Settings.bests.get(k, {})
	if not b.has("lap") or t < float(b.lap):
		b.lap = t
		Settings.bests[k] = b
		Settings.save_soon()
		record = "最快单圈纪录 %s" % tm(t)

func _on_fin(c: int, place: int) -> void:
	var r := race.my_row()
	if r == null or r.c != c:
		return
	Sfx.click("race_fin", -5.0)
	Radio.duck(-8.0, 1.6)
	_shake_pad(0.6, 0.6, 0.5)
	my_splits.append(r.fin)
	var b: Dictionary = Settings.bests.get(_key(), {})
	if not b.has("t") or r.fin < float(b.t):
		Settings.bests[_key()] = {"t": r.fin, "splits": my_splits.duplicate()}
		if b.has("t"):
			record = "新纪录，快了 %.2f 秒" % (float(b.t) - r.fin)
		Settings.save_soon()
	_note("第 %d 名   %s" % [place, tm(r.fin)], UiKit.AMBER)
	note_t = 5.0

# ---------- 输入 ----------
func _capture() -> void:
	var menu := pause != null or settings != null or music != null or chat_edit.visible or race == null or race.state == Race.LOBBY or result != null
	w.ui_lock = menu
	if not main.auto:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if (menu or big.visible) and not (result and photo and pause == null and music == null) else Input.MOUSE_MODE_CAPTURED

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

func _cam_mode() -> void:
	w.cam.mode = (w.cam.mode + 1) % 3
	w.cam.snap = true
	_note(["追尾近", "追尾远", "车头"][w.cam.mode], UiKit.TEXT)
	note_t = 0.9

## 冲线以后换镜头：环绕、追尾近、追尾远、车头
func _after_cam() -> void:
	var o := w.cam.orb
	if o.on:
		o.stop(w.cam)
		w.cam.mode = 0
		w.cam.snap = true
	elif w.cam.mode < 2:
		w.cam.mode += 1
		w.cam.snap = true
	else:
		w.cam.mode = 0
		o.start()

func hide_ui() -> void:
	photo = true
	RacerView.no_tags = true
	if get_viewport().gui_get_focus_owner():
		get_viewport().gui_get_focus_owner().release_focus()
	_capture()

func open_music() -> void:
	if music:
		return
	if pause:
		pause.visible = false
	var dim := ColorRect.new()
	dim.color = Color(0.02, 0.03, 0.035, 0.60)
	dim.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	add_child(dim)
	music = MusicPanel.new()
	music.set_anchors_and_offsets_preset(PRESET_CENTER)
	music.grow_horizontal = GROW_DIRECTION_BOTH
	music.grow_vertical = GROW_DIRECTION_BOTH
	add_child(music)
	music.closed.connect(func() -> void:
		music.queue_free()
		dim.queue_free()
		music = null
		if pause:
			pause.visible = true
			pause_first.grab_focus()
		elif result:
			result.focus()
		elif race.state == Race.LOBBY:
			lobby.sync()
			lobby.go.grab_focus()
		_capture())
	_capture()

func _ghost() -> void:
	if race.mode == "free":
		return
	Sfx.click()
	_note(race.ghost.toggle(), UiKit.TEXT)
	lobby.shown_ghost = ""

func _guide_mode() -> void:
	Settings.race_ui.guide = (int(Settings.race_ui.guide) + 1) % 3
	Settings.save_cfg()
	_note(["推荐路线：关", "推荐路线：只在地图上画线", "推荐路线：地图线 + 地面箭头"][Settings.race_ui.guide], UiKit.TEXT)

func _input(e: InputEvent) -> void:
	if race == null:
		return
	if not chat_edit.visible and settings == null and tuner.handle(e):
		get_viewport().set_input_as_handled()
		return
	if music:
		return
	if result and photo and pause == null:                         # 看车的时候按什么都把界面叫回来，这一下不当别的用
		if e.is_pressed() and not e.is_echo() and (e is InputEventKey or e is InputEventMouseButton or e is InputEventJoypadButton):
			photo = false
			RacerView.no_tags = false
			_capture()
			result.focus.call_deferred()
			get_viewport().set_input_as_handled()
		return
	if e is InputEventJoypadButton and e.pressed:
		if _pad(e.button_index):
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
			big.visible = false
			_capture()
		else:
			toggle_pause()
		get_viewport().set_input_as_handled()
		return
	if chat_edit.visible or pause or settings:
		return
	if e.is_action("chat"):
		_chat(true)
	elif e.is_action("diag"):
		diag.visible = not diag.visible
	elif result != null and e.is_action("camera"):
		_after_cam()
	elif result != null and e.is_action("photo"):
		hide_ui()
	elif race.state == Race.LOBBY or result != null:
		return
	elif e.is_action("reset"):
		Net.act("race", ["reset"])
	elif e.is_action("camera"):
		_cam_mode()
	elif e.is_action("guide"):
		_guide_mode()
	elif e.is_action("ghost"):
		_ghost()
	elif e.is_action("map"):
		big.visible = not big.visible
		_capture()
	elif e.is_action("lights"):
		w.lights_on = not w.lights_on
		Sfx.click()
	elif e.is_action("photo"):
		photo = not photo
	else:
		return
	get_viewport().set_input_as_handled()

func _pad(b: int) -> bool:
	if settings or music or chat_edit.visible:
		return false
	if b == JOY_BUTTON_START:
		toggle_pause()
		return true
	if result and pause == null and b == JOY_BUTTON_BACK:
		_after_cam()
		return true
	if result and pause == null and b == JOY_BUTTON_Y:
		hide_ui()
		return true
	if pause or race.state == Race.LOBBY or result != null:
		return false
	match b:
		JOY_BUTTON_Y: Net.act("race", ["reset"])
		JOY_BUTTON_BACK: _cam_mode()
		JOY_BUTTON_DPAD_UP: _guide_mode()
		JOY_BUTTON_DPAD_DOWN: big.visible = not big.visible
		_: return false
	return true

func toggle_pause() -> void:
	if pause:
		pause.queue_free()
		pause = null
		get_tree().paused = false
		_capture()
		return
	pause = Control.new()
	pause.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	add_child(pause)
	var dim := ColorRect.new()
	dim.color = Color(0.02, 0.03, 0.035, 0.60)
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
	v.add_child(UiKit.label("暂停" if Net.mode == Net.Mode.SOLO else "菜单（比赛不会停）", 26, UiKit.TEXT, true))
	pause_info = UiKit.label("", 16, UiKit.DIM)
	v.add_child(pause_info)
	_fill_pause()
	var first := UiKit.button("继续", toggle_pause)
	pause_first = first
	v.add_child(first)
	if race.state == Race.RUN or race.state == Race.GRID:
		v.add_child(UiKit.button("回到上一个检查点", func() -> void:
			toggle_pause()
			Net.act("race", ["reset"])))
		if Net.is_host():
			v.add_child(UiKit.button("重新开始", func() -> void:
				toggle_pause()
				Net.act("race", ["again"])))
		elif race.mode == "race":
			v.add_child(UiKit.button("放弃这一场", func() -> void:
				toggle_pause()
				Net.act("race", ["giveup"])))
	if race.state != Race.LOBBY and Net.is_host():
		v.add_child(UiKit.button("换赛道、换车", func() -> void:
			toggle_pause()
			Net.act("race", ["lobby"])))
	if race.mode != "free" and (race.state == Race.RUN or race.state == Race.GRID):
		var gb := UiKit.button("", Callable())
		var say := func() -> void:
			var on := race.ghost.shown()
			gb.text = "影子：%s   %s" % [("开" if on else "关"), Settings.key_name("ghost")] if not on or not race.ghost.g.is_empty() else "影子：开（%s）" % race.ghost.pick_why
			gb.clip_text = true
		gb.pressed.connect(func() -> void:
			race.ghost.toggle()
			say.call())
		say.call()
		v.add_child(gb)
	v.add_child(UiKit.button("音乐", open_music))
	v.add_child(UiKit.button("设置", _settings))
	v.add_child(UiKit.button("解散房间，返回主菜单" if Net.mode == Net.Mode.HOST else "返回主菜单", func() -> void:
		get_tree().paused = false
		Net.leave()))
	if Net.mode == Net.Mode.SOLO:
		get_tree().paused = true
	_capture()
	first.grab_focus.call_deferred()

func _exit_tree() -> void:
	get_tree().paused = false
	RacerView.no_tags = false
	Radio.set_racing(false)

func _fill_pause() -> void:
	var t := ""
	if Net.mode == Net.Mode.HOST:
		t = RaceLobby.address() + "\n"
	for pid: int in Net.roster:
		if Net.mode == Net.Mode.SOLO:
			break
		var r: Dictionary = Net.roster[pid]
		var ping := ""
		if Net.mode == Net.Mode.HOST and pid != 1:
			ping = "   %d ms" % Net.rtt(pid)
		elif Net.mode == Net.Mode.CLIENT and pid == w.my_pid:
			ping = "   %d ms" % Net.rtt()
		t += "%s%s%s\n" % [r.name, "（房主）" if pid == 1 else "", ping]
	pause_info.text = t.strip_edges(false, true)
	pause_info.visible = t != ""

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

# ---------- 每帧 ----------
func _process(dt: float) -> void:
	var us := Time.get_ticks_usec()
	if last_us > 0:
		frames[fi % 600] = (us - last_us) / 1000.0
		fi += 1
	last_us = us
	if race == null:
		if w.race == null or w.me == null:
			return
		_bind()
	note_t = maxf(0.0, note_t - dt)
	split_t = maxf(0.0, split_t - dt)
	lap_t = maxf(0.0, lap_t - dt)
	var busy := race.state != Race.LOBBY
	view.visible = busy and not photo and result == null
	tuner.at = Vector2(490, 20) if race.state == Race.LOBBY else Vector2(22, 108)
	mini.visible = busy and not photo and not big.visible and result == null
	toasts.visible = not photo
	log_box.visible = not photo
	if diag.visible and fi % 10 == 0:
		_diag()
	if pause and fi % 20 == 0:
		_fill_pause()
	if view.visible:
		view.queue_redraw()
	if mini.visible:
		mini.queue_redraw()
	if big.visible:
		big.queue_redraw()
	var c := race.cam_car()
	w.cam.rc.look_back = busy and not w.ui_lock and (Input.is_action_pressed("look") or _joy(JOY_BUTTON_B) or _joy(JOY_BUTTON_LEFT_SHOULDER))
	if result and fi % 15 == 0 and race.state == Race.RUN:
		result.fill()
	if wind:
		var v := c.vel.length() if c and not get_tree().paused else 0.0
		wind.volume_db = lerpf(wind.volume_db, -60.0 if v < 8.0 else -44.0 + 34.0 * pow(clampf(v / 65.0, 0.0, 1.1), 0.7), 1.0 - exp(-6.0 * dt))
		wind.pitch_scale = 0.75 + v / 90.0
	_feel(dt, c)
	_stuck(dt)

## 踩着油门或倒车，几秒里没挪出几米：提示可以重置
var stuck_t := 0.0
var stuck_at := Vector3.INF
func _stuck(dt: float) -> void:
	var r := race.my_row()
	if r == null or race.state != Race.RUN or r.fin >= 0.0 or r.out != "" or not race.racer(r).active or race.racer(r).fall_t > 0.0:
		stuck_t = 0.0
		stuck_at = Vector3.INF
		return
	var c := race.racer(r)
	if stuck_at == Vector3.INF or c.global_position.distance_to(stuck_at) > 4.0:
		stuck_at = c.global_position
		stuck_t = 0.0
	elif absf(c.throttle_in) > 0.3:
		stuck_t += dt

func _joy(b: int) -> bool:
	for d: int in Input.get_connected_joypads():
		if Input.is_joy_button_pressed(d, b):
			return true
	return false

## 手柄震动：撞击、漂移、压草地、氮气
func _feel(dt: float, c: Racer) -> void:
	rumble_t -= dt
	if c == null or race.my_row() == null or not race.pad_live or not bool(Settings.race_ui.rumble) or w.ui_lock:
		return
	if c.last_hit > 3.0:
		_shake_pad(0.4, clampf(c.last_hit / 14.0, 0.3, 1.0), 0.22)
		rumble_t = 0.25
	elif rumble_t <= 0.0:
		rumble_t = 0.09
		var k := 0.0
		if c.dr != 0.0:
			k = 0.22
		if c.off_road > 0.4 and c.vel.length() > 6.0:
			k = maxf(k, 0.30)
		if c.boost:
			k = maxf(k, 0.35)
		if k > 0.0:
			_shake_pad(k, k * 0.4, 0.12)

func _shake_pad(weak: float, strong: float, t: float) -> void:
	if race.pad_live and bool(Settings.race_ui.rumble):
		for d: int in Input.get_connected_joypads():
			Input.start_joy_vibration(d, clampf(weak, 0.0, 1.0), clampf(strong, 0.0, 1.0), t)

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
	diag.text = "帧率 %d   平均 %.1f ms   P95 %.1f   P99 %.1f\nGPU %.1f ms   绘制 %d   三角面 %d k   显存 %d MB\n%s   延迟 %d ms   收 %.1f KB/s   发 %.1f KB/s   快照 %d B\n校正 %d 次   平均 %.3f m   最大 %.2f m\n物理步 %.2f ms   坐标 %.1f, %.1f" % [
		Engine.get_frames_per_second(), s.avg, s.p95, s.p99,
		RenderingServer.viewport_get_measured_render_time_gpu(vp), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576,
		["", "单机", "房主", "客户端"][Net.mode], Net.rtt(), Net.stat.in_s / 1024.0, Net.stat.out_s / 1024.0, d.snap_bytes, d.fix, d.fix_err, d.fix_max, d.sim_ms, w.me.global_position.x, w.me.global_position.z]

func _text(ci: CanvasItem, p: Vector2, t: String, s: int, c := UiKit.TEXT, f: Font = null, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0) -> void:
	var fo := f if f else R
	ci.draw_string_outline(fo, p, t, align, width, s, 6, Color(0, 0, 0, 0.5 * c.a))
	ci.draw_string(fo, p, t, align, width, s, c)

## 会变大变小的大字：字号固定，只缩放。字号跟着变的话，每一帧都要重做一遍字形，正好在最要紧的时候卡
func _zoom_text(ci: CanvasItem, p: Vector2, t: String, s: int, z: float, c: Color) -> void:
	ci.draw_set_transform(p, 0.0, Vector2(z, z))
	_text(ci, Vector2(-900, 0), t, s, c, B, HORIZONTAL_ALIGNMENT_CENTER, 1800)
	ci.draw_set_transform(Vector2.ZERO)

func _draw_view() -> void:
	if race == null or race.state == Race.LOBBY or race.track == null:
		return
	var S := view.size
	var r := race.my_row()
	var c := race.cam_car()
	var watch := r == null or c == null or race.racer(r) != c
	var sh := r
	if watch and c:
		for o in race.rows:
			if race.racer(o) == c:
				sh = o
	if sh == null:
		return
	if race.mode == "free":
		_text(view, Vector2(28, 52), "自由试车", 28, UiKit.TEXT, B)
		_text(view, Vector2(28, 80), "%s 附近   %s 重置   Esc 换车或换赛道" % [race.track.name, Settings.key_name("reset")], 15, UiKit.DIM)
	else:
		_top_left(sh)
		_board(S, sh)
		_clock(S, sh)
	if c and race.state != Race.DONE:
		_gauge(S, c)
	if race.mode != "free" and race.state == Race.RUN and sh.fin < 0.0 and c:
		_compass(S, sh, c)
	_center(S, sh, watch)

func _top_left(r: Race.Row) -> void:
	var x := 36.0
	var many := race.mode == "race" and race.rows.size() > 1
	var wide := 252.0 if many else 176.0
	if race.laps <= 1:                                                     # 赛道名字长的，底板跟着加宽
		wide = maxf(wide, x + (B.get_string_size(str(r.place), HORIZONTAL_ALIGNMENT_LEFT, -1, 68).x + 74.0 if many else 0.0) + R.get_string_size(race.track.name, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x - 8.0)
	view.draw_style_box(UiKit.box(Color(0.07, 0.085, 0.095, 0.50), 8), Rect2(22, 18, wide, 76))
	if race.mode == "race" and race.rows.size() > 1:
		_text(view, Vector2(x, 78), str(r.place), 68, UiKit.AMBER if r.place == 1 else UiKit.TEXT, B)
		var wd := B.get_string_size(str(r.place), HORIZONTAL_ALIGNMENT_LEFT, -1, 68).x
		_text(view, Vector2(x + wd + 6, 78), "/ %d" % race.rows.size(), 26, UiKit.DIM, B)
		x += wd + 74.0
	var y := 46.0
	if race.laps > 1:
		_text(view, Vector2(x, y), "圈 %d / %d" % [mini(r.lap, race.laps), race.laps], 21, UiKit.TEXT, B)
		y += 28.0
	_text(view, Vector2(x, y), "检查点 %d / %d" % [r.next if r.fin < 0.0 else race.track.gates(), race.track.gates()], 21 if race.laps <= 1 else 17, UiKit.TEXT if race.laps <= 1 else UiKit.DIM, B if race.laps <= 1 else R)
	if race.laps <= 1:
		_text(view, Vector2(x, y + 26), race.track.name, 16, UiKit.DIM)

func _clock(S: Vector2, r: Race.Row) -> void:
	var t := r.fin if r.fin >= 0.0 else maxf(0.0, w.clock - race.go_t)
	_text(view, Vector2(0, 50), tm(t), 34, UiKit.TEXT, B, HORIZONTAL_ALIGNMENT_CENTER, S.x)
	var s := ""
	if race.laps > 1 and r.fin < 0.0 and race.state == Race.RUN:
		s = "本圈 %s" % tm(maxf(0.0, w.clock - r.lap_t))
	if r.best > 0.0 and race.laps > 1:
		s += "   最快圈 %s" % tm(r.best)
	if s != "":
		_text(view, Vector2(0, 76), s, 17, UiKit.DIM, null, HORIZONTAL_ALIGNMENT_CENTER, S.x)
	var gh := race.ghost
	if gh.gap_ok and r == race.my_row():                            # 和影子差多少：负的是我快
		var x := S.x * 0.5 + 96.0
		view.draw_style_box(UiKit.box(Color(0.07, 0.085, 0.095, 0.55), 6), Rect2(x - 10, 18, 104, 46))
		_text(view, Vector2(x, 34), "影子 " + RaceCars.LIST[gh.kind].name, 13, Color(RaceGhost.TINT, 0.85))
		_text(view, Vector2(x, 56), "%+.1f 秒" % gh.gap if absf(gh.gap) >= 0.05 else "持平", 20, UiKit.TEAL if gh.gap <= 0.0 else UiKit.RED, B)

## 右上：名次表，时间是和自己比的
func _board(S: Vector2, me: Race.Row) -> void:
	if race.rows.size() < 2:
		return
	var n := race.order.size()
	var at := race.order.find(me)
	var x := S.x - 284.0
	view.draw_style_box(UiKit.box(Color(0.07, 0.085, 0.095, 0.66), 8), Rect2(x, 22, 260, 14 + n * 32))
	for i in n:
		var r := race.order[i]
		var y := 34.0 + i * 32.0
		if r == me:
			view.draw_style_box(UiKit.box(Color(1.0, 0.7, 0.27, 0.20), 5), Rect2(x + 6, y - 5, 248, 30))
		view.draw_rect(Rect2(x + 34, y + 2, 5, 16), (RaceCars.PAINTS[r.color] as Color).lightened(0.25))
		_text(view, Vector2(x + 14, y + 17), str(i + 1), 18, UiKit.TEXT, B)
		_text(view, Vector2(x + 48, y + 17), r.name, 17, UiKit.TEXT if r.out == "" else UiKit.DIM, null, HORIZONTAL_ALIGNMENT_LEFT, 130)
		var s := ""
		var col := UiKit.DIM
		if r.out != "":
			s = r.out
		elif r.fin >= 0.0:
			s = tm(r.fin)
			col = UiKit.TEAL
		elif r != me and race.state == Race.RUN:
			var g := 0.0
			for k in range(mini(i, at) + 1, maxi(i, at) + 1):
				g += race.order[k].gap
			s = ("-%.1f" if i < at else "+%.1f") % g
			col = UiKit.RED if i < at else UiKit.TEAL
			if i < at and race.order[i].fin >= 0.0:
				s = ""
		_text(view, Vector2(x + 150, y + 17), s, 16, col, B, HORIZONTAL_ALIGNMENT_RIGHT, 98)

## 下一道门在哪边、多远、叫什么
func _compass(S: Vector2, r: Race.Row, c: Racer) -> void:
	var g := race.track.gate(r.next)
	var p := race.track.line.p[g.i]
	var d := p - c.global_position
	var a := angle_difference(w.cam.global_rotation.y, atan2(-d.x, -d.z))
	var q := Vector2(S.x * 0.5, 112)
	if w.cam.rc.look_back:
		a += PI
	MapDraw.arrow(view, q, -a, 13.0, UiKit.AMBER)
	# 门在画面里就在门上方标个菱形，被树和楼挡住也看得见
	var top := p + Vector3(0, 4.2 if race.track.low_at(g.i) else 8.6, 0)
	var dist := w.cam.global_position.distance_to(top)
	if dist > 28.0 and w.cam.is_position_in_frustum(top):
		var s := w.cam.unproject_position(top)
		var u := 9.0
		view.draw_colored_polygon(PackedVector2Array([s + Vector2(0, -u - 2), s + Vector2(u + 2, 0), s + Vector2(0, u + 2), s + Vector2(-u - 2, 0)]), Color(0, 0, 0, 0.6))
		view.draw_colored_polygon(PackedVector2Array([s + Vector2(0, -u), s + Vector2(u, 0), s + Vector2(0, u), s + Vector2(-u, 0)]), UiKit.AMBER)
	var n := String(g.n)
	var last := r.next == race.track.gates() - 1 and r.lap >= race.laps
	var far := Vector2(d.x, d.z).length()                     # 快到门口时门上的大字就看得见了，这行淡掉，免得叠在一起
	if far > 34.0:
		_text(view, Vector2(0, 150), "%s  %d 米" % ["终点" if last else (n if n != "" else "检查点"), roundi(far)], 17, Color(UiKit.TEXT, clampf((far - 34.0) / 10.0, 0.0, 1.0)), null, HORIZONTAL_ALIGNMENT_CENTER, S.x)

func _gauge(S: Vector2, c: Racer) -> void:
	var o := Vector2(S.x - 142, S.y - 128)
	var v := absf(c.speed()) * 3.6
	spd_v = lerpf(spd_v, v, 0.35)
	nos_v = lerpf(nos_v, c.nitro, 0.25)
	view.draw_circle(o, 108, Color(0.05, 0.06, 0.07, 0.58))
	var a0 := deg_to_rad(140)
	var a1 := deg_to_rad(400)
	view.draw_arc(o, 96, a0, a1, 48, Color(1, 1, 1, 0.14), 9.0, true)
	var rv := clampf(c.revs(), 0.0, 1.0)
	var col := UiKit.TEAL if rv < 0.72 else (UiKit.AMBER if rv < 0.90 else UiKit.RED)
	view.draw_arc(o, 96, a0, lerpf(a0, a1, maxf(0.01, rv)), 48, col, 9.0, true)
	_text(view, o + Vector2(-90, 18), str(roundi(spd_v)), 62, UiKit.TEXT, B, HORIZONTAL_ALIGNMENT_CENTER, 180)
	_text(view, o + Vector2(-90, 42), "km/h", 15, UiKit.DIM, null, HORIZONTAL_ALIGNMENT_CENTER, 180)
	var gr := "倒" if c.speed() < -0.6 else ("空" if c.locked else str(c.gear))
	_text(view, o + Vector2(-30, -42), gr, 26, UiKit.AMBER, B, HORIZONTAL_ALIGNMENT_CENTER, 60)
	if c.nos_on:
		var q := Rect2(o + Vector2(-54, 62), Vector2(108, 10))
		view.draw_style_box(UiKit.box(Color(0, 0, 0, 0.55), 5), q.grow(2))
		if nos_v > 0.02:
			view.draw_style_box(UiKit.box(Color(0.35, 0.62, 1.0) if not c.boost else Color(0.75, 0.90, 1.0), 4), Rect2(q.position, Vector2(maxf(6.0, q.size.x * nos_v), q.size.y)))
		_text(view, o + Vector2(-54, 92), "氮气 %s" % (Settings.key_name("sprint") if not race.pad_live else "X"), 13, UiKit.DIM, null, HORIZONTAL_ALIGNMENT_CENTER, 108)
	if c.draft > 0.35:
		_text(view, o + Vector2(-90, -118), "尾流", 17, UiKit.TEAL, B, HORIZONTAL_ALIGNMENT_CENTER, 180)
	elif c.dr != 0.0:
		_text(view, o + Vector2(-90, -118), "漂移", 17, UiKit.AMBER, B, HORIZONTAL_ALIGNMENT_CENTER, 180)

func _center(S: Vector2, r: Race.Row, watch: bool) -> void:
	var left := race.go_t - w.clock
	if race.state == Race.GRID and race.mode != "free":
		if left > 3.0:
			_text(view, Vector2(0, S.y * 0.30), race.track.name, 46, UiKit.TEXT, B, HORIZONTAL_ALIGNMENT_CENTER, S.x)
			_text(view, Vector2(0, S.y * 0.30 + 34), ("%.1f 公里 × %d 圈" % [race.track.line.len / 1000.0, race.laps]) if race.track.closed else "%.1f 公里，点到点" % (race.track.line.len / 1000.0), 20, UiKit.AMBER, null, HORIZONTAL_ALIGNMENT_CENTER, S.x)
		elif left > 0.0:
			var f := left - floorf(left)
			_zoom_text(view, Vector2(S.x * 0.5, S.y * 0.36), str(ceili(left)), 140, (120.0 + 50.0 * f) / 140.0, Color(UiKit.TEXT, 0.4 + 0.6 * f))
	elif race.state == Race.RUN and left > -1.1 and race.mode != "free":
		_text(view, Vector2(0, S.y * 0.36), "出发", 110, Color(UiKit.AMBER, clampf(1.1 + left, 0.0, 1.0)), B, HORIZONTAL_ALIGNMENT_CENTER, S.x)
	if r.wrong and race.state == Race.RUN and r.fin < 0.0 and fmod(w.clock, 0.8) < 0.55:
		_text(view, Vector2(0, S.y * 0.30), "方向反了", 44, UiKit.RED, B, HORIZONTAL_ALIGNMENT_CENTER, S.x)
	if split_t > 0.0 and not watch:
		var a := clampf(split_t, 0.0, 1.0)
		_text(view, Vector2(0, 204), place_s, 30, Color(UiKit.TEXT, a), B, HORIZONTAL_ALIGNMENT_CENTER, S.x)
		var d := ("   %+.2f" % split_d) if split_has else ""
		_text(view, Vector2(0, 232), split_s + d, 20, Color(UiKit.TEAL if split_d <= 0.0 else UiKit.RED, a) if split_has else Color(UiKit.TEXT, a), B, HORIZONTAL_ALIGNMENT_CENTER, S.x)
	if lap_t > 0.0 and not watch:
		_text(view, Vector2(0, 268), lap_s, 22, Color(UiKit.AMBER, clampf(lap_t, 0.0, 1.0)), B, HORIZONTAL_ALIGNMENT_CENTER, S.x)
	if note_t > 0.0 and result == null:
		_text(view, Vector2(0, S.y * 0.42), note_s, 28, Color(note_c, clampf(note_t * 1.5, 0.0, 1.0)), B, HORIZONTAL_ALIGNMENT_CENTER, S.x)
	if race.state == Race.RUN and race.mode == "race":
		if r.fin >= 0.0 or watch:
			var n := 0
			for o in race.rows:
				if o.fin < 0.0 and o.out == "":
					n += 1
			var tail := "   最多再等 %d 秒" % maxi(0, ceili(race.end_t - w.clock)) if race.end_t > 0.0 else ""
			_text(view, Vector2(0, S.y - 60), "还有 %d 辆在跑%s" % [n, tail], 20, UiKit.TEXT, null, HORIZONTAL_ALIGNMENT_CENTER, S.x)
		elif race.end_t > 0.0:
			_text(view, Vector2(0, S.y - 60), "已有人冲线，%d 秒后结束" % maxi(0, ceili(race.end_t - w.clock)), 19, UiKit.AMBER, null, HORIZONTAL_ALIGNMENT_CENTER, S.x)
	if stuck_t > 3.0 and not watch:
		var k := "手柄 Y" if race.pad_live else Settings.key_name("reset")
		_text(view, Vector2(0, S.y * 0.60), "卡住了？按 %s 回到%s" % [k, "路上" if race.mode == "free" else "上一个检查点"], 26, UiKit.AMBER, B, HORIZONTAL_ALIGNMENT_CENTER, S.x)
	var c := race.cam_car()
	if c and c.fall_t > 0.0:
		_text(view, Vector2(0, S.y * 0.60), "摔车了，马上扶起来", 22, UiKit.AMBER, B, HORIZONTAL_ALIGNMENT_CENTER, S.x)

# ---------- 地图 ----------
static func route(ci: CanvasItem, t: RaceTrack, xf: Transform2D, width: float, c: Color) -> void:
	var pts := PackedVector2Array()
	for i in range(0, t.line.n, 2):
		pts.append(xf * Vector2(t.line.p[i].x, t.line.p[i].z))
	pts.append(xf * Vector2(t.line.p[0].x, t.line.p[0].z) if t.closed else xf * Vector2(t.line.p[-1].x, t.line.p[-1].z))
	ci.draw_polyline(pts, Color(0, 0, 0, 0.55), width + 3.0, true)
	ci.draw_polyline(pts, c, width, true)

func _cars(ci: CanvasItem, xf: Transform2D, rot: float, s: float) -> void:
	for r in race.rows:
		var c := race.racer(r)
		if c.active and r.pid != w.my_pid:
			MapDraw.arrow(ci, xf * Vector2(c.global_position.x, c.global_position.z), rot - c.yaw, s, (RaceCars.PAINTS[r.color] as Color).lightened(0.25))
	if race.ghost.seen > 0.0 or race.ghost.fade > 0.5:
		MapDraw.arrow(ci, xf * Vector2(race.ghost.pos.x, race.ghost.pos.z), rot - race.ghost.yaw, s * 0.95, Color(RaceGhost.TINT, 0.75 * race.ghost.fade))
	var me := race.my_row()
	if me and race.racer(me).active:
		var c := race.racer(me)
		MapDraw.arrow(ci, xf * Vector2(c.global_position.x, c.global_position.z), rot - c.yaw, s * 1.3, Color.WHITE)

func _gates_on(ci: CanvasItem, xf: Transform2D, s: float) -> void:
	var r := race.my_row()
	if r == null or race.mode == "free" or r.fin >= 0.0:
		return
	for k: int in [1, 0]:
		var g := (r.next + k) % race.track.gates()
		var p := race.track.line.p[race.track.gate(g).i]
		MapDraw.pin(ci, xf * Vector2(p.x, p.z), s * (1.0 if k == 0 else 0.7), UiKit.AMBER if k == 0 else UiKit.TEAL)

func _draw_mini() -> void:
	var c := race.cam_car() if race else null
	if c == null:
		return
	var s := mini.size
	var z := lerpf(0.80, 0.46, clampf(c.vel.length() / 55.0, 0.0, 1.0))
	var rot := w.cam.yaw
	var me := Vector2(c.global_position.x, c.global_position.z)
	var xf := Transform2D(rot, Vector2(z, z), 0.0, s * 0.5 + Vector2(0, 34)) * Transform2D(0.0, -me)
	mini.draw_rect(Rect2(Vector2.ZERO, s), Color(0.10, 0.115, 0.125))
	MapDraw.base(mini, xf)
	if int(Settings.race_ui.guide) >= 1:
		route(mini, race.track, xf, 4.0, UiKit.AMBER)
	_gates_on(mini, xf, 9.0)
	_cars(mini, xf, rot, 7.0)
	mini.draw_rect(Rect2(Vector2.ZERO, s), Color(1, 1, 1, 0.16), false, 2.0)

func _draw_big() -> void:
	var S := big.size
	big.draw_rect(Rect2(Vector2.ZERO, S), Color(0.03, 0.04, 0.045, 0.90))
	var area := Rect2(40, 84, S.x - 80, S.y - 124)
	var xf := fit(MapData.PLAY.grow(3), area)
	MapDraw.base(big, xf)
	draw_track(big, race.track, xf, true)
	_gates_on(big, xf, 11.0)
	_cars(big, xf, 0.0, 9.0)
	_text(big, Vector2(42, 48), race.track.name, 28, UiKit.TEXT, B)
	_text(big, Vector2(42, 74), "橙线是推荐路线，青线是量过能开的别的走法；检查点之间怎么走随你", 15, UiKit.DIM)

static func fit(b: Rect2, area: Rect2) -> Transform2D:
	var z := minf(area.size.x / b.size.x, area.size.y / b.size.y)
	return Transform2D(0.0, Vector2(z, z), 0.0, area.position + (area.size - b.size * z) * 0.5 - b.position * z)

static func draw_track(ci: CanvasItem, t: RaceTrack, xf: Transform2D, names: bool) -> void:
	route(ci, t, xf, 4.0 if names else 3.0, UiKit.AMBER)
	for a in t.alts:
		var pts := PackedVector2Array()
		var l: RaceTrack.Line = a.line
		for p in l.p:
			pts.append(xf * Vector2(p.x, p.z))
		ci.draw_polyline(pts, UiKit.TEAL, 3.0 if names else 2.0, true)
	for i in t.gates():
		var g := t.gate(i)
		var q := xf * Vector2(t.line.p[g.i].x, t.line.p[g.i].z)
		var last := i == t.gates() - 1
		ci.draw_circle(q, 5.5 if names else 3.6, Color(0, 0, 0, 0.7))
		ci.draw_circle(q, 4.0 if names else 2.6, Color.WHITE if last else UiKit.TEXT)
		if names:
			var s := "%d %s" % [i + 1, g.n]
			ci.draw_string_outline(UiKit.reg(), q + Vector2(9, 5), s, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, 5, Color(0, 0, 0, 0.8))
			ci.draw_string(UiKit.reg(), q + Vector2(9, 5), s, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, UiKit.TEXT)
	if not t.closed:
		var q := xf * Vector2(t.line.p[t.start_i].x, t.line.p[t.start_i].z)
		ci.draw_circle(q, 7.0 if names else 4.5, UiKit.TEAL)
		if names:
			ci.draw_string_outline(UiKit.bold(), q + Vector2(10, -8), "起点", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, 5, Color(0, 0, 0, 0.8))
			ci.draw_string(UiKit.bold(), q + Vector2(10, -8), "起点", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, UiKit.TEAL)

# ---------- 成绩表 ----------
func _drop_result() -> void:
	if result:
		result.queue_free()
		result = null

func _show_result() -> void:
	if spare == null:
		_make_spare()
	result = spare
	spare = null
	result.begin()

func _make_spare() -> void:
	if spare:
		spare.queue_free()
	spare = RaceAfter.new()
	spare.hud = self
	spare.race = race
	add_child(spare)
	move_child(spare, lobby.get_index())
