"""Site plan and side view for the deck, flat line drawings WITHOUT text + label file.
python site_drawings.py [--mirrors 16] [--ring 2.5] [--barrier 6.0] [--mount 7.9] [--cross 4.5] [--drop 0.682] [--name 16-mirrors] [--plan-only 1] [--apart 1] [--aisle 1] [--back 1.5 --exit 1 --section 1]   -> renders/site_plan_NAME.png/.svg, site_side_NAME.png/.svg, site_labels_NAME.json   (never over existing files)
Layout: site_layout_v060.json (read from v4_array_060.blend: ropes, podiums, queue; metres, origin = ring centre on the floor, public side = -Y). Another barrier radius moves ropes, podiums and queue with it. The operator table is placed here: at the back, directly at the rope line in its own gap (legal/REQUIREMENTS.md section 4),
2.0 m deep with the operator (assumption; in the 3D scene it stands at the warehouse's back wall). With --back: rope ring closed at the back, table that far behind it, cable ramp from the platform to the table. --exit 1: opening in the right aisle rope beside the podiums. --section 1: side view cut across the ring (left to right on the plan), a visitor
standing at the rope, 2 dimension lines from the head to the nearest beams. Beams: straight lines source - mirror - crossing point - mounting height."""
import argparse, json, math, os, numpy as np
from PIL import Image, ImageDraw
A = argparse.ArgumentParser(); [A.add_argument("--" + n.replace("_", "-"), type=t, default=d) for n, t, d in (("mirrors", int, 16), ("ring", float, 2.5), ("barrier", float, 6.0), ("mount", float, 7.9), ("cross", float, 4.5), ("drop", float, .682), ("name", str, "16-mirrors"), ("plan_only", int, 0), ("apart", int, 0), ("aisle", int, 0), ("back", float, 0), ("exit", int, 0), ("section", int, 0))]; A = A.parse_args(); A.apart = A.apart or A.aisle
WH, GR, MD, DK, RE = "#FFFFFF", "#A8A8A8", "#6A6A6A", "#3C3C3C", "#FF3B30"; J = json.load(open("site_layout_v060.json")); R0 = J["post"]["base"]; MZ, DECK = 1.235, .45      # mirror height (drop = laser exit below the mounting height), deck reaches this far either side of the mirrors
sh = A.barrier - 6.0; P = [np.array(p) * (A.barrier / 6.0) for p in J["posts"]]; F = np.array([0, -sh])
if A.apart: F = F + np.array([0, -.32])                                           # --apart 1: scene v084: rope ring closed at the front, podiums (.90 and .70 m) with their own posts 0.28 m outside it
for i in (() if A.apart else (7, 8)): P[i] = np.array(J["posts"][i]) + F
if not A.back: P[15], P[0] = np.array([1.5, 5.99 * A.barrier / 6]), np.array([-1.5, 5.99 * A.barrier / 6])      # gap for the 2.44 m table plus the two post feet
Q = [np.array(q) + F for q in J["queue"]]
if A.aisle:                                                                     # --aisle 1: scene v088: one straight aisle 2.5 m wide from the ring's two front posts outwards, podiums at its inner end
    yf = -A.barrier - .14; P[7], P[8] = np.array([-1.25, yf]), np.array([1.25, yf]); Q = [np.array([x, yf + (-3.11) * i / 2]) for x in (-1.25, 1.25) for i in range(3)]
    if A.exit: Q[3] = Q[4] = np.array([1.25, -A.barrier - 2.1])      # opening beside the podiums; 1.07 m clear between podium corner and post foot (0.9 m = wheelchair path)
