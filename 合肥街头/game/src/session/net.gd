extends Node
## 联机会话。房主权威：建房、握手、名单、房间发现，以及转发给 World 的全部 RPC。
## 单机走同一条代码路径，只是不开任何端口。

signal roster_changed
signal rooms_changed
signal entered                 ## 已建好房间或已被房主接纳，可以进世界
signal ended(msg: String)      ## 会话结束，回菜单；msg 为空表示自己离开

const PROTO := 6
const GAME_PORT := 29160
const FIND_PORT := 29161
const MAX_PLAYERS := 4
const MAGIC := "HFJT1"
enum Mode { OFF, SOLO, HOST, CLIENT }

var mode := Mode.OFF
var port := GAME_PORT
var roster := {}               ## peer id -> {slot, name, outfit, ready}
var tokens := {}               ## 仅房主：peer id -> 凭据
var pending := {}              ## 仅房主：已连上还没通过握手的 peer -> 截止时间
var world: World
var spawn_info := {}           ## 客户端：房主给的入场信息
var rooms := {}                ## "ip:port" -> {name, n, max, ver, ip, port, t}
var closing := false
var connect_deadline := 0
var stat := {"in": 0, "out": 0, "in_s": 0, "out_s": 0, "t": 0}
var status := ""

var _find: Array[PacketPeerUDP] = []     ## 找房间：每块局域网网卡一个
var _answer: PacketPeerUDP     ## 房主应答
var _find_t := 0.0

func version() -> String:
	return ProjectSettings.get_setting("application/config/version")

func is_host() -> bool:
	return mode == Mode.SOLO or mode == Mode.HOST

func my_id() -> int:
	return multiplayer.get_unique_id() if mode == Mode.CLIENT or mode == Mode.HOST else 1

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	(multiplayer as SceneMultiplayer).server_relay = false       # 客户端之间不需要互相通信
	multiplayer.peer_connected.connect(_on_peer)
	multiplayer.peer_disconnected.connect(_on_gone)
	multiplayer.connected_to_server.connect(_on_connected)
	multiplayer.connection_failed.connect(func() -> void: _finish("连不上房主。请确认房主已创建房间、两台电脑在同一个网络、地址没填错。"))
	multiplayer.server_disconnected.connect(func() -> void: _finish("与房主的连接断开了" if not closing else "房主已解散房间"))

## 自动测试用：只在本机内部收发，不碰局域网，也不会引出防火墙提示
static func local_only() -> bool:
	return Settings.args.has("local")

# ---------- 开始与结束 ----------
func solo() -> void:
	_reset()
	mode = Mode.SOLO
	_add_self()
	entered.emit()

func host(p := GAME_PORT) -> String:
	_reset()
	var e := ENetMultiplayerPeer.new()
	# 多留几条连接，第五个人才能连上来听到“房间已满”，而不是干等超时
	if local_only():
		e.set_bind_ip("127.0.0.1")
	var err := e.create_server(p, MAX_PLAYERS + 4)
	if err != OK:
		return "UDP 端口 %d 被占用，可能已经开着一个房间。关掉它再试，或者在设置里换一个端口。" % p
	port = p
	multiplayer.multiplayer_peer = e
	mode = Mode.HOST
	_add_self()
	_answer = PacketPeerUDP.new()
	if _answer.bind(FIND_PORT, "127.0.0.1" if local_only() else "*") != OK:
		_answer = null
		status = "房间列表端口 %d 被占用，朋友需要手动输入地址加入" % FIND_PORT
	entered.emit()
	return ""

func join(addr: String, p := GAME_PORT) -> String:
	addr = addr.strip_edges().replace("：", ":").replace("。", ".")
	if addr.contains(":"):
		p = int(addr.get_slice(":", 1))
		addr = addr.get_slice(":", 0)
	if not addr.is_valid_ip_address() or addr.contains(":"):
		return "地址格式不对，应该像 192.168.1.23"
	if p < 1 or p > 65535:
		return "端口应在 1 到 65535 之间"
	_reset()
	var e := ENetMultiplayerPeer.new()
	if e.create_client(addr, p) != OK:
		return "无法开始连接，请检查网络"
	multiplayer.multiplayer_peer = e
	mode = Mode.CLIENT
	port = p
	connect_deadline = Time.get_ticks_msec() + 8000
	Settings.last_ip = addr if p == GAME_PORT else "%s:%d" % [addr, p]
	Settings.save_cfg()
	return ""

