@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
if not exist "%~dp0Logs" mkdir "%~dp0Logs"
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-Aster.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
if not defined ASTER_PYTHON if exist "%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe" set "ASTER_PYTHON=%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe"
if not defined ASTER_PYTHON set "ASTER_PYTHON=python"
call :run play -benchmark "-benchmarkseconds=3"
if errorlevel 1 exit /b 5
call :run frames -BloomAudit
if errorlevel 1 exit /b 6
call :run crowd -Crowd -CrowdStills -BloomVerify
if errorlevel 1 exit /b 7
call :run off -benchmark "-benchmarkseconds=3" -BloomOff
if errorlevel 1 exit /b 8
"%ASTER_PYTHON%" "%~dp0Tools\verify_bloom.py"
exit /b %errorlevel%
:run
"%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoScreenMessages -NoVSync -UseFixedTimeStep -FPS=60 %2 %~3 %4 "-abslog=%~dp0Logs\bloom-default-%1.log"
exit /b %errorlevel%
