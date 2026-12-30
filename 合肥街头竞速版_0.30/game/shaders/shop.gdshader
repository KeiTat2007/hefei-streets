shader_type spatial;
render_mode specular_schlick_ggx;
// 底商：玻璃门面后面是真有进深的店堂。CUSTOM0 = (店型, 宽, 高, 随机)
uniform sampler2DArray in_tex : source_color, filter_linear_mipmap, repeat_enable;
varying flat vec4 c0;
void vertex() {
	c0 = CUSTOM0;
	TANGENT = normalize(cross(vec3(0.0, 1.0, 0.0), NORMAL));
	BINORMAL = cross(NORMAL, TANGENT);
}
float hash1(vec2 p) { return fract(sin(dot(p, vec2(12.99, 78.23))) * 43758.5); }
void fragment() {
	float W = c0.y, H = c0.z, sd = c0.w;
	int va = int(c0.x + 0.5);
	vec2 w = max(fwidth(UV), vec2(0.001));
	if (va == 8) {
		vec4 t = texture(in_tex, vec3(UV.x / 3.0, 1.0 - UV.y / H, 8.0));
		ALBEDO = t.rgb * 0.8;
		ROUGHNESS = 0.5;
		METALLIC = 0.35;
	} else {
		vec3 v = -vec3(dot(VIEW, TANGENT), dot(VIEW, BINORMAL), dot(VIEW, NORMAL));
		v.z = min(v.z, -0.06);
		float D = 3.4 + sd * 1.6;
		vec3 p = vec3(UV, 0.0);
		vec3 inv = 1.0 / (abs(v) + 1e-4);
		float tx = (v.x > 0.0 ? W - p.x : p.x) * inv.x;
		float ty = (v.y > 0.0 ? H - p.y : p.y) * inv.y;
		float tz = D * inv.z;
		float t = min(tx, min(ty, tz));
		vec3 q = p + v * t;
		float deep = clamp(-q.z / D, 0.0, 1.0);
		vec3 c;
		float e = 0.0;
		vec3 lampc = (va == 1 || va == 4 || va == 6) ? vec3(1.0, 0.84, 0.62) : vec3(0.95, 0.98, 1.0);
		if (t == tz) {
			vec4 b = texture(in_tex, vec3(q.x / max(3.2, W / floor(max(1.0, W / 3.4))), 1.0 - q.y / H, float(va)));
			c = b.rgb; e = b.a;
		} else if (t == tx) {
			vec4 b = texture(in_tex, vec3(-q.z / 3.4 + sd, 1.0 - q.y / H, float(va)));
			c = b.rgb * 0.72; e = b.a * 0.8;
		} else if (v.y > 0.0) {
			c = vec3(0.62);
			float s = step(abs(fract(-q.z / 1.4) - 0.5), 0.10) * step(0.12, fract(q.x / 1.6)) ;
			c = mix(c, vec3(1.0), s);
			e = 0.35 + s * 2.6;
		} else {
			vec2 g = floor(q.xz / 0.6);
			c = vec3(0.46, 0.43, 0.39) * (0.86 + 0.2 * hash1(g));
			e = 0.42;
		}
		c *= lampc;
		float fall = mix(0.62, 1.0, smoothstep(0.0, 0.5, deep));
		// 门面框架
		float n = max(2.0, floor(W / 1.15 + 0.5));
		float pw = W / n;
		float px = abs(fract(UV.x / pw + 0.5) - 0.5) * pw;
		float fr = 1.0 - smoothstep(0.03, 0.03 + w.x, px);
		fr = max(fr, 1.0 - smoothstep(0.05, 0.05 + w.x, min(UV.x, W - UV.x)));
		fr = max(fr, 1.0 - smoothstep(0.028, 0.028 + w.y, abs(UV.y - 2.25)));
		fr = max(fr, 1.0 - smoothstep(0.12, 0.12 + w.y, UV.y));
		fr = max(fr, step(H - 0.08, UV.y));
		bool open = fract(sd * 7.0) > 0.62 && (va == 1 || va == 4 || va == 0);
		float door = floor(n * 0.5) * pw;
		bool gap = open || (UV.x > door - pw && UV.x < door && UV.y < 2.22 && UV.y > 0.0 && fract(sd * 13.0) > 0.45);
		if (gap && UV.y < 2.22 && UV.x > 0.05 && UV.x < W - 0.05) { fr = 0.0; }
		vec3 fc = fract(sd * 3.0) > 0.5 ? vec3(0.34, 0.35, 0.36) : vec3(0.60, 0.61, 0.62);
		// 玻璃上贴的字和海报
		float stick = 0.0;
		vec2 pid = floor(vec2(UV.x / pw, 0.0));
		float ph = hash1(pid + sd * 31.0);
		vec2 pp = vec2(fract(UV.x / pw) * pw - pw * 0.5, UV.y - 1.35);
		if (ph > 0.60 && !gap) { stick = step(abs(pp.x), 0.26) * step(abs(pp.y), 0.36); }
		vec3 pcol = ph > 0.86 ? vec3(0.72, 0.10, 0.07) : (ph > 0.74 ? vec3(0.82, 0.66, 0.16) : vec3(0.80, 0.80, 0.76));
		pcol *= 0.7 + 0.5 * step(0.5, fract(pp.y * 9.0)) * step(abs(pp.x), 0.19);
		vec3 al = mix(mix(c * 0.28, pcol * 0.7, stick), fc, fr);
		ALBEDO = al;
		EMISSION = c * e * fall * 0.62 * (1.0 - fr) * (1.0 - stick);
		bool gl = !gap && fr < 0.5;
		ROUGHNESS = gl ? 0.05 : 0.55;
		SPECULAR = gl ? 0.7 : (gap ? 0.0 : 0.4);
		METALLIC = 0.0;
	}
}
