# Visuals project. Listens to the mirrors project (Touch In "link") and draws. The mirrors never wait for it.
# "link" = 14 layout values, then pan, tilt, on, beam, colour (r g b) and the colours of base ring, drive arm and passive arm of every head, one channel each. "aim" (Script CHOP) turns the angles into beams.
import numpy as np
NAMES = 'dx dy dz len r g b one lr lg lb ar ag ab pr pg pb turn yaw'.split()
LAYOUT = 'Count Ringradius Mirrorheight Projectorx Projectory Projectorz Ceiling Colorar Colorag Colorab Colorbr Colorbg Colorbb'.split()
state = {'beat': None, 'since': -9, 'angles': np.zeros((16, 1))}


def hand():
    """Two pads and two sliders in the window play two hands. Touching one puts its hand there; "Let go" takes it away."""
    q, values = op('hand_values').par, []
    for ui in (parent.Show.parent().op('hand'), parent.Show.parent().op('hand2')):
        h = state.setdefault(ui.name, {'on': 0, 'at': None})
        pad, height = ui.op('pad').panel, ui.op('height').panel
        at = (pad.u.val, pad.v.val, height.v.val)
        if h['at'] is not None and at != h['at'] or pad.lselect.val or height.lselect.val:
            h['on'] = 1
        h['at'] = at
        if ui.op('letgo').panel.lselect.val:
            h['on'] = 0
        values += [*at, h['on']]
        k = ui.op('lit').par
        if k.const0value.eval() != h['on']:
            k.const0value = h['on']
    for i, v in enumerate([*values, absTime.frame % 65536]):
        setattr(q, 'const%dvalue' % i, v)


def frame():
    hand()
    c, now, p = op('link'), absTime.seconds, parent.Show.par
    if c.numChans:
        a = c.numpyArray()[:, -1]
        n = int(a[1])
        if a.shape == (14 + 16 * n,):                    # else: the number of heads is just changing
            if a[0] != state['beat']:
                state.update(beat=a[0], since=now)
            for k, v in zip(LAYOUT, a[1:14]):
                q = getattr(p, k)
                if abs(q.eval() - float(v)) > 1e-6:
                    q.val = int(v) if k == 'Count' else float(v)
            state['angles'] = a[14:].reshape(16, n).astype(np.float64)
            op('aim').cook(force=True)
    return now - state['since'] < 1


def onCook(scriptOp):
    lay, m = op('layout').numpyArray().astype(np.float64), mod('aim_math')
    pan, tilt, on, light = state['angles'][:4]
    if lay.shape[1] != len(pan):
        return
    d = m.beam(lay[3], lay[4:7], pan, tilt)
    d[0] = np.where(np.hypot(d[0], d[1]) < 2e-3, 2e-3, d[0])      # an exactly vertical beam would be drawn in any direction
    reach = np.clip((parent.Show.par.Ceiling.eval() - lay[2]) / np.maximum(d[2], .02), 0, 25)
    m.write(scriptOp, NAMES, np.vstack([d[0], d[2], -d[1], reach, state['angles'][4:7] * np.maximum(light, .04), np.ones(len(pan)), state['angles'][7:], lay[3] + pan, lay[3]]))
