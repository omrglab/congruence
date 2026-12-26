import json,subprocess,sys,os,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); ns={'np':np}; exec(open(H+'/../../touchdesigner/code/aim_math.py',encoding='utf8').read(),ns)
q=json.loads(subprocess.check_output(['node',H+'/check.js'])); pos,yaw,a,_=ns['layout'](16,2.5,1.235,(0,0,7.2)); az=np.arctan2(pos[1],pos[0]); worstA=0; worstT=0; reach={}
PS=np.linspace(0,2*np.pi,48,endpoint=False); de=np.radians(1+.72*25)
for r in q['out']:
    h=r['h']; x,y,z,turn=h['x'],h['y'],h['z'],h['turn']
    if r['look']=='converge': t=np.repeat(np.array([[2.3*(x-.5)],[2.1*(y-.5)],[5+1.4*(z-.5)]]),16,1)
    elif r['look']=='twist': g=np.radians(150*np.clip(turn/42,-1,1)); t=np.array([2.5*np.cos(az+g),2.5*np.sin(az+g),np.full(16,6.5+1.5*(z-.5))])
    else: A=np.arctan2(y-.5,x-.5); k=min(np.hypot(x-.5,y-.5)/.36,1); l=np.tan(np.radians(50*k*(1+np.cos(az-A))/2)); c,s=np.cos(az),np.sin(az); t=np.array([2.5*c+5*(-l*c-.19*l*s),2.5*s+5*(-l*s+.19*l*c),np.full(16,6.235)])
    worstT=max(worstT,abs(t.T-np.array(r['t'])).max()); p,ti,ok=ns['solve'](pos,yaw,a,t,*[np.full(16,v) for v in r['last']]); A2=np.array(r['a']); worstA=max(worstA,abs(p-A2[:,0]).max(),abs(ti-A2[:,1]).max())
    d=ns['beam'](yaw,a,A2[:,0],A2[:,1]); u=np.cross(d.T,[0,0,1.]).T; u/=np.maximum(np.linalg.norm(u,axis=0),1e-9); v=np.cross(d.T,u.T).T
    D=np.cos(de)*d[:,:,None]+np.sin(de)*(u[:,:,None]*np.cos(PS)+v[:,:,None]*np.sin(PS)); zz=np.maximum(D[2],.02)
    w=np.where(D[2]>.02,np.hypot(pos[0][:,None]+D[0]*1.765/zz,pos[1][:,None]+D[1]*1.765/zz),99).max()+2.5; reach[r['look']]=max(reach.get(r['look'],0),w)
ph=np.random.RandomState(4).rand(3,16,3)*2*np.pi; R=2.5; rt=np.array([R*np.cos(az)*.25,R*np.sin(az)*.25,np.full(16,6.3)])
def need(p,ti):
    d=ns['beam'](yaw,a,p,ti); u=np.cross(d.T,[0,0,1.]).T; u/=np.maximum(np.linalg.norm(u,axis=0),1e-9); v=np.cross(d.T,u.T).T; D=np.cos(de)*d[:,:,None]+np.sin(de)*(u[:,:,None]*np.cos(PS)+v[:,:,None]*np.sin(PS)); zz=np.maximum(D[2],.02)
    return np.where(D[2]>.02,np.hypot(pos[0][:,None]+D[0]*1.765/zz,pos[1][:,None]+D[1]*1.765/zz),99).max()+2.5
for r in q['notes']:
    m=lambda j,w:(np.sin(w*r['t']+ph[j,:,0])+.5*np.sin(1.7*w*r['t']+ph[j,:,1]))/1.5; t=rt+np.array([1.25*m(0,.45),1.25*m(1,.40),.6*m(2,.5)]); worstT=max(worstT,abs(t.T-np.array(r['T'])).max()); p,ti,ok=ns['solve'](pos,yaw,a,t,*[np.full(16,v) for v in r['last']]); A2=np.array(r['a']); worstA=max(worstA,abs(p-A2[:,0]).max(),abs(ti-A2[:,1]).max())
reach['notes, any moment']=max(need(*ns['solve'](pos,yaw,a,rt+np.array([[1.25*i],[1.25*j],[.6*k]]),np.zeros(16),np.full(16,75.))[:2]) for i in np.linspace(-1,1,9) for j in np.linspace(-1,1,9) for k in (-1,0,1))
print('largest difference to the show: angles %.6f deg, points %.6f m'%(worstA,worstT)); print('public must stand at (rule 6.5 m), finger anywhere:',{k:round(float(v),2) for k,v in reach.items()}); print('motor, 60 deg step:',q['motor'])
