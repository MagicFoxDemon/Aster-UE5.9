@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
if not defined ASTER_PYTHON set "ASTER_PYTHON=python"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "folder=%~dp0Aster\Saved\MotionLab"
set "tools=%~dp0Pipeline\Weave"
set "logs=%~dp0Logs"
set "out=%folder%\WeaveReport"
set "editor=%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
if not exist "%logs%" mkdir "%logs%"
if /i "%~1"=="Report" goto report
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-Aster.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
if /i "%~1"=="Rebuild" (
    "%editor%" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -culture=en -RenderOffscreen -unattended "-ExecutePythonScript=%tools%\WeaveLab.py" "-abslog=%logs%\weave-mat.log"
    if errorlevel 1 exit /b 4
    findstr /C:"WEAVE_POST_READY" "%logs%\weave-mat.log" >nul || exit /b 4
    findstr /C:"WEAVE_PLEATS_READY" "%logs%\weave-mat.log" >nul || exit /b 4
    findstr /C:"Failed to compile Material" /C:"LogShaderCompilers: Error" /C:"LogPython: Error" "%logs%\weave-mat.log" >nul && exit /b 4
)
if not exist "%~dp0Pipeline\Motion\Laseta.mot" exit /b 5
call :take WeaveOld weave-base -WeaveOff
if errorlevel 1 exit /b 6
call :take WeaveOld weave-base-ink -WeaveOff -InkSkirt "-MotionScene=2"
if errorlevel 1 exit /b 7
call :take WeaveNew weave-current
if errorlevel 1 exit /b 8
call :take WeaveNew weave-current-ink -InkSkirt "-MotionScene=2"
if errorlevel 1 exit /b 9
:report
"%ASTER_PYTHON%" "%tools%\weave_bindings.py" "%logs%" "%out%" || exit /b 10
"%ASTER_PYTHON%" "%tools%\weave_check.py" "%folder%\WeaveOld" "%folder%\WeaveNew" "%out%" || exit /b 11
"%ASTER_PYTHON%" "%tools%\weave_reel.py" "%folder%\WeaveOld" "%folder%\WeaveNew" "%out%" || exit /b 12
"%ASTER_PYTHON%" "%tools%\weave_reel.py" "%folder%\WeaveOld" "%folder%\WeaveNew" "%out%" --verify || exit /b 13
"%ASTER_PYTHON%" "%tools%\showcase.py" "%folder%\WeaveNew" "%out%" || exit /b 14
exit /b 0

:take
"%editor%" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoScreenMessages -NoVSync -UseFixedTimeStep -FPS=60 -MotionLab -MotionFilm -MotionFast -MotionTake=%1 %~3 %~4 %~5 "-abslog=%logs%\%2.log"
if errorlevel 1 exit /b 14
findstr /C:"MOTION_DONE" "%logs%\%2.log" >nul || exit /b 14
exit /b 0
