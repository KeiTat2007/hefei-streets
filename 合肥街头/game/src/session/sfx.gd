extends Node
## 音效入口。所有声音由 tools/make_audio.py 合成。

var bank := {}
var pool: Array[AudioStreamPlayer3D] = []
var ui: AudioStreamPlayer
var muted := false

func _ready() -> void:
	muted = DisplayServer.get_name() == "headless" or AudioServer.get_driver_name() == "Dummy"      # 自动化测试一律静音
	process_mode = Node.PROCESS_MODE_ALWAYS
	if muted:
		return
	var names := ["engine", "tire_roll", "skid", "horn", "door", "crash", "bump", "bounce", "net", "rim", "vend", "lift", "parcel", "washer", "amb_room", "ui_click", "ui_ok", "ui_no", "pickup", "reward", "chat", "amb_city", "amb_insects", "amb_canteen", "radio", "whoosh", "body_fall", "bell", "ebike", "knock_metal0", "knock_metal1", "knock_metal2", "knock_plastic0", "knock_plastic1", "knock_plastic2", "punch0", "punch1", "punch2"]
	for k: String in ["hard", "brick", "tile", "rubber", "wood", "grass", "water"]:
		for i in 4:
			names.append("step_%s%d" % [k, i])
	for n: String in names:
		var s: AudioStreamWAV = load("res://assets/audio/%s.wav" % n)
		if n in ["engine", "tire_roll", "skid", "amb_city", "amb_insects", "amb_canteen", "amb_room", "radio", "horn"]:
			s.loop_mode = AudioStreamWAV.LOOP_FORWARD
			s.loop_end = s.data.size() / 2
		bank[n] = s
	ui = AudioStreamPlayer.new()
	ui.max_polyphony = 4
	add_child(ui)
	for i in 14:
		var p := AudioStreamPlayer3D.new()
		p.unit_size = 6.0
		p.max_distance = 70.0
		add_child(p)
		pool.append(p)
	apply_volume()

func apply_volume() -> void:
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(0.0001, Settings.volume)))
	AudioServer.set_bus_mute(0, Settings.volume <= 0.001)

func click(n := "ui_click", db := -6.0) -> void:
	if muted:
		return
	ui.stream = bank[n]
	ui.volume_db = db
	ui.play()

func at(n: String, pos: Vector3, db := 0.0, pitch := 1.0) -> void:
	if muted:
		return
	for p in pool:
		if not p.playing:
			p.stream = bank[n]
			p.volume_db = db
			p.pitch_scale = pitch
			p.global_position = pos
			p.play()
			return

func loop3d(n: String, parent: Node3D, db := 0.0, size := 6.0) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	if not muted:
		p.stream = bank[n]
	p.volume_db = db
	p.unit_size = size
	p.max_distance = 80.0
	parent.add_child(p)
	return p
