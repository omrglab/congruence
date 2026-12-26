# The three starting looks, for Script CHOPs: each look's callbacks DAT calls one of these. Numpy over all heads, no per-head loop.
# Axes as TouchDesigner: metres, Y up. Clocks are double precision and add up speed x time, so moving a speed slider never makes the mirrors jump.
# A look's clocks start at 0 each time it fades in, so a sequence plays the same way every time.
import math
import time
import numpy as np
TAU = 2 * np.pi
clocks = {}
show = {'now': None}


def tick():
    """The show's own clock in seconds, for everything that moves and for the time stamps the heads get. It steps exactly with the timeline.
    absTime is one frame late: after a stutter it would tell the mirrors to do a long move in a few milliseconds."""
    frame, wall = parent.Show.time.frame, time.perf_counter()
    if show['now'] is None:
        show.update(now=absTime.seconds, frame=frame, wall=wall)
    if frame != show['frame']:
        step, real = (frame - show['frame']) / parent.Show.time.rate, wall - show['wall']
        show['now'] += step if step > 0 and abs(step - real) < .05 else max(real, .001)     # looped or scrubbed: real time
        show.update(frame=frame, wall=wall)
        feel(show['now'])
    return show['now']


# Two hands: CHOP "hand" with channels hand/x hand/y hand/z (0 to 1) and hand/on (1 = a hand is there), and hand2/... for the second.
# Now from the pads in the visuals window, over OSC; a Leap Motion later. Acceleration (a, 0 to 1) is worked out here from the movement.
AXES = 'x y z a'.split()
hands = [{'x': .5, 'y': .5, 'z': .5, 'a': 0.0, 'on': 0.0, 'mid': {}, 'raw': None, 'speed': (0, 0, 0)} for _ in range(2)]
news = {'beat': None, 'since': -9.0, 't': None}
steered = {}                                            # {look: {parameter: value}} for the looks a hand is steering
shown = {}                                              # the same for each hand, for the status text


def feel(now):
    """Smooths the hands, so a jump of a hand is a quick glide of the mirrors. No news for half a second = they are gone."""
    c = op('hand')
    v = {ch.name.replace('_', '/'): ch.eval() for ch in c.chans()} if c is not None else {}
    beat = v.get('hand/beat', now)
    if beat != news['beat']:
        news.update(beat=beat, since=now)
    dt = min(max(now - (news['t'] if news['t'] is not None else now), 0), .1)
    news['t'] = now
    for h, name in zip(hands, ('hand/', 'hand2/')):
        here = bool(v.get(name + 'on', 0) > .5 and now - news['since'] < .5)
        at = tuple(min(max(v.get(name + k, .5), 0.0), 1.0) if here else h[k] for k in 'xyz')
        if here and h['on'] < .001:                     # a new hand: starts where it is
            h.update(zip('xyz', at), raw=at, speed=(0, 0, 0), a=0.0)
            h['mid'].update(zip('xyz', at))
        push(h, at, here, dt)
        for k, want in (*zip('xyz', at), ('on', float(here))):
            w = 1 - math.exp(-dt / (.3 if k == 'on' else .15))
            m = h['mid'][k] = h['mid'].get(k, h[k]) + (want - h['mid'].get(k, h[k])) * w
            h[k] += (m - h[k]) * w
    if all(h['on'] < .001 for h in hands):
        steered.clear()
        shown.clear()


def push(h, at, here, dt):
    """Acceleration, 0 to 1: up at once when the hand jerks, starts or stops, then dies away in about a second."""
    if dt <= 0 or h['raw'] is None:
        return
    w = 1 - math.exp(-dt / .04)
    raw = tuple(a + (b - a) * w for a, b in zip(h['raw'], at))
    speed = tuple((b - a) / dt for a, b in zip(h['raw'], raw))
    jerk = min(math.dist(speed, h['speed']) / dt / max(parent.Show.par.Handaccel.eval(), .1), 1.0) if here else 0.0
    h['raw'], h['speed'] = raw, tuple(a + (b - a) * w for a, b in zip(h['speed'], speed))
    h['peak'] = max(jerk, h.get('peak', 0.0) * math.exp(-dt / .4))
    h['a'] += (h['peak'] - h['a']) * (1 - math.exp(-dt / .07))


_top = {}


