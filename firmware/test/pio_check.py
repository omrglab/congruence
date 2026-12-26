"""Runs the assembled PIO programs (hw/lm.pio.h) in a small emulator: pulse counts, spacing, idle level."""
import os, re, sys
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hw", "lm.pio.h")).read(); bad = 0
def prog(n): return [int(x, 16) for x in re.findall(r"0x([0-9a-f]{4}), //", re.search(n + r"_program_instructions\[\] = \{(.*?)\};", src, re.S)[1])]
def run(code, words, cycles, right=True, autopull=0, every=0):
    pc = x = y = osr = isr = cnt = 0; osr_n = 32; pin = 0; out = 0; log = []; fifo = list(words); c = 0
    while c < cycles:
        i = code[pc]; op = i >> 13; side = i >> 12 & 1; delay = i >> 8 & 15; a = i >> 5 & 7; b = i & 31; pc2 = (pc + 1) % len(code); stall = False
        if side != pin: pin = side; log.append((c, pin, out))
        if op == 0:
            j = {0: True, 1: x == 0, 2: x != 0, 3: y == 0, 4: y != 0}[a]
            if a == 2: x = (x - 1) & 0xFFFFFFFF
            if a == 4: y = (y - 1) & 0xFFFFFFFF
            if j: pc2 = b
        elif op == 4 and i & 0x80:                                      # pull block
            if fifo and c >= every * (len(words) - len(fifo)): osr = fifo.pop(0); osr_n = 0
            else: stall = True
        elif op == 3:                                                   # out
            if autopull and osr_n >= autopull:
                if fifo: osr = fifo.pop(0); osr_n = 0
                else: stall = True
            if not stall:
                n = b or 32
                if right: v = osr & ((1 << n) - 1); osr >>= n
                else: v = osr >> (32 - n); osr = (osr << n) & 0xFFFFFFFF
                osr_n += n
                if a == 0: out = v
                elif a == 1: x = v
                elif a == 6: isr = v
                else: raise SystemExit("out dest %d" % a)
        elif op == 5:                                                   # mov
            v = {0: 0, 1: x, 2: y, 6: isr, 7: osr}[b & 7]
            if a == 1: x = v
            elif a == 2: y = v
        else: raise SystemExit("op %d" % op)
        if stall: c += 1; continue
        c += 1 + delay; pc = pc2
    return log, pin
def check(ok, t):
    global bad; bad += not ok; print("ok  " if ok else "FAIL", t)
T = 9375                                                                # one tick at 37.5 MHz
for n in (1, -1, 2, 7, 53, -96, 96, 400):
    k = abs(n); w = int(n > 0) | k << 1 | (9200 // k - 10) << 11; log, pin = run(prog("step_dir"), [w] * 4, T * 5, every=T); up = [e for e in log if e[1]]; gaps = [b[0] - a[0] for a, b in zip(up, up[1:])]; hi = min(log[i + 1][0] - log[i][0] for i in range(0, len(log), 2))
    last = [e[0] for e in up if e[0] < T][-1]; check(len(up) == 4 * k and all(e[2] == (n > 0) for e in up) and pin == 0 and last < T - 20 and hi >= 8, "step_dir %4d per tick: %d pulses in 4 ticks, high %.0f ns, spacing %s..%s us" % (n, len(up), hi / .0375, *("%.2f" % (f(gaps) / 37.5) for f in (min, max))))
log, pin = run(prog("pump"), [9] * 3, 5000); up = [e[0] for e in log if e[1]]; check(len(up) == 30 and pin == 0 and log[-1][0] < 1100, "pump: 3 words = %d cycles at %.1f kHz, then low %.0f us after the last word would have been due" % (len(up), 1280 / (up[1] - up[0]), 0))
log, pin = run(prog("ws2812"), [0xA5000100], 400, right=False, autopull=24); hi = [log[i + 1][0] - log[i][0] for i in range(0, 48, 2)]; bits = "".join("1" if h > 5 else "0" for h in hi); check(bits == format(0xA50001, "024b") and pin == 0 and set(hi) == {3, 7}, "ws2812: 24 bits right, high 375 / 875 ns")
print("ALL PASS" if not bad else "FAIL"); sys.exit(bad)
