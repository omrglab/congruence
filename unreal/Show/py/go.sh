#!/bin/bash
# go.sh SCRATCH NAME REF_leds.npy < python lines that end with shot("NAME.exr", ...)      runs it in Unreal, waits for the picture, writes NAME_cmp.png (Unreal above, still's surface light below). Stops at the first error.
cd "$(dirname "$0")"; S=$1; N=$2; rm -f $S/ueout/$N.*; bash ue.sh $N 60 > $S/ueout/$N.txt; cat $S/ueout/$N.txt | cut -c1-300; grep -q "Traceback\|NO ANSWER" $S/ueout/$N.txt && exit 1
for i in $(seq 90); do [ -f $S/ueout/$N.exr ] && break; sleep .5; done; sleep .5; [ -f $S/ueout/$N.exr ] || { echo no picture; tail -3 $S/ue.log | cut -c1-200; exit 1; }
"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P read_exr.py -- $S/ueout/$N.exr | grep EXR; python look.py $S/ueout/$N.npy $3 $S/ueout/${N}_cmp.png
