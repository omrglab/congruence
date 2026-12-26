"""AT_ROPES = True: table directly at the rope line, 6.5 m from the ring's centre; the ramp stops at the table and goes on behind the operator, to the back wall.
Programming station at the back wall: skirted 8 ft table at the end of the cable ramp, show PC, two monitors facing the operator
(their light falls on the back wall), e-stop box. One data line runs through the ramp to the platform; a second one, with the interlock, climbs the back wall,
follows a purlin and the projector's rafter to the projector. Run inside Blender after ring_platform.py. Safe to rerun (collection SHOW STATION).
Screens are real emitters: 100 cd/m2 for a white patch, dark interface plus one white cue sheet."""
import bpy, bmesh, math
import numpy as np
from mathutils import Matrix, Vector
AT_ROPES = True; IN = globals().get("IN", 0.0); SEC = 1 if IN > 0 else 0                 # small ring (small_ring.py): table IN metres closer, ramp gap one section closer
D = bpy.data; R = np.random.default_rng(47)
ret = D.collections["RETIRED (superseded parts)"]
col = D.collections.get("SHOW STATION") or D.collections.new("SHOW STATION")
if col.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(col)
for o in list(col.objects): D.objects.remove(o, do_unlink=True)
ramp = D.objects["cable ramp 5-ch (platform -> back)"]; RX = ramp.location.x

def mat(name, rgb, rough=.5, metal=0):
    m = D.materials.get(name) or D.materials.new(name); m.use_nodes = True; p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal; m.diffuse_color = (*rgb, 1); return m
WHITE = 100 / (219 + 485 + 56)                                                # radiance per colour channel of a white patch
def screen(name, rgb):
    m = mat("screen " + name, (.01, .01, .01), .3); p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Emission Color"].default_value = (*rgb, 1); p.inputs["Emission Strength"].default_value = WHITE; m["radiance"] = [c * WHITE for c in rgb]; return m
black = mat("station black plastic", (.025, .025, .027), .42); cloth = mat("table skirt (black polyester)", (.028, .028, .030), .85); top = mat("folding table top (grey HDPE)", (.32, .32, .31), .55)
steel = mat("station steel (black powder coat)", (.03, .03, .03), .5); yel = mat("e-stop box (yellow)", (.70, .45, .02), .45); red = mat("e-stop button (red)", (.55, .015, .012), .35)
jacket = D.materials["cable jacket (black PUR)"]; tie = D.materials["gaffer tape (matte black)"]; keys = mat("keyboard keys", (.05, .05, .052), .6)

def put(name, bm, m, loc=(0, 0, 0), rot=0, bev=0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = D.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = D.objects.new(name, me); col.objects.link(o); o.location = loc; o.rotation_euler.z = rot
    if bev: b = o.modifiers.new("bevel", "BEVEL"); b.width = bev; b.segments = 2; b.limit_method = "ANGLE"
    return o
def box(name, c, size, m, rot=0, bev=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts); return put(name, bm, m, c, rot, bev)
def cyl(name, c, r, h, m, r2=None, n=28):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h); return put(name, bm, m, c)
def cable(name, pts, r, m=jacket):
    cu = D.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 1; cu.resolution_u = 5; cu.materials.append(m)
    s = cu.splines.new("BEZIER"); s.bezier_points.add(len(pts) - 1)
    for p, q in zip(s.bezier_points, pts): p.co = q; p.handle_left_type = p.handle_right_type = "AUTO"
    o = D.objects.new(name, cu); col.objects.link(o); return o

# ---- one more 3 ft ramp section, so the ramp reaches the table ----
if "longer" not in ramp:
    bm = bmesh.new(); bm.from_mesh(ramp.data); my = ramp.matrix_world.translation.y; L = .9125; seen = set(); parts = []
    for v in bm.verts:                                                       # separate pieces, so touching ones are not stretched
        if v in seen: continue
        st, g = [v], []; seen.add(v)
        while st:
            a = st.pop(); g.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen: seen.add(b); st.append(b)
        parts.append((sum(a.co.y for a in g) / len(g) + my, g))
    last = [g for y, g in parts if 16.6 < y < 17.2]; end = [v for y, g in parts if y > 17.35 for v in g]
    vs = {v for g in last for v in g}; geo = list(vs) + list({e for v in vs for e in v.link_edges}) + list({f for v in vs for f in v.link_faces})
    new = bmesh.ops.duplicate(bm, geom=geo)["geom"]
    bmesh.ops.translate(bm, vec=(0, L, 0), verts=[g for g in new if isinstance(g, bmesh.types.BMVert)]); bmesh.ops.translate(bm, vec=(0, L, 0), verts=end); bm.to_mesh(ramp.data); bm.free(); ramp["longer"] = L
