# Script CHOP: head positions, one sample per head. Cooks only when a layout or colour parameter changes.
import numpy as np
NAMES = 'x y z yaw ax ay az dist ca0 ca1 ca2 cb0 cb1 cb2 mx my mz ix iy iz one'.split()


def onCook(scriptOp):
    p, n = parent.Show.par, parent.Show.par.Count.eval()
    pos, yaw, a, dist = mod('aim_math').layout(n, p.Ringradius.eval(), p.Mirrorheight.eval(), (p.Projectorx.eval(), p.Projectory.eval(), p.Projectorz.eval()))
    c1 = np.array([[p.Colorar.eval()], [p.Colorag.eval()], [p.Colorab.eval()]])
    c2 = np.array([[p.Colorbr.eval()], [p.Colorbg.eval()], [p.Colorbb.eval()]])
    w = np.sin(2 * np.pi * (np.arange(n) + .5) / n) ** 2    # two colour periods round the ring; LEDs run the opposite way
    out = np.vstack([pos, yaw, a, dist, c1 + (c2 - c1) * w, c2 + (c1 - c2) * w, pos[0], pos[2], -pos[1], a[0], a[2], -a[1], np.ones(n)])
    mod('aim_math').write(scriptOp, NAMES, out)
