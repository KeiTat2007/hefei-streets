class_name Npcs
extends Node3D
## 街上的人。房主用路网算走动、等灯、躲车和对话；所有机器按同样的种子生成外观。

enum { IDLE, WALK, RUN, ROLL, HIT, TALK, DANCE, SIT, SIT_TALK, WAVE, RIDE, FALL, DOWN, UP, HEAD, PUSH, DUCK, HOP, STAG, FLY, SITH, KNEEL, SCOLD, SNAP }
const CLIPS := ["Idle2", "Walk", "Jog", "Roll", "Hit_Chest", "Talk", "Dance", "Sit", "SitTalk", "Interact", "Ride", "Hit_Chest", "Fall", "Fall", "Hit_Head", "Push", "Look", "Hop", "Stagger", "Fall", "SitHurt", "Help", "Scold", "Photo"]
## 站着、坐着各有几种样子，每个人按编号固定用一种
const STANDS := ["Idle2", "PhoneText", "Look", "Idle2", "PhoneTalk", "Listen", "Idle2"]
const SITS := ["Sit", "SitPhone", "SitTable", "Sit"]
const TALK_LINES := {
	"walker": ["吃了没？桃李苑今晚有红烧肉。", "晚风一吹，舒服多了。", "你也是去操场跑步的吗？", "黄山路晚上车多，过街看着点。", "金寨路高架底下别乱穿，等绿灯。", "借过借过，我赶着占座。", "去东校区走下穿通道，不用等红灯。", "合肥这个天，说热就热。", "稻香巷里那家小炒，去晚了要排队。"],
	"dance": ["来来来，一起跳！按 B 就行。", "小同学，手抬高一点！", "跳完这一曲，再去吃饭。"],
	"guard": ["车往地下停，坡道口就在前头。", "车别停校门口啊。", "北门晚上十一点关，回来早点。"],
	"cook": ["要什么自己看，十二块一份。", "刚出锅的，趁热吃！", "想吃小炒上二楼，楼梯在东头。"],
	"board": ["刚来？先去看看下穿通道，我们学校的门面。", "综合馆晚上开着，能进去投篮。", "宿舍天台的晚霞绝了，坐电梯就能上。"],
	"mechanic": ["开进黄框里按 E，三十块换个颜色。", "车撞瘪了？喷完漆顺便给你敲平。"],
	"bus": ["这趟车怎么还不来……", "要不走过去算了，也就两站路。"],
	"kiosk": ["冰棍一块五，绿豆的卖完了。", "槽郢路这坡，骑车下来捏着点刹车。", "找零没有了，扫码吧。"],
	"queue": ["今天这队怎么这么长。", "二楼人少一点。"],
	"warden": ["进出刷脸，外来人员登记。", "一楼架空层能自习，晚上不关灯。", "电梯到车库，也到天台。"],
	"express": ["报取件码……算了，自己找吧。", "大件放门口，小件在架子上。"],
	"study": ["嘘，小点声。", "这道题你会吗？", "再学半小时就回宿舍。"],
	"player": ["一起投两个？", "手腕要压下去。"],
	"pair": ["刚说到哪儿了？", "周末去不去逍遥津？", "我那辆车又被人喷成绿的了。"],
}
const DODGE_LINES := ["哎哎哎！看着点路！", "吓我一跳！", "会不会开车啊！", "慢点慢点！", "我的手机！"]
const RIDERS := 20
const BIKES := [Color(0.62, 0.62, 0.60), Color(0.05, 0.05, 0.055), Color(0.35, 0.03, 0.03), Color(0.03, 0.12, 0.26), Color(0.08, 0.24, 0.20), Color(0.45, 0.22, 0.22)]
const RIDE_LINES := ["哎哎哎！我的车！", "你会不会开车啊！", "我还有三单没送呢！"]
const HURT_LINES := ["你干什么！", "哎哟，别动手！", "有话好好说！", "疼疼疼……", "你有病吧！"]
const MAD_LINES := ["推我？你再推一下试试！", "想打架是吧！", "保安！保安！"]
const WATCH_LINES := ["别打了别打了！", "哎，怎么动起手来了？", "快叫保安！", "离他远点。"]
const SORE_LINES := ["哎哟……我的腿。", "嘶——膝盖磕着了。", "让我坐会儿，缓一缓。", "没事没事，就是擦破点皮。"]
const HELP_LINES := ["同学你没事吧？", "别急着动，先坐一会儿。", "能站起来吗？我扶你。", "要不要去校医院看看？"]
const SCOLD_LINES := ["会不会开车啊！这是校园！", "限速二十没看见吗！", "下来！看你把人撞的！", "你这车牌我记住了！"]
const PHOTO_LINES := ["我拍下来了，车牌清清楚楚。", "先拍照，等保安来。", "都录着呢，别想跑。"]
const GAZE_LINES := ["怎么回事？撞人了？", "哎呀，看着都疼。", "快叫保安过来！"]
const GUARD_LINES := ["让一让，我是保卫处的。", "人有没有事？要不要送校医院？", "开车的，慢一点！学校里到处是人。"]
const FINE_LINES := ["谢谢啊，我没事了。", "好多了，自己能走。", "下回过马路得多看两眼。"]
const BUMP_LINES := ["哎，看着点路！", "撞到人了！", "跑慢点！"]
const UP_LINES := ["我的腰……", "没事没事，还能走。", "你等着，我记住你了！", "眼镜呢，我眼镜呢？"]
const HIT_LINES := ["哎哟！", "你撞到我了！", "我记住你车牌了！"]

class Npc:
	var id := 0
	var kind := ""
	var title := ""
	var pos := Vector3.ZERO
	var home := Vector3.ZERO
	var yaw := 0.0
	var home_yaw := 0.0
	var anim := 0
	var rest := 0                     ## 不动时的动作
	var moves := false
	var path := PackedInt64Array()
	var leg := 0
	var side := 0.0
	var speed := 1.35
	var wait := 0.0
	var crossing := false
	var push := Vector3.ZERO
	var push_t := 0.0
	var push_anim := 0
	var face_t := 0.0
	var say_cd := 0.0
	var dodge_cd := 0.0
	var lines: Array = []
	var track := Track.new()
	var ava: Avatar
	var bubble := ""
	var bubble_t := 0.0
	var shown := -1
	var near := true
	var stand := ""                   ## 站着不动时的动作
	var sit := ""
	var look := Vector3.INF
	var lane: Traffic.Lane            ## 骑车的人沿它走；走路的人为空
	var s := 0.0
	var speed_now := 0.0
	var gap := 99.0
	var gap_v := 0.0                  ## 前面那个沿我方向的速度
	var lat := 0.0                    ## 骑车的人离自己那条线偏了多少，左为正
	var lat_t := 0.0                  ## 想偏到哪
	var lat_v := 0.0
	var by_cars: Array[Car] = []      ## 身边有哪些车、哪些人，隔二十步更新一次
	var by_folk: Array[Npc] = []
	var by_t := -99
	var stuck := 0.0                  ## 停着动不了多久
	var wait_red := false
	var body: AnimatableBody3D        ## 骑车的人的实体，玩家走不穿
	var off := Vector3.ZERO           ## 被撞开后偏离路线多少，慢慢骑回去
	var bike: Node3D
	var tilt := 0.0
	var last_yaw := 0.0
	var hp := 100.0
	var down_t := 0.0                 ## 倒在地上还有多久爬起来
	var flee_t := 0.0
	var mad_t := 0.0                  ## 还手
	var mad: Player
	var swing_t := 0.0
	var air := false                  ## 被撞起来了，还没落地
	var sore := 0.0                   ## 落地后还要坐着揉多久
	var hit_car: Car                  ## 谁撞的
	var hood_t := 0.0                 ## 趴在车头上还有多久
	var pre_t := 0.0                    ## 刚被撞：本机先算这么久，再跟房主的位置
	var pre_p := Vector3.ZERO
	var pre_v := Vector3.ZERO
	var hood_side := 1.0
	var how := ""                     ## 这次是怎么被撞的，测试和音效用
	var job := ""                     ## 围上来帮忙、拍照、数落司机
	var job_t := 0.0
	var job_at := Vector3.ZERO
	var job_for: Npc
	var job_car: Car

var w: World
var list: Array[Npc] = []
var graph := AStar2D.new()
var nodes := MapData.walk_nodes()
var edge_kind := {}
var edge_w := {}
var rs := RandomNumberGenerator.new()
var dodged := 0
var ray := PhysicsRayQueryParameters3D.new()

