"""Printed ASA / PETG with real layers. Run on an export folder, after export_scene.py:   python print_layers.py EXPDIR
Every printed part (print_up in mesh/parts.json = hardware's print direction) is split into  @wall (layer lines, one per LAYER of height, so slopes show wider steps), @top (lines at 45 deg, also bridges) and @bed (textured plate grain).
Relief in metres: print_{wall,top,bed}_{height,rough}.npy, rows = up. Changes scene.json and adds files; run twice = no change."""
import json, os, re, sys, numpy as np
E = sys.argv[1]; LAYER, LINE = float(os.environ.get("LAYER", .20)), float(os.environ.get("LINE", .42))          # mm
NW, PW, UW = 640, 10, 2048; NT, UT = 200, 512; BED, NB = 40.0, 2048                                  # wall map: 640 layers of 10 px, once round the part; top map: 200 lines; plate map: 40 mm square
rng = np.random.default_rng(7)
def smooth(shape, *sig):                                                    # periodic noise, blurred by sig pixels per axis, spread 1
    f = np.fft.rfft2(rng.standard_normal(shape)); a, b = np.fft.fftfreq(shape[0])[:, None], np.fft.rfftfreq(shape[1])[None]
    n = np.fft.irfft2(f * np.exp(-2 * np.pi ** 2 * ((a * sig[0]) ** 2 + (b * sig[1]) ** 2)), shape); return (n / n.std()).astype(np.float32)
def beads(n, px, w, depth, off, wob, band):                                  # rounded beads, each a little in or out, wandering along its length
    q = (np.arange(px) + .5) / px * 2 - 1; prof = depth * (1 - q ** 2); one = rng.standard_normal((n, 1)) * off + smooth((n, 4), 6, 4)[:, :1] * band + smooth((n, w), .6, w / 90) * wob
    return (prof[None, :, None] + one[:, None, :]).reshape(n * px, w).astype(np.float32), one
um = 1e-6; hw, one = beads(NW, PW, UW, 30 * um, 4 * um, 3 * um, 5 * um)
x = np.arange(UW)[None]; s = UW * .25 + smooth((NW, 4), .7, 4)[:, :1] * 1.2; hw += np.repeat(22 * um * np.exp(-((x - s) / 1.3) ** 2) * (1 + .5 * rng.standard_normal((NW, 1))), PW, 0).astype(np.float32)      # seam at the back
g = lambda n, px, a, b: np.repeat(np.clip(a + b * n, .05, .95), px, 0).astype(np.float32)
rw = g(.6 * rng.standard_normal((NW, 1)) + .8 * smooth((NW, UW), 5, 60), PW, 0, 1) if 0 else np.repeat((.6 * rng.standard_normal((NW, 1)) + .8 * smooth((NW, UW), 5, 60)).astype(np.float32), PW, 0)      # unit spread, scaled per plastic
ht, _ = beads(NT, 10, UT, 13 * um, 2.5 * um, 2 * um, 1 * um); rt = np.repeat((rng.standard_normal((NT, 1)) * .6 + .8 * smooth((NT, UT), 2, 20)).astype(np.float32), 10, 0)
n = smooth((NB, NB), 5, 5); hb = (11 * um * np.clip(n + .4 * smooth((NB, NB), 11, 11), -1.2, 2.2)).astype(np.float32); rb = smooth((NB, NB), 60, 60)
for k, h, r in (("wall", hw, rw), ("top", ht, rt), ("bed", hb, rb)): np.save(f"{E}/print_{k}_height.npy", h); np.save(f"{E}/print_{k}_rough.npy", r[::4, ::4].copy())
J = json.load(open(E + "/scene.json")); P = {v["name"]: v for k, v in json.load(open(os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/mesh/parts.json")).items() if k != "_frame"}
if any("@" in m for I in J["inst"] for _, m in I["parts"]): sys.exit("PRINT already split, maps rewritten")
new = {}; tot = {}
for I in J["inst"]:
    md = P.get(re.sub(r"\.\d{3}$", "", I["obj"])); out = []
    for fn, mn in I["parts"]:
        if not (md and md["printed"] and md["print_up"] and mn.startswith("ASA ")): out.append([fn, mn]); continue
        if fn not in new:
            d = np.load(f"{E}/{fn}.npz"); v, nn, t = d["v"].astype(np.float64), d["n"], d["t"]; k_ = np.linalg.norm(np.array(I["M"])[:3, 0]); v = v * (1000 * k_)      # mm
            up = np.array(md["print_up"], float); a = np.array([0, 0, 1.0]) if abs(up[2]) < .5 else np.array([0, 1.0, 0]); a -= up * (a @ up); a /= np.linalg.norm(a); b = np.cross(up, a)
            h = v @ up; h -= h.min(); p = v[t]; c = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); l = np.linalg.norm(c, axis=1); fu = c @ up / np.maximum(l, 1e-12); tb = h[t].max(1)
            cl = np.where(fu > .985, 1, np.where(fu < -.985, np.where(tb < .3, 2, 1), 0)); A, Bv = v @ a, v @ b; mid = [(A.min() + A.max()) / 2, (Bv.min() + Bv.max()) / 2]; ang = np.arctan2(Bv - mid[1], A - mid[0]) / (2 * np.pi)
            new[fn] = []
            for ci, cn in enumerate(("wall", "top", "bed")):
                s_ = cl == ci
                if not s_.any(): continue
                T = t[s_]
                if ci == 0: u = ang[T]; u = np.where(u.max(1, keepdims=True) - u > .5, u + 1, u); w = h[T] / (LAYER * NW)
                elif ci == 1: u = (A[T] + Bv[T]) / 2 ** .5 / (UT * .2); w = (Bv[T] - A[T]) / 2 ** .5 / (LINE * NT)
                else: u, w = A[T] / BED, Bv[T] / BED
                kk = np.concatenate([T.reshape(-1, 1).astype(np.float64), np.round(u.reshape(-1, 1), 7), np.round(w.reshape(-1, 1), 7)], 1); q, inv = np.unique(kk, axis=0, return_inverse=True); vi = q[:, 0].astype(int)
                f = f"{fn}_{cn}"; np.savez(f"{E}/{f}.npz", v=d["v"][vi], n=nn[vi], t=inv.reshape(-1, 3).astype(np.int32), uv=q[:, 1:].astype(np.float32)); new[fn].append((f, cn)); tot.setdefault(md["name"], {})[cn] = round(float(l[s_].sum() / 2 / 100), 1)
        out += [[f, f"{mn}@{cn}"] for f, cn in new[fn]]
    I["parts"] = out
for m in list(J["mats"]):
    if m.startswith("ASA "):
        for c in ("wall", "top", "bed"): J["mats"][f"{m}@{c}"] = dict(J["mats"][m], print=c, petg="_arm" in m)      # arm panels are black PETG (engineering/ASSEMBLY.md)
json.dump(J, open(E + "/scene.json", "w")); print("PRINT split", len(new), "parts, cm2 per face kind:"); [print("  ", k, v) for k, v in tot.items()]
