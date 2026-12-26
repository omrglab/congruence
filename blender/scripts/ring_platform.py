"""Thin ring deck on 16 curved plywood fins. v046, user's idea: PoE switch, power box and audio box hang under
the deck at the back, so only one mains and one interlock cable leave the platform, down a routed pocket with a bolted cover in fin 04, into the cable ramp.
v047: 16 speakers hang under the deck edge on TPU isolators, one per gap, lying on their side, tilted up; two 8-channel amplifiers beside the switch bay drive them
over one two-core cable each. No stands. v048: 8 speakers, every other gap (front centre and switch bay stay empty), so one 8-channel amplifier.
 A network line from the show table (show_station.py) joins mains and interlock in the pocket.
v050: the speakers are PreSonus Eris Studio 5 (speaker_eris.py), powered, so each has a mains and a signal cable; an 8-output audio box and an 8-way power strip
replace the amplifier. Every fin stands on a small steel foot plate with rounded corners.
v051: unit bases turned so the cable side faces the ring's middle, clean side to the audience; cable holes now at 2.20 m radius. Cables reach the tray from the
inside; the switch hangs 45 mm lower so the back unit's cables pass over it, audio box and power strip moved apart round their unit's hole.
Run inside Blender on the open .blend. Safe to rerun: rebuilds the collection RING PLATFORM.
Deck: 2 in thick, inner/outer radius 2.05 / 2.95 m, top at 0.95 m as before. Fins: 2 in thick, midway between units, so no cable hole meets a fin."""
import bpy, bmesh, math
import numpy as np
D = bpy.data
TOP, TH, R0, R1 = 0.95, 0.0508, 2.05, 2.95
NF, FT, RF0, RF1 = 16, 0.0508, 2.07, 2.90               # fins: count, thickness, inner and outer end at the top
TR, TW, TZ0, TZ1 = 2.56, 0.12, 0.845, 0.876             # tray: centre radius, width, bottom, wall top
BOT = TOP - TH
R = np.random.default_rng(45)
FINA = [math.radians(11.25 + 22.5 * k) for k in range(NF)]

# ---- collection, retire the old platform ----
ret = D.collections["RETIRED (superseded parts)"]
col = D.collections.get("RING PLATFORM") or D.collections.new("RING PLATFORM")
if col.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(col)
for o in list(col.objects): D.objects.remove(o, do_unlink=True)
for o in [o for o in D.objects if o.name.startswith(("dais section", "platform drape"))]:
    for c in list(o.users_collection): c.objects.unlink(o)
    ret.objects.link(o)

def mat(name, rgb, rough, metal=0):
    m = D.materials.get(name) or D.materials.new(name); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal; m.diffuse_color = (*rgb, 1); return m
paint = D.materials["dais flat black stage paint"]
finm = mat("dais flat black fins (painted ply)", (.055, .054, .052), .62)
steel = mat("cable tray (black powder coat)", (.03, .03, .03), .5)
jacket, velcro = D.materials["cable jacket (black PUR)"], D.materials["gaffer tape (matte black)"]

