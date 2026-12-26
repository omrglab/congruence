"""Reduces the unit's CAD meshes (../../cad/out/viz_mesh) to three small moving groups for the web page: base, yoke (pan), tilt. Writes unit.json."""
import json,struct,base64,os,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); D=H+'/../../../cad/out/viz_mesh/'
# colour: 0 dark shell, 1 grey metal, 2 mirror, 3 light ring, 4 light strips
G=dict(base=[('base_tub',0,7),('lid',0,7),('light_ring__PETG_translucent',3,6),('levelling_feet_M8',1,8)],
 yoke=[('yoke_body__printed',0,7),('cover_drive_arm',0,7),('cover_passive_arm',0,7),('cover_crossbar',0,7),('cover_drive_arm_window__clear_PETG',4,6),('cover_passive_arm_window__clear_PETG',4,6),('flange_cup__printed',0,6),('pan_shaft_12x6_hollow',1,5)],
 tilt=[('mirror_carrier',0,6),('mirror_bezel__printed',0,5),('mirror_glass',2,1)])
out={}
for g,L in G.items():
    V=[];I=[];C=[];n0=0
    for k,c,q in L:
        b=open(D+k+'.stl','rb').read(); n=struct.unpack('<I',b[80:84])[0]; a=np.frombuffer(b[84:],dtype=np.dtype([('n','<3f4'),('v','<9f4'),('a','<u2')]),count=n)['v'].reshape(-1,3)
        key=np.round(a/q).astype(int); u,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); w=np.zeros((len(u),3)); np.add.at(w,inv,a); w/=np.bincount(inv)[:,None]      # points close together become one
        t=inv.reshape(-1,3); t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]; r=np.sort(t,1); _,i=np.unique(r,axis=0,return_index=True); t=t[i]
        V.append(w); I.append(t+n0); C.append(np.full(len(w),c)); n0+=len(w)
    V=np.concatenate(V); I=np.concatenate(I); C=np.concatenate(C); assert n0<65536
    e=lambda x,d: base64.b64encode(np.asarray(x,d).tobytes()).decode()
    if g=='base': V[:,:2]*=-1                                   # base turned half round: sockets towards the ring's middle
    out[g]=dict(v=e(np.round(V*10),'<i2'),i=e(I,'<u2'),c=e(C,'u1')); print(g,n0,'points',len(I),'triangles')
json.dump(out,open(H+'/unit.json','w')); print(os.path.getsize(H+'/unit.json')//1024,'kB')
