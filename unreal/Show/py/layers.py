"""All frames of a clip: Unreal's light and depth + LED glow in the fog + beams -> developed PNGs. blender -b --factory-startup -P layers.py -- NAME_FOLDER cams.json layout.json GRID EXPDIR OUTFOLDER [FIRST STEP]     cams.json: one LUXCAM per frame. env HAZE FOG BEAM_W BEAMDIM LENS EV
Writes linear half-float frames (.npy); develop_frames.py makes the PNGs."""
import sys, os, json, time, numpy as np, bpy
A = sys.argv[sys.argv.index("--") + 1:]; D, CF, LF, GR, E, O = A[:6]; F0, ST = (int(x) for x in (A[6:8] or (0, 1))); H_ = os.path.dirname(os.path.abspath(__file__)); CS = json.load(open(CF)); os.makedirs(O, exist_ok=True); os.environ["LUXCAM"] = json.dumps(CS[0]); t0 = time.time()
def use(f, *a): sys.argv = ["x", "--", *a]; G = {"__file__": "C:/Congruence/viz/luxcore/x.py"}; exec(compile(open(H_ + "/" + f, encoding="utf-8").read(), f, "exec"), G); return G
gl = use("glow_frames.py", E, GR + "_grid.npy", GR + ".json", "", "")["glow"]; be = use("beam_frames.py", LF, GR + "_grid.npy", GR + ".json", "", "")["beams"]
def rd(p):
    i = bpy.data.images.load(p); i.colorspace_settings.name = "Non-Color"; w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); return a.reshape(h, w, 4)[::-1, :, :3]
print("LAYERS loading %.1f s" % (time.time() - t0)); T = np.zeros(4); n = 0
for f in range(F0, len(CS), ST):
    C = CS[f]; t = time.time(); u = rd(f"{D}/{f:04d}_FinalImage.exr"); z = rd(f"{D}/{f:04d}_FinalImagedepth.exr")[..., 0].copy(); H, W = z.shape; k = 18 / C["f"]; x, y = np.meshgrid(((np.arange(W) + .5) / W * 2 - 1) * k, ((np.arange(H) + .5) / H * 2 - 1) * k * H / W); a = time.time()
    g = gl(C, z * np.sqrt(1 + x * x + y * y)); b = time.time(); q = be(C, z); c = time.time(); np.save(f"{O}/{f:04d}.npy", (u * .001 * q[..., 3:] + q[..., :3] + g[0] * .212 + g[1] * .393).astype(np.float16)); T += [a - t, b - a, c - b, time.time() - c]; n += 1
print("LAYERS", n, "frames, seconds each: read %.2f glow %.2f beams %.2f save %.2f" % tuple(T / n))
