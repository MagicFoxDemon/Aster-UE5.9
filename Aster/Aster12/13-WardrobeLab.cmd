@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0Logs" mkdir "%~dp0Logs"
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
set "AsterUE=%ASTER_UE59%\Engine"
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-AsterShaderMount.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
if not exist "%~dp0Review\Stats" mkdir "%~dp0Review\Stats"
"%AsterUE%\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoLiveCoding -NoSteam -RenderOffscreen -unattended -NoSound -NoCrashDialog -culture=en "-ExecutePythonScript=%~dp0Pipeline\WardrobeLab.py" "-abslog=%~dp0Logs\wardrobe-lab.log" %*
exit /b %errorlevel%
