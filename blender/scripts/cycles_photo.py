"""Clean Cycles render of the wide shot as linear EXR (develop with develop.py). Does not modify the .blend.
Cycles cannot aim at glowing haze, so the beams' light on the room is noisy. Here the beams are drawn for the camera only, and
thin camera-invisible tubes carrying the same scattered watts light the room instead.
blender -b FILE.blend -P cycles_photo.py -- OUT.exr SECONDS WIDTH HEIGHT"""
import bpy, sys, math, json
import numpy as np
OUT, SEC, W, H = sys.argv[sys.argv.index("--") + 1:][:4]
sc = bpy.context.scene; D = bpy.data; c = sc.cycles; r = sc.render
p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
for d in p.devices: d.use = d.type == "OPTIX"
c.device = "GPU"
SIG, REFL, P = 0.0091, 0.90, 40 / 12
ob = D.objects["V4 RING ARRAY (geometry nodes)"]; dg = bpy.context.evaluated_depsgraph_get()
oe = ob.evaluated_get(dg); gs = oe.evaluated_geometry(); pc = gs.instances_pointcloud(); n = len(pc.attributes["w0"].data)
g = lambda a, k, w: (lambda x: (pc.attributes[a].data.foreach_get(k, x), x.reshape(n, w))[1])(np.empty(n * w, np.float32))
col, w0, w1 = g("bcol", "color", 4), g("w0", "value", 1), g("w1", "value", 1)
V, F, E = [], [], []
for q in dg.object_instances:
    if not (q.is_instance and q.object.original.name == "beam unit"): continue
    i = [k for k in q.persistent_id if k != 0x7fffffff][-1]; up = w1[i][0] > w0[i][0]
    M = np.array(q.matrix_world); p0, p1 = M[:3, 3], (M @ [0, 0, 1, 1])[:3]; d = p1 - p0; ln = np.linalg.norm(d); d /= ln
    a = np.cross(d, [.3, 1, .2]); a /= np.linalg.norm(a); b = np.cross(d, a); t = .004; k0 = len(V); p0, p1 = p0 + d * .06, p1 - d * .06
    V += [tuple(e + x * t) for e in (p0, p1) for x in (a, b, -a, -b)]; F += [(k0 + j, k0 + (j + 1) % 4, k0 + 4 + (j + 1) % 4, k0 + 4 + j) for j in range(4)]
    e = col[i][:3] * P * (REFL if up else 1) * SIG * ln / (math.pi * 4 * t * math.sqrt(2) * (ln - .12)); E += [tuple(e) + (1,)] * 4
me = D.meshes.new("beam glow"); me.from_pydata(V, [], F); at = me.attributes.new("glow", "FLOAT_COLOR", "FACE"); at.data.foreach_set("color", np.array(E, np.float32).ravel())
m = D.materials.new("beam glow"); m.use_nodes = True; T = m.node_tree; T.nodes.clear()
o_, em, ad, tr, ge, mx = [T.nodes.new(x) for x in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeAttribute", "ShaderNodeBsdfTransparent", "ShaderNodeNewGeometry", "ShaderNodeMixShader")]
ad.attribute_name = "glow"; T.links.new(ad.outputs[0], em.inputs[0]); T.links.new(ge.outputs["Backfacing"], mx.inputs[0]); T.links.new(em.outputs[0], mx.inputs[1]); T.links.new(tr.outputs[0], mx.inputs[2]); T.links.new(mx.outputs[0], o_.inputs[0])
me.materials.append(m); tube = D.objects.new("beam glow", me); sc.collection.objects.link(tube); tube.visible_camera = False
bu = D.objects["beam unit"]; bu.visible_diffuse = bu.visible_glossy = bu.visible_volume_scatter = bu.visible_transmission = False
# laser hits glow into the room only, not also into the roof behind them; x 0.36 because the LuxCore check showed them ~3x too bright
T = D.materials["laser spot (instanced)"].node_tree; em = next(x for x in T.nodes if x.type == "EMISSION"); src = em.inputs["Strength"].links[0].from_socket
ge = T.nodes.new("ShaderNodeNewGeometry"); sp = T.nodes.new("ShaderNodeSeparateXYZ"); T.links.new(ge.outputs["Position"], sp.inputs[0])
def mt(op, a, b):
    x = T.nodes.new("ShaderNodeMath"); x.operation = op
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)): x.inputs[i].default_value = v
        else: T.links.new(v, x.inputs[i])
    return x.outputs[0]
T.links.new(mt("MULTIPLY", src, mt("MAXIMUM", ge.outputs["Backfacing"], mt("LESS_THAN", sp.outputs[2], 2.0)) if False else mt("ADD", mt("MULTIPLY", ge.outputs["Backfacing"], .36), mt("LESS_THAN", sp.outputs[2], 2.0))), em.inputs["Strength"])
sc.camera = D.objects["camera fb cover"]
L = D.lights.new("adjacent room wash", "AREA"); L.shape = "RECTANGLE"; L.size, L.size_y, L.energy, L.color = 9, 4, 2.0, (1.18, 1, .74)      # user's idea: under 5 % of the light
lo = D.objects.new("adjacent room wash", L); sc.collection.objects.link(lo); lo.location = (0, -20.9, 2.3); lo.rotation_euler = (math.radians(90), 0, 0)
cam = sc.camera.data; cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36
r.resolution_x, r.resolution_y, r.resolution_percentage = int(W), int(H), 100
c.samples = 100000; c.use_adaptive_sampling = False; c.time_limit = float(SEC); c.use_denoising = True; c.denoising_prefilter = "ACCURATE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
c.use_auto_tile = False; c.sample_clamp_indirect = 0
r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_mode = "RGB"; r.image_settings.color_depth = "32"; r.filepath = OUT
bpy.ops.render.render(write_still=True)
im = D.images.load(OUT); a = np.empty(int(W) * int(H) * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(int(H), int(W), 4)[::-1, :, :3]; np.save(OUT.replace(".exr", ".npy"), a)
print("DONE cycles mean", a.mean((0, 1)).round(5), "pct", np.percentile(a, [50, 99, 99.9]).round(4))
