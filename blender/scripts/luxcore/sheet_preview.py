"""Instant, noise-free look at what the two laser cones cut out of a fog grid (single scattering only, no beams, no room). For tuning fog_fine.py.
<blender python> sheet_preview.py OUT.npy FOG=density HAZE=scatter FILE.vdb ..."""
import sys, numpy as np, openvdb
OUT, FOG, HAZE, FS = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4:]
W, H = 1100, 900; e = np.array([.6, -12.2, 1.75]); fw = np.array([0, 0, 3.7]) - e; fw /= np.linalg.norm(fw); rt = np.cross(fw, [0, 0, 1.0]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); K = 1822.2
X, Y = np.meshgrid(np.arange(W) + 1090, np.arange(H) + 270); d = fw + ((X - 1640) / K)[..., None] * rt - ((Y - 720) / K)[..., None] * up; d /= np.linalg.norm(d, axis=-1, keepdims=True); im = []
for F in FS:
    g = openvdb.read(F, "density"); hi = np.array(g.evalActiveVoxelBoundingBox()[1]) + 1; D = np.zeros(hi, np.float32); g.copyToArray(D); vx = 8 / hi[0]; L = np.zeros((H, W, 3))
    for ax, rad, P in ((-.427, 2.09, 6.1), (.427, 2.91, 6.1)):
        k0, k1 = (7.168 - e[2]) / 6.218, -d[..., 2] / 6.218; a0, a1 = e[0] - ax * (1 - k0), d[..., 0] + ax * k1; b0, b1 = e[1], d[..., 1]; r0, r1 = rad * k0, rad * k1
        A, B, C = a1 ** 2 + b1 ** 2 - r1 ** 2, 2 * (a0 * a1 + b0 * b1 - r0 * r1), a0 ** 2 + b0 ** 2 - r0 ** 2; q = B * B - 4 * A * C
        for sg in (-1, 1):
            t = (-B + sg * np.sqrt(np.maximum(q, 0))) / (2 * A); p = e + d * t[..., None]; k = k0 + k1 * t; ok = (q > 0) & (k > .02) & (k < 1) & (t > 0)
            ap = np.array([ax, 0, 7.168]); u = p - ap; ln = np.linalg.norm(u, axis=-1); u /= ln[..., None] + 1e-9; nx, ny = p[..., 0] - ax * (1 - k), p[..., 1]; tn = np.stack([-ny, nx, 0 * nx], -1); tn /= np.linalg.norm(tn, axis=-1, keepdims=True) + 1e-9
            n = np.cross(u, tn); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; cs = np.abs((n * d).sum(-1)); co = -(u * d).sum(-1); ph = (1 - .65 ** 2) / (4 * np.pi * (1 + .65 ** 2 - 1.3 * co) ** 1.5)
            i = np.clip(np.nan_to_num(np.stack([(p[..., 0] + 4) / vx, (p[..., 1] + 4) / vx, p[..., 2] / vx], -1)), 0, np.array(hi) - 1.001); j = i.astype(int); f = (i - j).astype(np.float32); s = 0; j2 = np.minimum(j + 1, hi - 1)
            for c in range(8):
                o = [(c >> m) & 1 for m in range(3)]; s = s + D[tuple((j2 if o[m] else j)[..., m] for m in range(3))] * np.prod([f[..., m] if o[m] else 1 - f[..., m] for m in range(3)], 0)
            L += np.where(ok, (s * FOG + HAZE) * ph * P / (2 * np.pi * np.maximum(k, .02) * rad) / np.maximum(cs, .02), 0)[..., None] * np.array([.5, .02, 1])
    im.append(L)
np.save(OUT, np.concatenate(im, 1).astype(np.float32))
