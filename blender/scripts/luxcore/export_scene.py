"""Export the evaluated wide-shot scene for LuxCore: meshes, instances, baked textures, LED/beam data.
blender -b FILE.blend -P export_scene.py -- OUTDIR"""
import bpy, sys, json, os, time
import numpy as np
OUT = sys.argv[sys.argv.index("--") + 1]; os.makedirs(OUT, exist_ok=True); t0 = time.time()
sc = bpy.context.scene; D = bpy.data
for x in os.listdir(OUT):
    if x.endswith(".ply"): os.remove(f"{OUT}/{x}")                 # rebuilt by render_lux.py
p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"; p.get_devices()
for d in p.devices: d.use = d.type == "OPTIX"
sc.cycles.device = "GPU"; sc.render.engine = "CYCLES"; sc.cycles.samples = 1; sc.cycles.use_denoising = False
D.objects["haze volume"].hide_render = True

# ---------- bake linked base colours / roughness ----------
def principled(m): return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
def as_emission(m, sock):
    t = m.node_tree; out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    old = out.inputs["Surface"].links[0].from_socket; e = t.nodes.new("ShaderNodeEmission")
    s = principled(m).inputs[sock]
    if s.is_linked: t.links.new(s.links[0].from_socket, e.inputs[0])
    else: v = s.default_value; e.inputs[0].default_value = v if hasattr(v, "__len__") else (v, v, v, 1)
    t.links.new(e.outputs[0], out.inputs["Surface"])
    return lambda: (t.links.new(old, out.inputs["Surface"]), t.nodes.remove(e))
def pick(o):
    for x in bpy.context.view_layer.objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
slab = D.objects["concrete slab"]; pick(slab)
uv = slab.data.uv_layers.new(name="flat")
for l in slab.data.loops:
    c = slab.data.vertices[l.vertex_index].co; uv.data[l.index].uv = (c.x / 30.6 + .5, c.y / 42.6 + .5)
sm = slab.data.materials[0]; tex = sm.node_tree.nodes.new("ShaderNodeTexImage"); sm.node_tree.nodes.active = tex
W, H = 4608, 6400
def bake_img(name, kind):
    if os.path.exists(f"{OUT}/{name}.npy"): return            # delete the .npy to rebake
    im = D.images.new(name, W, H, float_buffer=True); im.colorspace_settings.name = "Non-Color"; tex.image = im
    bpy.ops.object.bake(type=kind, margin=0)
    a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); np.save(f"{OUT}/{name}.npy", a.reshape(H, W, 4)[:, :, :3])
u = as_emission(sm, "Base Color"); bake_img("slab_kd", "EMIT"); u()
u = as_emission(sm, "Roughness"); bake_img("slab_rough", "EMIT"); u()
u = as_emission(sm, "Specular IOR Level"); bake_img("slab_spec", "EMIT"); u()
import shutil; shutil.copy(bpy.path.abspath("//textures/slab_height.npy"), f"{OUT}/slab_height.npy")          # joints and chips, metres
mean = {}
for o in [o for o in D.objects if o.type == "MESH" and not o.hide_render and o.name in bpy.context.view_layer.objects and o != slab]:
    ms = [m for m in o.data.materials if m and m.node_tree and "wear" not in m and principled(m) and principled(m).inputs["Base Color"].is_linked]      # wear maps go over as images
    if not ms or o.users_collection[0].name.startswith(("UNIT", "RETIRED")): continue
    cf = f"{OUT}/kd_{o.name}.npy".replace("+", "p"); hit = os.path.exists(cf)
    pick(o); us = [] if hit else [as_emission(m, "Base Color") for m in ms]
    ca = o.data.color_attributes.new("lux_kd", "FLOAT_COLOR", "POINT"); o.data.color_attributes.active_color = ca
    a = np.empty(len(ca.data) * 4, np.float32)
    if hit: a = np.load(cf); ca.data.foreach_set("color", a)
    else:
        bpy.ops.object.bake(type="EMIT", target="VERTEX_COLORS"); ca.data.foreach_get("color", a); np.save(cf, a)
    a = a.reshape(-1, 4)[:, :3]
    for m in ms: mean.setdefault(m.name, []).append((len(a), a.mean(0)))
    for f in us: f()
mean = {k: (sum(n * c for n, c in v) / sum(n for n, _ in v)).tolist() for k, v in mean.items()}
print("BAKED", {k: [round(x, 3) for x in v] for k, v in mean.items()}, round(time.time() - t0, 1))

# ---------- meshes + instances ----------
dg = bpy.context.evaluated_depsgraph_get(); meshes, inst = {}, []
SKIP = {"laser beam (instanced)", "haze", "exit sign face"}
ob = D.objects["V4 RING ARRAY (geometry nodes)"]
oe = ob.evaluated_get(dg); gs = oe.evaluated_geometry(); pc = gs.instances_pointcloud()          # keep oe and gs alive
at = lambda n, k, w: (lambda a: (pc.attributes[n].data.foreach_get(k, a), a.reshape(-1, w))[1])(np.empty(len(pc.attributes[n].data) * w, np.float32))
led, bcol, epow, w0, w1 = at("ledcol", "color", 4), at("bcol", "color", 4), at("epow", "value", 1), at("w0", "value", 1), at("w1", "value", 1)
def top_index(q):                                   # which top-level geometry-nodes instance a nested one belongs to
    pid = [i for i in q.persistent_id if i != 0x7fffffff]
    return pid[-1] if pid else -1
