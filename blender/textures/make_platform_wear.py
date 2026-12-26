"""Transport wear for the ring platform. 1 pixel = 1 mm.
deck: the ring unrolled at radius 2.5 m (x = angle), rows = inner edge 51, top 900, outer edge 51 mm.  fins: 32 side views 840 x 900 mm (2 per fin), then 32 edge strips 1300 x 52 mm.
Writes wear_deck_* and wear_fins_*: kd (sRGB 8 bit), rough (8 bit), height (metres) as .npy for LuxCore, row 0 = v 0, and .png for Blender. Needs fin_outline.json (ring_platform.py)."""
import json, math, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
Image.MAX_IMAGE_PIXELS = None; HERE = os.path.dirname(os.path.abspath(__file__)); R = np.random.default_rng(1950)
WOOD, PRIMER = np.array([.30, .205, .115]), np.array([.115, .112, .105])

def noise(h, w, cell, seed):                                                   # smooth value noise, 0..1
    q = np.random.default_rng(seed).random((max(2, int(h / cell[0]) + 2), max(2, int(w / cell[1]) + 2)), np.float32); return np.asarray(Image.fromarray(q).resize((w, h), Image.BICUBIC))
class Sheet:
    def __init__(s, w, h, kd, rough, seed):
        s.w, s.h = w, h; s.kd = np.ones((h, w, 3), np.float32) * np.array(kd, np.float32); s.ro = np.full((h, w), rough, np.float32); s.z = np.zeros((h, w), np.float32)
        a = noise(h, w, (160, 240), seed) - .5; b = noise(h, w, (9, 9), seed + 1) - .5; s.kd *= (1 + .16 * a + .10 * b)[..., None]; s.ro += .05 * a + .03 * b; s.z += (noise(h, w, (3, 3), seed + 2) - .5) * 5e-5       # roller texture
    def box(s, x0, y0, x1, y1): return max(0, int(x0)), max(0, int(y0)), min(s.w, int(x1) + 1), min(s.h, int(y1) + 1)
    def mix(s, sl, m, col=None, rough=None, dz=None):
        if col is not None: s.kd[sl] += (np.asarray(col, np.float32) - s.kd[sl]) * m[..., None]
        if rough is not None: s.ro[sl] += (rough - s.ro[sl]) * m
        if dz is not None: s.z[sl] += dz * m
    def local(s, pts, pad, draw, blur=.55):
        x, y = np.array(pts).T; x0, y0, x1, y1 = s.box(x.min() - pad, y.min() - pad, x.max() + pad, y.max() + pad)
        if x1 - x0 < 2 or y1 - y0 < 2: return None, None
        im = Image.new("L", (x1 - x0, y1 - y0)); draw(ImageDraw.Draw(im), [(a - x0, b - y0) for a, b in pts]); im = im.filter(ImageFilter.GaussianBlur(blur)) if blur else im
        return (slice(y0, y1), slice(x0, x1)), np.asarray(im, np.float32) / 255
    def scratch(s, x, y, ang, l, deep=False, n=1):
        for k in range(n):                                                     # n = parallel lines from one drag
            t = np.linspace(0, l * R.uniform(.7, 1.1), 14); a = ang + np.cumsum(R.normal(0, .018, 14)); ox, oy = -math.sin(ang) * 4.5 * k * R.uniform(.7, 1.4), math.cos(ang) * 4.5 * k * R.uniform(.7, 1.4)
            p = list(zip(x + ox + t * np.cos(a), y + oy + t * np.sin(a))); sl, m = s.local(p, 3, lambda d, q: d.line(q, fill=255, width=2 if deep else 1))
            if sl is None: continue
            f = np.interp(np.arange(m.shape[1]), np.linspace(0, m.shape[1], 9), R.uniform(.35, 1, 9)); m = m * f
            if deep: s.mix(sl, m * .85, WOOD * R.uniform(.6, 1), .75, -.0004)
            else: s.mix(sl, m * R.uniform(.35, .8), PRIMER * R.uniform(.7, 1.1), .42, -.00005)
    def scuff(s, x, y, ang, l, w, k=1.):                                       # rubbed patch, streaky along its direction
        r = int(l / 2 + w); x0, y0, x1, y1 = s.box(x - r, y - r, x + r, y + r)
        if x1 - x0 < 4 or y1 - y0 < 4: return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); u = (xx - x) * math.cos(ang) + (yy - y) * math.sin(ang); v = -(xx - x) * math.sin(ang) + (yy - y) * math.cos(ang)
        st = R.random(4 * r + 8) ** 2.2; st2 = R.random((9, 4 * r + 8)); iv = np.clip(v * 1.3 + 2 * r, 0, 4 * r + 6).astype(int); iu = np.clip((u / l + .5) * 8, 0, 8).astype(int)
        m = np.exp(-(np.abs(u) / (l / 2)) ** 4 - (np.abs(v) / (w / 2)) ** 3) * st[iv] * (.45 + .8 * st2[iu, iv]); m = np.clip(m, 0, 1) * k
        s.mix((slice(y0, y1), slice(x0, x1)), m * .55, PRIMER * 1.1, .45)
    def dent(s, x, y, r, d):
        x0, y0, x1, y1 = s.box(x - 3 * r, y - 3 * r, x + 3 * r, y + 3 * r)
        if x1 - x0 < 3 or y1 - y0 < 3: return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); e = R.uniform(.65, 1); q = np.hypot((xx - x) / r, (yy - y) / (r * e)); sl = (slice(y0, y1), slice(x0, x1))
        s.z[sl] += -d * np.exp(-q ** 2 * 1.6) + .18 * d * np.exp(-((q - 1.35) / .3) ** 2)
        if R.random() < .45: s.mix(sl, np.exp(-((q - .95) / .16) ** 2) * (noise(y1 - y0, x1 - x0, (4, 4), int(R.integers(1e6))) > .55) * .5, PRIMER, .6)
    def chip(s, x, y, a, b, ang):                                              # paint and a splinter of the top ply gone
        t = np.linspace(0, 2 * np.pi, 15)[:-1]; q = R.uniform(.55, 1.1, 14); u, v = a * q * np.cos(t), b * q * np.sin(t); c, d = math.cos(ang), math.sin(ang)
        p = list(zip(x + u * c - v * d, y + u * d + v * c)); sl, m = s.local(p, 4, lambda g, z: g.polygon(z, fill=255))
        if sl is None: return
        g = np.clip(m * 3, 0, 1); s.mix(sl, g * .5, PRIMER * .8, .6); grain = .8 + .4 * noise(*m.shape, (2, 14), int(R.integers(1e6))); s.mix(sl, m * .9, WOOD * R.uniform(.7, 1.05), .8, -.0006); s.kd[sl] *= (1 + (grain - 1) * m)[..., None]
    def touchup(s, x, y, ang, l, w):                                           # fresh, slightly glossier black brushed over old damage
        for k in range(int(w / 14) + 1):
            o = (k - w / 28) * 13; t = np.linspace(-l / 2 * R.uniform(.7, 1), l / 2 * R.uniform(.7, 1), 8); p = list(zip(x + t * math.cos(ang) - o * math.sin(ang), y + t * math.sin(ang) + o * math.cos(ang) + R.normal(0, 1.2, 8)))
            sl, m = s.local(p, 12, lambda d, q: d.line(q, fill=255, width=16), 1.6)
            if sl is not None: s.mix(sl, m * .75, s.kd[sl].mean((0, 1)) * .55, .40, .00004)
    def rub(s, pts, width, cover, seed, k=.8):
        """worn edge: along a line of points 1 mm apart, paint rubbed through where slow noise says so"""
        n = len(pts); g = np.random.default_rng(seed); q = sum(np.interp(np.arange(n), np.linspace(0, n, max(3, int(n / c))), g.random(max(3, int(n / c)))) * a for c, a in ((170, .35), (37, .3), (9, .35)))
        w = np.clip((q - np.quantile(q, 1 - np.clip(cover, 0, 1))) * 14, 0, 1) * width * g.uniform(.6, 1.1, n)
        for (x, y), ww in zip(pts, w):
            if ww < .35: continue
            r = int(math.ceil(ww)) + 1; x0, y0, x1, y1 = s.box(x - r, y - r, x + r, y + r)
            if x1 <= x0 or y1 <= y0: continue
            yy, xx = np.mgrid[y0:y1, x0:x1]; m = np.clip(ww + .5 - np.hypot(xx - x, yy - y), 0, 1).astype(np.float32); c = PRIMER * 1.2 if ww < width * .8 else WOOD * .75; s.mix((slice(y0, y1), slice(x0, x1)), m * k * .6, c, .6)
    def save(s, name):
        kd = np.clip(s.kd, 0, 1); kd = np.where(kd <= .0031308, kd * 12.92, 1.055 * kd ** (1 / 2.4) - .055); k8 = (kd * 255 + .5).astype(np.uint8); r8 = (np.clip(s.ro, .05, 1) * 255 + .5).astype(np.uint8)
        for t, a in (("kd", k8), ("rough", r8), ("height", s.z.astype(np.float16) if 0 else s.z.astype(np.float32))): np.save(f"{HERE}/wear_{name}_{t}.npy", a)
        Image.fromarray(k8[::-1]).save(f"{HERE}/wear_{name}_kd.png"); Image.fromarray(r8[::-1]).save(f"{HERE}/wear_{name}_rough.png"); Image.fromarray((np.clip(s.z[::-1] * 1000 / 4 + .75, 0, 1) * 65535).astype(np.uint16)).save(f"{HERE}/wear_{name}_height.png")      # png: 4 mm range
        print(name, k8.shape, "mean kd", s.kd.mean((0, 1), dtype=np.float64).round(4), "lighter than 2x base: %.2f %%" % (100 * (s.kd[..., 0] > .11).mean()))

