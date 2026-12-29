@echo off
setlocal
cd /d "%~dp0"
"Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoSplash -NoP4 -NoLiveCoding -game -windowed -NoVSync -NoScreenMessages -ForceRes -ResX=1920 -ResY=1080 -RenderOffscreen -unattended -NoSound -NoCrashDialog -AsterCapture -abslog="%~dp0Aster\Saved\Logs\AsterCapture.log"
exit /b %errorlevel%
