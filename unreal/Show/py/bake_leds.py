"""How the light of the single LED chips lies on the translucent base ring and inside the arms, calculated once with Cycles and stored in the meshes (vertex colour = square root of radiance / chip radiance / TOP). The light colour of each unit multiplies it in Unreal.
blender -b --factory-startup -P bake_leds.py -- EXPDIR IMPORTDIR [SAMPLES]      after to_unreal.py; rewrites unit_1 (mirror head), unit_2 (yoke), unit_4 (base) .glb and writes bake.json"""
import bpy, sys, json, os, time, numpy as np
A = sys.argv[sys.argv.index("--") + 1:]; E, O = A[:2]; SPP = int(A[2]) if len(A) > 2 else 256; t0 = time.time(); HERE = os.path.dirname(os.path.abspath(__file__))
src = open(HERE + "/to_unreal.py", encoding="utf-8").read(); src = src[:src.index("import re; names")]; sys.argv = ["x", E, O]; G = {}; exec(src, G); J, key, glb = G["J"], G["key"], G["glb"]
LAY = json.load(open(O + "/layout.json")); MID = {m["name"]: k for k, m in LAY["mats"].items()}; U = {u["mesh"]: u for u in LAY["units"]}
def split(v, n, t, L):                               # cut every edge longer than L in half until none is left; neighbours stay joined because only the edge length decides
    T = np.concatenate([v[t], n[t]], 2)
    for _ in range(12):
        e = np.linalg.norm(T[:, [1, 2, 0], :3] - T[:, :, :3], axis=2) > L; c = e.sum(1)
        if not c.any(): break
        out = [T[c == 0]]; mid = lambda a, b: (a + b) / 2
        for k in (1, 2, 3):
            for r in range(3):
                pat = {1: [1, 0, 0], 2: [1, 1, 0], 3: [1, 1, 1]}[k]; s = (np.roll(e, -r, 1) == pat).all(1) & (c == k)
                if k == 3 and r: continue
                q = np.roll(T[s], -r, 1); a, b, d = q[:, 0], q[:, 1], q[:, 2]; m0, m1, m2 = mid(a, b), mid(b, d), mid(d, a)
                tr = {1: [(a, m0, d), (m0, b, d)], 2: [(m0, b, m1), (a, m0, m1), (a, m1, d)], 3: [(a, m0, m2), (m0, b, m1), (m2, m1, d), (m0, m1, m2)]}[k]; out += [np.stack(x, 1) for x in tr]
        T = np.concatenate(out)
    return T
def weld(T):
    q = T.reshape(-1, 6); n = q[:, 3:] / np.maximum(np.linalg.norm(q[:, 3:], axis=1, keepdims=True), 1e-9); k = np.concatenate([np.round(q[:, :3] * 1e6), np.round(n * 50)], 1).astype(np.int64); _, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); return q[i, :3], n[i], inv.reshape(-1, 3)
inbox = lambda c: (np.abs(c[:, 0]) > .057) & (np.abs(c[:, 0]) < .0866) & (np.abs(c[:, 1]) < .0205) & (c[:, 2] > -.1005) & (c[:, 2] < .0245)
def load(u, M=None, fine=None):                      # -> list of (object, material, v, n, t) in the mesh's own frame, m; M: into the frame of the light calculation
    R = []
    for o in U[u]["objs"]:
        I = next(i for i in J["inst"] if i["obj"] == o and key(i["M"]) == 0); k = float(np.linalg.norm(np.array(I["M"])[:3, 0]))
        for fn, m in I["parts"]:
            d = np.load(f"{E}/{fn}.npz"); v, n, t = d["v"] * k, d["n"].astype(float), d["t"]; w = v if M is None else v @ M[:3, :3].T + M[:3, 3]
            s = fine(o, w[t]) if fine else None
            if s is not None and s[0].any():
                sel, L = s; a = weld(split(v, n, t[sel], L)); rest = t[~sel]; v2, n2, t2 = weld(np.concatenate([v[rest], n[rest]], 2)) if len(rest) else (np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3), int))
                R.append((o, m, a[0], a[1], a[2], 1)); 
                if len(rest): R.append((o, m, v2, n2, t2, 0))
            else: R.append((o, m, v, n, t, 0))
    return R
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; cp = bpy.context.preferences.addons["cycles"].preferences; cp.compute_device_type = "OPTIX"; cp.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in cp.devices]; sc.cycles.device = "GPU"
sc.cycles.samples = SPP; sc.cycles.max_bounces = 12; sc.cycles.diffuse_bounces = 8; sc.cycles.transmission_bounces = 8; sc.cycles.transparent_max_bounces = 16; sc.cycles.sample_clamp_indirect = 0; sc.cycles.caustics_reflective = False; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0
MAT = {}
def mat(m, on):
    if (m, on) in MAT: return MAT[(m, on)]
    x = bpy.data.materials.new(m); x.use_nodes = True; nt = x.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); N = lambda t: nt.nodes.new("ShaderNode" + t); kd = (J["mats"].get(m.split("#")[0]) or {}).get("kd") or [.3] * 3
    if "die" in m: b = N("Emission"); b.inputs[1].default_value = 1 if on else 0
    elif "light_ring" in m:
        b = N("AddShader"); d = N("BsdfDiffuse"); tr = N("BsdfTranslucent"); d.inputs[0].default_value = (.4, .4, .39, 1); tr.inputs[0].default_value = (.3, .3, .2928, 1); nt.links.new(d.outputs[0], b.inputs[0]); nt.links.new(tr.outputs[0], b.inputs[1])
    elif "clear PETG window" in m: b = N("BsdfTransparent"); b.inputs[0].default_value = (.92, .92, .92, 1)
    else: b = N("BsdfDiffuse"); b.inputs[0].default_value = (*kd, 1)
    nt.links.new(b.outputs[0], out.inputs[0]); MAT[(m, on)] = x; return x