func leave() -> void:
	if mode == Mode.OFF:
		return
	if mode == Mode.HOST:
		for id: int in roster:
			if id != 1:
				_closing.rpc_id(id)
		if multiplayer.multiplayer_peer is ENetMultiplayerPeer:
			(multiplayer.multiplayer_peer as ENetMultiplayerPeer).host.flush()
	_finish("")

func _finish(msg: String) -> void:
	if mode == Mode.OFF:
		return
	mode = Mode.OFF
	ended.emit(msg)
	_drop_peer.call_deferred()

func _drop_peer() -> void:
	if mode != Mode.OFF:
		return
	if multiplayer.multiplayer_peer and not multiplayer.multiplayer_peer is OfflineMultiplayerPeer:
		multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	if _answer:
		_answer.close()
		_answer = null

func _reset() -> void:
	mode = Mode.OFF
	_drop_peer()
	stop_find()
	roster = {}
	tokens = {}
	pending = {}
	spawn_info = {}
	closing = false
	connect_deadline = 0
	status = ""

func _add_self() -> void:
	roster[1] = {"slot": 0, "name": clean_name(Settings.player_name), "outfit": Settings.outfit, "ready": true}
	tokens[1] = Settings.token

static func clean_name(s: String) -> String:
	var o := ""
	for c in s.strip_edges():
		if c.unicode_at(0) >= 32 and c != "[" and c != "]":
			o += c
	return o.left(12) if o != "" else "同学"

func _unique_name(n: String) -> String:
	var used := []
	for id: int in roster:
		used.append(roster[id].name)
	var o := n
	var i := 2
	while o in used:
		o = "%s(%d)" % [n.left(9), i]
		i += 1
	return o

# ---------- 握手 ----------
func _on_peer(id: int) -> void:
	if mode == Mode.HOST:
		pending[id] = Time.get_ticks_msec() + 5000
		(multiplayer.multiplayer_peer as ENetMultiplayerPeer).get_peer(id).set_timeout(8, 2500, 6000)

func _on_connected() -> void:
	(multiplayer.multiplayer_peer as ENetMultiplayerPeer).get_peer(1).set_timeout(8, 2500, 6000)
	connect_deadline = Time.get_ticks_msec() + 6000
	_hello.rpc_id(1, {"proto": PROTO, "ver": version(), "map": MapData.VERSION, "name": Settings.player_name, "token": Settings.token, "outfit": Settings.outfit})

@rpc("any_peer", "call_remote", "reliable")
func _hello(d: Dictionary) -> void:
	var id := multiplayer.get_remote_sender_id()
	if mode != Mode.HOST or not pending.has(id):
		return
	if int(d.get("proto", 0)) != PROTO or str(d.get("map", "")) != MapData.VERSION or str(d.get("ver", "")) != version():
		_refuse(id, "版本不一致：房主是 %s，你是 %s。请用同一个压缩包。" % [version(), str(d.get("ver", "?")).left(12)])
		return
	var tk := str(d.get("token", ""))
	if tk.length() != 32 or not tk.is_valid_hex_number():
		_refuse(id, "加入请求无效")
		return
	for o: int in tokens.keys():
		if tokens[o] == tk and o != 1:
			var p: Player = world.players.get(o) if world else null
			if p == null or Time.get_ticks_msec() - p.last_input_ms > 1500:
				_kick(o)                                    # 掉线后马上重连，旧连接还没超时
	if roster.size() >= MAX_PLAYERS:
		_refuse(id, "房间已满（%d/%d）" % [roster.size(), MAX_PLAYERS])
		return
	var k := 2
	var base := tk
	while tk in tokens.values():                           # 同一台电脑开了两个窗口
		tk = "%s#%d" % [base, k]
		k += 1
	var used := []
	for o: int in roster:
		used.append(roster[o].slot)
	var slot := 0
	while slot in used:
		slot += 1
	pending.erase(id)
	tokens[id] = tk
	roster[id] = {"slot": slot, "name": _unique_name(clean_name(str(d.get("name", "")))), "outfit": clampi(int(d.get("outfit", 0)), 0, Avatar.OUTFITS.size() - 1), "ready": false}
	_welcome.rpc_id(id, {"slot": slot, "roster": roster})
	_push_roster()

func _refuse(id: int, msg: String) -> void:
	pending.erase(id)
	_reject.rpc_id(id, msg)
	get_tree().create_timer(0.6).timeout.connect(func() -> void:
		if mode == Mode.HOST and id in multiplayer.get_peers():
			multiplayer.multiplayer_peer.disconnect_peer(id))

