#!/bin/bash
# headless editor for the hero video project, no window, no dialogs; cache in the scratch folder. start.sh SCRATCH
W=$(cygpath -m "$(cd "$(dirname "$0")/.." && pwd)"); export UE_INBOX="$1/ue_inbox"; export UE_LocalDataCachePath="$1/ue_ddc"; rm -f "$UE_INBOX"/*
env "UE-LocalDataCachePath=$1/ue_ddc" "/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor.exe" "$W/Show.uproject" -RenderOffscreen -unattended -nosplash -nosound -NoLoadingScreen -stdout -FullStdOutLogOutput -abslog="$1/ue.log" > "$1/ue_out.txt" 2>&1; echo EDITOR EXIT $?
