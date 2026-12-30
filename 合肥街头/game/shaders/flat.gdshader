shader_type spatial;
// 顶点色小物件，COLOR.a = 粗糙度
#include "world.gdshaderinc"
uniform float metal_cut = 0.42;
varying vec3 wp;
varying vec3 wn;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = mat3(MODEL_MATRIX) * NORMAL;
	if (lod_out(MODEL_MATRIX, MAIN_CAM_INV_VIEW_MATRIX)) { VERTEX = vec3(0.0); }
}
void fragment() {
	float m = texture(macro_tex, (wp.xz + wp.y * vec2(0.7, 1.1)) * 0.21).r;
	ALBEDO = COLOR.rgb * (0.84 + 0.30 * m);
	ROUGHNESS = clamp(COLOR.a + (m - 0.5) * 0.12, 0.05, 1.0);
	METALLIC = COLOR.a < metal_cut ? 0.55 : 0.0;
	float vis = mix(sky(wp.xz + normalize(wn + vec3(1e-4)).xz * 0.8), 1.0, clamp((wp.y - 4.0) / 24.0, 0.0, 0.9));
	AO = wn.y < -0.5 ? vis * 0.45 : vis;
	AO_LIGHT_AFFECT = 0.0;
}