def obj(name, v, n, t, m, on, M=None):
    if M is not None: v = v @ M[:3, :3].T + M[:3, 3]
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], t.tolist()); me.polygons.foreach_set("use_smooth", np.ones(len(t), bool)); me.materials.append(mat(m, on)); a = me.color_attributes.new("bake", "FLOAT_COLOR", "POINT"); me.color_attributes.active_color = a; o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def bake(P, M=None):                                 # P: parts; those with flag 1 get the light
    H = [obj(p[0], p[2], p[3], p[4], p[1], True, M) for p in P]; return H
def run(H, P):
    bpy.ops.object.select_all(action="DESELECT"); S_ = [h for h, p in zip(H, P) if p[5]]
    for h in S_: h.select_set(True); bpy.context.view_layer.objects.active = h
    bpy.ops.object.bake(type="COMBINED", target="VERTEX_COLORS"); R = []
    for h, p in zip(H, P):
        c = np.zeros((len(p[2]), 4), np.float32)
        if p[5]: h.data.color_attributes["bake"].data.foreach_get("color", c.ravel()) if False else None; b = np.zeros(len(p[2]) * 4, np.float32); h.data.color_attributes["bake"].data.foreach_get("color", b); c = b.reshape(-1, 4)
        R.append(c[:, :3])
    return R
M2, M1 = np.array(U["unit_2"]["M"][0]), np.array(U["unit_1"]["M"][0]); REL = np.linalg.inv(M2) @ M1
def touch(q): a, b = q.min(1), q.max(1); X = ((b[:, 0] > .055) & (a[:, 0] < .0866)) | ((a[:, 0] < -.055) & (b[:, 0] > -.0866)); return X & (a[:, 1] < .0205) & (b[:, 1] > -.0205) & (a[:, 2] < .0245) & (b[:, 2] > -.1005)      # triangles that reach into the space behind an arm window
cav = lambda o, q: (touch(q), .0035) if any(k in o for k in ("strip", "pcb", "pulley", "belt", "yoke body", "cover drive arm", "cover passive arm", "magnet cap")) and "window" not in o else None
yoke, head = load("unit_2", None, cav), load("unit_1", REL, cav); dies = load("unit_0"); base = load("unit_4", None, lambda o, q: (np.ones(len(q), bool), .003) if o.startswith("light ring (") else None); d2 = load("unit_3")
OUT = {}
Hd = bake(dies); Hy = bake(yoke); Hh = bake(head, REL); Cy = run(Hy, yoke); print("YOKE", round(time.time() - t0, 1)); Ch = run(Hh, head); print("HEAD", round(time.time() - t0, 1))
for h in Hd + Hy + Hh: bpy.data.objects.remove(h)
bake(d2); Hb = bake(base); bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, -.2849)); bpy.context.object.data.materials.append(mat("deck", True)); Cb = run(Hb, base); print("BASE", round(time.time() - t0, 1)); INFO = {}
def inner(v, n): x = np.abs(v[:, 0]); return (~((np.sign(v[:, 0]) * n[:, 0] < -.3) & (x < .068)) & (x > .0575) & (x < .0872) & (np.abs(v[:, 1]) < .0215) & (v[:, 2] > -.1015) & (v[:, 2] < .0255)).astype(float)[:, None]      # light only inside the arms: it leaked onto their outer faces as crumpled green patches
Cy = [c * inner(p[2], p[3]) for c, p in zip(Cy, yoke)]; Ch = [c * inner(p[2] @ REL[:3, :3].T + REL[:3, 3], p[3] @ REL[:3, :3].T) for c, p in zip(Ch, head)]
for u, P, C in (("unit_2", yoke, Cy), ("unit_1", head, Ch), ("unit_4", base, Cb)):
    lit = np.concatenate([c for c, p in zip(C, P) if p[5]] or [np.zeros((1, 3))]); top = float(np.percentile(lit, 99.7)) or 1.; parts = {}
    for p, c in zip(P, C): parts.setdefault(MID[p[1]], []).append((p[2], p[3], None, np.sqrt(np.clip(c / top, 0, 1)), p[4]))
    n = glb(f"{O}/{u}.glb", parts); INFO[u] = dict(top=top); print("BAKED", u, n, "triangles, top", round(top, 4), "median", np.median(lit, 0).round(5))
    for p, c in zip(P, C):
        if p[5]: print("   ", p[0][:40], len(c), "mean", c.mean(0).round(5), "p5/p95", np.percentile(c[:, 0], [5, 95]).round(5))
json.dump(INFO, open(O + "/bake.json", "w")); print("BAKE DONE", round(time.time() - t0, 1))
