"""Rebuild the drape, walls and slab of the warehouse scene (run inside Blender on the open .blend).
References: photos of pre-engineered steel buildings (ribbed liner to 8 ft, white vinyl-faced insulation
billowing between girts, mottled trowelled slab) and hand-hung stage skirts. Safe to rerun."""
import bpy, math, random
import numpy as np
from mathutils import Vector, noise

D = bpy.data
TOP = 0.95                       # platform deck height, m


# ---------- helpers ----------
def grid_mesh(name, P, mat, closed=False, flip=False):
    """P: (nu, nv, 3) array of points -> smooth quad mesh"""
    nu, nv = P.shape[:2]
    idx = np.arange(nu * nv).reshape(nu, nv)
    a = np.vstack([idx, idx[:1]]) if closed else idx
    q = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4)
    if flip:
        q = q[:, ::-1]
    me = D.meshes.new(name)
    me.vertices.add(nu * nv); me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.astype(np.int32).ravel())
    me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32))
    me.update(calc_edges=True); me.validate()
    me.polygons.foreach_set("use_smooth", np.ones(len(q), dtype=bool))
    me.materials.append(mat)
    return me


def put(name, me, col):
    o = D.objects.get(name)
    if o and o.type == "MESH":
        o.data = me; o.modifiers.clear()
    else:
        o = D.objects.new(name, me); col.objects.link(o)
    return o


def boxes(name, bs, mat, col):
    V, F = [], []
    for (x0, y0, z0, x1, y1, z1) in bs:
        k = len(V)
        V += [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        F += [tuple(k + i for i in f) for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    me = D.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(mat); me.update()
    return put(name, me, col)


def smooth_noise(rng, n, step, period=None):
    """1-D smooth random curve, about -1..1; step = samples per knot"""
    k = max(4, int(round(n / step)))
    v = rng.uniform(-1, 1, k + 3)
    if period:
        v[k:k + 3] = v[:3]
    x = np.arange(n) * k / n
    i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f)
    return v[i] * (1 - f) + v[i + 1] * f


class G:
    """tiny node-graph builder"""
    def __init__(s, name):
        s.m = D.materials.get(name) or D.materials.new(name)
        s.m.use_nodes = True
        s.t = s.m.node_tree; s.t.nodes.clear()
        s.out = s.n("ShaderNodeOutputMaterial"); s.p = s.n("ShaderNodeBsdfPrincipled")
        s.t.links.new(s.p.outputs[0], s.out.inputs["Surface"])
        s.xyz = s.n("ShaderNodeTexCoord").outputs["Object"]

    def n(s, t, **kw):
        x = s.t.nodes.new(t)
        for k, v in kw.items():
            setattr(x, k, v)
        return x

    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, sock)
        else:
            sock.default_value = v

    def math(s, op, a, b=0.0, clamp=False):
        x = s.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        s.put(x.inputs[0], a); s.put(x.inputs[1], b)
        return x.outputs[0]

    def scale(s, v):
        x = s.n("ShaderNodeVectorMath", operation="MULTIPLY")
        s.put(x.inputs[0], s.xyz); x.inputs[1].default_value = v
        return x.outputs[0]

    def noise(s, sc, det=4, rough=0.55, dist=0.0, vec=None):
        x = s.n("ShaderNodeTexNoise")
        s.put(x.inputs["Vector"], vec or s.xyz)
        x.inputs["Scale"].default_value = sc; x.inputs["Detail"].default_value = det
        x.inputs["Roughness"].default_value = rough; x.inputs["Distortion"].default_value = dist
        return x.outputs[0]

    def rng(s, v, a, b, c=0.0, d=1.0):
        x = s.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        s.put(x.inputs[0], v)
        for i, k in enumerate((a, b, c, d)):
            x.inputs[i + 1].default_value = k
        return x.outputs[0]

    def grey(s, v, tint):
        x = s.n("ShaderNodeVectorMath", operation="SCALE")
        x.inputs[0].default_value = tint; s.put(x.inputs["Scale"], v)
        return x.outputs[0]

    def wear(s, c):
        a = s.n("ShaderNodeAttribute", attribute_name="wear"); m = s.n("ShaderNodeVectorMath", operation="MULTIPLY")
        s.put(m.inputs[0], c); s.put(m.inputs[1], a.outputs["Color"]); return m.outputs[0]

    def bump(s, h, dist, strength=1.0, prev=None):
        x = s.n("ShaderNodeBump")
        s.put(x.inputs["Height"], h)
        x.inputs["Distance"].default_value = dist; x.inputs["Strength"].default_value = strength
        if prev:
            s.put(x.inputs["Normal"], prev)
        return x.outputs[0]


