"""Ready-made CC0 Kenney models → project GLBs (texture embedded, scaled, origin at the bottom centre).
Run: python tools/blender/prep_kenney.py  (sources in assets/kenney_toys/, licence there)."""
import bpy, os
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "assets", "kenney_toys"); OUT = os.path.join(ROOT, "assets", "sughayyir")
JOBS = [("vehicle-racer.glb", "ub_toy_car_kenney", 2.6)]   # (source, out name, longest side in game units: 1 = 4 cm)
for src, name, fit in JOBS:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, src))
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    s = fit / max(mx.x - mn.x, mx.y - mn.y)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for o in bpy.context.scene.objects:
        if o.parent is None and o is not root: o.parent = root
    root.scale = (s, s, s); root.location = (-(mn.x + mx.x) / 2 * s, -(mn.y + mx.y) / 2 * s, -mn.z * s)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".glb"), export_format="GLB", export_image_format="AUTO")
    print("OK", name, "scale %.2f" % s)
