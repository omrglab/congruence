"""Develop a linear render the way a full-frame mirrorless would record it (same treatment for any engine).
Lens: veiling flare + bloom around lights, slight vignetting and lateral colour. Sensor: 42 MP-class full frame read as RAW:
photon + read noise at the chosen ISO, hard channel clipping. Then white balance and a normal picture profile. No light is added.
python develop.py IN.npy OUT.png EV [ISO]"""
import sys, numpy as np
from PIL import Image
def _blur(a, s):
    """gaussian blur by FFT, edge padded"""
    p = max(1, int(min(3 * s, min(a.shape[:2]) - 1))); b = np.pad(a, ((p, p), (p, p), (0, 0)), "edge"); h, w = b.shape[:2]
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    k = np.exp(-2 * (np.pi * s) ** 2 * (fx ** 2 + fy ** 2))[..., None]
    return np.fft.irfft2(np.fft.rfft2(b, axes=(0, 1)) * k, s=(h, w), axes=(0, 1))[p:-p, p:-p].astype(np.float32)
LIFT = np.array([.0058, .0056, .0064], np.float32)          # print black, a touch cool
def blur(a, s):
    """_blur wraps round the frame (it is an FFT), so a light at the top edge glowed at the bottom: pad with the edge first, dark lights excluded"""
    q = min(int(4 * s) + 4, 2 * max(a.shape[:2])); H, W = a.shape[:2]; pad = ((q, q), (q, q)) + ((0, 0),) * (a.ndim - 2)
    b = np.pad(a, pad); w = np.pad(np.ones((H, W), np.float32), q); w = _blur(w[..., None] if a.ndim == 3 else w, s); return (_blur(b, s) / np.maximum(w, .5))[q:q + H, q:q + W]
def streak(a, s, deg, thin):
    """gaussian s px long and thin px wide, at an angle"""
    p = max(1, int(min(3 * s, min(a.shape[:2]) - 1))); b = np.pad(a, ((p, p), (p, p), (0, 0)), "edge"); h, w = b.shape[:2]; t = np.radians(deg)
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]; k = np.exp(-2 * np.pi ** 2 * ((s * (fx * np.cos(t) + fy * np.sin(t))) ** 2 + (thin * (fy * np.cos(t) - fx * np.sin(t))) ** 2))[..., None]
    return np.fft.irfft2(np.fft.rfft2(b, axes=(0, 1)) * k, s=(h, w), axes=(0, 1))[p:-p, p:-p].astype(np.float32)
def sample(q, xs, ys):
    H, W = q.shape[:2]; xs, ys = np.clip(xs, 0, W - 1.001), np.clip(ys, 0, H - 1.001); x0, y0 = xs.astype(int), ys.astype(int); fx, fy = xs - x0, ys - y0
    if q.ndim == 3: fx, fy = fx[..., None], fy[..., None]
    return (q[y0, x0] * (1 - fx) + q[y0, x0 + 1] * fx) * (1 - fy) + (q[y0 + 1, x0] * (1 - fx) + q[y0 + 1, x0 + 1] * fx) * fy
# lens character, all well under what a good 20 mm f/2.8 shows wide open. 0 switches one off
LENS = dict(barrel=.006,      # straight lines bow by this share at the corners (what is left after in-camera correction)
            corner=5.0,       # corner softness, px at 6000 wide, growing with the cube of the distance from the centre
            coma=.0016,       # bright dots near the corners smear outwards by this share of their distance from the centre
            ghost=float(__import__("os").environ.get("GHOST", 0.6)),        # reflections between lens elements: faint, blurred, flipped through the centre
            smudge=0)         # wiped-front-element streak: off, in a laser picture it reads as an extra beam
def optics(a, u):
    H, W = a.shape[:2]; y, x = np.mgrid[0:H, 0:W].astype(np.float32); cx, cy = (W - 1) / 2, (H - 1) / 2; x -= cx; y -= cy; r2 = (x * x + y * y) / (cx * cx + cy * cy); L = LENS
    if L["corner"]: w = np.clip(r2, 0, 1)[..., None] ** 1.5; a = a * (1 - w) + blur(a, L["corner"] * u) * w
    g = (1 + L["barrel"] * r2) / (1 + L["barrel"]); o = 0                    # corners stay put, the middle is magnified by 0.6 %
    for t, wt in ((0, .46), (.25, .24), (.5, .15), (.75, .10), (1, .05)): k = g * (1 - t * L["coma"] * r2); o = o + wt * sample(a, x * k + cx, y * k + cy)
    if L["ghost"]:
        hot = np.minimum(np.maximum(a - 1, 0), 40)                         # only light far brighter than white makes a visible ghost
        for m, s, st, tint in ((-.62, 38, .0050, (.5, 1, .75)), (-1.35, 90, .0070, (.8, .7, 1)), (.38, 24, .0030, (.6, .9, 1))):
            q = int(3 * s * u) + 2; b = blur(np.pad(hot, ((q, q), (q, q), (0, 0))), s * u)          # padded with black, so a ghost of a light at the frame edge fades out softly
            o = o + L["ghost"] * st * sample(b, x / m + cx + q, y / m + cy + q) * np.array(tint, np.float32)
    if L["smudge"]: o = o * (1 - L["smudge"]) + L["smudge"] * streak(o, 260 * u, 68, 6 * u)
    return o.astype(np.float32)
