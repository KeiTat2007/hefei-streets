class_name RadioHud
extends Control
## 换台、换歌的提示条和选台轮盘，顺便管音乐的按键。主菜单和比赛界面各放一个。
## 键盘：按一下 N 换台，按住 N 出轮盘、动鼠标选、松开确定；逗号上一首，句号下一首；B 开关。
## 手柄：右摇杆上下换台、左右换歌，按下右摇杆开关。

const HOLD := 0.22
var at := Vector2(22, 108)                 ## 提示条放哪儿
var show_t := 0.0
var shown := 0.0
var down_t := -1.0                         ## N 按住多久了，-1 没按
var wheel := false
var aim := Vector2.ZERO
var sel := 0
var armed := true                          ## 右摇杆回中以后才认下一次
var eq := 0.0
var B := UiKit.bold()
var R := UiKit.reg()

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	Radio.tuned.connect(func() -> void: show_t = 4.0)

## 是音乐的按键就处理掉
func handle(e: InputEvent) -> bool:
	if e is InputEventMouseMotion and wheel:
		aim = (aim + e.screen_relative).limit_length(130.0)
		return true
	if e is InputEventJoypadMotion and e.axis in [JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y]:
		var v: float = e.axis_value
		var o := Input.get_joy_axis(e.device, JOY_AXIS_RIGHT_Y if e.axis == JOY_AXIS_RIGHT_X else JOY_AXIS_RIGHT_X)
		if absf(v) < 0.35 and absf(o) < 0.35:
			armed = true
		elif armed and absf(v) > 0.75 and absf(v) > absf(o):
			armed = false
			if e.axis == JOY_AXIS_RIGHT_Y:
				Radio.step(1 if v > 0.0 else -1)
			else:
				Radio.skip(1 if v > 0.0 else -1)
		return true
	if e is InputEventJoypadButton and e.button_index == JOY_BUTTON_RIGHT_STICK:
		if e.pressed:
			Radio.toggle()
		return true
	if not e is InputEventKey or e.echo and not e.is_action("radio"):
		return false
	if e.is_action("radio"):
		if e.pressed and down_t < 0.0:
			down_t = 0.0
		elif not e.pressed and down_t >= 0.0:
			_let_go()
		return true
	if not e.pressed:
		return false
	if e.is_action("mus_prev"):
		Radio.skip(-1)
	elif e.is_action("mus_next"):
		Radio.skip(1)
	elif e.is_action("mus_off"):
		Radio.toggle()
	else:
		return false
	return true

func _let_go() -> void:
	if wheel:
		wheel = false
		if aim.length() > 30.0:
			Radio.tune(sel if sel < Radio.stations.size() else Radio.OFF)
	else:
		Radio.step(1)
	down_t = -1.0

func cancel() -> void:
	wheel = false
	down_t = -1.0

func _process(dt: float) -> void:
	if down_t >= 0.0:
		down_t += dt
		if not wheel and down_t > HOLD:
			wheel = true
			aim = Vector2.ZERO
			sel = Radio.cur if Radio.cur >= 0 else Radio.stations.size()
		if not Input.is_action_pressed("radio") and down_t > 0.05:          # 切出窗口时收不到松开
			_let_go()
	if wheel and aim.length() > 30.0:
		var n := Radio.stations.size() + 1
		sel = posmod(roundi((atan2(aim.x, -aim.y)) / TAU * n), n)
	show_t = maxf(0.0, show_t - dt)
	shown = move_toward(shown, 1.0 if show_t > 0.0 else 0.0, dt * 5.0)
	eq += dt
	if shown > 0.0 or wheel:
		queue_redraw()
		_was = true
	elif _was:
		_was = false
		queue_redraw()
var _was := false

static func col(s: int) -> Color:
	return Color(String(Radio.stations[s].color)) if s >= 0 and s < Radio.stations.size() else Color(0.6, 0.6, 0.6)

