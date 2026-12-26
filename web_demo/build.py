"""Puts everything into one page: python build.py  > congruence.html. Needs src/three.min.js (three.js 0.160.1, build/three.min.js, MIT licence)."""
import os, json, base64
H=os.path.dirname(os.path.abspath(__file__))+'/'; r=lambda f: open(H+'src/'+f,encoding='utf8').read(); s=r('page.html')
for k,f in (('/*UNIT*/','unit.json'),('/*PLATFORM*/','platform.json'),('/*CORE*/','core.js'),('/*SOUND*/','sound.js'),('/*APP*/','app.js'),('/*THREE*/','three.min.js')):
    t=r(f); assert '</script' not in t.lower(),f; assert s.count(k)==1,k; s=s.replace(k,t)
for k,f in (('/*LOOP*/','twist_loop'),('/*CHIRPS*/','chirps')):
    L=json.load(open(H+'src/%s.json'%f)); L['mp3']=base64.b64encode(open(H+'src/%s.mp3'%f,'rb').read()).decode(); s=s.replace(k,json.dumps(L))
open(H+'congruence.html','w',encoding='utf8',newline='\n').write(s); print(os.path.getsize(H+'congruence.html')//1024,'kB')