# Photographic looks. None = the approved v053 development, unchanged.
#   n: contrast of the curve, lift: print black as a share of v053's, chan: share of the curve applied per colour channel (the rest keeps hue and saturation), nr: noise after noise reduction, clarity: local contrast,
#   for both: lens scatter falls off smoothly where v053's four sizes drew balls round the beam dots (scatter())
LOOKS = {"gentle": dict(n=1.22, lift=.45, chan=.40, nr=.6, clarity=.10), "published": dict(n=1.42, lift=.12, chan=.30, nr=.45, clarity=.16),
         # "published" with more of the grain left in and less glow close round the beam dots
         "cover": dict(n=1.42, lift=.12, chan=.30, nr=.80, clarity=.16, tol=.17, near=.5),
         # for single-colour laser pictures (slide 3, all red): overexposed beams stay in their colour instead of turning white, as a camera without highlight recovery shows them
         "one colour": dict(n=1.42, lift=.12, chan=.30, nr=.80, clarity=.16, tol=.17, near=.5, neutral=0, white=.12, hold=True)}
def fblur(a, s):
    """blur, worked out on a smaller picture when s is large (a wide blur has no fine detail to lose)"""
    f = 2 ** int(max(0, np.floor(np.log2(max(s, 1e-3) / 4)))); H, W = a.shape[:2]
    if f == 1: return blur(a, s)
    h, w = -(-H // f), -(-W // f); b = np.pad(a, ((0, h * f - H), (0, w * f - W), (0, 0)), "edge").reshape(h, f, w, f, -1).mean((1, 3)); b = blur(b.astype(np.float32), s / f)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); return sample(b, (x + .5) / f - .5, (y + .5) / f - .5)
def scatter(a, u, near=1):
    """stray light falls off with the square of the distance (equal energy per doubling of size), 4.5 % in all"""
    return .955 * a + sum(.0045 * (near if k < 4 else 1) * fblur(a, 1.6 * 2.0 ** k * u) for k in range(10))
def clean(a, tol=.28):
    """noise reduction as RAW converters do it: average each pixel with neighbours of nearly the same brightness, so edges and beams stay sharp. Removes what is left of the render's own speckle"""
    q = np.log2(a.mean(2) + .02); num, den = a.copy(), np.ones(a.shape[:2], np.float32); ref = blur(q[..., None], 1.0)[..., 0]; flat = np.exp(-((q - ref) / .8) ** 2)
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            if (dy or dx) and dy * dy + dx * dx <= 10: w = flat * np.exp(-((np.roll(ref, (dy, dx), (0, 1)) - ref) / tol) ** 2) * np.roll(flat, (dy, dx), (0, 1)); num += np.roll(a, (dy, dx), (0, 1)) * w[..., None]; den += w
    return num / den[..., None]
def level(a, f, pitch, keep=.0):
    """what a shift lens gives: the same picture from the same spot with the sensor upright, so walls and columns stand straight. f = focal length / sensor width"""
    H, W = a.shape[:2]; t = np.radians(pitch); F = f * W; y, x = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = (x - W / 2) / F, (H / 2 - y) / F
    # scale and shift so the corrected picture stays inside the original one
    best = None
    for z in np.linspace(1, 1.6, 121):
        for c in np.linspace(-.1, .35, 91):
            cx, cy = np.array([-1, 1, -1, 1]) * W / 2 / F / z, np.array([1, 1, -1, -1]) * H / 2 / F / z + c; d = np.cos(t) + cy * np.sin(t); u, v = cx / d, (cy * np.cos(t) - np.sin(t)) / d
            if (np.abs(u) <= W / 2 / F).all() and (np.abs(v) <= H / 2 / F).all(): best = (z, c); break
        if best: break
    z, c = best; X, Y = X / z, Y / z + c; d = np.cos(t) + Y * np.sin(t); return sample(a, X / d * F + W / 2, H / 2 - (Y * np.cos(t) - np.sin(t)) / d * F), z
def develop(a, ev, iso=3200, seed=1, lens_fx=True, look=None):
    P = LOOKS[look] if look else None
    a = np.maximum(np.nan_to_num(a), 0).astype(np.float32) * 2 ** ev; H, W = a.shape[:2]; u = W / 6000
    if P: a = clean(a, P.get("tol", .28))
    if lens_fx: a = optics(a, u)
    lens = scatter(a, u, P.get("near", 1)) if P else .925 * a + .035 * blur(a, 5 * u) + .022 * blur(a, 28 * u) + .011 * blur(a, 150 * u) + .007 * blur(a, 900 * u)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); r2 = ((x - W / 2) ** 2 + (y - H / 2) ** 2) / ((W / 2) ** 2 + (H / 2) ** 2)
    lens *= (1 / (1 + .33 * r2) ** 2)[..., None]
    out = np.empty_like(lens)
    for c, k in enumerate((1 + .00022, 1, 1 - .00018)):                    # lateral colour: under a pixel at the edges
        xs = np.clip((x - W / 2) * k + W / 2, 0, W - 1.001); ys = np.clip((y - H / 2) * k + H / 2, 0, H - 1.001)
        x0, y0 = xs.astype(int), ys.astype(int); fx, fy = xs - x0, ys - y0; q = lens[..., c]
        out[..., c] = (q[y0, x0] * (1 - fx) + q[y0, x0 + 1] * fx) * (1 - fy) + (q[y0 + 1, x0] * (1 - fx) + q[y0 + 1, x0 + 1] * fx) * fy
    # sensor sees lasers through real colour filters: a pure line leaks a little into the other channels
    X = np.array([[.90, .085, .015], [.05, .88, .07], [.01, .09, .90]], np.float32); raw = out @ X.T
    full = 50000 * 100 / iso * (6000 / W) ** 2; rng = np.random.default_rng(seed); e = raw * .18 / .18 * full / 4  # clip 2 stops over white
    if P and P.get("hold"): e = e / np.maximum(e.max(2, keepdims=True) / full, 1)          # clip brightness, not single channels: else the core of a red beam turns yellow
    e = np.minimum(e, full); e = rng.normal(e, np.sqrt(e + (2.2 * 6000 / W) ** 2) * (P["nr"] if P else 1)); raw = np.clip(e / (full / 4), 0, 4).astype(np.float32)
    lin = np.maximum(raw @ np.linalg.inv(X).T.astype(np.float32) * np.array([.97, 1, 1.05], np.float32), 0)
    # clipped pixels go neutral, as RAW converters do
    m = np.clip((raw.max(2) - 2.6) / 1.4, 0, 1)[..., None]; q = P.get("neutral", .8) if P else .8; lin = lin * (1 - m * q) + raw.max(2, keepdims=True) * m * q
    Y = lin @ np.array([.2126, .7152, .0722], np.float32)
    # flat, film-like curve: low slope, long shoulder, open shadows, lifted black
    if P and P["clarity"]:                                               # local contrast on brightness only, so colours do not move
        q = np.log2(Y + .004); b = fblur(q[..., None], 45 * u)[..., 0]; g = 2 ** (P["clarity"] * np.clip(q - b, -1.5, 1.5)); lin = lin * g[..., None]; Y = Y * g
    n = P["n"] if P else 1.05; k = .18 ** n * (.82 / .18); f = lambda v: np.maximum(v, 0) ** n / (np.maximum(v, 0) ** n + k)
    ch = P["chan"] if P else .55; t = ch * f(lin) + (1 - ch) * lin * (f(Y) / np.maximum(Y, 1e-6))[..., None]
    over = np.maximum(t.max(2, keepdims=True) - .92, 0); t = t + over * (P.get("white", .5) if P else .5); t = t / np.maximum(t.max(2, keepdims=True) / .97, 1)
    lift = LIFT * (P["lift"] if P else 1); t = lift + (1 - lift) * t
    t = np.clip(t, 0, 1); return np.where(t < .0031308, 12.92 * t, 1.055 * t ** (1 / 2.4) - .055)
if __name__ == "__main__":
    a = np.load(sys.argv[1]); o = develop(a, float(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 3200)
    Image.fromarray((o * 255 + .5).astype(np.uint8)).save(sys.argv[2], quality=95)