func _kick(id: int) -> void:
	_drop_player(id)
	if id in multiplayer.get_peers():
		(multiplayer.multiplayer_peer as ENetMultiplayerPeer).disconnect_peer(id, true)

@rpc("authority", "call_remote", "reliable")
func _welcome(d: Dictionary) -> void:
	connect_deadline = 0
	roster = d.roster
	spawn_info = d
	entered.emit()

@rpc("authority", "call_remote", "reliable")
func _reject(msg: String) -> void:
	_finish(msg)

@rpc("authority", "call_remote", "reliable")
func _closing() -> void:
	closing = true
	_finish("房主已解散房间")

## 客户端世界搭好后告诉房主可以开始发快照
func world_ready() -> void:
	if mode == Mode.CLIENT:
		_ready_c.rpc_id(1)

@rpc("any_peer", "call_remote", "reliable")
func _ready_c() -> void:
	var id := multiplayer.get_remote_sender_id()
	if mode != Mode.HOST or not roster.has(id) or roster[id].ready or world == null:
		return
	roster[id].ready = true
	world.host_add_player(id)
	_push_roster()

func _push_roster() -> void:
	for id: int in roster:
		if id != 1 and id in multiplayer.get_peers():
			_roster.rpc_id(id, roster)
	roster_changed.emit()

@rpc("authority", "call_remote", "reliable")
func _roster(d: Dictionary) -> void:
	roster = d
	if world:
		world.sync_roster()
	roster_changed.emit()

func _on_gone(id: int) -> void:
	pending.erase(id)
	if mode == Mode.HOST:
		_drop_player(id)

func _drop_player(id: int) -> void:
	if not roster.has(id):
		return
	if world:
		world.host_remove_player(id)
	roster.erase(id)
	tokens.erase(id)
	_push_roster()

# ---------- 转发 ----------
func send_input(b: PackedByteArray) -> void:
	stat.out += b.size() + 40
	_inp.rpc_id(1, b)

@rpc("any_peer", "call_remote", "unreliable", 1)
func _inp(b: PackedByteArray) -> void:
	var id := multiplayer.get_remote_sender_id()
	stat.in += b.size() + 40
	if world and is_host() and roster.has(id):
		world.host_input(id, b)

func send_snap(id: int, b: PackedByteArray) -> void:
	if not id in multiplayer.get_peers():
		return
	stat.out += b.size() + 40
	_snap.rpc_id(id, b)

@rpc("authority", "call_remote", "unreliable", 1)
func _snap(b: PackedByteArray) -> void:
	stat.in += b.size() + 40
	if world:
		world.client_snapshot(b)

## 本人请求做一件事，由房主裁决
func act(what: String, a := []) -> void:
	if is_host():
		if world:
			world.host_act(1, what, a)
	elif mode == Mode.CLIENT:
		_act.rpc_id(1, what, a)

@rpc("any_peer", "call_remote", "reliable")
func _act(what: String, a: Array) -> void:
	var id := multiplayer.get_remote_sender_id()
	if world and is_host() and roster.has(id) and roster[id].ready:
		world.host_act(id, what, a)

## 房主把事件发给大家（或某一个人），自己也收一份
func event(what: String, a := [], only := 0) -> void:
	if mode == Mode.HOST:
		var up := multiplayer.get_peers()
		for id: int in roster:
			if id != 1 and roster[id].ready and (only == 0 or only == id) and id in up:
				_event.rpc_id(id, what, a)
	if world and (only == 0 or only == 1):
		world.on_event(what, a)

@rpc("authority", "call_remote", "reliable")
func _event(what: String, a: Array) -> void:
	if world:
		world.on_event(what, a)

func rtt(id := 1) -> int:
	if mode == Mode.OFF or mode == Mode.SOLO or not multiplayer.multiplayer_peer is ENetMultiplayerPeer:
		return 0
	var p := (multiplayer.multiplayer_peer as ENetMultiplayerPeer).get_peer(id)
	return int(p.get_statistic(ENetPacketPeer.PEER_ROUND_TRIP_TIME)) if p else 0

# ---------- 房间发现 ----------
func start_find() -> void:
	stop_find()
	rooms = {}
	# 每块网卡单独绑定再广播。不绑定时由系统挑一块网卡，电脑上有虚拟网卡或代理时可能挑错
	for a: String in (["127.0.0.1"] if local_only() else ["*"] + lan_addresses(true)):
		var u := PacketPeerUDP.new()
		u.set_broadcast_enabled(true)
		for q: int in ([0] if local_only() else [29162, 29163, 29164, 29165, 0]):      # 固定几个端口，防火墙规则才能只开这几个
			if u.bind(q, a) == OK:
				_find.append(u)
				break
	_find_t = 0.0

