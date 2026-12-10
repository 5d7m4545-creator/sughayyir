// Shared look for every imported model (KayKit / Kenney prepared by tools/blender/prep_furniture.py):
// baked vertex colors (palette + AO), optional recolor of the saturated parts, warm rim light, optional glow.
shader_type spatial;
render_mode cull_back;

uniform vec4 tint : source_color = vec4(0.0);      // a > 0: recolor saturated parts to this hue
uniform vec4 rim_col : source_color = vec4(1.0, 0.82, 0.6, 1.0);
uniform float rim = 0.12;
uniform vec4 glow : source_color = vec4(0.0);      // a > 0: light, unsaturated parts glow (lamp shades)

void fragment() {
	vec3 c = COLOR.rgb;
	float mx = max(c.r, max(c.g, c.b));
	float mn = min(c.r, min(c.g, c.b));
	float sat = (mx - mn) / max(mx, 0.0001);
	if (tint.a > 0.0 && sat > 0.22) {
		vec3 t = tint.rgb / max(max(tint.r, max(tint.g, tint.b)), 0.0001);
		c = mix(c, t * mx, tint.a);
	}
	ALBEDO = c;
	ROUGHNESS = 0.78;
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	vec3 e = rim_col.rgb * f * rim;
	if (glow.a > 0.0 && sat < 0.2 && mx > 0.45) e += glow.rgb * glow.a;
	EMISSION = e;
}
