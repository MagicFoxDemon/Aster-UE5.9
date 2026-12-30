@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
if not exist "%~dp0Logs" mkdir "%~dp0Logs"
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-Aster.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
if not exist "%~dp0Pipeline\Motion\Laseta.mot" exit /b 4
if not defined ASTER_PYTHON if exist "%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe" set "ASTER_PYTHON=%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe"
if not defined ASTER_PYTHON set "ASTER_PYTHON=python"
set "raw=%~dp0Aster\Saved\MotionLab\Frames"
set "dest=%~dp0Aster\Saved\MotionLab\Latest"
set "tools=%~dp0Pipeline\Motion"
set "PYTHONUTF8=1"
if /i "%~1"=="Video" goto video
"%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoScreenMessages -NoVSync -UseFixedTimeStep -FPS=60 -MotionLab -MotionFilm -MotionFast "-abslog=%~dp0Logs\motion-film.log"
if errorlevel 1 exit /b 5
findstr /C:"MOTION_DONE" "%~dp0Logs\motion-film.log" >nul || exit /b 6
findstr /C:"Failed to compile Material" /C:"MOTION_FAILED" /C:"LogShaderCompilers: Error" "%~dp0Logs\motion-film.log" >nul && exit /b 7
:video
"%ASTER_PYTHON%" "%tools%\check_takes.py" "%raw%" "%dest%" || exit /b 8
"%ASTER_PYTHON%" "%tools%\motion_encode.py" "%raw%" "%dest%" --frame 108 || exit /b 9
"%ASTER_PYTHON%" "%tools%\motion_encode.py" "%raw%" "%dest%" --verify || exit /b 10
"%ASTER_PYTHON%" "%tools%\motion_atlas.py" "%raw%" "%dest%" --frame 108 || exit /b 11
"%ASTER_PYTHON%" "%tools%\motion_atlas.py" "%raw%" "%dest%" --verify || exit /b 12
"%ASTER_PYTHON%" "%tools%\sample_colors.py" "%raw%" "%dest%" "%tools%\labels.npz" || exit /b 13
"%ASTER_PYTHON%" "%tools%\plates.py" "%raw%" "%dest%"
exit /b %errorlevel%
