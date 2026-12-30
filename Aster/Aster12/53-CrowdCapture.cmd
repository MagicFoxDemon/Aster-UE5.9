@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
if not exist "%~dp0Logs" mkdir "%~dp0Logs"
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-Aster.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
call :shot frames CROWD_DONE -Crowd -CrowdStills
if errorlevel 1 exit /b 4
call :shot ids CROWD_DONE -Crowd -CrowdStills -CrowdIDs
if errorlevel 1 exit /b 4
call :shot motion CROWD_DONE -Crowd -CrowdFilm
if errorlevel 1 exit /b 4
call :shot bench CROWD_BENCH_DONE -Crowd -CrowdBench
if errorlevel 1 exit /b 4
call :shot legacy AZURE_FINISHED -AzureAudit -CrowdRegression -CrowdOff
if errorlevel 1 exit /b 4
call :shot indexed AZURE_FINISHED -AzureAudit -CrowdRegression
if errorlevel 1 exit /b 4
if not defined ASTER_PYTHON if exist "%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe" set "ASTER_PYTHON=%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe"
if not defined ASTER_PYTHON set "ASTER_PYTHON=python"
"%ASTER_PYTHON%" "%~dp0Tools\crowd_review.py"
exit /b %errorlevel%
:shot
"%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoScreenMessages -NoVSync -UseFixedTimeStep -FPS=60 %3 %4 %5 "-abslog=%~dp0Logs\crowd-%1.log"
if errorlevel 1 exit /b 5
findstr /C:"%2" "%~dp0Logs\crowd-%1.log" >nul || exit /b 6
findstr /C:"Failed to compile Material /Game/" /C:"CROWD_TRACE_FAILED" "%~dp0Logs\crowd-%1.log" >nul && exit /b 7
exit /b 0
