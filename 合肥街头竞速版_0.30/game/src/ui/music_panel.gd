class_name MusicPanel
extends PanelContainer
## 音乐页：选电台、点一首歌、随机和单曲循环、两个音量、自己的音乐文件夹。主菜单、赛前页、暂停、成绩页共用。

signal closed
var view := 0                              ## 正在看哪个台的曲目，不一定在放
var tabs: Array[Button] = []
var list: ItemList
var head: Label
var sub: Label
var now_l: Label
var off_b: Button
var mine_box: Control
var path_l: Label
var msg_l: Label
var filled := ""

func _ready() -> void:
	add_theme_stylebox_override("panel", UiKit.box(Color(0.07, 0.085, 0.095, 0.97), 8, Vector2(28, 22)))
	custom_minimum_size = Vector2(860, 0)
	view = Radio.cur if Radio.cur >= 0 else Radio.last
	var v := UiKit.vbox(12)
	add_child(v)
	var top := UiKit.hbox(14)
	v.add_child(top)
	top.add_child(UiKit.label("音乐", 26, UiKit.TEXT, true))
	now_l = UiKit.label("", 15, UiKit.AMBER)
	now_l.size_flags_horizontal = SIZE_EXPAND_FILL
	now_l.clip_text = true
	now_l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	now_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	top.add_child(now_l)
	var cols := UiKit.hbox(22)
	v.add_child(cols)
	var l := UiKit.vbox(6)
	l.custom_minimum_size.x = 212
	cols.add_child(l)
	for i in Radio.stations.size():
		var b := UiKit.button(Radio.stations[i].name, func() -> void:
			view = i
			if Radio.stations[i].tracks.is_empty():
				sync()
			else:
				Radio.tune(i))
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		l.add_child(b)
		tabs.append(b)
	off_b = UiKit.button("关闭音乐", func() -> void: Radio.tune(Radio.OFF))
	off_b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	l.add_child(off_b)
	var r := UiKit.vbox(8)
	r.size_flags_horizontal = SIZE_EXPAND_FILL
	cols.add_child(r)
	head = UiKit.label("", 19, UiKit.TEXT, true)
	r.add_child(head)
	sub = UiKit.label("", 14, UiKit.DIM)
	r.add_child(sub)
	list = ItemList.new()
	list.custom_minimum_size.y = 214
	list.size_flags_vertical = SIZE_EXPAND_FILL
	list.allow_reselect = true
	list.add_theme_stylebox_override("panel", UiKit.box(Color(0, 0, 0, 0.28), 5, Vector2(8, 8)))
	list.add_theme_stylebox_override("focus", UiKit.box(Color.TRANSPARENT, 5, Vector2(8, 8), UiKit.AMBER))
	list.add_theme_stylebox_override("selected", UiKit.box(Color(1.0, 0.7, 0.27, 0.24), 4, Vector2(4, 2)))
	list.add_theme_stylebox_override("selected_focus", UiKit.box(Color(1.0, 0.7, 0.27, 0.32), 4, Vector2(4, 2)))
	list.add_theme_stylebox_override("hovered", UiKit.box(Color(1, 1, 1, 0.08), 4, Vector2(4, 2)))
	list.add_theme_color_override("font_color", UiKit.TEXT)
	list.add_theme_color_override("font_selected_color", Color.WHITE)
	list.add_theme_color_override("font_hovered_color", Color.WHITE)
	list.add_theme_font_size_override("font_size", 16)
	list.add_theme_constant_override("v_separation", 7)
	list.add_theme_color_override("guide_color", Color.TRANSPARENT)
	list.item_clicked.connect(func(i: int, _p: Vector2, b: int) -> void:
		if b == MOUSE_BUTTON_LEFT:
			_pick(i))
	list.item_activated.connect(_pick)
	r.add_child(list)
	mine_box = UiKit.vbox(6)
	r.add_child(mine_box)
	var h := UiKit.hbox(8)
	h.add_child(UiKit.button("打开音乐文件夹", func() -> void:
		if not Settings.args.has("racetest"):
			Radio.open_folder()))
	h.add_child(UiKit.button("重新读取", Radio.scan))
	msg_l = UiKit.label("", 14, UiKit.AMBER)
	msg_l.size_flags_horizontal = SIZE_EXPAND_FILL
	msg_l.clip_text = true
	h.add_child(msg_l)
	mine_box.add_child(h)
	path_l = UiKit.label("把 mp3、ogg、wav 放进 %s" % Radio.folder().replace("/", "\\"), 13, UiKit.DIM)
	path_l.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY
	mine_box.add_child(path_l)
	var ctl := UiKit.hbox(8)
	v.add_child(ctl)
	ctl.add_child(UiKit.button("上一首", func() -> void: Radio.skip(-1), 92))
	ctl.add_child(UiKit.button("下一首", func() -> void: Radio.skip(1), 92))
	_check(ctl, "随机播放", Settings.music.shuffle, Radio.set_shuffle)
	_check(ctl, "单曲循环", Settings.music.one, Radio.set_one)
	_check(ctl, "菜单里也放", Settings.music.menu, func(x: bool) -> void:
		Settings.music.menu = x
		Radio.preview = false
		Settings.save_cfg())
	var vol := UiKit.hbox(12)
	v.add_child(vol)
	_slider(vol, "音乐音量", Settings.music.vol, func(x: float) -> void:
		Settings.music.vol = x
		Radio.apply_volume())
	_slider(vol, "音效音量（引擎、碰撞）", Settings.volume, func(x: float) -> void:
		Settings.volume = x
		Sfx.apply_volume())
	var end := UiKit.hbox()
	v.add_child(end)
	var tip := UiKit.label("比赛中：%s 换台，按住出轮盘；%s、%s换歌；%s 开关。手柄：右摇杆" % [Settings.key_name("radio"), Settings.key_name("mus_prev"), Settings.key_name("mus_next"), Settings.key_name("mus_off")], 13, UiKit.DIM)
	tip.size_flags_horizontal = SIZE_EXPAND_FILL
	end.add_child(tip)
	end.add_child(UiKit.button("完成", close, 110))
	Radio.changed.connect(sync)
	Radio.tuned.connect(func() -> void:
		if Radio.cur >= 0:
			view = Radio.cur
			sync())
	sync()
	(tabs[view] if Radio.cur >= 0 else off_b).grab_focus.call_deferred()

