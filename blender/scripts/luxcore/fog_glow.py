"""The units' LED light scattered in the fog, integrated directly instead of by random sampling: no grain, so fine wisps stay visible (slide 1, 2026-12-25). Same physics as render_lux.py: single scattering,
real LED positions, colours and power, inverse square law, dimming along both ways, Henyey-Greenstein g = .65, same fog grid, haze and fog levels. Simplified: a unit shades its own light as two boxes, other units do not shade it, light scattered twice is left out, no lens blur.
blender -b --factory-startup -P fog_glow.py -- EXPDIR GRID_grid.npy GRID.json DEPTH.npy OUT.npy      env LUXCAM HAZE FOG LENS. Saves H x W x 3 x 2 (base rings, arm windows). Strength of each: SCALE_BASE, SCALE_ARM in finish_glow.py, fitted once against render_lux.py's own result"""
import sys, os, json, math, time, numpy as np, gpu
A = sys.argv[sys.argv.index("--") + 1:]; E, GF, BF, DF, OUT = A[:5]; t0 = time.time(); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import brightness
try: gpu.init()
except Exception as e: print("gpu.init:", e)
HAZE, FOG, LENS = (float(os.environ[k]) for k in ("HAZE", "FOG", "LENS")); C = json.loads(os.environ["LUXCAM"]); J = json.load(open(E + "/scene.json")); B = json.load(open(BF)); lo, hi = np.array(B[::2]), np.array(B[1::2])
g = np.load(GF); n = g.shape; T3 = lambda a, f: gpu.types.GPUTexture(a.shape[:3], format=f, data=gpu.types.Buffer("FLOAT", a.size, np.ascontiguousarray(a.transpose(2, 1, 0, *range(3, a.ndim)), np.float32).ravel()))
TD = T3(g.astype(np.float32), "R16F"); del g
# ---- light points: x y z, normal, power per steradian along the normal, unit index ----
G = {}; un = {}; box = {}
def world(I, fn): d = np.load(f"{E}/{fn}.npz"); M = np.array(I["M"]); return d["v"] @ M[:3, :3].T + M[:3, 3], d["t"]
key = lambda c: int(round((math.degrees(math.atan2(c[1], c[0])) + 90) / 22.5)) % 16
for I in J["inst"]:
    for fn, mn in I["parts"]:
        if I["obj"] in ("panel LED emitters 3535", "light ring (PETG translucent)", "yoke body (printed)", "base tub"):
            v, t = world(I, fn); k = key(v.mean(0)); G.setdefault((k, I["obj"]), []).append((v, t, I["led"], mn))
P = []
for k in range(16):
    v, t, led, mn = next(q for q in G[(k, "panel LED emitters 3535")] if "die" in q[3]); a = v[t]; c = a.mean(1); nn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); ar = np.linalg.norm(nn, axis=1) / 2; nn /= 2 * ar[:, None]; col = np.array(led)
    cen = np.concatenate([q[0] for q in G[(k, "yoke body (printed)")]]); u = np.array([math.cos(math.radians(-90 + 22.5 * k)), math.sin(math.radians(-90 + 22.5 * k))])
    side = (c[:, :2] - c[:, :2].mean(0)) @ np.linalg.svd(c[:, :2] - c[:, :2].mean(0), full_matrices=False)[2][0]
    ax = np.linalg.svd(c[:, :2] - c[:, :2].mean(0), full_matrices=False)[2][0]
    for s in (-1, 1):
        m = np.sign(side) == s; p2 = np.array([-ax[1], ax[0]]); q_ = c[m]; e = q_[:, :2] @ p2; yk = cen[:, :2] @ ax; X0 = (yk.max() if s > 0 else yk.min()) + s * .004       # the chips sit sideways in the arm's pocket; their light leaves through the window, spread evenly over it
        for zz in np.linspace(q_[:, 2].min(), q_[:, 2].max(), 6):
            for w in (.25, .75): P.append((*(ax * X0 + p2 * (e.min() + (e.max() - e.min()) * w)), zz, *(ax * s), 0, *(col * brightness.PANEL * 1e-5), k, 1))
    b = np.concatenate([q[0] for q in G[(k, "yoke body (printed)")]]); p2 = np.array([-ax[1], ax[0]]); e1, e2 = (b[:, :2] - c[:, :2].mean(0)) @ ax, (b[:, :2] - c[:, :2].mean(0)) @ p2; box[(k, 0)] = (*(c[:, :2].mean(0) + ax * (e1.min() + e1.max()) / 2 + p2 * (e2.min() + e2.max()) / 2), *ax, (e1.max() - e1.min()) / 2 - .004, (e2.max() - e2.min()) / 2 - .002, b[:, 2].min(), b[:, 2].max())
    r = np.concatenate([q[0] for q in G[(k, "light ring (PETG translucent)")]]); c0 = r[:, :2].mean(0); c0 = (r[:, :2].min(0) + r[:, :2].max(0)) / 2; d_ = r[:, :2] - c0; yaw = max(np.linspace(0, math.pi / 2, 91)[:-1], key=lambda y: -np.abs(d_ @ [math.cos(y), math.sin(y)]).max()); hw = np.abs(d_ @ [math.cos(yaw), math.sin(yaw)]).max(); zr = (r[:, 2].min() + r[:, 2].max()) / 2
    box[(k, 1)] = (*c0, math.cos(yaw), math.sin(yaw), hw - .002, hw - .002, .95, 1.105)
    for q in range(4):
        y = yaw + q * math.pi / 2; N_ = np.array([math.cos(y), math.sin(y)]); T_ = np.array([-N_[1], N_[0]])
        for w in np.linspace(-.8, .8, 5): P.append((*(c0 + N_ * (hw + .003) + T_ * hw * w), zr, *N_, 0, *(col * brightness.DIE * 1e-5), k, 0))