J = json.load(open(HERE + "/fin_outline.json"))
# ------------------------------------------------------------------ deck
W, H = 15708, 1002; E0, E1 = 51, 951; deck = Sheet(W, H, J["deck_kd"], .60, 7); px = lambda deg: (deg % 360) / 360 * W
joints = [px(11.25 + 45 * j) for j in range(8)]; units = [px(-90 + 22.5 * k) for k in range(16)]; row = lambda r: E0 + (r - 2.05) * 1000
for k in range(7): deck.touchup(R.uniform(0, W), R.choice([E1 - 25, E0 + 25, R.uniform(200, 800)]), R.normal(0, .2), R.uniform(50, 130), R.uniform(18, 45))
for x in R.choice(units, 6, replace=False):                                    # faint square where a unit stood a little off its mark last time
    a = R.normal(0, .09); cx, cy = x + R.normal(0, 14), row(2.5) + R.normal(0, 14); h = 88
    for q in range(4): b = a + q * math.pi / 2; deck.scuff(cx + h * math.cos(b), cy + h * math.sin(b), b + math.pi / 2, 150, 7, .55)
for k in range(46): deck.scuff(R.uniform(0, W), R.uniform(E0, E1), R.choice([0, math.pi / 2, R.uniform(0, math.pi)]) + R.normal(0, .25), R.uniform(35, 170), R.uniform(8, 34), R.uniform(.35, .9))
for k in range(20): deck.scuff(R.choice(joints) + R.normal(0, 45), R.uniform(E0, E1), math.pi / 2 + R.normal(0, .3), R.uniform(30, 90), R.uniform(8, 22), .8)
for k in range(150): deck.scratch(R.uniform(0, W), R.uniform(E0 + 10, E1 - 10), R.uniform(0, 2 * math.pi), min(420, R.lognormal(4.4, .6)), n=int(R.choice([1, 1, 1, 1, 2, 3])))
for k in range(26): deck.scratch(R.uniform(0, W), R.uniform(E0 + 10, E1 - 10), R.uniform(0, 2 * math.pi), R.uniform(12, 70), deep=True)
for k in range(34): deck.scratch(R.uniform(0, W), R.uniform(E1 + 6, H - 6), R.normal(0, .12), R.uniform(25, 160), n=int(R.choice([1, 1, 2])))
for k in range(48): deck.dent(R.uniform(0, W), R.choice([R.uniform(E0, E1), E1 - R.uniform(0, 30), R.uniform(E1 + 5, H - 5)]), R.uniform(3, 9), R.uniform(.0004, .0013))
ln = lambda y: [(x, y) for x in range(W)]
for i, (y, w, c) in enumerate(((E1, 2.2, .11), (H - 1, 2.6, .13), (E0, 1.8, .07), (0, 2.2, .07))): deck.rub(ln(y), w, c, 60 + i)
for j in joints:
    for y0, y1 in ((E0, E1), (E1, H)): deck.rub([(j + R.choice([-1, 1]), y) for y in range(y0, y1)], 1.9, .16, int(R.integers(1e6)))
    for y in (E1, H - 4, E0):
        if R.random() < .7: deck.chip(j + R.choice([-1, 1]) * R.uniform(4, 16), y + R.uniform(-3, 3), R.uniform(6, 15), R.uniform(3, 7), R.normal(0, .4))
