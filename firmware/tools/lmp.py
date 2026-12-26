"""Laser Mirror Protocol: sender and command line tool. Python 3.8+, no extra packages. The same file works as a Text DAT in TouchDesigner.

  python lmp.py discover                       list heads (default address 192.168.10.255, or --to 127.0.0.1 for virtual heads)
  python lmp.py get 3 | set 3 vmax 200 | save 3 | home 3 | cal-pan 3 | cal-tilt 3 | identify 3 | stop
  python lmp.py watch 3                        live telemetry
  python lmp.py wave --hz 240 --units 8        test pattern (laser flag off unless --enable)
"""
import math, os, socket, struct, sys, time

PORT = 7447
ALL = 255
MOTION, CUE, SPIN, LED, CTRL, SET, DISCOVER, KEEP, GET, TELEM, VALUE, INFO = 1, 2, 3, 4, 5, 6, 7, 8, 9, 0x81, 0x86, 0x87
HOME, STOP, IDENTIFY, SAVE, REBOOT, TELEM_HZ, CAL_PAN, CAL_TILT, DEFAULTS = range(1, 10)
RING, DRIVE, PASSIVE, ALL_ZONES = 0, 1, 2, 3
KEYS = ("unit ip_a ip_b ip_c ip_d mask_bits artnet_universe sacn_universe dmx_address dmx_mode pan_cal tilt_cal pan_offset tilt_offset pan_sign tilt_sign "
        "pan_enc_sign tilt_enc_sign vmax amax pan_hz tilt_hz zeta pan_box_ms tilt_box_ms pan_amps tilt_amps max_err cmd_timeout_ms delay_min_us "
        "head_x head_y head_z head_yaw head_pitch head_roll laser_x laser_y laser_z ring_leds").split()
WHY = "not-homed pan-encoder tilt-encoder yoke-link lost-position driver disabled no-command stopped".split()
STATES = "waiting energising homing running FAULT UNCALIBRATED".split()
_TURN = 16777216 / 360.0


def _i32(x):
    return (int(round(x)) + 0x80000000) % 0x100000000 - 0x80000000