P = np.array(P, np.float32); NL = len(P); X = np.zeros((NL + 32, 3, 4), np.float32); X[:NL, 0, :3] = P[:, :3]; X[:NL, 0, 3] = P[:, 9]; X[:NL, 1, :3] = P[:, 3:6]; X[:NL, 1, 3] = P[:, 10]; X[:NL, 2, :3] = P[:, 6:9]
for k in range(16):
    for j in (0, 1): X[NL + 2 * k + j, :2] = np.array(box[(k, j)]).reshape(2, 4)
TL = gpu.types.GPUTexture((NL + 32, 3), format="RGBA32F", data=gpu.types.Buffer("FLOAT", X.size, X.transpose(1, 0, 2).copy().ravel())); print("lights", NL, round(time.time() - t0, 1), "s")
def shader(src, samplers, pcs, loc=(8, 8, 8), img="FLOAT_3D"):
    I = gpu.types.GPUShaderCreateInfo(); I.local_group_size(*loc)
    for i, (t, s) in enumerate(samplers): I.sampler(i, t, s)
    I.image(0, "RGBA32F", img, "img", qualifiers={"WRITE"}); [I.push_constant(a, b) for a, b in pcs]; I.compute_source(src); return gpu.shader.create_from_info(I)
HEAD = "vec3 lo = vec3(%f,%f,%f), ext = vec3(%f,%f,%f); const float HZ = %f, FG = %f; vec3 eye = vec3(%f,%f,%f);\nfloat sig(vec3 p){ vec3 q=(p-lo)/ext; if(any(lessThan(q,vec3(0)))||any(greaterThan(q,vec3(1)))) return HZ; return HZ+FG*textureLod(den,q,0.0).r; }\n" % (*lo, *(hi - lo), HAZE, FOG, *C["o"])
# ---- 1. light arriving at every 2 cm of the box, already turned towards the camera ----
CE = .02; m = np.ceil((hi - lo) / CE).astype(int); S1 = shader(HEAD + """
bool hit(vec3 a, vec3 b, int i){ vec4 u=texelFetch(lt,ivec2(i,0),0), w=texelFetch(lt,ivec2(i,1),0); vec2 X=u.zw, Y=vec2(-u.w,u.z); vec3 p=vec3(dot(a.xy-u.xy,X),dot(a.xy-u.xy,Y),a.z), q=vec3(dot(b.xy-u.xy,X),dot(b.xy-u.xy,Y),b.z), d=q-p;
  d += vec3(equal(d,vec3(0)))*1e-6; vec3 l=vec3(-w.x,-w.y,w.z), h=vec3(w.x,w.y,w.w), t0=(l-p)/d, t1=(h-p)/d, a0=min(t0,t1), a1=max(t0,t1); float n=max(max(a0.x,a0.y),max(a0.z,0.0)), f=min(min(a1.x,a1.y),min(a1.z,1.0)); return f>n+1e-4; }
void main(){ ivec3 id=ivec3(gl_GlobalInvocationID)+org; vec3 x=lo+(vec3(id)+.5)*CELL; vec3 v=normalize(eye-x); vec3 L=vec3(0);
  for(int i=0;i<nl;i++){ vec4 a=texelFetch(lt,ivec2(i,0),0), n=texelFetch(lt,ivec2(i,1),0); if (n.w!=kind) continue; vec3 d=x-a.xyz; float r2=dot(d,d); vec3 w=d/sqrt(r2); float c=dot(w,n.xyz); if(c<=0.0) continue;
    int k=nl+2*int(a.w+.5); if(hit(a.xyz,x,k)||hit(a.xyz,x,k+1)) continue;
    if(x.z<.95){ float h=(a.z-.95)/(a.z-x.z); float rr=length(mix(a.xy,x.xy,h)); if(rr>2.05&&rr<2.95) continue; }      // the platform shades what is below it
    float tau=0.0; for(int j=0;j<8;j++) tau+=sig(mix(a.xyz,x,(float(j)+.5)/8.0)); tau*=sqrt(r2)/8.0; float mu=dot(w,v);
    float ph=(1.0-GG*GG)/(12.5663706*pow(1.0+GG*GG-2.0*GG*mu,1.5)); L+=texelFetch(lt,ivec2(i,2),0).rgb*c/(r2+4e-4)*exp(-tau)*ph; }
  imageStore(img, ivec3(gl_GlobalInvocationID), vec4(L,1)); }""".replace("CELL", "%f" % CE).replace("GG", "0.65"), [("FLOAT_3D", "den"), ("FLOAT_2D", "lt")], [("IVEC3", "org"), ("INT", "nl"), ("FLOAT", "kind")])
