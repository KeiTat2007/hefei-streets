class_name Chunks
extends Node
## 地图网格按块载入：大楼和地面一直在，栏杆、标线、室内走近了才从硬盘读，走远了放掉。
## 解压和建网格在后台线程做，主线程只负责挂上去；瞬间移动（进场、传送）时当场等它读完，免得看见空地。

const FILE := "res://data/mesh.bin"
## 离块边多远就载入（米）。要比 MapBuilder.RANGE 里同层最远的一项再多出淡出的余量
const NEAR := {"base": 1e9, "mid": 520.0, "near": 360.0, "in": 210.0}
const SLACK := 60.0                  ## 多走这么远才放掉，免得在边上来回读
const JUMP := 40.0                   ## 一帧挪这么远就算传送
const BUDGET := 1500                 ## 每帧挂网格最多用多少微秒

var recs: Array = []
var root: Node3D
var live := {}                       ## 序号 -> 节点数组；正在读的是 null
var tasks := {}                      ## 序号 -> 后台任务号
var done: Array = []                 ## 读好还没挂上去的 [序号, [[材质, 网格]…]]
var mu := Mutex.new()
var last := Vector3(1e9, 0, 1e9)
var tick := 0

func start(r: Node3D) -> void:
	root = r
	recs = MapData.idx.chunks
	for c: Dictionary in recs:
		for e: Dictionary in c.parts:
			WorldMats.get_mat(e.m)       # 材质先在主线程建好，后台只拿现成的
	for i in recs.size():
		if recs[i].t == "base":
			_ask(i)
	_wait()

func _exit_tree() -> void:
	for i: int in tasks:
		WorkerThreadPool.wait_for_task_completion(tasks[i])
	tasks.clear()

func _process(_dt: float) -> void:
	_hang(BUDGET)
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var p := cam.global_position
	var jump := Vector2(p.x - last.x, p.z - last.z).length() > JUMP
	tick += 1
	if not jump and tick % 10:
		return
	last = p
	look(p)
	if jump:
		_wait()

## 按这个位置决定读哪些、放哪些
func look(p: Vector3) -> void:
	for i in recs.size():
		var c: Dictionary = recs[i]
		if c.t == "base":
			continue
		var x: float = c.c[0] * MapBuilder.CH
		var z: float = c.c[1] * MapBuilder.CH
		var d := Vector2(maxf(maxf(x - p.x, p.x - x - MapBuilder.CH), 0.0), maxf(maxf(z - p.z, p.z - z - MapBuilder.CH), 0.0)).length()
		if live.has(i):
			if live[i] != null and d > NEAR[c.t] + SLACK:
				for n: Node in live[i]:
					n.queue_free()
				live.erase(i)
		elif d < NEAR[c.t]:
			_ask(i)

func _ask(i: int) -> void:
	live[i] = null
	tasks[i] = WorkerThreadPool.add_task(_read.bind(i))

## 后台线程
func _read(i: int) -> void:
	var c: Dictionary = recs[i]
	var f := FileAccess.open(FILE, FileAccess.READ)
	f.seek(int(c.at[0]))
	var raw := f.get_buffer(int(c.at[1])).decompress(int(c.at[2]), FileAccess.COMPRESSION_DEFLATE)
	var out := []
	for e: Dictionary in c.parts:
		out.append([e.m, _mesh(e, raw)])
	mu.lock()
	done.append([i, out])
	mu.unlock()

static func _mesh(e: Dictionary, raw: PackedByteArray) -> ArrayMesh:
	var cut := func(k: String) -> PackedByteArray: return raw.slice(int(e[k][0]), int(e[k][0]) + int(e[k][1]))
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = cut.call("p").to_vector3_array()
	a[Mesh.ARRAY_NORMAL] = cut.call("nr").to_vector3_array()
	a[Mesh.ARRAY_COLOR] = cut.call("col").to_color_array()
	a[Mesh.ARRAY_INDEX] = cut.call("i").to_int32_array()
	if e.has("uv"):
		a[Mesh.ARRAY_TEX_UV] = cut.call("uv").to_vector2_array()
	if e.has("uv2"):
		a[Mesh.ARRAY_TEX_UV2] = cut.call("uv2").to_vector2_array()
	var fl := 0
	if e.has("u0"):
		a[Mesh.ARRAY_CUSTOM0] = cut.call("u0").to_float32_array()
		fl = Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, fl)
	return m

## 等正在读的全部读完并挂上
func _wait() -> void:
	for i: int in tasks.keys():
		WorkerThreadPool.wait_for_task_completion(tasks[i])
		tasks.erase(i)
	_hang(1 << 30)

func _hang(budget: int) -> void:
	var t0 := Time.get_ticks_usec()
	while Time.get_ticks_usec() - t0 < budget:
		mu.lock()
		var q: Variant = done.pop_back()
		mu.unlock()
		if q == null:
			return
		if tasks.has(q[0]):
			WorkerThreadPool.wait_for_task_completion(tasks[q[0]])
			tasks.erase(q[0])
		var ns := []
		for e: Array in q[1]:
			ns.append(MapBuilder.hang(root, e[0], e[1]))
		live[q[0]] = ns
