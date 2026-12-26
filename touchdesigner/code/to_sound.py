# Mirrors project. Script CHOP: everything the sound needs from this frame, one sample per value. Shuffle CHOP then makes one channel per value,
# "names" labels them, and Touch Out sends them. Labels: show:Key, <look>:level, <look>:par:Crunch, <look>:clock:accel, <look>:beam0, <look>:ty0 ...
import numpy as np
state = {'names': None, 'n': 0, 'looks': {}}


def values():
    p, aim, clocks = parent.Show.par, mod('aim_code').state, mod('looks_code').clocks
    state['n'] += 1
    v = {'show:beat': state['n'] % 65536, 'show:seconds': parent.Show.time.seconds, 'show:timeline': p.Mode.eval() == 'timeline',
         'show:Count': p.Count.eval(), 'show:Sound': p.Sound.eval(), 'show:Key': p.Key.menuIndex, 'show:Scale': p.Scale.menuIndex, 'show:Master': p.Master.eval(), 'show:Backgroundvolume': p.Backgroundvolume.eval()}
    if state['n'] % 60 == 1:                            # a look that is not playing is only looked at now and then
        state['looks'] = {k.name: [k, [q for q in k.customPars if q.isNumber or q.isToggle], {}] for k in op('looks').children if k.isCOMP and k.op('out1') is not None}
    for i, (k, (look, pars, kept)) in enumerate(state['looks'].items()):
        v[k + ':level'] = level = aim['levels'].get(k, 0)
        if level or not kept or state['n'] % 60 == 2 + i:
            for q in pars:
                kept['%s:par:%s' % (k, q.name)] = q.eval()
            for a, b in mod('looks_code').steered.get(k, {}).items():      # what the hand has taken over
                kept['%s:par:%s' % (k, a)] = b
            for a, b in clocks.get(k, {}).items():
                if isinstance(b, (int, float)):
                    kept['%s:clock:%s' % (k, a)] = b
        v.update(kept)
    return v


def onCook(scriptOp):
    v, heads = values(), mod('aim_code').state['heads']
    key = (tuple(v), tuple((k, len(a)) for k, a in heads.items()))
    if key != state['names']:                           # only when a look, a slider or the number of heads comes or goes
        names = list(v)
        for k, a in heads.items():
            n = len(a) // 2
            names += ['%s:beam%d' % (k, i) for i in range(n)] + ['%s:ty%d' % (k, i) for i in range(n)]
        op('names').par.renameto = ' '.join(names)
        state['names'] = key
    mod('aim_math').write(scriptOp, ['v'], np.concatenate([list(v.values()), *heads.values()])[None])
