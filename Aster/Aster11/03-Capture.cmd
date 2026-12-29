@echo off
setlocal
cd /d "%~dp0"
set "UE_SDKS_ROOT=%~dp0..\Aster59\BuildTools\AutoSDK"
set "AsterUE=%~dp0..\UE_5.9\Engine"
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-AsterShaderMount.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
if not exist "%~dp0Review\Stats" mkdir "%~dp0Review\Stats"
"%AsterUE%\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoLiveCoding -NoSteam -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=2560 -ResY=1440 -NoSound -NoCrashDialog -NoScreenMessages -NoVSync -AsterCapture "-abslog=%~dp0Logs\capture.log" %*
exit /b %errorlevel%
