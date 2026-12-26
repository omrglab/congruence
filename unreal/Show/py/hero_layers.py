"""Hero video frames: Unreal's light and depth + LED glow in the fog + the beams of that frame -> linear .npy. blender -b --factory-startup -P hero_layers.py -- EXPDIR layout.json GRID state.json jobs.json
jobs.json: [{"ue": "FOLDER/NNNN", "f": video frame, "out": "FILE.npy", "cam": {...} or missing}]. env HAZE FOG WIND (m/s along x, y: the fog drifts). Uses glow_frames.py and beam_frames.py with the light, mirrors, beams and camera roll of each frame."""
import sys, os, json, math, time, re, numpy as np, bpy, gpu
E, LF, GR, SF, JF = sys.argv[sys.argv.index("--") + 1:][:5]; HD = os.path.dirname(os.path.abspath(__file__)); ST = json.load(open(SF)); FR = ST["frames"]; P0, L0 = np.array(ST["P"]), np.array(ST["L"]); JOBS = json.load(open(JF)); LAY = json.load(open(LF)); os.environ.setdefault("BEAM_W", ".1005"); os.environ.setdefault("LENS", ".5"); os.environ["LUXCAM"] = json.dumps(dict(o=[0, 0, 0], t=[0, 1, 0], f=24)); t0 = time.time()
ROLL = "rt = np.cross(fw, [0, 0, 1.]); rt /= np.linalg.norm(rt); %s = np.cross(rt, fw); _q = math.radians(C.get('roll') or 0); rt, %s = rt * math.cos(_q) + %s * math.sin(_q), %s * math.cos(_q) - rt * math.sin(_q)"
def use(f, a, sub):
    s = open(HD + "/" + f, encoding="utf-8").read()
    for x, y in sub: assert x in s, (f, x); s = s.replace(x, y)
    sys.argv = ["x", "--", *a]; G = {"__file__": "C:/Congruence/viz/luxcore/x.py"}; exec(compile(s, f, "exec"), G); return G
roll = lambda u: ("rt = np.cross(fw, [0, 0, 1.]); rt /= np.linalg.norm(rt); %s = np.cross(rt, fw)" % u, ROLL % (u, u, u, u))
GL = use("glow_frames.py", [E, GR + "_grid.npy", GR + ".json", "", ""], [roll("up"), ("CE = .04", "CE = .07"), ("0).r, 11.0)", "0).r, 24.0)"), ('"0.006"', '"0.015"')])
BE = use("beam_frames.py", [LF, GR + "_grid.npy", GR + ".json", "", ""], [roll("up_"), ("if(h<v.w*.8) continue;", "if(abs(h-v.w)>.07) continue;")])
import brightness
X0 = GL["X"].copy(); NL = GL["NL"]; PK = GL["P"]; Y0 = {}
for u in LAY["units"]:
    if "yoke body (printed)" in u["objs"]:
        for k in range(16): M = np.array(u["M"][k]); Y0[k] = math.degrees(math.atan2(-M[1][1], -M[0][1]))      # yaw in the export: the yoke's -Y looks where the mirror looks
def set_glow(F):
    X = X0.copy()
    for k in range(16):
        a = math.radians(F["pan"][k] - Y0[k]); R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); c = P0[k, :2]; m = np.where((PK[:, 9] == k) & (PK[:, 10] == 1))[0]
        X[m, 0, :2] = (X0[m, 0, :2] - c) @ R.T + c; X[m, 1, :2] = X0[m, 1, :2] @ R.T; X[m, 2, :3] = np.array(F["arms"][k]) * brightness.PANEL * 1e-5; X[(PK[:, 9] == k).nonzero()[0][PK[PK[:, 9] == k][:, 10] == 0], 2, :3] = np.array(F["base"][k]) * brightness.DIE * 1e-5
        b = X0[NL + 2 * k, 0]; X[NL + 2 * k, 0] = [*((b[:2] - c) @ R.T + c), *(R @ b[2:4])]
    GL["TL"] = gpu.types.GPUTexture((NL + 32, 3), format="RGBA32F", data=gpu.types.Buffer("FLOAT", X.size, np.ascontiguousarray(X.transpose(1, 0, 2), np.float32).ravel()))
