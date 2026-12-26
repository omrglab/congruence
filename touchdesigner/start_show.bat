@echo off
rem Starts the whole show on this PC: mirrors, sound and visuals, each in its own TouchDesigner. A part that is already running is not started twice.
set "TD=C:\Program Files\Derivative\TouchDesigner\bin\TouchDesigner.exe"
if not exist "%TD%" echo TouchDesigner is not at "%TD%". Correct the path in this file.& pause & exit /b 1
"%SystemRoot%\System32\netstat.exe" -an | "%SystemRoot%\System32\find.exe" ":10501 " | "%SystemRoot%\System32\find.exe" "LISTENING" >nul || start "" /abovenormal "%TD%" "%~dp0mirrors.toe"
"%SystemRoot%\System32\netstat.exe" -an | "%SystemRoot%\System32\find.exe" ":10502 " | "%SystemRoot%\System32\find.exe" "ESTABLISHED" >nul || start "" "%TD%" "%~dp0sound.toe"
"%SystemRoot%\System32\netstat.exe" -an | "%SystemRoot%\System32\find.exe" ":10501 " | "%SystemRoot%\System32\find.exe" "ESTABLISHED" >nul || start "" "%TD%" "%~dp0visuals.toe"