func setup(world: World) -> void:
	w = world
	rs.seed = 7788
	Avatar._bag.clear()                                    # 每台机器抽到同样的外貌
	ray.collision_mask = 1
	for i in nodes.size():
		graph.add_point(i, nodes[i])
	for e: Array in MapData.walk_edges():
		graph.connect_points(e[0], e[1])
		edge_kind[_ek(e[0], e[1])] = e[2]
		edge_w[_ek(e[0], e[1])] = e[3]
	# 固定的人
	_fixed("guard", "门卫老马", MapData.at(60.6, -245.2), PI * 0.5, IDLE, "guard")
	_fixed("guard", "门卫老赵", MapData.at(-291.4, 32.4), PI * 0.5, IDLE, "guard")
	_fixed("board", "社团同学", MapData.BOARD + Vector3(3.0, 0, 0.3), 0.35, TALK)
	_fixed("cook", "打饭师傅", MapData.COUNTER + Vector3(0.4, 0, 2.35), 0.0, IDLE, "cook")
	_fixed("guard", "门卫老孙", MapData.at(-642.0, -209.6), -PI * 0.5, IDLE, "guard").lines = ["这是西区北门，往里走就是图书馆。", "校内慢点开，学生多。", "去食堂？进门顺着路往西。"]
	_fixed("guard", "门卫老周", MapData.at(-349.6, 26.4), -PI * 0.5, IDLE, "guard").lines = ["这是西区东门，顺着励学路往里走。", "对面就是中校区。", "三教还在里头，走过也西湖就到。"]
	_fixed("mechanic", "车行伙计", MapData.RESPRAY + Vector3(4.0, 0, 1.6), PI * 0.8, IDLE, "worker")
	_fixed("kiosk", "小卖部阿姨", MapData.at(MapData.logic.poi.kiosk[0][0] + 1.9, MapData.logic.poi.kiosk[0][1] + 1.9), PI, IDLE, "aunt")
	for d: Array in MapData.FOLK:
		var q := _fixed("drop", d[2], d[0], d[1], IDLE, d[4])
		q.lines = d[3]
	# 楼里的人
	for l: Dictionary in MapData.logic.lifts:
		if String(l.n).contains("2号") or String(l.n).contains("4号") or String(l.n).contains("6号"):
			_fixed("warden", "宿管阿姨" if not String(l.n).contains("4号") else "宿管大叔", Vector3(l.x - 2.6, l.s[-3][1], l.z), float(l.yaw) + PI, IDLE, "aunt" if not String(l.n).contains("4号") else "elder")
	for s: Array in MapData.logic.spots:
		if s[0] == "express":
			_fixed("express", "驿站老板", Vector3(s[1] + 1.2, s[2], s[3] - 1.9), PI, IDLE, "worker")
		elif s[0] == "ball" and rs.randf() < 0.6:
			_fixed("player", "打球的同学", Vector3(s[1] + 0.8, s[2], s[3] + 3.4), s[4], IDLE, "jog")
	var st := 0
	for i in MapData.logic.sits.size():
		var q: Array = MapData.logic.sits[i]
		if q[0] in ["wtable", "desk2"] and i % 41 == 7 and st < 9:
			st += 1
			_fixed("study", "自习的同学", Vector3(q[1], q[2], q[3]), q[4], SIT)
	for i in 6:
		_fixed("dance", "跳舞的阿姨", MapData.at(-42.5 + (i % 3) * 2.2, 72.0 + floorf(i / 3.0) * 2.4), 0.0, DANCE, "aunt")
	# 聊天的人站在公告栏、宿舍区、店门口
	for q: Array in [[-24.0, 60.0, 0.7], [-52.0, -24.0, 2.0], [58.0, -232.0, 1.1], [-296.0, 48.0, 0.2], [-218.0, 46.0, 2.6], [96.0, 40.0, 0.4], [-150.0, 46.0, 1.7]]:
		var c := MapData.near_walk(Vector2(q[0], q[1]))
		var u := Vector2(-sin(q[2]), -cos(q[2])) * 0.55
		_fixed("pair", "聊天的人", MapData.at(c.x - u.x, c.y - u.y), q[2], TALK)
		_fixed("pair", "聊天的人", MapData.at(c.x + u.x, c.y + u.y), q[2] + PI, TALK)
	for i in MapData.logic.bus.size():
		var q: Array = MapData.logic.bus[i]
		var f := Vector2(q[2], q[3])
		for k in 1 + i % 2:
			var c: Vector2 = Vector2(q[0], q[1]) + f * 0.75 + Vector2(-f.y, f.x) * (-1.4 + 2.1 * k)
			_fixed("bus", "等车的人", MapData.at(c.x, c.y), atan2(-f.x, -f.y) + rs.randf_range(-0.5, 0.5), IDLE)
	var y := MapData.COUNTER.y
	for q: Array in [[-7.44, 0.1], [-7.2, -1.1], [7.5, 0.0], [0.5, -1.4]]:
		_fixed("queue", "排队的同学", MapData.COUNTER + Vector3(q[0], 0, q[1]), PI, IDLE)
	for i in 9:
		var t: Array = MapData.logic.seats[(i * 5 + 2) % MapData.logic.seats.size()]
		var sd := 1.0 if i % 2 else -1.0
		_fixed("queue", "吃饭的同学", Vector3(t[0] + 0.36 * (1.0 if i % 3 else -1.0), y, t[1] + 0.68 * sd), 0.0 if sd > 0.0 else PI, SIT_TALK if i % 3 == 0 else SIT)
	for q: Array in [[-46.0, 56.0, -PI * 0.5], [-20.5, 55.0, PI * 0.5], [-20.5, 66.0, PI * 0.5], [-24.0, -20.0, -PI * 0.5]]:
		_fixed("pair", "歇脚的人", MapData.at(q[0], q[1]), q[2], SIT)
	# 走动的人
	for i in 36:
		var jog := i % 9 == 4
		var n := _new("walker", "夜跑的同学" if jog else "路人", Vector3.ZERO, "jog" if jog else ("elder" if i % 12 == 7 else ("boss" if i % 12 == 10 else "")))
		n.moves = true
		n.speed = rs.randf_range(0.95, 1.5) if not jog else 3.2
		n.side = rs.randf_range(-0.5, 0.5)
		_place_walker(n, rs.randi() % nodes.size())

	# 骑电动车的人
	w.traffic.load_rides()
	for i in RIDERS:
		var n := _new("rider", "骑车的人", Vector3.ZERO, ["courier", "", "courier", "aunt", "", "worker", ""][i % 7])
		n.moves = true
		n.speed = rs.randf_range(4.6, 6.8)
		n.lane = w.traffic.rides[i % w.traffic.rides.size()]
		n.s = (float(i / 2) + rs.randf_range(0.1, 0.9)) / ceilf(RIDERS / 2.0) * n.lane.n
		_on_lane(n)
		if n.ava:
			var hue := rs.randf()
			_mount(n, i % 7 in [0, 2], hue)
		else:
			rs.randf()
		_solid(n)
	_add_patrol()

const RIDER_LAYER := 32
## 骑车的人是实的：玩家走路、骑车都穿不过去。车不靠它，撞没撞上另算
func _solid(n: Npc) -> void:
	n.body = AnimatableBody3D.new()
	n.body.sync_to_physics = false
	n.body.collision_layer = RIDER_LAYER
	n.body.collision_mask = 0
	var c := CollisionShape3D.new()
	c.shape = BoxShape3D.new()
	c.shape.size = Vector3(0.46, 1.5, 1.7)
	c.position.y = 0.80
	n.body.add_child(c)
	add_child(n.body)

## 每步把实体挪到画面里的位置。倒在地上时放平，不挡人
func _physics_process(_dt: float) -> void:
	for n in list:
		if n.body:
			var flat: bool = n.anim in [FLY, SITH, FALL] if w.host else roundi(float(n.track.data[0])) in [FLY, SITH, FALL] if n.track.data.size() > 0 else false
			n.body.global_transform = Transform3D(Basis(Vector3.UP, n.yaw if w.host else n.track.yaw), n.pos + Vector3(0, -3.0 if flat else 0.0, 0))

## 出了事赶过来的保安。平时在校园里巡逻
var patrol: Npc

func _add_patrol() -> void:
	patrol = _new("guard", "巡逻的保安", Vector3.ZERO, "guard")
	patrol.moves = true
	patrol.speed = 1.3
	patrol.lines = ["校内限速二十，慢点开。", "晚上早点回宿舍。", "车别停路口。"]
	_place_walker(patrol, rs.randi() % nodes.size())

## 给骑车的人配上车和头盔
## 围着伤者的人互相记着对方，离场时解开，不然这几个人释放不掉
func _exit_tree() -> void:
	for n in list:
		n.job_for = null
		n.by_cars.clear()
		n.by_folk.clear()

func _mount(n: Npc, courier: bool, hue: float) -> void:
	var c: Color = Color(0.90, 0.55, 0.03) if courier else BIKES[int(hue * BIKES.size()) % BIKES.size()]
	n.bike = ride_mesh(c, courier)
	add_child(n.bike)
	n.ava.helmet(c if courier else Color.from_hsv(fmod(hue * 7.0, 1.0), 0.5, 0.8))

## 带颜色的一辆车。用一个实例的 MultiMesh，材质就能和停着的车共用
static func ride_mesh(c: Color, courier: bool) -> Node3D:
	var root := Node3D.new()
	for part: String in ["near", "box" if courier else "tail"]:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = Props.ebike(part)
		mm.instance_count = 1
		mm.set_instance_transform(0, Transform3D())
		mm.set_instance_color(0, c)
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		root.add_child(mi)
	return root

func _on_lane(n: Npc) -> void:
	var p := n.lane.at(n.s)
	var t := (n.lane.at(n.s + 0.6) - n.lane.at(n.s - 0.6)).normalized()
	p += Vector2(t.y, -t.x) * n.lat
	n.pos = Vector3(p.x, MapData.H(p.x, p.y), p.y) + n.off
	var turn := atan2(n.lat_v, maxf(1.0, n.speed_now)) if n.speed_now > 0.2 else 0.0      # 往旁边绕时车头跟着偏
	n.yaw = atan2(-t.x, -t.y) + clampf(turn, -0.6, 0.6)

## 身边的车和人。全图的车和人每步都查一遍太费
func _around_me(n: Npc) -> void:
	if w.tick - n.by_t < 20 and w.tick >= n.by_t:
		return
	n.by_t = w.tick
	n.by_cars.clear()
	n.by_folk.clear()
	var far := 34.0 if n.lane else 17.0
	for c in w.cars:
		if absf(c.global_position.x - n.pos.x) < far and absf(c.global_position.z - n.pos.z) < far:
			n.by_cars.append(c)
	far = 26.0 if n.lane else 8.0
	for q in list:
		if q != n and (n.lane or q.lane) and absf(q.pos.x - n.pos.x) < far and absf(q.pos.z - n.pos.z) < far:
			n.by_folk.append(q)

const RIDE_HL := 0.95                  ## 电动车连人半长
const RIDE_HW := 0.38                  ## 半宽，算上胳膊和后视镜

