shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// 检查点光门：UV.y 从地面 0 到顶 1，UV2.x 0 光柱 1 光幕 2 顶上的横梁 3 远处才看得见的高光柱
uniform vec3 tint : source_color = vec3(0.3, 0.8, 0.9);
uniform float power = 1.0;
varying flat float part;
void vertex() {
	part = UV2.x;
}
void fragment() {
	float a;
	vec3 c = tint;
	float d = length(VERTEX);
	float near = clamp(d / 9.0 - 0.25, 0.0, 1.0);      // 贴近时淡掉，不糊住镜头
	if (part < 0.5) {
		float rim = abs(dot(NORMAL, VIEW));
		a = mix(0.95, 0.15, UV.y * UV.y) * (0.45 + 0.55 * rim);
		c = mix(tint, vec3(1.0), 0.45 * pow(rim, 3.0));
	} else if (part < 1.5) {
		float bars = 0.55 + 0.45 * step(0.5, fract(UV.y * 9.0 - TIME * 0.55));
		a = (0.26 * pow(1.0 - UV.y, 1.4) + 0.05) * bars + 0.40 * smoothstep(0.06, 0.0, UV.y);
	} else if (part < 2.5) {
		a = 0.95;
		c = mix(tint, vec3(1.0), 0.25);
	} else {
		float rim = abs(dot(NORMAL, VIEW));
		a = 0.42 * rim * (1.0 - UV.y) * smoothstep(45.0, 110.0, d);
	}
	ALBEDO = c;
	ALPHA = clamp(a * power, 0.0, 1.0) * near;
}