def top(clear=.36):
    """Highest point where all beams may meet: from there they still pass the projector's lens by `clear` metres. Follows the Layout page."""
    p = parent.Show.par
    key = tuple(q.eval() for q in (p.Projectorx, p.Projectory, p.Projectorz, p.Mirrorheight, p.Ringradius, p.Count))
    if key not in _top:
        x, y, lens, mirror = key[:4]
        lay = op('layout').numpyArray()
        out = max(float(np.hypot(lay[0] - x, lay[1] - y).min()), .1)      # the mirror closest to the projector's axis comes nearest
        low, high = mirror, lens
        for _ in range(40):                             # beam to lens = gap x cosine of the beam's elevation
            h = (low + high) / 2
            low, high = (h, high) if (lens - h) * out / math.hypot(out, h - mirror) > clear else (low, h)
        _top.clear()
        _top[key] = low if lens > mirror + clear else math.inf
    return _top[key]


class Steered:
    """A look's parameters, some of them taken over by the hands (page "Hand"). When a hand goes away they glide back."""

    def __init__(self, p, look):
        self.p, self.over = p, {}
        if not hasattr(p, 'Hand2x'):
            return
        shown[look.name] = [{}, {}]
        for h, name, show_ in zip(hands, ('Hand', 'Hand2'), shown[look.name]):
            if h['on'] < .001:
                continue
            for k in (*AXES, 'on'):
                for part in getattr(p, name + k).eval().split(','):
                    w = part.split()
                    if len(w) >= (2 if k == 'on' else 3) and hasattr(p, w[0]):
                        a, b = float(w[1]), float(w[2]) if k != 'on' else 0.0
                        if w[0] == 'Centrey' and k != 'on':     # the hand's whole way stays below the projector; .15 = the small circle that goes on
                            a, b = min(a, top() - .15), min(b, top() - .15)
                        to = a if k == 'on' else a + (b - a) * h[k]
                        own = self.over.get(w[0], getattr(p, w[0]).eval())
                        self.over[w[0]] = own + (to - own) * h['on']
                        if k != 'on':
                            show_[w[0]] = self.over[w[0]]
        if self.over:
            steered[look.name] = self.over

    def __getattr__(self, name):
        return Fixed(self.over[name]) if name in self.over else getattr(self.p, name)


class Fixed:
    def __init__(self, v):
        self.v = v

    def eval(self):
        return self.v


def restart(name):
    clocks.pop(name, None)


def clock(look, **speeds):
    now = show['now']
    c = clocks.setdefault(look.name, {'now': now})
    dt = min(max(now - c['now'], 0), .1) * parent.Show.par.Speed.eval()
    c['now'] = now
    for k, v in speeds.items():
        c[k] = c.get(k, 0.0) + dt * v
    return c


def motion(c, point):
    """Smoothed speed (m/s) and acceleration of a look's point, for the sound. Worked out here, where no frame goes missing."""
    dt, last = c['now'] - c.get('when', c['now']), c.get('last')
    if last is not None and 0 < dt < .5:
        was = c.get('speed', 0.0)
        c['speed'] = was + (math.dist(point, last) / dt - was) * (1 - math.exp(-dt / .08))
        c['accel'] = c.get('accel', 0.0) + ((c['speed'] - was) / dt - c.get('accel', 0.0)) * (1 - math.exp(-dt / .1))
    c['last'], c['when'] = point, c['now']


def _hash(*ints):
    """Repeatable random numbers 0 to 1 from whole numbers."""
    h = np.uint64(1469598103934665603)
    with np.errstate(over='ignore'):
        for v in ints:
            h = (h ^ np.asarray(v, np.int64).astype(np.uint64)) * np.uint64(0x9E3779B97F4A7C15)
            h = h ^ (h >> np.uint64(29))
        h = h * np.uint64(0xBF58476D1CE4E5B9)
    return (h >> np.uint64(12)).astype(np.float64) / 2.0 ** 52


def noise(t, seed, head=0.0):
    """Smooth noise, -1 to 1: one new value per unit of t, and per unit of head."""
    t, head = np.asarray(t, float), np.asarray(head, float)
    i, j = np.floor(t), np.floor(head)
    f, g = t - i, head - j
    f, g = (x * x * x * (x * (6 * x - 15) + 10) for x in (f, g))
    v = lambda a, b: 2 * _hash(i + a, j + b, seed) - 1
    return (v(0, 0) * (1 - f) + v(1, 0) * f) * (1 - g) + (v(0, 1) * (1 - f) + v(1, 1) * f) * g