static func fit(f: Font, t: String, size: int, w: float) -> String:
	if f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x <= w:
		return t
	var lo := 0
	var hi := t.length()
	while lo < hi:
		var m := (lo + hi + 1) / 2
		if f.get_string_size(t.left(m) + "…", HORIZONTAL_ALIGNMENT_LEFT, -1, size).x <= w:
			lo = m
		else:
			hi = m - 1
	return t.left(lo) + "…"

func _draw() -> void:
	if shown > 0.0:
		_card()
	if wheel:
		_wheel()

func _card() -> void:
	var a := smoothstep(0.0, 1.0, shown)
	var p := at + Vector2(-26.0 * (1.0 - a), 0)
	var off := Radio.cur == Radio.OFF
	var c := col(Radio.cur)
	var h := 44.0 if off else (84.0 if Radio.author != "" else 64.0)
	draw_style_box(UiKit.box(Color(0.05, 0.062, 0.07, 0.80 * a), 8), Rect2(p, Vector2(300, h)))
	draw_style_box(UiKit.box(Color(c, a), 3), Rect2(p + Vector2(0, 8), Vector2(5, h - 16)))
	if off:
		draw_string(B, p + Vector2(20, 29), "音乐已关闭", HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(UiKit.TEXT, a))
		return
	draw_string(B, p + Vector2(20, 26), Radio.st().name, HORIZONTAL_ALIGNMENT_LEFT, 210, 16, Color(c.lightened(0.25), a))
	for i in 4:                                                   # 跳动的小柱子
		var q := 4.0 + 10.0 * absf(sin(eq * (3.1 + i * 1.3) + i))
		draw_rect(Rect2(p + Vector2(256 + i * 7, 26 - q), Vector2(4, q)), Color(c, a))
	draw_string(B, p + Vector2(20, 50), fit(B, Radio.title, 18, 268), HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(UiKit.TEXT, a))
	if Radio.author != "":
		draw_string(R, p + Vector2(20, 72), fit(R, Radio.author, 14, 268), HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(UiKit.TEXT, 0.62 * a))

func _wheel() -> void:
	var o := size * 0.5
	var n := Radio.stations.size() + 1
	draw_circle(o, 236, Color(0.03, 0.04, 0.045, 0.62))
	for i in n:
		var m := TAU * i / n - PI * 0.5
		var hw := PI / n - 0.022
		var on := i == sel
		var pts := PackedVector2Array()
		for k in 13:
			pts.append(o + Vector2.from_angle(m - hw + hw * 2.0 * k / 12.0) * (226.0 if on else 218.0))
		for k in 13:
			pts.append(o + Vector2.from_angle(m + hw - hw * 2.0 * k / 12.0) * 104.0)
		var c := col(i)
		draw_colored_polygon(pts, Color(c.darkened(0.25), 0.88) if on else Color(0.09, 0.11, 0.125, 0.88))
		var q := o + Vector2.from_angle(m) * 163.0
		var nm: String = Radio.stations[i].name if i < Radio.stations.size() else "关闭"
		var tg: String = Radio.stations[i].tag if i < Radio.stations.size() else ""
		if i == Radio.mine():
			tg = "%d 首" % Radio.stations[i].tracks.size() if not Radio.stations[i].tracks.is_empty() else "还没有歌"
		draw_string(B, q + Vector2(-70, 2 if tg != "" else 7), nm, HORIZONTAL_ALIGNMENT_CENTER, 140, 18, Color.WHITE if on else UiKit.TEXT)
		if tg != "":
			draw_string(R, q + Vector2(-60, 22), fit(R, tg, 12, 118), HORIZONTAL_ALIGNMENT_CENTER, 120, 12, Color(1, 1, 1, 0.75))
	draw_circle(o, 98, Color(0.05, 0.062, 0.07, 0.94))
	draw_string(R, o + Vector2(-80, -8), "动鼠标选台", HORIZONTAL_ALIGNMENT_CENTER, 160, 15, UiKit.DIM)
	draw_string(R, o + Vector2(-80, 16), "松开 %s 确定" % Settings.key_name("radio"), HORIZONTAL_ALIGNMENT_CENTER, 160, 15, UiKit.DIM)
	if aim.length() > 6.0:
		draw_circle(o + aim.normalized() * 84.0, 5.0, UiKit.AMBER)
