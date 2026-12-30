class_name InputFrame
extends RefCounted
## 一个物理步的操作。数值先量化再使用，保证客户端预测和房主算的是同一份输入。

const SPRINT := 1
const CROUCH := 2
const JUMP := 4
const HORN := 8
const LIGHTS := 16
const DANCE := 32
const LOCK := 128            ## 竞速：还没发车，踩油门也不动
const FACE := 64             ## 出手时人先转向镜头朝的方向

var seq := 0
var mx := 0          ## -127..127，右为正
var my := 0          ## 前为正
var yaw := 0         ## 视角朝向，0..65535
var btn := 0

func set_move(v: Vector2, cam_yaw: float) -> void:
	mx = clampi(roundi(v.x * 127.0), -127, 127)
	my = clampi(roundi(v.y * 127.0), -127, 127)
	yaw = int(fposmod(cam_yaw, TAU) / TAU * 65536.0) & 0xFFFF

func dir() -> Vector3:
	var v := Vector3(mx / 127.0, 0, -my / 127.0)
	if v.length_squared() > 1.0:
		v = v.normalized()
	return v.rotated(Vector3.UP, yaw / 65536.0 * TAU)

static func pack(frames: Array) -> PackedByteArray:
	## 最近几步一起发，丢一两个包也不缺输入
	var b := PackedByteArray()
	b.resize(5 + frames.size() * 5)
	b.encode_u32(0, frames[0].seq)
	b.encode_u8(4, frames.size())
	var o := 5
	for f: InputFrame in frames:
		b.encode_s8(o, f.mx)
		b.encode_s8(o + 1, f.my)
		b.encode_u16(o + 2, f.yaw)
		b.encode_u8(o + 4, f.btn)
		o += 5
	return b

static func unpack(b: PackedByteArray) -> Array[InputFrame]:
	var out: Array[InputFrame] = []
	if b.size() < 5:
		return out
	var n := b.decode_u8(4)
	if n > 8 or b.size() != 5 + n * 5:
		return out
	var s := b.decode_u32(0)
	for i in n:
		var f := InputFrame.new()
		var o := 5 + i * 5
		f.seq = s + i
		f.mx = maxi(-127, b.decode_s8(o))
		f.my = maxi(-127, b.decode_s8(o + 1))
		f.yaw = b.decode_u16(o + 2)
		f.btn = b.decode_u8(o + 4)
		out.append(f)
	return out
