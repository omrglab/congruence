"""Safe version of the cover scene (shared/clearance-rules.md): ropes at 6.5 m, beam pattern raised; no podiums. Run on v4_array_055.blend: blender -b v4_array_055.blend -P cover_safe.py -- RAISE [OUT.blend]"""
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]; RING, RAISE = 1.137, float(a[0]); D = bpy.data
for o in D.objects:
    if o.name.startswith("belt stanchion"): o.location.x *= RING; o.location.y *= RING
b = D.objects["stanchion belts"]; b.data = b.data.copy()
for v in b.data.vertices: v.co.x *= RING; v.co.y *= RING
o = next(o for o in D.objects if o.name.startswith("V4 RING")); m = next(m for m in o.modifiers if m.type == "NODES")
s = next(i.identifier for i in m.node_group.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT" and i.name == "Target Height"); g = getattr(m.properties.inputs, s); print("Target Height", g.value, "->", g.value + RAISE); g.value += RAISE
o.update_tag(); bpy.context.view_layer.update()
if len(a) > 1 and a[1].endswith(".blend"):
    import os; assert not os.path.exists(a[1]); bpy.ops.wm.save_as_mainfile(filepath=a[1]); print("SAVED", a[1])