def two_colours():
    """Each head's beam colour and its opposite, both from the Layout page."""
    a = op('layout').numpyArray().astype(np.float64)
    return a[8:11], a[11:14]


def tint(colour, p):
    """A look's colours after its Hue (0 to 1 = once round the colour wheel) and Whiten sliders."""
    turn = p.Hue.eval() % 1
    if turn:
        r, g, b = colour
        top, low = colour.max(0), colour.min(0)
        span = np.maximum(top - low, 1e-9)
        h = np.where(top == r, (g - b) / span % 6, np.where(top == g, (b - r) / span + 2, (r - g) / span + 4)) + 6 * turn
        colour = np.array([low + (top - low) * np.clip(np.abs((h + k) % 6 - 3) - 1, 0, 1) for k in (0, 4, 2)])
    return colour + (1 - colour) * p.Whiten.eval()


def intersection(p, look, n):
    """Every beam goes through one point, which moves in X, Y and Z."""
    p = Steered(p, look)
    # Surge: each one is a quick rush and a long coast along the same path, no two equally strong. 0 = steady speed.
    at = clocks.get(look.name, {}).get('surge', 0.0)
    u, much = at % 1, p.Surge.eval()
    kick = (lambda q: q * q * (3 - 2 * q))(u / .15) if u < .15 else ((1 - u) / .85) ** 3
    rush = 1 - .8 * much + 5 * much * (.35 + .65 * float(_hash(int(at), 7))) * kick
    c = clock(look, surge=p.Surgerate.eval(), x=p.Speedx.eval() * rush, y=p.Speedy.eval() * rush, z=p.Speedz.eval() * rush)
    if p.Motion.eval() == 'wander':
        m = [float(noise(2 * c[k], s)) for s, k in enumerate('xyz')]
    else:                                               # a quarter turn between X and Z: equal speeds give a circle
        m = [np.sin(TAU * c['x']), np.sin(TAU * c['y']), np.cos(TAU * c['z'])]
    at = [q.eval() for q in (p.Centrex, p.Centrey, p.Centrez)]
    by = [q.eval() for q in (p.Movex, p.Movey, p.Movez)]
    point = [float(a + b * v) for a, b, v in zip(at, by, m)]
    point[1] = min(point[1], top())                     # never all beams into the projector
    motion(c, point)
    # Split: every other beam goes to a second point beside it. Spread: each beam gets its own place round the point, never lower.
    i = np.arange(n)
    aim = np.repeat(np.array(point)[:, None], n, 1)
    aim[0] += np.where(i % 2, .5, -.5) * p.Split.eval()
    turn, far = TAU * _hash(i, 51), p.Spread.eval() * np.sqrt(_hash(i, 52))
    aim += [far * np.cos(turn), p.Spread.eval() * _hash(i, 53), far * np.sin(turn)]
    aim[1] = np.minimum(aim[1], top())
    # LEDs: the bases nearest to the point glow, so the light on the floor follows it; the arms light up with every surge.
    lay, color = op('layout').numpyArray(), tint(np.repeat([[q.eval()] for q in (p.Colorr, p.Colorg, p.Colorb)], n, 1), p)
    near = np.clip(1.15 - np.hypot(lay[14] - point[0], lay[16] - point[2]) / (2 * parent.Show.par.Ringradius.eval()), 0, 1) ** 2
    base, arms = color * p.Ledbase.eval() * (.08 + .92 * near), color * p.Ledarms.eval() * (.12 + .88 * much * kick)
    return 'tx ty tz dim r g b lr lg lb ar ag ab'.split(), np.vstack([aim, np.full(n, p.Beamlevel.eval()), color, base, arms])


