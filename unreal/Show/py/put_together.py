"""Unreal surfaces (dimmed by the fog) + LED glow in the fog + beams = one linear picture, then the same developing as the stills. put_together.py UE.npy BEAMS.npy GLOW.npy OUT.png [EV]"""
import sys, numpy as np; from PIL import Image
sys.path[:0] = ["C:/Congruence/viz", "C:/Congruence/viz/luxcore"]; from develop import develop
u, b, G = (np.load(f) for f in sys.argv[1:4]); T = u / 1000 * b[..., 3:] + b[..., :3] + G[..., 0] * .212 + G[..., 1] * .393; np.save(sys.argv[4][:-4] + "_sum.npy", T.astype(np.float32))
Image.fromarray((develop(T.astype(np.float32), float(sys.argv[5]) if len(sys.argv) > 5 else 5.9, look="cover") * 255 + .5).astype(np.uint8)).save(sys.argv[4])
