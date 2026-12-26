"""Targeting pair for deck slide 3 (scene v056): unlit framing previews and all numbers for the labels. Run inside Blender on v4_array_056.blend.
unlit(name, cam, off) -> renders/pair_unlit_<name>.png ; cam = LUXCAM dict (o, t, f, shift), level camera. Beams are drawn as lines, not lit."""
import bpy, math, numpy as np
from mathutils import Vector
D = bpy.data; V = "C:/Congruence/viz/"; T = Vector((0, 0, 3.2)); ASPECT = 2.12
def use(name):
    al = D.objects["mirror angle list"]; al.data = D.meshes[name]; D.objects["V4 RING ARRAY (geometry nodes)"].update_tag(); bpy.context.view_layer.update()
def beams():
    """[(mirror centre, beam end)] of the 16 bounced beams, in head order, from the evaluated scene"""
    dg = bpy.context.evaluated_depsgraph_get(); r = []
    for q in dg.object_instances:
        if q.is_instance and q.object.name == "beam unit":
            M = q.matrix_world.copy(); a = M.translation.copy(); b = M @ Vector((0, 0, 1))
            if math.hypot(b.x, b.y) > .06 or b.z > 7.3: r.append((a, b))
    assert len(r) == 16, len(r); r.sort(key=lambda x: round((math.degrees(math.atan2(x[0].y, x[0].x)) + 90.01) % 360, 1)); return r
def miss():
    out = []
    for a, b in beams(): u = (b - a).normalized(); c = a + u * (T - a).dot(u); out.append((c, (c - T).length * 1000))
    return out
def project(p, cam, W, H):
    o = Vector(cam["o"]); f = (Vector(cam["t"]) - o).normalized(); r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f); d = Vector(p) - o; z = d.dot(f); k = cam["f"] / 36 * W
    return W / 2 + k * d.dot(r) / z, H / 2 - k * (d.dot(u) / z - cam.get("shift", 0)), z
def unlit(name, cam, W=1272, H=600):
    sc = bpy.context.scene; R = sc.render; vs = sc.view_settings
    keep = (R.engine, sc.camera, R.resolution_x, R.resolution_y, R.resolution_percentage, R.filepath, vs.view_transform, vs.look, vs.exposure, vs.gamma, R.use_compositing)
    hid = [o for o in D.objects if ("haze volume" in o.name or "spot disc" in o.name) and not o.hide_render]; bs = [(a.copy(), b.copy()) for a, b in beams()]
    for o in hid: o.hide_render = True
    bu = [o for o in D.objects if o.name.startswith("beam unit")]; old = [o.data for o in bu]; e = D.meshes.new("tmpempty")
    for o in bu: o.data = e
    R.engine = "BLENDER_WORKBENCH"; R.use_compositing = False; vs.view_transform = "Standard"; vs.look = "None"; vs.exposure = 0; vs.gamma = 1
    sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "SINGLE"; sh.single_color = (.30, .30, .31); sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False; sc.display.render_aa = "8"
    c = D.objects.new("tmpcam", D.cameras.new("tmpcam")); sc.collection.objects.link(c); c.data.sensor_width = 36; c.data.lens = cam["f"]; c.data.shift_y = cam.get("shift", 0) * cam["f"] / 36; c.data.clip_start = .02
    c.location = cam["o"]; c.rotation_euler = (Vector(cam["t"]) - Vector(cam["o"])).to_track_quat("-Z", "Y").to_euler(); path = V + f"renders/pair_unlit_{name}.png"
    try:
        sc.camera = c; R.resolution_x = W; R.resolution_y = H; R.resolution_percentage = 100; R.filepath = path; bpy.ops.render.render(write_still=True)
    finally:
        for o, d in zip(bu, old): o.data = d
        D.meshes.remove(e); D.objects.remove(c, do_unlink=True)
        for o in hid: o.hide_render = False
        R.engine, sc.camera, R.resolution_x, R.resolution_y, R.resolution_percentage, R.filepath, vs.view_transform, vs.look, vs.exposure, vs.gamma, R.use_compositing = keep
    im = D.images.load(path, check_existing=False); A = np.array(im.pixels[:], np.float32).reshape(H, W, 4)[::-1].copy(); D.images.remove(im)
    P = Vector((0, 0, 7.218)); Y, X = np.mgrid[0:H, 0:W]
    def line(p, q, col, wd):
        o = Vector(cam["o"]); f = (Vector(cam["t"]) - o).normalized(); n = 60
        for i in range(n):
            a, b = p.lerp(q, i / n), p.lerp(q, (i + 1) / n)
            if (a - o).dot(f) < .3 or (b - o).dot(f) < .3: continue
            x0, y0, _ = project(a, cam, W, H); x1, y1, _ = project(b, cam, W, H); dx, dy = x1 - x0, y1 - y0; L = dx * dx + dy * dy + 1e-9
            bx = slice(max(0, int(min(y0, y1)) - 4), max(0, int(max(y0, y1)) + 5)), slice(max(0, int(min(x0, x1)) - 4), max(0, int(max(x0, x1)) + 5))
            xx, yy = X[bx], Y[bx]
            if not xx.size: continue
            t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L, 0, 1); w = np.clip(wd - np.hypot(xx - x0 - t * dx, yy - y0 - t * dy) + .5, 0, 1)[..., None]; A[bx][..., :3] = A[bx][..., :3] * (1 - w) + np.array(col) * w
    for a, b in bs: line(P, a, (.45, .45, .5), .5)
    for a, b in bs: line(a, b, (.2, .85, 1), 1.0)
    im = D.images.new("tmpout", W, H); im.pixels = A[::-1].ravel().tolist(); im.filepath_raw = path; im.file_format = "PNG"; im.save(); D.images.remove(im)
def numbers(cam, W=2544, H=1200):
    k = cam["f"] / 36 * W; t = project(T, cam, W, H); m = miss(); q = [project(c, cam, W, H) for c, _ in m]; ys = [y for x, y, z in q]; xs = [x for x, y, z in q]
    s = f"target px ({t[0]:.0f},{t[1]:.0f}) scale {k / t[2]:.0f} px/m; miss avg {sum(d for _, d in m) / 16:.0f} max {max(d for _, d in m):.0f} mm; spread w {100 * (max(xs) - min(xs)) / H:.1f}% h {100 * (max(ys) - min(ys)) / H:.1f}% of picture height; heads "
    return s + " ".join(f"{i + 1}:({project(a, cam, W, H)[0]:.0f},{project(a, cam, W, H)[1]:.0f})" for i, (a, b) in enumerate(beams()))