def regulus(p, look, n):
    """Straight beams that together make a hyperboloid: each aims at a second ring above, turned by Twist."""
    p = Steered(p, look)
    c = clock(look, swing=p.Swingspeed.eval(), tilt=p.Tiltspeed.eval(), wave=p.Ledwave.eval())
    i = np.arange(n)
    twist = p.Twist.eval() + p.Swing.eval() * np.sin(TAU * c['swing'])
    c['twist'] = twist
    twist = twist + p.Kick.eval()
    side = np.where(i % 2, -1, 1) if p.Both.eval() else 1        # every other head from the opposite set of lines
    a = np.radians(-90 + 360 * i / n + side * twist)
    x, y = p.Radiusx.eval() * np.cos(a), p.Radiusz.eval() * np.sin(a)
    u, t = TAU * c['tilt'], np.radians(p.Tilt.eval())           # the upper ring leans towards direction u, which can circle
    along = x * np.cos(u) + y * np.sin(u)
    x, y = x + along * (np.cos(t) - 1) * np.cos(u), y + along * (np.cos(t) - 1) * np.sin(u)
    lift = along * np.sin(t) + x * np.sin(np.radians(p.Leanx.eval())) + y * np.sin(np.radians(p.Leany.eval())) + np.where(i % 2, p.Step.eval(), 0)
    # LEDs: two waves run round the ring against each other, one in the bases and one in the arms, like the two sets of lines.
    mine, other = (tint(q, p) for q in two_colours())
    wave = lambda way: (.5 + .5 * np.cos(TAU * (2 * i / n - way * c['wave']))) ** 2
    base, arms = other * p.Ledbase.eval() * (.06 + .94 * wave(1)), mine * p.Ledarms.eval() * (.06 + .94 * wave(-1))
    return 'tx ty tz dim r g b lr lg lb ar ag ab'.split(), np.vstack([x + p.Centrex.eval(), p.Height.eval() + lift, p.Centrez.eval() - y, np.full(n, p.Beamlevel.eval()), mine, base, arms])


def random_beams(p, look, n):
    """Mirrors drift on noise while beams flick on and off at random."""
    p = Steered(p, look)
    c = clock(look, move=p.Movespeed.eval(), flick=p.Flickrate.eval())
    seed, i = p.Seed.eval() * 16, np.arange(n)
    head = i / max(p.Alike.eval(), 1e-3)
    r = p.Detail.eval()
    path = lambda h: np.array([(noise(2 * c['move'], seed + k, h) + r * .5 * noise(6 * c['move'], seed + k + 3, h * 2)) / (1 + r * .5) for k in range(3)])
    same = p.Unison.eval()
    m = path(head) * (1 - same) + path(np.zeros(n)) * same
    beat = c['flick'] + (0 if p.Together.eval() else _hash(i, seed + 7))
    k = np.floor(beat)
    lit = lambda q: (_hash(q, i, seed + 8) < p.Density.eval()).astype(float)
    soft = np.clip((beat - k) / max(p.Soft.eval(), 1e-6), 0, 1)
    beam = np.maximum(lit(k - 1) * (1 - soft) + lit(k) * soft, p.Flash.eval())
    # LEDs: the arms flash with their beam, the base glows on after it.
    last = max(p.Ledglow.eval() * max(p.Flickrate.eval(), 1e-3), 1e-3)
    glow = np.max([lit(k - q) * np.exp(-np.maximum(beat - k + q - 1, 0) / last) for q in range(int(min(4 * last, 24)) + 2)], axis=0)
    mine, other = (tint(q, p) for q in two_colours())
    base, arms = other * p.Ledbase.eval() * np.maximum(glow, p.Flash.eval()), mine * p.Ledarms.eval() * beam
    return 'tx ty tz beam dim r g b lr lg lb ar ag ab'.split(), np.vstack([p.Width.eval() * m[0], p.Height.eval() + p.Rise.eval() * m[1], p.Width.eval() * m[2], beam, np.full(n, p.Beamlevel.eval()), mine, base, arms])


def two_own_colours(p, n):
    """The look's own two colours (Colour and Colour 2), after Hue and Whiten."""
    return [tint(np.repeat([[getattr(p, k + c).eval()] for c in 'rgb'], n, 1), p) for k in ('Color', 'Colortwo')]


