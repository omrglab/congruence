"""Connections, doors and services for the warehouse (run inside Blender on the open .blend; safe to rerun).
References: photos of red-iron pre-engineered buildings (bolted end-plate knees and rafter splices, web stiffeners, flange braces,
rod X-bracing in one bay, anchor bolts), rolling steel service doors seen from inside, surface-mounted panelboards with EMT."""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector
D = bpy.data
COL = D.collections["BUILDING"]
G = {}                                                       # material -> [verts, faces]


def mat(name, kd, rough, metal=0.0):
    m = D.materials.get(name) or D.materials.new(name); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*kd, 1); p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal
    return name


RED, GAL = "red oxide primer (red iron)", "galvanised purlin"
BOLT = mat("structural bolt (dull galvanised)", (.36, .36, .35), .55, .8)
CURT = mat("rolling door slats (weathered grey)", (.150, .158, .165), .38)
HOOD = mat("rolling door hood (galvanised)", (.40, .41, .42), .42, .75)
BOLL = mat("bollard (faded safety yellow)", (.42, .27, .025), .5)
DKST = mat("door guides (black steel)", (.045, .045, .047), .5)
LEAF = mat("hollow metal door (dove grey)", (.27, .28, .28), .45)
FRAM = mat("door frame (dark bronze)", (.055, .047, .04), .45)
SS = mat("door hardware (satin stainless)", (.55, .54, .52), .32, 1)
PNL = mat("panelboard (ANSI 61 grey)", (.33, .34, .34), .45)
EMT = mat("EMT conduit (galvanised)", (.52, .53, .53), .38, .9)
EXT = mat("fire extinguisher red", (.42, .012, .012), .28)
CBL = mat("aircraft cable (galvanised)", (.40, .40, .40), .45, .9)
WOOD = mat("pallet wood (weathered)", (.24, .175, .115), .8)
WOO2 = mat("pallet wood (newer)", (.40, .28, .165), .75)
CASE = mat("road case laminate (black)", (.022, .022, .024), .4)
ALU = mat("aluminium edging", (.55, .55, .56), .35, 1)
PIPE = mat("sprinkler pipe (red enamel)", (.20, .017, .012), .42)
HEAT = mat("unit heater (beige enamel)", (.42, .39, .33), .45)
FIBR = mat("ladder fibreglass (orange, faded)", (.42, .12, .025), .5)
BLK = mat("black plastic / rubber", (.018, .018, .018), .5)
LBL = mat("paper label", (.62, .60, .54), .7)


def raw(m, V, F, M=None):
    g = G.setdefault(m, [[], []]); k = len(g[0])
    g[0] += [tuple(M @ Vector(v)) if M else tuple(v) for v in V]; g[1] += [tuple(k + i for i in f) for f in F]


def box(m, a, b, M=None):
    a, b = [min(p) for p in zip(a, b)], [max(p) for p in zip(a, b)]
    V = [(x, y, z) for z in (a[2], b[2]) for x, y in ((a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1]))]
    raw(m, V, ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)), M)


def rod(m, p, q, r, n=10, M=None):
    p, q = Vector(p), Vector(q); d = (q - p).normalized(); a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); b = d.cross(a)
    V = [e + (a * math.cos(t) + b * math.sin(t)) * r for e in (p, q) for t in (2 * math.pi * (i + .5) / n for i in range(n))]
    raw(m, V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))], M)


def pipe(m, pts, r, M=None, bend=.12):
    """conduit with swept bends"""
    P = [Vector(p) for p in pts]; o = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, w = (a - b).normalized(), (c - b).normalized(); s = min(bend, (a - b).length / 2, (c - b).length / 2)
        o += [(1 - t) ** 2 * (b + u * s) + 2 * t * (1 - t) * b + t * t * (b + w * s) for t in (0, .25, .5, .75, 1)]
    for a, b in zip(o, o[1:] + [P[-1]]):
        if (b - a).length > 1e-5: rod(m, a, b, r, 10, M)


def bolt(p, axis, M, grip=.036, af=.041):
    """head and washer on one side, nut and thread on the other"""
    p, a = Vector(p), Vector(axis); r = af / 2 / math.cos(math.pi / 6)
    for s, h in ((1, .016), (-1, .024)):
        e = p + a * s * grip / 2
        rod(BOLT, e, e + a * s * .004, .026, 12, M); rod(BOLT, e + a * s * .004, e + a * s * (.004 + h), r, 6, M)
    e = p - a * (grip / 2 + .028); rod(BOLT, e, e - a * .012, .0127, 8, M)


