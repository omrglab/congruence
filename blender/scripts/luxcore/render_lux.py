"""Render the exported scene with LuxCore, one light group at a time (light adds linearly, so passes are summed).
  laser : LIGHTCPU light tracing. Real laser lights, real mirrors, real haze.
          (BIDIRCPU is unusable here: LuxCore 2.11.2 multiplies haze scattering by |cos|, so side-on beams vanish.)
  wash  : PATHOCL (GPU). One big dim area light on the wall behind the camera: light spilling in from an adjacent room.
          2 W against about 40 W of laser and 12 W of LED light, so about 4 % of the total. Scale in the sum, keep it under 5 %.
  aov   : colour + normal of every surface, only used to guide the denoiser.
  screens: PATHOCL. The show table's two monitors, their light falling on the back wall.
  leds  : LIGHTCPU too. The real LED chips, through the real translucent base ring and clear arm windows.
Nothing else stands in for anything: no glowing discs where beams land, no glow tubes, no fill.
python render_lux.py EXPDIR SITEDIR laser|beams|cones|leds|chips|wash|screens|aov|mask SECONDS WIDTH HEIGHT OUT.npy [SEED]"""
import sys, os, json, time, math
import numpy as np
if os.name == "nt":                                                        # stay out of the way of other programs
    import ctypes; k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p; k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40 if os.environ.get("IDLE") else 0x4000)
EXP, SITE, PASS, SEC, W, H, OUT = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), sys.argv[7]
sys.path.insert(0, SITE)
import pyluxcore as L
L.Init(); t0 = time.time()
J = json.load(open(EXP + "/scene.json")); X = []
def add(s): X.append(s)
# layers of atmosphere: even haze everywhere (scattering per metre) + swirling fog from luxcore/fog.py inside a 10 x 10 x 7 m box
HAZE, FOG = float(os.environ.get("HAZE", .0065)), float(os.environ.get("FOG", .12))
# laser budget, 40 W in all, shared the way a scanner shares time: 16 mirror beams + two drawn circles on the platform's rims.
# Both circles are purple at half their v028 power; the power that frees goes to the mirror beams, which are the star.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import brightness                       # all light levels live there
BEAM_W, CONES = float(os.environ.get("BEAM_W", brightness.BEAM_W)), json.loads(os.environ.get("CONES", '[[2.09, 6.1, [0.2, 0.01, 1]], [2.91, 6.1, [0.2, 0.01, 1]]]'))   # [radius on the deck, W, colour]
f3 = lambda c: "%g %g %g" % tuple(c)
NOSCAT = bool(os.environ.get("NOSCAT"))                                  # fog and haze only dim the light, nothing glows: fog_glow.py calculates that glow without grain