if "open end" not in ramp:                                                    # no end wedge at the table: the cables come straight out of the last section
    bm = bmesh.new(); bm.from_mesh(ramp.data); my = ramp.matrix_world.translation.y; c = 17.33 + ramp["longer"]
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y + my > c - .003], context="VERTS")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bm.to_mesh(ramp.data); bm.free(); ramp["open end"] = 1
lid = D.materials.get("cable ramp lid (safety yellow)") or D.materials["cable ramp lid (black)"]; q = next(n for n in lid.node_tree.nodes if n.type == "BSDF_PRINCIPLED")   # ramp shows through the open platform: all-black
q.inputs["Base Color"].default_value = (.028, .028, .028, 1); q.inputs["Roughness"].default_value = .7; lid.name = "cable ramp lid (black)"
REND = max((ramp.matrix_world @ v.co).y for v in ramp.data.vertices)
if AT_ROPES:                                                                  # leave out the three ramp sections where table and operator stand
    CUT = (18.2425 - (13 + SEC) * .9125, 18.2425 - ((10 if IN >= 0 else 9) + SEC) * .9125)
    if "split" not in ramp:
        bm = bmesh.new(); bm.from_mesh(ramp.data); my = ramp.matrix_world.translation.y; seen = set(); dead = []
        for v in bm.verts:
            if v in seen: continue
            st, g = [v], []; seen.add(v)
            while st:
                a = st.pop(); g.append(a)
                for e in a.link_edges:
                    b = e.other_vert(a)
                    if b not in seen: seen.add(b); st.append(b)
            if CUT[0] < sum(a.co.y for a in g) / len(g) + my < CUT[1]: dead += g
        bmesh.ops.delete(bm, geom=dead, context="VERTS"); bm.to_mesh(ramp.data); bm.free(); ramp["split"] = 1
    ys = sorted((ramp.matrix_world @ v.co).y for v in ramp.data.vertices); RWALL = REND; REND = max(y for y in ys if y < sum(CUT) / 2); RBACK = min(y for y in ys if y > sum(CUT) / 2); print("ramp: to %.2f, again %.2f to %.2f" % (REND, RBACK, RWALL))

# ---- table ----
TX, TW, TD, TH, Y0 = (0, 2.44, .76, .74, 6.58 - IN) if AT_ROPES else (RX + .10, 2.44, .76, .74, REND + .06); DX = TX - RX - .10; Y1 = Y0 + TD; ROT = math.radians(1.2)
T = Matrix.Translation((TX, (Y0 + Y1) / 2, 0)) @ Matrix.Rotation(ROT, 4, "Z"); W = lambda x, y, z: tuple(T @ Vector((x, y, z)))        # table frame: +y towards the wall
box("table top", W(0, 0, TH - .0225), (TW, TD, .045), top, ROT, .008)
for x in (-1.0, 1.0):
    for y in (-.28, .28): cyl("table leg", W(x, y, (TH - .045) / 2), .0145, TH - .045, steel)
