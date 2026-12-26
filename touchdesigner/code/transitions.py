# Transitions: short looks (about 1 to 5 s) that always start and end in the same state, because they follow their own progress, not a clock.
# A transition is a COMP in "looks" that holds a CHOP named "progress" (channels progress and smooth, both 0 to 1). aim.py sets it every frame.
#   Timeline: progress runs from 0 to 1 along the flat top of its curve. While the curve rises it holds the start, while it falls it holds the end.
#   Manual:   it fades in on the start, plays once over Duration, and holds the end.
# At full level it covers all looks below it, so those can be swapped unseen.
import numpy as np
state = {'at': {}, 'text': None, 'blocks': {}}


def smooth(w):
    w = min(max(w, 0.0), 1.0)
    return w * w * w * (w * (6 * w - 15) + 10)


def is_transition(name):
    look = op('looks').op(name)
    return look is not None and look.op('progress') is not None


def blocks(name):
    """[(rises, top starts, top ends, back at 0)] in frames, for every time the curve comes up."""
    keys, chans = op('sequence').op('keys'), op('sequence').op('channels')
    text = keys.text + chans.text
    if text != state['text']:                           # only when the curves were edited
        head, curves = [c.val for c in keys.row(0)], {}
        i, x, y = head.index('id'), head.index('x'), head.index('y')
        for r in keys.rows()[1:]:
            curves.setdefault(r[i].val, []).append((float(r[x].val), float(r[y].val)))
        state.update(text=text, blocks={})
        for r in range(1, chans.numRows):
            pts, found, up = sorted(curves.get(chans[r, 'id'].val, [])), [], []
            for k, (a, b) in enumerate(pts):
                if b > 1e-4:
                    up.append(k)
                if up and (b <= 1e-4 or k == len(pts) - 1):
                    top = [pts[j][0] for j in up if pts[j][1] >= .999]
                    rise, fall = pts[max(up[0] - 1, 0)][0], a
                    if not top or top[-1] - top[0] < .25 * parent.Show.time.rate:   # no flat top: use the whole hill, never a jump
                        top = [rise, fall]
                    found.append((rise, top[0], top[-1], fall))
                    up = []
            state['blocks'][chans[r, 'name'].val] = found
    return state['blocks'].get(name, [])


def advance(look, level, now):
    """Sets the look's progress for this frame. level = how far it has faded in."""
    p, was, fade = parent.Show.par, state['at'].get(look.name), max(parent.Show.par.Fade.eval(), 1e-3)
    s = was or {'want': 0.0, 'shown': 0.0, 'off': 0.0, 'since': -1e9, 'run': False, 't': now, 'fall': fade}
    dt, want = now - s['t'], s['want']
    if p.Mode.eval() == 'timeline':
        frame = parent.Show.time.frame
        for rise, a, b, fall in blocks(look.name):
            if rise <= frame <= fall:
                want = min(max((frame - a) / max(b - a, 1), 0.0), 1.0)
                s['fall'] = max((fall - b) / parent.Show.time.rate, .05)
                if was and abs(want - s['want']) > dt * parent.Show.time.rate / max(b - a, 1) + .05:      # scrubbed: glide there, mirrors cannot jump
                    s.update(off=s['shown'] - want, since=now)
        s['run'] = True
    else:
        s['fall'] = fade
        s['run'] = s['run'] or (level >= .999 and now - s['since'] >= fade)
        want = min(want + s['run'] * min(dt, .1) / max(look.par.Duration.eval(), .05), 1.0)
    shown = min(max(want + s['off'] * (1 - smooth((now - s['since']) / fade)), 0.0), 1.0)
    s.update(want=want, shown=shown, t=now)
    state['at'][look.name] = s
    mod('looks_code').clocks[look.name] = {'progress': shown, 'level': level}      # for the sound
    c = look.op('progress')
    c.par.const0value, c.par.const1value = shown, smooth(shown)


def dark(look, level, n):
    """End in the dark (page "Dark"): what happens while the curve falls. The end state fades to black with the mirrors still, then every mirror
    moves to the look below without light, and only then its beam fades in. Returns None when this is off or the transition has not ended yet, else
    per head: how far it has moved, light of the end state, light of the look below; and one number for the sound: how far the look below is in."""
    p, s = look.par, state['at'].get(look.name)
    if not hasattr(p, 'Enddark') or not p.Enddark.eval() or not s or s['want'] < 1 or s['shown'] < 1 or level >= 1:
        return None
    total, off, hold, move, on = s['fall'], *(max(q.eval(), 1e-3) for q in (p.Darkfade, p.Darkhold, p.Darkmove, p.Darklight))
    t = np.arccos(np.clip(2 * level - 1, -1, 1)) / np.pi * total           # seconds since the curve began to fall (its ease is a cosine)
    scale = min(1.0, .98 * total / (off + hold + move + on))                # does not fit: everything shorter
    off, hold, move, on = (x * scale for x in (off, hold, move, on))
    order = np.argsort(np.argsort(mod('looks_code')._hash(np.arange(n), 33))) / max(n - 1, 1)      # which beam comes when: mixed, but always the same
    begin = off + hold + order * p.Darkspread.eval() * max(.98 * total - off - hold - move - on, 0)
    w = np.clip((t - begin) / move, 0, 1)
    return w * w * w * (w * (6 * w - 15) + 10), 1 - min(t / off, 1.0), np.clip((t - begin - move) / on, 0, 1), min(max((t - off - hold - move) / max(on, .5), 0.0), 1.0)


