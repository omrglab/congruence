"""Hang the laser projector the way a rigger would (run inside Blender once, after venue_surfaces.py).
Two-jaw girder clamp on the rafter's bottom flange, bent flat-bar yoke, steel safety round the rafter,
mains + data along the flange to a box on the side column. Flange is 200 wide, underside z 7.899 at the ridge."""
import bpy, bmesh, math
from mathutils import Vector, Matrix

D = bpy.data
col = D.collections["LASER PROJECTOR (ILDA scanner)"]; hold = D.collections["RETIRED (superseded parts)"]
ZINC, BLK, NI = D.materials["girder clamp (zinc)"], D.materials["yoke black powder coat"], D.materials["connector (nickel)"]
JK, WIRE = D.materials["cable jacket (black PUR)"], D.materials["safety cable (steel)"]
DROP = 0.12                                  # body hangs lower so the plugs clear the steel

if "beam clamp jaw +1" not in D.objects:
    for o in list(col.objects):
        if o.name.startswith(("girder clamp", "clamp ", "yoke ", "safety cable")):
            col.objects.unlink(o); hold.objects.link(o)
        elif o.type != "EMPTY":
            o.location.z -= DROP
for o in [o for o in col.objects if o.get("rig")]:
    D.objects.remove(o, do_unlink=True)


def add(name, bm, mat, bevel=0.0, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = D.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    if smooth:
        for f in me.polygons: f.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(35))
    o = D.objects.new(name, me); o["rig"] = 1; col.objects.link(o)
    if bevel:
        b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 3; b.limit_method = "ANGLE"
    return o


def extrude(poly, x0, x1):
    """polygon in (y, z), extruded along X"""
    bm = bmesh.new(); a = [bm.verts.new((x0, y, z)) for y, z in poly]; b = [bm.verts.new((x1, y, z)) for y, z in poly]
    bm.faces.new(a); bm.faces.new(b[::-1]); n = len(poly)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    return bm


def lathe(prof, M, seg=32):
    """(r, h) profile about local Z, placed by M"""
    bm = bmesh.new(); rings = [[bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), h)) for i in range(seg)] for r, h in prof]
    for a, b in zip(rings, rings[1:]):
        for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1]); bm.transform(M); return bm


T = lambda x, y, z: Matrix.Translation((x, y, z))
ALONG_Y, ALONG_X = Matrix.Rotation(-math.pi / 2, 4, "X"), Matrix.Rotation(math.pi / 2, 4, "Y")


def thread(name, r, h, M, mat=ZINC, pitch=0.0018):
    n = int(h / pitch); pr = []
    for i in range(n): pr += [(r, i * pitch), (r * 0.88, (i + .5) * pitch)]
    add(name, lathe([(r * .8, 0)] + pr[1:] + [(r * .8, n * pitch)], M, 20), mat)


def hexa(name, af, h, M, mat=ZINC, turn=0.0):
    R = af / math.sqrt(3)
    add(name, lathe([(R * .93, 0), (R, h * .12), (R, h * .88), (R * .93, h)], M @ Matrix.Rotation(turn, 4, "Z"), 6), mat, 0, False)


# ---- girder clamp ----
ROD_Z = 7.858
for s in (1, -1):
    P = [(.050, 7.934), (.116, 7.934), (.116, 7.838), (.107, 7.838), (.107, 7.884), (.074, 7.884), (.074, 7.8925), (.107, 7.8925), (.107, 7.925), (.050, 7.925)]
    dx = 0.0015 * s
    add(f"beam clamp jaw {s:+d}", extrude([(s * y, z) for y, z in P], -.024 + dx, .024 + dx), ZINC, .0012)
    thread(f"clamp set screw {s:+d}", .005, .055 - .003 * s, T(dx, s * .070, 7.9112))
    hexa(f"clamp set screw head {s:+d}", .017, .007, T(dx, s * .070, 7.9112 + .052 - .003 * s), ZINC, .3 * s)
    hexa(f"clamp lock nut {s:+d}", .017, .008, T(dx, s * .070, 7.9345), ZINC, .5)
    for k, y in ((0, .1165), (1, .097)):
        hexa(f"clamp rod nut {s:+d} {k}", .019, .0095, T(0, s * y if s > 0 else -y - .0095, ROD_Z) @ ALONG_Y, ZINC, .2 + k * .4 + s * .1)
