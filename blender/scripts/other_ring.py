"""The podium scene with another ring size (deck slide 9). Headless:  blender -b v4_array_066.blend -P other_ring.py -- OUT.blend N      N = 8, 16 or 20
  8: ring 1.5 m, laser exit 5.0 m on a drop pipe, ropes 5.5 m (numbers of site_drawings.py; made v067 as small_ring.py).  16: as it is, only the stand-in figures go.
  20: ring 3.125 m = same distance between mirrors as 16; exit 7.2 m, ropes 7.125 m = ring + 4 m like the other two. My proposal, not engineering's.
Every platform part keeps its real size and moves in or out; some fins and speakers are used twice for 20. Deck, tray and unit cables are built new.
Layout model: speaker cables, cable holes, edge chips and transport wear of the new deck are NOT rebuilt (8 and 20)."""
import bpy, bmesh, math, os, re, sys, numpy as np
from mathutils import Matrix, Vector as V
D = bpy.data; P = "C:/Congruence/viz/"; OUT = sys.argv[sys.argv.index("--") + 1]; assert not os.path.exists(OUT)
N = int(sys.argv[-1]); IN, CROSS, EXIT = {8: (1.0, 3.2, 5.0), 16: (0.0, 4.5, 7.2), 20: (-.625, 4.5, 7.2)}[N]; FA = 180 / N; DROP = 7.218 - EXIT - .018; TOP, BOT = .95, .95 - .0508
col = D.collections["RING PLATFORM"]; rng = np.random.default_rng(8); u = lambda a: V((math.cos(a), math.sin(a), 0)); near = lambda a, b: abs((a - b + 180) % 360 - 180)
kill = lambda o: D.objects.remove(o, do_unlink=True)
def put(name, bm, m, c=col):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = D.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); o = D.objects.new(name, me); c.objects.link(o); return o
def cable(name, pts, r, c=col):
    Q = [V(p) for p in pts]; Q = [2 * Q[0] - Q[1]] + Q + [2 * Q[-1] - Q[-2]]; q = []
    for a, b, e, d in zip(Q, Q[1:], Q[2:], Q[3:]):
        for t in np.linspace(0, 1, 10, endpoint=False): q.append(.5 * (2 * b + (e - a) * t + (2 * a - 5 * b + 4 * e - d) * t * t + (3 * b - a - 3 * e + d) * t ** 3))
    q.append(Q[-2]); cu = D.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2; cu.materials.append(D.materials["cable jacket (black PUR)"]); s = cu.splines.new("POLY"); s.points.add(len(q) - 1)
    for p, v in zip(s.points, q): p.co = (*v, 1)
    o = D.objects.new(name, cu); c.objects.link(o); return o
def sweep(name, a0, a1, prof, m, n):
    bm = bmesh.new(); R = [[bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in prof] for a in np.linspace(a0, a1, n + 1)]; k = len(prof)
    for p, q in zip(R, R[1:]):
        for i in range(k): bm.faces.new((p[i], p[(i + 1) % k], q[(i + 1) % k], q[i]))
    if abs(a1 - a0) < 6.28: bm.faces.new(R[0]); bm.faces.new(R[-1][::-1])
    else: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return put(name, bm, m)
for o in list(D.collections["STAND-INS"].objects): kill(o)
if N == 16: bpy.ops.wm.save_as_mainfile(filepath=OUT); print("SAVED", OUT); sys.stdout.flush(); os._exit(0)
# ---- platform: turn a part about the centre from its old bay to its new one, then straight in ----
def carry(o, a0, to):
    """to = one angle, or several: then copies are made first (with their own chip cutters)"""
    o0 = o.matrix_world.copy(); to = to if isinstance(to, list) else [to]; more = [o] + [o.copy() for _ in to[1:]]
    for c in more[1:]: col.objects.link(c); c["twin"] = o.name
    for c, a1 in zip(more, to): c.matrix_world = Matrix.Translation(-IN * u(math.radians(a1))) @ Matrix.Rotation(math.radians(a1 - a0), 4, "Z") @ o0
bpy.context.view_layer.update(); 
if N == 8: FIN = {k: [a] for k, a in zip((1, 3, 4, 6, 8, 10, 12, 14), np.arange(22.5, 360, 45))}; SPK = {-67.5: [-45], 22.5: [45], 112.5: [135], 202.5: [225]}
else:
    FIN = {4: [99.0]}; SPK = {}; src = [k for k in range(16) if k != 4]                                     # 4 = the fin with the cable pocket, only once
    for j, a in enumerate(q for q in np.arange(9, 360, 18) if abs(q - 99) > 1): FIN.setdefault(src[j % 15], []).append(float(a))
    for a in np.arange(-72, 270, 36): SPK.setdefault(min((-67.5, -22.5, 22.5, 67.5, 112.5, 157.5, 202.5, 247.5), key=lambda q: near(a, q)), []).append(float(a))
