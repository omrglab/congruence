exec(open("C:/Users/local/AppData/Local/Temp/claude/s/417831616039/scratchpad/deck.py").read().split("L=np")[0])
import glob; from itertools import product
A=np.nan_to_num(np.mean([np.load(x).astype(np.float32) for x in sorted(glob.glob(S+"lux/q_wide92/leds_*.npy"))[:4]],0)); B=np.nan_to_num(np.load(S+"lux/ref/leds.npy"))
U={v:[rd(S+"ueout/Q%s%d/0000_FinalImage.exr"%(v,i))/1000 for i in range(3)] for v in "ab"}
def box(I,x0,x1,y0,y1,w): s=I.shape[1]/w; return I[int(y0*s):int(y1*s),int(x0*s):int(x1*s)].reshape(-1,3).mean(0)
Ra=dict(contactF=(1180,1400,930,942),F2=(1180,1400,945,965),Mid=(640,1100,930,960),Mid2=(700,1100,890,905),L=(440,610,898,912),L2=(300,560,920,935),L3=(120,300,880,900),R=(1450,1800,900,940),tubL=(460,600,790,850))
Rb=dict(deck1=(240,360,230,265),deck2=(60,170,235,275),deck3=(400,480,190,225),deckback=(240,290,108,113),deckorange=(420,445,118,128),tub=(195,220,215,243),head=(195,220,188,210),floorin=(200,330,160,185))
rows=[(v+" "+k,box(T,*b,w),[box(q,*b,w) for q in U[v]]) for v,T,R,w in (("a",A,Ra,1920),("b",B,Rb,640)) for k,b in R.items()]
def sc(r,m): return r[2][0]+m[0]*(r[2][1]-r[2][0])+m[1]*(r[2][2]-r[2][0])
best=min(product(np.arange(0,1.01,.02),np.arange(0,1.51,.02)),key=lambda m:sum(abs(np.log((sc(r,m).sum()+2e-6)/(r[1].sum()+2e-6))) for r in rows if "tub" not in r[0] and "floor" not in r[0])); print("FT best ring, arm",best)
for r in rows: print("FT %-13s target %s fit %s ratio %.2f"%(r[0],(r[1]*1e5).round(1),(sc(r,best)*1e5).round(1),sc(r,best).sum()/r[1].sum()))
