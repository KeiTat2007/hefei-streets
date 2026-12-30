class_name RaceLobby
extends Control
## 赛前页：左边选赛道，中间看车选车，右边定规则和准备。联机时规则只有房主能改。

const STAGE := Vector3(-37.5, 2.17, 62.0)

var hud: RaceHud
var race: Race
var tracks: Array[Button] = []
var tabs := {}                            ## 分组键 -> 按钮
var grp := ""                             ## 现在看的是哪一组
var seen_track := ""
var thumb: Control
var t_name: Label
var t_info: Label
var t_desc: Label
var t_best: Label
var steps := []                          ## [按钮左, 按钮右, 值标签, 取值函数]
var car_name: Label
var car_type: Label
var car_desc: Label
var bars: Control
var paints: HBoxContainer
var go: Button
var people: VBoxContainer
var wait_l: Label
var show_r: Racer
var cam: Camera3D
var dais: MeshInstance3D
var lamp: OmniLight3D
var spin := 0.6
var shown_key := ""
var kind := "swift"
var color := 0
var built := false
var rules_box: VBoxContainer
var shade: Control
var g_opt: OptionButton
var g_say: Label
var shown_ghost := "?"

static func address() -> String:
	var a := Net.lan_addresses()
	var tail := "" if Net.port == Net.GAME_PORT else ":%d" % Net.port
	if a.is_empty():
		return "没找到局域网地址，请先连上同一个 Wi-Fi 或热点"
	return "朋友在“加入房间”里能直接看到，或者输入 %s%s" % [a[0], tail] + ("\n" + Net.status if Net.status != "" else "")

func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	kind = Settings.ride[0] if RaceCars.LIST.has(Settings.ride[0]) else "swift"
	color = clampi(int(Settings.ride[1]), 0, RaceCars.PAINTS.size() - 1)
	_build()
	_send()

func _send() -> void:
	Settings.ride = [kind, color]
	Settings.save_cfg()
	Net.act("race", ["pick", kind, color])

func _host() -> bool:
	return Net.is_host()

# ---------- 搭界面 ----------
func _side(left: bool, w_: float) -> VBoxContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UiKit.box(Color(0.05, 0.062, 0.07, 0.88), 0, Vector2(22, 18)))
	p.set_anchors_and_offsets_preset(PRESET_LEFT_WIDE if left else PRESET_RIGHT_WIDE)
	if left:
		p.offset_right = w_
	else:
		p.offset_left = -w_
	add_child(p)
	var v := UiKit.vbox(8)
	p.add_child(v)
	return v

