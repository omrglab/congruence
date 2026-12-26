"""The LuxCore export (scene.json + meshes) as glTF for Unreal. to_unreal.py EXPDIR OUTDIR
Unit parts that move together share one placement: they become one mesh, placed 16 times (base, yoke, mirror head, lights), so pan and tilt can move later. Everything else = room meshes in world position.
glTF axes (x, z, -y) so that Unreal ends up with (x, -y, z) x 100. OUTDIR/layout.json: placements, beams, light colours, material values."""
import sys, os, json, struct, collections, numpy as np
E, O = sys.argv[1:3]; J = json.load(open(E + "/scene.json")); os.makedirs(O, exist_ok=True); SKIP = ("spot disc",)
key = lambda M: int(round((np.degrees(np.arctan2(M[1][3], M[0][3])) + 90) / 22.5)) % 16
C = {}
def mesh(fn):
    if fn not in C: d = np.load(f"{E}/{fn}.npz"); C[fn] = {k: d[k] for k in d}
    return C[fn]
by = collections.defaultdict(list); [by[I["obj"]].append(I) for I in J["inst"] if I["obj"] not in SKIP]; unit = collections.defaultdict(list); room = []
for o, L in by.items():
    if len(L) == 16 and len({key(I["M"]) for I in L}) == 16 and len({json.dumps(I["parts"]) for I in L}) == 1:
        L = sorted(L, key=lambda I: key(I["M"])); unit[tuple(np.round([I["M"] for I in L], 4).ravel())].append(L)
    else: room += L
def glb(path, parts):                              # parts: material name -> list of (v, n, uv|None, c|None, t)
    prim, views, acc, blob, mats = [], [], [], bytearray(), []
    def put(a, ty, ct, tgt, mm=False):
        while len(blob) % 4: blob.append(0)
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=tgt)); blob.extend(a.tobytes()); q = dict(bufferView=len(views) - 1, componentType=ct, count=len(a), type=ty)
        if mm: q["min"], q["max"] = a.min(0).tolist(), a.max(0).tolist()
        acc.append(q); return len(acc) - 1
    for m, L in parts.items():
        v = np.concatenate([p[0] for p in L]); n = np.concatenate([p[1] for p in L]); o = np.cumsum([0] + [len(p[0]) for p in L]); t = np.concatenate([p[4] + a for p, a in zip(L, o)])
        ax = lambda a: np.ascontiguousarray(np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1), np.float32); n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        at = dict(POSITION=put(ax(v), "VEC3", 5126, 34962, True), NORMAL=put(ax(n), "VEC3", 5126, 34962))
        at["TEXCOORD_0"] = put(np.concatenate([(np.stack([p[2][:, 0], 1 - p[2][:, 1]], 1) if p[2] is not None else np.zeros((len(p[0]), 2))) for p in L]).astype(np.float32), "VEC2", 5126, 34962)
        if any(p[3] is not None for p in L): c = np.concatenate([(p[3] if p[3] is not None else np.ones((len(p[0]), 3))) for p in L])[:, :3]; at["COLOR_0"] = put(np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32), "VEC4", 5126, 34962)
        prim.append(dict(attributes=at, indices=put(t.astype(np.uint32).ravel(), "SCALAR", 5125, 34963), material=len(mats))); mats.append(dict(name=m))
    nm = os.path.basename(path)[:-4]; h = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=nm)], meshes=[dict(name=nm, primitives=prim)], materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))])
    j = json.dumps(h).encode(); j += b" " * (-len(j) % 4); blob += b"\0" * (-len(blob) % 4)
    open(path, "wb").write(struct.pack("<4sIIII", b"glTF", 2, 28 + len(j) + len(blob), len(j), 0x4E4F534A) + j + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob)); return sum(len(p[4]) for L in parts.values() for p in L)
import re; names = {}
def mid(m): names.setdefault(m, "M%03d" % len(names)); return names[m]
LAY = dict(units=[], room=[], beams=J["beams"], mats={}, led=[None] * 16)
for i, (M, objs) in enumerate(unit.items()):
    P = collections.defaultdict(list); k_ = float(np.linalg.norm(np.array(objs[0][0]["M"])[:3, 0]))      # some parts are in mm: the scale goes into the mesh
    for L in objs:
        for fn, m in L[0]["parts"]: d = mesh(fn); P[mid(m)].append((d["v"] * k_, d["n"], d.get("uv"), d.get("c"), d["t"]))
        if L[0]["obj"] == "panel LED emitters 3535":
            for I in L: LAY["led"][key(I["M"])] = I["led"]
    n = glb(f"{O}/unit_{i}.glb", P); LAY["units"].append(dict(mesh=f"unit_{i}", M=[(np.array(I["M"]) @ np.diag([1 / k_] * 3 + [1])).tolist() for I in objs[0]], objs=[L[0]["obj"] for L in objs])); print(f"unit_{i}", n, "triangles:", "; ".join(L[0]["obj"] for L in objs)[:230])
R = collections.defaultdict(lambda: collections.defaultdict(list))
for I in room:
    M = np.array(I["M"]); N = np.linalg.inv(M[:3, :3]).T; o = I["obj"]
    g = "building" if o.startswith(("detail", "rigid", "Z purl", "roof", "side ", "end ", "LED high", "concrete", "liner cap")) else "deck" if o.startswith(("ring deck", "fin ", "fin0", "fin1", "steel foot", "speaker", "TPU", "bracket")) and not o.startswith(("fin +", "fin -")) else "gear"
    if o.startswith("stand-in"): [mid(m) for _, m in I["parts"]]; continue                # plain figures of the layout scene: the video has MetaHumans
    for fn, m in I["parts"]:
        d = mesh(fn); v = d["v"] @ M[:3, :3].T + M[:3, 3]; t = d["t"][:, ::-1] if np.linalg.det(M[:3, :3]) < 0 else d["t"]; led = m.startswith(("panel LED", "WS2812B")); R[g][mid(m + (json.dumps([round(c, 4) for c in I["led"]]) if led else ""))].append((v, d["n"] @ N.T, d.get("uv"), d.get("c"), t))
for g, P in R.items(): print(g, glb(f"{O}/room_{g}.glb", P), "triangles", len(P), "materials"); LAY["room"].append("room_" + g)
for m, k in names.items(): LAY["mats"][k] = dict(name=m, **(J["mats"].get(re.sub(r"#lit|\[.*", "", m)) or {}))
json.dump(LAY, open(O + "/layout.json", "w")); print(len(names), "materials", sum(l is not None for l in LAY["led"]), "led colours")
