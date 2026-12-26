"""Two visitor podiums and a queue aisle: plain rectangular prisms, lightbox as the whole top face, Leap Motion flush in its centre, about 1 ft apart,
set into a gap in the rope-post ring; a separate aisle of rope posts forms the queue. Concept for pictures, not a fabrication design.
Run inside Blender on the open .blend, after ring_platform.py. Safe to rerun: rebuilds the collection PODIUMS and re-hangs the ring's front belts from the saved originals.
Coordinates: Z up, origin at the ring's centre, front = -Y. Podium 1 is on the visitors' left when they face the piece."""
import bpy, bmesh, math, numpy as np
from mathutils import Matrix, Vector
IN = globals().get("IN", 0.0); FINHALF = globals().get("FINHALF", 11.25)                    # small ring (small_ring.py): everything stands IN metres closer to the centre
D = bpy.data
APART = globals().get("APART", True)                    # The ring is closed; podiums, their own posts and the queue stand just outside it. False = podiums interrupt the ring (up to v081)
W, DEP, H, GAP, Y = .60, .60, .90, .305, (-7.13 if APART else -6.81) + IN          # podium width, depth, height, clear gap between them, centre line: inner face 6.5 m from the ring's centre (shared/clearance-rules.md, 16 mirrors; v060: 6.0)
AISLE, LEN, NP, AX, AY = 1.35, 4.2, 3, -1.75, (-8.43 if APART else -8.11) + IN     # aisle: rope to rope, length, posts per side, where it ends (podium end), inner rope line
RING = 1.137 * (6.5 - IN) / 6.5                                            # rope ring moved out: belts at least 6.5 m from the centre everywhere (shared/clearance-rules.md; v060: 1.05 = 6.0 m). 1 = as in the cover
TABLE = 1.50                                            # half width of the gap at the back for the operator's table (show_station.py AT_ROPES); 0 = closed ring
KNEES, UP = globals().get("KNEES", True), .14               # open C shape; depth of the upright. Knee room: .69 m high, .46 m deep, open at both sides (ADA figures: .686 m high, .43 m deep, .76 m wide)
NITS = globals().get("NITS", 100)                                              # lightbox luminance at full, cd/m2, like the show table's monitors
HH = globals().get("HH", (.90, .74))                       # podium heights, left and right. Right = open floor beside it, away from the queue
C1, C2 = globals().get("COLS", ((0, .85, 1), (1, .144, 0)))                      # the array's two beam colours (cyan, orange), from the ring's colour ramp
col = D.collections.get("PODIUMS") or D.collections.new("PODIUMS")
if col.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(col)
for o in list(col.objects): D.objects.remove(o, do_unlink=True)
def mat(name, rgb, rough=.5, metal=0):
    m = D.materials.get(name) or D.materials.new(name); m.use_nodes = True; p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal; m.diffuse_color = (*rgb, 1); return m
def glow(name, rgb):
    """opal acrylic, lit from below. radiance per channel so that full output of this colour is NITS bright (219 / 485 / 56 lm per W for R / G / B); goes to LuxCore's 'screens' pass"""
    m = mat(name, (.75, .75, .75), .35); k = NITS / sum(a * b for a, b in zip(rgb, (219, 485, 56))); p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Emission Color"].default_value = (*rgb, 1); p.inputs["Emission Strength"].default_value = k; m["radiance"] = [c * k for c in rgb]; return m
black = mat("podium paint (matte black)", (.035, .035, .036), .6); alu = mat("leap body (blasted aluminium)", (.62, .62, .61), .38, 1); dark = mat("leap body (dark anodised)", (.09, .09, .095), .35, 1); glass = mat("leap window (IR black)", (.008, .006, .008), .06)
ir = mat("leap infrared LED", (.02, .0, .0), .5); ir["radiance"] = [1.0, .03, .06]; _p = next(n for n in ir.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); _p.inputs["Emission Color"].default_value = (1, .03, .06, 1); _p.inputs["Emission Strength"].default_value = 1      # estimate: in the reference photo the dots are at least as bright as the lit white table
jacket, tape, post_me = D.materials["cable jacket (black PUR)"], D.materials["gaffer tape (matte black)"], D.objects["belt stanchion 00"].data; web = D.materials["stanchion belt (black webbing)"]
def put(name, bm, m, M=Matrix(), bev=0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = D.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); o = D.objects.new(name, me); col.objects.link(o); o.matrix_world = M
    if bev: b = o.modifiers.new("bevel", "BEVEL"); b.width = bev; b.segments = 2; b.limit_method = "ANGLE"
    return o
