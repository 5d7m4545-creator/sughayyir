shader_type spatial;
// Thin dark outline (inverted hull, constant width in pixels) so the white paper hero reads against any background:
// against the white paper balls in the bin, the pale floor, the night-blue wall (phone feedback: he looked like glass).
render_mode cull_front, unshaded, shadows_disabled;
uniform vec4 color : source_color = vec4(0.16, 0.11, 0.22, 1.0);
uniform float width = 2.2;      // pixels at 720p
void vertex() {
	vec4 clip = PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
	vec3 n = mat3(MODELVIEW_MATRIX) * NORMAL;
	vec2 off = (PROJECTION_MATRIX * vec4(n, 0.0)).xy;
	float l = length(off);
	if (l > 1e-5) off /= l;
	clip.xy += off * width * (VIEWPORT_SIZE.y / 720.0) / VIEWPORT_SIZE * 2.0 * clip.w;
	POSITION = clip;
}
void fragment() {
	ALBEDO = color.rgb;
}
