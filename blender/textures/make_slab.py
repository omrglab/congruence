"""Old, dry, dusty warehouse slab, 30.6 x 42.6 m, 6.6 mm per pixel.
Writes slab_albedo.png (albedo / 0.4), slab_rough.png, slab_spec.png, slab_height.npy (metres); use marks from slab_marks.png on top.
Joints: on the steel frames (7 m), and two lengthwise (10.2 m strips), so none runs at the ring's middle. The cover camera sees the floor from about y = -4.3 back."""
import numpy as np, math, os
from PIL import Image, ImageDraw, ImageFilter
Image.MAX_IMAGE_PIXELS = None
W, H = 4608, 6400; K = W / 30.6; R = np.random.default_rng(43); T = os.path.dirname(os.path.abspath(__file__)) + "/"
P = lambda x, y: ((x + 15.3) * K, (21.3 - y) * K)
def noise(m, seed, asp=1):                                                  # smooth noise, cell size in metres
    c = m * K; r = np.random.default_rng(seed); a = Image.fromarray(r.random((int(H / c) + 3, int(W / (c * asp)) + 3)).astype(np.float32), "F"); return np.asarray(a.resize((W, H), Image.BICUBIC), np.float32)
S = 2                                                                       # draw thin things at double size, then average down
def layer(draw, b=0):
    im = Image.new("L", (W * S, H * S), 0); draw(ImageDraw.Draw(im)); im = im.resize((W, H), Image.BOX)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(b)) if b else im, np.float32) / 255
Q = lambda x, y: ((x + 15.3) * K * S, (21.3 - y) * K * S)
# ---- joints ----
XJ = [x + R.normal(0, .012) for x in (-5.1, 5.1)]; YJ = [7.0 * j + R.normal(0, .012) for j in range(-2, 3)]
def cut(d):
    for x in XJ: d.line([Q(x, -21.3), Q(x + R.normal(0, .01), 21.3)], fill=255, width=3)
    for y in YJ: d.line([Q(-15.3, y), Q(15.3, y + R.normal(0, .01))], fill=255, width=3)
