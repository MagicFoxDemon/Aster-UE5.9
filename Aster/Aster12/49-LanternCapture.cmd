@echo off
setlocal
cd /d "%~dp0"
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
if not exist "%~dp0Logs" mkdir "%~dp0Logs"
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-Aster.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
call :shoot before -LampOff
if errorlevel 1 exit /b 4
call :shoot before-film -LampOff -LampMotion
if errorlevel 1 exit /b 4
call :shoot after
if errorlevel 1 exit /b 4
call :shoot after-film -LampMotion
if errorlevel 1 exit /b 4
if not defined ASTER_PYTHON if exist "%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe" set "ASTER_PYTHON=%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe"
if not defined ASTER_PYTHON set "ASTER_PYTHON=python"
"%ASTER_PYTHON%" "%~dp0Tools\lantern_review.py"
exit /b %errorlevel%
:shoot
"%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoScreenMessages -NoVSync -UseFixedTimeStep -FPS=60 -LampLab -AzureOff %2 %3 "-abslog=%~dp0Logs\lantern-%1.log"
if errorlevel 1 exit /b 3
findstr /C:"LAMP_FINISHED" "%~dp0Logs\lantern-%1.log" >nul || exit /b 5
exit /b 0
