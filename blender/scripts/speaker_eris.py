"""PreSonus Eris Studio 5: 203 x 292 x 223 mm (W x H x D), 5.2 kg, powered, slot port in front.
Every position is measured in mm from straight-on product photos: u from the left, v from the top, d inwards from the front face.
build(D, mat) returns one mesh, upright, front facing +X, origin at the cabinet's centre, in metres. REAR gives the sockets (u, v)."""
import bpy, bmesh, math
import numpy as np
W, H, DEP, RC = 203., 292., 223., 4.5
CU = 101.5; TW = (CU, 52., 14.5); WO = (CU, 168.2); SEAM = 248.5; SLOT = (35., 168., 258.5, 277.)      # tweeter, woofer, seam under the woofer, port slot
REAR = dict(xlr=(67., 109.), mains=(58., 227.))
P = lambda u, v, d: ((DEP / 2 - d) / 1000, (u - CU) / 1000, (H / 2 - v) / 1000)

def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def depth(u, v):
    """front baffle relief: elliptical waveguide with a soft lip, round dish at the woofer, seam groove, slot lip"""
    q = np.sqrt(np.abs((u - CU) / 71.) ** 2.15 + np.abs((v - 50.5) / 43.8) ** 2.15); g = 21 * np.where(q < 1, (1 - np.clip(q, 0, 1) ** 1.7) ** 1.55, 0)
    r = np.hypot(u - WO[0], v - WO[1]); w = 12.5 * smooth((71.5 - r) / 11.5) ** .9
    x0, x1, y0, y1 = SLOT; hx, hy = (x1 - x0) / 2, (y1 - y0) / 2; rr = 7.5; a, b = np.abs(u - (x0 + x1) / 2) - hx + rr, np.abs(v - (y0 + y1) / 2) - hy + rr
    s = np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - rr; lip = 3.2 * smooth((3.4 - s) / 3.4)
    return g + w + lip + .7 * (np.abs(v - SEAM) < .45), r, s

