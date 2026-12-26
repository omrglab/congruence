# Script CHOP: turns the chosen look into mirror angles for every head, all heads at once. send.py cooks it once per frame.
# A look is any COMP in "looks" with an out CHOP named out1. TouchDesigner axes, metres: Y up, ring centre on the floor = 0, 0, 0.
#   tx ty tz     the point each beam goes through
#   pan tilt     mirror degrees; with tx ty tz as well, they are added on top
#   r g b        colour 0 to 1; without it, the beam keeps its colour from the Layout page. Needs the laser projector too, like beam
#   dim          0 to 1, dims the beam as well; unlike beam, the sound does not follow it
#   lr lg lb     colour 0 to 1 of the LED ring in the base; ar ag ab = drive arm; pr pg pb = passive arm (without it: as the drive arm).
#                Without any of them, the LEDs glow softly in the head's second colour from the Layout page. One colour per ring or arm.
#   beam         brightness 0 to 1, for looks that flick beams. Meant for the laser projector's own blanking (channel "beam" of this CHOP):
#                the heads cannot do it, because their interlocks are chained and one head opening puts out the whole laser.
# One sample per head, or one channel per head (tx1 ty1 tz1 tx2 ... / pan1 tilt1 ...). Fewer than there are heads: they repeat.
# Every look has a level, 0 to 1. Manual: the Look menu fades to one look over Fade seconds. Timeline: the curves in "sequence", one per
# look, named after it. Transitions (see transitions.py) cover the looks below them. The mix is a weighted mean of mirror angles; looks at 0 are not cooked; all at 0 = heads hold, laser blocked.
import numpy as np
LEDS = 'lr lg lb ar ag ab pr pg pb'.split()
NAMES = 'pan tilt on beam r g b elev rate'.split() + LEDS
# Keep-out zone round the projector: a post of radius KEEP from the lens to TALL above it. KEEP = half the housing's widest side (0.20) + 1 degree of
# aiming error (0.11) + beam and survey (0.04); TALL = housing (0.32) + yoke and clamp (estimate). Lens = Projector on the Layout page.
KEEP, TALL = .35, .5
LEAVE = {'focus_to_outward'}                            # looks that may still cross it: the user has not decided about this one
FASTEST = 340                                          # degrees per second; the heads can do 360
state = {'names': {}, 'pos': {}, 'levels': {}, 'fades': {}, 'under': {}, 'heads': {}}


def read(c, n):
    """{'tx': heads, ...} from a CHOP in either arrangement."""
    data = c.numpyArray()
    if c.isTimeSlice:                                   # samples are time here, not heads: the newest one counts
        data = data[:, -1:]
    key = (c.path, c.numChans, c[0].name, c[-1].name)
    where = state['names'].get(key)
    if where is None:
        names, where = [ch.name for ch in c.chans()], {}
        for k in ('tx', 'ty', 'tz', 'pan', 'tilt', 'beam', 'dim', 'r', 'g', 'b', *LEDS):
            where[k] = names.index(k) if k in names else [i for _, i in sorted((int(s[len(k):]), i) for i, s in enumerate(names) if s.startswith(k) and s[len(k):].isdigit())]
        state['names'] = {key: where} if len(state['names']) > 50 else {**state['names'], key: where}
    out = {}
    for k, w in where.items():
        if w != []:
            v = data[w] if isinstance(w, int) else data[w, -1]
            out[k] = v.astype(np.float64)[np.arange(n) % len(v)]
    return out


def angles(look, n, lay, last, lit=1.0):
    """[pan, tilt, added pan, added tilt], 'possible', brightness, colour and LEDs for one look, on the turn nearest to `last`."""
    v, m = read(look, n), mod('aim_math')
    if 'beam' in v:                                     # for the sound, which chirps per beam
        state['heads'][look.parent().name] = np.concatenate([v['beam'] * lit, v.get('ty', np.zeros(n))])
    color = np.array([v.get(k, lay[8 + i]) for i, k in enumerate('rgb')])
    leds = [v.get(k, v.get('a' + k[1])) if k[0] == 'p' else v.get(k) for k in LEDS]
    leds = np.array([.4 * lay[11 + i % 3] if q is None else q for i, q in enumerate(leds)])
    extra = np.array([v.get('pan', np.zeros(n)), v.get('tilt', np.zeros(n))])
    if 'tx' in v and 'ty' in v and 'tz' in v:
        pan, tilt, ok = m.solve(lay[0:3], lay[3], lay[4:7], np.array([v['tx'], -v['tz'], v['ty']]), *(last[:2] - last[2:]))
        return np.vstack([np.array([pan, tilt]) + extra, extra]), ok, v.get('beam', 1.0) * v.get('dim', 1.0), color, leds
    return np.vstack([last[:2] + m._wrap(extra - last[:2]), np.zeros((2, n))]), np.ones(n, bool), v.get('beam', 1.0) * v.get('dim', 1.0), color, leds