TOPZ = lambda x: 7.119 + (14.788 - x) * (8.349 - 7.119) / 14.767     # rafter top / bottom flange faces, x = distance from ridge
BOTZ = lambda x: 6.323 + (14.713 - x) * (7.901 - 6.323) / 14.733
PX = [.35, 1.02] + [14.7 - 1.52 * i for i in range(8, -1, -1)]      # purlin lines, distance from ridge


def brace(p, q, rng, at=1.55):
    """3/8 in aircraft cable: eye bolt + hillside washer at each web, thimble loops, three U-bolt clips, open-body turnbuckle near end p"""
    p, q = Vector(p), Vector(q); d = (q - p).normalized(); n = d.cross(Vector((1, 0, 0)) if abs(d.x) < .8 else Vector((0, 0, 1))).normalized(); sd = d.cross(n)
    def eye(c, r=.026, t=.008):
        for i in range(10): rod(BOLT, c + (d * math.cos(i * .628) + n * math.sin(i * .628)) * r, c + (d * math.cos(i * .628 + .628) + n * math.sin(i * .628 + .628)) * r, t, 6)
    def clips(c, u):
        for i in range(3): m = c + u * (.13 + .085 * i); rod(BOLT, m - n * .017, m + n * .026, .016, 6); rod(BOLT, m + n * .026 - sd * .017, m + n * .026 + sd * .017, .009, 6)
        rod(CBL, c + u * .03 + n * .016, c + u * .42 + n * .013, .0048, 6)
    for c, u in ((p, d), (q, -d)): rod(BOLT, c - u * .06, c + u * .02, .011, 8); eye(c + u * .045); rod(BOLT, c - u * .035, c - u * .015, .034, 10)
    a = p + d * at; L = .30; clips(p + d * .07, d); clips(q - d * .07, -d); clips(a - d * (L / 2 + .11), -d); clips(a + d * (L / 2 + .11), d)
    for u in (-1, 1): eye(a + d * u * (L / 2 + .085)); rod(BOLT, a + d * u * (L / 2 - .07), a + d * u * (L / 2 + .06), .010, 8); rod(BOLT, a + d * u * (L / 2 - .035), a + d * u * L / 2, .020, 8)
    for u in (-1, 1): rod(BOLT, a - d * (L / 2 - .02) + n * u * .019, a + d * (L / 2 - .02) + n * u * .019, .0075, 6)          # open body
    rod(CBL, a - d * (L / 2 - .05) + n * .03, a + d * (L / 2 - .05) - n * .03, .002, 6)                                       # lock wire
    sag = float(rng.uniform(.004, .022)); e0, e1 = a + d * (L / 2 + .11), q - d * .07; ln = (e1 - e0).length; N = 9
    pt = [e0 + (e1 - e0) * (i / N) - Vector((0, 0, 1)) * sag * 4 * (i / N) * (1 - i / N) for i in range(N + 1)]
    for i in range(N): rod(CBL, pt[i], pt[i + 1], .0052, 6)
    rod(CBL, p + d * .07, a - d * (L / 2 + .11), .0052, 6)


