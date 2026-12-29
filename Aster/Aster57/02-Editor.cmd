@echo off
setlocal
cd /d "%~dp0"
"Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoSplash -NoP4 -NoLiveCoding 
exit /b %errorlevel%
