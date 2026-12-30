extends RefCounted
## 比赛专用速度规划。只给出各点的目标车速，实际加减速和漂移仍由 Racer 决定。
## 科大全景按新走线的采样点标记窄门、反向弯和有足够出弯空间的路段。
static func _margin(j: int) -> float:
	if (j >= 246 and j <= 701) or (j >= 1065 and j <= 1130):
		return 0.0
	if j >= 1750 and j <= 1800:
		return 0.12
	if (j >= 710 and j <= 890) or (j >= 1170 and j <= 1485) or (j >= 1810 and j <= 1950):
		return 0.24
	return 0.16

# 每个区间按主线采样点标记。两个倍率分别用于净空和车阵，偏移单位为米，正值朝右。
static var sections: Dictionary = {}
static func course(track: String) -> Dictionary:
	if sections.is_empty():
		sections = JSON.parse_string(FileAccess.get_file_as_string("res://data/sector_pace.json"))
	return sections.get(track, {})

static func prepare(track: String, n: int, level: int) -> PackedFloat32Array:
	var data := PackedFloat32Array()
	var entry := course(track)
	if entry.is_empty():
		return data
	data.resize(4 * n)
	# 边缘几米渐变，避免到达分界时猛收油、猛打方向。
	var scale: float = [0.30, 0.42, 0.56, 0.78, 1.0][level]
	for z: Array in entry.zones:
		var lo := int(z[0])
		var hi := int(z[1])
		for j in range(maxi(lo, 0), mini(hi+1, n)):
			var blend := minf(1.0, 0.40 + 0.20 * mini(j-lo, hi-j))
			var solo := float(z[2]) - 1.0
			var pack := float(z[3]) - 1.0
			data[4*j] = solo * blend * (scale if solo > 0 else 1.0)
			data[4*j+1] = pack * blend * (scale if pack > 0 else 1.0)
			data[4*j+2] = float(z[4]) * blend
			data[4*j+3] = float(z[5])
	return data

# 正常车流下，窄路的转向、车身让位与制动放在同一条距离轴上。
# 三列依次为线路修正、入弯速度上限和暂停主动争位。近路不复用主路的索引。
static var busy_data: Dictionary = {}
static func traffic_plan(track: String, l: RaceTrack.Line, c: Racer) -> PackedFloat32Array:
	if busy_data.is_empty():
		busy_data = JSON.parse_string(FileAccess.get_file_as_string("res://data/traffic_zones.json"))
	var limits := PackedFloat32Array()
	if not busy_data.has(track):
		return limits
	limits.resize(3 * l.n)
	for z: Array in busy_data[track]:
		var a := maxi(0, int(z[0]))
		var b := mini(l.n - 1, int(z[1]))
		for j in range(a, b+1):
			limits[j*3] = float(z[2]) * minf(1.0, 0.55 + 0.2 * mini(j-a,b-j))
			limits[j*3+1] = float(z[3])
			limits[j*3+2] = float(z[4])
	# 反向传播只对设定上限的路段生效，越过起点时也照顾环线的上一段。
	for repeat in (2 if l.closed else 1):
		for j in range(l.n-1,-1,-1):
			var k := l.ix(j+1)
			var next := limits[k*3+1]
			if next <= 0.0 or next > 78.0 or k == j:
				continue
			var slope := float(c.m.brake) * (0.80 if c.bike else 0.88)
			if l.turf[j]:
				slope *= float(c.m.grass)
			var approach := sqrt(next*next + 2.0*RaceTrack.STEP*(slope + 0.00138*next*next))
			var cap := limits[j*3+1]
			if cap <= 0.0 or cap > approach:
				limits[j*3+1] = approach
	return limits

