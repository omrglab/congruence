"""The 32 laser beams in the fog as their own layer, calculated per pixel on the graphics card. No grain, no glowing geometry: Gaussian beam of real width and power x fog density at that spot x scattering towards the camera (same numbers as luxcore/render_lux.py: 2.5 mm + 0.6 mrad, g = .65, mirror .9), dimmed along the beam and along the view.
Lens blur widens each beam by its circle of confusion. A pixel that shows a mirror follows the reflected ray, so the beams appear in the mirrors exactly.
blender -b --factory-startup -P beams.py -- layout.json GRID_grid.npy GRID.json DEPTH.npy OUT.npy     env LUXCAM HAZE FOG BEAM_W BEAMDIM. DEPTH = distance along the view axis in m (H x W). OUT: H x W x 4, the last one = how much of the surfaces' light gets through the fog"""
import sys, os, json, math, time, numpy as np, gpu
A = sys.argv[sys.argv.index("--") + 1:]; LF, GF, BF, DF, OUT = A[:5]; t0 = time.time()
try: gpu.init()
except Exception as e: print("gpu.init:", e)
HAZE, FOG, BW = (float(os.environ[k]) for k in ("HAZE", "FOG", "BEAM_W")); DIM = json.loads(os.environ.get("BEAMDIM", "{}")); C = json.loads(os.environ["LUXCAM"]); J = json.load(open(LF)); b = json.load(open(BF)); lo, hi = np.array(b[::2]), np.array(b[1::2])
g = np.load(GF).astype(np.float32); n = np.array(g.shape); buf = lambda a: gpu.types.Buffer("FLOAT", a.size, np.ascontiguousarray(a, np.float32).ravel()); TD = gpu.types.GPUTexture(tuple(int(i) for i in n), format="R16F", data=buf(g.transpose(2, 1, 0))); TD.filter_mode(True)
def dens(p): q = ((p - lo) / (hi - lo) * n - .5).round().astype(int); ok = ((q >= 0) & (q < n)).all(1); r = np.zeros(len(p)); r[ok] = g[tuple(q[ok].T)]; return r
B = []; NS = 512; TAU = np.zeros((32, NS), np.float32); hits = {}
key = lambda p: int(round((math.degrees(math.atan2(p[1], p[0])) + 90) / 22.5)) % 16
for q in sorted(J["beams"], key=lambda q: q["w1"] > q["w0"]):                 # first the beams down to the mirrors, then the reflected ones
    M = np.array(q["M"]); e0, e1 = M[:3, 3], (M @ [0, 0, 1, 1])[:3]; up = q["w1"] > q["w0"]; a, z, k = (e0, e1, key(e0)) if up else (e1, e0, key(e0)); L = np.linalg.norm(z - a); s0, t00 = hits.get(k, (0, 0)) if up else (0, 0)
    P = a + (z - a) * ((np.arange(NS) + .5) / NS)[:, None]; tau = t00 + np.cumsum(HAZE + FOG * dens(P)) * L / NS; TAU[len(B)] = tau; hits.setdefault(k, (L, tau[-1])) if not up else None
    B.append([*a, s0, *((z - a) / L), L, *(np.array(q["col"]) * BW * float(DIM.get(str(k), 1)) * (.9 if up else 1)), k])
