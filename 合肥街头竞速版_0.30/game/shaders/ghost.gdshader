shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix, shadows_disabled, fog_disabled;
// 影子车第二遍：半透明的壳，边缘亮，看得出车窗、灯和门缝。不随时间变，所以不会闪
uniform int part = 0;
uniform vec3 tint : source_color = vec3(0.5, 0.86, 1.0);
uniform float fade = 1.0;
uniform sampler2D ta : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tm : filter_linear_mipmap_anisotropic, repeat_disable;
varying vec3 wn;
varying flat int id;

void vertex() {
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	id = part == 3 ? clamp(int(UV2.x * 16.0), 0, 15) : 0;
}

void fragment() {
	float line = 0.0;                                // 门缝、格栅
	float lamp = 0.0;
	float dark = 0.0;                                // 玻璃、轮胎
	if (part == 1) {
		vec4 m = texture(tm, UV);
		if (m.a < 0.5 || m.r > 0.5) {
			discard;
		}
		vec4 a = texture(ta, UV);
		lamp = m.b * a.a;
		line = a.a * (1.0 - dot(a.rgb, vec3(0.3, 0.6, 0.1))) * (1.0 - lamp);
	} else if (part == 2) {
		if (texture(tm, UV).r < 0.5) {
			discard;
		}
		dark = 1.0;
	} else if (part == 3) {
		lamp = id == 6 || id == 7 ? 1.0 : 0.0;
		dark = id == 1 || id == 2 || id == 3 ? 0.7 : 0.0;
	} else if (part == 4) {
		dark = 0.75 * (1.0 - smoothstep(0.02, 0.35, dot(COLOR.rgb, vec3(0.33))));
	}
	float nv = clamp(abs(dot(normalize(NORMAL), VIEW)), 0.0, 1.0);
	float rim = pow(1.0 - nv, 2.0);
	float up = wn.y * 0.5 + 0.5;
	vec3 c = tint * tint * mix(0.30, 0.85, up);                     // 面上偏深，边上才亮：太阳底下的水泥地上也分得出来
	c = mix(c, tint * tint * 0.10, max(dark * 0.85, line * 0.75));
	c = mix(c, mix(tint, vec3(1.0), 0.45) * 1.25, clamp(max(rim * 0.95, lamp * 0.75), 0.0, 1.0));
	float al = mix(0.34, 0.44, up) + dark * 0.12 + line * 0.14 + lamp * 0.30;
	al = mix(al, 0.92, rim);
	ALBEDO = c;
	ALPHA = clamp(al, 0.0, 0.9) * fade * smoothstep(0.8, 3.2, -VERTEX.z);
}