beams = []
for q in dg.object_instances:
    o = q.object; oo = o.original
    if o.type not in ("MESH", "CURVE") or oo.hide_render or oo == ob or oo.name == "haze volume": continue
    ti = top_index(q) if (q.is_instance and q.parent and q.parent.original == ob) else -1
    M = np.array(q.matrix_world, dtype=np.float64)
    if oo.name == "beam unit":
        beams.append(dict(M=M.tolist(), col=bcol[ti][:3].tolist(), w0=float(w0[ti][0]), w1=float(w1[ti][0]))); continue
    key = o.data.name + "|" + oo.name
    if key not in meshes:
        me = o.to_mesh(); me.calc_loop_triangles(); nt = len(me.loop_triangles); parts = []
        if nt:
            co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            cn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3)
            lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
            tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
            tm = np.empty(nt, np.int32); me.loop_triangles.foreach_get("material_index", tm)
            tp = np.empty(nt, np.int32); me.loop_triangles.foreach_get("polygon_index", tp)
            slots = [s.material.name if s.material else None for s in o.material_slots] or [None]
            tm = np.clip(tm, 0, len(slots) - 1)
            vc = None
            if "lux_kd" in me.color_attributes:
                vc = np.empty(len(me.vertices) * 4, np.float32); me.color_attributes["lux_kd"].data.foreach_get("color", vc); vc = vc.reshape(-1, 4)[:, :3]
            wu = None
            if "wear" in me.uv_layers: wu = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["wear"].data.foreach_get("uv", wu); wu = wu.reshape(-1, 2)
            lit = None
            if "lit" in me.attributes:
                lit = np.empty(len(me.polygons), np.float32); me.attributes["lit"].data.foreach_get("value", lit); lit = lit[tp] > .5
            for mi in np.unique(tm):
                mn = slots[mi]
                if mn in SKIP or mn is None: continue
                for tag, sel in ((("lit", (tm == mi) & lit), ("", (tm == mi) & ~lit)) if lit is not None else (("", tm == mi),)):
                    T = tl[sel]
                    if not len(T): continue
                    L_ = T.ravel(); kk = np.concatenate([lv[L_][:, None], np.round(cn[L_] * 500).astype(np.int32)], 1)
                    if wu is not None: kk = np.concatenate([kk, np.round(wu[L_] * 1e6).astype(np.int32)], 1)
                    _, fi, inv = np.unique(kk, axis=0, return_index=True, return_inverse=True); src = L_[fi]
                    fn = f"m{len(meshes)}_{len(parts)}"
                    d = dict(v=co[lv[src]], n=cn[src], t=inv.reshape(-1, 3).astype(np.int32))
                    if vc is not None: d["c"] = vc[lv[src]]
                    if wu is not None: d["uv"] = wu[src]
                    if oo == slab: d["uv"] = np.stack([d["v"][:, 0] / 30.6 + .5, d["v"][:, 1] / 42.6 + .5], 1).astype(np.float32)
                    np.savez(f"{OUT}/{fn}.npz", **d); parts.append((fn, mn + ("#lit" if tag else "")))
        meshes[key] = parts; o.to_mesh_clear()
    inst.append(dict(parts=meshes[key], M=M.tolist(), obj=oo.name, led=led[ti][:3].tolist() if ti >= 0 else None,
                     bcol=bcol[ti][:3].tolist() if ti >= 0 else None, epow=float(epow[ti][0]) if ti >= 0 else 0))
mats = {}
for m in D.materials:
    b = principled(m) if m.node_tree else None
    if b:
        g = lambda n: (None if b.inputs[n].is_linked else (list(b.inputs[n].default_value)[:3] if n == "Base Color" else b.inputs[n].default_value))
        mats[m.name] = dict(kd=mean.get(m.name) or g("Base Color"), rough=g("Roughness"), metal=g("Metallic"), trans=g("Transmission Weight"), coat=g("Coat Weight"), sheen=g("Sheen Weight"))
        if "wear" in m: mats[m.name]["wear"] = m["wear"]                              # painted wear maps, textures/wear_<name>_*.npy (platform_wear.py)
        if "radiance" in m: mats[m.name]["radiance"] = list(m["radiance"])          # monitor screens (show_station.py)
E_ = lambda n: next(x for x in D.materials[n].node_tree.nodes if x.type == "EMISSION").inputs["Strength"].default_value
json.dump(dict(inst=inst, beams=beams, cones=[list(D.objects[f"cone source {t}"].matrix_world.translation) for t in "LR" if f"cone source {t}" in D.objects], mats=mats, panel=E_("panel LED die (ledcol)"), ring=D.materials["PETG light_ring__PETG_translucent"].node_tree.nodes["ring L"].inputs[1].default_value,
               power=3.3333), open(f"{OUT}/scene.json", "w"))
print("EXPORTED meshes", len(meshes), "instances", len(inst), "beams", len(beams), round(time.time() - t0, 1), "s")
for n in ("panel LED emitters 3535", "light ring (PETG translucent)"):
    print("LEDCHK", n, [(np.round(np.array(i["M"])[:2, 3], 1).tolist(), np.round(i["led"], 2).tolist() if i["led"] else None) for i in inst if i["obj"] == n][:12])
