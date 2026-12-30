class_name WorldMats
## 场景材质表

static var cache := {}

static func T(n: String) -> Texture:
	return load("res://assets/tex/" + n)

static func get_mat(n: String) -> Material:
	if not cache.has(n):
		cache[n] = _make(n)
	return cache[n]

static func all(names: Array) -> Dictionary:
	var d := {}
	for n: String in names:
		d[n] = get_mat(n)
	return d

## 同一材质的分级版本：只在 [a, b) 米内显示
static func lod(n: String, a: float, b: float) -> Material:
	var k := "%s@%d-%d" % [n, a, b]
	if not cache.has(k):
		var m := get_mat(n)
		if m is ShaderMaterial and (m as ShaderMaterial).get_shader_parameter("sky_vis") != null:
			m = m.duplicate()
			(m as ShaderMaterial).set_shader_parameter("lod", Vector2(-1.0 if a <= 0.0 else a, b))
		cache[k] = m
	return cache[k]

static func lods(names: Array, a: float, b: float) -> Dictionary:
	var d := {}
	for n: String in names:
		d[n] = lod(n, a, b)
	return d

static func shader(f: String, texs := {}, vals := {}) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % f)
	m.set_shader_parameter("macro_tex", T("macro.png"))
	m.set_shader_parameter("sky_vis", T("ao.png"))
	for k: String in texs:
		m.set_shader_parameter(k, T(texs[k]))
	for k: String in vals:
		m.set_shader_parameter(k, vals[k])
	return m

static func emissive(c: Color, e: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c * 0.6
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = e
	return m

static func _make(n: String) -> Material:
	match n:
		"ground": return shader("ground", {"tex_c": "gnd_c.png", "tex_n": "gnd_n.png"})
		"facade": return shader("facade", {"wall_c": "wall_c.png", "wall_n": "wall_n.png", "win_tex": "win.png"})
		"inner": return shader("inner", {"wall_c": "wall_c.png"})
		"shade": return StandardMaterial3D.new()
		"signlit":
			var m := get_mat("sign").duplicate() as StandardMaterial3D
			m.emission_energy_multiplier = 1.1
			return m
		"water": return shader("water")
		"pond": return shader("pond")
		"shop": return shader("shop", {"in_tex": "shopin.png"})
		"flat", "hcore": return shader("flat")
		"mark": return shader("mark")
		"scooter": return shader("scooter")
		"bark": return shader("bark", {"tex_c": "bark_c.jpg"})
		"bark_p": return shader("bark", {"tex_c": "barkp_c.jpg"})
		"leaf": return shader("leaf", {"leaf_tex": "leafs.png"})
		"leafh": return shader("leaf", {"leaf_tex": "leafs.png"}, {"wind": 0.0, "bright": 0.9})
		"sign":
			var m := StandardMaterial3D.new()
			m.albedo_texture = T("signs.png")
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			m.alpha_scissor_threshold = 0.4
			m.roughness = 0.5
			m.emission_enabled = true
			m.emission_texture = T("signs.png")
			m.emission_energy_multiplier = 0.16
			return m
		"glass":
			var m := StandardMaterial3D.new()
			m.albedo_color = Color(0.10, 0.14, 0.16, 0.30)
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			m.roughness = 0.05
			m.metallic_specular = 0.8
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
			return m
		"wire":
			var m := StandardMaterial3D.new()
			m.albedo_color = Color(0.02, 0.02, 0.02)
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
			m.roughness = 0.9
			return m
		"net":
			# 球场围网：远处自然变成一层半透明的绿
			var im := Image.create(64, 64, true, Image.FORMAT_RGBA8)
			for y in 64:
				for x in 64:
					var a := absi((x + y) % 32 - 16) <= 1 or absi((x - y + 64) % 32 - 16) <= 1
					im.set_pixel(x, y, Color(0.10, 0.30, 0.20, 0.95 if a else 0.0))
			im.generate_mipmaps()
			var m := StandardMaterial3D.new()
			m.albedo_texture = ImageTexture.create_from_image(im)
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
			m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			m.roughness = 0.8
			return m
		"shopin":
			# 小卖部里满满的货
			var m := StandardMaterial3D.new()
			m.albedo_texture = _slice("shopin.png", 0)
			m.albedo_color = Color(0.8, 0.8, 0.8)
			m.emission_enabled = true
			m.emission_texture = m.albedo_texture
			m.emission_energy_multiplier = 0.35
			return m
		"glow_warm": return emissive(Color(1.0, 0.80, 0.52), 2.6)
		"glow_white": return emissive(Color(1.0, 0.97, 0.90), 2.2)
		"glow_red": return emissive(Color(1.0, 0.12, 0.06), 2.8)
		"glow_green": return emissive(Color(0.10, 1.0, 0.45), 2.2)
		"glow_amber": return emissive(Color(1.0, 0.62, 0.05), 2.4)
		"lamp_off": return emissive(Color(0.05, 0.05, 0.05), 0.0)
	if n.begins_with("p_"):
		var k := n.substr(2)
		var m := shader("prop")
		for q: Array in [["tex_c", "c"], ["tex_n", "n"], ["tex_r", "r"]]:
			var f := "res://assets/props/%s_%s" % [k, q[1]]
			m.set_shader_parameter(q[0], load(f + (".png" if ResourceLoader.exists(f + ".png") else ".jpg")))
		if k == "manhole":
			m.set_shader_parameter("gain", Vector3(0.42, 0.50, 0.60))
		if k == "plant":
			m.set_shader_parameter("cut", 0.4)
		return m
	push_error("没有材质 " + n)
	return StandardMaterial3D.new()

static func _slice(n: String, i: int) -> Texture2D:
	var im: Image = (T(n) as TextureLayered).get_layer_data(i)
	return ImageTexture.create_from_image(im)