## 骑车的人周围 reach 米内会挡路的：[平面位置, 朝向, 半长, 半宽, 平面速度]
func _ride_near(n: Npc, reach: float) -> Array:
	_around_me(n)
	var out := []
	var me := Vector2(n.pos.x, n.pos.z)
	for c in n.by_cars:
		var p := Vector2(c.global_position.x, c.global_position.z)
		if absf(p.x - me.x) < reach + 6.0 and absf(p.y - me.y) < reach + 6.0 and absf(c.global_position.y - n.pos.y) < 2.5:
			var f := c.forward()
			out.append([p, Vector2(f.x, f.z), float(c.spec.len) * 0.5, float(c.spec.w) * 0.5, Vector2(c.vel.x, c.vel.z)])
	for i: int in w.props.live:                                      # 撞倒的灯杆、被撞离车位的车
		var l: Dictionary = w.props.live[i]
		if l.body == null and w.props.st[i] != Knock.LEFT:
			continue
		var x: Transform3D = l.body.global_transform if l.body else l.xf
		var p := Vector2(x.origin.x, x.origin.z)
		if absf(p.x - me.x) > reach + 5.0 or absf(p.y - me.y) > reach + 5.0 or absf(x.origin.y - n.pos.y) > 2.5:
			continue
		var h: Vector3 = w.props.half(i)
		var ctr := x * Vector3(0, float(w.props.kin(i)[1]), 0)
		var ax := [Vector2(x.basis.x.x, x.basis.x.z) * h.x, Vector2(x.basis.y.x, x.basis.y.z) * h.y, Vector2(x.basis.z.x, x.basis.z.z) * h.z]
		ax.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.length_squared() > b.length_squared())
		var u: Vector2 = ax[0].normalized() if ax[0].length() > 0.01 else Vector2(0, 1)
		var v: Vector3 = l.body.linear_velocity if l.body and not l.body.sleeping else Vector3.ZERO
		out.append([Vector2(ctr.x, ctr.z), u, ax[0].length(), absf(ax[1].cross(u)) + absf(ax[2].cross(u)), Vector2(v.x, v.z)])
	for p: Player in w.players.values():
		var q := Vector2(p.global_position.x, p.global_position.z)
		if p.car < 0 and absf(p.global_position.y - n.pos.y) < 2.0 and q.distance_squared_to(me) < reach * reach:
			var f := Vector2(-sin(p.yaw), -cos(p.yaw))
			out.append([q, f, 0.9 if p.ride >= 0 else 0.28, 0.28, Vector2(p.vel.x, p.vel.z)])
	for q in n.by_folk:
		var d := Vector2(q.pos.x, q.pos.z)
		if q != n and d.distance_squared_to(me) < reach * reach and absf(q.pos.y - n.pos.y) < 2.0:
			var f := Vector2(-sin(q.yaw), -cos(q.yaw))
			var lying := q.lane != null and q.anim in [FLY, SITH, FALL]
			out.append([d, f, (0.95 if q.lane else 0.28), (1.4 if lying else 0.35 if q.lane else 0.28), f * q.speed_now if q.lane else Vector2.ZERO])
	return out

## 点 p 离这个障碍的边有多近（负的是在里面）。dir 是自己的朝向：横着的时候要多留半个车长
static func _edge(o: Array, p: Vector2) -> float:
	var r: Vector2 = p - o[0]
	var u: Vector2 = o[1]
	var a := absf(r.dot(u)) - float(o[2])
	var b := absf(r.cross(u)) - float(o[3])
	return Vector2(maxf(a, 0.0), maxf(b, 0.0)).length() + minf(0.0, maxf(a, b))

var _probe: SphereShape3D
var _pq: PhysicsShapeQueryParameters3D

## 横移到 lat 再往前骑，多远会碰到东西：[净距, 那东西沿我方向的速度]
func _ride_scan(n: Npc, near: Array, lat: float, reach: float, solid: bool) -> Array:
	if _probe == null:
		_probe = SphereShape3D.new()
		_probe.radius = 0.34
		_pq = PhysicsShapeQueryParameters3D.new()
		_pq.shape = _probe
		_pq.collision_mask = 1 | Knock.LAYER
	var sp := get_world_3d().direct_space_state
	var here := Vector2(n.pos.x, n.pos.z)
	var k := RIDE_HL
	while k < reach:
		var s := n.s + k / Traffic.STEP
		var p := n.lane.at(s)
		var t := (n.lane.at(s + 0.5) - n.lane.at(s - 0.5)).normalized()
		p += Vector2(t.y, -t.x) * lerpf(n.lat, lat, clampf((k - 0.3) / maxf(1.6, absf(lat - n.lat) * 1.5), 0.0, 1.0)) + Vector2(n.off.x, n.off.z)
		for o: Array in near:
			var e := _edge(o, p)
			if e < RIDE_HW and (e < _edge(o, here) - 0.02 or e < 0.0):      # 已经挨着的，只要是在离开它就不算挡
				return [maxf(0.0, k - RIDE_HL), (o[4] as Vector2).dot(t)]
		if solid:
			_pq.transform = Transform3D(Basis(), Vector3(p.x, MapData.H(p.x, p.y) + 0.92, p.y))
			if not sp.intersect_shape(_pq, 1).is_empty():
				return [maxf(0.0, k - RIDE_HL), 0.0]
		k += 0.6
	return [99.0, 0.0]

## 往左绕之前看一眼身后有没有车正开过来
func _ride_clear_behind(n: Npc, near: Array, lat: float) -> bool:
	if lat - n.lat < 0.5:
		return true
	var t := (n.lane.at(n.s + 0.5) - n.lane.at(n.s - 0.5)).normalized()
	var ln := Vector2(t.y, -t.x)
	for o: Array in near:
		var r: Vector2 = o[0] - Vector2(n.pos.x, n.pos.z)
		var v := (o[4] as Vector2).dot(t)
		var u := r.dot(ln)
		if v > n.speed_now + 0.5 and r.dot(t) < 1.5 and r.dot(t) > -(float(o[2]) + 2.0 + (v - n.speed_now) * 2.2) and u > -1.0 and u < lat - n.lat + float(o[3]) + 0.8:
			return false
	return true

## 骑车的人往前看：前面空不空，要不要绕
func _ride_look(n: Npc) -> void:
	var solid := n.near
	var reach := 5.0 + n.speed_now * 1.9
	var near := _ride_near(n, reach + 3.0)
	var h := _ride_scan(n, near, n.lat_t, reach, solid)
	n.gap = h[0]
	n.gap_v = maxf(0.0, h[1])
	if n.gap > 90.0:
		if n.lat_t != 0.0 and _ride_scan(n, near, 0.0, reach + 2.0, solid)[0] > 90.0:      # 绕过去了，回到路边
			n.lat_t = 0.0
		return
	if n.gap_v > 1.5 or n.gap > 9.0 or n.wait_red and n.stuck < 6.0:                      # 前面的在往前走就跟着；等红灯的先排队
		return
	var best := INF
	var pick := n.lat_t
	for i in range(-3, 7 if n.stuck < 5.0 else 8):
		var lat := i * 0.5
		var c := absf(lat - n.lat) + absf(lat) * 0.4 + (0.6 if lat < 0.0 else 0.0)
		if c >= best or absf(lat - n.lat_t) < 0.1:
			continue
		if _ride_scan(n, near, lat, minf(reach, n.gap + 7.0) if n.stuck > 1.5 else reach + 1.0, solid)[0] > 90.0 and _ride_clear_behind(n, near, lat):
			best = c
			pick = lat
	if best < INF:
		n.lat_t = pick
		n.gap = 99.0

## 房主这边的碰撞：车撞上来、人跑过来、滑着的车
func _ride_hit(n: Npc) -> bool:
	_around_me(n)
	for c in n.by_cars:
		var r := n.pos - c.global_position
		if absf(r.x) > 9.0 or absf(r.z) > 9.0 or absf(r.y) > 1.5:
			continue
		var f := c.forward()
		var rt := Vector3(-f.z, 0, f.x)
		var al := r.dot(f)
		var la := r.dot(rt)
		var me := Vector3(-sin(n.yaw), 0, -cos(n.yaw))
		var hl: float = c.spec.len * 0.5 + 0.30 + 0.60 * absf(me.dot(f))
		var hw: float = c.spec.w * 0.5 + 0.22 + 0.60 * absf(me.dot(rt))
		if c.ai:
			hw -= 0.15
		if absf(al) >= hl or absf(la) >= hw:
			continue
		var v := Vector3(c.vel.x, 0, c.vel.z)
		var a := v.length()
		var toward := v.dot(r)
		if a >= 2.2 and toward > 0.0 and (not c.ai or absf(al) > c.spec.len * 0.5 - 0.6 or a > 3.0):
			n.push = v * minf(1.0, 8.0 / maxf(8.0, a * 0.6)) * 0.6 + rt * signf(la) * 2.4
			n.push_t = 0.7
			n.how = "rider_fly" if a > 6.0 else "rider_tip"          # 重的连人带车飞开，轻的歪倒
			n.wait = 6.5 + randf() * 3.0 if a > 6.0 else 3.2
			n.speed_now = 0.0
			_event(n, c, a)
			if a > 6.0:
				_crowd_round(n, c)
			say(n, RIDE_LINES[randi() % RIDE_LINES.size()])
			c.shove(-v * 0.15)
			return true
		# 慢慢顶过来、或者停在身上：把人和车推到外面，不叠在一起
		var ox := hw - absf(la)
		var oz := hl - absf(al)
		var out := rt * signf(la) * ox if ox < oz else f * signf(al) * oz
		n.off += _free_move(n, out.limit_length(0.12))
		n.speed_now = minf(n.speed_now, 0.8)
	for q in n.by_folk:                                                   # 两个骑车的叠在一起了（被撞过来的）：编号大的让开
		if q.lane and q.id < n.id and absf(q.pos.x - n.pos.x) < 2.0 and absf(q.pos.z - n.pos.z) < 2.0 and not q.anim in [FLY, SITH, FALL]:
			var f := Vector3(-sin(q.yaw), 0, -cos(q.yaw))
			var rt := Vector3(-f.z, 0, f.x)
			var d := n.pos - q.pos
			if absf(d.dot(f)) < 1.7 and absf(d.dot(rt)) < 0.62:
				var side := rt * (1.0 if d.dot(rt) >= 0.0 else -1.0)
				var away := f * (1.0 if d.dot(f) >= 0.0 else -1.0)
				for u: Vector3 in [side, away, -side]:                    # 让开时别又蹭进旁边别的车和人里
					var m := _free_move(n, u * 0.03)
					var was := n.pos
					n.pos += m
					var bad := m == Vector3.ZERO or _ride_into(n, was, n.yaw)
					n.pos = was
					if not bad:
						n.off += m
						break
	for q: Array in w.props.loose_cars():
		var x: Transform3D = q[1]
		var v: Vector3 = q[2]
		v.y = 0.0
		var p := x.affine_inverse() * n.pos
		if v.length() > 1.5 and absf(p.y) < 1.5 and absf(p.x) < 1.35 and absf(p.z) < 2.75 and v.dot(n.pos - x.origin) > 0.0:
			n.push = v * 0.7
			n.push_t = 0.5
			n.how = "rider_tip"
			n.wait = 3.2
			n.speed_now = 0.0
			say(n, RIDE_LINES[randi() % RIDE_LINES.size()])
			return true
	for p: Player in w.players.values():                              # 有人猛地蹿到车前：撞上了，两边都踉跄一下
		if p.car >= 0 or p.hurt_t > 0.0 or p.down_t > 0.0 or p.act != 0:
			continue
		var r := p.global_position - n.pos
		var f := Vector3(-sin(n.yaw), 0, -cos(n.yaw))
		if absf(r.y) < 1.2 and r.dot(f) > 0.0 and r.dot(f) < 1.35 and absf(r.cross(f).y) < 0.6 and n.speed_now > 2.6:
			p.kick = f * minf(4.5, n.speed_now)
			p.hurt_t = 0.5
			n.push = -f * 0.6
			n.push_t = 0.3
			n.how = "rider_tip"
			n.wait = 3.2
			n.speed_now = 0.0
			w.hurt(p, 4.0)
			Net.event("bump", [p.global_position, 2.0, p.slot])
			say(n, RIDE_LINES[randi() % RIDE_LINES.size()])
			return true
	return false

