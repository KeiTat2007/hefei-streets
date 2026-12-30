shader_type spatial;
// 电动车：UV2.x 是调色板编号，0 号用实例颜色当车漆
#include "world.gdshaderinc"
const vec3 PC[13] = { vec3(1.0), vec3(0.022), vec3(0.020), vec3(0.016), vec3(0.50, 0.51, 0.53), vec3(0.75), vec3(0.80, 0.83, 0.86), vec3(0.42, 0.012, 0.010), vec3(0.70, 0.24, 0.012), vec3(0.55, 0.60, 0.65), vec3(0.085, 0.087, 0.092), vec3(0.012, 0.030, 0.045), vec3(0.72, 0.73, 0.72) };
const vec2 PM[13] = { vec2(0.28, 0.15), vec2(0.62, 0.0), vec2(0.90, 0.0), vec2(0.52, 0.0), vec2(0.36, 0.9), vec2(0.14, 1.0), vec2(0.10, 0.0), vec2(0.14, 0.0), vec2(0.16, 0.0), vec2(0.04, 1.0), vec2(0.50, 0.0), vec2(0.08, 0.0), vec2(0.45, 0.0) };
varying flat vec4 ic;
varying flat int id;
varying float h;
void vertex() {
	ic = COLOR;
	id = clamp(int(UV2.x * 16.0), 0, 12);
	h = VERTEX.y;
	if (lod_out(MODEL_MATRIX, MAIN_CAM_INV_VIEW_MATRIX)) { VERTEX = vec3(0.0); }
}
void fragment() {
	float dirt = (1.0 - smoothstep(0.12, 0.48, h)) * 0.35;
	ALBEDO = mix(PC[id] * (id == 0 ? ic.rgb : vec3(1.0)), vec3(0.15, 0.13, 0.11), dirt);
	ROUGHNESS = PM[id].x + dirt * 0.5;
	METALLIC = PM[id].y * (1.0 - dirt);
	SPECULAR = 0.5;
	CLEARCOAT = id == 0 ? 0.8 : 0.0;
	CLEARCOAT_ROUGHNESS = 0.08;
}
