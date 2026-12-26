"""Fog layer: smoke from a machine hidden on the floor in the middle of the ring platform. It fills the well, spills over the deck and
winds upward. Particles are carried by a rising, turning flow plus curl noise, then splatted to a density grid.
python fog.py OUT.npy   ->  float32 (nx, ny, nz) over x,y -5..5 m, z 0..7 m, 1.0 = dense wisp"""
import sys, numpy as np
OUT = sys.argv[1]; R = np.random.default_rng(8); N, STEPS, DT = 1300000, 130, .30; LO, HI = np.array([-5, -5, 0.]), np.array([5, 5, 7.]); G = (200, 200, 140)
def curl(cell):
    """tileable divergence-free noise, 48^3 cells, rms 1; cell = metres per grid step"""
    n = 48; f = [np.fft.fftfreq(n)[:, None, None], np.fft.fftfreq(n)[None, :, None], np.fft.rfftfreq(n)[None, None]]; k = np.sqrt(sum(a * a for a in f))
    A = [np.fft.rfftn(R.normal(size=(n, n, n))) * np.exp(-(k / .16) ** 2) * (k > .02) for _ in range(3)]; d = lambda a, i: np.fft.irfftn(2j * np.pi * f[i] * a, s=(n, n, n))
    V = np.stack([d(A[2], 1) - d(A[1], 2), d(A[0], 2) - d(A[2], 0), d(A[1], 0) - d(A[0], 1)], -1).astype(np.float32); return V / V.std(), cell
def look(T, p):
    V, c = T; q = p / c; i = np.floor(q).astype(np.int32); f = (q - i).astype(np.float32); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for e in (0, 1): o = o + V[(i[:, 0] + a) % 48, (i[:, 1] + b) % 48, (i[:, 2] + e) % 48] * ((f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if e else 1 - f[:, 2]))[:, None]
    return o
T1, T2, T3 = curl(.42), curl(.15), curl(.055)
age = np.sort(R.uniform(0, 1, N) ** .8 * STEPS).astype(int)[::-1]; heavy = R.beta(.8, 2.4, N).astype(np.float32); pulse = .55 + .45 * np.sin(age * .31 + 1.3 * np.sin(age * .083))
p = np.stack([R.normal(.12, .10, N), R.normal(-.08, .10, N), R.uniform(.15, .4, N)], -1).astype(np.float32)
for s in range(STEPS):
    n = np.searchsorted(-age, -s); q = p[:n]; x, y, z = q.T; r = np.hypot(x, y) + 1e-4; h = heavy[:n]
    w = 1.0 * np.exp(-z / 1.3) * (s < 25) + .26 * (1 - 1.5 * h) * np.clip((6.6 - z) / 2.5, -.2, 1)
    vr = .030 + .13 * np.exp(-((z - 1.25) / .45) ** 2) * (.3 + h) + .035 * z / 3; vt = .80 * r / (r * r + .9) * np.clip(z / .8, .2, 1)
    v = np.stack([x / r * vr - y / r * vt, y / r * vr + x / r * vt, w], -1); e = min(1, s / 8)
    q = q + DT * (v + e * (.115 * look(T1, q + s * .012) + .12 * look(T2, q + 7) + .06 * look(T3, q + 3))).astype(np.float32)
    r2 = np.hypot(q[:, 0], q[:, 1]); q[:, 2] = np.maximum(q[:, 2], .02); ring = (r2 > 2.03) & (r2 < 2.97) & (q[:, 2] < .965); well = ring & (r < 2.05) & (z < .9)          # the platform is solid
    q[ring & ~well, 2] = .965; k = (2.02 / r2)[well]; q[well, 0] *= k; q[well, 1] *= k; p[:n] = q
wt = (np.exp(-age * DT / 26) * pulse).astype(np.float32); D = np.zeros(G, np.float32); cs = (HI - LO) / G; b = np.quantile(age, [0, .2, .45, .7, 1])
fk = [np.fft.fftfreq(G[0], cs[0])[:, None, None], np.fft.fftfreq(G[1], cs[1])[None, :, None], np.fft.rfftfreq(G[2], cs[2])[None, None]]; k2 = sum(a * a for a in fk)
for a, c, sg in zip(b[:-1], b[1:], (.055, .065, .085, .12)):
    m = (age >= a) & (age <= c); H, _ = np.histogramdd(p[m], G, list(zip(LO, HI)), weights=wt[m]); D += np.fft.irfftn(np.fft.rfftn(H) * np.exp(-2 * (np.pi * sg) ** 2 * k2), s=G).astype(np.float32)
D = np.maximum(D, 0); c = [LO[i] + (np.arange(G[i]) + .5) * cs[i] for i in range(3)]; edge = np.minimum(1, np.minimum.reduce(np.broadcast_arrays((5 - abs(c[0]))[:, None, None], (5 - abs(c[1]))[None, :, None], (7 - c[2])[None, None])) / .8); D *= edge
# finer curl than the particles can carry: ridged noise stretched along the swirl
X, Y, Z = np.meshgrid(*c, indexing="ij"); rr = np.hypot(X, Y); an = np.arctan2(Y, X) + 0.45 * rr - .35 * Z; q = np.stack([rr * np.cos(an), rr * np.sin(an), Z], -1).reshape(-1, 3).astype(np.float32)
q = q + .16 * look(T2, q); f1 = look(T2, q * np.array([1.6, 1.6, 1.0], np.float32))[:, 0].reshape(G); f2 = look(T2, q + 5)[:, 1].reshape(G)
D *= np.clip(1.10 - .38 * np.abs(f1) + .25 * f2, .35, 1.8)
D = np.maximum(np.fft.irfftn(np.fft.rfftn(D) * np.exp(-2 * (np.pi * .035) ** 2 * k2), s=G), 0).astype(np.float32)
vis = D[:, :, int(1.1 / cs[2]):]; D /= np.quantile(vis[vis > vis.max() * .002], .97); D = D / (1 + .25 * D); np.save(OUT, D); print("grid", D.shape, "mean above deck", vis.mean(), "max", D.max(), "col depth", (D[90:110].sum(1).mean(0) * cs[1]).round(2)[::14])
