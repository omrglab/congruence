"""Slide 6: exploded view of the mirror unit as a flat technical drawing, same style as gizmo_drawing.py. No text. Geometry: engineering/cad/out/viz_exploded (v4, CAD).
1) blender -b --factory-startup -P exploded_drawing.py -- WORK     2) python exploded_drawing.py WORK OUT  -> OUT.png, OUT_slide-size.png, OUT_labels.json (pixel of each layer)"""
import sys, json, math, os, numpy as np
try: import bpy
except ImportError: bpy = None
W, H, SS = 1400, 1636, 3; SRC = "C:/Congruence/engineering/cad/out/viz_exploded/"; AZ, EL = 58, 20; J = json.load(open(SRC + "exploded.json"))
if bpy:
    from mathutils import Vector, Matrix
    from bpy_extras.object_utils import world_to_camera_view as wv
    WORK = sys.argv[sys.argv.index("--") + 1]; sc = bpy.context.scene; names, lay = [""], {}
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for k, p in J["parts"].items():
        bpy.ops.wm.stl_import(filepath=SRC + k + ".stl"); o = bpy.context.selected_objects[0]; o.location = Vector(p["offset"]); names.append(k); o.pass_index = len(names) - 1; lay.setdefault(p["layer"], []).append(o)
    bpy.context.view_layer.update(); pts = np.array([o.matrix_world @ Vector(c) for q in lay.values() for o in q for c in o.bound_box])
    a, e = math.radians(AZ), math.radians(EL)
    d = None; best = None
    for sg in (1, -1):                                                         # 58 deg to the right of the mirror's side axis, from the mirror's side (mirror looks to -Y)
        v = Vector((sg * math.cos(a) * math.cos(e), -math.sin(a) * math.cos(e), math.sin(e))); d = v if sg == 1 else d
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); R3 = np.array(cam.rotation_euler.to_matrix())
    q = pts @ R3; lo, hi = q.min(0), q.max(0); c = (lo + hi) / 2; cam.location = Vector(R3 @ np.array([c[0], c[1], hi[2] + 500])); cam.data.clip_start = 1; cam.data.clip_end = 5000; cam.data.sensor_fit = "HORIZONTAL"
    cam.data.ortho_scale = max((hi[0] - lo[0]), (hi[1] - lo[1]) * W / H) * 1.06
    R = sc.render; R.engine = "CYCLES"; R.resolution_x, R.resolution_y, R.resolution_percentage = W * SS, H * SS, 100; R.film_transparent = True; R.image_settings.file_format = "OPEN_EXR"; R.image_settings.color_mode = "RGBA"; R.image_settings.color_depth = "32"
    sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; sc.cycles.pixel_filter_type = "BOX"; sc.cycles.filter_width = .01; sc.view_settings.view_transform = "Raw"
    for kind in ("normal", "depth"):
        m = bpy.data.materials.new(kind); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); out = t.nodes.new("ShaderNodeOutputMaterial"); em = t.nodes.new("ShaderNodeEmission"); t.links.new(em.outputs[0], out.inputs[0])
        if kind == "normal": g = t.nodes.new("ShaderNodeNewGeometry"); v = t.nodes.new("ShaderNodeVectorMath"); v.operation = "MULTIPLY_ADD"; v.inputs[1].default_value = v.inputs[2].default_value = (.5, .5, .5); t.links.new(g.outputs["True Normal"], v.inputs[0]); t.links.new(v.outputs[0], em.inputs[0])
        else: cd = t.nodes.new("ShaderNodeCameraData"); i = t.nodes.new("ShaderNodeObjectInfo"); k = t.nodes.new("ShaderNodeCombineXYZ"); t.links.new(cd.outputs["View Z Depth"], k.inputs[0]); t.links.new(i.outputs["Object Index"], k.inputs[1]); t.links.new(k.outputs[0], em.inputs[0])
        sc.view_layers[0].material_override = m; R.filepath = f"{WORK}/{kind}.exr"; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(R.filepath); im.colorspace_settings.name = "Non-Color"; p = np.empty(W * H * SS * SS * 4, np.float32); im.pixels.foreach_get(p); np.save(f"{WORK}/{kind}.npy", p.reshape(H * SS, W * SS, 4)[::-1])
    P = lambda q: (lambda v: [v.x * W, (1 - v.y) * H, v.z])(wv(sc, cam, Vector(q)))
    json.dump(dict(names=names, axis=[P((0, 0, z)) for z in np.linspace(-345, 330, 700)], layers={k: P(np.mean([o.matrix_world @ Vector(c) for o in v for c in o.bound_box], 0)) for k, v in lay.items()}), open(WORK + "/x.json", "w")); print("DRAWN", len(names) - 1)
else:
    from PIL import Image, ImageDraw, ImageFilter
    WORK, OUT = sys.argv[1:3]; X = json.load(open(WORK + "/x.json")); nb, db = np.load(WORK + "/normal.npy"), np.load(WORK + "/depth.npy"); kind = [""] + [J["parts"][k]["kind"] for k in X["names"][1:]]
    on = nb[..., 3] > .5; N = nb[..., :3] * 2 - 1; Z = np.where(on, db[..., 0], 9e3); I = np.where(on, np.rint(db[..., 1]), 0).astype(int); l = np.array([.35, -.45, .82]); l /= np.linalg.norm(l); s = np.clip(N @ l, 0, 1)
    A = dict(shell=(40, 40), accent=(48, 44), printdark=(34, 36), glass=(66, 40), pcb=(74, 34), steel=(92, 60), brg=(92, 60), metal=(92, 60), motor=(48, 40), belt=(24, 20)); lohi = np.array([A.get(k, (54, 40)) for k in kind], float); g = lohi[I][..., 0] + lohi[I][..., 1] * s
    g = np.where(I == X["names"].index("mirror_glass"), 176, g); im = np.where(on, g, 0).astype(np.uint8); sil = np.zeros(on.shape, bool); inn = sil.copy(); stp = sil.copy()
    for ax in (0, 1):
        a, b = [slice(None)] * 2, [slice(None)] * 2; a[ax] = slice(1, None); b[ax] = slice(None, -1); a, b = tuple(a), tuple(b); both = on[a] & on[b]
        sil[a] |= on[a] != on[b]; stp[a] |= both & (np.abs(Z[a] - Z[b]) > 6); inn[a] |= both & (((N[a] * N[b]).sum(-1) < math.cos(math.radians(30))) | (I[a] != I[b]))
    th = lambda m, k: np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k))) > 0
    im = np.where(th(inn, 3) & on, 118, im); im = np.where(th(stp, 7) & on, 176, im); im = np.where(th(sil, 9), 205, im); pic = Image.fromarray(im.astype(np.uint8)); d = ImageDraw.Draw(pic)
    for k, (x, y, z) in enumerate(X["axis"]):                                   # dashed centre line, only where nothing is in front
        x, y = int(x * SS), int(y * SS)
        if (k // 7) % 2 == 0 and 0 <= y < H * SS and I[y, x] == 0: d.rectangle([x - 4, y - 7, x + 4, y + 7], fill=120)
    pic = pic.convert("RGB").resize((W, H), Image.LANCZOS); pic.save(OUT + ".png"); pic.resize((404, 472), Image.LANCZOS).save(OUT + "_slide-size.png")
    json.dump(dict(size=[W, H], note="pixel of the middle of each group, from the top left; some lie behind other parts", labels={k: dict(at=[round(v[0]), round(v[1])], text=J["labels"].get(k, k)) for k, v in X["layers"].items()}), open(OUT + "_labels.json", "w"), indent=1)
