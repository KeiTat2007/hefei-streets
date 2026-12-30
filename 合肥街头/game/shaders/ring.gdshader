shader_type spatial;
render_mode specular_disabled;
// 地图外一圈的远景：楼、路、树团。UV = (沿墙米数, 离地米数)，UV2.x = 1 是墙面，UV2.y = 每栋楼的随机数
varying flat vec2 k;

void vertex() {
	k = UV2;
}

float h(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x * 97.31);
}

void fragment() {
	vec3 c = COLOR.rgb;
	if (k.x > 0.5) {
		vec2 s = vec2(3.0 + 1.2 * k.y, 3.0);
		vec2 q = UV / s;
		vec2 f = fract(q), w = fwidth(q);
		vec2 a = smoothstep(vec2(0.22, 0.30) - w, vec2(0.22, 0.30) + w, f) * (1.0 - smoothstep(vec2(0.78, 0.80) - w, vec2(0.78, 0.80) + w, f));
		float g = mix(a.x * a.y, 0.28, clamp(max(w.x, w.y) * 1.6 - 0.3, 0.0, 1.0));
		c = mix(c, vec3(0.13, 0.16, 0.20) * (0.7 + 0.8 * h(floor(q) + k.y * 91.0)), g * 0.85);
		c *= 0.62 + 0.38 * smoothstep(0.0, 14.0, UV.y);
	}
	ALBEDO = c;
	ROUGHNESS = 0.95;
}
