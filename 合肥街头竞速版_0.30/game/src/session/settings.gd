extends Node
## 本机设置、启动参数、玩家标识、按键。每台电脑各存一份。

const PATH := "settings.cfg"

var args := {}
var player_name := ""
var token := ""             ## 本机随机凭据，房主用它认回钱包，不在界面上显示
var last_ip := ""
var mouse_sens := 1.0
var invert_y := false
var volume := 0.8
var radio := true
var quality := 1            ## 0 流畅 1 平衡 2 精细
var fullscreen := false
var fps_cap := 60
var outfit := 0
var race := {}               ## 上次的比赛规则
var ride := ["swift", 0]     ## 上次选的车和颜色
var race_ui := {"guide": 2, "rumble": true, "unit": 0, "shake": 1.0}      ## 引导线 0 关 1 只画线 2 线加箭头；手柄震动
var music := {"vol": 0.85, "station": 0, "last": 0, "shuffle": false, "one": false, "menu": true}      ## 电台：音量、停在哪个台（-1 关）、随机、单曲循环、菜单里放不放
var bests := {}              ## 本机最好成绩
var pvp := true              ## 做房主时：玩家之间会不会受伤

const ACTIONS := {
	"fwd": [KEY_W, "前进 / 油门"], "back": [KEY_S, "后退 / 刹车倒车"], "left": [KEY_A, "向左"], "right": [KEY_D, "向右"],
	"sprint": [KEY_SHIFT, "冲刺"], "crouch": [KEY_CTRL, "蹲下"], "jump": [KEY_SPACE, "跳跃 / 手刹"],
	"punch": [KEY_R, "出拳（鼠标左键也行）"], "shove": [KEY_Q, "推一把"],
	"interact": [KEY_E, "交互"], "vehicle": [KEY_F, "上车 / 骑车 / 下车"], "drop": [KEY_G, "把快递放回"], "horn": [KEY_H, "鸣笛 / 车铃"], "lights": [KEY_L, "车灯"],
	"camera": [KEY_C, "切换视角"], "seats": [KEY_V, "座位菜单"], "map": [KEY_M, "地图"], "chat": [KEY_T, "聊天"],
	"dance": [KEY_B, "跳舞"], "photo": [KEY_P, "隐藏界面拍照"], "radio": [KEY_N, "车载电台开关"], "diag": [KEY_F3, "诊断信息"],
	"unstuck": [KEY_F5, "卡住时回安全点"],
	"mus_prev": [KEY_COMMA, "上一首"], "mus_next": [KEY_PERIOD, "下一首"], "mus_off": [KEY_B, "音乐开关"],
	"reset": [KEY_R, "回到上一个检查点"], "look": [KEY_Q, "看后面（按住）"], "guide": [KEY_G, "推荐路线 关 / 画线 / 加箭头"], "ghost": [KEY_J, "影子车 开 / 关"],
}
## 竞速版用到的按键和叫法；别的键是自由探索留下的，不列出来
const RACE_KEYS := {"fwd": "油门", "back": "刹车 / 倒车", "left": "向左", "right": "向右", "jump": "手刹（漂移）", "sprint": "氮气", "reset": "回到上一个检查点", "look": "看后面（按住）",
	"camera": "切换视角", "guide": "推荐路线显示", "ghost": "影子车 开 / 关", "map": "大地图", "horn": "鸣笛", "lights": "车灯", "radio": "换台（按住选台）", "mus_prev": "上一首", "mus_next": "下一首", "mus_off": "音乐开 / 关", "chat": "聊天", "photo": "隐藏界面", "diag": "诊断信息"}
var keys := {}

func _enter_tree() -> void:
	for a: String in OS.get_cmdline_user_args() + OS.get_cmdline_args():
		if a.begins_with("--") and a.contains("="):
			args[a.get_slice("=", 0).substr(2)] = a.substr(a.find("=") + 1)
		elif a.begins_with("--"):
			args[a.substr(2)] = "1"
	for k: String in ACTIONS:
		keys[k] = ACTIONS[k][0]
	load_cfg()
	apply_keys()

func dir() -> String:
	## --profile 让同一台电脑上的多个测试进程互不影响，也不碰正式存档
	var d := "user://"
	if args.has("profile"):
		d = "user://test_profiles/%s/" % String(args.profile).validate_filename()
	DirAccess.make_dir_recursive_absolute(d)
	return d

const OLD_DIR := "HeFeiStreetsRace"
var old_music := ""          ## 旧版“我的音乐”在哪，还没抄完时才有值

## 第一次开新版：把旧竞速版的设置和车型抄过来，旧文件只读不改。赛道和地形都变了，成绩不带
func _bring_old() -> void:
	if FileAccess.file_exists(dir() + PATH) or FileAccess.file_exists(dir() + PATH + ".tmp") or args.has("profile") and not args.has("old"):
		return
	var from: String = args.get("old", OS.get_user_data_dir().get_base_dir().path_join(OLD_DIR))
	var c := ConfigFile.new()
	if c.load(from.path_join(PATH)) != OK:
		return
	c.set_value("race", "bests", {})
	c.set_value("audio", "old_music", from.path_join("我的音乐") if DirAccess.dir_exists_absolute(from.path_join("我的音乐")) else "")
	_write(dir() + PATH, c.encode_to_text())

