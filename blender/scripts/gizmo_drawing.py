"""Slide 3 gizmo as a flat technical drawing. No text. Directions exact, distances S-M and M-T not to scale.
1) blender -b --factory-startup -P gizmo_drawing.py -- SCENE.blend WORK      unit outlines from the real v4 geometry + all projected curves
2) python gizmo_drawing.py WORK OUT                                          -> OUT.png (1500 x 1260), OUT.svg, OUT_labels.json, OUT_slide-size.png"""
import sys, json, math
import numpy as np
try: import bpy
except ImportError: bpy = None
W, H, SS = 1500, 1260, 3
EYE, LENS, MPX = (-1.05, -1.62, 1.02), 95, (860, 632)                       # camera looks at the mirror centre, which lands on pixel MPX
RA, RE, LS, LT, LN = .160, .182, .373, .300, .235                           # ring radii; S, T and tip of n this far from M (m)
SKIP = ("spike tape", "cable grommet", "cable hole", "etherCON", "M12", "interlock", "ePTFE", "status LED", "levelling", "LED strip", "panel LED", "tilt encoder", "column floor")
SMALL = ("screw", "cord", "seal", "nuts")
if bpy:
    from mathutils import Vector, Matrix
    from bpy_extras.object_utils import world_to_camera_view as wv
    a = sys.argv[sys.argv.index("--") + 1:]; SRC, WORK = a; sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    with bpy.data.libraries.load(SRC) as (s, d): d.collections = ["UNIT_BASE", "UNIT_PAN", "UNIT_TILT"]
    M, S, T = Vector((2.5, 0, 1.235)), Vector((0, 0, 7.218)), Vector((0, 0, 3.2)); din, dout = (M - S).normalized(), (T - M).normalized(); n = (dout - din).normalized()
    az, el = math.atan2(n.x, -n.y), math.atan2(n.z, math.hypot(n.x, n.y))
    rot = dict(UNIT_BASE=Matrix.Rotation(az + math.pi, 4, "Z"), UNIT_PAN=Matrix.Rotation(az, 4, "Z"), UNIT_TILT=Matrix.Rotation(az, 4, "Z") @ Matrix.Rotation(-el, 4, "X")); names = [""]
    for c in d.collections:
        for o in c.objects:
            if o.name.startswith(SKIP) or any(k in o.name for k in SMALL) or o.type != "MESH": continue
            sc.collection.objects.link(o); o.matrix_world = rot[c.name.split(".")[0]] @ o.matrix_basis; o.hide_render = False; names.append(o.name); o.pass_index = len(names) - 1
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.location = EYE; cam.rotation_euler = (-Vector(EYE)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = LENS; cam.data.sensor_width = 36; cam.data.clip_start = .01; cam.data.shift_x = (W / 2 - MPX[0]) / W; cam.data.shift_y = (MPX[1] - H / 2) / W
    R = sc.render; R.engine = "CYCLES"; R.resolution_x, R.resolution_y, R.resolution_percentage = W * SS, H * SS, 100; R.film_transparent = True; R.image_settings.file_format = "OPEN_EXR"; R.image_settings.color_mode = "RGBA"; R.image_settings.color_depth = "32"
    sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; sc.cycles.pixel_filter_type = "BOX"; sc.cycles.filter_width = .01; sc.view_settings.view_transform = "Raw"
    def buf(kind):
        m = bpy.data.materials.new(kind); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); out = t.nodes.new("ShaderNodeOutputMaterial"); e = t.nodes.new("ShaderNodeEmission"); t.links.new(e.outputs[0], out.inputs[0])
        if kind == "normal":
            g = t.nodes.new("ShaderNodeNewGeometry"); v = t.nodes.new("ShaderNodeVectorMath"); v.operation = "MULTIPLY_ADD"; v.inputs[1].default_value = v.inputs[2].default_value = (.5, .5, .5); t.links.new(g.outputs["True Normal"], v.inputs[0]); t.links.new(v.outputs[0], e.inputs[0])
        else:
            c = t.nodes.new("ShaderNodeCameraData"); i = t.nodes.new("ShaderNodeObjectInfo"); k = t.nodes.new("ShaderNodeCombineXYZ"); t.links.new(c.outputs["View Z Depth"], k.inputs[0]); t.links.new(i.outputs["Object Index"], k.inputs[1]); t.links.new(k.outputs[0], e.inputs[0])
        sc.view_layers[0].material_override = m; R.filepath = f"{WORK}/{kind}.exr"; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(R.filepath); im.colorspace_settings.name = "Non-Color"; p = np.empty(W * H * SS * SS * 4, np.float32); im.pixels.foreach_get(p); np.save(f"{WORK}/{kind}.npy", p.reshape(H * SS, W * SS, 4)[::-1]); bpy.data.images.remove(im)
    buf("normal"); buf("depth"); bpy.context.view_layer.update()
    P = lambda q: (lambda v: [v.x * W, (1 - v.y) * H, v.z])(wv(sc, cam, Vector(q)))
    fa = lambda t, r=RA: Vector((r * math.sin(t), -r * math.cos(t), 0)); fe = lambda t, r=RE: Vector((r * math.cos(t) * math.sin(az), -r * math.cos(t) * math.cos(az), r * math.sin(t)))
    lin = lambda f, a0, a1, k: [P(f(a0 + (a1 - a0) * i / k)) for i in range(k + 1)]; seg = lambda p, q, k=60: [P(Vector(p).lerp(Vector(q), i / k)) for i in range(k + 1)]; O = Vector((0, 0, 0))
    json.dump(dict(names=names, az=math.degrees(az), el=math.degrees(el), az_ring=lin(fa, 0, 2 * math.pi, 720), el_ring=lin(fe, 0, 2 * math.pi, 720), az_arc=lin(fa, 0, az, 240), el_arc=lin(fe, 0, el, 240), az_zero=seg(fa(0, RA - .017), fa(0, RA + .017)), el_zero=seg(fe(0, RE - .017), fe(0, RE + .017)),
                   n=seg(O, n * LN), d_in=seg(-din * LS, O), d_out=seg(O, dout * LT)), open(WORK + "/curves.json", "w")); print("azimuth %.2f elevation %.2f" % (math.degrees(az), math.degrees(el)))
