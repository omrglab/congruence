#!/bin/bash
# clip.sh SCRATCH NAME cams.json EV OUT.mp4 [FPS]   Unreal frames in ueout/NAME -> fog, beams, developing, video. 6 cores.
cd "$(dirname "$0")"; S=$1; N=$2; export HAZE=${HAZE:-.018} FOG=${FOG:-1.3} BEAM_W=.1005 LENS=.5 BEAMDIM="${BEAMDIM:-{\}}"; BEAMDIM="${BEAMDIM//\\/}"; rm -rf $S/ueout/${N}L
"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P layers.py -- $S/ueout/$N $3 ../import/layout.json ${GRID:-$S/fog/m} ${EXPO:-$S/lux/exp92} $S/ueout/${N}L 2>&1 | grep -E "LAYERS|rror" | cut -c1-300
python develop_frames.py $S/ueout/${N}L $4 6; ffmpeg -v error -y -framerate ${6:-60} -i $S/ueout/${N}L/%04d.png -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p -movflags +faststart "$5"; echo CLIP DONE $(date +%T)
