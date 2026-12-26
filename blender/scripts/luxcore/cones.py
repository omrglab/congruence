"""The two circles the side projectors draw on the platform, zoned by hand: close, not perfect. Slightly elliptical, off centre and
a little warped, so the gap to the rim drifts. The deck runs from r = 2.05 to 2.95 m. Shared by render_lux.py and speckle.py."""
import numpy as np
#          centre x, y      semi-axes      turned (rad)  3-fold warp, phase
ZONES = (( .034, -.022,  2.125, 2.098,   .30,   .0035, 1.1),      # inner circle, left projector
         (-.038,  .030,  2.893, 2.852,  -.22,   .0030, 2.4))      # outer circle, right projector
Z = .95
# each cone fades from full to off across its sweep: inner fullest at screen left (-x), outer fullest at screen right (+x)
FULL = (np.pi, 0.0)
def level(i, ph): return .5 + .5 * np.cos(np.asarray(ph, float) - FULL[i])
def ring(i, ph):
    cx, cy, a, b, t, w, d = ZONES[i]; ph = np.asarray(ph, float); u = ph - t; s = 1 + w * np.cos(3 * ph + d); x, y = a * np.cos(u) * s, b * np.sin(u) * s
    return np.stack([cx + x * np.cos(t) - y * np.sin(t), cy + x * np.sin(t) + y * np.cos(t), np.full_like(x, Z)], -1)
if __name__ == "__main__":
    p = np.linspace(0, 2 * np.pi, 721)
    for i, n in enumerate(("inner", "outer")): r = np.hypot(*ring(i, p)[:, :2].T); print(n, "r %.3f - %.3f" % (r.min(), r.max()), "right %.3f back %.3f left %.3f front %.3f" % tuple(r[[0, 180, 360, 540]]))
