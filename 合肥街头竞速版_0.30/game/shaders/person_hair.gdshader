shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha;
// 头发片、睫毛
uniform sampler2D tc : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float cut = 0.0;

void fragment() {
	vec4 c = texture(tc, UV);
	float a = clamp((c.a - 0.12) * 1.5, 0.0, 1.0);
	ALBEDO = c.rgb;
	ALPHA = a;
	ROUGHNESS = 0.85;
	SPECULAR = 0.15;
	BACKLIGHT = c.rgb * 0.25;
}
