"""Develops the hero video's linear frames. hero_dev.py SCRATCH TAG EV "frame:ev frame:ev" PROCESSES FRAMES...     HERO/TAG_FFFF.npy -> .png. Shot 4 gets the action camera's barrel distortion."""
import sys, os, numpy as np; os.environ["OMP_NUM_THREADS"] = "1"; sys.path[:0] = ["C:/Congruence/viz", "C:/Congruence/viz/luxcore"]
from PIL import Image; from concurrent.futures import ProcessPoolExecutor
def one(q):
    import develop as d; p, f, ev = q; d.clean = lambda a, tol=0: a; d.LENS["barrel"] = .05 if 480 <= f < 720 else .006; a = np.nan_to_num(np.load(p + ".npy").astype(np.float32)); im = d.develop(a, ev, look=os.environ.get("LOOK", "one colour"), seed=f + 1); Image.fromarray((im * 255 + .5).astype(np.uint8)).save(p + ".png", compress_level=2); return "%d light %s picture %.3f" % (f, a.mean((0, 1)).round(5), im.mean())
if __name__ == "__main__":
    S, T, EV, EVS, N = sys.argv[1:6]; E = dict(q.split(":") for q in EVS.split())
    with ProcessPoolExecutor(int(N)) as P: print("\n".join(P.map(one, [("%s/hero/%s_%04d" % (S, T, int(f)), int(f), float(E.get(f, EV))) for f in sys.argv[6:]])))
