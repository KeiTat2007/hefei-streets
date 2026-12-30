// 全场景共用：整图天空可见度、宏观噪声
uniform sampler2D macro_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D sky_vis : filter_linear, repeat_disable;
uniform vec2 lod = vec2(-1.0, 1000000.0);      // 逐实例可见距离
const vec4 FULL = vec4(-1296.0, -432.0, 2304.0, 1304.0);      // 要和 layout.FULL 一样，烘焙时会核对

float hash1(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x * 97.31);
}
float sky(vec2 xz) {
	return texture(sky_vis, (xz - FULL.xy) / FULL.zw).r;
}
bool lod_out(mat4 model, mat4 cam) {
	float d = distance(model[3].xyz, cam[3].xyz);
	return d < lod.x || d >= lod.y;
}