def frames():
    rng = np.random.default_rng(4)
    for y in range(-21, 22, 7):
        for s in (-1, 1):
            M = Matrix(((s, 0, 0, 0), (0, 1, 0, y), (0, 0, 1, 0), (0, 0, 0, 1)))       # x = distance from ridge line
            # knee: column web runs up to the eave, capped; rafter bolts to it through two end plates
            xk = 14.35; zb, zt = BOTZ(xk), TOPZ(xk)
            box(RED, (xk + .02, -.0045, 6.30), (15.14, .0045, 7.08), M); box(RED, (14.952, -.1, .02), (14.964, .1, 2.42), M); box(RED, (15.138, -.1, 6.74), (15.15, .1, 7.09), M)
            raw(RED, [(xk, -.1, zt - .012), (15.15, -.1, TOPZ(15.15) - .012), (15.15, .1, TOPZ(15.15) - .012), (xk, .1, zt - .012), (xk, -.1, zt), (15.15, -.1, TOPZ(15.15)), (15.15, .1, TOPZ(15.15)), (xk, .1, zt)],
                ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)), M)
            for a, b in ((xk - .019, xk - .001), (xk + .001, xk + .019)): box(RED, (a, -.112, zb - .10), (b, .112, zt + .055), M)
            for z in (zt + .022, zt - .065, zt - .15, (zt + zb) / 2, zb + .15, zb + .065, zb - .055):
                for w in (-.062, .062): bolt((xk, w, z), (-1, 0, 0), M)
            for w in (-1, 1):
                box(RED, (xk + .02, w * .004, zb - .005), (15.137, w * .095, zb + .007), M)            # knee stiffener
                box(RED, (xk - .24, w * .004, zb + .012), (xk - .23, w * .09, TOPZ(xk - .23) - .012), M)
                raw(RED, [(xk - .02, w * .004, zb - .09), (xk - .02, w * -.004, zb - .09), (xk - .13, w * -.004, BOTZ(xk - .13)), (xk - .13, w * .004, BOTZ(xk - .13)), (xk - .02, w * .004, zb), (xk - .02, w * -.004, zb)],
                    ((0, 1, 2, 3), (0, 3, 4), (1, 5, 2), (0, 4, 5, 1)), M)
            # field splice in the rafter; the ridge piece is shop welded, with a stiffener at the peak
            xs = 5.35; R = M @ Matrix.Translation((xs, 0, (TOPZ(xs) + BOTZ(xs)) / 2)) @ Matrix.Rotation(math.radians(5.4), 4, "Y"); h = (TOPZ(xs) - BOTZ(xs)) / 2
            for a, b in ((-.017, -.001), (.001, .017)): box(RED, (a, -.105, -h - .085), (b, .105, h + .05), R)
            for z in (h + .02, h - .065, h - .14, -h + .14, -h + .065, -h - .045):
                for w in (-.058, .058): bolt((0, w, z), (1, 0, 0), R, .032, .035)
            if s > 0:
                for w in (-1, 1): box(RED, (-.005, w * .004, 7.915), (.005, w * .078, 8.335), M)
            # flange braces: light angles from the bottom flange up to every third purlin
            for i, x in enumerate(PX):
                if x < 2 or x > 14: continue
                for w in (-1, 1):
                    box(GAL, (x + .012, w * .10 * 0 + w * .01, TOPZ(x)), (x + .015, w * .09, TOPZ(x) + .16), M)      # purlin clip
                    if i % 3 == 1 and abs(y) < 21:
                        a, b = Vector((x + .02, w * .02, BOTZ(x) + .05)), Vector((x + .02, w * (.05 + TOPZ(x) - BOTZ(x)), TOPZ(x) + .07)); d = b - a; L = d.length
                        Q = M @ Matrix.Translation(a) @ Matrix(((1, 0, 0), (0, d.y / L, -d.z / L), (0, d.z / L, d.y / L))).to_4x4()
                        box(RED, (0, 0, -.022), (.004, L, .022), Q); box(RED, (0, 0, .018), (.044, L, .022), Q)
                        for t in (.03, L - .03): rod(BOLT, (-.012, t, 0), (.016, t, 0), .011, 6, Q)
            # base: anchor rods through the plate, grout under it
            for x in (14.64, 14.86):
                for w in (-.075, .075):
                    t = float(rng.uniform(.035, .06)); rod(BOLT, (x, w, .02), (x, w, .026), .032, 12, M); rod(BOLT, (x, w, .026), (x, w, .05), .024, 6, M); rod(BOLT, (x, w, .05), (x, w, .05 + t), .0127, 8, M)
            # girt clips
            for z in (3.3, 5.5):
                for w in (-1, 1):
                    box(GAL, (14.80, w * .005, z - .055), (14.96, w * .009, z - .002), M); box(GAL, (14.80, w * .005, z - .006), (14.96, w * .11, z - .002), M)
                    for x in (14.84, 14.92): rod(BOLT, (x, w * .07, z - .016), (x, w * .07, z + .014), .011, 6, M)
    for s in (-1, 1):                                        # cable X-bracing in two bays, walls and roof
        for y0, y1 in ((7, 14), (-14, -7)):
            for k, (a, b) in enumerate(((y0, y1), (y1, y0))):
                w = lambda y, o: y + (o if y < (y0 + y1) / 2 else -o)
                brace((s * (14.735 - .03 * k), w(a, .03), .34), (s * (14.735 - .03 * k), w(b, .03), 6.02), rng)
                for x0, x1 in ((13.9, 9.4), (9.4, 4.9), (4.9, .5)): brace((s * x0, w(a, .03), TOPZ(x0) - .20 - .03 * k), (s * x1, w(b, .03), TOPZ(x1) - .20 - .03 * k), rng, .9)
    for x, sg in [(x, 1) for x in (-9.4, -3.4, 3.2, 9.48, 13.87)] + [(x, -1) for x in (-9.6, -3.2, 3.2, 9.6)]:       # end-wall posts
        yc = sg * 21.05; top = 7.32 + 1.21 * (1 - abs(x) / 15) - .12
        for a in (-.045, .045):
            for w in (-.05, .05): rod(BOLT, (x + (a and math.copysign(.09, a)), yc + w, .016), (x + math.copysign(.09, a), yc + w, .055), .016, 6)
        for z in (3.3, 5.5):
            for a in (-1, 1):
                if x in (9.48, 13.87) and z < 4.5 and (a > 0) == (x == 9.48): continue
                box(GAL, (x + a * .005, yc - .08, z - .07), (x + a * .009, yc + .08, z - .002))
                for w in (-.05, .05): rod(BOLT, (x + a * .003, yc + w, z - .035), (x + a * .02, yc + w, z - .035), .011, 6)