def petals(p, look, n):
    """A flower: the ring of beams opens and closes, and its petals travel slowly round."""
    p = Steered(p, look)
    c = clock(look, turn=p.Turnspeed.eval(), breath=p.Breathspeed.eval(), shiver=2.5)
    i = np.arange(n)
    count = max(int(p.Petals.eval()), 1)
    wave = np.cos(TAU * count * (i / n - c['turn']))            # 1 = tip of a petal, -1 = between two
    wide = p.Open.eval() + p.Breath.eval() * math.sin(TAU * c['breath'])
    c['open'], c['petals'] = min(max(wide / 2.5, 0.0), 1.0), count
    r = wide + p.Depth.eval() * wave + .6 * p.Shiver.eval() * np.sin(TAU * (c['shiver'] + _hash(i, 61)))
    h, q = p.Height.eval() + p.Rise.eval() * wave, parent.Show.par
    ring, low = q.Ringradius.eval(), q.Mirrorheight.eval()
    r = np.clip(r, -3.6, ring + (h - low) * ring / max(q.Projectorz.eval() - low, .5) - .8)   # wider, and a mirror would have to flip over
    a = np.radians(-90 + 360 * i / n + p.Swirl.eval())
    # Colour and LEDs: the tips in one colour, the heart in the other. The bases follow the tips, the arms what lies between.
    tip = .5 + .5 * wave
    one, two = two_own_colours(p, n)
    base, arms = one * p.Ledbase.eval() * (.05 + .95 * tip ** 2), two * p.Ledarms.eval() * (.05 + .95 * (1 - tip) ** 2)
    return 'tx ty tz dim r g b lr lg lb ar ag ab'.split(), np.vstack([r * np.cos(a), h, -r * np.sin(a), np.full(n, p.Beamlevel.eval()), two + (one - two) * tip, base, arms])


def carousel(p, look, n):
    """A tower of parallel beams that leans and circles, while comets of light run round it."""
    p = Steered(p, look)
    c = clock(look, run=p.Runspeed.eval(), lean=p.Leanspeed.eval())
    i, lay = np.arange(n), op('layout').numpyArray().astype(np.float64)
    count = max(int(p.Comets.eval()), 1)
    behind = count * (c['run'] - i / n) % 1                     # 0 = the comet is here now, towards 1 = the next one is about to come
    beam = np.maximum(np.exp(-behind / max(p.Tail.eval(), 1e-3)), p.Flash.eval())
    u, lean, up = TAU * c['lean'], math.tan(math.radians(p.Lean.eval())), 5.0
    dx = lean * math.cos(u) + math.tan(math.radians(p.Leanx.eval()))
    dy = lean * math.sin(u) + math.tan(math.radians(p.Leany.eval()))
    grow = 1 + p.Cone.eval()                                    # 1 = parallel, 0 = all beams meet 5 m above the mirrors
    # LEDs belong to the light here: the arms burn with their beam, the bases carry a second set of comets the other way.
    one, two = two_own_colours(p, n)
    hot = np.exp(-behind / .12)
    other = np.exp(-(count * (-c['run'] - i / n) % 1) / .2)
    colour = two + (one - two) * np.maximum(hot, p.Flash.eval())
    base, arms = two * p.Ledbase.eval() * np.maximum(other, p.Flash.eval()), colour * p.Ledarms.eval() * beam
    return 'tx ty tz beam dim r g b lr lg lb ar ag ab'.split(), np.vstack([lay[14] * grow + up * dx, lay[15] + up, lay[16] * grow - up * dy, beam, np.full(n, p.Beamlevel.eval()), colour, base, arms])


def notes(levels):
    """What each hand controls now, as text for the visuals: page Hand of the pattern that is playing. Two texts, one per hand."""
    trans = mod('transitions_code').is_transition
    names = sorted((k for k in levels if op('looks').op(k)), key=lambda k: (not trans(k), levels[k]))
    if not names:
        return ['No pattern playing'] * 2
    name, p = names[-1], op('looks').op(names[-1]).par
    title = name.replace('_', ' ').capitalize()
    if trans(name):
        return [title + '\nTransition: hands rest'] * 2
    out = []
    for h in ('Hand', 'Hand2'):
        plain = [w.strip() for w in getattr(p, h + 'note').eval().split(',')] if hasattr(p, h + 'note') else []
        lines = [title]
        for i, (k, label) in enumerate(zip(AXES, ('X', 'Y', 'Z', 'Accel'))):
            q = getattr(p, h + k, None)
            steers = q.eval() if q is not None else ''
            own = [w.split()[0] for w in steers.split(',') if w.split()]
            # The plain words belong to the supplied settings. Steering something else? Then the names of those sliders.
            text = plain[i] if i < len(plain) and own and steers == q.default else ', '.join(own)
            lines.append('%s: %s' % (label, text or 'nothing'))
        out.append('\n'.join(lines))
    return out
