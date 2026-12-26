exec(open("C:/Users/local/AppData/Local/Temp/claude/s/417831616039/scratchpad/deck.py").read().split("L=np")[0])
L=np.nan_to_num(np.load(S+"lux/ref/leds.npy")); a=rd(S+"ueout/De/0000_FinalImage.exr")/1000; a=a.reshape(360,3,640,3,3).mean((1,3))
R=dict(deck1=(240,360,230,265),deck2=(60,170,235,275),deck3=(400,480,190,225),deckback=(240,290,108,113),deckorange=(420,445,118,128),floorR=(560,630,200,340),floorin=(200,330,160,185),wallR=(560,630,20,80),wallL=(150,240,20,80),tub=(195,220,215,243),head=(195,220,188,210))
for k,(x0,x1,y0,y1) in R.items(): p,q=L[y0:y1,x0:x1].reshape(-1,3).mean(0),a[y0:y1,x0:x1].reshape(-1,3).mean(0); print("LF %-10s lux %s unreal %s ratio g %.2f"%(k,(p*1e5).round(1),(q*1e5).round(1),q[1]/p[1]))
