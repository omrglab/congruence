"""Bring engineering's newest unit meshes (viz/mesh, copied from engineering/cad/out/viz_mesh) into a scene: swaps the mesh data of every part whose STL differs, keeps materials and links.
blender -b OLD.blend -P update_unit_mesh.py -- NEW.blend"""
import bpy, bmesh, json, math, sys, os
D = bpy.data; H = "C:/Congruence/viz/mesh/"; NEW = sys.argv[sys.argv.index("--") + 1]; P = json.load(open(H + "parts.json")); P.pop("_frame", None)
OLD = "608 drive" in D.objects                                             # scene from before 2026-12-25: its M12 cable ends still have to move
for a, b in (("608 drive", "626 drive"), ("608 passive", "626 passive"), ("arm panel screws 8x DIN7984 M3x6 + inserts", "arm panel screws 12x DIN7984 M3x6 + inserts")):
    if a in D.objects: D.objects[a].name = b
COL = {"base": "UNIT_BASE", "yoke": "UNIT_PAN", "tilt": "UNIT_TILT"}; done = []
for fn, md in P.items():
    bpy.ops.wm.stl_import(filepath=H + fn + ".stl", global_scale=1.0, forward_axis="Y", up_axis="Z"); n = bpy.context.selected_objects[0]; me = n.data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4); bm.to_mesh(me); bm.free()
    o = D.objects.get(md["name"]); lo = lambda m: [round(min(v.co[k] for v in m.vertices), 2) for k in range(3)] + [round(max(v.co[k] for v in m.vertices), 2) for k in range(3)]
    if o is None:
        o = D.objects.new(md["name"], me); D.collections[COL[md["group"]]].objects.link(o); o.scale = (.001,) * 3; me.materials.append(D.materials["A2 stainless"]); done.append("NEW " + md["name"])
    elif abs(len(o.data.vertices) - len(me.vertices)) > 0 or lo(o.data) != lo(me) or abs(sum(v.co.length for v in o.data.vertices) - sum(v.co.length for v in me.vertices)) > .5:
        old = lo(o.data); od = o.data; [me.materials.append(m) for m in od.materials]
        if len(od.materials) > 1:                                          # several materials (feet: steel + rubber): every new face takes the one of the nearest old face, after stretching the new part onto the old one's box
            from mathutils import kdtree, Vector
            nw = lo(me); fit = lambda c: Vector([old[k] + (c[k] - nw[k]) * (old[k + 3] - old[k]) / max(nw[k + 3] - nw[k], 1e-6) for k in range(3)]); T = kdtree.KDTree(len(od.polygons)); [T.insert(f.center, f.index) for f in od.polygons]; T.balance()
            for f in me.polygons: f.material_index = od.polygons[T.find(fit(f.center))[1]].material_index
            A = lambda m: [round(sum(f.area for f in m.polygons if f.material_index == i)) for i in range(len(m.materials))]; print("  MATS", o.name, [m.name for m in me.materials], A(od), "->", A(me))
        o.data = me; done.append(f"{md['name']} {old} -> {lo(me)}")
    else: D.objects.remove(n, do_unlink=True); continue
    for f in me.polygons: f.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(32)); me.name = md["name"]; D.objects.remove(n, do_unlink=True)
for n, dx in (("M12 interlock cable IN", .0052), ("M12 interlock cable OUT", .0065)) if OLD else ():      # sockets moved inward on 2026-12-24; cable ends follow, holes in the deck stay
    for sp in D.objects[n].data.splines:
        for k, q in enumerate(sp.bezier_points or sp.points):
            f = max(0, 1 - k / 3) * dx; q.co.x += f
            if sp.bezier_points: q.handle_left.x += f; q.handle_right.x += f
print("UPDATED", len(done)); [print("  U", d) for d in done]
assert not os.path.exists(NEW), NEW; bpy.ops.wm.save_as_mainfile(filepath=NEW)
