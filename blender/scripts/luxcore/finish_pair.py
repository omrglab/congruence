"""Develop one picture of the targeting pair, same fixed exposure and look for both. python finish_pair.py WORKDIR OUT.png [EV]   (needs LUXCAM)"""
import sys, os, json, glob, numpy as np
from PIL import Image
V = "C:/Congruence/viz"; sys.path[:0] = [V, V + "/luxcore"]
from develop import develop; from denoise import denoise; import speckle
D, OUT, EV = sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else float(os.environ.get("EV", 7.15))
CAM = json.loads(os.environ["LUXCAM"]); aov = np.load(D + "/aov_1.npy"); P = {}
GROUPS = ("beams", "leds", "wash", "screens")[:3 if os.environ.get("SCREENS") == "0" else 4]          # SCREENS=0: show table monitors switched off
for p in GROUPS:
    f = sorted(glob.glob(f"{D}/{p}_*.npy")); m = sum(np.nan_to_num(np.load(x)).astype(np.float64) for x in f) / len(f); P[p] = denoise(m.astype(np.float32), aov); print(p, len(f), "mean", m.mean().round(6))
tot = sum(P[k] for k in GROUPS if k != "beams") + speckle.apply(P["beams"], json.load(open(D + "/scene.json")), CAM)[0]
if os.path.exists(D + "/chips_1.npy"): tot = tot + np.nan_to_num(np.load(D + "/chips_1.npy"))      # bare LED chips behind the clear arm windows, which the leds pass cannot show
if os.environ.get("GLOW"):                                                    # LED light in the fog from fog_glow.py (any whole multiple of the size); strengths fitted against render_lux.py (2026-12-25: correlation .81 on 543 blocks of 30 px)
    G = np.load(os.environ["GLOW"]); n = G.shape[0] // tot.shape[0]; G = G[..., 0] * .212 + G[..., 1] * .393; tot = tot + G.reshape(tot.shape[0], n, tot.shape[1], n, 3).mean((1, 3))
if os.environ.get("MIRRORS"): os.environ["SIZE"] = "%d %d" % tot.shape[1::-1]; import mirrors; tot = mirrors.add_reflections(tot, os.environ["EXPDIR"], os.environ["MIRRORS"])   # folder from render_mirrors.sh, same LUXCAM and SIZE
np.save(D + "/sum.npy", tot); Image.fromarray((develop(tot, EV, look=os.environ.get("LOOK", "cover")) * 255 + .5).astype(np.uint8)).save(OUT)