func close() -> void:
	Settings.save_cfg()
	closed.emit()

func _pick(i: int) -> void:
	Radio.pick(view, i)

func _check(p: Control, t: String, val: bool, f: Callable) -> void:
	var c := CheckButton.new()
	c.text = t
	c.button_pressed = val
	c.add_theme_font_size_override("font_size", 15)
	c.toggled.connect(f)
	p.add_child(c)

func _slider(p: Control, t: String, val: float, f: Callable) -> void:
	p.add_child(UiKit.label(t, 15))
	var s := HSlider.new()
	s.min_value = 0.0
	s.max_value = 1.0
	s.step = 0.05
	s.value = val
	s.custom_minimum_size = Vector2(150, 24)
	s.size_flags_horizontal = SIZE_EXPAND_FILL
	s.value_changed.connect(f)
	p.add_child(s)

func sync() -> void:
	if not is_inside_tree():
		return
	var s: Dictionary = Radio.stations[view]
	head.text = s.name
	head.add_theme_color_override("font_color", RadioHud.col(view).lightened(0.2))
	sub.text = "%s   %d 首" % [s.tag, s.tracks.size()]
	mine_box.visible = s.mine
	msg_l.text = Radio.msg
	for i in tabs.size():
		var c := RadioHud.col(i)
		tabs[i].add_theme_stylebox_override("normal", UiKit.box(Color(c.darkened(0.35), 0.75) if i == Radio.cur else Color(1, 1, 1, 0.13 if i == view else 0.05), 5, Vector2(14, 9)))
	off_b.add_theme_stylebox_override("normal", UiKit.box(Color(1, 1, 1, 0.22 if Radio.cur == Radio.OFF else 0.05), 5, Vector2(14, 9)))
	now_l.text = "音乐已关闭" if Radio.cur == Radio.OFF else "正在播放  %s%s" % [Radio.title, "  ·  " + Radio.author if Radio.author != "" else ""]
	var id := "%d/%d/%s" % [view, s.tracks.size(), s.tracks[0].f if not s.tracks.is_empty() else ""]
	if id != filled:                                               # 几千首也只在换台时重填一次
		filled = id
		list.clear()
		for t: Dictionary in s.tracks:
			list.add_item(_line(t))
	for i: int in range(list.item_count) if list.item_count < 60 else [int(Radio.mem[view].i)]:
		list.set_item_text(i, _line(s.tracks[i]))
	if list.item_count == 0 and s.mine:
		list.add_item("还没有歌：点下面的按钮打开文件夹，放好以后点“重新读取”", null, false)
	elif view == Radio.cur and not s.tracks.is_empty():
		var k: int = Radio.mem[view].i
		if not list.is_selected(k):
			list.select(k)
			list.ensure_current_is_visible()
	else:
		list.deselect_all()

func _line(t: Dictionary) -> String:
	var a := String(t.title) + ("   " + String(t.author) if t.author != "" else "")
	if t.get("bad", false):
		return a + "   （读不了，已跳过）"
	return a + ("   %d:%02d" % [int(t.len) / 60, int(t.len) % 60] if float(t.len) > 0.0 else "")

func _input(e: InputEvent) -> void:
	if is_visible_in_tree() and e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		close()
	elif is_visible_in_tree() and e is InputEventJoypadButton and e.pressed and e.button_index == JOY_BUTTON_B:
		get_viewport().set_input_as_handled()
		close()