def rolling_door(x0=9.55, x1=13.80, yf=20.945, H=4.32):
    """12 x 16 ft class service door on the inside face of the jambs: curved 3 in slats, angle guides, hooded coil, chain hoist"""
    yc = yf - .055; pitch = .0762; n = int(H / pitch) + 4; prof = []
    for i in range(n):
        for t in (0, .06, .25, .5, .75, .94): prof.append((.085 + (i + t) * pitch, -.021 * math.sin(math.pi * min(max((t - .06) / .88, 0), 1))))
    xs = np.linspace(x0, x1, 60); rng = np.random.default_rng(3); dents = [(rng.uniform(x0 + .3, x1 - .3), rng.uniform(.3, 1.9), rng.uniform(.10, .32), rng.uniform(.012, .040)) for _ in range(9)]
    dent = lambda x, z: sum(a * math.exp(-((x - c) / w) ** 2 - ((z - h) / (w * .7)) ** 2) for c, h, w, a in dents)
    V = [(x, yc + d + dent(x, z), z + .006 * math.sin(x * 1.7 + 1) * (z / H)) for z, d in prof for x in xs]; m = len(xs)
    raw(CURT, V, [(m * i + j, m * i + j + 1, m * (i + 1) + j + 1, m * (i + 1) + j) for i in range(len(prof) - 1) for j in range(m - 1)])
    for x in (x0 - .30, x1 + .28):                           # bollards, knocked and scuffed
        t = Vector((rng.normal(0, .018), rng.normal(0, .018), 1)) * 1.07; b = Vector((x, yf - .62, 0)); rod(BOLL, b, b + t, .084, 24); rod(BOLL, b + t, b + t * 1.03, .062, 24); rod(DKST, b + t * .30, b + t * .43, .0845, 24)
    box(DKST, (x0, yc - .045, .03), (x1, yc - .039, .085)); box(DKST, (x0, yc - .045, .03), (x1, yc + .03, .036)); box(BLK, (x0, yc - .02, 0), (x1, yc + .01, .03))
    for s, x in ((-1, x0), (1, x1)):                         # guides, bolted to the jamb
        box(DKST, (x - s * .075, yc - .030, 0), (x + s * .012, yc - .024, H + .12)); box(DKST, (x + s * .012, yc - .030, 0), (x + s * .018, yf, H + .12)); box(DKST, (x + s * .012, yf - .006, 0), (x + s * .10, yf, H + .12))
        for z in np.arange(.3, H, .6): rod(BOLT, (x + s * .062, yf - .006, z), (x + s * .062, yf - .02, z), .014, 6)
        box(DKST, (x + s * .02, yf - .52, H - .02), (x + s * .026, yf, H + .52))                       # coil bracket plate
        box(SS, (x + s * .035, yc - .05, 1.05), (x - s * .12, yc - .04, 1.09))                          # slide lock
    zc, yo, r = H + .25, yf - .27, .255                      # hood
    ring = [(yo + r * math.cos(t), zc + r * math.sin(t)) for t in np.linspace(math.radians(5), math.radians(205), 22)] + [(yo - r * .92, H + .02)]
    V = [(x, a, z) for a, z in ring for x in (x0 - .02, x1 + .02)]; raw(HOOD, V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(ring) - 1)])
    for x in (x0 - .02, (x0 + x1) / 2, x1 + .01): raw(HOOD, [(x + e, a + (a - yo) * .012, z + (z - zc) * .012) for a, z in ring for e in (0, .035)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(ring) - 1)])
    rod(HOOD, (x0 - .02, yo, zc), (x1 + .02, yo, zc), .19, 24)
    xh = x1 + .11; rod(DKST, (xh - .02, yo, zc), (xh + .02, yo, zc), .17, 24); rod(DKST, (xh - .08, yo, zc), (xh + .05, yo, zc), .025, 10)
    for d in (-.168, .168): rod(BOLT, (xh, yo + d, zc), (xh, yo + d * .75, .95), .0055, 6)
    rod(BOLT, (xh, yo - .126, .95), (xh, yo + .126, .95), .0055, 6)
    box(LBL, (x0 + .35, yc - .024, 1.45), (x0 + .55, yc - .022, 1.60))