# ---- camera: 36 mm wide sensor; f/1.4 focused on the front unit. LUXCAM = {"o": eye, "t": target, "f": mm, "N": f-number, "focus": point} ----
# mirrors.py adds "up", "hither" and "win" (off-axis window, tangents when f = 18) to look through one mirror from the camera's mirrored position
CAM = json.loads(os.environ.get('LUXCAM', '{"o": [0.5, -12, 3.2], "t": [0.4584, -11.0011, 3.2208], "f": 24}'))
TILT = 'win' not in CAM and 'shift' in CAM                               # "shift" = a real shift lens: camera level, picture centre moved up by this tangent; keeps f, N and focus
if TILT: CAM['win'] = [-18 / CAM['f'], 18 / CAM['f'], CAM['shift'] - 18 / CAM['f'] * H / W, CAM['shift'] + 18 / CAM['f'] * H / W]
VDIR = np.array(CAM['t'], float) - CAM['o']; VDIR /= np.linalg.norm(VDIR); FOCUS = float(np.dot(np.array(CAM.get('focus', [0, -2.5, 1.2])) - CAM['o'], VDIR))      # depth of the focal plane along the view axis
add(f"""scene.camera.type = "perspective"
scene.camera.lookat.orig = {f3(CAM['o'])}
scene.camera.lookat.target = {f3(CAM['t'])}
scene.camera.up = {f3(CAM.get('up', [0, 0, 1]))}
scene.camera.fieldofview = {90 if TILT else math.degrees(2*math.atan(18/CAM['f']))}
scene.camera.lensradius = {0 if 'win' in CAM and not TILT else CAM['f']/1000/CAM.get('N', 1.4)/2}
scene.camera.focaldistance = {FOCUS if FOCUS > .1 else 10}
scene.camera.cliphither = {CAM.get('hither', .05)}
{"scene.camera.autofocus.enable = 0" + chr(10) + "scene.camera.screenwindow = " + "%.9g %.9g %.9g %.9g" % tuple(CAM['win']) if 'win' in CAM else ""}
scene.volumes.haze.type = "homogeneous"
scene.volumes.haze.absorption = {f3([0.0004 + HAZE * NOSCAT]*3)}
scene.volumes.haze.scattering = {f3([HAZE * (not NOSCAT)]*3)}
scene.volumes.haze.asymmetry = 0.65 0.65 0.65
scene.volumes.haze.multiscattering = 1
scene.world.volume.default = "haze"
scene.volumes.clear.type = "clear"
scene.volumes.clear.absorption = 0 0 0
scene.camera.volume = "clear"
scene.materials.lens_air.type = "null"
scene.materials.lens_air.volume.interior = "clear"
scene.materials.lens_air.volume.exterior = "haze"
scene.objects.lens_air.shape = "lens_air"
scene.objects.lens_air.material = "lens_air"
scene.textures.fogc.type = "scale"
scene.textures.fogc.texture1 = "fogd"
scene.textures.fogc.texture2 = {f3([FOG]*3)}
scene.textures.fogs.type = "add"
scene.textures.fogs.texture1 = "fogc"
scene.textures.fogs.texture2 = {f3([HAZE]*3)}
scene.volumes.fog.type = "heterogeneous"
scene.volumes.fog.steps.size = {os.environ.get('FOGSTEP', .05)}
scene.volumes.fog.steps.maxcount = {os.environ.get('FOGMAX', 260)}
scene.volumes.fog.absorption = {chr(34) + "fogs" + chr(34) if NOSCAT else f3([0.0004]*3)}
scene.volumes.fog.scattering = {"0 0 0" if NOSCAT else chr(34) + "fogs" + chr(34)}
scene.volumes.fog.asymmetry = 0.65 0.65 0.65
scene.volumes.fog.multiscattering = 1
scene.materials.fogbox.type = "null"
scene.materials.fogbox.volume.interior = "fog"
scene.materials.fogbox.volume.exterior = "haze"
scene.objects.fogbox.shape = "fogbox"
scene.objects.fogbox.material = "fogbox" """)
# LENS metres of clear air round the camera. Light tracing connects every haze scatter to the lens with weight 1/distance^2, so haze
# touching the lens gives white specks; what is lost is LENS x 0.9 % of the faint overall veil, nothing of the beams.
LENS = float(os.environ.get("LENS", 3))

