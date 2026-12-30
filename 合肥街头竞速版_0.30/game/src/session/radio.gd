extends Node
## 电台和音乐。四个自带电台、“我的音乐”、关闭。单独一条声音总线，音量和引擎声分开。
## 每个电台像真的在播：换走再换回来，曲子已经往前走了一段。联机时各听各的，不走网络。

signal changed                             ## 换台、换歌、开关、音量、读完文件夹
signal tuned                               ## 玩家动了手：该弹提示了

const OFF := -1
const FADE := 0.7                          ## 换台、换歌的过渡
const TAIL := 1.2                          ## 一首快完时，提前这么多秒接下一首
const TARGET := -16.0                      ## 自带曲子都做到 -16 LUFS；玩家自己的歌粗量一下往这儿靠
const EXT := ["mp3", "ogg", "wav"]
const MAX_FILES := 3000
const MAX_BYTES := 400 << 20

var stations: Array[Dictionary] = []       ## 最后一个是“我的音乐”
var cur := OFF
var last := 0                              ## 关掉以前听的台
var mem: Array[Dictionary] = []            ## 每个台放到哪儿了 {i, pos, at}
var order: Array[PackedInt32Array] = []    ## 每个台的播放顺序
var players: Array[AudioStreamPlayer] = []
var lv := [0.0, 0.0]                       ## 两个播放器现在的淡入淡出
var gain := [0.0, 0.0]
var act := 0
var title := ""
var author := ""
var playing_key := ""                      ## 台号/曲号，正在放的
var racing := false                        ## 在比赛里；菜单和赛前页听不听由设置定
var preview := false                       ## 菜单里关着，但玩家刚动手选了歌
var duck_db := 0.0
var duck_t := 0.0
var duck_now := 0.0
var live := false                          ## 没有界面的自动测试不放音乐
var bus := 0
var want := {}                             ## 正在读的那一首
var stamp := 0
var scan_task := -1
var scan_out: Array = []
var msg := ""                              ## “我的音乐”那里的说明
var log_on := false
var logs: Array[String] = []
var changes := 0

func _enter_tree() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	live = DisplayServer.get_name() != "headless" or Settings.args.has("radio")
	if AudioServer.get_bus_index("Sfx") < 0:                    # 音效一条，音乐一条，总线上加个限幅防止一起响时爆音
		for n: String in ["Sfx", "Music"]:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, n)
			AudioServer.set_bus_send(AudioServer.bus_count - 1, "Master")
		var l := AudioEffectHardLimiter.new()
		l.ceiling_db = -0.5
		AudioServer.add_bus_effect(0, l)
	bus = AudioServer.get_bus_index("Music")

func _ready() -> void:
	for d: Dictionary in JSON.parse_string(FileAccess.get_file_as_string("res://data/radio.json")):
		d.mine = false
		stations.append(d)
	stations.append({"id": "mine", "name": "我的音乐", "tag": "你自己放进去的歌", "color": "#ffb245", "tracks": [], "mine": true})
	for s in stations:
		mem.append({"i": 0 if s.mine else randi() % s.tracks.size(), "pos": 0.0, "at": 0.0})
		order.append(PackedInt32Array())
	for i in 2:
		var p := AudioStreamPlayer.new()
		p.bus = "Music"
		p.volume_db = -80.0
		add_child(p)
		players.append(p)
	for i in stations.size():
		_deal(i)
	var m: Dictionary = Settings.music
	last = clampi(int(m.last), 0, stations.size() - 1)
	apply_volume()
	if live:
		scan()
		if int(m.station) != OFF and int(m.station) != mine():
			cur = clampi(int(m.station), 0, stations.size() - 1)
			last = cur

func mine() -> int:
	return stations.size() - 1

func st() -> Dictionary:
	return stations[cur] if cur >= 0 else {}

func apply_volume() -> void:
	var v: float = Settings.music.vol
	AudioServer.set_bus_volume_db(bus, linear_to_db(maxf(0.0001, v * v)) + duck_now)      # 平方：滑块听起来更均匀
	AudioServer.set_bus_mute(bus, v <= 0.001)