func _ride(n: Npc, dt: float) -> void:
	if not n.anim in [FLY, SITH, FALL] and _ride_hit(n):
		return
	if n.wait > 0.0:
		n.wait -= dt
		n.speed_now = 0.0
		n.lat_v = 0.0
		n.anim = (FLY if n.wait > 4.2 else (SITH if n.wait > 1.2 else RIDE)) if n.how == "rider_fly" else (FALL if n.wait > 1.4 else RIDE)
		return
	if (w.tick + n.id * 5) % (8 if n.gap > 90.0 else 6) < 2 or not n.near:
		_ride_look(n)
	var v := n.speed_now
	var vt := minf(n.speed, n.lane.vmax[posmod(floori(n.s) + 1, n.lane.n)] * 0.8)
	n.wait_red = false
	for st: Array in n.lane.stops:
		var ahead := fposmod(float(st[0]) - n.s, n.lane.n) * Traffic.STEP - 1.4
		if ahead > -1.0 and ahead < 25.0 and MapData.signal_state(w.clock, st[1], st[2]) >= (1 if ahead > v * v / 7.0 else 2):
			vt = minf(vt, sqrt(2.0 * 2.2 * maxf(0.0, ahead)))
			n.wait_red = true
	if n.gap < 30.0:
		vt = minf(vt, sqrt(n.gap_v * n.gap_v * 0.85 + 2.0 * 2.4 * maxf(0.0, n.gap - 0.7)))
	if absf(n.lat - n.lat_t) > 0.3:
		vt = minf(vt, 2.6)
	if vt < 0.25:
		vt = 0.0
	n.speed_now = move_toward(v, vt, (1.5 if vt > v else 5.5) * dt)
	n.stuck = n.stuck + dt if n.speed_now < 0.3 and not n.wait_red else maxf(0.0, n.stuck - dt * 2.0)
	var s0 := n.s
	var l0 := n.lat
	var o0 := n.off
	var p0 := n.pos
	var y0 := n.yaw
	n.s = fposmod(n.s + n.speed_now * dt / Traffic.STEP, float(n.lane.n))
	n.lat = move_toward(n.lat, n.lat_t, minf(1.6, n.speed_now * 0.75) * dt)
	n.lat_v = (n.lat - l0) / dt
	n.off = n.off.move_toward(Vector3.ZERO, n.speed_now * 0.35 * dt)
	n.anim = RIDE
	_on_lane(n)
	if n.near and n.speed_now > 0.0 and _ride_into(n, p0, y0):           # 最后一道：这一步会钻进别的东西里，就不走这一步
		n.s = s0
		n.lat = l0
		n.off = o0
		n.lat_v = 0.0
		n.speed_now = 0.0
		n.gap = 0.0
		_on_lane(n)
		held_back += 1
	if (w.tick + n.id * 7) % 90 < 2:
		_ride_along(n)
	elif n.stuck > 18.0:                                              # 实在过不去，没人看着的时候换个地方
		n.stuck = 10.0
		if w.props.unseen(n.pos):
			_ride_along(n, true)

var held_back := 0                     ## 最后一道拦下来多少次，给测试看

## 车身前中后三个点，有没有比刚才更钻进哪样东西里
func _ride_into(n: Npc, was: Vector3, yaw0: float) -> bool:
	var f := Vector2(-sin(n.yaw), -cos(n.yaw))
	var g := Vector2(-sin(yaw0), -cos(yaw0))
	var a := Vector2(was.x, was.z)
	var b := Vector2(n.pos.x, n.pos.z)
	for o: Array in _ride_near(n, 5.0):
		if (o[0] as Vector2).distance_to(b) > float(o[2]) + 2.5:
			continue
		for k: float in [RIDE_HL - 0.2, 0.0, -0.6]:
			var e := _edge(o, b + f * k)
			if e < 0.24 and e < _edge(o, a + g * k) - 0.0002:
				return true
	return false

## 离所有玩家都远了就换到附近的路上
func _ride_along(n: Npc, force := false) -> void:
	var c: Player = null
	for p: Player in w.players.values():
		if not force and p.global_position.distance_to(n.pos) < 190.0:
			return
		if c == null or randf() < 0.4:
			c = p
	for t in 16:
		var s := randf() * n.lane.n
		var q := n.lane.at(s)
		var ok := c != null and Vector2(c.global_position.x, c.global_position.z).distance_to(q) < 180.0
		for p: Player in w.players.values():
			var r := q - Vector2(p.global_position.x, p.global_position.z)
			ok = ok and r.length() > (140.0 if r.normalized().dot(Vector2(-sin(p.yaw), -cos(p.yaw))) > 0.35 else 70.0)
		for o in list:                                                # 别落在另一个骑车的人身上
			if o != n and o.lane and Vector2(o.pos.x, o.pos.z).distance_squared_to(q) < 36.0:
				ok = false
				break
		if ok:
			n.s = s
			n.speed_now = 0.0
			n.off = Vector3.ZERO
			n.lat = 0.0
			n.lat_t = 0.0
			n.stuck = 0.0
			n.by_t = -99
			_on_lane(n)
			return

func _place_walker(n: Npc, a: int) -> void:
	n.path = graph.get_id_path(a, _goal(a))
	n.leg = 0
	n.crossing = false
	n.wait = 0.0
	if n.path.size() > 1:
		var k: int = edge_kind.get(_ek(n.path[0], n.path[1]), -1)
		var p := nodes[n.path[0]].lerp(nodes[n.path[1]], rs.randf() if k == -1 else 0.0)
		n.pos = MapData.at(p.x, p.y)

## 离所有玩家都远的路人换到某个玩家附近的街上，人才不会稀稀拉拉
func _follow_crowd(n: Npc) -> void:
	var ps := w.players.values()
	if ps.is_empty():
		return
	for p: Player in ps:
		if p.global_position.distance_squared_to(n.pos) < 135.0 * 135.0:
			return
	var c: Player = ps[randi() % ps.size()]
	var at := Vector2(c.global_position.x, c.global_position.z)
	for t in 60:
		var a := randi() % nodes.size()
		var d := nodes[a].distance_to(at)
		if d > 62.0 and d < 125.0:
			for p: Player in ps:
				if Vector2(p.global_position.x, p.global_position.z).distance_to(nodes[a]) < 60.0:
					return
			_place_walker(n, a)
			return

func _new(kind: String, title: String, p: Vector3, look := "") -> Npc:
	var n := Npc.new()
	n.id = list.size()
	n.kind = kind
	n.title = title
	n.pos = p
	list.append(n)
	var of := Avatar.rand_outfit(rs, look)
	var sm := rs.randf_range(0.0, 0.7)
	n.stand = "Work" if kind == "cook" else ("Idle2" if kind in ["guard", "board", "drop"] else STANDS[n.id % STANDS.size()])
	n.sit = SITS[n.id % SITS.size()]
	if DisplayServer.get_name() != "headless":
		n.ava = Avatar.new()
		add_child(n.ava)
		n.ava.setup(of)
		n.ava.smile = sm if kind != "guard" else 0.0
		if kind == "walker" and n.id % 4 == 1:
			n.ava.gait = "Phone"
		elif kind == "walker" and n.id % 11 == 2:
			n.ava.gait = "Call"
	return n

func _fixed(kind: String, title: String, p: Vector3, yaw: float, rest: int, look := "") -> Npc:
	var n := _new(kind, title, p, look)
	n.home = n.pos
	n.yaw = yaw
	n.home_yaw = yaw
	n.rest = rest
	n.anim = rest
	return n

func _ek(a: int, b: int) -> Vector2i:
	return Vector2i(mini(a, b), maxi(a, b))

func _goal(from: int) -> int:
	for k in 8:
		var g := rs.randi() % nodes.size()
		if nodes[g].distance_to(nodes[from]) > 60.0:
			return g
	return (from + 11) % nodes.size()

func say(n: Npc, t: String) -> void:
	if n.say_cd > 0.0:
		return
	n.say_cd = 2.5
	Net.event("say", [n.id, t])

