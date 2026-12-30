shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// 地面引导箭头：颜色由程序按要不要刹车给
varying vec4 ic;
void vertex() {
	ic = COLOR;
}
void fragment() {
	float d = length(VERTEX);
	ALBEDO = ic.rgb;
	ALPHA = ic.a * smoothstep(3.0, 9.0, d) * (1.0 - smoothstep(95.0, 135.0, d));
}
