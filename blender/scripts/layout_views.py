"""Rope layout from above and from a visitor's eye, unlit. blender -b v4_array_088.blend -P layout_views.py -- v088   -> renders/unlit_<VER>_visitor.png, unlit_<VER>_plan.png"""
import bpy, sys
W = "C:/Congruence/viz/"; VER = sys.argv[sys.argv.index("--") + 1]; u, v = {}, {}
for f, n in (("unlit_preview", u), ("view_preview", v)): exec(compile(open(W + f + ".py", encoding="utf-8").read(), f, "exec"), n)
T = {"podium 1 lightbox": (.20, .42, 1), "podium 2 lightbox": (.62, .25, 1)}
for k in (1, 2): T |= {f"podium {k} leap motion window": (.02, .02, .02), f"podium {k} leap motion body": (.02, .02, .02)}
P = dict(T); P |= {o.name: ((.30, .85, .95) if "queue" in o.name else (.95, .80, .25)) for o in bpy.data.objects if "stanchion" in o.name or o.name == "queue belts"}
v["views"]([("visitor", (.25, -12.6, 1.62), (0, 0), 24, .09, 1920, 1080)], VER, T)
u["VER"] = VER; top = 3.0                                                       # plan: everything that starts above 3 m (roof, projector, rig) out of the way
for o in bpy.data.objects:
    if o.type in ("MESH", "CURVE") and max((o.matrix_world @ __import__("mathutils").Vector(c)).z for c in o.bound_box) > top and not o.name.startswith("V4 RING"): o.hide_render = True
u["shots"]([("plan", (0, -1.2, 60), (0, -1.2, 0), -20, 1500, 1500)], P)