def man_door(xc=-13.2, yw=21.20):
    w, h = .457, 2.134; yl = yw - .035
    box(LEAF, (xc - w, yl - .045, .012), (xc + w, yl, h))
    for a, b in ((-w - .055, -w - .004), (w + .004, w + .055)): box(FRAM, (xc + a, yw - .125, 0), (xc + b, yw + .02, h + .055))
    box(FRAM, (xc - w - .055, yw - .125, h + .004), (xc + w + .055, yw + .02, h + .055)); box(SS, (xc - w, yw - .13, 0), (xc + w, yw, .012))
    f = yl - .045
    box(SS, (xc - w + .03, f - .003, .03), (xc + w - .03, f, .28))                                   # kick plate
    box(SS, (xc - w + .05, f - .065, .985), (xc + w - .09, f - .02, 1.045)); box(SS, (xc + w - .11, f - .075, .94), (xc + w - .04, f, 1.09)); box(SS, (xc - w + .04, f - .055, .97), (xc - w + .075, f, 1.06))
    box(DKST, (xc - w + .08, f - .06, h - .09), (xc - w + .36, f, h - .03)); rod(DKST, (xc - w + .30, f - .07, h - .02), (xc + .12, f - .19, h + .02), .009, 8); rod(DKST, (xc + .12, f - .19, h + .02), (xc - .10, f - .03, h + .03), .009, 8)
    for z in (.25, 1.07, 1.88): rod(SS, (xc - w - .002, f - .008, z), (xc - w - .002, f - .008, z + .114), .008, 8)