func _build() -> void:
	built = true
	var l := _side(true, 392)
	l.add_child(UiKit.label({"race": "单人比赛" if Net.mode == Net.Mode.SOLO else "房间", "trial": "计时赛", "free": "自由试车"}[race.mode], 26, UiKit.TEXT, true))
	l.add_child(UiKit.label("选赛道" if race.mode != "free" else "从哪条赛道附近出发", 15, UiKit.DIM))
	var bar := UiKit.hbox(4)
	l.add_child(bar)
	for k: String in RaceTrack.GROUPS:
		var b := UiKit.button(RaceTrack.GROUPS[k], func() -> void: _group(k))
		b.size_flags_horizontal = SIZE_EXPAND_FILL
		b.custom_minimum_size.y = 32
		b.add_theme_font_size_override("font_size", 14)
		bar.add_child(b)
		tabs[k] = b
	var list := UiKit.vbox(4)
	var most := 0
	for k: String in RaceTrack.GROUPS:
		most = maxi(most, RaceTrack.all().filter(func(e: RaceTrack) -> bool: return e.grp == k).size())
	list.custom_minimum_size.y = most * 34 + (most - 1) * 4      # 按最多的一组留高度，换组时下面不跳
	l.add_child(list)
	for t in RaceTrack.all():
		var b := UiKit.button("", func() -> void: _rule("track", t.id))
		b.custom_minimum_size.y = 34
		b.add_theme_stylebox_override("normal", UiKit.box(Color(1, 1, 1, 0.05), 5, Vector2(12, 5)))
		b.add_theme_stylebox_override("hover", UiKit.box(Color(1, 1, 1, 0.12), 5, Vector2(12, 5)))
		b.add_theme_stylebox_override("focus", UiKit.box(Color.TRANSPARENT, 5, Vector2(12, 5), UiKit.AMBER))
		b.add_theme_stylebox_override("disabled", UiKit.box(Color(1, 1, 1, 0.03), 5, Vector2(12, 5)))
		var h := UiKit.hbox(6)
		h.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
		h.offset_left = 12
		h.offset_right = -12
		h.mouse_filter = MOUSE_FILTER_IGNORE
		b.add_child(h)
		var n := UiKit.label(t.name, 17, UiKit.TEXT, true)
		n.size_flags_horizontal = SIZE_EXPAND_FILL
		h.add_child(n)
		h.add_child(UiKit.label("%.1f km" % (t.line.len / 1000.0), 14, UiKit.DIM))
		var s := UiKit.label("★".repeat(t.stars) + "☆".repeat(maxi(0, 4 - t.stars)), 13, UiKit.AMBER)
		h.add_child(s)
		b.disabled = not _host()
		list.add_child(b)
		tracks.append(b)
	thumb = Control.new()
	thumb.custom_minimum_size = Vector2(348, 200)
	thumb.clip_contents = true
	thumb.draw.connect(_draw_thumb)
	l.add_child(thumb)
	t_info = UiKit.label("", 15, UiKit.TEXT)
	l.add_child(t_info)
	t_desc = UiKit.label("", 14, UiKit.DIM)
	t_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	t_desc.custom_minimum_size.x = 348
	l.add_child(t_desc)
	t_best = UiKit.label("", 15, UiKit.TEAL)
	l.add_child(t_best)
	if race.mode != "free":
		_ghost_row(l)
	# 右边：规则、名单、开始
	var r := _side(false, 332)
	r.add_child(UiKit.label("规则", 22, UiKit.TEXT, true))
	rules_box = UiKit.vbox(5)
	r.add_child(rules_box)
	if race.mode != "free":
		_step("圈数", func() -> String: return "点到点" if not race.track.closed else ("%d 圈" % race.laps_of(race.track)), func(d: int) -> void:
			if race.track.closed:
				_rule("laps", clampi(race.laps_of(race.track) + d, 1, 20)))
	if race.mode == "race":
		_step("电脑车手", func() -> String: return "不加" if race.rules.ai == 0 else "%d 辆" % race.rules.ai, func(d: int) -> void: _rule("ai", clampi(race.rules.ai + d, 0, Race.MAX - 1)))
		_step("电脑难度", func() -> String: return RaceAI.NAMES[race.rules.level], func(d: int) -> void: _rule("level", clampi(race.rules.level + d, 0, RaceAI.ULTRA)))
		_step("电脑开什么", func() -> String: return ["汽车和摩托", "只有汽车", "只有摩托"][race.rules.mix], func(d: int) -> void: _rule("mix", posmod(race.rules.mix + d, 3)))
	_step("路上车流", func() -> String: return Race.TRAFFIC[race.rules.traffic], func(d: int) -> void: _rule("traffic", clampi(race.rules.traffic + d, 0, 2)))
	_step("路人", func() -> String: return "有" if race.rules.people else "没有", func(_d: int) -> void: _rule("people", not race.rules.people))
	_step("氮气", func() -> String: return "开" if race.rules.nos else "关", func(_d: int) -> void: _rule("nos", not race.rules.nos))
	_music_row()
	people = UiKit.vbox(4)
	r.add_child(people)
	var sp := Control.new()
	sp.size_flags_vertical = SIZE_EXPAND_FILL
	r.add_child(sp)
	wait_l = UiKit.label("", 14, UiKit.DIM)
	wait_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	wait_l.custom_minimum_size.x = 286
	r.add_child(wait_l)
	go = UiKit.button("", _go)
	go.custom_minimum_size.y = 54
	go.add_theme_font_size_override("font_size", 23)
	go.add_theme_font_override("font", UiKit.bold())
	go.add_theme_stylebox_override("normal", UiKit.box(Color(1.0, 0.62, 0.16, 0.92), 6))
	go.add_theme_stylebox_override("hover", UiKit.box(Color(1.0, 0.72, 0.30, 1.0), 6))
	go.add_theme_color_override("font_color", UiKit.INK)
	go.add_theme_color_override("font_hover_color", UiKit.INK)
	go.add_theme_color_override("font_focus_color", UiKit.INK)
	go.add_theme_color_override("font_pressed_color", UiKit.INK)
	r.add_child(go)
	r.add_child(UiKit.button("返回主菜单", Net.leave))
	# 中间：选车
	var c := PanelContainer.new()
	c.add_theme_stylebox_override("panel", UiKit.box(Color(0.05, 0.062, 0.07, 0.80), 8, Vector2(18, 12)))
	c.set_anchors_and_offsets_preset(PRESET_BOTTOM_WIDE)
	c.offset_left = 408
	c.offset_right = -348
	c.offset_bottom = -16
	c.grow_vertical = GROW_DIRECTION_BEGIN
	add_child(c)
	var v := UiKit.vbox(6)
	c.add_child(v)
	var top := UiKit.hbox(10)
	v.add_child(top)
	top.add_child(UiKit.button("‹", func() -> void: _car(-1), 46))
	var mid := UiKit.vbox(0)
	mid.size_flags_horizontal = SIZE_EXPAND_FILL
	top.add_child(mid)
	car_name = UiKit.label("", 25, UiKit.TEXT, true)
	car_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	mid.add_child(car_name)
	car_type = UiKit.label("", 14, UiKit.AMBER)
	car_type.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	mid.add_child(car_type)
	top.add_child(UiKit.button("›", func() -> void: _car(1), 46))
	bars = Control.new()
	bars.custom_minimum_size.y = 62
	bars.draw.connect(_draw_bars)
	v.add_child(bars)
	car_desc = UiKit.label("", 14, UiKit.DIM)
	car_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	car_desc.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	car_desc.custom_minimum_size.y = 40
	v.add_child(car_desc)
	paints = UiKit.hbox(7)
	paints.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_child(paints)
	for i in RaceCars.PAINTS.size():
		var b := Button.new()
		b.custom_minimum_size = Vector2(34, 26)
		b.tooltip_text = RaceCars.PAINT_NAMES[i]
		for st: String in ["normal", "hover", "pressed", "focus"]:
			b.add_theme_stylebox_override(st, UiKit.box((RaceCars.PAINTS[i] as Color).lightened(0.08), 5, Vector2(4, 4), Color.WHITE if st != "normal" else Color(1, 1, 1, 0.15)))
		b.pressed.connect(func() -> void:
			Sfx.click()
			color = i
			_send()
			sync())
		paints.add_child(b)