def build(D, mat):
    face = mat("Eris baffle (satin charcoal)", (.030, .030, .032), .42); side = mat("Eris cabinet (textured black vinyl)", (.022, .022, .022), .62); rub = mat("Eris surround (black rubber)", (.013, .013, .014), .38)
    c1, c2 = mat("Eris woven cone (blue)", (.075, .150, .235), .45), mat("Eris woven cone (dark thread)", (.028, .055, .090), .5); cap = mat("Eris dust cap (satin black)", (.034, .034, .040), .36)
    mesh_ = mat("Eris tweeter mesh (black)", (.012, .012, .012), .5); hole = mat("Eris port (dark)", (.006, .006, .006), .8); wht = mat("Eris print (light grey)", (.55, .55, .56), .55)
    led = mat("speaker power LED (blue white)", (.4, .42, .55), .4); knob = mat("Eris knobs (blue grey)", (.10, .15, .20), .5); red = mat("Eris AC select (red)", (.50, .02, .015), .45); steel = mat("Eris sockets (nickel)", (.55, .55, .55), .3, 1)
    if "radiance" in led: del led["radiance"]                                                                     # v052: taped over (ring_platform.py), so no light gets out; it was [100 / 760 * c for c in (.62, .72, 1.25)]
    M = [face, side, rub, c1, c2, cap, mesh_, hole, wht, led, knob, red, steel]; I = {m.name: i for i, m in enumerate(M)}; bm = bmesh.new()
    def F(vs, m, sm=True):
        try: f = bm.faces.new(vs); f.material_index = I[m.name]; f.smooth = sm; return f
        except ValueError: return None
    V = lambda u, v, d: bm.verts.new(P(u, v, d))
    # ---- front baffle ----
    ed = RC * (1 - np.cos(np.linspace(0, math.pi / 2, 7))); mk = lambda L, n: np.r_[ed, np.linspace(RC, L - RC, n)[1:-1], L - ed[::-1]]
    us = mk(W, 150); vs = np.unique(np.r_[mk(H, 214), SEAM - .9, SEAM - .46, SEAM - .44, SEAM + .44, SEAM + .46, SEAM + .9]); U, Z = np.meshgrid(us, vs)
    d0, r, s = depth(U, Z)
    dx, dy = np.maximum(0, np.maximum(RC - U, U - (W - RC))), np.maximum(0, np.maximum(RC - Z, Z - (H - RC))); q = np.hypot(dx, dy); k = np.where(q > RC, RC / np.maximum(q, 1e-9), 1)
    U2 = np.where(dx > 0, np.where(U < CU, RC - dx * k, W - RC + dx * k), U); Z2 = np.where(dy > 0, np.where(Z < H / 2, RC - dy * k, H - RC + dy * k), Z)
    D2 = np.where(q > 0, RC - np.sqrt(np.maximum(RC ** 2 - np.minimum(q, RC) ** 2, 0)), 0) + d0
    wr, sl = r < 60, s < 0
    cu, cv = WO; near = (~wr) & (r < 61.6); U2 = np.where(near, cu + (U - cu) * 60 / r, U2); Z2 = np.where(near, cv + (Z - cv) * 60 / r, Z2); D2 = np.where(near, 12.5, D2)          # clean circle at the woofer
    e = .02; gx = (depth(U + e, Z)[2] - s) / e; gy = (depth(U, Z + e)[2] - s) / e; ns = (~sl) & (s < 1.1); U2 = np.where(ns, U - gx * s, U2); Z2 = np.where(ns, Z - gy * s, Z2)       # clean outline at the slot
    G = {}
    for i in range(len(vs)):
        for j in range(len(us)):
            if not (wr[i, j] or sl[i, j]): G[i, j] = V(U2[i, j], Z2[i, j], D2[i, j])
    for i in range(len(vs) - 1):
        for j in range(len(us) - 1):
            c = [G.get(t) for t in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]; c = [x for x in c if x]
            if len(c) >= 3: F(c, face)
    # ---- cabinet: the baffle's outline carried back, with the joint line behind the baffle ----
    n, m_ = len(vs), len(us); loop = [(0, j) for j in range(m_)] + [(i, m_ - 1) for i in range(1, n)] + [(n - 1, j) for j in range(m_ - 2, -1, -1)] + [(i, 0) for i in range(n - 2, 0, -1)]
    pu, pv = np.array([U2[t] for t in loop]), np.array([Z2[t] for t in loop]); ou = np.where(pu < RC, pu - RC, np.where(pu > W - RC, pu - W + RC, 0)) / RC; ov = np.where(pv < RC, pv - RC, np.where(pv > H - RC, pv - H + RC, 0)) / RC
    prev = [G[t] for t in loop]; B = 13.
    for d, ins, m in ((5.2, 0, face), (B - .5, 0, side), (B - .5, .5, side), (B + .2, .5, side), (B + .2, 0, side), (DEP - 3, 0, side), (DEP - .9, .9, side), (DEP, 3, side)):
        cur = [V(a - ins * x, b - ins * y, d) for a, b, x, y in zip(pu, pv, ou, ov)]
        for a in range(len(loop)): b = (a + 1) % len(loop); F((prev[a], prev[b], cur[b], cur[a]), m)
        prev = cur
    F(prev, side, False)
    # ---- turned parts ----
    def turn(cx, cy, prof, m, N=96, close=False):
        R_ = [[V(cx + a * math.cos(t), cy + a * math.sin(t), d) for t in np.linspace(0, 2 * math.pi, N, endpoint=False)] for a, d in prof]
        for A, C in zip(R_, R_[1:]):
            for i in range(N): F((A[i], A[(i + 1) % N], C[(i + 1) % N], C[i]), m)
        if close: F(R_[-1], m)
    roll = [(53.3 + 5.2 * math.cos(t), 14.6 - 4.6 * math.sin(t)) for t in np.linspace(0, math.pi, 13)]                    # half-roll rubber surround
    turn(*WO, [(60, 12.5), (59.6, 14.6), (58.6, 14.9)] + roll + [(47.6, 15.2), (43.4, 16.6)], rub)
    cone = lambda r_: 16.6 + 7.5 * ((43.4 - r_) / 18.4) ** .85 if r_ < 43.4 else 16.6
    turn(*WO, [(25.4, 23.6), (25.0, 22.6), (24.0, 21.6), (20, 20.2), (14, 19.0), (7, 18.3), (1.5, 18.1)], cap, close=True)
    # woven cone: straight two-way weave cut to a ring, threads lifted a little over each other
    p = 1.45; n = int(44 / p) + 1; K = {}
    def kv(i, j, h):
        x, y = i * p, j * p; r_ = math.hypot(x, y); t = min(max(r_, 24.9), 43.6); f = t / max(r_, 1e-6); return V(WO[0] + x * f, WO[1] + y * f, cone(t) - h)
    for i in range(-n, n):
        for j in range(-n, n):
            r_ = math.hypot((i + .5) * p, (j + .5) * p)
            if 24.6 < r_ < 43.9: a = (i + j) % 2; h = .28 if a else .10; F([kv(i, j, h), kv(i + 1, j, h), kv(i + 1, j + 1, h), kv(i, j + 1, h)], c1 if a else c2, False)
    turn(*TW[:2], [(16.6, 20.6), (16.2, 19.2), (15.2, 19.0), (14.6, 19.8)], rub)
    turn(*TW[:2], [(14.6 * math.cos(t), 19.8 - 10.5 * math.sin(t)) for t in np.linspace(0, 1.5, 14)], mesh_, close=True)
    for ring in range(1, 9):                                                                                                 # perforation of the mesh dome, as small dark dots
        t = ring * .165; R_ = 14.7 * math.cos(t); z_ = 19.75 - 10.62 * math.sin(t)
        for k_ in range(max(4, int(2 * math.pi * R_ / 2.3))): a = k_ / max(4, int(2 * math.pi * R_ / 2.3)) * 2 * math.pi + ring * .5; F([V(TW[0] + R_ * math.cos(a) + .55 * math.cos(b), TW[1] + R_ * math.sin(a) + .55 * math.sin(b), z_ - .12) for b in np.arange(6) * math.pi / 3], hole, False)
    # ---- port, light bar, badge ----
    def rrect(x0, x1, y0, y1, r_, N=8): return [(cx + r_ * math.cos(t), cy + r_ * math.sin(t)) for cx, cy, a in ((x1 - r_, y1 - r_, 0), (x0 + r_, y1 - r_, 1), (x0 + r_, y0 + r_, 2), (x1 - r_, y0 + r_, 3)) for t in np.linspace(a, a + 1, N) * math.pi / 2]
    x0, x1, y0, y1 = SLOT; L = [[V(a, b, d) for a, b in rrect(x0 + i, x1 - i, y0 + i, y1 - i, 7.5 - i)] for d, i in ((3.2, 0), (4.0, .3), (9, 1.2), (70, 1.6))]
    for k_, (A, C) in enumerate(zip(L, L[1:])):
        for i in range(len(A)): F((A[i], A[(i + 1) % len(A)], C[(i + 1) % len(A)], C[i]), face if k_ < 2 else hole)
    F(L[-1], hole, False)
    def plate(pts, d0_, d1, m):
        A, C = [V(a, b, d0_) for a, b in pts], [V(a, b, d1) for a, b in pts]; F(A, m, False)
        for i in range(len(A)): F((A[i], A[(i + 1) % len(A)], C[(i + 1) % len(A)], C[i]), m, False)
    plate(rrect(CU - 13, CU + 13, SEAM - 1.1, SEAM + 1.1, .9, 4), -.25, .8, led)
    def line(pts, w, d, m):                                                                                                 # flat printed stroke
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            l = math.hypot(bx - ax, by - ay); nx, ny = -(by - ay) / l * w / 2, (bx - ax) / l * w / 2; ex, ey = (bx - ax) / l * w * .35, (by - ay) / l * w * .35
            F([V(ax + nx - ex, ay + ny - ey, d), V(bx + nx + ex, by + ny + ey, d), V(bx - nx + ex, by - ny + ey, d), V(ax - nx - ex, ay - ny - ey, d)], m, False)
    b = rrect(177.2, 191.8, 226.6, 239.4, 4.0, 6); line(b + [b[0]], .95, -.12, wht)
    line([(177.6, 233.4), (179.6, 233.0), (181.0, 229.6), (182.6, 237.6), (184.4, 228.6), (186.0, 237.6), (187.4, 229.4), (188.8, 235.6), (190.2, 231.4), (191.4, 231.6)], .85, -.12, wht)
    # ---- rear panel (positions seen from the front, so mirrored against the rear photo) ----
    rb = DEP + 1.2; X = lambda x: W - x
    plate([(X(a), b) for a, b in rrect(24.5, 180, 27, 266, 6)], rb, DEP - 1, hole)
    out = lambda x0, x1, y0, y1: line([(X(a), b) for a, b in rrect(x0, x1, y0, y1, 1.5, 3) + [rrect(x0, x1, y0, y1, 1.5, 3)[0]]], .5, rb + .12, wht)
    out(46, 77, 45, 90); out(78, 154, 45, 90); out(46, 154, 92, 130); out(35, 122, 161, 204)
    def knob_(x, y, r_, h, m, N=24): turn(X(x), y, [(r_, rb), (r_ * .94, rb + h * .9), (r_ * .8, rb + h)], m, N, True)
    for x in (61, 99.5, 137.5): knob_(x, 64, 6, 11, knob)
    for x in (61, 98, 137.5): plate([(X(a), b) for a, b in rrect(x - 5, x + 5, 86, 90, .5, 2)], rb + 1.5, rb, side)
    knob_(136.5, 109, 13, 2.5, rub, 40); knob_(136.5, 109, 9.5, 2.8, hole, 32); knob_(98, 112, 6.5, 4, steel); knob_(61, 112, 4.5, 6, steel)
    plate([(X(a), b) for a, b in rrect(133, 150, 175, 189, 1, 3)], rb + 3, rb, rub); plate([(X(a), b) for a, b in rrect(135.5, 148, 198, 205, .5, 2)], rb + .8, rb, red)
    plate([(X(a), b) for a, b in rrect(127, 163, 214, 250, 4, 4)], rb + 2, rb, rub); plate([(X(a), b) for a, b in rrect(133, 157, 219, 235, 2, 3)], rb + 2.2, rb, hole)
    for x in (31, 68, 103, 138, 173.5):
        for y in (33, 260): knob_(x, y, 2.6, 1.4, rub, 12)
    for y in (74, 110, 154, 180, 224): knob_(31, y, 2.6, 1.4, rub, 12); knob_(173.5, y, 2.6, 1.4, rub, 12)
    cu_ = D.curves.new("tmptext", "FONT"); cu_.body = "PreSonus   Eris Studio 5"; cu_.size = 9.5; cu_.align_x = "CENTER"; o_ = D.objects.new("tmptext", cu_); bpy.context.scene.collection.objects.link(o_); bpy.context.view_layer.update()
    t_ = o_.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); tv = [V(X(101.5 + q.co.x), 144 - q.co.y, rb + .12) for q in t_.vertices]
    for f in t_.polygons: F([tv[i] for i in f.vertices], wht, False)
    D.objects.remove(o_, do_unlink=True); D.curves.remove(cu_)
    me = D.meshes.new("Eris Studio 5"); bm.to_mesh(me); bm.free()
    for m in M: me.materials.append(m)
    return me