def services(yw=21.20):
    global raw; keep = raw; raw = lambda m, V, F, M=None: keep(m, V, F, Matrix.Translation((-2.75, 0, 0)) @ (M or Matrix.Identity(4)))
    # strut-mounted panelboards, disconnect, floor transformer, EMT up the wall and along the eave
    for z, a, b in ((.95, -9.12, -7.2), (1.75, -9.12, -7.2), (2.62, -8.52, -7.28), (3.05, -8.52, -7.28)): box(GAL, (a, yw - .045, z), (b, yw - .004, z + .041))
    def cab(x, z0, w, h, d, door=True):
        f = yw - .045 - d; box(PNL, (x - w / 2, f, z0), (x + w / 2, yw - .045, z0 + h))
        if door:
            box(PNL, (x - w / 2 - .012, f - .004, z0 - .012), (x + w / 2 + .012, f, z0 + h + .012)); box(PNL, (x - w * .33, f - .012, z0 + .12), (x + w * .33, f - .004, z0 + h - .12))
            box(BLK, (x + w * .24, f - .02, z0 + h * .5), (x + w * .29, f - .012, z0 + h * .5 + .06)); box(LBL, (x - .09, f - .0135, z0 + h - .24), (x + .05, f - .012, z0 + h - .19))
        return f
    cab(-7.55, .72, .51, 1.27, .146); cab(-8.25, .72, .51, 1.27, .146); f = cab(-8.85, 1.05, .30, .62, .17, False)
    box(BLK, (-8.68, f + .04, 1.42), (-8.655, f + .10, 1.60)); box(LBL, (-8.93, f - .002, 1.38), (-8.79, f, 1.48))
    box(PNL, (-9.25, yw - .62, .09), (-8.60, yw - .10, .80)); box(DKST, (-9.22, yw - .58, 0), (-8.63, yw - .14, .09))
    for z in np.arange(.18, .40, .035): box(BLK, (-9.15, yw - .622, z), (-8.70, yw - .619, z + .012))
    yp = yw - .075
    for i, x in enumerate((-7.70, -7.62, -7.54, -7.46, -7.38, -8.38, -8.28, -8.18)):
        zt = (3.92, 3.99, 4.06, 0, 0, 0, 4.13, 4.20)[i]
        if zt: pipe(EMT, [(x, yp, 1.98), (x, yp, zt), (-11.85, yp, zt)], .0117 if i % 2 else .0147)                 # to the side wall
        else: pipe(EMT, [(x, yp, 1.98), (x, yp - .0, TOP(x - 2.75))], .0117)
    pipe(EMT, [(-8.85, yp, 1.66), (-8.85, yp, 2.35), (-8.40, yp, 2.35), (-8.40, yp, 1.98)], .021); pipe(EMT, [(-8.92, yp - .1, .80), (-8.92, yp - .1, 1.06)], .021)
    pipe(EMT, [(-8.05, yp, .9), (-7.8, yp, .9)], .021)
    raw = keep
    # switch by the door, receptacles, extinguisher
    box(EMT, (-12.50, yw - .05, 1.15), (-12.39, yw - .004, 1.27)); pipe(EMT, [(-12.445, yw - .03, 1.27), (-12.445, yw - .03, 5.6)], .0092)
    rod(EXT, (-8.95, yw - .11, .86), (-8.95, yw - .11, 1.28), .075, 20); rod(EXT, (-8.95, yw - .11, 1.28), (-8.95, yw - .11, 1.33), .045, 16); rod(BLK, (-8.95, yw - .11, 1.33), (-8.95, yw - .11, 1.40), .018, 10)
    rod(BLK, (-8.95, yw - .16, 1.41), (-8.95, yw - .03, 1.41), .012, 8); pipe(BLK, [(-8.95, yw - .11, 1.37), (-8.85, yw - .11, 1.34), (-8.855, yw - .11, .95)], .010)
    for s in (-1, 1):                                        # side walls: one run above the liner cap, drops to outlets near the columns
        xw = s * 14.955; rod(EMT, (xw, -20.5, 2.56), (xw, 20.9, 2.56), .0117)
        for y in (-13.3, -6.3, .75, 7.8, 11.1, 14.75, 18.2):
            pipe(EMT, [(xw, y, 2.56), (xw - s * .012, y, 1.24)], .0092); box(EMT, (xw - s * .055, y - .052, 1.13), (xw + s * .012, y + .052, 1.24)); box(BLK, (xw - s * .058, y - .018, 1.15), (xw - s * .055, y + .018, 1.22))


