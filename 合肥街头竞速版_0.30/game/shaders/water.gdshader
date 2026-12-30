shader_type spatial;
render_mode blend_mix, cull_disabled, shadows_disabled;
// 泳池水面
#include "world.gdshaderinc"
void fragment() {
	float t = TIME * 0.06;
	vec2 a = texture(macro_tex, UV * 0.11 + vec2(t, t * 0.6)).rg - 0.5;
	vec2 b = texture(macro_tex, UV * 0.17 - vec2(t * 0.8, -t)).rg - 0.5;
	vec3 n = normalize(vec3((a.x + b.x) * 0.5, 1.0, (a.y + b.y) * 0.5));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	ALBEDO = vec3(0.10, 0.42, 0.52);
	EMISSION = vec3(0.05, 0.20, 0.26) + f * vec3(0.32, 0.40, 0.44) + pow(max(0.0, 1.0 - abs(a.x + b.y) * 7.0), 4.0) * 0.16;
	ALPHA = 0.38 + 0.45 * f;
	ROUGHNESS = 0.06;
	SPECULAR = 0.7;
}