## 挨了一下。k 0 拳 1 推
func strike(n: Npc, from: Vector3, dmg: float, k: int, by: Player) -> void:
	var d := n.pos - from
	d.y = 0.0
	d = d.normalized()
	n.say_cd = 0.0
	if n.lane:                                          # 骑车的被推下来
		n.push = d * 2.6
		n.push_t = 0.6
		n.wait = 3.4
		say(n, RIDE_LINES[randi() % RIDE_LINES.size()])
		return
	n.hp -= dmg
	say(n, HURT_LINES[randi() % HURT_LINES.size()])
	if n.rest == SIT or n.rest == SIT_TALK or n.kind == "cook":
		return
	n.yaw = atan2(d.x, d.z)
	if n.hp <= 0.0:
		knock(n, d * 2.2, 6.5)
	else:
		n.push = d * (4.4 if k == 1 else 1.8)
		n.push_t = 0.42
		n.push_anim = HEAD if k == 0 and randf() < 0.5 else HIT
	if n.kind == "guard" or n.kind == "walker" and n.id % 3 == 0 and n.hp > 30.0:
		n.mad = by
		n.mad_t = 4.0
	elif n.moves:
		scare(n, from)
	for q in list:                                      # 旁边的人躲开或者劝架
		if q != n and q.lane == null and q.down_t <= 0.0 and q.pos.distance_to(from) < 9.0:
			if q.moves and randf() < 0.6:
				scare(q, from)
			elif q.say_cd <= 0.0 and randf() < 0.4:
				q.face_t = 2.5
				if q.rest == IDLE:
					q.yaw = atan2(q.pos.x - from.x, q.pos.z - from.z)
				say(q, WATCH_LINES[randi() % WATCH_LINES.size()])

func knock(n: Npc, v: Vector3, sec: float) -> void:
	n.air = false
	n.sore = 0.0
	n.hood_t = 0.0
	n.how = "knock"
	n.job = ""
	n.push = v
	n.push_t = 0.0
	n.down_t = sec
	n.mad_t = 0.0
	n.flee_t = 0.0

## 沿人行道往远处跑一阵
func scare(n: Npc, from: Vector3) -> void:
	n.flee_t = 6.0
	n.wait = 0.0
	n.face_t = 0.0
	n.crossing = false
	var a := graph.get_closest_point(Vector2(n.pos.x, n.pos.z))
	var bd := -1.0
	for i in 6:
		var pth := graph.get_id_path(a, _goal(a))
		var d := nodes[pth[mini(2, pth.size() - 1)]].distance_to(Vector2(from.x, from.z))
		if d > bd:
			bd = d
			n.path = pth
	n.leg = 0

func talk(p: Player, id: int) -> void:
	var n := list[id]
	if n.push_t > 0.0:
		return
	if n.kind != "dance" and n.rest != SIT and n.rest != SIT_TALK:
		var d := p.global_position - n.pos
		n.yaw = atan2(-d.x, -d.z)
	n.face_t = 4.0
	var lines: Array = n.lines if not n.lines.is_empty() else TALK_LINES[n.kind]
	n.say_cd = 0.0
	say(n, lines[randi() % lines.size()])

var movers: Array[Car] = []          ## 这一步里正在动的车
var off := false                      ## 竞速规则里关掉了路人

## 竞速：全体收起来或放回来。收起来时挪到五公里外，别处按距离算的都不会碰到
func set_off(x: bool) -> void:
	if x == off:
		return
	off = x
	for n in list:
		n.pos.x += 5000.0 if x else -5000.0
		n.track.clear()
		if n.ava:
			n.ava.visible = not x
		if n.bike:
			n.bike.visible = not x

## 竞速：发车区里过街的人和骑车的换到别处
func clear_zone(pts: Array[Vector3], rad: float) -> void:
	if off:
		return
	for n in list:
		if not n.moves and n.lane == null:
			continue
		for p in pts:
			if absf(n.pos.x - p.x) < rad and absf(n.pos.z - p.z) < rad:
				if n.lane == null and MapData.kind_at(n.pos.x, n.pos.z) != MapData.ROAD and n.job == "":
					n.wait = maxf(n.wait, 1.5)                 # 在人行道上的，先别过马路
					break
				if n.lane:
					n.s = fposmod(n.s + n.lane.n * 0.37, float(n.lane.n))
					_on_lane(n)
				else:
					n.job = ""
					n.down_t = 0.0
					n.sore = 0.0
					for t in 12:
						var a := randi() % nodes.size()
						if pts.all(func(q: Vector3) -> bool: return nodes[a].distance_to(Vector2(q.x, q.z)) > rad * 2.5):
							_place_walker(n, a)
							break
				break

func tick(dt: float) -> void:
	if off:
		return
	if w.tick % 30 == 0:
		_who_is_near()
	movers.clear()
	for c in w.cars:
		if absf(c.speed()) >= 2.2:
			movers.append(c)
	for i in list.size():
		var n := list[i]
		var every := 2 if n.near else 8                    # 没人看得清的地方少算几次
		if (i + w.tick) % every == 0:
			_think(n, dt * every)
	if w.tick % 3 == 0:
		for n in list:
			n.track.push(w.clock, n.pos, n.yaw, [n.anim])

func _who_is_near() -> void:
	for n in list:
		n.near = false
		for p: Player in w.players.values():
			if p.global_position.distance_squared_to(n.pos) < 80.0 * 80.0:
				n.near = true
				break

func _think(n: Npc, dt: float) -> void:
	n.say_cd = maxf(0.0, n.say_cd - dt)
	n.dodge_cd = maxf(0.0, n.dodge_cd - dt)
	n.flee_t = maxf(0.0, n.flee_t - dt)
	if n.down_t > 0.0:
		if n.how != "knock":
			_tumble(n, dt)
			return
		n.down_t -= dt
		n.pos += _free_move(n, n.push * dt)
		n.push *= exp(-2.6 * dt)
		n.anim = DOWN if n.down_t > 1.1 else UP
		_ground(n)
		if n.down_t <= 0.0:
			if n.hp <= 0.0:
				n.hp = 60.0
			n.wait = 0.6
			n.push = Vector3.ZERO
			n.say_cd = 0.0
			say(n, UP_LINES[randi() % UP_LINES.size()])
			if n.moves:
				scare(n, n.pos + Vector3(randf() - 0.5, 0, randf() - 0.5))
		return
	if n.sore > 0.0 and _sit_sore(n, dt):
		return
	n.hp = minf(100.0, n.hp + 2.0 * dt)
	if n.push_t > 0.0:
		n.push_t -= dt
		var was := n.pos
		n.pos += _free_move(n, n.push * dt)
		n.push *= exp(-2.2 * dt)
		if n.lane:
			n.off += n.push * dt
			n.off.y = 0.0
			n.anim = FLY if n.how == "rider_fly" else FALL
			return
		n.anim = n.push_anim
		if n.near:
			_round_cars(n, n.push.normalized(), 0.0, was)              # 躲车时也别躲进旁边的车和电动车里
		_ground(n)
		if n.push_t <= 0.0:
			n.wait = 0.8
		return
	if n.lane:
		_ride(n, dt)
		return
	if n.kind != "cook" and n.rest != SIT and n.rest != SIT_TALK and (_threat(n) or _crowded(n)):
		return
	if n.mad_t > 0.0 and _fight_back(n, dt):
		return
	if n.job != "" and _work(n, dt):
		return
	n.face_t = maxf(0.0, n.face_t - dt)
	if not n.moves:
		var back := n.home - n.pos
		back.y = 0
		if back.length() > 0.25 and n.face_t <= 0.0:
			_step(n, back, 1.6, dt)
			return
		n.anim = TALK if n.face_t > 0.5 and n.rest == IDLE else n.rest
		if n.face_t <= 0.0:
			n.yaw = rotate_toward(n.yaw, n.home_yaw, 4.0 * dt)
		return
	if n.face_t > 0.0:
		n.anim = TALK
		return
	if (w.tick + n.id * 7) % 90 < 2:
		_follow_crowd(n)
	if n.wait > 0.0:
		n.wait -= dt
		n.anim = IDLE
		return
	if n.path.size() < 2 or n.leg >= n.path.size() - 1:
		var from := n.path[-1] if n.path.size() > 0 else graph.get_closest_point(Vector2(n.pos.x, n.pos.z))
		n.path = graph.get_id_path(from, _goal(from))
		n.leg = 0
		n.wait = rs.randf_range(0.5, 5.0)
		return
	var a := nodes[n.path[n.leg]]
	var b := nodes[n.path[n.leg + 1]]
	var kind: int = edge_kind.get(_ek(n.path[n.leg], n.path[n.leg + 1]), -1)
	var here := Vector2(n.pos.x, n.pos.z)
	var u := (b - a).normalized()
	var along := (here - a).dot(u)
	if kind != -1 and not n.crossing and along > -0.5:
		# 在路边等灯，没有灯就等车过去
		if (kind >= 0 and not MapData.walk_ok(w.clock, kind)) or (kind == -2 and _cars_near((a + b) * 0.5, a.distance_to(b) * 0.5)):
			n.anim = IDLE
			n.yaw = rotate_toward(n.yaw, atan2(-u.x, -u.y), 5.0 * dt)
			return
		n.crossing = true
	var goal := b + Vector2(-u.y, u.x) * n.side * 2.0 * float(edge_w.get(_ek(n.path[n.leg], n.path[n.leg + 1]), 0.0))
	var to := goal - here
	if to.length() < 0.7 or along > a.distance_to(b) + 0.2:
		n.leg += 1
		n.crossing = false
		return
	var sp := maxf(n.speed, 3.9) if n.flee_t > 0.0 else n.speed * (1.35 if kind != -1 else 1.0)
	# 前面有人就稍微让一让
	var dir := to.normalized()
	for p: Player in w.players.values():
		var r := Vector2(p.global_position.x, p.global_position.z) - here
		if p.car < 0 and r.length_squared() < 1.7 and r.dot(dir) > 0.0:
			dir = (dir + Vector2(-dir.y, dir.x) * (1.1 if dir.cross(r) < 0.0 else -1.1)).normalized()
	_step(n, Vector3(dir.x, 0, dir.y), sp, dt)

