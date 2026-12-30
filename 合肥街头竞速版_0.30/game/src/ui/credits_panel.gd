class_name CreditsPanel
extends PanelContainer
## 鸣谢：曲目从电台清单里现取，别的写在这儿。许可全文在游戏文件夹的“许可与鸣谢”里。

signal closed
const REST := [
	["Godot Engine 4.7.2", "Godot 贡献者", "MIT", "godotengine.org"],
	["思源黑体 CN", "Adobe", "SIL OFL 1.1", "github.com/adobe-fonts/source-han-sans"],
	["人物模型和动作 Microsoft Rocketbox", "Microsoft；转换 ch-bas", "MIT", "github.com/microsoft/Microsoft-Rocketbox"],
	["部分人物动作 Universal Animation Library", "Quaternius", "CC0 1.0", "quaternius.com"],
	["地面、墙面、树皮等材质", "ambientCG（Lennart Demes）", "CC0 1.0", "ambientcg.com"],
	["空调外机、纸箱等道具，傍晚天空", "Poly Haven 各位作者", "CC0 1.0", "polyhaven.com"],
	["道路中心线、建筑轮廓", "© OpenStreetMap 贡献者", "ODbL 1.0", "openstreetmap.org/copyright"],
	["地形高程 SRTM GL1", "NASA / USGS", "公有领域", "opentopodata.org"],
]

func _ready() -> void:
	add_theme_stylebox_override("panel", UiKit.box(Color(0.07, 0.085, 0.095, 0.97), 8, Vector2(28, 22)))
	custom_minimum_size = Vector2(800, 0)
	var v := UiKit.vbox(12)
	add_child(v)
	v.add_child(UiKit.label("鸣谢", 26, UiKit.TEXT, true))
	var sc := ScrollContainer.new()
	sc.custom_minimum_size = Vector2(0, 470)
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	sc.follow_focus = true
	sc.focus_mode = Control.FOCUS_ALL
	v.add_child(sc)
	var g := UiKit.vbox(4)
	g.size_flags_horizontal = SIZE_EXPAND_FILL
	sc.add_child(g)
	g.add_child(UiKit.label("电台里的音乐", 19, UiKit.AMBER, true))
	g.add_child(UiKit.label("全部来自 opengameart.org，作者以 CC0 1.0 放弃了版权。统一过响度，剪掉了头尾的空白。", 14, UiKit.DIM))
	for s in Radio.stations:
		if s.mine:
			continue
		g.add_child(UiKit.label(s.name, 16, RadioHud.col(Radio.stations.find(s)).lightened(0.2), true))
		for t: Dictionary in s.tracks:
			_row(g, t.title, t.author, t.license, String(t.page).trim_prefix("https://opengameart.org"))
	g.add_child(UiKit.label("其他", 19, UiKit.AMBER, true))
	for q: Array in REST:
		_row(g, q[0], q[1], q[2], q[3])
	g.add_child(UiKit.label("其余的代码、车辆、赛道、建筑、音效由程序生成。非官方作品，和中国科学技术大学没有关系。", 14, UiKit.DIM))
	var h := UiKit.hbox()
	h.alignment = BoxContainer.ALIGNMENT_END
	var b := UiKit.button("返回", func() -> void: closed.emit(), 120)
	h.add_child(b)
	v.add_child(h)
	b.grab_focus.call_deferred()

func _row(p: Control, a: String, b: String, c: String, d: String) -> void:
	var h := UiKit.hbox(10)
	for q: Array in [[a, 262, UiKit.TEXT], [b, 176, UiKit.TEXT], [c, 78, UiKit.DIM], [d, 196, UiKit.DIM]]:
		var l := UiKit.label(q[0], 14, q[2])
		l.custom_minimum_size.x = q[1]
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		h.add_child(l)
	p.add_child(h)
