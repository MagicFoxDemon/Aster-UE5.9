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
"%AsterUE%\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoLiveCoding -NoSteam -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoSound -NoCrashDialog -NoScreenMessages -NoVSync -AsterCapture -AsterReel -UseFixedTimeStep -FPS=30 "-abslog=%~dp0Logs\reel.log" %*
if errorlevel 1 exit /b 1
"%~dp0..\Aster03\Tools\.review\Scripts\python.exe" "%~dp0Tools\reel.py"
exit /b %errorlevel%
