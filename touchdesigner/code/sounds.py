# Sound project. Listens to the mirrors project (Touch In "link") and plays along; the mirrors never wait for it.
# Every COMP in "sounds" belongs to the look of the same name. It holds: synth (Audio VST CHOP), script (DAT with play()), fader, out1.
# Each playing look's script gets the sliders and clocks that move its mirrors, once per frame. The show is mono.
import math
import numpy as np
SCALES = {'minorpent': (0, 3, 5, 7, 10), 'majorpent': (0, 2, 4, 7, 9), 'minor': (0, 2, 3, 5, 7, 8, 10), 'dorian': (0, 2, 3, 5, 7, 9, 10), 'lydian': (0, 2, 4, 6, 7, 9, 11)}
TAIL = 6                                                # s a synth keeps running after its look has gone, then it stops cooking
playing = {}
ready = set()                                           # sounds whose plugins have loaded since the project opened
link = {'beat': None, 'since': -9, 'cue': None, 'key': None, 'index': {}, 'data': {}, 'wrong': None}


class Values(dict):
    """par.Crunch, or par.get('Crunch', .5) when the look may not have that slider."""
    __getattr__ = dict.__getitem__


def listen(now):
    """The newest frame from the mirrors as {'show': {..}, look: {'level', 'par', 'clock', 'beam', 'ty'}}. False after 1 s of silence."""
    c = op('link')
    if not c.numChans:
        return False
    a = c.numpyArray()[:, -1]
    key = (c.numChans, c[0].name, c[-1].name, c[c.numChans // 2].name)
    if key != link['key']:                              # labels changed: work out once where everything is
        at = {}
        for i, ch in enumerate(c.chans()):
            w = ch.name.split(':')
            look = at.setdefault(w[0], {'par': {}, 'clock': {}, 'beam': [], 'ty': []})
            if len(w) == 3:
                look[w[1]][w[2]] = i
            elif w[0] != 'show' and w[1] != 'level':
                look[w[1].rstrip('0123456789')].append(i)
            else:
                look[w[1]] = i
        link['key'], link['index'] = key, at
    link['data'] = {k: {f: Values({n: float(a[i]) for n, i in x.items()}) if isinstance(x, dict) else a[x] if isinstance(x, list) else float(a[x]) for f, x in v.items()} for k, v in link['index'].items()}
    beat = link['data']['show']['beat']
    if beat != link['beat']:
        link['beat'], link['since'] = beat, now
    return now - link['since'] < 1


class Voice:
    """What a script gets to play with. Kept while its look is sounding."""

    def __init__(self, box, name='synth', fresh=False):
        self.box, self.synth, self.held, self.memory, self.parts, self.data = box, box.op(name), {}, {}, {}, {}
        if fresh:
            self.synth.panic()                          # nothing left ringing from before

    def part(self, name):
        """A second synth in the same sound COMP, played the same way."""
        if name not in self.parts:
            self.parts[name] = Voice(self.box, name, True)
        self.parts[name].data = self.data
        return self.parts[name]

    def quiet(self):
        for v in (self, *self.parts.values()):
            v.hold([])

    def note(self, degree, octave):
        """Step `degree` of the show's scale, in any direction, as a MIDI note. Everything stays in one key."""
        s = scale()
        n = 12 * (octave + 1 + int(self.data['par'].get('Octave', 0))) + int(link['data']['show']['Key']) + s[degree % len(s)] + 12 * (degree // len(s))
        return max(0, min(127, n))

    def hit(self, note, velocity, ms):
        self.synth.sendNoteOn(1, note, int(max(1, min(127, velocity))), noteOffDelay=ms, noteOffVelocity=0)

    def hold(self, notes, velocity=90):
        """Make exactly these notes sound: starts the new ones, then ends the others."""
        if not self.synth.numChans:                     # plugin still loading: a note sent now would be lost
            return
        for n in set(notes) - set(self.held):
            self.synth.sendNoteOn(1, n, velocity)
            self.held[n] = True
        for n in set(self.held) - set(notes):
            self.synth.sendNoteOff(1, n, 0)
            del self.held[n]

    def level(self, much):
        """Loudness of this synth on top of its own gain node: 0 to 1. For sounds that breathe."""
        g = self.box.op('gain_' + self.synth.name)
        if 'gain' not in self.memory:
            self.memory['gain'] = g.fetch('own', None, search=False, storeDefault=False)
            if self.memory['gain'] is None:             # the first time: remember what the node was set to
                self.memory['gain'] = g.par.gain.eval()
                g.store('own', self.memory['gain'])
        if abs(self.memory.get('level', -9) - much) > .004:
            self.memory['level'] = much
            g.par.gain = self.memory['gain'] * much

    def turn(self, **knobs):
        """Set knobs of the synth: turn(filtercutoff=.5). Only sent when they change."""
        for k, v in knobs.items():
            if abs(self.memory.get(k, -99) - v) > 1e-3:
                setattr(self.synth.par, 'vst' + k, v)
                self.memory[k] = v


def flash(v, par, name='Whiten'):
    """True once each time a hand jerks: the slider `name` jumps up past 0.4."""
    now, was = par.get(name, 0), v.memory.get('flash ' + name, 0)
    if now > .4 and not was:
        v.memory['flash ' + name] = 1
        return True
    if now < .15:
        v.memory['flash ' + name] = 0
    return False


def scale():
    return list(SCALES.values())[int(link['data']['show']['Scale'])]


def frame():
    """Once per frame, from run.py."""
    now, wrong = absTime.seconds, None
    alive = listen(now)
    show = link['data'].get('show', {})
    for box in op('sounds').children:
        if not box.isCOMP:
            continue
        d = link['data'].get(box.name)
        level = min(d['level'], 1) if d and alive and show['Sound'] else 0          # mirrors gone: everything fades out
        s = playing.get(box.name)
        if level > 0:
            if s is None or s['ends']:
                box.allowCooking = True
                s = playing[box.name] = {'voice': Voice(box, fresh=s is None), 'ends': None}
            s['voice'].data = d
            try:
                box.op('script').module.play(s['voice'], d['par'], d['clock'])
            except Exception as e:                      # one look's mistake must not silence the others
                wrong = '%s: %s: %s' % (box.name, type(e).__name__, e)
        elif s is None:
            if box.name not in ready:                   # just opened: awake until its plugins have loaded, so the first note is not lost
                box.allowCooking = True
                synths = box.findChildren(type=audiovstCHOP, depth=1)
                if all(q.numChans for q in synths):
                    ready.add(box.name)
                    for q in synths:
                        q.panic()
                    playing[box.name] = {'voice': Voice(box), 'ends': now + 1}
        elif s['ends'] is None:
            s['voice'].quiet()
            s['ends'] = now + TAIL
        elif now > s['ends']:
            box.allowCooking = False
            del playing[box.name]
        s = playing.get(box.name)
        if d and 'progress' in d['clock']:              # a transition: once up it stays up, and rings out over the look that follows
            if not s or not alive or not show['Sound']:
                level = 0
            elif s['ends'] is None:
                level = s['top'] = max(level, s.get('top', 0))
            else:
                level = s.get('top', 0) * max(0, (s['ends'] - now) / TAIL) ** 1.5
        f = box.op('fader')                             # equal power: no dip in the middle of a crossfade
        f.par.const0value = f.par.const1value = math.sin(level * math.pi / 2) * (d['par'].get('Volume', .8) * (.3 + .7 * d['par'].get('Beamlevel', 1)) if d else 0)      # beams dimmed by hand: softer, not silent
    # The mixer only takes sounds that are awake: a sleeping one still holds its last, old block of audio.
    awake = ' '.join(['silence'] + ['../sounds/%s/out1' % n for n in sorted(playing)])
    for k in 'LR':
        if op('mixer/looks_' + k).par.chops.eval() != awake:
            op('mixer/looks_' + k).par.chops = awake
    m = op('mixer')
    if show:
        m.op('master').par.const0value = m.op('master').par.const1value = show['Master']
        b = m.op('background')
        b.par.volume = show['Backgroundvolume'] * bool(parent.Show.par.Background.eval()) * bool(show['Sound']) * alive
        follow(b, show, now)
    link['wrong'] = wrong
    return alive


def follow(b, show, now):
    """In Timeline mode the background file keeps to the mirrors' timeline. It plays by itself and only jumps when it is off by more than 0.1 s
    (loop, scrub), because correcting it all the time would bend the pitch."""
    t = show['seconds']
    if t != link.get('t'):
        link['t'], link['moved'] = t, now
    run = not show['timeline'] or now - link.get('moved', now) < .15
    if b.par.play.eval() != run:
        b.par.play = run
        link['cue'] = None
    if not show['timeline']:
        link['cue'] = None
    elif run and (link.get('cue') is None or abs(link['cue'] + now - t) > .1):
        link['cue'] = t - now
        b.par.cuepoint = t
        b.par.cuepulse.pulse()
        link['jumps'] = link.get('jumps', 0) + 1


HEIGHT = 4.5                                            # m, where the point of intersection rests: there the tone is neutral


def intersection(v, par, c):
    """No melody: a low held chord that almost disappears while the point coasts. Speed brings it up and opens it, speeding up makes it crunch,
    and each surge lands one deep hit that rings out. Parts: "drone" = a low clean note that never changes, "impact" = the hit."""
    m, now = v.memory, absTime.seconds
    dt, m['when'] = now - m.get('when', now), now
    push, old = max(max(0, c.get('accel', 0)) / 1.5, .8 * par.get('Spread', 0)) * par.Crunch, m.get('push', 0)          # 1.5 m/s2 = full crunch at 1
    m['push'] = old + (min(push, 1) - old) * (1 - math.exp(-dt / (.05 if push > old else .35)))     # bites fast, lets go slowly
    go, push = min(c.get('speed', 0) / 2.5, 1) ** 1.5, m['push']
    v.hold([v.note(k, 2) for k in ((0, 3, 5) if len(scale()) == 5 else (0, 4, 7))], 80)
    v.turn(filtercutoff=min(.25 + .6 * par.Brightness * go + .3 * push + .3 * par.get('Hue', 0), .95), filterdrive=.9 * push, oscbitcrusher=1 - .6 * push,
           mastervolume=.06 + .36 * go + .1 * par.get('Whiten', 0) + .5 * par.get('Spread', 0), filterresonance=.2 + .5 * par.get('Hue', 0),
           osc2volume=.5 + .06 * (par.Centrey - HEIGHT))
    d = v.part('drone')
    d.hold([v.note(0, 2)] + ([v.note(3, 2)] if par.get('Hue', 0) > .3 else []) + ([v.note(5, 2)] if par.get('Hue', 0) > .6 else []), 70)     # another colour: a fuller drone, no tune
    d.turn(mastervolume=.6 * par.Drone)
    k = v.part('impact')
    k.turn(mastervolume=.8 * par.Impact)
    a = c.get('accel', 0)
    if flash(v, par):
        k.hit(k.note(0, 3), 100, 500)
    if a > 1.2 and m.get('armed', True):                 # one hit per surge: ready again once the point stops speeding up
        m['armed'] = False
        k.hit(k.note(0, 2), 110, 400)
    elif a < .1:
        m['armed'] = True


def regulus(v, par, c):
    """Solemn and slow, one wide chord. The waist of the shape opens and closes the filter; the lean detunes it; swing speed sets its own wobble.
    Hands: colour moves the chord to another step, height adds a voice on top, a small ring sounds thin, a jerk bends it out of tune."""
    root = round(par.get('Hue', 0) * 4)
    chord = [k + root for k in ((0, 3, 5, 7) if len(scale()) == 5 else (0, 4, 7, 9))] + ([10 + root] if par.Height > 7 else [])
    v.hold([v.note(k, 2) for k in chord], 70)
    waist = abs(math.cos(math.radians(c.get('twist', 0)) / 2))              # 1 = cylinder, 0 = all beams meet
    kick, white = par.get('Kick', 0) / 40, par.get('Whiten', 0)
    v.turn(filtercutoff=min(.18 + .55 * par.Brightness * (1 - waist) ** 1.5 * 2 + .3 * white + .35 * kick, .9), filterresonance=.15 + .3 * (1 - waist),
           mastervolume=.12 + .3 * (1 - waist) + .15 * kick, masterhighpass=.1 + .4 * max(0, 1 - par.Radiusx / 2.5),
           osc2finetune=min(.04 + min(par.Tilt, 60) / 60 * .2 + .35 * kick, 1), osc2volume=.75 if par.Both else .45,
           lfo1rate=max(.05, min(.05 + par.Swingspeed + 1.2 * (par.Tiltspeed - .05), .7)), lfo1amount=min(.08 + .6 * max(0, par.Tiltspeed - .05), .4))


def random_beams(v, par, c):
    """Every beam that lights up chirps its own note: round the ring = up the scale."""
    lit = v.data['beam'] > .5
    was = v.memory.get('lit')
    v.memory['lit'] = lit.copy()
    if was is None or len(was) != len(lit):
        return
    new = [i for i in range(len(lit)) if lit[i] and not was[i]]
    for i in new[:int(par.Atonce)]:              # many beams on one beat would only be noise
        up = float(v.data['ty'][i]) - par.Height
        v.hit(v.note(i % 15 + round(par.get('Hue', 0) * 5), 4), 75 + 25 * up / max(par.Rise, .1), par.Notelength * par.Width / 3.5)
        if par.get('Whiten', 0) > .3:            # white: every chirp doubled an octave higher
            v.hit(v.note(i % 15 + len(scale()) + round(par.get('Hue', 0) * 5), 4), 75 + 25 * up / max(par.Rise, .1), par.Notelength * par.Width / 3.5)
    # By hand: colour lifts the notes, a wide pattern lets them ring longer, fast mirrors leave more echo, white is a sharper chirp.
    v.turn(filtercontour=min(par.Chirp + .4 * par.get('Whiten', 0), 1), delaywet=max(.05, min(.25 + 1.2 * (par.Movespeed - .1), .6)))


# Transitions. Their clock "progress" runs from 0 to 1. Layers are Surge XT synths; how loud each is, is the gain on its "gain_" node.

def passed(v, c, marks):
    """Which of these moments of the progress were reached in this frame. Each counts once per run."""
    p, last = c['progress'], v.memory.get('progress')
    if last is None or p < last - .05:                  # just started, or played again
        last = -1 if p < .02 else p
    v.memory['progress'] = max(p, last)
    return [i for i, m in enumerate(marks) if last < m <= p]


def beam_marks(par, at):
    """When each beam is `at` (0 to 1) along its own way. More than 16 heads: 16 of them, spread round the ring, or it would only be noise."""
    n = max(1, min(16, int(link['data']['show'].get('Count', 8))))
    return [(at + 2 * par.Follow * i / n) / (1 + 2 * par.Follow) for i in range(n)]


def focus_to_outward(v, par, c):
    """All beams in one white point: a shimmer that holds its breath. They open: boom, gong, and a wide space that stays."""
    p = c['progress']
    v.hold([v.note(k, 3) for k in (0, 3, 5)] if p < .6 else [], 90)
    v.part('space').hold([v.note(0, 2), v.note(3, 2)] if p > .002 else [], 100)
    if passed(v, c, [.002]):
        v.part('boom').hit(v.note(0, 2), 120, 900)
        v.part('gong').hit(v.note(0, 3), 105, 3000)


def glass_burst(v, par, c):
    """A twisted knot under tension; then it breaks, and every beam that flies off is a shard of glass."""
    p = c['progress']
    v.part('knot').hold([v.note(0, 3), v.note(4, 3)] if p < .7 else [], 100)
    marks = beam_marks(par, .15)
    n = len(marks)
    for i in passed(v, c, marks + [.002, .5]):
        if i < n:
            v.hit(v.note((0, 7, 3, 9, 5, 11, 2, 8, 4, 10, 1, 7, 6, 12, 3, 9)[i], 4), (78 + 5 * (i % 4)) * min(1, 8 / n) ** .5, 260)
        else:
            v.part('debris').hit(v.note(0, 4), 95 if i == n else 70, 700)
            if i == n:
                v.part('boom').hit(v.note(0, 2), 115, 700)


def gather(v, par, c):
    """Air rises while the beams come in, each with a crystal ping. The last one lands: impact, drum and gong together."""
    p = c['progress']
    v.part('rise').hold([v.note(0, 3), v.note(3, 3)] if p < .885 else [], 110)
    v.part('cave').hold([v.note(0, 3)] if p < .885 else [], 90)
    marks = beam_marks(par, .75)
    n = len(marks)
    for i in passed(v, c, marks + [.885]):
        if i < n:
            v.hit(v.note((0, 3, 5, 8, 2, 5, 7, 10, 3, 6, 8, 11, 5, 8, 10, 12)[i], 3), (80 + 10 * i / n) * min(1, 8 / n) ** .7, 220)
        else:
            v.part('impact').hit(v.note(0, 3), 120, 900)
            v.part('drum').hit(v.note(0, 2), 120, 500)
            v.part('gong').hit(v.note(0, 3), 100, 3500)


def bud_open(v, par, c):
    """Expectant. A closed red bud, whispering, with a heart that beats faster and faster. It opens: one low beat, big bells, and a choir that stays."""
    p = c['progress']
    v.hold([v.note(0, 3), v.note(3, 3)] if p < .75 else [], 90)
    beats = [.002, .13, .24, .34, .43, .505, .57, .625, .67]
    v.part('choir').hold([v.note(k, 2) for k in (0, 3, 5)] if p > .45 else [], 100)
    for i in passed(v, c, beats + [.72]):
        if i < len(beats):
            v.part('heart').hit(v.note(0, 2), 72 + 4 * i, 180)
        else:
            v.part('heart').hit(v.note(0, 1), 120, 700)
            v.part('gong').hit(v.note(0, 3), 105, 3500)


def whirl(v, par, c):
    """Dizzy. A rotor starts up and wooden notes tumble round, faster and faster. All beams snap upright: one big drum, and wind chimes left swinging."""
    p = c['progress']
    v.part('air').hold([v.note(0, 2)] if p < .84 else [], 100)
    steps = [.06 + .76 * (k / 26) ** .7 for k in range(26)]
    for i in passed(v, c, steps + [.85]):
        if i < len(steps):
            v.hit(v.note((0, 3, 1, 4, 2, 5)[i % 6] + i // 6, 3), 60 + 2 * i, 160)
        else:
            v.part('impact').hit(v.note(0, 2), 120, 900)
            v.part('gong').hit(v.note(0, 4), 95, 2500)


def petals(v, par, c):
    """Tender. A glass voice breathes with the flower: louder and fuller as it opens. Each petal that passes rings a small bell.
    Hands: opening = louder, twist = bells lower or higher, height = more voices, colour = another chord, turning speed = more bells,
    a jerk = the petals shiver and the bells with them, or a white shower of bells."""
    m, wide, now = v.memory, c.get('open', .5), absTime.seconds
    root = round(par.get('Hue', 0) * 4)
    v.hold([v.note(k + root, 3) for k in (0, 3, 6, 8)[:2 + (par.Height > 5.2) + (par.Height > 5.7)]], 80)
    v.level(.35 + .65 * wide)
    a = v.part('air')
    a.hold([v.note(root, 2), v.note(5 + root, 2)], 80)
    a.level(.2 + .8 * wide ** 2)
    k, up = v.part('bell'), root + round(par.Swirl / 9)
    at = math.floor(c.get('turn', 0) * c.get('petals', 4) * 4)      # a petal's tip passes one of four points round the ring
    if m.get('at', at) != at:
        k.hit(k.note((0, 5, 3, 7, 2, 8, 4, 6)[at % 8] + up, 4), 70 + 12 * (at % 3 == 0), 1200)
    m['at'] = at
    shiver = par.get('Shiver', 0)
    if shiver > .15 and now > m.get('next', 0):
        m['next'], m['n'] = now + .16 - .09 * shiver, m.get('n', 0) + 1
        k.hit(k.note((5, 8, 6, 9, 7, 10)[m['n'] % 6] + up, 4), 45 + 40 * shiver, 150)
    if flash(v, par):
        for i in range(4):
            k.hit(k.note(3 * i + root, 4), 85, 900)


ROUNDS = ((0, 3, 5, 2, 4, 7, 3, 5, 1, 4, 6, 3, 5, 8, 4, 2), (0, 5, 4, 5, 2, 5, 4, 5, 1, 6, 4, 6, 3, 6, 4, 6),
          (7, 5, 3, 2, 6, 4, 2, 1, 5, 3, 2, 0, 4, 2, 1, 0), (0, 0, 5, 0, 3, 0, 7, 0, 1, 1, 6, 1, 4, 1, 8, 1))


def carousel(v, par, c):
    """Hypnotic. A music box at night: each step of the comets round the ring plays a note, over a dark held tone, with a tap of wood every half lap.
    Hands: running speed = tempo, lean right = higher, lean far = every note doubled, near = every other note left out, beams meeting = all on
    one note, colour = another tune, a jerk = the whole box at once, or a white chime on top."""
    m, n = v.memory, max(1, min(16, int(link['data']['show'].get('Count', 8))))
    run, d, k = c.get('run', 0), v.part('drone'), v.part('drum')
    d.hold([v.note(0, 2), v.note(3, 2)], 80)
    tune = ROUNDS[round(par.get('Hue', 0) * 3) % 4]
    wide, up = max(0, 1 + par.Cone), round(par.Leanx / 3)
    at, lap = math.floor(run * n), math.floor(run * 2)
    if m.get('at', at) != at and (par.Leany > -4 or at % 2 == 0):
        note = round(tune[at % 16] * wide) + up
        v.hit(v.note(note, 4), 92 if at % 4 == 0 else 72, 200)
        if par.Leany > 4:
            v.hit(v.note(note + len(scale()), 4), 60, 200)
    if m.get('lap', lap) != lap:
        k.hit(k.note(0, 3), 85, 300)
    m.update(at=at, lap=lap)
    if flash(v, par, 'Flash'):
        for i in (0, 3, 5, 7):
            v.hit(v.note(i + up, 3), 95, 900)
        k.hit(k.note(0, 2), 110, 500)
    if flash(v, par):
        for i in (5, 8, 10):
            v.hit(v.note(i + up, 5), 70, 900)
