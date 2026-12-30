@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
set "AsterUE=%ASTER_UE59%\Engine"
if not exist "%~dp0Logs" mkdir "%~dp0Logs"
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-Aster.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
"%AsterUE%\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoLiveCoding -NoSteam -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoSound -NoCrashDialog -NoScreenMessages -NoVSync -LiquidLab -LiquidFilm -UseFixedTimeStep -FPS=30 "-abslog=%~dp0Logs\LiquidFilm.log" %*
if errorlevel 1 exit /b 4
"%AsterUE%\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoLiveCoding -NoSteam -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoSound -NoCrashDialog -NoScreenMessages -NoVSync -LiquidLab -LiquidFilm -NoSlosh -UseFixedTimeStep -FPS=30 "-abslog=%~dp0Logs\LiquidControl.log" %*
if errorlevel 1 exit /b 5
if /i "%~1"=="-RenderOnly" exit /b 0
if not defined ASTER_PYTHON if exist "%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe" set "ASTER_PYTHON=%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe"
if not defined ASTER_PYTHON set "ASTER_PYTHON=python"
"%ASTER_PYTHON%" "%~dp0Tools\liquid_review.py" --movie
exit /b %errorlevel%