B = np.array(B, np.float32); NB = len(B); TB = gpu.types.GPUTexture((NB, 3), format="RGBA32F", data=buf(B.reshape(NB, 3, 4).transpose(1, 0, 2))); TT = gpu.types.GPUTexture((NS, NB), format="R32F", data=buf(TAU)); TT.filter_mode(False)
u = next(u for u in J["units"] if "mirror glass" in u["objs"]); MM = np.array(u["M"], np.float32); mz = dict(axis=1, half=[.05, .05], off=0.0, sign=-1)      # local frame of the mirror head: normal axis, half size, distance from the tilt axis
ax = mz["axis"]; e1, e2 = [i for i in range(3) if i != ax]; X = np.zeros((16, 3, 4), np.float32); X[:, 0, :3] = MM[:, :3, 3] + MM[:, :3, ax] * mz["off"] * mz.get("sign", 1); X[:, 1, :3] = MM[:, :3, ax] * mz.get("sign", 1); X[:, 2, :3] = MM[:, :3, e1]; X[:, 0, 3], X[:, 1, 3] = mz["half"]
TM = gpu.types.GPUTexture((16, 3), format="RGBA32F", data=buf(X.transpose(1, 0, 2)))
o, t = np.array(C["o"], float), np.array(C["t"], float); fw = t - o; fw /= np.linalg.norm(fw); rt = np.cross(fw, [0, 0, 1.]); rt /= np.linalg.norm(rt); up_ = np.cross(rt, fw); zf = float(np.dot(np.array(C.get("focus", t)) - o, fw)); AP = C["f"] / 1000 / C.get("N", 1e4) / 2
src = """
float sig(vec3 p){ vec3 q=(p-LO)/EXT; if(any(lessThan(q,vec3(0)))||any(greaterThan(q,vec3(1)))) return HZ; return HZ+FG*textureLod(den,q,0.0).r; }
vec3 beams(vec3 e, vec3 d, float maxd, float len0, float T0, float px, int skip){ vec3 S=vec3(0);
  for(int i=0;i<NB;i++){ vec4 a=texelFetch(tb,ivec2(i,0),0), v=texelFetch(tb,ivec2(i,1),0), c=texelFetch(tb,ivec2(i,2),0); float m=dot(d,v.xyz), si2=1.0-m*m; if(si2<1e-7) continue; vec3 r=e-a.xyz; float dr=dot(d,r), vr=dot(v.xyz,r);
    float s=(m*vr-dr)/si2, h=(vr-m*dr)/si2; if(s<=(skip<0?0.02:1e-4)||h<0.0||h>v.w||s>maxd) continue; vec3 p=e+d*s, q=a.xyz+v.xyz*h; float D=length(p-q), si=sqrt(si2), w=.0025+.0006*(a.w+h); float zc=(len0+s)*cz; float R=AP*abs(zc-ZF)/ZF, P=.5*px*(len0+s); float W=sqrt(w*w+R*R+P*P); if(D>2.6*W) continue;
    float mu=dot(v.xyz,-d), ph=(1.0-GG*GG)/(12.5663706*pow(1.0+GG*GG-2.0*GG*mu,1.5)); float tb_=texelFetch(tt,ivec2(min(int(h/v.w*NSF),NS-1),i),0).r; float tau=0.0, st=s/24.0; for(int j=0;j<24;j++) tau+=sig(e+d*(float(j)+.5)*st)*st;
    float bl=sqrt(R*R+P*P)*1.4/si, sg=0.0; for(int j=0;j<9;j++){ float x=(float(j)-4.0)/4.0; sg+=sig(q+v.xyz*bl*x)*(1.0-x*x*.9); } sg/=5.625; S+=c.rgb*sg*ph*.79788456/(W*si)*exp(-2.0*D*D/(W*W)-tb_-tau)*T0; }
  return S; }
void main(){ ivec2 px=ivec2(gl_GlobalInvocationID.xy)+org; if(px.x>=int(res.x)||px.y>=int(res.y)) return; vec2 s=(vec2(px)+.5)/res*2.0-1.0; vec3 d0=fw+rt*s.x*tn-up*s.y*tn*res.y/res.x; float l=length(d0); vec3 d=d0/l; cz=1.0/l; float D=min(texelFetch(dep,px,0).r*l,60.0), pw=2.0*tn/res.x;
  vec3 I=beams(eye,d,D+.012,0.0,1.0,pw,-1);
  for(int k=0;k<16;k++){ vec4 c=texelFetch(tm,ivec2(k,0),0), n=texelFetch(tm,ivec2(k,1),0), x=texelFetch(tm,ivec2(k,2),0); float nd=dot(d,n.xyz); if(nd>=-1e-4) continue; float h=dot(c.xyz-eye,n.xyz)/nd; if(h<=0.0||abs(h-D)>.012+.004*h) continue; vec3 p=eye+d*h, q=p-c.xyz; if(abs(dot(q,x.xyz))>c.w||abs(dot(q,cross(n.xyz,x.xyz)))>n.w) continue;
    float tau=0.0; for(int j=0;j<24;j++) tau+=sig(eye+d*h*(float(j)+.5)/24.0)*h/24.0; I+=.9*beams(p,reflect(d,n.xyz),60.0,h,exp(-tau),pw,k); }
    { vec3 p=eye+d*D; for(int i=16;i<NB;i++){ vec4 a=texelFetch(tb,ivec2(i,0),0), v=texelFetch(tb,ivec2(i,1),0), c=texelFetch(tb,ivec2(i,2),0); vec3 r=p-a.xyz; float h=dot(r,v.xyz); if(h<v.w*.8) continue; float w=.0025+.0006*(a.w+h), R=AP*abs(D*cz-ZF)/ZF, P=.5*pw*D, W2=w*w+R*R+P*P, q2=dot(r,r)-h*h; if(q2>5.0*W2) continue;
      float ts=0.0; for(int j=0;j<24;j++) ts+=sig(eye+d*D*(float(j)+.5)/24.0)*D/24.0; I+=c.rgb*0.55/3.14159*2.0/(3.14159*W2)*exp(-2.0*q2/W2-texelFetch(tt,ivec2(NS-1,i),0).r-ts)*abs(v.z); } }      // the beam landing on the roof: only what the surface throws back (albedo 0.55)
  float ta=0.0, dt=min(D,30.0)/96.0; for(int j=0;j<96;j++) ta+=sig(eye+d*(float(j)+.5)*dt)*dt; imageStore(img, ivec2(gl_GlobalInvocationID.xy), vec4(I,exp(-ta))); }"""