# ---- geometry ----
def ply(fn):
    out = f"{EXP}/{fn}.ply"
    if os.path.exists(out): return out
    d = np.load(f"{EXP}/{fn}.npz"); n = len(d["v"]); f = [("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("nx", "<f4"), ("ny", "<f4"), ("nz", "<f4")]
    if "uv" in d: f += [("s", "<f4"), ("t", "<f4")]
    if "c" in d: f += [("red", "u1"), ("green", "u1"), ("blue", "u1")]
    a = np.zeros(n, f)
    for i, k in enumerate("xyz"): a[k] = d["v"][:, i]; a["n" + k] = d["n"][:, i]
    if "uv" in d: a["s"], a["t"] = d["uv"].T
    if "c" in d:
        for i, k in enumerate(("red", "green", "blue")): a[k] = np.clip(d["c"][:, i] * 255 + .5, 0, 255)
    t = np.zeros(len(d["t"]), [("k", "u1"), ("i", "<i4", 3)]); t["k"] = 3; t["i"] = d["t"]
    ty = {"<f4": "float", "u1": "uchar"}
    with open(out, "wb") as h:
        h.write(("ply\nformat binary_little_endian 1.0\nelement vertex %d\n%selement face %d\nproperty list uchar int vertex_indices\nend_header\n" % (n, "".join(f"property {ty[b]} {k}\n" for k, b in f), len(t))).encode())
        h.write(a.tobytes()); h.write(t.tobytes())
    return out

# ---- materials ----
MN = {}
DIE = brightness.DIE                                                   # chip radiance from datasheet brightness, see brightness.py
def matname(raw, extra=""):
    k = raw + extra
    if k not in MN: MN[k] = "mat%d" % len(MN); material(MN[k], raw, extra)
    return MN[k]
WEAR = set(); PRINT = set()
VC = ("WMP vinyl insulation facing", "white liner panel")
def material(n, raw, extra):
    P = f"scene.materials.{n}."; base = raw.replace("#lit", ""); m = J["mats"].get(base)
    em = lambda c: add(P + f'type = "matte"\n{P}kd = 0 0 0\n' + (f"{P}emission = {f3(c)}\n{P}emission.theta = 90\n{P}volume.exterior = \"fog\"" if PASS in ("leds", "chips") else ""))
    if PASS == "chips" and base != "panel LED die (ledcol)" and not (m and m["trans"] and m["trans"] > .5): return add(P + f'type = "matte"\n{P}kd = 0 0 0')      # only the bare chips seen through the clear arm windows: light tracing (leds) cannot show a light source behind clear plastic, it left black dots
    if PASS == "mask" and base == "first-surface mirror": return add(P + f'type = "matte"\n{P}kd = 0 0 0\n{P}emission = 1 1 1\n{P}emission.theta = 90\n{P}volume.exterior = "fog"')   # mirror faces only: coverage x air loss
    if base == "first-surface mirror": return add(f'''scene.materials.{n}a.type = "mirror"
scene.materials.{n}a.kr = 0.9 0.9 0.9
scene.materials.{n}b.type = "matte"
scene.materials.{n}b.kd = 0.8 0.8 0.8
{P}type = "mix"
{P}material1 = "{n}a"
{P}material2 = "{n}b"
{P}amount = 0.001''')                 # 0.1 % dust scatter
    if base == "PETG light_ring__PETG_translucent": return add(P + f'type = "mattetranslucent"\n{P}kr = 0.40 0.40 0.39\n{P}kt = 0.50 0.50 0.48')
    if base == "panel LED die (ledcol)": return em([brightness.PANEL * c for c in json.loads(extra)])
    if base == "WS2812B die (emitting)": return em([DIE * c for c in json.loads(extra)])
    if base == "projector status LED": return em([0, 1, .2])
    if m.get("radiance") and PASS == "screens": return add(P + f'type = "matte"\n{P}kd = 0 0 0\n{P}emission = {f3(m["radiance"])}\n{P}emission.theta = 90' + (f'\n{P}volume.exterior = "fog"' if base.startswith("speaker") else ""))
    if m["trans"] and m["trans"] > .5: return add(P + f'type = "archglass"\n{P}kr = 1 1 1\n{P}kt = 0.92 0.92 0.92\n{P}interiorior = 1.5')
    kd, rough = m["kd"] or [.3] * 3, m["rough"]; kdt = f3(kd)
    if m.get("print"):                                                     # printed plastic: layer relief from print_layers.py. Mean roughness ASA .55 (matte, hardware BRIEF.md), PETG .34; the plate side is more matt
        pk, pet = m["print"], m.get("petg"); PRINT.add(pk); r0 = (.34 if pet else .55) + {"wall": 0, "top": -.03, "bed": .12}[pk]
        add(f'''scene.textures.{n}h.type = "imagemap"
scene.textures.{n}h.file = "print_{pk}_height"
scene.textures.{n}h.gamma = 1
scene.textures.{n}h.mapping.uvscale = 1 1
scene.textures.{n}q.type = "imagemap"
scene.textures.{n}q.file = "print_{pk}_rough"
scene.textures.{n}q.gamma = 1
scene.textures.{n}q.gain = 0.035
scene.textures.{n}q.mapping.uvscale = 1 1
scene.textures.{n}r.type = "add"
scene.textures.{n}r.texture1 = "{n}q"
scene.textures.{n}r.texture2 = {r0}
{P}type = "disney"
{P}basecolor = {kdt}
{P}roughness = "{n}r"
{P}metallic = 0
{P}specular = 0.5
{P}bumptex = "{n}h"'''); return
    if m.get("wear"):
        WEAR.add(m["wear"])
        for t in ("kd", "rough", "height"): add(f'scene.textures.{n}{t}.type = "imagemap"\nscene.textures.{n}{t}.file = "wear_{m["wear"]}_{t}"\nscene.textures.{n}{t}.gamma = 1\nscene.textures.{n}{t}.mapping.uvscale = 1 -1\nscene.textures.{n}{t}.mapping.uvdelta = 0 0')
        return add(f'{P}type = "disney"\n{P}basecolor = "{n}kd"\n{P}roughness = "{n}rough"\n{P}metallic = 0\n{P}specular = 0.5\n{P}bumptex = "{n}height"')
    if base == "sealed concrete slab":
        add('scene.textures.slabkd.type = "imagemap"\nscene.textures.slabkd.file = "slab_kd"\nscene.textures.slabkd.gamma = 1\nscene.textures.slabkd.mapping.uvscale = 1 -1\nscene.textures.slabkd.mapping.uvdelta = 0 0')
        add('scene.textures.slabr.type = "imagemap"\nscene.textures.slabr.file = "slab_rough"\nscene.textures.slabr.gamma = 1\nscene.textures.slabr.mapping.uvscale = 1 -1\nscene.textures.slabr.mapping.uvdelta = 0 0')
        kdt, rough, spec = '"slabkd"', '"slabr"', 0.5
        if os.path.exists(f"{EXP}/slab_spec.npy"): spec = '"slabs"'; add('scene.textures.slabs.type = "imagemap"\nscene.textures.slabs.file = "slab_spec"\nscene.textures.slabs.gamma = 1\nscene.textures.slabs.mapping.uvscale = 1 -1\nscene.textures.slabs.mapping.uvdelta = 0 0')
        if os.path.exists(f"{EXP}/slab_height.npy"): add(f'scene.textures.slabh.type = "imagemap"\nscene.textures.slabh.file = "slab_height"\nscene.textures.slabh.gamma = 1\nscene.textures.slabh.mapping.uvscale = 1 -1\nscene.textures.slabh.mapping.uvdelta = 0 0\n{P}bumptex = "slabh"')
    elif base in VC:
        add(f'scene.textures.{n}vc.type = "hitpointcolor"'); kdt = f'"{n}vc"'; rough = .42 if "vinyl" in base else .38
        if "vinyl" in base:                                # fine wrinkles the 4 cm mesh cannot carry
            add(f'scene.textures.{n}b.type = "fbm"\nscene.textures.{n}b.octaves = 5\nscene.textures.{n}b.roughness = 0.6\nscene.textures.{n}b.mapping.type = "globalmapping3d"\nscene.textures.{n}b.mapping.transformation = 7 0 0 0 0 7 0 0 0 0 7 0 0 0 0 1\nscene.textures.{n}bs.type = "scale"\nscene.textures.{n}bs.texture1 = "{n}b"\nscene.textures.{n}bs.texture2 = 0.002\n{P}bumptex = "{n}bs"')
    elif rough is None: rough = .35 if m["metal"] and m["metal"] > .5 else .52
    # plain-coloured parts get uneven dirt and wear: (match, dirt colour factor, amount, blotch scale 1/m)
    W_ = next((w for w in (("red oxide", (.50, .62, .80), .75, 1.6), ("rolling door slats", (1.55, 1.42, 1.25), .60, 1.3), ("rolling door hood", (.55, .52, .48), .7, 1.5), ("hollow metal", (.62, .58, .52), .55, 2.2),
        ("panelboard", (.70, .67, .62), .5, 2.5), ("bollard", (.30, .32, .60), .8, 5), ("pallet wood", (.55, .56, .58), .8, 3), ("unit heater", (.6, .56, .5), .6, 3), ("sprinkler", (1.5, 1.9, 2.0), .5, 2), ("structural bolt", (.6, .48, .38), .8, 1.1),
        ("steel foot", (2.6, 2.4, 2.1), .7, 9), ("service cover", (2.2, 2.2, 2.2), .45, 12), ("road case", (1.9, 1.9, 1.8), .5, 3), ("dais flat black", (2.2, 2.1, 2.0), .6, 5), ("drape (black", (2.0, 1.95, 1.85), .5, 1.4)) if base.startswith(w[0])), None)
    if W_:
        k2, o_ = [min(.9, a_ * b_) for a_, b_ in zip(kd, W_[1])], W_[3]
        add(f"""scene.textures.{n}w.type = "wrinkled"
scene.textures.{n}w.octaves = 6
scene.textures.{n}w.roughness = 0.62
scene.textures.{n}w.mapping.type = "globalmapping3d"
scene.textures.{n}w.mapping.transformation = {o_} 0 0 0 0 {o_} 0 0 0 0 {o_ * .6} 0 0 0 0 1
scene.textures.{n}x.type = "scale"
scene.textures.{n}x.texture1 = "{n}w"
scene.textures.{n}x.texture2 = {W_[2]}
scene.textures.{n}y.type = "clamp"
scene.textures.{n}y.texture = "{n}x"
scene.textures.{n}y.min = 0
scene.textures.{n}y.max = 0.9
scene.textures.{n}k.type = "mix"
scene.textures.{n}k.amount = "{n}y"
scene.textures.{n}k.texture1 = {f3(kd)}
scene.textures.{n}k.texture2 = {f3(k2)}"""); kdt = f'"{n}k"'
    add(f'{P}type = "disney"\n{P}basecolor = {kdt}\n{P}roughness = {rough}\n{P}metallic = {m["metal"] or 0}\n{P}specular = {spec if base == "sealed concrete slab" else 0.5}\n{P}clearcoat = {m["coat"] or 0}\n{P}sheen = {m["sheen"] or 0}')

shapes = set(); no = 0
for I in J["inst"]:
    if I["obj"] == "spot disc": continue                                 # Cycles-only stand-ins
    T = " ".join("%.9g" % I["M"][r][c] for c in range(4) for r in range(4))
    for fn, mn in I["parts"]:
        if fn not in shapes: shapes.add(fn); add(f'scene.shapes.{fn}.type = "mesh"\nscene.shapes.{fn}.ply = "{ply(fn)}"')
        ex = ""
        if mn.startswith(("panel LED", "WS2812B")): ex = json.dumps([round(c, 4) for c in I["led"]])
        add(f'scene.objects.o{no}.shape = "{fn}"\nscene.objects.o{no}.material = "{matname(mn, ex)}"\nscene.objects.o{no}.transformation = {T}'); no += 1

# ---- lasers: mirror beams, each 19 thin parallel lights fanned to a Gaussian 2.5 mm waist + 0.6 mrad half angle ----
LASER = PASS in ("laser", "beams", "cones")                              # laser = beams + cones; apart, each is denoised on its own and the fog detail survives
if PASS == "beams" or not J["cones"]: CONES = []                         # no side projectors in the scene (v037 on) = no cones
if PASS == "cones": BEAM_W = 0
if LASER:
    rays = [(0, 0, 1.0)] + [(.55, k * math.pi / 3, math.exp(-2 * .55 ** 2)) for k in range(6)] + [(1.05, (k + .5) * math.pi / 6, math.exp(-2 * 1.05 ** 2)) for k in range(12)]
    ws = sum(r[2] for r in rays); nl = 0
    for b in J["beams"]:
        if b["w1"] > b["w0"] or BEAM_W == 0: continue                                  # the bounce comes from the real mirror
        M = np.array(b["M"]); e0, e1 = M[:3, 3], (M @ [0, 0, 1, 1])[:3]
        ap, mir = e1, e0; d = mir - ap; dist = np.linalg.norm(d); d /= dist
        a = np.cross(d, [0, 0, 1.0]); a /= np.linalg.norm(a) if np.linalg.norm(a) > 1e-6 else 1; c = np.cross(d, a)
        ap = ap + d * .004
        dim = json.loads(os.environ.get("BEAMDIM", "{}")).get(str(int(round((math.degrees(math.atan2(mir[1], mir[0])) + 90) / 22.5)) % 16), 1)      # one beam set lower in the show, e.g. {"0": 0.45}; 0 = front unit (-Y), counter-clockwise
        for r, ph, w in rays:
            o = (a * math.cos(ph) + c * math.sin(ph)) * r; p0 = ap + o * .0025; p1 = mir + o * (.0025 + .0006 * dist)
            add(f'scene.lights.l{nl}.type = "laser"\nscene.lights.l{nl}.position = {"%.7f %.7f %.7f" % tuple(p0)}\nscene.lights.l{nl}.target = {"%.7f %.7f %.7f" % tuple(p1)}\nscene.lights.l{nl}.radius = 0.0011\n'
                f'scene.lights.l{nl}.color = {f3(b["col"])}\nscene.lights.l{nl}.power = {BEAM_W*dim*w/ws}\nscene.lights.l{nl}.efficency = 1\nscene.lights.l{nl}.normalizebycolor = 0'); nl += 1
    # a circle drawn by the scanner = one beam caught at NC positions round its sweep; scan speed varies a little
    NC = 1500                                                            # left projector draws the inner circle, right one the outer
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cones
    for ci, ((rad, watt, colr), apex) in enumerate(zip(CONES, map(np.array, J["cones"]))):
        ph = (np.arange(NC) + .5) / NC * 2 * math.pi; sp = 1 + .05 * np.sin(3 * ph + 1) + .03 * np.sin(7 * ph + 2) + .45 * np.exp(-((ph - (5.05 if rad < 2.5 else 4.25)) / .012) ** 2);  # + the small hot spot where the scanner closes the loop
        sp /= sp.sum(); sp = sp * cones.level(ci, ph)                    # W = at full output; the fade to off halves what the projector really sends
        for tg, q in zip(cones.ring(ci, ph), sp):
            if q < 1e-7: continue
            d = tg - apex; d /= np.linalg.norm(d); o = apex + d * .004
            add(f'scene.lights.l{nl}.type = "laser"\nscene.lights.l{nl}.position = {"%.7f %.7f %.7f" % tuple(o)}\nscene.lights.l{nl}.target = {"%.7f %.7f %.7f" % tuple(tg)}\nscene.lights.l{nl}.radius = 0.005\n'
                f'scene.lights.l{nl}.color = {f3(colr)}\nscene.lights.l{nl}.power = {watt*q}\nscene.lights.l{nl}.efficency = 1\nscene.lights.l{nl}.normalizebycolor = 0'); nl += 1
    print("LASERS", nl, "cone sources", np.round(J["cones"], 3).tolist(), "watts", BEAM_W * sum(b["w1"] <= b["w0"] for b in J["beams"]) + sum(c[1] for c in CONES))

s = L.Scene()
FV = os.environ.get("FOGVDB", EXP + "/../fog.vdb"); fpr = L.Properties()          # from fog_fine.py: x, y -4..4 m, z 0..6.8 m
FB = [float(v) for v in os.environ.get("FOGBOX", "-4 4 -4 4 0 6.8").split()]; FS = [FB[1] - FB[0], FB[3] - FB[2], FB[5] - FB[4]]      # box of the fog grid; smaller for close-ups (fog_fine.py x0 ... z1)
gn = np.round(np.array(FS) / float(os.environ.get("FOGVOX", .02))).astype(int); fp = L.Properties()
if PASS in ("aov", "depth"): gn = [2, 2, 2]; fp.SetFromString("scene.textures.fogd.data = 0 0 0 0 0 0 0 0")          # surfaces only, no fog needed
else: fp.SetFromString(f'scene.textures.fogd.openvdb.file = "{FV}"\nscene.textures.fogd.openvdb.grid = "density"')
fpr.SetFromString(f"""scene.textures.fogd.type = "densitygrid"
scene.textures.fogd.wrap = "black"
scene.textures.fogd.storage = "half"
scene.textures.fogd.nx = {gn[0]}
scene.textures.fogd.ny = {gn[1]}
scene.textures.fogd.nz = {gn[2]}
scene.textures.fogd.mapping.type = "globalmapping3d"
scene.textures.fogd.mapping.transformation = {1/FS[0]} 0 0 0 0 {1/FS[1]} 0 0 0 0 {1/FS[2]} 0 {-FB[0]/FS[0]} {-FB[2]/FS[1]} {-FB[4]/FS[2]} 1"""); fpr.Set(fp)
bx = [(x * 4.98, y * 4.98, z) for z in (-.02, 6.98) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
s.DefineMesh("fogbox", bx, [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)], None, None, None, None)
if PASS == "wash":
    wx, wy, wz, ww = json.loads(os.environ.get("TESTLAMP", "[0, -20.9, 2.3, 4.5]"))      # TESTLAMP = "[x, y, z, half width]": lamp close to a unit to judge a material, never for a picture
    e = 0.36 / (9 * 4 * math.pi)                                          # W; scaled with the beams so its share stays the same
    s.DefineMesh("wash", [(wx + a_ * ww, wy, wz + b_ * ww * 4 / 9) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 2, 1), (0, 3, 2)], None, None, None, None)
    add(f'scene.materials.wash.type = "matte"\nscene.materials.wash.kd = 0 0 0\nscene.materials.wash.emission = {f3([e * 1.18, e, e * .74])}\nscene.materials.wash.emission.theta = 90\nscene.objects.wash.shape = "wash"\nscene.objects.wash.material = "wash"')
u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 49), np.linspace(0, np.pi, 25)); q = np.stack([np.cos(u) * np.sin(v), np.sin(u) * np.sin(v), np.cos(v)], -1).reshape(-1, 3) * LENS + CAM["o"]
qf = [t for i in range(24) for k in range(48) for a in [i * 49 + k] for t in ((a, a + 50, a + 1), (a, a + 49, a + 50))]
s.DefineMesh("lens_air", [tuple(map(float, x)) for x in q], qf, None, None, None, None)
for n, ch in (("slab_kd", 3), ("slab_rough", 1), ("slab_height", 1), ("slab_spec", 1)):
    if not os.path.exists(f"{EXP}/{n}.npy"): continue
    a = np.load(f"{EXP}/{n}.npy"); a = a.reshape(*a.shape[:2], -1)[:, :, :ch]; h, w = a.shape[:2]
    s.DefineImageMap(n, np.ascontiguousarray(a, dtype=np.float32).ravel(), 1.0, ch, w, h)