func _step(n: Npc, d: Vector3, sp: float, dt: float) -> void:
	d.y = 0
	d = d.normalized()
	var was := n.pos
	n.pos += d * sp * dt
	if n.near:
		_round_cars(n, d, sp * dt, was)
	n.yaw = rotate_toward(n.yaw, atan2(-d.x, -d.z), 5.0 * dt)
	n.anim = RUN if sp > 2.2 else WALK
	_ground(n)

## 走路的人碰上停着的车、被撞离车位的车：贴着车边走过去，不从车里穿
func _round_cars(n: Npc, d: Vector3, m: float, was: Vector3) -> void:
	_around_me(n)
	for c in n.by_cars:
		if absf(c.speed()) < 0.5 and absf(c.global_position.x - n.pos.x) < 7.0 and absf(c.global_position.z - n.pos.z) < 7.0:
			_round(n, c.global_transform, float(c.spec.w) * 0.5 + 0.26, float(c.spec.len) * 0.5 + 0.26, d, m)
	for i: int in w.props.parks:
		if w.props.live.has(i) and w.props.live[i].body:
			_round(n, w.props.live[i].body.global_transform, 1.16, 2.51, d, m)
	for q in n.by_folk:
		if q.lane and q.speed_now < 0.8 and not q.anim in [FLY, SITH, FALL] and absf(q.pos.x - n.pos.x) < 2.0 and absf(q.pos.z - n.pos.z) < 2.0:
			_round(n, Transform3D(Basis(Vector3.UP, q.yaw), q.pos), 0.62, 1.24, d, m)
	# 几辆挤在一起时，绕开这辆会被推进那辆：真要钻进电动车里，这一步就不走
	for q in n.by_folk:
		if q.lane and not q.anim in [FLY, SITH, FALL] and absf(q.pos.x - n.pos.x) < 2.0 and absf(q.pos.z - n.pos.z) < 2.0 and absf(q.pos.y - n.pos.y) < 1.6:
			var o := [Vector2(q.pos.x, q.pos.z), Vector2(-sin(q.yaw), -cos(q.yaw)), RIDE_HL, RIDE_HW]
			var e := _edge(o, Vector2(n.pos.x, n.pos.z))
			if e < 0.05 and e < _edge(o, Vector2(was.x, was.z)) - 0.0002:
				n.pos.x = was.x
				n.pos.z = was.z
				return

func _round(n: Npc, x: Transform3D, hw: float, hl: float, d: Vector3, m: float) -> void:
	var p := x.affine_inverse() * n.pos
	if absf(p.y) > 1.6 or absf(p.x) >= hw or absf(p.z) >= hl:
		return
	var u := x.basis.inverse() * d
	if hw - absf(p.x) < hl - absf(p.z):
		p.x = hw * (signf(p.x) if p.x != 0.0 else 1.0)
		if absf(u.z) < 0.5:
			p.z += m * (signf(p.z) if p.z != 0.0 else 1.0)
	else:
		p.z = hl * (signf(p.z) if p.z != 0.0 else 1.0)
		if absf(u.x) < 0.5:
			p.x += m * (signf(p.x) if p.x != 0.0 else 1.0)
	var q := x * p
	n.pos.x = q.x
	n.pos.z = q.z

func _ground(n: Npc) -> void:
	if n.near and (w.tick + n.id) % 6 > 1:
		return
	ray.from = n.pos + Vector3(0, 0.9, 0)
	ray.to = n.pos - Vector3(0, 1.2, 0)
	var h := get_world_3d().direct_space_state.intersect_ray(ray)
	if h:
		n.pos.y = lerpf(n.pos.y, h.position.y, 0.6)

func _cars_near(mid: Vector2, half: float) -> bool:
	for c in w.cars:
		var r := mid - Vector2(c.global_position.x, c.global_position.z)
		if absf(c.speed()) > 1.2 and r.length() < half + maxf(13.0, absf(c.speed()) * 2.4) and r.dot(Vector2(c.vel.x, c.vel.z)) > 0.0:
			return true
	return false

## 被推着走时不穿墙
func _free_move(n: Npc, m: Vector3) -> Vector3:
	if m.length_squared() < 0.000001:
		return Vector3.ZERO
	ray.from = n.pos + Vector3(0, 0.6, 0)
	ray.to = ray.from + m + m.normalized() * 0.3
	if get_world_3d().direct_space_state.intersect_ray(ray):
		n.push = Vector3.ZERO
		return Vector3.ZERO
	return m

## 玩家跑着、骑着车撞上来，或者贴得太近
func _crowded(n: Npc) -> bool:
	if not n.near:
		return false
	for p: Player in w.players.values():
		if p.car >= 0 or p.act != 0 or p.down_t > 0.0:
			continue
		var r := n.pos - p.global_position
		if absf(r.x) > 9.0 or absf(r.z) > 9.0 or absf(r.y) > 1.2:
			continue
		var v := Vector3(p.vel.x, 0, p.vel.z)
		var sp := v.length()
		var d := Vector2(r.x, r.z).length()
		var riding := p.ride >= 0
		if d < (0.85 if riding else 0.52) and sp > 0.8 and v.dot(r) > 0.0:
			var u := v / sp
			var side := Vector3(-u.z, 0, u.x) * (signf(r.dot(Vector3(-u.z, 0, u.x))) if absf(r.dot(Vector3(-u.z, 0, u.x))) > 0.05 else 1.0)
			n.yaw = atan2(u.x, u.z)
			if riding and sp > 4.5:
				knock(n, u * sp * 0.45 + side * 1.2, 3.4)
				n.hp = maxf(5.0, n.hp - sp * 4.0)
				say(n, HIT_LINES[randi() % 2])
				Net.event("bump", [n.pos, 4.0])
				p.vel *= 0.45
				if sp > 7.0:
					p.down_t = Player.DOWN
					p.impact = maxf(p.impact, sp + 4.0)
					p.impact_ride = true
			elif sp > 5.0:
				n.push = u * 2.6 + side * 1.4
				n.push_t = 0.5
				n.push_anim = HIT
				p.vel *= 0.35
				say(n, BUMP_LINES[randi() % BUMP_LINES.size()])
				Net.event("bump", [n.pos, 1.0])
			else:                                            # 走着挤过来，让开半步
				n.push = side * 1.5 + u * 0.5
				n.push_t = 0.3
				n.push_anim = WALK
			return true
		if riding and sp > 3.5 and n.dodge_cd <= 0.0 and n.moves:
			var u := v / sp
			var la := r.dot(Vector3(-u.z, 0, u.x))
			if r.dot(u) > 0.0 and r.dot(u) < sp * 0.7 and absf(la) < 0.65:
				n.dodge_cd = 3.0
				if randf() < 0.75:
					n.push = Vector3(-u.z, 0, u.x) * (signf(la) if la != 0.0 else 1.0) * 3.2
					n.push_t = 0.4
					n.push_anim = RUN
					say(n, DODGE_LINES[randi() % DODGE_LINES.size()])
					return true
	return false

## 挨了打会还手推一下
func _fight_back(n: Npc, dt: float) -> bool:
	n.mad_t -= dt
	var p := n.mad
	if not is_instance_valid(p) or p.car >= 0 or p.down_t > 0.0 or p.global_position.distance_to(n.pos) > 7.0:
		n.mad_t = 0.0
		return false
	var d := p.global_position - n.pos
	d.y = 0.0
	if n.swing_t > 0.0:
		var was := n.swing_t
		n.swing_t -= dt
		n.anim = PUSH
		if was > 0.4 and n.swing_t <= 0.4 and d.length() < 1.5:
			p.kick = d.normalized() * 4.6
			p.hurt_t = 0.5
			if p.act != 0:
				p.finish()
			w.hurt(p, 6.0)
			Net.event("bump", [p.global_position, 2.0, p.slot, "punch%d" % (n.id % 3)])
		if n.swing_t <= 0.0:
			n.mad_t = 0.0
		return true
	n.yaw = rotate_toward(n.yaw, atan2(-d.x, -d.z), 12.0 * dt)
	if d.length() > 1.05:
		_step(n, d, 3.0, dt)
	else:
		n.swing_t = 0.7
		n.say_cd = 0.0
		say(n, MAD_LINES[randi() % MAD_LINES.size()])
	return true

## 有车冲过来就翻滚躲开；躲不掉轻的踉跄，重的被撞倒，过几秒自己爬起来
func _threat(n: Npc) -> bool:
	for c in movers:
		var r := n.pos - c.global_position
		var v := c.speed()
		var far := maxf(24.0, absf(v) * 1.15 + 6.0)                  # 赛车快，要早点看见
		if absf(r.x) > far or absf(r.z) > far:
			continue
		var f := c.forward() * signf(v)
		var rt := Vector3(-f.z, 0, f.x)
		var al := r.dot(f)
		var la := r.dot(rt)
		var hl: float = c.spec.len * 0.5
		var hw: float = c.spec.w * 0.5
		if absf(al) < hl + 0.3 and absf(la) < hw + 0.28:
			_struck(n, c, v, f, rt, al, la)
			return true
		if n.dodge_cd <= 0.0 and al > 0.0 and al < hl + absf(v) * (0.75 if absf(v) < 28.0 else 1.05) + 0.6 and absf(la) < hw + 0.75:
			var sd := signf(la) if absf(la) > 0.15 else (1.0 if n.id % 2 else -1.0)
			var ds := get_world_3d().direct_space_state
			ray.from = n.pos + Vector3(0, 0.7, 0)
			ray.to = ray.from + rt * sd * 2.4
			if ds.intersect_ray(ray):
				sd = -sd
			n.dodge_cd = 1.6
			var late := al < hl + absf(v) * 0.42                       # 来得及就横跳一步，来不及才扑出去翻滚
			if absf(v) < 6.5 or not late and n.id % 3 != 0:
				n.push = rt * sd * (4.3 if absf(v) > 4.0 else 3.4)
				n.push_t = 0.62
				n.push_anim = HOP
				n.yaw = atan2(f.x, f.z)                                  # 脸朝着车
			else:
				n.push = rt * sd * 5.2
				n.push_t = 0.62
				n.push_anim = ROLL
				n.yaw = atan2(-n.push.x, -n.push.z)
			dodged += 1
			say(n, DODGE_LINES[randi() % DODGE_LINES.size()])
			return true
	return false