else:
    from PIL import Image, ImageDraw, ImageFilter
    import base64, io
    WORK, OUT = sys.argv[1:3]; J = json.load(open(WORK + "/curves.json")); nb, db = np.load(WORK + "/normal.npy"), np.load(WORK + "/depth.npy")
    on = nb[..., 3] > .5; N = nb[..., :3] * 2 - 1; Z = np.where(on, db[..., 0], 9); I = np.where(on, np.rint(db[..., 1]), 0).astype(int)
    # ---- faces: one flat grey per direction, the mirror lighter; then edge lines ----
    l = np.array([-.35, -.45, .82]); l = l / np.linalg.norm(l); g = 38 + 42 * np.clip(N @ l, 0, 1); glass = np.isin(I, [i for i, x in enumerate(J["names"]) if "mirror glass" in x]); win = np.isin(I, [i for i, x in enumerate(J["names"]) if "window" in x])
    g = np.where(glass, 128, np.where(win, g + 14, g)); im = np.where(on, g, 0).astype(np.uint8)
    def edge(a, b, na, nb_, za, zb, oa, ob): both = oa & ob; return (oa != ob), both & ((np.abs(za - zb) > .006)), both & (((na * nb_).sum(-1) < math.cos(math.radians(28))) | (a != b))
    sil = np.zeros(on.shape, bool); inn = sil.copy(); stp = sil.copy()
    for ax in (0, 1):
        s1, s2 = [slice(None)] * 2, [slice(None)] * 2; s1[ax] = slice(1, None); s2[ax] = slice(None, -1); s1, s2 = tuple(s1), tuple(s2); o_, st, cr = edge(I[s1], I[s2], N[s1], N[s2], Z[s1], Z[s2], on[s1], on[s2]); sil[s1] |= o_; stp[s1] |= st; inn[s1] |= cr
    th = lambda m, k: np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k))) > 0
    base = np.isin(I, [i for i, x in enumerate(J['names']) if 'base tub' in x or 'light ring' in x or 'lid' in x])
    im = np.where(th(inn, 5) & on, np.where(base, 96, 120), im); im = np.where(th(stp, 7) & on, np.where(base, 104, 165), im); im = np.where(th(sil, 9), 186, im); unit = Image.fromarray(im.astype(np.uint8)).convert("RGB").resize((W, H), Image.LANCZOS); unit = Image.fromarray(np.where(np.asarray(unit) < 6, 0, np.asarray(unit)).astype(np.uint8))
    # ---- drawing on top: strokes in pixels; parts behind the unit thin and dim ----
    AZ, EL, WH, LA = "#FF3B30", "#FFA39E", "#FFFFFF", "#FF1408"; K = 4; pic = unit.resize((W * K, H * K), Image.BICUBIC); D = ImageDraw.Draw(pic); svg = []
    dim = lambda c, f=.42: "#" + "".join("%02X" % round(int(c[i:i + 2], 16) * f) for i in (1, 3, 5))
    def band(q, w):
        """outline of a constant-width stroke (ImageDraw.line leaves stripes on curves made of short pieces)"""
        q = np.array(q, float); q = q[np.r_[True, np.linalg.norm(np.diff(q, axis=0), axis=1) > 1e-6]]; t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; v = np.stack([-t[:, 1], t[:, 0]], 1) * w / 2; return [tuple(x) for x in np.r_[q + v, (q - v)[::-1]]]
    def stroke(p, c, w, case=0):
        q = [(x * K, y * K) for x, y in p]
        for cc, ww in ([("#000000", w + 2 * case)] if case else []) + [(c, w)]: D.polygon(band(q, ww * K), fill=cc); svg.append(f'<polyline points="{" ".join("%.1f,%.1f" % tuple(v) for v in p)}" fill="none" stroke="{cc}" stroke-width="{ww}" stroke-linejoin="round"/>')
    def poly(p, c): D.polygon([(x * K, y * K) for x, y in p], fill=c); svg.append(f'<polygon points="{" ".join("%.1f,%.1f" % tuple(v) for v in p)}" fill="{c}"/>')
    def curve(p, c, w, case=0, over=False):
        runs = []; vis = []
        for x, y, z in p: xi, yi = min(max(int(x * SS), 0), W * SS - 1), min(max(int(y * SS), 0), H * SS - 1); vis.append(over or z < Z[yi, xi] + .002)
        i = 0
        while i < len(p) - 1:
            j = i
            while j < len(p) - 1 and vis[j + 1] == vis[i]: j += 1
            runs.append((vis[i], [q[:2] for q in p[i:min(j + 2, len(p))]])); i = j + 1
        for v, r in sorted(runs, key=lambda r: r[0]): len(r) > 1 and (stroke(r, c, w, case) if v else stroke(r, dim(c), min(w, 4)))
    def head(tip, frm, L, B, c, case=0):
        t, f = np.array(tip[:2]), np.array(frm[:2]); u = (t - f) / np.linalg.norm(t - f); v = np.array([-u[1], u[0]]); b = t - u * L
        if case: poly([t + u * case * 2, b - u * case + v * (B / 2 + case * 1.6), b - u * case - v * (B / 2 + case * 1.6)], "#000000")
        poly([t, b + v * B / 2, b - v * B / 2], c); return b
    def cut(p, L):
        """curve without its last L pixels, so the band ends inside the arrowhead"""
        q = np.array([x[:2] for x in p]); s = np.linalg.norm(q - q[-1], axis=1); return p[:max(2, int((s > L).sum()))]
    curve(J["az_ring"], AZ, 5); curve(J["el_ring"], EL, 5)
    for k, c in (("az", AZ), ("el", EL)): a = J[k + "_arc"]; b = cut(a, 40); curve(b, c, 24, 3, over=True); curve(J[k + "_zero"], c, 9, 0, over=True); head(a[-1], cut(a, 50)[-1], 54, 62, c, 3)
    at = lambda p, t: [p[0][i] + (p[-1][i] - p[0][i]) * t for i in (0, 1)]
    curve(J["d_in"], LA, 7, 3, over=True); curve(J["d_out"], LA, 7, 3, over=True); curve(cut(J["n"], 30), WH, 7, 3, over=True); head(J["n"][-1], J["n"][0], 44, 38, WH, 3); ti, to = .40, .80
    head(at(J["d_in"], ti), J["d_in"][0], 44, 38, LA, 3); head(at(J["d_out"], to), J["d_out"][0], 44, 38, LA, 3)
    pt = dict(S=J["d_in"][0], M=J["n"][0], T=J["d_out"][-1])
    for x, y, _ in pt.values():
        for r, c in ((29, "#000000"), (25, WH)): D.ellipse([(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K], fill=c); svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}"/>')
    pic = pic.resize((W, H), Image.LANCZOS); pic.save(OUT + ".png"); pic.resize((375, 315), Image.LANCZOS).save(OUT + "_slide-size.png"); f = io.BytesIO(); unit.save(f, "PNG")
    open(OUT + ".svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#000"/><image width="{W}" height="{H}" href="data:image/png;base64,{base64.b64encode(f.getvalue()).decode()}"/>' + "".join(svg) + "</svg>")
    r = lambda q: [round(q[0]), round(q[1])]; lab = dict(size=[W, H], **{k: r(v) for k, v in pt.items()}, n=r(J["n"][-1]), d_in=r(at(J["d_in"], ti)), d_out=r(at(J["d_out"], to)), azimuth=r(J["az_arc"][120]), azimuth_tip=r(J["az_arc"][-1]), azimuth_zero=r(J["az_arc"][0]), elevation=r(J["el_arc"][120]), elevation_tip=r(J["el_arc"][-1]), elevation_zero=r(J["el_arc"][0]))
    json.dump(lab, open(OUT + "_labels.json", "w"), indent=1); print(lab, "corner", pic.getpixel((3, 3)))
