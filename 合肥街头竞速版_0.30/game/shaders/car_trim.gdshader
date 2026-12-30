shader_type spatial;
render_mode cull_disabled;
// 内饰、底盘、轮子：颜色在顶点上，粗糙和金属在 UV2
void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = UV2.x;
	METALLIC = UV2.y;
	SPECULAR = 0.4;
}