def forget(name):
    state['at'].pop(name, None)


def play(look):
    """Button "Play now": shows it once from the start, in Manual."""
    s = state['at'].get(look.name)
    if s:                                               # already on: go back to the start first
        s.update(off=s['shown'], want=0.0, since=mod('looks_code').show['now'], run=False)
    parent.Show.par.Look = look.name
    parent.Show.par.Mode = 'manual'


def place(look):
    """Button "Place on timeline": puts it at the playhead of "sequence". An earlier copy of the same transition that it would touch is replaced."""
    keys, chans, time = op('sequence').op('keys'), op('sequence').op('channels'), parent.Show.time
    into, run, out = (max(q.eval(), .05) * time.rate for q in (look.par.Blendin, look.par.Duration, look.par.Blendout))
    first, last = time.start, time.end
    begin = max(first, min(round(time.frame), last - (into + run + out)))
    at = [round(v) for v in (begin, begin + into, begin + into + run, min(begin + into + run + out, last))]
    if chans.row(look.name) is None:
        new = max([int(c.val) for c in chans.col('id')[1:]] or [0]) + 1
        chans.appendRow([dict(name=look.name, id=new, left='hold', right='hold', default=0, keys='keys', liner=1, lineg=1, lineb=1, picked=1, display=1, template=0).get(c.val, '') for c in chans.row(0)])
    me_id = chans[look.name, 'id'].val
    mine = [(float(r[1].val), float(r[2].val)) for r in keys.rows()[1:] if r[0].val == me_id]
    clear = [at[0], at[3]]
    for rise, _, _, fall in blocks(look.name):
        if rise < at[3] and fall > at[0]:
            clear = [min(clear[0], rise), max(clear[1], fall)]
    mine = [k for k in mine if not clear[0] <= k[0] <= clear[1]] + list(zip(at, (0, 1, 1, 0)))
    mine += [(e, 0) for e in (first, last) if e not in [k[0] for k in mine]]
    for r in range(keys.numRows - 1, 0, -1):
        if keys[r, 'id'].val == me_id:
            keys.deleteRow(r)
    for x, y in sorted(mine):
        keys.appendRow([dict(id=me_id, x=int(x), y=int(y), inslope=0, inaccel=0, expression='ease()').get(c.val, '') for c in keys.row(0)])


def ring_to_ring(p, look, n):
    """Each beam goes through its own point on a ring. Radius 0 = all in one point, wider than the mirrors' ring = outwards.
    Everything, the colour too, moves from the Start values to the End values. Scatter throws the points about (the same way every time).
    Follow: 0 = all beams together, 1 = one after another round the ring; all of them still begin at 0 and end at 1."""
    i, late, code = np.arange(n), p.Follow.eval(), mod('looks_code')
    part = e = np.clip(look.op('progress')['progress'].eval() * (1 + 2 * late) - 2 * late * i / n, 0, 1)
    e = e * e * e * (e * (6 * e - 15) + 10)
    v = {k: (1 - e) * getattr(p, 'Start' + k).eval() + e * getattr(p, 'End' + k).eval() for k in ('radius', 'height', 'turn', 'scatter', 'colorr', 'colorg', 'colorb')}
    a = np.radians(-90 + 360 * i / n + v['turn'])
    dx, dy, dz = ((2 * code._hash(i, 21 + k) - 1) * v['scatter'] for k in range(3))
    # LEDs: the beam's colour, and each head flashes white at one point of its own way (Flash when). Until then they can tremble, more and more.
    color, at = np.array([v['colorr'], v['colorg'], v['colorb']]), p.Ledflashat.eval()
    flash = p.Ledflash.eval() * np.exp(-((part - at) / np.where(part < at, .04, .14)) ** 2) * (part > 0) * (part < 1)
    tense = np.where(part < at, np.clip(part / max(at, 1e-3), 0, 1), 0)
    shake = 1 - p.Ledtremble.eval() * tense * (.5 + .5 * code.noise(look.op('progress')['progress'].eval() * p.Duration.eval() * 6, 41, i * 7.0))
    led = lambda much, rest: much * np.clip(color * rest * shake * (1 - flash) + flash, 0, 1)
    return 'tx ty tz r g b lr lg lb ar ag ab'.split(), np.vstack([v['radius'] * np.cos(a) + dx, v['height'] + dy * .5, -v['radius'] * np.sin(a) + dz, color, led(p.Ledbase.eval(), .7), led(p.Ledarms.eval(), .45)])