def put(name, bm, m, bevel=0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = D.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = D.objects.new(name, me); col.objects.link(o)
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL"); b.width = bevel; b.segments = 2; b.limit_method = "ANGLE"; b.angle_limit = math.radians(40)
        for f in me.polygons: f.use_smooth = True
        o.modifiers.new("normals", "WEIGHTED_NORMAL")
    return o
def arc_solid(bm, a0, a1, prof, n):
    """sweep a closed (r, z) outline round the ring from a0 to a1, capped"""
    rings = [[bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in prof] for a in np.linspace(a0, a1, n + 1)]; k = len(prof)
    for p, q in zip(rings, rings[1:]):
        for i in range(k): bm.faces.new((p[i], p[(i + 1) % k], q[(i + 1) % k], q[i]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])

# ---- deck: 8 pieces, every joint lands on a fin ----
for j in range(8):
    bm = bmesh.new(); g = .0008 / R1; a = FINA[0] + j * math.pi / 4
    arc_solid(bm, a + g, a + math.pi / 4 - g, [(R0, BOT), (R1, BOT), (R1, TOP), (R0, TOP)], 40)
    o = put(f"ring deck {j}", bm, paint, .004); o.location.z = R.uniform(-.0006, .0006)

# ---- fins: the user's outline, traced from the sketch in pixels, then stretched to our width and height ----
L_ = [(250, 153), (256, 175), (263, 203), (266, 230), (267, 262), (267, 300), (267, 335), (265, 362), (260, 383), (253, 401)]
R_ = [(427, 401), (424.5, 375), (423, 347), (426, 318), (433, 292), (445, 262), (463, 234), (480, 215), (500, 198), (522, 182.5), (545, 167.5), (567, 153)]
def smooth(p, n):
    p = np.array(p, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, s[-1], n)
    q = np.stack([np.interp(t, s, p[:, k]) for k in (0, 1)], 1)
    for _ in range(10): q[1:-1] = .25 * q[:-2] + .5 * q[1:-1] + .25 * q[2:]
    return q
FZ = .006                                                                # steel foot plate under every fin
W = lambda q: [(RF0 + (x - 250) / 317 * (RF1 - RF0), FZ + (401 - y) / 248 * (BOT - FZ)) for x, y in q]
left, right = W(smooth(L_, 34)), W(smooth(R_, 44))       # left runs down, right runs up
n0, n1, nz = TR - TW / 2 - .012, TR + TW / 2 + .012, TZ0 - .010
outline = left + right + [(n1, BOT), (n1, nz), (n0, nz), (n0, BOT)]        # notch for the tray
import json; json.dump(dict(left=left, right=right, rf0=RF0, deck_kd=[.0190, .0190, .0197]), open("C:/Congruence/viz/textures/fin_outline.json", "w"))      # for textures/make_platform_wear.py
for k, a in enumerate(FINA):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((r, -FT / 2, z)) for r, z in outline])
    e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, FT, 0), verts=[v for v in e["geom"] if isinstance(v, bmesh.types.BMVert)])
    o = put(f"fin {k:02d}", bm, finm, .003); o.rotation_euler.z = a + math.radians(R.uniform(-.12, .12))

# ---- steel feet: 6 mm plate, rounded corners, screwed into the fin from below ----
foot = mat("steel foot (blackened, worn)", (.10, .10, .105), .48, .85); f0, f1 = min(q[0] for q in left[-3:]) - .026, max(q[0] for q in right[:3]) + .026; fw, fr = FT / 2 + .027, .020
for k, a in enumerate(FINA):
    bm = bmesh.new(); pts = [(cx + fr * math.cos(t), cy + fr * math.sin(t)) for cx, cy, q in ((f1 - fr, fw - fr, 0), (f0 + fr, fw - fr, 1), (f0 + fr, -fw + fr, 2), (f1 - fr, -fw + fr, 3)) for t in np.linspace(q, q + 1, 9) * math.pi / 2]
    f = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in pts]); e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, 0, FZ), verts=[v for v in e["geom"] if isinstance(v, bmesh.types.BMVert)])
    o = put(f"steel foot {k:02d}", bm, foot, .0009); o.rotation_euler.z = a + math.radians(R.uniform(-.35, .35)); q = R.normal(0, .0015); o.location = (q * math.cos(a), q * math.sin(a), 0)

# ---- service fin: pocket routed into the side facing the back bay, closed by a bolted steel cover ----
SF, PR, PW, PD, PZ = 4, 2.385, .058, .024, .800; SA = FINA[SF]; ca, sa = math.cos(SA), math.sin(SA)
def F(q, off, z): return (q * ca + (FT / 2 + off) * sa, q * sa - (FT / 2 + off) * ca, z)      # radius, distance out of that face, height
fin = D.objects[f"fin {SF:02d}"]; fin.rotation_euler.z = SA
def box(name, c, size, m, bev=0, rot=0, parent_hide=False):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts); o = put(name, bm, m, bev); o.location = c; o.rotation_euler.z = rot; return o
for nm, w, dp, z0, z1 in (("pocket", PW, PD, -.02, PZ + .016), ("rebate", PW + .030, .0032, -.02, PZ - .012)):                    # the cover sits flush in a shallow rebate
    c = box(f"cutter {nm}", F(PR, -dp / 2 + .01, (z0 + z1) / 2), (w, dp + .02, z1 - z0), steel, 0, SA); c.hide_render = True; c.hide_viewport = True; c.display_type = "WIRE"
    b = fin.modifiers.new(nm, "BOOLEAN"); b.object = c; b.operation = "DIFFERENCE"; b.solver = "EXACT"
    with bpy.context.temp_override(object=fin, active_object=fin): bpy.ops.object.modifier_move_to_index(modifier=nm, index=0 if nm == "pocket" else 1)