def zone(lay, p):
    """The projector's zone as each mirror sees it: a round spot (direction of its middle, radius in radians) that covers the whole post."""
    c = np.array([[p.Projectorx.eval()], [p.Projectory.eval()], [p.Projectorz.eval() + TALL / 2]]) - lay[0:3]
    far = np.maximum(np.sqrt((c * c).sum(0)), 1e-6)
    return c / far, np.arcsin(np.clip((KEEP + TALL / 2 * np.hypot(c[0], c[1]) / far) / far, 0, .9))


def around(out, lay, p, dt, leave):
    """Steers each beam round the projector, like a rubber band round a post: it is pulled to where it should go, but never through the zone."""
    m, s = mod('aim_math'), state
    d = m.beam(lay[3], lay[4:7], out[0], out[1])
    if s.get('band') is None or s['band'].shape != d.shape:
        s['band'] = np.zeros(d.shape)
    to = d + s['band'] * np.exp(-dt / .12)              # `band` = how far the beam is held away from where it should be
    to /= np.maximum(np.sqrt((to * to).sum(0)), 1e-6)
    if not leave:
        c, edge = zone(lay, p)
        along = (to * c).sum(0)
        side = to - along * c
        size = np.sqrt((side * side).sum(0))
        up = np.cross(c.T, [0., 0., 1.]).T + 1e-6       # dead centre: any side will do
        side = np.where(size > 1e-6, side / np.maximum(size, 1e-6), up / np.sqrt((up * up).sum(0)))
        to = np.where(along > np.cos(edge), np.cos(edge) * c + np.sin(edge) * side, to)
    s['band'] = to - d
    held = (s['band'] ** 2).sum(0) > 1e-8
    s['band'][:, ~held] = 0
    s['busy'] = held
    if not held.any():
        return out
    pan, tilt, ok = m.solve(lay[0:3], lay[3], lay[4:7], lay[0:3] + to, out[0], out[1])
    return np.where(held & ok, np.array([pan, tilt]), out)


def fade(group, key, want, now, hidden):
    """Levels of one group. A change of key, a jump in the timeline or a hard cut is faded over Fade seconds, unless nobody can see it."""
    g = state['fades'].setdefault(group, {'want': None, 'from': None, 'start': now, 'levels': {}})
    was = g['want']
    if was is None or hidden:
        g['from'] = None
    elif key != g['key'] or any(abs(want.get(k, 0) - was.get(k, 0)) > .25 for k in {*want, *was}):   # also scrubbing, or a cut in the curves
        g.update({'from': g['levels'], 'start': now})
    g['key'], g['want'] = key, want
    w = (now - g['start']) / max(parent.Show.par.Fade.eval(), 1e-3)
    if g['from'] is not None and w < 1:
        w = mod('transitions_code').smooth(w)           # starts and stops without a jerk
        want = {k: want.get(k, 0) * w + g['from'].get(k, 0) * (1 - w) for k in {*want, *g['from']}}
    g['levels'] = {k: v for k, v in want.items() if v > 1e-4}
    return g['levels']


def levels(p, now):
    """{look: level}. A transition covers the looks below it: at 1 they are gone."""
    s, short, mode, name = state, mod('transitions_code').is_transition, p.Mode.eval(), p.Look.eval()
    if mode == 'timeline':
        want = {c.name: max(0.0, c.eval()) for c in op('sequence').op('out').chans()}
        over = {k: min(v, 1.0) for k, v in want.items() if short(k)}
        s['under'] = {k: v for k, v in want.items() if k not in over}
    elif short(name):
        over = {name: 1.0}                              # the last look stays below it
    else:
        over, s['under'] = {}, {name: 1.0}
    hidden = s.get('cover', 0) >= .999
    over = fade('over', (mode, tuple(over) if mode != 'timeline' else 0), over, now, False)
    under = fade('under', (mode, tuple(s['under']) if mode != 'timeline' else 0), s['under'], now, hidden)
    s['cover'] = min(sum(over.values()), 1.0)
    s['levels'] = {k: v for k, v in {**{k: v * (1 - s['cover']) for k, v in under.items()}, **over}.items() if v > 1e-4}
    return s['levels']


