"""Removable pan stops: one lug under the yoke, two blocks on the lid. Attachment points: params.PS_*, lid(), yoke body.
Pan 0 = as drawn. A stop marked N touches at N - 3; N is the angle never to pass. Block faces include PAD mm of TPU.
Run: python pan_stop.py -> checks, out/stl/pan_stop_*.stl, out/pan_stop.txt. Sizes are chosen per setup (STOPS.md). Marked P = counter-clockwise from the lug seen from above, N = clockwise."""
import math, os, sys
from build123d import Box, Pos, Rot, Circle, Text, Polygon, extrude, export_stl, FontStyle, Align
import params as P
import base_module as B, yoke_module as Y, pan_module as PM, fasteners as F
from lib import cyl_z
MARGIN, PAD = 3.0, 3.0
ANGLES = (30, 45, 60, 65)
RI, RO, H = 45.0, 60.0, 11.0                     # block radii, height
LX0, LX1, LW, LH = -63.5, -45.5, 12.0, 12.5      # lug: x range, width, reach below the yoke floor
Z0, ZL = P.BASE_TOP_Z, P.CROSSBAR_BOT_Z
CB = 3.75                                        # counterbore radius, DIN 7984 M4


def lug():
    s = Pos((LX0 + LX1) / 2, 0, ZL - LH / 2) * Box(LX1 - LX0, LW, LH)
    for x in P.PS_LUG_X:
        s -= cyl_z(2.25, 30, ZL + 1, x, 0) + cyl_z(CB, 10, ZL - 6.0, x, 0)
    return s


def block(N, side):
    """side +1: stops positive pan (the lug, at 180 deg, moves to 180 + angle)."""
    th = N - MARGIN
    a = [180 + side * d for d in (th, (th + 146) / 2, 146)]
    w = Polygon((0, 0), *[(150 * math.cos(math.radians(q)), 150 * math.sin(math.radians(q))) for q in a], align=None)
    s = Pos(0, 0, Z0) * extrude((Circle(RO) - Circle(RI)) & w, H)
    s -= Rot(0, 0, side * th) * Pos(-50, 0, Z0 + H / 2) * Box(60, LW + 2 * PAD, H + 2)
    n = 0
    for (x, y), q in zip(B.ps_lid_xy(), P.PS_ANG):
        d = side * (q - 180)
        if d > 0 and d - math.degrees(math.asin((CB + 1.5) / P.PS_R)) > th + math.degrees(math.asin((LW / 2 + PAD) / P.PS_R)):
            s -= cyl_z(2.25, 40, Z0 + H + 1, x, y) + cyl_z(CB, 10, Z0 + 16.0, x, y); n += 1
    m = 180 + side * 118
    t = Rot(0, 0, m) * Pos((RI + RO) / 2, 0, Z0 + H - 0.6) * Rot(0, 0, 90) * extrude(Text(str(N) + ("P" if side > 0 else "N"), font_size=6.5, font_style=FontStyle.BOLD), 2)
    return s - t, n


if __name__ == "__main__":
    V = lambda a, b: (a & b).volume if (a & b) else 0.0
    lid, body, L = B.lid(), Y.body(), lug(); out = []; ok = True; os.makedirs("out/stl", exist_ok=True)
    cup = PM.flange_cup(); v = V(L, lid) + V(L, body) + V(L, cup); ok &= v < .05; g = -(P.BASE_TOP_Z) + (ZL - LH)
    out.append(f"lug: clash with lid, yoke, cup {v:.2f} mm3; gap to the lid {g:.1f}; {L.volume*1.07/1000:.1f} g"); export_stl(L, "out/stl/pan_stop_lug.stl", tolerance=.02)
    sweep = [Rot(0, 0, a) * body for a in range(-60, 61, 20)]
    for N in ANGLES:
        for sd in (1, -1):
            b, n = block(N, sd); th = N - MARGIN; bad = [a for a in range(-int(th) + 2, int(th) - 1, 3) if V(Rot(0, 0, a) * L, b) > .02]
            gap = (Rot(0, 0, sd * th) * L).distance_to(b); past = V(Rot(0, 0, sd * (th + PAD / P.PS_R * 57.3 + .6)) * L, b)
            c = V(b, lid) + V(b, cup) + max(V(b, q) for q in sweep); good = not bad and n >= 3 and c < .05 and abs(gap - PAD) < .15 and past > .5 and len(b.solids()) == 1; ok &= good
            out.append(f"{'OK ' if good else 'BAD'} {N} {'+' if sd > 0 else '-'}: {n} screws, early contact {bad or 'none'}, at {th:.0f} deg the gap is {gap:.2f} (pad {PAD:.0f}), clash {c:.2f}, {b.volume*1.07/1000:.0f} g")
            export_stl(b, f"out/stl/pan_stop_{N}{'P' if sd > 0 else 'N'}.stl", tolerance=.02)
    print("\n".join(out)); open("out/pan_stop.txt", "w").write("\n".join(out) + "\n"); sys.exit(not ok)