alu = mat("service cover (dark grey steel)", (.075, .075, .078), .42, .6); bolt = mat("cover bolts (zinc)", (.42, .42, .43), .35, 1)
cz0, cz1 = .045, PZ - .014; box("fin pocket cover", F(PR, -.0016, (cz0 + cz1) / 2), (PW + .028, .003, cz1 - cz0), alu, .0008, SA)
for z in np.linspace(cz0 + .025, cz1 - .025, 5):
    for q in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=.0050, radius2=.0038, depth=.0028); bmesh.ops.rotate(bm, matrix=__import__("mathutils").Matrix.Rotation(math.pi / 2, 3, "X"), verts=bm.verts)
        o = put("cover bolt", bm, bolt); o.location = F(PR + q * (PW / 2 + .0075), .0012, z); o.rotation_euler.z = SA

# ---- gear hung under the deck in the back bay ----
case, port = mat("network gear (black steel)", (.045, .045, .048), .45, .3), mat("connector black plastic", (.02, .02, .02), .5)
led = mat("gear label (grey print)", (.35, .35, .36), .6); SY0, SY1, GZ = 2.075, 2.355, BOT - .008 - .022; GS = GZ - .045       # GS: the switch, below the back unit's cable hole
sw = box("PoE switch 24-port 1U", (0, (SY0 + SY1) / 2, GS), (.440, SY1 - SY0, .044), case, .0015)
PX = [-.196 + .0166 * k for k in range(24)]
for k, x in enumerate(PX): box("switch port", (x, SY1 + .0003, GS + .001), (.0125, .0016, .0115), port)
box("power box", (-.312, 2.235, GZ - .002), (.112, .190, .048), case, .003)
for q in (-1, 1):                                                             # steel side brackets: down from the deck, screwed to the switch's flanks, clear of the ports
    box("strap leg", (q * .2220, (SY0 + SY1) / 2, (BOT + GS - .020) / 2), (.003, .200, BOT - GS + .020), steel, .0004); box("gear strap", (q * .2110, (SY0 + SY1) / 2, BOT - .0015), (.022, .200, .003), steel, .0004)
    for y in (2.135, 2.215, 2.295): box("bracket screw", (q * .2245, y, GS + .004), (.003, .008, .008), steel, .001)

# ---- cable tray: thin steel channel through the notches, open at the back where the cables go down ----
gap = math.radians(4.2); t = .0015; a, b = TR - TW / 2, TR + TW / 2
gA, gB = math.radians(80), math.radians(128); L_open = [(a, TZ0), (b, TZ0), (b, TZ1), (b - t, TZ1), (b - t, TZ0 + t), (a, TZ0 + t)]      # no inner wall beside the gear bays, where the cables leave the tray
bm = bmesh.new(); arc_solid(bm, math.pi / 2 + gap, gB, L_open, 24); arc_solid(bm, gA + 2 * math.pi, math.pi / 2 + 2 * math.pi - gap, L_open, 8); arc_solid(bm, gB, gA + 2 * math.pi, [(a, TZ0), (b, TZ0), (b, TZ1), (b - t, TZ1), (b - t, TZ0 + t), (a + t, TZ0 + t), (a + t, TZ1), (a, TZ1)], 220)
put("cable tray", bm, steel)

# ---- cables ----
def cable(name, pts, r, m=jacket):
    cu = D.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 1; cu.resolution_u = 5; cu.materials.append(m)
    s = cu.splines.new("BEZIER"); s.bezier_points.add(len(pts) - 1)
    for p, q in zip(s.bezier_points, pts): p.co = q; p.handle_left_type = p.handle_right_type = "AUTO"
    o = D.objects.new(name, cu); col.objects.link(o); return o
