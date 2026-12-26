"""Targeting picture (deck slide 4) on a newer scene: all beams through (0, 0, 3.2), every light pure red, no aim miss, no placement offset, as in v058. blender -b SCENE.blend -P targeting_scene.py -- NEW.blend"""
import bpy, os, sys
D = bpy.data; OUT = sys.argv[sys.argv.index("--") + 1]; assert not os.path.exists(OUT); ob = next(o for o in D.objects if o.name.startswith("V4 RING")); md = next(x for x in ob.modifiers if x.type == "NODES"); g = md.node_group
S = {i.name: i.identifier for i in g.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT"}
for n, v in (("Place Jitter", 0.0), ("Aim Miss Min", 0.0), ("Aim Miss Max", 0.0), ("Aim", 1.0), ("Use Angle List", True)): getattr(md.properties.inputs, S[n]).value = v
al = D.objects["mirror angle list"]; al.data = D.meshes["01_targeting A_exact"]
for n in ("Color Ramp", "Color Ramp.001"):
    for e in g.nodes[n].color_ramp.elements: e.color = (1, 0, 0, 1)
ob.update_tag(); al.update_tag(); bpy.context.view_layer.update()
import numpy as np; dg = bpy.context.evaluated_depsgraph_get(); M = [np.array(q.matrix_world) for q in dg.object_instances if q.is_instance and q.object.name == "beam unit"]; far = []
for m in M:
    a, b = m[:3, 3], (m @ [0, 0, 1, 1])[:3]; d = (b - a) / np.linalg.norm(b - a); p = np.array([0, 0, 3.2]) - a; far.append(np.linalg.norm(p - d * (p @ d)))
far = sorted(far)[:16]; print("TARGET beams", len(M), "16 nearest miss the crossing point by at most %.2f mm" % (1000 * far[-1])); bpy.ops.wm.save_as_mainfile(filepath=OUT); print("SAVED", OUT)