def skirt():                                                                 # pinned by hand: folds of uneven width, front and both ends; open on the operator's side
    path = [(-TW / 2, TD / 2), (-TW / 2, -TD / 2), (TW / 2, -TD / 2), (TW / 2, TD / 2)]; pts = []; s0 = 0; kn = np.cumsum(R.uniform(.09, .24, 60)); am = R.uniform(.35, 1, 60)
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        l = math.hypot(bx - ax, by - ay); nx, ny = (by - ay) / l, -(bx - ax) / l; n = int(l / .012)
        for i in range(n): u = i / n; pts.append((ax + (bx - ax) * u, ay + (by - ay) * u, nx, ny, s0 + l * u))
        s0 += l
    bm = bmesh.new(); rows = []; Z = np.linspace(TH + .001, .012, 15)
    for z in Z:
        f = max(0., (TH - z) / TH); row = []
        for x, y, nx, ny, s in pts:
            i = int(np.searchsorted(kn, s)); a = kn[i - 1] if i else 0; ph = (s - a) / (kn[i] - a); fold = am[i] * (.5 - .5 * math.cos(2 * math.pi * ph)) * (.012 + .030 * f ** .8)
            row.append(bm.verts.new((x + nx * (.004 + fold), y + ny * (.004 + fold), z + (.004 * math.sin(s * 9) if f > .98 else 0))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(len(a) - 1): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    o = put("table skirt", bm, cloth); o.matrix_world = T
    for f in o.data.polygons: f.use_smooth = True
skirt()

# ---- backs to the installation: a 27 in primary straight in front of the seat, a 24 in secondary beside it (right hand of the operator, left as the audience sees it), turned towards the seat
#. x, y on the table, turn, panel width, bezel w, h, height of the centre ----
PAL = dict(bg=(.030, .031, .036), dark=(.075, .078, .088), grey=(.17, .175, .19), blue=(.10, .30, .62), teal=(.05, .52, .55), orange=(.80, .25, .06), text=(.50, .50, .52), white=(.85, .87, .90))
SCR = {k: screen(k, v) for k, v in PAL.items()}
for j, (mx, my, yaw, pw, bw, bh, zm) in enumerate(((.012, -.105, -2, .600, .612, .358, .345), (-.578, .016, -27, .527, .539, .312, .292))):
    M = T @ Matrix.Translation((mx, my, TH)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"); w, h, zc = .612, .358, .335; Q = pw / .600          # screens are drawn at 27 in and scaled
    MS = M @ Matrix.Translation((0, 0, zm)) @ Matrix.Diagonal((Q, 1, (bh - .016) / .346, 1)) @ Matrix.Translation((0, 0, -zc))
    def part(name, c, size, m, bev=0): o = box(name, (0, 0, 0), size, m, 0, bev); o.matrix_world = M @ Matrix.Translation(c); return o
    part("monitor foot", (0, -.02, .006), (.24, .20, .012), black, .004); part("monitor neck", (0, -.055, zm / 2 + .02), (.055, .022, zm + .02), black, .004)
    part("monitor back", (0, -.026, zm), (bw * .65, .030, bh * .61), black, .010); part("monitor bezel", (0, -.006, zm), (bw, .014, bh), black, .003)
    def pane(x, z, a, b, m, k): bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((x, 0, z), (x, 0, z + b), (x + a, 0, z + b), (x + a, 0, z))]; bm.faces.new(vs); o = put("screen pane", bm, SCR[m]); o.matrix_world = MS @ Matrix.Translation((0, .0012 + .0002 * k, 0)); return o
    x0, z0, a, b = -w / 2 + .006, zc - h / 2 + .006, w - .012, h - .012; pane(x0, z0, a, b, "bg", 0); pane(x0, z0 + b - .012, a, .012, "grey", 1)
    if j == 0:                                                               # node network and parameters
        pane(x0 + a - .15, z0 + .01, .14, b - .03, "dark", 1)
        for k in range(16): pane(x0 + a - .142, z0 + .03 + .018 * k, float(R.uniform(.03, .11)), .005, "text", 2)
        for k in range(15): pane(x0 + .02 + .085 * (k % 5) + float(R.uniform(0, .02)), z0 + .03 + .10 * (k // 5) + float(R.uniform(0, .03)), .055, .038, ("dark", "blue", "teal", "grey", "orange")[int(R.integers(0, 5))], 2)
    else:                                                                    # 3D view of the ring, faders and a status list
        pane(x0 + .01, z0 + .10, .40, b - .13, "dark", 1)
        for k in range(16):
            t = 2 * math.pi * k / 16; pane(x0 + .21 + .13 * math.cos(t), z0 + .145 + .030 * math.sin(t), .006, .006, "teal" if (k // 4) % 2 else "orange", 2)
        for k in range(12): pane(x0 + .015 + .033 * k, z0 + .015, .012, float(R.uniform(.02, .07)), "blue", 2)
        pane(x0 + .42, z0 + .02, .17, b - .075, "white", 1)                   # cue sheet, black on white
        for k in range(13): pane(x0 + .43, z0 + .03 + .020 * k, float(R.uniform(.05, .15)), .005, "dark", 2)
        pane(x0 + .43, z0 + b - .045, .05, .014, "teal", 2)
    cable("monitor lead", [tuple(M @ Vector(p)) for p in ((.03, -.045, .27), (.05, -.075, .20), (.03, -.10, .08), (.05, -.16, .012), (.02, -.24, .006))] + ([] if j else [W(-.42, -.335, TH + .004)]) + [W(-.72 + .03 * j, -.20, TH + .004), W(-.75 + .03 * j, .12, TH + .004), W(-.74 + .03 * j, .365, TH + .005), W(-.73 + .03 * j, .392, TH - .07), W(-.66 + .03 * j, .345, .36)], .003)

# ---- things on the table ----
box("keyboard", W(-.05, .19, TH + .009), (.44, .13, .016), black, ROT + .04, .003)
for r_ in range(5): box("key row", W(-.05 + .004 * r_, .145 + .0225 * r_, TH + .0185), (.42, .0175, .005), keys, ROT + .04, .001)
box("mouse", W(.29, .20, TH + .016), (.060, .105, .030), black, ROT - .15, .012)
box("e-stop box", W(.80, .06, TH + .035), (.085, .120, .070), yel, ROT + .12, .006); cyl("e-stop collar", W(.80, .06, TH + .075), .017, .012, steel); cyl("e-stop button", W(.80, .06, TH + .090), .0205, .020, red, .0180)
cyl("coffee cup", W(-.97, .05, TH + .050), .030, .100, mat("paper cup", (.62, .58, .52), .7), .041); cyl("cup lid", W(-.97, .05, TH + .104), .043, .009, black, .039)
box("notebook", W(.55, .21, TH + .008), (.150, .210, .014), mat("notebook cover", (.05, .06, .09), .6), ROT + .3, .002)
box("show PC", W(-.62, .10, .235), (.210, .430, .440), black, ROT, .006)
# a folding chair, pushed back a little
C = T @ Matrix.Translation((.05, .78, 0)) @ Matrix.Rotation(math.radians(-14), 4, "Z")
def cpart(name, c, size, m, tilt=0, bev=.004): o = box(name, (0, 0, 0), size, m, 0, bev); o.matrix_world = C @ Matrix.Translation(c) @ Matrix.Rotation(tilt, 4, "X"); return o
cpart("chair seat", (0, 0, .445), (.40, .40, .022), black); cpart("chair back", (0, .235, .72), (.40, .018, .20), black, -.16)
for x in (-.205, .205): cpart("chair leg", (x, .06, .41), (.020, .020, .86), steel, -.38, .003); cpart("chair leg", (x, .02, .22), (.020, .020, .52), steel, .50, .003)

# ---- power box now stands under the table, out of sight ----
di = D.objects["power distro (back)"]
if "y0" not in di: di["y0"] = di.location.y
if "x0" not in di: di["x0"] = di.location.x
di.location.x = di["x0"] + DX
di.location.y = di["y0"] + (Y0 + .38 - 18.375); mf = D.objects["mains feed (ramp -> distro)"]
for c in list(mf.users_collection): c.objects.unlink(mf)
ret.objects.link(mf)
cable("mains, ramp to power box", [(RX - .045, REND - .30, .034), (RX - .045, REND - .02, .012), (RX - .03, Y0 + .10, .008), (RX + .02 + DX, Y0 + .16, .06), (RX + .04 + DX, Y0 + .24, .16)], .0050)
cable("data, ramp to PC", [(RX, REND - .30, .032), (RX, REND - .02, .010), (RX - .08, Y0 + .12, .006), W(-.50, .24, .010), W(-.60, .38, .05), W(-.62, .335, .16)], .0031)
cable("interlock, ramp to e-stop", [(RX + .045, REND - .30, .032), (RX + .045, REND - .02, .010), (RX + .20, Y0 + .10, .006), W(.70, .10, .02), W(.93, .40, .30), W(.90, .400, TH - .01), W(.88, .30, TH + .006), W(.82, .15, TH + .012), W(.805, .118, TH + .030)], .0033)

# ---- second data line, with the interlock: floor, wall column, purlin, rafter, projector ----
ol = D.objects.get("projector data cable")
if ol and ret not in ol.users_collection[:]:
    for c in list(ol.users_collection): c.objects.unlink(ol)
    ret.objects.link(ol)
XC, YC, XP, ZP = -3.40, 20.942, -2.500, 8.158                                # column flange facing the room; purlin and the top of its lower flange
if AT_ROPES: HEAD = lambda dx, rad: [(RX + dx * 3, RWALL - .30, .032), (RX + dx * 3, RWALL - .02, .010), (-.75, 19.2, rad + .001)]
def climb(dx, rad, start, seed):
    q = np.random.default_rng(seed); n = lambda s=.006: q.normal(0, s); p = HEAD(dx, rad) if AT_ROPES else list(start)
    p += [(-1.75, 20.55 + dx, rad + .001), (-2.45, 20.80 + dx, rad + .001), (-3.05, 20.885 + dx * .5, rad + .001), (XC + dx + .02, YC - .03, .035), (XC + dx, YC - rad, .16)]
    p += [(XC + dx + n(.010), YC - rad - abs(n(.003)), z + n(.02)) for z in np.arange(.75, 7.75, .58)]                          # up the column, tied, never quite straight
    p += [(XC + dx * .6 + .05, YC - .012, 7.90), (XC + .34, YC - .03, 8.055), (XP - .10, YC - .05, ZP - .02), (XP + dx * .5, YC - .22, ZP)]
    ys = np.arange(20.0, .5, -.85); p += [(XP + dx * .5 + n(.007), y, ZP + rad + (-.012 if i % 2 else 0) * 0 + abs(n(.004))) for i, y in enumerate(ys)]       # resting on the purlin's flange
    p += [(XP + dx * .5, .20, ZP), (XP + .03, .085, 8.02), (XP + .06, .060 + abs(dx) * .2, 7.78), (-2.30, .058, 7.700)]
    p += [(x, .056 + n(.004) + abs(dx) * .2, 7.913 - .0935 * abs(x)) for x in (-1.9, -1.5, -1.1, -.75)] + [(-.50, .085, 7.870), (-.36, .108, 7.880), (-.22, .118, 7.868), (-.09, .100, 7.835), (-.035 + dx * .8, .072, 7.795), (-.020 + dx * .8, .060, 7.770)]
    return p
b1 = [W(-.66, .335, .16), W(-.68, .40, .05), W(-.72, .50, .006)]; b2 = [W(.795, .125, TH + .030), W(.79, .20, TH + .008), W(.76, .385, TH + .002), W(.74, .405, TH - .10), W(.62, .43, .10), W(.30, .55, .006), W(-.40, .66, .0055)]
if AT_ROPES:                                                                  # table to the ramp behind the operator, taped down; mains the other way, from the panel at the back wall
    into = lambda dx: [(RX + dx - .25, 8.35 - IN, .0045), (RX + dx, RBACK - .10, .008), (RX + dx, RBACK + .02, .012), (RX + dx, RBACK + .30, .032)]
    cable("data, table to back ramp", b1 + [(-.85, 7.75 - IN, .0045)] + into(-.024), .0031); cable("interlock, table to back ramp", b2[:-1] + [(-.35, Y0 + 1.42, .0045)] + into(.024), .0033)
    cable("mains, back ramp to power box", [(.0, Y0 + .60, .14), (-.06, Y0 + .70, .03), (-.30, Y0 + .90, .006), (-.78, 7.85 - IN, .006)] + into(.0), .0050)
    cable("mains, panel to back ramp", [(RX + .045, RWALL - .30, .034), (RX + .045, RWALL - .02, .012), (.4, 19.4, .006), (3.5, 20.75, .006), (9.0, 20.95, .006), (9.2, 20.98, .10), (9.2, 21.02, .5)], .0050)
    for y in (8.30 - IN, 8.62 - IN): box("floor tape", (RX - .25 + (y - 8.35 + IN) * .4, y, .0105), (.20, .050, .0012), tie, .1)
cable("DATA to projector", climb(-.008, .0031, b1, 1), .0031); cable("INTERLOCK to projector", climb(.008, .0033, b2, 2), .0033)
strip = [(-1.62, 20.50), (-2.45, 20.80), (-3.05, 20.885)]                      # taped down where people walk
for (xa, ya), (xb, yb) in zip(strip, strip[1:]): box("floor tape", ((xa + xb) / 2, (ya + yb) / 2, .0072), (math.hypot(xb - xa, yb - ya) + .02, .050, .0012), tie, math.atan2(yb - ya, xb - xa))
for z in np.arange(.75, 7.75, 1.16): box("column cable tie", (XC, YC - .004, z + .02), (.170, .011, .005), tie)
for x in (-2.1, -1.3, -.62): box("rafter cable tie", (x, .056, 7.913 - .0935 * abs(x)), (.006, .018, .024), tie)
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
print("ramp end %.2f, table y %.2f to %.2f, objects %d" % (REND, Y0, Y1, len(col.objects)))