S2 = shader(HEAD + """
void main(){ ivec2 px=ivec2(gl_GlobalInvocationID.xy)+org; vec2 s=(vec2(px)+.5)/res*2.0-1.0; vec3 d=normalize(fw+rt*s.x*tn-up*s.y*tn*res.y/res.x); float D=min(texelFetch(dep,px,0).r, 11.0); vec3 I=vec3(0); float T=exp(-HZ*0.0), z=LN, st=STEP; float j=fract(sin(dot(vec2(px),vec2(12.9898,78.233)))*43758.5453); z+=st*j;
  for(int i=0;i<4000&&z<D;i++,z+=st){ vec3 p=eye+d*z; float s=sig(p); vec3 q=(p-lo)/ext; float Ts=exp(-s*st); if(all(greaterThan(q,vec3(0)))&&all(lessThan(q,vec3(1)))) I+=T*(1.0-Ts)*textureLod(lum,q,0.0).rgb; T*=Ts; }
  imageStore(img, ivec2(gl_GlobalInvocationID.xy), vec4(I,T)); }""".replace("STEP", "0.006").replace("LN", "%f" % LENS), [("FLOAT_3D", "den"), ("FLOAT_3D", "lum"), ("FLOAT_2D", "dep")], [("IVEC2", "org"), ("VEC2", "res"), ("VEC3", "fw"), ("VEC3", "rt"), ("VEC3", "up"), ("FLOAT", "tn")], (8, 8, 1), "FLOAT_2D")
def rd(t, sh): b = t.read(); b.dimensions = int(np.prod(sh)); return np.array(b, np.float32).reshape(sh)
TD.filter_mode(True); TD.extend_mode("EXTEND"); dep = np.load(DF); H, W = dep.shape; dep = np.where(dep <= 0, 99, dep); TZ = gpu.types.GPUTexture((W, H), format="R32F", data=gpu.types.Buffer("FLOAT", W * H, dep.astype(np.float32).ravel()))
o, t = np.array(C["o"], float), np.array(C["t"], float); fw = t - o; fw /= np.linalg.norm(fw); rt = np.cross(fw, [0, 0, 1.]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); R = []
for kind in (0, 1):
    F = np.zeros((*m, 3), np.float32); BL = 64
    for i in range(0, m[0], BL):
        for j in range(0, m[1], BL):
            for l in range(0, m[2], BL):
                O = gpu.types.GPUTexture((BL,) * 3, format="RGBA32F"); S1.bind(); S1.uniform_sampler("den", TD); S1.uniform_sampler("lt", TL); S1.image("img", O); S1.uniform_int("org", (i, j, l)); S1.uniform_int("nl", NL); S1.uniform_float("kind", float(kind)); gpu.compute.dispatch(S1, BL // 8, BL // 8, BL // 8)
                b = rd(O, (BL, BL, BL, 4)).transpose(2, 1, 0, 3)[..., :3]; s = [min(BL, m[q] - a) for q, a in enumerate((i, j, l))]; F[i:i + s[0], j:j + s[1], l:l + s[2]] = b[:s[0], :s[1], :s[2]]
    TF = T3(np.concatenate([F, np.ones((*m, 1), np.float32)], 3), "RGBA16F"); TF.filter_mode(True); TF.extend_mode("EXTEND"); Q = np.zeros((H, W, 3), np.float32); BL = 256; print("light grid", kind, F.shape, round(time.time() - t0, 1), "s")
    for i in range(0, W, BL):
        for j in range(0, H, BL):
            O = gpu.types.GPUTexture((BL, BL), format="RGBA32F"); S2.bind(); S2.uniform_sampler("den", TD); S2.uniform_sampler("lum", TF); S2.uniform_sampler("dep", TZ); S2.image("img", O); S2.uniform_int("org", (i, j)); S2.uniform_float("res", (W, H)); [S2.uniform_float(a, tuple(b)) for a, b in (("fw", fw), ("rt", rt), ("up", up))]; S2.uniform_float("tn", 18 / C["f"])
            gpu.compute.dispatch(S2, BL // 8, BL // 8, 1); b = rd(O, (BL, BL, 4))[..., :3]; h, w = min(BL, H - j), min(BL, W - i); Q[j:j + h, i:i + w] = b[:h, :w]
    R.append(Q)
np.save(OUT, np.stack(R, 3)); print("GLOW", [r.mean().round(7) for r in R], "max", [r.max().round(4) for r in R], round(time.time() - t0, 1), "s")