# ---------- drape ----------
def drape(name, R, sgn, seed):
    rng = np.random.default_rng(seed)
    C = 2 * math.pi * R
    n = int(C / 0.009); rows = 56
    s = np.arange(n) * C / n; f = np.linspace(0, 1, rows)          # f: 0 top, 1 hem
    S = s[:, None]; FF = f[None, :]
    disp = np.zeros((n, rows)); push = np.zeros((n, rows))
    # folds: irregular spacing, some flat stretches, some folds that die out or start part way down
    c = 0.0; folds = []
    while c < C - 0.12:
        gap = float(np.clip(rng.lognormal(math.log(0.25), 0.42), 0.12, 0.62))
        folds.append(c + gap * 0.5); c += gap
    for c0 in folds:
        w = float(np.clip(rng.lognormal(math.log(0.052), 0.35), 0.026, 0.115))
        d = w * rng.uniform(0.45, 0.95)
        lo, hi = w * rng.uniform(0.7, 1.5), w * rng.uniform(0.7, 1.5)                   # lopsided
        path = c0 + rng.normal(0, 0.035) * f + rng.normal(0, 0.014) * np.sin(f * rng.uniform(1.5, 4) + rng.uniform(0, 6))
        k = rng.random()
        if k < 0.22:                                    # pinched at the velcro, relaxes away
            dep = 1.0 - 0.85 * np.clip((f - rng.uniform(0.15, 0.4)) / 0.5, 0, 1)
        elif k < 0.40:                                  # only forms lower down
            dep = np.clip((f - rng.uniform(0.1, 0.35)) / 0.45, 0, 1)
        else:
            dep = 0.35 + 0.65 * np.clip(f / rng.uniform(0.25, 0.7), 0, 1)
        dep = dep * dep * (3 - 2 * dep)
        wid = 1 + rng.uniform(-0.15, 0.55) * f
        x = (S - path[None, :] + C / 2) % C - C / 2
        ww = np.where(x < 0, lo, hi) * wid[None, :]
        h = d * dep[None, :] * np.exp(-np.abs(x / ww) ** 2.3)
        disp = np.maximum(disp, h) + 0.25 * np.minimum(disp, h)
        push += rng.uniform(-0.45, 0.45) * h
    broad = smooth_noise(rng, n, n / (C / 0.9), True)[:, None]
    fine = smooth_noise(rng, n, n / (C / 0.16), True)[:, None]
    disp += FF * (0.010 * broad + 0.004 * fine * np.sin(FF * 5 + 3 * broad)) + 0.004
    disp = np.maximum(disp, 0.002)
    # top edge: velcroed by hand every 0.3-0.7 m, sagging a little between; cloth comes in ~3.6 m lengths
    top = np.zeros(n); a = 0.0
    while a < C:
        b = min(C, a + rng.uniform(0.3, 0.7)); m = (s >= a) & (s < b)
        top[m] -= rng.uniform(0.0, 0.007) * np.sin(math.pi * (s[m] - a) / (b - a)); a = b
    a = rng.uniform(0, 1.0); L = C / round(C / 3.6)
    for k in range(int(round(C / L))):
        m = ((s - a - k * L) % C) < L
        top[m] -= rng.uniform(0, 0.006)
        x = (s - a - k * L + C / 2) % C - C / 2          # lap where two lengths meet
        disp += 0.007 * ((x > 0) & (x < 0.07))[:, None]
    zt = TOP - 0.010 + top
    hem = 0.010 + 0.007 * smooth_noise(rng, n, n / (C / 0.7), True) + 0.12 * np.clip(disp[:, -1] - 0.02, 0, 0.05)
    th = (s[:, None] + push) / R
    if sgn > 0:                                          # rides over the cable ramp at the back
        X = R * np.cos(s / R); Y = R * np.sin(s / R)
        hem = np.where(Y > 0, np.maximum(hem, 0.097 * np.clip((0.34 - np.abs(X)) / 0.17, 0, 1)), hem)
    r = R + sgn * disp
    z = zt[:, None] * (1 - FF) + hem[:, None] * FF
    P = np.stack([r * np.cos(th), r * np.sin(th), z], -1)
    put(name, grid_mesh(name, P, D.materials["drape (black IFR serge)"], True, sgn < 0), D.collections["PLATFORM DRAPE"])
    return len(folds) / C


