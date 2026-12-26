"""Two simple stand-in visitors at the podiums (layout only, not for a finished picture) and the pattern 'all beams through one point'. Run inside Blender on v4_array_064.blend. Collection STAND-INS, rerun-safe.
figure(): plain mannequin from tapered limbs, fused and smoothed; joints for a 1.75 m adult, facing +Y."""
import bpy, bmesh, math, numpy as np
from mathutils import Matrix, Vector as V
D = bpy.data; col = D.collections.get("STAND-INS") or D.collections.new("STAND-INS"); CROSS = 4.5
if col.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(col)
for o in list(col.objects): D.objects.remove(o, do_unlink=True)
m = D.materials.get("stand-in (dark cloth)") or D.materials.new("stand-in (dark cloth)"); m.use_nodes = True; q = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); q.inputs["Base Color"].default_value = (.03, .03, .034, 1); q.inputs["Roughness"].default_value = .85; m.diffuse_color = (.05, .05, .055, 1)
def limb(bm, a, b, ra, rb, flat=1):
    a, b = V(a), V(b); d = b - a; M = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, flat, 1, 1))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=ra, radius2=rb, depth=d.length, matrix=M)
    for p, r in ((a, ra), (b, rb)): ball(bm, p, (r, r * flat if abs(d.normalized().z) < .5 else r, r))
def ball(bm, c, r): bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*r, 1)))
def figure(name, at, turn, h, arms, step=.03, lean=0, bun=False):
    """arms: {side: (elbow, wrist, fingertip)} in the 1.75 m frame; side -1 left, 1 right"""
    bm = bmesh.new()
    for s in (-1, 1):
        y = step * s; limb(bm, (s * .10, y - .01, .10), (s * .095, y * .6 + .015, .50), .050, .066); limb(bm, (s * .095, y * .6 + .015, .50), (s * .088, 0, .90), .070, .094)
        limb(bm, (s * .105, y - .045, .045), (s * .125, y + .15, .032), .043, .036); arm = arms.get(s, ((s * .235, -.035, 1.15), (s * .235, .045, .91), (s * .225, .075, .73)))
        limb(bm, (s * .180, 0, 1.415), arm[0], .066, .053); limb(bm, arm[0], arm[1], .051, .037); e, w, f = (V(p) for p in arm); d = (f - w).normalized(); L = (f - w).length; pm = w + d * L * .5; limb(bm, w, pm, .030, .036, .5)
        side = d.cross(V((0, 0, 1))); side = side.normalized() if side.length > .3 else V((0, 1, 0))
        for k in (-1.5, -.5, .5, 1.5): limb(bm, pm + side * k * .017, pm + side * k * .026 + d * L * (.5 - .035 * abs(k)), .0105, .0085)
        limb(bm, w + d * .03, w + d * .075 - side * .060 * s, .013, .010)
    prev = None                                                              # torso in one piece, like a plain jacket: (height, forward, half width, half depth)
    for z, y, rx, ry in ((.80, -.004, .165, .118), (.90, -.010, .182, .132), (1.00, -.008, .178, .128), (1.12, 0, .164, .118), (1.24, .004, .174, .124), (1.34, .004, .190, .126), (1.42, 0, .186, .108), (1.465, -.004, .135, .086), (1.50, -.004, .070, .066)):
        ring = [bm.verts.new((rx * math.copysign(abs(math.cos(t)) ** .85, math.cos(t)), y + ry * math.copysign(abs(math.sin(t)) ** .85, math.sin(t)), z)) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
        if prev:
            for k in range(28): bm.faces.new((prev[k], prev[(k + 1) % 28], ring[(k + 1) % 28], ring[k]))
        else: bm.faces.new(ring[::-1])
        prev = ring
    bm.faces.new(prev); limb(bm, (0, -.008, 1.44), (0, .010, 1.57), .062, .056)
    ball(bm, (0, .020, 1.643), (.076, .096, .110)); ball(bm, (0, .000, 1.662), (.084, .098, .097))
    if bun: ball(bm, (0, -.105, 1.70), (.045, .045, .045))
    me = D.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); o = D.objects.new(name, me); col.objects.link(o); s = h / 1.75
    o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(-lean), 4, "X") @ Matrix.Scale(s, 4)
    r = o.modifiers.new("fuse", "REMESH"); r.mode = "VOXEL"; r.voxel_size = .0085; r.use_smooth_shade = True; c = o.modifiers.new("soften", "SMOOTH"); c.factor = .5; c.iterations = 14; return o
# visitor 1 (left): watches, right hand low over the edge of the podium. visitor 2 (right): right hand raised over the sensor
figure("stand-in visitor 1", (-.56, -7.50, 0), 4, 1.80, {-1: ((-.245, .02, 1.16), (-.17, .24, 1.05), (-.12, .40, 1.02))}, .05)
figure("stand-in visitor 2", (.36, -7.47, 0), -6, 1.68, {1: ((.345, .190, 1.395), (.385, .415, 1.560), (.385, .565, 1.650))}, -.04, bun=True)
o = next(o for o in D.objects if o.name.startswith("V4 RING")); md = next(x for x in o.modifiers if x.type == "NODES"); S = {i.name: i.identifier for i in md.node_group.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT"}
for n, v in (("Target Radius", 0.0), ("Toe Spin", 0.0), ("Aim Climb", 0.0), ("Target Height", CROSS)): getattr(md.properties.inputs, S[n]).value = v
o.update_tag(); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
for x in col.objects: e = x.evaluated_get(dg); p = [e.matrix_world @ v.co for v in e.data.vertices]; print(x.name, "height %.2f, nearest to the ring's centre %.2f m, highest reach %.2f" % (max(a.z for a in p), min(a.xy.length for a in p), max(a.z for a in p if a.y > -7.1) if any(a.y > -7.1 for a in p) else 0))
