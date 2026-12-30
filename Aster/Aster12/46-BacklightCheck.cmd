@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
if not exist "%~dp0Logs" mkdir "%~dp0Logs"
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-Aster.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
call :capture Default
if errorlevel 1 exit /b 4
call :capture BackOff -BackOff
if errorlevel 1 exit /b 4
call :capture Parts -PartTest
if errorlevel 1 exit /b 4
call :capture SunCurve -SunCurve
if errorlevel 1 exit /b 4
call :capture Perf -TestPerf
if errorlevel 1 exit /b 4
if not defined ASTER_PYTHON if exist "%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe" set "ASTER_PYTHON=%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe"
if not defined ASTER_PYTHON set "ASTER_PYTHON=python"
"%ASTER_PYTHON%" "%~dp0Tools\backlight_check.py"
exit /b %errorlevel%
:capture
"%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoLiveCoding -NoSteam -game -LampOff -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoSound -NoCrashDialog -NoScreenMessages -NoVSync -UseFixedTimeStep -FPS=60 -Audit15 %2 "-abslog=%~dp0Logs\rim-%1.log"
if errorlevel 1 exit /b 1
findstr /C:"AUDIT_FINISHED" "%~dp0Logs\rim-%1.log" >nul || exit /b 2
exit /b 0
