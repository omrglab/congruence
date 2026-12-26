import bpy, json, sys, numpy as np
from mathutils import Vector
out=sys.argv[sys.argv.index("--")+1]; dg=bpy.context.evaluated_depsgraph_get(); B=[]; O={}
for i in dg.object_instances:
    o=i.object; n=o.name
    if o.type not in {"MESH","CURVE"}: continue
    M=np.array(i.matrix_world); key=n.split(".")[0]
    if key.startswith("beam unit") or key.startswith(("belt stanchion","queue stanchion","stanchion belts","queue belts","podium 1 body","podium 2 body","laser projector body","yoke bracket","fin +1 0","fin -1 0","aperture window","mirror glass","beam clamp jaw","table top")):
        me=o.data if o.type=="MESH" else o.to_mesh(); v=np.empty(len(me.vertices)*3); me.vertices.foreach_get("co",v); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
        if not len(v): continue
        if key.startswith("beam unit"):
            c=v.mean(0); ax=np.linalg.svd(v-c,full_matrices=False)[2][0]; t=(v-c)@ax; a=v[t<t.min()+.02].mean(0); b=v[t>t.max()-.02].mean(0); B.append([n,a.tolist(),b.tolist(),bool(i.show_self)])
        else:
            q=v[:,:2]; d=dict(min=v.min(0).tolist(),max=v.max(0).tolist(),c=v.mean(0).tolist())
            if "belts" in key: d["edges"]=[[v[e.vertices[0]][:2].round(4).tolist(),v[e.vertices[1]][:2].round(4).tolist()] for e in me.edges]
            O.setdefault(key,[]).append(d)
json.dump(dict(beams=B,obj=O),open(out,"w")); print("DUMP",len(B),{k:len(v) for k,v in O.items()})
