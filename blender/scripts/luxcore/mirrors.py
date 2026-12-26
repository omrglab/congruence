"""What the camera sees IN the mirrors. Light tracing cannot connect a perfect mirror to the lens (the connection has zero probability), so the
laser and led passes leave every mirror face black. Exact way round it: a flat mirror shows what a camera at the mirrored position would see
through the mirror's outline. So: mirror the eye in each mirror's plane, look along the plane's normal, near-clip exactly at the plane, and frame
the 100 x 100 mm face with an off-axis window. Same lights, same fog, same engine; the only factor added is the mirror's 90 % and the air between.
  python mirrors.py cams SCENEDIR OUT.json      -> one camera per mirror that faces the lens"""
import os, sys, json, numpy as np
MAIN = json.loads(os.environ["LUXCAM"]) if os.environ.get("LUXCAM") else {"o": [0.6, -12.2, 1.75], "t": [0, 0, 3.7], "f": 20}
def mirrors(D, eye):
    J = json.load(open(D + "/scene.json")); eye = np.array(eye, float); out = []
    for I in J["inst"]:
        for fn, mn in I["parts"]:
            if mn != "first-surface mirror": continue
            v = np.load(f"{D}/{fn}.npz")["v"].astype(float); M = np.array(I["M"]); lo, hi = v.min(0), v.max(0); y = v[:, 1].mean()
            w = lambda x, z: (M @ [x, y, z, 1])[:3]
            c = w((lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2); a = w(hi[0], (lo[2] + hi[2]) / 2) - c; b = w((lo[0] + hi[0]) / 2, hi[2]) - c   # half edges
            n = np.cross(a, b); n /= np.linalg.norm(n)
            if n @ (np.array([0, 0, 7.2]) - c) < 0: n = -n                # silvered side = the side the laser arrives on
            out.append(dict(c=c, a=a, b=b, n=n, cos=float((eye - c) @ n / np.linalg.norm(eye - c))))
    return out
def cam(m, eye):
    eye = np.array(eye, float); h = (eye - m["c"]) @ m["n"]; ve = eye - 2 * h * m["n"]       # mirrored eye, h behind the plane
    up = m["b"] / np.linalg.norm(m["b"]); rt = np.cross(m["n"], up); o = m["c"] - ve
    x, z, ha, hb = o @ rt / h, o @ up / h, np.linalg.norm(m["a"]) / h, np.linalg.norm(m["b"]) / h
    return dict(o=ve.tolist(), t=(ve + m["n"]).tolist(), f=18, up=up.tolist(), hither=float(h + 2e-4), win=[x - ha, x + ha, z - hb, z + hb])
SH = MAIN.get("shift", 0)                                                  # shift lens, see render_lux.py
SS, (W, H) = 4, [int(x) for x in os.environ.get("SIZE", "3280 1440").split()]                                                   # SIZE = "width height" of the picture (default: cover); coverage map is supersampled 4 x 4 per final pixel
def basis():
    e = np.array(MAIN["o"]); fw = np.array(MAIN["t"]) - e; fw /= np.linalg.norm(fw); rt = np.cross(fw, [0, 0, 1.0]); rt /= np.linalg.norm(rt); return e, fw, rt, np.cross(rt, fw), MAIN["f"] / 18 * W / 2
def seen(D):
    """pixel box of every mirror that faces the lens and is in the frame: {index: (x0, y0, x1, y1)}. Close-ups have mirrors beside and behind the camera: until 2026-12-25 they blew the mask up to 128464 x 19492 pixels and crashed the graphics card"""
    e, fw, rt, up, K = basis(); R = {}
    for i, m in enumerate(mirrors(D, e)):
        P = np.array([m["c"] + s * m["a"] + t * m["b"] for s in (-1, 1) for t in (-1, 1)]) - e; z = P @ fw
        if m["cos"] <= .03 or z.min() < .05: continue
        x, y = W / 2 + K * (P @ rt) / z, H / 2 - K * ((P @ up) / z - SH); q = x.min(), y.min(), x.max(), y.max()
        if q[2] > 0 and q[3] > 0 and q[0] < W and q[1] < H: R[i] = q
    return R
def region(D):
    """pixel box of the final frame that holds every mirror seen, never larger than the frame"""
    q = np.array(list(seen(D).values())); return max(int(q[:, 0].min()) - 3, 0), max(int(q[:, 1].min()) - 3, 0), min(int(q[:, 2].max()) + 4, W), min(int(q[:, 3].max()) + 4, H)
def add_reflections(tot, D, MD):
    """tot: denoised linear laser + led + wash image. MD: folder written by render_mirrors.sh"""
    from denoise import denoise
    e, fw, rt, up, K = basis(); x0, y0, x1, y1 = region(D); mask = np.load(MD + "/mask.npy")[..., 0]; h, w = mask.shape; ref = np.zeros((h, w, 3)); ms = mirrors(D, e)
    X, Y = np.meshgrid((np.arange(w) + .5) / SS + x0, (np.arange(h) + .5) / SS + y0); d = fw + ((X - W / 2) / K)[..., None] * rt - ((Y - H / 2) / K - SH)[..., None] * up
    for r in json.load(open(MD + "/cams.json")):
        m = ms[r["i"]]; t = sum(denoise(np.nan_to_num(np.load(f"{MD}/{p}_{r['i']}.npy"))).astype(float) for p in ("laser", "leds")); n = t.shape[0]
        q = e + d * (((m["c"] - e) @ m["n"]) / (d @ m["n"]))[..., None] - m["c"]; a, b = q @ m["a"] / (m["a"] @ m["a"]), q @ m["b"] / (m["b"] @ m["b"])
        right = np.cross(m["n"], m["b"]) @ m["a"] > 0                    # which way the reflection picture runs along the mirror's own x
        i, j = ((a if right else -a) + 1) / 2 * n, (1 - b) / 2 * n; ok = (abs(a) < 1.02) & (abs(b) < 1.02)
        ref[ok] = t[np.clip(j[ok].astype(int), 0, n - 1), np.clip(i[ok].astype(int), 0, n - 1)]
    out = (ref * .9 * mask[..., None]).reshape(h // SS, SS, w // SS, SS, 3).mean((1, 3)); tot = tot.copy(); tot[y0:y1, x0:x1] += out
    print("mirror reflections: box", (x0, y0, x1, y1), "mean", out.mean((0, 1)).round(5), "max", out.max((0, 1)).round(3), "coverage max %.2f" % mask.max()); return tot
if __name__ == "__main__" and sys.argv[1].startswith("mask"):
    x0, y0, x1, y1 = region(sys.argv[2]); K = basis()[4]
    print((x1 - x0) * SS, (y1 - y0) * SS) if sys.argv[1] == "masksize" else print(json.dumps(dict(MAIN, f=18, win=[(x0 - W / 2) / K, (x1 - W / 2) / K, (H / 2 - y1) / K + SH, (H / 2 - y0) / K + SH])))
if __name__ == "__main__" and sys.argv[1] == "cams":
    R = []; ok = seen(sys.argv[2])
    for i, m in enumerate(mirrors(sys.argv[2], MAIN["o"])):
        d = (m["c"] - MAIN["o"]); r = d - 2 * (d @ m["n"]) * m["n"]; r /= np.linalg.norm(r)
        print(i, "at", m["c"].round(2), "cos %.2f" % m["cos"], "reflects towards", r.round(2))
        if i in ok: R.append(dict(i=i, cam=cam(m, MAIN["o"])))
    json.dump(R, open(sys.argv[3], "w")); print(len(R), "mirrors face the camera")