def onCook(scriptOp):
    p, s, now = parent.Show.par, state, mod('looks_code').tick()
    lay = scriptOp.inputs[0].numpyArray().astype(np.float64)
    n = lay.shape[1]
    if s.get('n') != n:
        s.update(n=n, pos={}, heads={}, out=np.zeros((2, n)), rate=np.zeros(n), t=now, new=True)
    pos, mix, ok, light = {}, np.zeros((2, n)), np.ones(n, bool), np.zeros(n)
    color, short = np.zeros((3, n)), mod('transitions_code')
    now_on, leds = levels(p, now), np.zeros((9, n))
    total, gone = np.zeros(n), None
    for name, level in now_on.items():                  # a transition that ends in the dark: each head changes over in its own time
        if short.is_transition(name) and len(now_on) > 1:
            gone = gone or short.dark(op('looks').op(name), level, n)
    for name, level in now_on.items():
        comp = op('looks').op(name)
        look = comp and comp.op('out1')
        if not look:
            continue
        last = s['pos'].get(name)
        if last is None:                                # joins on the turn nearest to where the mirrors are
            short.forget(name)
            last = np.vstack([s['out'], np.zeros((2, n))])
            mod('looks_code').restart(name)
        if short.is_transition(name):
            short.advance(comp, level, now)
        if not look.numChans:
            continue
        lit = level
        if gone:
            if short.is_transition(name):
                level, lit = 1 - gone[0], (1 - gone[0]) * gone[1]
            else:
                share = level / max(1 - s['cover'], 1e-6)
                level, lit = share * gone[0], share * gone[2]
                s['levels'][name] = share * gone[3]     # the sound: silent until the first beam is back
        pos[name], can, b, rgb, led = angles(look, n, lay, last, gone[2] if gone and not short.is_transition(name) else 1.0)
        mix, total, ok = mix + level * pos[name][:2], total + level, ok & can
        light += lit * b
        leds += lit * led                               # dark together with the beams
        color += level * rgb
    s['pos'] = pos
    any_on = total > 1e-9
    out = np.where(any_on, mix / np.maximum(total, 1e-9), s['out'])
    step = now - s['t']
    leave = bool(LEAVE & {*now_on})
    out = around(out, lay, p, min(max(step, 0), .1), leave)
    if step > 0 and not s.get('new'):                   # whatever a look or a hand asks for: never faster than the mirrors can follow
        out = s['out'] + np.clip(out - s['out'], -FASTEST * step, FASTEST * step)
    d = mod('aim_math').beam(lay[3], lay[4:7], out[0], out[1])
    elev = np.degrees(np.arcsin(np.clip(d[2], -1, 1)))
    ok = ok & (elev >= p.Minelevation.eval()) & (total > 0)      # never ask for light on a beam lower than the limit
    light = light / np.maximum(total, 1)                       # levels adding up to less than 1 dim the beams
    back = -(d * lay[4:7]).sum(0) * lay[7]              # how near the beam comes back to the projector: dark within 0.3 m
    miss = np.sqrt(np.maximum(lay[7] ** 2 - back ** 2, 0))
    if leave:
        light = np.where((back > 0) & (miss < .3), 0, light)
    else:                                               # only when a beam could not get round in time
        c, edge = zone(lay, p)
        light = np.where((d * c).sum(0) > np.cos(edge - .005), 0, light)
    dt = now - s['t']
    if dt > 0:
        s['rate'] = np.zeros(n) if s.pop('new', False) else abs(out - s['out']).max(0) / dt
        s['out'], s['t'] = out, now
    res = np.vstack([out, ok & bool(p.Laserenable.eval()), light * ok, np.where(any_on, color / np.maximum(total, 1e-9), lay[8:11]), elev, s['rate'], np.clip(leds * p.Ledlevel.eval(), 0, 1)])
    mod('aim_math').write(scriptOp, NAMES, res)
