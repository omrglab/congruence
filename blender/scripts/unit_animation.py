"""CAD animation of one mirror unit for the Hardware slide. Label it "CAD animation": unit 1 is not built. Real v4 meshes from mesh/, quick renderer (Eevee), plain dark ground.
blender -b --factory-startup -P unit_animation.py -- OUTDIR [frame ...]      -> OUTDIR/f_0001.png ... (all 210, or only the given frames). Then: python unit_animation_encode.py OUTDIR NAME
Motion: 6 aimed moves in 7 s, pan within +-40 deg, tilt within +-10 deg of the working position (stops: working values 40 and 25, not decided by engineering). Fastest: see printout; design target is far higher.
Beam: comes from where the projector hangs (2.5 m towards the middle, 5.95 m above the mirror) and leaves by the law of reflection. Belt teeth do not move; the small pulley turns 5 : 1."""
import bpy, json, math, os, sys
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index("--") + 1:]; OUT = A[0]; V = "C:/Congruence/viz/mesh/"; P = json.load(open(V + "parts.json")); D = bpy.data; sc = bpy.context.scene; K = .01
for o in list(D.objects): D.objects.remove(o)
FPS, N = 30, 210; T0 = 62.0                                                     # mirror looks 62 deg up in its working position (0 = horizontal, as in the CAD)
KEYS = [(0, 0), (-40, 8), (-14, -10), (24, 9), (40, -6), (12, 4)]               # (pan, tilt from working position), each: move 17 frames, hold 18
def pose(f):
    f = f % N; i, r = int(f // 35), f % 35; a, b = KEYS[i], KEYS[(i + 1) % 6]; t = max(0, min(1, (r - 18) / 17)); s = t ** 3 * (10 - 15 * t + 6 * t * t); return [a[k] + (b[k] - a[k]) * s for k in (0, 1)]
C = dict(shell=((.055, .057, .06), .5, 0), accent=((.17, .175, .18), .45, 0), print=((.08, .08, .085), .55, 0), printdark=((.03, .03, .03), .6, 0), steel=((.62, .62, .63), .28, 1), metal=((.72, .72, .73), .3, 1), brg=((.6, .6, .62), .22, 1), motor=((.06, .06, .065), .4, .6), belt=((.015, .015, .015), .7, 0), pcb=((.02, .12, .06), .5, 0), elec=((.03, .03, .032), .5, 0), tape=((.03, .03, .03), .8, 0))
def mat(n, rgb, rough, metal, emit=None, trans=0):
    m = D.materials.new(n); m.use_nodes = True; p = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal
    if emit: p.inputs["Emission Color"].default_value = (*emit[0], 1); p.inputs["Emission Strength"].default_value = emit[1]
    if trans: p.inputs["Alpha"].default_value = 1 - trans; m.surface_render_method = "BLENDED"
    return m
M = {k: mat(k, *v) for k, v in C.items()}; CY = (.10, .75, 1); OR = (1, .22, .03)
M |= dict(mirror=mat("mirror", (.95, .95, .95), .02, 1), clear=mat("clear window", (.5, .55, .58), .1, 0, None, .85), glow=mat("ring", (.3, .4, .45), .4, 0, (CY, .95)), led=mat("led", (.3, .3, .3), .4, 0, (CY, 1.3)), beam=mat("beam", (0, 0, 0), 1, 0, (OR, 1.15)))
E = {k: D.objects.new(k, None) for k in ("base", "yoke", "tilt", "small")}; [sc.collection.objects.link(e) for e in E.values()]; E["tilt"].parent = E["yoke"]; E["small"].parent = E["yoke"]; E["small"].location = (0, 0, -81.5 * K)
for k, p in P.items():
    if "group" not in p: continue
    bpy.ops.wm.stl_import(filepath=V + k + ".stl"); o = bpy.context.selected_objects[0]; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32)); n = k.lower(); g = "small" if n == "pulley_16t_tilt" else p["group"]
    m = "mirror" if n == "mirror_glass" else "glow" if "light_ring__" in n else "clear" if "window" in n else "led" if "led_strip" in n else p["kind"]; o.data.materials.clear(); o.data.materials.append(M.get(m) or M["shell"])
    o.data.transform(Matrix.Scale(K, 4) @ Matrix.Translation((0, 0, 81.5 if g == "small" else 0))); o.parent = E[g]
def cyl(n, r):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=1, vertices=20); o = bpy.context.object; o.name = n; o.data.transform(Matrix.Translation((0, 0, .5))); o.data.materials.append(M["beam"]); return o
b1, b2 = cyl("beam in", .016), cyl("beam out", .016); SRC = Vector((0, -2500, 5950)) * K; low = 99; prev = None; vm = [0, 0]
def put(o, a, d, L): o.matrix_world = Matrix.Translation(a) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, L, 1))
def at(f):
    p, t = pose(f); E["yoke"].rotation_euler = (0, 0, math.radians(p)); E["tilt"].rotation_euler = (-math.radians(T0 + t), 0, 0); E["small"].rotation_euler = (-math.radians(5 * t), 0, 0)
    a, e = math.radians(p), math.radians(T0 + t); n = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); s = SRC.normalized(); d = 2 * s.dot(n) * n - s; put(b1, Vector(), s, 60); put(b2, Vector(), d, 60); return d
for f in range(N):
    d = at(f); low = min(low, math.degrees(math.asin(d.z))); q = pose(f)
    if prev: vm = [max(vm[k], abs(q[k] - prev[k]) * FPS) for k in (0, 1)]
    prev = q
print("CHECK lowest beam %.1f deg above horizontal, fastest pan %.0f, tilt %.0f deg/s" % (low, *vm))
# ground, lights, camera
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, P["_frame"]["ground_z"] * K)); bpy.context.object.data.materials.append(mat("ground", (.018, .019, .021), .55, 0))
def area(loc, size, w, col=(1, 1, 1)):
    l = D.lights.new("a", "AREA"); l.size = size; l.energy = w; l.color = col; o = D.objects.new("a", l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, 0, -1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
area((-7, -5, 6), 5, 900); area((8, -5, 3), 3, 260, (.8, .9, 1)); area((2, 8, 6), 5, 520, (.85, .92, 1))
w = D.worlds.new("w"); sc.world = w; w.use_nodes = True; next(x for x in w.node_tree.nodes if x.type == "BACKGROUND").inputs[0].default_value = (.012, .013, .015, 1)
c = D.cameras.new("c"); c.lens = 88; cam = D.objects.new("c", c); sc.collection.objects.link(cam); sc.camera = cam; cam.location = (7.4, -11.5, 4.3); cam.rotation_euler = (Vector((0, 0, -.35)) - cam.location).to_track_quat("-Z", "Y").to_euler()
R = sc.render; R.resolution_x = R.resolution_y = 1080; R.fps = FPS
for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try: R.engine = e; break
    except TypeError: pass
ev = sc.eevee
for k, x in (("taa_render_samples", 32), ("use_raytracing", True), ("use_shadows", True)):
    if hasattr(ev, k): setattr(ev, k, x)
R.use_motion_blur = True; sc.view_settings.view_transform = "Standard"; os.makedirs(OUT, exist_ok=True); E_ = [int(x) for x in A[1:]] or range(1, N + 1)
R.use_motion_blur = False                                                       # poses are set by script, one picture at a time
for f in E_: at(f - 1); R.filepath = f"{OUT}/f_{f:04d}.png"; bpy.ops.render.render(write_still=True)
print("ANIMATION DONE", len(list(E_)))