func _step(t: String, val: Callable, ch: Callable) -> void:
	var h := UiKit.hbox(4)
	var n := UiKit.label(t, 15, UiKit.DIM)
	n.size_flags_horizontal = SIZE_EXPAND_FILL
	h.add_child(n)
	var st := func(b: Button) -> Button:
		for s: String in ["normal", "hover", "pressed", "focus", "disabled"]:
			b.add_theme_stylebox_override(s, UiKit.box(Color(1, 1, 1, {"normal": 0.07, "hover": 0.16, "pressed": 0.2, "focus": 0.0, "disabled": 0.0}[s]), 4, Vector2(9, 2), UiKit.AMBER if s == "focus" else Color.TRANSPARENT))
		return b
	var a: Button = st.call(UiKit.button("‹", func() -> void: ch.call(-1)))
	var l := UiKit.label("", 15, UiKit.TEXT, true)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.custom_minimum_size.x = 116
	var b: Button = st.call(UiKit.button("›", func() -> void: ch.call(1)))
	for q: Control in [a, l, b]:
		h.add_child(q)
	a.disabled = not _host()
	b.disabled = not _host()
	rules_box.add_child(h)
	steps.append([a, b, l, val])

## 影子：每个人选自己的，联机时也只有自己看得见
const WHO := ["off", "mine", "any"]
func _ghost_row(p: Control) -> void:
	var h := UiKit.hbox(8)
	p.add_child(h)
	var n := UiKit.label("影子", 15, UiKit.DIM)
	h.add_child(n)
	g_opt = OptionButton.new()
	g_opt.size_flags_horizontal = SIZE_EXPAND_FILL
	g_opt.clip_text = true
	g_opt.fit_to_longest_item = false
	g_opt.add_theme_font_size_override("font_size", 15)
	g_opt.get_popup().add_theme_font_size_override("font_size", 15)
	for s: String in ["normal", "hover", "pressed", "focus"]:
		g_opt.add_theme_stylebox_override(s, UiKit.box(Color(1, 1, 1, {"normal": 0.07, "hover": 0.16, "pressed": 0.2, "focus": 0.0}[s]), 4, Vector2(9, 2), UiKit.AMBER if s == "focus" else Color.TRANSPARENT))
	h.add_child(g_opt)
	g_opt.item_selected.connect(func(i: int) -> void:
		Sfx.click()
		var a := RaceGhost.pick(race.mode)
		var who: String = g_opt.get_item_metadata(i)
		a.on = who != "off"
		if who != "off":
			a.who = who
		Settings.save_cfg()
		shown_ghost = ""
		_ghosts())
	g_say = UiKit.label("", 13, UiKit.DIM)
	g_say.clip_text = true
	p.add_child(g_say)