v3 = lambda a: "vec3(%f,%f,%f)" % tuple(a)
for a, z in (("LO", v3(lo)), ("EXT", v3(hi - lo)), ("HZ", "%f" % HAZE), ("FG", "%f" % FOG), ("NSF", "%f" % NS), ("NS", str(NS)), ("NB", str(NB)), ("GG", "0.65"), ("AP", "%.9f" % AP), ("ZF", "%f" % zf)): import re; src = re.sub(r"\b%s\b" % a, z, src)
I_ = gpu.types.GPUShaderCreateInfo(); I_.local_group_size(8, 8, 1); SM = (("FLOAT_3D", "den"), ("FLOAT_2D", "tb"), ("FLOAT_2D", "tt"), ("FLOAT_2D", "tm"), ("FLOAT_2D", "dep")); [I_.sampler(i, *s) for i, s in enumerate(SM)]; I_.image(0, "RGBA32F", "FLOAT_2D", "img", qualifiers={"WRITE"})
for a in (("IVEC2", "org"), ("VEC2", "res"), ("VEC3", "eye"), ("VEC3", "fw"), ("VEC3", "rt"), ("VEC3", "up"), ("FLOAT", "tn")): I_.push_constant(*a)
I_.compute_source("float cz;\n" + src); SH = gpu.shader.create_from_info(I_); dep = np.load(DF).astype(np.float32); H, W = dep.shape; dep = np.where((dep <= 0) | (dep > 90), 90, dep); TZ = gpu.types.GPUTexture((W, H), format="R32F", data=buf(dep)); TZ.filter_mode(False); Q = np.zeros((H, W, 4), np.float32); BL = 512; t1 = time.time()
for i in range(0, W, BL):
    for j in range(0, H, BL):
        O = gpu.types.GPUTexture((BL, BL), format="RGBA32F"); SH.bind(); [SH.uniform_sampler(a, x) for a, x in (("den", TD), ("tb", TB), ("tt", TT), ("tm", TM), ("dep", TZ))]; SH.image("img", O); SH.uniform_int("org", (i, j)); SH.uniform_float("res", (W, H)); [SH.uniform_float(a, tuple(x)) for a, x in (("eye", o), ("fw", fw), ("rt", rt), ("up", up_))]; SH.uniform_float("tn", 18 / C["f"])
        gpu.compute.dispatch(SH, BL // 8, BL // 8, 1); r = O.read(); r.dimensions = BL * BL * 4; r = np.array(r, np.float32).reshape(BL, BL, 4); Q[j:j + BL, i:i + BL] = r[:H - j, :W - i]
np.save(OUT, Q); print("BEAMS mean", Q.mean((0, 1)).round(6), "max", Q.max().round(3), "nan", np.isnan(Q).sum(), "loading %.1f s, picture %.2f s" % (t1 - t0, time.time() - t1))
