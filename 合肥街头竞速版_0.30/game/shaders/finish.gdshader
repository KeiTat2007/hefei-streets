shader_type spatial;
render_mode cull_disabled;
// 起终点的黑白格
void fragment() {
	float c = mod(floor(UV.x) + floor(UV.y), 2.0);
	ALBEDO = mix(vec3(0.02), vec3(0.86), c);
	ROUGHNESS = 0.7;
	EMISSION = ALBEDO * 0.25;
}
