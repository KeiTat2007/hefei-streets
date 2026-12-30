shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
void fragment() {
	float h = 1.0 - UV.y * 2.0;           // 侧面 UV.y 占上半张
	float up = clamp(UV.y * 2.0, 0.0, 1.0);
	float core = smoothstep(0.0, 0.85, abs(dot(NORMAL, VIEW)));   // 边缘淡出
	ALBEDO = vec3(1.0, 0.62, 0.20);
	float d = length(VERTEX);
	ALPHA = pow(up, 2.2) * core * core * 0.24 * (0.85 + 0.15 * sin(TIME * 3.0 + up * 9.0)) * smoothstep(1.5, 5.0, d);
}
