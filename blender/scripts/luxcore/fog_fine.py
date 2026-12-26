"""Fine fog layer: folded filaments, curls and clear gaps like smoke cut by a laser sheet.
Every grid point is traced BACKWARDS through a time-varying airflow to where its air came from; it is smoky if that air was smoky. Nothing is
diffused along the way, so the stretched and folded edges stay crisp (fog.py's particles were blurred to about 6 cm). Runs on the GPU.
blender -b --factory-startup -P fog_fine.py -- OUT.vdb [voxel_m] [seconds] [key=value ...]
Close-ups (slide 1, 2026-12-25): zoom=.45 makes the whole pattern that much smaller, tiny=.. adds eddies of about 8 cm, and x0 x1 y0 y1 z0 z1 (metres) limit the grid to a box, so the voxels can be small. The box is written to OUT.json; give render_lux.py FOGBOX="x0 x1 y0 y1 z0 z1" and FOGVOX.
low lowz lowh = dense near the deck, thin above; floor = even fog between the wisps, so beams do not break up. Old calls give the old fog (steps=110 zoom=1 tiny=0)."""
import sys, time, numpy as np, gpu, openvdb
A = sys.argv[sys.argv.index("--") + 1:]; OUT = A[0]; VOX = float(A[1]) if len(A) > 1 else .02; T = float(A[2]) if len(A) > 2 else 14; t0 = time.time()
P = dict(seed=5, big=.21, mid=.15, small=.055, fill=.50, edge=.10, swirl=.80, rise=.11, zoom=1, tiny=0, steps=110, x0=-4, x1=4, y0=-4, y1=4, z0=0, z1=6.8, rfade=3.9, low=1, lowz=1.35, lowh=.7, floor=0); P.update({k: float(v) for k, v in (a.split("=") for a in A[3:])})
try: gpu.init()
except Exception as e: print("gpu.init:", e)
R = np.random.default_rng(int(P["seed"])); LO, HI = np.array([P["x0"], P["y0"], P["z0"]]), np.array([P["x1"], P["y1"], P["z1"]]); BOXED = P["z0"] > 0; G = np.round((HI - LO) / VOX).astype(int); n = 64
f = [np.fft.fftfreq(n)[:, None, None], np.fft.fftfreq(n)[None, :, None], np.fft.rfftfreq(n)[None, None]]; k = np.sqrt(sum(a * a for a in f))
def tex(a): return gpu.types.GPUTexture((n, n, n), format="RGBA32F", data=gpu.types.Buffer("FLOAT", n ** 3 * 4, a.transpose(2, 1, 0, 3).astype(np.float32).ravel()))
def curl():      # tileable divergence-free field, rms 1 per component; alpha = plain smooth noise, rms 1
    B = [np.fft.rfftn(R.normal(size=(n, n, n))) * np.exp(-(k / .075) ** 2) * (k > .02) for _ in range(4)]; d = lambda a, i: np.fft.irfftn(2j * np.pi * f[i] * a, s=(n, n, n), axes=(0, 1, 2))
    V = np.stack([d(B[2], 1) - d(B[1], 2), d(B[0], 2) - d(B[2], 0), d(B[1], 0) - d(B[0], 1)], -1); s = np.fft.irfftn(B[3], s=(n, n, n), axes=(0, 1, 2)); return tex(np.concatenate([V / V.std(), (s / s.std())[..., None]], -1))
TA, TB = curl(), curl()
I = gpu.types.GPUShaderCreateInfo(); I.local_group_size(8, 8, 8); I.sampler(0, "FLOAT_3D", "ta"); I.sampler(1, "FLOAT_3D", "tb"); I.image(0, "R32F", "FLOAT_3D", "img", qualifiers={"WRITE"})
for t_, n_ in (("VEC3", "off"), ("FLOAT", "vox"), ("FLOAT", "T"), ("VEC4", "amp"), ("VEC4", "dye"), ("FLOAT", "swirl"), ("FLOAT", "tiny"), ("INT", "nst")): I.push_constant(t_, n_)
I.compute_source("""
vec4 nz(sampler3D s, vec3 p, float cell){ return textureLod(s, fract(p/(cell*64.0)), 0.0); }
// noise features are about 8 grid steps across: cell .16 -> 1.3 m eddies, .06 -> .5 m, .024 -> .2 m
vec3 vel(vec3 p, float t){
  float r = length(p.xy)+1e-4; vec2 e = p.xy/r; float c = cos(t*.22), s = sin(t*.22);
  vec3 v = vec3(-e.y, e.x, 0.0)*swirl*r/(r*r+.9)*smoothstep(0.0,.8,p.z);
  v.z += amp.w*exp(-r*r/3.0); v.xy -= e*amp.w*.25*r*exp(-r*r/6.0);
  v += amp.x*(c*nz(ta,p+vec3(0,0,-.05*t),.16).xyz + s*nz(tb,p,.16).xyz);
  c = cos(t*.45); s = sin(t*.45);
  v += amp.y*(c*nz(tb,p.yzx+3.1,.06).zxy + s*nz(ta,p.yzx+1.7,.06).zxy);
  c = cos(t*.9); s = sin(t*.9);
  v += amp.z*(c*nz(ta,p.zxy+5.3,.024).yzx + s*nz(tb,p.zxy+2.9,.024).yzx);
  if (tiny > 0.0) { c = cos(t*1.7); s = sin(t*1.7); v += tiny*(c*nz(tb,p.yxz+1.3,.010).yxz + s*nz(ta,p.yxz+6.1,.010).yxz); }
  return v; }
void main(){
  vec3 p0 = off + (vec3(gl_GlobalInvocationID)+.5)*vox; float sum = 0.0;
  for (int k=0;k<8;k++){
    vec3 p = p0 + (vec3(k&1,(k>>1)&1,(k>>2)&1)-.5)*.5*vox; float dt = T/float(nst), src = 0.0;
    for (int i=0;i<nst;i++){ float t = T-(float(i)+.5)*dt; vec3 m = p-.5*dt*vel(p,t); p -= dt*vel(m,t);
      p.z = max(p.z, .01);
      float a = float(i)*dt; vec3 q = (p-vec3(.12,-.08,.35))/vec3(.42,.42,.35); src = max(src, (1.0-smoothstep(.8,1.0,length(q)))*exp(-a/18.0)); }
    // air that was smoky long ago: big soft clouds with clean edges, thicker low and near the middle
    float r = length(p.xy)*dye.w; float s = nz(ta,p+9.0,.13).w + .45*nz(tb,p+4.0,.05).w; float bias = dye.z*(1.0-r/3.2) - .22*(p.z*dye.w-1.6);
    float old = smoothstep(-dye.y, dye.y, s + bias - (0.5-dye.x)*2.5);
    float tone = clamp(.62+.30*nz(tb,p+7.0,.09).w, .15, 1.3);
    sum += max(old*tone, src*1.25);
  }
  imageStore(img, ivec3(gl_GlobalInvocationID), vec4(sum/8.0)); }""")