groove = layer(cut); near = np.asarray(Image.fromarray((np.clip(groove * 2, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3.2)), np.float32) / 255; near /= near.max()
wide = np.asarray(Image.fromarray((np.clip(groove * 2, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(13)), np.float32) / 255; wide /= wide.max()
def blob(d, x, y, r, fill, ang=0, flat=1.0):
    n = 9; rr = r * R.uniform(.55, 1.15, n); a = np.arange(n) / n * 2 * math.pi
    u, v = rr * np.cos(a), rr * np.sin(a) * flat; d.polygon([Q(x + p * math.cos(ang) - q * math.sin(ang), y + p * math.sin(ang) + q * math.cos(ang)) for p, q in zip(u, v)], fill=fill)
def chips(d):
    for vert, lines, L in ((1, XJ, 21.3), (0, YJ, 15.3)):
        for c in lines:
            s = -L
            while s < L:                                                    # chips come in runs, with clean stretches between
                run = R.exponential(1.3); e = s + run
                while s < e: s += R.exponential(.055); r = min(.004 + R.exponential(.0085), .05); o = R.choice((-1, 1)) * r * .5; x, y = (c + o, s) if vert else (s, c + o); blob(d, x, y, r * 1.5, int(R.uniform(140, 255)), vert * math.pi / 2, .6)
                s = e + R.exponential(.9)
    for x in XJ:
        for y in YJ:                                                        # broken corners where joints cross
            for _ in range(R.integers(2, 6)): blob(d, x + R.choice((-1, 1)) * R.uniform(.005, .025), y + R.choice((-1, 1)) * R.uniform(.005, .025), R.uniform(.015, .06), int(R.uniform(150, 255)))
chip = layer(chips)
# ravelled edges: the saw cut has crumbled unevenly, badly in places, hardly at all in others
worn = np.clip(noise(.9, 21) * .75 + noise(.22, 22) * .55 - .22, 0, 1); rag = np.clip((near - (1.02 - .62 * worn) + .55 * (noise(.022, 23) - .5) + .25 * (noise(.05, 24) - .5)) * 5, 0, 1)
groove = groove * (.45 + .75 * np.clip(noise(.35, 25) * 1.3 - .1, 0, 1)); chip = np.maximum(chip, rag * .8)
# ---- cracks: start at a joint or wall, wander across a panel ----
def crack(d, x, y, h, n, w=2):
    h0 = h; q = [(x, y)]
    for i in range(n):
        h += R.normal(0, .30) - .22 * (h - h0); l = R.uniform(.03, .11); x += math.cos(h) * l; y += math.sin(h) * l; q.append((x, y))
        if n > 25 and R.random() < .035: crack(d, x, y, h + R.choice((-1, 1)) * R.uniform(.5, 1.0), R.integers(5, 16), 1)
    v = np.clip(np.convolve(R.uniform(0, 1, len(q) + 8), np.ones(8) / 8, "same")[4:-4] * 1.9 - .25, .15, 1)
    for i in range(len(q) - 1): d.line([Q(*q[i]), Q(*q[i + 1])], fill=int(255 * v[i]), width=w)
def cracks(d):
    for x, y, h, n in ((-5.1, -3.1, .25, 34), (-5.1, 2.3, 2.7, 52), (-9.6, 0, 1.25, 50), (5.1, -1.2, -.45, 46), (8.7, 0, 1.9, 44), (12.6, 0, -1.9, 40), (5.1, 4.6, .3, 50), (-2.6, 7, -1.2, 26), (3.4, 7, 1.4, 48),
                       (-7.4, 7, 1.7, 46), (10.2, 7, -1.3, 44), (0.8, 14, 1.2, 40), (-15, 4.1, .1, 42), (15, -2.6, 2.9, 40), (-5.1, 11, 2.4, 44), (0, -7, .9, 24)): crack(d, x, y, h, n)
    for _ in range(9):                                                     # short corner cracks
        x, y = R.choice(XJ), R.choice(YJ); sx, sy = R.choice((-1, 1), 2); a, b = R.uniform(.15, .5, 2); h = math.atan2(sy * b, -sx * a); crack(d, x + sx * a, y, h, int(math.hypot(a, b) / .07), 1)
crk = layer(cracks); halo = np.asarray(Image.fromarray((crk * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5)), np.float32) / 255
# ---- trowel swirls: faint arcs left by a 36 in machine working back and forth ----
def swirl(seed, n, width):
    r = np.random.default_rng(seed); im = Image.new("I;16", (1, 1)); acc = np.zeros((H // 2, W // 2), np.float32); k = K / 2
    for _ in range(4):
        im = Image.new("L", (W // 2, H // 2), 0); d = ImageDraw.Draw(im)
        for _ in range(n):
            x, y, q = r.uniform(-15.5, 15.5), r.uniform(-21.5, 21.5), r.uniform(.30, .48); a = r.uniform(0, 360); cx, cy = (x + 15.3) * k, (21.3 - y) * k
            d.arc([cx - q * k, cy - q * k, cx + q * k, cy + q * k], a, a + r.uniform(35, 130), fill=int(r.uniform(60, 255)), width=int(r.integers(1, width)))
        acc += np.asarray(im.filter(ImageFilter.GaussianBlur(1.3)), np.float32) / 255
    acc = (acc - acc.mean()) / acc.std(); return np.asarray(Image.fromarray(acc, "F").resize((W, H), Image.BICUBIC))
sw = swirl(5, 7000, 4)
# ---- spills, epoxy and patches: (x, y, size) placed where the camera can see them ----
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); xx = (xx + .5) / K - 15.3; yy = 21.3 - (yy + .5) / K
wob = noise(.45, 41) - .5; wob2 = noise(.11, 42) - .5; wob3 = noise(.035, 43) - .5; oil = np.zeros((H, W), np.float32); ring = oil.copy()
for px, py, q, el, a, k in ((-6.9, -1.6, .42, .6, .4, 1), (-6.2, -1.25, .13, .8, 0, .9), (7.6, 1.9, .55, .55, 2.2, .85), (8.35, 1.4, .10, .9, 0, .9), (11.4, 9.5, .60, .7, 1.1, .9), (-10.8, 5.2, .38, .7, .9, .8), (4.1, -4.6, .20, .7, 2.8, .8), (-3.4, 10.4, .35, .8, .2, .6), (1.5, -9, .4, .7, 1, .8), (12.6, 15, .7, .6, .4, .9)):
    u, v = (xx - px) * math.cos(a) + (yy - py) * math.sin(a), ((yy - py) * math.cos(a) - (xx - px) * math.sin(a)) / el
    e = np.hypot(u, v) / q + .75 * wob + .55 * wob2 + .30 * wob3; oil = np.maximum(oil, k * np.clip((.80 - e) * 2.6, 0, 1)); ring = np.maximum(ring, k * np.clip((1.35 - e) * 1.3, 0, 1))   # wet middle, soaked-in halo
def drips(d):
    for px, py in ((-6.9, -1.6), (7.6, 1.9), (11.4, 9.5), (-10.8, 5.2), (4.1, -4.6), (12.6, 15)):
        for _ in range(26): a, q = R.uniform(0, 6.28), .35 + R.exponential(.35); blob(d, px + q * math.cos(a), py + q * math.sin(a), .004 + min(R.exponential(.008), .035), int(R.uniform(90, 240)))
dr = layer(drips, .7); oil = np.maximum(oil, dr * .7); ring = np.maximum(ring, dr)
def epoxyline(d):                                                            # two cracks were filled with epoxy, a wobbly smooth bead
    for x, y, h, n in ((6.9, -2.6, .55, 40), (-8.6, 2.6, -.35, 46)):
        for i in range(n): nx, ny = x + math.cos(h) * .055, y + math.sin(h) * .055; d.line([Q(x, y), Q(nx, ny)], fill=255, width=int(R.integers(7, 13))); x, y = nx, ny; h += R.normal(0, .2) - .1 * (h - .2)
epoxy = layer(epoxyline, .6)
def patches(d):
    for px, py, a, b in ((-5.1, -.9, .17, .34), (5.1, 2.6, .24, .20), (9.2, 0, .42, .15), (-8.3, 0, .2, .16), (-5.1, 7, .3, .24), (5.1, -6, .2, .3)):
        d.polygon([Q(px + sx * a * R.uniform(.85, 1.12), py + sy * b * R.uniform(.85, 1.12)) for sx, sy in ((-1, -1), (0, -1.03), (1, -1), (1, 1), (.1, 1.02), (-1, 1))], fill=255)
pt = layer(patches, .7)
# ---- dust: a dry film, thicker by walls and joints, rubbed thin where people and wheels go; footprints and broom strokes in it ----
wall = np.minimum(15.3 - np.abs(xx), 21.3 - np.abs(yy)); lane = np.exp(-((np.hypot(xx, yy) - 6.6) / 1.1) ** 2) + np.exp(-((xx - 11.5) / 1.5) ** 2) * (yy > 3)
def steps(d):
    for _ in range(70):
        a = R.uniform(0, 6.28); q = R.uniform(4.2, 9.5); x, y = q * math.cos(a), q * math.sin(a); h = a + math.pi / 2 * R.choice((-1, 1)) + R.normal(0, .5)
        for i in range(R.integers(4, 13)):
            x += math.cos(h) * .68; y += math.sin(h) * .68; h += R.normal(0, .12); o = .09 * (-1) ** i; cx, cy = x - math.sin(h) * o, y + math.cos(h) * o; f = int(R.uniform(50, 230))
            for t, l, w in ((.055, .085, .047), (-.105, .042, .036)): blob(d, cx + math.cos(h) * t, cy + math.sin(h) * t, l, f, h, w / l)
foot = layer(steps, .9)
def broom(d):
    for _ in range(900):
        x, y = R.uniform(-15, 15), R.uniform(-21, 21); h = .35 * math.sin(x * .4) + R.normal(1.2, .25); l = R.uniform(.3, 1.3)
        for _ in range(4): o = R.normal(0, .12); d.line([Q(x + o, y), Q(x + o + math.cos(h) * l, y + math.sin(h) * l)], fill=int(R.uniform(40, 200)), width=int(R.integers(1, 5)))
br = layer(broom, .8)
grit = R.normal(0, 1, (H, W)).astype(np.float32); g2 = np.asarray(Image.fromarray(R.normal(0, 1, (H // 2, W // 2)).astype(np.float32), "F").resize((W, H), Image.BICUBIC)); mid = noise(.13, 4) - .5; fine = noise(.030, 5) - .5
soft = .5 * noise(3.1, 1) + .3 * noise(1.1, 2) + .2 * noise(.4, 3) - .5; nz = np.clip(noise(.5, 6) * .6 + noise(.09, 7) * .6 - .1, 0, 1)
dust = np.clip(.62 + .35 * np.exp(-np.maximum(wall, 0) / .9) - .22 * lane + .5 * soft + .25 * mid + .30 * fine + .10 * g2 + .25 * near - .30 * foot - .16 * br, 0, 1) * (1 - .92 * oil) * (1 - .55 * epoxy) * (1 - .3 * pt)
# ---- base concrete: grey paste, sand grains, pinholes, paler or darker pours ----
pins = layer(lambda d: [blob(d, R.uniform(-15.3, 15.3), R.uniform(-21.3, 21.3), .0022 + min(R.exponential(.0022), .012), int(R.uniform(90, 255))) for _ in range(90000)])
strip = R.normal(0, .025, 3)[np.searchsorted(XJ, xx[0])][None] + R.normal(0, .015, 6)[np.searchsorted(YJ, yy[:, 0])][:, None]
V = 1 + strip + .10 * soft + .05 * mid + .08 * fine + .075 * grit + .06 * g2 + .008 * sw
V *= 1 - .42 * pins
V = V * (1 - .30 * dust) + 1.22 * .30 * dust * (1 + .05 * grit)              # dust is paler than the paste and evens it out
V *= 1 - .24 * wide * nz - .34 * near * (.35 + nz)                            # dirt worked in along the joints
fresh = np.clip((noise(.35, 8) - .60) * 8, 0, 1); V *= 1 - chip * (.52 * (1 - fresh) - .22 * fresh)
V *= 1 - np.clip(groove * 1.25, 0, 1) * .84
V *= 1 - np.clip(crk * 1.8, 0, 1) * .62 - .24 * np.clip(halo * 3, 0, 1) * nz
V *= 1 + .09 * pt * (.5 + noise(.05, 34)); V *= 1 - .34 * epoxy
V *= (1 - .30 * ring * (.6 + .8 * (wob2 + .5))) * (1 - .42 * oil * (.7 + .6 * (wob3 + .5)))
C = V[..., None] * np.array((1.0, .972, .922), np.float32)
m = np.asarray(Image.open(T + "slab_marks.png").convert("RGB").resize((W, H), Image.BICUBIC), np.float32) / 255 * 1.6; C *= 1 + (m - 1) * .8
C *= .205 / C.mean(); print("albedo mean", C.mean((0, 1)).round(3), "std", C.std((0, 1)).round(4))   # dry dusty slab; the old sealed one was .142
# ---- shine: matte everywhere, except oil, epoxy and a little on the trowelled patches. Dust kills it even there ----
rub = np.clip((1 - m.mean(2)) * 2.2, 0, 1)                                   # tyre rubber and old drips: barely less dull
r = .93 + .03 * mid + .03 * grit * .5 - .10 * (1 - dust) * .6 - .12 * rub; r = r * (1 - pt * .28); r = r * (1 - epoxy) + epoxy * (.34 + .35 * nz); r = r * (1 - oil) + oil * (.26 + .30 * np.clip(noise(.16, 51) * 1.4 - .2, 0, 1) + .04 * grit)
sp = .14 + .06 * (1 - dust) + .05 * rub; sp = sp + .16 * pt; sp = sp * (1 - epoxy) + epoxy * .5; sp = sp * (1 - oil) + oil * .55; sp *= 1 - .9 * np.maximum(np.clip(groove * 1.3, 0, 1), chip)
h = -.0040 * np.clip(groove * 1.3, 0, 1) - .0028 * chip - .0008 * crk - .0012 * pins + (.00020 * grit + .00026 * g2 + .0005 * fine) * (1 - .85 * oil) * (1 - .8 * epoxy) + .0007 * epoxy + .0004 * pt
print("rough mean %.2f, spec mean %.2f, shiny area %.2f %%" % (r.mean(), sp.mean(), 100 * (r < .6).mean()))
Image.fromarray((np.clip(C / .4, 0, 1) * 255 + R.uniform(0, 1, (H, W, 1))).clip(0, 255).astype(np.uint8)).save(T + "slab_albedo.png", compress_level=1)
for f, a in (("slab_rough", np.clip(r, .2, 1)), ("slab_spec", np.clip(sp, 0, 1))): Image.fromarray((a * 255).astype(np.uint8)).save(T + f + ".png", compress_level=1)
np.save(T + "slab_height.npy", h[::-1].astype(np.float32))
S_ = "C:/Users/local/AppData/Local/Temp/claude/s/417831616039/scratchpad/lux/"
if os.path.isdir(S_):
    g = (np.clip(C / .4, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8); Image.fromarray(g).resize((820, 1140), Image.BOX).save(S_ + "slab_new.png")
    cx, cy = P(-6.3, -1.0); b = np.s_[int(cy) - 350:int(cy) + 350, int(cx) - 500:int(cx) + 500]; Image.fromarray(np.vstack([g[b], np.repeat((np.clip(1 - r[b], 0, 1) * 255).astype(np.uint8)[..., None], 3, 2)])).save(S_ + "slab_crop.png")
