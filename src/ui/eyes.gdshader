shader_type canvas_item;
// Intro POV: the screen is dark; the left half opens with the red button eye, the right with the teal one,
// then a funny double image wobbles and settles.
uniform sampler2D screen : hint_screen_texture, filter_linear;
uniform float left = 0.0;
uniform float right = 0.0;
uniform float wobble = 0.0;
void fragment() {
	vec2 uv = SCREEN_UV;
	vec3 a = texture(screen, uv).rgb;
	vec3 b = texture(screen, uv + vec2(0.04 * wobble * sin(TIME * 7.0), 0.01 * wobble)).rgb;
	vec3 c = mix(a, (a + b) * 0.5, wobble);
	// eyelid shapes: an ellipse per half that grows open
	vec2 p = uv - vec2(uv.x < 0.5 ? 0.25 : 0.75, 0.5);
	float open = uv.x < 0.5 ? left : right;
	if (open > 0.999 && (left > 0.999)) open = 1.0;
	float lid = length(p * vec2(2.0, 1.0 / max(open, 0.001)));
	float vis = open > 0.999 ? 1.0 : smoothstep(0.62, 0.55, lid);
	if (left > 0.999 && right > 0.999) vis = 1.0;
	COLOR = vec4(c * vis * (uv.x < 0.5 ? vec3(1.0, 0.9, 0.9) : vec3(0.9, 1.0, 1.0)), 1.0);
}
