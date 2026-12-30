class_name UiKit
## 界面的颜色、字体和常用控件。配色取傍晚街灯和路牌：墨色底、路灯橙、站牌青。

const INK := Color(0.055, 0.068, 0.078)
const PANEL := Color(0.07, 0.085, 0.095, 0.86)
const LINE := Color(1, 1, 1, 0.10)
const TEXT := Color(0.95, 0.94, 0.90)
const DIM := Color(0.95, 0.94, 0.90, 0.62)
const AMBER := Color(1.0, 0.70, 0.27)
const TEAL := Color(0.38, 0.78, 0.80)
const RED := Color(0.96, 0.42, 0.34)
static var _theme: Theme
static var _reg: Font
static var _bold: Font

static func reg() -> Font:
	if _reg == null:
		_reg = load("res://assets/font/SourceHanSansCN-Regular.otf")
	return _reg

static func bold() -> Font:
	if _bold == null:
		_bold = load("res://assets/font/SourceHanSansCN-Bold.otf")
	return _bold

static func box(c: Color, r := 6, pad := Vector2(14, 10), border := Color.TRANSPARENT, left := 0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = c
	s.set_corner_radius_all(r)
	s.content_margin_left = pad.x
	s.content_margin_right = pad.x
	s.content_margin_top = pad.y
	s.content_margin_bottom = pad.y
	if border.a > 0.0:
		s.border_color = border
		if left > 0:
			s.border_width_left = left
		else:
			s.set_border_width_all(1)
	return s

static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font = reg()
	t.default_font_size = 17
	t.set_color("font_color", "Label", TEXT)
	for c in ["Button", "OptionButton", "CheckButton"]:
		t.set_color("font_color", c, TEXT)
		t.set_color("font_hover_color", c, Color.WHITE)
		t.set_color("font_focus_color", c, Color.WHITE)
		t.set_color("font_pressed_color", c, AMBER)
		t.set_color("font_disabled_color", c, Color(1, 1, 1, 0.3))
	for c in ["Button", "OptionButton"]:
		t.set_stylebox("normal", c, box(Color(1, 1, 1, 0.07), 5, Vector2(16, 9)))
		t.set_stylebox("hover", c, box(Color(1, 1, 1, 0.14), 5, Vector2(16, 9)))
		t.set_stylebox("pressed", c, box(Color(1.0, 0.7, 0.27, 0.22), 5, Vector2(16, 9)))
		t.set_stylebox("disabled", c, box(Color(1, 1, 1, 0.03), 5, Vector2(16, 9)))
		t.set_stylebox("focus", c, box(Color.TRANSPARENT, 5, Vector2(16, 9), AMBER))
	t.set_stylebox("focus", "CheckButton", box(Color.TRANSPARENT, 5, Vector2(4, 4), AMBER))
	t.set_stylebox("normal", "LineEdit", box(Color(0, 0, 0, 0.35), 5, Vector2(12, 8), LINE))
	t.set_stylebox("focus", "LineEdit", box(Color(0, 0, 0, 0.35), 5, Vector2(12, 8), AMBER))
	t.set_color("font_color", "LineEdit", TEXT)
	t.set_color("font_placeholder_color", "LineEdit", Color(1, 1, 1, 0.35))
	t.set_stylebox("panel", "PanelContainer", box(PANEL, 8, Vector2(20, 18)))
	t.set_stylebox("panel", "PopupMenu", box(Color(0.09, 0.105, 0.115), 5, Vector2(8, 8), LINE))
	t.set_stylebox("slider", "HSlider", box(Color(1, 1, 1, 0.14), 3, Vector2(0, 3)))
	t.set_stylebox("grabber_area", "HSlider", box(AMBER, 3, Vector2(0, 3)))
	t.set_stylebox("grabber_area_highlight", "HSlider", box(AMBER, 3, Vector2(0, 3)))
	t.set_constant("separation", "VBoxContainer", 10)
	t.set_constant("separation", "HBoxContainer", 10)
	_theme = t
	return t

static func label(s: String, size := 17, c := TEXT, b := false) -> Label:
	var l := Label.new()
	l.text = s
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", c)
	if b:
		l.add_theme_font_override("font", bold())
	return l

static func shadow(l: Label) -> Label:
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.55))
	l.add_theme_constant_override("shadow_offset_x", 0)
	l.add_theme_constant_override("shadow_offset_y", 1)
	l.add_theme_constant_override("shadow_outline_size", 5)
	return l

static func button(s: String, f: Callable, w := 0.0) -> Button:
	var b := Button.new()
	b.text = s
	b.custom_minimum_size.x = w
	b.pressed.connect(func() -> void:
		Sfx.click()
		f.call())
	return b

static func panel(pad := Vector2(20, 18)) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", box(PANEL, 8, pad))
	return p

static func vbox(sep := 10) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", sep)
	return v

static func hbox(sep := 10) -> HBoxContainer:
	var v := HBoxContainer.new()
	v.add_theme_constant_override("separation", sep)
	return v

static func key(ci: CanvasItem, at: Vector2, k: String, size := 15) -> float:
	## 画一个键帽，返回宽度
	var w := maxf(26.0, bold().get_string_size(k, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x + 14.0)
	ci.draw_style_box(box(Color(0.95, 0.94, 0.90), 4), Rect2(at, Vector2(w, 26)))
	ci.draw_string(bold(), at + Vector2(0, 19), k, HORIZONTAL_ALIGNMENT_CENTER, w, size, INK)
	return w
