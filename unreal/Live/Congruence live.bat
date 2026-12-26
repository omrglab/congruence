@echo off
rem Live picture of the beams from TouchDesigner. Start mirrors.toe first (or later, it is found by itself). Mirrors on another PC: add its address, e.g.  "Congruence live.bat" 192.168.10.5
set "TD=%~1"
if "%TD%"=="" set "TD=127.0.0.1"
if not exist "%~dp0App\Windows\Live.exe" echo App\Windows\Live.exe is missing. Make it with py\build.sh app & pause & exit /b 1
start "" "%~dp0App\Windows\Live.exe" -td=%TD% -nosound -windowed -resx=1600 -resy=900
