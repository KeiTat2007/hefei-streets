class_name MapDraw
## 小地图和大地图共用的画法。xf 把世界 XZ 变成屏幕坐标。

static var tex: Texture2D

static func base(ci: CanvasItem, xf: Transform2D) -> void:
	if tex == null:
		tex = load("res://assets/tex/minimap.png")
	ci.draw_set_transform_matrix(xf)
	ci.draw_texture_rect(tex, MapData.FULL, false)
	ci.draw_set_transform_matrix(Transform2D.IDENTITY)

static func arrow(ci: CanvasItem, p: Vector2, a: float, s: float, c: Color) -> void:
	var u := Vector2(0, -1).rotated(a)
	var v := Vector2(u.y, -u.x)
	ci.draw_colored_polygon(PackedVector2Array([p + u * s * 1.25 , p - u * s * 0.75 + v * s * 0.9 , p - u * s * 0.35, p - u * s * 0.75 - v * s * 0.9]), Color(0, 0, 0, 0.55))
	s *= 0.82
	ci.draw_colored_polygon(PackedVector2Array([p + u * s * 1.2, p - u * s * 0.75 + v * s * 0.85, p - u * s * 0.35, p - u * s * 0.75 - v * s * 0.85]), c)

static func dynamic(ci: CanvasItem, w: World, xf: Transform2D, rot: float, s: float) -> void:
	var at := func(p: Vector3) -> Vector2: return xf * Vector2(p.x, p.z)
	for c in w.cars:
		if not c.ai:
			var q: Vector2 = at.call(c.global_position)
			var u := Vector2(-sin(c.yaw), -cos(c.yaw)).rotated(rot) * s * 0.95
			ci.draw_line(q - u, q + u, Color(0, 0, 0, 0.6), s * 1.35)
			ci.draw_line(q - u * 0.85, q + u * 0.85, MapData.PAINTS[c.color_i % MapData.PAINTS.size()].lightened(0.35), s * 0.95)
	for p: Player in w.players.values():
		if p != w.me:
			arrow(ci, at.call(p.global_position), rot - p.yaw, s, World.COLORS[p.slot])
	if w.me:
		arrow(ci, at.call(w.me.global_position), rot - w.me.yaw, s * 1.2, World.COLORS[w.me.slot])

static func pin(ci: CanvasItem, p: Vector2, s: float, c: Color) -> void:
	ci.draw_circle(p, s, Color(0, 0, 0, 0.55))
	ci.draw_circle(p, s * 0.8, c)
	ci.draw_circle(p, s * 0.32, UiKit.INK)