FA2 = SPK[112.5][0] - 112.5; count = {}
deckmat = D.materials["dais flat black stage paint"]
for o in list(col.objects):
    n = o.name; b = re.sub(r"[ .]?\d+$", "", n); c = sum((o.matrix_world @ V(k) for k in o.bound_box), V()) / 8; a = math.degrees(math.atan2(c.y, c.x))
    if o.type == "CURVE" or b in ("ring deck", "cutter chips deck", "cable tray", "plug", "cable tie", "cable tie tail"): kill(o); continue
    if b in ("fin", "steel foot", "cutter chips fin"):
        k = int(n.split()[-1]) if n.split()[-1].isdigit() else round((a - 11.25) / 22.5) % 16
        if k in FIN: carry(o, 11.25 + 22.5 * k, FIN[k]); count[b] = count.get(b, 0) + 1
        else: kill(o)
    elif b in ("cutter pocket", "cutter rebate", "fin pocket cover", "cover bolt"): carry(o, 101.25, 90 + FA)
    elif b.startswith(("speaker", "TPU", "bracket bolts", "blackout", "signal", "mains plug", "mains strain")):
        s = min(SPK, key=lambda q: near(a, q))
        if near(a, s) < 11: carry(o, s, SPK[s]); count[b] = count.get(b, 0) + 1
        else: kill(o)
    elif near(a, 90) < 12.5: carry(o, 90, 90)                                  # switch, power box and their brackets: back bay
    else: carry(o, 101.25, 101.25 + FA2)                                             # audio box, power strip: next bay
print("PARTS", count, "objects", len(col.objects)); TW = [o for o in col.objects if "twin" in o]
for o in [o for o in TW if o.name.startswith("fin ")]:                                                     # a doubled fin is chipped by its own cutter, not by the original's
    cut = [c for c in TW if c["twin"].startswith("cutter chips fin") and (c.matrix_world.translation - o.matrix_world.translation).length < .02]
    for m in o.modifiers:
        if m.type == "BOOLEAN" and m.object and m.object.name.startswith("cutter chips"):
            c = min((c for c in TW if c["twin"] == m.object.name), key=lambda c: near(math.degrees(c.matrix_world.to_euler().z), math.degrees(o.matrix_world.to_euler().z)), default=None)
            if c: m.object = c
g = .0008 / (2.95 - IN); ND, SP = (8, 45) if N == 8 else (10, 36)
for j in range(ND):
    o = sweep(f"ring deck {j}", math.radians(FA + SP * j) + g, math.radians(FA + SP * (j + 1)) - g, [(2.05 - IN, BOT), (2.95 - IN, BOT), (2.95 - IN, TOP), (2.05 - IN, TOP)], deckmat, 40); b = o.modifiers.new("bevel", "BEVEL"); b.width = .004; b.segments = 2; b.limit_method = "ANGLE"
sweep("cable tray", 0, 2 * math.pi, [(q - IN, z) for q, z in ((2.50, .845), (2.62, .845), (2.62, .876), (2.6184, .876), (2.6184, .8466), (2.5016, .8466), (2.5016, .855), (2.50, .855))], D.materials["cable tray (black powder coat)"], 128)
for k in range(N):                                                             # one data cable per unit: down through the deck, round in the tray, to the switch
    a = -90 + 360 / N * k; d = (90 - a + 180) % 360 - 180; r = 2.525 - IN + .070 * k / (N - 1); z = .853; q = [u(math.radians(a)) * (2.22 - IN) + V((0, 0, .895)), u(math.radians(a)) * (2.26 - IN) + V((0, 0, .872)), u(math.radians(a + d * .04)) * (2.46 - IN) + V((0, 0, .882))]
    m = max(2, int(abs(d) / 12)); x = -.15 + .27 * k / (N - 1); q += [u(math.radians(a + d * t)) * r + V((0, 0, z)) for t in np.linspace(.10, .92, m)] if abs(d) > 20 else []; cable(f"unit data cable {k}", q + [(x, 2.47 - IN, .872), (x, 2.40 - IN, .835), (x, 2.365 - IN, .826)], .0034)