POD = [(np.array(a[:2]) + F, np.array(b[:2]) + F) for a, b in J["podiums"]]
MIR = [(A.ring * math.cos(t), A.ring * math.sin(t)) for t in (math.radians(-90 + 360 / A.mirrors * i) for i in range(A.mirrors))]; ZS = A.mount - A.drop
class Pic:
    def __init__(s, W, H, k, ox, oy): s.W, s.H, s.k, s.ox, s.oy = W, H, k, ox, oy; s.im = Image.new("RGB", (W * 2, H * 2)); s.d = ImageDraw.Draw(s.im); s.v = []       # ox, oy: pixel of the origin
    def p(s, a): return s.ox + a[0] * s.k, s.oy - a[1] * s.k
    def px(s, a): return [round(v) for v in s.p(a)]
    def line(s, pts, c=GR, w=5, dash=0):
        q = [s.p(a) for a in pts]
        for a, b in zip(q, q[1:]) if dash else ():
            L = math.dist(a, b); n = max(1, round(L / dash / 2))
            for i in range(n): s.d.line([tuple(2 * (a[j] + (b[j] - a[j]) * (i + t) / n) for j in (0, 1)) for t in (0, .5)], fill=c, width=w * 2)
        if not dash: s.d.line([(2 * a, 2 * b) for a, b in q], fill=c, width=w * 2, joint="curve")
        s.v.append(f'<polyline points="{" ".join("%.1f,%.1f" % a for a in q)}" fill="none" stroke="{c}" stroke-width="{w}"' + (f' stroke-dasharray="{dash},{dash}"' if dash else ' stroke-linejoin="round"') + "/>")
    def poly(s, pts, f): q = [s.p(a) for a in pts]; s.d.polygon([(2 * a, 2 * b) for a, b in q], fill=f); s.v.append(f'<polygon points="{" ".join("%.1f,%.1f" % a for a in q)}" fill="{f}"/>')
    def rect(s, a, b, f): s.poly([(a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1])], f)
    def disc(s, c, r, f): s.poly([(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 120, endpoint=False)], f)
    def dim(s, a, b, ext=()):
        u = np.subtract(b, a) / math.dist(a, b); n = np.array([-u[1], u[0]]) * 16 / s.k; s.line([a, b], WH, 4)
        for q in (a, b): s.line([np.add(q, n), np.subtract(q, n)], WH, 4)
        for q in ext: s.line(q, DK, 3)
    def save(s, n):
        for e in (".png", ".svg"): assert not os.path.exists(n + e), n + e + " exists: give another --name"
        s.im.resize((s.W, s.H), Image.LANCZOS).save(n + ".png"); open(n + ".svg", "w", encoding="utf-8").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.W} {s.H}"><rect width="{s.W}" height="{s.H}" fill="#000"/>' + "".join(s.v) + "</svg>")
val = lambda m, up=False: dict(m=round(m, 2), ft=(math.ceil if up else round)(round(m / .3048, 2)), exact_ft=round(m / .3048, 1), text="%d ft (%.1f m)" % ((math.ceil if up else round)(round(m / .3048, 2)), m))
dn = lambda m: math.floor(m * 10 + 1e-6) / 10                                     # safety distances: rounded down, never up
xa, xb = min(p[0] for p in P) - R0, max(p[0] for p in P) + R0; ya, yb = min(q[1] for q in Q) - R0, max(p[1] for p in P) + R0; yt = max(P[0][1], P[15][1]) + A.back if A.back else A.barrier; ye = yt + 2.0
# ---- plan ----
k = min(2000 / (ye - ya + 2.35), 1560 / (xb - xa + 3.6)); d = Pic(1560, 2000, k, 780 - (xa + xb) / 2 * k, 2000 + (ya - 1.75) * k)
d.dim((-A.barrier, 0), (A.barrier, 0)); d.disc((0, 0), A.ring + DECK, GR); d.disc((0, 0), A.ring + DECK - 5 / k, "#262626"); d.disc((0, 0), A.ring - DECK + 5 / k, GR); d.disc((0, 0), A.ring - DECK, "#000000"); d.line([(-A.ring + DECK, 0), (A.ring - DECK, 0)], WH, 4)
for x, y in MIR: t = math.atan2(y, x); c, s_ = math.cos(t), math.sin(t); d.poly([(x + c * i - s_ * j, y + s_ * i + c * j) for i, j in ((-.13, -.13), (.13, -.13), (.13, .13), (-.13, .13))], WH)      # drawn half as large again as the real 174 mm, to read at 3 in

if A.back:                                                                      # cable ramp: platform -> under the rope -> table (x as in the 3D scene), drawn with its segment joints
    d.rect((-.39 - .2, A.ring + DECK), (-.39 + .2, yt), MD); [d.line([(-.59, y), (-.19, y)], "#000000", 2) for y in np.arange(A.ring + DECK + .9, yt - .2, .9)]; d.line([P[15], P[0]], GR, 6)
d.line(P[8:], GR, 6); d.line(P[:8], GR, 6)
if A.apart:
    d.line(P[7:9], GR, 6)
if A.apart and not A.aisle:
    e_ = POD[1][1][0] + .22; yp = (POD[0][0][1] + POD[0][1][1]) / 2 - .1; d.line([(-e_, yp), Q[0]], GR, 6); d.line([(e_, yp), (e_ + 1.34, Q[0][1])], GR, 6)