func _save() -> void:
	Settings.music.station = cur
	Settings.music.last = last
	Settings.save_cfg()

# ================= 顺序 =================
func _deal(s: int) -> void:
	var n: int = stations[s].tracks.size()
	var a := range(n)
	if bool(Settings.music.shuffle):
		a.shuffle()
		var now := a.find(int(mem[s].i))                          # 正在放的排头一个，剩下的一轮里都会放到
		if now > 0:
			a[now] = a[0]
			a[0] = int(mem[s].i)
	order[s] = PackedInt32Array(a)

func set_shuffle(on: bool) -> void:
	Settings.music.shuffle = on
	for i in stations.size():
		_deal(i)
	_save()
	changed.emit()

func set_one(on: bool) -> void:
	Settings.music.one = on
	_save()
	changed.emit()

func _after(s: int, i: int, d: int) -> int:
	var o := order[s]
	if o.is_empty():
		return 0
	var k := o.find(i) + d
	if k >= o.size() and bool(Settings.music.shuffle):
		mem[s].i = i
		_deal(s)
		o = order[s]
		k = mini(1, o.size() - 1)
	return o[posmod(k, o.size())]

# ================= 玩家的操作 =================
## 直接选台。同一个台再选一次不会重来
func tune(s: int) -> void:
	preview = true
	if s == cur and s != OFF:
		tuned.emit()
		changed.emit()
		return
	_park()
	if s == OFF:
		if cur != OFF:
			last = cur
		cur = OFF
		want = {}
		title = ""
		author = ""
		playing_key = ""
	else:
		cur = s
		last = s
		_resume(FADE)
	_save()
	tuned.emit()
	changed.emit()

## 换台键：依次往后，“我的音乐”空着就跳过，最后一格是关闭
func step(d: int) -> void:
	var l: Array[int] = []
	for i in stations.size():
		if not stations[i].mine or not stations[i].tracks.is_empty():
			l.append(i)
	l.append(OFF)
	tune(l[posmod(l.find(cur) + d, l.size())])

func toggle() -> void:
	tune(OFF if cur != OFF else last)

func skip(d: int) -> void:
	preview = true
	if cur == OFF:
		tune(last)
		return
	if stations[cur].tracks.is_empty():
		tuned.emit()
		return
	_play(cur, _after(cur, int(mem[cur].i), d), 0.0, FADE)
	tuned.emit()

func pick(s: int, i: int) -> void:
	preview = true
	if s != cur:
		_park()
	cur = s
	last = s
	_play(s, i, 0.0, FADE)
	_save()
	tuned.emit()

# ================= 播放 =================
func _clock() -> float:
	return Time.get_ticks_msec() / 1000.0

## 记下离开这个台时放到哪儿
func _park() -> void:
	if cur == OFF:
		return
	var p := players[act]
	if playing_key.begins_with("%d/" % cur) and p.stream:
		mem[cur].pos = p.get_playback_position()
		mem[cur].at = _clock()

func _resume(fade: float) -> void:
	var s := cur
	if stations[s].tracks.is_empty():
		title = msg
		author = ""
		return
	var i: int = clampi(int(mem[s].i), 0, stations[s].tracks.size() - 1)
	var pos: float = mem[s].pos
	if not stations[s].mine:                                      # 自带电台：离开的这段时间照样在播
		pos += _clock() - float(mem[s].at)
		for n in 200:
			var ln := float(stations[s].tracks[i].len) - TAIL
			if pos < ln:
				break
			pos -= ln
			i = _after(s, i, 1)
	_play(s, i, pos, fade)

