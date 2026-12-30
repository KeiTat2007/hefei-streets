class_name RaceAfter
extends Control
## 冲线以后的界面：先看名次大字和环绕镜头，过一会儿成绩表从右边出来，不挡车。车自己接着开，想看多久看多久。

var hud: RaceHud
var race: Race
var t := 0.0
var panel: PanelContainer
var rows_box: VBoxContainer
var note_l: Label
var wait_l: Label
var btns: Array[Button] = []
var again: Button
var lobby_b: Button
var armed := false
var going := false                         ## 冲线了没有；没冲线时只是先搭好、把要用的字做好
var lines: Array[Dictionary] = []
var hl: Label
var tl: Label
var keys_l: Label
var head_s := ""
var head_t := ""

func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	panel = PanelContainer.new()
	panel.add_theme_stylebox_override("panel", UiKit.box(Color(0.05, 0.062, 0.07, 0.86), 8, Vector2(22, 18)))
	panel.set_anchors_and_offsets_preset(PRESET_CENTER_RIGHT)
	panel.grow_horizontal = GROW_DIRECTION_BEGIN
	panel.grow_vertical = GROW_DIRECTION_BOTH
	panel.offset_right = -22
	panel.offset_left = -22
	panel.modulate.a = 0.0
	add_child(panel)
	var v := UiKit.vbox(8)
	v.custom_minimum_size.x = 366
	panel.add_child(v)
	var h := UiKit.hbox(12)
	v.add_child(h)
	hl = UiKit.label("第1234名完成比赛结束", 30, UiKit.AMBER, true)
	h.add_child(hl)
	tl = UiKit.label("0123456789:.", 24, UiKit.TEXT, true)
	tl.size_flags_horizontal = SIZE_EXPAND_FILL
	tl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	h.add_child(tl)
	v.add_child(UiKit.label("%s   %s   车流%s%s" % [race.track.name, "%d 圈" % race.laps if race.track.closed else "点到点", Race.TRAFFIC[race.rules.traffic], ("   电脑%s" % RaceAI.NAMES[race.rules.level]) if race.rows.any(func(r: Race.Row) -> bool: return r.level >= 0) else ""], 14, UiKit.DIM))
	note_l = UiKit.label("", 16, UiKit.TEAL)
	v.add_child(note_l)
	rows_box = UiKit.vbox(5)
	v.add_child(rows_box)
	for i in race.rows.size():
		_line()
	wait_l = UiKit.label("", 14, UiKit.DIM)
	wait_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(wait_l)
	var g := GridContainer.new()
	g.columns = 2
	g.add_theme_constant_override("h_separation", 8)
	g.add_theme_constant_override("v_separation", 8)
	v.add_child(g)
	if Net.is_host():
		again = _b(g, "再来一局", func() -> void: Net.act("race", ["again"]))
		lobby_b = _b(g, "换赛道、换车", func() -> void: Net.act("race", ["lobby"]))
	_b(g, "隐藏界面", hud.hide_ui)
	_b(g, "音乐", hud.open_music)
	_b(g, "返回主菜单", Net.leave)
	keys_l = UiKit.label("", 13, UiKit.DIM)
	v.add_child(keys_l)
	for b in btns:
		b.disabled = true
		b.focus_mode = FOCUS_NONE
		b.mouse_filter = MOUSE_FILTER_IGNORE
	note_l.text = "新纪录，快了最快单圈纪录影子还有辆在跑，最多再等秒。都跑完以后可以开下一局由房主来0123456789"
	_say(keys_l, _keys())

func _keys() -> String:
	return "车在自动驾驶。%s 换镜头，%s 隐藏界面，%s 换台" % [Settings.key_name("camera"), Settings.key_name("photo"), Settings.key_name("radio")]

## 冲线了，开始显示。界面在倒数的时候就搭好了，这里只改字
func begin() -> void:
	going = true
	t = 0.0
	visible = true
	var me := race.my_row()
	if me == null:
		head_s = "比赛结束"
	elif me.fin >= 0.0:
		head_s = "第 %d 名" % me.place if race.mode == "race" and race.rows.size() > 1 else "完成"
		head_t = RaceHud.tm(me.fin)
	else:
		head_s = me.out if me.out != "" else "比赛结束"
	_say(hl, head_s)
	_say(tl, head_t)
	_say(keys_l, _keys())
	for b in btns:
		b.focus_mode = FOCUS_ALL
		b.mouse_filter = MOUSE_FILTER_STOP
	fill()

func _b(p: Control, s: String, f: Callable) -> Button:
	var b := UiKit.button(s, f)
	b.size_flags_horizontal = SIZE_EXPAND_FILL
	b.custom_minimum_size.x = 179
	p.add_child(b)
	btns.append(b)
	return b

## 联机时要等大家都跑完，房主才能开下一局；单机随时可以
func _can() -> bool:
	return Net.mode == Net.Mode.SOLO or race.state == Race.DONE

