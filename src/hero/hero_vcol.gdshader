shader_type spatial;
// Buttons and threads: colour lives in the vertex colour (hero_paper.py mat_vc).
uniform float rough = 0.3;
uniform float hurt = 0.0;
void fragment() {
	ALBEDO = mix(COLOR.rgb, vec3(1.0), hurt * 0.7);
	EMISSION = vec3(1.0) * hurt * 0.6;
	ROUGHNESS = rough;
	RIM = 0.3; RIM_TINT = 0.5;
	CLEARCOAT = 0.5; CLEARCOAT_ROUGHNESS = 0.2;
}
