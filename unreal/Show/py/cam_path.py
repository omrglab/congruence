"""Test path: the drone of shot 7, 1 second: about 4 m from the ring at 2.6 m height, circling clockwise and rising, 24 mm. Used by Unreal and by layers.py (python cam_path.py N FPS OUT.json)."""
import math, json, sys
def path(t):
    a = math.radians(-118 - 36 * t); r = 6.6; return [r * math.cos(a), r * math.sin(a), 2.5 + .75 * t], [0, 0, 1.9 + .1 * t]
if __name__ == "__main__": n, f = int(sys.argv[1]), float(sys.argv[2]); json.dump([dict(o=path(i / f)[0], t=path(i / f)[1], f=24, N=8, focus=[0, -2.2, 1.3]) for i in range(n)], open(sys.argv[3], "w"))