# ---- array ----
ring = next(o for o in D.objects if o.name.startswith("V4 RING")); md = next(x for x in ring.modifiers if x.type == "NODES"); S = {i.name: i.identifier for i in md.node_group.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT"}
for n, v in (("Count", N), ("Radius", 2.5 - IN), ("Projector Height", EXIT + .018), ("Target Height", CROSS), ("Beam W", 16 / N * 1.7375)): getattr(md.properties.inputs, S[n]).value = v
ph = md.node_group.nodes["colour phase"]; i = next(i for i in ph.inputs if abs(i.default_value - math.pi / 16) < 1e-4); i.default_value = math.pi / N; ring.update_tag()
# ---- projector on a drop pipe ----
lp = D.collections["LASER PROJECTOR (ILDA scanner)"]; dz = V((0, 0, -DROP))
if DROP > .01:
    for o in lp.objects:
        if o.name.startswith(("laser projector (root)", "yoke", "safety eye", "safety snap", "safety rope to", "safety ferrule c", "mains plug", "data plug")) and not o.parent: o.location += dz
    bm = bmesh.new()
    for r, z0, z1 in ((.0242, 7.812 - DROP + .008, 7.804), (.055, 7.804, 7.812), (.055, 7.812 - DROP, 7.820 - DROP)): bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=r, radius2=r, depth=z1 - z0, matrix=Matrix.Translation((0, 0, (z0 + z1) / 2)))
    put("drop pipe 48 mm", bm, D.materials["yoke black powder coat"], lp); cable("safety rope down the pipe", [(.085, -.105, 7.80), (.050, -.050, 7.62), (.046, -.046, 6.7), (.050, -.050, 7.90 - DROP), (.080, -.095, 7.80 - DROP)], .0025, lp).data.materials[0] = D.materials["safety cable (steel)"]
    for j, (x, r) in enumerate(((.060, .0050), (-.020, .0031), (-.036, .0033))):
        e = .028 * (1 - j) * .6; cable(f"projector cable down the pipe {j}", [(x, .066, 7.79), (e, .036, 7.60), (e, .032, 6.9), (e, .032, 6.2), (e, .036, 7.95 - DROP), (x, .066, 7.78 - DROP)], r, lp)
# ---- cable ramp: whole again (v062 still has it), one section longer at the front; then ropes, podiums, queue and table 1 m closer ----
ramp = D.objects["cable ramp 5-ch (platform -> back)"]
with D.libraries.load(P + "v4_array_062.blend") as (src, dst): dst.objects = [ramp.name]
old = dst.objects[0]; ramp.data = old.data; [ramp.pop(k) for k in ("split",) if k in ramp]; kill(old); ramp.data.make_local() if ramp.data.library else None
bm = bmesh.new(); bm.from_mesh(ramp.data); my = ramp.matrix_world.translation.y; seen = set(); pick = []; a, b = 18.2425 - 16 * .9125 - my, 18.2425 - 15 * .9125 - my
for v in bm.verts:
    if v in seen: continue
    st, gr = [v], []; seen.add(v)
    while st:
        q = st.pop(); gr.append(q)
        for e in q.link_edges:
            w = e.other_vert(q)
            if w not in seen: seen.add(w); st.append(w)
    if a < sum(q.co.y for q in gr) / len(gr) < b: pick += gr
Y0 = min((ramp.matrix_world @ v.co).y for v in bm.verts)
if IN > 0:
    fs = {f for v in pick for f in v.link_faces}; new = bmesh.ops.duplicate(bm, geom=pick + list({e for f in fs for e in f.edges}) + list(fs))["geom"]
    bmesh.ops.translate(bm, vec=(0, Y0 - .9125 - (a + my), 0), verts=[v for v in new if isinstance(v, bmesh.types.BMVert)])
else: bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y + my < 18.2425 - 16 * .9125 - .05], context="VERTS")     # one section shorter at the front
bm.to_mesh(ramp.data); bm.free(); YF = min((ramp.matrix_world @ v.co).y for v in ramp.data.vertices); print("RAMP starts", round(YF, 3), "was", round(Y0, 3))
f = math.radians(90 + FA); c = u(f); t = V((c.y, -c.x, 0)); x0 = ramp.location.x                                        # three lines: out of the fin's foot, over the slab, into the ramp
for j, (nm, r) in enumerate((("MAINS IN (one cable)", .0050), ("DATA IN (one cable)", .0031), ("INTERLOCK (one cable)", .0033))):
    q = lambda rad, off, z: c * rad + t * (.0254 + off) + V((0, 0, z)); cable(nm, [q(2.37 - IN + .014 * j, .004, .10), q(2.38 - IN + .014 * j, .022, .035), q(2.44 - IN + .014 * j, .060, r), V((x0 - .045 + .045 * j - .03, YF - .07, r)), V((x0 - .045 + .045 * j, YF + .03, .012)), V((x0 - .045 + .045 * j, YF + .28, .032))], r)
bpy.context.view_layer.update()
for s in ("show_station.py", "podiums.py"): exec(compile(open(P + s, encoding="utf-8").read(), s, "exec"), {"__name__": "x", "IN": IN, "FINHALF": FA})
bpy.ops.wm.save_as_mainfile(filepath=OUT); print("SAVED", OUT)
