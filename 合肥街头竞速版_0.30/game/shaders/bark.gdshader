shader_type spatial;
// 树干：COLOR.a = 1 的部分刷了石灰水
#include "world.gdshaderinc"
uniform sampler2D tex_c : source_color, filter_linear_mipmap, repeat_enable;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (lod_out(MODEL_MATRIX, MAIN_CAM_INV_VIEW_MATRIX)) { VERTEX = vec3(0.0); }
}
void fragment() {
	vec3 c = texture(tex_c, UV).rgb;
	float n = texture(macro_tex, UV * vec2(1.3, 0.6) + wp.xz * 0.1).r;
	float lime = step(0.5, COLOR.a) * (1.0 - 0.75 * smoothstep(0.58, 0.78, n));
	c = mix(c * COLOR.rgb, vec3(0.74, 0.74, 0.71) * (0.55 + 0.75 * c.g), lime);
	ALBEDO = c;
	ROUGHNESS = 0.92;
	SPECULAR = 0.25;
	AO = mix(sky(wp.xz), 1.0, 0.25) * 0.9;
	AO_LIGHT_AFFECT = 0.0;
}
