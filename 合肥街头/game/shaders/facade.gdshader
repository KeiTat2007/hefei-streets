shader_type spatial;
// 立面。UV = (沿墙米数, 离本段底边米数)；UV2 = (墙面贴图层, 层数)；CUSTOM0 = (类型, 开间, 层高, 随机种子)
#include "world.gdshaderinc"
uniform sampler2DArray wall_c : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray wall_n : filter_linear_mipmap, repeat_enable;
uniform sampler2DArray win_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform float lit = 0.10;
varying vec3 wp;
varying flat vec4 c0;
varying flat vec2 c1;
varying flat vec3 wn;
const float WS[8] = { 0.25, 0.3334, 0.62, 0.2778, 0.27, 0.32, 0.3334, 0.36 };

float boxm(vec2 p, vec2 lo, vec2 hi, vec2 w) {
	vec2 a = smoothstep(lo - w, lo + w, p) * (1.0 - smoothstep(hi - w, hi + w, p));
	return a.x * a.y;
}

void vertex() {
	wp = VERTEX;
	wn = NORMAL;
	c0 = CUSTOM0;
	c1 = UV2;
	if (abs(NORMAL.y) > 0.7) {
		TANGENT = normalize(vec3(1.0, 0.0, 0.0) - NORMAL * NORMAL.x);
	} else {
		TANGENT = normalize(cross(vec3(0.0, 1.0, 0.0), NORMAL));
	}
	BINORMAL = cross(NORMAL, TANGENT);
}

