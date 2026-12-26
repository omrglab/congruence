#!/bin/bash
# bench.sh OUTNAME SECONDS [options]     one measured run with a picture: OUTNAME.png and .txt. EXE=path uses the stand-alone program, else the editor's -game
W=$(cygpath -m "$(cd "$(dirname "$0")/.." && pwd)"); O="$1"; N="$2"; shift 2
if [ -n "$EXE" ]; then "$EXE" -measure="$O" -measuretime=$N -unattended -nosound "$@" > "$O.log" 2>&1; else "C:/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor.exe" "$W/Live.uproject" -game -measure="$O" -measuretime=$N -unattended -nosplash -abslog="$O.log" "$@"; fi; cat "$O.txt"
