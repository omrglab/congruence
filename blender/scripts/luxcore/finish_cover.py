"""Average the render chunks, denoise each light on its own, sum, develop as a photo, write the cover + crop previews.
python finish_cover.py COVERDIR OUTPREFIX [EV]"""
import sys, glob, numpy as np
from PIL import Image
D, OUT, EV = sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 8.15
V = "C:/Congruence/viz"; sys.path[:0] = [V, V + "/luxcore"]
import json, os; from develop import develop; from denoise import denoise; import speckle
CAM = json.loads(os.environ.get("LUXCAM", '{"o":[0.6,-12.2,1.75],"t":[0,0,3.7],"f":20}')); J = json.load(open(D + "/scene.json"))
aov = np.load(D + "/aov_1.npy"); tot = 0
las = 0
for p in ("beams", "cones", "leds", "wash", "screens"):
    f = sorted(glob.glob(f"{D}/{p}_*.npy"))
    if not f and p in ("cones", "screens"): continue
    m = sum(np.nan_to_num(np.load(x)).astype(np.float64) for x in f) / len(f)
    d = denoise(m.astype(np.float32), aov); print(p, len(f), "chunks, mean", m.mean().round(6), "after denoise", float(d.mean()).__round__(6))
    if p in ("beams", "cones"): las = las + d
    else: tot = tot + d
tot = tot + speckle.apply(las, J, CAM)[0]                                 # both lasers speckle together
if os.environ.get("MIRRORS"): import mirrors; tot = mirrors.add_reflections(tot, os.environ["EXPDIR"], os.environ["MIRRORS"])   # folder from render_mirrors.sh
np.save(os.environ.get("SUM", D + "/sum.npy"), tot); im = Image.fromarray((develop(tot, EV, look=os.environ.get("LOOK", "cover") or None) * 255 + .5).astype(np.uint8)); W, H = im.size
im.save(OUT + ".png"); im.save(OUT + ".jpg", quality=95, subsampling=0)
k = W / 820; im.crop((0, int(24 * k), W, int(336 * k))).resize((1640, 624), Image.LANCZOS).save(OUT + "_desktop-crop.jpg", quality=93)
im.crop((int(90 * k), 0, int(730 * k), H)).resize((1280, 720), Image.LANCZOS).save(OUT + "_phone-crop.jpg", quality=93)