def box(name, c, size, m, M=Matrix(), bev=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts); bmesh.ops.translate(bm, vec=c, verts=bm.verts); return put(name, bm, m, M, bev)
def frame(name, ox, oy, ix, iy, z0, z1, m, M, r=0, n=6):
    """plate with a hole: outer ox x oy, inner ix x iy with corner radius r"""
    bm = bmesh.new(); inn = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for a in (np.linspace(0, math.pi / 2, n) if r else [0]): t = a + k * math.pi / 2; inn.append((sx * (ix / 2 - r) + r * math.cos(t), sy * (iy / 2 - r) + r * math.sin(t)))
    q = len(inn) // 4; out = [(sx * ox / 2, sy * oy / 2) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]; V = {}
    for z in (z0, z1): V[z] = ([bm.verts.new((*p, z)) for p in inn], [bm.verts.new((*p, z)) for p in out])
    for z in (z0, z1):
        i, o = V[z]
        for k in range(4):
            for j in range(q - 1): bm.faces.new((i[k * q + j], i[k * q + j + 1], o[k]))
            bm.faces.new((i[k * q + q - 1], i[(k * q + q) % len(i)], o[(k + 1) % 4], o[k]))
    for s in (0, 1):
        a, b = V[z0][s], V[z1][s]
        for k in range(len(a)): bm.faces.new((a[k], a[(k + 1) % len(a)], b[(k + 1) % len(a)], b[k]))
    return put(name, bm, m, M)
def cable(name, pts, r):
    """smooth curve through pts, never lower than lying on the slab"""
    P = [Vector(p) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; q = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for t in np.linspace(0, 1, 14, endpoint=False): q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    q.append(P[-2]); cu = D.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2; cu.materials.append(jacket); s = cu.splines.new("POLY"); s.points.add(len(q) - 1)
    for p, v in zip(s.points, q): p.co = (v.x, v.y, max(v.z, r), 1)
    s.use_smooth = True; o = D.objects.new(name, cu); col.objects.link(o); return o
# ---- podiums: put down by hand, so a few mm and a fraction of a degree off ----
X = (W + GAP) / 2; RIM, LX, LY, LT = .012, .080, .030, .0113                   # black edge round the lightbox; Leap Motion Controller 80 x 30 x 11.3 mm
for k, (sx, c, turn, dy) in enumerate(((-1, C1, .35, .004), (1, C2, -.25, -.003))):
    h_ = HH[k]; n = f"podium {k + 1}"; M = Matrix.Translation((sx * X, Y + dy, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z"); g = glow(n + " lightbox (opal acrylic)", c)
    if KNEES:                                                                                                         # open under the top for a wheelchair user's knees, the taller one the same shape
        box(n + " body", (0, 0, h_ - .035), (W, DEP, .03), black, M, .002)                                            # shallow light tray, underside at h_ - .05: .69 m at the low podium
        box(n + " upright", (0, DEP / 2 - UP / 2, (h_ - .05 + .008) / 2), (W, UP, h_ - .05 - .008), black, M, .002)   # full-width upright on the ring side, holds electronics and ballast
        box(n + " foot", (0, 0, .004), (W, DEP, .008), black, M, .003)                                                # 8 mm steel plate, bevelled, wheels roll over it
    else: box(n + " body", (0, 0, (h_ - .02) / 2), (W, DEP, h_ - .02), black, M, .002)                                # painted plywood box (up to v093)
    frame(n + " edge", W, DEP, W - 2 * RIM, DEP - 2 * RIM, h_ - .02, h_, black, M, .004)                              # thin edge that holds the acrylic
    frame(n + " lightbox", W - 2 * RIM - .001, DEP - 2 * RIM - .001, LX + .0008, LY + .0008, h_ - .0062, h_ - .0002, g, M, .0074)   # 6 mm opal sheet, cut out for the sensor
    box(n + " sensor well", (0, 0, h_ - .0132), (LX + .014, LY + .014, .013), black, M)                                # keeps stray light from the box out of the sensor
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(LX, LY, LT), verts=bm.verts); bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > .005], offset=.0070, segments=10, profile=.5, affect="EDGES")
    bmesh.ops.translate(bm, vec=(0, 0, h_ - .0002 - LT / 2), verts=bm.verts); put(n + " leap motion body", bm, alu, M, .0004)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(LX - .002, LY - .002, .0012), verts=bm.verts); bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > .001], offset=.0060, segments=10, profile=.5, affect="EDGES")
    bmesh.ops.translate(bm, vec=(0, 0, h_ - .0007), verts=bm.verts); put(n + " leap motion window", bm, glass, M)                       # level with the lightbox to 0.1 mm
    # first-generation Leap Motion Controller, from photos of a real one (learn.sparkfun.com/tutorials/leap-motion-teardown): 1 mm bare aluminium rim, opaque glossy black top (cameras can not be seen through it),
    # three infrared LEDs that show as small red dots when it runs: one in the middle, one 34 mm to each side
    for x, w in ((-.034, .0009), (0, .0014), (.034, .0009)): box(n + " leap motion LED", (x, 0, h_ - .0001), (w, .0014, .0001), ir, M)
    # inner side: service panel with four screws and the cable outlet, then mains + network along the slab to the platform's nearest fin and up into its tray
    y = DEP / 2; box(n + " service panel", (0, y + .0015, .30), (.42, .003, .42), black, M, .0008)
    for a in (-.19, .19):
        for q in (.11, .49): bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=.0045, radius2=.0035, depth=.0025); put(n + " screw", bm, dark, M @ Matrix.Translation((a, y + .0042, q)) @ Matrix.Rotation(-math.pi / 2, 4, "X"))
    f = math.radians(-90 + sx * FINHALF); u = Vector((math.cos(f), math.sin(f), 0)); s = Vector((-u.y, u.x, 0)) * -sx                              # fin beside the front unit; cables on the side facing the middle
    for j, r in enumerate((.0045, .0032)):                                                                       # mains, network
        o = M @ Vector((-sx * .15 + j * .016, y, .055)); off = s * (.0254 + .006 + j * .012); end = u * (2.56 - IN) + off; e2 = u * (2.62 - IN) + off
        cable(f"{n} {'mains' if j == 0 else 'network'}", [o, o + Vector((0, .05, -.018)), (o.x, o.y + .16, r), (o.x * .9 + e2.x * .1 + .02 * sx, -4.7 + IN, r), (o.x * .4 + e2.x * .6 - .015 * sx, -3.6 + IN, r), (e2.x, e2.y - .22, r), (e2.x, e2.y - .02, r + .05), (end.x, end.y, .30), (end.x, end.y, .70), (end.x, end.y, .872)], r)
    a = M @ Vector((-sx * .142, y, 0)); e = u * (2.62 - IN) + s * .037
    for t in (.16, .42, .68):                                                                                    # gaffer across the pair
        yy = a.y + (e.y - .22 - a.y) * t; q = np.interp(yy, [a.y + .16, -4.7 + IN, -3.6 + IN, e.y - .22], [a.x, a.x * .9 + e.x * .1 + .02 * sx, a.x * .4 + e.x * .6 - .015 * sx, e.x])
        box(f"{n} cable tape", (0, 0, .0098), (.16, .05, .0006), tape, Matrix.Translation((q, yy, 0)) @ Matrix.Rotation(math.radians(6 * sx * (t - .3)), 4, "Z"))