pol = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)
used = [0, 0]
def home(name, start, a0, rad, end):
    """from start points under the deck into the tray, round the shorter way to the back bay, then to a socket (x, y, z) on the gear"""
    side = 1 if end[0] < 0 else -1; d = (math.pi / 2 - a0 + math.pi) % (2 * math.pi) - math.pi                               # signed way round to +y
    if abs(abs(d) - math.pi) < .06: d = math.pi * (1 if used[0] <= used[1] else -1)
    if abs(d) < .12: x, y = start[2][:2]; start = start[:3] + [(x + (end[0] - x) * .4, 2.400, .8800), (x + (end[0] - x) * .9, 2.458, .858)]      # the back unit: over the switch and round into its front
    s = 0 if d > 0 else 1; i = used[s]; used[s] += 1
    lane = TR + (.046 - .0115 * (i % 9)); z = TZ0 + .0068 + .0068 * (i // 9); n = max(2, int(abs(d) / .16)); p = list(start)
    for u in np.linspace(0, 1, n + 1)[1:]:
        if abs(d) * (1 - u) > .12: p.append(pol(lane + R.normal(0, .0025), a0 + d * u, z + abs(R.normal(0, .0012))))
    x0 = .235 if s == 0 else -.235; x0 = x0 if abs(d) > .12 else p[-1][0]                                                   # which side of the bay it arrives on
    ex, ey, ez = end; y = 2.455 + R.uniform(-.020, .028)
    if abs(ex - x0) > .12: p.append((x0 + (ex - x0) * .35, y + .02, TZ0 + .0105 + R.uniform(0, .008))); p.append((ex + (x0 - ex) * .12, y, TZ0 + .0125 + R.uniform(0, .007)))
    p += [(ex, ey + .052, ez - .004), (ex, ey + .018, ez)]; cable(name, p, rad); box("plug", (ex, ey + .010, ez), (rad * 3.4, .020, rad * 2.8), port, .0008)
dg = bpy.context.evaluated_depsgraph_get(); ends = []
for i in dg.object_instances:
    if i.is_instance and i.object.name in ("etherCON CAT6A cable", "M12 interlock cable IN", "M12 interlock cable OUT"):
        src = i.object.original; s = src.data.splines[0]; q = s.bezier_points if s.type == "BEZIER" else s.points
        w = [i.matrix_world @ p.co.to_3d() for p in (q[0], q[-1])]; e = min(w, key=lambda v: v.z); ends.append((src.name, tuple(e)))
ends = list({(n, tuple(round(v, 3) for v in e)): (n, e) for n, e in ends}.values())                 # Blender lists each cable twice (curve and mesh)
order = lambda e: -abs((math.pi / 2 - math.atan2(e[1][1], e[1][0]) + math.pi) % (2 * math.pi) - math.pi)
units = sorted([e for e in ends if "CAT6A" in e[0]], key=order)
def dive(e, a_in):
    r, a = math.hypot(e[0], e[1]), math.atan2(e[1], e[0]); return [e, pol(r + .016, a, e[2] + .004), pol(r + .09, a + a_in * .3, .8805), pol(TR - .082, a + a_in * .7, .8825), pol(TR - .046, a + a_in, .8810)]
ax = lambda e: math.cos(math.atan2(e[1], e[0])); units.sort(key=lambda t: ax(t[1])); free = [PX[k] for k in (1, 2, 3, 4, 5, 7, 8, 9, 14, 15, 16, 18, 19, 20, 21, 22)]
for k, (_, e) in enumerate(units): home(f"unit data cable {k:02d}", dive(e, .003), math.atan2(e[1], e[0]), .0031, (free[k], SY1, GS + .001))
ins, outs = [sorted([e[1] for e in ends if e[0].endswith(w)], key=lambda e: math.atan2(e[1], e[0])) for w in ("IN", "OUT")]
back = min(range(len(ins)), key=lambda k: abs(math.atan2(ins[k][1], ins[k][0]) - math.pi / 2))
for k in range(len(outs)):                                                    # interlock chain: each unit's OUT to the next unit's IN; it starts at the back unit and stops one short
    e, f = outs[k], ins[(k + 1) % len(ins)]; a0 = math.atan2(e[1], e[0]); d = (math.atan2(f[1], f[0]) - a0) % (2 * math.pi); r = TR - .049
    if (k + 1) % len(ins) == back: box("interlock shorting plug (last unit)", (e[0], e[1], e[2] + .004), (.012, .012, .018), bolt, .002); continue
    mid = [pol(r + R.normal(0, .002), a0 + d * u, TZ0 + .012 + abs(R.normal(0, .002))) for u in (.3, .5, .7)]
    cable(f"interlock link {k:02d}", dive(e, .02) + mid + dive(f, -.02)[::-1], .0024)
# ---- the only cables that leave: mains, interlock and one network line, down the pocket and into the ramp ----
RX = F(PR, 0, 0)[0] + .055                                                    # the ramp lines up with the service fin
down = lambda o: [F(PR + o * .5, .028, PZ + .034), F(PR + o, -.0070, PZ - .003), F(PR + o, -.0125, PZ - .035), F(PR + o, -.012, .70), F(PR + o * .9, -.013, .42), F(PR + o, -.012, .13), F(PR + o, -.0115, .046)]
def floor(o, dx, rad):                                                        # out at the foot, lying on the slab, up into the ramp mouth
    a = F(PR + o + .004, .010, .020); b = F(PR + o + .016, .032, FZ + rad + .0035); e = (RX + dx, 2.690, rad + .003); m = lambda t, w: tuple(b[k] + (e[k] - b[k]) * t + (w if k == 0 else 0) for k in range(3))
    return [a, b, m(.33, .008), m(.7, -.004), e]
cable("MAINS IN (one cable)", [(-.335, 2.332, GZ), (-.337, 2.375, GZ - .006)] + down(-.013) + floor(-.013, -.045, .0052) + [(RX - .045, 2.735, .028), (RX - .045, 2.86, .034)], .0050)
cable("DATA IN (one cable)", [(PX[0], SY1 + .012, GS), (PX[0] - .010, SY1 + .055, GS - .003), (-.33, 2.450, .848)] + down(.0005) + floor(.0005, 0, .0031) + [(RX, 2.735, .026), (RX, 2.86, .032)], .0031); box("plug", (PX[0], SY1 + .010, GS), (.0105, .020, .0087), port, .0008)
iv = ins[back]; cable("INTERLOCK (one cable)", [iv, (iv[0] - .004, iv[1] + .016, iv[2] + .004), (-.045, 2.300, .8805), (-.17, 2.455, .8815), (-.34, 2.462, .866)] + down(.014) + floor(.014, .045, .0036) + [(RX + .045, 2.735, .026), (RX + .045, 2.86, .032)], .0033)

# ---- speakers: one per gap, on their side under the deck edge, tilted up, on TPU isolators ----
from mathutils import Matrix, Vector
for k in range(6):                                                            # the six stands retire
    h = D.objects.get(f"monitor on stand {k}")
    if h and ret not in h.users_collection[:]:
        for c in list(h.users_collection): c.objects.unlink(h)
        ret.objects.link(h)
import sys, importlib; V_ = "C:/Congruence/viz"; sys.path[:0] = [] if V_ in sys.path else [V_]
import speaker_eris; importlib.reload(speaker_eris); E_ = speaker_eris
TILT, SR, SZ = math.radians(15), 2.830, .7535
place = Matrix.Translation((SR, 0, SZ)) @ Matrix.Rotation(-TILT, 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "X")       # on its side: tweeter to the viewer's left, tilted up
sm = E_.build(D, mat); sm.transform(place); sm.name = "Eris Studio 5 on its side"
tpu = mat("TPU isolator (printed, grey)", (.10, .10, .105), .7)
def cyl(bm, c, rad, h, axis="Z", n=20):
    v = bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=rad, radius2=rad, depth=h)["verts"]
    if axis == "Y": bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=v)
    bmesh.ops.translate(bm, vec=c, verts=v)