S = gpu.shader.create_from_info(I); BL = 128; D = np.zeros(G, np.float32)
for T_ in (TA, TB):
    for a in ("filter_mode", "extend_mode"):
        try: getattr(T_, a)(True if a == "filter_mode" else "REPEAT")
        except Exception as e: print(a, e)
for i in range(0, G[0], BL):
    for j in range(0, G[1], BL):
        for l in range(0, G[2], BL):
            O = gpu.types.GPUTexture((BL, BL, BL), format="R32F"); S.bind(); S.uniform_sampler("ta", TA); S.uniform_sampler("tb", TB); S.image("img", O)
            S.uniform_float("off", tuple((LO + np.array([i, j, l]) * VOX) / P["zoom"])); S.uniform_float("vox", VOX / P["zoom"]); S.uniform_float("tiny", P["tiny"]); S.uniform_int("nst", int(P["steps"])); S.uniform_float("T", T); S.uniform_float("swirl", P["swirl"])
            S.uniform_float("amp", (P["big"], P["mid"], P["small"], P["rise"])); S.uniform_float("dye", (P["fill"], P["edge"], .9, P["zoom"])); gpu.compute.dispatch(S, BL // 8, BL // 8, BL // 8)
            b = O.read(); b.dimensions = BL ** 3; b = np.array(b, dtype=np.float32).reshape(BL, BL, BL).transpose(2, 1, 0); s_ = [min(BL, G[q] - o) for q, o in enumerate((i, j, l))]
            D[i:i + s_[0], j:j + s_[1], l:l + s_[2]] = b[:s_[0], :s_[1], :s_[2]]
c = [LO[q] + (np.arange(G[q]) + .5) * VOX for q in range(3)]; r = np.hypot(c[0][:, None], c[1][None]); sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
D *= (sm((P["rfade"] - r) / 1.5)[:, :, None] * sm((6.6 - c[2]) / 3.2)[None, None]).astype(np.float32)           # thins out away from the piece and towards the roof
if BOXED: D *= (sm((P["z1"] - c[2]) / .5) * 1.0)[None, None].astype(np.float32)
D += np.float32(P["floor"]) * (D * 0 + 1) if P["floor"] else 0
if P["low"] < 1: D *= (P["low"] + (1 - P["low"]) * sm((P["lowz"] + P["lowh"] - c[2]) / P["lowh"]))[None, None].astype(np.float32)      # fog lies low over the platform: full up to lowz, `low` of it above lowz + lowh
D[0, 0, 0] = D[-1, -1, -1] = .01                                          # keeps the file's bounding box = the whole grid (LuxCore scales to it)
import json; json.dump([float(v) for v in np.stack([LO, HI], 1).ravel()], open(OUT.replace(".vdb", ".json"), "w"))
if BOXED: np.save(OUT.replace(".vdb", "_grid.npy"), D.astype(np.float16)); np.save(OUT.replace(".vdb", "_cut.npy"), D[:, D.shape[1] // 4].astype(np.float16)); np.save(OUT.replace(".vdb", "_flat.npy"), D[:, :, int((1.25 - LO[2]) / VOX)].astype(np.float16))
g = openvdb.FloatGrid(); g.copyFromArray(D, tolerance=0.002); g.name = "density"; openvdb.write(OUT, grids=[g])
print("FOG", D.shape, "mean", D.mean(), "smoky share near the piece %.2f" % (D[(r < 2.5)][:, int((1.0 - LO[2]) / VOX):int((min(4, P["z1"]) - LO[2]) / VOX)] > .3).mean(), "max", D.max(), round(time.time() - t0, 1), "s")
# what the two laser cones will cut out of it, unrolled seen from the front
from math import pi
for nm, rad, sx in () if BOXED else (("L", 2.09, -.427), ("R", 2.91, .427)):
    ph = np.linspace(pi, 2 * pi, 900)[None]; h = np.linspace(6.2, .95, 760)[:, None]; k_ = (7.168 - h) / (7.168 - .95); X = sx * (1 - k_) + rad * k_ * np.cos(ph); Y = rad * k_ * np.sin(ph)
    ix = [np.clip(((a - LO[q]) / VOX).astype(int), 0, G[q] - 1) for q, a in enumerate((X, Y, np.broadcast_to(h, X.shape)))]; np.save(OUT.replace(".vdb", f"_{nm}.npy"), D[tuple(ix)])
