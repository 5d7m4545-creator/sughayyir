shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_back, specular_schlick_ggx;
// Glossy translucent turquoise jelly: vertex wobble driven by impacts/velocity, rim glow, inner bubbles.

uniform vec4 body_col : source_color = vec4(0.13, 0.86, 0.72, 1.0);
uniform vec4 deep_col : source_color = vec4(0.02, 0.42, 0.45, 1.0);
uniform vec4 rim_col : source_color = vec4(0.75, 1.0, 0.95, 1.0);
uniform float wobble = 0.0;          // 0..1 impact energy (decays on the CPU side)
uniform vec3 vel_local = vec3(0.0);  // velocity in local space for drag deformation
uniform float glow = 0.35;           // extra emission (lights-off sections)
uniform float hurt = 0.0;

varying vec3 lpos;

float hash(vec3 p) { return fract(sin(dot(p, vec3(17.1, 113.7, 51.3))) * 43758.5453); }

void vertex() {
	lpos = VERTEX;
	float t = TIME;
	float w = sin(VERTEX.y * 9.0 + t * 14.0) * 0.5 + sin(VERTEX.x * 7.0 - t * 11.0) * 0.5;
	VERTEX += NORMAL * w * 0.06 * wobble;
	// idle breathing + drag: the top lags behind the motion
	VERTEX += NORMAL * sin(t * 2.6 + VERTEX.y * 3.0) * 0.012;
	VERTEX -= vel_local * 0.035 * clamp(VERTEX.y + 0.5, 0.0, 1.5);
}

void fragment() {
	float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.2);
	// inner bubbles: a few drifting spheres sampled along the view ray (cheap fake)
	vec3 q = lpos * 3.2 + vec3(0.0, TIME * 0.35, 0.0);
	vec3 cell = floor(q);
	vec3 f = fract(q) - 0.5 - (vec3(hash(cell), hash(cell + 7.0), hash(cell + 13.0)) - 0.5) * 0.5;
	float bub = smoothstep(0.17, 0.13, length(f)) * step(0.55, hash(cell + 3.0));
	vec3 c = mix(deep_col.rgb, body_col.rgb, 0.45 + 0.55 * (1.0 - fres));
	c += bub * 0.25;
	c = mix(c, vec3(1.0, 0.25, 0.3), hurt * 0.6);
	ALBEDO = c;
	ROUGHNESS = 0.08;
	SPECULAR = 0.9;
	CLEARCOAT = 1.0;
	CLEARCOAT_ROUGHNESS = 0.05;
	EMISSION = rim_col.rgb * fres * 0.9 + body_col.rgb * glow + bub * vec3(0.4, 1.0, 0.9) * 0.3;
	ALPHA = clamp(0.72 + fres * 0.28, 0.0, 1.0);
}
