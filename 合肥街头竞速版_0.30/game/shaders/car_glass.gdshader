shader_type spatial;
render_mode cull_disabled, depth_draw_never;
uniform sampler2D tm : filter_linear_mipmap_anisotropic, repeat_disable;

void fragment() {
	float g = texture(tm, UV).r;
	if (g < 0.5) {
		discard;
	}
	float f = pow(1.0 - abs(dot(NORMAL, VIEW)), 3.0);
	ALBEDO = vec3(0.012, 0.018, 0.018);
	ALPHA = FRONT_FACING ? mix(0.58, 0.92, f) : 0.22;
	ROUGHNESS = 0.03;
	SPECULAR = 0.75;
	METALLIC = 0.0;
}
