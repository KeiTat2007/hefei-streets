shader_type spatial;
render_mode cull_disabled;
// 车身：漆面 + 展开贴图上的门缝、灯、格栅。mask: r 玻璃 g 光亮/金属 b 发光 a 保留(轮拱处挖掉)
uniform sampler2D ta : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tn : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tm : filter_linear_mipmap_anisotropic, repeat_disable;
uniform bool tinted = false;                      // 停着的车：颜色来自实例色
instance uniform vec4 paint = vec4(0.8, 0.8, 0.8, 1.0);
instance uniform float head = 0.25;               // 大灯
instance uniform float brake = 0.0;               // 刹车灯
instance uniform vec4 dent = vec4(0.0);           // 瘪的位置 x、车头 z、深浅、碎了哪边的灯
varying vec3 op;
varying vec4 ic;

void vertex() {
	op = VERTEX;
	if (dent.z > 0.0) {
		float d = distance(VERTEX, vec3(dent.x, 0.72, dent.y + 0.10));
		float k = smoothstep(0.62, 0.05, d);
		VERTEX += vec3(0.0, -0.35, 1.0) * dent.z * k * (0.8 + 0.4 * sin(VERTEX.x * 23.0 + VERTEX.y * 17.0));
	}
	ic = COLOR;
}

void fragment() {
	vec4 m = texture(tm, UV);
	if (m.a < 0.5 || m.r > 0.5) {
		discard;
	}
	vec4 a = texture(ta, UV);
	vec3 p = tinted ? ic.rgb : paint.rgb;
	if (!FRONT_FACING) {
		// 从车里看到的是内饰板
		ALBEDO = op.y > 1.15 ? vec3(0.30, 0.29, 0.27) : vec3(0.035, 0.035, 0.037);
		ROUGHNESS = 0.9;
		SPECULAR = 0.2;
	} else {
		float dirt = 1.0 - smoothstep(0.18, 0.62, op.y);
		vec3 c = mix(p, a.rgb, a.a);
		ALBEDO = mix(c, vec3(0.16, 0.14, 0.12), dirt * 0.30);
		float g = m.g;
		float metal = smoothstep(0.96, 1.0, g);
		// 漆面：金属漆底 + 清漆
		METALLIC = mix(0.30, metal * 0.95, a.a);
		ROUGHNESS = mix(0.30, mix(0.75, 0.06, g), a.a) + dirt * 0.30;
		SPECULAR = 0.5;
		CLEARCOAT = (1.0 - a.a) * (1.0 - dirt) * 0.9;
		CLEARCOAT_ROUGHNESS = 0.05;
		NORMAL_MAP = texture(tn, UV).rgb;
		float e = m.b * a.a;
		if (op.z < 0.0 && e > 0.02 && ((dent.w == 1.0 || dent.w == 3.0) && op.x < 0.0 || dent.w >= 2.0 && op.x > 0.0)) {
			e = 0.0;
			ALBEDO *= 0.22;
			ROUGHNESS = 0.6;
		}
		EMISSION = a.rgb * e * (op.z < 0.0 ? head * 4.0 : 0.35 + brake * 3.5);
	}
}
