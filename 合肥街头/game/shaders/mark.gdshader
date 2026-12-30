shader_type spatial;
render_mode blend_mix, depth_draw_never;
// 路面标线，带磨损；远处微微抬高，避免和路面打架
#include "world.gdshaderinc"
varying vec3 wp;
void vertex() {
	wp = VERTEX;
	VERTEX.y += min(distance(CAMERA_POSITION_WORLD, wp) * 0.0009, 0.14);
}
void fragment() {
	float a = texture(macro_tex, wp.xz * 0.045).r;
	float b = texture(macro_tex, wp.xz * 0.9).g;
	float c = texture(macro_tex, wp.xz * 0.27 + 0.4).r;
	float wear = smoothstep(0.40, 0.92, a * 0.40 + b * 0.42 + c * 0.24);
	ALPHA = clamp(0.95 - wear * (0.55 + 0.45 * COLOR.a), 0.10, 1.0);
	ALBEDO = COLOR.rgb * (0.74 + 0.2 * b);
	ROUGHNESS = 0.62;
	AO = sky(wp.xz);
	AO_LIGHT_AFFECT = 0.0;
}
