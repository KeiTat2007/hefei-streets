class_name SettingsPanel
extends PanelContainer
## 设置：主菜单和暂停菜单共用。改动立即生效并保存。

signal closed
var waiting := ""
var key_btn := {}

func _ready() -> void:
	add_theme_stylebox_override("panel", UiKit.box(Color(0.07, 0.085, 0.095, 0.96), 8, Vector2(28, 24)))
	custom_minimum_size = Vector2(780, 0)
	var v := UiKit.vbox(14)
	add_child(v)
	v.add_child(UiKit.label("设置", 26, UiKit.TEXT, true))
	var cols := UiKit.hbox(36)
	v.add_child(cols)
	var a := UiKit.vbox(12)
	a.custom_minimum_size.x = 330
	cols.add_child(a)
	_slider(a, "鼠标灵敏度", 0.3, 3.0, Settings.mouse_sens, func(x: float) -> void: Settings.mouse_sens = x)
	_slider(a, "音乐音量", 0.0, 1.0, Settings.music.vol, func(x: float) -> void:
		Settings.music.vol = x
		Radio.apply_volume())
	_slider(a, "音效音量", 0.0, 1.0, Settings.volume, func(x: float) -> void:
		Settings.volume = x
		Sfx.apply_volume())
	_slider(a, "镜头晃动", 0.0, 1.0, Settings.race_ui.shake, func(x: float) -> void: Settings.race_ui.shake = x)
	_check(a, "手柄震动", Settings.race_ui.rumble, func(x: bool) -> void: Settings.race_ui.rumble = x)
	_check(a, "全屏", Settings.fullscreen, func(x: bool) -> void: Settings.fullscreen = x)
	_option(a, "推荐路线", ["不显示", "地图画线", "再加箭头"], Settings.race_ui.guide, func(i: int) -> void: Settings.race_ui.guide = i)
	_option(a, "画质", ["流畅", "平衡", "精细"], Settings.quality, func(i: int) -> void: Settings.quality = i)
	_option(a, "帧率上限", ["30", "45", "60"], [30, 45, 60].find(Settings.fps_cap), func(i: int) -> void: Settings.fps_cap = [30, 45, 60][i])
	a.add_child(UiKit.label("画质里的阴影距离在下次进入游戏时生效", 13, UiKit.DIM))
	var b := UiKit.vbox(6)
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	cols.add_child(b)
	b.add_child(UiKit.label("按键（点一下再按新键）。手柄：左摇杆转向，右扳机油门，左扳机刹车，A 手刹，X 氮气，Y 重置，B 看后面，右摇杆换台换歌", 14, UiKit.DIM))
	(b.get_child(0) as Label).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var sc := ScrollContainer.new()
	sc.custom_minimum_size = Vector2(0, 330)
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	b.add_child(sc)
	var g := UiKit.vbox(5)
	g.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(g)
	for k: String in Settings.RACE_KEYS:
		var h := UiKit.hbox()
		var l := UiKit.label(Settings.RACE_KEYS[k], 15)
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(l)
		var bt := UiKit.button(Settings.key_name(k), func() -> void: _wait(k), 104)
		bt.add_theme_font_size_override("font_size", 14)
		key_btn[k] = bt
		h.add_child(bt)
		g.add_child(h)
	var row := UiKit.hbox()
	row.alignment = BoxContainer.ALIGNMENT_END
	row.add_child(UiKit.button("恢复默认按键", func() -> void:
		Settings.reset_keys()
		_refresh()))
	row.add_child(UiKit.button("完成", func() -> void:
		Settings.save_cfg()
		closed.emit(), 120))
	v.add_child(row)

func _row(p: Control, t: String) -> HBoxContainer:
	var h := UiKit.hbox()
	var l := UiKit.label(t, 16)
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(l)
	p.add_child(h)
	return h

func _slider(p: Control, t: String, lo: float, hi: float, val: float, f: Callable) -> void:
	var s := HSlider.new()
	s.min_value = lo
	s.max_value = hi
	s.step = 0.05
	s.value = val
	s.custom_minimum_size = Vector2(170, 24)
	s.value_changed.connect(f)
	_row(p, t).add_child(s)

func _check(p: Control, t: String, val: bool, f: Callable) -> void:
	var c := CheckButton.new()
	c.button_pressed = val
	c.toggled.connect(func(x: bool) -> void:
		f.call(x)
		Settings.apply_video(get_viewport()))
	_row(p, t).add_child(c)

func _option(p: Control, t: String, items: Array, val: int, f: Callable) -> void:
	var o := OptionButton.new()
	for i: String in items:
		o.add_item(i)
	o.selected = maxi(0, val)
	o.custom_minimum_size.x = 110
	o.item_selected.connect(func(i: int) -> void:
		f.call(i)
		Settings.apply_video(get_viewport()))
	_row(p, t).add_child(o)

func _wait(k: String) -> void:
	_refresh()
	waiting = k
	key_btn[k].text = "按键…"

func _refresh() -> void:
	waiting = ""
	for k: String in key_btn:
		key_btn[k].text = Settings.key_name(k)

func _input(e: InputEvent) -> void:
	if waiting == "" or not is_visible_in_tree() or not (e is InputEventKey) or not e.pressed:
		return
	get_viewport().set_input_as_handled()
	var code: int = e.physical_keycode
	if code != KEY_ESCAPE:
		for k: String in Settings.keys:
			if Settings.keys[k] == code and Settings.RACE_KEYS.has(k):
				Settings.keys[k] = Settings.keys[waiting]          # 冲突就互换
		Settings.keys[waiting] = code
		Settings.apply_keys()
	_refresh()
