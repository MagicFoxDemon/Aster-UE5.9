@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
if not defined ASTER_PYTHON if exist "%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe" set "ASTER_PYTHON=%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe"
if not defined ASTER_PYTHON set "ASTER_PYTHON=python"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "folder=%~dp0Aster\Saved\MotionLab"
set "tools=%~dp0Pipeline\Motion"
set "logs=%~dp0Logs"
if not exist "%logs%" mkdir "%logs%"
if /i "%~1"=="Report" goto report
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-Aster.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
if /i "%~1"=="Rebuild" (
    "%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -culture=en -RenderOffscreen -unattended "-ExecutePythonScript=%~dp0Pipeline\Bloom\Balance\BalanceLab.py" "-abslog=%logs%\balance-mat.log"
    if errorlevel 1 exit /b 2
    findstr /C:"BALANCE_INK_READY" "%logs%\balance-mat.log" >nul || exit /b 2
    findstr /C:"Failed to compile Material" /C:"LogShaderCompilers: Error" /C:"LogPython: Error" "%logs%\balance-mat.log" >nul && exit /b 2
)
if not exist "%tools%\Laseta.mot" exit /b 4
call :take Before baseline -BalanceOff
if errorlevel 1 exit /b 5
call :take After upgrade -WeaveOff
if errorlevel 1 exit /b 6
:report
"%ASTER_PYTHON%" "%tools%\regression.py" "%folder%" "%folder%\Comparison" "%logs%" --media
exit /b %errorlevel%

:take
"%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoScreenMessages -NoVSync -UseFixedTimeStep -FPS=60 -MotionLab -MotionFilm -MotionFast -MotionTake=%1 %3 "-abslog=%logs%\motion-%2.log"
if errorlevel 1 exit /b 7
findstr /C:"MOTION_DONE" "%logs%\motion-%2.log" >nul || exit /b 7
exit /b 0