for k in range(24): deck.chip(R.uniform(0, W), R.choice([E1, E1, H - 3, E0]) + R.uniform(-2, 2), R.uniform(4, 13), R.uniform(2, 5), R.normal(0, .3))
deck.save("deck")

# ------------------------------------------------------------------ fins
TWD, TH, LW, SH = 840, 900, 1300, 52; W, H = 8 * TWD, 4 * TH + 7 * SH; fins = Sheet(W, H, (.055, .054, .052), .62, 21); L, Q = np.array(J["left"]), np.array(J["right"])
def dense(p): d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.arange(0, d[-1], 1.); return np.stack([np.interp(t, d, p[:, k]) for k in (0, 1)], 1)
L, Q = [dense((p - [J["rf0"], 0]) * 1000 + [5, 0]) for p in (L, Q)]
for t in range(32):
    ox, oy = (t % 8) * TWD, (t // 8) * TH; g = lambda: (R.uniform(20, 430), R.uniform(40, 820)); sub = Sheet.__new__(Sheet); sub.w, sub.h = TWD, TH; sl = (slice(oy, oy + TH), slice(ox, ox + TWD)); sub.kd, sub.ro, sub.z = fins.kd[sl], fins.ro[sl], fins.z[sl]
    if R.random() < .3: sub.touchup(*g(), R.uniform(0, 3), R.uniform(40, 100), R.uniform(16, 40))
    for k in range(int(R.integers(2, 5))): sub.scuff(R.uniform(20, 440), 10 + abs(R.normal(0, 70)), R.normal(0, .25), R.uniform(35, 150), R.uniform(8, 26), R.uniform(.5, 1))       # boots, hand truck, floor
    for k in range(int(R.integers(1, 4))): sub.scuff(*g(), R.uniform(0, math.pi), R.uniform(40, 200), R.uniform(8, 36), R.uniform(.3, .8))                                              # stacked face to face in the truck
    for k in range(int(R.integers(5, 11))): sub.scratch(*g(), R.normal(R.choice([0, 1.57]), .5), min(380, R.lognormal(4.3, .6)), n=int(R.choice([1, 1, 1, 2, 3])))
    for k in range(int(R.integers(0, 3))): sub.scratch(*g(), R.uniform(0, 6.3), R.uniform(12, 60), deep=True)
    for k in range(int(R.integers(1, 4))): sub.dent(*g(), R.uniform(3, 9), R.uniform(.0004, .0013))
    sub.rub(L, 1.9, .09, int(R.integers(1e6))); sub.rub(Q, 2.2, .12, int(R.integers(1e6)))
    for p in (L[-1], Q[0]):
        if R.random() < .5: sub.chip(p[0] + R.uniform(-4, 4), p[1] + R.uniform(0, 9), R.uniform(5, 13), R.uniform(3, 7), R.normal(0, .5))
    sub.kd[:3, :3] = (.055, .054, .052)
for t in range(32):
    ox, oy = (t % 5) * LW, 4 * TH + (t // 5) * SH; n = len(L if t % 2 == 0 else Q)
    for y in (oy, oy + 50): fins.rub([(ox + x, y) for x in range(n)], 2.2, .13, int(R.integers(1e6)))
    for k in range(int(R.integers(1, 4))): fins.chip(ox + R.uniform(0, n), oy + R.choice([1, 49]), R.uniform(4, 13), R.uniform(3, 6), R.normal(0, .3))
    for k in range(int(R.integers(2, 6))): fins.scratch(ox + R.uniform(0, n - 60), oy + R.uniform(8, 42), R.normal(0, .25), R.uniform(12, 60))
    if R.random() < .7: fins.scuff(ox + R.uniform(40, n - 40), oy + 25, 0, R.uniform(30, 110), R.uniform(10, 24), .8)
fins.save("fins")
