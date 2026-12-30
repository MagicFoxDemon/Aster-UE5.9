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
call :shoot Before -BloomOff
if errorlevel 1 exit /b 5
call :shoot After -BloomSkin
if errorlevel 1 exit /b 6
set "raw=%~dp0Aster\Saved\Bloom"
"%ASTER_PYTHON%" "%~dp0Tools\bloom_check.py" "%raw%" || exit /b 7
"%ASTER_PYTHON%" "%~dp0Tools\bloom_review.py" "%raw%" || exit /b 8
"%ASTER_PYTHON%" "%~dp0Tools\bloom_review.py" "%raw%" --verify
exit /b %errorlevel%
:shoot
"%ASTER_UE59%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Aster\Aster.uproject" /Game/Maps/Terrace -d3d12 -sm6 -NoP4 -NoSplash -NoSteam -NoLiveCoding -NoSound -NoCrashDialog -game -windowed -RenderOffscreen -unattended -ForceRes -ResX=1920 -ResY=1080 -NoScreenMessages -NoVSync -UseFixedTimeStep -FPS=60 -BloomAudit %2 "-abslog=%~dp0Logs\bloom-%1.log"
if errorlevel 1 exit /b 4
findstr /C:"BLOOM_DONE %1 11" "%~dp0Logs\bloom-%1.log" >nul || exit /b 5
findstr /C:"Failed to compile Material" /C:"BLOOM_FAILED" /C:"LogShaderCompilers: Error" "%~dp0Logs\bloom-%1.log" >nul && exit /b 6
exit /b 0
