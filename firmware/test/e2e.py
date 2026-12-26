"""Real UDP on this PC: python sender -> virtual heads -> telemetry. Run after building build/virtual_head.exe. About 45 s."""
import math, os, socket, struct, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, "..", "tools")); import lmp
fails = 0
def check(ok, text):
    global fails; fails += not ok; print("ok  " if ok else "FAIL", text, flush=True)
v = subprocess.Popen([os.path.join(here, "..", "build", "virtual_head.exe"), "8", "60"], stdout=subprocess.PIPE, text=True); print(v.stdout.readline().strip())
try:
    s = lmp.Sender("127.0.0.1"); s.discover(); time.sleep(0.3); r = s.receive(); check(sorted(x["unit"] for x in r) == list(range(1, 9)), "discover finds 8 heads")
    s.set(3, "delay_min_us", 700); time.sleep(0.2); r = s.receive(); check(len(r) == 1 and r[0]["value"] == 700 and r[0]["name"] == "delay_min_us", "set / read back a setting"); s.set(3, "delay_min_us", 0)
    s.get(1, lmp.KEYS[-1]); time.sleep(0.2); r = s.receive(); check(r and r[-1]["name"] == lmp.KEYS[-1], "setting names match the firmware")
    f = lambda t: 20 * math.sin(2 * math.pi * 0.7 * t)
    def run(label, hz, sec, send):
        s.receive(); s.ctrl(lmp.TELEM_HZ, 1, 500); t0 = time.perf_counter(); k = 0; tel = []; cost = 0; stall = 0
        while k < sec * hz:
            t = t0 + k / hz
            while time.perf_counter() < t:
                pass
            c = time.perf_counter(); stall = max(stall, c - t); send(t, k); cost += time.perf_counter() - c; k += 1
            tel += [(time.perf_counter(), x) for x in s.receive() if x["kind"] == "telemetry"]
        s.ctrl(lmp.TELEM_HZ, 1, 0); tail = tel[-700:]; off = min(a - x["t"] for a, x in tail); best = (9, 0)      # head clock -> our clock by the fastest reply
        for i in range(0, 700, 2):
            lag = i * 1e-4; e = sorted(abs(x["pan"] - f(x["t"] + off - lag)) for a, x in tail); best = min(best, (e[int(len(e) * .95)], lag))
        x = tail[-1][1]; print("     %s: latency %.1f ms, path error %.3f deg (95 %%), buffer %.1f ms, rate %d, lost %d, python %.0f us per packet, worst stall of this PC %.1f ms" % (label, best[1] * 1e3, best[0], x["buffer_ms"], x["rate"], x["lost"], cost / k * 1e6, stall * 1e3), flush=True); return best, x
    b, x = run("native 1000 Hz, 8 heads", 1000, 7, lambda t, k: s.angles([f(t)] * 8, [0.0] * 8, True, t=t)); check(b[1] < 0.03 and x["armed"] and x["rate"] > 950, "native 1000 Hz over real UDP")
    b, x = run("native 240 fps, 8 heads, fixed 8 ms buffer", 240, 6, lambda t, k: s.angles([f(t)] * 8, [0.0] * 8, True, t=t, delay_ms=8)); check(b[1] < 0.02 and b[0] < 0.05 and x["armed"], "design rate, 240 fps, over real UDP")
    b, x = run("native 60 fps, 16 samples each", 62.5, 7, lambda t, k: s.block([[f(t - (15 - i) / 1000) for i in range(16)]] * 8, [[0.0] * 16] * 8, 1000, True, t=t)); check(x["armed"] and b[0] < 0.3, "blocks of samples")
    s.cue([10 * i for i in range(8)], [5] * 8, 1.0, True); t = time.perf_counter()
    while time.perf_counter() < t + 1.1: s.keep(True); time.sleep(0.02)
    s.receive(); s.ctrl(lmp.TELEM_HZ, lmp.ALL, 20); time.sleep(0.12); d = {x["unit"]: x for x in s.receive() if x["kind"] == "telemetry"}; s.ctrl(lmp.TELEM_HZ, lmp.ALL, 0)
    check(len(d) == 8 and all(abs(d[u]["pan"] - 10 * (u - 1)) < 0.02 for u in d), "cue: 8 heads at 8 different angles")
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); time.sleep(1.3)
    def art(t, k):
        p = int((f(t) / 540 + .5) * 16777216).to_bytes(3, "big"); u.sendto(b"Art-Net\0\0\x50\0\x0e" + bytes([k % 255 + 1, 0, 0, 0, 2, 0]) + (p + b"\x80\0\0\x80\x80\0\xff" + b"\0" * 8 + b"\0" * 494), ("127.0.0.1", 6454))
    b, x = run("Art-Net 44 Hz", 44, 7, art); check(x["source"] == "Art-Net" and x["armed"] and b[0] < 0.4, "Art-Net over real UDP")
    time.sleep(1.2); s.ctrl(lmp.TELEM_HZ, 1, 20); time.sleep(0.2); x = s.receive()[-1]; check(not x["armed"], "sender stopped: interlock open (%s)" % ", ".join(x["why"]))
finally:
    v.kill()
print("\n%s" % ("FAIL" if fails else "ALL PASS")); sys.exit(fails)
