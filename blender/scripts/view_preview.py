"""Unlit views with beams, level camera with shift lens. views([(name, camera xyz, look-at xy, f mm (36 wide), centre height tangent, w, h)], VER, guide=ratio): beams as coloured tubes, dark ground, people dark; look-at with 3 numbers = camera tilted to that point."""
import bpy, math
from mathutils import Vector as V, Matrix
D = bpy.data; P = "C:/Congruence/viz/renders/"
def views(L, VER, tint=None, base=(.20, .20, .215), hide=(), paint=None, thick=.009):
    sc = bpy.context.scene; R = sc.render; vs = sc.view_settings; sh = sc.display.shading
    keep = (R.engine, sc.camera, R.resolution_x, R.resolution_y, R.resolution_percentage, R.filepath, vs.view_transform, vs.look, vs.exposure, vs.gamma, R.use_compositing)
    dg = bpy.context.evaluated_depsgraph_get(); tubes = []; me = {}
    for i in dg.object_instances:
        if i.object.name.startswith("beam unit") and i.is_instance: tubes.append((i.object.original.data, i.matrix_world.copy()))
    hid = [o for o in D.objects if not o.hide_render and ("haze volume" in o.name or "spot disc" in o.name or any(h in o.name for h in hide))]; beams = [o for o in D.objects if o.name.startswith("beam unit")]; olds = [o.data for o in beams]; e = D.meshes.new("tmpempty"); T = []
    cam = D.objects.new("tmpcam", D.cameras.new("tmpcam")); sc.collection.objects.link(cam); cam.data.sensor_width = 36; cam.data.sensor_fit = "HORIZONTAL"; cam.data.clip_start = .02; cam.data.clip_end = 200; cols = [(o, tuple(o.color)) for o in D.objects]
    try:
        for o in hid: o.hide_render = True
        for a, M in tubes:
            pts = [M @ v.co for v in a.vertices]; c = sum(pts, V()) / len(pts); far = max(pts, key=lambda p: (p - c).length); near = max(pts, key=lambda p: (p - far).length); d = near - far
            cu = D.curves.new("tmpbeam", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = thick; s = cu.splines.new("POLY"); s.points.add(1); s.points[0].co = (*far, 1); s.points[1].co = (*near, 1); o = D.objects.new("tmpbeam", cu); sc.collection.objects.link(o); T.append(o); up = max(far.z, near.z); src = min(far.xy.length, near.xy.length) < .15 and 1 < min(far.z, near.z) < 1.6 and False
            o.color = (1, .16, .10, 1)
        for b in beams: b.data = e
        for o, _ in cols: o.color = (*(tint or {}).get(o.name, base), 1)
        for o in T:
            q = [p.co for p in o.data.splines[0].points]; e1 = min(q, key=lambda p: abs(p.z - 1.235)); o.color = (*(paint(math.degrees(math.atan2(e1.y, e1.x))) if paint else (1, .16, .10)), 1)     # paint(direction of its mirror) -> colour
        R.engine = "BLENDER_WORKBENCH"; R.use_compositing = False; vs.view_transform = "Standard"; vs.look = "None"; vs.exposure = 0; vs.gamma = 1; sh.light = "STUDIO"; sh.color_type = "OBJECT"; sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False; sc.display.render_aa = "8"
        for n, o, t, f, up, w, h in L:
            cam.location = o; d = V((t[0] - o[0], t[1] - o[1], t[2] - o[2] if len(t) > 2 else 0)); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); cam.data.lens = f; cam.data.shift_y = up * f / 36; cam.data.shift_x = 0; sc.camera = cam; R.resolution_x = w; R.resolution_y = h; R.resolution_percentage = 100; R.filepath = P + "unlit_" + VER + "_" + n + ".png"; bpy.ops.render.render(write_still=True)
    finally:
        for o, c in cols: o.color = c
        for b, d in zip(beams, olds): b.data = d
        for o in T: c = o.data; D.objects.remove(o, do_unlink=True); D.curves.remove(c)
        D.meshes.remove(e); c = cam.data; D.objects.remove(cam, do_unlink=True); D.cameras.remove(c)
        for o in hid: o.hide_render = False
        R.engine, sc.camera, R.resolution_x, R.resolution_y, R.resolution_percentage, R.filepath, vs.view_transform, vs.look, vs.exposure, vs.gamma, R.use_compositing = keep
    return len(T)
