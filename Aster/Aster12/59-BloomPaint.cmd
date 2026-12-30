@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
if not exist "%~dp0Logs" mkdir "%~dp0Logs"
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-Aster.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
set "variant=-BloomLayers -BloomPaint"
if /i "%~1"=="First" set "variant=-BloomCompare"
if /i "%~1"=="Before" set "variant=-BloomLayers"
"%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -game -windowed -ResX=1600 -ResY=900 -NoScreenMessages -BloomAudit -BloomLive %variant% "-abslog=%~dp0Logs\paint-play.log"
exit /b %errorlevel%