def slab(bm, c, size): v = bmesh.ops.create_cube(bm, size=1)["verts"]; bmesh.ops.scale(bm, vec=size, verts=v); bmesh.ops.translate(bm, vec=c, verts=v)
fb, tb, kb = bmesh.new(), bmesh.new(), bmesh.new()
for q in (-1, 1):
    slab(fb, (2.790, q * .1755, .8795), (.170, .049, .003)); slab(fb, (2.812, q * .1525, .8060), (.110, .003, .150))        # foot plate, side cheek
    for rr in (2.725, 2.855): cyl(tb, (rr, q * .181, BOT - .0093), .0135, .0180); cyl(kb, (rr, q * .181, .8760), .0060, .0045, n=6)
    cyl(tb, (SR, q * .1485, SZ), .0170, .0050, "Y"); cyl(kb, (SR, q * .1580, SZ), .0140, .0090, "Y", 10)                      # TPU washer and hand knob on the tilt axis
def mesh(name, bm, m): bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = D.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); return me
sets = [("speaker", sm), ("speaker bracket", mesh("speaker bracket", fb, steel)), ("TPU isolators", mesh("TPU isolators", tb, tpu)), ("bracket bolts", mesh("bracket bolts", kb, bolt))]
SPA = {k: a for k, a in enumerate([math.radians(-90 + 22.5 * k + R.uniform(-.25, .25)) for k in range(16)]) if k % 2}
for k, a in SPA.items():
    for n, me in sets: o = D.objects.new(f"{n} {k:02d}", me); col.objects.link(o); o.rotation_euler.z = a

