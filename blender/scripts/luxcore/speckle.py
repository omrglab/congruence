"""Laser speckle where beams land on a surface, with the contrast a camera would really record.
Speckle grain on the sensor = wavelength x f-number, far smaller than a pixel, so each pixel averages several grains:
contrast = 1/sqrt(1 + (pixel/grain)^2), over sqrt 2 for depolarising paint, then averaged again when the 33 MP frame is resized to the
output. That gives about 8 % (blue) to 11 % (red) at 3280 px. Upper bound: one clean emitter per colour; multi-diode lasers show less.
Each colour speckles on its own, so a purple line shimmers between pink and blue. Haze does not speckle (the particles move)."""
import json, math, numpy as np, cones
WAVE, FNUM, SENSOR, PIX = (638e-9, 520e-9, 450e-9), 1.4, .036, 7008
def project(P, cam, W, H):
    o = np.array(cam["o"], float); f = np.array(cam["t"], float) - o; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, f)
    d = np.asarray(P) - o; z = d @ f; k = cam["f"] / 36 * W; return np.stack([W / 2 + k * (d @ r) / z, H / 2 - k * ((d @ u) / z - cam.get("shift", 0))], 1), k / z
def contrast(W):
    p = SENSOR / PIX; return [1 / math.sqrt(1 + (p / (w * FNUM)) ** 2) / math.sqrt(2) / max(1, PIX / W) for w in WAVE]
def landings(J):
    a = np.linspace(0, 2 * np.pi, 24000, endpoint=False); L = [cones.ring(i, a) for i in range(len(J["cones"]))] or [np.zeros((0, 3))]
    E = [(np.array(b["M"]) @ [0, 0, 1, 1])[:3] for b in J["beams"] if b["w1"] > b["w0"]]; return np.concatenate(L), np.array(E)
def apply(img, J, cam, seed=5, gain=1.0):
    H, W = img.shape[:2]; m = np.zeros((H, W), np.float32); ring, spots = landings(J)
    for P, half in ((ring, .012), (spots, .030)):
        q, s = project(P, cam, W, H)
        for (x, y), k in zip(q, s):
            R = max(1.5, half * k); x0, y0 = int(x), int(y); n = int(R + 1)
            if n < x0 < W - n - 1 and n < y0 < H - n - 1: m[y0 - n:y0 + n + 1, x0 - n:x0 + n + 1] = 1
    rng = np.random.default_rng(seed); out = img.copy()
    for c, C in enumerate(contrast(W)):
        C *= gain; out[..., c] *= 1 + m * (rng.gamma(1 / C ** 2, C ** 2, (H, W)).astype(np.float32) - 1)
    return out, m
