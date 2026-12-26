# Execute DAT, "Start", "Frame Start" and "Exit" on. First thing in every frame: works out the angles and sends them,
# before anything else. Sound and visuals are separate programs that listen in; nothing here waits for them.
COLUMNS = 'unit state laser why source rate_hz buffer_ms lost pan tilt volts'.split()
box = {'frame': 0, 'heads': {}}


def sender():
    p = parent.Show.par
    if box.get('address') != p.Address.eval():          # also closes the old socket
        if 'sender' in box:
            box['sender'].sock.close()
        box.update(sender=mod('lmp').Sender(p.Address.eval()), address=p.Address.eval(), heads={})
    return box['sender']


def full_speed():
    """Windows slows the timers of a program whose window is not in front. Not this one, please."""
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetProcessInformation.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
        k.SetProcessInformation(k.GetCurrentProcess(), 4, ctypes.byref((ctypes.c_ulong * 3)(1, 5, 0)), 12)     # power throttling: speed and timers, off
    except Exception as e:
        debug('full_speed:', e)


def onStart():
    full_speed()
    parent.Show.par.Laserenable = False                 # a project never opens with the laser asked for


def onFrameStart(frame):
    p = parent.Show.par
    op('aim').cook(force=True)
    box['frame'] += 1
    if p.Send.eval():
        talk(p)
    if box['frame'] % 48 == 0:
        table(absTime.seconds, op('aim').numSamples)
    op('sound_values').cook(force=True)                 # last: what the sound process needs from this frame


def talk(p):
    s, c, t = sender(), op('aim'), absTime.seconds
    n = box['frame']
    s.angles(c['pan'].vals, c['tilt'].vals, [v > 0.5 for v in c['on'].vals], t=mod('looks_code').show['now'], delay_ms=p.Delayms.eval())
    if n % 4 == 0:                                      # 60 times a second. Squared and a bit: an LED at half power looks far brighter than half
        v = (c.numpyArray()[-9:] ** 2.2 * 255 + .5).astype(int)
        s.leds([(i + 1, z, *v[3 * z:3 * z + 3, i]) for i in range(v.shape[1]) for z in range(3)])
    if n % 480 == 1:                                    # asked again regularly, so a restarted head comes back by itself
        s.ctrl(mod('lmp').TELEM_HZ, arg=5)
    for r in s.receive():
        if r['kind'] == 'telemetry':
            box['heads'][r['unit']] = (t, r)


def table(t, count):
    d = op('telemetry')
    d.clear()
    d.appendRow(COLUMNS)
    for u in range(1, count + 1):
        seen, r = box['heads'].get(u, (-9, None))
        if r is None or t - seen > 1.5:
            d.appendRow([u, 'no answer'] + [''] * (len(COLUMNS) - 2))
        else:
            d.appendRow([u, r['state'], 'ON' if r['armed'] else 'blocked', ' '.join(r['why']), r['source'], r['rate'], '%.1f' % r['buffer_ms'], r['lost'], '%.2f' % r['pan'], '%.2f' % r['tilt'], '%.1f' % r['volts']])
    alive = [r for seen, r in box['heads'].values() if t - seen <= 1.5 and r['unit'] <= count]
    fast = max(op('aim')['rate'].vals)
    low = [i + 1 for i, v in enumerate(op('aim')['elev'].vals) if v < parent.Show.par.Minelevation.eval()]
    op('status').text = '%d of %d heads answering, %d ready, laser on at %d\nLaser enable %s   %s   fastest mirror %d deg/s%s\nPlaying: %s' % (
        len(alive), count, sum(r['state'] == 'running' for r in alive), sum(r['armed'] for r in alive), 'ON' if parent.Show.par.Laserenable.eval() else 'off',
        parent.Show.par.Address.eval() if parent.Show.par.Send.eval() else 'NOT SENDING', fast, '   TOO FAST (limit 360)' if fast > 360 else '',
        ',  '.join('%s %d%%' % (k, round(v * 100)) for k, v in mod('aim_code').state['levels'].items()) or 'nothing') + hand() + (
        '\nLASER BLOCKED: beam too low at head ' + ', '.join(map(str, low[:8])) if low else '')
    text = '\n----\n'.join([op('status').text, *mod('looks_code').notes(mod('aim_code').state['levels'])])      # the last two: what each hand controls
    if op('screen_text').text != text:
        op('screen_text').text = text


def hand():
    code, on = mod('looks_code'), mod('aim_code').state['levels']
    return ''.join('\nHand %d, %s: %s' % (i + 1, k, ',  '.join('%s %.2f' % a for a in v.items())) for k, both in code.shown.items() if k in on for i, v in enumerate(both) if v)


def stop():
    """Stop all: heads hold, interlocks open and stay open until Laser enable goes off and on again."""
    parent.Show.par.Laserenable = False
    sender().ctrl(mod('lmp').STOP)


def onExit():
    if parent.Show.par.Send.eval():
        sender().ctrl(mod('lmp').STOP)