for r in (Q[:3], Q[3:]): d.line(r, GR, 6)
for a, b in POD: d.rect(a, b, WH)
qy = (Q[0][1] + Q[3][1]) / 2; h = np.array([.25, POD[0][0][1] - .45]); st = np.array([Q[0][0] + .15, qy])
AC = GR if A.exit else MD
if A.aisle: d.line([(0, Q[2][1] - .15), (0, h[1] - .9)], AC, 6); d.poly([(0, h[1] - .55), (-.23, h[1] - .95), (.23, h[1] - .95)], AC)
if A.exit: ex = -A.barrier - 1.5; d.line([(.35, ex), (2.2, ex)], AC, 6); d.poly([(2.55, ex), (2.15, ex - .23), (2.15, ex + .23)], AC)
if not A.aisle: d.line([st, (-.45, qy), (-.45, h[1] - .25)], MD, 6); d.poly([(-.45, h[1] + .1), (-.68, h[1] - .3), (-.22, h[1] - .3)], MD)      # way from the queue to the podiums
d.rect((-1.22, yt), (1.22, yt + .81), MD); d.disc((0, yt + 1.35), .24, WH)                                       # table, operator facing the piece
cx, cy = -1.95, yt + .62; d.disc((cx, cy), .42, WH); d.disc((cx, cy), .42 - 6 / k, "#000000"); d.poly([(cx + a, cy + b) for a, b in ((.07, .29), (-.17, -.04), (-.02, -.04), (-.07, -.29), (.17, .04), (.02, .04))], WH)      # mains
yw = ya - .55; xl, xr = xa - .75, xb + .75; d.dim((xa, yw), (xb, yw)); d.dim((xl, ya), (xl, ye))
n1 = f"renders/site_plan_{A.name}"; LP = dict(size=[1560, 2000], labels=dict(
    overall_width=dict(at=d.px(((xa + xb) / 2, yw - .6)), anchor="centre, under the bottom line", **val(xb - xa, True)),
    overall_depth_with_operator_table=dict(at=d.px((xl + .3, yt + 1.0)), anchor="left start, beside the left line; keep left of the mains symbol; total site depth", **val(ye - ya, True)), barrier_diameter=dict(at=d.px(((A.ring + DECK + A.barrier) / 2, .78)), anchor="centre, 2 lines, above the line between ring and ropes; clear width inside the ropes, <confirm>", **val(2 * A.barrier)),
    mirrors=dict(at=d.px((0, .78 if A.ring > 2 else A.ring + DECK + .7)), anchor="centre, 2 lines, " + ("inside the ring above the line" if A.ring > 2 else "above the ring"), text=f"{A.mirrors} mirrors (example)"), podiums=dict(at=d.px((0, (-A.ring - DECK - A.barrier) / 2)), anchor="centre, just above the podiums", text="2 podiums"), queue=(dict(at=d.px((-1.6, qy)), anchor="right end, left of the aisle", text="Way in") if A.exit else dict(at=d.px((1.6, qy)), anchor="left start, right of the aisle", text="Aisle") if A.aisle else dict(at=d.px((sum(q[0] for q in Q) / 6, qy)), anchor="centre, between the queue ropes", text="Queue")),
    operator=dict(at=d.px((1.5, yt + .42)), anchor="left start, right of the table", text="Operator"), mains_symbol=dict(at=d.px((cx, cy)), text="")))
if A.exit: LP["labels"]["exit"] = dict(at=d.px((2.75, ex)), anchor="left start, right of the arrow", text="Exit")
if A.back: LP["labels"]["cable_ramp"] = dict(at=d.px((.05, (A.ring + DECK + A.barrier) / 2)), anchor="left start, right of the ramp", text="Cable ramp"); LP["labels"]["walkway"] = dict(at=d.px((1.0, yt - A.back / 2)), anchor="left start, optional, between rope and table", **val(A.back))
d.save(n1)
# ---- side view, public on the left ----
k = min(1390 / (A.mount + 2.1), 2400 / (2 * A.barrier + 6.2)); d = Pic(2400, 1390, k, 1200 + .8 * k, 1390 - 1.65 * k); H, B = A.cross, A.barrier
g = d.p((0, 0)); L0, L1 = -(g[0] - 40) / k, (2400 - 40 - g[0]) / k; d.line([(L0, 0), (L1, 0)], WH, 6); d.line([(L0, A.mount), (L1, A.mount)], GR, 6)
for x, y in MIR: d.line([(0, ZS), (y, MZ)], "#8E211B", 3)
for x, y in MIR: d.line([(y, MZ), (y - y * (A.mount - MZ) / (H - MZ), A.mount)], RE, 5)
d.rect((-.16, ZS + .02), (.16, ZS + .467), WH); d.line([(0, ZS + .467), (0, A.mount)], GR, 12)
top = .95; e = A.ring + DECK; d.rect((-e, .90), (e, top), GR)
for s_ in (-1, 1):
    for r in (A.ring, A.ring * .55): d.poly([(s_ * (r + .3 * r / A.ring), .9), (s_ * (r + .1 * r / A.ring), .9), (s_ * (r - .45 * r / A.ring), 0), (s_ * (r - .2 * r / A.ring), 0)], DK)
