class_name FollowCam
extends Camera3D
## 第三人称跟随镜头：走路在肩后，开车会自己慢慢回到车尾。

## 竖直视角。62 度时路和楼看着比实际远、比实际大，52 度更接近照片
const FOV := 52.0

var yaw := PI
var pitch := -0.16
var mode := 0                      ## 0 近 1 远 2 车内
var idle := 9.0
var dist := 3.2
var last_car_yaw := 0.0
var last_car := -1
var inside := false
var pivot := Vector3.ZERO
var free := false                  ## 演示和测速时由外部控制
var ray := PhysicsShapeQueryParameters3D.new()
var shake := 0.0
var snap := false                 ## 竞速：刚摆车或重置，镜头直接跳过去
var rc := RaceCam.new()
var orb := RaceOrbit.new()          ## 冲线以后的环绕镜头
var guide: RaceAI

func _ready() -> void:
	fov = FOV
	near = 0.08
	far = 900
	var s := SphereShape3D.new()
	s.radius = 0.22
	ray.shape = s
	ray.collision_mask = 1

func look(rel: Vector2) -> void:
	var k := 0.0024 * Settings.mouse_sens
	yaw = wrapf(yaw - rel.x * k, -PI, PI)
	pitch = clampf(pitch - rel.y * k * (-1.0 if Settings.invert_y else 1.0), -1.25, 0.85)
	idle = 0.0

func update(dt: float, p: Player, car: Car) -> void:
	if free or p == null:
		return
	if car is Racer:
		if orb.on:
			orb.update(self, dt, car, guide)
		else:
			rc.update(self, dt, car)
		return
	idle += dt
	shake = maxf(0.0, shake - dt * 2.5)
	inside = false
	var want_fov := FOV
	var target: Vector3
	var back := 3.1
	var side := 0.42
	if car:
		var cy := car.vis.global_rotation.y if car.vis else car.yaw
		if last_car != car.id:
			last_car = car.id
			last_car_yaw = cy
			idle = 9.0
		yaw = wrapf(yaw + angle_difference(last_car_yaw, cy), -PI, PI)
		last_car_yaw = cy
		var v := car.speed()
		if idle > 1.1 and mode != 2:
			var k := minf(1.0, dt * (2.4 if absf(v) > 1.5 else 1.0))
			yaw = lerp_angle(yaw, cy, k)
			pitch = lerpf(pitch, -0.17, k)
		want_fov = FOV + clampf(absf(v) - 6.0, 0, 20) * 0.75
		if mode == 2:
			inside = true
			if idle > 1.1:
				yaw = lerp_angle(yaw, cy, minf(1.0, dt * 4.0))
				pitch = lerpf(pitch, -0.03, minf(1.0, dt * 4.0))
			var s: Vector3 = CarModel.SEATS[maxi(0, p.seat)]
			var head := car.body_mi.global_transform * (s + Vector3(0, float(car.spec.belt) + 0.27, 0.02))
			global_transform = Transform3D(Basis.from_euler(Vector3(pitch, yaw, 0)), head)
			fov = lerpf(fov, 64.0, minf(1.0, dt * 6.0))
			return
		target = car.vis.global_position + Vector3(0, float(car.spec.roof) - 0.05, 0)
		back = 6.6 if mode == 0 else 9.8
		side = 0.0
	elif p.ride >= 0 and p.down_t <= 0.0:
		if last_car != -2:
			last_car = -2
			last_car_yaw = p.vis_yaw
			idle = 9.0
		yaw = wrapf(yaw + angle_difference(last_car_yaw, p.vis_yaw), -PI, PI)
		last_car_yaw = p.vis_yaw
		if mode == 2:
			mode = 0
		if idle > 1.1:
			var k := minf(1.0, dt * (2.2 if p.shown_speed > 1.0 else 0.8))
			yaw = lerp_angle(yaw, p.vis_yaw, k)
			pitch = lerpf(pitch, -0.17, k)
		target = p.cur_p.lerp(p.prev_p, 0.0) + p.offset if p.ride_vis == null else p.ride_vis.global_position
		target.y += 1.62
		back = 4.3 if mode == 0 else 6.8
		side = 0.25
		want_fov = FOV + clampf(p.shown_speed - 4.0, 0, 9) * 1.0
	else:
		last_car = -1
		if mode == 2:
			mode = 0
		target = p.eye() + Vector3(0, 0.5 if p.act == Explore.LIE else (0.7 if p.down_t > 0.6 else 1.15 if p.crouching or p.act == Explore.SIT or p.act == Explore.EAT else 1.52), 0)
		back = (3.5 if mode == 0 else 6.0) if p.act != Explore.LIE else 1.7
		want_fov = FOV + (4.0 if p.shown_speed > 5.0 else 0.0)
	fov = lerpf(fov, want_fov, minf(1.0, dt * 4.0))
	pivot.y = lerpf(pivot.y, target.y, minf(1.0, dt * 16.0))
	if pivot.distance_squared_to(target) > 9.0:
		pivot = target
	pivot.x = target.x
	pivot.z = target.z
	var b := Basis.from_euler(Vector3(pitch, yaw, 0))
	var space := get_world_3d().direct_space_state
	var from := pivot
	if side > 0.0:
		from = pivot + b.x * side * _clear(space, pivot, b.x * side)
	var hit := _clear(space, from, b.z * back)
	var d := maxf(0.05, back * hit)          ## 背贴着墙时不再往墙里退
	dist = d if d < dist else lerpf(dist, d, minf(1.0, dt * 5.0))
	var j := Vector3(sin(shake * 61.0), cos(shake * 47.0), 0) * shake * 0.05
	global_transform = Transform3D(b, from + b.z * dist + j)
	if p.vis and p.car < 0:
		p.vis.visible = dist > 0.7

func _clear(space: PhysicsDirectSpaceState3D, from: Vector3, motion: Vector3) -> float:
	ray.transform = Transform3D(Basis(), from)
	ray.motion = motion
	var r := space.cast_motion(ray)
	return r[0] if r.size() > 0 else 1.0
