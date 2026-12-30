shader_type spatial;
// 人物的身体和头。身体贴图 alpha：0=皮肤 0.27=原样 1=可换色的上衣；头部贴图 alpha=粗糙度
uniform sampler2D tc : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tn : hint_normal, filter_linear_mipmap, repeat_disable;
uniform bool head = false;
uniform vec3 mean_top = vec3(0.5);
instance uniform vec4 top = vec4(0.0);          // rgb=上衣颜色 a=换色强度
instance uniform vec3 tone = vec3(1.0);         // 肤色微调

void fragment() {
	vec4 c = texture(tc, UV);
	vec3 a = c.rgb;
	float skin;
	float rough;
	if (head) {
		// 头发很暗，皮肤偏亮；左下角是眼球和口腔
		float l = dot(a, vec3(0.3, 0.6, 0.1));
		skin = smoothstep(0.035, 0.11, l) * smoothstep(1.12, 1.35, a.r / max(a.b, 0.01));
		rough = mix(0.82, 0.40 + c.a * 0.42, skin);
		if (UV.y > 0.80 && UV.x < 0.37) {
			skin = 0.3;
			rough = UV.x > 0.16 ? 0.22 : 0.4;
			a *= UV.x > 0.16 ? 0.92 : 0.8;
		} else {
			a = mix(a, a * tone, skin);
		}
		// 头发上一道柔光
		SPECULAR = mix(0.16, 0.40, skin);
	} else {
		skin = 1.0 - smoothstep(0.06, 0.24, c.a);
		float t = smoothstep(0.32, 0.92, c.a) * top.a;
		vec3 q = a / max(mean_top, vec3(0.02));
		a = mix(a, min(q, vec3(2.4)) * top.rgb, t);
		a = mix(a, a * tone, skin);
		rough = mix(0.86, 0.50, skin);
		SPECULAR = mix(0.28, 0.42, skin);
	}
	ALBEDO = a;
	ROUGHNESS = rough;
	NORMAL_MAP = texture(tn, UV).rgb;
	NORMAL_MAP_DEPTH = head ? 0.9 : 1.15;
	// 皮肤透一点红光，背光面不发灰
	BACKLIGHT = skin * a * vec3(0.24, 0.10, 0.06);
	// 布料和头发的轮廓毛边
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0);
	ALBEDO += a * f * 0.35 * (1.0 - skin);
}
