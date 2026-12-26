"""Removable tilt stops: printed arms that screw to the attachment points in the yoke (yoke_module.STOP_XYZ), one per side.
Angles: 0 = mirror facing straight up. A stop marked N touches the bezel at N - MARGIN; N is the angle never to pass.
Side B = back (+Y), side F = front (-Y); an F arm is the mirror image of a B arm, so they can not be swapped.
Run: python tilt_stop.py  -> checks every angle, writes out/stl/tilt_stop_<N><side>.stl and out/tilt_stop.txt"""
import os, sys, math
from build123d import Box, Pos, Rot, Circle, Text, Plane, extrude, Cone, export_stl, Polygon, mirror, FontStyle
import params as P
import yoke_module as Y
import mirror_module as M
from lib import cyl_x, MIN_
MARGIN = 3.0
INWARD, OUTWARD = (30, 35, 40, 45, 50, 55, 60), (3,)          # the set: inward arms are B, marked IN; the outward arm is F, marked OUT
T = 2.5                                        # plate, lies in the 4 mm gap between arm and mirror frame
XW = -P.ARM_INNER_X
R0, R1 = 14.5, 30.5                            # plate sector (clear of the hub disc r 13 and the bezel ears r > 33)
F_R, F_H, F_X = (23.5, 31.5), 8.0, -51.6       # finger: radial range, height, inner end (glass edge is at 50, bezel lip 48.5)


def _yz(shape2d, x0, t):
    return extrude(Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * shape2d, t)


def arm(N, side="B"):
    th = N - MARGIN
    a0, a1 = 12.0, 88.5
    wedge = Polygon((0, 0), *[(60 * math.cos(math.radians(a)), 60 * math.sin(math.radians(a))) for a in (a0, (a0 + a1) / 2, a1)], align=None)
    s = _yz((Circle(R1) - Circle(R0)) & wedge, XW, T)
    s += Rot(th, 0, 0) * Pos((XW + F_X) / 2, sum(F_R) / 2, M.BZ_T + F_H / 2) * Box(F_X - XW, F_R[1] - F_R[0], F_H)
    for (_, y, z) in Y.STOP_XYZ[:2]:
        s -= cyl_x(1.7, 10, XW - 1, y, z)
        s -= Pos(XW + T + 0.01, y, z) * Rot(0, -90, 0) * Cone(3.51, 1.7, 3.51 - 1.7, align=MIN_)
    ph = 68 if th <= 27 else 22
    word, wp, ws, wr = ("OUT", 42, 4.5, 26.0) if side == "F" else ("IN", 19.5 if th <= 27 else 80 if th <= 47 else 44, 3.5, 25.5)
    for t, a, fs, r, turn in ((str(N), ph, 7.0, 25.5, 0), (word, wp, ws, wr, wp - 90)):
        tx = Text(t, font_size=fs, font_style=FontStyle.BOLD)
        if side == "F":
            tx = mirror(tx, about=Plane.YZ)    # the whole arm is mirrored below: keep it readable
        a = math.radians(a); s -= _yz(Pos(r * math.cos(a), r * math.sin(a)) * Rot(0, 0, turn) * tx, XW + T - 0.6, 2)
    return s if side == "B" else mirror(s, about=Plane.XZ)


def screws(side="B", L=8.0):
    from build123d import RegularPolygon
    s = None
    for (_, y, z) in Y.STOP_XYZ[:2]:
        y = y if side == "B" else -y
        x = XW + T
        h = Pos(x, y, z) * Rot(0, -90, 0) * Cone(3.36, 1.5, 1.86, align=MIN_)
        h -= Pos(x + 0.01, y, z) * Rot(0, -90, 0) * extrude(RegularPolygon(2.0 / 3 ** 0.5, 6), 1.2)
        q = h + cyl_x(1.2, L - 1.8, x - L, y, z)
        s = q if s is None else s + q
    return s


def job(a):
    N, side = a
    V = lambda p, q: (p & q).volume if (p & q) else 0.0
    sg = 1 if side == "B" else -1; s, sc, body = arm(N, side), screws(side), Y.body(); up = Rot(-90, 0, 0)
    import fasteners as F
    ins = next(sh for n, sh, _ in F.yoke_joints() if n.startswith("tilt stop inserts"))
    G = [("carrier", up * M.carrier()), ("bezel", up * M.bezel()), ("bezel screws", up * M.clamp_hw()), ("glass", up * M.glass())]
    at = lambda th: {n: round(V(s, Rot(sg * th, 0, 0) * g), 2) for n, g in G}
    th = N - MARGIN; bad = []
    for t in [th - .4] + [t for t in range(-45, int(th), 3)]:
        h = {k: v for k, v in at(t).items() if v > .02}
        if h: bad.append((t, h))
    hit = at(th + .4); L = [f"{N}{side}: touches at {th:.0f} deg"]
    L.append(f"early contact {bad or 'none'}; 0.4 deg past contact hits {[k for k, v in hit.items() if v > .02]}")
    ok = not bad and hit["bezel"] > .02 and hit["glass"] < .01 and len(s.solids()) == 1 and s.is_valid
    w = (V(s, body), V(sc, body), V(sc, ins), V(s, sc)); L.append("overlap arm-yoke %.2f, screw-yoke %.2f, screw-insert %.2f, screw-arm %.2f mm3" % w); ok &= max(w) < .05
    other = arm(3, "F") if side == "B" else arm(60, "B")
    v = V(s, other); L.append(f"overlap with the other side's arm {v:.2f}"); ok &= v < .05
    # 2 mm key (short arm 16 in, long arm 50 swings) with the mirror level: free swing per screw
    for (_, y, z) in Y.STOP_XYZ[:2]:
        y *= sg; obs = [s, body] + [g for _, g in G]; x = XW + T - 1.0; run = best = 0
        fr = []
        for a_ in range(0, 360, 15):
            k = cyl_x(1.2, 16, x, y, z) + Pos(x + 16, y, z) * Rot(a_, 0, 0) * Pos(0, 25, 0) * Box(2.3, 50, 2.3)
            fr.append(all(V(k, o) < .05 for o in obs))
        for q in fr * 2: run = run + 1 if q else 0; best = max(best, run)
        sw = min(360, max(0, best - 1) * 15); L.append(f"key swing {sw}"); ok &= sw >= 60
    st = Rot(0, -90, 0) * s; st = Pos(0, 0, -st.bounding_box().min.Z) * st
    os.makedirs("out/stl", exist_ok=True); export_stl(st, f"out/stl/tilt_stop_{N:02d}{side}.stl", tolerance=.02, angular_tolerance=.1)
    return ok, ("OK   " if ok else "BAD  ") + "; ".join(L) + f"; {s.volume * 1.07 / 1000:.1f} g"


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    with ProcessPoolExecutor(8) as p: R = list(p.map(job, [(n, "B") for n in INWARD] + [(n, "F") for n in OUTWARD]))
    t = "\n".join(r[1] for r in R); print(t); open("out/tilt_stop.txt", "w").write(t + "\n"); sys.exit(not all(r[0] for r in R))