func _play(s: int, i: int, pos: float, fade: float) -> void:
	stamp += 1
	mem[s].i = i
	mem[s].pos = pos
	mem[s].at = _clock()
	var t: Dictionary = stations[s].tracks[i]
	title = t.title
	author = t.author
	changes += 1
	if log_on:
		logs.append("%.2f 放 %s / %s 从 %.1f 秒" % [_clock(), stations[s].name, t.title, pos])
	changed.emit()
	if not live:
		return
	want = {"n": stamp, "s": s, "i": i, "pos": pos, "fade": fade, "t0": _clock(), "path": "", "out": []}
	if stations[s].mine:
		var out: Array = want.out
		var f: String = t.f
		want.task = WorkerThreadPool.add_task(func() -> void: out.append(open_file(f)))
	else:
		want.path = "res://assets/music/" + String(t.f)
		ResourceLoader.load_threaded_request(want.path)

## 在后台线程里读玩家的文件，顺便粗量一下响不响。读不了返回空的
static func open_file(f: String) -> Dictionary:
	var a := FileAccess.open(f, FileAccess.READ)
	if a == null or a.get_length() < 64 or a.get_length() > MAX_BYTES:
		return {}
	var h := a.get_buffer(12)
	a.close()
	var s: AudioStream
	match f.get_extension().to_lower():                           # 先看文件头，名字对内容不对的不往解码器里送
		"ogg":
			if h.slice(0, 4).get_string_from_ascii() == "OggS":
				s = AudioStreamOggVorbis.load_from_file(f)
		"wav":
			if h.slice(0, 4).get_string_from_ascii() == "RIFF" and h.slice(8, 12).get_string_from_ascii() == "WAVE":
				s = _wav(f)
		"mp3":
			if h.slice(0, 3).get_string_from_ascii() == "ID3" or h[0] == 0xFF and h[1] & 0xE0 == 0xE0:
				s = AudioStreamMP3.load_from_file(f)
	if s == null or s.get_length() < 1.0:
		return {}
	return {"s": s, "db": loudness(s)}

## 24 位的 wav 常用一种扩展文件头，引擎不认：把里面真正的格式号填回去再读
static func _wav(f: String) -> AudioStream:
	var b := FileAccess.get_file_as_bytes(f)
	var p := 12
	while p + 8 <= b.size() and p < 65536:
		var n := b.decode_u32(p + 4)
		if b.slice(p, p + 4).get_string_from_ascii() == "fmt ":
			if n >= 26 and p + 34 <= b.size() and b.decode_u16(p + 8) == 0xFFFE:
				b.encode_u16(p + 8, b.decode_u16(p + 32))
			return AudioStreamWAV.load_from_buffer(b)
		p += 8 + n + (n & 1)
	return null

static func loudness(s: AudioStream) -> float:
	var pb := s.instantiate_playback()
	if pb == null:
		return 0.0
	var e: Array[float] = []
	var ln := s.get_length()
	for k in 10:
		pb.start(ln * (0.05 + 0.09 * k))
		var b := pb.mix_audio(1.0, 4096)
		var q := 0.0
		for j in range(0, b.size(), 2):
			q += b[j].length_squared() * 0.5
		if not b.is_empty():
			e.append(q / (b.size() / 2.0))
	pb.stop()
	if e.is_empty():
		return 0.0
	e.sort()
	var m := 0.0                                                   # 取响的那一半，安静的前奏不算
	for k in range(e.size() / 2, e.size()):
		m += e[k]
	m /= e.size() - e.size() / 2
	return clampf(TARGET - 10.0 * log(maxf(m, 1e-9)) / log(10.0), -14.0, 8.0)

func _poll() -> void:
	if want.is_empty():
		return
	var s: AudioStream
	var db := 0.0
	if want.path != "":
		var r := ResourceLoader.load_threaded_get_status(want.path)
		if r == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return
		s = ResourceLoader.load_threaded_get(want.path) if r == ResourceLoader.THREAD_LOAD_LOADED else null
	else:
		if not WorkerThreadPool.is_task_completed(want.task):
			return
		WorkerThreadPool.wait_for_task_completion(want.task)
		var o: Dictionary = want.out[0] if not want.out.is_empty() else {}
		s = o.get("s")
		db = o.get("db", 0.0)
	var q := want
	want = {}
	if q.s != cur:
		return
	if s == null:
		_broken(q)
		return
	var ln := s.get_length()
	var pos: float = q.pos + (_clock() - float(q.t0) if not stations[q.s].mine else 0.0)
	act = 1 - act
	var p := players[act]
	p.stream = s
	gain[act] = db
	lv[act] = 0.0
	p.volume_db = -80.0
	p.stream_paused = false
	p.play(pos if pos < ln - 2.0 else 0.0)
	playing_key = "%d/%d" % [q.s, q.i]
	_fade = maxf(0.05, q.fade)

