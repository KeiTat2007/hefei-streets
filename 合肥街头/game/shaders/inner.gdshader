shader_type spatial;
render_mode cull_back;
// 室内和地下：灯光烘在顶点里。CUSTOM0 = (受光 rgb, 光泽)；UV 米；UV2 = (种类, 层高)
#include "world.gdshaderinc"
uniform sampler2DArray wall_c : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float sun_in = 1.0;
varying vec3 wp;
varying vec3 wn;
varying vec3 li;
varying float gl;

float grid(vec2 q, float w) {
	vec2 f = abs(fract(q) - 0.5), d = fwidth(q);
	vec2 g = smoothstep(0.5 - w - d, vec2(0.5 - w * 0.4), f);
	return max(g.x, g.y) * (1.0 - smoothstep(0.12, 0.6, max(d.x, d.y)));
}
void vertex() {
	wp = VERTEX;
	wn = NORMAL;
	li = CUSTOM0.rgb;
	gl = CUSTOM0.a;
}
void fragment() {
	int k = int(UV2.x + 0.5);
	float m1 = texture(macro_tex, UV * 0.031 + 0.2).r;
	float m3 = texture(macro_tex, UV * 0.27).r;
	vec3 a = COLOR.rgb;
	float r = 0.8;
	if (k == 0) {                       // 乳胶漆
		a *= 0.95 + 0.08 * m1;
	} else if (k == 1) {                // 抛光砖
		vec2 q = UV / 0.8;
		a *= (0.93 + 0.06 * hash1(floor(q)) + 0.05 * m3) * (1.0 - 0.38 * grid(q, 0.006));
		r = 0.18;
	} else if (k == 2) {                // 环氧地坪
		a *= 0.82 + 0.30 * m1 + 0.10 * m3;
		r = 0.12;
	} else if (k == 3) {                // 矿棉板吊顶
		vec2 q = UV / 0.6;
		a *= (0.95 + 0.05 * m3) * (1.0 - 0.22 * grid(q, 0.02));
	} else if (k == 4) {                // 木地板、木饰面
		vec2 q = vec2(UV.x / 0.16, UV.y / 1.4 + hash1(vec2(floor(UV.x / 0.16), 3.0)));
		float g = texture(macro_tex, vec2(UV.x * 1.9, UV.y * 0.11) + hash1(floor(q))).g;
		a *= (0.74 + 0.30 * hash1(floor(q)) + 0.22 * (g - 0.5)) * (1.0 - 0.45 * grid(q, 0.012));
		r = 0.42;
	} else if (k == 5) {                // 走廊 PVC 地胶，蓝边波浪
		float e = 0.42 + 0.22 * sin(UV.x * 0.8);
		float s = smoothstep(e - 0.01, e + 0.01, abs(fract(UV.y / 2.4) - 0.5) * 2.4 - 0.3);
		a = mix(a, vec3(0.08, 0.20, 0.42), s) * (0.92 + 0.12 * m3);
		r = 0.35;
	} else if (k == 6) {                // 木格栅
		float f = fract(UV.x / 0.12);
		float w = fwidth(UV.x / 0.12);
		a *= mix(mix(0.22, 1.0, smoothstep(0.30 - w, 0.34 + w, f) * (1.0 - smoothstep(0.96 - w, 1.0, f))), 0.72, smoothstep(0.2, 0.9, w));
	} else if (k == 7) {                // 沥青
		a *= 0.80 + 0.35 * m3 + 0.15 * m1;
		r = 0.85;
	} else if (k == 8) {                // 墙砖 0.6×0.3
		vec2 q = UV / vec2(0.6, 0.3);
		a *= (0.95 + 0.05 * hash1(floor(q))) * (1.0 - 0.30 * grid(q, 0.012));
		r = 0.25;
	} else if (k == 9) {                // 清水混凝土
		vec4 t = texture(wall_c, vec3(UV * 0.27, 4.0));
		a *= t.rgb * 1.25 * (0.85 + 0.25 * m1);
	} else if (k == 10) {               // 地毯
		a *= 0.86 + 0.24 * texture(macro_tex, UV * 2.7).r;
		r = 0.98;
	} else if (k == 11) {               // 运动木地板
		vec2 q = vec2(UV.x / 1.8 + hash1(vec2(floor(UV.y / 0.09), 7.0)), UV.y / 0.09);
		a *= (0.90 + 0.14 * hash1(floor(q))) * (1.0 - 0.12 * grid(q, 0.03));
		r = 0.22;
	} else if (k == 12) {               // 泳池水：焦散
		vec2 q = UV * 0.55;
		float t = TIME * 0.32;
		float c = texture(macro_tex, q * 0.31 + vec2(t * 0.05, t * 0.03)).r + texture(macro_tex, q * 0.43 - vec2(t * 0.04, -t * 0.05)).g;
		a *= 0.80 + 1.1 * pow(clamp(1.0 - abs(c - 1.0) * 3.2, 0.0, 1.0), 3.0);
		r = 0.05;
	} else if (k == 13) {               // 石材
		vec4 t = texture(wall_c, vec3(UV * 0.2778, 3.0));
		a *= mix(vec3(1.0), t.rgb * 1.5, 0.7);
		r = 0.55;
	} else {
		r = 0.32;
		a *= 0.94 + 0.1 * m3;
	}
	float up = step(0.7, wn.y);
	vec3 e = a * li;
	if (gl > 0.0 && up > 0.5) {
		// 光亮地面里灯盘的倒影：反射光打到天花板，按 3.4 米一盏估
		vec3 v = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
		vec3 rd = reflect(-v, vec3(0.0, 1.0, 0.0));
		vec2 h = wp.xz + rd.xz / max(rd.y, 0.05) * UV2.y + (vec2(m3, m1) - 0.5) * 0.35;
		vec2 f = abs(fract(h / 3.4) - 0.5) * 3.4;
		float s = (1.0 - smoothstep(0.1, 1.5, f.x)) * (1.0 - smoothstep(0.0, 1.35, f.y));
		s = mix(s, 0.10, smoothstep(0.02, 0.2, 1.0 - clamp(rd.y * 6.0, 0.0, 1.0)));
		float fr = 0.05 + 0.75 * pow(1.0 - clamp(v.y, 0.0, 1.0), 4.0);
		e += li * gl * fr * (s * 0.75 + 0.26);
	}
	ALBEDO = a;
	ROUGHNESS = r;
	SPECULAR = 0.3;
	EMISSION = e * 0.92;
	AO = 0.10;
	AO_LIGHT_AFFECT = 0.0;
}
void light() {
	if (LIGHT_IS_DIRECTIONAL && sun_in < 0.5) {
		DIFFUSE_LIGHT += vec3(0.0);
	} else {
		DIFFUSE_LIGHT += clamp(dot(NORMAL, LIGHT), 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI;
	}
}
