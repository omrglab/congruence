"""Second state of an exported scene without exporting again: new matrices for every moving part, everything else shared by hard links.
Run in Blender on the exported .blend with the angle list set to the state wanted:  write(EXPDIR, NEWDIR)"""
import bpy, json, os, shutil, numpy as np
def write(exp, new):
    J = json.load(open(exp + "/scene.json")); D = bpy.data; ob = D.objects["V4 RING ARRAY (geometry nodes)"]; dg = bpy.context.evaluated_depsgraph_get(); I, B = [], []
    vis = {c.name for c in bpy.context.scene.collection.children_recursive if c.hide_render}
    for q in dg.object_instances:
        o = q.object; oo = o.original
        if o.type not in ("MESH", "CURVE") or oo.hide_render or oo == ob or oo.name == "haze volume": continue
        (B if oo.name == "beam unit" else I).append((oo.name, np.array(q.matrix_world, dtype=float).tolist()))
    assert len(B) == len(J["beams"]) and [n for n, _ in I] == [i["obj"] for i in J["inst"]], (len(I), len(J["inst"]), len(B))
    moved = 0
    for i, (n, M) in zip(J["inst"], I): moved += not np.allclose(i["M"], M, atol=1e-6); i["M"] = M
    for b, (n, M) in zip(J["beams"], B): b["M"] = M
    os.makedirs(new, exist_ok=True)
    for f in os.listdir(exp):
        if f != "scene.json" and not os.path.exists(f"{new}/{f}"): os.link(f"{exp}/{f}", f"{new}/{f}")
    json.dump(J, open(new + "/scene.json", "w")); return f"{len(I)} parts, {moved} moved against {exp}"
