"""Raise the warehouse and the projector with it (slide 9, 20 mirrors: laser exit 8.7 m, hardware's preferred height; the real roof is 8.5 m). For that picture only. blender -b SCENE -P raise_building.py -- NEW.blend 1.5
Walls, columns and pipes are stretched between 4.9 and 6.4 m; everything above moves up whole, everything below stays (doors, hood, floor)."""
import bpy, os, sys, numpy as np
from mathutils import Vector as V
D = bpy.data; A = sys.argv[sys.argv.index("--") + 1:]; OUT, UP = A[0], float(A[1]); assert not os.path.exists(OUT); Z0, Z1 = 4.9, 6.4
f = lambda z: np.interp(z, [-9, Z0, Z1, 99], [-9, Z0, Z1 + UP, 99 + UP]); n = [0, 0]; dv = {}
vl = bpy.context.view_layer; vl.update()
for o in list(D.objects):
    if o.parent or o.name not in vl.objects or o.hide_render and o.type != "EMPTY" or o.name.startswith("V4 RING"): continue
    if o.type == "EMPTY" or o.type == "MESH" and not o.data.vertices: b = [o.matrix_world.translation]
    elif o.type in ("MESH", "CURVE"): b = [o.matrix_world @ V(c) for c in o.bound_box]
    else: continue
    lo, hi = min(p.z for p in b), max(p.z for p in b)
    if o.name.startswith("laser projector (root)"): o.location.z += UP; n[0] += 1; continue
    if hi <= Z0: continue
    if lo >= Z1 or "unit heater" in o.name:
        M = o.matrix_world.copy(); M.translation.z += UP if lo >= Z1 else float(f(hi)) - hi; o.matrix_world = M; n[0] += 1; continue
    if o.data.users > 1: o.data = o.data.copy()
    M, I = o.matrix_world, o.matrix_world.inverted(); g = lambda c: I @ V((*(M @ c).xy, float(f((M @ c).z)))); n[1] += 1
    if o.type == "MESH":
        k = len(o.data.vertices); a = np.empty(k * 3); o.data.vertices.foreach_get("co", a); a = a.reshape(-1, 3); m = np.array(M); w = a @ m[:3, :3].T + m[:3, 3]; w[:, 2] = f(w[:, 2]); m = np.array(I); o.data.vertices.foreach_set("co", (w @ m[:3, :3].T + m[:3, 3]).ravel()); o.data.update()
    else:
        for s in o.data.splines:
            for p in s.points: p.co = (*g(p.co.xyz), p.co.w)
            for p in s.bezier_points: p.handle_left, p.co, p.handle_right = g(p.handle_left), g(p.co), g(p.handle_right)
ob = next(o for o in D.objects if o.name.startswith("V4 RING")); md = next(x for x in ob.modifiers if x.type == "NODES"); S = next(i.identifier for i in md.node_group.interface.items_tree if i.item_type == "SOCKET" and i.name == "Projector Height")
s = getattr(md.properties.inputs, S); s.value += UP; ob.update_tag(); vl.update(); print("moved whole", n[0], "stretched", n[1], "projector height", s.value)
bpy.ops.wm.save_as_mainfile(filepath=OUT); print("SAVED", OUT)
