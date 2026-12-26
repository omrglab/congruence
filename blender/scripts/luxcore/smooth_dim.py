"""Previews only: evens out grain in dim areas of the light tracing passes before denoising. smooth_dim.py SRCDIR OUTDIR (beams_1, leds_1; other passes are copied). Averages over 13 x 13 px of the same surface (albedo and normal from aov_1); bright pixels stay as they are."""
import sys, os, shutil, numpy as np
S, O = sys.argv[1:3]; os.makedirs(O, exist_ok=True); ao = np.load(S + "/aov_1.npy").astype(np.float32); R = 6; FLOOR = int(sys.argv[3]) if len(sys.argv) > 3 else 352      # first floor row
for f in ("aov_1.npy", "wash_1.npy", "screens_1.npy", "scene.json"): shutil.copy(f"{S}/{f}", O)
for n in ("beams_1", "leds_1"):
    a = np.nan_to_num(np.load(f"{S}/{n}.npy")).astype(np.float32).reshape(ao.shape[0], ao.shape[1], -1)[..., :3]; L = a.sum(2); lim = np.percentile(L, 97); d = np.minimum(a, a * (lim / np.maximum(L, 1e-9))[..., None]); num = np.zeros_like(a); den = np.zeros(L.shape, np.float32)
    for y in range(-R, R + 1):
        for x in range(-R, R + 1):
            w = np.exp(-((np.roll(ao, (y, x), (0, 1)) - ao) ** 2).sum(2) / .02) * (np.roll(L, (y, x), (0, 1)) <= lim * 3); num += np.roll(d, (y, x), (0, 1)) * w[..., None]; den += w
    keep = np.clip((L / lim - 1) / 2, 0, 1)[..., None]
    if n == "beams_1": keep = np.maximum(keep, np.clip((FLOOR - np.arange(L.shape[0])) / 12, 0, 1)[:, None, None])      # beams in the air stay untouched, faint ones would vanish
    out = a * keep + num / np.maximum(den, 1e-6)[..., None] * (1 - keep); np.save(f"{O}/{n}.npy", out); print(n, "mean before %.6f after %.6f" % (a.mean(), out.mean()))
