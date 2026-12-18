shader_type spatial;
// The hero's paper (tools/blender/hero_paper.py mat_paper): notebook tile on UV, face/back decal on UV2 (alpha),
// fold edges lightened by COLOR.r (×0.22 toward #F7F3EA), baked AO in COLOR.g, crumple normal map, roughness 0.85.
uniform sampler2D tile : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D decal : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D nmap : hint_normal, filter_linear_mipmap, repeat_enable;
uniform bool use_vcol = true;
uniform float hurt : hint_range(0.0, 1.0) = 0.0;       // white flash on hit
uniform float wet : hint_range(0.0, 1.0) = 0.0;        // darker when wet
uniform float tear : hint_range(0.0, 3.0) = 0.0;       // damage stages: deeper creases
uniform float low_pulse = 0.0;                          // last heart: the drawn heart pulses red

void fragment() {
	vec3 c = texture(tile, UV).rgb;
	vec2 d_uv = UV2;
	vec4 d = vec4(0.0);
	if (d_uv.x >= 0.0 && d_uv.x <= 1.0 && d_uv.y >= 0.0 && d_uv.y <= 1.0) d = texture(decal, d_uv);
	vec3 dc = d.rgb;
	if (low_pulse > 0.0 && dc.b > dc.r * 1.6 && d.a > 0.5) dc = mix(dc, vec3(0.9, 0.12, 0.15), low_pulse);
	c = mix(c, dc, d.a);
	c *= vec3(1.0, 0.975, 0.92);                         // warm notebook paper, not cold white (reads as paper, not plastic)
	if (use_vcol) {
		c = mix(c, vec3(0.97, 0.93, 0.84), COLOR.r * 0.3);  // fold ridges catch the light
		c *= mix(1.0, COLOR.g, 1.0) * 0.92 + 0.08;         // creases darker: the crumple shows at a distance
	}
	c *= 1.0 - 0.35 * wet;
	ALBEDO = mix(c, vec3(1.0), hurt * 0.7);
	EMISSION = vec3(1.0) * hurt * 0.6 + c * vec3(1.0, 0.93, 0.8) * 0.14;   // a little warm self-light: paper, not cold glass
	ROUGHNESS = 0.95 - 0.3 * wet;
	SPECULAR = 0.18;
	BACKLIGHT = vec3(0.22, 0.17, 0.10);                  // thin paper lets warm light through
	NORMAL_MAP = texture(nmap, UV).rgb;
	NORMAL_MAP_DEPTH = 1.35 + 0.6 * tear;
	RIM = 0.12; RIM_TINT = 0.25;
}
