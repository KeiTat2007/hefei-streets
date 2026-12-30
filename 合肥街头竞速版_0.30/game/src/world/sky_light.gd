class_name SkyLight
extends Node3D
## 傍晚的天空、太阳和雾。首版只有这一个时段。

const SUN_AZ := 292.0     ## 从正北顺时针
const SUN_EL := 21.0
var sun: DirectionalLight3D
var env: Environment

func _ready() -> void:
	env = Environment.new()
	var sky := Sky.new()
	var pm := PanoramaSkyMaterial.new()
	pm.panorama = load("res://assets/sky/qwantani_late_afternoon_puresky_2k.hdr")
	pm.energy_multiplier = 0.85
	sky.sky_material = pm
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.sky_rotation = Vector3(0, deg_to_rad(216.0 - SUN_AZ), 0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 0.75
	env.ambient_light_color = Color(0.72, 0.76, 0.86)
	env.ambient_light_energy = 0.75
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_white = 5.0
	env.tonemap_exposure = 1.05
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_light_color = Color(0.80, 0.70, 0.60)
	env.fog_light_energy = 0.75
	env.fog_depth_begin = 60.0
	env.fog_depth_end = 620.0
	env.fog_depth_curve = 1.2
	env.fog_density = 0.72
	env.fog_sky_affect = 0.0
	env.glow_enabled = Settings.quality > 0
	env.glow_intensity = 0.45
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.15
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.06
	env.adjustment_saturation = 1.08
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	var az := deg_to_rad(SUN_AZ)
	var el := deg_to_rad(SUN_EL)
	var to_sun := Vector3(sin(az) * cos(el), sin(el), -cos(az) * cos(el))
	sun.look_at_from_position(Vector3.ZERO, -to_sun)
	sun.light_color = Color(1.0, 0.84, 0.64)
	sun.light_energy = 2.3
	sun.shadow_enabled = true
	sun.shadow_bias = 0.08
	sun.shadow_normal_bias = 2.4
	sun.shadow_opacity = 0.92
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_split_1 = 0.22
	sun.directional_shadow_blend_splits = false
	sun.directional_shadow_max_distance = [55.0, 90.0, 130.0][Settings.quality]
	add_child(sun)
