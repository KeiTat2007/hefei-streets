shader_type spatial;
render_mode cull_disabled;
// 树叶卡片：法线朝外让树冠看着蓬松，逆光透亮，风吹摆动
#include "world.gdshaderinc"
uniform sampler2D leaf_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float wind = 1.0;
uniform float bright = 1.0;
varying float shade;
varying vec3 wp;
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wp = w;
	float s = sin(TIME * 1.1 + w.x * 0.31 + w.z * 0.19) * 0.5 + sin(TIME * 2.7 + w.x * 1.7 + w.y * 1.3) * 0.20;
	VERTEX.x += s * 0.075 * wind * UV2.y;
	VERTEX.z += s * 0.055 * wind * UV2.y;
	shade = UV2.x;
	if (lod_out(MODEL_MATRIX, MAIN_CAM_INV_VIEW_MATRIX)) { VERTEX = vec3(0.0); }
}
void fragment() {
	vec4 t = texture(leaf_tex, UV);
	ALPHA = t.a;
	if (!IN_SHADOW_PASS) {
		// 镜头钻进树冠时，近处的叶子按网点淡出，不挡视线
		float n = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
		ALPHA *= step(n + 0.001, smoothstep(mix(0.2, 2.4, step(0.5, wind)), mix(0.7, 5.2, step(0.5, wind)), -VERTEX.z));
	}
	ALPHA_SCISSOR_THRESHOLD = 0.36;
	vec3 c = t.rgb * tint * COLOR.rgb * bright;
	ALBEDO = c * shade;
	ROUGHNESS = 0.62;
	SPECULAR = 0.22;
	if (!FRONT_FACING) { NORMAL = -NORMAL; }
	BACKLIGHT = c * (c.b > c.g ? vec3(1.0, 0.85, 0.9) : vec3(0.95, 1.05, 0.45)) * shade * 0.85;
	AO = 0.35 + 0.65 * shade * mix(sky(wp.xz), 1.0, 0.45);
	AO_LIGHT_AFFECT = 0.0;
}