var _fade := FADE

## 这一首读不了：标出来，换下一首。全都读不了就停下说明白
func _broken(q: Dictionary) -> void:
	var tr: Array = stations[q.s].tracks
	tr[q.i].bad = true
	if tr.all(func(t: Dictionary) -> bool: return t.get("bad", false)):
		title = "这些文件都读不了"
		author = ""
		changed.emit()
		return
	var i: int = q.i
	for k in tr.size():
		i = _after(q.s, i, 1)
		if not tr[i].get("bad", false):
			break
	_play(q.s, i, 0.0, FADE)

func audible() -> bool:
	return cur != OFF and (racing or bool(Settings.music.menu) or preview)

func set_racing(on: bool) -> void:
	if racing != on:
		racing = on
		preview = false

## 倒数、冲线时把音乐压低一会儿，再慢慢回来
func duck(db: float, secs: float) -> void:
	duck_db = db
	duck_t = secs

func _process(dt: float) -> void:
	if not live:
		return
	dt = minf(dt, 0.1)
	_scan_poll()
	var on := audible()
	if on and want.is_empty() and not _loaded() and not stations[cur].tracks.is_empty() and not stations[cur].tracks[int(mem[cur].i)].get("bad", false):
		_resume(FADE)
	_poll()
	duck_t -= dt
	var d := move_toward(duck_now, duck_db if duck_t > 0.0 else 0.0, dt * (60.0 if duck_t > 0.0 else 9.0))
	if d != duck_now:
		duck_now = d
		apply_volume()
	for k in 2:
		var p := players[k]
		var to := 1.0 if k == act and on and _loaded() else 0.0
		if lv[k] != to:
			lv[k] = move_toward(lv[k], to, dt / _fade)
		if p.playing or p.stream_paused:
			p.volume_db = linear_to_db(maxf(0.0001, sin(lv[k] * PI * 0.5))) + gain[k]           # 等功率交叉，中间不会凹下去
			if lv[k] <= 0.0 and to <= 0.0:
				if k == act and _loaded():
					p.stream_paused = true                         # 菜单里不听：停在原处
				else:
					p.stop()
					p.stream = null
			elif to > 0.0 and p.stream_paused:
				p.stream_paused = false
	if on and _loaded() and want.is_empty():
		var p := players[act]
		var ln := p.stream.get_length()
		if not p.stream_paused and (not p.playing and lv[act] > 0.0 or p.playing and ln - p.get_playback_position() < minf(TAIL, ln * 0.2)):
			_play(cur, int(mem[cur].i) if bool(Settings.music.one) else _after(cur, int(mem[cur].i), 1), 0.0, TAIL)

## 现在这个播放器里装的是不是当前台的曲子
func _loaded() -> bool:
	return cur != OFF and playing_key.begins_with("%d/" % cur) and players[act].stream != null

func position() -> float:
	return players[act].get_playback_position() if _loaded() and players[act].playing else float(mem[cur].pos) if cur != OFF else 0.0

# ================= 我的音乐 =================
func folder() -> String:
	return ProjectSettings.globalize_path(Settings.dir() + "我的音乐")

func open_folder() -> void:
	_make()
	OS.shell_open(folder())

func _make() -> void:
	DirAccess.make_dir_recursive_absolute(folder())
	var note := folder() + "/把歌放到这个文件夹.txt"
	if not FileAccess.file_exists(note):
		var f := FileAccess.open(note, FileAccess.WRITE)
		if f:
			f.store_string("把自己的 mp3、ogg、wav 文件放进这个文件夹，可以再分子文件夹。\r\n然后在游戏的“音乐”页里点“重新读取”，就能在“我的音乐”里听到。\r\n这些歌只在这台电脑上播放，不会传给别人。\r\n")

