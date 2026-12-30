shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_always, shadows_disabled, fog_disabled;
// 影子车第一遍：只写深度，不上颜色。第二遍就只剩最外面一层
uniform int part = 0;                             // 1 车身 2 玻璃 3 摩托 4 轮子内饰
uniform sampler2D tm : filter_linear_mipmap_anisotropic, repeat_disable;

void vertex() {
	vec4 v = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	v.xyz *= 1.0 + 0.012 / max(length(v.xyz), 0.3);          // 往后让一厘米多，免得和第二遍抢
	POSITION = PROJECTION_MATRIX * v;
}

void fragment() {
	if (part == 1) {
		vec4 m = texture(tm, UV);
		if (m.a < 0.5 || m.r > 0.5) {
			discard;
		}
	} else if (part == 2 && texture(tm, UV).r < 0.5) {
		discard;
	}
	ALBEDO = vec3(0.0);
	ALPHA = 0.0;
}
