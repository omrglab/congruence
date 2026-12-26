import sys; sys.path.insert(0,"C:/Congruence/viz/luxcore"); import brightness; HERE_="C:/Congruence/viz/unreal/Show/py/"; S="C:/Users/local/AppData/Local/Temp/claude/s/417831616039/scratchpad/"
src=open(HERE_+"bake_leds.py",encoding="utf-8").read(); src=src[:src.index("M2, M1 = np")]; sys.argv=["x","--",S+"lux/exp92","C:/Congruence/viz/unreal/Show/import","64"]; __file__=HERE_+"bake_leds.py"; exec(src)
from mathutils import Matrix, Vector; import math
_m=mat
def pm(n,kd,ro,me=0):
    x=bpy.data.materials.new(n); x.use_nodes=True; b=[q for q in x.node_tree.nodes if q.type=="BSDF_PRINCIPLED"][0]; b.inputs["Base Color"].default_value=(*kd,1); b.inputs["Roughness"].default_value=ro; b.inputs["Metallic"].default_value=me; return x
PM={}
def mat(m,on):
    if "die" in m or "light_ring" in m or "window" in m: return _m(m,on)
    if m not in PM: d=J["mats"].get(m.split("#")[0]) or {}; me=d.get("metal") or 0; ro=d.get("rough"); PM[m]=pm(m,d.get("kd") or [.3]*3,ro if ro is not None else (.35 if me>.5 else .52),me)
    return PM[m]
C=[]
for u in ("unit_0","unit_1","unit_2","unit_3","unit_4"):
    P=load(u); H=[obj(p[0],p[2],p[3],p[4],p[1],True) for p in P]
    for k in range(16):
        M=Matrix(U[u]["M"][k])
        for h,p in zip(H,P):
            if "die" in p[1]:
                o=bpy.data.objects.new("d",h.data.copy()); x=bpy.data.materials.new("e"); x.use_nodes=True; nt=x.node_tree; nt.nodes.clear(); e=nt.nodes.new("ShaderNodeEmission"); q=nt.nodes.new("ShaderNodeOutputMaterial"); L=LAY["led"][k]; v=brightness.DIE if u=="unit_3" else brightness.PANEL; e.inputs[0].default_value=(*L,1); e.inputs[1].default_value=v; nt.links.new(e.outputs[0],q.inputs[0]); o.data.materials[0]=x
            else: o=bpy.data.objects.new("i",h.data)
            o.matrix_world=M; sc.collection.objects.link(o)
    for h in H: bpy.data.objects.remove(h)
D=pm("deck",(.0189,.0189,.0196),.6); n=128; ri,ro_=1.85,3.05
import re as _r
R=[(np.array(I["M"]),fn) for I in J["inst"] if I["obj"].startswith("ring deck") for fn,m in I["parts"]]; print("CY deck parts",len(R))
for M,fn in R:
    d=np.load(f"{E}/{fn}.npz"); me=bpy.data.meshes.new("deck"); me.from_pydata((d["v"]@M[:3,:3].T+M[:3,3]).tolist(),[],d["t"].tolist()); me.materials.append(D); sc.collection.objects.link(bpy.data.objects.new("deck",me))
c=bpy.data.cameras.new("c"); c.lens=26; c.sensor_width=36; co=bpy.data.objects.new("c",c); o=Vector((-1.6,-4.4,1.9)); co.location=o; co.rotation_euler=(Vector((0,-1.8,1.0))-o).to_track_quat("-Z","Y").to_euler(); sc.collection.objects.link(co); sc.camera=co
sc.render.resolution_x,sc.render.resolution_y=640,360; sc.cycles.samples=100000; sc.cycles.use_adaptive_sampling=False; sc.cycles.time_limit=45; sc.cycles.use_denoising=False; sc.cycles.pixel_filter_type="BOX"; sc.view_settings.view_transform="Raw"; sc.render.image_settings.file_format="OPEN_EXR"; sc.render.filepath=S+"cyc.exr"; bpy.ops.render.render(write_still=True); print("CY done",round(time.time()-t0,1))
