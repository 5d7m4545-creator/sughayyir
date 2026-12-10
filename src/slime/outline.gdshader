shader_type spatial;
render_mode unshaded, cull_front, depth_draw_opaque;
// Inverted-hull outline so the slime reads clearly over any background.
uniform vec4 line_col : source_color = vec4(0.02, 0.12, 0.14, 1.0);
uniform float width = 0.035;
void vertex() { VERTEX += NORMAL * width; }
void fragment() { ALBEDO = line_col.rgb; }