# ---------- walls ----------
GIRTS = (2.44, 3.3, 5.5)
PURLINS = [.35, 1.02] + [2.54 + 1.52 * i for i in range(9)]      # distance from the ridge


def field(rng, shape, du, dv, lo, hi):
    """gaussian random field with wavelengths lo..hi metres, std 1"""
    fu, fv = np.fft.fftfreq(shape[0], du)[:, None], np.fft.rfftfreq(shape[1], dv)[None]
    f = np.hypot(fu, fv); w = np.exp(-(f * lo) ** 2) * (1 - np.exp(-(f * hi) ** 2)) / np.maximum(f, 1e-3)
    a = np.fft.irfft2(np.fft.rfft2(rng.normal(size=shape)) * w, s=shape); return a / a.std()


def blanket(name, L, v, sup, place, seed, step=0.035, wall=True, stains=0, patches=0, tears=(), flat=None):
    """Vinyl-faced fibreglass laid in 5 ft strips (photos of metal-building insulation): each strip puffs out between the girts or purlins
    that pinch it, and is pinned at the stapled, taped seams. Vertex colour 'wear' carries dust, tape, stains, patches and tears.
    u runs across the strips, v (array, m) along them; sup(u) -> support positions along v."""
    rng = np.random.default_rng(seed); seams = []; a = -L / 2 + rng.uniform(.4, 1.3)
    while a < L / 2 - .15:
        seams.append(a); a += 1.524 + rng.normal(0, .035)
    seams = np.array(seams); ns, nv = len(seams), len(v)
    u = np.unique(np.round(np.concatenate([np.arange(-L / 2, L / 2, step), [L / 2]] + [seams + d for d in (-.09, -.045, -.034, -.014, -.006, .006, .014, .034, .045, .09)]), 4)); u = u[(u >= -L / 2) & (u <= L / 2)]
    nu = len(u); roll = np.searchsorted(seams, u); ed = np.concatenate([[-L / 2 - .6], seams, [L / 2 + .6]])
    ds = np.minimum(u - ed[roll], ed[roll + 1] - u)[:, None]; near = np.where(u - ed[roll] < ed[roll + 1] - u, roll - 1, roll).clip(0, ns - 1)
    wander = np.stack([smooth_noise(rng, nv, 26) * rng.uniform(.004, .02) for _ in range(ns)]); wp = np.stack([np.interp(u, seams, wander[:, k]) for k in range(nv)], 1)
    U = np.clip(u[:, None] + wp, -L / 2, L / 2); V = np.repeat(v[None], nu, 0); S = sup(u)              # S: (nsup, nu)
    out = np.zeros((nu, nv)); grip = np.full((nu, nv), 9.0); dv = v[1] - v[0]
    for k in range(len(S) - 1):
        z0, z1 = S[k][:, None], S[k + 1][:, None]; m = (V >= z0) & (V <= z1); sp = np.maximum(z1 - z0, 1e-3); b = np.clip((V - z0) / sp, 0, 1)
        amp = (rng.uniform(.045, .105, ns + 1) * np.clip(sp.mean() / 1.5, .25, 1))[roll][:, None]
        skew = (rng.uniform(.85, 1.35, ns + 1) if wall else rng.uniform(.9, 1.1, ns + 1))[roll][:, None]     # walls: the bulge slumps down
        o = amp * np.sin(math.pi * b ** skew) ** .62
        ga = smooth_noise(rng, nu, 5) * .5 + smooth_noise(rng, nu, 2.5) * .35 + smooth_noise(rng, nu, 11) * .5
        gb = smooth_noise(rng, nu, 5) * .5 + smooth_noise(rng, nu, 2.5) * .35 + smooth_noise(rng, nu, 11) * .5
        d0, d1 = b * sp, (1 - b) * sp
        o = o + .013 * (ga[:, None] * np.exp(-d0 / .30) + gb[:, None] * np.exp(-d1 / .30)) * np.minimum(1, 14 * b * (1 - b))
        out = np.where(m, o, out); grip = np.where(m, np.minimum(d0, d1), grip)
    px = np.sin(math.pi / 2 * np.clip(ds / .26, 0, 1)) ** .7; free = np.clip(grip / .12, 0, 1)
    out *= .10 + .90 * px
    pull = np.stack([smooth_noise(rng, nv, max(3, .16 / dv)) for _ in range(ns)])[near]                   # puckers running off the staples
    out += .010 * pull * np.exp(-ds / .13) * np.clip(ds / .03, 0, 1) * free
    g = field(rng, (nu, nv), L / nu, dv, .07, .35); out += (.0045 - .0055 * np.abs(g)) * free * np.clip(ds / .05, 0, 1)      # crumpled vinyl
    for _ in range(int(L * (v[-1] - v[0]) * 1.6)):                                                        # slack folds
        c, z = rng.uniform(-L / 2, L / 2), rng.uniform(v[0], v[-1]); th = rng.normal(math.pi / 2, .5) if rng.random() < .65 else rng.uniform(0, math.pi)
        ln, w = rng.uniform(.15, .6), rng.uniform(.018, .045); i0, i1 = np.searchsorted(u, (c - 1.0, c + 1.0)); j0, j1 = np.searchsorted(v, (z - 1.0, z + 1.0))
        X, Y = U[i0:i1, j0:j1] - c, V[i0:i1, j0:j1] - z; al, ac = X * math.cos(th) + Y * math.sin(th), -X * math.sin(th) + Y * math.cos(th)
        out[i0:i1, j0:j1] += rng.uniform(-.010, .012) * np.exp(-(ac / w) ** 2 - (al / ln) ** 2) * (free * px)[i0:i1, j0:j1]
    # colour
    C = np.ones((nu, nv, 3)); mul = lambda k, t: C.__imul__(1 - np.clip(k, 0, 1)[..., None] * (1 - np.array(t)))
    age = rng.normal(0, 1, ns + 1)[roll][:, None]; C *= (1 + .020 * age)[..., None]; mul(np.repeat(np.clip(.25 + .18 * age, 0, 1), nv, 1), (1, .985, .93))
    blot = field(rng, (nu, nv), L / nu, dv, .5, 4); fine = field(rng, (nu, nv), L / nu, dv, .12, .8)
    mul(np.clip(blot * .35 + fine * .2, 0, 1) * .55, (.80, .775, .73))                                       # settled dust
    mul(np.exp(-(grip / .055) ** 2) * (.55 + .2 * fine), (.60, .57, .53))                                     # grime where steel pinches it
    tape = np.stack([np.clip(smooth_noise(rng, nv, 40) * 3 + 1.4, 0, 1) for _ in range(ns)])[near]; loose = 1 - tape
    band = (ds < .037); mul(band * tape * .9, (.93, .885, .78)); mul(((ds >= .037) & (ds < .05)) * tape * .55, (.62, .59, .54))    # tape, dirt caught at its edge
    mul((ds < .010) * (.35 + .6 * loose), (.30, .28, .26)); mul((ds < .03) * loose * .4, (.62, .60, .56))      # open lap: shadow line
    if wall:                                                                                                # runs from the eave and off the girts
        r = np.clip(smooth_noise(rng, nu, 4) * smooth_noise(rng, nu, 17) * 2.6 - .45, 0, 1)[:, None]; top = (S[-1][:, None] - V)
        mul(r * np.exp(-top / rng.uniform(1.2, 2.2)) * (.7 + .3 * fine), (.70, .60, .45)); mul(np.clip(.55 - (V - v[0]) / 1.6, 0, 1) * (.6 + .3 * blot), (.80, .77, .72))
    for _ in range(stains):                                                                                 # old leaks: tide marks
        c, z, R = rng.uniform(-L / 2, L / 2), rng.uniform(v[0] + .3, v[-1] - .3), rng.uniform(.16, .5); el = rng.uniform(1.2, 2.4)
        r = np.hypot((U - c), (V - z) / el) / R + .16 * fine + .10 * blot; mul((r < 1) * .55, (.90, .80, .60)); mul(np.exp(-((r - 1) / .07) ** 2) * .7, (.62, .47, .27))
    for _ in range(patches):                                                                                # repairs in patch tape
        c, z, th = rng.uniform(-L / 2, L / 2), rng.uniform(v[0] + .4, v[-1] - .4), rng.normal(0, .12); w, h = rng.uniform(.07, .22), rng.uniform(.10, .38)
        X, Y = U - c, V - z; X, Y = X * math.cos(th) + Y * math.sin(th), -X * math.sin(th) + Y * math.cos(th); e = np.maximum(np.abs(X) - w, np.abs(Y) - h)
        t = rng.choice(3); C[e < 0] = (np.array([(1.17, 1.16, 1.14), (.86, .87, .88), (1.02, .95, .80)][t]) * rng.uniform(.94, 1.02)); mul((e >= 0) & (e < .03), (.70, .67, .62)); out += (e < 0) * .004
    for c, z, R in tears:                                                                                    # facing torn: yellow glass wool, flap hanging
        r = np.hypot((U - c) * 1.25, V - z) / R + .20 * field(rng, (nu, nv), L / nu, dv, .06, .5); hole = r < 1; lip = (r >= 1) & (r < 1.25)
        C[hole] = np.array((1.02, .74, .30)) * (.72 + .16 * fine[hole])[:, None].clip(.4, 1.1); out -= hole * .035; out += lip * .022; mul(lip * (V < z) * .5, (.78, .75, .70))
    out = np.clip(out, 0, .16)
    if flat: out[(U > flat[0]) & (U < flat[1]) & (V < flat[2])] *= .05
    me = grid_mesh(name, place(U, out, V), D.materials["WMP vinyl insulation facing"], flip=not wall)
    ca = me.color_attributes.new("wear", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.concatenate([np.clip(C, .02, 1.45), np.ones((nu, nv, 1))], 2).astype(np.float32).ravel())
    put(name, me, D.collections["BUILDING"])