def clutter():
    rng = np.random.default_rng(21)
    # sprinkler main + branches, hung from the purlins
    xm = -8.6; zm = BOTZ(8.6) - .17; rod(PIPE, (xm, -20.9, zm), (xm, 20.9, zm), .057, 14)
    for y in np.arange(-19, 20, 3.5): rod(BOLT, (xm, y, zm), (xm, y, TOPZ(8.6) + .02), .0055, 6); rod(BOLT, (xm, y - .018, zm), (xm, y + .018, zm), .064, 14)
    for y in (-17.5, -10.5, 10.5, 17.5):
        z = lambda x: TOPZ(abs(x)) - .16; rod(PIPE, (xm, y, zm), (xm, y, z(xm)), .024, 10); rod(BOLT, (xm, y, zm + .04), (xm, y, zm + .09), .036, 8)
        for a, b in ((-13.6, 0), (0, 13.6)): rod(PIPE, (a, y, z(a)), (b, y, z(b)), .021, 10)
        for x in np.arange(-12.8, 13.5, 3.2): rod(BOLT, (x, y, z(x)), (x, y, z(x) - .075), .011, 8); rod(BOLT, (x, y, z(x) - .080), (x, y, z(x) - .075), .022, 10); rod(BOLT, (x + .5, y, z(x + .5)), (x + .5, y, TOPZ(abs(x + .5)) + .02), .004, 6)
    # gas unit heater in the corner, flue through the roof
    M = Matrix.Translation((-12.0, 18.2, 5.15)) @ Matrix.Rotation(math.radians(-38), 4, "Z"); box(HEAT, (-.42, -.30, -.38), (.42, .30, .38), M); box(BLK, (-.36, -.304, -.30), (.36, -.30, .30), M)
    for z in np.arange(-.27, .30, .085): box(HEAT, (-.36, -.335, z), (.36, -.300, z + .012), M)
    for a in (-.38, .38):
        for b in (-.24, .24): rod(BOLT, M @ Vector((a, b, .38)), M @ Vector((a, b, 2.36)), .0055, 6)
    rod(EMT, M @ Vector((0, .15, .38)), M @ Vector((0, .15, 2.55)), .076, 16); rod(DKST, M @ Vector((0, .3, 0)), M @ Vector((0, .75, 0)), .20, 16)
    pipe(BLK, [M @ Vector((.42, .1, -.2)), M @ Vector((.7, .1, -.2)), M @ Vector((.7, .1, 1.7)), (-11.0, 21.0, 6.75)], .014)
    # shuttered exhaust fan high in the end wall
    x, z, y = 6.3, 6.05, 21.09; w = .52
    for a, b in (((x - w - .06, z - w - .06), (x + w + .06, z - w)), ((x - w - .06, z + w), (x + w + .06, z + w + .06)), ((x - w - .06, z - w), (x - w, z + w)), ((x + w, z - w), (x + w + .06, z + w))): box(GAL, (a[0], y - .10, a[1]), (b[0], y + .05, b[1]))
    box(BLK, (x - w, y + .03, z - w), (x + w, y + .04, z + w))
    for i in range(9): e = z - w + .02 + i * .115; raw(GAL, [(x - w, y - .02, e), (x + w, y - .02, e), (x + w, y + .025, e + .10), (x - w, y + .025, e + .10)], [(0, 1, 2, 3)])
    for r_ in (.12, .22, .32, .42, .50):
        for i in range(24): t = i * math.pi / 12; rod(BOLT, (x + r_ * math.cos(t), y - .09, z + r_ * math.sin(t)), (x + r_ * math.cos(t + .262), y - .09, z + r_ * math.sin(t + .262)), .003, 4)
    box(DKST, (x - w, y - .07, z - .03), (x + w, y - .05, z + .03)); rod(DKST, (x, y - .08, z), (x, y + .02, z), .09, 14); pipe(EMT, [(x + .2, y - .05, z - w - .06), (x + .2, y - .05, z - 1.0), (9.30, y - .05, z - 1.0), (9.30, y - .05, 1.45)], .0117); box(PNL, (9.24, y - .10, 1.25), (9.36, y - .02, 1.45))
    # pallets, road cases, ladder, bin: what gets pushed against the walls
    def pallet(x, y, z, th, m):
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(th, 4, "Z")
        for a in (-.48, 0, .46): box(m, (-.6, a, .016), (.6, a + .038, .105), M)
        for i in range(7): b = -.6 + i * .186 + float(rng.normal(0, .006)); box(m, (b, -.5, .105), (b + .085 + .03 * (i in (0, 6)), .5, .121), M)
        for b in (-.6, -.05, .51): box(m, (b, -.5, 0), (b + .09, .5, .016), M)
    for x, y, n, t0 in ((7.7, 20.2, 9, .04), (6.25, 20.15, 5, -.07), (-14.05, 11.2, 7, 1.62)):
        for i in range(n): pallet(x + float(rng.normal(0, .022)), y + float(rng.normal(0, .022)), i * .1215, t0 + float(rng.normal(0, .025)), WOOD if rng.random() < .65 else WOO2)
    def case(x, y, z, w, d, h, th):
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(th, 4, "Z"); box(CASE, (-w / 2, -d / 2, .11), (w / 2, d / 2, .11 + h), M); e = .018
        for a in (-w / 2, w / 2):
            for b in (-d / 2, d / 2): box(ALU, (a - e, b - e, .11), (a + e, b + e, .11 + h), M); rod(BLK, M @ Vector((a * .78, b * .7 - .02, .05)), M @ Vector((a * .78, b * .7 + .02, .05)), .05, 14)
        for zz in (.11, .11 + h * .72, .11 + h):
            for b in (-d / 2, d / 2): box(ALU, (-w / 2, b - e, zz - e), (w / 2, b + e, zz + e), M)
            for a in (-w / 2, w / 2): box(ALU, (a - e, -d / 2, zz - e), (a + e, d / 2, zz + e), M)
        for a in (-w * .25, w * .25): box(ALU, (a - .055, -d / 2 - .012, .11 + h * .66), (a + .055, -d / 2, .11 + h * .80), M)
    case(-6.9, 20.25, 0, 1.2, .6, .72, .06); case(-6.95, 20.22, .85, 1.2, .6, .5, .02); case(-5.45, 20.1, 0, .78, .6, 1.05, -.11); case(-4.5, 20.35, 0, .6, .6, .62, .17); case(13.9, 9.6, 0, 1.2, .6, .72, 1.5)
    for sgn in (-1, 1):                                      # folded step ladder leaning on the wall
        a, b = Vector((-7.95 + sgn * .27, 20.55, .0)), Vector((-7.95 + sgn * .17, 21.02, 2.85))
        for o in (0, .09): rod(FIBR, a - Vector((0, o, 0)), b - Vector((0, o, 0)), .024, 6)
    for i in range(9): t = (i + .7) / 10; w = .27 - .10 * t; rod(ALU, (-7.95 - w, 20.55 + .47 * t - .045, 2.85 * t), (-7.95 + w, 20.55 + .47 * t - .045, 2.85 * t), .02, 6)
    rod(BLK, (8.75, 20.5, .03), (8.75, 20.5, .80), .24, 24); rod(BLK, (8.75, 20.5, .80), (8.75, 20.5, .84), .26, 24)          # bin
    for i in range(4): c = Vector((-10.9 + .02 * i, 20.35, .012 + .022 * i)); [rod(BLK, c + Vector((math.cos(t), math.sin(t), 0)) * (.30 - .02 * i), c + Vector((math.cos(t + .4), math.sin(t + .4), 0)) * (.30 - .02 * i), .010, 6) for t in np.arange(0, 6.28, .3925)]