static func plan(l: RaceTrack.Line, c: Racer, q: Dictionary, level: int, tour: bool, exit_limit: float, sectors := PackedFloat32Array(), pack := false) -> PackedFloat32Array:
	var m: Dictionary = c.m
	var v := PackedFloat32Array()
	v.resize(l.n)
	if l.turf.is_empty():
		for p in l.p:
			l.turf.append(1 if absf(p.y - MapData.ground(p.x, p.z)) < 1.2 and MapData.kind_at(p.x, p.z) == MapData.GRASS else 0)
	var hw := float(m.w) * 0.5
	var top := float(m.top) * float(q.top)
	var tight_track := bool(q.tight)
	var walls := bool(q.walls)
	for j in l.n:
		# 前后两侧各取六米，滤掉单个采样点造成的急刹。连续反向弯另计回正余量。
		var bend := absf(l.k[j] * 0.36 + (l.k[l.ix(j-1)] + l.k[l.ix(j+1)]) * 0.23 + (l.k[l.ix(j-2)] + l.k[l.ix(j+2)]) * 0.09)
		var dirt := 0.50 * l.turf[j] + 0.25 * (l.turf[l.ix(j-1)] + l.turf[l.ix(j+1)])
		var grip := float(m.lat) * lerpf(1.0, m.grass, dirt)
		var wide := minf(l.w[j*4+2], l.w[j*4+3])
		var power := float(q.pace) + float(q.slide) * smoothstep(0.012, 0.048, bend)
		if tour:
			if level == 4 and c.key == "swift":
				var safe := 1.0 - smoothstep(0.034,0.070,bend) * (1.0 - smoothstep(1.25,3.7,wide))
				power += _margin(j) * safe
			if level == 4:
				if (j >= 264 and j <= 279 or j >= 467 and j <= 497) and c.key == "cloud":
					power *= 0.85
				if j >= 974 and j <= 995 and c.key == "hawk":
					power *= 0.84
			elif level < 3 and j >= 256 and j <= 280:
				power = 0.89 + 0.15 * smoothstep(0.012,0.048,bend)
		else:
			var reserve := 0.0
			for o in [2,4,6]:
				var b := l.ix(j+o)
				var rev := -signf(l.k[j]) * l.k[b]
				reserve = maxf(reserve, smoothstep(0.015,0.058,rev))
			var tight := 1.0 - smoothstep(0.48,1.95,wide-hw)
			power *= 1.0 - (0.14 * reserve + 0.11 * tight + (0.06 if c.bike else 0.0)) * smoothstep(0.01,0.05,bend)
			bend = maxf(bend, 0.80 * absf(l.k[j]))
			# 路缘紧贴树或墙的直角弯优先抓地过弯，避免甩尾时车内侧扫到障碍物。
			if (tight_track and wide < 2.2 and absf(l.k[j]) > 0.055) or (walls and wide < 1.4 and absf(l.k[j]) > 0.060):
				power = minf(power, 0.92)
				bend = maxf(bend, absf(l.k[j]))
		var lat := grip * power
		v[j] = minf(top, sqrt(lat / maxf(bend - lat * float(m.down) / 3600.0, 0.0001)))
		if not tour and wide - hw < 0.80:
			v[j] = minf(v[j], 19.0 + 33.0 * maxf(0.0, wide - hw - 0.2))
		if not sectors.is_empty():
			v[j] *= 1.0 + sectors[j*4 + (1 if pack else 0)]
	# 近路出口承接主线速度，环形跑道向前再传一圈，保证起终点两边连续。
	if not l.closed:
		v[l.n-1] = minf(v[l.n-1], exit_limit)
	for repeat in (2 if l.closed else 1):
		for j in range(l.n-1,-1,-1):
			if j == l.n-1 and not l.closed:
				continue
			var next := l.ix(j+1)
			var v2 := v[next] * v[next]
			var surf := lerpf(1.0, m.grass, float(l.turf[j]))
			var decel := float(m.brake) * float(q.brk) * surf + 0.00138 * v2
			if not tour:
				decel *= 0.92 if c.bike else 0.96
			v[j] = minf(v[j], sqrt(v2 + 2.0 * RaceTrack.STEP * decel))
	return v

# 科大全景轻锋。直路尽早给满油，大曲率弯保留回正空间。分段边界与 pace_tour 的采样点一致。
const SECTORS := [0, 239, 320, 404, 463, 549, 620, 703, 759, 847, 937, 1015, 1063, 1179, 1243, 1372, 1416, 1527, 1655, 1736, 1819, 1886, 1946]
const FLOW_GAIN := [0.24, 0.115, 0.21, 0.18, 0.18, 0.18, 0.16, 0.165, 0.03, 0, 0.1, 0.02, 0.02, 0.07, 0.02, 0.18, 0.0, 0.05, 0.03, 0.015, 0.128, 0.128, 0.128]
const ATTACK := [0.2992, 0.115, 0.21, 0.18, 0.214, 0.18, 0.16, 0.165, 0.03, 0.0, 0.142, 0.02, 0.02, 0.07, 0.02, 0.1609, 0.0, 0.05, 0.0841, 0.015, 0.1826, 0.128, 0.128]
static func swift_attack(l: RaceTrack.Line, c: Racer, v: PackedFloat32Array, flow := false) -> void:
	var gains := FLOW_GAIN if flow else ATTACK
	var sector := 0
	for j in l.n:
		if sector + 1 < SECTORS.size() and j >= SECTORS[sector + 1]:
			sector += 1
		var extra := float(gains[sector])
		v[j] *= 1.0 + extra - 0.85 * extra * smoothstep(0.018, 0.068, absf(l.k[j]))
	# 根据下一个弯心倒推刹车点，避免提早加油后已无法在弯前降到目标速度。
	for j in range(l.n - 2, -1, -1):
		var v2 := v[j + 1] * v[j + 1]
		var decel := float(c.m.brake) * (1.09 if flow else 1.11809) * (0.70 if l.turf[j] else 1.0) + 0.00138 * v2
		v[j] = minf(v[j], sqrt(v2 + 2.0 * RaceTrack.STEP * decel))

# 三校区全景的反向弯间距很小。先限制转向交接点的速度，再向前推算制动点。
static func grand_entry(l: RaceTrack.Line, c: Racer, v: PackedFloat32Array) -> void:
	for seg in [[651, 656, 12.2], [662, 665, 8.6], [840, 844, 11.0], [1585, 1595, 27.3], [1682, 1701, 33.2], [1988, 1992, 11.4], [1997, 2001, 9.0]]:
		var cap := float(seg[2]) * clampf(sqrt(float(c.m.lat)/12.6), 0.90, 1.04)
		for j in range(int(seg[1]), int(seg[0])-1, -1):
			v[j] = minf(v[j], cap)
		for j in range(int(seg[0])-1, maxi(-1,int(seg[0])-46), -1):
			var v2 := v[j+1]*v[j+1]
			var brake := float(c.m.brake) * (float(c.m.grass) if l.turf[j] else 1.0)
			v[j] = minf(v[j],sqrt(v2 + 2.0 * RaceTrack.STEP * (brake*0.91 + v2*0.00138)))
