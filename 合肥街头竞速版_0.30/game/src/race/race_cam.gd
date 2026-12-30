class_name RaceCam
extends RefCounted
## 开赛车时的镜头：追尾近、追尾远、车头、驾驶位。越快视角越开、离得越近，带一点震动；按住看后面。

var back := 0.0
var y := 0.0
var h := 0.0
var fall := 0.0
var look_back := false
var fov := 60.0
var t := 0.0
var last_v := 0.0
var push := 0.0
var orbit := 0.0

func update(cam: FollowCam, dt: float, c: Racer) -> void:
	t += dt
	cam.idle += dt
	cam.shake = maxf(0.0, cam.shake - dt * 2.5)
	cam.inside = false
	var x: Transform3D = c.view.global_transform if c.view else Transform3D(Basis(Vector3.UP, c.yaw), c.global_position)
	var cy := x.basis.get_euler().y
	var v := c.vel.length()
	var u := clampf(v / 62.0, 0.0, 1.15)
	var cut := cam.snap
	if cut:
		cam.snap = false
		y = cy
		h = x.origin.y
		push = 0.0
		last_v = v
		cam.idle = 9.0
	var acc := clampf((v - last_v) / maxf(dt, 0.004), -18.0, 14.0)
	last_v = v
	push = lerpf(push, acc, 1.0 - exp(-5.0 * dt))
	# 朝向跟着行进方向，漂移时能看见车身横过来
	var dirv := cy
	if v > 3.0:                                                  # 车身横过 90 度以后慢慢改成跟着车头，不会突然跳到另一边
		var off := angle_difference(cy, atan2(-c.vel.x, -c.vel.z))
		dirv = cy + 0.55 * clampf(off, -1.2, 1.2) * (1.0 - smoothstep(1.6, 2.8, absf(off))) * smoothstep(3.0, 7.0, v)
	y = lerp_angle(y, dirv, 1.0 - exp(-(5.5 + 4.0 * u) * dt))
	h = lerpf(h, x.origin.y, 1.0 - exp(-14.0 * dt)) if absf(h - x.origin.y) < 3.0 else x.origin.y
	var want := 58.0 + 22.0 * pow(u, 1.3) + (5.0 if c.boost else 0.0)
	var shake := (0.012 + 0.028 * c.off_road) * maxf(0.0, u - 0.35) * float(Settings.race_ui.shake)
	var j := Vector3(sin(t * 47.0) + sin(t * 31.0), cos(t * 41.0) + sin(t * 59.0), 0) * shake + Vector3(sin(cam.shake * 61.0), cos(cam.shake * 47.0), 0) * cam.shake * 0.10
	var mode := cam.mode
	if look_back:
		var b := Basis(Vector3.UP, cy + PI) * Basis(Vector3.RIGHT, -0.10)
		cam.global_transform = Transform3D(b, x.origin + Vector3(0, float(c.m.roof) + 0.75, 0) + b.z * 5.0)
		cam.fov = 68.0
		_sync(cam, cy)
		return
	if mode >= 2 and not c.fall_t > 0.0:                         # 车头 / 驾驶位
		var tilt := x.basis * Basis(Vector3.RIGHT, c.pitch)
		var roll := -c.lean_a * 0.55 if c.bike else -c.roll
		var at: Vector3
		if c.bike:
			at = Vector3(sin(c.lean_a) * 1.0, float(c.m.roof) - 0.12 - (1.0 - cos(c.lean_a)) * 1.0, -0.42)
		else:
			at = Vector3(0, float(c.m.belt) + 0.22, -float(c.m.len) * 0.5 + 0.55)
		cam.inside = true
		cam.global_transform = Transform3D(tilt * Basis(Vector3.BACK, roll), x * at + x.basis * j * 0.5)
		cam.rotate_object_local(Vector3.RIGHT, -0.035)
		cam.fov = lerpf(cam.fov, want + 8.0, 1.0 if cut else 1.0 - exp(-4.0 * dt))
		_sync(cam, cy)
		return
	# 追尾
	var far := 1.0 if mode == 0 else 1.45
	var dist := (4.7 if c.bike else 6.0) * far * (1.0 - 0.10 * u) + clampf(push * 0.05, -0.5, 0.6)
	var up := (1.45 if c.bike else 1.62) * (1.0 if mode == 0 else 1.5)
	var tgt := Vector3(x.origin.x, h, x.origin.z) + Vector3(0, float(c.m.roof) * 0.72, 0)
	orbit = lerpf(orbit, 0.0 if cam.idle > 1.0 else angle_difference(y, cam.yaw), 1.0 if cam.idle <= 1.0 else 1.0 - exp(-4.0 * dt))
	var yy := y + orbit
	var dirb := Basis(Vector3.UP, yy)
	var pit := clampf(c.pitch if c.grounded else c.pitch * 0.4, -0.16, 0.16)
	var from := tgt + Vector3(0, 0.35, 0)
	var goal := tgt + dirb * Vector3(0, up - dist * sin(pit) * 0.8, dist)
	var space := cam.get_world_3d().direct_space_state
	var k := cam._clear(space, from, goal - from)
	cam.dist = k if k < cam.dist or cut else lerpf(minf(cam.dist, 1.0), k, minf(1.0, dt * 4.0))
	var p := from + (goal - from) * maxf(0.12, minf(1.0, cam.dist))
	var ahead := tgt + dirb * Vector3(0, 0.25 + 0.2 * (far - 1.0), -4.0)
	cam.global_transform = Transform3D(Basis.looking_at(ahead - p, Vector3.UP), p)
	cam.global_position += cam.global_basis * j
	cam.fov = lerpf(cam.fov, want, 1.0 if cut else 1.0 - exp(-4.0 * dt))
	cam.pivot = tgt
	if cam.idle > 1.0:
		_sync(cam, y)

func _sync(cam: FollowCam, a: float) -> void:
	cam.yaw = wrapf(a, -PI, PI)
	cam.pitch = -0.12
