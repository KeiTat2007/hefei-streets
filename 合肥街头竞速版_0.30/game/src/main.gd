class_name Main
extends Node
## 启动、主菜单、进出一局。地图只搭一次，每局只新建会动的部分。

const STAGE := Vector3(-37.5, 2.17, 62.0)      ## 主菜单取景处：体育中心大台阶前

var map := MapBuilder.new()
var map_root := Node3D.new()
var ui := CanvasLayer.new()
var menu: Menu
var world: World
var hud: Control                  ## 比赛用 RaceHud；原来的探索界面 Hud 只留给旧测试
var doll: Avatar
var doll_cam: Camera3D
var sky: SkyLight
var bench: Bench
var auto := false                 ## 自动化测试或测速，不抢鼠标
var amb: Array[AudioStreamPlayer] = []

func _ready() -> void:
	get_tree().auto_accept_quit = false
	var a := Settings.args
	auto = a.has("bot") or a.has("bench") or a.has("racetest")
	var show_ui := DisplayServer.get_name() != "headless"
	add_child(ui)
	var load_l: Label
	if show_ui:
		DisplayServer.window_set_title("合肥街头 竞速版")
		if not a.has("bench"):
			_fit_window()
		Settings.apply_video(get_viewport())
		get_viewport().size_changed.connect(func() -> void: Settings.apply_video(get_viewport()))
		load_l = UiKit.label("合肥街头 竞速版", 40, UiKit.TEXT, true)
		load_l.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		load_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		load_l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		ui.add_child(load_l)
		await get_tree().process_frame
		sky = SkyLight.new()
		add_child(sky)
	add_child(map_root)
	await map.build(map_root, func(s: String) -> void:
		if load_l:
			load_l.text = "合肥街头 竞速版\n正在%s…" % s)
	if load_l:
		load_l.queue_free()
		for n: String in (["amb_city", "amb_insects", "amb_canteen", "amb_room"] if not Sfx.muted else []):
			var p := AudioStreamPlayer.new()
			p.stream = Sfx.bank[n]
			p.bus = "Sfx"
			p.volume_db = -60.0
			add_child(p)
			p.play()
			amb.append(p)
	Net.entered.connect(_enter)
	Net.ended.connect(_leave)
	if a.has("port"):
		Net.port = int(a.port)
	if a.has("bench"):
		bench = Bench.new()
		bench.main = self
		add_child(bench)
	if a.has("racetest"):
		var t: Node = load("res://src/test/race_test.gd").new()
		t.main = self
		add_child(t)
	elif a.has("bot"):
		var b := Bot.new()
		b.main = self
		add_child(b)
	else:
		show_menu("")

## 窗口默认放得下当前屏幕
func _fit_window() -> void:
	if Settings.fullscreen:
		return
	var scr := DisplayServer.screen_get_usable_rect()
	var k := clampf(minf(scr.size.x * 0.86 / 1280.0, scr.size.y * 0.86 / 800.0), 0.6, 2.0)
	if k > 1.15 or k < 1.0:
		var s := Vector2i(Vector2(1280, 800) * k)
		DisplayServer.window_set_size(s)
		DisplayServer.window_set_position(scr.position + (scr.size - s) / 2)

func show_menu(msg: String) -> void:
	if DisplayServer.get_name() == "headless":
		return
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	if menu == null:
		menu = Menu.new()
		menu.main = self
		ui.add_child(menu)
		doll_cam = Camera3D.new()
		doll_cam.fov = 42
		doll_cam.far = 1100
		add_child(doll_cam)
		doll_cam.look_at_from_position(STAGE + Vector3(3.4, 1.35, -6.6), STAGE + Vector3(7.0, 2.35, 8.0))
		_dress()
	doll_cam.make_current()
	menu.say(msg)

func _hide_menu() -> void:
	if menu:
		menu.queue_free()
		doll_cam.queue_free()
		doll.queue_free()
		menu = null

func _dress() -> void:
	if doll:
		doll.queue_free()
	doll = Avatar.new()
	add_child(doll)
	doll.setup(Avatar.OUTFITS[Settings.outfit])
	doll.position = STAGE + Vector3(2.5, 0.0, -1.9)
	doll.rotation.y = 0.12

func cycle_outfit(d: int) -> void:
	Settings.outfit = posmod(Settings.outfit + d, Avatar.OUTFITS.size())
	Settings.save_cfg()
	_dress()

var _going := false

## 摆人和车要占住主线程大半秒：先把话写在屏幕上再开始，不然像死机
func _soon() -> void:
	if menu == null or DisplayServer.get_name() == "headless":
		return
	menu.say("正在布置街道和路人…")
	await get_tree().process_frame
	await get_tree().process_frame

func play(g: String) -> void:
	if _going:
		return
	_going = true
	await _soon()
	_going = false
	Net.game = g
	Net.solo()

func play_host() -> void:
	if _going:
		return
	_going = true
	await _soon()
	_going = false
	Net.game = "race"
	var e := Net.host(int(Settings.args.get("port", Net.GAME_PORT)))
	if e != "" and menu:
		menu.say(e)

func _enter() -> void:
	_hide_menu()
	world = World.new()
	add_child(world)
	hud = RaceHud.new() if Net.game != "" else Hud.new()
	hud.main = self
	hud.w = world
	ui.add_child(hud)
	world.start(map)
	if DisplayServer.get_name() != "headless":
		hud._capture()
	if Net.mode == Net.Mode.HOST and not auto and Net.game == "":
		var ip := Net.lan_addresses()
		hud._toast("房间已创建。朋友可输入 %s 加入" % (ip[0] if ip.size() > 0 else "你的局域网地址"), 1)
		if Net.status != "":
			hud._toast(Net.status, 0)

func _leave(msg: String) -> void:
	if world:
		world.stop()
		hud.queue_free()
		world.queue_free()
		world = null
		hud = null
	if not auto:
		show_menu(msg)

func quit() -> void:
	Net.leave()
	Settings.save_cfg()
	await get_tree().process_frame
	get_tree().quit()

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		quit()

func _process(dt: float) -> void:
	if doll and menu:
		doll.tick(dt, 1.0)
	if amb.is_empty():
		return
	var p := world.me.global_position if world and world.me else Vector3(0, 0, 0)
	var inside := MapData.in_canteen(p)
	var room := MapData.indoors(p) and not inside
	var campus := MapData.is_safe(p)
	var want: Array[float] = [-34.0 if inside or room else (-25.0 if campus else -15.0), -60.0 if inside or room or not campus else -26.0, -14.0 if inside else -60.0, -20.0 if room else -60.0]
	for i in 4:
		amb[i].volume_db = lerpf(amb[i].volume_db, want[i], minf(1.0, dt * 1.5))