def liner(name, L, place, seed):
    """R-panel liner: 36 in sheets, 1-1/4 in ribs on 12 in centres, two stiffeners between"""
    rng = np.random.default_rng(seed)
    u, d = [], []; x = -L / 2
    while x < L / 2:
        for a, h in ((0, 0), (.012, .032), (.040, .032), (.052, 0), (.118, 0), (.124, .004), (.140, .004), (.146, 0),
                     (.206, 0), (.212, .004), (.228, .004), (.234, 0)):
            u.append(x + a); d.append(h)
        x += 0.3048
    u = np.minimum(np.array(u), L / 2); d = np.array(d)
    z = np.linspace(0.012, 2.44, 25)
    U = np.repeat(u[:, None], 25, 1); O = np.repeat(d[:, None], 25, 1)
    for _ in range(int(L / 2.5)):                        # knocks near the bottom
        c, h, w = rng.uniform(-L / 2, L / 2), rng.uniform(0.2, 1.2), rng.uniform(0.08, 0.2)
        O = O - rng.uniform(0.003, 0.009) * np.exp(-((U - c) / w) ** 2 - ((z[None, :] - h) / w) ** 2)
    Z = np.repeat(z[None, :], len(u), 0); C = np.ones(U.shape + (3,)); mul = lambda k, t: C.__imul__(1 - np.clip(k, 0, 1)[..., None] * (1 - np.array(t)))
    sh = ((U + L / 2) / .9144).astype(int); C *= (1 + rng.normal(0, .022, sh.max() + 1)[sh])[..., None]
    du = L / len(u); n1, n2 = field(rng, U.shape, du, .1, .3, 2.5), field(rng, U.shape, du, .1, .08, .5)
    mul(np.exp(-Z / .16) * (.75 + .35 * n1), (.42, .35, .28)); mul(np.exp(-Z / .55) * (.35 + .35 * n1), (.66, .62, .56))       # splash line, mop dirt
    mul(((U + L / 2) % .9144 < .010) * .8, (.40, .37, .34))                                                                     # side laps
    for _ in range(int(L * 1.3)):                                                                                               # scrapes from pallets and carts
        c, h, w = rng.uniform(-L / 2, L / 2), rng.choice((.18, .45, .8, 1.15)) + rng.normal(0, .09), rng.uniform(.05, .6)
        mul((np.abs(U - c) < w) * (np.abs(Z - h - (U - c) * rng.normal(0, .06)) < .055) * (rng.random(U.shape) < .75) * rng.uniform(.25, .75), (.42, .41, .41) if rng.random() < .8 else (.55, .33, .20))
    for _ in range(int(L / 6)):                                                                                                 # rust runs from screws
        c, h = rng.uniform(-L / 2, L / 2), rng.uniform(.9, 2.3); mul((np.abs(U - c) < .014) * (Z < h) * np.exp(-(h - Z) / .35) * .7, (.62, .40, .22))
    me = grid_mesh(name, place(U, O, Z), D.materials["white liner panel"])
    ca = me.color_attributes.new("wear", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.concatenate([np.clip(C, .02, 1.3), np.ones(U.shape + (1,))], 2).astype(np.float32).ravel())
    me.set_sharp_from_angle(angle=math.radians(20))
    put(name, me, D.collections["BUILDING"])


