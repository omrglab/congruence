"""Imitates the outgoing feed of mirrors.toe for tests: python fake_mirrors.py [port 10701] [heads 16] [seconds 60]. 240 updates/s, Touch Out format (see Source/Live/Link.h); status text on port + 2."""
import socket, struct, sys, time, threading, math
P, N, T = (int(a) for a in (sys.argv[1:] + ["10701", "16", "60"][len(sys.argv) - 1:])); t0 = time.time()
def serve(port, make, dt):
    l = socket.socket(); l.bind(("127.0.0.1", port)); l.listen(4); l.settimeout(T); 
    while time.time() - t0 < T:
        try: c, _ = l.accept()
        except OSError: return
        k = 0; t = time.perf_counter()
        try:
            while time.time() - t0 < T: c.sendall(make(k)); k += 1; t += dt; time.sleep(max(0, t - time.perf_counter()))
        except OSError: pass
def packet(k):
    s = k / 240; v = [k, N, 2.5, 1.235, 0, 0, 7, 9.5, 0, .8, 1, 1, .35, 0]
    w = [math.sin(2 * math.pi * (i + .5) / N) ** 2 for i in range(N)]; rows = [[20 * math.sin(s + i * 6.28 / N) for i in range(N)], [57 + 6 * math.sin(s * .7 + i * 12.57 / N) for i in range(N)], [0] * N, [.5 + .5 * math.sin(s * 3 + i) for i in range(N)]] + [[a + (b - a) * q for q in w] for a, b in ((0, 1), (.8, .35), (1, 0))] + [[.5 * (b + (a - b) * q) for q in w] for _ in range(3) for a, b in ((0, 1), (.8, .35), (1, 0))]
    v += [x for r in rows for x in r]; b = struct.pack("<IfIIff", 0xDDE53D38, k, k, 0, 1., k + 1) + struct.pack("<%df" % len(v), *v); return struct.pack("<IfIIIffI", 0xE4324DDC, k, k, 0, len(b), 240., k, 0) + b
def words(k): b = ("TEST FEED, not TouchDesigner\nLaser enable off\n").encode() + b"\0"; return struct.pack("<7I", 0xE4D3AB82, k, 1, 1, 1, 28, len(b)) + b
threading.Thread(target=serve, args=(P + 2, words, .2), daemon=True).start(); serve(P, packet, 1 / 240)
