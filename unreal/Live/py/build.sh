#!/bin/bash
# build.sh code | assets | app      code: C++ for the editor; assets: Content/L from import/ (editor without a window); app: stand-alone program in App/
W=$(cygpath -m "$(cd "$(dirname "$0")/.." && pwd)"); U="C:/Program Files/Epic Games/UE_5.7/Engine"; mkdir -p "$W/Saved"
ps() { powershell -NoProfile -Command "$1"; }
case "$1" in
code) ps "& '$U/Build/BatchFiles/Build.bat' LiveEditor Win64 Development '-Project=$W/Live.uproject' -WaitMutex" 2>&1 | grep -E "error|Result|Total ex" ;;
assets) "$U/Binaries/Win64/UnrealEditor.exe" "$W/Live.uproject" /Engine/Maps/Entry -RenderOffscreen -unattended -nosplash -nosound -ExecutePythonScript="$W/py/build_assets.py" -abslog="$W/Saved/assets.log"; cat "$W/Saved/build_assets.txt"; grep -iE "error" "$W/Saved/assets.log" | grep -vE "LogInit|LogStream" | cut -c1-300 | sort -u | head -20 ;;
app) ps "& '$U/Build/BatchFiles/RunUAT.bat' BuildCookRun '-project=$W/Live.uproject' -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -iostore -archive '-archivedirectory=$W/App' -utf8output -unattended" 2>&1 | tail -12 ;;
esac
