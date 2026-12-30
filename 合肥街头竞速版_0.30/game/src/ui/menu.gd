class_name Menu
extends Control
## 主菜单。背景就是广场本身，左边选玩法，右边是自己的角色。

var main: Main
var side: Control                  ## 当前打开的子面板
var list_box: VBoxContainer
var ip: LineEdit
var msg: Label
var name_edit: LineEdit
var buttons: VBoxContainer
var busy: PanelContainer
var busy_l: Label
var tuner: RadioHud

func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	theme = UiKit.theme()
	var shade := TextureRect.new()
	var g := GradientTexture2D.new()
	var gr := Gradient.new()
	gr.set_color(0, Color(0.03, 0.04, 0.05, 0.80))
	gr.set_color(1, Color(0.03, 0.04, 0.05, 0.0))
	g.gradient = gr
	shade.texture = g
	shade.set_anchors_and_offsets_preset(PRESET_LEFT_WIDE)
	shade.offset_right = 620
	shade.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(shade)
	var v := UiKit.vbox(8)
	v.position = Vector2(84, 52)
	v.custom_minimum_size.x = 330
	add_child(v)
	v.add_child(UiKit.label("合肥街头", 66, UiKit.TEXT, true))
	v.add_child(UiKit.label("竞速版", 30, UiKit.AMBER, true))
	v.add_child(UiKit.label("%s   最多 %d 辆车同场，可以局域网联机" % [Net.version(), Race.MAX], 15, UiKit.DIM))
	var gap := Control.new()
	gap.custom_minimum_size.y = 18
	v.add_child(gap)
	buttons = UiKit.vbox(5)
	v.add_child(buttons)
	for b: Array in [["单人比赛", main.play.bind("race")], ["创建房间", main.play_host], ["加入房间", _open_join], ["计时赛", main.play.bind("trial")], ["自由试车", main.play.bind("free")], ["音乐", _open_music], ["设置", _open_settings], ["鸣谢", _open_credits], ["退出", main.quit]]:
		var bt := UiKit.button(b[0], b[1], 250)
		bt.alignment = HORIZONTAL_ALIGNMENT_LEFT
		bt.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		bt.add_theme_font_size_override("font_size", 21)
		buttons.add_child(bt)
	msg = UiKit.label("", 17, UiKit.AMBER)
	msg.custom_minimum_size = Vector2(420, 0)
	msg.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(msg)
	# 右下：名字和外观
	var me := UiKit.panel(Vector2(18, 14))
	me.set_anchors_and_offsets_preset(PRESET_BOTTOM_RIGHT)
	me.grow_horizontal = GROW_DIRECTION_BEGIN
	me.grow_vertical = GROW_DIRECTION_BEGIN
	me.offset_right = -60
	me.offset_bottom = -52
	add_child(me)
	var h := UiKit.hbox(12)
	me.add_child(h)
	h.add_child(UiKit.label("名字", 16, UiKit.DIM))
	name_edit = LineEdit.new()
	name_edit.text = Settings.player_name
	name_edit.max_length = 12
	name_edit.custom_minimum_size.x = 170
	name_edit.text_changed.connect(func(t: String) -> void:
		Settings.player_name = Net.clean_name(t)
		Settings.save_cfg())
	h.add_child(name_edit)
	h.add_child(UiKit.label("车手", 16, UiKit.DIM))
	h.add_child(UiKit.button("‹", func() -> void: main.cycle_outfit(-1), 44))
	h.add_child(UiKit.button("›", func() -> void: main.cycle_outfit(1), 44))
	busy = UiKit.panel(Vector2(34, 26))
	busy.set_anchors_and_offsets_preset(PRESET_CENTER)
	busy.grow_horizontal = GROW_DIRECTION_BOTH
	busy.grow_vertical = GROW_DIRECTION_BOTH
	busy.visible = false
	add_child(busy)
	var bv := UiKit.vbox(16)
	busy.add_child(bv)
	busy_l = UiKit.label("", 19)
	bv.add_child(busy_l)
	bv.add_child(UiKit.button("取消", Net.leave, 120))
	tuner = RadioHud.new()
	tuner.at = Vector2(700, 24)
	add_child(tuner)
	Net.rooms_changed.connect(_fill)
	(buttons.get_child(0) as Button).grab_focus.call_deferred()

func say(t: String) -> void:
	msg.text = t
	busy.visible = false

func _open(c: Control) -> void:
	if side:
		side.queue_free()
	side = c
	msg.text = ""
	if c:
		add_child(c)

func _close() -> void:
	Net.stop_find()
	_open(null)

func _open_settings() -> void:
	Net.stop_find()
	var s := SettingsPanel.new()
	s.position = Vector2(440, 90)
	s.closed.connect(_close)
	_open(s)

func _open_music() -> void:
	Net.stop_find()
	var s := MusicPanel.new()
	s.position = Vector2(390, 96)
	s.closed.connect(_close)
	_open(s)

func _open_credits() -> void:
	Net.stop_find()
	var s := CreditsPanel.new()
	s.position = Vector2(440, 90)
	s.closed.connect(_close)
	_open(s)

## 换台键在主菜单里也管用；正在打字时不抢
func _input(e: InputEvent) -> void:
	if get_viewport().gui_get_focus_owner() is LineEdit or side is SettingsPanel:
		return
	if tuner.handle(e):
		get_viewport().set_input_as_handled()

func _open_join() -> void:
	var p := UiKit.panel(Vector2(28, 24))
	p.position = Vector2(450, 120)
	p.custom_minimum_size.x = 560
	_open(p)
	var v := UiKit.vbox(12)
	p.add_child(v)
	v.add_child(UiKit.label("加入房间", 26, UiKit.TEXT, true))
	v.add_child(UiKit.label("同一个网络里的房间会自动出现在这里", 15, UiKit.DIM))
	list_box = UiKit.vbox(8)
	list_box.custom_minimum_size.y = 150
	v.add_child(list_box)
	v.add_child(UiKit.label("没有出现？输入房主屏幕上显示的地址", 15, UiKit.DIM))
	var h := UiKit.hbox()
	ip = LineEdit.new()
	ip.placeholder_text = "例如 192.168.1.23"
	ip.text = Settings.last_ip
	ip.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ip.text_submitted.connect(func(_t: String) -> void: _go(ip.text))
	h.add_child(ip)
	h.add_child(UiKit.button("加入", func() -> void: _go(ip.text), 100))
	v.add_child(h)
	v.add_child(UiKit.button("返回", _close, 100))
	Net.start_find()
	_fill()

func _fill() -> void:
	if list_box == null or not is_instance_valid(list_box):
		return
	for c in list_box.get_children():
		c.queue_free()
	if Net.rooms.is_empty():
		list_box.add_child(UiKit.label("正在找房间…", 17, UiKit.DIM))
	for k: String in Net.rooms:
		var r: Dictionary = Net.rooms[k]
		var full: bool = r.n >= r.max
		var other: bool = not Net.same_ver(r.ver)
		var b := UiKit.button("%s 的房间    %d/%d%s    %s" % [r.name, r.n, r.max, "  已满" if full else ("  版本不同" if other else ""), r.ip], func() -> void: _go("%s:%d" % [r.ip, r.port]))
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.disabled = full or other
		list_box.add_child(b)
		if other:
			var l := UiKit.label(Net.ver_msg(r.ver, false), 14, UiKit.AMBER)
			l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			list_box.add_child(l)

func _go(addr: String) -> void:
	var e := Net.join(addr)
	if e != "":
		Sfx.click("ui_no")
		msg.text = e
		return
	busy_l.text = "正在连接 %s…" % addr
	busy.visible = true