func fill() -> void:
	var left := 0
	var first := race.order[0].fin if not race.order.is_empty() else -1.0
	while lines.size() < race.order.size():
		_line()
	for i in lines.size():
		var L: Dictionary = lines[i]
		L.box.visible = i < race.order.size()
		if i >= race.order.size():
			continue
		var r := race.order[i]
		var c := UiKit.AMBER if r.pid == hud.w.my_pid else UiKit.TEXT
		_say(L.pos, str(i + 1) if r.out == "" else "—", c)
		_say(L.name, r.name, c)
		_say(L.sub, RaceCars.LIST[r.kind].name + ("   最快圈 " + RaceHud.tm(r.best) if r.best > 0.0 and race.laps > 1 else "") + ("   重置 %d 次" % r.resets if r.resets > 0 else ""))
		if r.fin >= 0.0:
			_say(L.gap, "" if i == 0 else "+%.2f" % (r.fin - first))
			_say(L.time, RaceHud.tm(r.fin), c)
		elif r.out != "":
			_say(L.gap, "")
			_say(L.time, r.out, UiKit.DIM)
		else:
			left += 1
			_say(L.gap, "还剩")
			_say(L.time, "%d 米" % (maxi(0, roundi((race.track.total(race.laps) - r.prog) / 10.0) * 10)), UiKit.TEAL)
	_foot(left)

func _say(l: Label, s: String, c := Color.TRANSPARENT) -> void:
	if l.text != s:
		l.text = s
	if c.a > 0.0 and l.get_meta("c", Color.TRANSPARENT) != c:
		l.set_meta("c", c)
		l.add_theme_color_override("font_color", c)

func _line() -> void:
	var h := UiKit.hbox(8)
	rows_box.add_child(h)
	var L := {"box": h, "pos": _cell(h, "1234—", 24, 19, UiKit.TEXT, true)}
	var n := UiKit.vbox(-2)
	n.size_flags_horizontal = SIZE_EXPAND_FILL
	h.add_child(n)
	L.name = UiKit.label(race.rows[lines.size()].name if lines.size() < race.rows.size() else "", 16, UiKit.TEXT)
	L.name.clip_text = true
	n.add_child(L.name)
	L.sub = UiKit.label("最快圈重置次轻锋长风飘云山猫夜隼野兔0123456789:.", 12, UiKit.DIM)
	L.sub.clip_text = true
	n.add_child(L.sub)
	L.gap = _cell(h, "+0123456789.还剩", 62, 14, UiKit.DIM, false, true)
	L.time = _cell(h, "0123456789:.米", 88, 17, UiKit.TEXT, true, true)
	lines.append(L)

func _foot(left: int) -> void:
	var n := hud.record + ("   " if hud.record != "" and race.ghost.said != "" else "") + race.ghost.said
	_say(note_l, n)
	note_l.visible = n != ""
	var s := ""
	if left > 0 and race.state == Race.RUN:
		s = "还有 %d 辆在跑" % left + ("，最多再等 %d 秒" % maxi(0, ceili(race.end_t - hud.w.clock)) if race.end_t > 0.0 else "")
		if Net.mode == Net.Mode.HOST:
			s += "。都跑完以后可以开下一局"
	if not Net.is_host():
		s += ("。" if s != "" else "") + "下一局由房主来开"
	_say(wait_l, s)
	wait_l.visible = s != ""
	if armed and again:
		again.disabled = not _can()
		lobby_b.disabled = not _can()

func _cell(p: Control, s: String, wd: float, size: int, c: Color, b := false, right := false) -> Label:
	var l := UiKit.label(s, size, c, b)
	l.custom_minimum_size.x = wd
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.size_flags_vertical = SIZE_SHRINK_CENTER
	if right:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	p.add_child(l)
	return l

func _process(dt: float) -> void:
	t += dt
	if not going:
		visible = t < 0.4
		return
	visible = not hud.photo
	RacerView.no_tags = hud.photo or t < 5.0                       # 大字还在的时候，别的车头顶的名字先不显示
	hud.w.cam.orb.ui = visible and t > 1.4
	panel.modulate.a = smoothstep(1.6, 2.3, t)
	if not armed and t > 2.1 and not Input.is_action_pressed("ui_accept") and not Input.is_action_pressed("jump") and not hud._joy(JOY_BUTTON_A):       # 冲线那一刻还按着空格的，别误点了“再来一局”
		armed = true
		for b in btns:
			b.disabled = false
		fill()
		if hud.pause == null and hud.music == null and visible:
			focus()
	queue_redraw()

func focus() -> void:
	for b in btns:
		if not b.disabled:
			b.grab_focus()
			return

func _draw() -> void:
	if not going:                                                  # 看不见，只为了把大字的字形先做出来
		hud._zoom_text(self, Vector2(600, 400), "第1234名完成比赛结束时间到", 88, 1.0, Color(1, 1, 1, 0.003))
		hud._text(self, Vector2(600, 400), "0123456789:.", 38, Color(1, 1, 1, 0.003), UiKit.bold())
		return
	var a := smoothstep(0.0, 0.35, t) * (1.0 - smoothstep(4.2, 5.0, t))
	if a <= 0.0:
		return
	var S := size
	var wd := S.x * lerpf(1.0, 0.66, smoothstep(1.4, 2.4, t))
	hud._zoom_text(self, Vector2(wd * 0.5, S.y * 0.20), head_s, 88, lerpf(1.36, 1.0, smoothstep(0.0, 0.45, t)), Color(UiKit.AMBER, a))
	if head_t != "":
		hud._text(self, Vector2(0, S.y * 0.20 + 52), head_t, 38, Color(UiKit.TEXT, a), UiKit.bold(), HORIZONTAL_ALIGNMENT_CENTER, wd)