## 被车撞到：按车速、撞的部位、车头高低和当时在走还是在跑，落到不同的结果。只由房主决定
func _struck(n: Npc, c: Car, v: float, f: Vector3, rt: Vector3, al: float, la: float) -> void:
	var a := absf(v)
	var side := signf(la) if la != 0.0 else 1.0
	var hw: float = c.spec.w * 0.5
	var glance := absf(la) > hw * 0.72 or al < float(c.spec.len) * 0.5 - 0.7          # 擦到边上，或者撞在车身侧面
	var low: bool = c.kind in ["sedan", "taxi", "hatch"] and v > 0.0
	var k := luck if luck >= 0.0 else randf()
	n.hit_car = c
	n.dodge_cd = 1.0
	n.yaw = atan2(f.x, f.z)
	n.hp = maxf(1.0, n.hp - maxf(0.0, a - 3.0) * 5.0)
	n.say_cd = 0.0
	say(n, HIT_LINES[randi() % HIT_LINES.size()])
	var out := Vector3.ZERO
	var up := 0.0
	var lie := 1.6
	if a < 3.8 or glance and a < 6.5:
		n.how = "stagger"
		n.push = f * minf(3.4, a * 0.42) * signf(1.0) + rt * side * (1.6 + a * 0.18)
		n.push_t = 2.3
		n.push_anim = STAG
		n.yaw = atan2(-side * rt.x, -side * rt.z)
	elif glance:                                                       # 被带得打着转摔出去
		n.how = "spin"
		out = f * a * 0.38 + rt * side * (2.0 + a * 0.24)
		up = 1.2 + a * 0.06
		lie = 1.4 + k
	elif a < 6.8:                                                      # 一屁股坐倒
		n.how = "sit"
		out = f * minf(6.5, a * 1.12 + 0.4)
		up = 0.9
		lie = 0.8 + k * 0.5
	elif low and a < 14.0 and k < 0.72:                                # 铲上车头，刹车后滑下来
		n.how = "hood"
		n.hood_t = 0.55 + k * 0.6
		n.hood_side = side
		out = f * a * 0.92
		up = 3.2
		lie = 1.8 + k
	elif low and a >= 11.0 and k > 0.80:                               # 从车顶翻过去，落在车后
		n.how = "over"
		out = f * a * 0.30 + rt * side * 0.8
		up = 5.6
		lie = 2.4 + k
	else:                                                              # 顶飞出去，落地翻滚
		n.how = "thrown"
		out = f * minf(14.0, a * 0.86) + rt * side * (0.6 + k * 1.6)
		up = minf(4.6, 1.6 + a * 0.17)
		lie = 2.0 + k * 1.6
	if n.how != "stagger":
		n.push = out
		n.push.y = up
		n.push_t = 0.0
		n.mad_t = 0.0
		n.flee_t = 0.0
		n.job = ""
		n.air = true
		n.down_t = lie
		n.sore = 0.0 if a < 6.0 and k < 0.5 else 7.0 + randf() * 6.0
	_event(n, c, a)
	c.shove(-f * a * (0.12 if n.how == "stagger" else 0.09))
	if a > 7.5 and al > 0.0 and v > 0.0:                                # 车头碰瘪一点，灯可能碎
		c.dent(la / hw, a)

func _event(n: Npc, c: Car, a: float) -> void:
	hits[n.how] = int(hits.get(n.how, 0)) + 1
	Net.event("struck", [n.id, c.id, a, n.how, n.pos, n.push])

var hits := {}
var seen := {}                        ## 每台机器收到的：几号路人 -> 怎么被撞的
var luck := -1.0                      ## 测试用：指定这次的随机数

## 在空中、在车头上、在地上滑，直到停住
func _tumble(n: Npc, dt: float) -> void:
	n.anim = FLY
	if n.hood_t > 0.0 and is_instance_valid(n.hit_car):                  # 趴在车头上跟着车走，车一急刹就甩下来
		var c := n.hit_car
		var f := c.forward()
		n.hood_t -= dt
		var at := c.global_position + f * (float(c.spec.len) * 0.5 - 0.85) + Vector3(0, float(c.spec.belt) - 0.35, 0)
		at += Vector3(-f.z, 0, f.x) * n.hood_side * 0.25
		n.pos = n.pos.lerp(at, 1.0 - exp(-16.0 * dt))
		if n.hood_t <= 0.0 or c.speed() < 2.5:
			n.hood_t = 0.0
			n.push = f * maxf(2.6, c.speed() * 0.95 + 1.6) + Vector3(-f.z, 0, f.x) * n.hood_side * 2.6
			n.push.y = 1.0
			n.air = true
		return
	if n.air:
		n.push.y -= 9.8 * dt
		var flat := Vector3(n.push.x, 0, n.push.z)
		var m := _free_move(n, flat * dt)
		if m == Vector3.ZERO and flat.length() > 0.5:                      # 撞上墙，掉下来
			n.push.x = 0.0
			n.push.z = 0.0
		n.pos += m + Vector3(0, n.push.y * dt, 0)
		ray.from = n.pos + Vector3(0, 1.4, 0)
		ray.to = n.pos - Vector3(0, 0.05, 0)
		var h := get_world_3d().direct_space_state.intersect_ray(ray)
		if h and n.push.y < 0.0:
			n.pos.y = h.position.y
			n.air = false
			n.push.y = 0.0
			n.push *= 0.72
			Net.event("fell", [n.pos, -1])
		elif n.pos.y < -30.0:
			n.pos.y = MapData.H(n.pos.x, n.pos.z)
			n.air = false
		return
	n.pos += _free_move(n, n.push * dt)
	n.push = n.push.move_toward(Vector3.ZERO, 7.5 * dt)
	_ground(n)
	if n.push.length() > 0.4:
		return
	n.down_t -= dt
	if n.down_t > 0.0:
		return
	n.push = Vector3.ZERO
	n.wait = 0.8
	n.say_cd = 0.0
	if n.sore > 0.0:
		say(n, SORE_LINES[randi() % SORE_LINES.size()])
		_crowd_round(n, n.hit_car)
	else:
		_recovered(n)

## 坐在地上揉腿；有人来扶就早点起来
func _sit_sore(n: Npc, dt: float) -> bool:
	n.sore -= dt
	n.anim = SITH
	if _threat(n):
		return true
	_ground(n)
	if n.sore <= 0.0:
		n.say_cd = 0.0
		for q in list:
			if q.job_for == n and q.job == "help":
				say(n, FINE_LINES[randi() % FINE_LINES.size()])
				n.wait = 2.5
				if n.hp < 60.0:
					n.hp = 60.0
				return true
		_recovered(n)
	return true

## 站起来以后：气不过的去找司机理论，别的人赶紧走开
func _recovered(n: Npc) -> void:
	n.hp = maxf(n.hp, 60.0)
	var c := n.hit_car
	if is_instance_valid(c) and c.global_position.distance_to(n.pos) < 13.0 and absf(c.speed()) < 3.0 and randf() < 0.75:
		_assign(n, "scold", n, c, 7.0)
		return
	say(n, UP_LINES[randi() % UP_LINES.size()])
	if n.moves:
		scare(n, n.pos + Vector3(randf() - 0.5, 0, randf() - 0.5))

## 附近的人围上来：一个扶，一个拍车牌，一两个看着；撞得重保安也会跑过来
func _crowd_round(n: Npc, c: Car) -> void:
	if w.race:                                                       # 比赛里不围到路中间
		n.sore = minf(n.sore, 1.5)
		return
	var near: Array[Npc] = []
	for q in list:
		if q == n or q.lane or q.down_t > 0.0 or q.sore > 0.0 or q.job != "" or q.flee_t > 0.0 or q == patrol:
			continue
		if not q.moves and not (q.kind in ["pair", "bus"] and q.rest != SIT and q.rest != SIT_TALK):
			continue
		if q.pos.distance_to(n.pos) < 24.0 and absf(q.pos.y - n.pos.y) < 1.6 and _clear(q.pos, n.pos):
			near.append(q)
	near.sort_custom(func(a: Npc, b: Npc) -> bool: return a.pos.distance_squared_to(n.pos) < b.pos.distance_squared_to(n.pos))
	var roles := ["help", "photo", "watch", "watch"]
	for i in mini(near.size(), roles.size()):
		_assign(near[i], roles[i], n, c, n.sore + randf_range(1.5, 4.0) if roles[i] == "help" else randf_range(6.0, 11.0))
	if patrol and patrol.job == "" and patrol.down_t <= 0.0:
		var far := patrol.pos.distance_to(n.pos)
		if far > 70.0:
			for t in 30:                                               # 从附近看不见的路口跑过来
				var g := randi() % nodes.size()
				var p := MapData.at(nodes[g].x, nodes[g].y)
				var d := p.distance_to(n.pos)
				if d < 32.0 or d > 60.0:
					continue
				var seen := false
				for q: Player in w.players.values():
					seen = seen or q.global_position.distance_to(p) < 30.0 or _clear(q.global_position, p)
				if not seen:
					patrol.pos = p
					break
		_assign(patrol, "guard", n, c, 34.0)
		patrol.path = graph.get_id_path(graph.get_closest_point(Vector2(patrol.pos.x, patrol.pos.z)), graph.get_closest_point(Vector2(n.pos.x, n.pos.z)))
		patrol.leg = 0

func _clear(a: Vector3, b: Vector3) -> bool:
	ray.from = a + Vector3(0, 1.0, 0)
	ray.to = b + Vector3(0, 1.0, 0)
	return get_world_3d().direct_space_state.intersect_ray(ray).is_empty()

