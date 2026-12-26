"""Light meshes for the live monitor. blender -b --factory-startup -P live_meshes.py -- EXPDIR OUTDIR(with layout.json)
Runs the LED light calculation of ../Show/py/bake_leds.py, then keeps only triangles that can be seen from outside, thins the rest, leaves out wires, plugs, screws and speakers."""
import sys, os, json, numpy as np, time
A_ = sys.argv[sys.argv.index("--") + 1:]; H_ = "C:/Congruence/viz/unreal/Show/py/"; sys.argv = ["x", "--", *A_[:2], "128"]; __file__ = H_ + "bake_leds.py"
exec(open(__file__, encoding="utf-8").read()); from mathutils.bvhtree import BVHTree; from mathutils import Vector
DROP = ("screw", "nuts", "vent", "etherCON", "interlock", "motor", "626", "belt", "shaft", "collar", "encoder chip", "stop plugs", "cord", "foam", "status LED", "window", "coupling", "LED strip WS", "feet", "magnet", "rain ring", "stub")
MT = lambda m: "ring" if "light_ring" in m else "mirror" if m == "first-surface mirror" else "die" if "die" in m else "body"
def thin(v, t, r):
    me = bpy.data.meshes.new("t"); me.from_pydata(v.tolist(), [], t.tolist()); o = bpy.data.objects.new("t", me); sc.collection.objects.link(o); w = o.modifiers.new("w", "WELD"); w.merge_threshold = 2e-5; d = o.modifiers.new("d", "DECIMATE"); d.ratio = r; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    q = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get("co", q); k = np.empty(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get("vertices", k); q = q.reshape(-1, 3).astype(float); k = k.reshape(-1, 3); bpy.data.objects.remove(o); return soup(q, k)
def soup(q, k):                                      # corner normals: smooth below 35 degrees
    a = q[k]; f = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); ar = np.linalg.norm(f, axis=1); ok = ar > 1e-13; k, f = k[ok], f[ok]; fn = f / ar[ok][:, None]; n = np.repeat(fn[:, None], 3, 1).copy(); vs = [[] for _ in q]
    for i, t in enumerate(k): [vs[j].append(i) for j in t]
    for i, t in enumerate(k):
        for c, j in enumerate(t): L = np.array(vs[j]); s = f[L[(fn[L] @ fn[i]) > .82]].sum(0); n[i, c] = s / max(np.linalg.norm(s), 1e-12)
    return weld(np.concatenate([q[k], n], 2))
def parts(P, C, ratio):
    R = []
    for p, c in zip(P, C):
        if any(s in p[0] for s in DROP): continue
        if p[5] or len(p[4]) < 60: R.append([p[1], p[2], p[3], p[4], c])
        else: v, n, t = thin(p[2], p[4], ratio if len(p[4]) > 1500 else .6); R.append([p[1], v, n, t, np.zeros((len(v), 3))])
    return R
RT = .07; Y, Hd_, B = parts(yoke, Cy, RT), parts(head, Ch, RT), parts(base, Cb, RT); D0 = [[p[1], p[2], p[3], p[4], np.ones((len(p[2]), 3))] for p in dies]
print("THIN", round(time.time() - t0, 1), [sum(len(p[3]) for p in q) for q in (Y, Hd_, B)]); V_, T_, of = [], [], 0; Mb = np.array(U["unit_4"]["M"][0]); I2 = np.linalg.inv(M2)
for q, M in ((Y, np.eye(4)), (Hd_, REL), (B, I2 @ Mb)):
    for p in q: w = p[1] @ M[:3, :3].T + M[:3, 3]; V_.append(w); T_.append(p[3] + of); of += len(w)
tree = BVHTree.FromPolygons(np.concatenate(V_).tolist(), np.concatenate(T_).tolist()); rng = np.random.default_rng(1); dirs = rng.normal(size=(20, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]
def seen(p, M):
    w = p[1] @ M[:3, :3].T + M[:3, 3]; a = w[p[3]]; n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-15)[:, None]; c = a.mean(1) + n * 2e-4; ok = np.zeros(len(a), bool)
    for i in range(len(a)):
        for d in dirs:
            if d @ n[i] < 0: d = -d
            if tree.ray_cast(Vector(c[i]), Vector(d + n[i] * .3))[0] is None: ok[i] = True; break
    return [p[0], p[1], p[2], p[3][ok], p[4]]
TOP = {}; OUT_ = A_[1]
def write(name, L):
    top = max([float(np.percentile(p[4], 99.7)) for p in L if MT(p[0]) != "die" and p[4].max() > 0] or [1.]); G_ = {}
    for p in L:
        if len(p[3]): u, k = np.unique(p[3], return_inverse=True); kd = np.array((J["mats"].get(p[0].split("#")[0]) or {}).get("kd") or [.3] * 3); m = MT(p[0]); G_.setdefault(m if m != "body" else MID[p[0]], []).append((p[1][u], p[2][u], None, np.sqrt(np.clip(p[4][u] / (1 if m == "die" else top), 0, 1)), k.reshape(-1, 3)))
    n = glb(f"{OUT_}/{name}.glb", G_); TOP[name] = top; print("LIVE", name, n, "triangles", {k: sum(len(q[4]) for q in v) for k, v in G_.items()})
write("yoke", [seen(p, np.eye(4)) for p in Y] + D0); write("head", [seen(p, REL) for p in Hd_]); write("base", [seen(p, I2 @ Mb) for p in B]); print("SEEN", round(time.time() - t0, 1))
# room, world position
R_ = {"deck": {}, "building": {}}; KEEP = ("ring deck", "fin ", "fin0", "fin1", "steel foot"); names = {}
for I in J["inst"]:
    o = I["obj"]; g_ = "deck" if o.startswith(KEEP) and not o.startswith(("fin +", "fin -")) else "building" if o.startswith(("rigid", "Z purl", "roof", "side ", "end ", "concrete")) else None
    if not g_: continue
    M = np.array(I["M"])
    for fn, m in I["parts"]:
        d = np.load(f"{E}/{fn}.npz"); v = d["v"] @ M[:3, :3].T + M[:3, 3]; t = d["t"][:, ::-1] if np.linalg.det(M[:3, :3]) < 0 else d["t"]; r = 1 if len(t) < 3000 else 3000 / len(t) if "insul" not in o else 9000 / len(t)
        v, n, t = thin(v, t, r) if r < 1 else (v, d["n"] @ np.linalg.inv(M[:3, :3]), t); R_[g_].setdefault(MID.get(m) or "body", []).append((v, n, None, None, t))
for g_, P in R_.items(): print("LIVE", g_, glb(f"{OUT_}/{g_}.glb", P), "triangles", len(P), "materials")
json.dump(TOP, open(OUT_ + "/top.json", "w")); print("LIVE DONE", round(time.time() - t0, 1))
