"""Linear frames (.npy) -> PNG with the stills' developing. develop_frames.py FOLDER EV PROCESSES"""
import sys, os, glob, time, numpy as np; from PIL import Image; from concurrent.futures import ProcessPoolExecutor
os.environ["OMP_NUM_THREADS"] = "1"; sys.path[:0] = ["C:/Congruence/viz", "C:/Congruence/viz/luxcore"]
def one(q):
    import develop as d; develop = d.develop; d.clean = lambda a, tol=0: a          # nothing to denoise: these layers have no render grain
    f, ev = q; Image.fromarray((develop(np.load(f).astype(np.float32), ev, look="cover", seed=int(os.path.basename(f)[:-4]) + 1) * 255 + .5).astype(np.uint8)).save(f[:-4] + ".png", compress_level=1)
if __name__ == "__main__":
    F = [f for f in sorted(glob.glob(sys.argv[1] + "/*.npy")) if not os.path.exists(f[:-4] + ".png")]; t = time.time()
    with ProcessPoolExecutor(int(sys.argv[3])) as P: list(P.map(one, [(f, float(sys.argv[2])) for f in F]))
    print("developed", len(F), "%.2f s each" % ((time.time() - t) / max(len(F), 1)))
