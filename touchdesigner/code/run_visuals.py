# Visuals project. Execute DAT, "Frame Start" on.
def onFrameStart(frame):
    alive = mod('visuals_code').frame()
    if frame % 24 == 0:
        text = op('mirrors_status').text if alive else 'NO SIGNAL from the mirrors at %s. Showing the last picture.' % parent.Show.par.Address.eval()
        for name, part in zip(('status', 'note1', 'note2'), (text.split('\n----\n') + ['', ''])[:3]):      # status, and what each hand controls
            if op(name).text != part:
                op(name).text = part
