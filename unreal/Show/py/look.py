"""Unreal picture (linear .npy, stage.py's units) above the still's own surface light, same exposure. look.py UE.npy LEDS.npy OUT.png [EV]"""
import sys, numpy as np; from PIL import Image; from concurrent.futures import ProcessPoolExecutor
sys.path[:0] = ["C:/Congruence/viz", "C:/Congruence/viz/luxcore"]
def small(a): return np.asarray(np.stack([np.asarray(Image.fromarray(a[..., k].astype(np.float32)).resize((960, 540), Image.BOX)) for k in range(3)], 2), np.float32)
def dev(q): from develop import develop; return (develop(q[0], q[1], look="cover") * 255 + .5).astype(np.uint8)
if __name__ == "__main__":
    EV = float(sys.argv[4]) if len(sys.argv) > 4 else 5.9; I = [small(np.load(sys.argv[1]) / 1000), small(np.nan_to_num(np.load(sys.argv[2])))]
    print("mean x1e-5, Unreal / still:", [(i.mean((0, 1)) * 1e5).round(1).tolist() for i in I], "median deck", [np.median(i[455:475, 380:480], (0, 1)).round(6).tolist() for i in I], "ring", [np.median(i[450:457, 600:690], (0, 1)).round(3).tolist() for i in I])
    with ProcessPoolExecutor(2) as P: Image.fromarray(np.concatenate(list(P.map(dev, [(i, EV) for i in I])))).save(sys.argv[3])