thread("clamp cross rod M12", .006, .325, T(0, -.140, ROD_Z) @ ALONG_Y)
for s in (1, -1):                             # centre bracket cheeks
    add(f"clamp bracket cheek {s:+d}", extrude([(-.026, 7.806), (.026, 7.806), (.026, 7.866), (.018, 7.875), (-.018, 7.875), (-.026, 7.866)], s * .020 - .0025, s * .020 + .0025), ZINC, .001)
    hexa(f"clamp bracket nut {s:+d}", .019, .0095, T(0, .0265 if s > 0 else -.036, ROD_Z) @ ALONG_Y, ZINC, .35)
add("clamp bracket base", extrude([(-.026, 7.806), (.026, 7.806), (.026, 7.812), (-.026, 7.812)], -.0225, .0225), ZINC, .001)
thread("yoke bolt M12", .006, .042, T(0, 0, 7.781))
hexa("yoke bolt head", .019, .0075, T(0, 0, 7.8125), ZINC, .4)
hexa("yoke nyloc nut", .019, .012, T(0, 0, 7.785), ZINC, .9)
add("yoke washer", lathe([(.012, 0), (.012, .0022)], T(0, 0, 7.7975)), ZINC)

# ---- yoke: one bent flat bar, 40 x 6 ----
PIV, X, R, TH, ZT = 7.475, .185, .028, .006, 7.806
cen = [(-X, PIV - .032)] + [(-X + R - R * math.cos(a), ZT - TH / 2 - R + R * math.sin(a)) for a in [math.pi / 2 * i / 8 for i in range(9)]]
cen += [(-x, z) for x, z in cen[::-1]]
bm = bmesh.new(); rows = []
for i, (x, z) in enumerate(cen):
    a, b = cen[max(0, i - 1)], cen[min(len(cen) - 1, i + 1)]; t = Vector((b[0] - a[0], b[1] - a[1])).normalized(); n = Vector((-t.y, t.x)) * TH / 2
    rows.append([bm.verts.new((x + s * n.x, y, z + s * n.y)) for s, y in ((1, -.02), (1, .02), (-1, .02), (-1, -.02))])
for a, b in zip(rows, rows[1:]):
    for i in range(4): bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
bm.faces.new(rows[0]); bm.faces.new(rows[-1]); add("yoke bracket", bm, BLK, .0012)
for s in (1, -1):
    M = lambda x: T(s * x, 0, PIV) @ (ALONG_X if s > 0 else ALONG_X.inverted())
    add(f"yoke pivot boss {s:+d}", lathe([(.020, 0), (.020, .020), (.016, .0225)], M(.1595)), BLK)
    add(f"yoke pivot washer {s:+d}", lathe([(.015, 0), (.015, .0025)], M(.188)), NI)
    lobe = bmesh.new(); k = 48; rings = []
    for h, f in ((0, .55), (.006, .6), (.009, .95), (.012, 1), (.022, 1), (.026, .9), (.027, .5)):
        rings.append([lobe.verts.new(((r := f * (.0225 + .0045 * math.cos(5 * 2 * math.pi * i / k))) * math.cos(2 * math.pi * i / k), r * math.sin(2 * math.pi * i / k), h)) for i in range(k)])
    for a, b in zip(rings, rings[1:]):
        for i in range(k): lobe.faces.new((a[i], a[(i + 1) % k], b[(i + 1) % k], b[i]))
    lobe.faces.new(rings[0]); lobe.faces.new(rings[-1]); lobe.transform(M(.1905) @ Matrix.Rotation(.4 * s, 4, "Z")); add(f"yoke lock knob {s:+d} (star)", lobe, BLK)


# ---- ropes and cables ----
def cable(name, pts, r, mat, cyclic=False, poly=False):
    cu = D.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 4; cu.resolution_u = 10
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1); sp.use_cyclic_u = cyclic
    for b, q in zip(sp.bezier_points, pts):
        b.co = q; b.handle_left_type = b.handle_right_type = "VECTOR" if poly else "AUTO"
    o = D.objects.new(name, cu); o["rig"] = 1; cu.materials.append(mat); col.objects.link(o); return o