for w_ in WEAR:                                                          # platform wear, 1 px = 1 mm
    for t in ("kd", "rough", "height"):
        a = np.load(f"{os.path.dirname(os.path.dirname(os.path.abspath(__file__)))}/textures/wear_{w_}_{t}.npy"); ch = 3 if t == "kd" else 1
        if a.dtype == np.uint8: a = a.astype(np.float32) / 255
        if t == "kd": a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
        s.DefineImageMap(f"wear_{w_}_{t}", np.ascontiguousarray(a, dtype=np.float32).ravel(), 1.0, ch, a.shape[1], a.shape[0])
for w_ in PRINT:
    for t in ("height", "rough"): a = np.load(f"{EXP}/print_{w_}_{t}.npy"); s.DefineImageMap(f"print_{w_}_{t}", np.ascontiguousarray(a, dtype=np.float32).ravel(), 1.0, 1, a.shape[1], a.shape[0])
s.Parse(fpr); pr = L.Properties(); pr.SetFromString("\n".join(X)); s.Parse(pr); print("SCENE objects", no, "materials", len(MN), round(time.time() - t0, 1), "s")

cfg = f'''renderengine.type = "LIGHTCPU"
renderengine.seed = {sys.argv[8] if len(sys.argv) > 8 else 1}
sampler.type = "RANDOM"
light.maxdepth = 12
path.pathdepth.total = 12
lightstrategy.type = "POWER"'''
if PASS in ("aov", "depth"): cfg = 'renderengine.type = "PATHCPU"\nsampler.type = "SOBOL"\npath.pathdepth.total = 1'
if PASS == "mask": cfg = 'renderengine.type = "PATHCPU"\nsampler.type = "SOBOL"\npath.pathdepth.total = 1'
if PASS == "chips": cfg = 'renderengine.type = "PATHCPU"\nsampler.type = "SOBOL"\npath.pathdepth.total = 8\npath.pathdepth.diffuse = 1\npath.pathdepth.glossy = 1\npath.pathdepth.specular = 8'
if PASS in ("wash", "screens") or (PASS == "leds" and os.environ.get("LEDGPU")): cfg = 'renderengine.type = "PATHOCL"\nsampler.type = "SOBOL"\npath.pathdepth.total = 8\npath.pathdepth.diffuse = 6\npath.pathdepth.glossy = 6\npath.pathdepth.specular = 6\nopencl.native.threads.count = 0'
if os.environ.get("THREADS") and "CPU" in cfg: cfg += f'\nnative.threads.count = {int(os.environ["THREADS"])}'      # leaves cores free for other work, see on_cores.py
c = L.Properties(); c.SetFromString(cfg + f'\nfilm.width = {W}\nfilm.height = {H}\nfilm.filter.type = "NONE"\nfilm.imagepipelines.0.0.type = "NOP"\nfilm.noiseestimation.warmup = 1000000\nfilm.outputs.0.type = "RGB_IMAGEPIPELINE"\nfilm.outputs.0.filename = "x.exr"\nfilm.outputs.1.type = "ALBEDO"\nfilm.outputs.1.filename = "a.exr"\nfilm.outputs.2.type = "AVG_SHADING_NORMAL"\nfilm.outputs.2.filename = "n.exr"' + ('\nfilm.outputs.3.type = "DEPTH"\nfilm.outputs.3.filename = "d.exr"' if PASS == "depth" else ""))
r = L.RenderSession(L.RenderConfig(c, s)); r.Start(); t = None
while True:
    time.sleep(1); r.UpdateStats(); st = r.GetStats(); n = st.Get("stats.renderengine.total.samplecount").GetFloat()
    if n > 0 and t is None: t = time.time(); print("START", round(t - t0, 1), "s"); sys.stdout.flush()
    if t and time.time() - t > SEC: break
    if time.time() - t0 > 900 + SEC: print("TIMEOUT"); break
r.Stop(); f = r.GetFilm()
def grab(k):
    a = np.zeros(W * H * 3, np.float32); f.GetOutputFloat(k, a, 0, True) if k == L.FilmOutputType.RGB_IMAGEPIPELINE else f.GetOutputFloat(k, a); return a.reshape(H, W, 3)[::-1]
a = grab(L.FilmOutputType.RGB_IMAGEPIPELINE); np.save(OUT, a)
if PASS == "depth": d_ = np.zeros(W * H, np.float32); f.GetOutputFloat(L.FilmOutputType.DEPTH, d_, 0); np.save(OUT, d_.reshape(H, W)[::-1]); print("DEPTH", np.percentile(d_, [1, 50, 99]).round(2)); os._exit(0)      # metres from the lens; use a large N
if PASS == "aov": np.save(OUT, np.concatenate([grab(L.FilmOutputType.ALBEDO), grab(L.FilmOutputType.AVG_SHADING_NORMAL)], 2)); print("AOV"); os._exit(0)
print("DONE", PASS, "samples/pixel %.0f" % (n / W / H), "mean", a.mean((0, 1)).round(5), "pct", np.percentile(a, [50, 99, 99.9]).round(4), "nan", np.isnan(a).sum())
