@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0Logs" mkdir "%~dp0Logs"
if /I "%~1"=="-EncodeOnly" goto encode
if not defined ASTER_UE59 set "ASTER_UE59=%~dp0..\..\..\UE_5.9"
set "AsterUE=%ASTER_UE59%\Engine"
if not exist "%~dp0Aster\Binaries\Win64\UnrealEditor-AsterShaderMount.dll" (
    call ".\00-Build.cmd"
    if errorlevel 1 exit /b 3
)
if not exist "%~dp0Review\Stats" mkdir "%~dp0Review\Stats"
"%AsterUE%\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoLiveCoding -NoSteam -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoSound -NoCrashDialog -NoScreenMessages -NoVSync -AsterEyeMovie -UseFixedTimeStep -FPS=24 "-abslog=%~dp0Logs\eye-motion.log" %*
if errorlevel 1 exit /b 1
:encode
if not defined ASTER_PYTHON if exist "%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe" set "ASTER_PYTHON=%~dp0..\..\..\Aster03\Tools\.review\Scripts\python.exe"
if not defined ASTER_PYTHON set "ASTER_PYTHON=python"
"%ASTER_PYTHON%" "%~dp0Tools\eye_qa.py"
if errorlevel 1 exit /b 1
"%ASTER_PYTHON%" "%~dp0Tools\eye_movie.py"
exit /b %errorlevel%
