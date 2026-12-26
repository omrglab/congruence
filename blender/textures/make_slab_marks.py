"""Use marks on the slab as a multiply image (30.6 x 42.6 m): tyre tracks to the roll-up door, scuffs, oil, drips, tape residue. No joints or lines."""
import numpy as np, math
from PIL import Image, ImageDraw, ImageFilter
W, H = 4080, 5680; K = W / 30.6; R = np.random.default_rng(12)
P = lambda x, y: ((x + 15.3) * K, (21.3 - y) * K)
def noise(cell, seed):
    r = np.random.default_rng(seed); a = Image.fromarray((r.random((int(H / cell) + 3, int(W / cell) + 3)) * 255).astype(np.uint8)); return np.asarray(a.resize((W, H), Image.BICUBIC), np.float32) / 255
n1, n2, n3 = noise(60, 1), noise(9, 2), noise(2.2, 3); brk = np.clip((.55 * n1 + .3 * n2 + .25 * n3 - .40) * 4, 0, 1)
lay = lambda: Image.new("L", (W, H), 0)
arr = lambda im, b=0: np.asarray(im.filter(ImageFilter.GaussianBlur(b)) if b else im, np.float32) / 255
C = np.ones((H, W, 3), np.float32)
def mul(k, t):
    k = np.clip(k, 0, 1)[..., None]; np.multiply(C, 1 - k * (1 - np.array(t, np.float32)), out=C)
def track(p0, h0, turn, n, gauge, w, a):
    """two wheel paths of a forklift/pallet truck: start, heading, curvature list"""
    im = lay(); d = ImageDraw.Draw(im); x, y, h = *p0, h0; L_, R_ = [], []
    for i in range(n):
        h += turn[int(i * len(turn) / n)] * .15; x += math.cos(h) * .15; y += math.sin(h) * .15; s = (-math.sin(h), math.cos(h))
        L_.append(P(x + s[0] * gauge / 2, y + s[1] * gauge / 2)); R_.append(P(x - s[0] * gauge / 2, y - s[1] * gauge / 2))
    for q in (L_, R_):
        v = np.convolve(R.uniform(0, 1, n + 24), np.ones(18) / 18, "same"); v = np.clip((v - .38) * 5, 0, 1) * np.minimum(1, np.minimum(np.arange(n + 24), n - np.arange(n + 24)) / 14).clip(0)
        for i in range(n - 2): d.line([q[i], q[i + 1], q[i + 2]], fill=int(255 * a * v[i]), width=max(2, int(w * K * R.uniform(.8, 1.05))))
    return arr(im, 2.2)
dn = -math.pi / 2
for (p, h, t, n, a) in (((11.0, 21), dn, (0, -.15, -.35, -.1), 95, .75), ((12.4, 21), dn, (0, .02, -.25, -.4, 0), 120, .6), ((11.7, 21), dn, (0, 0, .05, 0), 150, .5), ((12.0, 14.5), dn - .5, (-.6, -.7, -.3), 40, .8),
                        ((-13, 9), 0.2, (.1, 0, -.1), 130, .35), ((8.5, 18), math.pi, (.05, 0, .1, -.1), 110, .45), ((13, -4), 1.9, (0, .1, 0), 120, .4)):
    mul(track(p, h, t, n, .92, .17, a) * np.clip(brk * 1.3 - .15 + .35 * (n3 - .5), 0, 1), (.62, .61, .60))
im = lay(); d = ImageDraw.Draw(im)                                       # scuffs and drag marks
for _ in range(420):
    x, y = R.uniform(-15, 15), R.uniform(-21, 21); h = R.uniform(0, 6.3); l = R.exponential(.35) + .08; d.line([P(x, y), P(x + math.cos(h) * l, y + math.sin(h) * l + R.normal(0, .03))], fill=int(R.uniform(60, 220)), width=int(R.choice((1, 1, 2, 3))))
mul(arr(im, .6) * .75, (.55, .54, .53))
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32); n4 = noise(26, 7)
for _ in range(46):                                                       # oil and spills, soft uneven edges
    x, y, r = R.uniform(-14.5, 14.5), R.uniform(-20.5, 20.5), R.exponential(.13) + .05; cx, cy = P(x, y); q = int(r * 2.6 * K)
    sl = np.s_[max(0, int(cy) - q):int(cy) + q, max(0, int(cx) - q):int(cx) + q]; e = R.uniform(.6, 1); th = R.uniform(0, 3)
    X, Y = XX[sl] - cx, YY[sl] - cy; X, Y = X * math.cos(th) + Y * math.sin(th), (Y * math.cos(th) - X * math.sin(th)) / e
    d = np.hypot(X, Y) / (r * K) + 1.6 * (n4[sl] - .5) + .9 * (n2[sl] - .5); C[sl] *= 1 - (np.clip((1.05 - d) * 2.2, 0, 1) * (.6 + .5 * n3[sl]) * R.uniform(.2, .55))[..., None] * (1 - np.array((.50, .48, .45), np.float32))
im = lay(); d = ImageDraw.Draw(im)                                       # drips and spots
for _ in range(1500):
    x, y, r = R.uniform(-15.2, 15.2), R.uniform(-21.2, 21.2), R.exponential(.008) + .004; d.ellipse([*P(x - r, y + r), *P(x + r, y - r)], fill=int(R.uniform(80, 240)))
mul(arr(im) * .7, (.45, .44, .42))
im = lay(); d = ImageDraw.Draw(im)                                       # pale paint spots, old tape residue
for _ in range(260): x, y, r = R.uniform(-15, 15), R.uniform(-21, 21), R.exponential(.007) + .004; d.ellipse([*P(x - r, y + r), *P(x + r, y - r)], fill=200)
for _ in range(16):
    x, y, h, l = R.uniform(-12, 12), R.uniform(-15, 18), R.uniform(0, 3.1), R.uniform(.2, 1.1); d.line([P(x, y), P(x + math.cos(h) * l, y + math.sin(h) * l)], fill=110, width=int(.05 * K))
mul(arr(im, .7) * brk * .6, (1.55, 1.52, 1.45))
e = np.minimum.reduce([np.arange(W)[None] + 0 * np.arange(H)[:, None], (W - 1 - np.arange(W))[None] + 0 * np.arange(H)[:, None], np.arange(H)[:, None] + 0 * np.arange(W)[None], (H - 1 - np.arange(H))[:, None] + 0 * np.arange(W)[None]]) / K - .3
mul(np.exp(-np.maximum(e, 0) / .30) * np.clip(.1 + .7 * n4 * n1 * 1.6, 0, 1), (.62, .59, .54))   # dirt line along the walls
Image.fromarray((np.clip(C / 1.6, 0, 1) * 255 + .5).astype(np.uint8)).save(__file__.replace("make_slab_marks.py", "slab_marks.png")); print(C.mean((0, 1)))