func _ghosts() -> void:
	if g_opt == null:
		return
	var n := race.laps_of(race.track)
	var a := RaceGhost.pick(race.mode)
	var l := GhostFile.list(race.track, n)
	var key := "%s/%d/%s/%s/%s" % [race.track.id, n, kind, a, l]
	if key == shown_ghost:
		return
	shown_ghost = key
	g_opt.clear()
	var add := func(who: String, s: String, why: String) -> void:
		var i := g_opt.item_count
		g_opt.add_item(s + ("（%s）" % why if why != "" else ""))
		g_opt.set_item_metadata(i, who)
		g_opt.set_item_disabled(i, why != "")
		if who == (a.who if a.on else "off"):
			g_opt.select(i)
	var tag := func(k: String) -> String: return "%s %s" % [RaceCars.LIST[k].name, RaceHud.tm(l[k].t)] if l.has(k) and l[k].ok else RaceCars.LIST[k].name
	var why := func(k: String) -> String: return "还没有" if not l.has(k) else l[k].why
	add.call("off", "关", "")
	add.call("mine", "当前车型：" + tag.call(kind), why.call(kind))
	var f := RaceGhost.find(race.track, n, "any", kind)
	add.call("any", "最快的一条" + ("：" + tag.call(f[0]) if f[0] != "" else ""), "" if f[0] != "" else "还没有")
	for k: String in RaceCars.ORDER:
		add.call(k, tag.call(k), why.call(k))
	# 下面一行：选的那条是什么时候跑的，或者为什么没有
	var s := ""
	if a.on:
		var q := RaceGhost.find(race.track, n, a.who, kind)
		if q[0] == "":
			s = q[1]
		else:
			s = "%s 跑的" % l[q[0]].date
			var b: Dictionary = Settings.bests.get("%s/%s/%d" % [race.track.id, q[0], n], {})
			if b.has("t") and float(b.t) < l[q[0]].t - 0.005:
				s = "更快的旧纪录 %s 当时没录影子" % RaceHud.tm(b.t)
	g_say.text = s if s != "" else "比赛中按 %s 随时开关" % Settings.key_name("ghost")

## 电台：每个人选自己的，和规则无关，不分房主
func _music_row() -> void:
	_step("电台", func() -> String: return Radio.st().get("name", "关闭"), func(d: int) -> void: Radio.step(d))
	var s: Array = steps[-1]
	s[0].disabled = false
	s[1].disabled = false
	rules_box.add_child(UiKit.button("音乐：选歌、音量、我的音乐", hud.open_music))
	Radio.changed.connect(_music_text.bind(s))

func _music_text(s: Array) -> void:
	s[2].text = s[3].call()

func _rule(k: String, v: Variant) -> void:
	if _host():
		var d := {k: v}
		if k == "track":
			d.laps = 0
		Net.act("race", ["rule", d])

func _car(d: int) -> void:
	kind = RaceCars.ORDER[posmod(RaceCars.ORDER.find(kind) + d, RaceCars.ORDER.size())]
	_send()
	sync()

func _go() -> void:
	if _host():
		Net.act("race", ["start", true])
	else:
		var me: Array = race.picks.get(hud.w.my_pid, ["", 0, false])
		Net.act("race", ["ready", not me[2]])