g = GL["g"] if "g" in GL else np.load(GR + "_grid.npy").astype(np.float32); BE["B"]; NS = BE["NS"]; dens, HAZE, FOG, buf = BE["dens"], BE["HAZE"], BE["FOG"], BE["buf"]
def set_beams(F):
    B, T = [], []; W = float(os.environ["BEAM_W"]); f_ = (np.arange(NS) + .5) / NS; down = []
    for k in range(16):
        d = P0[k] - L0; l = np.linalg.norm(d); t = np.cumsum(HAZE + FOG * dens(L0 + d * f_[:, None])) * l / NS; down.append((l, t[-1])); B.append([*L0, 0, *(d / l), l, *(np.array(F["beam"][k]) * W), k]); T.append(t)
    for k in range(16):
        d = np.array(F["end"][k]) - P0[k]; l = np.linalg.norm(d); t = down[k][1] + np.cumsum(HAZE + FOG * dens(P0[k] + d * f_[:, None])) * l / NS; B.append([*P0[k], down[k][0], *(d / l), l, *(np.array(F["beam"][k]) * W * .9), k]); T.append(t)
    B = np.array(B, np.float32); BE["TB"] = gpu.types.GPUTexture((32, 3), format="RGBA32F", data=buf(B.reshape(32, 3, 4).transpose(1, 0, 2))); BE["TT"] = gpu.types.GPUTexture((NS, 32), format="R32F", data=buf(np.array(T, np.float32))); BE["TT"].filter_mode(False)
    X = np.zeros((16, 3, 4), np.float32)
    for k in range(16): n = np.array(F["n"][k]); h = math.radians(F["pan"][k]); x = np.array([math.sin(h), -math.cos(h), 0]) ; X[k] = [[*P0[k], .05], [*n, .05], [*x, 0]]
    BE["TM"] = gpu.types.GPUTexture((16, 3), format="RGBA32F", data=buf(X.transpose(1, 0, 2)))
def rd(p):
    i = bpy.data.images.load(p); i.colorspace_settings.name = "Non-Color"; w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); return a.reshape(h, w, 4)[::-1, :, :3]
print("LAYERS loading %.1f s" % (time.time() - t0)); T_ = np.zeros(3)
for q in JOBS:
    a = time.time(); F = FR[q["f"]]; c = dict(q.get("cam") or F["cam"]); c.setdefault("N", c.pop("n", None) or 1e4)
    if isinstance(c.get("focus"), (int, float)): o, t = np.array(c["o"], float), np.array(c["t"], float); c["focus"] = (o + (t - o) / np.linalg.norm(t - o) * c["focus"]).tolist()
    u = rd(q["ue"] + "_FinalImage.exr"); z = rd(q["ue"] + "_FinalImagedepth.exr")[..., 0].copy(); H, W = z.shape; k = 18 / c["f"]; x, y = np.meshgrid(((np.arange(W) + .5) / W * 2 - 1) * k, ((np.arange(H) + .5) / H * 2 - 1) * k * H / W); set_glow(F); set_beams(F); b = time.time()
    s = GL["glow"](c, z * np.sqrt(1 + x * x + y * y)); d = time.time(); r = BE["beams"](c, z); np.save(q["out"], (u * .001 * r[..., 3:] + r[..., :3] + s[0] * .212 + s[1] * .393).astype(np.float16)); T_ += [b - a, d - b, time.time() - d]
print("LAYERS", len(JOBS), "frames, seconds each: read %.2f glow %.2f beams %.2f" % tuple(T_ / len(JOBS)))
