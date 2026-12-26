"""Measurements for the first start of a head (FIRST_START.md). Laser off, interlock plug out: this never asks for the laser. Python 3.8+, no extra packages.

  python first_start.py run 1 --minutes 10      slow wave; counts dropouts and lost positions
  python first_start.py speed 1 --axis tilt     turns one axis faster and faster (30 to 360 deg/s) until it loses its place or reaches --top
  python first_start.py home 1 --times 10       homes again and again, 2 s still each time so the spot can be marked
Other address: --to 192.168.10.101 (one head) or 127.0.0.1 (virtual head). Ctrl+C stops; the head then holds still.
"""
import argparse, csv, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lmp


def wrap(a):
    return (a + 180) % 360 - 180


class Head:
    def __init__(self, to, unit, log):
        self.s, self.unit, self.last, self.at = lmp.Sender(to), unit, None, 0
        self.log = csv.writer(open(log, "a", newline="")) if log else None
        self.s.ctrl(lmp.TELEM_HZ, unit, 50)
        end = time.time() + 3
        while not self.poll():
            if time.time() > end:
                sys.exit("Head %d does not answer. Cable, address of this PC (192.168.10.x), unit number?" % unit)
            time.sleep(.01)

    def poll(self):
        """newest report, or None"""
        got = None
        for r in self.s.receive():
            if r["kind"] == "telemetry" and r["unit"] == self.unit:
                got = self.last = r
                self.at = time.time()
                if self.log:
                    self.log.writerow([time.strftime("%H:%M:%S"), r["state"], " ".join(r["why"])] + ["%.3f" % r[k] for k in ("pan", "pan_cmd", "tilt", "tilt_cmd", "volts")] + [r[k] for k in ("lost", "late", "link_bad", "tick_us")])
        return got

    def bad(self):
        return [w for w in self.last["why"] if w in ("lost-position", "driver", "pan-encoder", "tilt-encoder", "yoke-link", "not-homed")]

    def silent(self):
        return time.time() - self.at > 1

    def end(self):
        self.s.ctrl(lmp.TELEM_HZ, self.unit, 0)


def error(r):
    """tilt_cmd is where tilt should go, not where it should be by now: only compare it at rest. The head itself checks tilt all the time ("lost-position")."""
    return abs(wrap(r["pan"] - r["pan_cmd"])), abs(wrap(r["tilt"] - r["tilt_cmd"]))


def goto(h, pan, tilt, seconds):
    end = time.time() + seconds
    while time.time() < end:
        h.s.angles([pan], [tilt], False, [h.unit]); time.sleep(.01); h.poll()


def run(h, a):
    goto(h, 0, 0, 5); r0 = dict(h.last); t0 = time.perf_counter(); k = 0; worst = 0; tick = 0; events = []; before = set(h.bad()); low = 99
    while k < a.minutes * 60 * 240:
        t = k / 240; grow = min(1, t / 3)
        while time.perf_counter() < t0 + t:
            time.sleep(.0005)
        h.s.angles([grow * 40 * math.sin(2 * math.pi * .2 * t)], [grow * 25 * math.sin(2 * math.pi * .15 * t)], False, [h.unit], t=t0 + t); k += 1
        if h.poll():
            r = h.last; worst = max(worst, error(r)[0]); tick = max(tick, r["tick_us"]); low = min(low, r["volts"]); now = set(h.bad())
            for w in now - before:
                events.append((t, w)); print("%6.1f s  %s" % (t, w))
            before = now
        if h.silent():
            sys.exit("%.1f s: the head stopped answering" % t)
        if k % 7200 == 0:
            print("%4.1f min, %d events so far" % (t / 60, len(events)))
    r = h.last
    print("\nRan %.1f min.  Events: %d   (good: 0)" % (a.minutes, len(events)))
    print("Bad yoke-link frames: %d (counter runs 0-255 and starts over; good: 0)" % ((r["link_bad"] - r0["link_bad"]) % 256))
    print("Network packets lost %d, late %d" % (r["lost"] - r0["lost"], r["late"] - r0["late"]))
    print("Largest pan error %.3f deg (at 0.5 the head reports lost-position)" % worst)
    print("Longest control step %d us (must stay under 250)" % tick)
    print("Lowest supply voltage %.1f V" % low)


def speed(h, a):
    pan = a.axis == "pan"; good = 0
    for v in [x for x in (30, 60, 90, 120, 180, 240, 300, 360, 400, 450, 500, 540) if x <= a.top]:
        far = 0; p = first = None; t0 = time.time()
        while time.time() < t0 + 1 + a.seconds:
            h.s.spin(v if pan else 0, 0 if pan else v, False, h.unit); time.sleep(.01)
            if h.poll():
                r = h.last; q = r[a.axis]
                if p is not None and time.time() > t0 + 1:
                    first = first or tp; far += abs(wrap(q - p)); span = r["t"] - first
                p, tp = q, r["t"]
            if h.bad() or h.silent():
                break
        h.s.spin(0, 0, False, h.unit)
        if h.bad() or h.silent():
            print("%4d deg/s: LOST (%s). Highest speed that held: %d deg/s. Home the head before going on." % (v, ", ".join(h.bad()) or "no answer", good)); return
        real = far / span; print("%4d deg/s: held, measured about %.0f" % (v, real))
        if real < .97 * v:
            print("The head does not go faster: raise 'Top speed' on its page, then start again."); break
        good = v; time.sleep(.5)
        for _ in range(100):
            h.s.spin(0, 0, False, h.unit); time.sleep(.01)
    print("Highest speed that held: %d deg/s" % good)


def home(h, a):
    pan, tilt = h.last["pan"], h.last["tilt"]; print("Marks: pan %.2f, tilt %.2f" % (pan, tilt))
    for i in range(a.times):
        h.s.ctrl(lmp.HOME, h.unit); end = time.time() + 25; seen = False
        while time.time() < end:
            h.s.angles([pan], [tilt], False, [h.unit]); time.sleep(.01); h.poll(); st = h.last["state"]; seen |= st != "running"
            if st in ("FAULT", "UNCALIBRATED"):
                sys.exit("%d: %s" % (i + 1, st))
            if seen and st == "running" and max(error(h.last)) < .1 and abs(wrap(h.last["pan"] - pan)) < .1:
                break
        else:
            sys.exit("%d: not back after 25 s" % (i + 1))
        goto(h, pan, tilt, 2)
        print("%2d: back at pan %.3f, tilt %.3f. Mark the spot now." % (i + 1, h.last["pan"], h.last["tilt"]))


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("what", choices=["run", "speed", "home"]); p.add_argument("unit", type=int); p.add_argument("--to", default="192.168.10.255"); p.add_argument("--log", default="")
p.add_argument("--minutes", type=float, default=10); p.add_argument("--axis", choices=["pan", "tilt"], default="pan"); p.add_argument("--top", type=float, default=360); p.add_argument("--seconds", type=float, default=4); p.add_argument("--times", type=int, default=10)
a = p.parse_args(); h = Head(a.to, a.unit, a.log)
if h.last["state"] != "running" or h.last["yoke"] != "running":
    sys.exit("Head is %s, yoke is %s. Calibrate or home it first." % (h.last["state"], h.last["yoke"]))
if h.last["armed"]:
    sys.exit("The laser interlock is closed. Stop the show first.")
try:
    dict(run=run, speed=speed, home=home)[a.what](h, a)
except KeyboardInterrupt:
    print("stopped")
finally:
    h.end()
