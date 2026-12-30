shader_type spatial;
// 地面：9 层贴图数组。CUSTOM0 = (层, 路半宽, 抬高, 贴图转角)；UV 米；路面 UV2 = (离路中线, 沿路里程)
#include "world.gdshaderinc"
uniform sampler2DArray tex_c : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray tex_n : filter_linear_mipmap, repeat_enable;
varying vec3 wp;
varying flat float ly;
varying flat float half_w;

const float SCALE[10] = { 0.25, 0.22, 0.60, 0.50, 0.33, 0.45, 0.26, 0.42, 0.8, 0.6 };
const float NAMT[10] = { 0.7, 0.8, 0.9, 0.8, 0.55, 1.1, 0.6, 1.0, 0.5, 0.25 };

void vertex() {
	wp = VERTEX;
	ly = CUSTOM0.x;
	half_w = CUSTOM0.y;
	float c = cos(CUSTOM0.w), s = sin(CUSTOM0.w);
	vec3 t = vec3(c, 0.0, s);
	TANGENT = normalize(t - NORMAL * dot(t, NORMAL));
	BINORMAL = cross(NORMAL, TANGENT);
}

void fragment() {
	int k = int(ly + 0.5);
	float layer = k == 9 ? 8.0 : float(k);
	vec2 uv = UV * SCALE[k];
	float dist = -VERTEX.z;
	vec4 c = texture(tex_c, vec3(uv, layer));
	float m1 = texture(macro_tex, wp.xz * 0.0117).r;
	float m2 = texture(macro_tex, wp.xz * 0.061 + 0.37).g;
	float m3 = texture(macro_tex, wp.xz * 0.31 + 0.11).r;
	vec3 a = c.rgb;
	float r = c.a;
	if (k == 7 || k == 0 || k == 6) {
		// 换个比例再叠一次，远处看不出平铺
		vec3 c2 = texture(tex_c, vec3(uv.yx * 0.27 + 0.13, layer)).rgb;
		a = mix(a, c2, 0.42);
	}
	a *= COLOR.rgb;
	if (k <= 1) { a *= vec3(0.94, 1.0, 1.09) * 1.06; }          // 夕阳偏黄，沥青底色往冷里调一点
	float ndepth = NAMT[k] * (1.0 - smoothstep(18.0, 60.0, dist));
	a *= 0.80 + 0.24 * m1 + 0.20 * m2;
	if (half_w > 0.0) {
		float lat = UV2.x, arc = UV2.y;
		// 轮迹磨得发亮，车道中间滴油发黑
		float lane = abs(fract((lat + 0.12) / 3.4 + (half_w > 5.0 ? 0.0 : 0.5)) - 0.5) * 3.4;
		float track = 1.0 - smoothstep(0.18, 0.62, abs(lane - 0.82));
		float oil = 1.0 - smoothstep(0.0, 0.5, abs(lane - 1.7));
		float streak = texture(macro_tex, vec2(lat * 0.21, arc * 0.013)).g;
		a *= 1.0 + 0.11 * track * streak - 0.17 * (1.0 - smoothstep(0.0, 0.42, lane)) * streak - 0.05 * oil;
		r = mix(r, r * 0.86, track);
		// 开挖后回填的长条补丁，四周有封缝
		vec2 pc = vec2((lat + 20.0) / 3.1, arc / 17.0);
		vec2 pid = floor(pc);
		float h = hash1(pid + 3.7);
		vec2 pf = (fract(pc) - 0.5) * vec2(3.1, 17.0);
		vec2 ph = vec2(0.55 + h * 4.0, 1.6 + fract(h * 91.0) * 5.5);
		float pd = max(abs(pf.x) - min(ph.x, 1.4), abs(pf.y) - ph.y) + (m3 - 0.5) * 0.10;
		float on = step(h, 0.13);
		float fw = fwidth(pd);
		a = mix(a, a * (0.66 + 0.30 * fract(h * 37.0)) * vec3(1.0, 1.0, 1.03), on * (1.0 - smoothstep(-fw, fw, pd)));
		a = mix(a, vec3(0.018), on * (1.0 - smoothstep(0.03, 0.05 + fw, abs(pd))) * 0.75);
		// 裂缝和灌缝胶
		float cr = texture(macro_tex, wp.xz * 0.043 + (m3 - 0.5) * 0.045).r;
		float cw = fwidth(cr) + 0.0012;
		float crack = (1.0 - smoothstep(0.0016, 0.0016 + cw, abs(cr - 0.5))) * step(0.5, m1);
		a = mix(a, vec3(0.016), crack * 0.62 * (1.0 - smoothstep(30.0, 75.0, dist)));
		// 路边积灰
		float edge = smoothstep(half_w - 0.75, half_w - 0.05, abs(lat));
		a = mix(a, vec3(0.105, 0.095, 0.080), edge * (0.32 + 0.40 * m3));
		r = mix(r, 0.95, edge * 0.6);
	} else if (k == 7) {
		// 草稀的地方露土
		float bare = smoothstep(0.54, 0.74, m2 * 0.62 + m3 * 0.40);
		a = mix(a, vec3(0.135, 0.098, 0.062) * (0.7 + 0.6 * m3), bare * 0.75);
		a *= mix(vec3(1.0), vec3(1.14, 1.04, 0.72), smoothstep(0.42, 0.72, m1) * 0.55);
		r = 0.95;
	} else if (k == 9) {
		r = 0.8;
		a *= 0.92 + 0.14 * m3;
	} else {
		// 铺装上的口香糖印、水渍、松动砖
		float spot = smoothstep(0.70, 0.86, m3) * 0.20 + smoothstep(0.55, 0.80, m2) * 0.13;
		a *= 1.0 - spot;
		if (k == 2 || k == 3) {
			float h = hash1(floor(UV * vec2(1.7, 3.1)));
			a *= 0.94 + 0.10 * h;
		}
	}
	float vis = sky(wp.xz);
	ALBEDO = a * mix(0.80, 1.0, vis);
	ROUGHNESS = clamp(r, 0.08, 1.0);
	NORMAL_MAP = texture(tex_n, vec3(uv, layer)).rgb;
	NORMAL_MAP_DEPTH = ndepth;
	SPECULAR = 0.42;
	AO = mix(0.10, 1.0, vis);
	AO_LIGHT_AFFECT = 0.0;
}