class Sender:
    """One UDP packet carries every head. Times are seconds on any steady clock of yours; leave them out to use this computer's."""

    def __init__(self, address="192.168.10.255", port=PORT, repeat=3):
        self.to = (address, port)
        self.repeat = repeat            # earlier samples resent in each packet, so a lost packet costs nothing
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.sock.bind(("", 0))
        self.sock.setblocking(False)
        self.session = int.from_bytes(os.urandom(2), "little")
        self.seq = 0
        self.old = []

    def _send(self, kind, body, count, samples=1, t=None, delay_ms=0):
        if kind in (MOTION, CUE, SPIN, KEEP):      # only these count towards the heads' lost-packet number
            self.seq = (self.seq + 1) & 0xFFFF
        t = time.perf_counter() if t is None else t
        head = struct.pack("<2sBBHHQHBB", b"LM", 1, kind, self.session, self.seq, int(t * 1e6), int(delay_ms * 1000), count, samples)
        try:
            self.sock.sendto(head + body, self.to)
        except BlockingIOError:
            pass
        except OSError as e:            # cable out: keep the show running, the heads open their interlocks by themselves
            self.error = e

    def _motion(self, space, units, frame, enable, t, delay_ms):
        t = time.perf_counter() if t is None else t
        key = (space, tuple(units))
        if self.old and (self.old[0] != key or t <= self.old[1][-1][0]):
            self.old = []
        hist = (self.old[1] if self.old else [])[-self.repeat:] if self.repeat else []
        n = 8 if space == 0 else 12
        dt = 0
        if hist:                        # samples in one packet share one spacing: only repeat those that really are evenly spaced
            dt = int(round((t - hist[-1][0]) * 1e6))
            keep, last = [], t
            for h in reversed(hist):
                if not 0 < dt <= 65535 or abs((last - h[0]) * 1e6 - dt) > 0.02 * dt + 2:
                    break
                keep.insert(0, h)
                last = h[0]
            hist = keep
        while hist and 24 + len(units) * (2 + n * (len(hist) + 1)) > 1472:
            hist = hist[1:]
        rows = [h[1] for h in hist] + [frame]
        flags = enable if hasattr(enable, "__len__") else [enable] * len(units)
        body = [struct.pack("<HBB", dt if hist else 0, space, 0)]
        for i, u in enumerate(units):
            body.append(struct.pack("<BB", u, 1 if flags[i] else 0))
            body.extend(r[i] for r in rows)
        self._send(MOTION, b"".join(body), len(units), len(rows), t, delay_ms)
        self.old = (key, (hist + [(t, frame)]))

    def angles(self, pan, tilt, enable=False, units=None, t=None, delay_ms=0):
        """Degrees, one per head. enable = True lets the heads close their interlocks once they are in position."""
        units = units or range(1, len(pan) + 1)
        self._motion(0, units, [struct.pack("<ii", _i32(p * _TURN), _i32(q * _TURN)) for p, q in zip(pan, tilt)], enable, t, delay_ms)

    def points(self, xyz, enable=False, units=None, t=None, delay_ms=0):
        """Millimetres in the room, one (x, y, z) per head. The head works out its own mirror angles."""
        units = units or range(1, len(xyz) + 1)
        self._motion(1, units, [struct.pack("<iii", *(_i32(c * 100) for c in p)) for p in xyz], enable, t, delay_ms)

    def block(self, pan, tilt, rate, enable=False, units=None, t=None, delay_ms=0):
        """Several samples at once, e.g. one CHOP time slice: pan[head][sample]. t = time of the last sample."""
        units = units or range(1, len(pan) + 1)
        n = len(pan[0])
        body = struct.pack("<HBB", int(round(1e6 / rate)), 0, 0)
        for i, u in enumerate(units):
            body += struct.pack("<BB", u, 1 if enable else 0) + b"".join(struct.pack("<ii", _i32(p * _TURN), _i32(q * _TURN)) for p, q in zip(pan[i], tilt[i]))
        if len(body) > 1452 or n > 255:
            raise ValueError("too many samples for one packet: use a lower CHOP rate or fewer heads per call")
        self._send(MOTION, body, len(units), n, t, delay_ms)

    def cue(self, pan, tilt, seconds, enable=False, units=None):
        """Smooth move, all heads land at the same moment. Keep calling keep() while it runs."""
        units = units or range(1, len(pan) + 1)
        t = time.perf_counter()
        self._send(CUE, b"".join(struct.pack("<BBBBiiiQ", u, 1 if enable else 0, 0, 0, _i32(p * _TURN), _i32(q * _TURN), 0, int((t + seconds) * 1e6)) for u, p, q in zip(units, pan, tilt)), len(units), t=t)

    def spin(self, pan_rate, tilt_rate, enable=False, unit=ALL):
        self._send(SPIN, struct.pack("<BBHii", unit, 1 if enable else 0, 0, int(pan_rate * 1000), int(tilt_rate * 1000)), 1)

    def keep(self, enable=False, unit=ALL):
        self._send(KEEP, struct.pack("<BB", unit, 1 if enable else 0), 1)

    def leds(self, rows):
        """rows of (unit, zone, r, g, b), 0-255"""
        self._send(LED, b"".join(struct.pack("<BBBBB", *map(int, r)) for r in rows), len(rows))

    def ctrl(self, op, unit=ALL, arg=0):
        self._send(CTRL, struct.pack("<BBH", unit, op, arg), 1)

    def set(self, unit, name, value):
        self._send(SET, struct.pack("<BBd", unit, KEYS.index(name), value), 1)

    def get(self, unit, name):
        self._send(GET, struct.pack("<BB", unit, KEYS.index(name)), 1)

    def discover(self):
        self._send(DISCOVER, b"", 0)

    def receive(self):
        """All replies waiting now, as dicts. Never blocks."""
        out = []
        while True:
            try:
                d, a = self.sock.recvfrom(2048)
            except (BlockingIOError, ConnectionResetError):
                return out
            if len(d) < 20 or d[:3] != b"LM\x01":
                continue
            kind, t = d[3], struct.unpack_from("<Q", d, 8)[0] * 1e-6
            if kind == TELEM and len(d) == 68:
                v = struct.unpack_from("<BBBBIiiiiHHHHIIIBBH", d, 20)
                out.append(dict(kind="telemetry", t=t, unit=v[0], state=STATES[v[1] & 15], yoke=STATES[v[1] >> 4], source=("none", "web page", "Art-Net", "sACN", "native")[v[2]], armed=bool(v[3]),
                                why=[n for i, n in enumerate(WHY) if v[4] >> i & 1], pan_cmd=v[5] / _TURN, tilt_cmd=v[6] / _TURN, pan=v[7] / _TURN, tilt=v[8] / _TURN, buffer_ms=v[9] / 1000,
                                need_ms=v[10] / 1000, rate=v[11], volts=v[12] / 100, packets=v[13], lost=v[14], late=v[15], link_bad=v[16], tick_us=v[18]))
            elif kind == VALUE and len(d) == 50:
                u, k, x = struct.unpack_from("<BBd", d, 20)
                out.append(dict(kind="value", unit=u, name=d[30:50].split(b"\0")[0].decode(), value=x))
            elif kind == INFO and len(d) == 48:
                v = struct.unpack_from("<BBBB8s4s6sHHH", d, 20)
                out.append(dict(kind="head", unit=v[0], firmware="%d.%d" % v[1:3], hardware=v[3], uid=v[4].hex(), ip=".".join(map(str, v[5])), artnet=v[7], sacn=v[8], dmx=v[9]))


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command"); p.add_argument("args", nargs="*"); p.add_argument("--to", default="192.168.10.255"); p.add_argument("--hz", type=float, default=240)
    p.add_argument("--units", type=int, default=8); p.add_argument("--seconds", type=float, default=0); p.add_argument("--enable", action="store_true"); p.add_argument("--repeat", type=int, default=3)
    a = p.parse_args(); s = Sender(a.to, repeat=a.repeat); unit = int(a.args[0]) if a.args else ALL

    def replies(sec):
        end = time.time() + sec
        while time.time() < end:
            for r in s.receive():
                yield r
            time.sleep(0.01)
    if a.command == "discover":
        s.discover(); n = 0
        for r in replies(1):
            n += 1; print("unit {unit:3d}  {ip:15s}  firmware {firmware}  Art-Net {artnet}  sACN {sacn}  DMX {dmx}  id {uid}".format(**r))
        print(n, "heads")
    elif a.command == "get":
        for k in ([a.args[1]] if len(a.args) > 1 else KEYS):
            s.get(unit, k); time.sleep(0.002)
        for r in replies(0.5):
            print("unit %d  %s = %.6g" % (r["unit"], r["name"], r["value"]))
    elif a.command == "set":
        s.set(unit, a.args[1], float(a.args[2]))
        for r in replies(0.5):
            ok = abs(r["value"] - float(a.args[2])) < 1e-9; print("unit %d  %s = %.6g%s" % (r["unit"], r["name"], r["value"], "" if ok else "   REFUSED (out of range, or interlock closed)"))
    elif a.command in ("save", "home", "identify", "stop", "reboot", "defaults", "cal-pan", "cal-tilt"):
        s.ctrl({"save": SAVE, "home": HOME, "identify": IDENTIFY, "stop": STOP, "reboot": REBOOT, "defaults": DEFAULTS, "cal-pan": CAL_PAN, "cal-tilt": CAL_TILT}[a.command], unit); print("sent")
    elif a.command == "watch":
        s.ctrl(TELEM_HZ, unit, 5)
        try:
            for r in replies(a.seconds or 1e9):
                if r["kind"] == "telemetry":
                    print("unit {unit} {state} {source} {rate} Hz buffer {buffer_ms:.1f} ms  pan {pan:.3f} ({pan_cmd:.3f})  tilt {tilt:.3f} ({tilt_cmd:.3f})  {volts:.1f} V  lost {lost}  tick {tick_us} us  ".format(**r) + ("CLOSED" if r["armed"] else "open: " + ", ".join(r["why"])))
        finally:
            s.ctrl(TELEM_HZ, unit, 0)
    elif a.command == "wave":
        t0 = time.perf_counter(); k = 0
        while not a.seconds or k < a.seconds * a.hz:
            t = t0 + k / a.hz
            while time.perf_counter() < t:
                pass
            x = [k / a.hz - 0.15 * u for u in range(a.units)]
            s.angles([20 * math.sin(2 * math.pi * 0.5 * v) for v in x], [15 * math.sin(2 * math.pi * 0.35 * v) for v in x], a.enable, t=t); k += 1
    else:
        p.error("unknown command")


if __name__ == "__main__":
    main()