func _assign(n: Npc, what: String, who: Npc, c: Car, sec: float) -> void:
	n.job = what
	n.job_for = who
	n.job_car = c
	n.job_t = sec
	n.wait = 0.0
	n.face_t = 0.0
	n.crossing = false
	var a := atan2(n.pos.x - who.pos.x, n.pos.z - who.pos.z)
	match what:
		"help": n.job_at = who.pos + Vector3(sin(a), 0, cos(a)) * 0.78
		"watch": n.job_at = who.pos + Vector3(sin(a + 0.5 * (n.id % 3 - 1)), 0, cos(a + 0.5 * (n.id % 3 - 1))) * (2.6 + 0.5 * (n.id % 3))
		"guard": n.job_at = who.pos + Vector3(sin(a + 0.8), 0, cos(a + 0.8)) * 1.5
		_:
			if is_instance_valid(c):
				var f := c.forward()
				var r := Vector3(-f.z, 0, f.x)
				var sd := signf((n.pos - c.global_position).dot(r))
				n.job_at = c.global_position + (f * (float(c.spec.len) * 0.5 + 2.0) + r * sd * 0.7 if what == "photo" else f * 0.4 + r * sd * (float(c.spec.w) * 0.5 + 0.75))

## 走过去、做完、散开。返回 false 表示这件事结束了
func _work(n: Npc, dt: float) -> bool:
	n.job_t -= dt
	var who := n.job_for
	var gone := n.job in ["scold", "photo"] and (not is_instance_valid(n.job_car) or n.job_car.global_position.distance_to(n.job_at) > 7.0)
	var over: bool = who != n and who.sore <= 0.0 and who.down_t <= 0.0 and n.job in ["help", "watch"]
	if n.job_t <= 0.0 or gone or over and n.job_t < 100.0 and randf() < 0.02:
		n.job = ""
		n.anim = IDLE
		if n.moves:
			var a := graph.get_closest_point(Vector2(n.pos.x, n.pos.z))
			n.path = graph.get_id_path(a, _goal(a))
			n.leg = 0
			n.wait = randf() * 1.5
		return false
	if n.job == "guard" and n.path.size() > n.leg + 1 and n.pos.distance_to(n.job_at) > 9.0:       # 沿人行道跑过来
		var g := nodes[n.path[n.leg + 1]]
		var to := Vector3(g.x - n.pos.x, 0, g.y - n.pos.z)
		if to.length() < 0.8:
			n.leg += 1
		else:
			_step(n, to, 4.2, dt)
		return true
	var d := n.job_at - n.pos
	d.y = 0.0
	if d.length() > 0.3 and n.anim != KNEEL:
		var was := n.pos
		_step(n, d, 3.4 if d.length() > 3.0 else 1.5, dt)
		if not _clear(was, n.pos + d.normalized() * 0.35):                    # 前面有东西，就站在这儿看
			n.pos = was
			n.job_at = was
		return true
	var face := n.job_car.global_position if n.job in ["scold", "photo"] else who.pos
	n.yaw = rotate_toward(n.yaw, atan2(n.pos.x - face.x, n.pos.z - face.z), 7.0 * dt)
	_ground(n)
	match n.job:
		"help":
			n.anim = KNEEL if who.sore > 0.0 else TALK
			_mutter(n, HELP_LINES)
		"photo":
			n.anim = SNAP
			_mutter(n, PHOTO_LINES)
		"scold":
			n.anim = SCOLD
			_mutter(n, SCOLD_LINES)
		"guard":
			n.anim = TALK
			_mutter(n, GUARD_LINES)
		_:
			n.anim = IDLE if n.id % 2 else TALK
			_mutter(n, GAZE_LINES)
	return true

func _mutter(n: Npc, from: Array) -> void:
	if n.say_cd <= 0.0 and randf() < 0.012:
		say(n, from[randi() % from.size()])
		n.say_cd = 5.0

func _cars_by(p: Vector3) -> Array:
	var out := []
	for c in w.cars:
		if c.global_position.distance_squared_to(p) < 49.0:
			out.append(c)
	return out

## 瘫倒的身体：房主的位置当目标，姿势本机算。算不过来或离得远就放摔倒动画
## 撞上的那一刻本机立刻就倒，不等插值：画面里的人本来比车慢 0.1 秒，车快时会先穿过去
func struck_now(id: int, how: String, at: Vector3, v: Vector3) -> void:
	var n := list[id]
	seen[id] = how
	if how == "stagger" or n.lane or n.ava == null:
		return
	n.pre_t = 0.34
	n.pre_p = at
	n.pre_v = v

func _fly(n: Npc, dt: float, d: float, goal: Vector3) -> bool:
	if n.ava.rag == null:
		if d > 45.0 or n.shown == FLY:
			return false
		var v := Vector3.ZERO
		var k := n.track.ts.size()
		if k > 1:
			var a := maxi(0, k - 3)
			v = (n.track.ps[-1] - n.track.ps[a]) / maxf(0.02, n.track.ts[-1] - n.track.ts[a])
		if n.pre_t > 0.0:
			v = n.pre_v
		v = v.limit_length(16.0)
		var ax := Vector3.UP.cross(Vector3(v.x, 0, v.z))
		if not n.ava.fly(v, ax * -0.10 + Vector3(0, (3.0 if n.id % 2 else -3.0) * clampf(v.length() / 8.0, 0.2, 1.0), 0)):
			return false
		n.shown = FLY
	n.ava.tick_rag(dt, goal, _cars_by(goal))
	return true

func update_visual(dt: float, render_t: float, cam: Vector3) -> void:
	if off:
		return
	for n in list:
		n.bubble_t = maxf(0.0, n.bubble_t - dt)
		if not n.track.sample(render_t):
			continue
		if not w.host:
			n.pos = n.track.pos
		if n.ava == null:
			continue
		var p := n.track.pos
		var d := cam.distance_to(p)
		n.ava.visible = d < 120.0
		if n.bike:
			n.bike.visible = d < 160.0
			if not _show_ride(n, dt, d) and n.ava.visible:
				n.ava.tick(dt, d)
			continue
		if not n.ava.visible:
			continue
		n.ava.transform = Transform3D(Basis(Vector3.UP, n.track.yaw), p)
		var a: int = roundi(float(n.track.data[0]))
		if n.pre_t > 0.0:
			n.pre_t -= dt
			n.pre_v.y -= 9.8 * dt
			n.pre_p += n.pre_v * dt
			a = FLY
		if a == FLY:
			if _fly(n, dt, d, n.pos if w.host else (n.pre_p if n.pre_t > 0.0 else p)):
				continue
		elif n.ava.rag:
			n.ava.unfly()
			n.shown = -1
		if a == WALK or a == RUN:
			n.ava.locomotion(maxf(n.speed, 3.9) if a == RUN else (n.speed if n.moves else 1.4), false, false, dt)
			n.shown = a
		elif a != n.shown:
			n.shown = a
			if a == DOWN or a == FLY:
				n.ava.play("Fall", 1.35, 0.08)
			elif a == UP:
				n.ava.play_back("Fall", 1.8)
			else: n.ava.play(n.stand if a == IDLE else (n.sit if a == SIT else CLIPS[a]), 1.0, 0.18 if a == ROLL or a == HIT else 0.4)
			if a == TALK or a == SIT_TALK:
				n.ava.anim.seek(fmod(n.id * 5.7, 20.0))
		# 走近了会抬头看你
		if d < 12.0:
			n.ava.look_to = _someone(p) if a != ROLL and a != HIT and a != DOWN and a != UP and a != FLY and a != STAG and a != HOP and a != SITH and a != KNEEL and not (a == IDLE and n.stand.begins_with("Phone")) else Vector3.INF
			if n.bubble_t > 0.0:
				n.ava.speaking = 0.3
		n.ava.tick(dt, d)

## 返回 true 表示人已经由瘫倒的身体画好了
func _show_ride(n: Npc, dt: float, d: float) -> bool:
	var a: int = roundi(float(n.track.data[0]))
	var flat := a in [FALL, FLY, SITH]
	var turn := angle_difference(n.last_yaw, n.track.yaw) / maxf(dt, 0.001)
	n.last_yaw = n.track.yaw
	n.tilt = lerpf(n.tilt, 1.25 if flat else clampf(turn * 0.22, -0.3, 0.3), minf(1.0, dt * (7.0 if flat else 4.0)))
	var g := n.track.pos
	var b := Basis(Vector3.UP, n.track.yaw)
	var f := -b.z
	var slope := clampf(atan2(MapData.H(g.x + f.x, g.z + f.z) - MapData.H(g.x - f.x, g.z - f.z), 2.0), -0.3, 0.3)
	b = b * Basis(Vector3.RIGHT, slope)
	n.bike.transform = Transform3D(b * Basis(Vector3.BACK, n.tilt) * Basis(Vector3.UP, PI), g + Vector3(0, 0.06 if flat else 0.0, 0))
	if a == FLY or a == SITH:                               # 人摔在车旁边
		var at := g + Vector3(b.x.x, 0, b.x.z).normalized() * (1.15 if n.id % 2 else -1.15)
		at.y = MapData.H(at.x, at.z) if absf(MapData.H(at.x, at.z) - g.y) < 1.0 else g.y
		if a == FLY and _fly(n, dt, d, at):
			return true
		if n.ava.rag:
			n.ava.unfly()
			n.shown = -1
		n.ava.transform = Transform3D(Basis(Vector3.UP, n.track.yaw), at)
		if a != n.shown:
			n.shown = a
			n.ava.play(CLIPS[a], 1.0, 0.25)
		return false
	if n.ava.rag:
		n.ava.unfly()
		n.shown = -1
	n.ava.transform = Transform3D(b * Basis(Vector3.BACK, n.tilt * 0.9), g) * Avatar.SADDLE
	if a != n.shown:
		n.shown = a
		n.ava.play(CLIPS[a], 1.0, 0.25)
	return false

## 4 米内最近的玩家的眼睛位置；没有就不看
func _someone(p: Vector3) -> Vector3:
	var best := 4.2
	var at := Vector3.INF
	for q: Player in w.players.values():
		if q.vis == null or q.car >= 0:
			continue
		var d := q.vis.global_position.distance_to(p)
		if d < best:
			best = d
			at = q.vis.global_position + Vector3(0, 1.55, 0)
	return at