TOP = lambda x: 7.32 + 1.21 * (1 - abs(x) / 15) - .15
# girts that ran in front of the liner (z 1.1 m) and across the far-wall openings; the end wall has its own framed girts
import bmesh
me = D.objects["Z purlins + girts"].data; bm = bmesh.new(); bm.from_mesh(me)
kill = [v for v in bm.verts if v.co.z < 1.2 or (v.co.z < 7 and any(abs(e.calc_length()) > 20 and abs(e.verts[0].co.x - e.verts[1].co.x) > 20 for e in v.link_edges))]
seen = {v for v in kill for e in v.link_edges for v in e.verts}
while len(seen) > len(kill): kill = list(seen); seen = {w for v in kill for e in v.link_edges for w in e.verts} | seen
print("girt vertices removed", len(kill)); bmesh.ops.delete(bm, geom=kill, context="VERTS"); bm.to_mesh(me); bm.free(); me.update()
frames(); rolling_door(); man_door(); services(); clutter()
old = D.objects.get("doors (far end wall)")                  # flat stand-in doors
if old:
    ret = D.collections["RETIRED (superseded parts)"]
    for c in list(old.users_collection): c.objects.unlink(old)
    ret.objects.link(old); old.hide_render = True
for o in [o for o in D.objects if o.name.startswith("detail: ")]: D.objects.remove(o)
for m, (V, F) in G.items():
    me = D.meshes.new("detail: " + m); me.from_pydata([tuple(v) for v in V], [], F); me.materials.append(D.materials[m])
    bm = bmesh.new(); bm.from_mesh(me)
    if m != CURT: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if m == CURT:
        for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); me.update()
    COL.objects.link(D.objects.new("detail: " + m, me))
print("purlins at", PX, "| parts", {k: len(v[1]) for k, v in G.items()})
