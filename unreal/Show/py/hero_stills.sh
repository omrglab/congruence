#!/bin/bash
# hero_stills.sh SCRATCH TAG "FRAMES" [EV...]   one still per frame number: Unreal, fog layers, developing -> SCRATCH/hero/TAG_FFFF.png. ONLY=layers|dev repeats later steps only. EV: one number, or "frame:ev frame:ev" in EVS
cd "$(dirname "$0")"; S=$1; T=$2; F=$3; EV=${4:-8.0}; export HAZE=${HAZE:-.016} FOG=${FOG:-.05}
if [ -z "$ONLY" ]; then echo "run_all([job('${T}_%04d'%f,(lambda f=f:(people(FR[f]['shot'] in (3,4,6,9,10)),pov(FR[f]['shot']==4,PV640 if FR[f]['shot']==4 else None),set_frame(f,(globals().get('CAMS') or {}).get(f)))),ts=${TS:-16},warm=${WARM:-48}) for f in ($(echo $F | tr ' ' ','),)])" | bash ue.sh q$T 60; for f in $F; do n=$(printf %04d $f); for i in $(seq 200); do [ -f $S/ueout/${T}_$n/DONE ] && break; sleep .5; done; echo "$n $(cat $S/ueout/${T}_$n/DONE) $(ls $S/ueout/${T}_$n | tr '\n' ' ')"; done; fi
if [ "$ONLY" != dev ]; then python - "$S" "$T" $F <<'P'
import json,sys
S,T=sys.argv[1:3]; import os; q=S+"/hero/cams.json"; C=json.load(open(q)) if os.path.exists(q) else {}; json.dump([dict(ue="%s/ueout/%s_%04d/0000"%(S,T,int(f)),f=int(f),**({"cam":C[f]} if f in C else {}),out="%s/hero/%s_%04d.npy"%(S,T,int(f))) for f in sys.argv[3:]],open("%s/hero/jobs_%s.json"%(S,T),"w"))
P
"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P hero_layers.py -- $S/lux/exp94 ../import/layout.json ${GRID:-$S/fog/v} $S/hero/state.json $S/hero/jobs_$T.json 2>&1 | grep -E "LAYERS|rror|line " | cut -c1-300; fi
python hero_dev.py $S $T $EV "${EVS:-}" 8 $F
echo STILLS DONE
