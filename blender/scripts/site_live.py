"""3D scene like the live site plan (renders/site_plan_16-mirrors_6.5m_low-crossing_exit.png): operator's table 1.5 m behind the closed rope ring, cable ramp under the rope to the table, aisle open on the right beside the podiums.
blender -b SCENE.blend -P site_live.py -- NEW.blend      (scenes up to v095 have the table 1 cm behind the rope line and the right-hand belt closed). Stand-in figures are switched off."""
import bpy, os, sys, numpy as np
from mathutils import Vector as V
D = bpy.data; OUT = sys.argv[sys.argv.index("--") + 1]; assert not os.path.exists(OUT); SEG = 1.828; TAB = 1.5                         # two ramp sections of 0.914 m
box = lambda o: np.array([o.matrix_world @ V(c) for c in o.bound_box])
def move(o, f):                                                             # f: world y -> new world y, applied to every point
    W, I = o.matrix_world.copy(), o.matrix_world.inverted(); g = lambda c: (lambda p: I @ V((p.x, f(p.y), p.z)))(W @ c)
    if o.type == "MESH":
        for v in o.data.vertices: v.co = g(v.co)
    else:
        for s in o.data.splines:
            for q in s.bezier_points: a, b, c = g(q.co), g(q.handle_left), g(q.handle_right); q.co, q.handle_left, q.handle_right = a, b, c
            for q in s.points: q.co = (*g(q.co.xyz), q.co.w)
C = D.collections["SHOW STATION"]; n = 0; cab = lambda y: float(np.interp(y, [6.0, 6.2, 6.5, 8.1, 9.3, 9.5], [y + SEG, y + SEG, y + TAB, y + TAB, y + SEG, y + SEG]))
for o in list(C.objects) + [D.objects["power distro (back)"]]:
    b = box(o); lo, hi = b[:, 1].min(), b[:, 1].max()
    if o.type == "CURVE" and lo > 5.9 and hi < 9.6: move(o, cab); n += 1
    elif lo > 6.4 and hi < 9: o.matrix_world.translation.y += TAB; n += 1
r = D.objects["cable ramp 5-ch (platform -> back)"]; move(r, lambda y: y - 2.742 if 9.05 < y < 10.929 else y)
bpy.context.view_layer.update(); t = box(D.objects["table skirt"])[:, 1]
q = D.objects["queue stanchion 10"]; q.matrix_world.translation.y += -8.6 - box(q)[:, 1].mean()                                       # opening 2.1 m in front of the rope line
m = D.objects["queue belts"].data; y = np.array([v.co for v in m.vertices]); right = y[:, 0] > 0; inner = right & (np.arange(len(y)) // 52 == 2); outer = right & ~inner; assert inner.sum() == outer.sum() == 52, (inner.sum(), outer.sum())
print("SITE belts inner", y[inner, 1].min().round(2), y[inner, 1].max().round(2), "outer", y[outer, 1].min().round(2), y[outer, 1].max().round(2)); assert y[inner, 1].max() > -7 and y[outer, 1].max() < -8
a, e = y[outer, 1].min(), y[outer, 1].max()
for i in np.nonzero(outer)[0]: m.vertices[i].co.y = a + (y[i, 1] - a) * (-8.6 + (e + 8.19) - a) / (e - a)
import bmesh; bm = bmesh.new(); bm.from_mesh(m); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(inner)[0]], context="VERTS"); bm.to_mesh(m); bm.free(); m.update()
for o in D.collections["STAND-INS"].objects: o.hide_render = o.hide_viewport = True
print("SITE moved", n, "table front", t.min().round(2), "= %.2f m behind the 6.5 m line" % (t.min() - 6.5), "| ramp gap now", "8.18 to 10.93"); bpy.ops.wm.save_as_mainfile(filepath=OUT); print("SAVED", OUT)