## 换一组看，不改选中的赛道。不是房主也能翻着看
func _group(k: String) -> void:
	grp = k
	var all := RaceTrack.all()
	for i in all.size():
		tracks[i].visible = all[i].grp == k
	for q: String in tabs:
		var on := q == k
		var here := race.track.grp == q
		for s: String in ["normal", "hover", "pressed", "focus"]:
			(tabs[q] as Button).add_theme_stylebox_override(s, UiKit.box(Color(1, 1, 1, 0.0) if s == "focus" else Color(1, 1, 1, 0.20 if on else (0.12 if s == "hover" else 0.05)), 5, Vector2(4, 4), UiKit.AMBER if s == "focus" else Color.TRANSPARENT))
		(tabs[q] as Button).add_theme_color_override("font_color", UiKit.AMBER if here else (UiKit.TEXT if on else UiKit.DIM))

# ---------- 更新 ----------
func sync() -> void:
	var on := race.state == Race.LOBBY
	if on != visible or show_r == null and on:
		visible = on
		_stage(on)
		if on:
			go.grab_focus.call_deferred()
	if not on:
		return
	var t := race.track
	var all := RaceTrack.all()
	for i in all.size():
		tracks[i].add_theme_stylebox_override("normal", UiKit.box(Color(1.0, 0.7, 0.27, 0.26) if all[i] == t else Color(1, 1, 1, 0.05), 5, Vector2(12, 5)))
		tracks[i].add_theme_stylebox_override("disabled", UiKit.box(Color(1.0, 0.7, 0.27, 0.26) if all[i] == t else Color(1, 1, 1, 0.03), 5, Vector2(12, 5)))
	if seen_track != t.id:                      # 选了别的赛道（或者房主换了），翻到它那一组
		seen_track = t.id
		_group(t.grp)
	thumb.queue_redraw()
	var n := race.laps_of(t)
	t_info.text = "%d 米%s   %d 个检查点   约 %s" % [roundi(t.line.len), " × %d 圈" % n if t.closed else "，点到点", t.cps.size(), RaceHud.tm(t.ideal * n * 1.12, 0)]
	t_desc.text = t.desc
	var b: Dictionary = Settings.bests.get("%s/%s/%d" % [t.id, kind, n], {})
	var lb: Dictionary = Settings.bests.get("%s/%s" % [t.id, kind], {})
	t_best.text = "开%s的最好成绩：%s%s" % [RaceCars.LIST[kind].name, RaceHud.tm(b.t) if b.has("t") else "还没有", "   最快圈 %s" % RaceHud.tm(lb.lap) if lb.has("lap") else ""]
	_ghosts()
	for s: Array in steps:
		s[2].text = s[3].call()
	var q: Dictionary = RaceCars.LIST[kind]
	car_name.text = q.name
	car_type.text = "%s   平路极速 %d km/h" % [q.type, roundi(float(q.top) * 3.6)]
	car_desc.text = q.desc
	bars.queue_redraw()
	for i in paints.get_child_count():
		paints.get_child(i).add_theme_stylebox_override("normal", UiKit.box((RaceCars.PAINTS[i] as Color).lightened(0.08), 5, Vector2(4, 4), Color.WHITE if i == color else Color(1, 1, 1, 0.12)))
	_people()
	_show_car()

func _people() -> void:
	for c in people.get_children():
		people.remove_child(c)
		c.queue_free()
	var me_ready := false
	if Net.mode != Net.Mode.SOLO:
		people.add_child(UiKit.label("车手 %d / %d" % [hud.w.players.size(), Race.MAX], 18, UiKit.TEXT, true))
		for pid: int in hud.w.players:
			var p: Player = hud.w.players[pid]
			var k: Array = race.picks.get(pid, ["swift", 0, false])
			var h := UiKit.hbox(6)
			var dot := ColorRect.new()
			dot.color = (RaceCars.PAINTS[k[1]] as Color).lightened(0.2)
			dot.custom_minimum_size = Vector2(6, 18)
			h.add_child(dot)
			var l := UiKit.label("%s  %s" % [p.nick, RaceCars.LIST[k[0]].name], 15)
			l.size_flags_horizontal = SIZE_EXPAND_FILL
			l.clip_text = true
			h.add_child(l)
			var ok: bool = pid == 1 or k[2]
			h.add_child(UiKit.label("房主" if pid == 1 else ("准备好了" if ok else "还没准备"), 14, UiKit.TEAL if ok else UiKit.DIM))
			people.add_child(h)
			if pid == hud.w.my_pid:
				me_ready = k[2]
		var bots := mini(int(race.rules.ai), Race.MAX - hud.w.players.size())
		if bots > 0:
			people.add_child(UiKit.label("再加 %d 辆电脑车" % bots, 14, UiKit.DIM))
	if _host():
		var ws := race.waiting()
		go.text = "开始比赛" if race.mode == "race" else ("开始计时" if race.mode == "trial" else "出发")
		wait_l.text = ("还没准备：%s。也可以直接开始。" % "、".join(ws) if not ws.is_empty() else "") if Net.mode != Net.Mode.SOLO else ""
		if Net.mode == Net.Mode.HOST:
			wait_l.text += ("\n" if wait_l.text != "" else "") + address()
	else:
		go.text = "取消准备" if me_ready else "准备好了"
		wait_l.text = "规则由房主定，等房主开始" if me_ready else "选好车以后点准备"