POSTS = (-9.4, -3.4, 3.2, 9.48, 13.87)       # far end wall; the roll-up door hangs between the last two, clear of the beams
DOOR = (9.4, 13.95, 4.50)


def walls():
    col = D.collections["BUILDING"]
    roof = lambda x: 7.32 + 1.21 * (1 - np.abs(x) / 15)
    flat = lambda u: np.full_like(u, 7.32)
    trims, k = [], 0
    ro = D.objects["roof insulation (white vinyl)"]; ro.scale = (1, 1, 1)
    top = lambda x: 7.329 + (14.7 - np.abs(x)) * .08329                      # facing lies on the purlins and hangs between them
    pu = np.array(sorted([-x for x in PURLINS] + PURLINS + [-15.02, 15.02]))
    blanket(ro.name, 42.54, np.arange(-15.02, 15.03, .05), lambda u: np.repeat(pu[:, None], len(u), 1), lambda U, O, X: np.stack([X, U, top(X) - O], -1), 5, .042, False, 7, 9, ((6.1, -4.9, .24), (12.4, 7.7, .16)))
    for sg in (1, -1):
        k += 1
        st = 0.04 if sg > 0 else 0.07                    # near end wall is behind the camera
        side = lambda b: (lambda U, O, Z: np.stack([sg * (b - O), U, Z], -1))
        end = lambda b: (lambda U, O, Z: np.stack([U, sg * (b - O), Z], -1))
        zs = lambda top: (lambda u: np.stack([np.full_like(u, g) for g in GIRTS] + [top(u)]))
        far = sg > 0
        blanket(f"side insulation {sg}", 42.5, np.arange(2.44, 7.33, .034), zs(flat), side(15.03), 10 + k, .038, True, 3, 5, ((9.3, 4.6, .20),) if far else ((17.2, 3.9, .16), (3.6, 6.3, .14)))
        blanket(f"end insulation {sg}", 30, np.linspace(0, 1, 170) * 6.09 + 2.44, zs(roof), end(21.26), 20 + k, .034 if far else .08, True, 2, 5, ((-6.9, 4.3, .22), (6.2, 3.85, .13)) if far else (), DOOR if far else None)
        liner(f"side liner {sg}", 42.46, side(15.0), 30 + k)
        liner(f"end liner {sg}", 30, end(21.23), 40 + k)
        a, b = sorted((sg * 14.955, sg * 15.02)); trims.append((a, -21, 2.425, b, 21, 2.475))
        a, b = sorted((sg * 21.185, sg * 21.25)); trims.append((-15, a, 2.425, 15, b, 2.475))
    ct = boxes("liner cap trim", trims, D.materials["white liner panel"], col).data; ca = ct.color_attributes.new("wear", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", [.86, .84, .80, 1] * len(ct.vertices))
    D.objects["doors (far end wall)"].location.y = 0.23
    sl = D.objects["concrete slab"]; sl.scale = (1, 1, 1)   # true-size mesh, so textures are in metres
    X, Y = np.meshgrid((-15.3, 15.3), (-21.3, 21.3), indexing="ij")
    put("concrete slab", grid_mesh("concrete slab", np.stack([X, Y, 0 * X], -1), D.materials["sealed concrete slab"]), col)
    # end-wall framing that the model lacked: wind columns, door jambs + header, girts between them
    red, gal = D.materials["red oxide primer (red iron)"], D.materials["galvanised purlin"]
    cols, girts = [], []
    for sg, xs in ((1, POSTS), (-1, (-9.6, -3.2, 3.2, 9.6))):
        y = lambda a, b: sorted((sg * (a + 0.23), sg * (b + 0.23)))
        for x in xs:
            top = float(roof(np.array(x))) - 0.12
            for (w, a, b) in ((0.075, 20.72, 20.73), (0.004, 20.73, 20.91), (0.075, 20.91, 20.92)):
                q = y(a, b); cols.append((x - w, q[0], 0, x + w, q[1], top))
            q = y(20.70, 20.92); cols.append((x - 0.12, q[0], 0, x + 0.12, q[1], 0.016))
        ed = [-14.7] + list(xs) + [14.7]
        for z in (3.3, 5.5):
            for a, b in zip(ed, ed[1:]):
                if sg > 0 and a == POSTS[3] and z < DOOR[2]:
                    continue                             # sectional door opening
                for (y0, y1, z0, z1) in ((20.73, 20.93, z, z + .003), (20.73, 20.733, z - .06, z), (20.927, 20.93, z, z + .06)):
                    q = y(y0, y1); girts.append((a + .01, q[0], z0, b - .01, q[1], z1))
    q = (20.97, 21.15); cols.append((POSTS[3], q[0], DOOR[2] - .15, POSTS[4], q[1], DOOR[2]))
    boxes("end wall columns", cols, red, col); boxes("end wall girts", girts, red, col); D.objects["Z purlins + girts"].data.materials[0] = red   # red-iron secondary steel, as in the photos


# ---------- materials ----------
def materials():
    # slab: painted by textures/make_slab.py (saw-cut joints, chips, cracks, trowelling); one image pixel is 6.6 mm
    g = G("sealed concrete slab")
    uv = g.n("ShaderNodeVectorMath", operation="MULTIPLY_ADD"); g.put(uv.inputs[0], g.xyz); uv.inputs[1].default_value = (1 / 30.6, 1 / 42.6, 0); uv.inputs[2].default_value = (.5, .5, 0)
    def img(f):
        im = D.images.get(f) or D.images.load(bpy.path.abspath("//textures/" + f)); im.reload(); im.colorspace_settings.name = "Non-Color"
        t = g.n("ShaderNodeTexImage"); t.image = im; g.put(t.inputs[0], uv.outputs[0]); return t.outputs[0]
    k = g.n("ShaderNodeVectorMath", operation="SCALE"); g.put(k.inputs[0], img("slab_albedo.png")); k.inputs["Scale"].default_value = 0.4
    g.put(g.p.inputs["Base Color"], k.outputs[0]); g.put(g.p.inputs["Roughness"], img("slab_rough.png")); g.put(g.p.inputs["Specular IOR Level"], img("slab_spec.png")); g.p.inputs["Sheen Weight"].default_value = 0; g.p.inputs["Coat Weight"].default_value = 0

    # vinyl facing: soft sheen, scrim, dust lying on the underside of each billow, yellowed tape
    g = G("WMP vinyl insulation facing")
    n1 = g.noise(0.5, 5); n2 = g.noise(7, 5, 0.6, 1.2); n3 = g.noise(900, 1)
    v = g.math("ADD", 0.60, g.math("MULTIPLY", n1, 0.12))
    v = g.math("SUBTRACT", v, g.math("MULTIPLY", g.rng(g.noise(1.4, 5, 0.65, 0.5, g.scale((1, 1, 0.25))), 0.55, 0.8), 0.07))
    g.put(g.p.inputs["Base Color"], g.wear(g.grey(v, (1.0, 0.985, 0.945))))
    g.put(g.p.inputs["Roughness"], g.math("ADD", 0.36, g.math("MULTIPLY", n1, 0.16)))
    b = g.bump(n2, 0.004, 0.6); g.put(g.p.inputs["Normal"], g.bump(n3, 0.0001, 0.6, b))

    # painted steel liner: scuffs and floor dirt low down, faint streaks
    g = G("white liner panel")
    sep = g.n("ShaderNodeSeparateXYZ"); g.put(sep.inputs[0], g.xyz); z = sep.outputs[2]
    streak = g.noise(3.0, 6, 0.65, 0.2, g.scale((1, 1, 0.08))); sc = g.noise(6, 8, 0.7, 0.4, g.scale((0.35, 0.35, 1.6)))
    dirt = g.math("MULTIPLY", g.rng(z, 0.0, 0.55, 1.0, 0.0), g.rng(g.noise(2.2, 6, 0.65), 0.3, 0.7))
    scuff = g.math("MULTIPLY", g.rng(sc, 0.62, 0.72), g.rng(z, 0.5, 1.5, 1.0, 0.0))
    v = g.math("SUBTRACT", 0.60, g.math("MULTIPLY", g.rng(streak, 0.45, 0.75), 0.07))
    v = g.math("SUBTRACT", v, g.math("MULTIPLY", dirt, 0.24)); v = g.math("SUBTRACT", v, g.math("MULTIPLY", scuff, 0.14))
    g.put(g.p.inputs["Base Color"], g.wear(g.grey(v, (1.0, 0.985, 0.95))))
    g.put(g.p.inputs["Roughness"], g.math("ADD", 0.34, g.math("MULTIPLY", dirt, 0.3)))
    g.put(g.p.inputs["Normal"], g.bump(g.noise(1.6, 2), 0.004, 0.5))


if __name__ != "materials_only":
    print("folds per metre: outer %.1f inner %.1f" % (drape("platform drape outer", 2.955, 1, 31), drape("platform drape inner", 2.045, -1, 87)))
    walls()
materials()