for y in sorted({round(m[1], 3) for m in MIR}): d.rect((y - .10, top), (y + .10, 1.10), MD); d.rect((y - .06, 1.10), (y + .06, 1.30), WH)
if not A.section: d.line([(max(p[1] for p in P), 0), (max(p[1] for p in P), 1.0)], GR, 8)
y0 = POD[0][0][1]; y1 = POD[0][1][1]
if not A.section: d.rect((y0, 0), (y1, .90), WH)
if A.section: [d.line([(q * (B + .03), 0), (q * (B + .03), 1.0)], GR, 8) for q in (-1, 1)]; y0 = -B - .35 + .42      # person 0.35 m behind the nearest point of the rope
elif A.apart: d.rect((y0 - 5 / k, 0), (y1 + 5 / k, .70 + 5 / k), "#000000"); d.rect((y0, 0), (y1, .70), WH); d.line([(L0, 0), (L1, 0)], WH, 6); f_ = min(p[1] for p in P); d.line([(f_, 0), (f_, 1.0)], GR, 8)      # lower podium stands in front of the taller one; the ring's front rope post
x = y0 - .42; d.poly([(x - .22, .78), (x - .22, 1.36), (x - .13, 1.46), (x + .13, 1.46), (x + .22, 1.36), (x + .22, .78), (x + .12, .78), (x + .11, 0), (x - .11, 0), (x - .12, .78)], GR); d.disc((x, 1.62), .13, GR)      # standing adult, 1.75 m

if A.section:                                                                   # head to beam: straight up to the reflected beam from the opposite mirror, straight across to the nearest beam at head height (the incoming one)
    tn = (H - MZ) / A.ring; zb = MZ + (A.ring - x) * tn; zh = 1.62; xb_ = -A.ring * (ZS - zh) / (ZS - MZ); assert zb < A.mount, "no beam over the head below the ceiling"
    d.dim((x, 1.75), (x, zb)); d.dim((x + .13, zh), (xb_, zh)); HD = dict(head_to_beam_above=dict(at=d.px((x - .25, 5.2)), anchor="right end, left of the vertical line, 1 or 2 lines", **val(dn(zb - 1.75))), head_to_beam_horizontal=dict(at=d.px(((x + xb_) / 2, 2.05)), anchor="centre, above the horizontal line, under the dashed line", **val(dn(xb_ - x - .13))))
d.line([(L0, 3.0), (-A.ring - DECK - .3, 3.0)], WH, 4, 18); xm = L1 - .35; d.dim((xm, 0), (xm, A.mount)); xh = A.ring + DECK + .4; d.dim((xh, 0), (xh, MZ), [[(A.ring + .15, MZ), (xh, MZ)]]); d.dim((-B, -.42), (-A.ring, -.42), [[(-A.ring, .85), (-A.ring, -.42)]])
near = min(math.hypot(*(np.array(a) + (np.array(b) - a) * t)) for i, (a, b) in enumerate(zip(P, P[1:] + P[:1])) if i not in (() if A.back else (15,) if A.apart else (7, 15)) for t in np.linspace(0, 1, 200)); n2 = f"renders/site_side_{A.name}"
LS = dict(size=[2400, 1390], labels=dict(overhead_mounting_height=dict(at=d.px((xm - .3, A.mount * .66)), anchor="right end, left of the tall line", **val(A.mount, True)), lowest_beam_height_over_public=dict(at=d.px((L0 + .1, 3.55)), anchor="left start, on the dashed line, room for 2 lines upwards", text="Beams at least 10 ft (3.0 m) above the public", m=3.0),
    mirror_height=dict(at=d.px((xh - .1, 1.95)), anchor="left start, above the small line", **val(MZ)), standing_adult=dict(at=d.px((L0 + .1, 2.32)), anchor="left start, between the head and the dashed line", text="5 ft 9 in (1.75 m)", m=1.75),
    mirrors_to_barrier=dict(at=d.px((-(A.ring + B) / 2, -1.05)), anchor="centre, under the line, <confirm>", **val(B - A.ring)), source=dict(at=d.px((.45, ZS + .2)), text="(no label asked for)")))
if A.section: LS["labels"].update(HD); LS["labels"]["lowest_beam_height_over_public"].update(at=d.px((x + .25, 3.55)), anchor="left start, right of the vertical line, on the dashed line, room for 2 lines upwards, up to 480 px wide")
if A.plan_only: LS = dict(size=[], labels={})
else: d.save(n2)
json.dump(dict(inputs=vars(A), note="Pixels from the top left. Overall sizes are rounded up to whole feet, all others to the nearest foot. The barrier radius is provisional.", nearest_rope_m=round(near, 3), plan=LP, side=LS), open(f"renders/site_labels_{A.name}.json", "w"), indent=1)
for n, l in (("plan", LP), ("side", LS)):
    for a, b in l["labels"].items(): print(n, a, b["at"], b.get("text"), b.get("exact_ft", ""))
print("nearest rope %.3f m" % near)
