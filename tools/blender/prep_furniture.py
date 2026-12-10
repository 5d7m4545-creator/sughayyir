"""Prepares KayKit Furniture Bits (CC0) for «صُغير» — run with the bpy module (Blender 5.x as a Python module):
    python tools/blender/prep_furniture.py <kaykit_gltf_dir> <out_dir> <preview_dir>
For every model:
  1. bakes the palette texture into per-face vertex colors (flat low-poly look, no texture fetch on the phone),
  2. unifies the style: warmer, more saturated colors (no washed-out tones),
  3. bakes ambient occlusion (Cycles, CPU) into the vertex colors (contact shading without lightmaps),
  4. decimates only if a model is heavy (> 2000 tris; Godot also auto-generates mesh LODs on import),
  5. exports a GLB and renders a preview PNG for review."""
import bpy, sys, os, glob, colorsys, math
import numpy as np
from mathutils import Vector

src, out, prev = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True); os.makedirs(prev, exist_ok=True)

def style(c):
    h, s, v = colorsys.rgb_to_hsv(*c)
    if s > 0.08:                      # keep neutrals (glass, white, grey) neutral
        s = min(1.0, s * 1.6 + 0.08)
    v = min(1.0, v * 1.08 + 0.03)
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return (min(1, r * 1.04), g, b * 0.95)   # slight warm tint

def palette_colors(ob):
    img = None
    for m in ob.data.materials:
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image: img = n.image
    me = ob.data
    if img is None:
        return [tuple(me.materials[p.material_index].diffuse_color[:3]) for p in me.polygons]
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    uv = me.uv_layers.active.data
    cols = []
    for p in me.polygons:
        u = sum(uv[i].uv.x for i in p.loop_indices) / p.loop_total
        v = sum(uv[i].uv.y for i in p.loop_indices) / p.loop_total
        x = min(w - 1, max(0, int((u % 1.0) * w))); y = min(h - 1, max(0, int((v % 1.0) * h)))
        cols.append(tuple(px[y, x, :3]))
    return cols

def bake_ao(ob):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 64
    if sc.world is None: sc.world = bpy.data.worlds.new("W")
    sc.world.light_settings.distance = 0.35
    ao = ob.data.color_attributes.new("AO", 'FLOAT_COLOR', 'CORNER')
    ob.data.color_attributes.active_color = ao
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    vals = np.zeros(len(ob.data.loops) * 4, dtype=np.float32); ao.data.foreach_get("color", vals)
    res = vals.reshape(-1, 4)[:, 0].copy()
    ob.data.color_attributes.remove(ao)
    return res

def material_from_vcol(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = "Col"
    nt.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.75
    return m

def preview(ob, path):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'VERTEX'
    sc.display.shading.show_shadows = True; sc.display.shading.show_cavity = True
    sc.render.resolution_x = sc.render.resolution_y = 320; sc.render.film_transparent = True
    lo = Vector((1e9,) * 3); hi = -lo
    for c in ob.bound_box:
        w = ob.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    ctr = (lo + hi) / 2; rad = (hi - lo).length / 2
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    d = Vector((1.0, -1.25, 0.8)).normalized()
    cam.location = ctr + d * rad * 3.0
    cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 50
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

report = []
for f in sorted(glob.glob(os.path.join(src, "*.gltf")) + glob.glob(os.path.join(src, "*.glb"))):
    name = os.path.splitext(os.path.basename(f))[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if len(meshes) > 1:
        bpy.ops.object.select_all(action='DESELECT')
        for o in meshes: o.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]; bpy.ops.object.join()
    ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
    face_cols = palette_colors(ob)
    ao = bake_ao(ob)
    col = ob.data.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
    buf = np.zeros((len(ob.data.loops), 4), dtype=np.float32)
    for p, c in zip(ob.data.polygons, face_cols):
        sc_ = style(c)
        for li in p.loop_indices:
            k = 0.5 + 0.5 * float(ao[li])
            buf[li] = (sc_[0] * k, sc_[1] * k, sc_[2] * k, 1.0)
    col.data.foreach_set("color", buf.ravel())
    ob.data.color_attributes.active_color = col
    ob.data.color_attributes.render_color_index = ob.data.color_attributes.find("Col")
    ob.data.materials.clear(); ob.data.materials.append(material_from_vcol("kaykit_" + name))
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if tris > 2000:
        md = ob.modifiers.new("dec", 'DECIMATE'); md.ratio = 2000.0 / tris
        bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier="dec")
    ob.name = name
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, name + ".glb"), export_format='GLB', use_selection=True,
                              export_vertex_color='ACTIVE', export_materials='EXPORT', export_texcoords=False)
    preview(ob, os.path.join(prev, name + ".png"))
    report.append(f"{name}: {tris} tris")
print("\n".join(report)); print("DONE", len(report))
