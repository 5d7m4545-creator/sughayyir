shader_type spatial;
// Bed atlas (tools/blender/bed_game.py): UV = repeat coords inside a tile, UV2 = the tile's origin in the 4×4 atlas.
// Puzzle meshes carry an index in COLOR.r: quilt stars (i+1)/8, constellation lines (i+2)/8.
uniform sampler2D atlas : source_color, filter_linear_mipmap, repeat_disable;
uniform int puzzle = 0;          // 0 plain, 1 quilt stars, 2 constellation lines
uniform int lit = 0;             // how many stars of the sequence are lit
uniform float pulse = 0.0;
uniform vec3 glow_col : source_color = vec3(1.0, 0.82, 0.35);
uniform float rim_amt = 0.25;
varying float idx;

const float TS = 0.25 - 2.0 / 1024.0;
const float EPS = 1.0 / 1024.0;

void vertex() {
	idx = COLOR.r * 8.0;
}

void fragment() {
	vec2 f = vec2(fract(UV.x), 1.0 - fract(1.0 - UV.y));
	vec2 uv = vec2(f.x * TS + UV2.x + EPS, UV2.y - EPS - (1.0 - f.y) * TS);
	vec3 c = texture(atlas, uv).rgb;
	ALBEDO = c;
	ROUGHNESS = 0.6;
	RIM = rim_amt; RIM_TINT = 0.5;
	if (puzzle == 1) {
		int i = int(round(idx)) - 1;
		if (i < lit) { EMISSION = glow_col * (1.6 + pulse); }
		else { EMISSION = glow_col * 0.12 * pulse; }
	} else if (puzzle == 2) {
		int i = int(round(idx)) - 2;
		if (i + 1 < lit) { EMISSION = glow_col * 2.2; ALBEDO = mix(c, glow_col, 0.6); }
		else { EMISSION = glow_col * 0.05 * pulse; }
	}
}
