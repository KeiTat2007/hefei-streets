shader_type spatial;
// 写实贴图道具：漫反射、法线、ARM(遮蔽 粗糙 金属)，按实例颜色染色
#include "world.gdshaderinc"
uniform sampler2D tex_c : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D tex_n : hint_normal, filter_linear_mipmap;
uniform sampler2D tex_r : filter_linear_mipmap;
uniform float cut = 0.0;
uniform vec3 gain = vec3(1.0);
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (lod_out(MODEL_MATRIX, MAIN_CAM_INV_VIEW_MATRIX)) { VERTEX = vec3(0.0); }
}
void fragment() {
	vec4 c = texture(tex_c, UV);
	if (cut > 0.0 && c.a < cut) { discard; }
	vec3 r = texture(tex_r, UV).rgb;
	ALBEDO = c.rgb * COLOR.rgb * gain;
	NORMAL_MAP = texture(tex_n, UV).rgb;
	ROUGHNESS = r.g;
	METALLIC = r.b;
	AO = r.r * mix(sky(wp.xz), 1.0, clamp((wp.y - 4.0) / 24.0, 0.0, 0.9));
	AO_LIGHT_AFFECT = 0.0;
}