func scanning() -> bool:
	return scan_task >= 0

func scan() -> void:
	if scan_task >= 0:
		return
	_make()
	var out: Array = []
	var dir := folder()
	scan_out = out
	var old := Settings.old_music
	scan_task = WorkerThreadPool.add_task(func() -> void:
		if old != "":
			bring(old, dir, 0)
		walk(dir, 0, out))
	msg = "正在读取…"
	changed.emit()

## 把旧版“我的音乐”里的歌抄过来：已经有的不动，没抄完的不留半截
static func bring(from: String, to: String, depth: int) -> void:
	var a := DirAccess.open(from)
	if a == null:
		return
	DirAccess.make_dir_recursive_absolute(to)
	for f in a.get_files():
		var q := to.path_join(f)
		if f.get_extension().to_lower() in EXT and not FileAccess.file_exists(q):
			if DirAccess.copy_absolute(from.path_join(f), q + ".part") == OK:
				DirAccess.rename_absolute(q + ".part", q)
			else:
				DirAccess.remove_absolute(q + ".part")
	if depth < 3:
		for s in a.get_directories():
			if not s.begins_with("."):
				bring(from.path_join(s), to.path_join(s), depth + 1)

static func walk(d: String, depth: int, out: Array) -> void:
	var a := DirAccess.open(d)
	if a == null:
		return
	for f in a.get_files():
		if out.size() >= MAX_FILES:
			return
		if f.get_extension().to_lower() in EXT and not f.begins_with("."):
			var n := f.get_basename().strip_edges()
			var k := n.split(" - ", false, 1)                    # “歌手 - 歌名”拆开，别的整个当歌名
			out.append({"f": d.path_join(f), "title": k[1].strip_edges() if k.size() == 2 else n, "author": k[0].strip_edges() if k.size() == 2 else "", "len": 0.0, "name": n})
	if depth < 3:
		for s in a.get_directories():
			if not s.begins_with("."):
				walk(d.path_join(s), depth + 1, out)

func _scan_poll() -> void:
	if scan_task < 0 or not WorkerThreadPool.is_task_completed(scan_task):
		return
	WorkerThreadPool.wait_for_task_completion(scan_task)
	scan_task = -1
	if Settings.old_music != "":
		Settings.old_music = ""
		Settings.save_cfg()
	var s := mine()
	var was: Array = stations[s].tracks
	var keep: String = was[int(mem[s].i)].f if not was.is_empty() and playing_key.begins_with("%d/" % s) else ""
	scan_out.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return String(x.f).naturalnocasecmp_to(y.f) < 0)
	stations[s].tracks = scan_out
	mem[s].i = 0
	for i in scan_out.size():                                      # 正在听的那首还在，就接着放
		if keep != "" and scan_out[i].f == keep:
			mem[s].i = i
			playing_key = "%d/%d" % [s, i]
	_deal(s)
	msg = "文件夹里还没有歌" if scan_out.is_empty() else "读到 %d 首%s" % [scan_out.size(), "（最多 %d 首）" % MAX_FILES if scan_out.size() >= MAX_FILES else ""]
	if cur == OFF and int(Settings.music.station) == s and not scan_out.is_empty() and was.is_empty() and changes == 0:       # 上次关游戏时听的就是它
		cur = s
		last = s
	if cur == s:
		if scan_out.is_empty():
			playing_key = ""
			title = msg
			author = ""
		elif was.is_empty() or keep != "" and scan_out[int(mem[s].i)].f != keep:
			_play(s, int(mem[s].i), 0.0, FADE)
	changed.emit()

func _exit_tree() -> void:
	if scan_task >= 0:
		WorkerThreadPool.wait_for_task_completion(scan_task)
	if want.has("task"):
		WorkerThreadPool.wait_for_task_completion(want.task)
