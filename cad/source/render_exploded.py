"""Quick preview of the exploded view. blender -b -P render_exploded.py -- [out.png] [t]"""
import bpy, os, sys, json, math
from mathutils import Vector
H = os.path.dirname(os.path.abspath(__file__)); D = H + "/out/viz_exploded/"; J = json.load(open(D + "exploded.json"))
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
png = a[0] if a else D + "preview.png"; t = float(a[1]) if len(a) > 1 else 1.0
COL = dict(metal=(.62, .66, .72), steel=(.55, .57, .6), motor=(.16, .16, .18), brg=(.6, .64, .7), belt=(.06, .06, .06), pcb=(.05, .38, .2), glass=(.62, .82, .95),
           print=(.75, .75, .72), printdark=(.3, .31, .33), shell=(.26, .28, .31), accent=(.4, .42, .46), tape=(.8, .82, .84), elec=(.75, .77, .8))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; pts = []
for f, p in J["parts"].items():
    bpy.ops.wm.stl_import(filepath=D + f + ".stl"); o = bpy.context.object; o.location = Vector(p["offset"]) * t
    o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(28)); o.color = (*COL.get(p["kind"], (.5, .5, .5)), 1)
    pts += [o.location + Vector(c) for c in o.bound_box]
W, HH = 1212, 1416
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); cam.data.type = "ORTHO"; cam.data.clip_end = 9000; sc.collection.objects.link(cam); sc.camera = cam
az, el = math.radians(-58), math.radians(20); d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
q = (-d).to_track_quat("-Z", "Y"); cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = q; r, u = q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0))
xs, ys = [p.dot(r) for p in pts], [p.dot(u) for p in pts]; w, h = max(xs) - min(xs), max(ys) - min(ys)
cam.location = r * (max(xs) + min(xs)) / 2 + u * (max(ys) + min(ys)) / 2 + d * 3000; cam.data.ortho_scale = max(h, w * HH / W) * 1.04; print("size on screen", round(w), round(h), "aspect", round(w / h, 2))
sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_x, sc.render.resolution_y = W, HH; sc.display.render_aa = "16"; s = sc.display.shading
s.light = "STUDIO"; s.color_type = "OBJECT"; s.show_cavity = True; s.cavity_type = "BOTH"; s.show_object_outline = True; s.object_outline_color = (.03, .03, .04)
w_ = bpy.data.worlds.new("w"); w_.color = (.045, .047, .055); sc.world = w_; s.background_type = "WORLD"; sc.view_settings.view_transform = "Standard"
sc.render.filepath = png; bpy.ops.render.render(write_still=True)
