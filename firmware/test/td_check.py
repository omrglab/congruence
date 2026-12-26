"""Runs touchdesigner/lmp_execute.py with stand-ins for TouchDesigner's objects and decodes what it sends. Use TouchDesigner's own python.exe."""
import os, socket, struct, sys, types
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, "..", "tools")); import lmp, fnmatch
class Ch:
    def __init__(s, n, v): s.name, s.vals = n, v
    def eval(s): return s.vals[-1]
class Chop:
    rate = 1000
    def __init__(s, d): s.d = [Ch(k, v) for k, v in d.items()]; s.numSamples = len(s.d[0].vals)
    def __getitem__(s, n): return next((c for c in s.d if c.name == n), None)
    def chans(s, p): return [c for c in s.d if fnmatch.fnmatch(c.name, p)]
class Me:
    s = {}
    def fetch(self, k, d, search=False): return self.s.get(k, d)
    def store(self, k, v): self.s[k] = v
rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); rx.bind(("127.0.0.1", 0)); rx.settimeout(1); port = rx.getsockname()[1]
fake = types.SimpleNamespace(Sender=lambda a: lmp.Sender("127.0.0.1", port), STOP=lmp.STOP); g = dict(me=Me(), mod=lambda n: fake, absTime=types.SimpleNamespace(seconds=1.0))
exec(open(os.path.join(here, "..", "touchdesigner", "lmp_execute.py")).read(), g)
def go(d, n=1):
    g["op"] = lambda name: Chop(d); b = None
    for _ in range(n): g["absTime"].seconds += 0.001; g["onFrameEnd"](0); b = rx.recv(2048)
    return b
b = go({"pan1": [10], "tilt1": [5], "pan2": [20], "tilt2": [-5], "enable": [1]}, 5); assert b[18:20] == b"\x02\x04" and len(b) == 24 + 2 * 34 and struct.unpack_from("<HBB", b, 20) == (1000, 0, 0) and b[24:26] == b"\x01\x01"; assert abs(struct.unpack_from("<i", b, 60)[0] / lmp._TURN - 20) < 1e-4
b = go({"pan1": list(range(16)), "tilt1": [0] * 16}); assert b[19] == 16 and b[25] == 0
b = go({"x1": [100], "y1": [200], "z1": [300], "x2": [1], "y2": [2], "z2": [3]}); assert b[22] == 1 and struct.unpack_from("<iii", b, 26) == (10000, 20000, 30000)
g["onExit"](); assert rx.recv(2048)[3] == lmp.CTRL; print("ok   TouchDesigner callback: angles, time slices, 3D points, stop on exit (python %s)" % sys.version.split()[0])