func stop_find() -> void:
	for u in _find:
		u.close()
	_find.clear()

## 本机在局域网里可能被朋友用来连接的地址，常用网段排前面。
## virtual_too 为假时去掉虚拟机、WSL、代理这类网卡：把它们的地址报给朋友是连不上的。
static func lan_addresses(virtual_too := false) -> Array[String]:
	var out: Array[String] = []
	var rank := func(a: String) -> int:
		if a.begins_with("192.168."): return 0
		if a.begins_with("10."): return 1
		var b := int(a.get_slice(".", 1))
		if a.begins_with("172.") and b >= 16 and b < 32: return 2
		if a.begins_with("100.") and b >= 64 and b < 128: return 3
		return 9
	var fake := []
	for f: Dictionary in IP.get_local_interfaces():
		var n := (str(f.friendly) + " " + str(f.name)).to_lower()
		for k: String in ["vethernet", "wsl", "hyper-v", "vmware", "virtualbox", "vbox", "docker", "meta", "clash", "tap-", "wintun", "wireguard", "tailscale", "zerotier", "loopback"]:
			if n.contains(k):
				fake.append_array(f.addresses)
				break
	for a in IP.get_local_addresses():
		if a in fake and not virtual_too:
			continue
		if a.contains(":") or a.begins_with("127.") or a.begins_with("169.254.") or a.begins_with("198.18.") or a.begins_with("198.19."):
			continue
		if rank.call(a) < 9 and not a in out:
			out.append(a)
	out.sort_custom(func(x: String, y: String) -> bool: return rank.call(x) < rank.call(y))
	return out

func _process(dt: float) -> void:
	var now := Time.get_ticks_msec()
	if now - int(stat.t) >= 1000:
		stat.in_s = stat.in
		stat.out_s = stat.out
		stat.in = 0
		stat.out = 0
		stat.t = now
	if mode == Mode.CLIENT and connect_deadline > 0 and now > connect_deadline:
		connect_deadline = 0
		_finish("连接超时。请确认房主已创建房间，两台电脑在同一个网络，并且房主允许了防火墙提示。")
	for id: int in pending.keys():
		if now > pending[id]:
			pending.erase(id)
			multiplayer.multiplayer_peer.disconnect_peer(id)
	if mode == Mode.HOST and world:
		for id: int in world.players.keys():
			if id != 1 and now - int(world.players[id].last_input_ms) > 7000:
				_kick(id)
	if _answer:
		while _answer.get_available_packet_count() > 0:
			var q := _answer.get_packet().get_string_from_utf8()
			if q == MAGIC + "?":
				_answer.set_dest_address(_answer.get_packet_ip(), _answer.get_packet_port())
				_answer.put_packet((MAGIC + JSON.stringify({"name": roster[1].name, "n": roster.size(), "max": MAX_PLAYERS, "ver": version(), "map": MapData.VERSION, "port": port})).to_utf8_buffer())
	if not _find.is_empty():
		_find_t -= dt
		if _find_t <= 0.0:
			_find_t = 1.5
			for i in _find.size():
				for a: String in (["127.0.0.1"] if local_only() else ["255.255.255.255", "127.0.0.1"] if i == 0 else ["255.255.255.255"]):
					_find[i].set_dest_address(a, FIND_PORT)
					_find[i].put_packet((MAGIC + "?").to_utf8_buffer())
			for k: String in rooms.keys():
				if now - int(rooms[k].t) > 5000:
					rooms.erase(k)
			rooms_changed.emit()
		for u in _find:
			while u.get_available_packet_count() > 0:
				var s := u.get_packet().get_string_from_utf8()
				var ip := u.get_packet_ip()
				if not s.begins_with(MAGIC + "{") or s.length() > 400:
					continue
				var d: Variant = JSON.parse_string(s.substr(MAGIC.length()))
				if not d is Dictionary:
					continue
				var key := "%s|%d" % [str(d.get("name", "")), int(d.get("port", 0))]
				if ip == "127.0.0.1" and rooms.has(key):
					rooms[key].t = now                           # 同一个房间只列一次，优先局域网地址
					continue
				rooms[key] = {"name": clean_name(str(d.get("name", ""))), "n": int(d.get("n", 0)), "max": int(d.get("max", 4)), "ver": str(d.get("ver", "")).left(12), "ip": ip, "port": int(d.get("port", GAME_PORT)), "t": now}
				rooms_changed.emit()