func load_cfg() -> void:
	_bring_old()
	var c := ConfigFile.new()
	if c.load(dir() + PATH) != OK:                                 # 上次正好在换文件时断了电：用写好的那份
		c.load(dir() + PATH + ".tmp")
	player_name = c.get_value("me", "name", "玩家%03d" % (randi() % 1000))
	token = c.get_value("me", "token", "")
	outfit = c.get_value("me", "outfit", randi() % Avatar.OUTFITS.size())
	last_ip = c.get_value("net", "ip", "")
	mouse_sens = c.get_value("input", "sens", 1.0)
	invert_y = c.get_value("input", "invert_y", false)
	volume = c.get_value("audio", "volume", 0.8)
	radio = c.get_value("audio", "radio", true)
	quality = c.get_value("video", "quality", 1)
	fullscreen = c.get_value("video", "fullscreen", false)
	fps_cap = c.get_value("video", "fps_cap", 60)
	pvp = c.get_value("host", "pvp", true)
	music.merge(c.get_value("audio", "music", {}), true)
	old_music = c.get_value("audio", "old_music", "")
	race = c.get_value("race", "rules", {})
	ride = c.get_value("race", "ride", ["swift", 0])
	race_ui.merge(c.get_value("race", "ui", {}), true)
	bests = c.get_value("race", "bests", {})
	for k: String in keys:
		keys[k] = c.get_value("keys", k, keys[k])
	if not c.has_section_key("keys", "ghost"):                     # 新加的键：J 要是已经被改去干别的，就换一个没人用的
		for q: int in [KEY_J, KEY_K, KEY_U, KEY_I, KEY_O, KEY_Y, KEY_F4]:
			if not RACE_KEYS.keys().any(func(k: String) -> bool: return k != "ghost" and keys[k] == q):
				keys.ghost = q
				break
	if args.has("name"):
		player_name = args.name
	if token.length() != 32:
		token = Crypto.new().generate_random_bytes(16).hex_encode()
		save_cfg()

var _task := -1

## 比赛里用：内容在这一帧准备好，写盘放到后台，不卡画面
func save_soon() -> void:
	_wait()
	var c := _cfg()
	c.set_value("race", "bests", bests.duplicate(true))
	c.set_value("race", "rules", race.duplicate(true))
	_task = WorkerThreadPool.add_task(func() -> void: _write(dir() + PATH, c.encode_to_text()))

func _wait() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1

## 先写到旁边的临时文件，写完整了再换上去
static func _write(p: String, s: String) -> void:
	var f := FileAccess.open(p + ".tmp", FileAccess.WRITE)
	if f == null:
		return
	f.store_string(s)
	f.close()
	if f.get_error() == OK:
		DirAccess.rename_absolute(p + ".tmp", p)

func _exit_tree() -> void:
	_wait()

func save_cfg() -> void:
	_wait()
	_write(dir() + PATH, _cfg().encode_to_text())

func _cfg() -> ConfigFile:
	var c := ConfigFile.new()
	c.set_value("me", "name", player_name)
	c.set_value("me", "token", token)
	c.set_value("me", "outfit", outfit)
	c.set_value("net", "ip", last_ip)
	c.set_value("input", "sens", mouse_sens)
	c.set_value("input", "invert_y", invert_y)
	c.set_value("audio", "volume", volume)
	c.set_value("audio", "radio", radio)
	c.set_value("audio", "music", music)
	c.set_value("audio", "old_music", old_music)
	c.set_value("video", "quality", quality)
	c.set_value("video", "fullscreen", fullscreen)
	c.set_value("video", "fps_cap", fps_cap)
	c.set_value("host", "pvp", pvp)
	c.set_value("race", "rules", race)
	c.set_value("race", "ride", ride)
	c.set_value("race", "ui", race_ui)
	c.set_value("race", "bests", bests)
	for k: String in keys:
		c.set_value("keys", k, keys[k])
	return c

func reset_keys() -> void:
	for k: String in ACTIONS:
		keys[k] = ACTIONS[k][0]
	apply_keys()

func apply_keys() -> void:
	for k: String in keys:
		if not InputMap.has_action(k):
			InputMap.add_action(k)
		InputMap.action_erase_events(k)
		var e := InputEventKey.new()
		e.physical_keycode = keys[k]
		InputMap.action_add_event(k, e)

func key_name(action: String) -> String:
	return {KEY_COMMA: "逗号", KEY_PERIOD: "句号", KEY_ESCAPE: "Esc"}.get(keys[action], OS.get_keycode_string(keys[action]))

func apply_video(vp: Viewport) -> void:
	if DisplayServer.get_name() == "headless":
		return
	var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
	if full != fullscreen and not args.has("bench"):
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if fullscreen else DisplayServer.WINDOW_MODE_WINDOWED)
	if not args.has("bench"):
		Engine.max_fps = fps_cap
	# 3D 始终按约 1280x800 的像素量渲染，全屏时不会跑到 3072x1920
	var px := Vector2(DisplayServer.window_get_size())
	var target: float = [1024.0 * 640.0, 1280.0 * 800.0, 1600.0 * 1000.0][quality]
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = clampf(sqrt(target / maxf(1.0, px.x * px.y)), 0.25, 1.0)
	vp.msaa_3d = Viewport.MSAA_DISABLED if quality == 0 else Viewport.MSAA_2X
