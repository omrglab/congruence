# Sound project. Execute DAT, "Frame Start" on.
box = {}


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


def onFrameStart(frame):
    if not box:
        box['set'] = True
        full_speed()
    alive = mod('sounds_code').frame()
    if frame % 30 == 0:
        k = mod('sounds_code').link
        op('status').text = 'SOUND\n%s %s\nPlaying: %s%s' % (
            'Following the mirrors at' if alive else 'NO SIGNAL from the mirrors at', parent.Show.par.Address.eval(),
            ',  '.join('%s %d%%' % (n, round(v['level'] * 100)) for n, v in k['data'].items() if v.get('level', 0) > 0) if alive else 'nothing',
            '\nSOUND ERROR: ' + k['wrong'] if k['wrong'] else '')
