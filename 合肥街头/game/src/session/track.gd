class_name Track
extends RefCounted
## 快照缓冲：按服务器时间插值，断档时短暂外推。

var ts: Array[float] = []
var ps: Array[Vector3] = []
var ys: Array[float] = []
var ds: Array = []
var pos := Vector3.ZERO
var yaw := 0.0
var data: Array = []

func push(t: float, p: Vector3, y: float, d: Array) -> void:
	if not ts.is_empty():
		if t <= ts[-1]:
			return
		if ps[-1].distance_squared_to(p) > 36.0:
			clear()                                       # 瞬移，不要拉丝
	ts.append(t); ps.append(p); ys.append(y); ds.append(d)
	while ts.size() > 24:
		ts.pop_front(); ps.pop_front(); ys.pop_front(); ds.pop_front()

func clear() -> void:
	ts.clear(); ps.clear(); ys.clear(); ds.clear()

func sample(t: float) -> bool:
	var n := ts.size()
	if n == 0:
		return false
	if n == 1 or t <= ts[0]:
		pos = ps[0]; yaw = ys[0]; data = ds[0]
		return true
	if t >= ts[n - 1]:
		var span := ts[n - 1] - ts[n - 2]
		var e := minf(t - ts[n - 1], 0.12)
		pos = ps[n - 1] + (ps[n - 1] - ps[n - 2]) / maxf(span, 0.001) * e
		yaw = ys[n - 1] + angle_difference(ys[n - 2], ys[n - 1]) / maxf(span, 0.001) * e
		data = ds[n - 1]
		return true
	var i := n - 2
	while i > 0 and ts[i] > t:
		i -= 1
	var f := clampf((t - ts[i]) / maxf(0.0001, ts[i + 1] - ts[i]), 0.0, 1.0)
	pos = ps[i].lerp(ps[i + 1], f)
	yaw = lerp_angle(ys[i], ys[i + 1], f)
	data = ds[i + 1] if f > 0.5 else ds[i]
	if data.size() > 0 and data[0] is float:
		var a: Array = ds[i]
		var b: Array = ds[i + 1]
		data = a.duplicate()
		for k in a.size():
			data[k] = lerpf(a[k], b[k], f)
	return true

## 按最后一份速度和转向率推到 t 时刻，用于开车时的近处车辆。结果写入 pos / yaw
func ahead(t: float, vel: Vector3) -> void:
	var n := ts.size()
	if n == 0:
		return
	var e := clampf(t - ts[n - 1], 0.0, 0.30)
	var turn := 0.0
	if n > 1:
		turn = clampf(angle_difference(ys[n - 2], ys[n - 1]) / maxf(0.02, ts[n - 1] - ts[n - 2]), -2.0, 2.0)
	pos = ps[n - 1] + vel.rotated(Vector3.UP, turn * e * 0.5) * e
	yaw = ys[n - 1] + turn * e
