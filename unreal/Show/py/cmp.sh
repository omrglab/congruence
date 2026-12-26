#!/bin/bash
# cmp.sh SCRATCH NAME REF_leds.npy [FRAME] : NAME_cmp.png, Unreal above, the still's surface light below
cd "$(dirname "$0")"; F=$1/ueout/$2/${4:-0000}_FinalImage; for f in $F ${F}depth; do "/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P read_exr.py -- $f.exr | grep EXR & done; wait; python look.py $F.npy $3 $1/ueout/$2_cmp.png