func _draw_thumb() -> void:
	var s := thumb.size
	thumb.draw_rect(Rect2(Vector2.ZERO, s), Color(0.10, 0.115, 0.125))
	var b := race.track.box.grow(45.0)
	var xf := RaceHud.fit(b, Rect2(Vector2.ZERO, s))
	MapDraw.base(thumb, xf)
	thumb.draw_rect(Rect2(Vector2.ZERO, s), Color(0.04, 0.05, 0.06, 0.35))
	RaceHud.draw_track(thumb, race.track, xf, false)

func _draw_bars() -> void:
	var v := RaceCars.rating(kind)
	var wd := (bars.size.x - 26.0) * 0.5
	for i in 4:
		var x := (wd + 26.0) * (i % 2)
		var y := 6.0 + 30.0 * (i / 2)
		bars.draw_string(UiKit.reg(), Vector2(x, y + 13), ["极速", "加速", "操控", "抓地"][i], HORIZONTAL_ALIGNMENT_LEFT, 40, 14, UiKit.DIM)
		bars.draw_style_box(UiKit.box(Color(1, 1, 1, 0.10), 3), Rect2(x + 40, y + 3, wd - 40, 9))
		bars.draw_style_box(UiKit.box(UiKit.AMBER, 3), Rect2(x + 40, y + 3, (wd - 40) * clampf(v[i], 0.05, 1.0), 9))

# ---------- 展台 ----------
func _stage(on: bool) -> void:
	if DisplayServer.get_name() == "headless":
		return
	if not on:
		for n: Node in [show_r, cam, dais, lamp]:
			if n:
				n.queue_free()
		show_r = null
		shown_key = ""
		hud.w.cam.make_current()
		return
	cam = Camera3D.new()
	cam.fov = 38
	cam.far = 1100
	hud.w.add_child(cam)
	cam.look_at_from_position(STAGE + Vector3(4.4, 1.95, -10.4), STAGE + Vector3(4.4, -0.05, 0.0))
	cam.make_current()
	dais = MeshInstance3D.new()
	var cy := CylinderMesh.new()
	cy.top_radius = 2.75
	cy.bottom_radius = 2.85
	cy.height = 0.10
	cy.radial_segments = 48
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.24, 0.25, 0.27)
	m.roughness = 0.55
	cy.material = m
	dais.mesh = cy
	dais.position = STAGE + Vector3(4.4, 0.05, -0.4)
	hud.w.add_child(dais)
	lamp = OmniLight3D.new()
	lamp.position = STAGE + Vector3(2.6, 3.4, -4.6)
	lamp.omni_range = 9.0
	lamp.shadow_enabled = true
	lamp.light_energy = 1.6
	lamp.light_color = Color(1.0, 0.95, 0.88)
	hud.w.add_child(lamp)
	show_r = Racer.new()
	show_r.show_only = true
	hud.w.add_child(show_r)
	show_r.setup(900, "", Vector3.ZERO, 0.0, color, "plate0")

func _show_car() -> void:
	if show_r == null or shown_key == kind + str(color):
		return
	shown_key = kind + str(color)
	show_r.fit(kind, color)
	show_r.visible = true
	show_r.view.seat(Avatar.OUTFITS[Settings.outfit], 1)
	_process(0.0)

func _process(dt: float) -> void:
	if show_r == null or show_r.view == null or not visible:
		return
	spin += dt * 0.35
	show_r.view.global_transform = Transform3D(Basis(Vector3.UP, spin), STAGE + Vector3(4.4, 0.10, -0.4))
	show_r.view.show_state(dt)
