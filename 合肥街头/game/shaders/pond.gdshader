shader_type spatial;
render_mode blend_mix, shadows_disabled;
// 校园里的湖面：偏绿、不透底，斜看反天光
#include "world.gdshaderinc"
void fragment() {
	float t = TIME * 0.035;
	vec2 a = texture(macro_tex, UV * 0.09 + vec2(t, t * 0.6)).rg - 0.5;
	vec2 b = texture(macro_tex, UV * 0.21 - vec2(t * 0.8, -t)).rg - 0.5;
	vec3 n = normalize(vec3((a.x + b.x) * 0.10, 1.0, (a.y + b.y) * 0.10));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0);
	ALBEDO = mix(vec3(0.045, 0.075, 0.055), vec3(0.075, 0.11, 0.07), a.x + 0.5);
	EMISSION = f * vec3(0.05, 0.07, 0.08);
	ROUGHNESS = 0.16;
	SPECULAR = 0.35;
}
