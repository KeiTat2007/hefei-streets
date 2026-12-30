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
var pvp := true              ## 做房主时：玩家之间会不会受伤

const ACTIONS := {
	"fwd": [KEY_W, "前进 / 油门"], "back": [KEY_S, "后退 / 刹车倒车"], "left": [KEY_A, "向左"], "right": [KEY_D, "向右"],
	"sprint": [KEY_SHIFT, "冲刺"], "crouch": [KEY_CTRL, "蹲下"], "jump": [KEY_SPACE, "跳跃 / 手刹"],
	"punch": [KEY_R, "出拳（鼠标左键也行）"], "shove": [KEY_Q, "推一把"],
	"interact": [KEY_E, "交互"], "vehicle": [KEY_F, "上车 / 骑车 / 下车"], "drop": [KEY_G, "把快递放回"], "horn": [KEY_H, "鸣笛 / 车铃"], "lights": [KEY_L, "车灯"],
	"camera": [KEY_C, "切换视角"], "seats": [KEY_V, "座位菜单"], "map": [KEY_M, "地图"], "chat": [KEY_T, "聊天"],
	"dance": [KEY_B, "跳舞"], "photo": [KEY_P, "隐藏界面拍照"], "radio": [KEY_N, "车载电台开关"], "diag": [KEY_F3, "诊断信息"],
	"unstuck": [KEY_F5, "卡住时回安全点"],
}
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

func load_cfg() -> void:
	var c := ConfigFile.new()
	c.load(dir() + PATH)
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
	for k: String in keys:
		keys[k] = c.get_value("keys", k, keys[k])
	if args.has("name"):
		player_name = args.name
	if token.length() != 32:
		token = Crypto.new().generate_random_bytes(16).hex_encode()
		save_cfg()

func save_cfg() -> void:
	var c := ConfigFile.new()
	c.set_value("me", "name", player_name)
	c.set_value("me", "token", token)
	c.set_value("me", "outfit", outfit)
	c.set_value("net", "ip", last_ip)
	c.set_value("input", "sens", mouse_sens)
	c.set_value("input", "invert_y", invert_y)
	c.set_value("audio", "volume", volume)
	c.set_value("audio", "radio", radio)
	c.set_value("video", "quality", quality)
	c.set_value("video", "fullscreen", fullscreen)
	c.set_value("video", "fps_cap", fps_cap)
	c.set_value("host", "pvp", pvp)
	for k: String in keys:
		c.set_value("keys", k, keys[k])
	c.save(dir() + PATH)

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
	return OS.get_keycode_string(keys[action]).replace("Escape", "Esc")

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
