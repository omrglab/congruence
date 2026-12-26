"""The LED light surfaces for Unreal, from the same numbers as luxcore/fog_glow.py (its light points, its fitted strengths .212 / .393). lights.py EXPDIR layout.json -> adds "lights": centre, normal, width, height (m), W/sr straight ahead per colour, unit, kind (0 base ring side, 1 arm window)"""
import sys, os, types, json, numpy as np, tempfile
E, LAY = sys.argv[1:3]; V = "C:/Congruence/viz/luxcore/"; g = types.ModuleType("gpu"); g.init = lambda: None; g.types = types.SimpleNamespace(GPUTexture=lambda *a, **k: None, Buffer=lambda *a, **k: None); sys.modules["gpu"] = g
d = tempfile.mkdtemp(); np.save(d + "/g.npy", np.zeros((2, 2, 2))); json.dump([-4, 4, -4, 4, 0, 6.8], open(d + "/g.json", "w")); os.environ.update(HAZE="0", FOG="0", LENS="0", LUXCAM='{"o":[0,0,0],"t":[0,1,0],"f":26}')
src = open(V + "fog_glow.py", encoding="utf-8").read(); src = src[:src.index("P = np.array(P, np.float32); NL")]; sys.argv = ["x", "--", E, d + "/g.npy", d + "/g.json", "x", "x"]; G = {"__file__": V + "fog_glow.py"}; exec(src, G); P = np.array(G["P"]); out = []
for k in range(16):
    for kind in (0, 1):
        q = P[(P[:, 9] == k) & (P[:, 10] == kind)]
        for n in np.unique(q[:, 3:6].round(5), axis=0):
            p = q[np.abs(q[:, 3:6] - n).max(1) < 1e-4]; t = np.array([-n[1], n[0], 0]); a = (p[:, :3] - p[:, :3].mean(0)) @ t; z = p[:, 2]
            out.append(dict(c=p[:, :3].mean(0).tolist(), n=n.tolist(), w=float(np.ptp(a) * (5 / 4 if kind == 0 else 2)), h=float(.018 if kind == 0 else np.ptp(z) * 6 / 5), I=(p[:, 6:9].sum(0) * (.212, .393)[kind]).tolist(), unit=k, kind=kind))
L = json.load(open(LAY)); L["lights"] = out; json.dump(L, open(LAY, "w")); print(len(out), "lights", out[0], out[4])