# ---- rope ring: the two front posts move in beside the podiums, the belt between them goes ----
st = D.collections["STANCHIONS"]; belts = D.objects["stanchion belts"]; p7, p8 = D.objects["belt stanchion 07"], D.objects["belt stanchion 08"]
if "ring belts" not in D.meshes:                                                # first run: keep the untouched ring
    k = belts.data.copy(); k.name = "ring belts"; k.use_fake_user = True
    for p in (p7, p8): p["home"] = list(p.location)
for i in range(16):
    p = D.objects[f"belt stanchion {i:02d}"]
    if "home" not in p: p["home"] = list(p.location)
    p.location = (p["home"][0] * RING, p["home"][1] * RING, p["home"][2])        # same slightly irregular spacing, only further out
side = X + W / 2 + .20
AX2, AEND, NA = globals().get("AISLE_X", 1.25), globals().get("AISLE_END", -9.75) + IN, 2        # One straight aisle from the ring's two front posts outwards, podiums at its inner end: half width, outer end, posts per side
if APART:
    for p, x in ((p7, -AX2), (p8, AX2)): p.location = (x, -6.64 + IN, 0)
for p, x in (() if APART else ((p7, -side), (p8, side + .012))): p.location = (x, -math.sqrt(5.87 ** 2 - x * x) + .06 + Y + 5.85, 0)          # they keep their place beside the podiums
p0, p15 = D.objects["belt stanchion 00"], D.objects["belt stanchion 15"]
if TABLE: p0.location = (-TABLE - .01, 6.53 - IN, 0); p15.location = (TABLE, 6.52 - IN, 0)                       # beside the table, feet clear of it
bm = bmesh.new(); bm.from_mesh(D.meshes["ring belts"]); bm.verts.ensure_lookup_table(); N = 52; h7, h8 = Vector(p7["home"]).xy * RING, Vector(p8["home"]).xy * RING
for v in bm.verts: v.co.x *= RING; v.co.y *= RING
def rehang(first, near, far, new):                                              # stretch one belt so its end follows the post
    for v in bm.verts[first:first + N]:
        d = far - near; t = (v.co.xy - near).dot(d) / d.length_squared; w = (v.co.xy - near - d * t).dot(Vector((-d.y, d.x)).normalized()); dn = far - new; c = new + dn * t + Vector((-dn.y, dn.x)).normalized() * w; v.co.x, v.co.y = c
