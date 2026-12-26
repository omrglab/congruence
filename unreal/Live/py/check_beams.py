"""Compares beam directions of a measured run (OUT_beams.txt) with touchdesigner/code/aim_math.py. python check_beams.py OUT_beams.txt"""
import sys, numpy as np; sys.path.insert(0, "C:/Congruence/engineering/firmware/touchdesigner/code"); sys.dont_write_bytecode = True; import aim_math as m
a = np.loadtxt(sys.argv[1]).T; n = a.shape[1]; pos, yaw, inc, dist = m.layout(n, 2.5, 1.235, (0, 0, 7)); d = m.beam(yaw, inc, a[0], a[1]); ang = lambda x: np.degrees(np.arcsin(np.linalg.norm(np.cross(x.T, d.T), axis=1))) + 180 * ((x * d).sum(0) < 0); e = ang(a[2:5])
h = a[5:8] - pos; h /= np.linalg.norm(h, axis=0); print(n, "heads, largest difference in beam direction %.4f deg, drawn end point off its beam by %.4f deg" % (e.max(), ang(h).max()))