RP = 7.813 - DROP                              # rear panel face
sx, r = .085, .002
top, bot = 8.346 - .0932 * sx + r, 7.899 - .0932 * sx - r
eye = (sx - .02, -.080, RP)
cable("safety rope round rafter", [(sx, -.112, 7.846), (sx, -.1035, bot + .012), (sx, -.1030, 8.0), (sx, -.1030, 8.2), (sx, -.1025, top - .006), (sx, -.094, top), (sx, 0, top + .001), (sx, .094, top),
      (sx, .1025, top - .006), (sx + .004, .1035, 8.1), (sx + .004, .1035, bot + .010), (sx + .003, .092, bot - .006), (sx, 0, bot - .026), (sx - .002, -.075, bot - .034), (sx, -.105, 7.840)], r, WIRE)
cable("safety rope to projector", [(sx, -.111, 7.808), (sx + .003, -.110, 7.79), (sx + .001, -.098, 7.755), (eye[0] + .002, -.084, RP + .034)], r, WIRE)
for nm, a, b in (("a", (sx, -.112, 7.846), (sx, -.107, 7.872)), ("c", (sx + .001, -.1105, 7.806), (sx + .003, -.109, 7.785))):
    cable(f"safety ferrule {nm}", [a, b], .0042, NI, poly=True)
c0 = Vector((sx, -.111, 7.826))                # carabiner: rounded steel oval
cable("safety carabiner", [c0 + Vector((.011 * math.cos(a) * (1 if math.sin(a) > 0 else .8), .002 * math.sin(a), .025 * math.sin(a))) for a in [2 * math.pi * i / 10 for i in range(10)]], .0032, NI, True)
cable("safety eye", [Vector((eye[0], eye[1], RP + .016)) + Vector((.010 * math.cos(a), 0, .010 * math.sin(a))) for a in [2 * math.pi * i / 8 for i in range(8)]], .0032, NI, True)
add("safety eye base", lathe([(.010, 0), (.010, .003), (.005, .004), (.005, .008)], T(eye[0], eye[1], RP)), NI)
cable("safety snap link", [Vector((eye[0] + .001, eye[1] - .002, RP + .034)) + Vector((0, .006 * math.cos(a), .014 * math.sin(a))) for a in [2 * math.pi * i / 8 for i in range(8)]], .0025, NI, True)

FT = lambda x: 7.911 - .0932 * x               # top of the bottom flange
CX = lambda z: 14.698 - .0517 * z              # inner face of the side column
for nm, px, r, y, plug in (("mains", .060, .0055, .062, .0125), ("data", -.020, .0034, .046, .0105)):
    add(f"{nm} plug", lathe([(plug, 0), (plug, .040), (plug * .8, .046), (r * 1.5, .062), (r * 1.2, .072)], T(px, .065, RP + .010)), D.materials["etherCON shell (black)"])
    P = [(px, .065, RP + .078), (px + .015, .074, RP + .108), (px + .09, .098, 7.838), (.25, .116, 7.872), (.36, .113, FT(.36) - .002), (.50, y + .03, FT(.5) + r + .004)]
    x = .9
    while x < 14.0:
        P.append((x, y + .006 * math.sin(x * 2.1 + px * 40), FT(x) + r)); x += .75
    P += [(14.10, y + .02, FT(14.1) + r + .004), (14.22, .108, FT(14.2) - .01)]
    for z in (6.1, 5.0, 4.0, 3.0, 2.0, 1.47):
        P.append((CX(z) - r - .001, .085 - (.062 - y) * 1.0 + .003 * math.sin(z * 3), z))
    cable(f"projector {nm} cable", P, r, JK)
for i in range(14):                            # hook-and-loop ties round flange and cables
    x = .75 + i * 1.0 + .06 * math.sin(i * 5); z0, z1 = FT(x) - .0135, FT(x) + .0125
    cable(f"cable tie {i}", [(x, .010, z0), (x, .102, z0), (x, .102, z1 - .006), (x, .078, z1), (x, .030, z1), (x, .010, z1 - .010)], .0012, JK, True)
z = 1.32; bx = CX(z)
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=T(bx - .045, .055, z) @ Matrix.Diagonal((.085, .17, .24, 1))); add("wall box (mains + data)", bm, D.materials["high bay housing"], .004, False)

root = D.objects["laser projector (root)"]
bpy.context.view_layer.update()
g = next(m for m in D.objects["V4 RING ARRAY (geometry nodes)"].modifiers if m.type == "NODES")
s = next(i for i in g.node_group.interface.items_tree if i.name == "Projector Height")
getattr(g.properties.inputs, s.identifier).value = 7.338 - DROP
D.objects["V4 RING ARRAY (geometry nodes)"].update_tag()