void fragment() {
	int ty = int(c0.x + 0.5);
	float bw = c0.y, fh = c0.z, seed = c0.w;
	float dist = -VERTEX.z;
	int wl = int(c1.x + 0.5);
	vec2 wuv = vec2(UV.x, -UV.y) * WS[wl];
	if (abs(wn.y) > 0.7) { wuv = UV * WS[wl]; }
	vec4 wt = texture(wall_c, vec3(wuv, float(wl)));
	vec3 nmap = texture(wall_n, vec3(wuv, float(wl))).rgb;
	float m1 = texture(macro_tex, UV * 0.023 + seed).r;
	float m2 = texture(macro_tex, vec2(UV.x * 0.19, UV.y * 0.021) + seed * 3.1).g;
	float m3 = texture(macro_tex, UV * 0.23 + seed).r;
	vec3 wall = wt.rgb * COLOR.rgb;
	// 学生公寓：实拍是平整的橙红色面砖，不要深棕砖的明暗
	if (wl == 2 && COLOR.b < 0.12) { wall = COLOR.rgb * mix(1.0, dot(wt.rgb, vec3(1.6)), 0.45); }
	float rough = wt.a;
	float metal = wl == 7 ? 0.25 : 0.0;
	vec3 emi = vec3(0.0);
	float ndepth = 1.0 - smoothstep(20.0, 70.0, dist);
	float spec = 0.45;

	if (ty == 13) {
		// 直立锁边金属屋面
		float f = abs(fract(UV.x / 0.62) - 0.5) * 0.62;
		float w = fwidth(UV.x);
		float seam = 1.0 - smoothstep(0.018, 0.034 + w, abs(f - 0.29));
		wall *= (0.86 + 0.20 * m2) * (1.0 - 0.34 * seam * (1.0 - smoothstep(0.1, 0.5, w)));
		rough = 0.42 + 0.2 * m1;
		metal = 0.15;
	} else if (ty == 14) {
		// 食堂地砖：抛光浅色，暗缝
		vec2 q = UV / 0.8;
		vec2 f = abs(fract(q) - 0.5);
		vec2 w = fwidth(q);
		float g = smoothstep(0.492 - w.x, 0.497, f.x) + smoothstep(0.492 - w.y, 0.497, f.y);
		wall = COLOR.rgb * (0.86 + 0.10 * hash1(floor(q)) + 0.08 * m3) * (1.0 - 0.45 * clamp(g, 0.0, 1.0) * (1.0 - smoothstep(0.1, 0.5, w.x)));
		rough = 0.20 + 0.12 * m3;
		ndepth = 0.0;
	} else {
		// 雨水污渍和墙脚返潮
		float old = wl == 0 ? 1.0 : (wl == 3 || wl == 7 ? 0.35 : 0.65);
		float stain = smoothstep(0.46, 0.86, m2) * 0.34 + (1.0 - m1) * 0.16;
		wall *= 1.0 - stain * old;
		if (abs(wn.y) < 0.7) {
			wall *= 0.80 + 0.20 * smoothstep(0.0, 1.6, UV.y);
		} else {
			wall *= 0.72 + 0.36 * m1;
		}
	}

	bool holes = ty >= 1 && ty <= 12 && ty != 10 && UV.y < c1.y * fh && UV.y > 0.0;
	if (holes) {
		vec2 pm = UV;
		if (ty == 3) { pm.y += fh * 0.5; }
		vec2 id = floor(pm / vec2(bw, fh));
		vec2 f = pm - id * vec2(bw, fh);
		vec2 w = max(fwidth(UV), vec2(0.001));
		float ff = clamp(max(w.x, w.y) * 3.2 - 0.35, 0.0, 1.0);
		float h1 = hash1(id + seed * 57.0);
		float h2 = hash1(id * 1.7 + seed * 23.0 + 9.0);
		float cx = bw * 0.5;
		vec4 wr;                      // 左 下 右 上，单位米
		float pane = 0.9;             // 窗扇宽
		float deep = 0.14;
		float bar = 0.028;
		vec3 frame = vec3(0.62, 0.63, 0.62);
		int lay = int(h1 * 8.99);
		if (ty == 1) { float hw = min(0.92, bw * 0.31); wr = vec4(cx - hw, 0.9, cx + hw, 2.42); }
		else if (ty == 2) { wr = vec4(cx - 0.42, 1.2, cx + 0.42, 2.32); pane = 0.42; }
		else if (ty == 3) { wr = vec4(cx - 0.62, 0.95, cx + 0.62, 2.2); pane = 0.62; }
		else if (ty == 4 || ty == 12) { wr = vec4(0.07, 1.08, bw - 0.07, fh - 0.34); pane = (bw - 0.14) / max(1.0, floor(bw / 0.85)); deep = 0.05; }
		else if (ty == 5) { wr = vec4(0.0, 0.95, bw, fh - 0.62); pane = bw / 3.0; deep = 0.16; lay = 9 + int(h1 * 3.99); frame = vec3(0.30, 0.31, 0.32); }
		else if (ty == 6) { wr = vec4(0.0, 0.0, bw, fh); pane = bw; deep = 0.03; bar = 0.035; lay = 9 + int(h1 * 3.99); frame = vec3(0.13, 0.14, 0.15); }
		else if (ty == 7) { wr = vec4(cx - 1.10, 0.52, cx + 1.10, 2.78); pane = 0.733; lay = 13 + int(h1 * 2.99); deep = 0.2; }
		else if (ty == 8) { wr = vec4(cx - bw * 0.29, 0.72, cx + bw * 0.29, fh - 0.55); pane = bw * 0.29; deep = 0.34; lay = 9 + int(h1 * 3.99); frame = vec3(0.16, 0.17, 0.18); }
		else if (ty == 9) { wr = vec4(0.36, 0.92, bw - 0.36, fh - 0.62); pane = (bw - 0.72) / 3.0; lay = 9 + int(h1 * 3.99); deep = 0.2; }
		else { wr = vec4(9.0, 9.0, 9.1, 9.1); }

		// 墙面本身的分格和线脚
		if (ty == 4 || ty == 12) {
			// 封闭阳台：下半截栏板，刷成各家不同的颜色
			vec3 p1 = mix(vec3(0.80, 0.79, 0.74), mix(vec3(0.56, 0.60, 0.62), vec3(0.74, 0.62, 0.48), step(0.5, h2)), step(0.55, h1));
			wall = mix(wall, wall * 0.35 + p1 * wt.rgb * 0.62, step(0.12, f.y) * step(f.y, 1.02));
			wall *= mix(1.0, 0.62, boxm(f, vec2(-1.0, fh - 0.14), vec2(99.0, fh + 1.0), w));
			frame = mix(vec3(0.70, 0.71, 0.71), vec3(0.36, 0.40, 0.42), step(0.6, h2));
		} else if (ty == 7) {
			// 学生公寓：一间两扇窗，窗间一道暗红竖槽，层间细线，顶层窗间刷浅黄(2020-11 航拍)
			// 两扇窗一组，中间一条镂空砖花格；大面是整块橙红面板，层间细缝(学校街景全景 2021-10-13)
			float od = step(0.5, fract(id.x * 0.5) * 2.0);
			float slot = mix(boxm(f, vec2(bw - 0.27, 0.10), vec2(bw + 1.0, fh - 0.16), w), boxm(f, vec2(-1.0, 0.10), vec2(0.27, fh - 0.16), w), od);
			vec2 pg = abs(fract(vec2(UV.x, f.y) / 0.135) - 0.5);
			float ph = step(max(pg.x, pg.y), 0.30) * (1.0 - smoothstep(0.02, 0.07, w.y));
			wall = mix(wall, wall * vec3(0.66, 0.42, 0.40) * mix(1.0, 0.45, ph), clamp(slot, 0.0, 1.0));
			wall *= 1.0 - 0.16 * boxm(f, vec2(-1.0, fh - 0.05), vec2(99.0, fh + 1.0), w);
			frame = vec3(0.16, 0.17, 0.19);
			if (c1.y > 2.5 && id.y > c1.y - 1.5) { wall = mix(wall, vec3(0.66, 0.58, 0.40) * (0.9 + 0.2 * m3), 1.0 - step(fh - 0.42, f.y)); }
		} else if (ty == 9) {
			float band = boxm(f, vec2(-1.0, fh - 0.62), vec2(99.0, fh - 0.42), w);
			wall = mix(wall, wall * 0.74, band);
		} else if (ty == 11) {
			vec2 g = abs(fract(vec2(f.x / (bw / 5.0), f.y / (fh / 3.0))) - 0.5);
			float j = max(smoothstep(0.485 - w.x, 0.49, g.x), smoothstep(0.485 - w.y, 0.49, g.y));
			wall = COLOR.rgb * (0.72 + 0.10 * m1) * (1.0 - 0.6 * j * (1.0 - ff));
			rough = 0.38; metal = 0.3;
		} else if (ty == 1 || ty == 2) {
			// 窗台板
			float sill = boxm(f, vec2(wr.x - 0.08, wr.y - 0.09), vec2(wr.z + 0.08, wr.y), w);
			wall = mix(wall, vec3(0.62, 0.61, 0.58) * wt.rgb, sill);
			float drip = boxm(f, vec2(wr.x, wr.y - 0.75), vec2(wr.z, wr.y - 0.09), vec2(0.12, 0.2)) * (0.4 + 0.6 * m2);
			wall *= 1.0 - 0.26 * drip;
		}

		if (ty != 11) {
			// 视线折算到窗平面：窗框缩在墙里，能看到侧壁
			vec3 v = vec3(dot(VIEW, TANGENT), dot(VIEW, BINORMAL), max(dot(VIEW, NORMAL), 0.16));
			vec2 sl = -v.xy / v.z * (1.0 - smoothstep(50.0, 95.0, dist));
			vec2 g = f + sl * deep;
			float hole = boxm(f, wr.xy, wr.zw, w);
			float in_g = ty == 5 ? smoothstep(wr.y - w.y, wr.y + w.y, g.y) * (1.0 - smoothstep(wr.w - w.y, wr.w + w.y, g.y)) : boxm(g, wr.xy, wr.zw, w);
			if (ty == 6) { in_g = 1.0; g = f + sl * 0.02; }
			vec2 ws = wr.zw - wr.xy;
			vec2 e = g - wr.xy;
			// 窗扇和边框
			float px = abs(fract(e.x / pane + 0.5) - 0.5) * pane;
			float ey = min(e.y, ws.y - e.y);
			float fr = 1.0 - smoothstep(bar, bar + w.x, px);
			fr = max(fr, 1.0 - smoothstep(bar, bar + w.y, ey));
			if (ty == 4 || ty == 12 || ty == 5 || ty == 9 || ty == 7) {
				fr = max(fr, 1.0 - smoothstep(bar * 0.8, bar * 0.8 + w.y, abs(e.y - ws.y * 0.70)));
			}
			// 玻璃后面的帘子和屋里
			vec2 r = (e + sl * 0.38) / ws;
			if (ty == 5 || ty == 6) { r.x = fract((UV.x + sl.x * 0.38) / (bw * (ty == 6 ? 2.0 : 1.0))); }
			r = clamp(r, 0.01, 0.99);
			vec4 rm = texture(win_tex, vec3(r.x, 1.0 - r.y, float(lay)));
			float on = step(h2, lit * (ty == 6 || ty == 5 || ty == 9 ? 2.2 : 1.0));
			bool lamp = lay == 7 || lay == 8 || lay == 11 || lay == 14;
			vec3 glass = rm.rgb * (lamp && on < 0.5 ? 0.30 : 1.0);
			float gm = 0.0;
			if (ty == 6) {
				// 幕墙：镀膜玻璃，楼板位置是不透的
				float sp = 1.0 - smoothstep(0.75 - w.y, 0.75 + w.y, f.y);
				glass = mix(glass * 0.45 + COLOR.rgb * 0.10, COLOR.rgb * 0.22, sp);
				glass *= 0.86 + 0.28 * h1;
				gm = 0.62;
			} else if (ty == 5 || ty == 8) {
				glass = glass * 0.7 + vec3(0.02, 0.035, 0.04);
				gm = 0.30;
			}
			if (ty == 7) { glass = mix(glass, vec3(0.055, 0.075, 0.11), 0.72 * (1.0 - smoothstep(0.80, 0.82, e.y)) * step(0.0, e.y)); }
			vec3 wc = mix(glass, frame * (0.75 + 0.2 * m3), fr);
			float shade = 1.0 - 0.62 * (1.0 - smoothstep(0.0, 0.26, (wr.w - f.y))) * step(0.06, deep);
			vec3 rev = wall * mix(0.42, 0.86, step(f.y, wr.y + (g.y < wr.y ? 9.0 : 0.0)) * step(g.y, wr.y));
			vec3 inside = mix(rev, wc * shade, in_g);
			wall = mix(wall, inside, hole);
			float gl = hole * in_g * (1.0 - fr);
			rough = mix(rough, mix(0.55, 0.055 + 0.05 * h1, 1.0 - fr), hole * in_g);
			metal = mix(metal, gm, gl);
			spec = mix(spec, 0.85, gl);
			nmap = mix(nmap, vec3(0.5, 0.5, 1.0), hole);
			// 每块玻璃装得都有一点点歪，倒影才会碎
			vec2 tilt = (vec2(hash1(id * 3.1 + floor(e.x / pane)), hash1(id * 5.3 + floor(e.x / pane) + 4.0)) - 0.5) * (ty == 6 ? 0.018 : 0.035);
			nmap.xy += tilt * gl;
			emi = rm.rgb * rm.a * on * gl * (lamp ? 2.0 : 0.0);
		}
	}
	float vis = sky(wp.xz + wn.xz * 2.2);
	float hh = clamp((wp.y - 2.0) / 22.0, 0.0, 1.0);
	vis = mix(vis, 1.0, hh * hh * 0.8 + 0.1);
	if (abs(wn.y) > 0.7) { vis = wn.y > 0.0 ? 1.0 : 0.30; }
	if (ty == 14) { vis = 0.75; }
	ALBEDO = wall;
	ROUGHNESS = clamp(rough, 0.04, 1.0);
	METALLIC = metal;
	SPECULAR = spec;
	NORMAL_MAP = nmap;
	NORMAL_MAP_DEPTH = max(ndepth, 0.0) * 0.8 + (holes ? 0.2 : 0.0);
	EMISSION = emi;
	AO = vis;
	AO_LIGHT_AFFECT = 0.0;
}
