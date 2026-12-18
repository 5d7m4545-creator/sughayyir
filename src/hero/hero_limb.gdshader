shader_type spatial;
// Pipe cleaners: red #D9262B / white spiral stripes from UV (fract(u+v) > 0.5), fuzzy sheen via rim.
uniform vec3 red : source_color = vec3(0.851, 0.149, 0.169);
uniform vec3 white : source_color = vec3(0.973, 0.957, 0.918);
uniform float hurt = 0.0;
void fragment() {
	float s = step(0.5, fract(UV.x + 1.0 - UV.y));
	vec3 c = mix(red, white, s);
	ALBEDO = mix(c, vec3(1.0), hurt * 0.7);
	EMISSION = vec3(1.0) * hurt * 0.6;
	ROUGHNESS = 0.95;
	RIM = 0.35; RIM_TINT = 0.3;
	BACKLIGHT = c * 0.15;
}