P = [Vector(D.objects[f"belt stanchion {i:02d}"].location).xy for i in range(16)]
rehang(6 * N, h7, P[6], p7.location.xy); rehang(8 * N, h8, P[9], p8.location.xy)
if APART:                                                                       # the front belt runs straight between the two front posts
    a, b = p7.location.xy, p8.location.xy; f = Vector(p7["home"]).xy * RING; g = Vector(p8["home"]).xy * RING; first = bm.verts[7 * N].co.xy; f, g, a, b = (f, g, a, b) if (first - f).length < (first - g).length else (g, f, b, a)
    for v in bm.verts[7 * N:8 * N]:
        d = g - f; t = (v.co.xy - f).dot(d) / d.length_squared; w = (v.co.xy - f - d * t).dot(Vector((-d.y, d.x)).normalized()); e = b - a; c = a + e * t + Vector((-e.y, e.x)).normalized() * w; v.co.x, v.co.y = c
if TABLE: rehang(0, Vector(p0["home"]).xy * RING, P[1], p0.location.xy); rehang(14 * N, Vector(p15["home"]).xy * RING, P[14], p15.location.xy)
bmesh.ops.delete(bm, geom=([] if APART else bm.verts[7 * N:8 * N]) + (bm.verts[15 * N:16 * N] if TABLE else []), context="VERTS"); me = belts.data; bm.to_mesh(me); bm.free(); me.update()
# ---- queue aisle: comes in from the left, ends beside podium 1, exit to the right ----
R = np.random.default_rng(57); bm = bmesh.new(); rows = []
def hang(row):
    for a, b in zip(row, row[1:]):
        d = (b - a).normalized(); n = Vector((-d.y, d.x, 0)) * .0008; sag = .018 + R.uniform(0, .008); prev = None
        for t in np.linspace(0, 1, 13):
            c = (a + d * .036).lerp(b - d * .036, t); z = -4 * sag * t * (1 - t); ring = [bm.verts.new(c + n * s_ + Vector((0, 0, h + z))) for s_, h in ((1, .92), (1, .97), (-1, .97), (-1, .92))]
            if prev:
                for j in range(4): bm.faces.new((prev[j], prev[(j + 1) % 4], ring[(j + 1) % 4], ring[j]))
            else: bm.faces.new(ring)
            prev = ring
        bm.faces.new(prev[::-1])
if APART:
    for r_, sx in enumerate((-1, 1)):
        row = [Vector((p7 if sx < 0 else p8).location)]
        for i in range(NA):
            q = Vector((sx * AX2 + R.uniform(-.012, .012), -6.64 + IN + (AEND + 6.64 - IN) * (i + 1) / NA + R.uniform(-.012, .012), 0)); o = D.objects.new(f"queue stanchion {r_}{i}", post_me); col.objects.link(o); o.location = q; o.rotation_euler.z = math.pi / 2 + R.uniform(-.06, .06); row.append(q)
        hang(row); rows.append(row)
else:
    for r_, y in enumerate((AY, AY - AISLE)):
        row = []
        for i in range(NP):
            q = Vector((AX - LEN * i / (NP - 1) + R.uniform(-.025, .025), y + R.uniform(-.025, .025), 0)); o = D.objects.new(f"queue stanchion {r_}{i}", post_me); col.objects.link(o); o.location = q; row.append(q)
            nb = 0 if i == 0 else math.pi; o.rotation_euler.z = nb + R.uniform(-.06, .06)
        hang(row); rows.append(row)
put("queue belts", bm, web)
bpy.context.view_layer.update()
# ---- numbers ----
c = [o.matrix_world @ v.co for o in col.objects if o.type == "MESH" and "podium" in o.name and "cable" not in o.name for v in o.data.vertices]
print("podiums: nearest point to the ring's centre %.2f m, furthest %.2f, across %.2f" % (min(p.xy.length for p in c), max(p.xy.length for p in c), max(p.x for p in c) - min(p.x for p in c)))
print("post to podium side, clear: %.3f %.3f m" % tuple(abs(p.location.x) - X - W / 2 - .032 for p in (p7, p8)), "| aisle clear between ropes %.2f, between post feet %.2f, length %.2f" % ((2 * AX2, 2 * AX2 - .356, -6.64 + IN - AEND) if APART else (AISLE, AISLE - .356, LEN)))
print("nearest queue post to centre %.2f m" % min(q.xy.length for r in rows for q in r), "| belt spans", [round((a - b).length, 2) for r in rows for a, b in zip(r, r[1:])], "ring belts beside the podiums", round((P[6] - p7.location.xy).length, 2), round((P[9] - p8.location.xy).length, 2))
r = [v.co.xy.length for v in belts.data.vertices]; print("ring belts: nearest %.3f m; ring posts %s" % (min(r), [round(p.length, 2) for p in P]))
