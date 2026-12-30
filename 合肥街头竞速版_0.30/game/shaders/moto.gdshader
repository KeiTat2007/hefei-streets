shader_type spatial;
render_mode cull_disabled;
// 摩托车：UV2.x 是调色板编号，0 号是车漆
instance uniform vec4 paint = vec4(0.8, 0.8, 0.8, 1.0);
instance uniform float head = 0.25;
instance uniform float brake = 0.0;
const vec3 PC[16] = { vec3(1.0), vec3(0.022), vec3(0.020), vec3(0.016), vec3(0.50, 0.51, 0.53), vec3(0.75), vec3(0.80, 0.83, 0.86), vec3(0.42, 0.012, 0.010), vec3(0.70, 0.24, 0.012), vec3(0.030, 0.036, 0.042), vec3(0.085, 0.087, 0.092), vec3(0.012, 0.030, 0.045), vec3(0.72, 0.73, 0.72), vec3(0.62, 0.38, 0.09), vec3(0.030, 0.032, 0.036), vec3(0.34, 0.26, 0.22) };
const vec2 PM[16] = { vec2(0.28, 0.25), vec2(0.62, 0.0), vec2(0.88, 0.0), vec2(0.60, 0.0), vec2(0.34, 0.9), vec2(0.14, 1.0), vec2(0.10, 0.0), vec2(0.14, 0.0), vec2(0.16, 0.0), vec2(0.04, 0.6), vec2(0.46, 0.5), vec2(0.08, 0.0), vec2(0.45, 0.0), vec2(0.26, 0.9), vec2(0.34, 0.3), vec2(0.30, 0.95) };
varying flat int id;
void vertex() {
	id = clamp(int(UV2.x * 16.0), 0, 15);
}
void fragment() {
	ALBEDO = PC[id] * (id == 0 ? paint.rgb : vec3(1.0));
	ROUGHNESS = PM[id].x;
	METALLIC = PM[id].y;
	SPECULAR = 0.5;
	CLEARCOAT = id == 0 || id == 14 ? 0.9 : 0.0;
	CLEARCOAT_ROUGHNESS = 0.06;
	if (!FRONT_FACING) {
		ALBEDO *= 0.25;
		CLEARCOAT = 0.0;
	}
	EMISSION = id == 6 ? vec3(0.95, 0.97, 1.0) * (0.25 + head * 3.5) : (id == 7 ? vec3(0.8, 0.03, 0.03) * (0.30 + brake * 3.2) : (id == 11 ? vec3(0.05, 0.22, 0.30) : vec3(0.0)));
}
