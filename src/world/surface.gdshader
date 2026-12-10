shader_type spatial;
// Procedural room materials in world space (works on merged meshes without UVs).
// kind: 0 wood planks, 1 fabric weave, 2 paper, 3 carpet, 4 plastic, 5 cardboard

uniform vec4 col_a : source_color = vec4(0.8, 0.55, 0.35, 1.0);
uniform vec4 col_b : source_color = vec4(0.6, 0.38, 0.22, 1.0);
uniform int kind = 0;
uniform float uv_scale = 1.0;

varying vec3 wpos;
varying vec3 wnrm;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { return noise(p) * 0.6 + noise(p * 2.03) * 0.28 + noise(p * 4.1) * 0.12; }

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 an = abs(wnrm);
	vec2 p = an.y > max(an.x, an.z) ? wpos.xz : (an.x > an.z ? wpos.zy : wpos.xy);
	p *= uv_scale;
	float t = 0.0; float rough = 0.8; float bump = 0.0;
	if (kind == 0) { // wood planks with grain
		float row = floor(p.y / 1.6);
		float off = hash(vec2(row, 3.0)) * 7.0;
		float seam = smoothstep(0.0, 0.05, fract(p.y / 1.6)) * smoothstep(0.0, 0.03, fract((p.x + off) / 9.0));
		float grain = fbm(vec2(p.x * 0.35 + off, p.y * 6.0 + row * 3.0));
		t = clamp(grain * 0.9 + hash(vec2(row, floor((p.x + off) / 9.0))) * 0.35, 0.0, 1.0);
		t = mix(1.0, t, seam);
		rough = 0.55 + grain * 0.25; bump = (1.0 - seam) * 0.5;
	} else if (kind == 1) { // fabric weave
		float w = sin(p.x * 18.0) * sin(p.y * 18.0);
		t = 0.5 + 0.25 * w + fbm(p * 2.0) * 0.4; rough = 0.95;
	} else if (kind == 2) { // paper with faint lines
		t = fbm(p * 3.0) * 0.35 + smoothstep(0.96, 1.0, fract(p.y * 1.4)) * 0.8; rough = 0.9;
	} else if (kind == 3) { // carpet fluff
		t = fbm(p * 6.0) * 0.8 + hash(floor(p * 30.0)) * 0.25; rough = 1.0;
	} else if (kind == 4) { // glossy plastic with speckles
		t = step(0.985, hash(floor(p * 12.0))) * 0.8; rough = 0.25;
	} else { // cardboard corrugation
		t = 0.5 + 0.2 * sin(p.x * 9.0) + fbm(p * 2.5) * 0.4; rough = 0.95;
	}
	vec3 c = mix(col_a.rgb, col_b.rgb, clamp(t, 0.0, 1.0)) * COLOR.rgb;
	ALBEDO = c;
	ROUGHNESS = rough;
	SPECULAR = 0.35;
	NORMAL_MAP_DEPTH = bump;
}