# ---- audio box (network in, 8 line outputs) and 8-way power strip, next to the switch bay on the power box side ----
AMP = {1: math.radians(112.5)}; AR0, AR1 = 2.075, 2.395
P2 = lambda A, t, q, z: (q * math.cos(A) - t * math.sin(A), q * math.sin(A) + t * math.cos(A), z)
for j, A in AMP.items():
    box("audio box (network to 8 outputs)", P2(A, -.165, (AR0 + AR1) / 2, GZ), (AR1 - AR0, .215, .044), case, .0015, A); box("power strip 8-way", P2(A, .178, AR1 - .035, GZ - .002), (.070, .215, .040), case, .003, A)
    for t, w_ in ((-.1657, .013), (.1677, .012)): box("gear strap", P2(A, t, (AR0 + AR1) / 2, GZ - .0235), (AR1 - AR0 + .05, w_, .003), steel, .0005, A); [box("strap leg", P2(A, t, q, GZ + .0035), (.003, w_, .053), steel, 0, A) for q in (AR0 - .022, AR1 + .022)]
def run(name, start, a0, A, t, rad):
    """from start points along the tray to the bay at angle A, into a socket t metres off its centre line"""
    d = A - a0; s = 0 if d > 0 else 1; i = used[s]; used[s] += 1; lane = TR + (.046 - .0115 * (i % 9)); z = TZ0 + .0068 + .0068 * (i // 9); n = max(2, int(abs(d) / .16)); p = list(start)
    for u in np.linspace(0, 1, n + 1)[1:]:
        if abs(d) * (1 - u) > .12: p.append(pol(lane + R.normal(0, .0025), a0 + d * u, z + abs(R.normal(0, .0012))))
    p += [P2(A, t * 1.05, 2.50, TZ0 + .012 + R.uniform(0, .008)), P2(A, t, 2.455, GZ - .003), P2(A, t, AR1 + .018, GZ)]; cable(name, p, rad); box("plug", P2(A, t, AR1 + .010, GZ), (.020, rad * 3.2, rad * 2.8), port, .0008, A)
# ---- v052: a bit of black tape over each speaker's power light, stuck on by hand: 38 x 14 mm, a little crooked, sealed down on the baffle all round ----
tape = mat("blackout tape (matte black)", (.022, .022, .023), .82); rt = np.random.default_rng(52)
for k, a in SPA.items():
    w, h, c_, du, dv = 19 + rt.uniform(-1.5, 1.5), 7 + rt.uniform(-.6, .6), math.radians(rt.normal(0, 2.4)), rt.uniform(-1.4, 1.4), rt.uniform(-1.2, 1.2); q = []
    for x, y in ((-w, -h), (w, -h + rt.uniform(-.5, .5)), (w, h), (-w, h + rt.uniform(-.6, .6))): q.append((E_.CU + du + x * math.cos(c_) - y * math.sin(c_), E_.SEAM + dv + x * math.sin(c_) + y * math.cos(c_)))
    bm = bmesh.new(); A_, B_ = [[bm.verts.new(E_.P(u, v, d)) for u, v in q] for d in (.40, -.55)]; bm.faces.new(A_); bm.faces.new(B_); [bm.faces.new((A_[i], A_[(i + 1) % 4], B_[(i + 1) % 4], B_[i])) for i in range(4)]
    bmesh.ops.transform(bm, matrix=place, verts=bm.verts); o = put(f"blackout tape {k:02d}", bm, tape, .00015); o.rotation_euler.z = a

back_ = (place.to_3x3() @ Vector((-1, 0, 0))).normalized()                     # straight out of the speaker's rear
Y0 = -.018; velcro = mat("hook and loop tie (black)", (.028, .028, .030), .9)      # v053: both cables meet behind the speaker and go up to the table as one drop, held by two ties
def rear(k, a, uv, tag, t, rad, body, m, off):
    q = place @ Vector((-E_.DEP / 2000 - .001, (uv[0] - E_.CU) / 1000, (E_.H / 2 - uv[1]) / 1000)); L = body[0] + .013; g = lambda l, dz=0: P2(a, q.y, q.x + back_.x * l, q.z + back_.z * l + dz)
    for nm, l0, sz in (("plug", 0, body), ("strain relief", body[0], (.013, rad * 3, rad * 3))):
        o = box(f"{tag} {nm}", (0, 0, 0), sz, m if nm == "plug" else port, .0085 if (tag, nm) == ("signal", "plug") else .0025); o.matrix_world = Matrix.Rotation(a, 4, "Z") @ Matrix.Translation(q + back_ * (l0 + sz[0] / 2)) @ Matrix.Rotation(-TILT, 4, "Y")
    y, y1, ze = q.y, Y0 + off, q.z + back_.z * L; sl = rs.uniform(-.006, .006)
    run(f"speaker {tag} {k:02d}", [g(L - .004), g(L + .010), P2(a, y + (y1 - y) * .5, 2.647, ze + .010 + sl), P2(a, y1, 2.650, .762), P2(a, y1, 2.645, .825), P2(a, y1, 2.632, .8875), P2(a, y1, 2.600, .8810)], a + y1 * .38, AMP[1], t, rad)
rs = np.random.default_rng(53)
for k, a in SPA.items():
    c = k // 2; rear(k, a, E_.REAR["xlr"], "signal", -.256 + .0258 * c, .0030, (.044, .019, .019), D.materials["Eris sockets (nickel)"], -.0037); rear(k, a, E_.REAR["mains"], "mains", .082 + .0245 * c, .0036, (.034, .019, .027), port, .0031)
    for z, r_ in ((.772 + rs.uniform(-.006, .006), 2.6495), (.838 + rs.uniform(-.006, .006), 2.6425)):
        box("cable tie", P2(a, Y0, r_, z), (.0098, .0168, .013), velcro, .0030, a + rs.normal(0, .05)); box("cable tie tail", P2(a, Y0 + .011, r_ - .0045, z + .001), (.0016, .014, .012), velcro, .0004, a + rs.normal(-.25, .12))

for j, A in AMP.items():                                                      # feeds: strip from the power box, audio box from the switch
    x = -.335 + .030 * j; b0 = [(x, 2.332, GZ - .008), (x, 2.385, GZ - .010), (x, 2.460, TZ0 + .010)]; run("strip mains", b0, math.atan2(2.46, x), A, .276, .0042)
    x = PX[10 + 2 * j]; b0 = [(x, SY1 + .012, GS), (x, SY1 + .055, GS - .002), (x, 2.470, TZ0 + .012)]; run("audio box network", b0, math.atan2(2.47, x), A, -.268, .0031); box("plug", (x, SY1 + .010, GS), (.0105, .020, .0087), port, .0008)

# ---- black hole markers under the units must not stick out below the thin deck ----
v = D.objects["cable hole (void)"]; lo = BOT - 1.2349 + .002 - v.location.z
for q in v.data.vertices:
    if q.co.z < lo: q.co.z = lo
# ---- nothing left for the ramp and wall box but two cables; both line up with the service fin ----
for o in list(D.collections["CABLE RAMP"].objects):
    if "x0" not in o: o["x0"] = o.location.x
    o.location.x = o["x0"] + RX
def lay_on_floor(objs):
    """keep every cable on top of the slab: curve handles may not dip below the cable's own radius"""
    bpy.context.view_layer.update()
    for o in objs:
        if o.type != "CURVE": continue
        for p in o.data.splines[0].bezier_points:
            lo = o.data.bevel_depth + .0006
            if min(p.co.z, p.handle_left.z, p.handle_right.z) < lo:
                hl, hr = p.handle_left.copy(), p.handle_right.copy(); p.handle_left_type = p.handle_right_type = "FREE"
                p.co.z = max(p.co.z, lo); hl.z = max(hl.z, lo); hr.z = max(hr.z, lo); p.handle_left = hl; p.handle_right = hr
lay_on_floor(col.objects)
print("objects", len(col.objects), "home runs", used, "lowest fin z", 0.0, "fin foot depth %.2f m, top %.2f m" % (right[0][0] - left[-1][0], right[-1][0] - left[0][0]))
